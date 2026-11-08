/* tools/_s14_recon2.cjs — take 2, failure-proof. Learns: flow window-change path
 * (period set on Today, then return to Flow), map period on-screen, breadth first
 * mount draw-in, all with visibility dumps. Read-only on product.
 * CLI: node tools/_s14_recon2.cjs <artifact.html> [outdir]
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14/recon2");
fs.mkdirSync(OUT, { recursive: true });

const out = { artifact: path.relative(REPO, ARTIFACT), phases: {}, errors: [] };
const errs = [];
const save = () => fs.writeFileSync(path.join(OUT, "recon2.json"), JSON.stringify(out, null, 1));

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
    series: function (sel, deltas, extra) {
      const s = window.__recon.sampler(sel); if (!s) return Promise.resolve({ err: "no canvas " + sel });
      const t0 = performance.now(); const res = []; let i = 0;
      const ex = extra || null;
      return new Promise(function (resolve) {
        function step() {
          if (i >= deltas.length) return resolve(res);
          const d = deltas[i++];
          setTimeout(function () {
            let e = null;
            if (ex) { try { e = eval(ex); } catch (err) { e = "err"; } }
            res.push(Object.assign({ t: Math.round(performance.now() - t0) }, s(), e ? { ex: e } : {}));
            step();
          }, Math.max(0, t0 + d - performance.now()));
        }
        step();
      });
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
    },
    row: function (sel, x, y, w) {
      const c = document.querySelector(sel); if (!c) return null;
      const ctx = c.getContext("2d");
      let d; try { d = ctx.getImageData(x, y, w, 1).data; } catch (e) { return { err: String(e).slice(0,80) }; }
      const v = []; for (let i = 0; i < w; i++) v.push(Math.round(d[i*4]*0.299 + d[i*4+1]*0.587 + d[i*4+2]*0.114));
      return v;
    }
  };
`;

async function tryClick(page, selectors, label) {
  for (const sel of selectors) {
    try {
      const n = await page.locator(sel).count();
      if (!n) continue;
      try { await page.locator(sel).first().click({ timeout: 2500 }); return { ok: true, how: "mouse:" + sel }; }
      catch (e) {
        const done = await page.evaluate((s) => { const el = document.querySelector(s); if (!el) return false; el.click(); return true; }, sel);
        if (done) return { ok: true, how: "dom:" + sel };
      }
    } catch (e) { /* next */ }
  }
  errs.push("tryClick failed " + label);
  return { ok: false, how: "none:" + label };
}

async function boot(browser, reduced) {
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, reducedMotion: reduced ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errs.push("PAGEERR " + String(e.message).slice(0, 240)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE " + m.text().slice(0, 240)); });
  await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(4500);
  await page.evaluate(HELPERS);
  return { page, ctx };
}

async function navFlow(page) {
  try {
    await page.click("#nav-more", { timeout: 3000 });
    await page.waitForTimeout(250);
    const item = await page.$('#nav-more-menu [data-screen="flow"]');
    if (item) { try { await item.click({ timeout: 2500 }); return "more:mouse"; } catch (e) { await page.evaluate(() => { const b = document.querySelector('#nav-more-menu [data-screen="flow"]'); if (b) b.click(); }); return "more:dom"; } }
  } catch (e) { /* fallthrough */ }
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("flow"));
  return "go";
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();

  // ---------- P1: FLOW — period set on Today, re-enter Flow ----------
  {
    const { page, ctx } = await boot(browser, false);
    const how1 = await navFlow(page);
    await page.waitForTimeout(1800);
    out.phases.p1 = { navHow: how1 };
    out.phases.p1.state = await page.evaluate(() => {
      const wrap = document.getElementById("bubblewrap");
      const cv = wrap && wrap.querySelector("canvas.bf-canvas");
      let inst = null;
      try { inst = window.SatMapsFlow && window.SatMapsFlow.lastInstance ? window.SatMapsFlow.lastInstance() : null; } catch (e) {}
      return {
        wrapDisplay: wrap && getComputedStyle(wrap).display,
        canvas: cv ? { w: cv.width, h: cv.height } : null,
        inst: inst ? { windowId: inst.windowSpec && inst.windowSpec.id, rows: inst.rows && inst.rows.length, particles: inst.particles && inst.particles.length, force: !!inst.force, alive: !!inst.alive } : null,
        statePeriod: (typeof STATE !== "undefined" && STATE.period) || null,
        stateView: (typeof STATE !== "undefined" && STATE.view) || null,
      };
    });
    out.phases.p1.rest = await page.evaluate(async () => {
      const s = window.__recon.sampler("#bubblewrap canvas.bf-canvas");
      if (!s) return { err: "no canvas" };
      const a = s(); await new Promise((r) => setTimeout(r, 400)); const b = s();
      const d = (a.colsPct || []).reduce((acc, v, i) => acc + Math.abs(v - (b.colsPct || [])[i]), 0);
      return { colDelta: d };
    });
    // to Today, click 5D (visible there), then back to Flow with sampling armed
    out.phases.p1.toToday = await tryClick(page, ["#nav-today", "#satmaps-primary-nav [data-screen='today']"], "nav-today");
    await page.waitForTimeout(500);
    out.phases.p1.periodClick = await tryClick(page, ['#cards-controls .modes button[data-period="5"]', '.header-row-map .modes button[data-period="5"]'], "period-5");
    await page.waitForTimeout(400);
    out.phases.p1.afterPeriod = await page.evaluate(() => (typeof STATE !== "undefined" && STATE.period) || null);
    // arm the series BEFORE clicking back to flow
    const seriesP = page.evaluate(() => {
      return window.__recon.series("#bubblewrap canvas.bf-canvas", [40, 120, 240, 420, 700, 1100, 1600, 2200, 2800, 3350], "(function(){try{var i=window.SatMapsFlow.lastInstance();return {w:i.windowSpec.id, f:!!i.force, fa:i.force?!!i.force.active:null};}catch(e){return null}})()");
    });
    await page.waitForTimeout(60);
    out.phases.p1.backHow = await navFlow(page);
    out.phases.p1.force = await seriesP;
    out.phases.p1.afterAll = await page.evaluate(() => {
      let inst = null; try { inst = window.SatMapsFlow.lastInstance(); } catch (e) {}
      return { period: (typeof STATE !== "undefined" && STATE.period) || null, force: inst ? !!inst.force : null, windowId: inst && inst.windowSpec ? inst.windowSpec.id : null };
    });
    save();
    await ctx.close();
  }

  // ---------- P2: MAP — period click on-screen ----------
  {
    const { page, ctx } = await boot(browser, false);
    out.phases.p2 = {};
    out.phases.p2.nav = await tryClick(page, ['#satmaps-view-nav button[data-view="map"]'], "nav-map");
    await page.waitForTimeout(1600);
    out.phases.p2.state = await page.evaluate(() => {
      const cv = document.querySelector("canvas.hm-canvas");
      const slot = document.getElementById("cards-map-slot");
      const hero = document.getElementById("cards-hero");
      const per = document.querySelector('#cards-controls .modes button[data-period="14"]');
      const pr = per && per.getBoundingClientRect();
      return {
        heroDisplay: hero && getComputedStyle(hero).display,
        slotKids: slot && slot.children.length,
        canvas: cv ? { w: cv.width, h: cv.height } : null,
        period14: pr ? { rect: [Math.round(pr.x), Math.round(pr.y), Math.round(pr.width), Math.round(pr.height)], display: getComputedStyle(per).display } : null,
        hmApiKeys: window.SatMapsHeatmap ? Object.keys(window.SatMapsHeatmap) : null,
        stateView: (typeof STATE !== "undefined" && STATE.view) || null,
      };
    });
    out.phases.p2.rest = await page.evaluate(async () => {
      const s = window.__recon.sampler("canvas.hm-canvas");
      if (!s) return { err: "no canvas" };
      const a = s(); await new Promise((r) => setTimeout(r, 400)); const b = s();
      const d = (a.colsPct || []).reduce((acc, v, i) => acc + Math.abs(v - (b.colsPct || [])[i]), 0);
      return { colDelta: d };
    });
    const seriesP = page.evaluate(() => window.__recon.series("canvas.hm-canvas", [40, 100, 170, 260, 420, 700, 1000, 1300, 1600]));
    await page.waitForTimeout(50);
    out.phases.p2.click = await tryClick(page, ['#cards-controls .modes button[data-period="14"]'], "period-14");
    out.phases.p2.wave = await seriesP;
    out.phases.p2.after = await page.evaluate(() => (typeof STATE !== "undefined" && STATE.period) || null);
    save();
    await ctx.close();
  }

  // ---------- P3: BREADTH first-mount draw-in + halftone ----------
  {
    const { page, ctx } = await boot(browser, false);
    const pre = await page.evaluate(() => (document.getElementById("breadthwrap") || { children: [] }).children.length);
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
      const series = await window.__recon.series('canvas[data-instr="heartbeat"]', [50, 200, 450, 800, 1200, 1700, 2200, 2700, 3300, 3900]);
      const canvases = [...wrap.querySelectorAll("canvas")].map((c) => ({ cls: c.className, instr: c.getAttribute("data-instr"), w: c.width, h: c.height }));
      return { mountMs, series: series.map((x) => ({ t: x.t, cols: x.colsPct, dark: x.dark })), canvases };
    });
    let navHow = "viewnav";
    try { await page.click('#satmaps-view-nav button[data-view="breadth"]', { timeout: 5000 }); }
    catch (e) { navHow = "go-fallback"; await page.evaluate(() => window.SATMAPS_EXPLORE.go("breadth")); }
    out.phases.p3 = { preWrapChildren: pre, navHow, drawin: await poll };
    await page.waitForTimeout(1300);
    out.phases.p3.halftone = await page.evaluate(() => {
      const c = document.querySelector('canvas[data-instr="heartbeat"]');
      if (!c) return { err: "no canvas" };
      const w = c.width, h = c.height;
      const bx = Math.round(w * 0.35), by = Math.round(h * 0.35);
      return {
        w, h,
        band: window.__recon.band('canvas[data-instr="heartbeat"]', bx, by, 140, 40),
        rowVals: window.__recon.row('canvas[data-instr="heartbeat"]', bx, by + 20, 80),
      };
    });
    out.phases.p3.api = await page.evaluate(() => (window.SatMapsBreadthCommand ? Object.keys(window.SatMapsBreadthCommand) : null));
    save();
    await ctx.close();
  }

  // ---------- P4: BREADTH reduced motion ----------
  {
    const { page, ctx } = await boot(browser, true);
    const poll = page.evaluate(async () => {
      const wrap = document.getElementById("breadthwrap");
      const t0 = performance.now();
      let canvas = null;
      while (performance.now() - t0 < 10000 && !canvas) {
        canvas = wrap && wrap.querySelector('canvas[data-instr="heartbeat"]');
        if (!canvas) await new Promise((r) => setTimeout(r, 20));
      }
      if (!canvas) return { err: "no canvas" };
      const series = await window.__recon.series('canvas[data-instr="heartbeat"]', [60, 250, 700, 2700]);
      return { series: series.map((x) => ({ t: x.t, cols: x.colsPct, dark: x.dark })) };
    });
    try { await page.click('#satmaps-view-nav button[data-view="breadth"]', { timeout: 5000 }); }
    catch (e) { await page.evaluate(() => window.SATMAPS_EXPLORE.go("breadth")); }
    out.phases.p4 = { reduced: await poll };
    save();
    await ctx.close();
  }

  out.errors = errs.slice(0, 30);
  save();
  console.log(JSON.stringify(out, null, 1).slice(0, 14000));
  await browser.close();
})().catch((e) => { try { out.errors = errs.slice(0, 30); out.crash = String(e).slice(0, 400); save(); } catch (_) {} console.error(e); process.exit(1); });
