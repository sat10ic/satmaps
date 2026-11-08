#!/usr/bin/env node
/* tools/test_chart_annot.cjs — C7 proof (design/DESIGN_UPLIFT_V1_2026-09-23.md C7,
 * plan task P3-60 step 5 + addendum C1).
 *
 * What it proves, with NO browser and NO artifact payload:
 *   A. the seven C7.2 rules, re-verified on 5 fixture rows (ENGINERSIN, DMCC,
 *      REFEX + 2 synthetic: one breakout, one outside day). Every callout the
 *      engine returns is checked against an INDEPENDENT implementation of the
 *      doc's table (written here, from the text), and against a hand-derived
 *      expected set. Threshold: 100%.
 *   B. density: <= 1 callout per 5 bars, <= 8 per chart (most recent 8), the
 *      priority order, and the dropped-signal count the footnote reports.
 *   C. null rmvR bars produce NO tight callout (100%).
 *   D. the lane maths: 3 lanes above / 3 below, greedy left-to-right, a callout
 *      that fits no lane is dropped and counted, no two boxes in one lane touch.
 *   E. C1 EMA seeding: the seed is the SMA of the first `period` bars and nothing
 *      is drawn before it (the 50-EMA is null on a 40-bar buffer — the C7.1
 *      pending case), and the builder's ema*S win when present.
 *   F. display-only: the row object is never mutated.
 *
 * Usage:  node tools/test_chart_annot.cjs < /dev/null
 * Output: one line per check + a RECEIPT; exit 0 = every check passed.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.resolve(__dirname, "..");
const SRC = path.join(REPO, "ui", "js", "chart_tv.js");

/* --------------------------------------------------------------- the engine */
function loadEngine() {
  const src = fs.readFileSync(SRC, "utf8");
  const sandbox = { window: { LightweightCharts: { CrosshairMode: { Normal: 0 }, LineStyle: { Dashed: 2 } } }, console: console };
  sandbox.window.window = sandbox.window;
  vm.createContext(sandbox);
  vm.runInContext(src, sandbox, { filename: "ui/js/chart_tv.js" });
  const C = sandbox.window.SatMapsTVChart;
  if (!C || typeof C.chartAnnotations !== "function") {
    throw new Error("chart_tv.js did not expose SatMapsTVChart.chartAnnotations");
  }
  return C;
}

/* ------------------------------------------------------------------ fixtures */
const RULES = {
  rmvTightMax: 15, rmvWideMin: 80, wideOfBars: 3, wideWindow: 5,
  pullbackAdrMax: 1.0, breakoutVolMult: 1.5, breakoutVolBars: 20, breakoutVolMinBars: 5,
  outsideCloseFrac: 0.7, outsideAfterBars: 5, extendedAdr: 2.5, zoneTightMax: 15,
  maxPer5Bars: 1, windowBars: 5, maxPerChart: 8, lanesPerSide: 3, laneGapY: 3, laneGapX: 4, leaderOffset: 10,
  priority: ["breakout", "outside-bull", "pullback-tight", "tight-zone", "extended", "wide-loose", "tight"],
};

const sessionDates = (startISO, n) => {
  const t0 = Date.parse(startISO + "T00:00:00Z");
  const out = [];
  for (let i = 0; i < n; i++) out.push(new Date(t0 + i * 86400000).toISOString().substring(0, 10));
  return out;
};

// [open, high, low, close, volume, date]; open = the previous close, high/low
// from the bar's own spread unless the fixture overrides that bar explicitly.
function mkBars(dates, closes, spreads, vols, overrides) {
  return dates.map((d, i) => {
    if (overrides && overrides[i]) return overrides[i].concat([d]);
    const c = closes[i];
    const o = i === 0 ? c : closes[i - 1];
    const s = Array.isArray(spreads) ? spreads[i] : spreads;
    return [o, c + s, c - s, c, vols[i], d];
  });
}

// ---- the stub table --------------------------------------------------------
// rmvR / ema*S stand in for the builder's C7.1 columns (NOT in the payload yet);
// the fixture rows read exactly like the engine will read them at runtime.
function fixtures() {
  const out = [];

  // 1. ENGINERSIN — the `tight` fixture (an RMV trough in an uptrend context).
  {
    const dates = sessionDates("2026-08-25", 20);
    const closes = [256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275];
    const bars = mkBars(dates, closes, 3, closes.map((c, i) => 100000 + i * 5000));
    const row = {
      s: "ENGINERSIN", adr20: 3.52, baseHi: 284.5, baseLo: 253.6, baseStart: dates[10], baseYoung: false,
      rmvZones: [],
      rmvR: [30, 28, 26, 24, 22, 20, 18, 8, 22, 30, 34, 36, 33, 31, 29, 27, 25, 23, 21, 19],
      ema10S: closes.map((c) => Math.round(c * 0.99 * 100) / 100),
      ema20S: closes.map((c) => Math.round(c * 0.96 * 100) / 100),
      ema50S: closes.map((c) => Math.round(c * 0.93 * 100) / 100),
    };
    out.push({
      name: "ENGINERSIN", row, bars, source: "builder",
      expected: [{ barIdx: 7, kind: "tight" }],
      why: "rmvR trough 8 at bar 7 (prev 18, next 22), context 0.99c > 0.96c > 0.93c, 1.14 ADR from the 20-EMA (not a pullback)",
    });
  }

  // 2. DMCC — tight-zone + extended + wide-loose (a stall after a run-up).
  {
    const dates = sessionDates("2026-08-18", 24);
    const closes = [240, 244, 248, 252, 256, 260, 264, 268, 272, 276, 280, 284, 288, 292, 296, 300, 298, 296, 294, 292, 290, 288, 286, 285];
    const bars = mkBars(dates, closes, 2, closes.map(() => 200000));
    const rmvR = closes.map(() => 40);
    rmvR[15] = 70; rmvR[16] = 75; rmvR[17] = 85; rmvR[18] = 88; rmvR[19] = 90; rmvR[20] = 84; rmvR[21] = 60; rmvR[22] = 55; rmvR[23] = 50;
    const row = {
      s: "DMCC", adr20: 4.38, baseHi: 302, baseLo: 256.9, baseStart: dates[5], baseYoung: false,
      rmvZones: [{ s: dates[5], e: dates[6], hi: 290, lo: 285, min: 9, tr: dates[5] }],
      rmvR,
      ema10S: closes.map((c, i) => Math.round(c * ((i >= 12 && i <= 14) ? 0.88 : 0.995) * 100) / 100),
      ema20S: closes.map((c) => Math.round(c * 1.02 * 100) / 100),
      ema50S: closes.map((c) => Math.round(c * 1.05 * 100) / 100),
    };
    out.push({
      name: "DMCC", row, bars, source: "builder",
      expected: [{ barIdx: 6, kind: "tight-zone" }, { barIdx: 12, kind: "extended" }, { barIdx: 19, kind: "wide-loose" }],
      why: "zone ends bar 6; extended run starts bar 12 (12% = 2.74 ADR); wide-loose run starts bar 19 (rmvR 85/88/90 in the 5-bar window, close 292 < 1.02c 20-EMA)",
    });
  }

  // 3. REFEX — null rmvR warm-up bars + pullback-tight (and zones outside the window).
  {
    const dates = sessionDates("2026-08-25", 20);
    const closes = [262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281];
    const bars = mkBars(dates, closes, 2.5, closes.map(() => 120000));
    const row = {
      s: "REFEX", adr20: 3.4, baseHi: 299.5, baseLo: 258.1, baseStart: dates[8], baseYoung: false,
      rmvZones: [
        { s: "2026-05-22", e: "2026-05-25", hi: 288.6, lo: 273.6, min: 6, tr: "2026-05-25" },
        { s: "2026-06-04", e: "2026-06-05", hi: 323.8, lo: 308.15, min: 11, tr: "2026-06-04" },
        { s: "2025-12-22", e: "2025-12-26", hi: 286.2, lo: 261.5, min: 9, tr: "2025-12-22" },
      ],
      rmvR: [null, null, 18, 12, 8, 22, 30, 35, 40, 38, 36, 34, 32, 30, 28, 26, 24, 22, 20, 12],
      ema10S: closes.map((c) => Math.round(c * 1.005 * 100) / 100),
      ema20S: closes.map((c) => Math.round(c * 0.99 * 100) / 100),
      ema50S: closes.map((c) => Math.round(c * 0.97 * 100) / 100),
    };
    out.push({
      name: "REFEX", row, bars, source: "builder", hasNullRmv: true,
      expected: [{ barIdx: 4, kind: "pullback-tight" }, { barIdx: 19, kind: "pullback-tight" }],
      why: "trough 8 at bar 4 and 12 at the newest bar 19 (prev 20); 1% from the 20-EMA = 0.29 ADR (<= 1.0) and 10-EMA > 20-EMA; bars 0-1 carry a null rmvR",
    });
  }

  // 4. SYNTH-BREAKOUT — no rmvR / no ema*S: the C7.1-pending fallback path, plus
  //    the priority collision (breakout at bar 10 beats the zone ending bar 11).
  {
    const dates = sessionDates("2026-08-25", 20);
    const closes = [282, 284, 286, 288, 290, 292, 294, 296, 297, 299, 305, 307, 309, 310, 312, 313, 314, 315, 316, 317];
    const vols = closes.map((c, i) => (i === 10 ? 300000 : (i < 10 ? 100000 : 150000)));
    const bars = mkBars(dates, closes, 2.5, vols);
    const row = {
      s: "SYNTH-BREAKOUT", adr20: 4.0, baseHi: 300, baseLo: 275, baseStart: dates[5], baseYoung: false,
      rmvZones: [{ s: dates[9], e: dates[11], hi: 300, lo: 296, min: 9, tr: dates[9] }],
      rmvS: [30, 32, 34, 36, 38, 40, 42, 44, 46, 48, 50, 52, 54, 56, 58, 60, 62, 64, 66, 68],
    };
    out.push({
      name: "SYNTH-BREAKOUT", row, bars, source: "fallback",
      expected: [{ barIdx: 10, kind: "breakout" }],
      why: "close 305 crosses baseHi 300 (prev 299) on 3.0x the 10-bar average volume; the tight-zone ending bar 11 collides and loses on priority",
      expectDropped: 1,
    });
  }

  // 5. SYNTH-OUTSIDE — outside day 5 bars after a tight bar (the addendum's own case).
  {
    const dates = sessionDates("2026-08-25", 20);
    const closes = [280, 281, 282, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 299, 296, 297];
    const bars = mkBars(dates, closes, 2.5, closes.map(() => 100000), {
      17: [294, 302, 283, 299, 200000],   // outside day: higher high, lower low, close in the top 30%
    });
    const rmvS = [40, 38, 36, 34, 32, 30, 28, 26, 24, 22, 20, 16, 8, 22, 30, 34, 36, 38, 40, 42];
    const row = {
      s: "SYNTH-OUTSIDE", adr20: 3.0, baseHi: 330, baseLo: 260, baseStart: dates[3], baseYoung: false,
      rmvZones: [],
      rmvS,
      ema20S: closes.map((c) => Math.round(c * 0.98 * 100) / 100),   // ema10/ema50 stay client-side
    };
    out.push({
      name: "SYNTH-OUTSIDE", row, bars, source: "fallback",
      expected: [{ barIdx: 12, kind: "pullback-tight" }, { barIdx: 17, kind: "outside-bull" }],
      why: "rmvS trough 8 at bar 12 (2% from the 20-EMA = 0.67 ADR); the outside day at bar 17 is 5 bars after it",
    });
  }

  return out;
}

/* ------------------------- the INDEPENDENT rule implementation (from the doc) */
// Aligned the way the engine aligns: from the END (newest bar = newest value).
function align(series, n) {
  const out = new Array(n).fill(null);
  if (!Array.isArray(series) || !series.length) return out;
  const shift = n - series.length;
  for (let i = 0; i < series.length; i++) {
    const j = i + shift;
    if (j < 0 || j >= n) continue;
    out[j] = (series[i] === null || series[i] === undefined) ? null : Number(series[i]);
  }
  return out;
}
function series(row, n, closes) {
  const hasR = Array.isArray(row.rmvR) && row.rmvR.length;
  // the client fallback, implemented here too (C1): the SMA of the first `period`
  // closes seeds the EMA and nothing exists before that bar.
  const client = (period) => {
    const out = new Array(n).fill(null);
    const k = 2 / (period + 1);
    let sum = 0, count = 0, ema = null;
    for (let i = 0; i < n; i++) {
      const c = closes[i];
      if (ema === null) {
        sum += c; count++;
        if (count < period) continue;
        ema = sum / count;
        out[i] = Math.round(ema * 100) / 100;
        continue;
      }
      ema = c * k + ema * (1 - k);
      out[i] = Math.round(ema * 100) / 100;
    }
    return out;
  };
  const pick = (key, period) => (Array.isArray(row[key]) && row[key].length) ? align(row[key], n) : client(period);
  return {
    rmvRaw: align(hasR ? row.rmvR : row.rmvS, n),
    rmvAvg: align(row.rmvS, n),
    ema10: pick("ema10S", 10),
    ema20: pick("ema20S", 20),
    ema50: pick("ema50S", 50),
    builderRmvR: !!hasR,
  };
}
// The uptrend context: the stub always carries all three here, except where the
// fixture deliberately leaves ema10S/ema50S client-side (the 2-line degradation).
function indepContext(s, i, closes, degraded) {
  if (s.ema10 && s.ema20) {
    const a = s.ema10[i], b = s.ema20[i];
    if (a === null || b === null) return null;
    const c = s.ema50 ? s.ema50[i] : null;
    if (c === null) return { ok: a > b, degraded: true };
    return { ok: a > b && b > c, degraded: false };
  }
  return null;
}
function indepTight(s, i, n, closes) {
  const v = s.rmvRaw[i];
  if (v === null || v > RULES.rmvTightMax) return null;
  const prev = s.rmvRaw[i - 1];
  if (prev === null || prev === undefined) return null;
  if (v > prev) return null;
  if (i < n - 1) {
    const next = s.rmvRaw[i + 1];
    if (next === null || next === undefined) return null;
    if (v > next) return null;
  }
  const cx = indepContext(s, i, closes);
  if (cx === null || !cx.ok) return null;
  return { rmv: v, degraded: cx.degraded };
}
function indepPullback(s, i, n, closes, adr, closesForEma) {
  const e20 = s.ema20 ? s.ema20[i] : null;
  if (adr === null || e20 === null) return null;
  const distAdr = Math.abs(closes[i] - e20) / closes[i] * 100 / adr;
  if (distAdr > RULES.pullbackAdrMax) return null;
  const e10 = s.ema10 ? s.ema10[i] : null;
  if (e10 === null || !(e10 > e20)) return null;
  return { distAdr };
}
function indepBreakout(row, bars, i, baseStartIdx) {
  if (row.baseHi === null || row.baseHi === undefined || i < 1) return null;
  const from = baseStartIdx >= 0 ? baseStartIdx : 0;
  if (i < from) return null;
  if (!(bars[i][3] > row.baseHi) || !(bars[i - 1][3] <= row.baseHi)) return null;
  const lo = Math.max(0, i - RULES.breakoutVolBars);
  const vols = [];
  for (let k = lo; k < i; k++) vols.push(bars[k][4]);
  if (vols.length < RULES.breakoutVolMinBars) return null;
  const avg = vols.reduce((a, b) => a + b, 0) / vols.length;
  if (!(avg > 0) || !(bars[i][4] >= RULES.breakoutVolMult * avg)) return null;
  return { volMult: bars[i][4] / avg };
}
function indepOutside(bars, i, tightBars) {
  if (i < 1) return null;
  const b = bars[i], p = bars[i - 1];
  const rng = b[1] - b[2];
  if (!(b[1] > p[1] && b[2] < p[2] && rng > 0 && b[3] >= b[2] + RULES.outsideCloseFrac * rng)) return null;
  for (let k = 1; k <= RULES.outsideAfterBars; k++) if (i - k >= 0 && tightBars[i - k]) return { since: k };
  return null;
}
function indepExtended(s, i, closes, adr) {
  if (adr === null || !(adr > 0)) return null;
  const e10 = s.ema10 ? s.ema10[i] : null;
  if (e10 === null) return null;
  const ext = (closes[i] - e10) / closes[i] * 100 / adr;
  if (!(ext >= RULES.extendedAdr)) return null;
  const prev = i > 0 && s.ema10 ? s.ema10[i - 1] : null;
  if (prev !== null && prev !== undefined) {
    const prevExt = (closes[i - 1] - prev) / closes[i - 1] * 100 / adr;
    if (prevExt >= RULES.extendedAdr) return null;    // not the first bar of the run
  }
  return { adr: ext };
}
function indepWide(s, i, closes) {
  let hits = 0, max = null;
  for (let k = Math.max(0, i - RULES.wideWindow + 1); k <= i; k++) {
    const v = s.rmvRaw[k];
    if (v !== null && v >= RULES.rmvWideMin) { hits++; if (max === null || v > max) max = v; }
  }
  if (hits < RULES.wideOfBars) return null;
  const e20 = s.ema20 ? s.ema20[i] : null;
  if (e20 === null || !(closes[i] < e20)) return null;
  let pHits = 0;
  for (let k = Math.max(0, (i - 1) - RULES.wideWindow + 1); k <= i - 1; k++) {
    const v = s.rmvRaw[k];
    if (v !== null && v >= RULES.rmvWideMin) pHits++;
  }
  const pe20 = i > 0 && s.ema20 ? s.ema20[i - 1] : null;
  if (pHits >= RULES.wideOfBars && pe20 !== null && closes[i - 1] < pe20) return null;  // run continues
  return { hits, max };
}
// does `kind` hold at `i` according to the doc's table? (independent of the engine)
function indepRuleHolds(kind, fx, i) {
  const { row, bars } = fx;
  const n = bars.length;
  const closes = bars.map((b) => b[3]);
  const s = series(row, n, closes);
  const adr = (row.adr20 === null || row.adr20 === undefined) ? null : Number(row.adr20);
  const dates = bars.map((b) => String(b[5]).substring(0, 10));
  const baseStartIdx = row.baseStart ? dates.indexOf(String(row.baseStart).substring(0, 10)) : -1;
  const tightBars = {};
  for (let k = 0; k < n; k++) if (indepTight(s, k, n, closes)) tightBars[k] = true;
  (row.rmvZones || []).forEach((z) => {
    const e = dates.indexOf(String(z.e).substring(0, 10));
    const st = dates.indexOf(String(z.s).substring(0, 10));
    const end = e >= 0 ? e : st;
    if (end >= 0) tightBars[end] = true;
  });
  if (kind === "tight") return !!indepTight(s, i, n, closes);
  if (kind === "pullback-tight") {
    const t = indepTight(s, i, n, closes);
    return !!(t && indepPullback(s, i, n, closes, adr));
  }
  if (kind === "tight-zone") {
    return (row.rmvZones || []).some((z) => {
      const e = dates.indexOf(String(z.e).substring(0, 10));
      const st = dates.indexOf(String(z.s).substring(0, 10));
      const end = e >= 0 ? e : st;
      return end === i;
    });
  }
  if (kind === "breakout") return !!indepBreakout(row, bars, i, baseStartIdx);
  if (kind === "outside-bull") return !!indepOutside(bars, i, tightBars);
  if (kind === "extended") return !!indepExtended(s, i, closes, adr);
  if (kind === "wide-loose") return !!indepWide(s, i, closes);
  return false;
}

/* ------------------------------------------------------------------- checks */
const results = [];
let failures = 0;
function check(name, ok, detail) {
  results.push({ name, ok: !!ok, detail: detail === undefined ? "" : detail });
  if (!ok) failures++;
  const mark = ok ? "PASS" : "FAIL";
  console.log(`${mark}  ${name}${detail ? "  — " + detail : ""}`);
}

(async () => {
  const C = loadEngine();
  check("engine exposes chartAnnotations + ANNOT_RULES", typeof C.chartAnnotations === "function" && !!C.ANNOT_RULES);
  check("the threshold block matches the doc's readings", JSON.stringify({
    rmvTightMax: C.ANNOT_RULES.rmvTightMax, pullbackAdrMax: C.ANNOT_RULES.pullbackAdrMax,
    breakoutVolMult: C.ANNOT_RULES.breakoutVolMult, outsideCloseFrac: C.ANNOT_RULES.outsideCloseFrac,
    extendedAdr: C.ANNOT_RULES.extendedAdr, rmvWideMin: C.ANNOT_RULES.rmvWideMin, wideOfBars: C.ANNOT_RULES.wideOfBars,
  }) === JSON.stringify({ rmvTightMax: 15, pullbackAdrMax: 1.0, breakoutVolMult: 1.5, outsideCloseFrac: 0.7, extendedAdr: 2.5, rmvWideMin: 80, wideOfBars: 3 }));

  const FX = fixtures();

  /* ---------- A: every callout's rule re-verified + the expected set -------- */
  let totalCallouts = 0, verified = 0;
  const kindsSeen = {};
  FX.forEach((fx) => {
    const before = JSON.stringify(fx.row);
    const got = C.chartAnnotations(fx.row, fx.bars, { mode: "numbers" });
    check(`${fx.name}: row object untouched (display only)`, JSON.stringify(fx.row) === before);
    // the four contract keys
    const shapeOk = got.every((c) => typeof c.barIdx === "number" && typeof c.kind === "string" &&
      typeof c.text === "string" && (c.anchor === "above" || c.anchor === "below"));
    check(`${fx.name}: every callout carries {barIdx, kind, text, anchor}`, shapeOk, `${got.length} callouts`);
    // independent rule re-verification
    got.forEach((c) => {
      totalCallouts++;
      const holds = indepRuleHolds(c.kind, fx, c.barIdx);
      if (holds) verified++;
      else check(`${fx.name}: rule re-verified for ${c.kind}@${c.barIdx}`, false, "independent implementation disagrees");
      kindsSeen[c.kind] = (kindsSeen[c.kind] || 0) + 1;
    });
    // hand-derived expected set
    const gotSet = got.map((c) => `${c.kind}@${c.barIdx}`).sort().join(",");
    const wantSet = fx.expected.map((e) => `${e.kind}@${e.barIdx}`).sort().join(",");
    check(`${fx.name}: expected callouts ${wantSet || "(none)"}`, gotSet === wantSet, `got ${gotSet || "(none)"} — ${fx.why}`);
    if (fx.expectDropped !== undefined) {
      check(`${fx.name}: density dropped ${fx.expectDropped} colliding signal(s)`, got.dropped === fx.expectDropped, `dropped=${got.dropped}`);
    }
    // <= 1 per 5 bars
    let tightest = null;
    const sorted = got.slice().sort((a, b) => a.barIdx - b.barIdx);
    for (let i = 1; i < sorted.length; i++) {
      const gap = sorted[i].barIdx - sorted[i - 1].barIdx;
      if (tightest === null || gap < tightest) tightest = gap;
    }
    check(`${fx.name}: <= 1 callout per 5 bars`, got.length < 2 || tightest >= C.ANNOT_RULES.windowBars, `min gap ${tightest}`);
    check(`${fx.name}: <= 8 callouts`, got.length <= C.ANNOT_RULES.maxPerChart, `${got.length}`);
    // null rmvR bars: no tight / pullback-tight callout may sit on one
    if (fx.hasNullRmv) {
      const aligned = align(fx.row.rmvR, fx.bars.length);
      const bad = got.filter((c) => (c.kind === "tight" || c.kind === "pullback-tight") && aligned[c.barIdx] === null);
      check(`${fx.name}: null rmvR bars produce NO tight callout`, bad.length === 0,
        `${aligned.filter((v) => v === null).length} null bars, ${bad.length} offending callouts`);
      // and the independent implementation agrees there is nothing to find
      let nullTroughs = 0;
      const s = series(fx.row, fx.bars.length, fx.bars.map((b) => b[3]));
      for (let i = 0; i < fx.bars.length; i++) if (s.rmvRaw[i] === null && indepTight(s, i, fx.bars.length, fx.bars.map((b) => b[3]))) nullTroughs++;
      check(`${fx.name}: no tight predicate holds on a null bar`, nullTroughs === 0, `${nullTroughs}`);
    }
    // diag honesty
    const d = got.diag;
    check(`${fx.name}: diag names the series source (${d.rmv_source} / ${d.ema_source})`,
      typeof d.rmv_source === "string" && typeof d.ema_source === "string" && Array.isArray(d.pending));
    if (fx.source === "fallback") {
      check(`${fx.name}: fallback path logged (rmvR pending)`, d.pending.indexOf("rmvR") >= 0 && d.rmv_source === "rmvS (fallback)", d.pending.join(","));
    } else {
      check(`${fx.name}: builder path (rmvR + ema*S present)`, d.rmv_source === "rmvR" && d.ema_source === "builder", `${d.rmv_source}/${d.ema_source}`);
    }
  });
  check("every callout's rule re-verified on the 5 fixture rows", totalCallouts > 0 && verified === totalCallouts,
    `${verified}/${totalCallouts} = ${totalCallouts ? Math.round(verified / totalCallouts * 100) : 0}%`);
  const allKinds = ["tight", "tight-zone", "pullback-tight", "breakout", "outside-bull", "extended", "wide-loose"];
  check("all seven C7.2 kinds are exercised by the fixtures", allKinds.every((k) => kindsSeen[k] > 0),
    allKinds.map((k) => `${k}:${kindsSeen[k] || 0}`).join(" "));

  /* ---------- text / anchor / hover ---------------------------------------- */
  const f1 = C.chartAnnotations(FX[0].row, FX[0].bars, { mode: "numbers" });
  check("F1 numbers text = `Tight · RMV 8`", f1[0] && f1[0].numbers === "Tight · RMV 8", f1[0] && f1[0].numbers);
  check("F1 hover = the rule in one line (the doc's example)",
    f1[0] && /^RMV 8 = today's range is small vs the last 3 bars/.test(f1[0].hover), f1[0] && f1[0].hover);
  check("F1 anchor below + tone accent", f1[0] && f1[0].anchor === "below" && f1[0].tone === "accent");
  const f1w = C.chartAnnotations(FX[0].row, FX[0].bars, { mode: "words" });
  check("F1 words text = `Tight`", f1w[0] && f1w[0].text === "Tight", f1w[0] && f1w[0].text);
  const f4 = C.chartAnnotations(FX[3].row, FX[3].bars, { mode: "numbers" });
  check("F4 numbers text = `Breakout · vol 3×` + anchor above",
    f4[0] && f4[0].numbers === "Breakout · vol 3×" && f4[0].anchor === "above", f4[0] && `${f4[0].numbers} / ${f4[0].anchor}`);
  const f2 = C.chartAnnotations(FX[1].row, FX[1].bars, { mode: "numbers" });
  const wide = f2.filter((c) => c.kind === "wide-loose")[0];
  const ext = f2.filter((c) => c.kind === "extended")[0];
  check("F2 wide-loose numbers = `Wide · RMV 80+ · below 20 EMA` (anchor above)",
    wide && wide.numbers === "Wide · RMV 80+ · below 20 EMA" && wide.anchor === "above", wide && wide.numbers);
  check("F2 extended numbers = `Extended +2.7 ADR` (anchor above)",
    ext && ext.numbers === "Extended +2.7 ADR" && ext.anchor === "above", ext && ext.numbers);
  const f5 = C.chartAnnotations(FX[4].row, FX[4].bars, { mode: "numbers" });
  const outside = f5.filter((c) => c.kind === "outside-bull")[0];
  check("F5 outside-bull numbers = `Outside day ↑` (anchor below)",
    outside && outside.numbers === "Outside day ↑" && outside.anchor === "below", outside && outside.numbers);
  const f3 = C.chartAnnotations(FX[2].row, FX[2].bars, { mode: "numbers" });
  check("F3 pullback-tight text is the same in both modes",
    f3[0] && f3[0].text === "Tight range on pullback" && f3[0].numbers === "Tight range on pullback", f3[0] && f3[0].text);
  check("F5 tight context degraded (50-EMA pending) is named on the callout",
    f5[0] && f5[0].d && f5[0].d.degraded === true && /50-EMA pending/.test(f5[0].hover || ""), f5[0] && f5[0].hover);

  /* ---------- the engine's OWN bar shape (objects with volume) ------------- */
  // The chart hands chartAnnotations its candleData objects, not raw arrays. The
  // breakout rule reads the bars' own volumes, so an object without `volume` would
  // silently kill it (the browser capture caught exactly that before this check
  // existed) - the fixture is re-run in the engine's own shape here.
  const f4obj = FX[3].bars.map((b) => ({ time: b[5], open: b[0], high: b[1], low: b[2], close: b[3], volume: b[4] }));
  const f4o = C.chartAnnotations(FX[3].row, f4obj, { mode: "numbers" });
  check("engine bar shape (objects with volume): breakout still fires",
    f4o.length === 1 && f4o[0].kind === "breakout" && f4o[0].barIdx === 10,
    f4o.map((c) => `${c.kind}@${c.barIdx}`).join(",") || "(none)");
  const f4novol = C.chartAnnotations(FX[3].row, f4obj.map((b) => ({ time: b.time, open: b.open, high: b.high, low: b.low, close: b.close })), { mode: "numbers" });
  check("a bar object WITHOUT volume cannot fire breakout (and says so in diag)",
    f4novol.every((c) => c.kind !== "breakout") && f4novol.diag.skipped_vol_window > 0,
    `callouts ${f4novol.map((c) => `${c.kind}@${c.barIdx}`).join(",") || "(none)"}, skipped_vol_window ${f4novol.diag.skipped_vol_window}`);

  /* ---------- B: density maths (hand-built candidates) --------------------- */
  const mk = (barIdx, kind) => ({ barIdx, kind, text: kind, anchor: "above" });
  const cands = [mk(3, "wide-loose"), mk(4, "breakout"), mk(10, "tight"), mk(14, "extended"), mk(15, "tight-zone"), mk(22, "breakout")];
  const dens = C.annotDensity(cands, C.ANNOT_RULES);
  check("density: window winner keeps the higher priority (breakout@4 beats wide-loose@3)",
    dens.items.map((c) => `${c.kind}@${c.barIdx}`).join(",") === "breakout@4,extended@14,breakout@22",
    dens.items.map((c) => `${c.kind}@${c.barIdx}`).join(","));
  check("density: every suppressed signal is counted (dropped=3)", dens.dropped === 3, `dropped=${dens.dropped}`);
  // 12 signals of MIXED kinds, 6 bars apart so the 5-bar window never fires. The
  // per-chart cap is what must bite here.
  //
  // The original fixture pushed 12 signals that were ALL kind "tight", and asserted
  // "kept 8". That assertion encoded the pre-2026-09-26 behaviour, when repeated `tight`
  // callouts all survived and stacked on top of each other in the lane column - the
  // defect that put "Tight · RMW 1" over three other labels on DIVGIITTS. With the
  // same-kind collapse, 12 `tight` signals correctly reduce to ONE, so the old
  // expectation is no longer meaningful. This version keeps a mix of kinds so the cap
  // is measured on signals that are genuinely distinct, and checks the collapse
  // separately below.
  const many = [];
  for (let i = 0; i < 12; i++) many.push(mk(i * 6, i % 2 ? "breakout" : "extended"));
  const dens8 = C.annotDensity(many, C.ANNOT_RULES);
  check("density: <= 6 per chart, the most recent 6 win",
    dens8.items.length === 6 && dens8.items[0].barIdx === 36 && dens8.items[5].barIdx === 66,
    `kept ${dens8.items.map((c) => c.barIdx).join(",")} dropped=${dens8.dropped}`);

  // The collapse: repeats of a CONTEXT-WEAKENING kind become one callout, counted as
  // dropped (never silently lost), while STRUCTURAL kinds each survive.
  const tightOnly = [];
  for (let i = 0; i < 4; i++) tightOnly.push(mk(i * 6, "tight"));
  const densT = C.annotDensity(tightOnly, C.ANNOT_RULES);
  check("density: repeated `tight` callouts collapse to one and are counted as dropped",
    densT.items.length === 1 && densT.dropped === 3,
    `kept ${densT.items.map((c) => c.barIdx).join(",")} dropped=${densT.dropped}`);

  // Structural kinds must all survive. The two kinds are 3 bars apart, which is INSIDE
  // the 5-bar density window, so `breakout` (higher priority) wins that window and
  // `outside-bull` is dropped by the WINDOW rule, not by the collapse - that is correct
  // behaviour and the first version of this fixture wrongly counted it as a collapse
  // failure. Space them beyond the window (6 bars apart) so only the collapse can bite.
  const mixed = [];
  for (let i = 0; i < 3; i++) { mixed.push(mk(i * 12, "breakout")); mixed.push(mk(i * 12 + 6, "outside-bull")); }
  const densM = C.annotDensity(mixed, C.ANNOT_RULES);
  check("density: structural kinds (breakout, outside-bull) are NOT collapsed",
    densM.items.length === 6,
    `kept ${densM.items.map((c) => c.kind + "@" + c.barIdx).join(",")}`);

  /* ---------- D: lane assignment maths ------------------------------------ */
  const geom = { laneYs: { above: [50, 30, 10], below: [200, 220, 240] }, maxY: 300, minX: 0, maxX: 400 };
  const li = (barIdx, x, anchor) => ({ barIdx, x, w: 60, h: 17, anchor: anchor || "above" });
  const laneIn = [li(1, 100), li(5, 120), li(9, 190), li(2, 105), li(20, 300), li(11, 200, "below")];
  const laneOut = C.assignAnnotLanes(laneIn, geom);
  const laneMap = {};
  laneOut.placed.forEach((p) => { laneMap[p.barIdx] = p.lane; });
  check("lanes: greedy left-to-right (100->0, 105->1, 120->2, 190->0, 300->0)",
    laneMap[1] === 0 && laneMap[2] === 1 && laneMap[5] === 2 && laneMap[9] === 0 && laneMap[20] === 0,
    JSON.stringify(laneMap));
  check("lanes: the below callout uses the below lanes", laneOut.placed.filter((p) => p.barIdx === 11)[0].lane === 0);
  check("lanes: no two placed boxes in one lane touch", (() => {
    const byLane = {};
    laneOut.placed.forEach((p) => {
      const k = p.anchor + p.lane;
      byLane[k] = byLane[k] || [];
      byLane[k].push(p);
    });
    return Object.keys(byLane).every((k) => {
      const list = byLane[k].slice().sort((a, b) => (a.x - a.w / 2) - (b.x - b.w / 2));
      for (let i = 1; i < list.length; i++) {
        const prevR = list[i - 1].x + list[i - 1].w / 2, curL = list[i].x - list[i].w / 2;
        if (prevR > curL) return false;
      }
      return true;
    });
  })());
  const laneDrop = C.assignAnnotLanes(laneIn.concat([li(3, 100)]), geom);
  check("lanes: a callout that fits no lane is DROPPED and counted",
    laneDrop.dropped.length === 1 && laneDrop.dropped[0].barIdx === 5,
    `dropped=${laneDrop.dropped.length}${laneDrop.dropped[0] ? " barIdx " + laneDrop.dropped[0].barIdx : ""}`);
  const offPane = C.assignAnnotLanes([li(1, 100)], { laneYs: { above: [50, 30, 10], below: [200, 220, 240] }, maxY: 20, minX: 0, maxX: 400 });
  check("lanes: lanes outside the pane are unusable (dropped)", offPane.dropped.length === 1 && offPane.placed.length === 0);

  /* ---------- E: C1 EMA seeding ------------------------------------------- */
  const closes = FX[0].bars.map((b) => b[3]);
  const e10 = C.seededEMA(closes, 10);
  check("C1: nothing is drawn before the seed bar (10-EMA null on bars 0-8)", e10.slice(0, 9).every((v) => v === null));
  const seed10 = closes.slice(0, 10).reduce((a, b) => a + b, 0) / 10;
  check("C1: the seed IS the SMA of the first 10 closes", Math.abs(e10[9] - Math.round(seed10 * 100) / 100) < 1e-9, `${e10[9]} vs ${seed10}`);
  const e20 = C.seededEMA(closes, 20);
  check("C1: the 20-EMA is null before bar 19 and seeded there", e20.slice(0, 19).every((v) => v === null) && e20[19] !== null);
  const e50 = C.seededEMA(closes, 50);
  check("C1: a 40-bar buffer has no 50-EMA (all null — the C7.1 pending case)", e50.every((v) => v === null));
  const ann1 = C.annotSeriesFor(FX[0].row, FX[0].bars);
  check("C1: the builder's ema*S win when present", ann1.emaSource === "builder" && ann1.ema10[7] === FX[0].row.ema10S[7]);
  const ann4 = C.annotSeriesFor(FX[3].row, FX[3].bars);
  check("C1: the client EMA is used when the builder's series is absent", ann4.emaSource === "client" && ann4.ema10[9] !== null && ann4.ema50.every((v) => v === null));
  check("C1: the RMV fallback keeps the smoothed series and names it",
    ann4.rmvSource === "rmvS (fallback)" && ann4.pending.indexOf("rmvR") >= 0 && ann4.rmvRaw[19] === 68, ann4.rmvSource);
  const rmvAligned = C.alignSeries(FX[2].row.rmvR, FX[2].bars.length);
  check("alignment: a shorter series aligns from the END (newest bar)", rmvAligned[19] === 12 && rmvAligned[0] === null && rmvAligned[2] === 18);

  /* ---------- F: 120-bar view (C2) ---------------------------------------- */
  const longBars = [];
  for (let i = 0; i < 140; i++) {
    const c = 100 + i;
    longBars.push([c - 1, c + 2, c - 2, c, 1000 + i, `2026-${String(1 + (i % 12)).padStart(2, "0")}-${String(1 + (i % 28)).padStart(2, "0")}`]);
  }
  check("C2: the engine exposes the 120-bar cap as a constant", fs.readFileSync(SRC, "utf8").indexOf("const BARS_MAX = 120;") >= 0);

  /* ---------- Step 5 plan-band display guards (no plan math) --------------- */
  function planBandProbe(plan, layers) {
    const fills = [];
    const ops = [];
    const ctx = {
      save() { ops.push(["save"]); }, restore() { ops.push(["restore"]); },
      beginPath() { ops.push(["beginPath"]); }, rect(...args) { ops.push(["rect", ...args]); },
      clip() { ops.push(["clip"]); },
      fillRect(...args) { fills.push(args); ops.push(["fillRect", ...args]); },
    };
    const probe = {
      lastPlan: plan,
      activeLayers: layers || { plan: true },
      candleSeries: { priceToCoordinate(price) { return 200 - Number(price); } },
      chart: { paneSize() { return { height: 80 }; } },
      prepOverlay() { return { ctx, w: 100, h: 100 }; },
      priceAxisWidth() { return 10; },
    };
    C.prototype.drawPlanBands.call(probe);
    return { fills, ops };
  }
  check("Step 5: refused stop bands are not painted", planBandProbe({ entryPrice: 100, stop: 90, target: 120, stopBand: "refuse" }).fills.length === 0);
  check("Step 5: disabled plan layer paints no bands", planBandProbe({ entryPrice: 100, stop: 90, target: 120, stopBand: "normal" }, { plan: false }).fills.length === 0);
  check("Step 5: null entry is unavailable, never coerced to zero", planBandProbe({ entryPrice: null, stop: 90, target: 120, stopBand: "normal" }).fills.length === 0);
  check("Step 5: null stop is unavailable, never coerced to zero", planBandProbe({ entryPrice: 100, stop: null, target: 120, stopBand: "normal" }).fills.length === 0);
  const validBands = planBandProbe({ entryPrice: 100, stop: 90, target: 120, stopBand: "normal" });
  const clipIndex = validBands.ops.findIndex((op) => op[0] === "clip");
  const restoreIndex = validBands.ops.findIndex((op) => op[0] === "restore");
  const clipRect = validBands.ops.find((op) => op[0] === "rect");
  check("Step 5: valid bands are clipped to [0,0,plotRight,paneHeight] before fill and restored after",
    validBands.fills.length === 2 && validBands.fills.every((f) => f[0] === 0 && f[2] === 90) &&
    JSON.stringify(clipRect) === JSON.stringify(["rect", 0, 0, 90, 80]) && clipIndex > 0 &&
    restoreIndex > clipIndex && validBands.ops.slice(clipIndex + 1, restoreIndex).filter((op) => op[0] === "fillRect").length === 2);
  function levelTagLaneProbe() {
    const ctx = {
      save() {}, restore() {}, setLineDash() {}, beginPath() {}, moveTo() {}, lineTo() {}, stroke() {},
      fillRect() {}, rect() {}, fillText() {}, measureText(text) { return { width: String(text).length * 6 }; },
    };
    const probe = {
      levelTagRects: [], priceAxisWidth() { return 112; }, prepOverlay() { return { ctx, w: 200, h: 80 }; },
      levelTagEntries() { return [
        { key: "lastPx", name: "Last", text: "Last", value: 123.45, color: "#e2e8f0", levelY: 22 },
        { key: "trigger", name: "Trigger", text: "Trigger 123.45", value: 123.45, color: "#1F3BFF", levelY: 42 },
      ]; },
    };
    C.prototype.drawLevelTags.call(probe);
    return probe;
  }
  const tagLane = levelTagLaneProbe();
  check("Step 5: price tags stay between plot and reserved native-axis label lane",
    tagLane.levelTagRects.length === 2 && tagLane.tagLaneClipped === 0 &&
    tagLane.levelTagRects.every((t) => t.x >= t.plotRight + t.axisTextReserve && t.x + t.w <= 199) &&
    tagLane.levelTagRects.some((t) => t.text === "Trigger"));
  check("Step 5: native price axis receives a minimum 112px gutter for separate tick/tag lanes",
    (() => { const source = fs.readFileSync(SRC, "utf8"); const scale = source.indexOf("rightPriceScale:");
      return scale >= 0 && source.indexOf("minimumWidth: 112", scale) >= scale && source.indexOf("minimumWidth: 112", scale) < source.indexOf("scaleMargins:", scale); })());

  /* ------------------------------------------------------------------ receipt */
  const pct = totalCallouts ? Math.round(verified / totalCallouts * 100) : 0;
  console.log("\nRECEIPT " + JSON.stringify({
    tool: "tools/test_chart_annot.cjs",
    source: "ui/js/chart_tv.js",
    checks: results.length,
    failed: failures,
    fixture_rows: FX.map((f) => f.name),
    callouts_reverified: `${verified}/${totalCallouts} = ${pct}%`,
    kinds: kindsSeen,
    density: { per5bars: "<=1", perChart: "<=8", priority: C.ANNOT_RULES.priority.join(">") },
    lanes: { perSide: C.ANNOT_RULES.lanesPerSide, placement: "greedy left-to-right", drop_counted: true },
    c1: "seed = SMA of the first `period` bars, nothing drawn before it; builder ema*S win when present",
    verdict: failures === 0 ? "PASS" : "FAIL",
  }, null, 1));
  process.exit(failures === 0 ? 0 : 1);
})().catch((e) => {
  console.error("TEST_CHART_ANNOT FATAL " + String((e && e.stack) || e));
  process.exit(2);
});
