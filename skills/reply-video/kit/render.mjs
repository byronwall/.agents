// Draws a video from its shot list.
//   node render.mjs <video.mjs> <captures> --sheet   one frame per shot plus the cover at feed size (seconds)
//   node render.mjs <video.mjs> <captures> --at 3,3.2,3.4   chosen times
//   node render.mjs <video.mjs> <captures>           <video>.mp4 and <video>-cover.png beside video.mjs
import { spawnSync } from 'node:child_process';
import http from 'node:http'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { chromium } from './browser.mjs';
const [file, cap, flag, times] = process.argv.slice(2), FPS = 60, WORKERS = 5, kit = import.meta.dirname;
if (!file || !cap) { console.error('usage: node render.mjs <video.mjs> <captures> [--sheet | --at t,t]'); process.exit(1); }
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
  p.on('pageerror', fail); await p.goto(`http://127.0.0.1:${srv.address().port}/`); await Promise.race([p.waitForFunction('window.ready'), err]); err.catch(() => {}); return p;
};
let code = 0;
try {
  const first = await open(), info = await first.evaluate('info'), base = path.resolve(file).replace(/\.mjs$/, '');
  console.log(`${info.total.toFixed(1)}s, shots start at ${info.starts.map(x => x.toFixed(1)).join(' ')}`);
  info.bad.forEach(x => console.error('FIX: ' + x)); code = info.bad.length ? 1 : 0;
  const name = i => path.join(tmp, String(i).padStart(5, '0') + '.png');
  if (flag) {
    const list = flag === '--at' ? times.split(',').map(Number) : info.sheet, out = path.join(cap, path.basename(base) + (flag === '--at' ? '-at.png' : '-sheet.png'));
    // The feed image has no guide; the sheet shows where X's controls start.
    if (flag === '--sheet') { await first.evaluate(t => render(t), 0); await first.screenshot({ path: path.join(tmp, 'feed.png') }); await first.evaluate(() => { document.querySelector('#guide').style.display = 'block'; }); }
    for (const [i, t] of list.entries()) { await first.evaluate(t => render(t), t); await first.screenshot({ path: name(i) }); }
    run('-i', path.join(tmp, '%05d.png'), '-vf', `scale=640:-1,tile=3x${Math.ceil(list.length / 3)}:padding=6:color=gray`, '-frames:v', 1, out); console.log(out);
    if (flag === '--sheet') { const s = out.replace('-sheet', '-feed'); run('-i', path.join(tmp, 'feed.png'), '-vf', 'scale=360:-1', s); console.log(s); }
  } else if (!code) {
    const n = Math.round(info.total * FPS);
    await Promise.all(Array.from({ length: WORKERS }, async (_, w) => {
      const p = w ? await open() : first; let prev, pf;
      for (let i = Math.floor(n * w / WORKERS); i < Math.floor(n * (w + 1) / WORKERS); i++) {
        const key = await p.evaluate(t => render(t), i / FPS);
        if (key === prev) fs.linkSync(pf, name(i)); else { await p.screenshot({ path: name(i) }); pf = name(i); }
        prev = key;
      }
    }));
    fs.copyFileSync(name(0), base + '-cover.png');
    // PNG frames and bt709 tags keep white white; JPEG frames tint it and flicker.
    run('-framerate', FPS, '-i', path.join(tmp, '%05d.png'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'medium', '-crf', 15, '-movflags', '+faststart', base + '.mp4');
    console.log(`${base}.mp4 ${(fs.statSync(base + '.mp4').size / 1e6).toFixed(1)} MB\n${base}-cover.png`);
  } else console.error('No video made. Correct the lines above.');
} catch (e) { console.error(e.message ?? e); code = 1; }
finally { await b.close(); srv.close(); fs.rmSync(tmp, { recursive: true, force: true }); }
process.exit(code);
