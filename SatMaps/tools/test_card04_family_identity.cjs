#!/usr/bin/env node
/* CARD-04 regression: setup-family identity must not fabricate event evidence.
   Source: design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md -> "Stock-card
   comprehension and ChartForge NSE reference addendum".

   The audit executed scFamilyKey from current source and recorded:
     FLAT_BASE -> EP, BASE_ON_BASE -> EP, REACTOR -> EP, VCP -> SX, EP -> EP,
     IPO_FLAG -> IPO
   The first three are wrong. EP is an EVENT claim (a news-backed event); a flat
   base, a base-on-base and unusual traded volume are price-structure/activity
   descriptions. Labelling them EP asserted an event the row never carried.

   Run: node --test tools/test_card04_family_identity.cjs
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const card = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'card.js'), 'utf8');
const css = fs.readFileSync(path.join(ROOT, 'ui', 'css', 'hero.css'), 'utf8');

/* Extract the real scFamilyKey from source and eval it, exactly as the auditor
   did. Testing a copy would test the copy. */
const m = card.match(/function scFamilyKey\(r\)\s*\{([\s\S]*?)\n\}/);
assert.ok(m, 'could not extract scFamilyKey from ui/js/card.js');
const scFamilyKey = new Function(`${m[0]}; return scFamilyKey;`)();

/* The audit's own table. Expectations corrected per the brief:
   "Separate cohort, event evidence, structure and entry setup.
    Non-event flat/base/activity fixtures must not acquire EP." */
const CASES = [
  { setups: [], planFamily: 'FLAT_BASE', expect: 'BASE' },
  { setups: [], planFamily: 'BASE_ON_BASE', expect: 'BASE' },
  { setups: [], planFamily: 'REACTOR', expect: 'ACT' },
  { setups: [], planFamily: 'HVC', expect: 'BASE' },
  { setups: ['VCP'], planFamily: '', expect: 'VCP' },
  { setups: [], planFamily: 'EP', expect: 'EP' },
  { setups: [], planFamily: 'IPO_FLAG', expect: 'IPO' },
  { setups: [], planFamily: 'SQUEEZE', expect: 'SQ' },
  { setups: [], planFamily: 'PULLBACK', expect: 'PB' },
  { setups: ['SOME_UNKNOWN_SETUP'], planFamily: '', expect: 'SX' },
  { setups: [], planFamily: '', expect: null },
];

test('CARD-04: structure/activity tags never acquire EP', () => {
  for (const c of CASES) {
    assert.strictEqual(scFamilyKey(c), c.expect,
      `${c.planFamily || c.setups.join('+')} -> ${scFamilyKey(c)}, expected ${c.expect}`);
  }
});

test('CARD-04: the three audited mislabels are fixed specifically', () => {
  assert.notStrictEqual(scFamilyKey({ setups: [], planFamily: 'FLAT_BASE' }), 'EP');
  assert.notStrictEqual(scFamilyKey({ setups: [], planFamily: 'BASE_ON_BASE' }), 'EP');
  assert.notStrictEqual(scFamilyKey({ setups: [], planFamily: 'REACTOR' }), 'EP');
});

test('CARD-04: a real EP still classifies as EP', () => {
  for (const fam of ['EP', 'EP_DELAYED', 'EP_EVENT', 'DAY1_EP']) {
    assert.strictEqual(scFamilyKey({ setups: [], planFamily: fam }), 'EP', `${fam} must stay EP`);
  }
});

test('CARD-04: the audit source no longer folds BASE/ACT into EP', () => {
  // the exact faulty line must be gone
  assert.ok(!/blob\.indexOf\("FLAT_BASE"\) >= 0 \|\| blob\.indexOf\("REACTOR"\) >= 0\) return "EP"/.test(card),
    'the faulty EP fallthrough is still present');
  // EP must be gated behind explicit event evidence, checked by BEHAVIOUR above
  // (asserting the regex source string here would just re-pin the implementation)
  assert.match(card, /const hasEventEvidence =/,
    'EP classification must be gated on an explicit event-evidence test');
});

test('CARD-04: EP token matching survives underscore compounds and rejects substrings', () => {
  // `\bEP\b` cannot see the EP inside EP_DELAYED because `_` is a word char;
  // the implementation uses an explicit lookaround instead.
  for (const fam of ['EP', 'EP_DELAYED', 'EP_EVENT', 'DAY1_EP', 'DELAYED_EP']) {
    assert.strictEqual(scFamilyKey({ setups: [], planFamily: fam }), 'EP',
      `${fam} must classify as EP`);
  }
  // words that merely CONTAIN the letters "ep" must not become event setups
  for (const fam of ['DEEP_PULLBACK', 'SWEEP', 'KEEP', 'FOOTPRINT', 'STEP']) {
    assert.notStrictEqual(scFamilyKey({ setups: [], planFamily: fam }), 'EP',
      `${fam} must not be classified as an event`);
  }
});

test('CARD-04: every emitted key has a glyph rule (no unstyled badge)', () => {
  const keys = new Set(CASES.map(c => c.expect).filter(Boolean));
  for (const k of keys) {
    const cls = 'sc-fam-' + k.toLowerCase();
    assert.ok(css.includes('.' + cls),
      `no CSS rule for ${cls} — the glyph would render unstyled`);
  }
});

test('CARD-04: each key label states its evidence type', () => {
  assert.match(card, /VCP: "VCP — price drops get smaller"/);
  assert.match(card, /BASE: "BASE — price structure"/);
  assert.match(card, /ACT: "ACTIVITY — traded value"/);
  assert.match(card, /EP: "EP — response to an evidenced event"/);
  assert.match(card, /IPO: "IPO — new listing"/);
});

test('CARD-04: no identity is signalled by colour alone', () => {
  // every family key renders its own letter via scEsc(k), so the glyph text is
  // always present even where the colour is subtle (BASE/ACT are paper-on-ink)
  assert.match(card, /sc-fam-\$\{k\.toLowerCase\(\)\}" title="\$\{scEsc\("setup family: " \+ label\)\}" data-fam="\$\{scEsc\(k\)\}"/);
  assert.match(css, /\.sc-fam-base \{[^}]*color: #18140C/);
  assert.match(css, /\.sc-fam-act \{[^}]*color: #18140C/);
});