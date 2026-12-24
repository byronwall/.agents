#include <stdint.h>
#include <stddef.h>
/* Only what Blood has no call for. Every symbol starts with lane_ (package.blood allows that prefix). */
uint64_t lane_sum(const uint8_t *p, size_t n) { uint64_t s = 0; for (size_t i = 0; i < n; i++) s += p[i]; return s; }
