#!/usr/bin/env node
/**
 * tools/cards_strata.cjs — strata tile geometry for the Pro CARDS view.
 *
 * Ported from design/HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md §3 (strata tiles)
 * onto the cards surface: a ticker tile of height h >= 24 is split horizontally
 * into main 72% (the selected window) + week strip 14% (5D scale) + month strip
 * 14% (1M scale); h < 24 stays a single flat colour. A 1px rgba(38,41,49,.7)
 * line separates the bands.
 *
 * What is under test is the SHIPPED code, not a copy: the block is sliced out of
 * ui/js/app.js by its two literal markers and evaluated in a sandbox, so the
 * geometry the browser runs is the geometry asserted here. No browser, no build.
 *
 * The expected arithmetic is derived here from the SPEC's own percentages, not
 * copied out of app.js.
 *
 *   node tools/cards_strata.cjs < /dev/null
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const APP_JS = path.join(REPO, "ui/js/app.js");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}

// ── slice the CARDS TILE GEOMETRY block out of app.js by its literal markers ─
const MARK_START = "// CARDS TILE GEOMETRY — CORE START";
const MARK_END = "// CARDS TILE GEOMETRY — CORE END";
const src = fs.readFileSync(APP_JS, "utf8");
function countOf(hay, needle) { let n = 0, i = 0; while ((i = hay.indexOf(needle, i)) !== -1) { n++; i += needle.length; } return n; }
const startHits = countOf(src, MARK_START), endHits = countOf(src, MARK_END);
check("app.js carries the CARDS TILE GEOMETRY markers exactly once each",
  startHits === 1 && endHits === 1, `start=${startHits} end=${endHits}`);
if (startHits !== 1 || endHits !== 1) {
  console.log("");
  console.log(`RECEIPT: ${passed} passed, ${failed} failed  (the shipped block is not in app.js yet)`);
  process.exit(1);
}
const startIdx = src.indexOf(MARK_START);
const endIdx = src.indexOf(MARK_END, startIdx);
const SLICE = src.slice(startIdx, endIdx + MARK_END.length);
check("geometry slice extracted and non-trivial", SLICE.length > 400, `${SLICE.length} chars`);
check("geometry slice has no DOM dependency (document. absent)", SLICE.indexOf("document.") === -1);

const mod = { exports: {} };
const win = {};
new Function("window", "module", SLICE + "\nreturn module.exports;")(win, mod);
const { splitBands, STRATA_MIN_H, BAND_RATIOS } = mod.exports;
check("slice exports splitBands(tileH)", typeof splitBands === "function");
check("slice exports STRATA_MIN_H == 24 (the spec's h >= 24 rule)", STRATA_MIN_H === 24, `STRATA_MIN_H=${STRATA_MIN_H}`);
check("slice exports BAND_RATIOS {main,week,month} summing to 1",
  !!BAND_RATIOS && Math.abs((BAND_RATIOS.main + BAND_RATIOS.week + BAND_RATIOS.month) - 1) < 1e-12,
  JSON.stringify(BAND_RATIOS));
check("BAND_RATIOS are exactly 72/14/14 per the spec",
  BAND_RATIOS.main === 0.72 && BAND_RATIOS.week === 0.14 && BAND_RATIOS.month === 0.14,
  `${BAND_RATIOS.main}/${BAND_RATIOS.week}/${BAND_RATIOS.month}`);

// ── the assertions ───────────────────────────────────────────────────────────
if (typeof splitBands === "function") {
  // 1. the three bands, 72/14/14 within 1px, summing to tileH within 1px
  const hs = [24, 25, 26, 27, 30, 33, 40, 47, 56, 63, 70, 92, 100, 111, 128, 140, 180, 201, 255, 300, 401, 999];
  let badRatio = null, badSum = null, badOrder = null, badCount = null;
  for (const h of hs) {
    const b = splitBands(h);
    if (b.length !== 3) { badCount = badCount || `h=${h} -> ${b.length} bands`; continue; }
    const got = { main: b[0].h, week: b[1].h, month: b[2].h };
    if (b[0].band !== "main" || b[1].band !== "week" || b[2].band !== "month") badOrder = badOrder || `h=${h} -> ${b.map((x) => x.band).join(",")}`;
    for (const k of ["main", "week", "month"]) {
      if (Math.abs(got[k] - h * BAND_RATIOS[k]) > 1) badRatio = badRatio || `h=${h} ${k}=${got[k]} expected ${(h * BAND_RATIOS[k]).toFixed(2)}`;
    }
    if (Math.abs(got.main + got.week + got.month - h) > 1) badSum = badSum || `h=${h} -> ${got.main}+${got.week}+${got.month}`;
    if (got.month < 0) badSum = badSum || `h=${h} -> month band is negative`;
  }
  check("h >= 24 returns exactly 3 bands (main, week, month)", badCount === null, badCount || `${hs.length} heights checked`);
  check("the band order is main → week → month (top to bottom)", badOrder === null, badOrder || "all orders correct");
  check("every band is within 1px of its 72/14/14 share", badRatio === null, badRatio || "21 heights × 3 bands");
  check("the three band heights sum to tileH within 1px (no drift, none negative)", badSum === null, badSum || "exact on all 21 heights");

  // 2. the h < 24 case: ONE flat band of the full height, no strips
  let badFlat = null;
  for (const h of [0, 1, 5, 12, 18, 22, 23]) {
    const b = splitBands(h);
    if (b.length !== 1 || b[0].band !== "main" || b[0].h !== h) badFlat = badFlat || `h=${h} -> ${JSON.stringify(b.map((x) => x.band + ":" + x.h))}`;
  }
  check("h < 24 returns ONE main band of the FULL height (no strips)", badFlat === null, badFlat || "h = 0,1,5,12,18,22,23");

  // 3. the boundary itself: 24 splits, 23 does not
  check("h = 24 is the first height that splits", splitBands(24).length === 3 && splitBands(23).length === 1,
    `23 -> ${splitBands(23).length} band(s), 24 -> ${splitBands(24).length}`);

  // 4. the bands carry their top offsets and stack contiguously
  const b100 = splitBands(100);
  check("bands carry y offsets that stack contiguously (main at 0, week at main.h, month at main.h+week.h)",
    b100[0].y === 0 && b100[1].y === b100[0].h && b100[2].y === b100[0].h + b100[1].h,
    `y = ${b100.map((x) => x.y).join(",")}`);
  check("splitBands(100) is 72/14/14 exactly (no rounding error at a round height)",
    b100[0].h === 72 && b100[1].h === 14 && b100[2].h === 14, b100.map((x) => x.h).join("/"));
}

console.log("");
console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
if (failed) { for (const f of failures) console.log("  - " + f); }
process.exit(failed ? 1 : 0);
