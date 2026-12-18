#!/usr/bin/env node
// Render a user flow map (schema v0 YAML) into a static viewer folder.
//
//   node render.mjs <map.yaml> <out-dir> [--watch] [--no-check]
//
// Writes <out-dir>/index.html, viewer.css, viewer.js (copied from template/), map.js (the map as JSON plus the
// graph's SVG, so the page also opens from file://), map.json, graph.draft (the generated drawing source) and
// assets/ (every picture the map references, copied in so the folder stands alone).
// The graph is laid out by draftably: groups, surfaces and transitions become a .draft; proposed ones draw dashed violet.
// --watch re-renders whenever the YAML (or a draftably layout hint file) changes; a page served from localhost redraws in place.
import { readFileSync, writeFileSync, mkdirSync, copyFileSync, existsSync, statSync, watchFile } from "node:fs";
import { resolve, dirname, join, basename, extname, isAbsolute } from "node:path";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const flags = new Set(args.filter((a) => a.startsWith("--")));
const [mapPath, outDir] = args.filter((a) => !a.startsWith("--"));
if (!mapPath || !outDir) {
  console.error("usage: node render.mjs <map.yaml> <out-dir> [--watch] [--no-check]");
  process.exit(2);
}

// The default effort vocabulary. A map's `verbs:` adds to it or rewords an entry; it never has to repeat these.
// kind decides the chip color: act (does something in the app), ask (talks to an agent), read (looks), think (works it out in their head).
export const DEFAULT_VERBS = {
  Click: { does: "Press a box, row, link, tab or button on screen.", kind: "act" },
  Type: { does: "Type a name, value or ID into a field to find or fill something. Not a request to an agent.", kind: "act" },
  Ask: { does: "Write a question or request to an in-app agent and send it.", kind: "ask" },
  Drag: { does: "Drag across the screen: a lasso, a reorder, a resize.", kind: "act" },
  Hover: { does: "Rest the pointer on something to see a preview without opening it.", kind: "act" },
  Scroll: { does: "Move a page, or a box inside it, to bring hidden content into view. Its own step: nothing tells a newcomer a box scrolls or that the target is below the fold.", kind: "act" },
  Read: { does: "Look at a value or sentence the screen already shows.", kind: "read" },
  Scan: { does: "Look down a list for something the screen doesn't mark or sort for you.", kind: "read" },
  Recall: { does: "Remember a value from an earlier screen to use on this one.", kind: "think" },
  "Work out": { does: "Do arithmetic or put facts together by hand, outside the app.", kind: "think" },
  Decide: { does: "Make sense of what's on screen and choose what it means or where to go next.", kind: "think" },
};

// Ruby's Psych is a YAML 1.1 parser, like PyYAML (which srcly uses). It rejects some files the `yaml` package
// (YAML 1.2) accepts, such as `{q: Why?}`, and reads others differently (`on` as true). Returns {ok, data, error}.
function strictParse(text) {
  const r = spawnSync("ruby", ["-ryaml", "-rjson", "-e", "puts JSON.generate(YAML.safe_load(STDIN.read))"], { input: text, encoding: "utf8" });
  if (r.error) return { ok: null };
  if (r.status !== 0) { const m = r.stderr.match(/\(<unknown>\): (.*?)(?: \(Psych::\w+\))?$/m); return { ok: false, error: m ? m[1] : r.stderr.trim().split("\n")[0] }; }
  return { ok: true, data: JSON.parse(r.stdout) };
}
const sortKeys = (o) => (Array.isArray(o) ? o.map(sortKeys) : o && typeof o === "object" ? Object.fromEntries(Object.keys(o).sort().map((k) => [k, sortKeys(o[k])])) : o);

async function loadYaml(file) {
  const text = readFileSync(file, "utf8");
  const strict = strictParse(text);
  let data;
  try {
    const { parse } = await import("yaml");
    data = parse(text);
  } catch (e) {
    if (e.code !== "ERR_MODULE_NOT_FOUND") throw new Error(`${file}: ${e.message}`);
    // `npm install` has not been run in shell/: macOS's Ruby reads YAML instead.
    if (!strict.ok) throw new Error(`No YAML parser: run \`npm install\` in ${HERE}${strict.error ? ` (ruby: ${strict.error})` : ""}`);
    return strict.data;
  }
  // The map must read the same in every renderer: warn when a strict parser fails or disagrees.
  if (strict.ok === false) console.warn(`warn: strict YAML 1.1 parsers (PyYAML, Ruby) can't read this file, so srcly can't either: ${strict.error}. Quote strings that hold ? : # inside {…} or […].`);
  else if (strict.ok && JSON.stringify(sortKeys(strict.data)) !== JSON.stringify(sortKeys(JSON.parse(JSON.stringify(data))))) console.warn("warn: a YAML 1.1 parser (PyYAML, Ruby) reads this file differently: quote values such as yes, no, on, off, and dates you mean as text.");
  return data;
}

const ID = /^[A-Za-z_][A-Za-z0-9_-]*$/;
// Kinds of move the screen gives no sign of. A hidden step's odds turn on whether the person was told about it (`told`).
const HIDDEN = ["shortcut", "hover", "drag", "right-click", "unmarked"];
const isP = (x) => typeof x === "number" && x >= 0 && x <= 1;
const asList = (x) => (x == null ? [] : Array.isArray(x) ? x : [x]);

function normalize(raw, file) {
  const errors = [], warns = [];
  const err = (m) => errors.push(m), warn = (m) => warns.push(m);
  if (!raw || typeof raw !== "object") throw new Error(`${file}: not a YAML mapping`);
  const base = dirname(resolve(file));
  const shotsBase = raw.shots_base ? resolve(base, raw.shots_base) : base;

  const groups = {};
  for (const [id, g] of Object.entries(raw.groups || {})) {
    if (!ID.test(id)) err(`group id '${id}' must match ${ID}`);
    groups[id] = typeof g === "string" ? g : g?.title ?? id;
  }

  const shots = []; // every picture, resolved to an absolute path; render copies them into assets/
  const shot = (s, where) => {
    if (s == null) return null;
    const o = typeof s === "string" ? { src: s } : { ...s };
    if (!o.src) { warn(`${where}: a shot with no src`); return null; }
    for (const k of ["src", "full"]) if (o[k]) {
      const abs = isAbsolute(o[k]) ? o[k] : resolve(shotsBase, o[k]);
      if (!existsSync(abs)) { warn(`${where}: picture not found, left out: ${o[k]}`); if (k === "src") return null; delete o[k]; continue; }
      shots.push(abs); o[k] = abs;
    }
    return o;
  };

  const surfaces = {};
  for (const [id, s0] of Object.entries(raw.surfaces || {})) {
    const s = typeof s0 === "string" ? { title: s0 } : { ...(s0 || {}) };
    if (!ID.test(id)) err(`surface id '${id}' must match ${ID}`);
    if (groups[id]) err(`'${id}' is both a group and a surface`);
    if (s.group && !groups[s.group]) err(`surface ${id}: unknown group '${s.group}'`);
    if (s.status && !["today", "proposed"].includes(s.status)) err(`surface ${id}: status must be today or proposed`);
    surfaces[id] = {
      title: s.title || id, group: s.group || null, status: s.status || "today", summary: s.summary || "",
      controls: asList(s.controls), note: s.note || "", files: asList(s.files), capability: s.capability || null,
      shots: asList(s.shots).map((x, i) => shot(x, `surface ${id} shot ${i + 1}`)).filter(Boolean),
    };
  }
  const known = (id, where) => { if (!surfaces[id]) err(`${where}: unknown surface '${id}'`); };

  const used = new Set();
  const transitions = asList(raw.transitions).map((t, i) => {
    known(t.from, `transition ${i + 1}`); known(t.to, `transition ${i + 1}`);
    let id = t.id || `${t.from}--${t.to}`;
    if (!/^[A-Za-z_][A-Za-z0-9_.-]*$/.test(id)) err(`transition ${i + 1}: id '${id}' is not a valid id`);
    for (let n = 2; used.has(id); n++) id = `${t.from}--${t.to}-${n}`;
    used.add(id);
    const status = t.status || (surfaces[t.from]?.status === "proposed" || surfaces[t.to]?.status === "proposed" ? "proposed" : "today");
    return { id, from: t.from, to: t.to, label: t.label || "", status, note: t.note || "" };
  });

  const verbs = structuredClone(DEFAULT_VERBS);
  for (const [k, v] of Object.entries(raw.verbs || {})) verbs[k] = typeof v === "string" ? { does: v, kind: verbs[k]?.kind || "act" } : { kind: "act", ...verbs[k], ...v };

  const modalities = asList(raw.modalities).map(String);
  if (!modalities.length) modalities.push("click");
  const kinds = [...modalities.filter((m) => m !== "proposed"), "proposed"];

  const scenarios = asList(raw.scenarios).map((sc, si) => {
    const where = `scenario ${sc.id || si + 1}`;
    if (!sc.id) err(`${where}: needs an id`);
    const paths = asList(sc.paths).map((p, pi) => {
      const pw = `${where} path ${pi + 1}`;
      const kind = p.kind || modalities[0];
      if (!kinds.includes(kind)) err(`${pw}: kind '${kind}' is not a declared modality (${kinds.join(", ")})`);
      const steps = asList(p.steps).map((st, i) => {
        const w = `${pw} step ${i + 1}`;
        known(st.at, w); asList(st.via).forEach((v) => known(v, w));
        asList(st.verbs).forEach((v) => { if (!verbs[v]) warn(`${w}: verb '${v}' is not in the default list or the map's verbs`); });
        if (st.p != null && !isP(st.p)) err(`${w}: p must be between 0 and 1`);
        // Hidden moves and uptake (optional): what the screen hides, whether the person was told, and moving to a new feature.
        if (st.hidden != null && !HIDDEN.includes(st.hidden)) warn(`${w}: hidden '${st.hidden}' is not one of ${HIDDEN.join(", ")}`);
        if (st.hidden != null && st.told == null) warn(`${w}: a hidden ${st.hidden} step without told; say how the person learned it, or told: false (its odds depend on it)`);
        if (st.told != null && typeof st.told !== "boolean" && !(typeof st.told === "string" && st.told.trim())) err(`${w}: told must be true, false, or how the person learned the move`);
        const uptake = st.uptake == null ? null : typeof st.uptake === "object" && !Array.isArray(st.uptake) ? st.uptake : (err(`${w}: uptake must be a map like {aware: 0.4, chooses: 0.5, source: estimate}`), null);
        if (uptake) for (const k of ["aware", "chooses"]) if (!isP(uptake[k])) err(`${w}: uptake.${k} must be between 0 and 1`);
        if (kind !== "proposed" && surfaces[st.at]?.status === "proposed") warn(`${w}: a ${kind} path steps onto proposed surface '${st.at}'`);
        return { at: st.at, via: asList(st.via), verbs: asList(st.verbs), do: st.do || "", see: st.see || "", p: st.p ?? null,
          why: st.why || "", adds: st.adds || "", shot: shot(st.shot, w),
          hidden: st.hidden ?? null, told: st.told ?? null,
          uptake: uptake ? { aware: uptake.aware, chooses: uptake.chooses, source: uptake.source ? String(uptake.source) : "" } : null };
      });
      return { name: p.name || kind, kind, steps, end_shot: shot(p.end_shot, `${pw} end`) };
    });
    return {
      id: String(sc.id), title: sc.title || sc.id, who: sc.who || "", question: sc.question || "", story: sc.story || "",
      expect: asList(sc.expect).map((e) => (typeof e === "string" ? { value: e } : e)),
      paths, wrong_turns: asList(sc.wrong_turns).map((w, i) => { if (w.at) known(w.at, `${where} wrong turn ${i + 1}`); return w; }),
      gaps: asList(sc.gaps),
    };
  });
  const scIds = new Set(scenarios.map((s) => s.id));
  const gaps = asList(raw.gaps).map((g, i) => {
    const o = typeof g === "string" ? { title: g } : { ...g };
    asList(o.scenarios).forEach((s) => { if (!scIds.has(String(s))) warn(`gap ${i + 1}: unknown scenario '${s}'`); });
    return { title: o.title || "", detail: o.detail || "", scenarios: asList(o.scenarios).map(String) };
  });

  const map = {
    map: raw.map || basename(file, extname(file)), title: raw.title || raw.map || "User flow map", subtitle: raw.subtitle || "",
    context: raw.context || "", sources: asList(raw.sources), modalities, kinds, verbs, groups, surfaces, transitions, scenarios, gaps,
    layout_hints: asList(raw.layout_hints).map(String),
  };
  return { map, shots, errors, warns };
}

// The .draft for the graph. Groups stay neutral (color accents, it doesn't organize); proposed is the one accent.
function toDraft(map) {
  const q = (s) => JSON.stringify(String(s));
  const anyProposed = Object.values(map.surfaces).some((s) => s.status === "proposed") || map.transitions.some((t) => t.status === "proposed");
  const L = [`diagram ${q(map.title)} version=1`];
  if (map.subtitle) L.push(`subtitle ${q(map.subtitle)}`);
  L.push("");
  const label = (s) => s.title + (s.summary ? "\n" + s.summary : "");
  const node = (id, s) => `node ${id} ${q(label(s))}${s.group ? ` in=g_${s.group}` : ""}${s.status === "proposed" ? " color=violet shade=100" : ""}`;
  const byGroup = Object.entries(map.surfaces).reduce((a, [id, s]) => ((a[s.group || ""] ??= []).push([id, s]), a), {});
  for (const [g, title] of Object.entries(map.groups)) {
    if (!byGroup[g]) continue; // an empty group would draw an empty frame
    L.push(`group g_${g} ${q(title)} color=slate`);
    // Today's surfaces first, then proposed ones, so file order keeps proposals to one side of the rank.
    byGroup[g].filter(([, s]) => s.status !== "proposed").forEach(([id, s]) => L.push(node(id, s)));
    byGroup[g].filter(([, s]) => s.status === "proposed").forEach(([id, s]) => L.push(node(id, s)));
    L.push("");
  }
  (byGroup[""] || []).forEach(([id, s]) => L.push(node(id, s)));
  L.push("");
  for (const t of map.transitions) {
    L.push(`edge ${t.id} ${t.from} -> ${t.to}${t.label ? " " + q(t.label) : ""}${t.status === "proposed" ? " kind=async color=violet" : ""}`);
  }
  L.push("");
  if (anyProposed) {
    L.push(`legend violet "Proposed" shade=100`);
    L.push(`legend line solid "A move that exists today"`);
    L.push(`legend line dashed "A proposed move" color=violet`);
  }
  L.push("", "layout root engine=compound-flow fit=slide", "routing crossing-penalty=900");
  // Optional, renderer-specific: raw draftably lines (stay, near, order, layout) that tidy this map's drawing.
  // Ids in hints: surfaces as written, groups as g_<id>.
  if (map.layout_hints.length) L.push("", "# layout_hints from the map", ...map.layout_hints);
  return L.join("\n") + "\n";
}

function draftably(cmd, file) {
  const bin = spawnSync("draftably", ["--version"], { encoding: "utf8" }).status === 0 ? ["draftably"] : ["npx", "--yes", "draftably"];
  const [sub, ...rest] = cmd;
  return spawnSync(bin[0], [...bin.slice(1), sub, file, ...rest], { encoding: "utf8", maxBuffer: 64 << 20 });
}

async function build() {
  const t0 = Date.now();
  const raw = await loadYaml(mapPath);
  const { map, shots, errors, warns } = normalize(raw, mapPath);
  warns.forEach((w) => console.warn("warn:", w));
  if (errors.length) { errors.forEach((e) => console.error("error:", e)); throw new Error(`${errors.length} error(s) in ${mapPath}; nothing written`); }

  const out = resolve(outDir);
  mkdirSync(join(out, "assets"), { recursive: true });
  const draftFile = join(out, "graph.draft");
  writeFileSync(draftFile, toDraft(map));
  const r = draftably(["inspect", "--svg"], draftFile);
  if (r.status !== 0 || !r.stdout.includes("<svg")) throw new Error(`draftably could not draw ${draftFile}:\n${(r.stderr || r.stdout).slice(-1500)}`);
  if (!flags.has("--no-check")) {
    const c = draftably(["check", "--quiet"], draftFile);
    // Layout warnings are about the drawing, not the map: one line, and where to look for the rest.
    const lines = (c.stdout + c.stderr).trim().split("\n").filter(Boolean);
    const n = lines.filter((l) => /^\s*warning/.test(l)).length;
    if (n) console.log(`draftably: ${n} layout warning${n > 1 ? "s" : ""} (details: draftably check ${draftFile}; tidy with layout_hints)`);
  }

  // Copy pictures in under content-stable names, and point the map at them.
  const rel = {};
  for (const abs of new Set(shots)) {
    const name = createHash("sha1").update(abs).digest("hex").slice(0, 8) + "-" + basename(abs);
    const dest = join(out, "assets", name);
    if (!existsSync(dest) || statSync(dest).mtimeMs < statSync(abs).mtimeMs) copyFileSync(abs, dest);
    rel[abs] = "assets/" + name;
  }
  const fix = (o) => { if (o) for (const k of ["src", "full"]) if (o[k]) o[k] = rel[o[k]]; };
  Object.values(map.surfaces).forEach((s) => s.shots.forEach(fix));
  map.scenarios.forEach((sc) => sc.paths.forEach((p) => { p.steps.forEach((s) => fix(s.shot)); fix(p.end_shot); }));

  const data = { ...map, svg: r.stdout, rendered: new Date().toISOString(), source: basename(mapPath) };
  delete data.layout_hints;
  writeFileSync(join(out, "map.json"), JSON.stringify(data, null, 1));
  writeFileSync(join(out, "map.js"), "window.FLOW_MAP = " + JSON.stringify(data).replace(/<\/script/gi, "<\\/script") + ";\n");
  for (const f of ["index.html", "viewer.css", "viewer.js"]) copyFileSync(join(HERE, "template", f), join(out, f));

  const nS = Object.keys(map.surfaces).length, nP = map.scenarios.reduce((a, s) => a + s.paths.length, 0);
  console.log(`rendered ${map.map}: ${nS} surfaces, ${map.transitions.length} transitions, ${map.scenarios.length} scenarios (${nP} paths), ${new Set(shots).size} pictures → ${out}/index.html (${Date.now() - t0} ms)`);
}

try { await build(); } catch (e) { console.error(e.message); if (!flags.has("--watch")) process.exit(1); }
if (flags.has("--watch")) {
  console.log(`watching ${mapPath}`);
  let busy = false;
  watchFile(resolve(mapPath), { interval: 700 }, async () => { if (busy) return; busy = true; try { await build(); } catch (e) { console.error(e.message); } busy = false; });
}
