// Stock card captures (UX stock-card brief, 8 Nov 2026). Own browser, own dev server (port from --base); never touches 5197, 8181, 4173.
// Usage: node tools/ux_overhaul/capture_stock_card.cjs <phase: before|after> --base http://127.0.0.1:5299
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const SAT_ROOT = path.resolve(__dirname, '..', '..');
const argv = process.argv.slice(2);
const phase = argv[0] || 'before';
let base = 'http://127.0.0.1:5299';
for (let i = 1; i < argv.length; i++) if (argv[i] === '--base') base = argv[++i];
const outDir = path.join(SAT_ROOT, 'design', 'screens', 'overhaul', 'stock_card');
fs.mkdirSync(outDir, { recursive: true });
const tag = phase === 'before' ? 'r0' : 'r1';

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, args: ['--no-sandbox'] });
  const result = { phase, setups: null, theme: null };
  try {
    for (const w of [1600, 390]) {
      const ctx = await browser.newContext({ viewport: { width: w, height: w === 1600 ? 1000 : 844 } });
      const page = await ctx.newPage();
      await page.goto(`${base}/#setups`);
      await page.locator('.su-drow[data-sym], .su-cc').first().waitFor({ timeout: 60000 });
      await page.waitForTimeout(500);
      const ptcil = page.locator('[data-sym="PTCIL"] .su-rname, [data-sym="PTCIL"] .su-cc-name').first();
      if (await ptcil.count()) {
        await ptcil.click();
        await page.locator('.sm-drawer').first().waitFor({ timeout: 30000 });
        await page.waitForTimeout(800);
        await page.locator('.sm-drawer').first().screenshot({ path: path.join(outDir, `${tag}_setups_ptcil_${w}.png`) });
        result.setups = await page.locator('.sm-drawer').first().innerText().then((t) => t.slice(0, 1200));
      }
      await ctx.close();
    }
    // Theme card from TODAY top rows (first theme-looking row opened on the TODAY screen).
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    await page.goto(`${base}/#today`);
    await page.waitForTimeout(3000);
    const themeRow = page.locator('.td-row').first();
    if (await themeRow.count()) {
      await themeRow.click().catch(() => undefined);
      await page.waitForTimeout(800);
      const drawer = page.locator('.sm-drawer').first();
      if (await drawer.count()) {
        await drawer.screenshot({ path: path.join(outDir, `${tag}_today_theme_1600.png`) });
        result.theme = await drawer.innerText().then((t) => t.slice(0, 800));
      }
    }
    await ctx.close();
  } finally {
    await browser.close();
  }
  fs.writeFileSync(path.join(outDir, `${tag}_capture_log.json`), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ phase, setupsFirst200: result.setups && result.setups.slice(0, 200), themeCaptured: !!result.theme }));
})().catch((e) => { console.error('CAPTURE ERROR', e.message); process.exit(1); });
