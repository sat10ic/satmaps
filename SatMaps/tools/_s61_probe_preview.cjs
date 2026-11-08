"use strict";
/* S-61 probe: measure the REFERENCE preview geometry at 1600/1280.
 * Usage: node tools/_s61_probe_preview.cjs design/previews/newsprint_ipo_lab.html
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
      await page.goto(URLF(target), { waitUntil: "load", timeout: 120000 });
      await page.waitForTimeout(500);
      // open the map page (tab 02)
      await page.locator("#tab-map").click();
      await page.waitForTimeout(300);
      const info = await page.evaluate(() => {
        const r = (sel) => { const el = document.querySelector(sel); if (!el) return null; const b = el.getBoundingClientRect(); return { left: Math.round(b.left), width: Math.round(b.width), top: Math.round(b.top) }; };
        const svg = document.querySelector("#position");
        const svgB = svg ? svg.getBoundingClientRect() : null;
        return {
          viewport: window.innerWidth,
          docScroll: document.documentElement.scrollWidth,
          ab: r(".ipo-preview"),
          labTwo: r("#map .lab-two"),
          rail: r("#map .lab-rail"),
          res: r("#map .lab-res"),
          pad: r("#map .lab-pad"),
          wrap: r("#scatter-view"),
          plot: r(".sc-plot"),
          svgBox: svgB ? { width: Math.round(svgB.width), left: Math.round(svgB.left) } : null,
          tray: r("#tray"),
          trayTop: r("#tray") ? r("#tray").top : null,
          plotTop: r(".sc-plot") ? r(".sc-plot").top : null,
          circleCount: document.querySelectorAll("#position circle.dot").length,
          trayText: (document.getElementById("tray") || {}).textContent ? document.getElementById("tray").textContent.replace(/\s+/g, " ").slice(0, 260) : null,
        };
      });
      console.log("PREVIEW WIDTH " + width + " :: " + JSON.stringify(info, null, 1));
      console.log("errors: " + JSON.stringify(errors));
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
