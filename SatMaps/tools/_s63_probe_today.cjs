"use strict";
// S-63 quick probe: does the TODAY plan row for the fixture symbol carry the EOD stamp,
// and does the drawer expose #d-obs-facet directly under #drawer-plan?
const fs = require("fs");
const path = require("path");
const CAND = [
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  path.join(process.cwd(), "node_modules", "playwright"),
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const artifact = process.argv[2] || "market_map_2026-10-01.html";
const symbol = process.argv[3] || "MRPL";
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 180000 });
  const out = await page.evaluate((sym) => {
    const rows = Array.from(document.querySelectorAll("#today .today-p-row"));
    const mine = rows.filter((r) => r.getAttribute("data-sym") === sym);
    const stamp = mine.length ? mine[0].querySelector(".p-trig-stamp, .p-withheld-stamp, .p-watch-stamp") : null;
    const plan = (typeof window.planFor === "function")
      ? window.planFor(DATA.rows.find((r) => r.s === sym)) : null;
    return {
      todayRowCount: rows.length,
      rowsForSymbol: mine.length,
      stampText: stamp ? stamp.textContent : null,
      stampClass: stamp ? stamp.className : null,
      withheld: !!(plan && plan.withheld),
      planPivot: plan && plan.lv ? plan.lv.pivot : null,
      planStop: plan && plan.lv ? plan.lv.stop : null,
      fzNames: (DATA.fzZone && DATA.fzZone.names) || [],
      hasFacetHost: !!document.getElementById("d-obs-facet"),
      drawerPlanNext: (() => {
        const plan = document.getElementById("drawer-plan");
        return plan ? (plan.nextElementSibling ? plan.nextElementSibling.id : null) : null;
      })(),
    };
  }, symbol);
  console.log(JSON.stringify({ out, errors }, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
