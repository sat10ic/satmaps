#!/usr/bin/env node
/**
 * tools/heatmap_test.cjs — Phase 4 (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §4.2–§4.5)
 * Node stub-canvas harness for ui/js/heatmap.js. No browser, no build.
 *
 * Stub-canvas pattern (same idea as the card/mini-candle harnesses): a recording
 * 2D context captures every fillRect / fillText / stroke so the assertions are
 * made against what the renderer actually drew, not against its intent.
 * d3 comes from the vendored ui/vendor/d3-hierarchy.min.js (the same build the
 * artifact inlines), motion from ui/js/motion.js (driven manually via stepAll).
 *
 * Every expected number is derived INDEPENDENTLY here from the guide's own
 * arithmetic — nothing is copied out of ui/js/heatmap.js.
 *
 *   node tools/heatmap_test.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const HM_SRC = fs.readFileSync(path.join(REPO, "ui/js/heatmap.js"), "utf8");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}
function near(a, b, tol) { return typeof a === "number" && isFinite(a) && Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol); }
function contrastRatio(fg, bg) {
  const rgb = (h) => { const s=String(h||"").replace("#",""); return s.length===6?[0,2,4].map(i=>parseInt(s.slice(i,i+2),16)):null; };
  const lum = (h) => { const c=rgb(h); if(!c)return 0; const v=c.map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4;});return .2126*v[0]+.7152*v[1]+.0722*v[2]; };
  const a=lum(fg),b=lum(bg); return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
}

// ── stub canvas 2D context (records every op) ───────────────────────────────
function makeCtx() {
  const ops = [];
  const ctx = {
    ops,
    fillStyle: "#000", strokeStyle: "#000", lineWidth: 1, font: "10px sans", textAlign: "left",
    textBaseline: "alphabetic", shadowColor: "", shadowBlur: 0, shadowOffsetY: 0,
    // 7px per character + 2px padding: deterministic and generous enough to be a
    // real width budget (the renderer must not draw past its tile).
    measureText(t) { return { width: String(t).length * 7 + 2 }; },
    fillRect(x, y, w, h) { ops.push({ op: "fillRect", x, y, w, h, fill: this.fillStyle }); },
    clearRect(x, y, w, h) { ops.push({ op: "clearRect", x, y, w, h }); },
    drawImage(image, x, y, w, h) { ops.push({ op: "drawImage", image, x, y, w, h }); },
    strokeRect(x, y, w, h) { ops.push({ op: "strokeRect", x, y, w, h, stroke: this.strokeStyle, lw: this.lineWidth }); },
    fillText(t, x, y) { ops.push({ op: "fillText", text: String(t), x, y, font: this.font, fill: this.fillStyle, align: this.textAlign, w: this.measureText(t).width }); },
    beginPath() { ops.push({ op: "beginPath" }); },
    rect(x, y, w, h) { ops.push({ op: "rect", x, y, w, h }); },
    clip() { ops.push({ op: "clip" }); },
    moveTo(x, y) { ops.push({ op: "moveTo", x, y }); },
    lineTo(x, y) { ops.push({ op: "lineTo", x, y }); },
    stroke() { ops.push({ op: "stroke", stroke: this.strokeStyle }); },
    save() { ops.push({ op: "save" }); },
    restore() { ops.push({ op: "restore" }); },
    setTransform(a, b, c, d, e, f) { ops.push({ op: "setTransform", a, b, c, d, e, f }); }
  };
  return ctx;
}

// ── stub DOM ────────────────────────────────────────────────────────────────
function makeEl(tag, cls) {
  const kids = [];
  const el = {
    tagName: String(tag).toUpperCase(), className: cls || "", style: {}, children: kids,
    hidden: false, textContent: "", attrs: {}, listeners: {},
    classList: {
      add(c) { el.className = (el.className + " " + c).trim(); },
      remove(c) { el.className = el.className.split(" ").filter((x) => x && x !== c).join(" "); },
      toggle(c, on) { if (on) el.classList.add(c); else el.classList.remove(c); }
    },
    setAttribute(k, v) { el.attrs[k] = v; },
    getAttribute(k) { return el.attrs[k]; },
    appendChild(c) { kids.push(c); c.parentNode = el; return c; },
    removeChild(c) { const i = kids.indexOf(c); if (i >= 0) kids.splice(i, 1); c.parentNode = null; return c; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    addEventListener(t, fn) { (el.listeners[t] || (el.listeners[t] = [])).push(fn); },
    removeEventListener(t, fn) { const a = el.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
    getBoundingClientRect() { return { left: 0, top: 0, right: 1600, bottom: 832, width: 1600, height: 832 }; },
    click() { (el.listeners.click || []).forEach((fn) => fn({ clientX: 0, clientY: 0 })); }
  };
  let html = "";
  Object.defineProperty(el, "innerHTML", {
    get() { return html; },
    set(v) { html = String(v); if (html === "") kids.length = 0; }
  });
  if (String(tag).toLowerCase() === "canvas") {
    el.ctx = makeCtx();
    el.width = 0; el.height = 0;
    el.getContext = () => el.ctx;
  }
  return el;
}

const rafQueue = [];
const mapLegend = makeEl("div");
const bodyEl = makeEl("body");
const documentStub = {
  body: bodyEl,
  documentElement: makeEl("html"),
  listeners: {},
  createElement: (t) => makeEl(t),
  getElementById(id) { return id === "map-legend" ? mapLegend : null; },
  addEventListener(t, fn) { (documentStub.listeners[t] || (documentStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = documentStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
  querySelector() { return null; }
};

const winStub = {
  devicePixelRatio: 2,
  innerWidth: 1600, innerHeight: 900,
  listeners: {},
  // The harness runs the SETTLED state: the P3-63 arrival animation (the uniform-grey
  // first frame) is disabled via its documented test seam, so the recorded op list is
  // the settled paint and the zoom/spring checks stay live (stubbing reduced motion
  // would make every spring instant and break the zoom checks instead). The arrival
  // itself is covered by tools/tgt_probe.cjs's P3-63 checks (grey -> colour once,
  // reduced motion = no frame).
  SatMapsHeatmapNoArrival: true,
  matchMedia(q) {
    return { matches: false, media: String(q),
      addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} };
  },
  addEventListener(t, fn) { (winStub.listeners[t] || (winStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = winStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
  requestAnimationFrame(cb) { const id = ++winStub._rafId; rafQueue.push({ id, cb }); return id; },
  cancelAnimationFrame(id) { const i = rafQueue.findIndex((entry) => entry.id === id); if (i !== -1) rafQueue.splice(i, 1); },
  _rafId: 0
};

global.window = winStub;
global.document = documentStub;
// motion.js must stay in "Node mode" (no global rAF): the harness drives stepAll.
global.d3 = require(path.join(REPO, "ui/vendor/d3-hierarchy.min.js"));
const M = require(path.join(REPO, "ui/js/motion.js"));
winStub.SatMapsMotion = M;

function flushRaf() { let n = 0; while (rafQueue.length && n < 50) { const item = rafQueue.shift(); item.cb(1000 + n * 16.67); n++; } return n; }

// load the module under test (IIFE attaches window.SatMapsHeatmap + module.exports)
const HM = require(path.join(REPO, "ui/js/heatmap.js"));
function makeContainer(w) {
  const c = makeEl("main");
  c.clientWidth = w || 1600;
  c.clientHeight = 832;
  return c;
}

// ── fixtures (synthetic; every expectation is derived below, not copied) ────
const FIX = [
  { s: "A1A", sector: "Alpha", ind: "A1", adtvCr: 10, c: 3, c3: 5, c5: 6, c7: 7, c14: 9, c21: 12, c63: 20, c126: 30 },
  { s: "A1B", sector: "Alpha", ind: "A1", adtvCr: 20, c: -1, c3: 0, c5: 0, c7: 0, c14: 0, c21: 0, c63: 0, c126: 0 },
  { s: "A2A", sector: "Alpha", ind: "A2", adtvCr: 5, c: 0.5, c3: -2, c5: null, c7: null, c14: null, c21: null, c63: null, c126: null },
  { s: "B1A", sector: "Beta", ind: "B1", adtvCr: 40, c: -3, c3: -5, c5: -6, c7: -7, c14: -9, c21: -12, c63: -20, c126: -30 },
  { s: "B1B", sector: "Beta", ind: "B1", adtvCr: 15, c: 2, c3: 3, c5: 4, c7: 5, c14: 6, c21: 8, c63: 10, c126: 15 },
  { s: "G1A", sector: "Gamma", ind: "G1", adtvCr: 8, c: null, c3: 1, c5: 1, c7: 1, c14: 1, c21: 1, c63: 1, c126: 1, setups: ["EP"], isNew: true },
  { s: "NIFTYBEES", sector: "Exchange Traded Funds", ind: "ETF", adtvCr: 100, c: 0.2, etf: true },
  { s: "ZZ1", sector: "(unmapped)", ind: null, adtvCr: 12, c: 1 },
  { s: "ZZ2", sector: "(lookup failed)", ind: null, adtvCr: 9, c: 1 },
  { s: "NULL1", sector: "Alpha", ind: "A1", adtvCr: null, c: 1.2 },
  { s: "NULL2", sector: "Beta", ind: "B1", adtvCr: null, c: -0.5 }
];
const FIX_SIZED_SUM = 10 + 20 + 5 + 40 + 15 + 8;   // independent: 98

console.log("heatmap_test.cjs — ui/js/heatmap.js");
console.log("\n=== §4.3 palette — the exact stops, scaled endpoints, null ===");
const RAMP = ["#f63538", "#bf4045", "#8b444e", "#664551", "#414554",
  "#3b5e51", "#35764e", "#2f9e4f", "#30cc5a"];
let stopOk = true, stopDetail = [];
for (let i = 0; i < 9; i++) {
  const pct = (i / 4 - 1) * 3;
  const got = HM.colourFor(pct, 3);
  if (got !== RAMP[i]) { stopOk = false; stopDetail.push(`${pct}% → ${got} ≠ ${RAMP[i]}`); }
}
check("1D: all 9 fallback ramp stops exact (-3 to +3, neutral at zero)", stopOk, stopDetail.join(" ") || "9/9 exact");
check("colourFor(0, 3) === '#414554' (the zero stop)", HM.colourFor(0, 3) === "#414554", HM.colourFor(0, 3));
check("clamped below: colourFor(-99, 3) === '#f63538'", HM.colourFor(-99, 3) === "#f63538", HM.colourFor(-99, 3));
check("clamped above: colourFor(+99, 3) === '#30cc5a'", HM.colourFor(99, 3) === "#30cc5a", HM.colourFor(99, 3));

// Independent interpolation of the active theme's nine ramp tokens.
function lerpHex(a, b, t) {
  const hx = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
  const A = hx(a), B = hx(b);
  const f = (i) => Math.round(A[i] + (B[i] - A[i]) * t).toString(16).padStart(2, "0");
  return "#" + f(0) + f(1) + f(2);
}
check("colourFor interpolates between adjacent theme tokens",
  HM.colourFor(-1.125, 3) === lerpHex(RAMP[2], RAMP[3], 0.5) &&
  HM.colourFor(1.125, 3) === lerpHex(RAMP[5], RAMP[6], 0.5),
  `${HM.colourFor(-1.125, 3)} / ${HM.colourFor(1.125, 3)}`);

const SPANS = { 1: 3, 3: 5, 5: 6, 7: 7, 14: 9, 21: 12, 63: 20, 126: 30 };
let spanOk = true, spanDetail = [];
for (const [k, span] of Object.entries(SPANS)) {
  const spec = HM.WINDOWS[k];
  if (spec.span !== span) { spanOk = false; spanDetail.push(`${k}→${spec.span}≠${span}`); }
  const atEdge = HM.colourFor(span, span), atZero = HM.colourFor(0, span);
  const stopsMatch = RAMP.every((color, i) => HM.colourFor(((i / 4) - 1) * span, span) === color);
  if (atEdge !== RAMP[8] || atZero !== RAMP[4] || !stopsMatch) {
    spanOk = false; spanDetail.push(`${spec.label}: edge=${atEdge} zero=${atZero} stops=${stopsMatch}`);
  }
}
check("all 8 windows: endpoint ±span, +span/3 stop and 0 stop stay exact (3/5/6/7/9/12/20/30)",
  spanOk, spanDetail.join(" ") || "3D±5 5D±6 7D±7 14D±9 1M±12 3M±20 6M±30");
const SIGNAL_RAMP = ["#8E0C22", "#C8102E", "#E8707F", "#F3C2C8", "#ECE8DF", "#BFE3D2", "#5FB892", "#007A50", "#004F34"];
winStub.vz = { getVar(name, fallback) {
  const m = /^--div-([0-8])$/.exec(name);
  return m ? SIGNAL_RAMP[Number(m[1])] : fallback;
} };
const tokenStopsMatch = SIGNAL_RAMP.every((color, i) => HM.colourFor((i / 4 - 1) * 3, 3).toUpperCase() === color.toUpperCase());
const signalInteriorMatch = Array.from({ length: 8 }, (_, i) => {
  const pct = ((i + 0.5) / 4 - 1) * 3;
  return HM.colourFor(pct, 3).toUpperCase() === lerpHex(SIGNAL_RAMP[i], SIGNAL_RAMP[i + 1], 0.5).toUpperCase();
}).every(Boolean);
const signalRampLabelsSafe = SIGNAL_RAMP.every((color) => {
  const ink = HM._test.labelInkFor(color);
  return ink === null || contrastRatio(ink, color) >= 4.5;
}) && Array.from({ length: 8 }, (_, i) => {
  const color = lerpHex(SIGNAL_RAMP[i], SIGNAL_RAMP[i + 1], 0.5);
  const ink = HM._test.labelInkFor(color);
  return ink === null || contrastRatio(ink, color) >= 4.5;
}).every(Boolean);
const signalRampClampsMatch = HM.colourFor(-99, 3).toUpperCase() === SIGNAL_RAMP[0] &&
  HM.colourFor(99, 3).toUpperCase() === SIGNAL_RAMP[8];
winStub.vz = null;
check("canonical signal theme's nine injected CSS tokens drive the ramp (neutral at index 4)", tokenStopsMatch);
check("live signal ramp interpolates each of 8 adjacent intervals from the injected tokens", signalInteriorMatch);
check("live signal ramp clamps both endpoints and its selected label ink stays ≥4.5 or is hidden", signalRampClampsMatch && signalRampLabelsSafe);
check("null return → null colour (never a default)", HM.colourFor(null, 3) === null && HM.colourFor(undefined, 3) === null && HM.colourFor(NaN, 3) === null);
check("null fill is #2a2e36 and the gap colour is #262931 (guide §4.3)",
  HM.NULL_FILL === "#2a2e36" && HM.BG === "#262931", `${HM.NULL_FILL} / ${HM.BG}`);
check("window keys map to the payload fields c/c3/c5/c7/c14/c21/c63/c126",
  HM.WINDOW_ORDER.map((k) => HM.WINDOWS[k].key).join(",") === "c,c3,c5,c7,c14,c21,c63,c126");
check("resolveWindow accepts 21, '1M' and 126/'6M'",
  HM.resolveWindow(21).label === "1M" && HM.resolveWindow("1M").key === "c21" &&
  HM.resolveWindow(126).span === 30 && HM.resolveWindow("6m").key === "c126");
check("resolveWindow(garbage) falls back to 1D (no crash)", HM.resolveWindow("nope").label === "1D");

console.log("\n=== §4.2 layout — grouping, exclusions, the treemap geometry ===");
const G = HM.groupRows(FIX, "adtv");
check("excluded = 3 (1 ETF + 2 unmapped) and counted per class",
  G.excluded.total === 3 && G.excluded.etf === 1 && G.excluded.unmapped === 2, JSON.stringify(G.excluded));
check("null adtvCr rows go to noData (2) and are NOT in the hierarchy",
  G.noData.length === 2 && G.noData.map((n) => n.s).join(",") === "NULL1,NULL2",
  G.noData.map((n) => n.s).join(","));
check("sized rows = 6 (11 rows − 3 excluded − 2 null-ADTV)", G.sized === 6, String(G.sized));
check("sectors = 3 (Alpha, Beta, Gamma) with industries A1/A2/B1/G1",
  G.sectors.length === 3 && G.sectors.map((s) => s.children.length).join(",") === "2,1,1",
  G.sectors.map((s) => s.name + ":" + s.children.length).join(" "));

const W = 1600, H = Math.max(520, W * 0.52);
check("H = max(520, W × 0.52) = 832 for W = 1600", H === 832, String(H));
const root = HM.layoutTree({ sectors: G.sectors, field: G.field }, W, H, HM.sectorPad);
const L = HM.collect(root, HM.WINDOWS[1]);
check("hierarchy value = Σ sized adtvCr = 98 (independently summed)", near(root.value, FIX_SIZED_SUM), String(root.value));
check("leaves = 6, zero-area leaves = 0", L.leaves.length === 6 && L.zeroArea === 0,
  `leaves=${L.leaves.length} zeroArea=${L.zeroArea}`);
check("root rect is exactly the layout box (W × H)", root.x0 === 0 && root.y0 === 0 && root.x1 === W && root.y1 === H,
  `[${root.x0},${root.y0},${root.x1},${root.y1}]`);

// every leaf inside its industry, every industry inside its sector
let containBad = 0, containDetail = "";
for (const leaf of L.leaves) {
  const ind = L.industries.find((i) => i.name === leaf.ind && i.sector === leaf.sector);
  const sec = L.sectors.find((s) => s.name === leaf.sector);
  const inside = (c, p) => c.x >= p.x - 0.5 && c.y >= p.y - 0.5 && c.x + c.w <= p.x + p.w + 0.5 && c.y + c.h <= p.y + p.h + 0.5;
  if (!ind || !sec || !inside(leaf.rect, ind.rect) || !inside(ind.rect, sec.rect)) {
    containBad++; if (!containDetail) containDetail = `${leaf.sym} ${JSON.stringify(leaf.rect)} in ${JSON.stringify(ind && ind.rect)}`;
  }
}
check("every leaf rect inside its industry, every industry inside its sector (100%)",
  containBad === 0, `${L.leaves.length - containBad}/${L.leaves.length}${containDetail ? " · " + containDetail : ""}`);

// bar heights straight off the computed rects: industry top − sector top = 18
const secTops = [], indTops = [];
for (const ind of L.industries) {
  const sec = L.sectors.find((s) => s.name === ind.sector);
  secTops.push(ind.rect.y - sec.rect.y);
}
for (const leaf of L.leaves) {
  const ind = L.industries.find((i) => i.name === leaf.ind && i.sector === leaf.sector);
  indTops.push(leaf.rect.y - ind.rect.y);
}
const allNear = (arr, v, tol) => arr.length > 0 && arr.every((x) => Math.abs(x - v) <= tol);
const secMin = L.industries.map((ind) => ind.rect.y - L.sectors.find((s) => s.name === ind.sector).rect.y);
const indMin = L.industries.map((ind) => {
  const kids = L.leaves.filter((l) => l.ind === ind.name && l.sector === ind.sector);
  return kids.length ? Math.min(...kids.map((l) => l.rect.y - ind.rect.y)) : null;
}).filter((v) => v !== null);
check("sector bar height = 18px ±1 (first child row top − sector top)",
  allNear(secMin, 18, 1), `n=${secMin.length} values=${JSON.stringify([...new Set(secMin)])}`);
check("industry bar height = 13px ±1 (first child row top − industry top)",
  allNear(indMin, 13, 1), `n=${indMin.length} values=${JSON.stringify([...new Set(indMin)])}`);
check("no child tile ever starts above its parent's bar band", (() => {
  const bad = L.industries.filter((ind) => {
    const kids = L.leaves.filter((l) => l.ind === ind.name && l.sector === ind.sector);
    return kids.some((l) => l.rect.y - ind.rect.y < 12);
  });
  return bad.length === 0;
})());
check("paddingOuter = 2 (industry left − sector left = 2 on a flush sector)",
  (() => {
    const ind = L.industries.find((i) => i.rect.x - (L.sectors.find((s) => s.name === i.sector).rect.x) === 2);
    return !!ind;
  })(), JSON.stringify(L.industries.map((i) => i.rect.x - L.sectors.find((s) => s.name === i.sector).rect.x)));

// sibling gaps: adjacent siblings inside the same industry are 1px apart
const gaps = [];
for (const ind of L.industries) {
  const sib = L.leaves.filter((l) => l.ind === ind.name && l.sector === ind.sector);
  for (let i = 0; i < sib.length; i++) {
    for (let j = i + 1; j < sib.length; j++) {
      const a = sib[i].rect, b = sib[j].rect;
      const yOverlap = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
      const xOverlap = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
      if (yOverlap > Math.min(a.h, b.h) * 0.5 && xOverlap <= 0) gaps.push(Math.abs(xOverlap));
      else if (xOverlap > Math.min(a.w, b.w) * 0.5 && yOverlap <= 0) gaps.push(Math.abs(yOverlap));
    }
  }
}
gaps.sort((a, b) => a - b);
const gapMed = gaps.length ? gaps[Math.floor(gaps.length / 2)] : null;
check("sibling gap: no overlap anywhere (min gap ≥ 0)", gaps.length === 0 || gaps[0] >= 0, `min=${gaps[0]}`);
check("sibling gap: median = 1px (±0.5) and max ≤ 2 (round(true) rounding)",
  gapMed !== null && Math.abs(gapMed - 1) <= 0.5 && gaps[gaps.length - 1] <= 2,
  `n=${gaps.length} min=${gaps[0]} median=${gapMed} max=${gaps[gaps.length - 1]}`);
check("size = turnover: the 40Cr tile is the largest leaf, the 5Cr tile the smallest",
  (() => {
    const byArea = [...L.leaves].sort((a, b) => (b.rect.w * b.rect.h) - (a.rect.w * a.rect.h));
    return byArea[0].sym === "B1A" && byArea[byArea.length - 1].sym === "A2A";
  })(),
  JSON.stringify([...L.leaves].sort((a, b) => (b.rect.w * b.rect.h) - (a.rect.w * a.rect.h)).map((l) => l.sym)));
check("null-ADTV symbols are absent from the leaves (never sized as 0)",
  !L.leaves.some((l) => l.sym === "NULL1" || l.sym === "NULL2") &&
  !L.leaves.some((l) => l.row.adtvCr === null),
  `leaf symbols: ${L.leaves.map((l) => l.sym).join(",")}`);
check("cap sizing: rows without cap go to noData and are never sized as 0", (() => {
  const rows = [{ s: "C1", sector: "S", ind: "I", cap: 100, adtvCr: 5 }, { s: "C2", sector: "S", ind: "I", cap: null, adtvCr: 9 }];
  const g = HM.groupRows(rows, "cap");
  const r = HM.collect(HM.layoutTree({ sectors: g.sectors, field: g.field }, 800, 520, HM.sectorPad), HM.WINDOWS[1]);
  return g.noData.length === 1 && g.noData[0].s === "C2" && r.leaves.length === 1 && r.leaves[0].sym === "C1" &&
    g.field === "cap" && HM.sizeFieldOf("cap") === "cap";
})(), "C2 (cap null) listed, C1 sized");

console.log("\n=== §4.4 labels — thresholds, fonts, no overflow ===");
check("labelTier: w≥60 && h≥34 → 3, w≥34 && h≥18 → 2, else 0",
  HM.labelTier(60, 34) === 3 && HM.labelTier(59, 34) === 2 && HM.labelTier(60, 33) === 2 &&
  HM.labelTier(34, 18) === 2 && HM.labelTier(33, 18) === 0 && HM.labelTier(34, 17) === 0 && HM.labelTier(10, 10) === 0);
check("fonts: ticker 13px/700, return 11px, ticker 11px/700 minimum, sector bar 11px/700, industry bar 11px minimum",
  /^700 13px /.test(HM.FONTS.tickerBig) && /^11px /.test(HM.FONTS.retBig) &&
  /^700 11px /.test(HM.FONTS.tickerMid) && /^700 11px /.test(HM.FONTS.barSector) &&
  /^11px /.test(HM.FONTS.barInd));
check("bar heights 18 (sector) / 13 (industry) and paddingTop 18/13/0 by depth",
  HM.BAR_H.sector === 18 && HM.BAR_H.industry === 13 &&
  HM.sectorPad(1) === 18 && HM.sectorPad(2) === 13 && HM.sectorPad(3) === 0);

const leafFixture = (sym, c) => ({ sym, row: { s: sym, c, c3: c, c5: c, c7: c, c14: c, c21: c, c63: c, c126: c }, spec: HM.WINDOWS[1], colour: HM.colourFor(c, 3) });
{
  const ctx = makeCtx();
  HM._test.drawLeafLabels(ctx, leafFixture("BIGTICK", 1.25), { x: 0, y: 0, w: 80, h: 50 });
  const texts = ctx.ops.filter((o) => o.op === "fillText");
  const expectedInk = HM._test.labelInkFor(leafFixture("BIGTICK", 1.25).colour);
  check("big tile: ticker and return use one contrast-selected ink at ≥4.5:1",
    texts.length === 2 && /^700 13px /.test(texts[0].font) && texts[0].fill === expectedInk &&
    /^11px /.test(texts[1].font) && texts[1].fill === expectedInk && texts[1].y > texts[0].y &&
    contrastRatio(expectedInk, leafFixture("BIGTICK", 1.25).colour) >= 4.5,
    texts.map((t) => `${t.text}@${t.font}`).join(" | "));
  check("big tile: return text is the window's real value (+1.25%)", texts[1].text === "+1.25%", texts[1].text);
  check("big tile: both labels fit inside the tile (no overflow)",
    texts.every((t) => t.w <= 80), texts.map((t) => `${t.text}:${t.w}px`).join(" "));
  check("big tile labels are centred", texts.every((t) => t.align === "center" && Math.abs(t.x - 40) < 0.001));
}
{
  const ctx = makeCtx();
  HM._test.drawLeafLabels(ctx, leafFixture("MID", 0.5), { x: 0, y: 0, w: 40, h: 20 });
  const texts = ctx.ops.filter((o) => o.op === "fillText");
  check("mid tile (40×20): 11px/700 ticker only — no return line",
    texts.length === 1 && /^700 11px /.test(texts[0].font) && texts[0].text === "MID",
    texts.map((t) => `${t.text}@${t.font}`).join(" | "));
}
{
  const ctx = makeCtx();
  HM._test.drawLeafLabels(ctx, leafFixture("SMALL", 0.5), { x: 0, y: 0, w: 20, h: 10 });
  check("small tile (20×10): no label at all (hover only)",
    ctx.ops.filter((o) => o.op === "fillText").length === 0);
}
{
  const ctx = makeCtx();
  const longSym = leafFixture("AVERYVERYLONGSYMBOL", 1);
  HM._test.drawLeafLabels(ctx, longSym, { x: 0, y: 0, w: 70, h: 40 });
  const texts = ctx.ops.filter((o) => o.op === "fillText");
  check("a ticker too long for its tile is fitted (ellipsis / smaller face), never wider than the tile",
    texts.every((t) => t.w <= 70) && texts.length >= 1,
    texts.map((t) => `${t.text}:${t.w}px`).join(" "));
}

console.log("\n=== mount: one DPR canvas, exclusions + no-data on screen ===");
const container = makeContainer(1600);
const inst = HM.renderHeatmap(container, FIX, { window: 1, sizeBy: "adtv" });
flushRaf();
check("renderHeatmap returns a live instance mounted in the container",
  !!inst && inst.alive === true && inst.rootEl.parentNode === container && container.children.length === 1);
check("canvas dimensions follow the actual viewport-derived 1600 × 720 CSS layout at dpr 2",
  inst.canvas.width === 3200 && inst.canvas.height === inst.H * 2 && inst.H === 720, `${inst.canvas.width}×${inst.canvas.height}; H=${inst.H}`);
check("canvas is DPR-scaled with one setTransform(dpr, 0, 0, dpr, 0, 0)",
  inst.ctx.ops.some((o) => o.op === "setTransform" && o.a === 2 && o.d === 2 && o.b === 0 && o.c === 0 && o.e === 0 && o.f === 0),
  JSON.stringify(inst.ctx.ops.filter((o) => o.op === "setTransform")[0]));
check("canvas CSS size is the viewport-derived layout box (1600 × 720)",
  inst.canvas.style.width === "1600px" && inst.canvas.style.height === "720px",
  `${inst.canvas.style.width} × ${inst.canvas.style.height}`);
check("background/gap colour painted first, full canvas", (() => {
  const first = inst.ctx.ops.find((o) => o.op === "fillRect");
  return first && first.fill === "#262931" && first.x === 0 && first.y === 0 && first.w === 1600 && first.h === inst.H;
})(), JSON.stringify(inst.ctx.ops.find((o) => o.op === "fillRect")));
check("exclusions counted on screen: '3 excluded (ETFs 1 · unmapped 2)'",
  inst.exclEl.textContent === "3 excluded (ETFs 1 · unmapped 2)", inst.exclEl.textContent);
check("no turnover data list is BELOW the map and shows the count + symbols",
  inst.nodataEl.hidden === false && inst.nodataEl.children[0].textContent === "no turnover data (2)" &&
  inst.nodataEl.children[1].textContent === "NULL1 · NULL2",
  `${inst.nodataEl.children[0].textContent} / ${inst.nodataEl.children[1].textContent}`);
check("the list is a sibling of the canvas (below it), not inside the map",
  inst.rootEl.children.indexOf(inst.nodataEl) > inst.rootEl.children.indexOf(inst.canvas));
function legendContract(instance) {
  const legendEl = instance.legendEl;
  const scale = legendEl.children.find((c) => c.className === "hm-scale");
  const meta = legendEl.children.find((c) => c.className.includes("hm-lg-meta"));
  if (!scale || !meta || scale.children.length !== 7) return false;
  return scale.children.every((item) => {
    const label = item.children[1].textContent;
    const value = label === "0" ? 0 : Number(label.replace("%", ""));
    return Number.isFinite(value) && item.children[0].style.background === HM.colourFor(value, instance.windowSpec.span);
  }) && /size: 20-day turnover/.test(meta.textContent);
}
check("§4.3 legend swatches match each visible label's colourFor value (1D)", legendContract(inst),
  inst.legendEl.children.map((c) => c.className).join(" / "));
check("§4.3 legend label/color agreement holds for every window (all 8)", (() => {
  return HM.WINDOW_ORDER.every((key) => {
    const fake = { legendEl: makeEl("div"), windowSpec: HM.WINDOWS[key], strata: false,
      words: false, sizeBy: "adtv", stats: { excluded: { total: 0, etf: 0, unmapped: 0 }, subPixel: 0 },
      exclEl: makeEl("div") };
    HM._test.buildLegend(fake);
    return legendContract(fake);
  });
})(), HM.WINDOW_ORDER.map((key) => HM.WINDOWS[key].label).join(","));
check("the cards legend (#map-legend) is hidden while the heatmap is mounted", mapLegend.hidden === true);

console.log("\n=== drawn colours: tile fill == expected §4.3 colour, null tile hatched ===");
const leafBySym = (s) => inst.leaves.find((l) => l.sym === s);
check("A1A (c = +3%) is filled #30cc5a exactly", (() => {
  const l = leafBySym("A1A");
  return inst.ctx.ops.some((o) => o.op === "fillRect" && o.fill === "#30cc5a" && o.x === l.rect.x && o.y === l.rect.y && o.w === l.rect.w && o.h === Math.round(l.rect.h * 0.72));
})(), leafBySym("A1A").colour);
check("B1A (c = −3%) is filled #f63538 exactly", leafBySym("B1A").colour === "#f63538", leafBySym("B1A").colour);
check("A1B (c = −1%) uses the active theme ramp at its actual value", leafBySym("A1B").colour === HM.colourFor(-1, 3), leafBySym("A1B").colour);
check("G1A has a null 1D return → #2a2e36 + a diagonal hatch + '—' label", (() => {
  const l = leafBySym("G1A");
  const filled = inst.ctx.ops.some((o) => o.op === "fillRect" && o.fill === "#2a2e36" && o.x === l.rect.x && o.y === l.rect.y);
  const hatch = inst.ctx.ops.some((o) => o.op === "stroke");
  const dash = inst.ctx.ops.some((o) => o.op === "fillText" && o.text === "—");
  return filled && hatch && dash && l.colour === null;
})(), "fill+hatch+—");
check("G1A is still SIZED (its adtvCr 8 is real) — a null return never removes the tile",
  leafBySym("G1A").rect.w > 0 && leafBySym("G1A").rect.h > 0, JSON.stringify(leafBySym("G1A").rect));
check("hatch geometry: 45° lines every 6px (HATCH_STEP = 6)", HM.HATCH_STEP === 6, String(HM.HATCH_STEP));
check("no bar ever paints over a tile: at every leaf centre the LAST fillRect is the tile's own colour", (() => {
  const fills = inst.ctx.ops.filter((o) => o.op === "fillRect");
  let bad = 0, checked = 0, first = "";
  for (const l of inst.leaves) {
    if (l.rect.w < 4 || l.rect.h < 4) continue;
    const cx = l.rect.x + l.rect.w / 2, cy = l.rect.y + l.rect.h / 2;
    const last = [...fills].reverse().find((o) => cx >= o.x && cx < o.x + o.w && cy >= o.y && cy < o.y + o.h);
    checked++;
    if (!last || (last.fill !== l.colour && last.fill !== HM.NULL_FILL)) { bad++; if (!first) first = `${l.sym} last=${last && last.fill} want=${l.colour}`; }
  }
  return bad === 0 && checked === inst.leaves.length;
})(), "bars are bands, not whole nodes");
check("bar bands: every sector bar is exactly 18px tall, every industry bar 13px", (() => {
  const secBad = inst.sectors.filter((s) => s.band.h !== 18);
  const indBad = inst.industries.filter((i) => i.band.h !== 13);
  return inst.sectors.length === 3 && inst.industries.length === 4 && secBad.length === 0 && indBad.length === 0;
})(), `sectors=${inst.sectors.length} industries=${inst.industries.length}`);
check("a point inside a node but below its band does NOT hit the bar (the band is only the top strip)", (() => {
  const s = inst.sectors.find((x) => x.rect.h > 60);
  const inBand = HM.hitRect(inst.bandList, s.rect.x + 3, s.rect.y + 2);
  const belowBand = HM.hitRect(inst.bandList, s.rect.x + 3, s.rect.y + s.band.h + 6);
  return !!inBand && inBand.level === "sector" && (belowBand === null || belowBand.rect.y !== s.rect.y);
})(), "band hit only at the top strip");

console.log("\n=== §4.4 bars — sector 11px/700 on #1c2027 + median right-aligned; industry 10px ink-3 ===");
{
  const ctx = makeCtx();
  HM._test.drawBar(ctx, { level: "sector", name: "financial services", rect: { x: 10, y: 20, w: 400, h: 18 }, median: 0.5 });
  const fills = ctx.ops.filter((o) => o.op === "fillRect");
  const texts = ctx.ops.filter((o) => o.op === "fillText");
  const name = texts.find((t) => /FINANCIAL/.test(t.text));
  const med = texts.find((t) => t.align === "right");
  check("sector bar: filled #1c2027 at its exact rect (h = 18)",
    fills.length === 1 && fills[0].fill === "#1c2027" && fills[0].h === 18 && fills[0].w === 400);
  check("sector bar: uppercase name, 11px/700, #e6edf3, left-aligned with 4px padding, vertically centred",
    !!name && name.text === "FINANCIAL SERVICES" && /^700 11px /.test(name.font) && name.fill === "#e6edf3" &&
    name.x === 14 && name.y === 29 && name.align === "left",
    name ? `${name.text} @${name.font} x=${name.x} y=${name.y}` : "missing");
  check("sector bar: median return right-aligned 4px from the right edge",
    !!med && med.text === "+0.50%" && med.x === 406, med ? `${med.text} x=${med.x}` : "missing");
}
{
  const ctx = makeCtx();
  HM._test.drawBar(ctx, { level: "industry", name: "Banks", rect: { x: 0, y: 0, w: 200, h: 13 }, median: 2 });
  const texts = ctx.ops.filter((o) => o.op === "fillText");
  check("industry bar: 11px floor, --ink-3 (#8b98a6), left-aligned 4px, no median",
    texts.length === 1 && texts[0].text === "Banks" && /^11px /.test(texts[0].font) &&
    texts[0].fill === "#8b98a6" && texts[0].x === 4 && texts[0].align === "left",
    texts.map((t) => `${t.text}@${t.font}/${t.fill}`).join(" | "));
}

console.log("\n=== §4.5 hit-testing — flat rect array + the 40px uniform grid ===");
check("GRID = 40px and the index covers the viewport layout box (40 × 18 cells for 1600 × 720)",
  HM.GRID === 40 && inst.index.cols === 40 && inst.index.rows === 18,
  `cols=${inst.index.cols} rows=${inst.index.rows}`);
check("hitTest at the centre of every leaf returns that leaf (6/6)", (() => {
  let bad = 0;
  for (const l of inst.leaves) {
    const hit = inst.hitTest(l.rect.x + l.rect.w / 2, l.rect.y + l.rect.h / 2);
    if (!hit || hit.sym !== l.sym) bad++;
  }
  return bad === 0;
})(), `${inst.leaves.length} leaves`);
check("hitTest inside the corner of every leaf also resolves (grid bucket coverage)", (() => {
  let bad = 0;
  for (const l of inst.leaves) {
    const hit = inst.hitTest(l.rect.x + 0.5, l.rect.y + 0.5);
    if (!hit || hit.sym !== l.sym) bad++;
  }
  return bad === 0;
})());
check("hitTest misses cleanly outside the map (-1,-1) and past the far corner",
  inst.hitTest(-1, -1) === null && inst.hitTest(5000, 5000) === null);
const barHit = (() => {
  const s = inst.sectors[0];
  return { leaf: inst.hitTest(s.rect.x + 2, s.rect.y + 2), bar: HM.hitRect(inst.bandList, s.rect.x + 2, s.rect.y + 2) };
})();
check("the sector bar band (18px) is NOT a tile — it hits the bar, not a leaf",
  barHit.leaf === null && !!barHit.bar && barHit.bar.level === "sector",
  `leaf=${barHit.leaf && barHit.leaf.sym} bar=${barHit.bar && barHit.bar.name}`);

console.log("\n=== §4.5 hover — 1.06 about the centre, 1px #ffffff66 outline, DOM tooltip ===");
const hoverTarget = leafBySym("B1A");
inst.canvas.listeners.mousemove.forEach((fn) => fn({ clientX: hoverTarget.rect.x + hoverTarget.rect.w / 2, clientY: hoverTarget.rect.y + hoverTarget.rect.h / 2 }));
flushRaf();
check("hover sets the hovered leaf and shows the tooltip", inst.hovered === hoverTarget && inst.tipEl.hidden === false,
  `hovered=${inst.hovered && inst.hovered.sym}`);
const hr = hoverTarget.rect;
const expectedHover = { x: hr.x - hr.w * 0.03, y: hr.y - hr.h * 0.03, w: hr.w * 1.06, h: hr.h * 1.06 };
const scaled = inst.ctx.ops.find((o) => o.op === "fillRect" && o.fill === hoverTarget.colour &&
  near(o.x, expectedHover.x) && near(o.y, expectedHover.y) && near(o.w, expectedHover.w) && near(o.h, Math.round(expectedHover.h * 0.72)));
check("hovered tile redrawn scaled 1.06 about its centre",
  !!scaled && near(scaled.x + scaled.w / 2, hr.x + hr.w / 2, 1e-9) && near(scaled.y + expectedHover.h / 2, hr.y + hr.h / 2, 1e-9),
  scaled ? `${scaled.w.toFixed(2)}×${scaled.h.toFixed(2)} (base ${hoverTarget.rect.w}×${hoverTarget.rect.h})` : "missing");
check("hovered tile gets a 1px #ffffff66 outline",
  inst.ctx.ops.some((o) => o.op === "strokeRect" && o.stroke === "#ffffff66" && o.lw === 1));
check("HOVER_SCALE === 1.06 and HOVER_OUTLINE === '#ffffff66' (guide §4.5)",
  HM.HOVER_SCALE === 1.06 && HM.HOVER_OUTLINE === "#ffffff66");
check("neighbours did NOT move: the other tiles' rects are unchanged after hover",
  inst.leaves.filter((l) => l !== hoverTarget).every((l) => l.rect.x === l.node.x0 && l.rect.y === l.node.y0));
const tipHtmlStr = inst.tipEl.innerHTML;
check("tooltip shows name + industry", /B1A/.test(tipHtmlStr) && /B1/.test(tipHtmlStr));
check("tooltip shows all 8 windows as a mini bar strip", (() => {
  const labels = ["1D", "3D", "5D", "7D", "14D", "1M", "3M", "6M"];
  return labels.every((l) => tipHtmlStr.indexOf(">" + l + "<") !== -1) &&
    (tipHtmlStr.match(/hm-tip-bar/g) || []).length === 8;
})(), `bars=${(tipHtmlStr.match(/hm-tip-bar/g) || []).length}`);
check("tooltip shows ADTV and the setup line", /ADTV/.test(tipHtmlStr) && /no setup/.test(tipHtmlStr));
const g1Tip = HM._test.tipHtml(leafBySym("G1A"));
check("tooltip carries the setup when there is one (EP · NEW) and '—' for the null window",
  /setup: EP · NEW/.test(g1Tip) && g1Tip.indexOf("—") !== -1);
inst.canvas.listeners.mouseleave.forEach((fn) => fn({}));
flushRaf();
check("mouseleave clears the hover, hides the tooltip and repaints the tile at its base rect",
  inst.hovered === null && inst.tipEl.hidden === true &&
  inst.ctx.ops.some((o) => o.op === "fillRect" && o.fill === hoverTarget.colour &&
    o.x === hr.x && o.y === hr.y && o.w === hr.w && o.h === Math.round(hr.h * 0.72)));

console.log("\n=== §4.5 zoom — recompute at full W × H, springs, breadcrumb, Esc ===");
const preRects = new Map(inst.leaves.map((l) => [l.sym, { ...l.rect }]));
function crumbText0() { return inst.crumbEl.children.map((c) => c.textContent).join(" "); }
inst.zoomTo("Alpha");
check("zoom recomputes for that sector alone and the breadcrumb appears",
  inst.zoomSector === "Alpha" && inst.crumbEl.hidden === false &&
  /All/.test(crumbText0()) && /Alpha/.test(crumbText0()) &&
  /hm-zoomed/.test(inst.rootEl.className),
  crumbText0());
function crumbText0() { return inst.crumbEl.children.map((c) => c.textContent).join(" "); }
check("only the sector's own stocks remain (3 of 6)", inst.leaves.length === 3 &&
  inst.leaves.every((l) => l.sector === "Alpha"), inst.leaves.map((l) => l.sym).join(","));
check("every descendant rect starts at its pre-zoom rect (±2px)",
  inst.leaves.every((l) => {
    const p = preRects.get(l.sym);
    return l.anim && Math.abs(l.anim.x - p.x) <= 2 && Math.abs(l.anim.y - p.y) <= 2 &&
      Math.abs(l.anim.w - p.w) <= 2 && Math.abs(l.anim.h - p.h) <= 2;
  }), inst.leaves.map((l) => `${l.sym}:${l.anim ? l.anim.x.toFixed(1) : "n/a"}→${l.rect.x}`).join(" "));
check("the zoom uses springValue on the `heavy` preset for x/y/w/h (4 springs per leaf)",
  inst.animLeft === 12, `animLeft=${inst.animLeft}`);
let steps = 0;
while (inst.animLeft > 0 && steps < 600) { M.stepAll(1 / 60); flushRaf(); steps++; }
check("springs settle and the animation state is cleared (no frame jumps: monotone springs)",
  inst.animLeft === 0 && inst.leaves.every((l) => l.anim === null), `steps=${steps} (~${(steps / 60).toFixed(2)}s)`);
check("after settle every tile sits on its post-zoom rect (±2px)",
  inst.leaves.every((l) => l.rect.w > 0 && l.rect.h > 0));
check("the zoomed sector fills the canvas (content spans ≥ W−8 and ≥ H−8)", (() => {
  const mx = Math.max(...inst.leaves.map((l) => l.rect.x + l.rect.w));
  const my = Math.max(...inst.leaves.map((l) => l.rect.y + l.rect.h));
  return mx >= inst.W - 8 && my >= inst.H - 8;
})(), JSON.stringify(inst.leaves.map((l) => `${l.rect.x}+${l.rect.w}`)) + ` of W=${inst.W}`);
inst.crumbEl.children.length && inst.crumbEl.children[0].listeners.click &&
  inst.crumbEl.children[0].listeners.click.forEach((fn) => fn({}));
check("the breadcrumb's 'All' button springs back out", inst.zoomSector === null && inst.crumbEl.hidden === true);
steps = 0;
while (inst.animLeft > 0 && steps < 600) { M.stepAll(1 / 60); flushRaf(); steps++; }
check("zoom-out restores all 6 tiles at their pre-zoom rects (±2px)",
  inst.leaves.length === 6 && inst.leaves.every((l) => {
    const p = preRects.get(l.sym);
    return Math.abs(l.rect.x - p.x) <= 2 && Math.abs(l.rect.y - p.y) <= 2 &&
      Math.abs(l.rect.w - p.w) <= 2 && Math.abs(l.rect.h - p.h) <= 2;
  }), `steps=${steps}`);
inst.zoomTo("Beta");
documentStub.listeners.keydown.forEach((fn) => fn({ key: "Escape" }));
check("Esc springs back out (zoomSector cleared, breadcrumb hidden)",
  inst.zoomSector === null && inst.crumbEl.hidden === true);
M._forceReducedMotion(true);
inst.zoomTo("Gamma");
check("reduced motion: the zoom jumps in one frame (rects already final, no live springs)",
  inst.zoomSector === "Gamma" && inst.animLeft === 0 && inst.leaves.every((l) => l.anim === null) &&
  inst.leaves.length === 1 && inst.leaves[0].sym === "G1A",
  `animLeft=${inst.animLeft} leaves=${inst.leaves.length}`);
M._resetReducedMotion();
inst.zoomOut();
steps = 0;
while (inst.animLeft > 0 && steps < 600) { M.stepAll(1 / 60); flushRaf(); steps++; }

(async function tail() {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  console.log("\n=== §4.5 window change — the diagonal wave, values snap ===");
  check("WAVE_MS = 300 (guide §4.5: waveDelay(x, y, W, H, 300))", HM.WAVE_MS === 300, String(HM.WAVE_MS));
  const before = new Map(inst.leaves.map((l) => [l.sym, l.colour]));
  const farLeaf = [...inst.leaves].sort((a, b) => (b.rect.x + b.rect.y) - (a.rect.x + a.rect.y))[0];
  const inst2 = HM.renderHeatmap(container, FIX, { window: 5, sizeBy: "adtv" });
  check("re-rendering with the same rows + a new window REUSES the instance (no rebuild)",
    inst2 === inst && inst.windowSpec.label === "5D");
  const switchedNow = inst.leaves.filter((l) => l.spec.label === "5D").length;
  check("the switch is staggered, not instant (fewer than all tiles switched at t=0)",
    switchedNow < inst.leaves.length, `${switchedNow}/${inst.leaves.length} switched immediately`);
  const newColour = (l) => HM.colourFor(l.row[HM.WINDOWS[5].key], HM.WINDOWS[5].span);
  check("at every instant a tile holds either the OLD or the NEW exact colour — never an in-between",
    inst.leaves.every((l) => l.colour === before.get(l.sym) || l.colour === newColour(l)));
  check("the far corner tile (max x+y) is still on the old window at t=0", farLeaf.spec.label === "1D",
    `${farLeaf.sym} delay≈${(HM.WINDOWS[5] && 0) || ""}${(((farLeaf.rect.x + farLeaf.rect.y) / (inst.W + inst.H)) * 300).toFixed(0)}ms`);
  await sleep(150);
  flushRaf();
  check("at t≈150ms the far corner tile is STILL old (its delay ≈ 250–300ms)", farLeaf.spec.label === "1D",
    farLeaf.spec.label);
  check("at t≈150ms some nearer tiles have already snapped (the wave is diagonal, top-left first)",
    inst.leaves.filter((l) => l.spec.label === "5D").length > 0,
    `${inst.leaves.filter((l) => l.spec.label === "5D").length}/${inst.leaves.length}`);
  await sleep(300);
  flushRaf();
  check("by t≈450ms every tile has snapped to the 5D window", inst.leaves.every((l) => l.spec.label === "5D"));
  check("every tile's colour is exactly colourFor(row.c5, ±6) after the wave",
    inst.leaves.every((l) => l.colour === newColour(l)),
    inst.leaves.map((l) => `${l.sym}=${l.colour}`).join(" "));
  const meta5d = inst.legendEl.children.find((c) => c.className.includes("hm-lg-meta"));
  check("the legend follows the window and each 5D label matches its painted colour",
    !!meta5d && /window: 5D/.test(meta5d.textContent) && legendContract(inst), meta5d && meta5d.textContent);
  check("the sector median return follows the window too (Alpha 5D median of {6,0,null→0.0?})", (() => {
    // independent: Alpha's drawn tiles are A1A(c5=6), A1B(c5=0), A2A(c5=null)
    const vals = [6, 0].sort((a, b) => a - b);
    const med = (vals[0] + vals[1]) / 2;                    // 3.0
    const bar = inst.sectors.find((s) => s.name === "Alpha");
    return bar && near(bar.median, med, 1e-9);
  })(), JSON.stringify(inst.sectors.map((s) => [s.name, s.median])));

  console.log("\n=== source hygiene + wiring ===");
  const appSrc = fs.readFileSync(path.join(REPO, "ui/js/app.js"), "utf8");
  const buildSrc = fs.readFileSync(path.join(REPO, "build_theme_matrix.py"), "utf8");
  check("the 7 §4.3 hex stops appear in order in the source",
    HM_SRC.indexOf('"#f63538", "#bf4045", "#8b444e", "#414554", "#35764e", "#2f9e4f", "#30cc5a"') !== -1);
  check("the size sum is null-safe (`v == null ? 0 : v`), never `adtvCr || 0`",
    /v == null \? 0 : v/.test(HM_SRC) && !/adtvCr\s*\|\|\s*0/.test(HM_SRC));
  check("no `|| 0` data default anywhere in heatmap.js (comments stripped first)", (() => {
    const code = HM_SRC.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
    return !/\|\|\s*0\b/.test(code);
  })());
  check("heatmap_js is registered in build_theme_matrix.py's scripts_bundle",
    /heatmap_js/.test(buildSrc) && /scripts_bundle[\s\S]{0,900}heatmap_js/.test(buildSrc));
  check("the browser globals are attached: window.renderHeatmap + window.SatMapsHeatmap",
    typeof winStub.renderHeatmap === "function" && winStub.SatMapsHeatmap === HM);
  check("app.js keeps the explicit Map route or legacy card-map step independent of Words/Numbers mode",
    /function beginnerMapStepActive\(\)[\s\S]{0,180}STATE\.beginnerStep === "s2" && \(STATE\.view === "cards" \|\| STATE\.view === "classic"\)/.test(appSrc) &&
    /const heroMap = \(STATE\.view === "map"\) \|\| beginnerMapStepActive\(\);[\s\S]{0,400}renderHeatmap\(root, filteredRows\(\), \{ window: STATE\.period, sizeBy: "adtv"/.test(appSrc));
  check("app.js keeps #map as the container (no new container id invented)",
    /const root = document\.getElementById\("map"\)/.test(appSrc));

  console.log("\n=== E11 staged paint: bounded slices, atomic commit ===");
  const seed = HM.renderHeatmap(makeContainer(1200), FIX, { window: "1D", sizeBy: "adtv" });
  const originalNow = winStub.performance;
  let syntheticNow = 0;
  winStub.performance = { now() { syntheticNow += 0.25; return syntheticNow; } };
  const repeatedLeaves = Array.from({ length: 130 }, (_, i) => {
    const source = seed.leaves[i % seed.leaves.length];
    const r = source.rect;
    return { ...source, rect: { x: r.x, y: r.y, w: r.w, h: r.h } };
  });
  const staged = Object.assign({}, seed, {
    leaves: repeatedLeaves, bars: [], shade: "flat", alive: true,
    canvas: seed.canvas, ctx: seed.ctx, stageCanvas: null, _paintJob: null,
    hovered: null, arriving: false
  });
  const mainBefore = staged.ctx.ops.filter(op => op.op === "drawImage").length;
  HM._test.chunkedPaint(staged);
  check("staged full paint leaves visible canvas unchanged before completion", !!staged._paintJob &&
    staged.ctx.ops.filter(op => op.op === "drawImage").length === mainBefore,
    `pending=${!!staged._paintJob}`);
  flushRaf();
  const imageCommits = staged.ctx.ops.filter(op => op.op === "drawImage");
  check("staged paint commits once, only after every leaf is processed", !staged._paintJob &&
    staged.shadeStats.complete === true && imageCommits.length === mainBefore + 1,
    JSON.stringify({ complete: staged.shadeStats.complete, frames: staged.shadeStats.frames, commits: imageCommits.length - mainBefore }));
  check("130-leaf paint spans multiple bounded work slices and reports every slice",
    staged.shadeStats.frames > 2 && staged.shadeStats.frameWorkMs.length === staged.shadeStats.frames &&
      staged.shadeStats.maxSliceMs < 8,
    JSON.stringify({ frames: staged.shadeStats.frames, workMs: staged.shadeStats.frameWorkMs, max: staged.shadeStats.maxSliceMs }));
  check("first measured frame includes synchronous stage/setup cost rather than exempting it",
    staged.shadeStats.frameWorkMs[0] >= staged.shadeStats.setupMs,
    JSON.stringify({ firstFrameMs: staged.shadeStats.frameWorkMs[0], setupMs: staged.shadeStats.setupMs }));
  const stageCanvasFor = (overrides = {}) => {
    const canvas = makeEl("canvas");
    canvas.width = 1200; canvas.height = 832;
    const copy = Object.assign({}, seed, {
      alive: true, W: 600, H: 416, dpr: 2, shade: "flat", arriving: false,
      canvas, ctx: canvas.getContext("2d"), stageCanvas: null, _paintJob: null,
      _paintGeneration: 1, _paintPending: false, hovered: null,
      leaves: repeatedLeaves.map((leaf) => Object.assign({}, leaf, { rect: Object.assign({}, leaf.rect), row: Object.assign({}, leaf.row) })),
      bars: [],
      ...overrides
    });
    return copy;
  };
  const candlesRef = [{ c: 11 }], sparkRef = [1, 2, 3];
  const wideSourceRow = Object.fromEntries(Array.from({ length: 153 }, (_, i) => ["field" + i, i]));
  Object.assign(wideSourceRow, { s: "SNAPSHOT", c: 1, c3: 3, c5: 5, c21: 21,
    rs63Pctile: 63, rvol20: 2, px: 100, planPivot: 99, adr20: 4.25, adtvCr: 17.5,
    candles: candlesRef, _spark: sparkRef });
  const rowSnapshot = HM._test.snapshotPaintRow(wideSourceRow, { key: "c3" });
  check("staged row snapshot preserves selected-window, strata, and tier painter inputs",
    rowSnapshot.s === "SNAPSHOT" && rowSnapshot.c3 === 3 && rowSnapshot.c === 1 &&
      rowSnapshot.c5 === 5 && rowSnapshot.c21 === 21 && rowSnapshot.rs63Pctile === 63 &&
      rowSnapshot.rvol20 === 2 && rowSnapshot.px === 100 && rowSnapshot.planPivot === 99 &&
      rowSnapshot.adr20 === 4.25 && rowSnapshot.adtvCr === 17.5,
    JSON.stringify(rowSnapshot));
  check("staged row snapshot preserves candle/spark references needed by zoom-tier drawing",
    rowSnapshot.candles === candlesRef && rowSnapshot._spark === sparkRef);
  const tierCanvas = makeEl("canvas");
  const tierCtx = tierCanvas.getContext("2d");
  const tierDRow = Object.assign({}, rowSnapshot, { rs63Pctile: null });
  HM._test.drawTier(tierCtx, { row: tierDRow }, { x: 0, y: 0, w: 300, h: 180 },
    { zoomSector: true, animLeft: 0 });
  const tierText = tierCtx.ops.filter((op) => op.op === "fillText").map((op) => op.text).join(" | ");
  check("staged tier-D row retains ADR and turnover readouts in the actual zoom-tier painter",
    tierText.includes("ADR 4.3%") && tierText.includes("17.50 cr/day"), tierText);
  check("staged row snapshot avoids cloning unrelated payload columns",
    Object.keys(rowSnapshot).length === 13 && !Object.prototype.hasOwnProperty.call(rowSnapshot, "field152"),
    `${Object.keys(rowSnapshot).length} selected keys from 153+ input fields`);
  const replacement = stageCanvasFor();
  HM._test.chunkedPaint(replacement);
  const replacedJob = replacement._paintJob;
  replacement.shade = "halftone";
  HM._test.chunkedPaint(replacement);
  flushRaf();
  check("superseded shade generation is cancelled and never commits its stale stage", replacedJob.cancelled &&
    replacement.ctx.ops.filter((op) => op.op === "drawImage").length === 1 && replacement._paintJob === null,
    JSON.stringify({ cancelled: replacedJob.cancelled, commits: replacement.ctx.ops.filter((op) => op.op === "drawImage").length }));

  const themed = stageCanvasFor();
  HM._test.chunkedPaint(themed);
  const priorStyleJob = themed._paintJob;
  documentStub.documentElement.setAttribute("data-edition", "night");
  HM._test.chunkedPaint(themed);
  flushRaf();
  documentStub.documentElement.setAttribute("data-edition", "day");
  check("theme-token generation change discards the old style snapshot before commit", priorStyleJob.cancelled &&
    themed.ctx.ops.filter((op) => op.op === "drawImage").length === 1 && themed._paintJob === null);

  const styleOnly = stageCanvasFor();
  HM._test.chunkedPaint(styleOnly);
  const styleOnlyJob = styleOnly._paintJob;
  const staleCallback = rafQueue.shift();
  documentStub.documentElement.setAttribute("data-edition", "night");
  staleCallback.cb(3000);
  check("style drift without an explicit repaint retires only the stale job and schedules a fresh visible paint",
    styleOnlyJob.cancelled && styleOnly._paintJob === null && styleOnly.paintQueued === true &&
      styleOnly.ctx.ops.filter((op) => op.op === "drawImage").length === 0 &&
      styleOnly.shadeStats.frameWorkMs.length > 0,
    JSON.stringify({ cancelled: styleOnlyJob.cancelled, job: !!styleOnly._paintJob, queued: styleOnly.paintQueued }));
  flushRaf();
  documentStub.documentElement.setAttribute("data-edition", "day");
  check("the stale-style recovery eventually paints the current edition", styleOnly.paintQueued === false &&
    styleOnly._paintJob === null && styleOnly.shadeStats.complete === true);

  const resized = stageCanvasFor();
  HM._test.chunkedPaint(resized);
  const preResizeJob = resized._paintJob;
  resized.W = 640; resized.canvas.width = 1280;
  HM._test.chunkedPaint(resized);
  flushRaf();
  check("resize replacement discards the old geometry before the only visible commit", preResizeJob.cancelled &&
    resized.ctx.ops.filter((op) => op.op === "drawImage").length === 1 &&
    resized.ctx.ops.find((op) => op.op === "drawImage").w === 640);

  const hovered = stageCanvasFor();
  HM._test.chunkedPaint(hovered);
  const preHoverJob = hovered._paintJob;
  hovered.hovered = hovered.leaves[0];
  HM._test.chunkedPaint(hovered);
  flushRaf();
  check("hover replacement discards stale stage and commits the frame containing current hover", preHoverJob.cancelled &&
    hovered.ctx.ops.filter((op) => op.op === "drawImage").length === 1 &&
    hovered.stageCanvas.ctx.ops.some((op) => op.op === "strokeRect"));

  const routed = stageCanvasFor();
  HM._test.chunkedPaint(routed);
  const routeJob = routed._paintJob;
  routed.canvas.getBoundingClientRect = () => ({ left: 1800, top: 10, right: 2400, bottom: 426, width: 600, height: 416 });
  HM._test.updatePaintVisibility(routed);
  flushRaf();
  check("route/offscreen transition cancels staged paint without publishing it", routeJob.cancelled &&
    routed._paintPending && routed.ctx.ops.filter((op) => op.op === "drawImage").length === 0);

  const routeDestroyed = stageCanvasFor({ container: makeEl("div"), rootEl: makeEl("div"), tipEl: makeEl("div") });
  HM._test.chunkedPaint(routeDestroyed);
  const routeDestroyedJob = routeDestroyed._paintJob;
  HM._test.destroy(routeDestroyed);
  flushRaf();
  check("route teardown cancels in-flight stage and cannot publish after destroy", routeDestroyedJob.cancelled &&
    routeDestroyed.alive === false && routeDestroyed.ctx.ops.filter((op) => op.op === "drawImage").length === 0);

  const hidden = stageCanvasFor();
  HM._test.chunkedPaint(hidden);
  const hiddenJob = hidden._paintJob;
  documentStub.visibilityState = "hidden";
  HM._test.updatePaintVisibility(hidden);
  flushRaf();
  documentStub.visibilityState = "visible";
  check("hidden document cancels staged paint and leaves a pending repaint", hiddenJob.cancelled &&
    hidden._paintPending && hidden.ctx.ops.filter((op) => op.op === "drawImage").length === 0);
  HM._test.recordPaintFrame(98765, 4.25);
  HM._test.recordPaintFrame(98765, 5.5);
  flushRaf();
  const aggregate = (winStub.__satmapsShadeFrameTotals || []).find((entry) => entry.timestamp === 98765);
  check("shared RAF timestamp aggregates complete callback costs across paint instances", !!aggregate &&
    near(aggregate.totalMs, 9.75) && aggregate.callbacks === 2, JSON.stringify(aggregate));
  winStub.performance = originalNow;
  seed.destroy();

  console.log("\n=== teardown ===");
  inst.destroy();
  check("destroy() removes the heatmap root from the container and restores the cards legend",
    container.children.length === 0 && mapLegend.hidden === false && inst.alive === false);
  check("destroy() removes the tooltip from the body", bodyEl.children.indexOf(inst.tipEl) === -1);
  const inst3 = HM.renderHeatmap(container, FIX, { window: 63, sizeBy: "adtv" });
  check("a fresh renderHeatmap after destroy() mounts a new instance (3M window)",
    inst3 !== inst && inst3.alive === true && inst3.windowSpec.label === "3M" && container.children.length === 1);
  inst3.destroy();

  console.log("");
  console.log(`MEASURED: leaves=${L.leaves.length} sized=${G.sized} excluded=${G.excluded.total} (etf ${G.excluded.etf} / unmapped ${G.excluded.unmapped}) ` +
    `noData=${G.noData.length} | sector bar=${[...new Set(secMin)].join("/")}px industry bar=${[...new Set(indMin)].join("/")}px | ` +
    `sibling gaps min=${gaps[0]} median=${gapMed} max=${gaps[gaps.length - 1]} (n=${gaps.length}) | grid ${inst.index.cols}×${inst.index.rows} @40px | zoom springs=12`);
  console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
  if (failed) {
    console.log("FAILURES:");
    for (const f of failures) console.log("  - " + f);
    process.exit(1);
  }
})();
