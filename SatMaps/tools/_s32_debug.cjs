/* S-32 facet debug (read-only): dump in-page state of the health table. */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(URLF(process.argv[2]), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 120000 });
  await page.evaluate(() => {
    const b = [...document.querySelectorAll("button")].find((x) => (x.textContent || "").trim().toUpperCase() === "SETUPS");
    if (b) b.click();
  });
  await page.waitForTimeout(1600);
  const dump = await page.evaluate(() => {
    const doc = window.LIVE_SHORTLIST;
    const f = document.getElementById("live-facet");
    const tbl = f && f.querySelector(".lf-table");
    const tb = f && f.querySelector(".lf-table tbody");
    return {
      hasDoc: !!doc,
      healthRowsLen: doc && doc.analytics && doc.analytics.health ? (doc.analytics.health.rows || []).length : null,
      healthRow0Keys: doc && doc.analytics && doc.analytics.health && doc.analytics.health.rows[0] ? Object.keys(doc.analytics.health.rows[0]) : null,
      tablePresent: !!tbl,
      tableOuterLen: tbl ? tbl.outerHTML.length : 0,
      tbodyPresent: !!tb,
      tbodyTrCount: tb ? tb.querySelectorAll("tr").length : null,
      tbodyHTML: tb ? tb.outerHTML.slice(0, 400) : null,
      tableTailHTML: tbl ? tbl.outerHTML.slice(-400) : null,
    };
  });
  console.log(JSON.stringify({ dump, errs }, null, 2));
  await browser.close();
})();
