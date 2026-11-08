"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const FILE = path.resolve(process.argv[2]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 20, { timeout: 90000 });
  await page.waitForTimeout(1200);
  const clicked = await page.evaluate(() => {
    const el = document.querySelector("#cards-map-slot .card .chip, #cards-map-slot .card .card-tile, #cards-map-slot .card [data-symbol]");
    if (!el) return null;
    return { tag: el.tagName, cls: String(el.className), text: (el.textContent || "").trim().slice(0, 40), sym: el.getAttribute("data-symbol") || el.getAttribute("data-sym") || null };
  });
  await page.evaluate(() => {
    const el = document.querySelector("#cards-map-slot .card .chip, #cards-map-slot .card .card-tile, #cards-map-slot .card [data-symbol]");
    if (el) el.click();
  });
  await page.waitForTimeout(1400);
  const after = await page.evaluate(() => {
    const d = document.getElementById("drawer");
    const r = d ? d.getBoundingClientRect() : null;
    const ov = document.querySelector("[data-satmaps-morph]");
    return {
      drawer: d ? { rect: r ? [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] : null, display: getComputedStyle(d).display, open: d.open || d.classList.contains("open") || d.hasAttribute("open") } : null,
      drawerText: d ? (d.innerText || "").trim().slice(0, 140) : null,
      morphOverlay: !!ov,
    };
  });
  console.log(JSON.stringify({ clicked, after }, null, 2));
  await page.screenshot({ path: "views/audit/spec_s13_motion/debug_after_click.png" });
  await browser.close();
})();
