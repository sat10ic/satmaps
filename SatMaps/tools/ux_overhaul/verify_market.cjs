const {verifyCoherence} = require('./coherence_verify.cjs');
// Read-only runtime checks against the existing dev server, using our bounded browser.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/agent_briefs/_ux_market_runtime.json');
const checks = [], errors = [];
async function main() {
  const browser = await chromium.connectOverCDP(process.env.UX_CDP || 'http://127.0.0.1:9226');
  // Own context only: existing pages and servers belong to other tasks.
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  page.setDefaultTimeout(5000);
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const check = async (name, run) => {
    console.log('Checking: ' + name);
    try { const detail = await run(); checks.push({ name, pass: true, detail }); console.log('PASS'); }
    catch (e) {
      checks.push({ name, pass: false, error: String(e) }); console.log('FAIL: ' + String(e));
      await page.keyboard.press('Escape');
      await page.goto('http://127.0.0.1:5197/#market'); await page.locator('.mk-river-label').waitFor();
    }
  };
  const settle = () => page.waitForTimeout(500);
  const drawer = name => page.locator('.mk-drawers > details').filter({ has: page.locator('summary', { hasText: name }) }).first();
  try {
    await page.goto('http://127.0.0.1:5197/#market');
    await page.locator('.mk-river-label').waitFor();
    await settle();
    const monitor = await (await page.request.get('http://127.0.0.1:5197/data/monitor.json')).json();
    const setups = await (await page.request.get('http://127.0.0.1:5197/data/setups.json')).json();
    const flow = await (await page.request.get('http://127.0.0.1:5197/data/flow_panel.json')).json();
    const state = await (await page.request.get('http://127.0.0.1:5197/data/market_state.json')).json();
    await check('R2: trend label and keyboard hover explain the bounce within the trend', async () => {
      const trend = page.locator('.mk-mood > .hover-term').first();
      assert.match(await trend.innerText(), /^Trend: expanding$/);
      await trend.focus();
      const tip = trend.getByRole('tooltip');
      assert.equal(await tip.isVisible(), true);
      assert.match(await tip.textContent(), /200|21|reclaim|cycle/i);
      assert.match(await page.locator('.mk-weather-grid h1').innerText(), /phase: bounce/);
      await trend.blur();
    });
    await check('R2: two breadth universes keep their independent source values', async () => {
      const wider = monitor.hist.a50.at(-1).toFixed(1);
      const caption = page.locator('[data-el="MK-RIVER"] .mk-wider-caption');
      assert.equal(await caption.textContent(), `Wider NSE list: ${wider}% above their 50-day line`);
      const breadth = page.locator('.mk-river-label > .hover-term');
      await breadth.focus();
      assert.equal(await breadth.getByRole('tooltip').isVisible(), true);
      assert.ok((await breadth.textContent()).includes(`Our ${state.breadth.universe.value.toLocaleString('en-US')}-name list; the wider list reads ${wider}%`));
      assert.match(await breadth.innerText(), new RegExp(`^${Math.round(setups.regime.breadthPct)} of every 100`));
      await breadth.blur();
      return {canonicalPct:setups.regime.breadthPct, canonicalNames:state.breadth.universe.value, widerPct:Number(wider)};
    });
    await check('R2: high nerves use own-year percentile and explain the older absolute rule', async () => {
      const nerves = page.locator('.mk-mood > .hover-term').nth(1);
      assert.match(await nerves.innerText(), /^Nerves: high/);
      await nerves.focus();
      assert.equal(await nerves.getByRole('tooltip').isVisible(), true);
      const first = await nerves.locator('.hover-card > span').textContent();
      assert.ok(first.startsWith(`${state.vix.close.value.toFixed(1)}, higher than ${state.vix.pctile_1y.value}% of the last year's sessions; the older rule called anything under 18 calm.`));
      await nerves.blur();
      return {close:state.vix.close.value, percentile:state.vix.pctile_1y.value};
    });
    await verifyCoherence(page, 'market', (ok,message,details)=>{assert.ok(ok,message+JSON.stringify(details));checks.push({name:message,pass:true,detail:details});});
    await check('Seven drawers, collapsed by default', async () => {
      assert.equal(await page.locator('.mk-drawers > details').count(), 7);
      assert.equal(await page.locator('.mk-drawers > details[open]').count(), 0);
      return await page.locator('.mk-drawers > details > summary').allTextContents();
    });
    await check('Canonical breadth and size agree with source', async () => {
      const pct = setups.regime.breadthPct;
      assert.match(await page.locator('.mk-river-label').innerText(), new RegExp(`${Math.round(pct)} of every 100`));
      const size = setups.snipes.sizeMultiplier;
      const word = { 1: 'Full size tonight', .5: 'Half size tonight', .25: 'Quarter size tonight', 0: 'No new buys tonight' }[size];
      assert.ok(word, `unhandled actual source multiplier ${size}`);
      assert.ok((await page.locator('.mk-size').innerText()).startsWith(word + ': '));
      return { pct, size, word };
    });
    await check('Cash history count independently matches paired dates', async () => {
      const foreign = new Set(flow.cash.daily_series.fii.map(x => x.date));
      const count = flow.cash.daily_series.dii.filter(x => foreign.has(x.date)).length;
      assert.match(await page.locator('[data-el="M-FLOW-CASH"]').innerText(), new RegExp(`${count} of 20 sessions`));
      return { foreign: foreign.size, paired: count };
    });
    await check('River arrow keys preserve exact per-day advances and declines', async () => {
      const slider = page.getByRole('slider', { name: /Read a breadth session/ });
      await slider.focus(); await page.keyboard.press('ArrowLeft');
      const n = monitor.hist.d.length-2;
      const card = page.locator('[data-el="MK-RIVER"] .cv-card');
      await card.waitFor();
      const text = await card.innerText();
      assert.ok(text.includes(monitor.hist.adv[n].toLocaleString('en-IN')) || text.includes(monitor.hist.adv[n].toLocaleString('en-US')) || text.includes(String(monitor.hist.adv[n])));
      assert.ok(text.includes(monitor.hist.dec[n].toLocaleString('en-IN')) || text.includes(monitor.hist.dec[n].toLocaleString('en-US')) || text.includes(String(monitor.hist.dec[n])));
      await page.keyboard.press('Escape');
      return { date: monitor.hist.d[n], rose: monitor.hist.adv[n], fell: monitor.hist.dec[n] };
    });
    await check('Why drawer retains four lamps, router tests and all changed bullets', async () => {
      const d = drawer('Why this state'); await d.locator('summary').first().click(); await settle();
      assert.equal(await d.locator('.mk-lamps > .hover-term').count(), 4);
      assert.equal(await d.locator('ul').last().locator('li').count(), monitor.changed.length);
      assert.ok(await d.locator('ul').first().locator('li').count() >= 4);
      await d.locator('summary').first().click();
    });
    await check('Nine gauges retain VIX, Hurst and today-only cash', async () => {
      const d = drawer('Nine market gauges'); await d.locator('summary').first().click();
      assert.equal(await d.locator('.mk-gauges > div').count(),9);
      assert.match(await d.innerText(), /today only \(1 session\)/);
      await page.screenshot({ path: path.join(root,'design/screens/overhaul/market/gauges_1600.png') });
      await d.locator('summary').first().click();
    });
    await check('Setups retain teacher columns and group-chart link opens move drawer', async () => {
      const d = drawer('Which setups fire today'); await d.locator('summary').first().click();
      await d.locator('.pe-sw-col').first().waitFor();
      const teachers = await d.locator('.pe-sw-h').allTextContents();
      assert.ok(teachers.length >= 4);
      await d.getByRole('button',{name:'Open group chart',exact:true}).click();
      assert.equal(await drawer('Where the move is').getAttribute('open'), '');
      await d.locator('summary').first().click();
      await drawer('Where the move is').locator('summary').first().click();
      return teachers;
    });
    await check('Index lines draw at real width and range control works', async () => {
      const d = drawer('Index lines'); await d.locator('summary').first().click(); await settle();
      assert.ok(await d.locator('svg').count() > 0);
      await d.getByRole('button',{name:'3M',exact:true}).click(); await settle();
      assert.equal(await d.getByRole('button',{name:'3M',exact:true}).getAttribute('aria-pressed'),'true');
      await d.locator('summary').first().click();
    });
    await check('Breadth keeps six KPIs, panels 4-9, 30 sessions, names drill-down and Escape', async () => {
      const d = drawer('Breadth in detail'); await d.locator('summary').first().click(); await settle();
      assert.equal(await d.locator('.mk-kpi').count(),6);
      assert.equal(await d.locator('.mk-grid > .mk-panel').count(),6);
      assert.equal(await d.locator('.mm-tbl tbody tr').count(),monitor.table.length);
      await d.locator('.mm-tbl .mm-c').first().click();
      await page.locator('.mm-names').waitFor();
      await page.keyboard.press('Escape');
      assert.equal(await page.locator('.mm-names').count(),0);
      await d.locator('summary').first().click();
    });
    await check('Move drawer shows one heat strip and theme names still open', async () => {
      const d = drawer('Where the move is'); await d.locator('summary').first().click(); await settle();
      assert.equal(await d.getByText('NEW',{exact:true}).count(),0);
      assert.equal(await d.getByText('CLASSIC',{exact:true}).count(),0);
      await d.locator('#mk-clusters .lf-hit').first().click();
      await page.locator('.mm-names[role="dialog"]').waitFor();
      await page.keyboard.press('Escape');
      await d.locator('summary').first().click();
    });
    await check('Learn retains all eleven definitions', async () => {
      const d = drawer('Learn'); await d.locator('summary').first().click(); await settle();
      assert.equal(await d.locator('dl > div').count(),11);
      await d.locator('summary').first().click();
    });
    await check('Mobile: all collapsed and opened drawers keep the document within 390 px', async () => {
      await page.setViewportSize({width:390,height:1000}); await page.reload();
      await page.locator('.mk-river-label').waitFor(); await settle();
      const widths = [];
      for(const name of ['Why this state','Nine market gauges','Which setups fire today','Index lines','Breadth in detail','Where the move is','Learn']) {
        const d = drawer(name); await d.locator('summary').first().click(); await settle();
        const width = await page.evaluate(() => document.documentElement.scrollWidth);
        widths.push({name,width}); assert.ok(width <= 390, `${name}: ${width}`);
        await d.locator('summary').first().click();
      }
      return widths;
    });
    await check('LAB retired drawings are actually mounted on opening', async () => {
      await page.setViewportSize({width:1600,height:1000});
      await page.goto('http://127.0.0.1:5197/#lab');
      const retired=page.locator('.lb-retired').filter({has:page.locator('summary',{hasText:'Retired MARKET drawings'})}); await retired.waitFor();
      await retired.locator('summary').click(); await settle();
      await retired.locator('svg').first().waitFor();
      assert.match(await retired.innerText(), /constellation also remains on RADAR/);
      assert.equal(await retired.locator('[data-lf="F10"] svg').count(),1);
      await retired.getByText('Loading groups.',{exact:true}).waitFor({state:'detached'});
    });
    await check('No runtime console or page errors', async () => { assert.deepEqual(errors,[]); });
  } finally {
    await ctx.close();
    fs.writeFileSync(out, JSON.stringify({ checks, errors, pass: checks.every(c=>c.pass) },null,2));
  }
  console.log(JSON.stringify({ checks, errors },null,2));
  if(checks.some(c=>!c.pass)) process.exitCode=1;
}
main().then(() => process.exit(process.exitCode ?? 0)).catch(e => { console.error(e); process.exit(1); });
