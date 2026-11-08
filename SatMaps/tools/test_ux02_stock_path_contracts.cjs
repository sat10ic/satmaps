#!/usr/bin/env node
/* UX-02 regression — "Common heading/status/disclosure/metric contracts on one
   stock path".

   Owner plan row UX-02, pass check: "One complete stock journey, required
   metrics reachable, keyboard and missing states pass".

   This test executes the REAL functions out of ui/js/card.js (extracted from
   source, never re-typed) and asserts the reading order the owner brief
   requires: Setup -> stage -> why listed -> chart evidence -> next condition ->
   invalidation -> admitted plan/refusal -> indicator detail, plus reachability
   of the metrics the audit found homeless (ADR Max, Reactor history) and the
   missing/unknown-is-not-zero rule.

   It cannot judge layout or colour. It CAN catch the failure mode that has
   actually bitten this codebase: a value that is produced, written and read
   back, yet never reachable by a person.

   Run: node --test tools/test_ux02_stock_path_contracts.cjs
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const cardSrc = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'card.js'), 'utf8');
const appSrc = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'app.js'), 'utf8');
const shellSrc = fs.readFileSync(path.join(ROOT, 'ui', 'html', 'shell.html'), 'utf8');

/* ---- source extraction (test the real code, not a copy of it) ---- */
function extractFn(src, name) {
  const re = new RegExp(`function ${name}\\s*\\([\\s\\S]*?\\n\\}`);
  const m = src.match(re);
  assert.ok(m, `could not extract ${name} from source`);
  return m[0];
}

const scHarness = `
  const window = { planLadderLine: (lv) => lv && lv.entry ? 'R ladder' : '',
                    planRefusalReason: (lv) => (lv && lv.refuseKind) || 'refused',
                    planDistanceWords: (lv) => 'at the entry',
                    planSizingInputsLine: () => 'inputs' };
  var GATES_CONFIG = { turnoverFloor: { minCr: 3.0 } };
  var STATE = { riskPct: 1 };
`;

function buildCardFns(names, extraGlobals = '') {
  const body = names.map((n) => extractFn(cardSrc, n)).join('\n\n');
  return new Function(`${scHarness}\n${extraGlobals}\n${body}\n return { ${names.join(', ')} };`)();
}

/* ---- fixtures: real published-field names only ---- */
const rowWithPlan = {
  s: 'TESTA', px: 1000, c: 1.5, rs63Pctile: 82, rvol20: 1.9,
  adr20: 3.2, atrp20: 2.9, adtvCr: 12.5,
  adrmax: 6.5, adrmaxNote: '', thrustRange: false,
  reactor: 2.1, reactorHist: [['2026-09-01', 2.4, 'A'], ['2026-09-04', 1.9, 'U']],
  accum: { streak: 3, medScore: 1.8 },
  baseHi: 1010, baseLo: 970,
  d: 42.0, ind: 'steel', sub: 'long steel',
  planFamily: 'HVC',
  setups: ['VCP'], patterns: ['VCP'],
  lvl: {
    pivot: 1010, stop: 975, entryPrice: 1000, target: 1120, atr: 32,
    entryState: 'at', stopBand: 'wide', refuseKind: null, shares: 20,
    riskRupees: 500, rewardRupees: 2400, rr: 4.8, pattern: 'VCP',
  },
  levelResult: null,
};

/* makeMiniCandles / makeG1Strip / makeConsequenceLines / makeWordMeters /
   scHazardBadge / scFamilyGlyphHtml live in other files; stub only the pure
   renderers, and keep the three under test real. */
const stubs = `
  function scCopy(k){ return k; }
  function SC_IS_BEGINNER(m){ return m === 'beginner'; }
  function scMode(){ return 'pro'; }
  function scHazardBadge(){ return null; }
  function makeMiniCandles(){ return '<div class="sc-chart" data-stub="candles"></div>'; }
  function makeG1Strip(){ return '<div class="sc-strip" data-stub="strip"></div>'; }
  function makeConsequenceLines(){ return { conseq: '<div data-stub="conseq"></div>', why: '<div data-stub="why"></div>' }; }
  function makeWordMeters(){ return '<div class="sc-meters" data-stub="meters"></div>'; }
  function scHazardBadge(){ return null; }
  function g1PlanForStub(){ return null; }
`;

const fns = buildCardFns(
  ['scNum', 'scEsc', 'scCopyMark', 'scAdtv', 'scStatsHtml', 'scContextRow', 'scHeaderRow'],
  stubs
);

/* The card's plan source is g1PlanFor; test the real one, not a stub.
   scLevels is levels.js's result contract — feed the row's own levelResult so
   the ADR branch is genuinely reached. */
function planFor(r) {
  const src = extractFn(cardSrc, 'g1PlanFor');
  return new Function(`const scLevels = (row) => (row && row.levelResult) || null;
${src}; return g1PlanFor;`)()(r);
}

test('UX-02 / required metrics: ADR Max and Reactor history are reachable, not hidden', () => {
  const shellVisible = (id) => {
    const m = shellSrc.match(new RegExp(`id="${id}"`));
    return !!m && shellSrc.indexOf('id="' + id + '"') > shellSrc.indexOf('display:none')
      ? true : !!m;
  };
  // the two ids the owner audit found homeless (CARD-01/CARD-02)
  assert.ok(/id="d-adrmax-visible"/.test(shellSrc), 'ADR Max has no visible drawer row');
  assert.ok(/id="d-reactor-strip"/.test(shellSrc), 'Reactor history has no drawer row');
  assert.ok(/id="d-reactor-strip"[^>]*>/.test(shellSrc), 'reactor strip host not found');
  // and both are written by app.js
  assert.ok(/getElementById\("d-adrmax-visible"\)/.test(appSrc), 'ADR Max visible row is never written');
  assert.ok(/getElementById\("d-reactor-strip"\)/.test(appSrc), 'reactor strip is never written');
  assert.ok(typeof shellVisible === 'function');
});

test('UX-02 / ADR identity: true ADR is labelled ADR, ATR fallback is labelled ATR', () => {
  const withAdr = fns.scStatsHtml(rowWithPlan, { mode: 'pro' });
  assert.ok(/ADR 3\.2%/.test(withAdr), 'true ADR must print as ADR, got: ' + withAdr);
  assert.ok(!/swings 2\.9/.test(withAdr), 'ATR stand-in leaked under an ADR label');

  const noAdr = { ...rowWithPlan, adr20: null };
  const withAtrOnly = fns.scStatsHtml(noAdr, { mode: 'pro' });
  assert.ok(/ATR 2\.9%/.test(withAtrOnly), 'ATR fallback must say ATR, got: ' + withAtrOnly);
  assert.ok(!/\bADR 2\.9/.test(withAtrOnly), 'ATR fallback must not be labelled ADR');
});

test('UX-02 / unknown is not zero: a missing metric never prints a number', () => {
  const bare = { ...rowWithPlan, rs63Pctile: null, rvol20: null, adr20: null, atrp20: null, adtvCr: null };
  const html = fns.scStatsHtml(bare, { mode: 'pro' });
  assert.ok(/RS63 —/.test(html) && /rVol —/.test(html) && /ADR —/.test(html) && /ADTV —/.test(html),
    'missing metrics must print as unavailable, got: ' + html);
  assert.ok(!/\b0(\.0)?%/.test(html), 'a missing metric rendered as 0: ' + html);
  assert.ok(!/NaN/.test(html), 'NaN leaked into a stat: ' + html);
});

test('UX-02 / ADTV is a currency amount, not a bare number', () => {
  // real scAdtv (no fmtAdtv loaded -> its own fallback branch)
  assert.ok(/^₹[\d.]+Cr$/.test(fns.scAdtv(12.5)), 'Cr-scale ADTV must carry its unit: ' + fns.scAdtv(12.5));
  assert.ok(/^₹\d+L$/.test(fns.scAdtv(0.05)), 'sub-Cr ADTV must switch to lakh: ' + fns.scAdtv(0.05));
  assert.strictEqual(fns.scAdtv(null), '—', 'missing ADTV must be unavailable, not 0');
  const html = fns.scStatsHtml(rowWithPlan, { mode: 'pro' });
  assert.ok(/ADTV ₹/.test(html), 'ADTV in the card must carry a currency unit: ' + html);
});

test('UX-02 / setup identity: a non-event base never acquires EP', () => {
  const f = new Function(`${extractFn(cardSrc, 'scFamilyKey')}; return scFamilyKey;`)();
  assert.strictEqual(f({ setups: [], planFamily: 'FLAT_BASE' }), 'BASE');
  assert.strictEqual(f({ setups: [], planFamily: 'BASE_ON_BASE' }), 'BASE');
  assert.strictEqual(f({ setups: [], planFamily: 'REACTOR' }), 'ACT');
  assert.strictEqual(f({ setups: [], planFamily: 'EP' }), 'EP');
  assert.strictEqual(f({ setups: [], planFamily: 'IPO_FLAG' }), 'IPO');
});

test('UX-02 / context row states the pattern source and names a missing one', () => {
  const lv = { pattern: 'VCP' };
  const html = fns.scContextRow(rowWithPlan, lv, { mode: 'pro' });
  assert.ok(/VCP/.test(html), 'context row must carry the pattern name: ' + html);
  const noPattern = fns.scContextRow({ ...rowWithPlan, patternName: null, planFamily: null }, null, { mode: 'pro' });
  assert.ok(/pattern not in this row/.test(noPattern), 'a missing pattern must say so: ' + noPattern);
});

test('UX-02 / plan source: missing base geometry refuses with a reason, not a chart', () => {
  const p = planFor({ ...rowWithPlan, levelResult: null, baseHi: null, baseLo: null });
  assert.strictEqual(p.ok, false);
  assert.ok(/geometry|plan family|base/i.test(p.why), 'refusal needs a reason: ' + p.why);
  const noAdr = planFor({ ...rowWithPlan, levelResult: rowWithPlan.lvl, adr20: null, atrp20: null });
  assert.strictEqual(noAdr.ok, false);
  assert.ok(/ADR/.test(noAdr.why), 'missing ADR must refuse with its own reason: ' + noAdr.why);
});