// TONIGHT v2 verifier (overhaul v2, 8 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md section 7.
// 9 Nov repair: manifest extended per the brief's "9 Nov repair" section; runs on Windows and Linux (UX_CDP optional: without it Chromium is launched).
// Usage: UX_BASE=http://127.0.0.1:5222 [UX_CDP=http://127.0.0.1:9233] [UX_OUT=<dir>] [UX_SHOTS=<round>] node tools/ux_overhaul/verify_tonight.cjs
// Read-only against the app; writes <UX_OUT or design/screens/overhaul/tonight>/v2_interaction_checks.json (v1 interaction_checks.json untouched).
const {verifyCoherence} = require('./coherence_verify.cjs');
const { chromium } = (() => { for (const p of ['playwright', 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright', '/opt/node22/lib/node_modules/playwright']) { try { return require(p); } catch {} } throw new Error('playwright not found'); })();
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const shots = path.join(root, 'design/screens/overhaul/tonight');
const out = process.env.UX_OUT || shots;
const ROUND = process.env.UX_SHOTS || null; // when set, also writes v2_r<ROUND>_pinned_1600.png and v2_r<ROUND>_drawers_1600.png (never overwrites)
const shot = (name) => { const f = path.join(shots, name); return fs.existsSync(f) ? null : f; };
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
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip],.sr-only')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter(x => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  const hon = document.querySelector('[data-el=T-HON]')?.innerText?.split(/\s+/).filter(x=>/[A-Za-z]/.test(x)).length ?? 0;
  return {words:n, honesty:hon, parts};
}
function visuals() {
  const blocks = [...document.querySelectorAll('section.t2-block')];
  return blocks.map(b => ({block:b.dataset.el, svg:b.querySelectorAll('svg').length, bars:b.querySelectorAll('.t2-rtrack,.t2-sq,.t2-paper,.t2-dstrip,.t2-hatch,.t2-signs,.t2-capm,.t2-ctrack').length}));
}

(async () => {
  const browser = process.env.UX_CDP ? await chromium.connectOverCDP(process.env.UX_CDP) : await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000} });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto(`${BASE}/?desk=classic#tonight`);
    await page.locator('[data-el=T2-LANES] [data-lane]').first().waitFor({timeout:20000});
    await page.waitForTimeout(1500);
    await verifyCoherence(page, 'tonight', (ok,m,d)=>check(ok,'coherence: '+m,d));
    // band
    check(await page.locator('[data-el=T2-BAND]').count()===1, 'Band mounted once under the masthead');
    const hs = await page.locator('[data-el=T2-HEAD-SMALL]').innerText(), hl = await page.locator('[data-el=T2-HEAD-LARGE]').innerText();
    check(/small and mid caps/i.test(hs) && /large caps/i.test(hl), 'Two-tier headline: small/mid first, large caps second', {hs, hl});
    const ds = await page.evaluate(async b => (await fetch(b + '/data/decision_strip.json')).json(), BASE);
    const eff = {CHOPPY:'bumpy', EXPANDING:'sunny', FLUSH:'stormy'}[ds.state.effective_state];
    check(hs.includes(eff), 'Headline mood = decision_strip.state.effective_state', {eff, hs});
    const cells = await page.locator('[data-ribbon] [data-kind]').count();
    check(cells === 120, 'Ribbon: 120 sessions at 1600 (gap cells included)', cells);
    const tm = ds.tonight_mood || {};
    const effM = await page.locator('[data-el=T2-TODAY-EFF]').getAttribute('data-mood'), larM = await page.locator('[data-el=T2-TODAY-LARGE]').getAttribute('data-mood');
    check(effM === (tm.effective_mood || eff) && larM === (tm.large_cap_mood || tm.mood), 'Ribbon today tile: top = effective (small/mid) mood, bottom = large-cap mood', {effM, larM});
    const cal = await page.evaluate(async b => (await fetch(b + '/data/mood_calendar.json')).json(), BASE);
    const keys = Object.keys(cal.sessions).filter(d => d < cal.tonight_session).sort(); const lastRec = keys[keys.length-1];
    const exp = []; for (let d = new Date(lastRec+'T00:00:00Z'); ; ) { d.setUTCDate(d.getUTCDate()+1); const k = d.toISOString().slice(0,10); if (k >= cal.tonight_session) break; if (d.getUTCDay()%6) exp.push(k); }
    const gapDates = await page.locator('[data-ribbon] [data-kind=gap]').evaluateAll(els => els.map(e => e.dataset.date));
    check(JSON.stringify(gapDates) === JSON.stringify(exp), 'Ribbon: weekdays missing from mood_calendar after its last row draw as gap cells', {gapDates, exp});
    const rh = await page.locator('[data-ribbon] .t2r-row').first().evaluate(e=>e.getBoundingClientRect().height);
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
    check(/in this state/.test(lh) && /studies to/.test(lh) && /all states/.test(lh), 'Lane list prints "in this state" with its window and a one-click "all states"', lh);
    // null is not zero
    const nulls = (ds.lanes||[]).filter(l => l.tonight_count == null).map(l => l.id);
    const nr = await page.locator('[data-el=T2-LANES] [data-lane]').evaluateAll(els => els.map(e => ({id:e.dataset.lane, nr:!!e.querySelector('[data-el=T2-NOTREAD]'), em:e.querySelector('.t2-tn em')?.textContent ?? null})));
    check(nr.filter(x=>nulls.includes(x.id)).every(x=>x.nr && x.em===null) && nr.filter(x=>!nulls.includes(x.id)).every(x=>!x.nr), 'A null names-tonight count reads "not read tonight", never 0', {nulls, nr});
    await page.locator('[data-el=T2-SCOPE]').click();
    const allRows = await page.locator('[data-el=T2-LANES] [data-lane] .t2-mood3').count();
    check(await page.locator('[data-el=T2-LANES]').getAttribute('data-scope')==='all' && allRows === (ds.lanes||[]).length, 'All states: every lane shows sunny / bumpy / stormy side by side', allRows);
    await page.locator('[data-el=T2-SCOPE]').click();
    // block 3
    const ur = await page.locator('[data-el=T2-UNUSUAL] .t2-rrow').count();
    check(ur>0 && ur<=6, 'Unusual: ranked rows (1-6)', ur);
    const uh = await page.locator('[data-el=T2-UNUSUAL] [data-rank-header]').innerText();
    check(/ranked by/.test(uh) && /all states/.test(uh), 'Unusual list states its rank basis and its scope', uh);
    const pres = await page.evaluate(async b => (await fetch(b + '/data/presence.json')).json(), BASE);
    const sg = await page.locator('[data-el=T2-UNUSUAL] .t2-rrow').evaluateAll(els => els.map(e => ({sym:e.querySelector('.t2-sym').textContent, n:Number(e.dataset.signs), on:e.querySelectorAll('.t2-signs i.is-on').length, cells:e.querySelectorAll('.t2-signs i').length, score:e.querySelector('.t2-rv').textContent})));
    check(sg.every(r => r.cells===10 && r.on===r.n && String(Math.round((pres.rows.find(x=>x.s===r.sym)?.score??-1)*100))===r.score), 'Block 3: ten sign cells per row, filled = signs on; end number = score of 100', sg);
    const ndExp = ['dvz','tz'].filter(k => pres.rows.every(r => (r.parts||{})[k]==null && r[k==='dvz'?'deliv_z_20d':'ticket_z_20d']==null));
    const ndCells = await page.locator('[data-el=T2-UNUSUAL] .t2-rrow').first().locator('.t2-signs i.is-nd').evaluateAll(els => els.map(e => e.dataset.sign));
    const ndLine = await page.locator('[data-el=T2-NODATA]').count();
    check(JSON.stringify(ndCells)===JSON.stringify(ndExp) && ndLine === (ndExp.length ? 1 : 0), 'Signs with no data tonight are hatched and named once', {ndExp, ndCells, ndLine});
    // block 4
    check((await page.locator('[data-el=T2-ACTION]').innerText()).length > 10, 'Action line present');
    const pc = await page.evaluate(async b => (await fetch(b + '/data/positions_copilot.json')).json(), BASE);
    const tc = (pc.guardrails||{}).trade_caps||{};
    const sq = await page.locator('[data-el=T2-CAPM] .t2-capsq').count();
    check(sq === tc.today?.cap, 'Order meter: one square per daily-cap entry', {sq, cap: tc.today?.cap});
    check(/order|entries/i.test(await page.locator('[data-el=T2-ORDERS]').innerText()), 'Block 4 verdict word', await page.locator('[data-el=T2-ORDERS]').innerText());
    { // 11 Nov: with nothing pinned the block shows the DESK watch list (conviction.json focus), not a second ranking
      const fs = require('fs'), path = require('path'); let cv = null; try { cv = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'conviction.json'), 'utf8')); } catch { cv = null; }
      await page.waitForSelector('[data-el=T2-WATCH]', { timeout: 15000 }).catch(() => null);
      const got = await page.$$eval('[data-el=T2-WATCH] [data-sym]', (els) => els.map((e) => `${e.getAttribute('data-sym')} ${e.getAttribute('data-score')}`));
      const exp = (cv?.focus ?? []).slice(0, 3).map((r) => `${r.s} ${r.score}`);
      check(got.length >= 1 && JSON.stringify(got) === JSON.stringify(exp), 'Empty my-list is a designed face: the watch list top three as ring cards = conviction.json focus', { got, exp });
    }
    const dstrip = await page.locator('[data-el=T2-DONE] .t2-dstrip i').evaluateAll(els => els.map(e => e.dataset.date));
    check(dstrip.length===20 && dstrip[19]===ds.session, 'Finished-evenings strip: 20 sessions ending at tonight\'s session (special sessions included)', dstrip.slice(-3));
    // drawers
    const sums = await page.locator('[data-el=T2-DRAWERS] summary').allInnerTexts();
    check(JSON.stringify(sums)===JSON.stringify(['Why this state','Engine tonight','All values']), 'Three drawers, closed', sums);
    check(await page.locator('[data-el=T2-COACH] .t2-crow').count()===4, 'Four coach lanes on the face (block 1)');
    check(await page.locator('[data-el=T2-BACKDROP] [data-layer]').count()===6, 'Backdrop L0-L5 as six marks in the band');
    for (const t of ['Why this state','Engine tonight','All values']) await page.locator('[data-el=T2-DRAWERS] summary', {hasText:t}).click();
    await page.waitForTimeout(400);
    const why = await page.locator('[data-el=T2-WHY]').innerText(), eng = await page.locator('[data-el=T2-ENGINE]').innerText(), vals = await page.locator('[data-el=T2-VALUES]').innerText();
    check(why.includes('Forward paper'), 'Why this state keeps the forward-paper line');
    check(!/[{}]/.test(why + eng + vals), 'Drawers print no raw JSON', null);
    check(!/choppy|CHOPPY/.test(why + vals), 'Drawers use one mood word set (bumpy, not choppy)');
    check(!/\b(PROVEN|PROMISING|UNTESTED|CONTRADICTED|PROMISING-IN-STATE)\b/.test(why + eng + vals), 'No evidence stamps in drawer text (hover only)');
    check((eng.match(/setup-stock fires/g)||[]).length===4, 'Engine tonight keeps the four teacher counts');
    const dk = await page.evaluate(() => { const d = document.querySelector('[data-el=T2-DRAWERS]'); const black = [...d.querySelectorAll('*')].filter(e => { const c = getComputedStyle(e).backgroundColor; const r = e.getBoundingClientRect(); return /rgb\(([0-3]?\d), ?([0-3]?\d), ?([0-3]?\d)\)/.test(c) && r.width > 100 && r.height > 14; }).length; const small = [...d.querySelectorAll('*')].filter(e => e.childNodes.length && [...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 12).length; return {black, small}; });
    check(dk.black===0 && dk.small===0, 'Open drawers: no black bars, no type under 12 px', dk);
    if (ROUND) { const f = shot(`v2_r${ROUND}_drawers_1600.png`); if (f) await page.screenshot({path:f, fullPage:true}); }
    for (const t of ['Why this state','Engine tonight','All values']) await page.locator('[data-el=T2-DRAWERS] summary', {hasText:t}).click();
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
    if (out !== shots) await page.screenshot({path:path.join(out,'v2_step_keys_1600.png')});
    // 390
    await page.setViewportSize({width:390,height:1000}); await page.waitForTimeout(600);
    const c390 = await page.locator('[data-ribbon] [data-kind]').count();
    check(c390===40, 'Ribbon: 40 sessions at 390', c390);
    const w390 = await page.evaluate(() => { const m = document.querySelector('main.t2'); return {main:m.scrollWidth, client:m.clientWidth, doc:document.documentElement.scrollWidth}; });
    check(w390.main <= w390.client + 1, 'TONIGHT body has no horizontal overflow at 390 (shared masthead excluded)', w390);
    const clip = await page.evaluate(() => { const m = document.querySelector('main.t2').getBoundingClientRect(); return [...document.querySelectorAll('main.t2 svg text, main.t2 .t2-lk')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > m.right + 0.5 || r.left < m.left - 0.5); }).map(e => e.textContent); });
    check(clip.length===0, 'No clipped chart label or legend key at 390', clip);
    const glued = await page.evaluate(() => [...document.querySelectorAll("main.t2 .t2-lk")].filter(e => e.getClientRects().length > 1).map(e=>e.textContent));
    check(glued.length===0, "Legend keys stay glued to their words at 390", glued);
    const dot = await page.locator('[data-el=T2-PAPER] .t2-dot').first().evaluate(e => e.getBoundingClientRect().width);
    check(dot >= 7, 'Paper dots at least 7 px at 390', dot);
    await ctx.close();
    // pinned: block 4 populated (pins set through localStorage, the app's own key), done strip marks a special session
    const c3 = await browser.newContext({viewport:{width:1600,height:1000}}); const p3 = await c3.newPage();
    await p3.addInitScript(() => { try { localStorage.setItem('satmaps.mylist', JSON.stringify(['FINCABLES','GULPOLY','IRCTC'])); } catch {} });
    await p3.goto(`${BASE}/?desk=classic#tonight`); await p3.locator('[data-el=T2-PIN]').first().waitFor({timeout:20000}); await p3.waitForTimeout(1200);
    const pr = await p3.locator('[data-el=T2-PIN]').evaluateAll(els => els.map(e => ({sym:e.querySelector('.t2-sym').textContent, stopX:Number(e.querySelector('svg.t2-pr rect')?.getAttribute('x') ?? NaN), risk:e.querySelector('[data-risk]')?.textContent ?? null})));
    check(pr.length===3 && new Set(pr.map(r=>r.stopX)).size===3, 'Pinned rulers are data-scaled: each name places its stop by its own risk', pr);
    if (ROUND) { const f = shot(`v2_r${ROUND}_pinned_1600.png`); if (f) await p3.screenshot({path:f}); }
    await p3.locator('.t2-donebtn').click(); await p3.waitForTimeout(200);
    const lastOn = await p3.locator('[data-el=T2-DONE] .t2-dstrip i').last().evaluate(e => e.classList.contains('is-on'));
    check(lastOn, 'Mark done fills tonight\'s dot, even on a weekend special session', ds.session);
    // block 4 "open HOLDINGS" lands on HOLDINGS v2; the v1 routine opens from LAB > Retired
    await p3.locator('[data-el=T2-B4] .t2-open').click();
    await p3.locator('[data-screen=holdings-v2]').waitFor({timeout:20000}).catch(()=>{});
    check(await p3.locator('[data-screen=holdings-v2]').count()===1, 'Block 4 "open HOLDINGS" lands on the HOLDINGS v2 screen', p3.url());
    await p3.goto(`${BASE}/#lab`); await p3.locator('[data-el=LB2-RETIRED]').waitFor({timeout:20000});
    await p3.locator('[data-el=LB2-RETIRED] > summary').click();
    await p3.locator('summary', {hasText:'Retired TONIGHT v1 routine'}).click();
    await p3.locator('.tn-panel').first().waitFor({timeout:20000}).catch(()=>{});
    check(await p3.locator('.tn-panel').count() >= 1, 'The v1 routine opens from LAB > Retired');
    await c3.close();
    check(errors.length===0, 'No runtime page errors', errors);
  } catch(e) { checks.push({pass:false, error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} }
  fs.writeFileSync(path.join(out,'v2_interaction_checks.json'), JSON.stringify(checks,null,2));
  for (const c of checks) console.log(`${c.pass?'PASS':'FAIL'}  ${c.message ?? c.error}${c.pass?'':'  '+JSON.stringify(c.details ?? '').slice(0,300)}`);
  console.log(`${checks.filter(c=>c.pass).length} of ${checks.length} PASS`);
  process.exit(checks.every(c=>c.pass)?0:1);
})();
