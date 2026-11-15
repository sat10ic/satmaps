// COMMAND, clean look (12 Nov 2026): the native build must show the same datapoints as the classic face (which verify_command.cjs checks
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// against the payloads). This script renders both looks and compares them value by value, then checks the clean page's own rules
// (every card present, no classic block or old drawing class left, plain words, no horizontal overflow at 390, no page error).
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_command_clean.cjs
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 400))); };
const nums = (s) => ((s || '').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const px = (v) => (v == null || v === '' ? '–' : Number(v) >= 1000 ? Number(v).toLocaleString('en-IN', { maximumFractionDigits: 0 }) : Number(v).toFixed(1)); // PlanRulerMini's own format
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#command', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=CC-RANK] .cc-row[data-sym]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=CC-RANK] .cc-row[data-sym]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=CC-READY] svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=CC-READY] svg'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=CC-IND] .cc-irow', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=CC-IND] .cc-irow'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=CC-COACH] .cc-lane[data-coach]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=CC-COACH] .cc-lane[data-coach]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=CC-DCARD] svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=CC-DCARD] svg'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=C2-RANK] .c2-row', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=C2-RANK] .c2-row'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=C2-READY] svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=C2-READY] svg'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=C2-IND] .c2-irow', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=C2-IND] .c2-irow'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=C2-COACH] .c2-lane[data-coach]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=C2-COACH] .c2-lane[data-coach]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=C2-DIP] .c2-drow svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=C2-DIP] .c2-drow svg'), String(e).slice(0, 160))); }
    await p.waitForTimeout(2000); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  check(await C.locator('[data-screen=command-clean]').count() >= 1 && await A.locator('[data-screen=command-v2]').count() === 1, 'each look renders its own component');

  // ---- mood band
  const hsA = (await txt(A, '[data-el=C2-HEAD-SMALL]')).trim(), hsC = (await txt(C, '[data-el=CC-HEAD-SMALL]')).trim();
  check(hsA.length > 0 && hsA === hsC, 'small/mid mood headline = classic', [hsA, hsC]);
  const hlA = (await txt(A, '[data-el=C2-HEAD-LARGE]')).trim(), hlC = (await txt(C, '[data-el=CC-HEAD-LARGE]')).trim(), sizeC = (await txt(C, '[data-el=CC-T-SIZE] .dc-tile-s')).trim();
  check(hlC.length > 0 && hlA === `${hlC} · ${sizeC}`, 'large-cap mood, phase, sessions since the washout, size word = classic', [hlA, hlC, sizeC]);
  const ribA = await A.$$eval('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=CC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood history: same 120 sessions, same mood each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);

  // ---- hero and verdict
  const heroA = (await txt(A, '[data-el=C2-HERO]')).trim(), heroC = (await txt(C, '[data-el=CC-HERO]')).trim();
  check(heroA.length > 0 && heroA === heroC, 'headline sentence = classic', [heroA, heroC]);
  const vA = (await txt(A, '[data-el=C2-WATCH] b')).trim(), vC = (await txt(C, '[data-el=CC-VERDICT] b')).trim();
  check(vA.length > 0 && vA === vC, 'big-buyer signal verdict = classic', [vA, vC]);

  // ---- 1 ranked names
  const rowsA = await A.$$eval('[data-el=C2-RANK] .c2-row', (e) => e.map((x) => {
    const t = x.title, cost = x.querySelector('.c2-fp[data-k=cost]'), ct = cost ? cost.title : '', mv = (x.querySelector('.c2-move') || {}).title || '', cd = (x.querySelector('.c2-card') || {}).title || '';
    const cm = /\): (-?\d+(?:\.\d+)?)%/.exec(ct), mm = /Price today ([+−])(\d+(?:\.\d+)?)%/.exec(mv), gm = /Report card (\d+) of 100/.exec(cd);
    return { sym: x.dataset.sym, rank: +x.dataset.rank, pinned: x.dataset.pinned || '', score: +(/big-buyer score (\d+) of 100/.exec(t) || [])[1], signs: +((x.querySelector('.c2-score em') || {}).textContent || '').split('/')[0],
      on: x.querySelectorAll('.c2-cells > .is-on').length, nd: x.querySelectorAll('.c2-cells > .is-gone').length, cost: cm ? Number(cm[1]).toFixed(1) : '', costDot: !!(cost && cost.querySelector('.c2-dot')),
      move: mm ? (mm[1] === '−' ? '-' : '') + mm[2] : '', card: gm ? gm[1] : '', ready: /on tonight's ready list/.test(cd) && !/not on tonight's ready list/.test(cd), act: x.dataset.act || '', weak: x.dataset.weakReason || '' };
  }));
  const rowsC = await C.$$eval('[data-el=CC-RANK] .cc-row[data-sym]', (e) => e.map((x) => ({ sym: x.dataset.sym, rank: +x.dataset.rank, pinned: x.dataset.pinned || '', score: +x.dataset.score, signs: +x.dataset.signs,
    on: x.querySelectorAll('.tn-cells i.is-on').length, nd: x.querySelectorAll('.tn-cells i.is-nd').length, cost: x.dataset.cost === '' ? '' : Number(x.dataset.cost).toFixed(1), costDot: !!x.querySelector('.cc-cost-d'),
    move: x.dataset.move === '' ? '' : Math.abs(Number(x.dataset.move)).toFixed(1) === '0.0' ? '0.0' : (Number(x.dataset.move) < 0 ? '-' : '') + Math.abs(Number(x.dataset.move)).toFixed(1), card: x.dataset.card === '' ? '' : Number(x.dataset.card).toFixed(0), ready: x.dataset.ready === '1', act: x.dataset.act || '', weak: x.dataset.weakReason || '', cells: x.querySelectorAll('.tn-cells i').length })));
  check(rowsA.length >= 8 && J(rowsA.map((r) => [r.sym, r.rank, r.pinned])) === J(rowsC.map((r) => [r.sym, r.rank, r.pinned])), `ranked list: same ${rowsA.length} names, ranks and pinned ready-list rows`, [rowsA.map((r) => r.sym + r.rank), rowsC.map((r) => r.sym + r.rank)]);
  for (const k of ['score', 'signs', 'on', 'nd', 'cost', 'costDot', 'move', 'card', 'ready', 'act', 'weak']) check(J(rowsA.map((r) => r[k])) === J(rowsC.map((r) => r[k])), `ranked list: ${k} per row = classic`, [rowsA.map((r) => r[k]), rowsC.map((r) => r[k])]);
  check(rowsC.every((r) => r.cells === 10), 'each ranked row draws ten sign cells');
  const tallyA = await A.$$eval('[data-el=C2-TALLY] .c2-tcell', (e) => e.map((x) => /not in tonight's file/.test(x.title) ? 'nd' : String(Number((/(\d+) of \d+ names/.exec(x.title) || [])[1]))));
  const tallyC = await C.$$eval('[data-el=CC-TALLY] .cc-tcell', (e) => e.map((x) => x.classList.contains('is-nd') ? 'nd' : x.dataset.n));
  check(tallyA.length === 10 && J(tallyA) === J(tallyC), 'per-sign tally (how many names carry each sign) and no-data signs = classic', [tallyA, tallyC]);
  check(await C.locator('[data-el=CC-NODATA]').count() === (tallyA.includes('nd') ? 1 : 0), 'no-data signs said once in the legend');
  const moreA = nums((/\+(\d+) more/.exec(await txt(A, '[data-el=C2-RANK] .c2-foot')) || ['', '0'])[1])[0] || 0;
  check(Number(await C.locator('[data-el=CC-RANK]').getAttribute('data-more')) === moreA && (moreA === 0 || nums(await txt(C, '[data-el=CC-MORE-N]'))[0] === moreA), '"+N more" count = classic', [moreA]);
  const nAll = nums(heroA)[0];
  if (moreA > 0) {
    await C.locator('[data-el=CC-MORE-N] button').click(); await C.waitForTimeout(300);
    const allC = await C.$$eval('[data-el=CC-RANK] .cc-row[data-sym]', (e) => e.map((x) => +x.dataset.rank));
    check(allC.length === nAll && allC.every((r, i) => r === i + 1), 'one click shows every name, ranks 1..N (N = headline count)', [allC.length, nAll]);
    await C.locator('[data-el=CC-MORE-N] button').click(); await C.waitForTimeout(300);
  }
  const rhA = await txt(A, '[data-el=C2-RANK] [data-rank-header]'), rhC = await txt(C, '[data-el=CC-RANK] [data-rank-header]');
  check(/all states \(no per-mood data yet\)|in this state/.test(rhC) && rhA.includes(rhC.split(' · ').pop()), 'rank basis and state window = classic', [rhA, rhC]);

  // ---- tiles
  check(nums(await txt(C, '[data-el=CC-T-STOOD] b'))[0] === nAll, 'tile: stood out = headline count');
  check((await txt(C, '[data-el=CC-T-TOP] b')).trim() === rowsA[0].sym && nums(await txt(C, '[data-el=CC-T-TOP] .dc-tile-s'))[0] === rowsA[0].score, 'tile: strongest name and score = first classic row');
  const tmax = Math.max(...tallyA.filter((x) => x !== 'nd').map(Number)), signNameA = await A.$$eval('[data-el=C2-TALLY] .c2-tcell', (e) => e.map((x) => x.title.split(':')[0]));
  const topSign = signNameA[tallyA.findIndex((x) => x !== 'nd' && Number(x) === tmax)];
  check((await txt(C, '[data-el=CC-T-SIGN] b')).trim().toLowerCase() === topSign && nums(await txt(C, '[data-el=CC-T-SIGN] .dc-tile-s'))[0] === tmax, 'tile: most common sign = classic tally maximum', [topSign, tmax]);
  const lineA = await txt(A, '[data-el=C2-READY-LINE]'), lnA = nums(lineA); // [onReady, total, scored]
  check(J(nums(await txt(C, '[data-el=CC-T-READY] b'))) === J([lnA[0], lnA[1]]) && J(nums(await txt(C, '[data-el=CC-T-CARD] b'))) === J([lnA[2], lnA[1]]), 'tiles: on the ready list and with a report card = classic counts', [lineA]);

  // ---- 2 ready list
  const rdA = await A.$eval('[data-el=C2-READY]', (e) => ({ scored: +e.dataset.scored, big: +e.dataset.big, grey: e.querySelectorAll('circle.c2-sw').length, greyReady: e.querySelectorAll('circle.c2-sw.is-ready').length, bigReady: e.querySelectorAll('[data-big-dot][data-ready="1"]').length, bigs: [...e.querySelectorAll('[data-big-dot]')].map((g) => g.dataset.bigDot).sort() }));
  const rdC = await C.$eval('[data-el=CC-READY]', (e) => ({ scored: +e.dataset.scored, big: +e.dataset.big, dots: e.querySelectorAll('[data-dot]').length, ready: e.querySelectorAll('[data-dot][data-ready="1"]').length, both: +e.dataset.both, bigs: [...e.querySelectorAll('[data-big-dot]')].map((g) => g.dataset.bigDot).sort(), readyN: +e.dataset.readyN }));
  check(rdA.scored === rdC.scored && rdC.dots === rdA.scored, 'ready list: one dot per scored stock, same count as classic', [rdA, rdC]);
  check(J(rdA.bigs) === J(rdC.bigs) && rdA.big === rdC.big, 'ready list: same big-buyer names highlighted', [rdA.bigs, rdC.bigs]);
  check(rdC.ready === rdA.greyReady + rdA.bigReady && rdC.readyN === rdC.ready && rdC.both === rdA.bigReady, 'ready list: ready-list dots and "both" = classic', [rdA, rdC]);
  check(nums(await txt(C, '[data-el=CC-READY-LINE] .cc-sumline')).join() === lnA.slice(0, 3).join(), 'ready list count line = classic', [lineA, await txt(C, '[data-el=CC-READY-LINE]')]);

  // ---- 3 industries
  const indA = await A.$$eval('[data-el=C2-IND] .c2-irow', (e) => e.map((x) => [x.dataset.ind, [...x.querySelectorAll('.c2-ibtn')].map((b) => b.textContent).join(','), +x.querySelector('em').textContent, x.querySelectorAll('.c2-iseg').length]));
  const indC = await C.$$eval('[data-el=CC-IND] .cc-irow', (e) => e.map((x) => [x.dataset.ind, x.dataset.names, +x.querySelector('.cc-icount').textContent, x.querySelectorAll('.cc-istack i').length]));
  check(indA.length >= 1 && J(indA) === J(indC), 'industries: same rows, member names, counts and segments', [indA, indC]);
  const footA = await txt(A, '[data-el=C2-IND] .c2-foot'), moreI = Number((/\+(\d+) more/.exec(footA) || ['', '0'])[1]), singlesA = Number((/(\d+) with one name/.exec(footA) || [])[1]), unA = Number((/(\d+) unmapped/.exec(footA) || ['', '0'])[1]);
  const ic = await C.$eval('[data-el=CC-IND]', (e) => ({ stacks: +e.dataset.stacks, singles: +e.dataset.singles, un: +e.dataset.unmapped }));
  check(ic.stacks === indA.length + moreI && ic.singles === singlesA && ic.un === unA && (await txt(C, '[data-el=CC-IND-FOOT]')).includes(`${singlesA} with one name`), '"+N more", single-name and unmapped counts = classic', [footA, ic]);
  if (moreI > 0) { check(nums(await txt(C, '[data-el=CC-IND-MORE]'))[0] === moreI, 'more-industries button carries the classic count'); await C.locator('[data-el=CC-IND-MORE]').click(); await C.waitForTimeout(250); check(await C.locator('[data-el=CC-IND] .cc-irow').count() === ic.stacks, 'one click shows every industry'); await C.locator('[data-el=CC-IND-MORE]').click(); }

  // ---- 4 strong stocks that dipped
  const dvA = (await txt(A, '[data-el=C2-DIP] .c2-verdict')).trim(), dvC = (await txt(C, '[data-el=CC-DIP-VERDICT] b')).trim();
  check(dvA.length > 0 && dvA === dvC, 'dip verdict in this market = classic', [dvA, dvC]);
  const dhA = await txt(A, '[data-el=C2-DIP] [data-rank-header]'), dhC = await txt(C, '[data-el=CC-DIP] [data-rank-header]');
  check(dhC.startsWith(dhA), 'dip rank basis and window = classic', [dhA, dhC]);
  const dA = await A.$$eval('[data-el=C2-DIP] .c2-drow', (e) => e.map((x) => { const b = x.querySelector('button'), t = (x.querySelector('.cm-ruler title') || {}).textContent || '', lab = ((x.querySelector('.cm-ruler text') || {}).textContent || '').replace('⚠ ', ''); return { sym: b.textContent, watch: b.dataset.watch || '', stop: (/Stop ([\d,.–]+)/.exec(t) || [])[1] || '', entry: (/entry ([\d,.–]+)/.exec(t) || [])[1] || '', room: lab || '–' }; }));
  const dC = await C.$$eval('[data-el=CC-DCARD]', (e) => e.map((x) => ({ sym: x.dataset.sym, watch: x.querySelector('.cc-dsym').dataset.watch || '', stop: x.dataset.stop, entry: x.dataset.entry, room: x.dataset.room, chart: x.querySelectorAll('svg.cc-candles, .cc-spark svg').length, kind: x.dataset.kind, ruler: x.querySelectorAll('[data-el=CC-RULER]').length })));
  check(dA.length >= 1 && J(dA.map((r) => r.sym)) === J(dC.map((r) => r.sym)), 'dippers: same names in the same order', [dA, dC]);
  check(J(dA.map((r) => [r.stop, r.entry])) === J(dC.map((r) => [px(r.stop), px(r.entry)])), 'dippers: stop and entry = classic ruler', [dA, dC]);
  check(J(dA.map((r) => r.room)) === J(dC.map((r) => r.room)), 'dippers: room to first supply (open or multiple) = classic', [dA.map((r) => r.room), dC.map((r) => r.room)]);
  check(J(dA.map((r) => r.watch)) === J(dC.map((r) => r.watch)), 'dippers: watch-list edge marker = classic', [dA.map((r) => r.watch), dC.map((r) => r.watch)]);
  check(dC.every((r) => r.chart >= 1 && r.ruler === 1), 'each dipper card draws its price chart (real candles where a series exists, else the path line) and its ruler', dC);
  const nDipA = nums((await A.locator('[data-el=C2-D-DIP] summary').innerText()))[0];
  check(Number(await C.locator('[data-el=CC-DIP]').getAttribute('data-n')) === nDipA, 'dippers: total count = classic drawer count', nDipA);

  // ---- 5 coaches
  const lA = await A.$$eval('[data-el=C2-COACH] .c2-lane[data-coach]', (e) => e.map((x) => [x.dataset.coach, +x.dataset.n, +x.dataset.big, x.querySelectorAll('circle.c2-big').length, x.querySelectorAll('circle.c2-ring').length, x.querySelectorAll('rect.c2-lbin').length, (x.querySelector('.c2-linfo').textContent || '').replace(/\s+/g, ' ').trim(), [...x.querySelectorAll('text.c2-blabel')].flatMap((t) => (t.querySelector('title') || {}).textContent.split(', ')).sort()]));
  const lC = await C.$$eval('[data-el=CC-COACH] .cc-lane[data-coach]', (e) => e.map((x) => [x.dataset.coach, +x.dataset.n, +x.dataset.big, x.querySelectorAll('circle.cc-big').length, x.querySelectorAll('circle.cc-ring').length, x.querySelectorAll('rect.cc-lbin').length, `${x.dataset.n} · best ${x.dataset.best} ${x.dataset.bestG}`.trim(), [...x.querySelectorAll('text.cc-blab')].flatMap((t) => (t.querySelector('title') || {}).textContent.split(', ')).sort()]));
  check(lA.length === 4 && J(lA.map((r) => r.slice(0, 6))) === J(lC.map((r) => r.slice(0, 6))), 'coaches: same order, names flagged, big-buyer dots, ready rings, grade bins', [lA.map((r) => r.slice(0, 6)), lC.map((r) => r.slice(0, 6))]);
  check(J(lA.map((r) => r[6])) === J(lC.map((r) => r[6])), 'coaches: count, best name and grade = classic', [lA.map((r) => r[6]), lC.map((r) => r[6])]);
  check(J(lA.map((r) => r[7])) === J(lC.map((r) => r[7])), 'coaches: labelled names = classic (every big-buyer name labelled or folded into a neighbour; folding depends on the drawn width)', [lA.map((r) => r[7]), lC.map((r) => r[7])]);
  const cvA = (await txt(A, '[data-el=C2-COACH] .c2-verdict')).trim(), cvC = (await txt(C, '[data-el=CC-COACH-VERDICT] b')).trim();
  check(cvA.length > 0 && cvA === cvC, 'coach verdict = classic', [cvA, cvC]);
  const gA = await txt(A, '[data-el=C2-COACH-GATE]'), gC = await txt(C, '[data-el=CC-COACH-GATE]');
  check((gA === '' && gC === '') || (nums(gA)[0] === nums(gC)[0] && (/\((\w+)\)/.exec(gA) || [])[1] === (/now (\w+)/.exec(gC) || [])[1]), '"N setups off" note and the large-cap mood = classic', [gA, gC]);
  const linkA = nums(await txt(A, '[data-el=C2-COACH] .c2-lkey')), linkC = await C.locator('[data-el=CC-COACH]').getAttribute('data-linked');
  check(linkA[0] === Number(linkC) && nums(await txt(C, '[data-el=CC-COACHC] h2')).includes(linkA[0]), 'coaches: big-buyer names flagged by any coach = classic', [linkA, linkC]);

  // ---- drawers
  const sA = await A.locator('[data-el=C2-DRAWERS] summary').allInnerTexts(), sC = await C.locator('[data-el=CC-MORE] [data-el=C2-DRAWERS] summary').allInnerTexts();
  check(sA.length === 8 && J(sA) === J(sC), 'all eight drawers carried over in the last card', [sA, sC]);
  check((await txt(C, '[data-el=CC-MORE] [data-el=C2-EXPLAIN]')).trim() === (await txt(A, '[data-el=C2-EXPLAIN]')).trim(), 'explainer line = classic');

  // ---- stock card opens from a symbol (same handler as classic)
  await C.locator('[data-el=CC-RANK] .tn-sym').first().click(); await C.getByRole('dialog').waitFor({ timeout: 15000 }).catch(() => {});
  check(await C.getByRole('dialog').isVisible(), 'a symbol opens the stock card');
  await C.keyboard.press('Escape'); await C.waitForTimeout(300); check(await C.getByRole('dialog').count() === 0, 'Esc closes the stock card');
  const symBtns = await C.$$eval('main[data-el=CC] .tn-sym, main[data-el=CC] .cc-chip', (e) => e.filter((x) => x.tagName !== 'BUTTON').length);
  check(symBtns === 0, 'every stock symbol on the face is a button');

  // ---- page rules
  for (const el of ['CC-TILES', 'CC-RANKED', 'CC-READYC', 'CC-INDC', 'CC-DIPC', 'CC-COACHC', 'CC-MORE']) check(await C.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await C.$$eval('.c2-grid, .c2-block, .t2-band', (e) => e.length) === 0, 'no classic grid, block or band on the clean page');
  const old = await C.$$eval('main[data-el=CC] *', (e) => e.filter((x) => !x.closest('[data-el=CC-MORE]') && /(^|\s)(c2-|t2-|sr-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (c2-, t2-, sr-) outside the explain card', old.slice(0, 5));
  const face = await C.evaluate(() => {
    const main = document.querySelector('main[data-el=CC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title')) continue; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary').contains(el)) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue; out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), hover: !!el.closest('[title]') && el.closest('[title]') === el }); }
    return out;
  });
  check(face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|_[a-z]+_|\b(deliv_z|ticket_z|close_vs|score100|exceptionCount)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['sign_delivery', 'sign_volume', 'sign_group_sympathy', 'trio:PULLBACK']);
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
