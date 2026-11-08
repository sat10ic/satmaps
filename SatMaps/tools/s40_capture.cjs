"use strict";
// S-40 true-viewport capture of the staged artifact: the TODAY rail with the
// existing Moves strip, the existing Plans rows, and the new scoped Plan
// comparison block. 1600x1000 and 1280x800, viewport screenshots only (never
// fullPage), the rail scrolled to the block through the page's own container.
//
// Usage: node tools/s40_capture.cjs [artifact.html]
// Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const target = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(root, "views", "staging", "s40_plans_compare_20261004_hermes_sub01.html");
const outDir = path.join(root, "views", "audit", "s40");
fs.mkdirSync(outDir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({ headless: true });
  const report = { artifact: path.basename(target), shots: [], errors: [] };
  try {
    for (const vp of [{ w: 1600, h: 1000, tag: "1600" }, { w: 1280, h: 800, tag: "1280" }]) {
      const context = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
      const page = await context.newPage();
      page.on("pageerror", (e) => report.errors.push(String(e.message).slice(0, 300)));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(m.text().slice(0, 300)); });
      await page.goto(pathToFileURL(target).href, { waitUntil: "load", timeout: 180000 });
      await page.waitForFunction(
        () => typeof DATA !== "undefined" && Array.isArray(DATA.rows) && !!document.querySelector("#today [data-el='T0']"),
        null, { timeout: 120000 });
      await sleep(1800);

      // p0 — cold TODAY, Moves active (the five Moves entries in view)
      const shot0 = "s40-today-moves-" + vp.tag + "-p0.png";
      await page.locator("#today-rail .today-move-plan-tabs").scrollIntoViewIfNeeded();
      await sleep(250);
      await page.screenshot({ path: path.join(outDir, shot0) });
      report.shots.push(shot0);

      // p1 — Plans rows (the existing plan cards, withheld + live)
      await page.locator("#today-rail-tab-plans").click();
      await page.waitForFunction(() => document.getElementById("today-rail-tab-plans").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
      await sleep(400);
      await page.locator("#today-rail-panel-plans .today-p-row").first().scrollIntoViewIfNeeded();
      await sleep(250);
      const shot1 = "s40-today-plans-" + vp.tag + "-p1.png";
      await page.screenshot({ path: path.join(outDir, shot1) });
      report.shots.push(shot1);

      // p2 — the scoped Plan comparison block (axis + lanes) fully in view
      await page.locator("#today-rail-panel-plans .p-compare").scrollIntoViewIfNeeded();
      await sleep(300);
      const shot2 = "s40-plan-compare-" + vp.tag + "-p2.png";
      await page.screenshot({ path: path.join(outDir, shot2) });
      report.shots.push(shot2);

      // geometry evidence: block + lane rects at this viewport
      const geo = await page.evaluate(() => {
        const section = document.querySelector("#today-rail-panel-plans .p-compare");
        const rail = document.querySelector(".today-rail");
        const r = section.getBoundingClientRect();
        const lanes = [...section.querySelectorAll(".p-lane")].map((l) => {
          const lr = l.getBoundingClientRect();
          return { sym: l.getAttribute("data-lane-sym"), state: l.getAttribute("data-lane-state"), w: lr.width, h: lr.height };
        });
        return { section: { x: r.x, y: r.y, w: r.width, h: r.height }, railScrollTop: rail.scrollTop, lanes };
      });
      report["geometry_" + vp.tag] = geo;
      await context.close();
    }
  } catch (err) {
    report.errors.push("fatal: " + String(err && err.stack || err).slice(0, 600));
    console.error(err);
  } finally {
    fs.writeFileSync(path.join(outDir, "capture_report.json"), JSON.stringify(report, null, 1));
    await browser.close();
  }
  console.log(JSON.stringify({ artifact: report.artifact, shots: report.shots, errors: report.errors, report: "views/audit/s40/capture_report.json" }, null, 1));
  process.exitCode = report.errors.length ? 1 : 0;
})();
