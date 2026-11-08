const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '../..');
const { chromium } = require(path.join(root, '../unidesk_terminal/node_modules/playwright'));
const wave = process.argv[2];
if (!wave || !/^[a-z0-9_-]+$/i.test(wave)) throw new Error('A unique evidence wave name is required');
(async () => {
  const out = path.join(root, 'design/data/rb_vision', wave);
  if (fs.existsSync(out)) throw new Error('Refusing to overwrite an evidence wave');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const metrics = [];
  try {
    for (const width of [1600, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      const errors = [];
      page.on('pageerror', e => errors.push(String(e)));
      for (const theme of ['light', 'dark']) {
        for (const route of ['market', 'ipo', 'lab']) {
          await page.goto(`http://127.0.0.1:5198/#${route}`, { waitUntil: 'networkidle' });
          const toggle = page.locator('a.sm-nav-theme');
          const title = await toggle.getAttribute('title');
          if ((theme === 'dark' && title.includes('dark')) || (theme === 'light' && title.includes('light'))) await toggle.click();
          await page.waitForTimeout(3000);
          await page.screenshot({ path: path.join(out, `${route}_${theme}_${width}.png`) });
          metrics.push({ route, theme, width, errors: [...errors], dom: await page.evaluate(() => ({
            nav: [...document.querySelectorAll('nav a')].map(e => ({ text: e.textContent.trim(), href: e.getAttribute('href') })),
            dry: [...document.querySelectorAll('.iv-vol.is-dry')].map(e => ({ color: getComputedStyle(e).color, background: getComputedStyle(e.closest('.iv-row')).backgroundColor, text: e.textContent })),
            peTitles: [...document.querySelectorAll('[data-pe] [title]')].length,
          })) });
        }
      }
      await page.close();
    }
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    await page.goto('http://127.0.0.1:5198/#today', { waitUntil: 'networkidle' });
    const opener = page.getByRole('button', { name: 'Open Computers - Software & Consulting', exact: true });
    await opener.waitFor({ timeout: 20000 });
    await opener.click();
    const table = page.locator('.ed-root table').first();
    await table.waitFor();
    await page.waitForTimeout(3000);
    await page.screenshot({ path: path.join(out, 'group_members.png') });
    metrics.push({ group: await table.evaluate(e => ({
      headers: [...e.querySelectorAll('th')].map(t => ({ text: t.textContent, tab: t.getAttribute('tabindex'), buttons: t.querySelectorAll('button').length, sort: t.getAttribute('aria-sort') })),
      rows: [...e.querySelectorAll('tbody tr')].slice(0, 3).map(t => ({ text: t.textContent.slice(0, 100), tab: t.getAttribute('tabindex'), controls: t.querySelectorAll('button,a,[tabindex]').length })),
    })) });
    await page.close();
  } finally {
    fs.writeFileSync(path.join(out, 'metrics.json'), JSON.stringify(metrics, null, 2));
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
