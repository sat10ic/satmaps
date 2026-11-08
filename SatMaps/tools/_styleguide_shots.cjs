// One-off Playwright capture script for design/previews/newsprint_styleguide.html
// Serves SatMaps/ on http://localhost:8790 (never 8181/4173), shoots each section
// + full page, checks fonts + console errors, then exits.
const path = require('path');
const fs = require('fs');
const http = require('http');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..'); // SatMaps/
const PORT = 8790;
const OUT_DIR = path.join(ROOT, 'design', 'previews', 'styleguide');
fs.mkdirSync(OUT_DIR, { recursive: true });

const MIME = {
  '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript',
  '.woff2': 'font/woff2', '.png': 'image/png', '.svg': 'image/svg+xml',
  '.json': 'application/json', '.txt': 'text/plain',
};

function serve() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      let reqPath = decodeURIComponent(req.url.split('?')[0]);
      if (reqPath === '/') reqPath = '/design/previews/newsprint_styleguide.html';
      const filePath = path.join(ROOT, reqPath);
      if (!filePath.startsWith(ROOT)) { res.writeHead(403); res.end(); return; }
      fs.readFile(filePath, (err, data) => {
        if (err) { res.writeHead(404); res.end('not found: ' + reqPath); return; }
        const ext = path.extname(filePath).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        res.end(data);
      });
    });
    server.listen(PORT, () => resolve(server));
  });
}

const SECTIONS = [
  ['01_colour_tokens', '#s01'],
  ['02_type_scale', '#s02'],
  ['03_rules_shadows_structure', '#s03'],
  ['04_masthead_nav', '#s04'],
  ['05_stat_row', '#s05'],
  ['06_buttons', '#s06'],
  ['07_inputs_select_toggle', '#s07'],
  ['08_stamps_chips', '#s08'],
  ['09_theme_card', '#s09'],
  ['10_rail_blocks', '#s10'],
  ['11_tables', '#s11'],
  ['12_tooltip_popover_menu', '#s12'],
  ['13_banners_empty', '#s13'],
  ['14_drawer_ticket_ruler', '#s14'],
  ['15_chart_grammar', '#s15'],
  ['16_heat_ramp', '#s16'],
  ['17_motion', '#s17'],
  ['18_night_edition', '#s18'],
  ['19_visualization_components', '#s19'],
];

const VIZ_IDS = [
  'beeswarm_violin','treemap','heartbeat','net_breadth_gauge','ad_river','ridgeline',
  'nhnl_bars','thrust_lamp','dial','mcclellan','regime_timeline','rrg_tail',
  'bullet_chart','waffle','calendar_heat','multiclock','sparkline_pivot','rank_bump',
  'slope_chart','member_dot_strip','outcome_beeswarm','freshness_timeline','month_heat_ring',
];

(async () => {
  const server = await serve();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });

  const consoleErrors = [];
  page.on('console', (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
  page.on('pageerror', (err) => consoleErrors.push(String(err)));

  await page.goto(`http://localhost:${PORT}/design/previews/newsprint_styleguide.html`, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => document.querySelectorAll('#viz-grid [data-viz]').length > 20);

  const fontChecks = await page.evaluate(() => ({
    spaceGrotesk: document.fonts.check('13px "Space Grotesk"'),
    spaceGroteskBold: document.fonts.check('700 13px "Space Grotesk"'),
    plexMono: document.fonts.check('13px "IBM Plex Mono"'),
    plexMonoBold: document.fonts.check('700 13px "IBM Plex Mono"'),
  }));

  for (const [name, sel] of SECTIONS) {
    const el = await page.$(sel);
    if (!el) { console.log('MISSING SECTION', sel); continue; }
    const rect = await el.evaluate((node) => {
      const r = node.getBoundingClientRect();
      return { top: r.top + window.scrollY, height: r.height };
    });
    const neededHeight = Math.ceil(rect.height + rect.top + 40);
    await page.setViewportSize({ width: 1440, height: Math.max(neededHeight, 1000) });
    await page.waitForTimeout(50);
    const box = await el.boundingBox();
    if (!box) { console.log('NO BOX', sel); continue; }
    await page.screenshot({
      path: path.join(OUT_DIR, `${name}.png`),
      clip: { x: 0, y: box.y - 4, width: 1440, height: box.height + 8 },
    });
  }
  await page.setViewportSize({ width: 1440, height: 1000 });

  // per-item crops for section 19 (viz cards)
  for (let i = 0; i < VIZ_IDS.length; i++) {
    const slug = VIZ_IDS[i];
    const sel = `[data-viz="${slug}"]`;
    const el = await page.$(sel);
    if (!el) { console.log('MISSING VIZ', slug); continue; }
    const rect = await el.evaluate((node) => {
      const r = node.getBoundingClientRect();
      return { top: r.top + window.scrollY, height: r.height };
    });
    const neededHeight = Math.ceil(rect.height + rect.top + 40);
    await page.setViewportSize({ width: 1440, height: Math.max(neededHeight, 1000) });
    await page.waitForTimeout(30);
    const box = await el.boundingBox();
    if (!box) { console.log('NO BOX', slug); continue; }
    const numStr = String(i + 1).padStart(2, '0');
    await page.screenshot({
      path: path.join(OUT_DIR, `19_${numStr}_${slug}.png`),
      clip: { x: box.x - 2, y: box.y - 2, width: box.width + 4, height: box.height + 4 },
    });
  }
  await page.setViewportSize({ width: 1440, height: 1000 });

  await page.screenshot({ path: path.join(OUT_DIR, '00_full_page.png'), fullPage: true });

  console.log('FONT_CHECKS', JSON.stringify(fontChecks));
  console.log('CONSOLE_ERRORS', JSON.stringify(consoleErrors));

  await browser.close();
  server.close();
})();
