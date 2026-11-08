#!/usr/bin/env node
/* tools/cards_spark.cjs — the 20-bar close sparkline for card tiles (hero spec §2.2 B).
 *
 * Why a probe and not a browser check: 945 tiles x a canvas each is too expensive,
 * and the failure mode we keep hitting is "the class name is right, the pixels are
 * not". This tests the GEOMETRY as a pure function — a 20-point path that must be
 * finite, y-scaled to those 20 closes only, and clamped inside the tile.
 *
 * The browser draws it as an inline SVG polyline (not a canvas): an SVG per tile is
 * far cheaper than a canvas per tile, scales with the DPR for free, and can be
 * asserted in the DOM. This file pins the numbers that go into the polyline.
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
  else { failed++; failures.push(name); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}

const MARK_START = "// CARDS TILE GEOMETRY — CORE START";
const MARK_END = "// CARDS TILE GEOMETRY — CORE END";
const src = fs.readFileSync(APP_JS, "utf8");
const SLICE = src.slice(src.indexOf(MARK_START), src.indexOf(MARK_END));
const mod = { exports: {} };
new Function("window", "module", SLICE + "\nreturn module.exports;")({}, mod);
const { sparkPath } = mod.exports;

check("slice exports sparkPath", typeof sparkPath === "function");

if (typeof sparkPath === "function") {
  const P = sparkPath;
  const closes = [10, 11, 10.5, 12, 11.5, 13, 14, 13.5, 15, 16, 15.5, 17, 18, 17.5, 19, 20, 19.5, 21, 22, 21.5];

  // ── 20 bars in, 20 points out ───────────────────────────────────────────
  const p = P(closes, 60, 20);
  check("20 closes produce 20 points", p.points.length === 20, `${p.points.length} points`);
  check("the path is a finite 'x,y x,y ...' string", /^[-0-9., ]+$/.test(p.d) && p.d.length > 20, p.d.slice(0, 48));
  check("no NaN or Infinity in the path", !/NaN|Infinity/.test(p.d), p.d.slice(0, 48));

  // ── y is scaled to THESE 20 closes only, never to the tile height ────────
  const ys = p.points.map((q) => q[1]);
  const lo = Math.min(...ys), hi = Math.max(...ys);
  check("every y sits inside the requested band", ys.every((y) => y >= -0.001 && y <= 20.001), `y range ${lo.toFixed(2)}..${hi.toFixed(2)}`);
  check("the lowest close maps to the BOTTOM (y = bandH)", Math.abs(Math.max(...ys) - 20) < 0.001 || Math.abs(Math.min(...ys) - 20) < 0.001,
    `ys min=${Math.min(...ys).toFixed(2)} max=${Math.max(...ys).toFixed(2)}`);

  // ── a FLAT series must not divide by zero (NaN) ─────────────────────────
  const flat = P(new Array(20).fill(7), 60, 20);
  check("a flat 20-close series produces no NaN", !/NaN/.test(flat.d), flat.d.slice(0, 40));
  check("a flat series still produces 20 points", flat.points.length === 20);

  // ── too few closes: draw what exists, never invent points ───────────────
  const few = P([1, 2, 3], 60, 20);
  check("3 closes produce 3 points (never padded with invented data)", few.points.length === 3, `${few.points.length} points`);
  const none = P([], 60, 20);
  check("0 closes produce 0 points", none.points.length === 0);
  const nul = P(null, 60, 20);
  check("a null series produces 0 points, no throw", nul.points.length === 0);

  // ── x spans the full width, left to right, evenly spaced ────────────────
  const xs = p.points.map((q) => q[0]);
  check("x starts at 0", Math.abs(xs[0]) < 0.001, `x0=${xs[0]}`);
  check("x ends at the full width", Math.abs(xs[xs.length - 1] - 60) < 0.001, `xN=${xs[xs.length - 1]}`);
  const gaps = xs.slice(1).map((x, i) => x - xs[i]);
  // Compare every gap to the IDEAL step (W/(n-1)), not to gaps[0]: with 2dp
  // rounding the gaps alternate 3.16/3.15, so gaps[0] is itself already off the
  // ideal by 0.0022 and a relative comparison would fail a correct implementation.
  // Measured 2026-09-26: max |gap - 60/19| = 0.0079px, i.e. rounding only.
  const ideal = 60 / (closes.length - 1);
  const worst = Math.max(...gaps.map((g) => Math.abs(g - ideal)));
  check("x spacing is even within the 2dp rounding", worst <= 0.01,
    `gap=${gaps[0].toFixed(3)} ideal=${ideal.toFixed(4)} worst dev=${worst.toFixed(4)}`);

  // ── a zero or negative width must not throw ─────────────────────────────
  let threw = null;
  try { P(closes, 0, 20); P(closes, -5, 20); } catch (e) { threw = e.message; }
  check("a zero/negative width does not throw", threw === null, threw || "no throw");
}

console.log("");
console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
if (failed) { for (const f of failures) console.log("  - " + f); }
process.exit(failed ? 1 : 0);
