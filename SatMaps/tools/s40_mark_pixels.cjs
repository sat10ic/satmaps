"use strict";
// S-40 mark pixel probe: locate the OMAXE comparison lane marks in viewport
// coordinates, save one viewport screenshot, and print the rects + computed
// colours so a pixel sampler can prove every mark actually paints.
// Usage: node tools/s40_mark_pixels.cjs [artifact.html]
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
const shot = path.join(outDir, "_pixel_probe_1600.png");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    await page.goto(pathToFileURL(target).href, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && !!document.querySelector("#today [data-el='T0']"), null, { timeout: 120000 });
    await sleep(1500);
    await page.locator("#today-rail-tab-plans").click();
    await page.waitForFunction(() => document.getElementById("today-rail-tab-plans").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
    await page.locator("#today-rail-panel-plans .p-compare").scrollIntoViewIfNeeded();
    await sleep(400);
    const data = await page.evaluate(() => {
      const lane = [...document.querySelectorAll("#today-rail-panel-plans .p-lane")].find((l) => l.getAttribute("data-lane-state") === "plotted");
      if (!lane) return { error: "no plotted lane" };
      const track = lane.querySelector(".p-lane-track");
      const r = (e) => { const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
      const marks = [...lane.querySelectorAll(".p-lane-mark")].map((m) => ({
        key: m.getAttribute("data-mark"), rect: r(m), bg: getComputedStyle(m).backgroundColor,
        borderLeft: getComputedStyle(m).borderLeftColor, borderLeftWidth: getComputedStyle(m).borderLeftWidth,
      }));
      const zero = lane.querySelector(".p-lane-zero");
      return {
        sym: lane.getAttribute("data-lane-sym"),
        track: r(track), trackBg: getComputedStyle(track).backgroundColor,
        marks, zero: zero ? r(zero) : null,
      };
    });
    await page.screenshot({ path: shot });
    fs.writeFileSync(path.join(outDir, "pixel_probe.json"), JSON.stringify({ artifact: path.basename(target), shot: path.basename(shot), data }, null, 1));
    console.log(JSON.stringify(data, null, 1));
  } finally {
    await browser.close();
  }
})();
