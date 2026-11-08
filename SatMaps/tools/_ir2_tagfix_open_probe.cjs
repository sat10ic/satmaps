#!/usr/bin/env node
/* tools/_ir2_tagfix_open_probe.cjs — IR2 tag-stack fix, runtime re-verification.
 *
 * Reproduces the 04:43/04:47 sequence that exposed the crash:
 *   6 sequential chart opens — KANOHAR, GLASSWALL, KANOHAR(reopen), SYMBIOTEC,
 *   DMCC, KANOHAR — on the SHIPPED artifact, with a pageerror/console-error
 *   collector installed BEFORE navigation.
 *
 * Unpatched artifact (sha 962aaad1…): 10 x
 *   "Uncaught TypeError: Cannot read properties of undefined (reading 'tagY')"
 * Guarded artifact (ui/js/chart_tv.js:1097 `if (!items.length) { ctx.restore(); return; }`):
 *   0 errors, charts still render (window.__chartBars per open).
 *
 * Usage:
 *   node tools/_ir2_tagfix_open_probe.cjs [artifact.html] [--out <report.json>]
 * Exit: 0 = 0 errors across all 6 opens and every open produced bars > 0;
 *       1 = errors and/or an empty chart; 2 = the tool itself could not run.
 * The artifact is opened over file:// and never written.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const HERE = path.resolve(__dirname, "..");
const argv = process.argv.slice(2);
const outIdx = argv.indexOf("--out");
const OUT = outIdx >= 0 ? argv[outIdx + 1] : path.join(HERE, "views", "build_checkpoints", "IR2_tagfix_open_report.json");
const ARTIFACT = argv.find((a) => a.endsWith(".html")) || "market_map_2026-09-22.html";
const HTML_PATH = path.isAbsolute(ARTIFACT) ? ARTIFACT : path.join(HERE, ARTIFACT);
const FILE_URL = "file:///" + HTML_PATH.replace(/\\/g, "/");

const SEQUENCE = ["KANOHAR", "GLASSWALL", "KANOHAR", "SYMBIOTEC", "DMCC", "KANOHAR"];

function sha256(p) {
  return crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
}

(async () => {
  if (!fs.existsSync(HTML_PATH)) {
    console.error("PROBE ERROR: artifact not found: " + HTML_PATH);
    process.exit(2);
  }
  const bytes = fs.statSync(HTML_PATH).size;
  const sha = sha256(HTML_PATH);

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String((e && e.message) || e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push("console: " + m.text());
  });

  await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(2500); // app boot / payload parse

  const boot = await page.evaluate(() => ({
    hasData: typeof window.DATA === "object" && window.DATA !== null,
    openFn: typeof window.openChartWorkspace === "function",
  }));
  if (!boot.hasData || !boot.openFn) {
    console.error("PROBE ERROR: app did not boot (DATA=" + boot.hasData + " openChartWorkspace=" + boot.openFn + ")");
    await browser.close();
    process.exit(2);
  }

  const opens = [];
  for (let i = 0; i < SEQUENCE.length; i++) {
    const sym = SEQUENCE[i];
    const before = errors.length;
    await page.evaluate((s) => {
      try {
        window.__chartBars = null;
        window.openChartWorkspace(s);
      } catch (e) {
        window.__openThrow = String((e && e.message) || e);
      }
    }, sym);
    await page.waitForTimeout(900);
    const read = await page.evaluate(() => ({
      bars: window.__chartBars,
      throwMsg: window.__openThrow || null,
      wsVisible: !!(document.getElementById("chart-workspace") &&
        document.getElementById("chart-workspace").classList.contains("active")),
    }));
    opens.push({ i: i + 1, sym, bars: read.bars, wsActive: read.wsVisible, openThrow: read.throwMsg, errorsSincePrevious: errors.slice(before) });
    console.log(
      "open " + (i + 1) + "/" + SEQUENCE.length + " " + sym +
      " | bars=" + read.bars +
      " | wsActive=" + read.wsVisible +
      " | errorsSincePrevious=" + (errors.length - before)
    );
  }
  await browser.close();

  const bad = opens.filter((o) => !(o.bars > 0) || o.errorsSincePrevious.length);
  const report = {
    artifact: HTML_PATH,
    bytes,
    sha256: sha,
    generated_at: new Date().toISOString(),
    sequence: SEQUENCE,
    total_errors: errors.length,
    errors,
    opens,
    verdict: bad.length === 0 ? "PASS" : "FAIL",
  };
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, JSON.stringify(report, null, 2) + "\n", "utf8");

  console.log("artifact: " + path.basename(HTML_PATH) + "  " + bytes + " B  sha256 " + sha);
  console.log("total page/console errors: " + errors.length);
  if (errors.length) errors.slice(0, 12).forEach((e) => console.log("  ERR " + e));
  console.log("bars per open: " + opens.map((o) => o.bars).join("/"));
  console.log("report: " + OUT);
  console.log("RECEIPT: " + (bad.length === 0 ? "PASS" : "FAIL") +
    " — " + opens.length + " chart opens, " + errors.length + " error(s), " +
    (bad.length ? bad.length + " opening(s) with errors or empty chart: " + bad.map((o) => o.sym).join(",") : "every opening rendered bars and raised nothing"));
  process.exit(bad.length === 0 ? 0 : 1);
})().catch((e) => {
  console.error("PROBE ERROR: " + (e && e.stack ? e.stack : e));
  process.exit(2);
});
