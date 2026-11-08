/* Find what puts the masthead 14px off the left edge, and check the stat cells. */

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

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1392, height: 900 }, deviceScaleFactor: 2 });
  await page.goto("file:///" + path.join(REPO, ".sb_synccss", "hdr.html").replace(/\\/g, "/"), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(3500);

  const out = await page.evaluate(() => {
    const chain = [];
    let n = document.querySelector(".map-header");
    while (n && n.tagName !== "HTML") {
      const cs = getComputedStyle(n);
      const r = n.getBoundingClientRect();
      if (r.x !== 0 || cs.marginLeft !== "0px" || cs.paddingLeft !== "0px") {
        chain.push({
          el: n.tagName + "." + String(n.className || "").slice(0, 40),
          x: Math.round(r.x), w: Math.round(r.width),
          margin: cs.margin, padding: cs.padding, display: cs.display, maxWidth: cs.maxWidth,
        });
      }
      n = n.parentElement;
    }
    const items = [...document.querySelectorAll("#pulse-strip .pulse-item")].map((it) => {
      const k = it.querySelector(".pulse-k"), v = it.querySelector(".pulse-v");
      const r = it.getBoundingClientRect();
      return {
        text: it.innerText.replace(/\s+/g, " ").trim().slice(0, 24),
        box: { x: Math.round(r.x), w: Math.round(r.width), h: Math.round(r.height) },
        kSize: k ? getComputedStyle(k).fontSize : null,
        kColor: k ? getComputedStyle(k).color : null,
        vSize: v ? getComputedStyle(v).fontSize : null,
        flexDir: getComputedStyle(it).flexDirection,
      };
    });
    return {
      offsetChain: chain,
      bodyMargin: getComputedStyle(document.body).margin,
      bodyPadding: getComputedStyle(document.body).padding,
      statStripDisplay: getComputedStyle(document.getElementById("pulse-strip")).display,
      statGridCols: getComputedStyle(document.getElementById("pulse-strip")).gridTemplateColumns,
      items,
    };
  });
  console.log(JSON.stringify(out, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
