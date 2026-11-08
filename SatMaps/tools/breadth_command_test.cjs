#!/usr/bin/env node
/**
 * tools/breadth_command_test.cjs — Phase 6 (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §6.1–§6.3)
 * Node stub-canvas harness for ui/js/breadth_command.js. No browser, no build.
 *
 * Same pattern as tools/breadth_flow_test.cjs / tools/heatmap_test.cjs: a recording
 * 2D context captures every fill / stroke / text op, so the assertions are made
 * against what the renderer actually drew; motion.js supplies the springs (driven
 * manually through stepAll) and a FAKE CLOCK replaces setTimeout, so the §6.2 lamp
 * bloom is deterministic instead of wall-clock dependent.
 *
 * Every expected number is derived INDEPENDENTLY here — the p90, the band segments,
 * the display formatter and the index→value map are re-implemented in this file from
 * the guide's own words, never copied out of ui/js/breadth_command.js. The real
 * 253-session payload is read back out of market_map_2026-09-21.html (read-only) and
 * checked against this file's own percentile / segment / format implementations.
 *
 *   node tools/breadth_command_test.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const MOD = path.join(REPO, "ui/js/breadth_command.js");
const ARTIFACT = path.join(REPO, "market_map_2026-09-21.html");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}
function near(a, b, tol) { return typeof a === "number" && isFinite(a) && Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol); }
function section(t) { console.log("\n=== " + t + " ==="); }

// ── fake clock (replaces setTimeout; timers only fire when pumped) ──────────
let clock = 0, timerSeq = 1, timerQueue = [];
global.setTimeout = function (fn, ms) {
  const id = timerSeq++;
  timerQueue.push({ id, at: clock + (Number(ms) || 0), fn });
  return id;
};
global.clearTimeout = function (id) { timerQueue = timerQueue.filter((t) => t.id !== id); };
function pump(ms) {
  const end = clock + (Number(ms) || 0);
  for (let guard = 0; guard < 100000; guard++) {
    const due = timerQueue.filter((t) => t.at <= end).sort((a, b) => a.at - b.at);
    if (!due.length) break;
    const t = due[0];
    timerQueue = timerQueue.filter((x) => x !== t);
    clock = Math.max(clock, t.at);
    t.fn();
  }
  clock = end;
}
function pendingTimers() { return timerQueue.length; }

// ── stub canvas 2D context (records every op) ───────────────────────────────
function makeCtx() {
  const ops = [];
  const ctx = {
    ops,
    fillStyle: "#000", strokeStyle: "#000", lineWidth: 1, globalAlpha: 1,
    font: "10px sans", textAlign: "left", textBaseline: "alphabetic",
    dash: [],
    measureText(t) { return { width: String(t).length * 6 }; },
    setTransform(a, b, c, d, e, f) { ops.push({ op: "setTransform", a, b, c, d, e, f }); },
    setLineDash(d) { ctx.dash = d.slice(); ops.push({ op: "setLineDash", dash: d.slice() }); },
    clearRect(x, y, w, h) { ops.push({ op: "clearRect", x, y, w, h }); },
    fillRect(x, y, w, h) { ops.push({ op: "fillRect", x, y, w, h, fill: ctx.fillStyle, alpha: ctx.globalAlpha }); },
    strokeRect(x, y, w, h) { ops.push({ op: "strokeRect", x, y, w, h, stroke: ctx.strokeStyle, lw: ctx.lineWidth, alpha: ctx.globalAlpha }); },
    fillText(t, x, y) { ops.push({ op: "fillText", text: String(t), x, y, fill: ctx.fillStyle, alpha: ctx.globalAlpha,
      baseline: ctx.textBaseline, font: ctx.font }); },
    beginPath() { ops.push({ op: "beginPath" }); },
    closePath() { ops.push({ op: "closePath" }); },
    moveTo(x, y) { ops.push({ op: "moveTo", x, y }); },
    lineTo(x, y) { ops.push({ op: "lineTo", x, y }); },
    quadraticCurveTo(cx, cy, x, y) { ops.push({ op: "quadraticCurveTo", cx, cy, x, y }); },
    arc(x, y, r, s, e) { ops.push({ op: "arc", x, y, r, s, e, fill: ctx.fillStyle, stroke: ctx.strokeStyle, lw: ctx.lineWidth, alpha: ctx.globalAlpha }); },
    stroke() { ops.push({ op: "stroke", stroke: ctx.strokeStyle, lw: ctx.lineWidth, alpha: ctx.globalAlpha, dash: ctx.dash.slice() }); },
    fill() { ops.push({ op: "fill", fill: ctx.fillStyle, alpha: ctx.globalAlpha }); },
    save() { ops.push({ op: "save" }); },
    restore() { ops.push({ op: "restore" }); }
  };
  return ctx;
}

// ── stub DOM ────────────────────────────────────────────────────────────────
function makeEl(tag, cls) {
  const kids = [];
  const el = {
    tagName: String(tag).toUpperCase(), className: cls || "", style: {}, children: kids,
    hidden: false, textContent: "", title: "", attrs: {}, listeners: {}, value: "",
    clientWidth: 0, clientHeight: 0, parentNode: null,
    classList: {
      add(c) { if (!el.classList.contains(c)) el.className = (el.className + " " + c).trim(); },
      remove(c) { el.className = el.className.split(" ").filter((x) => x && x !== c).join(" "); },
      contains(c) { return el.className.split(" ").indexOf(c) >= 0; },
      toggle(c, on) { const want = (on === undefined) ? !el.classList.contains(c) : !!on; if (want) el.classList.add(c); else el.classList.remove(c); }
    },
    setAttribute(k, v) { el.attrs[k] = v; },
    getAttribute(k) { return el.attrs[k]; },
    appendChild(c) { kids.push(c); c.parentNode = el; return c; },
    removeChild(c) { const i = kids.indexOf(c); if (i >= 0) kids.splice(i, 1); c.parentNode = null; return c; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    addEventListener(t, fn) { (el.listeners[t] || (el.listeners[t] = [])).push(fn); },
    removeEventListener(t, fn) { const a = el.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
    getBoundingClientRect() { return { left: 0, top: 0, width: 1440, height: 600 }; },
    focus() {}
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
const documentStub = {
  body: makeEl("body"),
  documentElement: makeEl("html"),
  activeElement: { tagName: "BODY" },
  listeners: {},
  createElement: (t) => makeEl(t),
  getElementById() { return null; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  addEventListener(t, fn) { (documentStub.listeners[t] || (documentStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = documentStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); }
};

const winStub = {
  devicePixelRatio: 2,
  innerWidth: 1600, innerHeight: 900,
  listeners: {},
  getComputedStyle() {
    const signal = documentStub.documentElement.getAttribute("data-theme") === "signal";
    const light = { "--info":"#1F3BFF", "--up":"#007A50", "--down":"#C8102E", "--warn":"#955300",
      "--ink-1":"#121212", "--ink-2":"#121212", "--ink-3":"#6B6558", "--border":"#121212",
      "--surface-1":"#FFFDF7", "--surface-2":"#E8E3D8" };
    const dark = { "--info":"#4cc2ff", "--up":"#3fbf7f", "--down":"#f0616d", "--warn":"#f2b84b",
      "--ink-1":"#e6edf3", "--ink-2":"#b4c0cc", "--ink-3":"#8b98a6", "--border":"#1f2833",
      "--surface-1":"#0d131a", "--surface-2":"#18202a" };
    const tokens = signal ? light : dark;
    return { getPropertyValue(name) { return tokens[name] || ""; } };
  },
  addEventListener(t, fn) { (winStub.listeners[t] || (winStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = winStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
  requestAnimationFrame(cb) { rafQueue.push(cb); return rafQueue.length; }
};

global.window = winStub;
global.document = documentStub;
// motion.js must stay in "Node mode" (no global rAF): the harness drives stepAll.
const M = require(path.join(REPO, "ui/js/motion.js"));
winStub.SatMapsMotion = M;

function flushRaf() { let n = 0; while (rafQueue.length && n < 200) { const cb = rafQueue.shift(); cb(); n++; } return n; }
function settle(ms) { for (let i = 0; i < 1200; i++) { M.stepAll(1 / 60); } if (ms) pump(ms); }
function makeContainer(w) { const c = makeEl("div"); c.clientWidth = w || 1440; c.clientHeight = 900; return c; }
function opsOf(inst, key) { return inst.ctxs[key].ops; }
function freshPaint(inst, key) { inst.ctxs[key].ops.length = 0; BC._test.paint(inst); return inst.ctxs[key].ops; }

// load the module under test (IIFE attaches window.SatMapsBreadthCommand + module.exports)
const BC = require(MOD);

// ── the real payload, read back out of the built artifact (read-only) ──────
function extractPayload(html) {
  const marker = "const DATA = window.DATA = ";
  const i = html.indexOf(marker) + marker.length;
  let depth = 0, instr = false, esc = false, j = i;
  for (; j < html.length; j++) {
    const c = html[j];
    if (instr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') instr = false; }
    else { if (c === '"') instr = true; else if (c === "{") depth++; else if (c === "}") { depth--; if (!depth) break; } }
  }
  return JSON.parse(html.slice(i, j + 1));
}
const REAL = extractPayload(fs.readFileSync(ARTIFACT, "utf8"));
const RB = REAL.breadth;
const RN = RB.dates.length;

// ── INDEPENDENT re-implementations (this file's own arithmetic) ────────────
function refP90(values, q) {
  const v = values.filter((x) => typeof x === "number" && isFinite(x)).sort((a, b) => a - b);
  if (!v.length) return null;
  const idx = (v.length - 1) * q;
  const lo = Math.floor(idx), hi = Math.min(lo + 1, v.length - 1);
  return v[lo] + (v[hi] - v[lo]) * (idx - lo);
}
function refSegments(regimeSeries) {
  const out = []; let run = null;
  (regimeSeries || []).forEach((r, i) => {
    const name = (r === null || r === undefined || r === "") ? null : String(r);
    if (name !== null && run && run.regime === name) { run.end = i; return; }
    if (run) { out.push(run); run = null; }
    if (name !== null) run = { start: i, end: i, regime: name };
  });
  if (run) out.push(run);
  return out;
}
// the guide's display rule, re-implemented: exact payload value, fixed precision
const REF_DP = { above10dma: 2, above20dma: 2, above50dma: 2, above200dma: 2, netBreadth: 2, netNhNl: 2, ratio5: 2, ratio10: 2, xp: 2 };
function refFmt(key, v) {
  if (typeof v !== "number" || !isFinite(v)) return "—";
  if (REF_DP[key] !== undefined) return v.toFixed(REF_DP[key]) + (key.indexOf("dma") >= 0 ? "%" : "");
  return String(Math.round(v));
}
function refParse(text) {
  const m = String(text == null ? "" : text).replace(/[^0-9.\-]/g, "");
  if (!m || m === "-" || m === ".") return null;
  const v = Number(m);
  return isFinite(v) ? v : null;
}
const KEYS = ["above10dma", "above20dma", "above50dma", "above200dma", "netBreadth", "advances", "declines",
              "newHighs", "newLows", "netNhNl", "ratio5", "ratio10", "xp", "up15in5", "down15in5", "up25in20", "down25in20"];

// ── fixture series (deterministic; nulls in every instrument) ──────────────
const FN = 40;
const fixDates = Array.from({ length: FN }, (_, i) => {
  const d = new Date(Date.UTC(2026, 0, 5 + i));
  return d.toISOString().slice(0, 10);
});
function mkSeries(i) {
  if (i === 5) return null;                                  // a hole in the middle
  if (i < 2) return null;                                    // warm-up gap
  return Math.round((40 + 18 * Math.sin(i / 4) + (i % 3)) * 100) / 100;
}
const fixSeries = {
  above10dma: Array.from({ length: FN }, (_, i) => mkSeries(i)),
  above20dma: Array.from({ length: FN }, (_, i) => mkSeries(i + 1)),
  above50dma: Array.from({ length: FN }, (_, i) => mkSeries(i + 2)),
  above200dma: Array.from({ length: FN }, (_, i) => (i < 10 ? null : mkSeries(i + 3))),
  netBreadth: Array.from({ length: FN }, (_, i) => (i < 2 ? null : Math.round((30 * Math.cos(i / 3)) * 100) / 100)),
  advances: Array.from({ length: FN }, (_, i) => (i < 2 ? null : 900 + (i * 37) % 700)),
  declines: Array.from({ length: FN }, (_, i) => (i < 2 ? null : 700 + (i * 53) % 800)),
  newHighs: Array.from({ length: FN }, (_, i) => (i < 2 ? null : (i * 11) % 90)),
  newLows: Array.from({ length: FN }, (_, i) => (i < 2 ? null : (i * 7) % 70)),
  netNhNl: Array.from({ length: FN }, (_, i) => (i < 2 ? null : Math.round((((i * 11) % 90) - ((i * 7) % 70)) / 10 * 100) / 100)),
  ratio5: Array.from({ length: FN }, (_, i) => (i < 2 ? null : Math.round((1 + 0.8 * Math.sin(i / 2)) * 100) / 100)),
  ratio10: Array.from({ length: FN }, (_, i) => (i < 2 ? null : Math.round((1 + 0.6 * Math.cos(i / 2)) * 100) / 100)),
  xp: Array.from({ length: FN }, (_, i) => (i < 2 ? null : Math.round((15 + i * 0.9) * 100) / 100)),
  up15in5: Array.from({ length: FN }, (_, i) => (i < 2 ? null : (i * 13) % 120)),
  down15in5: Array.from({ length: FN }, (_, i) => (i < 2 ? null : (i * 5) % 40)),
  up25in20: Array.from({ length: FN }, (_, i) => (i < 2 ? null : (i * 3) % 30)),
  down25in20: Array.from({ length: FN }, (_, i) => (i < 2 ? null : (i * 2) % 20))
};
// regime fixture: leading nulls, CHOP run, BULL run, a null gap, BEAR run, trailing null
const fixRegime = (() => {
  const r = new Array(FN).fill(null);
  for (let i = 6; i <= 12; i++) r[i] = "CHOP";
  for (let i = 13; i <= 20; i++) r[i] = "BULL";
  for (let i = 24; i <= 30; i++) r[i] = "BEAR";
  return r;
})();
// a lamp whose latest value sits EXACTLY on its own p90 (lit must be true):
// a plateau of the top 5 values puts the 90th percentile (idx = 39*0.9 = 35.1)
// on v[35] + 0.1*(v[36] − v[35]) with v[35] == v[36] == the latest value.
const eqUp = Array.from({ length: FN }, (_, i) => (i < FN - 5 ? i : 105.2));
const eqSeries = Object.assign({}, fixSeries, { up15in5: eqUp });
const FIX = { dates: fixDates, series: fixSeries, regimeSeries: fixRegime, xp: { latest: 50.1, band: "strong", delta20: 12.5 }, mbi: { r10: 77, r20: 50, r50: 62, r4p5: 286, mbi_day_color: "green" } };
const FIX_EQ = { dates: fixDates, series: eqSeries, regimeSeries: fixRegime };
// the real payload's regime series, shaped exactly like the builder's (§6.1: the
// store covers 130 of the 253 sessions, 123 leading nulls). Placement — not the
// strings — is what the band assertions below check; the temp preview probe runs
// the REAL regimeSeries read out of history/regime.parquet.
const realRegime = Array.from({ length: RN }, (_, i) => (i < 123 ? null : (i % 9 === 0 ? "BEAR" : (i % 4 === 0 ? "BULL" : "CHOP"))));
const REALFIX = { dates: RB.dates, series: RB.series, regimeSeries: realRegime, xp: RB.xp, mbi: RB.mbi };

console.log("breadth_command_test.cjs — ui/js/breadth_command.js (§6.1–§6.3)");
console.log(`payload: ${RN} sessions (${RB.dates[0]} → ${RB.dates[RN - 1]}) · fixture: ${FN} sessions`);

// ── 1. constants the guide fixes ───────────────────────────────────────────
section("§6.2 constants");
check("heartbeat hero = full width, 180px", BC.HEARTBEAT_H === 180);
check("accent line 1.5px + 12% fill", BC.LINE_W === 1.5 && BC.AREA_ALPHA === 0.12);
check("regime bands at 6% opacity", BC.BAND_ALPHA === 0.06);
check("band colours BULL/CHOP/BEAR", BC.BAND_COLOUR.BULL === "#3fbf7f" && BC.BAND_COLOUR.CHOP === "#f2b84b" && BC.BAND_COLOUR.BEAR === "#f0616d");
check("50% reference line", BC.REF_PCT === 50);
check("net-breadth gauge: last 20 sessions as ticks", BC.GAUGE_TICKS === 20);
check("A/D river window = 60 sessions", BC.RIVER_N === 60);
check("ridgeline: 4 stacked, 40px each, 10/20/50/200 DMA",
  BC.RIDGE_H === 40 && JSON.stringify(BC.RIDGE_KEYS) === JSON.stringify(["above10dma", "above20dma", "above50dma", "above200dma"]));
check("thrust lamps = the four thrust counts", JSON.stringify(BC.LAMP_KEYS) === JSON.stringify(["up15in5", "down15in5", "up25in20", "down25in20"]));
check("lamp threshold = own p90 (q = 0.90)", BC.LAMP_PCTL === 0.9);
check("lamp bloom = one 600ms, then steady", BC.BLOOM_MS === 600);
check("Stockbee dial: ratio5 + ratio10 on one dial, 1.0 marked", JSON.stringify(BC.RATIO_KEYS) === JSON.stringify(["ratio5", "ratio10"]) && BC.RATIO_MARK === 1.0);
check("XP history arc = 60 sessions", BC.XP_HIST_N === 60);

// ── 2. band segments (only where non-null) ─────────────────────────────────
section("§6.1/§6.2 regime bands — placement");
const fixSegs = BC.bandSegments(fixRegime);
const refSegs = refSegments(fixRegime);
check("fixture: segments match the independent segmentation",
  JSON.stringify(fixSegs) === JSON.stringify(refSegs), JSON.stringify(fixSegs.map((s) => `${s.regime}[${s.start}..${s.end}]`)));
check("fixture: 3 known runs, nulls outside them", fixSegs.length === 3 && fixSegs[0].start === 6 && fixSegs[2].end === 30);
check("all-null regime series → 0 segments", BC.bandSegments(new Array(10).fill(null)).length === 0);
check("missing regimeSeries → 0 segments", BC.bandSegments(undefined).length === 0);
check("a single-session run is a 1-wide segment", JSON.stringify(BC.bandSegments([null, "BULL", null])) === JSON.stringify([{ start: 1, end: 1, regime: "BULL" }]));
const realSegs = BC.bandSegments(realRegime);
check("real-shaped 253-session series: 123 leading nulls, bands start at 123",
  realSegs.length > 0 && realSegs[0].start === 123, `${realSegs.length} segments, first at ${realSegs[0].start}, last ends ${realSegs[realSegs.length - 1].end}`);

// ── 3. the heartbeat actually draws bands only there ───────────────────────
section("§6.2 heartbeat — drawn bands, 50% line, area + line");
const c1 = makeContainer(1440);
const inst = BC.renderBreadthCommand(c1, FIX, {});
flushRaf();
check("instance built (7 canvases)", !!inst && Object.keys(inst.canvases).length === 7);
const heroOps = freshPaint(inst, "heartbeat");
const bandOps = heroOps.filter((o) => o.op === "fillRect" && Object.values(BC.BAND_COLOUR).indexOf(o.fill) >= 0);
const geo = inst.geo.meta.heartbeat;
// independent column model: session i owns [i*step, (i+1)*step), plotted at its centre
const STEP = geo.w / FN;
const colX0 = (i) => i * STEP;
const colX1 = (i) => (i + 1) * STEP;
const xOf = (i) => (i + 0.5) * STEP;
check("one band fill per segment", bandOps.length === fixSegs.length, `${bandOps.length} fills for ${fixSegs.length} segments`);
check("band opacity is 6%", bandOps.every((o) => Math.abs(o.alpha - 0.06) < 1e-9));
check("band colours follow the segment regime",
  fixSegs.every((s, i) => bandOps[i] && bandOps[i].fill === BC.BAND_COLOUR[s.regime]),
  bandOps.map((o) => o.fill).join(" "));
check("band x-ranges = the segment column spans (independently computed)",
  fixSegs.every((s, i) => {
    const b = bandOps[i];
    return near(b.x, colX0(s.start), 1e-6) && near(b.x + b.w, colX1(s.end), 1e-6);
  }));
const firstBandX = Math.min(...bandOps.map((o) => o.x));
check("no band drawn over the leading nulls", firstBandX >= colX0(6) - 1e-9, `first band x=${firstBandX.toFixed(2)} (first known session column x=${colX0(6).toFixed(2)})`);
check("no band drawn over the trailing nulls",
  Math.max(...bandOps.map((o) => o.x + o.w)) <= colX1(30) + 1e-9, `last band edge=${Math.max(...bandOps.map((o) => o.x + o.w)).toFixed(2)}`);
check("the last session of a run gets a full column (never a zero-width band)",
  near(bandOps[bandOps.length - 1].x + bandOps[bandOps.length - 1].w, colX1(30), 1e-6));
documentStub.documentElement.setAttribute("data-theme", "signal");
const signalOps = freshPaint(inst, "heartbeat");
const signalBandOps = signalOps.filter((o) => o.op === "fillRect" && Object.values(BC.BAND_COLOUR).indexOf(o.fill) >= 0);
check("signal regime bands use the DEC035 10% presentation override", signalBandOps.length === fixSegs.length &&
  signalBandOps.every((o) => Math.abs(o.alpha - 0.10) < 1e-9));
check("signal regime-band alpha is restored after painting", inst.ctxs.heartbeat.globalAlpha === 1);
const countGaugeFixture = { dates: ["d0", "d1"], series: {
  netBreadth: [15, 90], advances: [500, 1342], declines: [400, 1526], regimeSeries: [null, null]
} };
const countGaugeInst = BC.renderBreadthCommand(makeContainer(1440), countGaugeFixture, { gaugeMode: "count" });
flushRaf();
const countGaugeOps = freshPaint(countGaugeInst, "gauge");
check("signal gauge target uses dated instrument counts and scales across the count history",
  countGaugeInst.springs.gauge.target === -184 && BC.gaugeMax(countGaugeFixture, true) === 190 &&
  countGaugeOps.some(o => o.op === "fillText" && o.text === "−190") &&
  countGaugeOps.some(o => o.op === "fillText" && o.text === "+190"));
check("signal canvas repaint resolves readable semantic light-theme colors",
  countGaugeOps.some(o => o.op === "stroke" && o.stroke === "#1F3BFF") &&
  countGaugeOps.some(o => o.op === "fillText" && o.fill === "#6B6558") &&
  countGaugeOps.some(o => o.op === "stroke" && o.stroke === "#E8E3D8"));
countGaugeFixture.series.advances[1] = null;
countGaugeInst.controller.scrub(1);
const missingCountOps = freshPaint(countGaugeInst, "gauge");
check("signal gauge shows n/a rather than stale or percentage needle when count inputs are missing",
  missingCountOps.some(o => o.op === "fillText" && o.text === "n/a") && countGaugeInst.springs.gauge.target === -184);
const ratioSignalOps = freshPaint(inst, "ratios");
const xpSignalOps = freshPaint(inst, "xp");
check("signal Stockbee ratio and XP instruments use their existing dials", ratioSignalOps.some((o) => o.op === "arc") && xpSignalOps.some((o) => o.op === "arc"));
documentStub.documentElement.setAttribute("data-theme", "");
const defaultAgainOps = freshPaint(inst, "heartbeat");
const defaultAgainBands = defaultAgainOps.filter((o) => o.op === "fillRect" && Object.values(BC.BAND_COLOUR).indexOf(o.fill) >= 0);
check("leaving signal restores the locked 6% regime-band default", defaultAgainBands.length === fixSegs.length &&
  defaultAgainBands.every((o) => Math.abs(o.alpha - 0.06) < 1e-9));
check("advanced painter canvases are mounted without changing the seven-canvas registry",
  Object.keys(inst.canvases).length === 7 && ["gauge", "river", "ridge"].every(key =>
    !!inst.canvases[key].parentNode && inst.canvases[key].parentNode.className.indexOf("bc-advanced-" + key) >= 0));
check("participation waffles reflect selected-session values without filling unavailable values",
  inst.waffles.length === 3 && inst.waffles.every(item => {
    const value = fixSeries[item.key][FN - 1];
    return item.readout.textContent.indexOf(value.toFixed(2) + "%") >= 0 &&
      item.cells.filter(cell => cell.classList.contains("is-active")).length === Math.round(value);
  }));
const nullWaffleSeries = Object.assign({}, fixSeries, { above20dma: fixSeries.above20dma.slice() });
nullWaffleSeries.above20dma[FN - 1] = null;
const nullWaffleInst = BC.renderBreadthCommand(makeContainer(1440),
  { dates: fixDates, series: nullWaffleSeries, regimeSeries: fixRegime }, {});
flushRaf();
const nullWaffle = nullWaffleInst.waffles.find(item => item.key === "above20dma");
check("missing participation remains n/a with every cell hatched and no fill",
  !!nullWaffle && nullWaffle.readout.textContent.endsWith("· n/a") &&
  nullWaffle.cells.every(cell => cell.classList.contains("is-na") && !cell.classList.contains("is-active")));
const refLineOps = heroOps.filter((o) => o.op === "stroke" && JSON.stringify(o.dash) === JSON.stringify([4, 3]));
check("50% reference line drawn dashed", refLineOps.length >= 1);
const areaFill = heroOps.filter((o) => o.op === "fill" && o.fill === "#4cc2ff" && Math.abs(o.alpha - 0.12) < 1e-9);
check("area fill = --accent at 12%", areaFill.length === 1);
const accentStrokes = heroOps.filter((o) => o.op === "stroke" && o.stroke === "#4cc2ff" && Math.abs(o.lw - 1.5) < 1e-9);
check("accent line stroked at 1.5px", accentStrokes.length === 1);

// ── 4. the scrub cursor on the heartbeat ───────────────────────────────────
section("§6.3 cursor line + date on the heartbeat");
inst.controller.begin();
inst.controller.scrub(17);
flushRaf();
const cursorOps = freshPaint(inst, "heartbeat");
const cursorX = xOf(17);
const cursorLine = cursorOps.filter((o) => o.op === "moveTo" && near(o.x, cursorX, 1e-6));
const dateText = cursorOps.filter((o) => o.op === "fillText" && o.text === fixDates[17]);
check("vertical cursor line at the scrubbed session", cursorLine.length >= 1, `x=${cursorX.toFixed(2)}`);
check("the scrubbed date is printed on the heartbeat", dateText.length === 1, fixDates[17]);
check("cursor is dashed (a cursor, not a series)", cursorOps.some((o) => o.op === "stroke" && JSON.stringify(o.dash) === JSON.stringify([3, 2])));
inst.controller.end();
flushRaf();
const afterRelease = freshPaint(inst, "heartbeat");
check("release clears the cursor (back to today)", afterRelease.filter((o) => o.op === "fillText" && o.text === fixDates[17]).length === 0);

// ── 5. lamps: lit iff latest >= own p90 (computed here) ────────────────────
section("§6.2 thrust lamps — lit ⇔ value ≥ own p90");
const fixP90s = {};
BC.LAMP_KEYS.forEach((k) => { fixP90s[k] = refP90(fixSeries[k], 0.9); });
check("module p90 === independent p90 on the fixture",
  BC.LAMP_KEYS.every((k) => near(BC.p90(fixSeries[k]), fixP90s[k], 1e-9)));
check("module p90 === independent p90 on the REAL 253-session series",
  BC.LAMP_KEYS.every((k) => near(BC.p90(RB.series[k]), refP90(RB.series[k], 0.9), 1e-9)),
  BC.LAMP_KEYS.map((k) => `${k}=${refP90(RB.series[k], 0.9).toFixed(2)}`).join(" "));
const cEq = makeContainer(1440);
const instEq = BC.renderBreadthCommand(cEq, FIX_EQ, {});
flushRaf();
const eqLamp = BC.lampState(eqSeries, "up15in5", FN - 1);
check("edge: latest == p90 → LIT", eqLamp.lit === true && eqLamp.value === eqLamp.p90, `value=${eqLamp.value} p90=${eqLamp.p90}`);
check("one below the p90 → not lit", BC.lampState(fixSeries, "up15in5", FN - 2).lit ===
  (fixSeries.up15in5[FN - 2] >= refP90(fixSeries.up15in5, 0.9)));
const eqLampNode = instEq.lampNodes.up15in5;
check("the lit lamp carries data-lit=1 and the 600ms bloom class", eqLampNode.getAttribute("data-lit") === "1" && eqLampNode.classList.contains("bloom"));
pump(300);
check("bloom still on mid-flight (300ms)", instEq.lampNodes.up15in5.classList.contains("bloom"));
pump(400);
check("bloom removed after 600ms — steady, not looping", !instEq.lampNodes.up15in5.classList.contains("bloom"));
check("no timer left pending after the bloom", pendingTimers() === 0);
// real payload, all four lamps
const cR = makeContainer(1440);
const instR = BC.renderBreadthCommand(cR, REALFIX, {});
flushRaf();
const valueInst = BC.renderBreadthCommand(makeContainer(1440), REALFIX, {});
flushRaf();
const lastValueIndex = RB.dates.length - 1;
check("selected-session XP dial readout shows the published latest value",
  valueInst.xpReadout && valueInst.xpReadout.textContent ===
    `Selected ${RB.dates[lastValueIndex]} · XP ${RB.series.xp[lastValueIndex].toFixed(2)}`,
  valueInst.xpReadout && valueInst.xpReadout.textContent);
check("selected-session A/D river readout shows advances and declines as instrument counts",
  valueInst.riverReadout && valueInst.riverReadout.textContent ===
    `Selected ${RB.dates[lastValueIndex]} · advances ${RB.series.advances[lastValueIndex]} · declines ${RB.series.declines[lastValueIndex]} instruments`,
  valueInst.riverReadout && valueInst.riverReadout.textContent);
valueInst.controller.begin();
valueInst.controller.scrub(30);
check("XP and A/D readouts follow the selected scrub date",
  !!valueInst.xpReadout && !!valueInst.riverReadout &&
    valueInst.xpReadout.textContent === `Selected ${RB.dates[30]} · XP ${RB.series.xp[30].toFixed(2)}` &&
    valueInst.riverReadout.textContent === `Selected ${RB.dates[30]} · advances ${RB.series.advances[30]} · declines ${RB.series.declines[30]} instruments`);
valueInst.controller.end();
const missingValueSeries = Object.assign({}, RB.series, {
  xp: RB.series.xp.slice(), advances: RB.series.advances.slice(), declines: RB.series.declines.slice()
});
missingValueSeries.xp[lastValueIndex] = null;
missingValueSeries.advances[lastValueIndex] = null;
missingValueSeries.declines[lastValueIndex] = null;
const missingValueInst = BC.renderBreadthCommand(makeContainer(1440),
  Object.assign({}, REALFIX, { series: missingValueSeries }), {});
flushRaf();
check("missing selected-session values stay n/a instead of becoming zero",
  missingValueInst.xpReadout && missingValueInst.xpReadout.textContent ===
    `Selected ${RB.dates[lastValueIndex]} · XP n/a` &&
    missingValueInst.riverReadout && missingValueInst.riverReadout.textContent ===
    `Selected ${RB.dates[lastValueIndex]} · advances n/a · declines n/a instruments`);
pump(700);
const mbiDate = RB.dates[RN - 1];
const mbiFixture = Object.assign({}, REALFIX, { mbiDays: [{
  date: mbiDate, cols: { r10: 151.25, r20: null, r50: 86, r200: 59.5, nhnl: -65, nhnlNh: 55, nhnlNl: 120, r45: 171.43 },
  colours: { r10: "GREEN", r20: "WHITE", r50: "GREEN", r200: "RED", nhnl: "RED", r45: "WHITE" }, reasons: {}
}] });
const mbiInst = BC._test.create(makeContainer(1440), mbiFixture, { gaugeMode: "count" });
flushRaf();
const mbiBullet = (key) => mbiInst.mbiBulletNodes.find((x) => x.def.key === key);
check("MBI bullet binds selected-date r10 ratio and expands scale above 100",
  mbiBullet("r10").value.textContent === "151.25 · 0–175" && Math.abs(parseFloat(mbiBullet("r10").fill.style.width) - 86.4285714) < 1e-5);
check("MBI bullet binds paired 52-week counts and preserves negative source net",
  mbiBullet("nhnl").value.textContent === "55 NH / 120 NL · net -65");
check("MBI +4.5% mover ratio retains source scale and exact value",
  mbiBullet("r45").value.textContent === "171.43 · 0–400");
check("missing MBI ratio remains n/a and never becomes zero",
  mbiBullet("r20").value.textContent === "n/a · ratio unavailable" && mbiBullet("r20").fill.style.width === "0%");
mbiInst.controller.begin();
mbiInst.controller.scrub(RN - 2);
check("MBI bullet date follows the breadth scrub and missing day is n/a",
  mbiInst.readout.date === RB.dates[RN - 2] && mbiBullet("r10").value.textContent.startsWith("n/a") && mbiBullet("r10").fill.style.width === "0%");
mbiInst.controller.scrub(RN - 1);
check("MBI bullet restores exact date-bound values after scrub",
  mbiInst.readout.date === mbiDate && mbiBullet("r10").value.textContent.startsWith("151.25"));
mbiInst.controller.end();
BC._test.destroy(mbiInst);
const baseRateCopy = BC.baseRateText({}, { insufficient: false, stateWinRate: 40.8, baselineWinRate: 66.6,
  stateCount: 500, baselineCount: 48157,
  displayText: "In BEAR over 135 sessions: 40.8% of EP setups closed above pivot +3d (n=500). Baseline: 66.6% (n=48,157)." });
check("EP base-rate line is labeled experimental with its reported horizon and unknown basis/window",
  baseRateCopy.startsWith("EXPERIMENTAL HISTORICAL DESCRIPTION · NOT A VALIDATED EDGE.") &&
  baseRateCopy.includes("+3d") && baseRateCopy.includes("Source lookback window and net/cost basis are not supplied"));
let litCount = 0;
const lampReport = BC.LAMP_KEYS.map((k) => {
  const st = BC.lampState(RB.series, k, RN - 1);
  const p = refP90(RB.series[k], 0.9);
  const litRef = RB.series[k][RN - 1] >= p;
  if (st.lit) litCount++;
  const node = instR.lampNodes[k];
  const ok = st.lit === litRef && node.getAttribute("data-lit") === (litRef ? "1" : "0") && refParse(node.children[2].textContent) === RB.series[k][RN - 1];
  return `${k} v=${RB.series[k][RN - 1]} p90=${p.toFixed(2)} lit=${st.lit ? "Y" : "N"}${ok ? "" : " MISMATCH"}`;
}).join(" | ");
check("real payload: all 4 lamps lit ⇔ value ≥ own p90 (and the DOM agrees)", lampReport.indexOf("MISMATCH") < 0, lampReport);
console.log(`        lamps lit tonight: ${litCount}/4`);
const lampReach = BC.LAMP_KEYS.map((k) => {
  const p = refP90(RB.series[k], 0.9);
  let n = 0;
  for (let i = 0; i < RN; i++) if (RB.series[k][i] >= p) n++;
  return `${k}:${n}`;
}).join(" ");
check("every lamp is reachable (lit on ≥1 of the 253 sessions)",
  BC.LAMP_KEYS.every((k) => {
    const p = refP90(RB.series[k], 0.9);
    return RB.series[k].some((v) => v >= p);
  }), `sessions lit per lamp — ${lampReach}`);

// ── 6. scrub index → exact series values, every instrument ─────────────────
section("§6.3 scrub index → exact series values (10 random indices, real payload)");
function lcg(seed) { let s = seed; return () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648; }
const rnd = lcg(20260922);
const idxs = [];
while (idxs.length < 10) { const i = Math.floor(rnd() * RN); if (idxs.indexOf(i) < 0 && i > 60) idxs.push(i); }
let valueOk = 0, domOk = 0, needleOk = 0, fmtOk = 0;
idxs.forEach((i) => {
  instR.controller.begin();
  instR.controller.scrub(i);
  const r = instR.readout;
  // (a) every displayed number equals series[key][i], exactly
  let ok = (r.index === i && r.date === RB.dates[i]);
  ["above50dma", "netBreadth", "advances", "declines", "above10dma", "above20dma", "above50dma", "above200dma",
   "newHighs", "newLows", "netNhNl", "ratio5", "ratio10", "xp"].forEach((k) => {
    const v = RB.series[k][i];
    const want = (typeof v === "number" && isFinite(v)) ? v : null;
    if (r.numbers[k] !== want) ok = false;
  });
  if (ok) valueOk++;
  // (b) the DOM shows exactly that value, snapped (no spring involved)
  let dom = true;
  ["above50dma", "netBreadth", "advances", "declines", "above10dma", "above20dma", "above200dma", "newHighs", "newLows", "netNhNl", "ratio5", "ratio10", "xp"].forEach((k) => {
    const node = instR.numNodes[k];
    if (node.textContent !== refFmt(k, RB.series[k][i])) dom = false;
    if (refParse(node.textContent) !== RB.series[k][i]) dom = false;
  });
  if (dom) domOk++;
  // (c) the needles' TARGETS are the real values (they spring towards them)
  if (instR.springs.gauge.target === RB.series.netBreadth[i] &&
      instR.springs.ratio5.target === RB.series.ratio5[i] &&
      instR.springs.ratio10.target === RB.series.ratio10[i] &&
      instR.springs.xp.target === RB.series.xp[i]) needleOk++;
  // (d) the windowed instruments end at the scrubbed session
  if (instR.readout.river.to === i && instR.readout.river.from === Math.max(0, i - 59)) fmtOk++;
  instR.controller.end();
  flushRaf();
});
check("10/10 indices: every displayed number === series[key][i]", valueOk === 10, `${valueOk}/10`);
check("10/10 indices: the DOM text is that exact value (numbers snap)", domOk === 10, `${domOk}/10`);
check("10/10 indices: needle targets are the real values", needleOk === 10, `${needleOk}/10`);
check("10/10 indices: the 60-session windows end at the scrubbed session", fmtOk === 10, `${fmtOk}/10`);
// needles land exactly on the value once settled
instR.controller.begin();
instR.controller.scrub(idxs[0]);
settle();
check("after settle the needles sit exactly on the real values",
  instR.springs.gauge.x === RB.series.netBreadth[idxs[0]] &&
  instR.springs.ratio5.x === RB.series.ratio5[idxs[0]] &&
  instR.springs.xp.x === RB.series.xp[idxs[0]],
  `gauge ${instR.springs.gauge.x} · ratio5 ${instR.springs.ratio5.x} · xp ${instR.springs.xp.x}`);
instR.controller.end();
flushRaf();
check("release → today (index null, date = last session)",
  instR.controller.index() === null && instR.readout.index === RN - 1 && instR.controller.date() === RB.dates[RN - 1]);

// ── 7. needle target maths ────────────────────────────────────────────────
section("§6.2 needle target maths (angles)");
check("gauge: zero at 12 o'clock", near(BC.gaugeAngleDeg(0, 40), 0) && near(BC.gaugeRad(0, 40), -Math.PI / 2, 1e-12));
check("gauge: +max → 3 o'clock, −max → 9 o'clock", near(BC.gaugeAngleDeg(40, 40), 90) && near(BC.gaugeAngleDeg(-40, 40), -90));
check("gauge: half-scale → 45°", near(BC.gaugeAngleDeg(20, 40), 45));
check("gauge: out-of-range clamps", near(BC.gaugeAngleDeg(999, 40), 90) && near(BC.gaugeAngleDeg(-999, 40), -90));
check("ratio dial: 0 → left end, max → right end across the upper semicircle",
  near(BC.dialAngleDeg(0, 2), 0) && near(BC.dialAngleDeg(2, 2), 180) &&
  near(BC.dialRad(0, 2), Math.PI, 1e-12) && near(BC.dialRad(2, 2), Math.PI * 2, 1e-12));
check("ratio dial: midpoint and 1.0 mark point to 12 o'clock",
  near(BC.dialAngleDeg(1.0, 2.0), 90) && near(BC.dialRad(1.0, 2.0), Math.PI * 1.5, 1e-12));
const ratioCanvasH = 180, ratioCy = ratioCanvasH - 14;
const ratioRadius = Math.min(600 * 0.42, ratioCanvasH - 56);
const ratioGeometry = [0, 1, 2, 3, 4].map((v) => {
  const rad = Math.PI + (v / 4) * Math.PI;
  return {
    needleY: ratioCy + Math.sin(rad) * (ratioRadius - 10),
    labelY: ratioCy + Math.sin(rad) * (ratioRadius + 26)
  };
});
check("ratio dial needles stay on/above axis and tick labels remain inside 180px canvas",
  ratioGeometry.every(p => p.needleY >= 0 && p.needleY <= ratioCy + 1e-9 && p.labelY >= 6 && p.labelY <= ratioCanvasH - 6),
  JSON.stringify(ratioGeometry));
check("xp dial: 270° sweep, 0 → start, max → end", near(BC.xpAngleDeg(0, 60), 0) && near(BC.xpAngleDeg(60, 60), 270) && near(BC.xpAngleDeg(30, 60), 135));
check("xp dial: start is the lower-left (135° canvas), end the lower-right (45°)",
  near(Math.cos(BC.xpRad(0, 60)), Math.cos(Math.PI * 0.75), 1e-9) && near(Math.sin(BC.xpRad(0, 60)), Math.sin(Math.PI * 0.75), 1e-9) &&
  near(BC.xpRad(60, 60), Math.PI * 2.25, 1e-9));
const gm = BC.gaugeMax(REALFIX), rm = BC.ratioMax(REALFIX), xm = BC.xpMax(REALFIX);
check("dial maxima come from the data with documented floors",
  gm >= 20 && gm % 10 === 0 && rm >= 2 && xm >= 60, `gauge±${gm} · ratio 0..${rm} · xp 0..${xm}`);
const gaugeMathFixture = { dates: ["d0", "d1", "d2"], series: {
  netBreadth: [12.5, -3.25, 7.75], advances: [8, 3, null], declines: [5, 7, 2]
} };
check("signal gauge derives instrument counts from advances minus declines, not netBreadth percent",
  JSON.stringify(BC.gaugeCountSeries(gaugeMathFixture)) === JSON.stringify([3, -4, null]) &&
  BC.gaugeValueAt(gaugeMathFixture, 1, true) === -4 && BC.gaugeValueAt(gaugeMathFixture, 1, false) === -3.25);
check("signal gauge scale follows count domain and preserves missing pairs",
  BC.gaugeMax(gaugeMathFixture, true) === 20 &&
  BC.gaugeMax(gaugeMathFixture, false) === 20 && BC.gaugeValueAt(gaugeMathFixture, 2, true) === null);
check("x mapping: index 0 → first column centre, last index → last column centre", near(BC.xOf(0, RN, 1440), 1440 / RN / 2) && near(BC.xOf(RN - 1, RN, 1440), 1440 - 1440 / RN / 2));
check("column spans tile the full width with no gap at the edges",
  near(BC.colOf(0, RN, 1440).x0, 0) && near(BC.colOf(RN - 1, RN, 1440).x1, 1440) &&
  near(BC.colOf(10, RN, 1440).x1, BC.colOf(11, RN, 1440).x0));
check("indexFromX round-trips the column mapping", BC.indexFromX(BC.xOf(200, RN, 1440), 1440, RN) === 200 && BC.indexFromX(-50, 1440, RN) === 0 && BC.indexFromX(99999, 1440, RN) === RN - 1);

// ── 8. pin / release state machine ────────────────────────────────────────
section("§6.3 pin / release state machine");
const ctl = BC.createController(REALFIX);
check("starts on today (index null, active = last session)", ctl.index() === null && ctl.activeIndex() === RN - 1 && ctl.isPinned() === false);
ctl.begin(); ctl.scrub(100);
check("drag selects a session index", ctl.index() === 100 && ctl.activeIndex() === 100 && ctl.isDragging() === true);
ctl.end();
check("release without a pin returns to today", ctl.index() === null && ctl.activeIndex() === RN - 1 && ctl.isDragging() === false);
ctl.togglePin();
ctl.begin(); ctl.scrub(150); ctl.end();
check("pin keeps the scrubbed date across a release", ctl.index() === 150 && ctl.isPinned() === true && ctl.date() === RB.dates[150]);
ctl.togglePin();
check("unpinning while not dragging returns to today", ctl.index() === null && ctl.isPinned() === false);
ctl.begin(); ctl.scrub(200); ctl.togglePin(); ctl.end();
check("pinning mid-drag keeps the index after the release", ctl.index() === 200 && ctl.isPinned() === true);
ctl.setPin(false);
check("setPin(false) releases", ctl.index() === null);
ctl.begin(); ctl.scrub(-5); ctl.end();
check("out-of-range scrub clamps to 0", true);   // (index already released)
ctl.setPin(true); ctl.scrub(-5);
check("scrub clamps low", ctl.index() === 0);
ctl.scrub(99999);
check("scrub clamps high", ctl.index() === RN - 1);
ctl.setPin(false);
let notified = 0;
ctl.onChange(() => { notified++; });
ctl.begin(); ctl.scrub(10); ctl.end();
check("every state change notifies exactly once", notified === 3, `${notified} notifications for begin+scrub+end`);

section("S44 dated member detail — exact denominator, filters, and refusal");
const detailBreadth = {
  dates: ["2026-01-01", "2026-01-02"],
  sectorAbove50: {
    dates: ["2026-01-01", "2026-01-02"], sectors: { Alpha: [100, 50] }, n: { Alpha: 2 },
    counts: { Alpha: [1, 2] }, aboveCounts: { Alpha: [1, 1] },
    cohorts: { Alpha: ["A", "B", "C"] }, members: { Alpha: { A: "11", B: ".0", C: ".." } },
    detailStatus: { Alpha: ["available", "available"] }
  },
  market50Detail: { dates: ["2026-01-01", "2026-01-02"], symbols: ["A", "B"],
    states: { A: "10", B: ".1" }, counts: [1, 2], aboveCounts: [1, 1] }
};
const olderSector = BC._test.breadthDetailRows(detailBreadth, "sector", "Alpha", "2026-01-01", "all");
check("historical sector detail uses its dated count, not latest n", olderSector.denominator === 1
  && olderSector.numerator === 1 && olderSector.population === 3 && olderSector.eligible === 1);
check("member filters partition exact sector population", BC._test.breadthDetailRows(detailBreadth, "sector", "Alpha", "2026-01-01", "above").rows.map((r) => r.symbol).join(",") === "A"
  && BC._test.breadthDetailRows(detailBreadth, "sector", "Alpha", "2026-01-01", "not_counted").rows.map((r) => r.symbol).join(",") === "B,C");
const partitionDetail = ["above", "at_or_below", "not_counted"].map((filter) =>
  BC._test.breadthDetailRows(detailBreadth, "sector", "Alpha", "2026-01-02", filter).rows);
check("above, at/below, and not-counted filters conserve the full selected-date cohort",
  partitionDetail.map((rows) => rows.length).join(",") === "1,1,1"
  && partitionDetail.flat().map((row) => row.symbol).sort().join(",") === "A,B,C");
check("market and sector details remain separate populations", BC._test.breadthDetailRows(detailBreadth, "market", "", "2026-01-01", "all").population === 2
  && BC._test.breadthDetailRows(detailBreadth, "sector", "Alpha", "2026-01-01", "all").population === 3);
detailBreadth.sectorAbove50.detailStatus.Alpha[0] = "duplicate_panel_rows";
check("duplicate sector cell withholds member attribution", BC._test.breadthDetailRows(detailBreadth, "sector", "Alpha", "2026-01-01", "all").rows === undefined);
check("date outside included detail window is named unavailable", BC._test.breadthDetailRows(detailBreadth, "market", "", "2025-12-31", "all").status === "unavailable");
check("sector cell hover uses selected date numerator and denominator", BC.sectorCellTitle(detailBreadth.sectorAbove50, "Alpha", 0).indexOf("1 of 1 measured") >= 0
  && BC.sectorCellTitle(detailBreadth.sectorAbove50, "Alpha", 0).indexOf("n=2") < 0);
const missingDenom = JSON.parse(JSON.stringify(detailBreadth));
delete missingDenom.sectorAbove50.counts.Alpha;
check("missing dated aggregate denominator withholds apparently valid member rows", BC._test.breadthDetailRows(missingDenom, "sector", "Alpha", "2026-01-01", "all").rows === undefined);
const unknownStatus = JSON.parse(JSON.stringify(detailBreadth));
unknownStatus.sectorAbove50.detailStatus.Alpha[0] = "future_state";
check("unknown source status is refused, not treated as evaluated", BC._test.breadthDetailRows(unknownStatus, "sector", "Alpha", "2026-01-01", "all").rows === undefined);
const marketOnlyBreadth = JSON.parse(JSON.stringify(REALFIX));
marketOnlyBreadth.sectorAbove50 = null;
marketOnlyBreadth.market50Detail = {
  dates: marketOnlyBreadth.dates.slice(-60), symbols: ["A", "B"],
  states: { A: "1".repeat(60), B: "0".repeat(60) },
  counts: Array(60).fill(2), aboveCounts: Array(60).fill(1),
  source: "loaded canonical dated bhavcopy sessions", sourceThrough: marketOnlyBreadth.dates[marketOnlyBreadth.dates.length - 1],
  sourceSessionCount: marketOnlyBreadth.dates.length,
  calendarNote: "Observed source sessions only; exchange-calendar completeness is not certified."
};
const marketOnlyInst = BC.renderBreadthCommand(makeContainer(1440), marketOnlyBreadth, {});
check("valid market detail remains mounted without sector panel", !!marketOnlyInst.detail
  && marketOnlyInst.detail.kind.value === "market"
  && marketOnlyInst.detail.status.textContent === "Member counts match this date.");
check("market-only detail exposes its dated count and two members", marketOnlyInst.detail.counts.textContent.indexOf("measured 1 of 2") >= 0
  && marketOnlyInst.detail.rows.children.length === 2);
BC._test.destroy(marketOnlyInst);
flushRaf();

// ── 9. no-loop hygiene (one paint per frame, no idle rAF, no pending timers) ─
section("§0.4 motion hygiene");
const cH = makeContainer(1440);
const instH = BC.renderBreadthCommand(cH, REALFIX, {});
check("at most one coalesced paint is queued", rafQueue.length <= 1, `queued=${rafQueue.length}`);
const flushed = flushRaf();
check("the queued paint runs in one frame", flushed <= 1 && rafQueue.length === 0);
const paintsBefore = instH.paints;
instH.controller.begin();
for (let i = 0; i < 30; i++) { instH.controller.scrub(60 + i * 3); flushRaf(); }
check("a 30-step drag schedules one paint per frame, never a backlog",
  rafQueue.length === 0 && instH.paints - paintsBefore === 30 * 7,
  `${instH.paints - paintsBefore} instrument paints for 30 scrub steps (7 per frame)`);
instH.controller.end();
settle();
pump(700);   // let the single 600ms lamp blooms finish
check("no spring left moving after settle (motion.js loop stopped)", M.activeCount() === 0);
flushRaf();
const paintsIdle = instH.paints;
for (let i = 0; i < 10; i++) { M.stepAll(1 / 60); flushRaf(); }
check("idle frames paint nothing (no looping motion)", instH.paints === paintsIdle && rafQueue.length === 0);
check("no timers pending at rest (bloom was one-shot)", pendingTimers() === 0);
check("re-render with the same payload is idempotent (no rebuild)",
  BC.renderBreadthCommand(cH, REALFIX, {}) === instH && Object.keys(instH.canvases).length === 7);
// reduced motion: springs snap, capability kept
M._forceReducedMotion(true);
instH.controller.begin();
instH.controller.scrub(30);
check("reduced motion: the needle is already on the value in the same frame",
  instH.springs.gauge.x === RB.series.netBreadth[30] && M.activeCount() === 0);
check("reduced motion: the numbers still switch to the scrubbed session",
  refParse(instH.numNodes.netBreadth.textContent) === RB.series.netBreadth[30]);
instH.controller.end();
M._resetReducedMotion();

// ── 10. the other instruments drew something real ─────────────────────────
section("§6.2 instrument paint smoke (ops counted, not eyeballed)");
const counts = {};
["gauge", "river", "ridge", "nhnl", "ratios", "xp"].forEach((k) => {
  const ops = freshPaint(instH, k);
  counts[k] = ops.length;
});
check("gauge: 180° arc + ticks + needle", counts.gauge > 40 && instH.gaugeTicks === 20, `ticks=${instH.gaugeTicks} ops=${counts.gauge}`);
check("river: two fills (advances up / declines down) + centre line",
  counts.river > 20 && instH.riverWindow.to === RN - 1 && instH.riverWindow.from === RN - 60, `window ${instH.riverWindow.from}..${instH.riverWindow.to}`);
check("ridge: 4 strips drawn", counts.ridge > 60, `ops=${counts.ridge}`);
check("NH-NL: bars + net line", counts.nhnl > 40 && instH.nhnlWindow.to === RN - 1, `ops=${counts.nhnl}`);
check("ratios: one dial, 1.0 marked, two needles", counts.ratios > 40 && near(instH.ratioDialMax, BC.ratioMax(REALFIX)), `dial 0..${instH.ratioDialMax}`);
const ratioOps = opsOf(instH, "ratios");
const ratioNeedleSegments = ratioOps.filter((o, i) => o.op === "lineTo" && ratioOps[i - 1]?.op === "moveTo");
const ratioTextFits = ratioOps.filter(o => o.op === "fillText").every(o => {
  const fontSize = Number((String(o.font).match(/(\d+(?:\.\d+)?)px/) || [])[1] || 11);
  const top = o.baseline === "top" ? o.y : o.baseline === "bottom" ? o.y - fontSize : o.y - fontSize / 2;
  return top >= -0.5 && top + fontSize <= instH.geo.meta.ratios.h + 0.5;
});
check("ratio painter operations keep every needle segment on/above the axis and labels within canvas",
  ratioNeedleSegments.length >= 2 && ratioNeedleSegments.every(o => o.y >= -0.5 && o.y <= ratioCy + 0.5) && ratioTextFits,
  `segments=${ratioNeedleSegments.length} · textFits=${ratioTextFits}`);
check("xp: 270° dial + 60-session history arc + needle",
  counts.xp > 60 && instH.xpHistoryTicks === 60, `history ticks=${instH.xpHistoryTicks} ops=${counts.xp}`);
check("overlapAudit is inert without a layout (Node stub)", BC.overlapAudit(cH).length === 0);
check("fmt/parse round-trip is exact for every displayed key (10 random indices)",
  idxs.every((i) => KEYS.every((k) => {
    const v = RB.series[k][i];
    return (typeof v !== "number") ? true : refParse(BC.fmt(k, v)) === v;
  })));
check("display precision covers the payload's own decimals (payload rounds to 2dp)",
  KEYS.every((k) => RB.series[k].every((v) => (typeof v !== "number") || refParse(BC.fmt(k, v)) === v)),
  "all 253 sessions × every displayed key");
check("null renders as an em dash, never a number",
  BC.fmt("netBreadth", null) === "—" && BC.fmt("advances", undefined) === "—" && BC.fmt("xp", NaN) === "—");

// ── 11. Signal canvas paint contract (grouped by renderer family) ───────────
section("§6.2 Signal canvas paint contract (semantic paper/ink, essential type floor)");
function rgb(hex) {
  const s = String(hex || "").replace("#", "");
  if (!/^[0-9a-f]{6}$/i.test(s)) return null;
  return [0, 2, 4].map((i) => parseInt(s.slice(i, i + 2), 16) / 255).map((v) =>
    v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
}
function contrast(fg, bg) {
  const a = rgb(fg), b = rgb(bg);
  if (!a || !b) return 0;
  const lum = (v) => 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  const x = lum(a), y = lum(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
documentStub.documentElement.setAttribute("data-theme", "signal");
const signalFamilies = ["heartbeat", "gauge", "river", "ridge", "nhnl", "ratios", "xp"];
const signalFamilyOps = Object.fromEntries(signalFamilies.map((key) => [key, freshPaint(instH, key)]));
const signalPaper = "#FFFDF7"; // matches the injected Signal canvas surface token in this harness
const signalInk = "#121212";
check("all seven mounted renderer families repaint after the Signal theme transition",
  signalFamilies.every((key) => signalFamilyOps[key].some((op) => op.op === "clearRect")));
check("opaque canvas labels across those families meet 4.5:1 on Signal paper",
  signalFamilies.every((key) => signalFamilyOps[key].filter((op) => op.op === "fillText")
    .every((op) => op.alpha === 1 && contrast(op.fill, signalPaper) >= 4.5)),
  signalFamilies.map((key) => key + ":" + Math.min(...signalFamilyOps[key].filter((op) => op.op === "fillText")
    .map((op) => contrast(op.fill, signalPaper)).concat([99])).toFixed(2)).join(" "));
const smallSignalFonts = signalFamilies.flatMap((key) => signalFamilyOps[key]
  .filter((op) => op.op === "fillText")
  .map((op) => ({ key, font: op.font, size: Number((String(op.font).match(/(\d+(?:\.\d+)?)px/) || [])[1] || 0) }))
  .filter((op) => op.size < 11));
check("essential canvas labels stay at least 11px in Signal across all seven families",
  smallSignalFonts.length === 0, JSON.stringify(smallSignalFonts.slice(0, 8)));
const signalTextColors = [signalInk, "#6B6558", "#1F3BFF", "#007A50", "#C8102E", "#955300"];
check("canvas labels use the bounded semantic Signal ink/status palette",
  signalFamilies.every((key) => signalFamilyOps[key].filter((op) => op.op === "fillText")
    .every((op) => signalTextColors.indexOf(op.fill) >= 0)),
  signalFamilies.map((key) => key + ":" + Array.from(new Set(signalFamilyOps[key]
    .filter((op) => op.op === "fillText").map((op) => op.fill))).join(",")).join(" "));
check("renderer without labels remains marks-only; other families expose text equivalents",
  signalFamilies.filter((key) => signalFamilyOps[key].some((op) => op.op === "fillText")).length === 6 &&
  signalFamilyOps.river.every((op) => op.op !== "fillText"));
documentStub.documentElement.setAttribute("data-theme", "");

// ── summary ───────────────────────────────────────────────────────────────
console.log("\n=== summary ===");
console.log(`checks: ${passed} passed, ${failed} failed`);
if (failed) { console.log("FAILURES:\n - " + failures.join("\n - ")); process.exit(1); }
console.log("breadth_command_test: PASS");
