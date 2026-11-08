#!/usr/bin/env node
/* tools/why_no_cards.cjs — WHY does the cards view paint 0 chips on a fresh load?
 *
 * The landing_probe reports STATE.view = "classic" (correct, the owner's fix landed)
 * yet chips painted = 0. The cards DOM probe paints 945 chips only after it CLICKS
 * the "classic cards" button. So the default is right and the RENDER never happens.
 *
 * This prints, in order: what render() saw, which early-return branch it took, and
 * whether the card tree exists in the DOM at all. No guessing - it reads the page.
 *
 * Run: node tools/why_no_cards.cjs [artifact]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const ROOT = path.resolve(__dirname, "..");
const file = path.join(ROOT, process.argv[2] || "market_map_2026-09-25.html");

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  page.on("console", (msg) => { if (msg.type() === "error") errs.push(msg.text()); });
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(5000);

  const d = await page.evaluate(() => {
    const out = {};
    let S = null;
    try { S = (typeof STATE !== "undefined") ? STATE : null; } catch (e) {}
    out.statePresent = !!S;
    if (S) {
      out.view = S.view;
      out.mode = S.mode;
      out.period = S.period;
      out.beginnerStep = S.beginnerStep;
    }
    // what is in #map (the container render() writes into)?
    const map = document.getElementById("map");
    out.mapExists = !!map;
    if (map) {
      out.mapChildren = map.children.length;
      out.mapFirstChildClass = map.children[0] ? map.children[0].className : null;
      out.mapDisplay = getComputedStyle(map).display;
      const r = map.getBoundingClientRect();
      out.mapBox = Math.round(r.width) + "x" + Math.round(r.height);
    }
    out.chips = document.querySelectorAll(".chip").length;
    out.sectors = document.querySelectorAll(".sector").length;
    out.cards = document.querySelectorAll("#map .card").length;
    out.heatmapMounted = !!document.querySelector(".hm-root");
    // which wrap is visible?
    const wraps = ["breadthwrap", "matrixwrap", "bubblewrap", "rrgwrap", "radarwrap", "trackwrap"];
    out.wrapDisplay = {};
    for (const id of wraps) {
      const el = document.getElementById(id);
      if (el) out.wrapDisplay[id] = getComputedStyle(el).display;
    }
    // Is a beginner path showing instead? the stepper and its containers
    out.steps = [...document.querySelectorAll(".beginner-step, [data-step]")].map((e) => e.getAttribute("data-step")).filter(Boolean);
    out.bodyTextHead = (document.body.innerText || "").slice(0, 200).replace(/\s+/g, " ");
    return out;
  });

  console.log("# why_no_cards — what the fresh load actually rendered");
  console.log(JSON.stringify(d, null, 1));
  console.log("errors: " + errs.length + (errs.length ? " :: " + errs.slice(0, 4).join(" | ") : ""));

  // Now: does clicking the classic button fix it? That isolates default-vs-render.
  const clicked = await page.evaluate(() => {
    const bs = [...document.querySelectorAll("button")];
    const b = bs.find((x) => /classic cards/i.test(x.textContent || ""));
    if (b) { b.dispatchEvent(new MouseEvent("click", { bubbles: true })); return true; }
    return false;
  });
  await page.waitForTimeout(2500);
  const after = await page.evaluate(() => ({
    chips: document.querySelectorAll(".chip").length,
    view: (typeof STATE !== "undefined") ? STATE.view : "?",
  }));
  console.log(`\nafter clicking the classic button (clicked=${clicked}): chips ${after.chips}, view ${after.view}`);
  console.log(after.chips > 0
    ? "=> The RENDER works; the DEFAULT path does not reach it."
    : "=> Even the click does not paint. The card renderer itself is broken.");
  await browser.close();
})().catch((e) => { console.error("WHY FAIL: " + e.message); process.exit(2); });
