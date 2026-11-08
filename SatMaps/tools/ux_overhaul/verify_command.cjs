// COMMAND v2 verifier (overhaul v2, 8 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_COMMAND_2026-11.md section 7.
// Usage: UX_CDP=http://127.0.0.1:9241 UX_BASE=http://127.0.0.1:5241 node tools/ux_overhaul/verify_command.cjs
// Read-only against the app; writes design/screens/overhaul/command/v2_interaction_checks.json (v1 interaction_checks.json untouched).
const {verifyCoherence} = require('./coherence_verify.cjs');
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/command');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5197';
const checks = [];
const check = (ok, message, details) => { checks.push({pass:!!ok, message, details}); };

// words on the face: visible text in main.c2 outside hovers, svg, chart labels and closed drawers (same counter as TONIGHT v2)
function faceWords() {
  const main = document.querySelector('main.c2'); if (!main) return {words:-1};
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip]')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter(x => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  return {words:n, parts};
}
function visuals() {
  return [...document.querySelectorAll('section.c2-block')].map(b => ({block:b.dataset.el, svg:b.querySelectorAll('svg').length, bars:b.querySelectorAll('.c2-sbar,.c2-move,.c2-card,.c2-istack,.c2-fp').length}));
}

(async () => {
  const browser = await chromium.connectOverCDP(process.env.UX_CDP || 'http://127.0.0.1:9241');
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000} });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto(`${BASE}/#command`);
    await page.locator('[data-el=C2-RANK] .c2-row').first().waitFor({timeout:30000});
    await page.locator('[data-el=C2-READY] svg').waitFor({timeout:30000});
    await page.waitForTimeout(2000);
    await verifyCoherence(page, 'command', (ok,m,d)=>check(ok,'coherence: '+m,d));
    const J = async f => page.evaluate(async ([b,f]) => (await fetch(b + '/data/' + f)).json(), [BASE, f]);
    const [ds, P, S, SB] = await Promise.all([J('decision_strip.json'), J('presence.json'), J('setups.json'), J('snipe_ledger_summary.json')]);
    const mood = {CHOPPY:'bumpy', CHOP:'bumpy', EXPANDING:'sunny', FLUSH:'stormy'}[ds.state.effective_state];
    // band
    check(await page.locator('[data-el=C2-BAND]').count()===1, 'Band mounted once under the masthead');
    const hs = await page.locator('[data-el=C2-HEAD-SMALL]').innerText(), hl = await page.locator('[data-el=C2-HEAD-LARGE]').innerText();
    check(/small and mid caps/.test(hs) && hs.includes(mood) && /large caps/.test(hl), 'Two-tier headline: effective mood first, large caps second', {hs, hl, mood});
    const cells = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(cells === 120, 'Ribbon: 120 sessions at 1600', cells);
    check(await page.locator('[data-ribbon] .sr-cell').last().evaluate(e=>e.classList.contains('is-today')), 'Ribbon: last cell is today (outlined)');
    // hero + watch rule
    const top = P.rows.filter(r => r.tier==='PRESENT' || r.tier==='IGNITED');
    const ready = new Set(S.readyAll || []), scored = top.filter(r => typeof S.stocks?.[r.s]?.graded?.score_0_100 === 'number').length, onReady = top.filter(r => ready.has(r.s)).length;
    const hero = await page.locator('[data-el=C2-HERO]').innerText();
    check(hero.startsWith(`${top.length} names had big buyers today`) && hero.includes(`${scored} ${scored===1?'has':'have'} a report card`) && (onReady===0 ? /none is on the ready list/.test(hero) : hero.includes(`${onReady} `)), 'Hero sentence = presence count, report-card count, ready-list count', {hero, n:top.length, scored, onReady});
    check(hero.split(/\s+/).length <= 18, 'Hero sentence <= 18 words', hero.split(/\s+/).length);
    const watch = await page.locator('[data-el=C2-WATCH]').innerText();
    check(/never an entry on their own/.test(watch) && watch.includes(`${mood} markets`), 'Watch rule said once, verdict word carries the mood', watch);
    check((await page.locator('main.c2').innerText()).match(/never an entry on their own/g)?.length === 1, 'The watch-only rule appears exactly once on the face');
    // block 1
    const rows = await page.locator('[data-el=C2-RANK] .c2-row').evaluateAll(els => els.map(e => ({sym:e.dataset.sym, rank:+e.dataset.rank, strips:e.querySelectorAll('.c2-fp svg').length, dots:e.querySelectorAll('.c2-fp .c2-dot,.c2-fp .c2-nodot').length, bands:e.querySelectorAll('.c2-fp rect.c2-band').length, score:!!e.querySelector('.c2-sbar i'), move:!!e.querySelector('.c2-move'), card:!!e.querySelector('.c2-card')})));
    const expectOrder = top.sort((a,b)=>(a.rank??1e9)-(b.rank??1e9) || b.score-a.score).map(r=>r.s).slice(0, rows.length);
    check(rows.length >= 8 && JSON.stringify(rows.map(r=>r.sym))===JSON.stringify(expectOrder), 'Ranked rows in big-buyer score order (presence rank)', {got:rows.map(r=>r.sym), expectOrder});
    check(rows.every((r,i)=>r.rank===i+1 && r.strips===3 && r.dots===3 && r.bands===3 && r.score && r.move && r.card), 'Every row: score bar, three footprint strips each with band + dot, move bar, report-card track', rows.slice(0,3));
    const rh = await page.locator('[data-el=C2-RANK] [data-rank-header]').innerText();
    check(/ranked by/.test(rh) && /(in this state|all states \(no per-mood data yet\))/.test(rh), 'Ranked list states rank basis and state window', rh);
    const cardDots = await page.locator('[data-el=C2-RANK] .c2-cdot').count();
    const shownScored = expectOrder.filter(s => typeof S.stocks?.[s]?.graded?.score_0_100 === 'number').length;
    check(cardDots === shownScored, 'Report-card dot drawn exactly for shown names with a graded score', {cardDots, shownScored});
    // block 2
    const rd = await page.locator('[data-el=C2-READY]').evaluate(e => ({scored:+e.dataset.scored, big:+e.dataset.big, grey:e.querySelectorAll('circle.c2-sw').length, ink:e.querySelectorAll('circle.c2-big').length}));
    const allScored = Object.values(S.stocks||{}).filter(v => typeof v?.graded?.score_0_100 === 'number').length;
    check(rd.scored === allScored && rd.grey + rd.ink === allScored && rd.ink === scored, 'Ready strip: one dot per graded stock, ink = big-buyer names with a score', {rd, allScored, scored});
    check((await page.locator('[data-el=C2-READY-LINE]').innerText()).includes(`${onReady} of ${top.length}`), 'Ready-list count line');
    // block 3
    const ind = await page.locator('[data-el=C2-IND] .c2-irow').evaluateAll(els => els.map(e => ({ind:e.dataset.ind, segs:e.querySelectorAll('.c2-iseg').length})));
    check(ind.length >= 1 && ind.every(r => r.segs >= 2), 'Industry stacked bars: at least one, two or more segments each', ind);
    // block 4
    const dv = await page.locator('[data-el=C2-DIP] .c2-verdict').innerText();
    check(dv.includes(`${mood} markets`), 'Dipped verdict carries the mood', dv);
    const dh = await page.locator('[data-el=C2-DIP] [data-rank-header]').innerText();
    const n40 = SB.byMood?.[mood]?.last40?.n;
    check(dh.includes(`in this state · last ${n40} trades`), 'Dipped list prints "in this state · last N trades"', {dh, n40});
    const drows = await page.locator('[data-el=C2-DIP] .c2-drow').evaluateAll(els => els.map(e => ({spark:e.querySelectorAll('.c2-spark svg').length, ruler:e.querySelectorAll('.c2-ruler svg').length})));
    check(drows.length >= 1 && drows.length <= 3 && drows.every(d => d.spark >= 1 && d.ruler >= 1), 'Dipped: up to 3 rows, each with spark and plan ruler', drows);
    // explainer + drawers
    const ex = await page.locator('[data-el=C2-EXPLAIN]').evaluate(e => ({lines: Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight || '16')), text:e.innerText}));
    check(ex.text.split(' · ').length === 3 && ex.lines <= 1, 'Explainer: one line, three terms', ex);
    const sums = await page.locator('[data-el=C2-DRAWERS] summary').allInnerTexts();
    check(sums.length===8 && /^All big-buyer names$/.test(sums[0]) && /^Wheel view$/.test(sums[1]) && /^Strong stocks that dipped/.test(sums[2]) && /^Other setups forming/.test(sums[3]) && sums[4]==='Groups moving together' && sums[5]==='Four specialist coaches' && sums[6]==='Market today' && sums[7]==='Read all values', 'Eight drawers in brief order', sums);
    check(await page.locator('[data-el=C2-DRAWERS] details[open]').count()===0, 'All drawers closed on load');
    const dset = [['C2-D-DIP','.cm-snipes .cm-tr', 'v1 dip table rows'], ['C2-D-WHEEL','[data-el=C-PH-WHEEL-VIEW] svg', 'wheel svg'], ['C2-D-ALL','.cm-bar-row', 'all big-buyer bars'], ['C2-D-OTHER','.os-r', 'other setups rows'], ['C2-D-GROUPS','.cm-gr', 'group rows'], ['C2-D-MARKET','[data-hook=C-BAND],.cm-top', 'v1 market band'], ['C2-D-VALUES','p', 'values']];
    for (const [el, sel, what] of dset) {
      await page.locator(`[data-el=${el}] > summary`).click();
      await page.locator(`[data-el=${el}] ${sel}`).first().waitFor({timeout:20000}).catch(()=>{});
      const n = await page.locator(`[data-el=${el}] ${sel}`).count();
      check(n > 0, `Drawer ${el} mounts the ${what}`, n);
      await page.locator(`[data-el=${el}] > summary`).click();
    }
    // grammar kill list
    const kill = await page.evaluate(() => {
      const main = document.querySelector('main.c2');
      const vis = e => { const o = e.closest('details:not([open])'); return !o; };
      const black = [...main.querySelectorAll('*')].filter(e => vis(e) && !e.classList.contains('c2-iseg') && !e.closest('.c2-iseg')).filter(e => { const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return /rgb\((1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9])\)/.test(cs.backgroundColor) && r.width > 200 && r.height > 18; }).length;
      return {black, pills: [...main.querySelectorAll('.word-pill,.cm-chip,.cm-verdict')].filter(vis).length, tables: [...main.querySelectorAll('table,[role=table]')].filter(vis).length};
    });
    check(kill.black===0 && kill.pills===0 && kill.tables===0, 'No black section bars, no pills/chips, no tables on the face', kill);
    const blue = await page.evaluate(() => [...document.querySelectorAll('main.c2 *')].filter(e => { const c = getComputedStyle(e); return [c.color, c.backgroundColor].some(v => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(v)) && !e.closest('[data-act="1"]'); }).length);
    check(blue===0, 'Blue only inside [data-act="1"]', blue);
    const fw = await page.evaluate(faceWords); check(fw.words>0 && fw.words<=180, 'Face words <= 180 (chart labels, svg, hovers, closed drawers excluded)', fw);
    const vis = await page.evaluate(visuals); check(vis.length===4 && vis.every(v=>v.svg+v.bars>0), 'Every block carries a visual', vis);
    const fit = await page.evaluate(() => ({h:document.documentElement.scrollHeight}));
    check(fit.h<=1000, 'Fits one 1600x1000 viewport', fit);
    // interaction
    await page.locator('[data-el=C2-RANK] .t2-sym').first().click();
    await page.getByRole('dialog').waitFor({timeout:15000}).catch(()=>{});
    check(await page.getByRole('dialog').isVisible(), 'A big-buyer name opens the stock drawer');
    await page.keyboard.press('Escape'); await page.waitForTimeout(300);
    check(await page.getByRole('dialog').count()===0, 'Esc closes the stock drawer');
    // 390
    await page.setViewportSize({width:390,height:1000}); await page.waitForTimeout(800);
    const c390 = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(c390===40, 'Ribbon: 40 sessions at 390', c390);
    const w390 = await page.evaluate(() => { const m = document.querySelector('main.c2'); return {main:m.scrollWidth, client:m.clientWidth}; });
    check(w390.main <= w390.client + 1, 'COMMAND body has no horizontal overflow at 390 (shared masthead excluded)', w390);
    await ctx.close();
    // LAB › Retired keeps the v1 face
    const c2 = await browser.newContext({viewport:{width:1600,height:1000}}); const p2 = await c2.newPage();
    await p2.goto(`${BASE}/#lab`, {waitUntil:'domcontentloaded', timeout:90000}); const ret = p2.locator('summary', {hasText:'Retired COMMAND drawings'});
    await ret.waitFor({timeout:60000}); await ret.click(); await p2.locator('[data-el=C-PH-WHEEL]').first().waitFor({timeout:30000}).catch(()=>{});
    check(await p2.locator('[data-el=C-PH-WHEEL]').count() >= 1, 'LAB › Retired mounts the v1 big-buyer header and bars');
    await c2.close();
    check(errors.length===0, 'No runtime page errors', errors);
  } catch(e) { checks.push({pass:false, error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} }
  fs.writeFileSync(path.join(out,'v2_interaction_checks.json'), JSON.stringify(checks,null,2));
  for (const c of checks) console.log(`${c.pass?'PASS':'FAIL'}  ${c.message ?? c.error}${c.pass?'':'  '+JSON.stringify(c.details ?? '').slice(0,400)}`);
  console.log(`${checks.filter(c=>c.pass).length} of ${checks.length} PASS`);
  process.exit(checks.every(c=>c.pass)?0:1);
})();
