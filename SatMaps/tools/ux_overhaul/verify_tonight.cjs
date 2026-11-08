const {verifyCoherence} = require('./coherence_verify.cjs');
// Additional checks exercise all five steps, real drawers, keyboard hover and a synthetic held position.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/tonight');
const checks = [];
const assert = (ok, message, details) => { checks.push({pass:!!ok,message,details}); if (!ok) throw Error(message + ' ' + JSON.stringify(details)); };
(async () => {
  const browser = await chromium.connectOverCDP(process.env.UX_CDP || 'http://127.0.0.1:9226');
  const ctx = await browser.newContext({ viewport:{width:1600,height:1000} });
  const page = await ctx.newPage();
  const errors=[]; page.on('pageerror', e=>errors.push(e.message));
  try {
    await page.goto('http://127.0.0.1:5197/#tonight');
    await page.locator('.tn-ds-tr[data-lane]').first().waitFor();
    await page.waitForTimeout(1500);
    await verifyCoherence(page, 'tonight', assert);
    const lanes = await page.locator('.tn-ds-tr[data-lane]').count();
    assert(lanes === 5,'Five real evidence lanes remain',lanes);
    const markedPhase = await page.locator('.tn-phase .is-now').innerText();
    const hero = await page.locator('.tn-ans').innerText();
    assert(markedPhase.includes('bounce') && hero.includes('phase: bounce'), 'Hero agrees with the marked bounce phase', {markedPhase,hero});
    const status = page.locator('.tn-ds-ev .hover-term').first();
    await status.focus();
    assert(await status.locator('[role=tooltip]').isVisible(),'Evidence tooltip opens by keyboard focus');
    assert((await status.locator('[role=tooltip]').innerText()).includes('+0.68 ADR'),'Full technical evidence is retained');
    await page.locator('.tn-drawer > summary').filter({hasText:'Why this state'}).click();
    assert((await page.locator('.tn-drawer').first().innerText()).includes('Forward paper:'),'State drawer retains forward paper');
    await page.locator('.tn-drawer > summary').filter({hasText:'Why this state'}).click();
    await page.locator('.tn-drawer > summary').filter({hasText:'Engine tonight'}).click();
    const counts = await page.locator('.pe-tonight-bars a > span:last-child').allTextContents();
    assert(JSON.stringify(counts) === JSON.stringify(['422','32','68','57']),'Teacher bars retain all four current counts',counts);
    await page.locator('.tn-drawer > summary').filter({hasText:'Engine tonight'}).click();
    await page.locator('.tn-ds-sym').first().click();
    assert(await page.getByRole('dialog').isVisible(),'Lane symbol opens the stock overlay');
    await page.keyboard.press('Escape');
    assert(await page.getByRole('dialog').count()===0,'Escape closes the stock overlay');
    for (const step of ['weather','unusual','mylist','holdings','done']) {
      await page.locator(`.tn-it[data-step=${step}]`).click();
      await page.waitForTimeout(200);
      const metrics = await page.locator('.tn-panel').evaluate(el => {
        const nodes=[...el.querySelectorAll('*')].filter(n => n.getClientRects().length && !n.closest('.hover-card') && getComputedStyle(n).display!=='none');
        return {bottom:el.getBoundingClientRect().bottom, hiddenOverflow:nodes.filter(n=>n.scrollHeight>n.clientHeight+2 && getComputedStyle(n).overflowY==='hidden').length, min:Math.min(...nodes.filter(n=>[...n.childNodes].some(c=>c.nodeType===3&&c.textContent.trim())).map(n=>parseFloat(getComputedStyle(n).fontSize)))};
      });
      assert(metrics.bottom <= 1000 && metrics.hiddenOverflow===0 && metrics.min>=12,`Step ${step} fits with readable content`,metrics);
      assert(await page.locator('.pe-state-line').count()===(step==='weather'?0:1),`State banner appears once where required: ${step}`);
      await page.screenshot({path:path.join(out,`step_${step}_1600.png`)});
    }
    await page.locator('.tn-it[data-step=unusual]').click();
    const entryStatus = page.locator('.tn-entry-status');
    assert((await entryStatus.innerText()).includes('Unusual buying as an entry: Tested across all moods · watch only'), 'Entry verdict labels the lane, not the hindcast');
    assert(await page.locator('.tn-hind .tn-mt').count()===0, 'Hindcast stays unbadged');
    assert((await entryStatus.boundingBox()).y < (await page.locator('.tn-hind').boundingBox()).y, 'Entry status is above the hindcast');
    const symbolRow = page.locator('.tn-rows .dr').filter({hasText:'SYMBIOTEC'});
    assert((await symbolRow.innerText()).includes('quiet recovery after a sweep lower'), 'Live micro-tell uses its plain name');
    assert((await symbolRow.getAttribute('data-hover')).includes('T1B_NAV_FIX_POST_RMS_SWEEP'), 'Live micro-tell id remains in hover');
    assert(!/\b[A-Z0-9]+(?:_[A-Z0-9]+){2,}\b/.test(await page.locator('.tn-rows').innerText()), 'No raw signal ids in visible Unusual rows');
    const first=page.locator('.tn-rows .dr').first();
    assert((await first.getAttribute('data-hover')).includes('lost ₹0.07 per ₹1 risked over 1,511 trades; size 0.'),'Row keeps plain entry-test loss plus technical study');
    for (const step of ['weather','unusual','mylist','holdings','done']) {
      await page.setViewportSize({width:390,height:1000});
      await page.locator(`.tn-it[data-step=${step}]`).click();
      const width=await page.evaluate(()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
      assert(width.scroll<=390,`Step ${step} has no horizontal page overflow at 390`,width);
    }
    await ctx.close();
    const fixture = await browser.newContext({viewport:{width:1600,height:1000}});
    const fp = await fixture.newPage();
    await fp.route('**/data/positions_copilot.json',route=>route.fulfill({json:{asof:'2026-11-06',positions:[{symbol:'SYMBIOTEC',entry_state:'EXPANDING',decision:{state:'HOLD',headline:'Hold while the stop holds.'},trade:{close:100},levels:{trading_stop:90},exit_policy:{primary:'Hold while the stop holds.',hover:'Synthetic verification fixture',router_state:'CHOPPY',version:'poly_default'},size:{shares:12,loss:24,binding:'adtv',bindingRules:['Liquidity cap: 12 shares']}}],summary:{n:1,exitToday:[]}}}));
    await fp.goto('http://127.0.0.1:5197/#holdings');
    await fp.locator('[data-pe=size-cell]').waitFor();
    assert((await fp.locator('[data-pe=size-cell]').innerText()).includes('12 shares (limited by daily volume)'), 'Synthetic holding uses plain sizing words');
    assert((await fp.locator('.tn-main').innerText()).includes('Bought when the market was expanding; now it is choppy, so the exit is tighter.'),'Synthetic holding uses plain state-transition words');
    assert((await fp.locator('[data-pe=size-cell]').getAttribute('title')).includes('Liquidity cap: 12 shares'),'Synthetic sizing retains survival ladder');
    await fp.screenshot({path:path.join(out,'synthetic_holding_1600.png')});
    await fixture.close();
    assert(errors.length===0,'No runtime page errors',errors);
  } catch(e) { checks.push({pass:false,error:String(e.stack||e)}); }
  finally { try { await ctx.close(); } catch {} }
  fs.writeFileSync(path.join(out,'interaction_checks.json'),JSON.stringify(checks,null,2));
  console.log(JSON.stringify(checks,null,2));
  process.exit(checks.every(c=>c.pass)?0:1);
})();
