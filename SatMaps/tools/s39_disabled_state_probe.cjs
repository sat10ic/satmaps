/* S-39 disabled-state cold DOM probe — READ-ONLY against the EXISTING S-38 staging
 * artifact (no product build, no ui/ edit, no build_theme_matrix.py run).
 * Evidence only: the Quant preset must still be disabled ("Intraday candle data needed"),
 * show the not-a-zero-match disclaimer, and render ZERO result rows / zero result
 * buttons. Parity claims are explicitly WITHHELD, not merely untested.
 *
 * CLI: <codex-node> tools/s39_disabled_state_probe.cjs <artifact.html> [outdir]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s39");
fs.mkdirSync(OUT, { recursive: true });

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s38_screener_review_20261004_hermes02.html");
const report = { artifact, cases: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
const fail = (cond, msg) => { if (!cond) report.failures.push(msg); };

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  page.on("request", (r) => { if (!r.url().startsWith("file:")) report.remoteRequests.push(r.url()); });

  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 120000 });

  const route = await page.evaluate(() => {
    const b = document.querySelector('[data-view="screener"]');
    if (b) { b.click(); return "data-view"; }
    if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") { window.SATMAPS_EXPLORE.go("screener"); return "explore.go"; }
    return "none";
  });
  await page.waitForTimeout(1200);

  // The source-rule text lives in a COLLAPSED <details>. Expand the product's own
  // disclosure control in-page (do not read source text out of the bundle).
  await page.evaluate(() => {
    document.querySelectorAll("#screenerwrap details").forEach((d) => { d.open = true; });
  });
  await page.waitForTimeout(400);

  const cold = await page.evaluate(() => {
    const w = document.getElementById("screenerwrap");
    const txt = w ? w.innerText : "";
    const preset = (window.SATMAPS_SCREENER && window.SATMAPS_SCREENER.PRESETS || [])[0] || {};
    return {
      hostVisible: !!w && w.offsetParent !== null,
      presetId: preset.id, presetStatus: preset.status, dataThrough: preset.dataThrough === null,
      hasStatusNode: !!(w && w.querySelector(".sc-status")),
      statusText: (w && w.querySelector(".sc-status") ? w.querySelector(".sc-status").innerText : ""),
      hasNoResultsNode: !!(w && w.querySelector(".sc-no-results")),
      noResultsText: (w && w.querySelector(".sc-no-results") ? w.querySelector(".sc-no-results").innerText : ""),
      hasResultsBlock: !!(w && w.querySelector(".sc-results")),
      resultRows: w ? w.querySelectorAll(".sc-table tbody tr").length : -1,
      resultCards: w ? w.querySelectorAll(".sc-card").length : -1,
      resultButtons: w ? w.querySelectorAll(".sc-results button").length : -1,
      countsLine: (w && w.querySelector(".sc-results-counts") ? w.querySelector(".sc-results-counts").innerText : ""),
      watchButtons: w ? w.querySelectorAll(".sc-watch").length : -1,
      hasIntrCandleNeed: txt.indexOf("Intraday candle data needed") !== -1,
      hasNotZeroMatch: txt.indexOf("not a zero-match result") !== -1,
      ruleText: (w && w.querySelector(".sc-rule-details") ? w.querySelector(".sc-rule-details").innerText : ""),
      fullTextLen: txt.length,
    };
  });
  report.cases.push({ case: "A_cold_disabled_state", route, ...cold });

  fail(cold.hostVisible, "A: screener host not visible after route");
  fail(cold.presetStatus === "unavailable", `A: preset status is ${cold.presetStatus}, expected unavailable`);
  fail(cold.dataThrough === true, "A: preset dataThrough is not null");
  fail(cold.hasStatusNode && cold.hasIntrCandleNeed, "A: 'Intraday candle data needed' status missing");
  fail(cold.hasNoResultsNode && cold.hasNotZeroMatch, "A: not-a-zero-match disclaimer missing");
  fail(cold.hasResultsBlock === false, "A: a results block rendered while disabled");
  fail(cold.resultRows === 0, `A: ${cold.resultRows} result rows rendered while disabled`);
  fail(cold.resultCards === 0, `A: ${cold.resultCards} result cards rendered while disabled`);
  fail(cold.resultButtons === 0, `A: ${cold.resultButtons} result buttons rendered while disabled`);
  fail(cold.watchButtons === 0, `A: ${cold.watchButtons} Watch buttons rendered while disabled`);
  fail(cold.countsLine === "", "A: a counts line rendered while disabled");
  fail(cold.ruleText.indexOf("1.5") !== -1, "A: source rule text lost the 1.5 multiplier");
  fail(cold.ruleText.indexOf("signed") !== -1, "A: source rule text lost the signed denominator");

  await page.screenshot({ path: path.join(OUT, "s39_disabled_1600x1000.png") });

  // Laptop width: same assertions, no overflow, disabled state unchanged.
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.waitForTimeout(600);
  const lap = await page.evaluate(() => {
    const w = document.getElementById("screenerwrap");
    return {
      rows: w ? w.querySelectorAll(".sc-table tbody tr").length : -1,
      overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    };
  });
  report.cases.push({ case: "B_laptop_1280", ...lap });
  fail(lap.rows === 0, `B: ${lap.rows} rows at 1280x800 while disabled`);
  fail(lap.overflowX <= 0, `B: horizontal overflow ${lap.overflowX}px at 1280x800`);
  await page.screenshot({ path: path.join(OUT, "s39_disabled_1280x800.png") });

  // Re-mount with NO result payload must stay disabled (fixture path is opt-in).
  const remount = await page.evaluate(() => {
    const w = document.getElementById("screenerwrap");
    if (!window.SATMAPS_SCREENER) return { skipped: true };
    window.SATMAPS_SCREENER.mount(w, {});
    return {
      results: !!w.querySelector(".sc-results"),
      rows: w.querySelectorAll(".sc-table tbody tr").length,
      disclaimer: !!w.querySelector(".sc-no-results"),
    };
  });
  report.cases.push({ case: "C_remount_without_payload_stays_disabled", ...remount });
  if (!remount.skipped) {
    fail(remount.results === false, "C: remount with no payload rendered results");
    fail(remount.rows === 0, `C: remount with no payload rendered ${remount.rows} rows`);
    fail(remount.disclaimer === true, "C: remount lost the disclaimer");
  }

  report.parity = "WITHHELD — S-39 admission did not pass (FYERS auth blocked); no parity claim is made.";
  await browser.close();
  fs.writeFileSync(path.join(OUT, "s39_disabled_state_report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ artifact, failures: report.failures, consoleErrors: report.consoleErrors.length,
    pageErrors: report.pageErrors.length, remoteRequests: report.remoteRequests.length,
    cases: report.cases.length }, null, 2));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("PROBE_ERROR", e && e.message ? e.message : e); process.exit(2); });