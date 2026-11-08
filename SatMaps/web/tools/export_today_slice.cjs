// Read-only exporter: legacy Today data -> web/public/data/today_slice.json (+ per-stock candles).
// Loads the legacy built artifact (views/staging/feature_ux_*.html) in headless Chromium, reads its
// DATA global and the results legacy JS already computes (discoveryModel, planFor, CANDLE_STORE).
// It writes ONLY under web/public/data. It never edits legacy files.
// Usage: node web/tools/export_today_slice.cjs [path-to-legacy-html relative to SatMaps root]
const PW = process.env.PLAYWRIGHT_PATH || 'C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright';
const { chromium } = require(PW);
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');
const { writeJsonAtomic } = require('./atomic_write.cjs');
const LEGACY_ROOT = process.env.SATMAPS_LEGACY_ROOT || 'C:/Users/satta/Downloads/koreanguy/SatMaps';
const ART = process.argv[2] || 'views/staging/feature_ux_20261010.html';
const OUT = path.join(__dirname, '..', 'public', 'data');
const CANDLE_DIR = path.join(OUT, 'candles');
const PORT = Number(process.env.EXPORT_PORT || 8769); // build_today.py passes a free port

const srv = http.createServer((q, s) => {
  const p = path.join(LEGACY_ROOT, decodeURIComponent(q.url.split('?')[0]));
  if (q.method !== 'GET') { s.writeHead(405); return s.end(); }
  fs.readFile(p, (e, b) => { if (e) { s.writeHead(404); return s.end(); }
    s.writeHead(200, { 'Content-Type': p.endsWith('.html') ? 'text/html' : p.endsWith('.js') ? 'text/javascript' : p.endsWith('.css') ? 'text/css' : 'application/octet-stream' }); s.end(b); });
}).listen(PORT);

(async () => {
  const artPath = path.join(LEGACY_ROOT, ART);
  const sha = crypto.createHash('sha256').update(fs.readFileSync(artPath)).digest('hex');
  const b = await chromium.launch();
  const pg = await (await b.newContext({ viewport: { width: 1280, height: 665 } })).newPage();
  await pg.goto(`http://localhost:${PORT}/${ART}`, { timeout: 240000, waitUntil: 'load' });
  await pg.waitForFunction(() => window.CANDLE_STORE && typeof discoveryModel === 'function', null, { timeout: 120000 });

  const res = await pg.evaluate(() => {
    const D = DATA;
    const num = (v) => (v === null || v === undefined || !Number.isFinite(Number(v))) ? null : Math.round(Number(v) * 100) / 100;
    const WIN = [['1D', 'c'], ['3D', 'c3'], ['5D', 'c5'], ['7D', 'c7'], ['14D', 'c14'], ['1M', 'c21'], ['3M', 'c63'], ['6M', 'c126']];
    // Standard median (mean of the two middle values) vs the legacy card's upper-middle value.
    const med = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
    const upperMid = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };

    const rowsBySym = {}; for (const r of D.rows) rowsBySym[r.s] = r;
    // Plans computed by legacy planFor() for every stock (opened-stock panel).
    const planOf = (r) => { try { const p = planFor(r); if (!p || !p.lv) return null; const lv = p.lv;
      return { family: lv.family, pattern: lv.pattern, entry: num(lv.entryPrice), pivot: num(lv.pivot), stop: num(lv.stop), target: num(lv.target),
        stopPct: num(lv.stopPct), distPct: num(lv.distPct), rr: num(lv.rr), entryState: lv.entryState, style: p.style || lv.entryStyle, styleNote: lv.styleNote,
        shares: lv.shares ?? null, riskRupees: num(lv.riskRupees), capital: lv.capital ?? null, riskPct: lv.riskPct ?? null, refuseReason: lv.refuseReason || null,
        flags: lv.flags || [], withheld: !!p.withheld, withheldReason: p.withheldReason || null,
        gate: p.gate ? { passed: !!p.gate.passed, reason: p.gate.reason || null, tier: p.gate.tier || null } : null };
    } catch (e) { return null; } };

    // Chip glyphs, same rules as legacy chip() (app.js ~4690-4801, A6.3): EP > IPO > E > setup square, max 2; thin-liquidity dot.
    const SD = D.sessionDates || []; const minAdtv = (typeof STATE !== 'undefined' && STATE && Number(STATE.minAdtv)) || null;
    const glyphsOf = (r) => { const out = [];
      const st = Array.isArray(r.setups) ? r.setups : [];
      const isEp = st.some((f) => { const x = String(f || '').toUpperCase(); return x === 'EP' || x.indexOf('EP_') === 0 || x === 'DAY1_EP' || x === 'DELAYED_EP'; });
      let e = null; const ev = r.epEvent && typeof r.epEvent === 'object' ? r.epEvent : null;
      if (ev && ev.filingSession) { const at = SD.indexOf(String(ev.filingSession)); const age = at >= 0 ? SD.length - 1 - at : null;
        if (age !== null && (age <= 10 || isEp)) e = { k: 'E', t: `Results filed ${ev.filingSession}` }; }
      let ipo = null; if (r.ipo && r.listed && SD.length && r.listed >= SD[0]) { const idx = SD.findIndex((d) => d >= r.listed); const age = idx >= 0 ? SD.length - idx : null;
        if (age !== null && age <= 60) ipo = { k: 'IPO', t: `New listing: listed ${r.listed} (${age} sessions ago)` }; }
      if (isEp) out.push({ k: e ? 'EP·E' : 'EP', t: 'Big news-driven gap up (episodic pivot)' + (e ? '; ' + e.t : '') });
      if (ipo) out.push(ipo); if (e && !isEp) out.push(e);
      if (!isEp && st.length) out.push({ k: '■', t: 'Setup present: ' + st.join(', ').toLowerCase().replace(/_/g, ' ') });
      return out.slice(0, 2); };
    const thinOf = (r) => (minAdtv && typeof r.adtvCr === 'number' && isFinite(r.adtvCr) && r.adtvCr < minAdtv) ? { adtvCr: num(r.adtvCr), floor: minAdtv } : null;
    // Identifier fields for the Lab + Identifiers glyph system (design/previews/newsprint_lab.html #s20, spec 6.3).
    // Raw facts only; the chip decides what to draw. Null = field absent -> no glyph (never inferred).
    const idOf = (r) => { const st = Array.isArray(r.setups) ? r.setups : [];
      const ep = st.some((f) => { const x = String(f || '').toUpperCase(); return x === 'EP' || x.indexOf('EP_') === 0 || x === 'DAY1_EP' || x === 'DELAYED_EP'; });
      const ev = r.epEvent && typeof r.epEvent === 'object' ? r.epEvent : null;
      const eSess = ev && typeof ev.sessionsSince === 'number' ? ev.sessionsSince : null;
      return { ep, epSetups: st.filter((f) => /^EP|_EP$/.test(String(f).toUpperCase())),
        epGapPct: ev ? num(ev.gapPct) : null, epRvol: ev ? num(ev.reactionRvol) : null,
        eSess, eDate: ev ? ev.filingSession || null : null, eQuality: ev ? ev.quality || null : null,
        ipo: !!r.ipo, ipoSess: typeof r.listedSessions === 'number' ? r.listedSessions : null,
        ipoOrigin: r.ipoOrigin || null, ipoIdentity: r.ipoIdentityState || null,
        otherSetup: !ep && st.length > 0 }; };
    const rows = D.rows.map((r) => ({ s: r.s, px: num(r.px), sub: r.sub, ind: r.ind, sector: r.sector,
      ret: Object.fromEntries(WIN.map(([k, f]) => [k, num(r[f])])), seq: (r.seq || []).map(num),
      rs63Pctile: num(r.rs63Pctile), rs20Pctile: num(r.rs20Pctile), adtvCr: num(r.adtvCr), rvol20: num(r.rvol20), distHi: num(r.distHi),
      hazards: r.hazards || [], setups: r.setups || [], ipo: !!r.ipo, stage: r.stage || null, above50: r.above50 ?? null, above200: r.above200 ?? null,
      caSuspect: !!r.caSuspect, lcPivot: num((r.lc && r.lc.pivot) || (r.lcPrior && r.lcPrior.pivot)), rmv: num(r.rmv), listed: r.listed || null, glyphs: glyphsOf(r), thin: thinOf(r), id: idOf(r), reactor: num(r.reactor), reactorSurge: !!r.reactorSurge, reactorDir: r.reactorDir || null, reactorStreak: r.reactorStreak ?? 0, reactorHist: (r.reactorHist || []).slice(-10),
      plan: planOf(r) }));

    // Group (theme = sub-industry, industry) aggregates with both median definitions.
    const grains = { theme: { meta: D.themes, key: 'sub' }, industry: { meta: D.industryThemes || [], key: 'ind' } };
    const groups = {};
    // Reactor Scale (unidesk activity.py via build_theme_matrix.py): per-row score; group = median of scored members.
    // Surge = score >= 5.0 (builder REACTOR_SURGE_THRESHOLD); direction ACCUM/DIST from close vs VWAP on that day.
    const S5 = (D.sessionDates || []).slice(-5);
    const reactorOf = (mem, t) => { const sc = mem.map((r) => r.reactor).filter((x) => x !== null && x !== undefined && Number.isFinite(Number(x))).map(Number);
      const surge = mem.filter((r) => r.reactorSurge);
      const recent = mem.filter((r) => Array.isArray(r.reactorHist) && r.reactorHist.some((h) => S5.includes(h[0])));
      return { reactor: num(med(sc)), reactorLegacy: num(t.reactor), reactorN: sc.length, reactorMax: sc.length ? num(Math.max(...sc)) : null,
        surgeN: surge.length, surgeAccum: surge.filter((r) => r.reactorDir === 'ACCUM').length, surgeDist: surge.filter((r) => r.reactorDir === 'DIST').length,
        surge5N: recent.length }; };
    for (const [g, { meta, key }] of Object.entries(grains)) {
      const byName = {}; for (const r of D.rows) { (byName[r[key]] = byName[r[key]] || []).push(r); }
      const metaBy = {}; for (const t of meta) metaBy[t.name] = t;
      const names = g === 'theme' ? D.themes.map((t) => t.name) : Object.keys(byName).filter((n) => n && n !== 'undefined');
      groups[g] = names.map((name) => { const mem = byName[name] || []; const t = metaBy[name] || {};
        const win = {}; for (const [k, f] of WIN) { const v = mem.map((r) => r[f]).filter((x) => x !== null && x !== undefined && Number.isFinite(Number(x))).map(Number);
          win[k] = { median: num(med(v)), legacyMedian: num(upperMid(v)), up: v.filter((x) => x > 0).length, n: v.length }; }
        return { name, sector: t.sector || (mem[0] && mem[0].sector) || null, ind: t.ind || (g === 'industry' ? name : (mem[0] && mem[0].ind)) || null,
          count: mem.length, state: t.state || null, turnoverCr: num(t.turnoverCr), volumeX: num(t.themeRvol), vsMarket1M: num(t.groupRs ?? t.medianRel20d),
          rel: { '1D': num(t.medianRel1d), '5D': num(t.medianRel5d), '1M': num(t.medianRel20d), '3M': num(t.medianRel63d) },
          legacyRank3M: t.rankRs63 ?? null, legacyRank1M: t.rankRs20 ?? null, concentration: t.concentration || null,
          win, members: mem.map((r) => r.s), ...reactorOf(mem, t) }; });
    }

    // Daily colour strip: median member daily return for each of the last 20 sessions (from legacy candles).
    const daily = {}; for (const r of D.rows) { const c = CANDLE_STORE.get(r.s) || []; const out = {};
      for (let i = Math.max(1, c.length - 20); i < c.length; i++) { const p = c[i - 1][3]; if (p > 0) out[c[i][5]] = 100 * (c[i][3] / p - 1); } daily[r.s] = out; }
    const last20 = (D.sessionDates || []).slice(-20);
    for (const g of Object.values(groups)) for (const grp of g) {
      grp.seq20 = last20.map((d) => { const v = grp.members.map((s) => daily[s] && daily[s][d]).filter((x) => x !== undefined && Number.isFinite(x)); return [d, num(med(v))]; }); }
    // Moves: legacy discoveryModel() output, as computed by legacy.
    const m = discoveryModel(); const topSet = new Set(m.top.map((x) => x.sym || x.name));
    const moves = m.all.map((x) => ({ kind: x.kind, lane: x.lane, sym: x.sym || null, theme: x.kind === 'stock' ? null : (x.name || x.theme || null),
      top: topSet.has(x.sym || x.name), c7: num(x.c7), c21: num(x.c21), c63: num(x.c63), c126: num(x.c126), rs63Pctile: num(x.rs63Pctile),
      stageTxt: x.wStageTxt || null, stageSessions: x.wStageSinceSess ?? null, planFamily: x.planFamily || null, distHi: num(x.distHi),
      hazards: x.hazards || [], adtvCr: num(x.adtvCr), liquid: x.liquid ?? null, near: !!(m.laneB_near && m.laneB_near.includes(x)) }));

    // Plans tonight: legacy fzZone names + planFor().
    const fz = D.fzZone || {};
    const plans = (fz.names || []).map((s) => ({ sym: s, plan: planOf(rowsBySym[s]), last20: (CANDLE_STORE.get(s) || []).slice(-20) }));

    const bs = D.breadth.series || {}; const tail = (a, n) => (a || []).slice(-n);
    const R = D.regime;
    const statRow = { regime: R.regime, substate: R.substate, sessionsSinceFlip: R.sessionsSinceFlip, flipSession: R.flipSession,
      breadthEnergy: num((D.breadth.xp && (D.breadth.xp.value ?? D.breadth.xp.xp)) ?? tail(bs.xp, 1)[0]),
      breadthEnergyRaw: D.breadth.xp ?? null,
      advances: R.advCount, declines: R.decCount, netBreadth: R.netBreadth, above50: R.breadthAbove50dma, above20: R.breadthAbove20dma, above200: R.breadthAbove200dma,
      above50Spark: tail(bs.above50dma, 30).map(num), medianReturn: R.medianReturn,
      openRisk: D.journal && D.journal.open ? D.journal.open.length : 0, surveillance: D.intel && D.intel.surveillance ? (Array.isArray(D.intel.surveillance) ? D.intel.surveillance.length : Object.keys(D.intel.surveillance).length) : null };

    const counts = { themes: D.themes.length, stocks: D.rows.length, moves: m.all.length, plans: (fz.names || []).length, healthDays: (D.mbiDays || []).length,
      industries: (D.industryThemes || []).length };
    return { session: D.session, source: D.source, statRow, regime: R, mbiDays: D.mbiDays, callScore: D.callScore ? D.callScore.line : null,
      positions: (D.journal && D.journal.open) || [], fzHeader: fz.header || null, fzMore: fz.more ?? null,
      groups, rows, moves, plans, legacyCounts: counts,
      candleSyms: D.rows.map((r) => r.s) };
  });

  // Per-stock candles, loaded only when a stock is opened.
  fs.mkdirSync(CANDLE_DIR, { recursive: true });
  let nC = 0;
  for (let i = 0; i < res.candleSyms.length; i += 300) {
    const chunk = res.candleSyms.slice(i, i + 300);
    const got = await pg.evaluate((syms) => syms.map((s) => [s, (CANDLE_STORE.get(s) || []).slice(-126)]), chunk);
    for (const [s, c] of got) { writeJsonAtomic(path.join(CANDLE_DIR, encodeURIComponent(s) + '.json'), c); nC++; }
  }
  delete res.candleSyms;
  res.attribution = { exporter: 'web/tools/export_today_slice.cjs', artifact: ART, artifactSha256: sha, exportedAt: new Date().toISOString(), candleFiles: nC,
    medianNote: 'win.median = standard median (mean of the two middle values). win.legacyMedian = value the legacy card showed (upper-middle for even counts).' };
  fs.mkdirSync(OUT, { recursive: true });
  writeJsonAtomic(path.join(OUT, 'today_slice.json'), res);
  await b.close(); srv.close();
  console.log('wrote today_slice.json', (fs.statSync(path.join(OUT, 'today_slice.json')).size / 1e6).toFixed(2), 'MB; candle files', nC);
  require('./check_today_slice.cjs');
})().catch((e) => { console.error(e); process.exit(1); });
