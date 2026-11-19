// PATTERNS FORMING on Tonight's read (19 Nov 2026): every number drawn equals patterns_tonight.json, and its grades equal design/data/daily_patterns.json.
//  1. files on disk; tonight's file names the study and the definitions it was made from; every grade and past number = the study file;
//  2. one row a pattern, in file order: grade word, new-tonight count against the usual evening, bar and tick lengths to one scale;
//  3. the lean picture: dot at the past excess, range from the 90% range, on one axis with zero in the middle; teal only for a lean up, amber only for "fades";
//  4. names: the first six stocks of the file in order, a "+N" for the rest; a click opens the stock card;
//  5. the title names exactly the patterns that are busier than usual (half as many again and 3 more); the foot's counts follow the grades;
//  6. missing file: one plain line, the rest of the page drawn; 390 px no sideways scroll; dark theme; within 180 words outside names; no page error.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 [UX_OUT=<dir>] node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_patterns_clean.cjs
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300', OUT = process.env.UX_OUT || '';
const R = (f) => JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', f), 'utf8'));
const D = R('web/public/data/patterns_tonight.json'), S = R('design/data/daily_patterns.json');
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const sg = (v, d = 2) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}`;
const WORD = { high: 'tends to go on', medium: 'slight lean up', low: 'no reliable lean', fades: 'tends to lag after', 'too few': 'too few cases' };
const busy = (p) => p.usual_new_per_evening != null && p.new_tonight >= 1.5 * p.usual_new_per_evening && p.new_tonight - p.usual_new_per_evening >= 3;
const X = (v) => 50 + (Math.max(-1.5, Math.min(1.5, v)) / 1.5) * 50;

(async () => {
  check(D.patterns.length === 7 && D._meta.study === 'design/data/daily_patterns.json' && D._meta.core_md5 === S._meta.core_md5, '1. tonight\'s file: seven patterns, made from the same definitions as the study', [D._meta.core_md5, S._meta.core_md5]);
  check(D.patterns.every((p) => { const g = S.patterns[p.code].graded; return p.grade === g.grade && Object.keys(p.past).every((k) => JSON.stringify(p.past[k]) === JSON.stringify(g[k])); }), '1. every grade and past number = the study file', D.patterns.map((p) => p.grade));
  const b = await chromium.launch(); const errs = [];
  const open = async (w, route) => { const p = await b.newPage({ viewport: { width: w, height: 1000 } }); p.on('pageerror', (e) => errs.push(String(e))); if (route) await p.route(route[0], route[1]);
    await p.goto(BASE + '/?desk=clean#read', { waitUntil: 'load' }); await p.reload({ waitUntil: 'load' }); await p.waitForSelector('[data-el=RD-PATTERNS]', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(1500); return p; };
  const p = await open(1600);
  const g = await p.evaluate(() => { const c = document.querySelector('[data-el=RD-PATTERNS]'); const k = c.cloneNode(true); k.querySelectorAll('[data-el=PT-NAMES], title').forEach((t) => t.remove());
    return { session: c.dataset.session, busy: c.dataset.busy, title: c.querySelector('h2').textContent, sub: c.querySelector('[data-el=PT-SUB]').textContent, words: k.textContent.trim().split(/\s+/).length, foot: c.querySelector('[data-el=PT-FOOT]').textContent, money: c.querySelector('[data-el=PT-MONEY]').textContent,
      rows: [...c.querySelectorAll('[data-el=PT-ROW]')].map((r) => ({ code: r.dataset.code, grade: r.dataset.grade, n: +r.dataset.new, usual: r.dataset.usual, tone: ['is-up', 'is-dn', 'is-flat'].find((t) => r.classList.contains(t)), name: r.querySelector('.pt-name b').textContent, word: r.querySelector('[data-el=PT-WORD]').textContent,
        bar: parseFloat(r.querySelector('.pt-bar').style.width), tick: r.querySelector('.pt-tick') ? parseFloat(r.querySelector('.pt-tick').style.left) : null, count: r.querySelector('[data-el=PT-COUNT]').textContent, dot: parseFloat(r.querySelector('.pt-dot').style.left), rl: parseFloat(r.querySelector('.pt-rng').style.left), rw: parseFloat(r.querySelector('.pt-rng').style.width),
        lean: r.querySelector('[data-el=PT-LEAN]').textContent, syms: [...r.querySelectorAll('.pt-sym')].map((x) => x.dataset.sym), more: r.querySelector('[data-el=PT-MORE]')?.textContent ?? null, none: !!r.querySelector('.pt-none'), dotc: getComputedStyle(r.querySelector('.pt-dot')).backgroundColor })) }; });
  check(g.session === D._meta.session && g.rows.length === 7 && g.rows.every((r, i) => r.code === D.patterns[i].code && r.name === D.patterns[i].name), '2. one row a pattern, in file order, for the file\'s session', g.rows.map((r) => r.code));
  const cmax = Math.max(1, ...D.patterns.flatMap((q) => [q.new_tonight, q.usual_new_per_evening ?? 0]));
  check(g.rows.every((r, i) => { const q = D.patterns[i]; return r.grade === q.grade && r.word === WORD[q.grade] && r.n === q.new_tonight && r.count === `${q.new_tonight} · usual ${q.usual_new_per_evening ?? '–'}` && Math.abs(r.bar - 100 * q.new_tonight / cmax) < 0.01 && (q.usual_new_per_evening == null ? r.tick === null : Math.abs(r.tick - 100 * q.usual_new_per_evening / cmax) < 0.01); }), '2. grade word, count and usual, bar and tick to one scale = the file', g.rows.map((r) => [r.count, r.bar]));
  check(g.rows.every((r, i) => { const q = D.patterns[i].past, [lo, hi] = q.excess_range90_pct; return Math.abs(r.dot - X(q.mean_excess_pct)) < 0.01 && Math.abs(r.rl - X(lo)) < 0.01 && Math.abs(r.rw - Math.max(1, X(hi) - X(lo))) < 0.01 && r.lean === `${sg(q.mean_excess_pct)}%` && (r.dot > 50) === (q.mean_excess_pct > 0); }), '3. lean picture: dot and range on one axis with zero in the middle = the past numbers', g.rows.map((r) => [r.dot, r.rl, r.rw]));
  check(g.rows.every((r, i) => r.tone === ({ high: 'is-up', medium: 'is-up', fades: 'is-dn' }[D.patterns[i].grade] || 'is-flat')) && new Set(g.rows.filter((r) => r.tone === 'is-dn').map((r) => r.dotc)).size <= 1 && g.rows.filter((r) => r.tone === 'is-up').every((r) => r.dotc !== g.rows.find((x) => x.tone === 'is-dn')?.dotc), '3. teal only for a lean up, amber only for "fades", grey otherwise', g.rows.map((r) => [r.grade, r.tone]));
  check(g.rows.every((r, i) => { const st = D.patterns[i].stocks; return JSON.stringify(r.syms) === JSON.stringify(st.slice(0, 6).map((s) => s.sym)) && (st.length > 6 ? r.more === `+${st.length - 6}` : r.more === null) && r.none === (st.length === 0); }), '4. names: the first six stocks in file order, "+N" for the rest', g.rows.map((r) => [r.syms.length, r.more]));
  const bz = D.patterns.filter(busy);
  check(g.busy === bz.map((q) => q.code).join(',') && (bz.length ? bz.every((q) => g.title.includes(`${q.name.toLowerCase()} (${q.new_tonight} new, usual ${q.usual_new_per_evening})`)) && g.title.startsWith('More than usual tonight: ') : g.title === 'Patterns forming tonight: about a usual evening'), '5. the title names exactly the patterns busier than usual', g.title);
  const fades = D.patterns.filter((q) => q.grade === 'fades'), strong = D.patterns.filter((q) => q.grade === 'high'), top = [...D.patterns].sort((x, y) => y.past.mean_excess_pct - x.past.mean_excess_pct)[0];
  check(g.money === `${D.market.against_usual_x.toFixed(2)}×` && (strong.length ? strong.every((q) => g.foot.includes(q.name)) : g.foot.includes(`the largest is ${sg(top.past.mean_excess_pct)}% over 20 sessions (${top.name.toLowerCase()})`)) && (fades.length ? g.foot.includes(`${fades.length} of ${D.patterns.length} tend to lag afterwards`) && fades.every((q) => g.foot.includes(q.name.toLowerCase())) : !/lag afterwards/.test(g.foot)), '5. the foot: money traded, the largest lean and the patterns that fade = the file', g.foot);
  check(g.sub.includes(D._meta.stocks_looked_at.toLocaleString('en-IN')) && /no cost, not a trade signal/.test(g.sub) && g.words <= 180, '6. the sub-line says how many stocks and that this is not a trade signal; within 180 words outside names', g.words);
  const first = D.patterns.find((q) => q.stocks.length); if (first) { await p.locator(`[data-el=PT-ROW][data-code=${first.code}] .pt-sym`).first().click(); await p.waitForSelector('[role=dialog]', { timeout: 15000 }).catch(() => {}); check(await p.evaluate(() => !!document.querySelector('[role=dialog]')), '4. a click on a name opens the stock card'); }
  if (OUT) { fs.mkdirSync(OUT, { recursive: true }); await p.keyboard.press('Escape').catch(() => {}); }
  await p.close();
  const m = await open(1600, ['**/data/patterns_tonight.json*', (rt) => rt.fulfill({ status: 404, body: '' })]); const gm = await m.evaluate(() => ({ miss: document.querySelector('[data-el=RD-PATTERNS][data-missing="1"]')?.textContent ?? null, rows: document.querySelectorAll('[data-el=PT-ROW]').length, accounts: !!document.querySelector('[data-el=RD-ACCOUNTS]') }));
  check(/not built/.test(gm.miss || '') && gm.rows === 0 && gm.accounts, '6. file missing: one plain line, the rest of the page drawn', gm); await m.close();
  const s = await open(390); const sc = await s.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth, document.querySelectorAll('[data-el=PT-ROW]').length, [...document.querySelectorAll('.pt-count, .pt-lean, .pt-name')].filter((e) => e.scrollWidth > e.clientWidth + 1).length]);
  check(sc[0] <= sc[1] + 1 && sc[2] === 7 && sc[3] === 0, '6. 390 px: no sideways scroll, seven rows, nothing clipped', sc); if (OUT) await s.locator('[data-el=RD-PATTERNS]').screenshot({ path: path.join(OUT, 'patterns_390.png') }); await s.close();
  const d = await open(1600); await d.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark')); await d.waitForTimeout(400);
  const dk = await d.evaluate(() => { const lum = (c) => { const m = /rgba?\((\d+), (\d+), (\d+)/.exec(c); return m ? (+m[1] + +m[2] + +m[3]) / 3 : -1; }; const c = document.querySelector('[data-el=RD-PATTERNS]'); return [lum(getComputedStyle(c).backgroundColor), lum(getComputedStyle(c.querySelector('.pt-name b')).color), lum(getComputedStyle(c.querySelector('.pt-tick')).backgroundColor)]; });
  check(dk[0] >= 0 && dk[0] < 70 && dk[1] > 180 && dk[2] > 180, '6. dark theme: dark card, light names and usual-evening ticks', dk); if (OUT) await d.locator('[data-el=RD-PATTERNS]').screenshot({ path: path.join(OUT, 'patterns_1600_dark.png') }); await d.close();
  check(errs.length === 0, 'no page error', errs);
  await b.close(); console.log(`\n${pass} PASS, ${fail} FAIL`); process.exit(fail ? 1 : 0);
})();
