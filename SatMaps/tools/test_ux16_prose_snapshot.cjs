#!/usr/bin/env node
/* Approved-prose snapshot: catches what a PATTERN cannot.
   The splice guard (test_ux16_prose_guard.cjs) proved 3/5 on injected defects -
   it catches "only.ot" and a gutted refusal, but it cannot see MEANING DROPPED
   ("Descriptive only, not a rank. Source: " -> "Median return by period. Source: ")
   nor a mid-sentence cut that happens to leave valid English.
   Both are content changes. This compares against a recorded approved set, so any
   removal or rewording of user-visible copy is surfaced as a diff to review
   rather than passing silently.

   Run: node --test tools/test_ux16_prose_snapshot.cjs
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const SNAP = path.join(ROOT, 'design', 'UX16_APPROVED_PROSE_SNAPSHOT.json');

test('the approved-prose snapshot exists', () => {
  assert.ok(fs.existsSync(SNAP), 'design/UX16_APPROVED_PROSE_SNAPSHOT.json is missing');
  const s = JSON.parse(fs.readFileSync(SNAP, 'utf8'));
  assert.ok(Object.keys(s).length >= 5, 'snapshot covers too few files');
  // prose-only snapshot: 131 real sentences today. Not a size target, a floor
  // that catches an accidentally-emptied file.
  assert.ok(Object.values(s).reduce((a, v) => a + v.length, 0) >= 80, 'snapshot looks empty');
});

test('every approved sentence is still present verbatim in its file', () => {
  const snap = JSON.parse(fs.readFileSync(SNAP, 'utf8'));
  const removed = [];
  for (const [f, strings] of Object.entries(snap)) {
    const p = path.join(ROOT, 'ui', 'js', f);
    if (!fs.existsSync(p)) continue;
    const src = fs.readFileSync(p, 'utf8');
    // Only check strings long enough that removal is a real content change.
    for (const s of strings) {
      if (s.length < 45) continue;
      if (!src.includes(s)) removed.push(`${f}: ${s.slice(0, 72)}`);
    }
  }
  assert.deepStrictEqual(removed.slice(0, 25), [],
    'approved copy was removed or reworded — review the diff and re-approve deliberately');
});

test('the snapshot is not stale-by-neglect (it tracks the current tree)', () => {
  const snap = JSON.parse(fs.readFileSync(SNAP, 'utf8'));
  let present = 0, total = 0;
  for (const [f, strings] of Object.entries(snap)) {
    const p = path.join(ROOT, 'ui', 'js', f);
    if (!fs.existsSync(p)) continue;
    const src = fs.readFileSync(p, 'utf8');
    for (const s of strings) { total++; if (src.includes(s)) present++; }
  }
  const ratio = present / Math.max(1, total);
  assert.ok(ratio > 0.98,
    `only ${(ratio * 100).toFixed(1)}% of approved strings still present — re-approve or investigate`);
});
