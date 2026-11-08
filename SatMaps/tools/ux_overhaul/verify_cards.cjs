// CARDS v2 verifier (brief design/ux_overhaul/briefs/V2_CARDS_2026-11.md, 8 Nov 2026, Opus).
// cardAgreesWithRow over the 8 SETUPS desk rows (score + verdict) and the top 6 TODAY theme rows (rank), the element manifest of both cards,
// face words (chart labels excluded), fit at 1600x1000, and captures v2_r<N>_stock_1600/390, v2_r<N>_theme_1600/390 under design/screens/overhaul/cards/.
// Usage: node tools/ux_overhaul/verify_cards.cjs [--round N] [--base http://127.0.0.1:5311]. Own browser, own dev server; never touches 5197, 8181, 4173.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const SAT_ROOT = path.resolve(__dirname, '..', '..');
const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const argv = process.argv.slice(2);
let round = 1, base = 'http://127.0.0.1:5311';
for (let i = 0; i < argv.length; i++) { if (argv[i] === '--round') round = Number(argv[++i]); else if (argv[i] === '--base') base = String(argv[++i]); }
const outDir = path.join(SAT_ROOT, 'design', 'screens', 'overhaul', 'cards');
fs.mkdirSync(outDir, { recursive: true });

function cardAgreesWithRow(row, card) {
  const problems = [];
  if (!card) return ['no card hero rendered'];
  if (row.score == null) { if (card.score != null) problems.push(`row has no score, card shows ${card.score}`); }
  else if (card.score !== row.score) problems.push(`score row ${row.score} vs card ${card.score}`);
  if (row.verdict && card.verdict !== row.verdict) problems.push(`verdict row "${row.verdict}" vs card "${card.verdict}"`);
  return problems;
}

const STOCK_MANIFEST = [
  ['SC-HERO', '[data-el="SC-HERO"][data-card-verdict]', 1, 1],
  ['SC-SUBS (4 bars)', '[data-el="SC-SUBS"] li', 4, 4],
  ['SC-LADDER numbers', '[data-el="SC-LADDER"] .scv-nums > span', 4, 4],
  ['SC-LADDER scale bar', '[data-el="SC-LADDER"] .scv-scale', 1, 1],
  ['SC-LADDER distance', '[data-el="SC-LADDER"] [data-card-near]', 1, 1],
  ['SC-COPY inside data-act', '[data-act="1"] [data-el="SC-COPY"]', 1, 1],
  ['SC-PIN', '[data-el="SC-PIN"]', 1, 1],
  ['chart mother pane', '[data-el="SC-CHART"] [data-pane="mother"]', 1, 1],
  ['chart child pane', '[data-el="SC-CHART"] [data-pane="child"]', 1, 1],
  ['chart volume pane', '[data-el="SC-CHART"] [data-pane="vol"]', 1, 1],
  ['level: buy', '[data-el="SC-CHART"] [data-level="buy"]', 1, 1],
  ['level: stop', '[data-el="SC-CHART"] [data-level="stop"]', 1, 1],
  ['level: first sell', '[data-el="SC-CHART"] [data-level="sell"]', 1, 1],
  ['level: AVWAP event', '[data-el="SC-CHART"] [data-level="avwap-event"]', 1, 1],
  ['level: AVWAP base low', '[data-el="SC-CHART"] [data-level="avwap-base"]', 1, 1],
  ['SC-BIG (4 bands)', '[data-el="SC-BIG"] .scv-band', 4, 4],
  ['SC-WHY', '[data-el="SC-WHY"] .scv-why', 1, 4],
  ['SC-EXIT', '[data-el="SC-EXIT"]', 1, 1],
  ['SC-BACKDROP exactly once', '[data-el="SC-BACKDROP"]', 1, 1],
  ['SC-GROUP', '[data-el="SC-GROUP"]', 1, 1],
  ['SC-TICKS >= 5', '[data-el="SC-TICKS"] .scv-tick', 5, 20],
  ['SC-MORE drawer', '[data-el="SC-MORE"]', 1, 1],
  ['no stamps on the face', '[data-el="SC-FACE"] .ed-stamp, [data-el="SC-FACE"] .vstamp', 0, 0],
];
const THEME_MANIFEST = [
  ['TC-HERO', '[data-el="TC-HERO"]', 1, 1],
  ['TC-VERDICT (exit in title)', '[data-el="TC-VERDICT"][title]', 1, 1],
  ['TC-SLOPE', '[data-el="TC-SLOPE"] svg polyline', 1, 1],
  ['TC-BAND', '[data-el="TC-BAND"]', 1, 1],
  ['TC-SWARM (dots or one grey line)', '[data-el="TC-SWARM"]', 1, 1],
  ['TC-READY', '[data-el="TC-READY"]', 1, 1],
  ['TC-SHARE with n', '[data-el="TC-SHARE"][data-n]', 1, 1],
  ['TC-HEAT rows', '[data-el="TC-HEAT"] .tcv-hrow', 1, 12],
  ['TC-TICKS (5 checks)', '[data-el="TC-TICKS"] .scv-tick', 5, 5],
  ['TC-MORE drawer', '[data-el="TC-MORE"]', 1, 1],
];
async function manifest(page, list) {
  const out = [];
  for (const [name, sel, lo, hi] of list) { const n = await page.locator(`.sm-drawer ${sel.split(', ').join(', .sm-drawer ')}`).count(); out.push({ name, n, pass: n >= lo && n <= hi }); }
  return out;
}
async function faceWords(page, sel) {
  return page.locator(sel).first().evaluate((el) => {
    const words = (s) => (s || '').split(/\s+/).filter(Boolean).length;
    const all = words(el.innerText);
    let chart = 0; el.querySelectorAll('svg text, [data-chart-label="1"]:not(svg *)').forEach((t) => { const r = t.getBoundingClientRect(); if (r.width > 0 && r.height > 0) chart += words(t.textContent); });
    const blocks = {}; el.querySelectorAll('[data-el]').forEach((b) => { const k = b.getAttribute('data-el'); if (!blocks[k]) { let w = words(b.innerText); b.querySelectorAll('svg text, [data-chart-label="1"]:not(svg *)').forEach((t) => { w -= words(t.textContent); }); blocks[k] = Math.max(0, w); } });
    let minFont = 99, below12 = 0; el.querySelectorAll('*').forEach((n) => { if (![...n.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim())) return; const b = n.getBoundingClientRect(); if (!b.width || !b.height || n.closest('details:not([open])')) return; const fs = parseFloat(getComputedStyle(n).fontSize); minFont = Math.min(minFont, fs); if (fs < 12) below12++; });
    const r = el.getBoundingClientRect();
    return { minFont, below12, visibleWords: all, chartLabelWords: chart, faceWords: Math.max(0, all - chart), blocks, faceBottom: Math.round(r.bottom), faceHeight: Math.round(r.height) };
  });
}
async function openStock(page, sym) {
  await page.locator(`[data-sym="${sym}"] .su-rname, [data-sym="${sym}"] .su-cc-name`).first().click();
  const hero = page.locator('.sm-drawer [data-el="SC-HERO"]').first();
  await hero.waitFor({ timeout: 20000 });
  return hero.evaluate((el) => ({ score: el.getAttribute('data-card-score'), verdict: el.getAttribute('data-card-verdict') }));
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, args: ['--no-sandbox'] });
  const report = { round, base, at: new Date().toISOString(), desk: [], theme: [], captures: [], errors: [] };
  const pageErrors = [];
  try {
    // ---- stock card from SETUPS, 1600
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage(); page.on('pageerror', (e) => pageErrors.push(e.message));
    await page.goto(`${base}/#setups`);
    await page.locator('.su-drow[data-sym], .su-cc[data-sym]').first().waitFor({ timeout: 60000 });
    await page.waitForTimeout(500);
    const rows = await page.$$eval('.su-drow[data-sym], .su-cc[data-sym]', (els) => els.map((e) => ({ sym: e.getAttribute('data-sym'), score: e.getAttribute('data-score'), verdict: e.getAttribute('data-verdict') })));
    const deskRows = rows.filter((r, i, a) => a.findIndex((x) => x.sym === r.sym) === i);
    for (const row of deskRows) {
      const card = await openStock(page, row.sym);
      const problems = cardAgreesWithRow(row, card);
      report.desk.push({ sym: row.sym, rowScore: row.score, rowVerdict: row.verdict, cardScore: card.score, cardVerdict: card.verdict, pass: !problems.length, problems });
      await page.keyboard.press('Escape'); await page.waitForTimeout(150);
    }
    await openStock(page, 'PTCIL');
    await page.locator('.sm-drawer [data-pane="child"]').first().waitFor({ timeout: 20000 }).catch(() => report.errors.push('PTCIL chart did not render'));
    await page.waitForTimeout(1200);
    report.stockManifest = await manifest(page, STOCK_MANIFEST);
    report.stockWords = await faceWords(page, '.sm-drawer [data-el="SC-FACE"]');
    report.stockFits1000 = report.stockWords.faceBottom <= 1000;
    report.stockBlue = await page.evaluate(() => { const out = []; document.querySelectorAll('.sm-drawer [data-el="SC-FACE"] *').forEach((el) => { const cs = getComputedStyle(el); for (const p of ['color', 'backgroundColor', 'borderTopColor']) { const v = cs[p]; const m = v.match(/rgba?\((\d+), (\d+), (\d+)/); if (m && +m[3] > 180 && +m[1] < 110 && +m[2] < 140) out.push({ tag: el.tagName, cls: el.className && el.className.baseVal === undefined ? el.className : '', p }); } }); return out; });
    await page.screenshot({ path: path.join(outDir, `v2_r${round}_stock_1600.png`) }); report.captures.push(`v2_r${round}_stock_1600.png`);
    // theme card one click from the group line
    const grp = page.locator('.sm-drawer [data-el="SC-GROUP"] button').first();
    if (await grp.count()) { await grp.click(); report.groupLineOpensTheme = await page.locator('.sm-drawer [data-el="TC-HERO"]').first().waitFor({ timeout: 15000 }).then(() => true, () => false); }
    else report.groupLineOpensTheme = 'no group line';
    await ctx.close();

    // ---- stock card 390
    const m = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
    const mp = await m.newPage(); mp.on('pageerror', (e) => pageErrors.push(e.message));
    await mp.goto(`${base}/#setups`);
    await mp.locator('.su-drow[data-sym], .su-cc[data-sym]').first().waitFor({ timeout: 60000 });
    await openStock(mp, 'PTCIL');
    await mp.locator('.sm-drawer [data-pane="child"]').first().waitFor({ timeout: 20000 }).catch(() => report.errors.push('390 chart did not render'));
    await mp.waitForTimeout(1000);
    report.stock390 = await mp.locator('.sm-drawer [data-el="SC-FACE"]').first().evaluate((el) => ({ width: Math.round(el.getBoundingClientRect().width), overflowX: el.scrollWidth - el.clientWidth, svgW: Math.round(el.querySelector('svg.scv-svg')?.getBoundingClientRect().width || 0) }));
    { const hh = await mp.locator('.sm-drawer [data-el="SC-FACE"]').first().evaluate((el) => Math.ceil(el.scrollHeight)); await mp.setViewportSize({ width: 390, height: hh + 80 }); await mp.waitForTimeout(600); }
    await mp.locator('.sm-drawer [data-el="SC-FACE"]').first().screenshot({ path: path.join(outDir, `v2_r${round}_stock_390.png`) }); report.captures.push(`v2_r${round}_stock_390.png`);
    await m.close();

    // ---- theme rows on TODAY (v2 face rows), 1600
    const tctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const tp = await tctx.newPage(); tp.on('pageerror', (e) => pageErrors.push(e.message));
    await tp.goto(`${base}/#today`);
    await tp.locator('.td2-mrow[data-theme]').first().waitFor({ timeout: 60000 });
    await tp.waitForTimeout(500);
    for (let i = 0; i < 6; i++) {
      const loc = tp.locator('.td2-mrow[data-theme]').nth(i);
      const name = await loc.getAttribute('data-theme'); const rowRank = i + 1;
      const rowText = (await loc.innerText()).replace(/\s+/g, ' ');
      const rowRet = (rowText.match(/([+\-−]?\d+\.\d)%/) || [])[1] || null, rowShare = (rowText.match(/(\d+ of \d+ up)/) || [])[1] || null;
      await loc.click();
      const hero = tp.locator('.sm-drawer [data-el="TC-HERO"]').first();
      let cardRank = null, cardName = null; const problems = [];
      try {
        await hero.waitFor({ timeout: 20000 });
        cardRank = Number(await hero.getAttribute('data-card-rank')); cardName = await hero.getAttribute('data-card-name');
        if (cardRank !== rowRank) problems.push(`row #${rowRank} vs card #${cardRank}`);
        if (cardName !== name) problems.push(`row ${name} vs card ${cardName}`);
        const band = (await tp.locator('.sm-drawer [data-el="TC-BAND"]').first().innerText()).replace(/\s+/g, ' ');
        const share = (await tp.locator('.sm-drawer [data-el="TC-SHARE"]').first().innerText()).replace(/\s+/g, ' ');
        const cardRet = (band.match(/([+\-−]?\d+\.\d)%/) || [])[1] || null, cardShare = (share.match(/(\d+ of \d+ up)/) || [])[1] || null;
        if (rowRet && cardRet && rowRet.replace('−', '-') !== cardRet.replace('−', '-')) problems.push(`return row ${rowRet}% vs card ${cardRet}%`);
        if (rowShare && rowShare !== cardShare) problems.push(`share row "${rowShare}" vs card "${cardShare}"`);
        report.theme_detail = (report.theme_detail || []).concat([{ name, rowRet, cardRet, rowShare, cardShare }]);
        if (i === 0) {
          await tp.waitForTimeout(900);
          report.themeManifest = await manifest(tp, THEME_MANIFEST);
          report.themeWords = await faceWords(tp, '.sm-drawer [data-el="TC-FACE"]');
          report.themeFits1000 = report.themeWords.faceBottom <= 1000;
          await tp.screenshot({ path: path.join(outDir, `v2_r${round}_theme_1600.png`) }); report.captures.push(`v2_r${round}_theme_1600.png`);
        }
      } catch (e) { problems.push('no theme hero: ' + e.message.split('\n')[0]); }
      report.theme.push({ name, rowRank, cardRank, pass: !problems.length, problems });
      await tp.keyboard.press('Escape'); await tp.waitForTimeout(150);
      if (await tp.locator('.np-scrim').count()) { await tp.locator('.np-scrim').first().click({ position: { x: 5, y: 5 } }).catch(() => {}); await tp.waitForTimeout(150); }
    }
    await tctx.close();

    // ---- theme card 390
    const t3 = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const p3 = await t3.newPage(); p3.on('pageerror', (e) => pageErrors.push(e.message));
    await p3.goto(`${base}/#today`);
    await p3.locator('.td2-mrow[data-theme]').first().waitFor({ timeout: 60000 });
    await p3.locator('.td2-mrow[data-theme]').first().click();
    await p3.locator('.sm-drawer [data-el="TC-HERO"]').first().waitFor({ timeout: 20000 });
    await p3.waitForTimeout(900);
    report.theme390 = await p3.locator('.sm-drawer [data-el="TC-FACE"]').first().evaluate((el) => ({ width: Math.round(el.getBoundingClientRect().width), overflowX: el.scrollWidth - el.clientWidth }));
    { const hh = await p3.locator('.sm-drawer [data-el="TC-FACE"]').first().evaluate((el) => Math.ceil(el.scrollHeight)); await p3.setViewportSize({ width: 390, height: hh + 80 }); await p3.waitForTimeout(600); }
    await p3.locator('.sm-drawer [data-el="TC-FACE"]').first().screenshot({ path: path.join(outDir, `v2_r${round}_theme_390.png`) }); report.captures.push(`v2_r${round}_theme_390.png`);
    await t3.close();
  } catch (e) {
    report.errors.push(e.message.split('\n')[0]);
  } finally { await browser.close(); }
  report.pageErrors = pageErrors.slice(0, 8);
  report.deskPass = report.desk.filter((r) => r.pass).length;
  report.themePass = report.theme.filter((r) => r.pass).length;
  const mf = (x) => (x || []).filter((r) => !r.pass).map((r) => `${r.name}=${r.n}`);
  fs.writeFileSync(path.join(outDir, `v2_verify_r${round}.json`), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ desk: `${report.deskPass}/${report.desk.length}`, theme: `${report.themePass}/${report.theme.length}`, stockManifestFails: mf(report.stockManifest), themeManifestFails: mf(report.themeManifest),
    stockFaceWords: report.stockWords && report.stockWords.faceWords, themeFaceWords: report.themeWords && report.themeWords.faceWords, stockFits1000: report.stockFits1000, themeFits1000: report.themeFits1000,
    stockBlue: (report.stockBlue || []).length, groupLineOpensTheme: report.groupLineOpensTheme, stock390: report.stock390, theme390: report.theme390, errors: report.errors, pageErrors: report.pageErrors.length, captures: report.captures }));
  const ok = report.deskPass === 8 && report.themePass === 6 && !mf(report.stockManifest).length && !mf(report.themeManifest).length && report.stockWords?.faceWords <= 180 && report.themeWords?.faceWords <= 180 && !report.errors.length;
  process.exitCode = ok ? 0 : 1;
})();
