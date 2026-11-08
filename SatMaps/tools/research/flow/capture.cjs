// Real MARKET browser verification, isolated profile, bounded by bounded.py's job.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
(async () => {
  const dest = path.resolve('design/agent_briefs/_shots_flowp1');
  fs.mkdirSync(dest, { recursive: true });
  const browser = await chromium.launch({
    executablePath: 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-win64/chrome-headless-shell.exe',
    headless: true, args: ['--disable-gpu', '--renderer-process-limit=1', '--disable-extensions',
      '--js-flags=--max-old-space-size=128 --max-semi-space-size=2'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    const errors = [], failedRequests = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('requestfailed', r => failedRequests.push(r.url()));
    const url = process.argv[2] || 'http://127.0.0.1:5207/#market';
    const captureKind = url.includes('/panel.html') ? 'flow_panel_preview' : 'market';
    await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
    const panel = page.getByRole('region', { name: 'Institutional flow context' });
    await panel.getByText('Session 2026-11-06').waitFor({ timeout: 60000 });
    await page.screenshot({ path: path.join(dest, `${captureKind}_1600x1000_rupees.png`) });
    const percent = panel.getByRole('button', { name: '% turnover', exact: true });
    await percent.click();
    if (await percent.getAttribute('aria-pressed') !== 'true') throw new Error('Percentage toggle did not activate');
    await page.screenshot({ path: path.join(dest, `${captureKind}_1600x1000_turnover.png`) });
    const rupees = panel.getByRole('button', { name: '₹ cr', exact: true });
    await rupees.focus();
    await page.keyboard.press('Enter');
    if (await rupees.getAttribute('aria-pressed') !== 'true') throw new Error('Keyboard toggle did not activate');
    const desktop = await panel.evaluate(el => ({ width: el.getBoundingClientRect().width, scrollWidth: el.scrollWidth, text: el.innerText,
      colors: [...new Set([el, ...el.querySelectorAll('*')].map(node => getComputedStyle(node).color))] }));
    await page.setViewportSize({ width: 390, height: 1000 });
    const mobile = await panel.evaluate(el => ({ width: el.getBoundingClientRect().width, scrollWidth: el.scrollWidth }));
    await page.screenshot({ path: path.join(dest, `${captureKind}_390x1000.png`) });
    fs.writeFileSync(path.join(dest, 'browser_checks.json'), JSON.stringify({
      url: page.url(), capture_scope: captureKind, desktop, mobile, errors, failedRequests,
      mouse_toggle: true, keyboard_toggle: true,
    }, null, 2));
    if (errors.length || desktop.scrollWidth > desktop.width + 1 || mobile.scrollWidth > mobile.width + 1) throw new Error('Browser errors or panel overflow; see browser_checks.json');
    console.log('MARKET verified at 1600x1000 and 390x1000; mouse and keyboard toggles passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
