// DESK element manifest (UX overhaul v2, redesign pass 9 Nov 2026; brief design/ux_overhaul/briefs/V2_DESK_2026-11.md §7).
// Opens #desk at 1600x1000 and 390 wide and checks the five blocks, their hero pictures, the coherence rules, the word budget,
// the blue law and the act marker; then blocks one payload at a time and checks that the desk degrades to plain lines, never blank.
// Usage: node tools/ux_overhaul/verify_desk.cjs [--base http://127.0.0.1:5197] [--out <file.json>]
// Exit 0 when every check passes, 1 when any fails, 2 on bad usage. Prints a PASS/FAIL table; --out also writes it as JSON.
// Runs on Windows (desktop Playwright paths) and Linux (playwright from require or the global npm root).
const fs = require('node:fs');
const path = require('node:path');
const { execSync } = require('node:child_process');

function loadPlaywright() {
  const tries = ['playwright', 'C:/Users/satta/AppData/Roaming/npm/node_modules/playwright'];
  try { tries.push(path.join(execSync('npm root -g', { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(), 'playwright')); } catch { /* no npm on PATH */ }
  tries.push('/opt/node22/lib/node_modules/playwright', '/usr/local/lib/node_modules/playwright', '/usr/lib/node_modules/playwright');
  for (const t of tries) { try { return require(t); } catch { /* next */ } }
  throw new Error(`playwright not found (tried ${tries.join(', ')})`);
}
const { chromium } = loadPlaywright();
const WIN_EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
const EXE = process.platform === 'win32' && fs.existsSync(WIN_EXE) ? WIN_EXE : undefined;

const argv = process.argv.slice(2);
let base = 'http://127.0.0.1:5197', out = null;
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--base') base = String(argv[++i] || '');
  else if (argv[i] === '--out') out = String(argv[++i] || '');
  else { console.error('usage: node tools/ux_overhaul/verify_desk.cjs [--base URL] [--out file.json]'); process.exit(2); }
}
base = base.replace(/\/+$/, '');

const EXPECT_OPEN = ['market', 'lab', 'setups', 'tonight', 'holdings'];
const BLUE = /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/;
const RAW_ID = /\b[a-z_]+\.json\b|\b[a-z]+\.[a-zA-Z_]+\.[a-zA-Z_]+|\b[A-Z]{2,}_[A-Z_]{2,}\b|score_0_100|decision_strip|setupTypeEdge|\bEXPERIMENTAL\b|\bPROMISING\b|\bUNTESTED\b|\bCONTRADICTED\b|\bPROVEN\b/;

async function manifest(page) {
  return page.evaluate(({ expectOpen, rawSrc, blueSrc }) => {
    const RAW = new RegExp(rawSrc), BL = new RegExp(blueSrc);
    const q = (s) => document.querySelector(s), qa = (s) => [...document.querySelectorAll(s)];
    const visible = (el) => {
      if (el.closest('svg, script, style')) return false;
      const closed = el.closest('details:not([open])');
      if (closed && !closed.querySelector(':scope > summary')?.contains(el)) return false;
      const cs = getComputedStyle(el);
      return cs.display !== 'none' && cs.visibility !== 'hidden' && el.getClientRects().length > 0;
    };
    // face text: desk body only (masthead and honesty line are shared chrome), closed drawer, svg text and chart labels excluded
    const body = q('[data-desk-body]');
    const faceNodes = [];
    if (body) {
      const w = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
      for (let n = w.nextNode(); n; n = w.nextNode()) {
        const el = n.parentElement; if (!el || !n.textContent.trim() || !visible(el)) continue;
        if (el.closest('[data-chart-label]')) continue;
        faceNodes.push(n.textContent.trim());
      }
    }
    const allFace = [];
    if (body) { const w = document.createTreeWalker(body, NodeFilter.SHOW_TEXT); for (let n = w.nextNode(); n; n = w.nextNode()) { const el = n.parentElement; if (el && n.textContent.trim() && visible(el)) allFace.push(n.textContent.trim()); } }
    const words = faceNodes.join(' ').split(/\s+/).filter((t) => /[A-Za-z0-9]/.test(t)).length;
    const faceText = allFace.join(' ');
    const rawHits = allFace.filter((t) => RAW.test(t));
    const ncCount = (faceText.match(/not computed yet/g) ?? []).length;
    const blocks = qa('[data-desk-block]').map((el) => ({
      n: el.getAttribute('data-desk-block'), title: el.querySelector('h2')?.textContent?.trim() ?? '',
      opens: [...el.querySelectorAll('button.desk-open')].map((b) => b.getAttribute('data-open')),
      missingLines: el.querySelectorAll('[data-missing]').length, textLen: (el.innerText || '').length,
    }));
    const ribbon = q('[data-ribbon="1"]');
    const tile = q('[data-el="D1-TILE"]');
    const tileTop = tile?.querySelector('[data-tier="large"]')?.className ?? '';
    const tileBot = tile?.querySelector('[data-tier="small"]')?.className ?? '';
    // block 2
    const smRows = qa('[data-el="D2-SM"] [data-lane]').map((r) => ({
      id: r.getAttribute('data-lane'), cells: r.querySelectorAll('[data-mood]').length,
      tonightDrawn: r.querySelector('.desk-cell.is-tonight')?.getAttribute('data-drawn') === '1',
      greenCells: [...r.querySelectorAll('.desk-cell.tone-up')].map((c) => c.getAttribute('data-verdict')),
    }));
    const tonightCols = qa('[data-el="D2-SM"] [data-tonight-col]').length;
    const thinLines = qa('[data-el="D2-THIN"]').length;
    // block 3
    const sw = q('[data-el="D3-SWARM"]'), head = q('[data-el="D3-HEAD"]');
    const swr = sw?.getBoundingClientRect();
    const dots = sw ? [...sw.querySelectorAll('i')] : [];
    const outside = swr ? dots.filter((i) => { const r = i.getBoundingClientRect(); return r.top < swr.top - 0.5 || r.bottom > swr.bottom + 0.5; }).length : -1;
    const hr = head?.getBoundingClientRect();
    const overHead = hr ? dots.filter((i) => { const r = i.getBoundingClientRect(); return r.bottom > hr.top && r.top < hr.bottom && r.right > hr.left && r.left < hr.right && r.height > 0; }).length : 0;
    const topRows = qa('[data-el="D3-TOP"] .desk-cand').map((li) => ({ s: li.querySelector('.desk-cn')?.textContent?.trim(), score: Number(li.querySelector('.desk-cv')?.textContent), board: li.getAttribute('data-board') === '1' }));
    // block 4
    const wfRuns = qa('[data-el="D4-WF"] [data-step]').map((g) => g.getAttribute('data-run'));
    const sizeText = q('[data-el="D4-SIZE"]')?.textContent?.trim() ?? '';
    const copy = q('button.desk-copy');
    const actEls = qa('[data-act="1"]').map((el) => el.getAttribute('data-el') || el.className);
    const rootAct = q('.desk-root')?.getAttribute('data-act');
    const blueElsewhere = qa('.desk-root *').filter((el) => el !== copy && !el.closest('.sm-masthead, .sm-root') && BL.test(getComputedStyle(el).backgroundColor + getComputedStyle(el).color)).length;
    // block 5
    const todaySquares = qa('[data-el="D5-TODAY"] .desk-caps i').length;
    const limits = qa('[data-el="D5-ROOM"] [data-limit]').length;
    const deskEl = q('.desk');
    return {
      blocks, expectOpen, words, rawHits: rawHits.slice(0, 8), ncCount,
      cells: ribbon ? ribbon.querySelectorAll('.sr-cell').length : 0, today: ribbon ? ribbon.querySelectorAll('.sr-cell.is-today').length : 0,
      headline: q('[data-el="D1-HEAD"]')?.textContent?.trim() ?? '', tileTop, tileBot,
      tercileTicks: qa('[data-el="D1-ABSORB"] [data-tercile-tick]').length, odds: q('[data-el="D1-ODDS"]')?.textContent?.trim() ?? null,
      smRows, tonightCols, thinLines, answer2: q('[data-el="D2-ANSWER"]')?.textContent?.trim() ?? '',
      dots: dots.length, inkDots: dots.filter((i) => i.classList.contains('is-ready')).length, outside, overHead, topRows,
      wfRuns, sizeText, copyText: copy?.textContent?.trim() ?? null, copyBlue: copy ? getComputedStyle(copy).backgroundColor : '', actEls, rootAct, blueElsewhere,
      todaySquares, limits, deskOverflow: deskEl ? deskEl.scrollWidth - deskEl.clientWidth : -1, pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
      height: document.documentElement.scrollHeight,
    };
  }, { expectOpen: EXPECT_OPEN, rawSrc: RAW_ID.source, blueSrc: BLUE.source });
}

async function payloads(page) {
  return page.evaluate(async () => {
    const j = async (f) => { try { const r = await fetch(`data/${f}`); return r.ok ? await r.json() : null; } catch { return null; } };
    const [ds, st, pos] = await Promise.all([j('decision_strip.json'), j('setups.json'), j('positions_copilot.json')]);
    return {
      mood: ds?.tonight_mood?.mood ?? null, effMood: ds?.tonight_mood?.effective_mood ?? null,
      readyAll: st?.readyAll ?? [], graded: Object.values(st?.stocks ?? {}).filter((v) => typeof v?.graded?.score_0_100 === 'number').length,
      board0: st?.deskBoard?.[0]?.s ?? null, cap: pos?.guardrails?.trade_caps?.today?.cap ?? null,
    };
  });
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXE, args: ['--no-zygote', '--disable-gpu'] });
  const rows = [];
  const add = (check, value, ok) => rows.push([check, String(value), ok ? 'PASS' : 'FAIL']);
  try {
    for (const width of [1600, 390]) {
      const ctx = await browser.newContext({ viewport: { width, height: width === 1600 ? 1000 : 844 } });
      const page = await ctx.newPage();
      const errors = []; page.on('pageerror', (e) => errors.push(String(e.message || e)));
      await page.goto(`${base}/?desk=classic#desk`, { waitUntil: 'load', timeout: 60000 });
      await page.waitForSelector('[data-desk-block="5"]', { timeout: 60000 });
      await page.waitForTimeout(400);
      const m = await manifest(page);
      const p = await payloads(page);
      const t = `${width}`;
      add(`${t} blocks 1..5 in order`, m.blocks.map((b) => b.n).join(','), m.blocks.map((b) => b.n).join(',') === '1,2,3,4,5');
      add(`${t} each block: an h2 question`, m.blocks.map((b) => b.title.replace(/^\d\s*/, '')).join(' | '), m.blocks.every((b) => /\?$/.test(b.title)));
      add(`${t} open links market lab setups tonight holdings`, m.blocks.map((b) => b.opens.join('+')).join(','), m.blocks.map((b) => b.opens.join('+')).join(',') === EXPECT_OPEN.join(','));
      add(`${t} D1 headline names small and mid caps`, m.headline, /for small and mid caps$/.test(m.headline));
      add(`${t} D1 ribbon cells (120 at 1600, 40 at 390)`, m.cells, m.cells === (width === 1600 ? 120 : 40));
      add(`${t} D1 ribbon today outlined once`, m.today, m.today === 1);
      add(`${t} D1 tonight tile: top = large-cap mood, bottom = small/mid`, `${m.tileTop} / ${m.tileBot} vs ${p.mood} / ${p.effMood}`, m.tileTop.includes(`m-${p.mood}`) && m.tileBot.includes(`m-${p.effMood}`));
      add(`${t} D1 absorption gauge has 2 tercile ticks`, m.tercileTicks, m.tercileTicks === 2);
      add(`${t} D1 odds: strip or one grey line; "not computed yet" <= 1`, `${m.odds} · nc ${m.ncCount}`, !!m.odds && m.ncCount <= 1);
      add(`${t} D2 rows: 3 mood cells each`, m.smRows.map((r) => `${r.id}:${r.cells}`).join(' '), m.smRows.length > 0 && m.smRows.every((r) => r.cells === 3));
      add(`${t} D2 a drawn row has tonight's cell drawn (n >= 20)`, m.smRows.map((r) => `${r.id}:${r.tonightDrawn}`).join(' '), m.smRows.every((r) => r.tonightDrawn));
      add(`${t} D2 EP gap (n 56) is drawn, not grey`, m.smRows.some((r) => r.id === 'EP_8_12_GAP'), m.smRows.some((r) => r.id === 'EP_8_12_GAP'));
      add(`${t} D2 green only where verdict says Works`, m.smRows.flatMap((r) => r.greenCells).join(' | ') || 'none', m.smRows.every((r) => r.greenCells.every((v) => /^Works/.test(v))));
      add(`${t} D2 one tonight column header`, m.tonightCols, m.tonightCols === 1);
      add(`${t} D2 thin lanes on one line`, m.thinLines, m.thinLines <= 1);
      add(`${t} D2 answer is a plain sentence (no counts of rows)`, m.answer2, m.answer2.length > 10 && !/rows have|n of 20/.test(m.answer2));
      add(`${t} D3 swarm dots = graded names`, `${m.dots} vs ${p.graded}`, m.dots === p.graded);
      add(`${t} D3 ink dots = ready names`, `${m.inkDots} vs ${p.readyAll.length}`, m.inkDots === p.readyAll.length);
      add(`${t} D3 no dot outside the swarm box / over the headline`, `${m.outside} / ${m.overHead}`, m.outside === 0 && m.overHead === 0);
      const ranked = m.topRows.filter((r) => !r.board || m.topRows.indexOf(r) < 6);
      add(`${t} D3 every listed name is in readyAll`, m.topRows.map((r) => r.s).join(','), m.topRows.length > 0 && m.topRows.every((r) => p.readyAll.includes(r.s)));
      add(`${t} D3 top rows sorted by report card`, ranked.slice(0, 6).map((r) => r.score).join(','), ranked.slice(0, 6).every((r, i, a) => i === 0 || a[i - 1].score >= r.score));
      add(`${t} D3 setups-board top name is on the list`, `${p.board0} in ${m.topRows.map((r) => r.s).join(',')}`, !p.board0 || m.topRows.some((r) => r.s === p.board0));
      add(`${t} D4 waterfall: 4 steps, last = headline size`, `${m.wfRuns.join(' → ')} | ${m.sizeText}`, m.wfRuns.length === 4 && m.sizeText.startsWith(m.wfRuns[3]));
      add(`${t} D4 Copy order is blue`, m.copyText, m.copyText === 'Copy order' && BLUE.test(m.copyBlue));
      add(`${t} act marker only on the order (not the root)`, `${m.actEls.join(',')} · root ${m.rootAct}`, m.rootAct == null && m.actEls.length === 1 && m.actEls[0] === 'D4-ORDER');
      add(`${t} blue only on Copy order`, m.blueElsewhere, m.blueElsewhere === 0);
      add(`${t} D5 today squares = trade cap`, `${m.todaySquares} vs ${p.cap}`, p.cap == null || m.todaySquares === p.cap);
      add(`${t} D5 four limit gauges`, m.limits, m.limits === 4);
      add(`${t} no raw field ids / evidence words on the face`, m.rawHits.join(' | ') || 'none', m.rawHits.length === 0);
      add(`${t} no page errors`, errors.join(' | ') || 'none', errors.length === 0);
      // edge book + conviction list (10 Nov): counts and numbers must equal the payloads they are drawn from
      {
        const fs = require('fs'), path = require('path');
        const dataDir = path.resolve(__dirname, '..', '..', 'web', 'public', 'data');
        const eb = JSON.parse(fs.readFileSync(path.join(dataDir, 'edge_book.json'), 'utf8'));
        const cv = JSON.parse(fs.readFileSync(path.join(dataDir, 'conviction.json'), 'utf8'));
        const ui = await page.evaluate(() => ({
          tiles: [...document.querySelectorAll('[data-el="DE-TILE"]')].map((t) => [t.getAttribute('data-family'), t.getAttribute('data-word')]),
          regime: document.querySelector('[data-el="D-EDGE"]')?.getAttribute('data-regime'),
          rows: [...document.querySelectorAll('[data-el="D3-ROW"]')].map((r) => ({ s: r.getAttribute('data-sym'), c: r.getAttribute('data-confidence'), score: r.getAttribute('data-score'), segs: r.querySelectorAll('.dk-ring-seg').length, ruler: !!r.querySelector('[data-el="D3-SPARK"]'), text: r.innerText })),
          answer: document.querySelector('[data-el="D3-ANSWER"]')?.textContent ?? '', edge: document.querySelector('[data-el="DE-ANSWER"]')?.textContent ?? '',
        }));
        const here = eb.families.filter((f) => f.tonight_word === 'edge here').map((f) => f.family).sort().join(',');
        add(`${t} edge book regime = payload`, `${ui.regime} vs ${eb.regime.label}`, ui.regime === eb.regime.label);
        add(`${t} edge tiles marked "edge here" = payload`, ui.tiles.filter((x) => x[1] === 'edge here').map((x) => x[0]).sort().join(','), ui.tiles.filter((x) => x[1] === 'edge here').map((x) => x[0]).sort().join(',') === here);
        add(`${t} edge answer counts the types with an edge from the payload`, ui.edge, ui.edge.startsWith(String(eb.families.filter((f) => f.tonight_word === 'edge here').length)));
        const d4 = await page.evaluate(() => { const e = document.querySelector('[data-el="D4-TEXT"]'); return e ? [e.getAttribute('data-source'), e.textContent] : null; });
        add(`${t} D4 order names the top conviction name (owner decision 10 Nov)`, d4 ? d4.join(' | ') : 'none', !!d4 && (cv.focus.length === 0 ? d4[0] === 'board' : d4[0] === 'conviction' && d4[1].includes(cv.focus[0].s)));
        add(`${t} D3 rows = conviction focus, same order and scores`, ui.rows.map((r) => `${r.s} ${r.score}`).join(' | '), ui.rows.length === cv.focus.length && cv.focus.every((f, i) => ui.rows[i]?.s === f.s && Number(ui.rows[i]?.score) === f.score && ui.rows[i]?.c === f.confidence));
        add(`${t} D3 every card: confidence ring (3+ arcs) + price line + trigger and stop numbers`, ui.rows.map((r) => `${r.segs}seg`).join(' '), ui.rows.every((r, i) => r.segs >= 3 && r.ruler && r.text.replace(/,/g, '').includes(cv.focus[i].stop >= 1000 ? String(Math.round(cv.focus[i].stop)) : String(Number(cv.focus[i].stop.toFixed(2))))  /* the face prints no decimals from 1,000 up, two below */));
        // dashboard pass (10 Nov): gauge, matrix selection, card selection -> sizer, hover readout
        const dash = await page.evaluate(() => ({ gauge: document.querySelector('[data-el="D1-GAUGE"]')?.getAttribute('data-value'), det: document.querySelector('[data-el="DE-DETAIL"]')?.getAttribute('data-family'), shares: document.querySelector('[data-el="D4-SIZER"]')?.getAttribute('data-shares'), sharesText: document.querySelector('[data-el="D4-SHARES"]')?.textContent ?? '', cap: document.querySelector('[data-el="D4-CAPITAL"]')?.value, sizeText: document.querySelector('[data-el="D4-SIZE"]')?.textContent ?? '', sparks: [...document.querySelectorAll('[data-el="D3-SPARK"]')].map((e) => Number(e.getAttribute('data-n'))) }));
        add(`${t} D1 breadth strip: 50-day mark = edge_book regime.breadth_pct`, `${dash.gauge} vs ${eb.regime.breadth_pct}`, Number(dash.gauge) === eb.regime.breadth_pct);
        const sizePct = parseFloat(dash.sizeText), f0 = cv.focus[0];
        const expShares = f0 ? Math.floor((Number(dash.cap) * sizePct / 100) / (f0.trigger - f0.stop)) : null;
        add(`${t} D4 sizer shares = floor(account x size% / (trigger - stop)) for the selected card`, `${dash.shares} vs ${expShares} (${dash.sharesText})`, !f0 || (Number(dash.shares) === expShares && dash.sharesText.includes(f0.s)));
        add(`${t} D3 every card draws a price line from the footprint file (2+ closes)`, dash.sparks.join(','), dash.sparks.length === cv.focus.length && dash.sparks.every((n) => n >= 2));
        if (cv.focus.length > 1) {
          await page.locator('[data-el="D3-ROW"]').nth(1).click(); await page.waitForTimeout(200);
          const after = await page.evaluate(() => [document.querySelector('[data-el="D4-SHARES"]')?.textContent ?? '', document.querySelector('[data-el="D4-TEXT"]')?.textContent ?? '', document.querySelectorAll('[data-el="D3-ROW"].is-sel').length]);
          add(`${t} click a card: sizer and order line switch to that name`, after.join(' | '), after[0].includes(cv.focus[1].s) && after[1].includes(cv.focus[1].s) && after[2] === 1);
          await page.locator('[data-el="D3-ROW"]').nth(0).click(); await page.waitForTimeout(150);
        }
        const other = eb.families.find((f) => f.family !== dash.det && (f.family !== 'AVWAP_PP' || f.tonight.with_plan > 0));
        if (other) {
          await page.locator(`[data-el="DE-TILE"][data-family="${other.family}"] .dk-mx-name`).click(); await page.waitForTimeout(200);
          const det2 = await page.evaluate(() => document.querySelector('[data-el="DE-DETAIL"]')?.getAttribute('data-family'));
          add(`${t} click a setup type: detail panel switches to it`, `${dash.det} -> ${det2}`, det2 === other.family);
          await page.locator(`[data-el="DE-TILE"][data-family="${other.family}"] .dk-mx-name`).click(); await page.waitForTimeout(150);
        }
        await page.locator('.dk-mx-cell').first().hover(); await page.waitForTimeout(150);
        const tipText = await page.evaluate(() => document.querySelector('[data-el="DK-TIP"]')?.textContent ?? '');
        add(`${t} hover a matrix cell: tooltip names trades and likely range`, tipText.slice(0, 90), /trades since 2020/.test(tipText) && /likely range/.test(tipText));
        await page.mouse.move(5, 5);
        add(`${t} D3 answer states the high-confidence count from the payload`, ui.answer, cv.counts.high === 0 || ui.answer.startsWith(String(cv.counts.high)));
      }
      if (width === 1600) {
        add('1600 face words <= 180 (chart labels, svg, closed drawer excluded)', m.words, m.words <= 180);
        add('1600 fits one viewport (height <= 1000)', m.height, m.height <= 1000);
      } else {
        add('390 no horizontal overflow (desk and page)', `${m.deskOverflow} / ${m.pageOverflow}`, m.deskOverflow <= 0 && m.pageOverflow <= 0);
      }
      await ctx.close();
    }
    // degrade: block one payload at a time; the desk must render all five blocks and print plain lines, never go blank
    for (const [file, expectLines] of [['presence.json', 0], ['decision_strip.json', 1], ['snipe_ledger_summary.json', 1], ['positions_copilot.json', 1], ['setups.json', 1], ['market_state.json', 1], ['conviction.json', 1], ['edge_book.json', 1]]) {
      const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
      const page = await ctx.newPage();
      const errors = []; page.on('pageerror', (e) => errors.push(String(e.message || e)));
      await page.route(`**/data/${file}*`, (r) => r.abort());
      await page.goto(`${base}/?desk=classic#desk`, { waitUntil: 'load', timeout: 60000 });
      const ok = await page.waitForSelector('[data-desk-block="5"]', { timeout: 30000 }).then(() => true).catch(() => false);
      await page.waitForTimeout(400);
      const m = ok ? await manifest(page) : { blocks: [] };
      const lines = (m.blocks ?? []).reduce((s, b) => s + b.missingLines, 0) + (ok ? await page.evaluate(() => document.querySelectorAll('[data-el="D-EDGE"] [data-missing]').length) : 0);
      add(`blocked ${file}: 5 blocks render, >= ${expectLines} plain line(s), no page error`, `${(m.blocks ?? []).length} blocks · ${lines} lines · ${errors.join(' | ') || 'no errors'}`, (m.blocks ?? []).length === 5 && lines >= expectLines && errors.length === 0);
      await ctx.close();
    }
  } finally {
    await browser.close();
  }
  const w = Math.max(...rows.map((r) => r[0].length));
  for (const [c, v, r] of rows) console.log(`${c.padEnd(w)}  ${v.slice(0, 100).padEnd(100)}  ${r}`);
  const fails = rows.filter((r) => r[2] === 'FAIL').length;
  console.log(`\n${rows.length - fails}/${rows.length} pass`);
  if (out) fs.writeFileSync(out, JSON.stringify({ base, generatedAt: new Date().toISOString(), pass: rows.length - fails, total: rows.length, rows }, null, 2));
  process.exit(fails ? 1 : 0);
})();
