#!/usr/bin/env node
"use strict";

// Real Settings Save -> Night reload -> first primary-tab interaction matrix.
// Each case gets a fresh browser context and performs real UI clicks; no route,
// localStorage, or render state is injected.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const REPO = path.resolve(__dirname, "..");
const artifactArg = process.argv[2];
if (!artifactArg) throw new Error("usage: node tools/sb_primary_route_diagnose.cjs <artifact.html>");
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(REPO, artifactArg);
const hash = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
const candidates = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => candidates.push(path.join(p, "playwright")));
let pw;
for (const candidate of candidates) { try { pw = require(candidate); break; } catch (_) {} }
if (!pw) throw new Error("playwright not found");

const cases = [
  { view: "breadth", screen: "breadth" },
  { view: "map", screen: "market" },
  { view: "radar", screen: "setups" },
  { view: "track", screen: "record" }
];
const delays = [
  { name: "immediate", ms: 0, width: 1600, height: 1000 },
  { name: "settled", ms: 1800, width: 1600, height: 1000 },
  { name: "laptop-immediate", ms: 0, width: 1280, height: 800 }
];
const report = { artifact: path.resolve(artifact), artifactSha256: hash, startedAt: new Date().toISOString(), errors: [], cases: [] };
let browser;
const outDir = path.join(REPO, "views", "audit", "visual_v1_primary_route_matrix_fix4_20261001");
if (fs.existsSync(outDir)) { console.error("refusing to overwrite route matrix evidence: " + outDir); process.exit(2); }
fs.mkdirSync(outDir, { recursive: true });
const stateExpr = () => ({
  edition: document.documentElement.dataset.edition || null,
  storedScreen: localStorage.getItem("satmaps_screen"),
  storedView: localStorage.getItem("satmaps_view"),
  stateView: typeof STATE !== "undefined" ? STATE.view : null,
  router: window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.currentScreen(),
  today: getComputedStyle(document.getElementById("today")).display,
  cardsHero: getComputedStyle(document.getElementById("cards-hero")).display,
  heroLayout: (() => { const e=document.getElementById("today-hero-layout"); return e ? { explore:e.classList.contains("is-explore"), today:e.classList.contains("is-today") } : null; })(),
  primary: [...document.querySelectorAll("#satmaps-primary-nav button[data-view]")].map(b => ({ view: b.dataset.view, connected: b.isConnected, parent: b.parentElement && (b.parentElement.id || b.parentElement.className), guard: b.closest("#satmaps-view-nav")?.dataset.routeGuardWired || null, active: b.getAttribute("aria-current") }))
});

(async () => {
  try {
    browser = await pw.chromium.launch({ headless: true });
    for (const delay of delays) {
      for (const test of cases) {
        const context = await browser.newContext({ viewport: { width: delay.width, height: delay.height } });
        const page = await context.newPage();
        const item = { name: `${delay.width}x${delay.height}-${delay.name}-${test.view}`, viewport: { width: delay.width, height: delay.height }, delayMs: delay.ms, view: test.view, screen: test.screen, errors: [], timeline: [] };
        page.on("pageerror", e => { const msg = e.message; item.errors.push(msg); report.errors.push(`${item.name}: ${msg}`); });
        page.on("console", m => { if (m.type() === "error") { item.errors.push(m.text()); report.errors.push(`${item.name}: ${m.text()}`); } });
        page.on("request", r => { if (!/^(file:|data:|blob:)/.test(r.url())) { const msg = `remote request ${r.url()}`; item.errors.push(msg); report.errors.push(`${item.name}: ${msg}`); } });
        try {
          const url = "file:///" + artifact.replace(/\\/g, "/");
          await page.goto(url, { waitUntil: "load", timeout: 180000 });
          await page.waitForFunction(() => [...document.querySelectorAll("#cards-map-slot .card")].some(e => e.getBoundingClientRect().width > 0), null, { timeout: 180000 });
          await page.locator("#btn-open-settings").click();
          await page.waitForFunction(() => { const d = document.getElementById("settings-dialog"); return d && d.open; }, null, { timeout: 10000 });
          const edition = page.locator("#dr-night-edition");
          if (!(await edition.isChecked())) await edition.check();
          const reload = page.waitForEvent("framenavigated", { timeout: 30000 });
          await page.locator("#dr-save").click();
          await reload;
          item.timeline.push({ stage: "post-night-save-reload", ...(await page.evaluate(stateExpr)) });
          if (delay.ms) {
            await page.waitForFunction(() => typeof STATE !== "undefined", null, { timeout: 30000 });
            await page.waitForTimeout(delay.ms);
          }
          let target = page.locator(`#satmaps-primary-nav button[data-view="${test.view}"]:visible`);
          item.targetSelector = `#satmaps-primary-nav button[data-view="${test.view}"]:visible`;
          item.targetCount = await target.count();
          if (item.targetCount === 0) {
            target = page.locator(`#satmaps-primary-nav [data-screen="${test.screen}"]:visible`);
            item.targetSelector = `#satmaps-primary-nav [data-screen="${test.screen}"]:visible`;
            item.targetCount = await target.count();
          }
          if (item.targetCount === 0) {
            const more = page.locator("#nav-more");
            if (await more.isVisible()) {
              await more.click();
              target = page.locator(`#nav-more-menu [data-screen="${test.screen}"]:visible`);
              item.targetSelector = `#nav-more-menu [data-screen="${test.screen}"]:visible`;
              item.targetCount = await target.count();
            }
          }
          if (item.targetCount !== 1) throw new Error(`expected one visible user control for ${test.screen}/${test.view}, found ${item.targetCount} via ${item.targetSelector}`);
          await target.click({ timeout: 10000 });
          item.timeline.push({ stage: "immediately-after-click", ...(await page.evaluate(stateExpr)) });
          await page.waitForFunction(() => typeof STATE !== "undefined", null, { timeout: 30000 });
          await page.waitForTimeout(250);
          const settled = await page.evaluate(({ screen, view }) => {
            const spec = window.SATMAPS_EXPLORE.SCREENS[screen];
            const node = document.getElementById(spec.host);
            const rect = node ? node.getBoundingClientRect() : null;
            const layout = document.getElementById("today-hero-layout");
            const cardsHeroDisplay = getComputedStyle(document.getElementById("cards-hero")).display;
            const readyCount = screen === "breadth" ? (node ? node.querySelectorAll(".bc-blocks .bc-block").length : 0)
              : (node ? node.children.length : 0);
            return {
              hostId: spec.host,
              ...(typeof STATE !== "undefined" ? { stateView: STATE.view } : {}),
              storedScreen: localStorage.getItem("satmaps_screen"),
              storedView: localStorage.getItem("satmaps_view"),
              router: window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.currentScreen(),
              hostDisplay: node ? getComputedStyle(node).display : null,
              hostRect: rect ? { top: rect.top, bottom: rect.bottom, left: rect.left, right: rect.right, width: rect.width, height: rect.height } : null,
              targetInViewport: !!(rect && rect.width > 0 && rect.height > 0 && rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth),
              layoutExplore: !!(layout && layout.classList.contains("is-explore")),
              layoutToday: !!(layout && layout.classList.contains("is-today")),
              cardsHero: cardsHeroDisplay,
              hostChildCount: node ? node.children.length : 0,
              todayDisplay: getComputedStyle(document.getElementById("today")).display,
              readyCount,
              expectedScreen: screen,
              expectedView: view
            };
          }, test);
          item.timeline.push({ stage: "settled-250ms", ...settled });
          item.routePass = settled.storedScreen === test.screen && settled.storedView === test.view && settled.router === test.screen && settled.stateView === test.view && settled.hostDisplay !== "none" && settled.hostRect && settled.hostRect.width > 0 && settled.hostRect.height > 0 && settled.targetInViewport && settled.layoutExplore && !settled.layoutToday && (test.screen === "market" ? settled.cardsHero !== "none" : settled.cardsHero === "none") && settled.todayDisplay === "none" && settled.readyCount > 0 && item.errors.length === 0;
          await page.screenshot({ path: path.join(outDir, `${item.name}-after-click.png`), fullPage: false });
          if (!item.routePass) report.errors.push(`${item.name}: routed first-viewport shell/host assertion failed`);
          await page.reload({ waitUntil: "load", timeout: 180000 });
          await page.waitForFunction(() => typeof STATE !== "undefined", null, { timeout: 30000 });
          await page.waitForTimeout(400);
          const reloadState = await page.evaluate(({ screen, view }) => {
              const spec = window.SATMAPS_EXPLORE.SCREENS[screen];
              const node = document.getElementById(spec.host);
              const rect = node ? node.getBoundingClientRect() : null;
              const layout = document.getElementById("today-hero-layout");
              return {
                edition: document.documentElement.dataset.edition,
                storedScreen: localStorage.getItem("satmaps_screen"),
                storedView: localStorage.getItem("satmaps_view"),
                router: window.SATMAPS_EXPLORE.currentScreen(),
                stateView: STATE.view,
                hostId: spec.host,
                hostDisplay: node ? getComputedStyle(node).display : null,
                hostRect: rect ? { top: rect.top, bottom: rect.bottom, left: rect.left, right: rect.right, width: rect.width, height: rect.height } : null,
                targetInViewport: !!(rect && rect.width > 0 && rect.height > 0 && rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth),
                layoutExplore: !!(layout && layout.classList.contains("is-explore")),
                layoutToday: !!(layout && layout.classList.contains("is-today")),
                cardsHero: getComputedStyle(document.getElementById("cards-hero")).display,
                todayDisplay: getComputedStyle(document.getElementById("today")).display,
                expectedScreen: screen,
                expectedView: view
              };
            }, test);
          item.timeline.push({ stage: "after-route-reload-settled", ...reloadState });
          await page.screenshot({ path: path.join(outDir, `${item.name}-after-reload.png`), fullPage: false });
          item.reloadPass = reloadState.storedScreen === test.screen && reloadState.storedView === test.view && reloadState.router === test.screen && reloadState.stateView === test.view && reloadState.hostDisplay !== "none" && reloadState.hostRect && reloadState.hostRect.width > 0 && reloadState.hostRect.height > 0 && reloadState.targetInViewport && reloadState.layoutExplore && !reloadState.layoutToday && (test.screen === "market" ? reloadState.cardsHero !== "none" : reloadState.cardsHero === "none") && reloadState.todayDisplay === "none";
          item.pass = item.routePass && item.reloadPass;
          if (!item.reloadPass) report.errors.push(`${item.name}: route persistence/layout after reload failed`);
        } catch (e) {
          item.pass = false;
          item.failure = e.stack || String(e);
          report.errors.push(`${item.name}: ${e.message || e}`);
        } finally {
          await context.close().catch(() => {});
          report.cases.push(item);
        }
      }
    }
  } catch (e) { report.errors.push(e.stack || String(e)); }
  finally {
    if (browser) await browser.close().catch(() => {});
    report.finishedAt = new Date().toISOString();
    const out = path.join(outDir, "report.json");
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, JSON.stringify(report, null, 2));
    console.log(JSON.stringify({ artifactSha256: hash, passed: report.cases.filter(c => c.pass).length, total: report.cases.length, errors: report.errors, report: path.relative(REPO, out).replace(/\\/g, "/") }, null, 2));
    process.exitCode = report.errors.length ? 1 : 0;
  }
})();
