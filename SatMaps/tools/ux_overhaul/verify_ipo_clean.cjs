// IPO, clean look (12 Nov 2026): the native build must show the same datapoints as the classic face (which verify_ipo.cjs checks
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// against the payloads). This script renders both looks and compares them value by value, then checks the clean page's own rules.
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_ipo_clean.cjs
//
// INVENTORY of the classic face (IpoScreen + IpoV2Face + IpoNearCards, drawers closed, 8 Nov 2026 payload) and where each item
// lives on the clean face:
//  band     I2-HEAD-SMALL small/mid mood headline (+ hover: effective state, small_mid_state, state sentence, breadth, as-of) . IC-HEAD-SMALL (+ title)
//           I2-HEAD-LARGE large caps mood · phase word · N sessions since the washout .......................................... IC-HEAD-LARGE
//           ribbon: 120 sessions, mood per session, today outlined; legend sunny / bumpy / stormy .............................. IC-RIBBON
//  answer   I2-ANSWER "3 new listings are worth watching tonight; 4 more are only near their 20-session high." ............... IC-ANSWER
//           explainer: "near = ..." · "worth watching = ..." (+ the two hover details) ......................................... IC-TERMS (titles)
//  block 1  rank header "sorted: worth watching first · all states (no per-mood data yet)" (+ hover) ........................ IC-RANK
//           one tile per listing near its 20-session high (or the 4 closest), same order: symbol, verdict word, worth flag,
//           buy / high label ₹, IPO (day-1) price ₹ and gain since, price series (candles, n bars), ruler: wrong-below /
//           low-since-the-high ₹ and distance-to-buy-point words, five IPO checks (pass count, each check's words), base class
//           phrase, "closest, not there yet" flag, full tile hover (every sentence) .......................................... IC-CARD [data-*] + text
//           legend (price, today, buy point, 5% zone, IPO price, wrong below, checks) ......................................... IC-NEARC .ic-key
//           CountStrip (phone only: one square per tile, worth = dark) ......................................................... restated by the IC-T-WORTH tile
//  block 2  question "Does the shallow-narrow base work in <mood> markets?" · scope "in this state · studies to <date>" ........ IC-RECORDC title / sub
//           per mood (this state; all states one click): mood, bar = mean lift, whisker = likely range, verdict word, n cases ... IC-RECORD .ic-rrow (all moods shown)
//           axis caption; "N shallow-narrow setups tonight; none of the 7 tiles" (+ hover: action) .............................. IC-LANE-TONIGHT
//           young-listing rule line (+ hover) .................................................................................. IC-YOUNG
//  block 3  question "What are the other N doing?" · "today · all states (no per-mood data yet)" ........................... IC-RESTC title / sub
//           stacked bar resting / rising / falling (counts; a click lists those names in the All drawer) + legend ................ IC-REST
//  drawers  All N listings · What to do · Changed this week · Leading before price · After a breakout · Learn the bases ....... IC-MORE (unchanged)
//  panel    a tile click opens the IPO panel (dialog); Esc closes ............................................................ IC-CARD symbol / chart click
//  New on the clean face, from the same documents (no new number): tiles restating the counts; candles since listing with the
//  base shaded, the base low line, listing day and anchor lock-in expiries (ipo.json items[].lockIns) on the time axis; every IPO
//  on a base depth x width map (items[].depthPct, durationD, baseClass); the "Changed this week" drawer's four groups as sorted bars.
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const nums = (s) => ((s || '').replace(/−/g, '-').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
const J = (x) => JSON.stringify(x);
const sq = (s) => (s || '').replace(/\s+/g, ' ').trim();
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    await p.goto(BASE + '/?desk=' + look + '#ipo', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=IC-CARD] svg', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=IC-CARD] svg'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=IC-RIBBON] i', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=IC-RIBBON] i'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=IC-MAP] circle', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=IC-MAP] circle'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=I2-ANSWER]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=I2-ANSWER]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=I2-BAND] [data-ribbon]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=I2-BAND] [data-ribbon]'), String(e).slice(0, 160))); await p.waitForSelector('main.i2 .ipv2-card .ipv2-candles, main.i2 .ipv2-card polyline', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('main.i2 .ipv2-card .ipv2-candles, main.i2 .ipv2-card polyline'), String(e).slice(0, 160))); }
    await p.waitForTimeout(2000); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  const attr = (p, sel, a) => p.locator(sel).first().getAttribute(a).catch(() => null);
  check(await C.locator('[data-screen=ipo-clean]').count() >= 1 && await A.locator('main.i2').count() === 1 && await C.locator('main.i2').count() === 0, 'each look renders its own component');

  // payload, the same window and rules the classic verifier uses
  const P = await C.evaluate(async () => {
    const Jf = (f) => fetch('/data/' + f).then((r) => r.json());
    const D = await Jf('ipo.json'), ds = await Jf('decision_strip.json');
    const d = new Date(D.session + 'T00:00:00Z'); d.setUTCMonth(d.getUTCMonth() - 6); const cut = d.toISOString().slice(0, 10);
    const real = D.items.filter((x) => x.kind === 'ipo' && x.listed >= cut);
    return { real: real.map((x) => ({ s: x.s, cls: x.baseClass, dp: x.depthPct, dd: x.durationD, inBase: x.inBase, retI: x.retI, locks: (x.lockIns && x.lockIns.rows || []).map((k) => k.expires) })), lane: (ds.lanes || []).find((l) => l.id === 'IPO_SHALLOW_NARROW') || null, rules: D.classRules };
  });

  // ---- band
  const hsA = sq(await txt(A, '[data-el=I2-HEAD-SMALL]')), hsC = sq(await txt(C, '[data-el=IC-HEAD-SMALL]'));
  check(hsA.length > 0 && hsA === hsC, 'small/mid mood headline = classic', [hsA, hsC]);
  const hsTC = await attr(C, '[data-el=IC-HEAD-SMALL]', 'title'), hsDetA = (await A.evaluate(() => document.querySelector('[data-el=I2-HEAD-SMALL]').outerHTML)).replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
  check(hsTC && hsTC.includes('effective_state') && hsDetA.includes(hsTC.split('. ').slice(1).join('. ').slice(0, 80)), 'small/mid headline hover (state, breadth sentence, as-of) = classic', [hsTC]);
  const hlA = sq(await txt(A, '[data-el=I2-HEAD-LARGE]')), hlC = sq(await txt(C, '[data-el=IC-HEAD-LARGE]'));
  check(hlA.length > 0 && hlA === hlC, 'large-cap mood, phase, sessions since the washout = classic', [hlA, hlC]);
  const ribA = await A.$$eval('[data-el=I2-BAND] [data-ribbon] .sr-row:not(.sr-ticks) .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=IC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood history: same 120 sessions, same mood each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);

  // ---- answer and explainer
  const ansA = sq(await txt(A, '[data-el=I2-ANSWER]')), ansC = sq(await txt(C, '[data-el=IC-ANSWER]'));
  check(ansA.length > 0 && ansA === ansC, 'answer line = classic', [ansA, ansC]);
  const exA = sq(await txt(A, '.i2-answer .coherence-explainer')), exC = sq(await txt(C, '[data-el=IC-TERMS]'));
  check(exA.length > 0 && exA === exC, 'explainer terms = classic', [exA, exC]);
  const exTC = await C.$$eval('[data-el=IC-TERMS] span[title]', (e) => e.map((x) => x.title));
  const exHA = (await A.evaluate(() => document.querySelector('.i2-answer .coherence-explainer').outerHTML)).replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
  check(exTC.length === 2 && exTC.every((t) => exHA.includes(t.slice(0, 120))), 'explainer hover details = classic', exTC);

  // ---- block 1: the listing cards
  const cA = await A.$$eval('main.i2 .ipv2-card', (e) => e.map((x) => { const labs = [...x.querySelectorAll('svg.ipv2-chart text.ipv2-lab')].map((t) => t.textContent); const rl = [...x.querySelectorAll('[data-el=I2-RULER] text')].map((t) => t.textContent);
    const k = x.querySelector('.ipv2-candles'); return { s: x.dataset.sym, worth: x.dataset.worth, vw: x.querySelector('[data-el=I2-VERDICT]').textContent, title: x.title, buy: labs[0], ipo: labs[1], left: rl[0], right: rl[1],
      passes: x.querySelector('[data-el=I2-PIPS]').dataset.passes, checks: [...x.querySelectorAll('[data-el=I2-PIPS] i')].map((i) => i.title), phrase: x.querySelector('[data-el=I2-PHRASE]').textContent, closest: !!x.querySelector('header em'),
      kind: k ? 'ohlc' : 'closes', n: k ? +k.dataset.n : 0 }; }));
  const cC = await C.$$eval('[data-el=IC-CARD]', (e) => e.map((x) => ({ s: x.dataset.sym, worth: x.dataset.worth, vw: x.querySelector('[data-el=IC-VERDICT]').textContent, title: x.title, buy: (x.querySelector('.ic-lab.is-buy') || {}).textContent, ipo: x.querySelector('[data-el=IC-GAIN]').textContent.replace(/\s+/g, ' ').trim(),
    left: x.querySelector('[data-el=IC-LOW]').textContent, right: (x.querySelector('[data-el=IC-DIST] b') || {}).textContent, passes: x.dataset.passes, checks: (x.querySelector('.ic-checks') || {}).title, phrase: x.querySelector('[data-el=IC-PHRASE]').textContent,
    closest: !!x.querySelector('.ic-closest'), kind: x.dataset.kind, n: +x.dataset.bars, btn: (x.querySelector('button.tn-sym') || {}).textContent, depth: x.dataset.depth, width: x.dataset.width, locks: x.dataset.locks, base: x.querySelector('[data-el=IC-BASE]').textContent.replace(/\s+/g, ' ').trim(),
    lines: [...x.querySelectorAll('svg [data-mark]')].map((m) => m.dataset.mark), lockLines: [...x.querySelectorAll('svg line[data-mark=lock]')].map((m) => m.dataset.date), ahead: [...x.querySelectorAll('[data-el=IC-LOCK-AHEAD]')].map((m) => m.dataset.date) }))).catch(() => null);
  check(cA.length >= 1, 'classic face has listing tiles', cA.length);
  check(cC && J(cA.map((r) => r.s)) === J(cC.map((r) => r.s)), `cards: same ${cA.length} listings, same order (worth watching first)`, [cA.map((r) => r.s), cC && cC.map((r) => r.s)]);
  if (cC) {
    for (const k of ['worth', 'vw', 'title', 'buy', 'left', 'right', 'passes', 'phrase', 'closest', 'kind', 'n']) check(J(cA.map((r) => r[k])) === J(cC.map((r) => r[k])), `cards: ${k} per listing = classic`, cA.map((r, i) => [r.s, r[k], (cC[i] || {})[k]]).filter((x) => J(x[1]) !== J(x[2])).slice(0, 3));
    check(cA.every((r, i) => J(r.checks) === J((cC[i].checks || '').split('\n'))), 'cards: the five IPO checks, each in words = classic', cC.map((r) => r.checks).slice(0, 1));
    check(cA.every((r, i) => { const a = nums(r.ipo), c = nums(cC[i].ipo); return a.length === 2 && J(a) === J(c.slice(0, 2)) && /^(IPO|day-1)/.test(r.ipo) && cC[i].ipo.startsWith(r.ipo.startsWith('IPO') ? 'IPO price' : 'day-1 close'); }), 'cards: IPO (or day-1) price and gain since = classic', cA.map((r, i) => [r.ipo, cC[i].ipo]));
    check(cC.every((r) => r.btn === r.s), 'cards: every symbol is a button');
    const byS = Object.fromEntries(P.real.map((x) => [x.s, x]));
    check(cC.every((r) => { const x = byS[r.s]; return x && String(x.dp ?? '') === r.depth && String(x.dd ?? '') === r.width && J(nums(r.base)) === J([x.dp == null ? null : Math.round(x.dp), x.dd].filter((v) => v != null)); }), 'cards: base depth and width = payload (depthPct, durationD)', cC.map((r) => [r.s, r.base, byS[r.s] && [byS[r.s].dp, byS[r.s].dd]]));
    check(cC.every((r) => { const x = byS[r.s]; const w = (x.cls || ''); return (!/^SHALLOW/.test(w) || /shallow/.test(r.base)) && (!/^DEEP/.test(w) || /deep/.test(r.base)) && (!/NARROW$/.test(w) || /narrow/.test(r.base)) && (!/WIDE$/.test(w) || /wide/.test(r.base)); }), 'cards: shallow / deep, narrow / wide words follow the payload class', cC.map((r) => [r.s, byS[r.s].cls, r.base]));
    check(cC.every((r) => r.locks === byS[r.s].locks.join(',') && [...r.lockLines, ...r.ahead].every((d) => byS[r.s].locks.includes(d))), 'cards: lock-in expiry dates = payload lockIns', cC.map((r) => [r.s, r.locks, r.lockLines, r.ahead]));
    check(cC.every((r) => r.lines.includes('buy') && r.lines.includes('listed') && r.lines.includes('ipo') && (r.left.startsWith('no base low') || r.lines.includes('low'))), 'cards: buy line, base low line, IPO price line, listing day mark drawn', cC.map((r) => [r.s, r.lines]));
    check(cC.every((r) => r.kind === 'ohlc' && r.n >= 2), 'cards: every card draws real daily candles', cC.map((r) => [r.s, r.kind, r.n]));
  }
  const rhA = sq(await txt(A, '[data-el=I2-B1] [data-rank-header]')), rhC = sq(await txt(C, '[data-el=IC-RANK]'));
  const rtA = await attr(A, '[data-el=I2-B1] [data-rank-header]', 'title'), rtC = await attr(C, '[data-el=IC-RANK]', 'title');
  check(rhA === rhC && rtA && rtA === (rtC || '').replace('each card', 'each tile'), 'card rank basis, scope and its hover = classic (tile = card)', [rhA, rhC]);
  const worthA = cA.filter((r) => r.worth === '1').map((r) => r.s);
  const t1 = sq(await txt(C, '[data-el=IC-NEARC] h2'));
  check(worthA.every((s) => t1.includes(s)), 'card 1 title names every listing worth watching', [t1, worthA]);

  // ---- block 2: the base's record by mood
  const lrA0 = await A.$$eval('[data-el=I2-LANE] .i2-lrow', (e) => e.map((x) => x.dataset.mood));
  await A.locator('[data-el=I2-ALLSTATES]').click(); await A.waitForTimeout(300);
  const lrA = await A.$$eval('[data-el=I2-LANE] .i2-lrow', (e) => e.map((x) => ({ mood: x.dataset.mood, n: x.dataset.n, verdict: x.querySelector('.t2-verdict').textContent, bar: !!x.querySelector('svg rect'), works: !!x.querySelector('svg rect.is-works'), aria: (x.querySelector('svg') && x.querySelector('svg').getAttribute('aria-label')) || '', hover: x.title })));
  await A.locator('[data-el=I2-ALLSTATES]').click();
  lrA.forEach((r) => { r.mean = nums((/: ([+\-−]?\d[\d.]*) daily/.exec(r.aria) || [])[1] || ''); });
  const lrC = await C.$$eval('[data-el=IC-RECORD] .ic-rrow', (e) => e.map((x) => ({ mood: x.dataset.mood, n: x.dataset.n, verdict: x.dataset.verdict, shown: x.querySelector('.ic-rverdict').textContent, bar: x.dataset.bar === '1', works: x.dataset.works === '1', mean: x.dataset.mean, val: x.querySelector('.ic-rval').textContent, now: x.classList.contains('is-now'), hover: x.title, nTxt: x.querySelector('.ic-rn').textContent })));
  check(lrA.length >= 1 && J(lrA.map((r) => [r.mood, r.n, r.verdict, r.bar, r.works, r.hover])) === J(lrC.map((r) => [r.mood, r.n, r.verdict, r.bar, r.works, r.hover])), 'record: every mood row (mood, cases, verdict word, bar drawn, works) = classic "all states"', [lrA, lrC]);
  check(lrA.every((r, i) => !r.bar || (r.mean.length && Number(lrC[i].mean) === r.mean[0])), 'record: bar length (gain over random picks) = classic', lrA.map((r, i) => [r.mean, lrC[i].mean]));
  check(lrC.every((r) => r.shown === r.verdict && nums(r.nTxt)[0] === +r.n && (r.mean === '' || Math.abs(nums(r.val)[0] - Number(r.mean)) < 0.006)), 'record: verdict, cases and value printed on the face');
  check(lrA0.length === 1 && J(lrC.filter((r) => r.now).map((r) => r.mood)) === J(lrA0), 'record: this market\'s row marked = the classic default row', [lrA0, lrC.filter((r) => r.now).map((r) => r.mood)]);
  const b2A = sq(await txt(A, '[data-el=I2-B2] .t2-list-h')).replace(/^in this state · /, ''), b2C = sq(await txt(C, '[data-el=IC-RECORDC] .dc-sub'));
  check(b2A && b2C.includes(b2A), 'record: "studies to" date = classic', [b2A, b2C]);
  const q2A = sq(await txt(A, '[data-el=I2-B2] h2')), mood = /in (\w+) markets/.exec(q2A);
  check(mood && sq(await txt(C, '[data-el=IC-RECORDC] h2')).includes(`${mood[1]} markets`), 'record: the question names this market\'s mood', [q2A]);
  const lnA = sq(await txt(A, '[data-el=I2-LANE-TONIGHT]')), lnC = sq(await txt(C, '[data-el=IC-LANE-TONIGHT]'));
  check(J(nums(lnA)) === J(nums(lnC.split(' · ')[0])) && /none of|of the/.test(lnC), 'record: setups tonight and how many cards have this base = classic', [lnA, lnC]);
  const lnTA = await attr(A, '[data-el=I2-LANE-TONIGHT]', 'title'), lnTC = await attr(C, '[data-el=IC-LANE-TONIGHT]', 'title');
  check(lnTA && lnTA.replace(/Tiles/, 'Cards') === lnTC, 'record: setups-tonight hover (action) = classic', [lnTA, lnTC]);
  const yA = sq(await txt(A, '[data-el=I2-YOUNG]')), yC = sq(await txt(C, '[data-el=IC-YOUNG]'));
  check(yA.length > 0 && yA === yC, 'young-listing rule line = classic', [yA, yC]);
  check(await C.locator('[data-el=IC-PAPER]').count() === 1, 'paper record line present');

  // ---- block 3: the others
  const sA = await A.$$eval('[data-el=I2-RESTBAR] .ipv2-seg', (e) => e.map((x) => [(/is-(rest|up|down)/.exec(x.className) || [])[1], Number(x.textContent.trim().split(' ')[0])]));
  const sC = await C.$$eval('[data-el=IC-REST] [data-seg]', (e) => e.map((x) => [x.dataset.seg, +x.dataset.n]));
  check(sA.length >= 1 && J(sA) === J(sC), 'others: resting / rising / falling counts = classic', [sA, sC]);
  const q3A = nums(await txt(A, '[data-el=I2-B3] h2')).pop(), q3C = await attr(C, '[data-el=IC-REST]', 'data-total');
  check(q3A === +q3C && sq(await txt(C, '[data-el=IC-RESTC] h2')).includes(`other ${q3A}`), 'others: count = classic question', [q3A, q3C]);
  check(sq(await txt(C, '[data-el=IC-RESTC] .dc-sub')).includes(sq(await txt(A, '[data-el=I2-B3] .t2-list-h'))), 'others: "today · all states" scope = classic');
  check(await attr(A, '[data-el=I2-RESTBAR] .ipv2-track', 'title') === await attr(C, '[data-el=IC-REST]', 'title').then((t) => t && t.replace('the cards', 'the tiles')), 'others: bar hover = classic');

  // ---- what changed this week (classic drawer) vs the clean bars
  await A.locator('.ipv2-dbtn', { hasText: 'Changed this week' }).click(); await A.locator('.iv-changed').waitFor({ timeout: 15000 });
  const wA = await A.$$eval('.iv-changed .iv-cg', (e) => e.map((x) => ({ t: x.querySelector('.iv-cgh b').firstChild.textContent, n: +x.querySelector('.iv-cgh span').textContent, names: [...x.querySelectorAll('.iv-name')].map((c) => c.querySelector('b').textContent + ' ' + c.querySelector('em').textContent) })));
  await A.locator('.ipv2-dbtn', { hasText: 'Changed this week' }).click();
  const wC = await C.$$eval('[data-el=IC-WEEK] li', (e) => e.map((x) => ({ t: x.dataset.group, n: +x.dataset.n, shown: +x.querySelector('.ic-wbar b').textContent, names: [...x.querySelectorAll('.ic-chip')].map((c) => c.firstChild.textContent + ' ' + c.querySelector('em').textContent.replace(/ today$/, '')) })));
  const wCs = [...wC].sort((a, b) => wA.findIndex((x) => x.t === a.t) - wA.findIndex((x) => x.t === b.t));
  check(wA.length === 4 && J(wA.map((r) => [r.t, r.n, r.names])) === J(wCs.map((r) => [r.t, r.n, r.names])), 'this week: the four groups, counts, first three names and notes = classic drawer', [wA, wCs]);
  check(wC.every((r) => r.shown === r.n) && wC.every((r, i) => !i || wC[i - 1].n >= r.n), 'this week: counts printed, bars sorted most first', wC.map((r) => r.n));

  // ---- the map
  const mC = await C.$eval('[data-el=IC-MAP]', (x) => ({ dots: [...x.querySelectorAll('circle[data-sym]')].map((c) => [c.dataset.sym, c.dataset.kind, c.dataset.depth, c.dataset.width]), labels: [...x.querySelectorAll('text.ic-plab')].map((t) => t.textContent).sort() }));
  const expDots = P.real.filter((x) => x.dp != null && x.dd != null);
  check(mC.dots.length === expDots.length && expDots.every((x) => mC.dots.some((d) => d[0] === x.s && d[2] === String(x.dp) && d[3] === String(x.dd))), 'map: one dot per IPO in the window at its payload depth and width', [mC.dots.length, expDots.length]);
  const snP = P.real.filter((x) => x.cls === 'SHALLOW_NARROW').map((x) => x.s).sort();
  check(J(mC.dots.filter((d) => d[1] === 'sn').map((d) => d[0]).sort()) === J(snP) && J(mC.labels) === J(snP), 'map: teal, labelled dots = exactly the shallow-narrow class', [snP, mC.labels]);
  const t2 = sq(await txt(C, '[data-el=IC-MAPC] h2'));
  check(t2.includes(String(snP.length)) && snP.every((s) => t2.includes(s)), 'map title carries the shallow-narrow count and names', t2);
  const corner = await C.$eval('[data-el=IC-CORNER]', (x) => ({ t: x.textContent, n: +x.dataset.n, sn: +x.dataset.sn, flag: +x.dataset.flag, young: +x.dataset.young, other: +x.dataset.other }));
  const dMax = (P.rules && P.rules.shallowMaxDepth) || 20, wMax = (P.rules && P.rules.shallowNarrowMaxD) || 15;
  const drawnIn = mC.dots.filter((d) => +d[2] <= dMax && +d[3] <= wMax).length, tN = nums(t2)[1];
  const cn = nums(corner.t);
  check(cn[0] === drawnIn && corner.n === drawnIn && cn[1] === snP.length && cn[1] === tN && corner.sn + corner.flag + corner.young + corner.other === corner.n, 'map: corner label counts = dots drawn in the corner, and its shallow-narrow count = the title', [corner.t, drawnIn, tN]);
  const lockTxt = await C.evaluate(() => { const main = document.querySelector('main[data-el=IC]'), out = []; const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement; if (!el || el.closest('title') || el.closest('[data-el=IC-MORE]')) continue; if (/lock-in/i.test(t.textContent)) out.push(t.textContent.trim()); } return out; });
  check(lockTxt.length > 0 && lockTxt.every((s) => /estimat|\best\./i.test(s)), 'every lock-in text on the face reads as an estimate ("estimate" in lines and legend, "est." on the axis marks)', lockTxt.filter((s) => !/estimat|\best\./i.test(s)).slice(0, 5));
  check(lockTxt.filter((s) => !/^lock-in, est\./.test(s)).every((s) => /estimate/i.test(s)), 'lock-in lines and legend contain the word "estimate"', lockTxt.slice(0, 4));

  // ---- tiles
  check(J(nums(await txt(C, '[data-el=IC-T-WORTH] b'))) === J([worthA.length, cA.length]) || (!cA.some((r) => !r.closest) && nums(await txt(C, '[data-el=IC-T-WORTH] b'))[0] === 0), 'tile: worth watching of near = classic cards', [await txt(C, '[data-el=IC-T-WORTH] b'), worthA.length, cA.length]);
  check(nums(await txt(C, '[data-el=IC-T-ONLY] b'))[0] === cA.length - worthA.length, 'tile: only near their high = classic');
  const nowRow = lrC.find((r) => r.now);
  check(nowRow && nowRow.verdict.startsWith(sq(await txt(C, '[data-el=IC-T-WORKS] b'))), 'tile: shallow-narrow verdict = record row for this market');
  check(nums(await txt(C, '[data-el=IC-T-TONIGHT] b'))[0] === (P.lane ? P.lane.tonight_count : null) && nums(await txt(C, '[data-el=IC-T-TONIGHT] .dc-tile-s'))[0] === snP.length, 'tile: setups tonight = lane; shallow-narrow listings = payload');
  check(J(nums(await txt(C, '[data-el=IC-T-REST] b'))) === J([P.real.filter((x) => x.inBase).length, P.real.length]), 'tile: resting in a base = payload (the All drawer count)');
  const priced = P.real.filter((x) => x.retI != null);
  check(J(nums(await txt(C, '[data-el=IC-T-ABOVE] b'))) === J([priced.filter((x) => x.retI > 0).length, priced.length]), 'tile: above their IPO price = payload (the All drawer count)');

  // ---- drawers and interactions: same handlers as classic
  const dA = await A.locator('.ipv2-dbtn').allInnerTexts(), dC = await C.locator('[data-el=IC-MORE] .ipv2-dbtn').allInnerTexts();
  check(dA.length === 6 && J(dA) === J(dC), 'all six drawers carried over in the last card', [dA, dC]);
  check(await C.locator('[data-el=IC-MORE] .ipv2-dbody').count() === 0, 'drawers closed at load');
  await C.locator('[data-el=IC-REST] [data-seg=rest]').click(); await C.locator('[data-el=IC-MORE] .ip-list .ip-entry').first().waitFor({ timeout: 15000 }).catch(() => {});
  check(await C.locator('[data-el=IC-MORE] .ip-list .ip-entry').count() === sA.find((s) => s[0] === 'rest')[1], 'a click on "resting" lists exactly the resting names (as on classic)');
  await C.locator('[data-el=IC-MORE] .ipv2-dbtn', { hasText: /All \d+ listings/ }).click(); await C.waitForTimeout(300);
  await C.locator('[data-el=IC-CARD] button.tn-sym').first().click(); await C.getByRole('dialog').waitFor({ timeout: 15000 }).catch(() => {});
  check(await C.locator(`[role=dialog][aria-label="${cA[0].s}"]`).count() === 1, 'a symbol opens the IPO panel (as a classic tile does)');
  await C.keyboard.press('Escape'); await C.waitForTimeout(300); check(await C.getByRole('dialog').count() === 0, 'Esc closes the IPO panel');
  const ms = snP[0];
  if (ms) { await C.locator(`[data-el=IC-MAP] circle[data-sym="${ms}"]`).dispatchEvent('click'); await C.waitForTimeout(500); check(await C.locator(`[role=dialog][aria-label="${ms}"]`).count() === 1, 'a dot on the map opens the IPO panel', ms); await C.keyboard.press('Escape'); await C.waitForTimeout(300); }
  const wn = await C.locator('[data-el=IC-WEEK] .ic-chip').first().getAttribute('data-sym');
  await C.locator('[data-el=IC-WEEK] .ic-chip').first().click(); await C.waitForTimeout(500);
  check(await C.locator(`[role=dialog][aria-label="${wn}"]`).count() === 1, 'a name in "this week" opens the IPO panel', wn); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  const notBtn = await C.$$eval('main[data-el=IC] .tn-sym, main[data-el=IC] .ic-chip', (e) => e.filter((x) => x.tagName !== 'BUTTON').length);
  check(notBtn === 0, 'every stock symbol on the face is a button');

  // ---- page rules (fresh clean page)
  const R = await open('clean');
  for (const el of ['IC-TILES', 'IC-NEARC', 'IC-MAPC', 'IC-RECORDC', 'IC-WEEKC', 'IC-RESTC', 'IC-MORE']) check(await R.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  const old = await R.$$eval('main[data-el=IC] *', (e) => e.filter((x) => !x.closest('[data-el=IC-MORE]') && /(^|\s)(ipv2-|ip-|ip2-|i2-|t2-|sr-|iv-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (ipv2-, ip-, ip2-, i2-, t2-, sr-, iv-) outside the explain card', old.slice(0, 5));
  const style = await R.evaluate(() => {
    const out = { black: [], hatch: 0, mono: [], glyph: false };
    for (const x of document.querySelectorAll('main[data-el=IC] *')) {
      if (x.closest('[data-el=IC-MORE]')) continue; const cs = getComputedStyle(x), r = x.getBoundingClientRect();
      if (/rgb\(0, 0, 0\)|rgb\(18, 1[78], 1[67]\)|rgb\(20, 20, 19\)/.test(cs.backgroundColor) && r.width > 6 && r.height > 6) out.black.push(x.getAttribute('class'));
      if (/hatch/.test(x.getAttribute('class') || '') || x.tagName.toLowerCase() === 'pattern' || /repeating-linear-gradient/.test(cs.backgroundImage)) out.hatch++;
      if (/mono/i.test(cs.fontFamily) && [...x.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) out.mono.push(x.tagName + '.' + (x.getAttribute('class') || ''));
    }
    out.glyph = /[◆▪■▲▼◷]/.test(document.querySelector('main[data-el=IC]').innerText.replace(document.querySelector('[data-el=IC-MORE]').innerText, ''));
    return out;
  });
  check(style.black.length === 0 && style.hatch === 0 && style.mono.length === 0 && !style.glyph, 'no old drawing style outside the explain card (black squares, hatch, mono text, glyph marks)', style);
  const face = await R.evaluate(() => {
    const main = document.querySelector('main[data-el=IC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title')) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('p, li, .dc-tile, .ic-card, .dc-card-h, svg, .ic-rrow'); out.push({ s, fs: parseFloat(cs.fontSize), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : s }); }
    return out;
  });
  check(face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|dip-buy|n too small|(^|[\s(+\-−])[+\-−]?\d+(\.\d+)?R\b|_[a-z]+_|\b(baseClass|depthPct|durationD|retI|retL|inBase|baseLow|lockIns|tonight_count|by_mood|SHALLOW_NARROW|IPO_WINDOW|EDGE)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const WIN = /session|day|today|tonight|week|month/i;
  const noWin = face.filter((x) => /%|\bof 100\b|\bin 100\b/.test(x.s) && !WIN.test(x.ctx));
  check(noWin.length === 0, 'every percentage or "N of 100" has its time window in words nearby', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 120)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const tones = await R.evaluate(() => { const cs = getComputedStyle(document.querySelector('.dc-root')); const f = (s, p) => { const e = document.querySelector(s); return e ? getComputedStyle(e)[p] : null; };
    return { teal: cs.getPropertyValue('--dc-teal').trim(), amber: cs.getPropertyValue('--dc-amber').trim(), sn: f('[data-el=IC-MAP] circle[data-kind=sn]', 'fill'), up: f('[data-el=IC-REST] [data-seg=up]', 'backgroundColor'), down: f('[data-el=IC-REST] [data-seg=down]', 'backgroundColor'), low: f('[data-el=IC-CARD] line.ic-low', 'stroke'), buy: f('[data-el=IC-CARD] line.ic-buy', 'stroke') }; });
  const hex = (h) => { const m = /^#(..)(..)(..)$/.exec(h); return m ? `rgb(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)})` : h; };
  check(tones.sn === hex(tones.teal) && tones.up === hex(tones.teal) && tones.buy === hex(tones.teal) && tones.down === hex(tones.amber) && tones.low === hex(tones.amber), 'colour roles: good / rising = teal, falling / wrong-below = amber', tones);
  const M = await open('clean', 390); const ov = await M.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['trio:YOUNG', 'combo_vcp']);
    check((await Fp.locator('[data-el=IC-T-WORKS] [data-older-study]').count()) === 1, 'study findings: tile IC-T-WORKS says its claim comes from an older study file, not the replay');
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
