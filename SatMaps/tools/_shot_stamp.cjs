// tools/_shot_stamp.cjs - capture the diegetic stamp proof: ack brief, stamp a WATCH + a SKIP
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
  await page.keyboard.press("Enter");          // acknowledge brief -> decide
  await page.keyboard.press("Enter");          // pin card 1
  await page.keyboard.press("w");              // WATCH stamp
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");          // pin card 2
  await page.keyboard.press("s");              // SKIP reason menu
  await page.keyboard.press("ArrowDown");      // "wide stop"
  await page.keyboard.press("Enter");
  await page.evaluate(() => { window.scrollTo(0, document.querySelector("#roster").getBoundingClientRect().top + window.scrollY - 160); });
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(SATMAPS, "views/desk_stamps.png") });
  console.log("shot -> views/desk_stamps.png; errors:", errs.length ? errs : "none");
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
