// Find interactive elements that lack a hover state, a pressed state, a keyboard focus ring, or a pointer cursor.
// usage: node audit-states.mjs <url> [<url> ...] [--width 1440] [--shots tmp/audit-states] [--sample 3] [--allow regex] [--within css]
// It hovers each element with the real mouse and diffs computed styles on the element, its children, and
// the ancestors it fills (a row around a link). A change too small to see does not count.
// Pressed is read from the page's `:active` rules, so nothing is clicked. Read-only: non-GET requests abort,
// except URLs that match --allow (for an app that reads data with POST). Aborted requests are printed.
// --within limits the check to one region, such as the panel under design.
// DEBUG=1 prints what changed on hover for each tested element.
// Exit code 1 when anything is missing. Screenshots of each miss (hovered) go to --shots.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { launch, loadPlaywright, STATE_CLASSES } from "./lib.mjs";

const o = { width: "1440", shots: "tmp/audit-states", sample: "3", wait: "800" };
const urls = [];
for (let a = process.argv.slice(2), i = 0; i < a.length; i++) {
  if (a[i].startsWith("--")) o[a[i].slice(2)] = a[++i];
  else urls.push(a[i]);
}
if (!urls.length) {
  console.log("usage: node audit-states.mjs <url> [<url> ...] [--width 1440] [--shots dir|none] [--sample 3] [--allow regex] [--within css]");
  process.exit(2);
}

const pw = loadPlaywright();
const browser = await launch(pw);
const ctx = await browser.newContext({ viewport: { width: +o.width, height: 900 } });
const allow = o.allow ? new RegExp(o.allow) : null;
const aborted = new Set();
await ctx.route("**/*", (r) => {
  const q = r.request();
  if (q.method() === "GET" || allow?.test(q.url())) return r.continue();
  aborted.add(`${q.method()} ${q.url().slice(0, 100)}`);
  return r.abort();
});
const page = await ctx.newPage();
const shots = o.shots === "none" ? null : o.shots;
if (shots) mkdirSync(shots, { recursive: true });

// Runs in the page. Installs helpers on window.__st.
function install({ stateRe, within }) {
  const root = within ? document.querySelector(within) : document.body;
  if (!root) return -1;
  const re = new RegExp(stateRe);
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
    return cs.visibility !== "hidden" && +cs.opacity > 0.05;
  };
  const classes = (e) => [...e.classList].filter((c) => !re.test(c));
  const key = (e) => e.tagName.toLowerCase() + classes(e).map((c) => "." + c).join("") + (e.getAttribute("role") ? `[role=${e.getAttribute("role")}]` : "");
  const label = (e) => (e.getAttribute("aria-label") || e.textContent || e.getAttribute("title") || "").trim().replace(/\s+/g, " ").slice(0, 40);
  const path = (e) => {
    const parts = [];
    for (let x = e; x && x !== document.body && parts.length < 6; x = x.parentElement) {
      if (x.id) { parts.unshift("#" + CSS.escape(x.id)); break; }
      const c = classes(x)[0];
      const same = x.parentElement ? [...x.parentElement.children].filter((y) => y.tagName === x.tagName) : [];
      parts.unshift(x.tagName.toLowerCase() + (c ? "." + CSS.escape(c) : "") + (same.length > 1 ? `:nth-of-type(${same.indexOf(x) + 1})` : ""));
    }
    return parts.join(" > ");
  };

  const SEL = [
    "a[href]", "button", "summary", "select", "label[for]",
    "input[type=checkbox]", "input[type=radio]", "input[type=range]", "input[type=submit]", "input[type=button]", "input[type=file]", "input[type=color]",
    ...["button", "link", "tab", "menuitem", "menuitemcheckbox", "menuitemradio", "option", "switch", "checkbox", "radio", "treeitem"].map((r) => `[role=${r}]`),
    "[onclick]",
  ].join(",");
  const vw = innerWidth * innerHeight;
  const found = new Set(root.querySelectorAll(SEL));
  for (const e of root.querySelectorAll("*")) {
    // Solid delegates clicks through $$click; React and others usually set cursor:pointer on what they handle.
    if (e.$$click || e.$$mousedown || e.$$pointerdown || e.$$dblclick) found.add(e);
    else if (getComputedStyle(e).cursor === "pointer" && e.parentElement && getComputedStyle(e.parentElement).cursor !== "pointer") found.add(e);
  }
  const els = [...found].filter((e) => {
    if (e.disabled || e.closest("[aria-disabled=true],[inert],fieldset:disabled") || !visible(e)) return false;
    const b = e.getBoundingClientRect();
    // Panes and canvases are surfaces, not controls. A bare tabindex (a scroll region) is not a click target.
    return b.width * b.height < vw * 0.25;
  });
  // Drop an element whose only clickable ancestor in the list is the same box (a <span> inside its <button>).
  const set = new Set(els);
  const list = els.filter((e) => {
    for (let p = e.parentElement; p; p = p.parentElement) if (set.has(p)) {
      const a = e.getBoundingClientRect(), b = p.getBoundingClientRect();
      return !(Math.abs(a.width - b.width) < 3 && Math.abs(a.height - b.height) < 3) && !e.matches("[role=presentation]") && (e.matches(SEL) || !!e.$$click);
    }
    return true;
  });

  // :active rules, flattened through @media, @layer, @supports and CSS nesting.
  const active = [];
  const split = (s) => {
    const out = []; let d = 0, cur = "";
    for (const ch of s) { if (ch === "(") d++; if (ch === ")") d--; if (ch === "," && !d) { out.push(cur); cur = ""; } else cur += ch; }
    return [...out, cur].map((x) => x.trim()).filter(Boolean);
  };
  const walk = (rules, parent) => {
    for (const r of rules) {
      let sel = parent;
      if (r.selectorText) {
        sel = split(r.selectorText).map((s) => (parent ? (s.includes("&") ? s.replaceAll("&", `:is(${parent})`) : `:is(${parent}) ${s}`) : s)).join(", ");
        for (const s of split(sel)) if (/:active\b/.test(s)) {
          const bare = s.replace(/:active\b/g, "").replace(/::?[\w-]+(\([^)]*\))?(?=[^\w-]|$)/g, (m) => (/^:(not|is|where|has)\(/.test(m) ? m : m.startsWith("::") ? "" : m)).trim();
          if (bare) active.push(bare);
        }
      }
      if (r.cssRules) walk(r.cssRules, sel);
    }
  };
  for (const sh of document.styleSheets) { try { walk(sh.cssRules, ""); } catch {} }

  const PROPS = ["backgroundColor", "color", "borderTopColor", "borderBottomColor", "borderLeftColor", "outlineColor", "textDecorationColor", "boxShadow", "outlineStyle", "textDecorationLine", "opacity", "transform", "filter", "backgroundImage", "visibility", "display", "fill", "stroke"];
  const COLOR = new Set(["backgroundColor", "color", "borderTopColor", "borderBottomColor", "borderLeftColor", "outlineColor", "textDecorationColor", "fill", "stroke"]);
  // The element, its visible children, and ancestors of about its height (the row around a link).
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
    if (cs.outlineStyle === "none" || !parseFloat(cs.outlineWidth)) v.outlineColor = "";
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
  const TEXT = new Set(["color", "textDecorationColor", "fill", "stroke"]);
  // Visible change: a color moves more than 12 on some 0-255 channel (alpha weighted), or a non-color property changes.
  // A hover that only shifts text color by less than 0.1 OKLab is weak: on small text it reads as no hover.
  const diff = (a, b) => {
    const out = [];
    let text = 0;
    a.forEach((s, i) => {
      for (const p of PROPS) {
        if (s[p] === b[i][p]) continue;
        if (COLOR.has(p)) {
          if (!s[p] || !b[i][p]) { out.push(p); continue; }
          const x = rgba(s[p]), y = rgba(b[i][p]);
          const d = Math.max(...[0, 1, 2].map((k) => Math.abs(x[k] * x[3] - y[k] * y[3]) / 255), Math.abs(x[3] - y[3]));
          if (d < 12) continue;
          if (TEXT.has(p)) { text = Math.max(text, de(x, y)); continue; }
        }
        if (p === "opacity" && Math.abs(s[p] - b[i][p]) < 0.1) continue;
        out.push(p);
      }
    });
    if (text >= 0.1) out.push("text color");
    else if (text && !out.length) return { weak: text.toFixed(2) };
    return { props: out };
  };
  // A point inside e where e (or its child) is on top.
  const point = (e) => {
    e.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
    const b = e.getBoundingClientRect();
    for (const [fx, fy] of [[0.5, 0.5], [0.15, 0.5], [0.85, 0.5], [0.5, 0.25], [0.5, 0.75]]) {
      const x = b.left + b.width * fx, y = b.top + b.height * fy;
      const hit = document.elementFromPoint(x, y);
      if (hit && (hit === e || e.contains(hit))) return { x, y };
    }
    return null;
  };
  const hitCursor = (x, y) => getComputedStyle(document.elementFromPoint(x, y)).cursor;
  const pressed = (e) => scope(e).some((x) => active.some((s) => { try { return x.matches(s); } catch { return false; } }));
  // Keyboard focus: focus after a key press so :focus-visible applies, and diff the same scope.
  const focus = (e) => {
    const before = snap(e);
    e.focus({ preventScroll: true });
    if (document.activeElement !== e) return "not focusable";
    const d = diff(before, snap(e));
    e.blur();
    return d.props?.length ? null : "no focus ring";
  };
  window.__st = { list, key, label, path, snap, diff, point, hitCursor, pressed, focus };
  return list.length;
}

const sample = +o.sample;
let shotN = 0;
let total = 0;
for (const url of urls) {
  await page.goto(url, { waitUntil: "networkidle" });
  await page.waitForTimeout(+o.wait);
  await page.addStyleTag({ content: "*,*::before,*::after{transition:none!important;animation:none!important;caret-color:transparent!important;scroll-behavior:auto!important}" });
  const n = await page.evaluate(install, { stateRe: STATE_CLASSES.source, within: o.within });
  if (n < 0) { console.log(`${url}\n  --within ${o.within} matched nothing`); total++; continue; }
  // Group like elements (200 file rows are one component) and test a few of each.
  const groups = await page.evaluate(() => {
    const g = new Map();
    __st.list.forEach((e, i) => g.set(__st.key(e), [...(g.get(__st.key(e)) ?? []), i]));
    return [...g].map(([k, ix]) => ({ k, ix }));
  });
  const bad = [];
  const covered = [];
  for (const { k, ix } of groups) {
    const res = [];
    for (const i of ix) {
      if (res.length >= sample) break;
      await page.mouse.move(-10, -10);
      let pt = await page.evaluate((i) => __st.point(__st.list[i]), i);
      // A hover card from the last element can still cover this one. Wait for it to close once.
      if (!pt) { await page.keyboard.press("Escape"); await page.waitForTimeout(700); pt = await page.evaluate((i) => __st.point(__st.list[i]), i); }
      if (!pt) continue;
      const rest = await page.evaluate((i) => __st.snap(__st.list[i]), i);
      await page.mouse.move(pt.x, pt.y);
      const r = await page.evaluate(({ i, rest, pt }) => {
        const e = __st.list[i];
        return { i, pt, changed: __st.diff(rest, __st.snap(e)), cursor: __st.hitCursor(pt.x, pt.y), pressed: __st.pressed(e), current: e.matches("[aria-selected=true],[aria-checked=true][role=radio],[aria-checked=true][role=menuitemradio],[aria-current]:not([aria-current=false])"), label: __st.label(e), path: __st.path(e) };
      }, { i, rest, pt });
      await page.mouse.move(-10, -10);
      await page.keyboard.press("Shift");
      r.focus = await page.evaluate((i) => __st.focus(__st.list[i]), i);
      if (process.env.DEBUG) console.log("  debug", k.slice(0, 50), JSON.stringify(r.changed), r.cursor, r.focus);
      res.push(r);
    }
    if (!res.length) { covered.push(k.slice(0, 60)); continue; }
    // A group misses a state when most of its tested elements miss it.
    const most = (f, rs = res) => rs.length > 0 && rs.filter(f).length * 2 > rs.length;
    // The current tab or radio does nothing on click, so it needs no hover, pressed state, or pointer.
    const live = res.filter((r) => !r.current);
    const ex = res[0];
    const why = [];
    const weak = live.find((r) => r.changed.weak);
    if (most((r) => !r.changed.props?.length, live)) why.push(weak ? `hover (weak: text color only, OKLab ${weak.changed.weak})` : "hover");
    if (most((r) => ["auto", "default", "text", "initial", "inherit"].includes(r.cursor), live)) why.push(`cursor (${live[0].cursor})`);
    if (most((r) => !r.pressed, live)) why.push("pressed");
    if (most((r) => r.focus === "no focus ring")) why.push("focus ring");
    if (most((r) => r.focus === "not focusable")) why.push("keyboard (not focusable)");
    if (why.length) bad.push({ k, why, count: ix.length, label: ex.label, path: ex.path, i: ex.i });
  }

  // One hovered screenshot per component that misses a state.
  if (shots) {
    for (const m of bad) {
      const pt = await page.evaluate((i) => __st.point(__st.list[i]), m.i);
      if (!pt) continue;
      await page.mouse.move(pt.x, pt.y);
      const b = await page.evaluate((i) => { const r = __st.list[i].getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }, m.i);
      const pad = 24;
      const clip = { x: Math.max(0, b.x - pad), y: Math.max(0, b.y - pad), width: Math.min(b.w + pad * 2, +o.width), height: Math.min(b.h + pad * 2, 900) };
      m.shot = join(shots, `${String(++shotN).padStart(2, "0")}-${m.k.replace(/[^\w.-]+/g, "_").slice(0, 50)}.png`);
      await page.screenshot({ path: m.shot, clip });
    }
    await page.mouse.move(-10, -10);
  }

  // Worst first: no hover or no cursor reads as inert; a missing pressed state is the smallest gap.
  const rank = (m) => (m.why.some((w) => w.startsWith("hover") || w.startsWith("cursor")) ? 0 : 1);
  bad.sort((a, b) => rank(a) - rank(b));
  const tally = {};
  for (const m of bad) for (const w of m.why) tally[w.split(" ")[0]] = (tally[w.split(" ")[0]] ?? 0) + 1;
  total += bad.length;
  console.log(`${url}\n  checked ${n} elements in ${groups.length} components${covered.length ? `\n  skipped (covered by another element): ${covered.join(", ")}` : ""}`);
  if (!bad.length) { console.log("  clean: every interactive element has hover, pressed, focus ring, and cursor"); continue; }
  console.log(`  ${bad.length} components miss a state: ${Object.entries(tally).map(([w, c]) => `${w} ${c}`).join(", ")}`);
  for (const m of bad) {
    console.log(`  - ${m.k.slice(0, 80)}${m.count > 1 ? ` ×${m.count}` : ""}  "${m.label}"`);
    console.log(`      missing: ${m.why.join(", ")}`);
    console.log(`      at ${m.path}${m.shot ? `\n      shot ${m.shot}` : ""}`);
  }
}
if (aborted.size) console.log(`aborted (read-only; pass --allow <regex> if the page needs them to load):\n  ${[...aborted].slice(0, 8).join("\n  ")}`);
await browser.close();
process.exitCode = total ? 1 : 0;
