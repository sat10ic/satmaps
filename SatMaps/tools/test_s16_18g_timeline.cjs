#!/usr/bin/env node
/* 18g regression: the research-run timeline must plot the ACTUAL ledger.
   Audit/vision 2026-10-06: the artboard rendered a hardcoded two-dot illustration
   ("item 01 - Kept", "item 29 - Not enough evidence") while its own heading counted
   12 recorded runs and the table below listed all 12. The plot was a fabrication
   sitting above the genuine record.
   This asserts the source contains no fixed Run-1/Run-2 illustration and that the
   plot is driven by `entries`.
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const src = fs.readFileSync(path.join(__dirname, '..', 'ui', 'js', 'lab.js'), 'utf8');

function renderTimelineSource() {
  const i = src.indexOf('function renderTimeline');
  assert.ok(i > 0, 'renderTimeline not found');
  const j = src.indexOf('\nfunction ', i + 10);
  return src.slice(i, j > 0 ? j : i + 8000);
}

test('18g: no hardcoded two-run illustration remains', () => {
  const seg = renderTimelineSource();
  assert.ok(!/item 01\s*·\s*Kept/.test(seg), 'hardcoded "item 01 - Kept" still in the plot');
  assert.ok(!/item 29\s*·\s*Not enough evidence/.test(seg),
    'hardcoded "item 29 - Not enough evidence" still in the plot');
  assert.ok(!/x1="700"/.test(seg), 'a fixed Run-2 x-position is still hardcoded');
});

test('18g: the plot is driven by the ledger entries', () => {
  const seg = renderTimelineSource();
  assert.match(seg, /const entries = \(lab\.ledger && lab\.ledger\.entries\) \|\| \[\]/);
  assert.match(seg, /entries\.forEach/, 'the plot must iterate the real entries');
  assert.match(seg, /Run \$\{idx \+ 1\}/, 'run labels must be generated, not fixed');
});

test('18g: an empty ledger shows an explicit absent state, never a fake run', () => {
  const seg = renderTimelineSource();
  assert.match(seg, /if \(!entries\.length\)/, 'empty ledger must be handled');
  assert.match(seg, /No recorded runs/, 'empty ledger must say so in words');
});

test('18g: a run with no measured result is not plotted at zero', () => {
  const seg = renderTimelineSource();
  // A null meanR must be excluded from the measured axis entirely, not mapped to 0
  // (which would read as a measured 0R result). The scored() predicate enforces it.
  assert.match(seg, /const scored = \(e\) =>/, 'scored() predicate must exist');
  assert.match(seg, /e\.meanR !== null && e\.meanR !== undefined && isFinite\(Number\(e\.meanR\)\)/,
    'scored() must require a finite, present meanR');
  assert.match(seg, /: 84\);/, 'an unscored run must be pinned to a distinct baseline, not 0');
});

test('18g: verdict keys match what the LEDGER EMITS, not an assumed spelling', () => {
  // The live ledger writes "REJECT" and "TEST-OK" (hyphenated). An earlier version
  // of this plot mapped "REJECTED"/"TEST_OK", so every rejected run fell through to
  // the default grey and TEST-OK inherited the SAME grey - collapsing exactly the
  // distinction the legend claims colour encodes. Normalisation must handle both,
  // and each verdict must resolve to its own tone.
  const seg = renderTimelineSource();
  assert.match(seg, /replace\(\/-\/g, "_"\)/, 'verdict keys must be normalised (hyphen -> underscore)');
  assert.match(seg, /REJECT: "var\(--down\)"/, 'REJECT must be red, not defaulted');
  assert.match(seg, /TEST_OK: "var\(--blue\)"/, 'TEST-OK must have its own tone');
  assert.ok(!/REJECTED: "var\(--down\)"\s*,\s*TEST_OK: "var\(--up\)"/.test(seg),
    'TEST-OK must not share KEEP green');
  assert.ok(!/DESCRIPTIVE: "var\(--up\)"/.test(seg),
    'an unscored DESCRIPTIVE run must not share KEEP green');
  assert.match(seg, /return VERDICT_TONE\[n\] \|\| null/, 'an unknown verdict must return null, not a neighbour tone');
});

test('18g: an unscored run cannot be plotted on the R axis', () => {
  const seg = renderTimelineSource();
  assert.match(seg, /n !== "DESCRIPTIVE"/,
    'DESCRIPTIVE runs must be excluded from the measured axis');
  assert.match(seg, /height = scored average return/,
    'the axis must state that height means scored average return');
});
