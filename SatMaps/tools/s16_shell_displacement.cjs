#!/usr/bin/env node
/* S-16 V16-01 measurement: how much vertical space does the GLOBAL shell consume
   before Lab's own content begins?

   Audit finding: "The product inserts industry chips, a large mostly empty
   Direction block, market-study prose and a ticker before Lab. In the 1600
   capture the overview ladder is near the bottom and the research queue is
   below the viewport."

   This measures it precisely instead of arguing from a screenshot: open the Lab
   view, then report each element ABOVE #lab-screen - its height, and where the
   Lab content actually starts.

   Usage: node tools/s16_shell_displacement.cjs <artifact.html> <outDir>
*/
const path = require('path');
const fs = require('fs');

const CANDIDATES = [
  path.join('..', 'unidesk_terminal', 'node_modules', 'playwright'),
  'playwright',
  'C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright',
];
function loadPW() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error('playwright not found'); }
const fileUrl = (f) => 'file:///' + path.resolve(f).split(path.sep).join('/');

const ART = process.argv[2];
const OUT = process.argv[3] || 'views/audit/s16';
if (!ART) { console.error('usage: node tools/s16_shell_displacement.cjs <artifact.html> <outDir>'); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = loadPW();
  const browser = await chromium.launch();
  const results = {};
  for (const vp of [{ w: 1600, h: 1000, tag: '1600' }, { w: 1280, h: 900, tag: '1280' }]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    const page = await ctx.newPage();
    await page.goto(fileUrl(ART), { waitUntil: 'load', timeout: 240000 });
    await page.waitForTimeout(2000);

    // navigate to Lab through the real control, not by poking the DOM
    await page.evaluate(() => {
      const link = [...document.querySelectorAll('a,button')]
        .find((el) => /^lab$/i.test((el.textContent || '').trim()));
      if (link) link.click();
    });
    await page.waitForTimeout(2500);
    // if a sub-route is needed
    await page.evaluate(() => { location.hash = '#lab-v1-artboard-18a'; });
    await page.waitForTimeout(2500);

    const m = await page.evaluate(() => {
      const lab = document.getElementById('lab-screen') || document.querySelector('.lab-page');
      if (!lab) return { error: 'no #lab-screen' };
      const labTop = lab.getBoundingClientRect().top + window.scrollY;
      // every element that ENDS above the Lab content starts
      const before = [];
      document.querySelectorAll('body *').forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.height < 4 || r.width < 4) return;
        const top = r.top + window.scrollY, bot = r.bottom + window.scrollY;
        if (bot <= labTop + 1 && bot > 0) {
          // only keep the outermost offenders
          before.push({ id: el.id || null, cls: (el.className || '').toString().slice(0, 60),
            tag: el.tagName.toLowerCase(), top: Math.round(top), h: Math.round(r.height) });
        }
      });
      // dedupe nested: keep only those not contained in another entry
      const out = before.filter((a) => !before.some((b) =>
        b !== a && b.top <= a.top && (b.top + b.h) >= (a.top + a.h) && (b.h > a.h)));
      out.sort((a, b) => a.top - b.top);
      return {
        labTop: Math.round(labTop),
        viewportH: window.innerHeight,
        labVisiblePx: Math.max(0, Math.round(window.innerHeight - (labTop - window.scrollY))),
        displaced: Math.max(0, Math.round(labTop - (window.scrollY || 0))),
        beforeCount: out.length,
        before: out.slice(0, 24),
        scrollW: document.documentElement.scrollWidth,
        clientW: document.documentElement.clientWidth,
      };
    });
    results[vp.tag] = m;
    const shot = path.join(OUT, `s16_lab_displacement_${vp.tag}.png`);
    await page.screenshot({ path: shot });
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, 's16_displacement_report.json'), JSON.stringify(results, null, 2));
  for (const tag of ['1600', '1280']) {
    const r = results[tag];
    console.log(`\n=== ${tag} ===`);
    if (r.error) { console.log('  ' + r.error); continue; }
    console.log(`  Lab content starts at y=${r.labTop}  (viewport ${r.viewportH})`);
    console.log(`  shell occupies ${r.displaced}px before Lab; ${r.labVisiblePx}px of Lab visible in first viewport`);
    console.log(`  horizontal: scrollW=${r.scrollW} clientW=${r.clientW} ${r.scrollW > r.clientW ? '*** OVERFLOW ***' : 'ok'}`);
    console.log('  top offenders:');
    r.before.slice(0, 8).forEach((e) => console.log(`    y=${String(e.top).padStart(5)} h=${String(e.h).padStart(4)}  #${e.id || '(no id)'} .${e.cls.split(' ')[0]}`));
  }
})().catch((e) => { console.error('ERR', e.message); process.exit(2); });