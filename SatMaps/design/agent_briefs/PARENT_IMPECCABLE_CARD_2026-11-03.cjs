const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '../..');
const { chromium } = require(path.join(root, '../unidesk_terminal/node_modules/playwright'));
(async () => {
  const out = path.join(root, 'design/data/rb_vision/impeccable_parent_20261103');
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    await page.goto('http://127.0.0.1:5198/#command?eng=SAKATA_SHAKEOUT_RECLAIM', { waitUntil: 'networkidle' });
    const row = page.locator('.cm-tr[role="button"]').first();
    await row.waitFor(); await row.click();
    await page.locator('.ed-root').waitFor();
    await page.waitForTimeout(5500);
    await page.screenshot({ path: path.join(out, 'stock_card_settled.png') });
    const evidence = await page.evaluate(() => ({
      themeControls: [...document.querySelectorAll('[title], [aria-label]')].map(e => ({ tag: e.tagName, title: e.getAttribute('title'), label: e.getAttribute('aria-label'), cls: e.className?.baseVal ?? e.className })).filter(e => /theme|dark|light/i.test((e.title || '') + (e.label || ''))),
      charts: [...document.querySelectorAll('.ed-root svg')].map(e => ({ label: e.getAttribute('aria-label'), role: e.getAttribute('role'), tab: e.getAttribute('tabindex'), text: e.textContent.slice(0, 140), focusableChildren: e.querySelectorAll('[tabindex],button').length })),
      faded: [...document.querySelectorAll('.ed-root .lf-fade')].slice(0, 12).map(e => ({ opacity: getComputedStyle(e).opacity, delay: getComputedStyle(e).animationDelay, tag: e.tagName })),
    }));
    fs.writeFileSync(path.join(out, 'stock_card_settled.json'), JSON.stringify(evidence, null, 2));
    await page.goto('http://127.0.0.1:5198/#market', { waitUntil: 'networkidle' });
    await page.getByRole('button', { name: 'Open group chart', exact: true }).click();
    const bubble = page.locator('#mk-move .cv-bub[data-name="Industrial Products"] circle').first();
    await bubble.waitFor(); await bubble.click();
    await page.locator('.ed-root table').first().waitFor();
    const group = await page.locator('.ed-root table').first().evaluate(e => ({
      headers: [...e.querySelectorAll('th')].map(t => ({ text: t.textContent, tab: t.getAttribute('tabindex'), role: t.getAttribute('role'), buttons: t.querySelectorAll('button').length })),
      rows: [...e.querySelectorAll('tbody tr')].slice(0, 3).map(t => ({ text: t.textContent.slice(0, 100), tab: t.getAttribute('tabindex'), role: t.getAttribute('role'), buttons: t.querySelectorAll('button,a,[tabindex]').length })),
    }));
    fs.writeFileSync(path.join(out, 'group_keyboard.json'), JSON.stringify(group, null, 2));
    await page.screenshot({ path: path.join(out, 'group_members.png') });
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
