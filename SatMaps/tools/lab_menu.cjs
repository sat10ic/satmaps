#!/usr/bin/env node
/* tools/lab_menu.cjs — the Wave 2 navigation split: 4 Desk screens + a `Lab ▾` menu.
 *
 * Master spec §6 Wave 2 item 1: "4-screen navigation (Words stepper and Numbers tabs)
 * + the `Lab ▾` menu. Move breadth command, flow, RRG, matrix, classic cards, themes
 * table and the full Setups list under the Lab."
 *
 * MEASURED 2026-09-26 (budget_gate.cjs, first run): the Desk exposed SEVEN view
 * buttons — breadth, matrix, map, flow, RRG, radar, track record — against a budget
 * of FOUR. The header is one flat `data-view` group (market_map_2026-09-25.html line
 * 3319-3328), so the Desk grew a seventh screen simply by accretion.
 *
 * This is a SOURCE edit, applied to the builder's HTML template, because editing the
 * built artifact would be undone by the next build. It is idempotent: the marker
 * comment lets it recognise its own work and refuse to double-apply.
 *
 * The Desk keeps FOUR: map (the sector treemap) · cards (classic, the hero) · radar ·
 * track record. Everything else moves under `Lab ▾`: breadth, matrix, flow, RRG.
 *
 * Run: node tools/lab_menu.cjs            -> applies the edit, prints the diff
 *      node tools/lab_menu.cjs --check    -> reports only, changes nothing
 * Node rules: plain foreground, never piped, never backgrounded.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");

const MARKER = "<!-- LAB-MENU SPLIT: Wave 2 §6.1 · 4 Desk screens + Lab menu -->";
const BUILDER = path.join(REPO, "build_theme_matrix.py");

// The four Desk screens, in the order the owner meets them.
const DESK = [
  { view: "map", label: "Map", title: "Sector map — the whole market as a treemap" },
  { view: "cards", label: "Cards", title: "Cards — the upgraded card grid, one card per name" },
  { view: "radar", label: "Radar", title: "Radar — tonight's candidates" },
  { view: "track", label: "Track", title: "Track record — every past call, with its measured outcome" },
];
// Everything the spec names for the Lab.
const LAB = [
  { view: "breadth", label: "Breadth", title: "Breadth command — the market heartbeat" },
  { view: "matrix", label: "Matrix", title: "Matrix — the theme grid" },
  { view: "bubbles", label: "Flow", title: "Flow — where the money went" },
  { view: "rrg", label: "RRG", title: "RRG — sector rotation" },
];

function button(b, lab) {
  const attrs = [`type="button"`, `data-view="${b.view}"`];
  if (lab) attrs.push(`data-lab="1"`);
  if (b.title) attrs.push(`title="${b.title.replace(/"/g, "&quot;")}"`);
  if (b.cls) attrs.push(`class="${b.cls}"`);
  return `      <button ${attrs.join(" ")}>${b.label}</button>`;
}

function buildBlock() {
  const lines = [];
  lines.push(MARKER);
  lines.push('    <span class="modes viewmodes" role="group" aria-label="Desk views">');
  for (const b of DESK) lines.push(button(b, false));
  lines.push("    </span>");
  lines.push('    <span class="lab-menu-wrap" data-lab-menu>');
  lines.push('      <button type="button" class="ctrlbtn" id="btn-lab-menu" aria-haspopup="true" aria-expanded="false"');
  lines.push('              aria-controls="lab-popover" title="Lab — the full Setups list, breadth, matrix, flow and RRG. One click away, not lost.">Lab &#9662;</button>');
  lines.push('      <div id="lab-popover" class="lab-popover" role="menu" hidden>');
  for (const b of LAB) lines.push(button(b, true));
  lines.push("      </div>");
  lines.push("    </span>");
  return lines.join("\n");
}

const check = process.argv.includes("--check");
let src = fs.readFileSync(BUILDER, "utf8");

if (src.includes(MARKER)) {
  console.log("lab_menu: ALREADY APPLIED — the marker is present, nothing to do.");
  process.exit(0);
}

// The flat group in the builder's template. Matched loosely on purpose: the exact
// attribute order and the title strings vary, and a brittle pattern that silently
// matches nothing is the failure mode this whole exercise is about.
const pattern = /<span class="modes viewmodes" role="group" aria-label="View">[\s\S]*?<\/span>\s*\n\s*<span id="modestatus"/;
const m = src.match(pattern);
if (!m) {
  console.error("lab_menu: PATTERN DID NOT MATCH — the flat view group was not found.");
  console.error("  Nothing was changed. The template's markup has drifted; re-read it and update");
  console.error("  this tool's pattern rather than guessing at a replacement.");
  process.exit(2);
}
const before = m[0];
const after = buildBlock() + '\n    <span id="modestatus"';
const newSrc = src.replace(pattern, after);
if (!check) fs.writeFileSync(BUILDER, newSrc, "utf8");

console.log(`lab_menu: ${check ? "CHECK" : "APPLIED"} — build_theme_matrix.py`);
console.log(`  matched ${before.length} chars of the flat view group`);
console.log(`  Desk screens kept : ${DESK.map((b) => b.label).join(", ")}  (budget 4)`);
console.log(`  moved under Lab ▾ : ${LAB.map((b) => b.label).join(", ")}  (each carries data-lab="1")`);
if (!check) {
  console.log("  next: add the .lab-popover CSS, then rebuild and re-run budget_gate.cjs");
} else {
  console.log("  (check only — nothing written)");
}
