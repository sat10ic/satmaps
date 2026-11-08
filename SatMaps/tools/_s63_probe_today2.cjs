"use strict";
// S-63 quick probe 2: every TODAY plan row's stamp state + gate state for the three names.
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
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(URLF(process.argv[2]), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 180000 });
  const out = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#today .today-p-row"));
    return rows.map((r) => {
      const sym = r.getAttribute("data-sym");
      const row = DATA.rows.find((x) => x.s === sym);
      const plan = (typeof window.planFor === "function") ? window.planFor(row) : null;
      const stamp = r.querySelector(".p-trig-stamp, .p-withheld-stamp, .p-watch-stamp");
      return {
        sym,
        stamp: stamp ? stamp.className + " :: " + stamp.textContent : null,
        withheld: !!(plan && plan.withheld),
        reason: plan ? plan.withheldReason : null,
        pivot: plan && plan.lv ? plan.lv.pivot : null,
        px: row ? row.px : null,
        atrp20: row ? row.atrp20 : null,
        adr20: row ? row.adr20 : null,
      };
    });
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
