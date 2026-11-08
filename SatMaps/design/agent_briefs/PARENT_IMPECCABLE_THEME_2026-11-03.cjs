const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '../..');
const { chromium } = require(path.join(root, '../unidesk_terminal/node_modules/playwright'));
(async () => {
  const out = path.join(root, 'design/data/rb_vision/impeccable_parent_20261103');
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    for (const theme of ['light', 'dark']) {
      for (const route of ['market', 'tonight', 'ep', 'ipo']) {
        await page.goto(`http://127.0.0.1:5198/#${route}`, { waitUntil: 'networkidle' });
        if (theme === 'dark' && (await page.locator('a.sm-nav-theme').getAttribute('title')).includes('dark')) await page.locator('a.sm-nav-theme').click();
        await page.waitForTimeout(2800);
        const metrics = await page.evaluate(() => ({
          theme: document.documentElement.dataset.theme,
          dry: [...document.querySelectorAll('.iv-vol.is-dry')].map(e => ({ text: e.textContent, color: getComputedStyle(e).color, size: getComputedStyle(e).fontSize, backgrounds: [e, e.parentElement, e.closest('.iv-row')].filter(Boolean).map(p => ({ cls: p.className, background: getComputedStyle(p).backgroundColor })) })),
          charts: [...document.querySelectorAll('.ohl-root svg')].map(e => ({ background: getComputedStyle(e.parentElement).backgroundColor, firstText: [...e.querySelectorAll('text')].slice(0, 3).map(t => getComputedStyle(t).fill) })),
        }));
        results.push({ route, requestedTheme: theme, metrics });
        if (theme === 'dark') await page.screenshot({ path: path.join(out, `${route}_dark_1600.png`) });
      }
    }
    fs.writeFileSync(path.join(out, 'theme_audit.json'), JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
