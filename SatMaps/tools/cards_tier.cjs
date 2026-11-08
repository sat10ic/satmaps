#!/usr/bin/env node
/**
 * tools/cards_tier.cjs — the size-based tile tiers for the Pro CARDS view.
 *
 * Ported from design/HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md §2.2 (tiers) onto
 * the cards surface. The tier is chosen from a tile's SETTLED rect, never
 * switching mid-animation:
 *   B = w >= 96 and h >= 56   -> 20-bar close sparkline
 *   C = w >= 150 and h >= 92  -> B + RS ring + status pill + trigger chip + RS/RV line
 *   D = w >= 220 and h >= 140 -> C + the ₹/ADR money line
 *   A = anything smaller than B
 *
 * What is under test is the SHIPPED code, not a copy: the block is sliced out of
 * ui/js/app.js by its two literal markers and evaluated in a sandbox, so the tier
 * rule the browser runs is the rule asserted here. No browser, no build.
 *
 * The thresholds are the spec's own numbers; a tile EXACTLY at a threshold must
 * land in that tier (>=, not >).
 *
 *   node tools/cards_tier.cjs < /dev/null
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
check("tier slice extracted and non-trivial", SLICE.length > 400, `${SLICE.length} chars`);
check("tier slice has no DOM dependency (document. absent)", SLICE.indexOf("document.") === -1);

const mod = { exports: {} };
const win = {};
new Function("window", "module", SLICE + "\nreturn module.exports;")(win, mod);
const { tierFor, TIER_MIN } = mod.exports;
check("slice exports tierFor(w, h)", typeof tierFor === "function");
check("slice exports the exact thresholds B=96x56, C=150x92, D=220x140",
  !!TIER_MIN && TIER_MIN.B.w === 96 && TIER_MIN.B.h === 56 &&
  TIER_MIN.C.w === 150 && TIER_MIN.C.h === 92 &&
  TIER_MIN.D.w === 220 && TIER_MIN.D.h === 140,
  TIER_MIN ? JSON.stringify(TIER_MIN) : "missing");

if (typeof tierFor === "function") {
  // ── exactly AT each threshold → that tier (the >= rule, not >) ─────────────
  check("a tile exactly at B (96 x 56) is tier B", tierFor(96, 56) === "B", `tierFor(96,56)=${tierFor(96, 56)}`);
  check("a tile exactly at C (150 x 92) is tier C", tierFor(150, 92) === "C", `tierFor(150,92)=${tierFor(150, 92)}`);
  check("a tile exactly at D (220 x 140) is tier D", tierFor(220, 140) === "D", `tierFor(220,140)=${tierFor(220, 140)}`);

  // ── one pixel UNDER each threshold → the tier below ───────────────────────
  check("one pixel under B in width (95 x 56) is tier A", tierFor(95, 56) === "A", `tierFor(95,56)=${tierFor(95, 56)}`);
  check("one pixel under B in height (96 x 55) is tier A", tierFor(96, 55) === "A", `tierFor(96,55)=${tierFor(96, 55)}`);
  check("one pixel under C in width (149 x 92) is tier B", tierFor(149, 92) === "B", `tierFor(149,92)=${tierFor(149, 92)}`);
  check("one pixel under C in height (150 x 91) is tier B", tierFor(150, 91) === "B", `tierFor(150,91)=${tierFor(150, 91)}`);
  check("one pixel under D in width (219 x 140) is tier C", tierFor(219, 140) === "C", `tierFor(219,140)=${tierFor(219, 140)}`);
  check("one pixel under D in height (220 x 139) is tier C", tierFor(220, 139) === "C", `tierFor(220,139)=${tierFor(220, 139)}`);

  // ── AND is required, not OR: a wide-and-short tile is still A ──────────────
  check("wide but short (400 x 55) is tier A (both w and h must clear B)",
    tierFor(400, 55) === "A", `tierFor(400,55)=${tierFor(400, 55)}`);
  check("narrow but tall (95 x 400) is tier A (both w and h must clear B)",
    tierFor(95, 400) === "A", `tierFor(95,400)=${tierFor(95, 400)}`);
  check("wide but short at C scale (400 x 91) is tier B", tierFor(400, 91) === "B", `tierFor(400,91)=${tierFor(400, 91)}`);
  check("narrow but tall at C scale (149 x 400) is tier B", tierFor(149, 400) === "B", `tierFor(149,400)=${tierFor(149, 400)}`);

  // ── the default chip geometry, so the ladder is known to be reachable ─────
  check("the shipped cards tile (density md, 70 x 30) is tier A — the plain label",
    tierFor(70, 30) === "A", `tierFor(70,30)=${tierFor(70, 30)}`);

  // ── a sweep: the tier is monotone non-decreasing in w and in h ─────────────
  let nonMonoW = null, nonMonoH = null;
  for (let w = 10; w <= 400; w += 1) {
    const order = { A: 0, B: 1, C: 2, D: 3 };
    if (order[tierFor(w + 1, 200)] < order[tierFor(w, 200)]) { nonMonoW = nonMonoW || `w ${w}->${w + 1} at h=200`; break; }
  }
  for (let h = 10; h <= 400; h += 1) {
    const order = { A: 0, B: 1, C: 2, D: 3 };
    if (order[tierFor(200, h + 1)] < order[tierFor(200, h)]) { nonMonoH = nonMonoH || `h ${h}->${h + 1} at w=200`; break; }
  }
  check("the tier never decreases as w grows (391 widths at h=200)", nonMonoW === null, nonMonoW || "monotone in w");
  check("the tier never decreases as h grows (391 heights at w=200)", nonMonoH === null, nonMonoH || "monotone in h");

  // ── an exhaustive boundary table: every threshold corner and its ±1 ────────
  const corners = [
    [95, 55, "A"], [96, 55, "A"], [95, 56, "A"], [96, 56, "B"],
    [149, 91, "B"], [150, 91, "B"], [149, 92, "B"], [150, 92, "C"],
    [219, 139, "C"], [220, 139, "C"], [219, 140, "C"], [220, 140, "D"],
  ];
  const badCorner = corners.filter(([w, h, want]) => tierFor(w, h) !== want)
    .map(([w, h, want]) => `${w}x${h} -> ${tierFor(w, h)} (want ${want})`);
  check("all 12 threshold corners resolve to the spec's tier", badCorner.length === 0,
    badCorner.length ? badCorner.join("; ") : "95/96 x 55/56, 149/150 x 91/92, 219/220 x 139/140");
}

console.log("");
console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
if (failed) { for (const f of failures) console.log("  - " + f); }
process.exit(failed ? 1 : 0);
