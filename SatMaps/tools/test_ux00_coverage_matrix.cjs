#!/usr/bin/env node
/* UX-00 regression — feature/indicator/control coverage matrix findings.

   Packet: design/UX_OVERHAUL_PLAN_2026-10-06.md §8 row UX-00.
   Receipt: design/UX00_COVERAGE_MATRIX_2026-10-06.md §6 (R-1) and §7.

   These tests assert BEHAVIOUR, not the text of the receipt (DEC-095 rule 2: a
   test that pins the shape of a fix re-pins the implementation). The ADR Max
   block is executed as real JS against fixture rows, so the assertions hold
   whether the source is written with a ternary or a helper.

   Run: node --test tools/test_ux00_coverage_matrix.cjs
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const app = fs.readFileSync(path.join(ROOT, 'ui', 'js', 'app.js'), 'utf8');
const appLines = app.split('\n');

/* Pull the ADR Max block out of app.js and run it for real.
   Locate it by its own identifiers, not by line number - line numbers drift. */
function adrmaxBlock() {
  const i = appLines.findIndex((l) => /const\s+_amax\s*=/.test(l));
  if (i < 0) throw new Error('no d-adrmax writer block in app.js');
  let j = i;
  while (j < appLines.length && !/^\s*\}\s*\}\s*$/.test(appLines[j])) j++;
  if (j >= appLines.length) throw new Error('ADR Max block never closes');
  /* The block opens with `{` on its first line, so drop only the two element
     declarations - NOT the whole line. Deleting the line took the opening brace
     with it and left the extracted body with one extra `}` (SyntaxError:
     Unexpected token '}'), so every assertion in this file silently failed to
     even parse its fixture. Keep the brace, let the harness declare the ids. */
  const body = appLines.slice(i, j + 1).join('\n')
    .replace(/const\s+_amax\w*\s*=\s*document\.getElementById\([^)]*\);?/g, '');
  if (/^\s*\}/m.test(body.slice(body.indexOf('\n'))) && !/const\s/.test(body)) {
    throw new Error('extracted ADR Max body looks unbalanced');
  }
  return body.replace(/document\.getElementById/g, 'GET');
}

/* The block reads document.getElementById(...), so hand it stub elements that
   record what was written. */
function runAdrmax(r) {
  const els = {};
  const mk = () => ({ textContent: '', title: '', hidden: false });
  const GET = (id) => (els[id] || (els[id] = mk()));
  const src = adrmaxBlock();
  const fn = new Function('r', 'GET',
    'const _amax = GET("d-adrmax"); const _amaxVis = GET("d-adrmax-visible"); ' + src);
  fn(r, GET);
  return els;
}

const NOTE = 'only 3 green sessions in window (need 4)';

test('UX-00 R-1: ADR Max absence shows the producer\'s own reason', () => {
  const els = runAdrmax({ adrmax: null, adrmaxNote: NOTE });
  assert.match(els['d-adrmax-visible'].textContent, /Not available/);
  assert.ok(els['d-adrmax-visible'].textContent.includes(NOTE),
    'the producer note must be shown verbatim, not paraphrased: got ' +
    els['d-adrmax-visible'].textContent);
  assert.ok(els['d-adrmax-visible'].title.includes(NOTE),
    'the title must carry the reason too');
});

test('UX-00 R-1: ADR Max absent with NO reason stays unavailable (never invented)', () => {
  for (const r of [{ adrmax: null }, { adrmax: null, adrmaxNote: '' },
                   { adrmax: null, adrmaxNote: '   ' }, { adrmax: null, adrmaxNote: null }]) {
    const els = runAdrmax(r);
    assert.strictEqual(els['d-adrmax-visible'].textContent, 'unavailable',
      'expected plain unavailable, got ' + els['d-adrmax-visible'].textContent);
    assert.ok(!/Not available/.test(els['d-adrmax-visible'].textContent));
  }
});

test('UX-00 R-1: a measured ADR Max renders the value and never the note', () => {
  const els = runAdrmax({ adrmax: 11.37, adrmaxNote: NOTE, thrustRange: true });
  assert.match(els['d-adrmax-visible'].textContent, /11\.37/);
  assert.match(els['d-adrmax-visible'].textContent, /thrust range/);
  assert.ok(!els['d-adrmax-visible'].textContent.includes('Not available'));
  assert.ok(!els['d-adrmax-visible'].textContent.includes(NOTE),
    'the note must not leak into the measured case');
  // the hidden compat hook keeps its own legacy formatting
  assert.strictEqual(els['d-adrmax'].textContent, '11.37% · THRUST');
});

test('UX-00 R-1: zero is a measurement, not an absence', () => {
  // adrmax 0 would be a real published limit; it must not take the refusal path
  const els = runAdrmax({ adrmax: 0 });
  assert.match(els['d-adrmax-visible'].textContent, /0% of price/);
});

test('UX-00: adrmaxPct / rangeVsAdrMax remain UNPUBLISHED to the UI (OPEN item pinned)', () => {
  /* The matrix found these two measured on ~2584/2602 rows with no UI read at
     all. Surfacing them is UX-03's indicator-coverage work, not this packet's.
     This test exists so that when someone does surface them, the change is a
     deliberate, visible act with the OPEN item closed - not silent drift. */
  const dir = path.join(ROOT, 'ui', 'js');
  const offenders = [];
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.js') && !x.includes('.bak'))) {
    const t = fs.readFileSync(path.join(dir, f), 'utf8');
    for (const field of ['adrmaxPct', 'rangeVsAdrMax']) {
      const re = new RegExp('\\.\\s*' + field + '\\b|\\[\\s*["\']' + field + '["\']\\s*\\]');
      if (re.test(t)) offenders.push(`${f}:${field}`);
    }
  }
  assert.deepStrictEqual(offenders, [],
    'these fields are now read by UI - close the UX-00 OPEN item in the receipt ' +
    'and this assertion instead of deleting it: ' + offenders.join(', '));
});

test('UX-00: the visible ADR Max / reactor-history hosts are in the VISIBLE shell, not the hidden compat block', () => {
  /* CARD-01's exact failure: a real value written into an element that lived
     only in a display:none block, so it was computed, published and never seen.
     Assert each host is declared BEFORE the compat block begins. Anchoring on the
     compat block's own marker (id="tradeplan") matters: shell.html contains many
     display:none elements - hidden screens, collapsed panels - and slicing from
     the FIRST one would call half the visible shell hidden. */
  const shell = fs.readFileSync(path.join(ROOT, 'ui', 'html', 'shell.html'), 'utf8');
  const compatAnchor = shell.indexOf('id="tradeplan"');
  assert.ok(compatAnchor > 0, 'compat block anchor id="tradeplan" not found');
  const compatStart = shell.lastIndexOf('style="display:none;"', compatAnchor);
  assert.ok(compatStart > 0 && compatStart < compatAnchor,
    'could not locate the start of the display:none compat block');

  for (const id of ['d-adrmax-visible', 'd-reactor-strip']) {
    const at = shell.indexOf(`id="${id}"`);
    assert.ok(at > 0, `${id} is missing from shell.html entirely`);
    assert.ok(at < compatStart,
      `${id} (offset ${at}) sits at or after the display:none compat block ` +
      `(offset ${compatStart}) - it would be computed and never seen`);
  }
});