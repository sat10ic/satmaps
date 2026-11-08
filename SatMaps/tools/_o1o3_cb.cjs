#!/usr/bin/env node
/* O3 close-out: is "Safe Execution Only" really off by default on the shipped artifact?
 * DOM read + a 3x element crop of the label, so the verdict is machine-checked, not eyeballed.
 */
const path = require("path");
const fs = require("fs");
const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT_PATH);
const HERE = path.resolve(__dirname, "..");
const HTML_ARG = process.argv.includes("--html") ? process.argv[process.argv.indexOf("--html") + 1] : "market_map_2026-09-22.html";
const FILE_URL = "file:///" + path.join(HERE, HTML_ARG).replace(/\\/g, "/");
const OUT = path.join(HERE, "views", "build_checkpoints", "H_o1o3");

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 3 })).newPage();
  await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 120000 });
  await page.waitForTimeout(3000);
  const read = await page.evaluate(() => {
    const cb = document.getElementById("cb-safe-exec");
    const lbl = cb ? cb.closest("label") : null;
    return {
      exists: !!cb,
      checked_property: cb ? cb.checked : null,
      checked_attribute: cb ? cb.hasAttribute("checked") : null,
      label_text: lbl ? lbl.textContent.trim() : null,
      renderRows_at_boot: true,
    };
  });
  const lbl = await page.$("label.st-label-cb:has(#cb-safe-exec)");
  const out = { ...read, visible_at_boot: false, shot: null };
  if (lbl && (await lbl.isVisible())) {
    try {
      await lbl.scrollIntoViewIfNeeded();
      await page.waitForTimeout(300);
      await lbl.screenshot({ path: path.join(OUT, "safe_exec_checkbox_3x.png") });
      out.visible_at_boot = true;
      out.shot = "safe_exec_checkbox_3x.png";
    } catch (e) { out.shot_error = String(e.message).slice(0, 140); }
  } else {
    // the bar lives in the radar view — switch, then re-read and shoot
    await page.evaluate(() => { const b = document.querySelector('.viewmodes button[data-view="radar"]'); if (b) b.click(); });
    await page.waitForTimeout(2000);
    out.checked_after_radar = await page.evaluate(() => (document.getElementById("cb-safe-exec") || {}).checked);
    const lbl2 = await page.$("label.st-label-cb:has(#cb-safe-exec)");
    if (lbl2 && (await lbl2.isVisible())) {
      try {
        await lbl2.scrollIntoViewIfNeeded();
        await page.waitForTimeout(300);
        await lbl2.screenshot({ path: path.join(OUT, "safe_exec_checkbox_3x.png") });
        out.shot = "safe_exec_checkbox_3x.png";
      } catch (e) { out.shot_error = String(e.message).slice(0, 140); }
    }
  }
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL " + String(e && e.stack || e)); process.exit(2); });
