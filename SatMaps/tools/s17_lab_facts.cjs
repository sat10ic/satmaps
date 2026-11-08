#!/usr/bin/env node
/* S-17 — cold-load FACT dump for the node's named acceptance clauses.
 *
 * This probe asserts nothing. It measures the live DOM of the product Lab so the
 * acceptance assertions in tools/s17_lab_acceptance.cjs are written against what
 * the product actually renders, not against an imagined structure (zero
 * fabrication: a check that guesses a selector is a check that cannot fail).
 *
 * Usage: node tools/s17_lab_facts.cjs <artifact.html> <out.json>
 */
"use strict";
const path = require("path"), fs = require("fs");
const CAND = [
  path.join(__dirname, "..", "unidesk_terminal", "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const U = (f) => "file:///" + path.resolve(f).split(path.sep).join("/");

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_lab_facts.json";
if (!ART) { console.error("usage: node tools/s17_lab_facts.cjs <artifact.html> <out.json>"); process.exit(2); }
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));

  await page.goto(U(ART), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });
  await page.evaluate(() => {
    const l = [...document.querySelectorAll("a,button")].find((e) => /^lab$/i.test((e.textContent || "").trim()));
    if (l) l.click();
  });
  await page.waitForTimeout(2500);

  const facts = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    if (!w) return { error: "no #labwrap" };
    const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
    const out = {};

    /* Queue rows: how does the product label each row, and what do rows 01/29 say? */
    const rows = [...w.querySelectorAll("[data-lab-row], .qc, .lab-queue-item, tr")];
    out.rowSelectorCounts = {
      "[data-lab-row]": w.querySelectorAll("[data-lab-row]").length,
      ".qc": w.querySelectorAll(".qc").length,
      ".lab-queue-item": w.querySelectorAll(".lab-queue-item").length,
      "tr": w.querySelectorAll("tr").length,
    };
    out.rowSamples = rows.slice(0, 3).map((r) => norm(r.textContent).slice(0, 160));
    out.rowsMatchingRow01 = rows.filter((r) => /\b0?1\b/.test(norm(r.textContent).slice(0, 6))).slice(0, 4)
      .map((r) => norm(r.textContent).slice(0, 200));
    out.rowsMatching29 = rows.filter((r) => /\b29\b/.test(norm(r.textContent).slice(0, 8))).slice(0, 4)
      .map((r) => norm(r.textContent).slice(0, 200));

    /* PROVISIONAL KEEP vs validated KEEP: which words exist, and what colour is the KEEP text? */
    const txt = norm(w.innerText);
    out.words = {
      provisional: (txt.match(/PROVISIONAL/gi) || []).length,
      provisionalKeep: (txt.match(/PROVISIONAL\s+KEEP/gi) || []).length,
      validatedKeep: (txt.match(/VALIDATED\s+KEEP/gi) || []).length,
      bareKeep: (txt.match(/\bKEEP\b/gi) || []).length,
      unknown: (txt.match(/\bunknown\b/gi) || []).length,
      insufficient: (txt.match(/insufficient/gi) || []).length,
    };
    const keepEls = [...w.querySelectorAll("*")].filter((e) => e.children.length === 0 && /KEEP/i.test(e.textContent || ""));
    out.keepSamples = keepEls.slice(0, 6).map((e) => {
      const cs = getComputedStyle(e);
      const r = e.getBoundingClientRect();
      return { text: norm(e.textContent).slice(0, 80), color: cs.color, bg: cs.backgroundColor, cls: e.className && String(e.className).slice(0, 60), w: Math.round(r.width) };
    });

    /* Heatmap 18e: grid geometry, cell count, unknown cells, populated. */
    const hm = document.getElementById("lab-v1-artboard-18e") || w.querySelector('[data-lab-artboard="18e"]');
    out.heatmap = hm ? (() => {
      const cells = [...hm.querySelectorAll("td, .lab-hm-cell, [data-cell]")];
      const txtH = norm(hm.textContent);
      return {
        present: true,
        box: (() => { const r = hm.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; })(),
        cellCount: cells.length,
        cellTexts: cells.slice(0, 6).map((c) => norm(c.textContent).slice(0, 40)),
        unknownCells: cells.filter((c) => /unknown/i.test(c.textContent || "")).length,
        populatedCells: cells.filter((c) => norm(c.textContent) && !/unknown/i.test(c.textContent)).length,
        axesText: txtH.slice(0, 300),
        svgCount: hm.querySelectorAll("svg").length,
      };
    })() : { present: false };

    /* Named self-check cells / report grain: does the screen name a report grain at all? */
    out.grainWords = {
      sample: (txt.match(/\bsample\b/gi) || []).length,
      statistics: (txt.match(/\bstatistic/gi) || []).length,
      perShare: (txt.match(/per share/gi) || []).length,
      reward: (txt.match(/reward/gi) || []).length,
    };
    out.headline = txt.slice(0, 700);

    /* Any stock/name + number that could be a preview dummy? */
    out.dummy = { DUMMY: /\bDUMMY\b/.test(txt), NaN: /\bNaN\b/.test(txt), undefined: /\bundefined\b/.test(txt), null: /\bnull\b/.test(txt) };
    return out;
  });

  facts.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(facts, null, 1));
  console.log(JSON.stringify(facts, null, 1).slice(0, 6000));
  console.log("\nWROTE " + path.resolve(OUT));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });