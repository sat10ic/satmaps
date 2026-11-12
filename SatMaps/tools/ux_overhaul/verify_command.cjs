// COMMAND v2 verifier (overhaul v2, 8 Nov 2026; 9 Nov redesign §9). Element manifest from design/ux_overhaul/briefs/V2_COMMAND_2026-11.md sections 7 and 9.
// Usage (Windows or Linux): UX_BASE=http://127.0.0.1:5224 node tools/ux_overhaul/verify_command.cjs
//   optional UX_CDP=http://127.0.0.1:9241 (attach to a running browser), UX_PLAYWRIGHT=<path to the playwright package>, UX_CHROME=<browser exe>,
//   UX_OUT=<json path> (default design/screens/overhaul/command/v2_interaction_checks.json).
// Read-only against the app.
const {verifyCoherence} = require('./coherence_verify.cjs');
const fs = require('node:fs');
const path = require('node:path');
function loadPlaywright() {
  const tries = [process.env.UX_PLAYWRIGHT, 'playwright', 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright', '/opt/node22/lib/node_modules/playwright', '/usr/lib/node_modules/playwright', '/usr/local/lib/node_modules/playwright'].filter(Boolean);
  for (const t of tries) { try { return require(t); } catch {} }
  throw new Error('playwright not found; set UX_PLAYWRIGHT to the package folder');
}
const { chromium } = loadPlaywright();
const WIN_EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
async function openBrowser() {
  if (process.env.UX_CDP) return chromium.connectOverCDP(process.env.UX_CDP);
  const exe = process.env.UX_CHROME || (process.platform === 'win32' && fs.existsSync(WIN_EXE) ? WIN_EXE : undefined);
  return chromium.launch({ headless: true, ...(exe ? { executablePath: exe } : {}) });
}
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/command');
const OUT = process.env.UX_OUT || path.join(out, 'v2_interaction_checks.json');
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
  return [...document.querySelectorAll('section.c2-block')].map(b => ({block:b.dataset.el, svg:b.querySelectorAll('svg').length, bars:b.querySelectorAll('.c2-sbar,.c2-move,.c2-card,.c2-istack,.c2-fp,.c2-cells').length}));
}

(async () => {
  const browser = await openBrowser();
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000} });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto(`${BASE}/?desk=classic#command`); /* 12 Nov: the classic look is what this verifier checks; the clean look has verify_command_clean.cjs */
    await page.locator('[data-el=C2-RANK] .c2-row').first().waitFor({timeout:30000});
    await page.locator('[data-el=C2-READY] svg').waitFor({timeout:30000});
    await page.waitForTimeout(2000);
    await verifyCoherence(page, 'command', (ok,m,d)=>check(ok,'coherence: '+m,d));
    const J = async f => page.evaluate(async ([b,f]) => (await fetch(b + '/data/' + f)).json(), [BASE, f]);
    const [ds, P, S, SB, T] = await Promise.all([J('decision_strip.json'), J('presence.json'), J('setups.json'), J('snipe_ledger_summary.json'), J('teachers.json')]);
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
    const noFp = top.length > 0 && top.every(r => r.deliv_z_20d == null && r.ticket_z_20d == null);
    const readyWords = onReady===0 ? /none is on the ready list/.test(hero) : hero.includes(`${onReady} ${onReady===1?'is':'are'} on the ready list`);
    if (noFp) {
      const tally = {}; for (const r of top) for (const e of r.exceptions || []) tally[e] = (tally[e]||0) + 1;
      const lead = Object.entries(tally).sort((a,b)=>b[1]-a[1])[0]?.[0];
      const phrase = {compression:'tight day', dcr:'close near the high', rs21:'strength vs the market', coil:'3-day coil', pocketPivot:'up-volume day', volumeZ:'heavy volume', retAdr:'big move', ls:'late lift'}[lead] || '';
      check(hero.startsWith(`${top.length} names stood out`) && !/big buyers/i.test(hero) && hero.includes(phrase) && readyWords, 'No delivery/order-size night: hero names the actual leading sign and never says "big buyers"', {hero, lead, onReady});
    } else {
      check(hero.startsWith(`${top.length} names had big buyers today`) && hero.includes(`${scored} ${scored===1?'has':'have'} a report card`) && readyWords, 'Hero sentence = presence count, report-card count, ready-list count', {hero, n:top.length, scored, onReady});
    }
    check(hero.split(/\s+/).length <= 20, 'Hero sentence <= 20 words', hero.split(/\s+/).length);
    const watch = await page.locator('[data-el=C2-WATCH]').innerText();
    check(watch.includes(`${mood} markets`), 'Big-buyer verdict word carries the mood', watch);
    const ruleN = ((await page.locator('body').innerText()).match(/entry on (its|their) own/g) || []).length;
    check(ruleN === 1 && /entry on its own/.test(await page.locator('[data-el=C-HON]').first().innerText()), 'The watch-only rule appears exactly once on the face (honesty line under the masthead; 9 Nov: the second copy in main was a duplicate)', ruleN);
    // block 1
    const allRows = await page.locator('[data-el=C2-RANK] .c2-row').evaluateAll(els => els.map(e => ({sym:e.dataset.sym, rank:+e.dataset.rank, pinned:e.dataset.pinned||null, strips:e.querySelectorAll('.c2-fp svg').length, dots:e.querySelectorAll('.c2-fp .c2-dot').length, nodots:e.querySelectorAll('.c2-fp .c2-nodot').length, bands:e.querySelectorAll('.c2-fp rect.c2-band').length, cells:e.querySelectorAll('.c2-cells > span').length, gone:e.querySelectorAll('.c2-cells > .is-gone').length, on:e.querySelectorAll('.c2-cells > .is-on').length, why:e.querySelector('.c2-why')?.textContent||'', score:!!e.querySelector('.c2-sbar i'), move:!!e.querySelector('.c2-move'), card:!!e.querySelector('.c2-card')})));
    const rows = allRows.filter(r => !r.pinned), pinned = allRows.filter(r => r.pinned);
    const sorted = top.slice().sort((a,b)=>(a.rank??1e9)-(b.rank??1e9) || b.score-a.score);
    const expectOrder = sorted.map(r=>r.s).slice(0, rows.length);
    const bySym = new Map(sorted.map((r,i)=>[r.s, {...r, pos:i+1}]));
    check(rows.length >= 8 && JSON.stringify(rows.map(r=>r.sym))===JSON.stringify(expectOrder) && rows.every((r,i)=>r.rank===i+1), 'Ranked rows in big-buyer score order (presence rank), ranks 1..k', {got:rows.map(r=>r.sym), expectOrder});
    const readyBig = sorted.filter(r => ready.has(r.s)).map(r => r.s);
    check(readyBig.every(s => allRows.some(r => r.sym===s)) && pinned.every(r => ready.has(r.sym) && r.rank===bySym.get(r.sym)?.pos && r.rank > rows.length), 'Every big-buyer name on the ready list is on the face (pinned below the cut with its own rank)', {readyBig, pinned:pinned.map(r=>[r.sym,r.rank])});
    // footprint honesty: count real dots only (".c2-nodot" is NOT a dot); an all-empty column must be replaced by the not-in-file label
    const strip = (r, k) => r[k] == null;
    if (noFp) {
      const nofp = await page.locator('[data-el=C2-NOFP]').evaluateAll(els => els.filter(e => e.getClientRects().length).map(e => e.innerText));
      check(nofp.length === 1 && /delivery and order size/i.test(nofp[0]) && /not in tonight's file/i.test(nofp[0]), 'Empty delivery/order-size columns: one visible "not in tonight\'s file" label, said once', nofp);
      check(allRows.every(r => r.strips === 1 && r.dots + r.nodots === 1 && r.cells === 10 && r.gone === 2), 'No-data night: no empty delivery/order-size strips; each row = ten sign cells (two hatched as not in file) + the cost strip', allRows.slice(0,3));
      check(allRows.every(r => r.on === (bySym.get(r.sym)?.exceptions||[]).filter(e => e!=='dvz' && e!=='tz').length), 'Sign cells lit = presence exceptions for that row', allRows.map(r=>[r.sym, r.on, (bySym.get(r.sym)?.exceptions||[]).length]).slice(0,5));
      check(allRows.every(r => (bySym.get(r.sym)?.close_vs_dvwap120_pct == null) ? r.nodots === 1 : r.dots === 1), 'Cost strip: a real dot wherever close_vs_dvwap120_pct is present', allRows.map(r=>[r.sym,r.dots,r.nodots]).slice(0,5));
    } else {
      const emptyCols = ['deliv_z_20d','ticket_z_20d','close_vs_dvwap120_pct'].filter(k => rows.every(r => strip(bySym.get(r.sym)||{}, k)));
      check(emptyCols.length === 0, 'No footprint column is empty on every shown row (else the not-in-file layout must be used)', emptyCols);
      check(allRows.every(r => r.strips===3 && r.bands===3 && r.dots + r.nodots === 3), 'Every row: three footprint strips, each with a band and either a dot or a "not read" dash', allRows.slice(0,3));
      const missing = allRows.reduce((a, r) => a + r.nodots, 0), want = allRows.reduce((a, r) => { const p = bySym.get(r.sym)||{}; return a + ['deliv_z_20d','ticket_z_20d','close_vs_dvwap120_pct'].filter(k => p[k]==null).length; }, 0);
      check(missing === want, 'Dots counted honestly: dashes = null payload values, dots = present values', {dashes:missing, nulls:want});
      if (missing > 0) check(/not read/.test(await page.locator('[data-el=C2-RANK] .c2-foot').innerText()), 'Partial night: legend explains the dash ("not read")');
    }
    check(allRows.every(r => r.score && r.move && r.card), 'Every row: score bar, move bar, report-card track', allRows.slice(0,2));
    check(allRows.every(r => !/below their cost/.test(r.why)), 'No repeated "below their cost" text under rows (the rust dot carries it)', allRows.map(r=>r.why).filter(Boolean));
    const rh = await page.locator('[data-el=C2-RANK] [data-rank-header]').innerText();
    check(/ranked by/.test(rh) && /(in this state|all states \(no per-mood data yet\))/.test(rh), 'Ranked list states rank basis and state window', rh);
    const cardDots = await page.locator('[data-el=C2-RANK] .c2-cdot').count();
    const shownScored = allRows.map(r => r.sym).filter(s => typeof S.stocks?.[s]?.graded?.score_0_100 === 'number').length;
    check(cardDots === shownScored, 'Report-card dot drawn exactly for shown names with a graded score', {cardDots, shownScored});
    // block 2
    const rd = await page.locator('[data-el=C2-READY]').evaluate(e => ({scored:+e.dataset.scored, big:+e.dataset.big, grey:e.querySelectorAll('circle.c2-sw').length, ink:e.querySelectorAll('circle.c2-big').length}));
    const allScored = Object.values(S.stocks||{}).filter(v => typeof v?.graded?.score_0_100 === 'number').length;
    check(rd.scored === allScored && rd.grey + rd.ink === allScored && rd.ink === scored, 'Ready strip: one dot per graded stock, ink = big-buyer names with a score', {rd, allScored, scored});
    check((await page.locator('[data-el=C2-READY-LINE]').innerText()).includes(`${onReady} of ${top.length}`), 'Ready-list count line');
    const ring = await page.evaluate(() => {
      const g = [...document.querySelectorAll('[data-el=C2-READY] [data-big-dot]')];
      const r = g.filter(x => x.dataset.ready === '1').map(x => { const c = x.querySelector('circle.c2-big'), cs = getComputedStyle(c); return {s:x.dataset.bigDot, outer:!!x.querySelector('circle.c2-ring'), gap: cs.stroke !== cs.fill}; });
      const lab = [...document.querySelectorAll('[data-el=C2-READY] text.c2-blabel')].map(t => t.getBoundingClientRect()).map(b => [b.left, b.right, b.top, b.bottom]);
      let overlap = 0; for (let i = 0; i < lab.length; i++) for (let j = i + 1; j < lab.length; j++) { const a = lab[i], b = lab[j]; if (a[0] < b[1] && b[0] < a[1] && a[2] < b[3] && b[2] < a[3]) overlap++; }
      const card = [...document.querySelectorAll('[data-el=C2-RANK] .c2-cdot.is-ready')].map(e => getComputedStyle(e).boxShadow);
      return {r, overlap, card};
    });
    check(ring.r.length === readyBig.filter(s => typeof S.stocks?.[s]?.graded?.score_0_100 === 'number').length && ring.r.every(x => x.outer && x.gap), 'Ready list visible without reading: block-2 ready dots carry a page gap + outer ring', ring.r);
    check(ring.card.length >= 1 ? ring.card.every(b => /4px/.test(b)) : readyBig.length === 0, 'Ready list visible in the list: report-card dot carries a 2 px outer ring', ring.card);
    check(ring.overlap === 0, 'Block 2 labels do not overlap', ring.overlap);
    for (const el of ['C2-READY', 'C2-IND']) { const h = await page.locator(`[data-el=${el}] [data-rank-header]`).innerText(); check(/(in this state|all states \(no per-mood data yet\))/.test(h), `Scope words on ${el}`, h); }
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
    // block 5: coach lanes on the face, graded, big-buyer link drawn
    const lanesWant = (() => { const by = {MANAS:new Map(), CHHIRAG:new Map(), UMANG:new Map(), SAKATA_DALTON:new Map()}; for (const [s, r] of Object.entries(T.stocks||{})) for (const f of r.fired||[]) { const k = f.teacher in by ? f.teacher : null; if (!k) continue; const g = f.grade?.score; if (!by[k].has(s) || (g ?? -1) > by[k].get(s)) by[k].set(s, g ?? -1); } const bigS = new Set(top.map(r=>r.s)); return Object.fromEntries(Object.entries(by).map(([k, m]) => [k, {n:m.size, big:[...m.keys()].filter(s=>bigS.has(s)).length}])); })();
    const lanes = await page.locator('[data-el=C2-COACH] .c2-lane[data-coach]').evaluateAll(els => els.map(e => ({k:e.dataset.coach, n:+e.dataset.n, big:+e.dataset.big, dots:e.querySelectorAll('circle.c2-big').length, bins:e.querySelectorAll('rect.c2-lbin').length, med:e.querySelectorAll('line.c2-lmed').length})));
    check(lanes.length === 4 && lanes.every(l => lanesWant[l.k] && l.n === lanesWant[l.k].n && l.big === lanesWant[l.k].big && l.dots === l.big && l.bins > 0 && l.med === 1), 'Block 5: four graded coach lanes on the face; counts and big-buyer dots match teachers.json', {lanes, lanesWant});
    const cv = await page.locator('[data-el=C2-COACH] .c2-verdict').innerText();
    check(cv.includes(`${mood} markets`), 'Coach verdict carries the effective (small/mid) mood, not the large-cap router', cv);
    const routerHeld = Object.values(T.suppressed_by_state||{}).filter(v => /router is/i.test(v)).length;
    if (routerHeld) check(/large-cap mood/.test(await page.locator('[data-el=C2-COACH-GATE]').innerText()), 'The file\'s own large-cap gating is shown, not re-gated', routerHeld);
    // explainer + drawers
    const ex = await page.locator('[data-el=C2-EXPLAIN]').evaluate(e => ({lines: Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight || '16')), text:e.innerText}));
    check(ex.text.split(' · ').length === 3 && ex.lines <= 1, 'Explainer: one line, three terms', ex);
    const sums = await page.locator('[data-el=C2-DRAWERS] summary').allInnerTexts();
    check(sums.length===8 && /^All big-buyer names$/.test(sums[0]) && /^Wheel view$/.test(sums[1]) && /^Strong stocks that dipped/.test(sums[2]) && /^Other setups forming/.test(sums[3]) && sums[4]==='Groups moving together' && sums[5]==='Four specialist coaches' && sums[6]==='Market today' && sums[7]==='Read all values', 'Eight drawers in brief order', sums);
    check(await page.locator('[data-el=C2-DRAWERS] details[open]').count()===0, 'All drawers closed on load');
    await page.locator('[data-el=C2-D-COACH] > summary').click(); await page.locator('[data-el=C2-D-COACH] .c2-tl').first().waitFor({timeout:20000}).catch(()=>{});
    const tl = await page.locator('[data-el=C2-D-COACH]').evaluate(e => ({nested:e.querySelectorAll('details').length, lanes:e.querySelectorAll('.c2-tl').length, heads:[...e.querySelectorAll('.c2-tl h3')].map(h=>h.textContent), sorted:[...e.querySelectorAll('.c2-tl-names')].every(p => { const g = [...p.querySelectorAll('button small')].map(x => +x.textContent || -1); return g.every((v,i) => i===0 || g[i-1] >= v); })}));
    check(tl.nested === 0 && tl.lanes === 4 && tl.sorted && tl.heads.every(h => h.includes(`${mood} markets`)), 'Coach drawer: one click, four lanes, names sorted by grade, verdict in the effective mood', tl);
    await page.locator('[data-el=C2-D-COACH] > summary').click();
    await page.locator('[data-el=C2-D-MARKET] > summary').click(); await page.locator('[data-el=C2-ENGINE] .pe-state-line').first().waitFor({timeout:20000}).catch(()=>{});
    const mk = await page.locator('[data-el=C2-D-MARKET]').evaluate(e => ({small:e.querySelector('[data-el=C2-M-SMALL]')?.textContent||'', large:e.querySelector('[data-el=C2-M-LARGE]')?.textContent||'', engine:e.querySelectorAll('[data-el=C2-ENGINE] .pe-state-line').length}));
    check(/small and mid caps/.test(mk.small) && mk.small.includes(mood) && /large caps/.test(mk.large) && mk.engine === 1, 'Market today drawer: two tiers named, engine state line rendered (CM.engine)', mk);
    await page.locator('[data-el=C2-D-MARKET] > summary').click();
    await page.locator('[data-el=C2-D-VALUES] > summary').click();
    const deal = await page.locator('[data-el=C2-DEAL]').innerText().catch(() => '');
    const t4 = top.filter(r => (r.microTells||[]).some(t => /^T4/i.test(t))).length;
    check(t4 === 0 ? /no block-deal tell/.test(deal) : deal.includes(`${t4} of tonight`), 'Deal-buyer line computed from microTells T4', {deal, t4});
    await page.locator('[data-el=C2-D-VALUES] > summary').click();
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
    const vis = await page.evaluate(visuals); check(vis.length===5 && vis.every(v=>v.svg+v.bars>0), 'Every block (five) carries a visual', vis);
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
    const f390 = await page.evaluate(() => {
      const sz = sel => [...document.querySelectorAll(sel)].map(t => { const svg = t.ownerSVGElement, vb = svg.viewBox.baseVal, sc = vb && vb.width ? svg.getBoundingClientRect().width / vb.width : 1; return +(parseFloat(getComputedStyle(t).fontSize) * sc).toFixed(1); });
      const seg = [...document.querySelectorAll('[data-el=C2-IND] .c2-irow')].filter(r => { const b = [...r.querySelectorAll('.c2-inames .c2-ibtn')]; return b.length > 0 && b.length === r.querySelectorAll('.c2-iseg').length && b.every(x => x.getBoundingClientRect().right <= 391); }).length;
      return {ready:sz('[data-el=C2-READY] svg text'), lanes:sz('[data-el=C2-COACH] svg text'), seg, rows:document.querySelectorAll('[data-el=C2-IND] .c2-irow').length};
    });
    check([...f390.ready, ...f390.lanes].every(x => x >= 12), 'At 390 block 2 and block 5 labels render at >= 12 px', f390);
    check(f390.seg === f390.rows, 'At 390 each industry row prints every name whole beside its bar (no clipped names)', f390);
    await ctx.close();
    // LAB › Retired keeps the v1 face
    const c2 = await browser.newContext({viewport:{width:1600,height:1000}}); const p2 = await c2.newPage();
    await p2.goto(`${BASE}/#lab`, {waitUntil:'domcontentloaded', timeout:90000}); const ret = p2.locator('summary', {hasText:'Retired COMMAND drawings'});
    await ret.waitFor({state:'attached', timeout:60000});
    await ret.evaluate(e => { for (let d = e.parentElement?.parentElement?.closest('details'); d; d = d.parentElement?.closest('details')) d.open = true; }); /* LAB may nest Retired inside a closed drawer */
    await ret.click(); await p2.locator('[data-el=C-PH-WHEEL]').first().waitFor({timeout:30000}).catch(()=>{});
    check(await p2.locator('[data-el=C-PH-WHEEL]').count() >= 1, 'LAB › Retired mounts the v1 big-buyer header and bars');
    await c2.close();
    check(errors.length===0, 'No runtime page errors', errors);
  } catch(e) { checks.push({pass:false, error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} }
  fs.writeFileSync(OUT, JSON.stringify(checks,null,2));
  for (const c of checks) console.log(`${c.pass?'PASS':'FAIL'}  ${c.message ?? c.error}${c.pass?'':'  '+JSON.stringify(c.details ?? '').slice(0,400)}`);
  console.log(`${checks.filter(c=>c.pass).length} of ${checks.length} PASS`);
  process.exit(checks.every(c=>c.pass)?0:1);
})();
