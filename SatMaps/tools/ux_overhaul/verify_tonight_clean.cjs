// TONIGHT, clean look: the native build must show the same datapoints as the classic face (which verify_tonight.cjs checks
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// against the payloads). This script renders both looks and compares them value by value, then checks the clean page's own
// rules (every card present, no classic block left, no horizontal overflow at 390, no page error).
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_tonight_clean.cjs
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 300))); };
const nums = (s) => ((s || '').match(/-?\d[\d,]*(?:\.\d+)?/g) || []).map((x) => Number(x.replace(/,/g, '')));
(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(String(e)));
    await p.goto(BASE + '/?desk=' + look + '#tonight', { waitUntil: 'load' });
    await p.waitForSelector(look === 'clean' ? '[data-el=TN-BUY-ROWS] [data-sym]' : '[data-el=T2-UNUSUAL] li', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + (look === 'clean' ? '[data-el=TN-BUY-ROWS] [data-sym]' : '[data-el=T2-UNUSUAL] li'), String(e).slice(0, 160))); await p.waitForTimeout(1500); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
  // 1 market
  const sizeA = (await txt(A, '[data-el=T2-SIZE-WORD]')).trim(), sizeC = await txt(C, '[data-el=TN-MARKET] h2');
  check(sizeA.length > 0 && sizeC.includes(sizeA), 'size sentence = classic', [sizeC, sizeA]);
  const bA = nums(await txt(A, '[data-el=T2-BREADTH-WORD]'))[0], bC = Number(await C.locator('[data-el=TN-BREADTH]').getAttribute('data-pct'));
  check(bA === bC && nums(await txt(C, '[data-el=TN-T-BREADTH] b'))[0] === bA, 'breadth (scale and tile) = classic', [bA, bC]);
  const capA = nums(await A.locator('[data-el=T2-CAPS] svg').getAttribute('aria-label')), capC = await C.$$eval('[data-el=TN-CAPS] .tn-bar', (e) => e.map((x) => Number(x.dataset.pct)));
  check(capA.length === capC.length && capA.every((v, i) => Math.abs(Math.abs(v) - Math.abs(capC[i])) < 0.051), 'month bars = classic', [capA, capC]);
  const mk = await C.$$eval('[data-el=TN-BACKDROP] .tn-mk', (e) => e.map((x) => [x.dataset.layer, x.dataset.word, x.title]));
  check(mk.length === 6 && mk.every((r) => r[2].startsWith(r[0]) && (!r[1] || r[2].toLowerCase().includes(r[1].toLowerCase()))), 'six backdrop rows carry their layer and word', mk);
  check(await C.locator('[data-el=TN-MARKET] svg').count() >= 1, '120-session breadth line drawn');
  // 2 setup types
  const lA = await A.$$eval('[data-el=T2-LANES] [data-lane]', (e) => e.map((x) => [x.dataset.lane, x.dataset.n, x.querySelector('[data-el=T2-NOTREAD]') ? 'nr' : ((x.querySelector('.t2-tn em') || {}).textContent || ''), (x.querySelector('[data-el=T2-PAPER]') || {}).title || '']));
  const lC = await C.$$eval('[data-el=TN-LANES] [data-lane]', (e) => e.map((x) => [x.dataset.lane, x.dataset.n, x.dataset.tonight === '' ? 'nr' : x.dataset.tonight, (x.querySelector('.tn-paper[data-total]') || {}).title || '']));
  check(lA.length > 0 && JSON.stringify(lA.map((r) => r.slice(0, 3))) === JSON.stringify(lC.map((r) => r.slice(0, 3))), 'setup types: same ' + lA.length + ' rows, order, case counts and names tonight', [lA.map((r) => r.slice(0, 3)), lC.map((r) => r.slice(0, 3))]);
  const paperKey = (t) => { const m = /^(\d+) paper entries.*?: (\d+) won, (\d+) lost, (\d+) open, (\d+) could/.exec(t || ''); return m ? m.slice(1).join() : ''; };
  check(lA.every((r, i) => paperKey(r[3]) === paperKey(lC[i][3])), 'paper record (total, won, lost, open, unscored) = classic', [lA.map((r) => paperKey(r[3])), lC.map((r) => paperKey(r[3]))]);
  const tW = nums(await txt(C, '[data-el=TN-T-WORKS] b')), nWorks = await C.$$eval('[data-el=TN-LANES] .tn-ln em.is-up', (e) => e.length), nWorksA = await A.$$eval('[data-el=T2-LANES] .t2-verdict.is-works', (e) => e.length);
  check(tW[0] === nWorks && nWorks === nWorksA && tW[1] === lC.length, 'tile "setup types that work" = rows marked working (same as classic) of all rows', [tW, nWorks, nWorksA, lC.length]);
  await C.locator('[data-el=TN-WORKS] .dc-seg button').nth(1).click(); await C.waitForTimeout(250);
  check(await C.$$eval('[data-el=TN-LANES] .tn-lane:not(.tn-lane-h) .tn-mood3', (e) => e.length) === lC.length, 'all-three view: three bars for every row');
  await C.locator('[data-el=TN-WORKS] .dc-seg button').nth(0).click();
  const cA = nums(await txt(A, '[data-el=T2-COACH]')), cC = await C.$$eval('[data-el=TN-COACH] .tn-bar', (e) => e.map((x) => Number(x.dataset.fired)));
  check(cC.length > 0 && cC.every((v) => cA.includes(v)), 'rules fired by coach = classic', [cA, cC]);
  // 3 big buyers
  const uA = await A.$$eval('[data-el=T2-UNUSUAL] li', (e) => e.map((x) => [x.querySelector('.t2-sym').textContent, x.dataset.signs, x.querySelector('.t2-rv').textContent]));
  const uC = await C.$$eval('[data-el=TN-BUY-ROWS] .tn-brow[data-sym]', (e) => e.map((x) => [x.dataset.sym, x.dataset.signs, x.dataset.score, x.querySelectorAll('.tn-cells i.is-on').length, x.querySelectorAll('.tn-cells i').length]));
  check(uA.length > 0 && JSON.stringify(uA) === JSON.stringify(uC.map((r) => r.slice(0, 3))), 'big buyers: same ' + uA.length + ' names, order, sign counts, scores', [uA, uC]);
  check(uC.every((r) => r[4] === 10 && r[3] === Number(r[1])), 'each row draws ten cells and lights exactly its signs', uC);
  const footA = nums(await txt(A, '[data-el=T2-UNUSUAL] .t2-sub3 > span:last-child'))[0];
  check(nums(await txt(C, '[data-el=TN-BUYERS] h2'))[1] === footA && nums(await txt(C, '[data-el=TN-T-BUYERS] b'))[0] === footA, 'count of names with unusual buying (title and tile) = classic', footA);
  // 4 the open
  const ordA = (await txt(A, '[data-el=T2-ORDERS]')).trim();
  check(ordA.length > 0 && (await txt(C, '[data-el=TN-OPEN] h2')).includes(ordA), 'order word = classic', ordA);
  check((await txt(C, '[data-el=TN-ACTION]')).trim() === (await txt(A, '[data-el=T2-ACTION]')).trim(), 'action sentence = classic', [await txt(C, '[data-el=TN-ACTION]'), await txt(A, '[data-el=T2-ACTION]')]);
  const mA = nums(await A.locator('.t2-capw .t2-cap-w').first().innerText().catch(() => '')), cap = C.locator('[data-el=TN-CAP]');
  check(mA.length === 2 && Number(await cap.getAttribute('data-left')) === mA[0] && Number(await cap.getAttribute('data-cap')) === mA[1] && (await cap.locator('i').count()) === mA[1], 'trades free = classic, one square per allowed trade', mA);
  const wA = await A.$$eval('[data-el=T2-WATCH] [data-sym]', (e) => e.map((x) => [x.dataset.sym, x.dataset.score])), wC = await C.$$eval('[data-el=TN-WATCH] [data-sym]', (e) => e.map((x) => [x.dataset.sym, x.dataset.score]));
  check(wA.length > 0 && JSON.stringify(wA) === JSON.stringify(wC), 'watch list names and confidence = classic', [wA, wC]);
  check((await txt(C, '[data-el=TN-T-WATCH] b')).trim() === (wC[0] || [])[0], 'tile "top watch name" = first watch card');
  check(await C.$$eval('[data-el=TN-WATCH] canvas, [data-el=TN-WATCH] svg', (e) => e.length) >= wC.length, 'each watch card draws its candles');
  check(await C.$$eval('[data-el=TN-DONE] .tn-dstrip i', (e) => e.length) === await A.$$eval('[data-el=T2-DONE] .t2-dstrip i', (e) => e.length), 'finished-evenings strip: same sessions');
  check((await C.locator('[data-el=TN-HOLD]').innerText()).trim().length > 0 && await C.locator('[data-el=TN-MORE] [data-el=T2-DRAWERS] summary').count() === await A.locator('[data-el=T2-DRAWERS] summary').count(), 'holdings line present; every drawer carried over');
  // page rules
  for (const el of ['TN-TILES', 'TN-MARKET', 'TN-WORKS', 'TN-BUYERS', 'TN-OPEN', 'TN-MORE']) check(await C.locator('[data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await C.$$eval('.t2-block, .t2-band, .t2-grid', (e) => e.length) === 0, 'no classic block left on the clean page');
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['average_stock', 'sign_delivery', 'descriptive_list']);
    check((await Fp.locator('[data-el=TN-OPEN] p.cl-fnd[data-finding=descriptive_list]').count()) === 1, "study findings: owner's line (descriptive list, no measured net edge) on the watch list card");
    check((await Fp.locator('[data-el=TN-T-WORKS] [data-older-study]').count()) === 1, 'study findings: tile TN-T-WORKS says its claim comes from an older study file, not the replay');
  }
  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
