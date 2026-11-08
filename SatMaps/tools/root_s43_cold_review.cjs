// Attribution-ID: attr-satmaps-root-s43-acceptance-20261003-001
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {payload}=require('./root_s41_cold_review.cjs');
const {chromium}=require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..');
const target=process.argv[2]?path.resolve(process.argv[2]):path.join(root,'views/staging/s43_hypothesis_registration_20261003_luna01.html');
const cssOverride=process.argv[4]?path.resolve(process.argv[4]):null;
const outputPrefix=process.argv[5]||path.basename(target,'.html');
const data=payload(target);
if(process.argv[3]) {
 const before=payload(path.resolve(process.argv[3]));
 for(const key of ['rows','themes','themeRanks','journal','callScore','outcomes','themePositionMap','returnBenchmarks']) assert.deepEqual(data[key],before[key],key+' unchanged across copy/registration repair');
}
const idea=data.lab.queue.rows.find(r=>r.row===85);
assert.ok(idea);
assert.equal(idea.status,'definition_needed');
assert.equal(idea.evidenceLabel,'Definition needed / Not tested');
assert.ok(!('result' in idea)&&!('signal' in idea));
const report={session:data.session,errors:[],checks:[]};
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  for(const width of [1600,1280]) {
   const page=await browser.newPage({viewport:{width,height:1000}});
   page.setDefaultTimeout(12000); page.on('pageerror',e=>report.errors.push(e.message));
   await page.goto(pathToFileURL(target).href);
   if(cssOverride) await page.addStyleTag({path:cssOverride});
   await page.locator('#nav-more').click();
   await page.locator('#nav-more-menu [data-screen="lab"]').click();
   await page.waitForFunction(()=>!document.querySelector('[data-satmaps-morph]'));
   const card=page.locator('#lab-screen [data-lab-artboard="18a"] .qc').filter({hasText:idea.idea});
   await card.waitFor({state:'visible'});
   assert.match(await card.textContent(),/Definition needed \/ Not tested/);
   const summary=card.locator('summary');
   await summary.focus(); await page.keyboard.press('Enter');
   assert.equal(await card.locator('details').getAttribute('open'),'');
   const text=await card.textContent();
    const bounds=await card.evaluate(e=>({height:e.getBoundingClientRect().height,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight,overflow:getComputedStyle(e).overflowY}));
   assert.ok(!(bounds.overflow==='hidden'&&bounds.scrollHeight>bounds.clientHeight+1),'expanded card vertically clipped');
   const fragments=await card.evaluate(e=>Array.from(e.getClientRects(),r=>({x:r.x,y:r.y,width:r.width,height:r.height})));
   assert.equal(fragments.length,1,'expanded card fragmented across columns: '+JSON.stringify(fragments));
   for(const pattern of [/Elite Swing Traders/,/@1ChartMaster/,/pivot/,/how far back|lookback|look back/,/momentum stocks|momentum universe/,/when to|timing/,/history/,/outcome/,/IPO/,/separate/,/No detector|No automatic detector/,/Telegram/]) assert.match(text,pattern);
   assert.ok(await card.evaluate(e=>e.scrollWidth<=e.clientWidth+1),'card horizontal overflow');
   await card.screenshot({path:path.join(root,'output/playwright',outputPrefix+'-hypothesis-'+width+'.png')});
   await page.screenshot({path:path.join(root,'output/playwright',outputPrefix+'-full-'+width+'.png')});
   await summary.click(); assert.equal(await card.locator('details').getAttribute('open'),null);
   await summary.click(); assert.equal(await card.locator('details').getAttribute('open'),'');
   report.checks.push({width,keyboardPointer:true,text,cssOverride});
   await page.close();
  }
  assert.deepEqual(report.errors,[]); console.log(JSON.stringify(report,null,2));
 } finally {await browser.close();}
})().catch(e=>{console.error(JSON.stringify({failure:e.message,report},null,2));process.exitCode=1;});
