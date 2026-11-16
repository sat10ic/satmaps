// PROOF › Forward paper (16 Nov 2026, FWD_PAPER_PROOF_PAGE): every number on the page equals the four ledger files and the seasoned-cohort file.
//  1. the page renders its own root; every lane of the four ledgers is drawn once, grouped under its ledger, each group with its ledger's data date;
//  2. each lane's closed / needed count = the ledger's summary row (the same read rule the strip states);
//  3. each lane's seasoned-only closed count and newly-liquid rows waiting = web/public/data/paper_read_cohorts.json rows (ledger, lane, window);
//  4. the rule line is printed once; the who-is-buying group carries its stale-feed note when its feeds are dated;
//  5. the cohort file missing: one plain line, every lane and bar still drawn, no page error;
//  6. Tonight's read keeps the plain strip (no cohort bars); 390 px: no sideways scroll; dark theme renders;
//  7. 16 Nov correction: one line under the leader lanes, dated from poly_read.json board.correction.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 [UX_OUT=<dir for 1600 light/dark captures>] node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_paper_clean.cjs
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300', OUT = process.env.UX_OUT || '';
const D = (f) => { try { return JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', f), 'utf8')); } catch { return null; } };
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const J = (x) => JSON.stringify(x);

(async () => {
  const pl = D('paper_ledger.json'), pa = D('paper_ledger_asym.json'), pw = D('paper_ledger_who.json'), pv = D('paper_ledger_wave.json'), C = D('paper_read_cohorts.json');
  // expected lanes, straight from each ledger's summary rows (ledger, lane, window, closed, need)
  const exp = [
    ...(pl?.summary || []).map((s) => ({ g: 'paper_ledger.json', id: `${s.engine}:${s.window}`, ledger: 'paper_ledger', lane: s.engine, window: s.window, closed: s.closed ?? 0, need: s.read_at ?? 0 })),
    ...(pa?.summary || []).map((s) => ({ g: 'paper_ledger_asym.json', id: s.lane, ledger: 'paper_ledger_asym', lane: s.lane, closed: s.closed_picked ?? 0, need: 60 })),
    ...(pw?.summary || []).map((s) => ({ g: 'paper_ledger_who.json', id: s.lane, ledger: 'paper_ledger_who', lane: s.lane, closed: s.read?.closed ?? 0, need: s.read?.read_at ?? 0 })),
    ...(pv?.summary || []).map((s) => ({ g: 'paper_ledger_wave.json', id: s.lane, ledger: 'paper_ledger_wave', lane: s.lane, closed: s.read?.cohort_closed ?? 0, need: s.read?.read_at ?? 0 }))];
  const coh = (e) => { const rows = (C?.rows || []).filter((r) => r.ledger === e.ledger && r.lane === e.lane && (e.window == null || r.window === e.window));
    return { sc: rows.filter((r) => r.cohort === 'seasoned' && r.status === 'closed').length, nw: rows.filter((r) => r.cohort !== 'seasoned' && r.status !== 'closed' && r.status !== 'no entry').length, rows: rows.length }; };
  const b = await chromium.launch(); const errs = [];
  const open = async (hash, w = 1600, route) => { const p = await b.newPage({ viewport: { width: w, height: 1000 } }); p.on('pageerror', (e) => errs.push(hash + ': ' + String(e)));
    if (route) await p.route('**/data/paper_read_cohorts.json', (r) => r.fulfill({ status: 404, body: 'not here' }));
    await p.goto(BASE + hash, { waitUntil: 'load' }); await p.waitForSelector('[data-el=PP-PAPER][data-lanes], [data-el=RD-PAPER][data-lanes]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s', String(e).slice(0, 120)));
    await p.waitForFunction(() => { const e = document.querySelector('[data-el=PP-PAPER]'); return !e || e.dataset.cohorts !== 'loading'; }, null, { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(800); return p; };

  const P = await open('/?desk=clean#paper');
  check(await P.locator('[data-screen=paper-clean] main[data-el=PP]').count() === 1, 'the forward paper page renders its own root');
  const got = await P.$$eval('[data-el=PP-PAPER] .rd-pg', (e) => e.map((g) => ({ file: g.dataset.file, head: g.querySelector('.rd-pg-h')?.textContent || '', note: g.querySelector('.rd-pg-note')?.textContent || '',
    lanes: [...g.querySelectorAll('.rd-lane')].map((l) => ({ id: l.dataset.lane, closed: +l.dataset.closed, need: +l.dataset.need, sc: l.dataset.seasonedClosed, nw: l.dataset.newlyWaiting, v: l.querySelector('.rd-lane-v').textContent, sv: (l.querySelector('.pc-sea-v') || {}).textContent || '' })) })));
  const all = got.flatMap((g) => g.lanes.map((l) => ({ ...l, g: g.file })));
  check(exp.length >= 14 && all.length === exp.length && J(all.map((l) => [l.g, l.id])) === J(exp.map((e) => [e.g, e.id])), `every lane of the four ledgers drawn once, under its ledger (${exp.length} lanes)`, [all.length, exp.length]);
  check(J(got.map((g) => g.file)) === J(['paper_ledger.json', 'paper_ledger_asym.json', 'paper_ledger_who.json', 'paper_ledger_wave.json']), 'four ledger groups in order');
  const dd = (iso) => new Date(iso + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
  const dates = [pl, pa, pw, pv].map((d) => d?._meta?.session);
  check(got.every((g, i) => !dates[i] || g.head.includes('to ' + dd(dates[i]))), "each ledger group prints its ledger's data date", got.map((g) => g.head));
  const badC = exp.filter((e) => { const l = all.find((x) => x.id === e.id && x.g === e.g); return !l || l.closed !== e.closed || l.need !== e.need || !l.v.startsWith(`${e.closed} of ${e.need}`); });
  check(badC.length === 0, 'each lane: closed of needed = its ledger summary row', badC.slice(0, 3));
  const badS = exp.filter((e) => { const l = all.find((x) => x.id === e.id && x.g === e.g), c = coh(e); return !l || +l.sc !== c.sc || +l.nw !== c.nw || !l.sv.startsWith(`${c.sc} of ${e.need}`) || (c.nw > 0 ? !l.sv.includes(`${c.nw} new`) : /new/.test(l.sv)); });
  check(!!C && badS.length === 0, 'each lane: seasoned-only closed of needed and newly-liquid rows waiting = paper_read_cohorts.json rows', badS.slice(0, 3));
  check(exp.reduce((a, e) => a + coh(e).nw, 0) === all.reduce((a, l) => a + (+l.nw || 0), 0), 'the newly-liquid rows waiting add up to the cohort file');
  const rule = await P.locator('[data-el=PP-PAPER-RULE]').innerText().catch(() => '');
  check(await P.locator('[data-el=PP-PAPER-RULE]').count() === 1 && /counts only if it passes on all its trades and on seasoned stocks alone/.test(rule), 'the rule in one line, once', rule);
  const fd = pw?._meta?.feeds;
  check(!fd || /Feeds stale/.test((got.find((g) => g.file === 'paper_ledger_who.json') || {}).note || ''), 'who-is-buying lanes carry the stale-feed note');
  // 16 Nov tier correction: one line under the leader lanes, dated from poly_read.json board.correction
  const BC = D('poly_read.json')?.board?.correction;
  const corr = await P.$$eval('[data-el=PP-PAPER-CORR]', (e) => e.map((x) => ({ g: x.dataset.group, file: x.closest('.rd-pg')?.dataset.file, t: x.textContent })));
  check(BC ? corr.length === 1 && corr[0].g === 'asym' && corr[0].file === 'paper_ledger_asym.json' && corr[0].t === `The replay result these lanes test was downgraded on ${dd(BC.date)}; these lanes are now the test.` : corr.length === 0,
    'leader lanes: one line saying the replay result they test was downgraded (date from poly_read.json) and the lanes are now the test', corr);
  if (OUT) { fs.mkdirSync(OUT, { recursive: true }); await P.screenshot({ path: path.join(OUT, 'paper_1600_light.png'), fullPage: true }); }
  await P.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark')); await P.waitForTimeout(400);
  const bg = await P.evaluate(() => getComputedStyle(document.querySelector('.dc-root') || document.body).backgroundColor);
  check(/rgb\(18, 18, 17\)|rgb\(1[0-9], 1[0-9], 1[0-9]\)/.test(bg), 'dark theme renders (page background dark)', bg);
  if (OUT) await P.screenshot({ path: path.join(OUT, 'paper_1600_dark.png'), fullPage: true });
  await P.close();

  const M = await open('/?desk=clean#paper', 1600, true);
  check((await M.getAttribute('[data-el=PP-PAPER]', 'data-cohorts')) === 'missing' && await M.locator('[data-el=PP-PAPER-RULE][data-missing="1"]').count() === 1 && await M.locator('[data-el=PP-PAPER] .rd-lane').count() === exp.length && await M.locator('.pc-sea-b').count() === 0,
    'cohort file missing: one plain line, every lane still drawn, no cohort bars');
  await M.close();
  const R = await open('/?desk=clean#read');
  check(await R.locator('[data-el=RD-PAPER]').count() === 1 && await R.locator('[data-el=RD-PAPER] .pc-sea-b, [data-el=RD-PAPER-RULE], [data-el=RD-PAPER-CORR]').count() === 0, "Tonight's read keeps the plain strip (no cohort bars, no extra line)");
  await R.close();
  const S = await open('/?desk=clean#paper', 390); const ov = await S.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], '390: no sideways page scroll', ov); await S.close();
  check(errs.length === 0, 'no page error', errs.slice(0, 3));
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
