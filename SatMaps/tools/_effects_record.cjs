/* fable: Playwright recorder for design/previews/newsprint_effects.html
   Records one webm per effect (E01..E12) with a scripted interaction, plus
   3 stills (start/mid/end) per effect. Requires the local http.server on
   8792 to already be serving SatMaps/ as document root.
   Run: NODE_PATH=$(npm root -g) node tools/_effects_record.cjs
*/
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const BASE = 'http://localhost:8792/design/previews/newsprint_effects.html';
const OUT = path.join(__dirname, '..', 'design', 'previews', 'effects');
if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });

const VIEWPORT = { width: 1440, height: 900 };

async function withPanel(browser, id, fn) {
  const videoDir = path.join(OUT, '_tmp_' + id);
  fs.mkdirSync(videoDir, { recursive: true });
  const context = await browser.newContext({
    viewport: VIEWPORT,
    recordVideo: { dir: videoDir, size: VIEWPORT },
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForSelector('#' + id, { timeout: 15000 });
  await page.evaluate((elId) => document.getElementById(elId).scrollIntoView({ block: 'start' }), id);
  await page.waitForTimeout(400);

  await page.screenshot({ path: path.join(OUT, id + '_start.png'), clip: await clipOf(page, id) });

  await fn(page, id);

  await page.screenshot({ path: path.join(OUT, id + '_end.png'), clip: await clipOf(page, id) });

  await page.close();
  await context.close();
  // move the recorded video out of the per-context temp dir to a stable name
  const files = fs.readdirSync(videoDir).filter(f => f.endsWith('.webm'));
  if (files.length) {
    fs.renameSync(path.join(videoDir, files[0]), path.join(OUT, id + '.webm'));
  }
  fs.rmSync(videoDir, { recursive: true, force: true });
  if (errors.length) console.log('[' + id + '] console/page errors:', errors.slice(0, 5));
  return errors;
}

async function clipOf(page, id) {
  const box = await page.evaluate((elId) => {
    const el = document.getElementById(elId);
    const r = el.getBoundingClientRect();
    return { x: Math.max(0, r.x), y: Math.max(0, r.y), width: Math.min(r.width, window.innerWidth), height: Math.min(r.height, window.innerHeight - r.y) };
  }, id);
  if (box.height <= 0) return undefined;
  return box;
}

async function midShot(page, id, delayMs) {
  await page.waitForTimeout(delayMs);
  await page.screenshot({ path: path.join(OUT, id + '_mid.png'), clip: await clipOf(page, id) });
}

(async () => {
  const browser = await chromium.launch();
  const results = {};

  results.e01 = await withPanel(browser, 'e01', async (page, id) => {
    await page.click('#e01 button:has-text("5D")');
    await page.waitForTimeout(1000);
    await midShot(page, id, 200);
    await page.click('#e01 button:has-text("21D")');
    await page.waitForTimeout(1000);
    // brush the return axis
    const svg = await page.$('#e01 svg');
    const box = await svg.boundingBox();
    const sc = box.width / 1320;
    await page.mouse.move(box.x + 44 * sc, box.y + 150 * sc);
    await page.mouse.down();
    await page.mouse.move(box.x + 44 * sc, box.y + 330 * sc, { steps: 12 });
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(OUT, id + '_brush.png'), clip: await clipOf(page, id) });
    await page.waitForTimeout(700);
    await page.mouse.up();
    await page.waitForTimeout(600);
    await page.click('#e01 button:has-text("Play")');
    await page.waitForTimeout(3500);
  });

  results.e02 = await withPanel(browser, 'e02', async (page, id) => {
    const svg = await page.$('#e02 svg');
    const box = await svg.boundingBox();
    await page.mouse.move(box.x + 260, box.y + 300);
    await midShot(page, id, 300);
    await page.mouse.click(box.x + 260, box.y + 300); // zoom into a sector
    await page.waitForTimeout(1200);
    await page.click('#e02 button:has-text("5D")');
    await page.waitForTimeout(900);
    await page.click('#e02-crumb span:has-text("All")');
    await page.waitForTimeout(700);
  });

  results.e03 = await withPanel(browser, 'e03', async (page, id) => {
    await page.waitForTimeout(1500);
    await midShot(page, id, 200);
    await page.click('#e03 button:has-text("20D")');
    await page.waitForTimeout(900);
    await page.click('#e03 button:has-text("63D")');
    await page.waitForTimeout(900);
  });

  results.e04 = await withPanel(browser, 'e04', async (page, id) => {
    await page.waitForTimeout(1800);
    const svg = await page.$('#e04 svg');
    const box = await svg.boundingBox();
    await midShot(page, id, 200);
    await page.mouse.move(box.x + box.width * 0.3, box.y + box.height * 0.5);
    await page.waitForTimeout(300);
    await page.mouse.move(box.x + box.width * 0.7, box.y + box.height * 0.5, { steps: 12 });
    await page.waitForTimeout(600);
  });

  results.e05 = await withPanel(browser, 'e05', async (page, id) => {
    await page.waitForTimeout(900);
    await midShot(page, id, 200);
    const rect = await page.$('#e05 svg rect[height="8"]');
    if (rect) { await rect.hover(); }
    await page.waitForTimeout(500);
  });

  results.e06 = await withPanel(browser, 'e06', async (page, id) => {
    await page.waitForTimeout(700);
    await midShot(page, id, 200);
    await page.waitForTimeout(600);
  });

  results.e07 = await withPanel(browser, 'e07', async (page, id) => {
    await page.click('#e07 button:has-text("Play")');
    await page.waitForTimeout(1500);
    await midShot(page, id, 200);
    await page.waitForTimeout(2500);
  });

  results.e08 = await withPanel(browser, 'e08', async (page, id) => {
    const btns = await page.$$('#e08 .panel-controls button');
    if (btns[1]) await btns[1].click();
    await page.waitForTimeout(900);
    await midShot(page, id, 200);
    if (btns[2]) await btns[2].click();
    await page.waitForTimeout(900);
  });

  results.e09 = await withPanel(browser, 'e09', async (page, id) => {
    const chip = await page.$('#e09 .chip-flow');
    if (chip) await chip.click();
    await page.waitForTimeout(900);
    await midShot(page, id, 200);
    await page.waitForTimeout(700);
  });

  results.e10 = await withPanel(browser, 'e10', async (page, id) => {
    await page.waitForTimeout(1200);
    await midShot(page, id, 200);
    await page.hover('#e10 .ticker-item', { force: true, timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(1000);
  });

  results.e11 = await withPanel(browser, 'e11', async (page, id) => {
    await page.click('#e11 button:has-text("Apply halftone")');
    await page.waitForTimeout(600);
    await midShot(page, id, 200);
    await page.waitForTimeout(600);
  });

  results.e12 = await withPanel(browser, 'e12', async (page, id) => {
    await page.waitForTimeout(400);
    // demonstrate cross-highlight by hovering a ticker item on the full page
    await page.evaluate(() => document.getElementById('e10').scrollIntoView());
    const item = await page.$('#e10 .ticker-item');
    if (item) await item.hover({ force: true, timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(500);
    await page.evaluate(() => document.getElementById('e12').scrollIntoView());
    await midShot(page, id, 200);
    await page.waitForTimeout(600);
  });

  await browser.close();

  const allErrors = Object.entries(results).filter(([k, v]) => v.length);
  fs.writeFileSync(path.join(OUT, '_record_report.json'), JSON.stringify(results, null, 2));
  console.log('DONE. Errors by panel:', allErrors.length ? allErrors : 'none');
})();
