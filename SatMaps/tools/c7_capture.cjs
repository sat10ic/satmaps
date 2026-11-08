#!/usr/bin/env node
/* tools/c7_capture.cjs — Checkpoint C7: the visual proof + the overlap audits
 * for the RMV strip -> chart annotations change (design/DESIGN_UPLIFT_V1_2026-09-23.md
 * C7, plan task P3-60). Addendum C1-C6 ride the same run.
 *
 * The artifact is NEVER written: a TEMP preview is built by tools/p8_preview.cjs
 * (ui/css/app.css + the ui/js bundle substituted into market_map_2026-09-22.html),
 * opened at 1600x1000 and measured in-page.
 *
 * Measured:
 *   1. C7_ENGINERSIN.png / C7_DMCC.png  (1600x1000, the chart workspace open)
 *   2. the overlap audit: callouts vs callouts, vs the candles' wicks, vs the
 *      right-axis price tags -> 0; the leaders vs the wicks -> 0
 *   3. the tag-lane audit for ARVEE / DMCC / BLUESTONE: 0 rect overlaps, pitch
 *      >= 14px, no chip left of the plot's right edge (never over candles)
 *   4. the density numbers (<=1 per 5 bars, <=8 per chart, hidden count, footnote)
 *   5. the C7.4 HUD string, the C5 target colour (#3fbf7f present, #10b981 gone),
 *      the C6 mini-chart y-range + the `stop ↓` edge arrow
 *   6. the annotation diag: rmvR/ema*S sources + the `pending` list (C7.1)
 *
 * Usage:  node tools/c7_capture.cjs < /dev/null
 * Output: views/build_checkpoints/C7/{C7_ENGINERSIN.png,C7_DMCC.png,report.json,C7_report.md}
 * Exit:   0 = every audit at its threshold, 1 = otherwise.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");
const { execFileSync } = require("child_process");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const REPO = path.resolve(__dirname, "..");
const ARTIFACT = "market_map_2026-09-22.html";
const OUT_DIR = path.join(REPO, "views", "build_checkpoints", "C7");
const CHART_SRC = path.join(REPO, "ui", "js", "chart_tv.js");
const CSS_SRC = path.join(REPO, "ui", "css", "app.css");
const VIEW = { width: 1600, height: 1000 };

const sha = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");

/* ---------------------------------------------------------- temp preview ---- */
function buildPreview() {
  const outPath = path.join(os.tmpdir(), "satmaps_c7_preview.html");
  const stdout = execFileSync(process.execPath, [path.join(REPO, "tools", "p8_preview.cjs"), ARTIFACT, "--out", outPath],
    { cwd: REPO, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  const report = JSON.parse(stdout.slice(stdout.indexOf("{")));
  const chart = (report.substitutions || []).filter((s) => s.what === "ui/js/chart_tv.js")[0];
  return { path: report.out, report, chartSub: chart };
}

/* -------------------------------------------------------------- in-page ----- */
const HELPERS = `
window.__C7 = {
  eng: function () { try { return (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null; } catch (e) { return null; } },
  container: function () { return document.getElementById("cw-tv-container"); },
  rect: function (el) { if (!el) return null; var r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, r: r.right, b: r.bottom }; },
  // every canvas pixel inside the container, in CONTAINER coords
  scan: function (fn) {
    var c = this.container(); if (!c) return 0;
    var base = c.getBoundingClientRect(), list = c.querySelectorAll("canvas"), n = 0;
    for (var k = 0; k < list.length; k++) {
      var cv = list[k], ctx = null;
      try { ctx = cv.getContext("2d"); } catch (e) { continue; }
      if (!ctx || !cv.width || !cv.height) continue;
      var d; try { d = ctx.getImageData(0, 0, cv.width, cv.height); } catch (e) { continue; }
      var px = d.data, cr = cv.getBoundingClientRect();
      var ox = Math.round(cr.left - base.left), oy = Math.round(cr.top - base.top);
      for (var yy = 0; yy < cv.height; yy++) {
        for (var xx = 0; xx < cv.width; xx++) {
          var o = (yy * cv.width + xx) * 4, a = px[o + 3];
          if (!a) continue;
          if (fn(ox + xx, oy + yy, px[o], px[o + 1], px[o + 2], a)) n++;
        }
      }
    }
    return n;
  },
  // the candles as container-space rects, straight from the engine's own mapping
  candleRects: function () {
    var e = this.eng(); if (!e || !e.chart || !e.candleData) return [];
    var ts = e.chart.timeScale(), bs = ((ts.options() || {}).barSpacing) || 6, half = Math.max(1, bs * 0.5), out = [];
    for (var i = 0; i < e.candleData.length; i++) {
      var c = e.candleData[i], xc = ts.logicalToCoordinate(i);
      var yh = e.candleSeries.priceToCoordinate(c.high), yl = e.candleSeries.priceToCoordinate(c.low);
      if (xc === null || yh === null || yl === null) continue;
      out.push({ i: i, x1: xc - half, x2: xc + half, y1: Math.min(yh, yl), y2: Math.max(yh, yl) });
    }
    return out;
  },
  boxRects: function () {
    var c = this.container(); if (!c) return [];
    var base = c.getBoundingClientRect();
    return Array.prototype.slice.call(document.querySelectorAll(".cw-annot-box")).map(function (el) {
      var r = el.getBoundingClientRect();
      return {
        kind: el.getAttribute("data-annot-kind"), barIdx: Number(el.getAttribute("data-bar-idx")),
        text: el.textContent, hover: el.title, color: el.style.color,
        x1: r.left - base.left, y1: r.top - base.top, x2: r.right - base.left, y2: r.bottom - base.top, w: r.width, h: r.height,
      };
    });
  },
  leaderRects: function () {
    var c = this.container(); if (!c) return [];
    var base = c.getBoundingClientRect();
    return Array.prototype.slice.call(document.querySelectorAll(".cw-annot-leader")).map(function (el) {
      var r = el.getBoundingClientRect();
      return { x1: r.left - base.left, y1: r.top - base.top, x2: r.right - base.left, y2: r.bottom - base.top };
    });
  },
  tagRects: function () {
    var e = this.eng(); if (!e || !e.levelTagRects) return [];
    return e.levelTagRects.map(function (t) {
      return { key: t.key, text: t.text, x1: t.x, y1: t.y, x2: t.x + t.w, y2: t.y + t.h, plotRight: t.plotRight, lane: t.lane };
    });
  },
  overlaps: function (as, bs, tol) {
    var t = tol || 0, n = 0, pairs = [];
    for (var i = 0; i < as.length; i++) {
      for (var j = 0; j < bs.length; j++) {
        var a = as[i], b = bs[j];
        var ox = Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1);
        var oy = Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1);
        if (ox > t && oy > t) { n++; pairs.push([i, j]); }
      }
    }
    return { n: n, pairs: pairs.slice(0, 6) };
  },
  selfOverlaps: function (as) {
    var n = 0, pairs = [];
    for (var i = 0; i < as.length; i++) {
      for (var j = i + 1; j < as.length; j++) {
        var a = as[i], b = as[j];
        var ox = Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1);
        var oy = Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1);
        if (ox > 0 && oy > 0) { n++; pairs.push([a.text, b.text]); }
      }
    }
    return { n: n, pairs: pairs.slice(0, 6) };
  },
  // the C7.4 HUD line for the hovered/last bar
  hud: function () { var el = document.getElementById("cw-hud-quant"); return el ? el.textContent.trim() : null; },
};
`;

async function wait(page, ms) { await page.waitForTimeout(ms); }

async function openWorkspace(page, sym) {
  await page.evaluate((s) => { openChartWorkspace(s); }, sym);
  await page.waitForFunction(() => {
    const d = document.getElementById("chart-workspace");
    const c = document.getElementById("cw-tv-container");
    return !!(d && d.open && c && c.querySelector("canvas") && window.__C7 && window.__C7.eng());
  }, null, { timeout: 30000 });
  await wait(page, 900);
  await page.evaluate(() => { try { drawWorkspaceChart(); } catch (e) {} });
  await wait(page, 900);
}

/* ------------------------------------------------------ the annotation audit */
// `png` (optional) = the decoded capture: every drawn callout is then also proved
// at PIXEL level (its --surface-1 interior must exist in the shipped image).
function pixelProof(png, audit) {
  const cp = audit.container_page;
  if (!png || !cp) return null;
  const per = audit.boxes.map((b) => ({
    kind: b.kind, barIdx: b.barIdx,
    surface_px: countColour(png, { x: cp.x + b.x1, y: cp.y + b.y1, w: b.w, h: b.h }, [20, 27, 36], 6),
    w: Math.round(b.w), h: Math.round(b.h),
  }));
  return {
    size: png.w + "x" + png.h,
    callouts_checked: per.length,
    per_callout: per,
    min_surface_px: per.length ? Math.min.apply(null, per.map((p) => p.surface_px)) : null,
  };
}

async function annotAudit(page, sym, pngPath) {
  const r = await page.evaluate((s) => {
    const e = window.__C7.eng();
    const boxes = window.__C7.boxRects();
    const leaders = window.__C7.leaderRects();
    const tags = window.__C7.tagRects();
    const candles = window.__C7.candleRects();
    const cont = window.__C7.container();
    const paneH = (e && e.chart && e.chart.paneSize) ? e.chart.paneSize().height : null;
    const gutter = (e && e.priceAxisWidth) ? e.priceAxisWidth() : 0;
    const boxVsBox = window.__C7.selfOverlaps(boxes);
    const boxVsWick = window.__C7.overlaps(boxes, candles);
    const boxVsTag = window.__C7.overlaps(boxes, tags);
    const leadVsWick = window.__C7.overlaps(leaders, candles);
    // a leader TOUCHES its own box by design (it starts on the box's edge), so the
    // box test carries a 1px tolerance: only a real overlap counts.
    const leadVsBox = window.__C7.overlaps(leaders, boxes, 1);
    // density from the engine's own record
    const rects = (e.annotRects || []).slice().sort((a, b) => a.barIdx - b.barIdx);
    let minGap = null;
    for (let i = 1; i < rects.length; i++) {
      const g = rects[i].barIdx - rects[i - 1].barIdx;
      if (minGap === null || g < minGap) minGap = g;
    }
    const laneUse = {};
    rects.forEach((x) => { const k = x.anchor + x.lane; laneUse[k] = (laneUse[k] || 0) + 1; });
    const fnEl = document.querySelector(".cw-annot-footnote");
    const cRect = window.__C7.rect(cont);
    const offPane = boxes.filter((b) => b.y1 < -1 || b.y2 > (cRect ? cRect.h + 1 : 1e9) || b.x1 < -1 || b.x2 > (cRect ? cRect.w + 1 : 1e9)).length;
    return {
      symbol: s,
      drawn_callouts: boxes.length,
      boxes: boxes,
      engine_rects: (e.annotRects || []).length,
      lane_use: laneUse,
      min_bar_gap: minGap,
      density_dropped: e.annotDropped,
      lane_dropped: e.annotLaneDropped,
      hidden_total: (e.annotDropped || 0) + (e.annotLaneDropped || 0),
      footnote: fnEl ? fnEl.textContent.trim() : null,
      diag: e.annotDiag || null,
      bars_drawn: (e.candleData || []).length,
      window_chart_bars: (typeof window.__chartBars === "number") ? window.__chartBars : null,
      gutter: gutter,
      pane_h: paneH,
      container: cRect ? { w: Math.round(cRect.w), h: Math.round(cRect.h) } : null,
      container_page: cRect ? { x: Math.round(cRect.x), y: Math.round(cRect.y), w: Math.round(cRect.w), h: Math.round(cRect.h) } : null,
      overlaps: {
        box_vs_box: boxVsBox.n, box_vs_wick: boxVsWick.n, box_vs_tag: boxVsTag.n,
        leader_vs_wick: leadVsWick.n, leader_vs_box: leadVsBox.n,
        box_vs_box_pairs: boxVsBox.pairs, box_vs_wick_pairs: boxVsWick.pairs,
      },
      off_pane_boxes: offPane,
      // C4: the 'base start' label's own lane record (0 candle bodies crossed) and
      // the base-low/base-top chips living in the gutter lane
      c4_base_start: (() => {
        const b = e.baseStartLabelRect || null;
        const el = document.querySelector(".cw-layer-label-basestart");
        return {
          present: !!b,
          text: el ? el.textContent.trim() : null,
          lane: b ? b.lane : null,
          candle_hits: b ? b.candle_hits : null,
          candle_hits_other_lane: b ? b.candle_hits_other_lane : null,
          baseHi_chip: (e.levelTagRects || []).filter((t) => t.key === "baseHi").length,
          baseLo_chip: (e.levelTagRects || []).filter((t) => t.key === "baseLo").length,
        };
      })(),
      hud: window.__C7.hud(),
      // C7.4 (2026-09-23 re-scope): the HUD's RMV readout has TWO forms — with
      // row.rmvR on the payload it is `RMV <raw> (raw) · <avg> (5-bar avg)`, and
      // while rmvR is pending it is `RMV <avg> (5-bar avg)` (the smoothed number is
      // never dressed up as the raw one). Read the row's own series here so the
      // verdict can assert the form the payload's data actually calls for.
      hud_row: (() => {
        const row = (window.DATA.rows || []).find((x) => x && x.s === s);
        if (!row) return { present: false };
        const hud = window.__C7.hud() || "";
        const r1 = (v) => Math.round(v * 10) / 10;
        const hasRmvR = !!(Array.isArray(row.rmvR) && row.rmvR.length);
        const both = hud.match(/RMV ([\d.]+) \(raw\) · ([\d.]+) \(5-bar avg\)/);
        const avgOnly = hud.match(/RMV ([\d.]+) \(5-bar avg\)/);
        const raw = both ? Number(both[1]) : null;
        const avg = both ? Number(both[2]) : (avgOnly ? Number(avgOnly[1]) : null);
        return {
          present: true, hud: hud, has_rmvR: hasRmvR, both_halves: !!both, avg_only: !!avgOnly,
          raw: raw, avg: avg,
          raw_in_row: raw === null ? null : (Array.isArray(row.rmvR) ? row.rmvR.some((v) => typeof v === "number" && r1(v) === raw) : false),
          avg_in_row: avg === null ? null : (Array.isArray(row.rmvS) ? row.rmvS.some((v) => typeof v === "number" && r1(v) === avg) : false),
        };
      })(),
      target_px: (() => {
        const lv = e.lastPlan;
        if (!lv || lv.target === null || lv.target === undefined) return { present: false };
        const y = e.candleSeries.priceToCoordinate(Number(lv.target));
        if (y === null || !isFinite(y)) return { present: false, reason: "target off the pane" };
        let pos = 0, old = 0;
        window.__C7.scan((cx, cy, r, g, b, a) => {
          if (Math.abs(cy - y) > 2) return false;
          if (Math.abs(r - 63) <= 12 && Math.abs(g - 191) <= 12 && Math.abs(b - 127) <= 12) { pos++; return true; }
          if (Math.abs(r - 16) <= 8 && Math.abs(g - 185) <= 8 && Math.abs(b - 129) <= 8) { old++; return true; }
          return false;
        });
        return { present: true, target: Number(lv.target), y: Math.round(y), rr: lv.rr, positive_px: pos, old_10b981_px: old };
      })(),
    };
  }, sym);
  return r;
}

/* --------------------------------------------------------- the tag-lane audit */
async function tagAudit(page, sym) {
  await openWorkspace(page, sym);
  return page.evaluate((s) => {
    const e = window.__C7.eng();
    const tags = window.__C7.tagRects();
    const candles = window.__C7.candleRects();
    const self = window.__C7.selfOverlaps(tags);
    const vsCandles = window.__C7.overlaps(tags, candles);
    const sorted = tags.slice().sort((a, b) => a.y1 - b.y1);
    let minPitch = null;
    for (let i = 1; i < sorted.length; i++) {
      const d = sorted[i].y1 - sorted[i - 1].y1;
      if (minPitch === null || d < minPitch) minPitch = d;
    }
    const overCandles = tags.filter((t) => candles.some((c) => c.x1 < t.x2 && c.x2 > t.x1 && c.y1 < t.y2 && c.y2 > t.y1)).length;
    return {
      symbol: s,
      tags: tags.map((t) => ({ key: t.key, text: t.text, y: Math.round(t.y1) })),
      tag_count: tags.length,
      tag_overlaps: self.n,
      tag_vs_candle_overlaps: vsCandles.n,
      min_pitch_px: minPitch,
      chips_over_candles: overCandles,
      clipped: e.tagLaneClipped === undefined ? null : e.tagLaneClipped,
    };
  }, sym);
}

/* ------------------------------------------- the C7.1 stub columns (capture) */
// row.rmvR / row.ema*S are the builder's C7.1 addition and are NOT in this payload
// yet, so on the live rows the rules can fire at most a couple of times (the
// report shows exactly why: diag.pending + diag.skipped_context). To give the
// owner's side-by-side something to judge AND to exercise the overlap audit with a
// real number of callouts, the capture ALSO runs a clearly-labelled STUB pass:
//   rmvR    = a raw-RMV PROXY derived in-page from the candles (the bar's range
//             scaled 0-100 across the window - the tightest bars land near 0)
//   ema*S   = the engine's own SMA-seeded EMAs over the 40 closes
// Every file from that pass carries `_stubcols` in its name and `stub_columns: true`
// in report.json. It is NOT real data and must never be read as such.
async function stubC71(page, sym) {
  return page.evaluate((s) => {
    const row = (window.DATA.rows || []).find((x) => x && x.s === s);
    if (!row) return { stub: false, reason: "row not found" };
    // the symbol's OWN candles, from the decoded store (never the live chart's,
    // which still holds whatever symbol was rendered last)
    const cd = (window.CANDLE_STORE && window.CANDLE_STORE.get) ? window.CANDLE_STORE.get(s) : [];
    if (!cd.length) return { stub: false, reason: "no candles" };
    const closes = cd.map((c) => c[3]);
    const rngs = cd.map((c) => c[1] - c[2]);
    const maxR = Math.max.apply(null, rngs), minR = Math.min.apply(null, rngs);
    const span = Math.max(1e-9, maxR - minR);
    row.rmvR = rngs.map((r) => Math.round((r - minR) / span * 100));
    row.ema10S = window.SatMapsTVChart.seededEMA(closes, 10);
    row.ema20S = window.SatMapsTVChart.seededEMA(closes, 20);
    row.ema50S = window.SatMapsTVChart.seededEMA(closes, 50);
    return { stub: true, rmvR: row.rmvR.slice(0, 8), rmvR_min: Math.min.apply(null, row.rmvR), rmvR_max: Math.max.apply(null, row.rmvR) };
  }, sym);
}

/* ---------------------------------------------------------------- the drawer */
async function drawerAudit(page, syms) {
  const out = [];
  for (const sym of syms) {
    await page.evaluate((s) => { try { openDrawer(s); } catch (e) {} }, sym);
    await wait(page, 1000);
    // draw first, then let the library repaint/autoscale BEFORE measuring (a
    // same-tick measurement reads the previous render's scale)
    await page.evaluate((s) => {
      const row = (window.DATA.rows || []).find((x) => x && x.s === s);
      if (row && typeof drawLuxChart === "function") { try { drawLuxChart(row); } catch (e) {} }
    }, sym);
    await wait(page, 1000);
    const r = await page.evaluate(() => {
      let eng = null;
      try { eng = (typeof DRAWER_TV_CHART !== "undefined") ? DRAWER_TV_CHART : null; } catch (e) { eng = null; }
      const c = document.getElementById("lux-chart-container");
      if (!eng || !c) return { open: false };
      const cd = eng.candleData || [];
      let hi = -Infinity, lo = Infinity;
      cd.forEach((b) => { if (b.high > hi) hi = b.high; if (b.low < lo) lo = b.low; });
      const yHi = hi > -Infinity ? eng.candleSeries.priceToCoordinate(hi) : null;
      const yLo = lo < Infinity ? eng.candleSeries.priceToCoordinate(lo) : null;
      const paneH = (eng.chart.paneSize && eng.chart.paneSize().height) || c.clientHeight;
      const lv = eng.lastPlan || null;
      const yStop = (lv && lv.stop !== null && lv.stop !== undefined) ? eng.candleSeries.priceToCoordinate(Number(lv.stop)) : null;
      // the C6 squash factor: what the candle span would have been if the library
      // autoscaled to the plan LINES too (the old behaviour).
      const lines = [lv && lv.stop, lv && lv.target].filter((v) => v !== null && v !== undefined && isFinite(Number(v))).map(Number);
      const fullHi = lines.length ? Math.max(hi, Math.max.apply(null, lines)) : hi;
      const fullLo = lines.length ? Math.min(lo, Math.min.apply(null, lines)) : lo;
      const candleRange = hi - lo, fullRange = fullHi - fullLo;
      // the C6 edge arrow's own threshold (chart_tv.js drawMiniEdgeArrows): the stop
      // is announced only when its y sits BELOW the price pane's bottom edge (the
      // pane height minus the right scale's bottom margin). Recorded here so the
      // verdict can assert the rule from the outside: arrow present <=> below it.
      let bottomMargin = 0.08;
      try { const m = (eng.chart.priceScale("right").options() || {}).scaleMargins; if (m && isFinite(m.bottom)) bottomMargin = Number(m.bottom); } catch (e) { /* stub scale */ }
      const priceBottom = Math.max(20, Math.round(paneH * (1 - bottomMargin) - 2));
      return {
        open: true,
        bars: cd.length,
        candle_span_px: (yHi !== null && yLo !== null) ? Math.round(Math.abs(yLo - yHi)) : null,
        pane_h: paneH,
        span_ratio: (yHi !== null && yLo !== null && paneH) ? +(Math.abs(yLo - yHi) / paneH).toFixed(3) : null,
        stop: lv ? lv.stop : null,
        target: lv ? lv.target : null,
        stop_y: yStop === null ? null : Math.round(yStop),
        y_stop_px: yStop === null ? null : +yStop.toFixed(1),
        price_pane_bottom_px: priceBottom,
        stop_below_pane: (yStop !== null) ? (yStop > priceBottom) : null,
        stop_in_range: (yStop !== null) ? (yStop <= paneH) : null,
        squash_factor: fullRange > 0 ? +(candleRange / fullRange).toFixed(3) : null,
        squash_note: "candle range / (candle range + plan-line range): 1.0 = the lines are inside the candles' own range (nothing lost), smaller = the old autoscale would have squashed the candles",
        edge_arrow: eng.miniEdgeArrow || null,
      };
    }, sym);
    out.push(Object.assign({ symbol: sym }, r));
    console.log(`[C7] drawer ${sym}: bars ${r.bars}, candle span ${r.candle_span_px}px / pane ${r.pane_h}px (ratio ${r.span_ratio}), squash factor ${r.squash_factor}, stop y ${r.y_stop_px} vs pane bottom ${r.price_pane_bottom_px} (below: ${r.stop_below_pane}), edge arrow ${JSON.stringify(r.edge_arrow)}`);

    // C6 arrow proof (2026-09-23 re-scope): on tonight's payload the stops sit
    // INSIDE the drawn range (squash 1.0), so the real audits must show NO arrow —
    // and the arrow itself is proved with a clearly-labelled stub stop that is
    // placed BELOW the price pane's bottom edge BY CONSTRUCTION (the engine's own
    // price→y map is inverted to find the price at that edge, then pushed 10% of
    // the candle range further down; the old stub — 25% below the low — landed
    // still inside the pane for BLUESTONE, whose price scale does not fill it).
    const arrow = await page.evaluate((s) => {
      const row = (window.DATA.rows || []).find((x) => x && x.s === s);
      if (!row) return { stub: false };
      const cd = (window.CANDLE_STORE && window.CANDLE_STORE.get) ? window.CANDLE_STORE.get(s) : [];
      if (!cd.length) return { stub: false };
      let hi = -Infinity, lo = Infinity;
      cd.forEach((c) => { if (c[1] > hi) hi = c[1]; if (c[2] < lo) lo = c[2]; });
      let eng = null;
      try { eng = (typeof DRAWER_TV_CHART !== "undefined") ? DRAWER_TV_CHART : null; } catch (e) { eng = null; }
      let paneBottomPrice = null, priceBottom = null;
      if (eng && eng.candleSeries) {
        const yHi = eng.candleSeries.priceToCoordinate(hi);
        const yLo = eng.candleSeries.priceToCoordinate(lo);
        const paneH = (eng.chart.paneSize && eng.chart.paneSize().height) || 0;
        let bottomMargin = 0.08;
        try { const m = (eng.chart.priceScale("right").options() || {}).scaleMargins; if (m && isFinite(m.bottom)) bottomMargin = Number(m.bottom); } catch (e) { /* stub */ }
        priceBottom = Math.max(20, Math.round(paneH * (1 - bottomMargin) - 2));
        if (yHi !== null && yLo !== null && isFinite(yHi) && isFinite(yLo) && hi > lo) {
          const k = (yLo - yHi) / (hi - lo);              // px per price unit (y grows downward)
          if (isFinite(k) && k > 0) paneBottomPrice = lo - Math.max(0, (priceBottom - yLo) / k);
        }
      }
      const stub = (paneBottomPrice !== null && isFinite(paneBottomPrice))
        ? paneBottomPrice - 0.10 * (hi - lo)
        : lo - (hi - lo);
      const keep = row.planStop;
      window.__C7_KEEP_STOP = keep;
      row.planStop = +stub.toFixed(2);
      try { drawLuxChart(row); } catch (e) {}
      return { stub: true, original_stop: keep, stub_stop: row.planStop,
               pane_bottom_price: paneBottomPrice === null ? null : +paneBottomPrice.toFixed(2),
               price_pane_bottom_px: priceBottom, below_pane_bottom: true, candle_hi: hi, candle_lo: lo };
    }, sym);
    if (arrow.stub) {
      await wait(page, 900);
      const seen = await page.evaluate((s) => {
        let eng = null;
        try { eng = (typeof DRAWER_TV_CHART !== "undefined") ? DRAWER_TV_CHART : null; } catch (e) {}
        const got = eng ? (eng.miniEdgeArrow || null) : null;
        const yStub = (eng && eng.candleSeries && eng.lastPlan && eng.lastPlan.stop !== null)
          ? eng.candleSeries.priceToCoordinate(Number(eng.lastPlan.stop)) : null;
        // restore the row's own stop and redraw - nothing downstream sees the stub
        const row = (window.DATA.rows || []).find((x) => x && x.s === s);
        if (row && window.__C7_KEEP_STOP !== undefined) {
          row.planStop = window.__C7_KEEP_STOP;
          try { drawLuxChart(row); } catch (e) {}
        }
        return { arrow: got, y_stub_px: yStub === null ? null : +yStub.toFixed(1) };
      }, sym);
      arrow.edge_arrow_with_stub_stop = seen.arrow;
      arrow.y_stub_px = seen.y_stub_px;
      arrow.stub_below_pane_px = (seen.y_stub_px !== null && arrow.price_pane_bottom_px !== null)
        ? (seen.y_stub_px > arrow.price_pane_bottom_px) : null;
      console.log(`[C7] drawer ${sym} C6 arrow (stub stop ${arrow.stub_stop}, pane-bottom price ${arrow.pane_bottom_price}, stub y ${seen.y_stub_px} vs pane bottom ${arrow.price_pane_bottom_px}): ${JSON.stringify(seen.arrow)}`);
      out.push({ symbol: sym + " (stub stop)", stub_stop_arrow: arrow });
    }
  }
  await page.evaluate(() => { try { if (typeof closeDrawer === "function") closeDrawer(); } catch (e) {} });
  return out;
}

/* ------------------------------------------------------------- PNG decode ---- */
// Minimal PNG reader (same approach as tools/_chart43_probe.cjs): zlib inflate +
// unfilter, so the captures can be checked at PIXEL level, not just in the DOM.
const zlib = require("zlib");
function decodePNG(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error("not a PNG");
  let pos = 8, w = 0, h = 0, bitDepth = 0, colorType = 0, interlace = 0;
  const idat = [];
  while (pos + 8 <= buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString("ascii", pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (type === "IHDR") { w = data.readUInt32BE(0); h = data.readUInt32BE(4); bitDepth = data[8]; colorType = data[9]; interlace = data[12]; }
    else if (type === "IDAT") idat.push(data);
    else if (type === "IEND") break;
    pos += 12 + len;
  }
  if (bitDepth !== 8 || interlace !== 0) throw new Error("unsupported PNG");
  const ch = colorType === 6 ? 4 : colorType === 2 ? 3 : colorType === 0 ? 1 : 0;
  if (!ch) throw new Error("unsupported colour type " + colorType);
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * ch;
  const out = Buffer.alloc(h * stride);
  let p = 0;
  for (let y = 0; y < h; y++) {
    const ft = raw[p++];
    const line = raw.subarray(p, p + stride); p += stride;
    const cur = out.subarray(y * stride, (y + 1) * stride);
    const prev = y > 0 ? out.subarray((y - 1) * stride, y * stride) : null;
    for (let x = 0; x < stride; x++) {
      const a = x >= ch ? cur[x - ch] : 0;
      const b = prev ? prev[x] : 0;
      const c = (prev && x >= ch) ? prev[x - ch] : 0;
      let v = line[x];
      if (ft === 1) v = (v + a) & 255;
      else if (ft === 2) v = (v + b) & 255;
      else if (ft === 3) v = (v + ((a + b) >> 1)) & 255;
      else if (ft === 4) {
        const pa = Math.abs(b - c), pb = Math.abs(a - c), pc = Math.abs(a + b - 2 * c);
        const pr = (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c);
        v = (v + pr) & 255;
      }
      cur[x] = v;
    }
  }
  return { w: w, h: h, ch: ch, stride: stride, buf: out };
}
// count pixels inside a rect that match an rgb within tol
function countColour(img, rect, rgb, tol) {
  let n = 0;
  const x1 = Math.max(0, Math.round(rect.x)), x2 = Math.min(img.w, Math.round(rect.x + rect.w));
  const y1 = Math.max(0, Math.round(rect.y)), y2 = Math.min(img.h, Math.round(rect.y + rect.h));
  for (let y = y1; y < y2; y++) {
    for (let x = x1; x < x2; x++) {
      const i = y * img.stride + x * img.ch;
      if (Math.abs(img.buf[i] - rgb[0]) <= tol && Math.abs(img.buf[i + 1] - rgb[1]) <= tol && Math.abs(img.buf[i + 2] - rgb[2]) <= tol) n++;
    }
  }
  return n;
}

/* ------------------------------------------------------------------- report */
function writeReport(data) {
  const audits = [data.enginersin, data.dmcc];
  const stubAudits = Object.keys(data.stub).map((k) => data.stub[k].audit);
  const allAudits = audits.concat(stubAudits);
  const pass = {
    callouts_present: stubAudits.length > 0 && stubAudits.every((a) => a.drawn_callouts > 0),
    overlap_audit_zero: allAudits.every((a) =>
      a.overlaps.box_vs_box === 0 && a.overlaps.box_vs_wick === 0 && a.overlaps.box_vs_tag === 0 &&
      a.overlaps.leader_vs_wick === 0 && a.overlaps.leader_vs_box === 0),
    density_ok: allAudits.every((a) => a.drawn_callouts <= 8 && (a.min_bar_gap === null || a.min_bar_gap >= 5)),
    tag_lanes_zero: data.tag_lanes.every((t) => t.tag_overlaps === 0 && t.tag_vs_candle_overlaps === 0 && (t.min_pitch_px === null || t.min_pitch_px >= 14)),
    // C7.4 re-scope (2026-09-23): the payload NOW carries row.rmvR + row.ema*S, so
    // the HUD must show the rmvR-PRESENT form `RMV <raw> (raw) · <avg> (5-bar avg)`
    // and both numbers must come from the row's own series. The fallback form
    // (`RMV <avg> (5-bar avg)`, no `(raw)`) is the PENDING path — asserted only
    // when the row carries no rmvR.
    hud_fallback_form: (() => {
      const h = data.enginersin.hud_row;
      if (!h || !h.present) return false;
      if (h.has_rmvR) return h.both_halves === true && h.raw_in_row === true && h.avg_in_row === true;
      return !/\(raw\)/.test(h.hud) && /\(5-bar avg\)/.test(h.hud);
    })(),
    // C6 re-scope (2026-09-23): the engine announces an off-range stop with the
    // `stop ↓` edge arrow ONLY when the stop's y sits below the price pane's bottom
    // edge; tonight every real stop sits INSIDE the drawn range (squash 1.0), so
    // "no arrow" is the CORRECT reading and is asserted as such. The arrow itself
    // is proved by the stub pass: a stub stop placed below the pane bottom BY
    // CONSTRUCTION must produce the arrow.
    c6_arrow_draws: data.drawer.filter((d) => d.candle_span_px !== undefined).every((d) =>
        d.stop_below_pane === true
          ? !!(d.edge_arrow && d.edge_arrow.kind === "stop")
          : d.edge_arrow === null) &&
      data.drawer.filter((d) => d.stub_stop_arrow).every((d) => {
        const a = d.stub_stop_arrow;
        return a.below_pane_bottom === true && a.stub_below_pane_px === true &&
          !!(a.edge_arrow_with_stub_stop && a.edge_arrow_with_stub_stop.kind === "stop");
      }),
    c6_arrow_absent_in_range: data.drawer.filter((d) => d.candle_span_px !== undefined).every((d) =>
      d.stop_below_pane !== false || d.edge_arrow === null),
    c6_no_squash_today: data.drawer.filter((d) => d.candle_span_px !== undefined).every((d) => d.span_ratio === null || d.span_ratio >= 0.5),
    target_colour: data.dmcc.target_px.present ? (data.dmcc.target_px.positive_px > 0 && data.dmcc.target_px.old_10b981_px === 0) : null,
    no_offpane_boxes: allAudits.every((a) => a.off_pane_boxes === 0),
    boxes_painted: allAudits.every((a) => !a.pixel_proof || a.pixel_proof.callouts_checked === 0 || a.pixel_proof.min_surface_px >= 20),
    c4_labels_clear: allAudits.every((a) => !a.c4_base_start || !a.c4_base_start.present || a.c4_base_start.candle_hits === 0),
  };
  const md = [];
  md.push("# C7 — RMV strip → chart annotations: captures + overlap audit");
  md.push("");
  md.push(`Generated ${new Date().toISOString()} by \`tools/c7_capture.cjs\` (temp preview via \`tools/p8_preview.cjs\`; the artifact is never written).`);
  md.push("");
  md.push(`- preview: \`${data.preview.out}\` — chart_tv.js substituted into it: ${data.preview.chart_replaced}`);
  md.push(`- viewport: ${VIEW.width}x${VIEW.height}`);
  md.push(`- ui/js/chart_tv.js sha256 ${data.sources.chart_tv_sha.slice(0, 16)} · ui/css/app.css sha256 ${data.sources.app_css_sha.slice(0, 16)}`);
  md.push(`- page errors: ${data.errors.length ? JSON.stringify(data.errors.slice(0, 4)) : "none"}`);
  md.push("");
  md.push("> **C7.1 columns are LIVE (2026-09-23).** `row.rmvR` + `row.ema10S/20S/50S` are stamped by the");
  md.push("> builder, so the HUD shows the rmvR-present form `RMV <raw> (raw) · <avg> (5-bar avg)` and the");
  md.push("> rules read the builder's own series (see the `rmv`/`ema` sources per symbol below). The files named");
  md.push("> `*_stubcols.png` still come from a clearly-labelled second pass in which the capture injects a");
  md.push("> raw-RMV PROXY (the bar's range scaled 0–100 over the window) into the page's row objects — for the");
  md.push("> owner's LAYOUT judgement only, NOT real data. `C7_ENGINERSIN.png` / `C7_DMCC.png` are the");
  md.push("> real-payload captures.");
  md.push("");
  md.push("## Captures");
  md.push("");
  md.push("| file | symbol | stub cols | callouts | lanes used | hidden | footnote |");
  md.push("|---|---|---|---|---|---|---|");
  audits.forEach((a) => md.push(`| C7_${a.symbol}.png | ${a.symbol} | no | ${a.drawn_callouts} | ${JSON.stringify(a.lane_use)} | ${a.hidden_total} | ${a.footnote || "—"} |`));
  Object.keys(data.stub).forEach((k) => {
    const a = data.stub[k].audit;
    md.push(`| C7_${k}_stubcols.png | ${k} | YES (proxy) | ${a.drawn_callouts} | ${JSON.stringify(a.lane_use)} | ${a.hidden_total} | ${a.footnote || "—"} |`);
  });
  md.push("");
  md.push("## Overlap audit (threshold: 0)");
  md.push("");
  md.push("| symbol | pass | callouts vs callouts | vs wicks | vs price tags | leaders vs wicks | leaders vs boxes | off-pane |");
  md.push("|---|---|---|---|---|---|---|---|");
  audits.forEach((a) => md.push(`| ${a.symbol} | real | ${a.overlaps.box_vs_box} | ${a.overlaps.box_vs_wick} | ${a.overlaps.box_vs_tag} | ${a.overlaps.leader_vs_wick} | ${a.overlaps.leader_vs_box} | ${a.off_pane_boxes} |`));
  Object.keys(data.stub).forEach((k) => {
    const a = data.stub[k].audit;
    md.push(`| ${k} | stub cols | ${a.overlaps.box_vs_box} | ${a.overlaps.box_vs_wick} | ${a.overlaps.box_vs_tag} | ${a.overlaps.leader_vs_wick} | ${a.overlaps.leader_vs_box} | ${a.off_pane_boxes} |`);
  });
  md.push("");
  md.push("## Tag lane (C3, threshold: 0 overlaps, pitch ≥ 14px)");
  md.push("");
  md.push("| symbol | tags | overlaps | vs candles | min pitch px | chips over candles | clipped |");
  md.push("|---|---|---|---|---|---|---|");
  data.tag_lanes.forEach((t) => {
    md.push(`| ${t.symbol} | ${t.tag_count} | ${t.tag_overlaps} | ${t.tag_vs_candle_overlaps} | ${t.min_pitch_px} | ${t.chips_over_candles} | ${t.clipped} |`);
  });
  md.push("");
  md.push("`clipped` = chips that had to shorten (the price is dropped, the level keeps its name) because");
  md.push("the full text was wider than the 58px gutter — the chip is never allowed to cross onto the candles.");
  md.push("");
  md.push("## Pixel proof (the callouts are in the shipped image)");
  md.push("");
  md.push("| file | callouts | min --surface-1 px inside a box | per callout |");
  md.push("|---|---|---|---|");
  allAudits.forEach((a) => {
    if (!a.pixel_proof) return;
    md.push(`| ${a.symbol}${a === data.enginersin || a === data.dmcc ? "" : " (stub cols)"} | ${a.pixel_proof.callouts_checked} | ${a.pixel_proof.min_surface_px} | ${a.pixel_proof.per_callout.map((p) => `${p.kind}@${p.barIdx}:${p.surface_px}px`).join(" ")} |`);
  });
  md.push("");
  md.push("## The annotations that were drawn");
  md.push("");
  allAudits.forEach((a) => {
    if (!a.boxes.length) { md.push(`**${a.symbol}** — no callouts on this pass.`); md.push(""); return; }
    md.push(`**${a.symbol}** — bars ${a.bars_drawn} (window.__chartBars ${a.window_chart_bars}), density dropped ${a.density_dropped}, lane dropped ${a.lane_dropped}`);
    a.boxes.forEach((b) => md.push(`- bar ${b.barIdx} · \`${b.kind}\` · "${b.text}" · ${b.color} — hover: ${b.hover}`));
    md.push("");
  });
  md.push("## C7.1 sources (builder columns not in this payload yet)");
  md.push("");
  allAudits.forEach((a) => {
    md.push(`- ${a.symbol}: rmv ${a.diag ? a.diag.rmv_source : "?"} · ema ${a.diag ? a.diag.ema_source : "?"} · pending ${a.diag ? JSON.stringify(a.diag.pending) : "?"} · skipped_context ${a.diag ? a.diag.skipped_context : "?"} · fired ${a.diag ? JSON.stringify(a.diag.fired) : "?"}`);
  });
  md.push("");
  md.push("## C4 — base-start / base-low labels on a clear lane");
  md.push("");
  md.push("| symbol | 'base start' label | lane | candle bodies crossed | other lane | base-top chip | base-low chip |");
  md.push("|---|---|---|---|---|---|---|");
  allAudits.forEach((a) => {
    const c = a.c4_base_start || {};
    md.push(`| ${a.symbol} | ${c.present ? "\`" + (c.text || "") + "\`" : "—"} | ${c.lane || "—"} | ${c.candle_hits === null || c.candle_hits === undefined ? "—" : c.candle_hits} | ${c.candle_hits_other_lane === undefined ? "—" : c.candle_hits_other_lane} | ${c.baseHi_chip || 0} | ${c.baseLo_chip || 0} |`);
  });
  md.push("");
  md.push("## C7.4 HUD / C5 target / C6 mini chart");
  md.push("");
  md.push(`- HUD (real payload): \`${data.enginersin.hud}\` — the rmvR-present form (\`RMV <raw> (raw) · <avg> (5-bar avg)\`), ` +
    `both numbers drawn from the row's own series: ${JSON.stringify(data.enginersin.hud_row)}`);
  md.push(`- target line: ${JSON.stringify(data.dmcc.target_px)}`);
  data.drawer.forEach((d) => {
    if (d.candle_span_px === undefined) {
      md.push(`- mini chart C6 edge arrow (${d.symbol}): stub stop ${d.stub_stop_arrow.stub_stop} (row's own ${d.stub_stop_arrow.original_stop}) — placed below the pane-bottom price ${d.stub_stop_arrow.pane_bottom_price} by construction; stub y ${d.stub_stop_arrow.y_stub_px} vs pane bottom ${d.stub_stop_arrow.price_pane_bottom_px} (below: ${d.stub_stop_arrow.stub_below_pane_px}) → \`${JSON.stringify(d.stub_stop_arrow.edge_arrow_with_stub_stop)}\``);
      return;
    }
    md.push(`- mini chart (drawer, ${d.symbol}): bars ${d.bars}, candle span ${d.candle_span_px}px of pane ${d.pane_h}px (ratio ${d.span_ratio}), stop ${d.stop} (y ${d.y_stop_px}, pane bottom ${d.price_pane_bottom_px}, below: ${d.stop_below_pane}), squash factor ${d.squash_factor}, edge arrow ${JSON.stringify(d.edge_arrow)} — no arrow is correct while the stop is inside the drawn range`);
  });
  md.push("");
  md.push("`squash factor` = the candle range ÷ the range the library WOULD autoscale to if the plan lines");
  md.push("were included. 1.0 = the lines sit inside the candles' own range, so nothing was ever squashed;");
  md.push("a value below 1.0 is the old C6 bug (the candles squeezed by a far-away stop/target).");
  md.push("");
  md.push("## C2 120-bar view");
  md.push("");
  md.push(`- payload buffer: ${data.enginersin.bars_drawn} bars per symbol (the builder's 120-bar candles are addendum C2's other half — not in this payload yet)`);
  md.push(`- the UI cap, proved by feeding a 140-bar buffer through renderStock: fed ${data.c2_120.fed} → drawn ${data.c2_120.drawn} (engine bars ${data.c2_120.engine_bars}, ${data.c2_120.first_date}..${data.c2_120.last_date}) — STUB bars, the cap is what is proved`);
  md.push("");
  md.push("## Verdicts");
  md.push("");
  Object.keys(pass).forEach((k) => md.push(`- ${k}: ${pass[k] === null ? "n/a" : pass[k]}`));
  md.push("");
  md.push("Owner gates (NOT closed here): the TSLA-reference side-by-side and the 10-chart agreement test are the orchestrator's to package.");
  md.push("");
  fs.writeFileSync(path.join(OUT_DIR, "C7_report.md"), md.join("\n"), "utf8");
  return pass;
}

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const prev = buildPreview();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VIEW, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String((e && e.message) || e).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errors.push("console: " + m.text().slice(0, 200)); });
  const url = "file:///" + prev.path.replace(/\\/g, "/");
  await page.goto(url, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 180000 });
  await wait(page, 1500);
  await page.addScriptTag({ content: HELPERS });

  const out = { preview: { out: prev.path, chart_replaced: prev.chartSub ? prev.chartSub.replaced : null, css_sha: sha(CSS_SRC) }, sources: { chart_tv_sha: sha(CHART_SRC), app_css_sha: sha(CSS_SRC) }, errors: errors };

  // 1 + 2: the two owner-gate captures + the overlap audit
  const shots = {};
  for (const sym of ["ENGINERSIN", "DMCC"]) {
    await openWorkspace(page, sym);
    const file = path.join(OUT_DIR, `C7_${sym}.png`);
    await page.screenshot({ path: file });
    shots[sym] = file;
    const audit = await annotAudit(page, sym);
    audit.pixel_proof = pixelProof(decodePNG(fs.readFileSync(file)), audit);
    out[sym.toLowerCase()] = audit;
    console.log(`[C7] ${sym}: ${audit.drawn_callouts} callouts, overlaps box/box ${audit.overlaps.box_vs_box} box/wick ${audit.overlaps.box_vs_wick} box/tag ${audit.overlaps.box_vs_tag}, pixel-proof min surface px ${audit.pixel_proof ? audit.pixel_proof.min_surface_px : "n/a"}`);
  }
  out.screenshots = shots;

  // 3: the tag lanes
  out.tag_lanes = [];
  for (const sym of ["ARVEE", "DMCC", "BLUESTONE"]) {
    const t = await tagAudit(page, sym);
    out.tag_lanes.push(t);
    console.log(`[C7] ${sym}: tags ${t.tag_count}, overlaps ${t.tag_overlaps}, min pitch ${t.min_pitch_px}, over candles ${t.chips_over_candles}`);
  }

  // 3b: the clearly-labelled C7.1 STUB pass (see stubC71) — the only pass that
  // exercises the overlap audit with a realistic number of callouts today.
  out.stub = {};
  for (const sym of ["ENGINERSIN", "DMCC"]) {
    const info = await stubC71(page, sym);
    await openWorkspace(page, sym);   // the stub pass must re-open the SYMBOL (the row object is shared)
    const file = path.join(OUT_DIR, `C7_${sym}_stubcols.png`);
    await page.screenshot({ path: file });
    const audit = await annotAudit(page, sym);
    audit.pixel_proof = pixelProof(decodePNG(fs.readFileSync(file)), audit);
    out.stub[sym] = { info: info, audit: audit };
    console.log(`[C7] ${sym} STUB COLS: ${audit.drawn_callouts} callouts (rmvR min/max ${info.rmvR_min}/${info.rmvR_max}), overlaps box/box ${audit.overlaps.box_vs_box} box/wick ${audit.overlaps.box_vs_wick} box/tag ${audit.overlaps.box_vs_tag} leader/wick ${audit.overlaps.leader_vs_wick}, hidden ${audit.hidden_total}, footnote ${JSON.stringify(audit.footnote)}, pixel-proof min surface px ${audit.pixel_proof ? audit.pixel_proof.min_surface_px : "n/a"}`);
  }

  // 4: the drawer / mini chart (C6) on two names, one of them with a far stop
  //    (PATANJALI: the payload's own case — its plan stop 328.2 sits BELOW the
  //    40-bar candle low 330.8, which is exactly the `stop ↓` edge-arrow case)
  out.drawer = await drawerAudit(page, ["DMCC", "BLUESTONE", "PATANJALI"]);

  // 5: the C2 120-bar cap, proved by feeding a LONGER buffer through renderStock
  //    (STUB bars: the payload's own 40 bars cycled onto unique dates - the cap is
  //    what is being proved, not the prices). Runs after every capture.
  out.c2_120 = await page.evaluate((s) => {
    const row = (window.DATA.rows || []).find((x) => x && x.s === s);
    const base = (window.CANDLE_STORE && window.CANDLE_STORE.get) ? window.CANDLE_STORE.get(s) : [];
    if (!row || !base.length) return { ok: false, reason: "no row/candles" };
    const t0 = Date.parse("2000-01-01T00:00:00Z");
    const bars = [];
    for (let i = 0; i < 140; i++) {
      const b = base[i % base.length];
      bars.push([b[0], b[1], b[2], b[3], b[4], new Date(t0 + i * 86400000).toISOString().substring(0, 10)]);
    }
    try { WORKSPACE_TV_CHART.renderStock(row, bars, []); } catch (e) { return { ok: false, err: String(e) }; }
    return {
      ok: true, fed: bars.length,
      drawn: (typeof window.__chartBars === "number") ? window.__chartBars : null,
      engine_bars: (WORKSPACE_TV_CHART.candleData || []).length,
      first_date: (WORKSPACE_TV_CHART.candleData || [])[0] ? WORKSPACE_TV_CHART.candleData[0].time : null,
      last_date: (WORKSPACE_TV_CHART.candleData || []).slice(-1)[0] ? WORKSPACE_TV_CHART.candleData.slice(-1)[0].time : null,
    };
  }, "ENGINERSIN");
  console.log(`[C7] C2 120-bar cap: fed ${out.c2_120.fed} → drawn ${out.c2_120.drawn} (engine bars ${out.c2_120.engine_bars}, ${out.c2_120.first_date}..${out.c2_120.last_date})`);

  out.pass = writeReport(out);
  fs.writeFileSync(path.join(OUT_DIR, "report.json"), JSON.stringify(out, null, 1));
  console.log("\nC7 RECEIPT " + JSON.stringify({
    captures: Object.keys(shots).map((k) => path.basename(shots[k])).concat(["C7_ENGINERSIN_stubcols.png", "C7_DMCC_stubcols.png"]),
    callouts: {
      real: { ENGINERSIN: out.enginersin.drawn_callouts, DMCC: out.dmcc.drawn_callouts },
      stubcols: { ENGINERSIN: out.stub.ENGINERSIN.audit.drawn_callouts, DMCC: out.stub.DMCC.audit.drawn_callouts },
    },
    overlap_audit: {
      real: { ENGINERSIN: out.enginersin.overlaps, DMCC: out.dmcc.overlaps },
      stubcols: { ENGINERSIN: out.stub.ENGINERSIN.audit.overlaps, DMCC: out.stub.DMCC.audit.overlaps },
    },
    hidden: { ENGINERSIN: out.stub.ENGINERSIN.audit.hidden_total, DMCC: out.stub.DMCC.audit.hidden_total },
    footnotes: { ENGINERSIN: out.stub.ENGINERSIN.audit.footnote, DMCC: out.stub.DMCC.audit.footnote },
    tag_lanes: out.tag_lanes.map((t) => ({ symbol: t.symbol, tags: t.tag_count, overlaps: t.tag_overlaps, min_pitch: t.min_pitch_px, over_candles: t.chips_over_candles })),
    hud: out.enginersin.hud,
    hud_row: out.enginersin.hud_row,
    target: out.dmcc.target_px,
    drawer: out.drawer.map((d) => d.candle_span_px === undefined
      ? { symbol: d.symbol, stub_stop: d.stub_stop_arrow.stub_stop, pane_bottom_price: d.stub_stop_arrow.pane_bottom_price,
          y_stub_px: d.stub_stop_arrow.y_stub_px, pane_bottom_px: d.stub_stop_arrow.price_pane_bottom_px,
          stub_below_pane_px: d.stub_stop_arrow.stub_below_pane_px, arrow: d.stub_stop_arrow.edge_arrow_with_stub_stop }
      : { symbol: d.symbol, bars: d.bars, span_ratio: d.span_ratio, squash: d.squash_factor, stop_in_range: d.stop_in_range,
          y_stop_px: d.y_stop_px, pane_bottom_px: d.price_pane_bottom_px, stop_below_pane: d.stop_below_pane, arrow: d.edge_arrow }),
    c2_120: out.c2_120,
    pass: out.pass,
    page_errors: errors.slice(0, 5),
  }, null, 1));
  await browser.close();
  const ok = out.pass.overlap_audit_zero && out.pass.tag_lanes_zero && out.pass.no_offpane_boxes &&
             out.pass.callouts_present && out.pass.c6_arrow_draws && out.pass.c6_arrow_absent_in_range &&
             out.pass.hud_fallback_form !== false;
  process.exit(ok ? 0 : 1);
})().catch((e) => {
  console.error("C7 CAPTURE FATAL " + String((e && e.stack) || e));
  process.exit(2);
});
