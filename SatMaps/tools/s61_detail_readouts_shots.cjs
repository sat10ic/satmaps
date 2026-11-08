"use strict";
/* S-61 evidence capture: the stock-detail readouts row (5-day persistence,
 * identifiers, multi-clock momentum, ATR gauge, listing age) and the S-60 plan
 * graphic at true viewport 1600/1280. One-off capture for the audit folder.
 * Usage: node tools/s61_detail_readouts_shots.cjs <artifact.html>
 */
const fs = require("fs");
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
const OUT = path.join(path.resolve(__dirname, ".."), "views", "audit", "s61");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: width === 1600 ? 1000 : 800 } });
      page.setDefaultTimeout(30000);
      const errors = [];
      page.on("pageerror", (e) => errors.push(String(e)));
      page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(m.text()); });
      await page.goto(URLF(target), { waitUntil: "load", timeout: 240000 });
      await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 120000 });
      const more = page.locator("#nav-more");
      if (await more.count()) await more.click();
      await page.locator('[data-screen="lab"]').click();
      await page.locator("#lab-v1-artboard-ipo").waitFor({ state: "visible" });
      await page.locator("#lab-ipo-tab-detail").click();
      await page.locator(".lab-ipo-readouts").scrollIntoViewIfNeeded();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, `s61_product_detail_readouts_${width}.png`) });
      await page.locator(".lab-ipo-agebar").scrollIntoViewIfNeeded();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, `s61_product_detail_agebar_${width}.png`) });
      await page.locator(".lab-ipo-detail-body .sm-needed").scrollIntoViewIfNeeded();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, `s61_product_detail_plangraphic_${width}.png`) });
      console.log(`width ${width}: readouts + agebar + plan graphic captured; errors: ${JSON.stringify(errors)}`);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
