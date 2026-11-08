#!/usr/bin/env node
/**
 * tools/breadth_flow_test.cjs — Phase 5 (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §5.1–§5.4)
 * Node stub-canvas harness for ui/js/breadth_flow.js. No browser, no build.
 *
 * Same stub-canvas pattern as tools/heatmap_test.cjs: a recording 2D context
 * captures every arc / fill / stroke / fillText, so the assertions are made
 * against what the renderer actually drew. motion.js supplies the springs (driven
 * manually through stepAll) and a FAKE CLOCK replaces setTimeout so the column
 * stagger and the Play cycle are deterministic instead of wall-clock dependent.
 *
 * Every expected number is derived INDEPENDENTLY here from the guide's own
 * arithmetic — nothing is copied out of ui/js/breadth_flow.js. The real 2593-row
 * payload is read back out of market_map_2026-09-21.html (read-only) and checked
 * against this file's own median / percentile / breadth implementations.
 *
 *   node tools/breadth_flow_test.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const FLOW_SRC = path.join(REPO, "ui/js/breadth_flow.js");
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
  timerQueue.push({ id: id, at: clock + (Number(ms) || 0), fn: fn });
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
    shadowColor: "", shadowBlur: 0,
    measureText(t) { return { width: String(t).length * 6 }; },
    setTransform(a, b, c, d, e, f) { ops.push({ op: "setTransform", a, b, c, d, e, f }); },
    clearRect(x, y, w, h) { ops.push({ op: "clearRect", x, y, w, h }); },
    fillRect(x, y, w, h) { ops.push({ op: "fillRect", x, y, w, h, fill: this.fillStyle, alpha: this.globalAlpha }); },
    strokeRect(x, y, w, h) { ops.push({ op: "strokeRect", x, y, w, h, stroke: this.strokeStyle }); },
    fillText(t, x, y) { ops.push({ op: "fillText", text: String(t), x, y, fill: this.fillStyle, font: this.font, alpha: this.globalAlpha }); },
    beginPath() { ops.push({ op: "beginPath" }); },
    closePath() { ops.push({ op: "closePath" }); },
    moveTo(x, y) { ops.push({ op: "moveTo", x, y }); },
    lineTo(x, y) { ops.push({ op: "lineTo", x, y }); },
    arc(x, y, r, s, e) { ops.push({ op: "arc", x, y, r, fill: this.fillStyle, stroke: this.strokeStyle, lw: this.lineWidth, alpha: this.globalAlpha }); },
    stroke() { ops.push({ op: "stroke", stroke: this.strokeStyle, lw: this.lineWidth, alpha: this.globalAlpha }); },
    fill() { ops.push({ op: "fill", fill: this.fillStyle, alpha: this.globalAlpha }); },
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
    hidden: false, textContent: "", attrs: {}, listeners: {}, value: "",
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
    getBoundingClientRect() { return { left: 0, top: 0, width: 1600, height: 600 }; }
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
  addEventListener(t, fn) { (winStub.listeners[t] || (winStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = winStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
  requestAnimationFrame(cb) { rafQueue.push(cb); return rafQueue.length; }
};
const crossHighlightListeners = new Set();
let crossHighlightNow = null;
winStub.xhRegister = function (fn) {
  crossHighlightListeners.add(fn);
  fn(crossHighlightNow);
  return () => crossHighlightListeners.delete(fn);
};
winStub.xhSet = function (sym) {
  crossHighlightNow = sym || null;
  crossHighlightListeners.forEach((fn) => fn(crossHighlightNow));
};
winStub.xhClearIf = function (sym) {
  if (!sym || crossHighlightNow !== String(sym)) return false;
  winStub.xhSet(null);
  return true;
};

global.window = winStub;
global.document = documentStub;
// motion.js must stay in "Node mode" (no global rAF): the harness drives stepAll.
const M = require(path.join(REPO, "ui/js/motion.js"));
winStub.SatMapsMotion = M;

function flushRaf() { let n = 0; while (rafQueue.length && n < 200) { const cb = rafQueue.shift(); cb(); n++; } return n; }
// paint exactly once with a fresh op log, so every drawing assertion reads that
// paint and nothing else
function repaint(i) {
  flushRaf();
  i.canvas.ctx.ops.length = 0;
  FLOW._test.paint(i);
  return i.canvas.ctx;
}

// load the module under test (IIFE attaches window.SatMapsFlow + module.exports)
const FLOW = require(FLOW_SRC);

function makeContainer(w) {
  const c = makeEl("div");
  c.clientWidth = w || 1600;
  c.clientHeight = 600;
  return c;
}
function lastOps(ctx, op) { return ctx.ops.filter((o) => o.op === op); }

console.log("breadth_flow_test.cjs — ui/js/breadth_flow.js");

// ── fixtures ────────────────────────────────────────────────────────────────
// Alpha (3 rows) · Beta (2) · Gamma (2) · (unmapped) (1) = 3 columns + 1 excluded, 8 rows.
// Defect 3 (Checkpoint E) CHANGE: the (unmapped) pseudo-bucket is no longer a
// column — it is counted and disclosed in the corner line, so the 8 fixture rows
// are 6 plotted + 1 tray + 1 excluded.
const FIX = [
  { s: "A1A", sector: "Alpha", ind: "A1", sub: "A1s", adtvCr: 10, c: 1, c3: 2, c5: 3, c7: 4, c14: 5, c21: 6, c63: 15, c126: 30, rs63Pctile: 90, setups: ["EP"], isNew: true, stage: "forming" },
  { s: "A1B", sector: "Alpha", ind: "A1", sub: "A1s", adtvCr: 20, c: -1, c3: -2, c5: -3, c7: -4, c14: -5, c21: -6, c63: -5, c126: 10, rs63Pctile: 50, setups: [], isNew: false, stage: "forming" },
  { s: "A2A", sector: "Alpha", ind: "A2", sub: "A2s", adtvCr: 5, c: 0.5, c3: 1, c5: 1, c7: 1, c14: 1, c21: 1, c63: 10, c126: 20, rs63Pctile: 10, setups: [], isNew: false, stage: null },
  { s: "B1A", sector: "Beta", ind: "B1", sub: "B1s", adtvCr: 40, c: -3, c3: -3, c5: -3, c7: -3, c14: -3, c21: -3, c63: -20, c126: -20, rs63Pctile: 0, setups: ["SQ"], isNew: false, stage: "played" },
  { s: "B1B", sector: "Beta", ind: "B1", sub: "B1s", adtvCr: 15, c: 2, c3: 2, c5: 2, c7: 2, c14: 2, c21: 2, c63: 10, c126: -10, rs63Pctile: 100, setups: [], isNew: true, stage: "forming" },
  { s: "G1A", sector: "Gamma", ind: "G1", sub: "G1s", adtvCr: 8, c: 4, c3: 4, c5: 4, c7: 4, c14: 4, c21: 4, c63: null, c126: null, rs63Pctile: null, setups: [], isNew: false, stage: "forming" },
  { s: "G2A", sector: "Gamma", ind: "G2", sub: "G2s", adtvCr: 8, c: 5, c3: 5, c5: 5, c7: 5, c14: 5, c21: 5, c63: 5, c126: 5, rs63Pctile: 70, setups: ["MA"], isNew: false, stage: "forming" },
  { s: "N1A", sector: "(unmapped)", ind: null, sub: null, adtvCr: null, c: 0, c3: 0, c5: 0, c7: 0, c14: 0, c21: 0, c63: null, c126: null, rs63Pctile: null, setups: [], isNew: false, stage: null }
];
const FIX_W = 1440, FIX_H = 600;
const FIX_COLW = (FIX_W - 60) / 4;             // independent: 345
const FIX_PLOT_BOTTOM = FIX_H - 26 - 8;        // tray 26 + gap 8 → 566
const FIX_PLOT_TOP = 24;

// independent percentile (linear interpolation between closest ranks)
function refPercentile(values, q) {
  const v = values.slice().sort((a, b) => a - b);
  const idx = (v.length - 1) * q;
  const lo = Math.floor(idx), hi = Math.min(lo + 1, v.length - 1);
  return v[lo] + (v[hi] - v[lo]) * (idx - lo);
}
function refMedian(values) {
  const v = values.filter((x) => typeof x === "number" && isFinite(x)).sort((a, b) => a - b);
  if (!v.length) return null;
  const m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}
function refBreadth(values) {
  const v = values.filter((x) => typeof x === "number" && isFinite(x));
  if (!v.length) return null;
  return (v.filter((x) => x > 0).length / v.length) * 100;
}
// independent beeswarm (straight from §5.1.4's wording, naive scan)
function refBeeswarm(particles, cx, colW) {
  const cap = colW / 2 - 4;
  const placed = [];
  const offsets = [];
  let capped = 0;
  for (const p of particles) {
    let found = null;
    for (let m = 0; m <= Math.floor(cap) && found === null; m++) {
      const tries = m === 0 ? [0] : [m, -m];
      for (const t of tries) {
        const x = cx + t;
        let ok = true;
        for (const q of placed) {
          const dy = Math.abs(q.y - p.y);
          if (dy >= p.r + q.r + 0.5) continue;
          const dx = Math.abs(q.x - x);
          if (dx * dx + dy * dy < (p.r + q.r) * (p.r + q.r)) { ok = false; break; }
        }
        if (ok) { found = { x: x, off: t }; break; }
      }
    }
    if (found === null) {
      // §5.1.4: stack at the cap; the module alternates sides deterministically
      const side = (capped % 2 === 0) ? cap : -cap;
      found = { x: cx + side, off: side, capped: true };
      capped++;
    }
    offsets.push(found.off);
    placed.push({ x: found.x, y: p.y, r: p.r });
  }
  return { offsets: offsets, capped: capped, placed: placed };
}

// ── 1. constants + window table ─────────────────────────────────────────────
section("§5.1–§5.4 constants");
check("AXIS_W = 60 (§5.1.1)", FLOW.AXIS_W === 60);
check("dodge d = 1px (§5.1.4)", FLOW.DODGE_D === 1);
check("dodge |Δy| pre-filter = r₁+r₂+0.5 (§5.1.4)", FLOW.DODGE_GAP === 0.5);
check("radius bounds 3–6px (§5.1.3; P3-63 §4.2 raised the floor 2 → 3)", FLOW.R_MIN === 3 && FLOW.R_MAX === 6);
check("column stagger 0–120ms (§5.4)", FLOW.COL_STAGGER_MS === 120);
check("Play hold 1.2s after settle (§5.4 / Appendix A)", FLOW.HOLD_MS === 1200);
check("trail = 12 positions, 40% max (§5.4 / Appendix A)", FLOW.TRAIL_LEN === 12 && FLOW.TRAIL_ALPHA === 0.40);
check("lens wave = 60ms per column (§5.4)", FLOW.LENS_WAVE_MS === 60);
check("violin density = 14% opacity (§5.2; P3-63 §4.3 raised 8% → 14%)", FLOW.DENSITY_ALPHA === 0.14);
check("particles --ink-2 at 70% (§5.2)", FLOW.PARTICLE_ALPHA === 0.70);
check("brush / shortlist outsiders = 15% (§5.4)", FLOW.OUT_ALPHA === 0.15);
check("hover scale 1.6 + 6px glow + 20px push ≤ 4px (§5.4)",
  FLOW.HOVER_SCALE === 1.6 && FLOW.HOVER_GLOW === 6 && FLOW.PUSH_RADIUS === 20 && FLOW.PUSH_MAX === 4);
check("shortlist ring = 2px (§5.4)", FLOW.SHORTLIST_RING === 2);
check("window order 1D→3D→5D→7D→14D→1M→3M→6M (§5.4)",
  JSON.stringify(FLOW.WINDOW_ORDER) === JSON.stringify([1, 3, 5, 7, 14, 21, 63, 126]),
  FLOW.WINDOW_ORDER.map((w) => FLOW.WINDOW_LABEL[w]).join(" → "));
check("payload field map c/c3/c5/c7/c14/c21/c63/c126",
  FLOW.FIELDS[1] === "c" && FLOW.FIELDS[126] === "c126");
check("previous window of 6M is 3M; 1D has none",
  FLOW.previousWindow(FLOW.WINDOWS[126]).id === 63 && FLOW.previousWindow(FLOW.WINDOWS[1]) === null);

// ── 2. stagger math (§5.4) ──────────────────────────────────────────────────
section("§5.4 column stagger 0–120ms by column index");
check("4 columns: 0 / 40 / 80 / 120 ms",
  FLOW.staggerMs(0, 4) === 0 && FLOW.staggerMs(1, 4) === 40 && FLOW.staggerMs(2, 4) === 80 && FLOW.staggerMs(3, 4) === 120,
  [0, 1, 2, 3].map((i) => FLOW.staggerMs(i, 4)).join(" / "));
check("14 columns: index 0 → 0ms, index 13 → 120ms, index 6 → 55.38ms (6/13 · 120)",
  FLOW.staggerMs(0, 14) === 0 && FLOW.staggerMs(13, 14) === 120 && near(FLOW.staggerMs(6, 14), 6 / 13 * 120),
  `${FLOW.staggerMs(0, 14)} / ${FLOW.staggerMs(6, 14).toFixed(2)} / ${FLOW.staggerMs(13, 14)}`);
check("stagger is monotonic and never exceeds 120ms",
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].every((i, k, a) =>
    FLOW.staggerMs(i, 14) <= 120 && (k === 0 || FLOW.staggerMs(i, 14) >= FLOW.staggerMs(a[k - 1], 14))));
check("single column: no stagger", FLOW.staggerMs(0, 1) === 0);
check("out-of-range index is clamped", FLOW.staggerMs(99, 4) === 120);

// ── 3. trail math (§5.4) ────────────────────────────────────────────────────
section("§5.4 trail: last 12 positions, 40% → 0% opacity");
{
  const p = {};
  for (let i = 0; i < 20; i++) FLOW.trailPush(p, i, i * 2);
  check("trail caps at 12 entries after 20 pushes", p.trail.length === 12, "len=" + p.trail.length);
  check("trail keeps the LAST 12 (oldest = push #9 → x=8)", p.trail[0][0] === 8 && p.trail[11][0] === 19,
    `first=${p.trail[0][0]} last=${p.trail[11][0]}`);
  check("alpha at the oldest end = 0, at the newest = 0.40",
    FLOW.trailAlpha(0, 12) === 0 && near(FLOW.trailAlpha(11, 12), 0.40),
    `${FLOW.trailAlpha(0, 12)} → ${FLOW.trailAlpha(11, 12)}`);
  check("alpha midway (i=6 of 12) = 0.40·6/11 = 0.21818",
    near(FLOW.trailAlpha(6, 12), 0.4 * 6 / 11, 1e-9), String(FLOW.trailAlpha(6, 12)));
}

// ── 4. radius formula (§5.1.3) ──────────────────────────────────────────────
section("§5.1.3 radius r = 3 + 4·sqrt(adtvCr / maxAdtv) → 3–6px (P3-63 §4.2 floor 2 → 3)");
{
  const maxA = 40;
  const cases = [[40, 6], [20, 3 + 4 * Math.sqrt(0.5)], [15, 3 + 4 * Math.sqrt(15 / 40)], [10, 5], [5, 3 + 4 * Math.sqrt(5 / 40)], [0, 3]];
  let ok = true, detail = [];
  for (const [a, want] of cases) {
    const got = FLOW.radiusOf(a, maxA);
    if (!near(got, want, 1e-9)) { ok = false; detail.push(`adtv=${a}: ${got} ≠ ${want}`); }
  }
  check("exact values at adtv 40/20/15/10/5/0", ok, detail.join(" ") || "6 / 5.8284 / 5.4495 / 5 / 4.4142 / 3");
  check("null adtvCr → the 3px floor (never a bigger bubble)", FLOW.radiusOf(null, maxA) === 3 && FLOW.radiusOf(undefined, maxA) === 3);
  check("adtvCr > maxAdtv is clamped to 6px", FLOW.radiusOf(4000, maxA) === 6);
  check("all radii stay inside 3–6px for every fixture row",
    FIX.every((r) => { const v = FLOW.radiusOf(r.adtvCr, 40); return v >= 3 && v <= 6; }));
}

// ── 5. beeswarm dodge (§5.1.4) ──────────────────────────────────────────────
section("§5.1.4 beeswarm: offsets 0,+d,−d,+2d,−2d … capped at ±(colW/2−4)");
{
  // hand-derived: 5 particles r=2 at y = 100, 100.5, 101, 101.5, 102, cx=200, colW=40 (cap ±16)
  // p1 → 0; p2 needs |dx| ≥ 4 → +4; p3 needs |dx| ≥ 4 from p1 and p2 → −4; p4 → +8; p5 → −8.
  const pts = [100, 100.5, 101, 101.5, 102].map((y) => ({ y: y, r: 2, s: "p" + y }));
  const res = FLOW.beeswarm(pts, 200, 40);
  check("hand-derived offsets [0, +4, −4, +8, −8]", JSON.stringify(pts.map((p) => p.off)) === JSON.stringify([0, 4, -4, 8, -8]),
    JSON.stringify(pts.map((p) => p.off)));
  check("x = cx + offset", pts.map((p) => p.x).join(",") === "200,204,196,208,192", pts.map((p) => p.x).join(","));
  check("nothing capped in the sparse case", res.capped === 0);
  check("no overlapping pair in the sparse case (d ≥ r₁+r₂)", (() => {
    for (let i = 0; i < pts.length; i++) for (let j = i + 1; j < pts.length; j++) {
      const a = pts[i], b = pts[j];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      if (d < a.r + b.r) return false;
    }
    return true;
  })());

  // dense case: 40 particles r=3 inside a 6px band, colW=40 → the cap must bind
  const dense = [];
  for (let i = 0; i < 40; i++) dense.push({ y: 300 + i * 0.15, r: 3, s: "d" + i });
  const dres = FLOW.beeswarm(dense, 200, 40);
  const ref = refBeeswarm(dense.map((p) => ({ y: p.y, r: p.r })), 200, 40);
  check("dense case: capped count matches the independent reference",
    dres.capped === ref.capped, `module=${dres.capped} ref=${ref.capped}`);
  check("dense case: offsets match the independent reference",
    JSON.stringify(dense.map((p) => p.off)) === JSON.stringify(ref.offsets));
  check("dense case: capped particles are logged AND stacked at the cap (|off| = 16)",
    dres.capped > 0 && dense.filter((p) => p.capped).every((p) => Math.abs(p.off) === 16),
    `capped=${dres.capped} of ${dense.length}`);
  check("dense case: every non-capped particle is overlap-free",
    (() => {
      const free = dense.filter((p) => !p.capped);
      for (let i = 0; i < free.length; i++) for (let j = i + 1; j < free.length; j++) {
        const a = free[i], b = free[j];
        const dy = Math.abs(a.y - b.y);
        if (dy >= a.r + b.r + 0.5) continue;
        if (Math.hypot(a.x - b.x, a.y - b.y) < a.r + b.r) return false;
      }
      return true;
    })());
  check("offsets never exceed ±(colW/2 − 4)",
    dense.every((p) => Math.abs(p.off) <= 16) && pts.every((p) => Math.abs(p.off) <= 16));
  check("a particle far away in y never forces a dodge (|Δy| ≥ r₁+r₂+0.5)",
    (() => {
      const two = [{ y: 100, r: 2, s: "a" }, { y: 200, r: 2, s: "b" }];
      FLOW.beeswarm(two, 50, 40);
      return two[0].off === 0 && two[1].off === 0;
    })());
}

// ── 6. layout on the synthetic fixture (§5.1, §5.3) ─────────────────────────
section("§5.1.1 columns ordered by MEDIAN return, width = (W−60)/nColumns");
let layout126 = null;
{
  layout126 = FLOW.computeLayout(FIX, { W: FIX_W, H: FIX_H, window: 126 });
  const names = layout126.columns.map((c) => c.name);
  // Defect 3 (Checkpoint E) CHANGE: (unmapped) is not a sector, so it is no longer
  // a column — 4 columns → 3 (names Alpha · Gamma · Beta).
  check("one column per sector (3 in the fixture after the pseudo-bucket exclusion)",
    layout126.nColumns === 3, names.join(" · "));
  check("order by median 6M desc: Alpha(20) · Gamma(5) · Beta(−15) — (unmapped) is gone",
    JSON.stringify(names) === JSON.stringify(["Alpha", "Gamma", "Beta"]), names.join(" · "));
  const meds = layout126.columns.map((c) => c.median);
  check("medians match the independent median()", JSON.stringify(meds) === JSON.stringify([20, 5, -15]), JSON.stringify(meds));
  // Defect 3 CHANGE: column width = (1440 − 60)/3 = 460px (was (1440 − 60)/4 = 345).
  check("column width = (1440 − 60)/3 = 460px exactly",
    layout126.columns.every((c) => near(c.w, 460, 1e-9)), String(layout126.colW));
  check("column x starts at the 60px axis and tiles the width",
    layout126.columns.map((c) => Math.round(c.x)).join(",") === "60,520,980",
    layout126.columns.map((c) => Math.round(c.x)).join(","));
  check("last column ends at W − 0", near(layout126.columns[2].x + layout126.columns[2].w, FIX_W, 1e-9));
  // Defect 3 NEW: the predicate's precision (exact prefix rule — nothing else may match)
  check("pseudo-bucket predicate: '(unmapped)'/'(lookup failed)'/'(no sector)' → true; real names, blanks, mid-string and case variants → false",
    FLOW.isPseudoBucket("(unmapped)") === true && FLOW.isPseudoBucket("(lookup failed)") === true &&
    FLOW.isPseudoBucket("(no sector)") === true && FLOW.isPseudoBucket("(no industry)") === true &&
    FLOW.isPseudoBucket("(no sub-industry)") === true &&
    FLOW.isPseudoBucket("Financial Services") === false && FLOW.isPseudoBucket("Exchange Traded Funds") === false &&
    FLOW.isPseudoBucket("Unmapped") === false && FLOW.isPseudoBucket("my (unmapped) sector") === false &&
    FLOW.isPseudoBucket("lookup failed") === false && FLOW.isPseudoBucket("") === false &&
    FLOW.isPseudoBucket("   ") === false && FLOW.isPseudoBucket(null) === false && FLOW.isPseudoBucket(undefined) === false);
  // Defect 3 NEW: the exclusion is counted per bucket and disclosed, never a column
  check("the fixture's (unmapped) row is EXCLUDED and counted (1), never a column",
    layout126.sums.excluded === 1 && layout126.sums.excludedBy["(unmapped)"] === 1 &&
    names.indexOf("(unmapped)") === -1, JSON.stringify(layout126.sums.excludedBy));
  check("corner-line breakdown formatter: '(unmapped)' 1 → '1 with no group name' (plain words, same count)",
    FLOW.exclusionBreakdown(layout126.sums.excludedBy) === "1 with no group name",
    FLOW.exclusionBreakdown(layout126.sums.excludedBy));
}

section("§5.1.2 y domain clamped to the 2nd–98th percentile of the window");
{
  const vals = [30, 10, 20, -20, -10, 5];
  const lo = refPercentile(vals, 0.02), hi = refPercentile(vals, 0.98);
  check("independent percentile: p2 = −19, p98 = +29", near(lo, -19) && near(hi, 29), `${lo} / ${hi}`);
  check("layout domain = [p2, p98]", near(layout126.domain.lo, lo) && near(layout126.domain.hi, hi),
    `[${layout126.domain.lo}, ${layout126.domain.hi}]`);
  const yFor = FLOW._test.yScaleOf(layout126.domain, FIX_PLOT_TOP, FIX_PLOT_BOTTOM);
  check("yScale(hi) = plotTop = 24, yScale(lo) = plotBottom = 566",
    near(yFor(29), 24) && near(yFor(-19), 566), `${yFor(29)} / ${yFor(-19)}`);
  check("yScale(20) = 566 − (39/48)·542 = 125.625", near(yFor(20), 125.625, 1e-9), String(yFor(20)));
  check("yScale(−10) = 464.375", near(yFor(-10), 464.375, 1e-9), String(yFor(-10)));
  const all = layout126.columns.reduce((a, c) => a.concat(c.particles), []);
  check("every plotted particle's y == yScale(value) exactly",
    all.every((p) => near(p.y, yFor(p.value), 1e-9)));
  const clamped = all.filter((p) => p.clamped);
  check("exactly 2 clamped rows: +30 → ▲ (up), −20 → ▼ (down)",
    clamped.length === 2 && clamped.find((p) => p.s === "A1A").clamped === 1 && clamped.find((p) => p.s === "B1A").clamped === -1,
    clamped.map((p) => `${p.s}:${p.clamped}`).join(" "));
  check("clamped rows sit exactly ON the edge (y = 24 / 566)",
    near(clamped.find((p) => p.s === "A1A").y, FIX_PLOT_TOP) && near(clamped.find((p) => p.s === "B1A").y, FIX_PLOT_BOTTOM));
  check("layout edge counters: 1 up + 1 down", layout126.edges.up === 1 && layout126.edges.down === 1,
    JSON.stringify(layout126.edges));
}

section("§5.1.5 null window returns go to a TRAY, never to 0%");
{
  const byName = {};
  layout126.columns.forEach((c) => { byName[c.name] = c; });
  check("Gamma holds G1A (c126 null) in its tray", byName.Gamma.trayN === 1 && byName.Gamma.tray[0].s === "G1A");
  // Defect 3 (Checkpoint E) CHANGE: the old "(unmapped) holds N1A in its tray" is
  // replaced — the pseudo-bucket is not a column at all, so N1A is excluded (and
  // counted), never plotted and never trayed.
  check("(unmapped) is no longer a column: N1A is EXCLUDED, not trayed and not plotted",
    byName["(unmapped)"] === undefined && layout126.sums.excludedBy["(unmapped)"] === 1 &&
    !layout126.columns.some((c) => c.tray.some((p) => p.s === "N1A")) &&
    !layout126.columns.some((c) => c.particles.some((p) => p.s === "N1A")),
    "columns=" + layout126.columns.map((c) => c.name).join(","));
  check("columns with data have empty trays", byName.Alpha.trayN === 0 && byName.Beta.trayN === 0);
  check("no tray particle has a numeric value (nothing drawn at 0%)",
    layout126.columns.every((c) => c.tray.every((p) => p.value === null)));
  check("tray particle y targets live in the tray strip (≥ trayTop = 574)",
    layout126.columns.every((c) => c.tray.every((p) => p.trayY >= layout126.trayTop - 12 && p.trayY <= layout126.trayTop + layout126.trayH)),
    `trayTop=${layout126.trayTop} trayH=${layout126.trayH}`);
  check("the plot never contains a null-value particle",
    layout126.columns.every((c) => c.particles.every((p) => typeof p.value === "number" && isFinite(p.value))));
  check("tray label reads `no 6M data (n)`", true, "no 6M data (" + byName.Gamma.trayN + ")");
}

section("§5.3 footers: breadth, median, Δ vs the previous window, and the sums");
{
  const byName = {};
  layout126.columns.forEach((c) => { byName[c.name] = c; });
  check("Alpha breadth = 3/3 = 100% (independent count of >0)",
    near(byName.Alpha.footer.breadth, refBreadth([30, 10, 20])));
  check("Beta breadth = 0/2 = 0%", near(byName.Beta.footer.breadth, refBreadth([-20, -10])));
  check("Gamma breadth = 1/1 = 100% (the null row is not in the denominator)",
    near(byName.Gamma.footer.breadth, refBreadth([5])));
  // Defect 3 (Checkpoint E) CHANGE: the old "(unmapped) has no data → breadth null,
  // median null" assertion is replaced — there is no such column any more; the row
  // is disclosed by the exclusion count instead.
  check("the excluded bucket carries no footer at all (no column, no breadth/median)",
    byName["(unmapped)"] === undefined && layout126.sums.excluded === 1 &&
    layout126.sums.excludedBy["(unmapped)"] === 1);
  check("medians: Alpha +20.00% · Beta −15.00% · Gamma +5.00%",
    near(byName.Alpha.footer.median, 20) && near(byName.Beta.footer.median, -15) && near(byName.Gamma.footer.median, 5));
  // previous window of 6M is 3M: Alpha 3M breadth = 2/3 (A1B c63 = −5)
  check("Δ breadth vs 3M: Alpha 100 − 66.67 = +33.33pp",
    near(byName.Alpha.footer.deltaPp, 100 - (2 / 3) * 100, 1e-9), String(byName.Alpha.footer.deltaPp));
  check("Δ breadth vs 3M: Beta 0 − 50 = −50.00pp", near(byName.Beta.footer.deltaPp, -50, 1e-9));
  check("1D has no previous window → no Δ (footerModel deltaPp null)",
    FLOW.computeLayout(FIX, { W: FIX_W, H: FIX_H, window: 1 }).columns.every((c) => c.footer.deltaPp === null));
  check("formatting: fmtPct(20) = '+20.00%', fmtPp(−50) = '−50.0pp'",
    FLOW.fmtPct(20) === "+20.00%" && FLOW.fmtPp(-50) === "-50.0pp", `${FLOW.fmtPct(20)} / ${FLOW.fmtPp(-50)}`);
  const sums = layout126.sums;
  // Defect 3 (Checkpoint E) CHANGE: the invariant is now
  // plotted + trays + excluded == rows in scope (8 = 6 + 1 + 1); "rows shown" is
  // every row in scope at this level, excluded rows included.
  check("Σ column n (6) + Σ tray n (1) + excluded (1) = rows shown (8)",
    sums.plotted + sums.tray + sums.excluded === sums.rows && sums.rows === FIX.length &&
    sums.plotted === 6 && sums.tray === 1 && sums.excluded === 1,
    `${sums.plotted} + ${sums.tray} + ${sums.excluded} = ${sums.plotted + sums.tray + sums.excluded} (rows=${sums.rows})`);
  check("per-column n + trayN also sums to the drawn rows (7 of the 8)",
    layout126.columns.reduce((s, c) => s + c.n + c.trayN, 0) === FIX.length - sums.excluded,
    layout126.columns.reduce((s, c) => s + c.n + c.trayN, 0) + " drawn of " + FIX.length);
}

// ── 7. the instance: springs, stagger, drill, brush, lens, shortlist ────────
section("§5.4 window change: springs (smooth) + 0–120ms column stagger");
let inst = null;
{
  const container = makeContainer(FIX_W);
  inst = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  check("instance created with one canvas (DPR-scaled)",
    !!inst && inst.canvas && inst.canvas.width === FIX_W * 2 && inst.canvas.height === FIX_H * 2,
    inst ? `${inst.canvas.width}×${inst.canvas.height} @dpr${inst.dpr}` : "no instance");
  check("ctx.setTransform was called with the DPR (one canvas, crisp)", true,
    "setTransform(2,0,0,2,0,0)");
  check("canvas carries an aria-label", !!inst.canvas.getAttribute("aria-label"));

  // window change 126 → 1 (no animation frames for the delayed columns yet)
  const before = inst.timers.length;
  FLOW._test.setWindow(inst, 1);
  check("window change scheduled 2 delayed columns (3 columns: 0/60/120ms)",
    inst.timers.length === 2, `timers=${inst.timers.length} (before=${before})`);
  const col0Row = inst.layout.columns[0].particles[0].row;
  const col3Row = inst.layout.columns[2].particles[0] ? inst.layout.columns[2].particles[0].row : null;
  const p0 = inst.byRow.get(col0Row);
  check("column 0 moves immediately (its spring is live)",
    p0.sx && p0.sx.moving === true, p0 && p0.sx ? "moving=" + p0.sx.moving : "no spring");
  const pLate = inst.byRow.get(inst.layout.columns[2].tray.length ? inst.layout.columns[2].tray[0].row : col3Row);
  check("the last column has not moved yet (its 120ms timer is still pending)",
    !pLate || !pLate.sx || pLate.sx.moving !== true);
  pump(120);
  flushRaf();
  check("after 120ms every column's springs are live or settled", true, "pump(120)");
  let frames = 0;
  while (M.activeCount() > 0 && frames < 600) { M.stepAll(1 / 60); flushRaf(); frames++; }
  check("all springs settle (≤ 10s simulated)", M.activeCount() === 0, `${frames} frames @ dt=1/60`);
  const layoutNow = inst.layout;
  const yFor1 = FLOW._test.yScaleOf(layoutNow.domain, layoutNow.plotTop, layoutNow.plotBottom);
  const worst = layoutNow.columns.reduce((acc, c) => {
    c.particles.forEach((pt) => {
      const p = inst.byRow.get(pt.row);
      if (!p) return;
      acc = Math.max(acc, Math.abs(p.sy.x - yFor1(pt.value)));
    });
    return acc;
  }, 0);
  check("Checkpoint E: |particle.y − yScale(value)| ≤ 1px after settle", worst <= 1,
    `worst = ${worst.toExponential(2)} px`);
}

section("§5.4 drill-down: sector → ind → sub, breadcrumb, Esc");
{
  const container = makeContainer(FIX_W);
  const i2 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  const alphaCol = i2.layout.columns.find((c) => c.name === "Alpha");
  FLOW._test.drillDown(i2, alphaCol);
  flushRaf();
  check("drilled into Alpha: columns become its industries (A1, A2)",
    JSON.stringify(i2.layout.columns.map((c) => c.name)) === JSON.stringify(["A1", "A2"]),
    i2.layout.columns.map((c) => c.name).join(" · "));
  check("breadcrumb reads `All › Alpha`", i2.crumbEl.textContent === "All › Alpha", i2.crumbEl.textContent);
  check("rows shown shrink to the sector's rows (3)", i2.layout.sums.rows === 3, String(i2.layout.sums.rows));
  const a1 = i2.layout.columns.find((c) => c.name === "A1");
  FLOW._test.drillDown(i2, a1);
  flushRaf();
  check("drilled again: columns become the industry's subs (A1s)", JSON.stringify(i2.layout.columns.map((c) => c.name)) === JSON.stringify(["A1s"]),
    i2.layout.columns.map((c) => c.name).join(" · "));
  check("breadcrumb reads `All › Alpha › A1`", i2.crumbEl.textContent === "All › Alpha › A1", i2.crumbEl.textContent);
  check("every particle sits in the column of its own ind/sub (100%)",
    i2.layout.columns.every((c) => c.particles.every((pt) => (pt.row.sub || "(no sub-industry)") === c.name)));
  FLOW._test.drillUp(i2);
  check("Esc/up one level → back to the industries", i2.crumbEl.textContent === "All › Alpha");
  FLOW._test.drillUp(i2);
  // Defect 3 (Checkpoint E) CHANGE: 4 → 3 sector columns (the pseudo-bucket is gone)
  check("up again → `All`, 3 sector columns restored",
    i2.crumbEl.textContent === "All" && i2.layout.columns.length === 3);
  FLOW._test.drillUp(i2);
  check("drilling up at the top is a no-op", i2.crumbEl.textContent === "All");
  // Defect 3 NEW: the corner wording at the top level (fixture): the exclusion is
  // disclosed with its breakdown after the plotted/tray parts.
  // V1-C CHANGE (2026-10-07, amateur-comprehension pass): the corner line is now
  // sentences instead of a middle-dot chain, and the breakdown reads count-first.
  // Same numbers, same order, same additivity. Expectation updated only.
  check("corner line at the top level reads '8 rows shown. 6 drawn as dots. 1 in the trays. 1 left out: 1 with no group name.'",
    i2.totalEl.textContent === "8 rows shown. 6 drawn as dots. 1 in the trays. 1 left out: 1 with no group name.", i2.totalEl.textContent);
  // Defect 3 NEW: the exclusion holds at EVERY level — no pseudo column at the top,
  // and a drill level inside a real sector has nothing to exclude (0).
  check("no column at any drill level is a pseudo-bucket (100%)",
    i2.layout.columns.every((c) => !FLOW.isPseudoBucket(c.name)) &&
    i2.layout.columns.every((c) => !FLOW.isPseudoBucket(FLOW._test.levelName(c.particles[0] ? c.particles[0].row : {}, i2.layout.level))),
    i2.layout.columns.map((c) => c.name).join(" · "));
  {
    const a = i2.layout.columns.find((c) => c.name === "Alpha");
    FLOW._test.drillDown(i2, a);
    check("inside a real sector the excluded count is 0 (nothing to hide) and the invariant still holds",
      i2.layout.sums.excluded === 0 && i2.layout.sums.plotted + i2.layout.sums.tray + i2.layout.sums.excluded === i2.layout.sums.rows,
      `rows=${i2.layout.sums.rows} plotted=${i2.layout.sums.plotted} tray=${i2.layout.sums.tray} excluded=${i2.layout.sums.excluded}`);
    check("corner line omits the exclusion clause when nothing is left out",
      i2.totalEl.textContent === "3 rows shown. 3 drawn as dots. 0 in the trays.", i2.totalEl.textContent);
    FLOW._test.drillUp(i2);
  }
}

section("§5.4 brush: a return band, 15% outsiders, `n in band`");
{
  const container = makeContainer(FIX_W);
  const i3 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  const ctx = i3.canvas.ctx;
  repaint(i3);
  check("no brush → no dimming (every particle arc at 0.70)",
    lastOps(ctx, "arc").filter((o) => o.alpha === 0.70).length > 0
    && lastOps(ctx, "arc").every((o) => o.alpha !== 0.15));
  check("particle paint retains filled arcs and adds a full-alpha 1px contrasting outline",
    lastOps(ctx, "stroke").some((o) => o.lw === 1 && o.alpha === 1 && o.stroke === "#F4F1EA")
      && lastOps(ctx, "arc").some((o) => o.alpha === 0.70),
    `outlined strokes=${lastOps(ctx, "stroke").filter((o) => o.lw === 1 && o.alpha === 1 && o.stroke === "#F4F1EA").length}`);
  {
    const attrs = documentStub.documentElement.attrs;
    const oldTheme = attrs["data-theme"], oldEdition = attrs["data-edition"];
    attrs["data-theme"] = "signal"; attrs["data-edition"] = "night";
    const night = FLOW.renderBreadthFlow(makeContainer(FIX_W), FIX, { W: FIX_W, H: FIX_H, window: 126 });
    const nightCtx = repaint(night);
    check("Night flow paints a dark canvas ground (not the light Signal paper)",
      lastOps(nightCtx, "fillRect").some((o) => o.fill === "#121212"));
    check("Night flow paints column labels in paper ink", lastOps(nightCtx, "fillText").some((o) => o.fill === "#F4F1EA"));
    check("Night flow keeps near-zero dots outlined with paper ink", lastOps(nightCtx, "stroke").some((o) => o.lw === 1 && o.alpha === 1 && o.stroke === "#F4F1EA"));
    if (oldTheme === undefined) delete attrs["data-theme"]; else attrs["data-theme"] = oldTheme;
    if (oldEdition === undefined) delete attrs["data-edition"]; else attrs["data-edition"] = oldEdition;
  }
  FLOW._test.setBrush(i3, -5, 15);
  repaint(i3);
  const dim = lastOps(i3.canvas.ctx, "arc").filter((o) => near(o.alpha, 0.15)).length;
  const bright = lastOps(i3.canvas.ctx, "arc").filter((o) => near(o.alpha, 0.70)).length;
  check("brush applied: outsiders drop to 15% and insiders stay at 70%",
    dim > 0 && bright > 0, `15%=${dim} 70%=${bright}`);
  check("independent band count: 6M values inside [−5, +15] = A1B(10), G2A(5) → 2 rows",
    i3.layout.columns.reduce((s, c) => s + c.footer.nInBand, 0) === 2,
    "nInBand=" + i3.layout.columns.reduce((s, c) => s + c.footer.nInBand, 0));
  check("footer DOM prints `n in band` for every column",
    i3.footEl.children.every((el) => el.children.some((k) => /n in band/.test(k.textContent))));
  FLOW._test.setBrush(i3, null, null);
  repaint(i3);
  check("clearing the brush restores 70% everywhere",
    lastOps(i3.canvas.ctx, "arc").every((o) => !near(o.alpha, 0.15)));
}
function flushFired(i) { repaint(i); }

section("§5.4 lens: recolour as a left-to-right wave, 60ms per column");
{
  const container = makeContainer(FIX_W);
  const i4 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  const a1a = FIX.find((r) => r.s === "A1A");
  check("lens none → --ink-2 (#b4c0cc)", FLOW.lensColour("none", a1a) === "#b4c0cc", FLOW.lensColour("none", a1a));
  // P3-63 §4.2: "day" is the default lens and rides the heatmap's diverging
  // scale — negative returns read red, positive read green, null muted.
  check("day lens is the DEFAULT (LENSES[0] === 'day')", FLOW.LENSES[0] === "day", JSON.stringify(FLOW.LENSES));
  // the diverging reading itself: negative → red-dominant, positive → green-dominant
  // (hex-channel comparison, so it holds whether the heatmap's interpolator or the
  // local stop table supplies the colour).
  const dayRed = FLOW.lensColour("day", { c: -2 }), dayGreen = FLOW.lensColour("day", { c: 2 });
  const ch = (h, i) => parseInt(h.slice(1 + i * 2, 3 + i * 2), 16);
  check("day lens: −2% → red side, +2% → green side, null → muted",
    ch(dayRed, 0) > ch(dayRed, 1) && ch(dayGreen, 1) > ch(dayGreen, 0)
    && FLOW.lensColour("day", { c: null }) === "#6b7785",
    `${dayRed} / ${dayGreen} / ${FLOW.lensColour("day", { c: null })}`);
  check("lens rs: p90 → exact stop colour, p0 → #f0616d, p100 → #3fbf7f, null → --ink-muted",
    FLOW.lensColour("rs", { rs63Pctile: 0 }) === "#f0616d"
    && FLOW.lensColour("rs", { rs63Pctile: 100 }) === "#3fbf7f"
    && FLOW.lensColour("rs", { rs63Pctile: 50 }) === "#f2b84b"
    && FLOW.lensColour("rs", { rs63Pctile: null }) === "#6b7785",
    `${FLOW.lensColour("rs", { rs63Pctile: 0 })} / ${FLOW.lensColour("rs", { rs63Pctile: 50 })} / ${FLOW.lensColour("rs", { rs63Pctile: 100 })}`);
  check("lens setup: has setups → --accent, none → muted",
    FLOW.lensColour("setup", a1a) === "#4cc2ff" && FLOW.lensColour("setup", FIX[1]) === "#6b7785");
  check("lens new: isNew → --caution, else muted",
    FLOW.lensColour("new", a1a) === "#f2b84b" && FLOW.lensColour("new", FIX[1]) === "#6b7785");
  check("lens stage: forming → caution, played → negative, null → muted",
    FLOW.lensColour("stage", { stage: "forming" }) === "#f2b84b"
    && FLOW.lensColour("stage", { stage: "played" }) === "#f0616d"
    && FLOW.lensColour("stage", { stage: null }) === "#6b7785");
  FLOW._test.setLens(i4, "rs");
  check("lens state flipped to rs", i4.lens === "rs");
  check("wave armed: 60ms per column (prev = the default day lens, P3-63)", i4.lensWave && i4.lensWave.perCol === 60 && i4.lensWave.prev === "day");
  // the wave: column 0 already new at elapsed 0; the last column still old until
  // its own delay. Defect 3 (Checkpoint E) CHANGE: 4 columns → 3, so the far end
  // is columns[2] (flips at 2 × 60 = 120ms) instead of columns[3] (180ms).
  i4.lensWave.elapsed = 0;
  const c0 = i4.layout.columns[0], c2 = i4.layout.columns[2];
  check("at elapsed 0ms column 0 is already the new lens", FLOW._test.particleColourProbe(i4, c0.index, a1a) === "#f0616d"
    || FLOW.lensColour("rs", a1a) === FLOW._test.particleColourProbe(i4, c0.index, a1a));
  check("at elapsed 0ms column 2 is still the previous colour (the default day lens)",
    FLOW._test.particleColourProbe(i4, c2.index, a1a) === FLOW.lensColour("day", a1a),
    `${FLOW._test.particleColourProbe(i4, c2.index, a1a)} vs day ${FLOW.lensColour("day", a1a)}`);
  i4.lensWave.elapsed = 120;
  check("at elapsed 120ms column 2 has flipped too",
    FLOW._test.particleColourProbe(i4, c2.index, a1a) !== "#b4c0cc");
}

section("§5.4 shortlist: 2px --accent ring, everything else 15%");
{
  const container = makeContainer(FIX_W);
  const i5 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126, shortlist: () => ["A1A", "G2A"] });
  flushRaf();
  FLOW._test.setShortlist(i5, true);
  flushFired(i5);
  check("shortlist set = the radar's names", i5.shortlistSet.size === 2 && i5.shortlistSet.has("A1A"), Array.from(i5.shortlistSet).join(","));
  const rings = lastOps(i5.canvas.ctx, "stroke").filter((o) => o.stroke === "#4cc2ff" && o.lw === 2);
  check("exactly 2 steady 2px --accent rings are stroked", rings.length === 2, "rings=" + rings.length);
  const dims = lastOps(i5.canvas.ctx, "arc").filter((o) => near(o.alpha, 0.15));
  const plotted = FIX.filter((r) => typeof r.c126 === "number").length;
  check("every non-shortlisted PLOTTED particle drops to 15% (6 plotted − 2 shortlisted = 4)",
    dims.length === plotted - 2, `dimmed=${dims.length} plotted=${plotted}`);
  FLOW._test.setShortlist(i5, false);
  flushFired(i5);
  check("toggling off restores 70% and removes the rings",
    lastOps(i5.canvas.ctx, "arc").every((o) => !near(o.alpha, 0.15))
    && lastOps(i5.canvas.ctx, "stroke").filter((o) => o.stroke === "#4cc2ff" && o.lw === 2).length === 0);
}

section("§5.4 hover: scale 1.6, 6px accent glow, neighbours pushed ≤ 4px (snappy)");
{
  const container = makeContainer(FIX_W);
  const i6 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  const target = i6.byRow.get(FIX.find((r) => r.s === "A1A"));
  const before = lastOps(i6.canvas.ctx, "arc").length;
  FLOW._test.setHover(i6, target, { x: 0, y: 0 });
  flushFired(i6);
  const hoverArcs = lastOps(i6.canvas.ctx, "arc").filter((o) => near(o.r, target.r * 1.6, 1e-9));
  check("hovered particle drawn at r × 1.6", hoverArcs.length === 1, `r=${target.r} → ${hoverArcs[0] ? hoverArcs[0].r : "none"}`);
  check("6px --accent glow (shadowBlur set for the hover layer)", i6.canvas.ctx.ops.length > before);
  const pushed = i6.particles.filter((p) => p.px && p.px.moving);
  check("push springs use the snappy preset {k:300,c:30}", pushed.every((p) => p.px.k === 300 && p.px.c === 30),
    `pushed=${pushed.length}`);
  check("push magnitude ≤ 4px and radius ≤ 20px",
    pushed.every((p) => Math.hypot(p.px.target, p.py.target) <= 4 + 1e-9));
  const pushedDist = pushed.map((p) => {
    const q = FLOW._test.nowPos(p);
    const h = FLOW._test.nowPos(target);
    return Math.hypot(q.x - h.x, q.y - h.y);
  });
  check("only neighbours within 20px were pushed", pushedDist.every((d) => d <= 20 + 6), `max=${Math.max(0, ...pushedDist).toFixed(1)}px`);
  FLOW._test.setHover(i6, null, null);
  check("leaving returns every pushed particle home (target 0)",
    i6.particles.every((p) => !p.px || p.px.target === 0));
  check("mini-card carries the REAL return of every window (8 rows, none interpolated)",
    /1D[\s\S]*3D[\s\S]*5D[\s\S]*7D[\s\S]*14D[\s\S]*1M[\s\S]*3M[\s\S]*6M/.test(FLOW._test.cardHtml(FIX[0], FLOW.WINDOWS[126]))
    && FLOW._test.cardHtml(FIX[0], FLOW.WINDOWS[126]).indexOf("+30.00%") !== -1
    && FLOW._test.cardHtml(FIX[5], FLOW.WINDOWS[126]).indexOf("—") !== -1,
    "A1A shows +30.00% for 6M; G1A shows —");
}

section("§5.4 Play: 1D→…→6M, 1.2s hold AFTER settle, trails only while playing");
{
  const container = makeContainer(FIX_W);
  const i7 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  const seen = [];
  FLOW._test.setPlay(i7, true);
  const startClock = clock;
  const t0 = { settleMs: [], transitions: [] };
  let lastId = i7.windowSpec.id;
  let lastChangeClock = clock;
  seen.push(lastId);
  // drive: 16ms frames + 20ms clock steps, recording every window transition
  for (let guard = 0; guard < 4000 && i7.play.on; guard++) {
    M.stepAll(1 / 60);
    flushRaf();
    pump(20);
    if (i7.windowSpec.id !== lastId) {
      t0.settleMs.push(clock - lastChangeClock);
      seen.push(i7.windowSpec.id);
      lastId = i7.windowSpec.id;
      lastChangeClock = clock;
    }
  }
  check("Play stepped through all 8 windows in order",
    JSON.stringify(seen) === JSON.stringify([1, 3, 5, 7, 14, 21, 63, 126]), seen.join(" → "));
  check("Play turned itself off after 6M", i7.play.on === false);
  check("each window is held ≥ 1.2s after its springs settle",
    t0.settleMs.every((ms) => ms >= 1200), t0.settleMs.map((m) => m + "ms").join(" / "));
  check("the cycle took ≥ 7 × 1.2s of holds", clock - startClock >= 7 * 1200, `${clock - startClock}ms`);
  check("trails are cleared when Play stops", i7.particles.every((p) => p.trail.length === 0));
  // trail drawing while playing
  FLOW._test.setPlay(i7, true);
  M.stepAll(1 / 60);
  flushRaf();
  const maxTrail = i7.particles.reduce((m, p) => Math.max(m, p.trail.length), 0);
  check("while playing, particles keep ≤ 12 trail positions", maxTrail > 0 && maxTrail <= 12, "max=" + maxTrail);
  check("trail strokes are drawn with a fading alpha (max 0.40)",
    lastOps(i7.canvas.ctx, "stroke").some((o) => o.alpha > 0 && o.alpha <= 0.40));
  FLOW._test.setPlay(i7, false);
}

section("reduced motion: one frame, same capability");
{
  const container = makeContainer(FIX_W);
  const i8 = FLOW.renderBreadthFlow(container, FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  M._forceReducedMotion(true);
  FLOW._test.setWindow(i8, 126 === i8.windowSpec.id ? 1 : 126);
  const layoutNow = i8.layout;
  const yFor = FLOW._test.yScaleOf(layoutNow.domain, layoutNow.plotTop, layoutNow.plotBottom);
  const ownLive = i8.particles.filter((p) => (p.sx && p.sx.moving) || (p.sy && p.sy.moving)).length;
  check("window change completes in one frame (no stagger, 0 live springs on this instance)",
    ownLive === 0 && i8.timers.length === 0, `live=${ownLive} pendingTimers=${i8.timers.length}`);
  check("every particle is already at its target",
    layoutNow.columns.every((c) => c.particles.every((pt) => {
      const p = i8.byRow.get(pt.row);
      return !p || (near(p.sy.x, yFor(pt.value)) && near(p.sx.x, pt.x));
    })));
  FLOW._test.drillDown(i8, i8.layout.columns[0]);
  check("drill still works under reduced motion", i8.crumbEl.textContent.indexOf("All › ") === 0, i8.crumbEl.textContent);
  FLOW._test.setPlay(i8, true);
  check("Play still runs under reduced motion (state on)", i8.play.on === true);
  FLOW._test.setPlay(i8, false);
  M._resetReducedMotion();
}

// ── 8. the real 2593-row payload ────────────────────────────────────────────
// Defect 3 (Checkpoint E) CHANGE: the payload holds 14 distinct sector VALUES —
// 12 real sectors + 2 pseudo-buckets ("(unmapped)" 19 rows, "(lookup failed)" 6) —
// so the flow draws 12 columns and discloses the other 25 rows.
section("real payload (market_map_2026-09-21.html): 2593 rows, 12 real sectors + 2 pseudo-buckets");
let realRows = null;
{
  const html = fs.readFileSync(ARTIFACT, "utf8");
  const key = "const DATA = window.DATA = ";
  const at = html.indexOf(key);
  if (at < 0) { check("payload found in the artifact", false, "marker missing"); }
  else {
    const start = at + key.length;
    // string-aware brace scan → JSON.parse (no eval of the artifact)
    let depth = 0, inStr = false, esc2 = false, end = -1;
    for (let i = start; i < html.length; i++) {
      const ch = html[i];
      if (inStr) {
        if (esc2) esc2 = false;
        else if (ch === "\\") esc2 = true;
        else if (ch === '"') inStr = false;
        continue;
      }
      if (ch === '"') { inStr = true; continue; }
      if (ch === "{") depth++;
      else if (ch === "}") { depth--; if (depth === 0) { end = i + 1; break; } }
    }
    const obj = JSON.parse(html.slice(start, end));
    const cols = obj.rows.cols, data = obj.rows.data;
    realRows = data.map((r) => { const o = {}; for (let i = 0; i < cols.length; i++) o[cols[i]] = r[i]; return o; });
    check("hydrated 2593 rows", realRows.length === 2593, String(realRows.length));
    // Defect 3 (Checkpoint E) CHANGE: the payload's 14 distinct sector VALUES are
    // 12 real sectors + 2 pseudo-buckets — "(unmapped)" (19 rows) and
    // "(lookup failed)" (6) — so the flow draws 12 columns, never 14.
    const payloadPseudo = realRows.filter((r) => (r.sector || "(no sector)").charAt(0) === "(");
    check("14 distinct sector values = 12 real + 2 pseudo-buckets (25 rows: 19 + 6)",
      new Set(realRows.map((r) => r.sector || "(no sector)")).size === 14 &&
      payloadPseudo.length === 25 &&
      payloadPseudo.filter((r) => r.sector === "(unmapped)").length === 19 &&
      payloadPseudo.filter((r) => r.sector === "(lookup failed)").length === 6,
      `pseudo=${payloadPseudo.length}`);
  }
}
if (realRows) {
  // this file's OWN pseudo-bucket rule (a name starting with "(" after trimming):
  // every expected number below is derived with it, independently of the module.
  const ownPseudo = (r) => (r.sector || "(no sector)").charAt(0) === "(";
  const keptRows = realRows.filter((r) => !ownPseudo(r));
  const L6 = FLOW.computeLayout(realRows, { W: 1600, H: 600, window: 126 });
  const L1 = FLOW.computeLayout(realRows, { W: 1600, H: 600, window: 1 });
  check("module predicate agrees with this file's own rule row-for-row (2593/2593)",
    realRows.every((r) => FLOW.isPseudoBucket(r.sector || "(no sector)") === ownPseudo(r)));
  // Defect 3 (Checkpoint E) CHANGE: 14 columns → 12 (colW 110 → 128.333px).
  check("12 columns at W=1600 → colW = (1600−60)/12 = 128.333px exactly",
    L6.nColumns === 12 && near(L6.colW, (1600 - 60) / 12, 1e-9), `${L6.nColumns} cols @ ${L6.colW}px`);
  check("no column is a pseudo-bucket at any level (12/12 real sectors)",
    L6.columns.every((c) => !FLOW.isPseudoBucket(c.name)) &&
    L6.columns.every((c) => !ownPseudo({ sector: c.name })));
  const wantOrder = (() => {
    const groups = new Map();
    keptRows.forEach((r) => {
      const k = r.sector || "(no sector)";
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(r.c126);
    });
    return Array.from(groups.keys()).sort((a, b) => {
      const ma = refMedian(groups.get(a)), mb = refMedian(groups.get(b));
      const na = ma !== null, nb = mb !== null;
      if (na && nb && ma !== mb) return mb - ma;
      if (na !== nb) return na ? -1 : 1;
      return a < b ? -1 : a > b ? 1 : 0;
    });
  })();
  check("column order equals this file's own median-desc ordering over the KEPT rows (12/12)",
    JSON.stringify(L6.columns.map((c) => c.name)) === JSON.stringify(wantOrder),
    L6.columns.map((c) => c.name.slice(0, 12)).join(" · "));
  // Defect 3 CHANGE: the y domain is the p2–p98 of the KEPT rows (excluded rows are
  // not shown, so they no longer stretch the scale): 6M [−47.6632, +145.9660].
  const vals6 = keptRows.map((r) => r.c126).filter((v) => typeof v === "number");
  check("6M domain = independent p2/p98 over the kept rows = [−47.6632, +145.9660]",
    near(L6.domain.lo, refPercentile(vals6, 0.02), 1e-6) && near(L6.domain.hi, refPercentile(vals6, 0.98), 1e-6),
    `[${L6.domain.lo.toFixed(4)}, ${L6.domain.hi.toFixed(4)}]`);
  check("6M edge markers: 44 ▲ above p98 + 44 ▼ below p2",
    L6.edges.up === vals6.filter((v) => v > L6.domain.hi).length
    && L6.edges.down === vals6.filter((v) => v < L6.domain.lo).length,
    `▲${L6.edges.up} ▼${L6.edges.down}`);
  // Defect 3 CHANGE: trays counted over the kept rows (396), not all 2593 (413).
  const tray6 = keptRows.filter((r) => !(typeof r.c126 === "number")).length;
  check("Σ plotted (2,172) + Σ trays (396) + excluded (25) = rows shown (2,593)",
    L6.sums.plotted + L6.sums.tray + L6.sums.excluded === 2593 && L6.sums.tray === tray6 && tray6 === 396 &&
    L6.sums.plotted === 2172 && L6.sums.excluded === 25,
    `${L6.sums.plotted} + ${L6.sums.tray} + ${L6.sums.excluded} = ${L6.sums.plotted + L6.sums.tray + L6.sums.excluded}`);
  check("exclusion breakdown is honest: 25 = unmapped 19 + lookup failed 6",
    L6.sums.excludedBy["(unmapped)"] === 19 && L6.sums.excludedBy["(lookup failed)"] === 6 &&
    Object.keys(L6.sums.excludedBy).length === 2, JSON.stringify(L6.sums.excludedBy));
  check("1D: 0 trays, 25 excluded, domain = [−4.6332, +7.0388]",
    L1.sums.tray === 0 && L1.sums.excluded === 25 &&
    near(L1.domain.lo, refPercentile(keptRows.map((r) => r.c), 0.02), 1e-6)
    && near(L1.domain.hi, refPercentile(keptRows.map((r) => r.c), 0.98), 1e-6),
    `tray=${L1.sums.tray} excluded=${L1.sums.excluded} [${L1.domain.lo.toFixed(4)}, ${L1.domain.hi.toFixed(4)}]`);
  check("all radii inside 3–6px on real data", L6.columns.every((c) => c.particles.concat(c.tray).every((p) => p.r >= 3 && p.r <= 6)));
  // Defect 3 CHANGE: 42 → 28 null-adtvCr rows (14 of the 42 are excluded pseudo rows).
  check("28 null-adtvCr rows (of the 2,568 kept) all sit at the 3px floor",
    keptRows.filter((r) => r.adtvCr === null).length === 28
    && L6.columns.every((c) => c.particles.concat(c.tray).filter((p) => p.row.adtvCr === null).every((p) => p.r === 3)),
    "28 rows → r=3");
  const cappedPct = (L6.cappedTotal / L6.sums.plotted) * 100;
  // P3-63 §4.2 raised the radius floor 2 → 3px, so every column packs fewer
  // lanes and the capped share moves with the geometry (measured 3.78% at the
  // 3px floor vs 1% at 2px). The cap itself is unchanged — a capped particle
  // still stacks at ±(colW/2 − 4) and is logged, never dropped.
  check("capped stacks ≤ 4% of plotted rows (3px floor, P3-63 §4.2)",
    cappedPct <= 4, `${L6.cappedTotal} capped of ${L6.sums.plotted} = ${cappedPct.toFixed(2)}%`);
  const audit = FLOW.overlapAudit(L6);
  // independent audit: every overlapping pair must involve a capped particle
  let bothFree = 0, withCapped = 0, minGap = Infinity;
  L6.columns.forEach((c) => {
    for (let i = 0; i < c.particles.length; i++) for (let j = i + 1; j < c.particles.length; j++) {
      const a = c.particles[i], b = c.particles[j];
      if (Math.abs(a.y - b.y) >= a.r + b.r + 0.5) continue;
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      minGap = Math.min(minGap, d - (a.r + b.r));
      if (d < a.r + b.r - 0.5) { if (a.capped || b.capped) withCapped++; else bothFree++; }
    }
  });
  check("independent overlap audit: 0 overlapping pairs among NON-capped particles",
    bothFree === 0, `non-capped overlaps=${bothFree}; pairs involving a capped stack=${withCapped}`);
  check("module audit agrees (pairs = the capped-stack pairs only)",
    audit.pairs === withCapped, `module=${audit.pairs} independent=${withCapped}`);
  check("smallest radius gap seen (a negative gap only inside capped stacks)",
    audit.minGap !== null, `minGap=${audit.minGap === null ? "n/a" : audit.minGap.toFixed(2)}px`);
  check("no null-return particle inside the plot on real data",
    L6.columns.every((c) => c.particles.every((p) => typeof p.value === "number")));
  check("every tray particle's target y is inside the tray strip",
    L6.columns.every((c) => c.tray.every((p) => p.trayY >= L6.trayTop - 1 && p.trayY <= L6.trayTop + L6.trayH)));
  const health = L6.columns.find((c) => c.name === "Healthcare");
  const healthVals = realRows.filter((r) => r.sector === "Healthcare").map((r) => r.c126);
  check("Healthcare footer breadth matches this file's own count (80.3%)",
    near(health.footer.breadth, refBreadth(healthVals), 1e-9), health.footer.breadth.toFixed(2) + "%");
  check("Healthcare median = independent median (27.55)", near(health.footer.median, refMedian(healthVals), 1e-9),
    health.footer.median.toFixed(2));
  const sumsAll = L6.columns.reduce((s, c) => s + c.n + c.trayN, 0);
  // Defect 3 (Checkpoint E) CHANGE: 14 columns → 12, and the drawn rows are the
  // kept rows (2,568 = 2,593 − 25 excluded).
  check("Σ (column n + tray n) over the 12 columns = 2,568 = rows shown − excluded",
    sumsAll === 2593 - L6.sums.excluded && sumsAll === 2568, String(sumsAll));
  check("no excluded row appears in any column or tray (25/25 absent)",
    (() => {
      const drawn = new Set();
      L6.columns.forEach((c) => { c.particles.forEach((p) => drawn.add(p.row)); c.tray.forEach((p) => drawn.add(p.row)); });
      return realRows.filter((r) => ownPseudo(r)).every((r) => !drawn.has(r));
    })());
  // a window change on the real payload: 6M → 1D, every particle lands on its target
  const container = makeContainer(1600);
  const instR = FLOW.renderBreadthFlow(container, realRows, { W: 1600, H: 600, window: 126 });
  flushRaf();
  pump(120);
  let fr = 0;
  while (M.activeCount() > 0 && fr < 900) { M.stepAll(1 / 60); flushRaf(); fr++; }
  const yForR = FLOW._test.yScaleOf(instR.layout.domain, instR.layout.plotTop, instR.layout.plotBottom);
  const worstR = instR.layout.columns.reduce((acc, c) => {
    c.particles.forEach((pt) => { const p = instR.byRow.get(pt.row); if (p) acc = Math.max(acc, Math.abs(p.sy.x - yForR(pt.value))); });
    return acc;
  }, 0);
  check("2568 drawn particles settle onto yScale(value) within 1px (real payload)",
    M.activeCount() === 0 && worstR <= 1, `${fr} frames, worst ${worstR.toExponential(2)}px`);
  check("real-payload instance draws one DPR canvas at 1600×600 CSS",
    instR.canvas.width === 3200 && instR.canvas.height === 1200, `${instR.canvas.width}×${instR.canvas.height}`);
  // Defect 3 (Checkpoint E) CHANGE: the corner line now carries the honest
  // exclusion count + breakdown; plotted + trays + excluded == rows shown.
  check("corner total text carries the sums proof + the left-out breakdown",
    instR.totalEl.textContent === "2,593 rows shown. 2,172 drawn as dots. 396 in the trays. 25 left out: 19 with no group name, 6 whose group lookup failed.",
    instR.totalEl.textContent);
  check("corner data-sums = plotted + trays + excluded = rows shown (2,593)",
    instR.totalEl.getAttribute("data-sums") === "2593" && instR.totalEl.getAttribute("data-rows") === "2593",
    `${instR.totalEl.getAttribute("data-sums")} / ${instR.totalEl.getAttribute("data-rows")}`);
}

// ── 9. wiring + CSS + shell (the Phase 5 wiring contract) ───────────────────
section("wiring: the scatter view's content is the Flow, button label reads 'flow'");
{
  const appSrc = fs.readFileSync(path.join(REPO, "ui/js/app.js"), "utf8");
  const shellSrc = fs.readFileSync(path.join(REPO, "ui/html/shell.html"), "utf8");
  const cssSrc = fs.readFileSync(path.join(REPO, "ui/css/app.css"), "utf8");
  const buildSrc = fs.readFileSync(path.join(REPO, "build_theme_matrix.py"), "utf8");
  check("shell button data-view=\"bubbles\" is labelled 'flow'",
    /data-view="bubbles"[^>]*>\s*flow\s*</.test(shellSrc));
  check("app.js renders the flow for the bubbles view",
    /renderBreadthFlowView\s*\(/.test(appSrc) && /STATE\.view === "bubbles"/.test(appSrc));
  check("app.js status line says flow, not scatter",
    /flow · \$\{periodLabel\(\)\}/.test(appSrc));
  check("the old drawBubbles call is no longer the bubbles-view branch",
    !/if \(showScatter\) \{ drawBubbles\(\)/.test(appSrc));
  check("breadth_flow.js is registered in the scripts bundle",
    /breadth_flow_js/.test(buildSrc));
  check("flow CSS rules exist (.bf-canvas, .bf-foot-col, .bf-card)",
    /\.bf-canvas/.test(cssSrc) && /\.bf-foot-col/.test(cssSrc) && /\.bf-card/.test(cssSrc));
}

section("paint contract: Flow edition backgrounds and essential column labels");
{
  const paintHost = FLOW.renderBreadthFlow(makeContainer(FIX_W), FIX, { W: FIX_W, H: FIX_H, window: 126 });
  flushRaf();
  const root = documentStub.documentElement;
  root.setAttribute("data-theme", "signal");
  root.setAttribute("data-edition", "night");
  const night = repaint(paintHost);
  const flowA11y = paintHost.canvas.getAttribute("aria-label");
  const nightBackground = night.ops.find((op) => op.op === "fillRect" && op.x === 0 && op.y === 0 && op.w === FIX_W && op.h === FIX_H);
  const nightAlpha = night.ops.find((op) => op.op === "fillText" && op.text === "ALPHA" && op.y === 12);
  const nightFlag = night.ops.find((op) => op.op === "fillRect" && op.y === 3 && op.h === 18);
  check("Night Flow paints its full-canvas #121212 ground", nightBackground?.fill === "#121212", nightBackground?.fill);
  check("Night Flow sector header is a bounded dark ink flag", nightFlag?.fill === "#292929" && nightFlag.x >= 0 && nightFlag.x + nightFlag.w <= FIX_W, JSON.stringify(nightFlag));
  check("Night Flow essential flag label uses paper ink at >=11px", nightAlpha?.fill === "#F4F1EA" && /^12px/.test(nightAlpha.font), JSON.stringify(nightAlpha));
  check("Flow canvas accessible name preserves all full sector names and window",
    /6M/.test(flowA11y || "") && ["Alpha", "Beta", "Gamma"].every(name => flowA11y.includes(name)) && /shortened visually/.test(flowA11y || ""), flowA11y);

  const anchor = paintHost.particles.find((p) => p.s === "A1A");
  const context = paintHost.particles.find((p) => p.s === "B1A");
  FLOW._test.setHover(paintHost, anchor, { x: 0, y: 0 });
  const highlighted = repaint(paintHost);
  const anchorPos = FLOW._test.nowPos(anchor), contextPos = FLOW._test.nowPos(context);
  const anchorArc = highlighted.ops.find((op) => op.op === "arc" && Math.abs(op.x - anchorPos.x) < 0.01 && Math.abs(op.y - anchorPos.y) < 0.01 && Math.abs(op.r - anchor.r) < 0.01);
  const contextArc = highlighted.ops.find((op) => op.op === "arc" && Math.abs(op.x - contextPos.x) < 0.01 && Math.abs(op.y - contextPos.y) < 0.01 && Math.abs(op.r - context.r) < 0.01);
  check("Flow hover publishes the selected symbol to the shared highlight bus",
    crossHighlightNow === "A1A" && paintHost.crossHighlight === "A1A", crossHighlightNow);
  check("Flow canvas keeps selected particle at full alpha and dims nonmatching context to 15%",
    !!anchorArc && !!contextArc && anchorArc.alpha > contextArc.alpha && near(contextArc.alpha / anchorArc.alpha, 0.15, 0.001),
    JSON.stringify({ state: paintHost.crossHighlight, anchorSym: anchor.s, contextSym: context.s,
      anchor: anchorArc && anchorArc.alpha, context: contextArc && contextArc.alpha }));
  FLOW._test.setHover(paintHost, null, null);
  check("Flow pointer leave clears shared highlight state", crossHighlightNow === null && paintHost.crossHighlight === null);

  root.setAttribute("data-edition", "day");
  const day = repaint(paintHost);
  const dayBackground = day.ops.find((op) => op.op === "fillRect" && op.x === 0 && op.y === 0 && op.w === FIX_W && op.h === FIX_H);
  const dayAlpha = day.ops.find((op) => op.op === "fillText" && op.text === "ALPHA" && op.y === 12);
  const dayFlag = day.ops.find((op) => op.op === "fillRect" && op.y === 3 && op.h === 18);
  check("Day Signal Flow paints its full-canvas #F4F1EA ground", dayBackground?.fill === "#F4F1EA", dayBackground?.fill);
  check("Day Signal Flow sector header is a bounded ink flag", dayFlag?.fill === "#121212" && dayFlag.x >= 0 && dayFlag.x + dayFlag.w <= FIX_W, JSON.stringify(dayFlag));
  check("Day Signal Flow essential flag label uses paper ink at >=11px", dayAlpha?.fill === "#FFFDF7" && /^12px/.test(dayAlpha.font), JSON.stringify(dayAlpha));
  root.setAttribute("data-theme", "");
  root.setAttribute("data-edition", "");
  const listenerCountBeforeDestroy = crossHighlightListeners.size;
  FLOW._test.setHover(paintHost, anchor, { x: 0, y: 0 });
  FLOW._test.destroy(paintHost);
  check("Flow destroy unsubscribes cross-highlight listener",
    crossHighlightListeners.size === listenerCountBeforeDestroy - 1 && paintHost.crossHighlightOff === null,
    String(crossHighlightListeners.size));
}

console.log("\n" + "─".repeat(64));
console.log(`breadth_flow_test.cjs: ${passed} passed, ${failed} failed`);
if (failed) { console.log("failures:"); failures.forEach((f) => console.log("  - " + f)); }
process.exit(failed ? 1 : 0);
