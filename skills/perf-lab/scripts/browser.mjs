#!/usr/bin/env node
/* Times one action in a real page, from the input event to the frame that shows the result. An arm for `perf.py run`:

     perf.py run FOLDER --arm before='node browser.mjs http://localhost:5173 --ready ".row" --click "#sort" --until "document.querySelector(\".row\").textContent===\"A\""' --arm after=... --metric action_ms

   --ready JS|CSS   wait for this before the action       --click CSS   a real mouse click (or --do JS)
   --until JS       true when the result is in the page   --repeat N --reset JS   repeat; reports the first and the later ones apart
   --size 1480x900  --slow 4 (CPU slowdown)  --show JS (text to print, so the outputs can be compared)

   Prints PERF {load_ms, action_ms, again_ms, longest_task_ms, blocked_ms, heap_mb}. action_ms is the first time, again_ms the
   median of the later ones. Under `perf.py stacks` it also records the page's JavaScript for the flame graphs. Use production builds. */
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
const s = { type: 'string' };
const { values: o, positionals: [url] } = parseArgs({ allowPositionals: true, options: { ready: s, click: s, do: s, until: s, reset: s, show: s, repeat: { ...s, default: '1' }, size: { ...s, default: '1480x900' }, slow: s, timeout: { ...s, default: '30' } } });
if (!url) { console.error('usage: browser.mjs URL --click CSS --until JS'); process.exit(2); }
const die = m => { console.error(m); chrome?.kill('SIGKILL'); process.exitCode = 1; setTimeout(() => process.exit(1), 50); throw new Error(m); };

const cache = join(homedir(), 'Library/Caches/ms-playwright');
const shells = existsSync(cache) ? readdirSync(cache).filter(d => d.startsWith('chromium_headless_shell-')).sort((a, b) => b.split('-')[1] - a.split('-')[1]) : [];
const bin = process.env.CHROME ?? shells.flatMap(d => readdirSync(join(cache, d)).map(x => join(cache, d, x, 'chrome-headless-shell'))).find(existsSync) ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const dir = mkdtempSync(join(tmpdir(), 'perf-lab-chrome-')), env = { ...process.env };
delete env.DYLD_INSERT_LIBRARIES; delete env.NODE_OPTIONS;
var chrome = spawn(bin, ['--headless', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--use-mock-keychain', '--password-store=basic', '--no-first-run', `--window-size=${o.size.replace('x', ',')}`, 'about:blank'], { env, stdio: ['ignore', 'ignore', 'pipe'] });
const ws = await new Promise((ok, no) => { let t = ''; chrome.stderr.on('data', d => { const m = (t += d).match(/ws:\/\/\S+/); if (m) ok(m[0]); }); chrome.on('exit', () => no(new Error('Chrome did not start: ' + t.slice(-300)))); });
const sock = new WebSocket(ws), wait = new Map(); let n = 0;
await new Promise(r => sock.onopen = r);
sock.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const [ok, no] = wait.get(m.id); wait.delete(m.id); m.error ? no(new Error(m.error.message)) : ok(m.result); } };
const send = (method, params = {}, sessionId) => new Promise((ok, no) => { wait.set(++n, [ok, no]); sock.send(JSON.stringify({ id: n, method, params, sessionId })); });
const { targetInfos } = await send('Target.getTargets'), { sessionId } = await send('Target.attachToTarget', { targetId: targetInfos.find(t => t.type === 'page').targetId, flatten: true });
const cdp = (m, p) => send(m, p, sessionId);
const js = async expression => { const r = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) die(`in the page: ${r.exceptionDetails.exception?.description ?? r.exceptionDetails.text}\n${expression.slice(0, 200)}`); return r.result.value; };
const cond = c => /[()=!<>]/.test(c) ? c : `document.querySelector(${JSON.stringify(c)})`;
// Resolves with the time of the frame after the condition holds. setTimeout and not requestAnimationFrame, which a hidden page slows down.
const until = c => js(`new Promise((ok,no)=>{const end=performance.now()+${o.timeout * 1000};(function f(){let v;try{v=${cond(c)}}catch{}if(v)requestAnimationFrame(()=>{const m=new MessageChannel;m.port1.onmessage=()=>ok(performance.now());m.port2.postMessage(0)});else if(performance.now()>end)no(new Error('not true after ${o.timeout} s'));else setTimeout(f,0)})()})`);

const [width, height] = o.size.split('x').map(Number);
await cdp('Page.enable'); await cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
if (o.slow) await cdp('Emulation.setCPUThrottlingRate', { rate: +o.slow });
await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `window.__long=[];new PerformanceObserver(l=>{for(const e of l.getEntries())__long.push([e.startTime,e.duration])}).observe({type:'longtask',buffered:true});for(const t of ['pointerdown'])addEventListener(t,()=>{window.__t0=performance.now()},true)` });
const record = process.env.STACKS_OUT;
if (record) { await cdp('Profiler.enable'); await cdp('Profiler.setSamplingInterval', { interval: 200 }); await cdp('Profiler.start'); }
const nav = await cdp('Page.navigate', { url }); if (nav.errorText) die(`${url}: ${nav.errorText}`);
const load = await until(`document.readyState==='complete'&&(${cond(o.ready ?? 'body')})`), out = { load_ms: load }, times = [];
if (o.click || o.do) {
  if (!o.until) die('--until is needed, to know when the action is done');
  if (await js(`!!(${cond(o.until)})`)) die('--until is already true before the action, so nothing would be measured');
  await js('__long.length=0');
  for (let i = 0; i < +o.repeat; i++) {
    if (o.click) {
      const p = await js(`(()=>{const e=document.querySelector(${JSON.stringify(o.click)});if(!e)throw new Error('--click matches nothing');e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`), at = { x: p[0], y: p[1], button: 'left', clickCount: 1 };
      await cdp('Input.dispatchMouseEvent', { ...at, type: 'mouseMoved', button: 'none' }); await js('window.__t0=0');
      const done = until(o.until); cdp('Input.dispatchMouseEvent', { ...at, type: 'mousePressed' }); cdp('Input.dispatchMouseEvent', { ...at, type: 'mouseReleased' });
      const t = await done; times.push(t - await js('__t0'));
    } else { await js(`window.__t0=performance.now();void(async()=>{${o.do}})()`); const t = await until(o.until); times.push(t - await js('__t0')); }
    if (i + 1 < +o.repeat) { if (!o.reset) die('--repeat needs --reset, to undo the action between runs'); await js(`void(()=>{${o.reset}})()`); await until(`!(${cond(o.until)})`); }
  }
  out.action_ms = times[0]; if (times.length > 1) { const l = times.slice(1).sort((a, b) => a - b); out.again_ms = l[l.length >> 1]; }
}
await js('new Promise(r=>setTimeout(r,60))');
const long = await js('__long.map(x=>x[1])');
out.longest_task_ms = Math.max(0, ...long); out.blocked_ms = long.reduce((a, d) => a + d - 50, 0);
if (record) writeFileSync(join(record, `CPU.page.0.${900000 + process.pid % 90000}.0.0.cpuprofile`), JSON.stringify((await cdp('Profiler.stop')).profile));
await cdp('HeapProfiler.enable'); await cdp('HeapProfiler.collectGarbage');
out.heap_mb = (await cdp('Runtime.getHeapUsage')).usedSize / 1e6;
if (o.show) console.log(await js(o.show));
console.log('PERF ' + JSON.stringify(Object.fromEntries(Object.entries(out).map(([k, v]) => [k, +v.toFixed(2)]))));
const gone = new Promise(r => chrome.on('exit', r)); send('Browser.close').catch(() => {}); await gone; rmSync(dir, { recursive: true, force: true, maxRetries: 5 }); process.exit(0);
