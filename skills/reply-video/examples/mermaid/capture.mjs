// node capture.mjs <captures>
import fs from 'node:fs';
import { start } from '../../kit/capture.mjs';
const k = await start('https://draftably.dev/play', process.argv[2]), { page: p } = k;
const mmd = fs.readFileSync(new URL('./checkout.mmd', import.meta.url), 'utf8').trimEnd();
await p.getByText('New', { exact: false }).first().click(); await p.waitForTimeout(1200);
await p.focus('.play-split'); for (let i = 0; i < 3; i++) await p.keyboard.press('ArrowRight');
await p.click('.cm-content'); await p.keyboard.press('Meta+A'); await p.keyboard.press('Backspace'); await p.waitForTimeout(1500);

// The site converts on paste, so hold the redraw while the Mermaid is on screen.
await k.hold();
await p.evaluate(t => { const d = new DataTransfer(); d.setData('text/plain', t); document.activeElement.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }, mmd);
await p.waitForTimeout(40); await k.shot('paste'); await k.lines('paste');
await p.evaluate(() => { const n = Date.now, t = n() - 2500; Date.now = () => t; window.__now = n; });
await k.release(); await p.evaluate(() => { Date.now = window.__now; });
await k.shot('conv'); await k.lines('conv'); await k.rect('source', '.play-source'); await k.rect('diagram', '.play-diagram');

const box = p.locator('.diagram-stage text').filter({ hasText: 'Shipping' }).first(), r = await box.boundingBox();
const zoom = await p.evaluate(() => +document.querySelector('.diagram-stage').style.transform.match(/scale\(([\d.]+)/)[1]);
const from = [r.x + r.width / 2, r.y + r.height / 2 + 4];
await k.drag('drag', from, [from[0] + 180 * zoom, from[1]]);
await p.mouse.move(from[0] + 240, from[1] + 330); await p.waitForTimeout(600); await k.shot('rest'); await k.lines('rest');

// Change the layout line. Hold the redraw, because half a word shows an error.
const L = (await k.lines('rest')).find(l => l.text.startsWith('layout root')), c = L.ch.at(-1);
await p.mouse.click(c[0] + c[2] + 30, c[1] + 8); await p.keyboard.press('End');
for (let i = 0; i < 'flow direction=down'.length; i++) await p.keyboard.press('Shift+ArrowLeft');
await p.mouse.move(700, 800); await k.hold(); await k.type('seq', 'sequence'); await k.lines('typed');
await k.release(); await p.keyboard.press('Escape'); await p.getByLabel('Fit to view').click(); await p.mouse.move(700, 800); await p.waitForTimeout(900);
await k.shot('done'); await k.lines('done');
await k.done();
