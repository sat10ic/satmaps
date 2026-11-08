// Attribution-ID: attr-satmaps-root-s36-cold-review-20261004-001
// Actual immutable product only: no source substitution or browser data mutation.
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {payload}=require('./root_s41_cold_review.cjs');
const {chromium}=require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..');
const target=path.resolve(process.argv[2]);
const capturePrefix=path.basename(target).includes('plain_acceptance')?(path.basename(target).includes('luna02')?'s36-plain-product-luna02':'s36-plain-product'):'s36-current-product';
const data=payload(target), rows=data.ipoRadar.cohort;
const report={session:data.session,cohort:rows.length,counts:{},dailyRecomputed:0,weeklyRecomputed:0,checks:[],errors:[]};
const number=x=>typeof x==='number'&&Number.isFinite(x);
// Admitted contract: TR starts with the second bar because the first lacks a prior close.
function atr(bars){const tr=bars.slice(1).map((r,i)=>Math.max(r.h-r.l,Math.abs(r.h-bars[i].c),Math.abs(r.l-bars[i].c)));let a=tr.slice(0,14).reduce((s,x)=>s+x,0)/14;for(const x of tr.slice(14))a=(a*13+x)/14;return a;}
function equal(a,b,label){assert.ok(Math.abs(a-b)<1e-8,label+': '+a+' vs '+b);}
function displayed(a,b,label){assert.ok(Math.abs(a-b)<=0.005000001,label+': '+a+' vs '+b);}
for(const r of rows){
 const p=r.positionMap||{},d=p.daily||{},w=p.weekly||{};
 const state=p.state||'unavailable';report.counts[state]=(report.counts[state]||0)+1;
 const x=d.distanceAtrExact,y=w.distanceAtrExact;
 const expected=!number(x)||!number(y)?'unavailable':y<0?'below_weekly_average':(x<-.5?'below_daily':x<=1?'near_daily':'above_daily')+(y<=4?'_within_weekly':'_above_weekly');assert.equal(state,expected,r.symbol+' raw state');
 if(number(d.distanceAtrExact)&&p.history.length===d.bars){let ema=p.history[0].c;for(const b of p.history.slice(1))ema+=(b.c-ema)*2/22;const a=atr(p.history);displayed(ema,d.ema21,r.symbol+' EMA');displayed(a,d.atr14,r.symbol+' dailyATR');equal((p.history.at(-1).c-ema)/a,d.distanceAtrExact,r.symbol+' dailyposition');report.dailyRecomputed++;}
 if(number(w.distanceAtrExact)){const bs=w.bars.filter(b=>b.complete);const sma=bs.slice(-10).reduce((s,b)=>s+b.c,0)/10;const a=atr(bs);displayed(sma,w.sma10,r.symbol+' weeklySMA');displayed(a,w.atr14,r.symbol+' weeklyATR');equal((bs.at(-1).c-sma)/a,w.distanceAtrExact,r.symbol+' weeklyposition');report.weeklyRecomputed++;}
 assert.equal(r.identityState,'provisional');assert.equal(r.lifecycleDisposition,'unavailable');assert.equal(r.plan.status,'unavailable');
}
assert.equal(Object.values(report.counts).reduce((s,n)=>s+n,0),rows.length);
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  for(const width of [1600,1280]){
   const page=await browser.newPage({viewport:{width,height:width===1600?1000:800}});page.setDefaultTimeout(15000);
   page.on('pageerror',e=>report.errors.push(e.message));page.on('console',m=>{if(m.type()==='error')report.errors.push(m.text());});
   await page.goto(pathToFileURL(target).href);
   const more=page.locator('#nav-more');
   if(await more.count())await more.click();
   await page.locator('[data-screen="lab"]').click();
   const panel=page.locator('#lab-v1-artboard-ipo');await panel.waitFor({state:'visible'});
   const cases=[['all',rows],['sme',rows.filter(r=>r.origin==='sme')],['mainboard',rows.filter(r=>r.origin==='mainboard')],['unknown',rows.filter(r=>!['sme','mainboard'].includes(r.origin))]];
   for(const [segment,expected] of cases){
    await page.locator('#lab-ipo-origin-filter').selectOption(segment);
    assert.equal(Number(await panel.getAttribute('data-selected-cohort-count')),expected.length);
    assert.equal(await panel.locator('.lab-ipo-event-card').count(),expected.length);
    assert.deepEqual((await panel.locator('tbody .lab-ipo-select').allTextContents()).sort(),expected.map(r=>r.symbol).sort());
    const plotted=expected.filter(r=>r.positionMap&&r.positionMap.state!=='unavailable');assert.equal(await panel.locator('.lab-ipo-scatter circle').count(),plotted.length);
    report.checks.push({width,segment,count:expected.length,plotted:plotted.length});
   }
   await page.locator('#lab-ipo-origin-filter').selectOption('all');
   // S-61: the scatter lives in the "02 · Position map" tab panel (preview 22b).
   await page.locator('#lab-ipo-tab-map').click();
   const points=panel.locator('.lab-ipo-scatter circle');const point=points.nth(1);await point.focus();await page.keyboard.press('Enter');
   const label=await point.getAttribute('aria-label');const selected=await panel.locator('.lab-ipo-detail-body h3').textContent();assert.ok(label.includes(selected));
   assert.ok((await panel.locator('.lab-ipo-point-readout').textContent()).includes(selected));
   assert.ok((await panel.locator('.lab-ipo-detail-body').textContent()).includes('No admissible IPO engine plan'));
   assert.ok(await panel.evaluate(e=>e.scrollWidth<=e.clientWidth+1));
   await panel.locator('.lab-ipo-map').screenshot({path:path.join(root,'output/playwright',capturePrefix+'-map-'+width+'.png')});
   // S-61: the selected-name card lives in the "03 · Stock detail" tab panel.
   await page.locator('#lab-ipo-tab-detail').click();
   await panel.locator('.lab-ipo-detail').screenshot({path:path.join(root,'output/playwright',capturePrefix+'-detail-'+width+'.png')});
   if(capturePrefix.startsWith('s36-plain-product')){
    assert.ok((await panel.locator('.lab-ipo-map').textContent()).includes('Names shown after filters: 199'));
    assert.ok((await panel.locator('.lab-ipo-detail-body').textContent()).includes('No approved IPO trade plan is available'));
    const summary=panel.locator('.lab-ipo-detail-body summary').filter({hasText:'Source reason'});await summary.focus();await page.keyboard.press('Enter');
    assert.equal(await summary.locator('..').getAttribute('open'),'');await summary.click();assert.equal(await summary.locator('..').getAttribute('open'),null);
    if(capturePrefix.endsWith('luna02')){const grid=await panel.locator('.lab-ipo-detail-body').evaluate(e=>{const source=e.querySelector('.lab-ipo-source-detail'),next=source.nextElementSibling;const b=e.getBoundingClientRect(),s=source.getBoundingClientRect(),n=next.getBoundingClientRect();return {column:getComputedStyle(source).gridColumn,bodyWidth:b.width,sourceWidth:s.width,left:n.left-b.left,nextTop:n.top,sourceBottom:s.bottom}});assert.equal(grid.column,'1 / -1');assert.ok(Math.abs(grid.sourceWidth-grid.bodyWidth)<2);assert.ok(Math.abs(grid.left)<2&&grid.nextTop>=grid.sourceBottom-1);report.checks.push({width,detailGrid:grid});}
   }
   await page.locator('#lab-ipo-query').fill('NO_SUCH_IPO_000');assert.equal(await panel.locator('.lab-ipo-event-card').count(),0);assert.equal(Number(await panel.getAttribute('data-selected-cohort-count')),0);assert.ok((await panel.locator('.lab-ipo-detail-body').textContent()).includes('No names match'));
   await page.locator('#lab-ipo-query').fill('');
   await page.locator('#lab-ipo-identity-filter').selectOption('verified');assert.equal(Number(await panel.getAttribute('data-selected-cohort-count')),0);await page.locator('#lab-ipo-identity-filter').selectOption('all');
   for(const value of ['fresh_base','later_base']){await page.locator('#lab-ipo-age-filter').selectOption(value);assert.equal(Number(await panel.getAttribute('data-selected-cohort-count')),0);}await page.locator('#lab-ipo-age-filter').selectOption('all');
   for(const value of ['retest_observed','failed_break','reclaim_observed']){await page.locator('#lab-ipo-event-filter').selectOption(value);assert.equal(Number(await panel.getAttribute('data-selected-cohort-count')),0);}await page.locator('#lab-ipo-event-filter').selectOption('unavailable');assert.equal(Number(await panel.getAttribute('data-selected-cohort-count')),rows.length);
   await page.close();
  }
  assert.deepEqual(report.errors,[]);console.log(JSON.stringify(report,null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(JSON.stringify({failure:e.stack,report},null,2));process.exitCode=1;});
