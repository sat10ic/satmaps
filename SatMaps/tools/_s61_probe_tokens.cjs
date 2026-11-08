"use strict";
/* quick probe: which internal-token regex matches inside the IPO section text */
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
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    page.setDefaultTimeout(30000);
    await page.goto(URLF(target), { waitUntil: "load", timeout: 240000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 120000 });
    const more = page.locator("#nav-more");
    if (await more.count()) await more.click();
    await page.locator('[data-screen="lab"]').click();
    await page.locator("#lab-v1-artboard-ipo").waitFor({ state: "visible" });
    const hits = await page.evaluate(() => {
      const text = document.getElementById("lab-v1-artboard-ipo").textContent;
      const re = /DEC-\d|entry_cols|\bbaseHi\b|\bbaseLo\b|\badr20\b|\bnull\b|\bundefined\b|\bNaN\b/g;
      const out = [];
      let m;
      while ((m = re.exec(text)) && out.length < 10) {
        out.push({ token: m[0], context: text.slice(Math.max(0, m.index - 90), m.index + 90).replace(/\s+/g, " ") });
      }
      return out;
    });
    console.log(JSON.stringify(hits, null, 1));
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
