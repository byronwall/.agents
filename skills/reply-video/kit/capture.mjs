// Photographs a live page as sharp still states, plus one image per step of a drag or a typed word.
// See examples/mermaid/capture.mjs.
import fs from 'node:fs'; import path from 'node:path';
import { chromium } from './browser.mjs';

export async function start(url, out, { size = [1280, 752], scale = 3, css = '', args = [], add = false, ...ctx } = {}) {
  fs.mkdirSync(out, { recursive: true });
  // `add` keeps the places and frames of an earlier run in the same folder. save() runs after each step, so a late failure loses nothing.
  const file = path.join(out, 'geo.json'), old = add && fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : {};
  const geo = { page: size, scale, rects: { ...old.rects }, lines: { ...old.lines }, frames: { ...old.frames } }, save = () => fs.writeFileSync(file, JSON.stringify(geo));
  if (old.page && (old.page.join() !== size.join() || old.scale !== scale)) throw Error(`add: the earlier run used ${old.page} at ${old.scale}x`);
  const b = await chromium.launch({ args: ['--use-mock-keychain', '--password-store=basic', ...args] });
  const page = await (await b.newContext({ viewport: { width: size[0], height: size[1] }, deviceScaleFactor: scale, ...ctx })).newPage();
  await page.goto(url); await page.waitForTimeout(2500);
  // A blinking caret makes two photographs of one state differ.
  await page.addStyleTag({ content: '[role=tooltip]{visibility:hidden!important}*{caret-color:transparent}.cm-cursorLayer{animation:none!important}' + css });
  const shot = n => page.screenshot({ path: path.join(out, n + '.png') });
  const seq = async (name, n, step) => { const cursor = []; for (let i = 0; i < n; i++) { const c = await step(i); if (c) cursor.push(c); await shot(`${name}-${String(i).padStart(3, '0')}`); } geo.frames[name] = { n, ...(cursor.length && { cursor }) }; save(); };
  const ease = t => t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
  return {
    page, geo, shot,
    // Any other motion: seq(name, n, step) calls step(i), then takes one image. Return [x, y] from step to move the pointer.
    seq,
    // Where something is, for views, crops, marks and the pointer.
    rect: async (name, sel) => { const r = await (typeof sel === 'string' ? page.locator(sel).first() : sel).boundingBox(); if (!r) throw Error(`${name}: not on the page`); geo.rects[name] = [r.x, r.y, r.width, r.height]; save(); return geo.rects[name]; },
    // The text and the place of each character, for a morph or a mark on a line.
    lines: async (name, sel = '.cm-line') => { geo.lines[name] = await page.evaluate(sel => [...document.querySelectorAll(sel)].map(l => {
      const w = document.createTreeWalker(l, NodeFilter.SHOW_TEXT), ch = []; let n;
      while ((n = w.nextNode())) for (let i = 0; i < n.length; i++) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const q = r.getBoundingClientRect(); ch.push([q.x, q.y, q.width, q.height]); }
      return { text: l.textContent, ch };
    }), sel); save(); return geo.lines[name]; },
    // Press at `from`, move to `to`, release. The pointer path is saved with the frames. A list of points in `to` gives one smooth path through them.
    // check(i) runs on each frame before its image: use it to measure a claim. stills: true saves only name-0 to name-4, for the story sheet.
    drag: async (name, from, to, n = 72, { check, stills } = {}) => {
      const P = Array.isArray(to[0]) ? [from, from, ...to, to.at(-1)] : null, at = i => {
        const e = i / (n - 1); if (!P) return from.map((v, j) => v + (to[j] - v) * ease(e));
        const t = (e - Math.sin(2 * Math.PI * e) / (2 * Math.PI) * .75) * to.length, j = Math.min(to.length - 1, Math.floor(t)), u = t - j, [a, b, c, d] = P.slice(j, j + 4);
        return from.map((_, q) => .5 * (2 * b[q] + (c[q] - a[q]) * u + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * u * u + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * u ** 3)); };
      await page.mouse.move(...from); await page.waitForTimeout(300); await page.mouse.down();
      const step = async i => { const p = at(i); await page.mouse.move(...p); await page.waitForTimeout(40); await check?.(i); return p; };
      if (stills) for (let i = 0; i < n; i++) { await step(i); if (i * 4 % (n - 1) < 4) await shot(`${name}-${Math.floor(i * 4 / (n - 1))}`); } else await seq(name, n, step);
      await page.mouse.up(); await page.waitForTimeout(1000);
    },
    type: (name, text) => seq(name, text.length + 1, async i => { if (i) await page.keyboard.insertText(text[i - 1]); await page.waitForTimeout(30); }),
    // Queue the page's short timers, so a redraw waits until release(). Use it to photograph a state the page skips past.
    hold: () => page.evaluate(() => { const s = window.setTimeout; window.__held = []; window.__rel = () => { window.setTimeout = s; window.__held.forEach(f => f()); }; window.setTimeout = (f, d, ...a) => typeof f === 'function' && d >= 50 && d <= 600 ? (window.__held.push(() => f(...a)), 0) : s(f, d, ...a); }),
    release: async () => { await page.evaluate(() => window.__rel()); await page.waitForTimeout(1500); },
    done: async () => { save(); await b.close(); console.log(`${out}: ${Object.entries(geo.frames).map(([k, v]) => `${k} x${v.n}`).join(', ')}; rects ${Object.keys(geo.rects).join(', ')}`); },
  };
}
