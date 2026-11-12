// FLOW v2 verifier (overhaul v2, 9 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_FLOW_2026-11.md section 7.
// Usage: UX_CDP=http://127.0.0.1:9301 UX_BASE=http://127.0.0.1:5201 node tools/ux_overhaul/verify_flow.cjs
// Read-only against the app; writes design/screens/overhaul/flow/v2_interaction_checks.json (v1 r* files and verify_flow.json untouched).
const { verifyCoherence } = require('./coherence_verify.cjs');
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = process.env.UX_OUT || path.join(root, 'design/screens/overhaul/flow'); // UX_OUT: write captures elsewhere (e.g. a scratch folder)
const data = path.join(root, 'web/public/data');
const BASE = process.env.UX_BASE || process.env.FLOW_BASE || 'http://127.0.0.1:5197';
const CDP = process.env.UX_CDP || process.env.FLOW_CDP || 'http://127.0.0.1:9226';
const checks = [];
const check = (ok, message, details) => { checks.push({ pass: !!ok, message, details }); };
const J = (f) => JSON.parse(fs.readFileSync(path.join(data, f), 'utf8'));
const MIN_N = 5, COILED = 25, TIGHT = 15, ULTRA = 10, STRONG = 75;
const MOOD = { EXPANDING: 'sunny', CHOPPY: 'bumpy', CHOP: 'bumpy', FLUSH: 'stormy' };

// words on the face: visible text in main.f2 outside hovers, svg, chart labels, closed drawers and the shared footer (same counter as TONIGHT / MAP v2)
function faceWords(withLabels) {
  const main = document.querySelector('main.f2'); if (!main) return { words: -1 };
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest(withLabels ? 'svg,.hover-card,[role=tooltip],.f2-footer' : 'svg,[data-chart-label],.hover-card,[role=tooltip],.f2-footer')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    n += s.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length; parts.push(s);
  }
  return { words: n, parts };
}

(async () => {
  const setups = J('setups.json'), slice = J('today_slice.json'), ds = J('decision_strip.json');
  const rows = setups.flowCohort || [];
  const band = (v) => (v == null ? null : v <= ULTRA ? 'ULTRA' : v <= TIGHT ? 'TIGHT' : v <= COILED ? 'NEAR' : 'LOOSE');
  const P = {
    total: rows.length,
    ULTRA: rows.filter((r) => band(r.rmvTrue) === 'ULTRA').length, TIGHT: rows.filter((r) => band(r.rmvTrue) === 'TIGHT').length,
    NEAR: rows.filter((r) => band(r.rmvTrue) === 'NEAR').length, LOOSE: rows.filter((r) => band(r.rmvTrue) === 'LOOSE').length,
  };
  P.coiling = P.ULTRA + P.TIGHT + P.NEAR;
  const isEdge = (r) => (band(r.rmvTrue) === 'ULTRA' || band(r.rmvTrue) === 'TIGHT') && Number.isFinite(r.rsPct) && r.rsPct >= STRONG;
  const edges = rows.filter(isEdge).sort((a, b) => a.rmvTrue - b.rmvTrue);
  P.edges = edges.length;
  const byInd = new Map(); for (const r of rows) { const k = r.ind ?? 'No industry'; byInd.set(k, (byInd.get(k) || 0) + 1); }
  P.industries = byInd.size; P.ranked = [...byInd.values()].filter((n) => n >= MIN_N).length; P.small = P.industries - P.ranked;
  const up20 = new Set((slice.groups?.industry || []).filter((g) => Array.isArray(g.up20) && g.up20.length).map((g) => g.name));
  const eff = ds.state?.effective_state ?? ds.state?.small_mid_state; const mood = MOOD[eff] ?? null;

  const browser = process.env.UX_CDP ? await chromium.connectOverCDP(CDP) : await chromium.launch({ headless: true }); // no CDP endpoint given: launch a browser (cloud / CI)
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', (e) => errors.push(e.message));
  try {
    await page.goto(`${BASE}/?desk=classic#flow`);
    await page.locator('[data-el=F2-GROUPS] li[data-ind]').first().waitFor({ timeout: 30000 });
    await page.locator('[data-el=F2-BAND] [data-ribbon]').waitFor({ timeout: 30000 });
    await page.waitForTimeout(600);

    // coherence gates (rules 3-6) on the live face
    const coh = []; await verifyCoherence(page, 'flow', (ok, m, d) => coh.push({ ok, m, d }));
    for (const c of coh) check(c.ok, c.m, c.ok ? undefined : c.d);

    // band
    const head = await page.locator('[data-el=F2-HEAD-SMALL]').innerText();
    check(mood && head.toLowerCase().includes(mood), 'Band headline carries the effective (small/mid) mood', { head, eff, mood });
    check(await page.locator('[data-el=F2-HEAD-LARGE]').count() === 1, 'Band has the large-cap line');
    const rib = await page.evaluate(() => { const c = [...document.querySelectorAll('[data-el=F2-BAND] [data-ribbon] .sr-cell')]; const r = document.querySelector('[data-el=F2-BAND] [data-ribbon] .sr-row'); return { n: c.length, today: c.length ? c[c.length - 1].classList.contains('is-today') : false, h: r ? r.getBoundingClientRect().height : 0 }; });
    check(rib.n === 120 && rib.today && rib.h >= 38 && rib.h <= 42, 'Ribbon: 120 cells, 40 px, today outlined at the right', rib);

    // hero sentence, verdict
    const hero = (await page.locator('h1.fl-hero').innerText()).trim();
    const expected = `Of ${P.total} names on the list, ${P.coiling} are coiling and ${P.edges} are both tight and strong.`;
    check(hero === expected, 'Hero sentence equals payload counts', { hero, expected });
    const verdict = await page.locator('[data-el=F2-VERDICT]').innerText();
    check(verdict.includes(`Not enough proof yet in ${mood} markets`) && !/PROVEN|PROMISING|UNTESTED|CONTRADICTED/.test(verdict), 'Verdict word carries the mood, no evidence word on the face', { verdict });

    // stacked bar
    const seg = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll('[data-el=F2-STACK] [data-seg]')].map((e) => [e.dataset.seg, +e.dataset.n])));
    check(seg.ultra === P.ULTRA && seg.tight === P.TIGHT && seg.near === P.NEAR && seg.loose === P.LOOSE && seg.ultra + seg.tight + seg.near + seg.loose === P.total, 'Stacked bar segments equal the four tightness states and sum to the list', { seg, P });
    const hatch = await page.locator('[data-el=F2-STACK-EDGE]').getAttribute('data-n');
    check(+hatch === P.edges, 'Tight-and-strong hatch equals the payload count', { hatch, edges: P.edges });

    // blocks in order
    const blocks = await page.evaluate(() => [...document.querySelectorAll('main.f2 [data-el=F2-B1], main.f2 [data-el=F2-B2]')].map((b) => ({ el: b.dataset.el, h2: b.querySelector('h2')?.textContent ?? '' })));
    check(blocks.map((b) => b.el).join() === 'F2-B1,F2-B2' && blocks.every((b) => b.h2.endsWith('?')), 'Two question blocks in order, each headed by a question', blocks);

    // block 1: ranked small multiples
    const g = await page.evaluate(() => {
      const li = [...document.querySelectorAll('[data-el=F2-GROUPS] li[data-ind]')];
      const small = document.querySelector('[data-el=F2-GROUPS] li[data-small]');
      return {
        rows: li.map((e) => ({ ind: e.dataset.ind, lead: e.dataset.lead === 'true', share: +e.dataset.share, n: +e.dataset.n, dots: e.querySelectorAll('circle[data-sym]').length, heat: e.querySelectorAll('.f2-heat rect[data-cell]').length,
          nameCut: e.dataset.lead === 'true' ? (() => { const b = e.querySelector('.f2-gname'); return b.scrollWidth > b.clientWidth + 1; })() : false, edgeDots: e.querySelectorAll('circle[data-kind=edge]').length })),
        together: document.querySelectorAll('[data-el=F2-TOGETHER] rect.f2-tu').length,
        leadTop: (document.querySelector('[data-el=F2-LEAD]')?.getBoundingClientRect().top ?? 0) < (document.querySelector('[data-el=F2-QUIET]')?.getBoundingClientRect().top ?? 0),
        dots: document.querySelectorAll('[data-el=F2-GROUPS] circle[data-sym]').length,
        rust: [...document.querySelectorAll('[data-el=F2-GROUPS] circle[data-kind=edge]')].map((c) => c.dataset.sym).sort(),
        small: small ? { text: small.textContent, unranked: small.dataset.unranked, dots: small.querySelectorAll('circle[data-sym]').length } : null,
        header: [...document.querySelectorAll('[data-el=F2-GROUPS] [data-rank-header]')].map((e) => e.textContent).join(' '),
      };
    });
    check(g.rows.length === P.ranked, 'One ranked row per industry with 5+ names', { rows: g.rows.length, expected: P.ranked });
    const lead = g.rows.filter((r) => r.lead), quiet = g.rows.filter((r) => !r.lead);
    const desc = (a) => a.every((r, i) => i === 0 || a[i - 1].share >= r.share);
    const edgeInds = new Set(edges.map((x) => x.ind));
    check(lead.length === edgeInds.size && lead.every((r) => edgeInds.has(r.ind) && r.edgeDots > 0) && quiet.every((r) => !edgeInds.has(r.ind)), 'Lead group = exactly the industries holding a tight-and-strong name; every industry appears once', { lead: lead.map((r) => r.ind), edgeInds: [...edgeInds] });
    check(desc(lead) && desc(quiet), 'Lead rows and quiet rows each ordered by share coiling, highest first', { lead: lead.map((r) => r.share), quiet: quiet.map((r) => r.share) });
    check(g.leadTop, 'Lead group sits above the quiet groups');
    check(lead.every((r) => !r.nameCut), 'Lead industry names are readable in full (no ellipsis)', lead.filter((r) => r.nameCut).map((r) => r.ind));
    check(g.together === 20, 'Together row: one up/down bar per session (20)', g.together);
    check(g.rows.every((r) => r.dots === r.n && r.n >= 5), 'Every row draws one dot per name', g.rows.filter((r) => r.dots !== r.n));
    check(g.dots === P.total, 'Block 1 draws every name on the list (ranked rows + small-group row)', { dots: g.dots, total: P.total });
    check(JSON.stringify(g.rust) === JSON.stringify(edges.map((e) => e.s).sort()), 'Rust dots are exactly the tight-and-strong names', { rust: g.rust.length, edges: P.edges });
    check(g.rows.every((r) => r.heat === (r.lead && up20.has(r.ind) ? 20 : 0)), 'Aligned heat matrix: 20 sessions on every lead row, none on quiet rows (their series in hover and Read all values)', g.rows.filter((r) => r.heat !== (r.lead && up20.has(r.ind) ? 20 : 0)));
    check(P.small === 0 ? g.small == null : g.small && g.small.text.includes('n too small') && g.small.unranked === 'true', 'Small groups fold into one row marked n too small, not ranked', g.small);
    check(/ranked by/i.test(g.header) && g.header.includes('all states (no per-mood data yet)'), 'Block 1 header states rank basis and state scope', g.header);

    // block 2: ranked rulers
    const e = await page.evaluate(() => ({
      rows: [...document.querySelectorAll('[data-el=F2-EDGES] li[data-sym]')].map((li) => ({ s: li.dataset.sym, rmv: +li.dataset.rmv, vals: li.querySelector('.f2-tv')?.textContent ?? '', flag: (li.getAttribute('title') || '').includes('short special session') })),
      plotDots: [...document.querySelectorAll('[data-el=F2-EDGES] svg.f2-eplot g[data-sym]')].map((g) => g.dataset.sym).sort(),
      labels: [...document.querySelectorAll('[data-el=F2-EDGES] svg.f2-eplot text.f2-plab')].map((t) => t.textContent).sort(),
      header: document.querySelector('[data-el=F2-EDGES] [data-rank-header]')?.textContent ?? '',
    }));
    check(e.rows.map((r) => r.s).join() === edges.map((x) => x.s).join(), 'Block 2 lists every tight-and-strong name, ranked by tightness', { got: e.rows.map((r) => r.s), expected: edges.map((x) => x.s) });
    const want = edges.map((x) => x.s).sort();
    check(JSON.stringify(e.plotDots) === JSON.stringify(want) && JSON.stringify(e.labels) === JSON.stringify(want), 'Zoomed plot: one dot and one label per tight-and-strong name', { dots: e.plotDots.length, labels: e.labels.length });
    check(e.rows.every((r, i) => r.vals === `${edges[i].rmvTrue.toFixed(1)} · ${Math.round(edges[i].rsPct)}`), 'Ranked list keeps every tightness and strength value', e.rows.map((r) => r.vals));
    check(setups.flowCohortAsOf !== '2026-11-08' || e.rows.every((r) => r.flag), 'Volume in the row hovers is marked as a short special session (8 Nov)');
    check(/ranked by tightness/i.test(e.header) && e.header.includes('all states (no per-mood data yet)'), 'Block 2 header states rank basis and state scope', e.header);

    // grammar: no black bars, no diamond, no blue, words, height
    const gram = await page.evaluate(() => {
      const main = document.querySelector('main.f2');
      const black = [...main.querySelectorAll('*')].filter((el) => { if (el.closest('svg,details:not([open])')) return false; const cs = getComputedStyle(el); const r = el.getBoundingClientRect(); return /rgb\(18, 1[78], 1[67]\)|rgb\(0, 0, 0\)/.test(cs.backgroundColor) && r.width > 120 && r.height > 12 && el.textContent.trim().length > 0; }).map((el) => el.className);
      const blue = [...main.querySelectorAll('*')].filter((el) => { const cs = getComputedStyle(el); return [cs.color, cs.backgroundColor, cs.borderTopColor].some((c) => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(c)) && !el.closest('[data-act="1"]'); }).length;
      return { black, blue, diamond: main.innerText.includes('◆'), height: document.documentElement.scrollHeight, closed: [...main.querySelectorAll('details')].filter((d) => !d.open).length, drawers: [...main.querySelectorAll('details > summary')].map((s) => s.textContent) };
    });
    check(gram.black.length === 0, 'No black-background header bars on the face', gram.black);
    check(!gram.diamond, 'No ◆ glyph on the face');
    check(gram.blue === 0, 'No blue on the face (FLOW has no ACT)', gram.blue);
    check(gram.height <= 1000, 'Fits one 1600x1000 viewport', gram.height);
    check(gram.closed === 5 && JSON.stringify(gram.drawers) === JSON.stringify(['Coil map by industry', 'Coil ladder by group', 'Tight base vs strength', 'Read all values', 'How to read']), 'Five drawers, all closed at load', gram.drawers);
    const fw = await page.evaluate(faceWords, false); const fwl = await page.evaluate(faceWords, true);
    check(fw.words >= 0 && fw.words <= 180, `Face words ${fw.words} (<= 180; ${fwl.words} counting chart labels)`, fw.parts);
    await page.screenshot({ path: path.join(out, 'v2_verify_face_1600.png') });

    // a dot opens the stock
    await page.locator('[data-el=F2-EDGES] li[data-sym] .f2-sym').first().click();
    await page.waitForTimeout(400);
    check(await page.locator('[role=dialog][aria-label="' + edges[0].s + '"]').count() === 1, 'A name in block 2 opens the stock overlay');
    await page.screenshot({ path: path.join(out, 'v2_overlay_1600.png') });
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    await page.goto(`${BASE}/?desk=classic#flow`); await page.locator('[data-el=F2-GROUPS] li[data-ind]').first().waitFor({ timeout: 30000 });
    const dotSym = await page.locator('[data-el=F2-GROUPS] circle[data-kind=edge]').first().getAttribute('data-sym');
    await page.locator('[data-el=F2-GROUPS] circle[data-kind=edge]').first().dispatchEvent('click');
    await page.waitForTimeout(400);
    check(await page.locator('[role=dialog][aria-label="' + dotSym + '"]').count() === 1, 'A dot in block 1 opens the stock overlay', dotSym);
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    await page.goto(`${BASE}/?desk=classic#flow`); await page.locator('[data-el=F2-GROUPS] li[data-ind]').first().waitFor({ timeout: 30000 });

    // industry name -> map drawer zoomed into that industry
    const first = g.rows[0].ind;
    await page.locator(`[data-el=F2-GROUPS] li[data-ind="${first}"] .f2-gname`).click();
    await page.locator('[data-el=F2-D-MAP] .cv-btn').waitFor({ timeout: 15000 });
    const zoom = await page.evaluate(() => ({ open: document.querySelector('[data-el=F2-D-MAP]').open, title: document.querySelector('[data-el=F2-D-MAP] svg[aria-label$="names by tightness and relative strength"]')?.getAttribute('aria-label') ?? '' }));
    check(zoom.open && zoom.title.startsWith(first), 'An industry name opens the coil map drawer zoomed into that industry', { first, zoom });
    await page.screenshot({ path: path.join(out, 'v2_drawer_map_zoom_1600.png') });
    await page.keyboard.press('Escape');
    await page.locator('[data-el=F2-D-MAP] svg[aria-label="Industries by share of names coiling tight"]').waitFor({ timeout: 10000 });
    const tm = await page.locator('[data-el=F2-D-MAP] svg[aria-label="Industries by share of names coiling tight"] g[data-cv-move]').count();
    check(tm === P.industries, 'Map drawer: Esc returns to all industries; one treemap block per industry', { tm, industries: P.industries });
    await page.locator('[data-el=F2-D-MAP] > summary').click();

    const open = async (el) => { await page.locator(`[data-el=${el}] > summary`).click(); await page.waitForTimeout(300); };
    await open('F2-D-LADDER');
    await page.locator('[data-el=F2-D-LADDER] .cl-root').waitFor({ timeout: 15000 }).catch(() => {});
    const lad = await page.evaluate(() => ({ rows: document.querySelectorAll('[data-el=F2-D-LADDER] .cl-row').length, calm: document.querySelectorAll('[data-el=F2-D-LADDER] .calm, [data-el=F2-D-LADDER] [data-calm]').length }));
    check(lad.rows > 0 || lad.calm > 0, 'Ladder drawer draws rows or a calm state', lad);
    await page.screenshot({ path: path.join(out, 'v2_drawer_ladder_1600.png') });
    await open('F2-D-LADDER');

    await open('F2-D-SCATTER');
    await page.locator('svg[aria-label="Tightness score against strength"]').waitFor({ timeout: 15000 });
    const sc = await page.locator('svg[aria-label="Tightness score against strength"] circle').count();
    check(sc === rows.filter((r) => Number.isFinite(r.rmv)).length, 'Scatter drawer plots every name on the list', { sc });
    await page.screenshot({ path: path.join(out, 'v2_drawer_scatter_1600.png') });
    await open('F2-D-SCATTER');

    await open('F2-D-VALUES');
    const vals = await page.locator('[data-el=F2-D-VALUES] .f2-values ol li').count();
    check(vals === P.ranked, 'Read all values: one line per ranked industry', { vals });
    await open('F2-D-VALUES');
    await open('F2-D-HOW');
    const how = await page.locator('[data-el=F2-D-HOW] .fl-howto').allInnerTexts();
    check(how.length === 2 && how[0].includes('darker rust block') && how[1].startsWith('Coiling = daily range has shrunk'), 'How to read keeps the v1 text and the full v1 explainer');
    await open('F2-D-HOW');

    check(errors.length === 0, 'No page errors at 1600', errors);

    // 390
    const m = await browser.newContext({ viewport: { width: 390, height: 844 } }); const mp = await m.newPage();
    mp.on('pageerror', (er) => errors.push(er.message));
    await mp.goto(`${BASE}/?desk=classic#flow`); await mp.locator('[data-el=F2-GROUPS] li[data-ind]').first().waitFor({ timeout: 30000 }); await mp.waitForTimeout(600);
    const mob = await mp.evaluate(() => ({ sw: document.documentElement.scrollWidth, cells: document.querySelectorAll('[data-el=F2-BAND] [data-ribbon] .sr-cell').length, order: [...document.querySelectorAll('main.f2 [data-el]')].map((e) => e.dataset.el).filter((x) => /^F2-(BAND|HERO|STACK|B1|B2)$/.test(x)) }));
    check(mob.sw <= 390, 'No horizontal overflow at 390', mob);
    check(mob.cells === 40, 'Ribbon: 40 cells at 390', mob.cells);
    check(mob.order.join() === 'F2-BAND,F2-HERO,F2-STACK,F2-B1,F2-B2', '390 stacking order: band, hero, bar, block 1, block 2', mob.order);
    await mp.screenshot({ path: path.join(out, 'v2_verify_390_full.png'), fullPage: true });
    await m.close();
    check(errors.length === 0, 'No page errors at 390', errors);
  } catch (err) {
    check(false, 'FATAL ' + String(err.message || err).split('\n')[0].slice(0, 400));
  } finally {
    await ctx.close().catch(() => {});
  }
  const pass = checks.every((c) => c.pass);
  fs.writeFileSync(path.join(out, 'v2_interaction_checks.json'), JSON.stringify({ pass, count: checks.length, passed: checks.filter((c) => c.pass).length, payload: P, checks }, null, 2));
  console.log(checks.map((c) => `${c.pass ? 'PASS' : 'FAIL'}  ${c.message}${c.pass ? '' : '  ' + JSON.stringify(c.details ?? '').slice(0, 300)}`).join('\n'));
  console.log(`${checks.filter((c) => c.pass).length} of ${checks.length} checks pass`);
  process.exit(pass ? 0 : 1);
})();
