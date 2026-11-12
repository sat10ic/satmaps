// SETUPS v2 verifier (overhaul v2, 9 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_SETUPS_2026-11.md section 7.
// Usage: UX_BASE=http://127.0.0.1:5204 node tools/ux_overhaul/verify_setups.cjs   (UX_CDP=<url> to reuse a running browser)
// Read-only against the app; writes design/screens/overhaul/setups/v2_interaction_checks.json (v1 interaction_checks.json untouched).
const {verifyCoherence} = require('./coherence_verify.cjs');
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/setups');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5197';
const checks = [];
const check = (ok, message, details) => { checks.push({pass:!!ok, message, details}); };
const MOOD = {CHOPPY:'bumpy', CHOP:'bumpy', EXPANDING:'sunny', FLUSH:'stormy'};
// Coach -> teachers.json teacher id and setup types (copied from web/src/lib/plain.ts COACHES; setupsFace.test.tsx pins the source).
const COACH = {
  MANAS:{teacher:'MANAS', types:['MA_PULLBACK','HVC_RECLAIM','SQUEEZE','HTF','BASE_ON_BASE','D2_CONTINUATION']},
  UMANG:{teacher:'UMANG', types:['EP_EVENT','EP_DELAYED','EP_AHEAD','UNVERIFIED','REACTOR_SURGE']},
  SAKATA:{teacher:'SAKATA_DALTON', types:['UNDERCUT_RALLY','MA_RECLAIM','THREE_BAR_RESET']},
  CHHIRAG:{teacher:'CHHIRAG', types:['IPO_BREAKOUT','IPO_SETUP','AVWAP_PP','FLAT_BASE_CHEAT','ACCUM_IN_BASE']},
};
const fmtIn = (v) => Number(v).toLocaleString('en-IN', {maximumFractionDigits: 2});

function faceWords() {
  const main = document.querySelector('main.su2'); if (!main) return {words:-1};
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip],.sm-footer')) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter(x => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  return {words:n, parts};
}

(async () => {
  const browser = process.env.UX_CDP ? await chromium.connectOverCDP(process.env.UX_CDP) : await chromium.launch({executablePath:'C:/x', headless:true});
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000} });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto(`${BASE}/?desk=classic#setups`);
    await page.locator('[data-el=S2-DESK] [data-rank]').first().waitFor({timeout:20000});
    await page.waitForTimeout(1500);
    const D = await page.evaluate(async b => (await fetch(b + '/data/setups.json')).json(), BASE);
    const ds = await page.evaluate(async b => (await fetch(b + '/data/decision_strip.json')).json(), BASE);
    const T = await page.evaluate(async b => (await fetch(b + '/data/teachers.json')).json(), BASE);
    const mood = MOOD[ds.state.effective_state ?? ds.state.small_mid_state];
    await verifyCoherence(page, 'setups', (ok,m,d)=>check(ok,'coherence: '+m,d));
    // band
    check(await page.locator('[data-el=S2-BAND]').count()===1, 'Band mounted once under the masthead');
    const hs = await page.locator('[data-el=S2-HEAD-SMALL]').innerText(), hl = await page.locator('[data-el=S2-HEAD-LARGE]').innerText();
    check(/small and mid caps/.test(hs) && hs.includes(mood) && /large caps/.test(hl), 'Two-tier headline, small/mid mood = decision_strip effective_state', {hs, hl, mood});
    const cells = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(cells === 120, 'Ribbon: 120 sessions at 1600', cells);
    check(await page.locator('[data-ribbon] .sr-cell').last().evaluate(e=>e.classList.contains('is-today')), 'Ribbon: last cell is today');
    const rh = await page.locator('[data-ribbon] .sr-row').first().evaluate(e=>e.getBoundingClientRect().height);
    check(rh >= 38 && rh <= 42, 'Ribbon band is 40 px', rh);
    check((await page.locator('[data-el=S2-BACKDROP]').innerText()).startsWith('World:'), 'Backdrop line (L0-L4) on the face');
    // hero
    const ready = D.gateBottleneck?.tiers?.STRICT_READY ?? 0, deskN = (D.deskBoard||[]).length;
    const hero = await page.locator('[data-el=S2-HERO]').innerText();
    { // 10 Nov: with the edge book present the hero reads "<ready> setups ready; <k> of <desk> desk names have an edge here." (k from edge_book.json desk_check)
      const fs = require('fs'), path = require('path'); let eb = null; try { eb = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'edge_book.json'), 'utf8')); } catch { eb = null; }
      const exp = eb?.desk_check ? `${ready} ready; ${eb.desk_check.with_edge_here} of ${eb.desk_check.total} have an edge. Use watch list.` : null;
      check(exp ? hero === exp && eb.desk_check.total === deskN : hero.startsWith(`${ready} setups are ready tonight; ${deskN} are on the desk.`), 'Hero numbers = tiers.STRICT_READY, deskBoard length and edge_book desk_check', { hero, exp });
      const marks = await page.$$eval('[data-el=S2-EDGE]', (els) => els.map((e) => e.getAttribute('data-word')));
      check(!eb?.desk_check || (marks.length === eb.desk_check.rows.length && marks.filter((w) => w === 'edge here').length === eb.desk_check.with_edge_here), 'Every desk row carries its edge mark = edge_book desk_check', marks);
    }
    // blocks
    const order = await page.locator('section.su2-block').evaluateAll(els => els.map(e => [e.dataset.el, e.querySelector('h2')?.innerText ?? '']));
    check(JSON.stringify(order.map(o=>o[0]))===JSON.stringify(['S2-B1','S2-B2','S2-B3','S2-B4']) && order.every(o=>o[1].trim().endsWith('?')), 'Four blocks in order, each a question', order);
    // block 1 funnel
    const fs5 = await page.locator('[data-el=S2-FUNNEL] [data-step]').evaluateAll(els=>els.map(e=>Number(e.dataset.n)));
    const want = [D.totals.names, D.gateBottleneck?.cohorts, D.totals.ready, ready, deskN];
    check(JSON.stringify(fs5)===JSON.stringify(want), 'Count chain: five numbers = the payload counts', {fs5, want});
    check(fs5.every((v,i)=>i===0||v<=fs5[i-1]), 'Count chain is monotone', fs5);
    { // 11 Nov: block 1 chart = pass / nearly / fail per check, counts equal gateBottleneck.gates, worst check first
      const gb = await page.$$eval('[data-el=S2-GATEBARS] .su2-gb', (els) => els.map((e) => ({ id: e.dataset.gate, pass: Number(e.dataset.pass), near: Number(e.dataset.near), fail: Number(e.dataset.fail), segs: e.querySelectorAll('.su2-gb-bar i').length })));
      const G = D.gateBottleneck?.gates ?? {};
      check(gb.length === Object.keys(G).length && gb.every((r) => G[r.id] && G[r.id].pass === r.pass && G[r.id].near === r.near && G[r.id].fail === r.fail && r.segs >= 1) && gb.every((r, i) => i === 0 || r.fail <= gb[i - 1].fail), 'Check bars: one row per gate, pass / nearly / fail = payload, worst first', gb);
    }
    // block 2
    const graded = Object.values(D.stocks).filter(x=>x.graded && x.graded.score_0_100!=null).length;
    const sw = await page.locator('[data-el=S2-SWARM]').evaluate(e=>({n:e.querySelectorAll('circle').length, desk:e.querySelectorAll('circle[data-desk="1"]').length}));
    check(sw.n===graded && sw.desk===deskN, 'Swarm: one dot per report card, desk names filled', {sw, graded, deskN});
    const rows = await page.locator('[data-el=S2-DESK] .su2-r').evaluateAll(els=>els.map(e=>({rank:+e.dataset.rank, s:e.dataset.sym, score:e.dataset.score==null?null:+e.dataset.score,
      bar:parseFloat(e.querySelector('.su2-strack em')?.style.width ?? 'NaN'), subs:e.querySelectorAll('svg.su2-subs rect').length, sketch:!!e.querySelector('svg.su2-sk'), ruler:!!e.querySelector('svg.su2-ruler'),
      buy:e.querySelector('.su2-buy')?.textContent ?? '', stop:e.querySelector('.su2-stop')?.textContent ?? ''})));
    check(rows.length===deskN, 'Desk: one row per deskBoard name', rows.length);
    const byRank = [...D.deskBoard].sort((a,b)=>(a.graded?.graded_rank??1e9)-(b.graded?.graded_rank??1e9)).map(r=>r.s);
    check(JSON.stringify(rows.map(r=>r.s))===JSON.stringify(byRank) && rows.every((r,i)=>r.rank===i+1), 'Rows in report-card order, ranks 1..n', {rows:rows.map(r=>r.s), byRank});
    check(rows.every(r=>r.score==null || Math.abs(r.bar - Math.max(0,Math.min(100,D.deskBoard.find(x=>x.s===r.s).graded.score_0_100))) < 0.6), 'Report-card bar width = graded.score_0_100', rows.map(r=>[r.s,r.bar]));
    check(rows.every(r=>r.subs>=8 && r.sketch && r.ruler), 'Every row has four sub-bars, a sketch and a price ruler', rows.map(r=>[r.s,r.subs,r.sketch,r.ruler]));
    check(rows.every(r=>{ const p=D.stocks[r.s].plan; return r.buy.includes(fmtIn(p.pivot)) && r.stop.includes(fmtIn(p.stop)); }), 'Buy and wrong-below = stocks[s].plan.pivot / stop', rows.map(r=>[r.s,r.buy,r.stop]));
    const dh = await page.locator('[data-el=S2-DESK] [data-rank-header]').innerText();
    check(/ranked by/.test(dh) && /all states \(no per-mood data yet\)/.test(dh) && /tonight/.test(dh), 'Desk header: rank basis + "all states (no per-mood data yet)" + window', dh);
    // block 3
    const coach = await page.locator('[data-el=S2-COACH] [data-coach]').evaluateAll(els=>els.map(e=>({id:e.dataset.coach, lane:e.dataset.lane, n:e.dataset.n===''?null:+e.dataset.n, bar:!!e.querySelector('svg.su2-lift rect'), thin:e.classList.contains('is-thin'), fired:+e.querySelector('[data-el=S2-FIRED]').dataset.total, sq:e.querySelectorAll('.su2-sq i').length, verdict:e.querySelector('.su2-verdict')?.textContent ?? ''})));
    check(coach.length===4, 'Four coach rows', coach.map(c=>c.id));
    check(coach.every(c=>(c.n!=null && c.n>=20)===c.bar), 'Lift bar drawn exactly when the coach lane has 20+ cases in this mood', coach);
    check(coach.filter(c=>!c.thin).every(c=>c.verdict.includes(mood)), 'Verdict words carry the mood', coach.map(c=>c.verdict));
    check(await page.locator('.su2-thin-h').count() <= 1, '"Not enough proof yet" printed once');
    const firedOk = coach.every(c=>{ const t=COACH[c.id].teacher; const sum=(T.setups||[]).filter(x=>x.teacher===t).reduce((s,x)=>s+(T.diagnostics?.[x.setup_id]?.fired??0),0); return sum===c.fired; });
    check(firedOk, 'Fired totals = teachers.json diagnostics per coach', coach.map(c=>[c.id,c.fired]));
    check(coach.every(c=>c.sq===Math.min(10,D.deskBoard.filter(r=>COACH[c.id].types.includes(r.setupType)).length)), 'On-desk squares = desk rows per coach', coach.map(c=>[c.id,c.sq]));
    const ch = await page.locator('[data-el=S2-COACH] [data-rank-header]').innerText();
    check(/in this state/.test(ch) && /ranked by/.test(ch), 'Coach header prints "in this state" and its rank basis', ch);
    await page.locator('[data-el=S2-COACH-SCOPE]').click();
    const allN = await page.locator('[data-el=S2-ALLMOODS]').count();
    check(allN===4 && /all states/.test(await page.locator('[data-el=S2-COACH] [data-rank-header]').innerText()), 'One click "all states" shows the three moods per coach', allN);
    await page.locator('[data-el=S2-COACH-SCOPE]').click();
    // block 4
    const tn = await page.locator('[data-el=S2-TRIG] circle').count();
    check(tn===(D.since.all||D.since.rows).length, 'Trigger strip: one dot per trigger in since.all', tn);
    const stopDots = await page.locator('[data-el=S2-TRIG] circle[data-kind=stop]').count();
    check(stopDots===D.since.stats.stopped, 'Stopped dots = since.stats.stopped', {stopDots, stats:D.since.stats});
    const tk = await page.locator('.su2-tkey').innerText();
    check(tk.includes(`${Math.round(100*D.since.stats.stopped/D.since.stats.n)} in 100 hit their stop`) && tk.includes(`${Math.round(100*D.since.stats.up1/D.since.stats.n)} in 100 reached`), 'Trigger labels = since.stats shares', tk);
    check(/all states \(no per-mood data yet\)/.test(await page.locator('[data-el=S2-TRIG-H]').innerText()), 'Trigger strip says all states (no per-mood data yet)');
    const led = page.locator('[data-el=S2-LEDGER]');
    const l1 = {scope:await led.getAttribute('data-scope'), n:+await led.getAttribute('data-n'), t:await led.innerText()};
    const lm = D.ledgerSummary?.byMood?.[mood]; const lmN = (lm?.last40 ?? lm?.last20)?.n;
    check(l1.scope==='mood' && l1.n===lmN && /in this state · last/.test(l1.t), 'Ledger: in this state = ledgerSummary.byMood[mood].last40', {l1, lmN});
    await page.locator('[data-el=S2-LEDGER-SCOPE]').click();
    const l2n = +await page.locator('[data-el=S2-LEDGER]').getAttribute('data-n');
    check(l2n===D.ledgerSummary.byLane.LEADER_PULLBACK.all.n, 'Ledger: one click to all states = byLane.LEADER_PULLBACK.all', l2n);
    await page.locator('[data-el=S2-LEDGER-SCOPE]').click();
    // grammar kill list + blue law
    const kill = await page.evaluate(() => {
      const main = document.querySelector('main.su2');
      const black = [...main.querySelectorAll('*')].filter(e => { if (e.closest('#su-drawer')) return false; const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return /rgb\(([0-2]?[0-9]), ?([0-2]?[0-9]), ?([0-2]?[0-9])\)/.test(cs.backgroundColor) && r.width > 200 && r.height > 18; }).length;
      const face = [...main.querySelectorAll('*')].filter(e=>!e.closest('#su-drawer'));
      return {black, pills: face.filter(e=>e.matches('.su-cc-verdict,.su-toggle,.gc-chip,.su-chip,.mk-tog,.su-boardhead')).length, tables: face.filter(e=>e.matches('table,[role=table]')).length};
    });
    check(kill.black===0 && kill.pills===0 && kill.tables===0, 'No black bars, pills, chips, toggles or tables on the face', kill);
    const blue = await page.evaluate(() => [...document.querySelectorAll('main.su2 *')].filter(e => { const c = getComputedStyle(e); return [c.color, c.backgroundColor].some(v => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(v)) && !e.closest('[data-act="1"]'); }).length);
    check(blue===0, 'Blue only inside [data-act="1"]', blue);
    const fw = await page.evaluate(faceWords); check(fw.words>0 && fw.words<=180, 'Face words <= 180 (svg, chart labels, hovers, footer disclaimer excluded)', {words:fw.words});
    const vis = await page.evaluate(() => [...document.querySelectorAll('section.su2-block')].map(b => ({b:b.dataset.el, svg:b.querySelectorAll('svg').length, bars:b.querySelectorAll('.su2-strack,.su2-sq i,.su2-hatch,.su2-gb-bar i').length})));
    check(vis.every(v=>v.svg+v.bars>0), 'Every block carries a visual', vis);
    const vcount = await page.evaluate(() => document.querySelectorAll('main.su2 svg:not([width="0"]), main.su2 .su2-strack, main.su2 .sr').length);
    check(vcount>0, 'Visuals on the face (svg + bars + ribbon)', vcount);
    const fit = await page.evaluate(() => document.documentElement.scrollHeight); check(fit<=1000, 'Fits one 1600x1000 viewport', fit);
    // drawers
    const sums = await page.locator('[data-el=S2-DRAWERS] [data-drawer]').evaluateAll(els=>els.map(e=>[e.dataset.drawer, e.getAttribute('aria-expanded')]));
    check(sums.length===5 && sums.every(s=>s[1]==='false'), 'Five drawers, closed', sums);
    const drawerOk = {};
    for (const [k] of sums) {
      await page.locator(`[data-drawer=${k}]`).click(); await page.waitForTimeout(500);
      drawerOk[k] = await page.locator('#su-drawer').evaluate(e=>e.innerText.length);
      await page.locator(`[data-drawer=${k}]`).click();
    }
    check(Object.values(drawerOk).every(v=>v>40), 'Every drawer opens with content', drawerOk);
    await page.locator('[data-drawer=values]').click(); await page.waitForTimeout(400);
    const vals = await page.locator('#su-drawer').innerText();
    check(/Strict: 4 of 4 hard gates/i.test(vals) && /PRESENCE|Presence/.test(vals) && /recovery/.test(vals), 'Read all values keeps the v1 desk table + toggle, every lane, the ledger by day type', vals.length);
    await page.locator('[data-drawer=values]').click();
    // interaction: row opens the card, name opens the stock drawer
    await page.locator('[data-el=S2-DESK] .su2-r').first().click(); await page.waitForTimeout(400);
    check(await page.locator('.su2-card .su-cc').count()===1, 'A row click opens its desk card under the row');
    await page.locator('.su2-card summary').first().click(); await page.waitForTimeout(400);
    const gates = await page.locator('.su2-card [data-el=S2-GATES] [data-gate]').count();
    check(gates===5 && await page.locator('.su2-card .gc-chip').count()===0, 'Opened card: five-gate strip and check bars, no ✓/✗ chips', gates);
    await page.screenshot({path:path.join(out,'v2_card_open_1600.png')});
    await page.locator('[data-el=S2-DESK] .su2-r').first().click();
    await page.locator('[data-el=S2-DESK] .su2-sym').first().click(); await page.waitForTimeout(600);
    check(await page.getByRole('dialog').first().isVisible(), 'A name opens the stock drawer');
    await page.keyboard.press('Escape');
    // 390
    await page.setViewportSize({width:390,height:1000}); await page.waitForTimeout(700);
    const c390 = await page.locator('[data-ribbon] .sr-row:not(.sr-ticks) .sr-cell').count();
    check(c390===40, 'Ribbon: 40 sessions at 390', c390);
    const w390 = await page.evaluate(() => { const m = document.querySelector('main.su2'); return {main:m.scrollWidth, client:m.clientWidth, doc:document.documentElement.scrollWidth}; });
    check(w390.main <= w390.client + 1, 'SETUPS body has no horizontal overflow at 390', w390);
    check(errors.length===0, 'No runtime page errors', errors);
  } catch(e) { checks.push({pass:false, error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} ; if (!process.env.UX_CDP) await browser.close(); }
  fs.writeFileSync(path.join(out,'v2_interaction_checks.json'), JSON.stringify(checks,null,2));
  for (const c of checks) console.log(`${c.pass?'PASS':'FAIL'}  ${c.message ?? c.error}${c.pass?'':'  '+JSON.stringify(c.details ?? '').slice(0,300)}`);
  console.log(`${checks.filter(c=>c.pass).length} of ${checks.length} PASS`);
  process.exit(checks.every(c=>c.pass)?0:1);
})();
