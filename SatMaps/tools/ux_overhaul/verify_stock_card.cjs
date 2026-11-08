// Stock card verifier (UX stock-card brief, 8 Nov 2026): cardAgreesWithRow over the 8 SETUPS desk rows and the top 6 TODAY theme rows,
// plus captures of the PTCIL card (SETUPS) at 1600 and 390 and one theme card (TODAY) at 1600.
// Usage: node tools/ux_overhaul/verify_stock_card.cjs [--round N] [--base http://127.0.0.1:5299]
// Own browser and own dev server only; never touches ports 5197, 8181, 4173.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const SAT_ROOT = path.resolve(__dirname, '..', '..');
const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const argv = process.argv.slice(2);
let round = 1, base = 'http://127.0.0.1:5299';
for (let i = 0; i < argv.length; i++) { if (argv[i] === '--round') round = Number(argv[++i]); else if (argv[i] === '--base') base = String(argv[++i]); }
const outDir = path.join(SAT_ROOT, 'design', 'screens', 'overhaul', 'stock_card');
fs.mkdirSync(outDir, { recursive: true });

// The rule: the card hero number equals the row's number, and its verdict word equals the row's verdict word.
// A row with no report card must show no hero number on the card either (the card says "not computed").
function cardAgreesWithRow(row, card) {
  const problems = [];
  if (!card) return ['no card hero rendered'];
  if (row.score == null) { if (card.score != null) problems.push(`row has no score, card shows ${card.score}`); }
  else if (card.score !== row.score) problems.push(`score row ${row.score} vs card ${card.score}`);
  if (row.verdict && card.verdict !== row.verdict) problems.push(`verdict row "${row.verdict}" vs card "${card.verdict}"`);
  return problems;
}

async function openCardFromRow(page, sym) {
  const btn = page.locator(`[data-sym="${sym}"] .su-rname, [data-sym="${sym}"] .su-cc-name`).first();
  await btn.click();
  const hero = page.locator('.sm-drawer .sc-hero').first();
  await hero.waitFor({ timeout: 20000 });
  const card = await hero.evaluate((el) => ({ score: el.getAttribute('data-card-score'), verdict: el.getAttribute('data-card-verdict') }));
  return card;
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, args: ['--no-sandbox'] });
  const report = { round, base, desk: [], theme: [], captures: [], errors: [] };
  const pageErrors = [];
  try {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => pageErrors.push(e.message));
    await page.goto(`${base}/#setups`);
    await page.locator('.su-drow[data-sym], .su-cc[data-sym]').first().waitFor({ timeout: 60000 });
    await page.waitForTimeout(400);
    const rows = await page.$$eval('.su-drow[data-sym], .su-cc[data-sym]', (els) => els.map((e) => ({ sym: e.getAttribute('data-sym'), score: e.getAttribute('data-score'), verdict: e.getAttribute('data-verdict') })));
    const deskRows = rows.filter((r, i, a) => a.findIndex((x) => x.sym === r.sym) === i);
    report.deskRowCount = deskRows.length;
    for (const row of deskRows) {
      const card = await openCardFromRow(page, row.sym);
      const problems = cardAgreesWithRow(row, card);
      report.desk.push({ sym: row.sym, rowScore: row.score, rowVerdict: row.verdict, cardScore: card.score, cardVerdict: card.verdict, pass: problems.length === 0, problems });
      await page.keyboard.press('Escape');
      await page.waitForTimeout(150);
    }
    // captures: PTCIL card at 1600 and 390 (rename of the before-capture names follows the same pattern)
    await openCardFromRow(page, 'PTCIL');
    await page.waitForTimeout(600);
    await page.locator('.sm-drawer').first().screenshot({ path: path.join(outDir, `r${round}_1600.png`) });
    report.captures.push(`r${round}_1600.png`);
    report.ptcilDrawerText = await page.locator('.sm-drawer').first().innerText().then((t) => t.slice(0, 1400));
    report.ptcilFaceWords = await page.locator('.sm-drawer').first().evaluate((el) => { const words = (el.innerText || '').split(/\s+/).filter(Boolean).length; let svg = 0; el.querySelectorAll('svg text').forEach((t) => { const r = t.getBoundingClientRect(); if (r.width > 0 && r.height > 0) svg += (t.textContent || '').split(/\s+/).filter(Boolean).length; }); return { visibleWords: words, chartLabelWords: svg, faceWords: Math.max(0, words - svg) }; });
    await page.keyboard.press('Escape');
    await ctx.close();

    const m = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mp = await m.newPage();
    await mp.goto(`${base}/#setups`);
    await mp.locator('.su-drow[data-sym], .su-cc[data-sym]').first().waitFor({ timeout: 60000 });
    await openCardFromRow(mp, 'PTCIL');
    await mp.waitForTimeout(600);
    await mp.locator('.sm-drawer').first().screenshot({ path: path.join(outDir, `r${round}_390.png`) });
    report.captures.push(`r${round}_390.png`);
    await m.close();

    // theme rows on TODAY: rank in the row ("#N") against the card's own rank
    const tctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const tp = await tctx.newPage();
    tp.on('pageerror', (e) => pageErrors.push(e.message));
    await tp.goto(`${base}/#today`);
    await tp.locator('.td-row').first().waitFor({ timeout: 60000 });
    await tp.waitForTimeout(400);
    const themeRows = await tp.$$eval('.td-row', (els) => els.slice(0, 6).map((e) => ({ text: (e.textContent || '').trim().slice(0, 80), idx: null })));
    for (let i = 0; i < 6; i++) {
      const loc = tp.locator('.td-row').nth(i);
      const label = (await loc.textContent() || '').trim();
      const rowRank = Number((label.match(/^#(\d+)/) || [])[1]);
      await loc.click();
      const hero = tp.locator('.sm-drawer .sc-hero-theme').first();
      let cardRank = null, ok = false, problems = [];
      try {
        await hero.waitFor({ timeout: 20000 });
        cardRank = Number(await hero.getAttribute('data-card-rank'));
        ok = !Number.isNaN(cardRank) && cardRank === rowRank;
        if (!ok) problems.push(`row #${rowRank} vs card rank ${cardRank}`);
        if (i === 0) {
          await tp.waitForTimeout(500);
          await tp.locator('.sm-drawer').first().screenshot({ path: path.join(outDir, `r${round}_theme_1600.png`) });
          report.captures.push(`r${round}_theme_1600.png`);
          report.themeDrawerText = await tp.locator('.sm-drawer').first().innerText().then((t) => t.slice(0, 900));
        }
      } catch (e) { problems.push('no theme hero: ' + e.message.split('\n')[0]); }
      report.theme.push({ rowLabel: label.slice(0, 60), rowRank, cardRank, pass: ok, problems });
      await tp.keyboard.press('Escape');
      await tp.waitForTimeout(150);
    }
    report.themeRowsSeen = themeRows.length;
    await tctx.close();
  } catch (e) {
    report.errors.push(e.message.split('\n')[0]);
  } finally {
    await browser.close();
  }
  report.pageErrors = pageErrors.slice(0, 5);
  report.deskPass = report.desk.filter((r) => r.pass).length;
  report.themePass = report.theme.filter((r) => r.pass).length;
  fs.writeFileSync(path.join(outDir, `verify_r${round}.json`), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ deskPass: `${report.deskPass}/${report.desk.length}`, themePass: `${report.themePass}/${report.theme.length}`, errors: report.errors, pageErrors: report.pageErrors.length, captures: report.captures }));
  process.exitCode = report.deskPass === 8 && report.themePass === 6 && !report.errors.length ? 0 : 1;
})();
