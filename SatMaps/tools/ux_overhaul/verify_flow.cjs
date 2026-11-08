const {verifyCoherence} = require('./coherence_verify.cjs');
// FLOW's live payload, interaction, drawer and mobile contract. Own contexts only; leaves the supplied CDP browser running.
// Usage: node tools/ux_overhaul/verify_flow.cjs   (env FLOW_CDP, default http://127.0.0.1:9223)
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/flow');
const checks = [];
const assert = (ok, message, details) => { checks.push({ pass: !!ok, message, details }); if (!ok) throw Error(message + ' ' + JSON.stringify(details)); };
const HOW = 'A darker rust block has more of its names coiled (anything not LOOSE). Each small square inside is one name: solid = tight or ultra-tight, mid grey = near, hollow = loose. A diamond marks a block with an edge case. Click a block, then hover any dot. Esc goes back.';

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.connectOverCDP(process.env.FLOW_CDP || process.env.UX_CDP || 'http://127.0.0.1:9226');
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    await page.goto('http://127.0.0.1:5197/#flow');
    await page.locator('h1.fl-hero').waitFor();
    await page.locator('svg[aria-label="Industries by share of names coiling tight"] g[data-cv-move]').first().waitFor();
    await page.waitForTimeout(800);

    await verifyCoherence(page, 'flow', assert);
    // independent recomputation from the same payloads
    const payload = await page.evaluate(async () => {
      const [s, t] = await Promise.all(['setups', 'today_slice'].map((n) => fetch(`/data/${n}.json`).then((r) => r.json())));
      const rows = (s.flowCohort ?? []).filter((r) => Number.isFinite(r.rmv));
      const trueRmv = new Map(rows.map((r) => [r.s, r.rmvTrue]));
      const tight = (r) => Number.isFinite(r.rmvTrue) && r.rmvTrue <= 15;
      const coiling = (r) => Number.isFinite(r.rmvTrue) && r.rmvTrue <= 25;
      return {
        total: rows.length,
        coiling: rows.filter(coiling).length,
        edges: rows.filter((r) => tight(r) && (r.rsPct ?? 0) >= 75).length,
        blocks: new Set(rows.map((r) => r.ind ?? 'No industry')).size,
        zone: rows.filter((r) => (r.rsPct ?? 0) >= 85 && (trueRmv.get(r.s) ?? Infinity) <= 15).length,
        plotted: rows.length,
        tableRows: Math.min(16, rows.length),
        missingNote: (s.flowCohort ?? []).some((r) => r.rmvTrue == null),
      };
    });

    // hero and rail numbers equal the payload
    const hero = (await page.locator('h1.fl-hero').innerText()).trim();
    const expected = `Of ${payload.total} names on the list, ${payload.coiling} are coiling and ${payload.edges} are both tight and strong.`;
    assert(hero === expected, 'Hero sentence equals payload counts', { hero, expected });
    const railCount = (await page.locator('aside.cv-list h3').first().innerText()).trim();
    assert(railCount.startsWith(`${payload.total} names on the flow list`), 'Rail count equals payload total', { railCount });
    const kpis = await page.locator('.cv-kpis b').allInnerTexts();
    assert(Number(kpis[0]) === payload.coiling && Number(kpis[3]) === payload.edges, 'Rail KPIs equal payload coiling and edge counts', { kpis, payload: [payload.coiling, payload.edges] });

    // one block per industry
    const blocks = await page.locator('svg[aria-label="Industries by share of names coiling tight"] g[data-cv-move]').count();
    assert(blocks === payload.blocks, 'Map blocks equal industries in the list', { blocks, industries: payload.blocks });

    // legend words are the plain set
    /* the legend is styled uppercase, so compare the rendered text in lower case */
    const legend = (await page.locator('.cv-legend').innerText()).toLowerCase();
    for (const word of ['darker = more of its names are coiled', 'solid square = tight', 'grey = near', 'hollow = loose', '◆ = edge case']) {
      assert(legend.includes(word), `Legend carries "${word}"`, { legend });
    }

    // missing-note moved to the hover on the cohort count
    const railHover = page.locator('aside.cv-list h3 .hover-term');
    await railHover.focus();
    const tip = await railHover.locator('[role=tooltip]').innerText();
    assert(tip.includes('Missing from this list') || tip.includes('Nothing missing.') || tip.includes('Missing:'), 'Missing note sits in the cohort-count hover', { tip });
    assert(!(await page.locator('.cv-miss').count()), 'No footer missing line remains');

    // zoom into a block, Esc goes back
    await page.locator('svg[aria-label="Industries by share of names coiling tight"] g[data-cv-move]').first().click();
    assert(await page.locator('.cv-btn', { hasText: 'All industries' }).count() === 1, 'Clicking a block opens it');
    await page.keyboard.press('Escape');
    assert(await page.locator('svg[aria-label="Industries by share of names coiling tight"]').count() === 1, 'Escape returns to all industries');

    // drawers: each opens, renders its chart, closes
    const summaryOf = (t) => page.locator('details.fl-drawer > summary').filter({ hasText: t });
    const ladder = summaryOf('Coil ladder by group');
    await ladder.click();
    assert(await ladder.evaluate((el) => el.parentElement.open), 'Coil ladder drawer opens');
    await page.locator('.cl-root [aria-label="Group by"]').waitFor();
    const ladderRows = await page.locator('.cl-root .cl-row').count();
    const calm = await page.locator('.cl-root .calm, .cl-root [data-calm]').count();
    assert(ladderRows > 0 || calm > 0, 'Ladder draws rows or a calm state', { ladderRows, calm });
    await page.screenshot({ path: path.join(out, 'drawer_ladder_1600.png') });
    await ladder.click();
    assert(!(await ladder.evaluate((el) => el.parentElement.open)), 'Coil ladder drawer closes');

    const scatter = summaryOf('Tight base vs strength');
    await scatter.click();
    assert(await scatter.evaluate((el) => el.parentElement.open), 'Strength drawer opens');
    const plotted = await page.locator('svg[aria-label="Tightness score against strength"] circle').count();
    await verifyCoherence(page, 'flow', assert);
    assert(plotted === payload.plotted, 'Scatter plots every name in the list', { plotted, payload: payload.plotted });
    const tableRows = await page.locator('.fl-table .fl-row').count();
    assert(tableRows === payload.tableRows, 'Closest-names table has the expected rows', { tableRows, expected: payload.tableRows });
    const zoneWord = await page.locator('.fl-ctrl-count').innerText();
    assert(zoneWord.startsWith(`${payload.zone} in the tightest and strongest zone`), 'Zone count equals payload', { zoneWord, zone: payload.zone });
    const yLabel = page.locator('svg[aria-label="Tightness score against strength"] text', { hasText: 'strength (0–100)' });
    assert(await yLabel.count() === 1, 'Strength axis label is plain');
    await page.locator('.fl-ctrl .sm-seg [data-value="rvol"]').click();
    assert(await page.locator('svg[aria-label="Tightness score against strength"] text', { hasText: 'usual volume (capped at 2' }).count() === 1, 'Volume axis switches on');
    await page.locator('.fl-ctrl .sm-seg [data-value="rs"]').click();
    await page.screenshot({ path: path.join(out, 'drawer_scatter_1600.png') });
    await scatter.click();
    assert(!(await scatter.evaluate((el) => el.parentElement.open)), 'Strength drawer closes');

    const how = summaryOf('How to read');
    await how.click();
    const howText = (await page.locator('.fl-howto').innerText()).trim();
    assert(howText === HOW, 'How to read drawer carries the same text');
    await page.screenshot({ path: path.join(out, 'drawer_how_1600.png') });
    await how.click();

    // runtime errors
    assert(errors.length === 0, 'No console or page errors', { errors });

    // mobile
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload();
    await page.locator('h1.fl-hero').waitFor();
    await page.waitForTimeout(800);
    const mob = await page.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, fontPx: getComputedStyle(document.querySelector('h1.fl-hero')).fontSize }));
    assert(mob.scrollWidth <= 390, 'No horizontal scroll at 390 wide', mob);
    await page.screenshot({ path: path.join(out, 'mobile_390.png'), fullPage: false });
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.reload();

    const verdict = { pass: checks.every((c) => c.pass), count: checks.length, checks: checks.map((c) => `${c.pass ? 'PASS' : 'FAIL'} ${c.message}`) };
    fs.writeFileSync(path.join(out, 'verify_flow.json'), JSON.stringify({ ...verdict, payload }, null, 2));
    console.log(checks.map((c) => `${c.pass ? 'PASS' : 'FAIL'}  ${c.message}`).join('\n'));
    console.log(`${checks.length} of ${checks.length} checks ${verdict.pass ? 'pass' : 'FAIL'}`);
  } catch (e) {
    fs.writeFileSync(path.join(out, 'verify_flow.json'), JSON.stringify({ pass: false, error: String(e.message).slice(0, 2000), checks }, null, 2));
    console.log(checks.map((c) => `${c.pass ? 'PASS' : 'FAIL'}  ${c.message}`).join('\n'));
    console.log('FAILED: ' + String(e.message).slice(0, 1500));
    process.exitCode = 1;
  } finally {
    await ctx.close();
  }
  process.exit(process.exitCode ?? 0);
})();
