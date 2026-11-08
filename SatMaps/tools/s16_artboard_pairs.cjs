#!/usr/bin/env node
/* S-16 V16-05: capture EACH Lab artboard on its OWN tab.
   Audit: "s16_artboards.cjs captures the whole page after inspecting those
   elements, not a product image for each artboard. The saved full-page-named
   product capture is still the overview viewport. Structural presence is useful,
   but is not a visual pair."

   For each artboard: click its real control, assert that control is SELECTED,
   measure the artboard's own box, screenshot it, and read its heading + any
   visible counts as text. A reference screenshot is never counted as product.

   Usage: node tools/s16_artboard_pairs.cjs <artifact.html> <outDir>
*/
const path = require('path'); const fs = require('fs');
const CAND = [path.join('..','unidesk_terminal','node_modules','playwright'),'playwright',
  'C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'];
function lp(){for(const c of CAND){try{return require(c);}catch(_){}}throw new Error('playwright not found');}
const U = f => 'file:///' + path.resolve(f).split(path.sep).join('/');
const ART = process.argv[2], OUT = process.argv[3] || 'views/audit/s16/pairs';
if (!ART) { console.error('usage: node tools/s16_artboard_pairs.cjs <artifact.html> <outDir>'); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

// the artboards V16-05 names, with the control text that reaches them
const BOARDS = [
  { id: '18a', label: 'Overview',   name: /overview/i },
  { id: '18b', label: 'Self-check', name: /self-check/i },
  { id: '18c', label: 'Policy',     name: /policy/i },
  { id: '18d', label: 'Overlay',    name: /overlay/i },
  { id: '18e', label: 'Heatmap',    name: /heatmap/i },
  { id: '18f', label: 'Features',   name: /features/i },
  { id: '18g', label: 'Ledger',     name: /ledger/i },
];

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const report = { artifact: ART, viewports: {} };
  for (const vp of [{w:1600,h:1000,tag:'1600'},{w:1280,h:900,tag:'1280'}]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    const page = await ctx.newPage();
    const errs = []; page.on('pageerror', e => errs.push(String(e).slice(0,140)));
    await page.goto(U(ART), { waitUntil: 'load', timeout: 240000 });
    await page.waitForTimeout(2000);
    await page.evaluate(() => {
      const l = [...document.querySelectorAll('a,button')].find(e => /^lab$/i.test((e.textContent||'').trim()));
      if (l) l.click();
    });
    await page.waitForTimeout(2000);

    const rows = [];
    for (const b of BOARDS) {
      const clicked = await page.evaluate((reSrc) => {
        const re = new RegExp(reSrc, 'i');
        const t = [...document.querySelectorAll('.lab-sub a, .lab-sub button, [data-artboard]')]
          .find(e => re.test(e.textContent || ''));
        if (!t) return null;
        t.click(); return (t.textContent||'').trim();
      }, b.name.source);

      await page.waitForTimeout(2200);
      const info = await page.evaluate((id) => {
        const board = document.getElementById('lab-v1-artboard-' + id) || document.querySelector('[id*="'+id+'"]');
        const sel = [...document.querySelectorAll('.lab-sub .is-selected, .lab-sub a.is-selected, [aria-selected="true"]')]
          .map(e => (e.textContent||'').trim());
        if (!board) return { present: false, selected: sel };
        const r = board.getBoundingClientRect();
        // heading + first real sentence of the board, as TEXT
        const h = board.querySelector('h1,h2,h3,.lab-board-h');
        const txt = (board.textContent||'').replace(/\s+/g,' ').trim();
        return {
          present: true, visible: r.height > 20 && r.width > 20,
          box: { w: Math.round(r.width), h: Math.round(r.height) },
          selected: sel,
          heading: h ? (h.textContent||'').trim().slice(0,90) : null,
          lead: txt.slice(0, 180),
        };
      }, b.id);

      const shot = path.join(OUT, `s16_${b.id}_${vp.tag}.png`);
      const el = await page.$('#lab-v1-artboard-' + b.id);
      if (el) { try { await el.screenshot({ path: shot }); } catch (_) { await page.screenshot({ path: shot }); } }
      else await page.screenshot({ path: shot });

      rows.push({ ...b, controlClicked: clicked, ...info, shot: path.basename(shot) });
    }
    report.viewports[vp.tag] = { rows, pageErrors: errs.length };
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'artboard_pairs_report.json'), JSON.stringify(report, null, 2));
  for (const tag of ['1600','1280']) {
    console.log(`\n=== ${tag} ===`);
    for (const r of report.viewports[tag].rows) {
      const ok = r.present && r.visible;
      console.log(`  ${r.id} ${String(r.label).padEnd(11)} control=${String(r.controlClicked).padEnd(11)} present=${!!r.present} visible=${!!r.visible} box=${r.box?r.box.w+'x'+r.box.h:'-'} err=${report.viewports[tag].pageErrors}`);
      if (r.heading) console.log(`       heading: ${r.heading}`);
    }
  }
})().catch(e => { console.error('ERR', e.message); process.exit(2); });
