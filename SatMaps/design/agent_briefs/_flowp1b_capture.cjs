// Bounded Chromium, isolated ephemeral profile, existing real-data MARKET plus source FlowPanel.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
(async () => {
  const dest = path.resolve('design/agent_briefs/_shots_flowp1b');
  fs.mkdirSync(dest, { recursive: true });
  const kind = process.argv[2] || 'market';
  const width = Number(process.argv[3] || 1600);
  const browser = await chromium.launch({
    executablePath: 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-win64/chrome-headless-shell.exe',
    headless: true, args: ['--disable-gpu', '--renderer-process-limit=1', '--disable-extensions',
      '--js-flags=--max-old-space-size=128 --max-semi-space-size=2'],
  });
  try {
    const page = await browser.newPage({ viewport: { width, height: 1000 } });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.hostname !== '127.0.0.1' || /\.env|auth|credential|token|cookie/i.test(url.pathname)) return route.abort();
      return route.continue();
    });
    await page.goto(`http://127.0.0.1:5217/${kind === 'market' ? '#market' : 'panel.html'}`, { waitUntil: 'networkidle', timeout: 60000 });
    await page.screenshot({ path: path.join(dest, `${kind}_${width}x1000.png`) });
    if (width === 390 && kind === 'market') await page.screenshot({ path: path.join(dest, 'market_mobile_top_nav.png'), clip: { x: 0, y: 0, width: 390, height: 200 } });
    const panel = page.getByRole('region', { name: 'Institutional flow context' });
    await panel.getByText('Session 2026-11-06').waitFor({ timeout: 30000 });
    const percent = panel.getByRole('button', { name: '% turnover', exact: true });
    await percent.click();
    const mouse = await percent.getAttribute('aria-pressed') === 'true';
    const rupees = panel.getByRole('button', { name: '₹ cr', exact: true });
    await rupees.focus();
    await page.keyboard.press('Enter');
    const keyboard = await rupees.getAttribute('aria-pressed') === 'true';
    await panel.scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(dest, `${kind}_${width}x1000_flow.png`) });
    const measured = await panel.evaluate(el => ({ width: el.getBoundingClientRect().width, scrollWidth: el.scrollWidth, text: el.innerText,
      bars: el.querySelectorAll('.mf-day').length, tiers: el.querySelectorAll('.mf-cap-chip').length }));
    const doc = { scope: kind, width, errors, mouse_toggle: mouse, keyboard_toggle: keyboard, measured };
    fs.writeFileSync(path.join(dest, `${kind}_${width}_checks.json`), JSON.stringify(doc, null, 2));
    console.log(doc);
    if (!mouse || !keyboard || measured.scrollWidth > measured.width + 1 || errors.length) throw new Error('Browser checks failed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
