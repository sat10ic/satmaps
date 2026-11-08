const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  await page.goto('file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-17.html');
  await page.waitForTimeout(4000);
  const text = await page.evaluate(() => document.body.innerText);
  console.log('=== INNERTEXT (first 3500 chars) ===');
  console.log(text.slice(0, 3500));
  console.log('=== CONSOLE ERRORS ===');
  console.log(errors.slice(0, 10).join('\n') || '(none)');
  // what buttons are visible above the fold
  const btns = await page.evaluate(() => [...document.querySelectorAll('button, .btn, a[role=button]')].filter(b => b.offsetParent !== null).map(b => (b.innerText || b.title || b.id).trim()).filter(Boolean).slice(0, 40));
  console.log('=== VISIBLE BUTTONS ===');
  console.log(btns.join(' | '));
  await page.screenshot({ path: 'C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit/fr1_cold.png' });
  await browser.close();
})();
