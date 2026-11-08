"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
// Attribution-ID: attr-satmaps-luna-s46-matrix-today-settings-copy-20261003-001
const read = (name) => fs.readFileSync(path.join(__dirname, "..", name), "utf8");
const app = read("ui/js/app.js");
const today = read("ui/js/today.js");
const shell = read("ui/html/shell.html");

assert(app.includes("at the same group level") && app.includes("eligible group can differ by window"), "Matrix explains same-level comparison and per-window populations");
assert(app.includes("median theme return minus the market median return") && app.includes("tied returns share a rank"), "Matrix rank definition preserves source meaning");
assert(app.includes('ACCEL: "improving"') && app.includes('FADE: "fading"') && app.includes('DETER: "declining"'), "Matrix translates movement labels while preserving raw tokens in title");
assert(app.includes("older rank change ${dStr}") && app.includes("63-session relative strength") && app.includes("20-day volume ratio"), "Theme detail expands older rank and volume labels");
assert(app.includes("older industry G20 source is unverified") && app.includes("Saved field: themePersist. G20 is the source label"), "Theme detail names uncertainty and retains source identifiers");
assert(app.includes("40% or fewer eligible stocks are above their 50-day average (BEAR)") && app.includes("No plan meets the current entry and sizing checks"), "Today explains sourced regime threshold and no-plan result");
assert(today.includes("40% or fewer stocks with both a close and 50-session average") && today.includes("Rule of thumb; not validated"), "Today defines BEAR by the source's eligible-stock denominator");
assert(today.includes("today-t0-regime-help") && today.includes("Market regime meaning unavailable") && today.includes("60% or more evaluated stocks") && today.includes("BEAR: 40% or fewer evaluated stocks"), "Today shows a visible explanation for each regime and unknown state");
assert(today.includes("Market breadth indicator (MBI) data unavailable"), "Today missing-data state names what is unavailable");
assert(shell.includes("average daily range (ADR)") && shell.includes("average daily traded value (ADTV)"), "Settings defines price-range and traded-value terms");
assert(shell.includes("Relative volume (RVOL)") && shell.includes("volume dry-up"), "Settings defines volume terms");
assert(shell.includes("Trade-to-trade (T2T)") && shell.includes("not verified exchange data"), "Settings preserves series names and states proxy limits");
assert(app.includes("Sign-in is not complete") && shell.includes("Save authorization code"), "Settings does not label local code storage as a completed sync");
assert(app.includes("CODE SAVED") && !app.includes('badge.textContent = "● SYNCED"'), "Saved authorization code is not labelled as a completed sync");
assert(app.includes("catalyst-day low (lowest price that day)") && app.includes("shares + \" shares\""), "Drawer explains stop basis and spells out shares");
assert(app.includes("Catalyst status: unverified; volume/momentum surge tag") && read("ui/js/card.js").includes("status unverified · volume/momentum surge tag"), "Unverified status is separated from the surge label");
assert(read("ui/js/levels.js").includes("E3 retest entry (fixed buy price)"), "E3 label explains the fixed retest buy price");
assert(shell.includes("Combined activity score (experimental)") && shell.includes("median member RS20 (20-session relative return versus market)") && shell.includes("positive session return") && shell.includes("breadth defaults to 0%, so its formula term is −10") && shell.includes("not a percent, probability, or validated edge"), "Matrix score has a source-backed formula, inputs, fallbacks, and limits");
for (const value of ["2.5", "1.2", "3.0", "55", "1.30", "0.85", "₹20 Cr"]) {
  assert(shell.includes(value), `Settings keeps configured value ${value}`);
}
console.log("S46 Matrix/Today/Settings visible-copy checks: 20/20 PASS");
