const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '../..');
const { chromium } = require(path.join(root, '../unidesk_terminal/node_modules/playwright'));
(async () => {
  const out = path.join(root, 'design/data/rb_vision/impeccable_parent_20261103');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    for (const width of [1600, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      for (const route of ['market', 'tonight', 'ep', 'ipo']) {
        await page.goto(`http://127.0.0.1:5198/#${route}`, { waitUntil: 'networkidle' });
        await page.waitForTimeout(1200);
        const entry = { route, width };
        entry.dom = await page.evaluate(() => ({
          pageWidth: document.documentElement.scrollWidth,
          viewport: innerWidth,
          theme: { html: document.documentElement.outerHTML.slice(0, 400), body: document.body.className },
          buttons: [...document.querySelectorAll('button')].slice(0, 18).map(e => ({ name: e.getAttribute('aria-label') || e.textContent.trim(), title: e.title })),
          smallTargets: [...document.querySelectorAll('button, a, select, [role="button"]')].map(e => { const r = e.getBoundingClientRect(); return { text: (e.getAttribute('aria-label') || e.textContent).trim().slice(0, 80), w: r.width, h: r.height, tag: e.tagName }; }).filter(e => e.w > 0 && e.h > 0 && (e.w < 24 || e.h < 24)),
        }));
        const ladder = page.locator('.ohl-root');
        if (await ladder.count()) {
          await ladder.getByRole('combobox', { name: /Router state|Market state/ }).selectOption('UNKNOWN_HISTORY');
          await ladder.locator('xpath=..').screenshot({ path: path.join(out, `${route}_unknown_${width}.png`) });
          const plot = ladder.locator('svg').first();
          entry.plot = await plot.evaluate(e => ({ client: e.clientWidth, rect: e.getBoundingClientRect().width, tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'), label: e.getAttribute('aria-label') }));
        }
        await page.screenshot({ path: path.join(out, `${route}_${width}.png`) });
        results.push(entry);
      }
      await page.close();
    }
    fs.writeFileSync(path.join(out, 'browser_audit.json'), JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
