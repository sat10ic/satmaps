/* Independent S41 staged-artifact review. No app data mutations or promotion. */
// Attribution-ID: attr-satmaps-root-s41-cold-review-20261003-001
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {createHash} = require('node:crypto');
const {readFileSync} = require('node:fs');
const {chromium} = require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root = path.resolve(__dirname, '..');
const target = process.argv[2] ? path.resolve(process.argv[2]) : path.join(root, 'views/staging/s41_theme_cohort_20261003_luna01.html');
const old = path.join(root, 'views/staging/s36_ipo_lab_acceptance_20261003_luna01.html');
const report = {errors: [], checks: []};
const median = values => { const v = values.filter(x=>typeof x==='number' && Number.isFinite(x)).sort((a,b)=>a-b); return v.length ? (v[Math.floor(v.length/2)] + v[Math.floor((v.length-1)/2)])/2 : null; };
const digest = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');
function payload(file) {
  const h=readFileSync(file,'utf8'); const prefix='window.DATA = ';
  const start=h.indexOf(prefix)+prefix.length;
  assert.ok(start>=prefix.length);
  let depth=0, quoted=false, escaped=false, end=start;
  for(;end<h.length;end++) { const c=h[end]; if(quoted){if(escaped)escaped=false;else if(c==='\\')escaped=true;else if(c==='"')quoted=false;continue;}if(c==='"')quoted=true;else if(c==='{')depth++;else if(c==='}'&&!--depth){end++;break;} }
  return JSON.parse(h.slice(start,end));
}
module.exports={payload};
if(require.main===module) (async()=>{
  const browser = await chromium.launch({headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1600,height:1000}});
    page.setDefaultTimeout(12000);
    page.on('pageerror', e=>report.errors.push(e.message));
    await page.goto(pathToFileURL(target).href);
    await page.waitForFunction(()=>Array.isArray(DATA.rows) && document.querySelector('.card'));
    const data = await page.evaluate(()=>({rows:DATA.rows.map(r=>Object.fromEntries(['s','etf','sub','ind','sector','c','c5','c21','c63'].map(k=>[k,r[k]]))), map:DATA.themePositionMap, benchmarks:DATA.returnBenchmarks, session:DATA.session}));
    report.session = data.session;
    const mapped = data.rows.filter(r=>r.s && !r.etf && r.sub !== '(unmapped)');
    assert.deepEqual(Object.keys(data.map.bySymbol).sort(), mapped.map(r=>r.s).sort());
    let evaluated=0, unavailable=0;
    report.coordinateStateMismatch=[];
    for (const row of mapped) {
      const p=data.map.bySymbol[row.s];
      const d=p.daily.distanceAtrExact,w=p.weekly.distanceAtrExact;
      let expected='unavailable';
      if (typeof d==='number' && typeof w==='number') {
        const daily=d < -0.5 ? 'below' : d <= 1 ? 'near' : 'above';
        expected=w < 0 ? 'below_weekly_average' : daily+'_daily_'+(w<=4?'within_weekly':'above_weekly');
      }
      if(p.state!==expected) report.coordinateStateMismatch.push({symbol:row.s,d,w,state:p.state,coordinateState:expected});
      p.state==='unavailable'?unavailable++:evaluated++;
    }
    report.population={mapped:mapped.length,evaluated,unavailable};
    const conserved=['rows','themes','themeRanks','journal','callScore','outcomes'];
    const current=payload(target),previous=payload(old);
    report.conservation=Object.fromEntries(conserved.map(k=>[k,{same:digest(current[k])===digest(previous[k]),current:digest(current[k]),previous:digest(previous[k])}]));
    report.conservedHash=digest(current);
    for (const width of [1600,1280]) {
      console.log('REVIEW viewport',width);
      await page.setViewportSize({width,height:1000});
      await page.locator('#nav-more').click();
      await page.getByRole('menuitem',{name:'Matrix',exact:true}).click();
      const grains=await page.locator('.grain-btn').evaluateAll(es=>es.map(e=>({grain:e.dataset.grain,text:e.textContent})));
      report.grains=grains;
      for (const grain of ['sub_industry','industry','sector']) {
        console.log('REVIEW grain',grain);
        await page.locator('.grain-btn[data-grain="'+(grain==='sub_industry'?'sub':grain)+'"]').click();
        const entry=page.locator('#matrixwrap .theme-window-bump-item').first();
        const name=await entry.getAttribute('data-theme-name');
        if(width===1600){await entry.focus(); await page.keyboard.press('Enter');}
        else await page.locator('#matrixwrap .theme-window-bump-name').filter({hasText:name}).first().click();
        const host=page.locator('#theme-drawer .td-theme-analytics');
        await host.waitFor({state:'visible'});
        const title=await page.locator('#td-title').textContent();
        const field=grain==='sector'?'sector':grain==='industry'?'ind':'sub';
        const cohort=mapped.filter(r=>r[field]===name);
        assert.equal(await host.locator('tbody tr').count(),cohort.length);
        const returnRows=await host.locator('.td-group-return-row').allTextContents();
        ['c','c5','c21','c63'].forEach((key,i)=>{
          const m=median(cohort.map(r=>r[key]));
          const text=m===null?'—':(m>=0?'+':'')+m.toFixed(2)+'%';
          assert.ok(returnRows[i].includes(text),grain+' return '+key);
          const covered=cohort.filter(r=>typeof r[key]==='number'&&Number.isFinite(r[key])).length;
          assert.ok(returnRows[i].includes('n='+covered+'/'+cohort.length),grain+' coverage '+key);
          const bm=data.benchmarks.windows[String([1,5,21,63][i])].medianPct;
          if(m!==null&&bm!==null){const delta=m-bm;assert.ok(returnRows[i].includes((delta>=0?'+':'')+delta.toFixed(2)+' pp'),grain+' benchmark difference '+key);}
        });
        const state=host.getByRole('combobox');
        const options=await state.locator('option').evaluateAll(es=>es.map(e=>e.value));
        for (const option of options) {
          await state.selectOption(option);
        const selected=cohort.filter(r=>option==='all'||data.map.bySymbol[r.s].state===option);
          assert.equal(await host.locator('tbody tr').count(),selected.length);
          assert.equal(await host.locator('.td-position-point').count(),selected.filter(r=>data.map.bySymbol[r.s].state!=='unavailable').length);
        }
        await state.selectOption('all');
        const plotted=cohort.filter(r=>data.map.bySymbol[r.s].state!=='unavailable');
        const pixels=await host.locator('.td-position-point').evaluateAll(es=>es.map(e=>({x:Number(e.getAttribute('cx')),y:Number(e.getAttribute('cy'))})));
        const range=key=>{const values=plotted.map(r=>data.map.bySymbol[r.s][key].distanceAtrExact);let lo=Math.min(...values),hi=Math.max(...values);if(lo===hi){lo-=.5;hi+=.5;}const pad=(hi-lo)*.06;return [lo-pad,hi+pad];};
        if(plotted.length){const [xl,xh]=range('daily'),[yl,yh]=range('weekly');plotted.forEach((r,i)=>{const p=data.map.bySymbol[r.s];assert.ok(Math.abs(pixels[i].x-(54+(p.daily.distanceAtrExact-xl)/(xh-xl)*546))<1e-9,r.s+' exact SVG x');assert.ok(Math.abs(pixels[i].y-(300-(p.weekly.distanceAtrExact-yl)/(yh-yl)*286))<1e-9,r.s+' exact SVG y');});}
        const sort=host.getByRole('button',{name:'Sort members by 5D %',exact:true});
        await sort.focus(); await page.keyboard.press('Enter');
        report.checks.push({width,grain,name,members:cohort.length,title,sortFocus:await page.evaluate(()=>document.activeElement?.getAttribute('aria-label'))});
        report.checks.at(-1).returnsOverflow=await host.evaluate(e=>[...e.querySelectorAll('.td-group-return-row')].some(row=>[...row.children].some(child=>child.getBoundingClientRect().right>e.getBoundingClientRect().right+1)));
        const expected=cohort.slice().sort((a,b)=>a.c5==null?(b.c5==null?a.s.localeCompare(b.s):1):b.c5==null?-1:b.c5-a.c5||a.s.localeCompare(b.s)).map(r=>r.s);
        assert.deepEqual(await host.locator('.td-member-open').allTextContents(),expected);
        await host.scrollIntoViewIfNeeded();
        await page.screenshot({path:path.join(root,'output/playwright/'+path.basename(target,'.html')+'-'+grain+'-'+width+'.png')});
        if(grain==='sector') {
          await host.locator('.td-position-map-wrap').screenshot({path:path.join(root,'output/playwright/'+path.basename(target,'.html')+'-map-'+width+'.png')});
          await host.locator('.td-group-returns').screenshot({path:path.join(root,'output/playwright/'+path.basename(target,'.html')+'-returns-'+width+'.png')});
        }
        const member=host.locator('.td-member-open').first();
        if (await member.count()) {
          const symbol=await member.textContent();
          await member.focus(); await page.keyboard.press('Enter');
          await page.locator('#drawer.open').waitFor();
          await page.locator('#d-theme-back').click();
          assert.equal(await page.locator('#td-title').textContent(),title);
          report.checks.at(-1).memberBack=symbol;
        }
        const point=host.locator('.td-position-point').first();
        if(await point.count()) {
          await point.scrollIntoViewIfNeeded(); await point.click();
          await page.locator('#drawer.open').waitFor();
          await page.locator('#d-theme-back').click();
          assert.equal(await page.locator('#td-title').textContent(),title);
          const keyboardPoint=host.locator('.td-position-point').first();
          await keyboardPoint.focus(); await page.keyboard.press('Space');
          await page.locator('#drawer.open').waitFor();
          await page.locator('#d-theme-back').click();
          assert.equal(await page.locator('#td-title').textContent(),title);
          report.checks.at(-1).pointPointerSpaceBack=true;
        }
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('#theme-drawer.open').count(),0);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'global horizontal overflow');
      }
    }
    assert.deepEqual(report.errors,[]);
    report.acceptanceFailures=[];
    if(report.coordinateStateMismatch.length) report.acceptanceFailures.push('rounded coordinates disagree with state');
    if(Object.values(report.conservation).some(v=>!v.same)) report.acceptanceFailures.push('legacy payload changed');
    if(report.checks.some(v=>v.sortFocus!=='Sort members by 5D %')) report.acceptanceFailures.push('keyboard sort focus lost');
    if(report.checks.some(v=>v.returnsOverflow)) report.acceptanceFailures.push('return comparison exceeds drawer width');
    console.log(JSON.stringify(report,null,2));
    assert.deepEqual(report.acceptanceFailures,[],'S41 acceptance gates');
  } finally { await browser.close(); }
})().catch(e=>{console.error(JSON.stringify({failure:e.message,report},null,2));process.exitCode=1;});
