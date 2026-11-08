#!/usr/bin/env node
/* tools/sb_capture.cjs - Signal Brutalism wave capture driver.
 *
 * CLI (exact):
 *   node tools/sb_capture.cjs <artifact.html> <wave_id> [--screens a,b,c] [--viewport WxH]
 *
 * Reads ONLY. It never mutates the product source. It cold-loads the artifact in a
 * fresh browser context (no localStorage carry-over), waits for the app to settle,
 * then for each requested screen: navigates through the app's own public router,
 * screenshots the viewport, and records DOM facts (counts, ids, visible hosts),
 * console errors, page errors and every non-file:// network request.
 *
 * Output: views/audit/<wave_id>/<viewport>/<screen>.png + report.json
 *
 * Why a separate driver: desk_audit.cjs and visual_audit.cjs both exist and are run
 * as well (handoff §6), but neither gives the per-screen cold-load walk with a
 * screenshot per screen that the wave report requires.
 *
 * fable: fixed screen list + one screenshot each; no video, no tracing.
 * Upgrade path: add --record for the interaction recording Checkpoint A asks for.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const PLAYWRIGHT_CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => {
  PLAYWRIGHT_CANDIDATES.push(path.join(p, "playwright"));
});

function loadPlaywright() {
  const tried = [];
  for (const c of PLAYWRIGHT_CANDIDATES) {
    try { return require(c); } catch (e) { tried.push(c + "(" + e.code + ")"); }
  }
  throw new Error("playwright not found. tried: " + tried.join(", "));
}

const argv = process.argv.slice(2);
const pos = argv.filter((a) => !a.startsWith("--"));
const flag = (name, dflt) => {
  const i = argv.indexOf("--" + name);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : dflt;
};

const FILE_ARG = pos[0];
const WAVE = pos[1];
if (!FILE_ARG || !WAVE) {
  console.error("usage: node tools/sb_capture.cjs <artifact.html> <wave_id> [--screens a,b] [--viewport WxH]");
  process.exit(2);
}

const DEFAULT_SCREENS = ["today", "market", "breadth", "setups", "record", "flow", "rrg", "matrix", "health"];
const SCREENS = flag("screens", DEFAULT_SCREENS.join(",")).split(",").map((s) => s.trim()).filter(Boolean);
const VIEWPORTS = flag("viewport", "1600x1000").split(",").map((v) => v.trim());
const SETTLE_MS = parseInt(flag("settle", "2500"), 10);
const BOOT_TIMEOUT = parseInt(flag("timeout", "180000"), 10);
const DSF = parseInt(flag("dsf", "1"), 10);

const ARTIFACT = path.isAbsolute(FILE_ARG) ? FILE_ARG : path.join(REPO, FILE_ARG);
let URL_FILE = "file:///" + ARTIFACT.replace(/\\/g, "/");
const OUT_ROOT = path.join(REPO, "views", "audit", WAVE);

/* --sync-css: visual-only iteration path (added by the Signal wave).
 *
 * A CSS-only change does not need a 5-12 minute payload rebuild. The artifact
 * carries the whole stylesheet inside its first <style> block
 * (build_theme_matrix.py sets APP_CSS = app.css + hero.css, then replaces
 * __INLINE_CSS__). This mode rebuilds that same concatenation from the CURRENT
 * source files into a temp copy of the artifact, then captures that. No payload
 * byte changes, so DOM facts stay directly comparable with a build-made artifact.
 *
 * It is NOT a substitute for the canonical build: the shipped artifact is still
 * produced by build_theme_matrix.py (handoff §6). Keep --out on that build.
 */
const SYNC_CSS = argv.includes("--sync-css");
let CAPTURE_ARTIFACT = ARTIFACT;
if (SYNC_CSS) {
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
    + "\n/* ---- hero.css ---- */\n"
    + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
  const html = fs.readFileSync(ARTIFACT, "utf8");
  const a = html.indexOf("<style>");
  const b = a < 0 ? -1 : html.indexOf("</style>", a);
  if (a < 0 || b < 0) { console.error("--sync-css: no <style> block found in " + FILE_ARG); process.exit(2); }
  const before = Buffer.byteLength(html.slice(a, b), "utf8");
  const patched = html.slice(0, a + "<style>".length) + css + html.slice(b);
  CAPTURE_ARTIFACT = path.join(REPO, ".sb_synccss", path.basename(ARTIFACT));
  fs.mkdirSync(path.dirname(CAPTURE_ARTIFACT), { recursive: true });
  fs.writeFileSync(CAPTURE_ARTIFACT, patched);
  URL_FILE = "file:///" + CAPTURE_ARTIFACT.replace(/\\/g, "/");
  console.log(`--sync-css: app.css+hero.css from source, ${before} -> ${Buffer.byteLength(css, "utf8")} bytes -> ${path.relative(REPO, CAPTURE_ARTIFACT).replace(/\\/g, "/")}`);
}

/* Facts we compare between baseline and Signal runs. These are the protected
 * Cards/Flow facts from handoff §5 Task 3 plus the host inventory. */
const DOM_FACTS = () => {
  const vis = (e) => {
    if (!e) return false;
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== "hidden" && getComputedStyle(e).display !== "none";
  };
  const hosts = ["map", "breadthwrap", "matrixwrap", "bubblewrap", "rrgwrap", "radarwrap",
    "trackwrap", "datahealthwrap", "today", "cards-hero", "today-rail"];
  const visibleHosts = hosts.filter((id) => vis(document.getElementById(id)));
  const cards = [...document.querySelectorAll("#cards-map-slot .card, #cards-map-slot .card-head, .cards .card")];
  // app.js sets data-symbol on chips (app.js:1764). The earlier data-sym-only
  // selector silently reported 0 for both runs — a metric that measured nothing.
  const cardTickers = [...document.querySelectorAll("#cards-map-slot .card [data-symbol], .cards .card [data-symbol], #cards-map-slot .card [data-sym], .cards .card [data-sym]")]
    .map((e) => e.getAttribute("data-symbol") || e.getAttribute("data-sym")).filter(Boolean);
  const chips = document.querySelectorAll("#cards-map-slot .chip, .cards .chip").length;
  const sectors = document.querySelectorAll("#cards-map-slot .sector").length;
  const flowCanvas = document.getElementById("bubblewrap");
  return {
    visibleHosts,
    cardCount: cards.length,
    uniqueCardTickers: [...new Set(cardTickers)].length,
    chipCount: chips,
    sectorGroupCount: sectors,
    todayElementCount: document.querySelectorAll("#today [data-el]").length,
    todayDataEls: [...new Set([...document.querySelectorAll("#today [data-el]")].map((e) => e.getAttribute("data-el")))].sort(),
    mapTileCount: document.querySelectorAll("#map .tile, #map rect.tile, #map .hm-tile, #map [data-sector]").length,
    flowCanvasPresent: !!flowCanvas,
    flowCanvasSize: flowCanvas ? (() => { const c = flowCanvas.querySelector("canvas"); return c ? c.width + "x" + c.height : null; })() : null,
    pulseItems: document.querySelectorAll("#pulse-strip .pulse-item").length,
    navTabs: [...document.querySelectorAll("#satmaps-primary-nav .satmaps-nav-tab")].map((b) => b.textContent.trim()),
    sessionChip: (document.getElementById("satmaps-session-chip") || {}).textContent || null,
    breadthInstrument: (() => {
      const host = document.getElementById("breadthwrap");
      const inst = host && host.__satmapsBreadth;
      if (!inst || !inst.controller) return null;
      const i = inst.controller.activeIndex();
      const series = inst.breadth.series || {};
      const at = (key) => Array.isArray(series[key]) && i >= 0 ? series[key][i] ?? null : null;
      const advances = at("advances"), declines = at("declines");
      const readoutText = (node) => node ? node.textContent.trim() : null;
      return {
        date: inst.controller.date(), index: i,
        gaugeMode: inst.opts && inst.opts.gaugeMode || "percent",
        advances, declines,
        countOracle: Number.isFinite(advances) && Number.isFinite(declines) ? advances - declines : null,
        netBreadthPercent: at("netBreadth"),
        gaugeTarget: inst.springs.gauge.target,
        gaugeMax: window.SatMapsBreadthCommand.gaugeMax(inst.breadth, inst.opts && inst.opts.gaugeMode === "count"),
        gaugeReadout: readoutText(inst.gaugeReadout),
        ridgeReadout: readoutText(inst.ridgeReadout),
        ratioReadout: readoutText(inst.ratioReadout),
        mbiBullets: [...host.querySelectorAll(".bc-mbi-bullet")].map((e) => ({
          key: e.getAttribute("data-key"), value: (e.querySelector(".bc-mbi-bullet-value") || {}).textContent?.trim() || null,
          className: e.className,
          fillWidths: [...e.querySelectorAll(".bc-mbi-bullet-fill, .bc-mbi-bullet-pair i")].map((n) => n.style.width || "0%")
        })),
        nhnlTitle: (host.querySelector(".bc-block-nhnl .bc-block-title") || {}).textContent?.trim() || null,
        regimeFooter: readoutText(inst.clockLine2),
        ratio5: inst.springs.ratio5.x, ratio10: inst.springs.ratio10.x,
        ratioCanvas: (() => { const c = inst.canvases.ratios; const r = c && c.getBoundingClientRect(); return r ? { width:r.width, height:r.height } : null; })(),
        ratioAxisY: inst.geo && inst.geo.meta && inst.geo.meta.ratios ? inst.geo.meta.ratios.h - 14 : null
      };
    })(),
    bodyScroll: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight },
    viewport: { w: window.innerWidth, h: window.innerHeight },
    horizOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
  };
};

(async () => {
  const { chromium } = loadPlaywright();
  fs.mkdirSync(OUT_ROOT, { recursive: true });
  let browser = null;
  const summary = { artifact: ARTIFACT, wave: WAVE, artifactHash: null, runs: [] };
  const reportPath = path.join(OUT_ROOT, "report.json");
  try {
  browser = await chromium.launch();

  const crypto = require("crypto");
  summary.artifactHash = crypto.createHash("sha256").update(fs.readFileSync(CAPTURE_ARTIFACT)).digest("hex").toUpperCase();
  summary.artifactBytes = fs.statSync(CAPTURE_ARTIFACT).size;
  summary.sourceArtifact = path.relative(REPO, ARTIFACT).replace(/\\/g, "/");
  summary.capturedArtifact = path.relative(REPO, CAPTURE_ARTIFACT).replace(/\\/g, "/");

  for (const vp of VIEWPORTS) {
    const [w, h] = vp.split("x").map(Number);
    const outDir = path.join(OUT_ROOT, vp);
    fs.mkdirSync(outDir, { recursive: true });

    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: DSF });
    const page = await ctx.newPage();
    const consoleErrors = [];
    const pageErrors = [];
    const remoteRequests = [];
    page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text().slice(0, 400)); });
    page.on("pageerror", (e) => pageErrors.push(String(e.message).slice(0, 400)));
    page.on("request", (r) => { const u = r.url(); if (!u.startsWith("file://") && !u.startsWith("data:") && !u.startsWith("blob:")) remoteRequests.push(u.slice(0, 200)); });

    const t0 = Date.now();
    await page.goto(URL_FILE, { waitUntil: "load", timeout: BOOT_TIMEOUT });
    // Cold load: require at least one visible Today chip, not merely an empty
    // host or the #today scaffold. A readiness timeout is a failed capture.
    await page.waitForFunction(() => [...document.querySelectorAll("#cards-map-slot .chip, .cards .chip")]
      .some((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 &&
        getComputedStyle(e).display !== "none" && getComputedStyle(e).visibility !== "hidden"; }),
    null, { timeout: 45000 });
    await page.waitForTimeout(SETTLE_MS);
    const bootMs = Date.now() - t0;

    const screens = {};
    for (const screen of SCREENS) {
      const ok = await page.evaluate((s) => {
        try {
          if (s === "today") {
            if (window.SATMAPS_EXPLORE) window.SATMAPS_EXPLORE.goToday();
            window.scrollTo(0, 0);
            return true;
          }
          // Cards are not an Explore screen. The scaffold paints them on Today.
          // The canonical file paints them into #map when STATE.view is "cards".
          if (s === "cards") {
            const slot = document.getElementById("cards-map-slot");
            if (slot && slot.querySelector(".card")) {
              if (window.SATMAPS_EXPLORE) window.SATMAPS_EXPLORE.goToday();
              window.scrollTo(0, 0);
              return true;
            }
            const today = document.getElementById("today");
            if (today) today.style.display = "none";
            const map = document.getElementById("map");
            if (map) map.style.display = "";
            if (typeof STATE !== "undefined") STATE.view = "cards";
            if (typeof render === "function") render();
            if (map) map.scrollIntoView({ block: "start" });
            return true;
          }
          if (!window.SATMAPS_EXPLORE || !window.SATMAPS_EXPLORE.SCREENS[s]) return false;
          window.SATMAPS_EXPLORE.go(s);
          const spec = window.SATMAPS_EXPLORE.SCREENS[s];
          const host = spec && document.getElementById(spec.host);
          if (host) host.scrollIntoView({ block: "start" });
          else window.scrollTo(0, 0);
          return true;
        } catch (e) { return false; }
      }, screen);
      await page.waitForTimeout(screen === "today" || screen === "cards" ? 1200 : 1800);
      // Canvas views (Map/Flow/Breadth/RRG) paint on requestAnimationFrame after the
      // route, so a fixed sleep can sample them before the first frame lands — that
      // is what made the wave-0 baseline record `market` as blank. Wait for real
      // canvas pixels, bounded, and record whether we got them.
      const canvasPaintedHandle = await page.waitForFunction(() => {
        const cs = [...document.querySelectorAll("canvas")].filter((c) => c.getBoundingClientRect().width > 40);
        if (!cs.length) return "no-canvas";   // no canvas on this screen: nothing to wait for
        for (const c of cs) {
          try {
            const ctx = c.getContext("2d");
            if (!ctx) continue;
            const d = ctx.getImageData(0, 0, Math.min(60, c.width), Math.min(60, c.height)).data;
            for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) return true;
          } catch (e) { return "tainted"; }
        }
        return false;
      }, null, { timeout: 15000 }).catch(() => null);
      const canvasPainted = canvasPaintedHandle ? await canvasPaintedHandle.jsonValue() : "timeout";
      if (canvasPaintedHandle) await canvasPaintedHandle.dispose();
      // Route helpers scroll their hosts into view; viewport captures must start
      // at the masthead so screenshots from different routes share one framing.
      await page.evaluate(() => window.scrollTo({ left: 0, top: 0, behavior: "instant" }));
      await page.waitForFunction(() => window.scrollY === 0, null, { timeout: 5000 });
      const facts = await page.evaluate(DOM_FACTS);
      facts.canvasPainted = await canvasPainted;
      facts.captureScrollY = await page.evaluate(() => window.scrollY);
      const shot = path.join(outDir, screen + ".png");
      await page.screenshot({ path: shot, fullPage: false });
      // Second, full-page shot. The viewport shot is scrolled to wherever the route
      // left the page, which is correct for a "what does the first viewport show"
      // claim but WRONG as whole-screen evidence: it silently cropped the stat row
      // and the right edge of Breadth in wave 1. Both are kept.
      const shotFull = path.join(outDir, screen + "_full.png");
      await page.screenshot({ path: shotFull, fullPage: true });
      facts.shotFull = path.relative(REPO, shotFull).replace(/\\/g, "/");
      screens[screen] = { routed: ok, shot: path.relative(REPO, shot).replace(/\\/g, "/"), facts };
    }

    // Drawer: open the first card on Today and capture the stock drawer.
    await page.evaluate(() => { window.SATMAPS_EXPLORE.goToday(); });
    await page.waitForTimeout(1400);
    const drawerOpened = await page.evaluate(() => {
      const chip = document.querySelector("#cards-map-slot .chip, .chip[data-symbol]");
      const sym = chip && (chip.dataset.symbol || chip.dataset.sym);
      if (sym && typeof openDrawer === "function") { openDrawer(sym); return sym; }
      return false;
    });
    await page.waitForTimeout(2200);
    const drawerShot = path.join(outDir, "drawer.png");
    await page.screenshot({ path: drawerShot, fullPage: false });
    const drawerFacts = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      const opened = !!(d && d.classList.contains("open"));
      return {
        opened,
        symbol: (document.getElementById("d-symbol") || {}).textContent || null,
        text: opened ? d.innerText.replace(/\s+/g, " ").slice(0, 700) : null,
        chartPresent: !!(d && d.querySelector("canvas")),
      };
    });

    summary.runs.push({
      viewport: vp, bootMs, consoleErrors, pageErrors, remoteRequests,
      screens, drawer: { clicked: drawerOpened, shot: path.relative(REPO, drawerShot).replace(/\\/g, "/"), ...drawerFacts },
    });
    await ctx.close();
  }

  fs.writeFileSync(reportPath, JSON.stringify(summary, null, 2));
  console.log("capture report: " + path.relative(REPO, reportPath).replace(/\\/g, "/"));
  for (const r of summary.runs) {
    console.log(`  ${r.viewport}  boot=${r.bootMs}ms  consoleErrors=${r.consoleErrors.length}  pageErrors=${r.pageErrors.length}  remote=${r.remoteRequests.length}  drawer=${r.drawer.opened}`);
    for (const [k, v] of Object.entries(r.screens)) {
      console.log(`    ${k.padEnd(9)} routed=${v.routed} cards=${v.facts.cardCount} syms=${v.facts.uniqueCardTickers} hosts=[${v.facts.visibleHosts.join(",")}] overflow=${v.facts.horizOverflow}`);
    }
  }
  } catch (e) {
    summary.failure = String(e && e.stack || e);
    try { fs.writeFileSync(reportPath, JSON.stringify(summary, null, 2)); } catch (_) {}
    throw e;
  } finally {
    if (browser) await browser.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
