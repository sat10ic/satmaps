/* DIAGNOSTIC: why does computeLevels return null for COFORGE in this artifact?
 * Reads the raw plan fields off the real row and applies the levels.js:44 gate
 * by hand, so the reason is measured, not guessed.
 * CLI: <node> tools/_s70_plan_fields.cjs <artifact.html>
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

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  const out = await page.evaluate(() => {
    const rows = (window.DATA && DATA.rows) ? DATA.rows : [];
    const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;
    const gate = (r) => {
      const pivot = num(r.planPivot), stop = num(r.planStop);
      const why = [];
      if (pivot === null) why.push("planPivot missing/non-numeric");
      if (stop === null) why.push("planStop missing/non-numeric");
      if (pivot !== null && !(pivot > 0)) why.push("planPivot not > 0");
      if (stop !== null && !(stop > 0)) why.push("planStop not > 0");
      if (pivot !== null && stop !== null && !(stop < pivot)) why.push("planStop not < planPivot");
      return { pivot, stop, target: num(r.planTarget), passes: why.length === 0, why };
    };
    const names = ["COFORGE", "TRIDENT", "LTF"];
    const res = { total: rows.length, names: {} };
    for (const s of names) {
      const r = rows.find(x => (x.s || x.symbol) === s);
      res.names[s] = r ? { gate: gate(r), listedSessions: r.listedSessions, adr20: num(r.adr20), px: num(r.px), patternName: r.patternName || null } : "NOT IN PAYLOAD";
    }
    /* how many rows pass the levels.js gate, for context */
    let pass = 0; const samples = [];
    for (const r of rows) { const g = gate(r); if (g.passes) { pass++; if (samples.length < 5) samples.push({ s: r.s, pivot: g.pivot, stop: g.stop, target: g.target }); } }
    res.gatePass = { pass, total: rows.length, samples };
    return res;
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})();
