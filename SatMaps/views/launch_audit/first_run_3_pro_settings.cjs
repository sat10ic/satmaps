const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  page.on('dialog', async d => { console.log('DIALOG:', d.type(), d.message().slice(0, 200)); await d.dismiss(); });
  await page.goto('file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-17.html');
  await page.waitForTimeout(3000);

  // PRINT from step 4
  await page.getByText('Pre-Market Plan').first().click();
  await page.waitForTimeout(1200);
  const popup = page.waitForEvent('popup', { timeout: 5000 }).catch(() => null);
  await page.getByText('Print Morning Checklist').click();
  const pp = await popup;
  console.log('=== PRINT: popup opened?', !!pp);
  if (pp) { await pp.waitForTimeout(1500); await pp.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr4_print.png' }); const t = await pp.evaluate(() => document.body.innerText.slice(0, 700)); console.log(t); await pp.close(); }

  // PRO COCKPIT
  await page.getByText('Pro Cockpit').click();
  await page.waitForTimeout(2500);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr5_pro.png' });
  const pro = await page.evaluate(() => document.body.innerText);
  console.log('=== PRO INNERTEXT (2000 chars) ===');
  console.log(pro.slice(0, 2000));

  // back to Beginner — preserved?
  await page.getByText('Beginner').first().click();
  await page.waitForTimeout(2000);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr5_back.png' });
  const back = await page.evaluate(() => document.body.innerText.slice(0, 400));
  console.log('=== BACK TO BEGINNER ===');
  console.log(back);

  // SETTINGS from beginner
  await page.getByText('Settings & Gates').click();
  await page.waitForTimeout(1500);
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr6_settings.png' });
  const st = await page.evaluate(() => document.body.innerText);
  console.log('=== SETTINGS INNERTEXT (2400 chars) ===');
  console.log(st.slice(0, 2400));
  console.log('=== ERRORS ===', errors.slice(0, 5).join(' || ') || '(none)');
  await browser.close();
})();
