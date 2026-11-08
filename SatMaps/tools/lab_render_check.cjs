"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));
const artifact = process.argv[2] && path.resolve(process.argv[2]);
const out = process.argv[3] && path.resolve(process.argv[3]);
if (!artifact || !out || !fs.existsSync(artifact)) {
  console.error("Usage: node tools/lab_render_check.cjs <built-artifact.html> <new-output-directory>");
  process.exit(2);
}

const checks = [];
const check = (name, pass, detail) => checks.push({ name, pass: !!pass, detail });
let browser;
let page;
const report = { artifact, artifactSha256: crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase(), checks, errors: [], remoteRequests: [] };

(async () => {
  fs.mkdirSync(out, { recursive: true });
  browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  page = await context.newPage();
  page.on("pageerror", error => report.errors.push(String(error)));
  page.on("request", request => { if (/^https?:/i.test(request.url())) report.remoteRequests.push(request.url()); });
  await page.goto("file:///" + artifact.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForSelector("#nav-more", { state: "visible", timeout: 15000 });
  await page.locator("#nav-more").click();
  await page.locator('#nav-more-menu [data-screen="lab"]').click();
  await page.waitForSelector('#lab-screen [data-lab-artboard="18g"]', { state: "visible", timeout: 15000 });
  await page.waitForFunction(() => !document.querySelector("[data-satmaps-morph]"), null, { timeout: 10000 });
  await page.waitForFunction(() => {
    const node = document.querySelector(".lab-page-head");
    if (!node) return false;
    const r = node.getBoundingClientRect();
    const key = [r.x, r.y, r.width, r.height].map(value => Math.round(value * 10) / 10).join(":");
    if (window.__labStableRect === key) window.__labStableFrames = (window.__labStableFrames || 0) + 1;
    else { window.__labStableRect = key; window.__labStableFrames = 0; }
    return window.__labStableFrames >= 4;
  }, null, { timeout: 10000 });
  await page.evaluate(() => window.scrollTo(0, 0));
  const desktop = await page.evaluate(() => {
    const parseColor = (color) => {
      const values = color.match(/[\d.]+/g);
      if (!values || values.length < 3) return null;
      return { channels: values.slice(0, 3).map(Number), alpha: values.length > 3 ? Number(values[3]) : 1 };
    };
    const composite = (front, back) => front.channels.map((value, i) => value * front.alpha + back[i] * (1 - front.alpha));
    const luminance = (channels) => {
      const linear = channels.map(value => {
        const s = value / 255; return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
    };
    const contrast = (element) => {
      let background = [255, 255, 255];
      const chain = [];
      for (let node = element; node && node.nodeType === 1; node = node.parentElement) chain.push(node);
      for (const node of chain) if (Number(getComputedStyle(node).opacity) < 1) return null;
      chain.reverse().forEach(node => {
        const layer = parseColor(getComputedStyle(node).backgroundColor);
        if (layer && layer.alpha > 0) background = composite(layer, background);
      });
      const foreground = parseColor(getComputedStyle(element).color);
      if (!foreground || foreground.alpha < 1) return null;
      const a = luminance(foreground.channels), b = luminance(background);
      return a == null || b == null ? null : (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    };
    const box = (selector) => {
      const node = document.querySelector(selector);
      if (!node) return null;
      const r = node.getBoundingClientRect(), cs = getComputedStyle(node);
      return { text: node.textContent, x: r.x, y: r.y, width: r.width, height: r.height, fontSize: parseFloat(cs.fontSize), color: cs.color, backgroundColor: cs.backgroundColor };
    };
    const cells = [...document.querySelectorAll(".lab-policy-matrix tbody td")];
    const dates = [...document.querySelectorAll(".lab-run-axis-marker")].map(n => ({ label: n.textContent, href: n.getAttribute("href"), x: n.getBoundingClientRect().x }));
    return {
      sections: [...document.querySelectorAll("[data-lab-artboard]")].map(n => n.dataset.labArtboard),
      queueItems: document.querySelectorAll(".lab-queue-item").length,
      typeColumns: [...document.querySelectorAll(".lab-type-column h3")].map(n => n.textContent),
      forestNamedRows: document.querySelectorAll(".lab-n-bar-row").length,
      policyMatrixRows: document.querySelectorAll(".lab-policy-matrix tbody tr").length,
      policyMatrixCells: cells.length,
      knownMatrixCells: document.querySelectorAll(".lab-policy-matrix .lab-matrix-known").length,
      unknownMatrixCells: document.querySelectorAll(".lab-policy-matrix .lab-matrix-unknown").length,
      reportRows: document.querySelectorAll(".lab-edge-table tbody tr").length,
      fieldCoverage: [...document.querySelectorAll(".lab-field-head .mono")].map(n => n.textContent),
      fieldHistograms: [...document.querySelectorAll(".lab-field-card")].map(card => ({
        bins: [...card.querySelectorAll(".lab-hist-row")].map(row => Number(row.querySelector(".lab-hist-count").textContent)),
        tailText: card.querySelector(".lab-hist-note")?.textContent || "",
      })),
      burstTopNames: [...document.querySelectorAll(".lab-field-card")][0]?.querySelectorAll(".lab-topnames li span")
        ? [...document.querySelectorAll(".lab-field-card")][0].querySelectorAll(".lab-topnames li span").length
          ? [...document.querySelectorAll(".lab-field-card")[0].querySelectorAll(".lab-topnames li span")].map(n => n.textContent) : []
        : [],
      noRunBadges: [...document.querySelectorAll("[data-lab-artboard='18c'] .lab-status, [data-lab-artboard='18d'] .lab-status")].map(n => n.textContent),
      blockedSourceRows: window.DATA.lab.queue.rows.filter(row => row.blocked_by).length,
      runMarkers: dates,
      extLabel: [...document.querySelectorAll(".lab-field-card h3")].find(n => /10-EMA/.test(n.textContent))?.textContent || null,
      runCopy: box(".lab-run-timeline"),
      header: box(".lab-page-head"),
      headerContrast: contrast(document.querySelector(".lab-page-head h1")),
      forestTextFontPx: (() => {
        const svg = document.querySelector(".lab-forest svg"), text = svg && svg.querySelector("text");
        if (!svg || !text) return null;
        const m = text.getScreenCTM();
        return parseFloat(getComputedStyle(text).fontSize) * Math.min(Math.hypot(m.a, m.b), Math.hypot(m.c, m.d));
      })(),
      edition: document.documentElement.dataset.edition || null,
      morphNodes: document.querySelectorAll("[data-satmaps-morph]").length,
      forest: box(".lab-forest svg"),
      textArtifacts: document.querySelector("#lab-screen")?.textContent || "",
    };
  });
  report.desktop = desktop;
  check("all seven artboards mounted", desktop.sections.join(",") === "18a,18b,18c,18d,18e,18f,18g", desktop.sections);
  check("current queue is rendered without dropping rows", desktop.queueItems === 85, desktop.queueItems);
  check("85 queue rows, including the untested hypothesis, are grouped by source type", desktop.typeColumns.length === 8 && desktop.textArtifacts.includes("Definition needed / Not tested"), desktop.typeColumns);
  check("three named self-check cells render", desktop.forestNamedRows === 3, desktop.forestNamedRows);
  check("report matrix has fixed 6×9 domain", desktop.policyMatrixRows === 6 && desktop.policyMatrixCells === 54, { rows: desktop.policyMatrixRows, cells: desktop.policyMatrixCells });
  check("20 reported KEEP cells and 34 explicit unknown cells", desktop.knownMatrixCells === 20 && desktop.unknownMatrixCells === 34, { known: desktop.knownMatrixCells, unknown: desktop.unknownMatrixCells });
  check("all 74 integrity-checked source rows remain inspectable", desktop.reportRows === 74, desktop.reportRows);
  check("unobserved matrix cells are explicit UNKNOWN", desktop.unknownMatrixCells > 0, desktop.unknownMatrixCells);
  check("two actual ledger events have navigable timeline markers", desktop.runMarkers.length === 2 && desktop.runMarkers.every(m => m.href && m.href.startsWith("#lab-run-")), desktop.runMarkers);
  check("10-EMA extension unit label is explicit", desktop.extLabel === "10-EMA extension · ADR20 units", desktop.extLabel);
  check("four source-backed non-ETF field coverage counts match the payload", desktop.fieldCoverage.join(",") === "2582/2582,2542/2582,2582/2582,2553/2582", desktop.fieldCoverage);
  check("histogram edge bins retain every observed row", desktop.fieldHistograms.every((hist, i) => hist.bins.reduce((a, b) => a + b, 0) === [2582, 2542, 2582, 2553][i]), desktop.fieldHistograms);
  check("quantile tails are disclosed against independent payload counts", desktop.fieldHistograms.map(hist => hist.tailText.match(/(\d+) below and (\d+) above/)?.slice(1).join("/")).join(",") === "0/42,50/51,46/44,51/52", desktop.fieldHistograms.map(hist => hist.tailText));
  check("burst top names are sourced and deterministically ordered", desktop.burstTopNames.join(",") === "ALKALI,GENESYS,JINDWORLD,GTECJAINX,RETAIL", desktop.burstTopNames);
  check("policy and overlay comparisons remain honest no-run frames", desktop.noRunBadges.length === 2 && desktop.noRunBadges.every(text => text === "STUDY NOT RUN"), desktop.noRunBadges);
  check("blocked source rows remain disclosed", desktop.blockedSourceRows === 24, desktop.blockedSourceRows);
  check("forest effective text size meets 11px floor", desktop.forestTextFontPx >= 11, desktop.forestTextFontPx);
  check("Lab header text/background pair meets 4.5:1", desktop.headerContrast >= 4.5, { ratio: desktop.headerContrast, colors: desktop.header });
  check("row 29 no-result state is not presented as zero return", /zero tested buckets and null metrics/.test(desktop.textArtifacts) && !/row-29[^\n]*0R/i.test(desktop.textArtifacts), null);
  await page.locator('.lab-sub a[href="#lab-v1-artboard-18a"]').click();
  const hypothesisCard = page.locator('#lab-screen [data-lab-artboard="18a"] .qc').filter({ hasText: "Study an 8-week price pivot" });
  await hypothesisCard.locator("details summary").click();
  const hypothesisLayout = await hypothesisCard.evaluate(card => ({
    detailsOpen: card.querySelector("details")?.open === true,
    overflowY: getComputedStyle(card).overflowY,
    scrollHeight: card.scrollHeight,
    clientHeight: card.clientHeight,
    text: card.innerText,
  }));
  const detailsReachable = hypothesisLayout.scrollHeight <= hypothesisLayout.clientHeight + 1 ||
    ["auto", "scroll", "visible"].includes(hypothesisLayout.overflowY);
  check("expanded hypothesis source and requirements are not clipped", hypothesisLayout.detailsOpen &&
    !(hypothesisLayout.overflowY === "hidden" && hypothesisLayout.scrollHeight > hypothesisLayout.clientHeight) && detailsReachable &&
    ["Question:", "Before any test:", "Still needed:", "Source details:"].every(term => hypothesisLayout.text.includes(term)),
    { ...hypothesisLayout, detailsReachable });
  await page.screenshot({ path: path.join(out, "lab_desktop.png"), fullPage: false });
  await page.screenshot({ path: path.join(out, "lab_full.png"), fullPage: true });

})().catch(error => {
  report.fatal = String(error && error.stack || error);
  process.exitCode = 1;
}).finally(async () => {
  if (browser) await browser.close().catch(() => {});
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2));
  const failed = checks.filter(item => !item.pass);
  console.log(JSON.stringify({ artifactSha256: report.artifactSha256, passed: checks.length - failed.length, failed, fatal: report.fatal || null, errors: report.errors, remoteRequests: report.remoteRequests }, null, 2));
  if (report.fatal || failed.length || report.errors.length || report.remoteRequests.length) process.exitCode = 1;
});
