#!/usr/bin/env node
"use strict";

// Exact-artifact More-menu geometry and keyboard baseline. Editions use the
// product Settings controls; no DOM/style mutation or storage seeding.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { pathToFileURL } = require("url");
const root = path.resolve(__dirname, "..");
const artifact = path.resolve(process.argv[2] || "");
const wave = process.argv[3];
if (!process.argv[2] || !wave || !/^[a-z0-9_-]+$/i.test(wave)) {
  console.error("usage: node tools/sb_more_menu_clip_check.cjs <artifact.html> <unique-wave>");
  process.exit(2);
}
const outputDir = path.join(root, "views", "audit", wave);
if (fs.existsSync(outputDir)) {
  console.error("refusing to overwrite evidence: " + outputDir);
  process.exit(2);
}
const candidates = [path.join(root, "node_modules", "playwright"), path.join(root, "..", "unidesk_terminal", "node_modules", "playwright"), "playwright"];
let chromium;
for (const candidate of candidates) { try { chromium = require(candidate).chromium; break; } catch (_) {} }
if (!chromium) throw new Error("Playwright is unavailable from configured workspace candidates");
const sha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
const report = { artifact, artifactSha256: sha256, wave, startedAt: new Date().toISOString(), cases: [], errors: [] };
report.legacyModeMigration = [];
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const rect = r => r ? { x: r.x, y: r.y, width: r.width, height: r.height, top: r.top, right: r.right, bottom: r.bottom, left: r.left } : null;
let browser;
async function main() {
  fs.mkdirSync(outputDir, { recursive: true });
  browser = await chromium.launch({ headless: true });
  for (const width of [1600, 1280]) {
    for (const edition of ["day", "night"]) {
      const context = await browser.newContext({ viewport: { width, height: 1000 }, deviceScaleFactor: 1 });
      const page = await context.newPage();
      const item = { width, edition, pageErrors: [], remoteRequests: [], screenshots: [] };
      page.on("pageerror", err => item.pageErrors.push(String(err)));
      page.on("request", req => { if (!req.url().startsWith("file:")) item.remoteRequests.push(req.url()); });
      try {
        await page.goto(pathToFileURL(artifact).href, { waitUntil: "load" });
        await delay(1200);
        if (edition === "night") {
          await page.locator("#btn-open-settings").click();
          await page.locator("#settings-dialog[open]").waitFor();
          await page.locator("#dr-night-edition").check();
          await Promise.all([
            page.waitForEvent("load"),
            page.locator("#dr-save").click(),
          ]);
          await page.waitForFunction(() => document.documentElement.dataset.edition === "night");
          await delay(1200);
        }
        const beforeOpen = await page.evaluate(() => ({
          edition: document.documentElement.dataset.edition || "signal",
          header: (() => { const e = document.querySelector(".map-header"); return e ? { rect: e.getBoundingClientRect().toJSON(), clientHeight: e.clientHeight, scrollHeight: e.scrollHeight, overflowX: getComputedStyle(e).overflowX, overflowY: getComputedStyle(e).overflowY } : null; })(),
          topbar: (() => { const e = document.querySelector(".satmaps-topbar"); return e ? e.getBoundingClientRect().toJSON() : null; })(),
          nav: (() => { const e = document.getElementById("satmaps-primary-nav"); const c = getComputedStyle(e); return { rect: e.getBoundingClientRect().toJSON(), clientHeight: e.clientHeight, scrollHeight: e.scrollHeight, clientWidth: e.clientWidth, scrollWidth: e.scrollWidth, overflowX: c.overflowX, overflowY: c.overflowY, position: c.position }; })(),
          more: (() => { const e = document.getElementById("nav-more"); return { rect: e.getBoundingClientRect().toJSON(), display: getComputedStyle(e).display }; })(),
          wrap: (() => { const e = document.querySelector(".satmaps-more-wrap"); return { rect: e.getBoundingClientRect().toJSON(), overflowX: getComputedStyle(e).overflowX, overflowY: getComputedStyle(e).overflowY }; })(),
        }));
        item.beforeOpen = beforeOpen;
        await page.locator("#nav-more").click();
        await page.locator("#nav-more-menu:not([hidden])").waitFor();
        await delay(200);
        item.open = await page.evaluate(() => {
          const nav = document.getElementById("satmaps-primary-nav");
          const menu = document.getElementById("nav-more-menu");
          const navRect = nav.getBoundingClientRect();
          const menuRect = menu.getBoundingClientRect();
          const navStyle = getComputedStyle(nav);
          const rows = Array.from(menu.querySelectorAll(".satmaps-more-item")).map(button => {
            const r = button.getBoundingClientRect();
            const x = Math.max(0, Math.min(innerWidth - 1, r.left + r.width / 2));
            const y = Math.max(0, Math.min(innerHeight - 1, r.top + r.height / 2));
            const target = document.elementFromPoint(x, y);
            const navClipsPoint = x >= navRect.left && x <= navRect.right && y >= navRect.top && y <= navRect.bottom;
            return { label: button.textContent.trim(), screen: button.dataset.screen, rect: r.toJSON(), centerInViewport: r.top >= 0 && r.bottom <= innerHeight, centerInNavScrollport: navClipsPoint, centerHit: !!(target && (target === button || button.contains(target))), hitTarget: target ? (target.id || target.className || target.tagName) : null };
          });
          return {
            nav: { rect: navRect.toJSON(), overflowX: navStyle.overflowX, overflowY: navStyle.overflowY, scrollTop: nav.scrollTop, clientHeight: nav.clientHeight, scrollHeight: nav.scrollHeight },
            menu: { rect: menuRect.toJSON(), display: getComputedStyle(menu).display, position: getComputedStyle(menu).position, zIndex: getComputedStyle(menu).zIndex, hidden: menu.hidden, scrollHeight: menu.scrollHeight, clientHeight: menu.clientHeight },
            owner: menu.parentElement && menu.parentElement.tagName,
            rows,
          };
        });
        const shot = path.join(outputDir, `${width}-${edition}-more-open.png`);
        await page.screenshot({ path: shot }); item.screenshots.push(path.basename(shot));
        await page.setViewportSize({ width: Math.max(900, width - 160), height: 920 });
        await delay(120);
        item.resizedOpen = await page.evaluate(() => {
          const menu = document.getElementById("nav-more-menu");
          const anchor = document.getElementById("nav-more").getBoundingClientRect();
          const r = menu.getBoundingClientRect();
          const rowRects = [...menu.querySelectorAll(".satmaps-more-item")].map(b => b.getBoundingClientRect());
          const rowHits = [...menu.querySelectorAll(".satmaps-more-item")].map(button => { const x = button.getBoundingClientRect(); const hit = document.elementFromPoint(x.left + x.width / 2, x.top + x.height / 2); return !!(hit && (hit === button || button.contains(hit))); });
          return { width: innerWidth, height: innerHeight, menu: r.toJSON(), anchor: anchor.toJSON(), allRowsInViewport: rowRects.every(x => x.left >= 0 && x.right <= innerWidth && x.top >= 0 && x.bottom <= innerHeight), allRowsHit: rowHits.every(Boolean), alignment: Math.abs(r.right - anchor.right) };
        });
        await page.setViewportSize({ width, height: 1000 });
        await delay(120);
        await page.locator('#nav-more-menu [data-screen="flow"]').click();
        await page.waitForFunction(() => localStorage.getItem("satmaps_screen") === "flow" && getComputedStyle(document.getElementById("bubblewrap")).display !== "none");
        item.pointerSelection = await page.evaluate(() => ({
          route: localStorage.getItem("satmaps_screen"),
          hostVisible: getComputedStyle(document.getElementById("bubblewrap")).display !== "none",
          menuHidden: document.getElementById("nav-more-menu").hidden,
        }));
        await page.locator("#nav-more").click();
        await page.locator("#nav-more-menu:not([hidden])").waitFor();
        await page.keyboard.press("End");
        item.keyboardEnd = await page.evaluate(() => ({ active: document.activeElement && document.activeElement.dataset.screen }));
        await page.keyboard.press("Enter");
        await page.waitForFunction(() => localStorage.getItem("satmaps_screen") === "lab" && getComputedStyle(document.getElementById("labwrap")).display !== "none");
        item.keyboardSelection = await page.evaluate(() => ({
          route: localStorage.getItem("satmaps_screen"),
          hostVisible: getComputedStyle(document.getElementById("labwrap")).display !== "none",
          menuHidden: document.getElementById("nav-more-menu").hidden,
        }));
        await page.locator("#nav-more").click();
        await page.locator("#nav-more-menu:not([hidden])").waitFor();
        await page.keyboard.press("Tab");
        item.tabExit = await page.evaluate(() => ({ hidden: document.getElementById("nav-more-menu").hidden, activeIsMenuItem: !!document.activeElement?.closest?.("#nav-more-menu [role=menuitem]") }));
        await page.locator("#nav-more").click();
        await page.locator("#nav-more-menu:not([hidden])").waitFor();
        await page.keyboard.press("Escape");
        item.escape = await page.evaluate(() => ({ hidden: document.getElementById("nav-more-menu").hidden, expanded: document.getElementById("nav-more").getAttribute("aria-expanded"), activeId: document.activeElement && document.activeElement.id }));
        await page.locator("#nav-more").click();
        await page.locator("#nav-more-menu:not([hidden])").waitFor();
        await page.locator("#nav-today").click();
        item.outsideClick = await page.evaluate(() => ({ hidden: document.getElementById("nav-more-menu").hidden, route: localStorage.getItem("satmaps_screen") }));
      } catch (err) {
        item.error = String(err && err.stack || err);
        report.errors.push(`${width}-${edition}: ${String(err)}`);
      } finally {
        item.beforeOpen = item.beforeOpen || undefined;
        report.cases.push(item);
        await context.close();
        fs.writeFileSync(path.join(outputDir, "report.json"), JSON.stringify(report, null, 2));
      }
    }
  }
  for (const legacyValue of ["beginner", "pro"]) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 1000 }, deviceScaleFactor: 1 });
    const page = await context.newPage();
    const item = { legacyValue, pageErrors: [], remoteRequests: [] };
    page.on("pageerror", err => item.pageErrors.push(String(err)));
    page.on("request", req => { if (!req.url().startsWith("file:")) item.remoteRequests.push(req.url()); });
    try {
      await page.goto(pathToFileURL(artifact).href, { waitUntil: "load" });
      await delay(900);
      await page.evaluate(value => { localStorage.setItem("satmaps_mode", value); localStorage.setItem("satmaps_period", "5"); }, legacyValue);
      await page.reload({ waitUntil: "load" });
      await page.waitForFunction(() => typeof STATE !== "undefined" && !!document.querySelector("#today"));
      await delay(900);
      item.afterMigration = await page.evaluate(() => ({
        mode: STATE.mode,
        storedMode: localStorage.getItem("satmaps_mode"),
        screen: localStorage.getItem("satmaps_screen"),
        view: STATE.view,
        period: STATE.period,
        filters: { universe: STATE.universe, sector: STATE.sector, industry: STATE.industry, search: STATE.search, bShowFilter: STATE.bShowFilter, bSectorFilter: STATE.bSectorFilter, bSortFilter: STATE.bSortFilter },
        nonModeStorage: Object.fromEntries(Object.entries(localStorage).filter(([key]) => key !== "satmaps_mode").sort(([a], [b]) => a.localeCompare(b))),
        legacyControls: ["btn-mode-beginner", "btn-mode-pro", "dr-mode"].filter(id => document.getElementById(id)),
        modeClasses: ["mode-beginner", "mode-pro"].filter(name => document.body.classList.contains(name)),
        visibleCardValues: [...document.querySelectorAll("#cards-map-slot .cardhead .cardbody .card-mini-head b, #cards-map-slot .cardhead .cardbody .hudpill")].filter(el => el.getClientRects().length && getComputedStyle(el).display !== "none").length,
      }));
      await page.reload({ waitUntil: "load" });
      await page.waitForFunction(() => typeof STATE !== "undefined");
      await delay(900);
      item.secondColdLoad = await page.evaluate(() => ({ mode: STATE.mode, storedMode: localStorage.getItem("satmaps_mode"), screen: localStorage.getItem("satmaps_screen"), view: STATE.view, period: STATE.period }));
      item.nonModeStorageStable = await page.evaluate(first => {
        const now = Object.fromEntries(Object.entries(localStorage).filter(([key]) => key !== "satmaps_mode").sort(([a], [b]) => a.localeCompare(b)));
        return JSON.stringify(first) === JSON.stringify(now);
      }, item.afterMigration.nonModeStorage);
    } catch (err) {
      item.error = String(err && err.stack || err);
      report.errors.push(`legacy-${legacyValue}: ${String(err)}`);
    } finally {
      report.legacyModeMigration.push(item);
      await context.close();
      fs.writeFileSync(path.join(outputDir, "report.json"), JSON.stringify(report, null, 2));
    }
  }
  report.finishedAt = new Date().toISOString();
  fs.writeFileSync(path.join(outputDir, "report.json"), JSON.stringify(report, null, 2));
  const legacyModeShapes = report.legacyModeMigration.map(c => c.afterMigration && ({ screen: c.afterMigration.screen, view: c.afterMigration.view, period: c.afterMigration.period, filters: c.afterMigration.filters }));
  report.legacyModeParity = legacyModeShapes.length === 2 && JSON.stringify(legacyModeShapes[0]) === JSON.stringify(legacyModeShapes[1]);
  const bad = report.errors.length || report.cases.some(c => c.pageErrors.length || c.remoteRequests.length || !c.open || c.open.owner !== "BODY" || c.open.rows.some(r => !r.centerHit || !r.centerInViewport) || !c.resizedOpen?.allRowsInViewport || !c.resizedOpen?.allRowsHit || c.resizedOpen.alignment > 2 || !c.pointerSelection?.hostVisible || !c.keyboardSelection?.hostVisible || c.tabExit?.hidden !== true || c.tabExit?.activeIsMenuItem || c.escape?.hidden !== true || c.escape?.expanded !== "false" || c.escape?.activeId !== "nav-more" || c.outsideClick?.hidden !== true || c.outsideClick?.route !== "today") || report.legacyModeMigration.some(c => c.error || c.pageErrors.length || c.remoteRequests.length || c.afterMigration?.mode !== "beginner" || c.afterMigration?.storedMode !== "plain" || c.afterMigration?.period !== 5 || c.secondColdLoad?.storedMode !== "plain" || c.afterMigration?.legacyControls.length || c.afterMigration?.modeClasses.length || c.afterMigration?.visibleCardValues < 1 || !c.nonModeStorageStable) || !report.legacyModeParity;
  report.result = bad ? "FAIL" : "PASS";
  report.legacyModeParity = !!report.legacyModeParity;
  fs.writeFileSync(path.join(outputDir, "report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ artifactSha256: sha256, wave, cases: report.cases.length, errors: report.errors, report: path.relative(root, path.join(outputDir, "report.json")) }, null, 2));
  return bad ? 1 : 0;
}
main().then(code => browser.close().then(() => process.exitCode = code)).catch(async err => {
  report.errors.push(String(err && err.stack || err));
  try { fs.writeFileSync(path.join(outputDir, "report.json"), JSON.stringify(report, null, 2)); } catch (_) {}
  console.error(err); if (browser) await browser.close().catch(() => {}); process.exitCode = 1;
});
