// MAP verifier (UX overhaul brief 6). Usage: node tools/ux_overhaul/verify_map.cjs [--base http://127.0.0.1:9227] [--measure OUT.json]
// Read-only against the app: clicks controls and opens popovers and drawers, never writes data. Exit 1 when any check fails.
// --measure OUT.json writes words-on-face and visuals-on-face only (used for the r0 baseline and the face counts of each round).
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');

const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const argv = process.argv.slice(2);
let base = 'http://127.0.0.1:9227', measureOut = null, r0Path = null;
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--base') base = String(argv[++i]);
  else if (argv[i] === '--measure') measureOut = String(argv[++i]);
  else if (argv[i] === '--r0') r0Path = String(argv[++i]);
}
base = base.replace(/\/+$/, '');
const results = [];
const check = (name, ok, detail) => results.push({ name, ok: !!ok, detail: detail ?? '' });

// Runs in the page. Words on face: visible text under the map root, excluding masthead, hover cards, drawers, value table, footer.
// Visuals on face: the treemap (once) plus sizeable SVG charts, breadth underlines, hatch overlays, small-multiple panels, chart cards, state strip, tick histogram.
const FACE = () => {
  const root = document.querySelector('.sm-root.mp-root'); if (!root) return { words: -1, visuals: -1, kinds: {} };
  const skip = (el) => !!el.closest('.mast, nav, .hover-card, [role=tooltip], .mp-tip, .np-scrim, .sm-drawer, .mp-table, .sm-footer, .mp-more-body, title, desc');
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let words = 0; let n; const regions = {};
  while ((n = walker.nextNode())) {
    const el = n.parentElement; if (!el || skip(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const t = (n.textContent || '').trim(); if (t) { const w = t.split(/\s+/).length; words += w; const region = el.closest('.lf-tm') ? 'treemap' : el.closest('.mp-rail') ? 'rail' : el.closest('.mp-legend') ? 'legend' : el.closest('.mp-toolbar') ? 'toolbar' : el.closest('.mp-hero, .mp-status, .mp-state, .mp-explain') ? 'top' : 'other'; regions[region] = (regions[region] || 0) + w; }
  }
  const kinds = {};
  const vis = [...root.querySelectorAll('svg, .mp-ul, .mp-hatch, .mp-smf, .lf-card, .state-strip, .tn-hist')].filter((el) => {
    if (skip(el)) return false; const r = el.getBoundingClientRect(); return r.width >= 40 && r.height >= 8;
  });
  for (const el of vis) { const k = (el.getAttribute('class') || el.tagName).split(' ')[0]; kinds[k] = (kinds[k] || 0) + 1; }
  const tm = root.querySelector('.lf-tm') ? 1 : 0;
  return { words, visuals: tm + vis.length, kinds, regions };
};

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, headless: true });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    await page.goto(`${base}/#map`, { waitUntil: 'load', timeout: 60000 });
    await page.waitForSelector('.mp-root .lf-tm', { timeout: 45000 });
    await page.waitForTimeout(1200);
    const face = await page.evaluate(FACE);
    if (measureOut) {
      fs.writeFileSync(measureOut, JSON.stringify({ base, words: face.words, visuals: face.visuals, kinds: face.kinds, regions: face.regions, at: new Date().toISOString() }, null, 2));
      console.log(`words ${face.words} visuals ${face.visuals} ${JSON.stringify(face.kinds)}`);
      return;
    }

    // Hero: names the largest up and down blocks, with a window in words.
    const hero = (await page.textContent('.mp-hero')) ?? '';
    check('hero sentence present (22 px hero)', /Money went to|Nothing gained|No group/.test(hero), hero.slice(0, 160));
    check('hero names its window in words', /today|over \d|over 1 month|over 3 months|over 6 months|over 1 week|over 2 weeks/.test(hero), hero.slice(0, 80));
    const heroTitle = (await page.getAttribute('.mp-hero', 'title')) ?? '';
    check('hero hover states the basis', /money traded|weighted/.test(heroTitle), heroTitle.slice(0, 120));
    check('explainer line under hero defines money-weighted', /Money-weighted/.test((await page.textContent('.mp-explain')) ?? ''));

    // Stat tiles removed; facts sit in the state line and the status line.
    const tiles = await page.$$eval('.mp-root .sm-stat', (els) => els.length);
    check('no legacy stat tiles on the face', tiles === 0, `${tiles} tiles`);
    check('compact StateCard line present', !!(await page.$('.mp-root .state-card-compact')));
    const status = (await page.textContent('.mp-status')) ?? '';
    check('status line: money traded on the map (20-day average per day)', /traded on the map \(20-day average per day\)/.test(status), status.slice(0, 120));
    check('status line: edge engine likes count', /industr(y|ies) the edge engine likes/.test(status), status.slice(0, 160));

    // Controls: no NEW/CLASSIC toggle on the face; More filters popover holds the rest.
    const toggles = await page.$$eval('.mp-root button, .mp-root [role=button], .mp-root span', (els) => els.filter((e) => /^(NEW|CLASSIC)$/.test((e.textContent || '').trim()) && e.children.length === 0).length);
    check('no NEW/CLASSIC toggles on the face', toggles === 0, `${toggles}`);
    const more = await page.$('.mp-root details.mp-more summary');
    check('More filters popover exists', !!more);
    if (more) {
      await more.click(); await page.waitForTimeout(150);
      const body = await page.$$eval('.mp-more-body select, .mp-more-body input', (els) => els.length);
      check('More filters opens: find, theme, universe, minimum value', body >= 4, `${body} controls`);
      await more.click(); await page.waitForTimeout(150);
    }

    // Legend: words per colour mode; raw codes in hover (title).
    const legendText = async () => page.$eval('.mp-legend', (el) => { const c = el.cloneNode(true); c.querySelectorAll('.hover-card, [role=tooltip]').forEach((n) => n.remove()); return c.textContent || ''; });
    const clickColour = async (label) => { await page.locator('.mp-root .sm-seg[aria-label="Colour by"] span', { hasText: new RegExp(`^${label}$`) }).first().click(); await page.waitForTimeout(300); };
    await clickColour('Edge');
    let lg = await legendText();
    check('legend words for Edge colour', /edge engine likes/.test(lg) && /no edge/.test(lg) && /thin trading/.test(lg), lg.slice(0, 200));
    const edgeTitles = await page.$$eval('.mp-legend [title]', (els) => els.map((e) => e.getAttribute('title') || ''));
    check('raw edge codes live in hover titles', edgeTitles.some((t) => /EDGE|WAIT|NO EDGE/.test(t)), edgeTitles.slice(0, 3).join(' | '));
    await clickColour('Unusual activity');
    lg = await legendText();
    check('legend words for Unusual activity colour', /none/.test(lg) && /20%\+ surging/.test(lg) && /40%\+ surging/.test(lg), lg.slice(0, 200));
    await clickColour('Return');
    lg = await legendText();
    check('legend words for Return colour names window', /money-weighted return today/.test(lg), lg.slice(0, 160));
    check('legend keeps Nifty 500 with its window', /Nifty 500 today/.test(lg));
    check('unmapped note moved to hover', !/unmapped/.test(lg) && !!(await page.$('.mp-legend .hover-card')) && /unmapped/.test(await page.$eval('.mp-legend .hover-card', (e) => e.textContent || '')));

    // Rail: each panel has its question; the sector panel states its rank basis.
    const h4 = await page.$$eval('.mp-rail h4', (els) => els.map((e) => e.textContent || ''));
    check('rail: which sectors lead (one panel)', h4.filter((t) => /Which sectors lead/.test(t)).length === 1, h4.join(' | '));
    check('rail: what changed this week', h4.some((t) => /What changed this week/.test(t)));
    check('rail: which industries are rising', h4.some((t) => /Which industries are rising/.test(t)));
    const basis = (await page.textContent('.mp-lead')) ?? '';
    check('sector panel header states rank basis', /sorted by 1M/.test(basis), basis.slice(0, 80));

    // Tiles: a block head click zooms the map (crumbs change).
    const crumbsBefore = (await page.textContent('.mp-crumbs')) ?? '';
    const head = page.locator('.mp-root .lf-tm-band.is-click').first();
    await head.click({ force: true }).catch(() => {});
    await page.waitForTimeout(250);
    const crumbsAfter = (await page.textContent('.mp-crumbs')) ?? '';
    check('clicking a block head zooms the map', crumbsBefore !== crumbsAfter, `${crumbsBefore} -> ${crumbsAfter}`);
    await page.keyboard.press('Escape'); await page.waitForTimeout(150);

    // Sector dot plot is retired from the face.
    const dotPanels = await page.$$eval('.mp-root .mp-panel h4', (els) => els.filter((e) => /Which sectors lead/.test(e.textContent || '')).length);
    check('sector dot plot not on the face (one sector panel only)', dotPanels <= 1, `${dotPanels}`);
    check('READ ALL VALUES table present', !!(await page.$('.mp-table summary')));

    // Word budget and visuals.
    check('words on face <= 180', face.words >= 0 && face.words <= 180, `${face.words} words`);
    let r0v = null;
    if (r0Path && fs.existsSync(r0Path)) r0v = JSON.parse(fs.readFileSync(r0Path, 'utf8')).visuals;
    check('visuals on face not lower than r0', r0v == null || face.visuals >= r0v, `${face.visuals} vs r0 ${r0v}`);

    // Page errors on load.
    const errs = []; const ep = await ctx.newPage(); ep.on('pageerror', (e) => errs.push(String(e)));
    await ep.goto(`${base}/#map`, { waitUntil: 'load', timeout: 60000 }); await ep.waitForSelector('.mp-root .lf-tm', { timeout: 45000 });
    check('no page errors on load', errs.length === 0, errs.join(' | ').slice(0, 200));
    await ep.close();

    // 390: rail stacks below the map, map fits the width, no page horizontal scroll beyond the masthead.
    const mp = await ctx.newPage(); await mp.setViewportSize({ width: 390, height: 900 });
    await mp.goto(`${base}/#map`, { waitUntil: 'load', timeout: 60000 });
    await mp.waitForSelector('.mp-root .lf-tm', { timeout: 45000 }); await mp.waitForTimeout(800);
    const m390 = await mp.evaluate(() => {
      const rail = document.querySelector('.mp-rail'); const wr = document.querySelector('.mp-map-wrap')?.getBoundingClientRect();
      const rr = rail?.getBoundingClientRect();
      return { stacked: !!rr && !!wr && rr.top >= wr.bottom - 1, mapWidth: wr ? Math.round(wr.width) : null, docScroll: document.documentElement.scrollWidth };
    });
    check('390: rail stacks below the map', m390.stacked, JSON.stringify(m390));
    check('390: map fits the width (16 px gutters)', m390.mapWidth != null && m390.mapWidth <= 358, `${m390.mapWidth}`);
    check('390: no horizontal page scroll beyond masthead', m390.docScroll <= 430, `scrollWidth ${m390.docScroll}`);
    await mp.close();

    // LAB > Retired holds the MAP retired section.
    await page.goto(`${base}/#lab`, { waitUntil: 'load', timeout: 60000 }); await page.waitForTimeout(800);
    const labRetired = await page.$$eval('summary', (els) => els.some((e) => /Retired MAP views/.test(e.textContent || '')));
    check('LAB has Retired MAP views', labRetired);
  } catch (e) {
    check('verifier ran to completion', false, String(e).slice(0, 300));
  } finally {
    await browser.close();
  }
  if (measureOut) return;
  const pass = results.filter((r) => r.ok).length;
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.detail ? '  [' + r.detail + ']' : ''}`);
  console.log(`\n${pass} of ${results.length} PASS`);
  process.exitCode = pass === results.length ? 0 : 1;
})();

