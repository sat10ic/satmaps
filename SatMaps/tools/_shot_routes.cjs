// tools/_shot_routes.cjs - light-theme captures of every route
"use strict";
const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1816, height: 950 }, colorScheme: "light" });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + path.join(SATMAPS, "design/prototype/rts_game.html").split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  await page.evaluate(() => { window.__RTS_API.acknowledgeBrief(); });
  await page.waitForTimeout(400);
  for (const r of ["map", "dossier", "quadrant", "dispatch"]) {
    await page.evaluate((s) => window.__RTS_API.setScreen(s), r);
    await page.waitForTimeout(350);
    await page.screenshot({ path: path.join(SATMAPS, "views/light_" + r + ".png") });
    console.log("shot -> views/light_" + r + ".png");
  }
  console.log("errors:", errs.length ? errs : "none");
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
