#!/usr/bin/env node
/* tools/_c1_rail_probe.cjs — C1 (P3-40) the R-ladder rail: measure + verify.
 *
 * Two modes:
 *   node tools/_c1_rail_probe.cjs --measure
 *        geometry of the workspace chart on the SHIPPED artifact (no injection):
 *        container / wrap rects, price-axis width, time-scale width, priceToCoordinate
 *        sample ys, and a screenshot of the chart pane.
 *   node tools/_c1_rail_probe.cjs --verify
 *        loads the artifact, injects the CURRENT ui/js/chart_tv.js + ui/css/app.css
 *        (same substitution the builder performs — pattern copied from
 *        tools/_chart43_probe.cjs), opens the workspace on 3 fixtures and checks the
 *        rail: every tick's DOM y vs candleSeries.priceToCoordinate(price) <= 1px,
 *        label overlaps = 0, leader lines present when a label was pushed, labels
 *        never clipped, rail only in the workspace (never the drawer mini chart).
 *
 * Output: views/build_checkpoints/C1/{measure.json|verify.json, *.png}
 * Exit: 0 = ok, 1 = a check failed, 2 = could not run.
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
const OUT = path.join(REPO, "views", "build_checkpoints", "C1");
const MODE = process.argv.indexOf("--verify") >= 0 ? "verify" : "measure";
// --shipped: verify the artifact's OWN embedded chart_tv.js + app.css (no injection),
// i.e. the design gate on what the owner actually opens.
const SHIPPED = process.argv.indexOf("--shipped") >= 0;
const TAG = SHIPPED ? "shipped" : MODE;
const FIXTURES = ["20MICRONS", "BHAGERIA", "DMCC"];

const sha = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex").slice(0, 16);

/* --- injection: replace the artifact's chart_tv.js + app.css with the CURRENT
 * ui/ sources (the same files build_theme_matrix.py inlines). ------------------ */
function injectCurrent(html) {
  const chart = fs.readFileSync(path.join(REPO, "ui", "js", "chart_tv.js"), "utf8");
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8");
  const norm = (s) => s.replace(/\r\n/g, "\n");
  let out = norm(html);
  // css: first <style>..</style>
  const s0 = out.indexOf("<style>");
  const s1 = out.indexOf("</style>", s0);
  if (s0 < 0 || s1 < 0) throw new Error("no <style> block in the artifact");
  out = out.slice(0, s0 + 7) + "\n" + norm(css) + "\n" + out.slice(s1);
  // chart_tv.js: the script block whose text contains "SatMapsTVChart"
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

const MEASURE = () => {
  const out = { ok: true };
  const r = (el) => { const b = el.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) }; };
  const wrap = document.querySelector(".cw-canvas-wrap");
  const cont = document.getElementById("cw-tv-container");
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  out.wrap = wrap ? r(wrap) : null;
  out.cont = cont ? r(cont) : null;
  out.isWorkspace = ch ? !!ch.isWorkspace : null;
  out.sym = ch && ch.currentStock ? ch.currentStock.s : null;
  try { out.axisW = ch.priceAxisWidth(); } catch (e) { out.axisW = "ERR"; }
  try { out.tsW = ch.chart.timeScale().width(); } catch (e) { out.tsW = "ERR"; }
  try { const ps = ch.chart.priceScale("right"); out.psW = ps.width(); out.psRight = ps.width() > 0; } catch (e) { out.psW = "ERR"; }
  try {
    const cs = ch.candleSeries, lv = ch.lastPlan, row = ch.currentStock;
    const y = (v) => (v === null || v === undefined) ? null : cs.priceToCoordinate(Number(v));
    out.samples = {
      baseHi: y(row.baseHi), baseLo: y(row.baseLo),
      pivot: lv ? y(lv.pivot) : null, stop: lv ? y(lv.stop) : null, target: lv && lv.target !== null ? y(lv.target) : null,
      entryPrice: lv ? lv.entryPrice : null, riskPerShare: lv ? lv.riskPerShare : null,
      plus1R: lv ? y(lv.entryPrice + lv.riskPerShare) : null,
      plus2R: lv ? y(lv.entryPrice + 2 * lv.riskPerShare) : null,
    };
    out.plan = lv ? { pivot: lv.pivot, stop: lv.stop, target: lv.target, entryPrice: lv.entryPrice, riskPerShare: lv.riskPerShare, entryState: lv.entryState, stopBand: lv.stopBand } : null;
  } catch (e) { out.samples = "ERR " + e; }
  out.levelTags = (ch.levelTagRects || []).map((t) => ({ key: t.key, x: t.x, y: t.y, w: t.w, h: t.h, levelY: t.levelY, tagY: t.tagY }));
  out.domRail = !!document.querySelector(".cw-rrail");
  return out;
};

const VERIFY = (syms) => {
  const out = { ok: true, fixtures: {} };
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  for (const sym of syms) {
    const f = { sym };
    try { window.openChartWorkspace(sym); } catch (e) { f.open = "ERR " + e; out.fixtures[sym] = f; continue; }
    f.open = "ok";
    out.fixtures[sym] = f;
  }
  out.ready = true;
  return out;
};

// one fixture measured in its own evaluate call (the chart is re-rendered per symbol)
const VERIFY_ONE = (sym) => {
  const f = { sym, checks: {}, fails: [] };
  const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
  const cs = ch && ch.candleSeries;
  const rail = document.querySelector(".cw-canvas-wrap > .cw-rrail") || document.querySelector(".cw-rrail");
  const cont = document.getElementById("cw-tv-container");
  const wrap = document.querySelector(".cw-canvas-wrap");
  const R = (el) => { const b = el.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height, cx: b.x + b.width / 2, cy: b.y + b.height / 2 }; };
  f.railPresent = !!rail;
  f.railVisible = !!(rail && getComputedStyle(rail).display !== "none");
  f.railW = rail ? Math.round(R(rail).w) : null;
  f.cont = cont ? { x: Math.round(R(cont).x), w: Math.round(R(cont).w) } : null;
  f.wrap = wrap ? { x: Math.round(R(wrap).x), w: Math.round(R(wrap).w) } : null;
  f.plan = ch && ch.lastPlan ? { entryPrice: ch.lastPlan.entryPrice, stop: ch.lastPlan.stop, riskPerShare: ch.lastPlan.riskPerShare, target: ch.lastPlan.target, stopBand: ch.lastPlan.stopBand } : null;
  // expected ticks, recomputed HERE from the plan (never from the rail's own list)
  const lv = ch && ch.lastPlan;
  const exp = [];
  if (lv && lv.stopBand !== "refuse") {
    if (lv.stop !== null && lv.stop !== undefined) exp.push({ key: "stop", price: Number(lv.stop) });
    if (lv.entryPrice !== null && lv.entryPrice !== undefined) exp.push({ key: "entry", price: Number(lv.entryPrice) });
    if (lv.entryPrice !== null && lv.riskPerShare !== null && Number(lv.riskPerShare) > 0) {
      exp.push({ key: "r1", price: Number(lv.entryPrice) + Number(lv.riskPerShare) });
      exp.push({ key: "r2", price: Number(lv.entryPrice) + 2 * Number(lv.riskPerShare) });
    }
    if (lv.target !== null && lv.target !== undefined) exp.push({ key: "target", price: Number(lv.target) });
  }
  f.expectedTicks = exp.map((e) => e.key);
  // DOM-measured ticks vs the ENGINE's own coordinate for the same price
  const railBox = rail ? R(rail) : null;
  const railH = railBox ? railBox.h : null;
  f.railH = railH === null ? null : Math.round(railH);
  f.align = [];
  let maxD = 0, onPane = 0, offPane = 0;
  for (const e of exp) {
    const y = (cs) ? cs.priceToCoordinate(e.price) : null;
    const tick = rail ? rail.querySelector('.cw-rrail-tick[data-key="' + e.key + '"]') : null;
    const domY = tick ? R(tick).cy : null;
    const finite = !(y === null || y === undefined || !isFinite(y));
    const inPane = finite && railH !== null && y >= -2 && y <= railH + 2;
    if (!finite || !inPane) {
      offPane++;
      if (domY !== null) f.fails.push("tick " + e.key + " drawn for a price outside the pane (y=" + (finite ? Math.round(y) : "null") + ")");
      continue;                                  // off-pane: correctly not drawn
    }
    if (domY === null) { f.fails.push("tick " + e.key + " missing (price on pane at y " + y.toFixed(1) + ")"); continue; }
    const engineAbs = railBox.y + y;             // rail top == chart container top
    const d = Math.abs(domY - engineAbs);
    maxD = Math.max(maxD, d); onPane++;
    f.align.push({ key: e.key, price: e.price, y_engine: Math.round(engineAbs * 100) / 100, y_dom: Math.round(domY * 100) / 100, delta: Math.round(d * 100) / 100 });
    if (d > 1.0001) f.fails.push("tick " + e.key + " off by " + d.toFixed(2) + "px");
  }
  f.maxTickDelta = Math.round(maxD * 100) / 100;
  f.ticksOnPane = onPane;
  f.ticksOffPane = offPane;
  f.skipped = ch ? (ch.rRailSkipped || 0) : null;
  // labels: overlaps, clipping, pitch, leaders
  const labs = rail ? Array.from(rail.querySelectorAll(".cw-rrail-label")) : [];
  f.labels = labs.map((el) => ({ text: el.textContent, w: Math.round(R(el).w), h: Math.round(R(el).h), y: Math.round(R(el).y), scrollW: el.scrollWidth, clientW: el.clientWidth }));
  let overlaps = 0;
  for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) {
    const a = R(labs[i]), b = R(labs[j]);
    if (a.x < b.x + b.w - 0.01 && b.x < a.x + a.w - 0.01 && a.y < b.y + b.h - 0.01 && b.y < a.y + a.h - 0.01) {
      overlaps++; f.fails.push("label overlap: " + labs[i].textContent + " / " + labs[j].textContent);
    }
  }
  f.labelOverlaps = overlaps;
  let clipped = 0;
  labs.forEach((el) => { if (el.scrollWidth > el.clientWidth + 1) { clipped++; f.fails.push("clipped label: " + el.textContent + " (" + el.scrollWidth + " > " + el.clientWidth + ")"); } });
  f.clipped = clipped;
  // pitch >= 14px between label anchors (the design's own rule)
  const ys = f.labels.map((l) => l.y).sort((a, b) => a - b);
  let minPitch = Infinity;
  for (let i = 1; i < ys.length; i++) minPitch = Math.min(minPitch, ys[i] - ys[i - 1]);
  f.minLabelPitch = isFinite(minPitch) ? minPitch : null;
  // leaders: one per displaced label, none when nothing was pushed
  const leaders = rail ? rail.querySelectorAll(".cw-rrail-leader").length : 0;
  const rects = (ch && ch.rRailRects) ? ch.rRailRects : [];
  const displaced = rects.filter((r) => r.displaced).length;
  f.leaders = leaders; f.displaced = displaced;
  if (leaders !== displaced) f.fails.push("leader count " + leaders + " != displaced labels " + displaced);
  // geometry: the rail sits RIGHT of the price scale (outside the chart container)
  if (railBox && f.cont) {
    f.railRightOfChart = Math.abs(railBox.x - (f.cont.x + f.cont.w)) <= 1;
    if (!f.railRightOfChart) f.fails.push("rail x " + railBox.x + " is not at the chart container's right edge " + (f.cont.x + f.cont.w));
    const psW = (() => { try { return ch.chart.priceScale("right").width(); } catch (e) { return null; } })();
    f.axisW = psW;
    if (psW !== null && railBox.x < f.cont.x + f.cont.w - psW - 1) f.fails.push("rail covers the price scale");
  }
  // drawer mini chart must NOT get a rail
  try {
    const drawer = document.querySelector("#drawer .cw-rrail, .drawer .cw-rrail, #stock-drawer .cw-rrail");
    f.drawerRail = !!drawer;
    if (drawer) f.fails.push("rail found inside the drawer");
  } catch (e) { f.drawerRail = null; }
  f.pass = f.fails.length === 0;
  return f;
};

(async () => {
  if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });
  const raw = fs.readFileSync(ARTIFACT, "utf8");
  let html = raw;
  let injected = null;
  if (MODE === "verify" && !SHIPPED) { const inj = injectCurrent(raw); html = inj.html; injected = inj.injected; }
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + String(m.text()).slice(0, 200)); });
  const tmp = path.join(require("os").tmpdir(), "satmaps_c1_probe.html");
  if (MODE === "verify") { fs.writeFileSync(tmp, html, "utf8"); await page.goto("file:///" + tmp.replace(/\\/g, "/")); }
  else await page.goto(FILE_URL);
  await page.waitForTimeout(12000);
  const boot = await page.evaluate(() => ({ data: !!window.DATA, rows: (typeof window.allActiveRows === "function") ? window.allActiveRows().length : null, chart: !!window.SatMapsTVChart }));
  const result = { mode: MODE, shipped: SHIPPED, artifact: path.basename(ARTIFACT), artifact_sha16: sha(ARTIFACT), injected, boot, errs };
  if (MODE === "measure") {
    await page.evaluate((s) => { try { window.openChartWorkspace(s); } catch (e) { return "ERR " + e; } return "ok"; }, FIXTURES[0]);
    await page.waitForTimeout(3500);
    result.measure = await page.evaluate(MEASURE);
    await page.screenshot({ path: path.join(OUT, "measure_" + FIXTURES[0] + "_1440x900.png") });
  } else {
    result.fixtures = {};
    for (const sym of FIXTURES) {
      await page.evaluate((s) => { try { window.openChartWorkspace(s); } catch (e) { return "ERR " + e; } return "ok"; }, sym);
      await page.waitForTimeout(3200);
      const f = await page.evaluate(VERIFY_ONE, sym);
      result.fixtures[sym] = f;
      await page.screenshot({ path: path.join(OUT, TAG + "_" + sym + "_1440x900.png") });
    }
    // ---- stress: compress the price scale so the five levels collide --------
    // The collision path (labels pushed apart + 1px leaders, R10) only runs when
    // two levels land within ~28px of each other, which no normal fixture does.
    // The chart's own autoscaleInfoProvider frames a 20R band here, so the 3R
    // stop->+2R span is squeezed into ~93px: labels MUST be displaced and led.
    await page.evaluate((s2) => { try { window.openChartWorkspace(s2); } catch (e) { return "ERR"; } return "ok"; }, "20MICRONS");
    await page.waitForTimeout(3200);
    const stressed = await page.evaluate(() => {
      const ch = (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null;
      if (!ch || !ch.lastPlan) return { setup: "no plan" };
      const lv = ch.lastPlan;
      const R1 = Number(lv.riskPerShare);
      const lo = Number(lv.stop) - 6.5 * R1, hi = Number(lv.entryPrice) + 8.5 * R1;
      try {
        ch.candleSeries.applyOptions({ autoscaleInfoProvider: () => ({ priceRange: { minValue: lo, maxValue: hi } }) });
      } catch (e) { return { setup: "applyOptions failed: " + e }; }
      ch.repaintOverlay();
      return { setup: "ok", band: [lo, hi], R1: R1 };
    });
    await page.waitForTimeout(1200);
    const sf = await page.evaluate(VERIFY_ONE, "20MICRONS");
    sf.stress = stressed;
    if ((sf.displaced || 0) < 1) sf.fails.push("stress case did not displace any label (collision path unproven)");
    sf.pass = sf.fails.length === 0;
    result.fixtures["20MICRONS@compressed"] = sf;
    await page.screenshot({ path: path.join(OUT, TAG + "_stress_20MICRONS_compressed_1440x900.png") });
    result.pass = Object.values(result.fixtures).every((f) => f.pass);
  }
  fs.writeFileSync(path.join(OUT, TAG + ".json"), JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result, null, 2).slice(0, 6000));
  await browser.close();
  process.exit(result.pass === false ? 1 : 0);
})().catch((e) => { console.error("PROBE FAILED:", e && e.stack || e); process.exit(2); });
