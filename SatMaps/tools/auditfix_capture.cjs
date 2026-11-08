/* Audit-fix verification probe (attr-satmaps-audit-fullgraph-20261004-001 P1 wave).
 * Runs against a PRODUCT staging build: rendered checks + bundle-shipped checks + shots.
 * CLI: node tools/auditfix_capture.cjs <staging.html> [outdir]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/auditfix_20261004");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const report = { file: process.argv[2], failures: [], consoleErrors: [], checks: {} };
  const page = await browser.newPage({ viewport: { width: 1600, height: 1050 } });
  page.on("pageerror", (e) => report.consoleErrors.push(String(e.message)));
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text()); });
  await page.goto(URLF(process.argv[2]));
  await page.waitForTimeout(2500);

  // 0) bundle-shipped checks: fix code present in the artifact
  report.checks.bundle = await page.evaluate(() => {
    const src = [...document.querySelectorAll("script")].map((s) => s.textContent || "").join("\n");
    return {
      floatFix: src.includes('typeof value === "number" ? value.toFixed(2)'),
      labelFix: src.includes("Above 50 DMA"),
      badgeFix: src.includes('"n=" + sr.n'),
      htmlDecodeFix: src.includes("function htmlDecode"),
      summaryTabindexFix: src.includes('lfSummary.setAttribute("tabindex", "-1")'),
    };
  });
  for (const [k, v] of Object.entries(report.checks.bundle)) if (!v) report.failures.push("bundle missing fix: " + k);

  // 1) Today: stat strip label
  await page.screenshot({ path: path.join(OUT, "today_full.png") });
  report.checks.statLabel = await page.evaluate(() => {
    const k = [...document.querySelectorAll(".pulse-k")].map((n) => n.textContent.trim());
    return { labels: k.slice(0, 12), hasAbove50: k.some((t) => /above 50 dma/i.test(t)) };
  });
  if (!report.checks.statLabel.hasAbove50) report.failures.push("stat strip label not shortened");

  // 2) Map: treemap shot (canvas label decode checked visually)
  await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("map"); } catch (e) {} });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: path.join(OUT, "map_treemap.png") });

  // 3) Breadth: sector badges + no "lates" clipping in DOM text
  await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("breadth"); } catch (e) {} });
  await page.waitForTimeout(1800);
  report.checks.sector = await page.evaluate(() => {
    const badge = document.querySelector(".bc-sector-n");
    const rows = [...document.querySelectorAll(".bc-sector-row")];
    return {
      badgeText: badge ? badge.textContent.trim() : null,
      badgeTitle: badge ? badge.title : null,
      rowsWithLates: rows.filter((r) => /lates( sample)?=/.test(r.textContent)).length,
      rowCount: rows.length,
    };
  });
  if (!report.checks.sector.badgeText || !/^n=/.test(report.checks.sector.badgeText)) report.failures.push("sector badge not n=");
  if (report.checks.sector.badgeTitle !== "latest non-null sample count") report.failures.push("sector badge title missing");
  if (report.checks.sector.rowsWithLates > 0) report.failures.push("sector rows still carry clipped latest= text");
  if (report.checks.sector.rowCount > 0) {
    try {
      const loc = page.locator(".bc-sector-rows");
      if (await loc.count()) await loc.screenshot({ path: path.join(OUT, "breadth_sector.png") });
    } catch (e) { report.failures.push("breadth shot: " + e.message.slice(0, 80)); }
  }

  // 4) Setups: facet summary focus ring
  await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("setups"); } catch (e) {} });
  await page.waitForTimeout(1800);
  report.checks.facet = await page.evaluate(() => {
    const f = document.getElementById("live-facet");
    if (!f) return { present: false };
    const s = f.querySelector(".lf-details summary");
    return {
      present: true,
      summaryTabindex: s ? s.getAttribute("tabindex") : null,
      focusedIsSummary: s ? (document.activeElement === s) : null,
      focusedTag: document.activeElement ? (document.activeElement.tagName + "." + document.activeElement.className).slice(0, 60) : null,
    };
  });
  if (report.checks.facet.present) {
    if (report.checks.facet.summaryTabindex !== null && report.checks.facet.summaryTabindex !== "-1") report.failures.push("facet summary tabindex not -1");
    if (report.checks.facet.summaryTabindex === null) report.checks.facet.note = "disabled state: no details block present (payload state checked via _s32_facet.cjs)";
    if (report.checks.facet.focusedIsSummary) report.failures.push("facet summary focused on load");
    try {
      const loc = page.locator("#live-facet");
      if (await loc.count()) await loc.screenshot({ path: path.join(OUT, "setups_facet.png") });
    } catch (e) { report.failures.push("facet shot: " + e.message.slice(0, 80)); }
  }

  // 5) Lab: queue cards
  await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("lab"); } catch (e) {} });
  await page.waitForTimeout(1800);
  report.checks.lab = await page.evaluate(() => {
    const qc = document.querySelector(".qc");
    const s = document.querySelector("details summary");
    return {
      qcCount: document.querySelectorAll(".qc").length,
      summaryPresent: !!s,
      summaryOutlineOnLoad: s ? getComputedStyle(s).outlineStyle : null,
    };
  });
  await page.screenshot({ path: path.join(OUT, "lab_board.png") });

  await browser.close();
  fs.writeFileSync(path.join(OUT, "auditfix_report.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1));
  console.log("FAILURES:", report.failures.length, "| console errors:", report.consoleErrors.length);
  process.exit(report.failures.length ? 1 : 0);
})();
