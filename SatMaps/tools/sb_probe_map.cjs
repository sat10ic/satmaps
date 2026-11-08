#!/usr/bin/env node
/* tools/sb_probe_map.cjs - one-screen diagnostic for the Market (treemap) screen.
 *
 * The Signal wave baseline capture measured `market` as routed=true but with an
 * EMPTY visible-host list and a blank screenshot. This probe answers, for that one
 * screen and nothing else:
 *   - did SATMAPS_EXPLORE.go("market") run, and what is STATE.view afterwards?
 *   - is #map displayed, and what are its computed box + scrollHeight?
 *   - how many tile/rect/sector nodes exist inside it?
 *   - did the heatmap module get called, and did it throw?
 *   - what does #map actually contain, structurally, right after the route?
 *
 * CLI: node tools/sb_probe_map.cjs <artifact.html> [--settle MS] [--sync-css]
 * Read-only on product source. Prints a JSON blob.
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
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_probe_map.cjs <artifact.html> [--settle MS] [--sync-css]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const SETTLE = parseInt(arg("settle", "4000"), 10);
const VIEWPORT = arg("viewport", "1600x1000");
const SYNC = argv.includes("--sync-css");

let ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (SYNC) {
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
    + "\n/* ---- hero.css ---- */\n" + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
  const html = fs.readFileSync(ARTIFACT, "utf8");
  const a = html.indexOf("<style>"), b = html.indexOf("</style>", a);
  const out = path.join(REPO, ".sb_synccss", "probe_" + path.basename(ARTIFACT));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, html.slice(0, a + 7) + css + html.slice(b));
  ARTIFACT = out;
}

(async () => {
  const { chromium } = loadPlaywright();
  const [w, h] = VIEWPORT.split("x").map(Number);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => errs.push("PAGEERROR " + String(e.message).slice(0, 300)));

  await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.getElementById("cards-map-slot") &&
    document.getElementById("cards-map-slot").querySelectorAll(".card").length > 0, { timeout: 120000 }).catch(() => {});
  await page.waitForTimeout(SETTLE);

  const before = await page.evaluate(() => ({
    stateView: typeof STATE !== "undefined" ? STATE.view : null,
    mode: typeof STATE !== "undefined" ? STATE.mode : null,
    beginnerStep: typeof STATE !== "undefined" ? STATE.beginnerStep : null,
    hasExplore: !!window.SATMAPS_EXPLORE,
    hasRenderHeatmap: typeof renderHeatmap === "function",
    hasRender: typeof render === "function",
    mapParent: (() => { const m = document.getElementById("map"); return m && m.parentElement ? m.parentElement.id || m.parentElement.className : null; })(),
    mapChildren: (() => { const m = document.getElementById("map"); return m ? m.children.length : -1; })(),
  }));

  // Route exactly the way the app's own nav does.
  const routed = await page.evaluate(() => {
    try { window.SATMAPS_EXPLORE.go("market"); return true; } catch (e) { return String(e.message); }
  });
  await page.waitForTimeout(3500);

  const after = await page.evaluate(() => {
    const m = document.getElementById("map");
    const slot = document.getElementById("cards-map-slot");
    const hero = document.getElementById("cards-hero");
    const layout = document.getElementById("today-hero-layout");
    const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), display: cs.display, visibility: cs.visibility, overflow: cs.overflow }; };
    let hmRoot = null, hmCount = 0;
    try { hmRoot = document.querySelector(".hm-root"); hmCount = document.querySelectorAll(".hm-root").length; } catch (_) {}
    return {
      stateView: typeof STATE !== "undefined" ? STATE.view : null,
      hosts: {
        map: box(m), slot: box(slot), hero: box(hero), layout: box(layout),
      },
      layoutClasses: layout ? layout.className : null,
      cardSlotDisplay: slot ? slot.style.display : null,
      heroDisplay: hero ? hero.style.display : null,
      mapInlineDisplay: m ? m.style.display : null,
      mapInnerHTMLHead: m ? m.innerHTML.slice(0, 600) : null,
      mapInnerHTMLLen: m ? m.innerHTML.length : -1,
      nodeCounts: m ? {
        all: m.querySelectorAll("*").length,
        canvas: m.querySelectorAll("canvas").length,
        svg: m.querySelectorAll("svg").length,
        rect: m.querySelectorAll("rect").length,
        tiles: m.querySelectorAll(".tile, .hm-tile, [data-sector]").length,
        sector: m.querySelectorAll(".sector, .hm-sector").length,
      } : null,
      hmRootCount: hmCount,
      hmRootBox: box(hmRoot),
      bodyScroll: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight },
      viewport: { w: innerWidth, h: innerHeight },
    };
  });

  const shot = path.join(REPO, "views", "audit", "_map_probe", "map_probe.png");
  fs.mkdirSync(path.dirname(shot), { recursive: true });
  await page.screenshot({ path: shot });

  console.log(JSON.stringify({ artifact: path.relative(REPO, ARTIFACT), before, routed, after, errors: errs, shot: path.relative(REPO, shot) }, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
