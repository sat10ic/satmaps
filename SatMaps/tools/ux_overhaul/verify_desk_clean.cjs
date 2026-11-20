// DESK, clean look (12 Nov 2026): every number on the face equals its payload field, the interactions work, nothing errors.
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_desk_clean.cjs
const fs = require('fs'), path = require('path');
const { chromium } = (() => { for (const p of [process.env.UX_PW, 'playwright', '/opt/node22/lib/node_modules/playwright', 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright']) { try { if (p) return require(p); } catch { /* next */ } } throw new Error('playwright not found'); })();
const base = process.env.UX_BASE || 'http://127.0.0.1:5300';
const data = (f) => JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', f), 'utf8'));
const rows = []; const check = (ok, name, got) => { rows.push(ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  ${typeof got === 'string' ? got : JSON.stringify(got)}`.slice(0, 300)); };
const fmt = (v) => (v >= 1000 ? String(Math.round(v)) : String(Number(v.toFixed(2)))); // the face's rule: no decimals from 1,000 up
const sg = (v) => `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(2)}`;
(async () => {
  const eb = data('edge_book.json'), cv = data('conviction.json'), ms = data('market_state.json');
  const REG = ['BULL', 'CHOP', 'BEAR'], WORD = { BULL: 'rising', CHOP: 'choppy', BEAR: 'falling' };
  const fams = eb.families.filter((f) => f.family !== 'AVWAP_PP' || f.tonight.with_plan > 0);
  const here = fams.filter((f) => f.tonight_word === 'edge here');
  const browser = await chromium.launch({ headless: true });
  for (const width of [1600, 390]) {
    const ctx = await browser.newContext({ viewport: { width, height: width === 1600 ? 1000 : 844 } });
    const page = await ctx.newPage(); const errors = [];
    page.on('pageerror', (e) => errors.push(String(e.message || e))); page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    await page.goto(`${base}/?desk=clean&deskTab=all#desk`, { waitUntil: 'load' }); await page.waitForSelector('[data-el=DC-WATCHES]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=DC-WATCHES]'), String(e).slice(0, 160))); await page.waitForTimeout(900);
    const t = `${width}`;
    const txt = async (el) => (await page.locator(`[data-el=${el}]`).innerText()).replace(/\s+/g, ' ');
    check((await txt('DC-T-MARKET')).toLowerCase().includes(WORD[eb.regime.label]) && (await txt('DC-T-MARKET')).includes(String(Math.round(eb.regime.breadth_pct))), `${t} tile Market = regime word and breadth`, await txt('DC-T-MARKET'));
    check((await txt('DC-T-TYPES')).includes(`${here.length} of ${fams.length}`), `${t} tile setup types = edge-here count of families`, await txt('DC-T-TYPES'));
    const best = [...here].sort((a, b) => b.by_regime[eb.regime.label].mean_net_r - a.by_regime[eb.regime.label].mean_net_r)[0];
    check(!best || ((await txt('DC-T-BEST')).includes(sg(best.by_regime[eb.regime.label].mean_net_r)) && (await txt('DC-T-BEST')).includes(best.name)), `${t} tile best type = top edge cell`, await txt('DC-T-BEST'));
    check((await txt('DC-T-HIGH')).startsWith(`Names worth watching ${cv.counts.high}`) && (await txt('DC-T-HIGH')).includes(String(cv.counts.considered)), `${t} tile names = conviction counts`, await txt('DC-T-HIGH'));
    check(!cv.focus[0] || ((await txt('DC-T-TOP')).includes(cv.focus[0].s) && (await txt('DC-T-TOP')).includes(String(cv.focus[0].score))), `${t} tile top name = conviction focus[0]`, await txt('DC-T-TOP'));
    for (const r of REG) {
      await page.locator('[data-el=DC-EDGE] .dc-seg button').nth(REG.indexOf(r)).click(); await page.waitForTimeout(150);
      const ui = await page.$$eval('[data-el=DC-EDGE-BARS] .dc-bar[data-family]', (els) => els.map((e) => [e.dataset.family, e.dataset.verdict, e.dataset.mean]));
      const ok = ui.length === fams.length && ui.every(([f, v, m]) => { const c = fams.find((x) => x.family === f).by_regime[r]; const few = !c || c.mean_net_r == null || c.verdict === 'INSUFFICIENT'; return (c?.verdict ?? '') === v && (few ? m === '' : Number(m) === c.mean_net_r); });
      check(ok, `${t} bars, ${WORD[r]} market: one per setup type, verdict and mean = edge_book`, ui.slice(0, 3));
    }
    await page.locator('[data-el=DC-EDGE] .dc-seg button').nth(REG.indexOf(eb.regime.label)).click();
    const other = fams.find((f) => f.family !== (best?.family));
    await page.locator(`[data-el=DC-EDGE-BARS] .dc-bar[data-family="${other.family}"]`).click(); await page.waitForTimeout(150);
    check((await page.locator('[data-el=DC-EDGE-DETAIL]').getAttribute('data-family')) === other.family, `${t} click a bar: detail switches to that setup type`, other.family);
    await page.locator(`[data-el=DC-EDGE-BARS] .dc-bar[data-family="${other.family}"]`).click();
    const marks = await page.$$eval('[data-el=DC-BREADTH] .dc-mark b', (els) => els.map((e) => Number(e.textContent)));
    const want = ['pct_above_20d', 'pct_above_50d', 'pct_above_200d'].map((k) => Math.round(ms.breadth[k].value));
    check(want.every((v) => marks.includes(v)), `${t} breadth marks = market_state 20/50/200-day shares`, { marks, want });
    check(Number(await page.locator('[data-el=DC-RIBBON]').getAttribute('data-n')) >= 20, `${t} mood ribbon drawn`, await page.locator('[data-el=DC-RIBBON]').getAttribute('data-n'));
    const cards = await page.$$eval('[data-el=DC-WATCH]', (els) => els.map((e) => ({ s: e.dataset.sym, score: Number(e.dataset.score), n: Number(e.querySelector('svg')?.getAttribute('data-n')), text: e.innerText.replace(/,/g, '') })));
    check(cards.length === cv.focus.length && cv.focus.every((f, i) => cards[i].s === f.s && cards[i].score === f.score && cards[i].n >= 2 && cards[i].text.replace(/,/g, '').includes(fmt(f.trigger)) && cards[i].text.replace(/,/g, '').includes(fmt(f.stop))), `${t} watch cards = conviction focus: order, score, price line, trigger and stop`, cards.map((c) => `${c.s} ${c.score} n${c.n}`));
    /* state machine card: rule counts, lane totals, the other state's playbook, the exit plan and per-stock engines, all against teachers.json / exit_versions.json */
    {
      const fs = require('fs'), path = require('path'); const dd = path.join(__dirname, '..', '..', 'web', 'public', 'data');
      const T = JSON.parse(fs.readFileSync(path.join(dd, 'teachers.json'), 'utf8')), X = JSON.parse(fs.readFileSync(path.join(dd, 'exit_versions.json'), 'utf8'));
      await page.waitForSelector('[data-el=DC-ROUTER-BODY][data-total]', { timeout: 15000 }).catch(() => {});
      const gate = T.market.router === 'CHOPPY' ? 'CHOPPY' : 'EXPANDING', other = gate === 'CHOPPY' ? 'EXPANDING' : 'CHOPPY';
      const onIn = (r, st) => !r.disabled_reason && (r.intended_states || []).includes(st);
      const read = async () => ({ ...(await page.locator('[data-el=DC-ROUTER-BODY]').evaluate((e) => ({ view: e.dataset.view, on: Number(e.dataset.on), total: Number(e.dataset.total) }))), lanes: await page.$$eval('[data-el=DC-LANES] [data-lane]', (els) => Object.fromEntries(els.map((e) => [e.dataset.lane, { n: Number(e.dataset.count), on: Number(e.dataset.on), sq: e.querySelectorAll('.dc-sq').length, sqOn: e.querySelectorAll('.dc-sq.is-on').length }]))), be: await page.locator('[data-el=DC-EXIT]').getAttribute('data-be'), partial: await page.locator('[data-el=DC-EXIT]').getAttribute('data-partial') });
      const g = await read();
      check(g.view === gate && g.total === T.setups.length && g.on === T.setups.filter((r) => onIn(r, gate)).length, `${t} switchboard: tonight's state and rules on = file`, JSON.stringify({ view: g.view, on: g.on, total: g.total }));
      check(Object.entries(T.counts.by_teacher).every(([k, v]) => g.lanes[k] && g.lanes[k].n === v) && Object.entries(g.lanes).every(([k, l]) => l.sq === T.setups.filter((r) => r.teacher === k).length && l.sqOn === l.on), `${t} switchboard: lane totals = signals by coach, one square per rule`, JSON.stringify(g.lanes));
      const xg = X.poly_default[gate], beWant = (x) => String(typeof x.be === 'number' ? x.be : x.partial ? 1 : '');
      check(g.be === beWant(xg) && g.partial === (xg.partial ? '1' : '0'), `${t} exit plan for tonight's state = exit_versions`, `${g.be} / ${g.partial}`);
      await page.locator(`[data-el=DC-ROUTER-SEG] button[data-state=${other}]`).click(); await page.waitForTimeout(250);
      const o = await read(), xo = X.poly_default[other];
      const wantLane = (k) => T.setups.filter((r) => r.teacher === k && onIn(r, other)).reduce((a, r) => a + (onIn(r, gate) ? (T.fire_rates[r.setup_id]?.fired ?? 0) : (T.shadow_would_fire[r.setup_id] ?? 0)), 0);
      check(o.view === other && o.on === T.setups.filter((r) => onIn(r, other)).length && Object.keys(o.lanes).every((k) => o.lanes[k].n === wantLane(k)) && o.be === beWant(xo) && o.partial === (xo.partial ? '1' : '0'), `${t} flipping the state shows the other playbook (rules, would-fire counts, exit plan)`, JSON.stringify({ on: o.on, lanes: Object.fromEntries(Object.entries(o.lanes).map(([k, l]) => [k, l.n])), be: o.be }));
      await page.locator(`[data-el=DC-ROUTER-SEG] button[data-state=${gate}]`).click();
      const engs = await page.$$eval('[data-el=DC-WATCH]', (els) => els.map((e) => [e.dataset.sym, Number(e.querySelector('[data-el=DC-ENGS]')?.dataset.n ?? 0), [...e.querySelectorAll('.dc-eng')].map((x) => x.dataset.coach).sort().join(',')]));
      check(engs.every(([sym, n, coaches]) => { const f = T.stocks[sym]?.fired ?? []; return n === f.length && coaches === [...new Set(f.map((r) => r.teacher))].sort().join(','); }), `${t} watch cards name the coach engines that fired on each stock`, JSON.stringify(engs));
    }
    /* stalk replay evidence: every state row and part row against stalk.json hindcast */
    {
      const SKh = data('stalk.json').hindcast;
      if (SKh) {
        const ev = await page.$$eval('[data-el=DC-STALK-EVID] .dc-ev', (els) => Object.fromEntries(els.map((e) => [e.dataset.state, [Number(e.dataset.top), Number(e.dataset.rest), e.innerText]])));
        const blocks = { 'all sessions': SKh.all, rising: SKh.by_state.rising, choppy: SKh.by_state.choppy, falling: SKh.by_state.falling };
        const okS = Object.entries(blocks).every(([k, b]) => !b.fired_top || (ev[k] && ev[k][0] === b.fired_top.mean && ev[k][1] === b.fired_rest.mean && ev[k][2].includes(String(Math.round(b.fired_top.mean * 100))) && ev[k][2].includes(`${Math.abs(b.exc_top.mean * 100).toFixed(1)}%`)));
        const ep = await page.$$eval('[data-el=DC-STALK-EVID] .dc-ep', (els) => Object.fromEntries(els.map((e) => [e.dataset.part, Number(e.dataset.ic)])));
        const okP = [['theme', 'icf_theme'], ['quiet buying', 'icf_quiet'], ['strong', 'icf_strong'], ['linear', 'icf_linear'], ['tight', 'icf_tight']].every(([k, key]) => ep[k] === SKh.all[key].mean);
        const early = await page.locator('[data-el=DC-STALK-EARLY-EVID]').innerText();
        check(okS && okP && early.includes(`${Math.round(SKh.all.stop_top.mean * 100)} of 100`) && (await page.locator('[data-el=DC-STALK-EVID] h3').first().innerText()).includes(`${Math.round(SKh.all.fired_diff.mean * 100)} more in 100`), `${t} stalk replay evidence = hindcast file (fire rates by market state, extra move, part links, early-stop rate)`, JSON.stringify(Object.fromEntries(Object.entries(ev).map(([k, v]) => [k, `${Math.round(v[1] * 100)}>${Math.round(v[0] * 100)}`]))));
      }
    }
    /* fired list: rows against stalk.json fired; the evidence sentence carries the replay's own fire count */
    {
      const SKf = data('stalk.json');
      if (SKf.fired) {
        const fr = await page.$$eval('[data-el=DC-FIRED-ROWS] .dc-fw[data-sym]', (els) => Object.fromEntries(els.map((e) => [e.dataset.sym, [Number(e.dataset.last), Number(e.dataset.move)]])));
        const ttl = await page.locator('[data-el=DC-FIRED] h2').innerText(), nToday = SKf.fired.filter((x) => x.sessions_ago === 0).length;
        const W = { BULL: 'rising', CHOP: 'choppy', BEAR: 'falling' }[SKf.regime.label], fb = SKf.hindcast && SKf.hindcast.fires ? SKf.hindcast.fires[W] : null;
        const ev = fb ? await page.locator('[data-el=DC-FIRED-EVID]').innerText() : '';
        check(Object.keys(fr).length === SKf.fired.length && SKf.fired.every((x) => fr[x.s] && fr[x.s][0] === x.last && fr[x.s][1] === x.since_pct) && (nToday ? ttl.startsWith(`${nToday} stalk`) : ttl.startsWith('No stalk name fired')) && (!fb || (ev.includes(fb.listed.fires.toLocaleString('en-IN')) && ev.includes(`${Math.abs(fb.listed.o.mean * 100).toFixed(1)}%`))), `${t} fired list = stalk.json (names, latest close, move since the fire) and its replay sentence = the fire study`, ttl);
      }
    }
    /* follow-up since the list session: every row against followup.json; the headline counts are the file's */
    {
      const FU = data('followup.json'); await page.waitForSelector('[data-el=DC-FOLLOW-ROWS] [data-sym]', { timeout: 15000 }).catch(() => {});
      const fr = await page.$$eval('[data-el=DC-FOLLOW-ROWS] .dc-fw[data-sym]', (els) => Object.fromEntries(els.map((e) => [`${e.closest('[data-list]').dataset.list}|${e.dataset.sym}`, [Number(e.dataset.last), e.dataset.status, Number(e.dataset.move)]])));
      const ttl = await page.locator('[data-el=DC-FOLLOW] h2').innerText(), bl = FU.counts.by_list;
      check(Object.keys(fr).length === FU.rows.length && FU.rows.every((r) => { const u = fr[`${r.list}|${r.s}`]; return u && u[0] === r.last && u[1] === r.status && u[2] === r.move_pct; }) && ttl.startsWith(`${FU._meta.sessions_after.length} `) && ttl.includes(`${bl['stalk list'].triggered} of ${bl['stalk list'].n} stalk names`) && ttl.includes(`${bl['watch list'].stopped} of ${bl['watch list'].n} watch names`), `${t} follow-up rows and headline = followup.json (latest close, status, move, counts by list)`, ttl);
    }
    /* tabs: every card belongs to one tab or to all; each tab shows exactly its own cards */
    {
      const groups = await page.$$eval('.dc-grid > .dc-card', (els) => els.map((e) => [e.dataset.el, e.dataset.group]));
      let okTabs = groups.length >= 14 && groups.every(([, g]) => ['today', 'stalk', 'rules', 'all'].includes(g));
      for (const [i, k] of [[0, 'today'], [1, 'stalk'], [2, 'rules']]) { await page.locator('[data-el=DC-TABS] button').nth(i).click(); await page.waitForTimeout(150);
        const vis = await page.$$eval('.dc-grid > .dc-card', (els) => els.filter((e) => getComputedStyle(e).display !== 'none').map((e) => e.dataset.group));
        okTabs = okTabs && vis.length === groups.filter(([, g]) => g === k || g === 'all').length && vis.every((g) => g === k || g === 'all'); }
      await page.locator('[data-el=DC-TABS] button').nth(3).click(); await page.waitForTimeout(150);
      check(okTabs, `${t} desk tabs: all ${groups.length} cards reachable, each tab shows only its own`);
    }
    /* paper ledger: headline counts, per-rule counts and every drawn row against paper_ledger.json */
    {
      const PL = data('paper_ledger.json'); await page.waitForSelector('[data-el=DC-PAPER] [data-sym]', { timeout: 15000 }).catch(() => {});
      const f = PL.summary.filter((x) => x.window === 'forward'), tot = (k) => f.reduce((a, x) => a + x[k], 0);
      const ttl = await page.locator('[data-el=DC-PAPER] h2').innerText();
      const cols = await page.$$eval('[data-el=DC-PAPER-COLS] [data-engine][data-closed]', (els) => els.map((e) => [e.dataset.engine, Number(e.dataset.closed), Number(e.dataset.open), Number(e.dataset.waiting)]));
      const rws = await page.$$eval('[data-el=DC-PAPER-COLS] .dc-pp-r', (els) => els.map((e) => [e.dataset.engine, e.dataset.sym, e.dataset.date, e.dataset.status, e.dataset.ret]));
      const byKey = Object.fromEntries(PL.rows.map((r) => [`${r.engine}|${r.sym}|${r.signal_date}`, r]));
      check(ttl.includes(`${tot('waiting')} waiting`) && ttl.includes(`${tot('open')} running`) && ttl.includes(`${tot('closed')} closed`) && cols.length === f.length && cols.every(([e, c, o, w]) => { const s = f.find((x) => x.engine === e); return s && s.closed === c && s.open === o && s.waiting === w; }), `${t} paper ledger headline and per-rule counts = paper_ledger.json`);
      check(rws.length > 0 && rws.every(([e, s, d, st, ret]) => { const r = byKey[`${e}|${s}|${d}`]; return r && r.status === st && (r.ret_pct == null ? ret === '' : Number(ret) === r.ret_pct); }), `${t} every paper row drawn = its ledger row (status, move) (${rws.length} rows)`);
    }
    /* stalk board: rows, map dots and the theme list against stalk.json */
    {
      const SK = data('stalk.json'); await page.waitForSelector('[data-el=DC-STALK-ROWS] [data-sym]', { timeout: 15000 }).catch(() => {});
      const rows = await page.$$eval('[data-el=DC-STALK-ROWS] .dc-sr[data-sym]', (els) => els.map((e) => ({ s: e.dataset.sym, score: Number(e.dataset.score), days: Number(e.dataset.days), parts: [...e.querySelectorAll('.dc-sr-bar i')].map((x) => [x.dataset.k, Number(x.dataset.points)]), text: e.innerText })));
      check(rows.length === SK.stocks.length && SK.stocks.every((r, i) => rows[i].s === r.s && rows[i].score === r.score && rows[i].days === r.days_on_list && r.parts.every((q) => rows[i].parts.some(([k, n]) => k === q.k && n === q.points)) && rows[i].parts.reduce((a, [, n]) => a + n, 0) === r.score && rows[i].text.includes(r.below_adr.toFixed(2)) && rows[i].text.includes(r.early_stop_pct.toFixed(1))), `${t} stalk rows = stalk.json: order, score, parts sum to the score, distance under trigger, early stop, days on list`, rows.slice(0, 4).map((r) => `${r.s} ${r.score}`).join(' '));
      const dots = await page.$$eval('[data-el=DC-STALK-MAP] .dc-smdot', (els) => Object.fromEntries(els.map((e) => [e.dataset.sym, [Number(e.dataset.x), e.dataset.y === '' ? null : Number(e.dataset.y), e.dataset.hot]])));
      check(SK.stocks.every((r) => dots[r.s] && dots[r.s][0] === r.coil3_adr && dots[r.s][1] === r.linear_pct && dots[r.s][2] === (String(r.theme_state || '').startsWith('quiet buying, price') ? '1' : '0')), `${t} stalk map: every name at its tightness and straightness, filled only where its theme has quiet buying before price`, Object.keys(dots).length);
      const hotWant = SK.themes.filter((x) => x.state.startsWith('quiet buying, price')), ttl = await page.locator('[data-el=DC-THEMES] h2').innerText();
      const hotUi = await page.$$eval('[data-el=DC-THEMES-HOT] li b:first-child', (els) => els.map((e) => e.textContent));
      const td = await page.$$eval('[data-el=DC-THEME-MAP] .dc-tmdot', (els) => els.map((e) => [e.dataset.theme, e.dataset.state, Number(e.dataset.q), Number(e.dataset.m)]));
      check(JSON.stringify(hotUi) === JSON.stringify(hotWant.map((x) => x.theme)) && (hotWant.length ? ttl.startsWith(`${hotWant.length} `) : ttl === 'No theme shows quiet buying ahead of price tonight') /* 20 Nov: an evening with none is a real state; its title is checked word for word */ && td.length === SK.themes.filter((x) => x.move10_pct != null).length && td.every(([th, st, q, m]) => { const w = SK.themes.find((x) => x.theme === th); return w && w.state === st && w.quiet_pct === q && w.move10_pct === m; }), `${t} theme map and list = stalk.json (state, share with quiet buying, 10-session move)`, `${hotUi.join(' | ')} · ${td.length} dots`);
    }
    /* chart forms: timing map, slope lines, breadth line, all against the payload */
    {
      const fs = require('fs'), path = require('path'); const dd = path.join(__dirname, '..', '..', 'web', 'public', 'data');
      const zp = (r) => (r.last - r.trigger) / (r.max_buy - r.trigger), zone = (x) => (x < 0 ? 'early' : x <= 1 ? 'buy' : 'late');
      const dots = await page.$$eval('[data-el=DC-TIMING-MAP] .dc-tdot', (els) => Object.fromEntries(els.map((e) => [e.dataset.sym, { x: Number(e.dataset.x), zone: e.dataset.zone, watch: e.dataset.watch }])));
      const allRows = [...cv.focus.map((r) => [r, '1']), ...(cv.bench || []).map((r) => [r, '0']), ...(cv.past_zone || []).map((r) => [r, '0'])];
      check(Object.keys(dots).length === allRows.length && allRows.every(([r, w]) => dots[r.s] && Math.abs(dots[r.s].x - zp(r)) < 0.006 && dots[r.s].zone === zone(zp(r)) && dots[r.s].watch === w), `${t} timing map: every name placed by its own buy zone`, JSON.stringify(Object.fromEntries(Object.entries(dots).map(([k, v]) => [k, `${v.x} ${v.zone}`]))));
      const zc = cv.zone_counts, nl = cv.focus.filter((r) => zone(zp(r)) === 'late').length, ttl = await page.locator('[data-el=DC-TIMING] h2').innerText();
      check(ttl.startsWith(`${zc.past} of ${zc.in + zc.past} names`) && (await page.locator('[data-el=DC-LATE]').count()) === nl && nl === 0, `${t} timing headline = zone counts; no watch name sits past its buy zone`, ttl);
      const pastChips = await page.$$eval('[data-el=DC-PAST] button', (els) => els.map((e) => e.textContent.replace(/\d+$/, '')));
      check(JSON.stringify(pastChips) === JSON.stringify((cv.past_zone || []).map((r) => r.s)) && (cv.past_zone || []).every((r) => zone(zp(r)) === 'late') && [...cv.focus, ...(cv.bench || [])].every((r) => zone(zp(r)) !== 'late'), `${t} names past their buy zone are listed apart with a wait plan`, JSON.stringify(pastChips));
      const fams = await page.$$eval('[data-el=DC-SLOPES] .dc-sl', (els) => els.map((e) => [e.dataset.family, e.querySelectorAll('circle').length]));
      const wantF = eb.families.map((f) => [f.family, ['BEAR', 'CHOP', 'BULL'].filter((r) => f.by_regime[r] && f.by_regime[r].mean_net_r != null && f.by_regime[r].verdict !== 'INSUFFICIENT').length]).filter(([, n]) => n >= 2);
      check(fams.length === wantF.length && wantF.every(([k, n]) => fams.some(([a, b]) => a === k && b === n)), `${t} slope lines: one per setup type with two or more tested markets, one point per tested market`, JSON.stringify(fams));
      const M = JSON.parse(fs.readFileSync(path.join(dd, 'monitor.json'), 'utf8')), a50 = M.hist.a50.slice(-120), dts = M.hist.d.slice(-120), nums = a50.filter((v) => typeof v === 'number');
      await page.waitForSelector('svg[data-el=DC-BREADTH-LINE]', { timeout: 15000 }).catch(() => {});
      const bl = await page.locator('svg[data-el=DC-BREADTH-LINE]').evaluate((e) => ({ n: Number(e.dataset.n), last: Number(e.dataset.last), low: Number(e.dataset.low), lowD: e.dataset.lowD }));
      const lowV = Math.min(...nums);
      check(bl.n === nums.length && bl.last === nums[nums.length - 1] && bl.low === lowV && bl.lowD === dts[a50.indexOf(lowV)], `${t} breadth line: sessions, today and the low = monitor.json`, JSON.stringify(bl));
    }
    /* the desk verdict travels to the stock card: band above the card = the file's row for that name */
    if (t === '1600' && (cv.past_zone || []).length) {
      const pz = cv.past_zone[0]; await page.locator('[data-el=DC-PAST] button').first().click();
      await page.waitForSelector('[data-el=DESK-STRIP][data-on="1"]', { timeout: 15000 }).catch(() => {});
      const st = await page.locator('[data-el=DESK-STRIP]').evaluate((e) => ({ sym: e.dataset.sym, score: Number(e.dataset.score), zone: e.dataset.zone, where: e.dataset.where, parts: [...e.querySelectorAll('[data-el=DESK-STRIP-PARTS] i')].map((x) => [x.dataset.k, Number(x.dataset.points)]), text: e.innerText.replace(/,/g, '') })).catch(() => null);
      check(!!st && st.sym === pz.s && st.score === pz.score && st.zone === 'past' && st.where === 'past its buy zone' && pz.parts.every((q) => st.parts.some(([k, n]) => k === q.k && n === q.points)) && st.text.includes(fmt(pz.trigger)) && st.text.includes(fmt(pz.stop)), `${t} stock card carries the desk verdict (score, parts, zone, buy zone, stop)`, st ? `${st.sym} ${st.score} ${st.zone}` : 'no band');
      await page.keyboard.press('Escape'); await page.waitForTimeout(300);
      if (await page.locator('[data-el=DESK-STRIP]').count()) { await page.goto(`${base}/?desk=clean&deskTab=all#desk`, { waitUntil: "load" }); await page.waitForSelector("[data-el=DC-WATCHES]", { timeout: 30000 }); await page.waitForTimeout(1500); }
    }
    /* candle chart of the selected name: real open/high/low/close where a series file exists, close-to-close bars (and a note saying so) where it does not */
    {
      const fs = require('fs'), path = require('path'); const dataDir = path.join(__dirname, '..', '..', 'web', 'public', 'data');
      const want = (sym) => { for (const d of ['bars', 'ipo_series', 'ep_series']) { const f = path.join(dataDir, d, `${sym}.json`); if (fs.existsSync(f)) { const j = JSON.parse(fs.readFileSync(f, 'utf8')); return { kind: 'ohlc', n: j.d.length, lastC: j.c[j.c.length - 1] }; } } return { kind: 'closes' }; };
      const chart = page.locator('[data-el=DC-CHART]');
      await page.waitForFunction(() => { const k = document.querySelector('[data-el=DC-CHART]')?.getAttribute('data-kind'); return k === 'ohlc' || k === 'closes'; }, null, { timeout: 8000 }).catch(() => {});
      const s0 = cv.focus[0]?.s, w0 = s0 ? want(s0) : null;
      if (s0) {
        const got = { sym: await chart.getAttribute('data-sym'), kind: await chart.getAttribute('data-kind'), n: Number(await chart.getAttribute('data-bars')), last: Number(await chart.getAttribute('data-last')) };
        check(got.sym === s0 && got.kind === w0.kind && (w0.kind !== 'ohlc' || (got.n === w0.n && Math.abs(got.last - w0.lastC) < 0.006)), `${t} chart = first watch name, ${w0.kind} bars from the file`, JSON.stringify(got));
        check(await page.locator('[data-el=DC-CHART] canvas').count() >= 1, `${t} chart canvas drawn`, '');
        const chips = page.locator('[data-el=DC-CHART-CHIPS] button'); const nc = await chips.count();
        if (nc) { const before = await chips.first().getAttribute('aria-pressed'); await chips.first().click(); const after = await chips.first().getAttribute('aria-pressed'); await chips.first().click(); check(before !== after, `${t} overlay chip switches an overlay`, `${nc} chips, ${before} -> ${after}`); }
        else check(false, `${t} overlay chips present`, '0');
      }
      const other = cv.focus.find((f) => want(f.s).kind !== (w0 && w0.kind));
      if (other) {
        await page.locator(`[data-el=DC-WATCH][data-sym="${other.s}"]`).click();
        await page.waitForFunction((sym) => { const e = document.querySelector('[data-el=DC-CHART]'); return e?.getAttribute('data-sym') === sym && ['ohlc', 'closes'].includes(e.getAttribute('data-kind')); }, other.s, { timeout: 8000 }).catch(() => {});
        const k = await chart.getAttribute('data-kind'), note = await page.locator('[data-el=DC-CHART-NOTE]').count();
        check(k === want(other.s).kind && (k !== 'closes' || note === 1), `${t} chart follows the selected card and says when highs and lows are missing`, `${other.s} ${k} note ${note}`);
        if (s0) await page.locator(`[data-el=DC-WATCH][data-sym="${s0}"]`).click();
      }
    }
    const capital = Number(await page.locator('[data-el=DC-CAPITAL]').inputValue()), sizePct = parseFloat((await txt('DC-T-RISK')).replace('Each trade ', ''));
    const f0 = cv.focus[0], exp = f0 ? Math.floor((capital * sizePct / 100) / (f0.trigger - f0.stop)) : 0;
    check(!f0 || Number(await page.locator('[data-el=DC-SIZER]').getAttribute('data-shares')) === exp, `${t} sizer shares = floor(account x risk% / (trigger - stop))`, { exp, capital, sizePct });
    if (cv.focus.length > 1) {
      await page.locator('[data-el=DC-WATCH]').nth(1).click(); await page.waitForTimeout(150);
      const f1 = cv.focus[1], after = [await txt('DC-SIZE'), await txt('DC-WHY')];
      check(after[0].includes(f1.s) && after[1].includes(f1.s) && after[1].includes(String(f1.score)), `${t} click a card: sizer and score breakdown switch to it`, f1.s);
      const pts = await page.$$eval('[data-el=DC-WHY-ROWS] .dc-whyr', (els) => els.map((e) => [e.dataset.k, Number(e.dataset.points)]));
      check(f1.parts.every((p) => pts.some(([k, v]) => k === p.k && v === p.points)) && pts.reduce((a, [, v]) => a + v, 0) === f1.score, `${t} score breakdown rows = conviction parts and sum to the score`, pts);
      await page.locator('[data-el=DC-WATCH]').nth(0).click();
    }
    const dip = await page.$$eval('[data-el=DC-DIP-BARS] .dc-bar[data-bucket]', (els) => els.map((e) => [e.dataset.bucket, Number(e.dataset.mean)]));
    check(dip.length === eb.dip_buy_by_washout_age.buckets.length && eb.dip_buy_by_washout_age.buckets.every((b, i) => dip[i][0] === b.sessions_since_washout && dip[i][1] === b.mean_net_r), `${t} dip-buy bars = edge_book buckets`, dip);
    const more = await page.evaluate(() => ({ lanes: document.querySelectorAll('[data-el=DC-MORE] [data-el=D2-OLD] .desk-sm-r, [data-el=DC-MORE] .desk-sm-r').length, ready: document.querySelectorAll('[data-el=DC-MORE] [data-el=D3-TOP] li').length, limits: document.querySelectorAll('[data-el=DC-MORE] [data-desk-block="5"] *').length, steps: document.querySelectorAll('[data-el=DC-STEPS] > span').length, chips: document.querySelectorAll('[data-el=DC-BACKDROP] .dc-chip').length }));
    check(more.lanes >= 1 && more.ready >= 1 && more.limits >= 5 && more.steps === 4 && more.chips >= 3, `${t} nothing dropped: forward-paper lanes, ready list, limits, size steps, backdrop all present`, more);
    if (width === 1600) { await page.locator('[data-el=DC-EDGE-BARS] .dc-bar[data-family]').first().hover(); await page.waitForTimeout(150); const tip = await page.evaluate(() => document.querySelector('[data-el=DK-TIP]')?.textContent ?? ''); check(/trades since 2020/.test(tip) && /likely range/.test(tip), `${t} hover a bar: readout names trades and likely range`, tip.slice(0, 80)); await page.mouse.move(4, 4); }
    const blue = await page.evaluate(() => [...document.querySelectorAll('main.dc *')].filter((e) => { const c = getComputedStyle(e); return [c.color, c.backgroundColor].some((v) => /rgb\(31, 59, 255\)/.test(v)) && !e.closest('[data-act="1"]'); }).length);
    check(blue === 0, `${t} blue only on the action`, blue);
    const ov = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    check(ov <= 0, `${t} no horizontal overflow`, ov);
    const small = await page.evaluate(() => [...document.querySelectorAll('main.dc *')].filter((e) => e.childNodes.length && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 11.5 && e.getClientRects().length).length);
    check(small === 0, `${t} no text below 11.5 px`, small);
    /* study findings (14 Nov 2026): every evidence line = findings.json; the leader-lane paper card and tonight's study lists = their files */
    { const { checkFindings } = require('./finding_checks.cjs'); await page.waitForSelector('main.dc p.cl-fnd[data-finding]', { timeout: 30000 }).catch(() => {});
      await checkFindings(page, check, `${t} study findings: `, ['stalk_list', 'stalk_fires', 'paper_forward', 'tonight_lists', 'combo_tonight', 'descriptive_list']);
      for (const el of ['DC-WATCHLIST', 'DC-STALK']) check((await page.locator(`[data-el=${el}] p.cl-fnd[data-finding=descriptive_list]`).count()) === 1, `${t} owner's line (descriptive list, no measured net edge, tightness numbers) on ${el}`);
      if (await page.locator('[data-el=DC-STALK-EARLY]').count()) check((await page.locator('[data-el=DC-STALK-EARLY] [data-older-study]').count()) === 1, `${t} DC-STALK-EARLY (that type made ... since 2020) says its claim comes from an older study file, not the replay`);
      for (const el of ['DC-T-TYPES', 'DC-T-BEST']) check((await page.locator(`[data-el=${el}] [data-older-study]`).count()) === 1, `${t} tile ${el} says its claim comes from an older study file, not the replay`);
      { const CPj = data('combo_pool.json'), ps = Object.values(CPj.pools), e = page.locator('[data-el=DC-COMBO-POOLS]');
        check(Number(await e.getAttribute('data-pools')) === ps.length && Number(await e.getAttribute('data-beat')) === ps.filter((x) => x.tier === 'BEATS RANDOM ONLY').length && Number(await e.getAttribute('data-money')) === ps.filter((x) => x.tier === 'MAKES MONEY').length && Number(await e.getAttribute('data-names')) === ps.reduce((a, x) => a + x.tonight_count, 0), `${t} factor pool counts on tonight's study lists card = combo_pool.json`); }
      const LA = data('paper_ledger_asym.json'), got = await page.$$eval('[data-el=DC-PAPER-ASYM-ROWS] [data-lane]', (els) => els.map((e) => [e.dataset.lane, +e.dataset.waiting, +e.dataset.open, +e.dataset.closed, +e.dataset.closedPicked, e.dataset.mean]));
      check(got.length === LA.summary.length && LA.summary.every((x, i) => JSON.stringify(got[i]) === JSON.stringify([x.lane, x.waiting, x.open, x.closed, x.closed_picked, x.mean_r_final_net == null ? '' : String(x.mean_r_final_net)])), `${t} leader-lane paper card = paper_ledger_asym.json summary`, got);
      const BD = data('asym_board.json'), WT = data('explosion_watch.json'), bl = await page.locator('[data-el=DC-BOARD-LINE]').first(), wl = await page.$$eval('[data-el=DC-WATCH-LISTS] [data-list]', (els) => els.map((e) => [e.dataset.list, +e.dataset.names, e.dataset.label]));
      check(Number(await bl.getAttribute('data-edge')) === BD.edge.length && Number(await bl.getAttribute('data-lead')) === BD.lead.names_in_lead_rows_tonight && JSON.stringify(wl) === JSON.stringify(Object.entries(WT.lists).map(([k, l]) => [k, l.names_tonight, l.label])), `${t} tonight's study lists card = asym_board.json and explosion_watch.json`, wl);
      /* 16 Nov tier correction: the card's passing-setup count, the before-correction count and the date are asym_board.json's fields, and no
         line on the card says a setup made money in the present tense */
      { const sub = page.locator('[data-el=DC-TONIGHT-LISTS-SUB]').first(), card = page.locator('[data-el=DC-TONIGHT-LISTS]').first();
        const nP = BD._meta.tiers?.EDGE, nB = BD._meta.tier_corrections?.tiers_in_map?.EDGE, cd = BD._meta.tier_corrections?.applied?.[0]?.date ?? '';
        check((await sub.getAttribute('data-pass')) === String(nP ?? '') && (await sub.getAttribute('data-before')) === String(nB ?? '') && (await sub.getAttribute('data-date')) === cd, `${t} tonight's study lists: passing setups ${nP}, before correction ${nB}, date ${cd} = asym_board.json _meta`);
        const ttl = (await card.locator('h2').first().innerText()).replace(/\s+/g, ' '), txt = (await card.innerText()).replace(/\s+/g, ' ');
        const want = nP === 0 ? 'no setup passes the pre-set rule' : `${nP === 1 ? 'one setup passes' : `${nP} setups pass`} the pre-set rule`;
        check(ttl.includes(want) && (nB == null || nB === nP || ttl.includes(`(${nB === 1 ? 'one' : nB} did before)`)) && (BD.edge.length !== 0 || ttl.includes('so no names are listed')), `${t} tonight's study lists title states the corrected count from the file`, ttl);
        check(!/the one setup that made money|setup that made money|gain rests on five stocks|from a setup or list that made money/i.test(txt), `${t} tonight's study lists card: no present-tense "made money" setup claim`, txt.slice(0, 160)); }
    }
    check(errors.length === 0, `${t} no page or console errors`, errors.slice(0, 2));
    await ctx.close();
  }
  for (const file of ['edge_book.json', 'conviction.json', 'market_state.json', 'mood_calendar.json', 'setups.json']) {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } }); const page = await ctx.newPage(); const errors = []; page.on('pageerror', (e) => errors.push(String(e.message || e)));
    await page.route(`**/data/${file}*`, (r) => r.abort()); await page.goto(`${base}/?desk=clean&deskTab=all#desk`, { waitUntil: 'load' });
    const ok = await page.waitForSelector('[data-el=DC-TILES]', { timeout: 30000 }).then(() => true).catch(() => false); await page.waitForTimeout(500);
    const tiles = ok ? await page.$$eval('[data-el=DC-TILES] .dc-tile', (e) => e.length) : 0;
    check(ok && tiles === 6 && errors.length === 0, `blocked ${file}: page renders six tiles, no error`, { tiles, errors: errors.slice(0, 1) });
    await ctx.close();
  }
  await browser.close();
  console.log(`${rows.filter(Boolean).length} of ${rows.length} PASS`);
  process.exit(rows.every(Boolean) ? 0 : 1);
})();
