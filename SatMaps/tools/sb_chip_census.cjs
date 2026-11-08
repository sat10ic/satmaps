/* Where do the stock chips actually live in the rendered page?
 * Counts .chip elements per container so a glyph count can be compared against
 * the right denominator instead of against the whole payload. */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const ART = path.join(REPO, process.argv[2] || "market_map_preview_signal.html");

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll(".chip").length > 0, { timeout: 240000 }).catch(() => {});
  await page.waitForTimeout(4000);
  const info = await page.evaluate(() => {
    const all = [...document.querySelectorAll(".chip")];
    const byParent = {};
    for (const c of all) {
      const par = c.closest(".cards") || c.parentElement;
      const key = par ? (par.id ? "#" + par.id : par.className.toString().slice(0, 40)) : "none";
      byParent[key] = (byParent[key] || 0) + 1;
    }
    const inSlot = document.querySelectorAll("#cards-map-slot .chip").length;
    return {
      totalChips: all.length,
      inCardsMapSlot: inSlot,
      distinctSymbols: new Set(all.map((c) => (c.getAttribute("data-symbol") || "").trim()).filter(Boolean)).size,
      cardsInSlot: document.querySelectorAll("#cards-map-slot .card").length,
      cardsAnywhere: document.querySelectorAll(".card").length,
      topParents: Object.entries(byParent).sort((a, b) => b[1] - a[1]).slice(0, 8),
    };
  });
  console.log(JSON.stringify(info, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
