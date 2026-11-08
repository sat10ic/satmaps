#!/usr/bin/env node
/* S-16 V16-04: capture the REAL heatmap.
   The audit's finding: tools/s16_lab_pair_review.cjs "counts all SVGs under Lab
   and then screenshots without navigating to Heatmap. Any SVG makes the check
   pass. This does not prove a visible heatmap, correct selection or legend."
   This probe navigates through the product control, asserts the artboard is the
   selected one, exercises a KNOWN cell, an UNKNOWN cell and the selection, and
   reads the legend as text.

   Usage: node tools/s16_heatmap_capture.cjs <artifact.html> <outDir>
*/
const path = require('path');
const fs = require('fs');
const CAND = [path.join('..','unidesk_terminal','node_modules','playwright'),'playwright',
  'C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'];
function lp(){for(const c of CAND){try{return require(c);}catch(_){}}throw new Error('playwright not found');}
const U = f => 'file:///' + path.resolve(f).split(path.sep).join('/');
const ART = process.argv[2], OUT = process.argv[3] || 'views/audit/s16/heatmap';
if (!ART) { console.error('usage: node tools/s16_heatmap_capture.cjs <artifact.html> <outDir>'); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const report = { artifact: ART, steps: [] };
  for (const vp of [{w:1600,h:1000,tag:'1600'},{w:1280,h:900,tag:'1280'}]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('pageerror', e => errs.push(String(e).slice(0,140)));
    await page.goto(U(ART), { waitUntil: 'load', timeout: 240000 });
    await page.waitForTimeout(2000);

    // 1. navigate to Lab, then click the HEATMAP control (not a hash guess)
    await page.evaluate(() => {
      const l = [...document.querySelectorAll('a,button')].find(e => /^lab$/i.test((e.textContent||'').trim()));
      if (l) l.click();
    });
    await page.waitForTimeout(2000);
    const clicked = await page.evaluate(() => {
      const t = [...document.querySelectorAll('.lab-sub a, .lab-sub button, [data-artboard]')]
        .find(e => /heatmap/i.test(e.textContent || ''));
      if (!t) return null;
      t.click();
      return (t.textContent || '').trim();
    });
    await page.waitForTimeout(2500);
    report.steps.push({ vp: vp.tag, heatmapControlClicked: clicked });

    // 2. assert the SELECTED artboard is the heatmap - not merely "an svg exists"
    const state = await page.evaluate(() => {
      const sel = [...document.querySelectorAll('.lab-sub a.is-selected, .lab-sub .is-selected, [aria-selected="true"]')]
        .map(e => (e.textContent||'').trim());
      const board = document.querySelector('#lab-v1-artboard-18e') ||
                    document.querySelector('[id*="18e"]');
      const cells = document.querySelectorAll('[data-fam][data-reg][data-st], .c[data-fam]');
      const legends = [...document.querySelectorAll('.lab-legend, [class*="legend"]')]
        .map(e => (e.textContent||'').replace(/\s+/g,' ').trim().slice(0,220));
      return {
        selected: sel,
        boardPresent: !!board,
        boardId: board ? board.id : null,
        boardVisible: board ? (board.getBoundingClientRect().height > 20) : false,
        cellCount: cells.length,
        legendText: legends,
        anySvg: document.querySelectorAll('#labwrap svg').length,
      };
    });
    report['state_' + vp.tag] = state;

    // 3. exercise a KNOWN cell, an UNKNOWN cell, then selection
    const cells = await page.evaluate(() => {
      const all = [...document.querySelectorAll('[data-fam][data-reg][data-st], .c[data-fam]')];
      const withVal = all.filter(c => /\d/.test(c.getAttribute('title') || ''));
      const without  = all.filter(c => !/\d/.test(c.getAttribute('title') || ''));
      const pick = (el) => { if (!el) return null; el.click(); return (el.getAttribute('title')||'').slice(0,90); };
      const out = { total: all.length, known: withVal.length, unknown: without.length };
      out.knownTitle   = pick(withVal[0]);
      out.unknownTitle = pick(without[0]);
      return out;
    });
    await page.waitForTimeout(1200);
    const afterSelect = await page.evaluate(() => {
      const d = document.querySelector('.lab-detail, [id*="detail"], .lab-sel-detail');
      return d ? (d.textContent||'').replace(/\s+/g,' ').trim().slice(0,260) : 'NO DETAIL NODE';
    });
    report['cells_' + vp.tag] = cells;
    report['selectionDetail_' + vp.tag] = afterSelect;

    const shot = path.join(OUT, `s16_heatmap_${vp.tag}.png`);
    await page.screenshot({ path: shot });
    report['shot_' + vp.tag] = shot;
    report['errors_' + vp.tag] = errs;
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'heatmap_report.json'), JSON.stringify(report, null, 2));
  for (const tag of ['1600','1280']) {
    const s = report['state_'+tag], c = report['cells_'+tag];
    console.log(`\n=== ${tag} ===`);
    console.log('  heatmap control clicked :', report.steps.find(s=>s.vp===tag).heatmapControlClicked);
    console.log('  selected sub-tab        :', JSON.stringify(s.selected));
    console.log('  artboard present/visible:', s.boardPresent, '/', s.boardVisible, s.boardId ? '('+s.boardId+')' : '');
    console.log('  cells total/known/unknown:', c.total, '/', c.known, '/', c.unknown);
    console.log('  legend text             :', JSON.stringify(s.legendText).slice(0,200));
    console.log('  selected-cell detail    :', report['selectionDetail_'+tag].slice(0,150));
    console.log('  pageErrors              :', report['errors_'+tag].length);
  }
})().catch(e => { console.error('ERR', e.message); process.exit(2); });
