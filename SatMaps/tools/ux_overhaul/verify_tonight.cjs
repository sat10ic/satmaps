// TONIGHT v2 verifier (overhaul v2, 8 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md section 7.
// Usage: UX_CDP=http://127.0.0.1:9233 UX_BASE=http://127.0.0.1:5233 node tools/ux_overhaul/verify_tonight.cjs
// Read-only against the app; writes design/screens/overhaul/tonight/v2_interaction_checks.json (v1 interaction_checks.json untouched).
const {verifyCoherence} = require('./coherence_verify.cjs');
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/tonight');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5197';
const checks = [];
const check = (ok, message, details) => { checks.push({pass:!!ok, message, details}); };

// words on the face: visible text in main.t2 outside hovers, svg, chart labels and closed drawers
function faceWords() {
  const main = document.querySelector('main.t2'); if (!main) return {words:-1};
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip]')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter(x => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  const hon = document.querySelector('[data-el=T-HON]')?.innerText?.split(/\s+/).filter(x=>/[A-Za-z]/.test(x)).length ?? 0;
  return {words:n, honesty:hon, parts};
}
function visuals() {
  const blocks = [...document.querySelectorAll('section.t2-block')];
  return blocks.map(b => ({block:b.dataset.el, svg:b.querySelectorAll('svg').length, bars:b.querySelectorAll('.t2-rtrack,.t2-sq,.t2-paper,.t2-dstrip,.t2-hatch').length}));
}

(async () => {
  const browser = await chromium.connectOverCDP(process.env.UX_CDP || 'http://127.0.0.1:9226');
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000} });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto(`${BASE}/#tonight`);
    await page.locator('[data-el=T2-LANES] [data-lane]').first().waitFor({timeout:20000});
    await page.waitForTimeout(1500);
    await verifyCoherence(page, 'tonight', (ok,m,d)=>check(ok,'coherence: '+m,d));
    // band
    check(await page.locator('[data-el=T2-BAND]').count()===1, 'Band mounted once under the masthead');
    const hs = await page.locator('[data-el=T2-HEAD-SMALL]').innerText(), hl = await page.locator('[data-el=T2-HEAD-LARGE]').innerText();
    check(/small and mid caps/.test(hs) && /large caps/.test(hl), 'Two-tier headline: small/mid first, large caps second', {hs, hl});
    const ds = await page.evaluate(async b => (await fetch(b + '/data/decision_strip.json')).json(), BASE);
    const eff = {CHOPPY:'bumpy', EXPANDING:'sunny', FLUSH:'stormy'}[ds.state.effective_state];
    check(hs.includes(eff), 'Headline mood = decision_strip.state.effective_state', {eff, hs});
    const cells = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(cells === 120, 'Ribbon: 120 sessions at 1600', cells);
    check(await page.locator('[data-ribbon] .sr-cell').last().evaluate(e=>e.classList.contains('is-today')), 'Ribbon: last cell is today (outlined)');
    const rh = await page.locator('[data-ribbon] .sr-row').first().evaluate(e=>e.getBoundingClientRect().height);
    check(rh >= 38 && rh <= 42, 'Ribbon band is 40 px', rh);
    // blocks in order with a question each
    const order = await page.locator('section.t2-block').evaluateAll(els => els.map(e => [e.dataset.el, e.querySelector('h2')?.innerText ?? '']));
    check(JSON.stringify(order.map(o=>o[0]))===JSON.stringify(['T2-B1','T2-B2','T2-B3','T2-B4']) && order.every(o=>o[1].trim().endsWith('?')), 'Four blocks in routine order, each a question', order);
    // block 1
    check(await page.locator('[data-el=T2-SIZE] circle').count()===1, 'Size meter carries tonight\'s dot');
    check(await page.locator('[data-el=T2-BREADTH] circle').count()===1, 'Breadth band carries today\'s dot');
    check(await page.locator('[data-el=T2-CAPS] rect').count()===2, 'Large vs small caps: two bars');
    // block 2
    const lanes = await page.locator('[data-el=T2-LANES] [data-lane]').evaluateAll(els => els.map(e => ({id:e.dataset.lane, n:e.dataset.n===''?null:Number(e.dataset.n), bar:!!e.querySelector('svg.t2-lift rect'), thin:e.classList.contains('is-thin')})));
    check(lanes.length === (ds.lanes||[]).length, 'Every decision_strip lane has a row', lanes.length);
    check(lanes.every(l => (l.n!=null && l.n>=20) === l.bar), 'Bar drawn exactly when the mood has 20+ cases', lanes);
    check(await page.locator('.t2-thin-h').count() <= 1, '"Not enough proof yet" printed once as a group header');
    check(await page.locator('[data-el=T2-PAPER]').count() >= 1, 'Paper-entry dot strips on the face', await page.locator('[data-el=T2-PAPER]').count());
    check((await page.locator('[data-el=T2-PAPER]').first().locator('.t2-dot').count())===20, 'A paper strip has 20 dots');
    const works = await page.locator('.t2-lift rect.is-works').count(), worksWords = await page.locator('.t2-verdict.is-works').count();
    check(works === worksWords, 'Green bar only where the verdict word says Works (no contradicting markers)', {works, worksWords});
    const lh = await page.locator('[data-el=T2-LANES] [data-rank-header]').innerText();
    check(/in this state/.test(lh) && /since/.test(lh), 'Lane list prints "in this state" with its window', lh);
    // block 3
    const ur = await page.locator('[data-el=T2-UNUSUAL] .t2-rrow').count();
    check(ur>0 && ur<=6, 'Unusual: ranked rows (1-6)', ur);
    check(/ranked by/.test(await page.locator('[data-el=T2-UNUSUAL] [data-rank-header]').innerText()), 'Unusual list states its rank basis');
    // block 4
    check((await page.locator('[data-el=T2-ACTION]').innerText()).length > 10, 'Action line present');
    check(await page.locator('[data-el=T2-DONE] .t2-dstrip i').count()===20, 'Finished-evenings strip: 20 weekdays');
    // drawers
    const sums = await page.locator('[data-el=T2-DRAWERS] summary').allInnerTexts();
    check(JSON.stringify(sums)===JSON.stringify(['Why this state','Engine tonight','Read all values']), 'Three drawers, closed', sums);
    await page.locator('[data-el=T2-DRAWERS] summary', {hasText:'Why this state'}).click();
    check((await page.locator('[data-el=T2-DRAWERS] details[open]').innerText()).includes('Forward paper'), 'Why this state keeps the forward-paper line');
    await page.locator('[data-el=T2-DRAWERS] summary', {hasText:'Why this state'}).click();
    await page.locator('[data-el=T2-DRAWERS] summary', {hasText:'Engine tonight'}).click();
    await page.waitForTimeout(400);
    const counts = await page.locator('.pe-tonight-bars a > span:last-child').allTextContents();
    check(counts.length===4, 'Engine tonight keeps the four teacher counts', counts);
    await page.locator('[data-el=T2-DRAWERS] summary', {hasText:'Engine tonight'}).click();
    // grammar kill list
    const kill = await page.evaluate(() => {
      const main = document.querySelector('main.t2');
      const black = [...main.querySelectorAll('*')].filter(e => { const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return /rgb\((1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9])\)/.test(cs.backgroundColor) && r.width > 200 && r.height > 18; }).length;
      return {black, pills: document.querySelectorAll('.tn-verdict,.tn-mt,.tn-kicker,.tn-h,.tn-phase').length, tables: main.querySelectorAll('table,[role=table]').length};
    });
    check(kill.black===0 && kill.pills===0 && kill.tables===0, 'No black section bars, no pills/chips, no tables on the face', kill);
    // blue law
    const blue = await page.evaluate(() => [...document.querySelectorAll('main.t2 *')].filter(e => { const c = getComputedStyle(e); return [c.color, c.backgroundColor].some(v => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(v)) && !e.closest('[data-act="1"]'); }).length);
    check(blue===0, 'Blue only inside [data-act="1"]', blue);
    // words, visuals, fit
    const fw = await page.evaluate(faceWords); check(fw.words>0 && fw.words<=180, 'Face words <= 180 (chart labels, svg, hovers, closed drawers excluded)', fw);
    const vis = await page.evaluate(visuals); check(vis.every(v=>v.svg+v.bars>0), 'Every block carries a visual', vis);
    const fit = await page.evaluate(() => ({h:document.documentElement.scrollHeight}));
    check(fit.h<=1000, 'Fits one 1600x1000 viewport', fit);
    // interaction
    await page.locator('[data-el=T2-LANES] .t2-sym').first().click();
    check(await page.getByRole('dialog').isVisible(), 'A lane name opens the stock overlay');
    await page.keyboard.press('Escape');
    const before = Number(await page.locator('section.t2-block.is-cur').getAttribute('data-step'));
    await page.keyboard.press(before >= 4 ? 'N' : 'n');
    const after = Number(await page.locator('section.t2-block.is-cur').getAttribute('data-step'));
    check(after === (before >= 4 ? before - 1 : before + 1), 'Key n / N moves the focus ring to the next / previous block', {before, after});
    await page.screenshot({path:path.join(out,'v2_step_keys_1600.png')});
    // 390
    await page.setViewportSize({width:390,height:1000}); await page.waitForTimeout(600);
    const c390 = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(c390===40, 'Ribbon: 40 sessions at 390', c390);
    const w390 = await page.evaluate(() => { const m = document.querySelector('main.t2'); return {main:m.scrollWidth, client:m.clientWidth, doc:document.documentElement.scrollWidth}; });
    check(w390.main <= w390.client + 1, 'TONIGHT body has no horizontal overflow at 390 (shared masthead excluded)', w390);
    await ctx.close();
    // v1 routine stays whole at #holdings
    const c2 = await browser.newContext({viewport:{width:1600,height:1000}}); const p2 = await c2.newPage();
    await p2.goto(`${BASE}/#holdings`); await p2.locator('.tn-panel').waitFor({timeout:20000});
    check((await p2.locator('.tn-panel').getAttribute('data-step'))==='holdings', '#holdings still opens the v1 routine on the holdings step');
    await c2.close();
    check(errors.length===0, 'No runtime page errors', errors);
  } catch(e) { checks.push({pass:false, error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} }
  fs.writeFileSync(path.join(out,'v2_interaction_checks.json'), JSON.stringify(checks,null,2));
  for (const c of checks) console.log(`${c.pass?'PASS':'FAIL'}  ${c.message ?? c.error}${c.pass?'':'  '+JSON.stringify(c.details ?? '').slice(0,300)}`);
  console.log(`${checks.filter(c=>c.pass).length} of ${checks.length} PASS`);
  process.exit(checks.every(c=>c.pass)?0:1);
})();
