// HOLDINGS v2 verifier (overhaul v2, 9 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_HOLDINGS_2026-11.md section 7.
// Usage: UX_CDP=http://127.0.0.1:9205 UX_BASE=http://127.0.0.1:5205 [UX_ROUND=N] node tools/ux_overhaul/verify_holdings.cjs
// Read-only against the app. Two passes: (1) the real payloads; (2) a CLEARLY SYNTHETIC fixture (symbols FIXTUREA..D) served by request
// interception for /data/positions_copilot.json only. The fixture lives in this script; nothing is written to web/public/data.
// Writes design/screens/overhaul/holdings/v2_interaction_checks.json and, with UX_ROUND, v2_fixture_r<N>_1600.png / _390.png.
const { verifyCoherence } = require('./coherence_verify.cjs');
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/holdings');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5205';
const ROUND = process.env.UX_ROUND || null;
const checks = [];
const check = (ok, message, details) => { checks.push({ pass: !!ok, message, details }); };

/* SYNTHETIC FIXTURE: shapes follow web/tools/copilot.py analyze()/decide(); values are invented for layout only. */
function fixture(real) {
  const pos = (symbol, state, action, qty_action, r_now, mfe_r, cat_r, label, days, close, stop, headline) => ({
    symbol, qty: 100, avg_price: 100, entry_date: '2026-10-28', planned_stop: stop, setup: null, status: 'OK',
    trade: { close, ret_pct: close - 100, r_now, mfe_r, days_held: days },
    levels: { trading_stop: stop, R_per_share: 100 - stop, catastrophic: { level: 100 + cat_r * (100 - stop), r_at_level: cat_r, rule: '2R below your entry' } },
    damage: { label },
    decision: { state, action, qty_action, headline: `FIXTURE: ${headline}`, reasons: [{ rule: 'FIXTURE', text: 'Synthetic fixture row for layout checks.' }],
      exit_policy: { router_state: 'EXPANDING', version: 'poly_default', primary: 'FIXTURE: keep the original stop until +2.5R.', hover: 'FIXTURE hover' },
      hold_through: { catastrophic_stop: 100 + cat_r * (100 - stop), expiry_rule: 'FIXTURE expiry' } },
  });
  const positions = [
    pos('FIXTUREC', 'HOLD', 'NONE', null, 0.8, 1.4, -2, null, 4, 104, 95, 'hold'),
    pos('FIXTUREA', 'EXIT', 'SELL_ALL', 100, -1.3, 0.4, -2, 'DISTRIBUTION', 6, 93.5, 95, 'closed below the stop'),
    pos('FIXTURED', 'HOLD_WATCH', 'NONE', null, 0.2, 0.9, -2, 'MIXED', 2, 101, 95, 'results soon'),
    pos('FIXTUREB', 'TAKE_PROFIT', 'SELL_TRANCHE', 33, 2.6, 2.8, -2, null, 9, 113, 95, 'first sale reached'),
  ];
  return { ...real, status: 'OK', positions, summary: { ...real.summary, n: 4, exitToday: ['FIXTUREA'] },
    limits: { ...real.limits, capacity: { ...real.limits.capacity, open_positions: 4, slots_free: 4, open_risk_pct: 3.1, open_risk_rs: 4650 },
      pnl: { ...real.limits.pnl, day: { ...real.limits.pnl.day, pct: -1.2 }, week: { ...real.limits.pnl.week, pct: -2.5 } } },
    guardrails: { ...real.guardrails, trade_caps: { ...real.guardrails.trade_caps, today: { count: 1, cap: 4 }, week: { count: 5, cap: 12 } } } };
}

function faceWords() {
  const main = document.querySelector('main.h2'); if (!main) return { words: -1 };
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip]')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    n += s.split(/\s+/).filter(x => /[A-Za-z]/.test(x)).length; parts.push(s);
  }
  return { words: n, parts };
}
const visuals = () => [...document.querySelectorAll('section.h2-block')].map(b => ({ block: b.dataset.el, svg: b.querySelectorAll('svg').length, marks: b.querySelectorAll('.h2-sqs i,.h2-hbar,.h2-sdot,.t2-sq').length }));
const killList = () => {
  const main = document.querySelector('main.h2');
  const black = [...main.querySelectorAll('*')].filter(e => { const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return /rgb\((1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9])\)/.test(cs.backgroundColor) && r.width > 200 && r.height > 18; }).length;
  return { black, v1: document.querySelectorAll('.tn-spine,.tn-kicker,.tn-h,.tn-verdict,.tn-next,.dr-call').length, tables: main.querySelectorAll('table,[role=table]').length };
};
const blueOutside = () => [...document.querySelectorAll('main.h2 *')].filter(e => { const c = getComputedStyle(e); return [c.color, c.backgroundColor].some(v => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(v)) && !e.closest('[data-act="1"]'); }).length;

async function common(page, tag) {
  check(await page.locator('[data-el=H2-BAND]').count() === 1, `${tag}: band mounted once`);
  const hs = await page.locator('[data-el=H2-HEAD-SMALL]').innerText(), hl = await page.locator('[data-el=H2-HEAD-LARGE]').innerText();
  const ds = await page.evaluate(async b => (await fetch(b + '/data/decision_strip.json')).json(), BASE);
  const eff = { CHOPPY: 'bumpy', EXPANDING: 'sunny', FLUSH: 'stormy' }[ds.state.effective_state];
  check(/small and mid caps/.test(hs) && hs.includes(eff) && /large caps/.test(hl), `${tag}: two-tier headline, effective state first`, { hs, hl, eff });
  check(await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count() === 120, `${tag}: ribbon 120 sessions at 1600`);
  check(await page.locator('[data-ribbon] .sr-cell').last().evaluate(e => e.classList.contains('is-today')), `${tag}: ribbon last cell outlined (today)`);
  const rh = await page.locator('[data-ribbon] .sr-row').first().evaluate(e => e.getBoundingClientRect().height);
  check(rh >= 38 && rh <= 42, `${tag}: ribbon row is 40 px`, rh);
  const order = await page.locator('section.h2-block').evaluateAll(els => els.map(e => [e.dataset.el, e.querySelector('h2')?.innerText ?? '']));
  check(JSON.stringify(order.map(o => o[0])) === JSON.stringify(['H2-B1', 'H2-B2', 'H2-B3']) && order.every(o => o[1].trim().endsWith('?')), `${tag}: three blocks in order, each a question`, order);
  const lh = await page.locator('[data-el=H2-B1] [data-rank-header]').innerText();
  check(/sorted/.test(lh) && /all states \(no per-mood data yet\)/.test(lh) && /as of/.test(lh), `${tag}: holdings list prints sort basis, window and scope`, lh);
  check(await page.locator('[data-el=H2-LIMITS] rect.h2-ltrack').count() === 4, `${tag}: four loss-limit bars`);
  check(await page.locator('[data-el=H2-HEAT] .h2-hbar').count() === 1, `${tag}: open-risk bar vs cap`);
  const pf = await page.evaluate(async b => (await fetch(b + '/data/positions_copilot.json')).json(), BASE);
  check(await page.locator('[data-el=H2-SLOTS] .h2-sqs i').count() === pf.limits.capacity.max_positions, `${tag}: slot squares = limits.capacity.max_positions`, pf.limits.capacity.max_positions);
  check(await page.locator('[data-el=H2-SLOTS] .h2-sqs i.is-on').count() === pf.limits.capacity.open_positions, `${tag}: filled slots = open_positions`);
  check(await page.locator('[data-el=H2-ENTRIES] .h2-sqs i').count() === pf.guardrails.trade_caps.today.cap + pf.guardrails.trade_caps.week.cap, `${tag}: entry squares = today cap + week cap`);
  const xh = await page.locator('[data-el=H2-EXIT-H]').innerText();
  check(/in this state/.test(xh) && /all states/.test(xh), `${tag}: exit rule says "in this state" with an "all states" click`, xh);
  check(await page.locator('[data-el=H2-EXIT] figure.h2-ruler').count() === 1, `${tag}: one exit ruler in this state`);
  await page.locator('[data-el=H2-EXIT] .h2-all').click();
  const legs = await page.locator('[data-el=H2-EXIT] figure.h2-ruler').evaluateAll(els => els.map(e => e.dataset.leg));
  check(legs.length === 2 && new Set(legs).size === 2, `${tag}: "all states" adds the other leg`, legs);
  await page.locator('[data-el=H2-EXIT] .h2-all').click();
  const sums = await page.locator('[data-el=H2-DRAWERS] summary').allInnerTexts();
  check(JSON.stringify(sums) === JSON.stringify(['How to add holdings', 'Read all values']) && await page.locator('[data-el=H2-DRAWERS] details[open]').count() === 0, `${tag}: two drawers, closed`, sums);
  const k = await page.evaluate(killList); check(k.black === 0 && k.v1 === 0 && k.tables === 0, `${tag}: no black bars, no v1 spine/pills, no tables`, k);
  check(await page.evaluate(blueOutside) === 0, `${tag}: blue only inside [data-act="1"]`);
  const fw = await page.evaluate(faceWords); check(fw.words > 0 && fw.words <= 180, `${tag}: face words <= 180`, fw);
  const vis = await page.evaluate(visuals); check(vis.every(v => v.svg + v.marks > 0), `${tag}: every block carries a visual`, vis);
  const h = await page.evaluate(() => document.documentElement.scrollHeight); check(h <= 1000, `${tag}: fits one 1600x1000 viewport`, h);
  return { words: fw.words, visuals: vis, pf };
}
async function at390(page, tag) {
  await page.setViewportSize({ width: 390, height: 1000 }); await page.waitForTimeout(700);
  check(await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count() === 40, `${tag}: ribbon 40 sessions at 390`);
  const w = await page.evaluate(() => { const m = document.querySelector('main.h2'); return { main: m.scrollWidth, client: m.clientWidth }; });
  check(w.main <= w.client + 1, `${tag}: no horizontal overflow in the body at 390`, w);
  const small = await page.evaluate(() => [...document.querySelectorAll('main.h2 svg text')].filter(t => t.getClientRects().length && t.getBoundingClientRect().height > 0 && t.getBoundingClientRect().height < 11).map(t => t.textContent).slice(0, 8));
  check(small.length === 0, `${tag}: chart labels stay legible at 390 (rendered >= 11 px box)`, small);
}

(async () => {
  const browser = await chromium.connectOverCDP(process.env.UX_CDP || 'http://127.0.0.1:9205');
  const errors = []; let summary = {};
  try {
    // ---------- pass 1: real payloads ----------
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } }); const page = await ctx.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(`${BASE}/#holdings`);
    await page.locator('[data-el=H2-HERO]').waitFor({ timeout: 20000 }); await page.waitForTimeout(1500);
    await verifyCoherence(page, 'holdings', (ok, m, d) => check(ok, 'real: coherence: ' + m, d));
    const real = await common(page, 'real');
    if ((real.pf.positions || []).length === 0) {
      check(/nothing on file/i.test(await page.locator('[data-el=H2-HERO]').innerText()), 'real: empty hero says nothing to sell / nothing on file');
      check(await page.locator('[data-el=H2-GHOST] svg[data-example="1"]').count() === 1 && await page.locator('[data-pos]').count() === 0, 'real: empty state shows the example key track and no invented positions');
      const src = await page.locator('[data-el=H2-ADD] [data-source]').evaluateAll(els => els.map(e => [e.dataset.source, e.innerText.replace(/\s+/g, ' ')]));
      check(src.length === 3 && /missing/.test(src[0][1]) && /off/.test(src[2][1]), 'real: three ways to add holdings, status read from sources.manual / sources.dhan', src);
      check(await page.locator('[data-el=H2-AFTER]').count() === 1, 'real: after-the-open line present');
    }
    await page.locator('[data-el=H2-DRAWERS] summary', { hasText: 'How to add holdings' }).click();
    check((await page.locator('[data-el=H2-HOW]').innerText()).includes(real.pf.summary.message.slice(0, 40)), 'real: drawer keeps summary.message verbatim');
    await page.locator('[data-el=H2-DRAWERS] summary', { hasText: 'How to add holdings' }).click();
    await page.locator('[data-el=H2-DRAWERS] summary', { hasText: 'Read all values' }).click();
    check(/F&O ban/.test(await page.locator('[data-el=H2-ALL]').innerText()), 'real: Read all values keeps the F&O ban line');
    await page.locator('[data-el=H2-ALL] .t2-open').click(); await page.waitForTimeout(800);
    check(/#lab$/.test(page.url()), 'real: drawer link goes to LAB', page.url());
    // LAB › Retired still opens the v1 routine, and its holdings step
    const ret = page.locator('details.lb-retired', { hasText: 'Retired TONIGHT v1 routine' });
    await ret.evaluate(e => { for (let a = e.parentElement; a; a = a.parentElement) if (a.tagName === 'DETAILS' && !a.open) a.open = true; }); // LAB v2 may nest Retired in a drawer
    await page.waitForTimeout(400); await ret.locator(':scope > summary').click(); await page.waitForTimeout(800);
    await ret.locator('.tn-it[data-step=holdings]').click(); await page.waitForTimeout(300);
    check((await ret.locator('.tn-panel').getAttribute('data-step')) === 'holdings' && (await ret.locator('.tn-panel').innerText()).includes('HOLDINGS'), 'real: LAB › Retired TONIGHT v1 routine opens and reaches its holdings step');
    // TONIGHT v2 block 4 link lands here
    await page.goto(`${BASE}/#tonight`); await page.locator('[data-el=T2-B4] .t2-open').waitFor({ timeout: 20000 });
    await page.locator('[data-el=T2-B4] .t2-open').click(); await page.locator('main.h2').waitFor({ timeout: 10000 });
    check(/#holdings$/.test(page.url()) && await page.locator('main.h2').count() === 1, 'real: TONIGHT v2 block 4 "open HOLDINGS" lands on HOLDINGS v2', page.url());
    await page.goto(`${BASE}/#holdings`); await page.locator('[data-el=H2-HERO]').waitFor({ timeout: 20000 }); await page.waitForTimeout(800);
    await at390(page, 'real');
    await ctx.close();
    // ---------- pass 2: SYNTHETIC fixture ----------
    const realPf = real.pf;
    const c2 = await browser.newContext({ viewport: { width: 1600, height: 1000 } }); const p2 = await c2.newPage();
    p2.on('pageerror', e => errors.push(e.message));
    await p2.route('**/data/positions_copilot.json*', r => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(fixture(realPf)) }));
    await p2.goto(`${BASE}/#holdings`); await p2.locator('[data-pos]').first().waitFor({ timeout: 20000 }); await p2.waitForTimeout(1200);
    await common(p2, 'fixture');
    const tiles = await p2.locator('[data-pos]').evaluateAll(els => els.map(e => ({ s: e.dataset.pos, k: e.dataset.kind, track: !!e.querySelector('svg .h2-now') && !!e.querySelector('svg .h2-stop'), copy: !!e.querySelector('.h2-copy'), act: !!e.querySelector('[data-act="1"] .h2-copy') })));
    check(tiles.length === 4 && tiles.every(t => t.track), 'fixture: one tile per position, each with price and stop on its track', tiles);
    const rank = { exit: 0, trim: 1, buy: 2, check: 3, hold: 4 };
    check(tiles.every((t, i) => i === 0 || rank[tiles[i - 1].k] <= rank[t.k]), 'fixture: tiles sorted exit, trim, hold', tiles.map(t => t.k));
    check(tiles.filter(t => t.copy).map(t => t.s).sort().join() === 'FIXTUREA,FIXTUREB', 'fixture: Copy order only on tiles whose decision carries a quantity', tiles);
    check(tiles.filter(t => t.copy).every(t => t.act), 'fixture: Copy order sits inside [data-act="1"] (the one blue)');
    const exitColor = await p2.locator('[data-pos=FIXTUREA] .h2-verdict').evaluate(e => getComputedStyle(e).color);
    check(exitColor === 'rgb(179, 65, 43)', 'fixture: exit verdict is rust', exitColor);
    check(/1 to exit, 1 to trim/.test(await p2.locator('[data-el=H2-HERO]').innerText()), 'fixture: hero sentence counts exit and trim');
    await p2.locator('[data-pos=FIXTUREA] .t2-sym').click();
    check(await p2.getByRole('dialog').isVisible(), 'fixture: a tile name opens the stock overlay');
    await p2.keyboard.press('Escape'); await p2.waitForTimeout(300);
    await p2.locator('[data-el=H2-DRAWERS] summary', { hasText: 'Read all values' }).click();
    check(await p2.locator('[data-el=H2-ALL] [data-values]').count() === 4, 'fixture: Read all values lists every position');
    await p2.locator('[data-el=H2-DRAWERS] summary', { hasText: 'Read all values' }).click();
    if (ROUND) await p2.screenshot({ path: path.join(out, `v2_fixture_r${ROUND}_1600.png`) });
    await at390(p2, 'fixture');
    if (ROUND) await p2.screenshot({ path: path.join(out, `v2_fixture_r${ROUND}_390.png`), fullPage: true });
    await c2.close();
    summary = { realWords: real.words, realVisuals: real.visuals };
    check(errors.length === 0, 'No runtime page errors', errors);
  } catch (e) { checks.push({ pass: false, error: String(e.stack || e) }); }
  fs.writeFileSync(path.join(out, 'v2_interaction_checks.json'), JSON.stringify({ summary, checks }, null, 2));
  for (const c of checks) console.log(`${c.pass ? 'PASS' : 'FAIL'}  ${c.message ?? c.error}${c.pass ? '' : '  ' + JSON.stringify(c.details ?? '').slice(0, 300)}`);
  console.log(`${checks.filter(c => c.pass).length} of ${checks.length} PASS`, JSON.stringify(summary).slice(0, 300));
  process.exit(checks.every(c => c.pass) ? 0 : 1);
})();
