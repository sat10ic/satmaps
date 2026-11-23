// PAPER ACCOUNTS (17 Nov 2026; +4 accounts 18 Nov): every number drawn equals paper_portfolio_leaders.json, paper_portfolio_dip.json and paper_portfolio_core.json.
//  1. PROOF > Forward paper draws every portfolio of both files once, in file order; value, return, closed and open counts = counters;
//  2. each order drawn = the file's tonight.orders (symbol, shares, estimated entry, exit price, rupees at risk, value); "No buy" with the file's reason when there are none;
//  3. the line picture: point count and end values = the equity rows (an empty-state line when under two points);
//  4. the result bars: finished / winning / open counts and best / worst = the trade rows;
//  5. the two meters = weeks and finished trades against the counts in the status label;
//  6. Tonight's read draws the compact card (orders, value, line; no bars or meters); the paper note is printed once on each page;
//  7. one file missing: the other accounts still draw and one plain line names the missing file; both missing: one plain line; no page error;
//  8. 390 px: no sideways scroll; dark theme renders; first-screen words of the card within the budget;
//  9. the monthly strongest-15 account (paper_portfolio_momentum.json) is drawn once above the grid: value and status = counters; the three past figures and the
//     16 year bars (height sign, value, the holding-every-stock tick) = its history block; the month-end rows = tonight.rows (rank, strength, action, shares, value),
//     all of them on the paper page, the first six plus a "more" line on Tonight's read; the foot line follows month_end_tonight_likely; missing file = one plain line;
// 10. the softer versions strip (paper_portfolio_momentum_soft.json): three rows, past worst fall and yearly return = _meta.history, bar lengths to one scale, the
//     "1 of 10" sentence = the file; once started each row prints its value (a made-up started pair of files, served to this browser only, checks that state).
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 [UX_OUT=<dir>] node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_accounts_clean.cjs
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300', OUT = process.env.UX_OUT || '';
const D = (f) => { try { return JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', f), 'utf8')); } catch { return null; } };
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const inr = (v) => `${v < 0 ? '−' : ''}₹${Math.abs(Math.round(v)).toLocaleString('en-IN')}`;

const read = (root) => [...document.querySelectorAll(`[data-el=${root}] [data-el=PA-ACCOUNT]`)].map((a) => ({
  id: a.dataset.id, equity: Number(a.dataset.equity), ret: Number(a.dataset.return), closed: Number(a.dataset.closed), open: Number(a.dataset.open), status: a.dataset.status,
  value: a.querySelector('[data-el=PA-VALUE]').textContent, vs: a.querySelector('[data-el=PA-VS]').textContent,
  lines: (() => { const l = a.querySelector('[data-el=PA-LINES]'); return { points: Number(l.dataset.points), end: l.dataset.end === undefined ? null : Number(l.dataset.end), hold: l.dataset.hold === undefined ? null : Number(l.dataset.hold), svg: l.tagName.toLowerCase() === 'svg', paths: l.querySelectorAll('path').length }; })(),
  orders: [...a.querySelectorAll('[data-el=PA-ORDER]')].map((o) => ({ sym: o.dataset.sym, shares: Number(o.dataset.shares), entry: Number(o.dataset.entry), exit: Number(o.dataset.exit), risk: Number(o.dataset.risk), value: Number(o.dataset.value), text: o.textContent })),
  none: a.querySelector('[data-el=PA-NONE]')?.textContent ?? null, evening: a.querySelector('[data-el=PA-ORDERS]').dataset.evening,
  tape: (() => { const t = a.querySelector('[data-el=PA-TAPE]'); return t ? { closed: Number(t.dataset.closed), wins: Number(t.dataset.wins ?? 0), open: Number(t.dataset.open ?? 0), best: Number(t.dataset.best ?? 0), worst: Number(t.dataset.worst ?? 0), bars: t.querySelectorAll('rect').length, win: t.querySelectorAll('rect.is-win').length, loss: t.querySelectorAll('rect.is-loss').length, hollow: t.querySelectorAll('rect.is-open').length } : null; })(),
  meters: [...a.querySelectorAll('.pa-meter em')].map((e) => e.textContent), hasMeters: !!a.querySelector('[data-el=PA-METERS]'),
}));

const readMom = (root) => { const a = document.querySelector(`[data-el=${root}] [data-el=PA-MOM]`); if (!a) return null; const k = a.cloneNode(true); k.querySelectorAll('svg, ol, title, [data-el=PM-MORE]').forEach((t) => t.remove());   /* words: pictures, row lists and the list of stock names are not prose */
  return { n: document.querySelectorAll(`[data-el=${root}] [data-el=PA-MOM]`).length, id: a.dataset.id, equity: Number(a.dataset.equity), status: a.dataset.status, started: a.dataset.started, value: a.querySelector('[data-el=PA-VALUE]').textContent, vs: a.querySelector('[data-el=PA-VS]').textContent,
    lines: !!a.querySelector('[data-el=PA-LINES]'), before: !!(a.compareDocumentPosition(document.querySelector(`[data-el=${root}] .pa-grid`)) & Node.DOCUMENT_POSITION_FOLLOWING),
    stats: Object.fromEntries([...a.querySelectorAll('[data-el=PM-STAT]')].map((e) => [e.dataset.k, [Number(e.dataset.v), e.textContent]])),
    years: [...a.querySelectorAll('[data-el=PM-YEAR]')].map((g) => ({ y: g.dataset.year, v: Number(g.dataset.v), b: Number(g.dataset.b), up: !!g.querySelector('rect.is-up'), dn: !!g.querySelector('rect.is-dn'), h: Number(g.querySelector('rect').getAttribute('height')), tick: g.querySelectorAll('line.pm-bench').length, lab: g.querySelector('text.pm-yv').textContent })),
    rows: [...a.querySelectorAll('[data-el=PM-ROW]')].map((r) => ({ sym: r.dataset.sym, rank: r.dataset.rank, strength: r.dataset.strength, action: r.dataset.action, shares: r.dataset.shares, value: r.dataset.value, text: r.textContent, bar: parseFloat(r.querySelector('.pm-bar i').style.width) })),
    n_rows: Number(a.querySelector('[data-el=PM-ROWS]').dataset.n), evening: a.querySelector('[data-el=PM-ROWS]').dataset.evening, more: a.querySelector('[data-el=PM-MORE]')?.textContent ?? null, foot: a.querySelector('[data-el=PM-FOOT]').textContent,
    soft: (() => { const q = a.querySelector('[data-el=PM-SOFT]'); return q ? { started: q.dataset.started, foot: q.querySelector('[data-el=PM-SOFT-FOOT]').textContent,
      rows: [...q.querySelectorAll('[data-el=PM-SOFT-ROW]')].map((r) => ({ id: r.dataset.id, fall: Number(r.dataset.fall), year: Number(r.dataset.year), value: r.dataset.value, share: r.dataset.share, bar: parseFloat(r.querySelector('.pm-soft-bar i').style.width), text: r.textContent, now: r.querySelector('[data-el=PM-SOFT-NOW]')?.textContent ?? null })) } : null; })(),
    tax: (() => { const t = a.querySelector('[data-el=PM-TAX]'); return t ? [Number(t.dataset.v), Number(t.dataset.bench), t.textContent, t.getAttribute('title'), t.querySelector('.pm-more')?.getAttribute('aria-label') ?? null, !!(t.compareDocumentPosition(a.querySelector('[data-el=PM-YEARS]')) & Node.DOCUMENT_POSITION_FOLLOWING), !!(a.querySelector('.pm-stats').compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING)] : null; })(),
    words: k.textContent.trim().split(/\s+/).length }; };
const sgn = (v, d = 1) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}`;
const s_ = (v) => (v === null || v === undefined ? '' : String(v));

(async () => {
  const TX = D('slow_rule_after_tax.json'), F3 = (() => { try { return JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'design', 'data', 'edge_hunt_f3_isin_tax.json'), 'utf8')); } catch { return null; } })();
  { const src = TX?._meta?.sources || {}, ks = Object.keys(src), at = (o, p) => p.reduce((x, k) => (x == null ? x : x[k]), o);
    check(!!F3 && ks.length >= 16 && ks.every((k) => JSON.stringify(TX[k]) === JSON.stringify(at(F3, src[k].path))) && TX.yearly_after_tax_pct === F3.rule.DELIST_HAIR_50.ITEMISED.post_tax.yearly_return_pct && TX.every_stock_yearly_after_tax_pct === F3.benchmark.DELIST_HAIR_50.ITEMISED.post_tax.yearly_return_pct,
      `9. slow_rule_after_tax.json: its ${ks.length} values equal edge hunt F3's file at their recorded paths (primary arm, after tax)`, ks.filter((k) => JSON.stringify(TX[k]) !== JSON.stringify(at(F3, src[k].path)))); }
  const mdoc = D('paper_portfolio_momentum.json'), mom = mdoc?.portfolios?.find((x) => x.id === 'MOMENTUM_15'), sdoc = D('paper_portfolio_momentum_soft.json');
  check(!!sdoc && sdoc._meta.paper_only === true && sdoc.portfolios.length === 2, '10. softer-versions file on disk, paper only, two accounts', sdoc?._meta?.session);
  check(!!mom && mdoc._meta.paper_only === true, '9. momentum file on disk, paper only', mdoc?._meta);
  const momChecks = (g, where, compact) => {
    if (!g || !mom) { check(false, `9. ${where}: momentum account drawn`, g); return; }
    const c = mom.counters, h = mom.history, t = mom.tonight, started = mom.equity.length > 0;
    check(g.n === 1 && g.before && g.id === 'MOMENTUM_15', `9. ${where}: drawn once, above the grid`, [g.n, g.before]);
    check(g.equity === c.end_equity_rs && g.value === inr(c.end_equity_rs) && g.status === mom.status && g.started === (started ? '1' : '0') && g.lines === started && (started || /not started: first buys at the open after \w+’s last session/.test(g.vs)), `9. ${where}: value, status and the not-started line = the file`, [g.value, g.vs, g.status]);
    check(g.stats.year[0] === h.yearly_return_pct && g.stats.year[1].includes(`${sgn(h.yearly_return_pct)}%`) && g.stats.year[1].includes(`${sgn(h.every_liquid_stock_yearly_pct)}%`) && g.stats.fall[0] === h.worst_fall_pct && g.stats.fall[1].includes(`${sgn(h.worst_fall_pct)}%`) &&
      g.stats.losing[0] === h.losing_years && g.stats.losing[1].includes(`${h.losing_years} of ${h.years}`), `9. ${where}: the three past figures = history`, g.stats);
    const ys = Object.keys(h.by_year_pct).sort();
    check(g.years.length === ys.length && g.years.every((y, i) => y.y === ys[i] && y.v === h.by_year_pct[ys[i]] && y.b === h.every_liquid_stock_by_year_pct[ys[i]] && y.up === (y.v >= 0) && y.dn === (y.v < 0) && y.tick === 1 && y.lab === `${y.v < 0 ? '−' : ''}${Math.abs(y.v).toFixed(0)}`), `9. ${where}: one bar per year, value, direction and the holding tick = history`, g.years.slice(0, 3));
    const hs = g.years.map((y) => y.h / Math.abs(y.v)).filter(Number.isFinite); check(Math.max(...hs) / Math.min(...hs) < 1.02 && g.years.filter((y) => y.dn).length === h.losing_years, `9. ${where}: bar heights are to one scale; amber bars = losing years`, [Math.min(...hs), Math.max(...hs)]);
    const er = compact ? t.rows.slice(0, 6) : t.rows, max = Math.max(1, ...t.rows.map((r) => r.strength_pct ?? 0));
    check(g.n_rows === t.rows.length && g.rows.length === er.length && g.rows.every((r, i) => r.sym === er[i].sym && r.rank === s_(er[i].rank) && r.strength === s_(er[i].strength_pct) && r.action === er[i].action && r.shares === s_(er[i].shares) && r.value === s_(er[i].value_rs)), `9. ${where}: month-end rows = tonight.rows`, [g.rows.map((r) => r.sym), er.map((r) => r.sym)]);
    check(g.rows.every((r, i) => (er[i].action === 'buy' ? r.text.includes(`buy ${er[i].shares} · ${inr(er[i].value_rs)}`) : er[i].action === 'hold' ? r.text.includes(`keep · ${inr(er[i].value_rs)}`) : r.text.includes('sell: left the top 30')) && Math.abs(r.bar - Math.max(2, 100 * Math.max(0, er[i].strength_pct ?? 0) / max)) < 0.01), `9. ${where}: row text and bar length = the row`, g.rows.slice(0, 2));
    check(compact && t.rows.length > 6 ? (g.more || '').startsWith(`and ${t.rows.length - 6} more: `) && t.rows.slice(6).every((r) => g.more.includes(r.sym)) : g.more === null, `9. ${where}: the "more" line names the rows not drawn`, g.more);
    check(g.evening === t.signal_evening && (t.month_end_tonight_likely ? /these are its trades at the next open/.test(g.foot) : /A preview, not an order/.test(g.foot)), `9. ${where}: the foot line follows the month-end hint`, g.foot);
    check(g.words <= 180, `9. ${where}: words outside the pictures within the 180-word budget of one face`, g.words);
    /* 23 Nov: the after-tax line (slow_rule_after_tax.json, copied from edge hunt F3), between the past figures and the year bars */
    check(!!TX && !!g.tax && g.tax[0] === TX.yearly_after_tax_pct && g.tax[1] === TX.every_stock_yearly_after_tax_pct && g.tax[2] === `${sgn(TX.yearly_after_tax_pct)}%a year after Indian tax and costs · holding every stock ${sgn(TX.every_stock_yearly_after_tax_pct)}% ⓘ`
      && g.tax[3] === TX.more && g.tax[4] === TX.more && g.tax[5] && g.tax[6], `9. ${where}: after-tax line = slow_rule_after_tax.json (${TX ? sgn(TX.yearly_after_tax_pct) : '?'}% against ${TX ? sgn(TX.every_stock_yearly_after_tax_pct) : '?'}%), caution behind the hover, under the past figures`, g.tax);
    softChecks(g, where, mom, sdoc);
  };
  const softChecks = (g, where, m, sd) => {
    if (!sd) { check(g.soft === null, `10. ${where}: no softer strip without its file`); return; }
    const h = sd._meta.history, K = [['MOMENTUM_15', 'momentum_15'], ['MOMENTUM_15_BRAKE', 'brake'], ['MOMENTUM_15_CASH70', 'cash70']], deep = Math.max(...K.map(([, k]) => Math.abs(h[k].worst_fall_pct))), started = m.equity.length > 0;
    check(g.soft && g.soft.rows.length === 3 && g.soft.rows.every((r, i) => r.id === K[i][0] && r.fall === h[K[i][1]].worst_fall_pct && r.year === h[K[i][1]].yearly_return_pct && r.text.includes(`${sgn(r.fall)}%`) && r.text.includes(`${sgn(r.year)}% a year`) &&
      Math.abs(r.bar - 100 * Math.abs(r.fall) / deep) < 0.01), `10. ${where}: three rows, past fall and yearly return = history, bars to one scale`, g.soft);
    check(g.soft && g.soft.foot.includes(`Only ${h.brake_nearby_settings_useful} of ${h.brake_nearby_settings} brake settings passed`) && /not shown to beat the steady 70\/30/.test(g.soft.foot), `10. ${where}: the narrow-pass sentence = the file`, g.soft?.foot);
    const val = (id) => (id === 'MOMENTUM_15' ? m.counters.end_equity_rs : sd.portfolios.find((x) => x.id === id).counters.end_equity_rs);
    check(g.soft && g.soft.started === (started ? '1' : '0') && g.soft.rows.every((r) => (started ? r.now && r.now.includes(inr(val(r.id))) && Number(r.value) === val(r.id) : r.now === null && r.value === '')), `10. ${where}: forward values printed only once started, = counters`, g.soft?.rows.map((r) => r.now));
  };
  const docs = [D('paper_portfolio_leaders.json'), D('paper_portfolio_dip.json'), D('paper_portfolio_core.json')];
  const exp = docs.flatMap((d) => d?.portfolios || []);
  check(docs.every(Boolean) && exp.length === 8, 'three files on disk, eight portfolios', exp.map((p) => p.id));
  const b = await chromium.launch(); const errs = [];
  const open = async (hash, w = 1600, route) => {
    const p = await b.newPage({ viewport: { width: w, height: 1000 } }); p.on('pageerror', (e) => errs.push(hash + ': ' + String(e)));
    if (route) await p.route(route[0], route[1]);
    await p.goto(BASE + '/?desk=clean#' + hash, { waitUntil: 'load' }); await p.reload({ waitUntil: 'load' });
    await p.waitForSelector('[data-el=PP-PA], [data-el=RD-PA]', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(1200); return p; };

  // ---- PROOF > Forward paper (full cards)
  const p = await open('paper'); const got = await p.evaluate(read, 'PP-PA');
  check(JSON.stringify(got.map((g) => g.id)) === JSON.stringify(exp.map((e) => e.id)), '1. every portfolio drawn once, in file order', got.map((g) => g.id));
  for (const e of exp) {
    const g = got.find((x) => x.id === e.id); if (!g) { check(false, `${e.id} drawn`); continue; }
    const c = e.counters, eq = c.end_equity_rs ?? 150000;
    check(g.equity === eq && g.value === inr(eq) && g.ret === c.return_pct && g.closed === c.closed_trades && g.open === c.open_positions && g.status === e.status, `1. ${e.id}: value, return, counts, status = counters`, [g.value, g.ret, g.closed, g.open, c]);
    const started = e.equity.length > 0, hv = c.hold_every_seasoned_stock_pct;
    check(!started ? /starts at ₹1,50,000/.test(g.vs) : hv == null ? true : g.vs.includes(`${Math.abs(c.return_pct - hv).toFixed(1)} points ${c.return_pct - hv >= 0 ? 'ahead of' : 'behind'}`), `1. ${e.id}: the comparison with holding every stock`, g.vs);
    const eo = e.tonight.orders || [];
    check(g.orders.length === eo.length && g.orders.every((o, i) => o.sym === eo[i].sym && o.shares === eo[i].shares && o.entry === eo[i].estimated_entry && o.exit === eo[i].exit_price && o.risk === eo[i].risk_rs && o.value === eo[i].value_rs), `2. ${e.id}: orders = tonight.orders`, [g.orders.map((o) => o.sym), eo.map((o) => o.sym)]);
    check(g.orders.every((o, i) => o.text.includes(`${eo[i].shares} shares`) && o.text.includes(inr(eo[i].risk_rs)) && o.text.includes(inr(eo[i].value_rs))), `2. ${e.id}: order text carries shares, value and rupees at risk`, g.orders.map((o) => o.text));
    check(eo.length ? g.none === null : (g.none || '').includes(e.tonight.none_because || 'nothing qualifies'), `2. ${e.id}: "No buy" with the file's reason when there is no order`, g.none);
    check(g.evening === (e.tonight.signal_evening || ''), `2. ${e.id}: the plan's evening`, g.evening);
    const n = e.equity.length;
    check(g.lines.points === n && (n < 2 ? !g.lines.svg : g.lines.svg && g.lines.paths === 2 && g.lines.end === e.equity[n - 1][1] && g.lines.hold === (e.equity[n - 1][2] ?? 150000)), `3. ${e.id}: line picture = equity rows`, g.lines);
    const cl = e.trades.filter((t) => t.status === 'closed'), op = e.trades.filter((t) => t.status === 'open'), wins = cl.filter((t) => t.result_rs > 0).length;
    const best = cl.reduce((m, t) => Math.max(m, t.result_rs), 0), worst = cl.reduce((m, t) => Math.min(m, t.result_rs), 0);
    check(g.tape && g.tape.closed === cl.length && (cl.length + op.length === 0 || (g.tape.wins === wins && g.tape.open === op.length && g.tape.best === best && g.tape.worst === worst && g.tape.hollow === op.length &&
      g.tape.bars === Math.min(160, cl.length) + op.length && (cl.length > 160 || (g.tape.win === wins && g.tape.loss === cl.length - wins)))), `4. ${e.id}: result bars = trade rows`, g.tape);
    const need = /(\d+) weeks and (\d+) closed/.exec(e.status);
    check(need ? g.hasMeters && g.meters[0] === `${c.weeks_run} of ${need[1]}` && g.meters[1] === `${c.closed_trades} of ${need[2]}` : !g.hasMeters, `5. ${e.id}: meters = weeks and finished trades against the status label`, [g.meters, e.status]);
  }
  momChecks(await p.evaluate(readMom, 'PP-PA'), 'forward paper', false);
  check((await p.evaluate(() => document.querySelectorAll('[data-el=PA-NOTE]').length)) === 1 && /Paper only: no order is placed/.test(await p.evaluate(() => document.querySelector('[data-el=PA-NOTE]').textContent)), '6. the paper-only note is printed once');
  const words = await p.evaluate(() => { const c = document.querySelector('[data-el=PP-ACCOUNTS]'); const a = c.querySelector('[data-el=PA-ACCOUNT]'); const k = a.cloneNode(true); k.querySelectorAll('title').forEach((t) => t.remove()); return (c.querySelector('header').textContent + ' ' + c.querySelector('[data-el=PA-NOTE]').textContent + ' ' + k.textContent).trim().split(/\s+/).length; });
  check(words <= 180, '8. header + note + one account within 180 words', words);
  if (OUT) { fs.mkdirSync(OUT, { recursive: true }); await p.locator('[data-el=PP-ACCOUNTS]').screenshot({ path: path.join(OUT, 'accounts_1600.png') }); }
  await p.close();

  // ---- Tonight's read (compact)
  const r = await open('read'); const gr = await r.evaluate(read, 'RD-PA');
  check(gr.length === exp.length && gr.every((g) => g.tape === null && !g.hasMeters) && gr.every((g, i) => g.orders.length === (exp[i].tonight.orders || []).length && g.equity === (exp[i].counters.end_equity_rs ?? 150000)), "6. Tonight's read: compact cards with value and orders, no bars or meters", gr.map((g) => [g.id, g.orders.length]));
  momChecks(await r.evaluate(readMom, 'RD-PA'), "tonight's read", true);
  const fold = await r.evaluate(() => ['RD-HEADLINE', 'RD-TODO-SAY'].map((k) => Math.round(document.querySelector(`[data-el=${k}]`)?.getBoundingClientRect().bottom ?? 9999)));
  check(fold.every((y) => y < 1000), "6. Tonight's read keeps its headline and what-to-do sentence above the fold", fold);
  await r.close();

  // ---- missing files
  const m1 = await open('paper', 1600, ['**/data/paper_portfolio_dip.json', (rt) => rt.fulfill({ status: 404, body: '' })]);
  const g1 = await m1.evaluate(() => ({ n: document.querySelectorAll('[data-el=PP-PA] [data-el=PA-ACCOUNT]').length, miss: document.querySelector('[data-el=PP-PA] [data-missing="1"]')?.textContent ?? null }));
  check(g1.n === (docs[0]?.portfolios.length ?? 0) + (docs[2]?.portfolios.length ?? 0) && /paper_portfolio_dip\.json/.test(g1.miss || ''), '7. dip file missing: leader accounts drawn, one line names the file', g1); await m1.close();
  const m3 = await open('paper', 1600, ['**/data/paper_portfolio_momentum.json', (rt) => rt.fulfill({ status: 404, body: '' })]);
  const g3 = await m3.evaluate(() => ({ n: document.querySelectorAll('[data-el=PP-PA] [data-el=PA-ACCOUNT]').length, mom: document.querySelectorAll('[data-el=PA-MOM]').length, miss: document.querySelector('[data-el=PP-PA] [data-missing="1"]')?.textContent ?? null }));
  check(g3.n === exp.length && g3.mom === 0 && /paper_portfolio_momentum\.json/.test(g3.miss || ''), '9. momentum file missing: the eight accounts drawn, one line names the file', g3); await m3.close();
  // a made-up started state, served to this browser only: the lines, the result bars and the softer rows' values must draw from the files
  if (mom && sdoc) {
    const fm = JSON.parse(JSON.stringify(mdoc)), fp = fm.portfolios[0], fs2 = JSON.parse(JSON.stringify(sdoc)), ds = ['2026-12-01', '2026-12-02', '2026-12-03'];
    fp.equity = [[ds[0], 149700, 149800], [ds[1], 151200.5, 150100], [ds[2], 148300.25, 149500]]; fp.status = 'running: first check after 12 monthly changes'; fp.first_signal_evening = '2026-11-30'; fp.first_entry_session = ds[0];
    Object.assign(fp.counters, { end_equity_rs: 148300.25, return_pct: -1.13, hold_every_seasoned_stock_pct: -0.33, max_drawdown_pct: -1.92, closed_trades: 1, open_positions: 1, rebalances_done: 1 });
    fp.trades = [{ sym: 'AAA', signal_date: '2026-11-30', fill_date: ds[0], status: 'closed', exit_date: ds[2], sessions: 3, result_rs: -420.5 }, { sym: 'BBB', signal_date: '2026-11-30', fill_date: ds[0], status: 'open', result_rs_now: 310.25 }];
    fp.tonight.rows = [{ sym: 'CCC', rank: 1, strength_pct: 400.0, action: 'buy', shares: 3, estimated_entry: 3000, value_rs: 9000 }, { sym: 'BBB', rank: 4, strength_pct: 210.5, action: 'hold', shares: null, estimated_entry: null, value_rs: 10310.25 }, { sym: 'DDD', rank: 44, strength_pct: 90.1, action: 'sell', shares: null, estimated_entry: null, value_rs: 9800 }];
    fs2.portfolios.forEach((q, i) => { q.status = 'recording'; q.equity = fp.equity.map((r) => [r[0], r[1] - 100 * (i + 1), r[1]]); Object.assign(q.counters, { end_equity_rs: 148300.25 - 100 * (i + 1), return_pct: -1.2, share_in_rule_now_pct: i === 0 ? 50.2 : 69.9 }); });
    const pg = await b.newPage({ viewport: { width: 1600, height: 1000 } }); pg.on('pageerror', (e) => errs.push('started fixture: ' + String(e)));
    await pg.route('**/data/paper_portfolio_momentum.json*', (rt) => rt.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(fm) }));
    await pg.route('**/data/paper_portfolio_momentum_soft.json*', (rt) => rt.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(fs2) }));
    await pg.goto(BASE + '/?desk=clean#paper', { waitUntil: 'load' }); await pg.reload({ waitUntil: 'load' }); await pg.waitForSelector('[data-el=PA-MOM]', { timeout: 30000 }).catch(() => {}); await pg.waitForTimeout(1200);
    const gs = await pg.evaluate(readMom, 'PP-PA'); const ex = await pg.evaluate(() => { const a = document.querySelector('[data-el=PA-MOM]'); const l = a.querySelector('[data-el=PA-LINES]'), t = a.querySelector('[data-el=PA-TAPE]');
      return { points: Number(l?.dataset.points), end: Number(l?.dataset.end), hold: Number(l?.dataset.hold), closed: Number(t?.dataset.closed), open: Number(t?.dataset.open), status: a.querySelector('[data-el=PA-STATUS]')?.textContent, dd: a.querySelector('[data-el=PA-DD]')?.textContent, acts: [...a.querySelectorAll('[data-el=PM-ROW]')].map((r) => [r.dataset.sym, r.dataset.action, r.textContent]) }; });
    check(gs && gs.started === '1' && gs.lines && ex.points === 3 && ex.end === 148300.25 && ex.hold === 149500 && gs.value === inr(148300.25) && /0\.8 points behind holding every stock/.test(gs.vs), '10. started state: value, the two lines and the comparison draw from the file', [gs?.value, gs?.vs, ex]);
    check(ex.closed === 1 && ex.open === 1 && ex.status === fp.status && /Deepest fall so far −1\.9%/.test(ex.dd || ''), '10. started state: result bars, status and deepest fall', ex);
    check(JSON.stringify(ex.acts.map((r) => [r[0], r[1]])) === JSON.stringify([['CCC', 'buy'], ['BBB', 'hold'], ['DDD', 'sell']]) && ex.acts[1][2].includes('keep · ₹10,310') && ex.acts[0][2].includes('buy 3 · ₹9,000') && ex.acts[2][2].includes('sell: left the top 30'), '10. started state: buy, keep and sell rows', ex.acts);
    softChecks(gs, 'started state', fp, fs2);
    check(gs.soft.rows[1].now.includes('50% in') && !gs.soft.rows[2].now.includes('% in'), '10. started state: the brake row says how much is in the rule', gs.soft.rows.map((r) => r.now));
    if (OUT) await pg.locator('[data-el=PA-MOM]').screenshot({ path: path.join(OUT, 'accounts_momentum_started_fixture.png') });
    await pg.close();
  }
  const m2 = await open('paper', 1600, ['**/data/paper_portfolio_*.json', (rt) => rt.fulfill({ status: 404, body: '' })]);
  const g2 = await m2.evaluate(() => ({ n: document.querySelectorAll('[data-el=PA-ACCOUNT]').length, miss: document.querySelector('[data-el=PP-PA][data-missing="1"]')?.textContent ?? null, strip: !!document.querySelector('[data-el=PP-PAPER]') }));
  check(g2.n === 0 && /not built yet/.test(g2.miss || '') && g2.strip, '7. both files missing: one plain line, the lanes strip still drawn', g2); await m2.close();

  // ---- 390 and dark
  const s = await open('paper', 390); const sc = await s.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth, document.querySelectorAll('[data-el=PA-ACCOUNT]').length]);
  check(sc[0] <= sc[1] + 1 && sc[2] === exp.length, '8. 390 px: no sideways scroll, every account drawn', sc);
  const clip = await s.evaluate(() => [...document.querySelectorAll('.pa-l-lab, .pa-o-top, .pa-meter, .pa-tape-say')].filter((e) => e.scrollWidth > e.clientWidth + 1).length);
  check(clip === 0, '8. 390 px: no clipped order, meter or caption text', clip);
  const mclip = await s.evaluate(() => ({ rows: [...document.querySelectorAll('[data-el=PM-ROW]')].filter((e) => e.scrollWidth > e.clientWidth + 1 || [...e.children].some((c) => c.classList.contains('pm-act') && c.scrollWidth > c.clientWidth + 1)).length, n: document.querySelectorAll('[data-el=PM-ROW]').length, one: [...document.querySelectorAll('[data-el=PM-ROW]')].every((e) => e.getBoundingClientRect().height < 34) }));
  check(mclip.rows === 0 && mclip.n === (mom?.tonight.rows.length ?? 0) && mclip.one, '9. 390 px: every month-end row on one line, none clipped', mclip);
  if (OUT) await s.locator('[data-el=PP-ACCOUNTS]').screenshot({ path: path.join(OUT, 'accounts_390.png') });
  await s.close();
  const d = await open('paper', 1600); await d.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark')); await d.waitForTimeout(400);
  const dk = await d.evaluate(() => { const a = document.querySelector('[data-el=PA-ACCOUNT]'); const lum = (c) => { const m = /rgba?\((\d+), (\d+), (\d+)/.exec(c); return m ? (Number(m[1]) + Number(m[2]) + Number(m[3])) / 3 : -1; };
    return a ? [lum(getComputedStyle(a).backgroundColor), lum(getComputedStyle(a.querySelector('[data-el=PA-VALUE]')).color), lum(getComputedStyle(a.querySelector('.pa-o-top b, .pa-none')).color)] : null; });
  check(dk && dk[0] >= 0 && dk[0] < 60 && dk[1] > 180 && dk[2] > 120, '8. dark theme: dark card, light value and order text', dk);
  const mdk = await d.evaluate(() => { const a = document.querySelector('[data-el=PA-MOM]'); const lum = (c) => { const m = /rgba?\((\d+), (\d+), (\d+)/.exec(c); return m ? (Number(m[1]) + Number(m[2]) + Number(m[3])) / 3 : -1; };
    return a ? [lum(getComputedStyle(a).backgroundColor), lum(getComputedStyle(a.querySelector('.pm-sym')).color), lum(getComputedStyle(a.querySelector('.pm-bench')).stroke), lum(getComputedStyle(a.querySelector('.pm-yl')).fill)] : null; });
  check(mdk && mdk[0] >= 0 && mdk[0] < 60 && mdk[1] > 180 && mdk[2] > 180 && mdk[3] > 100, '9. dark theme: dark card, light stock names, holding tick and year labels', mdk);
  if (OUT) await d.locator('[data-el=PP-ACCOUNTS]').screenshot({ path: path.join(OUT, 'accounts_1600_dark.png') });
  await d.close();
  check(errs.length === 0, 'no page error', errs);
  await b.close();
  console.log(`\n${pass} PASS, ${fail} FAIL`); process.exit(fail ? 1 : 0);
})();
