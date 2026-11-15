// Evidence lines (14 Nov 2026): shared checks for the study-finding lines the clean screens draw (web/src/views/clean/Finding.tsx).
// Every line on the page (p.cl-fnd[data-finding], .cl-ftrio-cell[data-finding]) must name a finding that exists in
// web/public/data/findings.json, carry that finding's numbers and verdict exactly, print its short sentence (the full sentence, verdict phrase and window in its hover and data-*), stay within 3 lines at 1600 and 5 at 390, draw its dot in
// the verdict's colour role (teal = shown to make money, amber = no advantage shown, neutral grey otherwise), and never state a verdict
// phrase stronger than the finding's. Used by verify_<screen>_clean.cjs and verify_findings.cjs. Writes nothing.
const fs = require('node:fs');
const path = require('node:path');
const FJ = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'findings.json'), 'utf8'));
const SHOWN = 'shown to make money', BEATS = 'beats a random stock; not shown to make money', NONE = 'no advantage shown';
const RANK = { not_measured: 0, [NONE]: 1, [BEATS]: 2, [SHOWN]: 3 };
const ROLE = { [SHOWN]: 'teal', [NONE]: 'amber', [BEATS]: 'neutral', not_measured: 'neutral' };
const sq = (s) => String(s || '').replace(/\s+/g, ' ').trim();
/* the strongest verdict phrase a text states ("not shown to make money" is not a claim of "shown to make money") */
const strongest = (t) => { const s = String(t || '').replace(/not (been )?shown to make money/g, ''); return /shown to make money/.test(s) ? SHOWN : /beats a random stock; not shown/.test(t) ? BEATS : /no advantage shown/.test(t) ? NONE : 'not_measured'; };

async function readLines(page) {
  return page.evaluate(() => {
    const role = (c) => { const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return 'none'; const [r, g, b] = m[1].split(/[ ,/]+/).filter(Boolean).map(Number).map((v) => v / 255);
      const mx = Math.max(r, g, b), mn = Math.min(r, g, b), ch = mx - mn; if (ch < 0.1) return 'neutral'; let h; if (mx === r) h = ((g - b) / ch) % 6; else if (mx === g) h = (b - r) / ch + 2; else h = (r - g) / ch + 4; h = (h * 60 + 360) % 360;
      return h >= 155 && h <= 200 ? 'teal' : h >= 20 && h <= 50 ? 'amber' : 'other'; };
    return [...document.querySelectorAll('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]')].filter((e) => e.getClientRects().length).map((e) => {
      const trio = e.closest('.cl-ftrio'), dot = e.querySelector('.cl-fnd-dot');
      const lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.45, cs = getComputedStyle(e), pad = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom);
      return { id: e.dataset.finding, mode: e.dataset.mode || (trio ? 'trio' : 'line'), verdict: e.dataset.verdict, numbers: e.dataset.numbers, window: e.dataset.window, text: e.textContent, title: e.title || '',
        lines: trio ? 0 : Math.round((e.getBoundingClientRect().height - pad) / lh), trioTitle: trio ? trio.title : '', trioHeadLines: trio ? Math.round(trio.querySelector('.cl-ftrio-h').getBoundingClientRect().height / (parseFloat(getComputedStyle(trio.querySelector('.cl-ftrio-h')).lineHeight) || 18)) : 0,
        head: trio ? trio.querySelector('.cl-ftrio-h').textContent : '', trioWindow: trio ? trio.dataset.window : '', dot: dot ? role(getComputedStyle(dot).backgroundColor) : 'none',
        card: (e.closest('[data-el]') || {}).dataset ? e.closest('.dc-card, .dc-head')?.dataset?.el || (e.closest('.dc-head') ? 'HEAD' : '') : '' };
    });
  });
}

/** run every evidence-line check on an open page; `want` = finding ids (or "trio:<TYPE>") that must be on it */
async function checkFindings(page, check, tag, want = []) {
  const L = await readLines(page), F = FJ.findings;
  check(L.length > 0, `${tag}evidence lines: ${L.length} study-finding lines drawn`, L.length);
  for (const w of want) check(w.startsWith('trio:') ? L.some((x) => x.mode === 'trio' && x.id.startsWith(`type_${w.slice(5)}_`)) : L.some((x) => x.id === w), `${tag}evidence line ${w} present`);
  const bad = (fn) => L.filter((x) => !fn(x)).map((x) => `${x.id} (${x.mode})`);
  let b = bad((x) => !!F[x.id]); check(!b.length, `${tag}every evidence line names a finding in findings.json`, b);
  const ok = L.filter((x) => F[x.id]);
  b = ok.filter((x) => JSON.stringify(JSON.parse(x.numbers || 'null')) !== JSON.stringify(F[x.id].numbers)).map((x) => x.id); check(!b.length, `${tag}every evidence line carries its finding's numbers exactly`, b);
  b = ok.filter((x) => x.verdict !== F[x.id].verdict).map((x) => x.id); check(!b.length, `${tag}every evidence line carries its finding's verdict`, b);
  /* window (replaces "the window is printed on the line", 15 Nov 2026: lines now print the short sentence; coverage moves, it is not
     removed): the window sits in the line's data-window and in its hover title, and LAB prints it on its face (verify_findings.cjs) */
  b = ok.filter((x) => (x.mode === 'trio' ? x.trioWindow !== F[x.id].window || !sq(x.trioTitle).includes(F[x.id].window) : x.window !== F[x.id].window || !sq(x.title).includes(F[x.id].window))).map((x) => x.id);
  check(!b.length, `${tag}every evidence line carries its window in data-window and in its hover`, b);
  b = ok.filter((x) => x.mode !== 'trio' && !sq(x.title).includes(sq(F[x.id].headline))).map((x) => x.id);
  check(!b.length, `${tag}every evidence line carries the full sentence in its hover`, b);
  /* length: at most 3 rendered lines at 1600 px, at most 5 at 390 px */
  const W = page.viewportSize().width, maxL = W <= 500 ? 5 : 3;
  b = ok.filter((x) => (x.mode === 'trio' ? x.trioHeadLines > maxL : x.lines > maxL)).map((x) => [x.id, x.mode === 'trio' ? x.trioHeadLines : x.lines]);
  check(!b.length, `${tag}every evidence line renders in at most ${maxL} lines at ${W} px`, b);
  b = ok.filter((x) => { const f = F[x.id]; if (x.mode === 'trio') { const n = f.numbers; const sg = (v) => `${v < 0 && Number(Math.abs(v).toFixed(2)) !== 0 ? '−' : '+'}${Math.abs(v).toFixed(2)}`;
    return !(sq(x.text).includes(f.state) && sq(x.text).includes(sg(n.net_per_trade)) && sq(x.text).replace(/,/g, '').includes(String(n.trades)) && sq(x.text).includes(sg(n.excess_per_day)) && sq(x.text).includes(f.verdict)); }
    return !sq(x.text).includes(sq(x.mode === 'note' ? f.note : f.short)) || (f.verdict !== 'not_measured' && x.mode === 'line' && !sq(x.title).includes(f.verdict)); }).map((x) => x.id);
  check(!b.length, `${tag}every evidence line prints its finding's short sentence (numbers from findings.json), the verdict phrase in its hover`, b);
  b = ok.filter((x) => x.dot !== ROLE[F[x.id].verdict]).map((x) => [x.id, x.dot, F[x.id].verdict]); check(!b.length, `${tag}verdict dot colour role matches the verdict phrase`, b);
  b = ok.filter((x) => RANK[strongest(x.text)] > RANK[F[x.id].verdict]).map((x) => x.id); check(!b.length, `${tag}no evidence line states a verdict stronger than its finding's`, b);
  return L;
}
/** the same line-length check at another width (390 px): opens nothing, measures the page given */
async function checkLineLength(page, check, tag) {
  const L = (await readLines(page)).filter((x) => FJ.findings[x.id]), W = page.viewportSize().width, maxL = W <= 500 ? 5 : 3;
  const b = L.filter((x) => (x.mode === 'trio' ? x.trioHeadLines > maxL : x.lines > maxL)).map((x) => [x.id, x.mode === 'trio' ? x.trioHeadLines : x.lines]);
  check(L.length > 0 && !b.length, `${tag}every evidence line renders in at most ${maxL} lines at ${W} px (${L.length} lines)`, b);
  return L;
}
module.exports = { FJ, checkFindings, checkLineLength, strongest, RANK, readLines };
