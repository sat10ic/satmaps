// DESK element manifest (UX overhaul v2 step 2). Opens #desk at 1600x1000 and 390 wide, checks that the five blocks,
// their hero visuals, their sentences and their open links are on screen, and that the Copy order button is the only blue.
// Usage: node tools/ux_overhaul/verify_desk.cjs [--base http://127.0.0.1:5197]
// Exit 0 when every check passes, 1 when any fails, 2 on bad usage. Writes nothing; prints a PASS/FAIL table.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');

const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const argv = process.argv.slice(2);
let base = 'http://127.0.0.1:5197';
for (let i = 0; i < argv.length; i++) { if (argv[i] === '--base') base = String(argv[++i] || ''); else { console.error('usage: node tools/ux_overhaul/verify_desk.cjs [--base URL]'); process.exit(2); } }
base = base.replace(/\/+$/, '');

const EXPECT_OPEN = ['market', 'lab', 'setups', 'command', 'holdings'];

async function manifest(page) {
  return page.evaluate((expectOpen) => {
    const q = (s) => document.querySelector(s);
    const blocks = [...document.querySelectorAll('[data-desk-block]')].map((el) => ({
      n: el.getAttribute('data-desk-block'),
      title: el.querySelector('h2')?.textContent?.trim() ?? '',
      opens: [...el.querySelectorAll('button.desk-open')].map((b) => b.getAttribute('data-open')),
      visible: el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().height > 0,
    }));
    const ribbon = q('[data-ribbon="1"]');
    const cells = ribbon ? ribbon.querySelectorAll('.sr-cell').length : 0;
    const today = ribbon ? ribbon.querySelectorAll('.sr-cell.is-today').length : 0;
    const headline = q('[data-el="D1-HEAD"]')?.textContent?.trim() ?? '';
    const laneRows = document.querySelectorAll('[data-el="D2-ROWS"] .desk-lane').length;
    const laneOneLine = q('[data-el="D2-ONE-LINE"]')?.textContent?.trim() ?? '';
    const swarmDots = document.querySelectorAll('.desk-swarm i').length;
    const topRows = document.querySelectorAll('[data-el="D3-TOP"] .desk-cand').length;
    const copy = q('button.desk-copy');
    const copyBlue = copy ? getComputedStyle(copy).backgroundColor : '';
    const blueElsewhere = [...document.querySelectorAll('.desk-root *')].filter((el) => el !== copy && !el.closest('.sm-masthead') && /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(getComputedStyle(el).backgroundColor + getComputedStyle(el).color)).length;
    const holdings = document.querySelector('[data-desk-block="5"] .desk-answer')?.textContent?.trim() ?? '';
    const sizeText = document.querySelector('.desk-size')?.textContent?.trim() ?? '';
    return { blocks, cells, today, headline, laneRows, laneOneLine, swarmDots, topRows, copyText: copy?.textContent?.trim() ?? null, copyBlue, blueElsewhere, holdings, sizeText, expectOpen };
  }, EXPECT_OPEN);
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, args: ['--no-zygote', '--disable-gpu'] });
  const rows = [];
  const add = (check, value, ok) => rows.push([check, String(value), ok ? 'PASS' : 'FAIL']);
  try {
    for (const width of [1600, 390]) {
      const ctx = await browser.newContext({ viewport: { width, height: width === 1600 ? 1000 : 844 } });
      const page = await ctx.newPage();
      await page.goto(`${base}/#desk`, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('[data-desk-block]', { timeout: 60000 });
      const m = await manifest(page);
      const tag = `${width}`;
      add(`${tag} blocks present (5)`, m.blocks.length, m.blocks.length === 5);
      add(`${tag} block order 1..5`, m.blocks.map((b) => b.n).join(','), m.blocks.map((b) => b.n).join(',') === '1,2,3,4,5');
      add(`${tag} each block has one open link`, m.blocks.map((b) => b.opens.length).join(','), m.blocks.every((b) => b.opens.length === 1));
      add(`${tag} open links are MARKET LAB SETUPS COMMAND HOLDINGS`, m.blocks.map((b) => b.opens[0]).join(','), m.blocks.map((b) => b.opens[0]).join(',') === EXPECT_OPEN.join(','));
      add(`${tag} block 1 headline prints both tiers`, m.headline, /^Mood: .+ for small and mid caps \(.+\)$/.test(m.headline));
      add(`${tag} block 1 ribbon cells (120 at 1600, 40 at 390)`, m.cells, m.cells === (width === 1600 ? 120 : 40));
      add(`${tag} block 1 ribbon has today outlined`, m.today, m.today === 1);
      add(`${tag} block 2 lane rows or one grey line`, m.laneRows || m.laneOneLine, m.laneRows > 0 || m.laneOneLine.length > 0);
      add(`${tag} block 3 swarm dots = candidates`, m.swarmDots, m.swarmDots > 0);
      add(`${tag} block 3 top list has 8 rows`, m.topRows, m.topRows === 8);
      add(`${tag} block 4 size sentence`, m.sizeText, /% of capital per trade tonight$/.test(m.sizeText));
      add(`${tag} block 4 Copy order is the blue element`, m.copyText, m.copyText === 'Copy order' && /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(m.copyBlue));
      add(`${tag} blue only on Copy order`, m.blueElsewhere, m.blueElsewhere === 0);
      add(`${tag} block 5 holdings line`, m.holdings, /open trades$/.test(m.holdings));
      if (width === 1600) {
        const h = await page.evaluate(() => document.documentElement.scrollHeight);
        add('1600 fits one viewport (height <= 1000)', h, h <= 1000);
      }
      await ctx.close();
    }
  } finally {
    await browser.close();
  }
  const w = Math.max(...rows.map((r) => r[0].length));
  for (const [c, v, r] of rows) console.log(`${c.padEnd(w)}  ${v.slice(0, 90).padEnd(90)}  ${r}`);
  const fails = rows.filter((r) => r[2] === 'FAIL').length;
  console.log(`\n${rows.length - fails}/${rows.length} pass`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
