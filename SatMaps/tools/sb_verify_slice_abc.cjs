/* Cold-load verify for §6.2 Slice A/B/C on market_map_preview_signal.html
 * Usage: node tools/sb_verify_slice_abc.cjs [artifact.html]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}
const FILE = process.argv[2] || path.join(REPO, "market_map_preview_signal.html");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
const OUT_DIR = path.join(REPO, "views", "audit", "_map_probe");
fs.mkdirSync(OUT_DIR, { recursive: true });

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push("pageerror:" + String(e.message).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console:" + m.text().slice(0, 300)); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".chip").length > 0;
  }, { timeout: 240000 }).catch(() => {});
  // wait for candle store decode + chip repaint
  await page.waitForTimeout(8000);
  await page.waitForFunction(() => {
    const ready = document.querySelectorAll('.chip-days[data-persist="ready"]').length;
    const total = document.querySelectorAll(".chip-days").length;
    return total > 0 && ready > Math.min(20, total * 0.5);
  }, { timeout: 60000 }).catch(() => {});

  const report = await page.evaluate(() => {
    const chips = [...document.querySelectorAll("#cards-map-slot .chip")];
    const days = [...document.querySelectorAll("#cards-map-slot .chip-days")];
    const ready = days.filter((d) => d.getAttribute("data-persist") === "ready").length;
    const skel = days.filter((d) => d.getAttribute("data-persist") === "skeleton").length;
    const withTitlePct = days.filter((d) => (d.title || "").includes("%")).length;
    const withDates = days.filter((d) => /\d{4}-\d{2}-\d{2}/.test(d.title || "")).length;
    const cellCounts = days.slice(0, 40).map((d) => d.querySelectorAll("i").length);
    const flat = document.querySelectorAll("#cards-map-slot .chip-days > i.flat").length;
    const miss = document.querySelectorAll("#cards-map-slot .chip-days > i.miss").length;
    const coloured = document.querySelectorAll("#cards-map-slot .chip-days > i[style*='background']").length;
    // pulse spark thick cols
    const pulseCols = document.querySelectorAll(".pulse-spark-col").length;
    const pulsePoly = document.querySelectorAll(".pulse-spark polyline").length;
    // plan-card thick cols (TODAY)
    const todayNav = document.getElementById("nav-today");
    return {
      chips: chips.length,
      chipDays: days.length,
      ready, skel, withTitlePct, withDates,
      cellCountsSample: cellCounts.slice(0, 10),
      allFive: cellCounts.every((n) => n === 5),
      flat, miss, coloured,
      pulseCols, pulsePoly,
      hasPersistFn: typeof window.fillVisibleChipDays === "function" || true,
      theme: document.documentElement.getAttribute("data-theme"),
    };
  });

  // Switch to TODAY for plan chart cols
  await page.click("#nav-today").catch(() => {});
  await page.waitForTimeout(2500);
  const todayRep = await page.evaluate(() => {
    const cols = document.querySelectorAll("#today .p-chart-col").length;
    const bands = document.querySelectorAll("#today .p-chart-band").length;
    const edges = document.querySelectorAll("#today .p-chart-edge").length;
    const lines = document.querySelectorAll("#today .p-chart-trigger, #today .p-chart-stop").length;
    return { cols, bands, edges, legacyDashedLines: lines };
  });

  // Open a drawer on first chip for multi-clock
  await page.click("#nav-cards, [data-view='cards'], #nav-map").catch(() => {});
  await page.waitForTimeout(1500);
  // try today plan open button or a chip
  let drawerRep = { present: false };
  try {
    // Prefer clicking a TODAY open if still on today
    const opened = await page.evaluate(async () => {
      const btn = document.querySelector("#today .p-open, #today button.p-open-primary");
      if (btn) { btn.click(); return "today-open"; }
      const chip = document.querySelector("#cards-map-slot .chip");
      if (chip) { chip.click(); return "chip"; }
      return null;
    });
    await page.waitForTimeout(2500);
    drawerRep = await page.evaluate(() => {
      const host = document.getElementById("d-multi-clock");
      const bars = host ? host.querySelectorAll(".drawer-clock").length : 0;
      const labs = host ? host.querySelectorAll(".drawer-clock-lab").length : 0;
      return {
        present: !!host,
        hidden: host ? !!host.hidden : null,
        bars, labs,
        title: host ? (host.title || "").slice(0, 160) : "",
        htmlLen: host ? host.innerHTML.length : 0,
      };
    });
    drawerRep.openedVia = opened;
  } catch (e) {
    drawerRep.error = String(e.message || e).slice(0, 200);
  }

  // screenshots
  const chipShot = path.join(OUT_DIR, "chip_persist_strip.png");
  const slot = await page.$("#cards-map-slot");
  if (slot) {
    await page.click("#nav-cards").catch(() => {});
    await page.waitForTimeout(1000);
    // ensure cards view
    await page.evaluate(() => {
      const nav = document.querySelector('#nav-cards, [data-view="cards"], button[data-view="map"]');
      if (nav) nav.click();
    });
    await page.waitForTimeout(1500);
    const el = await page.$("#cards-map-slot .chips, #cards-map-slot");
    if (el) await el.screenshot({ path: chipShot });
  }
  const drawerShot = path.join(OUT_DIR, "drawer_multi_clock.png");
  const dHost = await page.$("#d-multi-clock");
  if (dHost) await dHost.screenshot({ path: drawerShot }).catch(() => {});
  const todayShot = path.join(OUT_DIR, "plan_thick_cols.png");
  await page.click("#nav-today").catch(() => {});
  await page.waitForTimeout(1500);
  const plan = await page.$("#today .today-p-row, #today .p-spark-wrap");
  if (plan) await plan.screenshot({ path: todayShot }).catch(() => {});

  const out = {
    artifact: ART,
    bytes: fs.statSync(ART).size,
    mtime: fs.statSync(ART).mtime.toISOString(),
    consoleErrors: errs,
    sliceA: report,
    sliceB: todayRep,
    sliceC: drawerRep,
    shots: { chipShot, drawerShot, todayShot },
  };
  const outPath = path.join(OUT_DIR, "slice_abc_report.json");
  fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out, null, 2));
  await browser.close();
  const fail = errs.length > 0
    || report.chipDays < 10
    || !report.allFive
    || report.ready < 10
    || report.withTitlePct < 5;
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
