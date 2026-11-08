const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '../..');
const { chromium } = require(path.join(root, '../unidesk_terminal/node_modules/playwright'));
(async () => {
  const out = path.join(root, 'design/data/rb_vision/pe_native_parent_20261102');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  try {
    const metrics = [];
    for (const width of [1600, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      for (const route of ['ep', 'ipo']) {
        await page.goto(`http://127.0.0.1:5198/#${route}`, { waitUntil: 'networkidle' });
        const ladder = page.locator('.ohl-root');
        await ladder.waitFor();
        const panel = ladder.locator('xpath=..');
        await page.screenshot({ path: path.join(out, `${route}_full_${width}.png`), fullPage: true });
        await panel.screenshot({ path: path.join(out, `${route}_panel_${width}.png`) });
        metrics.push({ route, width, geometry: await panel.evaluate(e => ({ width: e.clientWidth, scroll: e.scrollWidth, height: e.clientHeight, pageWidth: document.documentElement.scrollWidth })), text: await panel.innerText() });
        await ladder.getByRole('combobox', { name: /Router state|Market state/ }).selectOption('UNKNOWN_HISTORY');
        await panel.screenshot({ path: path.join(out, `${route}_populated_${width}.png`) });
      }
      await page.goto('http://127.0.0.1:5198/#market', { waitUntil: 'networkidle' });
      const engine = page.locator('[data-pe="market-engine"]');
      await engine.waitFor();
      await engine.screenshot({ path: path.join(out, `market_engine_${width}.png`) });
      await page.close();
    }
    fs.writeFileSync(path.join(out, 'panel_metrics.json'), JSON.stringify(metrics, null, 2));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
