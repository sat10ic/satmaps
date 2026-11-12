// TODAY v2 element manifest (overhaul v2 grammar pass; brief design/ux_overhaul/briefs/V2_TODAY_2026-11.md §5).
// Opens #today at 1600x1000 and 390 wide; checks the two-tier band, the answer headline, every block's picture on the face,
// min-count and rank-basis rules, the state tag on every list, the drawers, the word budget (<= 180 words outside svg / hovers /
// closed drawers / chart labels), visuals on the face, height, blue, and that a row opens the group drawer.
// The v1 verifier (brief 5, 16 checks) is superseded; its runs stay in design/agent_briefs/_ux_today_verify_r*.txt.
// 9 Nov repair (review _V2_TODAY_REVIEW_2026-11-09.md): runs on Windows and Linux; adds the climb label/line, today's mood cell,
// the restored above-50 mark, one scope line, no repeated row text, dark mode contrast, and two simulated payload states
// (half-written today_slice.json, missing mood files) served by request interception. No data file is touched.
// Usage: node tools/ux_overhaul/verify_today.cjs [--base http://127.0.0.1:5197]
// Exit 0 when every check passes, 1 when any fails, 2 on bad usage. Writes nothing; prints a PASS/FAIL table.
const fs = require('node:fs');
const path = require('node:path');
const WIN_PW = 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright';
const WIN_EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const isWin = process.platform === 'win32';
let pw;
for (const c of isWin ? [WIN_PW, 'playwright'] : ['playwright', '/opt/node22/lib/node_modules/playwright', '/usr/lib/node_modules/playwright', '/usr/local/lib/node_modules/playwright']) { try { pw = require(c); break; } catch { /* next */ } }
if (!pw) { console.error('playwright not found'); process.exit(2); }
const { chromium } = pw;
const EXE = isWin && fs.existsSync(WIN_EXE) ? WIN_EXE : undefined;
const SLICE = path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'today_slice.json');
const argv = process.argv.slice(2);
let base = process.env.UX_BASE || 'http://127.0.0.1:5197';
for (let i = 0; i < argv.length; i++) { if (argv[i] === '--base') base = String(argv[++i] || ''); else { console.error('usage: node tools/ux_overhaul/verify_today.cjs [--base URL]'); process.exit(2); } }
base = base.replace(/\/+$/, '');

function manifest() {
  const q = (s) => document.querySelector(s);
  const qa = (s) => [...document.querySelectorAll(s)];
  const txt = (s) => q(s)?.textContent?.replace(/\s+/g, ' ').trim() ?? '';
  const vis = (el) => { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  let words = 0, strict = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const el = n.parentElement; const t = n.nodeValue.trim();
    if (!t || !el) continue;
    if (el.closest('svg,nav,.sm-masthead,.mast,[role=tooltip],.hover-card,script,style')) continue;
    const closed = el.closest('details:not([open])');
    if (closed && !closed.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const k = t.split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).length;
    strict += k;
    if (!el.closest('[data-chart-label]')) words += k;
  }
  const ribbon = q('[data-ribbon="1"]');
  const blue = qa('.td2-root *').filter((el) => vis(el) && !el.closest('.sm-masthead,nav,.mast') && /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(getComputedStyle(el).backgroundColor + getComputedStyle(el).color + getComputedStyle(el).fill + getComputedStyle(el).borderTopColor)).length;
  const rows = qa('[data-el="TD2-MOVES"] [data-theme]');
  const climbs = qa('[data-el="TD2-CLIMB"] [data-climb]');
  const shares = qa('[data-el="TD2-SHARE"]');
  const visuals = ['[data-ribbon="1"]', '[data-el="TD2-BREADTH"] .td2-bbar', '[data-el="TD2-MOVES"] [data-theme] svg.td2-rib','[data-el="TD2-SHARE"] .td2-cells', '[data-el="TD2-CLIMB"] svg, [data-el="TD2-CLIMB"] .td2-grey', '[data-el="TD2-SCATTER"] svg'].filter((s) => vis(q(s))).length;
  const head = txt('[data-el="TD2-HEAD"]');
  return {
    mood: txt('[data-el="TD2-MOOD"]'),
    cells: ribbon ? ribbon.querySelectorAll('.sr-cell').length : 0, today: ribbon ? ribbon.querySelectorAll('.sr-cell.is-today').length : 0,
    head, headWords: head.split(/\s+/).filter(Boolean).length,
    breadth: qa('[data-el="TD2-BREADTH"] [data-seg]').length,
    rows: rows.length,
    rowsOk: rows.every((r) => r.querySelectorAll('svg.td2-rib [data-bar]').length === 20 && r.querySelectorAll('svg.td2-rib [data-today]').length === 1),
    movesHead: txt('[data-el="TD2-MOVES"] h2'),
    shares: shares.length,
    sharesOk: shares.every((e) => Number(e.dataset.n) >= 5 ? !/n too small/.test(e.textContent) : (/n too small/.test(e.textContent) && e.dataset.unranked === 'true')),
    shareRepeat: shares.filter((e) => /\bup (today|over)\b/.test(e.querySelector('.td2-sl')?.textContent ?? '')).length,
    climbs: climbs.length, climbGrey: txt('[data-el="TD2-CLIMB"] .td2-grey'), climbHead: txt('[data-el="TD2-CLIMB"] h2'),
    climbOk: climbs.every((r) => r.querySelectorAll('svg [data-pt]').length >= 3 && !!r.querySelector('.viz-heat-cells')),
    climbSmallOk: climbs.every((r) => Number(r.dataset.n) >= 5 || (r.classList.contains('is-small') && /n too small/.test(r.title))) && (climbs.every((r) => Number(r.dataset.n) >= 5) || /n too small/.test(txt('[data-el="TD2-CLIMB"] .td2-ckey'))),
    climbRowRepeat: climbs.filter((r) => /n too small/.test(r.textContent)).length,
    climbCap: txt('[data-el="TD2-CLIMB"] .td2-ccap'),
    climbLines: climbs.map((r) => { const c = (k) => r.querySelector(`[data-pt-kind="${k}"]`); const y = (k) => c(k) ? Number(c(k).getAttribute('cy')) : null;
      const n = Number((r.querySelector('.td2-cl')?.textContent.match(/▲\s*(\d+)/) || [])[1]);
      return { name: r.dataset.climb, n, y3: y('3m'), y1w: y('1w'), yNow: y('today'), back: r.dataset.fellback === '1', backTxt: !!r.querySelector('.td2-back'), clColor: getComputedStyle(r.querySelector('.td2-cl')).color, endFilled: c('1w') ? getComputedStyle(c('1w')).fill : '', nowFill: c('today') ? getComputedStyle(c('today')).fill : '' }; }),
    pageBg: getComputedStyle(document.body).backgroundColor,
    todayCell: ribbon ? (ribbon.querySelector('.sr-cell.is-today')?.className ?? '') : '',
    above50: txt('[data-el="TD2-ABOVE50"]'), moodTitle: q('[data-el="TD2-MOOD"]')?.getAttribute('title') ?? '',
    scope: txt('[data-el="TD2-SCOPE"]'),
    h2Tags: qa('[data-el="TD2-MOVES"] h2, [data-el="TD2-CLIMB"] h2, [data-el="TD2-SCATTER"] h2').filter((e) => /all states/.test(e.textContent)).length,
    scatterHead: txt('[data-el="TD2-SCATTER"] h2'),
    barFill: (() => { const b = q('[data-el="TD2-MOVES"] .td2-b.is-up:not(.is-today)'); return b ? [getComputedStyle(b).fill, getComputedStyle(b).opacity] : null; })(),
    stripFills: qa('[data-el="TD2-MOVES"] .td2-mhead rect').map((r) => getComputedStyle(r).fill).filter((f) => f !== 'none'),
    incomplete: txt('[data-el="TD2-INCOMPLETE"]'),
    rets: rows.map((r) => Number((r.querySelector('.td2-rt')?.textContent ?? '').replace('−', '-').replace(/[+%]/g, ''))),
    dots: qa('[data-el="TD2-SCATTER"] [data-dot]').length,
    quads: qa('[data-el="TD2-SCATTER"] .td2-ql').map((e) => e.textContent).join(' | '),
    stateTags: qa('[data-el="TD2-MOVES"] h2, [data-el="TD2-CLIMB"] h2').filter((e) => /all states \(no per-mood data yet\)|in this state/.test(e.textContent)).length,
    drawers: qa('[data-el="TD2-MORE"] > details').length, drawersOpen: qa('[data-el="TD2-MORE"] > details[open]').length,
    explainer: txt('.coherence-explainer'),
    words, strict, visuals, blue, height: document.documentElement.scrollHeight, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
  };
}

(async () => {
  const browser = await chromium.launch({ ...(EXE ? { executablePath: EXE } : {}), args: ['--no-zygote', '--disable-gpu'] });
  const rows = [];
  const add = (check, value, ok) => rows.push([check, String(value), ok ? 'PASS' : 'FAIL']);
  try {
    for (const width of [1600, 390]) {
      const ctx = await browser.newContext({ viewport: { width, height: width === 1600 ? 1000 : 844 } });
      const page = await ctx.newPage();
      const errs = []; page.on('pageerror', (e) => errs.push(String(e))); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
      await page.goto(`${base}/?desk=classic#today`, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('[data-today-v2="1"] [data-el="TD2-SCATTER"]', { timeout: 60000 });
      await page.waitForTimeout(1200);
      const m = await page.evaluate(manifest);
      const t = String(width);
      add(`${t} two-tier mood line`, m.mood.slice(0, 80), /^Mood: .+ for small and mid caps \(.+\)/.test(m.mood) && /large caps/.test(m.mood));
      add(`${t} ribbon cells (120 / 40)`, m.cells, m.cells === (width === 1600 ? 120 : 40));
      add(`${t} ribbon today outlined once`, m.today, m.today === 1);
      add(`${t} headline <= 18 words, carries the mood`, `${m.headWords}: ${m.head.slice(0, 60)}`, m.headWords > 0 && m.headWords <= 18 && /sunny|bumpy|stormy/.test(m.head));
      add(`${t} market breadth bar (rose + fell)`, m.breadth, m.breadth === 2);
      add(`${t} moves: 8 small multiples`, m.rows, m.rows === 8);
      add(`${t} moves: 20 bars + one today bar per row`, m.rowsOk, m.rowsOk);
      add(`${t} moves header names its rank basis`, m.movesHead.slice(0, 70), /ranked by/.test(m.movesHead));
      add(`${t} share strips on every row`, m.shares, m.shares === m.rows);
      add(`${t} share n < 5 hatched + "n too small", 5+ never`, m.sharesOk, m.sharesOk);
      add(`${t} climb rows (rank line + heat strip) or one grey line`, m.climbs || m.climbGrey, (m.climbs > 0 && m.climbOk) || m.climbGrey.length > 0);
      add(`${t} climb header names its rank basis`, m.climbHead.slice(0, 70), /ranked by/.test(m.climbHead));
      add(`${t} climb n < 5 grey + "n too small"`, m.climbSmallOk, m.climbSmallOk);
      add(`${t} scatter dots (>= 50)`, m.dots, m.dots >= 50);
      add(`${t} scatter four named quadrants`, m.quads.slice(0, 80), (m.quads.match(/broad rise|narrow rise|narrow fall|broad fall/g) || []).length === 4);
      add(`${t} one scope line covers the three lists (not repeated in headers)`, `${m.scope.slice(0, 60)} / in h2: ${m.h2Tags}`, /all states \(no per-mood data yet\)|in this state/.test(m.scope) && m.h2Tags === 0);
      add(`${t} share labels: no repeated "up today" per row`, m.shareRepeat, m.shareRepeat === 0);
      add(`${t} climb rows: "n too small" once in the key, not per row`, m.climbRowRepeat, m.climbRowRepeat === 0);
      add(`${t} climb label = 3 months → 1 week`, m.climbCap.slice(0, 70), /3 mo → 1 wk/.test(m.climbCap) && !/→ today/.test(m.climbCap.replace(/today ○/, '')));
      const up = (L) => L.every((c) => c.y3 == null || c.y1w == null || c.n <= 0 || c.y1w < c.y3);
      add(`${t} climb: ▲ N > 0 draws the 1-week dot above the 3-month dot`, m.climbLines.map((c) => `${c.n}:${c.y3}>${c.y1w}`).join(' ').slice(0, 80), m.climbLines.length > 0 && up(m.climbLines));
      add(`${t} climb: 1-week dot filled, today hollow`, m.climbLines.map((c) => `${c.endFilled === c.nowFill ? 'same' : 'ok'}`).join(','), m.climbLines.every((c) => c.endFilled !== c.nowFill));
      const green = (col) => { const v = (col.match(/\d+/g) || []).map(Number); return v.length >= 3 && v[1] > v[0] + 40 && v[1] > v[2] + 20; };
      add(`${t} climb: today below 3-month rank -> no green ▲, "today ▼" shown`, m.climbLines.filter((c) => c.back).map((c) => c.name).join(', ') || 'none on this payload', m.climbLines.every((c) => (c.yNow != null && c.y3 != null && c.yNow > c.y3) === c.back) && m.climbLines.filter((c) => c.back).every((c) => c.backTxt && !green(c.clColor)));
      add(`${t} today's ribbon cell = headline (small/mid) mood`, m.todayCell.slice(0, 40), (() => { const w = (m.mood.match(/^Mood: (\w+) for small/) || [])[1]; return !!w && m.todayCell.includes(`m-${w}`); })());
      add(`${t} stocks above their 50-day average: face mark + mood hover`, m.above50.slice(0, 60), /\d+ in 100 stocks above their 50-day average/.test(m.above50) && /50-day/.test(m.moodTitle));
      add(`${t} headline does not reuse "broad"`, m.head.slice(0, 40), !/broad/i.test(m.head));
      add(`${t} scatter defines "broad"`, m.scatterHead.slice(0, 80), /broad = half or more of its stocks/.test(m.scatterHead));
      add(`${t} payload complete: no "still being written" line`, m.incomplete || 'none', m.incomplete === '');
      add(`${t} read-more drawers (5, closed)`, `${m.drawers} / open ${m.drawersOpen}`, m.drawers === 5 && m.drawersOpen === 0);
      add(`${t} one explainer line`, m.explainer.slice(0, 60), m.explainer.length > 0);
      add(`${t} picture blocks on the face (6)`, m.visuals, m.visuals >= 6);
      add(`${t} blue on TODAY (0)`, m.blue, m.blue === 0);
      add(`${t} no horizontal scroll`, `${m.scrollW} / ${m.innerW}`, m.scrollW <= m.innerW);
      if (width === 1600) {
        add('1600 words on the face (<= 180; chart labels excluded)', `${m.words} (strict ${m.strict})`, m.words <= 180);
        add('1600 fits one viewport (height <= 1000)', m.height, m.height <= 1000);
        await page.click('[data-el="TD2-MOVES"] [data-theme]');
        await page.waitForTimeout(800);
        const open = await page.evaluate(() => !!document.querySelector('.np-scrim [role=dialog]'));
        add('1600 a row opens the group drawer', open, open);
        await page.keyboard.press('Escape'); await page.waitForTimeout(300);
        const closed = await page.evaluate(() => !document.querySelector('.np-scrim'));
        add('1600 Escape closes it', closed, closed);
        const opened = await page.evaluate(async () => { const out = []; for (const d of document.querySelectorAll('[data-el="TD2-MORE"] > details')) { d.open = true; await new Promise((r) => setTimeout(r, 400)); out.push(d.children.length > 1 && d.textContent.length > 40); d.open = false; await new Promise((r) => setTimeout(r, 100)); } return out; });
        add('1600 every drawer opens with content', opened.join(','), opened.length === 5 && opened.every(Boolean));
      }
      add(`${t} console / page errors (0)`, errs.length ? errs[0].slice(0, 70) : 0, errs.length === 0);
      await ctx.close();
    }
    /* dark theme: move ribbons and mood strip must read on black */
    {
      const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, colorScheme: 'dark' });
      const page = await ctx.newPage();
      await page.goto(`${base}/?desk=classic#today`, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('[data-today-v2="1"] [data-el="TD2-SCATTER"]', { timeout: 60000 }); await page.waitForTimeout(1200);
      const m = await page.evaluate(manifest);
      const rgb = (s) => (String(s).match(/[\d.]+/g) || []).slice(0, 3).map(Number);
      const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const bg = rgb(m.pageBg), fill = m.barFill ? rgb(m.barFill[0]) : [0, 0, 0], op = m.barFill ? Number(m.barFill[1]) : 0;
      const eff = fill.map((v, i) => v * op + bg[i] * (1 - op));
      const ratio = (Math.max(lum(eff), lum(bg)) + 0.05) / (Math.min(lum(eff), lum(bg)) + 0.05);
      add('dark move bars contrast vs page (>= 3)', `${ratio.toFixed(2)} (${m.barFill?.join(' ')})`, ratio >= 3);
      const light = m.stripFills.filter((f) => lum(rgb(f)) > 0.3);
      add('dark mood strip has no light fills', `${light.length} of ${m.stripFills.length}`, m.stripFills.length > 0 && light.length === 0);
      const cell = await page.evaluate(() => { const c = document.querySelector('[data-ribbon="1"] .sr-cell.m-bumpy, [data-ribbon="1"] .sr-cell.m-sunny'); return c ? getComputedStyle(c).backgroundColor : ''; });
      add('dark ribbon cells are dark washes', cell, !!cell && lum(rgb(cell)) < 0.3);
      await ctx.close();
    }
    /* half-written today_slice.json (enrichment absent) and missing mood files, served by interception */
    {
      const full = JSON.parse(fs.readFileSync(SLICE, 'utf8'));
      for (const k of ['theme', 'industry']) for (const g of full.groups[k]) { for (const p of Object.keys(g.win)) { delete g.win[p].tw; delete g.win[p].lead; } for (const f of ['up20', 'surgeShare', 'surgeAccum', 'surgeDist', 'seq20tw', 'reactorTop', 'surgeN']) delete g[f]; }
      const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
      const page = await ctx.newPage();
      await page.route('**/data/today_slice.json*', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(full) }));
      await page.goto(`${base}/?desk=classic#today`, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('[data-today-v2="1"] [data-el="TD2-SCATTER"]', { timeout: 60000 }); await page.waitForTimeout(1200);
      const m = await page.evaluate(manifest);
      add('step-1 payload: "still being written" line shown', m.incomplete.slice(0, 60), /still being written/.test(m.incomplete));
      add('step-1 payload: header ranks by the median it prints', m.movesHead.slice(0, 70), /median/.test(m.movesHead));
      add('step-1 payload: rows sorted by the printed return', m.rets.join(' '), m.rets.length > 0 && m.rets.every((v, i) => i === 0 || v <= m.rets[i - 1] + 0.05));
      add('step-1 payload: no false "No theme is ... climbing" line', m.climbGrey.slice(0, 60), !/No theme is both/.test(m.climbGrey) && /not in tonight's file yet/.test(m.climbGrey));
      await ctx.close();
      const c2 = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
      const p2 = await c2.newPage();
      for (const f of ['mood_calendar', 'decision_strip']) await p2.route(`**/data/${f}.json*`, (r) => r.fulfill({ status: 404, body: '' }));
      await p2.goto(`${base}/?desk=classic#today`, { waitUntil: 'load', timeout: 60000 });
      await p2.waitForSelector('[data-today-v2="1"] [data-el="TD2-SCATTER"]', { timeout: 60000 }); await p2.waitForTimeout(1200);
      const m2 = await p2.evaluate(manifest);
      add('missing mood files: "not read" said once', m2.mood.slice(0, 70), (m2.mood.match(/not read/g) || []).length === 1);
      await c2.close();
    }
  } finally {
    await browser.close();
  }
  const w = Math.max(...rows.map((r) => r[0].length));
  for (const [c, v, r] of rows) console.log(`${c.padEnd(w)}  ${v.slice(0, 80).padEnd(80)}  ${r}`);
  const fails = rows.filter((r) => r[2] === 'FAIL').length;
  console.log(`\n${rows.length - fails}/${rows.length} pass`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
