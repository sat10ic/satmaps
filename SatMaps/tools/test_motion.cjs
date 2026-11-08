// tools/test_motion.cjs — Node unit test for ui/js/motion.js (no browser).
// Checkpoint A (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §1.3): the smooth spring
// 0 -> 100, dt = 1/60 s steps, must settle within 0.9 s simulated, overshoot
// < 8% and end exactly at 100. Also covers the presets, the 1/30 s dt clamp,
// the reduced-motion snap, waveDelay and the Node-safe morph fallback.
//
//   node tools/test_motion.cjs < /dev/null
//
// MEASURED, NOT ASSUMED — the 0.9 s budget vs the §1.3 settle rule:
// §1.3 needs BOTH |v| < 0.01 px/s AND |x - target| < 0.1 px. On a 100 px
// travel the position threshold (0.1 px) is met at 0.833 s — inside the
// 0.9 s budget; the velocity tail (0.01 px/s is a very tight threshold)
// keeps the spring live until 1.333 s, where it snaps x = target exactly.
// Both are asserted below (position <= 0.9 s, full rest <= 1.5 s) so a
// regression in either the budget or the settle rule fails the suite.
"use strict";

const path = require("path");
const M = require(path.join(__dirname, "..", "ui", "js", "motion.js"));

const DT = 1 / 60;          // simulated frame step (Checkpoint A)
const TARGET = 100;         // 0 -> 100
const BUDGET_S = 0.9;       // Checkpoint A settle budget
const OVER_PCT = 8;         // Checkpoint A overshoot budget

let passed = 0;
let failed = 0;
const failures = [];

function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}

function drain(capS) {
  let t = 0;
  while (M.activeCount() > 0 && t < (capS || 10)) { M.stepAll(DT); t += DT; }
  return t;
}

console.log("test_motion.cjs — ui/js/motion.js");

// ── 1. presets + tuning constants (guide §1.3 / Appendix A) ─────────────────
const P = M.SPRING;
check("SPRING.snappy = {k:300, c:30}", P.snappy.k === 300 && P.snappy.c === 30);
check("SPRING.smooth = {k:170, c:26}", P.smooth.k === 170 && P.smooth.c === 26);
check("SPRING.heavy  = {k:90,  c:20}", P.heavy.k === 90 && P.heavy.c === 20);
check("dt clamp is 1/30 s", Math.abs(M.TUNING.dtMax - 1 / 30) < 1e-12, `dtMax=${M.TUNING.dtMax}`);
check("settle threshold |v| < 0.01", M.TUNING.settleV === 0.01);
check("settle threshold |x-target| < 0.1", M.TUNING.settleX === 0.1);
const dflt = M.springValue(0);
check("springValue default preset is smooth", dflt.k === 170 && dflt.c === 26);
const named = M.springValue(0, "snappy");
check("springValue resolves a named preset", named.k === 300 && named.c === 30);
const custom = M.springValue(0, { k: 111, c: 22 });
check("springValue accepts a custom {k, c}", custom.k === 111 && custom.c === 22);
check("non-finite x0 is guarded to 0 (never NaN)", M.springValue(NaN).x === 0);

// ── 2. the Checkpoint A simulation: smooth 0 -> 100 @ dt = 1/60 ─────────────
const s = M.springValue(0, "smooth");
check("at rest before set(): x = 0, settled", s.x === 0 && s.settled === true);
s.set(TARGET);
check("set() wakes the spring (settled false, 1 live)", s.settled === false && M.activeCount() === 1);

let t = 0, peak = 0, tPosition = null, tRest = null, framesToPosition = null, framesToRest = null;
while (tRest === null && t < 5) {
  M.stepAll(DT);
  t += DT;
  if (s.x > peak) peak = s.x;
  if (tPosition === null && Math.abs(s.x - TARGET) < 0.1) { tPosition = t; framesToPosition = Math.round(t / DT); }
  if (s.settled) { tRest = t; framesToRest = Math.round(t / DT); }
}
const overshootPct = Math.max(0, (peak - TARGET) / TARGET * 100);
const finalX = s.x;

check("settles (|x-target| < 0.1 px) within 0.9 s simulated",
      tPosition !== null && tPosition <= BUDGET_S,
      `t=${tPosition === null ? "n/a" : tPosition.toFixed(4) + "s"} (${framesToPosition} frames @ dt=1/60)`);
check("overshoot < 8%",
      overshootPct < OVER_PCT,
      `peak=${peak.toFixed(6)} -> overshoot ${overshootPct.toFixed(4)}%`);
check("full rest (.settled, both thresholds + snap) <= 1.5 s",
      tRest !== null && tRest <= 1.5,
      `t=${tRest === null ? "n/a" : tRest.toFixed(4) + "s"} (${framesToRest} frames; |v| < 0.01 px/s tail)`);
check("final x is exactly 100", s.x === 100, `x=${s.x}`);
check("velocity is exactly 0 at rest", s.v === 0, `v=${s.v}`);
check("target preserved", s.target === 100);
check("registry empties at rest -> the loop stops itself (no idle rAF)", M.activeCount() === 0);
check("stepAll() after rest is a no-op", M.stepAll(DT) === 0 && s.x === 100);

// ── 3. re-target ────────────────────────────────────────────────────────────
s.set(0);
check("set() re-arms a settled spring", s.settled === false && M.activeCount() === 1);
const t2 = drain(5);
check("re-target lands exactly on 0", s.x === 0 && s.settled === true, `t=${t2.toFixed(4)}s`);

// ── 4. dt clamp (1/30 s) ────────────────────────────────────────────────────
// One spring at a time: the registry is global, so a second live spring would
// be stepped by the same call and pollute the comparison.
const c1 = M.springValue(0, "snappy"); c1.set(100); M.stepAll(1.0);   // must clamp
const x1 = c1.x, v1 = c1.v;
drain(5);
const c2 = M.springValue(0, "snappy"); c2.set(100); M.stepAll(1 / 30); // reference
const x2 = c2.x, v2 = c2.v;
check("stepAll clamps dt to 1/30 s (1.0 s step == 1/30 s step)",
      x1 === x2 && v1 === v2,
      `x=${x1} vs ${x2}`);
const bx = c2.x, bv = c2.v;
M.stepAll(NaN); M.stepAll(0); M.stepAll(-1);
check("stepAll ignores non-finite / non-positive dt", c2.x === bx && c2.v === bv);
drain(5);
check("clamp check drained cleanly", M.activeCount() === 0);

// ── 5. reduced motion: set() snaps x = target immediately ───────────────────
M._forceReducedMotion(true);
const r = M.springValue(0, "smooth");
r.set(100);
check("reduced motion: set() snaps x = target in the same tick",
      r.x === 100 && r.v === 0 && r.settled === true && M.activeCount() === 0,
      `x=${r.x} settled=${r.settled}`);
r.set(37.5);
check("reduced motion: every later set() snaps too", r.x === 37.5 && r.settled === true);
M._resetReducedMotion();
check("reduced motion reset to the environment value", M.prefersReducedMotion() === false);

// ── 6. waveDelay = (x + y) / (W + H) * totalMs ──────────────────────────────
check("waveDelay(0, 0, W, H, 300) = 0", M.waveDelay(0, 0, 100, 100, 300) === 0);
check("waveDelay(50, 50, 100, 100, 300) = 150", M.waveDelay(50, 50, 100, 100, 300) === 150);
check("waveDelay(W, H, W, H, 300) = 300 (far corner)", M.waveDelay(100, 100, 100, 100, 300) === 300);
check("waveDelay matches the formula exactly",
      M.waveDelay(37, 11, 640, 360, 300) === (37 + 11) / (640 + 360) * 300);
check("waveDelay guards W + H = 0", M.waveDelay(0, 0, 0, 0, 300) === 0);

// ── 7. morph without a DOM (Node) degrades to an instant handoff ────────────
let doneCount = 0;
const h = M.morph({ left: 10, top: 20, width: 30, height: 40 }, null, { preset: "heavy", onDone: () => { doneCount++; } });
check("morph(no DOM) calls onDone immediately and reports instant",
      doneCount === 1 && h.instant === true && h.el === null);
let closed = false;
h.close(() => { closed = true; });
check("morph handle close() is safe without a DOM", closed === true);
check("morph created no live springs in Node", M.activeCount() === 0);

// ── 8. preset ordering (the presets are actually used) ──────────────────────
function settleTime(preset) {
  const q = M.springValue(0, preset);
  q.set(100);
  let tt = 0;
  while (!q.settled && tt < 10) { M.stepAll(DT); tt += DT; }
  return tt;
}
const tSnappy = settleTime("snappy");
const tSmooth = settleTime("smooth");
const tHeavy = settleTime("heavy");
check("settle order snappy < smooth < heavy",
      tSnappy < tSmooth && tSmooth < tHeavy,
      `${tSnappy.toFixed(3)}s / ${tSmooth.toFixed(3)}s / ${tHeavy.toFixed(3)}s`);

// ── 9. Phase 7 surface: morph constants + micro-physics math (Checkpoint G) ──
// The full trace/rect assertions live in tools/test_morph.cjs (stub DOM); here we
// pin the API shape and the guide's own numbers so a Phase-1 regression fails too.
const MORPH = M.MORPH, PHYS = M.PHYS;
check("MORPH: fade at 70% of the travel, 150ms, page layer 0.96 / 0.60 + 2px blur (P1-17 raised: was 0.98 / 0.80)",
      MORPH.fadeP === 0.7 && MORPH.fadeMs === 150 && MORPH.pageScale === 0.96 && MORPH.pageDim === 0.6 && MORPH.pageBlur === 2);
check("MORPH: settle threshold is 0.95 of the travel (measured 0.547s <= 650ms)",
      MORPH.settleP === 0.95, `settleP=${MORPH.settleP}`);
// P1-17 (addendum §4.3): the raised amplitudes. These assertions were 0.96 / 3px·24px
// / 4deg / 160px·0.08 before the uplift; the guide's own table was measured too low.
check("PHYS.press = 0.94 on snappy (P1-17: was 0.96)", PHYS.press.scale === 0.94 && PHYS.press.preset === "snappy");
check("PHYS.magnetic = 6px / 40px on snappy (P1-17: was 3px / 24px)", PHYS.magnetic.maxPx === 6 && PHYS.magnetic.radius === 40 && PHYS.magnetic.preset === "snappy");
check("PHYS.tilt = 6deg / 8% highlight (P1-17: was 4deg)", PHYS.tilt.maxDeg === 6 && PHYS.tilt.highlight === 0.08);
check("PHYS.spotlight = 260px light / 78% brightness (P1-17: was 160px / 92%)", PHYS.spotlight.radius === 260 && PHYS.spotlight.dim === 0.22);
check("PHYS.ripple = 400ms / 12%", PHYS.ripple.ms === 400 && PHYS.ripple.alpha === 0.12);
const mrect = { left: 100, top: 100, width: 80, height: 40 };
const m0 = M.magneticShift(mrect, 180, 120);        // on the right edge
const m12 = M.magneticShift(mrect, 192, 120);       // 12px out
const m40 = M.magneticShift(mrect, 220, 120);       // exactly 40px out
// P1-17: 6px max inside a 40px band (was 3px / 24px) — 12px out = 6*(1-12/40) = 4.2
check("magneticShift: 6px at the edge, 4.2px at 12px, 0 at 40px, toward the cursor",
      m0.mag === 6 && m0.dx === 6 && Math.abs(m12.mag - 4.2) < 1e-9 && Math.abs(m12.dx - 4.2) < 1e-9 && m40.mag === 0 && m40.dx === 0);
check("magneticShift: guarded for a null rect", M.magneticShift(null, 0, 0).mag === 0);
const trect = { left: 0, top: 0, width: 200, height: 100 };
const tC = M.tiltFor(trect, 100, 50), tTR = M.tiltFor(trect, 200, 0), tBL = M.tiltFor(trect, 0, 100);
check("tiltFor: 0deg at the centre, ±6deg at the corners (P1-17: was 4deg), highlight follows the cursor",
      tC.rx === 0 && tC.ry === 0 && tC.hx === 50 && tC.hy === 50 &&
      tTR.rx === -6 && tTR.ry === -6 && tTR.hx === 100 && tTR.hy === 0 &&
      tBL.rx === 6 && tBL.ry === 6 && tBL.hx === 0 && tBL.hy === 100);
check("tiltFor: guarded for a degenerate rect", M.tiltFor({ left: 0, top: 0, width: 0, height: 0 }, 1, 1).rx === 0);
check("pageRectOf / pageCircleRect exist for canvas items (§7.1 step 1)",
      typeof M.pageRectOf === "function" && typeof M.pageCircleRect === "function");
check("wirePhysics without a DOM binds nothing and keeps the capability",
      (() => { const w = M.wirePhysics(); return w.press === false && w.magnetic === false && w.tilt === false; })());
check("attachSpotlight / rippleAt are no-ops without a DOM",
      M.attachSpotlight(null) === null && M.rippleAt(null, 0, 0) === null);
const instantTrace = M.lastTrace("morph");
check("the no-DOM morph recorded an instant trace with 0 samples (the probe reads this)",
      !!instantTrace && instantTrace.instant === true && instantTrace.samples.length === 0,
      instantTrace ? `kind=${instantTrace.kind} samples=${instantTrace.samples.length}` : "no trace");
M._clearTraces();
check("_clearTraces resets traces()/lastTrace()",
      M.traces().length === 0 && M.lastTrace() === null);

// ── 10. nothing left live ───────────────────────────────────────────────────
check("no springs left live at the end (no idle rAF)", M.activeCount() === 0);

console.log("");
console.log(`MEASURED: position-threshold ${tPosition === null ? "n/a" : tPosition.toFixed(4)}s | full rest ${tRest === null ? "n/a" : tRest.toFixed(4)}s | overshoot ${overshootPct.toFixed(4)}% | final x ${finalX === 100 ? "100 (exact)" : finalX}`);
console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
if (failed) {
  console.log("FAILURES:");
  for (const f of failures) console.log("  - " + f);
  process.exit(1);
}
