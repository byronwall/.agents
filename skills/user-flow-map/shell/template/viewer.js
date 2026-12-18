// User flow map viewer. Reads window.FLOW_MAP (written by render.mjs as map.js) and draws:
// the graph (draftably SVG) with pan, zoom, hover cards and a lit scenario path; and a side panel with
// the scenario (expected values, paths, odds, steps, wrong turns, gaps), the surfaces, map-wide gaps and a key.
// Nothing here knows about any one app: every word on screen comes from the map or from the generic copy below.
"use strict";
let M, S, SC, E, V, svg;
const $ = (q, el = document) => el.querySelector(q);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const pct = (x) => (x == null ? "—" : x >= 0.01 || x === 0 ? Math.round(x * 100) + "%" : x >= 0.001 ? (x * 100).toFixed(1) + "%" : "<0.1%");
const cls = (x) => (x == null ? "unk" : x < 0.34 ? "lo" : x < 0.67 ? "mid" : "hi");
// A path's odds are the product of its steps' estimates; unknown when any step has none.
const odds = (steps) => (steps.length && steps.every((s) => s.p != null) ? steps.reduce((a, s) => a * s.p, 1) : null);
// Moving to a new feature (optional): a step's uptake is aware × chooses. A path's share who take it right after launch
// is the product over its steps that carry uptake; null when none do.
const takeUp = (steps) => { const u = steps.filter((s) => s.uptake); return u.length ? u.reduce((a, s) => a * s.uptake.aware * s.uptake.chooses, 1) : null; };
function uptakeLine(steps) {
  const t = takeUp(steps); if (t == null) return "";
  const o = odds(steps), land = o == null ? null : t * o;
  return `<div class="disc"><span>after launch: <b class="${cls(t)}">${pct(t)}</b> take this path</span> · <span>take it and land <b class="${cls(land)}">${pct(land)}</b></span></div>`;
}
const toldTag = (s) => (s.told == null ? "" : s.told === false ? `<span class="tag">Never shown</span>` : `<span class="tag">Told${typeof s.told === "string" ? ": " + esc(s.told) : ""}</span>`);
const anyOf = (arr) => { const xs = arr.filter((x) => x != null); return xs.length ? 1 - xs.reduce((a, o) => a * (1 - o), 1) : null; };
const PALETTE = { click: "#2f6fde", agent: "#0e7490", proposed: "#7c4dcc" };
const EXTRA = ["#b7791f", "#be185d", "#1f7a4d", "#4b5563"];
let kindColor = {};
const kindLabel = (k) => (k === "proposed" ? "Proposed" : k.charAt(0).toUpperCase() + k.slice(1));
const verbHtml = (vs) => `<span class="verbs">${(vs || []).map((v) => `<span class="verb v-${esc(V[v]?.kind || "none")}">${esc(v)}</span>`).join('<span class="arrow">→</span>')}</span>`;
const sName = (id) => S[id]?.title ?? id;

const state = Object.assign({ s: "", path: "0", tab: "", node: "" }, Object.fromEntries(new URLSearchParams(location.search)));
state.path = Number(state.path);
function saveUrl() { const u = new URLSearchParams(Object.entries({ s: state.s, path: state.s ? state.path : "", tab: state.tab, node: state.node }).filter(([, v]) => v !== "" && v != null)); try { history.replaceState(null, "", "?" + u); } catch {} }

function init(data, first) {
  M = data; S = M.surfaces; SC = M.scenarios; V = M.verbs;
  E = M.transitions.map((t) => ({ id: t.id, s: t.from, t: t.to, label: t.label, proposed: t.status === "proposed", note: t.note }));
  kindColor = {}; M.kinds.forEach((k, i) => (kindColor[k] = PALETTE[k] || EXTRA[i % EXTRA.length]));
  document.title = M.title; $("#title").textContent = M.title;
  document.body.classList.toggle("noscen", !SC.length);
  if (!SC.find((x) => x.id === state.s)) { state.s = SC[0]?.id || ""; state.path = 0; }
  if (!tabs().some((t) => t[0] === state.tab)) state.tab = SC.length ? "scenario" : "surfaces";
  if (state.node && !S[state.node]) state.node = "";
  $("#scen").innerHTML = SC.map((s, i) => `<button type="button" data-s="${esc(s.id)}" aria-label="${esc(s.title)}">${i + 1}</button>`).join("");
  loadGraph(first);
}
const tabs = () => [SC.length && ["scenario", "Scenario"], ["surfaces", "Surfaces"], M.gaps.length && ["gaps", "Gaps"], ["about", "How to read"]].filter(Boolean);

// header
$("#scen").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.s = b.dataset.s; state.path = 0; state.tab = "scenario"; render(); };
$("#scen").addEventListener("pointermove", (e) => { const b = e.target.closest("button"); if (!b) { tip.classList.remove("show"); return; } const sc = SC.find((x) => x.id === b.dataset.s); tip.innerHTML = `<b>${esc(sc.title)}</b>${sc.question ? `<div class="t-m">“${esc(sc.question)}”</div>` : ""}<div class="t-m">${sc.paths.length} path${sc.paths.length === 1 ? "" : "s"}</div>`; tip.classList.add("show"); placeTip(e); });
$("#scen").addEventListener("pointerleave", () => tip.classList.remove("show"));
$("#tabs").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.t === "surfaces" && state.tab === "surfaces") state.node = ""; state.tab = b.dataset.t; render(); };
$("#paths").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.path = Number(b.dataset.p); render(); };

// graph
let view = { x: 0, y: 0, k: 1 };
function loadGraph(first) {
  $("#canvas").innerHTML = M.svg; svg = $("#canvas svg");
  // No native tooltips: drop every <title> element and title attribute the renderer writes.
  svg.querySelectorAll("title").forEach((el) => el.remove()); svg.querySelectorAll("[title]").forEach((el) => el.removeAttribute("title"));
  const w = svg.viewBox.baseVal.width, h = svg.viewBox.baseVal.height; if (w) { svg.setAttribute("width", w); svg.setAttribute("height", h); }
  const eIds = new Set(E.map((e) => e.id));
  svg.querySelectorAll("[data-id]").forEach((g) => { const id = g.dataset.id; if (S[id]) g.classList.add("clickable", "node"); else if (eIds.has(id)) g.classList.add("edge"); });
  svg.querySelectorAll(".edge").forEach((g) => g.querySelectorAll("path").forEach((pth) => { const d = pth.getAttribute("d"); if (!d || (pth.getAttribute("fill") && pth.getAttribute("fill") !== "none")) return; const hp = document.createElementNS("http://www.w3.org/2000/svg", "path"); hp.setAttribute("d", d); hp.setAttribute("class", "hit"); g.appendChild(hp); }));
  if (SC.length) markUnused();
  wireHover();
  if (first) fit();
  highlight.last = first ? null : highlight.last;
  render();
}
// The surfaces a step passes: its `via` list, then `at`. Consecutive pairs that match a transition light that edge.
const hops = (steps) => steps.flatMap((s) => [...(s.via || []), s.at]);
function pathEdges(steps) { const seq = hops(steps), es = new Set(); seq.forEach((a, i) => { const b = seq[i + 1]; if (b) E.forEach((e) => { if (e.s === a && e.t === b) es.add(e.id); }); }); return es; }
function usedEdges() { const u = new Set(); SC.forEach((sc) => sc.paths.forEach((p) => pathEdges(p.steps).forEach((id) => u.add(id)))); return u; }
// Moves no scenario step takes: drawn in orange so they stand out as untested.
function markUnused() {
  const used = usedEdges(); let n = 0; const UN = getComputedStyle(document.documentElement).getPropertyValue("--unused").trim(), INK = getComputedStyle(document.documentElement).getPropertyValue("--unused-ink").trim();
  svg.querySelectorAll("marker").forEach((m) => { if (!m.id || m.id.endsWith("-unused")) return; const c = m.cloneNode(true); c.id = m.id + "-unused"; c.querySelectorAll("[fill]").forEach((x) => { if (x.getAttribute("fill") !== "none") x.setAttribute("fill", UN); }); c.querySelectorAll("[stroke]").forEach((x) => { if (x.getAttribute("stroke") !== "none") x.setAttribute("stroke", UN); }); m.parentNode.appendChild(c); });
  svg.querySelectorAll(".edge").forEach((g) => { if (used.has(g.dataset.id)) return; n++; g.classList.add("unused"); g.querySelectorAll(".edge-stroke").forEach((pth) => { pth.setAttribute("stroke", UN); const m = pth.getAttribute("marker-end"); if (m) pth.setAttribute("marker-end", m.replace(/#([^)]+)\)/, "#$1-unused)")); }); g.querySelectorAll("text").forEach((x) => x.setAttribute("fill", INK)); });
  $("#unused-n").textContent = n;
}
// Hover: a card beside the cursor, and the hovered box with its neighbours and links in focus.
const tip = $("#tip"); let hoverId = null;
function neighbours(id) { const n = new Set([id]), es = new Set(); E.forEach((e) => { if (e.s === id || e.t === id) { n.add(e.s); n.add(e.t); es.add(e.id); } }); return { n, es }; }
function setHover(id) {
  if (!svg || id === hoverId) return; hoverId = id;
  svg.querySelectorAll(".hdim,.hot").forEach((el) => el.classList.remove("hdim", "hot"));
  svg.classList.toggle("hovering", !!id);
  if (!id) { tip.classList.remove("show"); return; }
  let keepN, keepE;
  if (S[id]) ({ n: keepN, es: keepE } = neighbours(id));
  else { const e = E.find((x) => x.id === id); keepN = new Set([e.s, e.t]); keepE = new Set([id]); }
  svg.querySelectorAll(".node,.edge").forEach((g) => { const d = g.dataset.id; const keep = g.classList.contains("node") ? keepN.has(d) : keepE.has(d); g.classList.toggle("hdim", !keep); if (d === id) g.classList.add("hot"); });
  tip.innerHTML = S[id] ? nodeTip(id) : edgeTip(id); tip.classList.add("show");
}
const statusChip = (st) => (st === "proposed" ? `<span class="chip">proposed</span>` : "");
function nodeTip(id) {
  const s = S[id], out = E.filter((e) => e.s === id), inn = E.filter((e) => e.t === id);
  const steps = SC.reduce((a, sc) => a + sc.paths.reduce((b, p) => b + p.steps.filter((st) => st.at === id).length, 0), 0);
  const cur = SC.find((x) => x.id === state.s)?.paths[state.path]; const here = cur ? cur.steps.map((st, i) => (st.at === id ? i + 1 : 0)).filter(Boolean) : [];
  return `<div class="t-h"><b>${esc(s.title)}</b>${statusChip(s.status)}</div>
  ${s.group ? `<div class="t-m">${esc(M.groups[s.group])}</div>` : ""}
  ${s.controls.length ? `<ul>${s.controls.slice(0, 5).map((c) => `<li>${esc(c)}</li>`).join("")}${s.controls.length > 5 ? `<li class="t-m">+${s.controls.length - 5} more</li>` : ""}</ul>` : s.note ? `<div class="t-m">${esc(s.note)}</div>` : ""}
  <div class="t-m">${out.length} ways out · ${inn.length} ways in${SC.length ? ` · ${steps} scenario steps` : ""}${here.length ? ` · step ${here.join(", ")} of this path` : ""}</div>
  ${s.shots[0] ? `<img src="${esc(s.shots[0].src)}" alt="">` : ""}<div class="t-m">Click for the full card</div>`;
}
function edgeTip(id) {
  const e = E.find((x) => x.id === id);
  const uses = SC.flatMap((sc, i) => sc.paths.filter((p) => pathEdges(p.steps).has(e.id)).map((p) => `${i + 1} ${p.name.toLowerCase()}`));
  return `<div class="t-h"><b>${esc(e.label || "(no label)")}</b>${statusChip(e.proposed ? "proposed" : "today")}</div>
  <div>${esc(sName(e.s))} → ${esc(sName(e.t))}</div>${e.note ? `<div class="t-m">${esc(e.note)}</div>` : ""}${SC.length ? (uses.length ? `<div class="t-m">Used by: ${esc(uses.join("; "))}</div>` : `<div class="t-m">No scenario step uses this move</div>`) : ""}`;
}
function placeTip(ev) { const r = tip.getBoundingClientRect(); let x = ev.clientX + 16, y = ev.clientY + 14; if (x + r.width > innerWidth - 8) x = ev.clientX - r.width - 16; if (y + r.height > innerHeight - 8) y = Math.max(8, innerHeight - r.height - 8); tip.style.left = x + "px"; tip.style.top = y + "px"; }
function wireHover() {
  svg.addEventListener("pointermove", (ev) => { if (drag && drag.moved) { setHover(null); return; } const g = ev.target.closest("[data-id].node,[data-id].edge"); setHover(g ? g.dataset.id : null); if (g) placeTip(ev); });
  svg.addEventListener("pointerleave", () => setHover(null));
  svg.addEventListener("click", (ev) => { if (drag && drag.moved) return; const g = ev.target.closest("[data-id].node"); if (!g) return; ev.stopPropagation(); setHover(null); state.node = g.dataset.id; state.tab = "surfaces"; render(); });
}
function apply() { $("#canvas").style.transform = `translate(${view.x}px,${view.y}px) scale(${view.k})`; }
function fit() { if (!svg) return; const st = $("#stage").getBoundingClientRect(); const w = svg.viewBox.baseVal.width || svg.getBBox().width, h = svg.viewBox.baseVal.height || svg.getBBox().height; view.k = Math.min(st.width / w, st.height / h) * 0.98; view.x = (st.width - w * view.k) / 2; view.y = (st.height - h * view.k) / 2; apply(); }
function zoom(f, cx, cy) { const st = $("#stage").getBoundingClientRect(); cx ??= st.width / 2; cy ??= st.height / 2; view.x = cx - (cx - view.x) * f; view.y = cy - (cy - view.y) * f; view.k *= f; apply(); }
$("#fit").onclick = fit; $("#zin").onclick = () => zoom(1.25); $("#zout").onclick = () => zoom(0.8);
$("#clear").onclick = () => { state.path = -1; render(); };
$("#stage").addEventListener("wheel", (e) => { e.preventDefault(); const r = e.currentTarget.getBoundingClientRect(); zoom(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top); }, { passive: false });
let drag = null;
$("#stage").addEventListener("pointerdown", (e) => { if (e.target.closest("button")) return; drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false }; });
addEventListener("pointermove", (e) => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 3) { drag.moved = true; $("#stage").classList.add("drag"); } view.x = drag.vx + dx; view.y = drag.vy + dy; apply(); });
addEventListener("pointerup", () => { drag = null; $("#stage").classList.remove("drag"); });
addEventListener("resize", fit);

function highlight() {
  if (!svg) return;
  svg.querySelectorAll(".badge").forEach((b) => b.remove());
  svg.querySelectorAll(".node-dim,.edge-dim").forEach((el) => el.classList.remove("node-dim", "edge-dim"));
  svg.classList.remove("focus");
  const sc = SC.find((s) => s.id === state.s); const p = sc && sc.paths[state.path];
  if (!p) return;
  svg.classList.add("focus");
  const onNodes = new Set(hops(p.steps)); const onEdges = pathEdges(p.steps);
  svg.querySelectorAll(".node").forEach((g) => { if (!onNodes.has(g.dataset.id)) g.classList.add("node-dim"); });
  svg.querySelectorAll(".edge").forEach((g) => { if (!onEdges.has(g.dataset.id)) g.classList.add("edge-dim"); });
  const per = {}; p.steps.forEach((s, i) => (per[s.at] ??= []).push(i + 1)); let box = null;
  Object.entries(per).forEach(([id, nums]) => {
    const g = svg.querySelector(`[data-id="${CSS.escape(id)}"]`); if (!g) return; const b = g.getBBox();
    box = box ? { x1: Math.min(box.x1, b.x), y1: Math.min(box.y1, b.y), x2: Math.max(box.x2, b.x + b.width), y2: Math.max(box.y2, b.y + b.height) } : { x1: b.x, y1: b.y, x2: b.x + b.width, y2: b.y + b.height };
    nums.forEach((n, j) => { const x = b.x + 12 + j * 24, y = b.y - 2; const bg = document.createElementNS("http://www.w3.org/2000/svg", "g"); bg.setAttribute("class", "badge"); bg.innerHTML = `<circle cx="${x}" cy="${y}" r="11" fill="${kindColor[p.kind]}"></circle><text x="${x}" y="${y}">${n}</text>`; svg.appendChild(bg); });
  });
  // getBBox is in user units; the SVG's viewBox may not start at 0,0, so shift into the drawing's pixel frame.
  const vb = svg.viewBox.baseVal; if (box && vb) { box.x1 -= vb.x; box.x2 -= vb.x; box.y1 -= vb.y; box.y2 -= vb.y; }
  if (box && highlight.last !== state.s + ":" + state.path) { highlight.last = state.s + ":" + state.path; const st = $("#stage").getBoundingClientRect(), pad = 60; const w = box.x2 - box.x1 + pad * 2, h = box.y2 - box.y1 + pad * 2; view.k = Math.min(st.width / w, st.height / h, 1.2); view.x = (st.width - w * view.k) / 2 - (box.x1 - pad) * view.k; view.y = (st.height - h * view.k) / 2 - (box.y1 - pad) * view.k; apply(); }
}

// panel
function stepPic(shot, showScreens) {
  if (!shot || !shot.src) return "";
  const tags = [];
  if (shot.below_fold) tags.push(`<span class="tag fold">Starts below the fold: has to be scrolled to</span>`);
  if (shot.inner_scroller) tags.push(`<span class="tag">Sits in a box that scrolls on its own</span>`);
  if (shot.missing) tags.push(`<span class="tag miss">Target not found on this screen</span>`);
  if (showScreens !== false && shot.screens >= 1.3) tags.push(`<span class="tag">This page is ${esc(shot.screens)} screens tall</span>`);
  return `<div class="stepshot">${tags.join("")}<img class="shot" src="${esc(shot.src)}"${shot.full ? ` data-full="${esc(shot.full)}"` : ""} alt="${esc(shot.label || "Step picture")}" loading="lazy"></div>`;
}
function scenarioPanel(sc) {
  const rows = sc.paths.map((p, i) => { const o = odds(p.steps); return `<div class="pathrow ${i === state.path ? "on" : ""}" data-p="${i}"><span class="dot" style="background:${kindColor[p.kind]}"></span><span>${esc(p.name)}${uptakeLine(p.steps)}</span><span class="meta odds">${p.steps.length} steps</span><span class="pct ${cls(o)}">${pct(o)}</span></div>`; }).join("");
  const exist = sc.paths.filter((p) => p.kind !== "proposed").map((p) => odds(p.steps)), prop = sc.paths.filter((p) => p.kind === "proposed").map((p) => odds(p.steps));
  const before = anyOf(exist), after = anyOf([...exist, ...prop]);
  const summary = sc.paths.length > 1 && (exist.length || prop.length) ? `<div class="meta" style="margin-top:6px">${exist.length ? `Trying ${exist.length > 1 ? "each path that exists today in turn" : "the path that exists today"}: <b class="${cls(before)}">${pct(before)}</b>` : ""}${prop.length && exist.length ? " · " : ""}${prop.length ? `adding the proposed path${prop.length > 1 ? "s" : ""}: <b class="${cls(after)}">${pct(after)}</b>` : ""}</div>` : "";
  const p = sc.paths[state.path]; let cum = 1;
  const steps = p ? p.steps.map((s, i) => { cum = cum == null || s.p == null ? null : cum * s.p; return `<li><span class="num" style="background:${kindColor[p.kind]}">${i + 1}</span><div><div>${verbHtml(s.verbs)} ${esc(s.do)}</div><div class="surf">${esc(sName(s.at))}${s.see ? " · sees: " + esc(s.see) : ""}</div>${s.why ? `<div class="why">${esc(s.why)}</div>` : ""}${s.hidden || s.told != null || s.uptake ? `<div class="stepdisc">${s.hidden ? `<span class="tag hid">Hidden: ${esc(s.hidden)}</span>` : ""}${toldTag(s)}${s.uptake ? `<span class="tag">After launch: ${pct(s.uptake.aware)} aware × ${pct(s.uptake.chooses)} choose it = ${pct(s.uptake.aware * s.uptake.chooses)}${s.uptake.source ? ` (${esc(s.uptake.source)})` : ""}</span>` : ""}</div>` : ""}${s.adds ? `<div class="adds ${/^Exists today/i.test(s.adds) ? "today" : ""}">${esc(s.adds)}</div>` : ""}${stepPic(s.shot)}</div><div class="pbar ${cls(s.p)}">${pct(s.p)}${s.p != null ? `<div class="cum">${pct(cum)}</div>` : ""}</div></li>`; }).join("") : "";
  const pics = p && (p.steps.some((s) => s.shot) || p.end_shot);
  return `<h2>${SC.indexOf(sc) + 1}. ${esc(sc.title)}</h2>
  ${sc.who || sc.question ? `<p class="q">${sc.who ? `<b>${esc(sc.who)}</b> ` : ""}${sc.question ? `They ask: “${esc(sc.question)}”` : ""}</p>` : ""}
  ${sc.story ? `<p class="story">${esc(sc.story)}</p>` : ""}
  ${sc.expect.length ? `<h3>Expected: where the person should land</h3><div class="gold">${sc.expect.map((g) => `<div class="g"><div class="gv">${esc(g.value)}</div>${g.where ? `<div class="gw">${esc(g.where)}</div>` : ""}${g.means ? `<div class="gm">${esc(g.means)}</div>` : ""}</div>`).join("")}</div>` : ""}
  <h3>Paths and the estimated odds of landing</h3>${rows}${summary}
  ${p ? `<h3>${esc(p.name)}: step by step</h3>${pics ? `<div class="meta">Each picture shows the screen at the start of the step, with a ring on where to act. Click one to enlarge it.</div>` : ""}<ol class="steps">${steps}</ol>${p.end_shot ? `<div class="endpic"><b>After the last step</b>${stepPic(p.end_shot)}</div>` : ""}` : ""}
  ${sc.wrong_turns.length ? `<h3>Wrong turns</h3><table class="wrong">${sc.wrong_turns.map((w) => `<tr><td>${w.at ? `<a href="#" data-node="${esc(w.at)}">${esc(sName(w.at))}</a>` : ""}</td><td>${esc(w.turn)}${w.cost ? `<div class="why">${esc(w.cost)}</div>` : ""}</td></tr>`).join("")}</table>` : ""}
  ${sc.gaps.length ? `<h3>Gaps it hits</h3><ul class="plain">${sc.gaps.map((g) => `<li>${esc(g)}</li>`).join("")}</ul>` : ""}`;
}
function surfacesPanel() {
  const groups = Object.entries(M.groups).map(([g, t]) => [g, t]).concat([["", "Other"]]);
  const row = (id) => { const s = S[id], out = E.filter((e) => e.s === id).length, steps = SC.reduce((a, sc) => a + sc.paths.reduce((b, p) => b + p.steps.filter((st) => st.at === id).length, 0), 0); return `<div class="srow" data-node="${esc(id)}"><span class="sn">${esc(s.title)} ${statusChip(s.status)}</span><span class="sm">${out} out${SC.length ? ` · ${steps} steps` : ""}</span>${s.summary || s.controls.length ? `<span class="sd">${esc(s.summary || s.controls.slice(0, 3).join(", "))}</span>` : ""}</div>`; };
  const nToday = Object.values(S).filter((s) => s.status !== "proposed").length, nProp = Object.keys(S).length - nToday;
  return `<h2>${esc(M.title)}</h2><div class="meta">${nToday} surfaces today${nProp ? ` · ${nProp} proposed` : ""} · ${E.length} moves between them${SC.length ? ` · ${SC.length} scenarios` : ""}</div>
  ${M.subtitle ? `<p class="story">${esc(M.subtitle)}</p>` : ""}
  ${groups.map(([g, t]) => { const ids = Object.keys(S).filter((id) => (S[id].group || "") === g); return ids.length ? `<h3>${esc(t)}</h3>${ids.map(row).join("")}` : ""; }).join("")}`;
}
function surfacePanel(id) {
  const s = S[id]; if (!s) return surfacesPanel();
  const used = SC.flatMap((sc, n) => sc.paths.map((p, i) => ({ sc, n, p, i })).filter((x) => x.p.steps.some((st) => st.at === id)));
  const out = E.filter((e) => e.s === id), inn = E.filter((e) => e.t === id);
  const move = (e, other) => `<li>${esc(e.label || "(no label)")} ${e.s === id ? "→" : "←"} <a href="#" data-node="${esc(other)}">${esc(sName(other))}</a>${e.proposed ? ' <span class="chip">proposed</span>' : ""}</li>`;
  return `<a href="#" class="back" data-node="">← All surfaces</a><h2>${esc(s.title)}</h2><div class="meta">${s.status === "proposed" ? '<span class="chip">proposed</span> · ' : ""}${esc(M.groups[s.group] || "")}${s.capability ? ` · capability <code>${esc(s.capability)}</code>` : ""}</div>
  ${s.summary ? `<p class="story">${esc(s.summary)}</p>` : ""}
  ${s.controls.length ? `<h3>On screen</h3><ul class="plain">${s.controls.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}
  ${s.note ? `<div class="note">${esc(s.note)}</div>` : ""}
  ${s.shots.map((m, i) => `${m.label ? `<div class="meta" style="margin-top:8px">${esc(m.label)}</div>` : ""}<img class="shot" src="${esc(m.src)}"${m.full ? ` data-full="${esc(m.full)}"` : ""} alt="${esc(m.label || s.title)}"${i ? ' loading="lazy"' : ""}>`).join("")}
  <h3>Out of here</h3><ul class="plain">${out.map((e) => move(e, e.t)).join("") || "<li class=meta>none</li>"}</ul>
  <h3>Into here</h3><ul class="plain">${inn.map((e) => move(e, e.s)).join("") || "<li class=meta>none</li>"}</ul>
  ${s.files.length ? `<h3>Files</h3><ul class="plain">${s.files.map((f) => `<li class="file">${esc(f)}</li>`).join("")}</ul>` : ""}
  ${SC.length ? `<h3>Scenario steps that pass here</h3><ul class="plain">${used.map((x) => `<li><a href="#" data-sp="${esc(x.sc.id)}:${x.i}">${x.n + 1}. ${esc(x.sc.title)}</a> <span class="meta">${esc(x.p.name)}</span></li>`).join("") || "<li class=meta>none</li>"}</ul>` : ""}`;
}
function gapsPanel() {
  const num = (id) => SC.findIndex((s) => s.id === id) + 1;
  return `<h2>Gaps</h2><p class="meta">What the app can't do yet, and the scenarios that run into it.</p>
  <table><tr><th>Gap</th><th>Scenarios</th></tr>${M.gaps.map((g) => `<tr><td><b>${esc(g.title)}</b>${g.detail ? `<div class="why">${esc(g.detail)}</div>` : ""}</td><td class="odds">${g.scenarios.filter((id) => num(id)).map((id) => `<a href="#" data-sp="${esc(id)}:0">${num(id)}</a>`).join(" ")}</td></tr>`).join("")}</table>`;
}
function aboutPanel() {
  const usedVerbs = new Set(SC.flatMap((sc) => sc.paths.flatMap((p) => p.steps.flatMap((s) => s.verbs))));
  const verbs = Object.entries(V).filter(([k]) => usedVerbs.has(k));
  const para = (t) => String(t).split(/\n\s*\n/).map((x) => `<p>${esc(x.trim())}</p>`).join("");
  const kinds = M.kinds.filter((k) => SC.some((sc) => sc.paths.some((p) => p.kind === k)));
  return `<h2>How to read this</h2>${M.context ? para(M.context) : ""}<ul class="plain" style="margin-top:8px">
  <li><b>The graph</b> is every surface of the app (a screen, panel, dialog or menu) and the moves between them. Solid: exists today. Dashed violet: proposed, drawn in the group where it would live. Hover a box or a line for its card; click a box for the full card.</li>
  ${SC.length ? `<li><b>Pick a scenario</b> (1 to ${SC.length}) and a path; its steps light up and number on the graph. Orange lines are moves no scenario step takes.</li>
  ${kinds.length ? `<li><b>Path kinds</b> this map uses: ${kinds.map((k) => `<span class="dot" style="background:${kindColor[k]};margin:0 4px 0 2px"></span>${esc(kindLabel(k))}`).join(", ")}.</li>` : ""}
  <li><b>Odds</b> are estimates, not measurements: the chance that someone who uses the app regularly, and has been told about each feature once, picks the right option at that step with what the screen offers. Today's and proposed steps are scored on the same table. A path's odds are the product of its steps. "Trying each path in turn" is the chance at least one path lands.</li>
  ${SC.some((sc) => sc.paths.some((p) => p.steps.some((s) => s.hidden))) ? `<li><b>Hidden moves</b> (a shortcut, a hover, a drag, a value with no sign it can be clicked) are scored by whether the person was told about them; the tag under the step says how, or "Never shown".</li>` : ""}
  ${SC.some((sc) => sc.paths.some((p) => takeUp(p.steps) != null)) ? `<li><b>After launch</b> is a separate figure: the share of people who move to a new feature, aware of it × choosing it over the way they know. Under a path, it's the share who take that path right after launch, and the share who take it and land.</li>` : ""}
  <li><b>Expected</b> values say where the person should end up, so a reader can see where a path falls short. They are not assertions.</li>
  <li>On a proposed path, a violet note says what has to exist for the step to work; a grey note means it works today.</li>` : `<li>No scenarios yet. Add one to walk a named person through a job, step by step.</li>`}
  ${verbs.length ? `<li><b>Verbs.</b> Every step starts with one or two, so it's clear whether the person acts, reads or thinks:<table class="vt">${verbs.map(([k, d]) => `<tr><td>${verbHtml([k])}</td><td>${esc(d.does)}</td></tr>`).join("")}</table></li>` : ""}</ul>
  ${M.sources.length ? `<h3>Sources</h3><ul class="plain">${M.sources.map((s) => (typeof s === "string" ? `<li>${esc(s)}</li>` : `<li>${s.href ? `<a href="${esc(s.href)}" target="_blank" rel="noopener">${esc(s.label || s.href)}</a>` : esc(s.label)}${s.note ? ` <span class="meta">${esc(s.note)}</span>` : ""}</li>`)).join("")}</ul>` : ""}
  <p class="meta" style="margin-top:14px">Rendered from <code>${esc(M.source)}</code> at ${esc(new Date(M.rendered).toLocaleString())}.</p>`;
}
$("#panel").addEventListener("click", (e) => {
  const pr = e.target.closest(".pathrow"); if (pr) { state.path = Number(pr.dataset.p); render(); return; }
  const a = e.target.closest("[data-node],a[data-sp]");
  if (a) { e.preventDefault(); if (a.dataset.sp) { const [s, i] = a.dataset.sp.split(":"); state.s = s; state.path = Number(i); state.tab = "scenario"; } else { state.node = a.dataset.node; state.tab = "surfaces"; } render(); return; }
  const img = e.target.closest(".shot"); if (img) { const lb = $("#lightbox"); lb.dataset.crop = img.getAttribute("src"); lb.dataset.full = img.dataset.full || ""; lb.dataset.showing = "crop"; $("#lightbox img").src = img.getAttribute("src"); $("#lbswap").style.display = img.dataset.full ? "" : "none"; $("#lbswap").textContent = "Show the whole screen"; lb.style.display = "grid"; }
});
$("#lightbox").onclick = (e) => { const lb = $("#lightbox"); if (e.target.id === "lbswap") { const full = lb.dataset.showing === "full"; lb.dataset.showing = full ? "crop" : "full"; $("#lightbox img").src = full ? lb.dataset.crop : lb.dataset.full; e.target.textContent = full ? "Show the whole screen" : "Show the cropped spot"; return; } lb.style.display = "none"; };
addEventListener("keydown", (e) => { if (e.key === "Escape") $("#lightbox").style.display = "none"; });

function render() {
  const sc = SC.find((s) => s.id === state.s) || SC[0];
  document.querySelectorAll("#scen button").forEach((b) => b.classList.toggle("on", !!sc && b.dataset.s === sc.id));
  $("#paths").innerHTML = sc ? sc.paths.map((p, i) => `<button type="button" data-p="${i}" class="${i === state.path ? "on" : ""}"><span class="dot" style="background:${kindColor[p.kind]};margin-right:5px"></span>${esc(p.name)}</button>`).join("") : "";
  $("#tabs").innerHTML = tabs().map(([t, l]) => `<button type="button" data-t="${t}" class="${t === state.tab ? "on" : ""}">${l}</button>`).join("");
  $("#panel").innerHTML = state.tab === "surfaces" ? (state.node ? surfacePanel(state.node) : surfacesPanel()) : state.tab === "gaps" ? gapsPanel() : state.tab === "about" ? aboutPanel() : sc ? scenarioPanel(sc) : surfacesPanel();
  // A different card starts at its top; switching paths inside one scenario keeps the reader's place.
  const key = state.tab + "|" + (state.tab === "surfaces" ? state.node : state.tab === "scenario" ? state.s : "");
  if (key !== render.key) { $("#panel").scrollTop = 0; render.key = key; }
  highlight(); saveUrl();
}

init(window.FLOW_MAP, true);

// Served from localhost (render.mjs --watch beside `python3 -m http.server`): redraw in place when map.js changes, keeping zoom.
if (/^(127\.0\.0\.1|localhost)$/.test(location.hostname)) {
  let stamp = null;
  setInterval(async () => {
    try {
      const r = await fetch("map.js", { method: "HEAD", cache: "no-store" }); const m = r.headers.get("Last-Modified");
      if (stamp && m !== stamp) { const t = await fetch("map.js", { cache: "no-store" }).then((x) => x.text()); new Function(t)(); init(window.FLOW_MAP, false); flash("Map updated"); }
      stamp = m;
    } catch {}
  }, 1500);
}
function flash(msg) { tip.innerHTML = `<b>${esc(msg)}</b>`; tip.style.left = "14px"; tip.style.top = "54px"; tip.classList.add("show"); setTimeout(() => tip.classList.remove("show"), 1400); }
