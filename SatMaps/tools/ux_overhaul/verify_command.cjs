const {verifyCoherence} = require('./coherence_verify.cjs');
// COMMAND's live payload, interaction, geometry and mobile contract. Own contexts only.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/command');
const checks = [];
const assert = (ok, message, details) => { checks.push({pass:!!ok,message,details}); if(!ok) throw Error(message+' '+JSON.stringify(details)); };
const geometry = () => {
  const labels = [...document.querySelectorAll('.cm-wheel-label text')].map(el=>({text:el.textContent, ...Object.fromEntries(['x','y','width','height','right','bottom'].map(k=>[k,el.getBoundingClientRect()[k]]))}));
  const overlaps = [];
  for(let i=0;i<labels.length;i++) for(let j=i+1;j<labels.length;j++) {
    const a=labels[i],b=labels[j]; if(a.x<b.right && a.right>b.x && a.y<b.bottom && a.bottom>b.y) overlaps.push([a.text,b.text]);
  }
  return {labels,overlaps};
};
(async()=>{
  fs.mkdirSync(out,{recursive:true});
  const browser=await chromium.connectOverCDP(process.env.COMMAND_CDP || process.env.UX_CDP || 'http://127.0.0.1:9226');
  const ctx=await browser.newContext({viewport:{width:1600,height:1000}});
  const page=await ctx.newPage(), errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  try {
    await page.goto('http://127.0.0.1:5197/#command');
    await page.locator('.cm-bar-row').first().waitFor();
    await verifyCoherence(page, 'command', assert);
    const bars=await page.locator('.cm-bar-row').evaluateAll(els=>els.map(e=>({s:e.querySelector('b').textContent,n:e.querySelectorAll('.cm-sign-bar i.is-on').length})));
    assert(bars.length===10 && bars.every((r,i)=>!i||r.n<=bars[i-1].n),'Top 10 names ranked by signs on',bars);
    await page.getByRole('button',{name:/show all/}).click();
    const allBars=await page.locator('.cm-bar-row').count();
    assert(allBars===29,'Show all retains the 29 unusual names',allBars);
    await page.getByRole('button',{name:'show top 10'}).click();
    await page.locator('.cm-wheel-drawer > summary').click();
    await page.locator('.cm-wheel-label').first().waitFor();
    await page.waitForTimeout(1200);
    const rims=await page.locator('[data-cluster-count]').evaluateAll(els=>els.map(e=>({n:Number(e.getAttribute('data-cluster-count')),fill:e.getAttribute('fill')})));
    assert(rims.some(r=>r.n===2) && rims.every(r=>r.fill===(r.n>=2?'var(--cv-ink)':'var(--cv-grey)')),'Wheel rim uses the same two-name cluster threshold, including exactly two',rims);
    const payload=await page.evaluate(async()=>{
      const [s,p,t]=await Promise.all(['setups','presence','today_slice'].map(n=>fetch(`/data/${n}.json`).then(r=>r.json())));
      return {snipes:s.snipes, presence:p, industries:Object.fromEntries(t.rows.map(r=>[r.s,r.ind]))};
    });
    const hero=await page.locator('.cm-answer h1').innerText();
    assert(hero.includes('names had unusual buying.') && hero.includes('None is a buy yet.'),'Hero uses unusualAnswer from live payload',hero);
    assert((await page.locator('.cm-entry-status').innerText()).includes('Unusual buying as an entry:'),'Entry status is separate from the hindcast');
    assert((await page.locator('.cm-top').innerText()).includes('Trend: expanding'),'Compact shared state includes the trend');
    assert(await page.locator('.cm-top .state-card-compact').count()===1,'One shared compact StateCard');
    const labels=await page.evaluate(geometry);
    assert(labels.labels.length===8 && labels.overlaps.length===0,'Eight wheel labels have no intersecting boxes',labels);
    const ranked=payload.presence.rows.filter(r=>r.tier!=='BUILDING' && payload.industries[r.s]).sort((a,b)=>b.exceptionCount-a.exceptionCount || b.score-a.score || a.s.localeCompare(b.s)).slice(0,8).map(r=>r.s).sort();
    const actual=await page.locator('.cm-wheel-label text').evaluateAll(els=>els.map(e=>e.childNodes[0].textContent).sort());
    assert(JSON.stringify(ranked)===JSON.stringify(actual),'Labels select the top eight by exception count', {ranked,actual});
    const symbols=await page.locator('.cm-tr .cm-sym b').allTextContents();
    assert(JSON.stringify(symbols)===JSON.stringify(payload.snipes.candidates.map(c=>c.s)),'All table rows retain payload count, order and symbols',{rows:symbols.length,payload:payload.snipes.candidates.length});
    const visible=await page.locator('.cm-tr:visible').count();
    assert(visible===Math.min(3,symbols.length),'Three complete preview rows',visible);
    const completeRows=await page.locator('.cm-snipes .cm-tb').evaluate(el=>{const bottom=el.getBoundingClientRect().bottom;return [...el.querySelectorAll('.cm-tr')].filter(r=>r.getClientRects().length).every(r=>r.getBoundingClientRect().bottom<=bottom+1);});
    assert(completeRows,'Every preview row fits completely inside its list');
    await page.locator('.cm-snipes .cm-more-btn').first().click();
    assert(await page.locator('.cm-tr:visible').count()===symbols.length,'More reveals every candidate');
    await page.locator('.cm-snipes .cm-more-btn').first().click();
    for(const title of ['Other setups forming','Groups moving together','Size & risk tonight','How this list is made']) {
      const summary=page.locator('.cm-drawer > summary').filter({hasText:title});
      await summary.click();
      assert(await summary.evaluate(el=>el.parentElement.open),`${title} drawer opens`);
      await page.screenshot({path:path.join(out,`drawer_${title.split(' ')[0].toLowerCase()}_1600.png`)});
      await summary.click();
      assert(!await summary.evaluate(el=>el.parentElement.open),`${title} drawer closes`);
    }
    const verdict=page.locator('.cm-snipes .cm-verdict .hover-term');
    await verdict.focus();
    assert(await verdict.locator('[role=tooltip]').isVisible(),'Registry verdict opens by keyboard focus');
    assert((await verdict.locator('[role=tooltip]').innerText()).includes('last-12-month ledger -0.07R N 3,637'),'Registry evidence remains verbatim');
    await page.locator('.cm-tr').first().focus(); await page.keyboard.press('Enter');
    assert(await page.getByRole('dialog').isVisible(),'Candidate opens the original stock drawer');
    await page.keyboard.press('Escape');
    assert(await page.getByRole('dialog').count()===0,'Escape closes stock drawer');
    const before=await page.locator('svg[aria-label="Unusual names as spokes, grouped by industry"] g[role=button]').count();
    await page.getByRole('button',{name:'+ building (weaker)',exact:true}).click();
    const after=await page.locator('svg[aria-label="Unusual names as spokes, grouped by industry"] g[role=button]').count();
    assert(after>before,'Building filter adds weaker names without deleting original spokes',{before,after});
    const changed=await page.evaluate(geometry);
    assert(changed.labels.length===8 && changed.overlaps.length===0,'Building filter keeps label boxes disjoint',changed);
    await page.getByRole('button',{name:'+ building (weaker)',exact:true}).click();
    const cluster=page.locator('.cv-list .cv-row').first(); await cluster.hover();
    assert(await cluster.evaluate(el=>el.classList.contains('is-on')),'Cluster hover gathers its industry');
    const focused=await page.evaluate(geometry);
    assert(focused.overlaps.length===0,'Gathered-sector labels remain disjoint',focused);
    await page.mouse.move(0,0);
    for(const width of [390,768]) {
      await page.setViewportSize({width,height:1000}); await page.waitForTimeout(300);
      const metric=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,offenders:[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return e.getClientRects().length&&!e.closest('.hover-card')&&c.visibility!=='hidden'&&(r.right>innerWidth+1||r.left< -1)}).slice(0,20).map(e=>({tag:e.tagName,cls:e.className,text:e.textContent.slice(0,45),right:e.getBoundingClientRect().right}))}));
      assert(metric.scroll<=width,`No page overflow at ${width}`,metric);
      const mobile=await page.evaluate(geometry); assert(!mobile.overlaps.length,`Wheel labels do not intersect at ${width}`,mobile);
      for(const summary of await page.locator('.cm-drawer > summary').all()) {
        await summary.click(); assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`Drawer fits at ${width}: ${await summary.innerText()}`); await summary.click();
      }
    }
    assert(errors.length===0,'No runtime errors',errors);
    await page.goto('http://127.0.0.1:5197/#lab');
    const retired=page.locator('summary').filter({hasText:'Retired COMMAND drawings'}); await retired.waitFor(); await retired.click();
    await page.locator('.lb-retired .pr-list').waitFor();
    assert(await page.locator('.lb-retired .pr-list').count()===1,'Classic Presence list is inspectable in LAB Retired');
    assert(await page.locator('.lb-retired .cm-groups').count()===1,'Classic group ticks are inspectable in LAB Retired');
  } catch(e) { checks.push({pass:false,error:String(e.stack||e)}); }
  finally { await ctx.close(); }
  fs.writeFileSync(path.join(out,'interaction_checks.json'),JSON.stringify(checks,null,2));
  console.log(JSON.stringify(checks,null,2));
  process.exit(checks.every(c=>c.pass)?0:1);
})();
