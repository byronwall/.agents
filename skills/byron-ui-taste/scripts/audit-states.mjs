// Gate: controls show hover, pressed and pointer cursor. Keyboard focus shares the hover look with no ring.
// Text fields show their caret. Disabled and current items are exempt from the hover/focus comparison.
// usage: node audit-states.mjs <url> [<url> ...] [--ready css] [--within css] [--open css]... [--shots dir|none] [--width 1440] [--sample 3]
//
// It hovers each control with the real mouse and compares computed styles on the control, its children, and
// the row around it. It also finds controls that appear only on row hover, and checks that they show on
// keyboard focus and on touch screens. Pressed is read from the page's `:active` rules, so nothing is clicked.
// It ends with a CSS block built from the app's own tokens that fixes each miss.
//
// --within  check one region (the panel under design).
// --ready   wait for this selector before the audit, for an app that loads or scans first.
// --open    click this element (CSS or text=Label) to open a menu, dialog, or tab, then check only the
//           controls that appeared. Repeat for a nested menu.
// Network: the page loads normally. After load, non-GET requests are blocked and printed.
// Exit: 0 pass, 1 gate miss, 2 usage error. DEBUG=1 prints what changed on hover for each control.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { launch, loadPlaywright, STATE_CLASSES } from "./lib.mjs";

const o = { width: "1440", shots: "tmp/audit-states", sample: "3", wait: "800", within: "" };
const opens = [];
const urls = [];
for (let a = process.argv.slice(2), i = 0; i < a.length; i++) {
  if (a[i] === "--open") opens.push(a[++i]);
  else if (a[i].startsWith("--")) o[a[i].slice(2)] = a[++i];
  else urls.push(a[i]);
}
if (!urls.length) {
  console.log("usage: node audit-states.mjs <url> [<url> ...] [--ready css] [--within css] [--open css]... [--shots dir|none] [--width 1440] [--sample 3]");
  process.exit(2);
}

const pw = loadPlaywright();
const browser = await launch(pw);
const viewport = { width: +o.width, height: 900 };
let loading = true;
const blocked = new Set();
const guard = (r) => {
  const q = r.request();
  if (loading || q.method() === "GET") return r.continue();
  blocked.add(`${q.method()} ${q.url().slice(0, 100)}`);
  return r.abort();
};
const ctx = await browser.newContext({ viewport });
await ctx.route("**/*", guard);
const page = await ctx.newPage();
const errors = new Set();
page.on("pageerror", (e) => errors.add(e.message.slice(0, 120)));
const shots = o.shots === "none" ? null : o.shots;
if (shots) mkdirSync(shots, { recursive: true });

// Runs in the page before transitions are turned off. Installs helpers on window.__st.
function install({ stateRe, within }) {
  const root = within ? document.querySelector(within) : document.body;
  if (!root) return null;
  const re = new RegExp(stateRe);
  const vw = innerWidth * innerHeight;
  const cv = new OffscreenCanvas(1, 1).getContext("2d", { willReadFrequently: true });
  // Any CSS color (oklab, color-mix results, named) to [r,g,b,a 0-255].
  const rgba = (c) => {
    cv.clearRect(0, 0, 1, 1);
    cv.fillStyle = "#000";
    cv.fillStyle = c;
    cv.fillRect(0, 0, 1, 1);
    return [...cv.getImageData(0, 0, 1, 1).data];
  };
  const visible = (e) => {
    const b = e.getBoundingClientRect();
    if (b.width < 2 || b.height < 2) return false;
    const cs = getComputedStyle(e);
    if (cs.visibility === "hidden") return false;
    for (let x = e; x && x !== document.body; x = x.parentElement) if (+getComputedStyle(x).opacity < 0.05) return false;
    return true;
  };
  const classes = (e) => [...e.classList].filter((c) => !re.test(c));
  const key = (e) => e.tagName.toLowerCase() + classes(e).map((c) => "." + c).join("") + (e.getAttribute("role") ? `[role=${e.getAttribute("role")}]` : "");
  const label = (e) => (e.getAttribute("aria-label") || e.textContent || e.getAttribute("title") || "").trim().replace(/\s+/g, " ").slice(0, 40);
  const path = (e, max = 6) => {
    const parts = [];
    for (let x = e; x && x !== document.body && parts.length < max; x = x.parentElement) {
      if (x.id) { parts.unshift("#" + CSS.escape(x.id)); break; }
      const c = classes(x)[0];
      const same = x.parentElement ? [...x.parentElement.children].filter((y) => y.tagName === x.tagName) : [];
      parts.unshift(x.tagName.toLowerCase() + (c ? "." + CSS.escape(c) : "") + (same.length > 1 ? `:nth-of-type(${same.indexOf(x) + 1})` : ""));
    }
    return parts.join(" > ");
  };
  // A class an agent can target in CSS: not a Tailwind-style utility.
  const UTIL = /[:[\]/!%#.]|^-?(flex|grid|inline|block|hidden|contents|items|justify|self|place|content|gap|space|[pm][xytrblse]?|w|h|min|max|size|rounded|border|bg|text|font|leading|tracking|shadow|ring|outline|opacity|transition|duration|ease|delay|cursor|select|overflow|truncate|whitespace|break|relative|absolute|fixed|sticky|static|z|top|left|right|bottom|inset|shrink|grow|basis|decoration|underline|no-underline|transform|scale|rotate|translate|origin|pointer|sr|aspect|appearance|blur|backdrop|animate|italic|uppercase|lowercase|capitalize|tabular|antialiased|dark|visible|invisible)(-|$)|^(group|peer|container)$|^(order|col|row|list|line|fill|stroke|object|align|float|clear|isolate|mix|filter|will|touch|resize|scroll|snap)-(\d|span|start|end|auto|full|none|clamp|cols|rows|dense|current|inside|outside|disc|decimal|contain|cover|x|y|both)/;
  // Panda atomic classes look like prop_value (px_4, bg_gray.100); BEM names (card__title) do not.
  const PANDA = /^[a-zA-Z-]+_(?!_)/;
  const util = (c) => UTIL.test(c) || (PANDA.test(c) && !c.includes("__"));
  const stable = (e) => {
    const c = classes(e).find((c) => !util(c));
    if (c) return "." + CSS.escape(c);
    const d = [...e.attributes].find((a) => a.name.startsWith("data-") && !/^data-(state|active|selected|headlessui|radix)/.test(a.name));
    return d ? `${e.tagName.toLowerCase()}[${d.name}]` : null;
  };
  const utility = (e) => ([...e.classList].filter(util).length >= 3 ? ([...e.classList].some((c) => PANDA.test(c) && !c.includes("__") && !c.includes("-")) ? "panda" : "tailwind") : null);

  const SEL = [
    "a[href]", "button", "summary", "select", "label[for]",
    "input[type=checkbox]", "input[type=radio]", "input[type=range]", "input[type=submit]", "input[type=button]", "input[type=file]", "input[type=color]",
    ...["button", "link", "tab", "menuitem", "menuitemcheckbox", "menuitemradio", "option", "switch", "checkbox", "radio", "treeitem"].map((r) => `[role=${r}]`),
    "[onclick]",
  ].join(",");
  const found = new Set(root.querySelectorAll(SEL));
  for (const e of root.querySelectorAll("*")) {
    // Solid delegates clicks through $$click; React and others usually set cursor:pointer on what they handle.
    if (e.$$click || e.$$mousedown || e.$$pointerdown || e.$$dblclick) found.add(e);
    else if (getComputedStyle(e).cursor === "pointer" && e.parentElement && getComputedStyle(e.parentElement).cursor !== "pointer") found.add(e);
  }
  // After --open, check only what the clicks made appear: the menu or dialog itself.
  const usable = [...found].filter((e) => !window.__pre?.has(e)).filter((e) => !e.matches(":disabled") && !e.closest("[aria-disabled=true],[inert],fieldset:disabled,template"));
  // Drop an element that is the same box as a clickable ancestor (a <span> inside its <button>).
  const set = new Set(usable);
  const all = usable.filter((e) => {
    for (let p = e.parentElement; p; p = p.parentElement) if (set.has(p)) {
      const a = e.getBoundingClientRect(), b = p.getBoundingClientRect();
      return !(Math.abs(a.width - b.width) < 3 && Math.abs(a.height - b.height) < 3) && (e.matches(SEL) || !!e.$$click);
    }
    return true;
  });
  // Panes and canvases are surfaces, not controls.
  const big = (e) => { const b = e.getBoundingClientRect(); return b.width * b.height >= vw * 0.25; };
  const shown = all.filter((e) => visible(e) && !big(e));
  // A hidden control inside a visible row may appear on row hover. Its host is that row.
  const hostOf = (e) => {
    for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) {
      if (!visible(p)) { if (getComputedStyle(p).display === "none") return null; continue; }
      const b = p.getBoundingClientRect();
      return b.height <= 120 && b.width * b.height < vw * 0.25 ? p : null;
    }
    return null;
  };
  // Hidden means not drawn at all. A 1px splitter is drawn; its hit area is audit-controls' job.
  const thin = (e) => { const b = e.getBoundingClientRect(); return (b.width > 0 && b.width < 2 && b.height >= 2) || (b.height > 0 && b.height < 2 && b.width >= 2); };
  // Screen-reader-only text (1px box or clip) is hidden on purpose.
  const srOnly = (e) => { const b = e.getBoundingClientRect(), cs = getComputedStyle(e); return (b.width <= 1 && b.height <= 1 && b.width > 0) || (cs.clip !== "auto" && cs.position === "absolute") || cs.clipPath === "inset(50%)"; };
  const hidden = all.filter((e) => !visible(e) && !thin(e) && !srOnly(e));

  // :active rules, flattened through @media, @layer, @supports and CSS nesting, with their declarations.
  const active = [];
  const split = (s) => {
    const out = []; let d = 0, cur = "";
    for (const ch of s) { if (ch === "(") d++; if (ch === ")") d--; if (ch === "," && !d) { out.push(cur); cur = ""; } else cur += ch; }
    return [...out, cur].map((x) => x.trim()).filter(Boolean);
  };
  const vars = new Set();
  const walk = (rules, parent) => {
    for (const r of rules) {
      let sel = parent;
      if (r.selectorText) {
        sel = split(r.selectorText).map((s) => (parent ? (s.includes("&") ? s.replaceAll("&", `:is(${parent})`) : `:is(${parent}) ${s}`) : s)).join(", ");
        for (const s of split(sel)) if (/:active\b/.test(s)) {
          const bare = s.replace(/:active\b/g, ":is(*)").replace(/::?[\w-]+(\([^)]*\))?(?=[^\w-]|$)/g, (m) => (/^:(not|is|where|has)\(/.test(m) ? m : m.startsWith("::") ? "" : m)).trim();
          if (bare) active.push({ sel: bare, bg: r.style?.getPropertyValue("background-color") || r.style?.getPropertyValue("background"), scale: r.style?.getPropertyValue("transform") || r.style?.getPropertyValue("scale") });
        }
        try { if (r.style && (document.documentElement.matches(sel) || document.body.matches(sel))) for (const p of r.style) if (p.startsWith("--")) vars.add(p); } catch {}
      }
      if (r.cssRules) walk(r.cssRules, sel);
    }
  };
  for (const sh of document.styleSheets) { try { walk(sh.cssRules, ""); } catch {} }

  // The app's color tokens, so a fix can say var(--surface-hover) instead of a hex value.
  const SEMANTIC = /hover|press|active|focus|accent|surface|selected|tint|ring|on-|text|ink|line|border|bg|fg|muted|subtle|emphasized/;
  const tokens = new Map();
  const probe = document.createElement("i");
  document.body.append(probe);
  const rootCs = getComputedStyle(document.documentElement);
  for (const n of vars) {
    const raw = rootCs.getPropertyValue(n).trim();
    if (!raw || raw.includes("var(") || !CSS.supports("color", raw)) continue;
    probe.style.color = raw;
    const k = rgba(getComputedStyle(probe).color).join();
    const prev = tokens.get(k);
    if (!prev || (SEMANTIC.test(n) && !SEMANTIC.test(prev)) || (SEMANTIC.test(n) === SEMANTIC.test(prev) && n.length < prev.length)) tokens.set(k, n);
  }
  probe.remove();
  const token = (c) => { const n = tokens.get(rgba(c).join()); return n ? `var(${n})` : c; };

  const PROPS = ["backgroundColor", "color", "borderTopColor", "borderBottomColor", "borderLeftColor", "outlineColor", "textDecorationColor", "boxShadow", "outlineStyle", "outlineWidth", "outlineOffset", "textDecorationLine", "opacity", "transform", "filter", "backgroundImage", "visibility", "display", "fill", "stroke"];
  const COLOR = new Set(["backgroundColor", "color", "borderTopColor", "borderBottomColor", "borderLeftColor", "outlineColor", "textDecorationColor", "fill", "stroke"]);
  const TEXT = new Set(["color", "textDecorationColor", "fill", "stroke"]);
  // The element, its children, and ancestors of about its height (the row around a link).
  const scope = (e) => {
    const b = e.getBoundingClientRect();
    const up = [];
    for (let p = e.parentElement, n = 0; p && n < 3; p = p.parentElement, n++) {
      const pb = p.getBoundingClientRect();
      if (pb.height > b.height * 2 + 8 || pb.width * pb.height > vw * 0.25) break;
      up.push(p);
    }
    return [e, ...[...e.querySelectorAll("*")].slice(0, 40), ...up];
  };
  const snap = (e) => scope(e).flatMap((x) => [x, [x, "::before"], [x, "::after"]]).map((x) => {
    const cs = Array.isArray(x) ? getComputedStyle(x[0], x[1]) : getComputedStyle(x);
    const v = Object.fromEntries(PROPS.map((p) => [p, cs[p]]));
    // Border, outline and decoration colors follow currentColor; count them only when they draw.
    for (const [c, w] of [["borderTopColor", "borderTopWidth"], ["borderBottomColor", "borderBottomWidth"], ["borderLeftColor", "borderLeftWidth"]]) if (!parseFloat(cs[w])) v[c] = "";
    if (cs.outlineStyle === "none" || !parseFloat(cs.outlineWidth)) {
      v.outlineStyle = v.outlineColor = v.outlineWidth = v.outlineOffset = "";
    }
    if (cs.textDecorationLine === "none") v.textDecorationColor = "";
    return v;
  });
  // OKLab distance between two [r,g,b] colors. One Tailwind shade step (blue-600 to blue-700) is about 0.06.
  const lab = ([r, g, b]) => {
    const l = (c) => ((c /= 255) <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
    const [R, G, B] = [l(r), l(g), l(b)];
    const L = Math.cbrt(0.4122 * R + 0.5363 * G + 0.0514 * B), M = Math.cbrt(0.2119 * R + 0.6807 * G + 0.1074 * B), S = Math.cbrt(0.0883 * R + 0.2817 * G + 0.6300 * B);
    return [0.2105 * L + 0.7936 * M - 0.0041 * S, 1.978 * L - 2.4286 * M + 0.4506 * S, 0.0259 * L + 0.7828 * M - 0.8087 * S];
  };
  const de = (x, y) => Math.hypot(...lab(x).map((v, k) => v - lab(y)[k]));
  // Visible change: a color moves more than 12 on some 0-255 channel (alpha weighted), or a non-color property
  // changes. A change that only shifts text color by less than 0.1 OKLab is weak: on small text it reads as none.
  const diff = (a, b) => {
    const out = [];
    const fills = [];
    let text = 0;
    if (a.length !== b.length) out.push("scope");
    a.forEach((s, i) => {
      if (!b[i]) return;
      for (const p of PROPS) {
        if (s[p] === b[i][p]) continue;
        if (COLOR.has(p)) {
          if (!s[p] || !b[i][p]) { out.push(p); continue; }
          const x = rgba(s[p]), y = rgba(b[i][p]);
          const d = Math.max(...[0, 1, 2].map((k) => Math.abs(x[k] * x[3] - y[k] * y[3]) / 255), Math.abs(x[3] - y[3]));
          if (d < 12) continue;
          if (TEXT.has(p)) { text = Math.max(text, de(x, y)); continue; }
          if (p === "backgroundColor") fills.push(token(b[i][p]));
        }
        if (p === "opacity" && Math.abs(s[p] - b[i][p]) < 0.1) continue;
        out.push(p);
      }
    });
    if (text >= 0.1) out.push("text color");
    else if (text && !out.length) return { weak: text.toFixed(2), props: [] };
    return { props: [...new Set(out)], fills };
  };
  const box = (e) => { const r = e.getBoundingClientRect(); const n = e.nextElementSibling?.getBoundingClientRect(); return [r.width, r.height, n?.left ?? 0, n?.top ?? 0]; };
  const shifted = (a, b) => a.some((v, k) => Math.abs(v - b[k]) > 0.5);
  // A point inside e where e (or its child) is on top. With avoid, a point inside e that is not over avoid.
  const point = (e, avoid) => {
    if (!avoid) e.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
    const b = e.getBoundingClientRect();
    const no = avoid?.getBoundingClientRect();
    for (const [fx, fy] of [[0.5, 0.5], [0.15, 0.5], [0.85, 0.5], [0.05, 0.5], [0.95, 0.5], [0.5, 0.25], [0.5, 0.75]]) {
      const x = b.left + b.width * fx, y = b.top + b.height * fy;
      if (no && x >= no.left - 4 && x <= no.right + 4 && y >= no.top - 4 && y <= no.bottom + 4) continue;
      const hit = document.elementFromPoint(x, y);
      if (hit && (hit === e || e.contains(hit))) return { x, y };
    }
    return null;
  };
  const hitCursor = (x, y) => getComputedStyle(document.elementFromPoint(x, y)).cursor;
  const pressed = (e) => scope(e).some((x) => active.some((a) => { try { return x.matches(a.sel); } catch { return false; } }));
  // Keyboard modality is set by the caller before measuring focus.
  const focus = (e, rest, hover) => {
    const b0 = box(e);
    e.focus({ preventScroll: true });
    if (document.activeElement !== e) return { state: "not focusable" };
    const res = {
      state: "ok",
      shown: visible(e),
      // Chromium and Safari draw their default focus ring as `outline-style: auto`.
      native: getComputedStyle(e).outlineStyle === "auto",
      shift: shifted(b0, box(e)),
    };
    const textField = e.matches('textarea, [role="textbox"], [role="searchbox"]') || e.isContentEditable ||
      (e instanceof HTMLInputElement && /^(text|search|email|url|tel|password|number)$/.test(e.type));
    const container = e.matches('dialog, [role="dialog"], [role="alertdialog"], [role="menu"], [role="listbox"], [role="tree"], [role="tabpanel"], [role="region"]');
    if (rest && hover && !textField && !container && !isCurrent(e)) {
      const focused = snap(e);
      res.noVisibleFocus = !diff(rest, focused).props.length;
      const compared = diff(hover, focused);
      res.differsFromHover = !res.noVisibleFocus && !!(compared.props.length || compared.weak);
    }
    e.blur();
    return res;
  };
  // Motion, read before transitions are turned off: Byron wants 120-160ms fades on named properties.
  const motion = (e) => {
    const m = { all: false, fade: false, slow: false };
    for (const x of scope(e)) {
      const cs = getComputedStyle(x);
      const props = cs.transitionProperty.split(", "), durs = cs.transitionDuration.split(", ").map(parseFloat);
      props.forEach((p, k) => {
        const d = durs[k % durs.length];
        if (!d) return;
        if (p === "all") m.all = true;
        if (/all|color|background|box-shadow|opacity|border|outline/.test(p)) m.fade = true;
        if (d > 0.3) m.slow = true;
      });
    }
    return m;
  };
  const isCurrent = (e) => e.matches("[aria-selected=true],[aria-checked=true][role=radio],[aria-checked=true][role=menuitemradio],[aria-current]:not([aria-current=false])");
  const info = (e) => {
    const p = e.parentElement, pb = p?.getBoundingClientRect(), b = e.getBoundingClientRect();
    // A link that sits in a wider row: the row should take the hover fill.
    let row = null;
    // A stretched link (::after with inset 0) covers its positioned ancestor, so that ancestor is the row.
    const st = [getComputedStyle(e, "::after"), getComputedStyle(e, "::before")].find((c) => c.content !== "none" && c.position === "absolute" && parseFloat(c.top) === 0 && parseFloat(c.left) === 0 && parseFloat(c.right) === 0 && parseFloat(c.bottom) === 0);
    let cb = e.parentElement;
    while (cb && cb !== document.body && getComputedStyle(cb).position === "static") cb = cb.parentElement;
    if (st && cb && cb !== document.body) row = stable(cb) ?? cb.tagName.toLowerCase();
    // A link that fills most of a wider row hands its hover to the row.
    for (let x = p, n = 0; x && n < 3 && !row; x = x.parentElement, n++) {
      const xb = x.getBoundingClientRect();
      if (xb.height > b.height * 1.5 + 8 || b.width < xb.width * 0.4) break;
      if (xb.width > b.width * 1.4 && stable(x)) { row = stable(x); break; }
    }
    const cs = getComputedStyle(e);
    const textLink = !row && (e.tagName === "A" || cs.display.startsWith("inline")) && rgba(cs.backgroundColor)[3] === 0 && !parseFloat(cs.borderTopWidth) && b.height <= 28;
    // Panda recipe classes: button--variant_solid means recipe "button", variant "variant: solid".
    const rc = [...e.classList].map((c) => c.match(/^([a-z][\w-]*?)--([a-zA-Z]+)_(.+)$/)).filter(Boolean);
    const recipe = rc.length ? `${rc[0][1]} recipe (${rc.map((m) => `${m[2]}: ${m[3]}`).join(", ")})` : null;
    return { recipe, textLink, key: key(e), label: label(e), path: path(e), full: path(e, 99), sel: stable(e), row, util: utility(e), tag: e.tagName.toLowerCase(), compact: b.height <= 32 && b.width <= 160, wide: !!pb && b.width > pb.width * 0.8 && b.height > 28, current: isCurrent(e) };
  };

  const els = [...shown, ...hidden];
  const motions = els.map((e) => (visible(e) ? motion(e) : null));
  const commonPress = (() => {
    const c = {};
    for (const a of active) if (a.bg) c[a.bg] = (c[a.bg] ?? 0) + 1;
    return Object.entries(c).sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
  })();
  window.__st = { els, hostOf, snap, diff, box, shifted, point, hitCursor, pressed, focus, visible, info, motions, token };
  return { shown: shown.length, hidden: hidden.length, press: commonPress, tokens: tokens.size };
}

const sample = +o.sample;
let shotN = 0;
let fail = 0;
const BAD_CURSOR = ["auto", "default", "text", "initial", "inherit"];

for (const url of urls) {
  loading = true;
  await page.goto(url, { waitUntil: "networkidle" });
  if (o.ready) await page.waitForSelector(o.ready, { timeout: 300000 });
  await page.waitForTimeout(+o.wait);
  loading = false;
  if (opens.length) await page.evaluate(() => { window.__pre = new Set(document.querySelectorAll("*")); });
  for (const sel of opens) {
    try { await page.click(sel, { timeout: 3000 }); await page.waitForTimeout(300); }
    catch { console.log(`${url}\n  --open ${sel}: no clickable match`); fail++; }
  }
  const meta = await page.evaluate(install, { stateRe: STATE_CLASSES.source, within: o.within });
  if (!meta) { console.log(`${url}\n  --within ${o.within} matched nothing`); fail++; continue; }
  if (opens.length && !meta.shown) { console.log(`${url}\n  --open ${opens.join(", ")}: no new controls appeared`); fail++; continue; }
  await page.addStyleTag({ content: "*,*::before,*::after{transition:none!important;animation:none!important;caret-color:transparent!important;scroll-behavior:auto!important}" });
  const groups = await page.evaluate(() => {
    const g = new Map();
    __st.els.forEach((e, i) => { const k = __st.info(e).key + (__st.visible(e) ? "" : " (hidden)"); g.set(k, [...(g.get(k) ?? []), i]); });
    return [...g].map(([k, ix]) => ({ k, ix, hidden: k.endsWith(" (hidden)") }));
  });

  // Test one control. For a hover-revealed control, rest is "mouse on its row" and hover is "mouse on it".
  const test = async (i, host) => {
    await page.mouse.move(-10, -10);
    await page.evaluate(() => document.activeElement?.blur());
    if (host) {
      const hp = await page.evaluate(({ i }) => { const e = __st.els[i], h = __st.hostOf(e); return h && __st.point(h, null); }, { i });
      if (!hp) return null;
      await page.mouse.move(hp.x, hp.y);
      if (!(await page.evaluate((i) => __st.visible(__st.els[i]), i))) return { hiddenOnly: true };
    }
    let pt = await page.evaluate((i) => __st.point(__st.els[i]), i);
    // A hover card from the last control can still cover this one. Wait for it to close once.
    if (!pt && !host) { await page.keyboard.press("Escape"); await page.waitForTimeout(700); pt = await page.evaluate((i) => __st.point(__st.els[i]), i); }
    if (!pt) return null;
    const rowPoint = host ? await page.evaluate((i) => {
      const e = __st.els[i];
      const row = __st.hostOf(e);
      return row && __st.point(row, e);
    }, i) : null;
    if (host && !rowPoint) return null;
    if (rowPoint) await page.mouse.move(rowPoint.x, rowPoint.y);
    const rest = await page.evaluate((i) => ({ s: __st.snap(__st.els[i]), b: __st.box(__st.els[i]) }), i);
    await page.mouse.move(pt.x, pt.y);
    const r = await page.evaluate(({ i, rest, pt }) => {
      const e = __st.els[i];
      const hover = __st.snap(e);
      return { i, pt, hover, changed: __st.diff(rest.s, hover), shift: __st.shifted(rest.b, __st.box(e)), cursor: __st.hitCursor(pt.x, pt.y), pressed: __st.pressed(e), motion: __st.motions[i], ...__st.info(e) };
    }, { i, rest, pt });
    await page.mouse.move(-10, -10);
    await page.keyboard.press("Shift");
    r.focus = await page.evaluate(({ i, rest, hover, host }) =>
      host ? __st.focus(__st.els[i]) : __st.focus(__st.els[i], rest, hover), { i, rest: rest.s, hover: r.hover, host });
    // Hold row hover constant for the comparison. The run above checks keyboard reveal on its own.
    if (rowPoint && r.focus.state === "ok" && r.focus.shown) {
      await page.mouse.move(rowPoint.x, rowPoint.y);
      await page.keyboard.press("Shift");
      const compared = await page.evaluate(({ i, rest, hover }) =>
        __st.focus(__st.els[i], rest, hover), { i, rest: rest.s, hover: r.hover });
      r.focus.noVisibleFocus = compared.noVisibleFocus;
      r.focus.differsFromHover = compared.differsFromHover;
      r.focus.native ||= compared.native;
    }
    delete r.hover;
    // In a roving-focus list (tree, listbox) a row action is reached through its row: it must show when
    // the row has keyboard focus.
    if (host && r.focus.state === "not focusable") {
      const viaRow = await page.evaluate((i) => {
        const e = __st.els[i], row = e.parentElement?.closest("[tabindex]");
        if (!row) return false;
        row.focus({ preventScroll: true });
        const ok = document.activeElement === row && __st.visible(e);
        row.blur();
        return ok;
      }, i);
      if (viaRow) r.focus = { state: "ok", shown: true };
    }
    r.revealed = !!host;
    if (process.env.DEBUG) console.log("  debug", r.key.slice(0, 50), JSON.stringify(r.changed), r.cursor, JSON.stringify(r.focus));
    return r;
  };

  const bad = [];
  const advice = { all: [], snap: [], slow: [] };
  const skipped = [];
  const unchecked = [];
  const revealedFull = [];
  const learned = { fill: {} };
  let checked = 0;
  for (const { k, ix, hidden } of groups) {
    const res = [];
    let hiddenOnly = 0;
    for (const i of ix) {
      if (res.length >= sample || hiddenOnly >= sample) break;
      const r = await test(i, hidden);
      if (r?.hiddenOnly) hiddenOnly++;
      else if (r) res.push(r);
    }
    if (!res.length) { (hidden ? unchecked : skipped).push({ k: k.replace(" (hidden)", ""), count: ix.length }); continue; }
    checked += ix.length;
    const live = res.filter((r) => !r.current);
    const most = (f, rs = live) => rs.length > 0 && rs.filter(f).length * 2 > rs.length;
    const ex = res[0];
    const why = [];
    const weak = live.find((r) => r.changed.weak);
    if (most((r) => !r.changed.props.length)) why.push(weak ? `hover (weak: text color only, OKLab ${weak.changed.weak})` : "hover");
    if (most((r) => BAD_CURSOR.includes(r.cursor))) why.push(`cursor (${live[0].cursor})`);
    if (most((r) => !r.pressed)) why.push("pressed");
    if (most((r) => r.shift)) why.push("hover changes size or moves neighbors");
    if (most((r) => r.focus.noVisibleFocus)) why.push("no visible focus");
    if (most((r) => r.focus.differsFromHover)) why.push("focus differs from hover");
    if (most((r) => r.focus.native, res)) why.push("native browser focus ring (set outline: none on the control)");
    if (most((r) => r.focus.state === "not focusable", res)) why.push("keyboard (not focusable)");
    if (most((r) => r.focus.shift, res)) why.push("focus changes size or moves neighbors");
    if (hidden && most((r) => r.focus.state === "ok" && !r.focus.shown, res)) why.push("hidden on keyboard focus (show it on :focus-visible or :focus-within)");
    if (hidden) revealedFull.push({ k: k.replace(" (hidden)", ""), full: ex.full, i: ex.i });
    // Learn what this app does when it gets a state right, to suggest fixes in its own terms.
    for (const r of live) {
      for (const f of r.changed.fills ?? []) learned.fill[f] = (learned.fill[f] ?? 0) + 1;
      if (r.changed.props.length && r.motion) {
        if (r.motion.all) advice.all.push(r.sel ?? r.key.slice(0, 40));
        else if (!r.motion.fade) advice.snap.push(r.sel ?? r.key.slice(0, 40));
        if (r.motion.slow) advice.slow.push(r.sel ?? r.key.slice(0, 40));
        break;
      }
    }
    if (why.length) bad.push({ ...ex, k: k.replace(" (hidden)", ""), why, count: ix.length, hidden });
  }

  // Touch screens have no hover: a control that appears only on row hover must show there at rest.
  if (revealedFull.length) {
    const tctx = await browser.newContext({ viewport, hasTouch: true, isMobile: true });
    await tctx.route("**/*", guard);
    const tp = await tctx.newPage();
    loading = true;
    await tp.goto(url, { waitUntil: "networkidle" });
    await tp.waitForTimeout(+o.wait);
    loading = false;
    for (const r of revealedFull) {
      const seen = await tp.evaluate((sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        const b = e.getBoundingClientRect();
        if (b.width < 2 || b.height < 2 || getComputedStyle(e).visibility === "hidden") return false;
        for (let x = e; x && x !== document.body; x = x.parentElement) if (+getComputedStyle(x).opacity < 0.05) return false;
        return true;
      }, r.full);
      if (seen === false) {
        const m = bad.find((b) => b.k === r.k);
        const w = "hidden on touch screens (show it under @media (hover: none))";
        if (m) m.why.push(w);
        else bad.push({ ...(await page.evaluate((i) => __st.info(__st.els[i]), r.i)), i: r.i, k: r.k, why: [w], count: 1, hidden: true });
      }
    }
    await tctx.close();
  }

  // One hovered screenshot per component that misses a state.
  if (shots) {
    for (const m of bad) {
      if (m.hidden) {
        const hp = await page.evaluate((i) => { const e = __st.els[i], h = __st.hostOf(e); return h && __st.point(h, null); }, m.i);
        if (hp) await page.mouse.move(hp.x, hp.y);
      }
      const pt = await page.evaluate((i) => (__st.visible(__st.els[i]) ? __st.point(__st.els[i]) : null), m.i);
      if (!pt) continue;
      await page.mouse.move(pt.x, pt.y);
      const b = await page.evaluate((i) => { const r = __st.els[i].getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }, m.i);
      const pad = 24;
      const clip = { x: Math.max(0, b.x - pad), y: Math.max(0, b.y - pad), width: Math.min(b.w + pad * 2, +o.width), height: Math.min(b.h + pad * 2, 900) };
      m.shot = join(shots, `${String(++shotN).padStart(2, "0")}-${m.k.replace(/[^\w.-]+/g, "_").slice(0, 50)}.png`);
      await page.screenshot({ path: m.shot, clip });
    }
    await page.mouse.move(-10, -10);
  }

  // ---- Report ----
  const top = (c) => Object.entries(c).sort((a, b) => b[1] - a[1])[0]?.[0];
  const fill = top(learned.fill) ?? "color-mix(in oklab, currentColor 8%, transparent)";
  const pressFill = meta.press ?? (top(learned.fill) ? `color-mix(in oklab, ${fill} 100%, currentColor 6%)` : "color-mix(in oklab, currentColor 14%, transparent)");
  const rank = (m) => (m.why.some((w) => /^(hover|cursor|keyboard|hidden)/.test(w)) ? 0 : 1);
  bad.sort((a, b) => rank(a) - rank(b));
  const tally = {};
  for (const m of bad) for (const w of m.why) { const t = w.split(" (")[0].replace(/ by .*/, ""); tally[t] = (tally[t] ?? 0) + 1; }

  const revealed = groups.filter((g) => g.hidden).length - unchecked.length;
  console.log(`${url}`);
  console.log(`  checked ${checked} controls in ${groups.length - skipped.length - unchecked.length} components${revealed > 0 ? ` (${revealed} appear on row hover)` : ""}${o.within ? ` within ${o.within}` : ""}${opens.length ? ` opened by ${opens.join(" → ")}` : ""}`);
  if (unchecked.length) {
    const n = unchecked.reduce((s, u) => s + u.count, 0);
    console.log(`  NOT CHECKED: ${n} hidden controls (closed menus, dialogs, tabs). Open each with --open '<css>' and run again:`);
    for (const u of unchecked.sort((a, b) => b.count - a.count).slice(0, 5)) console.log(`    ${u.k.slice(0, 80)}${u.count > 1 ? ` ×${u.count}` : ""}`);
  }
  if (skipped.length) console.log(`  skipped (covered by another element): ${skipped.map((s) => s.k.slice(0, 50)).join(", ")}`);
  if (!bad.length) console.log("  PASS: checked controls have visible hover, matching keyboard focus, pressed and pointer cursor where required, with no native focus ring");
  else {
    fail += bad.length;
    console.log(`  FAIL: ${bad.length} components miss a state (${Object.entries(tally).map(([w, c]) => `${w} ${c}`).join(", ")})`);
    // One root cause, one fix: buttons that keep the browser's arrow cursor.
    const arrow = bad.filter((m) => m.tag === "button" && m.why.some((w) => w.startsWith("cursor")));
    if (arrow.length >= 2) {
      console.log(`  root cause: ${arrow.length} <button> components keep the browser's arrow cursor (Tailwind 4 preflight does not set one). Fix once in the base layer, then drop cursor from the list below:`);
      console.log(`    button:not(:disabled), [role="button"]:not([aria-disabled="true"]) { cursor: pointer; }`);
    }
    for (const m of bad) {
      console.log(`  - ${m.k.slice(0, 80)}${m.count > 1 ? ` ×${m.count}` : ""}  "${m.label}"`);
      console.log(`      missing: ${m.why.join(", ")}`);
      console.log(`      at ${m.path}${m.shot ? `\n      shot ${m.shot}` : ""}`);
    }

    // Suggested CSS, in the app's own tokens. A utility-only component gets Tailwind classes or Panda css() instead.
    const css = { hover: [], link: [], focus: [], press: [], other: [], tw: [] };
    for (const m of bad) {
      const need = (s) => m.why.some((w) => w.startsWith(s));
      const focusMiss = need("no visible focus") || need("focus differs from hover") || need("native browser focus ring");
      const cur = need("cursor") && !(arrow.length >= 2 && m.tag === "button");
      if (m.recipe || !m.sel) {
        if (!m.util && !m.recipe) { css.other.push(`/* ${m.k.slice(0, 60)}: no class to target; add one in the component */`); continue; }
        // Utility-class components get the fix in their own syntax: Tailwind variants or a Panda css() object.
        const twv = (v) => (v.startsWith("var(") ? `(${v.slice(4, -1)})` : `[${v.replace(/\s/g, "_")}]`);
        const pv = (v) => (v.startsWith("var(--colors-") ? `"${v.slice(13, -1).replace(/-/g, ".")}"` : JSON.stringify(v));
        const panda = m.util === "panda" || m.recipe;
        const fix = panda
          ? [cur && `cursor: "pointer"`, need("hover") && `_hover: { bg: ${pv(fill)} }, _focusVisible: { bg: ${pv(fill)}, outline: "none" }`, need("pressed") && `_active: { bg: ${pv(pressFill)} }`].filter(Boolean)
          : [cur && "cursor-pointer", need("hover") && `hover:bg-${twv(fill)} focus-visible:bg-${twv(fill)} focus-visible:outline-none`, need("pressed") && `active:bg-${twv(pressFill)}`].filter(Boolean);
        const target = `"${m.label}" (${m.k.slice(0, 40)}…)`;
        if (fix.length) css.tw.push(`${target}: ${m.recipe ? `in the Panda ${m.recipe}, add { ${fix.join(", ")} }` : panda ? `add to its css({ ${fix.join(", ")} })` : `add classes ${fix.join(" ")}`}`);
        if (focusMiss && !need("hover")) css.tw.push(`${target}: ${panda ? 'reuse _hover styles in _focusVisible with outline: "none"' : "pair each hover: class with the same focus-visible: class and add focus-visible:outline-none"}`);
        continue;
      }
      const on = (state) => (m.row && !m.wide ? `${m.row}:has(${m.sel}${state})` : m.sel + state);
      const hoverTarget = on(":hover");
      if (need("hover")) {
        (m.textLink ? css.link : css.hover).push(hoverTarget);
        css.focus.push(on(":focus-visible"));
      }
      if (focusMiss && !need("hover")) css.other.push(`/* Give ${on(":focus-visible")} the declarations of the existing hover rule, and remove any focus-only highlight. */`);
      if (focusMiss || need("hover")) css.other.push(`${m.sel}:focus-visible { outline: none; }`);
      if (cur) css.other.push(`${m.sel}:not(:disabled) { cursor: pointer; }`);
      if (need("pressed")) css.press.push(`${m.sel}:active`);
      if (need("keyboard")) css.other.push(`/* ${m.sel}: use a <button> (or tabindex="0" plus Enter and Space) so the keyboard can reach it */`);
      if (need("hover changes size") || need("focus changes size")) css.other.push(`/* ${m.sel}: keep font-weight, border width, and padding the same in every state */`);
      if (need("hidden on keyboard")) css.other.push(`${m.row ?? "/* row */"}:focus-within ${m.sel} { opacity: 1; visibility: visible; }`);
      if (need("hidden on touch")) css.other.push(`@media (hover: none) { ${m.sel} { opacity: 1; visibility: visible; } }`);
    }
    const lines = [];
    if (css.hover.length || css.link.length) lines.push("@media (hover: hover) {", ...(css.hover.length ? [`  ${css.hover.join(",\n  ")} { background: ${fill}; }`] : []), ...(css.link.length ? [`  ${css.link.join(",\n  ")} { background: ${fill}; } /* or the link hover this app has named */`] : []), "}");
    if (css.focus.length) lines.push(`${css.focus.join(",\n")} { background: ${fill}; }`);
    if (css.press.length) lines.push(`${css.press.join(",\n")} { background: ${pressFill}; }`);
    lines.push(...new Set(css.other));
    if (lines.length || css.tw.length) {
      console.log(`\n  suggested fix (from this app's ${meta.tokens ? "tokens and states" : "states"}; put it in the Controls section, then check it looks right):`);
      for (const l of lines) console.log(l.split("\n").map((x) => `    ${x}`).join("\n"));
      for (const l of css.tw) console.log(`    ${l}`);
    }
  }
  const adv = [];
  if (advice.all.length) adv.push(`transition: all on ${advice.all.length} (${advice.all.slice(0, 4).join(", ")}): name the properties`);
  if (advice.snap.length) adv.push(`hover snaps with no fade on ${advice.snap.length} (${advice.snap.slice(0, 4).join(", ")}): add a 120–160ms color transition`);
  if (advice.slow.length) adv.push(`transitions over 300ms on ${advice.slow.length} (${advice.slow.slice(0, 4).join(", ")})`);
  if (adv.length) console.log(`  motion advice (not gated):\n    ${adv.join("\n    ")}`);
}
if (blocked.size) console.log(`blocked after load (read-only): ${[...blocked].slice(0, 6).join(", ")}`);
if (errors.size) console.log(`page errors: ${[...errors].slice(0, 4).join(" | ")}`);
await browser.close();
process.exitCode = fail ? 1 : 0;
