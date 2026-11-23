// FIVE-PAGE NAVIGATION, clean look (15 Nov 2026; owner decision 2, 14 Nov 2026). Checks: the clean masthead shows exactly five
// pages (Market, Funnel, Stock, Trade, Proof); every one of the 13 existing screens is reachable in one click as a sub-tab of its page
// and renders its existing root element (main[data-el=<root>]); every legacy hash (#desk ... #lab, #record, #compare, ?deskTab=)
// lands on the right screen with the right page and sub-tab highlighted, by direct load and by the back button; the empty hash lands on
// Tonight's read in the clean look and on DESK in the classic look; the new screens (#read, #stock, #stock/<SYM>, #paper) render;
// keyboard: pages and sub-tabs are links reachable with Tab and opened with Enter; the classic look shows the old 13-item grouped nav
// unchanged (labels, groups, order, current item) and no clean shell; no page error.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_nav5_clean.cjs
const { chromium } = require('playwright');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 400))); };
const PAGES = [['market', 'Market', ['market', 'today', 'map', 'radar', 'flow']], ['funnel', 'Funnel', ['read', 'desk', 'tonight', 'command', 'setups', 'ep', 'ipo']], ['stock', 'Stock', ['stock']], ['trade', 'Trade', ['holdings', 'journal']], ['proof', 'Proof', ['lab', 'paper']]];
const ROOT = { desk: 'DC', tonight: 'TN', market: 'MC', today: 'TC', map: 'PC', radar: 'RC', command: 'CC', flow: 'FC', ep: 'EC', ipo: 'IC', setups: 'SC', holdings: 'HC', lab: 'LC', read: 'RD', stock: 'ST', paper: 'PP', journal: 'TJ' };   // journal: Trade › Your trades (23 Nov 2026)
const LEGACY = ['desk', 'tonight', 'market', 'today', 'map', 'radar', 'command', 'flow', 'ep', 'ipo', 'setups', 'holdings', 'lab'];
const pageOf = (r) => PAGES.find((x) => x[2].includes(r));
const CLASSIC_GROUPS = [['routine', ['desk', 'tonight']], ['1 WEATHER', ['market', 'today', 'map', 'radar']], ['2 UNUSUAL', ['command', 'flow']], ['3 ENTRY', ['ep', 'ipo', 'setups']], ['4 MANAGE', ['holdings']], ['PROOF', ['lab']]];

(async () => {
  const b = await chromium.launch();
  const ctx = async (w = 1600) => { const c = await b.newContext({ viewport: { width: w, height: 1000 } }); const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e))); return { c, p, errs }; };
  const state = (p) => p.evaluate(() => ({ hash: location.hash, pages: [...document.querySelectorAll('.sn-mast .sn-page')].map((a) => [a.dataset.page, a.textContent.replace(/^\d/, '').trim()]),
    page: [...document.querySelectorAll('.sn-mast .sn-page[aria-current]')].map((a) => a.dataset.page), sub: [...document.querySelectorAll('.sn-mast [aria-current=page]')].map((a) => a.dataset.nav),
    subs: [...document.querySelectorAll('.sn-mast .sn-subnav .sn-tab')].map((a) => a.dataset.nav), roots: [...document.querySelectorAll('main[data-el]')].map((m) => m.dataset.el), classic: document.querySelectorAll('.sm-masthead').length }));
  const waitRoot = (p, r) => p.waitForSelector(`main[data-el=${ROOT[r]}]`, { timeout: 30000 }).catch(() => {});

  // ---- direct load of every route (13 legacy + 3 new): right screen, right page, right sub-tab
  { const { c, p, errs } = await ctx(); const bad = [];
    for (const r of [...LEGACY, 'read', 'stock', 'paper', 'journal']) {
      await p.goto(`${BASE}/?desk=clean#${r}`, { waitUntil: 'load' }); await waitRoot(p, r); const s = await state(p), pg = pageOf(r);
      if (!s.roots.includes(ROOT[r]) || s.page.join() !== pg[0] || s.sub.join() !== r || s.subs.join() !== pg[2].join() || s.classic !== 0) bad.push([r, s]);
      if (r === 'desk') check(s.pages.length === 5 && JSON.stringify(s.pages) === JSON.stringify(PAGES.map((x) => [x[0], x[1]])), 'clean masthead: exactly five pages, in order: Market, Funnel, Stock, Trade, Proof', s.pages);
    }
    check(bad.length === 0, 'every route (13 screens + read, stock, paper, journal) loaded by its hash renders its own root and highlights its page and sub-tab', bad.slice(0, 3));
    check(new Set(PAGES.flatMap((x) => x[2])).size === 17 && LEGACY.every((r) => PAGES.filter((x) => x[2].includes(r)).length === 1), 'all 13 existing screens placed, each in exactly one page', null);
    check(errs.length === 0, 'direct loads: no page error', errs.slice(0, 2)); await c.close(); }

  // ---- one click: from Tonight's read, every screen is page-click + sub-tab click; sub-tabs of the current page are one click
  for (const w of [1600, 390]) {
    const { c, p, errs } = await ctx(w); await p.goto(`${BASE}/?desk=clean#read`, { waitUntil: 'load' }); await waitRoot(p, 'read'); const bad = []; let oneClick = 0;
    for (const pg of PAGES) {
      await p.locator(`.sn-mast .sn-page[data-page=${pg[0]}]`).click(); await waitRoot(p, pg[2][0]);
      let s = await state(p); if (s.sub.join() !== pg[2][0] || s.page.join() !== pg[0] || !s.roots.includes(ROOT[pg[2][0]])) bad.push(['page', pg[0], s]);
      for (const r of pg[2]) { await p.locator(`.sn-mast .sn-tab[data-nav=${r}]`).click(); await waitRoot(p, r); s = await state(p);
        if (s.hash !== '#' + r || s.sub.join() !== r || s.page.join() !== pg[0] || !s.roots.includes(ROOT[r])) bad.push([r, s]); else oneClick++; }
    }
    check(bad.length === 0 && oneClick === 17, `${w}: each page opens its first screen; inside it every screen is one sub-tab click away (${oneClick} of 17)`, bad.slice(0, 3));
    const fit = await p.evaluate(() => { const n = document.querySelector('.sn-nav'), ps = [...document.querySelectorAll('.sn-page')].map((e) => e.getBoundingClientRect()); return { scroll: n.scrollWidth - n.clientWidth, rows: new Set(ps.map((r) => Math.round(r.top))).size, right: Math.max(...ps.map((r) => r.right)), ov: document.documentElement.scrollWidth - innerWidth }; });
    check(fit.scroll <= 0 && fit.rows === 1 && fit.right <= w && fit.ov <= 0, `${w}: the five pages fit one row without a sideways scroll; no page overflow`, fit);
    check(errs.length === 0, `${w}: clicking through: no page error`, errs.slice(0, 2)); await c.close();
  }

  // ---- legacy addresses: #record / #compare (LAB doors), ?deskTab=, empty hash, back button, #stock/<SYM>
  { const { c, p, errs } = await ctx();
    for (const [h, pgk, sub] of [['record', 'proof', 'lab'], ['compare', 'proof', 'lab']]) { await p.goto(`${BASE}/?desk=clean#${h}`, { waitUntil: 'load' }); await p.waitForSelector('.sn-mast', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(800); const s = await state(p);
      check(s.page.join() === pgk && s.sub.join() === sub && s.hash === '#' + h, `#${h} (a LAB door) highlights Proof › Lab`, s); }
    for (const t of ['stalk', 'rules', 'all']) { await p.goto(`${BASE}/?desk=clean&deskTab=${t}#desk`, { waitUntil: 'load' }); await waitRoot(p, 'desk'); await p.waitForTimeout(500);
      const s = await state(p), on = await p.evaluate(() => document.querySelector('[data-el=DC] .dc-grid')?.dataset.tab);
      check(s.page.join() === 'funnel' && s.sub.join() === 'desk' && on === t, `?deskTab=${t}#desk opens DESK on that section, Funnel › Desk highlighted`, [s.page, s.sub, on]); }
    await p.goto(`${BASE}/?desk=clean`, { waitUntil: 'load' }); await waitRoot(p, 'read'); let s = await state(p);
    check(s.roots.includes('RD') && s.page.join() === 'funnel' && s.sub.join() === 'read', 'clean look, no hash: lands on Tonight\'s read (Funnel)', s);
    await p.goto(`${BASE}/?desk=clean#nonsense`, { waitUntil: 'load' }); await waitRoot(p, 'read'); s = await state(p);
    check(s.roots.includes('RD') && s.sub.join() === 'read', 'clean look, unknown hash: lands on Tonight\'s read', s);
    /* design v3 preview (16 Nov 2026, main session: preview, not default): the landing above is unchanged; the masthead adds ONE item after the
       five pages, "Preview: new design" (#step/1); clicking it opens step 1 with the preview link current and no page current */
    await p.goto(`${BASE}/?desk=clean#map`, { waitUntil: 'load' }); await waitRoot(p, 'map');
    const pv = await p.evaluate(() => { const m = document.querySelector('.sn-mast'), a = m?.querySelector('.sn-preview'), pg = [...m.querySelectorAll('.sn-page')];
      return { n: m.querySelectorAll('.sn-preview').length, text: a?.textContent, href: a?.getAttribute('href'), cur: a?.getAttribute('aria-current'), after: !!a && pg.every((e) => e.compareDocumentPosition(a) & 4), pages: pg.length, tonight: m.querySelectorAll('.sn-tonight, .sn-all').length }; });
    check(pv.n === 1 && pv.text === 'Preview: new design' && pv.href === '#step/1' && pv.cur === null && pv.after && pv.pages === 5 && pv.tonight === 0, 'clean masthead: the five pages, then one added item "Preview: new design" (#step/1), not current on a page', pv);
    await p.locator('.sn-mast .sn-preview').click(); await p.waitForSelector('main[data-el=STEP][data-step="1"]', { timeout: 20000 }).catch(() => {});
    const pv2 = await p.evaluate(() => ({ hash: location.hash, step: document.querySelector('main[data-el=STEP]')?.dataset.step, cur: document.querySelector('.sn-mast .sn-preview')?.getAttribute('aria-current'), pageCur: document.querySelectorAll('.sn-mast .sn-page[aria-current]').length }));
    check(pv2.hash === '#step/1' && pv2.step === '1' && pv2.cur === 'true' && pv2.pageCur === 0, 'clicking "Preview: new design" opens step 1; the preview link current, no page current', pv2);
    await p.goto(`${BASE}/?desk=clean#map`, { waitUntil: 'load' }); await waitRoot(p, 'map'); await p.locator('.sn-mast .sn-page[data-page=proof]').click(); await waitRoot(p, 'lab');
    await p.goBack(); await waitRoot(p, 'map'); s = await state(p);
    check(s.hash === '#map' && s.roots.includes('PC') && s.page.join() === 'market' && s.sub.join() === 'map', 'back button returns to the previous screen with its page and sub-tab highlighted', s);
    await p.goto(`${BASE}/?desk=clean#stock/FIEMIND`, { waitUntil: 'load' }); await waitRoot(p, 'stock'); await p.waitForSelector('[data-el=ST] [data-el=RD-BAND][data-playbook]', { timeout: 30000 }).catch(() => {});
    const st = await p.evaluate(() => ({ sym: document.querySelector('main[data-el=ST]')?.dataset.sym, band: document.querySelector('[data-el=ST] [data-el=RD-BAND]')?.dataset.sym, card: document.querySelector('[data-el=ST-CARD]')?.dataset.sym, page: document.querySelector('.sn-page[aria-current]')?.dataset.page }));
    check(st.sym === 'FIEMIND' && st.band === 'FIEMIND' && st.card === 'FIEMIND' && st.page === 'stock', '#stock/<SYM> opens the workbench on that stock: read band and the stock card', st);
    await p.fill('#st-q', 'ANURAS'); await p.press('#st-q', 'Enter'); await p.waitForSelector('[data-el=ST] [data-el=RD-BAND][data-sym=ANURAS]', { timeout: 20000 }).catch(() => {});
    check(await p.evaluate(() => location.hash === '#stock/ANURAS' && document.querySelector('[data-el=ST-CARD]')?.dataset.sym === 'ANURAS'), 'the symbol search opens another stock and keeps it in the address', await p.evaluate(() => location.hash));
    await p.waitForSelector('[data-el=ST-CARD] .sm-drawer', { timeout: 30000 }).catch(() => {});
    check((await p.locator('[data-el=ST-CARD] .sm-drawer').count()) === 1, 'the workbench hosts the existing stock card (EdgeStockDrawer) inline', null);
    check(errs.length === 0, 'legacy addresses: no page error', errs.slice(0, 2)); await c.close(); }

  // ---- keyboard: Tab reaches the pages and the sub-tabs; Enter opens them
  { const { c, p, errs } = await ctx(); await p.goto(`${BASE}/?desk=clean#read`, { waitUntil: 'load' }); await waitRoot(p, 'read');
    const seen = []; for (let i = 0; i < 25; i++) { await p.keyboard.press('Tab'); const f = await p.evaluate(() => { const e = document.activeElement; return e?.classList.contains('sn-page') ? 'page:' + e.dataset.page : e?.classList.contains('sn-tab') ? 'tab:' + e.dataset.nav : null; }); if (f) seen.push(f); }
    check(PAGES.every((x) => seen.includes('page:' + x[0])) && PAGES[1][2].every((r) => seen.includes('tab:' + r)), 'keyboard: Tab reaches the five pages and every sub-tab of the current page', seen);
    await p.focus('.sn-mast .sn-page[data-page=trade]'); await p.keyboard.press('Enter'); await waitRoot(p, 'holdings'); let s = await state(p);
    check(s.page.join() === 'trade' && s.roots.includes('HC'), 'keyboard: Enter on a page opens it', s);
    await p.focus('.sn-mast .sn-page[data-page=market]'); await p.keyboard.press('Enter'); await waitRoot(p, 'market'); await p.focus('.sn-mast .sn-tab[data-nav=flow]'); await p.keyboard.press('Enter'); await waitRoot(p, 'flow'); s = await state(p);
    check(s.sub.join() === 'flow' && s.roots.includes('FC'), 'keyboard: Enter on a sub-tab opens it', s);
    check(errs.length === 0, 'keyboard: no page error', errs.slice(0, 2)); await c.close(); }

  // ---- classic look: old nav unchanged
  { const { c, p, errs } = await ctx(); const bad = [];
    for (const r of LEGACY) { await p.goto(`${BASE}/?desk=classic#${r}`, { waitUntil: 'load' }); await p.waitForSelector('.sm-masthead', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(400);
      const s = await p.evaluate(() => ({ groups: [...document.querySelectorAll('.sm-masthead .sm-grp')].map((g) => [g.querySelector('.sm-stage').textContent, [...g.querySelectorAll('a[data-nav]')].map((a) => a.dataset.nav)]), labels: [...document.querySelectorAll('.sm-masthead a[data-nav]')].map((a) => a.textContent),
        cur: [...document.querySelectorAll('.sm-masthead a.is-selected')].map((a) => a.dataset.nav), clean: document.querySelectorAll('.sn-mast, .sn-page').length }));
      if (JSON.stringify(s.groups) !== JSON.stringify(CLASSIC_GROUPS) || s.labels.join() !== 'DESK,TONIGHT,MARKET,TODAY,MAP,RADAR,COMMAND,FLOW,EP,IPO,SETUPS,HOLDINGS,LAB' || s.cur.join() !== r || s.clean !== 0) bad.push([r, s]); }
    check(bad.length === 0, 'classic look: the old 13-item nav in its 6 groups on every screen, the route current, no clean shell', bad.slice(0, 2));
    await p.goto(`${BASE}/?desk=classic`, { waitUntil: 'load' }); await p.waitForSelector('.sm-masthead', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(500);
    check(await p.evaluate(() => !!document.querySelector('[data-desk="1"]') && document.querySelector('.sm-masthead a.is-selected')?.dataset.nav === 'desk'), 'classic look, no hash: still lands on DESK', null);
    await p.goto(`${BASE}/?desk=classic#read`, { waitUntil: 'load' }); await p.waitForSelector('.sm-masthead', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(500);
    check(await p.evaluate(() => !!document.querySelector('[data-desk="1"]') && !document.querySelector('main[data-el=RD]')), 'classic look, #read (a clean-only screen): opens DESK', null);
    check(errs.length === 0, 'classic: no page error', errs.slice(0, 2)); await c.close(); }

  await b.close();
  console.log(`\n${pass} of ${pass + fail} PASS`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
