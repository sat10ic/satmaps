const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const base = 'http://localhost:8793/design/previews/';
  const P = '/c/Users/satta/Downloads/koreanguy/SatMaps/design/previews/'.replace('/c/','C:/');
  const errs = [];
  async function page(url, vw){
    const p = await b.newPage({ viewport: { width: vw, height: 1100 } });
    p.on('console', m => { if (m.type()==='error') errs.push(url+' :: '+m.text()); });
    p.on('pageerror', e => errs.push(url+' :: '+e.message));
    await p.goto(base+url, { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    return p;
  }
  const which = process.argv[2] || 'lab';
  if (which === 'lab') {
    const p = await page('newsprint_lab.html', 1700);
    for (const id of ['a','b','c','d','e','f','g']) {
      const names = {a:'18a_Lab_overview',b:'18b_Lab_row_result',c:'18c_Lab_policy_compare',d:'18d_Lab_overlay_compare',e:'18e_Lab_edge_heatmap',f:'18f_Lab_shadow_gallery',g:'18g_Lab_ledger_timeline'};
      await p.locator('#ab-18'+id).screenshot({ path: P+'screens/'+names[id]+'.png' });
    }
    await p.evaluate(() => document.getElementById('ab-18a').setAttribute('data-theme','dark')); await p.waitForTimeout(600);
    await p.locator('#ab-18a').screenshot({ path: P+'screens/18a_Lab_overview_night.png' });
    await p.evaluate(() => document.getElementById('ab-18b').setAttribute('data-theme','dark')); await p.waitForTimeout(600);
    await p.locator('#ab-18b').screenshot({ path: P+'screens/18b_Lab_row_result_night.png' });
    await p.evaluate(() => document.getElementById('ab-18e').setAttribute('data-theme','dark')); await p.waitForTimeout(600);
    await p.locator('#ab-18e').screenshot({ path: P+'screens/18e_Lab_edge_heatmap_night.png' });
    await p.locator('#s20').screenshot({ path: P+'styleguide/20_identifiers_standalone.png' });
  } else if (which === 'sg') {
    const p = await page('newsprint_styleguide.html', 1600);
    await p.locator('#s20').screenshot({ path: P+'styleguide/20_identifiers.png' });
  } else if (which === 'scr') {
    const p = await page('newsprint_screens.html', 1700);
    const n = await p.locator('section[id^="screen-18"]').count();
    console.log('screens 18 sections', n);
    for (const k of ['a','e']) await p.locator('#ab-18'+k).screenshot({ path: 'C:/Users/satta/AppData/Local/Temp/claude/C--Users-satta-Downloads-koreanguy/7e87f92a-1c39-4f65-84a1-e17482df0771/scratchpad/scr_'+k+'.png' });
    const s01 = await p.evaluate(() => { const e=document.querySelector('#screen-01 .sm-artboard'); return e? e.getBoundingClientRect().width : null; }); console.log('screen-01 width', s01);
  }
  console.log('console errors:', errs.length, errs.slice(0,5));
  await b.close();
})();
