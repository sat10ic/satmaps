#!/usr/bin/env node
/* tools/cards_dom_probe.cjs — the cards-view DOM receipt for the hero-map directions.
 *
 * Answers the only question that matters: does the PAINTED output carry the strata
 * and the merit tiers, or only the class names? (Three features today measured as
 * "done" on class names while painting nothing.)
 *
 * Prints the session it proved, read from the payload's own top-level key (R14).
 * Node rules: plain foreground, never piped, never backgrounded.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "views", "build_checkpoints", "CARDS");
const target = process.argv[2] || "market_map_2026-09-25.html";
const file = path.join(ROOT, target);

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const html = fs.readFileSync(file, "utf8");
  const m = html.match(/"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"([0-9-]+)"/);
  const session = m ? m[1] : "UNKNOWN";

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push("pageerror: " + e.message));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push("console: " + msg.text()); });
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(4000);

  const clicked = await page.evaluate(() => {
    const bs = [...document.querySelectorAll("button,[data-view],.tab")];
    const hit = bs.find((b) => /cards/i.test(b.textContent || "") || b.dataset.view === "cards");
    if (hit) { hit.dispatchEvent(new MouseEvent("click", { bubbles: true })); return (hit.textContent || "").trim(); }
    return null;
  });
  await page.waitForTimeout(2500);

  const d = await page.evaluate(() => {
    const chips = [...document.querySelectorAll(".chip")];
    const tiers = {}, reasons = {};
    let strata = 0, ring = 0, money = 0, note = 0, stripColour = 0, spark = 0, sparkBad = 0;
    for (const c of chips) {
      const t = c.dataset.tier || "none";
      tiers[t] = (tiers[t] || 0) + 1;
      if (!reasons[t]) reasons[t] = c.dataset.tierWhy || "";
      const wk = c.querySelector(".chip-strip-week"), mo = c.querySelector(".chip-strip-month");
      if (wk && mo) { strata++; if (wk.style.background && mo.style.background) stripColour++; }
      if (c.querySelector(".chip-rs-ring")) ring++;
      if (c.querySelector(".chip-money")) money++;
      if (c.querySelector(".chip-style-note")) note++;
      const sp = c.querySelector(".chip-spark");
      if (sp) {
        spark++;
        const pts = sp.querySelector("polyline");
        if (!pts || /NaN|Infinity/.test(pts.getAttribute("points") || "")) sparkBad++;
      }
    }
    const legend = document.getElementById("strata-legend");
    const dTile = chips.find((c) => c.dataset.tier === "D");
    const cTile = chips.find((c) => c.dataset.tier === "C");
    return { chips: chips.length, tiers, reasons, strata, stripColour, ring, money, note,
             spark, sparkBad, legend: legend ? legend.textContent.replace(/\s+/g, " ").trim() : null,
             dSample: dTile ? dTile.outerHTML.replace(/\s+/g, " ").slice(0, 300) : null,
             cSample: cTile ? cTile.outerHTML.replace(/\s+/g, " ").slice(0, 240) : null };
  });

  console.log(`# cards_dom_probe · session proved: ${session} · ${target}`);
  console.log(`  clicked: ${clicked}`);
  console.log(`  chips ${d.chips} · strata ${d.strata} (coloured ${d.stripColour}) · rings ${d.ring} · money ${d.money} · style notes ${d.note}`);
  console.log(`  sparklines ${d.spark} (bad points ${d.sparkBad}) · legend: ${d.legend || "MISSING"}`);
  console.log(`  tiers ${JSON.stringify(d.tiers)}`);
  console.log(`  reason C: ${d.reasons.C}`);
  console.log(`  reason D: ${d.reasons.D}`);
  if (d.dSample) console.log(`  D tile: ${d.dSample}`);
  if (d.cSample) console.log(`  C tile: ${d.cSample}`);

  const p = path.join(OUT, `CARDS_${session}.png`);
  await page.screenshot({ path: p });
  console.log(`  [shot] ${p} ${Math.round(fs.statSync(p).size / 1024)} KB`);
  console.log(`  [errors] ${errors.length}`);
  errors.slice(0, 5).forEach((e) => console.log("   ! " + e));
  fs.writeFileSync(path.join(OUT, "CARDS_DOM.json"), JSON.stringify({ session, ...d, errors }, null, 1));
  console.log(`# session proved: ${session} · done`);
  await browser.close();
  process.exit(0);
})().catch((e) => { console.error("CARDS PROBE FAIL: " + e.message); process.exit(2); });
