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
// WAVE 3 (16 Nov 2026, attr-satmaps-cloud-screens-wave3-20261116-099) adds: the MBI-EM card on MARKET (state, score, warning, seven gauges
//  with zone colours, 250-session strip on the breadth chart's time axis), the transition sentence and the stop word's rule hover, the
//  activity-surges list on TODAY, the pace (Mswing vs market) and surge chips on every sampled stock with the six-chip row budget, the
//  backdrop line on the face of COMMAND and SETUPS rows, the sizing table in COMMAND's stock drawer, the weekly base label on the stock card,
//  the "+ older inputs" marks, and the fresh-copy loader (lib/freshData) both ways by route interception (data_fresh present / absent).
//  Dates are fresh-aware: a card reading one of the seven payloads with a newer copy in web/public/data_fresh/ carries that copy's date.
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
const TS = J('tool_signals_daily.json');
// ---- the fresh cloud copies (web/public/data_fresh/, git-ignored) and the loader's rule (web/src/lib/freshData.ts)
const FRESH_ROOT = path.join(ROOT, 'web/public/data_fresh');
const JF = (f) => { try { return JSON.parse(fs.readFileSync(path.join(FRESH_ROOT, f), 'utf8')); } catch (e) { return null; } };
const s10 = (v) => (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v) ? v.slice(0, 10) : null);
const dateIn = (j) => { if (!j || typeof j !== 'object') return null; const m = j._meta ?? j.meta; return s10(m?.as_of) ?? s10(j.session) ?? s10(j.asof) ?? s10(j.as_of) ?? s10(j.latestSession) ?? s10(m?.session) ?? null; };
const staleIn = (j) => { const out = []; for (const k of ['_meta', '_cloud', 'meta']) { const v = j?.[k]?.inputs_stale; if (Array.isArray(v)) for (const x of v) if (x && typeof x === 'object' && !out.some((y) => y.id === (x.id ?? 'input'))) out.push({ id: x.id ?? 'input', as_of: s10(x.as_of) }); } return out; };
const FRESH7 = ['member_history.json', 'rs_quality.json', 'features.json', 'kalman.json', 'cluster_radar.json', 'alerts.json', 'footprint/'];
const freshDoc = (f) => (f === 'footprint/' ? JF('footprint/_index.json') : JF(f));
const freshDate = (f) => { const d = dateIn(freshDoc(f)), n = DD?.files?.[f] ?? null; return d && (!n || d > n) ? d : null; };
const FRESH_ON = FRESH7.filter((f) => freshDate(f));
/** the date a card chip must show for a payload: the fresh copy's when the loader reads it, '<file>@nightly' = the nightly file on purpose,
 *  a payload data_dates.json does not list yet (tool_signals_daily.json) = its own _meta.session */
const fileDate = (f, noFresh = false) => { if (f.endsWith('@nightly')) return DD?.files?.[f.slice(0, -8)] ?? null; if (!noFresh && FRESH7.includes(f) && freshDate(f)) return freshDate(f);
  if (DD?.files && f in DD.files) return DD.files[f] ?? null; if (f === 'tool_signals_daily.json') return TS?._meta?.session ?? null; return null; };
const staleOf = (src, noFresh = false) => { const out = []; for (const f of src) if (!noFresh && FRESH7.includes(f) && freshDate(f)) for (const x of staleIn(freshDoc(f))) if (!out.some((y) => y.id === x.id)) out.push(x); return out; };
console.log(`fresh cloud copies in use (newer than the nightly file): ${FRESH_ON.map((f) => `${f} ${freshDate(f)}`).join(' · ') || 'none'}`);
console.log(`tool_signals_daily.json in data_dates.json: ${DD?.files && 'tool_signals_daily.json' in DD.files ? 'yes' : 'NO: the chip reads the payload\'s own _meta.session; the dates builder must add it'}`);
console.log('card -> payload -> date (from ' + path.relative(ROOT, SRC_FILE) + ' and data_dates.json):');
for (const [el, s] of Object.entries(CARD_SRC)) console.log(`  ${el.padEnd(17)} ${s.map((f) => `${f} ${fileDate(f) ?? 'none'}`).join(' · ')}`);
check(Object.keys(CARD_SRC).length > 90 && DD && CM && MV && CG && CB && CL && AX && PR && TS, `card map parsed (${Object.keys(CARD_SRC).length} cards) and all nine payloads read (with tool_signals_daily.json)`, Object.keys(CARD_SRC).length);

const ROUTES = ['market', 'today', 'map', 'radar', 'flow', 'read', 'desk', 'tonight', 'command', 'setups', 'ep', 'ipo', 'stock', 'holdings', 'lab', 'paper'];
const ROOTEL = { desk: 'DC', tonight: 'TN', market: 'MC', today: 'TC', map: 'PC', radar: 'RC', command: 'CC', flow: 'FC', ep: 'EC', ipo: 'IC', setups: 'SC', holdings: 'HC', lab: 'LC', read: 'RD', stock: 'ST', paper: 'PP' };
const NEW = ['MC-FRESH', 'MC-AXES', 'MC-MBI', 'TC-FRESH', 'TC-SURGE', 'PC-FRESH', 'RC-FRESH', 'CC-FRESH', 'TN-FRESH', 'IC-FRESH', 'ST-AXES'];
const VERDICT = /\b(edge|edges|works|work|proven|made money|beats random|no advantage|winner|loser|buy signal)\b/i;

(async () => {
  const b = await chromium.launch();
  const open = async (route, w = 1600, noFresh = false) => {
    const c = await b.newContext({ viewport: { width: w, height: 1000 } }); const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
    if (noFresh) await p.route('**/data_fresh/**', (r) => r.fulfill({ status: 404, contentType: 'text/plain', body: 'not here' }));
    await p.goto(`${BASE}/?desk=clean#${route}`, { waitUntil: 'load' });
    await p.waitForSelector(`main[data-el=${ROOTEL[route.split('/')[0]]}]`, { timeout: 30000 }).catch(() => {});
    await p.waitForFunction(() => /prices/.test(document.querySelector('[data-el=G-DATE]')?.textContent || ''), null, { timeout: 20000 }).catch(() => {});
    // wait for every chip to have its date and the new cards to finish loading
    await p.waitForFunction(() => [...document.querySelectorAll('[data-el=DATA-DATE]')].every((c) => c.textContent !== '…') && !document.querySelector('.dc-card [aria-busy=true]'), null, { timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(800);
    return { c, p, errs };
  };
  const pill = `prices ${dS(DD.prices)} · nightly ${dS(DD.nightly)}`;
  const seenCards = {}; let axisSampled = 0; const axisBad = [], chipBudget = [], toolSampled = new Set(), surgeSampled = new Set();

  for (const route of ROUTES) {
    const { c, p, errs } = await open(route);
    // ---- masthead pill
    const g = await p.evaluate(() => { const e = document.querySelector('[data-el=G-DATE]'); return e ? [e.textContent.trim(), e.getAttribute('title') || ''] : null; });
    check(g && g[0] === pill && g[1].includes(`studies ${dS(DD.studies)}`) && g[1].includes(`index feed ${dS(DD.index_feed)}`) && /filings: results/.test(g[1]), `${route}: masthead pill "${pill}", hover names studies, index feed and filings`, g);
    // ---- every card has its chip
    const cards = await p.evaluate(() => [...document.querySelectorAll('.dc-card[data-el]')].map((s) => { const h = s.querySelector(':scope > .dc-card-h'); const ch = h && (h.querySelector(':scope > [data-el=DATA-DATE]') || h.querySelector(':scope > .dd-wrap > [data-el=DATA-DATE]'));
      const parts = h ? [...h.querySelectorAll('[data-el=DATA-DATE-PART]')].map((x) => [x.dataset.src, x.dataset.date, x.textContent.trim()]) : [];
      const st = h ? h.querySelector('[data-el=DATA-STALE]') : null;
      return { el: s.dataset.el, chip: ch ? { src: ch.dataset.src, date: ch.dataset.date, older: ch.dataset.older, text: ch.textContent.trim(), cls: ch.className, color: getComputedStyle(ch).color, fresh: ch.dataset.fresh } : null, parts, stale: st ? [st.dataset.stale, st.getAttribute('title'), st.textContent.trim()] : null }; }));
    seenCards[route] = cards.map((x) => x.el);
    const bad = [];
    for (const k of cards) {
      const exp = CARD_SRC[k.el]; const d = exp ? fileDate(exp[0]) : null, older = !!d && d < DD.prices;
      const ok = k.chip && exp && k.chip.src === exp.join(',') && (k.chip.date || null) === d && k.chip.older === (older ? '1' : '0') && k.chip.text === (d ? dS(d) : 'no date') + (older ? ' · older than prices' : '') && (!older || /is-older/.test(k.chip.cls))
        && k.parts.every(([f, pd, t]) => fileDate(f) === pd && t.endsWith(dS(pd)) && exp.includes(f))
        && k.chip.fresh === (FRESH7.includes(exp[0]) && freshDate(exp[0]) ? '1' : '0')
        && (() => { const xs = staleOf(exp); return xs.length ? !!k.stale && k.stale[0] === xs.map((x) => `${x.id}:${x.as_of ?? ''}`).join('|') && k.stale[2] === '+ older inputs' && xs.every((x) => k.stale[1].includes(`${x.id} to ${dS(x.as_of)}`)) : !k.stale; })();
      if (!ok) bad.push([k.el, k.chip, exp, d, k.parts]);
    }
    check(cards.length > 0 && bad.length === 0, `${route}: all ${cards.length} cards carry a date chip = data_dates.json (or the fresh copy the loader reads) for the payload in the card map (${cards.filter((k) => k.chip?.older === '1').length} amber "older than prices", ${cards.filter((k) => k.chip?.fresh === '1').length} fresh copy, ${cards.filter((k) => k.stale).length} "+ older inputs")`, bad.slice(0, 3));
    check(errs.length === 0, `${route}: no page error`, errs.slice(0, 2));

    if (route === 'command') { await p.locator('[data-el=CC-RANKED] .dc-seg button', { hasText: /^All/ }).first().click().catch(() => {}); await p.waitForTimeout(600); }
    // ---- stock chips on rows / watch cards: every rendered chip set = stock_axes.json for that stock
    const ax = await p.evaluate(() => [...document.querySelectorAll('[data-el=CC-AXES], [data-el=SC-AXES], [data-el=DC-WATCH-AXES]')].map((e) => ({ el: e.dataset.el, sym: e.dataset.axSym, title: e.getAttribute('title'), card: e.closest('.dc-card')?.dataset.el,
      chips: [...e.querySelectorAll('.fz-axc[data-axis]')].map((x) => [x.dataset.axis, x.dataset.word, x.textContent.trim(), x.hidden ? 1 : 0]), vis: [...e.querySelectorAll('.fz-axc')].filter((x) => x.getClientRects().length > 0).length,
      outside: e.dataset.outside === '1' ? e.querySelector('[data-el=AX-OUTSIDE]')?.textContent : null, slots: [...e.children].filter((x) => !x.hidden && x.dataset.axis).map((x) => x.dataset.axis),
      left: Object.fromEntries([...e.querySelectorAll('.fz-axc[data-axis]')].filter((x) => !x.hidden).map((x) => [x.dataset.axis, Math.round(x.getBoundingClientRect().left)])) })));
    // 16 Nov audit: six fixed slots in one order on every row; a row outside stock_axes.json says so once; on COMMAND each meaning sits in one column
    const slotBad = ax.filter((a) => a.slots.join() !== (a.outside ? 'mswing,reactor' : 'rs,base,stop,group,mswing,reactor') || (!AX.rows[a.sym]) !== (a.outside === 'not in tonight’s liquid list'));
    check(ax.length === 0 || slotBad.length === 0, `${route}: every chip row has the fixed slots rs, base, stop, group, pace, surge in that order (an empty slot keeps the place); ${ax.filter((a) => a.outside).length} rows outside stock_axes.json say "not in tonight’s liquid list" once`, slotBad.slice(0, 3));
    if (route === 'command') { const cols = {}; for (const a of ax) for (const [k, l] of Object.entries(a.left)) (cols[k] ||= new Set()).add(l);
      check(Object.keys(cols).length >= 4 && Object.values(cols).every((x) => x.size === 1), `COMMAND: each chip meaning sits in one column on every row (${Object.entries(cols).map(([k, x]) => `${k} x=${[...x].join('/')}`).join(', ')})`, Object.fromEntries(Object.entries(cols).map(([k, x]) => [k, [...x]]))); }
    for (const a of ax) {
      chipBudget.push([route, a.sym, a.vis]);
      if (axisSampled >= 60) continue; axisSampled++;
      const r = AX.rows[a.sym], t = TS.stocks[a.sym], exp = rowExp(r, t, TS.market);
      const got = a.chips.map((c) => c.slice(0, 3)), want = [...exp.shown, ...exp.hidden];
      const ok = (!!r || !!t || a.outside) && JSON.stringify(got) === JSON.stringify(want) && JSON.stringify(a.chips.map((c) => c[3])) === JSON.stringify(want.map((_, i) => (i < exp.shown.length ? 0 : 1)))
        && a.title === `${r?.backdrop?.sentence ?? ''}${exp.hidden.length ? `${r?.backdrop?.sentence ? '\n' : ''}Also: ${exp.hidden.map((c) => c[2]).join(' · ')}` : ''}` && (CARD_SRC[a.card] || []).includes('stock_axes.json') && (CARD_SRC[a.card] || []).includes('tool_signals_daily.json');
      if (t) { toolSampled.add(a.sym); if (t.reactor_surge) surgeSampled.add(a.sym); }
      if (!ok) axisBad.push([route, a.sym, got, want, a.card]);
    }

    // ---- 390: no sideways scroll
    await c.close();
    const s = await open(route, 390);
    const ov = await s.p.evaluate(() => ({ ov: document.documentElement.scrollWidth - window.innerWidth, who: [...document.querySelectorAll('body *')].filter((e) => !e.closest('.sn-subnav') && e.getBoundingClientRect().right > window.innerWidth + 1).slice(0, 3).map((e) => e.tagName + '.' + e.getAttribute('class')) }));
    check(ov.ov <= 0, `${route}@390: no sideways page scroll`, ov);
    check(s.errs.length === 0, `${route}@390: no page error`, s.errs.slice(0, 2));
    await s.c.close();
  }
  check(axisSampled >= 30 && axisBad.length === 0, `stock chips: ${axisSampled} stocks sampled on COMMAND, SETUPS and the watch cards; every chip = stock_axes.json + tool_signals_daily.json (pace vs market for ${toolSampled.size}, a surge chip exactly where the file has a surge: ${surgeSampled.size} on), visible / hidden split = the six-chip rule, hover = backdrop sentence + the hidden chips`, axisBad.slice(0, 3));
  check(toolSampled.size >= 30, `pace (Mswing vs market) and activity (Reactor) checked on ${toolSampled.size} sampled stocks (target 30)`, toolSampled.size);
  const over = chipBudget.filter((x) => x[2] > 6);
  check(chipBudget.length > 0 && over.length === 0, `row chip budget: ${chipBudget.length} chip rows on COMMAND, SETUPS and the watch cards, none shows more than 6 chips (max ${Math.max(0, ...chipBudget.map((x) => x[2]))})`, over.slice(0, 5));

  // ================= values on the new cards =================
  // ---- MARKET
  { const { c, p, errs } = await open('market'); const t = CM.today, H = CM.history;
    const v = await p.evaluate(() => { const q = (s) => document.querySelector(s); const card = q('[data-el=MC-FRESH]');
      return { order: [...document.querySelectorAll('main .dc-grid > .dc-card')].slice(0, 4).map((e) => e.dataset.el), title: card?.querySelector('h2')?.textContent, line: { ...q('[data-el=MC-FRESH-LINE]')?.dataset },
        stats: [...document.querySelectorAll('[data-el=MC-FRESH-STATS] [data-k]')].map((e) => [e.dataset.k, e.dataset.v, e.querySelector('b').textContent]), adv: { ...q('[data-el=MC-FRESH-ADV]')?.dataset }, advText: q('[data-el=MC-FRESH-ADV]')?.textContent,
        hl: { ...q('[data-el=MC-FRESH-HL]')?.dataset }, ex: { ...q('[data-el=MC-FRESH-EXPL]')?.dataset }, bk: [...document.querySelectorAll('[data-el=MC-FRESH-BUCKETS] [data-bucket]')].map((e) => [e.dataset.bucket, e.dataset.r1, e.dataset.r5, e.dataset.r20, [...e.querySelectorAll('b')].map((x) => x.textContent)]),
        bkLabel: q('[data-el=MC-FRESH-BUCKETS] .fz-bk-h')?.textContent, run: { ...q('[data-el=MC-AXES-RUN]')?.dataset }, say: q('[data-el=MC-AXES-SAY]')?.textContent,
        g1: [...document.querySelectorAll('[data-el=MC-AXES-NEXT1] [data-from]')].map((e) => [e.dataset.from, e.dataset.to, e.dataset.count, e.dataset.thin, e.textContent]), g5: [...document.querySelectorAll('[data-el=MC-AXES-NEXT5] [data-from]')].map((e) => [e.dataset.from, e.dataset.to, e.dataset.count, e.dataset.thin, e.textContent]),
        stop: { ...q('[data-el=MC-AXES-STOP]')?.dataset }, stopText: q('[data-el=MC-AXES-STOP]')?.textContent, feed: q('[data-el=MC-INDEX-FEED]')?.textContent, hold: q('[data-el=MC-HOLDC] [data-el=DATA-DATE]')?.textContent }; });
    check(v.order[0] === 'MC-FRESH' && v.order[1] === 'MC-AXES' && v.order[2] === 'MC-MBI' && v.order[3] === 'MC-BREADTHC', 'MARKET: the fresh card first, the axes card beside it, the breadth-model card under the fresh card, then the older nightly cards (nothing removed)', v.order);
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
    const order = await p.evaluate(() => [...document.querySelectorAll('main .dc-grid > .dc-card')].slice(0, 3).map((e) => e.dataset.el));
    check(order[0] === 'TC-FRESH' && order[1] === 'TC-SURGE' && order[2] === 'TC-MOVESC', 'TODAY: movers card first, the activity-surges card next, the older movers card after them', order);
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
      const t = TS.stocks[s];
      const exS = { rs: [r.rs_velocity?.now, r.rs_velocity?.then], stop: [r.stop_trust?.hit_within_3_pct, r.stop_trust?.liquid_median_pct], vol: [r.garch?.status === 'ok' ? r.garch.pctile_own_250 : null, null], cost: [r.dvwap120?.close_vs_pct, 0],
        mswing: [t?.mswing, TS.market.market_mswing], reactor: [t?.reactor, 5] };
      const okS = v.strips.filter(([k]) => exS[k]).every(([k, a, b2]) => eq(a, exS[k][0]) && eq(b2, exS[k][1])) && v.strips.length === 8 && ['mswing', 'reactor'].every((k) => v.strips.some((x) => x[0] === k));
      const inr = (x) => Math.round(x).toLocaleString('en-IN');
      const okZ = v.sz.length === 9 && v.sz.every(([pf, k, t, bind]) => { const P = r.sizing.profiles[pf]; return k === 'shares' ? t === inr(P[0]) : k === 'rupees' ? t === `₹${inr(P[1])}` : bind === P[3]; }) && ['ULTRA_HIGH', 'STANDARD_1PCT', 'SHADOW_0_5PCT'].every((n) => v.heads.some((h) => h.startsWith(n)));
      check(okS && okZ, `STOCK ${s}: eight axis strips at the file's values (pace vs market and Reactor with its surge line at 5 added), three sizing columns (spec names) = shares, rupees, binding cap`, [v.strips, v.sz.slice(0, 3)]);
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
      const v = await p.evaluate(([pre, OLD, pdS, ndS]) => { const q = (s) => document.querySelector(s), main = q('main.dc');
        const sf = q(`[data-el=${pre}-SEC-FRESH]`) || q('[data-el=DC-SEC-FRESH]'), sn = q(`[data-el=${pre}-SEC-NIGHTLY]`), top = q(`[data-el=${pre}-TOP]`);
        const head = (sec) => sec ? (sec.matches('.dd-sec') ? sec : sec.querySelector(':scope > .dd-sec')) : null, hf = head(sf), hn = head(sn);
        // first visible text of "13 Nov" and of "8 Nov" inside the page (masthead and honesty line excluded), in reading order
        const first = (re) => { const tw = document.createTreeWalker(main, NodeFilter.SHOW_TEXT); for (let t = tw.nextNode(); t; t = tw.nextNode()) { if (!re.test(t.textContent) || !t.parentElement.getClientRects().length) continue; const r = document.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect(); if (b.width < 1) continue; return [Math.round(b.top + scrollY), Math.round(b.left), t.textContent.trim().slice(0, 50)]; } return null; };
        return { h1: top ? top.querySelector('h1')?.textContent : null, h1n: [...main.querySelectorAll('h1')].filter((h) => !h.closest('[data-el$=-MORE]')).length, lead: q(`[data-el=${pre}-LEAD]`)?.textContent ?? null,
          fresh: hf ? [hf.dataset.date, hf.textContent] : null, night: hn ? [hn.dataset.date, hn.textContent, getComputedStyle(hn).display] : null,
          order: sf && sn ? !!(sf.compareDocumentPosition(sn) & 4) : null, topFirst: top && (sn || sf) ? !!(top.compareDocumentPosition(sn || sf) & 4) : false,
          oldIn: OLD.map((id) => [id, !!q(`[data-el=${id}]`), !!(sn && sn.contains(q(`[data-el=${id}]`)))]), tiles: sn ? sn.querySelectorAll('.dc-tiles > .dc-tile').length : 0,
          freshCards: sf && sf.matches('section') ? [...sf.querySelectorAll('.dc-card[data-el]')].map((e) => e.dataset.el) : [],
          hon: q('[data-hon]')?.textContent ?? '', d13: first(new RegExp(`\\b${pdS}\\b`)), d8: first(new RegExp(`\\b${ndS}\\b`)) }; }, [pre, OLD[route], dS(DD.prices), dS(DD.nightly)]);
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
    const { c, p } = await open('read'); const r = await p.evaluate(([pd, nd]) => { const m = document.querySelector('main.dc'), t = m.innerText; return [t.indexOf(pd), t.indexOf(nd)]; }, [dS(DD.prices), dS(DD.nightly)]);
    check(r[0] >= 0 && (r[1] < 0 || r[0] < r[1]), `TONIGHT'S READ: ${dS(DD.prices)} (prices, data_dates.json) is read before any ${dS(DD.nightly)} (nightly)`, r); await c.close();
  }

  // ---- words: no verdict word, face size
  { const faces = [];
    for (const [route, els] of [['market', ['MC-FRESH', 'MC-AXES', 'MC-MBI']], ['today', ['TC-FRESH', 'TC-SURGE']], ['map', ['PC-FRESH']], ['radar', ['RC-FRESH']], ['command', ['CC-FRESH']], ['tonight', ['TN-FRESH']], ['ipo', ['IC-FRESH']], ['stock/' + Object.keys(AX.rows)[0], ['ST-AXES']]]) {
      const { c, p } = await open(route);
      for (const el of els) {
        const f = await p.evaluate((el) => { const card = document.querySelector(`[data-el=${el}]`); if (!card) return null; const k = card.cloneNode(true);
          const all = k.textContent.replace(/\s+/g, ' ');
          k.querySelectorAll('[data-sym], [role=table], .fz-gr, .fz-lr, .fz-br, .fz-sz, .dd-chip, .fz-bk-r, .fz-strip, .fz-run-a, .fz-bl-y, .fz-grid-t, .fz-mg, .fz-sg .fz-grid-h').forEach((x) => x.remove());
          const face = k.textContent.replace(/\s+/g, ' ').trim(); return { all, face, words: face.split(' ').filter((w) => /[A-Za-z]/.test(w)).length }; }, el);
        faces.push([el, f?.words]);
        check(!!f && !VERDICT.test(f.all), `${el}: descriptive card, no verdict word (edge, works, proven, made money, beats random, no advantage)`, f && (f.all.match(VERDICT) || [])[0]);
      }
      await c.close();
    }
    console.log('face words (title, sub, labels, sentences; name rows and number cells excluded):', JSON.stringify(faces));
    check(faces.every(([, w]) => typeof w === 'number' && w <= 75), 'every new card face at most 75 words (target ~60; per-card counts printed above)', faces);
  }


  // ================= WAVE 3 (16 Nov 2026): tool readings, row faces, drawer sizing, weekly base, older inputs, fresh-copy loader =================
  const cap = (x) => x.charAt(0).toUpperCase() + x.slice(1);
  // ---- MARKET: breadth model (MBI-EM), transition sentence, stop word with its rule
  { const { c, p, errs } = await open('market'); const mb = TS.market.mbi, H = TS.market.mbi_history, STW = { GREEN: 'green', NEUTRAL: 'neutral', RED: 'red' }, ZPT = { green: '+1', orange: '+1', red: '−1', white: '0' };
    const v = await p.evaluate(() => { const q = (s) => document.querySelector(s); const strip = q('[data-el=MC-MBI-STRIP]'), line = q('[data-el=MC-FRESH-LINE] .fz-bl-box');
      return { title: q('[data-el=MC-MBI] h2')?.textContent, head: { ...q('[data-el=MC-MBI-HEAD]')?.dataset }, word: q('[data-el=MC-MBI-STATE]')?.textContent, warn: q('[data-el=MC-MBI-WARN]')?.textContent,
        parts: [...document.querySelectorAll('[data-el=MC-MBI-PARTS] .fz-mg')].map((e) => { const b = e.querySelector('.fz-mg-t > b'), m = b?.getBoundingClientRect(), cx = m ? m.left + m.width / 2 : null;
          const under = cx == null ? null : [...e.querySelectorAll('.fz-mg-t > i')].filter((z) => { const r = z.getBoundingClientRect(); return cx >= r.left - 0.5 && cx <= r.right + 0.5; }).map((z) => z.dataset.zoneC);
          return { k: e.dataset.k, v: e.dataset.v, colour: e.dataset.colour, mark: b?.className ?? null, under, pts: e.querySelector('.fz-mg-p')?.textContent, num: e.querySelector('.fz-mg-l b')?.textContent, zones: [...e.querySelectorAll('.fz-mg-t > i')].map((z) => z.dataset.zoneC) }; }),
        cells: [...document.querySelectorAll('[data-el=MC-MBI-STRIP] rect.fz-mbi-c')].map((r) => [r.dataset.d, r.dataset.s, Math.round(Number(r.getAttribute('x')) + Number(r.getAttribute('width')) / 2)]), wd: document.querySelectorAll('[data-el=MC-MBI-STRIP] rect.fz-mbi-wd').length,
        strip: strip ? { ...strip.dataset, l: strip.getBoundingClientRect().left, r: strip.getBoundingClientRect().right } : null, line: line ? { l: line.getBoundingClientRect().left, r: line.getBoundingClientRect().right } : null,
        say: q('[data-el=MC-MBI-SAY]')?.textContent, hold: q('[data-el=MC-AXES-HOLD]')?.textContent, holdTitle: q('[data-el=MC-AXES-HOLD]')?.getAttribute('title') ?? '',
        stopw: q('[data-el=MC-AXES-STOP-WORD]') ? [q('[data-el=MC-AXES-STOP-WORD]').textContent, q('[data-el=MC-AXES-STOP-WORD]').getAttribute('title'), q('[data-el=MC-AXES-STOP]').getAttribute('title')] : null,
        chip: q('[data-el=MC-MBI] [data-el=DATA-DATE]')?.dataset.date }; });
    const w = STW[mb.state] ?? mb.state.toLowerCase();
    check(v.title === `Breadth model (MBI-EM) on ${dS(TS.market.session)}: ${w}, score ${sg(mb.score, 0)}` && v.word === cap(w) && v.head.state === mb.state && eq(v.head.score, mb.score) && v.head.warning === (mb.warning_day ? '1' : '0')
      && v.warn === (mb.warning_day ? 'Warning day: 3 or more red readings' : 'No warning day'), `MBI-EM: headline word "${cap(w)}", score ${sg(mb.score, 0)}, warning flag = tool_signals_daily.json market.mbi`, [v.title, v.word, v.head, v.warn]);
    const pbad = v.parts.filter((x) => { const cp = mb.components[x.k]; const pct = /^pct_/.test(x.k);
      return !cp || !eq(x.v, cp.value) || x.colour !== cp.colour || !(x.mark || '').includes(`is-${cp.colour}`) || !(x.under || []).includes(cp.colour) || x.pts !== ZPT[cp.colour] || x.num !== (pct ? `${cp.value.toFixed(0)}%` : cp.value.toFixed(0)); });
    check(v.parts.length === 7 && Object.keys(mb.components).length === 7 && pbad.length === 0, `MBI-EM: seven zone gauges = the seven components (value, colour, points); each marker sits in a zone of the colour the file gives (${v.parts.map((x) => `${x.k} ${x.v} ${x.colour}`).join(', ')})`, pbad.slice(0, 3));
    const nWd = H.filter((x) => x[3]).length, chg = H.reduce((a, x, i) => a + (i > 0 && x[1] !== H[i - 1][1] ? 1 : 0), 0);
    check(v.cells.length === H.length && v.cells.every(([d, st2], i) => d === H[i][0] && st2 === (H[i][1] ?? '')) && v.wd === nWd && v.strip.firstDate === H[0][0] && v.strip.lastDate === H[H.length - 1][0] && eq(v.strip.changes, chg),
      `MBI-EM: ${H.length}-session state strip = mbi_history (state per session, ${nWd} warning days, ${chg} changes of state)`, [v.cells.slice(0, 2), v.wd, v.strip]);
    const sameDates = JSON.stringify(H.map((x) => x[0])) === JSON.stringify(CM.history.date);
    check(sameDates && v.strip && v.line && Math.abs(v.strip.l - v.line.l) <= 1 && Math.abs(v.strip.r - v.line.r) <= 1 && v.cells.every(([, , x], i) => Math.abs(x - (i / (H.length - 1)) * 1000) <= 1),
      'MBI-EM: the strip sits on the breadth chart\'s time axis (same sessions, same left and right edge within 1 px, session i at the same x)', [sameDates, v.strip, v.line]);
    // 16 Nov audit: the study sentence carries its two numbers from the daily file or is left out (never a UI constant)
    const md = TS._meta.state_changes?.study, hasMd = !!md && [md.evenings, md.mbi_changes, md.breadth_changes].every((x) => typeof x === 'number');
    check(hasMd ? v.say === `Same sessions as the breadth line above it. In the study it changed state ${md.mbi_changes} times over ${md.evenings} evenings, against ${md.breadth_changes} for the simple breadth measure.` : v.say === 'Same sessions as the breadth line above it.',
      `MBI-EM: the study's state-change counts ${hasMd ? 'from tool_signals_daily.json _meta.state_changes.study' : 'omitted (the daily file does not carry them; python follow-up)'}`, v.say);
    const LBL = { R20: (x) => `For every 100 stocks below their 20-day average, ${x} are above it`, R50: (x) => `For every 100 stocks below their 50-day average, ${x} are above it`, '4.5R': (x) => `For every 100 stocks down 4.5% or more today, ${x} are up 4.5% or more`,
      pct_above_10ema: (x) => `${x}% of stocks are above their 10-day average`, pct_above_20ema: (x) => `${x}% of stocks are above their 20-day average`, pct_above_50ema: (x) => `${x}% of stocks are above their 50-day average`, pct_above_200ema: (x) => `${x}% of stocks are above their 200-day average` };
    const lb = await p.evaluate(() => ({ l: [...document.querySelectorAll('[data-el=MC-MBI-PARTS] .fz-mg')].map((e) => [e.dataset.k, e.querySelector('.fz-mg-l')?.textContent]), key: [...document.querySelectorAll('[data-el=MC-MBI-KEY] > span')].map((e) => [e.dataset.zoneC ?? null, e.textContent, e.title]) }));
    check(lb.l.length === 7 && lb.l.every(([k, t]) => LBL[k] && t === LBL[k](mb.components[k].value.toFixed(0))), 'MBI-EM: gauge labels in plain reading order ("For every 100 stocks below their 20-day average, N are above it")', lb.l);
    const KEY = { green: ['adds a point', "the manual's green zone: +1"], orange: ['oversold: also adds a point', "the manual's orange zone (oversold): +1"], red: ['takes a point away', "the manual's red zone: −1"], white: ['neutral, no point', "the manual's white zone: 0"] };
    check(lb.key.filter((x) => x[0]).length === 4 && lb.key.filter((x) => x[0]).every(([c, t, ti]) => KEY[c] && t === KEY[c][0] && ti === KEY[c][1]) && !lb.key.some(([, t]) => /teal|amber|grey|green|orange|red|white/.test(t)),
      'MBI-EM: the zone key says what each zone means (adds a point / takes a point away / neutral / oversold counts as a point); the manual\'s colour names only in the hover', lb.key);
    const inDD = !!(DD.files && 'tool_signals_daily.json' in DD.files), tsDate = inDD ? DD.files['tool_signals_daily.json'] : TS._meta.session;
    check(v.chip === tsDate, `MBI-EM: date chip ${dS(tsDate)} from ${inDD ? 'data_dates.json' : "the payload's own _meta.session (data_dates.json has no entry yet: the dates builder must add it)"}`, v.chip);
    // zone edges: when the daily file carries them (_meta.mbi_zone_edges, read from teachers/market.py), the drawn zones must equal them
    const ZE = TS._meta.mbi_zone_edges?.zones;
    if (ZE) { const zd = await p.evaluate(() => [...document.querySelectorAll('[data-el=MC-MBI-PARTS] .fz-mg')].map((e) => [e.dataset.k, [...e.querySelectorAll('.fz-mg-t > i')].map((z) => [parseFloat(z.style.left), parseFloat(z.style.width), z.dataset.zoneC])]));
      const zb = zd.filter(([k, zs]) => { const f = ZE[k]; if (!f || f.length !== zs.length) return true; const max = k.startsWith('pct_') ? 100 : k === '4.5R' ? 600 : 400;
        return f.some(([lo, hi, c], i) => { const [l, w, zc] = zs[i]; return zc !== c || Math.abs(l - ((lo ?? 0) / max) * 100) > 0.01 || Math.abs(l + w - ((hi ?? max) / max) * 100) > 0.01; }); });
      check(zb.length === 0, 'MBI-EM: every drawn zone (edges and colour) = tool_signals_daily.json _meta.mbi_zone_edges (read from teachers/market.py)', zb); }
    const m = AX.market, st = m.current_run.state, T = m.next_session[st], dg = T.to[st];
    check(v.hold === `${cap(st)} has held ${m.current_run.sessions} sessions; stayed the same next session ${Math.round(dg.p * 100)} of 100 times.` && v.holdTitle.startsWith(`${dg.count} of ${T.from_count} sessions`), 'REGIME_TRANSITION_TABLE: the strip says "has held N sessions; stayed the same next session p of 100 times" from the diagonal of the next-session table', v.hold);
    check(!!v.stopw && v.stopw[0] === m.stop_trust.word && v.stopw[1].includes(m.stop_trust.rule) && /market_state\.json field is a local-machine item/.test(v.stopw[1]) && v.stopw[2].includes(m.stop_trust.rule), `STOP_TRUST_BAND: the word "${m.stop_trust.word}" on the MARKET row, rule ${m.stop_trust.rule} on its hover, the nightly market_state.json field named as a local-machine item`, v.stopw);
    check(errs.length === 0, 'MARKET (wave 3): no page error', errs); await c.close(); }

  // ---- TODAY: activity surges
  { const { c, p, errs } = await open('today');
    const R = Object.entries(TS.stocks).filter(([, t]) => t.reactor_surge && typeof t.reactor === 'number').map(([s, t]) => ({ s, v: t.reactor, d: t.reactor_dir })).sort((a, b) => b.v - a.v || (a.s < b.s ? -1 : 1));
    await p.locator('[data-el=TC-SURGE] .dc-legend button').first().click().catch(() => {}); await p.waitForTimeout(300);
    const v = await p.evaluate(() => ({ title: document.querySelector('[data-el=TC-SURGE] h2')?.textContent, rows: [...document.querySelectorAll('[data-el=TC-SURGE-ROWS] .fz-sgr')].map((e) => ({ col: e.closest('.fz-sg').dataset.el, sym: e.dataset.sym, v: e.dataset.v, dir: e.dataset.dir, tag: e.querySelector('[data-el=FR-PLAYBOOK]')?.textContent ?? null, num: e.querySelector('.fz-li-v b')?.textContent })) }));
    const A = R.filter((x) => x.d === 'A'), D = R.filter((x) => x.d === 'D'), O = R.filter((x) => x.d !== 'A' && x.d !== 'D');
    const want = [...A.map((x) => ['TC-SURGE-A', x]), ...D.map((x) => ['TC-SURGE-D', x]), ...O.map((x) => ['TC-SURGE-O', x])];
    check(v.rows.length === want.length && v.rows.every((r, i) => r.col === want[i][0] && r.sym === want[i][1].s && eq(r.v, want[i][1].v) && r.num === want[i][1].v.toFixed(1) && (r.tag ?? null) === (PB.get(r.sym) ?? null)),
      `TODAY activity surges: ${R.length} stocks with reactor_surge (${A.length} accumulation, ${D.length} distribution${O.length ? `, ${O.length} not read` : ''}), sorted by score, playbook tag = poly_read.json`, [v.rows.slice(0, 2), want.slice(0, 2)]);
    check(v.title === `Activity surges on ${dS(TS.market.session)}: ${R.length} stocks, ${A.length} closed above the day’s average price, ${D.length} at or below`, 'TODAY activity surges: title counts = the file', v.title);
    check(errs.length === 0, 'TODAY (wave 3): no page error', errs); await c.close(); }

  // ---- COMMAND and SETUPS: backdrop sentence on the row face (one line, full on click / expand), strength word on the face
  for (const [route, rowSel, bdEl, axEl] of [['command', '[data-el=CC-RANK] li.cc-row', 'CC-AXES-BACKDROP', 'CC-AXES'], ['setups', 'article[data-el=SC-DN]', 'SC-AXES-BACKDROP', 'SC-AXES']]) {
    const { c, p, errs } = await open(route);
    if (route === 'command') { await p.locator('[data-el=CC-RANKED] .dc-seg button', { hasText: /^All/ }).first().click().catch(() => {}); await p.waitForTimeout(600); }
    const rows = await p.evaluate(([rowSel, bdEl, axEl]) => [...document.querySelectorAll(rowSel)].map((li) => { const e = li.querySelector(`[data-el=${bdEl}]`), rs = li.querySelector(`[data-el=${axEl}] [data-axis=rs]`);
      return { sym: li.dataset.sym, bd: e ? { txt: e.textContent, title: e.getAttribute('title'), ws: getComputedStyle(e).whiteSpace, h: e.getBoundingClientRect().height, lh: parseFloat(getComputedStyle(e).lineHeight) || 20, inCard: !!e.closest('[data-el=SC-CARD]'), vis: e.getClientRects().length > 0 } : null, rs: rs && rs.getClientRects().length ? rs.textContent : null }; }), [rowSel, bdEl, axEl]);
    const bad = rows.filter((r) => { const sen = AX.rows[r.sym]?.backdrop?.sentence, w = AX.rows[r.sym]?.rs_velocity?.word, f = sen ? faceExp(sen) : null;
      return (sen ? !(r.bd && r.bd.txt === f && r.bd.title === sen && r.bd.ws === 'nowrap' && r.bd.h <= r.bd.lh * 1.5 + 1 && !r.bd.inCard && r.bd.vis) : !!r.bd) || (w ? r.rs !== `strength ${w}` : false); });
    const withBd = rows.filter((r) => r.bd).length, withRs = rows.filter((r) => r.rs).length;
    check(rows.length > 0 && withBd > 0 && bad.length === 0, `${route.toUpperCase()}: backdrop on the face of ${withBd} of ${rows.length} rows = the stock's own 13 Nov group part only, at most 90 characters ("Group <name> <word>: <rank> of <n>, <x>% in 20 sessions"), the older readings behind "older readings ▸"; the full sentence in the hover; rows outside stock_axes show none; the rising / flat / fading word on the face of ${withRs}`, bad.slice(0, 3));
    const mk = await p.evaluate((el) => document.querySelector(`[data-el=${el}]`)?.textContent ?? null, route === 'command' ? 'CC-AXES-MARKET' : 'SC-AXES-MARKET');
    const mExp = `backdrop ${dS(AX.market.session ?? AX._meta.session)}: market ${AX.market.current_run.state} (${AX.market.current_run.sessions} sessions)`;
    check(mk === mExp && rows.filter((r) => AX.rows[r.sym]?.backdrop?.sentence).every((r) => AX.rows[r.sym].backdrop.sentence.startsWith(`Market ${AX.market.current_run.state} (${AX.market.current_run.sessions} sessions)`)),
      `${route.toUpperCase()}: the market part of the backdrop ("${mExp}") is said once in the card's sub-line, not on every row; it equals the opening of every row's sentence`, mk);
    if (route === 'command') { const first = p.locator(`[data-el=${bdEl}]`).first(); await first.click(); await p.waitForTimeout(200);
      const f = await p.evaluate((bdEl) => { const e = document.querySelector(`[data-el=${bdEl}]`); return e ? [e.dataset.full, getComputedStyle(e).whiteSpace] : null; }, bdEl);
      const ft = await first.textContent(), fsym = await first.getAttribute('data-ax-sym');
      check(!!f && f[0] === '1' && f[1] === 'normal' && ft === AX.rows[fsym]?.backdrop?.sentence, 'COMMAND: a click on the backdrop line (the row\'s expand) shows the full sentence with the market and the older readings', [f, ft]); }
    else { const art = p.locator('article[data-el=SC-DN]').filter({ has: p.locator('[data-el=SC-AXES-BACKDROP]') }).first(); const sym = await art.getAttribute('data-sym'); await art.locator('[data-el=SC-OPEN]').click(); await p.waitForTimeout(250);
      const f = await p.evaluate((sym) => { const a = document.querySelector(`article[data-el=SC-DN][data-sym="${sym}"]`), e = a?.querySelector('[data-el=SC-AXES-BACKDROP]'), m = a?.querySelector('[data-el=SC-AXES-MORE]');
        return { full: e?.dataset.full, txt: e?.textContent, ws: e ? getComputedStyle(e).whiteSpace : null, more: m ? [...m.querySelectorAll('[data-axis]')].map((x) => [x.dataset.axis, x.dataset.word, x.textContent.trim()]) : [] }; }, sym);
      const exp = rowExp(AX.rows[sym], TS.stocks[sym]).hidden;
      check(f.full === '1' && f.txt === AX.rows[sym]?.backdrop?.sentence && f.ws === 'normal' && JSON.stringify(f.more) === JSON.stringify(exp), `SETUPS ${sym}: opening the card shows the full backdrop sentence and the chips the row hides (${exp.map((x) => x[0]).join(', ') || 'none'})`, [f, exp]); }
    check(errs.length === 0, `${route.toUpperCase()} (wave 3): no page error`, errs); await c.close();
  }

  // ---- COMMAND stock drawer: the sizing table (same component as the workbench)
  { const { c, p, errs } = await open('command'); await p.locator('[data-el=CC-RANKED] .dc-seg button', { hasText: /^All/ }).first().click().catch(() => {}); await p.waitForTimeout(600);
    const syms = await p.evaluate(() => [...document.querySelectorAll('[data-el=CC-RANK] li.cc-row')].map((li) => li.dataset.sym));
    const s = syms.find((x) => AX.rows?.[x]?.sizing?.profiles) ?? syms.find((x) => AX.rows?.[x]) ?? syms[0];
    await p.locator(`[data-el=CC-RANK] li.cc-row[data-sym="${s}"] .cc-c-sym button`).first().click(); await p.waitForSelector('[data-el=CC-DRAWER-SIZING]', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(600);
    const v = await p.evaluate(() => ({ sz: [...document.querySelectorAll('[data-el=CC-DRAWER-SIZING] td')].map((e) => [e.dataset.profile, e.dataset.k, e.textContent, e.dataset.v ?? null]), heads: [...document.querySelectorAll('[data-el=CC-DRAWER-SIZING] thead th')].map((e) => e.textContent), sym: document.querySelector('[data-el=CC-DRAWER-SIZING]')?.dataset.sym, empty: document.querySelector('[data-el=CC-DRAWER-SIZING] .dc-empty')?.textContent ?? null, chip: document.querySelector('[data-el=CC-DRAWER-SIZE] [data-el=DATA-DATE]')?.dataset.date }));
    const r = AX.rows[s], inr = (x) => Math.round(x).toLocaleString('en-IN');
    const ok = r?.sizing?.profiles ? v.sz.length === 9 && v.sz.every(([pf, k, t, bind]) => { const P = r.sizing.profiles[pf]; return k === 'shares' ? t === inr(P[0]) : k === 'rupees' ? t === `₹${inr(P[1])}` : bind === P[3]; }) && ['ULTRA_HIGH', 'STANDARD_1PCT', 'SHADOW_0_5PCT'].every((n) => v.heads.some((h) => h.startsWith(n)))
      : !!v.empty;
    check(v.sym === s && ok && v.chip === AX._meta.session, `SIZING_PROFILE_NAMES: COMMAND's stock drawer for ${s} shows the three profile columns (ULTRA_HIGH, STANDARD_1PCT, SHADOW_0_5PCT) = stock_axes sizing (shares, rupees, binding cap), dated ${dS(AX._meta.session)}`, [s, v]);
    check(errs.length === 0, 'COMMAND drawer: no page error', errs); await c.close(); }

  // ---- stock card weekly pane: the up-base / down-base label with its date (stock_axes.json)
  { const ED = J('edge.json')?.stocks ?? {}, inEdge = ([s]) => !!ED[s];
    const withL = Object.entries(AX.rows).filter(inEdge).filter(([, r]) => r.base?.label).map(([s]) => s), noL = Object.entries(AX.rows).filter(inEdge).filter(([, r]) => !r.base?.label).map(([s]) => s);
    const hasBars = (s) => fs.existsSync(path.join(DATA, 'bars', s + '.json')), pref = (L, f) => L.find((s) => f(s) && hasBars(s)) ?? L.find(f);
    const syms = [pref(withL, (s) => AX.rows[s].base.label === 'UP_BASE'), pref(withL, (s) => AX.rows[s].base.label === 'DOWN_BASE'), pref(noL, () => true)].filter(Boolean);
    for (const s of syms) { const { c, p, errs } = await open('stock/' + s); await p.waitForSelector('[data-el=SL-WBASE]', { timeout: 30000 }).catch(() => {});
      await p.locator('[data-el=ST-CARD] summary', { hasText: 'Weekly mother' }).first().click().catch(() => {}); await p.waitForTimeout(400);
      const v = await p.evaluate(() => { const e = document.querySelector('[data-el=ST-CARD] [data-el=SL-WBASE]'); return e ? { ...e.dataset, txt: e.textContent, inSummary: !!e.closest('summary'), weeks: e.closest('details')?.querySelector('svg polyline') ? 1 : 0 } : null; });
      const lab = AX.rows[s].base?.label ?? null, w = { UP_BASE: 'up-base', DOWN_BASE: 'down-base' }[lab] ?? 'no base pair';
      check(!!v && v.label === (lab ?? '') && v.date === AX._meta.session && v.txt === `${w}weekly · ${dS(AX._meta.session)}` && v.inSummary, `CARD_UP_DOWN_BASE_LABEL: ${s}'s stock card weekly pane (Weekly mother · daily child${v?.weeks ? ', weekly closes drawn from the NSE daily bars' : ', no bars file for this name'}) shows "${w}" dated ${dS(AX._meta.session)}`, v);
      check(errs.length === 0, `STOCK ${s} (base label): no page error`, errs); await c.close(); } }

  // ---- the fresh-copy loader, both ways (route interception, no file is deleted): every one of the seven, and RADAR's cards
  for (const noFresh of [false, true]) {
    const tag = noFresh ? 'data_fresh blocked' : (FRESH_ON.length ? 'data_fresh present' : 'data_fresh absent on disk');
    const { c, p, errs } = await open('radar', 1600, noFresh);
    const picks = await p.evaluate(async (files) => { const m = await import('/src/lib/freshData.ts'); const out = {}; for (const f of files) { const x = await m.pickData(f); out[f] = [x.src, x.date, x.doc ? JSON.stringify(x.doc).length : null]; } return out; }, FRESH7);
    const pbad = FRESH7.filter((f) => { const wantFresh = !noFresh && !!freshDate(f), want = wantFresh ? freshDate(f) : (DD.files[f] ?? null);
      const doc = f === 'footprint/' ? null : wantFresh ? JF(f) : J(f); return picks[f][0] !== (wantFresh ? 'fresh' : 'nightly') || picks[f][1] !== want || (f !== 'footprint/' && picks[f][2] !== JSON.stringify(doc).length); });
    check(pbad.length === 0, `fresh loader (${tag}): each of the seven reads ${noFresh ? 'the nightly file' : 'the fresh copy where it is newer'}: ${FRESH7.map((f) => `${f} ${picks[f][0]} ${dS(picks[f][1])}`).join(' · ')}`, pbad.map((f) => [f, picks[f]]));
    const R = noFresh || !freshDate('cluster_radar.json') ? J('cluster_radar.json') : JF('cluster_radar.json'), useFresh = !noFresh && !!freshDate('cluster_radar.json');
    const G = [...R.lenses.sub.groups].filter((g) => g.rank != null).sort((a, b) => (a.rank ?? 999) - (b.rank ?? 999)), up = G.filter((g) => g.state === 'EMERGING' || g.state === 'ACTIVE').length, dn = G.filter((g) => g.state === 'EXIT_WATCH').length;
    const v = await p.evaluate(() => { const q = (s) => document.querySelector(s); const sec = (el) => { const e = q(`[data-el=${el}]`); return e ? (e.closest('[data-el=RC-SEC-FRESH]') ? 'fresh' : e.closest('[data-el=RC-SEC-NIGHTLY]') ? 'nightly' : 'none') : 'missing'; };
      const chip = (el) => { const e = q(`[data-el=${el}] .dc-card-h [data-el=DATA-DATE]`); return e ? [e.dataset.date, e.dataset.fresh] : null; };
      return { mode: q('[data-el=RC-SEC-FRESH]')?.dataset.radar, where: Object.fromEntries(['RC-CTRL', 'RC-ACTC', 'RC-DETC', 'RC-ROTC', 'RC-TELLC', 'RC-TOGC', 'RC-TILES'].map((e) => [e, sec(e)])), act: q('[data-el=RC-ACTC] h2')?.textContent, actChip: chip('RC-ACTC'), detChip: chip('RC-DETC'),
        det: q('[data-el=RC-DET]') ? [q('[data-el=RC-DET]').dataset.gid, q('[data-el=RC-DET-BUY]')?.dataset.k, q('[data-el=RC-DET-BUY]')?.dataset.n] : null, moving: q('[data-el=RC-T-MOVING] .dc-tile-v')?.textContent, movingSub: q('[data-el=RC-T-MOVING] .dc-tile-s')?.textContent,
        stale: [...document.querySelectorAll('[data-el=DATA-STALE]')].map((e) => [e.closest('.dc-card')?.dataset.el, e.dataset.stale]), togChip: chip('RC-TOGC') }; });
    const where = useFresh ? { 'RC-CTRL': 'fresh', 'RC-ACTC': 'fresh', 'RC-DETC': 'fresh', 'RC-ROTC': 'nightly', 'RC-TELLC': 'nightly', 'RC-TOGC': 'nightly', 'RC-TILES': 'nightly' } : { 'RC-CTRL': 'nightly', 'RC-ACTC': 'nightly', 'RC-DETC': 'nightly', 'RC-ROTC': 'nightly', 'RC-TELLC': 'nightly', 'RC-TOGC': 'nightly', 'RC-TILES': 'nightly' };
    check(v.mode === (useFresh ? 'fresh' : 'nightly') && JSON.stringify(v.where) === JSON.stringify(where), `RADAR (${tag}): lens switch, lens groups and group detail in the ${useFresh ? '"Latest prices"' : 'nightly'} section; rotation, tells and constellation nightly`, v.where);
    const rd = useFresh ? freshDate('cluster_radar.json') : DD.files['cluster_radar.json'];
    check(v.act === `4 · ${up} ${up === 1 ? 'group is' : 'groups are'} starting to move or moving together, ${dn} ${dn === 1 ? 'is' : 'are'} losing steam` && eq(v.moving, up) && v.movingSub.includes(useFresh ? `on unusual money, ${dS(rd)}` : 'on unusual money, today')
      && (G.length ? v.det && v.det[0] === G[0].id && eq(v.det[1], G[0].metrics.accBreadth?.k) && eq(v.det[2], G[0].metrics.accBreadth?.n) : v.det === null),
      `RADAR (${tag}): lens groups (${up} moving, ${dn} losing steam), the moving tile and the first group up close = ${useFresh ? 'data_fresh/' : 'data/'}cluster_radar.json (${G.length} ranked sub-industries)`, [v.act, v.moving, v.movingSub, v.det, G[0]?.id]);
    check(JSON.stringify(v.actChip) === JSON.stringify([rd, useFresh ? '1' : '0']) && JSON.stringify(v.detChip) === JSON.stringify([rd, useFresh ? '1' : '0']) && JSON.stringify(v.togChip) === JSON.stringify([DD.files['today_slice.json'], '0']),
      `RADAR (${tag}): card dates = the copy the loader read (${dS(rd)}); the constellation keeps today_slice ${dS(DD.files['today_slice.json'])} (nightly member dots on purpose)`, [v.actChip, v.detChip, v.togChip]);
    const exSt = useFresh ? staleIn(JF('cluster_radar.json')).map((x) => `${x.id}:${x.as_of ?? ''}`).join('|') : null;
    const radarCards = Object.keys(CARD_SRC).filter((k) => k.startsWith('RC-') && CARD_SRC[k].includes('cluster_radar.json'));
    check(useFresh ? v.stale.length === radarCards.length && v.stale.every(([el, st]) => radarCards.includes(el) && st === exSt) : v.stale.length === 0,
      `PER_CARD_DATA_DATES (${tag}): "+ older inputs" ${useFresh ? `on the cards reading the fresh radar (${v.stale.map((x) => x[0]).join(', ')}): ${exSt}` : 'on no card (the nightly payloads name no stale input)'}`, v.stale);
    check(errs.length === 0, `RADAR (${tag}): no page error`, errs); await c.close();
  }
  // every route renders with the folder absent (blocked) too: no page error, no sideways scroll at 390
  for (const route of ['radar', 'command', 'stock/' + Object.keys(AX.rows)[0]]) { const { c, p, errs } = await open(route, 390, true);
    const ov = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    check(errs.length === 0 && ov <= 0, `${route}@390 with data_fresh blocked: renders, no page error, no sideways scroll`, [errs.slice(0, 2), ov]); await c.close(); }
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
  if (!r) return []; const out = [];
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

// the backdrop face on COMMAND / SETUPS rows (16 Nov audit), rebuilt from the sentence: the group part only, at most 90 characters
function faceExp(sen) {
  const older = /\.?\s*Older readings \(/.test(sen), g = /its group (.+) (leading|lagging|middle) \((\d+) of (\d+), ([-+]?[\d.]+)% in 20 sessions\)/.exec(sen);
  let face = 'No group reading tonight';
  if (g) { const n = Number(g[3]), t = n % 100, u = n % 10, ord = `${n}${t >= 11 && t <= 13 ? 'th' : u === 1 ? 'st' : u === 2 ? 'nd' : u === 3 ? 'rd' : 'th'}`, v = Number(g[5]);
    const tail = ` ${g[2]}: ${ord} of ${g[4]}, ${v < 0 ? '−' : v > 0 ? '+' : ''}${Math.abs(v).toFixed(1)}% in 20 sessions`; let name = g[1]; const room = 90 - 6 - tail.length;
    if (name.length > room) name = `${name.slice(0, Math.max(8, room - 1)).trimEnd()}…`; face = `Group ${name}${tail}`; if (face.length > 90) return null; }
  return `${face}${older ? ' · older readings ▸' : ''}`;
}
// the pace and surge chips (web/src/views/clean/FreshCards.tsx toolChips), rebuilt from tool_signals_daily.json
function toolChipsExp(t) {
  if (!t) return []; const out = [], vm = t.vs_market, ch = t.vs_market_chg20, num = (v) => typeof v === 'number' && Number.isFinite(v);
  if (num(vm)) { const w = vm > 0 ? 'faster' : vm < 0 ? 'slower' : 'same', ar = num(ch) ? (ch > 0 ? '▲' : ch < 0 ? '▼' : '') : '';
    out.push(['mswing', w, `${w === 'same' ? 'same pace as' : `moves ${w} than`} the market${ar ? ` ${ar}` : ''}`]); }
  if (t.reactor_surge && num(t.reactor)) { const d = { A: 'accumulation', D: 'distribution' }[t.reactor_dir ?? ''] ?? null; out.push(['reactor', t.reactor_dir ?? 'surge', `activity surge ${t.reactor.toFixed(1)}${d ? ` · ${d}` : ''}`]); }
  return out;
}
// a row's chips: at most six visible in the fixed order rs, base, stop, group, mswing, reactor; the rest hidden (hover / expand)
function rowExp(r, t) {
  const all = [...expChips(r), ...toolChipsExp(t)], order = ['rs', 'base', 'stop', 'group', 'mswing', 'reactor'];
  const shown = order.flatMap((a) => all.filter((c) => c[0] === a)).slice(0, 6);
  return { shown, hidden: all.filter((c) => !shown.includes(c)) };
}
