"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { pathToFileURL } = require("url");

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
  console.error("usage: node tools/sb_s15_window_rank_runtime_check.cjs <artifact.html> <unique-wave-id>");
  process.exit(2);
}

const root = path.resolve(__dirname, "..");
const outputDir = path.join(root, "views", "audit", wave, "theme-window-ranks");
const reportPath = path.join(outputDir, "report.json");
const report = {
  artifact: path.basename(artifact), artifactSha256: null, wave,
  checks: [], failures: [], pageErrors: [], remoteRequests: [], screenshots: [],
};
let browser = null;
let page = null;
const check = (name, pass, evidence) => {
  const item = { name, pass: !!pass, evidence };
  report.checks.push(item);
  if (!item.pass) report.failures.push(name);
};
const save = () => {
  fs.mkdirSync(outputDir, { recursive: true });
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
};
const shot = async name => {
  const file = path.join(outputDir, `${name}.png`);
  await page.screenshot({ path: file, fullPage: false });
  report.screenshots.push(path.basename(file));
};
const settleDrawer = async selector => page.waitForFunction(sel => {
  const drawer = document.querySelector(sel);
  if (!drawer || drawer.hidden || !drawer.classList.contains("open")) return false;
  const rect = drawer.getBoundingClientRect();
  const animations = drawer.getAnimations ? drawer.getAnimations({ subtree: true }) : [];
  const running = animations.some(animation => animation.playState === "running" || animation.playState === "pending");
  return !running && Math.abs(rect.right - window.innerWidth) < 1 && Math.abs(rect.width - Math.min(520, window.innerWidth)) < 1;
}, selector, { timeout: 10000 });
const readLegendContrast = async name => page.evaluate(themeName => {
  const button = [...document.querySelectorAll("#matrix-rank-bump .theme-window-bump-name")]
    .find(item => item.dataset.themeName === themeName);
  if (!button) return { found: false };
  const parse = value => {
    const match = String(value).match(/rgba?\(\s*([\d.]+)[, ]+\s*([\d.]+)[, ]+\s*([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)/i);
    return match ? [Number(match[1]) / 255, Number(match[2]) / 255, Number(match[3]) / 255, match[4] == null ? 1 : Number(match[4])] : null;
  };
  const blend = (fg, bg) => {
    const a = fg[3];
    const outA = a + bg[3] * (1 - a);
    return [0, 1, 2].map(i => outA ? (fg[i] * a + bg[i] * bg[3] * (1 - a)) / outA : 0).concat(outA);
  };
  let background = [1, 1, 1, 1];
  const layers = [];
  const chain = [];
  for (let node = button; node && node !== document.documentElement; node = node.parentElement) chain.push(node);
  for (const node of chain.reverse()) {
    const color = parse(getComputedStyle(node).backgroundColor);
    if (color && color[3] > 0) {
      background = blend(color, background);
      layers.push({ node: node.id || node.className || node.tagName, color: getComputedStyle(node).backgroundColor });
    }
  }
  const style = getComputedStyle(button), foreground = parse(style.color);
  const linear = value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  const luminance = rgb => 0.2126 * linear(rgb[0]) + 0.7152 * linear(rgb[1]) + 0.0722 * linear(rgb[2]);
  const fg = foreground && foreground[3] < 1 ? blend(foreground, background) : foreground;
  const l1 = luminance(fg), l2 = luminance(background);
  return { found: true, themeName, foreground: style.color, background: `rgb(${background.slice(0,3).map(v => Math.round(v * 255)).join(", ")})`, fontSize: style.fontSize, opacity: style.opacity, focusVisible: button.matches(":focus-visible"), contrast: (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05), layers };
}, name);

(async () => {
  try {
    if (!fs.existsSync(artifact)) throw new Error("artifact not found: " + artifact);
    report.artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    page = await context.newPage();
    page.on("pageerror", error => report.pageErrors.push(String(error && error.message || error)));
    page.on("console", message => { if (message.type() === "error") report.pageErrors.push("console: " + message.text()); });
    page.on("request", request => { if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url()); });

    await page.goto(pathToFileURL(artifact).href, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined", null, { timeout: 180000 });
    await page.waitForTimeout(1000);
    await page.evaluate(() => window.scrollTo(0, 0));

    const moreMenu = page.locator("#nav-more");
    if (!(await moreMenu.isVisible())) {
      report.startup = await page.evaluate(() => ({
        buttons: [...document.querySelectorAll("button")].slice(0, 40).map(button => ({ id: button.id, text: button.textContent.trim(), view: button.dataset.view, display: getComputedStyle(button).display })),
        viewGroups: [...document.querySelectorAll("[role=group]")].map(group => ({ label: group.getAttribute("aria-label"), text: group.innerText.trim().slice(0, 180) })),
        bodyStart: document.body.innerText.slice(0, 1200),
      }));
      throw new Error("More menu is not visibly available: " + JSON.stringify(report.startup));
    }
    await moreMenu.click();
    const matrixNav = page.locator(".satmaps-more-menu button").filter({ hasText: /^Matrix$/ }).first();
    try {
      await matrixNav.waitFor({ state: "visible", timeout: 15000 });
    } catch (error) {
      report.navigationAfterMore = await page.evaluate(() => ({
        more: { expanded: document.getElementById("nav-more")?.getAttribute("aria-expanded"), className: document.getElementById("nav-more")?.className },
        matrixButtons: [...document.querySelectorAll('button[data-view="matrix"]')].map(button => {
          let node = button, ancestors = [];
          while (node && node !== document.body) {
            const style = getComputedStyle(node);
            const rect = node.getBoundingClientRect();
            ancestors.push({ tag: node.tagName, id: node.id, className: String(node.className || ""), display: style.display, visibility: style.visibility, hidden: node.hidden, rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height } });
            node = node.parentElement;
          }
          return { text: button.textContent.trim(), ancestors };
        }),
        buttons: [...document.querySelectorAll("button")].filter(button => /matrix|more|lab/i.test(button.textContent)).map(button => ({ text: button.textContent.trim(), html: button.outerHTML.slice(0, 500), view: button.dataset.view, visible: !!button.getClientRects().length, parent: button.parentElement?.className || "" })),
      }));
      throw new Error("Matrix route did not become visible after More click: " + JSON.stringify(report.navigationAfterMore));
    }
    await matrixNav.click();
    await page.waitForFunction(() => STATE.view === "matrix" && getComputedStyle(document.getElementById("matrixwrap")).display !== "none", null, { timeout: 30000 });
    await page.waitForSelector("#matrix-rank-bump .theme-window-bump-svg", { timeout: 30000 });
    await page.waitForTimeout(700);

    const initial = await page.evaluate(() => ({
      view: STATE.view,
      grain: STATE.matrixGrain,
      controls: [...document.querySelectorAll(".grain-btn")].map(button => ({ text: button.textContent.trim(), grain: button.dataset.grain, visible: !!(button.getClientRects().length && getComputedStyle(button).visibility !== "hidden") })),
      matrixVisible: getComputedStyle(document.getElementById("matrixwrap")).display !== "none",
      todayVisible: getComputedStyle(document.getElementById("today")).display !== "none",
    }));
    check("real Lab → Matrix navigation mounts Explore without Today", initial.view === "matrix" && initial.matrixVisible && !initial.todayVisible && initial.controls.some(item => item.visible), initial);

    // A Matrix row explicitly switches to the legacy Cards list. Verify the
    // Explore shell follows that state change instead of leaving Cards mounted
    // under the hidden #cards-hero host.
    await page.locator('.grain-btn[data-grain="sub"]').click();
    await page.waitForFunction(() => STATE.matrixGrain === "sub", null, { timeout: 15000 });
    const routeTheme = "Iron & Steel Products";
    await page.locator(`#matrix-tbody tr[data-theme-name=${JSON.stringify(routeTheme)}]`).click();
    await page.waitForFunction(() => STATE.view === "cards" && localStorage.getItem("satmaps_screen") === "today" &&
      getComputedStyle(document.getElementById("cards-hero")).display !== "none", null, { timeout: 15000 });
    const routedCard = page.locator(`[id="card-${encodeURIComponent(routeTheme)}"] .cardhead .row1`).first();
    await routedCard.waitFor({ state: "visible", timeout: 15000 });
    const cardRoute = await page.evaluate(name => {
      const card = document.getElementById("card-" + encodeURIComponent(name));
      const title = card?.querySelector(".cardhead .row1");
      const r = title?.getBoundingClientRect();
      return { screen: localStorage.getItem("satmaps_screen"), view: STATE.view, industry: STATE.industry, sector: STATE.sector,
        todayVisible: getComputedStyle(document.getElementById("today")).display !== "none",
      cardsHeroVisible: getComputedStyle(document.getElementById("cards-hero")).display !== "none",
        filteredRows: filteredRows().length, cardTitle: title?.innerText.replace(/\s+/g, " ").trim() || "",
        cardRect: r ? { x: r.x, y: r.y, width: r.width, height: r.height } : null };
    }, routeTheme);
    check("Matrix row hands off to visible Today Cards and keeps selected sub-theme", cardRoute.screen === "today" &&
      cardRoute.view === "cards" && cardRoute.industry === "Industrial Products" && cardRoute.todayVisible &&
      cardRoute.cardsHeroVisible && cardRoute.filteredRows > 0 && cardRoute.cardTitle.toUpperCase().includes(routeTheme.toUpperCase()) &&
      cardRoute.cardRect && cardRoute.cardRect.width > 0 && cardRoute.cardRect.height > 0, cardRoute);

    const beforeSubReload = cardRoute;
    await page.reload({ waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined" &&
      STATE.view === "cards" && localStorage.getItem("satmaps_screen") === "today" &&
      getComputedStyle(document.getElementById("cards-hero")).display !== "none", null, { timeout: 180000 });
    const reloadedCard = page.locator(`[id="card-${encodeURIComponent(routeTheme)}"] .cardhead .row1`).first();
    await reloadedCard.waitFor({ state: "visible", timeout: 30000 });
    const afterSubReload = await page.evaluate(name => {
      const title = document.querySelector(`[id="card-${encodeURIComponent(name)}"] .cardhead .row1`);
      return { screen: localStorage.getItem("satmaps_screen"), view: STATE.view,
        industry: STATE.industry, sector: STATE.sector, filteredRows: filteredRows().length,
        hash: location.hash, cardsHeroVisible: getComputedStyle(document.getElementById("cards-hero")).display !== "none",
        cardVisible: !!title && title.getBoundingClientRect().width > 0 && title.getBoundingClientRect().height > 0 };
    }, routeTheme);
    check("typed sub-theme selection restores industry, sector, count and visible Cards after real reload",
      beforeSubReload.screen === afterSubReload.screen && beforeSubReload.view === afterSubReload.view &&
      beforeSubReload.industry === afterSubReload.industry && beforeSubReload.sector === afterSubReload.sector &&
      beforeSubReload.filteredRows === afterSubReload.filteredRows && afterSubReload.hash.startsWith("#theme=sub:") &&
      afterSubReload.cardsHeroVisible && afterSubReload.cardVisible, { before: beforeSubReload, after: afterSubReload });
    await routedCard.click();
    await settleDrawer("#theme-drawer");
    const routedHistory = await page.evaluate(name => {
      const drawer = document.querySelector("#theme-drawer.open");
      const history = drawer?.querySelector(".td-rank-history");
      const svg = history?.querySelector("svg[role=img]");
      const pointTitles = [...(svg?.querySelectorAll("circle title") || [])].map(node => node.textContent.trim());
      const gapTitles = [...(svg?.querySelectorAll("line title") || [])].map(node => node.textContent.trim());
      const tableRows = [...(history?.querySelectorAll(".td-rank-history-table tbody tr") || [])]
        .map(row => [...row.cells].map(cell => cell.textContent.trim()));
      return { open: !!drawer, title: document.getElementById("td-title")?.textContent || "",
        pointCount: pointTitles.length, gapTitles, tableRowCount: tableRows.length, tableRows,
        hasOct1CurrentPoint: pointTitles.some(text => /2026-10-01: raw rank #51; plotted rank #51; complete; 185\/185 names/.test(text)),
        gapDates: gapTitles.map(text => text.split(":")[0]) };
    }, routeTheme);
    check("Matrix-selected current theme opens its source-backed Oct 1 dated history", routedHistory.open &&
      routedHistory.title.includes(routeTheme) && routedHistory.hasOct1CurrentPoint && routedHistory.pointCount === 8 &&
      routedHistory.tableRowCount === 12 && ["2026-09-24", "2026-09-25"].every(date => routedHistory.gapDates.includes(date)) &&
      ["2026-09-28", "2026-09-30"].every(date => routedHistory.gapDates.includes(date)), routedHistory);
    await shot("matrix-row-today-cards-dated-history");
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => {
      const drawer = document.getElementById("theme-drawer");
      return !!(drawer && (drawer.hidden || !drawer.classList.contains("open")));
    }, null, { timeout: 10000 });
    const matrixPage = page;
    for (const target of [
      { name: "Pharmaceuticals", rank: 33 },
      { name: "Oil Equipment & Services", rank: 2 },
    ]) {
      // Independent browser context prevents the prior row's parent filters
      // from changing which later Matrix rows are actually available.
      page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
      page.on("pageerror", error => report.pageErrors.push(`${target.name}: ${String(error && error.message || error)}`));
      page.on("console", message => { if (message.type() === "error") report.pageErrors.push(`${target.name} console: ${message.text()}`); });
      page.on("request", request => { if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url()); });
      await page.goto(pathToFileURL(artifact).href, { waitUntil: "load", timeout: 180000 });
      await page.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined", null, { timeout: 180000 });
      await page.locator("#nav-more").click();
      const targetMatrix = page.locator(".satmaps-more-menu button").filter({ hasText: /^Matrix$/ }).first();
      await targetMatrix.waitFor({ state: "visible", timeout: 15000 });
      await targetMatrix.click();
      await page.waitForFunction(() => STATE.view === "matrix" && getComputedStyle(document.getElementById("matrixwrap")).display !== "none", null, { timeout: 30000 });
      await page.locator('.grain-btn[data-grain="sub"]').click();
      await page.waitForFunction(() => STATE.matrixGrain === "sub", null, { timeout: 15000 });
      await page.locator(`#matrix-tbody tr[data-theme-name=${JSON.stringify(target.name)}]`).click();
      await page.waitForFunction(() => STATE.view === "cards" && localStorage.getItem("satmaps_screen") === "today" &&
        getComputedStyle(document.getElementById("cards-hero")).display !== "none", null, { timeout: 15000 });
      const targetCard = page.locator(`[id="card-${encodeURIComponent(target.name)}"] .cardhead .row1`).first();
      await targetCard.waitFor({ state: "visible", timeout: 15000 });
      await targetCard.click();
      await settleDrawer("#theme-drawer");
      const historyEvidence = await page.evaluate(({ name, rank }) => {
        const drawer = document.querySelector("#theme-drawer.open");
        const history = drawer?.querySelector(".td-rank-history");
        const svg = history?.querySelector("svg[role=img]");
        const pointTitles = [...(svg?.querySelectorAll("circle title") || [])].map(node => node.textContent.trim());
        const gapTitles = [...(svg?.querySelectorAll("line title") || [])].map(node => node.textContent.trim());
        const tableRows = [...(history?.querySelectorAll(".td-rank-history-table tbody tr") || [])];
        return { name, expectedRank: rank, drawerTitle: document.getElementById("td-title")?.textContent || "",
          hasCurrentPoint: pointTitles.some(text => text.includes(`2026-10-01: raw rank #${rank}; plotted rank #${rank}; complete; 185/185 names`)),
          pointCount: pointTitles.length, rowCount: tableRows.length,
          hasKnownQuarantine: ["2026-09-24", "2026-09-25"].every(date => gapTitles.some(text => text.startsWith(date + ": known-incomplete-source"))),
          hasMissingGaps: ["2026-09-28", "2026-09-30"].every(date => gapTitles.some(text => text.startsWith(date + ": source-missing")))};
      }, target);
      check(`Matrix row reaches current ${target.name} dated-history drawer`, historyEvidence.drawerTitle.includes(target.name) &&
        historyEvidence.hasCurrentPoint && historyEvidence.pointCount > 0 && historyEvidence.rowCount === 12 &&
        historyEvidence.hasKnownQuarantine && historyEvidence.hasMissingGaps, historyEvidence);
      await shot(`matrix-row-${target.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-dated-history`);
      await page.keyboard.press("Escape");
      await page.waitForFunction(() => {
        const drawer = document.getElementById("theme-drawer");
        return !!(drawer && (drawer.hidden || !drawer.classList.contains("open")));
      }, null, { timeout: 10000 });
      await page.close();
      page = matrixPage;
    }

    // Legacy untyped parent links remain supported. Start with a clean browser
    // context so the observed industry/sector/count comes from this URL alone.
    const legacyPage = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    legacyPage.on("pageerror", error => report.pageErrors.push("legacy-parent: " + String(error && error.message || error)));
    legacyPage.on("console", message => { if (message.type() === "error") report.pageErrors.push("legacy-parent console: " + message.text()); });
    legacyPage.on("request", request => { if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url()); });
    await legacyPage.goto(pathToFileURL(artifact).href + "#theme=Industrial%20Products", { waitUntil: "load", timeout: 180000 });
    await legacyPage.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined" && STATE.industry === "Industrial Products", null, { timeout: 180000 });
    const legacyParent = await legacyPage.evaluate(() => ({ industry: STATE.industry, sector: STATE.sector,
      filteredRows: filteredRows().length, hash: location.hash, screen: localStorage.getItem("satmaps_screen") }));
    check("legacy untyped industry link restores the parent selection", legacyParent.industry === "Industrial Products" &&
      legacyParent.filteredRows > 0 && legacyParent.hash === "#theme=Industrial%20Products", legacyParent);

    await legacyPage.locator("#nav-more").click();
    const legacyMatrixNav = legacyPage.locator(".satmaps-more-menu button").filter({ hasText: /^Matrix$/ }).first();
    await legacyMatrixNav.waitFor({ state: "visible", timeout: 15000 });
    await legacyMatrixNav.click();
    await legacyPage.waitForFunction(() => STATE.view === "matrix" && getComputedStyle(document.getElementById("matrixwrap")).display !== "none", null, { timeout: 30000 });
    await legacyPage.locator('.grain-btn[data-grain="industry"]').click();
    await legacyPage.waitForFunction(() => STATE.matrixGrain === "industry", null, { timeout: 15000 });
    const parentRow = legacyPage.locator('#matrix-tbody tr[data-theme-name="Industrial Products"]').first();
    await parentRow.waitFor({ state: "visible", timeout: 15000 });
    await parentRow.click();
    await legacyPage.waitForFunction(() => STATE.view === "cards" && localStorage.getItem("satmaps_screen") === "today", null, { timeout: 15000 });
    const parentDeselected = await legacyPage.evaluate(() => ({ industry: STATE.industry, sector: STATE.sector,
      filteredRows: filteredRows().length, hash: location.hash, view: STATE.view }));
    check("deselecting the selected industry clears its deep link", parentDeselected.industry === "" &&
      parentDeselected.hash === "" && parentDeselected.view === "cards", parentDeselected);
    await legacyPage.reload({ waitUntil: "load", timeout: 180000 });
    await legacyPage.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined" && STATE.view === "cards", null, { timeout: 180000 });
    const parentAfterDeselectionReload = await legacyPage.evaluate(() => ({ industry: STATE.industry,
      sector: STATE.sector, filteredRows: filteredRows().length, hash: location.hash }));
    check("cleared industry selection stays cleared after reload", parentAfterDeselectionReload.industry === "" &&
      parentAfterDeselectionReload.hash === "", parentAfterDeselectionReload);
    await legacyPage.locator("#nav-more").click();
    await legacyPage.locator(".satmaps-more-menu button").filter({ hasText: /^Matrix$/ }).first().click();
    await legacyPage.waitForFunction(() => STATE.view === "matrix", null, { timeout: 30000 });
    await legacyPage.locator('.grain-btn[data-grain="industry"]').click();
    await legacyPage.waitForFunction(() => STATE.matrixGrain === "industry", null, { timeout: 15000 });
    await legacyPage.locator('#matrix-tbody tr[data-theme-name="Industrial Products"]').first().click();
    await legacyPage.waitForFunction(() => STATE.view === "cards" && STATE.industry === "Industrial Products" &&
      location.hash.startsWith("#theme=industry:"), null, { timeout: 15000 });
    const selectedParentBeforeReload = await legacyPage.evaluate(() => ({ industry: STATE.industry, sector: STATE.sector,
      filteredRows: filteredRows().length, hash: location.hash }));
    await legacyPage.reload({ waitUntil: "load", timeout: 180000 });
    await legacyPage.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined" &&
      STATE.view === "cards" && STATE.industry === "Industrial Products", null, { timeout: 180000 });
    const selectedParentAfterReload = await legacyPage.evaluate(() => ({ industry: STATE.industry, sector: STATE.sector,
      filteredRows: filteredRows().length, hash: location.hash }));
    check("typed industry row selection restores parent scope and count after reload",
      selectedParentBeforeReload.industry === selectedParentAfterReload.industry &&
      selectedParentBeforeReload.sector === selectedParentAfterReload.sector &&
      selectedParentBeforeReload.filteredRows === selectedParentAfterReload.filteredRows &&
      selectedParentAfterReload.hash.startsWith("#theme=industry:"), { before: selectedParentBeforeReload, after: selectedParentAfterReload });
    await legacyPage.close();

    // Use a clean real browser context for cross-sectional rank checks; the
    // earlier route tests intentionally leave selected parent filters behind.
    await page.close();
    page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    page.on("pageerror", error => report.pageErrors.push("rank-oracle: " + String(error && error.message || error)));
    page.on("console", message => { if (message.type() === "error") report.pageErrors.push("rank-oracle console: " + message.text()); });
    page.on("request", request => { if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url()); });
    await page.goto(pathToFileURL(artifact).href, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined", null, { timeout: 180000 });
    await page.locator("#nav-more").click();
    const matrixForGrains = page.locator(".satmaps-more-menu button").filter({ hasText: /^Matrix$/ }).first();
    await matrixForGrains.waitFor({ state: "visible", timeout: 15000 });
    await matrixForGrains.click();
    await page.waitForFunction(() => STATE.view === "matrix" && getComputedStyle(document.getElementById("matrixwrap")).display !== "none", null, { timeout: 30000 });

    const grains = ["sub", "industry", "sector"];
    for (const grain of grains) {
      const control = page.locator(`.grain-btn[data-grain="${grain}"]`);
      await control.waitFor({ state: "visible", timeout: 15000 });
      await control.click();
      await page.waitForFunction(g => STATE.matrixGrain === g, grain, { timeout: 15000 });
      await page.waitForFunction(() => {
        const host = document.querySelector("#matrix-rank-bump .theme-window-bump");
        return !!(host && host.querySelector(".theme-window-bump-svg"));
      }, null, { timeout: 15000 });
      await page.waitForTimeout(150);

      const evidence = await page.evaluate(expectedGrain => {
        const grain = expectedGrain === "sub" ? "sub_industry" : expectedGrain;
        const sourceThemes = grain === "sub_industry" ? DATA.themes : grain === "industry" ? DATA.industryThemes : DATA.sectorThemes;
        const themes = (sourceThemes || []).filter(theme => theme && theme.grain === grain);
        const valueFields = { "1d": "medianRel1d", "5d": "medianRel5d", "20d": "medianRel20d", "63d": "medianRel63d" };
        const coverageFields = { "1d": "rankCoverage1d", "5d": "rankCoverage5d", "20d": "rankCoverage20d", "63d": "rankCoverage63d" };
        const oracleErrors = [];
        for (const theme of themes) {
          for (const [key, valueField] of Object.entries(valueFields)) {
            const coverage = theme[coverageFields[key]];
            const valid = Number.isInteger(coverage) && coverage > 0 && typeof theme[valueField] === "number" && Number.isFinite(theme[valueField]);
            const eligible = themes.filter(candidate => {
              const count = candidate[coverageFields[key]], value = candidate[valueField];
              return Number.isInteger(count) && count > 0 && typeof value === "number" && Number.isFinite(value);
            });
            const rank = valid ? 1 + eligible.filter(candidate => candidate[valueField] > theme[valueField]).length : null;
            const entry = (theme.windowRanks || []).find(item => item.key === key);
            if (!entry || entry.rank !== rank || entry.eligibleThemeCount !== eligible.length || entry.status !== (valid ? "available" : "no-valid-members")) {
              oracleErrors.push({ theme: theme.name, key, expected: { rank, n: eligible.length }, actual: entry || null });
            }
          }
        }
        const candidates = themes.filter(theme => (theme.windowRanks || []).some(item => item.key === "63d" && Number.isInteger(item.rank)))
          .sort((a, b) => {
            const ra = a.windowRanks.find(item => item.key === "63d").rank;
            const rb = b.windowRanks.find(item => item.key === "63d").rank;
            return ra - rb || String(a.name).localeCompare(String(b.name));
          });
        const expectedNames = candidates.slice(0, 14).map(theme => theme.name);
        const items = [...document.querySelectorAll("#matrix-rank-bump .theme-window-bump-item")].map(item => ({
          name: item.dataset.themeName,
          aria: item.getAttribute("aria-label"),
          circles: item.querySelectorAll("circle.theme-window-bump-point").length,
          lines: item.querySelectorAll("line.theme-window-bump-line").length,
          rect: (() => { const r = item.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; })(),
        }));
        const svg = document.querySelector("#matrix-rank-bump .theme-window-bump-svg");
        const svgRect = svg?.getBoundingClientRect();
        const lowerAxis = [...(svg?.querySelectorAll("text") || [])].find(node => node.textContent.trim() === "lowest shown");
        const lowerRect = lowerAxis?.getBoundingClientRect();
        return {
          stateGrain: STATE.matrixGrain,
          grain,
          themeCount: themes.length,
          eligible63Count: candidates.length,
          items,
          expectedNames,
          actualNames: items.map(item => item.name),
          oracleErrorCount: oracleErrors.length,
          oracleErrors: oracleErrors.slice(0, 5),
          lineCount: document.querySelectorAll("#matrix-rank-bump .theme-window-bump-line").length,
          note: document.querySelector("#matrix-rank-bump .theme-window-bump-note")?.textContent || "",
          svgAria: svg?.getAttribute("aria-label") || "",
          chartKey: document.querySelector("#matrix-rank-bump .theme-window-bump-key")?.innerText.replace(/\s+/g, " ").trim() || "",
          svgBounds: svgRect ? { x: svgRect.x, y: svgRect.y, width: svgRect.width, height: svgRect.height } : null,
          lowerAxisBounds: lowerRect ? { x: lowerRect.x, y: lowerRect.y, width: lowerRect.width, height: lowerRect.height } : null,
          rowCount: document.querySelectorAll("#matrix-tbody tr[data-theme-name]").length,
        };
      }, grain);
      const expected = evidence.expectedNames.join("\u0000");
      const actual = evidence.actualNames.join("\u0000");
      const chartOk = evidence.stateGrain === grain && evidence.oracleErrorCount === 0 &&
        evidence.items.length === Math.min(14, evidence.eligible63Count) && actual === expected &&
        evidence.items.every(item => item.aria && item.rect.width > 0 && item.rect.height > 0) &&
        evidence.svgBounds && evidence.svgBounds.width <= 720 && evidence.svgBounds.height >= 220 && evidence.svgBounds.height <= 230 &&
        evidence.lowerAxisBounds && evidence.lowerAxisBounds.x >= evidence.svgBounds.x - 1 &&
        /selected or hovered theme/i.test(evidence.chartKey) && /other themes for comparison/i.test(evidence.chartKey) &&
        /current-session cross-sectional relative-return ranks/i.test(evidence.note) &&
        /separate from dated rank history/i.test(evidence.note);
      check(`window-rank chart matches independent ${grain} payload oracle`, chartOk, evidence);
      await shot(`matrix-${grain}`);

      if (grain === "sub") {
        const first = page.locator("#matrix-rank-bump .theme-window-bump-item").first();
        const themeName = await first.getAttribute("data-theme-name");
        const legendButton = page.locator("#matrix-rank-bump .theme-window-bump-name").first();
        await legendButton.hover();
        const hover = await page.evaluate(name => ({
          matrixRow: [...document.querySelectorAll("#matrix-tbody tr[data-theme-name]")].some(row => row.dataset.themeName === name && row.classList.contains("theme-rank-hover")),
          legendButton: [...document.querySelectorAll("#matrix-rank-bump .theme-window-bump-name")].some(button => button.dataset.themeName === name),
          selectedStroke: getComputedStyle(document.querySelector("#matrix-rank-bump .theme-window-bump-item.is-active .theme-window-bump-line")).stroke,
          contextStroke: getComputedStyle(document.querySelector("#matrix-rank-bump .theme-window-bump-item:not(.is-active) .theme-window-bump-line")).stroke,
        }), themeName);
        check("pointer hover cross-highlights Matrix row and makes the selected line distinct from context lines",
          hover.matrixRow && hover.legendButton && hover.selectedStroke !== hover.contextStroke, { themeName, ...hover });
        const dayContrast = await readLegendContrast(themeName);
        check("Day hovered legend text meets 4.5:1 contrast", dayContrast.found && dayContrast.contrast >= 4.5,
          { edition: "day", ...dayContrast });
        await shot("matrix-sub-selected");
        await page.mouse.move(1580, 960);

        const namedLegendButton = page.locator(`#matrix-rank-bump .theme-window-bump-name[data-theme-name=${JSON.stringify(themeName)}]`);
        await namedLegendButton.focus();
        await page.keyboard.press("Tab");
        await page.keyboard.press("Shift+Tab");
        const focus = await page.evaluate(name => [...document.querySelectorAll("#matrix-tbody tr[data-theme-name]")]
          .some(row => row.dataset.themeName === name && row.classList.contains("theme-rank-hover")), themeName);
        check("keyboard focus cross-highlights Matrix row", focus, { themeName, highlighted: focus });
        const dayFocusContrast = await readLegendContrast(themeName);
        check("Day keyboard-visible focused legend text meets 4.5:1 contrast", dayFocusContrast.found && dayFocusContrast.focusVisible && dayFocusContrast.contrast >= 4.5,
          { edition: "day", ...dayFocusContrast });
        await first.press("Enter");
        await page.waitForFunction(name => {
          const drawer = document.querySelector("#theme-drawer.open");
          return !!(drawer && !drawer.hidden && document.getElementById("td-title")?.textContent.includes(name));
        }, themeName, { timeout: 15000 });
        await settleDrawer("#theme-drawer");
        const drawer = await page.evaluate(expectedName => {
          const d = document.getElementById("theme-drawer");
          const bump = d?.querySelector(".td-sec .theme-window-bump");
          const history = d?.querySelector(".td-rank-history");
          const headings = [...(d?.querySelectorAll(".td-sec .td-flag") || [])].map(node => node.textContent.trim());
          const title = document.getElementById("td-title")?.textContent || "";
          const rankBump = bump?.querySelector(".theme-window-bump-svg");
          return {
            open: !!(d && d.classList.contains("open") && !d.hidden),
            title,
            expectedName,
            windowRanksSection: headings.includes("WINDOW RANKS"),
            datedHistorySection: headings.includes("RANK HISTORY"),
            windowRanksCaption: bump?.querySelector(".theme-window-bump-note")?.textContent || "",
            windowRanksSvg: !!rankBump,
            historyPresent: !!history,
            historyText: history?.innerText.replace(/\s+/g, " ").trim().slice(0, 800) || "",
            chartItems: bump?.querySelectorAll(".theme-window-bump-item").length || 0,
            bounds: (() => { const r = d?.getBoundingClientRect(); return r ? { x: r.x, y: r.y, width: r.width, height: r.height } : null; })(),
          };
        }, themeName);
        check("keyboard activation opens chosen Theme drawer with separate window ranks and dated history", drawer.open && drawer.title.includes(themeName) && drawer.windowRanksSection && drawer.datedHistorySection && drawer.windowRanksSvg && drawer.historyPresent && drawer.chartItems > 0, drawer);
        await shot("theme-drawer-window-ranks-and-history");
        await page.keyboard.press("Escape");
        await page.waitForFunction(() => {
          const drawer = document.getElementById("theme-drawer");
          return !!(drawer && (drawer.hidden || !drawer.classList.contains("open")));
        }, null, { timeout: 10000 });
        check("Escape closes sub-industry drawer", true, { themeName });
      } else {
        const item = page.locator("#matrix-rank-bump .theme-window-bump-item").first();
        const selectedName = await item.getAttribute("data-theme-name");
        await item.press("Enter");
        await page.waitForFunction(({ name, expectedGrain }) => {
          const drawer = document.querySelector("#theme-drawer.open");
          return !!(drawer && !drawer.hidden && THEME_DRAWER_NAME === name && THEME_DRAWER_GRAIN === expectedGrain);
        }, { name: selectedName, expectedGrain: grain }, { timeout: 15000 });
        await settleDrawer("#theme-drawer");
        const parentDrawer = await page.evaluate(({ name, expectedGrain }) => {
          const field = expectedGrain === "industry" ? "ind" : "sector";
          const sourceThemes = expectedGrain === "industry" ? DATA.industryThemes : DATA.sectorThemes;
          const selectedMeta = (sourceThemes || []).find(theme => theme && theme.grain === expectedGrain && theme.name === name);
          const sourceRows = STATE.showEtf && Array.isArray(DATA.etfRows) ? DATA.rows.concat(DATA.etfRows) : DATA.rows;
          const members = sourceRows.filter(row => row && row[field] === name);
          const history = document.querySelector("#theme-drawer .td-rank-history")?.innerText.replace(/\s+/g, " ") || "";
          const title = document.getElementById("td-title")?.textContent || "";
          const meta = document.getElementById("td-meta")?.textContent || "";
          return {
            name, expectedGrain, drawerGrain: THEME_DRAWER_GRAIN,
            metadataIdentity: !!selectedMeta && selectedMeta.name === THEME_DRAWER_NAME,
            expectedMemberCount: members.length,
            memberCountCopyMatches: meta.startsWith(members.length + " visible " + expectedGrain + " members"),
            title, titleContainsSelectedName: title.includes(name),
            parentHistoryCaveat: /currently available only for sub-industries/.test(history),
            bodyChartGrain: document.querySelector("#theme-drawer .theme-window-bump-item")?.getAttribute("data-theme-name") || "",
            sameNameOtherGrainExists: (expectedGrain === "industry" ? DATA.themes : DATA.industryThemes)
              ?.some(theme => theme && theme.name === name) || false,
          };
        }, { name: selectedName, expectedGrain: grain });
        check(`real ${grain} rank-bump activation preserves grain and matching member/metadata scope`,
          parentDrawer.drawerGrain === grain && parentDrawer.metadataIdentity && parentDrawer.expectedMemberCount > 0 &&
          parentDrawer.memberCountCopyMatches && parentDrawer.titleContainsSelectedName &&
          parentDrawer.parentHistoryCaveat && parentDrawer.bodyChartGrain === selectedName, parentDrawer);
        await shot(`theme-drawer-${grain}-scope`);

        if (grain === "industry") {
          const picker = page.locator("#theme-drawer .td-member-picker");
          if (await picker.count()) {
            await picker.locator("summary").click();
            const member = picker.locator("button.td-member-picker-option").first();
            if (await member.count()) {
              const symbol = await member.getAttribute("data-sym");
              await member.click();
              await page.waitForFunction(sym => {
                const drawer = document.getElementById("drawer");
                return !!(drawer?.classList.contains("open") && document.getElementById("d-symbol")?.textContent.includes(sym));
              }, symbol, { timeout: 15000 });
              await settleDrawer("#drawer");
              const back = page.locator("#d-theme-back");
              await back.waitFor({ state: "visible", timeout: 10000 });
              await back.click();
              await page.waitForFunction(({ name, expectedGrain }) => {
                const drawer = document.querySelector("#theme-drawer.open");
                return !!(drawer && THEME_DRAWER_NAME === name && THEME_DRAWER_GRAIN === expectedGrain);
              }, { name: selectedName, expectedGrain: grain }, { timeout: 15000 });
              await settleDrawer("#theme-drawer");
              check("parent-grain member → stock → back restores exact parent context", true,
                { grain, themeName: selectedName, member: symbol });
            } else check("parent-grain member/back navigation has a source-backed selectable member", false, { grain });
          } else check("parent-grain member/back navigation exposes member chooser", false, { grain });
        }
        await page.keyboard.press("Escape");
        await page.waitForFunction(() => {
          const drawer = document.getElementById("theme-drawer");
          return !!(drawer && (drawer.hidden || !drawer.classList.contains("open")));
        }, null, { timeout: 10000 });
        check(`Escape closes ${grain} drawer`, true, { themeName: selectedName });
      }
    }

    // Toggle Night through the visible Settings UI, save, reload, then audit the
    // actual hovered/focused legend text on the persisted edition.
    const settingsButton = page.locator("#btn-open-settings");
    await settingsButton.click();
    const settingsDialog = page.locator("#settings-dialog");
    await settingsDialog.waitFor({ state: "visible", timeout: 15000 });
    const nightToggle = page.locator("#dr-night-edition");
    await nightToggle.check();
    await page.locator("#dr-save").click();
    await settingsDialog.waitFor({ state: "hidden", timeout: 15000 });
    await page.reload({ waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && typeof DATA !== "undefined", null, { timeout: 180000 });
    await settingsButton.waitFor({ state: "visible", timeout: 15000 });
    await settingsButton.click();
    await settingsDialog.waitFor({ state: "visible", timeout: 15000 });
    const persistedNight = await nightToggle.isChecked();
    check("real Settings save persists Night across reload", persistedNight, { checked: persistedNight });
    await page.keyboard.press("Escape");
    await settingsDialog.waitFor({ state: "hidden", timeout: 10000 });
    await page.locator("#nav-more").click();
    const nightMatrixNav = page.locator(".satmaps-more-menu button").filter({ hasText: /^Matrix$/ }).first();
    await nightMatrixNav.waitFor({ state: "visible", timeout: 15000 });
    await nightMatrixNav.click();
    await page.waitForFunction(() => STATE.view === "matrix" && getComputedStyle(document.getElementById("matrixwrap")).display !== "none", null, { timeout: 30000 });
    await page.locator('.grain-btn[data-grain="sub"]').click();
    await page.waitForFunction(() => STATE.matrixGrain === "sub" && document.querySelector("#matrix-rank-bump .theme-window-bump-name"), null, { timeout: 15000 });
    const nightLegend = page.locator("#matrix-rank-bump .theme-window-bump-name").first();
    const nightThemeName = await nightLegend.getAttribute("data-theme-name");
    await nightLegend.hover();
    const nightHoverContrast = await readLegendContrast(nightThemeName);
    check("Night hovered legend text meets 4.5:1 contrast", nightHoverContrast.found && nightHoverContrast.contrast >= 4.5,
      { edition: "night", ...nightHoverContrast });
    await nightLegend.focus();
    await page.keyboard.press("Tab");
    await page.keyboard.press("Shift+Tab");
    const nightFocusContrast = await readLegendContrast(nightThemeName);
    check("Night keyboard-visible focused legend text meets 4.5:1 contrast", nightFocusContrast.found && nightFocusContrast.focusVisible && nightFocusContrast.contrast >= 4.5,
      { edition: "night", ...nightFocusContrast });
    await shot("matrix-sub-selected-night");
  } catch (error) {
    report.failures.push("uncaught: " + String(error && error.stack || error));
  } finally {
    report.pageErrors = [...new Set(report.pageErrors)];
    report.remoteRequests = [...new Set(report.remoteRequests)];
    report.ok = report.failures.length === 0 && report.pageErrors.length === 0 && report.remoteRequests.length === 0;
    report.finishedAt = new Date().toISOString();
    save();
    if (browser) await browser.close().catch(() => {});
    console.log(JSON.stringify({ ok: report.ok, sha256: report.artifactSha256, checks: report.checks.length,
      failures: report.failures, pageErrors: report.pageErrors.length, remoteRequests: report.remoteRequests.length, report: reportPath }, null, 2));
    if (!report.ok) process.exitCode = 1;
  }
})();
