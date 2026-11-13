// HOLDINGS, clean look (12 Nov 2026): the native build must show the same datapoints as the classic face (which verify_holdings.cjs checks
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// against the payloads). This script renders both looks, in both states, and compares them value by value, then checks the clean page's rules.
// Usage: UX_BASE=http://127.0.0.1:5300 [UX_OUT=dir] node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_holdings_clean.cjs
//   UX_OUT: when set, full-page captures of the clean face go there (empty_1600, empty_390, held_1600, held_390).
// States: (1) "empty" = the payload as shipped (8 Nov 2026: no positions); (2) "held" = a SYNTHETIC fixture served by request interception for
// /data/positions_copilot.json only (verify_holdings.cjs's method). Four fixture rows use real symbols that have daily bars in this copy so the
// candle charts can be checked; one (FIXTUREE) has none, to check the no-prices state. Every headline reads "FIXTURE:". Nothing is written to web/public/data.
//
// INVENTORY of the classic face (HoldingsV2, holdingsV2.ts) and where each item lives on the clean face:
//  band     H2-HEAD-SMALL small/mid mood headline (+ hover: effective state, small_mid_state) ................ HC-HEAD-SMALL (+ title)
//           H2-HEAD-LARGE large-cap mood · phase word · N sessions since the washout ........................ HC-HEAD-LARGE
//           ribbon: 120 sessions (40 at phone width), mood per session, today outlined; legend ............... HC-RIBBON (120 cells at every width)
//  block 1  H2-HERO heroSentence (nothing to sell / N held: X to exit, Y to trim) ............................. HC-HERO (+ HC-T-HELD tile counts)
//           H2-STALE "Holdings as of …; the latest close is …" (only when stale) ................................ HC-STALE
//           rank header: as of date · sorted exit, trim, hold · all states (no per-mood data yet) .............. HC-RANK (card 1 sub)
//           zone key: exit zone / profit zone / today .......................................................... legend under the cards
//           per holding (H2-TILES li[data-pos]): verdict word, kind colour, symbol (opens StockOverlay), Copy order
//           (only when decide() carries a quantity; data-act unless stale; button title = order text), why line
//           (damage words · day N), hover (verdict · day, headline, exit policy, damage + structure words),
//           track: today R, best so far, hard stop, your stop (% below), your buy, first sale, stop to buy, zone .. HC-CARD (h3 word, data-kind, title = classic
//                                                                                                              hover, .hc-copy title, data-act, HC-WHY, HC-SCALE
//                                                                                                              data-now/best/stop/first/be/cat/zone, HC-STOPPCT)
//           empty: example track (H2-GHOST), next step "type in what you hold" + fields, Zerodha import, Dhan login
//           with status, each with the source message in its hover ............................................. HC-ADD [data-source] (same titles), HC-EXAMPLE
//           watch list (empty only): top 4 of conviction.json: symbol, confidence, buy zone, out below, hover;
//           click opens the stock ............................................................................... HC-WATCH .hc-wwrap (same title) + WatchCard candles
//           H2-AFTER: sold on re-entry watch, alerts (+ position_alerts events), cooldowns, without a stop, as of .. HC-AFTER [data-k][data-n]
//  block 2  (card 2 title: the copilot's room word only when no bar is amber; otherwise the amber caps by name and number, room word kept in HC-ROOMWORD)
//           roomWord + hover (state, reason, profile, capital, status) ........................................ HC-ROOMC title + .hc-room title
//           rank header "loss vs each limit · sorted by window · all states" ................................... HC-ROOM-SUB
//           four loss bars: today, this week, this month, from peak: pct of limit, hit ........................ HC-LIMITS .hc-lrow (data-pct/limit/hit, title
//                                                                                                              = classic aria piece) + tiles HC-T-DAY/WEEK/MONTH
//           open risk: pct of cap (+ hover: rupees, risk per trade) ............................................. HC-HEAT (same text, same title) + HC-T-RISK
//           slots: N of M used, squares ......................................................................... HC-SLOTS (same text, title, squares)
//           entries: today N of cap · week N of cap, squares; hover with entries left next session ............. HC-ENTRIES (same) + HC-T-TRADES
//  block 3  "in this state" hover (router state, effective state, version, leg label) ......................... HC-EXIT-SUB title
//           mood pair: tonight (small, mid) vs the exit rule reads (large caps), = or ≠, the sentence .......... HC-MISMATCH (data-differ, data-eff, data-rule)
//           ruler: mood (state word), stop: sell all at −1, your buy, first sale (fraction, stop to buy), stop to
//           buy level, trail the rest; hover (trail, close rule, extension trims) ............................... .hc-ruler (same data-leg, same title) + rule list
//           "all states" toggle adds the other leg ............................................................. Seg "Both moods"
//  drawers  explainer line; How to add holdings (summary.message, sources, fields); Read all values (per holding,
//           account, entries left, cooldown, nags, copilot market read, F&O ban, link to LAB); keys hint ...... HC-MORE (the classic Drawers, unchanged)
//  New on the clean face (same rows, no new rule): real daily candles per holding with buy / stop / hard stop / first-sale (or stop-to-buy)
//  lines (first-sale price = buy + first-sale risk units × risk per share, the point the classic track draws on its R scale); risk units and
//  rupees (trade.pnl_rs) since the buy; shares and buy price; "time stop: none in this rule" said in words.
const { chromium } = require('playwright');
const { coherenceChecks } = require('./coherence_checks.cjs');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const OUT = process.env.UX_OUT ? path.resolve(process.env.UX_OUT) : null;
if (OUT) fs.mkdirSync(OUT, { recursive: true });
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const nums = (s) => ((s || '').replace(/−/g, '-').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const sq = (s) => (s || '').replace(/\s+/g, ' ').trim();
const TIP = `const tip = (e) => e ? (e.getAttribute('title') || e.getAttribute('data-dk-tip') || '') : '';`;
const ev = (p, fn, arg) => p.evaluate(`(() => { ${TIP} return (${fn})(${J(arg ?? null)}); })()`);

/* SYNTHETIC FIXTURE: shapes follow web/tools/copilot.py analyze()/decide() (as in verify_holdings.cjs); prices follow each symbol's real
   close on the payload date so the candles and lines line up. Quantities, buys and stops are invented. */
async function fixture(real) {
  const asof = real.asof;
  const closeOn = async (s) => { try { const j = await (await fetch(`${BASE}/data/bars/${s}.json`)).json(); let i = -1; j.d.forEach((d, k) => { if (d <= asof) i = k; }); return i >= 0 ? j.c[i] : null; } catch { return null; } };
  const pos = (symbol, close, avg, stop, qty, state, action, qty_action, mfe_r, label, entry, headline) => {
    const R = avg - stop, r_now = Math.round(((close - avg) / R) * 100) / 100;
    return { symbol, qty, avg_price: avg, entry_date: entry, planned_stop: stop, setup: null, status: 'OK',
      trade: { close, ret_pct: Math.round((close / avg - 1) * 1000) / 10, pnl_rs: Math.round((close - avg) * qty), r_now, mfe_r, days_held: Math.max(1, Math.round((Date.parse(asof) - Date.parse(entry)) / 864e5 * 5 / 7)) },
      levels: { trading_stop: stop, R_per_share: R, catastrophic: { level: avg - 2 * R, r_at_level: -2, rule: '2R below your entry' } },
      damage: { label },
      decision: { state, action, qty_action, headline: `FIXTURE: ${headline}`, reasons: [{ rule: 'FIXTURE', text: 'Synthetic fixture row for layout checks.' }],
        exit_policy: { router_state: 'EXPANDING', version: 'poly_default', primary: 'FIXTURE: keep the original stop until +2.5R.', hover: 'FIXTURE hover' },
        hold_through: { catastrophic_stop: avg - 2 * R, expiry_rule: 'FIXTURE expiry' } } };
  };
  const c = { COFORGE: await closeOn('COFORGE'), GLENMARK: await closeOn('GLENMARK'), INDHOTEL: await closeOn('INDHOTEL'), DRREDDY: await closeOn('DRREDDY') };
  const positions = [
    pos('INDHOTEL', c.INDHOTEL, 830, 795, 50, 'HOLD', 'NONE', null, 1.98, null, '2026-10-29', 'holding above the 21-day average'),
    pos('COFORGE', c.COFORGE, 2150, 2090, 20, 'EXIT', 'SELL_ALL', 20, 0.4, 'DISTRIBUTION', '2026-10-28', 'closed below the stop on heavy selling'),
    pos('DRREDDY', c.DRREDDY, 1340, 1290, 30, 'HOLD_WATCH', 'NONE', null, 0.9, 'MIXED', '2026-11-03', 'results in four sessions'),
    pos('GLENMARK', c.GLENMARK, 2300, 2190, 10, 'TAKE_PROFIT', 'SELL_TRANCHE', 3, 3.4, null, '2026-10-20', 'first sale reached'),
    pos('FIXTUREE', 94.5, 100, 95, 100, 'TRIM_HALF_RECLAIM_WATCH', 'SELL_HALF', 50, 0.2, 'BETA_FLUSH', '2026-11-04', 'stop broke with the market'),
  ];
  return { ...real, status: 'OK', positions, exitedWatch: [{ s: 'FIXTUREZ' }], summary: { ...real.summary, n: positions.length, exitToday: ['COFORGE'] },
    /* day loss at 80% of its cap: web/tools/risk_limits.py (warn_fraction 0.75) would write state WARN with this reason */
    limits: { ...real.limits, state: 'WARN', reason: 'Close to a limit: daily loss is 3.2% against a 4.0% limit (80% used).', capacity: { ...real.limits.capacity, open_positions: positions.length, slots_free: 8 - positions.length, open_risk_pct: 3.1, open_risk_rs: 4650 },
      pnl: { ...real.limits.pnl, day: { ...real.limits.pnl.day, pct: -3.2 }, week: { ...real.limits.pnl.week, pct: -2.5 } } },
    guardrails: { ...real.guardrails, cooldown: { ...real.guardrails.cooldown, active: [{ s: 'FIXTUREZ' }] }, trade_caps: { ...real.guardrails.trade_caps, today: { count: 1, cap: 4 }, week: { count: 5, cap: 12 } } } };
}

(async () => {
  const b = await chromium.launch(); const errs = [];
  const real = await (await fetch(`${BASE}/data/positions_copilot.json`)).json();
  const fx = await fixture(real);
  const open = async (look, state, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(`${look}/${state}: ${e}`));
    if (state === 'held') await p.route('**/data/positions_copilot.json*', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(fx) }));
    await p.goto(`${BASE}/?desk=${look}#holdings`, { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=HC-RIBBON] i', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=HC-RIBBON] i'), String(e).slice(0, 160))); await p.waitForSelector(state === 'held' ? '[data-el=HC-CARD]' : '[data-el=HC-ADD]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + (state === 'held' ? '[data-el=HC-CARD]' : '[data-el=HC-ADD]'), String(e).slice(0, 160))); if (state === 'empty') await p.waitForSelector('[data-el=HC-WATCH] .dc-watch svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=HC-WATCH] .dc-watch svg'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=H2-HERO]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=H2-HERO]'), String(e).slice(0, 160))); await p.waitForSelector('[data-ribbon]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-ribbon]'), String(e).slice(0, 160))); if (state === 'empty') await p.waitForSelector('[data-el=H2-WATCH-STRIP] .dkw-card', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=H2-WATCH-STRIP] .dkw-card'), String(e).slice(0, 160))); }
    await p.waitForTimeout(2500); return p;
  };
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  const noHover = (sel) => `() => { const e = document.querySelector('${sel}'); if (!e) return ''; const c = e.cloneNode(true); c.querySelectorAll('.hover-card').forEach((x) => x.remove()); return c.textContent; }`;
  const hcard = (sel) => `() => { const h = document.querySelector('${sel} .hover-card'); return h ? h.querySelector('b').textContent + ': ' + (h.querySelector('span') || {}).textContent : ''; }`;

  for (const state of ['empty', 'held']) {
    const T = (s) => `${state}: ${s}`;
    const pf = state === 'held' ? fx : real;
    const A = await open('classic', state), C = await open('clean', state);
    check(await C.locator('[data-screen=holdings-clean]').count() >= 1 && await A.locator('[data-screen=holdings-v2]').count() === 1 && await C.locator('main.h2').count() === 0 && await A.locator('main.hc').count() === 0, T('each look renders its own component'));

    // ---- band
    const hsA = sq(await ev(A, noHover('[data-el=H2-HEAD-SMALL]'))), hsC = sq(await txt(C, '[data-el=HC-HEAD-SMALL]'));
    check(hsA.length > 0 && hsA === hsC, T('small/mid mood headline = classic'), [hsA, hsC]);
    check(await ev(A, hcard('[data-el=H2-HEAD-SMALL]')) === await ev(C, `() => tip(document.querySelector('[data-el=HC-HEAD-SMALL]'))`), T('small/mid headline hover = classic'));
    const hlA = sq(await txt(A, '[data-el=H2-HEAD-LARGE]')), hlC = sq(await txt(C, '[data-el=HC-HEAD-LARGE]'));
    check(hlA.length > 0 && hlA === hlC, T('large-cap mood, phase, sessions since the washout = classic'), [hlA, hlC]);
    const ribA = await A.$$eval('[data-el=H2-BAND] [data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', x.classList.contains('is-today')]));
    const ribC = await C.$$eval('[data-el=HC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today')]));
    check(ribA.length === 120 && J(ribA) === J(ribC), T('mood history: same 120 sessions, same mood each, today outlined last'), [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);

    // ---- block 1
    const heroA = sq(await txt(A, '[data-el=H2-HERO]')), heroC = sq(await txt(C, '[data-el=HC-HERO]'));
    check(heroA.length > 0 && heroA === heroC, T('hero sentence = classic'), [heroA, heroC]);
    check(await A.locator('[data-el=H2-STALE]').count() === await C.locator('[data-el=HC-STALE]').count(), T('stale line shown in both or neither'));
    const rk = sq(await txt(C, '[data-el=HC-RANK]')), rkA = sq(await txt(A, '[data-el=H2-B1] [data-rank-header]'));
    check(/sorted exit, trim, hold/.test(rkA) && rk.includes('sorted exit, trim, hold') && /as of/.test(rk) && /no per-state data yet/.test(rk), T('rank header: as-of date, sort basis and state scope'), [rkA, rk]);
    const heldT = nums(await txt(C, '[data-el=HC-T-HELD] .dc-tile-v'));
    check(heldT[0] === pf.positions.length && heldT[1] === pf.limits.capacity.max_positions, T('tile: held of slots = file'), heldT);

    const afterA = sq(await txt(A, '[data-el=H2-AFTER]')), afterC = await C.$$eval('[data-el=HC-AFTER] [data-k]', (e) => Object.fromEntries(e.map((x) => [x.dataset.k, +x.dataset.n])));
    const expAfter = { watch: (pf.exitedWatch || []).length, alerts: (pf.alerts || []).length + 0, cooldowns: (pf.guardrails.cooldown.active || []).length, nostop: (pf.guardrails.no_stop || []).length };
    const classicHas = (n, w) => n === 0 ? !new RegExp(`\\b\\d+ ${w}`).test(afterA) : afterA.includes(`${n} ${w}`);
    check(J(afterC) === J(expAfter) && classicHas(expAfter.watch, 'sold, on re-entry watch') && classicHas(expAfter.cooldowns, 'cooldowns') && classicHas(expAfter.nostop, 'without a stop'), T('after the open: four counts = classic line'), [afterA, afterC]);
    check(sq(await txt(C, '[data-el=HC-AFTER] h3')).endsWith(`as of ${new Date(pf.asof + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })}`), T('after the open carries its as-of date'));

    if (state === 'empty') {
      const srcA = await A.$$eval('[data-el=H2-ADD] [data-source]', (e) => e.map((x) => [x.dataset.source, x.getAttribute('title') || '']));
      const srcC = await C.$$eval('[data-el=HC-ADD] [data-source]', (e) => e.map((x) => [x.dataset.source, x.getAttribute('title') || '']));
      check(srcA.length === 3 && J(srcA) === J(srcC), T('three ways to add, same order, same source messages in the hovers'), [srcA, srcC]);
      const dhA = sq(await txt(A, '[data-el=H2-ADD] .h2-ss')).replace(/[()]/g, ''), dhC = await C.getAttribute('[data-el=HC-ADD] [data-source=dhan] .hc-st', 'data-status');
      check(dhA === dhC && sq(await txt(C, '[data-el=HC-ADD] [data-source=dhan] .hc-st')) === dhC, T('Dhan status = classic'), [dhA, dhC]);
      check(/name, shares, buy price, buy date, your stop/.test(await txt(C, '[data-el=HC-ADD] .is-next')) && /Next step: type in what you hold/.test(await txt(C, '[data-el=HC-ADD] .is-next')), T('next step and its fields = classic'));
      check(await A.locator('[data-el=H2-GHOST] svg[data-example="1"]').count() === 1 && await C.locator('[data-el=HC-EXAMPLE][data-example="1"]').count() === 1 && await C.locator('[data-el=HC-CARD]').count() === 0, T('example scale shown, no invented holdings'));
      const ex = await C.$eval('[data-el=HC-EXAMPLE]', (e) => [e.dataset.stop, e.dataset.now, e.dataset.best, e.dataset.first, e.dataset.cat, e.dataset.zone]);
      check(J(ex) === J(['-1', '0.6', '1.3', '2.2', '-2', 'hold']), T('example scale = the classic example track (stop, today, best, first sale, hard stop, zone)'), ex);
      const wA = await A.$$eval('[data-el=H2-WATCH-STRIP] .dkw-card', (e) => e.map((x) => ({ s: x.dataset.sym, score: x.dataset.score, t: x.getAttribute('title'), n: x.innerText })));
      const wC = await C.$$eval('[data-el=HC-WATCH] .hc-wwrap', (e) => e.map((x) => ({ s: x.dataset.sym, score: x.dataset.score, t: x.getAttribute('title'), n: x.querySelector('.dc-watch-f').innerText })));
      check(wA.length === 4 && J(wA.map((x) => [x.s, x.score, x.t])) === J(wC.map((x) => [x.s, x.score, x.t])), T('watch list: same 4 names, confidence and hover as classic'), [wA.map((x) => x.s), wC.map((x) => x.s)]);
      check(wA.every((x, i) => { const a = nums(x.n), c = nums(wC[i].n); return a.length >= 3 && J(a.slice(-3)) === J(c.slice(0, 3)); }), T('watch list: buy zone and out-below prices = classic'), wA.map((x, i) => [nums(x.n), nums(wC[i].n)]));
      const wk = await C.$$eval('[data-el=HC-WATCH] .dc-watch svg', (e) => e.map((s) => [s.dataset.kind, +s.dataset.n]));
      check(wk.length === 4 && wk.every(([k, n]) => k === 'ohlc' && n >= 20), T('watch list: real daily candles on every card'), wk);
      const t4 = sq(await txt(C, '[data-el=HC-WATCHC] h2'));
      check(t4.includes(wA[0].s) && t4.includes(`${wA[0].score} of 100`), T('card 4 title names the top watch name and its confidence'), t4);
    } else {
      check(await C.locator('[data-el=HC-WATCHC]').count() === 0 && await A.locator('[data-el=H2-WATCH]').count() === 0, T('watch list hidden while holding (as classic)'));
      const tA = await ev(A, `() => [...document.querySelectorAll('[data-el=H2-TILES] li[data-pos]')].map((li) => { const a = li.querySelector('svg.h2-track').getAttribute('aria-label'); const m = /price (-?[\\d.]+) R from your buy, in the (\\w+) zone, stop (-?[\\d.?]+)% below/.exec(a) || []; return { s: li.dataset.pos, k: li.dataset.kind, w: li.querySelector('.h2-verdict').textContent, t: tip(li), copy: (li.querySelector('.h2-copy') || {}).title || '', act: !!li.querySelector('[data-act="1"] .h2-copy'), now: m[1], zone: li.querySelector('svg.h2-track').dataset.zone, stop: m[3] }; })`);
      const tC = await ev(C, `() => [...document.querySelectorAll('[data-el=HC-CARD]')].map((c) => { const sc = c.querySelector('[data-el=HC-SCALE]'); return { s: c.dataset.pos, k: c.dataset.kind, w: c.querySelector('h3').textContent, t: tip(c), copy: (c.querySelector('.hc-copy') || {}).title || '', act: !!c.querySelector('[data-act="1"] .hc-copy'), now: sc.dataset.now === '' ? undefined : Number(sc.dataset.now).toFixed(1), zone: sc.dataset.zone, stop: c.querySelector('[data-el=HC-STOPPCT]').textContent.replace('%', ''), sym: c.querySelector('button.tn-sym').textContent }; })`);
      check(tA.length === 5 && J(tA.map((x) => x.s)) === J(tC.map((x) => x.s)), T('one card per holding, same order (exit, trim, hold) as classic'), [tA.map((x) => x.s), tC.map((x) => x.s)]);
      check(J(tA.map((x) => [x.k, x.w])) === J(tC.map((x) => [x.k, x.w])), T('verdict word and kind = classic'), tC.map((x) => x.w));
      check(J(tA.map((x) => x.t)) === J(tC.map((x) => x.t)), T('card hover (verdict, day, headline, exit plan, damage) = classic tile hover'), tA.map((x, i) => [x.t, tC[i].t]).filter((x) => x[0] !== x[1]).slice(0, 2));
      check(J(tA.map((x) => [x.copy, x.act])) === J(tC.map((x) => [x.copy, x.act])) && tC.filter((x) => x.copy).length === 3, T('Copy order: same holdings, same order text, same act flag'), tC.map((x) => [x.s, x.copy, x.act]));
      check(J(tA.map((x) => [x.now, x.zone])) === J(tC.map((x) => [x.now, x.zone])), T('risk-unit scale: today and zone = classic track'), [tA.map((x) => [x.now, x.zone]), tC.map((x) => [x.now, x.zone])]);
      check(tA.every((x, i) => Math.abs(Number(x.stop)) === Number(tC[i].stop)), T('distance to the stop from today\'s close = classic track label'), [tA.map((x) => x.stop), tC.map((x) => x.stop)]);
      check(tC.every((x) => x.sym === x.s), T('every card carries its symbol as a button'));
      const byS = Object.fromEntries(fx.positions.map((q) => [q.symbol, q]));
      const dat = await C.$$eval('[data-el=HC-CARD]', (e) => e.map((c) => { const sc = c.querySelector('[data-el=HC-SCALE]'); return { s: c.dataset.pos, r: c.dataset.r, days: c.dataset.days, pnl: c.dataset.pnl, best: sc.dataset.best, cat: sc.dataset.cat, stop: sc.dataset.stop, be: sc.dataset.be, why: c.querySelector('[data-el=HC-WHY]').textContent, R: c.querySelector('[data-el=HC-R]').textContent, P: c.querySelector('[data-el=HC-PNL]').textContent, chart: c.dataset.chart, bars: +c.dataset.bars, lines: Object.fromEntries([...c.querySelectorAll('line[data-line]')].map((l) => [l.dataset.line, +l.dataset.v])) }; }));
      check(dat.every((d) => { const q = byS[d.s]; return +d.r === q.trade.r_now && +d.days === q.trade.days_held && +d.pnl === q.trade.pnl_rs && +d.best === q.trade.mfe_r && +d.cat === q.levels.catastrophic.r_at_level && d.stop === '-1'; }), T('risk units, days held, rupees, best so far, hard stop = file'), dat.map((d) => [d.s, d.r, d.days, d.pnl]));
      check(dat.every((d) => { const q = byS[d.s]; return Math.abs(nums(d.R)[0] - q.trade.r_now) < 0.051 && Math.abs(Math.abs(nums(d.P)[0]) - Math.abs(q.trade.pnl_rs)) <= 1; }), T('printed risk units and rupees = file'), dat.map((d) => [d.s, d.R, d.P]));
      check(dat.every((d) => d.why.startsWith(byS[d.s].decision.headline)), T('reason sentence = decision headline'));
      const real4 = dat.filter((d) => d.s !== 'FIXTUREE');
      check(real4.length === 4 && real4.every((d) => d.chart === 'ohlc' && d.bars >= 30), T('real daily candles on every holding with prices in this copy'), real4.map((d) => [d.s, d.chart, d.bars]));
      check(real4.every((d) => { const q = byS[d.s]; return d.lines.buy === q.avg_price && d.lines.stop === q.levels.trading_stop && d.lines.hard === q.levels.catastrophic.level && Math.abs(d.lines.be - (q.avg_price + 2.5 * q.levels.R_per_share)) < 1e-6; }), T('buy, stop, hard stop and stop-to-buy lines at the file levels'), real4.map((d) => [d.s, d.lines]));
      const fe = dat.find((d) => d.s === 'FIXTUREE');
      check(fe && fe.chart === 'none' && /No daily prices/.test(await txt(C, '[data-pos=FIXTUREE] .hc-chart')), T('a holding with no prices in this copy says so'), fe && fe.chart);
      const ao = await C.$$eval('[data-el=HC-CARD]', (e) => e.map((c) => { const t = c.querySelector('[data-el=HC-ASOF]'), l = c.querySelector('[data-el=HC-ASOF-LINE]'); return { s: c.dataset.pos, asof: t?.dataset.asof, last: t?.dataset.last, txt: t?.textContent, line: l?.dataset.asof }; }));
      const lastBar = {}; for (const d of real4) lastBar[d.s] = (await (await fetch(`${BASE}/data/bars/${d.s}.json`)).json()).d.slice(-1)[0];
      const dm = (iso) => new Date(iso + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
      check(ao.every((x) => x.s === 'FIXTUREE' ? !x.txt && !x.line : lastBar[x.s] > fx.asof ? x.asof === fx.asof && x.line === fx.asof && x.last === lastBar[x.s] && x.txt === `verdict as of ${dm(fx.asof)}; candles to ${dm(lastBar[x.s])}` : !x.txt && !x.line), T('candles after the positions date: dashed line at the as-of date and "verdict as of …; candles to …" from the two dates'), ao);
      const kindTone = await C.$$eval('[data-el=HC-CARD]', (e) => e.map((c) => [c.dataset.kind, getComputedStyle(c.querySelector('h3')).color]));
      const toks = await C.evaluate(() => { const cs = getComputedStyle(document.querySelector('.dc-root')); return [cs.getPropertyValue('--dc-teal').trim(), cs.getPropertyValue('--dc-amber').trim()]; });
      const hex = (h) => { const m = /^#(..)(..)(..)$/.exec(h); return m ? `rgb(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)})` : h; };
      check(kindTone.every(([k, c]) => (k === 'exit' || k === 'trim') ? c === hex(toks[1]) : k === 'hold' ? c === hex(toks[0]) : true), T('verdict colour: exit and trim amber, hold teal'), kindTone);
      const t1 = sq(await txt(C, '[data-el=HC-OPENC] h2'));
      check(t1.includes('COFORGE: exit at the open') && t1.includes('GLENMARK: take profit') && /2 to hold/.test(t1), T('card 1 title names what to do with each name'), t1);
      // Copy order copies (never places): the toast carries the order text
      await C.context().grantPermissions(['clipboard-read', 'clipboard-write']).catch(() => {});
      await C.locator('[data-pos=COFORGE] .hc-copy').click(); await C.waitForTimeout(400);
      check((await C.locator('body').innerText()).includes('SELL 20 COFORGE NSE at the open'), T('Copy order copies the order text (toast shows it)'));
      // symbol opens the stock overlay, as classic
      await A.locator('[data-pos=COFORGE] .t2-sym').click(); await A.waitForTimeout(500);
      const dA = await A.getByRole('dialog').first().getAttribute('aria-label').catch(() => null); await A.keyboard.press('Escape');
      await C.locator('[data-pos=COFORGE] button.tn-sym').click(); await C.waitForTimeout(500);
      const dC = await C.getByRole('dialog').first().getAttribute('aria-label').catch(() => null);
      check(await C.getByRole('dialog').first().isVisible() && dA === dC, T('a holding name opens the same stock overlay as classic'), [dA, dC]); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
    }

    // ---- block 2
    const rwA = sq(await txt(A, '[data-el=H2-B2] .h2-rw')), t2 = sq(await txt(C, '[data-el=HC-ROOMC] h2'));
    const rows2 = await C.$$eval('[data-el=HC-LIMITS] .hc-lrow', (e) => e.map((x) => ({ k: x.dataset.key, pct: +x.dataset.pct, lim: +x.dataset.limit, hit: x.dataset.hit === '1', amber: x.classList.contains('is-close') })));
    const amber2 = rows2.filter((r) => r.amber);
    if (!amber2.length) check(rwA.length > 0 && t2 === `2 · ${rwA}` && await C.locator('[data-el=HC-ROOMWORD]').count() === 0, T('no bar amber: card 2 title = classic room word'), [rwA, t2]);
    else {
      check(!/clear/i.test(t2) && amber2.every((r) => t2.includes(`${r.pct}% of the ${r.lim}% cap`)) && (amber2.some((r) => r.hit) ? /^2 · Loss cap reached/.test(t2) : /^2 · Close to a loss cap/.test(t2)), T('amber bar: card 2 title names each amber cap with its numbers and window, never "clear"'), [t2, amber2]);
      check(sq(await txt(C, '[data-el=HC-ROOMWORD]')) === `Copilot’s account state tonight: ${rwA}`, T('amber bar: classic room word kept on the card'), [rwA, await txt(C, '[data-el=HC-ROOMWORD]')]);
    }
    check(amber2.length === (state === 'held' ? 1 : 0) && (state === 'empty' || amber2[0].k === 'day'), T('the fixture state exercises the expected amber bars'), rows2);
    check(await A.getAttribute('[data-el=H2-B2] .h2-rw', 'title') === await C.getAttribute('[data-el=HC-ROOMC] .hc-room', 'title'), T('room hover (state, reason, profile, capital, status) = classic'));
    const limA = (await A.getAttribute('[data-el=H2-LIMITS]', 'aria-label')).split('; ');
    const limC = await C.$$eval('[data-el=HC-LIMITS] .hc-lrow', (e) => e.map((x) => x.getAttribute('title')));
    check(limA.length === 4 && J(limA) === J(limC), T('four loss bars: same windows, losses and caps as classic'), [limA, limC]);
    const lb = await C.$$eval('[data-el=HC-LIMITS] .hc-lrow', (e) => e.map((x) => [x.dataset.key, +x.dataset.pct, +x.dataset.limit, x.dataset.hit]));
    const P = pf.limits.pnl, expL = [['day', P.day.pct, P.day.limit_pct], ['week', P.week.pct, P.week.limit_pct], ['month', P.month.pct, P.month.limit_pct], ['account', P.account.drawdown_pct, P.account.limit_pct]];
    check(J(lb.map((x) => x.slice(0, 3))) === J(expL), T('loss bars = positions_copilot.json limits.pnl'), lb);
    for (const [k, el] of [['day', 'HC-T-DAY'], ['week', 'HC-T-WEEK'], ['month', 'HC-T-MONTH']]) { const v = nums(await txt(C, `[data-el=${el}] .dc-tile-v`)); const e = expL.find((x) => x[0] === k); check(v[0] === e[1] && v[1] === e[2], T(`tile ${el}: loss of cap = file`), v); }
    const closeRows = await C.$$eval('[data-el=HC-LIMITS] .hc-lrow', (e) => e.map((x) => [x.dataset.key, x.classList.contains('is-close')]));
    check(closeRows.every(([k, c]) => c === (() => { const e = expL.find((x) => x[0] === k); return e[1] < 0 && Math.abs(e[1]) / Math.abs(e[2]) >= 0.75; })()), T('a bar turns amber only when close to its cap'), closeRows);
    for (const [a, c] of [['H2-HEAT', 'HC-HEAT'], ['H2-SLOTS', 'HC-SLOTS'], ['H2-ENTRIES', 'HC-ENTRIES']]) {
      const vA = sq(await txt(A, `[data-el=${a}] .h2-v`)), vC = sq(await txt(C, `[data-el=${c}] > b`));
      check(vA.length > 0 && vA === vC && await A.getAttribute(`[data-el=${a}]`, 'title') === await C.getAttribute(`[data-el=${c}]`, 'title'), T(`${c}: same text and hover as classic`), [vA, vC]);
    }
    const sqA = [await A.locator('[data-el=H2-SLOTS] .h2-sqs i').count(), await A.locator('[data-el=H2-SLOTS] .h2-sqs i.is-on').count(), await A.locator('[data-el=H2-ENTRIES] .h2-sqs i').count(), await A.locator('[data-el=H2-ENTRIES] .h2-sqs i.is-on').count()];
    const sqC = [await C.locator('[data-el=HC-SLOTS] .hc-sqs i').count(), await C.locator('[data-el=HC-SLOTS] .hc-sqs i.is-on').count(), await C.locator('[data-el=HC-ENTRIES] .hc-sqs i').count(), await C.locator('[data-el=HC-ENTRIES] .hc-sqs i.is-on').count()];
    check(J(sqA) === J(sqC), T('slot and new-trade squares (total and filled) = classic'), [sqA, sqC]);
    const tr = nums(await txt(C, '[data-el=HC-T-TRADES]')), tcF = pf.guardrails.trade_caps;
    check(tr[0] === tcF.today.count && tr[1] === tcF.today.cap && tr[2] === tcF.entries_left_next_session && tr.includes(tcF.week.count) && tr.includes(tcF.week.cap), T('tile: trades used today, left next session, this week = file'), tr);
    const rk2 = nums(await txt(C, '[data-el=HC-T-RISK] .dc-tile-v'));
    check(rk2[0] === pf.limits.capacity.open_risk_pct && rk2[1] === pf.limits.capacity.heat_limit_pct, T('tile: open risk of cap = file'), rk2);
    const tl = await C.$$eval('[data-el=HC-T-DAY], [data-el=HC-T-WEEK], [data-el=HC-T-MONTH], [data-el=HC-T-RISK]', (e) => e.map((x) => { const v = x.querySelector('.dc-tile-v'), sm = v.querySelector('small'); return [x.dataset.el, sm.getClientRects().length, Math.round(v.getBoundingClientRect().height), Math.round(v.querySelector('svg').getBoundingClientRect().height)]; }));
    check(tl.every(([, lines, h, nh]) => lines === 1 && h <= nh + 24), T('loss and risk tiles read on two lines at 1600 (value, then cap and window)'), tl);

    // ---- block 3
    check(await A.getAttribute('[data-el=H2-EXIT-H] > span', 'title') === await C.getAttribute('[data-el=HC-EXIT-SUB]', 'title'), T('"in this state" hover (router state, effective state, version) = classic'));
    const mmA = await A.$eval('[data-el=H2-MISMATCH]', (e) => ({ d: e.dataset.differ, a: e.querySelector('svg').getAttribute('aria-label'), line: !!e.querySelector('.h2-mline') }));
    const mmC = await C.$eval('[data-el=HC-MISMATCH]', (e) => ({ d: e.dataset.differ, eff: e.dataset.eff, rule: e.dataset.rule, line: !!e.querySelector('.hc-mline') }));
    check(mmA.d === mmC.d && mmA.line === mmC.line && mmA.a.includes(`small and mid caps: ${mmC.eff}`) && mmA.a.includes(`large-cap mood: ${mmC.rule}`), T('mood the exit rule reads vs tonight\'s = classic, mismatch said once'), [mmA, mmC]);
    const legs = async (p, sel) => p.$$eval(sel, (e) => e.map((x) => [x.dataset.leg, x.getAttribute('title')]));
    let lA = await legs(A, '[data-el=H2-EXIT] figure.h2-ruler'), lC = await legs(C, '[data-el=HC-EXIT] figure.hc-ruler');
    check(lA.length === 1 && J(lA) === J(lC), T('exit scale in this state: same leg, same hover (first sale, stop to buy, trail, close rule, trims)'), [lA, lC]);
    await A.locator('[data-el=H2-EXIT] .h2-all').click(); await C.locator('[data-el=HC-EXIT] .dc-seg button', { hasText: 'Both moods' }).click(); await C.waitForTimeout(300);
    const chop = sq(await txt(C, '[data-el=HC-EXIT] figure.hc-ruler[data-leg=CHOPPY] [data-rule=first]'));
    check(chop.includes('the lower of +1 risk unit and +5% above your buy, when a day’s high reaches it') && !/any day you hold/.test(await txt(C, 'main[data-el=HC]')), T('first sale worded as archetypes.py partial_level / simulate do it (lower of +1R and +5%, on a session high)'), chop);
    lA = await legs(A, '[data-el=H2-EXIT] figure.h2-ruler'); lC = await legs(C, '[data-el=HC-EXIT] figure.hc-ruler');
    check(lA.length === 2 && J(lA) === J(lC), T('"Both moods" adds the other leg, as classic "all states"'), [lA.map((x) => x[0]), lC.map((x) => x[0])]);
    const rules = await C.$$eval('[data-el=HC-EXIT] figure.hc-ruler', (e) => e.map((f) => [f.dataset.leg, [...f.querySelectorAll('[data-rule]')].map((r) => r.dataset.rule)]));
    check(rules.every(([, r]) => r.includes('stop') && r.includes('trail') && r.includes('time') && (r.includes('first') || r.includes('be'))), T('each scale names hard stop, sell into strength or stop to buy, trailing stop, time stop'), rules);
    await A.locator('[data-el=H2-EXIT] .h2-all').click(); await C.locator('[data-el=HC-EXIT] .dc-seg button', { hasText: 'This state' }).click();

    // ---- drawers
    const sA = await A.locator('[data-el=H2-DRAWERS] summary').allInnerTexts(), sC = await C.locator('[data-el=HC-MORE] summary').allInnerTexts();
    check(sA.length === 2 && J(sA) === J(sC), T('both drawers carried over in the last card'), [sA, sC]);
    check(sq(await txt(C, '[data-el=HC-MORE] .t2-explain')) === sq(await txt(A, '.t2-explain[data-explains=holdings]')), T('explainer line = classic'));
    await C.locator('[data-el=HC-MORE] summary', { hasText: 'Read all values' }).click(); await C.waitForTimeout(300);
    check(await C.locator('[data-el=H2-ALL] [data-values]').count() === pf.positions.length && /F&O ban/.test(await txt(C, '[data-el=H2-ALL]')), T('Read all values: one entry per holding and the F&O ban line'));
    await C.locator('[data-el=HC-MORE] summary', { hasText: 'Read all values' }).click();
    await C.locator('[data-el=HC-MORE] summary', { hasText: 'How to add holdings' }).click(); await C.waitForTimeout(200);
    check((await txt(C, '[data-el=H2-HOW]')).includes(pf.summary.message.slice(0, 40)), T('How to add holdings keeps summary.message'));
    await C.locator('[data-el=HC-MORE] summary', { hasText: 'How to add holdings' }).click();

    // ---- page rules
    const R = await open('clean', state);
    const cards = state === 'empty' ? ['HC-TILES', 'HC-OPENC', 'HC-ROOMC', 'HC-EXITC', 'HC-WATCHC', 'HC-MORE'] : ['HC-TILES', 'HC-OPENC', 'HC-ROOMC', 'HC-EXITC', 'HC-MORE'];
    for (const el of cards) check(await R.locator('[data-el=' + el + ']').count() === 1, T('card ' + el + ' present'));
    check(await R.locator('[data-el=HC-TILES] .dc-tile').count() === 6, T('six tiles'));
    const titles = await R.$$eval('main[data-el=HC] .dc-card > header h2', (e) => e.map((x) => x.textContent));
    check(titles.slice(0, -1).every((t) => /^\d · /.test(t) && t.length > 24 && !/\?$/.test(t)), T('card titles state the answer in words (no bare questions)'), titles);
    check(await R.$$eval('[data-el=HC-MORE] details', (e) => e.filter((d) => d.open).length) === 0, T('drawers closed at load'));
    const old = await R.$$eval('main[data-el=HC] *', (e) => e.filter((x) => !x.closest('[data-el=HC-MORE]') && /(^|\s)(h2-|hd2-|ho-|t2-|sr-|dkw)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
    check(old.length === 0, T('no classic class (h2-, hd2-, ho-, t2-, sr-, dkw) outside the explain card'), old.slice(0, 5));
    const style = await R.evaluate(() => {
      const out = { black: [], hatch: 0, mono: [], glyph: false };
      for (const x of document.querySelectorAll('main[data-el=HC] *')) {
        if (x.closest('[data-el=HC-MORE]')) continue; const cs = getComputedStyle(x), r = x.getBoundingClientRect();
        if (/rgb\(0, 0, 0\)|rgb\(18, 1[78], 1[67]\)|rgb\(20, 20, 19\)/.test(cs.backgroundColor) && r.width > 30 && r.height > 30 && !x.closest('.dc-seg')) out.black.push(x.getAttribute('class'));
        if (/hatch/.test(x.getAttribute('class') || '') || x.tagName.toLowerCase() === 'pattern' || /repeating-linear-gradient/.test(cs.backgroundImage)) out.hatch++;
        if (/mono/i.test(cs.fontFamily) && [...x.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) out.mono.push(x.tagName + '.' + (x.getAttribute('class') || ''));
      }
      const face = document.querySelector('main[data-el=HC]').innerText.replace(document.querySelector('[data-el=HC-MORE]').innerText, '');
      out.glyph = /◆|■■|●●|xxx|ooo|✕✕|××/i.test(face.replace(/[A-Za-z]{4,}/g, (w) => (/^(x+|o+)$/i.test(w) ? w : '')));
      return out;
    });
    check(style.black.length === 0 && style.hatch === 0 && style.mono.length === 0 && !style.glyph, T('no old drawing style outside the explain card (black blocks, hatch, mono text, glyph rows)'), style);
    const face = await R.evaluate(() => {
      const main = document.querySelector('main[data-el=HC]'), out = [];
      const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
      for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title') || el.closest('[data-el=HC-MORE]')) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
        const box = el.closest('p, li, .dc-tile, .hc-lrow, .hc-sqrow, .hc-nums > span, .hc-way, .dc-card-h, .hc-aft > span, h3, svg:not(.hc-n), .dc-watch');
        out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : s }); }
      return out;
    });
    check(face.every((x) => x.fs >= 12), T('every word on the face is 12 px or larger'), face.filter((x) => x.fs < 12).slice(0, 5));
    const banned = face.filter((x) => /too few|UNTESTED|PROVEN|PROMISING|R-multiple|dip-buy|n too small|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|_[a-z]+_|\b(r_now|mfe_r|pnl_rs|qty_action|trading_stop|catastrophic|exit_policy|router_state|limit_pct|open_risk_pct|heat_limit_pct|ADR_STRETCH|EXT5|BASE_EXT|R81|R55|poly_default)\b|\.json\b/.test(x.s));
    check(banned.length === 0, T('no banned words, R shorthand, codes or field names on the face'), banned.slice(0, 5));
    const WIN = /session|day|today|tonight|week|month/i;
    const noWin = face.filter((x) => /%|\bof 100\b|\bin 100\b/.test(x.s) && !WIN.test(x.ctx));
    check(noWin.length === 0, T('every percentage or "N of 100" has its time window in words nearby'), noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 120)]));
    const coh = await R.evaluate(coherenceChecks, 'holdings');
    check(['windowless', 'rankBasis', 'explainers', 'glyphMeanings', 'minN', 'weakReasons'].every((k) => coh[k].count === 0), T('coherence gates (check_screen): every number with a % carries a window word in the same text, rank basis, explainers'), Object.fromEntries(Object.entries(coh).map(([k, v]) => [k, v.items.slice(0, 3)])));
    const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
    const dup = [...counts].filter(([, n]) => n > 1);
    check(dup.length === 0, T('repeated text of 12+ characters carries data-share="label"'), dup.slice(0, 5));
    const tones = await R.evaluate(() => { const cs = getComputedStyle(document.querySelector('.dc-root')); const lt = document.querySelector('[data-el=HC-LIMITS] .hc-lrow:not(.is-close) .hc-lt'), cl = document.querySelector('[data-el=HC-LIMITS] .hc-lrow.is-close .hc-lt i');
      return { teal: cs.getPropertyValue('--dc-teal').trim(), tealSoft: cs.getPropertyValue('--dc-teal-soft').trim(), amber: cs.getPropertyValue('--dc-amber').trim(), room: lt ? getComputedStyle(lt).backgroundColor : null, close: cl ? getComputedStyle(cl).backgroundColor : null }; });
    const hex = (h) => { const m = /^#(..)(..)(..)$/.exec(h); return m ? `rgb(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)})` : h; };
    check(tones.room === hex(tones.tealSoft) && (state === 'empty' ? tones.close === null : tones.close === hex(tones.amber)), T('colour roles: room left teal, close to a cap amber'), tones);
    const nonBtn = await R.$$eval('main[data-el=HC] .tn-sym', (e) => e.filter((x) => x.tagName !== 'BUTTON').length);
    check(nonBtn === 0, T('every stock symbol on the face is a button'));
    if (OUT) await R.screenshot({ path: path.join(OUT, `${state}_1600.png`), fullPage: true });
    if (state === 'empty') { await R.locator('[data-el=HC-WATCH] .dc-watch').first().click(); await R.waitForTimeout(500); check(await R.getByRole('dialog').first().isVisible(), T('a watch card opens the stock overlay (as the classic watch strip)')); await R.keyboard.press('Escape'); }
    const N = await open('clean', state, 390); const ov = await N.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
    check(ov[0] <= ov[1], T('no horizontal overflow at 390'), ov);
    const f390 = await N.$$eval('main[data-el=HC] text, main[data-el=HC] span, main[data-el=HC] b, main[data-el=HC] em, main[data-el=HC] button', (e) => e.filter((x) => !x.closest('[data-el=HC-MORE]') && x.textContent.trim() && x.getClientRects().length && parseFloat(getComputedStyle(x).fontSize) * (x.ownerSVGElement ? (x.ownerSVGElement.getBoundingClientRect().width / (x.ownerSVGElement.viewBox.baseVal.width || x.ownerSVGElement.getBoundingClientRect().width)) : 1) < 11.9).map((x) => x.textContent).slice(0, 5));
    check(f390.length === 0, T('no text drawn under 12 px at 390 (svg scaling included)'), f390);
    const clip = await N.evaluate(() => { const bad = []; for (const s of document.querySelectorAll('main[data-el=HC] .hc-scale svg, main[data-el=HC] .hc-chart svg')) { const sb = s.getBoundingClientRect(); const ts = [...s.querySelectorAll('text')].map((t) => ({ s: t.textContent, r: t.getBoundingClientRect() }));
      for (const t of ts) if (t.r.left < sb.left - 0.5 || t.r.right > sb.right + 0.5) bad.push(['clipped', t.s]);
      for (let i = 0; i < ts.length; i++) for (let j = i + 1; j < ts.length; j++) { const a = ts[i].r, c = ts[j].r; if (a.left < c.right - 0.5 && c.left < a.right - 0.5 && a.top < c.bottom - 0.5 && c.top < a.bottom - 0.5) bad.push(['overlap', ts[i].s, ts[j].s]); } } return bad; });
    check(clip.length === 0, T('chart labels never overlap or clip at 390'), clip.slice(0, 5));
    if (OUT) await N.screenshot({ path: path.join(OUT, `${state}_390.png`), fullPage: true });
    for (const pg of [A, C, R, N]) await pg.close();
  }
  // ---- a third state: the day cap reached (risk_limits.py would write LOCKED); only card 2's title and its link to the bars are checked
  {
    const lk = { ...fx, limits: { ...fx.limits, state: 'LOCKED', reason: 'Daily loss limit hit (FIXTURE).', pnl: { ...fx.limits.pnl, day: { ...fx.limits.pnl.day, pct: -4.6, hit: true } } } };
    const p = await b.newPage({ viewport: { width: 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(`clean/locked: ${e}`));
    await p.route('**/data/positions_copilot.json*', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(lk) }));
    await p.goto(`${BASE}/?desk=clean#holdings`, { waitUntil: 'load' }); await p.waitForSelector('[data-el=HC-LIMITS] .hc-lrow', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=HC-LIMITS] .hc-lrow'), String(e).slice(0, 160))); await p.waitForTimeout(800);
    const t = sq(await p.locator('[data-el=HC-ROOMC] h2').innerText()), dayRow = await p.$eval('[data-el=HC-LIMITS] .hc-lrow[data-key=day]', (x) => [x.dataset.hit, x.classList.contains('is-close')]);
    check(J(dayRow) === J(['1', true]) && t === '2 · Loss cap reached: today’s loss is -4.6% of the -4% cap, no new entries until the next session’s open', 'locked: card 2 title says the day cap is reached and when entries open again (risk_limits.py LOCK RESET)', [t, dayRow]);
    check(sq(await p.locator('[data-el=HC-ROOMWORD]').innerText()) === 'Copilot’s account state tonight: Account locked: Daily loss limit hit (FIXTURE).', 'locked: classic room word kept on the card');
    await p.close();
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
