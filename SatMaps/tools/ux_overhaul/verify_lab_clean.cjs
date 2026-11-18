// LAB, clean look (12 Nov 2026): the native build (web/src/views/lab/LabClean.tsx) must show the same datapoints as the classic face
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// (LabV2Face, which verify_lab.cjs checks). This script renders both looks, compares them value by value, then checks the clean page's
// own rules (every card present, no classic class or monospace type outside the explain card, plain words, 12 px minimum, time window
// beside every "N of M", repeated text marked, no horizontal overflow at 390, no page error).
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_lab_clean.cjs
// Writes nothing.
//
// INVENTORY of the classic face (#lab, 8 Nov 2026 payload) and where each item lives on the clean face:
//  top    honesty line (LB-HON, shared component)                                                                  -> same component above main
//  band   "Mood: <m> for small and mid caps (<word>)" + hover detail (effective state, small_mid_state, phase)    -> LC-MOOD-SMALL (+ same text as title)
//         "large caps <m> (<word>)"                                                                                -> LC-MOOD-LARGE
//         ribbon: 120 sessions (40 at small widths), mood + phase per cell, today outlined; legend                 -> LC-RIBBON (always 120), legend
//  hero   "Nothing is proven yet: 0 of 45 ideas passed the live test; 1 failed it live."                          -> LC-HERO; tiles LC-T-PROVEN / LC-T-FAILED / LC-T-TESTING
//         edge pointer "Backtest since 2020: K of N setup-and-market cells have an edge." + hover                 -> tile LC-T-EDGE (+ same hover on its wrapper)
//  B1     four rungs PROVEN / PROMISING / UNTESTED / CONTRADICTED with counts; one square per lane (hover each);
//         marks: paper entries waiting, history study said no, studied in history; scope words; legend            -> LC-LADDER: one dot per lane (same hovers), data-rung, data-mark, data-waiting;
//                                                                                                                     the four rung counts as step groups + tiles; LC-PICK readout; LC-FAILED callouts
//         paper race: since date, scored / waiting / unscorable bar, best idea k of 20 needed, hover (frozen, ledgers) -> LC-PAPER: LC-RACE (same hover, same data), per-lane waiting bars
//  B2     lane x mood strip: per decision lane 3 cells (word, n, mean label, likely range, thin when n<20, hover);
//         rows with no drawable cell collapsed into one named line (+hover); live-ledger row (last 40 trades per mood);
//         today column outlined; scope toggle "this state"/"all states" (dims other moods); studies-to date; units -> LC-MOOD: same rows, cells (same titles), LC-MOOD-EMPTY, Seg scope, sub
//  B3     study forest: one row per study: plain name, average dot, likely range, family dots (hover each),
//         count-only result, verdict word, case count, row hover (question, numbers, prereg hash, file); axis      -> LC-STUDIES: rows grouped by question (same titles, words, counts, family hovers)
//  B4     brake sentence + rule hover; since date; dumbbell per day type (label, trades, all-history and last-40
//         averages, likely range, hover); "x lately"; rolling strike-window line (dates, now); foot counted/records/voided + definition hover
//                                                                                                                  -> LC-LEDGER: LC-BRAKE, rows, LC-CURVE, LC-LEDGER-FOOT; tile LC-T-DIP
//  foot   explainer line; nine drawers (edge table, lanes, studies, ledger, engine, feeds, pullback, registry, more research);
//         LAB > Retired (8 retired views)                                                                         -> LC-MORE (drawers and Retired reused as-is), LC-EXPLAIN
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const nums = (s) => ((s || '').replace(/−/g, '-').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const sq = (s) => String(s || '').replace(/\s+/g, ' ').trim();

(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#lab', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=LC-LADDER-STEPS] .lc-dot', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LC-LADDER-STEPS] .lc-dot'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=LC-MOOD-ROWS] [data-row]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LC-MOOD-ROWS] [data-row]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=LC-LEDGER-ROWS] [data-day]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LC-LEDGER-ROWS] [data-day]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=LC-T-EDGE] b', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LC-T-EDGE] b'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=LB2-LADDER][data-total]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LB2-LADDER][data-total]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=LB2-LEDGER][data-rows]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LB2-LEDGER][data-rows]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=LB2-EDGEPTR]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=LB2-EDGEPTR]'), String(e).slice(0, 160))); }
    await p.waitForTimeout(1200); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().then(sq).catch(() => '');
  const attr = (p, sel, a) => p.locator(sel).first().getAttribute(a).catch(() => null);
  check(await C.locator('[data-screen=lab-clean] main[data-el=LC]').count() === 1 && await A.locator('main.lb2').count() === 1 && await C.locator('main.lb2').count() === 0, 'each look renders its own component');
  check(await C.locator('[data-el=LB-HON]').count() === 1, 'honesty line present in the clean look');

  // ---- band
  const small = await A.evaluate(() => { const e = document.querySelector('[data-el=LB2-HEAD-SMALL] .hover-term'); const c = e.cloneNode(true); c.querySelector('.hover-card')?.remove(); return { t: c.textContent, d: e.querySelector('.hover-card span')?.textContent || '' }; });
  check(small.t.length > 0 && sq(small.t) === await txt(C, '[data-el=LC-MOOD-SMALL]'), 'small/mid mood headline = classic', [small.t]);
  check(small.d.length > 0 && small.d === await attr(C, '[data-el=LC-MOOD-SMALL]', 'title'), 'mood hover detail (effective state, phase) = classic', [small.d]);
  check((await txt(A, '[data-el=LB2-HEAD-LARGE]')) === (await txt(C, '[data-el=LC-MOOD-LARGE]')), 'large-cap mood line = classic');
  const ribA = await A.$$eval('[data-el=LB2-BAND] [data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', ((/\bph-(\S+)/.exec(x.className) || [])[1] || 'none').toLowerCase(), x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=LC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, (x.dataset.phase || 'none').toLowerCase(), x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood history: same 120 sessions, mood and phase each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);

  // ---- hero, tiles from the ladder
  const heroA = await txt(A, '[data-el=LB2-HERO]');
  check(heroA.length > 0 && heroA === await txt(C, '[data-el=LC-HERO]'), 'headline sentence = classic', [heroA]);
  const rungA = Object.fromEntries(await A.$$eval('[data-el=LB2-LADDER] [data-rung]', (e) => e.map((r) => [r.dataset.rung, Number(r.dataset.count)])));
  const total = Number(await attr(A, '[data-el=LB2-LADDER]', 'data-total'));
  check(J(nums(await txt(C, '[data-el=LC-T-PROVEN] b'))) === J([rungA.PROVEN, total]), 'tile proven = PROVEN rung of all ideas', [rungA, total]);
  check(J(nums(await txt(C, '[data-el=LC-T-FAILED] b'))) === J([rungA.CONTRADICTED]), 'tile failed live = CONTRADICTED rung');
  check(J(nums(await txt(C, '[data-el=LC-T-TESTING] b'))) === J([rungA.UNTESTED + rungA.PROMISING, total]) && nums(await txt(C, '[data-el=LC-T-TESTING] .dc-tile-s'))[0] === rungA.PROMISING, 'tile still being tested = UNTESTED + PROMISING rungs (promising named)');
  const ptrA = await txt(A, '[data-el=LB2-EDGEPTR]'), [, keepA, cellsA] = nums(ptrA);
  check(J(nums(await txt(C, '[data-el=LC-T-EDGE] b'))) === J([keepA, cellsA]) && (await attr(A, '[data-el=LB2-EDGEPTR]', 'title')) === (await attr(C, '.lc-tilewrap', 'title')), 'tile backtest edge cells (and hover) = classic pointer', [ptrA]);

  // ---- 1 ladder: every lane, same hover, same rung and marks
  const sqA = await A.$$eval('[data-el=LB2-LADDER] [data-rung] .lb2-sq[data-lane]', (e) => e.map((s) => ({ id: s.dataset.lane, rung: s.closest('[data-rung]').dataset.rung, mark: (/\bm-(history-no|history-studied)\b/.exec(s.className) || [])[1] || '', wait: s.classList.contains('is-wait'), title: s.title })));
  const sqC = await C.$$eval('[data-el=LC-LADDER-STEPS] .lc-dot', (e) => e.map((s) => ({ id: s.dataset.lane, rung: s.dataset.rung, mark: s.dataset.mark, wait: Number(s.dataset.waiting || 0) > 0, title: s.title, step: s.closest('[data-step]').dataset.step })));
  const byId = (xs) => Object.fromEntries(xs.map((x) => [x.id, x]));
  const mA = byId(sqA), mC = byId(sqC);
  check(sqA.length === total && sqC.length === total && Object.keys(mA).every((k) => mC[k]), `ladder: one dot per idea (${total})`, [sqA.length, sqC.length]);
  for (const k of ['rung', 'mark', 'wait', 'title']) check(Object.keys(mA).every((id) => J(mA[id][k]) === J(mC[id] && mC[id][k])), `ladder: ${k} per idea = classic`, Object.keys(mA).filter((id) => J(mA[id][k]) !== J(mC[id] && mC[id][k])).slice(0, 3).map((id) => [id, mA[id][k], mC[id] && mC[id][k]]));
  const stepOk = sqC.every((s) => ({ PROVEN: ['proven'], PROMISING: ['promising'], CONTRADICTED: ['failed'], UNTESTED: ['idea', 'studied', 'paper'] }[s.rung] || []).includes(s.step));
  check(stepOk, 'ladder: each dot sits on a step inside its classic rung (proven, promising, failed live; idea/studied/paper = untested)');
  const stepCounts = await C.$$eval('[data-el=LC-LADDER-STEPS] [data-step]', (e) => Object.fromEntries(e.map((x) => [x.dataset.step, Number(x.dataset.count)])));
  check(stepCounts.proven === rungA.PROVEN && stepCounts.promising === rungA.PROMISING && stepCounts.failed === rungA.CONTRADICTED && stepCounts.idea + stepCounts.studied + stepCounts.paper === rungA.UNTESTED, 'ladder step counts add up to the classic rung counts', [stepCounts, rungA]);
  check((await txt(C, '[data-el=LC-LADDER] h2')).includes(`${rungA.PROVEN} of ${total} ideas are proven`), 'card 1 title states the proven count');
  const failIds = sqA.filter((s) => s.rung === 'CONTRADICTED').map((s) => s.id).sort(), noIds = sqA.filter((s) => s.mark === 'history-no').map((s) => s.id).sort();
  check(J((await C.$$eval('[data-el=LC-FAILED] p[data-lane]', (e) => e.map((x) => x.dataset.lane))).sort()) === J(failIds) && J(((await attr(C, '[data-el=LC-SAIDNO]', 'data-lanes')) || '').split(',').filter(Boolean).sort()) === J(noIds), 'failed live and "history said no" ideas named plainly in amber', [failIds, noIds]);
  // failed-live callouts state the evidence the payload holds: lab_provenance lanes[] (maturity CONTRADICTED, maturitySource live) ->
  // snipe_ledger_summary.json byLane.<id>.all (n, meanR, from) when it has trades; else scored paper (paper_n, mean_r); else "no scored trades"
  { const fs = require('node:fs'), path = require('node:path'), rd = (f) => JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', f), 'utf8'));
    const prov = rd('lab_provenance.json'), snipe = rd('snipe_ledger_summary.json');
    const sgn = (v) => `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(2)}`;
    const exp = prov.lanes.filter((l) => l.maturity === 'CONTRADICTED' && l.maturitySource === 'live').map((l) => { const c = ((snipe.byLane || {})[l.id] || {}).all; return c && c.n && c.meanR != null ? { id: l.id, basis: 'ledger', n: c.n, mean: c.meanR, from: c.from } : l.paper_n && l.mean_r != null ? { id: l.id, basis: 'paper', n: l.paper_n, mean: l.mean_r, from: '' } : { id: l.id, basis: 'none', n: '', mean: '', from: '' }; });
    const got = await C.$$eval('[data-el=LC-FAILED] p[data-lane]', (e) => e.map((x) => ({ id: x.dataset.lane, basis: x.dataset.basis, n: x.dataset.n === '' ? '' : +x.dataset.n, mean: x.dataset.mean === '' ? '' : +x.dataset.mean, from: x.dataset.from, text: x.textContent })));
    check(exp.length > 0 && J(exp.map((e) => [e.id, e.basis, e.n, e.mean, e.from])) === J(got.map((g) => [g.id, g.basis, g.n, g.mean, g.from])), 'failed-live callout numbers = payload (byLane.<id>.all n / meanR / from, or paper_n / mean_r)', [exp, got.map((g) => [g.id, g.basis, g.n, g.mean, g.from])]);
    check(got.every((g, i) => exp[i].basis === 'none' ? /no scored trades/.test(g.text) : g.text.includes(`${exp[i].n.toLocaleString('en-IN')} `) && g.text.includes(sgn(exp[i].mean))), 'failed-live callout prints those numbers', got.map((g) => g.text));
    const scoredPaper = prov.lanes.some((l) => (l.paper_n || 0) > 0);
    const faceTxt = await C.evaluate(() => document.querySelector('main[data-el=LC]').innerText);
    check(scoredPaper || !/paper trades (say|said)/i.test(faceTxt), '"paper trades say" never appears without scored paper trades', (faceTxt.match(/.{0,60}paper trades (say|said).{0,40}/i) || [''])[0]);
  }
  const pick0 = await attr(C, '[data-el=LC-PICK]', 'data-lane'), other = sqC.find((s) => s.id !== pick0);
  await C.locator(`[data-el=LC-LADDER-STEPS] .lc-dot[data-lane="${other.id}"]`).click(); await C.waitForTimeout(200);
  check((await attr(C, '[data-el=LC-PICK]', 'data-lane')) === other.id, 'clicking a dot reads that idea out');

  // ---- 2 paper race
  const rA = await A.evaluate(() => { const e = document.querySelector('[data-el=LB2-RACE]'); return { frozen: e.dataset.frozen, open: e.dataset.open, scored: e.dataset.scored, unscorable: e.dataset.unscorable, title: e.title, best: (e.querySelector('[aria-label^="best idea"]') || {}).getAttribute('aria-label') }; });
  const rC = await C.evaluate(() => { const e = document.querySelector('[data-el=LC-RACE]'); return { frozen: e.dataset.frozen, open: e.dataset.open, scored: e.dataset.scored, unscorable: e.dataset.unscorable, title: e.title, best: e.dataset.best }; });
  check(['frozen', 'open', 'scored', 'unscorable', 'title'].every((k) => rA[k] === rC[k]), 'paper race: entries, scored, waiting, unscorable and hover = classic', [rA, rC]);
  check(nums(rA.best)[0] === Number(rC.best) && (await txt(C, '[data-el=LC-RACE] .lc-need-l b')).startsWith(rC.best + ' of 20'), 'best idea scored of 20 needed = classic', [rA.best, rC.best]);
  check(J(nums(await txt(C, '[data-el=LC-T-PAPER] b'))) === J([Number(rA.scored), Number(rA.frozen)]), 'tile paper trades scored = classic race');
  const sinceA = (/Paper since (\d+ \w+)/.exec(await txt(A, '[data-el=LB2-RACE]')) || [])[1];
  check(!!sinceA && (await txt(C, '[data-el=LC-PAPER] h2')).includes('since ' + sinceA), 'paper since date = classic', [sinceA]);
  const plC = await C.$$eval('[data-el=LC-PAPER-LANES] [data-lane]', (e) => e.map((x) => [x.dataset.lane, Number(x.dataset.waiting), x.title]));
  check(plC.length > 0 && plC.every(([id, w, t]) => mA[id] && mA[id].wait && t === mA[id].title), 'per-idea waiting bars carry the classic square hover', plC.slice(0, 2));

  // ---- 3 mood
  const moodA = async () => A.$$eval('[data-el=LB2-MOOD] .lb2-mrow', (e) => e.map((r) => ({ id: r.dataset.row, title: r.title, name: r.querySelector('.lb2-mname').textContent, cells: [...r.querySelectorAll('.lb2-cell')].map((c) => ({ m: c.dataset.mood, n: c.dataset.n, thin: c.dataset.thin === '1', word: ((/\bw-(\w+)/.exec(c.querySelector('.lb2-ctop').className) || [])[1] || '').toUpperCase(), mean: (c.querySelector('.lb2-clab') || { textContent: '' }).textContent, today: c.classList.contains('is-today'), dim: c.classList.contains('is-dim'), title: c.title })) })));
  const moodC = async () => C.$$eval('[data-el=LC-MOOD-ROWS] .lc-mrow[data-row]', (e) => e.map((r) => ({ id: r.dataset.row, title: r.title, name: r.querySelector('.lc-mname').textContent, cells: [...r.querySelectorAll('.lc-cell')].map((c) => ({ m: c.dataset.mood, n: c.dataset.n, thin: c.dataset.thin === '1', word: c.dataset.word, mean: c.dataset.thin === '1' ? '' : (c.querySelector('.lc-cv b') || { textContent: '' }).textContent, today: c.classList.contains('is-now'), dim: c.classList.contains('is-dim'), title: c.title })) })));
  const cmpMood = async (tag) => {
    const a = await moodA(), c = await moodC();
    check(a.length > 0 && J(a.map((r) => r.id)) === J(c.map((r) => r.id)), `${tag}mood: same ${a.length} rows in the same order`, [a.map((r) => r.id), c.map((r) => r.id)]);
    for (const k of ['title', 'name']) check(J(a.map((r) => r[k])) === J(c.map((r) => r[k])), `${tag}mood: row ${k} = classic`);
    for (const k of ['m', 'n', 'thin', 'word', 'mean', 'today', 'dim', 'title']) check(J(a.map((r) => r.cells.map((x) => x[k]))) === J(c.map((r) => r.cells.map((x) => x[k]))), `${tag}mood: cell ${k} = classic`, [a.map((r) => r.cells.map((x) => x[k])), c.map((r) => r.cells.map((x) => x[k]))]);
    return a;
  };
  const ma = await cmpMood('');
  check((await attr(A, '[data-el=LB2-MOOD-EMPTY]', 'data-rows')) === (await attr(C, '[data-el=LC-MOOD-EMPTY]', 'data-rows')) && (await attr(A, '[data-el=LB2-MOOD-EMPTY]', 'title')) === (await attr(C, '[data-el=LC-MOOD-EMPTY]', 'title')), 'mood: no-cases line names the same ideas (and hover)');
  const toA = (/studies to (\d+ \w+)/.exec(await txt(A, '[data-el=LB2-MOOD] [data-rank-header]')) || [])[1];
  check(!!toA && (await txt(C, '[data-el=LC-MOOD-SUB]')).includes('studies to ' + toA), 'mood: studies-to date = classic', [toA]);
  const ranges = await C.$$eval('[data-el=LC-MOOD-ROWS] .lc-cell:not(.is-thin)', (e) => e.map((c) => { const lo = c.dataset.lo === '' ? null : +c.dataset.lo, hi = c.dataset.hi === '' ? null : +c.dataset.hi, t = c.querySelector('.lc-ev').dataset.tone; return (lo != null && lo > 0 ? 'teal' : hi != null && hi < 0 ? 'amber' : 'grey') === t; }));
  check(ranges.length > 0 && ranges.every(Boolean), 'mood: bar colour follows the likely range (teal above zero, amber below, grey across)');
  await A.click('[data-el=LB2-SCOPE]'); await C.locator('[data-el=LC-MOOD] [aria-label=Scope] button', { hasText: 'All three' }).click(); await A.waitForTimeout(300);
  await cmpMood('all moods: ');
  await A.click('[data-el=LB2-SCOPE]'); await C.locator('[data-el=LC-MOOD] [aria-label=Scope] button', { hasText: 'This mood' }).click();

  // ---- 4 studies
  const stA = await A.$$eval('[data-el=LB2-FOREST] [data-study]', (e) => e.map((r) => ({ id: r.dataset.study, title: r.title, end: r.querySelector('.lb2-fend').textContent, mean: (r.querySelector('.lb2-dot') || { dataset: {} }).dataset.mean || '', range: !!r.querySelector('.lb2-wh'), fams: [...r.querySelectorAll('.lb2-fam')].map((f) => f.title), count: (r.querySelector('.lb2-fcount') || { textContent: '' }).textContent, name: r.querySelector('.lb2-fname').textContent })));
  const stC = await C.$$eval('[data-el=LC-STUDY-ROWS] [data-study]', (e) => e.map((r) => ({ id: r.dataset.study, title: r.title, end: r.dataset.word + ' · ' + [...r.querySelectorAll('.lc-send em')][1].textContent, mean: r.dataset.mean, range: r.dataset.lo !== '' && r.dataset.hi !== '', fams: [...r.querySelectorAll('.lc-ev-f')].map((f) => f.title), count: (r.querySelector('[data-el=LC-COUNT]') || { textContent: '' }).textContent, name: r.querySelector('.lc-sname').childNodes[0].textContent })));
  check(stA.length > 0 && J(stA.map((r) => r.id).sort()) === J(stC.map((r) => r.id).sort()), `studies: same ${stA.length} studies`, [stA.map((r) => r.id), stC.map((r) => r.id)]);
  const sC = byId(stC);
  for (const k of ['title', 'end', 'mean', 'range', 'fams', 'count', 'name']) check(stA.every((r) => J(r[k]) === J(sC[r.id] && sC[r.id][k])), `studies: ${k} per study = classic`, stA.filter((r) => J(r[k]) !== J(sC[r.id] && sC[r.id][k])).slice(0, 2).map((r) => [r.id, r[k], sC[r.id] && sC[r.id][k]]));
  check(J(await C.$$eval('[data-el=LC-STUDY-ROWS] [data-study]', (e) => e.map((r) => r.dataset.mean === '' ? '–' : r.querySelector('.lc-send b').textContent))) === J(stC.map((r) => r.mean === '' ? '–' : `${+r.mean >= 0 ? '+' : '−'}${Math.abs(+r.mean).toFixed(2)}`)), 'studies: printed average = the drawn average');

  // ---- 5 ledger
  check((await txt(A, '[data-el=LB2-BRAKE]')) === (await txt(C, '[data-el=LC-BRAKE]')) && (await attr(A, '[data-el=LB2-BRAKE]', 'title')) === (await attr(C, '[data-el=LC-BRAKE]', 'title')), 'size brake sentence and rule hover = classic');
  const ldA = await A.$$eval('[data-el=LB2-LEDGER] [data-day]', (e) => e.map((r) => ({ key: r.dataset.day, title: r.title, lab: r.querySelector('.lb2-fname').textContent, late: r.querySelector('.lb2-fend').textContent })));
  const ldC = await C.$$eval('[data-el=LC-LEDGER-ROWS] [data-day]', (e) => e.map((r) => ({ key: r.dataset.day, title: r.title, lab: r.querySelector('.lc-lname').childNodes[0].textContent + ' · ' + Number(r.dataset.n).toLocaleString('en-IN'), late: r.querySelector(':scope > b').textContent })));
  check(ldA.length > 0 && J(ldA.map((r) => r.key)) === J(ldC.map((r) => r.key)), `ledger: same ${ldA.length} day types in order`);
  for (const k of ['title', 'lab', 'late']) check(J(ldA.map((r) => r[k])) === J(ldC.map((r) => r[k])), `ledger: ${k} per day type = classic`, [ldA.map((r) => r[k]), ldC.map((r) => r[k])]);
  check((await attr(A, '[data-el=LB2-BRAKE-CURVE]', 'title')) === (await attr(C, '[data-el=LC-CURVE]', 'title')), 'rolling strike-window line: same span (hover) = classic');
  const nowA = (/now (\S+)/.exec(await txt(A, '[data-el=LB2-BRAKE-CURVE]')) || [])[1];
  check(!!nowA && (await txt(C, '[data-el=LC-CURVE] .lc-curve-k b')) === 'now ' + nowA, 'rolling line "now" value = classic', [nowA]);
  const ptsA = await A.$eval('[data-el=LB2-BRAKE-CURVE] polyline', (e) => e.getAttribute('points').split(' ').length), ptsC = await C.$eval('[data-el=LC-CURVE] polyline', (e) => e.getAttribute('points').split(' ').length);
  check(ptsA === ptsC, 'rolling line: same number of points', [ptsA, ptsC]);
  const footA = await txt(A, '[data-el=LB2-LEDGER] .lb2-foot');
  check(J(nums(footA)) === J([await attr(C, '[data-el=LC-LEDGER-FOOT]', 'data-counted'), await attr(C, '[data-el=LC-LEDGER-FOOT]', 'data-records'), await attr(C, '[data-el=LC-LEDGER-FOOT]', 'data-voided')].map(Number)) && (await attr(A, '[data-el=LB2-LEDGER] .lb2-foot', 'title')) === (await attr(C, '[data-el=LC-LEDGER-FOOT]', 'title')), 'ledger foot counted / records / voided (and definition hover) = classic', [footA]);
  const sinceL = (/since (\d+ \w+ \d{4})/.exec(await txt(A, '[data-el=LB2-LEDGER] .lb2-list-h')) || /since (\d+ \w+)/.exec(await txt(A, '[data-el=LB2-LEDGER] .lb2-list-h')) || [])[1];
  check(!!sinceL && (await txt(C, '[data-el=LC-LEDGER] .dc-sub')).includes('since ' + sinceL), 'ledger since date = classic', [sinceL]);
  const strikeLate = (ldA.find((r) => r.key === 'STRIKE') || {}).late || '';
  check(nums(await txt(C, '[data-el=LC-T-DIP] b'))[0] === nums(strikeLate)[0], 'tile buying the dip = strike window last 40', [strikeLate]);

  // ---- drawers and explainer
  const dA = await A.$$eval('[data-el=LB2-DRAWERS] > details > summary', (e) => e.map((x) => x.textContent)), dC = await C.$$eval('[data-el=LC-MORE] [data-el=LB2-DRAWERS] > details > summary', (e) => e.map((x) => x.textContent));
  check(dA.length === 9 && J(dA) === J(dC), 'all nine drawers carried over in the explain card', [dA, dC]);
  check((await txt(A, 'main.lb2 .coherence-explainer')) === (await txt(C, '[data-el=LC-EXPLAIN]')), 'explainer line = classic');
  const opened = await C.evaluate(async () => { const out = []; for (const d of document.querySelectorAll('[data-el=LC-MORE] [data-el=LB2-DRAWERS] > details')) { d.open = true; await new Promise((r) => setTimeout(r, d.dataset.drawer === 'pullback' || d.dataset.drawer === 'engine' ? 1500 : 400)); const bd = d.querySelector('.lb2-dbody'); out.push([d.dataset.drawer, !!bd && bd.children.length > 0 && bd.innerText.length > 0]); d.open = false; await new Promise((r) => setTimeout(r, 100)); } return out; });
  check(opened.length === 9 && opened.every((x) => x[1]), 'every drawer opens with content', opened);
  await C.click('[data-el=LC-MORE] [data-el=LB2-RETIRED] > summary'); await C.waitForTimeout(400);
  const ret = await C.$$eval('[data-el=LB2-RETIRED] > details.lb-retired > summary', (e) => e.map((s) => s.textContent));
  check(ret.length >= 8 && ret.some((t) => /Retired IPO/.test(t)), `LAB › Retired lists ${ret.length} views in the clean look too`, ret);

  // ---- page rules
  for (const el of ['LC-TILES', 'LC-LADDER', 'LC-PAPER', 'LC-MOOD', 'LC-STUDIES', 'LC-LEDGER', 'LC-MORE']) check(await C.locator('main[data-el=LC] [data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await C.locator('main[data-el=LC] .dc-tile').count() === 6, 'six tiles');
  const Cf = await open('clean');
  const old = await Cf.$$eval('main[data-el=LC] *', (e) => e.filter((x) => !x.closest('[data-el=LC-MORE]') && /(^|\s)(lb2-|lb-|lbe-|lab-|t2-|sr-|cm-|hover-term)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no classic class (lb2-, lb-, lbe-, lab-, t2-, sr-, cm-) outside the explain card', old.slice(0, 5));
  const mono = await Cf.$$eval('main[data-el=LC] *', (e) => e.filter((x) => !x.closest('[data-el=LC-MORE]') && x.childNodes.length && [...x.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && /mono/i.test(getComputedStyle(x).fontFamily)).map((x) => x.className));
  check(mono.length === 0, 'no monospace type outside the explain card', mono.slice(0, 5));
  const face = await Cf.evaluate(() => {
    const main = document.querySelector('main[data-el=LC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title,option')) continue; let hidden = false; for (let d = el.closest('details:not([open])'); d; d = d.parentElement && d.parentElement.closest('details:not([open])')) { if (!d.querySelector(':scope > summary').contains(el)) { hidden = true; break; } } if (hidden) continue;
      const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('.dc-tile, .dc-card, .dc-head, .fz-top');
      out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : '' }); }
    return out;
  });
  check(face.length > 100 && face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|dip-buy|n too small|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|\b[A-Z0-9]+_[A-Z0-9_]+\b|\b(PROVEN|PROMISING|CONTRADICTED|FAILED|UNPROVEN|SUPPORTED|EXPERIMENTAL)\b|\b(meanR|ci95|n_frozen|net_r|by_mood|maturity|winPct|byState)\b/.test(x.s));
  check(banned.length === 0, 'no banned words, all-caps verdict codes, raw ids or field names on the face', banned.slice(0, 5).map((x) => x.s));
  const STAMPS = ['NOT YET PROVEN', 'UNDER_TEST', 'UNTESTED', 'ATTENTION-ONLY', 'CONTRADICTED', 'STUDIED, NOT LIVE', 'IN-STATE', 'PROMISING-IN-STATE', 'WEAK-IN-STATE'];
  const stamps = face.filter((x) => STAMPS.includes(x.s.toUpperCase()));
  check(stamps.length === 0, 'no status-stamp words (the check_screen stamp list) as a whole label', stamps.slice(0, 5).map((x) => x.s));
  const jar = face.filter((x) => /\b(presence|footprint|in_play|expectancy|ADR|EMA\d*|D20)\b/i.test(x.s));
  check(jar.length === 0, 'no trader jargon (presence, footprint, expectancy, ADR, EMA) on the face', jar.slice(0, 5).map((x) => x.s));
  const noWin = face.filter((x) => /\d%|\d+ of \d+|\d+ in 100/.test(x.s) && !/today|session|day|week|month|tonight|year/.test(x.ctx));
  check(noWin.length === 0, 'every percentage and "N of M" has its time window in words in its card', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 80)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 12));
  const titles = await Cf.$$eval('main[data-el=LC] .dc-grid:not(.lc-fgrid) > .dc-card > header h2', (e) => e.map((x) => x.textContent));
  check(titles.length === 6 && titles.slice(0, 5).every((t) => /\d/.test(t)), 'every evidence card title states its answer with a number', titles);
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  const clip = await P.$$eval("main[data-el=LC] *", (e) => e.filter((x) => !x.closest("[data-el=LC-MORE]") && x.getClientRects().length && x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).overflowX !== "visible").map((x) => x.className));
  check(clip.length === 0, "390: no clipped or ellipsised text on the face", clip.slice(0, 5));
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  check(await P.locator('[data-el=LC-RIBBON] i').count() === 120 && await P.locator('[data-el=LC-LADDER-STEPS] .lc-dot').count() === total, '390: full ribbon and every idea kept');
  const f390 = await P.evaluate(() => Math.min(...[...document.querySelectorAll('main[data-el=LC] *')].filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && e.getClientRects().length && !e.closest('details:not([open])')).map((e) => parseFloat(getComputedStyle(e).fontSize))));
  check(f390 >= 12, `390: min font ${f390} >= 12`);

  // ---- study findings (14 Nov 2026): the study section sits above the older cards, titled by its answer; its values are checked in verify_findings.cjs
  { const { FJ } = require('./finding_checks.cjs'); const sec = await Cf.$$eval('main[data-el=LC] [data-el=LC-FINDINGS] .dc-card', (e) => e.map((c) => c.dataset.el));
    // 16 Nov 2026: eleven -> sixteen cards, every card asserted by id and in order (was: a count of eleven); the five new study cards sit under the head
    const SEC = ['LC-F-HEAD', 'LL-ACCTS', 'LL-MOM', 'LL-SOFT', 'LL-SETUPS', 'LC-F-WAVE', 'LC-F-GROUP', 'LC-F-TOOLS', 'LC-F-TRAP', 'LC-F-REGIME', 'LC-F-ZERO', 'LC-F-TIGHT', 'LC-F-TYPES', 'LC-F-RULES', 'LC-F-ONE', 'LC-F-LEAD', 'LC-F-PAPER', 'LC-F-EXPL', 'LC-F-LISTS', 'LC-F-COMBO'];
    check(JSON.stringify(sec) === JSON.stringify(SEC) && (await txt(Cf, '[data-el=LC-F-HEAD] h2')) === sq(FJ._meta.lab_title), 'study section: the twenty cards by id, in order (18 Nov: four long-history cards under the head), titled by the answer in findings.json', sec);
    check(sq(await txt(Cf, '[data-el=LC-F-SUB]')) === sq(FJ._meta.lab_sub) && (await Cf.evaluate(() => { const h = document.querySelector('[data-el=LC-F-HEAD] header'); const t = h.querySelector('h2'), s = h.querySelector('.dc-sub'); const lines = (e) => Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)); return lines(t) + lines(s); })) <= 2, 'study section head: title and sub-line from findings.json (_meta.lab_title, lab_sub), two rendered lines at 1600');
    check(await Cf.evaluate(() => { const s = document.querySelector('[data-el=LC-FINDINGS]'), l = document.querySelector('[data-el=LC-LADDER]'); return !!s && !!l && !!(s.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING); }), 'study section sits above the older study cards');
    // 16 Nov 2026 audit, text budget: each of the five new cards keeps its headline drawing and one-line answer on the face and its secondary blocks
    // behind one "More" (rendered only when opened; verify_findings.cjs opens them and checks their values); the face, More closed, holds 180 visible
    // words or fewer (a word = a whitespace-separated token with a letter or digit, pills and axis labels included; hovers not counted)
    const NEWC = ['LC-F-WAVE', 'LC-F-GROUP', 'LC-F-TOOLS', 'LC-F-TRAP', 'LC-F-REGIME'];
    const W = await Cf.$$eval(NEWC.map((e) => `[data-el=${e}]`).join(','), (e) => e.map((c) => [c.dataset.el, c.querySelectorAll('.lw-more[data-more=closed]').length, c.querySelectorAll('.lw-more-c').length, c.innerText.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length]));
    for (const el of NEWC) { const w = W.find((x) => x[0] === el) || [el, 0, -1, 999];
      check(w[1] === 1 && w[2] === 0 && w[3] <= 180, `text budget: ${el} face (More closed) has 180 visible words or fewer (${w[3]})`, w); }
    const opened = await Cf.evaluate(async () => { for (const b of document.querySelectorAll('[data-el=LC-FINDINGS] .lw-more[data-more=closed] > button')) { b.click(); await new Promise((r) => setTimeout(r, 60)); }
      await new Promise((r) => setTimeout(r, 300));
      return [...document.querySelectorAll('[data-el=LC-FINDINGS] .lw-more')].map((m) => [m.dataset.el, m.dataset.more, m.querySelectorAll('.lw-more-c [data-finding]').length]); });
    check(opened.length === 5 && opened.every(([, st, n]) => st === 'open' && n > 0), 'text budget: every "More" opens and draws its values into the DOM', opened); }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
