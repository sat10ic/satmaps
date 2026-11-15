// TODAY, clean look (12 Nov 2026): the native build (web/src/views/today/TodayClean.tsx) must show the same datapoints as the classic
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// face (TodayV2Face, which verify_today.cjs checks). This script renders both looks, compares them value by value, then checks the clean
// page's own rules (every card present, no classic block or old class outside the explain card, plain words, 12 px minimum, repeated
// text marked, theme names and symbols are buttons, no horizontal overflow at 390, no page error).
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_today_clean.cjs
// Writes nothing.
//
// INVENTORY of the classic face (#today, 8 Nov 2026 payload) and where each item lives on the clean face:
//  band   mood line "Mood: <small/mid> · large caps <..>" + its hover (state sentence, net breadth, rose print, 50-day, W3 index)  -> TC-MOOD (+ same title)
//         120-session mood ribbon: date, mood, phase per cell, today outlined (small/mid mood)                                  -> TC-RIBBON cells
//         "N in 100 stocks above their 50-day average" + hover                                                                 -> TC-ABOVE50, tile TC-T-A50
//         "Tonight's file is still being written" line (half-written payload only)                                            -> TC-INCOMPLETE
//  hero   headline sentence (day type, mood, rose of N, window, leader) + hover rule                                          -> TC-HEAD (+ same title)
//         breadth bar: stocks rose / fell today, Nifty 500 today, open trades (+ hover)                                       -> TC-BREADTH, TC-N500, TC-OPEN, tile TC-T-STOCKS
//  ctrls  window 1D..6M, Themes/Industries, filter box, More filters (8 sort orders incl. rising count, surging only,
//         edge engine only, chip-mark legend), scope line "window: .. · lists: .."                                           -> TC-CTRL, TC-POP, TC-SCOPE
//  moves  header "Which themes moved ranked by <basis>"; mood each session (20 cells); 8 rows: name, stock count,
//         20 daily moves (each value in a hover), today's return, one cell per member stock (value + big buyers dot),
//         "k/n" share, "only k/n" reason, "n too small" for n < 5, row hover (rank, return, share, older 1-month label)        -> TC-MOVES rows (same titles), TC-MOODROW, TC-MOVES-BASIS
//  climb  header "Starting to climb k of N · ranked by share in a volume surge" (+ hover incl. first-rotation industries);
//         rows: inflow ▲, name, count, rank line 3m/1m/1w/today, ▲ places, "today ▼ k", 10-session stocks-up cells,
//         row hover (ranks, climb, share, surge %, busiest); key "grey = under 5 / rust ○ = below 3-month rank";
//         empty-state words                                                                                                  -> TC-CLIMB panels (same titles), TC-CLIMB-BASIS
//  scatter every group dot (x, share up, size, quadrant in hover), four quadrant counts, top-row labels, axis span            -> TC-SCATTER (same dot titles, data-q counts)
//  foot   cell legend, explainer line, five Read-more drawers (All N, Climbing in detail, Small groups (N), words, older),
//         "Analytics, not advice"                                                                                             -> TC-MORE (drawers reused as-is), TC-EXPLAIN, dc-foot
//  click  row / dot -> group drawer; Escape closes; climb row -> theme drawer                                                  -> same handlers
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const SLICE = path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'today_slice.json');
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };
const nums = (s) => ((s || '').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const sq = (s) => String(s || '').replace(/\s+/g, ' ').trim();
const short = (n) => (n.split(' - ')[0] || n).trim();

(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w, route) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    if (route) await route(p);
    await p.goto(BASE + '/?desk=' + look + '#today', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=TC-SCATTER] svg circle', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=TC-SCATTER] svg circle'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=TC-RIBBON] i', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=TC-RIBBON] i'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-today-v2="1"] [data-el="TD2-SCATTER"] circle', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-today-v2="1"] [data-el="TD2-SCATTER"] circle'), String(e).slice(0, 160))); await p.waitForSelector('[data-ribbon] .sr-cell', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-ribbon] .sr-cell'), String(e).slice(0, 160))); }
    await p.waitForTimeout(1500); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().then(sq).catch(() => '');
  const attr = (p, sel, a) => p.locator(sel).first().getAttribute(a).catch(() => null);
  check(await C.locator('[data-screen=today-clean] main[data-el=TC]').count() === 1 && await A.locator('[data-today-v2="1"]').count() === 1 && await C.locator('[data-today-v2]').count() === 0, 'each look renders its own component');

  // ---- band
  const moodA = await txt(A, '[data-el=TD2-MOOD]'), moodC = await txt(C, '[data-el=TC-MOOD]');
  check(moodA.length > 0 && moodA === moodC, 'mood line (small/mid + large caps) = classic', [moodA, moodC]);
  check(await attr(A, '[data-el=TD2-MOOD]', 'title') === await attr(C, '[data-el=TC-MOOD]', 'title'), 'mood hover (state sentence, breadth, 50-day, W3 index) = classic');
  const ribA = await A.$$eval('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', (/\bph-(\S+)/.exec(x.className) || [])[1], x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=TC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, (x.dataset.phase || 'none').toLowerCase(), x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood history: same 120 sessions, mood and phase each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);
  const a50A = nums(await txt(A, '[data-el=TD2-ABOVE50]'))[0], a50C = Number(await attr(C, '[data-el=TC-ABOVE50]', 'data-pct'));
  check(Number.isFinite(a50A) && a50A === a50C && nums(await txt(C, '[data-el=TC-ABOVE50] h3'))[0] === a50A && nums(await txt(C, '[data-el=TC-T-A50] b'))[0] === a50A, 'stocks above their 50-day average = classic (card and tile)', [a50A, a50C]);
  check((await attr(A, '[data-el=TD2-ABOVE50]', 'title')) === (await attr(C, '[data-el=TC-ABOVE50]', 'title')), '50-day hover = classic');
  check(await C.locator('[data-el=TC-INCOMPLETE]').count() === await A.locator('[data-el=TD2-INCOMPLETE]').count(), '"still being written" line present exactly when classic shows it');

  // ---- hero
  const headA = await txt(A, '[data-el=TD2-HEAD]'), headC = await txt(C, '[data-el=TC-HEAD]');
  check(headA.length > 0 && headA === headC, 'headline sentence = classic', [headA, headC]);
  check(await attr(A, '[data-el=TD2-HEAD]', 'title') === await attr(C, '[data-el=TC-HEAD]', 'title'), 'headline hover rule = classic');
  const brA = await txt(A, '[data-el=TD2-BREADTH] .td2-blab'), [advA, decA] = nums(brA);
  check(await attr(A, '[data-el=TD2-BREADTH]', 'title') === await attr(C, '[data-el=TC-BREADTH]', 'title') && Number(await attr(C, '[data-el=TC-BREADTH]', 'data-adv')) === advA && Number(await attr(C, '[data-el=TC-BREADTH]', 'data-dec')) === decA, 'stocks rose / fell today = classic', [brA]);
  check(J(nums(await txt(C, '[data-el=TC-T-STOCKS] b'))) === J([advA, decA]), 'tile: stocks rose vs fell = classic');
  const n500A = (/Nifty 500 (\S+) today/.exec(brA) || [])[1], openA = Number((/(\d+) open trades/.exec(brA) || [])[1]);
  check(!!n500A && (await txt(C, '[data-el=TC-N500] b')) === n500A + ' today', 'Nifty 500 today = classic', [n500A]);
  check(nums(await txt(C, '[data-el=TC-OPEN] b'))[0] === openA, 'open trades = classic', [openA]);
  const [roseH, ofH] = nums(headA);
  check(J(nums(await txt(C, '[data-el=TC-T-ROSE] b'))) === J([roseH, ofH]) && J([Number(await attr(C, '[data-el=TC-GROUPS]', 'data-rose')), Number(await attr(C, '[data-el=TC-GROUPS]', 'data-of'))]) === J([roseH, ofH]), 'tile and bar: groups that rose = headline counts', [roseH, ofH]);
  const leadH = (/\. (.+) led\.$/.exec(headA) || [])[1];
  check(!leadH || (await txt(C, '[data-el=TC-T-LEAD] b')) === leadH, 'tile: strongest group = headline leader', [leadH]);

  // ---- controls
  const segA = await A.$$eval('.td-controls .sm-window span', (e) => e.map((x) => x.textContent)), segC = await C.$$eval('[data-el=TC-CTRL] [aria-label=Window] button', (e) => e.map((x) => x.textContent));
  check(segA.length === 8 && J(segA) === J(segC), 'window options = classic', [segA, segC]);
  const grA = await A.$$eval('.td-controls .td-grain span', (e) => e.map((x) => x.textContent)), grC = await C.$$eval('[data-el=TC-CTRL] [aria-label="Group by"] button', (e) => e.map((x) => x.textContent));
  check(J(grA) === J(grC), 'grain options = classic', [grA, grC]);
  await A.locator('.td-more-btn').click(); await C.locator('[data-el=TC-MOREBTN]').click(); await A.waitForTimeout(200);
  const soA = await A.$$eval('.td-more-pop select option', (e) => e.map((x) => [x.value, x.textContent])), soC = await C.$$eval('[data-el=TC-POP] select option', (e) => e.map((x) => [x.value, x.textContent]));
  check(soA.length === 8 && J(soA) === J(soC), 'sort orders (incl. rising inflow count) = classic', [soA, soC]);
  const cbA = await A.$$eval('.td-more-pop input[type=checkbox]', (e) => e.map((x) => [x.checked, x.disabled])), cbC = await C.$$eval('[data-el=TC-POP] input[type=checkbox]', (e) => e.map((x) => [x.checked, x.disabled]));
  check(cbA.length === 2 && J(cbA) === J(cbC), 'surging-only and edge-only filters carried (same state)', [cbA, cbC]);
  await A.locator('.td-more-btn').click(); await C.locator('[data-el=TC-MOREBTN]').click();
  check((await txt(A, '[data-el=TD2-SCOPE]')) === (await txt(C, '[data-el=TC-SCOPE]')) && (await attr(A, '[data-el=TD2-SCOPE]', 'title')) === (await attr(C, '[data-el=TC-SCOPE]', 'title')), 'scope line and its hover = classic');

  // ---- 1 moves
  const movesA = async () => A.$$eval('[data-el=TD2-MOVES] [data-theme]', (e) => e.map((x) => ({ name: x.dataset.theme, title: x.title, days: [...x.querySelectorAll('svg.td2-rib rect title')].map((t) => t.textContent), cells: [...x.querySelectorAll('.td2-cells i')].map((i) => i.title), small: x.querySelector('[data-el=TD2-SHARE]').dataset.unranked === 'true',
    share: (x.querySelector('.td2-sl').textContent.match(/(\d+)\/(\d+)/) || []).slice(1).join('/'), only: /only/.test(x.querySelector('.td2-sl').textContent), ret: x.querySelector('.td2-rt').textContent, count: x.querySelector('.td2-mn em').textContent })));
  const movesC = async () => C.$$eval('[data-el=TC-MOVES] [data-theme]', (e) => e.map((x) => ({ name: x.dataset.theme, title: x.title, days: [...x.querySelectorAll('svg.tc-days rect title')].map((t) => t.textContent), cells: [...x.querySelectorAll('.tc-cells i')].map((i) => i.title), small: x.dataset.small === '1',
    share: (x.querySelector('.tc-share em').textContent.match(/(\d+) of (\d+)/) || []).slice(1).join('/'), only: /only/.test(x.querySelector('.tc-share em').textContent), ret: x.querySelector('.tc-ret b').textContent.split(' ')[0], retWin: x.querySelector('.tc-ret b').textContent.split(' ').slice(1).join(' '), count: String(parseInt(x.querySelector('.tc-mn em').textContent, 10)) })));
  const cmpMoves = async (tag) => {
    const mA = await movesA(), mC = await movesC();
    check(mA.length === 8 && J(mA.map((r) => r.name)) === J(mC.map((r) => r.name)), `${tag}moves: same ${mA.length} groups in the same order`, [mA.map((r) => r.name), mC.map((r) => r.name)]);
    const winW = { '': 'today', '5D ': '1 week', '5D industries ': '1 week' }[tag];
    check(mC.length > 0 && mC.every((r) => r.retWin === winW), `${tag}moves: each return carries its window in words (${winW})`, mC.map((r) => r.retWin));
    for (const k of ['title', 'ret', 'count', 'share', 'only', 'small']) check(J(mA.map((r) => r[k])) === J(mC.map((r) => r[k])), `${tag}moves: ${k} per row = classic`, [mA.map((r) => r[k]), mC.map((r) => r[k])]);
    check(mA.every((r) => r.days.length === 20) && J(mA.map((r) => r.days)) === J(mC.map((r) => r.days)), `${tag}moves: the 20 daily moves per row = classic (value by value)`, [mA[0] && mA[0].days.slice(-2), mC[0] && mC[0].days.slice(-2)]);
    check(J(mA.map((r) => r.cells)) === J(mC.map((r) => r.cells)), `${tag}moves: one cell per member stock, value and big-buyer mark = classic`, [mA[0] && mA[0].cells.slice(0, 3), mC[0] && mC[0].cells.slice(0, 3)]);
    return mA;
  };
  const mA = await cmpMoves('');
  const basisA = (/ranked by (.+)$/.exec(await txt(A, '[data-el=TD2-MOVES] h2')) || [])[1] || '';
  check(basisA.length > 0 && (await txt(C, '[data-el=TC-MOVES-BASIS]')).endsWith('ranked by ' + basisA), 'moves rank basis = classic', [basisA, await txt(C, '[data-el=TC-MOVES-BASIS]')]);
  const mrA = await A.$$eval('[data-el=TD2-MOVES] .td2-mhead rect title', (e) => e.map((x) => x.textContent)), mrC = await C.$$eval('[data-el=TC-MOODROW] rect title', (e) => e.map((x) => x.textContent));
  check(mrA.length === 20 && J(mrA) === J(mrC), 'mood behind each of the 20 sessions = classic', [mrA.slice(-2), mrC.slice(-2)]);
  check((await txt(C, '[data-el=TC-MOVESC] h2')).includes(short(mA[0].name)) && (await txt(C, '[data-el=TC-MOVESC] h2')).includes(mA[0].ret), 'card 1 title states the leader and its return');

  // ---- 2 scatter
  const dA = (await A.$$eval('[data-el=TD2-SCATTER] circle[data-dot] title', (e) => e.map((x) => x.textContent))).sort(), dC = (await C.$$eval('[data-el=TC-SCATTER] circle[data-dot] title', (e) => e.map((x) => x.textContent))).sort();
  check(dA.length >= 50 && J(dA) === J(dC), `scatter: same ${dA.length} dots (return, share up, size, quadrant)`, [dA.length, dC.length, dA.find((x, i) => x !== dC[i])]);
  const qA = Object.fromEntries((await A.$$eval('[data-el=TD2-SCATTER] .td2-ql', (e) => e.map((x) => x.textContent))).map((t) => [t.replace(/ \d+$/, ''), Number(t.match(/(\d+)$/)[1])]));
  const qC = Object.fromEntries(await C.$$eval('[data-el=TC-SCATTER] [data-q]', (e) => e.map((x) => [x.dataset.q, Number(x.dataset.n)])));
  check(Object.keys(qA).length === 4 && J(Object.keys(qA).sort().map((k) => qA[k])) === J(Object.keys(qA).sort().map((k) => qC[k])), 'scatter: four quadrant counts = classic', [qA, qC]);
  check(nums(await txt(C, '[data-el=TC-T-BROAD] b'))[0] === qA['broad rise'], 'tile: rose with most stocks = broad-rise count');
  const lA = (await A.$$eval('[data-el=TD2-SCATTER] .td2-dl', (e) => e.map((x) => x.textContent))).sort(), lC = (await C.$$eval('[data-el=TC-SCATTER] .tc-dl', (e) => e.map((x) => x.textContent))).sort();
  check(lA.length > 0 && J(lA) === J(lC), 'scatter: same groups labelled', [lA, lC]);
  const axA = await A.$$eval('[data-el=TD2-SCATTER] .td2-tl', (e) => e.map((x) => x.textContent)), axC = await C.$$eval('[data-el=TC-SCATTER] .tc-tick', (e) => e.map((x) => x.textContent));
  check(axC.includes(axA.find((t) => /^−|^-/.test(t))) && axC.includes(axA[axA.length - 1]), 'scatter: return axis span = classic', [axA, axC]);
  check((await txt(C, '[data-el=TC-SCATTER-SUB]')).includes('broad = half or more of its stocks moved with it'), 'scatter defines "broad" in plain words');

  // ---- 3 climb
  const cA = await A.$$eval('[data-el=TD2-CLIMB] [data-climb]', (e) => e.map((x) => ({ name: x.dataset.climb, title: x.title, n: x.dataset.n, back: x.dataset.fellback || '', rising: !!x.querySelector('.td2-in'), climb: (x.querySelector('.td2-cl').textContent.match(/▲\s*(\d+)/) || [])[1], below: (x.querySelector('.td2-back') || { textContent: '' }).textContent.replace(/\D/g, ''),
    cells: [...x.querySelectorAll('.viz-hs-c')].map((i) => (i.dataset.hcLines || '').split('\n')[1]), pts: x.querySelectorAll('[data-pt]').length })));
  const cC = await C.$$eval('[data-el=TC-CLIMB] [data-climb]', (e) => e.map((x) => ({ name: x.dataset.climb, title: x.title, n: x.dataset.n, back: x.dataset.fellback || '', rising: !!x.querySelector('[data-el=TC-INFLOW]'), climb: (x.querySelector('.tc-cnum b').textContent.match(/▲\s*(\d+)/) || [])[1], below: (/today ▼ (\d+)/.exec((x.querySelector('.tc-cnum em') || { textContent: '' }).textContent) || ['', ''])[1],
    cells: [...x.querySelectorAll('.tc-hc i')].map((i) => i.title.split(': ').slice(1).join(': ')), pts: x.querySelectorAll('[data-pt-kind]').length })));
  check(J(cA.map((r) => r.name)) === J(cC.map((r) => r.name)), `climb: same ${cA.length} themes in the same order`, [cA.map((r) => r.name), cC.map((r) => r.name)]);
  for (const k of ['title', 'n', 'back', 'rising', 'climb', 'below', 'cells', 'pts']) check(J(cA.map((r) => r[k])) === J(cC.map((r) => r[k])), `climb: ${k} per theme = classic`, [cA.map((r) => r[k]), cC.map((r) => r[k])]);
  const chA = await txt(A, '[data-el=TD2-CLIMB] h2'), chC = await txt(C, '[data-el=TC-CLIMB-BASIS]');
  check(chC.startsWith(chA.replace(/^Starting to climb /, '')), 'climb count and rank basis = classic', [chA, chC]);
  check(J(nums(await txt(C, '[data-el=TC-T-CLIMB] b'))) === J(nums(chA).slice(0, 2)), 'tile: starting to climb = classic count', [chA]);
  const fr = (/Industries new to the 5-session top 5: ([^.]*)\./.exec(await attr(A, '[data-el=TD2-CLIMB] h2', 'title')) || [])[1];
  check(!!fr && (await attr(C, '[data-el=TC-CLIMB-BASIS]', 'title')).includes(`top 5: ${fr}.`), 'first-rotation industries (hover) = classic', [fr]);
  const grey = await txt(A, '[data-el=TD2-CLIMB] .td2-grey');
  check(!grey || (await txt(C, '[data-el=TC-CLIMB]')) === grey, 'climb empty-state words = classic');

  // ---- drawers and explainer
  const sA = await A.locator('[data-el=TD2-MORE] > details > summary').allInnerTexts(), sC = await C.locator('[data-el=TC-MORE] [data-el=TD2-MORE] > details > summary').allInnerTexts();
  check(sA.length === 5 && J(sA) === J(sC), 'all five drawers carried over in the explain card (same counts)', [sA, sC]);
  check((await txt(A, '.coherence-explainer')) === (await txt(C, '[data-el=TC-EXPLAIN]')), 'explainer line = classic');
  const opened = await C.evaluate(async () => { const out = []; for (const d of document.querySelectorAll('[data-el=TC-MORE] [data-el=TD2-MORE] > details')) { d.open = true; await new Promise((r) => setTimeout(r, 400)); out.push(d.children.length > 1 && d.textContent.length > 40); d.open = false; await new Promise((r) => setTimeout(r, 100)); } return out; });
  check(opened.length === 5 && opened.every(Boolean), 'every drawer opens with content', opened);

  // ---- interactions: same handlers
  await C.locator('[data-el=TC-MOVES] [data-theme] .tc-theme').first().click(); await C.waitForTimeout(600);
  check(await C.locator('.np-scrim [role=dialog]').count() === 1 && (await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === mA[0].name, 'a theme name opens its group drawer');
  await C.keyboard.press('Escape'); await C.waitForTimeout(300); check(await C.locator('.np-scrim').count() === 0, 'Escape closes it');
  await C.locator('[data-el=TC-SCATTER] .tc-dl').first().click(); await C.waitForTimeout(500);
  check(await C.locator('.np-scrim [role=dialog]').count() === 1, 'a scatter label opens its group drawer'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  if (cC.length) {
    await C.locator('[data-el=TC-CLIMB] [data-climb] .tc-theme').first().click(); await C.waitForTimeout(500);
    check((await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === cC[0].name, 'a climbing theme opens its theme drawer'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
    const bs = C.locator('[data-el=TC-CLIMB] .tc-surge .tn-sym').first();
    if (await bs.count()) { const sym = await bs.innerText(); await bs.click(); await C.waitForTimeout(800); check((await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === sym, 'the busiest stock opens its stock card'); await C.keyboard.press('Escape'); await C.waitForTimeout(300); }
  }
  // window and grain switch through the same state: values follow the classic look
  await A.locator('.td-controls .sm-window span[data-value="5D"]').click(); await C.locator('[data-el=TC-CTRL] [aria-label=Window] button', { hasText: /^5D$/ }).click(); await A.waitForTimeout(700);
  check((await txt(A, '[data-el=TD2-HEAD]')) === (await txt(C, '[data-el=TC-HEAD]')), '5D: headline = classic', [await txt(A, '[data-el=TD2-HEAD]'), await txt(C, '[data-el=TC-HEAD]')]);
  await cmpMoves('5D ');
  await A.locator('.td-controls .td-grain span', { hasText: 'Industries' }).click(); await C.locator('[data-el=TC-CTRL] [aria-label="Group by"] button', { hasText: 'Industries' }).click(); await A.waitForTimeout(700);
  check((await txt(A, '[data-el=TD2-HEAD]')) === (await txt(C, '[data-el=TC-HEAD]')), '5D industries: headline = classic');
  await cmpMoves('5D industries ');
  const dA2 = (await A.$$eval('[data-el=TD2-SCATTER] circle[data-dot] title', (e) => e.map((x) => x.textContent))).sort(), dC2 = (await C.$$eval('[data-el=TC-SCATTER] circle[data-dot] title', (e) => e.map((x) => x.textContent))).sort();
  check(dA2.length > 0 && J(dA2) === J(dC2), '5D industries: scatter dots = classic', [dA2.length, dC2.length]);
  await C.fill('[data-el=TC-CTRL] input', 'cable'); await A.fill('.td-controls input', 'cable'); await A.waitForTimeout(500);
  check(J((await movesA()).map((r) => r.title)) === J((await movesC()).map((r) => r.title)), 'filter box narrows the list the same way');

  // ---- page rules
  for (const el of ['TC-TILES', 'TC-CTRL', 'TC-MOVESC', 'TC-MARKETC', 'TC-SCATTERC', 'TC-CLIMBC', 'TC-MORE']) check(await C.locator('main[data-el=TC] [data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await C.locator('main[data-el=TC] .dc-tile').count() === 6, 'six tiles');
  const old = await C.$$eval('main[data-el=TC] *', (e) => e.filter((x) => !x.closest('[data-el=TC-MORE]') && /(^|\s)(td2-|td-|t2-|sr-|sm-|viz-|tex-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (td2-, td-, t2-, sr-, sm-, viz-, tex-) outside the explain card', old.slice(0, 5));
  const Cf = await open('clean');
  const face = await Cf.evaluate(() => {
    const main = document.querySelector('main[data-el=TC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title,option')) continue; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary').contains(el)) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('.dc-tile, .tc-mrow, .tc-cpanel, .tc-stack, .tc-a50, .tc-facts > span, .dc-card-h, svg, .dc-legend, .tc-ctrl, .tc-share, .dc-head, .fz-top, [data-el=TC-MORE]');
      out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : '' }); }
    return out;
  });
  check(face.length > 100 && face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|dip-buy|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|\b(tw|seq20tw|surgeShare|reactorTop|up20|r3M|r1D|turnoverCr|n500r|openRisk)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const noWin = face.filter((x) => /\d%|\d+ of \d+|\d+ in 100/.test(x.s) && !/today|session|day|week|month|tonight|\b\d+[DM]\b|3 mo|1 wk/.test(x.ctx));
  check(noWin.length === 0, 'every percentage and "N of M" has its time window in words nearby', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 80)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const nb = await Cf.$$eval('main[data-el=TC] [data-theme-btn], main[data-el=TC] .tn-sym', (e) => e.filter((x) => x.tagName !== 'BUTTON' && x.getAttribute('role') !== 'button').length);
  check(nb === 0 && await Cf.locator('main[data-el=TC] [data-el=TC-MOVES] [data-theme] button').count() === 8, 'theme names and stock symbols on the face are buttons');
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  check(await P.locator('[data-el=TC-RIBBON] i').count() === 120 && await P.locator('[data-el=TC-MOVES] [data-theme]').count() === 8, '390: full ribbon and all eight rows kept');

  // ---- half-written payload (enrichment absent), served by interception: both looks say so and agree
  const full = JSON.parse(fs.readFileSync(SLICE, 'utf8'));
  for (const k of ['theme', 'industry']) for (const g of full.groups[k]) { for (const p of Object.keys(g.win)) { delete g.win[p].tw; delete g.win[p].lead; } for (const f of ['up20', 'surgeShare', 'surgeAccum', 'surgeDist', 'seq20tw', 'reactorTop', 'surgeN']) delete g[f]; }
  const route = (p) => p.route('**/data/today_slice.json*', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(full) }));
  const A2 = await open('classic', 1600, route), C2 = await open('clean', 1600, route);
  check(/still being written/.test(await txt(C2, '[data-el=TC-INCOMPLETE]')), 'half-written payload: "still being written" line shown');
  check((await txt(A2, '[data-el=TD2-HEAD]')) === (await txt(C2, '[data-el=TC-HEAD]')) && J((await A2.$$eval('[data-el=TD2-MOVES] [data-theme]', (e) => e.map((x) => x.title)))) === J((await C2.$$eval('[data-el=TC-MOVES] [data-theme]', (e) => e.map((x) => x.title)))), 'half-written payload: headline and rows (median) = classic');
  check((await txt(C2, '[data-el=TC-CLIMB]')) === (await txt(A2, '[data-el=TD2-CLIMB] .td2-grey')), 'half-written payload: climb words = classic', [await txt(C2, '[data-el=TC-CLIMB]')]);

  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
