"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
function loadPlaywright() {
  const cands = [
    path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
    path.join(REPO, "node_modules", "playwright"),
    "playwright",
  ];
  for (const c of cands) { try { return require(c); } catch (_) {} }
  throw new Error("no playwright");
}
(async () => {
  const ART = path.join(REPO, "market_map_preview_signal.html");
  const OUT = path.join(REPO, "views", "audit", "_map_probe");
  fs.mkdirSync(OUT, { recursive: true });
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .chip").length > 0, { timeout: 240000 });
  await page.waitForTimeout(6000);
  // Force Cards / Explore theme cards surface that hosts .cards-map-slot chips
  await page.evaluate(() => {
    // signal theme uses Cards view: try several nav hooks
    const tryClick = (sel) => { const el = document.querySelector(sel); if (el) { el.click(); return true; } return false; };
    tryClick("#nav-cards") || tryClick('[data-view="cards"]') || tryClick("#nav-today");
    // ensure cards-map-slot visible
    const slot = document.getElementById("cards-map-slot");
    if (slot) slot.scrollIntoView();
  });
  await page.waitForTimeout(2000);
  // Expand first few cards
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const cards = [...document.querySelectorAll("#cards-map-slot .card")].slice(0, 8);
    for (const card of cards) {
      const btn = [...card.querySelectorAll("button, .chip-more, .more, [data-more]")]
        .find((b) => /show all|more|expand|\+\d/i.test(b.textContent || ""));
      if (btn) try { btn.click(); } catch (_) {}
      await sleep(20);
    }
  });
  await page.waitForTimeout(1500);
  const info = await page.evaluate(() => {
    const chips = document.querySelectorAll("#cards-map-slot .chip");
    const days = document.querySelectorAll("#cards-map-slot .chip-days");
    const ready = document.querySelectorAll('#cards-map-slot .chip-days[data-persist="ready"]').length;
    const sample = [...days].slice(0, 3).map((d) => ({
      cells: d.querySelectorAll("i").length,
      title: (d.title || "").slice(0, 120),
      persist: d.getAttribute("data-persist"),
      html: d.innerHTML.slice(0, 200),
    }));
    // which view is active
    const view = (window.STATE && STATE.view) || document.body.dataset.view || "";
    const slotDisplay = (() => {
      const s = document.getElementById("cards-map-slot");
      if (!s) return null;
      const cs = getComputedStyle(s);
      return { display: cs.display, visibility: cs.visibility, h: s.getBoundingClientRect().height, childChips: chips.length };
    })();
    return { chips: chips.length, days: days.length, ready, sample, view, slotDisplay, theme: document.documentElement.getAttribute("data-theme") };
  });
  console.log(JSON.stringify(info, null, 2));
  // screenshot a cluster of chips
  const cluster = await page.$("#cards-map-slot .chips") || await page.$("#cards-map-slot .card .chips") || await page.$("#cards-map-slot .card");
  const shot = path.join(OUT, "chip_persist_strip.png");
  if (cluster) {
    await cluster.screenshot({ path: shot });
    console.log("shot", shot, fs.statSync(shot).size);
  } else {
    // fallback: clip first chip bounding boxes
    const box = await page.evaluate(() => {
      const chip = document.querySelector("#cards-map-slot .chip");
      if (!chip) return null;
      const r = chip.getBoundingClientRect();
      // expand to a 4x3 grid area
      return { x: Math.max(0, r.x - 8), y: Math.max(0, r.y - 8), width: Math.min(520, window.innerWidth - r.x), height: Math.min(280, window.innerHeight - r.y) };
    });
    if (box) await page.screenshot({ path: shot, clip: box });
    console.log("fallback shot", box, fs.existsSync(shot) ? fs.statSync(shot).size : 0);
  }
  // also shot pulse spark
  const pulse = await page.$("#pulse-above50, .pulse-item#pulse-above50");
  if (pulse) await pulse.screenshot({ path: path.join(OUT, "pulse_thick_cols.png") });
  // plan thick on today
  await page.click("#nav-today").catch(() => {});
  await page.waitForTimeout(2000);
  const spark = await page.$("#today .p-spark-wrap");
  if (spark) await spark.screenshot({ path: path.join(OUT, "plan_thick_cols.png") });
  console.log("errs", errs);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(2); });
