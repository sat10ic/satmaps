// Study findings on the screens (14 Nov 2026). Checks web/public/data/findings.json (web/tools/build_findings.py) against what the clean
// screens draw:
//  1. every finding id named in the clean screens' code (<Finding id>, <FindingTrio type>, LAB's G("id") / RULE_IDS / sign chart) exists;
//  2. on every screen with evidence lines (DESK all tabs, TONIGHT, SETUPS, COMMAND, FLOW, EP, IPO, RADAR) every line's id exists and its
//     numbers, verdict, colour role and window equal findings.json (finding_checks.cjs);
//  3. LAB's study section: every drawn value (data-finding + data-key + data-v / lo / hi / ring, list rows, paper rows) equals findings.json,
//     the section title is _meta.lab_title, every card names its window and the word "replay" (paper: "forward"), and every card carries a
//     "what this does not show" line;
//  4. no screen states a verdict phrase stronger than the finding it draws (any "shown to make money" claim sits inside an element whose
//     finding's verdict is that phrase, or in a legend).
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_findings.cjs
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const { FJ, checkFindings, checkLineLength, strongest, RANK } = require('./finding_checks.cjs');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const SRC = path.resolve(__dirname, '..', '..', 'web', 'src', 'views');
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const F = FJ.findings;

(async () => {
  // ---- 1. ids in code
  const files = ['desk/DeskClean.tsx', 'tonight/TonightClean.tsx', 'setups/SetupsClean.tsx', 'command/CommandClean.tsx', 'flow/FlowClean.tsx', 'ep/EpClean.tsx', 'ipo/IpoClean.tsx', 'radar/RadarClean.tsx', 'lab/LabClean.tsx'];
  const ids = new Set();
  for (const f of files) { const s = fs.readFileSync(path.join(SRC, f), 'utf8');
    for (const m of s.matchAll(/<Finding id="([a-z0-9_A-Z]+)"/g)) ids.add(m[1]);
    for (const m of s.matchAll(/<FindingTrio type="([A-Z_]+)"/g)) ['rising', 'choppy', 'falling'].forEach((st) => ids.add(`type_${m[1]}_${st}`));
    for (const m of s.matchAll(/\bG\("([a-z0-9_A-Z]+)"\)/g)) ids.add(m[1]);
    const rl = /const RULE_IDS = (\[[^\]]+\])/.exec(s); if (rl) JSON.parse(rl[1]).forEach((x) => ids.add(x)); }
  (FJ._meta.sign_chart || []).forEach((r) => { ids.add(r.finding); check(F[r.finding] && r.lift in F[r.finding].numbers, `sign chart row "${r.label}" reads ${r.finding}.${r.lift}`); });
  const missing = [...ids].filter((k) => !F[k]);
  check(ids.size > 20 && missing.length === 0, `every finding id used on a screen exists in findings.json (${ids.size} ids)`, missing);

  const b = await chromium.launch(); const errs = [];
  const open = async (hash, w = 1600) => { const p = await b.newPage({ viewport: { width: w, height: 1000 } }); p.on('pageerror', (e) => errs.push(hash + ': ' + String(e)));
    await p.goto(BASE + hash, { waitUntil: 'load' }); await p.waitForSelector('main.dc .dc-tile', { timeout: 90000 }).catch(() => {}); await p.waitForLoadState('networkidle', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(1500); return p; };
  const claims = async (p, tag) => {
    const bad = await p.evaluate(() => { const out = []; const M = document.querySelector('main.dc'); const w = document.createTreeWalker(M, NodeFilter.SHOW_TEXT);
      for (let t = w.nextNode(); t; t = w.nextNode()) { const s = t.textContent; const el = t.parentElement; if (!el || !el.getClientRects().length) continue;
        const ctx = (el.closest('[data-verdict]') || {}).dataset; const legend = el.closest('.dc-legend, [data-el=LC-F-KEY]');
        const full = (el.closest('[data-verdict], p, li, h2') || el).textContent;
        if (/shown to make money/.test(full.replace(/not (been )?shown to make money/g, '')) && /shown to make money/.test(s.replace(/not (been )?shown to make money/g, ''))) out.push({ s: s.slice(0, 80), v: ctx ? ctx.verdict : null, legend: !!legend }); }
      return out; });
    const wrong = bad.filter((x) => !x.legend && x.v !== 'shown to make money');
    check(wrong.length === 0, `${tag}: every "shown to make money" on the face sits on a finding with that verdict, or in a legend`, wrong.slice(0, 4));
  };

  // ---- 2. screens with evidence lines
  const SCREENS = [['desk (all tabs)', '/?desk=clean&deskTab=all#desk', ['stalk_list', 'stalk_fires', 'paper_forward', 'tonight_lists', 'combo_tonight', 'descriptive_list']], ['tonight', '/?desk=clean#tonight', ['average_stock', 'sign_delivery', 'descriptive_list']],
    ['setups', '/?desk=clean#setups', ['stalk_fires', 'combo_vcp', 'descriptive_list']], ['command', '/?desk=clean#command', ['sign_delivery', 'sign_volume', 'sign_group_sympathy', 'trio:PULLBACK']],
    ['flow', '/?desk=clean#flow', ['tightness', 'sign_compression', 'combo_vcp', 'descriptive_list']], ['ep', '/?desk=clean#ep', ['sign_results_filed', 'list_day_two', 'buy_stop_capture']], ['ipo', '/?desk=clean#ipo', ['trio:YOUNG', 'combo_vcp']], ['radar', '/?desk=clean#radar', ['sign_group_sympathy']]];
  const used = new Set();
  for (const [name, hash, want] of SCREENS) {
    const p = await open(hash); await p.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const lines = await checkFindings(p, check, `${name}: `, want); await claims(p, name); await p.close();
    lines.forEach((x) => used.add(x.id));
    const q = await open(hash, 390); await q.waitForSelector('main.dc p.cl-fnd[data-finding]', { timeout: 30000 }).catch(() => {}); await checkLineLength(q, check, `${name} at 390: `); await q.close();
  }

  // ---- 3. LAB
  const L = await open('/?desk=clean#lab'); await L.waitForSelector('[data-el=LC-FINDINGS] [data-finding]', { timeout: 30000 }).catch(() => {});
  { const face = (await L.locator('main[data-el=LC]').innerText()).replace(/\s+/g, ' ');
    const noWin = [...used].filter((id) => !face.includes(FJ.findings[id].window));
    check(used.size > 10 && noWin.length === 0, `LAB face prints the window of every finding drawn on the other screens (${used.size} findings)`, noWin); }
  check((await L.locator('[data-el=LC-F-HEAD] h2').innerText()).trim() === FJ._meta.lab_title, 'LAB: the study section is titled by its answer (_meta.lab_title)');
  const cards = await L.$$eval('[data-el=LC-FINDINGS] .dc-card', (e) => e.map((c) => ({ el: c.dataset.el, sub: (c.querySelector('.dc-sub') || {}).textContent || '', not: !!c.querySelector('[data-el=LC-F-NOT]'), title: c.querySelector('h2').textContent })));
  const NEED = ['LC-F-HEAD', 'LC-F-ZERO', 'LC-F-TIGHT', 'LC-F-TYPES', 'LC-F-RULES', 'LC-F-ONE', 'LC-F-LEAD', 'LC-F-EXPL', 'LC-F-LISTS', 'LC-F-COMBO', 'LC-F-PAPER'];
  check(JSON.stringify(cards.map((c) => c.el)) === JSON.stringify(NEED), 'LAB: the eleven study cards, above the older cards', cards.map((c) => c.el));
  const studyCards = cards.filter((c) => c.el !== 'LC-F-HEAD');
  check(studyCards.every((c) => (c.el === 'LC-F-PAPER' ? /forward/.test(c.sub) : /replay, /.test(c.sub)) && /\d{4}/.test(c.sub) && /day/.test(c.sub)), 'LAB: every study card sub-line names its window and "replay" (paper: forward)', studyCards.map((c) => [c.el, c.sub.slice(-90)]));
  check(studyCards.every((c) => c.not), 'LAB: every study card has a "what this does not show" line', studyCards.filter((c) => !c.not).map((c) => c.el));
  check(studyCards.every((c) => /\d/.test(c.title)), 'LAB: every study card title states its answer with a number', studyCards.map((c) => c.title));
  const vals = await L.$$eval('[data-el=LC-FINDINGS] [data-finding][data-key]', (e) => e.map((x) => ({ id: x.dataset.finding, k: x.dataset.key, v: x.dataset.v, lo: x.dataset.lo, hi: x.dataset.hi, ring: x.dataset.ring, el: x.closest('.dc-card').dataset.el })));
  const num = (s) => (s === '' || s == null ? null : Number(s));
  const badV = vals.filter((x) => { const n = F[x.id] && F[x.id].numbers; if (!n) return true; return num(x.v) !== n[x.k]; });
  check(vals.length > 40 && badV.length === 0, `LAB: every drawn bar value = findings.json (${vals.length} bars)`, badV.slice(0, 5));
  const rng = vals.filter((x) => x.lo !== undefined && x.lo !== '').filter((x) => { const n = F[x.id].numbers; const base = x.k === 'own_per_day' || x.k.endsWith('_per_day') ? x.k : x.k; return num(x.lo) !== n[`${base}_lo`] || num(x.hi) !== n[`${base}_hi`]; });
  check(rng.length === 0, 'LAB: every likely-range line = findings.json', rng.slice(0, 4));
  const rings = vals.filter((x) => x.ring !== undefined && x.ring !== '').filter((x) => num(x.ring) !== F[x.id].numbers.excess_per_day);
  check(rings.length === 0, 'LAB: every "against a random stock" ring = findings.json excess a day', rings.slice(0, 4));
  const tv = await L.$$eval('[data-el=LC-F-TYPES-GRID] [data-finding]', (e) => e.map((x) => [x.dataset.finding, x.dataset.verdict, x.dataset.tone]));
  check(tv.length === 18 && tv.every(([id, v, t]) => F[id].verdict === v && t === (v === 'shown to make money' ? 'teal' : v === 'no advantage shown' ? 'amber' : 'grey')), 'LAB: the 18 type-by-market cells, tier by colour role = findings.json', tv.filter(([id, v]) => F[id].verdict !== v));
  const now = FJ._meta.tonight_state.value; check(!now || (await L.locator(`[data-el=LC-F-TYPES-GRID] .lc-ftc.is-now`).count()) === 6, `LAB: tonight's column (${now}, the study's own measure) outlined`);
  const rr = await L.$$eval('[data-el=LC-F-RULES-ROWS] [data-finding]', (e) => e.map((x) => [x.dataset.finding, +x.dataset.own, +x.dataset.excess, x.dataset.verdict]));
  check(rr.length === 8 && rr.every(([id, o, e, v]) => F[id].numbers.own_per_day === o && F[id].numbers.excess_per_day === e && F[id].verdict === v), 'LAB: rules and lists rows = findings.json', rr);
  const lt = F.list_tiers.numbers, lr = await L.$$eval('[data-el=LC-F-LISTS-ROWS] [data-list]', (e) => e.map((x) => [x.dataset.list, +x.dataset.right, +x.dataset.any, x.dataset.own === '' ? null : +x.dataset.own, x.dataset.verdict]));
  const TW = { 'MAKES MONEY': 'shown to make money', 'BEATS RANDOM ONLY': 'beats a random stock; not shown to make money', NOTHING: 'no advantage shown' };
  check(lr.length === Object.keys(F.list_tiers.names).length && lr.every(([k, r, a, o, v]) => lt[`${k}.right_pct`] === r && lt[`${k}.any_stock_pct`] === a && lt[`${k}.own_per_day`] === o && TW[lt[`${k}.tier`]] === v), 'LAB: lists fixed in advance = findings.json (right, any stock, own a day, tier)', lr);
  const pn = F.paper_forward.numbers, pr = await L.$$eval('[data-el=LC-F-PAPER-ROWS] [data-lane]', (e) => e.map((x) => [x.dataset.lane, +x.dataset.closed, +x.dataset.need, x.dataset.waiting === '' ? null : +x.dataset.waiting]));
  check(pr.length === 6 && pr.every(([k, c, n, w]) => (pn[`${k}.closed_picked`] ?? pn[`${k}.closed`]) === c && pn[`${k}.waiting`] === w && n === (typeof pn[`${k}.read_at`] === 'number' ? pn[`${k}.read_at`] : Number(/\d+/.exec(pn[`${k}.read_at`])[0]))), 'LAB: forward paper rows = findings.json (closed, count needed, waiting)', pr);
  const cr = await L.$$eval('[data-el=LC-F-COMBO-ROWS] [data-finding]', (e) => e.map((x) => [x.dataset.finding, x.dataset.all, x.dataset.same, x.dataset.fall, x.dataset.net, x.querySelector('.lc-fname').textContent]));
  const CK = { 'Plain three-day tightness': ['tight_lift_all', 'tight_lift_same_vol', 'tight_fall_lift_all', 'tight_net_per_trade'] };
  const crBad = cr.filter(([id, a, m, fl, t, nm]) => { const n = F[id].numbers; const lk = /^(\d+) of the seven/.exec(nm); const k = CK[nm] || (lk ? [`${lk[1]}.lift_all`, `${lk[1]}.lift_same_vol`, `${lk[1]}.fall_lift_all`, null] : ['lift_all', 'lift_same_vol', 'fall_lift_all', 'net_per_trade']);
    return num(a) !== n[k[0]] || num(m) !== n[k[1]] || num(fl) !== n[k[2]] || (k[3] ? num(t) !== n[k[3]] : t !== ''); });
  check(cr.length >= 8 && crBad.length === 0, `LAB: combined-factor rows (any stock, same volatility, sharp fall, traded) = findings.json (${cr.length} rows)`, crBad.slice(0, 3));
  const lab = await L.evaluate(() => [...document.querySelectorAll('[data-el=LC-FINDINGS] [data-verdict]')].map((x) => [x.dataset.finding || '', x.dataset.verdict, x.textContent]));
  check(lab.every(([id, v, t]) => RANK[strongest(t)] <= RANK[v]), 'LAB: no row states a verdict stronger than its own', lab.filter(([, v, t]) => RANK[strongest(t)] > RANK[v]).slice(0, 3));
  await claims(L, 'lab');
  check(await L.locator('[data-el=LC-T-EDGE] [data-older-study]').count() === 1, 'LAB: the backtest-edge tile says it comes from an older study file');
  // ---- 5. the "see LAB" link lands on LAB when clicked (from FLOW's first evidence line)
  { const p = await open('/?desk=clean#flow'); await p.waitForSelector('main.dc p.cl-fnd[data-finding] a.cl-fnd-a', { timeout: 30000 }).catch(() => {});
    await p.locator('main.dc p.cl-fnd[data-finding] a.cl-fnd-a').first().click();
    const ok = await p.waitForSelector('[data-el=LC-FINDINGS] [data-el=LC-F-HEAD]', { timeout: 60000 }).then(() => true).catch(() => false);
    check(ok && /#lab$/.test(p.url()) && /desk=clean/.test(p.url()), '"see LAB" on an evidence line opens LAB (clean look) at the study section', p.url()); await p.close(); }
  // ---- 6. tonight's state by the study's measure carries its own date (stale shows)
  { const p = await open('/?desk=clean#command'); const h = await p.locator('[data-el=CC-DIP-TRIO] .cl-ftrio-h').innerText().catch(() => '');
    const d = new Date(FJ._meta.tonight_state.session + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
    check(!FJ._meta.tonight_state.value || h.includes(d), "the three-state cells name the date of the study's market reading", [h.slice(0, 160), d]); await p.close(); }
  check(errs.length === 0, 'no page error', errs.slice(0, 3));
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
