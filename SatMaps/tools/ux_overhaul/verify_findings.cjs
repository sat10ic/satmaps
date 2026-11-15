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
//  5. (16 Nov 2026, LAB wave) the sixteen study cards by id; the five new cards' values (single, paired, tick) = findings.json; every statistics
//     stamp (q pill, count pill) = the finding's stats and numbers; every result row in the study section and every older study row carries a
//     stamp; no new card says more than exploratory (no "made money", "an edge", "works").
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
const sq = (s) => String(s || '').replace(/\s+/g, ' ').trim();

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
  // 16 Nov 2026 audit (text budget): the five new cards keep secondary blocks behind one "More" each, rendered only when opened; open every one
  // so every value, pair, tick and stamp check below also covers what sits behind it
  { const mores = await L.$$('[data-el=LC-FINDINGS] .lw-more[data-more=closed] > button');
    check(mores.length === 5, 'LAB: each of the five new cards has one closed "More" (text budget)', mores.length);
    for (const m of mores) await m.click();
    await L.waitForTimeout(500);
    check(await L.locator('[data-el=LC-FINDINGS] .lw-more[data-more=open]').count() === 5 && await L.locator('[data-el=LC-FINDINGS] .lw-more-c [data-finding][data-key]').count() >= 20, 'LAB: every "More" opens and draws its values (20 or more) into the DOM'); }
  { const face = (await L.locator('main[data-el=LC]').innerText()).replace(/\s+/g, ' ');
    const noWin = [...used].filter((id) => !face.includes(FJ.findings[id].window));
    check(used.size > 10 && noWin.length === 0, `LAB face prints the window of every finding drawn on the other screens (${used.size} findings)`, noWin); }
  check((await L.locator('[data-el=LC-F-HEAD] h2').innerText()).trim() === FJ._meta.lab_title, 'LAB: the study section is titled by its answer (_meta.lab_title)');
  const cards = await L.$$eval('[data-el=LC-FINDINGS] .dc-card', (e) => e.map((c) => ({ el: c.dataset.el, sub: (c.querySelector('.dc-sub') || {}).textContent || '', not: !!c.querySelector('[data-el=LC-F-NOT]'), title: c.querySelector('h2').textContent })));
  const NEW = ['LC-F-WAVE', 'LC-F-GROUP', 'LC-F-TOOLS', 'LC-F-TRAP', 'LC-F-REGIME'];
  const NEED = ['LC-F-HEAD', ...NEW, 'LC-F-ZERO', 'LC-F-TIGHT', 'LC-F-TYPES', 'LC-F-RULES', 'LC-F-ONE', 'LC-F-LEAD', 'LC-F-EXPL', 'LC-F-LISTS', 'LC-F-COMBO', 'LC-F-PAPER'];
  check(JSON.stringify(cards.map((c) => c.el)) === JSON.stringify(NEED), 'LAB: the sixteen study cards by id, in order, above the older cards', cards.map((c) => c.el));
  const studyCards = cards.filter((c) => c.el !== 'LC-F-HEAD');
  const KIND = { 'LC-F-PAPER': /forward/, 'LC-F-REGIME': /history, /, 'LC-F-TRAP': /audit, / };
  check(studyCards.every((c) => (KIND[c.el] || /replay, /).test(c.sub) && /\d{4}/.test(c.sub) && /day|evening/.test(c.sub)), 'LAB: every study card sub-line names its window and its kind of evidence ("replay"; paper: forward; market state: history; first-entry trap: audit)', studyCards.map((c) => [c.el, c.sub.slice(-90)]));
  check(studyCards.every((c) => c.not), 'LAB: every study card has a "what this does not show" line', studyCards.filter((c) => !c.not).map((c) => c.el));
  check(studyCards.every((c) => /\d/.test(c.title)), 'LAB: every study card title states its answer with a number', studyCards.map((c) => c.title));
  const vals = await L.$$eval('[data-el=LC-FINDINGS] [data-finding][data-key]', (e) => e.map((x) => ({ id: x.dataset.finding, k: x.dataset.key, v: x.dataset.v, lo: x.dataset.lo, hi: x.dataset.hi, ring: x.dataset.ring, el: x.closest('.dc-card').dataset.el })));
  const num = (s) => (s === '' || s == null ? null : Number(s));
  const badV = vals.filter((x) => { const n = F[x.id] && F[x.id].numbers; if (!n) return true; return num(x.v) !== n[x.k]; });
  check(vals.length > 40 && badV.length === 0, `LAB: every drawn bar value = findings.json (${vals.length} bars)`, badV.slice(0, 5));
  const keyed = await L.$$eval('[data-el=LC-FINDINGS] [data-finding][data-key]', (e) => e.map((x) => ({ loKey: x.dataset.loKey || '', hiKey: x.dataset.hiKey || '' })));
  vals.forEach((x, i) => Object.assign(x, keyed[i]));
  const rng = vals.filter((x) => x.lo !== undefined && x.lo !== '').filter((x) => { const n = F[x.id].numbers; const lk = x.loKey || `${x.k}_lo`, hk = x.hiKey || `${x.k}_hi`; return num(x.lo) !== n[lk] || num(x.hi) !== n[hk]; });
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
  // ---- 5. the 16 Nov wave cards and the statistics stamps
  { const two = await L.$$eval('[data-el=LC-FINDINGS] [data-finding][data-key2]', (e) => e.map((x) => ({ id: x.dataset.finding, k: x.dataset.key2, v: x.dataset.v2 })));
    const bad2 = two.filter((x) => num(x.v) !== F[x.id].numbers[x.k]);
    check(two.length >= 7 && bad2.length === 0, `LAB: every paired second value (without newly-liquid entries) = findings.json (${two.length} pairs)`, bad2.slice(0, 3));
    const ticks = await L.$$eval('[data-el=LC-FINDINGS] [data-tick-key]', (e) => e.map((x) => ({ id: x.dataset.finding, k: x.dataset.tickKey, v: x.dataset.tick })));
    check(ticks.length === 12 && ticks.every((x) => num(x.v) === F[x.id].numbers[x.k]), 'LAB: the twelve without-the-five-best ticks of the recipe grid = findings.json', ticks.filter((x) => num(x.v) !== F[x.id].numbers[x.k]).slice(0, 3));
    const perCard = await L.$$eval('[data-el=LC-FINDINGS] .dc-card', (e) => e.map((c) => [c.dataset.el, c.querySelectorAll('[data-finding][data-key]').length]));
    const need = { 'LC-F-WAVE': 18, 'LC-F-GROUP': 7, 'LC-F-TOOLS': 9, 'LC-F-TRAP': 11, 'LC-F-REGIME': 21 };
    check(Object.entries(need).every(([el, m]) => (perCard.find((p) => p[0] === el) || [el, 0])[1] >= m), 'LAB: each new card draws its values (wave 18, group 7, tools 9, trap 11, market state 21 or more)', perCard.filter((p) => need[p[0]]));
    const stamps = await L.$$eval('[data-el=LC-FINDINGS] [data-finding-stamp]', (e) => e.map((x) => ({ id: x.dataset.findingStamp, k: x.dataset.stamp, q: x.dataset.q, qk: x.dataset.qKey, n: x.dataset.n, nk: x.dataset.nKey, few: x.dataset.tooFew, text: x.textContent })));
    const badS = stamps.filter((x) => { const f = F[x.id]; if (!f || !f.stats) return true; const ks = x.k.split('|'), qs = x.q.split('|'), ns = x.n.split('|'), qks = x.qk.split('|'), nks = x.nk.split('|');
      return ks.some((k, i) => { const st = f.stats[k]; if (!st) return true; const qv = st.q ? f.numbers[st.q] : null, nvv = st.n ? f.numbers[st.n] : null;
        return (qks[i] || null) !== st.q || (nks[i] || null) !== st.n || num(qs[i]) !== qv || num(ns[i]) !== nvv || (qv == null ? !/not corrected/.test(x.text) : !x.text.includes(`q ${qv < 0.01 ? qv.toFixed(3) : qv.toFixed(2)}`)) || (nvv != null && !x.text.includes(nvv.toLocaleString('en-IN'))) || (nvv != null && !x.text.includes('(raw count)')); }) || (x.few === '1') !== ks.some((k) => f.stats[k].too_few); });
    check(stamps.length >= 100 && badS.length === 0, `LAB: every statistics stamp = its finding's stats (q or "not corrected", count, unit, not-enough flag) (${stamps.length} stamps)`, badS.slice(0, 3));
    // 16 Nov 2026 audit: a raw count is never labelled or styled as an effective sample (no study stores the per-evening series N_eff needs)
    const pills = await L.$$eval('[data-el=LC-FINDINGS] .lw-st .lw-n, [data-el=LC-STUDY-ROWS] .lw-st .lw-n', (e) => e.map((x) => x.textContent));
    check(pills.length >= 100 && pills.every((t) => /\(raw count\)/.test(t) && !/effective|N_eff|n_eff/i.test(t)) && Object.values(F).every((f) => Object.values(f.stats || {}).every((st) => st.n_eff === null)), `LAB: every count pill reads "(raw count)", none claims an effective sample (${pills.length} pills)`, pills.filter((t) => !/\(raw count\)/.test(t)).slice(0, 3));
    const drawn = new Set(stamps.flatMap((x) => x.k.split('|').map((k) => `${x.id}|${k}`)));
    const onLab = new Set(await L.$$eval('[data-el=LC-FINDINGS] [data-finding]', (e) => e.map((x) => x.dataset.finding)));
    const missingS = Object.values(F).filter((f) => onLab.has(f.id)).flatMap((f) => Object.keys(f.stats || {}).map((k) => `${f.id}|${k}`)).filter((k) => !drawn.has(k));
    check(missingS.length === 0, 'LAB: every statistics stamp of every finding drawn on LAB is on the face', missingS.slice(0, 6));
    const ROWS = '[data-el=LC-FINDINGS] .lc-frow, [data-el=LC-F-TYPES-GRID] .lc-ftc, [data-el=LC-F-RULES-ROWS] .lc-frr[data-finding], [data-el=LC-F-EXPL-BARS] .lc-fer[data-finding], [data-el=LC-F-LISTS-ROWS] [data-list], [data-el=LC-F-COMBO-ROWS] .lc-fcr[data-finding], [data-el=LC-F-WAVE-GRID] .lw-gr, [data-el=LC-F-WAVE-GRID-MORE] .lw-gr, [data-el=LC-FINDINGS] .lw-pr, [data-el=LC-F-GROUP-2X2] .lw-hc';
    const naked = await L.$$eval(ROWS, (e) => e.filter((x) => !x.querySelector('.lw-st')).map((x) => x.dataset.finding || x.dataset.pool || x.className));
    check(naked.length === 0, 'LAB: every result row of the study section carries a statistics stamp', naked.slice(0, 5));
    const older = await L.$$eval('[data-el=LC-STUDY-ROWS] [data-study]', (e) => e.map((r) => [r.dataset.study, r.dataset.n, (r.querySelector('.lw-st') || { dataset: {} }).dataset.n, (r.querySelector('.lw-st') || { textContent: '' }).textContent]));
    check(older.length > 0 && older.every(([, n, sn, t]) => (n || '') === (sn || '') && /not corrected/.test(t)), 'LAB: every older study row carries a stamp ("not corrected", its case count)', older.filter(([, n, sn]) => (n || '') !== (sn || '')).slice(0, 3));
    const stTxt = sq(await L.locator('[data-el=LC-F-STATS]').innerText());
    check(stTxt.includes(sq(FJ._meta.stat_rule.explainer)) && /0\.10/.test(stTxt) && /not yet computed for any row/.test(stTxt) && /per-evening series/.test(stTxt), 'LAB: q and effective sample explained once, in plain words, in the section head (the effective sample not yet computed for any row, and why)');
    const words = await L.$$eval(NEW.map((e) => `[data-el=${e}]`).join(','), (e) => e.map((c) => [c.dataset.el, c.innerText]));
    const strong = words.filter(([, t]) => /made money|make money|makes money|\ban edge\b|\bworks\b|proven\b(?! here)/i.test(t.replace(/unproven/gi, '')) || !/exploratory|unproven|descriptive|a count/i.test(t));
    check(strong.length === 0, 'LAB: the five new cards say nothing stronger than exploratory / unproven in this window', strong.map(([e, t]) => [e, (t.match(/.{0,40}(made money|make money|an edge|works|proven).{0,40}/i) || [''])[0]]));
    const lf = await L.locator('[data-el=LC-F-LOADER]').getAttribute('data-v').catch(() => null);
    check(lf !== null && num(lf) === F.loader_fix.numbers.tier_changes && (await L.locator('[data-el=LC-F-LOADER]').innerText()).includes(F.loader_fix.short), 'LAB: the loader-fix row prints its finding (tier changes, largest move)'); }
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
