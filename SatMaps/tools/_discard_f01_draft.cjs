const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const APP = path.join(__dirname, '..', 'ui', 'js', 'app.js');
const LAB = path.join(__dirname, '..', 'ui', 'js', 'lab.js');
const LEVELS = path.join(__dirname, '..', 'ui', 'js', 'levels.js');

const app = fs.readFileSync(APP, 'utf8');
const lab = fs.readFileSync(LAB, 'utf8');
const levels = fs.readFileSync(LEVELS, 'utf8');

/* ── F-01 ─ refusal classification must read the real contract ────────────────
   The audit found ui/js/app.js testing lv.refused for Ready/Almost/Not tradeable,
   but levels.js never returns a `refused` property - it returns refuseKind (a
   string) and stopBand === "refuse". `!lv.refused` was therefore ALWAYS true,
   so a refused-but-computable row was classified by entryState alone and never
   landed in the refusal bucket. */
test('levels.js does not define a boolean `refused` field (the caller bug premise)', () => {
  // If levels.js ever adds one, this test SHOULD fail so the contract is revisited.
  const returnsBlock = levels.slice(levels.lastIndexOf('return {'));
  assert.ok(
    !/^\s*refused\s*[:,]/m.test(returnsBlock),
    'levels.js now exposes a `refused` field - revisit the F-01 fix deliberately'
  );
});

test('levels.js exposes stopBand with the "refuse" value', () => {
  assert.match(levels, /refuseKind\s*!==\s*null\s*\)\s*stopBand\s*=\s*"refuse"/,
    'levels.js must mark a refusal via stopBand = "refuse"');
});

test('no UI caller tests a non-existent .refused property', () => {
  const offenders = [];
  for (const f of fs.readdirSync(path.join(__dirname, '..', 'ui', 'js')).filter(x => x.endsWith('.js'))) {
    const src = fs.readFileSync(path.join(__dirname, '..', 'ui', 'js', f), 'utf8');
    src.split('\n').forEach((line, i) => {
      // ignore prose in comments that merely explain the fix
      const code = line.replace(/\/\/.*$/, '');
      if (/\blv\w*\.refused\b|\bplan\w*\.refused\b/.test(code)) offenders.push(`${f}:${i + 1}`);
    });
  }
  assert.deepStrictEqual(offenders, [], `stale .refused reads at ${offenders.join(', ')}`);
});

test('Ready/Almost/Not-tradeable all classify refusal the same way', () => {
  // each of the three buckets must key on stopBand, not on entryState alone
  const ready = app.match(/lv\.stopBand !== "refuse" && \(lv\.entryState === "at"/);
  const almost = app.match(/lv\.stopBand !== "refuse" && \(lv\.entryState === "below"/);
  const refused = app.match(/return !lv \|\| lv\.stopBand === "refuse"/);
  assert.ok(ready, 'ready tab must exclude stopBand === "refuse"');
  assert.ok(almost, 'almost tab must exclude stopBand === "refuse"');
  assert.ok(refused, 'not-tradeable tab must catch stopBand === "refuse"');
});

/* The behaviour the audit asked to be reproduced: an invalid-settings refusal
   whose entryState is at/extended/below must appear ONLY in the refusal bucket. */
test('REGRESSION: refused rows are bucketed by refusal, not by entryState', () => {
  const mkFilter = (re) => {
    const m = app.match(re);
    assert.ok(m, `could not locate filter source for ${re}`);
    return new Function('computeLevels', 'resolveEntryStyle', `return (eligibleRows, curTab) => {
      const eligibleRows_ = eligibleRows;
      return eligibleRows_.filter((r) => { ${m[1]} });
    }`);
  };
  // Grab the three predicate bodies verbatim from the real file.
  /* Capture only up to the predicate's own `return ...;` - a trailing `})` from
     the filter() call would make the eval a syntax error. */
  const bodies = [
    /eligibleRows\.filter\(\(r\) => \{([\s\S]*?lv\.entryState === "at"[\s\S]*?;)\s*\}\)/,
    /eligibleRows\.filter\(\(r\) => \{([\s\S]*?lv\.entryState === "below"[\s\S]*?;)\s*\}\)/,
    /eligibleRows\.filter\(\(r\) => \{([\s\S]*?return !lv \|\| lv\.stopBand === "refuse";[\s\S]*?;)\s*\}\)/,
  ].map((re) => {
    const m = app.match(re);
    assert.ok(m, `predicate body not found for ${re}`);
    return m[1];
  });

  const computeLevels = () => ({
    // a refused row: refusal present, yet its entry state is perfectly eligible
    entryState: 'at', stopBand: 'refuse', refuseReason: 'the stop is wider than allowed',
    shares: 0, stopPct: 9.9,
  });
  const run = (body) => new Function('computeLevels', 'resolveEntryStyle',
    `const DATA={regime:{regime:'TREND'}}; const regName='TREND'; return (r)=>{ ${body} }`)(
      computeLevels, () => 'E1');

  const readyBody = bodies[0], almostBody = bodies[1], refuseBody = bodies[2];
  const row = { s: 'X' };

  assert.strictEqual(run(readyBody)(row), false, 'a refused row must NOT be Ready');
  assert.strictEqual(run(almostBody)(row), false, 'a refused row must NOT be Almost');
  assert.strictEqual(run(refuseBody)(row), true, 'a refused row MUST be Not tradeable');

  // and the non-refused control still buckets normally
  const okCompute = () => ({ entryState: 'at', stopBand: 'normal', shares: 10 });
  const runOk = new Function('computeLevels', 'resolveEntryStyle',
    `const DATA={regime:{regime:'TREND'}}; const regName='TREND'; return (r)=>{ ${readyBody} }`)(okCompute, () => 'E1');
  assert.strictEqual(runOk(row), true, 'a non-refused row at entry must stay Ready');
});

/* ── F-02 ─ an un-timestamped surge must not be labelled "AFTER NEWS" ───────── */
test('lab.js does not emit an unconditional AFTER NEWS axis label', () => {
  const line = lab.split('\n').find(l => /"AFTER NEWS"/.test(l));
  assert.ok(line, 'the AFTER NEWS label should still exist in some form');
  assert.ok(!/"AFTER NEWS"\s*\)\s*;/.test(line.trim()),
    'AFTER NEWS must be conditional on news not being missing');
});

test('F-02: the axis label branches on newsMissing', () => {
  assert.match(lab, /model\.newsMissing\s*\?\s*"AFTER THE SURGE"\s*:\s*"AFTER NEWS"/,
    'the after-axis must say AFTER THE SURGE when no filing date exists');
});

test('F-02: news-missing states stay explicit in the model', () => {
  assert.match(lab, /newsMissing:\s*!newsDate/);
  assert.match(lab, /"NO FILING DATE · the surge is the observation"/);
});

/* ── F-03 ─ missing/invalid must not read as a computed zero ────────────────── */
test('F-03: refused plans do not present a bare zero as a real result', () => {
  const ok = app.includes('stopBand === "refuse"');
  assert.ok(ok, 'app.js must branch on refusal before presenting size values');
  // a refused plan must surface the reason, not a silent 0
  assert.match(app, /stopBand === "refuse" \? String\(lv\.refuseReason/,
    'a refused plan must show refuseReason instead of only a zero size');
});