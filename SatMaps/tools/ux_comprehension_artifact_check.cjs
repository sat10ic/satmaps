#!/usr/bin/env node
/**
 * ux_comprehension_artifact_check.cjs
 *
 * Verifies the BUILT artifact — the file the user actually opens — against the
 * V1-C comprehension pass. Source-level tests prove the files are right; this
 * proves the strings reached the bundle, which is a different question: the build
 * inlines ui/js, ui/css and ui/html into one HTML file, and a change that never
 * gets inlined is a change the user never sees.
 *
 * Usage:
 *   node tools/ux_comprehension_artifact_check.cjs views/staging/<artifact>.html
 *
 * PASS/FAIL per string. Exit 1 on any failure.
 */

'use strict';

const fs = require('fs');
const path = require('path');

const artifact = process.argv[2];
if (!artifact) {
  console.error('usage: node tools/ux_comprehension_artifact_check.cjs <artifact.html>');
  process.exit(2);
}

const buf = fs.readFileSync(artifact);
const html = buf.toString('utf8');

/* The artifact carries the UI as escaped template text inside <script> blocks in
   places, so a literal check has to accept both the raw and the HTML-escaped form.
   Normalising once keeps every expectation readable. */
function unescaped(s) {
  return s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>');
}
const flat = unescaped(html);

/* The artifact inlines app.css, hero.css, shell.html and every ui/js file RAW, so it
   carries the source comments too. Those comments QUOTE the old strings — "this used
   to read 'BREADTH COMMAND'" — which made every `absent` assertion report a false
   failure on the first run: the six "STILL THERE" hits were all the pass's own
   explanatory prose, and the rendered copy was correct underneath them.
   A negative check is about what the user can read, so comments are removed before
   it. Positive checks keep the full text: a comment may legitimately prove a fact is
   still sourced somewhere. */
function stripComments(s) {
  return s
    .replace(/\/\*[\s\S]*?\*\//g, ' ')
    .replace(/<!--[\s\S]*?-->/g, ' ');
}
const flatNoComments = stripComments(flat);

let pass = 0;
let fail = 0;
const failures = [];

function present(label, needle) {
  const ok = flat.indexOf(unescaped(needle)) >= 0;
  if (ok) pass++; else { fail++; failures.push('MISSING  ' + label + '  :: ' + needle); }
}

function absent(label, needle) {
  const ok = flatNoComments.indexOf(unescaped(needle)) < 0;
  if (ok) pass++; else { fail++; failures.push('STILL THERE  ' + label + '  :: ' + needle); }
}

/* ── 1 · the masthead pulse captions (visible on every screen) ───────────── */
present('pulse: market state caption', '>Market state<');
present('pulse: market state explains BEAR', 'BEAR means 40% or fewer eligible stocks are above their own 50-day average price');
present('pulse: breadth energy caption', '>Breadth energy<');
present('pulse: risers minus fallers caption', '>Risers minus fallers<');
present('pulse: 50-day average caption', '>Above 50-day average<');
present('pulse: 50-day average title', 'Share of names that trade above their own 50-day average price');
present('pulse: open risk caption', '>Open risk vs your limit<');
present('pulse: surveillance caption', '>Surveillance<');
present('pulse: surveillance says a flag is not a signal', 'A flag is a thing to look at. It is not a signal to trade.');
present('pulse: the surveillance state word is sentence case', 'sentenceCaseState(String(sur.label');
absent('pulse: the SHOUTED state word is gone from the chip', 'UNAVAILABLE</span>');
present('pulse: aria label in plain words', 'Market pulse: market state, breadth energy, risers minus fallers');

/* ── 2 · the screen header (purpose + next + limit + decoder) ────────────── */
present('header: decoder element', 'xp-words');
present('header: next line class', 'xp-next');
present('header: unknown line class', 'xp-unknown');
present('header: decoder summary counts the terms', 'Words on this screen (');
present('header: lab decoder explains HV', 'High volume: today');
present('header: lab decoder explains NSE', 'The National Stock Exchange of India');
present('header: lab decoder explains P8', 'The name of one exit rule in the tool');
present('header: lab decoder explains VWAP', 'Volume-weighted average price');
present('header: health decoder explains IPO identity', 'How the tool decides that a new listing really is an IPO');
present('header: watchlist decoder explains SEBI', 'The Securities and Exchange Board of India');
present('header: flow decoder explains the ribbon RS pill', 'Relative strength: how that group or stock performed');
present('header: setups decoder explains the row stamp', 'PB is a pullback, SQ a squeeze, SX a setup');
present('header: market map says what to do first', 'To start, pick a tile to open that stock');
present('header: lab names its own limit', 'Not on this screen: finished answers');

/* ── 3 · the middle-dot meta chains the audit flagged ───────────────────── */
present('today: moves header is sentences', 'moves, as of');
present('today: moves header keeps the pinned disclosure', 'Observed, not validated.');
present('today: moves header glosses what that means', 'These are readings the tool took, not results it has tested.');
absent('today: the old middle-dot chain is gone', 'moves · as of');
present('today: E3 plan line is a sentence', 'Buy only at');
present('today: E3 plan line names the order type', 'a limit order at that price');
absent('today: the bare E3 code is gone from the row', 'E3 retest entry at ');
present('levels: E3 note is sentences', 'Buy level:');
present('levels: E3 note states the condition', 'comes back down to');
present('levels: E3 note names the order type', 'Use a limit order at that price.');
present('levels: the pinned short label survives', 'E3 retest entry (fixed buy price)');
present('breadth: session range reads as a sentence', 'recorded sessions, from ');
absent('breadth: the arrow date range is gone', ' sessions · 2025-09-22 → ');
present('breadth: DMA expanded in the waffle readouts', 'Above 50-day average');
present('breadth: the screen title is sentence case', 'text: "Market breadth"');
absent('breadth: BREADTH COMMAND is gone', 'BREADTH COMMAND');
present('flow: corner line is sentences', 'rows shown. ');
present('flow: corner line names the dots', 'drawn as dots.');
present('flow: corner line names the trays', 'in the trays.');
present('flow: left-out breakdown is count-first', 'with no group name');
present('flow: band text is a sentence', 'Press Esc to clear the range.');
absent('flow: the old middle-dot corner chain is gone', '" plotted \u00b7 "');
present('screener: tree head is sentences', 'Your rule, in order. Every part below is editable.');
present('screener: the check wording replaced validator', 'The check found ');
absent('screener: the old middle-dot tree head is gone', 'Rule tree · editable');

/* ── 4 · the tape band (visible on most screens) ─────────────────────────── */
present('tape: baseline summary expands EP', 'Episodic pivot baseline rate');
present('tape: regime words joined by english', 'In a BEAR market with a stable breadth reading');
absent('tape: the BEAR middle-dot compound is gone', 'In BEAR·STABLE');

/* ── 5 · the explain registry (hover copy) ──────────────────────────────── */
present('copy: baserate gloss expands EP', 'how episodic pivot (EP) setups like tonight');
present('copy: method gloss is sentences', 'An episodic pivot setup succeeds when the close three sessions after the pivot is still above the pivot trigger.');

/* ── 6 · the band rule reaches Health and Watchlist ─────────────────────── */
present('css: health joins the work-screen band rule', 'html[data-screen="health"] #band-tape');
present('css: watchlist joins the work-screen band rule', 'html[data-screen="watchlist"] #rank-strips');
present('css: the header decoder layout ships', '.explore-purpose .xp-wordlist');
/* Market map is the default primary tab in the default (signal) theme. The header
   must reach it: before this pass a signal-theme rule hid the whole header there. */
present('css: the map caption is still hidden as the genuine duplicate',
  '.is-explore-map #map > .view-caption');
absent('css: the signal theme no longer hides the whole header on Market map',
  '.is-explore-map #explore-purpose,');

/* ── 6b · the second pass: pills, chains, and the half-migrated plan line ── */
absent('themes: the build consumed the {hot_theme_pills} placeholder', '{hot_theme_pills}');
present('themes: the ribbon pill is plain', ' vs market</span>');
present('themes: the ribbon pill explains its volume multiple', 'x usual volume</span>');
absent('themes: the ribbon pill no longer says pp RS', 'pp RS</span>');
absent('themes: the ribbon pill no longer says x Vol', 'x Vol</span>');
/* The staleness proof, and the reason this check exists at all: the ribbon used to
   ship eight hard-coded pills from a previous session ("Printing Inks +35.2pp RS").
   The first pill's target must now be the FIRST theme in the artifact's own payload,
   which is what the builder computes and what the ribbon is supposed to show. */
{
  const payloadFirst = flat.match(/"themes":\[\{"name":"((?:[^"\\]|\\.)*)"/);
  const ribbonFirst = flat.match(/class="themeribbon"[\s\S]{0,4000}?<div class="themepill" data-target="card-([^"]*)"/);
  const want = payloadFirst ? payloadFirst[1] : null;
  const got = ribbonFirst ? ribbonFirst[1] : null;
  const ok = !!want && !!got && unescaped(got) === unescaped(want);
  if (ok) pass++;
  else { fail++; failures.push('RIBBON SHOWS STALE DATA  the first ribbon pill must be the payload\'s own top theme  :: want=' + JSON.stringify(want) + ' got=' + JSON.stringify(got)); }
}
present('today: theme meta names relative strength in full', 'relative strength ');
present('today: theme meta joins its clauses with english', 'vs market, reactor activity ');
present('today: the theme line describes its three windows', 'the line below shows the 1-day, 5-day and 20-day change');
absent('today: the old middle-dot RS line is gone', '20-day on the RS line below');
present('setups: the tonight line is sentences', 'Tonight: ');
present('setups: the regime clause is a sentence', ' The market is ');
absent('setups: the old middle-dot tonight chain is gone', ' ready \u00b7 ');
absent('setups: the regime arrow is gone', ' \u2192 40% or fewer');
present('drawer: the plan line is sentences', ' Possible loss \u20b9');
/* Scoped to the drawer's exact old form. The broad needle " shares \u00b7 possible loss"
   also matches the Focus Zone card's ALIGNED `SIZE    \u2026` readout, which keeps its
   middle dots on purpose: it is a fixed-column block, not prose. That block is listed
   under KNOWN OPEN below rather than asserted here. */
absent('drawer: the half-migrated plan chain is gone',
  'shares \u00b7 possible loss \u20b9${paRupees(lv.riskRupees)} if stop hits');
/* The needle has to name the Focus Zone line itself. " shares. Possible loss \u20b9" is
   not enough: the drawer plan line (card.js, the other surface this pass fixed)
   produces the same fragment, so a bare needle passed on the wrong renderer during
   development. This one carries the Focus Zone line's own expression. */
present('fz card: the size line is sentences',
  ' if the stop hits. \u20b9${Math.round(lv.shares * lv.entryPrice)');
present('fz card: the refusal line is a sentence', 'No size \u2014 ');
present('lab: the heading drops the mockup reference number', 'Lab overview: ');
absent('lab: the visible 18a prefix is gone', '`18a \u00b7 LAB OVERVIEW');
present('reference: the artboard id is still 18a', 'addArtboard(root, "18a"');
present('copy: the drawer keeps the plan-size inputs line', 'planSizingInputsLine');

/* ── 7 · nothing disappeared that must not ─────────────────────────────── */
present('keep: E3 code still published for the engine', '"E3"');
present('keep: the refusal copy for a missing plan', 'No plan; no stop check is available.');
present('keep: the surveillance feed wording survives where it is a feed', 'Surveillance feed');

/* Items this pass knowingly leaves in place. They are reported, never counted as
   passes: a check that hides a known-open item is worse than no check. */
const KNOWN_OPEN = [
  'ui/js/card.js  "SIZE    \u2026" \u2014 the Focus Zone aligned readout keeps middle dots because it is a fixed-column block, not prose.',
  'ui/js/app.js   the `18a`-style artboard ids and the row family stamps (PB/SQ/SX/VCP/BASE/ACT) keep their codes on screen; the meaning is in the title attribute and in the screen decoder.',
  'ui/html/shell.html  the icon-token pass (__ICON:name:size__) runs at build time, so shell.html itself carries no tokens; tools/icons_test.cjs expects \u2265\u226540 in the source and fails on that, pre-existing.',
];

console.log('artifact: ' + path.resolve(artifact) + '  (' + Math.round(buf.length / 1024) + ' KB)');
console.log('');
console.log('────────────────────────────────────────────────────────────────');
console.log('ux_comprehension_artifact_check: ' + pass + ' passed, ' + fail + ' failed');
if (fail) {
  console.log('');
  for (const f of failures) console.log('  ' + f);
}
console.log('');
console.log('KNOWN OPEN (reported, not counted as pass):');
for (const k of KNOWN_OPEN) console.log('  - ' + k);
console.log('');
process.exit(fail ? 1 : 0);
