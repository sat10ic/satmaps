#!/usr/bin/env node
/**
 * tools/test_breadth_math.cjs — Part B, task P3-31 (design/DESIGN_UPLIFT_V1_2026-09-23.md §B2).
 * Node-only, no browser, no build, no DOM: it loads ui/js/breadth_command.js in plain
 * Node (the module guards every browser global) and asserts the ONE McClellan
 * implementation against arithmetic worked BY HAND in this file.
 *
 * What is asserted
 *   1. a 5-session fixture whose rana / ema19 / ema39 / osc are worked out digit by
 *      digit in the comments below — every intermediate value, to 1e-6;
 *   2. null handling: a null input and a zero sum are holes, a null rana carries the
 *      two EMAs forward but yields a null osc (never a fabricated zero);
 *   3. the real payload: osc at index 100, hand-computed from
 *      market_map_2026-09-22.html's own advances/declines (the arithmetic is in the
 *      comments), asserted to 1e-6 — plus rana/ema19/ema39 at that index and the
 *      full 253-session series against an independent re-implementation written
 *      here;
 *   4. the drawing window starts on the 40th non-null session, and the geometry
 *      puts the zero line in the middle and ±100 on the guide rows.
 *
 * Run:  node tools/test_breadth_math.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const MOD = path.join(REPO, "ui/js/breadth_command.js");
const ARTIFACT = path.join(REPO, "market_map_2026-09-22.html");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}
function near(a, b, tol) { return typeof a === "number" && isFinite(a) && Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol); }
function section(t) { console.log("\n=== " + t + " ==="); }

const BC = require(MOD);

// ── 1. the hand-worked 5-session fixture ───────────────────────────────────
//   adv = [1200,  800, 1000,  600, 1400]
//   dec = [ 800, 1200, 1000, 1400,  600]
//   rana = (adv − dec)/(adv + dec) × 1000, per session:
//     i=0: (1200−800)/(2000) × 1000 =  400/2000 × 1000 =  200
//     i=1: ( 800−1200)/(2000) × 1000 = −400/2000 × 1000 = −200
//     i=2: (1000−1000)/(2000) × 1000 =    0/2000 × 1000 =    0
//     i=3: ( 600−1400)/(2000) × 1000 = −800/2000 × 1000 = −400
//     i=4: (1400− 600)/(2000) × 1000 =  800/2000 × 1000 =  400
//   Both EMAs are SEEDED with the first non-null rana → ema19[0] = ema39[0] = 200.
//   Then, with k19 = 0.10 and k39 = 0.05:
//     i=1: ema19 = 200 + 0.10 × (−200 − 200) = 200 − 40    = 160
//          ema39 = 200 + 0.05 × (−200 − 200) = 200 − 20    = 180
//          osc   = 160 − 180 = −20
//     i=2: ema19 = 160 + 0.10 × (0 − 160)  = 160 − 16      = 144
//          ema39 = 180 + 0.05 × (0 − 180)  = 180 − 9       = 171
//          osc   = 144 − 171 = −27
//     i=3: ema19 = 144 + 0.10 × (−400 − 144) = 144 − 54.4   =  89.6
//          ema39 = 171 + 0.05 × (−400 − 171) = 171 − 28.55  = 142.45
//          osc   = 89.6 − 142.45 = −52.85
//     i=4: ema19 =  89.6 + 0.10 × (400 − 89.6)  =  89.6 + 31.04   = 120.64
//          ema39 = 142.45 + 0.05 × (400 − 142.45) = 142.45 + 12.8775 = 155.3275
//          osc   = 120.64 − 155.3275 = −34.6875
const FIX_ADV = [1200, 800, 1000, 600, 1400];
const FIX_DEC = [800, 1200, 1000, 1400, 600];
const HAND_RANA = [200, -200, 0, -400, 400];
const HAND_EMA19 = [200, 160, 144, 89.6, 120.64];
const HAND_EMA39 = [200, 180, 171, 142.45, 155.3275];
const HAND_OSC = [0, -20, -27, -52.85, -34.6875];   // i=0: the seed itself → osc = 200 − 200 = 0
const HAND_OSC100 = 75.791161821565;                 // the by-hand value asserted below (§B2)
let artifactSha = null, moduleOsc100 = null, artifactSessions = 0;

console.log("test_breadth_math.cjs — Part B §B2 (the McClellan oscillator, hand arithmetic)");

section("hand-worked 5-session fixture (every intermediate value)");
const fix = BC.mcclellanRana(FIX_ADV, FIX_DEC);
check("fixture: rana matches the hand table",
  HAND_RANA.every((v, i) => near(fix.rana[i], v, 1e-9)),
  JSON.stringify(fix.rana));
check("fixture: ema19 matches the hand table (seeded with rana[0])",
  HAND_EMA19.every((v, i) => near(fix.ema19[i], v, 1e-9)),
  JSON.stringify(fix.ema19));
check("fixture: ema39 matches the hand table (seeded with rana[0])",
  HAND_EMA39.every((v, i) => near(fix.ema39[i], v, 1e-9)),
  JSON.stringify(fix.ema39));
check("fixture: osc = ema19 − ema39 matches the hand table",
  HAND_OSC.every((v, i) => near(fix.osc[i], v, 1e-9)),
  JSON.stringify(fix.osc));
check("fixture: osc[0] is exactly 0 (both EMAs share the seed)",
  fix.osc[0] === 0 && fix.ema19[0] === fix.ema39[0]);
check("fixture: a 5-session series never reaches the 40th non-null session (nothing drawn)",
  fix.firstDrawn === -1 && BC.mccWindow(fix.firstDrawn, 4) === -1);

section("nulls: a hole is a hole, never a zero");
//   adv = [null, 0, 100, 100] · dec = [100, 0, 100, 100]
//     i=0: adv is null            → rana null
//     i=1: adv + dec = 0          → rana null (the sum rule)
//     i=2: (100−100)/200 × 1000 = 0 → rana 0, and this is the FIRST non-null → seed
//     i=3: (100−100)/200 × 1000 = 0 → emas unchanged, osc = 0
const holes = BC.mcclellanRana([null, 0, 100, 100], [100, 0, 100, 100]);
check("null input → null rana", holes.rana[0] === null);
check("zero sum → null rana", holes.rana[1] === null);
check("the first non-null rana is the seed (index 2)", holes.seed === 2 && holes.ema19[2] === 0 && holes.ema39[2] === 0);
check("a null rana yields a null osc (not a fabricated 0)", holes.osc[0] === null && holes.osc[1] === null);
check("a real 0 rana yields osc = 0", holes.osc[2] === 0 && holes.osc[3] === 0);
check("nulls carry the EMAs forward", near(holes.ema19[3], holes.ema19[2]) && near(holes.ema39[3], holes.ema39[2]));
check("empty / missing inputs → no values, no crash",
  BC.mcclellanRana([], []).firstDrawn === -1 && BC.mcclellanRana(undefined, undefined).osc.length === 0);

// ── 3. the real payload ────────────────────────────────────────────────────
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
section("the real payload (market_map_2026-09-22.html)");
if (!fs.existsSync(ARTIFACT)) {
  check("artifact present", false, ARTIFACT + " not found — the hand numbers below cannot be checked");
} else {
  const raw = fs.readFileSync(ARTIFACT, "utf8");
  const sha = crypto.createHash("sha256").update(raw).digest("hex");
  artifactSha = sha;
  const DATA = extractPayload(raw);
  const RB = DATA.breadth;
  const adv = RB.series.advances, dec = RB.series.declines;
  artifactSessions = adv.length;
  console.log(`        artifact sha256 ${sha}`);
  console.log(`        sessions ${adv.length} (${RB.dates[0]} → ${RB.dates[RB.dates.length - 1]}) · adv[100]=${adv[100]} dec[100]=${dec[100]}`);

  const mcc = BC.mcclellanRana(adv, dec);

  // ── the hand computation, from this payload's own series ─────────────────
  //   rana_t = (adv_t − dec_t) / (adv_t + dec_t) × 1000
  //     rana[100] = (1783 − 733) / (1783 + 733) × 1000
  //               = 1050 / 2516 × 1000 = 417.329093799682
  //   seed = the first non-null rana = index 0:
  //     rana[0] = (1123 − 1273) / (1123 + 1273) × 1000 = −150 / 2396 × 1000
  //             = −62.60434056761269  → ema19[0] = ema39[0] = −62.60434056761269
  //   then ema19_t = ema19_{t−1} + 0.10 × (rana_t − ema19_{t−1})
  //        ema39_t = ema39_{t−1} + 0.05 × (rana_t − ema39_{t−1})
  //   the session before (each step worked the same way):
  //     i=99: adv=2190 dec=329 → rana = 1861/2519 × 1000 = 738.7852322350
  //           ema19[99] = −25.6874111535 · ema39[99] = −82.1509233365
  //   index 100:
  //     ema19[100] = −25.6874111535 + 0.10 × (417.3290937997 − (−25.6874111535))
  //                = −25.6874111535 + 0.10 × 443.0165049532 = 18.6142393418
  //     ema39[100] = −82.1509233365 + 0.05 × (417.3290937997 − (−82.1509233365))
  //                = −82.1509233365 + 0.05 × 499.4800171362 = −57.1769224797
  //     osc[100]   = ema19[100] − ema39[100]
  //                = 18.6142393418 − (−57.1769224797) = 75.7911618216
  const HAND_RANA100 = 417.329093799682;
  const HAND_EMA19_100 = 18.61423934183224;
  const HAND_EMA39_100 = -57.17692247973275;
  const HAND_RANA0 = -62.60434056761269;
  const HAND_EMA19_99 = -25.6874111535;
  const HAND_EMA39_99 = -82.1509233365;

  check("seed is the first non-null rana (index 0) and matches the hand value",
    mcc.seed === 0 && near(mcc.rana[0], HAND_RANA0, 1e-6), `seed=${mcc.seed} rana[0]=${mcc.rana[0]}`);
  check("rana[100] matches the hand value",
    near(mcc.rana[100], HAND_RANA100, 1e-6), `${mcc.rana[100]} vs ${HAND_RANA100}`);
  check("ema19[99] / ema39[99] match the hand values (the step before)",
    near(mcc.ema19[99], HAND_EMA19_99, 1e-6) && near(mcc.ema39[99], HAND_EMA39_99, 1e-6),
    `${mcc.ema19[99]} / ${mcc.ema39[99]}`);
  check("ema19[100] matches the hand value",
    near(mcc.ema19[100], HAND_EMA19_100, 1e-6), `${mcc.ema19[100]} vs ${HAND_EMA19_100}`);
  check("ema39[100] matches the hand value",
    near(mcc.ema39[100], HAND_EMA39_100, 1e-6), `${mcc.ema39[100]} vs ${HAND_EMA39_100}`);
  check("osc at index 100 equals the hand-computed value (1e-6)",
    near(mcc.osc[100], HAND_OSC100, 1e-6),
    `module ${mcc.osc[100]} · hand ${HAND_OSC100} · Δ ${Math.abs(mcc.osc[100] - HAND_OSC100).toExponential(3)}`);
  moduleOsc100 = mcc.osc[100];

  // an independent re-implementation, written here from the formula's own words,
  // compared to the module across the whole 253-session series
  function refOsc(A, D) {
    const n = Math.max(A.length, D.length);
    const rana = new Array(n).fill(null), e19 = new Array(n).fill(null), e39 = new Array(n).fill(null), osc = new Array(n).fill(null);
    let seed = -1;
    for (let i = 0; i < n; i++) {
      if (typeof A[i] !== "number" || typeof D[i] !== "number" || A[i] + D[i] === 0) continue;
      rana[i] = ((A[i] - D[i]) / (A[i] + D[i])) * 1000;
      if (seed < 0) seed = i;
    }
    if (seed < 0) return { rana, osc };
    e19[seed] = rana[seed]; e39[seed] = rana[seed];
    for (let i = seed + 1; i < n; i++) {
      if (rana[i] === null) { e19[i] = e19[i - 1]; e39[i] = e39[i - 1]; continue; }
      e19[i] = e19[i - 1] + 0.10 * (rana[i] - e19[i - 1]);
      e39[i] = e39[i - 1] + 0.05 * (rana[i] - e39[i - 1]);
    }
    for (let i = seed; i < n; i++) if (rana[i] !== null) osc[i] = e19[i] - e39[i];
    return { rana, osc };
  }
  const ref = refOsc(adv, dec);
  let mismatches = 0, compared = 0;
  for (let i = 0; i < adv.length; i++) {
    compared++;
    if (!near(mcc.osc[i], ref.osc[i], 1e-9)) mismatches++;
  }
  check(`the module's osc equals the independent re-implementation on all ${compared} sessions`,
    mismatches === 0, `${mismatches} mismatches`);

  // the drawing window: from the 40th non-null session on
  const nonnull = [];
  for (let i = 0; i < adv.length; i++) if (typeof adv[i] === "number" && typeof dec[i] === "number" && adv[i] + dec[i] !== 0) nonnull.push(i);
  check("firstDrawn = the 40th non-null session (0-based index of nonnull[39])",
    mcc.firstDrawn === nonnull[39], `firstDrawn=${mcc.firstDrawn} nonnull[39]=${nonnull[39]} (of ${nonnull.length} non-null sessions)`);
  check("nothing is drawn before the 40th non-null session",
    BC.mccWindow(mcc.firstDrawn, nonnull[38]) === nonnull[39] && BC.mccWindow(mcc.firstDrawn, nonnull[39]) === nonnull[39]);
  check("the window ends at the scrubbed session and is at most 60 wide",
    BC.mccWindow(mcc.firstDrawn, 252) === 252 - 60 + 1 && BC.mccWindow(mcc.firstDrawn, 100) === 100 - 60 + 1,
    `today: ${BC.mccWindow(mcc.firstDrawn, 252)}..252 · at index 100: ${BC.mccWindow(mcc.firstDrawn, 100)}..100`);

  // geometry: zero in the middle, the value mapping exact, ±100 on the guides
  const W = 600, H = 170;
  const geo = BC.mccGeometry(mcc.osc, 192, 252, W, H);
  const scale = Math.max(100, Math.max.apply(null, mcc.osc.slice(192, 253).map(Math.abs)));
  const yOf = (v) => H / 2 - (v / scale) * (H / 2 - 12);
  const first = geo.dLine.split("L")[0].replace("M", "").split(",").map(Number);
  const last = geo.dLine.split("L").pop().split(",").map(Number);
  check("geometry: the first point sits on x=0, the last on x=W", near(first[0], 0) && near(last[0], W), `${first[0]} … ${last[0]}`);
  check("geometry: the last point's y is the hand-mapped value",
    near(last[1], yOf(mcc.osc[252]), 0.01), `y=${last[1]} vs ${yOf(mcc.osc[252])} (osc[252]=${mcc.osc[252]}, scale=${scale})`);
  check("geometry: the ±100 guides sit at the mapped ±100 rows",
    near(geo.guideY, (100 / scale) * (H / 2 - 12), 1e-9), `guideY=${geo.guideY}`);
  check("geometry: the drawn window matches the scrub window (192..252)",
    geo.from === 192 && geo.to === 252 && geo.drawn === 61, `${geo.from}..${geo.to} (${geo.drawn} points)`);
  check("geometry: an empty window produces empty paths, not a crash",
    BC.mccGeometry(mcc.osc, 10, 5, W, H).dLine === "");

  // B1 cross-check: the dial's scale rule (max(120, p99)) and the payload bands
  const bands = BC.xpBands(RB);
  check("B1: xpBands reads DATA.breadth.xp.bands when the builder emits them",
    (RB.xp && RB.xp.bands) ? (bands.source === "payload") : (bands.source === "defaults"),
    `source=${bands.source} low=${bands.low} building=${bands.building} strong=${bands.strong}`);
  // the builder's own shape: build_theme_matrix.py xp_band_edges() writes
  // {"LOW": 15.0, "BUILDING": 40.0, "STRONG": 100.0, "EXTREME": None}
  const upBands = BC.xpBands({ xp: { bands: { LOW: 15, BUILDING: 40, STRONG: 100, EXTREME: null } } });
  check("B1: the builder's UPPERCASE bands shape is read (source=payload, EXTREME ignored)",
    upBands.source === "payload" && upBands.low === 15 && upBands.building === 40 && upBands.strong === 100,
    `source=${upBands.source} low=${upBands.low} building=${upBands.building} strong=${upBands.strong}`);
  const lcBands = BC.xpBands({ xp: { bands: { low: 12, building: 33, strong: 88 } } });
  check("B1: a lowercase bands shape is read too (source=payload)",
    lcBands.source === "payload" && lcBands.low === 12 && lcBands.building === 33 && lcBands.strong === 88);
  const noBands = BC.xpBands({ xp: {} });
  check("B1: no bands in the payload → the documented defaults, source=defaults (never silent)",
    noBands.source === "defaults" && noBands.low === 15 && noBands.building === 40 && noBands.strong === 100);
  check("B1: the XP dial's max is max(120, p99 of the series)",
    BC.xpMax(RB) === Math.max(120, BC.p99(RB.series.xp)),
    `xpMax=${BC.xpMax(RB)} · p99=${BC.p99(RB.series.xp)}`);
}

section("summary");
console.log(`checks: ${passed} passed, ${failed} failed`);
console.log("");
console.log("RECEIPT test_breadth_math.cjs: " + (failed === 0 ? "PASS" : "FAIL") +
  ` · ${passed} checks passed, ${failed} failed` +
  ` · osc@100 hand=${HAND_OSC100} module=${moduleOsc100}` +
  (moduleOsc100 === null ? "" : ` (Δ=${Math.abs(moduleOsc100 - HAND_OSC100).toExponential(3)}, asserted ≤ 1e-6)`) +
  ` · payload ${path.basename(ARTIFACT)} sha256=${artifactSha ? artifactSha.slice(0, 16) : "n/a"} sessions=${artifactSessions}` +
  " · ui/js/breadth_command.js mcclellanRana (ONE implementation, R5)");
if (failed) { console.log("FAILURES:\n - " + failures.join("\n - ")); process.exit(1); }
console.log("test_breadth_math: PASS");
