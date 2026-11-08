// Attribution-ID: attr-satmaps-root-s32-product-review-20261004-001
// Immutable staging artifacts, actual controls; no in-page payload substitution.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {payload} = require('./root_s41_cold_review.cjs');
const {chromium} = require('C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root = path.resolve(__dirname, '..');
const files = process.argv.slice(2).map(f => path.resolve(f));
assert.equal(files.length, 2);
const base = payload(files[0]), replay = payload(files[1]);
assert.deepEqual(replay, base, 'replay injection must not change the EOD payload');
const source = fs.readFileSync(path.join(root, 'ui/js/live_facet.js'), 'utf8').replace(/\r\n/g, '\n');
for (const f of files) assert.ok(fs.readFileSync(f, 'utf8').replace(/\r\n/g, '\n').includes(source), 'current facet source');
(async () => {
  const browser = await chromium.launch({headless: true});
  const report = {cases: [], errors: [], eodConserved: true};
  try {
    for (const width of [1600, 1280]) for (let i = 0; i < files.length; i++) {
      const page = await browser.newPage({viewport: {width, height: width === 1600 ? 1000 : 800}});
      page.on('pageerror', e => report.errors.push(e.message));
      page.on('console', m => {if (m.type() === 'error') report.errors.push(m.text());});
      await page.goto(pathToFileURL(files[i]).href);
      await page.locator('#satmaps-view-nav button[data-view="radar"]').click();
      const facet = page.locator('#live-facet');
      await facet.waitFor({state: 'visible'});
      await page.waitForTimeout(400);
      assert.equal(await facet.locator('.lf-badge').textContent(), i ? 'RESEARCH ONLY' : 'DISABLED');
      assert.ok(await facet.evaluate(e => e.scrollWidth <= e.clientWidth + 1), 'facet horizontal bounds');
      if (i) {
        const doc = await page.evaluate(() => window.LIVE_SHORTLIST);
        assert.equal(doc.source.admissibility, 'research_only');
        assert.equal(await facet.locator('tbody tr').count(), doc.analytics.health.rows.length);
        const renderedSymbols = await facet.locator('tbody tr td:first-child').allTextContents();
        assert.deepEqual(renderedSymbols, doc.analytics.health.rows.map(r => r.symbol));
        assert.ok((await facet.textContent()).includes('frozen session: 2026-10-01'));
        assert.ok((await facet.textContent()).includes('observed session: 2026-10-02'));
        assert.ok((await facet.textContent()).includes('exchange age:'));
        assert.ok((await facet.textContent()).includes('received age:'));
        const summary = facet.locator('summary');
        await summary.focus(); await page.keyboard.press('Enter');
        assert.equal(await summary.locator('..').getAttribute('open'), '');
        assert.ok((await facet.textContent()).includes('Not evaluated'));
        assert.equal(doc.analytics.alerts.false_alert_rate, 'unavailable');
        assert.equal(doc.analytics.alerts.outcome_state, 'not_evaluated');
        await facet.screenshot({path: path.join(root, 'output/playwright', `s32-root-settled-replay-${width}.png`)});
        await summary.click();
        assert.equal(await summary.locator('..').getAttribute('open'), null);
        report.cases.push({width, mode: 'replay', symbols: renderedSymbols, health: doc.analytics.health, analytics: doc.analytics});
      } else {
        const bounds = await facet.locator('.lf-line').evaluate(e => {
          const a = e.getBoundingClientRect(), b = e.parentElement.getBoundingClientRect();
          return {left: a.left - b.left, right: b.right - a.right, scroll: e.scrollWidth, client: e.clientWidth};
        });
        assert.ok(bounds.left >= 0 && bounds.right >= 0 && bounds.scroll <= bounds.client + 1);
        await facet.screenshot({path: path.join(root, 'output/playwright', `s32-root-settled-disabled-${width}.png`)});
        report.cases.push({width, mode: 'disabled'});
      }
      await page.close();
    }
    assert.deepEqual(report.errors, []);
    console.log(JSON.stringify(report, null, 2));
  } finally {await browser.close();}
})().catch(e => {console.error(e.stack); process.exitCode = 1;});
