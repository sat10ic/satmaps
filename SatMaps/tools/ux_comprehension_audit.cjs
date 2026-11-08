#!/usr/bin/env node
/**
 * ux_comprehension_audit.cjs
 *
 * Reads a ux_screen_sweep.json produced by tools/ux_screen_sweep.cjs and scores
 * the visible reading order for comprehension hazards: unexplained acronyms,
 * all-caps block labels, middle-dot meta chains, arrow links, and bare
 * unexplained percentages.
 *
 * Usage:
 *   node tools/ux_comprehension_audit.cjs <sweep.json> [out.json]
 *
 * Output: per-screen hazard buckets with the exact offending strings, plus a
 * totals table. Display-only tooling; reads no engine state.
 */

'use strict';

const fs = require('fs');
const path = require('path');

const ACRONYMS = [
  'DMA', 'MBI', 'EP', 'IPO', 'RRG', 'XP', 'NH', 'NL', 'RS', 'RSI', 'ATR',
  'VWAP', 'OI', 'PCR', 'MOC', 'EMA', 'SMA', 'PCR', 'PE', 'PB', 'EPS', 'CMP',
  'FII', 'DII', 'MFI', 'OBV', 'ADX', 'CVD', 'IV', 'HV', 'HVOL', 'MDA',
  'PCR', 'SPAN', 'MARK', 'CMP', 'NSE', 'BSE', 'SEBI', 'ASM', 'GSM', 'T2T',
];

const ALL_CAPS_RE = /^(?=.*[A-Z])(?:[A-Z0-9][A-Z0-9 %/&+\-'’.,]*)$/;
const ARROW_RE = /[→⟶➜]|(?:\s›\s)|(?:→)/;
const DOT_RE = /·/g;

function isCapsLabel(t) {
  if (!t) return false;
  const s = t.trim();
  if (s.length < 3) return false;
  if (!ALL_CAPS_RE.test(s)) return false;
  // Must contain at least two letters to count as a label.
  if ((s.match(/[A-Z]/g) || []).length < 2) return false;
  return true;
}

/* An acronym is a hazard when the reader has to go and find out what it means.
 * The standard English way to do that in place is a parenthesised expansion —
 * "Episodic Pivot (EP)", "Market breadth index (MBI)". That pattern explains
 * itself, so it is not counted. This was added after the first run flagged every
 * one of those phrases as a hazard and buried the real gaps underneath them.
 * A BARE acronym ("EP baseline rate", "+8.2pp RS") is still counted, which is the
 * signal this audit exists to produce. */
function acronymHits(t) {
  if (!t) return [];
  const found = [];
  for (const a of ACRONYMS) {
    const re = new RegExp('(^|[^A-Za-z0-9])' + a + '([^A-Za-z0-9]|$)');
    if (!re.test(t)) continue;
    const expandedInPlace = new RegExp('\\(' + a + '\\)').test(t);
    if (expandedInPlace) continue;
    found.push(a);
  }
  return found;
}

function chainDots(t) {
  if (!t) return 0;
  const m = t.match(DOT_RE);
  return m ? m.length : 0;
}

function analyse(sweepPath, outPath) {
  const raw = JSON.parse(fs.readFileSync(sweepPath, 'utf8'));
  const screens = raw.screens || [];
  const perScreen = [];

  for (const s of screens) {
    const items = s.firstViewport || [];
    const buckets = {
      all_caps_labels: [],
      acronyms: [],
      meta_chains: [],
      arrow_links: [],
      bare_percent: [],
    };
    const seen = new Set();

    for (const it of items) {
      const t = (it.t || '').trim();
      if (!t) continue;
      const key = t;
      if (seen.has(key)) continue;
      seen.add(key);

      if (isCapsLabel(t) && !/^\d/.test(t)) buckets.all_caps_labels.push(t);

      const ac = acronymHits(t);
      if (ac.length) buckets.acronyms.push({ text: t, acronyms: ac });

      if (chainDots(t) >= 2) buckets.meta_chains.push(t);

      if (ARROW_RE.test(t)) buckets.arrow_links.push(t);

      if (/^-?\d+(\.\d+)?%$/.test(t)) buckets.bare_percent.push(t);
    }

    const hazardCount =
      buckets.all_caps_labels.length +
      buckets.acronyms.length +
      buckets.meta_chains.length +
      buckets.arrow_links.length +
      buckets.bare_percent.length;

    perScreen.push({
      route: s.route,
      visibleItems: items.length,
      hazardCount,
      buckets,
    });
  }

  const report = {
    source: path.resolve(sweepPath),
    artifact: raw.artifact,
    screenedAt: new Date().toISOString(),
    screens: perScreen,
    totals: perScreen.reduce(
      (acc, s) => {
        acc.visibleItems += s.visibleItems;
        acc.hazardCount += s.hazardCount;
        for (const k of Object.keys(s.buckets)) acc.byBucket[k] = (acc.byBucket[k] || 0) + s.buckets[k].length;
        return acc;
      },
      { visibleItems: 0, hazardCount: 0, byBucket: {} }
    ),
  };

  if (outPath) fs.writeFileSync(outPath, JSON.stringify(report, null, 1));
  return report;
}

function main() {
  const [, , sweepPath, outPath] = process.argv;
  if (!sweepPath) {
    console.error('usage: node tools/ux_comprehension_audit.cjs <sweep.json> [out.json]');
    process.exit(2);
  }
  const r = analyse(sweepPath, outPath);

  console.log('=== UX comprehension hazards (visible reading order) ===');
  console.log('artifact: ' + r.artifact);
  console.log('');
  for (const s of r.screens) {
    const b = s.buckets;
    console.log(
      [
        s.route.padEnd(10),
        ('hazards=' + String(s.hazardCount)).padEnd(11),
        ('caps=' + b.all_caps_labels.length).padEnd(9),
        ('acronym=' + b.acronyms.length).padEnd(12),
        ('chains=' + b.meta_chains.length).padEnd(11),
        ('arrows=' + b.arrow_links.length).padEnd(11),
        ('pct=' + b.bare_percent.length),
      ].join(' ')
    );
  }
  console.log('');
  console.log('totals: ' + JSON.stringify(r.totals));
  if (outPath) console.log('wrote ' + outPath);
}

if (require.main === module) main();

module.exports = { analyse };
