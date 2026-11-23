// TRADE › YOUR TRADES, clean look (23 Nov 2026; spec design/TRADE_JOURNAL_SPEC_2026-11-23.md, section 9). Checks: routes (#journal clean, the
// classic look lands on DESK, both Trade sub-tabs, Holdings' root intact); every section-5 element present in section-4 order at 1600 and 390
// with the synthetic sample, and every empty state on an empty store; the verdict for three fixtures (leaking, past your exit, on plan);
// hero, meters, cards and running totals equal values recomputed HERE from web/src/views/journal/sample/journal_sample.json and
// web/public/data/bars (never from app code); <= 180 face words at 1600 (svg and picture labels excluded), visualsOnFace >= 6, role="img"
// alternatives and table switches; 390 with no sideways scroll, no overlap and 44 px buttons; privacy (only same-origin static GETs during
// load, import and export; git status unchanged; the sample never stored; double import adds 0; no journal copy in the repo outside the sample
// folder); a known CSV header skips the mapping step; banned words absent; reduced motion; 4.5:1 dark contrast on the word and the chips;
// captures at 1600 x 1000 and 390 x 844, light and dark, three states, written to UX_OUT.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 UX_OUT=<dir> node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_journal_clean.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300', OUT = process.env.UX_OUT || path.resolve('.');
const ROOT = path.resolve(__dirname, '..', '..'), WEB = path.join(ROOT, 'web'), JDIR = path.join(WEB, 'src', 'views', 'journal');
const SAMPLE = JSON.parse(fs.readFileSync(path.join(JDIR, 'sample', 'journal_sample.json'), 'utf8'));
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };

/* ================= independent recomputation (spec 6.4 and 7, defaults 7.6 with risk 1% and cap 8) ================= */
const SET = { account: 150000, risk: 1, cap: 8, tol: 0.10, late: 1, lo: 0.8, hi: 1.25, micro: 0.5, valid: 3 }, E = 1e-9;
const bars = (s) => { const f = path.join(WEB, 'public', 'data', 'bars', s + '.json'); if (!fs.existsSync(f)) return null; const j = JSON.parse(fs.readFileSync(f, 'utf8')); return j.d.map((t, i) => ({ t, o: j.o[i], l: j.l[i], c: j.c[i] })); };
const addD = (d, n) => { const x = new Date(d + 'T00:00:00Z'); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
const monday = (d) => addD(d, -((new Date(d + 'T00:00:00Z').getUTCDay() + 6) % 7));
const lb = (a, d) => { let i = 0; while (i < a.length && a[i] < d) i++; return i; };
const sessions = (a, b, ds) => (ds ? lb(ds, b) - lb(ds, a) : (() => { let n = 0; for (let d = a; d < b; d = addD(d, 1)) { const w = new Date(d + 'T00:00:00Z').getUTCDay(); if (w && w !== 6) n++; } return n; })());
const sum = (a) => a.reduce((s, v) => s + v, 0);
function recompute(fx, win = '4w') {
  const { plans, fills } = SAMPLE.fixtures[fx], px = {}; for (const f of fills) if (!(f.symbol in px)) px[f.symbol] = bars(f.symbol);
  const by = {}; fills.forEach((f, i) => (by[f.symbol] ||= []).push({ f, i }));
  const eps = [], orphans = [];
  for (const a of Object.values(by)) { a.sort((x, y) => (x.f.traded_at < y.f.traded_at ? -1 : x.f.traded_at > y.f.traded_at ? 1 : x.f.side !== y.f.side ? (x.f.side === 'BUY' ? -1 : 1) : x.i - y.i));
    let held = 0, cur = null; for (const { f } of a) { if (f.side === 'BUY') { if (!held) { cur = { fills: [f], closed: false }; eps.push(cur); } else cur.fills.push(f); held += f.qty; } else if (!held) orphans.push(f); else { cur.fills.push(f); held -= f.qty; if (held <= 0) { held = 0; cur.closed = true; } } } }
  eps.sort((a, b) => (a.fills[0].traded_at < b.fills[0].traded_at ? -1 : 1));
  const used = new Set(), leaks = [], trades = [];
  for (const e of eps) {
    const f0 = e.fills[0], sym = f0.symbol, B = px[sym], ds = B ? B.map((b) => b.t) : null, d1 = f0.traded_at.slice(0, 10), bt = f0.traded_at.length > 10 ? f0.traded_at : d1 + 'T15:30:00';
    const plan = plans.filter((p) => !used.has(p.plan_id) && p.symbol === sym && p.created_at < bt && d1 >= p.plan_date && sessions(p.plan_date, d1, ds) < p.valid_sessions).sort((a, b) => (a.created_at < b.created_at ? 1 : -1))[0] || null;
    if (plan) used.add(plan.plan_id);
    const buys = e.fills.filter((f) => f.side === 'BUY'), sells = e.fills.filter((f) => f.side === 'SELL'), Q = sum(buys.map((f) => f.qty)), cost = sum(buys.map((f) => f.qty * f.price)), f = cost / Q;
    const S = sum(sells.map((x) => x.qty)), pro = sum(sells.map((x) => x.qty * x.price)), x = S ? pro / S : null, last = B ? B[B.length - 1] : null, held = e.closed ? 0 : Q - S;
    const t = { sym, key: f0.fill_id, first: d1, last: e.fills[e.fills.length - 1].traded_at.slice(0, 10), open: !e.closed, plan, result: e.closed ? pro - cost : null, mark: !e.closed && last ? pro + held * last.c - cost : null, chips: [] };
    if (plan) {
      const b = plan.buy_price, s0 = plan.exit_price, P = plan.shares, r = b - s0, R = P * r, m = plan.max_fill;
      const gap = (f - b) / r, above = m != null && buys.some((y) => y.price > m + E), eoff = gap > SET.tol + E || above; t.gap = gap; t.above = above; t.eoff = eoff;
      if (eoff) leaks.push({ k: 'entry', d: d1, rs: Math.min(Q, P) * Math.max(0, f - b) });
      // exit
      let d0 = -1; const end = t.open ? B.length - 1 : Math.min(B.length - 1, lb(ds, t.last));
      for (let i = lb(ds, addD(d1, 1)); i <= end; i++) if (B[i].c < s0 - E) { d0 = i; break; }
      t.k = null; t.late = false; t.gapExit = false;
      if (d0 >= 0) { const k = Math.max(0, end - d0 - SET.late); t.k = k; t.late = k >= 1; let left = P; const parts = sells.filter((y) => y.price < s0 - E).map((y) => { const q = Math.min(y.qty, Math.max(0, left)); left -= q; return { d: y.traded_at.slice(0, 10), rs: q * (s0 - y.price) }; });
        const rs = sum(parts.map((p) => p.rs)); t.exitRs = rs; t.gapExit = k === 0 && rs > 0; if (t.late) parts.forEach((p) => p.rs > 0 && leaks.push({ k: 'exit', d: p.d, rs: p.rs })); else if (rs > 0) t.greyExit = rs;
        if (t.open) t.pending = Math.min(held, P) * Math.max(0, s0 - last.c); t.d0 = ds[d0]; t.lastClose = last; }
      const A = Q * (f - s0), vp = A / R, vr = A / (SET.account * SET.risk / 100); t.vp = vp; t.vr = vr; t.soff = vp < SET.lo - E || vp > SET.hi + E; t.micro = vr < SET.micro - E;
      if (e.closed && t.soff) { const v = (Q - P) * (x - f); if (v < 0) leaks.push({ k: 'size', d: t.last, rs: -v }); }
      t.R = R;
    }
    trades.push(t);
  }
  const weeks = {}; for (const t of trades) (weeks[monday(t.first)] ||= []).push(t);
  for (const [wk, ts] of Object.entries(weeks)) { const over = ts.slice(SET.cap); over.forEach((t) => { t.over = true; }); const tot = sum(over.filter((t) => t.result != null).map((t) => t.result)); if (tot < 0) leaks.push({ k: 'count', d: over.map((t) => t.last).sort().at(-1), rs: -tot }); }
  for (const t of trades) { t.off = !!t.plan && (t.eoff || t.late || t.soff || !!t.over);
    if (!t.plan) t.chips = ['No plan']; else { if (t.eoff) t.chips.push(`Bought late ${t.gap >= 0 ? '+' : '−'}${Math.abs(t.gap).toFixed(1)}x${t.above ? ', past highest' : ''}`);
      if (t.late) t.chips.push(t.open ? `Past your exit: ${t.k} sess.` : `Sold late ${t.k} sess.`); else if (t.gapExit) t.chips.push('Sold late 0 sess.: gap');
      if (t.soff) t.chips.push(`Size off plan ${t.vp.toFixed(1)}x`); else if (t.micro) t.chips.push('Much smaller than your rule'); if (t.over) t.chips.push('Past the weekly cap');
      if (!(t.eoff || t.late || t.soff || t.over)) t.chips.unshift('On plan'); } }
  const lastFill = fills.filter((f) => !orphans.includes(f) || true).map((f) => f.traded_at.slice(0, 10)).sort().at(-1);
  const lastClose = Object.entries(px).filter(([s, b]) => b && trades.some((t) => t.sym === s)).map(([, b]) => b.at(-1).t).sort().at(-1);
  const asOf = [lastFill, lastClose].sort().at(-1), start = win === 'all' ? null : addD(asOf, -({ '4w': 28, '13w': 91 }[win] - 1));
  const inW = (d) => start == null || d >= start, wt = trades.filter((t) => t.open || inW(t.last));
  const hero = ['exit', 'entry', 'size', 'count'].map((k) => [k, sum(leaks.filter((l) => l.k === k && inW(l.d)).map((l) => l.rs))]).sort((a, b) => b[1] - a[1]);
  const closed = wt.filter((t) => t.result != null && inW(t.last)), result = closed.length ? sum(closed.map((t) => t.result)) : null;
  const past = wt.filter((t) => t.open && t.late), off = wt.filter((t) => t.off).length, np = wt.filter((t) => !t.plan).length;
  const VERB = { exit: 'Selling late', entry: 'Buying late', size: 'Sizing off plan', count: 'Too many trades' }, ph = { '4w': 'in the last 4 weeks', '13w': 'in the last 13 weeks', all: 'across all your trades' }[win];
  const inr = (v) => `${v < 0 ? '−' : ''}₹${Math.round(Math.abs(v)).toLocaleString('en-IN')}`, dS = (d) => new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
  let word, say;
  if (!wt.length) { word = 'No trades'; say = `No trades on file for the last ${win === '4w' ? 4 : 13} weeks.`; }
  else if (past.length) { const p = past[0]; word = 'Past your exit'; say = `${p.sym} is ${p.k} session${p.k === 1 ? '' : 's'} past the exit price you wrote: ${inr(p.pending)} under it at the ${dS(p.lastClose.t)} close.`; }
  else if (off || np || Object.values(weeks).some((w) => w.length > SET.cap)) { word = 'Leaking'; say = `${hero[0][1] > 0 ? `${VERB[hero[0][0]]} cost ${inr(hero[0][1])} ${ph}, the most of four leaks; ` : `Nothing was lost to the four leaks ${ph}; `}${off} of ${wt.length} trades went off plan.${np ? ` ${np} had no plan.` : ''}`; }
  else { word = 'On plan'; say = wt.length === 1 ? `The one trade ${ph} kept to its plan.` : `All ${wt.length} trades ${ph} kept to their plans.`; }
  const run = Object.fromEntries(['exit', 'entry', 'size', 'count'].map((k) => [k, Math.round(sum(leaks.filter((l) => l.k === k).map((l) => l.rs)))]));
  const cards = [...wt].sort((a, b) => (a.first < b.first ? 1 : -1));
  const meters = { entry: [wt.filter((t) => t.plan).length, wt.filter((t) => t.eoff).length], size: [wt.filter((t) => t.plan).length, wt.filter((t) => t.soff).length], exit: [wt.filter((t) => t.d0).length, wt.filter((t) => t.late).length] };
  return { trades, wt, hero, result, word, say, run, cards, meters, orphans, asOf, lastFill, lastClose, inr };
}

/* ================= browser ================= */
const IDS16 = ['TJ-Q', 'TJ-WINDOW', 'TJ-WORD', 'TJ-SAY', 'TJ-ACT', 'TJ-HERO', 'TJ-RESULT', 'TJ-TRADES', 'TJ-CARD', 'TJ-MORE', 'TJ-M-ENTRY', 'TJ-M-EXIT', 'TJ-M-SIZE', 'TJ-M-COUNT', 'TJ-RUN', 'TJ-TRAY', 'TJ-PRIV', 'TJ-EXPORT', 'TJ-IMPORT', 'TJ-SET', 'TJ-DATE', 'TJ-SAMPLE'];
const BANNED = /\b(edge|alpha|beats|signal|should|recommend|stop-loss|R-multiple|buy now|sell now)\b/i;
const gitStatus = () => execSync('git status --porcelain', { cwd: ROOT }).toString();

(async () => {
  const b = await chromium.launch(), git0 = gitStatus();
  const reqs = [];
  const open = async (route, w = 1600, opt = {}) => {
    const c = await b.newContext({ viewport: { width: w, height: w > 500 ? 1000 : 844 }, acceptDownloads: true, reducedMotion: opt.reduced ? 'reduce' : 'no-preference' });
    if (opt.theme) await c.addInitScript((t) => { try { localStorage.setItem('satmaps-theme', t); } catch {} }, opt.theme);
    const p = await c.newPage(), errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('request', (r) => reqs.push([r.method(), r.url(), route]));
    await p.goto(`${BASE}/?desk=${opt.look || 'clean'}#${route}`, { waitUntil: 'load' }); await p.waitForSelector(opt.look === 'classic' ? '.sm-masthead' : '[data-el=TJ-DATE]', { timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(1200); return { c, p, errs };
  };
  const el = (p) => p.evaluate((ids) => Object.fromEntries(ids.map((k) => [k, [...document.querySelectorAll(`[data-el=${k}]`)].filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.right), Math.round(r.bottom + scrollY)]; })])), IDS16);

  // ---- routes
  { const { c, p, errs } = await open('journal');
    const s = await p.evaluate(() => ({ root: !!document.querySelector('main[data-el=TJ]'), subs: [...document.querySelectorAll('.sn-mast[data-page=trade] .sn-subnav .sn-tab')].map((a) => [a.dataset.nav, a.textContent.trim(), a.getAttribute('aria-current')]), page: document.querySelector('.sn-page[aria-current]')?.dataset.page }));
    check(s.root && s.page === 'trade' && JSON.stringify(s.subs) === JSON.stringify([['holdings', 'Holdings', null], ['journal', 'Your trades', 'page']]), '#journal (clean): its screen, page Trade, sub-tabs Holdings | Your trades with Your trades current (TJ-SUBTAB)', s);
    await p.locator('.sn-tab[data-nav=holdings]').click(); await p.waitForSelector('main[data-el=HC]', { timeout: 30000 }).catch(() => {});
    check(await p.evaluate(() => !!document.querySelector('main[data-el=HC]') && !!document.querySelector('[data-el=HC-HERO]') && location.hash === '#holdings'), 'the Holdings sub-tab still opens Holdings with its HC elements', null);
    await p.locator('.sn-tab[data-nav=journal]').click(); await p.waitForSelector('main[data-el=TJ]', { timeout: 30000 }).catch(() => {});
    check(await p.evaluate(() => location.hash === '#journal' && !!document.querySelector('main[data-el=TJ]')), 'the Your trades sub-tab opens #journal in one click', null);
    check(errs.length === 0, 'routes: no page error', errs); await c.close(); }
  { const { c, p } = await open('journal', 1600, { look: 'classic' });
    check(await p.evaluate(() => !!document.querySelector('[data-desk="1"]') && !document.querySelector('main[data-el=TJ]')), 'classic look, #journal (clean only): lands on DESK', null); await c.close(); }

  // ---- three fixtures: verdict, hero, meters, cards, running totals, at 1600; captures
  for (const [fx, route] of [['leaking', 'journal/sample'], ['late', 'journal/sample-late'], ['onplan', 'journal/sample-onplan']]) {
    const R = recompute(fx), { c, p, errs } = await open(route);
    const v = await p.evaluate(() => { const g = (k) => document.querySelector(`[data-el=${k}]`), hero = g('TJ-HERO');
      return { word: g('TJ-WORD').textContent, say: g('TJ-SAY').textContent, past: !!g('TJ-PAST'), sample: g('TJ-SAMPLE')?.textContent ?? null,
        hero: [...hero.querySelectorAll('g[data-kind]')].map((x) => [x.dataset.kind, Number(x.dataset.rs)]), heroFill: [...hero.querySelectorAll('g[data-kind] rect:nth-of-type(2)')].map((r) => r.getAttribute('fill')), heroTitle: hero.querySelector('[data-pc=title]').textContent,
        result: g('TJ-RESULT').dataset.result, cards: [...document.querySelectorAll('[data-el=TJ-CARD]')].map((x) => [x.dataset.sym, Number(x.dataset.result), x.dataset.chips]),
        nTrades: Number(g('TJ-TRADES').dataset.n), runs: Object.fromEntries([...document.querySelectorAll('[data-el=TJ-RUN]')].map((x) => [x.dataset.kind, Number(x.dataset.total)])),
        mEntry: [g('TJ-M-ENTRY').dataset.n, g('TJ-M-ENTRY').dataset.off].map(Number), mSize: [g('TJ-M-SIZE').dataset.n, g('TJ-M-SIZE').dataset.off].map(Number), mExit: [g('TJ-M-EXIT').dataset.n, g('TJ-M-EXIT').dataset.late].map(Number),
        tray: g('TJ-TRAY')?.dataset.n ?? null, date: g('TJ-DATE').textContent, stored: (() => { try { return localStorage.getItem('satmaps-journal-1'); } catch { return 'blocked'; } })() }; });
    check(v.word === R.word && v.say === R.say, `${fx}: verdict word and sentence = recomputed ("${R.word}")`, [v.word, v.say, R.say]);
    check(v.past === false, `${fx}: TJ-PAST not drawn (no second open trade past its exit; with the word "Past your exit" the line would repeat the sentence)`, v.past);
    check(JSON.stringify(v.hero) === JSON.stringify(R.hero.map(([k, rs]) => [k, Math.round(rs)])), `${fx}: hero bars ranked = recomputed rupees per leak in 4 weeks`, [v.hero, R.hero]);
    check(R.hero[0][1] > 0 ? v.heroFill[0] === 'var(--dc-amber)' && v.heroFill.slice(1).every((f) => f !== 'var(--dc-amber)') && v.heroTitle.endsWith(R.inr(R.hero[0][1])) : v.heroTitle === 'Nothing lost to the four leaks in this window.', `${fx}: the largest bar amber, the rest grey; hero title names it`, [v.heroFill, v.heroTitle]);
    check(String(R.result == null ? '' : Math.round(R.result)) === v.result, `${fx}: TJ-RESULT = closed trades in the window, before charges`, [v.result, R.result]);
    check(v.nTrades === R.wt.length && JSON.stringify(v.cards) === JSON.stringify(R.cards.slice(0, 8).map((t) => [t.sym, Math.round(t.result ?? t.mark), t.chips.join('|')])), `${fx}: cards newest first (8 on desktop): symbol, result, chips = recomputed`, [v.cards.slice(0, 3), R.cards.slice(0, 3).map((t) => [t.sym, t.chips])]);
    check(Object.keys(R.run).every((k) => v.runs[k] === R.run[k]) && Object.keys(v.runs).length === 4, `${fx}: four running totals (all history) = recomputed`, [v.runs, R.run]);
    check(JSON.stringify(v.mEntry) === JSON.stringify(R.meters.entry) && JSON.stringify(v.mSize) === JSON.stringify(R.meters.size) && JSON.stringify(v.mExit) === JSON.stringify(R.meters.exit), `${fx}: meter counts (entry, size, exit) = recomputed`, [v.mEntry, v.mSize, v.mExit, R.meters]);
    if (fx === 'leaking') check(v.tray === String(R.orphans.length + R.wt.filter((t) => !t.plan).length), 'leaking: TJ-TRAY counts the orphan sell and the No plan trade', v.tray);
    check(!!v.sample && /invented trades, not yours/.test(v.sample) && v.stored === null, `${fx}: TJ-SAMPLE banner drawn; the sample is not written to the browser's storage`, [v.sample, v.stored]);
    check(v.date === `Your trades to ${new Date(R.lastFill + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })}; prices to ${new Date(R.lastClose + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })}.`, `${fx}: TJ-DATE = last fill and last close used`, v.date);
    if (fx === 'leaking') {
      // 13 weeks / All windows
      for (const wn of ['13w', 'all']) { await p.locator(`[data-el=TJ-WINDOW] button >> nth=${wn === '13w' ? 1 : 2}`).click(); await p.waitForTimeout(300); const R2 = recompute(fx, wn);
        const s2 = await p.evaluate(() => [document.querySelector('[data-el=TJ-SAY]').textContent, document.querySelector('[data-el=TJ-TRADES]').dataset.n]);
        check(s2[0] === R2.say && Number(s2[1]) === R2.wt.length, `leaking, window ${wn}: sentence and trade count = recomputed`, [s2, R2.say]); }
      await p.locator('[data-el=TJ-WINDOW] button >> nth=0').click(); await p.waitForTimeout(300);
      // face: words, visuals, alternatives, tables, banned words
      const face = await p.evaluate(() => { const main = document.querySelector('main[data-el=TJ]'), vis = (e) => { const s = getComputedStyle(e); return s.visibility !== 'hidden' && s.display !== 'none' && e.getClientRects().length; };
        let n = 0; const wk = document.createTreeWalker(main, NodeFilter.SHOW_TEXT); for (let t = wk.nextNode(); t; t = wk.nextNode()) { const e = t.parentElement; if (!e || e.closest('svg') || e.closest('[data-pc=img]') || e.closest('[role=img]') || !vis(e)) continue; if (e.getBoundingClientRect().top >= 1000) continue; n += t.textContent.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length; }
        const imgs = [...main.querySelectorAll('[role=img]')].filter(vis), onFace = imgs.filter((e) => e.getBoundingClientRect().top < 1000).length;
        return { n, onFace, alts: imgs.every((e) => (e.getAttribute('aria-label') || '').length > 12), switches: main.querySelectorAll('[data-pc=switch]').length, text: main.innerText }; });
      check(face.n <= 180, `1600 x 1000 face: <= 180 words of prose (labels inside pictures not counted) (${face.n})`, face.n);
      check(face.onFace >= 6, `visualsOnFace >= 6 (${face.onFace})`, face.onFace);
      check(face.alts && face.switches === 5, 'every picture has a role="img" text alternative; hero and four meters have a "show as table" switch', [face.alts, face.switches]);
      await p.locator('[data-el=TJ-HERO] [data-pc=switch]').click(); const tb = await p.evaluate(() => [...document.querySelectorAll('[data-el=TJ-HERO] [data-pc=table] tbody tr')].map((r) => r.cells[0].textContent));
      check(tb.length === 4, 'hero "show as table": four leaks as rows', tb); await p.locator('[data-el=TJ-HERO] [data-pc=switch]').click();
      check(!BANNED.test(face.text), 'banned words absent from the rendered text (edge, alpha, beats, signal, should, recommend, stop-loss, R-multiple, buy now, sell now)', (face.text.match(BANNED) || [])[0]);
      // order at 1600 (spec 4.1)
      const o = await el(p), t = (k, i = 0) => (o[k][i] || [])[1], l = (k) => (o[k][0] || [])[0];
      const present = IDS16.filter((k) => !o[k].length);
      check(!present.length && o['TJ-RUN'].length === 4 && o['TJ-CARD'].length === 8, '1600: every section-5 element present (4 running totals, 8 cards)', present);
      check(t('TJ-Q') < t('TJ-WORD') && t('TJ-WORD') < t('TJ-ACT') && t('TJ-ACT') < t('TJ-HERO') && Math.abs(t('TJ-HERO') - t('TJ-TRADES')) < 4 && l('TJ-TRADES') > o['TJ-HERO'][0][2] && o['TJ-M-ENTRY'][0][1] > o['TJ-TRADES'][0][3] - 2
        && ['TJ-M-ENTRY', 'TJ-M-EXIT', 'TJ-M-SIZE', 'TJ-M-COUNT'].every((k, i, a) => !i || (l(k) > l(a[i - 1]) && Math.abs(t(k) - t(a[0])) < 4)) && t('TJ-TRAY') > o['TJ-M-COUNT'][0][3] - 2 && t('TJ-PRIV') > t('TJ-TRAY') && t('TJ-DATE') >= t('TJ-PRIV') && Math.abs(t('TJ-Q') - t('TJ-WINDOW')) < 30 && l('TJ-WINDOW') > l('TJ-Q'),
        '1600: section-4.1 order: question + window, word + sentence, actions; hero | trades side by side; four meters in one row; tray, privacy line, buttons + date', o);
      await p.screenshot({ path: path.join(OUT, 'journal_sample_1600_light.png') });
      // drawers open and close
      for (const [btn, d] of [['TJ-ACT >> button >> nth=0', 'TJ-PLAN-FORM'], ['TJ-ACT >> button >> nth=1', 'TJ-FILLS'], ['TJ-SET', 'TJ-SET-DRAWER'], ['TJ-CARD >> nth=0', 'TJ-CARD-DRAWER']]) {
        const [a0, ...rest] = btn.split(' >> '); await p.locator([`[data-el=${a0}]`, ...rest].join(' >> ')).click(); await p.waitForSelector(`[data-el=${d}]`, { timeout: 5000 }).catch(() => {});
        const ok = await p.evaluate((d) => !!document.querySelector(`[data-el=${d}][role=dialog]`), d); if (d === 'TJ-CARD-DRAWER') check(await p.evaluate(() => !!document.querySelector('[data-el=TJ-CARD].is-sel[data-act="1"]')), 'the selected trade card is marked (Electric Blue under data-act)', null);
        if (d === 'TJ-PLAN-FORM') await p.screenshot({ path: path.join(OUT, 'journal_drawer_plan_1600.png') });
        await p.keyboard.press('Escape'); await p.waitForTimeout(150); check(ok && !(await p.evaluate((d) => !!document.querySelector(`[data-el=${d}]`), d)), `drawer ${d} opens over the face and closes with Escape`, d); }
    }
    for (const theme of ['light', 'dark']) { const { c: c2, p: p2 } = await open(route, 1600, { theme }); await p2.screenshot({ path: path.join(OUT, `journal_${fx}_1600_${theme}.png`) });
      if (theme === 'dark' && fx === 'leaking') {
        const con = await p2.evaluate(() => { const rgb = (s) => (s.match(/[\d.]+/g) || []).slice(0, 3).map(Number), L = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
          const ratio = (a, b) => { const [x, y] = [L(a), L(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
          const bgOf = (e) => { for (let x = e; x; x = x.parentElement) { const b = getComputedStyle(x).backgroundColor; if (b && !/rgba\(0, 0, 0, 0\)|transparent/.test(b)) return rgb(b); } return [255, 255, 255]; };
          return [...document.querySelectorAll('[data-el=TJ-WORD], [data-el=TJ-CARD] .st-chip')].map((e) => [e.textContent, Math.round(ratio(rgb(getComputedStyle(e).color), bgOf(e)) * 10) / 10]); });
        check(con.length > 3 && con.every((x) => x[1] >= 4.5), 'dark: the verdict word and every chip read at 4.5:1 or better', con.filter((x) => x[1] < 4.5)); }
      await c2.close(); }
    check(errs.length === 0, `${fx}: no page error`, errs); await c.close();
  }

  // ---- 390 with the sample: order (spec 4.2), no sideways scroll, no overlap, 44 px buttons
  for (const theme of ['light', 'dark']) {
    const { c, p, errs } = await open('journal/sample', 390, { theme });
    if (theme === 'light') {
      const o = await el(p), t = (k) => (o[k][0] || [])[1];
      check(['TJ-Q', 'TJ-WINDOW', 'TJ-WORD', 'TJ-SAY', 'TJ-ACT', 'TJ-HERO', 'TJ-M-ENTRY', 'TJ-M-EXIT', 'TJ-M-SIZE', 'TJ-M-COUNT', 'TJ-TRADES', 'TJ-TRAY', 'TJ-PRIV', 'TJ-DATE'].every((k, i, a) => !i || t(k) > t(a[i - 1])) && o['TJ-CARD'].length === 5 && o['TJ-MORE'].length === 1,
        '390: section-4.2 order: question, window, word, sentence, actions, hero, four meters, trades (5 cards + Show all), tray, privacy, date', Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v[0] && v[0][1]])));
      const fit = await p.evaluate(() => { const blocks = [...document.querySelectorAll('main[data-el=TJ] > *, [data-el=TJ-CARD]')].filter((e) => e.getClientRects().length).map((e) => e.getBoundingClientRect());
        let ov = 0; for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) { const a = blocks[i], b = blocks[j]; const inside = (x, y) => x.left >= y.left - 1 && x.right <= y.right + 1 && x.top >= y.top - 1 && x.bottom <= y.bottom + 1; if (inside(a, b) || inside(b, a)) continue; if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2) ov++; }
        const btn = [...document.querySelectorAll('main[data-el=TJ] button, [data-el=TJ-CARD]')].filter((e) => e.getClientRects().length).map((e) => [e.textContent.trim().slice(0, 20), Math.round(e.getBoundingClientRect().height)]).filter((x) => x[1] < 44 && !/Show as/.test(x[0]));
        return { sx: document.documentElement.scrollWidth - innerWidth, ov, btn }; });
      check(fit.sx <= 0 && fit.ov === 0, '390: no sideways scroll; no two blocks or cards overlap', fit);
      check(fit.btn.length === 0, '390: every button and card at least 44 px tall (the pictures\' table switches are links in the kit)', fit.btn);
    }
    await p.screenshot({ path: path.join(OUT, `journal_sample_390_${theme}.png`) });
    const { c: c3, p: p3 } = await open('journal/sample-late', 390, { theme }); await p3.screenshot({ path: path.join(OUT, `journal_late_390_${theme}.png`) }); await c3.close();
    check(errs.length === 0, `390 ${theme}: no page error`, errs); await c.close();
  }

  // ---- empty store: every empty state, then the CSV mapping, a known header, export, import twice, privacy
  { const { c, p, errs } = await open('journal');
    const e = await p.evaluate(() => { const g = (k) => document.querySelector(`[data-el=${k}]`), tx = (k) => g(k)?.textContent ?? null;
      return { word: tx('TJ-WORD'), say: tx('TJ-SAY'), past: !!g('TJ-PAST'), heroTitle: g('TJ-HERO').querySelector('[data-pc=title]').textContent, heroRs: [...g('TJ-HERO').querySelectorAll('g[data-kind]')].map((x) => Number(x.dataset.rs)),
        result: tx('TJ-RESULT'), trades: g('TJ-TRADES').textContent, card: !!g('TJ-CARD'), more: !!g('TJ-MORE'), entry: g('TJ-M-ENTRY').querySelector('[data-pc=empty]')?.textContent, exit: g('TJ-M-EXIT').querySelector('[data-pc=empty]')?.textContent, size: g('TJ-M-SIZE').querySelector('[data-pc=empty]')?.textContent,
        weeks: g('TJ-M-COUNT').querySelectorAll('g[data-week]').length, cap: g('TJ-M-COUNT').dataset.cap, runs: [...document.querySelectorAll('[data-el=TJ-RUN]')].map((x) => Number(x.dataset.total)), tray: !!g('TJ-TRAY'), priv: tx('TJ-PRIV'), date: tx('TJ-DATE'), sample: !!g('TJ-SAMPLE'), act: [...g('TJ-ACT').querySelectorAll('button')].map((b) => b.textContent), btns: ['TJ-EXPORT', 'TJ-IMPORT', 'TJ-SET'].map((k) => !!g(k)) }; });
    check(e.word === 'No trades' && e.say === 'No trades on file for the last 4 weeks.' && !e.past, 'empty: "No trades" and its sentence; TJ-PAST not drawn', e);
    check(e.heroTitle === 'Nothing lost to the four leaks in this window.' && e.heroRs.join() === '0,0,0,0' && e.result === 'No closed trades in this window.', 'empty: hero = four zero bars and "Nothing lost ..."; TJ-RESULT empty line', e);
    check(/No trades yet\. Plans you write appear here once a buy matches them\./.test(e.trades) && !e.card && !e.more, 'empty: trades panel empty line; no TJ-MORE', e.trades);
    check(e.entry === 'No matched buys in this window.' && e.exit === 'No trade reached its exit price in this window.' && e.size === 'No matched trades in this window.' && e.weeks === 13 && e.cap === '8' && e.runs.join() === '0,0,0,0', 'empty: meter empty lines; 13 empty weeks with the cap line (8); four flat running totals at ₹0', e);
    check(!e.tray && e.priv === 'Nothing stored yet.' && e.date === 'No trades on file.' && !e.sample && e.act.join() === 'Write a plan,Add fills' && e.btns.every(Boolean), 'empty: no tray, "Nothing stored yet.", "No trades on file.", no sample banner; actions and Export / Import / Settings present', e);
    for (const theme of ['light', 'dark']) for (const w of [1600, 390]) { const { c: c2, p: p2 } = await open('journal', w, { theme }); await p2.screenshot({ path: path.join(OUT, `journal_empty_${w}_${theme}.png`) }); await c2.close(); }

    reqs.length = 0;
    // CSV: unknown header -> TJ-MAP; ambiguous dates must be chosen; then a known header skips TJ-MAP
    const csv = path.join(JDIR, 'sample', 'dhan_like_sample.csv');
    await p.locator('[data-el=TJ-ACT] button >> nth=1').click(); await p.setInputFiles('[data-el=TJ-FILE]', csv); await p.waitForSelector('[data-el=TJ-MAP]', { timeout: 5000 }).catch(() => {});
    const m1 = await p.evaluate(() => ({ map: !!document.querySelector('[data-el=TJ-MAP]'), amb: document.querySelector('[data-el=TJ-MAP]')?.dataset.ambiguous, okDisabled: document.querySelector('[data-el=TJ-MAP-OK]')?.disabled }));
    check(m1.map && m1.amb === '1' && m1.okDisabled === true, 'a new CSV header opens TJ-MAP; every date fits day-month and month-day, so the owner must choose before saving', m1);
    await p.selectOption('[data-el=TJ-DATEFMT]', 'dmy'); await p.locator('[data-el=TJ-MAP-OK]').click(); await p.waitForSelector('[data-el=TJ-PREVIEW]', { timeout: 5000 }).catch(() => {});
    const pv = await p.evaluate(() => ({ ...document.querySelector('[data-el=TJ-PREVIEW]').dataset, text: document.querySelector('[data-el=TJ-PREVIEW]').textContent }));
    check(pv.new === '4' && pv.dup === '0' && pv.bad === '1' && /line 6: quantity is empty/.test(pv.text), 'preview: 4 new fills, 0 on file, 1 row not read with its line and reason; nothing saved before confirming', pv);
    await p.locator('[data-el=TJ-PREVIEW] .tj-b1').click(); await p.keyboard.press('Escape'); await p.waitForTimeout(300);
    await p.locator('[data-el=TJ-ACT] button >> nth=1').click(); await p.setInputFiles('[data-el=TJ-FILE]', csv); await p.waitForSelector('[data-el=TJ-PREVIEW]', { timeout: 5000 }).catch(() => {});
    const pv2 = await p.evaluate(() => ({ map: !!document.querySelector('[data-el=TJ-MAP]'), ...document.querySelector('[data-el=TJ-PREVIEW]')?.dataset }));
    check(!pv2.map && pv2.known === '1' && pv2.new === '0' && pv2.dup === '4', 'the same header again skips TJ-MAP (saved mapping); re-import adds 0 (4 already on file)', pv2);
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    const after = await p.evaluate(() => ({ n: Number(document.querySelector('[data-el=TJ-TRADES]').dataset.n), priv: document.querySelector('[data-el=TJ-PRIV]').textContent, stored: JSON.parse(localStorage.getItem('satmaps-journal-1') || 'null') }));
    check(after.stored && after.stored.fills.length === 4 && after.stored.mappings.length === 1 && /^Stored only in this browser \(127\.0\.0\.1:\d+\), never sent anywhere\./.test(after.priv), 'saved in localStorage only (4 fills, 1 mapping); TJ-PRIV names the origin', after.priv);
    // export
    const [dl] = await Promise.all([p.waitForEvent('download'), p.locator('[data-el=TJ-EXPORT]').click()]); const exPath = path.join(OUT, 'journal_export_check.json'); await dl.saveAs(exPath);
    const ex = JSON.parse(fs.readFileSync(exPath, 'utf8'));
    check(/^satmaps-journal-\d{4}-\d{2}-\d{2}\.json$/.test(dl.suggestedFilename()) && ex.schema === 'satmaps-journal-1' && ex.fills.length === 4 && !!ex.meta.last_export, 'Export downloads satmaps-journal-YYYY-MM-DD.json (schema satmaps-journal-1) with every fill', dl.suggestedFilename());
    // import a copy of the leaking fixture twice: the second adds 0
    const imp = { schema: 'satmaps-journal-1', plans: SAMPLE.fixtures.leaking.plans, fills: SAMPLE.fixtures.leaking.fills, mappings: [], settings: {}, matches: {}, ignored: [], meta: { last_export: null, updated_at: '2026-11-23T20:00:00', changed_since_export: false } };
    const impPath = path.join(OUT, 'journal_import_check.json'); fs.writeFileSync(impPath, JSON.stringify(imp));
    await p.setInputFiles('[data-el=TJ-IMPORT-FILE]', impPath); await p.waitForTimeout(400); const n1 = await p.textContent('.tj-note');
    await p.setInputFiles('[data-el=TJ-IMPORT-FILE]', impPath); await p.waitForTimeout(400); const n2 = await p.textContent('.tj-note');
    check(new RegExp(`${imp.plans.length + imp.fills.length} added`).test(n1) && /: 0 added, 0 updated/.test(n2), 'Import merges by id; importing the same file twice adds 0 the second time', [n1, n2]);
    await p.locator('.tj-note button').click(); await p.waitForTimeout(200);
    check(await p.evaluate(() => JSON.parse(localStorage.getItem('satmaps-journal-1')).fills.length === 4 + 23), 'Undo restores the store as it was before the last import', null);
    const bad = reqs.filter(([m, u]) => m !== 'GET' || !u.startsWith(BASE) || (/\/data\//.test(u) && !/\/data\/(bars\/[A-Z0-9&_-]+\.json|poly_read\.json|positions_copilot\.json|data_dates\.json)(\?|$)/.test(u)));
    check(bad.length === 0, `privacy: during load, CSV import, export and import only same-origin static GETs (${reqs.length} requests)`, bad.slice(0, 4));
    check(errs.length === 0, 'empty store and import flow: no page error', errs); await c.close(); }

  // ---- reduced motion
  { const { c, p } = await open('journal/sample', 1600, { reduced: true });
    check(await p.evaluate(() => [...document.querySelectorAll('main[data-el=TJ] .pc-in')].every((e) => getComputedStyle(e).animationName === 'none')), 'reduced motion: no mark animates', null); await c.close(); }

  // ---- repository: unchanged by the run; no journal copy outside the sample folder
  check(gitStatus() === git0, 'git status --porcelain unchanged by the run (nothing written into the repo)', null);
  const hits = execSync("git ls-files -co --exclude-standard -- '*.json' | xargs -r grep -l 'satmaps-journal-1\"' || true", { cwd: ROOT, maxBuffer: 1 << 26, shell: '/bin/bash' }).toString().split('\n').filter((f) => f && !f.startsWith('web/src/views/journal/sample/'));
  check(hits.length === 0, 'no file with schema satmaps-journal-1 in the repo outside web/src/views/journal/sample/', hits);
  check(SAMPLE.synthetic === true && SAMPLE.schema !== 'satmaps-journal-1', 'the sample file is marked synthetic and carries its own schema', SAMPLE.schema);

  await b.close();
  console.log(`\n${pass} of ${pass + fail} PASS${fail ? `, ${fail} FAIL` : ''}`); console.log(`captures: ${OUT}`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
