// TODAY v2 element manifest (overhaul v2 grammar pass; brief design/ux_overhaul/briefs/V2_TODAY_2026-11.md §5).
// Opens #today at 1600x1000 and 390 wide; checks the two-tier band, the answer headline, every block's picture on the face,
// min-count and rank-basis rules, the state tag on every list, the drawers, the word budget (<= 180 words outside svg / hovers /
// closed drawers / chart labels), visuals on the face, height, blue, and that a row opens the group drawer.
// The v1 verifier (brief 5, 16 checks) is superseded; its runs stay in design/agent_briefs/_ux_today_verify_r*.txt.
// Usage: node tools/ux_overhaul/verify_today.cjs [--base http://127.0.0.1:5197]
// Exit 0 when every check passes, 1 when any fails, 2 on bad usage. Writes nothing; prints a PASS/FAIL table.
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');

const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const argv = process.argv.slice(2);
let base = 'http://127.0.0.1:5197';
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
    climbs: climbs.length, climbGrey: txt('[data-el="TD2-CLIMB"] .td2-grey'), climbHead: txt('[data-el="TD2-CLIMB"] h2'),
    climbOk: climbs.every((r) => r.querySelectorAll('svg [data-pt]').length >= 3 && !!r.querySelector('.viz-heat-cells')),
    climbSmallOk: climbs.every((r) => Number(r.dataset.n) >= 5 || (r.classList.contains('is-small') && /n too small/.test(r.textContent))),
    dots: qa('[data-el="TD2-SCATTER"] [data-dot]').length,
    quads: qa('[data-el="TD2-SCATTER"] .td2-ql').map((e) => e.textContent).join(' | '),
    stateTags: qa('[data-el="TD2-MOVES"] h2, [data-el="TD2-CLIMB"] h2').filter((e) => /all states \(no per-mood data yet\)|in this state/.test(e.textContent)).length,
    drawers: qa('[data-el="TD2-MORE"] > details').length, drawersOpen: qa('[data-el="TD2-MORE"] > details[open]').length,
    explainer: txt('.coherence-explainer'),
    words, strict, visuals, blue, height: document.documentElement.scrollHeight, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
  };
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, args: ['--no-zygote', '--disable-gpu'] });
  const rows = [];
  const add = (check, value, ok) => rows.push([check, String(value), ok ? 'PASS' : 'FAIL']);
  try {
    for (const width of [1600, 390]) {
      const ctx = await browser.newContext({ viewport: { width, height: width === 1600 ? 1000 : 844 } });
      const page = await ctx.newPage();
      const errs = []; page.on('pageerror', (e) => errs.push(String(e))); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
      await page.goto(`${base}/#today`, { waitUntil: 'load', timeout: 60000 });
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
      add(`${t} every list names its state basis`, m.stateTags, m.stateTags === 2);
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
  } finally {
    await browser.close();
  }
  const w = Math.max(...rows.map((r) => r[0].length));
  for (const [c, v, r] of rows) console.log(`${c.padEnd(w)}  ${v.slice(0, 80).padEnd(80)}  ${r}`);
  const fails = rows.filter((r) => r[2] === 'FAIL').length;
  console.log(`\n${rows.length - fails}/${rows.length} pass`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
