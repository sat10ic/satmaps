#!/usr/bin/env node
/**
 * Phase 2b — trade-plan engine fixtures (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §2.2 /
 * §2.4, V1_MASTER §2.4 rulebook + §2.5 dynamic bands + §2.7 grade-don't-block).
 *
 * Harness convention (same as tools/test_squeeze_rme.py / check_plan_fields.py):
 *   [PASS]/[FAIL] per check, a final `RECEIPT: N passed, M failed` line, exit 1 on failure.
 *
 * Every expected number is derived INDEPENDENTLY in this file from the guide's own
 * arithmetic — nothing is copied out of ui/js/levels.js.
 *
 * Usage:  node tools/test_levels.cjs
 */
"use strict";
// Attribution-ID: attr-satmaps-luna-s46-levels-copy-expectations-20261003-001
// Attribution-ID: attr-satmaps-luna-s46-plain-language-copy-regression-20261003-001
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const LEVELS_SRC = fs.readFileSync(path.join(REPO, "ui/js/levels.js"), "utf8");

global.window = global;
// eslint-disable-next-line no-eval
eval(LEVELS_SRC); // defines window.computeLevels (+ copy helpers)
const computeLevels = global.window.computeLevels;

let CHECKS = 0;
const FAILURES = [];
function check(name, ok, detail) {
  CHECKS++;
  console.log(`[${ok ? "PASS" : "FAIL"}] ${name}` + (detail ? `  |  ${detail}` : ""));
  if (!ok) FAILURES.push(name);
}
function near(a, b, tol) {
  return typeof a === "number" && isFinite(a) && Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol);
}
const r2 = (v) => (typeof v === "number" && isFinite(v) ? Math.round(v * 100) / 100 : v);
// Helper wrappers: while the engine is RED the copy helpers do not exist yet —
// report that as a failure instead of crashing the run (a receipt must always print).
const bandCopy = (lv) => (typeof global.window.planStopBandCopy === "function" ? global.window.planStopBandCopy(lv) : { tone: "missing", text: "" });
const refusalReason = (lv) => (typeof global.window.planRefusalReason === "function" ? global.window.planRefusalReason(lv) : "");
const mgmtLine = (lv) => (typeof global.window.planManagementLine === "function" ? global.window.planManagementLine(lv) : "");

// The guide's own shape (§2.2), plus the addendum's M1/M2/M3 return keys
// (structStopPct, stopRoomAdr, liqCapPct, liqCapRs, sharesLiq, refuseReason).
// Anything else is a drift.
const SHAPE = ["family", "pattern", "pivot", "stop", "target", "riskPerShare", "stopPct",
  "stopAdr", "structStopPct", "stopRoomAdr", "distPct", "distAdr", "pastAdr", "entryState", "entryPrice",
  "entryBasis",
  "shares", "capital", "riskRupees", "binding", "rr", "stopBand", "flags",
  "liqCapPct", "liqCapRs", "sharesLiq", "refuseReason",
  // P3-84 / P3-61 additions: the observed close, and the ladder's per-row fields
  // (px, targetSource, overheadR, rrShortfall, targetFlag, minRR).
  "px", "targetSource", "overheadR", "rrShortfall", "targetFlag", "targetReason", "minRR",
  "entryStyle", "styleNote", "riskPct", "maxExpPct"];

// ─────────────────────────────────────────────────────────────────────────────
// Fixture rows. `planPivot/planStop/planTarget/planFamily/patternName` are the
// builder's Phase-2a fields (verified live in market_map_2026-09-21.html).
// regime is passed explicitly in every fixture so the live DATA.regime (BEAR
// tonight) cannot move an expectation.
// ─────────────────────────────────────────────────────────────────────────────
const REFEX = {
  s: "REFEX", px: 293.20, adr20: 3.11, rvol20: 29.8, listedSessions: 253,
  planFamily: "UNVERIFIED", patternName: "undercut & reclaim · thrust day 1",
  planPivot: 297.00, planStop: 278.65, planTarget: 371.4, setups: ["UNVERIFIED"],
};
const CENTUM = {
  s: "CENTUM", px: 4739.20, adr20: 3.94, rvol20: 3.05, listedSessions: 253,
  planFamily: "HVC_RECLAIM", patternName: "HVC reclaim · cost-basis reclaim",
  planPivot: 4450.00, planStop: 3723.00, planTarget: 5177.0, setups: ["HVC_RECLAIM"],
};
const OPTS = { capital: 150000, riskPct: 2, maxExpPct: 25, regime: "CHOP" };

// ─────────────────────────────────────────────────────────────────────────────
console.log("=== (a) REFEX — UNVERIFIED, standard, signal-day high/low plan ===");
{
  const lv = computeLevels(REFEX, OPTS);
  check("(a) computeLevels(row) returns a plan for a row with planPivot/planStop", !!lv,
    lv ? "" : "got " + JSON.stringify(lv));
  if (lv) {
    check("(a) pivot == 297.00 (planPivot, not the 299.5 published base box)", near(lv.pivot, 297.00), `pivot=${lv.pivot}`);
    check("(a) stop == 278.65 (planStop = signal-day low)", near(lv.stop, 278.65), `stop=${lv.stop}`);
    check("(a) target == 371.4 (structural planTarget, NOT pivot + 2.5×risk = 342.9)", near(lv.target, 371.4), `target=${lv.target}`);
    check("(a) riskPerShare == 18.35 (pivot − stop)", near(lv.riskPerShare, 18.35), `riskPerShare=${lv.riskPerShare}`);
    check("(a) stopPct == 6.18 (18.35 / 297 × 100)", near(lv.stopPct, 6.18, 0.005), `stopPct=${r2(lv.stopPct)}`);
    check("(a) stopAdr == 1.99 (((297−278.65)/297×100)/3.11)", near(lv.stopAdr, 1.99, 0.005), `stopAdr=${r2(lv.stopAdr)}`);
    // distPct: + means price must RISE. Below the trigger the move is measured
    // against the price you would act from (293.20): 3.80/293.20 = +1.2960 → +1.30
    // (the guide's number). CENTUM (price already past) is measured against the
    // pivot — see fixture (b), which is exact only on that base.
    check("(a) distPct == +1.30 and the sign says price must RISE", lv.distPct > 0 && near(lv.distPct, 1.30, 0.005),
      `distPct=${r2(lv.distPct)} (independent: 3.80/293.20×100=${r2((297 - 293.2) / 293.2 * 100)})`);
    check("(a) distAdr == 0.42 and positive (below trigger)", lv.distAdr > 0 && near(lv.distAdr, 1.2960 / 3.11, 0.005),
      `distAdr=${r2(lv.distAdr)}`);
    check("(a) entryState == 'at' (price 0.41 ADR below the trigger)", lv.entryState === "at", `entryState=${lv.entryState}`);
    check("(a) entryPrice == pivot when 'at'", near(lv.entryPrice, 297.00), `entryPrice=${lv.entryPrice}`);
    check("(a) shares == 126 — risk alone allows floor(3000/18.35)=163, the 25% exposure cap binds at floor(37500/297)=126",
      lv.shares === 126, `shares=${lv.shares} (independent: risk ${Math.floor(3000 / 18.35)}, exposure ${Math.floor(37500 / 297)})`);
    check("(a) binding == 'exposure'", lv.binding === "exposure", `binding=${lv.binding}`);
    check("(a) capital == 150000 and riskRupees == shares × riskPerShare = 2312.10",
      near(lv.capital, 150000) && near(lv.riskRupees, 126 * 18.35, 0.01), `riskRupees=${r2(lv.riskRupees)}`);
    check("(a) rr == (371.4−297)/(297−278.65) = 4.05", near(lv.rr, (371.4 - 297) / 18.35, 0.005), `rr=${r2(lv.rr)}`);
    check("(a) stopBand == 'normal' (1.99 ADR ≤ 2.5)", lv.stopBand === "normal", `stopBand=${lv.stopBand}`);
    check("(a) family/pattern come from the row", lv.family === "UNVERIFIED" && lv.pattern === REFEX.patternName,
      `family=${lv.family} pattern=${lv.pattern}`);
  }
}

console.log("\n=== (b) CENTUM — price already above the pivot (re-plan) ===");
{
  const chase = computeLevels(Object.assign({}, CENTUM, { rvol20: 2.9 }), OPTS);
  const ext = computeLevels(CENTUM, OPTS); // rvol20 3.05 ≥ 3 widens every band by +0.5
  check("(b) distPct == −6.50 (price already above; independent: −289.20/4450×100 = −6.4989)",
    chase && near(chase.distPct, -6.50, 0.005), `distPct=${chase ? r2(chase.distPct) : chase}`);
  check("(b) distAdr == 1.65 past the pivot (independent: 6.4989/3.94 = 1.6495)",
    chase && near(Math.abs(chase.distAdr), 1.65, 0.005), `distAdr=${chase ? r2(chase.distAdr) : chase}`);
  check("(b) rvol20 < 3 → entryState 'chase' (1.6495 past > extended 1.5)", chase && chase.entryState === "chase",
    `entryState=${chase && chase.entryState}`);
  check("(b) rvol20 ≥ 3 → entryState 'extended' (extended band 1.5+0.5)", ext && ext.entryState === "extended",
    `entryState=${ext && ext.entryState}`);
  check("(b) entryPrice == current px when extended/chase (re-plan from market)",
    chase && near(chase.entryPrice, 4739.20) && ext && near(ext.entryPrice, 4739.20),
    `entryPrice=${chase && chase.entryPrice}`);
  check("(b) the re-planned risk is the CURRENT price to the structural stop (4739.20−3723 = 1016.20)",
    chase && near(chase.riskPerShare, 1016.20, 0.01), `riskPerShare=${chase && r2(chase.riskPerShare)}`);
  check("(b) the stop band follows the ENTRY actually planned (M1: 1016.20/4739.20×100/3.94 = 5.44 ADR → 'wide', graded not hidden)",
    chase && chase.stopBand === "wide" && near(chase.stopAdr, 5.4422, 0.005), `stopBand=${chase && chase.stopBand} stopAdr=${chase && r2(chase.stopAdr)}`);
  check("(b) BULL widens by +0.5 → 2.9 rvol + BULL: 1.6495 ≤ extended 2.0 → 'extended'",
    (() => { const b = computeLevels(Object.assign({}, CENTUM, { rvol20: 2.9 }), Object.assign({}, OPTS, { regime: "BULL" })); return b && b.entryState === "extended"; })());
  check("(b) BEAR narrows by −0.5 → chase band 2.5 → 1.6495 still 'chase'",
    (() => { const b = computeLevels(Object.assign({}, CENTUM, { rvol20: 2.9 }), Object.assign({}, OPTS, { regime: "BEAR" })); return b && b.entryState === "chase"; })());
}

console.log("\n=== (c) wide stop — graded, sized down, never hidden ===");
{
  const WIDE = { s: "WIDE", px: 100, adr20: 4, rvol20: 1.0, listedSessions: 253,
    planFamily: "BASE_ON_BASE", patternName: "base on base", planPivot: 100, planStop: 80, planTarget: 130 };
  const lv = computeLevels(WIDE, OPTS);
  check("(c) stopAdr == 5.0 (((100−80)/100×100)/4)", lv && near(lv.stopAdr, 5.0), `stopAdr=${lv && lv.stopAdr}`);
  check("(c) stopBand == 'wide' for a standard, non-IPO row — the band grades, it does not refuse",
    lv && lv.stopBand === "wide", `stopBand=${lv && lv.stopBand}`);
  check("(c) the guide's wide-band edge is flagged, not blocked (5.0 ADR > the 4 ADR edge)",
    lv && lv.flags.includes("wide-stop") && lv.flags.includes("stop-over-band"), `flags=${lv && JSON.stringify(lv.flags)}`);
  check("(c) the ✓ 'sized to risk' line is ABSENT — copy is the caution tone",
    lv && bandCopy(lv).tone === "caution" && !/sized to risk/.test(bandCopy(lv).text),
    lv ? JSON.stringify(bandCopy(lv)) : "no plan");
  check("(c) shares shrink to keep rupee risk at budget (risk 20/share → floor(3000/20)=150, exposure floor(37500/100)=375)",
    lv && lv.shares === 150 && lv.binding === "risk", `shares=${lv && lv.shares} binding=${lv && lv.binding}`);
  check("(c) IPO row gets the wider band: same 5.0 ADR is still 'wide' against the 5 ADR IPO edge, no 'stop-over-band'",
    (() => { const ipo = computeLevels(Object.assign({}, WIDE, { listedSessions: 20 }), OPTS);
      return ipo && ipo.stopBand === "wide" && !ipo.flags.includes("stop-over-band"); })());
}

console.log("\n=== (d) refuse — stop 30% of price is over the 25% ceiling ===");
{
  const REF = { s: "REF", px: 100, rvol20: 1.0, listedSessions: 253,
    planFamily: "MA_PULLBACK", patternName: "MA pullback", planPivot: 100, planStop: 70, planTarget: 140 };
  const lv = computeLevels(REF, OPTS);
  check("(d) stopPct == 30 > 25 → stopBand 'refuse'", lv && near(lv.stopPct, 30) && lv.stopBand === "refuse",
    `stopPct=${lv && lv.stopPct} stopBand=${lv && lv.stopBand}`);
  check("(d) the refusal carries its own reason (stop over the 25% ceiling)",
    lv && lv.flags.includes("refuse-stop-too-wide")
      && /25/.test(refusalReason(lv)), lv ? refusalReason(lv) : "no plan");
  check("(d) the refusal copy replaces the ✓ line (tone 'refuse', no 'sized to risk')",
    lv && bandCopy(lv).tone === "refuse" && !/sized to risk/.test(bandCopy(lv).text));
  check("(d) stopAdr is null without adr20 — never a fabricated ADR unit",
    lv && lv.stopAdr === null, `stopAdr=${lv && lv.stopAdr}`);
}

console.log("\n=== (e) young IPO — IPO bands, not the base bands ===");
{
  const adr = 5, pastAdr = 2.2;
  const IPO = { s: "YIPO", px: 100 * (1 + (pastAdr * adr) / 100), adr20: adr, rvol20: 2.0, listedSessions: 20,
    planFamily: "IPO", patternName: "IPO base breakout", planPivot: 100, planStop: 90, planTarget: 120 };
  const lv = computeLevels(IPO, OPTS);
  check("(e) the fixture really is 2.2 ADR past the pivot (independent)",
    lv && near(Math.abs(lv.distAdr), 2.2, 0.005), `distAdr=${lv && r2(lv.distAdr)}`);
  check("(e) listedSessions 20 ≤ 90 → IPO bands: 2.2 past ≤ extended 2.5 → 'extended', never 'chase'",
    lv && lv.entryState === "extended", `entryState=${lv && lv.entryState}`);
  check("(e) same row listed 253 sessions → base bands → 2.2 > 1.5 → 'chase' (the IPO bands really differ)",
    (() => { const old = computeLevels(Object.assign({}, IPO, { listedSessions: 253 }), OPTS);
      return old && old.entryState === "chase"; })());
  check("(e) rvol20 ≥ 3 keeps it 'extended' (extended 2.5+0.5)", (() => {
    const hot = computeLevels(Object.assign({}, IPO, { rvol20: 3.4 }), OPTS);
    return hot && hot.entryState === "extended"; })());
  check("(e) the IPO listing age is flagged on the plan", lv && lv.flags.includes("ipo"), lv && JSON.stringify(lv.flags));
}

console.log("\n=== shape, refusals, bands and one-implementation rules ===");
{
  const lv = computeLevels(REFEX, OPTS);
  const keys = lv ? Object.keys(lv).sort() : [];
  check("return shape == the guide §2.2 key set, exactly", JSON.stringify(keys) === JSON.stringify([...SHAPE].sort()),
    `got ${JSON.stringify(keys)}`);

  const noPlan = computeLevels({ s: "X", px: 10, adr20: 3, setups: ["ACCUM_IN_BASE"], planFamily: null, planPivot: null, planStop: null }, OPTS);
  check("a row with no plan returns null (never a fabricated level)", noPlan === null, `got ${JSON.stringify(noPlan)}`);
  check("no plan → the copy helper says why, it does not certify", bandCopy(noPlan).tone === "unknown");

  // legacy/manual plan object (S4 calculator, workspace custom entry) still works
  const manual = computeLevels({ pivot: 100, stop: 95, capital: 150000, riskPct: 2, maxExpPct: 100 });
  check("legacy {pivot,stop} plan objects still size (S4 calculator / workspace custom entry)",
    manual && manual.shares === 600 && manual.binding === "risk", `shares=${manual && manual.shares} binding=${manual && manual.binding}`);
  check("legacy plan with no px: entryState 'at', distPct null (no observation, no default 0)",
    manual && manual.entryState === "at" && manual.distPct === null, `entryState=${manual && manual.entryState} distPct=${manual && manual.distPct}`);

  // aggressive profile: +0.5 on every entry band, +1 ADR on the stop bands
  const agg = computeLevels(Object.assign({}, CENTUM, { rvol20: 2.9 }), Object.assign({}, OPTS, { riskProfile: "aggressive" }));
  check("aggressive: +0.5 on entry bands → 1.6495 past with extended 1.5+0.5 → 'extended'", agg && agg.entryState === "extended",
    `entryState=${agg && agg.entryState}`);
  const aggWide = computeLevels({ s: "W", px: 100, adr20: 4, rvol20: 1, listedSessions: 253, planFamily: "BASE_ON_BASE", planPivot: 100, planStop: 80 },
    Object.assign({}, OPTS, { riskProfile: "aggressive" }));
  check("aggressive: +1 ADR on the stop bands → 5.0 ADR is inside the normal band (2.5+1 = 3.5 → wide; 5.0 ≤ 4+1 = 5)",
    aggWide && aggWide.stopBand === "wide" && !aggWide.flags.includes("stop-over-band"),
    `stopBand=${aggWide && aggWide.stopBand} flags=${aggWide && JSON.stringify(aggWide.flags)}`);

  // refusal: no size fits the risk budget (₹100 budget ÷ ₹200 risk/share = 0 sh,
  // stop width 20% stays under the 25% ceiling so the size is what refuses it)
  const tiny = computeLevels({ s: "T", px: 1000, adr20: 3, rvol20: 1, listedSessions: 253, planFamily: "BASE_ON_BASE", planPivot: 1000, planStop: 800 },
    { capital: 10000, riskPct: 1, maxExpPct: 25, regime: "CHOP" });
  check("refuse: risk budget buys 0 shares (100 ÷ 200 risk/share) → 'refuse' + 'refuse-no-size'",
    tiny && tiny.shares === 0 && tiny.stopBand === "refuse" && tiny.flags.includes("refuse-no-size"),
    `shares=${tiny && tiny.shares} flags=${tiny && JSON.stringify(tiny.flags)}`);
  check("refuse: binding says the size, not the stop, is the problem", tiny && tiny.binding === "viability", `binding=${tiny && tiny.binding}`);

  // refusal: cost-viability floor
  const small = computeLevels({ s: "S", px: 100, adr20: 5, rvol20: 1, listedSessions: 253, planFamily: "BASE_ON_BASE", planPivot: 100, planStop: 90 },
    { capital: 20000, riskPct: 2, maxExpPct: 25, regime: "CHOP" });
  check("refuse: a ₹4,000 position fails the cost-viability floor (40 sh × ₹100 < ₹5,000) → 'refuse-cost-viability'",
    small && small.shares === 40 && small.stopBand === "refuse" && small.flags.includes("refuse-cost-viability"),
    `shares=${small && small.shares} flags=${small && JSON.stringify(small.flags)}`);

  // management line (guide §2.3): breakeven at +1R, then 10 EMA or higher lows
  const mgmtC = mgmtLine(lv);
  const mgmtR = mgmtLine(computeLevels(Object.assign({}, REFEX, { planFamily: "UNDERCUT_RALLY" }), OPTS));
  check("management: breakeven at +1R, continuation family → trail the 10-day exponential moving average",
    /breakeven/.test(mgmtC) && /10-day exponential moving average \(EMA\)/.test(mgmtC) && /\+1R/.test(mgmtC), mgmtC);
  check("management: reversal family (UNDERCUT_RALLY) → trail the higher lows",
    /trail below each higher low/.test(mgmtR) && !/10-day exponential moving average/.test(mgmtR), mgmtR);
  check("management: the +1R level is entryPrice + riskPerShare (297.00 + 18.35 = 315.35)",
    /315\.3|315\.4/.test(mgmtC), mgmtC);
  check("management: no dead 'upper ADR band' text anywhere", !/upper ADR band/i.test(mgmtC) && !/upper ADR band/i.test(mgmtR));

  // source hygiene — one implementation per formula (guide §0.4 rule 5)
  const app = fs.readFileSync(path.join(REPO, "ui/js/app.js"), "utf8");
  const chart = fs.readFileSync(path.join(REPO, "ui/js/chart_tv.js"), "utf8");
  const ind = fs.readFileSync(path.join(REPO, "ui/js/indicators.js"), "utf8");
  check("chart_tv.js no longer hand-copies the plan formula (no 'pivot + 2.5 * risk')",
    !/pivot \+ 2\.5 \* risk/.test(chart) && !/pivot \+ 2\.5 \* risk/.test(app) && !/pivot \+ 2\.5 \* risk/.test(LEVELS_SRC));
  check("chart_tv.js calls computeLevels for its plan lines", /computeLevels/.test(chart));
  check("app.js: no 'upper ADR band' text left", !/upper ADR band/.test(app) && !/upper ADR band/.test(LEVELS_SRC));
  check("indicators.js: calculateAdrBand deleted", !/calculateAdrBand/.test(ind));
  check("indicators.js: a missing close is null, never 0 (no '|| 0' on the close)",
    !/Number\(item\[3\]\) \|\| 0/.test(ind) && !/Number\(item\[3\]\)\s*\|\|\s*0/.test(ind));
}

// ─────────────────────────────────────────────────────────────────────────────
// Addendum fixtures (plan P1-01/P1-06; design/BUILD_GUIDE_V1_ADDENDUM §2, §5-B2)
// §1.4: fixtures come from LIVE rows (market_map_2026-09-22 payload). The
// addendum's table rounds them (adr20 4.4 / 4.3, HAVISHA "ADTV ₹13L-ish"); the
// live payload values are used here (DMCC adr20 4.38 adtvCr 1.34, BLUESTONE 4.29
// 50.65, HAVISHA 7.24 adtvCr 0.00 — ADTV shows ₹0L) and every expectation is
// derived independently below.
// ─────────────────────────────────────────────────────────────────────────────
console.log("\n=== addendum fixtures (live rows: DMCC / BLUESTONE / HAVISHA) ===");
{
  const lvOpts = { capital: 150000, riskPct: 2, maxExpPct: 25, regime: "CHOP" };
  const lv = (r) => computeLevels(r, lvOpts);
  // rvol20 is deliberately NOT carried: at BLUESTONE's live rvol 5.15 the +0.5
  // entry shift widens 'at' to 1.0 ADR and 0.68 ADR past the pivot reads 'at'
  // (entryPrice back at the pivot), while the addendum's §2 table pins the
  // entry-re-planned numbers (state extended). The shift has its own fixtures
  // ((b) CENTUM rvol≥3, (e), aggressive); these rows pin M1/M2/M3 at the base
  // bands, exactly as the addendum's table states them.
  const DMCC = { s: "DMCC", px: 290.65, adr20: 4.38, adtvCr: 1.34, listedSessions: 253,
    planFamily: "MA_PULLBACK", planPivot: 270.10, planStop: 256.90, planTarget: 326.0, patternName: "MA pullback" };
  const BLUESTONE = { s: "BLUESTONE", px: 930.40, adr20: 4.29, adtvCr: 50.65, listedSessions: 253,
    planFamily: "BASE_ON_BASE", planPivot: 904.0, planStop: 798.2, planTarget: 911.0, patternName: "base on base" };
  const HAVISHA = { s: "HAVISHA", px: 1.36, adr20: 7.24, adtvCr: 0.0, listedSessions: 253,
    planFamily: "SQUEEZE", planPivot: 1.39, planStop: 1.25, planTarget: 1.64, patternName: "volatility squeeze" };

  // M1 — DMCC is 'chase' (7.61/4.38 = 1.74 ADR past), so the plan is re-planned
  // from ₹290.65: stopPct = 33.75/290.65×100 = 11.61 (was 7.21 off the pivot),
  // stopAdr = 11.6119/4.38 = 2.65 (was "1.1 ADR normal"), band → wide.
  check("M1 DMCC stopPct is entry-based (33.75/290.65×100 = 11.61, not the pivot's 7.21)",
    lv(DMCC) && near(lv(DMCC).stopPct, 11.61, 0.05), lv(DMCC) ? `stopPct=${r2(lv(DMCC).stopPct)}` : "no plan");
  check("M1 DMCC stopAdr 2.64 + wide band (entry-based; shares 88 · riskRupees 2970 unchanged)",
    lv(DMCC) && near(lv(DMCC).stopAdr, 2.64, 0.05) && lv(DMCC).stopBand === "wide",
    lv(DMCC) ? `stopAdr=${r2(lv(DMCC).stopAdr)} band=${lv(DMCC).stopBand} shares=${lv(DMCC).shares} risk=${r2(lv(DMCC).riskRupees)}` : "no plan");
  // BLUESTONE is 'extended' → entryPrice ₹930.40: 132.2/930.40×100 = 14.21.
  check("M1 BLUESTONE stopPct 14.21 wide (132.2/930.40×100 = 14.21; band 14.2090/4.29 = 3.31 ADR)",
    lv(BLUESTONE) && near(lv(BLUESTONE).stopPct, 14.21, 0.05) && lv(BLUESTONE).stopBand === "wide",
    lv(BLUESTONE) ? `stopPct=${r2(lv(BLUESTONE).stopPct)} band=${lv(BLUESTONE).stopBand}` : "no plan");

  // M2 — stop room is entry→stop in ADR units, the SAME number as stopAdr, and
  // can never be negative (the old meter filled from the signed price→trigger
  // distance and printed "stop room −1.7 ADR").
  check("M2 stopRoomAdr = M1 stopAdr and never negative (DMCC 2.6 ADR roomy)",
    lv(DMCC) && lv(DMCC).stopRoomAdr >= 0 && Math.abs(lv(DMCC).stopRoomAdr - lv(DMCC).stopAdr) < 1e-9,
    lv(DMCC) ? `stopRoomAdr=${r2(lv(DMCC).stopRoomAdr)} stopAdr=${r2(lv(DMCC).stopAdr)}` : "no plan");

  // M3 — liquidity caps the size. HAVISHA's live adtvCr is 0.00 (ADTV shows ₹0L):
  // the row must refuse with the turnover reason instead of sizing 21,428 sh.
  check("M3 HAVISHA refused as illiquid (no 20-day turnover — cannot size)",
    lv(HAVISHA) && lv(HAVISHA).stopBand === "refuse" && /20-day traded value is missing/.test(lv(HAVISHA).refuseReason || ""),
    lv(HAVISHA) ? `band=${lv(HAVISHA).stopBand} reason=${lv(HAVISHA).refuseReason}` : "no plan");
  check("M3 liquidity cap respected (shares × entryPrice ≤ liqCapRs)",
    lv(DMCC) && lv(DMCC).shares * lv(DMCC).entryPrice <= lv(DMCC).liqCapRs,
    lv(DMCC) ? `${lv(DMCC).shares} × ${lv(DMCC).entryPrice} = ${r2(lv(DMCC).shares * lv(DMCC).entryPrice)} ≤ liqCapRs ${lv(DMCC).liqCapRs}` : "no plan");

  // M5 — distances are stated in words; −4.9 (price above the trigger) must
  // render "4.9% above trigger", never "−4.9% past trigger".
  const distWords = (v) => (typeof global.window.planDistanceWords === "function" ? global.window.planDistanceWords(v) : "missing");
  check('M5 words: distPct −4.9 → "4.9% above trigger", +2.1 → "2.1% below trigger"',
    distWords({ distPct: -4.9 }) === "4.9% above trigger" && distWords({ distPct: 2.1 }) === "2.1% below trigger",
    `${distWords({ distPct: -4.9 })} / ${distWords({ distPct: 2.1 })}`);
}

console.log("\n=== P3-61 / P3-84 / P3-85 acceptance (addendum §2.3-§2.5, owner review) ===");
{
  const tState = (lv) => (typeof global.window.planTargetState === "function" ? global.window.planTargetState(lv) : null);
  const tLine = (lv) => (typeof global.window.planTargetLine === "function" ? global.window.planTargetLine(lv) : "");
  const buy = (row, lv) => (typeof global.window.planBuyLevel === "function" ? global.window.planBuyLevel(row, lv) : null);
  const ladderLine = (lv) => (typeof global.window.planLadderLine === "function" ? global.window.planLadderLine(lv) : "");

  // ── P3-84 · a target at or behind TONIGHT'S CLOSE is passed, whatever the
  // entryPrice is (the WELINV case: entryPrice is the re-arm pivot, ₹2,230.70,
  // BELOW the close — the old reader printed 2.57R on a ₹2,340.60 target).
  const WELINV = computeLevels({ s: "WELINV", px: 2408.90, adr20: 2.33, rvol20: 0.56, listedSessions: 253,
    planFamily: "EP", planPivot: 2230.70, planStop: 2187.90, planTarget: 2340.60 }, OPTS);
  check("P3-84 WELINV: the target (2340.60) is behind the close (2408.90) → state 'passed', rr withheld",
    WELINV && tState(WELINV) && tState(WELINV).state === "passed" && tState(WELINV).rr === null,
    WELINV ? JSON.stringify({ state: tState(WELINV).state, rr: tState(WELINV).rr, entry: WELINV.entryPrice, px: WELINV.px }) : "no plan");
  check("P3-84 WELINV: plain-language reward-to-risk label retains R:R abbreviation",
    /target already passed; reward-to-risk \(R:R\) unavailable/.test(tLine(WELINV)), tLine(WELINV));
  const BLUESTONE2 = computeLevels({ s: "BLUESTONE", px: 930.40, adr20: 4.29, rvol20: 5.15, listedSessions: 253,
    planFamily: "BASE_ON_BASE", planPivot: 904.0, planStop: 798.2, planTarget: 911.0 }, OPTS);
  check("P3-84 BLUESTONE: target 911.00 behind the close 930.40 → 'passed' (the drawer's own fixture)",
    BLUESTONE2 && tState(BLUESTONE2).state === "passed", BLUESTONE2 ? JSON.stringify(tState(BLUESTONE2)) : "no plan");
  const EQ = computeLevels({ s: "EQ", px: 100, adr20: 4, rvol20: 1, listedSessions: 253,
    planFamily: "BASE_ON_BASE", planPivot: 96, planStop: 90, planTarget: 100 }, OPTS);
  check("P3-84 boundary: target == close → passed (a level at the close cannot be reached by the plan as drawn)",
    EQ && tState(EQ).state === "passed", EQ ? JSON.stringify(tState(EQ)) : "no plan");
  const LIVE = computeLevels({ s: "LIVE", px: 100, adr20: 4, rvol20: 1, listedSessions: 253,
    planFamily: "BASE_ON_BASE", planPivot: 96, planStop: 90, planTarget: 100.01 }, OPTS);
  check("P3-84 boundary: a target just above the close stays live with its ratio",
    LIVE && tState(LIVE).state === "live" && tState(LIVE).rr > 0, LIVE ? JSON.stringify(tState(LIVE)) : "no plan");

  // ── P3-85 · the published buy level never sits at or below the close
  const TRIG = computeLevels({ s: "TRIG", px: 95, adr20: 4, rvol20: 1, listedSessions: 253,
    planFamily: "BASE_ON_BASE", planPivot: 100, planStop: 90, planTarget: 120 }, OPTS);
  const bTrig = buy({ s: "TRIG", px: 95, baseHi: 100 }, TRIG);
  check("P3-85 un-crossed: the published level is the trigger itself (100 > 95)",
    bTrig && bTrig.kind === "trigger" && bTrig.level === 100 && bTrig.level > 95, JSON.stringify(bTrig));
  const CROSS = computeLevels({ s: "CROSS", px: 104, adr20: 4, rvol20: 1, listedSessions: 253,
    planFamily: "BASE_ON_BASE", planPivot: 100, planStop: 90, planTarget: 130 }, OPTS);
  const bRe = buy({ s: "CROSS", px: 104, baseHi: 106.5 }, CROSS);
  check("P3-85 crossed: the row's own base high (106.5) becomes the un-crossed re-arm level",
    bRe && bRe.kind === "re-arm" && bRe.level === 106.5 && /trigger crossed today — re-arms above ₹106.5/.test(bRe.text), JSON.stringify(bRe));
  const bNo = buy({ s: "CROSS", px: 104, baseHi: 100 }, CROSS);
  check("P3-85 crossed with a crossed base high: no level is published (never a level <= the close)",
    bNo && bNo.level === null && /trigger crossed today/.test(bNo.text), JSON.stringify(bNo));
  const bDay = buy({ s: "CROSS", px: 104, baseHi: 100, candles: [[100, 105, 99, 104, 1], [100, 106, 99, 104, 1]] }, CROSS);
  check("P3-85 crossed with a crossed base high: today's high (106) is the re-arm fallback (the FZ rule)",
    bDay && bDay.kind === "re-arm" && bDay.level === 106, JSON.stringify(bDay));
  let anyViolation = 0;
  [["TRIG", { s: "TRIG", px: 95, baseHi: 100 }, TRIG], ["CROSS", { s: "CROSS", px: 104, baseHi: 106.5 }, CROSS],
   ["CROSS-no", { s: "CROSS", px: 104, baseHi: 100 }, CROSS], ["WELINV", { s: "WELINV", px: 2408.90, baseHi: 2367.10 }, WELINV]].forEach(([nm, row, lv]) => {
    const b = buy(row, lv);
    if (b && b.level !== null && b.level <= row.px) anyViolation += 1;
  });
  check("P3-85 invariant: no published buy level at or below the close across the fixtures", anyViolation === 0);

  // ── P3-61 · the ladder's readers (minRR table, the ladder line, the source word)
  check("P3-61 minRR is read from RISK_PROFILES (1.5 standard / 2.0 aggressive)",
    global.window.RISK_PROFILES && global.window.RISK_PROFILES.standard.minRR === 1.5 && global.window.RISK_PROFILES.aggressive.minRR === 2.0,
    JSON.stringify(global.window.RISK_PROFILES && { s: global.window.RISK_PROFILES.standard.minRR, a: global.window.RISK_PROFILES.aggressive.minRR }));
  const builderSrc = fs.readFileSync(path.join(REPO, "build_theme_matrix.py"), "utf8");
  const mMinRR = /MIN_RR = \{\s*"standard":\s*([0-9.]+),\s*"aggressive":\s*([0-9.]+)\s*\}/.exec(builderSrc);
  check("P3-61 the builder's MIN_RR table agrees with RISK_PROFILES (never hardcoded twice)",
    !!mMinRR && Number(mMinRR[1]) === 1.5 && Number(mMinRR[2]) === 2.0, mMinRR ? mMinRR[0] : "not found");
  check("P3-61 the builder's ladder skips the degenerate measured move (pivot==baseHi && stop==baseLo)",
    /degenerate = \(abs\(bh - pv\) < 1e-9 and abs\(bl - st\) < 1e-9\)/.test(builderSrc), "target_ladder's degenerate guard");
  const LAD = computeLevels({ s: "LAD", px: 300, adr20: 4, rvol20: 1, listedSessions: 253, targetSource: "swing-high",
    planFamily: "BASE_ON_BASE", planPivot: 300, planStop: 280, planTarget: 340, overheadR: 1.2, rrShortfall: false }, OPTS);
  check("P3-61 the R-ladder line: 1R/2R/3R from entry+stop, plus the first overhead in R",
    /^1R ₹320  2R ₹340  3R ₹360    first overhead ₹324 \(1\.2R\)$/.test(ladderLine(LAD)), ladderLine(LAD));
  check("P3-61 the ladder line states the reason when overheadR is absent (no bare blank)",
    /first overhead — not computed in this payload/.test(ladderLine(Object.assign({}, LAD, { overheadR: null }))),
    ladderLine(Object.assign({}, LAD, { overheadR: null })));
  check("P3-61 the target line names its source and reward-to-risk value",
    /₹340\.00 \(prior swing high\) \(reward-to-risk \(R:R\) 2\.0\)/.test(tLine(LAD)), tLine(LAD));
  check("P3-61 a null target with the no-overhead flag reads its named absence",
    /no target — no overhead level found above the entry/.test(tLine(Object.assign({}, LAD, { target: null, targetFlag: "no-overhead" }))),
    tLine(Object.assign({}, LAD, { target: null, targetFlag: "no-overhead" })));
  check("P3-61 rrShortfall is carried through computeLevels (a flag, never a gate)",
    LAD && LAD.rrShortfall === false && computeLevels(Object.assign({}, { s: "T2", px: 300, adr20: 4, rvol20: 1, listedSessions: 253, planFamily: "BASE_ON_BASE", planPivot: 300, planStop: 280, planTarget: 320, rrShortfall: true }), OPTS).rrShortfall === true);
}

// ─────────────────────────────────────────────────────────────────────────────
// F1 — 'below' is more than half a normal day under the pivot (handoff 2026-09-23).
// TATAINVEST live 09-22: px 682.25, pivot 750.50, adr20 3.0.
// pastAdr = (682.25 − 750.50) / 750.50 × 100 / 3.0 = −3.0313 → 'below'.
// distPct = (750.50 − 682.25) / 682.25 × 100 = +10.0037 → sentence +10.0%.
// The −0.50 edge is exact: pivot 100, adr 2, px 99 → (99−100)/100×100/2 = −0.50.
// px 98.98 → −0.51. The cutoff does not move when the regime shifts the 'at' band.
// ─────────────────────────────────────────────────────────────────────────────
console.log("=== F1 below — price still has to rise ===");
{
  const TATA = {
    s: "TATAINVEST", px: 682.25, adr20: 3.0, rvol20: 1.2, listedSessions: 400,
    planFamily: "BASE_ON_BASE", patternName: "base on base",
    planPivot: 750.50, planStop: 700.00, planTarget: 800, setups: ["BASE_ON_BASE"],
  };
  const lv = computeLevels(TATA, OPTS);
  const past = (682.25 - 750.50) / 750.50 * 100 / 3.0;
  check("F1 TATAINVEST pastAdr == -3.03", lv && near(lv.pastAdr, past, 1e-9) && near(lv.pastAdr, -3.0313, 0.0001),
    `pastAdr=${lv && lv.pastAdr} hand=${past}`);
  check("F1 TATAINVEST entryState == 'below'", lv && lv.entryState === "below", `entryState=${lv && lv.entryState}`);
  check("F1 TATAINVEST entryPrice stays the pivot", lv && near(lv.entryPrice, 750.50), `entryPrice=${lv && lv.entryPrice}`);
  const bucketOf = global.window.planTradeBucket;
  check("F1 TATAINVEST bucket is ALMOST", typeof bucketOf === "function" && bucketOf(lv.entryState) === "almost",
    typeof bucketOf === "function" ? bucketOf(lv.entryState) : "missing");
  check("F1 edge pastAdr -0.50 is 'at'", (() => {
    const e = computeLevels(Object.assign({}, TATA, { s: "EDGE50", px: 99, adr20: 2, planPivot: 100, planStop: 90, planTarget: 120 }), OPTS);
    return e && near(e.pastAdr, -0.5, 1e-12) && e.entryState === "at" && bucketOf(e.entryState) === "ready";
  })());
  check("F1 edge pastAdr -0.51 is 'below'", (() => {
    const e = computeLevels(Object.assign({}, TATA, { s: "EDGE51", px: 98.98, adr20: 2, planPivot: 100, planStop: 90, planTarget: 120 }), OPTS);
    return e && e.pastAdr < -0.5 && near(e.pastAdr, -0.51, 1e-9) && e.entryState === "below";
  })());
  let sentence = "";
  try {
    const cardSrc = fs.readFileSync(path.join(REPO, "ui/js/card.js"), "utf8");
    eval(cardSrc);
    const sent = global.window.SatMapsPartA.sentence(TATA, lv, "almost", false);
    sentence = sent && sent.text;
  } catch (err) {
    sentence = "LOAD " + err.message;
  }
  check("F1 TATAINVEST sentence is Needs +10.0% to ₹750.50",
    sentence === "Needs +10.0% to ₹750.50", sentence);
}

console.log("=== entry styles E1 E2 E3 ===");
{
  const base = { s: "STYLE", px: 99, adr20: 3.0, rvol20: 1, listedSessions: 400, planFamily: "BASE_ON_BASE", planPivot: 100, planStop: 94, planTarget: 130 };
  const e1 = computeLevels(base, Object.assign({}, OPTS, { entryStyle: "E1" }));
  const e2 = computeLevels(base, Object.assign({}, OPTS, { entryStyle: "E2" }));
  const e3 = computeLevels(base, Object.assign({}, OPTS, { entryStyle: "E3" }));
  // E1: risk 6, shares min(floor(3000/6)=500, floor(37500/100)=375) = 375, rupees 2250
  check("E1 entry 100 shares 375 risk 2250", e1 && near(e1.entryPrice, 100) && near(e1.riskPerShare, 6) && e1.shares === 375 && near(e1.riskRupees, 2250),
    `px=${e1 && e1.entryPrice} sh=${e1 && e1.shares} r=${e1 && e1.riskRupees}`);
  // E2: entry 101.50, risk 7.50, min(floor(3000/7.5)=400, floor(37500/101.5)=369) = 369, rupees 2767.50
  check("E2 entry 101.50 shares 369 risk 2767.50", e2 && near(e2.entryPrice, 101.5) && near(e2.riskPerShare, 7.5) && e2.shares === 369 && near(e2.riskRupees, 2767.5),
    `px=${e2 && e2.entryPrice} sh=${e2 && e2.shares} r=${e2 && e2.riskRupees}`);
  check("E3 matches E1", e3 && near(e3.entryPrice, 100) && e3.shares === 375 && near(e3.riskRupees, 2250));
  // V1-C CHANGE (2026-10-07, amateur-comprehension pass): "retest buy price" was
  // trader shorthand repeated twice in one middle-dot chain. The note now states the
  // same three facts in sentences: the level, the condition, and that it is a limit
  // order. The E3 code is still carried, as "Plan style E3". Expectation updated only.
  check("E3 note states the buy level, the condition and the limit order in plain words",
    /Buy level/.test(e3.styleNote || "") && /comes back down to/.test(e3.styleNote || "") &&
    /limit order/.test(e3.styleNote || "") && /E3/.test(e3.styleNote || ""), e3.styleNote);
  check("unset style leaves entryStyle null", computeLevels(base, OPTS).entryStyle === null);
}

console.log("");
if (FAILURES.length) {
  console.log(`RECEIPT: ${CHECKS - FAILURES.length} passed, ${FAILURES.length} failed`);
  for (const f of FAILURES) console.log(`  - FAILED: ${f}`);
  process.exit(1);
}
console.log(`RECEIPT: ${CHECKS} passed, 0 failed`);
