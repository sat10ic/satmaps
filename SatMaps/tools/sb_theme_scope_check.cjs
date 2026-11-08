"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const candidates = [
  path.join(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(__dirname, "..", "node_modules", "playwright"),
  "playwright",
];
let chromium;
for (const candidate of candidates) {
  try { chromium = require(candidate).chromium; break; } catch (_) {}
}
if (!chromium) throw new Error("Playwright is unavailable from the configured workspace candidates");

const artifact = path.resolve(process.argv[2] || "");
const wave = process.argv[3];
if (!process.argv[2] || !wave || !/^[a-z0-9_-]+$/i.test(wave)) {
  console.error("usage: node tools/sb_theme_scope_check.cjs <artifact.html> <unique-wave-id>");
  process.exit(2);
}
const root = path.resolve(__dirname, "..");
const outputDir = path.join(root, "views", "audit", wave, "theme-scope");
const reportPath = path.join(outputDir, "report.json");
const report = { artifact: path.basename(artifact), artifactSha256: null, wave, checks: [], failures: [], pageErrors: [], remoteRequests: [], screenshots: [] };
let browser = null;
const check = (name, pass, evidence) => {
  const item = { name, pass: !!pass, evidence };
  report.checks.push(item);
  if (!item.pass) report.failures.push(name);
};
const save = () => {
  fs.mkdirSync(outputDir, { recursive: true });
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
};
const fileUrl = "file:///" + artifact.replace(/\\/g, "/");

(async () => {
  try {
    if (!fs.existsSync(artifact)) throw new Error("artifact not found: " + artifact);
    report.artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await context.newPage();
    page.on("pageerror", error => report.pageErrors.push(String(error && error.message || error)));
    page.on("console", message => { if (message.type() === "error") report.pageErrors.push("console: " + message.text()); });
    page.on("request", request => { if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url()); });
    await page.goto(fileUrl, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && document.querySelector("#map .card .cardhead .row1"), null, { timeout: 180000 });
    await page.evaluate(() => window.scrollTo(0, 0));
    const card = await page.evaluate(() => {
      const el = document.querySelector("#map .card");
      if (!el) return null;
      const name = decodeURIComponent(el.id.slice("card-".length));
      const filtered = filteredRows().filter(row => row.sub === name);
      const values = filtered.map(row => valueOf(row, STATE.period)).filter(value => value !== null && value !== undefined);
      const expectedBreadth = values.length ? Math.round(values.filter(value => value > 0).length * 100 / values.length) : null;
      const rawThemeMembers = (DATA.rows || []).filter(row => row.sub === name).length;
      const metrics = [...el.querySelectorAll(".card-meta-line")].map(metric => ({
        label: metric.querySelector("span")?.textContent.trim() || "",
        value: metric.querySelector("b")?.textContent.trim() || "",
        title: metric.getAttribute("title") || "",
      }));
      const breadthMetric = metrics.find(metric => metric.label === "breadth") || null;
      const displayedBreadth = breadthMetric && breadthMetric.value.match(/-?\d+(?:\.\d+)?/)
        ? Number(breadthMetric.value.match(/-?\d+(?:\.\d+)?/)[0]) : null;
      return { id: el.id, name, filteredRows: filtered.length, rawThemeMembers, expectedBreadth, displayedBreadth, metrics };
    });
    check("visible card labels disclose filtered versus theme aggregate scopes", !!card &&
      card.metrics.some(metric => metric.label === "breadth" && /active filters/.test(metric.title)) &&
      card.metrics.some(metric => metric.label === "turnover" && /All-theme/.test(metric.title)) &&
      card.metrics.some(metric => metric.label === "group RS" && /All-theme/.test(metric.title)) &&
      card.expectedBreadth !== null && card.displayedBreadth === card.expectedBreadth, card);
    check("independent DATA.rows sub-count provides a raw all-theme member oracle", !!card &&
      card.rawThemeMembers > 0, card && { name: card.name, rawThemeMembers: card.rawThemeMembers });
    if (card) {
      const file = path.join(outputDir, "card-scope.png");
      await page.screenshot({ path: file, fullPage: false });
      report.screenshots.push(path.basename(file));
      await page.locator("#map .card .cardhead .row1").first().click();
      await page.waitForFunction(() => {
        const drawer = document.getElementById("theme-drawer");
        return !!(drawer && drawer.classList.contains("open") && !drawer.hidden && drawer.getBoundingClientRect().width > 0);
      }, null, { timeout: 15000 });
      await page.waitForTimeout(700);
      const drawer = await page.evaluate(() => {
        const el = document.getElementById("theme-drawer");
        const rect = el.getBoundingClientRect();
        const style = getComputedStyle(el);
        const name = decodeURIComponent((document.querySelector("#map .card") || {}).id.slice("card-".length));
        const rawRows = (DATA.rows || []).filter(row => row.sub === name);
        const meta = (document.getElementById("td-meta") || {}).textContent || "";
        const title = (document.getElementById("td-title") || {}).textContent || "";
        const match = meta.match(/^(\d+) all-theme names/);
        return { name, title, allThemeMembers: rawRows.length, meta, reportedMembers: match ? Number(match[1]) : null,
          open: !!document.querySelector("#theme-drawer.open"),
          rect: { x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height) },
          style: { position: style.position, right: style.right, visibility: style.visibility, display: style.display, zIndex: style.zIndex, opacity: style.opacity } };
      });
      check("Theme drawer count and copy use the all-theme member scope", drawer.open &&
        drawer.reportedMembers === drawer.allThemeMembers && /all-theme rVol/.test(drawer.meta) && /all-theme names/.test(drawer.meta), drawer);
      const drawerFile = path.join(outputDir, "theme-drawer-scope.png");
      await page.screenshot({ path: drawerFile, fullPage: false });
      report.screenshots.push(path.basename(drawerFile));

      const sourceStatus = await page.evaluate(() => {
        const host = document.querySelector("#theme-drawer");
        const rows = [...(host?.querySelectorAll(".td-data-status-row") || [])].map(row => ({
          text: row.innerText.replace(/\s+/g, " ").trim(),
          rect: (() => { const r = row.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; })(),
        }));
        const sections = [...(host?.querySelectorAll(".td-sec") || [])];
        const hasSection = name => sections.some(section => section.querySelector(".td-flag")?.textContent.trim() === name);
        return { rows, timingExists: hasSection("TIMING"), checklistExists: hasSection("CHECKLIST"),
          panelText: host?.querySelector("#td-body")?.innerText.replace(/\s+/g, " ").trim() || "" };
      });
      const statusesNamed = sourceStatus.timingExists && sourceStatus.checklistExists && sourceStatus.rows.length === 4 &&
        sourceStatus.panelText.includes("Lifecycle state age Unavailable") &&
        sourceStatus.panelText.includes("Seasonality · row 83 Queued · not run") &&
        sourceStatus.panelText.includes("Risk-adjusted momentum · row 84 Queued · not run") &&
        sourceStatus.panelText.includes("PIN-15-002 checklist Not evaluated") &&
        sourceStatus.panelText.includes("not included in this payload");
      check("Theme timing/checklist panels name unavailable inputs and queued no-run studies", statusesNamed, sourceStatus);
      report.themeSourceStatus = sourceStatus;
      const statusTarget = page.locator("#theme-drawer .td-data-status-row").last();
      await statusTarget.scrollIntoViewIfNeeded();
      await page.waitForTimeout(150);
      const statusFile = path.join(outputDir, "theme-status-panels-bottom.png");
      await page.screenshot({ path: statusFile, fullPage: false });
      report.screenshots.push(path.basename(statusFile));

      const historyPaint = await page.evaluate(() => {
        const host = document.querySelector("#theme-drawer .td-rank-history");
        const lines = [...(host?.querySelectorAll("svg line[stroke-dasharray]") || [])].map(line => ({
          strokeAttribute: line.getAttribute("stroke"),
          computedStroke: getComputedStyle(line).stroke,
          rect: (() => { const r = line.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; })(),
        }));
        const swatch = host?.querySelector(".td-rank-history-legend i.gap");
        const dateRange = host?.querySelector(".td-rank-history-date-range");
        const endpoints = dateRange ? [...dateRange.children].map(el => {
          const r = el.getBoundingClientRect();
          return { text: el.textContent.trim(), x: r.x, right: r.right, width: r.width };
        }) : [];
        return {
          present: !!host,
          gapLines: lines,
          legend: swatch ? { borderTopColor: getComputedStyle(swatch).borderTopColor, borderTopStyle: getComputedStyle(swatch).borderTopStyle } : null,
          dateRange: dateRange ? { display: getComputedStyle(dateRange).display, width: dateRange.getBoundingClientRect().width, endpoints } : null,
        };
      });
      const visibleGap = historyPaint.gapLines.length > 0 && historyPaint.gapLines.every(line =>
        !!line.strokeAttribute && !/none|transparent/i.test(line.computedStroke));
      const visibleLegend = !!historyPaint.legend && historyPaint.legend.borderTopStyle === "dashed" &&
        !/none|transparent/i.test(historyPaint.legend.borderTopColor);
      const separatedDates = !!historyPaint.dateRange && historyPaint.dateRange.display === "flex" &&
        historyPaint.dateRange.endpoints.length === 2 && historyPaint.dateRange.endpoints[0].text !== historyPaint.dateRange.endpoints[1].text &&
        historyPaint.dateRange.endpoints[1].x >= historyPaint.dateRange.endpoints[0].right;
      check("dated-rank coverage gaps and legend have painted colors", historyPaint.present && visibleGap && visibleLegend, historyPaint);
      check("dated-rank date endpoints are visibly separated", separatedDates, historyPaint.dateRange);
      report.historyPaint = historyPaint;
      const historyFile = path.join(outputDir, "theme-rank-history.png");
      await page.screenshot({ path: historyFile, fullPage: false });
      report.screenshots.push(path.basename(historyFile));

    }
  } catch (error) {
    report.failures.push("uncaught: " + String(error && error.stack || error));
  } finally {
    report.pageErrors = [...new Set(report.pageErrors)];
    report.remoteRequests = [...new Set(report.remoteRequests)];
    report.ok = report.failures.length === 0 && report.pageErrors.length === 0 && report.remoteRequests.length === 0;
    report.finishedAt = new Date().toISOString();
    save();
    if (browser) await browser.close().catch(() => {});
    console.log(JSON.stringify({ ok: report.ok, sha256: report.artifactSha256, checks: report.checks.length, failures: report.failures, pageErrors: report.pageErrors.length, remoteRequests: report.remoteRequests.length, report: reportPath }, null, 2));
    if (!report.ok) process.exitCode = 1;
  }
})();
