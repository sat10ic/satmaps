// TONIGHT'S READ, clean look (15 Nov 2026): every value drawn on #read equals web/public/data/poly_read.json and the paper ledgers.
// Market block (state, breadth and its 40/60 thresholds, run, explosions today vs the last 60 sessions), all 30 board cells (tier,
// verdict word, own result / range / against-random marks and their drawn positions, routed counts in tonight's column, scope labels,
// pooled cells drawn once across the three states and saying "all markets pooled", untested cells hollow), tonight's column outlined,
// what to do tonight (nothing_to_do sentence, the names with their risk and the file's ceiling), the routed lists (one group per
// playbook, counts, default open state, every listed row's plan = the file's row, Copy order copies text only), the six empty ext
// slots shown once, no tier word stronger than the file's, the paper strip = the ledger files, above-the-fold elements at 1600x1000,
// the read band on the stock card, no horizontal overflow at 390, no page error, light and dark, and the first-screenful text budget.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 UX_OUT=<dir> node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_read_clean.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const DATA = path.resolve(__dirname, '..', '..', 'web', 'public', 'data');
const J = (f) => { try { return JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8')); } catch { return null; } };
const P = J('poly_read.json');
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 500))); };
const STATES = ['rising', 'choppy', 'falling'];
const CLS = (t, c) => (['money', 'beats', 'none', 'not_tested'].includes(c) ? c : t === 'EDGE' || t === 'MAKES MONEY' ? 'money' : t === 'LEAD' || t === 'BEATS RANDOM ONLY' ? 'beats' : t === 'NONE' || t === 'NOTHING' ? 'none' : 'not_tested');
const WORD = { money: 'Made money', beats: 'Beats random only', none: 'No advantage', not_tested: 'Not tested' };
const RANK = { not_tested: 0, none: 1, beats: 2, money: 3 };
const eq = (a, b) => (a === '' || a == null ? b == null : Math.abs(Number(a) - Number(b)) < 1e-9);
const first = (s) => { const m = /^(.*?[.!?])(\s|$)/.exec(s); return m ? m[1] : s; };
const dayShort = (iso) => new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });

(async () => {
  check(!!P && Array.isArray(P.rows), 'poly_read.json read', null);
  const b = await chromium.launch();
  const open = async (w, h = 1000, theme) => {
    const c = await b.newContext({ viewport: { width: w, height: h } }); if (theme) await c.addInitScript((t) => { try { localStorage.setItem('satmaps-theme', t); } catch {} }, theme);
    await c.grantPermissions(['clipboard-read', 'clipboard-write']).catch(() => {});
    const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
    await p.goto(BASE + '/?desk=clean#read', { waitUntil: 'load' });
    await p.waitForSelector('[data-el=RD-BOARD]', { timeout: 30000 }).catch(() => {});
    await p.waitForSelector('[data-el=RD-PAPER][data-lanes]', { timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(500);
    return { p, c, errs };
  };
  const { p, c, errs } = await open(1600);
  const B = P.board, M = P.market, now = B.market_state;

  // ---- above the fold at 1600x1000, in order
  const fold = await p.evaluate(() => ['RD-HEADLINE', 'RD-MARKET', 'RD-BOARD', 'RD-TODO'].map((k) => { const e = document.querySelector(`[data-el=${k}]`); if (!e) return [k, null]; const r = e.getBoundingClientRect(); return [k, Math.round(r.top), Math.round(r.bottom)]; }));
  check(fold.every((x) => x[1] != null && x[1] < 1000), 'above the fold at 1600x1000: headline, market block, board, what to do tonight all start on the first screen', fold);
  check(fold.find((x) => x[0] === 'RD-TODO')[1] < 1000 && (await p.evaluate(() => document.querySelector('[data-el=RD-TODO-SAY]').getBoundingClientRect().bottom)) < 1000, 'the "what to do tonight" sentence is fully above the fold', fold);
  check(fold[0][1] < fold[2][1] && fold[1][1] < fold[2][1], 'order: headline and market block above the board', fold);

  // ---- (i) headline + date
  const head = await p.evaluate(() => [document.querySelector('[data-el=RD-HEADLINE]')?.textContent.trim(), document.querySelector('[data-el=RD-DATE]')?.textContent, document.querySelector('[data-el=G-DATE]')?.textContent.trim()]);
  check(head[0] === first(P.headline), 'headline = the first sentence of poly_read.headline', head[0]);
  const longDay = new Date(`${M.session}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
  check(head[1].includes(longDay) && head[1].includes(P._meta.not_a_recommendation) && (await p.getAttribute('[data-el=RD-DATE]', 'data-liquid')) === String(M.liquid_stocks), 'date line: the data session and the not-a-recommendation sentence (liquid count in its hover)', head[1]);
  // 15 Nov 2026 (attr ...-087): the clean pill now names both dates from data_dates.json on every page; still bound to the engine's session
  { const DDt = J('data_dates.json');
    check(!!DDt && DDt.prices === M.session && head[2] === `prices ${dayShort(DDt.prices)} · nightly ${dayShort(DDt.nightly)}`, 'masthead date pill = "prices <day> · nightly <day>" from data_dates.json, and its prices day = the engine\'s data date', [head[2], DDt && DDt.prices, M.session]); }

  // ---- (ii) market block
  const mk = await p.evaluate(() => { const e = document.querySelector('[data-el=RD-MARKET]'), s = document.querySelector('.rd-scale'), mk = document.querySelector('[data-el=RD-BREADTH]'), sr = s.getBoundingClientRect(), mr = mk.getBoundingClientRect();
    const z = [...s.querySelectorAll('.rd-z')].map((x) => { const r = x.getBoundingClientRect(); return [x.className, Math.round(((r.left - sr.left) / sr.width) * 1000) / 10, Math.round(((r.right - sr.left) / sr.width) * 1000) / 10]; });
    return { ds: { ...e.dataset }, state: document.querySelector('[data-el=RD-STATE]').textContent, run: document.querySelector('[data-el=RD-RUN]').textContent, mark: ((mr.left + mr.width / 2 - sr.left) / sr.width) * 100, markText: mk.textContent, zones: z,
      runs: [...document.querySelectorAll('[data-el=RD-RUNS] i')].map((i) => [i.dataset.state, Number(i.dataset.sessions), i.classList.contains('is-now')]), expl: document.querySelector('[data-el=RD-EXPL]').textContent, explDot: (() => { const t = document.querySelector('.rd-expl-t'), d = t.querySelector('b'); const a = t.getBoundingClientRect(), r = d.getBoundingClientRect(); return ((r.left + r.width / 2 - a.left) / a.width) * 100; })() }; });
  check(mk.ds.state === M.state && mk.state.toLowerCase() === M.state, 'market state word = market.state', [mk.state, M.state]);
  check(eq(mk.ds.breadth, M.breadth_pct_above_50d_average) && Math.abs(mk.mark - M.breadth_pct_above_50d_average) < 0.6 && mk.markText.startsWith(M.breadth_pct_above_50d_average.toFixed(1) + '%'), 'breadth marker drawn at the file\'s breadth on the 0-100 scale, labelled with it', [mk.mark, mk.markText]);
  const lo = M.thresholds.falling_at_or_below_pct, hi = M.thresholds.rising_at_or_above_pct;
  check(eq(mk.ds.lo, lo) && eq(mk.ds.hi, hi) && Math.abs(mk.zones[0][2] - lo) < 0.6 && Math.abs(mk.zones[2][1] - hi) < 0.6 && new RegExp(`≤${lo} falling`).test(mk.zones.length && (await p.textContent('.rd-scale'))) && new RegExp(`≥${hi} rising`).test(await p.textContent('.rd-scale')), 'scale zones split at the file\'s thresholds (40 / 60), named on the face', mk.zones);
  check(eq(mk.ds.run, M.current_run.sessions) && mk.run.startsWith(`${M.current_run.sessions} sessions`), 'run length = market.current_run.sessions', mk.run);
  const wantRuns = [...M.previous_six_runs.map((r) => [r.state, r.sessions, false]), [M.current_run.state, M.current_run.sessions, true]];
  check(JSON.stringify(mk.runs) === JSON.stringify(wantRuns), 'run strip = previous six runs + the current one (outlined), oldest left', mk.runs);
  const E = M.explosions_today;
  check(mk.expl.includes(`${E.tonight} big up days today`) && mk.expl.includes(`${E.sessions_with_fewer} of the last ${E.sessions} sessions had fewer, ${E.sessions_with_more} more (typical ${E.median})`), 'explosions today against the last 60 sessions: count, fewer, more, typical = file', mk.expl);
  check(Math.abs(mk.explDot - ((E.tonight - E.min) / (E.max - E.min)) * 100) < 2, 'explosions dot drawn at tonight on the min-max range', mk.explDot);

  // ---- (iii) the board
  const bd = await p.evaluate(() => {
    const board = document.querySelector('[data-el=RD-BOARD]'), D = Number(board.dataset.dom);
    const cells = [...board.querySelectorAll('.rd-cell')].map((e) => { const t = e.querySelector('.rd-track'), pos = {};
      if (t) { const a = t.getBoundingClientRect(); for (const k of ['fill', 'whisk', 'ring']) { const r = t.querySelector('.rd-' + k).getBoundingClientRect(); pos[k] = [((r.left - a.left) / a.width), ((r.right - a.left) / a.width), ((r.left + r.width / 2 - a.left) / a.width)]; } }
      return { ds: { ...e.dataset }, cls: e.className, word: e.querySelector('[data-el=RD-CELL-WORD]')?.textContent, wordShown: (() => { const w = e.querySelector('[data-el=RD-CELL-WORD]'); return !!w && w.getBoundingClientRect().width > 2; })(), scope: e.querySelector('[data-el=RD-SCOPE]')?.textContent ?? null, count: e.querySelector('[data-el=RD-COUNT]')?.textContent ?? null, nIn: (() => { const n = e.querySelector('[data-el=RD-COUNT]'), h = document.querySelector('[data-el=RD-BOARD] .rd-bh.is-now'); if (!n || !h) return false; const a = n.getBoundingClientRect(), r = h.getBoundingClientRect(); return a.left >= r.left - 2 && a.right <= r.right + 2; })(), text: e.textContent + ' ' + (e.querySelector('.rd-untested')?.getAttribute('aria-label') ?? ''), pos,
        dashed: getComputedStyle(e).borderTopStyle, rect: (() => { const r = e.getBoundingClientRect(); return [r.left, r.right]; })() }; });
    const heads = [...board.querySelectorAll('.rd-bh[data-state]')].map((h) => { const r = h.getBoundingClientRect(); return [h.dataset.state, r.left, r.right, h.textContent]; });
    const nowEl = board.querySelector('[data-el=RD-NOW-COL]'), nr = nowEl ? nowEl.getBoundingClientRect() : null;
    const labels = [...board.querySelectorAll('.rd-pl')].map((l) => [l.dataset.playbook, l.querySelector('b').textContent]);
    return { D, now: board.dataset.now, cells, heads, nowCol: nr ? [nr.left, nr.right, nr.top, nr.bottom, getComputedStyle(nowEl).borderTopWidth] : null, labels, key: document.querySelector('[data-el=RD-KEY-WORDS]').textContent, bTop: board.querySelector('.rd-board').getBoundingClientRect().top, bBot: board.querySelector('.rd-board').getBoundingClientRect().bottom };
  });
  const ids = Object.keys(B.matrix);
  check(JSON.stringify(bd.labels) === JSON.stringify(ids.map((id) => [id, P.playbooks[id].name])), 'board rows = the ten playbooks, in the file\'s order, by plain name', bd.labels);
  check(bd.now === now && bd.heads.find((h) => h[0] === now)[3].includes('stocks tonight') && bd.heads.filter((h) => /tonight/.test(h[3])).length === 1, 'tonight\'s column = board.market_state, the only header saying "stocks tonight" (the counts under it are bare numbers)', [bd.now, now]);
  const hN = bd.heads.find((h) => h[0] === now);
  check(!!bd.nowCol && Math.abs(bd.nowCol[0] - hN[1]) < 6 && Math.abs(bd.nowCol[1] - hN[2]) < 6 && bd.nowCol[2] <= bd.bTop + 2 && bd.nowCol[3] >= bd.bBot - 2 && parseFloat(bd.nowCol[4]) >= 2, 'tonight\'s column outlined from the header to the last row', bd.nowCol);
  let nCells = 0; const bad = [];
  const D = bd.D, xp = (v) => (Math.max(-D, Math.min(D, v)) + D) / (2 * D);
  for (const id of ids) {
    const row = B.matrix[id], pooled = STATES.every((s) => /^pooled, all states/.test(row[s].scope));
    const drawn = bd.cells.filter((x) => x.ds.playbook === id);
    if (pooled) {
      // one record for every state: the three file cells must be the same record; drawn once across the three columns
      const same = STATES.every((s) => row[s].row === row.choppy.row && row[s].tier === row.choppy.tier && JSON.stringify(row[s].net_r_per_day ?? null) === JSON.stringify(row.choppy.net_r_per_day ?? null));
      const d = drawn[0], cN = row[now], cls = CLS(cN.tier, cN.tier_class);
      const L = bd.heads[0][1], R = bd.heads[2][2];
      const ok = same && drawn.length === 1 && d.ds.pooled === '1' && d.ds.states === STATES.join(',') && d.scope && d.scope.startsWith('all markets pooled') && cN.scope.startsWith(d.scope.replace(/^all markets pooled/, 'pooled, all states')) && d.word === WORD[cls] && d.wordShown && d.ds.tierClass === cls && (d.ds.tier || null) === (cN.tier || null)
        && eq(d.ds.count, cN.stocks_routed_tonight) && d.count === cN.stocks_routed_tonight.toLocaleString('en-IN') && d.nIn && d.rect[0] <= L + 6 && d.rect[1] >= R - 6
        && (cN.tested ? eq(d.ds.mean, cN.net_r_per_day.mean) && eq(d.ds.lo, cN.net_r_per_day.lo) && eq(d.ds.hi, cN.net_r_per_day.hi) && eq(d.ds.ex, cN.excess_over_random_per_day.mean) && eq(d.ds.trades, cN.trades) : d.dashed === 'dashed' && /no trade record/.test(d.text));
      if (!ok) bad.push([id, 'pooled', d && d.ds, d && d.word, d && d.scope]);
      if (ok && cN.tested) { const ps = d.pos; const okp = Math.abs(ps.ring[2] - xp(cN.excess_over_random_per_day.mean)) < 0.03 && Math.abs(ps.whisk[0] - xp(cN.net_r_per_day.lo)) < 0.03 && Math.abs(ps.whisk[1] - xp(cN.net_r_per_day.hi)) < 0.03 && Math.abs((cN.net_r_per_day.mean >= 0 ? ps.fill[1] : ps.fill[0]) - xp(cN.net_r_per_day.mean)) < 0.03; if (!okp) bad.push([id, 'pooled positions', ps]); }
      nCells += 3;
    } else {
      for (const s of STATES) {
        const cf = row[s], d = drawn.find((x) => x.ds.state === s), cls = CLS(cf.tier, cf.tier_class);
        if (!d) { bad.push([id, s, 'missing']); continue; }
        const ok = d.word === WORD[cls] && d.ds.tierClass === cls && (d.ds.tier || null) === (cf.tier || null) && d.ds.scope === cf.scope && !/^pooled/.test(cf.scope) && !d.ds.pooled
          && d.wordShown === (s === now) && (s === now ? eq(d.ds.count, cf.stocks_routed_tonight) && d.count === cf.stocks_routed_tonight.toLocaleString('en-IN') && /is-now/.test(d.cls) : d.count === null && d.ds.count === '')
          && (cf.tested ? eq(d.ds.mean, cf.net_r_per_day.mean) && eq(d.ds.lo, cf.net_r_per_day.lo) && eq(d.ds.hi, cf.net_r_per_day.hi) && eq(d.ds.ex, cf.excess_over_random_per_day.mean) && eq(d.ds.trades, cf.trades) : /no trade record/.test(d.text));
        if (!ok) bad.push([id, s, d.ds, d.word, d.count]);
        if (ok && cf.tested) { const ps = d.pos; const okp = Math.abs(ps.ring[2] - xp(cf.excess_over_random_per_day.mean)) < 0.03 && Math.abs(ps.whisk[0] - xp(cf.net_r_per_day.lo)) < 0.03 && Math.abs(ps.whisk[1] - xp(cf.net_r_per_day.hi)) < 0.03 && Math.abs((cf.net_r_per_day.mean >= 0 ? ps.fill[1] : ps.fill[0]) - xp(cf.net_r_per_day.mean)) < 0.03; if (!okp) bad.push([id, s, 'positions', ps]); }
        nCells++;
      }
    }
  }
  check(nCells === 30 && bad.length === 0, `board: all 30 cells (pooled rows drawn once) = file: tier, verdict word (on the face in tonight's column and pooled cells, read-aloud elsewhere), scope, own result, range, against random, trades, counts in tonight's column only, drawn positions`, bad.slice(0, 4));
  const allTiers = ids.flatMap((id) => STATES.map((s) => B.matrix[id][s])), hmax = Math.max(...allTiers.map((x) => RANK[CLS(x.tier, x.tier_class)]));
  check(bd.cells.every((x) => { const w = Object.entries(WORD).find(([, v]) => v === x.word); return w && RANK[w[0]] <= hmax; }), 'no board cell word stronger than the strongest tier in the file', null);
  const sumTonight = ids.reduce((a, id) => a + (B.matrix[id][now].stocks_routed_tonight || 0), 0);
  check(sumTonight === B.rows_counted && sumTonight === P.rows.length, `tonight's counts add up to the rows read (${sumTonight} = ${B.rows_counted})`, [sumTonight, B.rows_counted]);
  check(['Made money', 'Beats random only', 'No advantage', 'Not tested'].every((w) => bd.key.includes(w)), 'board legend carries the four verdict words', bd.key);
  // ---- the 16 Nov tier correction (poly_read.json board.correction, cells' correction/original): no "Made money" cell; the corrected cell marked
  const BC = B.correction;
  if (BC) {
    const kn = await p.evaluate(() => document.querySelector('[data-el=RD-KEY-MONEY-NOTE]')?.textContent ?? null);
    check(kn === `(${BC.legend_money})` && bd.key.includes(`Made money(${BC.legend_money})`), 'legend: the made-money swatch carries the file\'s correction note', kn);
    check(bd.cells.every((x) => x.word !== 'Made money' && x.ds.tierClass !== 'money'), 'board: no cell reads "Made money" after the correction', bd.cells.filter((x) => x.word === 'Made money').map((x) => x.ds.playbook));
    const corr = await p.evaluate(() => [...document.querySelectorAll('[data-el=RD-BOARD] [data-el=RD-CORR]')].map((e) => ({ pb: e.closest('.rd-cell').dataset.playbook, was: e.dataset.was, now: e.dataset.now, text: e.textContent, title: e.getAttribute('title') })));
    const want = ids.filter((id) => B.matrix[id][now].correction);
    check(corr.length === want.length && want.length >= 1 && corr.every((c) => { const k = B.matrix[c.pb][now].correction; return k && c.was === k.original_tier && c.now === k.corrected_tier && c.text === `corrected ${dayShort(k.date)}` && c.title.startsWith(k.note); }),
      `corrected cells (${want.join(', ')}) carry the dated mark with the file's note in the hover`, corr);
    const ct = await p.evaluate((ids) => ids.map((id) => document.querySelector(`[data-el=RD-BOARD] .rd-cell[data-playbook="${id}"][data-pooled="1"], [data-el=RD-BOARD] .rd-cell[data-playbook="${id}"].is-now`)?.getAttribute('title') ?? ''), want);
    check(want.every((id, i) => { const k = B.matrix[id][now], ca = k.correction.concentration_after; return /Before the correction, its five best stocks/.test(ct[i]) && /, before the correction:/.test(ct[i]) === !!k.tonight_state?.net_r_per_day && (!ca || ct[i].includes(`After the correction, its five best stocks (${ca.top5_stocks.join(', ')})`)); }),
      'corrected cell hover: before-correction concentration and tonight-state figures labelled as such; the corrected row\'s five best stocks after it', ct.map((x) => x.slice(0, 120)));
  }

  // ---- (iv) what to do tonight
  const td = await p.evaluate(() => ({ nothing: document.querySelector('[data-el=RD-TODO]').dataset.nothing, say: document.querySelector('[data-el=RD-TODO-SAY]')?.textContent.trim(), title: document.querySelector('[data-el=RD-TODO-SAY]')?.getAttribute('title'), full: document.querySelector('[data-el=RD-TODO-FULL] p')?.textContent.trim(),
    wide: [...document.querySelectorAll('[data-el=RD-WIDE] .rd-wide-r')].map((r) => ({ sym: r.dataset.sym, risk: Number(r.dataset.risk), ceil: Number(r.dataset.ceiling), text: r.textContent, w: [...r.querySelectorAll('.rd-wide-b i')].map((i) => i.getBoundingClientRect().width) })),
    cav: document.querySelector('[data-el=RD-TODO-CAVEAT]')?.textContent ?? null }));
  if (B.nothing_to_do && BC && BC.face) {
    const head = first(B.nothing_to_do_sentence).split(': ')[0];
    check(td.nothing === '1' && td.say === `${head}. ${BC.face}` && td.full === first(B.nothing_to_do_sentence) && td.title === `${first(B.nothing_to_do_sentence)} ${BC.note}`,
      'nothing to do (corrected): head + the file\'s one plain sentence (no playbook shown to make money; the nearest beats a random stock only; forward paper is the test); full sentence in the hover and under "In full"', [td.say, td.full]);
    check(/no playbook has been shown to make money/i.test(td.say) && /beats a random stock only/.test(td.say) && /forward-paper lanes are the test now/.test(td.say), 'the face sentence says all three things', td.say);
    const wr = P.rows.filter((r) => r.playbook.id === BC.playbook && r.plan.status !== 'plan');
    const wh = await p.evaluate(() => document.querySelector('[data-el=RD-WIDE-H]')?.textContent ?? null);
    const ok = td.wide.length === wr.length && wr.length === BC.routed_stop_too_wide && (wr.length === 0 || wh === BC.wide_note) && wr.every((r) => { const d = td.wide.find((x) => x.sym === r.sym); const ceil = Number((/ceiling of [^(]*\(([\d.]+)%\)/.exec(r.plan.reason) || [])[1]);
      return d && d.risk === r.plan.risk_pct && d.ceil === ceil && d.text.includes(`risk ${r.plan.risk_pct}%`) && d.text.includes(`limit ${ceil}%`) && Math.abs(d.w[0] / d.w[1] - r.plan.risk_pct / ceil) < 0.03; });
    check(ok, `the ${wr.length} names in ${BC.name} with stops over the limit stay as description: the file's note, risk % and the ceiling as two bars`, [wh, td.wide]);
    // the corrected record's own concentration, as far as the check stores it (concentration_after: five best stocks, result without them; no share)
    const CA = B.matrix[BC.playbook]?.[now]?.correction?.concentration_after;
    const sgn = (v) => `${v < 0 && Number(Math.abs(v).toFixed(2)) !== 0 ? '\u2212' : '+'}${Math.abs(v).toFixed(2)}`;
    const cavA = await p.evaluate(() => { const e = document.querySelector('[data-el=RD-TODO-CAVEAT]'); return e ? { after: e.dataset.after, wo5: e.dataset.wo5, share: e.dataset.share ?? null, title: e.getAttribute('title') } : null; });
    check(CA ? td.cav === `Still rests on five stocks: ${sgn(CA.net_r_per_trade_without_top5)} a trade without them.` && cavA.after === '1' && Number(cavA.wo5) === CA.net_r_per_trade_without_top5 && cavA.share === null && cavA.title.includes(CA.top5_stocks.join(', ')) && /stores no share of the gain/.test(cavA.title) && !/84\.1/.test(td.cav)
      : td.cav === null, CA ? `five-stock caveat = the CORRECTED record's (concentration_after: ${CA.top5_stocks.join(', ')}; without them ${CA.net_r_per_trade_without_top5} a trade), not the before-correction 84.1%` : 'no five-stock caveat: the file holds no corrected concentration', [td.cav, cavA]);
  } else if (B.nothing_to_do) {
    const nW = B.shown_to_make_money.routed_but_stop_too_wide, nM = ids.filter((id) => CLS(B.matrix[id][now].tier, B.matrix[id][now].tier_class) === 'money').length;
    const faceWant = `${first(B.nothing_to_do_sentence).split(': ')[0]}. The ${nW === 1 ? 'stock' : `${nW} stocks`} in ${nM === 1 ? 'the only record' : `the ${nM} records`} that made money need${nW === 1 ? 's' : ''} ${nW === 1 ? 'a stop' : 'stops'} wider than the study tested.`;
    check(td.nothing === '1' && (nW > 0 ? td.say === faceWant && td.full === first(B.nothing_to_do_sentence) && td.title === first(B.nothing_to_do_sentence) : td.say === first(B.nothing_to_do_sentence)), 'nothing to do: a short face sentence from the file\'s fields (count too wide, money records tonight); the file\'s full sentence verbatim in the hover and under "In full"', [td.say, td.full]);
    const money = P.rows.filter((r) => CLS(r.evidence.tier, r.evidence.tier_class) === 'money' && r.plan.status !== 'plan');
    const ok = td.wide.length === money.length && money.length === B.shown_to_make_money.routed_but_stop_too_wide && money.every((r) => { const d = td.wide.find((x) => x.sym === r.sym); const ceil = Number((/ceiling of [^(]*\(([\d.]+)%\)/.exec(r.plan.reason) || [])[1]);
      return d && d.risk === r.plan.risk_pct && d.ceil === ceil && d.text.includes(`risk ${r.plan.risk_pct}%`) && d.text.includes(`limit ${ceil}%`) && Math.abs(d.w[0] / d.w[1] - r.plan.risk_pct / ceil) < 0.03; });
    check(ok, `the ${money.length} names in the money-making playbook with stops over the limit: risk % and the file's ceiling as two bars`, td.wide);
    const conc = money[0] && B.matrix[money[0].playbook.id][now].concentration;
    if (conc) check(td.cav && td.cav.includes(`${(conc.top5_share_of_gross_r * 100).toFixed(1)}%`) && td.cav.includes(`${conc.net_r_per_trade_without_top5 < 0 ? '−' : '+'}${Math.abs(conc.net_r_per_trade_without_top5).toFixed(2)} per ₹1 risked`), 'caveat: the five-stock concentration of that record, from the file', td.cav);
  } else {
    check(td.nothing === '0', 'something to do: names listed', td);
  }

  // ---- routed lists
  const grp = await p.evaluate(() => [...document.querySelectorAll('[data-el=RD-GROUP]')].map((g) => ({ id: g.dataset.playbook, cls: g.dataset.tierClass, count: Number(g.dataset.count), rows: Number(g.dataset.rows), open: g.dataset.open, word: g.querySelector('.rd-g-h .rd-cell-w b').textContent, k: g.querySelector('.rd-g-k').textContent })));
  const gbad = grp.filter((g) => { const c = B.matrix[g.id][now], cls = CLS(c.tier, c.tier_class), n = P.rows.filter((r) => r.playbook.id === g.id).length;
    return g.cls !== cls || g.word !== WORD[cls] || g.count !== P.playbooks[g.id].routed_tonight || g.rows !== n || n !== P.playbooks[g.id].routed_tonight || g.open !== (RANK[cls] > RANK.none ? '1' : '0') || !g.k.startsWith(n.toLocaleString('en-IN')); });
  check(grp.length === 10 && JSON.stringify(grp.map((g) => g.id)) === JSON.stringify(ids) && gbad.length === 0, 'routed lists: one group per playbook, tier word, count = routed_tonight = rows; open by default only above "no advantage shown"', gbad.slice(0, 3));
  // open every group and show all rows, then compare every row with the file
  for (const g of grp) if (g.open === '0') await p.locator(`[data-el=RD-GROUP][data-playbook=${g.id}] .rd-g-h`).click();
  for (let i = 0; i < 20; i++) { const more = p.locator('[data-el=RD-MORE]', { hasText: 'Show all' }); if (!(await more.count())) break; await more.first().click(); }
  await p.waitForTimeout(300);
  const rows = await p.evaluate(() => [...document.querySelectorAll('[data-el=RD-LISTS] [data-el=RD-ROW]')].map((r) => ({ ...r.dataset, why: r.querySelector('[data-el=RD-WHY]').textContent, plan: r.querySelector('[data-el=RD-PLAN]').textContent, copy: r.querySelector('[data-el=RD-COPY]')?.dataset.order ?? null, risk: r.querySelector('.rd-row-r em').textContent })));
  const by = new Map(P.rows.map((r) => [r.sym, r])); const rbad = [];
  const fx = (v) => (typeof v === 'number' ? v.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : 'n/a');
  for (const d of rows) { const r = by.get(d.sym); if (!r) { rbad.push([d.sym, 'not in file']); continue; } const pl = r.plan, ok = pl.status === 'plan', ent = pl.entry_kind === 'NEXT_OPEN' ? pl.reference_entry : pl.trigger ?? pl.reference_entry;
    const good = d.playbook === r.playbook.id && d.status === pl.status && d.why === r.playbook.why && d.risk === `${pl.risk_pct}%` && eq(d.stop, pl.stop) && eq(d.entry, ent)
      && (ok ? eq(d.target, pl.plus3r) && eq(d.shares, pl.shares) && d.plan.includes(`${fx(ent)} · stop ${fx(pl.stop)} · 3× target ${fx(pl.plus3r)} · ${pl.shares} shares`) && d.copy && d.copy.includes(r.sym) && d.copy.includes(fx(pl.stop)) && d.copy.includes(`${pl.shares} shares`) && /not a recommendation/.test(d.copy)
        : d.copy === null && /^No plan/.test(d.plan));
    if (!good) rbad.push([d.sym, d]); }
  check(rows.length === P.rows.length && new Set(rows.map((r) => r.sym)).size === P.rows.length && rbad.length === 0, `every listed row (${rows.length} of ${P.rows.length}) = its file row: playbook, why, risk %, entry, stop, 3x target, shares; Copy order only with a plan`, rbad.slice(0, 3));
  // Copy order copies text and nothing else happens (no navigation, no request)
  { const reqs = []; p.on('request', (q) => { if (!/\/data\/|@vite|\.tsx?|\.css|node_modules/.test(q.url())) reqs.push(q.url()); });
    const h0 = await p.evaluate(() => location.href); const btn = p.locator('[data-el=RD-COPY]').first(); const want = await btn.getAttribute('data-order'); await btn.click(); await p.waitForTimeout(300);
    const clip = await p.evaluate(() => navigator.clipboard.readText().catch(() => null)); const h1 = await p.evaluate(() => location.href);
    check((clip === null || clip === want) && h0 === h1 && reqs.length === 0 && (await btn.textContent()) === 'Copied', 'Copy order copies the order text only (clipboard = the row\'s text; no navigation, no request)', [clip && clip.slice(0, 60), reqs]); }
  const ext = await p.evaluate(() => ({ n: document.querySelectorAll('[data-el=RD-EXT]').length, slots: document.querySelector('[data-el=RD-EXT]')?.dataset.slots, text: document.querySelector('[data-el=RD-EXT]')?.textContent, rowMentions: [...document.querySelectorAll('[data-el=RD-ROW]')].filter((r) => /awaiting an audited study/.test(r.textContent)).length }));
  const META = new Set(['reason', 'filled_descriptive', 'filled_note']), slots = [...new Set(P.rows.flatMap((r) => Object.keys(r.ext || {})))].filter((k) => !META.has(k));
  const emptyK = slots.filter((k) => P.rows.every((r) => r.ext[k] == null)), filledK = slots.filter((k) => !emptyK.includes(k));
  check(slots.length === 6 && (emptyK.length === 0 ? ext.n === 0 : ext.n === 1 && ext.slots === emptyK.join(',') && /awaiting an audited study/.test(ext.text)) && ext.rowMentions === 0 && (await p.evaluate(() => document.querySelector('[data-el=RD-EXT]')?.dataset.filled ?? '')) === filledK.join(',') && (!filledK.length || /descriptive, no verdict/.test(ext.text)), `the ext slots empty on every row (${emptyK.join(', ')}) are named once ("awaiting an audited study"), not per row; slots some rows fill (${filledK.join(', ')}) are named "descriptive, no verdict"`, ext);

  // ---- no tier word stronger than the file's, anywhere on the face
  const words = await p.evaluate(() => document.querySelector('main.rd').innerText);
  const shownN = (words.match(/Made money/g) || []).length, moneyCells = 1 /* pooled cell */ + 1 /* group */ + 1 /* legend */;
  const anyMoney = Object.values(B.matrix).some((r) => STATES.some((s) => CLS(r[s].tier, r[s].tier_class) === 'money'));
  check(anyMoney ? shownN === moneyCells : shownN === 1 && /Made money\s?\(none/.test(words), `"Made money" only where the file's tier is EDGE / MAKES MONEY (${shownN} on the face${anyMoney ? ': the cell, its group, the legend' : ': the legend only, no cell, no group'})`, shownN);
  check(!/\bshown to make money\b/.test(words.replace(/not shown to make money/g, '').replace(/[Nn]o playbook has been shown to make money/g, '').replace(/a record shown to make money \(all market states pooled\)/, '')), 'no "shown to make money" claim on the face (only negations)', (words.match(/.{40}shown to make money/g) || []).slice(0, 3));
  check(!/\d\s?R\b/.test(words.replace(/₹/g, '')), 'no bare "R" straight after a number on the face', (words.match(/.{12}\d\s?R\b.{4}/g) || []).slice(0, 3));
  // ---- text budget (owner ~180 words a face; audit 084 measured 304 -> 243): words in main.rd drawn on the first 1600x1000 screen
  // (text nodes whose box meets the viewport and that render: closed <details>, read-aloud-only and hidden text not counted)
  const BUDGET = 245;
  await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(200);
  const foldWords = await p.evaluate(() => { let k = 0; const w = document.createTreeWalker(document.querySelector('main.rd'), NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) { const t = n.textContent.trim(), el = n.parentElement; if (!t || !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true }) || el.closest('.rd-sr')) continue;
      const rg = document.createRange(); rg.selectNodeContents(n); const r = rg.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom <= 0 || r.top >= innerHeight) continue;
      k += t.split(/\s+/).filter((x) => /[\p{L}\p{N}]/u.test(x)).length; } return k; });
  check(foldWords <= BUDGET, `text budget: ${foldWords} words on the first screenful at 1600x1000 (cap ${BUDGET}; owner target ~180)`, foldWords);

  // ---- forward paper strip = the ledger files
  const paper = await p.evaluate(() => [...document.querySelectorAll('[data-el=RD-PAPER] .rd-pg')].map((g) => ({ file: g.dataset.file, missing: g.dataset.missing ?? null, lanes: [...g.querySelectorAll('.rd-lane')].map((l) => [l.dataset.lane, Number(l.dataset.closed), Number(l.dataset.need), l.querySelector('.rd-lane-v').textContent, (() => { const b = l.querySelector('.rd-lane-b'), i = b.querySelector('i'); return i.getBoundingClientRect().width / b.getBoundingClientRect().width; })()]), note: g.querySelector('.rd-pg-note')?.textContent ?? null })));
  const want = [];
  const pl = J('paper_ledger.json'), pa = J('paper_ledger_asym.json'), pw = J('paper_ledger_who.json'), pv = J('paper_ledger_wave.json');
  want.push(['paper_ledger.json', pl?.summary?.length ? pl.summary.map((s) => [`${s.engine}:${s.window}`, s.closed, s.read_at]) : null]);
  want.push(['paper_ledger_asym.json', pa?.summary?.length ? pa.summary.map((s) => [s.lane, s.closed_picked, 60]) : null]);
  want.push(['paper_ledger_who.json', pw?.summary?.length ? pw.summary.map((s) => [s.lane, s.read.closed, s.read.read_at]) : null]);
  want.push(['paper_ledger_wave.json', pv?.summary?.length ? pv.summary.map((s) => [s.lane, s.read.cohort_closed, s.read.read_at]) : null]);
  const pbad = want.filter(([f, w]) => { const g = paper.find((x) => x.file === f); if (!g) return true; if (!w) return g.missing !== '1';
    return JSON.stringify(g.lanes.map((l) => l.slice(0, 3))) !== JSON.stringify(w) || g.lanes.some((l) => l[3] !== `${l[1]} of ${l[2]}` || Math.abs(l[4] - (l[2] ? Math.min(1, l[1] / l[2]) : 0)) > 0.02); });
  check(paper.length === 4 && pbad.length === 0, `paper strip: every lane of the four ledgers, closed against the count its rule needs (${paper.reduce((a, g) => a + g.lanes.length, 0)} lanes)`, pbad.map((x) => x[0]));
  if (pw?._meta?.feeds) { const g = paper.find((x) => x.file === 'paper_ledger_who.json'); check(g && g.note && g.note.includes(dayShort(pw._meta.feeds['insider.jsonl'].latest_filed_date)) && g.note.includes(dayShort(pw._meta.feeds['shareholding.jsonl'].latest_published)) && /stale/i.test(g.note), 'who-is-buying lanes carry the stale-feed note with the feeds\' last dates', g && g.note); }
  check(errs.length === 0, '1600: no page error', errs.slice(0, 2));
  await c.close();

  // ---- the paper strip tolerates missing files (route the four files to 404)
  { const c2 = await b.newContext({ viewport: { width: 1600, height: 1000 } }); const p2 = await c2.newPage(); const e2 = []; p2.on('pageerror', (e) => e2.push(String(e)));
    await p2.route(/paper_ledger(_asym|_who|_wave)?\.json/, (r) => r.fulfill({ status: 404, body: '' }));
    await p2.goto(BASE + '/?desk=clean#read', { waitUntil: 'load' }); await p2.waitForSelector('[data-el=RD-PAPER][data-lanes]', { timeout: 30000 }).catch(() => {});
    const m2 = await p2.evaluate(() => [document.querySelector('[data-el=RD-PAPER]')?.dataset.lanes, document.querySelectorAll('[data-el=RD-PAPER] .rd-pg[data-missing="1"]').length, !!document.querySelector('[data-el=RD-BOARD]')]);
    check(m2[0] === '0' && m2[1] === 4 && m2[2] && e2.length === 0, 'paper ledgers missing: four plain "not built" lines, the rest of the page draws, no error', m2);
    await c2.close(); }

  // ---- 390: no horizontal overflow, everything still there; dark theme renders
  for (const [w, theme] of [[390, null], [1600, 'dark'], [390, 'dark']]) {
    const o = await open(w, 1000, theme);
    const m = await o.p.evaluate(() => ({ ov: document.documentElement.scrollWidth - window.innerWidth, who: [...document.querySelectorAll('main.rd *')].filter((e) => e.getBoundingClientRect().right > window.innerWidth + 1).slice(0, 4).map((e) => e.className),
      cells: document.querySelectorAll('[data-el=RD-BOARD] .rd-cell').length, theme: document.documentElement.dataset.theme, bg: getComputedStyle(document.querySelector('.dc-root')).backgroundColor }));
    check(m.ov <= 0 && m.who.length === 0, `${w}${theme ? ' ' + theme : ''}: no horizontal overflow`, m);
    check(m.cells === 22, `${w}${theme ? ' ' + theme : ''}: the board draws its 22 cells (4 pooled rows once + 6 x 3)`, m.cells);
    if (theme === 'dark') check(m.theme === 'dark' && m.bg !== 'rgb(255, 255, 255)', `${w} dark: the page uses the dark tokens`, [m.theme, m.bg]);
    check(o.errs.length === 0, `${w}${theme ? ' ' + theme : ''}: no page error`, o.errs.slice(0, 2));
    await o.c.close();
  }

  // ---- the read band on the stock card (clean), from a name on this page; classic card has none
  // (19 Nov 2026: on an evening with no name in the what-to-do card, the card is opened from the first name anywhere on the page; the band check is the same)
  { const o = await open(1600); const inTodo = await o.p.locator('[data-el=RD-TODO] .tn-sym').count(); await o.p.locator(inTodo ? '[data-el=RD-TODO] .tn-sym' : '[data-el=RD] .tn-sym, main .tn-sym').first().click().catch(() => {}); await o.p.waitForSelector('[role=dialog] [data-el=RD-BAND]', { timeout: 20000 }).catch(() => {});
    const bd2 = await o.p.evaluate(() => { const e = document.querySelector('[role=dialog] [data-el=RD-BAND]'); return e ? { ...e.dataset, word: e.querySelector('[data-el=RD-BAND-WORD]')?.textContent, why: e.querySelector('[data-el=RD-BAND-WHY]')?.textContent, plan: e.querySelector('[data-el=RD-BAND-PLAN]')?.textContent, top: e.getBoundingClientRect().top, dlgTop: e.closest('[role=dialog]').getBoundingClientRect().top } : null; });
    const r = bd2 && by.get(bd2.sym); const cls = r && CLS(r.evidence.tier, r.evidence.tier_class);
    check(!!r && bd2.playbook === r.playbook.id && bd2.market === r.state.market && bd2.word === WORD[cls] && bd2.why === r.playbook.why && eq(bd2.stop, r.plan.stop) && bd2.status === r.plan.status && bd2.top - bd2.dlgTop < 40, 'stock card (clean): read band at the top = the stock\'s row (playbook, market, verdict word, why, plan)', bd2);
    const bdD = await o.p.evaluate(() => { const d = document.querySelector('[role=dialog] [data-el=RD-BAND-DATE]'); return d ? [d.dataset.session, d.textContent] : null; });
    check(!!bdD && bdD[0] === M.session && bdD[1] === `read of ${dayShort(M.session)}`, 'stock card (clean): the read band names its own data date ("read of <day>")', bdD);
    check(o.errs.length === 0, 'stock card: no page error', o.errs.slice(0, 2)); await o.c.close(); }
  // ---- the stock workbench: the read band's date and the card body's date both on the face (audit 084)
  { const o = await open(1600); await o.p.goto(BASE + '/?desk=clean#stock/' + P.rows[0].sym, { waitUntil: 'load' }); await o.p.waitForSelector('[data-el=ST-DATES]', { timeout: 30000 }).catch(() => {});
    const E = J('edge.json'), S = J('today_slice.json'), cd = (E && E.session) || (S && S.session);
    const sd = await o.p.evaluate(() => { const e = document.querySelector('[data-el=ST-DATES]'); return e ? { ...e.dataset, text: e.textContent } : null; });
    const lg = (iso) => new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
    check(!!sd && sd.read === M.session && sd.card === cd && sd.text.includes(lg(M.session)) && sd.text.includes(lg(cd)) && (sd.older === '1') === (cd < M.session) && (cd < M.session ? /older than the read/.test(sd.text) : true), `stock workbench: both dates on the face (read ${M.session}, card ${cd})${cd < M.session ? ', the card marked older' : ''}`, sd);
    check(o.errs.length === 0, 'stock workbench: no page error', o.errs.slice(0, 2)); await o.c.close(); }
  { const c3 = await b.newContext({ viewport: { width: 1600, height: 1000 } }); const p3 = await c3.newPage();
    await p3.goto(BASE + '/?desk=classic#desk', { waitUntil: 'load' }); await p3.waitForTimeout(2500);
    check((await p3.locator('[data-el=RD-BAND]').count()) === 0 && (await p3.locator('.sm-masthead').count()) === 1, 'classic look: no read band, classic masthead', null); await c3.close(); }

  await b.close();
  console.log(`\n${pass} of ${pass + fail} PASS`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
