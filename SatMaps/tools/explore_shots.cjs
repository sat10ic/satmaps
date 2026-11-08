/* tools/explore_shots.cjs — viewport-sized screenshots of each Explore screen.
 *
 * The full-page captures written by explore_probe.cjs are too large for the vision
 * step to load (Request timed out on a 249 KB / 5,000px capture, 2026-09-26), so
 * this writes one VIEWPORT-sized shot per screen, which is what a reviewer needs
 * anyway: the first screenful, at real size.
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const SHOTS = path.join(ROOT, "views", "audit", "explore");
const SCREENS = ["today", "market", "breadth", "setups", "record"];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  fs.mkdirSync(SHOTS, { recursive: true });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(3500);
  for (const s of SCREENS) {
    await page.evaluate((scr) => {
      if (scr === "today") window.SATMAPS_EXPLORE.goToday();
      else window.SATMAPS_EXPLORE.go(scr);
    }, s);
    await page.waitForTimeout(1800);
    const f = path.join(SHOTS, `vp_${s}.png`);
    await page.screenshot({ path: f });
    console.log(s, fs.statSync(f).size, "bytes");
  }
  await browser.close();
})();
