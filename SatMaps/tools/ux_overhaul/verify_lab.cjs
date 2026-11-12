// LAB v2 verifier (overhaul v2, 9 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_LAB_2026-11.md section 7.
// Usage: UX_BASE=http://127.0.0.1:5206 [UX_OUT=<dir>] [UX_CDP=http://127.0.0.1:9233] node tools/ux_overhaul/verify_lab.cjs
// Pins the classic look (?desk=classic); the clean look has its own verifier (verify_lab_clean.cjs).
// Read-only against the app and the payloads; writes design/screens/overhaul/lab/v2_interaction_checks.json and v2_drawers_1600.png / v2_retired_1600.png.
const { coherenceChecks } = require('./coherence_checks.cjs');
const fs = require('node:fs');
const path = require('node:path');
function loadPlaywright() {
  for (const p of [process.env.UX_PW, 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright', '/opt/node22/lib/node_modules/playwright', 'playwright']) {
    if (!p) continue; try { return require(p); } catch (e) { /* next */ }
  }
  throw new Error('playwright not found; set UX_PW to its module path');
}
const { chromium } = loadPlaywright();
const root = path.resolve(__dirname, '../..');
const out = process.env.UX_OUT ? path.resolve(process.env.UX_OUT) : path.join(root, 'design/screens/overhaul/lab');
const data = (f) => JSON.parse(fs.readFileSync(path.join(root, 'web/public/data', f), 'utf8'));
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5206';
const checks = [];
const check = (ok, message, details) => { checks.push({ pass: !!ok, message, details }); };

// expected values straight from the payloads (second reader)
const prov = data('lab_provenance.json'), strip = data('decision_strip.json'), ledgers = data('lane_ledgers.json'), snipe = data('snipe_ledger_summary.json');
const rungOf = (m, s) => { m = String(m || '').toUpperCase(); if (m === 'SUPPORTED' || m === 'PROVEN') return 'PROVEN'; if (m.startsWith('PROMISING')) return 'PROMISING'; if (m === 'CONTRADICTED' && s === 'live') return 'CONTRADICTED'; return 'UNTESTED'; };
const expRungs = { PROVEN: 0, PROMISING: 0, UNTESTED: 0, CONTRADICTED: 0 };
for (const l of prov.lanes) expRungs[rungOf(l.maturity, l.maturitySource)]++;
const L = Object.values(ledgers.lanes);
const expRace = { frozen: L.reduce((a, x) => a + (x.n_frozen || 0), 0), open: L.reduce((a, x) => a + (x.n_open || 0), 0), scored: L.reduce((a, x) => a + ((x.net_r && x.net_r.n) || 0), 0), unscorable: L.reduce((a, x) => a + (x.n_unresolvable || 0) + (x.n_void || 0), 0) };
const expFams = prov.studies.reduce((a, s) => a + (s.families || []).filter((f) => typeof f.mean_net_r === 'number').length, 0);
const expDays = ['STRIKE', 'FLUSH', 'RECOVERY', 'NORMAL', 'ALL'].filter((k) => snipe.byState[k] && snipe.byState[k].all && snipe.byState[k].all.n).length;
const effMood = { EXPANDING: 'sunny', CHOPPY: 'bumpy', CHOP: 'bumpy', FLUSH: 'stormy' }[strip.state.effective_state || strip.state.small_mid_state];

function faceWords() {
  const main = document.querySelector('main.lb2'); if (!main) return { words: -1 };
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip]')) continue;
    // every closed <details> ancestor hides el unless el sits in that details' own summary (nested drawers: LAB › Retired)
    let hidden = false; for (let d = el.closest('details:not([open])'); d; d = d.parentElement?.closest('details:not([open])')) { if (!d.querySelector(':scope > summary')?.contains(el)) { hidden = true; break; } }
    if (hidden) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  return { words: n, parts };
}
function visuals() {
  return [...document.querySelectorAll('section.lb2-block')].map((b) => ({ block: b.dataset.el, svg: b.querySelectorAll('svg').length, marks: b.querySelectorAll('.lb2-sq,.lb2-stack,.lb2-need,.lb2-cell,.lb2-dot,.lb2-fam,.lb2-wh').length }));
}

(async () => {
  const browser = process.env.UX_CDP ? await chromium.connectOverCDP(process.env.UX_CDP) : await chromium.launch({ headless: true, args: ['--no-zygote', '--disable-gpu'] });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', (e) => errors.push(e.message));
  const consoleErrors = []; page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 200)); });
  try {
    await page.goto(`${BASE}/?desk=classic#lab`);
    await page.waitForSelector('[data-el=LB2-LADDER][data-total]', { timeout: 60000 });
    await page.waitForSelector('[data-el=LB2-MOOD]', { timeout: 30000 });
    await page.waitForSelector('[data-el=LB2-LEDGER][data-rows]', { timeout: 30000 });
    await page.waitForTimeout(800);

    const coh = await page.evaluate(coherenceChecks, 'lab');
    for (const k of ['windowless', 'rankBasis', 'explainers', 'glyphMeanings', 'minN', 'weakReasons']) check(coh[k].count === 0, `coherence ${k} = 0`, coh[k]);

    // band
    const band = await page.evaluate(() => ({ small: document.querySelector('[data-el=LB2-HEAD-SMALL]')?.textContent || '', large: document.querySelector('[data-el=LB2-HEAD-LARGE]')?.textContent || '', cells: document.querySelectorAll('[data-el=LB2-BAND] [data-ribbon] .sr-cell').length, today: !!document.querySelector('[data-el=LB2-BAND] [data-ribbon] .sr-cell:last-child.is-today'), h: document.querySelector('[data-el=LB2-BAND] .sr-row')?.getBoundingClientRect().height }));
    check(band.small.includes(`Mood: ${effMood} for small and mid caps`), 'band headline = effective state (small/mid)', band.small);
    check(/large caps/.test(band.large), 'band second tier = large caps', band.large);
    check(band.cells === 120 && band.today, 'ribbon 120 cells at 1600, last cell today', band);
    check(Math.round(band.h) === 40, 'ribbon band 40 px tall', band.h);

    // hero
    const hero = await page.evaluate(() => document.querySelector('[data-el=LB2-HERO]')?.textContent || '');
    check(hero.includes(`${expRungs.PROVEN} of ${prov.lanes.length} ideas passed the live test`), 'hero counts = provenance', hero);

    // blocks
    const blocks = await page.evaluate(() => [...document.querySelectorAll('section.lb2-block')].map((b) => ({ el: b.dataset.el, q: b.querySelector('h2')?.textContent || '' })));
    check(blocks.map((b) => b.el).join() === 'LB2-B1,LB2-B2,LB2-B3,LB2-B4' && blocks.every((b) => /\?$/.test(b.q)), 'four blocks in order, each headed by a question', blocks);

    // ladder
    const lad = await page.evaluate(() => ({ rungs: [...document.querySelectorAll('[data-el=LB2-LADDER] [data-rung]')].map((r) => ({ k: r.dataset.rung, c: Number(r.dataset.count), sq: r.querySelectorAll('.lb2-sq').length, live: [...r.querySelectorAll('.lb2-sq')].map((s) => s.dataset.lane) })) }));
    check(lad.rungs.map((r) => r.k).join() === 'PROVEN,PROMISING,UNTESTED,CONTRADICTED', 'ladder rungs in order', lad.rungs.map((r) => r.k));
    check(lad.rungs.every((r) => r.c === expRungs[r.k] && r.sq === r.c), 'rung counts and squares = provenance (CONTRADICTED live only)', { got: lad.rungs.map((r) => [r.k, r.c, r.sq]), exp: expRungs });
    const contra = lad.rungs.find((r) => r.k === 'CONTRADICTED');
    check(contra && contra.live.every((id) => prov.lanes.find((l) => l.id === id)?.maturitySource === 'live'), 'every CONTRADICTED square is a live-source lane', contra && contra.live);
    const race = await page.evaluate(() => { const e = document.querySelector('[data-el=LB2-RACE]'); return e ? { frozen: +e.dataset.frozen, open: +e.dataset.open, scored: +e.dataset.scored, unscorable: +e.dataset.unscorable } : null; });
    check(race && race.frozen === expRace.frozen && race.open === expRace.open && race.scored === expRace.scored && race.unscorable === expRace.unscorable, 'paper race totals = lane_ledgers sums', { race, expRace });

    // lane x mood
    const mood = await page.evaluate(() => ({ rows: [...document.querySelectorAll('[data-el=LB2-MOOD] .lb2-mrow')].map((r) => ({ id: r.dataset.row, cells: [...r.querySelectorAll('.lb2-cell')].map((c) => ({ m: c.dataset.mood, n: c.dataset.n === '' ? null : +c.dataset.n, thin: c.dataset.thin === '1', dot: !!c.querySelector('.lb2-dot'), today: c.classList.contains('is-today'), dim: c.classList.contains('is-dim') })) })), head: document.querySelector('[data-el=LB2-MOOD] [data-rank-header]')?.textContent || '' }));
    const emptyRows = await page.evaluate(() => (document.querySelector('[data-el=LB2-MOOD-EMPTY]')?.dataset.rows || '').split(',').filter(Boolean));
    check(mood.rows.length + emptyRows.length === strip.lanes.length + 1 && mood.rows.every((r) => r.cells.length === 3), 'mood strip: every decision lane + the live ledger (drawn rows, 3 moods each, plus the named no-cases line)', { drawn: mood.rows.map((r) => r.id), empty: emptyRows });
    const cells = mood.rows.flatMap((r) => r.cells);
    check(cells.every((c) => (c.n == null || c.n < 20) ? (c.thin && !c.dot) : true), 'n < 20 cells hatched, no dot', cells.filter((c) => (c.n == null || c.n < 20) && (!c.thin || c.dot)));
    check(cells.filter((c) => c.today).every((c) => c.m === effMood) && cells.some((c) => c.today), `today column outlined = ${effMood}`, null);
    check(/in this state/.test(mood.head) && cells.filter((c) => !c.today).every((c) => c.dim), 'default scope: in this state (other moods dimmed)', mood.head);
    await page.click('[data-el=LB2-SCOPE]'); await page.waitForTimeout(250);
    const mood2 = await page.evaluate(() => ({ head: document.querySelector('[data-el=LB2-MOOD] [data-rank-header]')?.textContent || '', dim: document.querySelectorAll('[data-el=LB2-MOOD] .lb2-cell.is-dim').length }));
    check(/^all states/.test(mood2.head) && mood2.dim === 0, 'one click: all states (no dimming)', mood2);
    await page.click('[data-el=LB2-SCOPE]'); await page.waitForTimeout(250);
    const proofCells = cells.filter((c) => c.n != null && c.n >= 20).length;
    check(proofCells * 2 >= cells.length, 'table rule: at least half the drawn mood cells drawable (empty rows collapsed to one line)', { proofCells, cells: cells.length });

    // forest
    const forest = await page.evaluate(() => ({ rows: [...document.querySelectorAll('[data-el=LB2-FOREST] [data-study]')].map((r) => ({ id: r.dataset.study, dot: !!r.querySelector('.lb2-dot'), fams: r.querySelectorAll('.lb2-fam').length, count: !!r.querySelector('.lb2-fcount') })) }));
    check(forest.rows.length === prov.studies.length, 'forest: one row per study', forest.rows.length);
    check(forest.rows.every((r) => r.dot || r.count), 'every study row has a dot or its count result', forest.rows.filter((r) => !r.dot && !r.count));
    check(forest.rows.reduce((a, r) => a + r.fams, 0) === expFams, 'family dots = families with a mean', expFams);

    // ledger
    const led = await page.evaluate(() => ({ rows: document.querySelectorAll('[data-el=LB2-LEDGER] [data-day]').length, brake: document.querySelector('[data-el=LB2-BRAKE]')?.textContent || '', curve: !!document.querySelector('[data-el=LB2-BRAKE-CURVE] polyline') }));
    check(led.rows === expDays && led.brake.length > 10 && led.curve, 'ledger dumbbells = day types with trades; brake sentence; brake curve', led);

    // list headers carry scope/window words
    const heads = await page.evaluate(() => [...document.querySelectorAll('main.lb2 .lb2-list-h')].map((e) => e.textContent));
    check(heads.length >= 4 && heads.every((t) => /in this state|all states/.test(t)), 'every list header carries a scope word', heads);

    // grammar: no black bars, no stamps on the face, blue law
    const gram = await page.evaluate(() => {
      const face = [...document.querySelectorAll('main.lb2 *')].filter((e) => !e.closest('details:not([open])') || e.closest('summary'));
      const black = face.filter((e) => { const c = getComputedStyle(e).backgroundColor; const r = e.getBoundingClientRect(); return (c === 'rgb(0, 0, 0)' || c === 'rgb(18, 18, 18)' || c === 'rgb(17, 17, 17)') && r.width > 200 && r.height > 14; }).length;
      const STAMPS = ['NOT YET PROVEN', 'UNDER_TEST', 'UNTESTED', 'ATTENTION-ONLY', 'CONTRADICTED', 'STUDIED, NOT LIVE', 'PROMISING-IN-STATE'];
      const stamps = face.filter((e) => STAMPS.includes((e.textContent || '').trim().toUpperCase())).length;
      const tables = face.filter((e) => e.tagName === 'TABLE').length;
      return { black, stamps, tables };
    });
    check(gram.black === 0 && gram.stamps === 0 && gram.tables === 0, 'no black header bars, stamps or tables on the face', gram);

    // words, visuals, fit
    const fw = await page.evaluate(faceWords);
    check(fw.words >= 0 && fw.words <= 180, `face words ${fw.words} <= 180 (svg, chart labels, hovers, closed drawers excluded)`, fw.parts);
    const vis = await page.evaluate(visuals);
    check(vis.length === 4 && vis.every((v) => v.svg + v.marks > 0), 'every block carries a visual', vis);
    const h = await page.evaluate(() => document.documentElement.scrollHeight);
    check(h <= 1000, `1600 page height ${h} <= 1000`, h);
    await page.screenshot({ path: path.join(out, 'v2_face_verify_1600.png') });

    // drawers: closed by default, each opens and renders
    const dk = await page.evaluate(() => [...document.querySelectorAll('[data-el=LB2-DRAWERS] > details[data-drawer]')].map((d) => ({ k: d.dataset.drawer, open: d.open })));
    check(dk.length === 9 && dk.every((d) => !d.open), 'nine drawers (edge table added 10 Nov), all closed', dk);
    { // edge table drawer: opens, counts equal edge_book.json
      const fs = require('fs'), path = require('path'); const eb = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'edge_book.json'), 'utf8'));
      const REG = ['BULL', 'CHOP', 'BEAR']; const keep = eb.families.reduce((n, f) => n + REG.filter((r) => f.by_regime[r] && f.by_regime[r].verdict === 'KEEP').length, 0);
      const ptr = await page.locator('[data-el=LB2-EDGEPTR]').innerText().catch(() => '');
      check(ptr.includes(`${keep} of `), 'LAB face pointer states the edge-cell count from edge_book.json', ptr);
      await page.locator('details[data-drawer="edge"] > summary').click(); await page.waitForSelector('[data-el=LBE]', { timeout: 15000 });
      const t = await page.evaluate(() => ({ rows: document.querySelectorAll('[data-el=LBE] .lbe-grid:first-of-type .lbe-row[data-family]').length, keep: document.querySelectorAll('[data-el=LBE] .lbe-row[data-family] .lbe-cell[data-verdict=KEEP]').length, now: document.querySelectorAll('[data-el=LBE] .lbe-row[data-family] .lbe-cell.is-now').length }));
      check(t.rows === eb.families.length && t.keep === keep && t.now === eb.families.length, 'Edge table drawer: one row per setup type, green cells = payload edge cells, tonight column outlined', t);
      await page.locator('details[data-drawer="edge"] > summary').click();
    }
    const opened = [];
    for (const d of dk) {
      await page.click(`details[data-drawer=${d.k}] > summary`); await page.waitForTimeout(d.k === 'pullback' || d.k === 'engine' ? 1500 : 300);
      const r = await page.evaluate((k) => { const b = document.querySelector(`details[data-drawer=${k}] .lb2-dbody`); return b ? { k, kids: b.children.length, text: (b.innerText || '').length } : { k, kids: 0, text: 0 }; }, d.k);
      opened.push(r);
      if (d.k === 'lanes') { const chips = await page.evaluate(() => [...document.querySelectorAll('details[data-drawer=lanes] .lb-ladder-tr')].length); check(chips === prov.lanes.length, 'drawer "Every lane": one v1 row per lane (RungChip kept)', chips); }
      if (d.k === 'studies') await page.screenshot({ path: path.join(out, 'v2_drawers_1600.png'), fullPage: true });
      await page.click(`details[data-drawer=${d.k}] > summary`); await page.waitForTimeout(100);
    }
    check(opened.every((r) => r.kids > 0 && r.text > 0), 'every drawer opens and renders content', opened);

    // LAB > Retired
    await page.click('[data-el=LB2-RETIRED] > summary'); await page.waitForTimeout(300);
    const ret = await page.evaluate(() => [...document.querySelectorAll('[data-el=LB2-RETIRED] > details.lb-retired > summary')].map((s) => s.textContent));
    check(ret.length >= 8 && ret.every((t) => /Retired/.test(t)) && ret.some((t) => /Retired IPO/.test(t)), `LAB › Retired lists ${ret.length} mounted views (IPO included)`, ret);
    const retDetails = (re) => `[data-el=LB2-RETIRED] > details.lb-retired:has(> summary:text-matches("${re}"))`;
    // HOLDINGS v2 relies on this entry as the only home of the v1 holdings step
    const ce0 = consoleErrors.length;
    await page.click(`${retDetails('Retired TONIGHT v1 routine')} > summary`); await page.waitForTimeout(2500);
    await page.click(`${retDetails('Retired TONIGHT v1 routine')} button[data-step=holdings]`); await page.waitForTimeout(1500);
    const hold = await page.evaluate(() => { const d = [...document.querySelectorAll('[data-el=LB2-RETIRED] > details.lb-retired')].find((x) => /Retired TONIGHT v1 routine/.test(x.querySelector('summary')?.textContent || '')); const pnl = d?.querySelector('section.tn-panel[data-step=holdings]'); return { open: !!d?.open, h2: pnl?.querySelector('h2')?.textContent || '', body: (pnl?.querySelector('.tn-main')?.innerText || '').length }; });
    check(hold.open && /④\s*Holdings/i.test(hold.h2) && hold.body > 0, 'Retired TONIGHT v1 routine opens and its "④ Holdings" step renders', hold);
    await page.screenshot({ path: path.join(out, 'v2_r6_retired_tonight_holdings_1600.png'), fullPage: true });
    await page.click(`${retDetails('Retired TONIGHT v1 routine')} > summary`); await page.waitForTimeout(200);
    // the retired IPO drawings (never mounted before round 6)
    await page.click(`${retDetails('Retired IPO')} > summary`); await page.waitForTimeout(3000);
    const ipoR = await page.evaluate(() => { const d = [...document.querySelectorAll('[data-el=LB2-RETIRED] > details.lb-retired')].find((x) => /Retired IPO/.test(x.querySelector('summary')?.textContent || '')); return { open: !!d?.open, dots: d?.querySelectorAll('circle').length ?? 0, text: (d?.innerText || '').length }; });
    check(ipoR.open && ipoR.dots > 0 && ipoR.text > 40, 'Retired IPO drawings open in place and draw dots', ipoR);
    check(consoleErrors.length === ce0, 'no console errors while opening the TONIGHT and IPO retired views', consoleErrors.slice(ce0));
    await page.screenshot({ path: path.join(out, 'v2_r6_retired_ipo_1600.png'), fullPage: true });
    await page.click(`${retDetails('Retired IPO')} > summary`); await page.waitForTimeout(200);
    await page.click('[data-el=LB2-RETIRED] > details.lb-retired:last-of-type > summary'); await page.waitForTimeout(1500);
    const retOpen = await page.evaluate(() => { const d = [...document.querySelectorAll('[data-el=LB2-RETIRED] > details.lb-retired')].pop(); return d ? { open: d.open, text: (d.innerText || '').length } : null; });
    check(retOpen && retOpen.open && retOpen.text > 40, 'a retired view opens in place', retOpen);
    await page.screenshot({ path: path.join(out, 'v2_retired_1600.png'), fullPage: true });

    // 390
    await page.setViewportSize({ width: 390, height: 1000 }); await page.reload(); await page.waitForSelector('[data-el=LB2-LADDER][data-total]', { timeout: 60000 }); await page.waitForTimeout(800);
    const m = await page.evaluate(() => ({ cells: document.querySelectorAll('[data-el=LB2-BAND] [data-ribbon] .sr-cell').length, over: [...document.querySelectorAll('main.lb2 *')].filter((e) => { if (e.closest('details:not([open])') && !e.closest('summary')) return false; const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 1); }).map((e) => e.className).slice(0, 10), minFont: Math.min(...[...document.querySelectorAll('main.lb2 *')].filter((e) => e.childNodes.length && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && e.getClientRects().length && !e.closest('details:not([open])')).map((e) => parseFloat(getComputedStyle(e).fontSize))) }));
    check(m.cells === 40, 'ribbon 40 cells at 390', m.cells);
    check(m.over.length === 0, 'no horizontal overflow in the LAB body at 390', m.over);
    check(m.minFont >= 12, `LAB body min font ${m.minFont} px >= 12 at 390`, m.minFont);
    check(errors.length === 0, 'no page errors', errors);
  } catch (e) {
    check(false, 'FATAL ' + String(e.message || e).split('\n')[0], null);
  } finally {
    await ctx.close();
    if (!process.env.UX_CDP) await browser.close();
  }
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, 'v2_interaction_checks.json'), JSON.stringify({ generatedAt: new Date().toISOString(), base: BASE, pass: checks.filter((c) => c.pass).length, total: checks.length, checks }, null, 2));
  for (const c of checks) console.log(`${c.pass ? 'PASS' : 'FAIL'}  ${c.message}`);
  console.log(`${checks.filter((c) => c.pass).length} of ${checks.length} PASS`);
})();
