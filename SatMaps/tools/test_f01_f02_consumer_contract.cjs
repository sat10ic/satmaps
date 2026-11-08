#!/usr/bin/env node
/* Regression tests for the FULL-TOOL AUDIT findings F-01, F-02, F-03.
   Source: design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md -> "Additional source
   and meaning findings".

   Run: node --test tools/test_f01_f02_consumer_contract.cjs
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const app = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'app.js'), 'utf8');
const lab = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'lab.js'), 'utf8');
const levels = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'levels.js'), 'utf8');
const appLines = app.split('\n');

/* Extract a filter predicate body by locating its opening `filter((r) => {` and
   reading forward to the block's own `return <expr>;`. Line-slicing is used
   deliberately: a regex over this 200 KB file was fragile and twice produced a
   syntax error in the harness rather than in the product. */
/* Locate a filter predicate by the `curTab === "<name>"` branch that owns it,
   NOT by a hard-coded line number. Line numbers drift every time an unrelated
   block is edited upstream, which made this suite fail on a false alarm after a
   theme-card change far from app.js:4957. */
function predicateForTab(tabName) {
  const idx = appLines.findIndex((l) => l.includes('curTab === "' + tabName + '"'));
  if (idx < 0) throw new Error('no branch for curTab === "' + tabName + '"');
  let i = idx;
  while (i < appLines.length && !/eligibleRows\s*=\s*eligibleRows\.filter/.test(appLines[i])) i++;
  if (i >= appLines.length) throw new Error('no filter under ' + tabName);
  for (let j = i + 1; j < appLines.length; j++) {
    if (/^\s*return\b.*;\s*$/.test(appLines[j])) {
      return appLines.slice(i + 1, j + 1).join('\n');
    }
  }
  throw new Error('no return found for ' + tabName);
}

function buildPredicate(body) {
  return new Function(
    'computeLevels',
    'resolveEntryStyle',
    `"use strict";
     const regName = "TREND";
     const DATA = { regime: { regime: regName } };
     return function (r) {
       ${body}
     };`
  );
}

/* ══ F-01 ═ refusal classification used a property that does not exist ════════
   Audit: "ui/js/app.js:4960,4965,4970 tests lv.refused for Ready/Almost/
   Not tradeable. The shared level result uses refuseKind."
   levels.js exposes refuseKind (a string) and stopBand === "refuse"; it never
   returns a boolean `refused`. So `!lv.refused` was ALWAYS true and a
   refused-but-computable row was classified by entryState alone — it could
   never reach the refusal bucket. */
test('F-01 premise: levels.js exposes no boolean `refused` field', () => {
  const ret = levels.slice(levels.lastIndexOf('return {'));
  assert.ok(
    !/^\s*refused\s*[:,]/m.test(ret),
    'levels.js now returns a `refused` field — revisit the F-01 fix on purpose'
  );
});

test('F-01: levels.js marks refusal with stopBand = "refuse"', () => {
  assert.match(
    levels,
    /refuseKind\s*!==\s*null\s*\)\s*stopBand\s*=\s*"refuse"/,
    'levels.js must set stopBand = "refuse" when refuseKind is set'
  );
});

test('F-01: no shipped UI code reads a .refused property', () => {
  const dir = path.join(ROOT, 'ui', 'js');
  const offenders = [];
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.js'))) {
    fs.readFileSync(path.join(dir, f), 'utf8').split('\n').forEach((line, i) => {
      const code = line.replace(/\/\/.*$/, '').trim();
      if (/\.refused\b/.test(code)) offenders.push(`${f}:${i + 1}`);
    });
  }
  assert.deepStrictEqual(offenders, [], `stale .refused reads: ${offenders.join(', ')}`);
});

test('F-01 REGRESSION: a refused row appears ONLY in Not tradeable', () => {
  const ready = buildPredicate(predicateForTab("ready"));
  const almost = buildPredicate(predicateForTab("almost"));
  const refused = buildPredicate(predicateForTab("not-tradeable"));

  // The exact escape the audit asked to be reproduced: a refusal whose entry
  // state is otherwise perfectly eligible.
  const refusedButEligible = () => ({
    entryState: 'at',
    stopBand: 'refuse',
    refuseKind: 'settings',
    refuseReason: 'position size was not supplied',
    shares: 0,
  });
  const rce = () => 'E1';
  const row = { s: 'TEST' };

  assert.strictEqual(ready(refusedButEligible, rce)(row), false,
    'refused row must NOT appear in Ready');
  assert.strictEqual(almost(refusedButEligible, rce)(row), false,
    'refused row must NOT appear in Almost');
  assert.strictEqual(refused(refusedButEligible, rce)(row), true,
    'refused row MUST appear in Not tradeable');

  // Control: normal rows still bucket by entry state, unchanged by the fix.
  const normalAt = () => ({ entryState: 'at', stopBand: 'normal', shares: 10 });
  const normalBelow = () => ({ entryState: 'below', stopBand: 'normal', shares: 10 });
  assert.strictEqual(ready(normalAt, rce)(row), true, 'non-refused `at` row stays Ready');
  assert.strictEqual(ready(normalBelow, rce)(row), false, 'non-refused `below` row is not Ready');
  assert.strictEqual(almost(normalBelow, rce)(row), true, 'non-refused `below` row is Almost');
  assert.strictEqual(refused(normalAt, rce)(row), false, 'non-refused row is not refused');
});

test('F-01: every refusal kind lands in the refusal bucket, none in Ready', () => {
  const ready = buildPredicate(predicateForTab("ready"));
  const refused = buildPredicate(predicateForTab("not-tradeable"));
  const rce = () => 'E1';
  for (const kind of ['settings', 'width', 'illiquid', 'no-size', 'cost']) {
    for (const state of ['at', 'extended', 'below', 'wait']) {
      const lv = () => ({ entryState: state, stopBand: 'refuse', refuseKind: kind, shares: 0 });
      const row = { s: 'X' };
      assert.strictEqual(refused(lv, rce)(row), true, `${kind}/${state} must be refused`);
      assert.strictEqual(ready(lv, rce)(row), false, `${kind}/${state} must not be Ready`);
    }
  }
});

/* ══ F-02 ═ an un-timestamped surge must not claim "AFTER NEWS" ══════════════
   Audit: ui/js/lab.js emitted "AFTER NEWS" unconditionally, so a measured
   price/volume surge with no filing date implied a news anchor that does not
   exist. */
test('F-02: the after-axis label is conditional on news being present', () => {
  assert.match(
    lab,
    /model\.newsMissing\s*\?\s*"AFTER THE SURGE"\s*:\s*"AFTER NEWS"/,
    'axis label must branch on model.newsMissing'
  );
  const unconditional = lab.split('\n').filter(
    (l) => /"AFTER NEWS"\s*\)\s*;/.test(l) && !/\?/.test(l)
  );
  assert.deepStrictEqual(unconditional, [], 'an unconditional AFTER NEWS label remains');
});

test('F-02: news-missing stays explicit in the timeline model', () => {
  assert.match(lab, /newsMissing:\s*!newsDate/);
  assert.match(lab, /"NO FILING DATE · the surge is the observation"/);
});

test('F-02: timestamped, date-only and no-news states are all representable', () => {
  assert.ok(lab.includes('newsLabel: newsDate ? `NEWS RELEASED · ${newsDate}`'),
    'timestamped news state must exist');
  assert.ok(lab.includes('"NO FILING DATE · the surge is the observation"'),
    'date-only state must exist');
  assert.ok(lab.includes('"NEWS TIME MISSING · the record carries no filing date"'),
    'no-news state must exist');
});

/* ══ F-03 ═ missing/invalid must not read as a computed zero ══════════════════
   Audit: "Refused sizing can be safely non-actionable while its visual zero
   shares/zero rupees still reads as a computed result."
   Display/meaning scope only. No money-math change is authorised. */
test('F-03: a refused plan surfaces a reason instead of a bare zero', () => {
  assert.match(
    app,
    /stopBand === "refuse" \? String\(lv\.refuseReason/,
    'refused plans must display refuseReason'
  );
});

test('F-03: refusal is checked before any size is presented', () => {
  assert.ok(app.includes('stopBand === "refuse"'), 'app.js must branch on refusal');
  assert.match(app, /const executableSize = !gated && lv\.stopBand !== "refuse"/);
});