// Draws a video from its shot list.
//   node render.mjs <video.mjs> <captures> --sheet   cover and end card, then the first and last frame of each shot; the cover at feed size (seconds)
//   node render.mjs <video.mjs> <captures> --review  <captures>/review: a frame each half second, each join at 10 frames a second, phone size, motion.txt
//   node render.mjs <video.mjs> <captures> --at 3,3.2,3.4   chosen times
//   node render.mjs <video.mjs> <captures>           <video>.mp4 and <video>-cover.png beside video.mjs, and <video>-x.mp4 when the first is over 10 MB
import { spawnSync } from 'node:child_process';
import http from 'node:http'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { chromium } from './browser.mjs';
const [file, cap, flag, times] = process.argv.slice(2), FPS = 60, WORKERS = 5, kit = import.meta.dirname;
if (!file || !cap) { console.error('usage: node render.mjs <video.mjs> <captures> [--sheet | --review | --at t,t]'); process.exit(1); }
const type = { '.html': 'text/html', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url), p = u === '/' ? path.join(kit, 'stage.html') : u === '/video.mjs' ? path.resolve(file) : u.startsWith('/kit/') ? path.join(kit, u.slice(5)) : path.join(cap, u.slice(5));
  if (!fs.existsSync(p)) return r.writeHead(404).end(); r.setHeader('Content-Type', type[path.extname(p)] ?? 'application/octet-stream'); fs.createReadStream(p).pipe(r);
}).listen(0, '127.0.0.1');
await new Promise(k => srv.once('listening', k));
const b = await chromium.launch({ args: ['--use-mock-keychain', '--password-store=basic'] }), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'reply-video-'));
const run = (...a) => { const r = spawnSync('ffmpeg', ['-v', 'error', '-y', ...a.map(String)], { stdio: 'inherit' }); if (r.status) throw Error('ffmpeg failed'); };
const open = async () => {
  const p = await b.newPage({ viewport: { width: 1440, height: 1080 } }); let fail; const err = new Promise((_, j) => { fail = j; });
  p.on('pageerror', fail); await p.goto(`http://127.0.0.1:${srv.address().port}/`); await Promise.race([p.waitForFunction('window.ready'), err]); err.catch(() => {});
  // The fast PNG encoder is lossless and about four times faster than page.screenshot.
  const cdp = await p.context().newCDPSession(p); p.snap = async f => fs.writeFileSync(f, Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true })).data, 'base64'));
  return p;
};
let code = 0;
try {
  const first = await open(), info = await first.evaluate('info'), base = path.resolve(file).replace(/\.mjs$/, '');
  console.log(`${info.total.toFixed(1)}s, shots start at ${info.starts.map(x => x.toFixed(1)).join(' ')}`);
  // `stills` stand in for motion on the sheet and in the review, never in the video.
  if (!flag) info.planned.forEach(x => info.bad.push(`the motion "${x}" is not captured, only its stills`));
  info.bad.forEach(x => console.error('FIX: ' + x)); code = info.bad.length ? 1 : 0;
  const m = flag !== '--at' && await first.evaluate('motion()'), s1 = x => x.toFixed(1);
  if (m) { if (!(m.first <= 1.05)) console.error(`LOOK: nothing moves until ${m.first?.toFixed(1) ?? 'the end'}s. In the feed it looks like a photo: start with motion, or give shot 1 a slow push with \`from\``); m.still.filter(([a, z]) => z - a > 1.5).forEach(x => console.error(`LOOK: the picture is still from ${x.map(s1).join(' to ')}s`)); }
  if (m) {
    console.log(`first touch at ${info.touch === null ? 'never' : s1(info.touch) + 's'}, payoff complete at ${info.payoff === null ? 'unknown: put payoff: true on its shot' : s1(info.payoff) + 's'}`);
    if (!(info.touch !== null && info.touch <= 1.8)) console.error('LOOK: nobody touches the product in the first 1.8s. More than half of the viewers leave before 5s: open with the hand on the thing');
    if (info.payoff > 5.5) console.error(`LOOK: the payoff is complete at ${s1(info.payoff)}s. Most viewers have left: aim for 5s`);
  }
  const name = i => path.join(tmp, String(i).padStart(5, '0') + '.png');
  if (flag === '--review') {
    const out = path.join(cap, 'review'), stamp = v => first.evaluate(v => { const e = document.querySelector('#stamp'); e.style.display = v ? 'block' : 'none'; e.textContent = v; }, v);
    fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out);
    const sheet = async (list, cols, w, to, label = true) => { for (const [i, t] of list.entries()) { await first.evaluate(t => render(t), t); await stamp(label ? t.toFixed(1) + ' s' : ''); await first.snap(name(i)); } run('-start_number', 0, '-i', path.join(tmp, '%05d.png'), '-frames:v', 1, '-vf', `scale=${w}:-1,tile=${cols}x${Math.ceil(list.length / cols)}:padding=6:color=gray`, path.join(out, to)); for (const i of list.keys()) fs.rmSync(name(i)); };
    const half = Array.from({ length: Math.ceil(info.total * 2) }, (_, i) => i / 2);
    for (let i = 0; i < half.length; i += 16) await sheet(half.slice(i, i + 16), 4, 480, `time-${i / 16 + 1}.png`);
    const joins = [...info.starts, info.end].map(t => Array.from({ length: 8 }, (_, i) => Math.max(0, t - .1) + i / 10));
    for (let i = 0; i < joins.length; i += 6) await sheet(joins.slice(i, i + 6).flat(), 8, 240, `joins-${i / 6 + 1}.png`);
    await sheet([0, info.starts[0] + .3, info.total / 2, info.total * .75], 4, 360, 'phone.png', false);
    fs.writeFileSync(path.join(out, 'motion.txt'), `Length ${s1(info.total)} s. Shots start at ${info.starts.map(s1).join(', ')}. End card at ${s1(info.end)}.\nThe picture first moves inside a shot at ${m.first === null ? 'never' : s1(m.first) + ' s'} (cuts and captions do not count, a pointer does).\nStill picture:\n${m.still.map(([a, z]) => `  ${s1(a)} to ${s1(z)} s (${(z - a).toFixed(2)} s)`).join('\n')}\n`);
    console.log(fs.readdirSync(out).map(f => path.join(out, f)).join('\n'));
  } else if (flag) {
    const list = flag === '--at' ? times.split(',').map(Number) : info.sheet, out = path.join(cap, path.basename(base) + (flag === '--at' ? '-at.png' : '-sheet.png'));
    // The feed image has no guide; the sheet shows where X's controls start.
    if (flag === '--sheet') { await first.evaluate(t => render(t), 0); await first.snap(path.join(tmp, 'feed.png')); await first.evaluate(() => { document.querySelector('#guide').style.display = 'block'; }); }
    for (const [i, t] of list.entries()) { await first.evaluate(t => render(t), t); await first.snap(name(i)); }
    run('-i', path.join(tmp, '%05d.png'), '-vf', flag === '--sheet' ? `scale=480:-1,tile=4x${Math.ceil(list.length / 4)}:padding=6:color=gray` : `scale=640:-1,tile=3x${Math.ceil(list.length / 3)}:padding=6:color=gray`, '-frames:v', 1, out); console.log(out);
    if (flag === '--sheet') { const s = out.replace('-sheet', '-feed'); run('-i', path.join(tmp, 'feed.png'), '-vf', 'scale=360:-1', s); console.log(s); }
  } else if (!code) {
    const n = Math.round(info.total * FPS);
    await Promise.all(Array.from({ length: WORKERS }, async (_, w) => {
      const p = w ? await open() : first; let prev, pf;
      for (let i = Math.floor(n * w / WORKERS); i < Math.floor(n * (w + 1) / WORKERS); i++) {
        const key = await p.evaluate(t => render(t), i / FPS);
        if (key === prev) fs.linkSync(pf, name(i)); else { await p.snap(name(i)); pf = name(i); }
        prev = key;
      }
    }));
    fs.copyFileSync(name(0), base + '-cover.png');
    // PNG frames and bt709 tags keep white white; JPEG frames tint it and flicker.
    run('-framerate', FPS, '-i', path.join(tmp, '%05d.png'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'medium', '-crf', 15, '-movflags', '+faststart', base + '.mp4');
    const mb = f => (fs.statSync(f).size / 1e6).toFixed(1) + ' MB', x = base + '-x.mp4'; fs.rmSync(x, { force: true });
    console.log(`${base}.mp4 ${mb(base + '.mp4')}\n${base}-cover.png`);
    // Claude in Chrome refuses an upload over 10 MB.
    if (fs.statSync(base + '.mp4').size > 9.8e6) { const rate = Math.floor(9e6 * 8 / info.total / 1000) + 'k', two = n => ['-i', base + '.mp4', '-c:v', 'libx264', '-preset', 'slow', '-b:v', rate, '-pass', n, '-passlogfile', path.join(tmp, 'two')]; run(...two(1), '-f', 'null', '/dev/null'); run(...two(2), '-movflags', '+faststart', x); console.log(`${x} ${mb(x)}: use this one for the upload`); }
  } else console.error('No video made. Correct the lines above.');
} catch (e) { console.error(e.message ?? e); code = 1; }
finally { await b.close(); srv.close(); fs.rmSync(tmp, { recursive: true, force: true }); }
process.exit(code);
