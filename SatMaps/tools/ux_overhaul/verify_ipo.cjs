const {verifyCoherence} = require('./coherence_verify.cjs');
// IPO v2 contract (brief UX_IPO_V2_VISUAL_2026-11-08): seven cards = nearBuy count, three labelled rules per card, table rows = cards,
// stacked bar sums to the 126 others, drawers mount on open only, mobile stacks. Own contexts only; leaves the supplied CDP browser running.
// Usage: node tools/ux_overhaul/verify_ipo.cjs   (env IPO_CDP, default http://127.0.0.1:9223)
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'design/screens/overhaul/ipo');
const results = [];
const check = (ok, message, details) => { results.push({ pass: !!ok, message, details }); };

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.connectOverCDP(process.env.IPO_CDP || process.env.UX_CDP || 'http://127.0.0.1:9226');
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    await page.goto('http://127.0.0.1:5197/#ipo', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.locator('.ipv2-h2').waitFor({ timeout: 60000 });
    await page.waitForTimeout(1500);

    // payload recomputation (6-month window, real IPOs, nearBuy rule from ipoPlain.tsx)
    const p = await page.evaluate(async () => {
      const D = await fetch('/data/ipo.json').then((r) => r.json());
      const d = new Date(D.session + 'T00:00:00Z'); d.setUTCMonth(d.getUTCMonth() - 6);
      const cut = d.toISOString().slice(0, 10);
      const real = D.items.filter((x) => x.kind === 'ipo' && x.listed >= cut);
      const near = real.filter((x) => x.liq && !(x.retI != null && x.retI < 0) && (x.bo || (x.dist != null && x.dist >= 0 && x.dist <= 5)));
      const rest = real.filter((x) => !near.includes(x));
      const st = (x) => (x.inBase ? 'rest' : x.sma20 != null && x.close >= x.sma20 ? 'up' : 'down');
      const cnt = (k) => rest.filter((x) => st(x) === k).length;
      const names = near.map((x) => x.s).sort();
      const restNames = rest.filter((x) => st(x) === 'rest').map((x) => x.s).sort();
      const closestNames = real.filter((x) => x.dist != null && x.liq).sort((a, b) => Math.abs(a.dist) - Math.abs(b.dist)).slice(0, 4).map((x) => x.s);
      return { real: real.length, near: near.length, others: rest.length, names, rest: cnt('rest'), up: cnt('up'), down: cnt('down'), restNames, closestNames };
    });

    const scrollH = await page.evaluate(() => document.documentElement.scrollHeight);
    check(scrollH <= 1000, 'Fits one viewport at 1600x1000 (drawers closed)', { scrollH });

    const h2 = (await page.locator('.ipv2-h2').innerText()).trim();
    const cards = page.locator('.ipv2-card');
    const nCards = await cards.count();
    const cardNames = await page.$$eval('.ipv2-card header b', (els) => els.map((e) => e.textContent.trim()));
    const pills = await page.$$eval('.ipv2-card .ipv2-pill', (els) => els.map((e) => e.textContent.trim()));
    const worthDom = pills.filter((t) => /^(Watch|Near|Ready)/.test(t)).length;
    if (p.near > 0) {
      check(nCards === p.near, 'Seven cards equal the nearBuy count from the payload', { nCards, near: p.near });
      check([...cardNames].sort().join() === p.names.join(), 'Card names equal the payload nearBuy set', { cardNames, expected: p.names });
    } else {
      check(nCards === Math.min(4, p.closestNames.length), 'Zero-near state shows the 4 closest, labelled', { nCards });
    }
    const expectH2 = p.near
      ? `${p.near} new ${p.near === 1 ? 'listing is' : 'listings are'} near a buy point tonight: ${worthDom ? `${worthDom} ${worthDom === 1 ? 'is' : 'are'} worth watching` : 'none is worth watching'}. ${p.others} others are not.`
      : 'No new listing is near a buy point tonight. Wait.';
    check(h2 === expectH2, 'Hero sentence equals payload counts and the card verdicts (worth watching = Watch, Near or Ready pills)', { h2, expectH2, worthDom });

    // each card: three labelled rules, a shaded zone and a dot
    const rulesOk = await page.$$eval('.ipv2-card svg', (svgs) => svgs.map((s) => {
      const t = [...s.querySelectorAll('text')].map((e) => e.textContent);
      return {
        ipoRule: t.some((x) => x.startsWith('IPO price') || x.startsWith('day-1 close')),
        buyRule: t.some((x) => x.startsWith('buy point ₹')),
        todayRule: t.some((x) => x.startsWith('today ₹')),
        zone: !!s.querySelector('.ipv2-zone'), dot: !!s.querySelector('.ipv2-dot'),
        ruleLines: s.querySelectorAll('.ipv2-ipo, .ipv2-buy').length,
      };
    }));
    check(rulesOk.every((r) => r.ipoRule && r.buyRule && r.todayRule && r.zone && r.dot && r.ruleLines === 2), 'Each card draws the IPO-price and buy-point rules (labelled), the 5% zone and today\'s dot', { rulesOk });
    const collisions=await page.locator('.ipv2-card svg').evaluateAll(svgs=>svgs.flatMap(s=>{
      const labs=[...s.querySelectorAll('[data-chart-label]')].map(e=>({text:e.textContent,box:e.getBBox()})),hits=[];
      for(let i=0;i<labs.length;i++)for(let j=i+1;j<labs.length;j++){const a=labs[i].box,b=labs[j].box;if(a.x<b.x+b.width&&a.x+a.width>b.x&&a.y<b.y+b.height&&a.y+a.height>b.y)hits.push([labs[i].text,labs[j].text]);}
      for(const l of labs)if(l.box.y+l.box.height>40)hits.push(['label enters price path',l.text]);
      return hits;
    }));
    check(collisions.length===0,'Chart labels do not collide with each other or the price path',collisions);
    check(await page.locator('.ipv2-why-chip').count()===nCards,'Every card shows its main why at the top');
    const whyChips=await page.locator('.ipv2-card').evaluateAll(els=>Object.fromEntries(els.map(e=>[e.querySelector('header b').textContent,e.querySelector('.ipv2-why-chip').textContent])));
    check(whyChips.SYMBIOTEC?.includes('above buy point: wait') && whyChips.CREDENT?.includes('deep base, no pocket'),'Why chips surface the breakout and deep-base reasons',whyChips);
    const muted=await page.locator('.ipv2-card.is-muted .ipv2-why-chip').allTextContents();
    check(muted.every(t=>/IPO rules: (no setup|wait)/.test(t)),'Faded cards say why they are faded',muted);

    // what to do table: one row per card, same order
    const rowNames = await page.$$eval('.ipv2-todo tbody tr', (rs) => rs.map((r) => r.querySelector('td').textContent.replace('SME', '').trim()));
    check(rowNames.join() === cardNames.join(), 'What-to-do table rows equal the cards, same order', { rowNames, cardNames });

    // stacked bar: segments sum to the 126 others and equal the payload split
    const seg = await page.$$eval('.ipv2-seg', (bs) => bs.map((b) => ({ k: b.className, n: Number(b.textContent.trim().split(' ')[0]) })));
    const sum = seg.reduce((a, s) => a + s.n, 0);
    const byKind = Object.fromEntries(seg.map((s) => [s.k.includes('is-rest') ? 'rest' : s.k.includes('is-up') ? 'up' : 'down', s.n]));
    check(sum === p.others && byKind.rest === p.rest && byKind.up === p.up && byKind.down === p.down, 'Stacked bar segments sum to the others and match the payload split', { sum, others: p.others, seg, payload: { rest: p.rest, up: p.up, down: p.down } });

    // drawers: five, closed by default, each mounts its content only when opened
    check(await page.locator('.ipv2-dbtn').count() === 5, 'Five drawer buttons exist');
    check(await page.locator('.ipv2-dbody').count() === 0, 'No drawer body is mounted while all drawers are closed');
    check(await page.locator('[data-lf="IPO-OUTCOME-HORIZONS"]').count() === 0, 'Outcome ladder is not mounted while its drawer is closed');

    await page.locator('.ipv2-dbtn', { hasText: /All \d+ listings/ }).click();
    await page.locator('.ipv2-dbody .ip-list .ip-entry').first().waitFor({ timeout: 15000 });
    const entries = await page.locator('.ipv2-dbody .ip-list .ip-entry').count();
    check(entries === p.real, 'All-listings drawer lists every IPO in the window', { entries, real: p.real });
    await page.locator('.ipv2-dbtn', { hasText: /All \d+ listings/ }).click();

    // a stacked-bar part opens the list filtered to that group (resting, not near)
    await page.locator('.ipv2-seg.is-rest').click();
    await page.locator('.ipv2-dbody .ip-list .ip-entry').first().waitFor({ timeout: 15000 });
    const restEntries = await page.locator('.ipv2-dbody .ip-list .ip-entry').count();
    check(restEntries === p.rest, 'Clicking the resting part lists exactly the resting names', { restEntries, rest: p.rest });
    const chip = (await page.locator('.ip-lh').first().textContent()).replace(/\s+/g, ' ');
    check(/resting, not near a buy point/.test(chip), 'The list header names the filtered group in words', { chip });
    await page.locator('.ipv2-dbtn', { hasText: /All \d+ listings/ }).click();

    await page.locator('.ipv2-dbtn', { hasText: 'What changed' }).click();
    await page.locator('.ipv2-dbody .iv-changed').waitFor({ timeout: 15000 });
    check(true, 'What-changed drawer opens and renders');
    await page.locator('.ipv2-dbtn', { hasText: 'What changed' }).click();

    await page.locator('.ipv2-dbtn', { hasText: 'IPOs leading' }).click();
    await page.locator('.ipv2-dbody .iv-rs').waitFor({ timeout: 15000 });
    check(true, 'RS drawer opens and renders');
    await page.locator('.ipv2-dbtn', { hasText: 'IPOs leading' }).click();

    await page.locator('.ipv2-dbtn', { hasText: 'What usually happens' }).click();
    await page.locator('[data-lf="IPO-OUTCOME-HORIZONS"]').waitFor({ timeout: 15000 });
    check(true, 'Outcome ladder drawer opens and renders');
    await page.locator('.ipv2-dbtn', { hasText: 'What usually happens' }).click();

    await page.locator('.ipv2-dbtn', { hasText: 'Learn' }).click();
    await page.locator('.ipv2-dbody h3', { hasText: 'Are IPOs working this year?' }).waitFor({ timeout: 15000 });
    await page.waitForTimeout(800);
    check((await page.locator('.ipv2-dbody [_echarts_instance_]').count()) > 0, 'Learn drawer renders the cohort chart');
    await page.locator('.ipv2-dbtn', { hasText: 'Learn' }).click();

    // a card opens the stock panel; Escape closes it
    if (nCards) {
      await cards.first().click();
      await page.locator('[role="dialog"]').waitFor({ timeout: 15000 });
      check(true, 'Clicking a card opens the IPO panel');
      await page.keyboard.press('Escape');
      await page.waitForTimeout(300);
      check(await page.locator('[role="dialog"]').count() === 0, 'Escape closes the IPO panel');
    }

    const body = await page.locator('.ipv2-hero').innerText();
    check(!/\bNOT YET PROVEN\b/.test(body), 'No NOT YET PROVEN stamp on the face');
    check(!/NEW\s*\n?\s*CLASSIC/.test(await page.locator('.ip-root').innerText()), 'No NEW/CLASSIC toggle on the screen');
    check(errors.length === 0, 'No runtime errors', { errors: errors.slice(0, 5) });
  } catch (e) {
    check(false, 'Verifier ran to completion', { error: String(e).slice(0, 400) });
  }
  try {
    // mobile 390: no horizontal page scroll; cards stack one per row
    const m = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mp = await m.newPage();
    await mp.goto('http://127.0.0.1:5197/#ipo', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await mp.locator('.ipv2-h2').waitFor({ timeout: 60000 });
    await mp.waitForTimeout(1500);
    const sw = await mp.evaluate(() => document.documentElement.scrollWidth);
    check(sw <= 390, 'No horizontal page scroll at 390 wide', { scrollWidth: sw });
    const cols = await mp.evaluate(() => { const g = document.querySelector('.ipv2-cards'); return g ? getComputedStyle(g).gridTemplateColumns.split(' ').length : 0; });
    check(cols === 1, 'Cards stack one per row at 390', { cols });
    await m.close();
  } catch (e) {
    check(false, 'Mobile verifier ran to completion', { error: String(e).slice(0, 300) });
  }
  const failed = results.filter((r) => !r.pass).length;
  const report = { route: 'ipo', contract: 'UX_IPO_V2_VISUAL_2026-11-08', generatedAt: new Date().toISOString(), passed: results.length - failed, total: results.length, results };
  fs.writeFileSync(path.join(out, 'verify_ipo.json'), JSON.stringify(report, null, 2));
  for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'}  ${r.message}`);
  console.log(`${results.length - failed} of ${results.length} pass`);
  await ctx.close();
  process.exit(0);
})();
