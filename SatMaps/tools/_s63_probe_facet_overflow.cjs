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
const sc = FIX.scenarios.find((s) => s.id === (process.argv[3] || "fresh"));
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
    const fr = f.getBoundingClientRect();
    const offenders = [];
    f.querySelectorAll("*").forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.right > fr.right + 1 || r.left < fr.left - 1) {
        offenders.push({
          sel: (el.id ? "#" + el.id : el.tagName.toLowerCase() + "." + String(el.className).split(/\s+/).slice(0, 2).join(".")),
          left: Math.round(r.left - fr.left), right: Math.round(r.right - fr.right), w: Math.round(r.width),
          text: (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 50),
        });
      }
    });
    return { facetRect: { left: Math.round(fr.left), right: Math.round(fr.right), w: Math.round(fr.width) },
      scrollW: f.scrollWidth, clientW: f.clientWidth, offenders: offenders.slice(0, 14) };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
