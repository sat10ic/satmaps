// Attribution-ID: attr-satmaps-root-s42-cold-review-20261003-001
// Isolated local browser, real controls, read-only payload inspection.
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {payload} = require('./root_s41_cold_review.cjs');
const {chromium} = require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root = path.resolve(__dirname, '..');
const target = process.argv[2] ? path.resolve(process.argv[2]) : path.join(root, 'views/staging/s42_setup_explanations_20261003_luna01.html');
const before = payload(process.argv[3] ? path.resolve(process.argv[3]) : path.join(root, 'views/staging/s41_theme_cohort_20261003_luna02.html'));
const current = payload(target);
for (const key of ['rows','themes','themeRanks','journal','callScore','outcomes','themePositionMap','returnBenchmarks']) assert.deepEqual(current[key],before[key],key+' conservation');
const rows = current.rows.data.map(a=>Object.fromEntries(current.rows.cols.map((c,i)=>[c,a[i]])));
const report = {session:current.session,errors:[],checks:[]};
(async()=>{
  const browser = await chromium.launch({headless:true});
  try {
    for (const width of [1600,1280]) {
      const page = await browser.newPage({viewport:{width,height:1000}});
      page.setDefaultTimeout(12000);
      page.on('pageerror',e=>report.errors.push(e.message));
      await page.goto(pathToFileURL(target).href);
      await page.locator('#header-search-button').click();
      await page.keyboard.press('Escape');
      for (const symbol of ['ABDL','21STCENMGM','20MICRONS']) {
        const row = rows.find(r=>r.s===symbol);
        await page.locator('#fb-search').fill(symbol);
        await page.locator('#fb-search').press('Enter');
        await page.locator('#drawer.open').waitFor();
        assert.equal(await page.locator('#d-symbol').textContent(),symbol);
        const button = page.getByRole('button',{name:'Explain this setup',exact:true});
        assert.equal(await button.getAttribute('aria-expanded'),'false');
        await button.focus();
        await page.keyboard.press('Enter');
        const panel = page.locator('#d-setup-explanation');
        await panel.waitFor({state:'visible'});
        assert.equal(await button.getAttribute('aria-expanded'),'true');
        assert.equal(await page.locator('#d-setup-explain-status').textContent(),'Not evaluated');
        const observed = await page.locator('#d-setup-explain-observed').textContent();
        assert.ok(observed.includes(current.session));
        for(const label of row.setups||[]) assert.ok(observed.includes(label));
        const supported = symbol==='ABDL';
        assert.equal(await panel.locator('.setup-explain-concept').count(),supported?1:0);
        if(supported) {
          assert.match(await panel.textContent(),/Interpretation:.*pullback/i);
          assert.match(await panel.textContent(),/Illustrative concept only/);
          assert.equal(await panel.locator('canvas,svg').count(),0);
        }
        const overflow = await panel.evaluate(e=>e.scrollWidth>e.clientWidth+1);
        assert.equal(overflow,false,'explanation horizontal overflow');
        await button.scrollIntoViewIfNeeded();
        await panel.screenshot({path:path.join(root,'output/playwright',`${path.basename(target,'.html')}-setup-${symbol}-${width}.png`)});
        await page.keyboard.press('Space');
        assert.equal(await button.getAttribute('aria-expanded'),'false');
        await button.click();
        assert.equal(await button.getAttribute('aria-expanded'),'true');
        report.checks.push({width,symbol,observed,supported,overflow});
        await page.getByRole('button',{name:'Close drawer',exact:true}).click();
        assert.equal(await page.locator('#drawer.open').count(),0);
      }
      await page.close();
    }
    assert.deepEqual(report.errors,[]);
    console.log(JSON.stringify(report,null,2));
  } finally { await browser.close(); }
})().catch(e=>{console.error(JSON.stringify({failure:e.message,report},null,2));process.exitCode=1;});
