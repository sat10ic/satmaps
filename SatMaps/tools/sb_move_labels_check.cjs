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
  console.error("usage: node tools/sb_move_labels_check.cjs <artifact.html> <unique-wave-id>");
  process.exit(2);
}
const root = path.resolve(__dirname, "..");
const outputDir = path.join(root, "views", "audit", wave, "moves-labels");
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
    await page.waitForFunction(() => typeof STATE !== "undefined" && document.querySelectorAll(".today-disc-list .disc-row").length > 0, null, { timeout: 180000 });
    await page.evaluate(() => window.scrollTo(0, 0));
    const evidence = await page.evaluate(() => {
      const model = window.discoveryModel();
      const rows = [...document.querySelectorAll(".today-disc-list .disc-row")];
      const warnings = rows.flatMap(row => [...row.querySelectorAll(".disc-warn-line")]
        .map(node => ({ text: node.textContent.trim(), title: node.title, rowText: row.textContent.replace(/\s+/g, " ").trim() })));
      const facts = rows.flatMap(row => [...row.querySelectorAll(".disc-facts")]
        .map(node => ({ text: node.textContent.trim(), title: node.title })));
      const lifecycle = facts.filter(item => /raw lifecycle tag:/i.test(item.title));
      const mappedWarnings = warnings.flatMap(item => item.title.split("\n")
        .filter(line => /^Reported constraint tag:/i.test(line)).map(title => ({ text: item.text, title })));
      const readableMappings = {
        T2T: "Trade-to-trade", COLLAR_2PCT: "2% collar", CIRCUIT_2PCT: "2% circuit",
        CIRCUIT_5PCT: "5% price band", CIRCUIT_LADDER: "Circuit ladder",
        UC_RISK: "Upper-circuit risk", LC_RISK: "Lower-circuit risk",
        LOW_LIQUIDITY: "Low liquidity", ILLIQUID: "Illiquid",
      };
      const badMappings = mappedWarnings.filter(item => {
        const raw = item.title.replace(/^Reported constraint tag:\s*/i, "").toUpperCase();
        return !item.text.includes(readableMappings[raw] || "Other constraint");
      });
      const expectedTop = model.top.map(item => ({
        kind: item.kind,
        identity: String(item.kind === "theme" ? item.name : item.sym).toUpperCase(),
        rawTags: item.kind !== "stock" ? [] : [
          ...(item.isT2T ? ["T2T"] : []),
          ...(item.circuit && item.circuit !== "NONE" ? [String(item.circuit)] : []),
          ...(item.hazards || []).slice(0, 2).map(String),
        ].filter((tag, index, all) => all.findIndex(other => other.toUpperCase() === tag.toUpperCase()) === index),
        lifecycleTag: item.stage ? String(item.stage) : null,
        ipoStatus: item.kind === "ipo" ? { stage: item.stage || null, blockingReason: item.blockingReason || null } : null,
        familyTag: item.planFamily ? String(item.planFamily) : null,
      }));
      const renderedTop = rows.map(row => {
        const badge = row.querySelector(".disc-sym");
        const fact = row.querySelector(".disc-facts");
        return {
          identity: badge ? badge.textContent.trim().toUpperCase() : "",
          warnings: [...row.querySelectorAll(".disc-warn-line")]
            .map(node => ({ label: node.textContent.trim(), title: node.title })),
          ipoStatus: (() => { const node = row.querySelector(".disc-ipo-status"); return node ? { text: node.textContent.trim(), title: node.title } : null; })(),
          facts: fact ? { text: fact.textContent.trim(), title: fact.title } : null,
        };
      });
      const rowOrderMatches = expectedTop.length === rows.length && expectedTop.every((item, index) =>
        item.identity === renderedTop[index]?.identity);
      const missingRawWarnings = expectedTop.flatMap((item, index) => item.rawTags
        .filter(tag => !renderedTop[index]?.warnings.some(warning =>
          warning.title.split("\n").some(line => line.replace(/^Reported constraint tag:\s*/i, "").toUpperCase() === tag.toUpperCase())))
        .map(tag => ({ identity: item.identity, tag })));
      const tagFacts = expectedTop.flatMap((item, index) => item.kind !== "stock" ? [] : [
        ...(item.lifecycleTag ? [{ tag: item.lifecycleTag, type: "lifecycle" }] : []),
        ...(item.familyTag ? [{ tag: item.familyTag, type: "family" }] : []),
      ].map(({ tag, type }) => {
          const facts = renderedTop[index]?.facts;
          const planMatch = facts ? facts.text.match(/plan:\s*(.*?)\s*·/i) : null;
          return { identity: item.identity, tag, type, planDisplay: planMatch ? planMatch[1] : null,
            title: facts ? facts.title : "" };
        }));
      const rawTagFactFailures = tagFacts.filter(item => !item.planDisplay || !item.title.includes(item.tag) ||
        /[A-Z][A-Z0-9_]{2,}/.test(item.planDisplay) ||
        (item.type === "family" && item.planDisplay.toUpperCase().includes(item.tag.toUpperCase())) ||
        (item.type === "lifecycle" && !item.planDisplay.toLowerCase().includes(item.tag.replace(/[_-]+/g, " ").toLowerCase())));
      const ipoRows = expectedTop.flatMap((item, index) => item.kind !== "ipo" ? [] : [{
        identity: item.identity,
        expected: item.ipoStatus,
        rendered: renderedTop[index]?.ipoStatus || null,
      }]);
      const ipoStatusFailures = ipoRows.filter(item => !item.rendered ||
        (item.expected.stage && !item.rendered.title.includes(`stage=${item.expected.stage}`)) ||
        (item.expected.blockingReason && !item.rendered.title.includes(`blockingReason=${item.expected.blockingReason}`)) ||
        /[A-Z][A-Z0-9_]{2,}/.test(item.rendered.text));
      const sourceWarningCount = mappedWarnings.length;
      const warningStructureOk = rows.every(row => row.querySelectorAll(".disc-warn-line").length <= 1 && !row.querySelector(".disc-badge.disc-warn"));
      const breadthDates = DATA && DATA.breadth && Array.isArray(DATA.breadth.dates) ? DATA.breadth.dates : [];
      const breadthIndex = breadthDates.length - 1;
      const latestBreadth = {
        date: breadthIndex >= 0 ? breadthDates[breadthIndex] : null,
        regime: breadthIndex >= 0 && DATA.breadth.regimeSeries ? DATA.breadth.regimeSeries[breadthIndex] : null,
        substate: breadthIndex >= 0 && DATA.breadth.regimeSubstate ? DATA.breadth.regimeSubstate[breadthIndex] : null,
      };
      return { rowCount: rows.length, modelTopCount: expectedTop.length, warningCount: warnings.length, warnings,
        mappedWarnings, sourceWarningCount, badMappings, lifecycleCount: lifecycle.length, lifecycle,
        expectedTop, renderedTop, rowOrderMatches, missingRawWarnings, tagFacts, rawTagFactFailures,
        ipoRows, ipoStatusFailures, warningStructureOk, latestBreadth,
        scrollY: Math.round(window.scrollY) };
    });
    check("the visible five-row Moves list matches discoveryModel top identities and order", evidence.rowOrderMatches && evidence.rowCount > 0 && evidence.rowCount <= 5, { expected: evidence.expectedTop, rendered: evidence.renderedTop.map(item => item.identity) });
    check("each visible stock hazard remains represented with exact source-tag tooltip", evidence.missingRawWarnings.length === 0, evidence.missingRawWarnings.length ? evidence.missingRawWarnings : evidence.expectedTop.map(item => ({ identity: item.identity, tags: item.rawTags })));
    check("every visible source constraint uses mapped or generic readable copy without losing its raw tag", evidence.badMappings.length === 0 && evidence.sourceWarningCount === evidence.mappedWarnings.length, { sourceWarningCount: evidence.sourceWarningCount, mappedWarnings: evidence.mappedWarnings, badMappings: evidence.badMappings });
    check("visible stock warnings use one compact line rather than boxed enum badges", evidence.warningStructureOk, evidence.warningStructureOk);
    check("visible IPO stage/reason is compact and preserves exact raw values", evidence.ipoRows.length === 0 || evidence.ipoStatusFailures.length === 0, { rows: evidence.ipoRows, failures: evidence.ipoStatusFailures });
    check("visible plan lifecycle/family copy is readable and exact raw tags remain in facts tooltip", evidence.rawTagFactFailures.length === 0, { lifecycle: evidence.lifecycle, tagFacts: evidence.tagFacts, failures: evidence.rawTagFactFailures });
    if (evidence.latestBreadth.date === "2026-09-30") {
      check("30 Sep endpoint regime remains unavailable when payload has no dated regime value",
        evidence.latestBreadth.regime == null && evidence.latestBreadth.substate == null, evidence.latestBreadth);
    }
    const screenshot = path.join(outputDir, "today-moves-labels.png");
    await page.screenshot({ path: screenshot, fullPage: false });
    report.screenshots.push(path.basename(screenshot));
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
