"use strict";
const fs = require("fs");
const path = require("path");
const CAND = [
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  path.join(process.cwd(), "node_modules", "playwright"),
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const FIX = JSON.parse(fs.readFileSync("tools/live_shortlist/fixtures/s63_fixture_docs.json", "utf8"));
const sc = FIX.scenarios.find((s) => s.id === process.argv[3] || "fresh");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  await ctx.addInitScript((arg) => { window.LIVE_SHORTLIST = arg.doc; const fixed = arg.now; Date.now = () => fixed; }, { doc: sc.doc, now: Date.parse(sc.now_iso) });
  const page = await ctx.newPage();
  await page.goto(URLF(process.argv[2]), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
  await page.evaluate(() => { window.openDrawer("OMAXE"); });
  await page.locator("#d-obs-facet").waitFor({ state: "visible", timeout: 30000 });
  await page.waitForTimeout(400);
  const out = await page.evaluate(() => {
    const f = document.getElementById("d-obs-facet");
    const txt = (sel) => { const n = f.querySelector(sel); return n ? n.textContent.replace(/\s+/g, " ").trim() : null; };
    return {
      state: f.getAttribute("data-obs-state"),
      chip: txt(".obsf-chip"),
      ticks: Array.from(f.querySelectorAll(".obsf-gauge .tl")).map((n) => n.textContent.replace(/\s+/g, " ").trim()),
      marker: txt(".obsf-gauge .mk-l"),
      off: txt(".obsf-gauge .off"),
      axisCap: txt(".obsf-body .obsf-cap"),
      covLine: txt(".obsf-cov-n"),
      ribSegs: Array.from(f.querySelectorAll(".obsf-rib > div")).map((n) => n.className + ":" + n.textContent.trim()),
      clocks: Array.from(f.querySelectorAll(".obsf-lg")).map((n) => n.textContent.replace(/\s+/g, " ").trim()),
      events: Array.from(f.querySelectorAll(".obsf-ev .id")).map((n) => n.textContent.replace(/\s+/g, " ").trim()),
      actions: Array.from(f.querySelectorAll(".obsf-btn")).map((n) => n.textContent + (n.disabled ? "(disabled)" : "")),
      width: f.getBoundingClientRect().width,
      overflow: f.scrollWidth - f.clientWidth,
    };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
