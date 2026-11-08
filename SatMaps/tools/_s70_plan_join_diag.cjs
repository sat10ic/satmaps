/* DIAGNOSTIC (not a gate): is the drawer's empty PLAN an honest engine
 * "no published plan" state, or a broken join between the analyst fixture and
 * the drawer? Reads the REAL row out of the artifact and asks the engine.
 * CLI: <node> tools/_s70_plan_join_diag.cjs <artifact.html>
 */
"use strict";
const path = require("path"), fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();
const artifact = process.argv[2] || path.join(REPO, "views", "staging", "ux_s70fix_20261006_orch17.html");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("pageerror", e => console.log("PAGEERROR", String(e)));
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  const out = await page.evaluate(() => {
    const rows = (window.DATA && DATA.rows) ? DATA.rows : [];
    const pick = ["COFORGE", "TRIDENT", "LTF"];
    const res = { rowCount: rows.length, names: {} };
    for (const s of pick) {
      const r = rows.find(x => (x.s || x.symbol) === s);
      if (!r) { res.names[s] = "NOT IN PAYLOAD"; continue; }
      let lv = null, err = null, style = null;
      try {
        /* EXACTLY the drawer's own call (app.js:1827-1831). A wrong signature
           here returned null for every row and would have looked like "the
           whole payload has no plan" - a false alarm. */
        const regime = (window.DATA && DATA.regime) ? DATA.regime.regime : null;
        style = (typeof window.resolveEntryStyle === "function") ? window.resolveEntryStyle(r, regime) : null;
        lv = (typeof computeLevels === "function")
          ? computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, entryStyle: style })
          : "computeLevels missing";
      } catch (e) { err = String(e).slice(0, 160); }
      res.names[s] = {
        close: r.c, style,
        levels: lv && typeof lv === "object" ? {
          pivot: lv.pivot, entry: lv.entry, entryPrice: lv.entryPrice, stop: lv.stop, target: lv.target,
          shares: lv.shares, riskRupees: lv.riskRupees,
          refuseKind: lv.refuseKind, refuseReason: lv.refuseReason, stopBand: lv.stopBand, entryState: lv.entryState,
        } : String(lv),
        err,
      };
    }
    /* how many rows in the WHOLE artifact carry a usable engine plan */
    let withPlan = 0, refused = 0, noLevels = 0;
    for (const r of rows) {
      let lv = null;
      try {
        const regime = (window.DATA && DATA.regime) ? DATA.regime.regime : null;
        const style = (typeof window.resolveEntryStyle === "function") ? window.resolveEntryStyle(r, regime) : null;
        lv = (typeof computeLevels === "function")
          ? computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, entryStyle: style })
          : null;
      } catch (_) {}
      if (!lv) { noLevels++; continue; }
      if (lv.stopBand === "refuse" || lv.refuseKind) { refused++; continue; }
      if (typeof lv.entryPrice === "number" && typeof lv.stop === "number" && typeof lv.target === "number") withPlan++;
    }
    res.payloadCoverage = { withPlan, refused, noLevels, total: rows.length };
    return res;
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})();
