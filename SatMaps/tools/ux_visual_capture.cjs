#!/usr/bin/env node
/* Capture the surfaces changed in the 2026-10-06 UX pass, for a hash-bound
   visual audit. Vision is now trustworthy (auxiliary.vision pinned to the main
   model), so this produces paired evidence for the audit rather than geometry
   alone.

   Usage: node tools/ux_visual_capture.cjs <artifact.html> <outDir>
*/
const path = require('path');
const fs = require('fs');

const CANDIDATES = [
  path.join('..', 'unidesk_terminal', 'node_modules', 'playwright'),
  'playwright',
  'C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright',
];
function loadPW() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error('playwright not found');
}
const fileUrl = (f) => 'file:///' + path.resolve(f).split(path.sep).join('/');

const ART = process.argv[2];
const OUT = process.argv[3] || 'views/audit/ux_20261006';
if (!ART) { console.error('usage: node tools/ux_visual_capture.cjs <artifact.html> <outDir>'); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = loadPW();
  const browser = await chromium.launch();
  const report = { artifact: ART, shots: [], consoleErrors: [], pageErrors: [] };

  for (const vp of [{ w: 1600, h: 1000, tag: '1600' }, { w: 1280, h: 900, tag: '1280' }]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => report.pageErrors.push(String(e).slice(0, 160)));
    page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text().slice(0, 160)); });

    const t0 = Date.now();
    await page.goto(fileUrl(ART), { waitUntil: 'load', timeout: 240000 });
    const loadMs = Date.now() - t0;
    await page.waitForFunction(() => document.querySelectorAll('.card').length > 3, { timeout: 180000 })
      .catch(() => {});
    await page.waitForTimeout(2500);

    // 1. the card grid — this is where the metric column changed
    const cardShot = path.join(OUT, `ux_cards_${vp.tag}.png`);
    await page.screenshot({ path: cardShot });
    report.shots.push({ shot: cardShot, loadMs });

    // 2. read back the new cardmeta lines as TEXT (a metric that renders wrong
    //    still screenshots fine; only the DOM text proves the label)
    const metas = await page.evaluate(() => {
      const out = [];
      document.querySelectorAll('.card').forEach((c, i) => {
        if (i > 5) return;
        const name = (c.querySelector('.cardhead b') || {}).textContent || '?';
        const lines = [...c.querySelectorAll('.cardmeta .card-meta-line')]
          .map((s) => (s.querySelector('b') || {}).textContent + ' ' + (s.querySelector('span') || {}).textContent);
        out.push({ name, lines });
      });
      return out;
    });
    report['cards_' + vp.tag] = metas;

    // 3. the STOCK DRAWER — ADR Max + reactor history hosts (CARD-01/02).
    //    Clicking a `.card` is not enough: the card is the group/theme chip, and
    //    its drawer rows stay unpopulated until a real stock row is opened. The
    //    first probe showed every field as the placeholder em dash, which looked
    //    like a broken fix but was simply the wrong surface being opened.
    await page.evaluate(() => {
      const pick = () => {
        // a stock row: the cards grid row, or the drawer-open control
        const row = document.querySelector('.sc-card, [data-s], .stock-card, tr[data-s]');
        if (row) { row.click(); return true; }
        const act = document.querySelector('.card .sc-btn-watch, .card [role="button"], .card');
        if (act) { act.click(); return true; }
        return false;
      };
      pick();
    });
    await page.waitForTimeout(1200);
    // If a drawer exists, expand Details so the metric rows are actually rendered.
    await page.evaluate(() => {
      const d = document.querySelector('details.drawer-more');
      if (d) d.open = true;
      // Some builds gate the drawer behind an explicit per-row "expand chart".
      const ex = document.querySelector('[data-act="expand"], .sc-expand, .card .expand');
      if (ex) ex.click();
    });
    await page.waitForTimeout(1500);
    /* Drawer rows are populated by openDrawer(sym) only AFTER a stock row is
       actually selected. A theme-card click opens the shell without selecting a
       symbol, so every metric reads its placeholder "-" and the probe reports a
       false failure. Select a real row deterministically instead. */
    const picked = await page.evaluate(() => {
      const r = (window.DATA && DATA.rows || []).find((x) => x && x.adrmax !== null && x.adrmax !== undefined);
      if (!r || typeof openDrawer !== 'function') return null;
      openDrawer(r.s);
      return { sym: r.s, adrmax: r.adrmax };
    });
    report['drawerRow_' + vp.tag] = picked;
    await page.waitForTimeout(1200);
    const opened = await page.evaluate(() => {
      const dr = document.querySelector('.drawer, #drawer, .stock-drawer, [data-drawer]');
      return !!(dr && getComputedStyle(dr).display !== 'none' && dr.getBoundingClientRect().height > 40);
    });
    report['drawerOpened_' + vp.tag] = opened;
    const drawer = await page.evaluate(() => {
      const g = (id) => { const e = document.getElementById(id); return e ? (e.textContent || '').trim().slice(0, 80) : 'NO ELEMENT'; };
      const rows = [...document.querySelectorAll('.drawer-more .d-detail-row')]
        .map((r) => r.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean);
      return {
        adrmaxVisible: g('d-adrmax-visible'),
        reactorStrip: g('d-reactor-strip'),
        detailRows: rows.slice(0, 26),
      };
    });
    report['drawer_' + vp.tag] = drawer;
    const drawerShot = path.join(OUT, `ux_drawer_${vp.tag}.png`);
    await page.screenshot({ path: drawerShot });
    report.shots.push({ shot: drawerShot });

    await ctx.close();
  }

  await browser.close();
  fs.writeFileSync(path.join(OUT, 'capture_report.json'), JSON.stringify(report, null, 2));
  console.log('captures:', report.shots.length, '| pageErrors:', report.pageErrors.length, '| consoleErrors:', report.consoleErrors.length);
  console.log(JSON.stringify({ cards: report.cards_1600, drawer1600: report.drawer_1600 }, null, 1).slice(0, 2200));
})().catch((e) => { console.error('ERR', e.message); process.exit(2); });