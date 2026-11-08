#!/usr/bin/env node
/* Supplemental visual capture for reference states missing from sb_capture.cjs.
 * Uses user-facing controls and browser keyboard input only; no forced CSS,
 * internal render calls, or product-source changes.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const candidates = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => candidates.push(path.join(p, "playwright")));
let playwright;
for (const c of candidates) { try { playwright = require(c); break; } catch (_) {} }
if (!playwright) throw new Error("playwright not found");

const [artifactArg, wave] = process.argv.slice(2);
if (!artifactArg || !wave) {
  console.error("usage: node tools/sb_capture_supplement.cjs <artifact.html> <wave_id>");
  process.exit(2);
}
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(REPO, artifactArg);
const out = path.join(REPO, "views", "audit", wave, "supplement");
const fileUrl = "file:///" + artifact.replace(/\\/g, "/");
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function main() {
  fs.mkdirSync(out, { recursive: true });
  const browser = await playwright.chromium.launch();
  const report = { artifact, wave, states: {}, consoleErrors: [], pageErrors: [], remoteRequests: [] };
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 400)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 400)));
  page.on("request", (r) => {
    const u = r.url();
    if (!u.startsWith("file://") && !u.startsWith("data:") && !u.startsWith("blob:")) report.remoteRequests.push(u.slice(0, 200));
  });
  await page.goto(fileUrl, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => {
    const card = document.querySelector("#cards-map-slot .card, .cards-map-slot .card, #map .card");
    if (!card) return false;
    const r = card.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(card).display !== "none";
  }, { timeout: 45000 });
  await sleep(2500);

  const capture = async (name, ready) => {
    const action = await ready();
    await sleep(1200);
    const file = path.join(out, name + ".png");
    await page.screenshot({ path: file, fullPage: false });
    const facts = await page.evaluate(() => ({
      title: document.title,
      theme: document.documentElement.getAttribute("data-theme"),
      bg: getComputedStyle(document.body).backgroundColor,
      viewport: [innerWidth, innerHeight],
      scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
      dialogOpen: [...document.querySelectorAll("dialog")].filter((d) => d.open).map((d) => d.id),
      themeDrawerOpen: (() => { const d = document.getElementById("theme-drawer"); return !!(d && !d.hidden && d.classList.contains("open") && d.getBoundingClientRect().width > 0); })(),
      commandPaletteOpen: (() => { const d = document.getElementById("cmd-palette"); return !!(d && d.getBoundingClientRect().width > 0 && getComputedStyle(d).display !== "none"); })(),
      settingsOpen: !!(document.getElementById("settings-dialog") && document.getElementById("settings-dialog").open),
      settingsInputs: {
        riskPct: document.getElementById("dr-risk-pct")?.value || null,
        maxExposurePct: document.getElementById("dr-max-exp")?.value || null,
        stateRiskPct: typeof STATE !== "undefined" ? STATE.riskPct : null,
        stateMaxExposurePct: typeof STATE !== "undefined" ? STATE.maxExpPct : null,
        stateMaxOpenRisk: typeof STATE !== "undefined" ? STATE.maxOpenRisk : null,
        riskCapStat: [...document.querySelectorAll("#satmaps-stat-slot .pulse-item")].find((e) => /RISK/i.test(e.innerText))?.innerText.replace(/\s+/g, " ") || null,
      },
    }));
    report.states[name] = { screenshot: path.relative(REPO, file).replace(/\\/g, "/"), action: action || null, facts };
    return report.states[name];
  };

  await capture("theme-drawer", async () => {
    const nav = page.locator("#nav-today");
    if (await nav.count()) await nav.click();
    const flag = page.locator("#cards-map-slot .cardhead .row1, .cardhead .row1").first();
    if (!(await flag.count())) return { ok: false, reason: "visible theme-card flag not found" };
    await flag.click();
    await page.waitForFunction(() => {
      const d = document.getElementById("theme-drawer");
      return !!(d && !d.hidden && d.classList.contains("open") && d.getBoundingClientRect().width > 0);
    }, { timeout: 5000 }).catch(() => {});
    return { ok: await page.evaluate(() => { const d = document.getElementById("theme-drawer"); return !!(d && !d.hidden && d.classList.contains("open")); }) };
  });

  await capture("settings-display", async () => {
    await page.keyboard.press("Escape");
    const button = page.locator("#btn-open-settings");
    if (await button.count()) await button.click();
    await page.waitForFunction(() => !!(document.getElementById("settings-dialog") || {}).open, { timeout: 5000 }).catch(() => {});
    return { ok: await page.evaluate(() => !!(document.getElementById("settings-dialog") || {}).open) };
  });
  await capture("settings-gates", async () => {
    const tab = page.locator('.sm-tab[data-tab="gates"]');
    if (!(await tab.count())) return { ok: false, reason: "settings Gates tab selector not found" };
    await tab.click();
    return { ok: await page.evaluate(() => document.querySelector('.sm-tab[data-tab="gates"]')?.classList.contains("active") && document.getElementById("sm-tab-gates")?.style.display !== "none") };
  });
  await page.keyboard.press("Escape");

  await capture("ctrl-k", async () => {
    await page.keyboard.press("Control+k");
    await page.waitForSelector("#cmd-palette", { timeout: 5000 }).catch(() => {});
    return { ok: await page.evaluate(() => { const d = document.getElementById("cmd-palette"); return !!(d && d.getBoundingClientRect().width > 0); }) };
  });
  await page.keyboard.press("Escape");

  await capture("night-os-preference", async () => {
    const before = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    await page.emulateMedia({ colorScheme: "dark" });
    await sleep(100);
    const after = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    return { ok: true, nightThemeApplied: before !== after, before, after, note: before === after ? "OS dark preference did not switch product theme" : "OS dark preference changed product theme" };
  });
  report.states["night-os-preference"].facts.systemColorScheme = "dark";
  await page.emulateMedia({ colorScheme: "light" });
  // Exercise actual Words / Numbers controls and compare cards, rail, drawer,
  // selected state, and persistence after reload.
  await page.locator("#nav-today").click();
  const snapshotMode = async (name, expectedMode) => {
    await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card .chip").length > 0, { timeout: 15000 });
    await sleep(300);
    const top = await page.evaluate(() => ({
      mode: typeof STATE !== "undefined" ? STATE.mode : null,
      stored: localStorage.getItem("satmaps_mode"),
      active: {
        words: document.getElementById("btn-mode-beginner")?.classList.contains("on"),
        numbers: document.getElementById("btn-mode-pro")?.classList.contains("on"),
      },
      railText: (document.getElementById("today")?.innerText || "").replace(/\s+/g, " ").slice(0, 900),
      chips: [...document.querySelectorAll("#cards-map-slot .chip")].slice(0, 12).map((e) => ({
        text: e.innerText.replace(/\s+/g, " "),
        symbol: e.getAttribute("data-symbol") || e.getAttribute("data-sym"),
        badge: e.querySelector(".badge")?.innerText || null,
        glyphs: [...e.querySelectorAll(".chip-glyph")].map((g) => g.innerText),
      })),
    }));
    const file = path.join(out, `mode-${name}.png`);
    await page.screenshot({ path: file, fullPage: false });
    const chip = page.locator("#cards-map-slot .chip").first();
    if (!(await chip.count())) return { ok: false, top, reason: "no card chip to open drawer" };
    await chip.click();
    await page.waitForFunction(() => {
      const d = document.getElementById("drawer");
      return !!(d && d.classList.contains("open") && d.getBoundingClientRect().width > 0);
    }, { timeout: 5000 }).catch(() => {});
    const drawer = await page.evaluate(() => ({
      open: !!(document.getElementById("drawer")?.classList.contains("open")),
      rs: document.getElementById("d-rs")?.innerText || null,
      title: document.getElementById("d-symbol")?.innerText || null,
      text: (document.getElementById("drawer")?.innerText || "").replace(/\s+/g, " ").slice(0, 500),
    }));
    const drawerFile = path.join(out, `mode-${name}-drawer.png`);
    await page.screenshot({ path: drawerFile, fullPage: false });
    await page.locator("#drawerclose").click().catch(() => {});
    const ok = top.mode === expectedMode && top.stored === expectedMode
      && top.active.words === (expectedMode === "beginner")
      && top.active.numbers === (expectedMode === "pro") && drawer.open;
    return {
      ok, expectedMode, top, drawer,
      screenshot: path.relative(REPO, file).replace(/\\/g, "/"),
      drawerScreenshot: path.relative(REPO, drawerFile).replace(/\\/g, "/"),
    };
  };
  await page.locator("#btn-mode-beginner").click();
  await sleep(500);
  report.states.modeWords = await snapshotMode("words", "beginner");
  await page.locator("#btn-mode-pro").click();
  await sleep(500);
  report.states.modeNumbers = await snapshotMode("numbers", "pro");
  await page.reload({ waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card .chip").length > 0, { timeout: 45000 });
  await sleep(1200);
  report.states.modePersistence = { facts: await page.evaluate(() => ({
    mode: typeof STATE !== "undefined" ? STATE.mode : null,
    stored: localStorage.getItem("satmaps_mode"),
    wordsActive: document.getElementById("btn-mode-beginner")?.classList.contains("on"),
    numbersActive: document.getElementById("btn-mode-pro")?.classList.contains("on"),
  })) };
  report.states.modePersistence.ok = report.states.modePersistence.facts.mode === "pro"
    && report.states.modePersistence.facts.stored === "pro"
    && report.states.modePersistence.facts.numbersActive === true
    && report.states.modePersistence.facts.wordsActive === false;
  await ctx.close();

  fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ out: path.relative(REPO, out), states: Object.keys(report.states), consoleErrors: report.consoleErrors.length, pageErrors: report.pageErrors.length, remoteRequests: report.remoteRequests.length }, null, 2));
  await browser.close();
  const failed = Object.entries(report.states).filter(([, s]) => (s.action && !s.action.ok) || s.ok === false);
  if (failed.length || report.consoleErrors.length || report.pageErrors.length || report.remoteRequests.length) process.exitCode = 1;
}

main().catch((e) => { console.error(e); process.exit(1); });
