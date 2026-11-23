// TONIGHT, FIVE STEPS + PICTURE GALLERY, clean look (design v3 revision 2, 16 Nov 2026: design/LAYMAN_DESIGN_V3_2026-11-16.md;
// attr-satmaps-cloud-design-v3-steps-20261116-108). Every number checked here is recomputed in this file from the payloads on disk
// (web/public/data), never read back from the app's own code.
// Gallery (#viz): every picture section 4 picks is present; each has a takeaway title, a pointer drawn on it, a "how to read this" line
//   of at most 15 words, a working "show as table" switch, role="img" with a text alternative, hover figures; every value drawn equals its
//   payload; text in ink colours only; motion off under prefers-reduced-motion; 390 width without sideways scroll; the two pictures
//   waiting for outcome_shapes.json are labelled sample data.
// Steps: routes and deep links, the step bar (current step, Back / Next top and bottom, arrow keys, "Step N of 5"), the landing (Tonight's read; the steps are a preview reached from the masthead),
//   Step 3 list length / order / one status per stock (statuses recomputed here), Step 4 plan prices, shares, rupees at risk
//   (= shares x (entry - stop)), aim, copy button (writes text, fires no request), the "No plan tonight" branch, the date line,
//   pictures inside [data-step] limited to the kinds section 4 picks for that step (no other svg), no two steps lead with the same
//   picture, the glossary on the rendered text, word budgets, legacy routes, 390 width, dark contrast of status words and chips.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 UX_OUT=<dir> node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_steps_clean.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const D = path.join(__dirname, '../../web/public/data');
const J = (f) => { try { return JSON.parse(fs.readFileSync(path.join(D, f), 'utf8')); } catch (e) { return null; } };
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };
const near = (a, b, t = 0.011) => typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) <= t;
const median = (a) => { const s = [...a].sort((x, y) => x - y), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };

/* ---------- payloads and the numbers recomputed from them ---------- */
const OS = J('outcome_shapes.json'), GH = J('group_history.json'), BUY = J('cloud_buyers.json'), TR = J('track_record.json');
const P = J('poly_read.json'), AX = J('stock_axes.json'), CM = J('cloud_market.json'), CG = J('cloud_groups.json'), MV = J('cloud_movers.json'), F = J('findings.json'), BD = J('asym_board.json'), DD = J('data_dates.json'), POS = J('positions_copilot.json');
const PL = { core: J('paper_ledger.json'), asym: J('paper_ledger_asym.json'), who: J('paper_ledger_who.json'), wave: J('paper_ledger_wave.json') };
const SESSION = P.market.session, CAP = P._meta.inputs.capital_rs;
const held = new Map((POS?.positions || []).map((p) => [String(p.sym || p.symbol || p.s || '').toUpperCase(), /\b(exit|sell)\b/i.test(`${p.decision?.action || ''} ${p.decision?.state || ''} ${p.action || ''}`)]));
const statusOf = (r) => { if (held.has(r.sym)) return held.get(r.sym) ? 'Exit' : 'Holding'; const t = r.evidence.tier_class, plan = r.plan.status === 'plan';
  return t === 'money' && plan ? 'Ready to buy tomorrow' : t === 'beats' && plan ? 'Watch' : 'Nothing to do'; };
const rows = P.rows.map((r) => ({ r, sym: r.sym, st: statusOf(r), s: r.state.rs63, dist: -r.state.normal_days_under_20d_high }));
const ord = (a, b) => b.s - a.s || (a.sym < b.sym ? -1 : 1);
const LIST = [...rows.filter((x) => x.st === 'Holding' || x.st === 'Exit').sort(ord), ...rows.filter((x) => x.st === 'Ready to buy tomorrow').sort(ord), ...rows.filter((x) => x.st === 'Watch').sort(ord)];
/* tonight's eight, recomputed: five plain things per Watch name; the eight = ready zone and 3+ by count, then strength (stock_axes), then symbol */
const NB = new Map((BUY?.rows || []).map((r) => [r.sym, r.n_signs ?? (r.signs || []).length]));
const groupWord = (sym) => { const g = AX.rows[sym]?.backdrop?.group; return g ? AX.market.groups[g.kind === 'industry' ? 'industries' : 'themes']?.[g.name]?.word : null; };
const SCORED = LIST.map((x) => { const a = AX.rows[x.sym] || {}, sv = a.rs_velocity?.now; const marks = [x.dist >= -1 && x.dist <= 0.5, typeof sv === 'number' && sv >= 90, groupWord(x.sym) === 'leading', (NB.get(x.sym) || 0) >= 2, a.stop_trust?.word === 'holds usually'];
  return { ...x, marks, count: marks.filter(Boolean).length, axs: typeof sv === 'number' ? sv : x.s }; });
const ordE = (a, b) => b.count - a.count || b.axs - a.axs || (a.sym < b.sym ? -1 : 1);
const QUAL = SCORED.filter((x) => x.marks[0] && x.count >= 3).sort(ordE), EIGHT = [...QUAL, ...SCORED.filter((x) => !(x.marks[0] && x.count >= 3)).sort(ordE)].slice(0, 8);
const READYN = SCORED.filter((x) => x.marks[0]).length;
const under = (d) => (Math.abs(d) < 0.05 ? 'at its recent high' : d < 0 ? `${Math.abs(d).toFixed(1)} usual daily moves under its high` : `${d.toFixed(1)} usual daily moves above its high`);
const descZone = (desc) => (/resting below its high/.test(desc) ? 'not' : /just above its high/.test(desc) ? 'ran' : /near its high/.test(desc) ? 'ready' : null);
const entryOf = (p) => (p.entry_kind === 'NEXT_OPEN' ? p.reference_entry : (p.trigger ?? p.reference_entry));
const zone = (d) => (d < -1 ? 'not' : d > 0.5 ? 'ran' : 'ready');
const MW = { rising: 'Helping', choppy: 'Mixed', falling: 'Hurting' };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], ds = (iso) => `${Number(iso.slice(8, 10))} ${MON[Number(iso.slice(5, 7)) - 1]}`;
const WORKSHOP = [['playbook', /\bplaybooks?\b/i], ['pooled', /\bpooled\b/i], ['liquid', /\bliquid\b/i], ['breadth', /\bbreadth\b/i], ['per ₹1 risked', /per\s*(?:₹|Rs\.?\s*)1\s+risked/i], [' R ', /(^|[\s(])[+−-]?\d*\.?\d*R(?=[\s).,;]|$)|\sR\s/], ['footprint', /\bfootprint\b/i], ['surge', /\bsurg(?:e|es|ing)\b/i], ['trigger', /\btriggers?\b/i], ['beats random only', /beats random only/i]];
const workshopIn = (t) => WORKSHOP.filter(([, re]) => re.test(t)).map(([n]) => n);
/* paper lanes as the ledgers' own read rules state them (closed of needed) */
const lanes = [
  ...(PL.core?.summary || []).map((s) => ({ id: `${s.engine}:${s.window}`, closed: s.closed || 0, need: s.read_at || 0 })),
  ...(PL.asym?.summary || []).map((s) => ({ id: s.lane, closed: s.closed_picked || 0, need: 60 })),
  ...(PL.who?.summary || []).map((s) => ({ id: s.lane, closed: s.read?.closed || 0, need: s.read?.read_at || 0 })),
  ...(PL.wave?.summary || []).map((s) => ({ id: s.lane, closed: s.read?.cohort_closed || 0, need: s.read?.read_at || 0 })),
];
/* pictures section 4 picks, per step (gallery = all of them) */
const PICKS = { 1: ['market-year', 'year-calendar', 'nested-bars', 'flow-ribbons', 'mirrored-bars', 'past-spells'], 2: ['market-map', 'rank-race', 'dot-rows', 'busy-map', 'rotation-quarters'],
  3: ['candidate-map', 'funnel', 'mini-charts', 'dot-pile', 'progress-rings'], 4: ['price-risk-aim', 'account-bar', 'path-fan', 'peer-row', 'plan-timeline', 'dot-pile'], 5: ['setup-squares', 'slow-years', 'connectors', 'results-line', 'progress-rings', 'call-timeline'] };
const ALLPICS = [...new Set(Object.values(PICKS).flat())];
/* 23 Nov: the slow rule after Indian tax and costs (slow_rule_after_tax.json, copied by tools/research/f3_payload.py from edge hunt F3's own file) */
const TAXP = J('slow_rule_after_tax.json'), F3 = (() => { try { return JSON.parse(fs.readFileSync(path.join(__dirname, '../../design/data/edge_hunt_f3_isin_tax.json'), 'utf8')); } catch (e) { return null; } })();
const at = (o, ks) => ks.reduce((x, k) => (x == null ? x : x[k]), o), sgp = (v2) => `${v2 < 0 ? '−' : '+'}${Math.abs(v2).toFixed(1)}%`;
const taxLine = (t) => [t?.getAttribute('data-yearly'), t?.getAttribute('data-bench'), t?.textContent || '', t?.getAttribute('title') || '', t?.querySelector('.pc-more')?.getAttribute('aria-label') || ''];
const TAXWANT = TAXP ? `After tax and costs: ${sgp(TAXP.yearly_after_tax_pct)} against ${sgp(TAXP.every_stock_yearly_after_tax_pct)} ⓘ` : null;

/* no two text boxes inside one picture overlap (page-side) */
const OVERLAPS = (scope) => { const out = []; for (const f of document.querySelectorAll(`${scope} [data-pic]`)) { if (f.closest('[hidden]') || f.closest('details:not([open])')) continue;
  const ts = [...f.querySelectorAll('svg text')].filter((t) => t.textContent.trim() && t.getClientRects().length).map((t) => ({ t: t.textContent.trim().slice(0, 30), r: t.getBoundingClientRect() }));
  for (let i = 0; i < ts.length; i++) for (let j = i + 1; j < ts.length; j++) { const a = ts[i].r, b = ts[j].r, ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); if (ox > 1.5 && oy > 1.5) out.push([f.dataset.pic, ts[i].t, ts[j].t]); } } return out; };
(async () => {
  const b = await chromium.launch();
  const ctx = async (o = {}) => { const c = await b.newContext({ viewport: { width: o.w || 1600, height: 1000 }, reducedMotion: o.rm || 'no-preference', colorScheme: o.dark ? 'dark' : 'light' });
    await c.addInitScript((t) => { try { localStorage.setItem('satmaps-theme', t); } catch (e) { /* */ } }, o.dark ? 'dark' : 'light');
    const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e))); return { c, p, errs }; };
  const open = async (p, hash, sel) => { await p.goto(`${BASE}/?desk=clean#${hash}`, { waitUntil: 'load' }); if (sel) await p.waitForSelector(sel, { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(1500); };
  const pic = (p, k, scope = 'body') => p.evaluate(([k, scope]) => { const f = document.querySelector(`${scope} [data-pic="${k}"]`); if (!f) return null; const d = {}; for (const a of f.attributes) if (a.name.startsWith('data-')) d[a.name.slice(5)] = a.value; return d; }, [k, scope]);

  /* ================= GALLERY ================= */
  { const { c, p, errs } = await ctx(); await open(p, 'viz', '[data-pic="price-risk-aim"][data-closes]'); await p.waitForTimeout(1500);
    const have = await p.evaluate(() => [...document.querySelectorAll('[data-viz] [data-pic]')].map((e) => e.dataset.pic));
    check(ALLPICS.every((k) => have.includes(k)) && new Set(have).size === ALLPICS.length, `gallery: all ${ALLPICS.length} pictures section 4 picks are drawn`, { missing: ALLPICS.filter((k) => !have.includes(k)), have });
    const frames = await p.evaluate(() => [...document.querySelectorAll('[data-viz] [data-pic]')].map((f) => ({ k: f.dataset.pic, title: f.querySelector('[data-pc=title]')?.textContent.trim() || '', how: (f.querySelector('[data-pc=how]')?.textContent || '').replace(/^How to read this:\s*/, '').trim(),
      ptr: f.querySelectorAll('[data-pc=pointer]').length, img: f.querySelector('[data-pc=img]')?.getAttribute('role'), alt: f.querySelector('[data-pc=img]')?.getAttribute('aria-label') || '', before: !!f.querySelector('[data-pc=before]'), tips: f.querySelectorAll('[data-tip]').length, sw: !!f.querySelector('[data-pc=switch]') })));
    const bad = frames.filter((f) => f.title.length < 20 || !f.how || f.how.split(/\s+/).length > 15 || f.ptr < 1 || f.img !== 'img' || f.alt.length < 20 || !f.before || f.tips < 1 || !f.sw);
    check(bad.length === 0, 'gallery: every picture has a takeaway title, a pointer on it, a how-to-read line (<= 15 words), role=img + text alternative, hover figures, a table switch and its plain "before" form', bad.slice(0, 3));
    check(frames.every((f) => workshopIn(`${f.title} ${f.how} ${f.alt}`).length === 0), 'gallery: no workshop word in any title, how-to-read line or text alternative', frames.map((f) => [f.k, workshopIn(`${f.title} ${f.how} ${f.alt}`)]).filter((x) => x[1].length));
    /* table switch: each opens a table with rows and back */
    const tb = await p.evaluate(async () => { const out = []; for (const f of document.querySelectorAll('[data-viz] [data-pic]')) { const s = f.querySelector('[data-pc=switch]'); s.click(); await new Promise((r) => setTimeout(r, 30)); const t = f.querySelector('[data-pc=table]'); const n = t ? t.querySelectorAll('tbody tr').length : 0; const hidden = f.querySelector('[data-pc=img]').hidden; s.click(); await new Promise((r) => setTimeout(r, 30)); out.push([f.dataset.pic, n, hidden, !f.querySelector('[data-pc=table]')]); } return out; });
    check(tb.every((x) => x[1] > 0 && x[2] && x[3]), 'gallery: "show as table" swaps every picture for a table with rows, and back', tb.filter((x) => !(x[1] > 0 && x[2] && x[3])));
    /* hover: the tooltip shows the mark's exact figure */
    const hv = []; for (const k of ALLPICS) {
      /* the first hover target that is on top at its own centre (marks may sit inside larger ones) */
      await p.locator(`[data-viz] [data-pic="${k}"]`).first().scrollIntoViewIfNeeded();
      const pt = await p.evaluate((k) => { for (const e of document.querySelectorAll(`[data-viz] [data-pic="${k}"] [data-tip]`)) { const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue; const x = r.left + r.width / 2, y = r.top + r.height / 2; const top = document.elementFromPoint(x, y)?.closest('[data-tip]'); if (top === e) return { x, y, tip: e.getAttribute('data-tip') }; } return null; }, k);
      if (!pt) { hv.push([k, false, 'no target on top']); continue; }
      await p.mouse.move(pt.x, pt.y); await p.waitForTimeout(60);
      const t = await p.evaluate((k) => document.querySelector(`[data-viz] [data-pic="${k}"] .pc-tip`)?.textContent || '', k); hv.push([k, t === pt.tip, t]); }
    check(hv.every((x) => x[1]), 'gallery: hovering a mark shows its exact figure', hv.filter((x) => !x[1]));
    /* chart craft: svg text only in ink colours; no pie */
    const tc = await p.evaluate(() => { const r = getComputedStyle(document.querySelector('.dc-root')); const ok = new Set(['--dc-ink', '--dc-ink2', '--dc-ink3', '--dc-on-solid', '--dc-page'].map((v) => { const e = document.createElement('i'); e.style.color = `var(${v})`; document.querySelector('.dc-root').appendChild(e); const c = getComputedStyle(e).color; e.remove(); return c; }));
      return [...document.querySelectorAll('[data-viz] [data-pic] svg text')].filter((t) => t.textContent.trim()).map((t) => getComputedStyle(t).fill).filter((c) => !ok.has(c)); });
    check(tc.length === 0, 'gallery: every label on a picture is in an ink colour, never a series colour', [...new Set(tc)].slice(0, 5));
    check(await p.evaluate(() => document.querySelectorAll('[data-viz] [data-pic] path[d*="A"]').length === 0), 'gallery: no pie or donut slices (no arc paths)', null);
    /* sample labels */
    const sm = await p.evaluate(() => document.querySelectorAll('[data-viz] [data-sample]').length);
    check(sm === 0, 'gallery: every picture is drawn from a payload (no sample data left)', sm);

    /* ---- values vs payloads ---- */
    const h = CM.history, n = h.date.length, cnt = (s) => h.state.filter((x) => x === s).length;
    let v = await pic(p, 'year-calendar');
    check(+v.days === n && +v.helping === cnt('rising') && +v.mixed === cnt('choppy') && +v.hurting === cnt('falling') && v.today === h.date[n - 1] && +v.run === CM.today.run.sessions, `year calendar: ${n} days, ${cnt('rising')} helping / ${cnt('choppy')} mixed / ${cnt('falling')} hurting, today ${h.date[n - 1]}, ${CM.today.run.sessions} days running (cloud_market.json)`, v);
    const sq = await p.evaluate(() => [...document.querySelectorAll('[data-pic="year-calendar"] .pc-cal i')].map((i) => [i.dataset.d, i.dataset.state]));
    check(sq.length === n && sq.every(([d, s], i) => d === h.date[i] && s === (h.state[i] || '')), 'year calendar: one square per session in order, coloured by that session\'s state', sq.slice(0, 2));
    /* the market's year (Step 1 hero, redraw of 19 Nov 2026): every mark against cloud_market.json's history */
    { v = await pic(p, 'market-year'); const up = h.breadth_50d_pct, ok = up.map((x, i) => [x, i]).filter(([x]) => x != null), pk = ok.reduce((m, k) => (k[0] > m[0] ? k : m), ok[0]), lw = ok.reduce((m, k) => (k[0] < m[0] ? k : m), ok[0]);
      const runs = []; h.state.forEach((s, i) => { const l = runs[runs.length - 1]; if (l && l.s === (s || '')) l.b = i; else runs.push({ s: s || '', a: i, b: i }); }); const tint = runs.filter((k) => k.s === 'rising' || k.s === 'falling');
      check(+v.days === n && +v.helping === cnt('rising') && +v.mixed === cnt('choppy') && +v.hurting === cnt('falling') && v.today === h.date[n - 1] && +v.run === CM.today.run.sessions && near(+v.uptrend, up[n - 1]) && +v.highs === h.new_52w_highs[n - 1] && +v.lows === h.new_52w_lows[n - 1] && +v.explosive === h.explosive_days[n - 1],
        `market year: ${n} days, state counts, today ${h.date[n - 1]}, run, and today's uptrend share / new highs / new lows / explosive days (cloud_market.json)`, v);
      check(near(+v.peak, pk[0]) && v.peakday === h.date[pk[1]] && near(+v.low, lw[0]) && v.lowday === h.date[lw[1]] && +v.spells === tint.length, `market year: the year's peak ${pk[0]} on ${h.date[pk[1]]}, low ${lw[0]} on ${h.date[lw[1]]}, ${tint.length} tinted spells`, [v.peak, v.peakday, v.low, v.lowday, v.spells]);
      const m = await p.evaluate(() => { const f = document.querySelector('[data-pic="market-year"]'); const A = (sel, g) => [...f.querySelectorAll(sel)].map(g);
        return { hits: A('rect.my-hit', (e) => e.dataset.d), spells: A('rect.my-spell', (e) => [e.dataset.state, e.dataset.from, e.dataset.to, +e.dataset.n, e.getAttribute('fill')]), hi: A('rect.my-hi', (e) => [e.dataset.d, +e.dataset.v, +e.getAttribute('height')]), lo: A('rect.my-lo', (e) => [e.dataset.d, +e.dataset.v, +e.getAttribute('height')]),
          ex: A('rect.my-ex', (e) => [e.dataset.d, +e.dataset.v, +e.getAttribute('height')]), hlcap: +f.querySelector('[data-my=hlcap]').dataset.v, excap: +f.querySelector('[data-my=excap]').dataset.v, d: f.querySelector('path.my-line').getAttribute('d'),
          rail: Object.fromEntries(A('.my-rail [data-my]', (e) => [e.dataset.my, e.textContent])), today: +f.querySelector('circle.my-today').getAttribute('cy'), peak: f.querySelector('[data-my=peak]').textContent, low: f.querySelector('[data-my=low]').textContent, rules: A('[data-my^=rule]', (e) => e.textContent) }; });
      check(m.hits.length === n && m.hits.every((d, i) => d === h.date[i]), 'market year: one hover column per session, in order', m.hits.length);
      check(m.spells.length === tint.length && m.spells.every((s, i) => s[0] === tint[i].s && s[1] === h.date[tint[i].a] && s[2] === h.date[tint[i].b] && s[3] === tint[i].b - tint[i].a + 1 && /teal/.test(s[4]) === (s[0] === 'rising') && /amber/.test(s[4]) === (s[0] === 'falling')), 'market year: every helping spell tinted teal and every hurting spell amber, with its own first and last day', m.spells.slice(0, 2));
      const want = (arr) => h.date.map((d, i) => [d, arr[i]]).filter(([, x]) => x > 0), same = (got, arr) => { const w = want(arr); return got.length === w.length && got.every((g, i) => g[0] === w[i][0] && g[1] === w[i][1]); };
      check(same(m.hi, h.new_52w_highs) && same(m.lo, h.new_52w_lows) && same(m.ex, h.explosive_days), 'market year: one bar per day for new highs, new lows and explosive days, each carrying that day\'s count', [m.hi.length, m.lo.length, m.ex.length]);
      const scale = (got, cap) => { const u = got.filter((g) => g[1] <= cap && g[1] > 0), c = got.filter((g) => g[1] > cap); const k = u.map((g) => g[2] / g[1]); return u.length > 5 && Math.max(...k) / Math.min(...k) < 1.001 && c.every((g) => Math.abs(g[2] - cap * k[0]) < 0.01); };
      check(scale([...m.hi, ...m.lo], m.hlcap) && scale(m.ex, m.excap), `market year: bar heights to one scale inside each panel; a day over the cap (${m.hlcap}, ${m.excap}) is drawn to the cap`, [m.hlcap, m.excap]);
      const ys = (m.d.match(/[ML][\d.]+,([\d.]+)/g) || []).map((s) => +s.split(',')[1]); const order = ok.map(([x]) => x);
      check(ys.length === ok.length && ys.every((y, i) => i === 0 || (y < ys[i - 1]) === (order[i] > order[i - 1]) || Math.abs(order[i] - order[i - 1]) < 0.06) && Math.abs(ys[ys.length - 1] - m.today) < 0.11, 'market year: the line has one point per session, rises and falls with the uptrend share, and ends at today\'s ring', [ys.length, ok.length]);
      check(m.rail.uptrend === String(Math.round(up[n - 1])) && m.rail.highs === String(h.new_52w_highs[n - 1]) && m.rail.lows === String(h.new_52w_lows[n - 1]) && m.rail.explosive === String(h.explosive_days[n - 1]) && m.peak.startsWith(`peak ${Math.round(pk[0])} `) && m.low.startsWith(`low ${Math.round(lw[0])} `) && m.rules.join('|') === 'helping above 60|hurting below 40' &&
        CM.today.breadth_change_20_sessions_pts != null && m.rail.change.includes(`${CM.today.breadth_change_20_sessions_pts > 0 ? '+' : CM.today.breadth_change_20_sessions_pts < 0 ? '−' : ''}${Math.abs(Math.round(CM.today.breadth_change_20_sessions_pts))} in a month`), 'market year: the today rail, the peak and low labels and the 60 / 40 rule labels = the file', [m.rail, m.peak, m.low, m.rules]); }
    v = await pic(p, 'nested-bars'); check(near(+v.short, CM.today.above_20d_pct) && near(+v.mid, CM.today.breadth_50d_pct) && near(+v.long, CM.today.above_200d_pct), 'nested bars = above 20 / 50 / 200-day shares today', v);
    const fr = AX.market.ahead_5_sessions[AX.market.state]; v = await pic(p, 'flow-ribbons');
    check(+v.total === fr.from_count && ['rising', 'choppy', 'falling'].every((s) => +v[s] === fr.to[s].count), `flow ribbons = stock_axes 5-session transitions from ${AX.market.state} (${fr.from_count})`, v);
    const hl = h.date.slice(-60).map((d, i) => [h.new_52w_highs[n - 60 + i], h.new_52w_lows[n - 60 + i]]); v = await pic(p, 'mirrored-bars');
    check(+v.days === 60 && +v.highs === hl.reduce((s, x) => s + x[0], 0) && +v.lows === hl.reduce((s, x) => s + x[1], 0) && +v.today_highs === h.new_52w_highs[n - 1] && +v.today_lows === h.new_52w_lows[n - 1], 'mirrored highs/lows = last 60 sessions of new one-year highs and lows', v);
    const cr = AX.market.current_run, rl = AX.market.run_lengths[cr.state]; v = await pic(p, 'past-spells');
    check(+v.spells === rl.lengths.length && +v.current === cr.sessions && +v.median === rl.median && +v.reached === cr.past_runs_that_reached_this_length && +v.longer === cr.of_those_went_longer, 'past spells = run lengths, this spell, median, reached / went longer (stock_axes)', v);
    const GI = Object.entries(GH.levels.industry.rows), gmove = (mem) => { const v = mem.map((m) => GH.stocks[m]?.ret_1d_pct).filter((x) => typeof x === 'number'); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
    const mapG = GI.filter(([, r]) => r.latest && r.latest.turnover_today_cr > 0 && gmove(r.latest.members || []) != null); v = await pic(p, 'market-map');
    const mm = await p.evaluate(() => [...document.querySelectorAll('[data-pic="market-map"] [data-name]')].map((g) => [g.dataset.name, +g.dataset.move]));
    check(+v.groups === mapG.length && +v.up === mapG.filter(([, r]) => gmove(r.latest.members) > 0).length && mm.every(([n, m]) => near(m, gmove(GH.levels.industry.rows[n].latest.members), 1e-9)), `market map: ${mapG.length} industry groups sized by money traded today, coloured by their members' average move (group_history.json)`, [v, mm.slice(0, 2)]);
    /* the money map (Step 2 hero, redraw of 19 Nov 2026): what each box says, its colour step and its text contrast */
    { const sm = (mem) => mem.map((m) => [m, GH.stocks[m] && GH.stocks[m].ret_1d_pct]).filter(([, x]) => typeof x === 'number').sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
      const stepOf = (mv) => { const a = Math.abs(Math.max(-1, Math.min(1, mv / 2))) * 100; return a <= 50 ? Math.round(a / 10) * 10 : a < 62.5 ? 50 : a < 87.5 ? 75 : 100; };
      const pc1 = (x) => `${x < 0 && Number(Math.abs(x).toFixed(1)) !== 0 ? '−' : x > 0 && Number(Math.abs(x).toFixed(1)) !== 0 ? '+' : ''}${Math.abs(x).toFixed(1)}%`;
      const bx = await p.evaluate(() => [...document.querySelectorAll('[data-viz] [data-pic="market-map"] g[data-name]')].map((g) => { const T = (k) => g.querySelector(`[data-mm=${k}]`)?.textContent ?? null;
        return { name: g.dataset.name, tier: g.dataset.tier, up: g.dataset.up, step: +g.dataset.step, fill: g.querySelector('rect.mm-box').getAttribute('fill'), texts: [...g.querySelectorAll('text')].map((t) => t.textContent), move: T('move'), rose: T('rose'), best: T('best'), worst: T('worst'), ptr: T('pointer') || [...document.querySelectorAll('[data-viz] [data-pic="market-map"] [data-mm=callout]')].find((c2) => c2.dataset.for === g.dataset.name)?.querySelector('text')?.textContent || null /* 20 Nov: a box too small for words carries its pointer as a callout beside it */ }; }));
      const row = (nm) => GH.levels.industry.rows[nm].latest.members;
      check(bx.length === mapG.length && bx.every((b) => { const ms = sm(row(b.name)); return +b.up === ms.filter(([, x]) => x > 0).length && b.step === stepOf(gmove(row(b.name))) && (b.step === 0 || /teal/.test(b.fill) === (gmove(row(b.name)) > 0)); }), 'money map: every box carries how many of its stocks rose, and its colour step and hue follow its own move on the fixed 2% scale', bx.slice(0, 2));
      const big = bx.filter((b) => b.tier === 'L');
      check(big.length >= 3 /* 20 Nov: was 4; on an evening when one group takes a third of the money traded only three boxes reach the big tier at gallery width */ && big.every((b) => { const ms = sm(row(b.name)), mv = gmove(row(b.name)); return b.move === pc1(mv) && b.rose === `${ms.filter(([, x]) => x > 0).length} of ${row(b.name).length} stocks rose` && (ms.length < 2 || (b.best === `▲ ${ms[0][0]} ${pc1(ms[0][1])}` && b.worst === `▼ ${ms[ms.length - 1][0]} ${pc1(ms[ms.length - 1][1])}`)); }), `money map: each big box prints its move, "N of M stocks rose" and its best and worst stock (${big.length} boxes), = the group's own stocks`, big.slice(0, 1));
      check(bx.every((b) => b.tier === 'L' || b.texts.every((t) => !t.endsWith('…'))) && bx.every((b) => !b.move || b.texts.length >= 2), 'money map: below the big tier a name is printed whole or not at all, and a move never stands without a name or pointer', bx.filter((b) => b.tier !== 'L' && b.texts.some((t) => t.endsWith('…'))).slice(0, 3));
      v = await pic(p, 'market-map'); const pool = mapG.filter(([, r]) => r.latest.members.length >= 5).map(([nm, r]) => [nm, gmove(r.latest.members)]), bestN = [...pool].sort((a, b) => b[1] - a[1])[0], worstN = [...pool].sort((a, b) => a[1] - b[1])[0];
      check(v.best === bestN[0] && v.worst === worstN[0] && +v.full === 2 && /^(rose most|held up best)$/.test(bx.find((b) => b.name === bestN[0]).ptr || '') && /^(fell most|rose least)$/.test(bx.find((b) => b.name === worstN[0]).ptr || ''), `money map: the pointers sit on the best (${bestN[0]}) and worst (${worstN[0]}) of the groups with five or more stocks`, [v.best, v.worst]);
      for (const th of ['light', 'dark']) { await p.evaluate((t) => document.documentElement.setAttribute('data-theme', t), th); await p.waitForTimeout(250);
        const low = await p.evaluate(() => { const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', { willReadFrequently: true }); const rgb = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2]]; };
          const L = (c) => { const f = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
          return [...document.querySelectorAll('[data-viz] [data-pic="market-map"] g[data-name]')].flatMap((g) => { const bg = rgb(getComputedStyle(g.querySelector('rect.mm-box')).fill); return [...g.querySelectorAll('text')].filter((t) => t.textContent).map((t) => { const fg = rgb(getComputedStyle(t).fill); return [g.dataset.name, +((Math.max(L(fg), L(bg)) + 0.05) / (Math.min(L(fg), L(bg)) + 0.05)).toFixed(2)]; }); }).filter((x) => x[1] < 4.5); });
        check(low.length === 0, `money map (${th}): every label on a box reads at 4.5:1 or better against its own fill`, low.slice(0, 4)); }
      await p.evaluate(() => document.documentElement.removeAttribute('data-theme')); await p.waitForTimeout(200); }
    const rr = GI.filter(([, r]) => (r.weekly.rank20 || []).slice(-12).length === 12 && r.weekly.rank20.slice(-12).every((x) => typeof x === 'number')); v = await pic(p, 'rank-race');
    const climb = [...rr].sort((a, b) => b[1].rank20_change_12_weeks - a[1].rank20_change_12_weeks)[0];
    check(+v.groups === rr.length && +v.points === 12 && v.top === climb[0], `rank race: ${rr.length} groups over the last 12 weekly snapshots; top climber ${climb[0]} (+${climb[1].rank20_change_12_weeks} places)`, v);
    const lead5 = GI.filter(([, r]) => typeof r.weekly.rank20[r.weekly.rank20.length - 1] === 'number' && (r.latest?.members || []).length >= 4).sort((a, b) => a[1].weekly.rank20.at(-1) - b[1].weekly.rank20.at(-1)).slice(0, 5);
    const dots = lead5.reduce((s2, [, r]) => s2 + r.latest.members.filter((x) => typeof GH.stocks[x]?.ret_1d_pct === 'number').length, 0); v = await pic(p, 'dot-rows');
    check(+v.rows === 5 && +v.dots === dots, `dot rows: the 5 strongest industries (4+ stocks), ${dots} member dots at their move today (group_history.json)`, v);
    const bz = Object.values(MV.stocks).filter((s3) => typeof s3.vol_x === 'number' && typeof s3.ret_pct === 'number' && s3.vol_x > 0); v = await pic(p, 'busy-map');
    check(+v.dots === bz.length && +v.bought === bz.filter((d) => d.vol_x >= 2 && d.ret_pct > 0).length && +v.sold === bz.filter((d) => d.vol_x >= 2 && d.ret_pct < 0).length, 'busy map: every stock with a volume multiple; bought / sold hard counts (cloud_movers.json)', v);
    const rot = GI.filter(([, r]) => typeof r.weekly.rel_strength.at(-1) === 'number' && typeof r.weekly.momentum.at(-1) === 'number'); v = await pic(p, 'rotation-quarters');
    check(+v.groups === rot.length && +v.leading === rot.filter(([, r]) => r.weekly.quadrant.at(-1) === 'leading').length && +v.improving === rot.filter(([, r]) => r.weekly.quadrant.at(-1) === 'improving').length, `rotation quarters: ${rot.length} groups at their latest strength against the market and its 4-week change, quarter words from the file`, v);
    check(await p.evaluate(() => document.querySelectorAll('[data-pic="rotation-quarters"] path').length >= 3), 'rotation quarters: the three named groups carry a 4-week tail', null);
    v = await pic(p, 'candidate-map'); const z = { not: LIST.filter((x) => zone(x.dist) === 'not').length, ready: LIST.filter((x) => zone(x.dist) === 'ready').length, ran: LIST.filter((x) => zone(x.dist) === 'ran').length };
    check(+v.dots === LIST.length && +v.ready === z.ready && +v.ran === z.ran && +v.not === z.not, `candidate map: ${LIST.length} names; zones ${JSON.stringify(z)} from the 20-day-high distance`, v);
    check(v.named === EIGHT.map((x) => x.sym).join(','), `candidate map names tonight's eight (${EIGHT.map((x) => x.sym).join(', ')})`, v.named);
    const cd = await p.evaluate(() => [...document.querySelectorAll('[data-pic="candidate-map"] [data-sym]')].map((g) => [g.dataset.sym, +g.dataset.dist, +g.dataset.strength]));
    check(cd.length === LIST.length && cd.every(([s, d, st], i) => s === LIST[i].sym && near(d, LIST[i].dist, 1e-6) && near(st, LIST[i].s, 1e-6)), 'candidate map: each dot = its row (distance, strength)', cd.slice(0, 2));
    const fb = await p.evaluate(() => [...document.querySelectorAll('[data-pic="funnel"] [data-count]')].map((g) => +g.dataset.count));
    const wantF = [Object.keys(AX.rows).length, P.rows.length, LIST.length, READYN, QUAL.length, EIGHT.length];
    check(JSON.stringify(fb) === JSON.stringify(wantF) && EIGHT.every((x) => QUAL.includes(x)), `funnel: ${wantF.join(' -> ')} (actively traded, funds out, Watch, ready zone, 3+ of five, tonight's eight; the eight sit inside the 3+ band)`, fb);
    v = await pic(p, 'mini-charts'); const sl = await p.evaluate(() => [...document.querySelectorAll('[data-pic="mini-charts"] li[data-sym]')].map((l) => [l.dataset.sym, +l.dataset.count, l.dataset.marks, l.querySelector('.pc-short-id span')?.textContent || '', l.querySelector('[data-el=ST-DESC]')?.textContent || '', !!l.querySelector('svg'), l.querySelector('[data-el=ST-CHG]')?.textContent || '']));
    check(sl.length === EIGHT.length && sl.every((r, i) => r[0] === EIGHT[i].sym && r[1] === EIGHT[i].count && r[2] === EIGHT[i].marks.map((m) => (m ? 1 : 0)).join('') && r[4] === under(EIGHT[i].dist)), `tonight's eight rows = recomputed (order, five marks, count, distance words): ${EIGHT.map((x) => `${x.sym} ${x.count}`).join(', ')}`, sl.slice(0, 3));
    /* 23 Nov 2026: this check dates from 16 Nov, when a row was only its marks, group and distance words, so two equal rows meant one row copied
       into another. Since 19 Nov each row also prints its own 60-session price change (ST-CHG) over its own chart, and two real stocks can share
       all three words: on 23 Nov ORIENTHOT and INDHOTEL are both Hotels & Resorts (leading), 4 of 5 with the same marks, 0.3 usual daily moves
       under their highs, each recomputed correctly above. The printed change (+29% and +26%) is what tells them apart, so it is part of the key. */
    check(new Set(sl.map((r) => `${r[2]}|${r[3]}|${r[4]}|${r[6]}`)).size === sl.length, 'tonight\'s eight rows all differ (marks, group, distance, 60-session change)', sl.map((r) => [...r.slice(2, 5), r[6]]));
    check(sl.every((r) => { const g = AX.rows[r[0]]?.backdrop?.group; return g ? r[3] === `${g.name} · ${groupWord(r[0])}` : true; }), 'each row names its group with the group\'s state word (stock_axes)', sl.map((r) => r[3]));
    v = await pic(p, 'progress-rings'); check(+v.rings === lanes.length && +v.closed === lanes.reduce((s, l) => s + l.closed, 0) && +v.need === lanes.reduce((s, l) => s + l.need, 0), `progress rings: ${lanes.length} paper tests, ${lanes.reduce((s, l) => s + l.closed, 0)} of ${lanes.reduce((s, l) => s + l.need, 0)} trades finished (the four ledgers)`, v);
    const f0 = EIGHT[0].r, pl = f0.plan; v = await pic(p, 'price-risk-aim');
    check(v.sym === f0.sym && near(+v.entry, entryOf(pl)) && near(+v.stop, pl.stop) && near(+v.target, pl.plus3r) && +v.shares === pl.shares && near(+v.risk, pl.risk_rs) && Math.abs(pl.shares * (entryOf(pl) - pl.stop) - pl.risk_rs) <= 1 && near(+v.aim, pl.shares * (pl.plus3r - entryOf(pl)), 0.5), `price chart with the trade (${f0.sym}): entry, exit price, first target, shares, risk = shares x (entry - exit price), aim`, v);
    v = await pic(p, 'account-bar'); check(+v.capital === CAP && near(+v.position, pl.position_rs) && near(+v.risk, pl.risk_rs), 'account bar = capital, position and risk from the plan', v);
    const g = AX.rows[f0.sym]?.backdrop?.group; v = await pic(p, 'peer-row');
    const ghHit = ['industry', 'theme'].map((lvl) => { const e = Object.entries(GH.levels[lvl].rows).find(([, r]) => (r.latest?.members || []).includes(f0.sym)); return e ? [lvl, e[0], e[1]] : null; }).find(Boolean);
    if (ghHit) { const [lvl, gname, row] = ghHit; const mem = row.latest.members.filter((m) => typeof GH.stocks[m]?.ret_20d_pct === 'number'); const ng = Object.values(GH.levels[lvl].rows).filter((r) => typeof r.weekly.ret20_pct.at(-1) === 'number').length;
      check(v.group === gname && +v.members === mem.length && +v.groups === ng, `peer row: ${f0.sym}'s ${lvl} group ${gname}, ${mem.length} member stocks and ${ng} groups on their 20-day move (group_history.json)`, v); }
    v = await pic(p, 'plan-timeline'); check(+v.rules === 5 && +v.horizon === 40, 'plan timeline: 5 rules over the 40-day limit of the exit rule', v);
    const lt = F._meta.lab_title_numbers; v = await pic(p, 'setup-squares'); const cells = await p.evaluate(() => { const o = {}; document.querySelectorAll('[data-pic="setup-squares"] [data-k]').forEach((i) => { o[i.dataset.k] = (o[i.dataset.k] || 0) + 1; }); return o; });
    check(+v.total === lt.rows_total && +v.money === lt.rows_edge && +v.beats === BD.lead.lead_rows && cells.beats === BD.lead.lead_rows && (cells.money || 0) === lt.rows_edge && cells.none === lt.rows_total - lt.rows_edge - BD.lead.lead_rows, `${lt.rows_total} squares: ${lt.rows_edge} made money, ${BD.lead.lead_rows} beat random, ${lt.rows_total - lt.rows_edge - BD.lead.lead_rows} no advantage (findings + asym_board)`, [v, cells]);
    /* 20 Nov: the slow monthly rule's year-by-year record, read from the paper account's own history block */
    { const MH = J('paper_portfolio_momentum.json').portfolios[0], h = MH.history, ys = Object.keys(h.by_year_pct).sort(); v = await pic(p, 'slow-years');
      const yb = await p.evaluate(() => [...document.querySelectorAll('[data-pic="slow-years"] [data-pc=year]')].map((g) => [g.dataset.year, +g.dataset.v, g.dataset.b === '' ? null : +g.dataset.b, g.querySelector('[data-pc=ahead]')?.dataset.a ?? null]));
      const ahead = ys.slice(0, h.years_compared).filter((y2) => h.by_year_pct[y2] > h.every_liquid_stock_by_year_pct[y2]).length;
      check(+v.years === ys.length && +v.ahead === h.years_ahead && +v.compared === h.years_compared && near(+v.yearly, h.yearly_return_pct) && near(+v.bench, h.every_liquid_stock_yearly_pct) && near(+v.worst, h.worst_fall_pct) && +v.losing === h.losing_years
        && yb.length === ys.length && yb.every((r, i) => r[0] === ys[i] && near(r[1], h.by_year_pct[ys[i]]) && near(r[2], h.every_liquid_stock_by_year_pct[ys[i]])),
        `slow rule: ${ys.length} years drawn at the file's values; ${h.yearly_return_pct}% a year against ${h.every_liquid_stock_yearly_pct}%, worst fall ${h.worst_fall_pct}%, ${h.losing_years} losing years (paper_portfolio_momentum.json history)`, [v, yb.slice(0, 3)]);
      check(ahead === h.years_ahead && v.strip === '1' && yb.filter((r) => r[3] === '1').length === h.years_ahead && yb.filter((r) => r[3] === '0').length === h.years_compared - h.years_ahead && yb.filter((r) => r[3] === '').length === ys.length - h.years_compared,
        `slow rule: the ahead / behind strip shows ${h.years_ahead} teal and ${h.years_compared - h.years_ahead} amber, recounted here from the yearly figures (${ahead}); the ${ys.length - h.years_compared} year(s) outside the comparison are left empty`, yb.map((r) => r[3]).join(''));
      const sl = await p.evaluate(() => { const f = document.querySelector('[data-pic="slow-years"]'); return [f?.querySelector('[data-pc=title]')?.textContent || '', f?.querySelector('[data-pc=under]')?.textContent || '', f?.querySelector('[data-pc=how]')?.textContent || '']; });
      { const AU = J('slow_rule_audit.json'), sg = (v2) => `${v2 < 0 ? '−' : '+'}${Math.abs(v2).toFixed(1)}%`;   /* 21 Nov: the yearly figure is quoted as a range (execution audit) */
        check(AU.published_yearly_pct === h.yearly_return_pct && sl[1].startsWith(`${sg(AU.renamed_frozen_yearly_pct)} to ${sg(h.yearly_return_pct)} a year against ${sg(h.every_liquid_stock_yearly_pct)}`) && AU.above_random_of_100_either_way === 100, `slow rule: the yearly figure is quoted as the range ${sg(AU.renamed_frozen_yearly_pct)} to ${sg(h.yearly_return_pct)} (slow_rule_audit.json; its published figure equals the account's history block)`, sl[1]); }
      check(/past prices/.test(sl[0]) && sl[0].includes(`${h.years_ahead} of ${h.years_compared} years`) && sl[0].includes(`fell ${Math.abs(h.worst_fall_pct).toFixed(1)}%`) && /replay, not traded/.test(sl[2]) && (MH.first_entry_session ? /On paper since/.test(sl[1]) : /Not tried on paper yet\./.test(sl[1])) && !/proven|will|should|recommend/i.test(sl.join(' ')),
        'slow rule: the title says "past prices", gives the years ahead and the worst fall together; the face says it is a replay and whether the paper test has started; no word of proof or advice', sl);
      /* 23 Nov: after Indian tax and costs (edge hunt F3) */
      { const src = TAXP?._meta?.sources || {}, ks = Object.keys(src);
        check(!!F3 && ks.length >= 16 && ks.every((k) => src[k].file === 'design/data/edge_hunt_f3_isin_tax.json' && JSON.stringify(TAXP[k]) === JSON.stringify(at(F3, src[k].path))),
          `after tax: every value in slow_rule_after_tax.json (${ks.length}) equals edge hunt F3's file at its recorded path`, ks.filter((k) => JSON.stringify(TAXP[k]) !== JSON.stringify(at(F3, src[k].path))));
        const pr = ['rule', 'DELIST_HAIR_50', 'ITEMISED', 'post_tax'];
        check(!!F3 && TAXP.yearly_after_tax_pct === at(F3, [...pr, 'yearly_return_pct']) && TAXP.every_stock_yearly_after_tax_pct === at(F3, ['benchmark', 'DELIST_HAIR_50', 'ITEMISED', 'post_tax', 'yearly_return_pct']) && TAXP.random_middle_yearly_after_tax_pct === at(F3, ['random', 'DELIST_HAIR_50', 'post_tax', 'median_yearly_pct'])
          && TAXP.tax_paid_rs === at(F3, [...pr, 'tax_paid_total_rs']) && TAXP.end_value_after_tax_rs === at(F3, [...pr, 'end_value_rs']) && TAXP.worst_fall_after_tax_pct === at(F3, [...pr, 'worst_drawdown_pct']) && TAXP.short_term_share_of_gains_pct === at(F3, [...pr, 'short_term_share_of_gains_pct']) && TAXP.word === F3.readings.word,
          `after tax: the primary arm (delisted at half, itemised costs, after tax) is the one copied: ${sgp(TAXP.yearly_after_tax_pct)} a year against ${sgp(TAXP.every_stock_yearly_after_tax_pct)}, random middle ${sgp(TAXP.random_middle_yearly_after_tax_pct)}, word "${TAXP.word}"`, [TAXP.yearly_after_tax_pct, TAXP.every_stock_yearly_after_tax_pct]);
        const off = F3?.continuity?.audit_13_check_after_the_run?.stitched_to_a_symbol_not_on_that_list || [];
        check(TAXP.more.includes(`by name ${off.length} of the ${F3?.continuity?.audit_13_stitched} matched audit holdings went to a different company`) && off.every((o) => TAXP.more.includes(`${o[0]} to ${o[1]}`)) && /NSE's official symbol-change check is a local step/.test(TAXP.more) && TAXP.more.includes(`Tax: ${F3?._meta?.tax_law}.`)
          && ['₹39,90,269', '₹4,57,681', '82.4%', '−56.9%', '+6.9%'].every((x) => TAXP.more.includes(x)) && !/proven|will|should|recommend/i.test(TAXP.more),
          'after tax: the "more" text carries the continuity caution (3 of 10 joins by name to another company, NSE check a local step), the tax law as F3 states it, and F3\'s rupee figures; no word of proof or advice', TAXP.more);
        const tl = await p.evaluate(`(${taxLine.toString()})(document.querySelector('[data-pic="slow-years"] [data-pc=after-tax]'))`);
        check(near(+tl[0], TAXP.yearly_after_tax_pct) && near(+tl[1], TAXP.every_stock_yearly_after_tax_pct) && tl[2] === TAXWANT && tl[3] === TAXP.more && tl[4] === TAXP.more,
          `slow rule: the after-tax line reads "${TAXWANT}" (the payload's values), with the payload's "more" text behind the hover`, tl.slice(0, 3));
        const alt = await p.evaluate(() => document.querySelector('[data-pic="slow-years"] [data-pc=img]')?.getAttribute('aria-label') || '');
        check(alt.includes(`After tax and costs ${sgp(TAXP.yearly_after_tax_pct)} a year against ${sgp(TAXP.every_stock_yearly_after_tax_pct)}.`), 'slow rule: the text alternative carries the after-tax figures too', alt.slice(-120)); } }
    const fc = F.findings.first_entry_contamination.numbers, im = F.findings.in_motion_20.numbers; const want = [[im.net_per_trade, im.corrected_net_per_trade], ...['study3.PI', 'study3.C3R', 'study3.OWNER_COMBO'].map((k) => [fc[`${k}.with`], fc[`${k}.without`]])];
    const cn = await p.evaluate(() => [...document.querySelectorAll('[data-pic="connectors"] [data-before]')].map((g) => [+g.dataset.before, +g.dataset.after]));
    check(cn.length === 4 && cn.every((x, i) => near(x[0], want[i][0] * 100, 1e-6) && near(x[1], want[i][1] * 100, 1e-6)), 'connectors: before / after the trap removal = findings.json figures x 100 (rupees per Rs 100 risked)', cn);
    const rs = Object.entries(F.findings).flatMap(([id, x]) => { const nn = x.numbers || {}; const pre = typeof nn.corrected_own_per_day === 'number' ? 'corrected_own_per_day' : 'own_per_day'; return [nn[pre], nn[`${pre}_lo`], nn[`${pre}_hi`]].every((q) => typeof q === 'number') ? [[id, nn[pre] * 100, nn[`${pre}_lo`] * 100, nn[`${pre}_hi`] * 100]] : []; });
    const rl2 = await p.evaluate(() => [...document.querySelectorAll('[data-pic="results-line"] [data-id]')].map((g) => [g.dataset.id, +g.dataset.mean, +g.dataset.lo, +g.dataset.hi]));
    check(rl2.length === rs.length && rs.every(([id, m, lo, hi]) => { const x = rl2.find((y) => y[0] === id); return x && near(x[1], m, 1e-6) && near(x[2], lo, 1e-6) && near(x[3], hi, 1e-6); }), `results on one line: ${rs.length} studies with their likely range, x 100 (findings.json)`, rl2.slice(0, 2));
    /* dot pile and path fan = outcome_shapes.json, drawn on the cell without newly traded stocks by default */
    const kindN = {}; LIST.forEach((x) => { kindN[x.r.playbook.id] = (kindN[x.r.playbook.id] || 0) + 1; }); const mainK = Object.entries(kindN).sort((a2, b2) => b2[1] - a2[1])[0][0], ST = P.board.market_state;
    const cellS = OS.playbooks[mainK].states[ST].seasoned, cellA = OS.playbooks[mainK].states[ST].all_stocks; v = await pic(p, 'dot-pile');
    const pd = await p.evaluate(() => [...document.querySelectorAll('[data-pic="dot-pile"] circle')].length);
    check(v.kind === mainK && v.state === ST && v.which === 'seasoned' && +v.trades === cellS.trades && near(+v.lost, cellS.dot_pile.lost_pct, 1e-9) && near(+v.avg, cellS.dot_pile.mean_per_100, 1e-9) && pd === 50, `dot pile: ${OS.playbooks[mainK].name} in ${ST} markets without newly traded stocks, ${cellS.trades} trades, 50 dots, ${Math.round(cellS.dot_pile.lost_pct)} of 100 lost, average ${cellS.dot_pile.mean_per_100}`, [v, pd]);
    const underTxt = await p.evaluate(() => document.querySelector('[data-pic="dot-pile"] [data-pc=under]')?.textContent || '');
    check(underTxt.startsWith(`${Math.round(cellS.dot_pile.lost_pct)} of 100 lost; the average was`) && (await p.evaluate(() => document.querySelectorAll('[data-pic="dot-pile"] [data-pc=pointer]').length)) >= 2, 'dot pile: two pointers (loss cluster, winners) and the one-sentence reading under it', underTxt);
    const tipQ = await p.evaluate(() => [...document.querySelectorAll('[data-pic="dot-pile"] circle[data-tip]')].map((c2) => c2.getAttribute('data-tip')));
    check(tipQ.length === 50 && tipQ.every((t, i) => t.includes(`${cellS.dot_pile.quantiles_per_100[i] < 0 ? '−' : ''}₹${Math.round(Math.abs(cellS.dot_pile.quantiles_per_100[i])).toLocaleString('en-IN')} per`)), 'dot pile: each dot\'s figure = its quantile in the file', tipQ.slice(0, 2));
    await p.click('[data-pic="dot-pile"] [data-pc=pile-switch]'); await p.waitForTimeout(200); v = await pic(p, 'dot-pile');
    check(v.which === 'all' && +v.trades === cellA.trades && near(+v.avg, cellA.dot_pile.mean_per_100, 1e-9), `dot pile switch "All stocks": ${cellA.trades} trades, average ${cellA.dot_pile.mean_per_100}`, v);
    const fk = f0.playbook.id, fc2 = OS.playbooks[fk]?.states?.[ST]?.seasoned; v = await pic(p, 'path-fan');
    if (fc2 && !fc2.too_few) { const L = fc2.path_fan.losers; let want = null; for (const k of [2, 5, 10]) if (L[`out_by_session_${k}_pct`] >= 70) { want = [k, L[`out_by_session_${k}_pct`]]; break; } if (!want) want = [10, L.out_by_session_10_pct];
      check(v.kind === fk && +v.trades === fc2.trades && +v.out_n === want[0] && near(+v.out_pct, want[1], 1e-9), `path fan (${OS.playbooks[fk].name}, ${ST}): ${fc2.trades} trades; ${want[1]} of 100 losers out within ${want[0]} sessions`, v);
      const fl = await p.evaluate(() => [/exit price if wrong/.test(document.querySelector('[data-pic="path-fan"] svg')?.textContent || ''), document.querySelectorAll('[data-pic="path-fan"] [data-pc=pointer]').length]);
      check(fl[0] && fl[1] >= 1, 'path fan: the exit price drawn as a labelled line and the "most losers are out within N sessions" pointer', fl); }
    const hm = await p.evaluate(() => ['dot-pile', 'path-fan'].map((k) => document.querySelector(`[data-pic="${k}"] [data-pc=how]`)?.getAttribute('title') || ''));
    check(hm.every((t) => /stronger signs were taken out first/.test(t)), 'dot pile and path fan: the routing note sits in the how-to-read hover', hm);
    const RC = (TR.recent_calls || []).filter((c2) => c2.provenance?.first_session); v = await pic(p, 'call-timeline');
    const cdays = new Set(RC.map((c2) => c2.provenance.first_session)).size, copen = RC.filter((c2) => c2.status === 'OPEN').length, cclosed = RC.filter((c2) => c2.status === 'CLOSED').length;
    const ctitle = await p.evaluate(() => document.querySelector('[data-viz] [data-pic="call-timeline"] [data-pc=title]')?.textContent || '');
    check(+v.calls === RC.length && +v.days === cdays && +v.open === copen && +v.closed === cclosed && ctitle === `Only ${cdays} call days so far; ${copen} of the ${RC.length} calls shown are still open, marked at the ${ds(TR._meta.latest_price_session)} close`, `call timeline: ${RC.length} recent calls on ${cdays} days, ${copen} open (marked), ${cclosed} closed (track_record.json); no verdict word`, [v, ctitle]);
    const cdots = await p.evaluate(() => [...document.querySelectorAll('[data-viz] [data-pic="call-timeline"] circle[data-tip]')].length);
    check(cdots === RC.filter((c2) => typeof c2.result?.pct_of_entry === 'number').length, 'call timeline: one dot per call with a result', cdots);
    /* files that lag the prices say their own date on the picture (never assumed equal) */
    const fd = await p.evaluate(() => ['market-map', 'rank-race', 'dot-rows', 'rotation-quarters', 'peer-row', 'dot-pile', 'path-fan'].map((k) => { const f = document.querySelector(`[data-viz] [data-pic="${k}"]`); return [k, f?.querySelector('[data-pc=note]')?.textContent || '', f?.dataset.asof ?? null]; }));
    const ghD = GH._meta.session, osD = OS._meta.session;
    check(fd.every(([k, note, asof]) => { const want = ['dot-pile', 'path-fan'].includes(k) ? osD : ghD; return (asof === null || asof === want) && note.includes(ds(want)) && (want === DD.prices || note.includes(`prices are ${ds(DD.prices)}`) || ['dot-pile', 'path-fan'].includes(k)); }), `pictures from group_history.json (${ds(ghD)}) and outcome_shapes.json (${ds(osD)}) state their own file date; prices are ${ds(DD.prices)}`, fd);
    const mmTitle = await p.evaluate(() => document.querySelector('[data-viz] [data-pic="market-map"] [data-pc=title]')?.textContent || '');
    check(ghD === DD.prices ? /today/.test(mmTitle) : mmTitle.includes(`on ${ds(ghD)}`) && !/today/.test(mmTitle), `market map title names its day (${ghD === DD.prices ? 'today' : 'on ' + ds(ghD)})`, mmTitle);
    const ol = await p.evaluate(OVERLAPS, '[data-viz]'); check(ol.length === 0, 'gallery: no two labels overlap inside any picture', ol.slice(0, 6));
    check(errs.length === 0, 'gallery: no page error', errs.slice(0, 2)); await c.close(); }

  /* reduced motion: marks do not animate; normal: they do (once) */
  { const a = await ctx({ rm: 'reduce' }), n = await ctx(); await open(a.p, 'viz', '[data-pic="setup-squares"]'); await open(n.p, 'viz', '[data-pic="setup-squares"]');
    const an = (p) => p.evaluate(() => [...document.querySelectorAll('.pc-in')].slice(0, 200).map((e) => [getComputedStyle(e).animationName, getComputedStyle(e).animationIterationCount]));
    const ra = await an(a.p), na = await an(n.p);
    check(ra.length > 0 && ra.every((x) => x[0] === 'none'), 'reduced motion: no picture animates', ra.slice(0, 2));
    check(na.length > 0 && na.every((x) => x[0] === 'pc-in' && x[1] === '1'), 'motion on: marks draw in once, never loop', na.slice(0, 2)); await a.c.close(); await n.c.close(); }

  /* gallery at 390 and dark */
  /* 20 Nov: label overlaps were being found one width at a time (390, then 560, 640, 768). One sweep: every step, every why-picture open, six widths between a small phone and a laptop */
  { const bad = []; for (const w of [360, 390, 560, 640, 768, 1024]) { const { c, p } = await ctx({ w }); for (const n of [1, 2, 3, 4, 5]) { await open(p, `step/${n}`, 'main[data-el=STEP] [data-pic]');
        const ol = await p.evaluate(async (fn) => { document.querySelectorAll('main[data-el=STEP] .st-why').forEach((d) => { d.open = true; }); await new Promise((r) => setTimeout(r, 500)); return (0, eval)(`(${fn})`)('main[data-el=STEP]'); }, OVERLAPS.toString());
        ol.forEach((x) => bad.push([w, n, ...x])); } await c.close(); }
    check(bad.length === 0, 'width sweep: no two labels overlap inside any picture on any step at 360, 390, 560, 640, 768 and 1024 wide (30 pages)', bad.slice(0, 8)); }
  for (const o of [{ w: 390 }, { w: 1600, dark: true }]) { const { c, p, errs } = await ctx(o); await open(p, 'viz', '[data-pic="setup-squares"]');
    const ov = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    check(ov <= 0, `gallery @${o.w}${o.dark ? ' dark' : ''}: no sideways scroll`, ov); check(errs.length === 0, `gallery @${o.w}${o.dark ? ' dark' : ''}: no page error`, errs.slice(0, 2)); await c.close(); }

  /* ================= STEPS ================= */
  /* landing and routes */
  { const { c, p, errs } = await ctx();
    /* preview, not default (main session, 16 Nov 2026): the clean landing stays Tonight's read; the steps open from the masthead's "Preview: new design" */
    await p.goto(`${BASE}/?desk=clean`, { waitUntil: 'load' }); await p.waitForSelector('main[data-el=RD]', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(800);
    let s = await p.evaluate(() => [location.hash, !!document.querySelector('main[data-el=RD]'), !!document.querySelector('main[data-el=STEP]'), document.querySelector('.sn-preview')?.getAttribute('aria-current') ?? null]);
    check(s[0] === '' && s[1] && !s[2] && s[3] === null, 'clean look, no hash: still lands on Tonight\'s read (the steps are a preview, not the default)', s);
    await p.goto(`${BASE}/?desk=clean#nonsense`, { waitUntil: 'load' }); await p.waitForSelector('main[data-el=RD]').catch(() => {}); await p.waitForTimeout(500); s = await p.evaluate(() => [!!document.querySelector('main[data-el=RD]'), !!document.querySelector('main[data-el=STEP]')]);
    check(s[0] && !s[1], 'clean look, unknown hash: lands on Tonight\'s read, not on the steps', s);
    await p.locator('.sn-mast .sn-preview').click(); await p.waitForSelector('main[data-el=STEP][data-step="1"]', { timeout: 20000 }).catch(() => {});
    s = await p.evaluate(() => [location.hash, document.querySelector('main[data-el=STEP]')?.dataset.step, document.querySelector('.sn-preview')?.getAttribute('aria-current')]);
    check(s[0] === '#step/1' && s[1] === '1' && s[2] === 'true', 'masthead "Preview: new design" opens #step/1 and is current there', s);
    await p.goto(`${BASE}/?desk=clean#step`, { waitUntil: 'load' }); await p.waitForSelector('main[data-el=STEP]').catch(() => {}); await p.waitForTimeout(400); s = await p.evaluate(() => [location.hash, document.querySelector('main[data-el=STEP]')?.dataset.step]);
    check(/^#step(\/1)?$/.test(s[0]) && s[1] === '1', 'bare #step opens step 1', s);
    for (let n = 1; n <= 5; n++) { await open(p, `step/${n}`, `main[data-el=STEP][data-step="${n}"]`); const t = await p.evaluate(() => ({ step: document.querySelector('main[data-el=STEP]')?.dataset.step, cur: [...document.querySelectorAll('[data-step-bar=top] [aria-current=step]')].map((a) => a.dataset.n), sr: document.querySelector('[data-step-bar=top] [data-el=ST-SR]')?.textContent, q: document.querySelector('.st-q')?.textContent, bars: document.querySelectorAll('[data-step-bar]').length, nb: [...document.querySelectorAll('[data-step-bar] [data-go]')].map((a) => a.dataset.go).join(',') }));
      check(t.step === String(n) && t.cur.join() === String(n) && t.sr === `Step ${n} of 5` && t.bars === 2 && t.nb === 'back,next,back,next', `#step/${n}: the step renders, its step current, "Step ${n} of 5", Back and Next at top and bottom`, t); }
    const qs = await p.evaluate(() => [...document.querySelectorAll('[data-step-bar=top] .st-step span')].map((x) => x.textContent));
    check(qs.join() === 'Market,Movers,Candidates,Plan,Proof', 'step bar labels: Market · Movers · Candidates · Plan · Proof', qs);
    /* Next / Back / arrows */
    await open(p, 'step/1', '[data-step="1"]'); await p.click('[data-step-bar=top] [data-go=next]'); await p.waitForSelector('main[data-el=STEP][data-step="2"]'); await p.click('[data-step-bar=bottom] [data-go=next]'); await p.waitForSelector('main[data-el=STEP][data-step="3"]');
    await p.click('[data-step-bar=top] [data-go=back]'); await p.waitForSelector('main[data-el=STEP][data-step="2"]'); await p.keyboard.press('ArrowRight'); await p.waitForSelector('main[data-el=STEP][data-step="3"]'); await p.keyboard.press('ArrowLeft'); await p.waitForSelector('main[data-el=STEP][data-step="2"]');
    await p.goBack(); await p.waitForTimeout(400); s = await p.evaluate(() => [location.hash, document.querySelector('main[data-el=STEP]')?.dataset.step]);
    check(s[0] === '#step/3' && s[1] === '3', 'Next / Back (top and bottom), arrow keys and the browser back button move between steps', s);
    await open(p, 'step/4/APOLLO', '[data-el=ST-BOX]'); s = await p.evaluate(() => [document.querySelector('[data-el=ST-BOX]')?.dataset.sym, document.querySelector('main[data-el=STEP]')?.dataset.step]);
    check(s[0] === 'APOLLO' && s[1] === '4', '#step/4/<SYMBOL> opens that stock', s);
    /* legacy routes still land */
    const ROOT = { desk: 'DC', tonight: 'TN', market: 'MC', today: 'TC', map: 'PC', radar: 'RC', command: 'CC', flow: 'FC', ep: 'EC', ipo: 'IC', setups: 'SC', holdings: 'HC', lab: 'LC', read: 'RD', stock: 'ST', paper: 'PP' }; const badR = [];
    for (const [r, el] of Object.entries(ROOT)) { await p.goto(`${BASE}/?desk=clean#${r}`, { waitUntil: 'load' }); await p.waitForSelector(`main[data-el=${el}]`, { timeout: 30000 }).catch(() => {}); const ok = await p.evaluate(([r, el]) => location.hash === '#' + r && !!document.querySelector(`main[data-el=${el}]`) && document.querySelector('.sn-mast [aria-current=page]')?.dataset.nav === r && !document.querySelector('main[data-el=STEP]'), [r, el]); if (!ok) badR.push(r); }
    check(badR.length === 0, 'all 13 screens + read, stock, paper still land on their own route with their sub-tab current', badR);
    await p.goto(`${BASE}/?desk=classic#step/3`, { waitUntil: 'load' }); await p.waitForSelector('.sm-masthead').catch(() => {}); await p.waitForTimeout(500);
    check(await p.evaluate(() => !!document.querySelector('[data-desk="1"]') && !document.querySelector('main[data-el=STEP]') && !document.querySelector('.sn-mast')), 'classic look, #step/3 (clean only): opens DESK, classic untouched', null);
    check(errs.length === 0, 'routes: no page error', errs.slice(0, 2)); await c.close(); }

  /* step content, both themes, 1600 */
  const leads = {};
  for (const dark of [false, true]) {
    const { c, p, errs } = await ctx({ dark }); const T = dark ? ' (dark)' : '';
    for (let n = 1; n <= 5; n++) {
      await open(p, `step/${n}`, `main[data-el=STEP][data-step="${n}"] [data-pic]`); if (n === 4) await p.waitForSelector('[data-pic="price-risk-aim"][data-closes]').catch(() => {});
      const s = await p.evaluate(() => { const root = document.querySelector('main[data-el=STEP]'); const pics = [...root.querySelectorAll('[data-pic]')].map((f) => f.dataset.pic);
        const stray = [...root.querySelectorAll('svg')].filter((v) => !v.closest('[data-pic]')).length;
        const vis = (e) => { const r = e.getBoundingClientRect(), st = getComputedStyle(e); return r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && !e.closest('[hidden]') && !e.closest('details:not([open]) > :not(summary)'); };
        const words = (pred) => { let n = 0; const w = document.createTreeWalker(document.querySelector('main[data-el=STEP]'), NodeFilter.SHOW_TEXT); for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement; if (!el || el.closest('[data-maths]') || el.closest('.pc-tip') || el.closest('svg') || el.closest('[data-pc=img]') || !vis(el)) continue; const r = el.getBoundingClientRect(); if (!pred(r)) continue; n += t.textContent.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length; } return n; };
        const bar = [...document.querySelectorAll('[data-step-bar=top] a, [data-step-bar=top] span:not(.st-sr)')].filter((e) => !e.children.length || e.tagName === 'A').map((e) => e.textContent).join(' ').split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length;
        const txt = (() => { const cl = root.cloneNode(true); cl.querySelectorAll('[data-maths], .pc-tip').forEach((x) => x.remove()); return cl.textContent; })();
        const alts = [...root.querySelectorAll('[aria-label]')].map((e) => e.getAttribute('aria-label')).join(' ');
        return { pics, stray, fold: words((r) => r.top < 1000 - window.scrollY) + bar, txt, alts, date: [document.querySelector('[data-el=ST-DATE]')?.dataset.prices, document.querySelector('[data-el=ST-DATE]')?.dataset.older, document.querySelector('[data-el=ST-DATE]')?.textContent] }; });
      { const ol = await p.evaluate(async (fn) => { document.querySelectorAll('main[data-el=STEP] .st-why').forEach((d) => { d.open = true; }); await new Promise((r) => setTimeout(r, 400)); return (0, eval)(`(${fn})`)('main[data-el=STEP]'); }, OVERLAPS.toString());
        check(ol.length === 0, `step ${n}${T}: no two labels overlap inside any picture (every why-picture opened)`, ol.slice(0, 6));
        await p.evaluate(() => { const ds = [...document.querySelectorAll('main[data-el=STEP] .st-why')]; ds.forEach((d, i) => { d.open = i < 2; }); }); }
      if (!dark && n !== 3 && n !== 4) { const say = await p.evaluate(() => [document.querySelector('[data-el=ST-WORD]')?.textContent, document.querySelector('[data-el=ST-SAY]')?.textContent]);
        let want = null;
        if (n === 1) { const sp = AX.market.run_lengths[AX.market.current_run.state]; want = [MW[P.market.state], `${Math.round(P.market.breadth_pct_above_50d_average)} of 100 stocks are in an uptrend; ${MW[P.market.state].toLowerCase()} for ${CM.today.run.sessions} trading days; spells like this usually last ${sp.median}.`]; }
        if (n === 5) { const lt = F._meta.lab_title_numbers; want = [lt.rows_edge > 0 ? 'Some' : 'Not yet', `${lt.rows_edge} of ${lt.rows_total} evening setups have been shown to make money; ${Object.values(PL).flatMap((x) => x?.summary || []).reduce((s2, x) => s2 + (x.closed || 0), 0)} paper trades have finished. One slow monthly rule beat holding every stock on past prices.` /* every closed trade in the four ledgers (16 Nov audit: the rings count only what each read rule counts) */]; }
        if (n === 2) { const G = CG.levels.industry.rows.filter((r2) => typeof r2.ret_1d_pct === 'number' && r2.members_liquid > 0).map((r2) => ({ nm: r2.name, mv: r2.ret_1d_pct, k: r2.members_liquid }));
          const up = G.filter((g2) => g2.mv > 0).length, big = G.filter((g2) => g2.k >= 5), top3 = [...(big.length ? big : G)].sort((a2, b2) => b2.mv - a2.mv).slice(0, 3).map((g2) => g2.nm), st3 = MV.lists.gainers_normal_days.names.slice(0, 3), dn = up * 2 < G.length;
          want = [dn ? 'Mostly down' : 'Mostly up', `${dn ? `${G.length - up} of ${G.length} groups fell; holding up best: ${top3.join(', ')}.` : `${up} of ${G.length} groups rose, led by ${top3.join(', ')}.`} Biggest moves for their usual size: ${st3.join(', ')}.`]; }
        check(say[0] === want[0] && say[1] === want[1], `step ${n} answer: "${want[0]}" ${want[1]}`, say); }
      if (!dark && n === 5) { const tl = await p.evaluate(`(${taxLine.toString()})(document.querySelector('main[data-el=STEP] [data-pic="slow-years"] [data-pc=after-tax]'))`);
        check(tl[2] === TAXWANT && near(+tl[0], TAXP.yearly_after_tax_pct) && near(+tl[1], TAXP.every_stock_yearly_after_tax_pct) && tl[3] === TAXP.more, `step 5: the slow rule's after-tax line "${TAXWANT}" = slow_rule_after_tax.json, caution behind the hover`, tl.slice(0, 3)); }
      if (!dark) { const wo = await p.evaluate(() => [...document.querySelectorAll('main[data-el=STEP] .st-why')].map((d) => d.open));
        check(wo.length >= 2 && wo.slice(0, 2).every(Boolean) && wo.slice(2).every((x) => !x), `step ${n}: the first two why-pictures open, the rest closed (${wo.length} in all)`, wo); }
      if (!dark) leads[n] = s.pics[0];
      check(s.pics.length > 0 && s.pics.every((k) => PICKS[n].includes(k)) && s.stray === 0, `step ${n}${T}: only pictures section 4 picks for this step, no other chart`, [s.pics, s.stray]);
      check(workshopIn(s.txt).length === 0 && workshopIn(s.alts).length === 0, `step ${n}${T}: no workshop word on the screen or in the text alternatives (the maths expand excepted)`, [workshopIn(s.txt), workshopIn(s.alts)]);
      if (!dark) check(s.fold <= 170, `step ${n}: first screenful (1600 x 1000), first two why-pictures open, <= 170 visible words (main session, 16 Nov: pictures matter more than a tight fold) of prose, step bar included, labels drawn inside pictures (svg or the picture box) not counted (${s.fold})`, s.fold);
      check(s.date[0] === DD.prices && s.date[1] === DD.nightly && s.date[2] === `Prices: ${ds(DD.prices)}. Older parts: ${ds(DD.nightly)}.`, `step ${n}${T}: date line "Prices: ${ds(DD.prices)}. Older parts: ${ds(DD.nightly)}." from data_dates.json`, s.date);
      /* why-blocks: each <= 60 words when open */
      if (!dark && (n === 3 || n === 4)) { const wb = await p.evaluate(async () => { const out = []; for (const d of document.querySelectorAll('main[data-el=STEP] .st-why')) { d.open = true; await new Promise((r) => setTimeout(r, 120)); const cl = d.cloneNode(true); cl.querySelectorAll('[data-maths], .pc-tip, [data-pc=table], .pc-before, svg, [data-pc=img]').forEach((x) => x.remove()); out.push([d.querySelector('summary').textContent, cl.textContent.split(/\s+/).filter((x) => /[A-Za-z]/.test(x)).length]); } return out; });
        check(wb.every((x) => x[1] <= 60), `step ${n}: every why-block <= 60 words of prose when open (labels drawn inside the picture not counted)`, wb); }
      /* dark / light contrast of the status words and chips on their zone colours */
      const cr = await p.evaluate(() => { const L = (c) => { const m = c.match(/[\d.]+/g).map(Number); const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
        return [...document.querySelectorAll('main[data-el=STEP] .st-word, [data-step] .st-chip')].map((e) => { const a = L(getComputedStyle(e).color), b = L(getComputedStyle(e).backgroundColor); return [e.textContent, (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)]; }); });
      check(cr.length > 0 && cr.every((x) => x[1] >= 4.5), `step ${n}${T}: status word and chips >= 4.5:1 on their zone colours (min ${Math.min(...cr.map((x) => x[1])).toFixed(1)})`, cr.filter((x) => x[1] < 4.5).slice(0, 3));
      check(errs.length === 0, `step ${n}${T}: no page error`, errs.slice(0, 2));
    }
    await c.close();
  }
  check(new Set(Object.values(leads)).size === 5, `no two steps lead with the same picture (${Object.values(leads).join(', ')})`, leads);

  /* step 3 numbers */
  { const { c, p, errs } = await ctx(); await open(p, 'step/3', 'main[data-el=STEP] [data-pic="mini-charts"] li');
    const say = await p.evaluate(() => [document.querySelector('[data-el=ST-WORD]')?.textContent, document.querySelector('[data-el=ST-SAY]')?.textContent]);
    const nR = rows.filter((x) => x.st === 'Ready to buy tomorrow').length, more = LIST.length - EIGHT.length;
    const wantSay = `${EIGHT.length} to look at first tonight; ${more} more qualify; ${nR ? `${nR} ready to buy tomorrow` : 'none is ready to buy, as no kind of setup has made money'}.`;
    check(say[0] === (nR ? 'Ready' : LIST.length ? 'Watch' : 'None tonight') && say[1] === wantSay, `step 3 answer: "${say[0]}" ${wantSay}`, say);
    const sl = await p.evaluate(() => [...document.querySelectorAll('main[data-el=STEP] [data-pic="mini-charts"] li[data-sym]')].map((l) => [l.dataset.sym, l.dataset.status]));
    check(sl.length === EIGHT.length && sl.every((x, i) => x[0] === EIGHT[i].sym && x[1] === EIGHT[i].st), `step 3: tonight's eight in order with statuses recomputed: ${EIGHT.map((x) => x.sym).join(', ')}`, sl);
    check(await p.evaluate(() => /Sorted by how many of five things line up\. This ordering has not been tested\./.test(document.querySelector('main[data-el=STEP] [data-pic="mini-charts"] [data-pc=under]')?.textContent || '')), 'step 3: the ordering is stated as untested, in plain words', null);
    /* redraw of 20 Nov 2026: the eight lead the step as numbered small price charts; the dot map below carries the same numbers */
    { const g3 = await p.evaluate(() => { const main = document.querySelector('main[data-el=STEP]'); document.querySelectorAll('main[data-el=STEP] .st-why').forEach((d) => { d.open = true; });
        return { lead: main.querySelector('[data-pic]')?.dataset.pic, cols: getComputedStyle(main.querySelector('[data-pic="mini-charts"] .pc-short')).gridTemplateColumns.split(' ').length,
          cards: [...main.querySelectorAll('[data-pic="mini-charts"] li[data-sym]')].map((l) => ({ sym: l.dataset.sym, n: l.dataset.n, badge: l.querySelector('[data-el=ST-N]')?.textContent, pts: +(l.querySelector('svg')?.dataset.n || 0), last: l.querySelector('svg')?.dataset.last, chg: l.querySelector('svg')?.dataset.chg, chgText: l.querySelector('[data-el=ST-CHG]')?.textContent ?? null, d: l.querySelector('svg path')?.getAttribute('d') || '' })),
          labels: [...main.querySelectorAll('[data-pic="candidate-map"] [data-label]')].map((g) => ({ sym: g.dataset.label, n: g.dataset.n, t: g.querySelector('text').textContent, x: +g.querySelector('text').getAttribute('x'), y: +g.querySelector('text').getAttribute('y') })),
          dots: Object.fromEntries([...main.querySelectorAll('[data-pic="candidate-map"] g[data-sym]')].map((g) => [g.dataset.sym, [+g.querySelector('circle').getAttribute('cx'), +g.querySelector('circle').getAttribute('cy')]])) }; });
      check(g3.lead === 'mini-charts' && g3.cols === 4, 'step 3: the eight lead the step, four small charts to a row at 1600', [g3.lead, g3.cols]);
      check(g3.cards.length === EIGHT.length && g3.cards.every((c, i) => c.n === String(i + 1) && c.badge === String(i + 1)), 'step 3: cards numbered 1 to 8 in the order of the eight', g3.cards.map((c) => c.badge));
      const sgc = (v) => `${v > 0 && Math.round(Math.abs(v)) !== 0 ? '+' : v < 0 && Math.round(Math.abs(v)) !== 0 ? '−' : ''}${Math.abs(v).toFixed(0)}`;
      const bars = (sym) => { try { return JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'web', 'public', 'data', 'bars', `${sym}.json`), 'utf8')); } catch { return null; } };
      const chk = g3.cards.map((c) => { const bb = bars(c.sym); if (!bb || !bb.d || bb.d[bb.d.length - 1] !== c.last) return null; const cs = bb.c.slice(-c.pts), want = 100 * (cs[cs.length - 1] / cs[0] - 1); return Math.abs(want - Number(c.chg)) < 0.006 && c.chgText === `${sgc(want)}% in ${c.pts} sessions` && (c.d.match(/[ML]/g) || []).length === c.pts; });
      check(g3.cards.every((c) => c.chgText === `${sgc(Number(c.chg))}% in ${c.pts} sessions` && (c.d.match(/[ML]/g) || []).length === c.pts && c.pts >= 3), 'step 3: each small chart has one point per session and prints the change of its own first-to-last close', g3.cards.map((c) => [c.chg, c.chgText, c.pts]));
      check(chk.filter((x) => x !== null).length >= 1 && chk.every((x) => x !== false), `step 3: where the NSE daily bars file ends on the chart's own day, the change = those bars (${chk.filter((x) => x !== null).length} of ${chk.length} cards; the others are drawn from another price source and are not compared here)`, chk);
      check(g3.labels.length === g3.cards.length && g3.labels.every((l) => { const c = g3.cards.find((q) => q.sym === l.sym), dp = g3.dots[l.sym]; return c && l.n === c.n && l.t === c.n && dp && Math.hypot(l.x - dp[0], l.y - dp[1]) < 40; }), 'step 3: every dot of the eight carries its card\'s number, placed beside it', g3.labels);
      const lb = g3.labels.map((l) => [l.x - 1, l.y - 11, l.x + 10, l.y + 2]); const clash = lb.some((r, i) => lb.some((o, k) => k > i && r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]));
      check(!clash, 'step 3: no two numbers on the map sit on one another', lb); }
    const restE = [...QUAL, ...SCORED.filter((x) => !(x.marks[0] && x.count >= 3)).sort(ordE)].slice(8);
    if (more > 0) { await p.click('[data-el=ST-MORE]'); await p.waitForTimeout(300); const li = await p.evaluate(() => [...document.querySelectorAll('[data-el=ST-LIST] li')].map((l) => [l.dataset.sym, l.dataset.status, l.querySelector('[data-el=ST-DESC]').textContent, +l.querySelector('[data-el=ST-DESC]').dataset.dist]));
      check(li.length === restE.length && li.every((x, i) => x[0] === restE[i].sym && x[1] === restE[i].st), `step 3: "Show the other ${more}" lists the rest in the same order`, li.length);
      check(li.every((x) => x[2].split(/\s+/).length <= 5), 'step 3: each description is five words or fewer', li.filter((x) => x[2].split(/\s+/).length > 5).slice(0, 3));
      const bad = li.filter((x) => { const z = descZone(x[2]); return z && z !== zone(x[3]); });
      check(bad.length === 0, 'step 3: every row\'s words about its high agree with the map\'s distance measure (below / near / above)', bad.slice(0, 3)); }
    const one = await p.evaluate(() => { const m = {}; document.querySelectorAll('main[data-el=STEP] [data-status]').forEach((e) => { (m[e.dataset.sym] ??= []).push(e.dataset.status); }); return Object.values(m).every((a) => a.length === 1); }); 
    check(one, 'step 3: one status per stock, each stock listed once (the eight and the others together)', null);
    const kn = {}; LIST.forEach((x) => { kn[x.r.playbook.id] = (kn[x.r.playbook.id] || 0) + 1; }); const mk = Object.entries(kn).sort((a2, b2) => b2[1] - a2[1])[0][0];
    const dp3 = await p.evaluate(() => { document.querySelectorAll('main[data-el=STEP] .st-why').forEach((d) => { d.open = true; }); const f = document.querySelector('main[data-el=STEP] [data-pic="dot-pile"]'); return f ? [f.dataset.kind, f.dataset.state, f.dataset.which, +f.dataset.trades] : null; });
    const c3 = OS.playbooks[mk].states[P.board.market_state].seasoned;
    check(dp3 && dp3[0] === mk && dp3[1] === P.board.market_state && dp3[2] === 'seasoned' && dp3[3] === c3.trades, `step 3: "How have stocks like these done?" = the dot pile of the kind most listed names are in (${mk}, ${kn[mk]} of ${LIST.length}), tonight's market, without newly traded stocks`, dp3);
    const rg = await p.evaluate(() => [...document.querySelectorAll('main[data-el=STEP] [data-pic="progress-rings"] [data-id]')].map((r) => [r.dataset.id, +r.dataset.closed, +r.dataset.need]));
    const lead = ['NEARHIGH_95', 'MOTION_20', 'LEADER_95'].map((id) => lanes.find((l) => l.id === id)).filter(Boolean), rest = lanes.filter((l) => !['NEARHIGH_95', 'MOTION_20', 'LEADER_95'].includes(l.id));
    check(JSON.stringify(rg) === JSON.stringify([...lead.map((l) => [l.id, l.closed, l.need]), ['OTHER', rest.reduce((s, l) => s + l.closed, 0), rest.reduce((s, l) => s + l.need, 0)]]), 'step 3 rings: the three tests of tonight\'s kinds and the other tests together, closed of needed', rg);
    check(errs.length === 0, 'step 3: no page error', errs.slice(0, 2)); await c.close(); }

  /* step 4: plan, copy, no-plan branch */
  { const { c, p, errs } = await ctx(); await c.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: BASE });
    await open(p, 'step/4', '[data-el=ST-BOX] dl'); await p.waitForSelector('[data-pic="price-risk-aim"][data-closes]').catch(() => {});
    const f0 = EIGHT[0].r, pl = f0.plan, e = entryOf(pl), risk = pl.shares * (e - pl.stop);
    const bx = await p.evaluate(() => ({ sym: document.querySelector('[data-el=ST-BOX]').dataset.sym, dd: [...document.querySelectorAll('[data-el=ST-BOX] dl div')].map((d) => [d.dataset.k, d.querySelector('dd').textContent]), word: document.querySelector('[data-el=ST-WORD]').textContent }));
    const rp = (v) => `₹${v.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, rr = (v) => `₹${Math.round(v).toLocaleString('en-IN')}`;
    check(bx.sym === f0.sym && bx.word === EIGHT[0].st && bx.dd[0][1] === rp(e) && bx.dd[1][1] === rp(pl.stop) && bx.dd[2][1] === `${pl.shares} shares · ${rr(pl.risk_rs)}` && Math.abs(risk - pl.risk_rs) <= 1, `step 4 default = the first of tonight's eight, ${f0.sym}: buy ${rp(e)}, exit below ${rp(pl.stop)}, ${pl.shares} shares, ${rr(pl.risk_rs)} at risk (= shares x (entry - exit price) ${risk.toFixed(1)})`, bx);
    const pv = await pic(p, 'price-risk-aim', 'main[data-el=STEP]');
    check(near(+pv.entry, e) && near(+pv.stop, pl.stop) && near(+pv.target, pl.plus3r) && near(+pv.risk, pl.risk_rs), 'step 4 hero: the trade drawn at the plan\'s prices', pv);
    const note = await p.evaluate(() => document.querySelector('main[data-el=STEP] [data-pic="price-risk-aim"] [data-pc=note]')?.textContent || '');
    check(+pv.closes === 0 ? /No daily prices/.test(note) : new RegExp(`ends? ${ds(pv.last)}`).test(note), `step 4: the face says which date the candles (or the closing line) end (${pv.last || 'no prices'})`, note);
    /* 20 Nov (owner: "Who uses line graphs anymore?"): the plan is drawn on daily candles with volume and the 10-, 20- and 50-day averages. Every figure re-read from step_bars.json */
    { const SB = J('step_bars.json'), sr = SB.rows[f0.sym], cal = sr ? (sr.d || SB._meta.dates.slice(-sr.n)) : null;
      const cd = await p.evaluate(() => [...document.querySelectorAll('main[data-el=STEP] [data-pic="price-risk-aim"]')].map((f) => { const v = f.querySelector('svg'), H = v.viewBox.baseVal.height, cs = [...v.querySelectorAll('[data-pc=candle]')];
        return { n: cs.length, closes: +f.dataset.closes, candles: +f.dataset.candles, first: cs[0]?.dataset.d, last: cs[cs.length - 1]?.dataset.d, up: cs.filter((c2) => c2.dataset.up === '1').length, inside: cs.every((c2) => { const l = c2.querySelector('line'); return +l.getAttribute('y1') >= 0 && +l.getAttribute('y2') <= H && +l.getAttribute('y1') <= +l.getAttribute('y2'); }),
          vol: v.querySelectorAll('[data-pc=volume] rect').length, mas: [...v.querySelectorAll('[data-pc=averages] path')].map((q) => q.dataset.ma).join(','), line: !!v.querySelector('[data-pc=close-line]'), tips: [...v.querySelectorAll('rect[data-tip]')].map((r2) => r2.getAttribute('data-tip')).filter((t) => /open/.test(t)), stretch: f.dataset.stretch ?? null, stopmoves: f.dataset.stopmoves ?? null, voltimes: f.dataset.voltimes ?? null }; }));
      check(!!sr && SB._meta.session === P.market.session && cal[cal.length - 1] === P.market.session && near(sr.c[sr.c.length - 1], +f0.close), `step_bars.json holds ${f0.sym}: ${sr ? sr.c.length : 0} days to ${SB._meta.session}, last close = the engine's close`, sr ? [cal[cal.length - 1], sr.c[sr.c.length - 1], f0.close] : null);
      if (sr) { const N = sr.c.length, show = Math.min(110, N), ups = (k) => { let u = 0; for (let i = N - k; i < N; i++) if (sr.c[i] >= sr.o[i]) u++; return u; };
        check(cd.length === 2 && cd[0].n === show && cd[0].candles === show && cd[0].closes === show && cd[0].first === cal[N - show] && cd[0].last === cal[N - 1] && cd[0].up === ups(show) && cd[1].n === Math.min(10, N) && cd[1].up === ups(Math.min(10, N)) && cd.every((x) => x.inside && !x.line && x.vol === x.n),
          `step 4: ${show} daily candles (${ups(show)} up days) with ${show} volume bars, and a 10-candle close-up, drawn from step_bars.json; every wick inside its chart; no closing line`, cd.map((x) => [x.n, x.up, x.first, x.last, x.inside, x.line, x.vol]));
        check(cd[0].mas === '10,20,50', 'step 4: the 10-, 20- and 50-day averages are drawn over the candles', cd.map((x) => x.mas));
        const fmt = (v) => `₹${v.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, lastTip = cd[0].tips[cd[0].tips.length - 1] || '';
        check(lastTip.includes(`open ${fmt(sr.o[N - 1])}`) && lastTip.includes(`high ${fmt(sr.h[N - 1])}`) && lastTip.includes(`low ${fmt(sr.l[N - 1])}`) && lastTip.includes(`close ${fmt(sr.c[N - 1])}`) && lastTip.includes(sr.v[N - 1].toLocaleString('en-IN')), 'step 4: hovering the last candle gives the file\'s open, high, low, close and volume', lastTip);
        const mean = (a) => a.reduce((s2, x) => s2 + x, 0) / a.length, m20 = mean(sr.c.slice(-20)), nd = +f0.state.normal_day_pct, wantSt = (f0.close - m20) / m20 * 100 / nd, wantSm = (e - pl.stop) / e * 100 / nd, wantVt = sr.v[N - 1] / mean(sr.v.slice(-51, -1));
        check(near(+cd[0].stretch, wantSt, 0.011) && near(+cd[0].stopmoves, wantSm, 0.011) && near(+cd[0].voltimes, wantVt, 0.011), `step 4 trader's readings, recomputed here: close is ${wantSt.toFixed(1)} usual daily moves from its 20-day average; the exit is ${wantSm.toFixed(1)} usual daily moves under the buy price; today's volume ${wantVt.toFixed(1)} times its 50-day average`, [cd[0].stretch, cd[0].stopmoves, cd[0].voltimes]); } }
    const zm = await p.evaluate(() => [...document.querySelectorAll('main[data-el=STEP] [data-pic="price-risk-aim"]')].map((f) => [f.dataset.zoom, +f.dataset.closes]));
    check(zm.length === 2 && zm[0][0] === '0' && zm[1][0] === '1' && zm[1][1] === Math.min(10, zm[0][1]), 'step 4: a close-up of the last 10 sessions follows the full chart', zm);
    /* 20 Nov: the close-up must be closer. The risk box is drawn taller in it than in the full chart (it was not when the close-up kept 30 sessions) */
    const rb = await p.evaluate(() => [...document.querySelectorAll('main[data-el=STEP] [data-pic="price-risk-aim"] svg')].map((v) => { const r2 = v.querySelector('[data-pc=risk-box]'); return r2 ? +r2.getAttribute('height') : 0; }));
    check(rb.length === 2 && rb[1] >= rb[0] * 1.3, `step 4: the risk box is at least 1.3 times taller in the close-up (${rb.map((x) => Math.round(x)).join(' px, ')} px)`, rb);
    /* the account bar is on the face beside the plan, not inside a closed section; the odds pile is stacked and its count is the dots' own */
    const fa = await p.evaluate(() => { const ab = document.querySelector('main[data-el=STEP] .st-box-col [data-pic="account-bar"]'), pl2 = document.querySelector('main[data-el=STEP] [data-el=ST-PLAN2] [data-pic="dot-pile"] [data-pc=pile-stacked]'); return [!!ab && !ab.closest('details'), pl2 ? pl2.querySelectorAll('circle').length : 0, pl2 ? +pl2.querySelector('[data-full]').dataset.full : null, pl2 ? [...pl2.querySelectorAll('circle[data-tip]')].filter((c2) => { const m = c2.getAttribute('data-tip').match(/: (−?)₹([\d,]+)/); return m && m[1] && +m[2].replace(/,/g, '') >= 90; }).length * 2 : null]; });
    check(fa[0] && fa[1] === 50 && fa[2] === fa[3], `step 4: account bar on the face; the odds drawn as a pile of 50 dots; "lost the whole risk: ${fa[2]} in 100" = twice the dots at or under minus ₹90`, fa);
    const fn = await p.evaluate(() => { const f = document.querySelector('main[data-el=STEP] [data-pic="path-fan"]'); return f ? [!!f.querySelector('[data-pc=fan-gain]'), !!f.querySelector('[data-pc=fan-loss]')] : null; });
    check(!fn || (fn[0] && fn[1]), 'path fan: the half-of-trades band is drawn in two colours, split at the buy price', fn);
    const cell = OS.playbooks[f0.playbook.id]?.states?.[P.board.market_state]?.seasoned;
    if (cell?.dot_pile) { const dpc = await p.evaluate(() => { const f = document.querySelector('main[data-el=STEP] [data-pic="dot-pile"][data-compact]'); return f ? [f.querySelector('[data-pc=title]')?.textContent, +f.dataset.trades, f.closest('details')] : null; });
      const dpv = cell.dot_pile, wantS = `Plans like this lost ${Math.round(dpv.lost_pct)} of 100 times${dpv.mean_per_100 > dpv.median_per_100 ? '; a few large winners made up some of it' : ''}; average ${dpv.mean_per_100 < 0 ? '−' : ''}₹${Math.round(Math.abs(dpv.mean_per_100)).toLocaleString('en-IN')} per ₹100 risked`;
      check(dpc && dpc[0] === wantS && dpc[1] === cell.trades && dpc[2] === null, `step 4: the odds sit on the face under the plan: "${wantS}" (outcome_shapes.json, ${cell.trades} trades)`, dpc); }
    const stt = AX.rows[f0.sym]?.stop_trust; if (stt) { const hl = await p.evaluate(() => document.querySelector('[data-el=ST-HIT]')?.textContent || '');
      const wantH = `Exits this tight were hit within three days ${Math.round(stt.hit_within_3_pct)} of 100 times here (${stt.hits} of ${stt.entries}).`;
      check(hl === wantH, `step 4: "${wantH}" (stock_axes stop_trust)`, hl); }
    const reqs = []; p.on('request', (r) => reqs.push(r.url())); await p.click('[data-el=ST-COPY]'); await p.waitForTimeout(600);
    const clip = await p.evaluate(() => navigator.clipboard.readText()).catch(() => '');
    check(clip.includes(f0.sym) && clip.includes(rp(e)) && clip.includes(rp(pl.stop)) && /no order has been placed/i.test(clip) && reqs.length === 0, 'step 4: "Copy order" writes plain text (symbol, prices, "no order has been placed") and fires no request', [clip.slice(0, 120), reqs]);
    /* a stock with no plan: the box says so, nothing is drawn */
    const np = rows.find((x) => x.st === 'Nothing to do' && x.r.plan.status !== 'plan');
    if (np) { await open(p, `step/4/${np.sym}`, '[data-el=ST-BOX]'); const t = await p.evaluate(() => [document.querySelector('[data-el=ST-BOX] h2')?.textContent, document.querySelector('[data-el=ST-WORD]')?.textContent, document.querySelector('[data-pic="price-risk-aim"]')?.dataset.entry ?? null, !!document.querySelector('[data-el=ST-COPY]')]);
      check(t[0] === 'No plan tonight' && t[1] === 'Nothing to do' && t[2] === null && !t[3], `step 4 for ${np.sym} (exit price too wide): "No plan tonight", Nothing to do, no lines, no copy`, t); }
    check(await p.evaluate(() => [...document.querySelectorAll('[data-el=ST-SEE] a')].some((a) => /^#stock\//.test(a.getAttribute('href')))), 'step 4: "See everything" opens the stock workbench for that symbol', null);
    check(errs.length === 0, 'step 4: no page error', errs.slice(0, 2)); await c.close(); }

  /* 390 */
  { const { c, p, errs } = await ctx({ w: 390 });
    for (let n = 1; n <= 5; n++) { await open(p, `step/${n}`, `main[data-el=STEP][data-step="${n}"] [data-pic]`);
      const s = await p.evaluate(() => { const st = [...document.querySelectorAll('[data-step-bar=top] .st-step')].map((e) => e.getBoundingClientRect()); return { ov: document.documentElement.scrollWidth - innerWidth, tops: new Set(st.map((r) => Math.round(r.top))).size, right: Math.max(...st.map((r) => r.right)), cur: document.querySelector('[data-step-bar=top] .st-step.is-on span')?.getBoundingClientRect().width > 0 }; });
      check(s.ov <= 0 && s.tops === 1 && s.right <= 390 && s.cur, `step ${n} @390: no sideways scroll; the five steps in one row with the current label in full`, s); }
    check(errs.length === 0, 'steps @390: no page error', errs.slice(0, 2)); await c.close(); }

  await b.close();
  console.log(`\n${pass} of ${pass + fail} PASS`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });

/* the best kind of setup in tonight's market with a per-trade figure for that market (poly_read board.matrix; pooled rows use tonight_state) */
function M_kinds() {
  const st = P.board.market_state, out = [];
  for (const [id, v] of Object.entries(P.board.matrix)) { const c = v[st]; if (!c?.tested) continue; const pooled = /^pooled/.test(c.scope || '');
    if (!pooled) out.push({ id, per100: c.net_r_per_trade * 100, trades: c.trades }); else if (typeof c.tonight_state?.net_r_per_trade === 'number') out.push({ id, per100: c.tonight_state.net_r_per_trade * 100, trades: c.tonight_state.trades }); }
  const t = out.sort((a, b) => b.per100 - a.per100)[0]; return { ...t, name: P.playbooks[t.id].name };
}
