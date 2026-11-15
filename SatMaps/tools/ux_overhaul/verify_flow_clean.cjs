// FLOW, clean look (12 Nov 2026): the native build must show the same datapoints as the classic face (which verify_flow.cjs checks
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// against the payloads). This script renders both looks and compares them value by value, then checks the clean page's own rules.
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_flow_clean.cjs
//
// INVENTORY of the classic face (FlowScreen + FlowV2Blocks, 8 Nov 2026 payload) and where each item lives on the clean face:
//  band     F2-HEAD-SMALL small/mid mood headline (+ hover: effective state, breadth sentence) ........ FC-HEAD-SMALL (+ same title)
//           F2-HEAD-LARGE large-cap mood · phase word · N sessions since the washout ..................... FC-HEAD-LARGE
//           ribbon: 120 sessions, mood per session, today outlined; legend sunny/bumpy/stormy ............. FC-RIBBON (same 120 cells)
//  hero     h1.fl-hero "Of N names on the list, C are coiling and E are both tight and strong." ............ FC-HERO
//           F2-VERDICT mood verdict word · "a coil is a watch signal, not an entry." (+ why-this-word hover) FC-VERDICT
//  stack    F2-STACK four segments loose / near / tight / ultra with counts; total; axis words ............. FC-STACK [data-seg]
//           F2-STACK-EDGE tight-and-strong count; stack hover (coiling, tight, tight-and-strong, tightest
//           zone, no-score count, missing list) ......................................................... FC-STACK-EDGE, FC-STACK title
//  block 1  rank header (basis, groups of 5+, state tag) ................................................. FC-GROUPS [data-rank-header]
//           per ranked industry: name (button -> coil map drawer zoomed), lead flag, share coiling, coiling/n,
//           one dot per name (kind edge / strong / weak, tightness in hover), edge-count marks, row hover ... FC-LEAD / FC-QUIET li[data-ind]
//           lead rows: 20-session up-share heat cells (value + date in hover) ................................ .fc-heat i[data-cell]
//           "all N groups together": rose / fell count per session (20) ...................................... FC-TOGETHER .fc-tcol
//           heat date range (first / last session) ............................................................ .fc-hx
//           small groups folded into one unranked row ("n too small"), dots for every name, coiling/n ......... li[data-small]
//           legend: tight and strong / strong / not strong / coiling zone 25 / tight 15 ...................... .fc-key
//  block 2  rank header (ranked by tightness today, state tag; hover: definitions, tightest-zone count) ....... FC-EDGES [data-rank-header]
//           zoomed plot: one dot + one label per tight-and-strong name, ring = tightest zone ................. FC-EDGES svg g[data-sym], .fc-ring
//           ranked list: rank, symbol (button -> stock card), tightness · strength, row hover (industry,
//           volume vs usual with the 8 Nov short-session flag, distance to pivot, tier) ...................... FC-EDGES li[data-sym] (same title)
//           "Not on this list: N tight names that are not strong yet." ..................................... FC-NOTIN
//  drawers  explainer line (three terms) ...................................................................... FC-EXPLAIN
//           five drawers: Coil map by industry, Coil ladder by group, Tight base vs strength, Read all values,
//           How to read (reused unchanged inside the "Explain this screen" card) .............................. FC-MORE details
//  footer   "Analytics tool — not investment advice ..." .................................................... .dc-foot
//  New on the clean face (drawn from the same rows, no new number): every name on one strength x tightness map (FC-ALL),
//  real daily candles for the tight-and-strong names (FC-CARD, bars from lib/bars.ts), six tiles restating the counts.
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };
const nums = (s) => ((s || '').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const sq = (s) => (s || '').replace(/\s+/g, ' ').trim();
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#flow', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=FC-LEAD] li[data-ind]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=FC-LEAD] li[data-ind]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=FC-RIBBON] i', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=FC-RIBBON] i'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=FC-CARD] svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=FC-CARD] svg'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=FC-ALL] circle', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=FC-ALL] circle'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=F2-GROUPS] li[data-ind]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=F2-GROUPS] li[data-ind]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=F2-BAND] [data-ribbon]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=F2-BAND] [data-ribbon]'), String(e).slice(0, 160))); }
    await p.waitForTimeout(1500); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  const attr = (p, sel, a) => p.locator(sel).first().getAttribute(a).catch(() => null);
  check(await C.locator('[data-screen=flow-clean]').count() >= 1 && await A.locator('[data-screen=flow-v2]').count() === 1 && await C.locator('main.f2').count() === 0, 'each look renders its own component');

  // ---- band
  const hsA = sq(await txt(A, '[data-el=F2-HEAD-SMALL]')), hsC = sq(await txt(C, '[data-el=FC-HEAD-SMALL]'));
  check(hsA.length > 0 && hsA === hsC, 'small/mid mood headline = classic', [hsA, hsC]);
  const hsTA = await attr(A, '[data-el=F2-HEAD-SMALL] [title], [data-el=F2-HEAD-SMALL] [data-detail]', 'title'), hsTC = await attr(C, '[data-el=FC-HEAD-SMALL]', 'title');
  const hsDetA = await A.evaluate(() => document.querySelector('[data-el=F2-HEAD-SMALL]').outerHTML);
  check(hsTC && hsTC.includes('effective_state') && (hsTA === hsTC || hsDetA.replace(/&amp;/g, '&').includes(hsTC.split(' (setups')[0].split('. ').pop())), 'small/mid headline hover (state, breadth sentence) = classic', [hsTA, hsTC]);
  const hlA = sq(await txt(A, '[data-el=F2-HEAD-LARGE]')), hlC = sq(await txt(C, '[data-el=FC-HEAD-LARGE]'));
  check(hlA.length > 0 && hlA === hlC, 'large-cap mood, phase, sessions since the washout = classic', [hlA, hlC]);
  const ribA = await A.$$eval('[data-el=F2-BAND] [data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=FC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood history: same 120 sessions, same mood each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);

  // ---- hero and verdict
  const heroA = sq(await txt(A, 'h1.fl-hero')), heroC = sq(await txt(C, '[data-el=FC-HERO]'));
  check(heroA.length > 0 && heroA === heroC, 'headline sentence = classic', [heroA, heroC]);
  const vA = sq(await txt(A, '[data-el=F2-VERDICT]')), vC = sq(await txt(C, '[data-el=FC-VERDICT]')).replace(/^Coil signal: /, '');
  check(vA.length > 0 && vA === vC, 'verdict word and watch rule = classic', [vA, vC]);
  check(await attr(C, '[data-el=FC-VERDICT]', 'title') === await attr(A, '[data-el=F2-VERDICT] [title]', 'title') || (await attr(C, '[data-el=FC-VERDICT]', 'title') || '').startsWith('No coil or tightness lane'), 'verdict "why this word" note carried');

  // ---- stacked bar
  const segA = await A.$$eval('[data-el=F2-STACK] [data-seg]', (e) => e.map((x) => [x.dataset.seg, +x.dataset.n]));
  const segC = await C.$$eval('[data-el=FC-STACK] [data-seg]', (e) => e.map((x) => [x.dataset.seg, +x.dataset.n]));
  check(segA.length === 4 && J(segA) === J(segC), 'stack: loose / near / tight / ultra counts = classic', [segA, segC]);
  const slabC = nums(await txt(C, '[data-el=FC-STACK] .fc-slab'));
  check(J(slabC) === J(segA.map((s) => s[1])), 'stack: the four counts are printed on the face', slabC);
  const eA = await attr(A, '[data-el=F2-STACK-EDGE]', 'data-n'), eC = await attr(C, '[data-el=FC-STACK-EDGE]', 'data-n');
  check(eA != null && eA === eC, 'stack: tight-and-strong count = classic', [eA, eC]);
  const stA = await attr(A, '[data-el=F2-STACK]', 'title'), stC = await attr(C, '[data-el=FC-STACK]', 'title');
  check(stA && stA === stC, 'stack hover (coiling, tight, tightest zone, no-score count, missing list) = classic', [stA, stC]);
  check(await attr(A, '[data-el=F2-STACK]', 'data-total') === await attr(C, '[data-el=FC-STACK]', 'data-total'), 'stack total = classic');

  // ---- block 1 groups
  const gA = await A.$$eval('[data-el=F2-GROUPS] li[data-ind]', (e) => e.map((x) => ({ ind: x.dataset.ind, lead: x.dataset.lead === 'true', rank: x.dataset.rank, share: x.dataset.share, n: +x.dataset.n, cn: (x.querySelector('.f2-share em') || {}).textContent || '',
    dots: [...x.querySelectorAll('circle[data-sym]')].map((c) => c.dataset.sym + ':' + c.dataset.kind).sort(), tips: [...x.querySelectorAll('circle[data-sym] title')].map((t) => t.textContent).sort(), marks: x.querySelectorAll('.f2-ecount i').length,
    heat: [...x.querySelectorAll('.f2-heat rect[data-cell] title')].map((t) => t.textContent), title: x.title })));
  const gC = await C.$$eval('[data-el=FC-GROUPS] li[data-ind]', (e) => e.map((x) => ({ ind: x.dataset.ind, lead: x.dataset.lead === 'true', rank: x.dataset.rank, share: x.dataset.share, n: +x.dataset.n, cn: `${x.dataset.coiling}/${x.dataset.n}`, shown: (x.querySelector('.fc-share b') || {}).textContent || '',
    dots: [...x.querySelectorAll('circle[data-sym]')].map((c) => c.dataset.sym + ':' + c.dataset.kind).sort(), tips: [...x.querySelectorAll('circle[data-sym] title')].map((t) => t.textContent).sort(), marks: x.querySelectorAll('.fc-chip').length,
    heat: [...x.querySelectorAll('.fc-heat i[data-cell]')].map((t) => t.title), title: x.title, btn: (x.querySelector('button.fc-gname') || {}).textContent || '' })));
  check(gA.length >= 10 && J(gA.map((r) => [r.ind, r.lead, r.rank])) === J(gC.map((r) => [r.ind, r.lead, r.rank])), `groups: same ${gA.length} ranked industries, same order, same lead flag`, [gA.map((r) => r.ind), gC.map((r) => r.ind)]);
  for (const k of ['share', 'n', 'cn', 'dots', 'tips', 'marks', 'heat']) check(J(gA.map((r) => r[k])) === J(gC.map((r) => r[k])), `groups: ${k} per industry = classic`, gA.map((r, i) => [r.ind, r[k], (gC[i] || {})[k]]).filter((x) => J(x[1]) !== J(x[2])).slice(0, 3));
  check(gC.every((r) => r.shown === r.cn.replace('/', ' of ') && r.btn === r.ind), 'groups: coiling count printed and the name is a button on every row', gC.filter((r) => r.shown !== r.cn.replace('/', ' of ')).slice(0, 3));
  check(J(gA.map((r) => r.title)) === J(gC.map((r) => r.title)), 'groups: row hover (coiling, tight, tightest zone, medians, tightest names, up-share series) = classic', gA.map((r, i) => [r.title, (gC[i] || {}).title]).filter((x) => x[0] !== x[1]).slice(0, 2));
  const togA = await A.$$eval('[data-el=F2-TOGETHER] svg g title', (e) => e.map((t) => t.textContent));
  const togC = await C.$$eval('[data-el=FC-TOGETHER] .fc-tcol', (e) => e.map((t) => t.title));
  check(togA.length === 20 && J(togA) === J(togC), 'groups together: rose / fell count per session (20) = classic', [togA.length, togC.length, togA[0], togC[0]]);
  check(sq(await txt(A, '[data-el=F2-TOGETHER] .f2-gname')).replace(/^all/, 'All') === sq(await txt(C, '[data-el=FC-TOGETHER] .fc-gn')), 'groups together: group count = classic');
  const hxA = await A.$$eval('[data-el=F2-LEAD] .f2-hx b', (e) => [e[0].textContent, e[2].textContent]), hxC = await C.$$eval('[data-el=FC-GROUPS] .fc-hx b', (e) => [e[0].textContent, e[2].textContent]);
  const md = (s) => { const m = /^(\d\d)-(\d\d)$/.exec(s); return m ? new Date(Date.UTC(2026, +m[1] - 1, +m[2])).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' }) : s; };
  check(J(hxA.map(md)) === J(hxC), 'heat strip first and last session = classic', [hxA, hxC]);
  const smA = await A.$eval('[data-el=F2-GROUPS] li[data-small]', (x) => ({ text: x.querySelector('.f2-gname').textContent, cn: (x.querySelector('.f2-share em') || {}).textContent, dots: [...x.querySelectorAll('circle[data-sym]')].map((c) => c.dataset.sym + ':' + c.dataset.kind).sort() })).catch(() => null);
  const smC = await C.$eval('[data-el=FC-GROUPS] li[data-small]', (x) => ({ text: x.querySelector('.fc-gname').textContent, cn: `${x.dataset.coiling}/${x.dataset.n}`, unranked: x.dataset.unranked, dots: [...x.querySelectorAll('circle[data-sym]')].map((c) => c.dataset.sym + ':' + c.dataset.kind).sort() })).catch(() => null);
  check((smA == null && smC == null) || (smA && smC && smA.text.split(' · ')[0] === smC.text.split(',')[0] && smA.cn === smC.cn && J(smA.dots) === J(smC.dots) && smC.unranked === 'true' && /not ranked/.test(smC.text)), 'small groups row: same count, coiling/n, every name drawn, marked not ranked', [smA && smA.text, smC && smC.text, smA && smA.cn, smC && smC.cn]);
  const allDotsA = await A.$$eval('[data-el=F2-GROUPS] circle[data-sym]', (e) => e.length), allDotsC = await C.$$eval('[data-el=FC-GROUPS] circle[data-sym]', (e) => e.length);
  check(allDotsA > 0 && allDotsA === allDotsC, 'groups: every name on the list drawn once', [allDotsA, allDotsC]);
  const rh1A = sq(await txt(A, '[data-el=F2-GROUPS] [data-rank-header]')), rh1C = sq(await txt(C, '[data-el=FC-GROUPS] [data-rank-header]'));
  check(rh1A === rh1C, 'groups rank basis and state scope = classic', [rh1A, rh1C]);

  // ---- block 2 tight and strong
  const rowsA = await A.$$eval('[data-el=F2-EDGES] li[data-sym]', (e) => e.map((x) => ({ s: x.dataset.sym, rank: x.dataset.rank, rmv: x.dataset.rmv, tv: x.querySelector('.f2-tv').textContent, title: x.title })));
  const rowsC = await C.$$eval('[data-el=FC-EDGES] li[data-sym]', (e) => e.map((x) => ({ s: x.dataset.sym, rank: x.dataset.rank, rmv: x.dataset.rmv, tv: `${x.querySelector('.fc-etrack b').textContent} · ${x.querySelector('.fc-strack b').textContent}`, title: x.title, btn: (x.querySelector('button.tn-sym') || {}).textContent })));
  check(rowsA.length >= 1 && J(rowsA.map((r) => [r.s, r.rank, r.rmv])) === J(rowsC.map((r) => [r.s, r.rank, r.rmv])), `tight and strong: same ${rowsA.length} names, ranked by tightness`, [rowsA.map((r) => r.s), rowsC.map((r) => r.s)]);
  check(J(rowsA.map((r) => r.tv)) === J(rowsC.map((r) => r.tv)), 'tight and strong: tightness and strength per name = classic', [rowsA.map((r) => r.tv), rowsC.map((r) => r.tv)]);
  check(J(rowsA.map((r) => r.title)) === J(rowsC.map((r) => r.title)), 'tight and strong: row hover (industry, volume with the short-session flag, distance to pivot, tier) = classic', rowsA.map((r, i) => [r.title, (rowsC[i] || {}).title]).filter((x) => x[0] !== x[1]).slice(0, 2));
  check(rowsC.every((r) => r.btn === r.s), 'tight and strong: every symbol is a button');
  const plA = await A.$$eval('[data-el=F2-EDGES] svg.f2-eplot', (e) => e.length ? { dots: [...e[0].querySelectorAll('g[data-sym]')].map((g) => g.dataset.sym).sort(), labels: [...e[0].querySelectorAll('text.f2-plab')].map((t) => t.textContent).sort(), rings: e[0].querySelectorAll('circle.f2-ring').length } : null);
  const plC = await C.$$eval('[data-el=FC-EDGES] svg.fc-eplot', (e) => e.length ? { dots: [...e[0].querySelectorAll('g[data-sym]')].map((g) => g.dataset.sym).sort(), labels: [...e[0].querySelectorAll('text.fc-plab')].map((t) => t.textContent).sort(), rings: e[0].querySelectorAll('circle.fc-ring').length } : null);
  check(J(plA) === J(plC), 'zoomed plot: one dot and one label per name, same tightest-zone rings', [plA, plC]);
  const rh2A = sq(await txt(A, '[data-el=F2-EDGES] [data-rank-header]')), rh2C = sq(await txt(C, '[data-el=FC-EDGES] [data-rank-header]'));
  check(rh2A === rh2C && await attr(A, '[data-el=F2-EDGES] [data-rank-header]', 'title') === await attr(C, '[data-el=FC-EDGES] [data-rank-header]', 'title'), 'tight and strong rank header and its hover = classic', [rh2A, rh2C]);
  const niA = sq(await txt(A, '[data-el=F2-EDGES] .f2-notin')), niC = sq(await txt(C, '[data-el=FC-NOTIN]'));
  check(niA.length > 0 && niA === niC, '"not on this list" count = classic', [niA, niC]);

  // ---- new forms on the clean face, from the same rows
  const allC = await C.$eval('[data-el=FC-ALL]', (x) => ({ n: x.querySelectorAll('circle[data-sym]').length, edge: [...x.querySelectorAll('circle[data-kind=edge]')].map((c) => c.dataset.sym).sort() }));
  check(allC.n === allDotsA && J(allC.edge) === J(rowsA.map((r) => r.s).sort()), 'strength x tightness map: one dot per name, teal dots = exactly the tight-and-strong names', [allC.n, allC.edge.length]);
  const cardsC = await C.$$eval('[data-el=FC-CARD]', (e) => e.map((x) => ({ s: x.dataset.sym, rmv: x.dataset.rmv, title: x.title, bars: +x.dataset.bars, kind: x.dataset.kind, nums: x.querySelector('.fc-cnum').innerText })));
  check(cardsC.length === Math.min(6, rowsA.length) && J(cardsC.map((c) => c.s)) === J(rowsA.slice(0, 6).map((r) => r.s)) && cardsC.every((c, i) => c.title === rowsA[i].title && c.rmv === rowsA[i].rmv), 'candle cards: the tightest names first, same values and hover as the classic list', cardsC.map((c) => c.s));
  check(cardsC.every((c, i) => J(nums(c.nums).slice(0, 2)) === J(nums(rowsA[i].tv))), 'candle cards: tightness and strength printed = classic', cardsC.map((c) => c.nums));
  check(cardsC.every((c) => c.bars >= 10 && (c.kind === 'ohlc' || c.kind === 'closes')), 'candle cards: every card draws a real daily series', cardsC.map((c) => [c.s, c.kind, c.bars]));
  const more = C.locator('[data-el=FC-SHORT-MORE]');
  if (rowsA.length > 6) { check(nums(await more.innerText())[0] === rowsA.length - 6, '"+N more" carries the rest of the list'); await more.click(); await C.waitForTimeout(2500);
    check(J(await C.$$eval('[data-el=FC-CARD]', (e) => e.map((x) => x.dataset.sym))) === J(rowsA.map((r) => r.s)), 'one click shows a card for every tight-and-strong name'); await more.click(); }

  // ---- tiles
  const hn = nums(heroA); // [total, coiling, edges]
  check(J(nums(await txt(C, '[data-el=FC-T-COIL] b'))) === J([hn[1], hn[0]]), 'tile: coiling of total = headline');
  check(nums(await txt(C, '[data-el=FC-T-EDGE] b'))[0] === hn[2], 'tile: tight and strong = headline');
  check(nums(await txt(C, '[data-el=FC-T-PRIME] b'))[0] === nums(/tightest zone \(tight and strength 85\+\) (\d+)/.exec(stA)[0]).pop(), 'tile: tightest zone = classic stack hover');
  const mostA = [...gA.filter((r) => r.lead)].sort((a, b) => b.marks - a.marks)[0];
  check(nums(await txt(C, '[data-el=FC-T-MOST] b'))[0] === mostA.marks && sq(await txt(C, '[data-el=FC-T-MOST] button')) === mostA.ind, 'tile: group with the most tight-and-strong names = classic marks', [mostA.ind, mostA.marks]);
  const top1 = gA.find((r) => r.rank === '1');
  check(top1 && J(nums(await txt(C, '[data-el=FC-T-SHARE] b'))) === J(nums(top1.cn)) && sq(await txt(C, '[data-el=FC-T-SHARE] button')) === top1.ind, 'tile: most coiled group = rank 1 of the classic ranking', top1);
  check(nums(await txt(C, '[data-el=FC-T-NOTSTRONG] b'))[0] === nums(niA)[0], 'tile: tight, not strong yet = classic');

  // ---- drawers, explainer, footer
  const sA = await A.locator('main.f2 details > summary').allInnerTexts(), sC = await C.locator('[data-el=FC-MORE] details > summary').allInnerTexts();
  check(sA.length === 5 && J(sA) === J(sC), 'all five drawers carried over in the last card', [sA, sC]);
  check(sq(await txt(C, '[data-el=FC-EXPLAIN]')) === sq(await txt(A, '.t2-explain[data-explains=flow]')), 'explainer line = classic');
  check(sq(await txt(C, 'main[data-el=FC] .dc-foot')) === sq(await txt(A, '.f2-footer')).replace(/ — /, ' — '), 'footer = classic', [await txt(C, 'main[data-el=FC] .dc-foot'), await txt(A, '.f2-footer')]);

  // ---- interactions: same handlers as classic
  await C.locator('[data-el=FC-EDGES] li[data-sym] button.tn-sym').first().click(); await C.getByRole('dialog').waitFor({ timeout: 15000 }).catch(() => {});
  check(await C.locator(`[role=dialog][aria-label="${rowsA[0].s}"]`).count() === 1, 'a symbol opens the stock card');
  await C.keyboard.press('Escape'); await C.waitForTimeout(300); check(await C.getByRole('dialog').count() === 0, 'Esc closes the stock card');
  const dsym = await C.locator('[data-el=FC-ALL] circle[data-kind=edge]').first().getAttribute('data-sym');
  await C.locator('[data-el=FC-ALL] circle[data-kind=edge]').first().dispatchEvent('click'); await C.waitForTimeout(400);
  check(await C.locator(`[role=dialog][aria-label="${dsym}"]`).count() === 1, 'a dot on the map opens the stock card', dsym);
  await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  const g0 = gC[0].ind;
  await C.locator(`[data-el=FC-LEAD] li[data-ind="${g0}"] button.fc-gname`).click();
  await C.locator('[data-el=F2-D-MAP] .cv-btn').waitFor({ timeout: 15000 }).catch(() => {});
  const zoom = await C.evaluate(() => ({ open: document.querySelector('[data-el=F2-D-MAP]')?.open, title: document.querySelector('[data-el=F2-D-MAP] svg[aria-label$="names by tightness and relative strength"]')?.getAttribute('aria-label') ?? '' }));
  check(zoom.open && zoom.title.startsWith(g0), 'a group name opens the coil map drawer zoomed into that group (as on classic)', [g0, zoom]);
  const symBtns = await C.$$eval('main[data-el=FC] .tn-sym, main[data-el=FC] .fc-chip, main[data-el=FC] .fc-gname:not(.is-small)', (e) => e.filter((x) => x.tagName !== 'BUTTON').length);
  check(symBtns === 0, 'every stock symbol and group name on the face is a button');

  // ---- page rules (fresh clean page)
  const R = await open('clean');
  for (const el of ['FC-TILES', 'FC-STACKC', 'FC-ALLC', 'FC-EDGEC', 'FC-SHORTC', 'FC-GROUPSC', 'FC-MORE']) check(await R.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await R.$$eval('main[data-el=FC] [data-el=FC-MORE] details', (e) => e.filter((d) => d.open).length) === 0, 'drawers closed at load');
  const old = await R.$$eval('main[data-el=FC] *', (e) => e.filter((x) => !x.closest('[data-el=FC-MORE]') && /(^|\s)(fl2-|fl-|f2-|t2-|sr-|c2-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (fl2-, fl-, f2-, t2-, sr-, c2-) outside the explain card', old.slice(0, 5));
  const style = await R.evaluate(() => {
    const out = { black: [], hatch: 0, mono: [], glyph: false };
    for (const x of document.querySelectorAll('main[data-el=FC] *')) {
      if (x.closest('[data-el=FC-MORE]')) continue; const cs = getComputedStyle(x), r = x.getBoundingClientRect();
      if (/rgb\(0, 0, 0\)|rgb\(18, 1[78], 1[67]\)|rgb\(20, 20, 19\)/.test(cs.backgroundColor) && r.width > 6 && r.height > 6 && !x.closest('.dc-seg')) out.black.push(x.getAttribute('class'));
      if (/is-hatch|hatch/.test(x.getAttribute('class') || '') || x.tagName.toLowerCase() === 'pattern' || /repeating-linear-gradient/.test(cs.backgroundImage)) out.hatch++;
      if (/mono/i.test(cs.fontFamily) && x.childNodes.length && [...x.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) out.mono.push(x.tagName + '.' + (x.getAttribute('class') || ''));
    }
    out.glyph = /◆/.test(document.querySelector('main[data-el=FC]').innerText.replace(document.querySelector('[data-el=FC-MORE]').innerText, ''));
    return out;
  });
  check(style.black.length === 0 && style.hatch === 0 && style.mono.length === 0 && !style.glyph, 'no old drawing style outside the explain card (black squares, hatch, mono text, ◆ glyph)', style);
  const face = await R.evaluate(() => {
    const main = document.querySelector('main[data-el=FC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title')) continue; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary').contains(el)) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('p, li, .dc-tile, .fc-card, .dc-card-h, svg, .fc-grow, .fc-qrow, .fc-ebar, .fc-slab'); out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : s }); }
    return out;
  });
  check(face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|dip-buy|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|_[a-z]+_|\b(rmvTrue|rsPct|flowCohort|primeCoil|tightState|distToPivotPct|rvol20|alphaRank|up20)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const WIN = /session|day|today|tonight|week|month/i;
  const noWin = face.filter((x) => /%|\bof 100\b|\bin 100\b/.test(x.s) && !WIN.test(x.ctx));
  check(noWin.length === 0, 'every percentage or "N of 100" has its time window in words nearby', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 120)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const tones = await R.evaluate(() => { const cs = getComputedStyle(document.querySelector('.dc-root')); return { teal: cs.getPropertyValue('--dc-teal').trim(), amber: cs.getPropertyValue('--dc-amber').trim(), edge: getComputedStyle(document.querySelector('[data-el=FC-ALL] circle[data-kind=edge]')).fill, down: getComputedStyle(document.querySelector('[data-el=FC-TOGETHER] .fc-tcol i.is-dn')).backgroundColor }; });
  const hex = (h) => { const m = /^#(..)(..)(..)$/.exec(h); return m ? `rgb(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)})` : h; };
  check(tones.edge === hex(tones.teal) && tones.down === hex(tones.amber), 'colour roles: tight-and-strong = teal, groups falling = amber', tones);
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['tightness', 'sign_compression', 'combo_vcp', 'descriptive_list']);
    for (const el of ['FC-STACKC', 'FC-EDGEC']) check((await Fp.locator(`[data-el=${el}] p.cl-fnd[data-finding=descriptive_list]`).count()) === 1, `study findings: owner's line (descriptive list, no measured net edge) on ${el}`);
    check(L.some((x) => x.id === 'tightness' && x.mode === 'note') && (await Fp.locator('.dc-head p.cl-fnd[data-mode=note][data-finding=tightness]').count()) === 1, 'study findings: the page head says coiling is a description, not a sign a move is near (tightness note)');
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
