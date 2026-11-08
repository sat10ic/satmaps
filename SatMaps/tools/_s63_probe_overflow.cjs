"use strict";
const path = require("path");
const CAND = [
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  path.join(process.cwd(), "node_modules", "playwright"),
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  for (const f of process.argv.slice(2)) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    await page.goto(URLF(f), { waitUntil: "load", timeout: 300000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
    await page.waitForTimeout(600);
    const out = await page.evaluate(() => {
      const over = document.documentElement.scrollWidth - window.innerWidth;
      let widest = null;
      if (over > 1) {
        const all = Array.from(document.querySelectorAll("body *"));
        let max = 0;
        for (const el of all) {
          const r = el.getBoundingClientRect();
          if (r.width > max && r.right > window.innerWidth + 2) { max = r.width; widest = (el.id ? "#" + el.id : el.tagName + "." + String(el.className).slice(0, 40)); }
        }
      }
      return { scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth, over, widest };
    });
    console.log(path.basename(f), JSON.stringify(out));
    await page.close();
  }
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
