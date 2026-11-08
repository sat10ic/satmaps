"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "node_modules", "playwright"),
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const artifact = process.argv[2];

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console:" + m.text().slice(0, 200)); });
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  for (const wait of [4000, 8000, 15000]) {
    await page.waitForTimeout(wait === 4000 ? 4000 : 4000);
    const st = await page.evaluate(() => {
      const ids = ["s1-cards", "s1", "fz-zone", "stocklist", "cards", "drawer", "drawerclose", "tradeplan"];
      const host = {};
      for (const i of ids) { const el = document.getElementById(i); host[i] = el ? { y: Math.round(el.getBoundingClientRect().y), w: Math.round(el.getBoundingClientRect().width), txt: (el.textContent || "").trim().slice(0, 50) } : null; }
      return {
        readyState: document.readyState,
        title: document.title,
        bodyLen: (document.body.innerText || "").length,
        bodyHead: (document.body.innerText || "").trim().slice(0, 400),
        scBody: document.querySelectorAll(".sc-body").length,
        scSym: document.querySelectorAll(".sc-sym").length,
        sections: [...document.querySelectorAll("[data-route],.screen,.screen-tab,nav a")].slice(0, 12).map((e) => (e.id || "") + "|" + (e.dataset.route || "") + "|" + (e.textContent || "").trim().slice(0, 24)),
        host,
        hasOpenDrawer: typeof window.openDrawer,
        rows: (window.ROWS || window.__ROWS || (window.STATE && STATE.ROWS) || []).length,
      };
    });
    console.log("=== after " + wait + "ms ===");
    console.log(JSON.stringify(st, null, 1).slice(0, 2200));
  }
  await page.screenshot({ path: path.join(REPO, "views", "audit", "ux02_stock_path_orch11", "boot_state.png") });
  console.log("errors: " + JSON.stringify(errs.slice(0, 5)));
  await browser.close();
})().catch((e) => { console.error("crash", e.message); process.exit(3); });