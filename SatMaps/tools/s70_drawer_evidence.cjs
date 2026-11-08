#!/usr/bin/env node
/* S-70 V70-06: capture a REAL stock drawer with the Analyst row.
   Audit finding, still open: "s70_product_drawer_row_1600.png shows TODAY without
   an open drawer. The report's drawer assertion only records 'Assistant no
   proposal for this name in this briefing'. DOM presence is not visual evidence of
   placement under PLAN or preservation of the chart."
   Required: open a real stock drawer, capture chart + PLAN + Assistant row together,
   plus a fixture whose proposal MATCHES the open symbol so the row shows a verdict
   and its Accept/Dismiss actions, and capture Health and journal placement.

   Usage: node tools/s70_drawer_evidence.cjs <artifact.html> <outDir>
*/
const path = require('path'); const fs = require('fs');
const CAND = [path.join('..','unidesk_terminal','node_modules','playwright'),'playwright',
  'C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'];
function lp(){for(const c of CAND){try{return require(c);}catch(_){}}throw new Error('playwright not found');}
const U = f => 'file:///' + path.resolve(f).split(path.sep).join('/');
const ART = process.argv[2], OUT = process.argv[3] || 'views/audit/s70/drawer';
const FIX = process.argv[4] || 'tools/s70_fixtures.json';
if (!ART) { console.error('usage: node tools/s70_drawer_evidence.cjs <artifact.html> <outDir> [fixtures]'); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });
const FX = JSON.parse(fs.readFileSync(FIX, 'utf8'));

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const report = { artifact: ART, cases: [], pageErrors: [] };

  for (const vp of [{w:1600,h:1000,tag:'1600'},{w:1280,h:900,tag:'1280'}]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    const page = await ctx.newPage();
    page.on('pageerror', e => report.pageErrors.push(String(e).slice(0,140)));
    await page.goto(U(ART), { waitUntil: 'load', timeout: 240000 });
    await page.waitForTimeout(3000);

    for (const [name, fixKey] of [['matching-proposal','ready'], ['no-proposal','off']]) {
      const info = await page.evaluate((doc) => {
        window.__SATMAPS_S69_PACK__ = doc.pack || null;
        window.__SATMAPS_S69_REPORT__ = doc.report || null;
        window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
        window.__SATMAPS_S70_OVERRIDE__ = doc.override || null;
        if (window.SatMapsAnalyst && window.SatMapsAnalyst.boot) window.SatMapsAnalyst.boot();
        // pick a symbol that ACTUALLY has a proposal, so the row can show a verdict
        const rep = doc.report || {};
        const props = Array.isArray(rep.proposals) ? rep.proposals : [];
        const sym = props.length ? String(props[0].symbol) : null;
        if (sym && typeof openDrawer === 'function') openDrawer(sym);
        return { sym, proposals: props.length, wantedVerdict: props.length ? props[0].action : null };
      }, FX[fixKey]);

      await page.waitForTimeout(1800);
      // expand Details so the metric rows are inside the captured drawer
      await page.evaluate(() => { const d=document.querySelector('details.drawer-more'); if(d) d.open=true; });
      await page.waitForTimeout(600);

      const dom = await page.evaluate(() => {
        const drawer = document.getElementById('drawer');
        const dr = drawer ? drawer.getBoundingClientRect() : null;
        const row = document.querySelector('[data-role="analyst-drawer-row"]');
        // the FIRST match may be a zero-size hidden node; report the LARGEST
        // visible chart surface in the drawer so a 0x0 cannot pass as evidence
        const cands = [...document.querySelectorAll('#drawer canvas, #drawer svg, .drawer-chart, .ticket-viz, #d-canvas, .d-chart')]
          .map(n => { const r = n.getBoundingClientRect(); return { n, w: r.width, h: r.height }; })
          .filter(x => x.w > 0 && x.h > 0)
          .sort((a, b) => (b.w * b.h) - (a.w * a.h));
        const chart = cands.length ? cands[0].n : null;
        return {
          drawerOpen: !!(dr && dr.width > 100 && dr.height > 100),
          drawerBox: dr ? { w: Math.round(dr.width), h: Math.round(dr.height) } : null,
          symbol: (document.getElementById('d-symbol') || {}).textContent || null,
          chartPresent: !!chart,
          chartBox: chart ? { w: Math.round(chart.getBoundingClientRect().width), h: Math.round(chart.getBoundingClientRect().height) } : null,
          chartCandidates: document.querySelectorAll('#drawer canvas, #drawer svg, .drawer-chart, .ticket-viz, #d-canvas, .d-chart').length,
          analystRowText: row ? row.textContent.replace(/\s+/g,' ').trim().slice(0,220) : 'NO ROW',
          hasAccept: !!(row && row.querySelector('.an-btn-accept')),
          hasDismiss: !!(row && row.querySelector('.an-btn-dismiss')),
          rowParentIsPlan: !!(row && (row.previousElementSibling && /plan/i.test(row.previousElementSibling.id||''))),
          journalCount: (window.SatMapsAnalyst && window.SatMapsAnalyst.journal) ? window.SatMapsAnalyst.journal().length : null,
        };
      });
      const shot = path.join(OUT, `s70_drawer_${name}_${vp.tag}.png`);
      await page.screenshot({ path: shot });
      report.cases.push({ vp: vp.tag, name, fixture: fixKey, ...info, ...dom, shot: path.basename(shot) });
    }
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'drawer_evidence.json'), JSON.stringify(report, null, 2));
  for (const vp of ['1600','1280']) {
    console.log(`\n=== ${vp} ===`);
    for (const c of report.cases.filter(x => x.vp === vp)) {
      console.log(`  ${c.name.padEnd(18)} drawerOpen=${c.drawerOpen} sym=${c.symbol} chart=${c.chartPresent}` +
                  `${c.chartBox?` (${c.chartBox.w}x${c.chartBox.h})`:''} accept=${c.hasAccept} dismiss=${c.hasDismiss} underPlan=${c.rowParentIsPlan}`);
      console.log(`      row: ${c.analystRowText.slice(0,150)}`);
    }
  }
  console.log('\npageErrors:', report.pageErrors.length);
})().catch(e => { console.error('ERR', e.message); process.exit(2); });
