// LAB, the 18 Nov long-history cards (web/src/views/lab/LabLong.tsx): every drawn value equals findings.json.
//  1. the six findings exist, kind "long", with window, as_of and short; the momentum finding carries no verdict word;
//  2. every [data-finding][data-key] value in the four cards = numbers[key]; second values (range ends, worst falls) = their keys;
//  3. LL-ACCTS: one mark pair per unseen window, teal only where the leader account is ahead of holding, the count of teal = leader_beats_holding;
//  4. LL-MOM: three yearly bars to one scale, one dot per one-change version (teal only at 5 points or more), the registered rule's ring, its stamp;
//  5. LL-SOFT: one dot per cash share on the line, one numbered dot per softener coloured by its own verdict, the key rows = points over dilution;
//  6. LL-SETUPS: eight rows, range and dot inside the track, "not enough" where the study says too few, a stamp on every row;
//  8. each card carries the LAB house lines: a sub-line with "replay, <window>" and a "What this does not show" line from the finding's caveat;
//  7. titles print the file's numbers; each card within 180 words (stock-free prose); 390 px no sideways scroll; dark theme; no page error.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 [UX_OUT=<dir>] node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_lab_long.cjs
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300', OUT = process.env.UX_OUT || '';
// UX_FINDINGS: an expected-values file other than the served one (a self-test: serve a changed file, expect failures)
const FJ = JSON.parse(fs.readFileSync(process.env.UX_FINDINGS || path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'findings.json'), 'utf8')), F = FJ.findings;
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const sg = (v, d = 1) => `${v < 0 && Number(Math.abs(v).toFixed(d)) !== 0 ? '−' : '+'}${Math.abs(v).toFixed(d)}`;
const IDS = ['long_accounts', 'long_dip_bounce', 'momentum_15y', 'momentum_soften', 'long_new_listings', 'long_tight_ranges'];

(async () => {
  check(IDS.every((k) => F[k] && F[k].kind === 'long' && F[k].window && F[k].as_of === '2026-11-18' && F[k].short && F[k].short.length <= 110), '1. six findings of kind "long" with window, date and short form', IDS.filter((k) => !F[k]));
  check(F.momentum_15y.verdict === 'not_measured' && F.momentum_soften.verdict === 'not_measured' && ['long_accounts', 'long_dip_bounce', 'long_new_listings', 'long_tight_ranges'].every((k) => F[k].verdict === 'no advantage shown'), '1. verdicts: momentum carries no verdict word (unaudited history); the others "no advantage shown"');
  const b = await chromium.launch(); const errs = [];
  const open = async (w) => { const p = await b.newPage({ viewport: { width: w, height: 1000 } }); p.on('pageerror', (e) => errs.push(String(e)));
    await p.goto(BASE + '/?desk=clean#lab', { waitUntil: 'load' }); await p.reload({ waitUntil: 'load' }); await p.waitForSelector('[data-el=LL-SETUPS]', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(1500); return p; };
  const p = await open(1600);
  const CARDS = ['LL-ACCTS', 'LL-MOM', 'LL-SOFT', 'LL-SETUPS'];
  const got = await p.evaluate((cards) => Object.fromEntries(cards.map((c) => { const el = document.querySelector(`[data-el=${c}]`); if (!el) return [c, null];
    const k = el.cloneNode(true); k.querySelectorAll('svg, title, .lw-st').forEach((t) => t.remove());
    return [c, { title: el.querySelector('h2, h3, .dc-card-title, header')?.textContent ?? el.textContent.slice(0, 200), words: k.textContent.trim().split(/\s+/).length,
      vals: [...el.querySelectorAll('[data-finding][data-key]')].map((x) => ({ id: x.dataset.finding, k: x.dataset.key, v: x.dataset.v, lok: x.dataset.loKey, lo: x.dataset.lo, hik: x.dataset.hiKey, hi: x.dataset.hi, fk: x.dataset.fallKey, fall: x.dataset.fall, cls: x.getAttribute('class') || '', tag: x.tagName.toLowerCase(), text: x.textContent })) }]; })), CARDS);
  check(CARDS.every((c) => got[c]), 'the four cards are drawn, after the head card', CARDS.filter((c) => !got[c]));
  const order = await p.evaluate(() => [...document.querySelectorAll('[data-el=LC-FINDINGS] .dc-card')].map((c) => c.dataset.el).slice(0, 6)); check(order[0] === 'LC-F-HEAD' && JSON.stringify(order.slice(1, 5)) === JSON.stringify(CARDS), 'the four cards follow the head card, in order', order);
  const num = (s) => (s === '' || s === undefined ? null : Number(s));
  for (const c of CARDS) { if (!got[c]) continue; const bad = got[c].vals.filter((x) => { const n = F[x.id]?.numbers; if (!n) return true; return num(x.v) !== n[x.k] || (x.lok && num(x.lo) !== n[x.lok]) || (x.hik && num(x.hi) !== n[x.hik]) || (x.fk && num(x.fall) !== n[x.fk]); });
    check(got[c].vals.length >= { 'LL-ACCTS': 30, 'LL-MOM': 22, 'LL-SOFT': 30, 'LL-SETUPS': 9 }[c] && bad.length === 0, `2. ${c}: every drawn value = findings.json (${got[c].vals.length} values)`, bad.slice(0, 3));
    check(got[c].words <= 180, `7. ${c}: within 180 words outside the pictures and pills`, got[c].words); }
  // 3. accounts
  const A = F.long_accounts.numbers, W = A.windows; const wins = await p.evaluate(() => [...document.querySelectorAll('[data-el=LL-WIN]')].map((g) => ({ k: Number(g.dataset.k), ahead: g.dataset.ahead, up: !!g.querySelector('circle.is-up'), dn: !!g.querySelector('circle.is-dn'), cy: Number(g.querySelector('circle').getAttribute('cy')), hy: Number(g.querySelector('line.ll-hold').getAttribute('y1')), lab: g.querySelector('text.ll-v').textContent, x: g.querySelector('text.ll-x').textContent })));
  check(wins.length === W && JSON.stringify(wins.map((w) => w.k)) === JSON.stringify(Array.from({ length: W }, (_, i) => W - i)), '3. one mark pair per unseen window, oldest first', wins.map((w) => w.k));
  check(wins.every((w) => { const up = A[`leader.${w.k}`] > A[`hold.${w.k}`]; return w.up === up && w.dn === !up && (up ? w.cy < w.hy : w.cy >= w.hy) && w.lab === sg(A[`leader.${w.k}`], 0) && w.x === `’${A[`from.${w.k}`].slice(2, 4)}`; }) && wins.filter((w) => w.up).length === A.leader_beats_holding, '3. teal only where the leader account is ahead; teal count = leader_beats_holding; labels = the file', wins.filter((w) => w.up).length);
  check(new RegExp(`none of ${A.accounts} evening-rule accounts held up`).test(got['LL-ACCTS'].title) && A.accounts_holding === 0, '7. LL-ACCTS title = the file', got['LL-ACCTS'].title);
  // 4. momentum
  const M = F.momentum_15y.numbers; const mom = await p.evaluate(() => ({ bars: [...document.querySelectorAll('[data-el=LL-MOM-BARS] .ll-bar')].map((r) => [r.dataset.key, parseFloat(r.querySelector('i b').style.width), r.querySelector('em').textContent]),
    dots: [...document.querySelectorAll('[data-el=LL-MOM-STRIP] circle.ll-ver')].map((c) => [c.dataset.key, Number(c.dataset.v), c.classList.contains('is-up'), Number(c.getAttribute('cx')), c.querySelector('title').textContent]), prim: (() => { const c = document.querySelector('[data-el=LL-MOM-STRIP] circle.ll-prim'); return [Number(c.dataset.v), Number(c.getAttribute('cx'))]; })(),
    stamp: document.querySelector('[data-el=LL-MOM] [data-finding-stamp=momentum_15y]')?.textContent ?? null }));
  const bmax = Math.max(M.yearly_return_pct, M.all_yearly_pct, M.random_median_yearly_pct);
  check(mom.bars.length === 3 && mom.bars.every(([k, w, t]) => Math.abs(w - 100 * M[k] / bmax) < 0.01 && t === `${sg(M[k])}% a year`), '4. three yearly bars to one scale, labelled from the file', mom.bars);
  const names = F.momentum_15y.version_names;
  check(mom.dots.length === M.versions && names.length === M.versions && mom.dots.every(([k, v, up, , t], i) => k === `version.${i}.ahead_points` && v === M[k] && up === (v >= 5) && t.startsWith(names[i] + ':')) && mom.dots.filter((d) => d[2]).length === M.versions_ahead, '4. one dot per one-change version, named, teal only at 5 points or more; teal count = versions_ahead', mom.dots.length);
  const xs = [...mom.dots.map((d) => [d[1], d[3]]), mom.prim].sort((a, c) => a[0] - c[0]); check(xs.every((x, i) => i === 0 || x[1] >= xs[i - 1][1] - 1e-6) && mom.prim[0] === M.primary_ahead_points, '4. dots sit in value order on one axis; the ring is the registered rule', mom.prim);
  check(mom.stamp && mom.stamp.includes(M.positions.toLocaleString('en-IN')) && /not corrected/.test(mom.stamp), '4. the momentum stamp (positions, not corrected)', mom.stamp);
  check(got['LL-MOM'].title.includes(`${sg(M.yearly_return_pct)}% a year against ${sg(M.all_yearly_pct)}%`), '7. LL-MOM title = the file', got['LL-MOM'].title);
  /* 23 Nov: the after-tax line (slow_rule_after_tax.json, copied from edge hunt F3 by tools/research/f3_payload.py) */
  { const TX = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'slow_rule_after_tax.json'), 'utf8')), F3 = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'design', 'data', 'edge_hunt_f3_isin_tax.json'), 'utf8'));
    const tl = await p.evaluate(() => { const t = document.querySelector('[data-el=LL-MOM] [data-el=LL-MOM-TAX]'); return t ? [Number(t.dataset.v), Number(t.dataset.bench), Number(t.dataset.random), t.textContent, t.getAttribute('title')] : null; });
    const want = `After Indian tax and costs (${TX.word}): ${sg(TX.yearly_after_tax_pct)}% a year against ${sg(TX.every_stock_yearly_after_tax_pct)}% for holding every stock; above ${TX.random_below_rule} of ${TX.random_runs} random portfolios (middle ${sg(TX.random_middle_yearly_after_tax_pct)}%). ⓘ`;
    check(TX.yearly_after_tax_pct === F3.rule.DELIST_HAIR_50.ITEMISED.post_tax.yearly_return_pct && TX.every_stock_yearly_after_tax_pct === F3.benchmark.DELIST_HAIR_50.ITEMISED.post_tax.yearly_return_pct && TX.random_middle_yearly_after_tax_pct === F3.random.DELIST_HAIR_50.post_tax.median_yearly_pct && TX.random_below_rule === F3.random.DELIST_HAIR_50.post_tax.rule_above && TX.word === F3.readings.word
      && !!tl && tl[0] === TX.yearly_after_tax_pct && tl[1] === TX.every_stock_yearly_after_tax_pct && tl[2] === TX.random_middle_yearly_after_tax_pct && tl[3] === want && tl[4] === TX.more, `7. LL-MOM after-tax line = slow_rule_after_tax.json = edge hunt F3 ("${want}"), caution behind the hover`, tl); }
  // 5. soften
  const S = F.momentum_soften.numbers, sn = F.momentum_soften.softener_names; const soft = await p.evaluate(() => ({ cash: document.querySelectorAll('[data-el=LL-SOFT-CHART] circle.ll-cash-dot').length,
    dots: [...document.querySelectorAll('[data-el=LL-SOFT-DOT]')].map((g) => ({ i: Number(g.dataset.i), cls: g.querySelector('circle').getAttribute('class'), n: g.querySelector('text').textContent, cx: Number(g.querySelector('circle').getAttribute('cx')), cy: Number(g.querySelector('circle').getAttribute('cy')) })),
    key: [...document.querySelectorAll('[data-el=LL-SOFT-KEY] li')].map((l) => ({ cls: l.className, word: l.dataset.verdictWord, vk: l.dataset.verdictKey, text: l.textContent })), rule: (() => { const c = document.querySelector('[data-el=LL-SOFT-CHART] circle.ll-rule'); return [Number(c.getAttribute('cx')), Number(c.getAttribute('cy'))]; })() }));
  const nCash = Object.keys(S).filter((k) => /^cash\.\d\.\d\d\.yearly_pct$/.test(k)).length, tone = (v) => (v === 'useful' ? 'is-up' : v.startsWith('worse') ? 'is-dn' : 'is-ink');
  check(soft.cash === nCash && nCash === 15 && soft.dots.length === S.softeners && sn.length === S.softeners, '5. one dot per cash share on the line, one numbered dot per softener', [soft.cash, soft.dots.length]);
  check(soft.dots.every((d) => d.cls.includes(tone(S[`soft.${d.i}.verdict`])) && d.n === String(d.i + 1)) && soft.key.every((l, i) => l.cls === tone(S[`soft.${i}.verdict`]) && l.word === S[`soft.${i}.verdict`] && l.text.includes(sn[i].toLowerCase()) && l.text.includes(`${sg(S[`soft.${i}.over_dilution_points`])} pts vs dilution`)), '5. dot and key colours follow each softener\'s own verdict; key rows = points over dilution', soft.key.slice(0, 2));
  const deeper = soft.dots.filter((d) => S[`soft.${d.i}.worst_fall_pct`] > S.rule_worst_fall_pct); check(deeper.every((d) => d.cx < soft.rule[0]) && soft.dots.every((d) => (S[`soft.${d.i}.yearly_pct`] > S.rule_yearly_pct) === (d.cy < soft.rule[1])), '5. a shallower fall sits left of the rule, a higher return above it', soft.rule);
  check(got['LL-SOFT'].title.includes(`${S.brake_nearby_useful} of ${S.brake_nearby} fall-brake settings pass`), '7. LL-SOFT title = the file', got['LL-SOFT'].title);
  // 6. setups
  const rows = await p.evaluate(() => [...document.querySelectorAll('[data-el=LL-SETUP]')].map((r) => ({ id: r.dataset.finding, k: r.dataset.key, few: r.classList.contains('is-few'), rng: (() => { const g = r.querySelector('.ll-rng'); return g ? [parseFloat(g.style.left), parseFloat(g.style.width)] : null; })(), dot: (() => { const g = r.querySelector('.ll-dot'); return g ? parseFloat(g.style.left) : null; })(), ref: parseFloat(r.querySelector('.ll-ref').style.left), v: r.querySelector('.ll-rv').textContent, stamp: r.querySelector('.lw-st')?.textContent ?? null })));
  check(rows.length === 8 && rows.every((r) => { const n = F[r.id].numbers, base = r.k.replace('.mean_pct', ''), few = n[`${base}.verdict`] === 'too few to read';
    return r.few === few && (few ? r.rng === null && r.v === 'not enough' : r.v === `${sg(n[r.k], 2)}%` && r.dot >= r.rng[0] - 1e-6 && r.dot <= r.rng[0] + r.rng[1] + 1e-6) && r.stamp && r.stamp.includes(n[`${base}.signals`].toLocaleString('en-IN')); }), '6. eight rows: the average inside its range, "not enough" where the study says too few, a stamp with the signal count on each', rows.filter((r) => !r.stamp).length);
  check(new Set(rows.map((r) => r.ref)).size === 1 && got['LL-SETUPS'].title.includes(`${sg(F.long_tight_ranges.numbers['leader.mean_pct'], 2)}% a signal`), '6. one reference line (a leader\'s first signal) across the rows; title = the file', rows[0]?.ref);
  const house = await p.evaluate((cards) => cards.map((c) => { const el = document.querySelector(`[data-el=${c}]`); return [c, el.querySelector('.dc-sub')?.textContent ?? '', el.querySelector('[data-el=LC-F-NOT]')?.textContent ?? '', el.querySelector('[data-el=LC-F-NOT]')?.getAttribute('title') ?? '']; }), CARDS);
  const CAV = { 'LL-ACCTS': 'long_accounts', 'LL-MOM': 'momentum_15y', 'LL-SOFT': 'momentum_soften', 'LL-SETUPS': 'long_new_listings' };
  check(house.every(([c, sub, not, full]) => sub.includes(`replay, ${F[CAV[c]].window}`) && not.startsWith('What this does not show: That ') && full.startsWith(F[CAV[c]].caveat)), '8. each card: "replay, <window>" in the sub-line and a "What this does not show" line from the caveat', house.map((h) => [h[0], h[2].slice(0, 60)]));
  if (OUT) { fs.mkdirSync(OUT, { recursive: true }); for (const c of CARDS) await p.locator(`[data-el=${c}]`).screenshot({ path: path.join(OUT, `lab_long_${c}.png`) }); }
  await p.close();
  const s = await open(390); const sc = await s.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth, document.querySelectorAll('[data-el^=LL-].dc-card, .dc-card[data-el^=LL-]').length, [...document.querySelectorAll('.ll-row, .ll-bar, .ll-softkey li')].filter((e) => e.scrollWidth > e.clientWidth + 1).length]);
  check(sc[0] <= sc[1] + 1 && sc[3] === 0, '7. 390 px: no sideways scroll, no clipped row', sc); if (OUT) await s.locator('[data-el=LL-SOFT]').screenshot({ path: path.join(OUT, 'lab_long_soft_390.png') }); await s.close();
  const d = await open(1600); await d.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark')); await d.waitForTimeout(400);
  const dk = await d.evaluate(() => { const lum = (c) => { const m = /rgba?\((\d+), (\d+), (\d+)/.exec(c); return m ? (Number(m[1]) + Number(m[2]) + Number(m[3])) / 3 : -1; }; const c = document.querySelector('[data-el=LL-ACCTS]');
    return [lum(getComputedStyle(c).backgroundColor), lum(getComputedStyle(c.querySelector('.ll-hold')).stroke), lum(getComputedStyle(document.querySelector('.ll-rule')).fill), lum(getComputedStyle(document.querySelector('.ll-x')).fill)]; });
  check(dk[0] >= 0 && dk[0] < 70 && dk[1] > 170 && dk[2] > 170 && dk[3] > 100, '7. dark theme: dark card, light holding ticks, rule dot and axis labels', dk); await d.close();
  check(errs.length === 0, 'no page error', errs);
  await b.close(); console.log(`\n${pass} PASS, ${fail} FAIL`); process.exit(fail ? 1 : 0);
})();
