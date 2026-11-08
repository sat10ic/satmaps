const {verifyCoherence} = require('./coherence_verify.cjs');
// SETUPS live verifier (desk redesign round 2, 2026-11-08): hero and funnel numbers against setups.json, the ranked desk table
// (one row per deskBoard name, first row expanded as the full card), card levels and graded bars, the four-cell coach band with
// fired counts from teachers.json, drawers, mobile. Own contexts only; connects to the bounded CDP browser (port 9226).
// Writes interaction_checks.json under design/screens/overhaul/setups/.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/setups');
const checks = [];
const assert = (ok, message, details) => { checks.push({pass: !!ok, message, details}); if (!ok) throw Error(message + ' ' + JSON.stringify(details)); };
// Coach membership, copied from web/src/lib/plain.ts COACHES (kept in step by hand; the test file checks the source).
const COACH_TYPES = {
  Manas: ['MA_PULLBACK', 'HVC_RECLAIM', 'SQUEEZE', 'HTF', 'BASE_ON_BASE', 'D2_CONTINUATION'],
  Umang: ['EP_EVENT', 'EP_DELAYED', 'EP_AHEAD', 'UNVERIFIED', 'REACTOR_SURGE'],
  'Sakata/Homma': ['UNDERCUT_RALLY', 'MA_RECLAIM', 'THREE_BAR_RESET'],
  Chhirag: ['IPO_BREAKOUT', 'IPO_SETUP', 'AVWAP_PP', 'FLAT_BASE_CHEAT', 'ACCUM_IN_BASE'],
};
// The six ledger teacher setups the band shows, by coach, with their plain names (copied from plain.ts TEACHER_PLAIN).
const BAND_TEACHERS = {
  Manas: [['MANAS_SVRO', 'settled-volume breakout (end-of-day only)']],
  Umang: [['UMANG_RECURSION', 'small pullback inside a fresh rise'], ['UMANG_SPURT', 'sudden push off a moving-average cluster']],
  'Sakata/Homma': [['SAKATA_SAN_PO_DELIVERY', 'three-day rest after a big up day, buyers holding'], ['DALTON_3TO1_EOD', 'strong close after a one-sided day (unverified rule)']],
  Chhirag: [['CHHIRAG_MOMENTUM_BURST', 'fast run, sell a quarter at 4× the risk']],
};
const fmtIn = (v) => Number(v).toLocaleString('en-IN', {maximumFractionDigits: 2});
(async () => {
  fs.mkdirSync(out, {recursive: true});
  const browser = await chromium.connectOverCDP(process.env.SETUPS_CDP || process.env.UX_CDP || 'http://127.0.0.1:9226');
  const ctx = await browser.newContext({viewport: {width: 1600, height: 1000}});
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    await page.goto('http://127.0.0.1:5197/#setups');
    await page.locator('.su-drow[data-sym], .su-cc, .su-none').first().waitFor();
    await page.waitForTimeout(400);
    await verifyCoherence(page, 'setups', assert);
    const payload = await page.evaluate(async () => {
      const [s, ms, t] = await Promise.all(['setups', 'market_state', 'teachers'].map(n => fetch(`/data/${n}.json`).then(r => r.json())));
      return {s, ms, t};
    });
    const S = payload.s, TCH = payload.t;
    const ready = S.gateBottleneck.tiers.STRICT_READY, desk = S.deskBoard.length;
    // Hero numbers come from the payload.
    const h1 = (await page.locator('.su-h1').innerText()).replace(/\s+/g, ' ');
    assert(h1.includes(`${ready} setups are ready tonight; ${desk} are on the desk.`), 'Hero headline uses payload ready and desk counts', {h1, ready, desk});
    const h2 = (await page.locator('.su-h2').innerText()).replace(/\s+/g, ' ');
    assert(h2.includes('How to buy now: wait for the price to come back to the trigger'), 'Hero buy line is the payload style', h2);
    // Explainer: one line in the hero, three terms at most (ready, report card, coach).
    const explain = (await page.locator('.su-h3').innerText()).replace(/\s+/g, ' ');
    assert(/ready = .*report card = .*coach = /.test(explain) && explain.length <= 120, 'Hero explainer names three terms, one line', {explain, len: explain.length});
    // Funnel monotone and equal to payload.
    const steps = await page.locator('.su-fnum').allInnerTexts();
    const want = [S.totals.names, S.gateBottleneck.cohorts, S.totals.ready, ready, desk].map(String);
    assert(JSON.stringify(steps) === JSON.stringify(want), 'Funnel numbers equal the payload', {steps, want});
    const nums = steps.map(Number);
    assert(nums.every((n, i) => !i || n <= nums[i - 1]), 'Funnel is monotone', nums);
    const fsent = await page.locator('.su-fsent').innerText();
    const up1 = Math.round(100 * S.since.stats.up1 / S.since.stats.n), stopped = Math.round(100 * S.since.stats.stopped / S.since.stats.n);
    assert(fsent.includes(`Of the last ${S.since.stats.n} triggers over ${S.since.sessions} sessions, ${up1} in 100`) && fsent.includes(`${stopped} in 100 hit their stop`), 'Trigger sentence carries its window and payload shares', fsent);
    // Desk table: one row per deskBoard name, in graded-score order; the first row is the expanded card.
    const expected = [...S.deskBoard].sort((a, b) => (a.graded?.graded_rank ?? 1e9) - (b.graded?.graded_rank ?? 1e9));
    const rowSyms = await page.locator('.su-drow[data-sym]').evaluateAll(els => els.map(e => e.dataset.sym));
    const cardSyms = await page.locator('.su-desk > .su-cc').evaluateAll(els => els.map(e => e.dataset.sym));
    const rowsAll = [...rowSyms, ...cardSyms];
    assert(rowsAll.length === desk, 'Desk shows one line or card per deskBoard name', {rows: rowsAll.length, desk});
    assert(JSON.stringify([...cardSyms, ...rowSyms].sort()) === JSON.stringify(expected.map(r => r.s).sort()), 'Desk names equal the deskBoard names', {cardSyms, rowSyms});
    assert(cardSyms.length === 1 && cardSyms[0] === expected[0].s, 'First row (graded rank 1) starts expanded and is the only card', {cardSyms, first: expected[0].s});
    const rankSeq = await page.locator('.su-drow[data-sym], .su-cc').evaluateAll(els => els.map(e => +e.dataset.rank));
    assert(rankSeq.every((r, i) => r === i + 1), 'Rows are numbered 1..n in order', rankSeq);
    const rowsText = await page.locator('.su-drow[data-sym]').evaluateAll(els => els.map(e => ({s: e.dataset.sym, text: e.textContent})));
    for (const r of rowsText) {
      const x = S.deskBoard.find(d => d.s === r.s), g = x.graded, p = S.stocks[r.s]?.plan;
      assert(g && r.text.includes(`${Math.round(g.score_0_100)}/100`), `${r.s} row shows the report-card number`, {score: g?.score_0_100});
      if (p) assert(r.text.includes(`₹${fmtIn(p.pivot)}`) && r.text.includes(`₹${fmtIn(p.target)}`), `${r.s} row levels equal the plan`, {pivot: p.pivot, target: p.target});
      if (g.presence_state === 'absent_from_presence_list') assert(r.text.includes('big buyers: not on the presence list'), `${r.s} row says not on the presence list (not a measured zero)`, r.text.slice(-120));
    }
    // Expanded card: three levels, graded bars and words, plan prices.
    const cards = await page.locator('.su-cc').evaluateAll(els => els.map(e => ({s: e.dataset.sym, text: e.textContent, weak: e.dataset.weak, rank: e.dataset.rank, graded: !!e.querySelector('.su-subs')})));
    for (const c of cards) {
      const p = S.stocks[c.s]?.plan;
      assert(c.text.includes('BUY AT') && c.text.includes('WRONG BELOW') && c.text.includes('FIRST SELL POINT'), `${c.s} card has the three levels`, c.text.slice(0, 160));
      if (p) assert(c.text.includes(`₹${fmtIn(p.pivot)}`), `${c.s} buy-at price equals the plan pivot`, {pivot: p.pivot});
      const g = S.deskBoard.find(r => r.s === c.s)?.graded ?? S.stocks[c.s]?.graded;
      if (g) assert(c.graded && c.text.includes('/100 report card'), `${c.s} shows graded bars`, {graded: g.score_0_100});
    }
    const top5 = cards.filter(c => +c.rank <= 5 && c.weak === 'true');
    assert(top5.every(c => c.text.includes('ranked by graded score;')), 'Weak top-five cards carry the reason', top5.map(c => c.s));
    // Coach band: four cells; on-desk counts from the payload; fired counts from teachers.json; zero shows the one-line 'none'.
    const band = await page.locator('.su-bcell').evaluateAll(els => els.map(e => ({name: e.querySelector('b').textContent, text: e.textContent.replace(/\s+/g, ' ')})));
    assert(band.length === 4, 'Coach band has four cells', band.map(b => b.name));
    for (const c of band) {
      const types = COACH_TYPES[c.name];
      const n = S.deskBoard.filter(r => types.includes(r.setupType)).length;
      assert(c.text.includes(`on the desk: ${n}`), `${c.name} cell counts its desk names`, {n, text: c.text.slice(0, 120)});
      if (n === 0) assert(c.text.includes('none on the desk tonight'), `${c.name} with nobody on the desk says so in one line`, c.text.slice(0, 160));
      assert(/mood|markets/.test(c.text), `${c.name} cell carries a mood word`, c.text.slice(0, 160));
      for (const [id, name] of BAND_TEACHERS[c.name] ?? []) {
        const fired = TCH.diagnostics?.[id]?.fired;
        assert(fired != null && c.text.includes(`${name} ${fired}`), `${c.name} cell shows the fired count of ${id}`, {fired, text: c.text.slice(0, 200)});
      }
    }
    // One viewport at 1600 (document height) with the default state: first row open, no drawer open.
    const vh = await page.evaluate(() => document.documentElement.scrollHeight);
    assert(vh <= 1000, 'Setups fits one 1600 x 1000 viewport', {vh});
    // Strict toggle filters the desk; both states keep the count visible.
    const allCount = rowsAll.length;
    await page.locator('.su-toggle').filter({hasText: 'Strict'}).click();
    const strictCount = await page.locator('.su-drow[data-sym], .su-cc').count();
    assert(strictCount <= allCount, 'Strict filter never adds names', {allCount, strictCount});
    await page.locator('.su-toggle').filter({hasText: 'one gate near'}).click();
    assert(await page.locator('.su-drow[data-sym], .su-cc').count() === allCount, 'Back to 4 of 4 + one near shows the full desk', {allCount});
    // Expand a second row, then collapse it: the card replaces the row and back.
    if (expected.length > 1) {
      const second = expected[1].s;
      await page.locator(`.su-drow[data-sym="${second}"]`).click();
      assert(await page.locator(`.su-cc[data-sym="${second}"]`).count() === 1, 'Clicking a row expands it into the full card');
      await page.locator(`.su-cc[data-sym="${second}"] .su-cc-close`).click();
      assert(await page.locator(`.su-drow[data-sym="${second}"]`).count() === 1, 'Collapsing returns the row');
    }
    // Every drawer opens and closes.
    const drawers = await page.locator('.su-drawers .mk-tog').evaluateAll(els => els.map(e => e.textContent.trim()));
    for (const label of drawers.filter(t => !/All setups/.test(t))) {
      const tog = page.locator('.su-drawers .mk-tog').filter({hasText: label.replace(/^[▸▾]\s*/, '').slice(0, 24)}).first();
      await tog.click();
      const body = page.locator('#su-drawer');
      await body.waitFor({timeout: 5000});
      assert(await body.isVisible() && (await body.innerText()).trim().length > 20, `Drawer opens: ${label}`);
      await tog.click();
      assert(await page.locator('#su-drawer').count() === 0, `Drawer closes: ${label}`);
    }
    // All setups drawer (modal) and Escape.
    await page.locator('.su-drawers .mk-tog').filter({hasText: 'All setups'}).click();
    assert(await page.getByRole('dialog', {name: 'All setups'}).isVisible(), 'All setups drawer opens');
    await page.keyboard.press('Escape');
    assert(await page.getByRole('dialog', {name: 'All setups'}).count() === 0, 'Escape closes All setups');
    // A card name opens the stock drawer; Escape closes it.
    await page.locator('.su-cc-name').first().click();
    assert(await page.getByRole('dialog').first().isVisible(), 'Card name opens the stock drawer');
    await page.keyboard.press('Escape');
    // A row name opens the stock drawer without expanding the row.
    await page.locator(`.su-drow[data-sym="${expected[expected.length - 1].s}"] .su-rname`).click();
    assert(await page.getByRole('dialog').first().isVisible(), 'Row name opens the stock drawer');
    await page.keyboard.press('Escape');
    // Why drawer on the expanded card opens.
    await page.locator('.su-cc details.su-why summary').first().click();
    assert(await page.locator('.su-cc details.su-why[open] .su-why-body').first().isVisible(), 'Why drawer opens on the card');
    // Mobile: no horizontal overflow.
    for (const width of [390, 768]) {
      await page.setViewportSize({width, height: 1000}); await page.waitForTimeout(300);
      const m = await page.evaluate(() => ({width: innerWidth, scroll: document.documentElement.scrollWidth}));
      assert(m.scroll <= width, `No page overflow at ${width}`, m);
    }
    await page.setViewportSize({width: 1600, height: 1000});
    assert(errors.length === 0, 'No runtime errors', errors);
  } catch (e) { checks.push({pass: false, error: String(e.stack || e)}); }
  finally { await ctx.close(); }
  fs.writeFileSync(path.join(out, 'interaction_checks.json'), JSON.stringify(checks, null, 2));
  console.log(JSON.stringify(checks, null, 2));
  process.exit(checks.every(c => c.pass) ? 0 : 1);
})();
