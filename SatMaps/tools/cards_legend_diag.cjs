#!/usr/bin/env node
/* tools/cards_legend_diag.cjs — why is #strata-legend absent? Ask the page, do not guess.
 * Run: node tools/cards_legend_diag.cjs [artifact]
 */
"use strict";
const path = require("path");
const fs = require("fs");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const ROOT = path.resolve(__dirname, "..");
const file = path.join(ROOT, process.argv[2] || "market_map_2026-09-25.html");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(4000);
  await page.evaluate(() => {
    const bs = [...document.querySelectorAll("button,[data-view],.tab")];
    const hit = bs.find((b) => /cards/i.test(b.textContent || "") || b.dataset.view === "cards");
    if (hit) hit.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await page.waitForTimeout(2500);
  const d = await page.evaluate(() => {
    const out = {};
    // STATE is a top-level const in a classic script, so it is NOT on window.
    // Reading window.STATE yields undefined and every guard built on it fails
    // silently (measured 2026-09-26: the legend never appeared for exactly this
    // reason). Read the LEXICAL binding instead, with typeof so a missing name
    // cannot throw.
    let view = "STATE not in scope";
    try { view = (typeof STATE !== "undefined") ? String(STATE.view) : "STATE undefined"; } catch (e) { view = "STATE threw: " + e.message; }
    out.view = view;
    out.legendExists = !!document.getElementById("strata-legend");
    out.paintFn = typeof paintStrataLegend;   // lexical, not window
    out.chipsCount = document.querySelectorAll(".chips").length;
    // Is the function even callable here, and what does IT see?
    let probe = "not callable";
    try {
      const fc = document.querySelector(".chips");
      probe = fc ? ("chips found, parent=" + (fc.parentNode ? (fc.parentNode.className || fc.parentNode.tagName) : "none")) : "chips NOT found";
    } catch (e) { probe = "threw: " + e.message; }
    out.whatPaintWouldSee = probe;
    out.renderCalls = (window.__renderCount === undefined) ? "not instrumented" : window.__renderCount;
    // Did render() run at all after load? count the view-status text as a proxy.
    out.statusText = (document.querySelector(".viewstatus, #viewstatus, .status") || {}).textContent || "n/a";
    const fc = document.querySelector(".chips");
    out.firstChipsParent = fc ? (fc.parentNode ? fc.parentNode.className || fc.parentNode.tagName : "NO PARENT") : "no .chips";
    out.chipCount = document.querySelectorAll(".chip").length;
    out.industryCards = document.querySelectorAll(".ind-card, .sub-card, .scard").length;
    // what containers actually hold chips
    const parents = new Set();
    document.querySelectorAll(".chip").forEach((c) => {
      let p = c.parentNode;
      if (p) parents.add(p.id ? "#" + p.id : (p.className || p.tagName));
    });
    out.chipParents = [...parents].slice(0, 6);
    return out;
  });
  console.log(JSON.stringify(d, null, 1));
  console.log("errors: " + errs.length + (errs.length ? " :: " + errs.slice(0, 4).join(" | ") : ""));
  await browser.close();
})().catch((e) => { console.error("DIAG FAIL: " + e.message); process.exit(2); });
