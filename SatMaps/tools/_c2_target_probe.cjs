#!/usr/bin/env node
/* tools/_c2_target_probe.cjs — C2 (P3-41) the target line: measure + verify.
 *
 * Task P3-41 (plan 3) / design DESIGN_UPLIFT_V1_2026-09-23.md C2:
 *   a dashed `--positive` price line + a `2.3R` tag, drawn when `target` is
 *   non-null; absent when target is null.
 *   Verify: pixel-sample `--positive` (#3fbf7f) pixels along the target's y ->
 *   count > 0; absent when target null.
 *
 * Modes:
 *   node tools/_c2_target_probe.cjs --shipped     (default) the artifact's OWN
 *        bytes, no injection - the gate on what the owner opens.
 *   node tools/_c2_target_probe.cjs --inject      the artifact + the CURRENT
 *        ui/js/chart_tv.js + ui/css/app.css (pre-build check).
 *
 * Checks, every one measured on the shipped page (nothing is trusted from a
 * fixture file):
 *   1. fixture scan  - window.computeLevels() over every active row (the same
 *        global the chart itself calls) -> how many rows carry a plan, how many
 *        of those carry a target, how many have none.
 *   2. on-pane pick  - the target's y from candleSeries.priceToCoordinate; the
 *        fixture must sit >= 20px inside the pane or the pixel check would be
 *        vacuous (20MICRONS' target is 31px ABOVE the pane - rejected, next
 *        candidate taken).
 *   3. the line      - pixel scan of the chart's own canvases (canvas
 *        .getImageData) on a +/-3px band at the target's y: count of #3fbf7f
 *        pixels (tolerance +/-12 per channel - #10b981/#34d399/#00e0a4 are
 *        >= 20 away on a channel, so a hit is the token, not a neighbour), the
 *        number of separate x-runs on the hit row (a DASHED line gives many,
 *        a solid line one), and the run's x-span.
 *   4. the tag       - the axis-gutter chips the chart records in
 *        levelTagRects: `target` (+ colour #3fbf7f) and `targetRR` whose text
 *        must be exactly the plan's own `2.1R` / `!0.7R` form.
 *   5. absent        - (a) a DATA fixture: a row with no plan (or a refused
 *        one) draws 0 #3fbf7f pixels anywhere in the plot and no target chips.
 *        (b) a RUNTIME check on the same code path: the row's target fields are
 *        nulled, updatePriceLines() re-derives through computeLevels (the
 *        `no-target` branch) -> 0 pixels, 0 chips; fields restored ->
 *        updatePriceLines() -> pixels back > 0 (so the signal is caused by the
 *        target line, not by green drawn elsewhere).
 *   6. drawer        - openDrawer() + DRAWER_TV_CHART: the same band scan on
 *        the drawer mini chart (its gutter keeps the library's own chip).
 *
 * Output: views/build_checkpoints/C2/{shipped.json|inject.json, *.png}
 * Exit: 0 = all checks pass, 1 = a check failed, 2 = could not run.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const REPO = path.resolve(__dirname, "..");
const ARTIFACT = path.join(REPO, "market_map_2026-09-22.html");
const FILE_URL = "file:///" + ARTIFACT.replace(/\\/g, "/");
const OUT = path.join(REPO, "views", "build_checkpoints", "C2");
const INJECT = process.argv.indexOf("--inject") >= 0;
const TAG = INJECT ? "inject" : "shipped";
const TOL = 12;          // per-channel tolerance around (63,191,127)
const BAND = 3;          // +/- px band around the target's y
const MARGIN = 20;       // the target must sit this far inside the pane
const MAX_TRIES = 14;    // candidate fixtures opened while looking for one

const sha = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex").slice(0, 16);

/* --- injection: replace the artifact's chart_tv.js + app.css with the CURRENT
 * ui/ sources (same substitution the builder performs; pattern from
 * tools/_c1_rail_probe.cjs). ------------------------------------------------- */
function injectCurrent(html) {
  const chart = fs.readFileSync(path.join(REPO, "ui", "js", "chart_tv.js"), "utf8");
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8");
  const norm = (s) => s.replace(/\r\n/g, "\n");
  let out = norm(html);
  const s0 = out.indexOf("<style>");
  const s1 = out.indexOf("</style>", s0);
  if (s0 < 0 || s1 < 0) throw new Error("no <style> block in the artifact");
  out = out.slice(0, s0 + 7) + "\n" + norm(css) + "\n" + out.slice(s1);
  const marker = "class SatMapsTVChart";
  const mi = out.indexOf(marker);
  if (mi < 0) throw new Error("SatMapsTVChart not found in the artifact");
  const openTag = out.lastIndexOf("<script", mi);
  const openEnd = out.indexOf(">", openTag);
  const closeTag = out.indexOf("</script>", mi);
  if (openTag < 0 || closeTag < 0) throw new Error("chart_tv.js script block not found");
  out = out.slice(0, openEnd + 1) + "\n" + norm(chart) + "\n" + out.slice(closeTag);
  return { html: out, injected: { chart_tv_sha: sha(path.join(REPO, "ui", "js", "chart_tv.js")), css_sha: sha(path.join(REPO, "ui", "css", "app.css")) } };
}

/* ---- in-page: fixture scan (uses the SAME global the chart calls) ---------- */
const SCAN_FIXTURES = () => {
  const rows = (typeof allActiveRows === "function") ? allActiveRows() : [];
  const out = { rows: rows.length, withTarget: [], nullTarget: [], noPlan: [] };
  for (const r of rows) {
    let lv = null;
    try { lv = (typeof window.computeLevels === "function") ? window.computeLevels(r) : null; } catch (e) { lv = null; }
    if (!lv || lv.stopBand === "refuse") { out.noPlan.push({ s: r.s, why: !lv ? "no plan" : "refuse" }); continue; }
    const t = (lv.target === null || lv.target === undefined) ? null : Number(lv.target);
    const rr = (lv.rr === null || lv.rr === undefined || !isFinite(Number(lv.rr))) ? null : Number(lv.rr);
    if (t === null) out.nullTarget.push({ s: r.s, pivot: lv.pivot, stop: lv.stop, rr: rr });
    else out.withTarget.push({ s: r.s, target: t, rr: rr });
  }
  out.counts = { withTarget: out.withTarget.length, nullTarget: out.nullTarget.length, noPlan: out.noPlan.length };
  out.withTarget = out.withTarget.slice(0, 20);
  out.nullTarget = out.nullTarget.slice(0, 5);
  out.noPlan = out.noPlan.slice(0, 5);
  return out;
};

/* ---- in-page: pixel scan of every canvas under a root ---------------------
 * yPage = null -> the WHOLE canvas (the "absent" check).
 * yPage = a page-space y -> a BAND of +/- a.band px around it.               */
const PIXEL_SCAN = (a) => {
  const root = document.querySelector(a.root);
  if (!root) return { error: "no root " + a.root, canvases: [], near: 0 };
  const res = { root: a.root, yPage: a.yPage, band: a.band, tol: a.tol, canvases: [], near: 0, exact: 0, runs: 0, best: null };
  for (const c of Array.from(root.querySelectorAll("canvas"))) {
    const b = c.getBoundingClientRect();
    if (b.width < 2 || b.height < 2) continue;
    const rec = { rect: [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)], w: c.width, h: c.height };
    const ctx = (() => { try { return c.getContext("2d"); } catch (e) { return null; } })();
    if (!ctx) { rec.skip = "no 2d ctx"; res.canvases.push(rec); continue; }
    const sy = c.height / b.height;
    let y0 = 0, y1 = c.height;
    if (a.yPage !== null && a.yPage !== undefined) {
      y0 = Math.max(0, Math.floor((a.yPage - b.y - a.band) * sy));
      y1 = Math.min(c.height, Math.ceil((a.yPage - b.y + a.band + 1) * sy));
    }
    const hh = y1 - y0;
    if (hh <= 0) { rec.skip = "band outside canvas"; res.canvases.push(rec); continue; }
    let img;
    try { img = ctx.getImageData(0, y0, c.width, hh).data; } catch (e) { rec.skip = "getImageData: " + e; res.canvases.push(rec); continue; }
    let near = 0, exact = 0, best = null, hitRows = [], rowHits = null, runs = 0;
    for (let p = 0; p < img.length; p += 4) {
      const r = img[p], g = img[p + 1], bl = img[p + 2];
      const d = Math.max(Math.abs(r - 63), Math.abs(g - 191), Math.abs(bl - 127));
      if (best === null || d < best) best = d;
      if (d <= a.tol) {
        near++;
        if (r === 63 && g === 191 && bl === 127) exact++;
        const idx = p / 4;
        const row = y0 + Math.floor(idx / c.width);
        if (hitRows.indexOf(row) < 0 && hitRows.length < 8) hitRows.push(row);
        if (rowHits === null) rowHits = new Map();
        const x = idx % c.width;
        if (!rowHits.has(row)) rowHits.set(row, []);
        rowHits.get(row).push(x);
      }
    }
    // runs: on the row with the most hits, how many separate x-runs? A DASHED
    // line gives many; a solid line gives one.
    if (rowHits) {
      let bestRow = null, bestN = 0;
      for (const [row, xs] of rowHits) if (xs.length > bestN) { bestN = xs.length; bestRow = row; }
      if (bestRow !== null) {
        const xs = rowHits.get(bestRow).sort((x, y) => x - y);
        runs = 1;
        for (let i = 1; i < xs.length; i++) if (xs[i] - xs[i - 1] > 2) runs++;
        rec.bestRow = bestRow; rec.bestRowHits = bestN; rec.bestRowRuns = runs;
        rec.bestRowX0 = xs[0]; rec.bestRowX1 = xs[xs.length - 1];
      }
    }
    res.near += near; res.exact += exact; res.runs = Math.max(res.runs, runs);
    rec.y0 = y0; rec.y1 = y1; rec.near = near; rec.exact = exact; rec.best = best; rec.hitRows = hitRows;
    if (best !== null && (res.best === null || best < res.best)) res.best = best;
    res.canvases.push(rec);
  }
  return res;
};

/* ---- in-page: helpers the checks share ----------------------------------- */
const PAGE_HELPERS = () => {
  // the pane's top in page space: the tallest canvases of the chart are the
  // pane's (the time axis lives inside the overlay canvas, so the min top of
  // the tall canvases IS the pane top - verified against the candle canvas).
  window.__c2Pane = (rootSel) => {
    const root = document.querySelector(rootSel);
    if (!root) return null;
    const cs = Array.from(root.querySelectorAll("canvas"))
      .map((c) => c.getBoundingClientRect())
      .filter((b) => b.height > 100);
    if (!cs.length) return null;
    const top = Math.min.apply(null, cs.map((b) => b.top));
    const h = Math.max.apply(null, cs.map((b) => b.height));
    return { top: top, h: h, left: Math.min.apply(null, cs.map((b) => b.x)), w: Math.max.apply(null, cs.map((b) => b.width)) };
  };
  window.__c2Y = (chart, price) => {
    if (price === null || price === undefined || !isFinite(Number(price))) return null;
    try {
      const y = chart.candleSeries.priceToCoordinate(Number(price));
      return (y === null || y === undefined || !isFinite(y)) ? null : y;
    } catch (e) { return null; }
  };
};

/* ---- in-page: light pick probe (no pixels) ------------------------------- */
const C2_PICK = (a) => {
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  const out = { sym: a.sym };
  if (!ch || !ch.candleSeries) { out.err = "no chart"; return out; }
  const lv = ch.lastPlan;
  out.plan = lv ? { target: lv.target, rr: lv.rr, stopBand: lv.stopBand } : null;
  out.bars = ch.barsDrawn || null;
  const target = (lv && lv.target !== null && lv.target !== undefined && isFinite(Number(lv.target))) ? Number(lv.target) : null;
  const pane = window.__c2Pane("#cw-tv-container");
  const y = (target === null) ? null : window.__c2Y(ch, target);
  out.target = target; out.yPane = (y === null) ? null : Math.round(y * 100) / 100;
  out.paneH = pane ? Math.round(pane.h) : null;
  out.paneTop = pane ? Math.round(pane.top) : null;
  out.onPane = (y !== null && pane) ? (y >= 0 && y <= pane.h) : false;
  out.margin = (y !== null && pane) ? Math.round(Math.min(y, pane.h - y)) : null;
  out.comfortable = (y !== null && pane) ? (y >= a.margin && y <= pane.h - a.margin) : false;
  out.tags = (ch.levelTagRects || []).map((t) => ({ key: t.key, text: t.text }));
  return out;
};

/* ---- in-page: one workspace fixture, full C2 check ----------------------- */
const C2_ONE = (a) => {
  const f = { sym: a.sym, expect: a.expect, fails: [] };
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  if (!ch || !ch.candleSeries) { f.fails.push("no WORKSPACE_TV_CHART"); f.pass = false; return f; }
  const lv = ch.lastPlan;
  f.plan = lv ? { pivot: lv.pivot, stop: lv.stop, target: lv.target, rr: lv.rr, stopBand: lv.stopBand, entryPrice: lv.entryPrice, riskPerShare: lv.riskPerShare } : null;
  const target = (lv && lv.target !== null && lv.target !== undefined && isFinite(Number(lv.target))) ? Number(lv.target) : null;
  const pane = window.__c2Pane("#cw-tv-container");
  f.pane = pane ? { top: Math.round(pane.top), h: Math.round(pane.h) } : null;
  const y = (target === null) ? null : window.__c2Y(ch, target);
  f.target = target;
  f.yPane = (y === null) ? null : Math.round(y * 100) / 100;
  f.yOnPane = (y !== null && pane) ? (y >= -2 && y <= pane.h + 2) : null;
  f.barsDrawn = ch.barsDrawn || null;
  const rects = ch.levelTagRects || [];
  f.tags = rects.map((t) => ({ key: t.key, text: t.text, color: t.color, levelY: Math.round(t.levelY * 100) / 100 }));
  f.tagTarget = f.tags.filter((t) => t.key === "target").map((t) => ({ text: t.text, color: t.color, levelY: t.levelY }));
  f.tagRR = f.tags.filter((t) => t.key === "targetRR").map((t) => ({ text: t.text, color: t.color, levelY: t.levelY }));

  if (a.expect === "line") {
    if (f.yOnPane !== true) {
      f.fails.push("target " + target + " is not on the visible pane (y=" + f.yPane + ") - fixture cannot prove the line");
    } else {
      f.scan = window.__c2PixelScan({ root: "#cw-tv-container", yPage: pane.top + y, band: a.band, tol: a.tol });
      if (!(f.scan.near > 0)) f.fails.push("no --positive pixels on the target's y band (near=" + f.scan.near + ", closest channel delta=" + f.scan.best + ")");
      if (!(f.scan.runs >= 2)) f.fails.push("target line is not DASHED on the shipped bytes (x-runs on the hit row = " + f.scan.runs + ")");
    }
    if (!f.tagTarget.length) f.fails.push("no `target` chip in the axis gutter");
    else if (f.tagTarget[0].color !== "#3fbf7f") f.fails.push("target chip colour " + f.tagTarget[0].color + " != #3fbf7f");
    if (lv && lv.rr !== null && lv.rr !== undefined && isFinite(Number(lv.rr))) {
      const want = (Number(lv.rr) >= 1 ? "" : "!") + Number(lv.rr).toFixed(1) + "R";
      if (!f.tagRR.length) f.fails.push("no `targetRR` chip (the `2.1R` tag)");
      else if (!/^!?\d+\.\dR$/.test(f.tagRR[0].text)) f.fails.push("R:R chip text `" + f.tagRR[0].text + "` is not the `2.3R` form");
      else if (f.tagRR[0].text !== want) f.fails.push("R:R chip `" + f.tagRR[0].text + "` != the plan's own rr `" + want + "`");
    }
  } else {
    f.scan = window.__c2PixelScan({ root: "#cw-tv-container", yPage: null, band: a.band, tol: a.tol });
    if (f.scan.near > 0) f.fails.push("--positive pixels drawn for a target-less plan (near=" + f.scan.near + ")");
    if (f.tagTarget.length || f.tagRR.length) f.fails.push("target chips drawn for a target-less plan");
    if (target !== null) f.fails.push("engine still holds a target (" + target + ") for the null-target fixture");
  }
  f.pass = f.fails.length === 0;
  return f;
};

/* ---- in-page: the null-target A/B on the SAME code path ------------------
 * No row in the shipped payload has a plan without a target (see the fixture
 * scan), so the `absent when target is null` half is proven on the code path
 * itself: the row's target fields are nulled -> updatePriceLines() re-derives
 * through computeLevels (the `no-target` branch) -> 0 pixels / 0 chips; then
 * restored -> updatePriceLines() -> pixels back > 0. If the restore does not
 * bring the line back the check is vacuous and the probe says so. ---------- */
const C2_NULL_AB = async (a) => {
  const f = { sym: a.sym, kind: "runtime-null-target", fails: [] };
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  if (!ch || !ch.candleSeries || !ch.currentStock) { f.fails.push("no chart/row"); f.pass = false; return f; }
  // lightweight-charts repaints on its own animation frame: reading pixels in
  // the same synchronous block as the re-derive returns the PREVIOUS frame
  // (measured - the first run of this probe reported the stale line as still
  // drawn). Every scan below therefore waits for a frame + a margin.
  const settle = (ms) => new Promise((r) => setTimeout(r, ms || 700));
  const row = ch.currentStock;
  const keep = { planTarget: row.planTarget, target: row.target };
  f.rowFields = { planTarget: keep.planTarget, target: keep.target };
  const scanAll = () => window.__c2PixelScan({ root: "#cw-tv-container", yPage: null, band: a.band, tol: a.tol });
  const chips = () => (ch.levelTagRects || []).filter((t) => t.key === "target" || t.key === "targetRR").map((t) => t.key);
  // baseline: the line is there (fresh repaint first, so the baseline is not stale either)
  try { ch.repaintOverlay(); } catch (e) {}
  await settle();
  f.before = { near: scanAll().near, chips: chips().length };
  if (!(f.before.near > 0)) f.fails.push("baseline: no --positive pixels with the target present (near=" + f.before.near + ")");
  // null the row's target fields, re-derive
  try { row.planTarget = null; row.target = null; } catch (e) { f.fails.push("row mutation failed: " + e); }
  try { ch.updatePriceLines(); ch.repaintOverlay(); } catch (e) { f.fails.push("updatePriceLines threw: " + e); }
  await settle();
  const lvNull = ch.lastPlan;
  f.nulledPlan = lvNull ? { target: lvNull.target, rr: lvNull.rr, flag: lvNull.flags } : null;
  f.absent = { near: scanAll().near, chips: chips().length };
  if (lvNull && lvNull.target !== null) f.fails.push("plan still holds a target after nulling the row fields (" + lvNull.target + ")");
  if (f.absent.near !== 0) f.fails.push("target null: --positive pixels still drawn (near=" + f.absent.near + ")");
  if (f.absent.chips !== 0) f.fails.push("target null: target chips still drawn");
  // restore
  try { row.planTarget = keep.planTarget; row.target = keep.target; } catch (e) { f.fails.push("row restore failed: " + e); }
  try { ch.updatePriceLines(); ch.repaintOverlay(); } catch (e) { f.fails.push("updatePriceLines (restore) threw: " + e); }
  await settle();
  f.after = { near: scanAll().near, chips: chips().length };
  if (!(f.after.near > 0)) f.fails.push("restore: the line did not come back (near=" + f.after.near + ") - the null check would be vacuous");
  f.pass = f.fails.length === 0;
  return f;
};

/* ---- in-page: FIRST PAINT of a fresh session -----------------------------
 * The workspace's price lines are created before the price scale has a width,
 * so `chip` is true on the very first render and the library labels every plan
 * level ON TOP of the axis numerals. Measured on the pre-fix bytes: A2ZINFRA's
 * target left a solid #3fbf7f label over the scale (575 px on the price-axis
 * canvas) that only a later re-derive cleared. This check runs on a FRESH page
 * (so its first workspace open really is a first open) and requires the axis
 * canvas to carry no target-coloured pixels at the target's y. --------------- */
const C2_FIRSTPAINT = (a) => {
  const f = { kind: "first-paint", fails: [] };
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  if (!ch || !ch.candleSeries) { f.fails.push("no chart"); f.pass = false; return f; }
  f.chipFallback = (typeof ch.chipFallback === "boolean") ? ch.chipFallback : "absent";
  f.axisW = ch.priceAxisWidth();
  const lv = ch.lastPlan;
  const target = (lv && lv.target !== null && lv.target !== undefined) ? Number(lv.target) : null;
  f.target = target;
  const pane = window.__c2Pane("#cw-tv-container");
  const y = (target === null) ? null : window.__c2Y(ch, target);
  f.yPane = (y === null) ? null : Math.round(y * 100) / 100;
  f.pane = pane ? { top: Math.round(pane.top), h: Math.round(pane.h) } : null;
  if (target === null || y === null || !pane || !(y >= a.margin && y <= pane.h - a.margin)) {
    f.fails.push("fixture unusable for the first-paint check (target " + target + " y " + f.yPane + ")");
    f.pass = false;
    return f;
  }
  // every canvas of the chart, band at the target's y
  f.scan = window.__c2PixelScan({ root: "#cw-tv-container", yPage: pane.top + y, band: a.band, tol: a.tol });
  // the axis canvas specifically: its rect is the narrow one at the right edge
  const cont = document.getElementById("cw-tv-container");
  const narrow = Array.from(cont.querySelectorAll("canvas")).filter((c) => c.getBoundingClientRect().width < 100);
  f.axisCanvases = narrow.map((c) => {
    const b = c.getBoundingClientRect();
    const ctx = c.getContext("2d");
    const y0 = Math.max(0, Math.floor((pane.top + y - b.y - a.band)));
    const y1 = Math.min(c.height, Math.ceil((pane.top + y - b.y + a.band + 1)));
    const hh = y1 - y0;
    if (hh <= 0) return { rect: [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)], band: [y0, y1], near: 0, skip: "band outside canvas" };
    const img = ctx.getImageData(0, y0, c.width, hh).data;
    let near = 0;
    for (let p = 0; p + 3 < img.length; p += 4) {
      if (Math.max(Math.abs(img[p] - 63), Math.abs(img[p + 1] - 191), Math.abs(img[p + 2] - 127)) <= a.tol) near++;
    }
    return { rect: [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)], band: [y0, y1], near: near };
  });
  const axisNear = f.axisCanvases.reduce((s, c) => s + c.near, 0);
  f.axisNear = axisNear;
  if (axisNear > 0) f.fails.push("first paint left the library's own label on the price axis (" + axisNear + " px at the target's y)");
  if (f.chipFallback === true) f.fails.push("chipFallback still true after the settle - the next-frame re-derive did not run");
  f.pass = f.fails.length === 0;
  return f;
};

/* ---- in-page: the drawer mini chart ------------------------------------- */
const C2_DRAWER = (a) => {
  const f = { sym: a.sym, fails: [] };
  const ch = (typeof DRAWER_TV_CHART !== "undefined") ? DRAWER_TV_CHART : null;
  if (!ch || !ch.candleSeries) { f.fails.push("no DRAWER_TV_CHART"); f.pass = false; return f; }
  const lv = ch.lastPlan;
  const target = (lv && lv.target !== null && lv.target !== undefined && isFinite(Number(lv.target))) ? Number(lv.target) : null;
  f.plan = lv ? { target: lv.target, rr: lv.rr, stopBand: lv.stopBand } : null;
  f.target = target;
  f.open = !!document.getElementById("drawer") && getComputedStyle(document.getElementById("drawer")).display !== "none";
  const pane = window.__c2Pane("#lux-chart-container");
  const y = (target === null) ? null : window.__c2Y(ch, target);
  f.pane = pane ? { top: Math.round(pane.top), h: Math.round(pane.h) } : null;
  f.yPane = (y === null) ? null : Math.round(y * 100) / 100;
  if (target === null) { f.skipped = "drawer plan has no target"; f.pass = true; return f; }
  if (y === null || !pane) { f.skipped = "target off the drawer pane (y=" + f.yPane + ")"; f.pass = true; return f; }
  if (!(y >= a.margin && y <= pane.h - a.margin)) { f.skipped = "target within " + a.margin + "px of the drawer pane edge (y=" + f.yPane + ")"; f.pass = true; return f; }
  f.scan = window.__c2PixelScan({ root: "#lux-chart-container", yPage: pane.top + y, band: a.band, tol: a.tol });
  if (!(f.scan.near > 0)) f.fails.push("drawer: no --positive pixels on the target's y band (near=" + f.scan.near + ", closest delta=" + f.scan.best + ")");
  f.pass = f.fails.length === 0;
  return f;
};

(async () => {
  if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });
  const raw = fs.readFileSync(ARTIFACT, "utf8");
  let html = raw, injected = null;
  if (INJECT) { const inj = injectCurrent(raw); html = inj.html; injected = inj.injected; }
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + String(m.text()).slice(0, 200)); });
  // PIXEL_SCAN + the pane helpers run INSIDE the page, so they are installed
  // before the artifact loads.
  await page.addInitScript({ content: "(" + PAGE_HELPERS.toString() + ")(); window.__c2PixelScan = " + PIXEL_SCAN.toString() + ";" });
  const tmp = path.join(require("os").tmpdir(), "satmaps_c2_probe.html");
  if (INJECT) { fs.writeFileSync(tmp, html, "utf8"); await page.goto("file:///" + tmp.replace(/\\/g, "/")); }
  else await page.goto(FILE_URL);
  await page.waitForTimeout(12000);
  const boot = await page.evaluate(() => ({ data: !!window.DATA, rows: (typeof allActiveRows === "function") ? window.allActiveRows().length : null, chart: !!window.SatMapsTVChart }));
  const result = { mode: INJECT ? "inject" : "shipped", artifact: path.basename(ARTIFACT), artifact_sha16: sha(ARTIFACT), artifact_bytes: fs.statSync(ARTIFACT).size, injected, boot, errs, tol: TOL, band: BAND, margin: MARGIN };

  const scan = await page.evaluate(SCAN_FIXTURES);
  result.fixtureScan = scan;
  const candidates = (scan.withTarget || []).map((r) => r.s);
  result.candidatesTried = [];

  const open = async (sym, ms) => {
    await page.evaluate((s) => { try { window.openChartWorkspace(s); } catch (e) { return "ERR " + e; } return "ok"; }, sym);
    await page.waitForTimeout(ms || 3200);
  };

  result.fixtures = {};

  // ---- 1. the line: first candidate whose target sits comfortably on-pane --
  let lineSym = null;
  for (const sym of candidates.slice(0, MAX_TRIES)) {
    await open(sym, 2600);
    const p = await page.evaluate(C2_PICK, { sym, margin: MARGIN });
    result.candidatesTried.push({ sym, target: p.target, yPane: p.yPane, paneH: p.paneH, margin: p.margin, comfortable: p.comfortable });
    if (p.comfortable) { lineSym = sym; break; }
  }
  if (!lineSym) {
    result.pass = false;
    result.fatal = "no candidate with a comfortable on-pane target among " + candidates.slice(0, MAX_TRIES).join(",");
  } else {
    const f = await page.evaluate(C2_ONE, { sym: lineSym, expect: "line", band: BAND, tol: TOL });
    await page.screenshot({ path: path.join(OUT, TAG + "_line_" + lineSym + "_1440x900.png") });
    if (f.pane && f.yPane !== null) {
      const y = Math.max(0, Math.min(860, f.pane.top + f.yPane - 45));
      await page.screenshot({ path: path.join(OUT, TAG + "_line_" + lineSym + "_crop.png"), clip: { x: 0, y: y, width: 1200, height: 90 } });
    }
    result.fixtures["line:" + lineSym] = f;
    // ---- 2. the null-target A/B on the same code path --------------------
    const ab = await page.evaluate(C2_NULL_AB, { sym: lineSym, band: BAND, tol: TOL });
    await page.screenshot({ path: path.join(OUT, TAG + "_nullAB_" + lineSym + "_1440x900.png") });
    result.fixtures["nullAB:" + lineSym] = ab;
    // ---- 3. the drawer half (a candidate whose target sits inside the mini pane)
    let drawerDone = false;
    for (const sym of [lineSym].concat(candidates.filter((s) => s !== lineSym).slice(0, 4))) {
      await page.evaluate((s) => { try { window.openDrawer(s); } catch (e) { return "ERR " + e; } return "ok"; }, sym);
      await page.waitForTimeout(2800);
      const d = await page.evaluate(C2_DRAWER, { sym, band: BAND, tol: TOL, margin: MARGIN });
      if (d.skipped) { result.candidatesTried.push({ drawer: sym, skipped: d.skipped }); continue; }
      await page.screenshot({ path: path.join(OUT, TAG + "_drawer_" + sym + "_1440x900.png") });
      result.fixtures["drawer:" + sym] = d;
      drawerDone = true;
      break;
    }
    if (!drawerDone) result.fixtures["drawer:none"] = { pass: false, fails: ["no drawer fixture with the target inside the mini pane"] };

    // ---- 3b. first paint of a FRESH session (the first-render chip fix) --
    {
      const ctx2 = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
      const page2 = await ctx2.newPage();
      const errs2 = [];
      page2.on("pageerror", (e) => errs2.push(String(e).slice(0, 200)));
      page2.on("console", (m) => { if (m.type() === "error") errs2.push("console: " + String(m.text()).slice(0, 150)); });
      await page2.addInitScript({ content: "(" + PAGE_HELPERS.toString() + ")(); window.__c2PixelScan = " + PIXEL_SCAN.toString() + ";" });
      const url = INJECT ? ("file:///" + tmp.replace(/\\/g, "/")) : FILE_URL;
      await page2.goto(url);
      await page2.waitForTimeout(12000);
      await page2.evaluate((s) => { try { window.openChartWorkspace(s); } catch (e) { return "ERR"; } return "ok"; }, lineSym);
      await page2.waitForTimeout(3600);      // first open + the next-frame re-derive
      const fp = await page2.evaluate(C2_FIRSTPAINT, { band: BAND, tol: TOL, margin: MARGIN });
      fp.sym = lineSym; fp.errs = errs2.slice(0, 3);
      await page2.screenshot({ path: path.join(OUT, TAG + "_firstpaint_" + lineSym + "_1440x900.png") });
      if (fp.pane && fp.yPane !== null) {
        const yc = Math.max(0, Math.min(830, fp.pane.top + fp.yPane - 45));
        await page2.screenshot({ path: path.join(OUT, TAG + "_firstpaint_" + lineSym + "_axis.png"), clip: { x: 860, y: yc, width: 230, height: 90 } });
      }
      result.fixtures["firstpaint:" + lineSym] = fp;
      await ctx2.close();
    }
  }

  // ---- 4. the DATA negative: a row with no plan / a refused plan ----------
  const noPlan = (scan.noPlan && scan.noPlan.length) ? scan.noPlan[0].s : null;
  if (noPlan) {
    await open(noPlan, 2600);
    const f = await page.evaluate(C2_ONE, { sym: noPlan, expect: "absent", band: BAND, tol: TOL });
    await page.screenshot({ path: path.join(OUT, TAG + "_noplan_" + noPlan + "_1440x900.png") });
    result.fixtures["noplan:" + noPlan] = f;
  }

  result.pass = Object.values(result.fixtures).length > 0 && Object.values(result.fixtures).every((f) => f.pass) && !result.fatal;
  fs.writeFileSync(path.join(OUT, TAG + ".json"), JSON.stringify(result, null, 2));
  const brief = { mode: result.mode, sha: result.artifact_sha16, bytes: result.artifact_bytes, pass: result.pass, fatal: result.fatal || null, errs: result.errs.slice(0, 3), counts: scan.counts, fixtures: {} };
  for (const [k, f] of Object.entries(result.fixtures)) {
    brief.fixtures[k] = { pass: f.pass, target: f.target, yPane: f.yPane, pane: f.pane, near: f.scan ? f.scan.near : null, exact: f.scan ? f.scan.exact : null, runs: f.scan ? f.scan.runs : null, best: f.scan ? f.scan.best : null, axisNear: f.axisNear, chipFallback: f.chipFallback, tags: (f.tagTarget || []).map((t) => t.text).concat((f.tagRR || []).map((t) => t.text)), before: f.before, absent: f.absent, after: f.after, skipped: f.skipped || null, fails: f.fails };
  }
  console.log(JSON.stringify(brief, null, 2));
  await browser.close();
  process.exit(result.pass === false ? 1 : 0);
})();
