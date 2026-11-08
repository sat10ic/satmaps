/**
 * SatMaps TradingView Lightweight Charts Engine
 * Provides reactive, GPU-accelerated candlestick charting with:
 * - 40D OHLCV Candlesticks & Volume overlay
 * - 10-EMA (cyan) & 20-EMA (amber)
 * - Anchored VWAP (AVWAP): auto-anchors to IPO listing day, EP catalyst date, or 40D cycle low
 * - NO ADR band on the chart: the legacy +/-1.5xADR20 band was removed (FEATURE_MATRIX F11 + owner law).
 *   ADR Max (THRUST_ADRMAX_V1, TV parity) is a stock-card number, never a plotted line.
 * - Tactical Trade Plan levels (Trigger dashed cyan, Stop dashed red, Target dashed green)
 *   drawn from computeLevels(row) — the same helper the card/drawer/sizing panels use,
 *   with the same gates (a plan the card withholds is not drawn here either).
 * - Real-time crosshair HUD updating OHLCV, RMV tightness score and Burst Power
 *   (the old header claimed ChopScore; the HUD never showed it — corrected 2026-09-22,
 *   V1_MASTER §4.1. ChopScore is a per-row builder field, not a chart readout).
 * - Opt-in overlay-canvas layers: squeeze dots (row.sqzS), a 20-bar Donchian
 *   channel computed in JS from the candle buffer, a Weinstein stage layer
 *   (row.wStageS + a 150-session SMA of closes) and a WIB / 3WTC weekly layer
 *   (row.wibS/wibHi/wibLo + row.wtc3S/wtc3Lo/wtc3Hi). All default OFF, all
 *   display-only and dormant when their inputs are absent.
 * - Master 4.3 (2026-09-22) - defaults and visuals: ON by default = EMA 10/20,
 *   base box, risk/reward plan, volume/PP; OFF by default = grid, squeeze dots,
 *   Donchian, tight zones. Tight zones are a HATCHED outline (never mistakable
 *   for the teal base box), Donchian is a neutral grey dash, the squeeze rail
 *   carries an inline DOM label, the workspace stacks its right-axis level tags
 *   with leader lines, and the 'base start' label sits on a clear lane beside
 *   the box instead of on the candles.
 * - C7 (2026-09-23) - the RMV STRIP IS DELETED (code, toggle, label and CSS).
 *   The price chart carries plain-word annotations instead: chartAnnotations()
 *   implements the seven C7.2 rules with every threshold in ONE ANNOT_RULES
 *   block, density is <=1 callout per 5 bars and <=8 per chart, and placement
 *   uses 3 lanes above the highs / 3 below the lows (a callout that fits no lane
 *   is dropped and counted in the footnote). Display only - never grade or size.
 *   The crosshair HUD shows `RMV 8 (raw) · 14 (5-bar avg)` for the hovered bar.
 * - Addendum C1-C6 (2026-09-23) in the same file: C1 the EMAs are SEEDED with
 *   the SMA of the first `period` bars and nothing is drawn before that bar (or
 *   the builder's full-history ema*S are drawn when present); C2 the drawer and
 *   the expanded card draw up to 120 bars (the row sparkline keeps 40); C3 the
 *   right-axis tags live in the gutter lane and never cross the candles; C4 the
 *   base-start / base-low labels sit on a clear lane; C5 the target line is
 *   dashed --positive (#3fbf7f) with its R:R tag; C6 the mini chart's y-range
 *   comes from the candles only, with a 4px `stop ↓` edge arrow when the stop is
 *   off-range.
 */

(function (window) {
  "use strict";

  if (!window.LightweightCharts) {
    console.error("LightweightCharts library not loaded");
    return;
  }

  const LC = window.LightweightCharts;

  // Newsprint restyle (HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE
  // 2026-09-27 §5.11): the chart ground, axes, grid and plan-line colours read
  // the SAME CSS custom properties the rest of the shell already themes with
  // (hero.css `html[data-theme="signal"]`), so this file never hardcodes a
  // second palette that can drift from the shipped tokens. `cssVar` falls back
  // to the previous dark-theme literal when the property is absent (unit
  // sandboxes / a page without the theme attribute) — never a throw, never a
  // blank chart.
  function cssVar(name, fallback) {
    try {
      if (typeof getComputedStyle !== "function" || typeof document === "undefined") return fallback;
      const v = getComputedStyle(document.documentElement).getPropertyValue(name);
      return (v && v.trim()) || fallback;
    } catch (e) { return fallback; }
  }
  const CHART_BG = cssVar("--sig-paper", "#080c10");
  const CHART_INK = cssVar("--sig-ink", "#94a3b8");
  const CHART_AXIS_BORDER = cssVar("--sig-ink", "#1e293b");
  const CHART_TRIGGER_COLOR = cssVar("--sig-cobalt", "#38bdf8");
  const CHART_STOP_COLOR = cssVar("--down", "#ef4444");
  const CHART_UP_COLOR = cssVar("--up", "#00e0a4");
  const CHART_DOWN_COLOR = cssVar("--down", "#ff4d6a");
  // newsprint chip surface (labels, tags, legend): paper fill + ink-muted
  // leader + ink text baseline; per-item colour (trigger/stop/target/etc.)
  // still rides on top as the chip's border + glyph colour.
  const NIGHT_EDITION = typeof document !== "undefined" && document.documentElement && document.documentElement.dataset.edition === "night";
  const CHIP_BG = NIGHT_EDITION
    ? "rgba(18, 18, 18, 0.96)" : "rgba(255, 253, 247, 0.92)";
  const LEVEL_TAG_TEXT = cssVar("--sig-ink", "#121212");
  const CHIP_BORDER = NIGHT_EDITION
    ? "rgba(244, 241, 234, 0.72)" : "rgba(18, 18, 18, 0.35)";
  const CHIP_LEADER = cssVar("--ink-muted", "#94a3b8");

  // Master 4.3 (2026-09-22): the shipped grid-line colour lives in ONE place now,
  // because the 'grid' layer switch re-applies the grid options on every toggle.
  // Newsprint: gridlines are ink at ~10% (addon §5.9), not white-on-black.
  const GRID_LINE_COLOR = cssVar("--sig-ink", "#121212") === "#121212" ? "rgba(18, 18, 18, 0.10)" : "rgba(255, 255, 255, 0.03)";

  // C5 (2026-09-23): the plan's target colour is the design token --positive
  // (#3fbf7f, ui/css/app.css). The chart drew #10b981 for the target line and its
  // chip, a different green from the one the rest of the product uses for a
  // target - the M-lane flagged it. ONE constant, used by the price line and by
  // the two right-axis chips (Target + the R:R tag).
  // Newsprint: this is now the --up token (up-green), never invented if the
  // target value itself is absent (unchanged gating below).
  const TARGET_COLOR = cssVar("--up", "#3fbf7f");

  // Phase 2b: the chart reads the trade plan through the ONE helper (guide §0.4
  // rule 5 / §2.2). This module used to hand-copy the formula (T8) and could draw
  // a plan the card had withheld. When the helper is absent (unit sandboxes that
  // load this file alone) the chart draws no plan lines instead of guessing.
  // A.1 (layer 2 — "how to read it"): the copy registry (ui/js/copy.js) is inlined
  // before this file. Every read site below — the layer note, the rail labels —
  // takes its sentence from there, so the chart and the card cannot drift apart.
  // No registry (a Node sandbox) means no title, never a throw.
  function copyText(key, extra) {
    try {
      if (window.SATMapsCopy && typeof window.SATMapsCopy.title === "function") return window.SATMapsCopy.title(key, extra);
    } catch (e) { /* no registry */ }
    return "";
  }
  function stampCopy(el, key, extra) {
    if (!el || !key || typeof el.setAttribute !== "function") return el;
    const t = copyText(key, extra);
    if (!t) return el;
    el.setAttribute("data-explain", key);
    el.setAttribute("title", t);
    return el;
  }

  function planLevelsFor(row) {
    if (!row) return null;
    const fn = window.computeLevels;
    if (typeof fn !== "function") return null;
    try {
      return fn(row);
    } catch (e) {
      return null;
    }
  }

  // Master 4.2 #3 (2026-09-22): say it when the session the anchor actually
  // landed on is not the date the data named (EP results / listing / base-start
  // dates are calendar days and can fall on a non-session day).
  function anchorOffNote(res) {
    if (!res || res.exact || !res.off) return "";
    return ` (anchor ${res.off} session${res.off === 1 ? "" : "s"} off)`;
  }

  // ========================================================================
  // C7 (2026-09-23) — CHART ANNOTATIONS replace the RMV strip.
  // design/DESIGN_UPLIFT_V1_2026-09-23.md C7: the 26px smoothed-RMV rail is
  // deleted (it plotted a 16-53 range as a flat line, fabricated RMV 0 for a
  // null, and was off by default). In its place the PRICE chart carries
  // plain-word callouts in the style of the owner's reference charts
  // (TSLA 2013 / PTON 2020 / ANF 2023): a small rounded box with a thin leader
  // line to the bar.
  //
  //   chartAnnotations(row, bars)  -> [{barIdx, kind, text, anchor, ...}]
  //
  // Seven kinds, one function, every threshold in the ANNOT_RULES block below.
  // DISPLAY ONLY: this never writes to the row, never grades and never sizes.
  // The discretionary labels in the owner's references (Clear pivot, Another
  // area to trade, Counter-trend rally, Relative tight consolidation, hand-drawn
  // pivot lines) depend on the annotator's judgement and are NOT automated here.
  //
  // Data sources, in order (C7.1 is a builder addition, so both are handled):
  //   RMV   row.rmvR  (raw 0-100, ints)      -> row.rmvS (smoothed) fallback
  //   EMA   row.ema10S/ema20S/ema50S (full-history, from Python)
  //                                          -> client EMA seeded with the SMA of
  //                                             the first `period` bars (C1)
  // Every consumer logs `rmvR pending` (console.info, once per symbol) while the
  // raw series is absent, and the HUD drops the `(raw)` half of its readout.
  // ========================================================================

  // The thresholds, in ONE block. Every value is Claude's READING of the owner's
  // reference charts (uplift C7.2) — not validated. Owner-tunable; they must run
  // through TRADE_EDGE_16Y_PLAN_2026-09-23.md as an exploratory v2 policy input
  // before any of them affects grade or sizing.
  const ANNOT_RULES = {
    rmvTightMax: 15,        // tight: rmvR[i] <= 15 on the RMV 0-100 scale
    rmvWideMin: 80,         // wide-loose: rmvR >= 80
    wideOfBars: 3,          // ... on >= 3 of the last 5 bars
    wideWindow: 5,
    pullbackAdrMax: 1.0,    // pullback-tight: |close-20EMA|/close*100 <= 1.0 x ADR
    breakoutVolMult: 1.5,   // breakout: volume >= 1.5 x avg(volume, i-20..i-1)
    breakoutVolBars: 20,    // the average's own window
    breakoutVolMinBars: 5,  // fewer prior bars than this -> the rule cannot fire
    outsideCloseFrac: 0.7,  // outside-bull: close >= low + 0.7 x range
    outsideAfterBars: 5,    // ... within 5 bars after a tight bar / tight zone
    extendedAdr: 2.5,       // extended: (close-10EMA)/close*100 / ADR >= 2.5
    zoneTightMax: 15,       // tight-zone: row.rmvZones already encodes smoothed RMV <= 15
    // ---- density and placement (C7.3 / R10) -------------------------------
    maxPer5Bars: 1,         // at most one callout per 5 bars
    windowBars: 5,          // ... the 5-bar window that rule is measured over
    // At most 6 per chart. This was 8, and 8 was too many: measured on the live drawer
    // for DIVGIITTS on 2026-09-26, 6 callout boxes produced 5 OVERLAPPING pairs - "Tight
    // · RMW 1" was painted on top of RMW 3, RMW 7 and two others. The lane allocator
    // keeps a box only when it fits a free lane, so a cap this high fills every lane
    // with near-identical "Tight · RMW n" labels and the last one wins the z-order. Six
    // keeps the highest-priority signals (see `priority` below) without burying them.
    maxPerChart: 6,         // at most 6 per chart (most recent win within the cap)
    lanesPerSide: 3,        // 3 lanes above the highs, 3 below the lows
    laneGapY: 3,            // px between stacked callouts in one lane
    laneGapX: 4,            // px between two boxes sharing a lane
    leaderOffset: 10,       // px from the wick (C7.3)
    priority: ["breakout", "outside-bull", "pullback-tight", "tight-zone", "extended", "wide-loose", "tight"],
    // Degradation used ONLY while the builder's ema*S are absent (C7.1 pending):
    // a 40-bar buffer has no 50-EMA, so the `tight` context falls back to
    // 10-EMA > 20-EMA and the callout's hover line says the 50-EMA is pending.
    // false = `tight` fires only on the full 3-line context.
    contextFallback2Line: true,
  };

  // Text, anchor and tone per kind. `numbers` is built per callout from the
  // rule's own readings; the single-text rules (pullback-tight) use one string
  // consistently. Tones map to the design tokens: accent / positive / caution /
  // negative — TEXT ONLY, the boxes stay neutral (C7.3).
  const ANNOT_KINDS = {
    tight: { words: "Tight", numbers: null, anchor: "below", tone: "accent" },
    "tight-zone": { words: "Tight consolidation", numbers: null, anchor: "below", tone: "accent" },
    "pullback-tight": { words: "Tight range on pullback", numbers: "Tight range on pullback", anchor: "below", tone: "accent" },
    breakout: { words: "Breakout", numbers: null, anchor: "above", tone: "positive" },
    "outside-bull": { words: "Buy outside bullish", numbers: "Outside day \u2191", anchor: "below", tone: "positive" },
    extended: { words: "Extended \u2014 don't chase", numbers: null, anchor: "above", tone: "caution" },
    "wide-loose": { words: "Getting wide \u2014 trend may be ending", numbers: "Wide \u00b7 RMV 80+ \u00b7 below 20 EMA", anchor: "above", tone: "negative" },
  };
  const ANNOT_TONES = { accent: "var(--accent)", positive: "var(--positive)", caution: "var(--caution)", negative: "var(--negative)" };
  // THE DEFAULT-ON SET (owner instruction 2026-09-23). `tight` and `breakout`
  // only; the other five kinds (tight-zone, pullback-tight, outside-bull,
  // extended, wide-loose) draw only when the chart toolbar's toggle is on.
  // Flipping the default after the agreement test is a ONE-LINE change here.
  // The gate is applied by the DISPLAY call (drawAnnotations passes `kinds`), so
  // this engine function still exercises all seven rules for the Node test.
  const ANNOT_DEFAULT_ON = ["tight", "breakout"];

  const numOrNull = (v) => {
    if (v === null || v === undefined || v === "") return null;
    const n = Number(v);
    return isFinite(n) ? n : null;
  };

  // One bar, however the caller hands it over: [o,h,l,c,v,date] (the engine's own
  // formatted candles), {time,open,high,low,close,volume} (the engine's candle
  // objects) or an already-normalised annotation bar. Unknown -> null.
  function annotBar(bar) {
    if (!bar) return null;
    let o, h, l, c, v, t;
    if (Array.isArray(bar)) {
      o = bar[0]; h = bar[1]; l = bar[2]; c = bar[3]; v = bar[4]; t = bar[5];
    } else if (bar.h !== undefined && bar.c !== undefined && bar.open === undefined) {
      o = bar.o; h = bar.h; l = bar.l; c = bar.c; v = bar.v; t = bar.t;   // normalised
    } else {
      o = bar.open; h = bar.high; l = bar.low; c = bar.close; v = bar.volume; t = bar.time;
    }
    const oo = numOrNull(o), hh = numOrNull(h), ll = numOrNull(l), cc = numOrNull(c);
    if (hh === null || ll === null || cc === null) return null;
    return { o: oo, h: hh, l: ll, c: cc, v: numOrNull(v), t: (t === null || t === undefined) ? "" : String(t) };
  }

  // C1: EMA seeded with the SMA of the first `period` closes; nothing is drawn
  // before that seed bar (the array holds nulls there). A missing close carries
  // the previous EMA forward and leaves that slot null — never a fabricated 0.
  function seededEMA(closes, period) {
    const n = Array.isArray(closes) ? closes.length : 0;
    const out = new Array(n).fill(null);
    const p = Math.max(1, Number(period) || 1);
    if (!n) return out;
    const k = 2 / (p + 1);
    let seedSum = 0, seedCount = 0, ema = null;
    for (let i = 0; i < n; i++) {
      const c = numOrNull(closes[i]);
      if (ema === null) {
        if (c === null) continue;
        seedSum += c; seedCount++;
        if (seedCount < p) continue;
        ema = seedSum / seedCount;      // the SMA of the first `period` bars
        out[i] = Math.round(ema * 100) / 100;
        continue;
      }
      if (c === null) continue;
      ema = c * k + ema * (1 - k);
      out[i] = Math.round(ema * 100) / 100;
    }
    return out;
  }

  // A row series aligned to the bar buffer from the END (newest bar = newest
  // value), the alignment the RMV strip always used: a shorter series (40 today)
  // against a longer buffer (120 after addendum C2) leaves the older bars null
  // instead of shifting every value.
  function alignSeries(series, n) {
    const out = new Array(n).fill(null);
    if (!Array.isArray(series) || !series.length) return out;
    const shift = n - series.length;
    for (let i = 0; i < series.length; i++) {
      const j = i + shift;
      if (j < 0 || j >= n) continue;
      out[j] = numOrNull(series[i]);
    }
    return out;
  }

  // The annotation inputs for one row + bar buffer. Builder series win; the client
  // fallback (C1 seeded EMA / smoothed RMV) is used while C7.1 is pending, and
  // `pending` names exactly what is missing.
  function annotSeriesFor(row, bars) {
    const list = (Array.isArray(bars) ? bars : []).map(annotBar);
    const n = list.length;
    const closes = new Array(n).fill(null);
    for (let i = 0; i < n; i++) closes[i] = list[i] ? list[i].c : null;
    const hasRmvR = !!(row && Array.isArray(row.rmvR) && row.rmvR.length);
    const hasEma = (key) => !!(row && Array.isArray(row[key]) && row[key].length);
    const pick = (key, period) => (hasEma(key)
      ? { series: alignSeries(row[key], n), source: "builder" }
      : { series: seededEMA(closes, period), source: "client" });
    const e10 = pick("ema10S", 10), e20 = pick("ema20S", 20), e50 = pick("ema50S", 50);
    const pending = [];
    if (!hasRmvR) pending.push("rmvR");
    if (e10.source !== "builder") pending.push("ema10S");
    if (e20.source !== "builder") pending.push("ema20S");
    if (e50.source !== "builder") pending.push("ema50S");
    return {
      rmvRaw: hasRmvR ? alignSeries(row.rmvR, n) : alignSeries(row.rmvS, n),
      rmvAvg: alignSeries(row.rmvS, n),
      rmvSource: hasRmvR ? "rmvR" : (row && Array.isArray(row.rmvS) && row.rmvS.length ? "rmvS (fallback)" : "none"),
      ema10: e10.series, ema20: e20.series, ema50: e50.series,
      emaSource: (e10.source === "builder" && e20.source === "builder" && e50.source === "builder") ? "builder" : "client",
      pending: pending,
    };
  }

  // Words / Numbers text + the one-line hover rule for one callout (C7.3).
  function annotText(kind, d, mode) {
    const K = ANNOT_KINDS[kind];
    if (!K) return { text: kind, hover: "" };
    const r1 = (v) => (v === null || v === undefined) ? "\u2014" : (Math.round(v * 10) / 10);
    let numbers = K.numbers;
    let hover = "";
    if (kind === "tight") {
      numbers = `Tight \u00b7 RMV ${r1(d.rmv)}`;
      hover = `RMV ${r1(d.rmv)} = today's range is small vs the last 3 bars`;
      if (d.degraded) hover += " (50-EMA pending: context read as 10-EMA > 20-EMA)";
    } else if (kind === "tight-zone") {
      numbers = `Tight \u00b7 ${d.bars} bars \u00b7 RMV ${r1(d.min)}`;
      hover = `${d.bars} bars with smoothed RMV \u2264 ${ANNOT_RULES.zoneTightMax} \u2014 compression, not a trigger (the pivot is the trigger)`;
    } else if (kind === "pullback-tight") {
      hover = `tight range with the close ${r1(d.distAdr)} ADR from the 20-EMA \u2014 an orderly pullback, not a break`;
      if (d.degraded) hover += " (50-EMA pending: context read as 10-EMA > 20-EMA)";
    } else if (kind === "breakout") {
      numbers = `Breakout \u00b7 vol ${r1(d.volMult)}\u00d7`;
      hover = `close ${r1(d.close)} crossed the base top ${r1(d.baseHi)} on ${r1(d.volMult)}\u00d7 the 20-bar average volume`;
    } else if (kind === "outside-bull") {
      hover = `outside day (higher high, lower low) closing in the top ${Math.round((1 - ANNOT_RULES.outsideCloseFrac) * 100)}% of its range, ${d.since} bars after a tight bar`;
    } else if (kind === "extended") {
      numbers = `Extended +${r1(d.adr)} ADR`;
      hover = `${r1(d.adr)} ADR above the 10-EMA \u2014 don't chase, wait for the pullback`;
    } else if (kind === "wide-loose") {
      hover = `RMV ${r1(d.max)} on ${d.hits} of the last ${ANNOT_RULES.wideWindow} bars and the close is below the 20-EMA \u2014 the trend may be ending`;
    }
    return { text: (mode === "words" ? K.words : (numbers || K.words)), hover: hover };
  }

  // C7.3 density: at most one callout per 5 bars and at most R.maxPerChart per chart.
  // Collisions inside a 5-bar window are settled by ANNOT_RULES.priority; the
  // scan then skips past the winner's own window, so any two kept callouts are
  // >= 5 bars apart by construction. Over the chart limit the most recent win.
  // Returns { items, dropped } — dropped is the count the footnote reports.
  function annotDensity(cands, rules) {
    const R = rules || ANNOT_RULES;
    const rank = (k) => { const i = R.priority.indexOf(k); const j = R.priority.indexOf("tight"); return i < 0 ? (j < 0 ? R.priority.length : j) : i; };
    const sorted = (Array.isArray(cands) ? cands.slice() : [])
      .sort((a, b) => (a.barIdx - b.barIdx) || (rank(a.kind) - rank(b.kind)));
    const kept = [];
    let dropped = 0, i = 0;
    const win_bars = Math.max(1, R.windowBars || R.maxPer5Bars);
    while (i < sorted.length) {
      const start = sorted[i].barIdx;
      const group = [];
      let j = i;
      while (j < sorted.length && sorted[j].barIdx <= start + win_bars - 1) { group.push(sorted[j]); j++; }
      group.sort((a, b) => (rank(a.kind) - rank(b.kind)) || (a.barIdx - b.barIdx));
      const win = group[0];
      kept.push(win);
      // every OTHER candidate inside the winner's own 5-bar window is a signal the
      // density rules hid - the footnote counts them, none is silently lost
      const end = win.barIdx + win_bars - 1;
      while (i < sorted.length && sorted[i].barIdx <= end) {
        if (sorted[i] !== win) dropped++;
        i++;
      }
    }
    let items = kept;
    if (items.length > R.maxPerChart) {
      dropped += items.length - R.maxPerChart;
      items = items.slice(items.length - R.maxPerChart);
    }
    // COLLAPSE REPEATS OF ONE SIGNAL KIND. The 5-bar rule spaces callouts in TIME, but
    // the lane allocator stacks them in a 3-lane column, so four "Tight · RMW n"
    // labels six bars apart still land on top of each other. Measured on DIVGIITTS
    // (2026-09-26): 6 boxes, 5 overlapping pairs, one label painted over three others.
    //
    // SCOPE, and this is the part that matters: only the CONTEXT-WEAKENING kinds collapse,
    // because those are the ones that produce near-identical labels ("Tight · RMW 1",
    // "Tight · RMW 3", "Tight · RMW 7") differing only in a number. Structural signals -
    // breakout, outside-bull, extended - each describe a DIFFERENT event and must all
    // survive; collapsing them silently deleted a distinct signal and broke the density
    // fixture that asserts breakout@4 and wide-loose@3 both stand.
    const COLLAPSE_KINDS = { "tight": true, "tight-zone": true, "wide-loose": true };
    const seenKind = Object.create(null);
    const deduped = [];
    for (const it of items) {
      const k = it.kind || "signal";
      if (COLLAPSE_KINDS[k]) {
        if (seenKind[k]) { dropped++; continue; }
        seenKind[k] = true;
      }
      deduped.push(it);
    }
    items = deduped;
    return { items: items, dropped: dropped };
  }

  // C7.3 lanes: 3 lanes above the highs, 3 below the lows, assigned greedily
  // left to right. A callout that fits no lane is DROPPED (never overlapped) and
  // counted. Pure geometry: `geom` carries the lane y's (already outside the
  // visible price action), the pane limit and the box metrics, so the Node test
  // can exercise the assignment without a browser.
  function assignAnnotLanes(items, geom) {
    const R = ANNOT_RULES;
    const g = geom || {};
    const placed = [], dropped = [];
    const lanes = { above: [[], [], []], below: [[], [], []] };
    const order = (Array.isArray(items) ? items.slice() : []).sort((a, b) => (a.x - b.x) || (a.barIdx - b.barIdx));
    order.forEach((it) => {
      const side = it.anchor === "above" ? "above" : "below";
      const ys = (g.laneYs && g.laneYs[side]) || [];
      const w = Math.max(1, it.w), h = Math.max(1, it.h);
      const x1 = it.x - w / 2, x2 = it.x + w / 2;
      for (let k = 0; k < Math.min(R.lanesPerSide, ys.length); k++) {
        const y = numOrNull(ys[k]);
        if (y === null) continue;
        if (y < 2 || y + h > (g.maxY === undefined ? 1e9 : g.maxY)) continue;   // lane off the pane
        if (x1 < (g.minX === undefined ? -1e9 : g.minX) || x2 > (g.maxX === undefined ? 1e9 : g.maxX)) continue;
        const clash = lanes[side][k].some((r) => !(x2 + R.laneGapX <= r.x1 || x1 - R.laneGapX >= r.x2));
        if (clash) continue;
        lanes[side][k].push({ x1: x1, x2: x2, y: y });
        placed.push(Object.assign({}, it, { lane: k, laneY: y }));
        return;
      }
      dropped.push(it);
    });
    return { placed: placed, dropped: dropped };
  }

  // The seven rules (uplift C7.2), evaluated per bar. Returns the density-filtered
  // callout list; the array also carries `.dropped` (density-suppressed signals)
  // and `.diag` (why a rule did not fire) for the report and the Node test.
  function chartAnnotations(row, bars, opts) {
    const o = opts || {};
    const R = o.rules || ANNOT_RULES;
    const mode = o.mode === "words" ? "words" : "numbers";
    // an unusable bar stays in place as null - dropping it would shift every
    // barIdx the caller maps back to its own buffer
    const list = (Array.isArray(bars) ? bars : []).map(annotBar);
    const out = [];
    out.dropped = 0;
    out.diag = {};
    if (!row || !list.length) return out;
    const n = list.length;
    const s = annotSeriesFor(row, list);
    const adr = numOrNull(row.adr20);
    const baseHi = numOrNull(row.baseHi);
    const dates = list.map((b) => (b ? b.t.substring(0, 10) : ""));
    const idxOfDate = (d) => {
      const want = String(d === null || d === undefined ? "" : d).substring(0, 10);
      return want ? dates.indexOf(want) : -1;
    };
    const zones = Array.isArray(row.rmvZones) ? row.rmvZones : [];
    const baseStartIdx = idxOfDate(row.baseStart);
    const diag = {
      bars: n, adr20: adr, rmv_source: s.rmvSource, ema_source: s.emaSource, pending: s.pending,
      skipped_context: 0, skipped_adr: 0, skipped_vol_window: 0, zones_in_window: 0, zones_out_of_window: 0,
      null_rmv_bars: 0, fired: {}, before_density: 0,
    };
    out.diag = diag;
    for (let i = 0; i < n; i++) if (s.rmvRaw[i] === null) diag.null_rmv_bars++;

    // uptrend context ema10S > ema20S > ema50S (long-only tool: a tight bar in a
    // downtrend is a short setup and is not labelled)
    const context = (i) => {
      const a = s.ema10[i], b = s.ema20[i], c = s.ema50[i];
      if (a === null || b === null) return null;
      if (c === null) {
        if (!R.contextFallback2Line) return null;
        return { ok: a > b, degraded: true };
      }
      return { ok: (a > b && b > c), degraded: false };
    };

    // rule 1/3 — tight (a local RMV trough) and pullback-tight (tight on an
    // orderly pullback to the 20-EMA)
    const tightAt = (i) => {
      const v = s.rmvRaw[i];
      if (v === null || v > R.rmvTightMax) return null;
      const prev = s.rmvRaw[i - 1];
      if (prev === null || prev === undefined) return null;      // no trough without the left neighbour
      if (v > prev) return null;
      if (i < n - 1) {                                           // the newest bar compares with i-1 only
        const next = s.rmvRaw[i + 1];
        if (next === null || next === undefined) return null;
        if (v > next) return null;
      }
      const cx = context(i);
      if (cx === null) { diag.skipped_context++; return null; }
      if (!cx.ok) return null;
      return { rmv: v, degraded: cx.degraded };
    };
    const pullbackAt = (i, tight) => {
      const e20 = s.ema20[i], e10 = s.ema10[i], c = list[i].c;
      if (adr === null) { diag.skipped_adr++; return null; }
      if (e20 === null || e10 === null || !(c > 0)) return null;
      const distAdr = Math.abs(c - e20) / c * 100 / adr;
      if (distAdr > R.pullbackAdrMax) return null;
      if (!(e10 > e20)) return null;
      return { distAdr: distAdr };
    };

    // rule 2 — tight-zone (an entry of row.rmvZones: >= 2 consecutive smoothed
    // RMV <= 15). The bracket spans s..e; a zone that started before the buffer
    // reports the bars the buffer can see.
    const zoneCands = [];
    zones.forEach((z) => {
      if (!z) return;
      const i0 = idxOfDate(z.s), i1 = (z.e === null || z.e === undefined) ? i0 : idxOfDate(z.e);
      const end = i1 >= 0 ? i1 : i0;
      if (end < 0) { diag.zones_out_of_window++; return; }
      diag.zones_in_window++;
      const start = i0 >= 0 ? i0 : 0;
      zoneCands.push({
        barIdx: end, kind: "tight-zone",
        d: { bars: Math.max(1, end - start + 1), min: numOrNull(z.min), zone: z, clipped: i0 < 0 },
      });
    });
    const zoneEnds = {};
    zoneCands.forEach((zc) => { zoneEnds[zc.barIdx] = true; });

    // rule 5 support — bars that were tight (or ended a tight zone); outside-bull
    // must land within 5 bars after one of them
    const tightBars = {};
    for (let i = 0; i < n; i++) {
      if (tightAt(i)) tightBars[i] = true;
      if (zoneEnds[i]) tightBars[i] = true;
    }

    for (let i = 0; i < n; i++) {
      const bar = list[i];
      if (!bar) continue;                  // unusable bar: never index-shifted
      const rng = bar.h - bar.l;
      const fired = [];

      // rule 1/3 — tight / pullback-tight (pullback-tight REPLACES tight)
      const tight = tightAt(i);
      if (tight) {
        const pb = pullbackAt(i, tight);
        if (pb) fired.push({ kind: "pullback-tight", d: Object.assign({}, tight, pb) });
        else fired.push({ kind: "tight", d: tight });
      }
      // rule 2 — tight-zone
      zoneCands.forEach((zc) => { if (zc.barIdx === i) fired.push({ kind: "tight-zone", d: zc.d }); });
      // rule 4 — breakout (close crosses the row's current base top on volume)
      if (baseHi !== null && i >= 1 && list[i - 1]) {
        const from = baseStartIdx >= 0 ? baseStartIdx : 0;   // base start before the buffer -> the whole buffer is inside it
        if (i >= from && bar.c > baseHi && list[i - 1].c <= baseHi) {
          const lo = Math.max(0, i - R.breakoutVolBars), prior = list.slice(lo, i).filter(Boolean);
          const vols = prior.map((b) => b.v).filter((v) => v !== null && isFinite(v));
          if (vols.length < R.breakoutVolMinBars) diag.skipped_vol_window++;
          else {
            const avg = vols.reduce((a, b) => a + b, 0) / vols.length;
            if (avg > 0 && bar.v !== null && bar.v >= R.breakoutVolMult * avg) {
              fired.push({ kind: "breakout", d: { volMult: bar.v / avg, close: bar.c, baseHi: baseHi } });
            }
          }
        }
      }
      // rule 5 — outside-bull (outside day closing strong, within 5 bars after tight)
      if (i >= 1 && list[i - 1]) {
        const p = list[i - 1];
        if (bar.h > p.h && bar.l < p.l && rng > 0 && bar.c >= bar.l + R.outsideCloseFrac * rng) {
          let since = null;
          for (let k = 1; k <= R.outsideAfterBars; k++) {
            if (i - k >= 0 && tightBars[i - k]) { since = k; break; }
          }
          if (since !== null) fired.push({ kind: "outside-bull", d: { since: since } });
        }
      }
      // rule 6 — extended (first bar of each run only)
      if (adr !== null && adr > 0) {
        const e10 = s.ema10[i];
        if (e10 !== null && bar.c > 0) {
          const extAdr = (bar.c - e10) / bar.c * 100 / adr;
          if (extAdr >= R.extendedAdr) {
            const prev = (i > 0) ? s.ema10[i - 1] : null;
            const prevExt = (prev !== null && list[i - 1] && list[i - 1].c > 0) ? ((list[i - 1].c - prev) / list[i - 1].c * 100 / adr) : null;
            if (prevExt === null || prevExt < R.extendedAdr) fired.push({ kind: "extended", d: { adr: extAdr } });
          }
        }
      }
      // rule 7 — wide-loose (first bar of each run only)
      {
        const lo = Math.max(0, i - R.wideWindow + 1);
        let hits = 0, max = null;
        for (let k = lo; k <= i; k++) {
          const v = s.rmvRaw[k];
          if (v !== null && v >= R.rmvWideMin) { hits++; if (max === null || v > max) max = v; }
        }
        const e20 = s.ema20[i];
        if (hits >= R.wideOfBars && e20 !== null && bar.c < e20) {
          const plo = Math.max(0, (i - 1) - R.wideWindow + 1);
          let pHits = 0, pOk = false;
          for (let k = plo; k <= i - 1; k++) { const v = s.rmvRaw[k]; if (v !== null && v >= R.rmvWideMin) pHits++; }
          const pe20 = (i > 0) ? s.ema20[i - 1] : null;
          const pb = (i > 0) ? list[i - 1] : null;
          pOk = (pHits >= R.wideOfBars && pe20 !== null && pb !== null && pb.c < pe20);
          if (!pOk) fired.push({ kind: "wide-loose", d: { max: max, hits: hits } });
        }
      }

      if (!fired.length) continue;
      const rank = (k) => { const x = R.priority.indexOf(k); return x < 0 ? R.priority.length : x; };
      fired.sort((a, b) => rank(a.kind) - rank(b.kind));
      const win = fired[0];
      const K = ANNOT_KINDS[win.kind];
      const t = annotText(win.kind, win.d, mode);
      diag.fired[win.kind] = (diag.fired[win.kind] || 0) + 1;
      out.push({
        barIdx: i, kind: win.kind, text: t.text, anchor: K.anchor, hover: t.hover,
        numbers: annotText(win.kind, win.d, "numbers").text, words: K.words,
        tone: K.tone, color: ANNOT_TONES[K.tone], priority: rank(win.kind), d: win.d,
        date: dates[i],
      });
    }

    diag.before_density = out.length;
    // C7 DEFAULT-ON FALLBACK (owner instruction 2026-09-23): the agreement test
    // cannot run yet (no TSLA reference, no 10 labelled charts, and the payload
    // carries <= 40 bars), so only the two kinds with the strongest reading ship
    // DEFAULT-ON; the other five wait behind the chart toolbar's toggle, OFF by
    // default. ONE named constant — flipping the future default is this line.
    // `opts.kinds` is the allow-list the DISPLAY path passes (drawAnnotations);
    // this engine function itself still evaluates all seven rules, so the Node
    // test keeps exercising every kind.
    const allow = Array.isArray(o.kinds) ? o.kinds : null;
    let gated = out;
    if (allow) {
      gated = out.filter((c) => allow.indexOf(c.kind) >= 0);
      diag.kind_gated = true;
      diag.kinds_on = allow.slice();
    } else {
      diag.kind_gated = false;
      diag.kinds_on = Object.keys(ANNOT_KINDS);
    }
    const dens = annotDensity(gated, R);
    const final = dens.items;
    final.dropped = dens.dropped;
    final.diag = diag;
    diag.kept = final.length;
    return final;
  }

  class SatMapsTVChart {
    constructor(container, options = {}) {
      this.container = typeof container === "string" ? document.getElementById(container) : container;
      if (!this.container) throw new Error("Chart container element not found");
      this.isWorkspace = options.isWorkspace ?? false;
      this.isDrawer = options.isDrawer ?? (!this.isWorkspace && this.container && this.container.id === "drawer-tv-chart");
      this.chart = null;
      this.candleSeries = null;
      this.volumeSeries = null;
      this.ema10Series = null;
      this.ema20Series = null;
      this.avwapSeries = null;
      this.priceLines = [];
      // Phase 2b: the crosshair-leave branch has no seriesData map, so the last
      // real indicator values are cached here and reused. Before this, leaving the
      // pane blanked 10-EMA / 20-EMA / AVWAP to "₹—" (owner's screenshot).
      this.lastIndicators = { ema10: null, ema20: null, avwap: null };
      this.lastPlan = null;
      // C7 (2026-09-23): the RMV strip's canvas is gone. The annotation state is
      // the callout boxes (DOM, hoverable) + the measured rects the overlap audit
      // reads back, the dropped/hidden counters and the footnote element.
      this.annotLayerEl = null;
      this.annotRects = [];
      this.annotDropped = 0;       // rule signals suppressed by density
      this.annotLaneDropped = 0;   // visible callouts that fit no lane
      this.annotFootnoteEl = null;
      this.rmvSeriesCache = null;  // {sym, raw, avg} end-aligned to candleData
      this.annotPendingLogged = null;   // symbol the `rmvR pending` note was logged for
      // Master 4.2 #4 (2026-09-22): honest layer notes - the reason a layer that
      // is ON cannot draw (pill title + ONE small chart-corner element).
      this.layerNotes = {};
      this.layerNoteEl = null;
      // Master 4.3 (2026-09-22) - layer DEFAULTS: the working layers are ON
      // (EMA 10/20 - base box - risk/reward plan - volume/PP), the reference
      // layers are OFF (grid - squeeze dots - Donchian - tight zones). `grid` was
      // missing from this map entirely: the pill existed but toggleLayer() treated
      // the name as unknown, so the background grid could not be switched off at
      // all. It is a real layer now (applyGridLayer).
      // C7 (2026-09-23): the RMV-strip layer key is DELETED together with its
      // strip - the annotations are not a layer, they are part of the price chart.
      this.activeLayers = {
        ema: true,
        avwap: true,
        base: true,
        plan: true,
        vol: true,
        grid: false,
        // tightzones: hatched zone box + 'TIGHT' tags from row.rmvZones
        // squeezedots: opt-in TTM-squeeze dot rail from row.sqzS (display-only)
        // donchian20: opt-in 20-bar Donchian channel from the candle buffer
        // stagew: opt-in Weinstein layer - 150-session SMA + stage-transition
        //   tags from row.wStageS / row.wStage (localStorage: satmaps_stagew)
        // wibwtc: opt-in weekly layer - WIB high/low from row.wibS/wibHi/wibLo
        //   + 3-week tight-close band from row.wtc3S/wtc3Lo/wtc3Hi
        //   (localStorage: satmaps_wibwtc). Both keys default false and are
        //   applied by app.js's CW_PERSISTED_LAYERS map, exactly like the key above.
        tightzones: false,
        squeezedots: false,
        donchian20: false,
        stagew: false,
        wibwtc: false,
      };
      // Newsprint drawer (screen 03): candles, thin plan bands, and the gutter.
      // Workspace layers stay on. The drawer does not mount EMA, AVWAP, base, or volume.
      if (!this.isWorkspace) {
        this.activeLayers.ema = false;
        this.activeLayers.avwap = false;
        this.activeLayers.base = false;
        this.activeLayers.vol = false;
      }
      this.currentStock = null;
      this.currentCandles = [];
      this.resizeObserver = null;
      // C1 (P3-40, 2026-09-23): the R-ladder rail. A 64px DOM column to the RIGHT
      // of the chart's price scale; the workspace chart gives up 64px of its own
      // width for it (see initChart), so the rail never covers the candles or the
      // axis. `rRailRects` is the probe's read-back (one row per tick).
      this.rRailEl = null;
      this.rRailRects = [];
      this.rRailSkipped = 0;
      this.rRailRaf = null;
      this.initChart();
    }

    initChart() {
      this.container.innerHTML = "";
      // C1 (P3-40): the rail owns the last 64px of the chart pane. Set BEFORE the
      // container rect is read, so createChart() is sized for the narrowed box and
      // the ResizeObserver never sees a width the chart did not ask for.
      if (this.isWorkspace) this.container.style.width = "calc(100% - 64px)";
      this.ensureRRail();
      // C7 (2026-09-23): innerHTML wipe dropped the annotation boxes + footnote too
      this.annotLayerEl = null;
      this.annotFootnoteEl = null;
      this.annotRects = [];
      this.layerNoteEl = null;    // ... and any previous layer-note element
      this.seriesLegendEl = null; // ... and the EMA/AVWAP legend row (defect 4)
      // ... and every inline label / level tag (they live inside this container)
      this.layerLabelEls = {};
      this.levelTagRects = [];
      this.zoneRects = [];
      this.baseStartLabelRect = null;

      const rect = this.container.getBoundingClientRect();
      const width = Math.max(300, rect.width || this.container.clientWidth || (this.isWorkspace ? 900 : 380));
      const height = Math.max(180, rect.height || this.container.clientHeight || (this.isWorkspace ? 480 : 200));

      // bananapatterns-style shaded base box: an overlay canvas above the
      // chart canvas, repainted whenever the visible range changes
      this.boxCanvas = document.createElement("canvas");
      this.boxCanvas.className = "tv-base-box-overlay";
      // A.1: the overlay canvas (base box, tight zones, squeeze rail, level tags)
      // carries the chart's own read line, so its canvas-internal labels are
      // covered by the nearest DOM control.
      stampCopy(this.boxCanvas, "cw-chart");
      Object.assign(this.boxCanvas.style, {
        position: "absolute", inset: "0", pointerEvents: "none", zIndex: "3",
      });
      this.container.style.position = this.container.style.position || "relative";
      this.container.appendChild(this.boxCanvas);

      this.chart = LC.createChart(this.container, {
        width: width,
        height: height,
        layout: {
          background: { type: "solid", color: CHART_BG },
          textColor: CHART_INK,
          fontSize: 11,
          fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        },
        grid: {
          vertLines: { color: GRID_LINE_COLOR },
          horzLines: { color: GRID_LINE_COLOR },
        },
        crosshair: {
          mode: LC.CrosshairMode.Normal,
          vertLine: {
            color: CHART_TRIGGER_COLOR,
            width: 1,
            style: LC.LineStyle.Dashed,
            labelBackgroundColor: CHART_INK,
          },
          horzLine: {
            color: CHART_TRIGGER_COLOR,
            width: 1,
            style: LC.LineStyle.Dashed,
            labelBackgroundColor: CHART_INK,
          },
        },
        rightPriceScale: {
          borderColor: CHART_AXIS_BORDER,
          // Reserve a distinct band for the custom level tags after the library's
          // own left-aligned price labels. Native axis text keeps the inner 56px;
          // custom tags use the outer band and cannot paint over it.
          minimumWidth: 112,
          scaleMargins: {
            top: 0.08,
            bottom: 0.22,
          },
        },
        timeScale: {
          borderColor: CHART_AXIS_BORDER,
          timeVisible: true,
          secondsVisible: false,
          rightOffset: 2, // breathing room after the last bar (was flush at the pane edge)
        },
        handleScroll: { mouseWheel: true, pressedMouseMove: true },
        handleScale: { axisPressedMouseMove: true, mouseWheel: true, pinch: true },
      });

      // 1. Candlestick Series
      // Newsprint (addon §5.11): up candles are hollow ink (fill dropped, ink
      // border/wick), down candles stay a solid fill in the down-red token —
      // "the existing convention recoloured", not a new convention.
      this.candleSeries = this.chart.addCandlestickSeries({
        upColor: "rgba(0,0,0,0)",
        downColor: CHART_DOWN_COLOR,
        borderUpColor: CHART_INK,
        borderDownColor: CHART_DOWN_COLOR,
        wickUpColor: CHART_INK,
        wickDownColor: CHART_DOWN_COLOR,
        // Keep the native last-value badge neutral/legible in both editions;
        // candle fill, wick, and border semantics remain unchanged.
        priceLineColor: CHART_INK,
      });

      // C6 (addendum, 2026-09-23): the drawer / expanded-card MINI chart scales to
      // the candles only, so a far-away stop or target cannot squash them flat
      // (BLUESTONE, FEDDERSHOL). The workspace keeps the library autoscale - its
      // plan lines must stay visible there.
      if (!this.isWorkspace) this.applyMiniYRange();

      // 2. Volume Histogram Series (Bottom 20%)
      this.volumeSeries = this.chart.addHistogramSeries({
        priceFormat: { type: "volume" },
        priceScaleId: "vol_scale",
        // The volume axis uses the same neutral native badge background.
        priceLineColor: CHART_INK,
      });
      this.chart.priceScale("vol_scale").applyOptions({
        scaleMargins: {
          top: 0.80,
          bottom: 0.0,
        },
      });

      // Master 4.3 (2026-09-22): the two PANE-level layers are applied from the
      // state map instead of the constructor options - the grid is off by
      // default, and the volume pane's margins follow the volume layer.
      this.applyGridLayer();
      this.applyVolumePane(this.activeLayers.vol);
      if (!this.isWorkspace) this.applyDrawerChartChrome();

      // 3. EMA 10 (Cyan)
      // Owner-gate defect 4 (2026-09-27): `title` made Lightweight Charts draw
      // its OWN floating label at the line's last point, on top of the candles
      // — that's what piled up against the Trigger/Stop/Target/Last axis tags
      // in the audit screenshot. The name now lives ONLY in the top-left
      // legend row (updateSeriesLegend below); the series itself carries no
      // title and no last-value marker.
      this.ema10Series = this.chart.addLineSeries({
        color: "#38bdf8",
        lineWidth: 1.5,
        priceLineVisible: false,
        lastValueVisible: false,
      });

      // 4. EMA 20 (Amber)
      this.ema20Series = this.chart.addLineSeries({
        color: "#f59e0b",
        lineWidth: 1.5,
        priceLineVisible: false,
        lastValueVisible: false,
      });

      // 5. AVWAP (Emerald/Teal)
      this.avwapSeries = this.chart.addLineSeries({
        color: "#2dd4bf",
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: false,
      });

      // Wire Crosshair Event
      this.chart.subscribeCrosshairMove((param) => {
        this.handleCrosshair(param);
      });

      // bananapatterns-style base box + tight zones + RMV strip: repaint on pan/zoom
      this.chart.timeScale().subscribeVisibleLogicalRangeChange(() => this.repaintOverlay());

      // Resize observer
      if (window.ResizeObserver) {
        this.resizeObserver = new ResizeObserver((entries) => {
          if (!entries || !entries.length) return;
          const { width: newW, height: newH } = entries[0].contentRect;
          if (newW > 0 && newH > 0 && this.chart) {
            this.chart.resize(Math.floor(newW), Math.floor(newH));
            this.repaintOverlay();
          }
        });
        this.resizeObserver.observe(this.container);
      }
    }

    // Overlay-canvas prep shared by every overlay painter: sizes the canvas to
    // the container (DPR-aware) and returns { ctx, w, h }; clears it when
    // `clear` is true. Returns null when the canvas/container is unusable.
    prepOverlay(clear) {
      const cv = this.boxCanvas;
      if (!cv || !this.chart) return null;
      const w = this.container.clientWidth, h = this.container.clientHeight;
      if (!w || !h) return null;
      const dpr = window.devicePixelRatio || 1;
      if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
        cv.width = Math.round(w * dpr);
        cv.height = Math.round(h * dpr);
        cv.style.width = w + "px";
        cv.style.height = h + "px";
      }
      const ctx = cv.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (clear) ctx.clearRect(0, 0, w, h);
      return { ctx: ctx, w: w, h: h };
    }

    // Single repaint entry point for the overlay canvas + the annotations.
    // Called on pan/zoom, resize, renderStock and layer toggles.
    repaintOverlay() {
      this.squeezeDotsDrawn = false;   // re-set by drawSqueezeDots() when it paints
      this.drawBaseBox();   // clears the canvas
      this.drawPlanBands(); // low-ink stop/reward zones from the already-computed plan
      // stagew + wibwtc draw calls quarantined 2026-09-22: the stopped agent left
      // this.drawWibWtc()/this.drawStageW() called but never defined (every repaint
      // threw). Layers re-enter only through the pixel gate - see .hermes/plans/
      // 2026-09-22_004621-visual-upgrade-and-chart-indicator-validation.md.
      this.drawDonchian20(); // channel lines, under the zone tags
      this.drawTightZones(); // painted on top of the cleared canvas
      this.drawSqueezeDots(); // dot rail, near the plot bottom
      this.drawMiniEdgeArrows(); // C6: the drawer mini-chart's off-range stop arrow
      // C7 (2026-09-23): the RMV strip's draw call is GONE - the chart annotates
      // the price action instead. Recomputed here, so every pan/zoom re-runs the
      // lanes against the VISIBLE bars only.
      this.drawAnnotations();
      this.updateLayerLabels(); // master 4.3 #7: inline rail labels follow the painters
      this.updateSeriesLegend(); // owner-gate defect 4: EMA/AVWAP legend row, top-left
      this.drawLevelTags();     // master 4.3 #8: stacked right-axis tags, on top
      this.renderRRail();       // C1 (P3-40): the R-ladder rail follows the same repaint
      // C1 (P3-40): lightweight-charts settles its price scale on its OWN render
      // frame, which can land after this synchronous repaint (measured: the first
      // symbol opened after boot was 9px stale). One extra pass on the next frame
      // re-reads priceToCoordinate once the scale has settled. Exactly one pending
      // frame pass at a time — the rail never schedules a loop of its own.
      // Owner-gate defect 2: the chip-fallback correction below used to run only
      // for the workspace (renderRRail is a workspace-only rail); now the drawer
      // also owns its level-tag stack (drawLevelTags) and can hit the same
      // first-render race (axis width unknown yet), so the correction pass runs
      // for both — renderRRail itself stays workspace-only.
      if (!this.rRailRaf && typeof requestAnimationFrame === "function") {
        const needGutter = !this.isWorkspace && !(this.priceAxisWidth() > 0);
        this.rRailRaf = requestAnimationFrame(() => {
          this.rRailRaf = null;
          if (this.isWorkspace) this.renderRRail();
          // C2 (P3-41): the same settled-scale frame undoes the first-render
          // library chips (see updatePriceLines) - one re-derive, once.
          if (this.chipFallback && this.priceAxisWidth() > 0) {
            this.chipFallback = false;
            try { this.updatePriceLines(); } catch (e) {}
          }
          if (needGutter && this.priceAxisWidth() > 0) {
            try { this.repaintOverlay(); } catch (e) {}
          }
        });
      }
    }

    // ---- Honest layer notes (master 4.2 #4, 2026-09-22) --------------------
    // A layer that is ON but cannot draw says so instead of silently drawing
    // nothing: the reason rides the layer pill's title AND one small
    // chart-corner element (class 'cw-layer-note'). No invented data - the note
    // IS the feature. Notes are per layer; when the last one clears, the element
    // is dropped and every pill title is put back the way the shell shipped it.
    setLayerNote(layerName, note) {
      if (!this.layerNotes) this.layerNotes = {};
      if (note) this.layerNotes[layerName] = String(note);
      else delete this.layerNotes[layerName];
      this.renderLayerNotes();
    }

    renderLayerNotes() {
      const notes = this.layerNotes || {};
      const names = Object.keys(notes);
      // pill titles: append the reason to the shipped title, restore when clear
      names.forEach((n) => this.applyLayerNoteTitle(n, notes[n]));
      if (this._layerNoteTitles) {
        Object.keys(this._layerNoteTitles).forEach((n) => {
          if (names.indexOf(n) === -1) this.applyLayerNoteTitle(n, null);
        });
      }
      this.renderLayerNoteEl();
    }

    applyLayerNoteTitle(layerName, note) {
      try {
        // The .cw-pill row belongs to the WORKSPACE chart dialog; the drawer
        // engine (isWorkspace:false) must not rewrite it from its own row — its
        // own chart-corner note still renders in its own container.
        if (!this.isWorkspace) return;
        if (typeof document === "undefined" || typeof document.querySelector !== "function") return;
        const btn = document.querySelector('.cw-pill[data-layer="' + layerName + '"]');
        if (!btn || typeof btn.getAttribute !== "function") return;
        if (!this._layerNoteTitles) this._layerNoteTitles = {};
        if (note) {
          if (!(layerName in this._layerNoteTitles)) {
            this._layerNoteTitles[layerName] = btn.getAttribute("title") || "";
          }
          const base = this._layerNoteTitles[layerName];
          btn.setAttribute("title", base ? base + " - " + note : note);
        } else if (layerName in this._layerNoteTitles) {
          const base = this._layerNoteTitles[layerName];
          delete this._layerNoteTitles[layerName];
          if (base) btn.setAttribute("title", base);
          else if (typeof btn.removeAttribute === "function") btn.removeAttribute("title");
        }
      } catch (e) { /* pill absent (unit sandboxes / hidden surface) */ }
    }

    renderLayerNoteEl() {
      const notes = this.layerNotes || {};
      const names = Object.keys(notes);
      if (!names.length) {
        const el = this.layerNoteEl;
        if (el && el.parentNode && typeof el.parentNode.removeChild === "function") {
          try { el.parentNode.removeChild(el); } catch (e) {}
        }
        this.layerNoteEl = null;
        return;
      }
      const el = this.ensureLayerNoteEl();
      if (el) el.textContent = names.map((n) => notes[n]).join(" · ");
    }

    ensureLayerNoteEl() {
      if (this.layerNoteEl && this.layerNoteEl.parentNode === this.container) return this.layerNoteEl;
      if (typeof document === "undefined" || typeof document.createElement !== "function") return null;
      let el = this.layerNoteEl;
      if (!el) {
        el = document.createElement("div");
        el.className = "cw-layer-note";
        Object.assign(el.style, {
          position: "absolute", top: "6px", right: "8px", zIndex: "4",
          maxWidth: "70%", padding: "1px 6px",
          background: CHIP_BG, color: CHART_INK,
          border: "1px solid " + CHIP_BORDER, borderRadius: "0",
          font: "11px ui-monospace, SFMono-Regular, Menlo, monospace",
          pointerEvents: "none", whiteSpace: "nowrap",
          overflow: "hidden", textOverflow: "ellipsis",
        });
        this.layerNoteEl = el;
      }
      // A.1: the note explains itself where it is read (its own sentence + the
      // registry's line about what a layer note is).
      stampCopy(el, "cw-layer-note", el.textContent);
      if (this.container) {
        if (this.container.style && !this.container.style.position) this.container.style.position = "relative";
        this.container.appendChild(el);
      }
      return el;
    }

    // ---- Master 4.3 #7: inline labels for the two opt-in rails --------------
    // (2026-09-22) The RMV strip and the squeeze-dot rail were undecodable without
    // hovering their pill. Each now carries ONE inline label while its layer is ON
    // and has actually painted: DOM text, not canvas text - crisp at DPR 1 and
    // assertable by the layer probe. The element is removed together with its
    // layer, so a stale label can never describe a rail that is not drawn.
    ensureLayerLabel(key, text) {
      if (typeof document === "undefined" || typeof document.createElement !== "function") return null;
      if (!this.layerLabelEls) this.layerLabelEls = {};
      let el = this.layerLabelEls[key];
      if (!el) {
        el = document.createElement("div");
        el.className = "cw-layer-label cw-layer-label-" + key;
        if (typeof el.setAttribute === "function") el.setAttribute("data-layer", key);
        Object.assign(el.style, {
          position: "absolute", left: "6px", zIndex: "5", pointerEvents: "none",
          padding: "1px 5px", whiteSpace: "nowrap",
          font: "11px ui-monospace, SFMono-Regular, Menlo, monospace",
          // the layer-note chip's own surface tokens: same bg / ink / border
          background: CHIP_BG, color: CHART_INK,
          border: "1px solid " + CHIP_BORDER, borderRadius: "0",
        });
        this.layerLabelEls[key] = el;
      }
      if (el.textContent !== text) el.textContent = text;
      // A.1 (layer 2): the rail's own scale line plus the registry's read line for
      // this rail — the label is the rail's read location.
      stampCopy(el, "cw-layer-label-" + key, text);
      if (this.container) {
        if (this.container.style && !this.container.style.position) this.container.style.position = "relative";
        if (el.parentNode !== this.container) this.container.appendChild(el);
      }
      return el;
    }

    dropLayerLabel(key) {
      const el = this.layerLabelEls && this.layerLabelEls[key];
      if (el && el.parentNode && typeof el.parentNode.removeChild === "function") {
        try { el.parentNode.removeChild(el); } catch (e) {}
      }
    }

    // The squeeze-dot rail sits 8px above the PRICE PANE bottom (the container is
    // taller than the pane by the time-axis strip - measured 2026-09-22).
    dotRailY() {
      const h = this.container ? (this.container.clientHeight || 0) : 0;
      const paneH = (this.chart && this.chart.paneSize && this.chart.paneSize().height) || (h - 30);
      return Math.max(20, paneH - 8);
    }

    // Inline labels for the opt-in rails. Called at the end of repaintOverlay() so
    // label state follows the painters in ONE place.
    // C7 (2026-09-23): the RMV strip's own inline label went with the strip - the
    // squeeze-dot rail label is the only one left.
    updateLayerLabels() {
      const on = (k) => !!(this.activeLayers && this.activeLayers[k]);
      // squeeze dots: slate 3px dot = squeeze ON, amber 4px dot = release day
      if (on("squeezedots") && this.squeezeDotsDrawn) {
        const el = this.ensureLayerLabel("squeezedots", "squeeze: slate dot = on · amber = release");
        // one rail height above the dot rail, so the label never covers a dot
        if (el) el.style.top = Math.max(0, this.dotRailY() - 26) + "px";
      } else {
        this.dropLayerLabel("squeezedots");
      }
    }

    // Owner-gate defect 4 (2026-09-27): one legend row, top-left of the chart,
    // replacing the per-series floating "10-EMA"/"20-EMA"/"AVWAP" labels that
    // used to ride the line's own last point (removed above, at the series'
    // `title` option) and collide with the right-axis price tags. A colour
    // swatch + name per active layer; nothing drawn when neither layer is on.
    ensureSeriesLegendEl() {
      if (this.seriesLegendEl && this.seriesLegendEl.parentNode === this.container) return this.seriesLegendEl;
      if (typeof document === "undefined" || typeof document.createElement !== "function") return null;
      let el = this.seriesLegendEl;
      if (!el) {
        el = document.createElement("div");
        el.className = "cw-series-legend";
        Object.assign(el.style, {
          position: "absolute", top: "6px", left: "6px", zIndex: "5",
          display: "flex", gap: "8px", flexWrap: "wrap", pointerEvents: "none",
          padding: "1px 6px",
          background: CHIP_BG, color: CHART_INK,
          border: "1px solid " + CHIP_BORDER, borderRadius: "0",
          font: "11px ui-monospace, SFMono-Regular, Menlo, monospace",
        });
        this.seriesLegendEl = el;
      }
      if (this.container) {
        if (this.container.style && !this.container.style.position) this.container.style.position = "relative";
        if (el.parentNode !== this.container) this.container.appendChild(el);
      }
      return el;
    }

    updateSeriesLegend() {
      const L = this.activeLayers || {};
      const items = [];
      if (L.ema) {
        items.push({ name: "10-EMA", color: "#38bdf8" });
        items.push({ name: "20-EMA", color: "#f59e0b" });
      }
      if (L.avwap) items.push({ name: "AVWAP", color: "#2dd4bf" });
      if (!items.length) {
        const el = this.seriesLegendEl;
        if (el && el.parentNode && typeof el.parentNode.removeChild === "function") {
          try { el.parentNode.removeChild(el); } catch (e) {}
        }
        return;
      }
      const el = this.ensureSeriesLegendEl();
      if (!el) return;
      el.innerHTML = items.map((it) =>
        '<span style="display:inline-flex;align-items:center;gap:4px;">'
        + '<span style="width:8px;height:8px;background:' + it.color + ';display:inline-block;"></span>'
        + it.name + '</span>'
      ).join("");
    }

    // ---- Master 4.3 #8: right-axis level tags, stacked with leader lines -----
    // (2026-09-22) The axis chips for trigger / stop / target, the base-box edges,
    // EMA10 / EMA20 and AVWAP used to be the library's own per-line labels: two
    // levels inside a narrow band drew their chips on top of each other. The
    // workspace now owns the tags: ONE chip per level in the axis gutter, stacked
    // so no two chips overlap, each joined to its level's exact y by a 1px leader
    // so a displaced chip still names an unambiguous line. Chip metrics reuse the
    // file's canvas-tag language: 11px ui-monospace (the readable label floor), a
    // 15px chip (11px glyph + 2x2px pad) and a 3px gap -> 18px minimum pitch.
    // Chip colours are the LEVEL colours the
    // price lines already use, on the layer-note chip's background. The library's
    // own chips for these levels are switched off in updatePriceLines() while the
    // stack owns them.
    //
    // Owner-gate defect 2 (2026-09-27): the drawer/expanded-card MINI chart used
    // to keep the LIBRARY's own per-line chips instead of this stack ("its gutter
    // is too narrow for a stack" — no longer true once the drawer is limited to
    // 4 tags). The library chips never de-collide with each other, so Trigger /
    // Stop / Base box low / AVWAP / the two EMAs all drew on top of each other at
    // ~1105-1160 in the audit screenshot. Fix: the drawer now runs this SAME
    // stack (so its ≥18px pitch applies there too), restricted to the 4 tags
    // the spec allows in that lane — Trigger, Stop, Target(+R:R folded into its
    // own text, not a 5th chip), last price. Base/EMA/AVWAP stay OFF in the
    // drawer (still shown in the full workspace chart, unchanged below) — the
    // EMAs are unlabelled lines there; the header owns their "10 / 20 EMA" legend.
    levelTagEntries() {
      if (!this.chart || !this.candleSeries || !this.currentStock) return [];
      const L = this.activeLayers || {};
      const drawer = !this.isWorkspace;
      const yOf = (v) => {
        if (v === null || v === undefined) return null;
        const n = Number(v);
        if (!isFinite(n)) return null;
        const y = this.candleSeries.priceToCoordinate(n);
        return (y === null || y === undefined || !isFinite(y)) ? null : y;
      };
      const out = [];
      const push = (key, name, v, color, text) => {
        const y = yOf(v);
        if (y === null) return;
        out.push({ key: key, name: name, value: Number(v), color: color, levelY: y, text: text || null });
      };
      if (L.base && !drawer) {
        push("baseHi", "Base", this.currentStock.baseHi, CHART_TRIGGER_COLOR);
        push("baseLo", "Base lo", this.currentStock.baseLo, CHART_STOP_COLOR);
      }
      const lv = this.lastPlan;
      if (L.plan && lv && lv.stopBand !== "refuse") {
        push("pivot", "Trigger", lv.pivot, CHART_TRIGGER_COLOR);
        push("stop", "Stop", lv.stop, CHART_STOP_COLOR);
        if (lv.target !== null && lv.target !== undefined) {
          // C5 (2026-09-23): the target's own colour is --positive #3fbf7f (the
          // chart drew #10b981 before - the M-lane flagged the mismatch), and the
          // R:R rides its own chip in the SAME right-hand lane, so the `2.1R` tag
          // is a real lane tag and never a label over the candles.
          const rrTxt = (lv.rr !== null && lv.rr !== undefined && isFinite(Number(lv.rr)))
            ? ` ${(Number(lv.rr) >= 1 ? "" : "!") + Number(lv.rr).toFixed(1)}R` : "";
          if (drawer) {
            // one Target chip, R:R folded into its text (the drawer's 4-tag cap
            // has no room for targetRR as a separate chip).
            push("target", "Target", lv.target, TARGET_COLOR, `Target${rrTxt}`);
          } else {
            push("target", "Target", lv.target, TARGET_COLOR);
            if (rrTxt) {
              const rrLabel = rrTxt.trim();
              push("targetRR", rrLabel, lv.target, TARGET_COLOR, rrLabel);
            }
          }
        }
      }
      if (drawer) {
        // "last price": the most recent close, the 4th drawer tag.
        const cd = Array.isArray(this.candleData) ? this.candleData : [];
        const last = cd.length ? cd[cd.length - 1] : null;
        if (last && isFinite(Number(last.close))) push("lastPx", "Last", Number(last.close), "#e2e8f0");
        return out;
      }
      const ind = this.lastIndicators || {};
      const val = (o) => ((o && typeof o === "object") ? o.value : o);
      if (L.ema) {
        push("ema10", "10-EMA", val(ind.ema10), "#38bdf8");
        push("ema20", "20-EMA", val(ind.ema20), "#f59e0b");
      }
      if (L.avwap) push("avwap", "AVWAP", val(ind.avwap), "#2dd4bf");
      return out;
    }

    drawDrawerGutterTags(prep) {
      const ctx = prep.ctx, w = prep.w, h = prep.h;
      const gutter = this.priceAxisWidth();
      const pins = this._drawerBandY || {};
      const entries = this.levelTagEntries().filter((it) => it.key !== "lastPx");
      const byKey = {};
      entries.forEach((it) => { byKey[it.key] = it; });
      const lv = this.lastPlan || {};
      const ensure = (key, name, value, color, edge) => {
        if (!Number.isFinite(Number(value))) return;
        if (!byKey[key]) byKey[key] = { key: key, name: name, value: Number(value), color: color, levelY: null };
        const it = byKey[key];
        it.name = name;
        it.color = color;
        const pin = pins[key];
        if (Number.isFinite(pin)) it.levelY = pin;
        else if (!Number.isFinite(it.levelY) || it.levelY < 8 || it.levelY > h - 8) it.levelY = edge;
      };
      ensure("target", "Target", lv.target, TARGET_COLOR, 14);
      ensure("pivot", "Trigger", (lv.pivot !== null && lv.pivot !== undefined) ? lv.pivot : lv.entryPrice, CHART_TRIGGER_COLOR, Math.round(h * 0.55));
      ensure("stop", "Stop", lv.stop, CHART_STOP_COLOR, Math.max(16, h - 16));
      const items = ["target", "pivot", "stop"].map((key) => byKey[key]).filter((it) => it && isFinite(it.levelY))
        .sort((a, b) => a.levelY - b.levelY);
      if (!items.length || !gutter) return;
      const plotRight = w - gutter;
      const pitch = 30;
      items.forEach((it, i) => {
        it.tagY = (i === 0) ? it.levelY : Math.max(it.levelY, items[i - 1].tagY + pitch);
      });
      const block = 24;
      const overflowBottom = (items[items.length - 1].tagY + block / 2) - (h - 4);
      if (overflowBottom > 0) items.forEach((it) => { it.tagY -= overflowBottom; });
      const overflowTop = 4 - (items[0].tagY - block / 2);
      if (overflowTop > 0) items.forEach((it) => { it.tagY += overflowTop; });
      ctx.save();
      items.forEach((it) => {
        const name = String(it.name || "").toUpperCase();
        const price = it.value.toFixed(2);
        const xText = plotRight + 18;
        ctx.strokeStyle = it.color;
        ctx.fillStyle = it.color;
        ctx.lineWidth = 1;
        // Gutter boundary circle dot r=2.5 at (plotRight, it.levelY)
        ctx.beginPath();
        ctx.arc(plotRight, it.levelY, 2.5, 0, Math.PI * 2);
        ctx.fill();
        // Leader line from gutter boundary to tag level
        ctx.beginPath();
        ctx.moveTo(plotRight, it.levelY);
        ctx.lineTo(plotRight + 14, it.tagY);
        ctx.stroke();
        ctx.textAlign = "left";
        // Line 1: uppercase label (TARGET, TRIGGER, STOP) in it.color, 10px bold
        ctx.textBaseline = "bottom";
        ctx.font = "700 10px 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace";
        ctx.fillText(name, xText, it.tagY - 1);
        // Line 2: numeric value in it.color, 11px mono
        ctx.textBaseline = "top";
        ctx.font = "400 11px 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace";
        ctx.fillText(price, xText, it.tagY + 1);
        this.levelTagRects.push({
          key: it.key, name: it.name, text: name + " " + price, color: it.color,
          x: plotRight, y: it.tagY - 12, w: gutter, h: 26, levelY: it.levelY, tagY: it.tagY,
          lane: true, plotRight: plotRight, overCandles: false,
        });
      });
      ctx.restore();
    }

    drawLevelTags() {
      this.levelTagRects = [];
      if (this.isDrawer && typeof this.drawDrawerGutterTags === "function") {
        const gutter = this.priceAxisWidth();
        if (!gutter) return;
        const prep = this.prepOverlay(false);
        if (!prep) return;
        this.drawDrawerGutterTags(prep);
        return;
      }
      // Owner-gate defect 2: the drawer now runs this stack too (levelTagEntries
      // above already restricts it to <=4 tags there) instead of falling back to
      // the library's own non-colliding-unaware chips.
      const gutter = this.priceAxisWidth();
      if (!gutter) return;                    // gutter unknown -> never guess geometry
      const prep = this.prepOverlay(false);   // drawBaseBox() already cleared
      if (!prep) return;
      const ctx = prep.ctx, w = prep.w, h = prep.h;
      const entries = this.levelTagEntries();
      if (!entries.length) return;

      const TAG_H = 15;    // 11px glyph + 2x2px pad
      const TAG_GAP = 3;   // -> 18px pitch keeps labels distinct
      const PADX = 4;      // horizontal chip padding

      ctx.save();
      ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, monospace";
      ctx.textBaseline = "middle";

      // Stack: order by the LEVEL's own y, push each chip below the previous one
      // when they would touch, then put the whole stack back inside the pane.
      // Levels whose LINE is off the visible pane are skipped - there is no line to
      // point a leader at, and one off-pane y (-4962 for an off-screen target,
      // measured 2026-09-22) used to drag the whole stack off the canvas.
      const items = entries.filter((it) => isFinite(it.levelY) && it.levelY >= -2 && it.levelY <= h + 2)
                           .sort((a, b) => a.levelY - b.levelY);
      this.levelTagsSkipped = entries.length - items.length;
      // IR2 gate fix (2026-09-23): a fresh listing (few bars) can leave the stack
      // EMPTY after the off-pane filter - every level sits outside -2..h+2 or is
      // non-finite. The stack maths below dereferences items[0] / items[length-1]
      // and threw "Cannot read properties of undefined (reading 'tagY')" when a
      // radar row opened its chart. ctx.save() (line above) is already in effect,
      // so restore before returning.
      if (!items.length) { ctx.restore(); return; }
      const pitch = TAG_H + TAG_GAP;
      items.forEach((it, i) => {
        it.trueY = it.levelY;
        it.tagY = (i === 0) ? it.levelY : Math.max(it.levelY, items[i - 1].tagY + pitch);
      });
      const overflowBottom = (items[items.length - 1].tagY + TAG_H / 2) - (h - 2);
      if (overflowBottom > 0) items.forEach((it) => { it.tagY -= overflowBottom; });
      const overflowTop = 2 - (items[0].tagY - TAG_H / 2);
      if (overflowTop > 0) items.forEach((it) => { it.tagY += overflowTop; });
      items.forEach((it) => { it.tagY = Math.max(TAG_H / 2 + 2, Math.min(h - TAG_H / 2 - 2, it.tagY)); });

      const plotRight = w - gutter;
      // Lightweight Charts paints its native ticks from the axis' left edge.
      // Keep that inner 56px for tick text; custom tags use the outer band.
      const axisTextReserve = 56;
      const tagLaneLeft = plotRight + axisTextReserve;
      const tagLaneRight = w - 2;
      const tagLaneWidth = Math.max(0, tagLaneRight - tagLaneLeft + 1);
      this.tagLaneClipped = 0;
      items.forEach((it) => {
        // Keep the level name in the inner tag band and reserve the outer axis
        // band for native price text. Long values fall back to the level name;
        // if even that will not fit, count and omit the tag instead of painting
        // over the native axis or candle plot.
        let text = it.text || (it.name + " " + it.value.toFixed(1));
        let tw = ctx.measureText(text).width;
        if (gutter > 0 && tw + PADX * 2 > tagLaneWidth) {
          text = it.name;
          tw = ctx.measureText(text).width;
        }
        const bw = Math.ceil(tw) + PADX * 2;
        const x1 = tagLaneRight - bw + 1;
        if (x1 < tagLaneLeft || x1 + bw > w - 1) { this.tagLaneClipped++; return; }
        const y1 = Math.round(it.tagY - TAG_H / 2) + 0.5;
        // leader FIRST so the chip body always covers its own end: the line runs
        // from the chip's left edge to the level's own y at the plot's right edge.
        ctx.strokeStyle = CHIP_LEADER;
        ctx.lineWidth = 1;
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.moveTo(x1 + 0.5, it.tagY + 0.5);
        ctx.lineTo(Math.min(x1, plotRight) + 0.5, it.trueY + 0.5);
        ctx.stroke();
        // Keep semantic level colour on the border; text must remain readable
        // on the shared pale chip surface (notably the near-white Last series).
        ctx.fillStyle = CHIP_BG;
        ctx.fillRect(x1, y1, bw, TAG_H);
        ctx.strokeStyle = it.color;
        ctx.beginPath();
        ctx.rect(x1 + 0.5, y1 + 0.5, bw - 1, TAG_H - 1);
        ctx.stroke();
        ctx.fillStyle = LEVEL_TAG_TEXT;
        ctx.fillText(text, x1 + PADX, it.tagY + 0.5);
        this.levelTagRects.push({
          key: it.key, name: it.name, text: text, color: it.color,
          x: x1, y: y1, w: bw, h: TAG_H, levelY: it.trueY, tagY: it.tagY,
          // C3 (2026-09-23): the lane is the gutter - recorded so the overlap
          // audit can prove a chip never sits over candles or native axis labels.
          lane: true, plotRight: plotRight, axisTextReserve: axisTextReserve,
          axisLaneEnd: tagLaneLeft, overCandles: false,
        });
      });
      ctx.restore();
    }

    // ---- C1 (P3-40, 2026-09-23): the R-ladder rail --------------------------
    // design/DESIGN_UPLIFT_V1_2026-09-23.md C1: a 64px DOM rail to the RIGHT of the
    // chart's price scale. The workspace chart hands the rail the last 64px of its
    // own box (initChart), so no tick, label or leader is ever drawn over the
    // candles or the axis numerals.
    //
    // Ticks (design C1): stop (--negative) · entry (--accent) · +1R, the add-on
    // level (--ink-2) · +2R (--ink-2) · target (--positive, only when non-null).
    // Every price is the value the plan lines already carry (`this.lastPlan`, set
    // from computeLevels in updatePriceLines — R5: one implementation, the rail
    // never re-derives a plan). +nR = entryPrice + n x riskPerShare (C1's own
    // formula). No plan, or a refused plan -> the rail is hidden, not empty.
    //
    // Alignment: each tick's y IS candleSeries.priceToCoordinate(price). The rail
    // renders from repaintOverlay(), which the chart already fires on every
    // visible-range change, resize and layer toggle.
    //
    // Labels: 11px `.num`, at least 14px apart; when two would collide they are
    // pushed apart and each displaced label gets a 1px leader line back to its own
    // tick (R10: 0 overlaps, 0 clipped text). Measured: the design's one-line form
    // `₹315.35 · +1R` is ~86px at 11px and does not fit the 64px rail, so a label
    // that cannot fit renders as two right-aligned lines (price above, R tag
    // below) — same information, nothing clipped. The one-line form is used
    // whenever it DOES fit, so a future wider rail needs no change here.
    // Decision logged in design/archive/market_map_check_20260921/partc_c1_rail_20260923.md.
    ensureRRail() {
      if (!this.isWorkspace) return null;
      if (this.rRailEl && this.rRailEl.parentNode) return this.rRailEl;
      const host = this.container.parentElement || this.container;
      if (!host || typeof document === "undefined" || typeof host.appendChild !== "function") return null;
      const el = document.createElement("div");
      el.className = "cw-rrail";
      el.setAttribute("role", "presentation");
      el.title = "R-ladder — the plan's stop, entry, +1R and +2R (target when published), each aligned to its own price on the chart scale.";
      host.appendChild(el);
      this.rRailEl = el;
      return el;
    }

    // The five levels, in the design's own order. Values only from this.lastPlan.
    rRailEntries() {
      const lv = this.lastPlan;
      if (!lv || lv.stopBand === "refuse") return [];
      const num = (v) => {
        if (v === null || v === undefined) return null;
        const n = Number(v);
        return isFinite(n) ? n : null;
      };
      const entry = num(lv.entryPrice), risk = num(lv.riskPerShare), stop = num(lv.stop), target = num(lv.target);
      const out = [];
      if (stop !== null) out.push({ key: "stop", label: "Stop", tag: "stop", price: stop, text: "₹" + stop.toFixed(2), color: "var(--negative)" });
      if (entry !== null) out.push({ key: "entry", label: "Entry", tag: "entry", price: entry, text: "₹" + entry.toFixed(2), color: "var(--accent)" });
      if (entry !== null && risk !== null && risk > 0) {
        out.push({ key: "r1", label: "+1R", tag: "+1R", price: entry + risk, text: "₹" + (entry + risk).toFixed(2), color: "var(--ink-2)" });
        out.push({ key: "r2", label: "+2R", tag: "+2R", price: entry + 2 * risk, text: "₹" + (entry + 2 * risk).toFixed(2), color: "var(--ink-2)" });
      }
      if (target !== null) out.push({ key: "target", label: "Target", tag: "target", price: target, text: "₹" + target.toFixed(2), color: "var(--positive)" });
      return out;
    }

    renderRRail() {
      if (!this.isWorkspace) return;
      const el = this.ensureRRail();
      if (!el) return;
      this.rRailRects = [];
      this.rRailSkipped = 0;
      const entries = this.rRailEntries();
      const clear = () => { if (el.firstChild) el.innerHTML = ""; el.style.display = "none"; };
      if (!entries.length || !this.candleSeries) { clear(); return; }
      // Engine coordinates — never a guess. A level off the visible pane is
      // skipped (there is no line at that y) and counted, exactly like the axis
      // tag stack does with off-pane levels.
      const items = [];
      for (const e of entries) {
        let y = null;
        try { y = this.candleSeries.priceToCoordinate(e.price); } catch (err) { y = null; }
        if (y === null || y === undefined || !isFinite(y)) { this.rRailSkipped++; continue; }
        items.push(Object.assign({}, e, { tickY: Number(y) }));
      }
      if (!items.length) { clear(); return; }
      el.style.display = "block";   // the stylesheet's own default is `none`
      el.innerHTML = "";
      const railH = el.clientHeight || this.container.clientHeight || 0;
      if (railH <= 0) return;                     // not laid out yet: next repaint places it
      // A level whose price maps outside the pane has no line to point at: it is
      // skipped and counted (drawLevelTags filters its own stack the same way)
      // instead of being clamped into the rail, which would make the label lie
      // about the price it names.
      const onPane = items.filter((it) => it.tickY >= -2 && it.tickY <= railH + 2);
      this.rRailSkipped += items.length - onPane.length;
      if (!onPane.length) { clear(); return; }

      // ---- label text: one line when it fits the 52px label box, else two ----
      const LAB_W = 52, PAD_RIGHT = 3, TICK_W = 8;
      const FONT11 = '11px "JetBrains Mono", ui-monospace, "Cascadia Mono", Consolas, monospace';
      let mctx = null;
      try { mctx = (this.boxCanvas && this.boxCanvas.getContext) ? this.boxCanvas.getContext("2d") : null; } catch (e) { mctx = null; }
      onPane.forEach((it) => {
        it._oneLine = false;
        it._fs = 11;
        it.fullText = it.text;
        if (!mctx) return;
        try {
          mctx.font = FONT11;
          if (mctx.measureText(it.text + " · " + it.tag).width <= LAB_W) { it._oneLine = true; return; }
          if (mctx.measureText(it.text).width > LAB_W) it.text = it.text.replace(/^₹/, "");
          if (mctx.measureText(it.text).width > LAB_W) {
            const full = it.text;
            while (it.text.length > 2 && mctx.measureText(it.text + "…").width > LAB_W) it.text = it.text.slice(0, -1);
            if (it.text !== full) it.text += "…";
          }
        } catch (e) { it._oneLine = false; it._fs = 11; }
      });

      // ---- DOM --------------------------------------------------------------
      const nodes = onPane.map((it) => {
        const item = document.createElement("div");
        item.className = "cw-rrail-item";
        const tick = document.createElement("div");
        tick.className = "cw-rrail-tick";
        tick.setAttribute("data-key", it.key);
        tick.style.background = it.color;
        tick.style.top = (it.tickY - 0.5) + "px";
        const lab = document.createElement("div");
        lab.className = "cw-rrail-label" + (it._oneLine ? " one-line" : "");
        lab.style.top = Math.round(it.tickY) + "px";        // provisional; stacked below
        lab.style.color = it.color;
        if (it._fs !== 11) lab.style.fontSize = it._fs + "px";
        lab.title = it.label + " " + it.fullText + (it.key === "r1" ? " — the add-on level (entry + 1R)" : "") +
                    (it.key === "r2" ? " — entry + 2R" : "") +
                    (it.key === "stop" ? " — the plan's stop; risk per share is the entry-to-stop distance" : "");
        const p = document.createElement("span");
        p.className = "cw-rrail-p";
        p.textContent = it.text;
        const r = document.createElement("span");
        r.className = "cw-rrail-r";
        r.textContent = it.tag;
        lab.appendChild(p);
        lab.appendChild(r);
        item.appendChild(tick);
        item.appendChild(lab);
        el.appendChild(item);
        return { it: it, item: item, lab: lab };
      });
      nodes.forEach((n) => { n.h = n.lab.offsetHeight || 13; });

      // ---- stack: >=14px apart, never overlapping (the drawLevelTags rule) ---
      const order = nodes.slice().sort((a, b) => a.it.tickY - b.it.tickY);
      let prevBottom = -Infinity;
      order.forEach((n) => {
        let top = n.it.tickY - n.h / 2;
        if (top < prevBottom + 2) top = prevBottom + 2;
        n.top = top;
        prevBottom = top + n.h;
      });
      const last = order[order.length - 1];
      const overflow = (last.top + last.h) - (railH - 2);
      if (overflow > 0) order.forEach((n) => { n.top -= overflow; });
      if (order[0].top < 2) { const up = 2 - order[0].top; order.forEach((n) => { n.top += up; }); }

      order.forEach((n) => {
        n.top = Math.max(1, Math.min(Math.max(1, railH - n.h - 1), n.top));
        n.lab.style.top = Math.round(n.top) + "px";
        const centre = n.top + n.h / 2;
        const d = centre - n.it.tickY;
        let leader = false;
        if (Math.abs(d) > 1.5) {
          const ln = document.createElement("div");
          ln.className = "cw-rrail-leader";
          ln.style.top = Math.round(Math.min(centre, n.it.tickY)) + "px";
          ln.style.height = Math.max(1, Math.round(Math.abs(d))) + "px";
          n.item.appendChild(ln);
          leader = true;
        }
        this.rRailRects.push({
          key: n.it.key, label: n.it.label, price: n.it.price, text: n.it.text, tag: n.it.tag,
          tickTop: n.it.tickY - 0.5, tickY: n.it.tickY,
          labelTop: Math.round(n.top), labelH: n.h, leader: leader,
          displaced: Math.abs(d) > 1.5, delta: Math.round(d * 100) / 100,
          lane: { width: 64, labelWidth: LAB_W, labelRight: PAD_RIGHT, tickWidth: TICK_W },
        });
      });
    }

    // ---- Anchor date -> session index (master 4.2 #3, 2026-09-22) -----------
    // Exact date match first. When the anchor lands on a NON-session day (EP
    // results / listing / base-start dates are calendar days, not sessions) fall
    // back to the NEAREST session within +/-2 sessions and report how far off it
    // is, so the label can say '(anchor 1 session off)' instead of silently
    // re-anchoring to a worse anchor. Returns { idx, off, exact } - or null when
    // nothing within +/-2 sessions sits close enough to the date (then the layer
    // says 'anchor unavailable for this symbol' instead of drawing nothing).
    resolveAnchorIdx(dates, anchorDate) {
      if (!Array.isArray(dates) || !dates.length) return null;
      const want = String(anchorDate == null ? "" : anchorDate).substring(0, 10);
      if (!want) return null;
      const n = dates.length;
      const dstr = dates.map((d) => String(d == null ? "" : d).substring(0, 10));
      let ins = 0;
      while (ins < n && dstr[ins] < want) ins++;
      if (ins < n && dstr[ins] === want) return { idx: ins, off: 0, exact: true };
      const wantMs = Date.parse(want);
      if (!isFinite(wantMs)) return null;
      const DAY = 86400000;
      let best = null;
      const lo = Math.max(0, ins - 2);
      const hi = Math.min(n - 1, ins + 1);
      for (let i = lo; i <= hi; i++) {
        const ms = Date.parse(dstr[i]);
        if (!isFinite(ms)) continue;
        const days = Math.abs(ms - wantMs) / DAY;
        if (days > 7) continue;   // a weekend/holiday bridge - not a different window
        const off = i < ins ? ins - i : i - ins + 1;   // sessions from the date's own slot
        if (off > 2) continue;
        if (best === null || days < best.days || (days === best.days && off < best.off)) {
          best = { idx: i, off: off, exact: false, days: days };
        }
      }
      return best;
    }

    // Shaded base rectangle: baseStart -> latest bar, baseLo -> pivot. The
    // pivot/low price lines form the labelled top/bottom edges; young bases
    // get an amber tint instead of blue.
    drawBaseBox() {
      const prep = this.prepOverlay(true);
      if (!prep) return;
      const ctx = prep.ctx, w = prep.w, h = prep.h;
      const r = this.currentStock;
      // Master 4.3 (2026-09-22): the base pill is a REAL switch now - with the
      // layer off neither the box nor its lane label is painted (before this the
      // toggle only removed the two price lines and the box stayed on screen).
      if (!this.activeLayers || this.activeLayers.base === false) {
        this.dropLayerLabel("basestart");
        return;
      }
      if (!r || r.baseHi == null || r.baseLo == null || !Array.isArray(this.candleData) || !this.candleData.length) {
        this.setLayerNote("base", null);   // no base in this row: not an anchor failure
        this.dropLayerLabel("basestart");
        return;
      }
      const ts = this.chart.timeScale();
      const anchorRes = this.resolveAnchorIdx(this.candleData.map((c) => c.time), r.baseStart);
      if (!anchorRes) {
        // Master 4.2 #4: the row NAMES a base-start anchor but it cannot be placed
        // on this session window (even with the +/-2-session fallback) -> say so.
        // A row with no anchor date at all claims nothing and stays silent, and an
        // intraday buffer (minute stamps, a different frame) is not a session-window
        // failure, so it stays silent too.
        this.setLayerNote("base", (!r.baseStart || this.isIntraday || (this.activeLayers && this.activeLayers.base === false))
          ? null : "anchor unavailable for this symbol");
        this.dropLayerLabel("basestart");
        return;
      }
      this.setLayerNote("base", null);
      const startIdx = anchorRes.idx;
      if (startIdx < 0) return;
      const xAnchor = ts.logicalToCoordinate(startIdx);
      let x1 = ts.logicalToCoordinate(startIdx);
      let x2 = ts.logicalToCoordinate(this.candleData.length - 1);
      const yTop = this.candleSeries.priceToCoordinate(r.baseHi);
      const yBot = this.candleSeries.priceToCoordinate(r.baseLo);
      if (x1 == null || x2 == null || yTop == null || yBot == null) return;
      // Extend both edges by half a bar so the box covers the FULL first/last candle
      // bodies instead of cutting them at their centres (measured 2026-09-22: the
      // right edge sat at the last body centre x=937 while the body spans 928-946).
      const bs = (this.chart.timeScale().options() || {}).barSpacing || 6;
      const pad = Math.max(2, bs * 0.5);
      x1 = Math.max(0, x1 - pad);
      x2 = x2 + pad;
      const top = Math.min(yTop, yBot);
      const bw = Math.max(2, x2 - x1);
      const bh = Math.max(2, Math.abs(yBot - yTop));
      ctx.fillStyle = r.baseYoung ? "rgba(245, 158, 11, 0.08)" : "rgba(56, 189, 248, 0.08)";
      ctx.fillRect(x1, top, bw, bh);
      ctx.strokeStyle = r.baseYoung ? "rgba(245, 158, 11, 0.45)" : "rgba(56, 189, 248, 0.45)";
      ctx.lineWidth = 1;
      ctx.strokeRect(x1 + 0.5, top + 0.5, bw, bh);
      // Master 4.3 #9: the 'base start' label goes on a clear lane off the box -
      // the box geometry above is untouched.
      this.drawBaseStartLabel(ctx, w, h, xAnchor, top, top + bh, r, anchorRes);
    }

    // Guide §5 chart weight: show the existing plan's stop and target ranges as
    // faint bands inside the plot, never over the price-axis gutter. Values and
    // direction come only from lastPlan; this layer does not derive any levels.
    drawPlanBands() {
      const lv = this.lastPlan;
      if (!lv || (!this.isDrawer && lv.stopBand === "refuse") || !this.candleSeries || !this.activeLayers || this.activeLayers.plan === false ||
          lv.entryPrice === null || lv.entryPrice === undefined || lv.stop === null || lv.stop === undefined ||
          !Number.isFinite(Number(lv.entryPrice)) || !Number.isFinite(Number(lv.stop))) return;
      const prep = this.prepOverlay(false);
      if (!prep) return;
      const ctx = prep.ctx, w = prep.w, h = prep.h;
      const paneH = (this.chart && this.chart.paneSize && this.chart.paneSize().height) || h;
      const gutter = this.priceAxisWidth();
      const plotRight = gutter > 0 ? Math.max(0, w - gutter) : w;
      if (plotRight <= 0 || paneH <= 0) return;
      const yEntry = this.candleSeries.priceToCoordinate(Number(lv.entryPrice));
      const yStop = this.candleSeries.priceToCoordinate(Number(lv.stop));
      if (yEntry === null || yEntry === undefined || yStop === null || yStop === undefined ||
          !Number.isFinite(yEntry) || !Number.isFinite(yStop)) return;
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, plotRight, Math.min(h, paneH));
      ctx.clip();
      if (this.isDrawer) {
        const yOf = (v) => {
          if (v === null || v === undefined || !Number.isFinite(Number(v))) return null;
          const y = this.candleSeries.priceToCoordinate(Number(v));
          return (y === null || y === undefined || !Number.isFinite(y)) ? null : y;
        };
        const paintBand = (y, color) => {
          if (y === null) return;
          ctx.globalAlpha = 0.14;
          ctx.fillStyle = color;
          ctx.fillRect(0, y - 5.5, plotRight, 11);
          ctx.globalAlpha = 1;
          ctx.strokeStyle = color;
          ctx.lineWidth = 1.5;
          if (typeof ctx.beginPath === "function") ctx.beginPath();
          if (typeof ctx.moveTo === "function") {
            ctx.moveTo(0, Math.round(y - 5.5) + 0.5);
            ctx.lineTo(plotRight, Math.round(y - 5.5) + 0.5);
            ctx.moveTo(0, Math.round(y + 5.5) + 0.5);
            ctx.lineTo(plotRight, Math.round(y + 5.5) + 0.5);
          }
          if (typeof ctx.stroke === "function") ctx.stroke();
        };
        const triggerPx = (lv.pivot !== null && lv.pivot !== undefined && Number.isFinite(Number(lv.pivot)))
          ? lv.pivot : lv.entryPrice;
        const paneLimit = Math.min(h, paneH);
        const place = (v, edge) => {
          const y = yOf(v);
          if (y === null || y < 10) return edge < paneLimit / 2 ? 36 : edge;
          if (y > paneLimit - 10) return Math.max(16, paneLimit - 16);
          return y;
        };
        const yStop = place(lv.stop, Math.max(16, paneLimit - 16));
        const yTrig = place(triggerPx, Math.round(paneLimit * 0.55));
        const yTgt = place(lv.target, 36);
        this._drawerBandY = { stop: yStop, pivot: yTrig, target: yTgt };
        paintBand(yStop, CHART_STOP_COLOR);
        paintBand(yTrig, CHART_TRIGGER_COLOR);
        paintBand(yTgt, TARGET_COLOR);
        ctx.restore();
        return;
      }
      ctx.globalAlpha = 0.08;
      ctx.fillStyle = CHART_STOP_COLOR;
      ctx.fillRect(0, Math.min(yEntry, yStop), plotRight, Math.abs(yStop - yEntry));
      const target = lv.target;
      if (target !== null && target !== undefined && Number.isFinite(Number(target))) {
        const yTarget = this.candleSeries.priceToCoordinate(Number(target));
        if (yTarget !== null && yTarget !== undefined && Number.isFinite(yTarget)) {
          ctx.fillStyle = TARGET_COLOR;
          ctx.fillRect(0, Math.min(yEntry, yTarget), plotRight, Math.abs(yTarget - yEntry));
        }
      }
      ctx.restore();
    }

    // Master 4.3 #9 (2026-09-22): "base start" used to ride the library candle
    // marker, i.e. it sat ON the candles. It is a lane label now: below the base
    // box when that lane is clear, else above it - the lane with fewer candle
    // bodies crossing the label rect wins (ties -> below, the box's own side). A
    // 1px slate leader ties the label back to the box edge, so the anchor stays
    // exact. Lane metrics: the label is the 11px monospace chip (the layer-note
    // font) -> 15px tall with its 1px border + 1px/5px padding; the lane sits 3px
    // off the box edge (the pill row's own 6px gap, halved) and the leader is the
    // file's 1px #94a3b8 tag-leader.
    drawBaseStartLabel(ctx, w, h, xAnchor, boxTop, boxBot, r, anchorRes) {
      if (!r || !r.baseStart || !anchorRes || xAnchor == null || !isFinite(xAnchor)) {
        this.dropLayerLabel("basestart");
        return;
      }
      const text = `base start${r.baseYoung ? " · young" : ""}${anchorOffNote(anchorRes)}`;
      const el = this.ensureLayerLabel("basestart", text);
      if (!el) return;
      const LABEL_H = 15;
      const LANE_GAP = 3;
      const pad = 2;
      const lw = Math.max(60, el.offsetWidth || (text.length * 7));
      // Owner-gate defect 4 (2026-09-27): a recent base (xAnchor near the right
      // edge) could push this label into the right-axis tag lane (Trigger/Stop/
      // Target/Last), which is drawn by drawLevelTags() in the SAME gutter — the
      // clear-lane search above only checks candle bodies, not that lane. Clamp
      // the right edge to the gutter boundary too, same as drawLevelTags' own
      // `plotRight` maths, so 'base start' never lands under a price tag.
      const gutter = (typeof this.priceAxisWidth === "function") ? this.priceAxisWidth() : 0;
      const plotRight = gutter > 0 ? w - gutter : w;
      const lx = Math.max(pad, Math.min(Math.min(w - lw - pad, plotRight - lw - pad), xAnchor - lw / 2));
      const lanes = [
        { lane: "below", y: boxBot + LANE_GAP },
        { lane: "above", y: boxTop - LANE_GAP - LABEL_H },
      ];
      // candle bodies the label rect would cross, measured with the engine's own
      // mapping (a body spans the bar's own x +/- half the bar spacing, the same
      // half-bar pad the box uses for its edges)
      const ts = this.chart.timeScale();
      const bs = (ts.options() || {}).barSpacing || 6;
      const half = Math.max(1, bs * 0.5);
      const hits = (lane) => {
        if (lane.y < pad || lane.y + LABEL_H > h - pad) return Infinity;  // lane off the pane
        let n = 0;
        for (let i = 0; i < this.candleData.length; i++) {
          const c = this.candleData[i];
          const xc = ts.logicalToCoordinate(i);
          const yh = this.candleSeries.priceToCoordinate(c.high);
          const yl = this.candleSeries.priceToCoordinate(c.low);
          if (xc == null || yh == null || yl == null) continue;
          if (Math.abs(xc - (lx + lw / 2)) > (half + lw / 2)) continue;   // x overlap
          const t = Math.min(yh, yl), b = Math.max(yh, yl);
          if (t < lane.y + LABEL_H && b > lane.y) n++;
        }
        return n;
      };
      // Owner-gate defect 2 (c): the box-adjacent lane can still cross a candle
      // when the base sits right against the visible price cluster (screenshot:
      // "base start" over candles in the drawer) — the old code picked whichever
      // of the TWO adjacent lanes had fewer hits, even when that was > 0. Now it
      // steps further away (up to 4 pitches) in each direction and takes the
      // first genuinely CLEAR lane; only if none of the 8 candidates is clear
      // does it fall back to the old least-hits choice (never silently dropped).
      const PITCH = LABEL_H + LANE_GAP;
      const STEPS = 4;
      let pick = null;
      for (let k = 0; k < STEPS && !pick; k++) {
        const below = { lane: "below", y: boxBot + LANE_GAP + k * PITCH };
        const above = { lane: "above", y: boxTop - LANE_GAP - LABEL_H - k * PITCH };
        if (hits(below) === 0) pick = below;
        else if (hits(above) === 0) pick = above;
      }
      const hBelow = hits(lanes[0]);
      const hAbove = hits(lanes[1]);
      if (!pick) pick = (hBelow <= hAbove) ? lanes[0] : lanes[1];
      el.style.left = Math.round(lx) + "px";
      el.style.top = Math.round(pick.y) + "px";
      const leaderX = Math.max(lx + 1, Math.min(lx + lw - 1, xAnchor)) + 0.5;
      ctx.save();
      ctx.strokeStyle = CHIP_LEADER;
      ctx.lineWidth = 1;
      ctx.setLineDash([]);
      ctx.beginPath();
      if (pick.lane === "below") {
        ctx.moveTo(leaderX, boxBot + 0.5);
        ctx.lineTo(leaderX, pick.y + 0.5);
      } else {
        ctx.moveTo(leaderX, pick.y + LABEL_H + 0.5);
        ctx.lineTo(leaderX, boxTop + 0.5);
      }
      ctx.stroke();
      ctx.restore();
      // measured placement, read back by tools/_chart43_probe.cjs (item 9)
      this.baseStartLabelRect = {
        x: lx, y: pick.y, w: lw, h: LABEL_H, lane: pick.lane, text: text,
        anchor_x: xAnchor,
        candle_hits: (pick.lane === "below") ? hBelow : hAbove,
        candle_hits_other_lane: (pick.lane === "below") ? hAbove : hBelow,
      };
    }

    // Tight zones: the 3 most recent row.rmvZones entries each get a HATCHED
    // outline of the zone's own run box (extract_tight_zones: hi = max high, lo =
    // min low of the compressed run) plus a small 'TIGHT' tag with a 1px leader.
    // Master 4.3 #5 (2026-09-22): the outline is hatched because a solid teal
    // rectangle is the base box - the two must never be confused. Slate grey so it
    // stays visually distinct from the base (cyan-family), plan and AVWAP lines.
    // Dormant when rmvZones is absent/empty or the candle buffer is missing.
    drawTightZones() {
      this.zoneRects = [];
      if (!this.activeLayers || !this.activeLayers.tightzones) return;
      const prep = this.prepOverlay(false); // drawBaseBox() already cleared
      if (!prep) return;
      const ctx = prep.ctx, w = prep.w, h = prep.h;
      const r = this.currentStock;
      const zones = (r && Array.isArray(r.rmvZones))
        ? r.rmvZones.filter((z) => z && z.hi !== null && z.hi !== undefined).slice(-3)
        : [];
      if (!zones.length || !Array.isArray(this.candleData) || !this.candleData.length) return;
      const ts = this.chart.timeScale();
      const last = this.candleData.length - 1;

      for (const z of zones) {
        let i0 = this.candleData.findIndex((c) => c.time === z.s);
        let i1 = (z.e && z.e !== z.s) ? this.candleData.findIndex((c) => c.time === z.e) : i0;
        if (i0 < 0 && i1 < 0) continue; // zone lives outside the candle window
        if (i0 < 0) i0 = 0;
        if (i1 < 0) i1 = last;          // zone still open / end past the buffer
        if (i1 < i0) i1 = i0;
        const xa = ts.logicalToCoordinate(i0);
        const xb = ts.logicalToCoordinate(i1);
        const y = this.candleSeries.priceToCoordinate(z.hi);
        if (xa == null || xb == null || y == null) continue;
        if (y < 0 || y > h) continue;                  // pivot off the visible price range
        if (Math.max(xa, xb) < 0 || Math.min(xa, xb) > w) continue; // fully off-screen
        const cx1 = Math.max(0, Math.min(w, Math.min(xa, xb)));
        const cx2 = Math.max(0, Math.min(w, Math.max(xa, xb)));
        if (cx2 - cx1 < 1) continue;

        // Master 4.3 #5: the zone-high dotted line is now the TOP EDGE of a
        // hatched run box (zone.hi = max high, zone.lo = min low of the run), so
        // the tight zone can never be read as the solid teal base box. When the
        // payload has no zone low the mark degrades to one hatched line - the
        // layer never fabricates a box.
        const yLoRaw = (z.lo === null || z.lo === undefined) ? null : this.candleSeries.priceToCoordinate(z.lo);
        const hasLo = (yLoRaw !== null && yLoRaw !== undefined && isFinite(yLoRaw));
        const boxTop = hasLo ? Math.min(y, yLoRaw) : y;
        const boxBot = hasLo ? Math.max(y, yLoRaw) : y;
        this.hatchZoneOutline(ctx, cx1, cx2, boxTop, boxBot);
        this.zoneRects.push({
          s: z.s, e: z.e, hi: z.hi, lo: (z.lo === undefined ? null : z.lo),
          x1: cx1, x2: cx2, yTop: boxTop, yBot: boxBot, hasLo: hasLo,
        });

        // 'TIGHT' tag centred over the zone, clamped inside the plot area,
        // joined to the line by a 1px leader
        ctx.save();
        ctx.font = "8px ui-monospace, SFMono-Regular, Menlo, monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "bottom";
        const tw = ctx.measureText("TIGHT").width;
        const tagX = Math.max(tw / 2 + 2, Math.min(w - tw / 2 - 2, (cx1 + cx2) / 2));
        // G64: a base-pivot / base-low price line can sit within a few px of the
        // zone line and swallow the tag -> flip the tag below the line when a
        // base line is near, keeping the leader pointing back up at the zone.
        const yPivot = (r.baseHi !== null && r.baseHi !== undefined) ? this.candleSeries.priceToCoordinate(r.baseHi) : null;
        const yLow = (r.baseLo !== null && r.baseLo !== undefined) ? this.candleSeries.priceToCoordinate(r.baseLo) : null;
        const nearBase = (yy) => yy !== null && Math.abs(yy - y) < 14;
        const flip = nearBase(yPivot) || nearBase(yLow);
        const tagY = Math.max(10, Math.min(h - 3, flip ? y + 36 : y - 7));
        // soft dark glow behind the tiny text: shadow keeps the glyph cores bright
        // (a fat stroke-halo ate them at 8px/DPR1 - measured on the real chart)
        ctx.fillStyle = "#cbd5e1";
        ctx.shadowColor = "rgba(8,12,16,0.9)";
        ctx.shadowBlur = 3;
        ctx.fillText("TIGHT", tagX, tagY);
        ctx.shadowBlur = 0;
        ctx.shadowColor = "transparent";
        ctx.strokeStyle = "#94a3b8";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(tagX + 0.5, flip ? tagY - 10 + 0.5 : tagY + 0.5);
        ctx.lineTo(tagX + 0.5, y + 0.5);
        ctx.stroke();
        ctx.restore();
      }
    }

    // 45-degree hatch along a rectangle's OUTLINE (master 4.3 #5, 2026-09-22): a
    // perimeter band is clipped out of the rect and filled with stripes, so a tight
    // zone reads as a hatched outline while the base box stays a solid teal box.
    // Band 6px = the pill row's own 6px rhythm; stripe cadence 5px = the zone
    // line's own dash cadence ([2,3]); stripe colour #64748b = the tight-zone slate
    // already used by this layer. Degrades to ONE hatched line when the zone has no
    // usable height (row without a zone low).
    hatchZoneOutline(ctx, x1, x2, yTop, yBot) {
      const BAND = 6;
      const STEP = 5;
      const boxW = x2 - x1, boxH = yBot - yTop;
      ctx.save();
      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 1;
      ctx.setLineDash([]);
      if (boxH >= BAND * 2 && boxW >= BAND * 2) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(x1, yTop, boxW, boxH);
        ctx.rect(x1 + BAND, yTop + BAND, boxW - BAND * 2, boxH - BAND * 2);
        ctx.clip("evenodd");
        ctx.beginPath();
        for (let x = x1 - boxH; x <= x2; x += STEP) {
          ctx.moveTo(x, yBot);
          ctx.lineTo(x + boxH, yTop);
        }
        ctx.stroke();
        ctx.restore();
      } else {
        ctx.beginPath();
        for (let x = x1; x <= x2 - STEP; x += STEP) {
          ctx.moveTo(x + 0.5, yTop + 0.5);
          ctx.lineTo(x + STEP + 0.5, yTop + STEP + 0.5);
        }
        ctx.stroke();
      }
      ctx.restore();
    }

    // --- Squeeze dots (opt-in 'squeezedots' layer) --------------------------
    // One dot per session of the TTM-squeeze string row.sqzS: oldest -> newest,
    // length = candle window, 'o' squeeze ON, '.' off, '!' release day (was on,
    // now off), '/' unknown warmup. 3px slate dots for 'o', 4px amber dots for
    // '!', skipped for '.' and '/'. Painted on a fixed rail 8px above the plot
    // bottom, using the same logicalToCoordinate mapping as drawTightZones. No
    // text. Display-only and dormant (zero canvas work) when sqzS is missing,
    // empty or not a string, or the candle buffer is absent.
    drawSqueezeDots() {
      if (!this.activeLayers || !this.activeLayers.squeezedots) return;
      const r = this.currentStock;
      const s = (r && typeof r.sqzS === "string") ? r.sqzS : "";
      if (!s.length) return;
      if (!this.chart || !Array.isArray(this.candleData) || !this.candleData.length) return;
      const prep = this.prepOverlay(false); // drawBaseBox() already cleared
      if (!prep) return;
      const ctx = prep.ctx, h = prep.h;
      const ts = this.chart.timeScale();
      // fixed dot rail near the PRICE PANE bottom (the container is taller than the
      // pane by the time-axis strip; h - 8 landed inside the axis - measured 2026-09-22)
      const y = this.dotRailY();

      let drawn = 0;
      ctx.save();
      for (let i = 0; i < s.length; i++) {
        const ch = s.charAt(i);
        let col, rad;
        if (ch === "o") { col = "#64748b"; rad = 1.5; }      // 3px squeeze dot
        else if (ch === "!") { col = "#f59e0b"; rad = 2; }   // 4px release dot
        else continue;                                       // '.' off, '/' warmup
        if (i >= this.candleData.length) continue;            // beyond the candle buffer
        const x = ts.logicalToCoordinate(i);
        if (x == null || !isFinite(x)) continue;
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.arc(x, y, rad, 0, Math.PI * 2);
        ctx.fill();
        drawn++;
      }
      ctx.restore();
      // master 4.3 #7: the inline rail label describes DOTS THAT EXIST - it is only
      // shown while this flag is set (see updateLayerLabels).
      this.squeezeDotsDrawn = drawn > 0;
    }

    // --- Donchian 20 (opt-in 'donchian20' layer) ----------------------------
    // 20-bar Donchian channel computed here from this.candleData (no payload
    // field): upper[i] = max high of the last 20 bars INCLUDING bar i, lower[i]
    // = min low likewise. Bars with fewer than 20 lookbacks (i < 19) are
    // skipped, so a window shorter than 20 bars paints nothing. Two 1px dashed
    // lines; no mid line, no labels. Master 4.3 #6 (2026-09-22): the channel was
    // violet (#b9a6ff) - a colour used nowhere else in the chart; it is a neutral
    // grey dash now (#94a3b8 = the file's axis / leader slate, [4,3] = the wider
    // channel cadence so it never reads as the tight-zone hatch). Dormant (zero
    // canvas work) when disabled or the candle buffer is missing/short.
    drawDonchian20() {
      if (!this.activeLayers || !this.activeLayers.donchian20) {
        this.setLayerNote("donchian20", null);
        return;
      }
      const cd = Array.isArray(this.candleData) ? this.candleData : null;
      const WIN = 20;
      if (!this.chart) { this.setLayerNote("donchian20", null); return; }
      if (!cd || cd.length < WIN) {
        // Master 4.2 #4: the layer is ON but has too little history to draw the
        // channel -> say it (pill title + the chart-corner note), never fake bars.
        this.setLayerNote("donchian20", `needs 20 bars of history (has ${cd ? cd.length : 0})`);
        return;
      }
      this.setLayerNote("donchian20", null);
      const prep = this.prepOverlay(false); // drawBaseBox() already cleared
      if (!prep) return;
      const ctx = prep.ctx;
      const ts = this.chart.timeScale();
      const n = cd.length;

      // rolling 20-bar extremes, inclusive of bar i (<=40 bars -> plain rescan)
      const upper = new Array(n).fill(null);
      const lower = new Array(n).fill(null);
      for (let i = WIN - 1; i < n; i++) {
        let mx = -Infinity, mn = Infinity;
        for (let j = i - WIN + 1; j <= i; j++) {
          const c = cd[j] || {};
          const hj = Number(c.high), lj = Number(c.low);
          if (isFinite(hj) && hj > mx) mx = hj;
          if (isFinite(lj) && lj < mn) mn = lj;
        }
        upper[i] = isFinite(mx) ? mx : null;
        lower[i] = isFinite(mn) ? mn : null;
      }

      const strokeChannel = (vals) => {
        let started = false;
        ctx.beginPath();
        for (let i = 0; i < n; i++) {
          const v = vals[i];
          if (v === null || v === undefined) { started = false; continue; }
          const x = ts.logicalToCoordinate(i);
          const y = this.candleSeries.priceToCoordinate(v);
          if (x == null || !isFinite(x) || y == null || !isFinite(y)) { started = false; continue; }
          if (started) ctx.lineTo(x, y); else { ctx.moveTo(x, y); started = true; }
        }
        ctx.stroke();
      };

      ctx.save();
      ctx.strokeStyle = "#94a3b8";
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 3]);
      strokeChannel(upper);
      strokeChannel(lower);
      ctx.restore();
    }

    // ---- C7 (2026-09-23): chart annotations --------------------------------
    // The 26px RMV strip is DELETED (uplift C7: it plotted the smoothed series as
    // a flat line, fabricated RMV 0 for a null and was off by default). The price
    // chart now carries plain-word callouts: an 11px DOM box (--surface-1 fill,
    // 1px --border, radius 6, padding 3px 6px - .cw-annot-box in app.css) with a
    // 1px --ink-3 leader to the bar's wick, 10px off it. Text colour only; the
    // box stays neutral. Hover = the rule in one line. Everything is recomputed
    // from the VISIBLE bars on every pan/zoom, and a callout that fits no lane is
    // dropped + counted in the footnote - never overlapped.
    ensureAnnotLayer() {
      if (typeof document === "undefined" || typeof document.createElement !== "function") return null;
      if (this.annotLayerEl && this.annotLayerEl.parentNode === this.container) return this.annotLayerEl;
      let el = this.annotLayerEl;
      if (!el) {
        el = document.createElement("div");
        el.className = "cw-annot-layer";
        this.annotLayerEl = el;
      }
      if (this.container) {
        if (this.container.style && !this.container.style.position) this.container.style.position = "relative";
        if (el.parentNode !== this.container) this.container.appendChild(el);
      }
      return el;
    }

    clearAnnotBoxes() {
      const layer = this.annotLayerEl;
      this.annotRects = [];
      this.annotFootnoteEl = null;   // the footnote lives inside the layer
      if (!layer) return;
      while (layer.firstChild) layer.removeChild(layer.firstChild);
    }

    dropAnnotFootnote() {
      const el = this.annotFootnoteEl;
      if (el && el.parentNode) { try { el.parentNode.removeChild(el); } catch (e) {} }
      this.annotFootnoteEl = null;
    }

    // C7.3 footnote: `N more signals hidden — zoom in`. N counts the rule signals
    // the density rules suppressed PLUS the visible callouts that fit no lane.
    renderAnnotFootnote(n) {
      // Owner-gate defect 2: the drawer never shows this note (spec: drop the
      // "N more signals hidden" line there) — the full workspace chart is
      // unaffected.
      if (!this.isWorkspace) { this.dropAnnotFootnote(); return; }
      if (!n || n <= 0) { this.dropAnnotFootnote(); return; }
      const layer = this.ensureAnnotLayer();
      if (!layer) return;
      let el = this.annotFootnoteEl;
      if (!el) {
        el = document.createElement("div");
        el.className = "cw-annot-footnote";
        this.annotFootnoteEl = el;
      }
      el.textContent = n + " more signal" + (n === 1 ? "" : "s") + " hidden \u2014 zoom in";
      if (el.parentNode !== layer) layer.appendChild(el);
    }

    // The bars the time scale currently shows (the lanes are computed from these
    // only). A sandbox chart without a time scale falls back to the whole buffer.
    visibleBarRange(nBars) {
      let from = 0, to = nBars - 1;
      try {
        const lr = this.chart.timeScale().getVisibleLogicalRange();
        if (lr && isFinite(lr.from) && isFinite(lr.to)) {
          from = Math.max(0, Math.floor(lr.from));
          to = Math.min(nBars - 1, Math.ceil(lr.to));
        }
      } catch (e) { /* no time scale (unit sandbox) */ }
      if (to < from) { from = 0; to = nBars - 1; }
      return { from: from, to: to };
    }

    // C7.1 is a builder addition: while row.rmvR / row.ema*S are absent the engine
    // says so (console.info, once per symbol) instead of quietly reading the
    // smoothed series as if it were the raw one.
    logAnnotPending(row, diag) {
      const sym = (row && row.s) ? row.s : "?";
      if (this.annotPendingLogged === sym) return;
      this.annotPendingLogged = sym;
      try {
        console.info("chart annotations: rmvR pending \u2014 using " + diag.rmv_source +
          " and the client EMA (C1 seeded) for " + sym + "; missing from the payload: " +
          (diag.pending || []).join(", "));
      } catch (e) { /* no console */ }
    }

    drawAnnotations() {
      this.clearAnnotBoxes();
      this.annotDropped = 0;
      this.annotLaneDropped = 0;
      if (!this.isWorkspace) { this.dropAnnotFootnote(); return; }
      const layer = this.ensureAnnotLayer();
      const r = this.currentStock;
      const cd = Array.isArray(this.candleData) ? this.candleData : [];
      if (!layer || !r || !cd.length || !this.chart || !this.candleSeries) { this.dropAnnotFootnote(); return; }
      const mode = (window.STATE && window.STATE.mode === "beginner") ? "words" : "numbers";
      const cands = SatMapsTVChart.chartAnnotations(r, cd, {
        mode: mode,
        // the DEFAULT-ON set (owner instruction 2026-09-23): only `tight` and
        // `breakout` draw unless the toolbar's All-callouts pill is on.
        kinds: (window.STATE && window.STATE.annotAll) ? null : SatMapsTVChart.ANNOT_DEFAULT_ON,
      });
      this.annotDropped = cands.dropped || 0;
      this.annotDiag = cands.diag || null;
      if (cands.diag && cands.diag.pending && cands.diag.pending.length) this.logAnnotPending(r, cands.diag);

      const w = this.container.clientWidth, h = this.container.clientHeight;
      if (!w || !h) { this.dropAnnotFootnote(); return; }
      const vis = this.visibleBarRange(cd.length);
      let inView = cands.filter((c) => c.barIdx >= vis.from && c.barIdx <= vis.to);
      // Owner-gate defect 2 (2026-09-27): the drawer caps at 4 signals, keeping
      // the MOST RECENT (highest barIdx) — the "9 more signals hidden — zoom in"
      // footnote is dropped there too (spec: no footnote in the drawer). The
      // full workspace chart is unchanged: it still lays out everything visible
      // and reports the true overflow via the footnote.
      const drawer = !this.isWorkspace;
      if (drawer && inView.length > 4) {
        const extra = inView.length - 4;
        inView = inView.slice().sort((a, b) => b.barIdx - a.barIdx).slice(0, 4);
        this.annotDropped += extra;
      }
      if (!inView.length) { this.renderAnnotFootnote(this.annotDropped); return; }

      const ts = this.chart.timeScale();
      const gutter = this.priceAxisWidth();
      const plotRight = gutter > 0 ? Math.max(20, w - gutter) : w;
      const paneH = (this.chart.paneSize && this.chart.paneSize().height) || h;
      const maxY = Math.max(30, paneH - 3);

      // the visible bars' own extremes: the lanes sit OUTSIDE them, so a callout
      // can never cover a wick (the overlap audit measures exactly that)
      let yTop = Infinity, yBot = -Infinity;
      for (let i = vis.from; i <= vis.to; i++) {
        const c = cd[i];
        if (!c) continue;
        const yh = this.candleSeries.priceToCoordinate(c.high);
        const yl = this.candleSeries.priceToCoordinate(c.low);
        if (yh === null || yl === null || !isFinite(yh) || !isFinite(yl)) continue;
        if (yh < yTop) yTop = yh;
        if (yl > yBot) yBot = yl;
      }
      if (!isFinite(yTop) || !isFinite(yBot)) { this.renderAnnotFootnote(this.annotDropped); return; }

      // build the boxes hidden first: their real width/height decide the lanes
      const built = [];
      inView.forEach((c) => {
        const el = document.createElement("div");
        el.className = "cw-annot-box";
        if (typeof el.setAttribute === "function") {
          el.setAttribute("data-annot-kind", c.kind);
          el.setAttribute("data-bar-idx", String(c.barIdx));
        }
        el.style.color = c.color;
        el.textContent = c.text;
        el.title = c.hover || c.text;   // hover = the rule in one line (C7.3)
        el.style.visibility = "hidden";
        layer.appendChild(el);
        built.push({ c: c, el: el });
      });
      if (!built.length) { this.renderAnnotFootnote(this.annotDropped); return; }
      const boxH = Math.max(1, built[0].el.offsetHeight) || 17;
      const band = ANNOT_RULES.leaderOffset;
      const laneYs = {
        above: [0, 1, 2].map((k) => yTop - band - boxH - k * (boxH + ANNOT_RULES.laneGapY)),
        below: [0, 1, 2].map((k) => yBot + band + k * (boxH + ANNOT_RULES.laneGapY)),
      };
      const minX = 2, maxX = Math.max(4, plotRight - 2);
      const items = [];
      built.forEach((b) => {
        const c = b.c;
        const bar = cd[c.barIdx];
        const xBar = ts.logicalToCoordinate(c.barIdx);
        const yWick = c.anchor === "above"
          ? this.candleSeries.priceToCoordinate(bar.high)
          : this.candleSeries.priceToCoordinate(bar.low);
        if (xBar === null || !isFinite(xBar) || yWick === null || !isFinite(yWick)) return;
        const bw = Math.max(1, b.el.offsetWidth);
        items.push({
          c: c, el: b.el, barIdx: c.barIdx, anchor: c.anchor,
          x: xBar, xRaw: xBar, w: bw, h: boxH, wickY: yWick,
        });
      });
      const fit = [], unplaced = [];
      items.forEach((it) => {
        if (it.w > (maxX - minX)) { unplaced.push(it); return; }
        it.x = Math.max(minX + it.w / 2, Math.min(maxX - it.w / 2, it.x));
        fit.push(it);
      });
      const res = assignAnnotLanes(fit, { laneYs: laneYs, maxY: maxY, minX: minX, maxX: maxX });
      const dropped = res.dropped.concat(unplaced);
      dropped.forEach((it) => { if (it.el && it.el.parentNode) it.el.parentNode.removeChild(it.el); });

      res.placed.forEach((it) => {
        const el = it.el;
        el.style.visibility = "";
        el.style.left = Math.round(it.x - it.w / 2) + "px";
        el.style.top = Math.round(it.laneY) + "px";
        // leader: 1px --ink-3 from the box edge to the bar's wick, 10px off it
        const y1 = it.anchor === "above" ? (it.laneY + it.h) : it.laneY;
        const y2 = it.anchor === "above" ? (it.wickY - band) : (it.wickY + band);
        const top = Math.min(y1, y2);
        const len = Math.max(1, Math.round(Math.abs(y2 - y1)));
        const leader = document.createElement("div");
        leader.className = "cw-annot-leader";
        leader.style.left = Math.round(it.xRaw) + "px";
        leader.style.top = Math.round(top) + "px";
        leader.style.height = len + "px";
        layer.appendChild(leader);
        this.annotRects.push({
          barIdx: it.barIdx, kind: it.c.kind, text: it.c.text, anchor: it.anchor, lane: it.lane,
          x: Math.round(it.x - it.w / 2), y: Math.round(it.laneY), w: Math.round(it.w), h: it.h,
          wickY: it.wickY, leaderX: Math.round(it.xRaw), leaderTop: Math.round(top), leaderH: len,
          barX: Math.round(it.xRaw),
        });
      });
      this.annotLaneDropped = dropped.length;
      this.renderAnnotFootnote(this.annotDropped + this.annotLaneDropped);
    }

    // C6 (2026-09-23): the drawer / expanded-card mini chart draws its y-range from
    // the CANDLES only (renderStock installs the autoscale provider), so a stop far
    // below the base no longer squashes the candles flat (BLUESTONE, FEDDERSHOL).
    // An off-range stop is announced at the bottom edge with a 4px --negative arrow
    // labelled `stop ↓` - the same reading the row sparkline uses (addendum §3.1 col 3).
    drawMiniEdgeArrows() {
      this.miniEdgeArrow = null;
      // Off-scale stops are named by the gutter STOP tag. The in-plot arrow sat on the candles.
      return;
      const r = this.currentStock, lv = this.lastPlan;
      if (!r || !lv || lv.stop === null || lv.stop === undefined) return;
      const cd = Array.isArray(this.candleData) ? this.candleData : [];
      if (!cd.length || !this.candleSeries) return;
      const prep = this.prepOverlay(false);
      if (!prep) return;
      const ctx = prep.ctx, w = prep.w;
      let hi = -Infinity, lo = Infinity;
      for (const c of cd) { if (c.high > hi) hi = c.high; if (c.low < lo) lo = c.low; }
      if (!isFinite(hi) || !isFinite(lo) || hi <= lo) return;
      const pad = Math.max((hi - lo) * 0.06, 1e-9);
      const yBot = this.candleSeries.priceToCoordinate(lo - pad);
      const yStop = this.candleSeries.priceToCoordinate(Number(lv.stop));
      if (yBot === null || yStop === null || !isFinite(yBot) || !isFinite(yStop)) return;
      const paneH = (this.chart.paneSize && this.chart.paneSize().height) || this.container.clientHeight || 0;
      // C6: the edge is the PRICE pane's own bottom - the pane height minus the
      // price scale's bottom margin (0.22 with the volume pane on, 0.08 without).
      // Using the raw pane height left the arrow undrawn for an off-range stop that
      // still landed inside the volume strip (measured 2026-09-23: stop y 153 vs
      // paneH-3 169 while the price pane's bottom edge sits at 134).
      let bottomMargin = 0.08;
      try {
        const m = (this.chart.priceScale("right").options() || {}).scaleMargins;
        if (m && isFinite(m.bottom)) bottomMargin = Number(m.bottom);
      } catch (e) { /* stub scale */ }
      const priceBottom = Math.max(20, Math.round(paneH * (1 - bottomMargin) - 2));
      if (yStop <= priceBottom) return;            // the stop is inside the drawn range
      const gutter = this.priceAxisWidth();
      const plotRight = gutter > 0 ? Math.max(20, w - gutter) : w;
      const arrowX = Math.max(8, plotRight - 8);
      const arrowY = Math.min(priceBottom, Math.max(10, yBot));
      ctx.save();
      ctx.fillStyle = "#f0616d";                   // --negative
      ctx.beginPath();
      ctx.moveTo(arrowX, arrowY);
      ctx.lineTo(arrowX - 4, arrowY - 4);
      ctx.lineTo(arrowX + 4, arrowY - 4);
      ctx.closePath();
      ctx.fill();
      ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, monospace";
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      ctx.fillStyle = "#f0616d";
      ctx.fillText("stop \u2193", arrowX - 6, arrowY - 1);
      ctx.restore();
      this.miniEdgeArrow = {
        kind: "stop", x: arrowX, y: arrowY, stop: Number(lv.stop),
        drawnRange: [lo - pad, hi + pad], pricePaneBottom: priceBottom,
      };
    }

    destroy() {
      // C7 (2026-09-23): the strip's teardown is gone - the annotation layer (and
      // its boxes / footnote) goes with the chart instead.
      this.dropAnnotFootnote();
      const layer = this.annotLayerEl;
      if (layer && layer.parentNode && typeof layer.parentNode.removeChild === "function") {
        try { layer.parentNode.removeChild(layer); } catch (e) {}
      }
      this.annotLayerEl = null;
      this.annotRects = [];
      // Master 4.2 #4: the layer-note element goes with the chart
      if (this.layerNoteEl && this.layerNoteEl.parentNode && typeof this.layerNoteEl.parentNode.removeChild === "function") {
        try { this.layerNoteEl.parentNode.removeChild(this.layerNoteEl); } catch (e) {}
      }
      this.layerNoteEl = null;
      this.layerNotes = {};
      // C1 (P3-40): the R-ladder rail goes with the chart, and the container gets
      // its full width back (initChart had handed 64px to the rail).
      if (this.rRailEl && this.rRailEl.parentNode && typeof this.rRailEl.parentNode.removeChild === "function") {
        try { this.rRailEl.parentNode.removeChild(this.rRailEl); } catch (e) {}
      }
      if (this.rRailRaf) {
        try { cancelAnimationFrame(this.rRailRaf); } catch (e) {}
        this.rRailRaf = null;
      }
      this.rRailEl = null;
      this.rRailRects = [];
      if (this.isWorkspace) this.container.style.width = "";
      if (this.resizeObserver) {
        this.resizeObserver.disconnect();
        this.resizeObserver = null;
      }
      if (this.chart) {
        this.chart.remove();
        this.chart = null;
      }
    }

    // ---- Master 4.3: layer switches that change the PANE, not a series ------
    // T0: the background grid is a real LAYER now (pill data-layer="grid") and it
    // is OFF by default (master 4.3 "Off by default: grid"). Only `visible` is
    // driven here; the two colours are the ones createChart() shipped with.
    applyDrawerChartChrome() {
      if (this.isWorkspace || !this.chart) return;
      const paper = cssVar("--sig-paper", "#FFFDF7");
      const ink = cssVar("--sig-ink", "#121212");
      try {
        this.chart.applyOptions({
          layout: {
            background: { type: "solid", color: paper },
            textColor: paper,
          },
          grid: {
            vertLines: { visible: false },
            horzLines: { visible: false },
          },
          rightPriceScale: {
            borderVisible: false,
            minimumWidth: 96,
            ticksVisible: false,
            scaleMargins: { top: 0.08, bottom: 0.08 },
          },
          timeScale: { visible: false, borderVisible: false },
        });
      } catch (e) { /* older chart build: the scale options below still apply */ }
      try {
        this.chart.priceScale("right").applyOptions({
          borderVisible: false,
          minimumWidth: 96,
          ticksVisible: false,
          scaleMargins: { top: 0.08, bottom: 0.08 },
        });
      } catch (e) {}
      try {
        this.chart.timeScale().applyOptions({ visible: false, borderVisible: false });
      } catch (e) {}
      try {
        this.candleSeries.applyOptions({
          lastValueVisible: false,
          priceLineVisible: false,
          upColor: paper,
          downColor: cssVar("--sig-down", "#b91c1c"),
          borderUpColor: ink,
          borderDownColor: ink,
          wickUpColor: ink,
          wickDownColor: ink,
        });
      } catch (e) {}
      // Series stay mounted. Visibility follows the layer toggles. The drawer
      // defaults EMA, AVWAP, base, and volume off so screen 03 stays candles
      // plus the three plan lines until a toggle turns a layer on.
      const layers = this.activeLayers || {};
      const showSeries = (key, on) => {
        const series = this[key];
        if (series && typeof series.applyOptions === "function") {
          try { series.applyOptions({ visible: !!on }); } catch (err) {}
        }
      };
      showSeries("ema10Series", layers.ema);
      showSeries("ema20Series", layers.ema);
      showSeries("avwapSeries", layers.avwap);
      showSeries("volumeSeries", layers.vol);
      try { this.applyVolumePane(!!layers.vol); } catch (e) {}
    }

    applyGridLayer() {
      if (!this.chart || typeof this.chart.applyOptions !== "function") return;
      const vis = !!(this.activeLayers && this.activeLayers.grid);
      try {
        this.chart.applyOptions({
          grid: {
            vertLines: { color: GRID_LINE_COLOR, visible: vis },
            horzLines: { color: GRID_LINE_COLOR, visible: vis },
          },
        });
      } catch (e) { /* a stub chart that does not take grid options */ }
    }

    // Master 4.3: "volume off leaves a blank pane" -> with the volume layer off
    // the pane is COLLAPSED and the price plot takes that space back (measured by
    // tools/_chart43_probe.cjs). Margins: ON = the shipped 0.08 / 0.22 (the
    // bottom 22% the histogram always had); OFF = the same 0.08 on both sides -
    // the file's own top margin, mirrored, so no spacing value is invented and
    // the candles claim the 14% the histogram used to hold. The volume scale
    // itself collapses to zero in the same call.
    applyVolumePane(volOn) {
      if (!this.chart || typeof this.chart.priceScale !== "function") return;
      const on = !!volOn;
      try {
        this.chart.priceScale("right").applyOptions({
          scaleMargins: { top: 0.08, bottom: on ? 0.22 : 0.08 },
        });
      } catch (e) {}
      try {
        this.chart.priceScale("vol_scale").applyOptions({
          scaleMargins: on ? { top: 0.80, bottom: 0.0 } : { top: 1.0, bottom: 0.0 },
        });
      } catch (e) {}
    }

    // Drawer y-range is the candle span. A plan level joins that span only when it
    // extends the extreme by at most 0.75x the span. A farther target or stop is
    // pinned at the plot edge by drawPlanBands so the candles stay candle-shaped.
    // The provider reads this.candleData and this.lastPlan lazily.
    applyMiniYRange() {
      if (!this.candleSeries || typeof this.candleSeries.applyOptions !== "function") return;
      try {
        this.candleSeries.applyOptions({
          autoscaleInfoProvider: (original) => {
            const cd = Array.isArray(this.candleData) ? this.candleData : [];
            let hi = -Infinity, lo = Infinity;
            for (const c of cd) { if (c.high > hi) hi = c.high; if (c.low < lo) lo = c.low; }
            if (!cd.length || !isFinite(hi) || !isFinite(lo) || hi <= lo) return original();
            const lv = this.lastPlan;
            if (lv && lv.stopBand !== "refuse") {
              const baseHi = hi, baseLo = lo, span = hi - lo;
              [lv.stop, lv.pivot, lv.target, lv.entryPrice].forEach((v) => {
                const n = Number(v);
                if (!Number.isFinite(n)) return;
                if (n > baseHi && (n - baseHi) <= span * 0.75) hi = Math.max(hi, n);
                if (n < baseLo && (baseLo - n) <= span * 0.75) lo = Math.min(lo, n);
              });
            }
            const pad = Math.max((hi - lo) * 0.12, 1e-9);
            return { priceRange: { minValue: lo - pad, maxValue: hi + pad } };
          },
        });
      } catch (e) { /* a stub series that takes no options */ }
    }

    // Width of the right price scale (the axis gutter). 0 when the library (or a
    // unit sandbox) cannot answer - callers then fall back to the library's own
    // axis chips instead of guessing where the gutter starts.
    priceAxisWidth() {
      try {
        const ps = (this.chart && typeof this.chart.priceScale === "function") ? this.chart.priceScale("right") : null;
        const wpx = (ps && typeof ps.width === "function") ? ps.width() : 0;
        return (typeof wpx === "number" && isFinite(wpx) && wpx > 0) ? wpx : 0;
      } catch (e) { return 0; }
    }

    // W15-B4 / master 4.3 (2026-09-22): the volume pane's "20D avg" reference line
    // is owned by the volume LAYER - created while the layer is ON, dropped with it.
    ensureVolumeMeanLine() {
      if (!this.volumeSeries) return;
      if (this.volumeMeanLine) {
        try { this.volumeSeries.removePriceLine(this.volumeMeanLine); } catch (e) {}
        this.volumeMeanLine = null;
      }
      if (!(this.activeLayers && this.activeLayers.vol)) return;
      const vals = (this.volumeData || []).slice(-20).map((d) => d.value).filter((v) => isFinite(v) && v > 0);
      if (vals.length < 5) return;
      const volMean = vals.reduce((a, b) => a + b, 0) / vals.length;
      // Owner-gate defect 2 (b): "20D avg" is one of the tags the drawer hides
      // (Base box / AVWAP / 20D avg) — still shown in the full workspace chart.
      this.volumeMeanLine = this.volumeSeries.createPriceLine({
        price: volMean, color: "#94a3b8", lineWidth: 1, lineStyle: LC.LineStyle.Dashed,
        axisLabelVisible: !!this.isWorkspace, title: "20D avg",
      });
    }

    toggleLayer(layerName) {
      if (this.activeLayers[layerName] === undefined) return;
      this.activeLayers[layerName] = !this.activeLayers[layerName];
      const isVisible = this.activeLayers[layerName];

      if (layerName === "ema") {
        this.ema10Series.applyOptions({ visible: isVisible });
        this.ema20Series.applyOptions({ visible: isVisible });
      } else if (layerName === "avwap") {
        this.avwapSeries.applyOptions({ visible: isVisible });
      } else if (layerName === "vol") {
        this.volumeSeries.applyOptions({ visible: isVisible });
        this.applyVolumePane(isVisible);   // master 4.3: no blank pane - the plot grows
        // the 20D-avg reference line belongs to the volume pane -> it goes with it
        this.ensureVolumeMeanLine();
      } else if (layerName === "grid") {
        this.applyGridLayer();
      } else if (layerName === "base" || layerName === "plan") {
        this.updatePriceLines();
        this.repaintOverlay();   // master 4.3: the base box + its lane label follow the pill
      } else if (layerName === "tightzones") {
        this.repaintOverlay();
      } else if (layerName === "squeezedots" || layerName === "donchian20") {
        this.repaintOverlay(); // repaint clears when the layer is off
      }
    }

    clearPriceLines() {
      for (const pl of this.priceLines) {
        try {
          this.candleSeries.removePriceLine(pl);
        } catch (_) {}
      }
      this.priceLines = [];
    }

    // Phase 2b (T8): plan lines come from computeLevels(row) with the SAME gates as
    // the card — no plan → no lines; a refused plan → no lines (the card states the
    // reason). The base box stays a separate, factual layer (the store's box top/low).
    updatePriceLines() {
      this.clearPriceLines();
      const r = this.currentStock;
      if (!r) return;

      // Master 4.3 #8 (2026-09-22): drawLevelTags owns the stacked lane for
      // pivot/stop/target, so the library's own axis chips for those SAME levels
      // are switched off wherever the stack runs — the price-axis gutter, once
      // its width is known.
      //
      // Owner-gate defect 2 (2026-09-27): the drawer used to be excluded here
      // ("its gutter is too narrow for a stack") and kept the library's own,
      // non-colliding-unaware chips for EVERY level (base box, EMAs, AVWAP
      // included) — the actual cause of the pile-up in the audit screenshot.
      // drawLevelTags now runs in the drawer too (restricted to <=4 tags), so
      // `chip` (govens Trigger/Stop/Target) is gutter-gated in BOTH contexts;
      // `secondaryChip` (Base box, AVWAP) stays OFF in the drawer unconditionally
      // — those are hidden there by design (still shown, unchanged, in the full
      // workspace chart).
      const drawer = !this.isWorkspace;
      const chip = drawer ? false : !(this.priceAxisWidth() > 0);
      const secondaryChip = this.isWorkspace ? chip : false;
      // C2 (P3-41, 2026-09-23): on the FIRST render of a symbol the price scale
      // has no width yet, so `chip` is true and the library labels every plan
      // level on top of the axis numerals - and those labels STAYED until the
      // next re-derive (measured on the shipped bytes: A2ZINFRA's target drew a
      // solid #3fbf7f label over the scale, 575 px, and only a later
      // updatePriceLines() cleared it). The fallback is marked here and undone
      // by repaintOverlay's next-frame pass once the axis width is known, so the
      // gutter stack owns every name (C3: named exactly once).
      this.chipFallback = !!chip;
      if (this.avwapSeries && typeof this.avwapSeries.applyOptions === "function") {
        try { this.avwapSeries.applyOptions({ lastValueVisible: secondaryChip }); } catch (e) {}
      }

      const hasBase = r.baseHi !== null && r.baseHi !== undefined && r.baseLo !== null && r.baseLo !== undefined && r.baseHi > r.baseLo;

      if (hasBase && this.activeLayers.base) {
        const youngTag = r.baseYoung ? " · young (provisional)" : "";
        this.priceLines.push(
          this.candleSeries.createPriceLine({
            price: r.baseHi,
            color: CHART_TRIGGER_COLOR,
            lineWidth: 1.5,
            lineStyle: LC.LineStyle.Dashed,
            axisLabelVisible: secondaryChip,
            title: `Base box top ₹${r.baseHi.toFixed(1)}${youngTag}`,
          })
        );
        this.priceLines.push(
          this.candleSeries.createPriceLine({
            price: r.baseLo,
            color: CHART_STOP_COLOR,
            lineWidth: 1.5,
            lineStyle: LC.LineStyle.Dashed,
            axisLabelVisible: secondaryChip,
            title: `Base box low ₹${r.baseLo.toFixed(1)}${youngTag}`,
          })
        );
      }

      if (!this.activeLayers.plan) { this.lastPlan = null; return; }
      const lv = planLevelsFor(r);
      this.lastPlan = lv;
      if (!lv) return;                        // no plan in this row — the card says so too
      if (lv.stopBand === "refuse") return;   // refused plan: reason on the card, no lines here
      if (drawer) return;                     // drawer bands are canvas-only; no library axis chips

      const stateTag = lv.entryState === "at" ? "" : ` · ${lv.entryState}`;
      this.priceLines.push(
        this.candleSeries.createPriceLine({
          price: lv.pivot,
          color: CHART_TRIGGER_COLOR,
          lineWidth: 1.5,
          lineStyle: LC.LineStyle.Dashed,
          axisLabelVisible: chip,
          title: `Trigger ₹${lv.pivot.toFixed(1)}${stateTag}`,
        })
      );
      this.priceLines.push(
        this.candleSeries.createPriceLine({
          price: lv.stop,
          color: CHART_STOP_COLOR,
          lineWidth: 1.5,
          lineStyle: LC.LineStyle.Dashed,
          axisLabelVisible: chip,
          title: `Stop ₹${lv.stop.toFixed(1)}${lv.stopAdr !== null ? ` · ${lv.stopAdr.toFixed(1)} ADR ${lv.stopBand}` : ""}`,
        })
      );
      if (lv.target !== null) {
        // C5 (2026-09-23): --positive (#3fbf7f) instead of #10b981, and the tag
        // reads as the R:R the card quotes (`2.1R`, `!0.7R` when below 1:1).
        const rrTag = (lv.rr !== null && lv.rr !== undefined && isFinite(Number(lv.rr)))
          ? ` · ${Number(lv.rr) >= 1 ? "" : "!"}${Number(lv.rr).toFixed(1)}R` : "";
        this.priceLines.push(
          this.candleSeries.createPriceLine({
            price: lv.target,
            color: TARGET_COLOR,
            lineWidth: 1.5,
            lineStyle: LC.LineStyle.Dashed,
            axisLabelVisible: chip,
            title: `Target ₹${lv.target.toFixed(1)}${rrTag}`,
          })
        );
      }
    }

    renderStock(stockRow, rawCandles, sessionDates = []) {
      this.currentStock = stockRow;
      if (!this.chart || !stockRow) return;

      if (!rawCandles || !rawCandles.length) {
        this.candleSeries.setData([]);
        this.volumeSeries.setData([]);
        this.ema10Series.setData([]);
        this.ema20Series.setData([]);
        this.avwapSeries.setData([]);
        this.clearPriceLines();
        this.candleData = [];
        this.lastIndicators = { ema10: null, ema20: null, avwap: null };
        this.lastPlan = null;
        this.rmvSeriesCache = null;
        this.repaintOverlay(); // clears the overlay canvas + the annotation boxes
        return;
      }

      // C2 (addendum, 2026-09-23): the drawer and the expanded card draw up to 120
      // bars when the builder has them (the card's ROW sparkline keeps its 40).
      // The payload's candle buffer carries 40 bars today; this slice is the
      // UI-side half of C2, and __chartBars is the probe's read-back.
      const BARS_MAX = 120;
      const raw = (rawCandles.length > BARS_MAX) ? rawCandles.slice(rawCandles.length - BARS_MAX) : rawCandles;
      const n = raw.length;
      this.barsDrawn = n;
      try { window.__chartBars = n; } catch (e) { /* no window (sandbox) */ }
      const dateOffset = Math.max(0, sessionDates.length - n);

      const candleData = [];
      const volumeData = [];
      const formattedCandles = [];
      let ema10Data = [];
      let ema20Data = [];
      let avwapData = [];

      for (let i = 0; i < n; i++) {
        const c = raw[i];
        const o = Number(c[0]), h = Number(c[1]), l = Number(c[2]), cl = Number(c[3]), v = Number(c[4]);
        const dateStr = c[5] || sessionDates[dateOffset + i] || `2026-01-${String(i + 1).padStart(2, "0")}`;

        // C7 (2026-09-23): the bar objects carry `volume` now. The breakout rule
        // reads the bars' own volumes, and before this the engine's candle objects
        // held only OHLC - so `breakout` could never fire on the real chart (the
        // capture's stub pass caught it; the Node fixture passed raw arrays, which
        // do carry v). lightweight-charts ignores the extra field.
        candleData.push({ time: dateStr, open: o, high: h, low: l, close: cl, volume: v });
        volumeData.push({
          time: dateStr,
          value: v,
          color: cl >= o ? "rgba(0, 224, 164, 0.45)" : "rgba(255, 77, 106, 0.45)",
        });
        formattedCandles.push([o, h, l, cl, v, dateStr]);
      }

      this.currentCandles = formattedCandles;
      this.candleData = candleData;
      this.isIntraday = false;

      this.candleSeries.setData(candleData);
      this.volumeSeries.setData(volumeData);

      // W15-B4: volume 20-day mean as a reference line on the volume pane. Master
      // 4.3 (2026-09-22): the line now lives and dies with the volume LAYER (see
      // ensureVolumeMeanLine) -> a collapsed pane leaves no orphan "20D avg" chip.
      this.volumeData = volumeData;
      this.ensureVolumeMeanLine();

      // C1 (addendum, 2026-09-23): the builder's full-history ema10S/ema20S win
      // when the payload carries them; otherwise the client EMA is SEEDED with the
      // SMA of the first `period` bars and NOTHING is drawn before that seed bar
      // (the old path seeded on bar 1, so the 20-EMA was unconverged across the
      // left half of the buffer). The same helper feeds the annotation rules, so
      // the drawn line and the rule read the SAME series.
      const ann = annotSeriesFor(stockRow, candleData);
      this.annotInputs = ann;
      this.rmvSeriesCache = {
        sym: stockRow.s, raw: ann.rmvRaw, avg: ann.rmvAvg,
        source: ann.rmvSource, pending: ann.pending,
      };
      ema10Data = [];
      ema20Data = [];
      for (let i = 0; i < n; i++) {
        const t = candleData[i].time;
        if (ann.ema10[i] !== null) ema10Data.push({ time: t, value: ann.ema10[i] });
        if (ann.ema20[i] !== null) ema20Data.push({ time: t, value: ann.ema20[i] });
      }
      this.ema10Series.setData(ema10Data);
      this.ema20Series.setData(ema20Data);

      // Determine AVWAP Anchor Index
      // Determine AVWAP Anchor Index
      let anchorIdx = 0;
      let anchorType = "SWING_LOW";
      let anchorLabel = "40D Low";

      // 1. EP Results Catalyst Date (highest priority if catalyst exists within visible 40 sessions)
      if (stockRow.epCatalyst && stockRow.epCatalyst.session) {
        const epSession = String(stockRow.epCatalyst.session).substring(0, 10);
        // Master 4.2 #3: the catalyst date is a calendar day; on a non-session day
        // (weekend / holiday) it now resolves to the NEAREST session within +/-2
        // sessions and the label says how far off that is.
        const epRes = this.resolveAnchorIdx(formattedCandles.map((c) => c[5]), epSession);
        if (epRes) {
          anchorIdx = epRes.idx;
          anchorType = "EP";
          anchorLabel = `EP ${stockRow.epCatalyst.period || "Results"}${anchorOffNote(epRes)}`;
        }
      }

      // 2. True IPO Listing Day (ONLY if stock is truly marked as an IPO AND listing date is within visible candle history)
      if (anchorType === "SWING_LOW" && stockRow.ipo && stockRow.listed) {
        const listedDate = String(stockRow.listed || "").substring(0, 10);
        if (listedDate >= formattedCandles[0][5] && listedDate <= formattedCandles[n - 1][5]) {
          const ipoRes = this.resolveAnchorIdx(formattedCandles.map((c) => c[5]), listedDate);
          if (ipoRes) {
            anchorIdx = ipoRes.idx;
            anchorType = "IPO";
            anchorLabel = `IPO Listing${anchorOffNote(ipoRes)}`;
          }
        }
      }

      // 3. Fallback: 40-Session Major Swing Low (Cycle Low)
      if (anchorType === "SWING_LOW") {
        let minLow = Infinity;
        let minIdx = 0;
        for (let i = 0; i < n; i++) {
          if (formattedCandles[i][2] < minLow) {
            minLow = formattedCandles[i][2];
            minIdx = i;
          }
        }
        anchorIdx = minIdx;
        anchorType = "SWING_LOW";
        anchorLabel = `40D Low ₹${minLow.toFixed(1)}`;
      }

      this.activeAnchorLabel = anchorLabel;
      this.activeAnchorType = anchorType;

      // Calculate AVWAP
      const markers = [];
      if (window.SatMapsIndicators) {
        const avwapVals = window.SatMapsIndicators.calculateAVWAP(formattedCandles, anchorIdx);
        avwapData = [];
        for (let i = 0; i < n; i++) {
          if (avwapVals[i] !== null) {
            avwapData.push({ time: candleData[i].time, value: avwapVals[i] });
          }
        }
        this.avwapSeries.setData(avwapData);

        if (candleData[anchorIdx]) {
          markers.push({
            time: candleData[anchorIdx].time,
            position: "belowBar",
            color: anchorType === "EP" ? "#d946ef" : anchorType === "IPO" ? "#38bdf8" : "#10b981",
            shape: anchorType === "EP" ? "circle" : "arrowUp",
            text: anchorLabel,
          });
        }
      }

      // G61 / 2026-09-19 + master 4.3 #9 (2026-09-22): the base-window edge used to
      // be a library marker whose text sat ON the candles. The label now lives on a
      // clear lane beside the base box (drawBaseStartLabel, painted together with
      // the box) and a 1px leader ties it to the box edge at the anchor bar's own x,
      // so nothing is pushed into the price action any more. The AVWAP anchor marker
      // above is unchanged.

      if (!this.isWorkspace) markers.length = 0;
      this.candleSeries.setMarkers(markers);
      this.updatePriceLines();
      this.repaintOverlay(); // base box + tight zones + RMV strip
      this.chart.timeScale().fitContent();

      const lastE10 = (typeof ema10Data !== "undefined" && ema10Data.length) ? ema10Data[ema10Data.length - 1] : null;
      const lastE20 = (typeof ema20Data !== "undefined" && ema20Data.length) ? ema20Data[ema20Data.length - 1] : null;
      const lastAvwap = (typeof avwapData !== "undefined" && avwapData.length) ? avwapData[avwapData.length - 1] : null;

      this.updateHudWithBar(candleData[n - 1], volumeData[n - 1], formattedCandles[n - 1], {
        ema10: lastE10,
        ema20: lastE20,
        avwap: lastAvwap,
      });
      // cache for the crosshair-leave branch (same values, same bar)
      this.lastIndicators = { ema10: lastE10, ema20: lastE20, avwap: lastAvwap };
      if (!this.isWorkspace) {
        this.applyDrawerChartChrome();
        // setData autoscaled before lastPlan existed. Re-bind the provider and
        // push the same candles again so the price scale asks for a range that
        // includes a nearby target before the overlay reads coordinates.
        this.applyMiniYRange();
        try { this.candleSeries.setData(this.candleData); } catch (e) {}
        try { this.candleSeries.setMarkers([]); } catch (e) {}
        // Screen 03 draws a short recent window at about 7px per bar, filling
        // the plot. fitContent on the full daily history turns those bars into
        // hairlines and parks them on the right. The workspace chart above
        // still calls fitContent. Do not call it again here.
        const fitDrawerBars = () => {
          try {
            const ts = this.chart.timeScale();
            const measured = (typeof ts.width === "function") ? ts.width() : 0;
            const plotW = measured > 40 ? measured : 440;
            const n = Math.max(1, (this.candleData || []).length);
            // A long history stays at 7px and scrolls to the latest bars, which
            // is the reference's recent window. A short history widens until
            // those bars fill the plot instead of sitting in a right-hand cluster.
            let spacing = 7;
            if (n * spacing < plotW - 8) spacing = Math.min(22, (plotW - 8) / n);
            ts.applyOptions({
              barSpacing: spacing,
              rightOffset: 1,
              fixLeftEdge: false,
              fixRightEdge: false,
            });
            ts.scrollToRealTime();
          } catch (e) {}
        };
        fitDrawerBars();
        const series = this.candleSeries;
        requestAnimationFrame(() => {
          try { series.setMarkers([]); } catch (err) {}
          fitDrawerBars();
        });
        this.repaintOverlay();
      }
    }

    handleCrosshair(param) {
      if (!param || !param.time || !param.seriesData) {
        if (this.currentCandles && this.currentCandles.length) {
          const lastIdx = this.currentCandles.length - 1;
          const lastCandle = this.currentCandles[lastIdx];
          // Phase 2b: pass the cached indicator values — without them the HUD read
          // "10-EMA: ₹— · 20-EMA: ₹— · AVWAP: ₹—" after the pointer left the pane.
          this.updateHudWithBar(
            { time: lastCandle[5], open: lastCandle[0], high: lastCandle[1], low: lastCandle[2], close: lastCandle[3] },
            { value: lastCandle[4] },
            lastCandle,
            this.lastIndicators || {}
          );
        }
        return;
      }

      const bar = param.seriesData.get(this.candleSeries);
      const vol = param.seriesData.get(this.volumeSeries);
      const ema10 = param.seriesData.get(this.ema10Series);
      const ema20 = param.seriesData.get(this.ema20Series);
      const avwap = param.seriesData.get(this.avwapSeries);

      if (bar) {
        const ind = { ema10, ema20, avwap };
        this.lastIndicators = ind;   // the hovered bar's own values, for the leave branch
        this.updateHudWithBar(bar, vol, null, ind);
      }
    }

    updateHudWithBar(bar, vol, rawBar, indicators = {}) {
      if (!bar) return;
      const prefix = this.isWorkspace ? "cw-" : "lux-";

      const dateEl = document.getElementById(`${prefix}hud-date`);
      const ohlcEl = document.getElementById(`${prefix}hud-ohlc`);
      const volEl = document.getElementById(`${prefix}hud-vol`);
      const emaEl = document.getElementById(`${prefix}hud-ema`);
      const quantEl = document.getElementById(`${prefix}hud-quant`);

      if (dateEl) dateEl.textContent = bar.time || "—";
      if (ohlcEl) {
        const chg = bar.open ? (((bar.close - bar.open) / bar.open) * 100).toFixed(2) : "0.00";
        const chgSign = chg >= 0 ? "+" : "";
        const color = bar.close >= bar.open ? "#00e0a4" : "#ff4d6a";
        ohlcEl.innerHTML = `O: <b>${bar.open.toFixed(2)}</b> H: <b>${bar.high.toFixed(2)}</b> L: <b>${bar.low.toFixed(2)}</b> C: <b style="color:${color}">${bar.close.toFixed(2)}</b> (${chgSign}${chg}%)`;
      }
      if (volEl && vol) {
        const vNum = vol.value || 0;
        const vStr = vNum >= 10000000 ? `${(vNum / 10000000).toFixed(2)} Cr` : vNum >= 100000 ? `${(vNum / 100000).toFixed(2)} L` : vNum.toLocaleString();
        volEl.innerHTML = `Vol: <b>${vStr}</b>`;
      }

      if (emaEl) {
        const getVal = (v) => {
          if (v === null || v === undefined) return "—";
          if (typeof v === "object") return (v.value !== null && v.value !== undefined) ? v.value.toFixed(1) : "—";
          return Number(v).toFixed(1);
        };
        const e10Val = getVal(indicators.ema10);
        const e20Val = getVal(indicators.ema20);
        const avwapVal = getVal(indicators.avwap);
        const avwapTag = this.activeAnchorLabel ? ` (${this.activeAnchorLabel})` : "";
        emaEl.innerHTML = `<span style="color:#38bdf8;">10-EMA: <b>&#8377;${e10Val}</b></span> · <span style="color:#f59e0b;">20-EMA: <b>&#8377;${e20Val}</b></span> · <span style="color:#2dd4bf;">AVWAP${avwapTag}: <b>&#8377;${avwapVal}</b></span>`;
      }

      if (quantEl && this.currentStock) {
        const r = this.currentStock;
        // C7.4 (2026-09-23): the HUD reads the HOVERED bar's RMV, not the row's
        // latest value: `RMV 8 (raw) · 14 (5-bar avg)`. While the builder's raw
        // series is pending the readout is `RMV 14 (5-bar avg)` - the smoothed
        // number is never dressed up as the raw one.
        const idx = this.annotBarIndex(bar.time);
        const cache = this.rmvSeriesCache;
        // C7.1 pending: the fallback series IS the smoothed one - it must never be
        // labelled `(raw)`. The `(raw)` half only appears once row.rmvR is real.
        const rawIsReal = !!(cache && cache.source === "rmvR");
        const raw = (cache && idx >= 0 && rawIsReal) ? cache.raw[idx] : null;
        const avg = (cache && idx >= 0) ? cache.avg[idx] : null;
        const fmtRmv = (v) => (Math.round(v * 10) / 10);
        // band word follows whichever value is shown (raw wins when it exists)
        const shown = (raw !== null) ? raw : (avg !== null ? avg : null);
        let tag = "", col = "#94a3b8";
        if (shown === null && r.rmv !== null && r.rmv !== undefined) { tag = ""; col = "#94a3b8"; }
        const bandVal = (shown !== null) ? shown : Number(r.rmv);
        if (bandVal !== null && bandVal !== undefined && isFinite(bandVal)) {
          if (bandVal <= 10.0) { tag = "ULTRA-TIGHT"; col = "#10b981"; }
          else if (bandVal <= 15.0) { tag = "TIGHT"; col = "#34d399"; }
          else if (bandVal <= 20.0) { tag = "WARM"; col = "#f59e0b"; }
          else if (bandVal <= 50.0) { tag = "NEUTRAL"; col = "#94a3b8"; }
          else if (bandVal <= 75.0) { tag = "LOOSE"; col = "#fb923c"; }
          else { tag = "EXPANSION"; col = "#ef4444"; }
        }
        let rmvBadge = "";
        if (raw !== null && avg !== null) rmvBadge = `RMV ${fmtRmv(raw)} (raw) · ${fmtRmv(avg)} (5-bar avg)`;
        else if (avg !== null) rmvBadge = `RMV ${fmtRmv(avg)} (5-bar avg)`;
        else if (raw !== null) rmvBadge = `RMV ${fmtRmv(raw)} (raw)`;
        else if (r.rmv !== null && r.rmv !== undefined && isFinite(Number(r.rmv))) rmvBadge = `RMV ${Number(r.rmv).toFixed(1)} (latest)`;
        if (rmvBadge && tag) rmvBadge += ` · <b style="color:${col}">${tag}</b>`;
        const burstStr = r.burst ? ` · Burst: <b>+${r.burst}</b>` : "";
        quantEl.innerHTML = `${rmvBadge}${burstStr}`;
      }
    }

    // The bar buffer index behind a HUD readout (the crosshair hands over the bar's
    // own date/time). -1 when the bar is not in the buffer (intraday frames).
    annotBarIndex(time) {
      const cd = Array.isArray(this.candleData) ? this.candleData : [];
      if (time === null || time === undefined) return -1;
      for (let i = cd.length - 1; i >= 0; i--) if (cd[i] && cd[i].time === time) return i;
      return -1;
    }

    renderIntraday(raw1mCandles) {
      if (!this.chart || !raw1mCandles || !raw1mCandles.length) return;
      const candleData = [];
      const volumeData = [];
      for (const bar of raw1mCandles) {
        const t = Number(bar[0]);
        const o = Number(bar[1]), h = Number(bar[2]), l = Number(bar[3]), c = Number(bar[4]), v = Number(bar[5] || 0);
        candleData.push({ time: t, open: o, high: h, low: l, close: c });
        volumeData.push({
          time: t,
          value: v,
          color: c >= o ? "rgba(0, 224, 164, 0.45)" : "rgba(255, 77, 106, 0.45)",
        });
      }
      this.isIntraday = true;
      this.candleData = candleData;
      this.candleSeries.setData(candleData);
      this.volumeSeries.setData(volumeData);
      if (this.ema10Series) this.ema10Series.setData([]);
      if (this.ema20Series) this.ema20Series.setData([]);
      if (this.avwapSeries) this.avwapSeries.setData([]);
      // intraday has no EMA/AVWAP series: the cached values would be a lie
      this.lastIndicators = { ema10: null, ema20: null, avwap: null };
      // C7: an intraday frame has no session RMV either - the bar-indexed cache
      // and the annotation boxes go with the daily buffer.
      this.rmvSeriesCache = null;
      this.clearAnnotBoxes();
      this.dropAnnotFootnote();
      this.clearPriceLines();
      this.chart.timeScale().fitContent();
    }

    updateLiveTick(tick) {
      if (!this.candleSeries || !this.currentStock) return;
      if (tick.s !== this.currentStock.s) return;
      const p = Number(tick.p);
      if (!p || isNaN(p)) return;

      if (this.isIntraday && this.candleData && this.candleData.length > 0) {
        const lastBar = this.candleData[this.candleData.length - 1];
        const nowSec = Math.floor(Date.now() / 1000);
        const barSec = Math.floor(nowSec / 60) * 60;
        if (lastBar.time === barSec) {
          lastBar.high = Math.max(lastBar.high, p);
          lastBar.low = Math.min(lastBar.low, p);
          lastBar.close = p;
          this.candleSeries.update(lastBar);
        } else if (nowSec > lastBar.time) {
          const newBar = { time: barSec, open: p, high: p, low: p, close: p };
          this.candleData.push(newBar);
          this.candleSeries.update(newBar);
        }
      } else if (this.candleData && this.candleData.length > 0) {
        const lastBar = this.candleData[this.candleData.length - 1];
        const updated = {
          time: lastBar.time,
          open: lastBar.open,
          high: Math.max(lastBar.high, p),
          low: Math.min(lastBar.low, p),
          close: p,
          volume: lastBar.volume,   // C7: the breakout rule reads it
        };
        this.candleSeries.update(updated);
      }
    }
  }

  // C7 (2026-09-23): the rule engine, the density filter and the lane assignment
  // are pure functions exposed on the class, so tools/test_chart_annot.cjs can
  // re-verify every callout against the doc's table without a browser. ONE
  // implementation - the chart instance calls exactly these.
  SatMapsTVChart.ANNOT_RULES = ANNOT_RULES;
  SatMapsTVChart.ANNOT_KINDS = ANNOT_KINDS;
  SatMapsTVChart.ANNOT_TONES = ANNOT_TONES;
  SatMapsTVChart.ANNOT_DEFAULT_ON = ANNOT_DEFAULT_ON;
  SatMapsTVChart.chartAnnotations = chartAnnotations;
  SatMapsTVChart.annotDensity = annotDensity;
  SatMapsTVChart.assignAnnotLanes = assignAnnotLanes;
  SatMapsTVChart.annotSeriesFor = annotSeriesFor;
  SatMapsTVChart.annotBar = annotBar;
  SatMapsTVChart.annotText = annotText;
  SatMapsTVChart.seededEMA = seededEMA;
  SatMapsTVChart.alignSeries = alignSeries;

  window.SatMapsTVChart = SatMapsTVChart;
})(window);
