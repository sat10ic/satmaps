const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.goto('file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-17.html');
  await page.waitForTimeout(3000);
  await page.locator('#btn-b-settings').click();
  await page.waitForTimeout(1500);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr6_settings.png' });
  const st = await page.evaluate(() => document.body.innerText);
  const i = st.indexOf('SETTINGS');
  console.log('=== SETTINGS ===');
  console.log(st.slice(Math.max(0, i - 100), i + 2600));
  // find editable inputs in modal
  const inputs = await page.evaluate(() => [...document.querySelectorAll('input, select')].filter(e => e.offsetParent !== null).map(e => (e.id || e.name || e.type) + ':' + (e.value || '').toString().slice(0, 20)).slice(0, 30));
  console.log('=== VISIBLE INPUTS ===', inputs.join(' | '));
  await browser.close();
})();

// Attribution-ID: SATMAPS-FIRSTRUN-20260917-GLM53-01
