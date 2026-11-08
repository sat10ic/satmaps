/* One-shot page screenshot: node tools/_shot_page.cjs <html> <out.png> [width] [height] [clipSel] */
"use strict";
const path = require("path");
const CAND = ["C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  path.join(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(__dirname, "..", "node_modules", "playwright"), "playwright"];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
(async () => {
  const { chromium } = lp();
  const [html, out] = process.argv.slice(2);
  const w = parseInt(process.argv[4] || "1600", 10), h = parseInt(process.argv[5] || "1050", 10);
  const sel = process.argv[6] || null;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.goto("file:///" + path.resolve(html).split(String.fromCharCode(92)).join("/"));
  await page.waitForTimeout(1200);
  if (sel) {
    const el = await page.$(sel);
    if (el) { await el.screenshot({ path: path.resolve(out) }); }
    else { throw new Error("selector not found: " + sel); }
  } else {
    await page.screenshot({ path: path.resolve(out) });
  }
  await browser.close();
  console.log("shot:", path.resolve(out));
})();
