// Parent-owned screenshot evidence. Uses the repository's installed Playwright.
// No data writes or authenticated browser profile. Run after frontend edits settle.
const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '../..');
const { chromium } = require(path.join(root, '../unidesk_terminal/node_modules/playwright'));
const base = process.argv[2] || 'http://127.0.0.1:5198';
const out = path.resolve(root, process.argv[3] || 'design/data/rb_vision/pe_parent_review');

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, colorScheme: 'light' });
    const report = {};
    const routes = (process.argv[4] || 'market,tonight,command,setups,lab,ep,ipo').split(',');
    for (const route of routes) {
      const page = await ctx.newPage();
      const errors = [];
      page.on('pageerror', e => errors.push(String(e)));
      let captured = false;
      for (let attempt = 0; attempt < 3 && !captured; attempt++) {
        try {
          await page.goto(`${base}/#${route}`, { waitUntil: 'networkidle', timeout: 60000 });
          await page.waitForTimeout(3000);
          if (route === 'market') await page.locator('[data-pe="market-engine"]').waitFor({ state: 'visible', timeout: 60000 });
          const metrics = await page.evaluate(() => {
            const rect = e => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; };
            const blue = [];
            const elements = document.querySelectorAll('[data-pe], [data-pe] *');
            for (const e of elements) {
              const s = getComputedStyle(e);
              for (const k of ['color', 'backgroundColor', 'borderTopColor', 'fill', 'stroke']) {
                const m = (s[k] || '').match(/^rgba?\((\d+),\s*(\d+),\s*(\d+)/);
                if (m && +m[3] > 150 && +m[3] > +m[1] * 1.4 && +m[3] > +m[2] * 1.25) {
                  blue.push({ pe: e.getAttribute('data-pe'), tag: e.tagName, property: k, value: s[k] });
                  break;
                }
              }
            }
            return {
              viewport: { w: innerWidth, h: innerHeight },
              scrollWidth: document.documentElement.scrollWidth,
              nav: [...document.querySelectorAll('nav a')].map(e => e.textContent.trim()),
              switchboard: [...document.querySelectorAll('[data-pe="switchboard"]')].map(rect),
              columns: [...document.querySelectorAll('.pe-sw-col')].map(rect),
              engineBlue: blue,
              text: document.body.innerText.slice(0, 5500),
            };
          });
          await page.screenshot({ path: path.join(out, `${route}_light.png`) });
          report[route] = { ...metrics, errors };
          if (route === 'market') {
            const opener = page.getByRole('button', { name: 'Open group chart', exact: true });
            if (await opener.count()) {
              await opener.click();
              await page.locator('#mk-move .cv-bub').first().waitFor({ state: 'visible', timeout: 30000 });
              report[route].groupsOpened = await page.locator('#mk-move').getAttribute('open') !== null;
              await page.screenshot({ path: path.join(out, 'market_groups_open.png') });
            }
            const target = page.locator('[data-pe="switch-cell"]').filter({ hasText: /shakeout/i }).first();
            if (await target.count()) {
              await target.hover();
              await page.waitForTimeout(300);
              report[route].dimmedMarks = await page.locator('.is-dim').count();
              report[route].dimmedGroups = await page.locator('#mk-move .cv-bub.is-dim').count();
              report[route].totalGroups = await page.locator('#mk-move .cv-bub').count();
              report[route].highlightProps = await page.locator('#mk-move [data-el="RD-CONST"]').evaluateAll(es => es.map(e => ({ members: e.getAttribute('data-highlight-members'), matches: e.getAttribute('data-highlight-matches') })));
              console.log('brush', JSON.stringify({ props: report[route].highlightProps, dim: report[route].dimmedGroups, total: report[route].totalGroups }));
              await page.screenshot({ path: path.join(out, 'market_switch_hover.png') });
              if (await opener.count()) {
                await page.locator('#mk-move').scrollIntoViewIfNeeded();
                await target.evaluate(el => el.focus({ preventScroll: true }));
                await page.waitForTimeout(300);
                report[route].keyboardDimmedGroups = await page.locator('#mk-move .cv-bub.is-dim').count();
                await page.screenshot({ path: path.join(out, 'market_groups_focus_brush.png') });
                await page.locator('nav a').first().evaluate(el => el.focus({ preventScroll: true }));
                await page.waitForTimeout(300);
                report[route].focusAwayDimmedGroups = await page.locator('#mk-move .cv-bub.is-dim').count();
                await target.evaluate(el => el.focus({ preventScroll: true }));
                await page.waitForTimeout(300);
                report[route].refocusDimmedGroups = await page.locator('#mk-move .cv-bub.is-dim').count();
              }
              report[route].hovered = await target.innerText();
              await target.click();
              await page.waitForTimeout(2000);
              report[route].switchClickHash = await page.evaluate(() => location.hash);
              report[route].filterPill = await page.locator('[data-pe="filter-pill"]').allTextContents();
              await page.screenshot({ path: path.join(out, 'market_switch_clicked.png') });
              const row = page.locator('.cm-tr[role="button"]:visible, [data-el$=".row"]:visible, tbody tr:visible').first();
              if ((await page.evaluate(() => location.hash.startsWith('#command'))) && await row.count()) {
                await row.click();
                await page.locator('.ed-root').waitFor({ state: 'visible', timeout: 15000 });
                await page.waitForTimeout(1000);
                report[route].cardOpen = await page.locator('.ed-root').count();
                report[route].whyFired = await page.locator('.ed-root [data-pe]').allTextContents();
                await page.screenshot({ path: path.join(out, 'filtered_card.png') });
              }
            }
          }
          captured = true;
        } catch (error) {
          console.log(route, 'attempt', attempt + 1, String(error));
          if (attempt === 2) report[route] = { error: String(error), errors };
        }
      }
      fs.writeFileSync(path.join(out, 'metrics.json'), JSON.stringify(report, null, 2));
      if (route === 'ep') {
        const ladder = page.locator('.ohl-root');
        await ladder.waitFor({ state: 'visible', timeout: 30000 });
        await ladder.screenshot({ path: path.join(out, 'ep_ladder_current.png') });
        await ladder.getByRole('combobox', { name: /Router state|Market state/ }).selectOption('UNKNOWN_HISTORY');
        await ladder.screenshot({ path: path.join(out, 'ep_ladder_unknown.png') });
        report[route].ladder = { text: await ladder.innerText(), overflow: await ladder.evaluate(e => ({ client: e.clientWidth, scroll: e.scrollWidth })) };
      }
      console.log(route, captured ? 'captured' : 'FAILED');
      await page.close();
    }
    fs.writeFileSync(path.join(out, 'metrics.json'), JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
