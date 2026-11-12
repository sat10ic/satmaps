// EP v2 verifier (overhaul v2, 9 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_EP_2026-11.md section 7.
// Usage: UX_BASE=http://127.0.0.1:5202 [UX_OUT=<dir>] [UX_CDP=http://127.0.0.1:9223] node tools/ux_overhaul/verify_ep.cjs
// The classic look is pinned with ?desk=classic (the clean look is checked by verify_ep_clean.cjs).
// Read-only against the app; writes design/screens/overhaul/ep/v2_interaction_checks.json.
const {verifyCoherence} = require('./coherence_verify.cjs');
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = process.env.UX_OUT || path.join(root, 'design/screens/overhaul/ep');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5197';
const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const checks = [];
const check = (ok, message, details) => { checks.push({pass:!!ok, message, details}); };

// words on the face: visible text in main.e2 outside hovers, svg, chart labels and closed drawers
function faceWords() {
  const main = document.querySelector('main.e2'); if (!main) return {words:-1};
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip],option')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const r = el.getBoundingClientRect(); if (r.bottom < 0 || r.top > window.innerHeight) continue;
    const box = el.closest('.e2-blist,.e2-llist'); if (box) { const b = box.getBoundingClientRect(); if (r.top > b.bottom || r.bottom < b.top) continue; }
    const w = s.split(/\s+/).filter(x => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  // selected option text of each select counts once
  for (const s of main.querySelectorAll('select')) { const o = s.options[s.selectedIndex]; if (o) { const w = o.text.split(/\s+/).filter(x=>/[A-Za-z]/.test(x)).length; n += w; parts.push(o.text); } }
  return {words:n, parts};
}
function visuals() {
  return [...document.querySelectorAll('section.e2-block')].map(b => ({block:b.dataset.el, svg:b.querySelectorAll('svg').length}));
}

(async () => {
  const browser = process.env.UX_CDP ? await chromium.connectOverCDP(process.env.UX_CDP) : await chromium.launch({ executablePath: EXE, headless: true });
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000}, deviceScaleFactor:1 });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto(`${BASE}/?desk=classic#ep`);
    await page.locator('[data-el=E2-WAFFLE]').waitFor({timeout:20000});
    await page.locator('[data-ribbon]').first().waitFor({timeout:20000});
    await page.waitForTimeout(1200);
    const ep = await page.evaluate(async b => (await fetch(b + '/data/ep.json')).json(), BASE);
    const ds = await page.evaluate(async b => (await fetch(b + '/data/decision_strip.json')).json(), BASE);
    await verifyCoherence(page, 'ep', (ok,m,d)=>check(ok,'coherence: '+m,d));
    // band
    check(await page.locator('[data-el=E2-BAND]').count()===1, 'Band mounted once under the masthead');
    const hs = await page.locator('[data-el=E2-HEAD-SMALL]').innerText(), hl = await page.locator('[data-el=E2-HEAD-LARGE]').innerText();
    const MOOD = {CHOPPY:'bumpy', EXPANDING:'sunny', FLUSH:'stormy'};
    const eff = MOOD[ds.state.effective_state], large = MOOD[ds.state.router];
    check(/small and mid caps/.test(hs) && hs.includes(eff) && /large caps/.test(hl) && hl.includes(large), 'Two-tier headline = effective_state (small/mid) then router (large caps)', {hs, hl, eff, large});
    const cells = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(cells === 120, 'Ribbon: 120 sessions at 1600', cells);
    check(await page.locator('[data-ribbon] .sr-cell').last().evaluate(e=>e.classList.contains('is-today')), 'Ribbon: last cell is today (outlined)');
    const rh = await page.locator('[data-ribbon] .sr-row').first().evaluate(e=>e.getBoundingClientRect().height);
    check(rh >= 38 && rh <= 42, 'Ribbon band is 40 px', rh);
    // blocks
    const order = await page.locator('section.e2-block').evaluateAll(els => els.map(e => [e.dataset.el, e.querySelector('h2')?.innerText ?? '']));
    check(JSON.stringify(order.map(o=>o[0]))===JSON.stringify(['E2-B1','E2-B2','E2-B3','E2-B4','E2-B5']) && order.every(o=>o[1].trim().endsWith('?')), 'Five blocks in order, each a question', order);
    // block 1: waffle = payload
    const rs = ep.counts.recentStates;
    const wf = await page.evaluate(() => { const w = document.querySelector('[data-el=E2-WAFFLE]'); return { dots: w.querySelectorAll('g.e2-hit').length, ring: w.querySelectorAll('g.e2-hit[data-ring="1"]').length, groups: [...w.querySelectorAll('[data-group]')].map(g=>[g.dataset.group, +g.dataset.count]) }; });
    check(wf.dots === ep.recent.length, 'Waffle: one dot per recent jump', {dots:wf.dots, recent:ep.recent.length});
    check(JSON.stringify(wf.groups) === JSON.stringify([['Holding',rs.Holding],['Pulled back',rs['Pulled back']],['Broken',rs.Broken]]), 'Waffle groups = counts.recentStates', wf.groups);
    check(wf.ring === ep.counts.actionable, 'Waffle rings = counts.actionable', {ring:wf.ring, actionable:ep.counts.actionable});
    const ans = await page.locator('[data-el=E2-ANSWER]').innerText();
    check(ans.startsWith(`${rs.Holding} of ${ep.recent.length} still hold`), 'Answer line = Holding of recent', ans);
    // verdict with the mood, evidence word only in hover
    const lane = (ds.lanes||[]).find(l=>l.id==='EP_8_12_GAP'); const bm = lane?.by_mood?.[eff];
    const expect = (bm?.n ?? 0) < 20 ? `Not enough proof yet in ${eff} markets` : /PROMISING-IN-STATE|^PROVEN|SUPPORTED/.test(bm.word) ? `Works in ${eff} markets` : /UNTESTED|UNDER_TEST/.test(bm.word) ? `Being tested in ${eff} markets` : null;
    const vw = await page.locator('[data-el=E2-VERDICT]').getAttribute('data-word');
    check(vw === expect, 'Verdict word carries the mood (moodVerdictWord of by_mood[effective])', {vw, expect, word:bm?.word, n:bm?.n});
    const vtext = await page.locator('[data-el=E2-VERDICT]').evaluate(e => { const c = e.cloneNode(true); c.querySelectorAll('.hover-card').forEach(x=>x.remove()); return c.textContent; });
    check(!/PROVEN|UNTESTED|PROMISING|CONTRADICTED/.test(vtext), 'No evidence word on the face (hover only)', vtext);
    const bl = lane?.by_mood?.[large];
    const vlt = await page.locator('[data-el=E2-VERDICT-LARGE]').evaluate(e => { const c = e.cloneNode(true); c.querySelectorAll('.hover-card').forEach(x=>x.remove()); return c.textContent; });
    check(/8–12%/.test(vlt) && vlt.includes(large) && ((bl?.n ?? 0) < 20 ? /not enough proof yet/i.test(vlt) : /being tested|works|not working/i.test(vlt)), 'Second verdict = same 8–12% lane, large-cap mood cell; "Not enough proof yet" when n < 20', {vlt, n:bl?.n, word:bl?.word});
    // block 2: small multiples
    const mp = await page.locator('[data-el=E2-MULT] svg.e2-mp').evaluateAll(els => els.map(e => ({k:e.dataset.panel, series:+e.dataset.series, pts:e.querySelectorAll('circle.e2-pt').length})));
    check(mp.length === 4 && mp.every(p => p.series <= 1), 'Small multiples: 4 panels, one mood line each in this state', mp);
    const scope = await page.locator('[data-el=E2-MULT-SCOPE]').evaluate(e => e.firstChild.textContent ?? e.innerText);
    check(/in this state/.test(scope), 'Study block prints "in this state"', scope);
    const thinOk = await page.locator('[data-el=E2-MULT] circle.e2-pt').evaluateAll(els => els.every(c => (+c.dataset.n >= 20) === !c.classList.contains('is-thin')));
    check(thinOk, 'Points with fewer than 20 jumps are hollow, others solid');
    await page.locator('[data-el=E2-ALLSTATES]').click(); await page.waitForTimeout(300);
    const mpAll = await page.locator('[data-el=E2-MULT] svg.e2-mp').evaluateAll(els => els.map(e => +e.dataset.series));
    const scopeAll = await page.locator('[data-el=E2-MULT-SCOPE]').innerText();
    check(mpAll.some(n=>n>1) && /all states/.test(scopeAll), 'One click "all states" draws every mood line', {mpAll, scopeAll: scopeAll.slice(0,80)});
    await page.locator('[data-el=E2-ALLSTATES]').click(); await page.waitForTimeout(200);
    // block 3: stop-distance dot plot, whole rows + "+N more"
    const buy = await page.locator('[data-el=E2-BUY] li.e2-brow').evaluateAll(els => els.map(e => ({adr:+e.dataset.riskAdr, drift:e.dataset.drift, dot:!!e.querySelector('svg.e2-rbar .e2-glyph'), stop:!!e.querySelector('svg.e2-rbar line.e2-stop'), bar:!!e.querySelector('svg.e2-rbar rect.e2-bar')})));
    const actn = ep.recent.filter(e=>e.actionable).sort((a,b)=>(a.riskAdr??9)-(b.riskAdr??9));
    check(buy.every((v,i)=> Math.abs(v.adr - actn[i].riskAdr) < 1e-9), 'Buy rows follow the riskAdr order of actionable names, closest first', buy.length);
    check(buy.every(v=>v.dot && v.stop && !v.bar), 'Stop distance drawn as a dot from one shared stop line (no heavy bars)');
    check(buy.every((v,i)=> v.drift !== '' && Number(v.drift) === actn[i].drift), 'Since-jump column = recent[].drift on every row (delayed rows included)');
    check(/ranked by/.test(await page.locator('[data-el=E2-BUY] [data-rank-header]').innerText()), 'Buy list states its rank basis');
    const moreB = await page.locator('[data-el=E2-BUY] [data-el=E2-MORE]').innerText().catch(()=>'');
    check(buy.length === ep.counts.actionable || moreB.includes(`+${ep.counts.actionable - buy.length} more`), 'Buy list: shown rows + "+N more" = counts.actionable', {shown:buy.length, moreB});
    const whole = await page.evaluate(() => [...document.querySelectorAll('.e2-blist,.e2-llist')].map(ol => { const cs = getComputedStyle(ol); const last = ol.lastElementChild?.getBoundingClientRect(); return {scroll: ol.scrollHeight > ol.clientHeight + 1 || /auto|scroll/.test(cs.overflowY), lastBottom: last ? last.bottom : 0}; }));
    check(whole.every(w => !w.scroll && w.lastBottom <= 1000), 'Lists end on a whole row inside the viewport, no inner scroll', whole);
    await page.locator('[data-el=E2-BUY] [data-el=E2-MORE]').click(); await page.waitForTimeout(300);
    check(await page.locator('[role=dialog] li.e2-brow').count() === ep.counts.actionable, '"+N more" opens the full buy list');
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    // block 4: list + filters (behind one filter control)
    const lrows = await page.locator('[data-el=E2-LIST] li.e2-lrow').count();
    const moreL = await page.locator('[data-el=E2-LIST] [data-el=E2-MORE]').innerText().catch(()=>'');
    check(moreL.includes(`+${ep.recent.length - lrows} more`), 'Jump list: shown rows + "+N more" = recent.length', {lrows, moreL});
    check(await page.locator('[data-el=E2-LIST] li.e2-lrow svg.e2-hb').count() === lrows, 'Every row carries a hold bar');
    check(await page.locator('[data-el=E2-LIST] select').count() === 0, 'Default face shows no dropdowns (one filter control)');
    const lh = await page.locator('[data-el=E2-LIST] [data-rank-header]').innerText();
    check(/sorted by/.test(lh) && /all states \(no per-mood data yet\)/.test(lh), 'List header: sort basis + "all states (no per-mood data yet)"', lh);
    await page.locator('[data-el=E2-FILTER]').click();
    await page.locator('[data-el=E2-LIST] select[aria-label="Hold state"]').selectOption('Holding'); await page.waitForTimeout(200);
    const hn = Math.min(rs.Holding, lrows) ;
    const hRows = await page.locator('[data-el=E2-LIST] li.e2-lrow').evaluateAll(els=>els.map(e=>e.dataset.state));
    check(hRows.length === hn && hRows.every(x=>x==='Holding'), 'State filter Holding shows only holders', hRows.length);
    await page.locator('[data-el=E2-LIST] select[aria-label="Hold state"]').selectOption('all');
    await page.locator('[data-el=E2-FILTER]').click();
    await page.locator('[data-group="Broken"] .e2-glabel').click(); await page.waitForTimeout(200);
    check((await page.locator('[data-el=E2-LIST] li.e2-lrow').evaluateAll(els=>els.map(e=>e.dataset.state))).every(x=>x==='Broken'), 'Waffle group label filters the list');
    await page.locator('[data-group="Broken"] .e2-glabel').click(); await page.waitForTimeout(200);
    await page.locator('[data-el=E2-LIST] [data-el=E2-MORE]').click(); await page.waitForTimeout(300);
    check(await page.locator('[role=dialog] li.e2-lrow').count() === ep.recent.length, '"+N more" opens the full jump list');
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    // block 5
    const d2 = ep.recent.filter(e=>e.age>=1&&e.age<=10);
    const dots = await page.locator('[data-el=E2-D2] g.e2-hit').evaluateAll(els=>els.map(e=>e.dataset.ft));
    check(dots.length === d2.length && dots.filter(x=>x==='1').length === d2.filter(e=>e.ft).length, 'Next-day strip = jumps aged 1-10, filled = ft', {dots:dots.length, yes:dots.filter(x=>x==='1').length});
    check(await page.locator('[data-el=E2-D2] .e2-ndbars rect').count() === 2, 'Next-day history: two bars');
    // drawers
    const sums = await page.locator('[data-el=E2-DRAWERS] summary').allInnerTexts();
    check(JSON.stringify(sums)===JSON.stringify(['Full study','Read all values']) && await page.locator('[data-el=E2-DRAWERS] details[open]').count()===0, 'Two drawers, closed', sums);
    await page.locator('[data-el=E2-DRAWERS] summary', {hasText:'Full study'}).click(); await page.waitForTimeout(300);
    const full = await page.locator('[data-el=E2-FULL]').innerText();
    const brk = `${Math.round(ep.study.all.brk20)} in 100 gave it all back within a month`;
    check(full.includes(brk) && await page.locator('[data-el=E2-FULL] select').count() >= 5 && await page.locator('[data-el=E2-FULL] table').count() >= 1, 'Full study keeps the computed share, the ladder selects and the legacy table', {brk});
    check(!/38 in 100/.test(full) || ep.study.all.brk20 === 38, 'No hard-coded "38 in 100"');
    await page.locator('[data-el=E2-DRAWERS] summary', {hasText:'Full study'}).click();
    // kill list on the face
    const kill = await page.evaluate(() => {
      const main = document.querySelector('main.e2');
      const vis = e => { if (e.closest('details:not([open])')) return false; const r = e.getBoundingClientRect(); return r.width>0 && r.height>0; };
      const black = [...main.querySelectorAll('*')].filter(e => vis(e) && /rgb\((1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9]), ?(1[0-9]|2[0-9]|[0-9])\)/.test(getComputedStyle(e).backgroundColor) && e.getBoundingClientRect().width > 200 && e.getBoundingClientRect().height > 18).length;
      return {black, stamps: [...main.querySelectorAll('.ep-st,.ohl-badge,.evb')].filter(vis).length, tables: [...main.querySelectorAll('table,[role=table]')].filter(vis).length, chips: [...main.querySelectorAll('.ep-chip,.sm-seg')].filter(vis).length};
    });
    check(kill.black===0 && kill.stamps===0 && kill.tables===0 && kill.chips===0, 'No black bars, stamps, chip rows or tables on the face', kill);
    const blue = await page.evaluate(() => [...document.querySelectorAll('main.e2 *')].filter(e => { const c = getComputedStyle(e); return [c.color, c.backgroundColor, c.fill, c.stroke].some(v => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(v)) && !e.closest('[data-act="1"]'); }).length);
    check(blue===0, 'Blue only inside [data-act="1"] (none on EP)', blue);
    const fw = await page.evaluate(faceWords); check(fw.words>0 && fw.words<=180, 'Face words <= 180 (svg, chart labels, hovers, closed drawers, rows scrolled out of view excluded)', fw);
    const vis = await page.evaluate(visuals); check(vis.every(v=>v.svg>0), 'Every block carries a visual', vis);
    const fit = await page.evaluate(() => ({h:document.documentElement.scrollHeight}));
    check(fit.h<=1000, 'Fits one 1600x1000 viewport', fit);
    // interaction: a name opens the EP panel
    await page.locator('[data-el=E2-BUY] .t2-sym').first().click(); await page.waitForTimeout(400);
    check(await page.getByRole('dialog').isVisible(), 'A name opens the EP stock panel');
    const strip = await page.locator('[role=dialog]').innerText();
    check(/heavy volume/i.test(strip), 'Panel keeps the five checks', strip.slice(0,80));
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    check(await page.getByRole('dialog').count()===0, 'Escape closes the panel');
    await page.locator('[data-el=E2-LEARN]').click(); await page.waitForTimeout(300);
    check(await page.getByRole('dialog', {name:'Learn: EPs'}).isVisible(), 'Learn opens the v1 Learn drawer');
    await page.keyboard.press('Escape');
    // 390
    await page.setViewportSize({width:390,height:1000}); await page.waitForTimeout(700);
    const c390 = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(c390===40, 'Ribbon: 40 sessions at 390', c390);
    const w390 = await page.evaluate(() => { const m = document.querySelector('main.e2'); return {main:m.scrollWidth, client:m.clientWidth}; });
    check(w390.main <= w390.client + 1, 'EP body has no horizontal overflow at 390 (shared masthead excluded)', w390);
    const cols = await page.locator('[data-el=E2-MULT] .e2-mgrid').evaluate(e => getComputedStyle(e).gridTemplateColumns.split(' ').length);
    check(cols === 2, 'Multiples re-flow to 2 x 2 at 390', cols);
    check(errors.length===0, 'No runtime page errors', errors);
  } catch(e) { checks.push({pass:false, error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} if (!process.env.UX_CDP) await browser.close(); }
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out,'v2_interaction_checks.json'), JSON.stringify(checks,null,2));
  for (const c of checks) console.log(`${c.pass?'PASS':'FAIL'}  ${c.message ?? c.error}${c.pass?'':'  '+JSON.stringify(c.details ?? '').slice(0,300)}`);
  console.log(`${checks.filter(c=>c.pass).length} of ${checks.length} PASS`);
  process.exit(checks.every(c=>c.pass)?0:1);
})();
