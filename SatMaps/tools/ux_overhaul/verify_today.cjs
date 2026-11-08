// TODAY verifier (UX overhaul brief 5). Usage: node tools/ux_overhaul/verify_today.cjs [--cdp http://127.0.0.1:9226] [--base http://127.0.0.1:5197]
// Read-only against the app: it clicks toggles and opens drawers, never writes data. Exit 1 when any check fails.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');

const argv = process.argv.slice(2);
let cdp = 'http://127.0.0.1:9226', base = 'http://127.0.0.1:5197';
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--cdp') cdp = String(argv[++i]);
  else if (argv[i] === '--base') base = String(argv[++i]);
}

const results = [];
const check = (name, ok, detail) => results.push({ name, ok: !!ok, detail: detail ?? '' });

(async () => {
  const browser = await chromium.connectOverCDP(cdp);
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await context.newPage();
  try {
    await page.goto(`${base}/#today`, { waitUntil: 'networkidle' });
    await page.waitForSelector('.td-root .td-hero-s', { timeout: 20000 });
    await page.waitForTimeout(1200);

    // 1. Hero equals the emerging count and the top row.
    const hero = (await page.textContent('.td-hero-s')) ?? '';
    const headerText = (await page.textContent('.em-strip .sm-flag-bar')) ?? '';
    const headerN = Number((/·\s*(\d+)\s+themes?/.exec(headerText) ?? [])[1] ?? NaN);
    const heroN = /^No theme/.test(hero) ? 0 : Number((/^(\d+)\s+themes?/.exec(hero) ?? [])[1] ?? NaN);
    check('hero count equals emerging count', heroN === headerN, `hero ${heroN} vs header ${headerN}`);

    const rowNames = await page.$$eval('.td-themes .td-row .td-nm', (els) => els.map((e) => (e.childNodes[0] && e.childNodes[0].textContent ? e.childNodes[0].textContent.trim() : '') || (e.textContent ?? '').trim()));
    const topShort = (rowNames[0] ?? '').split(' - ')[0].trim();
    check('hero leader equals top row', topShort && hero.includes(topShort), `top row "${topShort}" in hero`);

    // 2. Six cards and six rows (or fewer when the data has fewer).
    const cards = await page.$$eval('.em--new', (els) => els.length);
    check('six emerging cards (or all if fewer)', cards === Math.min(6, headerN), `cards ${cards}, emerging ${headerN}`);
    const rows = await page.$$eval('.td-themes .td-row', (els) => els.length);
    check('six top rows', rows === 6, `rows ${rows}`);

    // 3. Minimum count: every share under 5 says n too small; no share of 5 or more does.
    const shareTexts = await page.$$eval('.td-share b', (els) => els.map((e) => e.textContent ?? ''));
    let minNBad = [];
    for (const t of shareTexts) {
      const m = /(\d+) of (\d+)/.exec(t);
      if (!m) continue;
      const n = Number(m[2]);
      const small = /n too small/.test(t);
      if ((n < 5) !== small) minNBad.push(t);
    }
    check('n under 5 says n too small, n of 5+ does not', minNBad.length === 0, minNBad.length ? minNBad.join(' | ') : `${shareTexts.length} shares checked`);

    // 4. Rule 5: a top-5 row whose share is under half carries its reason.
    const weakTop = await page.$$eval('.td-themes .td-row', (rs) => rs.slice(0, 5).map((r) => {
      const m = /(\d+) of (\d+)/.exec(r.querySelector('.td-share b')?.textContent ?? '');
      return { weak: !!m && Number(m[2]) >= 5 && Number(m[1]) / Number(m[2]) < 0.5, reason: !!r.querySelector('.td-reason') };
    }));
    check('weak top-5 rows carry a reason', weakTop.every((w) => !w.weak || w.reason), JSON.stringify(weakTop.map((w) => (w.weak ? (w.reason ? 'weak+reason' : 'weak-NO-reason') : 'ok'))));

    // 5. Rank basis is stated in words on the header.
    const basis = (await page.textContent('.td-themes .sm-flag-bar')) ?? '';
    check('top list header states its rank basis', /ranked by return weighted by money traded/i.test(basis), basis.trim().slice(0, 90));

    // 6. More filters popover opens with eight sort options, then closes.
    await page.getByRole('button', { name: /More filters/ }).click();
    const pop = await page.$('.td-more-pop');
    const opts = pop ? await page.$$eval('.td-more-pop select option', (os) => os.length) : 0;
    check('More filters popover opens with 8 sort options', !!pop && opts === 8, `options ${opts}`);
    await page.getByRole('button', { name: /More filters/ }).click();
    check('More filters popover closes', !(await page.$('.td-more-pop')));

    // 7. Drawers: What the words mean, Older views (retired) with five rows and a LAB link.
    await page.getByRole('button', { name: /What the words mean/ }).click();
    check('What the words mean drawer opens', !!(await page.$('.np-gloss')));
    await page.getByRole('button', { name: /What the words mean/ }).click();
    await page.getByRole('button', { name: /Older views/ }).click();
    const olderRows = await page.$$eval('.td-older-row', (els) => els.length);
    const labLink = !!(await page.$('.td-older button'));
    check('Older views drawer lists 5 retired views with a LAB link', olderRows === 5 && labLink, `rows ${olderRows}, link ${labLink}`);
    await page.getByRole('button', { name: /Older views/ }).click();

    // 8. A row opens the group drawer; Escape closes it.
    await page.click('.td-themes .td-row');
    const dialog = await page.waitForSelector('[role=dialog][aria-modal=true]', { timeout: 8000 }).catch(() => null);
    check('row opens the group drawer', !!dialog);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(300);
    check('Escape closes the drawer', !(await page.$('[role=dialog][aria-modal=true]')));

    // 9. Visual: the river is on the face and carries a today marker.
    check('theme river on the face', !!(await page.$('.td-river-svg')));
  } catch (e) {
    check('verifier ran to the end', false, String(e && e.message ? e.message : e).slice(0, 200));
  }

  // 10. Phone width: no page-level horizontal scroll; controls stay inside the viewport.
  try {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForSelector('.td-root .td-hero-s', { timeout: 20000 });
    await page.waitForTimeout(800);
    const scroll = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, win: window.innerWidth }));
    check('390 wide: no page horizontal scroll', scroll.doc <= scroll.win, `scrollWidth ${scroll.doc} vs ${scroll.win}`);
    const controls = await page.evaluate(() => { const c = document.querySelector('.td-controls'); return c ? c.getBoundingClientRect().right <= window.innerWidth + 1 : false; });
    check('390 wide: controls inside the viewport', controls);
  } catch (e) {
    check('390 check ran', false, String(e && e.message ? e.message : e).slice(0, 200));
  }

  await context.close();
  await browser.close().catch(() => {});

  let fails = 0;
  for (const r of results) {
    if (!r.ok) fails++;
    console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.detail ? '  [' + r.detail + ']' : ''}`);
  }
  console.log(`${results.length - fails}/${results.length} passed`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error('verify_today failed:', e.message); process.exit(1); });
