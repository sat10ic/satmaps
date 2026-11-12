// MAP v2 verifier (overhaul v2, 8 Nov 2026). Element manifest from design/ux_overhaul/briefs/V2_MAP_2026-11.md section 7.
// Usage: UX_BASE=http://127.0.0.1:5226 [UX_CDP=http://127.0.0.1:9251] [UX_OUT=v2_r91_verify.json | /abs/path.json] node tools/ux_overhaul/verify_map.cjs
// 12 Nov: every #map visit pins the classic look (?desk=classic); the clean look has its own verifier (verify_map_clean.cjs). UX_OUT may be absolute.
// Read-only against the app; writes design/screens/overhaul/map/<UX_OUT> (default v2_interaction_checks.json; v1 r* files untouched).
// 9 Nov: runs on Windows and Linux (Playwright from PLAYWRIGHT_PATH, the local install, the Windows npm path or /opt/node22); launches its own Chromium when UX_CDP is not set.
const { verifyCoherence } = require('./coherence_verify.cjs');
const { chromium } = (() => { for (const m of [process.env.PLAYWRIGHT_PATH, 'playwright', 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright', '/opt/node22/lib/node_modules/playwright']) { if (!m) continue; try { return require(m); } catch {} } throw new Error('playwright not found: set PLAYWRIGHT_PATH'); })();
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/map');
const data = path.join(root, 'web/public/data');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5197';
const checks = [];
const check = (ok, message, details) => { checks.push({ pass: !!ok, message, details }); };
const J = (f) => JSON.parse(fs.readFileSync(path.join(data, f), 'utf8'));

// words on the face: visible text in main.m2 outside hovers, svg, chart labels, closed drawers and the shared footer (same counter as COMMAND / TONIGHT v2)
function faceWords() {
  const main = document.querySelector('main.m2'); if (!main) return { words: -1 };
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  let n = 0; const parts = [];
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const el = t.parentElement; const s = t.textContent.trim(); if (!s || !el) continue;
    if (el.closest('svg,[data-chart-label],.hover-card,[role=tooltip],.lf-tm,.m2-footer')) continue;
    const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const w = s.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length; n += w; parts.push(s);
  }
  return { words: n, parts };
}

(async () => {
  const edge = J('edge.json'), ds = J('decision_strip.json');
  const browser = process.env.UX_CDP ? await chromium.connectOverCDP(process.env.UX_CDP) : await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', (e) => errors.push(e.message));
  try {
    await page.goto(`${BASE}/?desk=classic#map`);
    await page.locator('[data-el=M2-B1] .lf-tm-tile').first().waitFor({ timeout: 30000 });
    await page.locator('[data-el=M2-SEC] .m2-rdot[data-sector]').first().waitFor({ timeout: 30000 });
    await page.locator('[data-el=M2-BAND] [data-ribbon]').waitFor({ timeout: 30000 });

    // band
    const eff = ds.state.effective_state ?? ds.state.small_mid_state;
    const mood = { EXPANDING: 'sunny', CHOPPY: 'bumpy', CHOP: 'bumpy', FLUSH: 'stormy' }[eff];
    const head = await page.locator('[data-el=M2-HEAD-SMALL]').innerText();
    check(head.includes(`Mood: ${mood}`) && head.includes('small and mid'), 'Band headline = effective state in mood words', { head, eff });
    check(await page.locator('[data-el=M2-BAND] .sr-cell').count() === 120, 'Ribbon has 120 cells at 1600');
    check(await page.locator('[data-el=M2-BAND] .sr-cell.is-today').count() === 1, 'Ribbon outlines today once');
    const large = await page.locator('[data-el=M2-HEAD-LARGE]').innerText();
    check(!/\bbounce\b/i.test(large), 'Large-cap line has no jargon phase word', large);

    // hero + status
    const hero = await page.locator('[data-el=M2-HERO]').innerText();
    check(hero.split(/\s+/).filter((w) => /[A-Za-z]/.test(w)).length <= 22 && /^(Money went to|No group)/.test(hero), 'Hero sentence <= 22 words from the largest blocks', hero);
    check(!/\blost\b/.test(hero), '9 Nov: the hero never calls a group a loser (no payload flat threshold; falls print as numbers)', hero);
    const heroTitle = await page.locator('[data-el=M2-HERO]').getAttribute('title');
    check(/Ranked by money moved/.test(heroTitle || '') && /stocks rose/.test(heroTitle || ''), 'Hero hover lists each block with its return and money (ranked by return × money)', heroTitle);
    // hero names = the largest money-moved rising and falling blocks at this level (recomputed from the value table)
    await page.locator('[data-el=M2-D-VALUES] summary').click(); await page.waitForTimeout(300);
    const vt = await page.locator('[data-el=M2-D-VALUES] table.mp-vt tbody tr').evaluateAll((trs) => trs.map((tr) => { const td = [...tr.querySelectorAll('td')].map((x) => x.textContent.trim()); return { n: td[0], v: parseFloat(td[2]), r: parseFloat(td[3]) }; }));
    await page.locator('[data-el=M2-D-VALUES] summary').click();
    const up = vt.filter((x) => x.r > 0).sort((a, b) => b.r * b.v - a.r * a.v)[0], dn = vt.filter((x) => x.r < 0).sort((a, b) => a.r * a.v - b.r * b.v)[0];
    check((!up || hero.includes(up.n)) && (!dn || hero.includes(dn.n)), 'Hero names the biggest money mover up and down (1D, value table)', { up: up?.n, dn: dn?.n, hero });
    const verd = Object.values(edge.industries).map((t) => t.verdict[0]);
    const likes = verd.filter((v) => v === 'EDGE').length, watch = verd.filter((v) => v === 'WATCH').length;
    const st = page.locator('[data-el=M2-STATUS]');
    check((await st.getAttribute('data-edge')) === String(likes) && (await st.getAttribute('data-watch')) === String(watch), 'Status counts EDGE and WATCH from edge.json, unmerged', { likes, watch });
    const stText = await st.innerText();
    check(stText.includes(`likes ${likes}`) && stText.includes(`watches ${watch}`) && stText.includes(`in ${mood} markets`), 'Status names EDGE and WATCH and carries the mood verdict', stText);

    // block 1
    check(await page.locator('[data-el=M2-WIN] button').count() === 8, 'Window row has 8 windows');
    check(await page.locator('[data-el=M2-POP]').evaluate((d) => !d.open), 'Colour and grouping popover is closed by default');
    const tileFont = await page.locator('[data-el=M2-B1] .lf-tm-name').evaluateAll((els) => Math.min(...els.map((e) => parseFloat(getComputedStyle(e).fontSize))));
    check(tileFont >= 12, 'Tile labels are 12 px or larger', tileFont);
    const mapTx = await page.locator('[data-el=M2-B1] .mp-map').evaluate((e) => getComputedStyle(e).transform);
    check(mapTx === 'none', 'Treemap is not scaled', mapTx);

    // block 2 (9 Nov redesign): sector rotation map, x = 20-session lead, y = 5-session lead over the Nifty 500
    const dots = await page.locator('[data-el=M2-SEC] .m2-rdot').evaluateAll((els) => els.map((e) => ({ s: e.dataset.sector, x: +e.dataset.x, y: +e.dataset.y, q: e.dataset.quad, tail: +e.dataset.tail, r: +e.dataset.r })));
    const L = edge.idx.market.length, k = 20, M = edge.idx.market;
    const lead = (s, kk, end = L - 1) => ((1 + s[end] / 100) / (1 + s[end - kk] / 100) - (1 + M[end] / 100) / (1 + M[end - kk] / 100)) * 100;
    const secs = Object.keys(edge.idx.sectors).filter((x) => !x.startsWith('('));
    check(dots.length === secs.length && dots.length >= 10, 'One dot per mapped sector', { page: dots.length, payload: secs.length });
    check(dots.every((d) => Math.abs(lead(edge.idx.sectors[d.s], 20) - d.x) < 0.001 && Math.abs(lead(edge.idx.sectors[d.s], 5) - d.y) < 0.001), 'Every dot: x = 20-session lead, y = 5-session lead (edge.json idx, sector vs market)', dots.map((d) => `${d.s} ${d.x.toFixed(2)},${d.y.toFixed(2)}`));
    const qOf = (x, y) => (x > 0 ? (y > 0 ? 'lead' : 'fade') : y > 0 ? 'new' : 'lag');
    check(dots.every((d) => d.q === qOf(d.x, d.y)), 'Every dot sits in the quadrant its two leads name (same rule as mapLeadWord)');
    check(dots.every((d) => d.tail === 4), 'Every dot has a 3-session tail (4 points) from real per-session idx history', dots.map((d) => d.tail));
    const qn = await page.locator('[data-el=M2-SEC] [data-quad-name]').evaluateAll((els) => els.map((e) => e.textContent));
    check(qn.length === 4 && new Set(qn).size === 4, 'Quadrant names printed once each', qn);
    const b2text = await page.locator('[data-el=M2-B2]').innerText();
    check((b2text.match(/still lagging/g) || []).length === 1, 'Block 2 says "still lagging" once (was 8 times)', (b2text.match(/still lagging/g) || []).length);
    const labs = await page.locator('[data-el=M2-SEC] .m2-rlab').evaluateAll((els) => els.map((e) => { const r = e.getBoundingClientRect(); return { t: e.textContent, x: r.x, y: r.y, w: r.width, h: r.height }; }));
    const ov2 = []; for (let a = 0; a < labs.length; a++) for (let b = a + 1; b < labs.length; b++) { const A = labs[a], B = labs[b]; const o = Math.max(0, Math.min(A.x + A.w, B.x + B.w) - Math.max(A.x, B.x)) * Math.max(0, Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y)); if (o > 4) ov2.push(`${A.t}/${B.t} ${o.toFixed(0)}`); }
    check(labs.length === dots.length && ov2.length === 0, 'Every sector dot is labelled and no two labels overlap', ov2);
    const money = new Map(); for (const r of J('today_slice.json').rows) { if (!r.sector || r.sector.startsWith('(') || !r.ind || r.ind.startsWith('(') || !(r.adtvCr > 0)) continue; money.set(r.sector, (money.get(r.sector) || 0) + r.adtvCr); }
    const byR = [...dots].sort((a, b) => b.r - a.r), byM = [...dots].sort((a, b) => (money.get(b.s) || 0) - (money.get(a.s) || 0));
    check(byR[0].s === byM[0].s, 'Biggest dot = most money traded a day (today_slice rows adtvCr)', { dot: byR[0].s, money: byM[0].s });
    // block 3: industry rank slope (20 sessions back, not the series start)
    const ind = await page.locator('[data-el=M2-IND] li.m2-irow').evaluateAll((els) => els.map((e) => ({ n: e.dataset.ind, from: +e.dataset.from, mid: +e.dataset.mid, now: +e.dataset.now })));
    check(ind.length === 8, 'Rank slope shows the top 8 climbers', ind.length);
    check(ind.every((r) => { const t = edge.industries[r.n]; const R = t.rank, M = R.length; return R[M - 21] === r.from && R[M - 6] === r.mid && R[M - 1] === r.now && edge.phase.industries[r.n].rk20 === r.from - r.now; }), 'Rank slope points equal edge.json rank[L-21], rank[L-6], rank[L-1] (= phase rk20)', ind);
    check(ind.every((r, i) => i === 0 || (ind[i - 1].from - ind[i - 1].now) >= (r.from - r.now)), 'Rank slope sorted by places climbed');

    // block 4: phase shift
    const total = +(await page.locator('[data-el=M2-PH]').getAttribute('data-total'));
    const sum = async (w) => (await page.locator(`[data-el=M2-PH] [data-when=${w}] [data-count]`).evaluateAll((els) => els.map((e) => +e.dataset.count))).reduce((a, b) => a + b, 0);
    check(total > 0 && (await sum('wk')) === total && (await sum('now')) === total, 'Phase bars a week ago and now each sum to the same industries', { total });
    const P = Object.entries(edge.phase.industries).filter(([n, p]) => !n.startsWith('(') && !p.few && p.ph && p.phWk);
    check(P.length === total, 'Phase total equals edge.json industries with a phase both times', { page: total, payload: P.length });
    const mv = await page.locator('[data-el=M2-PH] .m2-move').count();
    check(mv >= 1 && mv <= 4, 'Phase moves drawn as swatch pairs on the face (1-4)', mv);

    // lists name their state; coherence gates
    const heads = await page.locator('main.m2 [data-rank-header]').allInnerTexts();
    check(/all states \(no per-mood data yet\)/.test(await page.locator('[data-el=M2-SCOPE]').innerText()), 'Treemap caption carries its scope words');
    check(heads.length >= 3 && heads.every((h) => /in this state · last \d+|all states \(no per-mood data yet\)/.test(h)), 'Every list prints its state tag', heads);
    await verifyCoherence(page, 'map', (ok, m, d) => check(ok, 'coherence: ' + m, d));
    const ex = await page.locator('[data-el=M2-EXPLAIN]').innerText();
    check(ex.split(' · ').length === 3, 'Explainer is one line of three terms', ex);

    // drawers closed; each mounts its v1 body
    const dr = page.locator('[data-el=M2-DRAWERS] details');
    check(await dr.count() === 5 && (await dr.evaluateAll((els) => els.every((d) => !d.open))), 'Five drawers, all closed', await dr.count());
    for (const [el, sel] of [['M2-D-VALUES', 'table.mp-vt'], ['M2-D-LEAD', '[data-el=M2-SEC-BARS] [data-cell]'], ['M2-D-SECTORS', '.mp-smf'], ['M2-D-MOVES', '.mp-nl'], ['M2-D-SUB', '.lf-card, svg']]) {
      const d = page.locator(`[data-el=${el}]`); await d.locator('summary').click(); await page.waitForTimeout(300);
      check(await d.locator(sel).count() >= 1, `Drawer ${el} mounts its v1 component`, sel);
      if (el === 'M2-D-LEAD') { const rows = await d.locator('li.m2-srow').count(); check(rows === secs.length && (await d.locator('[data-cell]').count()) === 20 * rows, 'Drawer "Sector lead, 20 sessions" keeps the running-lead bars (20 per sector)', rows); check(/today vs index/.test(await d.innerText()), 'Drawer names its today column "today vs index" (not the map\'s plain return)'); }
      if (el === 'M2-D-SUB') { const h4 = await d.locator('h4').innerText(); check(/sub-industries/i.test(h4), 'Drawer "Sub-industries climbing" opens on sub-industries', h4);
        const deltas = await d.locator('svg text').evaluateAll((els) => els.map((e) => e.textContent.trim())); const dl = deltas.filter((t) => /^[▲▼]/.test(t)); check(dl.length > 0 && dl.every((t) => t.startsWith('▲')), 'Drawer climbs print ▲ (top 8 climbers)', dl);
        check((await d.locator('circle[fill*="signal"], circle[fill="#1f3bff"], circle[fill="var(--signal)"]').count()) === 0, 'No Electric Blue row in the drawer'); }
      await d.locator('summary').click();
    }

    const mvs = await page.locator('[data-el=M2-PH] .m2-move em').evaluateAll((els) => els.map((e) => ({ t: e.textContent, c: e.className })));
    check(mvs.every((m) => (m.c.includes('is-down') ? /^▼ slipped to/.test(m.t) : /^▲ rose to/.test(m.t))), 'Phase moves say their direction; rust only with "slipped"', mvs);
    check(await page.locator('[data-el=M2-B50] svg circle').count() === 1 && /\d+ in 100 above the 50-day average/.test(await page.locator('[data-el=M2-B50]').innerText()), 'Above-50 breadth is a dot strip on the face');
    check(new RegExp(`today, small and mid: ${mood}`).test(await page.locator('[data-el=M2-RIB-SMALL]').innerText()), 'Ribbon caption shows today\'s small and mid-cap mood beside the large-cap cells');
    const bands = await page.locator('[data-el=M2-B1] .lf-tm-band > span').evaluateAll((els) => els.map((e) => ({ t: e.textContent, clip: e.scrollWidth > e.clientWidth + 1 })));
    check(bands.length >= 10 && bands.every((b) => b.t && b.t.length >= 4 && !b.clip), 'Every sector band names itself, none clipped mid-word', bands);
    const stubs = await page.locator('[data-el=M2-B1] .lf-tm-name').evaluateAll((els) => els.map((e) => e.textContent).filter((t) => /…$/.test(t) && t.replace(/^[▲▼] /, '').length - 1 < 10));
    check(stubs.length === 0, 'No stub tile names (fewer than 10 letters before the ellipsis)', stubs);
    check(/\+N more/.test(await page.locator('[data-el=M2-TKEY]').innerText()), 'Key says what the hatched "+N more" tiles are');
    // grammar: no black header bars, no tables or chips on the face; blue law
    const blackBars = await page.evaluate(() => [...document.querySelectorAll('main.m2 h2, main.m2 h4, main.m2 summary, main.m2 .lf-tm-band')].filter((e) => { const c = getComputedStyle(e).backgroundColor; return c === 'rgb(0, 0, 0)' || c === 'rgb(17, 17, 17)' || c === 'rgb(10, 10, 10)'; }).length);
    check(blackBars === 0, 'No black header bars on the face', blackBars);
    check(await page.locator('main.m2 table').evaluateAll((els) => els.filter((e) => !e.closest('details:not([open])') && !e.closest('.mp-tip')).length) === 0, 'No table on the face');
    check(await page.locator('main.m2 .vt-chip, main.m2 .mp-nl-k, main.m2 .mp-crumbs').count() === 0, 'No chip rows or chip crumbs on the face');
    const fw = await page.evaluate(faceWords); check(fw.words > 0 && fw.words <= 180, 'Face words <= 180 (chart labels, svg, tiles, hovers, closed drawers, footer excluded)', fw);
    const vis = await page.evaluate(() => [...document.querySelectorAll('main.m2 section.m2-block')].map((b) => ({ block: b.dataset.el, svg: b.querySelectorAll('svg').length, tiles: b.querySelectorAll('.lf-tm-tile').length, bars: b.querySelectorAll('.m2-zbar,.m2-pbar,.sr-cell').length })));
    check(vis.length === 4 && vis.every((v) => v.svg + v.tiles + v.bars > 0), 'Every block has a visual', vis);
    const h = await page.evaluate(() => document.documentElement.scrollHeight); check(h <= 1000, 'Fits one 1000 px viewport at 1600', h);

    // interaction: a sector band drills in, Esc returns; an industry name opens the industry drawer
    await page.locator('[data-el=M2-B1] .lf-tm-band.is-click').first().click(); await page.waitForTimeout(300);
    const crumb = await page.locator('[data-el=M2-CAP] .m2-crumbs').innerText();
    check(/›/.test(crumb), 'Clicking a sector band drills into it', crumb);
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    check(!/›/.test(await page.locator('[data-el=M2-CAP] .m2-crumbs').innerText()), 'Esc returns to all sectors');
    await page.locator('[data-el=M2-IND] .m2-iname').first().click(); await page.waitForTimeout(400);
    check(await page.locator('.np-scrim [role=dialog]').count() === 1, 'An industry name opens its edge drawer');
    await page.keyboard.press('Escape'); await page.waitForTimeout(200);
    check(await page.locator('.np-scrim').count() === 0, 'Esc closes the drawer');

    // 390
    const p2 = await ctx.newPage(); await p2.setViewportSize({ width: 390, height: 900 });
    await p2.goto(`${BASE}/?desk=classic#map`); await p2.locator('[data-el=M2-B1] .lf-tm-tile').first().waitFor({ timeout: 30000 });
    await p2.waitForTimeout(800);
    check(await p2.locator('[data-el=M2-BAND] .sr-cell').count() === 40, '390: ribbon has 40 cells');
    const kinds = await p2.locator('[data-el=M2-B1] .lf-tm-band').allInnerTexts();
    check(kinds.length === 1 && /ALL SECTORS/i.test(kinds[0]), '390: treemap shows sector-level tiles only', kinds);
    check((await p2.locator('[data-el=M2-B1] .mp-map').evaluate((e) => getComputedStyle(e).transform)) === 'none', '390: treemap is not scaled');
    const ov = await p2.evaluate(() => [...document.querySelectorAll('main.m2 *')].filter((el) => { const cs = getComputedStyle(el); if (cs.display === 'none') return false; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary')?.contains(el)) return false; const r = el.getBoundingClientRect(); if (!r.width && !r.height) return false; return el.scrollWidth > el.clientWidth + 1 || r.right > innerWidth + 1; }).map((e) => e.className?.baseVal ?? e.className));
    check(ov.length === 0, '390: no overflow inside the MAP body', ov.slice(0, 10));
    const order = await p2.evaluate(() => ['M2-B1', 'M2-B2', 'M2-B3', 'M2-B4'].map((id) => document.querySelector(`[data-el=${id}]`)?.getBoundingClientRect().top ?? -1));
    check(order.every((y, i) => y > 0 && (i === 0 || y > order[i - 1])), '390: blocks stack 1 → 4', order);

    // missing payloads: plain sentences, never a blank page
    for (const [file, sel, re] of [['today_slice.json', '[data-el=M2-NODATA]', /could not load/], ['mood_calendar.json', '[data-el=M2-BAND]', /Mood history not built yet/]]) {
      const pm = await ctx.newPage(); const pe = []; pm.on('pageerror', (e) => pe.push(e.message)); await pm.setViewportSize({ width: 1600, height: 1000 });
      await pm.route(`**/${file}*`, (r) => r.abort()); await pm.goto(`${BASE}/?desk=classic#map`); await pm.waitForTimeout(4000);
      const txt = await pm.locator(sel).innerText().catch(() => '');
      check(re.test(txt) && pe.length === 0 && !/last 0 sessions/.test(await pm.locator('body').innerText()), `Missing ${file}: plain sentence, no page error, no "last 0 sessions"`, { txt: txt.slice(0, 120), pe });
      await pm.close();
    }
    // LAB › Retired still mounts
    await p2.goto(`${BASE}/#lab`, { waitUntil: 'domcontentloaded', timeout: 90000 });
    const outer = p2.locator('[data-el=LB2-RETIRED] > summary'); /* LAB v2 wraps every retired view in one closed drawer: open it first */
    if (await outer.count()) { await outer.first().waitFor({ timeout: 30000 }); await outer.first().click(); await p2.waitForTimeout(800); }
    const ret = p2.locator('summary', { hasText: 'Retired MAP views' });
    await ret.first().waitFor({ timeout: 30000 }); await ret.first().click(); await p2.waitForTimeout(1500);
    check(await p2.locator('.lb-retired .mp-panel').count() >= 1, 'LAB › Retired mounts the CLASSIC sector dot plot');
    check(errors.length === 0, 'No page errors', errors);
  } catch (e) {
    check(false, 'verifier crashed', String(e && e.stack || e));
  } finally { try { await ctx.close(); } catch {} if (!process.env.UX_CDP) { try { await browser.close(); } catch {} } }
  fs.writeFileSync(path.resolve(out, process.env.UX_OUT || 'v2_interaction_checks.json'), JSON.stringify(checks, null, 2));
  const fails = checks.filter((c) => !c.pass);
  console.log(`${checks.length - fails.length} of ${checks.length} PASS`);
  for (const f of fails) console.log('FAIL', f.message, JSON.stringify(f.details ?? '').slice(0, 300));
  process.exit(fails.length ? 1 : 0);
})();
