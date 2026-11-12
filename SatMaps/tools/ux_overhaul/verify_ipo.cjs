// IPO v2 verifier, from the element manifest in design/ux_overhaul/briefs/V2_IPO_2026-11.md §7.
// Usage: UX_BASE=http://127.0.0.1:5203 [UX_CDP=http://127.0.0.1:9233] [UX_OUT=<dir>] node tools/ux_overhaul/verify_ipo.cjs
// Pins the classic look (?desk=classic); the clean look has its own verifier, verify_ipo_clean.cjs.
// With UX_CDP it uses that browser and closes only its own contexts; without it, it launches (and closes) its own headless browser.
const { verifyCoherence } = require('./coherence_verify.cjs');
let chromium;
try { ({ chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright')); } catch (e) { ({ chromium } = require('playwright')); }
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = process.env.UX_OUT ? path.resolve(process.env.UX_OUT) : path.join(root, 'design/screens/overhaul/ipo');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5197';
const results = [];
const check = (ok, message, details) => { results.push({ pass: !!ok, message, details }); };

// words on the face: visible text in main.i2 outside svg, chart labels, hovers and closed drawers (the shared honesty line is outside main)
function faceWords() {
  const main = document.querySelector('main.i2'); if (!main) return { words: -1 };
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip]')) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  const drawers = [...document.querySelectorAll('.ipv2-drawers button')].map((b) => b.textContent).join(' ').split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length;
  return { words: n + drawers, main: n, drawers, parts };
}
const MOOD = { EXPANDING: 'sunny', CHOPPY: 'bumpy', CHOP: 'bumpy', FLUSH: 'stormy' };
const WORD = { EXPANDING: 'expanding', CHOPPY: 'choppy', CHOP: 'choppy', FLUSH: 'washout', TRENDING: 'trending' };

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const cdp = process.env.UX_CDP || process.env.IPO_CDP;
  const browser = cdp ? await chromium.connectOverCDP(cdp) : await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    await page.goto(`${BASE}/?desk=classic#ipo`, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await page.locator('[data-el=I2-ANSWER]').waitFor({ timeout: 60000 });
    await page.locator('[data-ribbon]').first().waitFor({ timeout: 30000 });
    await page.waitForTimeout(2000);

    const p = await page.evaluate(async (b) => {
      const J = (f) => fetch(b + '/data/' + f).then((r) => r.json());
      const D = await J('ipo.json'), ds = await J('decision_strip.json');
      const d = new Date(D.session + 'T00:00:00Z'); d.setUTCMonth(d.getUTCMonth() - 6);
      const cut = d.toISOString().slice(0, 10);
      const real = D.items.filter((x) => x.kind === 'ipo' && x.listed >= cut);
      const near = real.filter((x) => x.liq && !(x.retI != null && x.retI < 0) && (x.bo || (x.dist != null && x.dist >= 0 && x.dist <= 5)));
      const rest = real.filter((x) => !near.includes(x));
      const st = (x) => (x.inBase ? 'rest' : x.sma20 != null && x.close >= x.sma20 ? 'up' : 'down');
      const cnt = (k) => rest.filter((x) => st(x) === k).length;
      const byS = Object.fromEntries(near.map((x) => [x.s, { dist: x.dist, bo: x.bo, baseLow: x.baseLow }]));
      const lane = (ds.lanes || []).find((l) => l.id === 'IPO_SHALLOW_NARROW') || null;
      return { real: real.length, near: near.length, others: rest.length, names: near.map((x) => x.s).sort(), rest: cnt('rest'), up: cnt('up'), down: cnt('down'), byS, state: ds.state, lane };
    }, BASE);

    // fit + band
    const scrollH = await page.evaluate(() => document.documentElement.scrollHeight);
    check(scrollH <= 1000, 'Fits one 1600x1000 viewport (drawers closed)', { scrollH });
    const eff = p.state.effective_state || p.state.small_mid_state, router = p.state.router, mood = MOOD[eff];
    const hs = (await page.locator('[data-el=I2-HEAD-SMALL]').innerText()).trim();
    check(hs.startsWith(`Mood: ${mood} for small and mid caps (${WORD[eff]})`), 'Band headline = effective_state (small and mid caps)', { hs, eff });
    const hl = (await page.locator('[data-el=I2-HEAD-LARGE]').innerText()).trim();
    check(hl.startsWith(`large caps ${MOOD[router]} (${WORD[router]})`), 'Band side line = router (large caps)', { hl, router });
    const rib = await page.evaluate(() => { const r = document.querySelector('[data-el=I2-BAND] [data-ribbon]'); if (!r) return null; const c = r.querySelectorAll('.sr-cell'); return { n: c.length, today: c[c.length - 1]?.classList.contains('is-today'), h: Math.round(r.querySelector('.sr-row').getBoundingClientRect().height) }; });
    check(rib && rib.n === 120 && rib.today && rib.h === 40, 'Ribbon: 120 sessions at 1600, 40 px, today outlined last', rib);

    // blocks in order, each with an h2 question
    const blocks = await page.$$eval('main.i2 section.t2-block', (s) => s.map((e) => ({ el: e.dataset.el, q: e.querySelector('h2')?.textContent || '' })));
    check(blocks.map((b) => b.el).join() === 'I2-B1,I2-B2,I2-B3' && blocks.every((b) => /\?$/.test(b.q)), 'Three blocks in order, each headed by a question', blocks);

    // answer line
    const tiles = page.locator('main.i2 .ipv2-card');
    const nT = await tiles.count();
    const tileInfo = await tiles.evaluateAll((els) => els.map((e) => ({ s: e.dataset.sym, worth: e.dataset.worth === '1', vw: e.querySelector('[data-el=I2-VERDICT]')?.textContent || '', vwBorder: getComputedStyle(e.querySelector('[data-el=I2-VERDICT]')).borderTopStyle, phrase: e.querySelector('[data-el=I2-PHRASE]')?.textContent || '' })));
    const worthN = tileInfo.filter((t) => t.worth).length;
    const ans = (await page.locator('[data-el=I2-ANSWER]').innerText()).trim();
    const expAns = p.near ? `${p.near} new ${p.near === 1 ? 'listing is' : 'listings are'} near a buy point tonight; ${worthN ? `${worthN} ${worthN === 1 ? 'is' : 'are'} worth watching` : 'none is worth watching'}.` : 'No new listing is near a buy point tonight. Wait.';
    // round 4 (review F2): the answer leads with the worth-watching count and says the rest only sit near their 20-session high
    const restN = (p.near || 0) - worthN;
    const ansOk = !p.near ? ans === expAns : ans.startsWith(`${worthN ? worthN : 'No'} `) && /worth watching/.test(ans) && (restN <= 0 || ans.includes(`${restN} more`)) && !/near a buy point/.test(ans);
    check(ansOk, 'Answer line = worth-watching tiles first, then the count that is only near its 20-session high (payload nearBuy)', { ans, near: p.near, worthN, restN });

    // hero tiles (kept form)
    if (p.near) {
      check(nT === p.near && tileInfo.map((t) => t.s).sort().join() === p.names.join(), 'Tiles = the payload nearBuy set (names equal)', { tiles: tileInfo.map((t) => t.s), expected: p.names });
    } else check(nT > 0 && nT <= 4, 'Zero-near state shows up to 4 closest tiles', { nT });
    const firstMuted = tileInfo.findIndex((t) => !t.worth);
    check(firstMuted === -1 || tileInfo.slice(firstMuted).every((t) => !t.worth), 'Worth-watching tiles come first (rank basis)', tileInfo.map((t) => [t.s, t.worth]));
    const svgOk = await page.$$eval('main.i2 .ipv2-card > svg:first-of-type', (svgs) => svgs.map((s) => ({ rules: s.querySelectorAll('.ipv2-ipo, .ipv2-buy').length, zone: !!s.querySelector('.ipv2-zone'), dot: !!s.querySelector('.ipv2-dot'), path: !!s.querySelector('.ipv2-path') })));
    check(svgOk.length === nT && svgOk.every((r) => r.rules === 2 && r.zone && r.dot && r.path), 'Each tile chart: price path, IPO-price and buy-point rules, 5% zone, today dot', svgOk);
    const collisions = await page.locator('main.i2 .ipv2-card > svg:first-of-type').evaluateAll((svgs) => svgs.flatMap((s) => {
      const labs = [...s.querySelectorAll('[data-chart-label]')].filter((e) => e.getBBox().y < 40).map((e) => ({ text: e.textContent, box: e.getBBox() })), hits = [];
      for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) { const a = labs[i].box, b = labs[j].box; if (a.x < b.x + b.width && a.x + a.width > b.x && a.y < b.y + b.height && a.y + a.height > b.y) hits.push([labs[i].text, labs[j].text]); }
      return hits;
    }));
    check(collisions.length === 0, 'Tile chart labels do not collide', collisions);
    const rulers = await page.$$eval('main.i2 .ipv2-card', (els) => els.map((e) => { const r = e.querySelector('[data-el=I2-RULER]'); return { s: e.dataset.sym, ok: !!r, buy: !!r?.querySelector('[data-mark=buy]'), today: !!r?.querySelector('[data-mark=today]'), wrong: !!r?.querySelector('[data-mark=wrong]'), end: r ? [...r.querySelectorAll('text')].map((t) => t.textContent) : [] }; }));
    const rulerOk = rulers.every((r) => { const x = p.byS[r.s]; if (!x) return r.ok; const dw = x.dist == null ? 'buy point not read' : x.dist >= 0 ? `${x.dist.toFixed(1)}% below buy point` : `${(-x.dist).toFixed(1)}% above buy point`; return r.ok && r.buy && r.today && r.wrong === (x.baseLow != null) && (r.end.includes(dw) || r.end.includes(dw.replace('buy point', '20-session high'))); }); // no base yet: the diamond is the 20-session high (review F2)
    check(rulerOk, 'Each tile ruler: buy-point diamond, today dot, wrong-below tick when a base low exists, distance label = payload dist', rulers);
    check(await page.locator('main.i2 .ipv2-why-chip, main.i2 .ipv2-pill').count() === 0, 'No boxed why-chips or verdict pills on the face');
    check(tileInfo.every((t) => t.vw && t.vwBorder === 'none'), 'Verdict word is plain text (no border)', tileInfo.map((t) => [t.s, t.vw, t.vwBorder]));
    check(tileInfo.every((t) => t.phrase && t.phrase.split(/\s+/).filter((w) => /[A-Za-z]/.test(w)).length <= 6), 'One label phrase per tile, at most 6 words', tileInfo.map((t) => t.phrase));

    // scope words + rank basis
    const b1 = await page.locator('[data-el=I2-B1] [data-rank-header]').innerText();
    check(/sorted/.test(b1) && /all states \(no per-mood data yet\)/.test(b1), 'Block 1 header: rank basis + "all states (no per-mood data yet)"', { b1 });
    const b3 = await page.locator('[data-el=I2-B3]').innerText();
    check(/all states \(no per-mood data yet\)/.test(b3), 'Block 3 prints "all states (no per-mood data yet)"');

    // block 2: by-mood lane
    const lane = p.lane;
    const rows = await page.$$eval('[data-el=I2-LANE] .i2-lrow', (rs) => rs.map((r) => ({ mood: r.dataset.mood, n: +r.dataset.n, bar: !!r.querySelector('svg rect'), works: !!r.querySelector('svg rect.is-works'), verdict: r.querySelector('.t2-verdict')?.textContent || '' })));
    const b2 = await page.locator('[data-el=I2-B2]').innerText();
    check(/in this state/.test(b2), 'Block 2 prints "in this state"', { b2: b2.slice(0, 200) });
    if (lane) {
      const bm = lane.by_mood[mood];
      const expV = bm.n < 20 ? `Not enough proof yet in ${mood} markets` : /PROMISING-IN-STATE|^PROVEN/.test(bm.word) ? `Works in ${mood} markets` : /UNTESTED|UNDER_TEST/.test(bm.word) ? `Being tested in ${mood} markets` : null;
      check(rows.length === 1 && rows[0].mood === mood && rows[0].n === bm.n, 'Block 2 shows this mood only by default, n from by_mood', { rows, mood, n: bm.n });
      check(rows[0] && (!expV || rows[0].verdict === expV), 'Verdict word carries the mood', { got: rows[0]?.verdict, expV });
      check(rows.every((r) => r.bar === (r.n >= 20)) && rows.every((r) => r.works === r.verdict.startsWith('Works')), 'Bar drawn only when n >= 20; green only on Works', rows);
      await page.locator('[data-el=I2-ALLSTATES]').click();
      await page.waitForTimeout(200);
      const all = await page.$$eval('[data-el=I2-LANE] .i2-lrow', (rs) => rs.map((r) => ({ mood: r.dataset.mood, n: +r.dataset.n, bar: !!r.querySelector('svg rect'), works: !!r.querySelector('svg rect.is-works'), verdict: r.querySelector('.t2-verdict')?.textContent || '' })));
      check(all.length === Object.keys(lane.by_mood).length && all.every((r) => r.n === lane.by_mood[r.mood].n) && all.every((r) => r.bar === (r.n >= 20 && !lane.by_mood[r.mood].insufficient)), 'One click "all states" shows every mood row with its own n', all);
      check(/all states/.test(await page.locator('[data-el=I2-B2] .t2-list-h').innerText()), 'Scope line switches to "all states"');
      await page.locator('[data-el=I2-ALLSTATES]').click();
      await page.waitForTimeout(200);
      check(await page.locator('[data-el=I2-LANE] .i2-lrow').count() === 1, 'Second click returns to this state only');
    }
    check(await page.locator('[data-el=I2-YOUNG]').count() === 1, 'Young-listing rule line displayed (graded, never blocked)');

    // block 3: stacked bar
    const seg = await page.$$eval('[data-el=I2-RESTBAR] .ipv2-seg', (bs) => bs.map((b) => ({ k: b.className, n: Number(b.textContent.trim().split(' ')[0]) })));
    const sum = seg.reduce((a, s) => a + s.n, 0);
    const byKind = Object.fromEntries(seg.map((s) => [s.k.includes('is-rest') ? 'rest' : s.k.includes('is-up') ? 'up' : 'down', s.n]));
    check(sum === p.others && byKind.rest === p.rest && byKind.up === p.up && byKind.down === p.down, 'Stacked bar sums to the others and matches the payload split', { seg, payload: { others: p.others, rest: p.rest, up: p.up, down: p.down } });
    const q3 = await page.locator('[data-el=I2-B3] h2').innerText();
    check(q3.includes(String(p.others)), 'Block 3 question carries the count of the others', { q3 });

    // words + visuals
    const fw = await page.evaluate(faceWords);
    check(fw.words > 0 && fw.words <= 180, 'Face words <= 180 (svg, chart labels, hovers, closed drawers and shared honesty line excluded)', fw);
    const vis = await page.evaluate(() => ({ ribbon: document.querySelectorAll('main.i2 [data-ribbon]').length, tileCharts: document.querySelectorAll('main.i2 .ipv2-card > svg:first-of-type').length, rulers: document.querySelectorAll('main.i2 [data-el=I2-RULER]').length, lift: document.querySelectorAll('main.i2 [data-el=I2-LANE] svg, main.i2 [data-el=I2-LANE] .i2-hatch').length, stacked: document.querySelectorAll('main.i2 .ipv2-track').length }));
    const vTotal = Object.values(vis).reduce((a, b) => a + b, 0);
    check(vTotal >= 8 + 1 && vis.tileCharts === nT && vis.rulers === nT, 'Visuals on face >= v1 (v1: 7 tile charts + 1 stacked bar = 8)', { ...vis, vTotal });
    const blueFace = await page.evaluate(() => [...document.querySelectorAll('main.i2 *')].filter((e) => !e.closest('[data-act]')).filter((e) => { const cs = getComputedStyle(e); return [cs.color, cs.backgroundColor, cs.fill, cs.stroke].some((c) => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(c)); }).length);
    check(blueFace === 0, 'No Electric Blue on the face (no ACT on IPO)', { blueFace });

    // coherence gates (shared)
    await verifyCoherence(page, 'ipo', check);

    // drawers: six text links, none mounted while closed, each opens
    check(await page.locator('.ipv2-dbtn').count() === 6, 'Six drawer links');
    check(await page.locator('.ipv2-dbody').count() === 0, 'No drawer body mounted while closed');
    const dbBorder = await page.$$eval('.ipv2-dbtn', (bs) => bs.map((b) => getComputedStyle(b).borderTopStyle + '/' + getComputedStyle(b).backgroundColor));
    check(dbBorder.every((s) => s.startsWith('none/') && /rgba\(0, 0, 0, 0\)|transparent/.test(s)), 'Drawer links are plain text (no boxes)', dbBorder);
    const open = async (re) => page.locator('.ipv2-dbtn', { hasText: re }).click();
    await open(/All \d+ listings/);
    await page.locator('.ipv2-dbody .ip-list .ip-entry').first().waitFor({ timeout: 15000 });
    check(await page.locator('.ipv2-dbody .ip-list .ip-entry').count() === p.real, 'All-listings drawer lists every IPO in the window', { real: p.real });
    await open(/All \d+ listings/);
    await page.locator('[data-el=I2-RESTBAR] .ipv2-seg.is-rest').click();
    await page.locator('.ipv2-dbody .ip-list .ip-entry').first().waitFor({ timeout: 15000 });
    check(await page.locator('.ipv2-dbody .ip-list .ip-entry').count() === p.rest, 'Resting part lists exactly the resting names', { rest: p.rest });
    check(/resting, not near a buy point/.test(await page.locator('.ip-lh').first().textContent()), 'List header names the filtered group');
    await open(/All \d+ listings/);
    await open(/^▸ What to do$|What to do$/);
    await page.locator('.ipv2-dbody .ipv2-todo').waitFor({ timeout: 15000 });
    const todo = await page.$$eval('.ipv2-dbody .ipv2-todo tbody tr', (rs) => rs.map((r) => r.querySelector('td').textContent.replace('SME', '').trim()));
    check(todo.join() === tileInfo.map((t) => t.s).join(), 'What-to-do table rows = tiles, same order', { todo });
    await open(/^▸ What to do$|What to do$/);
    for (const [re, sel] of [['Changed this week', '.iv-changed'], ['Leading before price', '.iv-rs'], ['After a breakout', '[data-lf="IPO-OUTCOME-HORIZONS"]'], ['Learn', '.ip-learn-body']]) {
      await open(re);
      let ok = true; try { await page.locator(`.ipv2-dbody ${sel}`).first().waitFor({ timeout: 15000 }); } catch (e) { ok = false; }
      check(ok, `Drawer "${re}" opens and renders`);
      await open(re);
    }

    // tile opens the panel; Escape closes
    if (nT) {
      await tiles.first().click();
      let ok = true; try { await page.locator('[role="dialog"]').waitFor({ timeout: 15000 }); } catch (e) { ok = false; }
      check(ok, 'Clicking a tile opens the IPO panel');
      await page.keyboard.press('Escape'); await page.waitForTimeout(300);
      check(await page.locator('[role="dialog"]').count() === 0, 'Escape closes the IPO panel');
    }
    check(errors.length === 0, 'No runtime errors', { errors: errors.slice(0, 5) });
  } catch (e) {
    check(false, 'Verifier ran to completion', { error: String(e).slice(0, 400) });
  }
  try {
    const m = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mp = await m.newPage();
    await mp.goto(`${BASE}/?desk=classic#ipo`, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await mp.locator('[data-el=I2-ANSWER]').waitFor({ timeout: 60000 });
    await mp.locator('[data-ribbon]').first().waitFor({ timeout: 30000 });
    await mp.waitForTimeout(1500);
    const r = await mp.evaluate(() => ({ sw: document.documentElement.scrollWidth, cols: (() => { const g = document.querySelector('main.i2 .ipv2-cards'); return g ? getComputedStyle(g).gridTemplateColumns.split(' ').length : 0; })(), cells: document.querySelectorAll('[data-el=I2-BAND] .sr-cell').length,
      bodyOverflow: [...document.querySelectorAll('main.i2 *')].filter((e) => e.getBoundingClientRect().right > 391).length, minFont: Math.min(...[...document.querySelectorAll('main.i2 *')].filter((e) => e.childNodes.length && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && e.getClientRects().length).map((e) => parseFloat(getComputedStyle(e).fontSize))) }));
    check(r.sw <= 390 && r.bodyOverflow === 0, 'No horizontal overflow at 390 (IPO body)', r);
    check(r.cols === 1, 'Tiles stack one per row at 390', r);
    check(r.cells === 40, 'Ribbon shows 40 sessions at 390', r);
    check(r.minFont >= 12, 'Nothing on the face below 12 px at 390', r);
    await mp.screenshot({ path: path.join(out, 'v2_verify_390_full.png'), fullPage: true });
    await m.close();
  } catch (e) {
    check(false, 'Mobile verifier ran to completion', { error: String(e).slice(0, 300) });
  }
  const failed = results.filter((r) => !r.pass).length;
  const report = { route: 'ipo', contract: 'V2_IPO_2026-11', base: BASE, generatedAt: new Date().toISOString(), passed: results.length - failed, total: results.length, results };
  fs.writeFileSync(path.join(out, 'v2_verify_ipo.json'), JSON.stringify(report, null, 2));
  for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'}  ${r.message}${r.pass ? '' : '  ' + JSON.stringify(r.details).slice(0, 300)}`);
  console.log(`${results.length - failed} of ${results.length} pass`);
  await ctx.close();
  if (!cdp) await browser.close();
  process.exit(0);
})();
