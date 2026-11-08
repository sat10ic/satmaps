// Attribution-ID: attr-satmaps-root-s44-cold-review-20261003-001
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {payload}=require('./root_s41_cold_review.cjs');
const {chromium}=require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..');
const target=path.resolve(process.argv[2]);
const data=payload(target), b=data.breadth, s=b.sectorAbove50, m=b.market50Detail;
if(process.argv[3]) {
 const before=payload(path.resolve(process.argv[3]));
 for(const key of ['rows','themes','themeRanks','journal','callScore','outcomes','themePositionMap','returnBenchmarks']) assert.deepEqual(data[key],before[key],key);
 for(const key of ['dates','universe','series','xp','mbi','regimeSeries']) assert.deepEqual(b[key],before.breadth[key],'breadth '+key);
 for(const key of ['dates','sectors','n']) assert.deepEqual(s[key],before.breadth.sectorAbove50[key],'sector '+key);
}
function states(kind,name,date) {
 const source=kind==='market'?m:s;
 const i=source.dates.indexOf(date);
 const symbols=kind==='market'?m.symbols:s.cohorts[name];
 const encoded=kind==='market'?m.states:s.members[name];
 return symbols.map(symbol=>({symbol,state:encoded[symbol][i]}));
}
let cells=0;
for(const [name,values] of Object.entries(s.sectors)) for(let i=0;i<s.dates.length;i++) {
 if(s.detailStatus[name][i]!=='available') continue;
 const rs=states('sector',name,s.dates[i]), up=rs.filter(r=>r.state==='1').length, n=rs.filter(r=>r.state!=='.').length;
 assert.equal(n,s.counts[name][i]);assert.equal(up,s.aboveCounts[name][i]);
 // Python round uses ties-to-even; JS toFixed has a different tie policy.
 // Verify the raw ratio against the published two-decimal precision instead.
 assert.ok(Math.abs(100*up/n-values[i])<=0.00500000001,name+' value '+s.dates[i]);cells++;
}
for(let i=0;i<m.dates.length;i++) {
 const rs=states('market','',m.dates[i]), up=rs.filter(r=>r.state==='1').length, n=rs.filter(r=>r.state!=='.').length;
 assert.equal(n,m.counts[i]);assert.equal(up,m.aboveCounts[i]);
 const published=b.series.above50dma[b.dates.indexOf(m.dates[i])];
 if(n) assert.ok(Math.abs(100*up/n-published)<=0.00500000001,'market value '+m.dates[i]);
 else assert.equal(published,null);
}
const name=Object.keys(s.sectors).find(n=>s.detailStatus[n].includes('available'));
assert.ok(name,'at least one real dated sector observation');
const cases=[{kind:'sector',name,date:s.dates[s.detailStatus[name].lastIndexOf('available')]}];
const absent=s.detailStatus[name].findIndex(x=>x==='no_panel_rows');
if(absent>=0) cases.push({kind:'sector',name,date:s.dates[absent]});
cases.push({kind:'market',name,date:m.dates.at(-1)});
const report={session:data.session,sectorCells:cells,marketDates:m.dates.length,checks:[],errors:[]};
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  for(const width of [1600,1280]) {
   const page=await browser.newPage({viewport:{width,height:1000}});page.setDefaultTimeout(12000);
   page.on('pageerror',e=>report.errors.push(e.message));
   await page.goto(pathToFileURL(target).href);
   await page.locator('[data-view="breadth"]').click();
   const panel=page.locator('#breadthwrap .bc-breadth-detail');await panel.waitFor({state:'visible'});
   for(const c of cases) {
    // The actual dated strip changes the shared chart cursor; market uses the same selected date.
    const j=s.dates.indexOf(c.date);assert.ok(j>=0);
    const cell=page.locator('.bc-sector-row').filter({has:page.locator('.bc-sector-label',{hasText:c.name})}).locator('.bc-sector-cell').nth(j);
    await cell.focus();await page.keyboard.press('Enter');
    await panel.getByRole('combobox',{name:'Member measure'}).selectOption(c.kind);
    const rows=states(c.kind,c.name,c.date);
    for(const filter of ['all','above','at_or_below','not_counted']) {
     await panel.getByRole('combobox',{name:'Member filter'}).selectOption(filter);
     const expected=rows.filter(r=>filter==='all'||r.state===(filter==='above'?'1':filter==='at_or_below'?'0':'.')).map(r=>r.symbol);
     assert.deepEqual(await panel.locator('.bc-detail-body .bc-detail-symbol').allTextContents(),expected);
     assert.ok((await panel.locator('h3').textContent()).includes(c.date));
     assert.ok(await panel.evaluate(e=>e.scrollWidth<=e.clientWidth+1));
    }
    await panel.getByRole('combobox',{name:'Member filter'}).selectOption('all');
    const summary=panel.locator('details summary');await summary.focus();await page.keyboard.press('Enter');
    assert.equal(await panel.locator('details').getAttribute('open'),'');
    await panel.screenshot({path:path.join(root,'output/playwright',path.basename(target,'.html')+'-'+c.kind+'-'+c.date+'-'+width+'.png')});
    await summary.click();assert.equal(await panel.locator('details').getAttribute('open'),null);
    await cell.click(); // Also exercise pointer date selection.
    await panel.getByRole('combobox',{name:'Member measure'}).selectOption(c.kind);
    assert.ok((await panel.locator('h3').textContent()).includes(c.date));
    report.checks.push({width,...c,members:rows.length,status:await panel.locator('.bc-detail-status').textContent(),counts:await panel.locator('.bc-detail-counts').textContent()});
   }
   await page.screenshot({path:path.join(root,'output/playwright',path.basename(target,'.html')+'-full-'+width+'.png')});
   await page.close();
  }
  assert.deepEqual(report.errors,[]);console.log(JSON.stringify(report,null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(JSON.stringify({failure:e.message,report},null,2));process.exitCode=1;});
