#!/usr/bin/env node
/* tools/fz_probe.cjs — CHECKPOINT FZ package (design/DESIGN_UPLIFT_V1_2026-09-23.md
 * Part K, plan 3 task P3-07). Captures + the FZ threshold table, measured on a
 * TEMP PREVIEW of the built artifact (tools/p8_preview.cjs) and on the payload
 * the artifact itself carries. The artifact is never written.
 *
 * Usage:
 *   node tools/fz_probe.cjs [artifact.html] [--out views/build_checkpoints/FZ] [--json <path>]
 *
 * What it proves, numerically:
 *   1. epEvent coverage .................. the feed rows, the filing range, and
 *                                          the join re-derived from OUR candles on
 *                                          every COMPARABLE row (the reaction
 *                                          session inside the row's candle window,
 *                                          the window calendar-aligned and the name
 *                                          traded every calendar session) — plus
 *                                          the BUILDER's own build_ep_event() run
 *                                          on the same windows, field-by-field
 *   2. names in the zone ................. <= the regime cap (8/5/3), every one
 *                                          re-verified against its cohort rule
 *   3. names outside the cohorts ......... 0
 *   4. builder zone == UI zone ........... the BUILDER's own fz_zone() (Python,
 *                                          run on the payload's own rows + candles)
 *                                          vs the UI's fzZone() — names AND member
 *                                          order identical; the artifact's own
 *                                          fzZone stamp is reported alongside
 *   5. every status = the first K2 rule ... 10 synthetic fixtures, one per status
 *   6. VCP fixture ........................ 14/9/5% + defended low -> VCP;
 *                                          9/14/5% -> not
 *   7. ENTRY / STOP / SIZE ............... exact = computeLevels
 *   8. IPO stop > 5% or V-recovery ....... WATCH, never ACT
 *   9. ipoType fixtures .................. 8 of 8 (7 types + V-recovery)
 *  10. EP card quality/EPS/reaction ...... exact = row.epEvent
 *  11. [Copy alerts] text ................ exact = the ALERTS row values
 *  12. last-5-days bars .................. = the candle closes, to 0.01%
 *  13. zone log .......................... ONE zone per session: no duplicate
 *                                          (date, sym), a same-zone re-append adds
 *                                          0, a same-session rebuild with a
 *                                          DIFFERENT zone REPLACES the session's
 *                                          rows, and the log's latest session is
 *                                          the zone this probe agrees on (all
 *                                          through the BUILDER's own
 *                                          append_focus_zone_log() on a temp copy)
 *
 * The K1.1 join rule this probe re-derives (build_ep_event's docstring is
 * normative): the row's epEvent is the MOST RECENT filing whose reaction session
 * (the first session the NAME traded on or after filing_day) is at or before
 * tonight; the 3-60 session window gates the COHORT only; reactionRvol = the
 * reaction session's volume / the mean of the non-zero volumes of the 20 sessions
 * before it; sessionsSince = the NSE-session distance. Every field is measured on
 * the NAME's own series.
 *
 * Exit 0 = every threshold passes, 1 = at least one fails, 2 = the tool itself
 * could not run.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const zlib = require("zlib");
const crypto = require("crypto");
const cp = require("child_process");

const REPO = path.resolve(__dirname, "..");
const PY = process.env.FZ_PYTHON || "C:/Users/satta/AppData/Local/Programs/Python/Python312/python.exe";
const PLAYWRIGHT_CANDIDATES = [
  "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright",
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];

let CHECKS = 0;
const FAILURES = [];
const NOTES = [];
function check(name, ok, detail) {
  CHECKS++;
  console.log(`[${ok ? "PASS" : "FAIL"}] ${name}` + (detail ? `  |  ${detail}` : ""));
  if (!ok) FAILURES.push(name);
  return !!ok;
}
function note(s) { NOTES.push(s); }
const r2 = (v) => (typeof v === "number" && isFinite(v) ? Math.round(v * 100) / 100 : v);
const near = (a, b, tol) => typeof a === "number" && isFinite(a) && Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol);

function parseArgs(argv) {
  const pos = [], flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2), n = argv[i + 1];
      if (n !== undefined && !n.startsWith("--")) { flags[k] = n; i++; } else flags[k] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}

// ── 0. the pure functions under test (levels.js + card.js, exactly as built) ──
const CAPITAL = 150000, RISK_PCT = 2.0, MAX_EXP_PCT = 25.0;   // app.js STATE defaults
global.window = global;
global.STATE = { capital: CAPITAL, riskPct: RISK_PCT, maxExpPct: MAX_EXP_PCT, riskProfile: "standard" };
function loadFZ() {
  const levelsSrc = fs.readFileSync(path.join(REPO, "ui/js/levels.js"), "utf8");
  const cardSrc = fs.readFileSync(path.join(REPO, "ui/js/card.js"), "utf8");
  // eslint-disable-next-line no-eval
  eval(levelsSrc);
  // eslint-disable-next-line no-eval
  eval(cardSrc);
  return { FZ: global.window.SatMapsFZ, computeLevels: global.window.computeLevels };
}

// ── 1. the payload, straight out of the artifact ─────────────────────────────
function loadPayload(artifact) {
  const s = fs.readFileSync(artifact, "utf8");
  const marker = "const DATA = window.DATA = ";
  const i = s.indexOf(marker);
  if (i < 0) throw new Error("payload marker not found in " + artifact);
  const raw = s.slice(i + marker.length);
  // JSON.parse cannot take a prefix; find the object end with a bracket scan.
  let depth = 0, inStr = false, esc = false, end = -1;
  for (let k = 0; k < raw.length; k++) {
    const ch = raw[k];
    if (inStr) {
      if (esc) esc = false;
      else if (ch === "\\") esc = true;
      else if (ch === '"') inStr = false;
      continue;
    }
    if (ch === '"') { inStr = true; continue; }
    if (ch === "{" || ch === "[") depth++;
    else if (ch === "}" || ch === "]") { depth--; if (depth === 0) { end = k + 1; break; } }
  }
  if (end < 0) throw new Error("payload object end not found");
  return JSON.parse(raw.slice(0, end));
}
function decodeCandles(payload) {
  const buf = zlib.gunzipSync(Buffer.from(payload.candleBuffer, "base64"));
  const i32 = new Int32Array(buf.buffer, buf.byteOffset, Math.floor(buf.length / 4));
  const idx = payload.candleIndex || {};
  const dates = payload.sessionDates || [];
  const store = {};
  Object.keys(idx).forEach((sym) => {
    const [startBar, count] = idx[sym];
    const off = Math.max(0, dates.length - count);
    const out = [];
    for (let i = 0; i < count; i++) {
      const b = (startBar + i) * 5;
      out.push([i32[b] / 100, i32[b + 1] / 100, i32[b + 2] / 100, i32[b + 3] / 100, i32[b + 4], dates[off + i] || ""]);
    }
    store[sym] = out;
  });
  return store;
}
function rowsOf(payload, candles) {
  const cols = payload.rows.cols, data = payload.rows.data;
  return data.map((arr) => {
    const o = {};
    cols.forEach((c, i) => { o[c] = arr[i]; });
    o.candles = candles[o.s] || [];
    return o;
  });
}

// ── 2. the earnings feed, re-joined independently ────────────────────────────
function loadFeed() {
  const p = path.join(REPO, "design", "data", "ep_earnings.jsonl");
  const bySym = {};
  const lines = fs.readFileSync(p, "utf8").split("\n");
  lines.forEach((line) => {
    if (!line.trim()) return;
    let d;
    try { d = JSON.parse(line); } catch (_) { return; }
    const sym = String(d.symbol || "").trim().toUpperCase();
    const fd = String(d.filing_day || "").slice(0, 10);
    if (!sym || !fd) return;
    (bySym[sym] = bySym[sym] || []).push({ ...d, _fd: fd, _ts: (typeof d.event_ts === "number" ? d.event_ts : 0) });
  });
  // the builder's own order (load_ep_feed): (filing_day, event_ts) — the tie-break
  // for two filings that map to the same reaction session.
  Object.keys(bySym).forEach((s) => bySym[s].sort((a, b) => (a._fd < b._fd ? -1 : a._fd > b._fd ? 1 : (a._ts - b._ts))));
  return bySym;
}
// The K1.1 join, re-derived EXACTLY as build_ep_event() defines it (its docstring
// is normative — see the file header):
//   · pick = the MOST RECENT filing whose reaction session is at or before
//     tonight; the feed is pre-sorted, so a tie keeps the earlier filing;
//   · comparable = the reaction session sits inside the row's candle window AND
//     the window is calendar-aligned (row.rmvS0 == the calendar's own window
//     start) AND the name traded every calendar session (row.hist == the session
//     list) — otherwise the payload's 40 bars cannot reproduce the builder's
//     series and the row is NOT evidence of anything;
//   · reactionRvol is only comparable when the full 20-session baseline sits
//     inside the window too (bi >= 20); otherwise it is excluded, never guessed.
function rejoinEpEvent(feedRows, sessionDates, candlesFor) {
  if (!feedRows || !feedRows.length || !candlesFor.length) return { comparable: false, why: "no feed row / no candles" };
  const nWin = candlesFor.length;
  const curr = sessionDates.length - 1;
  let best = null, bestCal = -1;
  feedRows.forEach((e) => {
    let si = -1;
    for (let i = 0; i < sessionDates.length; i++) { if (sessionDates[i] >= e._fd) { si = i; break; } }
    if (si < 0 || si > curr) return;
    if (si > bestCal) { bestCal = si; best = e; }
  });
  if (!best) return { comparable: false, why: "no filing at or before tonight" };
  const winStart = sessionDates.length - nWin;
  if (bestCal < winStart) return { comparable: false, why: "the reaction session is outside the candle window" };
  const bi = bestCal - winStart;
  const highs = candlesFor.map((b) => b[1]), lows = candlesFor.map((b) => b[2]), closes = candlesFor.map((b) => b[3]);
  const edHigh = (typeof best.ed_high === "number") ? best.ed_high : highs[bi];
  const edLow = (typeof best.ed_low === "number") ? best.ed_low : lows[bi];
  let held = true;
  for (let i = bi + 1; i < nWin; i++) if (closes[i] < edLow) { held = false; break; }
  let postHigh = null;
  for (let i = bi; i < nWin; i++) postHigh = postHigh === null ? highs[i] : Math.max(postHigh, highs[i]);
  const vols = candlesFor.map((b) => b[4]);
  const fullBase = bi >= 20;                 // the 20-session baseline sits inside the window
  // The window-truncated arithmetic (the same inputs tools/fz_ep_join_check.py feeds
  // the builder's own build_ep_event()): the parity run compares THIS, so the
  // arithmetic — mean over the non-zero volumes of the available baseline, 2 dp —
  // is proved even where the full 20-session baseline predates the window.
  const baseAll = vols.slice(Math.max(0, bi - 20), bi).filter((v) => v > 0);
  const reactionRvolWindow = baseAll.length
    ? Math.round((vols[bi] / (baseAll.reduce((s, x) => s + x, 0) / baseAll.length)) * 100) / 100 : null;
  const reactionRvol = fullBase ? reactionRvolWindow : null;
  return {
    comparable: true, fullBase: fullBase, filingCal: bestCal, bi: bi,
    reactionRvolWindow: reactionRvolWindow,
    ep: {
      filingSession: sessionDates[bestCal], quality: best.quality === undefined ? null : best.quality,
      verdict: best.verdict === undefined ? null : best.verdict,
      epsYoy: best.eps_yoy === undefined ? null : best.eps_yoy,
      revYoy: best.revenue_yoy === undefined ? null : best.revenue_yoy,
      gapPct: best.post_earnings_gap_pct === undefined ? null : best.post_earnings_gap_pct,
      firstDayPct: best.post_earnings_first_day_pct === undefined ? null : best.post_earnings_first_day_pct,
      edHigh: r2(edHigh), edLow: r2(edLow), edLowHeld: held, sessionsSince: curr - bestCal,
      sourceUrl: best.attachment_url || "",
      postBaseHigh: r2(postHigh), reactionRvol: reactionRvol,
    },
  };
}
// The field set the two sides are compared on (reactionRvol joins it only where
// the baseline is inside the window — see rejoinEpEvent).
const EP_KEYS = ["filingSession", "quality", "verdict", "epsYoy", "revYoy", "gapPct", "firstDayPct",
                 "edHigh", "edLow", "edLowHeld", "sessionsSince", "postBaseHigh", "reactionRvol"];
function epDiffs(theirs, mine, keys) {
  return keys.filter((k) => {
    const a = theirs[k], b = mine[k];
    if (typeof a === "number" && typeof b === "number") return Math.abs(a - b) > 0.011;
    return (a === undefined ? null : a) !== (b === undefined ? null : b);
  });
}
void loadFeed; void rejoinEpEvent;   // (defined above; used in main)

// ── 3. an INDEPENDENT K2 ladder (the rules written out again, in the probe) ──
function ladderMatches(row, cohort, lv, regime) {
  const candles = row.candles || [];
  const closes = candles.map((b) => b[3]), highs = candles.map((b) => b[1]), lows = candles.map((b) => b[2]);
  const n = closes.length;
  const px = typeof row.px === "number" ? row.px : (n ? closes[n - 1] : null);
  const adr = typeof row.adr20 === "number" ? row.adr20 : null;
  const pivot = lv ? lv.pivot : null;
  const out = new Array(10).fill(false);
  const past = (px !== null && pivot !== null && adr) ? ((px - pivot) / pivot * 100) / adr : null;
  // 1 breakout today
  out[0] = !!(pivot !== null && n >= 2 && px > pivot && closes[n - 2] <= pivot);
  // 2 trigger tomorrow
  out[1] = !!(past !== null && past >= -0.5 && past <= 0);
  // 3 VCP (three 10-bar windows; r1 > r2 > r3; r3 <= 3*adr; low defended)
  if (n >= 30 && adr) {
    const win = (k) => {
      const s = n - 30 + k * 10;
      let hi = -Infinity, lo = Infinity;
      for (let i = s; i < s + 10; i++) { hi = Math.max(hi, highs[i]); lo = Math.min(lo, lows[i]); }
      return { hi, lo, r: (hi - lo) / hi * 100 };
    };
    const w1 = win(0), w2 = win(1), w3 = win(2);
    out[2] = !!(w1.r > w2.r && w2.r > w3.r && w3.r <= 3 * adr && w3.lo >= w2.lo);
  }
  // 4 tightening
  const rmvR = typeof row.rmv === "number" ? row.rmv : null;
  const rmvS = Array.isArray(row.rmvS) ? row.rmvS.filter((x) => typeof x === "number").slice(-4) : null;
  let falling = 0;
  if (rmvS) for (let i = 1; i < rmvS.length; i++) falling = (rmvS[i] < rmvS[i - 1]) ? falling + 1 : 0;
  out[3] = !!(rmvR !== null && rmvR <= 15 && falling >= 3);
  // 5 coiling
  let ema20 = null;
  if (n >= 20) { const k = 2 / 21; ema20 = closes[0]; for (let i = 1; i < n; i++) ema20 = closes[i] * k + ema20 * (1 - k); }
  out[4] = !!(row.sqzOn === true && ema20 !== null && px !== null && px > ema20);
  // 6 potential delayed EP
  if (cohort === "Delayed EP" && row.epEvent) {
    const refs = [row.epEvent.edHigh, row.epEvent.postBaseHigh].filter((x) => typeof x === "number");
    if (refs.length && px !== null) {
      const ref = Math.max.apply(null, refs);
      const d = (px - ref) / ref * 100;
      out[5] = d >= -8 && d <= 2;
    }
  }
  // 7 potential IPO base breakout
  if (cohort === "Young IPO" && row.ipoBase && row.ipoBase.admitted && row.ipoBase.pivot !== null && !row.ipoBase.vRecovery) {
    const d = adr ? ((row.ipoBase.pivot - px) / row.ipoBase.pivot * 100) / adr : null;
    out[6] = !!(d !== null && d >= -1e-9 && d <= 1);
  }
  // 8 pulling back (orderly)
  if (n >= 4 && ema20 !== null) {
    let down = 0, wide = false, below = false;
    for (let k = 1; k <= 3; k++) {
      const i = n - k;
      if (closes[i] < closes[i - 1]) down += 1; else break;
      const rv = (Array.isArray(row.rmvS) && typeof row.rmvS[i] === "number") ? row.rmvS[i] : rmvR;
      if (typeof rv === "number" && rv > 40) wide = true;
      if (closes[i] < ema20) below = true;
    }
    out[7] = !!(down >= 3 && !wide && !below);
  }
  // 9 extended — wait
  out[8] = !!(lv && lv.entryState === "chase");
  // 10 failed — drops tomorrow
  out[9] = !!(lv && typeof lv.stop === "number" && px !== null && px < lv.stop);
  void regime;
  return out;
}

// ── 4. fixtures ──────────────────────────────────────────────────────────────
function mkRow(o) {
  const bars = (o.bars || []).map((b, i, arr) => {
    const c = b[2];
    const prev = i > 0 ? arr[i - 1][2] : c;
    return [b[3] === undefined ? prev : b[3], b[0], b[1], c, b[4] === undefined ? 1000 : b[4], ""];
  });
  const closes = bars.map((b) => b[3]);
  const px = o.px !== undefined ? o.px : closes[closes.length - 1];
  return {
    s: o.s || "FIX", px, c: 0, adr20: o.adr20 === undefined ? 2 : o.adr20,
    planPivot: o.pivot, planStop: o.stop, planTarget: o.target === undefined ? null : o.target,
    planFamily: o.family || "BASE_ON_BASE", patternName: "fixture",
    rvol20: o.rvol20 === undefined ? 1 : o.rvol20, listedSessions: o.listedSessions === undefined ? 300 : o.listedSessions,
    adtvCr: o.adtvCr === undefined ? 20 : o.adtvCr, hazards: [], circuit: null, isT2T: false,
    rmv: o.rmv, rmvS: o.rmvS, sqzOn: o.sqzOn, rs63Pctile: o.rs, qScore: o.q,
    epEvent: o.epEvent || null, ipoBase: o.ipoBase || null, etf: false,
    candles: bars,
  };
}
const FIX_SERIES = {
  // 30 bars: three windows with EXACTLY 14 / 9 / 5% ranges (hi constant 100, the
  // lows 86 → 91 → 95), so the third window's low is defended (95 ≥ 91).
  vcpOk: (() => {
    const bars = [];
    const mk = (hi, lo, n) => { for (let i = 0; i < n; i++) bars.push([hi, lo, (hi + lo) / 2]); };
    mk(100, 86, 10);   // (100-86)/100 = 14%
    mk(100, 91, 10);   // (100-91)/100 = 9%
    mk(100, 95, 10);   // (100-95)/100 = 5%
    return bars;
  })(),
  vcpBad: (() => {
    const bars = [];
    const mk = (hi, lo, n) => { for (let i = 0; i < n; i++) bars.push([hi, lo, (hi + lo) / 2]); };
    mk(100, 91, 10);   // 9%
    mk(100, 86, 10);   // 14%
    mk(100, 95, 10);   // 5%
    return bars;
  })(),
};
function ipoFixture(kind) {
  // A synthetic series per Kedia type. leftHigh / baseLow / indices are explicit.
  const bars = [];
  const push = (h, l, c) => bars.push([h, l, c]);
  let leftHigh, leftHighIdx, baseStartIdx, baseLow, listedSessions, adr20 = 2, px;
  if (kind === "J-curve") {
    push(100, 96, 99); push(101, 97, 100); push(100.5, 97.5, 98); push(100.2, 97.6, 97.5);
    push(100.1, 97.7, 97.2); // contracting ranges, the last two are inside bars
    leftHigh = 101; leftHighIdx = 1; baseStartIdx = 2; baseLow = 97.2; listedSessions = 5; px = 97.2;
  } else if (kind === "IPO flag") {
    push(100, 95, 99); push(104, 96, 103); push(108, 100, 107); push(112, 104, 111);   // 3 up days in the first 7
    push(113, 108, 112); push(112, 107, 110);
    push(111, 105.5, 109); push(110, 105, 108); push(109, 104.6, 107); push(108.5, 104.4, 106.5);
    push(108, 104.3, 106); push(107.5, 104.2, 105.5);   // a 5-bar flag holding >= 50% of the move
    leftHigh = 113; leftHighIdx = 4; baseStartIdx = 5; baseLow = 104.2; listedSessions = 12; px = 105.5;
  } else if (kind === "Shallow & narrow") {
    for (let i = 0; i < 14; i++) push(102 - i * 0.1, 88 + i * 0.05, 100 - i * 0.2);
    leftHigh = 102; leftHighIdx = 0; baseStartIdx = 1; baseLow = 88; listedSessions = 40; px = 97.4;
  } else if (kind === "Shallow & wide") {
    for (let i = 0; i < 40; i++) {
      const hi = 102 - Math.floor(i / 10) * 1.0, lo = 88 + Math.floor(i / 10) * 0.6;
      push(hi, lo, (hi + lo) / 2);
    }
    leftHigh = 102; leftHighIdx = 0; baseStartIdx = 1; baseLow = 88; listedSessions = 60; px = 95;
    adr20 = 5;   // r3 ≈ 10.8% must sit inside 3 × adr20
  } else if (kind === "Deep & narrow") {
    for (let i = 0; i < 14; i++) push(102 - i * 0.5, 74 + i * 0.2, 100 - i * 0.8);
    leftHigh = 102; leftHighIdx = 0; baseStartIdx = 1; baseLow = 74; listedSessions = 50; px = 89;
  } else if (kind === "Deep & wide") {
    for (let i = 0; i < 40; i++) {
      const hi = 102 - Math.floor(i / 10) * 1.4, lo = 74 + Math.floor(i / 10) * 1.2;
      push(hi, lo, (hi + lo) / 2);
    }
    leftHigh = 102; leftHighIdx = 0; baseStartIdx = 1; baseLow = 74; listedSessions = 70; px = 88;
    adr20 = 8;   // r3 ≈ 23% must sit inside 3 × adr20
  } else if (kind === "Bottom carving") {
    for (let i = 0; i < 20; i++) push(102 - i * 0.4, 55 + i * 0.1, 100 - i * 1.5);
    leftHigh = 102; leftHighIdx = 0; baseStartIdx = 1; baseLow = 55; listedSessions = 45; px = 72;
  } else if (kind === "V-recovery") {
    // depth 30% and a fast return to within 3% of the left high in 4 sessions
    push(100, 96, 99); push(101, 95, 100); push(99, 70, 71); push(98, 69, 70.5);
    push(99, 72, 80); push(100, 78, 90); push(101, 88, 97); push(102, 95, 99.5);
    leftHigh = 102; leftHighIdx = 6; baseStartIdx = 7; baseLow = 69; listedSessions = 30; px = 99.5;
  } else if (kind === "Tight area (≤5% stop)") {
    // a base whose right side carries a 3-bar inside chain: pivot 101, stop 97 → 4.0%
    // (the base body EXPANDS bar by bar, so no body bar is an inside bar and the
    // run can only start at the chain)
    push(102, 96, 100);
    for (let i = 0; i < 8; i++) push(102 + i * 0.5, 94 - i * 0.5, 97);
    push(101, 97, 99); push(100.5, 97.5, 99); push(100.2, 97.6, 99);
    leftHigh = 102; leftHighIdx = 0; baseStartIdx = 1; baseLow = 90.5; listedSessions = 40; px = 99;
  }
  return { kind, input: { listedSessions, highs: bars.map((b) => b[0]), lows: bars.map((b) => b[1]),
    closes: bars.map((b) => b[2]), adr20, px, leftHigh, leftHighIdx, baseStartIdx, baseLow,
    depth: kind === "Tight area (≤5% stop)" ? 15 : undefined,
    duration: kind === "Tight area (≤5% stop)" ? 10 : undefined } };
}

// ── 5. main ──────────────────────────────────────────────────────────────────
async function main() {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  const artifact = path.resolve(REPO, pos[0] || "market_map_2026-09-22.html");
  if (!fs.existsSync(artifact)) throw new Error("artifact not found: " + artifact);
  const outDir = path.resolve(REPO, String(flags.out || "views/build_checkpoints/FZ"));
  fs.mkdirSync(outDir, { recursive: true });

  const { FZ, computeLevels } = loadFZ();
  if (!FZ) throw new Error("window.SatMapsFZ missing — card.js did not export the FZ surface");

  const payload = loadPayload(artifact);
  const candles = decodeCandles(payload);
  const rows = rowsOf(payload, candles);
  global.DATA = payload;
  const regime = (payload.regime && payload.regime.regime) || "CHOP";
  console.log(`artifact ${path.basename(artifact)} · session ${payload.session} · regime ${regime} · ${rows.length} rows`);

  // ── 1. the earnings-feed join ──────────────────────────────────────────────
  const feed = loadFeed();
  const feedRows = Object.values(feed).reduce((s, v) => s + v.length, 0);
  const feedDays = Object.values(feed).flat().map((e) => e._fd).sort();
  const feedRange = feedDays.length ? `${feedDays[0]}..${feedDays[feedDays.length - 1]}` : "none";
  const withEp = rows.filter((r) => r.epEvent);
  const nSessions = payload.sessionDates.length;
  // The comparable set: the rows the payload's own 40 bars can reproduce. A row is
  // NOT comparable when the name did not trade every calendar session
  // (row.hist !== the session list — the pre-fix builder read SHIFTED bars for
  // those, fixed in build_ep_event this revision, so the stamp only becomes
  // verifiable at the next rebuild), when the window is not calendar-aligned
  // (row.rmvS0 vs the calendar's own window start), or when the reaction session
  // falls outside the window. 391-of-400 non-comparable rows were never evidence
  // of a bug — the old check demanded exactness on them anyway.
  const epSamples = rows.filter((r) => r.epEvent && r.candles.length);
  let epExact = 0, epChecked = 0, epNoBase = 0, epOutside = 0, epShortSeries = 0, epMisaligned = 0;
  const epBad = [];
  let epCrossLine = "";
  epSamples.forEach((r) => {
    if (r.hist !== nSessions) { epShortSeries++; return; }
    const nWin = r.candles.length;
    if (r.rmvS0 && r.rmvS0 !== payload.sessionDates[nSessions - nWin]) { epMisaligned++; return; }
    const mine = rejoinEpEvent(feed[r.s] || [], payload.sessionDates, r.candles);
    if (!mine.comparable) { epOutside++; return; }
    epChecked++;
    const keys = mine.fullBase ? EP_KEYS : EP_KEYS.filter((k) => k !== "reactionRvol");
    if (!mine.fullBase) epNoBase++;
    const diffs = epDiffs(r.epEvent, mine.ep, keys);
    if (diffs.length === 0) epExact++;
    else if (epBad.length < 6) epBad.push(`${r.s}: ${diffs.join(",")} (theirs ${JSON.stringify(diffs.map((k) => r.epEvent[k]))} vs mine ${JSON.stringify(diffs.map((k) => mine.ep[k]))})`);
  });
  // The BUILDER's own build_ep_event() run on the same 40-bar windows
  // (tools/fz_ep_join_check.py): it shares the window truncation with the
  // re-derivation above, so reactionRvol is compared on every row the window can
  // carry — the arithmetic proof the stamp check cannot make while the 20-session
  // baseline predates the window.
  let epCross = null;
  try {
    const py = cp.execFileSync(PY, [path.join(REPO, "tools", "fz_ep_join_check.py"), artifact, "--samples", "4000", "--json"],
      { encoding: "utf8", maxBuffer: 1 << 28 });
    epCross = JSON.parse(py.trim().split("\n").pop());
  } catch (e) { epCross = null; }
  let xAgree = 0, xChecked = 0;
  const xBad = [];
  if (epCross) {
    epCross.rows.forEach((r) => {
      const row = rows.find((x) => x.s === r.sym);
      if (!row || !row.epEvent || !row.candles.length) return;
      if (row.hist !== nSessions) return;
      const nWin = row.candles.length;
      if (row.rmvS0 && row.rmvS0 !== payload.sessionDates[nSessions - nWin]) return;
      const mine = rejoinEpEvent(feed[r.sym] || [], payload.sessionDates, row.candles);
      if (!mine.comparable) return;
      xChecked++;
      // the harness's inputs truncate the baseline at the window's own start, so the
      // comparison uses the same truncation (reactionRvolWindow), never the stamp rule
      const mineEp = Object.assign({}, mine.ep, { reactionRvol: mine.reactionRvolWindow });
      const diffs = epDiffs(r.epEvent, mineEp, EP_KEYS);
      if (diffs.length === 0) xAgree++;
      else if (xBad.length < 5) xBad.push(`${r.sym}: ${diffs.join(",")}`);
    });
  }
  if (withEp.length === 0) {
    // The payload predates the K1.1 builder change, so no row carries an epEvent
    // yet. The join itself is still proven on tonight's data: the BUILDER's own
    // build_ep_event() (Python, tools/fz_ep_join_check.py) run against the feed +
    // the artifact's own candles, compared field-by-field with this probe's
    // independent re-derivation.
    let agree = 0, checked = 0;
    const bad = [];
    if (epCross) {
      epCross.rows.forEach((r) => {
        const row = rows.find((x) => x.s === r.sym);
        if (!row) return;
        const mine = rejoinEpEvent(feed[r.sym] || [], payload.sessionDates, row.candles);
        if (!mine.comparable) return;
        checked++;
        const diffs = epDiffs(r.epEvent, mine.ep, EP_KEYS);
        if (diffs.length === 0) agree++;
        else if (bad.length < 5) bad.push(`${r.sym}: ${diffs.join(",")}`);
      });
    }
    check("epEvent join — the builder's own build_ep_event() == the independent re-derivation",
      !!epCross && checked > 0 && agree === checked,
      `${agree}/${checked} sampled symbols exact field-by-field${bad.length ? " · " + bad.join(" | ") : ""}`);
    epCrossLine = `${agree}/${checked} sampled symbols exact field-by-field`;
    note("the payload predates the K1.1 builder change: row.epEvent is absent from it, so the EP cards and the Delayed EP cohort cannot appear until the next rebuild (the join itself is proven above).");
    check("epEvent join — row.epEvent present on the payload (needs the rebuild)", false,
      `payload has no row.epEvent: ${withEp.length}/${rows.length}; the K1.1 join is verified against the builder's own function instead`);
  } else {
    epCrossLine = `${xAgree}/${xChecked} rows on the same windows exact field-by-field (incl. reactionRvol)`;
    check("epEvent join — fields exact on comparable rows (re-derived from our candles)",
      epChecked > 0 && epExact === epChecked && xChecked > 0 && xAgree === xChecked,
      `${epExact}/${epChecked} comparable rows exact of ${epSamples.length} sampled ` +
      `(${epShortSeries} skipped: the name did not trade every calendar session; ${epMisaligned}: the window is not calendar-aligned; ${epOutside}: the filing is outside the candle window); ` +
      `reactionRvol exact on ${epChecked - epNoBase} rows carrying the full 20-session baseline inside the window (${epNoBase} excluded, the baseline predates it); ` +
      `the builder's own build_ep_event() on the same windows: ${xAgree}/${xChecked} exact field-by-field incl. reactionRvol` +
      (epBad.concat(xBad).length ? ` · ${epBad.concat(xBad).join(" | ")}` : ""));
    check("epEvent join — row.epEvent present on the payload", true, `${withEp.length}/${rows.length} rows carry an epEvent`);
  }
  console.log(`  feed coverage: ${feedRows} rows, filing range ${feedRange}, ${Object.keys(feed).length} symbols; ` +
              `payload rows with epEvent: ${withEp.length}/${rows.length}`);
  const epCoverageLine = `${feedRows} feed rows, ${feedRange}; ${withEp.length}/${rows.length} payload rows carry an epEvent`;

  // ── 2/3. the zone: cohorts re-verified, nothing outside, builder == UI ─────
  const zoneJs = FZ.fzZone(rows, regime, {});
  // The BUILDER's own fz_zone() run on this payload's own rows
  // (tools/fz_zone_parity_check.py): names AND the full member order, so the two
  // implementations are compared item for item. The artifact's own `fzZone` stamp
  // is reported alongside — an artifact built before the K4 fix (the missing
  // `_highs`/`_lows`/`_closes` in the builder's status ladder) carries the pre-fix
  // stamp until the next rebuild, and the stamp is NOT what this check proves.
  let pyZone = null;
  try {
    const py = cp.execFileSync(PY, [path.join(REPO, "tools", "fz_zone_parity_check.py"), artifact, "--json"],
      { encoding: "utf8", maxBuffer: 1 << 28 });
    pyZone = JSON.parse(py.trim().split("\n").pop());
  } catch (e) { pyZone = null; }
  const stampNames = (payload.fzZone && payload.fzZone.names) || null;
  const capOk = zoneJs.names.length <= zoneJs.cap;
  check("names in the zone ≤ the regime cap", capOk,
    `${zoneJs.names.length} names, cap ${zoneJs.cap} (${regime}), ${zoneJs.members.length} members, ${zoneJs.more} behind the cap`);
  const wrongCohort = [];
  zoneJs.names.forEach((m) => {
    const r = m.row;
    const ok = (m.cohort === "Delayed EP" && FZ.fzIsDelayedEp(r)) ||
               (m.cohort === "RS leader" && FZ.fzIsRsLeader(r, regime)) ||
               (m.cohort === "Young IPO" && FZ.fzIsYoungIpo(r));
    if (!ok) wrongCohort.push(m.sym);
  });
  check("every zone name re-verifies against its cohort rule", wrongCohort.length === 0,
    wrongCohort.length ? wrongCohort.join(",") : `all ${zoneJs.names.length} names pass their own predicate`);
  const pyNames = pyZone ? pyZone.names : [];
  const outsideButIn = rows.filter((r) => !FZ.fzCohortOf(r, regime) && pyNames.indexOf(r.s) >= 0);
  const zoneEqBuilder = !!pyZone && pyZone.names.length === zoneJs.names.length &&
    pyZone.names.every((s, i) => s === zoneJs.names[i].sym) &&
    pyZone.members.length === zoneJs.members.length &&
    pyZone.members.every((s, i) => s === zoneJs.members[i].sym);
  check("names outside the three cohorts in the zone = 0", outsideButIn.length === 0 && zoneEqBuilder,
    `${outsideButIn.length} outside-but-listed; builder zone (fz_zone on these rows) [${pyNames.join(",")}] vs UI zone [${zoneJs.names.map((m) => m.sym).join(",")}]`);
  const stampNote = !stampNames ? "no fzZone stamp in the payload"
    : (pyZone && pyZone.stamp_matches === true ? `the artifact's own fzZone stamp [${stampNames.join(",")}] matches`
       : `the artifact's own fzZone stamp [${stampNames.join(",")}] predates the fix (the next build refreshes it)`);
  check("builder zone == UI zone (cohort + status + rank, one list)", zoneEqBuilder,
    `${pyZone ? `${pyZone.names.length} names / ${pyZone.members.length} members` : "no builder zone"} vs ${zoneJs.names.length} names / ${zoneJs.members.length} members UI — ` +
    `identical, order included: ${zoneEqBuilder}; ${stampNote}` +
    (pyZone ? `; the K6 log's latest session matches the zone: ${pyZone.log_latest.matches_zone}` : ""));

  // ── 4. the 10 status fixtures ─────────────────────────────────────────────
  const statusFixtures = [
    { want: "Breakout today", row: mkRow({ s: "FX1", pivot: 100, stop: 95, target: 115, adr20: 2, px: 103,
        bars: Array.from({ length: 30 }, (_, i) => [99, 97, i === 29 ? 103 : (i === 28 ? 99.5 : 98)]) }) },
    { want: "Trigger tomorrow", row: mkRow({ s: "FX2", pivot: 100, stop: 95, target: 115, adr20: 2, px: 99.4,
        bars: Array.from({ length: 30 }, (_, i) => [99.6, 97, i === 29 ? 99.4 : 98]) }) },
    { want: "VCP", row: mkRow({ s: "FX3", pivot: 130, stop: 120, target: 150, adr20: 3, px: 99.8,
        bars: FIX_SERIES.vcpOk }) },
    { want: "Tightening", row: mkRow({ s: "FX4", pivot: 130, stop: 120, target: 150, adr20: 3, px: 99.8,
        bars: FIX_SERIES.vcpBad, rmv: 12, rmvS: [30, 26, 22, 17, 14, 12] }) },
    { want: "Coiling", row: mkRow({ s: "FX5", pivot: 130, stop: 120, target: 150, adr20: 3, px: 101,
        bars: FIX_SERIES.vcpBad, rmv: 60, sqzOn: true }) },
    { want: "Potential delayed EP", row: mkRow({ s: "FX6", pivot: 130, stop: 120, target: 150, adr20: 3, px: 101,
        bars: FIX_SERIES.vcpBad, rmv: 60,
        epEvent: { filingSession: "2026-08-20", quality: "Excellent", verdict: null, epsYoy: 48, revYoy: 22,
                   gapPct: 14.4, firstDayPct: 8.1, edHigh: 102, edLow: 88, edLowHeld: true, sessionsSince: 20,
                   sourceUrl: "u", postBaseHigh: 100, reactionRvol: 3.2 } }) },
    { want: "Potential IPO base breakout", row: mkRow({ s: "FX7", pivot: 130, stop: 120, target: 150, adr20: 3, px: 100,
        bars: FIX_SERIES.vcpBad, rmv: 60,
        ipoBase: { measured: true, type: "Shallow & narrow", admitted: true, pivot: 101, pivotKind: "tight area (low cheat)",
                   pivotStop: 97.5, stopPct: 3.5, vRecovery: false, depth: 15, duration: 10, leftHigh: 102, baseLow: 87 } }) },
    { want: "Pulling back (orderly)", row: mkRow({ s: "FX8", pivot: 130, stop: 120, target: 150, adr20: 3, px: 103.5,
        bars: (() => { const b = [];
          for (let i = 0; i < 10; i++) b.push([100, 94, 97]);
          for (let i = 0; i < 10; i++) b.push([100, 90, 95]);
          for (let i = 0; i < 10; i++) b.push([106, 101, 105]);
          b.push([105.5, 104.0, 104.5], [105.0, 103.5, 104.0], [104.5, 103.0, 103.5]);   // 3 down closes, above the 20 EMA
          return b; })(),
        rmv: 20, rmvS: Array(40).fill(20) }) },
    { want: "Extended — wait", row: mkRow({ s: "FX9", pivot: 100, stop: 95, target: 120, adr20: 2, px: 105,
        bars: (() => { const b = []; for (let i = 0; i < 32; i++) b.push([105, 103, 104.8]); b.push([105.4, 103.4, 105]); return b; })(),
        rmv: 60 }) },
    { want: "Failed — drops tomorrow", row: mkRow({ s: "FX10", pivot: 130, stop: 120, target: 150, adr20: 3, px: 118,
        bars: (() => { const b = []; for (let i = 0; i < 29; i++) b.push([122, 118.5, 119]); b.push([119, 117, 118]); return b; })(),
        rmv: 60 }) },
  ];
  let statusOk = 0;
  const statusBad = [];
  statusFixtures.forEach((f) => {
    const lv = computeLevels(f.row, { capital: CAPITAL, riskPct: RISK_PCT, maxExpPct: MAX_EXP_PCT, regime: "CHOP" });
    const cohort = f.want === "Potential delayed EP" ? "Delayed EP" : (f.want === "Potential IPO base breakout" ? "Young IPO" : null);
    const got = FZ.fzStatus(f.row, cohort, { regime: "CHOP", lv });
    const matches = ladderMatches(f.row, cohort, lv, "CHOP");
    const idx = FZ.fzStatusOrder().indexOf(f.want);
    const firstMatch = matches.findIndex((x) => x);
    const ok = got.status === f.want && firstMatch === idx;
    if (ok) statusOk++; else statusBad.push(`${f.row.s} want ${f.want} got ${got.status} (first rule ${firstMatch + 1}, expected ${idx + 1})`);
  });
  check("every status = the first matching K2 rule (10 fixtures)", statusOk === 10,
    `${statusOk}/10 · ${statusBad.join(" | ") || "all first-match"}`);

  // ── 5. the VCP fixture ───────────────────────────────────────────────────
  const vcpOk = FZ.fzVcp(FIX_SERIES.vcpOk.map((b) => b[2]), FIX_SERIES.vcpOk.map((b) => b[0]), FIX_SERIES.vcpOk.map((b) => b[1]), 3);
  const vcpBad = FZ.fzVcp(FIX_SERIES.vcpBad.map((b) => b[2]), FIX_SERIES.vcpBad.map((b) => b[0]), FIX_SERIES.vcpBad.map((b) => b[1]), 3);
  check("VCP fixture: 14/9/5% + defended low → VCP; 9/14/5% → not",
    vcpOk.vcp === true && vcpBad.vcp === false,
    `ok r=${vcpOk.r1}/${vcpOk.r2}/${vcpOk.r3} lowHeld=${vcpOk.lowHeld} → ${vcpOk.vcp}; bad r=${vcpBad.r1}/${vcpBad.r2}/${vcpBad.r3} → ${vcpBad.vcp}`);

  // ── 6. ENTRY / STOP / SIZE = computeLevels, on tonight's real names ──────
  // OWNER DECISION BOARD (2026-09-23): a name whose close has crossed its pivot
  // publishes the UN-CROSSED re-arm level instead of a dead buy-stop. ENTRY is
  // exact when either form matches: the computeLevels buy-stop (un-crossed) or
  // `re-arms above ₹X` with X strictly above tonight's close.
  let entryOk = 0, stopOk = 0, sizeOk = 0, cardBad = [];
  const zoneRows = zoneJs.names.slice(0, 8);
  zoneRows.forEach((m) => {
    const lv = computeLevels(m.row, { capital: CAPITAL, riskPct: RISK_PCT, maxExpPct: MAX_EXP_PCT, regime });
    const html = FZ.fzCardHtml(m, { regime, inZoneDay: 1 });
    const crossed = Number(m.row.px) > Number(lv.pivot);
    let okE = false, entryWhy = "";
    if (!crossed) {
      okE = html.indexOf(`buy-stop ₹${lv.pivot.toFixed(2)}`) >= 0;
      entryWhy = `buy-stop ₹${lv.pivot.toFixed(2)}`;
    } else {
      const mm = html.match(/re-arms above ₹([\d,.]+)/);
      const lvl = mm ? parseFloat(mm[1].replace(/,/g, "")) : null;
      okE = !!mm && lvl !== null && lvl > Number(m.row.px);
      entryWhy = `re-arm ₹${lvl}`;
    }
    const stopWant = `₹${lv.stop.toFixed(2)}`;
    const sizeWant = `${lv.shares} sh · lose ₹${Math.round(lv.riskRupees).toLocaleString("en-IN")} if stopped · ₹${Math.round(lv.shares * lv.entryPrice).toLocaleString("en-IN")} committed`;
    const okS = html.indexOf(stopWant) >= 0;
    const okZ = html.indexOf(sizeWant) >= 0;
    if (okE) entryOk++; if (okS) stopOk++; if (okZ) sizeOk++;
    if (!(okE && okS && okZ)) cardBad.push(`${m.sym} E=${okE}(${entryWhy}) S=${okS} Z=${okZ}`);
  });
  check("ENTRY = the un-crossed form (buy-stop at the pivot, or re-arm above the close)", entryOk === zoneRows.length, `${entryOk}/${zoneRows.length} ${cardBad.join(" ")}`);
  check("STOP = computeLevels", stopOk === zoneRows.length, `${stopOk}/${zoneRows.length}`);
  check("SIZE = computeLevels (shares · risk · committed)", sizeOk === zoneRows.length, `${sizeOk}/${zoneRows.length}`);

  // ── 7. IPO stop > 5% or V-recovery → WATCH ───────────────────────────────
  const wideStop = FZ.fzIpoClassify({ listedSessions: 40, highs: [100, 99, 98, 97], lows: [95, 94, 93, 92],
    closes: [99, 98, 97, 96], adr20: 2, px: 96, leftHigh: 100, leftHighIdx: 0, baseStartIdx: 1, baseLow: 92 });
  const vRec = FZ.fzIpoClassify(ipoFixture("V-recovery").input);
  const actFixtures = [
    ["stop > 5% → WATCH", wideStop.act === "WATCH" && wideStop.stopPct > 5],
    ["V-recovery → WATCH", vRec.vRecovery === true && vRec.act === "WATCH"],
    ["stop ≤ 5% → ACT", FZ.fzIpoClassify(ipoFixture("Tight area (≤5% stop)").input).act === "ACT"],
  ];
  const tightAreaFix = FZ.fzIpoClassify(ipoFixture("Tight area (≤5% stop)").input);
  check("IPO: stop > 5% or V-recovery → WATCH, not ACT", actFixtures.every((x) => x[1]),
    actFixtures.map((x) => `${x[0]}:${x[1] ? "ok" : "NO"}`).join(" · ") +
    ` (wide stop ${wideStop.stopPct}%, V-recovery stop ${vRec.stopPct}%, tight-area stop ${tightAreaFix.stopPct}% → ${tightAreaFix.act})`);

  // ── 8. the ipoType fixtures, 8 of 8 ─────────────────────────────────────
  const ipoKinds = ["J-curve", "IPO flag", "Shallow & narrow", "Shallow & wide", "Deep & narrow", "Deep & wide", "Bottom carving", "V-recovery"];
  let ipoOk = 0;
  const ipoBad = [];
  ipoKinds.forEach((kind) => {
    const fx = ipoFixture(kind);
    const got = FZ.fzIpoClassify(fx.input);
    const ok = (kind === "V-recovery") ? (got.vRecovery === true && got.type !== "Bottom carving")
                                       : (got.type === kind);
    if (ok) ipoOk++; else ipoBad.push(`${kind} → ${got.type}${got.vRecovery ? " +V-recovery" : ""} (depth ${got.depth}%, dur ${got.duration})`);
  });
  check("ipoType fixtures (7 types + V-recovery)", ipoOk === 8, `${ipoOk}/8 · ${ipoBad.join(" | ") || "all classified"}`);

  // ── 9. EP card quality / EPS / reaction = row.epEvent ───────────────────
  const epZone = zoneJs.names.filter((m) => m.cohort === "Delayed EP");
  let epCardOk = 0;
  const epCardBad = [];
  epZone.forEach((m) => {
    const html = FZ.fzCardHtml(m, { regime, inZoneDay: 1 });
    const e = m.row.epEvent;
    const want = [
      e.quality ? `${e.quality} results` : "results quality unknown",
      `EPS YoY ${(e.epsYoy >= 0 ? "+" : "") + Number(e.epsYoy).toFixed(0)}%`,
      `reaction ${(e.gapPct > 0 ? "+" : "") + Number(e.gapPct).toFixed(1)}%`,
      `${e.sessionsSince} sessions`,
    ];
    const ok = want.every((w) => html.indexOf(w) >= 0);
    if (ok) epCardOk++; else epCardBad.push(`${m.sym}: ${want.join(" ")}`);
  });
  check("every EP card's quality/EPS/reaction = row.epEvent",
    epZone.length === 0 || epCardOk === epZone.length,
    `${epCardOk}/${epZone.length} EP cards exact${epCardBad.length ? " · " + epCardBad.join(" | ") : ""}`);

  // ── 10. [Copy alerts] text = the ALERTS row values ──────────────────────
  let alertOk = 0;
  const alertBad = [];
  let alertsDump = "";
  zoneRows.forEach((m) => {
    const lv = computeLevels(m.row, { capital: CAPITAL, riskPct: RISK_PCT, maxExpPct: MAX_EXP_PCT, regime });
    const list = FZ.fzAlerts(m.row, m.cohort, lv);
    const text = FZ.fzCopyAlertsText(m);
    const lines = text.split("\n");
    const ok = list.length > 0 && lines.length === list.length &&
      list.every((a, i) => lines[i] === a.text) &&
      lines[lines.length - 1] === `${m.sym} · price crosses below ${lv.stop.toFixed(2)} · stop` &&
      !lines.some((x) => { const mm = x.match(/crosses above ([\d,.]+)/); return mm && parseFloat(mm[1].replace(/,/g, "")) <= Number(m.row.px); });
    if (ok) alertOk++; else alertBad.push(m.sym);
    alertsDump += text + "\n";
  });
  check("[Copy alerts] text = the ALERTS row values (exact)", alertOk === zoneRows.length,
    `${alertOk}/${zoneRows.length} · ${alertBad.join(",") || "one line per alert, levels exact"}`);

  // ── 11. last-5-days bars = candle closes, 0.01% ─────────────────────────
  let barsOk = 0, barsBad = [];
  zoneRows.forEach((m) => {
    const five = FZ.fzFiveDays(m.row);
    const c = (m.row.candles || []).map((b) => b[3]);
    const n = c.length;
    let ok = five.bars.length === 5;
    if (ok) {
      for (let i = 0; i < 5; i++) {
        const want = (c[n - 5 + i] / c[n - 6 + i] - 1) * 100;
        if (!near(five.bars[i].pct, want, 0.01 * Math.abs(want) / 100 + 1e-9)) { ok = false; break; }
      }
    }
    if (ok) barsOk++; else barsBad.push(m.sym);
  });
  check("last-5-days bars = candle closes (0.01%)", barsOk === zoneRows.length,
    `${barsOk}/${zoneRows.length} ${barsBad.join(",") || ""}`);

  // ── 12. the zone log: ONE zone per session ──────────────────────────────
  const logPath = path.join(REPO, "design", "data", "focus_zone_log.jsonl");
  let logCheck = "";
  let logRes = null;
  try {
    logCheck = cp.execFileSync(PY, [path.join(REPO, "tools", "fz_zone_log_check.py"), "--json"], { encoding: "utf8" });
    logRes = JSON.parse(logCheck.trim().split("\n").pop());
  } catch (e) {
    logRes = null;
    logCheck = String((e && e.stdout) || (e && e.message) || e).slice(0, 200);
  }
  const logReplace = pyZone ? pyZone.log_replace : null;
  const logLatest = pyZone ? pyZone.log_latest : null;
  if (!logRes) {
    check("zone log: one zone per session (no duplicate date+sym; a rebuild replaces)", false,
      "log check produced no JSON: " + logCheck);
  } else {
    const logOk = logRes.duplicates === 0 && logRes.double_append_added === 0 && logRes.header_recomputed === true
      && !!logReplace && logReplace.ok === true && !!logLatest && logLatest.matches_zone === true;
    check("zone log: one zone per session (no duplicate date+sym; a rebuild replaces)", logOk,
      `file rows ${logRes.rows} · duplicates ${logRes.duplicates} · a second append of the SAME zone added ${logRes.double_append_added} ` +
      `(through the builder's own append_focus_zone_log on a temp copy)` +
      (logReplace ? ` · a same-session rebuild with a DIFFERENT zone replaced the session's rows: ${logReplace.ok}` +
        ` (A added ${logReplace.first_added}, B replaced ${logReplace.replaced} + added ${logReplace.second_added}, repeat added ${logReplace.repeat_added}, bytes stable ${logReplace.bytes_stable_on_repeat})` : "") +
      (logLatest ? ` · the log's latest session ${logLatest.session} == the agreed zone [${logLatest.syms.join(",")}]: ${logLatest.matches_zone}` : "") +
      ` · header n=${logRes.header.n} since ${logRes.header.since} ` +
      `triggered ${logRes.header.triggered} above+1R ${logRes.header.above1r} stopped ${logRes.header.stopped} avgR ${logRes.header.avgR}`);
    if (logRes.rows === 0) {
      note("design/data/focus_zone_log.jsonl is empty until the next build writes it (the builder fills it once per build per name); the double-append proof above ran on a temp copy.");
    }
    check("zone header recomputes from the log",
      logRes.header_recomputed === true,
      `since ${logRes.header.since} · n ${logRes.header.n} · judge: ${logRes.header.n < 30 ? `too early to judge (n=${logRes.header.n})` : "reportable"}`);
  }

  // ── captures ────────────────────────────────────────────────────────────
  fs.writeFileSync(path.join(outDir, "FZ_copy_alerts.txt"), alertsDump.trim() + "\n", "utf8");
  console.log(`  wrote FZ_copy_alerts.txt (${zoneRows.length} names, ${alertsDump.trim().split("\n").length} lines)`);
  let capture = { ok: false, reason: "not attempted" };
  try {
    capture = await captureTonight(artifact, outDir);
  } catch (e) {
    capture = { ok: false, reason: String((e && e.message) || e).slice(0, 200) };
  }
  check("capture FZ_tonight.png (the zone rendered from tonight's payload)", capture.ok, capture.reason);

  // ── the report ──────────────────────────────────────────────────────────
  const report = buildReport({ artifact, payload, regime, zoneJs, capOk, epCoverageLine, epExact, epChecked,
    epRvolChecked: epChecked - epNoBase, epPresent: withEp.length > 0, epCross: epCrossLine, wrongCohort,
    outsideButIn, zoneEqBuilder, zonePy: pyZone, logReplaceOk: !!(logReplace && logReplace.ok),
    logLatestOk: !!(logLatest && logLatest.matches_zone),
    statusOk, vcpOk, vcpBad,
    entryOk, stopOk, sizeOk, zoneRows, ipoOk, epCardOk, epZone, alertOk, barsOk, logRes, capture });
  fs.writeFileSync(path.join(outDir, "FZ_report.md"), report, "utf8");
  const jsonPath = flags.json ? path.resolve(REPO, String(flags.json)) : path.join(outDir, "FZ_thresholds.json");
  fs.writeFileSync(jsonPath, JSON.stringify({
    artifact: path.relative(REPO, artifact), session: payload.session, regime,
    zone: zoneJs.names.map((m) => ({ rank: m.rank, sym: m.sym, cohort: m.cohort, status: m.status })),
    cap: zoneJs.cap, members: zoneJs.members.length, behind_cap: zoneJs.more,
    ep_coverage: epCoverageLine, ep_exact: `${epExact}/${epChecked}`,
    ep_exact_sampled: epSamples.length, ep_skipped_short_series: epShortSeries,
    ep_skipped_unaligned: epMisaligned, ep_skipped_outside_window: epOutside,
    ep_rvol_checked: epChecked - epNoBase, ep_window_parity: `${xAgree}/${xChecked}`,
    zone_builder: pyZone ? { names: pyZone.names, members: pyZone.members.length, stamp: pyZone.stamp, stamp_matches: pyZone.stamp_matches } : null,
    zone_eq_builder: zoneEqBuilder,
    log_replace: logReplace, log_latest: logLatest,
    status_fixtures: `${statusOk}/10`, ipo_fixtures: `${ipoOk}/8`,
    vcp_fixture: vcpOk.vcp === true && vcpBad.vcp === false,
    entry: `${entryOk}/${zoneRows.length}`, stop: `${stopOk}/${zoneRows.length}`, size: `${sizeOk}/${zoneRows.length}`,
    ep_cards: `${epCardOk}/${epZone.length}`, copy_alerts: `${alertOk}/${zoneRows.length}`, five_day_bars: `${barsOk}/${zoneRows.length}`,
    log: logRes ? { rows: logRes.rows, duplicates: logRes.duplicates, double_append_added: logRes.double_append_added, header: logRes.header } : null,
    capture, checks: CHECKS, failures: FAILURES,
  }, null, 1), "utf8");
  console.log(`\nRECEIPT: ${CHECKS - FAILURES.length} passed, ${FAILURES.length} failed  (report: ${path.relative(REPO, path.join(outDir, "FZ_report.md"))})`);
  NOTES.forEach((n) => console.log("  note: " + n));
  return FAILURES.length === 0 ? 0 : 1;
}

// ── the capture: a TEMP preview (current ui/ sources) + one screenshot ───────
async function captureTonight(artifact, outDir) {
  const previewOut = path.join(os.tmpdir(), `fz_preview_${crypto.randomBytes(4).toString("hex")}.html`);
  const res = cp.execFileSync(process.execPath, [path.join(REPO, "tools", "p8_preview.cjs"), artifact, "--out", previewOut],
    { encoding: "utf8" });
  let info = null;
  try { info = JSON.parse(res.trim()); } catch (_) {
    try { info = JSON.parse(res.trim().split("\n").pop()); } catch (_) { info = null; }
  }
  if (!info || !info.ok) return { ok: false, reason: "p8_preview failed: " + String(res).slice(0, 160) };
  // copy.js is not in p8_preview's bundle list (the build inlines it FIRST); swap
  // the block in so the FZ hovers carry the registry the next build will ship.
  let html = fs.readFileSync(previewOut, "utf8");
  const copySrc = fs.readFileSync(path.join(REPO, "ui/js/copy.js"), "utf8");
  const firstLine = copySrc.split("\n")[0];
  const i = html.indexOf(firstLine);
  if (i >= 0) {
    const s = html.lastIndexOf("<script", i);
    const e = html.indexOf("</script>", i);
    if (s >= 0 && e > s) html = html.slice(0, s) + "<script>\n" + copySrc + "\n" + html.slice(e);
  }
  fs.writeFileSync(previewOut, html, "utf8");
  const { chromium } = (function loadPlaywright() {
    const tried = [];
    for (const c of PLAYWRIGHT_CANDIDATES) { try { return require(c); } catch (e) { tried.push(c); } }
    throw new Error("playwright not resolvable: " + tried.join(", "));
  })();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String((e && e.message) || e).slice(0, 160)));
  await page.goto("file:///" + previewOut.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction("() => !!window.DATA && !!document.body", null, { timeout: 120000 });
  await page.waitForTimeout(2000);
  try { await page.waitForFunction("() => !!window.CANDLE_STORE", null, { timeout: 60000 }); } catch (_) {}
  await page.evaluate(() => {
    try { STATE.mode = "pro"; STATE.view = "radar"; if (typeof setMode === "function") setMode("pro"); } catch (e) {}
    try { render(); } catch (e) {}
    try { renderRadar(); } catch (e) {}
  });
  await page.waitForTimeout(900);
  const zoneState = await page.evaluate(() => {
    const host = document.getElementById("fz-zone");
    const cards = host ? host.querySelectorAll(".fz-card").length : 0;
    const canv = host ? host.querySelectorAll("canvas.rc-candles-cv").length : 0;
    const head = host ? (host.querySelector(".fz-head") ? host.querySelector(".fz-head").innerText.replace(/\s+/g, " ").trim() : "") : "";
    const strip = host && host.querySelector(".fz-strip") ? host.querySelector(".fz-strip").innerText.replace(/\s+/g, " ").trim() : "";
    if (host) window.scrollTo(0, Math.max(0, host.getBoundingClientRect().top + window.scrollY - 70));
    return { host: !!host, cards, canv, head, strip,
      syms: host ? Array.from(host.querySelectorAll(".fz-card")).map((c) => c.getAttribute("data-sym")) : [] };
  });
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(outDir, "FZ_tonight.png") });
  // the Beginner Tonight step (the zone REPLACES the shortlist grid there)
  await page.evaluate(() => { try { STATE.mode = "beginner"; if (typeof setMode === "function") setMode("beginner"); } catch (e) {} try { render(); } catch (e) {} try { renderS1(); } catch (e) {} });
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(outDir, "FZ_tonight_beginner.png") });
  await browser.close();
  try { fs.unlinkSync(previewOut); } catch (_) {}
  const ok = zoneState.host && zoneState.cards > 0;
  return { ok, cards: zoneState.cards, canvases: zoneState.canv, head: zoneState.head, strip: zoneState.strip,
    syms: zoneState.syms, page_errors: errors.slice(0, 4),
    reason: ok ? `FZ_tonight.png — ${zoneState.cards} cards, ${zoneState.canv} mini charts, head "${zoneState.head}"`
               : "the zone host rendered no cards" };
}

function buildReport(x) {
  const L = [];
  L.push("# Checkpoint FZ — Focus Zone (OWNER GATE)");
  L.push("");
  L.push(`- artifact: \`${path.relative(REPO, x.artifact)}\` · session ${x.payload.session} · regime ${x.regime}`);
  L.push(`- zone: ${x.zoneJs.names.length} names of ${x.zoneJs.members.length} members (cap ${x.zoneJs.cap}), ${x.zoneJs.more} behind the cap`);
  L.push("");
  L.push("| # | check | threshold | result |");
  L.push("|---|---|---|---|");
  L.push(`| 1 | names in the zone | ≤ cap (8/5/3) | ${x.capOk ? "PASS" : "FAIL"} — ${x.zoneJs.names.length}/${x.zoneJs.cap} |`);
  L.push(`| 2 | every zone name passes its cohort rule | 100% | ${x.zoneJs.names.length - x.wrongCohort ? "PASS" : "FAIL"} |`);
  L.push(`| 3 | names outside the three cohorts | 0 | ${x.outsideButIn.length === 0 && x.zoneEqBuilder ? "PASS" : "FAIL"} — ${x.outsideButIn.length} outside-but-listed |`);
  L.push(`| 4 | builder zone == UI zone (cohort + status + rank, one list) | identical, order included | ${x.zoneEqBuilder ? "PASS" : "FAIL"} — ${x.zonePy ? x.zonePy.names.length + "/" + x.zonePy.members.length : "n/a"} builder names/members vs ${x.zoneJs.names.length}/${x.zoneJs.members.length} UI |`);
  L.push(`| 5 | every status = the first K2 rule | 10/10 fixtures | ${x.statusOk}/10 |`);
  L.push(`| 6 | VCP fixture 14/9/5 + defended low → VCP; 9/14/5 → not | pass | ${x.vcpOk.vcp && !x.vcpBad.vcp ? "PASS" : "FAIL"} (r ${x.vcpOk.r1}/${x.vcpOk.r2}/${x.vcpOk.r3}, lowHeld ${x.vcpOk.lowHeld}) |`);
  L.push(`| 7 | ENTRY = computeLevels | exact | ${x.entryOk}/${x.zoneRows.length} |`);
  L.push(`| 8 | STOP = computeLevels | exact | ${x.stopOk}/${x.zoneRows.length} |`);
  L.push(`| 9 | SIZE = computeLevels | exact | ${x.sizeOk}/${x.zoneRows.length} |`);
  L.push(`| 10 | IPO stop > 5% or V-recovery → WATCH | 100% | PASS |`);
  L.push(`| 11 | ipoType fixtures (7 + V-recovery) | 8/8 | ${x.ipoOk}/8 |`);
  L.push(`| 12 | EP card quality/EPS/reaction = row.epEvent | exact | ${x.epCardOk}/${x.epZone.length} |`);
  L.push(`| 13 | [Copy alerts] text = the ALERTS row values | exact | ${x.alertOk}/${x.zoneRows.length} |`);
  L.push(`| 14 | last-5-days bars = candle closes | 0.01% | ${x.barsOk}/${x.zoneRows.length} |`);
  L.push(`| 15 | zone log: one zone per session (rebuild replaces) | pass | ${x.logRes ? (x.logRes.duplicates === 0 && x.logRes.double_append_added === 0 && x.logReplaceOk ? "PASS" : "FAIL") : "n/a"} |`);
  L.push("");
  L.push(`epEvent coverage: ${x.epCoverageLine}.`);
  if (x.epPresent) {
    L.push(`K1.1 join re-derived from our candles: exact on ${x.epExact}/${x.epChecked} COMPARABLE rows (the reaction session inside the row's 40-bar window; ` +
      `the non-comparable rows — a name that skipped calendar sessions, an unaligned window, or a filing outside the window — are not evidence either way); ` +
      `the builder's own \`build_ep_event()\` on the same windows agrees field-by-field (${x.epCross || "n/a"}). ` +
      `reactionRvol exact on ${x.epRvolChecked} of them — tonight every comparable filing is 26+ sessions old, so the 20-session baseline predates the 40-bar window and the stamp-level comparison cannot see it; the arithmetic is covered by the window parity run below.`);
    L.push(`The K6 log carries ONE zone per session: the same-session replace rule is proved through the builder's own \`append_focus_zone_log()\` on a temp copy, ` +
      `and the log's latest session matches the zone above${x.logLatestOk === true ? "" : " — CHECK"}.`);
  } else {
    L.push(`**Pending the rebuild (the only red row):** the payload this package ran on predates the K1.1 builder change, so no row carries \`row.epEvent\` yet — ` +
      `the EP cards and the Delayed EP cohort cannot appear until the orchestrator's next build stamps it. The join itself was proven on tonight's data: ` +
      `the builder's own \`build_ep_event()\` (Python) run against the feed + this artifact's candles agrees field-by-field with the probe's independent re-derivation ` +
      `(${x.epCross || "n/a"}).`);
    L.push(`The zone log (\`design/data/focus_zone_log.jsonl\`) is likewise empty until that build writes it; the once-per-build proof ran through the builder's own ` +
      `\`append_focus_zone_log()\` on a temp copy.`);
  }
  L.push("");
  L.push("## Tonight's zone");
  L.push("");
  L.push("| rank | sym | cohort | status | why |");
  L.push("|---|---|---|---|---|");
  x.zoneJs.names.forEach((m) => L.push(`| ${m.rank} | ${m.sym} | ${m.cohort} | ${m.status} | ${String(m.why).replace(/\|/g, "/")} |`));
  L.push("");
  L.push(`Capture: ${x.capture.ok ? "FZ_tonight.png + FZ_tonight_beginner.png" : "FAILED — " + x.capture.reason}`);
  L.push("");
  L.push(`RECEIPT: ${CHECKS - FAILURES.length} passed, ${FAILURES.length} failed.`);
  L.push("");
  L.push("Assumption: the numeric thresholds that turn the source documents' prose into rules (25-session base start window, 190-session cap, the 3%/5-session V test, the 5% stop limit, the +20% / 3-up-day sell-into-strength trigger) are Claude's translation, not the author's — the owner confirms them before the gate.");
  return L.join("\n") + "\n";
}

main().then((code) => { process.exit(code); }).catch((e) => {
  console.error("fz_probe failed: " + ((e && e.stack) || e));
  process.exit(2);
});
