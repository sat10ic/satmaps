#!/usr/bin/env node
/* chart43 probe — master §4.3 "Layers: defaults and visuals" (SatMaps Part A tail).
 *
 * Runs the SAME check set twice against the CURRENT artifact
 * (market_map_2026-09-22.html, embedded app):
 *   --only old  → the artifact's own inlined chart_tv.js          [control]
 *   --only new  → the edited ui/js/chart_tv.js injected over it   [candidate]
 * (default: both, merged into one report.json)
 *
 * Every number in the report is machine-measured on the rendered surface: DOM
 * reads, the engine's own coordinate math, canvas getImageData over ALL canvases
 * inside #cw-tv-container, and decoded PNG crops of the pills (zlib inflate +
 * unfilter, no image library).
 *
 * Plain foreground run:  node tools/_chart43_probe.cjs
 * Output:                views/build_checkpoints/chart43/report.json (+ PNGs)
 */
"use strict";
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const crypto = require("crypto");
const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT_PATH);

const HERE = path.resolve(__dirname, "..");
const ARTIFACT = "market_map_2026-09-22.html";
const HTML_PATH = path.join(HERE, ARTIFACT);
const FILE_URL = "file:///" + HTML_PATH.replace(/\\/g, "/");
const OUT_DIR = path.join(HERE, "views", "build_checkpoints", "chart43");
const CHART_SRC = path.join(HERE, "ui", "js", "chart_tv.js");
const CSS_SRC = path.join(HERE, "ui", "css", "app.css");
const SHELL_SRC = path.join(HERE, "ui", "html", "shell.html");

/* The artifact embeds the shell markup + app.css as they were at build time, so a
 * candidate run has to carry the edited shell.html / app.css the same way it carries
 * chart_tv.js: the pill classes are parsed out of ui/html/shell.html and applied to
 * the DOM, the stylesheet is injected as a <style> block, and the shell's own
 * localStorage seed (tight zones off) is executed verbatim. */
function pillStatesFromShell() {
  const src = fs.readFileSync(SHELL_SRC, "utf8");
  const out = {};
  const re = /<button[^>]*class="cw-pill([^"]*)"[^>]*data-layer="([^"]+)"/g;
  let m;
  while ((m = re.exec(src))) out[m[2]] = /active/.test(m[1]);
  return out;
}
const SHELL_SEED = /localStorage\.setItem\("satmaps_tightzones",\s*"false"\)/.test(fs.readFileSync(SHELL_SRC, "utf8"));

const onlyIdx = process.argv.indexOf("--only");
const ONLY = onlyIdx >= 0 ? process.argv[onlyIdx + 1] : "both";

/* ------------------------------------------------------------------ PNG read */
function decodePNG(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error("not a PNG");
  let pos = 8, w = 0, h = 0, bitDepth = 0, colorType = 0, interlace = 0;
  const idat = [];
  while (pos + 8 <= buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString("ascii", pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (type === "IHDR") {
      w = data.readUInt32BE(0); h = data.readUInt32BE(4);
      bitDepth = data[8]; colorType = data[9]; interlace = data[12];
    } else if (type === "IDAT") idat.push(data);
    else if (type === "IEND") break;
    pos += 12 + len;
  }
  if (bitDepth !== 8) throw new Error("bit depth " + bitDepth + " unsupported");
  if (interlace !== 0) throw new Error("interlaced PNG unsupported");
  const ch = colorType === 6 ? 4 : colorType === 2 ? 3 : colorType === 0 ? 1 : 0;
  if (!ch) throw new Error("color type " + colorType + " unsupported");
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
  return {
    w: w, h: h, ch: ch,
    px(x, y) {
      const i = y * stride + x * ch;
      return [out[i], out[i + 1], out[i + 2], ch === 4 ? out[i + 3] : 255];
    },
  };
}
const near = (px, c, tol) => Math.abs(px[0] - c[0]) <= tol && Math.abs(px[1] - c[1]) <= tol && Math.abs(px[2] - c[2]) <= tol;

/* in-page helper bundle (installed on every page) */
const HELPERS = `
window.__C43 = {
  eng: function () { try { return (typeof WORKSPACE_TV_CHART !== "undefined") ? WORKSPACE_TV_CHART : null; } catch (e) { return null; } },
  container: function () { return document.getElementById("cw-tv-container"); },
  dpr: function () { return window.devicePixelRatio || 1; },
  canvases: function () {
    var c = this.container(); if (!c) return [];
    return Array.prototype.slice.call(c.querySelectorAll("canvas")).map(function (cv, i) {
      var r = cv.getBoundingClientRect();
      return { i: i, cls: String(cv.className || ""), w: cv.width, h: cv.height,
               x: Math.round(r.left), y: Math.round(r.top), cw: Math.round(r.width), ch: Math.round(r.height), cv: cv };
    });
  },
  // scan every canvas pixel once; fn(cx, cy, r, g, b, a) in CONTAINER coords
  scan: function (fn) {
    var c = this.container(); if (!c) return 0;
    var base = c.getBoundingClientRect(), n = 0, list = this.canvases();
    for (var k = 0; k < list.length; k++) {
      var info = list[k], ctx = null;
      try { ctx = info.cv.getContext("2d"); } catch (e) { continue; }
      if (!ctx || !info.w || !info.h) continue;
      var d;
      try { d = ctx.getImageData(0, 0, info.w, info.h); } catch (e) { continue; }
      var px = d.data;
      for (var yy = 0; yy < info.h; yy++) {
        for (var xx = 0; xx < info.w; xx++) {
          var o = (yy * info.w + xx) * 4, a = px[o + 3];
          if (!a) continue;
          if (fn(Math.round(info.x - base.left + xx), Math.round(info.y - base.top + yy), px[o], px[o + 1], px[o + 2], a)) n++;
        }
      }
    }
    return n;
  },
  rect: function (el) { if (!el) return null; var r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, r: r.right, b: r.bottom }; },
  pills: function () {
    var out = {};
    ["ema", "base", "plan", "vol", "grid", "tightzones", "rmvstrip", "squeezedots", "donchian20"].forEach(function (k) {
      var b = document.querySelector('.cw-pill[data-layer="' + k + '"]');
      out[k] = b ? { active: b.classList.contains("active"), rect: window.__C43.rect(b),
                     glyph: (getComputedStyle(b, "::before") || {}).content || null, text: (b.textContent || "").trim() } : null;
    });
    return out;
  },
  layers: function () { var e = this.eng(); return e ? Object.assign({}, e.activeLayers) : null; },
  candleRects: function () {
    var e = this.eng(); if (!e || !e.chart || !e.candleData) return null;
    var ts = e.chart.timeScale(), bs = ((ts.options() || {}).barSpacing) || 6, half = Math.max(1, bs * 0.5), out = [];
    for (var i = 0; i < e.candleData.length; i++) {
      var c = e.candleData[i], xc = ts.logicalToCoordinate(i);
      var yh = e.candleSeries.priceToCoordinate(c.high), yl = e.candleSeries.priceToCoordinate(c.low);
      var yo = e.candleSeries.priceToCoordinate(c.open), yc = e.candleSeries.priceToCoordinate(c.close);
      if (xc == null || yh == null || yl == null) continue;
      out.push({ i: i, x: xc - half, x2: xc + half,
                 hi: Math.min(yh, yl), lo: Math.max(yh, yl),
                 bodyHi: Math.min(yo, yc), bodyLo: Math.max(yo, yc), barSpacing: bs });
    }
    return out;
  },
  levelYs: function () {
    var e = this.eng(); if (!e || !e.currentStock) return null;
    var r = e.currentStock, p = function (v) { return (v === null || v === undefined) ? null : e.candleSeries.priceToCoordinate(Number(v)); };
    var ind = e.lastIndicators || {}, val = function (o) { return (o && typeof o === "object") ? o.value : o; };
    var lv = e.lastPlan || null;
    return {
      baseHi: p(r.baseHi), baseLo: p(r.baseLo),
      pivot: lv ? p(lv.pivot) : null, stop: lv ? p(lv.stop) : null, target: lv ? p(lv.target) : null,
      ema10: p(val(ind.ema10)), ema20: p(val(ind.ema20)), avwap: p(val(ind.avwap)),
      prices: { baseHi: r.baseHi, baseLo: r.baseLo, pivot: lv ? lv.pivot : null, stop: lv ? lv.stop : null,
                target: lv ? lv.target : null, ema10: val(ind.ema10), ema20: val(ind.ema20), avwap: val(ind.avwap) },
    };
  },
  // scan ONLY the painter's own overlay canvas (class tv-base-box-overlay). The
  // level tags + hatch live there, so nothing the library paints on ITS canvases
  // (tinted last-value chips, axis ticks) can pollute a chip measurement.
  scanOverlay: function (fn) {
    var c = this.container(); if (!c) return 0;
    var base = c.getBoundingClientRect();
    var cv = c.querySelector("canvas.tv-base-box-overlay");
    if (!cv) return 0;
    var r = cv.getBoundingClientRect();
    var ox = Math.round(r.left - base.left), oy = Math.round(r.top - base.top);
    var ctx = cv.getContext("2d");
    var d = ctx.getImageData(0, 0, cv.width, cv.height), px = d.data, n = 0;
    for (var yy = 0; yy < cv.height; yy++) {
      for (var xx = 0; xx < cv.width; xx++) {
        var o = (yy * cv.width + xx) * 4, a = px[o + 3];
        if (!a) continue;
        if (fn(ox + xx, oy + yy, px[o], px[o + 1], px[o + 2], a)) n++;
      }
    }
    return n;
  },
  axisWidth: function () {
    var e = this.eng();
    try { var w = (e && e.priceAxisWidth) ? e.priceAxisWidth() : 0; if (w) return w; } catch (err) {}
    // control engines have no priceAxisWidth(): the narrow canvas flush right inside
    // the container IS the price axis (60px wide in the workspace)
    var list = this.canvases(), c = this.container();
    if (!c) return 0;
    var best = 0;
    for (var i = 0; i < list.length; i++) {
      var info = list[i];
      if (info.cw > 20 && info.cw < 120 && info.cw < c.clientWidth * 0.4 && info.cw > best) best = info.cw;
    }
    return best;
  },
  // the five level colours the price lines / level tags use
  isLevelInk: function (r, g, b) {
    var C = [[56, 189, 248], [239, 68, 68], [16, 185, 129], [245, 158, 11], [45, 212, 191]];
    for (var i = 0; i < C.length; i++) {
      if (Math.abs(r - C[i][0]) <= 30 && Math.abs(g - C[i][1]) <= 30 && Math.abs(b - C[i][2]) <= 30) return true;
    }
    return false;
  },
  // tight classifier for the STACKED CHIPS ONLY: the chips paint their border/text
  // with the exact level colours, while the library's own tinted last-value chips
  // (#00e0a4 / #ff4d6a families) sit ~16 units away - tolerance 10 separates them
  isChipInk: function (r, g, b) {
    var C = [[56, 189, 248], [239, 68, 68], [16, 185, 129], [245, 158, 11], [45, 212, 191]];
    for (var i = 0; i < C.length; i++) {
      if (Math.abs(r - C[i][0]) <= 10 && Math.abs(g - C[i][1]) <= 10 && Math.abs(b - C[i][2]) <= 10) return true;
    }
    return false;
  },
};
`;

const DEFAULT_WAIT = 900;
const wait = (page, ms) => page.waitForTimeout(ms);

async function openWorkspace(page, sym) {
  await page.evaluate((s) => { openChartWorkspace(s); }, sym);
  await page.waitForFunction(() => {
    const d = document.getElementById("chart-workspace");
    const c = document.getElementById("cw-tv-container");
    return !!(d && d.open && c && c.querySelector("canvas") && window.__C43 && window.__C43.eng());
  }, null, { timeout: 30000 });
  await wait(page, DEFAULT_WAIT);
  await page.evaluate(() => { try { drawWorkspaceChart(); } catch (e) {} });
  await wait(page, DEFAULT_WAIT);
}

async function setLayer(page, layer, want) {
  const changed = await page.evaluate((a) => {
    const e = window.__C43.eng();
    if (!e || !e.activeLayers || typeof e.activeLayers[a.layer] !== "boolean") return "no-layer";
    if (e.activeLayers[a.layer] === a.want) return "already";
    if (typeof toggleCwLayer === "function") toggleCwLayer(a.layer); else e.toggleLayer(a.layer);
    return "toggled";
  }, { layer, want });
  await wait(page, 500);
  await page.evaluate(() => { try { drawWorkspaceChart(); } catch (e) {} });
  await wait(page, 350);
  return changed;
}

async function pickSymbols(page) {
  return page.evaluate(() => {
    const rows = (window.DATA && window.DATA.rows) || [];
    const cap = (typeof STATE !== "undefined" && STATE.capital) || 150000;
    const rp = (typeof STATE !== "undefined" && STATE.riskPct) || 2;
    const safe = (fn, d) => { try { return fn(); } catch (e) { return d; } };
    // rows do NOT carry a `candles` array in this artifact - the bars live in
    // CANDLE_STORE and getStockCandles(row) resolves them (40 bars per row)
    const fmt = (r) => safe(() => getStockCandles(r), null);
    const pool = rows.filter((r) => r && r.s && (safe(() => (fmt(r) || []).length, 0) > 25));
    const out = { narrow: null, tight: null, squeeze: null, rmv: null, scanned: rows.length, usable: pool.length };
    // tight-zone fixture: has a zone with a low inside the candle window
    const tight = pool.filter((r) => Array.isArray(r.rmvZones) && r.rmvZones.some((z) => z && z.hi != null && z.lo != null));
    const tightPick = tight.find((r) => r.s === "20MICRONS") || tight[0] || null;
    out.tight = tightPick ? tightPick.s : null;
    out.tight_zones = tightPick ? tightPick.rmvZones.length : 0;
    // squeeze fixture: 'o' or '!' inside the last 40 sessions
    const sq = pool.filter((r) => typeof r.sqzS === "string" && /[o!]/.test(r.sqzS.slice(-40)));
    out.squeeze = sq.length ? sq[0].s : null;
    out.squeeze_dots = sq.length ? (sq[0].sqzS.slice(-40).match(/[o!]/g) || []).length : 0;
    // RMV strip fixture
    const rv = pool.filter((r) => Array.isArray(r.rmvS) && r.rmvS.length >= 20);
    out.rmv = rv.length ? rv[0].s : null;
    // narrow level band: pivot / stop / ema10 / ema20 / avwap relative spread
    if (typeof computeLevels === "function" && window.SatMapsIndicators) {
      const best = [];
      for (const r of pool) {
        const lv = safe(() => computeLevels(r, { capital: cap, riskPct: rp, maxExpPct: 25 }), null);
        if (!lv || lv.stopBand === "refuse" || lv.pivot == null || lv.stop == null) continue;
        const c = fmt(r);
        if (!c || c.length < 25) continue;
        const e10 = safe(() => window.SatMapsIndicators.calculateEMA(c, 10), null);
        const e20 = safe(() => window.SatMapsIndicators.calculateEMA(c, 20), null);
        const av = safe(() => window.SatMapsIndicators.calculateAVWAP(c, Math.max(0, c.length - 40)), null);
        const l10 = e10 ? e10[c.length - 1] : null, l20 = e20 ? e20[c.length - 1] : null, la = av ? av[c.length - 1] : null;
        const set = [lv.pivot, lv.stop, e10 ? l10 : null, e20 ? l20 : null, av ? la : null].filter((v) => v !== null && v !== undefined && isFinite(v));
        if (set.length < 5) continue;
        const spread = (Math.max.apply(null, set) - Math.min.apply(null, set)) / lv.pivot * 100;
        best.push({ s: r.s, spread_pct: +spread.toFixed(3), pivot: lv.pivot, stop: lv.stop, ema10: l10, ema20: l20, avwap: la });
      }
      best.sort((a, b) => a.spread_pct - b.spread_pct);
      out.narrow = best.length ? best[0].s : null;
      out.narrow_candidates = best.slice(0, 5);
      out.narrow_scored = best.length;
    }
    return out;
  });
}

/* per-mode run */
async function runMode(browser, mode) {
  const R = { mode: mode, checks: {}, screenshots: [], errors: [] };
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => R.errors.push(String((e && e.message) || e).slice(0, 200)));
  await page.goto(FILE_URL, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 180000 });
  await wait(page, 1200);
  if (mode === "new") {
    // candidate = artifact + the edited sources, injected the way the repo's other
    // probes do it: app.css as a <style> block, shell.html's pill classes applied to
    // the DOM, the shell's own tightzones seed executed, chart_tv.js as a script.
    await page.addStyleTag({ content: fs.readFileSync(CSS_SRC, "utf8") });
    const pillsWanted = pillStatesFromShell();
    R.candidate_injection = { shell_pill_classes: pillsWanted, shell_seed_found: SHELL_SEED, css_bytes: fs.statSync(CSS_SRC).size };
    await page.evaluate((a) => {
      if (a.seed) { try { localStorage.setItem("satmaps_tightzones", "false"); } catch (e) {} }
      Object.keys(a.pills).forEach((k) => {
        const b = document.querySelector('.cw-pill[data-layer="' + k + '"]');
        if (b) b.classList.toggle("active", a.pills[k]);
      });
    }, { pills: pillsWanted, seed: SHELL_SEED });
    await page.addScriptTag({ content: fs.readFileSync(CHART_SRC, "utf8") });
    await wait(page, 800);
  }
  await page.addScriptTag({ content: HELPERS });
  R.boot = await page.evaluate(() => ({ dpr: window.__C43.dpr(), data_rows: (window.DATA.rows || []).length }));

  const syms = await pickSymbols(page);
  R.symbols = syms;
  const main = syms.rmv || "REFEX";
  await openWorkspace(page, main);
  R.workspace = await page.evaluate(() => {
    const c = window.__C43.container(), e = window.__C43.eng();
    return {
      symbol: e && e.currentStock ? e.currentStock.s : null,
      container: window.__C43.rect(c),
      canvases: window.__C43.canvases().map((x) => ({ cls: x.cls, w: x.w, h: x.h, cw: x.cw, ch: x.ch, x: x.x, y: x.y })),
      axis_width: window.__C43.axisWidth(),
      pane: (e && e.chart && e.chart.paneSize) ? e.chart.paneSize() : null,
      pill_row: window.__C43.rect(document.querySelector(".cw-layer-pills")),
    };
  });

  /* ------------------------------------------------ item 1 + 2: boot defaults */
  R.checks.defaults = await page.evaluate(() => {
    const pills = window.__C43.pills(), layers = window.__C43.layers();
    const pillState = {};
    Object.keys(pills).forEach((k) => { pillState[k] = pills[k] ? pills[k].active : null; });
    return {
      pill_active: pillState,
      engine_layers: layers,
      grid_key_present: layers ? Object.prototype.hasOwnProperty.call(layers, "grid") : false,
      ls_tightzones: (function () { try { return localStorage.getItem("satmaps_tightzones"); } catch (e) { return "n/a"; } })(),
      pills_rect: (function () { const o = {}; Object.keys(pills).forEach((k) => { o[k] = pills[k] ? pills[k].rect : null; }); return o; })(),
    };
  });
  R.checks.defaults.verdict = (function () {
    const on = ["ema", "base", "plan", "vol"], off = ["grid", "tightzones", "rmvstrip", "squeezedots", "donchian20"];
    const e = R.checks.defaults.engine_layers || {};
    const okOn = on.every((k) => R.checks.defaults.pill_active[k] === true && e[k] === true);
    const okOff = off.every((k) => R.checks.defaults.pill_active[k] === false && e[k] === false);
    return { on_by_default: okOn, off_by_default: okOff, verdict: (okOn && okOff) ? "PASS" : "FAIL" };
  })();

  /* ------------------------------------------------- item 3: pill glyph pixels */
  const shots = {};
  if (R.checks.defaults.pills_rect.ema && R.checks.defaults.pills_rect.grid) {
    const pad = 2;
    const clip = (r) => ({ x: Math.max(0, r.x - pad), y: Math.max(0, r.y - pad), width: r.w + pad * 2, height: r.h + pad * 2 });
    const onPath = path.join(OUT_DIR, "pill_on_ema_" + mode + ".png");
    const offPath = path.join(OUT_DIR, "pill_off_grid_" + mode + ".png");
    await page.screenshot({ path: onPath, clip: clip(R.checks.defaults.pills_rect.ema) });
    await page.screenshot({ path: offPath, clip: clip(R.checks.defaults.pills_rect.grid) });
    R.screenshots.push(onPath, offPath);
    const stat = (p, accent, off) => {
      const img = decodePNG(fs.readFileSync(p));
      let fillAccent = 0, fillIdle = 0, glyph = 0, text = 0;
      // the crop carries 2px of padding, and the pill's neighbours are 2px away:
      // skip the outer 3px so a neighbouring pill can never contribute ink.
      // accent tolerance is 12 (not 25) so the idle pill's own border #253346
      // cannot be mistaken for the accent fill rgba(56,189,248,0.15) over #0d131a
      const m = 3;
      for (let y = m; y < img.h - m; y++) {
        for (let x = m; x < img.w - m; x++) {
          const px = img.px(x, y);
          if (near(px, accent, 12)) fillAccent++;
          if (near(px, off, 12)) fillIdle++;
          if (x >= 5 + m && x <= 20 && (Math.abs(px[0] - 56) + Math.abs(px[1] - 189) + Math.abs(px[2] - 248)) < 150) glyph++;
          if (x > 20 && (Math.abs(px[0] - 56) + Math.abs(px[1] - 189) + Math.abs(px[2] - 248)) < 150) text++;
        }
      }
      return { path: p, w: img.w, h: img.h, accent_fill_px: fillAccent, idle_fill_px: fillIdle, glyph_cell_ink_px: glyph, label_ink_px: text };
    };
    const onShot = stat(onPath, [20, 45, 59], [13, 19, 26]);
    const offShot = stat(offPath, [20, 45, 59], [13, 19, 26]);
    const contentOn = await page.evaluate(() => getComputedStyle(document.querySelector('.cw-pill[data-layer="ema"]'), "::before").content);
    const contentOff = await page.evaluate(() => getComputedStyle(document.querySelector('.cw-pill[data-layer="grid"]'), "::before").content);
    const clsOn = await page.evaluate(() => document.querySelector('.cw-pill[data-layer="ema"]').className);
    const clsOff = await page.evaluate(() => document.querySelector('.cw-pill[data-layer="grid"]').className);
    R.checks.pill_visual = {
      on_pill: Object.assign({ layer: "ema", cls: clsOn, computed_before_content: contentOn }, onShot),
      off_pill: Object.assign({ layer: "grid", cls: clsOff, computed_before_content: contentOff }, offShot),
      // ON: accent fill + checkmark glyph ink. OFF: no fill, no glyph ink (its 9px
      // glyph cell is reserved and empty so the row does not re-flow). Fill is
      // judged by DOMINANCE, not an absolute count: the idle pill's antialiased
      // border still leaves a few accent-tinted pixels.
      verdict: (onShot.accent_fill_px > 8 * Math.max(1, onShot.idle_fill_px) &&
                offShot.idle_fill_px > 8 * Math.max(1, offShot.accent_fill_px) &&
                onShot.glyph_cell_ink_px > 3 && offShot.glyph_cell_ink_px === 0 &&
                String(contentOn).indexOf("\u2713") >= 0) ? "PASS" : "FAIL",
    };
  }
  shots.main = path.join(OUT_DIR, "workspace_" + main + "_" + mode + "_1440x900.png");
  await page.screenshot({ path: shots.main });
  R.screenshots.push(shots.main);

  /* ---------------------------------------- item 4: volume OFF collapses pane */
  const volProbe = async () => page.evaluate(() => {
    const e = window.__C43.eng();
    const pane = (e.chart.paneSize && e.chart.paneSize().height) || 0;
    const cs = e.candleData || [];
    let hi = -Infinity, lo = Infinity;
    cs.forEach((c) => { if (c.high > hi) hi = c.high; if (c.low < lo) lo = c.low; });
    const span = Math.abs(e.candleSeries.priceToCoordinate(hi) - e.candleSeries.priceToCoordinate(lo));
    const isVolBar = (r, g, b) => (Math.abs(r - 4) <= 26 && Math.abs(g - 107) <= 30 && Math.abs(b - 83) <= 30) ||
                                  (Math.abs(r - 119) <= 30 && Math.abs(g - 41) <= 26 && Math.abs(b - 56) <= 26);
    let volPx = 0, candTop = Infinity, candBot = -Infinity, candPx = 0;
    const band = Math.max(0, Math.round(pane * 0.74));
    window.__C43.scan((cx, cy, r, g, b, a) => {
      if (isVolBar(r, g, b) && cy >= band) { volPx++; return true; }
      const isCandle = (Math.abs(r - 0) <= 30 && Math.abs(g - 224) <= 30 && Math.abs(b - 164) <= 30) ||
                       (Math.abs(r - 255) <= 30 && Math.abs(g - 77) <= 30 && Math.abs(b - 106) <= 30);
      if (isCandle) { candPx++; if (cy < candTop) candTop = cy; if (cy > candBot) candBot = cy; return true; }
      return false;
    });
    return { pane_h: pane, price_span_px: +span.toFixed(2), volume_bar_px: volPx,
             candle_px: candPx, candle_top: candTop === Infinity ? null : candTop, candle_bottom: candBot === -Infinity ? null : candBot,
             candle_span_px: (candTop === Infinity || candBot === -Infinity) ? null : (candBot - candTop),
             mean_line: !!e.volumeMeanLine, right_margins: (e.chart.priceScale("right").options() || {}).scaleMargins || null };
  });
  const volOn = await volProbe();
  R.checks.volume_pane = { on: volOn };
  R.checks.volume_pane.toggle = await setLayer(page, "vol", false);
  R.checks.volume_pane.off = await volProbe();
  await page.screenshot({ path: path.join(OUT_DIR, "workspace_" + main + "_vol_off_" + mode + "_1440x900.png") });
  R.screenshots.push(path.join(OUT_DIR, "workspace_" + main + "_vol_off_" + mode + "_1440x900.png"));
  const v4 = R.checks.volume_pane;
  v4.price_span_growth_px = +(v4.off.price_span_px - v4.on.price_span_px).toFixed(1);
  v4.plot_growth_px = (v4.on.candle_span_px != null && v4.off.candle_span_px != null) ? +(v4.off.candle_span_px - v4.on.candle_span_px).toFixed(1) : null;
  v4.expected_growth_px = +((0.22 - 0.08) * v4.on.pane_h).toFixed(1);
  v4.verdict = ((v4.off.volume_bar_px <= Math.max(20, v4.on.volume_bar_px * 0.05)) && v4.on.volume_bar_px > 500 &&
                v4.price_span_growth_px >= v4.expected_growth_px - 6 && v4.off.mean_line === false) ? "PASS" : "FAIL";
  // what are the few volume-coloured pixels left after the pane collapsed?
  v4.off_residual_colours = await page.evaluate(() => {
    const m = {};
    let yMin = Infinity, yMax = -Infinity;
    window.__C43.scan((cx, cy, r, g, b) => {
      const isVolBar = (Math.abs(r - 4) <= 26 && Math.abs(g - 107) <= 30 && Math.abs(b - 83) <= 30) ||
                       (Math.abs(r - 119) <= 30 && Math.abs(g - 41) <= 26 && Math.abs(b - 56) <= 26);
      if (!isVolBar) return false;
      if (cy < yMin) yMin = cy;
      if (cy > yMax) yMax = cy;
      const k = r + "," + g + "," + b;
      m[k] = (m[k] || 0) + 1;
      return true;
    });
    return { top_colours: Object.keys(m).sort((a, b) => m[b] - m[a]).slice(0, 5).map((k) => ({ rgb: k, px: m[k] })),
             y_range: (yMin === Infinity) ? null : [yMin, yMax] };
  });
  await setLayer(page, "vol", true); // restore

  /* ------------------------------- item 6: Donchian colour + dash (violet gone) */
  await setLayer(page, "donchian20", true);
  R.checks.donchian = await page.evaluate(() => {
    const e = window.__C43.eng(), cd = e.candleData || [], WIN = 20, n = cd.length;
    const upper = new Array(n).fill(null), lower = new Array(n).fill(null);
    for (let i = WIN - 1; i < n; i++) {
      let mx = -Infinity, mn = Infinity;
      for (let j = i - WIN + 1; j <= i; j++) { const c = cd[j] || {}; if (Number(c.high) > mx) mx = Number(c.high); if (Number(c.low) < mn) mn = Number(c.low); }
      upper[i] = mx; lower[i] = mn;
    }
    const ts = e.chart.timeScale();
    let violet = 0, slate = 0, greyAll = 0, dsum = 0, dcount = 0;
    const isViolet = (r, g, b) => Math.abs(r - 185) <= 16 && Math.abs(g - 166) <= 16 && Math.abs(b - 255) <= 16;
    const isSlate = (r, g, b) => Math.abs(r - 100) <= 16 && Math.abs(g - 116) <= 16 && Math.abs(b - 139) <= 16;
    // the NEW channel colour: neutral grey #94a3b8 (master 4.3 #6)
    const isGrey = (r, g, b) => Math.abs(r - 148) <= 18 && Math.abs(g - 163) <= 18 && Math.abs(b - 184) <= 18;
    window.__C43.scan((cx, cy, r, g, b) => {
      if (isViolet(r, g, b)) violet++;
      if (isSlate(r, g, b)) slate++;
      if (isGrey(r, g, b)) greyAll++;
      return false;
    });
    // the channel polyline (upper band) from the engine's own mapping
    const pts = [];
    for (let i = WIN - 1; i < n; i++) {
      const x = ts.logicalToCoordinate(i), y = e.candleSeries.priceToCoordinate(upper[i]);
      if (x == null || y == null || !isFinite(y)) continue;
      pts.push([x, y]);
    }
    // walk 1px along x, interpolate the polyline y, and record whether the pixel
    // column holds the grey ink: a SOLID 1px line would hit on every column, the
    // [4,3] dash (master 4.3 #6) leaves ~3px gaps -> many ink runs, ~57% coverage.
    let pathLen = 0;
    for (let i = 1; i < pts.length; i++) pathLen += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    const seq = [];
    for (let x = Math.ceil(pts[0][0]); x <= Math.floor(pts[pts.length - 1][0]); x++) {
      let y = null;
      for (let i = 1; i < pts.length; i++) {
        if (x >= pts[i - 1][0] && x <= pts[i][0]) {
          const t = (x - pts[i - 1][0]) / Math.max(1e-9, pts[i][0] - pts[i - 1][0]);
          y = pts[i - 1][1] + t * (pts[i][1] - pts[i - 1][1]);
          break;
        }
      }
      if (y === null) { seq.push(0); continue; }
      let hit = 0, bestD = 99;
      window.__C43.scan((cx, cy, r, g, b) => {
        if (cx !== x) return false;
        if (Math.abs(cy - y) > 3) return false;
        if (!isGrey(r, g, b)) return false;
        const d = Math.abs(cy - y); if (d < bestD) bestD = d;
        hit++;
        return true;
      });
      if (hit) { dsum += bestD; dcount++; }
      seq.push(hit ? 1 : 0);
    }
    let runs = 0, prev = 0, gapMax = 0, gapRun = 0;
    for (const s of seq) {
      if (s === 1 && prev === 0) runs++;
      if (s === 0) { gapRun++; if (gapRun > gapMax) gapMax = gapRun; } else gapRun = 0;
      prev = s;
    }
    const inkRatio = seq.length ? +(seq.reduce((a, b) => a + b, 0) / seq.length).toFixed(3) : null;
    return {
      samples: pts.length, path_len_px: +pathLen.toFixed(1), sampled_columns: seq.length,
      ink_runs: runs, max_gap_px: gapMax, ink_coverage: inkRatio,
      mean_abs_y_offset_px: dcount ? +(dsum / dcount).toFixed(2) : null,
      grey_px_total: greyAll, slate_px_total: slate, violet_px_total: violet,
      verdict: (violet === 0 && runs >= 5 && inkRatio !== null && inkRatio >= 0.35 && inkRatio <= 0.8 &&
                (dcount ? (dsum / dcount) <= 3 : false)) ? "PASS" : "FAIL",
    };
  });
  await setLayer(page, "donchian20", false);

  /* ------------------------------------ item 5: tight-zone hatch + base box teal */
  if (syms.tight) {
    await openWorkspace(page, syms.tight);
    await setLayer(page, "tightzones", true);
    await wait(page, 400);
    R.checks.tight_zones = await page.evaluate(() => {
      const e = window.__C43.eng(), rects = e.zoneRects || [];
      const isSlate = (r, g, b) => Math.abs(r - 100) <= 16 && Math.abs(g - 116) <= 16 && Math.abs(b - 139) <= 16;
      const isBoxTeal = (r, g, b) => Math.abs(r - 30) <= 26 && Math.abs(g - 94) <= 26 && Math.abs(b - 120) <= 26;
      const zones = rects.map((z) => {
        const BAND = 6;
        let band = 0, interior = 0;
        window.__C43.scan((cx, cy, r, g, b) => {
          if (cx < z.x1 - BAND || cx > z.x2 + BAND) return false;
          if (cy < z.yTop - BAND || cy > z.yBot + BAND) return false;
          if (!isSlate(r, g, b)) return false;
          const inBand = (cy <= z.yTop + BAND || cy >= z.yBot - BAND || cx <= z.x1 + BAND || cx >= z.x2 - BAND);
          if (inBand) band++; else interior++;
          return true;
        });
        return { zone: z, hatch_band_px: band, interior_px: interior,
                 verdict: (band >= 20 && interior <= Math.max(3, band * 0.15)) ? "PASS" : "FAIL" };
      });
      let boxTeal = 0;
      window.__C43.scan((cx, cy, r, g, b) => { if (isBoxTeal(r, g, b)) { boxTeal++; return true; } return false; });
      return { symbol: e.currentStock && e.currentStock.s, zones: zones,
               base_box_stroke_teal_px: boxTeal,
               base_box_colour_src: "rgba(56, 189, 248, 0.45) @ chart_tv.js drawBaseBox",
               verdict: (zones.length > 0 && zones.every((z) => z.verdict === "PASS")) ? "PASS" : (zones.length ? "FAIL" : "NODATA") };
    });
    const shot = path.join(OUT_DIR, "tightzones_hatch_" + mode + "_1440x900.png");
    await page.screenshot({ path: shot });
    R.screenshots.push(shot);
    await setLayer(page, "tightzones", false);
  }

  /* ------------------------------------------- item 7: inline rail labels (DOM) */
  if (syms.squeeze) {
    await openWorkspace(page, syms.squeeze);
    R.checks.inline_labels = { symbol: syms.squeeze, squeeze_string_dots: syms.squeeze_dots, steps: [] };
    const read = async () => page.evaluate(() => {
      const q = (s) => document.querySelector(s);
      const rmv = q(".cw-layer-label-rmvstrip"), sq = q(".cw-layer-label-squeezedots");
      const box = window.__C43.rect(window.__C43.container());
      const dump = (el) => el ? { text: (el.textContent || "").trim(), rect: window.__C43.rect(el), cls: el.className } : null;
      return {
        rmvstrip: dump(rmv), squeezedots: dump(sq),
        container_bottom: box ? box.b : null,
        rmv_strip_canvas: !!window.__C43.eng().rmvStripCanvas,
        squeeze_dots_drawn: !!window.__C43.eng().squeezeDotsDrawn,
        dot_rail_y: window.__C43.eng().dotRailY ? window.__C43.eng().dotRailY() : null,
      };
    });
    R.checks.inline_labels.steps.push({ when: "layers OFF", state: await read() });
    await setLayer(page, "rmvstrip", true);
    await setLayer(page, "squeezedots", true);
    await wait(page, 400);
    R.checks.inline_labels.steps.push({ when: "rmvstrip + squeezedots ON", state: await read() });
    const shot = path.join(OUT_DIR, "inline_labels_" + mode + "_1440x900.png");
    await page.screenshot({ path: shot });
    R.screenshots.push(shot);
    await setLayer(page, "rmvstrip", false);
    await setLayer(page, "squeezedots", false);
    R.checks.inline_labels.steps.push({ when: "back OFF", state: await read() });
    const [off, on, off2] = R.checks.inline_labels.steps;
    R.checks.inline_labels.verdict =
      (!off.state.rmvstrip && !off.state.squeezedots &&
       on.state.rmvstrip && /RMV/.test(on.state.rmvstrip.text) && on.state.squeezedots && /squeeze/i.test(on.state.squeezedots.text) &&
       !off2.state.rmvstrip && !off2.state.squeezedots) ? "PASS" : "FAIL";
  }

  /* ------------------------------- item 8: right-axis level tags, no overlap */
  const axisRun = async (sym) => {
    await openWorkspace(page, sym);
    return page.evaluate(() => {
      const e = window.__C43.eng();
      const ys = window.__C43.levelYs();
      const vals = ys ? Object.keys(ys.prices).filter((k) => ys.prices[k] !== null && ys.prices[k] !== undefined && isFinite(ys.prices[k])).map((k) => ({ k: k, y: ys[k], p: ys.prices[k] })) : [];
      const finite = vals.filter((v) => v.y !== null && isFinite(v.y)).sort((a, b) => a.y - b.y);
      const level_span_px = finite.length ? +(finite[finite.length - 1].y - finite[0].y).toFixed(1) : null;
      let colliding_pairs = 0;
      for (let i = 1; i < finite.length; i++) if (finite[i].y - finite[i - 1].y < 12) colliding_pairs++;
      const rects = (e.levelTagRects || []).slice();
      let overlaps = 0, minPitch = null;
      for (let i = 0; i < rects.length; i++) {
        for (let j = i + 1; j < rects.length; j++) {
          const a = rects[i], b = rects[j];
          const vOverlap = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
          const hOverlap = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
          if (vOverlap > 0 && hOverlap > 0) overlaps++;
        }
      }
      const sorted = rects.slice().sort((a, b) => a.tagY - b.tagY);
      for (let i = 1; i < sorted.length; i++) {
        const d = +(sorted[i].tagY - sorted[i - 1].tagY).toFixed(1);
        if (minPitch === null || d < minPitch) minPitch = d;
      }
      // chip ink bands in the axis gutter (works for BOTH engines: the library's own
      // chips in the control, the stacked chips in the candidate)
      const gutter = window.__C43.axisWidth();
      const c = window.__C43.container();
      const gutterX = c ? (c.clientWidth - gutter) : null;
      const LEVEL_COLOURS = [[56, 189, 248], [239, 68, 68], [16, 185, 129], [245, 158, 11], [45, 212, 191]];
      const isLevelInk = (r, g, b) => LEVEL_COLOURS.some((cc) => Math.abs(r - cc[0]) <= 30 && Math.abs(g - cc[1]) <= 30 && Math.abs(b - cc[2]) <= 30);
      const rows = {};
      window.__C43.scan((cx, cy, r, g, b) => {
        if (gutterX === null || cx < gutterX + 1) return false;
        if (!isLevelInk(r, g, b)) return false;
        rows[cy] = (rows[cy] || 0) + 1;
        return true;
      });
      const ysInk = Object.keys(rows).map(Number).sort((a, b) => a - b);
      const bands = [];
      for (const y of ysInk) {
        const last = bands[bands.length - 1];
        if (last && y - last.y2 <= 2) { last.y2 = y; last.px += rows[y]; }
        else bands.push({ y1: y, y2: y, px: rows[y] });
      }
      // chip ink inside each engine tag rect (the chips' own border+text colour),
      // plus the gaps between consecutive chips (must stay empty: that IS the
      // non-overlap proof at pixel level, alongside the rect geometry)
      const rectsSorted = rects.slice().sort((a, b) => a.y - b.y);
      // ink = anything the painter put on the overlay that is NEITHER the chip's own
      // surface (rgba(13,19,26,0.82)) NOR a grey leader/hatch pixel. Reading the
      // colour alone would miss the chip stroke: the overlay canvas must be read
      // back through the browser's compositing, so a 1px stroke can come back as a
      // 50%-blended value even though it is drawn opaque.
      const isChipBg = (r, g, b) => Math.abs(r - 13) <= 8 && Math.abs(g - 19) <= 8 && Math.abs(b - 26) <= 8;
      const isGreyInk = (r, g, b) => Math.abs(r - 148) <= 22 && Math.abs(g - 163) <= 22 && Math.abs(b - 184) <= 22;
      const isInk = (r, g, b) => !isChipBg(r, g, b) && !isGreyInk(r, g, b);
      const rectInk = rectsSorted.map((r) => {
        let n = 0;
        window.__C43.scanOverlay((cx, cy, pr, pg, pb) => {
          if (cx < r.x - 1 || cx > r.x + r.w + 1) return false;
          if (cy < r.y - 1 || cy > r.y + r.h + 1) return false;
          if (isInk(pr, pg, pb)) { n++; return true; }
          return false;
        });
        return { key: r.key, text: r.text, y: +r.y.toFixed(1), ink_px: n };
      });
      let gapInk = 0, outInk = 0;
      const gapColours = {}, outColours = {};
      const inAnyRect = (cy) => rectsSorted.some((r) => cy >= r.y - 1 && cy <= r.y + r.h + 1);
      window.__C43.scanOverlay((cx, cy, pr, pg, pb) => {
        if (gutterX === null || cx < gutterX + 1) return false;
        if (!isInk(pr, pg, pb)) return false;
        if (inAnyRect(cy)) return false;
        outInk++;
        outColours[pr + "," + pg + "," + pb] = (outColours[pr + "," + pg + "," + pb] || 0) + 1;
        // between two chips?
        for (let i = 1; i < rectsSorted.length; i++) {
          if (cy > rectsSorted[i - 1].y + rectsSorted[i - 1].h && cy < rectsSorted[i].y) {
            gapInk++;
            const k = pr + "," + pg + "," + pb;
            gapColours[k] = (gapColours[k] || 0) + 1;
            break;
          }
        }
        return true;
      });
      const top = (m) => Object.keys(m).sort((a, b) => m[b] - m[a]).slice(0, 4).map((k) => ({ rgb: k, px: m[k] }));
      return {
        symbol: e.currentStock && e.currentStock.s,
        levels: finite.map((v) => ({ key: v.k, price: v.p, levelY: +v.y.toFixed(1) })),
        level_span_px: level_span_px, levels_within_12px: colliding_pairs,
        engine_tag_rects: rects.map((r) => ({ key: r.key, text: r.text, x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: r.w, h: r.h, levelY: +r.levelY.toFixed(1), tagY: +r.tagY.toFixed(1) })),
        tag_rect_overlaps: overlaps, min_tag_pitch_px: minPitch,
        tag_rect_ink: rectInk, tag_gap_ink_px: gapInk, tag_gap_ink_colours: top(gapColours),
        gutter_level_ink_outside_rects_px: outInk, gutter_outside_ink_colours: top(outColours),
        gutter_x: gutterX, gutter_width: gutter,
        gutter_ink_bands: bands.length, gutter_bands: bands,
        has_leveltag_engine: Object.prototype.hasOwnProperty.call(e, "levelTagRects"),
        levels_skipped_offpane: e.levelTagsSkipped === undefined ? null : e.levelTagsSkipped,
      };
    });
  };
  if (syms.narrow) {
    R.checks.level_tags = await axisRun(syms.narrow);
    const t = R.checks.level_tags;
    t.verdict_trigger = (t.levels_within_12px >= 1) ? "narrow band confirmed (>=1 level pair within 12px)" : "no narrow pair on this fixture";
    t.verdict = (mode === "new")
      ? ((t.tag_rect_overlaps === 0 && t.engine_tag_rects.length >= 3 && t.min_tag_pitch_px >= 15 &&
          t.tag_gap_ink_px === 0 && t.gutter_level_ink_outside_rects_px <= 5 &&
          t.tag_rect_ink && t.tag_rect_ink.length === t.engine_tag_rects.length &&
          t.tag_rect_ink.every((r) => r.ink_px >= 20)) ? "PASS" : "FAIL")
      : ((t.has_leveltag_engine === false) ? "CONTROL (library chips only, no stacking engine)" : "FAIL");
    const shot = path.join(OUT_DIR, "axis_tags_" + mode + "_" + t.symbol + "_1440x900.png");
    const cont = await page.evaluate(() => {
      const c = window.__C43.container().getBoundingClientRect();
      const w = window.__C43.axisWidth();
      return { x: Math.round(c.left + c.width - w - 130), y: Math.round(c.top), width: Math.round(w + 132), height: Math.round(c.height) };
    });
    await page.screenshot({ path: shot, clip: cont });
    R.screenshots.push(shot);
    if (mode === "new" && t.engine_tag_rects.length) {
      t.leader_px = await page.evaluate(() => {
        const e = window.__C43.eng(), gutter = window.__C43.axisWidth(), c = window.__C43.container();
        const isSlate = (r, g, b) => Math.abs(r - 148) <= 18 && Math.abs(g - 163) <= 18 && Math.abs(b - 184) <= 18;
        const plotRight = c.clientWidth - gutter;
        let leaderPx = 0;
        window.__C43.scan((cx, cy, r, g, b) => {
          if (cx < plotRight - 2 || cx > c.clientWidth - 2) return false;
          if (!isSlate(r, g, b)) return false;
          const hit = (e.levelTagRects || []).some((t) => cy >= Math.min(t.levelY, t.tagY) - 1 && cy <= Math.max(t.levelY, t.tagY) + 1);
          if (hit) { leaderPx++; return true; }
          return false;
        });
        return leaderPx;
      });
    }
  }

  /* --------------------------------------- item 9: base-start label on a lane */
  // REFEX is the round's workspace symbol and carries a base start (measured
  // 2026-08-21 in the first probe run); re-open it so this check always has a box
  await openWorkspace(page, "REFEX");
  await setLayer(page, "base", true);
  R.checks.base_start_label = await page.evaluate(() => {
    const e = window.__C43.eng();
    const el = document.querySelector(".cw-layer-label-basestart");
    const domRect = el ? window.__C43.rect(el) : null;
    const engine = e.baseStartLabelRect || null;
    const candles = window.__C43.candleRects() || [];
    const count = (rect, mode) => {
      if (!rect) return null;
      let n = 0;
      for (const c of candles) {
        if (c.x2 < rect.x || c.x > rect.x + rect.w) continue;
        const top = mode === "body" ? c.bodyHi : c.hi, bot = mode === "body" ? c.bodyLo : c.lo;
        if (top < rect.y + rect.h && bot > rect.y) n++;
      }
      return n;
    };
    const labelRect = engine ? { x: engine.x, y: engine.y, w: engine.w, h: engine.h } : null;
    return {
      symbol: e.currentStock && e.currentStock.s,
      baseStart: e.currentStock && e.currentStock.baseStart ? String(e.currentStock.baseStart) : null,
      dom_label: el ? { text: (el.textContent || "").trim(), rect: domRect } : null,
      engine_label: engine,
      dom_vs_engine_delta: (domRect && engine) ? { dx: +(domRect.x - engine.x).toFixed(1), dy: +(domRect.y - engine.y).toFixed(1), dw: +(domRect.w - engine.w).toFixed(1) } : null,
      candle_count: candles.length,
      overlaps_candle_bodies: count(labelRect, "body"),
      overlaps_candle_hilo: count(labelRect, "hilo"),
      engine_reported_hits_chosen_lane: engine ? engine.candle_hits : null,
      engine_reported_hits_other_lane: engine ? engine.candle_hits_other_lane : null,
      lane: engine ? engine.lane : null,
    };
  });
  const bs = R.checks.base_start_label;
  // the DOM rect is viewport-space: convert it into the container's own space so it
  // can be compared with the engine's canvas-space rect (canvas == container here)
  if (bs.dom_label) {
    const c = R.workspace.container;
    bs.dom_label_in_container = { x: +(bs.dom_label.rect.x - c.x).toFixed(1), y: +(bs.dom_label.rect.y - c.y).toFixed(1), w: +bs.dom_label.rect.w.toFixed(1), h: +bs.dom_label.rect.h.toFixed(1) };
    if (bs.engine_label) {
      bs.dom_vs_engine_delta = {
        dx: +(bs.dom_label_in_container.x - bs.engine_label.x).toFixed(1),
        dy: +(bs.dom_label_in_container.y - bs.engine_label.y).toFixed(1),
        dw: +(bs.dom_label_in_container.w - bs.engine_label.w).toFixed(1),
      };
    }
  }
  bs.verdict = (bs.dom_label && bs.engine_label && bs.overlaps_candle_bodies === 0 && bs.overlaps_candle_hilo === 0 &&
                bs.dom_vs_engine_delta && Math.abs(bs.dom_vs_engine_delta.dx) <= 1.5 && Math.abs(bs.dom_vs_engine_delta.dy) <= 1.5) ? "PASS" : (bs.dom_label ? "FAIL" : "NODATA");

  /* ------------------------------- 1258x622 re-shot of the same workspace */
  await page.setViewportSize({ width: 1258, height: 622 });
  await wait(page, 900);
  await page.evaluate(() => { try { drawWorkspaceChart(); } catch (e) {} });
  await wait(page, 500);
  const small = path.join(OUT_DIR, "workspace_" + mode + "_1258x622.png");
  await page.screenshot({ path: small });
  R.screenshots.push(small);

  await ctx.close();
  return R;
}

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const artifactSha = crypto.createHash("sha256").update(fs.readFileSync(HTML_PATH)).digest("hex");
  const report = {
    probe: "tools/_chart43_probe.cjs",
    round: "chart43 (master §4.3)",
    generated: new Date().toISOString(),
    artifact: { file: ARTIFACT, sha256: artifactSha, bytes: fs.statSync(HTML_PATH).size },
    chart_source: { file: "ui/js/chart_tv.js", bytes: fs.statSync(CHART_SRC).size, sha256: crypto.createHash("sha256").update(fs.readFileSync(CHART_SRC)).digest("hex") },
    viewports: ["1440x900", "1258x622"],
    runs: {},
  };
  const browser = await chromium.launch();
  try {
    if (ONLY === "both" || ONLY === "old") report.runs.old = await runMode(browser, "old");
    if (ONLY === "both" || ONLY === "new") report.runs.new = await runMode(browser, "new");
  } finally {
    await browser.close();
  }
  const verdicts = {};
  ["old", "new"].forEach((m) => {
    const rr = report.runs[m];
    if (!rr) return;
    verdicts[m] = {};
    Object.keys(rr.checks).forEach((k) => { verdicts[m][k] = rr.checks[k] && rr.checks[k].verdict ? rr.checks[k].verdict : (rr.checks[k] && rr.checks[k].verdict_trigger ? rr.checks[k].verdict_trigger : null); });
  });
  report.verdicts = verdicts;
  report.summary = {
    new_failures: Object.keys(verdicts.new || {}).filter((k) => verdicts.new[k] === "FAIL"),
    new_passes: Object.keys(verdicts.new || {}).filter((k) => verdicts.new[k] === "PASS"),
    page_errors: { old: (report.runs.old || {}).errors, new: (report.runs.new || {}).errors },
  };
  fs.writeFileSync(path.join(OUT_DIR, "report.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1));
})().catch((e) => { console.error("CHART43 PROBE FATAL " + String((e && e.stack) || e)); process.exit(2); });
