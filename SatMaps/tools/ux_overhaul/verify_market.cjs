// MARKET v2 element manifest (overhaul v2 grammar pass; brief design/ux_overhaul/briefs/V2_MARKET_2026-11.md §5).
// Opens #market at 1600x1000 and 390 wide; checks every block's picture is on the face, the two-tier headline, the drawers,
// the word budget (<= 180 words outside svg / hovers / closed drawers / chart labels), visuals on the face, height and blue.
// The v1 verifier (runtime JSON for the v1 face) is superseded; v1 runs stay in design/agent_briefs/_ux_market_runtime.json.
// Usage: node tools/ux_overhaul/verify_market.cjs [--base http://127.0.0.1:5197]
// 12 Nov 2026: pinned to ?desk=classic (the clean look has its own verifier, verify_market_clean.cjs).
// Exit 0 when every check passes, 1 when any fails, 2 on bad usage. Writes nothing; prints a PASS/FAIL table.
// 9 Nov repair: runs on Windows (desktop Playwright paths) and Linux (global Playwright, bundled Chromium); payload-honesty checks added
// (null hold count, NOT-COVERED reasons, special-session flag, foreign-cash noise band, explainer count, scope words, ribbon gaps, today cell).
const WIN = process.platform === 'win32';
const { chromium } = require(WIN ? 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright' : (() => { try { return require.resolve('playwright'); } catch { return '/opt/node22/lib/node_modules/playwright'; } })());

const EXE = WIN ? 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe' : undefined;
const argv = process.argv.slice(2);
let base = process.env.UX_BASE || 'http://127.0.0.1:5197'; // 12 Nov 2026: UX_BASE env also accepted; --base still wins
for (let i = 0; i < argv.length; i++) { if (argv[i] === '--base') base = String(argv[++i] || ''); else { console.error('usage: node tools/ux_overhaul/verify_market.cjs [--base URL]'); process.exit(2); } }
base = base.replace(/\/+$/, '');

function manifest() {
  const q = (s) => document.querySelector(s);
  const qa = (s) => [...document.querySelectorAll(s)];
  const txt = (s) => q(s)?.textContent?.replace(/\s+/g, ' ').trim() ?? '';
  const vis = (el) => { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  // words on the face: visible text nodes outside svg, hovers ([title] ancestors are kept: the title is the hover, the node is face),
  // closed drawer bodies, and chart labels ([data-chart-label]); masthead excluded (shared chrome).
  let words = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const el = n.parentElement; const t = n.nodeValue.trim();
    if (!t || !el) continue;
    if (el.closest('svg,[data-chart-label],nav,.sm-masthead,.mast,[role=tooltip],.hover-card,script,style')) continue;
    const closed = el.closest('details:not([open])');
    if (closed && !closed.querySelector(':scope > summary')?.contains(el)) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    words += t.split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).length;
  }
  const ribbon = q('[data-ribbon="1"]');
  const blue = qa('.mk2-root *').filter((el) => vis(el) && !el.closest('.sm-masthead,nav,.mast') && /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(getComputedStyle(el).backgroundColor + getComputedStyle(el).color + getComputedStyle(el).fill + getComputedStyle(el).borderTopColor)).length;
  const visuals = ['[data-ribbon="1"]', '[data-el="MK2-BACKDROP"]', '[data-el="MK2-RIVER"] svg', '[data-el="MK2-HOLD"] svg', '[data-el="MK2-GAUGES"] .mk2-band', '[data-el="MK2-SECTORS"] .mk2-heat', '[data-el="MK2-INDUSTRIES"] .mk2-bars', '[data-el="MK2-MONEY"] svg'].filter((s) => vis(q(s))).length;
  return {
    head: txt('[data-el="MK2-HEAD"]'), large: txt('[data-el="MK2-LARGE"]'),
    cells: ribbon ? ribbon.querySelectorAll('.sr-cell').length : 0, today: ribbon ? ribbon.querySelectorAll('.sr-cell.is-today').length : 0,
    layers: qa('[data-el="MK2-BACKDROP"] [data-layer]').map((e) => e.getAttribute('data-layer')).join(','),
    l1band: !!q('[data-layer="L1"] .mk2-band i'),
    riverUp: qa('[data-el="MK2-RIVER"] [data-up]').length, riverDn: qa('[data-el="MK2-RIVER"] [data-dn]').length, todayDot: !!q('[data-today-dot]'),
    holdDots: qa('[data-el="MK2-HOLD"] [data-p]').length, holdGrey: txt('[data-el="MK2-HOLD"] .mk2-grey'), holdKind: q('[data-el="MK2-HOLD"]')?.getAttribute('data-hold') ?? '',
    betsReason: txt('[data-el="MK2-BETS-REASON"]'), moneyText: txt('[data-el="MK2-MONEY"]'),
    moneyFigOk: qa('[data-el="MK2-MONEY"] figure').every((f) => !!f.querySelector('svg') || !!f.querySelector('.mk2-grey')),
    scopes: qa('[data-scope="1"]').filter((e) => /all states \(no per-mood data yet\)/.test(e.textContent)).length,
    ribbonLabel: txt('[data-el="MK2-RIBBON-LABEL"]'),
    todayClass: ribbon?.querySelector('.sr-cell.is-today')?.className ?? '',
    ribbonDates: ribbon ? [...ribbon.querySelectorAll('.sr-cell')].map((e) => e.getAttribute('data-date')) : [],
    gapCells: ribbon ? ribbon.querySelectorAll('.sr-cell.m-none:not(.is-today)').length : 0,
    riverSpecial: qa('[data-el="MK2-RIVER"] [data-special]').map((e) => e.getAttribute('data-special')),
    cashSpecial: qa('[data-el="MK2-MONEY"] [data-special]').map((e) => e.getAttribute('data-special')),
    hon: txt('[data-hon="1"]'),
    fiiWord: txt('[data-el="MK2-GAUGES"] [data-k="fii"] .mk2-gw'),
    longFloats: qa('[data-el="MK2-GAUGES"] .mk2-g').filter((e) => /Band position -?\d+\.\d/.test(e.getAttribute('title') || '')).length,
    gaugeAria: q('[data-el="MK2-GAUGES"]')?.getAttribute('aria-label') ?? '',
    gauges: qa('[data-el="MK2-GAUGES"] .mk2-g').length, gaugeBands: qa('[data-el="MK2-GAUGES"] .mk2-band').length,
    herd: qa('[data-el="MK2-GAUGES"] .mk2-gl').some((e) => /herd/i.test(e.textContent)) && (!!q('[data-el="MK2-HERD"] .mk2-grey') || !q('[data-el="MK2-HERD"]')),
    corrOnFace: qa('[data-el="MK2-GAUGES"] .mk2-gl').some((e) => /^Moving together$/.test(e.textContent.trim())),
    riverHead: txt('[data-el="MK2-RIVER-HEAD"]'),
    secRows: qa('[data-el="MK2-SECTORS"] .mk2-hr').length, secCells: qa('[data-el="MK2-SECTORS"] .mk2-hr:first-child i').length, secHead: txt('[data-el="MK2-SECTORS"] h2'),
    indBars: qa('[data-el="MK2-INDUSTRIES"] [data-share]').length, indHead: txt('[data-el="MK2-INDUSTRIES"] h2'),
    indSmallOk: qa('[data-el="MK2-INDUSTRIES"] [data-share]').every((e) => Number(e.dataset.n) >= 5 || (e.textContent.includes('n too small') && e.dataset.unranked === 'true')),
    money: qa('[data-el="MK2-MONEY"] figure').length, moneySvgs: qa('[data-el="MK2-MONEY"] figure svg').length, moneyGrey: txt('[data-el="MK2-MONEY"] .mk2-grey'),
    cal: txt('[data-el="MK2-CAL"]'),
    drawers: qa('[data-el="MK2-MORE"] > details').length, drawersOpen: qa('[data-el="MK2-MORE"] > details[open]').length,
    explainer: txt('.coherence-explainer'),
    words, visuals, blue, height: document.documentElement.scrollHeight, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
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
      await page.goto(`${base}/?desk=classic#market`, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('[data-market-v2="1"] [data-el="MK2-SECTORS"]', { timeout: 60000 });
      await page.waitForTimeout(800);
      const m = await page.evaluate(manifest);
      const P = await page.evaluate(async () => { const j = async (f) => (await fetch(`/data/${f}`)).json(); return { ms: await j('market_state.json'), mon: await j('monitor.json'), ds: await j('decision_strip.json') }; });
      const t = String(width);
      const tr = P.ms.transitions || {};
      const session = String(P.ms.session || '');
      const special = session === '2026-11-08'; // the one special session on the stopgap list (web/src/lib/specialSessions.ts)
      const effMood = P.ds?.tonight_mood?.effective_mood || '';
      const histTail = P.mon.hist.d.filter((d) => d < session).slice(-(m.ribbonDates.length - 1));
      add(`${t} headline prints the small/mid tier`, m.head, /^Mood: .+ for small and mid caps \(.+\)$/.test(m.head));
      add(`${t} large-cap tier beside it`, m.large, /large caps/.test(m.large));
      add(`${t} ribbon cells (120 / 40)`, m.cells, m.cells === (width === 1600 ? 120 : 40));
      add(`${t} ribbon today outlined once`, m.today, m.today === 1);
      add(`${t} backdrop seven layers L0-L6`, m.layers, m.layers === 'L0,L1,L2,L3,L4,L5,L6');
      add(`${t} backdrop nerves carries its band dot`, m.l1band, m.l1band);
      add(`${t} river rising + falling bars`, `${m.riverUp} / ${m.riverDn}`, m.riverUp >= 50 && m.riverDn >= 50);
      add(`${t} river today dot`, m.todayDot, m.todayDot);
      add(`${t} hold: three dots or one grey line`, m.holdDots || m.holdGrey, m.holdDots === 3 || m.holdGrey.length > 0);
      add(`${t} hold: a null run count is never printed as a count`, `${m.holdKind} · ${m.holdGrey.slice(0, 60)}`, tr.n_runs == null ? m.holdKind === 'none' && !/\d+ past runs/.test(m.holdGrey) && m.holdGrey.length > 0 : m.holdKind !== 'none');
      add(`${t} foreign futures: NOT-COVERED prints its reason, never "0 sessions"`, m.betsReason || 'line drawn', P.ms && (m.betsReason ? !/\b0 sessions|no history yet/.test(m.moneyText) : !/\b0 sessions/.test(m.moneyText)));
      add(`${t} scope words on river, money, sectors, industries`, m.scopes, m.scopes >= 4);
      add(`${t} ribbon basis label on the face`, m.ribbonLabel.slice(0, 60), /large caps, by session/.test(m.ribbonLabel));
      add(`${t} ribbon today cell = effective mood (${effMood})`, m.todayClass, !effMood || m.todayClass.includes(`m-${effMood}`));
      add(`${t} ribbon covers every session (gaps drawn, not skipped)`, `${m.gapCells} gap cells`, JSON.stringify(m.ribbonDates.slice(0, -1)) === JSON.stringify(histTail));
      if (special) {
        add(`${t} special session hatched in the river`, m.riverSpecial.join(','), m.riverSpecial.includes(session));
        add(`${t} special session hatched in the cash bars`, m.cashSpecial.join(','), m.cashSpecial.includes(session));
        add(`${t} special session on the calendar line`, m.cal.slice(0, 60), /Muhurat/.test(m.cal));
        add(`${t} special session on the honesty line`, m.hon.slice(0, 80), /Muhurat/.test(m.hon));
      }
      add(`${t} foreign cash word matches the noise band`, m.fiiWord, P.ms.fii_dii?.fii_noise_band?.value === true || special ? m.fiiWord === 'flat' : m.fiiWord !== 'flat');
      add(`${t} explainer name count = market_state.breadth.universe`, m.explainer.match(/\d+ liquid/)?.[0] ?? 'none', m.explainer.includes(`${P.ms.breadth?.universe?.value} liquid`));
      add(`${t} gauge hovers round the band position`, m.longFloats, m.longFloats === 0);
      add(`${t} gauge block claim matches its derivation`, m.gaugeAria.slice(0, 60), !/against their own normal$/.test(m.gaugeAria) && /thirds of 100/.test(m.gaugeAria));
      add(`${t} nine readings with bands`, `${m.gauges} / ${m.gaugeBands}`, m.gauges === 9 && m.gaugeBands === 9);
      add(`${t} herd reading in the row; missing sensors = one grey line`, m.herd, m.herd);
      add(`${t} one "moving together" definition (fixed-scale correlation off the face)`, m.corrOnFace, !m.corrOnFace);
      add(`${t} river headline names its window`, m.riverHead, /of the last \d+ sessions( all states \(no per-mood data yet\))?$/.test(m.riverHead));
      add(`${t} sectors heat 12 x 30`, `${m.secRows} x ${m.secCells}`, m.secRows === 12 && m.secCells === 30);
      add(`${t} sectors header names its rank basis`, m.secHead.slice(0, 60), /ranked by/.test(m.secHead));
      add(`${t} industries bars (<= 10)`, m.indBars, m.indBars >= 6 && m.indBars <= 10);
      add(`${t} industries header names its rank basis`, m.indHead.slice(0, 60), /ranked by/.test(m.indHead));
      add(`${t} industries n < 5 hatched + "n too small"`, m.indSmallOk, m.indSmallOk);
      add(`${t} who is buying: four multiples`, m.money || m.moneyGrey, m.money === 4 || m.moneyGrey.length > 0);
      add(`${t} calendar line`, m.cal.slice(0, 80), /^Calendar:/.test(m.cal));
      add(`${t} read-more drawers (7, closed)`, `${m.drawers} / open ${m.drawersOpen}`, m.drawers === 7 && m.drawersOpen === 0);
      add(`${t} one explainer line`, m.explainer.slice(0, 60), m.explainer.length > 0);
      // the hold block keeps a picture only when the payload carries the odds; on a NOT-COVERED session it is a payload reason (7 + reason)
      add(`${t} picture blocks on the face (8: ribbon, backdrop, river, hold, readings, sectors, industries, money; 7 when hold is not computed)`, m.visuals, m.visuals >= (m.holdKind === 'none' ? 7 : 8));
      add(`${t} money small multiples: each a picture or a payload reason`, `${m.moneySvgs} svgs`, m.money === 4 && m.moneyFigOk);
      add(`${t} blue on MARKET (0)`, m.blue, m.blue === 0);
      add(`${t} no horizontal scroll`, `${m.scrollW} / ${m.innerW}`, m.scrollW <= m.innerW);
      if (width === 1600) {
        add('1600 words on the face (<= 180)', m.words, m.words <= 180);
        add('1600 fits one viewport (height <= 1000)', m.height, m.height <= 1000);
      }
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
