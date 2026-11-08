#!/usr/bin/env node
/* UX-16 prose guard: method paragraphs must not render as PRIMARY content.
   Owner 2026-10-06: "i still see a lot of text/prose/jargon, that can be
   simplified (STE100) or visualized alternately".

   Two defects this guards against, both real:
     1. a long method paragraph rendered as primary text above a result
        (app.js paintThemeWindowBump was 68 words; lab.js IPO map caption 51)
     2. a long paragraph "simplified" by truncation, which splices sentences or
        drops a stated threshold - a content change disguised as a copy edit

   A REFUSAL sentence is not prose to shorten: "No plan is available for this
   name. Loss at the stop cannot be measured." is required meaning. So the rule
   bounds length and forbids splices, but explicitly exempts absent-data copy.
*/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const FILES = ['app.js','lab.js','card.js','analyst.js','obs_facet.js','feed_health.js',
               'explain.js','screener.js','breadth_command.js','theme_analytics.js',
               'today.js','heatmap.js'];

function read(f) {
  const p = path.join(ROOT, 'ui', 'js', f);
  return fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : null;
}

// words with interpolations and tags removed, so we measure real prose
function words(t) {
  return t.replace(/\$\{[^}]*\}/g, ' X ').replace(/<[^>]+>/g, ' ')
          .replace(/\s+/g, ' ').trim().split(' ').filter(Boolean).length;
}

/* A disclosure BODY may be long. A visible primary string may not.
   Long text is allowed when it sits inside one of these, or when the node is
   created with .hidden = true / lives in a <details>. */
const DISCLOSURE_MARKERS = [
  'lab-cap-detail', 'theme-window-bump-detail', 'lab-banner-sub',
];

/* A long string is NOT primary content when it is written into a node that is
   itself hidden or collapsible. Classify by TARGET, not by length: length alone
   would push me to shorten a <summary> block, a money row, or a refusal whose
   wording is required. Sites exempted, each with its reason:
     detail.*            - the theme-rank method body behind the toggle (DEC-103)
     d.textContent       - the IPO-map caveat body behind its toggle (DEC-104)
     <summary>           - a collapsed disclosure summary, not primary prose
     innerHTML with a <b> - a money row: Entry / stop / possible loss are all
                            values a trader must see together, not prose
     famNote             - "Reference only - not a validated edge" plus its own
                            sample size. This is the SAFETY qualifier on a
                            historical stat; removing it would imply validation. */
const EXEMPT_TARGETS = [
  /^detail\./, /^d\.textContent/, '<summary>', 'famNote',
  // A money row: Entry / stop / possible loss / size are four VALUES a trader
  // reads together. It is dense, not prose, and splitting it would hide risk.
  /out\.innerHTML = [`"'].*<b>/,
  // An axis caption that also names the reason the axis is empty. "R is
  // unavailable because this record has no stop distance" is required meaning.
  /axis\.textContent/,
];

function isDisclosureContext(line) {
  if (DISCLOSURE_MARKERS.some(m => line.includes(m))) return true;
  return EXEMPT_TARGETS.some(re => (re instanceof RegExp ? re.test(line) : line.includes(re)));
}

const offenders = [];
const splices = [];

for (const f of FILES) {
  const src = read(f);
  if (!src) continue;
  const lines = src.split('\n');

  lines.forEach((line, i) => {
    if (/(?:title|aria-label|placeholder)\s*=/.test(line)) return;  // tooltips may be technical
    // Disclosure bodies are often assigned several lines AFTER the marker
    // (marker declares the node, a later line writes its text), so look at a
    // small window of context rather than the single line.
    const ctx = lines.slice(Math.max(0, i - 6), i + 2).join('\n');
    if (isDisclosureContext(line) || isDisclosureContext(ctx)) return;
    // single-line literals
    for (const m of line.matchAll(/(?:textContent|innerHTML)\s*=\s*["'`]([^"'`]{12,600})["'`]/g)) {
      const txt = m[1];
      const w = words(txt);
      if (w >= 24) offenders.push({ f, line: i + 1, w, text: txt.slice(0, 90) });
    }
    // A splice can only occur in PLAIN double-quoted prose. Template literals
    // interleave code with text, so a camelCase token there is a variable
    // (exclusiveMin, drawCls, ageTxt) - never a truncation artefact.

    // A splice can only hide in PROSE. Match the quoted STRING, not the whole
    // line: an earlier version screened the line for `{}=` and so skipped every
    // assignment (`note.textContent = "..."` always contains `=`), which is why
    // three injected defects all passed. Screen the captured string instead, and
    // only reject lines that are unambiguously code rather than a string build.
    const sm = /"([^"]{25,400})"/.exec(line);
    if (!sm) return;
    const t = sm[1];
    if (/[(){};=<>|\\`$]/.test(t)) return;   // the STRING itself is code-ish
    if (words(t) < 5) return;

    // PROSE GATE. A splice lives inside a real sentence, so the string must contain
    // one: a capitalised word followed by a period. Ternary fragments
    // (", model.fields.length ? x : ") and property lists ("reason: OFF.reason")
    // have no sentence and are therefore never subject to the check below. This is
    // a structural test, not a word list, so it does not need extending per site.
    if (!/\b[A-Z][a-z]{2,}[^.]*\./.test(sm[1])) return;

    // THE ACTUAL DEFECT, tested positively rather than by accumulating exclusions.
    // A truncation splice is: a complete lowercase word, a period, then another
    // complete lowercase word - with no space before the period. Two whole words
    // jammed together is never valid English and never valid code.
    //
    //   "Descriptive only.ot a rank."      (period, no space, then a word)
    //   "/ATR14.stance = (last completed"  (same shape)
    //
    // Everything else is excluded by this ONE test rather than by a growing list
    // of "continue if" rules, which is what let three real defects through earlier.
    for (const j of t.matchAll(/\b([A-Za-z]{2,})\.([a-z]{2,})\b/g)) {
      // must be a real word boundary on both sides, and the period must not be
      // part of a number, a file name, a version, or a dotted identifier
      const before = t.slice(Math.max(0, j.index - 4), j.index + 1);
      const after  = t.slice(j.index, j.index + j[0].length + 3);
      if (/\d$/.test(before) || /^\d/.test(j[2])) continue;      // 0.5 / v1.2
      if (/\w\.\w*_/.test(after)) continue;                    // model.generated_at
      if (/\.(js|json|csv|html|png|md|txt|py|cjs|parquet|woff2)\b/i.test(after)) continue;
      // Property access has a KNOWN-identifier shape on the left: a short local
      // (model, OFF, x, cfg) directly before the dot. A truncation splice has a
      // real English word on the left ("only.ot", "stance") whose continuation
      // is a separate word. Require the right side to be a word that is NOT a
      // bare property, i.e. it must itself be followed by a space or punctuation
      // typical of prose, and the left must not be a lone identifier of <=6 chars
      // immediately preceded by a comma/space+code context.
      if (/^\s*[,;)\]]/.test(t.slice(j.index + j[0].length))) continue;  // `a.b,` code
      if (/\b(?:model|state|data|row|p|o|cfg|opt|ctx|q|r|x|y)\$\./.test(t.slice(Math.max(0, j.index - 3)))) continue;
      splices.push({ f, line: i + 1, w: j[0], text: t.slice(Math.max(0, j.index - 26), j.index + 26) });
    }
  });
}

test('no method paragraph longer than 23 words renders as primary content', () => {
  const bad = offenders.filter(o => o.w >= 24);
  assert.deepStrictEqual(
    bad.map(o => `${o.f}:${o.line} (${o.w}w) ${o.text}`), [],
    'move long method prose behind a labelled disclosure'
  );
});

test('no prose string contains a spliced word', () => {
  assert.deepStrictEqual(
    splices.map(s => `${s.f}:${s.line} "${s.w}" in ...${s.text}...`), [],
    'a truncation that splices two sentences is a content change, not a copy edit'
  );
});

test('the disclosure pattern exists where the long prose was moved', () => {
  const app = read('app.js') || '';
  const lab = read('lab.js') || '';
  assert.match(app, /theme-window-bump-how/, 'theme-rank method needs a labelled toggle');
  assert.match(app, /aria-expanded/, 'the toggle must expose its state');
  assert.match(lab, /lab-cap-how/, 'Lab captions need a labelled toggle');
  assert.match(lab, /What this map does not show/, 'the IPO caveats need their own label');
});

test('absent-data copy is retained, not shortened away', () => {
  const app = read('app.js') || '';
  // refusals state the missing measurement AND its consequence; both parts matter
  assert.match(app, /No plan is available for this name\. Loss at the stop cannot be measured\./,
    'refusal copy must keep both the absence and its consequence');
  assert.match(app, /No supported concept is registered for this setup label\. No detector meaning is inferred\./,
    'an unregistered concept must still say no meaning is inferred');
});
