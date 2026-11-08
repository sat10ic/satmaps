#!/usr/bin/env node
/* tools/landing_probe.cjs — WHICH view does a FIRST-TIME viewer land on?
 *
 * The owner's complaint, verbatim (2026-09-26): "why do i still not see the cards?"
 * twice. The cause was one line in app.js: the stored view `cards` was rewritten to
 * `map` on every load, and a first-ever load also returned `map` — so the cards could
 * never be the landing screen, however many times the owner looked.
 *
 * This probe answers it the only way that counts: a CLEAN browser context (no
 * localStorage at all), load the artifact, read STATE.view and count what painted.
 *
 * Run: node tools/landing_probe.cjs [artifact]
 * Node rules: plain foreground, never piped, never backgrounded.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const ROOT = path.resolve(__dirname, "..");
const file = path.join(ROOT, process.argv[2] || "market_map_2026-09-25.html");

(async () => {
  const html = fs.readFileSync(file, "utf8");
  const m = html.match(/"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"([0-9-]+)"/);
  const session = m ? m[1] : "UNKNOWN";
  // The fix itself, read from the SHIPPED file, not from the source.
  const fixInArtifact = /stored === "cards" \? "classic"/.test(html);
  const oldRule = /stored === "cards" \? "map"/.test(html);
  const defaultClassic = /if \(!stored\) return "classic"/.test(html);

  const browser = await chromium.launch();
  // A fresh context has an EMPTY localStorage - exactly the first-time visitor.
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(5000);

  const d = await page.evaluate(() => {
    let view = "STATE not in scope";
    try { view = (typeof STATE !== "undefined") ? String(STATE.view) : "STATE undefined"; } catch (e) { view = "threw"; }
    let stored = null;
    try { stored = localStorage.getItem("satmaps_view"); } catch (e) {}
    const chips = document.querySelectorAll(".chip").length;
    const treemap = !!document.getElementById("hm-canvas") || !!document.querySelector(".hm-root");
    return {
      view, stored,
      chipsPainted: chips,
      treemapPresent: treemap,
      chipsVisible: [...document.querySelectorAll(".chip")].slice(0, 3)
        .map((c) => { const r = c.getBoundingClientRect(); return c.dataset.symbol + " " + Math.round(r.width) + "x" + Math.round(r.height); }),
      statusText: (document.querySelector("#modestatus") || {}).textContent || "",
    };
  });

  // Now the second-time case: store a view, reload, see whether it is honoured.
  await page.evaluate(() => { try { localStorage.setItem("satmaps_view", "map"); } catch (e) {} });
  await page.reload({ waitUntil: "load" });
  await page.waitForTimeout(4000);
  const second = await page.evaluate(() => {
    let view = "?";
    try { view = (typeof STATE !== "undefined") ? String(STATE.view) : "?"; } catch (e) {}
    return { view, stored: localStorage.getItem("satmaps_view") };
  });

  const cardsAreDefault = d.view === "classic" || d.view === "cards";
  console.log("# landing_probe — which view does a first-time viewer get?");
  console.log(`  session proved: ${session}`);
  console.log(`  shipped file carries the fix : ${fixInArtifact}  (old "cards"->"map" rule still present: ${oldRule})`);
  console.log(`  shipped default is classic   : ${defaultClassic}`);
  console.log(`  FIRST VISIT  STATE.view = ${d.view}  · localStorage = ${d.stored === null ? "(empty)" : d.stored}`);
  console.log(`    chips painted: ${d.chipsPainted} · treemap node present: ${d.treemapPresent} · sample: ${(d.chipsVisible || []).join(" | ")}`);
  console.log(`  SECOND VISIT (stored "map") STATE.view = ${second.view}  · localStorage = ${second.stored}`);
  console.log(`  page errors: ${errors.length}`);
  console.log("");
  console.log(cardsAreDefault
    ? "LANDING: PASS — a first-time viewer lands on the cards."
    : `LANDING: FAIL — a first-time viewer lands on "${d.view}", not the cards.`);
  await browser.close();
  process.exit(cardsAreDefault ? 0 : 1);
})().catch((e) => { console.error("LANDING PROBE FAIL: " + e.message); process.exit(2); });
