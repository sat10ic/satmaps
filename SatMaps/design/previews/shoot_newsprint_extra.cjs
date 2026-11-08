// Playwright shot script for newsprint_screens_extra.html. Serve SatMaps/ on 8794 first.
const { chromium } = require('playwright');
const path = require('path');
const OUT = path.join(__dirname, 'screens');
const shots = [
  ['board-07b','07b_Breadth_instruments.png'],
  ['board-07c','07c_Breadth_night.png'],
  ['board-04b','04b_Theme_drawer_full.png'],
  ['board-08b','08b_Setups_minicandles.png'],
  ['board-10b','10b_RRG_multiples.png'],
  ['board-19','19_motion_gauge_needle.png'],
  ['board-20','20_motion_waffle_fill.png'],
  ['board-21','21_motion_rrg_comet.png'],
  ['board-22','22_motion_bump_rerank.png'],
];
(async()=>{
  const b = await chromium.launch();
  const p = await b.newPage({viewport:{width:1700,height:1000}});
  p.on('pageerror',e=>console.log('PAGEERR',e.message));
  await p.goto('http://localhost:8794/design/previews/newsprint_screens_extra.html');
  await p.waitForFunction('window.__SM_READY__===true');
  await p.evaluate(()=>document.fonts.ready);
  for (const [id,f] of shots){
    await p.locator('#'+id).screenshot({path:path.join(OUT,f)});
    console.log('ok',f);
  }
  const ls = p.locator('#screen-04b .sm-artboard-x').nth(1);
  await ls.screenshot({path:path.join(OUT,'04b_inset_LOW_SAMPLE.png')});
  await b.close();
})();
