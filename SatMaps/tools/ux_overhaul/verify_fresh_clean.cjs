// FRESH DATA ON THE CLEAN SCREENS (15 Nov 2026, attr-satmaps-cloud-fresh-on-screens-20261115-087).
// Owner: "Why are you still working with 8 Nov data on the UI/tool". Checks, against the files as they are at run time:
//  1. dates: every clean card (.dc-card[data-el]) on every clean route has a date chip; the chip's payloads = the card->payload map
//     in web/src/views/clean/dates.tsx (CARD_SRC, parsed here and printed); its date = data_dates.json files[<first payload>]; amber with
//     "older than prices" exactly when that date is older than data_dates.prices; part chips (stock chips / playbook tags) carry their file's date.
//     The masthead pill = "prices <d> · nightly <d>" from data_dates.json on every route; its hover names studies, index feed and filings.
//  2. values: every value drawn on the new cards equals its payload (MARKET market + axes cards incl. the 3x3 transition counts,
//     TODAY movers in all four views with playbook tags vs poly_read.json, MAP / RADAR groups at all four levels, COMMAND / TONIGHT
//     buying footprints, IPO listings in both views, stock chips for every sampled stock (target 30), the Stock workbench panel for
//     three names, Tonight's read run line, MARKET's index-feed line).
//  3. words: no verdict word on a descriptive card; each new card's face (title, sub, labels, sentences: not the name rows) is counted.
//  4. layout: no sideways page scroll at 390 on every route; no page error.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 UX_OUT=<dir> node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_fresh_clean.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const OUT = process.env.UX_OUT || '';
const ROOT = path.resolve(__dirname, '../..');
const DATA = path.join(ROOT, 'web/public/data');
const J = (f) => { try { return JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8')); } catch (e) { return null; } };
let pass = 0, fail = 0; const fails = [];
const check = (ok, name, info) => { if (ok) pass++; else { fail++; fails.push(name); } console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dS = (iso) => (iso && /^\d{4}-\d{2}-\d{2}/.test(iso) ? `${Number(iso.slice(8, 10))} ${MON[Number(iso.slice(5, 7)) - 1]}` : 'no date');
const sg = (v, d = 1) => (typeof v === 'number' ? `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}` : '–');
const eq = (a, b) => (a === '' || a == null ? b == null : Math.abs(Number(a) - Number(b)) < 1e-9);

// ---- the card -> payload map, read from the code
const SRC_FILE = path.join(ROOT, 'web/src/views/clean/dates.tsx');
const srcText = fs.readFileSync(SRC_FILE, 'utf8');
const mapBody = srcText.slice(srcText.indexOf('export const CARD_SRC'), srcText.indexOf('};', srcText.indexOf('export const CARD_SRC')));
const CARD_SRC = {}; for (const m of mapBody.matchAll(/"([A-Z0-9-]+)":\s*\[([^\]]*)\]/g)) CARD_SRC[m[1]] = [...m[2].matchAll(/"([^"]+)"/g)].map((x) => x[1]);
const DD = J('data_dates.json'), CM = J('cloud_market.json'), MV = J('cloud_movers.json'), CG = J('cloud_groups.json'), CB = J('cloud_buyers.json'), CL = J('cloud_listings.json'), AX = J('stock_axes.json'), PR = J('poly_read.json');
const PB = new Map((PR?.rows ?? []).map((r) => [r.sym, r.playbook?.name]));
const fileDate = (f) => DD?.files?.[f] ?? null;
console.log('card -> payload -> date (from ' + path.relative(ROOT, SRC_FILE) + ' and data_dates.json):');
for (const [el, s] of Object.entries(CARD_SRC)) console.log(`  ${el.padEnd(17)} ${s.map((f) => `${f} ${fileDate(f) ?? 'none'}`).join(' · ')}`);
check(Object.keys(CARD_SRC).length > 90 && DD && CM && MV && CG && CB && CL && AX && PR, `card map parsed (${Object.keys(CARD_SRC).length} cards) and all eight payloads read`, Object.keys(CARD_SRC).length);

const ROUTES = ['market', 'today', 'map', 'radar', 'flow', 'read', 'desk', 'tonight', 'command', 'setups', 'ep', 'ipo', 'stock', 'holdings', 'lab', 'paper'];
const ROOTEL = { desk: 'DC', tonight: 'TN', market: 'MC', today: 'TC', map: 'PC', radar: 'RC', command: 'CC', flow: 'FC', ep: 'EC', ipo: 'IC', setups: 'SC', holdings: 'HC', lab: 'LC', read: 'RD', stock: 'ST', paper: 'PP' };
const NEW = ['MC-FRESH', 'MC-AXES', 'TC-FRESH', 'PC-FRESH', 'RC-FRESH', 'CC-FRESH', 'TN-FRESH', 'IC-FRESH', 'ST-AXES'];
const VERDICT = /\b(edge|edges|works|work|proven|made money|beats random|no advantage|winner|loser|buy signal)\b/i;

(async () => {
  const b = await chromium.launch();
  const open = async (route, w = 1600) => {
    const c = await b.newContext({ viewport: { width: w, height: 1000 } }); const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
    await p.goto(`${BASE}/?desk=clean#${route}`, { waitUntil: 'load' });
    await p.waitForSelector(`main[data-el=${ROOTEL[route.split('/')[0]]}]`, { timeout: 30000 }).catch(() => {});
    await p.waitForFunction(() => /prices/.test(document.querySelector('[data-el=G-DATE]')?.textContent || ''), null, { timeout: 20000 }).catch(() => {});
    // wait for every chip to have its date and the new cards to finish loading
    await p.waitForFunction(() => [...document.querySelectorAll('[data-el=DATA-DATE]')].every((c) => c.textContent !== '…') && !document.querySelector('.dc-card [aria-busy=true]'), null, { timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(800);
    return { c, p, errs };
  };
  const pill = `prices ${dS(DD.prices)} · nightly ${dS(DD.nightly)}`;
  const seenCards = {}; let axisSampled = 0; const axisBad = [];

  for (const route of ROUTES) {
    const { c, p, errs } = await open(route);
    // ---- masthead pill
    const g = await p.evaluate(() => { const e = document.querySelector('[data-el=G-DATE]'); return e ? [e.textContent.trim(), e.getAttribute('title') || ''] : null; });
    check(g && g[0] === pill && g[1].includes(`studies ${dS(DD.studies)}`) && g[1].includes(`index feed ${dS(DD.index_feed)}`) && /filings: results/.test(g[1]), `${route}: masthead pill "${pill}", hover names studies, index feed and filings`, g);
    // ---- every card has its chip
    const cards = await p.evaluate(() => [...document.querySelectorAll('.dc-card[data-el]')].map((s) => { const h = s.querySelector(':scope > .dc-card-h'); const ch = h && (h.querySelector(':scope > [data-el=DATA-DATE]') || h.querySelector(':scope > .dd-wrap > [data-el=DATA-DATE]'));
      const parts = h ? [...h.querySelectorAll('[data-el=DATA-DATE-PART]')].map((x) => [x.dataset.src, x.dataset.date, x.textContent.trim()]) : [];
      return { el: s.dataset.el, chip: ch ? { src: ch.dataset.src, date: ch.dataset.date, older: ch.dataset.older, text: ch.textContent.trim(), cls: ch.className, color: getComputedStyle(ch).color } : null, parts }; }));
    seenCards[route] = cards.map((x) => x.el);
    const bad = [];
    for (const k of cards) {
      const exp = CARD_SRC[k.el]; const d = exp ? fileDate(exp[0]) : null, older = !!d && d < DD.prices;
      const ok = k.chip && exp && k.chip.src === exp.join(',') && (k.chip.date || null) === d && k.chip.older === (older ? '1' : '0') && k.chip.text === (d ? dS(d) : 'no date') + (older ? ' · older than prices' : '') && (!older || /is-older/.test(k.chip.cls))
        && k.parts.every(([f, pd, t]) => fileDate(f) === pd && t.endsWith(dS(pd)) && exp.includes(f));
      if (!ok) bad.push([k.el, k.chip, exp, d, k.parts]);
    }
    check(cards.length > 0 && bad.length === 0, `${route}: all ${cards.length} cards carry a date chip = data_dates.json for the payload in the card map (${cards.filter((k) => k.chip?.older === '1').length} amber "older than prices")`, bad.slice(0, 3));
    check(errs.length === 0, `${route}: no page error`, errs.slice(0, 2));

    if (route === 'command') { await p.locator('[data-el=CC-RANKED] .dc-seg button', { hasText: /^All/ }).first().click().catch(() => {}); await p.waitForTimeout(600); }
    // ---- stock chips on rows / watch cards: every rendered chip set = stock_axes.json for that stock
    const ax = await p.evaluate(() => [...document.querySelectorAll('[data-el=CC-AXES], [data-el=SC-AXES], [data-el=DC-WATCH-AXES]')].map((e) => ({ el: e.dataset.el, sym: e.dataset.axSym, title: e.getAttribute('title'), card: e.closest('.dc-card')?.dataset.el, chips: [...e.querySelectorAll('[data-axis]')].map((x) => [x.dataset.axis, x.dataset.word, x.textContent.trim()]) })));
    for (const a of ax) {
      if (axisSampled >= 40) break; axisSampled++;
      const r = AX.rows[a.sym], exp = expChips(r);
      const ok = !!r && JSON.stringify(a.chips) === JSON.stringify(exp) && a.title === (r.backdrop?.sentence ?? '') && (CARD_SRC[a.card] || []).includes('stock_axes.json');
      if (!ok) axisBad.push([route, a.sym, a.chips, exp, a.card]);
    }

    // ---- 390: no sideways scroll
    await c.close();
    const s = await open(route, 390);
    const ov = await s.p.evaluate(() => ({ ov: document.documentElement.scrollWidth - window.innerWidth, who: [...document.querySelectorAll('body *')].filter((e) => !e.closest('.sn-subnav') && e.getBoundingClientRect().right > window.innerWidth + 1).slice(0, 3).map((e) => e.tagName + '.' + e.getAttribute('class')) }));
    check(ov.ov <= 0, `${route}@390: no sideways page scroll`, ov);
    check(s.errs.length === 0, `${route}@390: no page error`, s.errs.slice(0, 2));
    await s.c.close();
  }
  check(axisSampled >= 30 && axisBad.length === 0, `stock chips: ${axisSampled} stocks sampled on COMMAND, SETUPS and the watch cards; every chip = stock_axes.json and the hover = its backdrop sentence`, axisBad.slice(0, 3));

  // ================= values on the new cards =================
  // ---- MARKET
  { const { c, p, errs } = await open('market'); const t = CM.today, H = CM.history;
    const v = await p.evaluate(() => { const q = (s) => document.querySelector(s); const card = q('[data-el=MC-FRESH]');
      return { order: [...document.querySelectorAll('main .dc-grid > .dc-card')].slice(0, 3).map((e) => e.dataset.el), title: card?.querySelector('h2')?.textContent, line: { ...q('[data-el=MC-FRESH-LINE]')?.dataset },
        stats: [...document.querySelectorAll('[data-el=MC-FRESH-STATS] [data-k]')].map((e) => [e.dataset.k, e.dataset.v, e.querySelector('b').textContent]), adv: { ...q('[data-el=MC-FRESH-ADV]')?.dataset }, advText: q('[data-el=MC-FRESH-ADV]')?.textContent,
        hl: { ...q('[data-el=MC-FRESH-HL]')?.dataset }, ex: { ...q('[data-el=MC-FRESH-EXPL]')?.dataset }, bk: [...document.querySelectorAll('[data-el=MC-FRESH-BUCKETS] [data-bucket]')].map((e) => [e.dataset.bucket, e.dataset.r1, e.dataset.r5, e.dataset.r20, [...e.querySelectorAll('b')].map((x) => x.textContent)]),
        bkLabel: q('[data-el=MC-FRESH-BUCKETS] .fz-bk-h')?.textContent, run: { ...q('[data-el=MC-AXES-RUN]')?.dataset }, say: q('[data-el=MC-AXES-SAY]')?.textContent,
        g1: [...document.querySelectorAll('[data-el=MC-AXES-NEXT1] [data-from]')].map((e) => [e.dataset.from, e.dataset.to, e.dataset.count, e.dataset.thin, e.textContent]), g5: [...document.querySelectorAll('[data-el=MC-AXES-NEXT5] [data-from]')].map((e) => [e.dataset.from, e.dataset.to, e.dataset.count, e.dataset.thin, e.textContent]),
        stop: { ...q('[data-el=MC-AXES-STOP]')?.dataset }, stopText: q('[data-el=MC-AXES-STOP]')?.textContent, feed: q('[data-el=MC-INDEX-FEED]')?.textContent, hold: q('[data-el=MC-HOLDC] [data-el=DATA-DATE]')?.textContent }; });
    check(v.order[0] === 'MC-FRESH' && v.order[1] === 'MC-AXES' && v.order[2] === 'MC-BREADTHC', 'MARKET: the fresh card first, the axes card beside it, then the older nightly cards (nothing removed)', v.order);
    check(v.title === `The market on ${dS(t.date)}: ${t.state}, ${t.run.sessions} sessions in a row`, 'MARKET: title = today.date, state, run length', v.title);
    check(Number(v.line.n) === H.breadth_50d_pct.length && eq(v.line.last, t.breadth_50d_pct) && v.line.firstDate === H.date[0] && v.line.lastDate === H.date[H.date.length - 1], 'MARKET: breadth line = history (all sessions, first and last date, last value)', v.line);
    const sx = { breadth: [t.breadth_50d_pct, `${t.breadth_50d_pct.toFixed(1)}%`], chg5: [t.breadth_change_5_sessions_pts, sg(t.breadth_change_5_sessions_pts)], chg20: [t.breadth_change_20_sessions_pts, sg(t.breadth_change_20_sessions_pts)], a20: [t.above_20d_pct, `${t.above_20d_pct.toFixed(1)}%`], a200: [t.above_200d_pct, t.above_200d_pct == null ? '–' : `${t.above_200d_pct.toFixed(1)}%`] };
    check(v.stats.length === 5 && v.stats.every(([k, d, txt]) => eq(d, sx[k][0]) && txt === sx[k][1]), 'MARKET: five tiles (breadth, change over 5 and 20 sessions, above 20-day, above 200-day) = today', v.stats);
    check(eq(v.adv.adv, t.advancers) && eq(v.adv.dec, t.decliners) && eq(v.adv.unc, t.unchanged) && v.advText.includes(`${t.advancers} up`) && v.advText.includes(`${t.decliners} down`), 'MARKET: advancers / decliners split bar = today', v.adv);
    check(eq(v.hl.hi, t.new_52w_highs) && eq(v.hl.lo, t.new_52w_lows), 'MARKET: new highs vs lows = today', v.hl);
    const e60 = H.explosive_days.slice(-60).filter((x) => typeof x === 'number');
    check(eq(v.ex.v, t.explosive_days) && eq(v.ex.min, Math.min(...e60)) && eq(v.ex.max, Math.max(...e60)), 'MARKET: explosive days and its 60-session range = today / history', v.ex);
    check(v.bk.length === 3 && v.bk.every(([k, a, b5, c20, txt]) => { const B = t.turnover_buckets[k]; return eq(a, B.ret_1d_pct) && eq(b5, B.ret_5d_pct) && eq(c20, B.ret_20d_pct) && txt.join('|') === [B.ret_1d_pct, B.ret_5d_pct, B.ret_20d_pct].map((x) => `${sg(x)}%`).join('|'); }) && /turnover rank, not index membership/.test(v.bkLabel), 'MARKET: three turnover buckets x 1/5/20 sessions = today, labelled "by turnover rank, not index membership"', v.bk);
    const m = AX.market, rl = m.run_lengths[m.current_run.state];
    check(eq(v.run.median, rl.median) && eq(v.run.q1, rl.q1) && eq(v.run.q3, rl.q3) && eq(v.run.now, m.current_run.sessions) && eq(v.run.runs, rl.runs), 'MARKET: run-length strip = stock_axes market.run_lengths for the current state, current run marked', v.run);
    check(v.say.includes(`usually last about ${m.current_run.median_past_run} sessions`) && v.say.includes(`${m.current_run.of_those_went_longer} of the ${m.current_run.past_runs_that_reached_this_length}`), 'MARKET: "how long this state usually lasts" sentence = current_run', v.say);
    const gridOk = (cells, T) => cells.length === 9 && cells.every(([f, to, n, thin, txt]) => eq(n, T[f].to[to].count) && thin === (T[f].to[to].thin ? '1' : '0') && txt === String(T[f].to[to].count));
    check(gridOk(v.g1, m.next_session), 'MARKET: next-session 3x3 grid counts and thin cells = stock_axes', v.g1);
    check(gridOk(v.g5, m.ahead_5_sessions), 'MARKET: 5-session 3x3 grid counts and thin cells = stock_axes', v.g5);
    const st = m.stop_trust;
    check(eq(v.stop.hit, st.hit_within_3_pct) && eq(v.stop.q1, st.normal.q1_pct) && eq(v.stop.q3, st.normal.q3_pct) && v.stopText.includes(`hit ${Math.round(st.hit_within_3_pct)} of 100 times`) && v.stopText.includes(st.word) && /Day-to-day noise only, nothing tested\.$/.test(v.stopText.trim()), 'MARKET: market stop reading = stop_trust (hit share, usual range, word) as one sentence ending "Noise, not an edge."', v.stopText);
    check(v.feed === `index feed last updated ${dS(DD.index_feed)}` && /older than prices/.test(v.hold || ''), 'MARKET: the Nifty-based mood card keeps its 8 Nov chip and says "index feed last updated <date>"', [v.feed, v.hold]);
    check(errs.length === 0, 'MARKET: no page error', errs); await c.close(); }

  // ---- TODAY movers, all four views
  { const { c, p, errs } = await open('today'); const S = MV.stocks, L = MV.lists;
    const order = await p.evaluate(() => [...document.querySelectorAll('main .dc-grid > .dc-card')].slice(0, 2).map((e) => e.dataset.el));
    check(order[0] === 'TC-FRESH' && order[1] === 'TC-MOVESC', 'TODAY: movers card first, the older movers card after it', order);
    const ttl = await p.textContent('[data-el=TC-FRESH] h2');
    check(ttl === `Movers on ${dS(MV._meta.session)}: ${MV.counts.explosive} explosive days, ${MV.counts.volume} stocks on 2x volume`, 'TODAY: title counts = cloud_movers counts', ttl);
    const ex = await p.evaluate(() => [...document.querySelectorAll('[data-el=TC-FRESH-EXPL] [data-sym]')].map((e) => [e.dataset.sym, e.textContent]));
    check(JSON.stringify(ex.map((x) => x[0])) === JSON.stringify(L.explosive.names.slice(0, 12)) && ex.every(([s, t]) => t.endsWith(`${sg(S[s].ret_pct)}% today`)), 'TODAY: explosive names and moves = lists.explosive', ex);
    const VIEWS = { 'Up and down': [['gainers_normal_days', 8, 'normal_days'], ['losers_normal_days', 8, 'normal_days']], Volume: [['volume', 12, 'vol_x']], Delivery: [['delivery', 12, 'deliv_x']], Gaps: [['gap_up', 8, 'gap_pct'], ['gap_down', 8, 'gap_pct']] };
    let rowsChecked = 0;
    for (const [btn, spec] of Object.entries(VIEWS)) {
      await p.click(`[data-el=TC-FRESH] .dc-seg button:text-is("${btn}")`); await p.waitForTimeout(250);
      const rows = await p.evaluate(() => [...document.querySelectorAll('[data-el=TC-FRESH-LIST] .fz-li')].map((e) => ({ list: e.dataset.list, sym: e.dataset.sym, v: e.dataset.v, tag: e.querySelector('[data-el=FR-PLAYBOOK]')?.textContent ?? null, text: e.querySelector('.fz-li-v').textContent })));
      const exp = spec.flatMap(([k, n, f]) => L[k].names.slice(0, n).filter((s) => typeof S[s]?.[f] === 'number').map((s) => ({ list: k, sym: s, v: S[s][f] })));
      const ok = rows.length === exp.length && rows.every((r, i) => r.list === exp[i].list && r.sym === exp[i].sym && eq(r.v, exp[i].v) && (r.tag ?? null) === (S[r.sym].playbook_name ?? null) && (r.tag == null || r.tag === PB.get(r.sym)));
      rowsChecked += rows.length;
      check(ok, `TODAY "${btn}": ${rows.length} rows = the lists in file order, value = the stock's field, playbook tag = poly_read.json's playbook name`, rows.slice(0, 3).concat(exp.slice(0, 3)));
    }
    const face = await p.evaluate(() => document.querySelector('[data-el=TC-FRESH]').textContent);
    check(!/poly_tier|EDGE|LEAD|NONE/.test(face), 'TODAY: no tier code on the movers card (poly_tier not read)', null);
    check(errs.length === 0, 'TODAY: no page error', errs); await c.close(); }

  // ---- MAP and RADAR groups, all four levels
  for (const [route, el, first] of [['map', 'PC-FRESH', 'sector'], ['radar', 'RC-FRESH', 'theme']]) {
    const { c, p, errs } = await open(route);
    const order = await p.evaluate(() => [...document.querySelectorAll('main .dc-grid > .dc-card')].slice(0, 2).map((e) => e.dataset.el));
    check(order[0] === el, `${route.toUpperCase()}: groups card first, above the older group visuals`, order);
    for (const [lv, btn] of [['sector', 'Sectors'], ['industry', 'Industries'], ['sub_industry', 'Sub-industries'], ['theme', 'Themes']]) {
      await p.click(`[data-el=${el}] .dc-seg button:text-is("${btn}")`); await p.waitForTimeout(250);
      const v = await p.evaluate((el) => ({ lv: document.querySelector(`[data-el=${el}-ROWS]`)?.dataset.level, rows: [...document.querySelectorAll(`[data-el=${el}-ROWS] [data-name]`)].map((e) => ({ name: e.dataset.name, rank: e.dataset.rank, r20: e.dataset.r20, a50: e.dataset.a50, rc5: e.dataset.rc5, txt: e.querySelector('.fz-gr-b b').textContent })), sub: document.querySelector(`[data-el=${el}] .dc-sub`)?.textContent }), el);
      const R = CG.levels[lv].rows.filter((r) => typeof r.rank === 'number').sort((a, b) => a.rank - b.rank).slice(0, 12);
      const ok = v.lv === lv && v.rows.length === R.length && v.rows.every((r, i) => r.name === R[i].name && eq(r.rank, R[i].rank) && eq(r.r20, R[i].ret_20d_pct) && eq(r.a50, R[i].above_50d_pct) && eq(r.rc5, R[i].rank_change_5) && r.txt === `${sg(R[i].ret_20d_pct)}%`);
      const mem = CG.levels[lv].taxonomy_date ?? CG.levels[lv].membership_as_of ?? CG.levels[lv].as_of ?? CG._meta.membership?.taxonomy_date;
      check(ok && v.sub.includes(`group membership as of ${dS(mem)}`), `${route.toUpperCase()} ${lv}: ${v.rows.length} ranked rows (rank, 20-session return, share above 50-day, rank change) = cloud_groups; membership date shown`, [v.rows.slice(0, 2), R.slice(0, 2).map((r) => r.name), v.sub]);
    }
    check(errs.length === 0, `${route.toUpperCase()}: no page error`, errs); await c.close();
  }

  // ---- COMMAND and TONIGHT buying footprints
  for (const [route, el, n] of [['command', 'CC-FRESH', 12], ['tonight', 'TN-FRESH', 8]]) {
    const { c, p, errs } = await open(route);
    const route_ = route; const v = await p.evaluate((el) => ({ head: [...document.querySelectorAll(`[data-el=${el}-ROWS] .fz-bh`)].map((e) => [e.dataset.sign, e.dataset.count]), rows: [...document.querySelectorAll(`[data-el=${el}-ROWS] .fz-br[data-sym]`)].map((e) => ({ sym: e.dataset.sym, n: e.dataset.n, on: [...e.querySelectorAll('.fz-cell')].map((x) => x.classList.contains('is-on') ? x.dataset.sign : null).filter(Boolean) })), not: document.querySelector(`[data-el=${el}-NOT]`)?.textContent, notTitle: document.querySelector(`[data-el=${el}-NOT]`)?.getAttribute('title'), title: document.querySelector(`[data-el=${el}] h2`)?.textContent, beside: document.querySelector(`[data-el=${el}]`)?.nextElementSibling?.dataset.el }), el);
    const R = CB.rows.slice(0, n);
    check(v.head.length === 6 && v.head.every(([k, cnt]) => eq(cnt, CB.counts[k])), `${route.toUpperCase()}: six sign columns with their counts = cloud_buyers.counts`, v.head);
    check(v.rows.length === R.length && v.rows.every((r, i) => r.sym === R[i].sym && eq(r.n, R[i].n_signs) && JSON.stringify(r.on.slice().sort()) === JSON.stringify(R[i].signs.slice().sort())), `${route.toUpperCase()}: first ${n} rows in file order (most signs first), lit squares = signs`, [v.rows.slice(0, 2), R.slice(0, 2)]);
    check(v.not === CB._meta.what_this_is_not.replace(/\s*Not [a-z_]+\.json\.?\s*$/, '').trim() && v.notTitle === CB._meta.what_this_is_not && /deals/.test(v.not) && /insider/.test(v.not) && /shareholding/.test(v.not) && v.title.includes(`${CB.rows.length} stocks show at least one sign`), `${route.toUpperCase()}: the what-this-is-not sentence (no deals, insider or shareholding) and the row count`, [v.not, v.title]);
    check(await p.evaluate(([el, other]) => { const c = document.querySelector(`[data-el=${el}]`), n = document.querySelector(`[data-el=${other}]`); return !!c && !!n && !!(c.compareDocumentPosition(n) & 4) && !!c.closest('[data-el$=SEC-FRESH]'); }, [el, route === 'command' ? 'CC-RANKED' : 'TN-BUYERS']).catch(() => false), `${route.toUpperCase()}: in the "Latest prices" section, above the older big-buyers card`, null);
    check(errs.length === 0, `${route.toUpperCase()}: no page error`, errs); await c.close();
  }

  // ---- IPO listings, both views
  { const { c, p, errs } = await open('ipo');
    for (const [btn, liq] of [['all', false], ['liquid', true]]) {
      await p.click(`[data-el=IC-FRESH] .fz-tog button[data-view=${btn}]`); await p.waitForTimeout(250);
      const rows = await p.evaluate(() => [...document.querySelectorAll('[data-el=IC-FRESH-ROWS] .fz-lr[data-sym]')].map((e) => ({ ...e.dataset, flag: !!e.querySelector('[data-el=IC-FRESH-FLAG]'), flagText: e.querySelector('[data-el=IC-FRESH-FLAG]')?.textContent })));
      const R = CL.rows.filter((r) => !liq || r.liquid_today).slice().sort((a, b) => a.sessions_since - b.sessions_since).slice(0, 12);
      check(rows.length === R.length && rows.every((r, i) => r.sym === R[i].sym && eq(r.since, R[i].sessions_since) && eq(r.fromHigh, R[i].pct_from_high) && eq(r.depth, R[i].base_depth_pct) && eq(r.base, R[i].base_sessions) && eq(r.volx, R[i].vol_x_post_listing) && r.flag === (R[i].listing_flags.length > 0) && (!r.flag || r.flagText === 'first seen in the daily files')), `IPO "${btn}": ${rows.length} newest listings = cloud_listings (sessions, from high, base depth and length, volume x, flags worded "first seen in the daily files")`, [rows.slice(0, 2), R.slice(0, 2).map((r) => r.sym)]);
    }
    check(errs.length === 0, 'IPO: no page error', errs); await c.close(); }

  // ---- Stock workbench panel, three names with a plan
  { const syms = Object.entries(AX.rows).filter(([, r]) => r.sizing?.profiles).slice(0, 3).map(([s]) => s);
    for (const s of syms) {
      const { c, p, errs } = await open('stock/' + s); const r = AX.rows[s];
      const v = await p.evaluate(() => ({ strips: [...document.querySelectorAll('[data-el=ST-AXES] .fz-strip')].map((e) => [e.dataset.axis, e.dataset.v, e.dataset.ref]), sz: [...document.querySelectorAll('[data-el=ST-SIZING] td')].map((e) => [e.dataset.profile, e.dataset.k, e.textContent, e.dataset.v ?? null]), heads: [...document.querySelectorAll('[data-el=ST-SIZING] thead th')].map((e) => e.textContent) }));
      const exS = { rs: [r.rs_velocity?.now, r.rs_velocity?.then], stop: [r.stop_trust?.hit_within_3_pct, r.stop_trust?.liquid_median_pct], vol: [r.garch?.status === 'ok' ? r.garch.pctile_own_250 : null, null], cost: [r.dvwap120?.close_vs_pct, 0] };
      const okS = v.strips.filter(([k]) => exS[k]).every(([k, a, b2]) => eq(a, exS[k][0]) && eq(b2, exS[k][1])) && v.strips.length === 6;
      const inr = (x) => Math.round(x).toLocaleString('en-IN');
      const okZ = v.sz.length === 9 && v.sz.every(([pf, k, t, bind]) => { const P = r.sizing.profiles[pf]; return k === 'shares' ? t === inr(P[0]) : k === 'rupees' ? t === `₹${inr(P[1])}` : bind === P[3]; }) && ['ULTRA_HIGH', 'STANDARD_1PCT', 'SHADOW_0_5PCT'].every((n) => v.heads.some((h) => h.startsWith(n)));
      check(okS && okZ, `STOCK ${s}: six axis strips at the file's values, three sizing columns (spec names) = shares, rupees, binding cap`, [v.strips, v.sz.slice(0, 3)]);
      check(errs.length === 0, `STOCK ${s}: no page error`, errs); await c.close();
    }
  }

  // ---- Tonight's read: the run line
  { const { c, p, errs } = await open('read'); const m = AX.market.current_run;
    const t = await p.evaluate(() => { const e = document.querySelector('[data-el=RD-MARKET] [data-el=RD-RUNLINE]'); return e ? [e.textContent, e.getAttribute('title')] : null; });
    check(!!t && t[0] === `Usually lasts ${m.median_past_run} sessions.` && t[1].startsWith(`${m.state[0].toUpperCase()}${m.state.slice(1)} spells usually last about ${m.median_past_run} sessions; this one is at ${m.sessions}, and ${m.of_those_went_longer} of the ${m.past_runs_that_reached_this_length} that got this far went longer.`) && t[1].includes(AX.market.sentence), "TONIGHT'S READ: one short line under the market block = stock_axes current_run median; the full sentence and the file's own sentence on hover", t);
    check(errs.length === 0, "TONIGHT'S READ: no page error", errs); await c.close(); }

  // ================= sections (coordinator gate, 15 Nov): fresh first, nightly after, dated headers, sub-line leads with the fresh fact =================
  { const M_ = CM.today, C_ = MV.counts, cap = (x) => x.charAt(0).toUpperCase() + x.slice(1);
    const grp = (lv, w) => { const R = CG.levels[lv].rows.filter((r) => typeof r.rank === 'number').sort((a, b) => a.rank - b.rank); return `${dS(CG._meta.session)}: ${R[0].name} the strongest ${w} over 20 sessions (${sg(R[0].ret_20d_pct)}%), ${R[R.length - 1].name} the weakest (${sg(R[R.length - 1].ret_20d_pct)}%)`; };
    const ST = J('stalk.json');
    const LEAD = {
      market: ['MC', `${cap(M_.state)} on ${dS(M_.date)}: ${M_.breadth_50d_pct.toFixed(1)}% of liquid stocks above their 50-day average, ${M_.run.sessions} sessions in a row`],
      today: ['TC', `${dS(MV._meta.session)}: ${C_.explosive} explosive days, ${C_.volume} stocks on 2x volume; ${C_.gainers} rose, ${C_.losers} fell`],
      map: ['PC', grp('sector', 'sector')], radar: ['RC', grp('theme', 'theme')],
      command: ['CC', `${dS(CB._meta.session)}: ${CB.rows.length} stocks show a buying footprint in the daily file; ${CB.counts.tape_presence_2of3} show 2 of 3 tape parts`],
      tonight: ['TN', `${dS(CB._meta.session)}: ${CB.rows.length} stocks show a buying footprint in the daily file; ${CB.counts.tape_presence_2of3} show 2 of 3 tape parts`],
      ipo: ['IC', `${dS(CL._meta.session)}: ${CL.count} stocks first seen in the daily files over the last ${CL._meta.window_sessions} sessions; ${CL.rows.filter((r) => r.sessions_since < 10).length} in the last 10`],
      desk: ['DC', `${dS(ST._meta.session)}: ${ST.stocks.length} strong stocks still under their trigger; ${(ST.fired || []).filter((x) => x.sessions_ago === 0).length} fired on the close stalk list and paper trades →`],
      flow: ['FC', null], ep: ['EC', null], setups: ['SC', null], holdings: ['HC', null], lab: ['LC', null] };
    const OLD = { market: ['MC-HEAD', 'MC-META', 'MC-RIBBON', 'MC-TILES'], today: ['TC-HEAD', 'TC-META', 'TC-RIBBON', 'TC-TILES'], map: ['PC-HERO', 'PC-META', 'PC-RIBBON', 'PC-TILES'], radar: ['RC-HERO', 'RC-META', 'RC-RIBBON', 'RC-TILES'],
      command: ['CC-HERO', 'CC-META', 'CC-RIBBON', 'CC-TILES'], tonight: ['TN-META', 'TN-RIBBON', 'TN-TILES'], ipo: ['IC-ANSWER', 'IC-META', 'IC-RIBBON', 'IC-TILES'], desk: ['DC-META', 'DC-RIBBON', 'DC-TILES'],
      flow: ['FC-RIBBON', 'FC-TILES'], ep: ['EC-RIBBON', 'EC-TILES'], setups: ['SC-RIBBON', 'SC-TILES'], holdings: ['HC-RIBBON', 'HC-TILES'], lab: ['LC-RIBBON', 'LC-TILES'] };
    const FRESH_HON = ['market', 'today', 'map', 'radar', 'command', 'tonight', 'ipo', 'desk'];
    for (const [route, [pre, lead]] of Object.entries(LEAD)) for (const w of route === 'market' ? [1600, 390] : [1600]) {
      const { c, p, errs } = await open(route, w);
      const v = await p.evaluate(([pre, OLD]) => { const q = (s) => document.querySelector(s), main = q('main.dc');
        const sf = q(`[data-el=${pre}-SEC-FRESH]`) || q('[data-el=DC-SEC-FRESH]'), sn = q(`[data-el=${pre}-SEC-NIGHTLY]`), top = q(`[data-el=${pre}-TOP]`);
        const head = (sec) => sec ? (sec.matches('.dd-sec') ? sec : sec.querySelector(':scope > .dd-sec')) : null, hf = head(sf), hn = head(sn);
        // first visible text of "13 Nov" and of "8 Nov" inside the page (masthead and honesty line excluded), in reading order
        const first = (re) => { const tw = document.createTreeWalker(main, NodeFilter.SHOW_TEXT); for (let t = tw.nextNode(); t; t = tw.nextNode()) { if (!re.test(t.textContent) || !t.parentElement.getClientRects().length) continue; const r = document.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect(); if (b.width < 1) continue; return [Math.round(b.top + scrollY), Math.round(b.left), t.textContent.trim().slice(0, 50)]; } return null; };
        return { h1: top ? top.querySelector('h1')?.textContent : null, h1n: [...main.querySelectorAll('h1')].filter((h) => !h.closest('[data-el$=-MORE]')).length, lead: q(`[data-el=${pre}-LEAD]`)?.textContent ?? null,
          fresh: hf ? [hf.dataset.date, hf.textContent] : null, night: hn ? [hn.dataset.date, hn.textContent, getComputedStyle(hn).display] : null,
          order: sf && sn ? !!(sf.compareDocumentPosition(sn) & 4) : null, topFirst: top && (sn || sf) ? !!(top.compareDocumentPosition(sn || sf) & 4) : false,
          oldIn: OLD.map((id) => [id, !!q(`[data-el=${id}]`), !!(sn && sn.contains(q(`[data-el=${id}]`)))]), tiles: sn ? sn.querySelectorAll('.dc-tiles > .dc-tile').length : 0,
          freshCards: sf && sf.matches('section') ? [...sf.querySelectorAll('.dc-card[data-el]')].map((e) => e.dataset.el) : [],
          hon: q('[data-hon]')?.textContent ?? '', d13: first(/\b13 Nov\b/), d8: first(/\b8 Nov\b/) }; }, [pre, OLD[route]]);
      const T = `${route}@${w}`, nd = DD.nightly, older = nd < DD.prices;
      check(v.h1n === 1 && !!v.h1 && v.topFirst, `${T}: one H1, in the page head above both sections`, [v.h1n, v.h1]);
      if (lead) check(v.lead === lead, `${T}: page sub-line leads with the fresh fact from its payload`, [v.lead, lead]);
      if (lead && route !== 'desk') check(!!v.fresh && v.fresh[0] === DD.prices && v.fresh[1].startsWith(`Latest prices · ${dS(DD.prices)}`) && v.order === true && v.freshCards.length > 0 && v.freshCards.every((e) => (CARD_SRC[e] || [])[0] && fileDate(CARD_SRC[e][0]) === DD.prices), `${T}: "Latest prices · ${dS(DD.prices)}" section first, holding only cards dated ${dS(DD.prices)} (${v.freshCards.join(', ')})`, [v.fresh, v.order, v.freshCards]);
      if (route === 'lab') check(!!v.fresh && v.fresh[0] === DD.studies && v.fresh[1].startsWith(`Latest studies · ${dS(DD.studies)}`) && v.order === true, `${T}: "Latest studies" section (findings) above the nightly section`, v.fresh);
      check(!!v.night && v.night[0] === nd && v.night[1].includes(`Nightly view · ${dS(nd)}${older ? ' (older than prices)' : ''}`) && v.night[1].includes(`On these cards ‘today’ means ${dS(nd)}`) && v.night[2] !== 'none', `${T}: "Nightly view · ${dS(nd)}" header, visible, says what 'today' means`, v.night);
      check(v.oldIn.every((x) => x[1] && x[2]) && v.tiles === (route === 'lab' ? 5 : 6), `${T}: the old sub-line, mood strip and all ${route === 'lab' ? 5 : 6} tiles are still there, inside the nightly section`, [v.oldIn, v.tiles]);
      if (FRESH_HON.includes(route)) check(v.hon.includes(`Data as of prices ${dS(DD.prices)} · nightly ${dS(DD.nightly)}.`), `${T}: honesty line says "prices ${dS(DD.prices)} · nightly ${dS(DD.nightly)}"`, v.hon.slice(0, 160));
      if (lead) check(!!v.d13 && (!v.d8 || v.d13[0] < v.d8[0] || (v.d13[0] === v.d8[0] && v.d13[1] < v.d8[1])), `${T}: on the page, "${dS(DD.prices)}" is read before "${dS(nd)}"`, [v.d13, v.d8]);
      check(errs.length === 0, `${T}: no page error`, errs.slice(0, 2)); await c.close();
    }
    // Tonight's read: the newest date first too
    const { c, p } = await open('read'); const r = await p.evaluate(() => { const m = document.querySelector('main.dc'), t = m.innerText; return [t.indexOf('13 Nov'), t.indexOf('8 Nov')]; });
    check(r[0] >= 0 && (r[1] < 0 || r[0] < r[1]), "TONIGHT'S READ: 13 Nov is read before any 8 Nov", r); await c.close();
  }

  // ---- words: no verdict word, face size
  { const faces = [];
    for (const [route, els] of [['market', ['MC-FRESH', 'MC-AXES']], ['today', ['TC-FRESH']], ['map', ['PC-FRESH']], ['radar', ['RC-FRESH']], ['command', ['CC-FRESH']], ['tonight', ['TN-FRESH']], ['ipo', ['IC-FRESH']], ['stock/' + Object.keys(AX.rows)[0], ['ST-AXES']]]) {
      const { c, p } = await open(route);
      for (const el of els) {
        const f = await p.evaluate((el) => { const card = document.querySelector(`[data-el=${el}]`); if (!card) return null; const k = card.cloneNode(true);
          const all = k.textContent.replace(/\s+/g, ' ');
          k.querySelectorAll('[data-sym], [role=table], .fz-gr, .fz-lr, .fz-br, .fz-sz, .dd-chip, .fz-bk-r, .fz-strip, .fz-run-a, .fz-bl-y, .fz-grid-t').forEach((x) => x.remove());
          const face = k.textContent.replace(/\s+/g, ' ').trim(); return { all, face, words: face.split(' ').filter((w) => /[A-Za-z]/.test(w)).length }; }, el);
        faces.push([el, f?.words]);
        check(!!f && !VERDICT.test(f.all), `${el}: descriptive card, no verdict word (edge, works, proven, made money, beats random, no advantage)`, f && (f.all.match(VERDICT) || [])[0]);
      }
      await c.close();
    }
    console.log('face words (title, sub, labels, sentences; name rows and number cells excluded):', JSON.stringify(faces));
    check(faces.every(([, w]) => typeof w === 'number' && w <= 75), 'every new card face at most 75 words (target ~60; per-card counts printed above)', faces);
  }

  // ---- card inventory written for the record
  if (OUT) { fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(path.join(OUT, 'fresh_cards_seen.json'), JSON.stringify({ seenCards, CARD_SRC }, null, 1)); }
  const unseen = Object.keys(CARD_SRC).filter((k) => !Object.values(seenCards).flat().includes(k));
  console.log('cards in the map not rendered on a default load (conditional cards):', unseen.join(', ') || 'none');
  await b.close();
  console.log(`\n${pass} passed, ${fail} failed`); if (fail) console.log('FAILED: ' + fails.join(' | '));
  process.exit(fail ? 1 : 0);
})();

// the chips the app should draw for one stock (web/src/views/clean/FreshCards.tsx axisChips), rebuilt from the file
function expChips(r) {
  if (!r) return null; const out = [];
  const f1 = (v, d = 1) => (typeof v === 'number' ? v.toFixed(d) : '–');
  const L4 = (/\b(leading|middle|lagging)$/.exec(r.backdrop?.layers?.L4 ?? '') || [])[1];
  const GW = { compressed: 'moves compressed', normal: 'moves normal', expanded: 'moves expanded' }, BW = { UP_BASE: 'up-base', DOWN_BASE: 'down-base' };
  if (r.rs_velocity?.word) out.push(['rs', r.rs_velocity.word, `strength ${r.rs_velocity.word}`]);
  if (r.base?.label && BW[r.base.label]) out.push(['base', r.base.label, BW[r.base.label]]);
  if (r.garch?.status === 'ok' && r.garch.word) out.push(['vol', r.garch.word, GW[r.garch.word] ?? r.garch.word]);
  if (r.stop_trust?.word && typeof r.stop_trust.hit_within_3_pct === 'number') out.push(['stop', r.stop_trust.word, `tight stop ${r.stop_trust.word === 'coin-flip' ? 'a coin-flip' : r.stop_trust.word}: ${Math.round(r.stop_trust.hit_within_3_pct)} of 100 hit within 3 sessions`]);
  if (typeof r.dvwap120?.close_vs_pct === 'number') out.push(['cost', String(r.dvwap120.close_vs_pct), `${f1(Math.abs(r.dvwap120.close_vs_pct))}% ${r.dvwap120.close_vs_pct >= 0 ? 'above' : 'below'} delivery cost`]);
  if (L4) out.push(['group', L4, `group ${L4}`]);
  return out;
}
