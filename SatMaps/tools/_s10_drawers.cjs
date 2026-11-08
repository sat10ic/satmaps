/* S-10 Checkpoint A pack: stock drawer + theme drawer cold-load shots. Read-only.
 * CLI: node tools/_s10_drawers.cjs <artifact.html> <outdir>
 * Layered fallbacks: openDrawerMorph -> openDrawerFromRect -> element click. */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const argv = process.argv.slice(2);
const FILE = path.resolve(argv[0]);
const OUT = path.resolve(REPO, argv[1]);
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = []; const pageErrs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => pageErrs.push(String(e.message).slice(0, 300)));
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.getElementById("today"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(2500);

  const out = { artifact: FILE, consoleErrors: [], pageErrors: [], shots: {} };

  // ── stock drawer ────────────────────────────────────────────────────────
  const sym = await page.evaluate(() => {
    const s = document.querySelector("#today .disc-row .disc-sym") ||
      document.querySelector("#today [data-symbol], #cards-map-slot .card [data-symbol]");
    return (s && (s.textContent || "").trim()) || "KABRAEXTRU";
  });
  const attempts = [];
  const isOpen = () => page.evaluate(() => {
    const d = document.getElementById("drawer");
    if (!d) return false;
    const r = d.getBoundingClientRect(); const s = getComputedStyle(d);
    return r.width > 50 && s.display !== "none" && s.visibility !== "hidden";
  });
  if (!(await isOpen())) {
    attempts.push(await page.evaluate((sym) => {
      try { if (typeof window.openDrawerMorph === "function") { const el = document.querySelector("#today .disc-row") || document.querySelector("#today [data-symbol]"); window.openDrawerMorph(el || null, sym); return "openDrawerMorph"; } } catch (e) { return "morph err:" + e.message; }
      return "no morph";
    }, sym));
    await page.waitForTimeout(900);
  }
  if (!(await isOpen())) {
    attempts.push(await page.evaluate((sym) => {
      try { if (typeof window.openDrawerFromRect === "function") { const el = document.querySelector("#today .disc-row") || document.querySelector("#today [data-symbol]"); window.openDrawerFromRect((el || document.body).getBoundingClientRect(), sym); return "openDrawerFromRect"; } } catch (e) { return "rect err:" + e.message; }
      return "no rect";
    }, sym));
    await page.waitForTimeout(900);
  }
  if (!(await isOpen())) {
    attempts.push(await page.evaluate(() => {
      const el = document.querySelector("#today .disc-row .disc-sym") || document.querySelector("#today .disc-row");
      if (el) { el.click(); return "clicked strip row"; }
      return "nothing to click";
    }));
    await page.waitForTimeout(900);
  }
  const drawerOpen = await isOpen();
  const drawerSym = await page.evaluate(() => {
    const h = document.querySelector("#drawer-symbol, #drawer .sym, #drawer [data-symbol]");
    return h ? (h.textContent || "").trim() : null;
  });
  out.stockDrawer = { sym, attempts, drawerOpen, drawerSym };
  await page.screenshot({ path: path.join(OUT, "10_stock_drawer.png") });
  out.shots.stockDrawer = "10_stock_drawer.png";
  await page.evaluate(() => { const c = document.getElementById("drawerclose"); if (c) c.click(); });
  await page.waitForTimeout(700);

  // ── theme drawer ────────────────────────────────────────────────────────
  const themeName = await page.evaluate(() => {
    const cands = [...document.querySelectorAll("#today [data-theme-name], #today .rail-theme, #today .disc-row[data-theme], #today [data-theme]")];
    for (const c of cands) { const t = (c.getAttribute("data-theme-name") || c.getAttribute("data-theme") || "").trim(); if (t && t !== "signal" && t !== "dark" && t !== "light") return t; }
    try { const th = (window.DATA && (DATA.themes || DATA.industryThemes)) || []; if (th.length) return th[0].name; } catch (_) {}
    return null;
  });
  const themeAttempt = await page.evaluate((n) => {
    try { if (typeof window.openThemeDrawer === "function" && n) { window.openThemeDrawer(n); return "openThemeDrawer:" + n; } return "none"; } catch (e) { return "error:" + e.message; }
  }, themeName);
  await page.waitForTimeout(1500);
  const themeOpen = await page.evaluate(() => {
    const d = document.getElementById("theme-drawer");
    if (!d) return false;
    const r = d.getBoundingClientRect(); const s = getComputedStyle(d);
    return r.width > 50 && s.display !== "none" && s.visibility !== "hidden";
  });
  out.themeDrawer = { themeName, themeAttempt, themeOpen };
  await page.screenshot({ path: path.join(OUT, "11_theme_drawer.png") });
  out.shots.themeDrawer = "11_theme_drawer.png";

  out.consoleErrors = errs; out.pageErrors = pageErrs;
  fs.writeFileSync(path.join(OUT, "drawers_report.json"), JSON.stringify(out, null, 2));
  console.log(JSON.stringify({ drawerOpen, drawerSym, themeOpen, themeName, themeAttempt, errs: errs.length, pageErrs: pageErrs.length }, null, 2));
  await browser.close();
  process.exit(drawerOpen && themeOpen ? 0 : 1);
})();
