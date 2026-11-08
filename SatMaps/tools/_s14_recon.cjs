/* tools/_s14_recon.cjs — throwaway S-14 recon probe (read-only on product).
 * Purpose: learn the real selectors / mount timings / effect signals inside the
 * artifact BEFORE extending tools/sb_motion.cjs with S-14 effect checks.
 * CLI: node tools/_s14_recon.cjs <artifact.html> [outdir]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const FILE = process.argv[2] || "market_map_preview_visual_v1_flow_mobile_key_20261001.html";
const ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14/recon");
fs.mkdirSync(OUT, { recursive: true });

const out = { artifact: path.relative(REPO, ARTIFACT), phases: {}, errors: [] };
const errs = [];

// in-page sampler factory + series runner, injected as strings
const HELPERS = `
  window.__recon = {
    sampler: function (sel) {
      const c = document.querySelector(sel);
      if (!c) return null;
      const w = c.width, h = c.height, ctx = c.getContext("2d");
      return function () {
        let d;
        try { d = ctx.getImageData(0, 0, w, h).data; } catch (e) { return { err: String(e).slice(0,80) }; }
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
    series: function (sampleFn, deltas) {
      const s = sampleFn;
      const t0 = performance.now(); const res = [];
      let i = 0;
      return new Promise(function (resolve) {
        function step() {
          if (i >= deltas.length) return resolve(res);
          const d = deltas[i++];
          setTimeout(function () {
            res.push(Object.assign({ t: Math.round(performance.now() - t0) }, s()));
            step();
          }, Math.max(0, t0 + d - performance.now()));
        }
        step();
      });
    },
    row: function (sel, x, y, w) {
      const c = document.querySelector(sel); if (!c) return null;
      const ctx = c.getContext("2d");
      let d; try { d = ctx.getImageData(x, y, w, 1).data; } catch (e) { return { err: String(e).slice(0,80) }; }
      const v = []; for (let i = 0; i < w; i++) v.push(Math.round(d[i*4]*0.299 + d[i*4+1]*0.587 + d[i*4+2]*0.114));
      return v;
    },
    band: function (sel, x, y, w, hh) {
      const c = document.querySelector(sel); if (!c) return null;
      const ctx = c.getContext("2d");
      let d; try { d = ctx.getImageData(x, y, w, hh).data; } catch (e) { return { err: String(e).slice(0,80) }; }
      let ink = 0, mid = 0, paper = 0, n = 0;
      for (let i = 0; i < d.length; i += 4) {
        const lum = d[i]*0.299 + d[i+1]*0.587 + d[i+2]*0.114;
        if (lum < 160) ink++; else if (lum < 245) mid++; else paper++;
        n++;
      }
      return { inkFrac: +(ink/n).toFixed(3), midFrac: +(mid/n).toFixed(3), paperFrac: +(paper/n).toFixed(3) };
    }
  };
`;

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();

  async function boot(reduced) {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, reducedMotion: reduced ? "reduce" : "no-preference" });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errs.push("PAGEERR " + String(e.message).slice(0, 240)));
    page.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE " + m.text().slice(0, 240)); });
    await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
    await page.waitForTimeout(4500);
    await page.evaluate(HELPERS);
    return { page, ctx };
  }

  // ---------- P0: pre-nav state ----------
  {
    const { page, ctx } = await boot(false);
    out.phases.p0 = await page.evaluate(() => {
      const hdr = document.querySelectorAll(".header-row-map .modes button[data-period]");
      const cards = document.querySelectorAll("#cards-controls .modes button[data-period]");
      const vis = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return { rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)], display: cs.display, vis: cs.visibility }; };
      return {
        headerPeriods: hdr.length, cardsPeriods: cards.length,
        headerFirst: vis(hdr[0]), header5: vis(document.querySelector('.header-row-map .modes button[data-period="5"]')),
        breadthwrapChildren: (document.getElementById("breadthwrap") || { children: [] }).children.length,
        bubbleChildren: (document.getElementById("bubblewrap") || { children: [] }).children.length,
        mapSlotChildren: (document.getElementById("cards-map-slot") || { children: [] }).children.length,
        moreMenuItems: [...document.querySelectorAll("#nav-more-menu [data-screen]")].map((b) => b.getAttribute("data-screen")),
        viewNavButtons: [...document.querySelectorAll("#satmaps-view-nav button[data-view]")].map((b) => b.getAttribute("data-view")),
        flowApi: !!(window.SatMapsFlow && window.SatMapsFlow.setWindow || window.SatMapsFlow),
        flowApiKeys: window.SatMapsFlow ? Object.keys(window.SatMapsFlow).slice(0, 60) : null,
        stateView: (typeof STATE !== "undefined" && STATE && STATE.view) || null,
        statePeriod: (typeof STATE !== "undefined" && STATE && STATE.period) || null,
      };
    });
    await ctx.close();
  }

  // ---------- P1: FLOW via More menu ----------
  {
    const { page, ctx } = await boot(false);
    let navHow = "more-menu";
    try {
      await page.click("#nav-more", { timeout: 4000 });
      await page.waitForTimeout(300);
      const item = await page.$('#nav-more-menu [data-screen="flow"]');
      if (item) await item.click({ timeout: 4000 });
      else { navHow = "go-fallback"; await page.evaluate(() => window.SATMAPS_EXPLORE.go("flow")); }
    } catch (e) {
      navHow = "go-fallback(err)";
      await page.evaluate(() => window.SATMAPS_EXPLORE.go("flow"));
    }
    await page.waitForTimeout(1500);
    out.phases.p1 = await page.evaluate((how) => {
      const wrap = document.getElementById("bubblewrap");
      const cv = wrap && wrap.querySelector("canvas.bf-canvas");
      const r = wrap && wrap.getBoundingClientRect();
      return {
        navHow: how,
        wrapDisplay: wrap && getComputedStyle(wrap).display,
        wrapRect: r ? [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)] : null,
        canvas: cv ? { w: cv.width, h: cv.height, rect: (function () { const q = cv.getBoundingClientRect(); return [Math.round(q.x), Math.round(q.y), Math.round(q.width), Math.round(q.height)]; })() } : null,
        flowApi: !!window.SatMapsFlow, stateView: (typeof STATE !== "undefined" && STATE.view) || null,
        statePeriod: (typeof STATE !== "undefined" && STATE.period) || null,
      };
    }, navHow);

    // rest stability of the flow canvas
    out.phases.p1.rest = await page.evaluate(async () => {
      const s = window.__recon.sampler("#bubblewrap canvas.bf-canvas");
      if (!s) return { err: "no canvas" };
      const a = s();
      await new Promise((r) => setTimeout(r, 400));
      const b = s();
      const d = (a.colsPct || []).reduce((acc, v, i) => acc + Math.abs(v - (b.colsPct || [])[i]), 0);
      return { a: a.colsPct, b: b.colsPct, colDelta: d, darkA: a.dark, darkB: b.dark };
    });

    // click period 5D (real header button)
    let clickHow = "header";
    try { await page.click('.header-row-map .modes button[data-period="5"]', { timeout: 4000 }); }
    catch (e) { clickHow = "cards"; await page.click('#cards-controls .modes button[data-period="5"]', { timeout: 4000 }); }
    out.phases.p1.force = await page.evaluate((how) => {
      const s = window.__recon.sampler("#bubblewrap canvas.bf-canvas");
      return window.__recon.series(s, [80, 180, 320, 600, 1000, 1600, 2400, 2750]).then((series) => ({ how, series: series.map((x) => ({ t: x.t, cols: x.colsPct, dark: x.dark })) }));
    }, clickHow);
    out.phases.p1.afterPeriod = await page.evaluate(() => (typeof STATE !== "undefined" && STATE.period) || null);
    await ctx.close();
  }

  // ---------- P2: MAP ----------
  {
    const { page, ctx } = await boot(false);
    let navHow = "viewnav";
    try { await page.click('#satmaps-view-nav button[data-view="map"]', { timeout: 5000 }); }
    catch (e) { navHow = "go-fallback"; await page.evaluate(() => window.SATMAPS_EXPLORE.go("market")); }
    await page.waitForTimeout(1800);
    out.phases.p2 = await page.evaluate((how) => {
      const slot = document.getElementById("cards-map-slot");
      const cv = document.querySelector("canvas.hm-canvas");
      return {
        navHow: how,
        slotDisplay: slot && getComputedStyle(slot).display,
        hasCanvas: !!cv, canvas: cv ? { w: cv.width, h: cv.height } : null,
        hmApi: window.SatMapsHeatmap ? Object.keys(window.SatMapsHeatmap).slice(0, 40) : null,
        stateView: (typeof STATE !== "undefined" && STATE.view) || null,
      };
    }, navHow);
    out.phases.p2.rest = await page.evaluate(async () => {
      const s = window.__recon.sampler("canvas.hm-canvas");
      if (!s) return { err: "no canvas" };
      const a = s(); await new Promise((r) => setTimeout(r, 400)); const b = s();
      const d = (a.colsPct || []).reduce((acc, v, i) => acc + Math.abs(v - (b.colsPct || [])[i]), 0);
      return { colDelta: d };
    });
    let clickHow = "header";
    try { await page.click('.header-row-map .modes button[data-period="14"]', { timeout: 4000 }); }
    catch (e) { clickHow = "cards"; try { await page.click('#cards-controls .modes button[data-period="14"]', { timeout: 4000 }); } catch (e2) { clickHow = "err:" + String(e2.message).slice(0, 60); } }
    out.phases.p2.wave = await page.evaluate((how) => {
      const s = window.__recon.sampler("canvas.hm-canvas");
      return window.__recon.series(s, [60, 160, 400, 900, 1150]).then((series) => ({ how, series: series.map((x) => ({ t: x.t, cols: x.colsPct, dark: x.dark })) }));
    }, clickHow);
    await ctx.close();
  }

  // ---------- P3: BREADTH draw-in (first mount) ----------
  {
    const { page, ctx } = await boot(false);
    const pre = await page.evaluate(() => (document.getElementById("breadthwrap") || { children: [] }).children.length);
    // start the poller BEFORE navigating
    const poll = page.evaluate(async () => {
      const wrap = document.getElementById("breadthwrap");
      const t0 = performance.now();
      let canvas = null;
      while (performance.now() - t0 < 10000 && !canvas) {
        canvas = wrap && wrap.querySelector('canvas[data-instr="heartbeat"]');
        if (!canvas) await new Promise((r) => setTimeout(r, 25));
      }
      if (!canvas) return { err: "no heartbeat canvas within 10s" };
      const mountMs = Math.round(performance.now() - t0);
      const s = window.__recon.sampler('canvas[data-instr="heartbeat"]');
      const series = await window.__recon.series(s, [60, 250, 550, 1000, 1500, 2000, 2500, 3000, 3600]);
      const canvases = [...wrap.querySelectorAll("canvas")].map((c) => ({ cls: c.className, instr: c.getAttribute("data-instr"), w: c.width, h: c.height }));
      return { mountMs, series: series.map((x) => ({ t: x.t, cols: x.colsPct, dark: x.dark, total: x.n })), canvases };
    });
    let navHow = "viewnav";
    try { await page.click('#satmaps-view-nav button[data-view="breadth"]', { timeout: 5000 }); }
    catch (e) { navHow = "go-fallback"; await page.evaluate(() => window.SATMAPS_EXPLORE.go("breadth")); }
    out.phases.p3 = { preWrapChildren: pre, navHow, drawin: await poll };
    // halftone patch at rest
    await page.waitForTimeout(1200);
    out.phases.p3.halftone = await page.evaluate(() => {
      const c = document.querySelector('canvas[data-instr="heartbeat"]');
      if (!c) return { err: "no canvas" };
      const w = c.width, h = c.height;
      const bandX = Math.round(w * 0.35), bandY = Math.round(h * 0.35), bw = 140, bh = 40;
      const frac = window.__recon.band('canvas[data-instr="heartbeat"]', bandX, bandY, bw, bh);
      const rowVals = window.__recon.row('canvas[data-instr="heartbeat"]', bandX, bandY + 20, 80);
      return { w, h, band: frac, rowVals };
    });
    out.phases.p3.api = await page.evaluate(() => ({ breadthApi: window.SatMapsBreadthCommand ? Object.keys(window.SatMapsBreadthCommand).slice(0, 50) : null }));
    await ctx.close();
  }

  // ---------- P4: BREADTH reduced-motion (instant) ----------
  {
    const { page, ctx } = await boot(true);
    const poll = page.evaluate(async () => {
      const wrap = document.getElementById("breadthwrap");
      const t0 = performance.now();
      let canvas = null;
      while (performance.now() - t0 < 10000 && !canvas) {
        canvas = wrap && wrap.querySelector('canvas[data-instr="heartbeat"]');
        if (!canvas) await new Promise((r) => setTimeout(r, 25));
      }
      if (!canvas) return { err: "no canvas" };
      const s = window.__recon.sampler('canvas[data-instr="heartbeat"]');
      const series = await window.__recon.series(s, [80, 300, 800, 2600]);
      return { series: series.map((x) => ({ t: x.t, cols: x.colsPct, dark: x.dark })) };
    });
    try { await page.click('#satmaps-view-nav button[data-view="breadth"]', { timeout: 5000 }); }
    catch (e) { await page.evaluate(() => window.SATMAPS_EXPLORE.go("breadth")); }
    out.phases.p4 = { reduced: await poll };
    await ctx.close();
  }

  out.errors = errs.slice(0, 20);
  fs.writeFileSync(path.join(OUT, "recon.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
