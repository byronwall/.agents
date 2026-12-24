/* A CPU stack sampler for any arm64 macOS program, Python included. It runs inside the program it measures.

   Written for the srcly scan deep dive (planning TASK-0236); stacks.py builds and runs it.

   Build:  cc -O2 -dynamiclib -o libstacks.dylib stacksampler.c
   Use:    DYLD_INSERT_LIBRARIES=$PWD/libstacks.dylib STACKS_OUT=<folder> [STACKS_US=1000] <command>

   Why inside: macOS lets only root read another process, and py-spy, Instruments and `sample` either need that or
   see no Python names. Child processes inherit both variables, so workers are measured too; a forked child starts
   its own sampler. Programs that Apple signs (git, sh) drop DYLD variables and are not measured.

   Each tick, for each thread but its own: suspend it, read its registers and its CPU time, walk the frame pointers,
   walk CPython's own frame list (through _Py_DebugOffsets, 3.14 and 3.15), resume it. The weight of a sample is the CPU time
   the thread used since the last sample, so the weights add up to the CPU time of the thread.

   Output: <folder>/<pid>.txt, one line per record. All times are CLOCK_UPTIME_RAW nanoseconds. V8 uses the same clock, so its samples line up.
     P <time> <pid> <parent pid> <program>     the sampler started (again after a fork)
     I <load address, hex> <path>              a loaded image, to name addresses later
     C <id> <first line> <name>\t<file>        a Python code object
     S <time> <thread id> <cpu us> <running 0|1> <native addresses, leaf first>|<python ids, leaf first; "-": C called Python here> */
#include <dlfcn.h>
#include <fcntl.h>
#include <mach-o/dyld.h>
#include <mach/mach.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define MAX_NATIVE 160
#define MAX_PY 160
#define MAX_THREADS 64
#define CODES 16384 /* power of two */

static int out = -1;
static useconds_t tick_us = 1000;
static mach_port_t me;

static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_UPTIME_RAW); }

/* ---- Output: one buffer, written once per tick, after every thread runs again ---- */
static char buf[1 << 20];
static size_t used;
static void flush(void) { if (used) (void)!write(out, buf, used); used = 0; }
#define PUT(...) do { if (used > sizeof buf - 8192) flush(); used += (size_t)snprintf(buf + used, 8192, __VA_ARGS__); } while (0)

/* ---- CPython's frame list ---- */
/* The part of _Py_DebugOffsets used here, by its place in pycore_debug_offsets.h; each entry is one uint64. The order
   changes between Python versions. For a new one, count the entries in that header and add a row. */
enum { O_VERSION = 1, O_INTERPRETERS = 5, O_INTERP_THREADS = 9, O_TS_NEXT = 24, O_TS_FRAME = 26 };
struct places { unsigned version; int ts_native_id, f_previous, f_executable, f_owner, code_filename, code_qualname, code_line, str_length, str_header; };
static const struct places known[] = {{0x030e, 28, 32, 33, 36, 40, 42, 44, 79, 80}, {0x030f, 31, 40, 41, 44, 48, 50, 52, 91, 92}};
static const struct places *at_;
static const uint64_t *offsets;
static size_t unicode_data; /* sizeof(PyASCIIObject) */
static uint64_t unicode_len;

/* A read that fails in place of crashing when the address is not mapped. */
static int peek(uint64_t from, void *to, size_t n) {
    vm_size_t got = 0;
    return from > 4096 && vm_read_overwrite(mach_task_self(), from, n, (vm_address_t)to, &got) == KERN_SUCCESS && got == n;
}
static uint64_t word(uint64_t at) { uint64_t v = 0; return peek(at, &v, 8) ? v : 0; }

static struct { uint64_t code, name, file; int line, id; } codes[CODES];
static int code_count;
static int fresh[MAX_THREADS * MAX_PY], fresh_count; /* slots to describe after the threads run again */
static char fresh_text[4096][512];

static void text(uint64_t s, char *to, size_t cap) {
    uint64_t n = word(s + unicode_len);
    if (n >= cap) n = cap - 1;
    if (!peek(s + unicode_data, to, n)) n = 0;
    to[n] = 0;
    for (char *c = to; *c; c++) if (*c == '\n' || *c == '\t') *c = ' ';
}

/* The id of a code object. An address can be used again after an import, so the name and line are compared too. */
static int code_id(uint64_t code) {
    struct { uint64_t file, name; int line; } k;
    int line = 0;
    k.file = word(code + offsets[at_->code_filename]);
    k.name = word(code + offsets[at_->code_qualname]);
    if (!k.file || !k.name || !peek(code + offsets[at_->code_line], &line, 4)) return -1;
    for (size_t h = (code >> 4) & (CODES - 1), i = 0; i < CODES; i++, h = (h + 1) & (CODES - 1)) {
        if (codes[h].id && codes[h].code == code && codes[h].name == k.name && codes[h].file == k.file && codes[h].line == line) return codes[h].id;
        if (codes[h].id) continue;
        if (code_count >= CODES / 2 || fresh_count >= 4096) return -1;
        codes[h].code = code; codes[h].name = k.name; codes[h].file = k.file; codes[h].line = line; codes[h].id = ++code_count;
        char *t = fresh_text[fresh_count];
        text(k.name, t, 200);
        strcat(t, "\t");
        text(k.file, t + strlen(t), 300);
        fresh[fresh_count++] = (int)h;
        return codes[h].id;
    }
    return -1;
}

static void find_python(void) {
    const uint64_t *r = dlsym(RTLD_DEFAULT, "_PyRuntime");
    if (!r || memcmp(r, "xdebugpy", 8)) return;
    for (size_t i = 0; i < sizeof known / sizeof *known; i++) if (known[i].version == r[O_VERSION] >> 16) at_ = &known[i];
    if (!at_) return;
    unicode_len = r[at_->str_length]; unicode_data = r[at_->str_header];
    offsets = r;
}

/* The python frames of thread `tid`, leaf first; 0 marks where C code called Python. */
static int python_stack(uint64_t tid, int is_only, int *ids) {
    if (!offsets) return 0;
    uint64_t interp = word((uint64_t)offsets + offsets[O_INTERPRETERS]);
    if (!interp) return 0;
    uint64_t ts = word(interp + offsets[O_INTERP_THREADS]);
    while (ts && word(ts + offsets[at_->ts_native_id]) != tid) {
        uint64_t next = word(ts + offsets[O_TS_NEXT]);
        if (!next && is_only) break;
        ts = next;
    }
    if (!ts) return 0;
    uint64_t frame = word(ts + offsets[O_TS_FRAME]);
    int n = 0;
    while (frame && n < MAX_PY) {
        unsigned char f[96];
        if (!peek(frame, f, sizeof f)) break;
        uint64_t code = *(uint64_t *)(f + offsets[at_->f_executable]) & ~(uint64_t)3;
        int owner = f[offsets[at_->f_owner]];
        ids[n++] = owner >= 3 ? 0 : code_id(code);
        frame = *(uint64_t *)(f + offsets[at_->f_previous]);
    }
    return n;
}

/* ---- One tick ---- */
static struct { uint64_t tid, cpu; } last[MAX_THREADS];
static struct { uint64_t time, tid, cpu; int running, native, py, ids[MAX_PY]; uint64_t pcs[MAX_NATIVE]; } hit[MAX_THREADS];

static uint64_t cpu_since(uint64_t tid, uint64_t total) {
    int free_slot = -1;
    for (int i = 0; i < MAX_THREADS; i++) {
        if (last[i].tid == tid) { uint64_t d = total - last[i].cpu; last[i].cpu = total; return d; }
        if (!last[i].tid && free_slot < 0) free_slot = i;
    }
    if (free_slot >= 0) { last[free_slot].tid = tid; last[free_slot].cpu = total; }
    return total;
}

static void tick(void) {
    thread_act_array_t threads;
    mach_msg_type_number_t count;
    if (task_threads(mach_task_self(), &threads, &count)) return;
    if (!offsets) find_python();
    int hits = 0;
    fresh_count = 0;
    for (unsigned i = 0; i < count; i++) {
        mach_port_t t = threads[i];
        if (t != me && hits < MAX_THREADS) {
            thread_identifier_info_data_t id;
            mach_msg_type_number_t n = THREAD_IDENTIFIER_INFO_COUNT;
            uint64_t top = 0;
            pthread_t p = pthread_from_mach_thread_np(t);
            if (p) top = (uint64_t)pthread_get_stackaddr_np(p);
            if (!thread_info(t, THREAD_IDENTIFIER_INFO, (thread_info_t)&id, &n) && !thread_suspend(t)) {
                arm_thread_state64_t s;
                n = ARM_THREAD_STATE64_COUNT;
                kern_return_t ok = thread_get_state(t, ARM_THREAD_STATE64, (thread_state_t)&s, &n);
                thread_basic_info_data_t b;
                n = THREAD_BASIC_INFO_COUNT;
                ok |= thread_info(t, THREAD_BASIC_INFO, (thread_info_t)&b, &n);
                if (!ok) {
                    __typeof__(hit[0]) *h = &hit[hits++];
                    h->time = now(); h->tid = id.thread_id; h->running = b.run_state == TH_STATE_RUNNING;
                    h->cpu = (uint64_t)(b.user_time.seconds + b.system_time.seconds) * 1000000 + b.user_time.microseconds + b.system_time.microseconds;
                    h->native = 0;
                    h->pcs[h->native++] = arm_thread_state64_get_pc(s);
                    uint64_t lr = arm_thread_state64_get_lr(s) & 0x7fffffffffff, fp = arm_thread_state64_get_fp(s), sp = arm_thread_state64_get_sp(s);
                    uint64_t low = sp; /* 0 in a thread that has not run yet */
                    int first = 1;
                    while (low > 4096 && fp >= low && fp + 16 <= top && !(fp & 7) && h->native < MAX_NATIVE) {
                        uint64_t next = ((uint64_t *)fp)[0], ret = ((uint64_t *)fp)[1] & 0x7fffffffffff;
                        /* A leaf that made no frame of its own: its caller is only in the link register. */
                        if (first && lr != ret) h->pcs[h->native++] = lr | (1ull << 63);
                        first = 0;
                        if (!ret) break;
                        h->pcs[h->native++] = ret;
                        low = fp + 16;
                        fp = next;
                    }
                    h->py = python_stack(h->tid, count == 2, h->ids);
                }
                thread_resume(t);
            }
        }
        mach_port_deallocate(mach_task_self(), t);
    }
    vm_deallocate(mach_task_self(), (vm_address_t)threads, count * sizeof *threads);
    for (int i = 0; i < fresh_count; i++) PUT("C %d %d %s\n", codes[fresh[i]].id, codes[fresh[i]].line, fresh_text[i]);
    for (int i = 0; i < hits; i++) {
        PUT("S %llu %llu %llu %d ", hit[i].time, hit[i].tid, cpu_since(hit[i].tid, hit[i].cpu), hit[i].running);
        for (int k = 0; k < hit[i].native; k++) PUT(k ? ",%llx" : "%llx", hit[i].pcs[k]);
        PUT("|");
        for (int k = 0; k < hit[i].py; k++) if (hit[i].ids[k]) PUT(k ? ",%d" : "%d", hit[i].ids[k]); else PUT(k ? ",-" : "-");
        PUT("\n");
    }
    flush();
}

static void *loop(void *arg) {
    (void)arg;
    me = mach_thread_self();
    pthread_setname_np("stacksampler");
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
    uint64_t next = now();
    for (;;) {
        tick();
        next += tick_us * 1000ull;
        uint64_t t = now();
        if (next > t) usleep((useconds_t)((next - t) / 1000)); else next = t;
    }
    return NULL;
}

static void image(const struct mach_header *h, intptr_t slide) {
    (void)slide;
    Dl_info d;
    char line[1200];
    if (out >= 0 && dladdr(h, &d)) (void)!write(out, line, (size_t)snprintf(line, sizeof line, "I %llx %s\n", (uint64_t)h, d.dli_fname));
}

static void begin(void) {
    const char *dir = getenv("STACKS_OUT");
    if (!dir) return;
    if (getenv("STACKS_US")) tick_us = (useconds_t)atoi(getenv("STACKS_US"));
    char name[1024];
    snprintf(name, sizeof name, "%s/%d.txt", dir, getpid());
    out = open(name, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
    if (out < 0) return;
    used = 0;
    memset(last, 0, sizeof last);
    PUT("P %llu %d %d %s\n", now(), getpid(), getppid(), getprogname());
    flush();
    pthread_t t;
    pthread_create(&t, NULL, loop, NULL);
    pthread_detach(t);
}

static void after_fork(void) {
    if (out >= 0) close(out);
    out = -1;
    code_count = 0;
    memset(codes, 0, sizeof codes);
    begin();
    for (uint32_t i = 0; i < _dyld_image_count(); i++) image(_dyld_get_image_header(i), 0);
}

__attribute__((constructor)) static void start(void) {
    begin();
    if (out < 0) return;
    _dyld_register_func_for_add_image(image);
    pthread_atfork(NULL, NULL, after_fork);
}
