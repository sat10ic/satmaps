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
  console.error("usage: node tools/sb_mode_matrix_runtime_check.cjs <artifact.html> <unique-wave-id>");
  process.exit(2);
}
const root = path.resolve(__dirname, "..");
const outputDir = path.join(root, "views", "audit", wave, "mode-matrix-runtime");
const reportPath = path.join(outputDir, "report.json");
const report = {
  artifact: path.basename(artifact),
  artifactSha256: null,
  wave,
  checks: [],
  failures: [],
  pageErrors: [],
  remoteRequests: [],
  screenshots: [],
};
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
    page.on("console", message => {
      if (message.type() === "error") report.pageErrors.push("console: " + message.text());
    });
    page.on("request", request => {
      if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url());
    });
    await page.goto(fileUrl, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => {
      const s = typeof STATE !== "undefined" ? STATE : null;
      const card = document.querySelector("#map .card");
      return !!(s && document.getElementById("today") && card && card.getClientRects().length);
    }, null, { timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "beginner", null, { timeout: 10000 });

    const snapshot = () => page.evaluate(() => {
      const visible = el => !!(el && el.getClientRects().length && getComputedStyle(el).visibility !== "hidden");
      const state = typeof STATE !== "undefined" ? STATE : {};
      const explore = window.SATMAPS_EXPLORE;
      const tickerOrder = [...document.querySelectorAll("#map .chip[data-symbol]")]
        .filter(visible).map(el => el.dataset.symbol);
      const selectedRows = typeof filteredRows === "function" ? filteredRows().map(row => row.s) : [];
      const matrixRows = [...document.querySelectorAll("#matrix-tbody tr")].map(row => row.textContent.replace(/\s+/g, " ").trim());
      const matrixNames = [...document.querySelectorAll("#matrix-tbody tr")].map(row => {
        const cell = row.querySelector("td");
        const name = cell && [...cell.querySelectorAll(":scope > span")].find(el => !el.classList.contains("rk-badge") && !el.classList.contains("muted"));
        return name ? name.textContent.trim() : "";
      });
      const matrixRanks = [...document.querySelectorAll("#matrix-tbody .rk-badge")].map(el => Number((el.textContent || "").replace(/[^\d-]/g, "")));
      const selectedChip = [...document.querySelectorAll("#map .chip[data-symbol]")].find(el => el.dataset.symbol === state.selectedSymbol);
      const selectedCard = selectedChip && selectedChip.closest(".card");
      const rect = el => {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { top: Math.round(r.top), height: Math.round(r.height), bottom: Math.round(r.bottom) };
      };
      const legacyHosts = Object.fromEntries(["screen-s1", "screen-s2", "screen-s3", "screen-s4"].map(id => {
        const el = document.getElementById(id);
        return [id, el ? { display: getComputedStyle(el).display, rect: rect(el) } : null];
      }));
      const scrollAncestors = [];
      for (let el = selectedCard; el && el !== document.body; el = el.parentElement) {
        const cs = getComputedStyle(el);
        if (el.scrollHeight > el.clientHeight + 2 || /auto|scroll/.test(cs.overflowY)) {
          scrollAncestors.push({ id: el.id, className: String(el.className || ""), scrollTop: el.scrollTop, clientHeight: el.clientHeight, scrollHeight: el.scrollHeight, rect: rect(el) });
        }
      }
      const pageLayer = selectedCard && selectedCard.closest(".mp-page");
      const beginning = document.getElementById("btn-mode-beginner");
      const numbers = document.getElementById("btn-mode-pro");
      return {
        mode: state.mode,
        route: explore && typeof explore.currentScreen === "function" ? explore.currentScreen() : null,
        view: state.view, beginnerStep: state.beginnerStep, period: state.period,
        universe: state.universe, sector: state.sector, industry: state.industry,
        search: state.search, minAdtv: state.minAdtv, liqMode: state.liqMode, bShowFilter: state.bShowFilter, bSectorFilter: state.bSectorFilter,
        bSortFilter: state.bSortFilter, matrixSort: state.matrixSort, matrixSortAsc: state.matrixSortAsc,
        selectedSymbol: state.selectedSymbol, selectedPlan: state.selectedPlan,
        capital: state.capital, riskPct: state.riskPct,
        buttonState: {
          words: { on: !!(beginning && beginning.classList.contains("on")), pressed: beginning && beginning.getAttribute("aria-pressed") },
          numbers: { on: !!(numbers && numbers.classList.contains("on")), pressed: numbers && numbers.getAttribute("aria-pressed") },
        },
        tickerOrder, selectedRows, matrixRows, matrixNames, matrixRanks,
        scrollY: Math.round(window.scrollY), todayRect: rect(document.getElementById("today")), mapRect: rect(document.getElementById("map")), selectedCardRect: rect(selectedCard),
        legacyHosts, scrollAncestors, pageLayer: pageLayer ? { rect: rect(pageLayer), transform: getComputedStyle(pageLayer).transform, opacity: getComputedStyle(pageLayer).opacity } : null,
        morphCount: document.querySelectorAll("[data-satmaps-morph]").length,
        drawerOpen: !!document.querySelector("#drawer.open"),
        drawerSymbol: (document.querySelector("#d-symbol") || {}).textContent || "",
        drawerFacts: Object.fromEntries(["d-price", "d-change", "d-family", "d-plan-entry-val", "d-plan-stop-val", "d-plan-size-val", "d-plan-exit-val"]
          .map(id => [id, (document.getElementById(id) || {}).textContent || ""])),
      };
    });
    const same = (a, b, key) => JSON.stringify(a[key]) === JSON.stringify(b[key]);
    const stableState = snap => ({
      route: snap.route, view: snap.view, beginnerStep: snap.beginnerStep, period: snap.period,
      universe: snap.universe, sector: snap.sector, industry: snap.industry, search: snap.search, minAdtv: snap.minAdtv, liqMode: snap.liqMode,
      bShowFilter: snap.bShowFilter, bSectorFilter: snap.bSectorFilter, bSortFilter: snap.bSortFilter,
      matrixSort: snap.matrixSort, matrixSortAsc: snap.matrixSortAsc, selectedSymbol: snap.selectedSymbol,
      selectedPlan: snap.selectedPlan, capital: snap.capital, riskPct: snap.riskPct,
    });
    const capture = async name => {
      const file = path.join(outputDir, name + ".png");
      await page.screenshot({ path: file, fullPage: false });
      report.screenshots.push(path.basename(file));
    };

    let before = await snapshot();
    check("cold boot restores Words state and active control", before.mode === "beginner" && before.buttonState.words.on && before.buttonState.words.pressed === "true" && !before.buttonState.numbers.on, before);
    await capture("today-words");

    const period5 = page.locator('.modes button[data-period="5"]');
    const period5Count = await period5.count();
    check("real 5-session window control exists", period5Count > 0, { selector: '.modes button[data-period="5"]', count: period5Count });
    if (period5Count > 0) {
      await period5.click();
      await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.period === 5, null, { timeout: 10000 });
      await page.waitForTimeout(800);
    }
    before = await snapshot();
    check("selected window is 5 sessions before mode comparison", before.period === 5, { period: before.period, controlCount: period5Count });
    await page.click("#btn-mode-pro");
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "pro", null, { timeout: 10000 });
    await page.waitForTimeout(800);
    let after = await snapshot();
    check("TODAY mode toggle preserves route, filters, selection, plans, and chosen window", JSON.stringify(stableState(after)) === JSON.stringify(stableState(before)), { before: stableState(before), after: stableState(after) });
    check("TODAY mode toggle preserves filtered eligible symbols and visible card chip order", same(before, after, "selectedRows") && same(before, after, "tickerOrder"), { filteredRowsEqual: same(before, after, "selectedRows"), tickerOrderEqual: same(before, after, "tickerOrder"), beforeCount: before.tickerOrder.length, afterCount: after.tickerOrder.length });
    check("Numbers button highlights immediately after click", after.buttonState.numbers.on && after.buttonState.numbers.pressed === "true" && !after.buttonState.words.on, after.buttonState);
    await capture("today-numbers");

    // Exercise the actual symbol-chip click and leave the real drawer open during mode switch.
    const chips = page.locator("#map .chip[data-symbol]");
    let opened = false;
    for (let i = 0; i < Math.min(await chips.count(), 12); i++) {
      if (await chips.nth(i).isVisible()) { await chips.nth(i).click(); opened = true; break; }
    }
    if (opened) {
      await page.waitForFunction(() => !!document.querySelector("#drawer.open"), null, { timeout: 15000 });
      await page.waitForFunction(() => !document.querySelector("[data-satmaps-morph]"), null, { timeout: 15000 });
      const drawerBefore = await snapshot();
      await page.click("#drawerclose");
      await page.waitForFunction(() => !document.querySelector("#drawer.open"), null, { timeout: 10000 });
      await page.click("#btn-mode-beginner");
      await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "beginner", null, { timeout: 10000 });
      await page.waitForTimeout(800);
      const afterToggleClosed = await snapshot();
      await capture("today-after-mode-toggle-closed");
      const selectedChip = page.locator(`#map .chip[data-symbol="${drawerBefore.drawerSymbol}"]`).first();
      await selectedChip.click();
      await page.waitForFunction(() => !!document.querySelector("#drawer.open"), null, { timeout: 15000 });
      await page.waitForFunction(() => !document.querySelector("[data-satmaps-morph]"), null, { timeout: 15000 });
      const drawerAfter = await snapshot();
      const geometry = snap => ({ scrollY: snap.scrollY, selectedCardRect: snap.selectedCardRect, mapRect: snap.mapRect, scrollAncestors: snap.scrollAncestors, pageLayer: snap.pageLayer, legacyHosts: snap.legacyHosts, morphCount: snap.morphCount });
      check("selected stock and price/plan facts persist through close, mode toggle and reopen", drawerAfter.drawerOpen && drawerAfter.drawerSymbol === drawerBefore.drawerSymbol && same(drawerBefore, drawerAfter, "drawerFacts"), { before: { symbol: drawerBefore.drawerSymbol, facts: drawerBefore.drawerFacts, geometry: geometry(drawerBefore) }, afterToggleClosed: geometry(afterToggleClosed), after: { open: drawerAfter.drawerOpen, symbol: drawerAfter.drawerSymbol, facts: drawerAfter.drawerFacts, geometry: geometry(drawerAfter) } });
      await capture("drawer-after-mode-toggle");
      await page.click("#drawerclose");
      await page.waitForFunction(() => !document.querySelector("#drawer.open"), null, { timeout: 10000 });
    } else {
      check("real card-chip drawer action available", false, { selector: "#map .chip[data-symbol]", count: await chips.count() });
    }

    await page.click("#nav-more");
    await page.locator('#nav-more-menu [data-screen="flow"]').click();
    await page.waitForFunction(() => window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.currentScreen() === "flow", null, { timeout: 20000 });
    await page.waitForTimeout(1000);
    before = await snapshot();
    await page.click("#btn-mode-pro");
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "pro", null, { timeout: 10000 });
    await page.waitForTimeout(800);
    after = await snapshot();
    check("Flow route and settings remain unchanged when mode changes", JSON.stringify(stableState(after)) === JSON.stringify(stableState(before)), { before: stableState(before), after: stableState(after) });
    await capture("flow-numbers");

    await page.click("#nav-more");
    await page.locator('#nav-more-menu [data-screen="matrix"]').click();
    await page.waitForFunction(() => window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.currentScreen() === "matrix" && document.querySelectorAll("#matrix-tbody tr").length > 0, null, { timeout: 30000 });
    await page.waitForTimeout(600);
    before = await snapshot();
    check("Matrix default sort direction is rank ascending", before.matrixSort === "rankRs63" && before.matrixSortAsc === true, { key: before.matrixSort, ascending: before.matrixSortAsc, firstRows: before.matrixRows.slice(0, 4) });
    check("Matrix default rendered rank rows are ascending", before.matrixRanks.length > 1 && before.matrixRanks[0] === 1 && before.matrixRanks.every((rank, i, all) => i === 0 || all[i - 1] <= rank), { firstRanks: before.matrixRanks.slice(0, 12) });
    await page.click("#btn-mode-beginner");
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "beginner", null, { timeout: 10000 });
    await page.waitForTimeout(600);
    after = await snapshot();
    check("Matrix row order is stable across Words/Numbers", same(before, after, "matrixRows"), { sameOrder: same(before, after, "matrixRows"), firstBefore: before.matrixRows.slice(0, 4), firstAfter: after.matrixRows.slice(0, 4) });
    await capture("matrix-words");
    await page.locator('#matrixtable th[data-sort="name"]').click();
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.matrixSort === "name" && STATE.matrixSortAsc === true, null, { timeout: 10000 });
    await page.waitForTimeout(500);
    let namedOrder = await snapshot();
    check("Matrix name header renders A–Z order", namedOrder.matrixNames.length > 1 && namedOrder.matrixNames.every((name, i, all) => i === 0 || all[i - 1].localeCompare(name) <= 0), { ascending: namedOrder.matrixSortAsc, firstNames: namedOrder.matrixNames.slice(0, 12) });
    await page.locator('#matrixtable th[data-sort="name"]').click();
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.matrixSort === "name" && STATE.matrixSortAsc === false, null, { timeout: 10000 });
    await page.waitForTimeout(500);
    const reverseNameOrder = await snapshot();
    check("Matrix name header reverses actual rendered order", reverseNameOrder.matrixNames.length > 1 && reverseNameOrder.matrixNames.every((name, i, all) => i === 0 || all[i - 1].localeCompare(name) >= 0) && !same(namedOrder, reverseNameOrder, "matrixNames"), { ascending: reverseNameOrder.matrixSortAsc, firstNames: reverseNameOrder.matrixNames.slice(0, 12) });
    await page.locator('#matrixtable th[data-sort="name"]').click();
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.matrixSortAsc === true, null, { timeout: 10000 });
    await page.locator("#matrix-sort-field").selectOption("medianRel20d");
    await page.waitForTimeout(500);
    const metric = await snapshot();
    check("return metric sort defaults descending", metric.matrixSort === "medianRel20d" && metric.matrixSortAsc === false, { key: metric.matrixSort, ascending: metric.matrixSortAsc, firstRows: metric.matrixRows.slice(0, 4) });

    await page.click("#btn-mode-pro");
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "pro", null, { timeout: 10000 });
    await page.reload({ waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && !!document.querySelector("#btn-mode-beginner") && !!document.querySelector("#btn-mode-pro"), null, { timeout: 180000 });
    let reloaded = await snapshot();
    check("reload retains Numbers without re-seeding and syncs active control", reloaded.mode === "pro" && reloaded.buttonState.numbers.on && reloaded.buttonState.numbers.pressed === "true" && !reloaded.buttonState.words.on, { mode: reloaded.mode, period: reloaded.period, buttonState: reloaded.buttonState });
    await capture("reload-numbers");
    await page.click("#btn-mode-beginner");
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "beginner", null, { timeout: 10000 });
    await page.reload({ waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && !!document.querySelector("#btn-mode-beginner") && !!document.querySelector("#btn-mode-pro"), null, { timeout: 180000 });
    reloaded = await snapshot();
    check("reload retains Words without re-seeding and syncs active control", reloaded.mode === "beginner" && reloaded.buttonState.words.on && reloaded.buttonState.words.pressed === "true" && !reloaded.buttonState.numbers.on, { mode: reloaded.mode, period: reloaded.period, buttonState: reloaded.buttonState });
    await capture("reload-words");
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
