
"use strict";
const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1816, height: 950 }, colorScheme: "light" });
  await page.goto("file:///" + path.join(SATMAPS, "design/prototype/rts_game.html").split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  await page.keyboard.press("Enter");
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(SATMAPS, "views/light_decide.png") });
  console.log("shot -> views/light_decide.png");
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
