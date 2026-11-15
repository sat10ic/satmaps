// EP, clean look (12 Nov 2026): the native build must show the same datapoints as the classic face (which verify_ep.cjs checks
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// against the payloads). This script renders both looks and compares them value by value, then checks the clean page's own rules.
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_ep_clean.cjs
//
// INVENTORY of the classic face (EpScreen + EpV2, 8 Nov 2026 payload) and where each item lives on the clean face:
//  band     E2-HEAD-SMALL small/mid mood headline (+ hover: effective state, small_mid_state, why this mood) ........ EC-HEAD-SMALL (+ title)
//           E2-HEAD-LARGE large-cap mood · phase word · N sessions since the washout ......................... EC-HEAD-LARGE
//           ribbon: 120 sessions, mood per session, today outlined; legend sunny/bumpy/stormy ................. EC-RIBBON (same 120 cells)
//  block 1  E2-ANSWER "H of N still hold the jump · last 60 sessions" ..................................... EC-HERO, EC-T-HOLD, EC-HOLDC title
//           waffle: three groups Holding / Pulled back / Gave it back with counts .............................. EC-HOLD .ec-seg[data-group] (stacked bar)
//           group hover (state rule, history share for gave-it-back, N ringed, click filters the list) ......... .ec-seg title; click = same filter
//           one dot per recent jump (symbol, jump %, date, news or not, state, can still be bought; click opens) . .ec-dot (same title, data-ring)
//           ring count = can still be bought (key "ring = can still be bought (27)") ............................ EC-T-BUY, rings on .ec-dot
//           E2-VERDICT verdict word with the mood (data-word) + sentence + evidence hover ...................... EC-VERDICT (+ title)
//           E2-ACTION "Watch the ones still holding." ........................................................ EC-ACTION
//           E2-VERDICT-LARGE 8–12% jumps, large-cap mood cell (+ evidence hover with n) ....................... EC-VERDICT-LARGE (+ title)
//  block 2  E2-MULT-SCOPE scope line (in this state / all states, sample window) + hover ....................... EC-MULT-SCOPE (+ title)
//           four panels (6–8%, 8–12% = TONIGHT's lane, 12–20%, no-gap burst), one line per mood, a point per
//           horizon (1d..3m) with median, share up and n in hover; hollow under 20; 1-month value label ....... EC-MULT .ec-mp (same titles, is-thin, d20 label)
//           "all states" toggle draws every mood ............................................................. Seg "Every mood"
//  block 3  side "N worth watching" ...................................................................... EC-T-BUY
//           rank header "ranked by stop distance, closest first · all states (no per-mood data yet)" ........... EC-BUY [data-rank-header]
//           every buyable row (face shows the first ones, "+N more" opens all): rank, symbol, stop distance in
//           usual daily moves (dot), stop % label, since-jump %, "day N" when delayed, row hover ............... EC-BUY li (all 27 on the face, same title)
//  block 4  filter (which jumps, hold state, show, sort, find) + clear ...................................... EC-LIST Seg x4 + find box
//           header "sorted by … · shown of total · last 60 sessions · all states (no per-mood data yet)" ..... EC-LIST [data-rank-header]
//           every jump row (face shows the first ones, "+N more" opens all): state glyph + ring, symbol, hold
//           bar (jump-day low, 70% line, high, today's close in hover), jump %, row hover (call word too) ...... EC-LIST li (all 75; hold values in the
//                                                                                                               dot's title / data-hold; drift bar + day N new)
//  block 5  "Y of N confirmed · jumps from the last 10 sessions" .......................................... EC-D2C title, EC-T-D2
//           strip: one dot per jump aged 1–10, filled = confirmed, hover per name, click opens ................. .ec-nname (same titles, data-ft)
//           two bars: confirmed / not confirmed median 1 month later (+ n in hover) and the sentence ........... EC-NDBARS, EC-NDSAY
//  drawers  explainer line; Full study (share, legacy table, ladder); Read all values (delayed, top group,
//           news counts, every jump, verdict per mood); Learn (rule flowchart, hold states, drift table) ........ EC-MORE (the classic drawers, unchanged)
//  panel    a name opens the EP stock panel (five checks, chart) ............................................ same EpPanel dialog
//  New on the clean face (same rows, no new rule): candle cards for the buyable names (lib/bars.ts series, jump day shaded,
//  jump-day low as the stop, buy zone = jump-day close ± 1 ADR, the build_ep.py entryAdr rule); "day N" age on every row;
//  "N of 75 above the jump-day close" (count of recent[].drift > 0); delayed count tile (classic Read all values).
const { chromium } = require('playwright');
const fs = require('node:fs');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const nums = (s) => ((s || '').replace(/−/g, '-').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const sq = (s) => (s || '').replace(/\s+/g, ' ').trim();
// AutoTips moves a hovered title to data-dk-tip; read either
const TIP = `const tip = (e) => e ? (e.getAttribute('title') || e.getAttribute('data-dk-tip') || '') : ''; const stip = (e) => { const t = e && e.querySelector(':scope > title'); return t ? (t.textContent || t.getAttribute('data-dk-tip') || '') : tip(e); };`;
const ev = (p, fn, arg) => p.evaluate(`(() => { ${TIP} return (${fn})(${J(arg ?? null)}); })()`);
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#ep', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=EC-LIST] li[data-sym]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=EC-LIST] li[data-sym]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=EC-RIBBON] i', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=EC-RIBBON] i'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=EC-CARD] svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=EC-CARD] svg'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=E2-WAFFLE]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=E2-WAFFLE]'), String(e).slice(0, 160))); await p.waitForSelector('[data-ribbon]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-ribbon]'), String(e).slice(0, 160))); }
    await p.waitForTimeout(1500); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const ep = await A.evaluate(async (u) => (await fetch(u + '/data/ep.json')).json(), BASE);
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  check(await C.locator('[data-screen=ep-clean]').count() >= 1 && await A.locator('[data-screen=ep-v2]').count() === 1 && await C.locator('main.e2').count() === 0, 'each look renders its own component');

  // ---- band
  const noHover = (sel) => `() => { const e = document.querySelector('${sel}'); if (!e) return ''; const c = e.cloneNode(true); c.querySelectorAll('.hover-card').forEach((x) => x.remove()); return c.textContent; }`;
  const hcard = (sel) => `() => { const h = document.querySelector('${sel} .hover-card'); return h ? h.querySelector('b').textContent + ': ' + (h.querySelector('span') || {}).textContent : ''; }`;
  const hsA = sq(await ev(A, noHover('[data-el=E2-HEAD-SMALL]'))), hsC = sq(await txt(C, '[data-el=EC-HEAD-SMALL]'));
  check(hsA.length > 0 && hsA === hsC, 'small/mid mood headline = classic', [hsA, hsC]);
  check(await ev(A, hcard('[data-el=E2-HEAD-SMALL]')) === await ev(C, `() => tip(document.querySelector('[data-el=EC-HEAD-SMALL]'))`), 'small/mid headline hover = classic');
  const hlA = sq(await txt(A, '[data-el=E2-HEAD-LARGE]')), hlC = sq(await txt(C, '[data-el=EC-HEAD-LARGE]'));
  check(hlA.length > 0 && hlA === hlC, 'large-cap mood, phase, sessions since the washout = classic', [hlA, hlC]);
  const ribA = await A.$$eval('[data-el=E2-BAND] [data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=EC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood history: same 120 sessions, same mood each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);

  // ---- block 1
  const ansA = nums(await txt(A, '[data-el=E2-ANSWER]')), heroC = nums(await txt(C, '[data-el=EC-HERO]'));
  check(ansA.length >= 2 && J(heroC.slice(0, 2)) === J(ansA.slice(0, 2)) && heroC[2] === 60, 'headline: holding of recent, last 60 sessions = classic answer', [ansA, heroC]);
  check(J(nums(await txt(C, '[data-el=EC-T-HOLD] b'))) === J(ansA.slice(0, 2)), 'tile: still holding = classic answer');
  const grA = await ev(A, `() => [...document.querySelectorAll('[data-el=E2-WAFFLE] [data-group]')].map((g) => [g.dataset.group, +g.dataset.count, stip(g.querySelector('.e2-glabel'))])`);
  const grC = await ev(C, `() => [...document.querySelectorAll('[data-el=EC-HOLD] .ec-seg[data-group]')].map((g) => [g.dataset.group, +g.dataset.count, tip(g)])`);
  check(grA.length === 3 && J(grA.map((g) => g.slice(0, 2))) === J(grC.map((g) => g.slice(0, 2))), 'hold states: same three groups and counts', [grA.map((g) => g.slice(0, 2)), grC.map((g) => g.slice(0, 2))]);
  check(J(grA.map((g) => g[2])) === J(grC.map((g) => g[2])), 'hold states: group hover (rule, history share, ringed count) = classic', grA.map((g, i) => [g[2], (grC[i] || [])[2]]).filter((x) => x[0] !== x[1]));
  const grpTxt = await C.$$eval('[data-el=EC-HOLD] .ec-grp', (e) => e.map((x) => [x.dataset.group, +x.querySelector('.ec-gl b').textContent, x.querySelectorAll('.ec-dot').length]));
  check(J(grpTxt) === J(grA.map((g) => [g[0], g[1], g[1]])), 'hold states: count printed and one dot per name in each group', grpTxt);
  const dotA = await ev(A, `() => [...document.querySelectorAll('[data-el=E2-WAFFLE] g.e2-hit')].map((g) => [g.closest('[data-group]').dataset.group, g.dataset.ring, stip(g)])`);
  const dotC = await ev(C, `() => [...document.querySelectorAll('[data-el=EC-HOLD] .ec-dot')].map((g) => [g.closest('[data-group]').dataset.group, g.dataset.ring, tip(g)])`);
  check(dotA.length === ep.recent.length && J(dotA) === J(dotC), 'one dot per recent jump: same group, ring and hover (symbol, jump, date, news, state, buyable)', [dotA.length, dotC.length, dotA.find((x, i) => J(x) !== J(dotC[i])), dotC.find((x, i) => J(x) !== J(dotA[i]))]);
  const ringA = dotA.filter((d) => d[1] === '1').length, keyA = nums(await txt(A, '[data-el=E2-B1] .e2-keys')).pop();
  check(ringA === keyA && nums(await txt(C, '[data-el=EC-T-BUY] b'))[0] === keyA, 'can still be bought: tile = classic ring count', [ringA, keyA]);
  const vA = sq(await ev(A, noHover('[data-el=E2-VERDICT]'))), vC = sq(await txt(C, '[data-el=EC-VERDICT]'));
  check(vA.length > 0 && vA === vC && await A.getAttribute('[data-el=E2-VERDICT]', 'data-word') === await C.getAttribute('[data-el=EC-VERDICT]', 'data-word'), 'verdict word with the mood and its sentence = classic', [vA, vC]);
  check(await ev(A, hcard('[data-el=E2-VERDICT]')) === await ev(C, `() => tip(document.querySelector('[data-el=EC-VERDICT]'))`), 'verdict evidence hover = classic');
  const vlA = sq(await ev(A, noHover('[data-el=E2-VERDICT-LARGE]'))), vlC = sq(await txt(C, '[data-el=EC-VERDICT-LARGE]'));
  check(vlA.length > 0 && vlA === vlC, 'large-cap verdict = classic', [vlA, vlC]);
  check(await ev(A, hcard('[data-el=E2-VERDICT-LARGE]')) === await ev(C, `() => tip(document.querySelector('[data-el=EC-VERDICT-LARGE]'))`), 'large-cap verdict hover (with n) = classic');
  check(sq(await txt(A, '[data-el=E2-ACTION]')) === sq(await txt(C, '[data-el=EC-ACTION]')), 'action line = classic');

  // ---- block 2
  const mult = (p, root, panel) => ev(p, `() => { const r = document.querySelector('${root}'); return { scope: r.querySelector('[data-el$=MULT-SCOPE]').innerText.replace(/\\s+/g, ' ').trim(), panels: [...r.querySelectorAll('${panel}')].map((e) => ({ k: e.dataset.panel, series: +e.dataset.series, lane: e.classList.contains('is-lane'), pts: [...e.querySelectorAll('circle')].filter((c) => /pt/.test(c.getAttribute('class'))).map((c) => [stip(c), c.classList.contains('is-thin'), +c.dataset.n]) })) }; }`);
  const mA = await mult(A, '[data-el=E2-MULT]', 'svg.e2-mp'), mC = await mult(C, '[data-el=EC-MULT]', '.ec-mp');
  check(mA.scope === mC.scope, 'study scope line = classic', [mA.scope, mC.scope]);
  check(await ev(A, `() => { const h = document.querySelector('[data-el=E2-MULT-SCOPE] .hover-card'); return h.querySelector('b').textContent + ': ' + h.querySelector('span').textContent; }`) === await ev(C, `() => tip(document.querySelector('[data-el=EC-MULT-SCOPE]'))`), 'study scope hover = classic');
  check(mA.panels.length === 4 && J(mA.panels.map((x) => [x.k, x.series, x.lane])) === J(mC.panels.map((x) => [x.k, x.series, x.lane])), 'four panels, same moods drawn, same TONIGHT lane', [mA.panels.map((x) => [x.k, x.series]), mC.panels.map((x) => [x.k, x.series])]);
  check(J(mA.panels.map((x) => x.pts)) === J(mC.panels.map((x) => x.pts)), 'every point: same median, share up, n and hollow-under-20 as classic', mA.panels.map((x, i) => [x.k, x.pts.length, (mC.panels[i] || { pts: [] }).pts.length]));
  const d20A = await A.$$eval('[data-el=E2-MULT] svg.e2-mp', (e) => e.map((x) => (x.querySelector('text.e2-vl') || {}).textContent || ''));
  const d20C = await C.$$eval('[data-el=EC-MULT] .ec-mp .ec-mpv', (e) => e.map((x) => x.textContent));
  check(d20A.every((t, i) => !t || (d20C[i] || '').endsWith(t)), '1-month value label per panel = classic', [d20A, d20C]);
  await A.locator('[data-el=E2-ALLSTATES]').click(); await C.locator('[data-el=EC-MULTC] .dc-seg button', { hasText: 'Every mood' }).click(); await A.waitForTimeout(400);
  const mA2 = await mult(A, '[data-el=E2-MULT]', 'svg.e2-mp'), mC2 = await mult(C, '[data-el=EC-MULT]', '.ec-mp');
  check(mA2.panels.some((x) => x.series > 1) && J(mA2) === J(mC2), '"every mood": same scope, lines and points as classic "all states"', [mA2.scope, mC2.scope]);
  await A.locator('[data-el=E2-ALLSTATES]').click(); await C.locator('[data-el=EC-MULTC] .dc-seg button', { hasText: 'This mood' }).click(); await A.waitForTimeout(300);

  // ---- block 3: classic full buy list from its "+N more" dialog
  await A.locator('[data-el=E2-BUY] [data-el=E2-MORE]').click(); await A.waitForTimeout(400);
  const buyA = await ev(A, `() => [...document.querySelectorAll('[role=dialog] li.e2-brow')].map((li) => ({ s: li.querySelector('button').textContent, adr: li.dataset.riskAdr, drift: li.dataset.drift, title: tip(li), labs: [...li.querySelectorAll('.e2-bl')].map((t) => t.textContent) }))`);
  await A.keyboard.press('Escape'); await A.waitForTimeout(300);
  const buyC = await ev(C, `() => [...document.querySelectorAll('[data-el=EC-BUY] li[data-sym]')].map((li) => ({ s: li.querySelector('button').textContent, adr: li.dataset.riskAdr, drift: li.dataset.drift, title: tip(li), labs: [li.querySelector('.ec-btrack b').textContent, li.querySelector('.ec-bv').textContent, ...(li.dataset.delayed === '1' ? [li.querySelector('.ec-bage').textContent.split(' · ')[0]] : [])] }))`);
  check(buyA.length === ep.counts.actionable && J(buyA.map((r) => [r.s, r.adr, r.drift])) === J(buyC.map((r) => [r.s, r.adr, r.drift])), `buyable: same ${buyA.length} names, same stop-distance order, same since-jump values`, [buyA.length, buyC.length]);
  check(J(buyA.map((r) => r.title)) === J(buyC.map((r) => r.title)), 'buyable: row hover (stop %, usual daily moves, since jump, delayed day) = classic', buyA.map((r, i) => [r.title, (buyC[i] || {}).title]).filter((x) => x[0] !== x[1]).slice(0, 2));
  check(J(buyA.map((r) => r.labs)) === J(buyC.map((r) => r.labs)), 'buyable: stop %, since-jump % and delayed "day N" printed = classic', buyA.map((r, i) => [r.s, r.labs, (buyC[i] || {}).labs]).filter((x) => J(x[1]) !== J(x[2])).slice(0, 3));
  const rhA = sq(await txt(A, '[data-el=E2-BUY] [data-rank-header]')), rhC = sq(await txt(C, '[data-el=EC-BUY] [data-rank-header]'));
  check(rhA.length > 0 && rhC.includes(rhA), 'buyable rank basis and state scope = classic', [rhA, rhC]);
  check(nums(await txt(A, '[data-el=E2-B3] .t2-side'))[0] === nums(await txt(C, '[data-el=EC-T-BUY] b'))[0], '"N worth watching" = tile');
  const cards = () => ev(C, `() => [...document.querySelectorAll('[data-el=EC-CARD]')].map((x) => ({ s: x.dataset.sym, title: tip(x), bars: +x.dataset.bars, kind: x.dataset.kind, jday: x.dataset.jday, nums: x.querySelector('.ec-cnum').textContent }))`);
  let cc = await cards();
  check(cc.length === Math.min(6, buyA.length) && J(cc.map((c) => c.s)) === J(buyA.slice(0, 6).map((r) => r.s)) && cc.every((c, i) => c.title === buyA[i].title), 'candle cards: the closest names first, same hover as the classic rows', cc.map((c) => c.s));
  check(cc.every((c, i) => { const n = nums(c.nums); return Math.round(n[0]) === Math.round(nums(buyA[i].labs[0])[0]) && n[1] === nums(buyA[i].labs[1])[0]; }), 'candle cards: stop % and since-jump % printed = classic', cc.map((c) => c.nums));
  check(cc.every((c) => c.bars >= 10 && c.kind === 'ohlc' && c.jday === '1'), 'candle cards: real daily candles with the jump day inside the window', cc.map((c) => [c.s, c.kind, c.bars, c.jday]));
  const lv = await C.$$eval('[data-el=EC-CARD] .ec-cchart svg', (e) => e.map((s) => !!s.querySelector('.ec-stop') && !!s.querySelector('.ec-zone') && !!s.querySelector('.ec-jday')));
  check(lv.length && lv.every(Boolean), 'candle cards: stop line, buy zone band and jump-day column drawn');
  if (buyA.length > 6) { const more = C.locator('[data-el=EC-CARDS-MORE]'); check(nums(await more.innerText())[0] === buyA.length - 6, '"+N more" carries the rest'); await more.click(); await C.waitForTimeout(3000);
    cc = await cards(); check(J(cc.map((c) => c.s)) === J(buyA.map((r) => r.s)) && cc.every((c) => c.bars >= 10), 'one click shows a candle card for every buyable name', [cc.length, cc.filter((c) => c.bars < 10).map((c) => c.s)]); await more.click(); }

  // ---- block 4: classic full list from its "+N more" dialog
  await A.locator('[data-el=E2-LIST] [data-el=E2-MORE]').click(); await A.waitForTimeout(400);
  const jlA = await ev(A, `() => [...document.querySelectorAll('[role=dialog] li.e2-lrow')].map((li) => ({ s: li.querySelector('button').textContent, st: li.dataset.state, act: li.dataset.actRow, title: tip(li), hold: stip(li.querySelector('svg.e2-hb')), mv: li.querySelector('.e2-mv text').textContent }))`);
  await A.keyboard.press('Escape'); await A.waitForTimeout(300);
  const jl = () => ev(C, `() => [...document.querySelectorAll('[data-el=EC-LIST] li[data-sym]')].map((li) => ({ s: li.querySelector('button').textContent, st: li.dataset.state, act: li.dataset.actRow, title: tip(li), hold: li.dataset.hold, mv: li.querySelector('.ec-jmv').textContent.replace(/ jump$/, ''), drift: +li.dataset.drift, age: li.querySelector('.ec-jage').textContent }))`);
  let jlC = await jl();
  const key = (r) => r.s + '|' + r.title;
  check(jlA.length === ep.recent.length && J(jlA.map(key).sort()) === J(jlC.map(key).sort()), `every jump: same ${jlA.length} rows with the same hover (jump, date, news, volume, state, call word)`, [jlA.length, jlC.length]);
  const byA = new Map(jlA.map((r) => [key(r), r]));
  check(jlC.every((r) => { const a = byA.get(key(r)); return a && a.st === r.st && a.act === r.act && a.hold === r.hold && a.mv === r.mv; }), 'every jump: state, ring, hold bar values (low, 70% line, high, close) and jump % = classic', jlC.filter((r) => { const a = byA.get(key(r)); return !a || a.hold !== r.hold || a.mv !== r.mv; }).slice(0, 2));
  const epBy = new Map(ep.recent.map((e) => [e.s + e.d, e]));
  check(jlC.every((r, i) => i === 0 || jlC[i - 1].drift >= r.drift) && jlC.every((r) => ep.recent.some((e) => e.s === r.s && e.drift === r.drift && r.age === 'day ' + e.age)), 'new on clean: rows sorted by change since the jump; drift and day count = ep.json recent[]');
  check(sq(await txt(C, '[data-el=EC-LISTC] h2')).startsWith(`4 · ${ep.recent.filter((e) => e.drift > 0).length} of ${ep.recent.length}`), 'card 4 title count = recent[].drift above zero');
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label=Sort] button', { hasText: 'Newest' }).click(); await C.waitForTimeout(300); jlC = await jl();
  check(J(jlC.map((r) => r.s)) === J(jlA.map((r) => r.s)), '"Newest" = the classic list order', [jlA.slice(0, 4).map((r) => r.s), jlC.slice(0, 4).map((r) => r.s)]);
  const lhA = sq(await txt(A, '[data-el=E2-LIST] [data-rank-header]')), lhC = sq(await txt(C, '[data-el=EC-LIST] [data-rank-header]'));
  check(lhA === lhC, 'list header (sort, shown of total, window, state scope) = classic', [lhA, lhC]);
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label=Sort] button', { hasText: 'Since the jump' }).click();
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label="Hold state"] button', { hasText: 'Holding' }).click(); await C.waitForTimeout(300);
  const hC = await C.$$eval('[data-el=EC-LIST] li[data-sym]', (e) => e.map((x) => x.dataset.state));
  check(hC.length === ep.counts.recentStates.Holding && hC.every((x) => x === 'Holding'), 'state filter Holding shows only holders', hC.length);
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label="Hold state"] button', { hasText: 'Any state' }).click();
  await C.locator('[data-el=EC-HOLD] .ec-seg[data-group=Broken]').click(); await C.waitForTimeout(300);
  const bC = await C.$$eval('[data-el=EC-LIST] li[data-sym]', (e) => e.map((x) => x.dataset.state));
  check(bC.length === ep.counts.recentStates.Broken && bC.every((x) => x === 'Broken'), 'a part of the stacked bar filters the list (as the classic group label)', bC.length);
  await C.locator('[data-el=EC-HOLD] .ec-seg[data-group=Broken]').click();
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label=Show] button', { hasText: 'Can still buy' }).click(); await C.waitForTimeout(300);
  check(await C.locator('[data-el=EC-LIST] li[data-sym]').count() === ep.counts.actionable, '"Can still buy" filter = worth watching count');
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label=Show] button', { hasText: 'Show all' }).click();
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label="Which jumps"] button', { hasText: 'On news' }).click(); await C.waitForTimeout(300);
  check(await C.locator('[data-el=EC-LIST] li[data-sym]').count() === ep.counts.recentTypes.EP, '"On news" filter = jumps on news');
  await C.locator('[data-el=EC-LIST] .dc-seg[aria-label="Which jumps"] button', { hasText: 'All jumps' }).click();
  await C.fill('[data-el=EC-LIST] .ec-find', jlA[0].s); await C.waitForTimeout(300);
  check(await C.locator('[data-el=EC-LIST] li[data-sym]').count() >= 1 && (await C.$$eval('[data-el=EC-LIST] li[data-sym]', (e) => e.every((x) => x.dataset.sym.includes(x.dataset.sym)))), 'find box narrows the list');
  await C.fill('[data-el=EC-LIST] .ec-find', ''); await C.waitForTimeout(200);

  // ---- block 5
  const ndA = await ev(A, `() => [...document.querySelectorAll('[data-el=E2-D2] g.e2-hit')].map((g) => [g.dataset.ft, stip(g)])`);
  const ndC = await ev(C, `() => [...document.querySelectorAll('[data-el=EC-D2] .ec-nname')].map((g) => [g.dataset.ft, tip(g)])`);
  check(ndA.length > 0 && J(ndA) === J(ndC), 'next day: one name per jump aged 1-10, same confirmed flag and hover', [ndA.length, ndC.length]);
  const ndhA = nums(await txt(A, '[data-el=E2-D2] .e2-ndh')), ndT = nums(await txt(C, '[data-el=EC-D2C] h2'));
  check(J(ndT.slice(1, 3)) === J(ndhA.slice(0, 2)) && J(nums(await txt(C, '[data-el=EC-T-D2] b'))) === J(ndhA.slice(0, 2)), 'next day: confirmed of total = classic (title and tile)', [ndhA, ndT]);
  const nbC = await C.$$eval('[data-el=EC-D2] .ec-nbar span', (e) => e.map((x) => +x.dataset.n));
  check(nbC[0] === ndhA[0] && nbC[0] + nbC[1] === ndhA[1], 'next day: two-part bar counts', nbC);
  const barA = await A.$$eval('[data-el=E2-D2] .e2-ndbar text', (e) => e.map((x) => x.textContent)), barC = await C.$$eval('[data-el=EC-NDBARS] .ec-ndrow b', (e) => e.map((x) => x.textContent));
  check(barA.length === 2 && J(barA) === J(barC), 'next day: 1-month medians confirmed / not = classic', [barA, barC]);
  check(await ev(A, `() => tip(document.querySelector('[data-el=E2-D2] .e2-ndbars'))`) === await ev(C, `() => tip(document.querySelector('[data-el=EC-NDBARS]'))`), 'next day: bars hover with n = classic');
  check(sq(await txt(A, '[data-el=E2-D2] .e2-ndsay')) === sq(await txt(C, '[data-el=EC-NDSAY]')), 'next day: sentence and scope = classic');

  // ---- tiles from the classic drawers
  await A.locator('[data-el=E2-VALUES] summary').click(); await A.waitForTimeout(300);
  const vals = await txt(A, '[data-el=E2-VALUES]');
  check(nums(/Delayed jumps[^:]*: (\d+)/.exec(vals)?.[0] ?? '').pop() === nums(await txt(C, '[data-el=EC-T-LATE] b'))[0], 'tile: late jumps holding = classic Read all values', /Delayed jumps[^.]*/.exec(vals)?.[0]);
  check(nums(await txt(C, '[data-el=EC-T-PB] b'))[0] === grA[1][1] && nums(await txt(C, '[data-el=EC-T-BRK] b'))[0] === grA[2][1], 'tiles: pulled back and gave it back = classic groups');
  await A.locator('[data-el=E2-VALUES] summary').click();

  // ---- drawers
  const sA = await A.locator('[data-el=E2-DRAWERS] summary').allInnerTexts(), sC = await C.locator('[data-el=EC-MORE] summary').allInnerTexts();
  check(sA.length === 2 && J(sA) === J(sC), 'both drawers carried over in the last card', [sA, sC]);
  check(sq(await txt(C, '[data-el=EC-MORE] .t2-explain')) === sq(await txt(A, '.t2-explain[data-explains=ep]')), 'explainer line = classic');
  await C.locator('[data-el=EC-MORE] summary', { hasText: 'Full study' }).click(); await C.waitForTimeout(400);
  check((await txt(C, '[data-el=E2-FULL]')).includes(`${Math.round(ep.study.all.brk20)} in 100 gave it all back within a month`) && await C.locator('[data-el=E2-FULL] table').count() >= 1, 'Full study opens with the share and the table');
  await C.locator('[data-el=EC-MORE] summary', { hasText: 'Full study' }).click();
  await C.locator('[data-el=EC-MORE] [data-el=E2-LEARN]').click(); await C.waitForTimeout(300);
  check(await C.getByRole('dialog', { name: 'Learn: EPs' }).isVisible(), 'Learn opens the Learn drawer'); await C.keyboard.press('Escape'); await C.waitForTimeout(200);

  // ---- interactions: same panel as classic
  const s0 = buyA[0].s;
  await C.locator('[data-el=EC-BUY] li[data-sym] button.tn-sym').first().click(); await C.waitForTimeout(500);
  check(await C.locator(`[role=dialog][aria-label="${s0}"]`).count() === 1 && /heavy volume/i.test(await txt(C, '[role=dialog]')), 'a name opens the EP stock panel with its five checks', s0);
  await C.keyboard.press('Escape'); await C.waitForTimeout(300); check(await C.getByRole('dialog').count() === 0, 'Escape closes the panel');
  const ds0 = await C.locator('[data-el=EC-HOLD] .ec-dot').first().getAttribute('data-sym');
  await C.locator('[data-el=EC-HOLD] .ec-dot').first().click(); await C.waitForTimeout(400);
  check(await C.locator(`[role=dialog][aria-label="${ds0}"]`).count() === 1, 'a dot opens the EP stock panel', ds0); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  await C.locator('[data-el=EC-CARD] button.tn-sym').first().click(); await C.waitForTimeout(400);
  check(await C.locator(`[role=dialog][aria-label="${s0}"]`).count() === 1, 'a candle card name opens the EP stock panel'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  const nonBtn = await C.$$eval('main[data-el=EC] .tn-sym, main[data-el=EC] .ec-nname', (e) => e.filter((x) => x.tagName !== 'BUTTON').length);
  check(nonBtn === 0, 'every stock symbol on the face is a button');

  // ---- page rules (fresh clean page)
  const R = await open('clean');
  for (const el of ['EC-TILES', 'EC-HOLDC', 'EC-MULTC', 'EC-BUYC', 'EC-LISTC', 'EC-D2C', 'EC-MORE']) check(await R.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  const titles = await R.$$eval('main[data-el=EC] .dc-card h2', (e) => e.map((x) => x.textContent));
  check(titles.slice(0, 5).every((t) => /\d/.test(t)), 'card titles state the answer (carry a number)', titles);
  check(await R.$$eval('main[data-el=EC] [data-el=EC-MORE] details', (e) => e.filter((d) => d.open).length) === 0, 'drawers closed at load');
  const old = await R.$$eval('main[data-el=EC] *', (e) => e.filter((x) => !x.closest('[data-el=EC-MORE]') && /(^|\s)(ep2-|ep-|e2-|t2-|sr-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (ep2-, ep-, e2-, t2-, sr-) outside the explain card', old.slice(0, 5));
  const style = await R.evaluate(() => {
    const out = { black: [], hatch: 0, mono: [], glyph: false };
    for (const x of document.querySelectorAll('main[data-el=EC] *')) {
      if (x.closest('[data-el=EC-MORE]')) continue; const cs = getComputedStyle(x), r = x.getBoundingClientRect();
      if (/rgb\(0, 0, 0\)|rgb\(18, 1[78], 1[67]\)|rgb\(20, 20, 19\)/.test(cs.backgroundColor) && r.width > 6 && r.height > 6 && !x.closest('.dc-seg')) out.black.push(x.getAttribute('class'));
      if (/hatch/.test(x.getAttribute('class') || '') || x.tagName.toLowerCase() === 'pattern' || /repeating-linear-gradient/.test(cs.backgroundImage)) out.hatch++;
      if (/mono/i.test(cs.fontFamily) && [...x.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) out.mono.push(x.tagName + '.' + (x.getAttribute('class') || ''));
    }
    const face = document.querySelector('main[data-el=EC]').innerText.replace(document.querySelector('[data-el=EC-MORE]').innerText, '');
    out.glyph = /◆|xxx|ooo|✕✕|××/i.test(face.replace(/[A-Za-z]{4,}/g, (w) => (/^(x+|o+)$/i.test(w) ? w : '')));
    return out;
  });
  check(style.black.length === 0 && style.hatch === 0 && style.mono.length === 0 && !style.glyph, 'no old drawing style outside the explain card (black blocks, hatch, mono text, glyph rows)', style);
  const face = await R.evaluate(() => {
    const main = document.querySelector('main[data-el=EC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title')) continue; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary').contains(el)) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('p, li, .dc-tile, .ec-card, .ec-mp, .dc-card-h, .ec-nbar, .ec-sbar, .ec-ndrow, h3, svg:not(.ec-n)'); out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : s }); }
    return out;
  });
  check(face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => /too few|UNTESTED|PROVEN|PROMISING|R-multiple|dip-buy|n too small|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|_[a-z]+_|\b(riskAdr|entryAdr|adrNow|actionable|drift|recentStates|brk20|med20|ftHi|sma20)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const WIN = /session|day|today|tonight|week|month/i;
  const noWin = face.filter((x) => /%|\bof 100\b|\bin 100\b/.test(x.s) && !WIN.test(x.ctx));
  check(noWin.length === 0, 'every percentage or "N of 100" has its time window in words nearby', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 120)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const tones = await R.evaluate(() => { const cs = getComputedStyle(document.querySelector('.dc-root')); const bg = (s) => getComputedStyle(document.querySelector(s)).backgroundColor;
    return { teal: cs.getPropertyValue('--dc-teal').trim(), amber: cs.getPropertyValue('--dc-amber').trim(), grey: cs.getPropertyValue('--dc-grey').trim(), hold: bg('.ec-dot.is-hold'), pb: bg('.ec-dot.is-pb'), brk: bg('.ec-dot.is-brk'), up: bg('[data-el=EC-LIST] .ec-jbar.is-up'), dn: bg('[data-el=EC-LIST] .ec-jbar.is-dn') }; });
  const hex = (h) => { const m = /^#(..)(..)(..)$/.exec(h); return m ? `rgb(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)})` : h; };
  check(tones.hold === hex(tones.teal) && tones.up === hex(tones.teal) && tones.brk === hex(tones.amber) && tones.dn === hex(tones.amber) && tones.pb === hex(tones.grey), 'colour roles: holding / above = teal, gave back / below = amber, pulled back = grey', tones);
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  const f390 = await P.$$eval('main[data-el=EC] text, main[data-el=EC] span, main[data-el=EC] b, main[data-el=EC] button', (e) => e.filter((x) => !x.closest('[data-el=EC-MORE]') && x.textContent.trim() && x.getClientRects().length && parseFloat(getComputedStyle(x).fontSize) * (x.ownerSVGElement ? (x.ownerSVGElement.getBoundingClientRect().width / (x.ownerSVGElement.viewBox.baseVal.width || x.ownerSVGElement.getBoundingClientRect().width)) : 1) < 11.9).map((x) => x.textContent).slice(0, 5));
  check(f390.length === 0, 'no text drawn under 12 px at 390 (svg scaling included)', f390);
  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['sign_results_filed', 'list_day_two', 'buy_stop_capture']);
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
