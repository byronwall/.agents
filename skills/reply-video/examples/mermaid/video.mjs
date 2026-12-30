const W = (la, a, na, lb, b = a, nb = 0) => [[la, a, na], [lb, b, nb]];
export default g => {
  const row = (set, a, b = a) => { const p = g.lines[set][a].ch[0], q = g.lines[set][b].ch.at(-1); return [60, p[1] - 1, 460, q[1] + q[3] - p[1] + 2]; };
  const at = (set, s) => g.lines[set].findIndex(l => l.text.startsWith(s)), code = [0, 134, 640];
  const layout = at('typed', 'layout root'), saved = at('rest', '# Layout');
  // Each edge line: from, arrow, label and to keep their words.
  const edges = [['Cart', 'checkout', 'Shipping'], ['Shipping', 'continue', 'Payment'], ['Payment', 'pay', 'Processing'], ['Processing', 'approved', 'Confirmed'], ['Processing', 'declined', 'Payment'], ['Shipping', 'back', 'Cart']].flatMap(([s, l, t], i) => {
    const m = g.lines.paste[2 + i].text, nth = m.slice(0, m.indexOf(`|${l}|`)).split(t).length - 1;
    return [W(2 + i, s, 0, 7 + i), W(2 + i, '-->', 0, 7 + i, '->'), W(2 + i, l, 0, 7 + i), W(2 + i, t, nth, 7 + i)];
  });
  return {
    brand: 'draftably',
    cover: { claim: 'Paste Mermaid. Get this.', panels: [{ img: 'rest', crop: [16, 174, 546, 471] }, { img: 'rest', crop: [806, 164, 362, 536] }] },
    shots: [
      { d: 1.5, img: 'paste', view: code, cap: 'Paste Mermaid', key: '⌘ V' },
      { d: 2.4, img: 'conv', cap: 'Get code you can read', marks: [{ box: row('conv', 2, 6), label: 'boxes', at: 1.15 }, { box: row('conv', 7, 12), label: 'arrows', at: 1.35 }, { box: row('conv', 13), label: 'layout', at: 1.55 }],
        morph: { from: 'paste', area: [0, 134, 562, 230], words: [W(0, 'TD', 0, 13, 'down'), W(8, '#dcfce7', 0, 1), W(8, '#16a34a', 0, 1), W(2, 'Cart', 1, 2, 'Cart', 1), W(2, 'Shipping details', 0, 3), W(3, 'Payment', 1, 4, 'Payment', 1), W(4, 'Processing', 1, 5, 'Processing', 1), W(5, 'Order confirmed', 0, 6), ...edges] } },
      { d: 1.5, img: 'conv', view: [0, 0, 1280], cap: 'And a clean layout' },
      { d: 2.3, frames: 'drag', view: [640, 132, 640], play: 1.3, cap: 'Drag a box. The lines follow.' },
      { d: 1.9, img: 'rest', view: { on: row('rest', saved, saved + 5), w: 610 }, cap: 'The move is saved as text' },
      { d: 1.6, frames: 'seq', view: { on: row('typed', layout), w: 560 }, at: .45, play: .6, cap: 'Change one line' },
      { d: 1.8, img: 'done', view: { on: [630, 235, 590, 340], w: 690 }, cap: 'It’s a sequence diagram' },
      { d: 1.9, img: 'done', view: [0, 0, 1280], cap: 'Same boxes. Same arrows. One syntax.' },
    ],
    end: { line: 'Paste your own. No sign-in.' },
  };
};
