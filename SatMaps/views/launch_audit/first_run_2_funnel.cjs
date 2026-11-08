const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  await page.goto('file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-17.html');
  await page.waitForTimeout(3500);

  // STEP 2 via CTA
  await page.getByText('Explore Market Map (Step 2)').click().catch(async () => {
    await page.getByText('skip to the map').click();
  });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr2_map.png' });
  const step2 = await page.evaluate(() => document.body.innerText);
  console.log('=== STEP 2 INNERTEXT (2600 chars) ===');
  console.log(step2.slice(0, 2600));

  // hover a tile to see tooltip
  const tile = await page.locator('.tile, [class*=tile], svg circle, svg rect').first();
  if (await tile.count()) {
    await tile.hover().catch(() => {});
    await page.waitForTimeout(800);
    await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr2_tile_hover.png' });
  }

  // click a stock tile (find map nodes)
  const clicked = await page.evaluate(() => {
    const els = [...document.querySelectorAll('[data-symbol], .mm-node, circle.stock, g.node')];
    if (els.length) { els[0].dispatchEvent(new MouseEvent('click', { bubbles: true })); return els[0].getAttribute('data-symbol') || els[0].className.baseVal || 'unknown'; }
    return null;
  });
  console.log('=== TILE CLICK ATTEMPT ===', clicked);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr2_afterclick.png' });

  // go to step 3
  await page.getByText('Stock Story').first().click().catch(e => console.log('step3 nav fail', e.message));
  await page.waitForTimeout(2000);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr3_stockstory.png', fullPage: false });
  const step3 = await page.evaluate(() => document.body.innerText);
  console.log('=== STEP 3 INNERTEXT (1800 chars) ===');
  console.log(step3.slice(0, 1800));

  // step 4
  await page.getByText('Pre-Market Plan').first().click().catch(e => console.log('step4 nav fail', e.message));
  await page.waitForTimeout(2000);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr4_plan.png', fullPage: true });
  const step4 = await page.evaluate(() => document.body.innerText);
  console.log('=== STEP 4 INNERTEXT (2200 chars) ===');
  console.log(step4.slice(0, 2200));
  console.log('=== ERRORS ===', errors.slice(0, 5).join(' || ') || '(none)');
  await browser.close();
})();
