// Attribution-ID: attr-satmaps-root-s43-renewed-cold-20261003-001
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root = path.resolve(__dirname, '..');
(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    for (const width of [1600,1280]) {
      const page = await browser.newPage({viewport:{width,height:1000}});
      page.setDefaultTimeout(12000);
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
      await page.locator('#nav-more').click();
      await page.getByRole('menuitem',{name:'Matrix',exact:true}).click();
      await page.locator('.grain-btn[data-grain="sector"]').click();
      await page.locator('#matrixwrap .theme-window-bump-item').first().focus();
      await page.keyboard.press('Enter');
      const detail=page.locator('.td-theme-analytics-measurement');
      const summary=detail.locator('summary');
      await summary.focus(); await page.keyboard.press('Enter');
      assert.equal(await detail.getAttribute('open'),'');
      const text=await detail.textContent();
      for (const term of ['EMA21','ATR14','Monday–Sunday','SMA10','Wilder']) assert.ok(text.includes(term),term);
      assert.equal(await detail.evaluate(e=>e.getClientRects().length),1);
      await detail.screenshot({path:path.join(root,'output/playwright',path.basename(process.argv[2],'.html')+'-measurement-'+width+'.png')});
      await summary.click(); assert.equal(await detail.getAttribute('open'),null);
      await summary.click(); assert.equal(await detail.getAttribute('open'),'');
      assert.deepEqual(errors,[]);
      console.log(JSON.stringify({width,keyboardPointer:true,text,errors}));
      await page.close();
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
