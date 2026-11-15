// MARKET, clean look (12 Nov 2026): the native build (web/src/views/market/MarketClean.tsx) must show the same datapoints as the classic
// face (which verify_market.cjs checks against the payloads). This script renders both looks, compares them value by value, then checks
// the clean page's own rules. Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_market_clean.cjs
//
// INVENTORY of the classic face (MarketV2Face + MarketScreen), and where each lands on the clean page:
//  1  headline, small and mid tier (MK2-HEAD)                            -> MC-HEAD (hero line)                         compared: text
//  2  large tier · phase · sessions since sharp fall (MK2-LARGE)         -> MC-LARGE (meta line) + tiles MC-T-LARGE     compared: text
//  3  mood ribbon, 120 sessions: date, mood, today outline, gap cells,
//     phase stripe, state-changed tick, basis label                      -> MC-RIBBON cells + tick row + legend          compared: date, mood, today, phase, tick per cell
//  4  backdrop, seven layers L0-L6: name, word ("not built yet"), tone,
//     nerves band position                                               -> MC-BACKDROP rows                            compared: id, name, word, tone, band
//  5  river: risers / fallers per session (120), mood shading per session,
//     special-session column, month ticks, "last 10" bracket              -> MC-RIVER columns                            compared: date, up, down, mood, special per column
//  6  river headline "More stocks rose than fell on N of the last 10"    -> card 1 title + tile MC-T-ROSE                compared: text / counts
//  7  above-50-day line (hist.a50), today value "41.4% today", usual band
//     p10-p90 (monitor.bands.a50)                                        -> BreadthLine + MC-USUAL + tile MC-T-A50      compared: today value, p10, p90, line points
//  8  special-session label "hatched: 8 Nov Muhurat, one hour"            -> MC-RIVER-SPECIAL                            compared: date
//  9  will the mood hold: dots 5/10/20 or grey reason, median run length -> MC-HOLD                                     compared: kind, reason text / odds
// 10  who is buying: foreign futures (line or NOT-COVERED reason)         -> MC-BETS                                     compared: reason text / last value
// 11  foreign / domestic cash by session (5) + special column            -> MC-CASH rows                                compared: date, foreign, domestic, special
// 12  return by size, 20 sessions (3 bars)                               -> MC-TIERS                                    compared: label, value
// 13  fund deals by turnover tier, 20 sessions (3 bars)                  -> MC-BLOCKS                                   compared: label, value
// 14  nine readings: label, word, band position                          -> MC-GAUGES rows (+ MC-AVG for the 20/50/200) compared: key, label, word, position
// 15  sectors heat 12 x 30: order, name, n, every cell value, last value -> MC-SECTORS                                  compared: all of it
// 16  industries lead / lag: name, share (20d), share (5d), members,
//     "n too small" flag                                                 -> MC-INDUSTRIES                               compared: all of it (as a set; clean sorts by share)
// 17  missing sensors line "Jumpiness, stop reliability: not built"      -> MC-HERD                                     compared: text
// 18  calendar line (face) + full calendar line (hover)                  -> MC-CAL chips + data-text + title + MC-CAL-FULL compared: text
// 19  explainer line (universe count)                                    -> MC-EXPLAIN                                  compared: text
// 20  seven "read more" drawers + footer "Analytics, not advice"          -> reused unchanged inside MC-MORE             compared: summaries, footer
// 21  honesty line                                                       -> same component above the page               compared: text
// Toggles on the classic face: none (the drawers hold the classic toggles; they are reused unchanged).
// Form changes worth a look: the ribbon phase stripe became a per-cell attribute + hover (the ticks stay drawn); hatch patterns became plain
// grey columns; industries are drawn around "half up" instead of from zero; cash pairs became one row per session.
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };
const J = (x) => JSON.stringify(x);
const N = (s) => Number(String(s).replace(/−/g, '-').replace(/,/g, ''));
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#market', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=MC-SECTORS] .mc-hr[data-sector]', { timeout: 60000 }); await p.waitForSelector('[data-el=MC-RIVER] [data-d]', { timeout: 60000 }); await p.waitForSelector('[data-el=MC-MONEY]', { timeout: 60000 }); }
    else { await p.waitForSelector('[data-market-v2="1"] [data-el="MK2-SECTORS"]', { timeout: 60000 }); await p.waitForSelector('[data-el=MK2-MONEY] figure', { timeout: 60000 }); }
    await p.waitForTimeout(2000); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().then((s) => s.replace(/\s+/g, ' ').trim()).catch(() => '');
  check(await C.locator('[data-screen=market-clean]').count() >= 1 && await A.locator('[data-market-v2="1"]').count() === 1 && await C.locator('[data-market-v2]').count() === 0, 'each look renders its own component');

  // 1-2 headline
  const hA = await txt(A, '[data-el=MK2-HEAD]'), hC = await txt(C, '[data-el=MC-HEAD]');
  check(hA.length > 0 && hA === hC, 'small and mid headline = classic', [hA, hC]);
  const lA = await txt(A, '[data-el=MK2-LARGE]'), lC = await txt(C, '[data-el=MC-LARGE]');
  check(lA.length > 0 && lA === lC, 'large caps · phase · sessions since sharp fall = classic', [lA, lC]);

  // 3 ribbon
  const ribA = await A.$$eval('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', x.classList.contains('is-today'), (/\bph-(\w+)/.exec(x.className) || [])[1]]));
  const tickA = await A.$$eval('[data-ribbon] .sr-ticks > span', (e) => e.map((x) => x.classList.contains('sr-tick')));
  const ribC = await C.$$eval('[data-el=MC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today'), (x.dataset.phase || 'none').toLowerCase()]));
  const tickC = await C.$$eval('[data-el=MC-RIBBON] i', (e) => e.map((x) => x.dataset.tick === '1'));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood ribbon: same 120 sessions, mood, phase, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);
  check(J(tickA) === J(tickC) && (await C.$$eval('.mc-ticks i.is-on', (e) => e.length)) === tickC.filter(Boolean).length, 'mood ribbon: state-changed ticks = classic and drawn', [tickA.filter(Boolean).length, tickC.filter(Boolean).length]);
  check(ribC.filter((r) => !r[2] && r[1] === '').length === (await C.$$eval('[data-el=MC-RIBBON] i[data-gap="1"].is-none', (e) => e.length)), 'gap sessions drawn as "no record" cells');

  // 4 backdrop
  const bdA = await A.$$eval('[data-el=MK2-BACKDROP] [data-layer]', (e) => e.map((x) => { const i = x.querySelector('.mk2-band i'); return [x.dataset.layer, x.querySelector('.mk2-ln').textContent, x.querySelector('.mk2-lw').textContent, (/\bt-(\w+)/.exec(x.className) || [])[1], i ? Number(parseFloat(i.style.left).toFixed(1)) : null]; }));
  const bdC = await C.$$eval('[data-el=MC-BACKDROP] [data-layer]', (e) => e.map((x) => [x.dataset.layer, x.querySelector('b').textContent, x.querySelector(':scope > span').textContent, x.dataset.tone, x.dataset.band === '' ? null : Number(Number(x.dataset.band).toFixed(1))]));
  check(bdA.length === 7 && J(bdA) === J(bdC), 'backdrop: seven layers, names, words, tone, nerves band = classic', [bdA, bdC]);
  const help = bdC.filter((r) => r[3] === 'tail').length, hurt = bdC.filter((r) => r[3] === 'head').length;
  check(new RegExp(`Backdrop: ${help} of 7 layers help, ${hurt} hurt`).test(await txt(C, '[data-el=MC-BACKC] h2')), 'backdrop title counts its own rows');

  // 5-8 river and 50-day line
  const rvA = await A.$eval('[data-el=MK2-RIVER] svg', (svg) => {
    const W = Number(svg.getAttribute('viewBox').split(' ')[2]); const ups = [...svg.querySelectorAll('[data-up]')], n = ups.length, bw = W / n;
    const FILL = { '#accab4': 'sunny', '#ece7da': 'bumpy', '#e1b2a5': 'stormy' }, mood = Array(n).fill('');
    for (const r of svg.querySelectorAll('rect[fill]')) { const m = FILL[r.getAttribute('fill')]; if (m) mood[Math.round(Number(r.getAttribute('x')) / bw)] = m; }
    return ups.map((r, i) => { const t = r.querySelector('title').textContent, m = /^(\d{4}-\d\d-\d\d): (\S+) rose, (\S+) fell/.exec(t); return [m[1], m[2], m[3], mood[i]]; });
  });
  const spA = await A.$$eval('[data-el=MK2-RIVER] [data-special]', (e) => e.map((x) => x.dataset.special));
  const rvC = await C.$$eval('[data-el=MC-RIVER] [data-d]', (e) => e.map((x) => [x.dataset.d, x.dataset.up === '' ? '–' : x.dataset.up, x.dataset.dn === '' ? '–' : x.dataset.dn, x.dataset.mood]));
  const spC = await C.$$eval('[data-el=MC-RIVER] [data-d][data-special]', (e) => e.map((x) => x.dataset.special));
  check(rvA.length === 120 && J(rvA) === J(rvC), 'rise / fall columns: same 120 sessions, risers, fallers, mood shading', [rvA.length, rvC.length, rvA.slice(-2), rvC.slice(-2)]);
  check(J(spA) === J(spC) && (spC.length === 0 || (await C.locator('[data-el=MC-RIVER-SPECIAL]').getAttribute('data-special')) === spA[spA.length - 1]), 'special session column and its label = classic', [spA, spC]);
  const headA = (await txt(A, '[data-el=MK2-RIVER-HEAD]')).replace(/ all states.*$/, '');
  check(headA.length > 0 && (await txt(C, '[data-el=MC-BREADTHC] h2')) === `1 · ${headA}`, 'card 1 title = classic river headline', [headA, await txt(C, '[data-el=MC-BREADTHC] h2')]);
  const won = N(/on (\d+) of/.exec(headA)[1]);
  check(N((await txt(C, '[data-el=MC-T-ROSE] .dc-tile-v')).split(' ')[0]) === won, 'tile: sessions more rose = classic headline count');
  const todayA = N(/^([\d.]+)% today$/.exec(await A.$$eval('[data-el=MK2-RIVER] svg text', (e) => e.map((t) => t.textContent).find((x) => /^[\d.]+% today$/.test(x)) || ''))[1]);
  const us = await C.$eval('[data-el=MC-USUAL]', (e) => ({ t: Number(e.dataset.today), p10: Number(e.dataset.p10), p90: Number(e.dataset.p90) }));
  check(us.t.toFixed(1) === todayA.toFixed(1) && (await txt(C, '[data-el=MC-USUAL]')).includes(`${todayA.toFixed(1)} of 100 today`) && (await txt(C, '[data-el=MC-T-A50] .dc-tile-v')).startsWith(todayA.toFixed(1)), 'above-50-day today value = classic (card and tile)', [todayA, us]);
  const bandA = /usual band: (\d+)–(\d+)/.exec(await A.$eval('.mk2-usual title', (t) => t.textContent));
  check(bandA && us.p10.toFixed(0) === bandA[1] && us.p90.toFixed(0) === bandA[2] && (await txt(C, '[data-el=MC-USUAL]')).includes(`between ${bandA[1]} and ${bandA[2]}`), 'usual band 10th-90th = classic', [bandA && bandA.slice(1), us]);
  const bl = await C.$eval('[data-el=MC-BREADTHC] [data-el=DC-BREADTH-LINE]', (e) => ({ n: Number(e.dataset.n), last: Number(e.dataset.last) }));
  check(bl.n >= 100 && bl.last.toFixed(1) === todayA.toFixed(1), '50-day line drawn from the same series, ends at the classic today value', bl);

  // 9 hold
  const hdA = await A.$eval('[data-el=MK2-HOLD]', (e) => ({ kind: e.dataset.hold, grey: (e.querySelector('.mk2-grey') || {}).textContent || '', p: [...e.querySelectorAll('[data-p]')].map((x) => x.dataset.p) }));
  const hdC = await C.$eval('[data-el=MC-HOLD]', (e) => ({ kind: e.dataset.hold, grey: (e.querySelector('[data-el=MC-HOLD-REASON]') || {}).textContent || '', p: [...e.querySelectorAll('[data-p]')].map((x) => x.dataset.p) }));
  check(J(hdA) === J(hdC), 'will it hold: same state, reason text or odds', [hdA, hdC]);

  // 10-13 money
  const betsA = await txt(A, '[data-el=MK2-BETS-REASON]'), betsC = await txt(C, '[data-el=MC-BETS-REASON]');
  check(betsA === betsC, 'foreign futures: same reason (or both drawn as a line)', [betsA, betsC]);
  const figs = await A.$$eval('[data-el=MK2-MONEY] figure', (e) => e.map((f) => ({ t: f.title, cap: (f.querySelector('figcaption') || {}).textContent || '' })));
  const cashF = figs.find((f) => /cash\.daily_series/.test(f.t));
  const cashA = [...cashF.t.matchAll(/(\d{4}-\d\d-\d\d) foreign ([+−]?[\d.]+|–) \/ domestic ([+−]?[\d.]+|–)/g)].map((m) => [m[1], J(N(m[2])), J(N(m[3]))]);
  const cashC = await C.$$eval('[data-el=MC-CASH] .mc-cr[data-d]', (e) => e.map((x) => [x.dataset.d, Math.round(Number(x.dataset.fii)), Math.round(Number(x.dataset.dii))]));
  check(cashA.length >= 1 && J(cashA) === J(cashC.map((r) => [r[0], J(r[1]), J(r[2])])) && N(/(\d+) sessions/.exec(cashF.cap)[1]) === cashC.length, 'foreign / domestic cash by session = classic', [cashA, cashC]);
  const spCashA = await A.$$eval('[data-el=MK2-MONEY] [data-special]', (e) => e.map((x) => x.dataset.special)), spCashC = await C.$$eval('[data-el=MC-CASH] [data-special]', (e) => e.map((x) => x.dataset.special));
  check(J(spCashA) === J(spCashC), 'special session marked in the cash rows', [spCashA, spCashC]);
  const tierF = figs.find((f) => /cap_spread/.test(f.t)), blockF = figs.find((f) => /flow_panel\.blocks/.test(f.t));
  const tiersA = tierF.t.split('; ').pop().split(', ').map((x) => { const m = /^(.+) ([+−]?[\d.]+|–)$/.exec(x); return [m[1], m[2]]; });
  const tiersC = await C.$$eval('[data-el=MC-TIERS] .mc-tb', (e) => e.map((x) => [x.dataset.label, x.dataset.v]));
  check(tiersA.length === 3 && J(tiersA.map((r) => [r[0], N(r[1]).toFixed(1)])) === J(tiersC.map((r) => [r[0], Number(r[1]).toFixed(1)])), 'return by size (20 sessions) = classic', [tiersA, tiersC]);
  const blocksA = /not market cap\): (.+?)\. /.exec(blockF.t)[1].split(', ').map((x) => { const m = /^(.+) ([+−]?[\d.]+|–)$/.exec(x); return [m[1], J(N(m[2]))]; });
  const blocksC = await C.$$eval('[data-el=MC-BLOCKS] .mc-tb', (e) => e.map((x) => [x.dataset.label, JSON.stringify(Math.round(Number(x.dataset.v)))]));
  check(blocksA.length === 3 && J(blocksA) === J(blocksC), 'fund deals by turnover tier (20 sessions) = classic', [blocksA, blocksC]);
  const capS = /cap_spread: ([^;]+);/.exec(tierF.t)[1];
  check((await txt(C, '[data-el=MC-MONEYC] h2')).startsWith(`7 · ${capS}`), 'money card title carries the payload cap-spread sentence', capS);

  // 14 readings
  const gA = await A.$$eval('[data-el=MK2-GAUGES] .mk2-g', (e) => e.map((x) => { const i = x.querySelector('.mk2-band i'); return [x.dataset.k, x.querySelector('.mk2-gl').textContent, x.querySelector('.mk2-gw').textContent, i ? Math.round(parseFloat(i.style.left)) : null, x.title]; }));
  const gC = await C.$$eval('[data-el=MC-GAUGES] .mc-g', (e) => e.map((x) => { const i = x.querySelector('.mc-gt i'); return [x.dataset.k, x.querySelector('.mc-gl').textContent, x.querySelector('.mc-gw').textContent, i ? Math.round(parseFloat(i.style.left)) : null, x.title]; }));
  check(gA.length === 9 && J(gA.map((r) => r.slice(0, 4))) === J(gC.map((r) => r.slice(0, 4))), 'nine readings: key, label, word and dot position = classic', [gA.map((r) => r.slice(0, 4)), gC.map((r) => r.slice(0, 4))]);
  check(J(gA.map((r) => r[4])) === J(gC.map((r) => r[4])), 'nine readings: hover detail = classic');
  const avg = await C.$$eval('[data-el=MC-AVG] .mc-avg-m', (e) => e.map((x) => [x.dataset.k, Number(x.dataset.v)]));
  const avgOk = avg.length === 3 && avg.every(([k, v]) => { const g = gC.find((r) => r[0] === k); return g && Math.round(v) === g[3]; });
  check(avgOk, '20/50/200-day marks on one scale = the readings', avg);

  // 15 sectors
  const sA = await A.$$eval('[data-el=MK2-SECTORS] .mk2-hr', (e) => e.map((x) => [x.dataset.sector, x.querySelector('.mk2-hl').textContent, Number(/: (\d+) stocks/.exec(x.querySelector('.mk2-hl').title)[1]), [...x.querySelectorAll('.mk2-hc i')].map((i) => { const v = /: (\S+) of 100/.exec(i.title)[1]; return v === '–' ? null : Number(v); }), x.querySelector('.mk2-hv').textContent]));
  const sC = await C.$$eval('[data-el=MC-SECTORS] .mc-hr[data-sector]', (e) => e.map((x) => [x.dataset.sector, x.querySelector('.mc-hl').textContent, Number(x.dataset.n), JSON.parse(x.dataset.v), x.querySelector('.mc-hv').textContent, x.querySelectorAll('.mc-hc i').length]));
  check(sA.length === 12 && J(sA) === J(sC.map((r) => r.slice(0, 5))), 'sectors: same 12 rows in the same order, names, sizes, all 30 cells, today value', [sA.map((r) => r[0] + r[4]), sC.map((r) => r[0] + r[4])]);
  check(sC.every((r) => r[5] === 30), 'each sector row draws 30 cells');

  // 16 industries
  const iA = await A.$$eval('[data-el=MK2-INDUSTRIES] .mk2-ib', (e) => e.map((x) => { const m = /^(.+): ([\d.]+) of 100 up over 20 sessions; (?:(\d+) of 100 over 5 sessions; )?(\d+) stocks$/.exec(x.title); return [m[1], m[2], m[3] ?? '', Number(m[4]), x.dataset.unranked === 'true', x.className.includes('s-top') ? 'top' : 'bottom', x.querySelector('.mk2-iv').textContent]; }).sort((a, b) => (a[0] < b[0] ? -1 : 1)));
  const iC = await C.$$eval('[data-el=MC-INDUSTRIES] .mc-ib[data-name]', (e) => e.map((x) => [x.dataset.name, Number(x.dataset.share).toFixed(1), x.dataset.d5 === '' ? '' : Number(x.dataset.d5).toFixed(0), Number(x.dataset.n), x.dataset.small === '1', x.dataset.side, x.querySelector('.mc-iv').textContent]).sort((a, b) => (a[0] < b[0] ? -1 : 1)));
  check(iA.length >= 6 && J(iA.map((r) => r.slice(0, 6))) === J(iC.map((r) => r.slice(0, 6))), 'industries: names, 20-session share, 5-session share, members, small flag, side = classic', [iA, iC]);
  check(J(iA.map((r) => (r[4] ? 'small' : r[6]))) === J(iC.map((r) => (r[4] ? 'small' : r[6]))), 'industries: printed share = classic (small groups not ranked)');

  // 17-21 lines, drawers
  const herdA = await txt(A, '[data-el=MK2-HERD]'), herdC = await txt(C, '[data-el=MC-HERD]');
  check(herdA === herdC, 'missing sensors line = classic', [herdA, herdC]);
  const calA = await txt(A, '[data-el=MK2-CAL]'), calTA = await A.getAttribute('[data-el=MK2-CAL]', 'title');
  check(calA.length > 0 && calA === await C.getAttribute('[data-el=MC-CAL]', 'data-text') && calTA === await C.getAttribute('[data-el=MC-CAL]', 'title'), 'calendar line and its full hover = classic', [calA, calTA]);
  const chips = await C.$$eval('[data-el=MC-CAL] .mc-chip', (e) => e.map((x) => x.textContent).join(' · '));
  check('Calendar: ' + chips === calA, 'calendar chips spell the classic line', [chips, calA]);
  check((await txt(C, '[data-el=MC-CAL-FULL]')).length > 0 && calTA.includes(await txt(C, '[data-el=MC-CAL-FULL]')), 'full calendar line on the face is the classic hover text');
  check((await txt(A, '.coherence-explainer')) === (await txt(C, '[data-el=MC-EXPLAIN]')), 'explainer line = classic');
  const dA = await A.locator('[data-el=MK2-MORE] > details > summary').allInnerTexts(), dC = await C.locator('[data-el=MC-MORE] [data-el=MK2-MORE] > details > summary').allInnerTexts();
  check(dA.length === 7 && J(dA) === J(dC), 'all seven drawers carried over in the last card', [dA, dC]);
  check((await txt(C, '[data-el=MC-MORE] .mk2-footer')) === (await txt(A, '.mk2-footer')), 'footer = classic');
  // 15 Nov 2026 (attr ...-087): the clean line names prices and nightly dates (data_dates.json); the rest equals classic, and the classic date = nightly
  { const DDh = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '../../web/public/data/data_dates.json'), 'utf8')), Mh = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], dsh = (iso) => `${Number(iso.slice(8, 10))} ${Mh[Number(iso.slice(5, 7)) - 1]}`;
    const hc = await txt(C, '[data-hon]'), ha = await txt(A, '[data-hon]'), cl = `Data as of prices ${dsh(DDh.prices)} · nightly ${dsh(DDh.nightly)}.`, ca = `Data as of ${dsh(DDh.nightly)} close.`;
    check(hc.includes(cl) && ha.includes(ca) && hc.replace(cl, '#') === ha.replace(ca, '#'), 'honesty line = classic, with the dated clause "prices <d> · nightly <d>" from data_dates.json', [hc.slice(0, 120), ha.slice(0, 120)]); }
  // tiles that restate classic values
  check((await txt(C, '[data-el=MC-T-NERVES] .dc-tile-v')).toLowerCase() === gC.find((r) => r[0] === 'vix')[2], 'tile: nerves word = the reading');
  check((await txt(C, '[data-el=MC-T-LEAD] .dc-tile-v')) === sA[0][1] && (await txt(C, '[data-el=MC-T-LEAD] .dc-tile-s')).startsWith(sA[0][4] + ' of 100'), 'tile: leading sector = first sector row');

  // drawers still work: a theme row in "Where the move is" opens the classic theme drawer, a stock chip opens the stock card
  await C.locator('[data-el=MC-MORE] details:has(> summary:text("Where the move is")) > summary').click(); await C.waitForTimeout(800);
  const hit = C.locator('[data-el=MC-MORE] #mk-clusters .lf-hit').first();
  if (await hit.count()) {
    await hit.click(); await C.waitForTimeout(500);
    check(await C.getByRole('dialog').count() >= 1, 'a theme row in the reused drawer opens the theme names');
    await C.locator('[role=dialog] .mm-chip').first().click(); await C.waitForTimeout(1500);
    check(await C.locator('[role=dialog].ed-drawer').count() >= 1, 'a stock in it opens the stock card');
    await C.keyboard.press('Escape'); await C.waitForTimeout(300); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  } else check(true, 'no theme had 2+ movers today (nothing to click)');
  await C.locator('[data-el=MC-MORE] details:has(> summary:text("Where the move is")) > summary').click(); await C.waitForTimeout(300);

  // page rules
  for (const el of ['MC-TILES', 'MC-BREADTHC', 'MC-HOLDC', 'MC-READC', 'MC-BACKC', 'MC-SECC', 'MC-INDC', 'MC-MONEYC', 'MC-MORE']) check(await C.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check((await C.$$eval('main[data-el=MC] .dc-tile', (e) => e.length)) === 6, 'six tiles');
  check(await C.$$eval('[data-market-v2], .mk2-head, .mk2-mid, .mk2-gauges, .mk2-bd, .t2-band, .t2-block', (e) => e.length) === 0, 'no classic face, block or band on the clean page');
  const old = await C.$$eval('main[data-el=MC] *', (e) => e.filter((x) => !x.closest('[data-el=MC-MORE] .mc-legacy') && /(^|\s)(mk2-|mk-|mm-|t2-|sr-|sm-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (mk2-, mk-, mm-, t2-, sr-, sm-) outside the explain card drawers', old.slice(0, 5));
  const style = await C.$$eval('main[data-el=MC] *', (e) => e.filter((x) => !x.closest('[data-el=MC-MORE]')).map((x) => { const cs = getComputedStyle(x); return { c: x.getAttribute('class') || x.tagName, bg: cs.backgroundImage, ff: cs.fontFamily, pat: x.tagName.toLowerCase() === 'pattern' }; }));
  check(style.filter((s) => /repeating-|url\(/.test(s.bg) || s.pat).length === 0, 'no hatch or pattern fills outside the explain card', style.filter((s) => /repeating-|url\(/.test(s.bg) || s.pat).slice(0, 3));
  check(style.filter((s) => /mono/i.test(s.ff)).length === 0, 'no monospace type outside the explain card', style.filter((s) => /mono/i.test(s.ff)).slice(0, 3));
  const face = await C.evaluate(() => {
    const main = document.querySelector('main[data-el=MC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title')) continue; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary').contains(el)) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue; out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), more: !!el.closest('[data-el=MC-MORE] .mc-legacy') }); }
    return out;
  });
  check(face.filter((x) => !x.more).every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => !x.more && x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => !x.more && /too few|UNTESTED|R-multiple|dip-buy|n too small|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|_[a-z]+_|\b[a-z]+_[a-z0-9_]+\b|NOT-COVERED|\b(EXPANDING|CHOPPY|FLUSH|BOUNCE)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const counts = new Map(); for (const x of face) if (!x.more && x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const pctNoWindow = await C.$$eval('main[data-el=MC] .dc-card:not([data-el=MC-MORE]), main[data-el=MC] .dc-tile', (cards) => cards.filter((c) => /(\d+(\.\d+)?%|\bof 100\b)/.test(c.innerText) && !/\b(session|sessions|day|days|today|tonight|week|month|year)\b/.test(c.innerText)).map((c) => c.dataset.el));
  check(pctNoWindow.length === 0, 'every card or tile with a percentage or "of 100" names its time window', pctNoWindow);
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  check(await P.$$eval('[data-el=MC-RIVER] [data-d]', (e) => e.length) === 60, '390: rise / fall columns show the last 60 sessions (classic shows 60 there too)');
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
