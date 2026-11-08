"use strict";
/* One-off S-68 layout probe: check the draft header overlap + catalogue clipping
   mechanically (vision reads are unreliable; the DOM is authoritative). */
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node_modules/playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const artifact = process.argv[2];
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s68_surface_docs.json"), "utf8"));

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
  await page.evaluate((docs) => {
    window.SATMapsAssistant.setService({
      label: docs.label,
      resolve: (req) => JSON.parse(JSON.stringify(docs.docs[req.task] || docs.docs["off"])),
      progressText: () => null,
    });
  }, { label: FIX.label, docs: FIX.docs });
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("screener"));
  await page.waitForFunction(() => document.getElementById("sd-draft"), null, { timeout: 60000 });
  await page.locator("#sd-draft-btn").click();
  await page.waitForTimeout(500);
  const probe = await page.evaluate(() => {
    const rect = (el) => { const r = el.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
    const overlap = (a, b) => !(a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y);
    const k = document.querySelector("#sd-draft .sd-k");
    const u = document.querySelector("#sd-draft .sd-unrev");
    const treehead = document.querySelector("#sd-draft .sd-treehead");
    const chips = Array.from(document.querySelectorAll("#sd-draft .sd-cat-chips .sd-fldchip"));
    const clipped = chips.filter((c) => c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1).length;
    const cat = document.querySelector("#sd-draft .sd-cat");
    const draft = document.getElementById("sd-draft");
    return {
      k: rect(k), unrev: rect(u), kUnrevOverlap: overlap(rect(k), rect(u)),
      treehead: rect(treehead), treeheadWrap: treehead.getBoundingClientRect().height,
      chips: chips.length, clippedChips: clipped,
      catRect: rect(cat), draftH: Math.round(draft.getBoundingClientRect().height),
      draftOverflow: draft.scrollWidth <= draft.clientWidth + 1,
      opChips: chips.slice(-5).map((c) => ({ t: c.textContent, h: Math.round(c.getBoundingClientRect().height) })),
    };
  });
  console.log(JSON.stringify(probe, null, 1));
  await browser.close();
})();
