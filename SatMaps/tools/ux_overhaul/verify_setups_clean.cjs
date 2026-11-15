// SETUPS, clean look: the native build (web/src/views/setups/SetupsClean.tsx) must show the same datapoints as the classic face
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// (which verify_setups.cjs checks against the payloads). This script renders both looks and compares them value by value, then
// checks the clean page's own rules (every card present, no classic block or class left, words, fonts, no overflow at 390, no page error).
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_setups_clean.cjs
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 400))); };
const J = (x) => JSON.stringify(x);
const nums = (s) => ((s || '').replace(/−/g, '-').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#setups', { waitUntil: 'load' });
    await p.waitForSelector(look === 'clean' ? '[data-el=SC-DN]' : '[data-el=S2-DESK] [data-rank]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + (look === 'clean' ? '[data-el=SC-DN]' : '[data-el=S2-DESK] [data-rank]'), String(e).slice(0, 160))); await p.waitForTimeout(2500); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  const D = await C.evaluate(async () => (await fetch('/data/setups.json')).json());

  // ---- mood band
  check((await txt(A, '[data-el=S2-HEAD-SMALL]')).trim() === (await txt(C, '[data-el=SC-MARKET] h2')).trim(), 'small/mid mood headline = classic', [await txt(A, '[data-el=S2-HEAD-SMALL]'), await txt(C, '[data-el=SC-MARKET] h2')]);
  const hlA = (await txt(A, '[data-el=S2-HEAD-LARGE]')).trim(), hlC = (await txt(C, '[data-el=SC-HEAD-LARGE]')).trim();
  check(hlA.length > 0 && hlA === hlC && /large caps/.test(hlC) && /sessions since the washout/.test(hlC), 'large-cap mood, phase, sessions since washout = classic', [hlA, hlC]);
  const bdA = (await txt(A, '[data-el=S2-BACKDROP]')).trim(), bdC = await C.locator('[data-el=SC-BACKDROP]').getAttribute('data-sentence');
  const chips = await C.$$eval('[data-el=SC-BACKDROP] .dc-chip', (e) => e.map((x) => x.textContent));
  check(bdA.length > 0 && bdA === bdC && chips.length === bdA.split(' · ').length && bdA.split(' · ').every((part, i) => chips[i].replace(/\s+/g, '') === part.replace(/: /, '').replace(/\s+/g, '')), 'world / nerves / funds / market / leaders line = classic, one chip each', [bdA, chips]);
  const ribA = await A.$$eval('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (x.className.match(/m-(\w+)/) || [])[1], x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=SC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), '120-session mood history: same sessions, same mood, today last', [ribA.length, ribC.length, ribA.slice(-3), ribC.slice(-3)]);

  // ---- headline + order rule
  const heroA = (await txt(A, '[data-el=S2-HERO]')).trim();
  check(heroA.length > 0 && heroA === (await txt(C, '[data-el=SC-HERO]')).trim(), 'headline sentence = classic', [heroA, await txt(C, '[data-el=SC-HERO]')]);
  const actA = (await txt(A, '[data-el=S2-ACTION]')).trim();
  check(actA.length > 0 && (await txt(C, '[data-el=SC-ACTION]')).includes(actA) && /trigger/.test(actA) && /limit order/.test(actA), 'order rule (buy only at the trigger, limit order, sessions) = classic', [actA, await txt(C, '[data-el=SC-ACTION]')]);

  // ---- funnel chain
  const fA = await A.$$eval('[data-el=S2-FUNNEL] [data-step]', (e) => e.map((x) => [x.dataset.step, x.dataset.n]));
  const fC = await C.$$eval('[data-el=SC-STEPS] [data-step]', (e) => e.map((x) => [x.dataset.step, x.dataset.n, (x.querySelector('b') || {}).textContent]));
  check(fA.length === 5 && J(fA) === J(fC.map((r) => r.slice(0, 2))) && fC.every((r) => Number(r[2].replace(/,/g, '')) === Number(r[1])), 'funnel: names > liquid > at the trigger > ready > on the desk = classic', [fA, fC]);
  check(nums(await txt(C, '[data-el=SC-FUNNEL] h2'))[0] === Number(fA[0][1]) && nums(await txt(C, '[data-el=SC-FUNNEL] h2'))[1] === Number(fA[4][1]), 'funnel title carries first and last step');

  // ---- five checks
  const gA = await A.$$eval('[data-el=S2-GATEBARS] .su2-gb', (e) => e.map((x) => [x.dataset.gate, x.dataset.pass, x.dataset.near, x.dataset.fail]));
  const gC = await C.$$eval('[data-el=SC-GATEBARS] .sc-gb', (e) => e.map((x) => [x.dataset.gate, x.dataset.pass, x.dataset.near, x.dataset.fail, x.querySelectorAll('.sc-gb-t i').length, x.querySelector('.sc-gb-n').textContent]));
  check(gA.length === 5 && J(gA) === J(gC.map((r) => r.slice(0, 4))), 'five checks: same order, pass / nearly / fail counts = classic', [gA, gC]);
  const gNamesA = await A.$$eval('[data-el=S2-GATEBARS] .su2-gb-n', (e) => e.map((x) => x.textContent));
  check(J(gNamesA) === J(gC.map((r) => r[5])), 'check names (soft marked) = classic', [gNamesA, gC.map((r) => r[5])]);
  const G = D.gateBottleneck.gates, worst = Object.entries(G).filter(([, g]) => !g.soft).sort((a, b) => b[1].fail - a[1].fail)[0];
  check((await txt(C, '[data-el=SC-CHECKS] h2')).includes(`${worst[1].fail} of ${worst[1].total} fail`) && nums(await txt(C, '[data-el=SC-T-CHECK] .dc-tile-s'))[0] === worst[1].fail, 'title and tile name the hard check that fails most', worst);

  // ---- watch list
  const wA = await A.$$eval('[data-el=S2-WATCH] .su2-wbtn', (e) => e.map((x) => [x.textContent.split(' ')[0], x.textContent.split(' ')[1], x.classList.contains('is-bench') ? 'bench' : 'focus']));
  const wC = await C.$$eval('[data-el=SC-WATCH-ROWS] [data-sym]', (e) => e.map((x) => [x.dataset.sym, x.dataset.score, x.dataset.kind, parseFloat(x.querySelector('.sc-wr-t i').style.width)]));
  check(wA.length > 0 && J(wA) === J(wC.map((r) => r.slice(0, 3))) && wC.every((r) => Math.abs(r[3] - Number(r[1])) < 0.6), 'watch list: names, confidence, on-list vs next-in-line = classic; bar = confidence', [wA, wC]);
  check((await txt(C, '[data-el=SC-T-WATCH] .dc-tile-v')).trim() === wA[0][0], 'tile "top watch name" = first watch name');

  // ---- report-card swarm
  const sA = await A.$$eval('[data-el=S2-SWARM] circle', (e) => e.map((x) => x.querySelector('title').textContent).sort());
  const sC = await C.$$eval('[data-el=SC-SWARM-DOTS] i', (e) => e.map((x) => x.title).sort());
  const sdA = await A.$$eval('[data-el=S2-SWARM] circle[data-desk="1"]', (e) => e.length), sdC = await C.$$eval('[data-el=SC-SWARM-DOTS] i[data-desk="1"]', (e) => e.length);
  check(sA.length > 0 && J(sA) === J(sC) && sdA === sdC, 'swarm: every report card (name, score, desk mark) = classic', [sA.length, sC.length, sdA, sdC]);

  // ---- desk names
  const dA = await A.$$eval('[data-el=S2-DESK] .su2-r', (e) => e.map((x) => ({ rank: x.dataset.rank, s: x.dataset.sym, score: x.dataset.score ?? '', verdict: x.dataset.verdict, weak: x.dataset.weakReason ?? '', tier: x.dataset.tier,
    buy: x.querySelector('.su2-buy').textContent, stop: x.querySelector('.su2-stop').textContent.replace(/−.*$/, ''), pct: (x.querySelector('.su2-pct text') || {}).textContent || '', edge: (x.querySelector('[data-el=S2-EDGE]') || { dataset: {} }).dataset.word || '',
    subs: (x.querySelector('svg.su2-subs') || { getAttribute: () => '' }).getAttribute('aria-label'), ruler: ((x.querySelector('svg.su2-ruler title') || {}).textContent) || '', sketch: !!x.querySelector('svg.su2-sk'), hover: x.title })));
  const dC = await C.$$eval('[data-el=SC-DN]', (e) => e.map((x) => ({ rank: x.dataset.rank, s: x.dataset.sym, score: x.dataset.score, verdict: x.dataset.verdict, weak: x.dataset.weakReason, tier: x.dataset.tier,
    buy: x.querySelector('[data-el=SC-BUY]').textContent, stop: x.querySelector('[data-el=SC-STOP]').textContent, pct: (x.querySelector('.sc-px em') || {}).textContent || '', edge: x.dataset.edge,
    subs: [...x.querySelectorAll('.sc-sub')].map((q) => q.title.replace(/ \(\d+ of 100\)$/, '').replace(': ', ' ')).join(', '), ruler: x.querySelector('[data-el=SC-RULER]').title, bars: Number(x.querySelector('[data-el=SC-RULER]').dataset.bars), sketch: !!x.querySelector('.sc-sk'),
    candles: x.querySelectorAll('svg.sc-cdl rect:not(.sc-risk)').length, lines: x.querySelectorAll('svg.sc-cdl .sc-lv').length, hover: x.title, symBtn: !!x.querySelector('button.sc-sym') })));
  check(dA.length === D.deskBoard.length && dA.length === dC.length, 'one desk card per desk name', [dA.length, dC.length]);
  const keys = ['rank', 's', 'score', 'verdict', 'weak', 'tier', 'buy', 'stop', 'edge', 'hover'];
  check(dA.every((a, i) => keys.every((k) => String(a[k]) === String(dC[i][k]))), 'desk: rank, name, report card, verdict, weak reason, tier, buy, out, edge mark, hover = classic', dA.map((a, i) => keys.filter((k) => String(a[k]) !== String(dC[i][k])).map((k) => [a.s, k, a[k], dC[i][k]])).flat());
  check(dA.every((a, i) => a.pct.replace(/[−-]/, '').replace('%', '') === dC[i].pct.replace(/[−-]/, '').replace('% under buy', '')), 'percent under buy = classic', dA.map((a, i) => [a.pct, dC[i].pct]));
  check(dA.every((a, i) => a.subs === dC[i].subs), 'four sub-scores (word each) = classic', dA.map((a, i) => [a.subs, dC[i].subs]));
  check(dA.every((a, i) => a.ruler.length > 0 && dC[i].ruler.startsWith(a.ruler)), 'wrong / price / buy / base top / first sell = classic ruler', dA.map((a, i) => [a.ruler, dC[i].ruler]).slice(0, 2));
  check(dC.every((r) => r.sketch && dA.every((a) => a.sketch)), 'pattern sketch on every desk card');
  check(dC.every((r) => r.bars >= 20 && r.candles === r.bars && r.lines >= 3), 'every desk card draws real daily candles with buy, out and plan lines', dC.map((r) => [r.s, r.bars, r.candles, r.lines]));
  check(dC.every((r) => r.symBtn), 'every desk name is a button');
  const dhA = (await txt(A, '[data-el=S2-DESK] [data-rank-header]')).replace(/^tonight · /, '').trim(), dhC = (await txt(C, '[data-el=SC-DESK-H]')).trim();
  check(dhA.length > 0 && dhC.startsWith(dhA), 'desk header: rank basis, "all states (no per-mood data yet)", verdict counts = classic', [dhA, dhC]);
  // open card: classic row click vs clean details button
  await A.locator('[data-el=S2-DESK] .su2-r').first().click(); await A.waitForTimeout(400); await A.locator('.su2-card summary').first().click(); await A.waitForTimeout(300);
  const cardA = await A.$$eval('.su2-card [data-el=S2-GATES] [data-gate]', (e) => e.map((x) => [x.dataset.gate, x.dataset.status]));
  const firstA = await A.locator('.su2-card .su-cc').getAttribute('data-sym');
  await C.locator('[data-el=SC-DN]').first().locator('[data-el=SC-OPEN]').click(); await C.waitForTimeout(300);
  const cardC = await C.$$eval('[data-el=SC-DN] [data-el=SC-CARD] [data-gate]', (e) => e.map((x) => [x.dataset.gate, x.dataset.status]));
  const cardT = await txt(C, '[data-el=SC-CARD]');
  const x0 = D.deskBoard.find((r) => r.s === firstA), p0 = D.stocks[firstA].plan;
  check(cardA.length === 5 && J(cardA) === J(cardC), 'opened card: five gates with the same status = classic', [cardA, cardC]);
  check(cardT.includes(p0.target.toLocaleString('en-IN', { maximumFractionDigits: 2 })) && (x0.backdrop ? cardT.includes(x0.backdrop.backdrop_sentence) : true), 'opened card: first sell price and backdrop present', cardT.slice(0, 200));
  await C.locator('[data-el=SC-DN] [data-el=SC-OPEN]').first().click();
  await C.locator('[data-el=SC-DN] .sc-sym').first().click(); await C.waitForTimeout(700);
  check(await C.getByRole('dialog').first().isVisible().catch(() => false), 'a desk name opens the stock card'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  await C.locator('[data-el=SC-WATCH-ROWS] button').first().click(); await C.waitForTimeout(500);
  check(await C.getByRole('dialog').first().isVisible().catch(() => false), 'a watch name opens the stock card'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  const tE = nums(await txt(C, '[data-el=SC-T-EDGE] .dc-tile-v')), dcEB = await C.evaluate(async () => (await (await fetch('/data/edge_book.json')).json()).desk_check);
  check(tE[0] === dcEB.with_edge_here && tE[1] === dcEB.total && dC.filter((r) => r.edge === 'edge here').length === dcEB.with_edge_here, 'tile "desk names with an edge here" = edge_book desk_check = edge marks', [tE, dcEB.with_edge_here]);
  check(nums(await txt(C, '[data-el=SC-T-READY] .dc-tile-v'))[0] === Number(fA[3][1]), 'tile "ready tonight" = funnel ready step');

  // ---- coaches
  const coA = await A.$$eval('[data-el=S2-COACH] [data-coach]', (e) => e.map((x) => [x.dataset.coach, x.dataset.lane, x.dataset.n, Number(x.querySelector('[data-el=S2-FIRED]').dataset.total), Number(x.querySelector('.su2-sq em').textContent), (x.querySelector('.su2-verdict') || {}).textContent || '', x.classList.contains('is-thin'),
    ((x.querySelector('svg.su2-lift') || { getAttribute: () => '' }).getAttribute('aria-label').match(/: ([+−-][\d.]+) normal/) || [])[1] || '', x.querySelector('[data-el=S2-FIRED]').title.replace(/^[^)]*\): /, '')]));
  const coC = await C.$$eval('[data-el=SC-COACH-ROWS] [data-coach]', (e) => e.map((x) => [x.dataset.coach, x.dataset.lane, x.dataset.n, Number(x.dataset.fired), Number(x.dataset.ondesk), (x.querySelector('.sc-cn em') || {}).textContent || '', x.classList.contains('is-thin'),
    (() => { const m = x.querySelector('.tn-lift[data-mean]'); if (!m) return ''; const v = Number(m.dataset.mean); return (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(2); })(), x.querySelector('[data-el=SC-FIRED]').title.replace(/^[^)]*\): /, '')]));
  check(coA.length === 4 && J(coA) === J(coC), 'coaches: order, lane, cases, fired today (total and per rule), on desk, verdict, lift = classic', [coA, coC]);
  check(await A.locator('.su2-thin-h').count() === await C.locator('[data-el=SC-THIN]').count(), '"Not enough proof yet" heading = classic');
  await A.locator('[data-el=S2-COACH-SCOPE]').click(); await C.locator('[data-el=SC-COACH] .dc-seg button').nth(1).click(); await C.waitForTimeout(300);
  const amA = await A.$$eval('[data-el=S2-ALLMOODS]', (e) => e.map((x) => [...x.querySelectorAll('[data-mood]')].map((m) => [m.dataset.mood, !!m.querySelector('svg.su2-lift')])));
  const amC = await C.$$eval('[data-el=SC-ALLMOODS]', (e) => e.map((x) => [...x.querySelectorAll('[data-mood]')].map((m) => [m.dataset.mood, !!m.querySelector('.tn-lift[data-mean]')])));
  check(amA.length === 4 && J(amA) === J(amC), 'all-states switch: three moods per coach, lift drawn where classic draws it', [amA, amC]);
  await A.locator('[data-el=S2-COACH-SCOPE]').click(); await C.locator('[data-el=SC-COACH] .dc-seg button').nth(0).click();

  // ---- past triggers
  const tA = await A.$$eval('[data-el=S2-TRIG] circle', (e) => ({ n: e.length, stop: e.filter((x) => x.dataset.kind === 'stop').length, win: e.filter((x) => x.dataset.kind === 'win').length, flat: e.filter((x) => x.dataset.kind === 'flat').length }));
  const tg = C.locator('[data-el=SC-TRIG]'), tC = { n: Number(await tg.getAttribute('data-n')), stop: Number(await tg.getAttribute('data-stopped')), win: Number(await tg.getAttribute('data-win')), flat: Number(await tg.getAttribute('data-flat')) };
  check(tA.n > 0 && J(tA) === J(tC), 'past triggers: count, stopped, reached +1, still open = classic', [tA, tC]);
  const hSum = await C.$$eval('[data-el=SC-TRIG] .sc-hcol', (e) => e.length);
  check(hSum === 21, 'histogram: one column per quarter risk-unit from -1.25 to +4', hSum);
  const medA = (await A.$$eval('[data-el=S2-TRIG] text', (e) => e.map((x) => x.textContent).find((t) => /^median/.test(t)) || '')).replace('median ', ''), medC = (await txt(C, '.sc-hist-ml')).replace('median ', '');
  check(medA.length > 0 && medA === medC, 'median in risk-units = classic', [medA, medC]);
  const overA = (await A.$$eval('[data-el=S2-TRIG] text', (e) => e.map((x) => x.textContent).join(' '))).match(/\(\+\d+ beyond\)/), overC = (await txt(C, '[data-el=SC-TRIG] .sc-hax')).match(/\(\+\d+ beyond\)/);
  check(String(overA) === String(overC), 'values beyond +4 = classic', [overA, overC]);
  const kA = await A.$$eval('.su2-tkey span', (e) => e.map((x) => x.textContent.trim())), kC = await C.$$eval('[data-el=SC-TKEY] span', (e) => e.map((x) => x.textContent.trim()));
  check(J(kA) === J(kC), 'share stopped / reaching +1 / still open labels = classic', [kA, kC]);
  check((await txt(C, '[data-el=SC-T-STOP] .dc-tile-v')).startsWith(kA[0].split(' ')[0]), 'tile "past triggers stopped out" = key');
  check(/last \d+ sessions/.test(await txt(C, '[data-el=SC-TRIGGERS]')) && (await txt(A, '[data-el=S2-TRIG-H]')).includes('last ' + D.since.sessions + ' sessions'), 'window in words next to the shares');

  // ---- paper ledger
  const ledA = async () => { const l = A.locator('[data-el=S2-LEDGER]'); const t = await l.getAttribute('title'); return [await l.getAttribute('data-scope'), await l.getAttribute('data-n'), (t.match(/mean ([+−-][\d.]+)/) || [])[1], (t.match(/range ([+−-][\d.]+) to ([+−-][\d.]+)/) || []).slice(1).join(), (t.match(/, ([\d.]+) in 100 won/) || [])[1], (await txt(A, '[data-el=S2-LEDGER] .su2-list-h')).replace(/ (all|this) states?$/, '').replace(/^leader dip-buy, paper · /, '').trim()]; };
  const ledC = async () => { const l = C.locator('[data-el=SC-LEDGER-BODY]'); const t = await l.getAttribute('title'); return [(await l.getAttribute('data-scope')), await l.getAttribute('data-n'), (t.match(/average ([+−-][\d.]+)/) || [])[1], (t.match(/range ([+−-][\d.]+) to ([+−-][\d.]+)/) || []).slice(1).join(), (t.match(/, ([\d.]+) in 100 won/) || [])[1], (await txt(C, '[data-el=SC-LEDGER-LABEL]')).trim()]; };
  const l1A = await ledA(), l1C = await ledC();
  check(J(l1A) === J(l1C), 'paper ledger, this state: trades, mean, range, win share, window = classic', [l1A, l1C]);
  await A.locator('[data-el=S2-LEDGER-SCOPE]').click(); await C.locator('[data-el=SC-LEDGER] .dc-seg button').nth(1).click(); await C.waitForTimeout(300);
  const l2A = await ledA(), l2C = await ledC();
  check(J(l2A) === J(l2C) && l2C[0] === 'all', 'paper ledger, all states (scope switch) = classic', [l2A, l2C]);
  await C.locator('[data-el=SC-LEDGER] .dc-seg button').nth(0).click(); await C.waitForTimeout(200);
  check((await txt(C, '[data-el=SC-T-DIP] .dc-tile-v')).replace(/\s.*$/, '').replace('−', '-') === String(Number((l1C[2] || '').replace('−', '-')).toFixed(2)).replace(/^(\d)/, '+$1'), 'tile "buying dips in leaders" = ledger mean', [await txt(C, '[data-el=SC-T-DIP] .dc-tile-v'), l1C[2]]);

  // ---- drawers
  const dr = await C.$$eval('[data-el=SC-MORE] [data-drawer]', (e) => e.map((x) => x.dataset.drawer)), drA = await A.$$eval('[data-el=S2-DRAWERS] [data-drawer]', (e) => e.map((x) => x.dataset.drawer));
  check(dr.length === 5 && J(dr) === J(drA), 'five drawers carried into the last card', [dr, drA]);
  const drOk = {};
  for (const k of dr) { await C.locator(`[data-el=SC-MORE] [data-drawer=${k}]`).click(); await C.waitForTimeout(500); drOk[k] = await C.locator('#su-drawer').evaluate((e) => e.innerText.length).catch(() => 0); await C.locator(`[data-el=SC-MORE] [data-drawer=${k}]`).click(); await C.waitForTimeout(150); }
  check(Object.values(drOk).every((v) => v > 40), 'every drawer opens with content', drOk);
  check((await txt(C, '[data-el=SC-MORE] .dc-sub')).trim() === (await txt(A, '.su2-explain')).trim(), 'explainer line = classic');

  // ---- page rules
  for (const el of ['SC-TILES', 'SC-MARKET', 'SC-FUNNEL', 'SC-CHECKS', 'SC-DESK', 'SC-SWARM', 'SC-WATCH', 'SC-COACH', 'SC-TRIGGERS', 'SC-LEDGER', 'SC-MORE']) check(await C.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await C.$$eval('[data-el=SC-TILES] .dc-tile', (e) => e.length) === 6, 'six headline tiles');
  check(await C.$$eval('.su2-block, .su2-band, .su2-grid', (e) => e.length) === 0, 'no classic block left on the clean page');
  const oldCls = await C.$$eval('main.sc *', (e) => e.filter((x) => !x.closest('[data-el=SC-MORE]') && typeof x.className === 'string' && /(^|\s)(su2-|t2-|sr-|su-)/.test(x.className)).map((x) => x.className));
  check(oldCls.length === 0, 'no old class (su2-, su-, t2-, sr-) outside the explainer drawers', oldCls.slice(0, 5));
  const face = await C.evaluate(() => {
    const main = document.querySelector('main.sc'); const recs = []; const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.trim(); if (!s || !el || el.closest('[data-el=SC-MORE]') || el.closest('[hidden]')) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue; recs.push({ t: s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]') }); }
    return { recs, text: main.innerText };
  });
  const small = face.recs.filter((r) => r.fs < 12);
  check(small.length === 0, 'no text under 12px on the face', small.slice(0, 5));
  const banned = [/\btoo few\b/i, /\bUNTESTED\b/, /(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b/, /dip-buy/i, /\bADR\b/, /\bn\s?=?\s?\d+\b/, /\bchop\b/i, /\bbounce\b/i, /\b[A-Z0-9]+(?:_[A-Z0-9]+){2,}\b/];
  const faceText = face.recs.map((r) => r.t).join('\n');
  check(banned.every((re) => !re.test(faceText)), 'no banned words (too few, UNTESTED, R-multiples, dip-buy, ADR, n counts, internal ids)', banned.filter((re) => re.test(faceText)).map((re) => [String(re), (faceText.match(re) || [])[0]]));
  const dup = new Map(); for (const r of face.recs) { if (r.share || r.t.length < 12) continue; dup.set(r.t, (dup.get(r.t) || 0) + 1); }
  const dups = [...dup].filter(([, c]) => c > 1);
  check(dups.length === 0, 'repeated text of 12+ characters carries data-share="label"', dups.slice(0, 5));
  const pctNoWin = face.recs.filter((r) => /\d+ (of|in) 100\b|\d%/.test(r.t)).length;
  check(pctNoWin > 0 && /session|tonight|day|month/.test(faceText), 'shares on the face sit with a time window in words');
  const symNotBtn = await C.$$eval('main.sc [data-sym]', (e) => e.filter((x) => !x.querySelector('button') && x.tagName !== 'BUTTON').map((x) => x.dataset.sym));
  check(symNotBtn.length === 0, 'every stock row carries a button that opens the stock card', symNotBtn);
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  const cut = await P.$$eval('main.sc *', (e) => e.filter((x) => x.getBoundingClientRect().right > window.innerWidth + 1 && !x.closest('.su2-dbody') && x.getClientRects().length).map((x) => x.className).slice(0, 5));
  check(cut.length === 0, 'nothing on the clean face runs past the 390 edge', cut);
  const inner = await P.$$eval('main.sc *', (e) => e.filter((x) => !x.closest('[data-el=SC-MORE]') && getComputedStyle(x).display !== 'none' && x.scrollWidth > x.clientWidth + 1).map((x) => x.className).slice(0, 5));
  check(inner.length === 0, 'no clipped inner overflow on the clean face at 390', inner);
  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['stalk_fires', 'combo_vcp', 'descriptive_list']);
    { const dk = await Fp.$$eval('[data-el=SC-DESK] p.cl-fnd[data-finding]', (e) => e.map((x) => x.dataset.finding));
      check(JSON.stringify(dk) === JSON.stringify(['descriptive_list', 'combo_vcp']), 'study findings: SC-DESK (conviction-desk names) carries the owner\'s line and the contraction line, not the stalk-list line', dk); }
    check((await Fp.locator('[data-el=SC-DESK] [data-older-study]').count()) === 1, 'study findings: SC-DESK title (tested edge here) says its claim comes from an older study file, not the replay');
    check((await Fp.locator('[data-el=SC-DESK] p.cl-fnd[data-finding=descriptive_list]').count()) === 1, "study findings: owner's line (descriptive list, no measured net edge) on SC-DESK");
    check((await Fp.locator('[data-el=SC-T-EDGE] [data-older-study]').count()) === 1, 'study findings: tile SC-T-EDGE says its claim comes from an older study file, not the replay');
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
