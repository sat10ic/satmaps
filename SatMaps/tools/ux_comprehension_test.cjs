#!/usr/bin/env node
/**
 * ux_comprehension_test.cjs
 *
 * Keeps the screen header honest (V1-C, 2026-10-07, amateur-comprehension pass).
 *
 * The owner read the built artifact and said: "I don't understand the things on
 * almost all the screens, even after redesign." The fix was a per-screen decoder
 * (`words` in explore.js's SCREENS table) plus a "what to do next" line and an
 * honest "not on this screen" limit. This test stops that decoder from rotting:
 *
 *   PART A — every screen has the three fields, and the copy obeys the ASD-STE100
 *            rules the owner asked for: short sentences, active voice, one idea
 *            per sentence, no definition that uses the term it is defining.
 *   PART B — every abbreviation the comprehension audit actually finds on a route
 *            is explained by that route's decoder. Pass a sweep JSON to enable it.
 *
 * Usage:
 *   node tools/ux_comprehension_test.cjs
 *   node tools/ux_comprehension_test.cjs views/audit/ux_sweep_after/ux_screen_sweep.json
 *
 * Exit 0 on pass, 1 on any failure. No network, no engine, no artifact required
 * for PART A.
 */

'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const EXPLORE = path.join(ROOT, 'ui', 'js', 'explore.js');

let passed = 0;
let failed = 0;
const failures = [];

function check(name, ok, detail) {
  if (ok) {
    passed++;
  } else {
    failed++;
    failures.push(name + (detail ? '  [' + detail + ']' : ''));
  }
}

/* ── load the SCREENS table out of explore.js ────────────────────────────────
   explore.js is a browser IIFE that needs `document`, so the table is extracted
   textually rather than executed. It is one flat object literal, so this is a
   brace match and not a parser. If the extraction stops working, that is itself
   a failure — the test must never quietly check nothing. */
function loadScreens() {
  const src = fs.readFileSync(EXPLORE, 'utf8');
  const start = src.indexOf('const SCREENS = {');
  if (start < 0) throw new Error('SCREENS table not found in ui/js/explore.js');
  const open = src.indexOf('{', start);
  let depth = 0;
  let end = -1;
  for (let i = open; i < src.length; i++) {
    const c = src[i];
    if (c === '{') depth++;
    else if (c === '}') {
      depth--;
      if (depth === 0) { end = i; break; }
    }
  }
  if (end < 0) throw new Error('SCREENS table is not balanced');
  const literal = src.slice(open, end + 1);
  // eslint-disable-next-line no-new-func
  return new Function('return (' + literal + ');')();
}

const SCREENS = loadScreens();
const KEYS = Object.keys(SCREENS);

/* The routes the primary and secondary navigation can reach. `today` has no
   header by design (goToday removes it), so it is not in this table. */
const EXPECTED_KEYS = [
  'market', 'breadth', 'setups', 'record', 'themes', 'flow',
  'rrg', 'matrix', 'health', 'watchlist', 'lab', 'screener',
];

/* ── PART A · shape and style ──────────────────────────────────────────────── */

check('SCREENS carries exactly the reachable routes',
  KEYS.length === EXPECTED_KEYS.length && EXPECTED_KEYS.every((k) => KEYS.indexOf(k) >= 0),
  KEYS.join(','));

for (const key of KEYS) {
  const s = SCREENS[key];

  check(key + ': has a label and a purpose sentence',
    typeof s.label === 'string' && s.label.length > 0 &&
    typeof s.purpose === 'string' && s.purpose.length > 20,
    (s.label || '') + ' / ' + (s.purpose || '').slice(0, 40));

  check(key + ': has a "what to do next" line that opens with an instruction',
    typeof s.next === 'string' && s.next.indexOf('To start') === 0,
    s.next);

  check(key + ': has an honest "what is unknown" line',
    typeof s.unknown === 'string' && s.unknown.indexOf('Not on this screen') === 0,
    s.unknown);

  check(key + ': has a decoder with at least two terms',
    Array.isArray(s.words) && s.words.length >= 2,
    s.words ? String(s.words.length) : 'missing');

  /* ASD-STE100 wants SHORT sentences — at most 20 words each — not necessarily one
     sentence. Two short sentences beat one long one, so the rule is: one or two
     sentences, and no sentence over 20 words. The sentence counter splits on
     [.!?] and ignores the comma in "To start, ...", which is an adverb phrase
     inside the first sentence and not a sentence break. */
  function sentenceLens(text) {
    return String(text || '')
      .split(/[.!?]+/)
      .map((t) => t.trim())
      .filter((t) => t.length > 0)
      .map((t) => t.split(/\s+/).length);
  }

  const nextLens = sentenceLens(s.next);
  check(key + ': the "to start" line is one or two sentences, none over 20 words (STE)',
    nextLens.length >= 1 && nextLens.length <= 2 && Math.max.apply(null, nextLens) <= 20,
    nextLens.join('+') + ' words');

  const unknownLens = sentenceLens(s.unknown);
  check(key + ': the "unknown" line is one or two sentences, none over 20 words (STE)',
    unknownLens.length >= 1 && unknownLens.length <= 2 && Math.max.apply(null, unknownLens) <= 20,
    unknownLens.join('+') + ' words');

  /* A purpose sentence either states the job plainly ("This screen shows...") or
     opens with the term it is about and expands it ("RRG (Relative Rotation
     Graph) compares..."). Both are plain. A bare acronym with no expansion is not. */
  check(key + ': the purpose opens with "This" or expands its own acronym',
    /^This /.test(s.purpose) || /^[A-Z]{2,5} \(/.test(s.purpose),
    String(s.purpose).slice(0, 40));

  for (const pair of s.words || []) {
    const term = pair[0];
    const meaning = pair[1];

    check(key + ' / "' + term + '": a term is defined, not repeated',
      typeof term === 'string' && typeof meaning === 'string' && meaning.length > 10,
      String(meaning));

    /* A definition may not use its own term as a word. The one allowed case is a
       parenthetical expansion, e.g. "Relative strength (RS)" → "How a group
       performed compared with the whole market." Excluding the term's own leading
       acronym keeps that case legal. */
    const bare = String(term).replace(/\(.*?\)/g, '').trim();
    const escaped = bare.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const usesOwnTerm = bare.length > 2 &&
      new RegExp('\\b' + escaped + '\\b', 'i').test(String(meaning));
    check(key + ' / "' + term + '": the definition does not use the term it defines',
      !usesOwnTerm, String(meaning));

    const meanLens = sentenceLens(meaning);
    check(key + ' / "' + term + '": the definition is one or two sentences, none over 20 words (STE)',
      meanLens.length >= 1 && meanLens.length <= 2 && Math.max.apply(null, meanLens) <= 20,
      meanLens.join('+') + ' words');

    check(key + ' / "' + term + '": the definition does not hedge with "maybe" or "might"',
      !/\b(maybe|might|perhaps|possibly)\b/i.test(String(meaning)),
      String(meaning));
  }
}

/* ── PART A2 · the abbreviations the audit found on each route ───────────────
   These are the tokens measured in
   views/audit/ux_comprehension_after_20261007.json. Each one either disappeared
   from that screen (it is fixed in the source) or must be explained by that
   screen's decoder. A token missing from both places is a comprehension failure
   the owner would meet again. */
const MUST_BE_COVERED = {
  breadth: ['MBI', 'BEAR', 'n ='],
  setups: ['EP', 'E1', 'E2', 'E3', 'retest', 'PB', 'VCP'],
  record: ['EP', 'IPO', 'n'],
  themes: ['RS', 'pp'],
  flow: ['tray', 'window'],
  rrg: ['RRG', 'quadrant', 'momentum'],
  matrix: ['RS', 'pp'],
  health: ['stale', 'session date', 'source', 'MBI', 'IPO identity'],
  watchlist: ['watch', 'frozen', 'RS', 'pp', 'SEBI'],
  lab: ['IPO', 'EP', 'VWAP', 'ATR', 'EMA', 'source label', 'HV', 'NSE', 'P8'],
  screener: ['rule', 'match', 'catalogue', 'check'],
  market: ['traded value', 'tile size'],
};

function decoderText(key) {
  const s = SCREENS[key] || {};
  const parts = [];
  for (const pair of s.words || []) parts.push(String(pair[0]) + ' :: ' + String(pair[1]));
  return parts.join(' \n ').toLowerCase();
}

for (const key of Object.keys(MUST_BE_COVERED)) {
  const hay = decoderText(key);
  for (const token of MUST_BE_COVERED[key]) {
    check(key + ': the decoder explains "' + token + '"',
      hay.indexOf(token.toLowerCase()) >= 0,
      'not found in the ' + key + ' word list');
  }
}

/* ── PART B · every term the audit finds must be covered ──────────────────── */

const sweepPath = process.argv[2];
if (sweepPath) {
  const { analyse } = require('./ux_comprehension_audit.cjs');
  const report = analyse(sweepPath, null);

  for (const screen of report.screens) {
    const key = screen.route;
    if (key === 'today') continue;                      // no header by design
    const hay = decoderText(key);
    for (const hit of screen.buckets.acronyms) {
      for (const ac of hit.acronyms) {
        /* Accents of the same acronym were folded into the decoder on purpose:
           e.g. the masthead no longer prints "DMA" at all, and the breadth screen
           prints "50-day average". An acronym still on screen must be explained. */
        check(key + ': the audit found "' + ac + '" on screen, so the decoder must explain it',
          hay.indexOf(ac.toLowerCase()) >= 0,
          'in: ' + hit.text.slice(0, 60));
      }
    }
  }
} else {
  console.log('PART B skipped: pass a sweep JSON to check decoder coverage against a real artifact.');
}

/* ── summary ──────────────────────────────────────────────────────────────── */

console.log('');
console.log('────────────────────────────────────────────────────────────────');
console.log('ux_comprehension_test: ' + passed + ' passed, ' + failed + ' failed');
if (failed) {
  console.log('');
  for (const f of failures) console.log('  FAIL  ' + f);
}
console.log('');

process.exit(failed ? 1 : 0);
