"use strict";
/* S-61 probe: current product IPO section structure + measured widths.
 * Usage: node tools/_s61_probe_ui.cjs <artifact.html>   (foreground; redirect output to a file)
 */
const path = require("path");
const CAND = [
  path.join(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(__dirname, "..", "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const target = path.resolve(process.argv[2]);

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: width === 1600 ? 1000 : 800 } });
      page.setDefaultTimeout(30000);
      const errors = [];
      page.on("pageerror", (e) => errors.push(String(e)));
      await page.goto(URLF(target), { waitUntil: "load", timeout: 240000 });
      await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 120000 });
      const more = page.locator("#nav-more");
      if (await more.count()) await more.click();
      await page.locator('[data-screen="lab"]').click();
      await page.locator("#lab-v1-artboard-ipo").waitFor({ state: "visible" });
      const info = await page.evaluate(() => {
        const sec = document.getElementById("lab-v1-artboard-ipo");
        const wrap = document.getElementById("labwrap");
        const pageEl = document.querySelector(".lab-page") || document.getElementById("lab-screen");
        const sc = sec.querySelector(".lab-ipo-scatter");
        const map = sec.querySelector(".lab-ipo-map");
        const grid = sec.querySelector(".lab-ipo-position-grid");
        const out = {
          labwrap: wrap ? wrap.getBoundingClientRect().width : null,
          labpage: pageEl ? pageEl.getBoundingClientRect().width : null,
          section: sec.getBoundingClientRect().width,
          map: map ? map.getBoundingClientRect().width : null,
          grid: grid ? grid.getBoundingClientRect().width : null,
          scatter: sc ? sc.getBoundingClientRect().width : null,
          viewport: window.innerWidth,
          docScroll: document.documentElement.scrollWidth,
          children: [...sec.children].map((c) => `${c.tagName}.${c.className}`).slice(0, 40),
          scatterCircles: sec.querySelectorAll(".lab-ipo-scatter circle").length,
          stateCounts: sec.getAttribute("data-selected-cohort-count"),
          mapText: (sec.querySelector(".lab-ipo-map") || {}).textContent ? sec.querySelector(".lab-ipo-map").textContent.replace(/\s+/g, " ").slice(0, 400) : null,
        };
        return out;
      });
      console.log("WIDTH " + width + " :: " + JSON.stringify(info, null, 1));
      console.log("errors: " + JSON.stringify(errors));
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
