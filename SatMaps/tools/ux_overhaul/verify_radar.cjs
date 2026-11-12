// RADAR verifier (UX overhaul brief 7). Usage: node tools/ux_overhaul/verify_radar.cjs [--base http://127.0.0.1:9228] [--measure OUT.json]
// Read-only against the app: opens drawers and closes them again; never writes data. Exit 1 when any check fails.
// --measure OUT.json writes words-on-face and visuals-on-face only (for each round's face counts).
// 12 Nov 2026: every #radar visit pins the classic look (?desk=classic); the clean look has its own verifier (verify_radar_clean.cjs).
// UX_BASE sets the base (--base still wins); UX_OUT=/abs/or/relative.json writes the check results. Runs on Windows and Linux.
const { chromium } = (() => { for (const m of [process.env.PLAYWRIGHT_PATH, 'playwright', 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright', '/opt/node22/lib/node_modules/playwright']) { if (!m) continue; try { return require(m); } catch {} } throw new Error('playwright not found: set PLAYWRIGHT_PATH'); })();
const fs = require('node:fs');

const WIN_EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const EXE = process.platform === 'win32' && fs.existsSync(WIN_EXE) ? WIN_EXE : undefined;
const argv = process.argv.slice(2);
let base = process.env.UX_BASE || 'http://127.0.0.1:9228', measureOut = null;
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--base') base = String(argv[++i]);
  else if (argv[i] === '--measure') measureOut = String(argv[++i]);
}
base = base.replace(/\/+$/, '');
const results = [];
const check = (name, ok, detail) => results.push({ name, ok: !!ok, detail: detail ?? '' });

// Words on face: visible text under the radar root, excluding masthead, closed drawers, hover cards, chart data labels (svg text) and the legend title attributes.
const FACE = () => {
  const root = document.querySelector('.rd-root'); if (!root) return { words: -1, visuals: -1, kinds: {} };
  const skip = (el) => !!el.closest('.mast, nav, svg, [data-chart-label], .hover-card, [role=tooltip], .sm-drawer, details:not([open]) > *:not(summary), summary');
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let words = 0, n;
  while ((n = walker.nextNode())) {
    const el = n.parentElement; if (!el || skip(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const t = (n.textContent || '').trim(); if (t) words += t.split(/\s+/).length;
  }
  // summaries of drawers count as words too (they are the face's labels)
  for (const s of root.querySelectorAll('details.rd-drawer > summary, details.rd-quiet > summary')) { const cs = getComputedStyle(s); if (cs.display !== 'none') words += (s.textContent || '').trim().split(/\s+/).filter(Boolean).length; }
  const kinds = {};
  const vis = [...root.querySelectorAll('svg, canvas, .viz-hs, .rt-heat, .rd-exr, .rd-kv .cm-tick')].filter((el) => {
    if (el.closest('details:not([open]) > *:not(summary)')) return false;
    const r = el.getBoundingClientRect(); return r.width >= 40 && r.height >= 8;
  });
  for (const el of vis) { const k = el.tagName.toLowerCase() + '.' + ((el.getAttribute('class') || '').split(' ')[0] || '-'); kinds[k] = (kinds[k] || 0) + 1; }
  return { words, visuals: vis.length, kinds };
};

(async () => {
  const browser = await chromium.launch(EXE ? { executablePath: EXE, headless: true } : { headless: true });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    await page.goto(`${base}/?desk=classic#radar`, { waitUntil: 'load', timeout: 60000 });
    await page.waitForSelector('.rd-root .rt-card', { timeout: 45000 });
    await page.waitForTimeout(1500);
    const radar = await page.evaluate(async () => (await fetch('/data/cluster_radar.json')).json());
    const subCount = radar.lenses.sub.groups.length;

    const face = await page.evaluate(FACE);
    if (measureOut) {
      fs.writeFileSync(measureOut, JSON.stringify({ base, words: face.words, visuals: face.visuals, kinds: face.kinds, at: new Date().toISOString() }, null, 2));
      console.log(`words ${face.words} visuals ${face.visuals} ${JSON.stringify(face.kinds)}`);
      return;
    }

    const hero = (await page.textContent('.rt-lead')) ?? '';
    check('hero sentence present (ThemeTells headline)', /theme|themes/.test(hero) && hero.length > 10, hero.slice(0, 120));
    check('hero stamp removed: no NOT YET PROVEN or UNTESTED text on the face', !/NOT YET PROVEN|UNTESTED|PROMISING/.test(await page.textContent('.rd-root')), '');
    const status = (await page.textContent('.rd-note')) ?? '';
    check('status word is Watch only (being tested)', status.trim() === 'Watch only (being tested)', status);
    const lensTitle = (await page.getAttribute('.sm-seg span:first-child', 'title')) ?? '';
    check(`lens tip reads the sub-industry count from data (${subCount})`, lensTitle.includes(`The ${subCount} ranked`) && !lensTitle.includes('87'), lensTitle);
    const toggles = await page.$$eval('.rd-root button, .rd-root [role=button], .rd-root span', (els) => els.filter((e) => getComputedStyle(e).display !== 'none' && /^(NEW|CLASSIC|DOT HEAT)$/.test((e.textContent || '').trim())).length);
    check('no NEW / CLASSIC / DOT HEAT toggles on the face', toggles === 0, `${toggles}`);
    const trendingChip = (await page.$$eval('.rt-b', (els) => els.map((e) => e.textContent || ''))).filter((t) => /TRENDING|ROLLING OVER|SILENT SURGE|EARLY ROTATION|FADE-PRONE/.test(t)).length;
    check('theme chips in plain words (no raw caps badge words)', trendingChip === 0, `${trendingChip}`);

    const drawers = await page.$$eval('.rd-root details.rd-drawer', (ds) => ds.map((d) => ({ open: d.open, s: (d.querySelector('summary')?.textContent || '').trim() })));
    check('four drawers on the face (heat strip, RRG, treemap, group detail)', drawers.length === 4, drawers.map((d) => d.s).join(' | '));
    check('all drawers closed by default', drawers.every((d) => !d.open), '');
    const quiet = await page.$$eval('.rd-root details.rd-quiet', (ds) => ds.map((d) => d.open));
    check('Quiet groups collapsed by default', quiet.length === 1 && quiet[0] === false, `${quiet.length} quiet section(s)`);
    const tmBefore = await page.$$eval('.rd-root .lf-tm', (els) => els.length);
    await page.click('.rd-root details.rd-tmc-drawer > summary');
    await page.waitForTimeout(300);
    const tmOpen = await page.$$eval('.rd-root .lf-tm', (els) => els.filter((e) => e.getBoundingClientRect().height > 0).length);
    check('treemap drawer opens and shows tiles', tmOpen >= 1, `tiles visible ${tmOpen} (before open ${tmBefore})`);
    await page.click('.rd-root details.rd-tmc-drawer > summary');
    const heatOpen = await page.evaluate(() => { const d = document.querySelector('.rd-root details.rd-heat-drawer'); if (!d) return null; d.querySelector('summary').click(); return d.open; });
    check('heat-strip drawer opens', heatOpen === true, String(heatOpen));
    await page.evaluate(() => { const d = document.querySelector('.rd-root details.rd-heat-drawer'); if (d && d.open) d.querySelector('summary').click(); });

    const constBubbles = await page.$$eval('.rd-root [data-el="RD-CONST"] circle', (els) => els.length);
    check('constellation draws circles (groups plotted)', constBubbles >= 10, `${constBubbles} circles, ${subCount} sub groups in lens`);
    check('constellation legend line present (green = rising)', /green = rising/.test(await page.textContent('.rd-legend-line')), '');
    check('older views pointer present', /Retired RADAR views/.test(await page.textContent('.rd-root')), '');

    const body = (await page.textContent('.rd-root')) ?? '';
    check('explainer line in body: money of groups defined (coherence rule 6)', /groups? move together|moving together|rising together/.test(body), '');
    check(`text budget on the face <= 180 words (counted ${face.words})`, face.words <= 180, `${face.words} words outside hovers, drawers and chart labels`);
    check(`visuals on the face (counted ${face.visuals}; r0 face: 9 by the same count rule)`, face.visuals >= 9, JSON.stringify(face.kinds));

    // 390 wide: charts re-flow, no page-level horizontal scroll
    await page.setViewportSize({ width: 390, height: 1000 });
    await page.reload({ waitUntil: 'load', timeout: 60000 });
    await page.waitForSelector('.rd-root .rt-card', { timeout: 45000 });
    await page.waitForTimeout(1200);
    const sw = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
    check('390: no page-level horizontal scroll', sw[0] <= sw[1], `scrollWidth ${sw[0]} / innerWidth ${sw[1]}`);
    const stacked = await page.evaluate(() => { const a = document.querySelector('.rd-seis-card')?.getBoundingClientRect(); const b = document.querySelector('.rd-life')?.getBoundingClientRect(); return !!a && !!b && b.top >= a.bottom - 2; });
    check('390: seismograph and lifecycle stacked, not side by side', stacked, '');

    const pass = results.filter((r) => r.ok).length;
    for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.detail ? '  [' + String(r.detail).slice(0, 140) + ']' : ''}`);
    console.log(`verify_radar: ${pass} of ${results.length} PASS`);
    if (process.env.UX_OUT) fs.writeFileSync(process.env.UX_OUT, JSON.stringify({ base, pass, total: results.length, results, at: new Date().toISOString() }, null, 2));
    process.exitCode = pass === results.length ? 0 : 1;
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error('verify_radar crashed:', e.message); process.exit(1); });