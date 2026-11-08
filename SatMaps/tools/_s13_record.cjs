/* S-13 short recording: chip->drawer morph + window FLIP re-rank + nav wipe (read-only).
 * CLI: node tools/_s13_record.cjs <artifact.html> <outdir> */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const FILE = path.resolve(process.argv[2]);
const OUT = path.resolve(REPO, process.argv[3]);
fs.mkdirSync(OUT, { recursive: true });
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, recordVideo: { dir: OUT, size: { width: 1600, height: 1000 } } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 20, { timeout: 90000 });
  await page.waitForTimeout(1200);
  const report = {};
  // v2 (2026-09-29): a cold load opens in Words mode, where a chip click opens the
  // S3 story step instead of the drawer (measured — tools/_s13_chipdebug.cjs: drawer
  // left at x=1620, closed). Switch to Numbers first so the click takes the real path.
  report.modeSwitch = await page.evaluate(() => {
    const pro = document.getElementById("btn-mode-pro");
    if (pro && !pro.classList.contains("on")) { pro.click(); return "clicked Numbers"; }
    return pro ? "already Numbers" : "no toggle";
  });
  await page.waitForTimeout(700);
  // ACT 1: chip -> drawer morph (real chip click; fall back to the same code path explicitly)
  report.morph = await page.evaluate(() => {
    const chip = document.querySelector("#cards-map-slot .card .chip, #cards-map-slot .card .card-tile, #cards-map-slot .card [data-symbol]");
    if (chip) { chip.click(); return "chip click"; }
    return "no chip";
  });
  await page.waitForTimeout(1700);
  report.drawerOpen = await page.evaluate(() => {
    const d = document.getElementById("drawer");
    const r = d ? d.getBoundingClientRect() : null;
    const M = window.SatMapsMotion;
    const tr = M && M.lastTrace ? M.lastTrace("card-drawer") : null;
    return {
      open: !!(d && d.classList.contains("open")),
      onScreen: !!(r && r.left >= 0 && r.left < window.innerWidth && r.width > 50),
      rect: r ? [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] : null,
      morphKind: tr ? tr.kind : null,
      sym: (document.getElementById("d-symbol") || {}).textContent || null,
    };
  });
  await page.screenshot({ path: path.join(OUT, "act1_drawer.png") });
  await page.evaluate(() => { const c = document.getElementById("drawerclose"); if (c) c.click(); });
  await page.waitForTimeout(900);
  // ACT 2: window FLIP re-rank
  report.rankClick = await page.evaluate(() => {
    const b = [...document.querySelectorAll("button")].find((x) => x.textContent.trim() === "5D");
    if (b) { b.click(); return "clicked 5D"; }
    return "no 5D";
  });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(OUT, "act2_rerank.png") });
  // ACT 3: nav wipe to BREADTH
  report.navClick = await page.evaluate(() => {
    const b = [...document.querySelectorAll("#satmaps-primary-nav button, .satmaps-primary-nav button")].find((x) => (x.textContent || "").trim().toUpperCase() === "BREADTH");
    if (b) { b.click(); return "clicked BREADTH"; }
    return "no nav";
  });
  await page.waitForTimeout(1600);
  await page.screenshot({ path: path.join(OUT, "act3_breadth.png") });
  report.errs = errs;
  const vid = page.video();
  await ctx.close();
  if (vid) {
    const p = await vid.path();
    const dest = path.join(OUT, "motion_recording.webm");
    try { fs.copyFileSync(p, dest); report.video = "motion_recording.webm"; } catch (e) { report.video = "copy failed: " + e.message; }
  }
  fs.writeFileSync(path.join(OUT, "record_report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  await browser.close();
})();
