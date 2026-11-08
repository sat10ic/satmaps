#!/usr/bin/env node
/**
 * ux_card_overlap.cjs — text-on-text overlap in the Today theme cards.
 *
 * Why this exists: the V1-C comprehension pass lengthened two strings inside the
 * Focus Zone card's meta block (the shape line and the relative-strength line).
 * A screenshot of the rebuilt artifact appeared to show the longer line crossing
 * the card's large median percentage. Appearances are not measurements, so this
 * tool measures: for every `.card-meta-line`, it reports any sibling element whose
 * bounding box intersects it by more than a 2px slop in both axes.
 *
 * Usage:
 *   node tools/ux_card_overlap.cjs <artifact.html> [out.json]
 *
 * Exit 1 if any overlap is found. Writes JSON when an out path is given.
 */

'use strict';

const fs = require('fs');
const path = require('path');

const CAND = [
  path.join(__dirname, '..', '..', '..', 'unidesk_terminal', 'node_modules', 'playwright'),
  'C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright',
];

function lp() {
  for (const c of CAND) {
    try { return require(c); } catch (e) { /* next */ }
  }
  throw new Error('playwright not found in any candidate path');
}

const artifact = process.argv[2];
const outPath = process.argv[3];
if (!artifact) {
  console.error('usage: node tools/ux_card_overlap.cjs <artifact.html> [out.json]');
  process.exit(2);
}

const MEASURE = `(() => {
  const SLOP = 2;
  const rows = [];
  for (const ln of document.querySelectorAll('.card-meta-line')) {
    const b = ln.getBoundingClientRect();
    if (b.width === 0) continue;
    const scope = ln.closest('.cardbody') || ln.parentElement;
    const hits = [];
    for (const el of scope.querySelectorAll('*')) {
      if (el === ln || ln.contains(el) || el.contains(ln)) continue;
      const t = (el.textContent || '').trim();
      if (!t || t.length > 12) continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0) continue;
      const ovx = Math.min(b.right, r.right) - Math.max(b.left, r.left);
      const ovy = Math.min(b.bottom, r.bottom) - Math.max(b.top, r.top);
      if (ovx > SLOP && ovy > SLOP) hits.push({ text: t, cls: el.className, ovx: Math.round(ovx), ovy: Math.round(ovy) });
    }
    rows.push({
      text: ln.textContent.trim(),
      box: { x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height) },
      overlaps: hits,
    });
  }
  return rows;
})()`;

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newContext({ viewport: { width: 1600, height: 1000 } }).then((c) => c.newPage());
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
  page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)));

  await page.goto('file:///' + path.resolve(artifact).replace(/\\/g, '/'));
  await page.waitForTimeout(3000);

  /* The theme cards live behind the Today screen, which is the default route. */
  const rows = await page.evaluate(MEASURE);
  const bad = rows.filter((r) => r.overlaps.length);

  const report = {
    artifact: path.resolve(artifact),
    linesMeasured: rows.length,
    linesWithOverlap: bad.length,
    overlaps: bad,
    consoleErrors: errors,
    measuredAt: new Date().toISOString(),
  };
  if (outPath) fs.writeFileSync(outPath, JSON.stringify(report, null, 1));

  console.log('artifact        : ' + report.artifact);
  console.log('meta lines      : ' + report.linesMeasured);
  console.log('lines overlapping: ' + report.linesWithOverlap);
  console.log('console errors  : ' + errors.length);
  for (const r of bad.slice(0, 12)) {
    console.log('  "' + r.text.slice(0, 62) + '"');
    for (const o of r.overlaps.slice(0, 3)) console.log('      over "' + o.text + '" (' + o.cls + ') ' + o.ovx + 'x' + o.ovy + 'px');
  }
  if (outPath) console.log('wrote ' + outPath);

  await browser.close();
  process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error('probe failed: ' + e.message); process.exit(2); });
