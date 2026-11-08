#!/usr/bin/env node
/* Cold-load interaction check for the owner-approved TODAY Moves / Plans tabs.
 * Drives the real accessible controls and public router; never calls paint code. */
"use strict";

const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "..");
const candidates = [
  path.join(root, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(root, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => candidates.push(path.join(p, "playwright")));
let playwright;
for (const candidate of candidates) { try { playwright = require(candidate); break; } catch (_) {} }
if (!playwright) throw new Error("playwright not found");
const artifactArg = process.argv[2];
const wave = process.argv[3] || "visual_v1_rail_tabs";
const captureWave = process.argv[4] || wave;
if (!artifactArg) { console.error("usage: node tools/sb_rail_tabs_check.cjs <artifact.html> [wave] [capture-wave]"); process.exit(2); }
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(root, artifactArg);
const out = path.join(root, "views", "audit", wave, "rail-tabs");
const url = "file:///" + artifact.replace(/\\/g, "/");
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const report = { artifact, wave, checks: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
report.captureWave = captureWave;
let browser;

function check(condition, message, failures) { if (!condition) failures.push(message); }

(async () => {
 try {
  fs.mkdirSync(out, { recursive: true });
  browser = await playwright.chromium.launch();
  const baselineContext = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const baselineArtifact = path.join(root, "market_map_preview_visual_baseline_20260930.html");
  const basePage = await baselineContext.newPage();
  await basePage.goto("file:///" + baselineArtifact.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await basePage.waitForFunction(() => document.querySelectorAll("#cards-map-slot .chip-ticker").length > 0, null, { timeout: 120000 });
  await basePage.waitForFunction(() => !!document.querySelector("#today [data-el='T0']"), null, { timeout: 30000 });
  await sleep(1800);
  const basePayload = await basePage.evaluate(() => ({
    tickers: [...document.querySelectorAll("#cards-map-slot .chip-ticker")].map((e) => e.title || e.textContent.trim()),
    appState: { mode: typeof STATE !== "undefined" ? STATE.mode : null, view: typeof STATE !== "undefined" ? STATE.view : null, period: typeof STATE !== "undefined" ? STATE.period : null, universe: typeof STATE !== "undefined" ? STATE.universe : null, storedMode: localStorage.getItem("satmaps_mode"), bodyClasses: document.body.className, wordButton: document.querySelector("#btn-mode-beginner")?.className, numberButton: document.querySelector("#btn-mode-pro")?.className },
    payload: { session: typeof DATA !== "undefined" ? DATA.session : null, rowCount: typeof DATA !== "undefined" ? DATA.rows?.length : null, activeRows: typeof allActiveRows === "function" ? allActiveRows().length : null, samples: typeof allActiveRows === "function" ? ["NURECA", "QMSMEDI", "SYNCOMF", "FERMENTA"].map((s) => { const r = allActiveRows().find((x) => x.s === s); return r ? { s, c: r.c, c1: r.c1, c5: r.c5, c63: r.c63, seq: r.seq?.slice(-5), sector: r.sector, industry: r.ind } : { s, present: false }; }) : null },
    renderInputs: { themeSort: typeof STATE !== "undefined" ? STATE.themeSort : null, beginnerSort: typeof STATE !== "undefined" ? STATE.bSortFilter : null, beginnerFilter: typeof STATE !== "undefined" ? STATE.bShowFilter : null, beginnerSector: typeof STATE !== "undefined" ? STATE.bSectorFilter : null, showEtf: typeof STATE !== "undefined" ? STATE.showEtf : null, sector: typeof STATE !== "undefined" ? STATE.sector : null, industry: typeof STATE !== "undefined" ? STATE.industry : null, search: typeof STATE !== "undefined" ? STATE.search : null, minAdtv: typeof STATE !== "undefined" ? STATE.minAdtv : null, mode: typeof STATE !== "undefined" ? STATE.mode : null,
      themeSortRows: DATA.themes?.map((t) => [t.name, t.groupRs, t.medianRel63d, t.breadth, t.themeRvol, t.medianRvol]),
      sectorSortRows: DATA.sectorThemes?.map((t) => [t.name, t.groupRs, t.medianRel63d, t.breadth, t.themeRvol, t.medianRvol]),
      industrySortRows: DATA.industryThemes?.map((t) => [t.name, t.groupRs, t.medianRel63d, t.breadth, t.themeRvol, t.medianRvol]),
      filteredRowOrder: typeof filteredRows === "function" ? filteredRows().map((r) => [r.s, r.grp, r.ind, r.sub, r.c]) : null },
    renderedCards: [...document.querySelectorAll("#cards-map-slot .card")].map((c) => ({ name: c.querySelector(".chip-row1 b")?.textContent.trim() || c.querySelector(".cardhead b")?.textContent.trim() || c.id, tickers: [...c.querySelectorAll(".chip-ticker")].map((e) => e.title || e.textContent.trim()) })),
    visibleSamples: [...document.querySelectorAll("#cards-map-slot .chip-ticker")].filter((e) => ["NURECA", "QMSMEDI", "SYNCOMF", "FERMENTA"].includes(e.title || e.textContent.trim())).map((e) => ({ s: e.title || e.textContent.trim(), displayReturn: e.parentElement?.parentElement?.querySelector(".chip-ret")?.textContent.trim() })),
    dataElIds: [...document.querySelectorAll("#today [data-el]")].map((e) => e.getAttribute("data-el")),
    moves: [...document.querySelectorAll("#today .disc-row")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
    plans: [...document.querySelectorAll("#today [data-el^='P']")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
    movesHeadCount: document.querySelectorAll("#today .today-disc-head").length,
    plansHeadCount: document.querySelectorAll("#today .today-p0").length,
  }));
  await basePage.close();
  await baselineContext.close();
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await context.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 400)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 400)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 240)); });
  await page.goto(url, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 0, null, { timeout: 120000 });
  await page.waitForFunction(() => !!document.querySelector("#today [data-el='T0']"), null, { timeout: 30000 });
  await sleep(1800);

  const facts = () => page.evaluate(() => {
    const tabs = [...document.querySelectorAll("#today [role='tab']")];
    const tablists = [...document.querySelectorAll("#today [role='tablist']")];
    const panel = (name) => document.getElementById("today-rail-panel-" + name);
    const ids = [...document.querySelectorAll("#today [data-el]")].map((e) => e.getAttribute("data-el"));
    return {
      tablists: tablists.length,
      tabs: tabs.map((t) => ({ label: t.textContent.trim(), role: t.getAttribute("role"), id: t.id, selected: t.getAttribute("aria-selected"), controls: t.getAttribute("aria-controls"), tabIndex: t.tabIndex })),
      panels: {
        moves: { exists: !!panel("moves"), role: panel("moves")?.getAttribute("role"), hidden: panel("moves")?.hidden, labelledby: panel("moves")?.getAttribute("aria-labelledby") },
        plans: { exists: !!panel("plans"), role: panel("plans")?.getAttribute("role"), hidden: panel("plans")?.hidden, labelledby: panel("plans")?.getAttribute("aria-labelledby") },
      },
      dataElIds: ids,
      tickers: [...document.querySelectorAll("#cards-map-slot .chip-ticker")].map((e) => e.title || e.textContent.trim()),
      appState: { mode: typeof STATE !== "undefined" ? STATE.mode : null, view: typeof STATE !== "undefined" ? STATE.view : null, period: typeof STATE !== "undefined" ? STATE.period : null, universe: typeof STATE !== "undefined" ? STATE.universe : null, storedMode: localStorage.getItem("satmaps_mode"), bodyClasses: document.body.className, wordButton: document.querySelector("#btn-mode-beginner")?.className, numberButton: document.querySelector("#btn-mode-pro")?.className },
      payload: { session: typeof DATA !== "undefined" ? DATA.session : null, rowCount: typeof DATA !== "undefined" ? DATA.rows?.length : null, activeRows: typeof allActiveRows === "function" ? allActiveRows().length : null, samples: typeof allActiveRows === "function" ? ["NURECA", "QMSMEDI", "SYNCOMF", "FERMENTA"].map((s) => { const r = allActiveRows().find((x) => x.s === s); return r ? { s, c: r.c, c1: r.c1, c5: r.c5, c63: r.c63, seq: r.seq?.slice(-5), sector: r.sector, industry: r.ind } : { s, present: false }; }) : null },
      renderInputs: { themeSort: typeof STATE !== "undefined" ? STATE.themeSort : null, beginnerSort: typeof STATE !== "undefined" ? STATE.bSortFilter : null, beginnerFilter: typeof STATE !== "undefined" ? STATE.bShowFilter : null, beginnerSector: typeof STATE !== "undefined" ? STATE.bSectorFilter : null, showEtf: typeof STATE !== "undefined" ? STATE.showEtf : null, sector: typeof STATE !== "undefined" ? STATE.sector : null, industry: typeof STATE !== "undefined" ? STATE.industry : null, search: typeof STATE !== "undefined" ? STATE.search : null, minAdtv: typeof STATE !== "undefined" ? STATE.minAdtv : null, mode: typeof STATE !== "undefined" ? STATE.mode : null,
        themeSortRows: DATA.themes?.map((t) => [t.name, t.groupRs, t.medianRel63d, t.breadth, t.themeRvol, t.medianRvol]),
        sectorSortRows: DATA.sectorThemes?.map((t) => [t.name, t.groupRs, t.medianRel63d, t.breadth, t.themeRvol, t.medianRvol]),
        industrySortRows: DATA.industryThemes?.map((t) => [t.name, t.groupRs, t.medianRel63d, t.breadth, t.themeRvol, t.medianRvol]),
        filteredRowOrder: typeof filteredRows === "function" ? filteredRows().map((r) => [r.s, r.grp, r.ind, r.sub, r.c]) : null },
      renderedCards: [...document.querySelectorAll("#cards-map-slot .card")].map((c) => ({ name: c.querySelector(".chip-row1 b")?.textContent.trim() || c.querySelector(".cardhead b")?.textContent.trim() || c.id, tickers: [...c.querySelectorAll(".chip-ticker")].map((e) => e.title || e.textContent.trim()) })),
      visibleSamples: [...document.querySelectorAll("#cards-map-slot .chip-ticker")].filter((e) => ["NURECA", "QMSMEDI", "SYNCOMF", "FERMENTA"].includes(e.title || e.textContent.trim())).map((e) => ({ s: e.title || e.textContent.trim(), displayReturn: e.parentElement?.parentElement?.querySelector(".chip-ret")?.textContent.trim() })),
      moves: [...document.querySelectorAll("#today .disc-row")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
      plans: [...document.querySelectorAll("#today [data-el^='P']")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
      movesHeadCount: document.querySelectorAll("#today .today-disc-head").length,
      plansHeadCount: document.querySelectorAll("#today .today-p0").length,
      planCharts: [...document.querySelectorAll("#today-rail-panel-plans .p-chart")].map((e) => { const r = e.getBoundingClientRect(); return { width: r.width, height: r.height, hidden: !!e.closest("[hidden]") }; }),
      visibleContext: ["T0", "T1", "T2", "M0", "R1"].reduce((o, id) => {
        const e = document.querySelector(`#today [data-el='${id}']`);
        const r = e?.getBoundingClientRect();
        o[id] = { mounted: !!e, outsidePanels: !!e && !e.closest("[role='tabpanel']"), visible: !!e && !!r && r.width > 0 && r.height > 0 };
        return o;
      }, {}),
      viewport: [innerWidth, innerHeight],
    };
  });
  const baseline = await facts();
  report.baseline = baseline;
  const baselineCapture = JSON.parse(fs.readFileSync(path.join(root, "views", "audit", "visual_v1_baseline_20260930", "report.json"), "utf8"));
  const currentCapture = JSON.parse(fs.readFileSync(path.join(root, "views", "audit", captureWave, "report.json"), "utf8"));
  const currentCaptureFacts = currentCapture.runs[0].screens.today.facts;
  report.preWavePayloadParity = {
    baselineArtifact: baselineArtifact,
    baselineState: basePayload.appState,
    newState: baseline.appState,
    baselineArtifactHash: baselineCapture.artifactHash,
    newArtifactHash: require("crypto").createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase(),
    tickersIdenticalInOrder: JSON.stringify(basePayload.tickers) === JSON.stringify(baseline.tickers),
    tickerMismatchCount: basePayload.tickers.reduce((n, ticker, i) => n + (ticker === baseline.tickers[i] ? 0 : 1), 0),
    tickerMismatchSample: basePayload.tickers.map((ticker, i) => ticker === baseline.tickers[i] ? null : { index: i, baseline: ticker, current: baseline.tickers[i] }).filter(Boolean).slice(0, 12),
    tickersMissingFromNew: basePayload.tickers.filter((ticker) => !new Set(baseline.tickers).has(ticker)).slice(0, 20),
    tickersAddedInNew: baseline.tickers.filter((ticker) => !new Set(basePayload.tickers).has(ticker)).slice(0, 20),
    dataElIdsIdenticalInOrder: JSON.stringify(basePayload.dataElIds) === JSON.stringify(baseline.dataElIds),
    moveTextIdentical: JSON.stringify(basePayload.moves) === JSON.stringify(baseline.moves),
    planTextIdentical: JSON.stringify(basePayload.plans) === JSON.stringify(baseline.plans),
    baselineTickerCount: basePayload.tickers.length,
    newTickerCount: baseline.tickers.length,
    captureCardCounts: [baselineCapture.runs[0].screens.today.facts.cardCount, currentCaptureFacts.cardCount],
    captureUniqueTickerCounts: [baselineCapture.runs[0].screens.today.facts.uniqueCardTickers, currentCaptureFacts.uniqueCardTickers],
  };
  check(report.preWavePayloadParity.tickersIdenticalInOrder && report.preWavePayloadParity.dataElIdsIdenticalInOrder
    && report.preWavePayloadParity.moveTextIdentical && report.preWavePayloadParity.planTextIdentical,
    "pre-wave ticker order, data-el identities, Moves and Plans text equal baseline artifact", report.failures);
  check(basePayload.tickers.length === currentCaptureFacts.chipCount
    && baseline.tickers.length === currentCaptureFacts.chipCount
    && report.preWavePayloadParity.captureCardCounts[0] === report.preWavePayloadParity.captureCardCounts[1]
    && report.preWavePayloadParity.captureUniqueTickerCounts[0] === report.preWavePayloadParity.captureUniqueTickerCounts[1],
    "baseline and new capture retain identical card/chip counts", report.failures);
  const take = async (name) => page.screenshot({ path: path.join(out, name + ".png"), fullPage: false });
  const exactTabs = baseline.tablists === 1 && baseline.tabs.length === 2
    && baseline.tabs[0].label === "Moves" && baseline.tabs[1].label === "Plans"
    && baseline.tabs.every((t) => t.role === "tab" && t.controls && t.id === baseline.panels[t.label.toLowerCase()]?.labelledby)
    && baseline.tabs[0].controls === "today-rail-panel-moves" && baseline.tabs[1].controls === "today-rail-panel-plans"
    && baseline.panels.moves.role === "tabpanel" && baseline.panels.plans.role === "tabpanel";
  check(exactTabs, "exactly two correctly labelled accessible tabs with existing target panels", report.failures);
  check(["T0", "T1", "T2", "M0", "R1"].every((id) => baseline.visibleContext[id].mounted && baseline.visibleContext[id].outsidePanels),
    "regime/health/guidance/positions/R1 remain mounted outside tabs", report.failures);
  check(["T0", "T1", "T2"].every((id) => baseline.visibleContext[id].visible),
    "regime/health/guidance are actually visible", report.failures);
  check(baseline.movesHeadCount === 1 && baseline.plansHeadCount === 1, "one Moves view and one Plans view", report.failures);
  check(basePayload.moves.length === 5 && baseline.moves.length === 5, "all five existing Moves rows are retained", report.failures);
  check(baseline.tabs[0]?.selected === "true" && baseline.tabs[0]?.tabIndex === 0 && baseline.tabs[1]?.tabIndex === -1
    && baseline.panels.moves.exists && !baseline.panels.moves.hidden && baseline.panels.plans.exists && baseline.panels.plans.hidden,
    "cold default has Moves active and only Plans hidden", report.failures);
  report.checks.push({ name: "cold-default-and-panel-dom", facts: baseline });
  await take("moves-default");

  await page.locator("#today-rail-tab-plans").click();
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-plans")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  await page.waitForFunction(() => {
    const charts = [...document.querySelectorAll("#today-rail-panel-plans .p-chart")];
    return charts.length > 0 && charts.every((e) => e.getBoundingClientRect().width > 0);
  }, null, { timeout: 10000 });
  let after = await facts();
  check(after.tabs[1]?.tabIndex === 0 && after.tabs[0]?.tabIndex === -1 && after.panels.plans.exists && !after.panels.plans.hidden && after.panels.moves.hidden,
    "click activates Plans and hides only Moves panel", report.failures);
  check(sameCore(baseline, after), "click leaves normalized row/plan text and data-el identity order unchanged (within artifact)", report.failures);
  check(after.planCharts.length > 0 && after.planCharts.every((c) => c.width > 0 && c.height > 0 && !c.hidden),
    "plan chart dimensions are nonzero after revealing the formerly hidden panel", report.failures);
  report.checks.push({ name: "click-plans", facts: after });
  await take("plans-click");

  await page.locator("#today-rail-tab-plans").press("ArrowLeft");
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-moves")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  const focusFacts = await page.evaluate(() => { const e = document.activeElement; const s = e ? getComputedStyle(e) : null; return { id: e?.id, outlineStyle: s?.outlineStyle, outlineWidth: s?.outlineWidth, outlineColor: s?.outlineColor, boxShadow: s?.boxShadow }; });
  check(focusFacts.id === "today-rail-tab-moves", "ArrowLeft activates and focuses Moves", report.failures);
  check((focusFacts.outlineStyle !== "none" && focusFacts.outlineWidth !== "0px") || focusFacts.boxShadow !== "none",
    "keyboard focus has a visible outline or shadow", report.failures);
  report.focusFacts = focusFacts;
  await page.locator("#today-rail-tab-moves").press("ArrowRight");
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-plans")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  check(await page.evaluate(() => document.activeElement?.id === "today-rail-tab-plans"), "ArrowRight activates and focuses Plans", report.failures);
  await page.locator("#today-rail-tab-plans").press("ArrowLeft");
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-moves")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  await page.locator("#today-rail-tab-moves").press("End");
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-plans")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  check(await page.evaluate(() => document.activeElement?.id === "today-rail-tab-plans"), "End activates and focuses Plans", report.failures);
  await page.locator("#today-rail-tab-plans").press("Home");
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-moves")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  check(await page.evaluate(() => document.activeElement?.id === "today-rail-tab-moves"), "Home activates and focuses Moves", report.failures);
  report.checks.push({ name: "keyboard-arrows-home-end", passed: report.failures.length === 0 });

  await page.locator("#today-rail-tab-plans").click();
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("market"));
  await page.waitForTimeout(800);
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("today"));
  await page.waitForFunction(() => document.querySelector("#today-rail-tab-plans")?.getAttribute("aria-selected") === "true", null, { timeout: 10000 });
  after = await facts();
  check(after.tabs[1]?.tabIndex === 0 && after.panels.plans.exists && !after.panels.plans.hidden && after.panels.moves.hidden,
    "active tab persists through the real Explore away/back repaint", report.failures);
  check(sameCore(baseline, after), "router repaint preserves normalized row/plan text and data-el identity order (within artifact)", report.failures);
  report.checks.push({ name: "public-router-repaint-persistence", facts: after });
  await take("plans-after-repaint");

  check(report.consoleErrors.length === 0, "no browser console errors", report.failures);
  check(report.pageErrors.length === 0, "no page errors", report.failures);
  check(report.remoteRequests.length === 0, "no remote requests", report.failures);
  report.artifactHash = require("crypto").createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
  report.ok = report.failures.length === 0;
  fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ artifact, artifactHash: report.artifactHash, ok: report.ok, failures: report.failures,
    moves: baseline.moves.length, plans: baseline.plans.length, dataElCount: baseline.dataElIds.length,
    consoleErrors: report.consoleErrors.length, pageErrors: report.pageErrors.length, remoteRequests: report.remoteRequests.length,
    report: path.relative(root, path.join(out, "report.json")).replace(/\\/g, "/") }, null, 2));
 } catch (e) {
  report.ok = false;
  try { if (fs.existsSync(artifact)) report.artifactHash = require("crypto").createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase(); } catch (_) {}
  report.failures.push("fatal: " + String(e && e.stack || e).slice(0, 1200));
  console.error(e);
 } finally {
  try { fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2)); } catch (e) { console.error("could not persist partial report:", e.message); }
  if (browser) { try { await browser.close(); } catch (e) { console.error("could not close browser:", e.message); } }
 }
 if (report.ok === undefined) report.ok = false;
 process.exitCode = report.ok ? 0 : 1;
})();

function sameCore(a, b) {
  return JSON.stringify(a.dataElIds) === JSON.stringify(b.dataElIds)
    && JSON.stringify(a.moves) === JSON.stringify(b.moves)
    && JSON.stringify(a.plans) === JSON.stringify(b.plans)
    && a.movesHeadCount === b.movesHeadCount && a.plansHeadCount === b.plansHeadCount;
}
