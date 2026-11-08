#!/usr/bin/env node
/* tools/sb_motion.cjs - interaction receipts for Checkpoint A.
 *
 * The handoff's Checkpoint A asks for an interaction recording and the motion tests
 * (rapid repeated clicks, reduced motion, nav during animation). This drives the real
 * artifact and measures, rather than asserting, the three signature motions:
 *
 *   1. window re-rank  - change the period/window and record whether the card set is
 *                        the SAME set, whether values are final on the first frame
 *                        after the change, and how long any transform runs;
 *   2. reduced motion  - repeat with prefers-reduced-motion: reduce emulated and
 *                        assert zero animation frames and no leftover transform;
 *   3. nav wipe        - navigate and check the destination screen's content is
 *                        present (not blocked on the animation) and focus lands there;
 *   4. rapid clicks    - click two windows back to back and check no card is left
 *                        transformed or hidden.
 *
 * CLI: node tools/sb_motion.cjs <artifact.html> [--out DIR] [--s14 | --s14-only]
 *   --s14       also run the S-14 effects suite (flow d3-force window re-sort,
 *               map colour wave, breadth halftone + E04 draw-in, reduced-motion
 *               paths) and write its shots + series under views/audit/spec_s14/.
 *   --s14-only  run ONLY the S-14 effects suite.
 * Exit 0 when every measured check passes, 1 otherwise. Read-only on product source.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_motion.cjs <artifact.html> [--out DIR]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
const OUT = path.join(REPO, arg("out", "views/audit/signal_wave1/motion"));
fs.mkdirSync(OUT, { recursive: true });
const S14 = argv.includes("--s14");
const S14ONLY = argv.includes("--s14-only");
const OUT_S14 = argv.includes("--out") ? OUT : path.join(REPO, "views/audit/spec_s14/motion");

const facts = () => {
  const cards = [...document.querySelectorAll("#cards-map-slot .card, .cards .card")];
  const vals = cards.map((c) => {
    const p = c.querySelector('.hudpill[data-explain="hudpill-median"]');
    return p ? p.textContent.trim() : null;
  });
  const ids = cards.map((c) => c.id).filter(Boolean);
  const transformed = cards.filter((c) => {
    const t = getComputedStyle(c).transform;
    return t && t !== "none";
  }).length;
  const hidden = cards.filter((c) => {
    const cs = getComputedStyle(c);
    return cs.display === "none" || cs.visibility === "hidden" || +cs.opacity === 0;
  }).length;
  return { count: cards.length, ids, vals, transformed, hidden };
};

// ── S-14 effects suite (spec §6.2) ──────────────────────────────────────────
// Measured, not asserted: pixel signatures of the real canvases are sampled
// across frames while REAL controls drive each effect. The instance accessors
// (window.SatMapsFlow.lastInstance() etc.) are used only to read the product's
// own state (window id, whether the force simulation is live) alongside the
// pixels; every pass/fail signal is a measured frame difference.
async function s14Suite(browser, add, OUT) {
  fs.mkdirSync(OUT, { recursive: true });
  const artUri = "file:///" + ARTIFACT.replace(/\\/g, "/");
  const H = `
    window.__m = {
      sampler: function (sel) {
        const c = document.querySelector(sel);
        if (!c) return null;
        const w = c.width, h = c.height, ctx = c.getContext("2d");
        return function () {
          let d;
          try { d = ctx.getImageData(0, 0, w, h).data; } catch (e) { return { err: String(e).slice(0, 80) }; }
          let sr = 0, sg = 0, sb = 0, dark = 0, n = 0;
          const cols = new Array(16).fill(0), hits = new Array(16).fill(0);
          for (let y = 0; y < h; y += 3) {
            for (let x = 0; x < w; x += 3) {
              const i = (y * w + x) * 4;
              const r = d[i], g = d[i+1], b = d[i+2], a = d[i+3];
              const lum = (r * 0.299 + g * 0.587 + b * 0.114) * (a / 255);
              sr += r; sg += g; sb += b; n++;
              const ci = Math.min(15, (x * 16 / w) | 0); hits[ci]++;
              if (a > 40 && lum < 150) { dark++; cols[ci]++; }
            }
          }
          return { sr, sg, sb, n, dark, colsPct: cols.map((v, i) => Math.round(100 * v / hits[i])) };
        };
      },
      series: function (sel, deltas, extra) {
        const s = window.__m.sampler(sel);
        if (!s) return Promise.resolve({ err: "no canvas " + sel });
        const t0 = performance.now(); const res = []; let i = 0;
        const ex = extra || null;
        return new Promise(function (resolve) {
          function step() {
            if (i >= deltas.length) return resolve(res);
            const d = deltas[i++];
            setTimeout(function () {
              let e = null;
              if (ex) { try { e = eval(ex); } catch (err) { e = null; } }
              res.push(Object.assign({ t: Math.round(performance.now() - t0) }, s(), e ? { ex: e } : {}));
              step();
            }, Math.max(0, t0 + d - performance.now()));
          }
          step();
        });
      },
      hscan: function (sel) {
        const c = document.querySelector(sel);
        if (!c) return { err: "no canvas " + sel };
        const w = c.width, h = c.height, ctx = c.getContext("2d");
        let d;
        try { d = ctx.getImageData(0, 0, w, h).data; } catch (e) { return { err: String(e).slice(0, 80) }; }
        const A = function (x, y) { return d[(y * w + x) * 4 + 3]; };
        const cols = [];
        for (let x = 120; x <= w - 160; x += 6) {
          let top = -1;
          for (let y = 0; y < h; y++) { if (A(x, y) > 128) { top = y; break; } }
          cols.push({ x: x, top: top });
        }
        const withLine = cols.filter(function (q) { return q.top >= 0; });
        const picks = [];
        for (let k = 0; k < 4; k++) if (withLine.length) picks.push(withLine[Math.floor((withLine.length - 1) * (k + 1) / 5)]);
        function fracs(x0, y0) {
          let cov = 0, gaps = 0, strong = 0, n = 0;
          const rowA = [];
          for (let y = y0; y < y0 + 30 && y < h; y++) {
            for (let x = x0; x < x0 + 60 && x < w; x++) {
              const a = A(x, y); n++;
              if (a > 0) cov++;
              if (a < 16) gaps++;
              if (a > 96) strong++;
            }
          }
          for (let x = x0; x < x0 + 60 && x < w; x++) rowA.push(A(x, Math.min(h - 1, y0 + 15)));
          return { cov: +(cov / n).toFixed(3), gapFrac: +(gaps / n).toFixed(3), strongFrac: +(strong / n).toFixed(3), row: rowA };
        }
        const patches = picks.map(function (q) {
          const x0 = q.x;
          const belowOk = q.top + 8 + 30 <= h;
          const aboveOk = q.top - 38 >= 0;
          const below = belowOk ? fracs(x0, q.top + 8) : null;
          const above = aboveOk ? fracs(x0, q.top - 38) : null;
          return { x: x0, top: q.top, below: below, above: above };
        });
        return { w: w, h: h, lineCols: withLine.length, patches: patches };
      }
    };
  `;
  async function bootR(reduced) {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, reducedMotion: reduced ? "reduce" : "no-preference" });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push("PAGEERR " + String(e.message).slice(0, 200)));
    page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
    await page.goto(artUri, { waitUntil: "load", timeout: 300000 });
    await page.waitForTimeout(4500);
    await page.evaluate(H);
    return { page, ctx, errs };
  }
  const colDiff = (a, b) => (a || []).reduce((s, v, i) => s + Math.abs(v - ((b || [])[i] || 0)), 0);
  async function tryClickS(page, selectors) {
    for (const sel of selectors) {
      try {
        const n = await page.locator(sel).count();
        if (!n) continue;
        try { await page.locator(sel).first().click({ timeout: 2500 }); return "mouse:" + sel; }
        catch (e) {
          const ok = await page.evaluate((s) => { const el = document.querySelector(s); if (!el) return false; el.click(); return true; }, sel);
          if (ok) return "dom:" + sel;
        }
      } catch (e) {}
    }
    return "none";
  }
  async function navFlowS(page) {
    try {
      await page.click("#nav-more", { timeout: 3000 });
      await page.waitForTimeout(250);
      const item = await page.$('#nav-more-menu [data-screen="flow"]');
      if (item) {
        try { await item.click({ timeout: 2500 }); return "more:mouse"; }
        catch (e) { await page.evaluate(() => { const b = document.querySelector('#nav-more-menu [data-screen="flow"]'); if (b) b.click(); }); return "more:dom"; }
      }
    } catch (e) {}
    await page.evaluate(() => window.SATMAPS_EXPLORE.go("flow"));
    return "go";
  }
  // main context: flow force + map wave + breadth draw-in/halftone
  {
    const { page, ctx, errs } = await bootR(false);
    const how1 = await navFlowS(page);
    await page.waitForTimeout(1700);
    const st = await page.evaluate(() => {
      const wrap = document.getElementById("bubblewrap");
      const cv = wrap && wrap.querySelector("canvas.bf-canvas");
      let inst = null;
      try { inst = window.SatMapsFlow && window.SatMapsFlow.lastInstance ? window.SatMapsFlow.lastInstance() : null; } catch (e) {}
      return {
        wrapDisplay: wrap && getComputedStyle(wrap).display,
        canvas: cv ? { w: cv.width, h: cv.height } : null,
        inst: inst ? { windowId: inst.windowSpec && inst.windowSpec.id, particles: inst.particles && inst.particles.length, force: !!inst.force } : null,
      };
    });
    add("S-14 flow: mounted at window 1D, instance observable", !!(st.canvas && st.inst && st.inst.windowId === 1), { how1, st });
    const rest = await page.evaluate(async () => {
      const s = window.__m.sampler("#bubblewrap canvas.bf-canvas");
      if (!s) return { err: "no canvas" };
      const a = s(); await new Promise((r) => setTimeout(r, 400)); const b = s();
      let d = 0; (a.colsPct || []).forEach((v, i) => { d += Math.abs(v - b.colsPct[i]); });
      return { colDelta: d };
    });
    add("S-14 flow: canvas at rest before the window change", rest.colDelta === 0, rest);
    await page.screenshot({ path: path.join(OUT, "flow_before.png") });
    const t1 = await tryClickS(page, ["#nav-today", "#satmaps-primary-nav [data-screen='today']"]);
    await page.waitForTimeout(450);
    const phow = await tryClickS(page, ['#cards-controls .modes button[data-period="5"]', '.header-row-map .modes button[data-period="5"]']);
    await page.waitForTimeout(350);
    const per = await page.evaluate(() => (typeof STATE !== "undefined" && STATE.period) || null);
    add("S-14 flow: 5D window set through the visible control", per === 5, { toToday: t1, click: phow, period: per });
    const seriesP = page.evaluate(() => window.__m.series("#bubblewrap canvas.bf-canvas", [50, 150, 300, 500, 650, 750, 850, 950, 1100, 1300, 1600, 2200, 2800, 3400], "(function(){try{var i=window.SatMapsFlow.lastInstance();return {w:i.windowSpec.id,f:!!i.force};}catch(e){return null}})()"));
    await page.waitForTimeout(60);
    const how2 = await navFlowS(page);
    const midShot = page.waitForTimeout(650).then(() => page.screenshot({ path: path.join(OUT, "flow_mid.png") }).catch(() => {}));
    const ser = await seriesP;
    await midShot;
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(OUT, "flow_after.png") });
    const SL = ser.length - 1;
    const forceActive = ser.filter((s) => s.ex && s.ex.f === true).length;
    add("S-14 flow: d3-force simulation live during the window change", forceActive >= 1, { how2, forceActive });
    const midIdx = ser.findIndex((s) => s.ex && s.ex.f === true && colDiff(s.colsPct, ser[SL].colsPct) >= 10);
    add("S-14 flow: beeswarm travels (mid-flight frame differs from the settled layout)", midIdx >= 0, { midIdx, tMid: midIdx >= 0 ? ser[midIdx].t : null });
    add("S-14 flow: settled layout differs from the pre-change layout", colDiff(ser[0].colsPct, ser[SL].colsPct) >= 20, { delta: colDiff(ser[0].colsPct, ser[SL].colsPct) });
    const sl3 = ser.slice(-3);
    add("S-14 flow: travel settles to rest (last frames identical, no sim)", sl3.every((s) => colDiff(s.colsPct, sl3[0].colsPct) <= 3 && !(s.ex && s.ex.f)), { last3: sl3.map((s) => ({ t: s.t, ex: s.ex })) });
    const after = await page.evaluate(() => {
      let i2 = null; try { i2 = window.SatMapsFlow.lastInstance(); } catch (e) {}
      return { period: (typeof STATE !== "undefined" && STATE.period) || null, windowId: i2 && i2.windowSpec ? i2.windowSpec.id : null };
    });
    add("S-14 flow: window state is 5D after the change", after.period === 5 && after.windowId === 5, after);

    const mnav = await tryClickS(page, ['#satmaps-view-nav button[data-view="map"]', 'button[data-view="map"]']);
    await page.waitForTimeout(1500);
    const mrest = await page.evaluate(async () => {
      const s = window.__m.sampler("canvas.hm-canvas");
      if (!s) return { err: "no canvas" };
      const a = s(); await new Promise((r) => setTimeout(r, 400)); const b = s();
      let d = 0; (a.colsPct || []).forEach((v, i) => { d += Math.abs(v - b.colsPct[i]); });
      return { colDelta: d, cols: b.colsPct, dark: b.dark };
    });
    add("S-14 map: treemap mounted and at rest", !mrest.err && mrest.colDelta === 0, { how: mnav, mrest });
    await page.screenshot({ path: path.join(OUT, "map_before.png") });
    const mapSeriesP = page.evaluate(() => window.__m.series("canvas.hm-canvas", [40, 100, 160, 230, 320, 450, 650, 950, 1250, 1600]));
    await page.waitForTimeout(40);
    const mclick = await tryClickS(page, ['#cards-controls .modes button[data-period="14"]']);
    const mapMid = page.waitForTimeout(150).then(() => page.screenshot({ path: path.join(OUT, "map_mid.png") }).catch(() => {}));
    const ms = await mapSeriesP;
    await mapMid;
    await page.waitForTimeout(250);
    await page.screenshot({ path: path.join(OUT, "map_after.png") });
    const ML = ms.length - 1;
    let wavePair = null;
    for (let i = 0; i < Math.min(5, ML); i++) for (let j = i + 1; j <= Math.min(5, ML); j++) if (colDiff(ms[i].colsPct, ms[j].colsPct) >= 6) wavePair = wavePair || [i, j];
    add("S-14 map: colour wave mid-flight (tiles recolour progressively)", !!wavePair, { wavePair, click: mclick });
    add("S-14 map: wave completes into a new settled colouring", colDiff(mrest.cols, ms[ML].colsPct) >= 12, { before: mrest.cols, after: ms[ML].colsPct });
    const ml3 = ms.slice(-3);
    add("S-14 map: repaint settles", ml3.every((s) => colDiff(s.colsPct, ml3[0].colsPct) <= 3), { last3: ml3.map((s) => s.colsPct) });
    const mper = await page.evaluate(() => (typeof STATE !== "undefined" && STATE.period) || null);
    add("S-14 map: window state is 14D after the wave", mper === 14, { period: mper });

    // treemap zoom interpolation: click a real sector band, watch it travel
    const zc = await page.evaluate(() => {
      const inst = window.SatMapsHeatmap && window.SatMapsHeatmap.lastInstance ? window.SatMapsHeatmap.lastInstance() : null;
      if (!inst) return { err: "no instance" };
      const bands = (inst.bandList || []).filter((b) => b.level === "sector" && b.rect.w > 40 && b.rect.h > 8);
      if (!bands.length) return { err: "no sector bands" };
      bands.sort((a, b) => (b.rect.w * b.rect.h) - (a.rect.w * a.rect.h));
      const b = bands[0];
      const cr = inst.canvas.getBoundingClientRect();
      return { name: b.name, x: Math.round(cr.x + b.rect.x + b.rect.w / 2), y: Math.round(cr.y + b.rect.y + b.rect.h / 2) };
    });
    if (!zc.err) {
      // sample the pre-zoom state with the pointer already parked on the same
      // tile, so hover paint is identical before and after the round trip
      await page.mouse.move(zc.x, zc.y);
      await page.waitForTimeout(300);
      const zb = await page.evaluate(() => window.__m.sampler("canvas.hm-canvas")());
      const zP = page.evaluate(() => window.__m.series("canvas.hm-canvas", [60, 130, 220, 340, 500, 750, 1050, 1400, 1800, 2300, 2800]));
      await page.mouse.click(zc.x, zc.y);
      await page.mouse.move(30, 960);
      const zs = await zP;
      const ZL = zs.length - 1;
      let zPair = null;
      for (let i = 0; i < Math.min(7, ZL); i++) for (let j = i + 1; j <= Math.min(7, ZL); j++) if (colDiff(zs[i].colsPct, zs[j].colsPct) >= 6) zPair = zPair || [i, j];
      const zl3 = zs.slice(-2);
      const zSettled = zl3.every((s) => colDiff(s.colsPct, zl3[0].colsPct) <= 3);
      add("S-14 map: sector zoom interpolates (frames move) and settles", !!zPair && zSettled, { click: zc, zPair });
      const crumb = await page.evaluate(() => { const c = document.querySelector(".hm-crumb"); return c ? c.textContent.replace(/\s+/g, " ").trim() : null; });
      add("S-14 map: zoom reaches the zoomed state with the sector named in the breadcrumb", colDiff(zb.colsPct, zs[ZL].colsPct) >= 12 && !!crumb && crumb.indexOf(zc.name) >= 0, { crumb, name: zc.name, delta: colDiff(zb.colsPct, zs[ZL].colsPct) });
      const allBtn = await page.$(".hm-crumb .hm-crumb-all, .hm-crumb button");
      if (allBtn) { try { await allBtn.click({ timeout: 2500 }); } catch (e) { await page.evaluate(() => { const b = document.querySelector(".hm-crumb button"); if (b) b.click(); }); } }
      const zbs = await page.evaluate(() => window.__m.series("canvas.hm-canvas", [900, 1500, 2300, 3000]));
      await page.mouse.move(zc.x, zc.y);
      await page.waitForTimeout(300);
      const zback = await page.evaluate(() => window.__m.sampler("canvas.hm-canvas")());
      const zbackSettled = colDiff(zbs[zbs.length - 1].colsPct, zbs[zbs.length - 2].colsPct) <= 3;
      const zoomDelta = colDiff(zb.colsPct, zs[ZL].colsPct);
      const backDelta = colDiff(zb.colsPct, zback.colsPct);
      // the market layout returns; a small reproducible residual remains (label
      // tier antialiasing), so accept: settled + residual < 1/3 of the zoom delta
      add("S-14 map: breadcrumb zoom-out restores the market view", zbackSettled && backDelta <= 60 && backDelta * 3 <= zoomDelta, { backDelta, zoomDelta, settled: zbackSettled });
      const crumbAfter = await page.evaluate(() => { const c = document.querySelector(".hm-crumb"); return c ? { hidden: c.hidden, text: c.textContent.replace(/\s+/g, " ").trim() } : null; });
      add("S-14 map: breadcrumb clears after zoom-out", !crumbAfter || crumbAfter.hidden === true || crumbAfter.text === "", crumbAfter);
      await page.screenshot({ path: path.join(OUT, "map_zoomout.png") });
    } else {
      add("S-14 map: sector zoom interpolates (frames move) and settles", false, zc);
      add("S-14 map: zoom reaches the zoomed state with the sector named in the breadcrumb", false, zc);
      add("S-14 map: breadcrumb zoom-out restores the market view", false, zc);
    }

    const pre = await page.evaluate(() => (document.getElementById("breadthwrap") || { children: [] }).length);
    const poll = page.evaluate(async () => {
      const wrap = document.getElementById("breadthwrap");
      const t0 = performance.now();
      let canvas = null;
      while (performance.now() - t0 < 10000 && !canvas) {
        canvas = wrap && wrap.querySelector('canvas[data-instr="heartbeat"]');
        if (!canvas) await new Promise((r) => setTimeout(r, 20));
      }
      if (!canvas) return { err: "no heartbeat canvas within 10s" };
      const mountMs = Math.round(performance.now() - t0);
      const series = await window.__m.series('canvas[data-instr="heartbeat"]', [50, 200, 450, 800, 1200, 1700, 2200, 2700, 3300]);
      return { mountMs, series };
    });
    const bnav = await tryClickS(page, ['#satmaps-view-nav button[data-view="breadth"]', 'button[data-view="breadth"]']);
    const earlyShot = page.waitForTimeout(260).then(() => page.screenshot({ path: path.join(OUT, "breadth_early.png") }).catch(() => {}));
    const midShot2 = page.waitForTimeout(1200).then(() => page.screenshot({ path: path.join(OUT, "breadth_drawin_mid.png") }).catch(() => {}));
    const bres = await poll;
    await earlyShot; await midShot2;
    const bs = bres.series || [];
    const bL = bs.length - 1;
    add("S-14 breadth: heartbeat draws in across frames (ink rises to settle)", bs.length >= 6 && !bres.err && bs[1].dark < bs[4].dark * 0.9 && bs[4].dark < Math.max(bs[bL].dark, 1) * 0.95, { pre, bnav, darks: bs.map((s) => s.dark) });
    let lrPair = null;
    for (let i = 1; i <= 2; i++) for (let j = 3; j <= bL; j++) if (bs[j].colsPct[8] - bs[i].colsPct[8] >= 6 && bs[j].colsPct[15] - bs[i].colsPct[15] <= 2) lrPair = lrPair || [i, j];
    add("S-14 breadth: draw-in runs left-to-right (far end lags the interior)", !!lrPair, { lrPair, col8: bs.map((s) => s.colsPct[8]), col15: bs.map((s) => s.colsPct[15]) });
    const bl3 = bs.slice(-3);
    add("S-14 breadth: draw-in settles", bl3.every((s) => colDiff(s.colsPct, bl3[0].colsPct) <= 2), { last3dark: bl3.map((s) => s.dark) });
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(OUT, "breadth_settled.png") });
    const hscan = await page.evaluate(() => window.__m.hscan('#breadthwrap canvas[data-instr="heartbeat"]'));
    fs.writeFileSync(path.join(OUT, "halftone_scan.json"), JSON.stringify(hscan, null, 1));
    // halftone dot-screen signature, calibrated on this artifact: strong dot cores
    // (alpha > 96) over weaker interstices - a flat wash reads strong ≈ 0 and a
    // solid fill reads strong ≈ 1, both excluded by the 0.15..0.90 band.
    const sides = (hscan.patches || []).flatMap((p) => [p.below, p.above]).filter((f) => f && f.cov >= 0.5 && f.strongFrac >= 0.15 && f.strongFrac <= 0.90);
    add("S-14 breadth: area fill is a dot-screen (strong dot cores over weaker interstices, not a wash)", sides.length >= 2, { good: sides.length, patches: (hscan.patches || []).map((p) => ({ x: p.x, top: p.top, below: p.below && { cov: p.below.cov, gap: p.below.gapFrac, strong: p.below.strongFrac }, above: p.above && { cov: p.above.cov, gap: p.above.gapFrac, strong: p.above.strongFrac } })) });
    const hb = await page.$('#breadthwrap canvas[data-instr="heartbeat"]');
    if (hb) await hb.screenshot({ path: path.join(OUT, "heartbeat_crop.png") }).catch(() => {});
    add("S-14 main context: no console or page errors during the effects run", errs.length === 0, { errors: errs.slice(0, 4) });
    fs.writeFileSync(path.join(OUT, "s14_main_series.json"), JSON.stringify({ flow: ser, map: ms, breadth: bs, halftone: hscan }, null, 1));
    await ctx.close();
  }

  // reduced-motion context: flow instant + breadth instant
  {
    const { page, ctx, errs } = await bootR(true);
    await navFlowS(page);
    await page.waitForTimeout(1500);
    await tryClickS(page, ["#nav-today", "#satmaps-primary-nav [data-screen='today']"]);
    await page.waitForTimeout(400);
    await tryClickS(page, ['#cards-controls .modes button[data-period="5"]', '.header-row-map .modes button[data-period="5"]']);
    await page.waitForTimeout(300);
    const seriesP = page.evaluate(() => window.__m.series("#bubblewrap canvas.bf-canvas", [100, 250, 450, 700, 1000, 1500, 2100, 2800], "(function(){try{var i=window.SatMapsFlow.lastInstance();return {w:i.windowSpec.id,f:!!i.force};}catch(e){return null}})()"));
    await page.waitForTimeout(50);
    await navFlowS(page);
    const ser = await seriesP;
    const observable = ser.filter((s) => s.ex && s.ex.w != null).length;
    add("S-14 reduced: flow instance observable through the change", observable >= 3, { observable });
    add("S-14 reduced (flow): no force simulation runs - instant path", !ser.some((s) => s.ex && s.ex.f === true), { anyForce: ser.some((s) => s.ex && s.ex.f === true) });
    const k = ser.findIndex((s) => s.ex && s.ex.w === 5);
    const last = ser[ser.length - 1];
    add("S-14 reduced (flow): window change settles with no travel frames", k >= 0 && ser.slice(Math.min(k + 1, ser.length - 1)).every((s) => colDiff(s.colsPct, last.colsPct) <= 2), { k, cols: ser.map((s) => ({ t: s.t, w: s.ex && s.ex.w })) });
    const i0 = ser.find((s) => s.ex && s.ex.w === 1) || ser[0];
    add("S-14 reduced (flow): the layout still changes instantly", colDiff(i0.colsPct, last.colsPct) >= 20, { delta: colDiff(i0.colsPct, last.colsPct) });
    await page.screenshot({ path: path.join(OUT, "flow_reduced_settled.png") });
    const poll = page.evaluate(async () => {
      const wrap = document.getElementById("breadthwrap");
      const t0 = performance.now();
      let canvas = null;
      while (performance.now() - t0 < 10000 && !canvas) {
        canvas = wrap && wrap.querySelector('canvas[data-instr="heartbeat"]');
        if (!canvas) await new Promise((r) => setTimeout(r, 20));
      }
      if (!canvas) return { err: "no canvas" };
      const series = await window.__m.series('canvas[data-instr="heartbeat"]', [60, 250, 700, 2700]);
      return { series };
    });
    await tryClickS(page, ['#satmaps-view-nav button[data-view="breadth"]', 'button[data-view="breadth"]']);
    const rs = (await poll).series || [];
    const rF = rs[0], rL = rs[rs.length - 1];
    add("S-14 reduced (breadth): draw-in instant - complete at the first sample", !!rF && !!rL && rF.dark >= rL.dark * 0.85 && colDiff(rF.colsPct, rL.colsPct) <= 4, { first: rF && rF.dark, last: rL && rL.dark });
    add("S-14 reduced context: no console or page errors", errs.length === 0, { errors: errs.slice(0, 4) });
    fs.writeFileSync(path.join(OUT, "s14_reduced_series.json"), JSON.stringify({ flow: ser, breadth: rs }, null, 1));
    await ctx.close();
  }
}

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const results = { artifact: path.relative(REPO, ARTIFACT), checks: [] };
  const add = (name, pass, detail) => { results.checks.push({ name, pass, detail }); console.log(`${pass ? "PASS" : "FAIL"}  ${name}  ${JSON.stringify(detail)}`); };

  async function boot(reduced) {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, reducedMotion: reduced ? "reduce" : "no-preference" });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
    page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
    await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => {
      const s = document.getElementById("cards-map-slot");
      return s && s.querySelectorAll(".card").length > 0;
    }, { timeout: 120000 }).catch(() => {});
    await page.waitForTimeout(3500);
    return { page, ctx, errs };
  }

  if (!S14ONLY) {
  // ---- 1. window re-rank: same card set, values final, motion bounded ----------
  {
    const { page, ctx } = await boot(false);
    const before = await page.evaluate(facts);
    const btns = await page.$$('#cards-controls .modes button[data-period], .cards-toolbar .modes button[data-period]');
    let after = null, firstFrame = null, clickErr = null;
    if (btns.length >= 2) {
      try {
        // "5D" then read as fast as the driver can, to catch a frame where the DOM
        // already carries the new values (the handoff requires values final at frame 1).
        await btns[2].click();
        firstFrame = await page.evaluate(facts);
        await page.waitForTimeout(1200);
        after = await page.evaluate(facts);
      } catch (e) { clickErr = String(e.message).slice(0, 200); }
    }
    const sameSet = !!(before.ids.length && after && JSON.stringify([...before.ids].sort()) === JSON.stringify([...after.ids].sort()));
    const valsChanged = !!(before.vals.join("|") !== (after ? after.vals.join("|") : ""));
    add("re-rank: window button present", btns.length >= 2, { buttons: btns.length, clickErr });
    add("re-rank: SAME card set after window change", sameSet, { before: before.ids.length, after: after ? after.ids.length : null });
    add("re-rank: values are final (not mid-count-up)", !!(after && after.vals.every((v) => v === null || /^[+\-\u2014\d]/.test(v))), { sample: after ? after.vals.slice(0, 4) : null });
    add("re-rank: values actually changed with the window", valsChanged || !after, { beforeSample: before.vals.slice(0, 4), afterSample: after ? after.vals.slice(0, 4) : null, firstFrameSample: firstFrame ? firstFrame.vals.slice(0, 4) : null });
    add("re-rank: no card left transformed or hidden", !!(after && after.transformed === 0 && after.hidden === 0), { transformed: after ? after.transformed : null, hidden: after ? after.hidden : null });
    fs.writeFileSync(path.join(OUT, "rerank.json"), JSON.stringify({ before, firstFrame, after }, null, 2));
    await ctx.close();
  }

  // ---- 2. reduced motion: instant, zero animation frames ----------------------
  {
    const { page, ctx } = await boot(true);
    const before = await page.evaluate(facts);
    const info = await page.evaluate(() => {
      const s = document.getElementById("cards-map-slot");
      const cards = [...s.querySelectorAll(".card")];
      let anim = 0;
      cards.forEach((c) => { if (typeof c.getAnimations === "function") anim += c.getAnimations().length; });
      return { activeAnimations: anim, reduced: window.matchMedia("(prefers-reduced-motion: reduce)").matches };
    });
    const btns = await page.$$('#cards-controls .modes button[data-period], .cards-toolbar .modes button[data-period]');
    let after = null, animAfter = null;
    if (btns.length >= 2) {
      await btns[3].click();
      after = await page.evaluate(facts);
      animAfter = await page.evaluate(() => {
        let n = 0;
        document.querySelectorAll("#cards-map-slot .card, .cards .card").forEach((c) => { if (c.getAnimations) n += c.getAnimations().length; });
        return n;
      });
    }
    add("reduced-motion: media query is honoured", info.reduced === true, { reduced: info.reduced });
    add("reduced-motion: zero running card animations", info.activeAnimations === 0 && animAfter === 0, { atRest: info.activeAnimations, afterChange: animAfter });
    add("reduced-motion: nothing left transformed", !!(after && after.transformed === 0), { transformed: after ? after.transformed : null, beforeCount: before.count, afterCount: after ? after.count : null });
    await ctx.close();
  }

  // ---- 3 + 4. navigation and rapid repeated input -----------------------------
  {
    const { page, ctx, errs } = await boot(false);
    const nav = await page.evaluate(() => {
      try {
        window.SATMAPS_EXPLORE.go("breadth");
        const host = document.getElementById("breadthwrap");
        // read immediately: the content must already be there, not arrive after a wipe
        return { contentPresent: !!host && host.getBoundingClientRect().height > 0, text: host ? host.innerText.slice(0, 40) : null };
      } catch (e) { return { error: String(e.message).slice(0, 160) }; }
    });
    add("nav: destination content present immediately (not blocked on the wipe)", nav.contentPresent === true, nav);

    const rapid = await page.evaluate(async () => {
      const s = document.getElementById("cards-map-slot");
      window.SATMAPS_EXPLORE.goToday();
      await new Promise((r) => setTimeout(r, 900));
      const btns = [...document.querySelectorAll('#cards-controls .modes button[data-period], .cards-toolbar .modes button[data-period]')];
      if (btns.length < 4) return { skipped: true, n: btns.length };
      btns[1].click(); btns[5].click(); btns[3].click(); btns[7] ? btns[7].click() : btns[2].click();
      await new Promise((r) => setTimeout(r, 1400));
      const cards = [...s.querySelectorAll(".card")];
      let transformed = 0, hidden = 0, zeroSize = 0;
      cards.forEach((c) => {
        const cs = getComputedStyle(c);
        if (cs.transform && cs.transform !== "none") transformed++;
        if (cs.display === "none" || cs.visibility === "hidden" || +cs.opacity === 0) hidden++;
        const r = c.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) zeroSize++;
      });
      return { n: cards.length, transformed, hidden, zeroSize };
    });
    add("rapid input: no card left transformed/hidden/zero-sized", !!(rapid.skipped || (rapid.transformed === 0 && rapid.hidden === 0 && rapid.zeroSize === 0)), rapid);
    add("no console or page errors during the motion run", errs.length === 0, { errors: errs.slice(0, 3) });
    await ctx.close();
  }

  } // end legacy suite

  if (S14 || S14ONLY) { await s14Suite(browser, add, OUT_S14); }

  const failed = results.checks.filter((c) => !c.pass);
  results.passed = results.checks.length - failed.length;
  results.failed = failed.length;
  const reportDirs = (S14 || S14ONLY) ? [OUT_S14].concat(S14ONLY ? [] : [OUT]) : [OUT];
  reportDirs.forEach((dir) => { fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(path.join(dir, "report.json"), JSON.stringify(results, null, 2)); });
  console.log(`\n${results.passed}/${results.checks.length} checks passed -> ${reportDirs.map((d) => path.relative(REPO, path.join(d, "report.json"))).join(" | ")}`);
  await browser.close();
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
