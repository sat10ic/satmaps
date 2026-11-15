// RADAR, clean look (12 Nov 2026): the native build (web/src/views/radar/RadarClean.tsx) must show the same datapoints as the classic face
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// (RadarScreen + ThemeTells + GroupConstellation + the four drawers, which verify_radar.cjs checks). This script renders both looks,
// compares them value by value (also after switching the lens, the session and the chosen group), then checks the clean page's own rules
// (every card present, no classic class or monospace outside the explain card, plain words, 12 px minimum, windows in words, repeated text
// marked, names are buttons, no horizontal overflow at 390 inside the page, no page error, a click on a name opens what the classic opens).
// FRESH COPY (16 Nov 2026, attr-satmaps-cloud-screens-wave3-20261116-099): the clean look reads web/public/data_fresh/cluster_radar.json
// when it exists and is newer (web/src/lib/freshData.ts); the classic look always reads the nightly file. So the clean-vs-classic
// comparisons below run on a clean page opened with data_fresh/ blocked by route interception (the loader then reads the nightly file,
// as the classic does); a final block opens the clean page as the loader serves it and checks the moved cards against the file it read,
// and the nightly-section cards against the blocked page (which equals classic). Changed: page C is opened with data_fresh blocked.
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_radar_clean.cjs   (writes nothing)
//
// INVENTORY of the classic face (#radar, 8 Nov 2026 payload: cluster_radar.json, theme_tells.json, today_slice.json, member_history.json)
// and where each item lives on the clean face:
//  top     honesty line (shared component, unchanged)                                                       -> same component above main
//          lens switch: 6 lenses (Sub-industry, Theme, Data-found, Industry, Micro, Illiquid) + hover tips      -> RC-LENS buttons (same labels, same titles)
//          status word "Watch only (being tested)" + hover (source status, watch-tool sentence)                -> RC-STATUS (+ title)
//          ?eng= setup filter pill                                                                             -> RC-ENG (only with ?eng=)
//  tells   lead sentence (rolling over / bought quietly / warming up early counts and names)                    -> card 2 title RC-TELLC h2; tiles RC-T-QUIET, RC-T-ROLL
//          sub line (trending n, also rolling over, fade-prone n, themes scored, built on date, radar date,
//          lens note for other lenses)                                                                         -> RC-TELL-SUB
//          exit-sign legend (4 signs + hovers)                                                                 -> RC-TELLS legend, sign dot titles, explain card
//          rows with a tell (2 shown, 5 after "show all", more behind "show N more"), sorted silent > early >
//          rolling > trending: name, n stocks, badges (word, glyph, hover), 4 exit-sign dots on/off, k/4,
//          why line (exit style + first label), row hover (k of 4 exit signs, labels)                        -> RC-TELL rows (all shown up to 5, the rest one click)
//          member drawer per row: exit style + why labels, up to 12 members (symbol button, role, stage,
//          exit style FAST/TIGHTEN/LET RUN/STANDARD + hover, spike-no-news veto), "+N more members"             -> RC-MEM (same, plus "show all")
//          symbol click opens the stock panel                                                                  -> same StockPanel
//  seismo  group constellation (industry groups of today_slice): per group 5-session compounded median move
//          (x) and 5-session mean share of members up (y), size = members, member dots, trails;
//          readout "N rising together, N falling together, N mixed, strongest riser (x, y)"; play / scrub over
//          16 sessions; hover card (state, n, sector, momentum, members rising, agree with group, spread,
//          vs market 1M, 1D/5D/1M median + up%, share-up sparkline 20 sessions, leader / laggard); click =
//          zoom: every member's 5-session return, list with RS; "missing" line; legend line               -> card 3 RC-TOGC: one row per group (data-x / data-y),
//                                                                                                          one dot per member, RC-READOUT, RC-PLAY slider,
//                                                                                                          name click = RC-GOPEN (all hover values + member list)
//  life    lifecycle board: title (starting/moving vs losing steam), sections by state (count), up to 4 rows
//          each, rank by unusual activity over 20 sessions, "#rank ▲/▼ places", Quiet collapsed              -> card 4 "By state now" (RC-STATES)
//  drawers heat strip (top 15 groups, share up per session, activity dots, peak, sort toggle, title)            -> card 4 "Day by day" (RC-DAYS)
//          rotation (RRG): "N sessions of group history; the rrg[] builder is not built yet"                   -> RC-RRG footnote (same session count); card 1 draws themes
//          treemap: title (most unusual, biggest by money) or "No groups to show"                              -> card 4 "By money today"
//          group detail: name, state, big buyers k/n, big sellers k/n, lead over market 1d..20d, leaders
//          (+ extended, hover hint)                                                                            -> card 5 RC-DETC
//  lenses  micro: 12 rows (name, n stocks, activity tick bar)  [classic page CRASHES on this payload: score null]
//          illiquid: 12 rows (name, "N movers not scored", top 3 symbols, warning hover)                      -> card 4 list tab RC-LIST
//  foot    "Older views (retired): LAB › Retired RADAR views"                                                  -> RC-OLDER in the explain card
// Added on the clean face from the same documents: theme rotation (theme_tells.json themes.*.rrg x / y / quadrant / heading) and each tell
// row's share of stocks up per session (today_slice.json groups.theme[].up20); header mood strip (decision_strip + mood_calendar, as TODAY).
const { chromium } = (() => { for (const m of [process.env.PLAYWRIGHT_PATH, 'playwright', '/opt/node22/lib/node_modules/playwright']) { if (!m) continue; try { return require(m); } catch {} } throw new Error('playwright not found: set PLAYWRIGHT_PATH'); })();
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const DATA = path.resolve(__dirname, '..', '..', 'web', 'public', 'data');
const Jf = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 700))); };
const J = (x) => JSON.stringify(x);
const sq = (s) => String(s || '').replace(/\s+/g, ' ').trim();
const plainLab = (l) => l.replace(/(\d+(?:\.\d+)?)\s*ADR\b/g, "$1 normal days' moves").replace(/\b(\d+)d\b/g, '$1 sessions');
const EXITW = { FAST: 'Take profits fast', TIGHTEN: 'Tighten the stop', 'LET RUN': 'Let it run', STANDARD: 'Standard exit ladder' };
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const comp = (a) => (a.some((v) => !isNum(v)) ? null : (a.reduce((p, v) => p * (1 + v / 100), 1) - 1) * 100);

(async () => {
  const b = await chromium.launch(); const errs = [], classicErrs = [];
  const open = async (look, w, noFresh = false) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => (look === 'clean' ? errs : classicErrs).push(look + ': ' + String(e)));
    if (noFresh) await p.route('**/data_fresh/**', (r) => r.fulfill({ status: 404, contentType: 'text/plain', body: 'not here' }));
    await p.goto(BASE + '/?desk=' + look + '#radar', { waitUntil: 'load' });
    if (look === 'clean') { await p.waitForSelector('[data-el=RC-TOG] .rc-trow[data-group]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=RC-TOG] .rc-trow[data-group]'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=RC-TELLS] .rc-tell', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=RC-TELLS] .rc-tell'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=RC-ROT] .rc-rdot', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=RC-ROT] .rc-rdot'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('.rd-root .rt-row:not(.rt-head)', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('.rd-root .rt-row:not(.rt-head)'), String(e).slice(0, 160))); await p.waitForSelector('.rd-root [data-el=RD-CONST] .cv-bub', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('.rd-root [data-el=RD-CONST] .cv-bub'), String(e).slice(0, 160))); }
    await p.waitForTimeout(1200); return p;
  };
  const A = await open('classic'), C = await open('clean', 1600, true); /* clean with data_fresh blocked: reads the nightly file, as the classic does */
  const txt = (p, sel) => p.locator(sel).first().innerText().then(sq).catch(() => '');
  const attr = (p, sel, a) => p.locator(sel).first().getAttribute(a).catch(() => null);
  const TT = Jf('theme_tells.json'), CR = Jf('cluster_radar.json'), SL = Jf('today_slice.json'), MH = Jf('member_history.json');
  check(await C.locator('[data-screen=radar-clean] main[data-el=RC]').count() === 1 && await A.locator('.rd-root').count() === 1 && await C.locator('.rd-root').count() === 0, 'each look renders its own component');

  // ---- top
  // 15 Nov 2026 (attr ...-087): the clean line names prices and nightly dates (data_dates.json); the rest equals classic, and the classic date = nightly
  { const DDh = Jf('data_dates.json'), Mh = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], dsh = (iso) => `${Number(iso.slice(8, 10))} ${Mh[Number(iso.slice(5, 7)) - 1]}`;
    const ha = sq(await A.locator('[data-el=G-HON]').first().innerText().catch(() => 'A')), hc = sq(await C.locator('[data-el=G-HON]').first().innerText().catch(() => 'C'));
    const cl = `Data as of prices ${dsh(DDh.prices)} · nightly ${dsh(DDh.nightly)}.`, ca = `Data as of ${dsh(DDh.nightly)} close.`;
    check(hc.includes(cl) && ha.includes(ca) && ha.replace(ca, '#') === hc.replace(cl, '#'), 'honesty line = classic (same component), with the dated clause "prices <d> · nightly <d>" from data_dates.json'); }
  check((await txt(A, '.rd-note')) === (await txt(C, '[data-el=RC-STATUS]')) && (await attr(A, '.rd-note', 'title')) === (await attr(C, '[data-el=RC-STATUS]', 'title')), 'status word and its hover = classic', [await txt(C, '[data-el=RC-STATUS]')]);
  const lensA = await A.$$eval('.rd-bar .sm-seg span', (e) => e.map((x) => [x.textContent, x.title])), lensC = await C.$$eval('[data-el=RC-LENS] button', (e) => e.map((x) => [x.textContent, x.title]));
  check(lensA.length === 6 && J(lensA) === J(lensC), 'six lenses, same labels and hover tips', [lensA, lensC]);

  // ---- theme tells (compared in the sub-industry and theme lenses)
  const tellsA = async () => {
    for (const re of [/^Show all theme tells/, /^Show \d+ more/]) { const bt = A.locator('.rt-card button.rt-more', { hasText: re }); if (await bt.count()) { await bt.first().click(); await A.waitForTimeout(250); } }
    return A.$$eval('.rt-card .rt-wrap', (ws) => ws.map((w) => { const r = w.querySelector('.rt-row'); const n = r.querySelector('.rt-name').cloneNode(true); n.querySelectorAll('i,em').forEach((x) => x.remove());
      return { name: n.textContent.trim(), n: r.querySelector('.rt-name em').textContent.trim(), badges: [...r.querySelectorAll('.rt-badges .rt-b')].map((x) => x.textContent.replace(/^[^A-Za-z]+/, '').trim()), onof: r.querySelector('.rt-heat b').textContent.trim(), why: r.querySelector('.rt-why').textContent.trim(), title: r.title }; }));
  };
  const tellsC = async () => { const more = C.locator('[data-el=RC-TELLS] > button.dc-ghost', { hasText: /^show \d+ more/ }); if (await more.count()) { await more.click(); await C.waitForTimeout(200); }
    return C.$$eval('[data-el=RC-TELLS] .rc-tell', (ws) => ws.map((w) => ({ name: w.querySelector('.rc-name').textContent.trim(), n: w.querySelector('.rc-tell-h em').textContent.trim(), badges: [...w.querySelectorAll('.rc-chip')].map((x) => x.textContent.replace(/^[^A-Za-z]+/, '').trim()), onof: w.querySelector('.rc-tell-b b').textContent.trim(), why: w.dataset.why, signs: w.dataset.signs, theme: w.dataset.theme, title: w.title }))); };
  const cmpTells = async (tag, lens) => {
    const leadA = await txt(A, '.rt-lead'), leadC = (await txt(C, '[data-el=RC-TELLC] h2')).replace(/^2 · /, '');
    check(leadA.length > 10 && leadA.toLowerCase() === leadC.toLowerCase(), `${tag}lead sentence = classic`, [leadA, leadC]);
    const subA = await txt(A, '.rt-sub'), subC = await txt(C, '[data-el=RC-TELL-SUB]');
    check(subA.length > 10 && subC.startsWith(subA), `${tag}tells sub line (trending, fade-prone, themes scored, built on, lens note) = classic`, [subA, subC]);
    const rA = await tellsA(), rC = await tellsC();
    const mapA = rA.map((r) => [r.name, r.n, r.badges, r.onof.replace('/', ' of '), r.why]), mapC = rC.map((r) => [r.name, r.n, r.badges, r.onof, r.why]);
    check(J(mapA) === J(mapC), `${tag}every theme row with a tell: same order, name, stocks, badges, k of 4, why (${rA.length})`, [mapA.slice(0, 2), mapC.slice(0, 2)]);
    check(rA.every((r, i) => rC[i] && r.title.split('. Click')[0].replace(/\(([^)]*)\)/, (m, x) => `(${x.split('; ').map(plainLab).join('; ')})`) + '.' === rC[i].title), `${tag}row hover (exit signs on, labels) = classic`, [rA[0] && rA[0].title, rC[0] && rC[0].title]);
    const bad = rC.filter((r) => { const t = TT.themes[r.theme]; const ep = t.exitPressure; return !t || t.lens !== lens || ['rrg', 'breadth', 'followThrough', 'leader'].map((k) => (ep[k].on ? 1 : 0)).join('') !== r.signs || `${ep.on} of ${ep.of}` !== r.onof; });
    check(bad.length === 0, `${tag}each of the four exit-sign dots = theme_tells.json`, bad.slice(0, 2));
    const ups = await C.$$eval('[data-el=RC-TELLS] .rc-tell', (ws) => ws.map((w) => [w.dataset.name, w.querySelector('[data-el=RC-TELL-STRIP]').dataset.cells]));
    const upBy = new Map((SL.groups.theme || []).map((g) => [g.name, (g.up20 || []).slice(-20).map((e) => (e[1] == null ? '' : e[1])).join(',')]));
    check(ups.every(([n, c]) => (upBy.get(n) || '') === c), `${tag}each row's stocks-up strip = today_slice up20 of that theme`, ups.filter(([n, c]) => (upBy.get(n) || '') !== c).slice(0, 2));
    return rC;
  };
  const rowsSub = await cmpTells('sub-industry lens: ', 'sub');
  const qiet = Object.values(TT.themes).filter((t) => t.lens === 'sub');
  check((await txt(C, '[data-el=RC-T-QUIET] .dc-tile-v')) === `${qiet.filter((t) => t.silentSurge.flag).length} of ${qiet.length}` && (await txt(C, '[data-el=RC-T-ROLL] .dc-tile-v')) === `${qiet.filter((t) => t.exitPressure.state === 'ROLLING_OVER').length} of ${qiet.length}`, 'tiles: bought quietly and rolling over = theme_tells.json counts', [await txt(C, '[data-el=RC-T-QUIET]'), await txt(C, '[data-el=RC-T-ROLL]')]);
  // members of the first row, and a symbol opens the same stock panel
  await A.locator('.rt-card .rt-wrap .rt-row').first().click(); await C.locator('[data-el=RC-TELLS] .rc-name').first().click(); await C.waitForTimeout(300);
  const memA = await A.$$eval('.rt-mem .rt-m', (e) => e.map((x) => [x.querySelector('.rt-sym').textContent, x.querySelector('.rt-role').textContent, x.querySelector('.rt-stage').textContent, x.querySelector('.rt-exit').textContent.replace(/^[^A-Z]+/, '').trim(), !!x.querySelector('.rt-veto')]));
  const memC = await C.$$eval('[data-el=RC-TELLS] .rc-mem .rc-m', (e) => e.map((x) => [x.querySelector('.rc-sym').textContent, x.children[1].textContent, x.children[2].textContent, x.querySelector('.rc-exit').textContent, !!x.querySelector('.rc-veto')]));
  check(memA.length > 0 && J(memA.map((m) => [m[0], m[1], m[2], EXITW[m[3]] || m[3], m[4]])) === J(memC.slice(0, memA.length)), `members of "${rowsSub[0].name}": symbol, role, stage, exit style, spike flag = classic (${memA.length})`, [memA.slice(0, 2), memC.slice(0, 2)]);
  const mhA = await txt(A, '.rt-memh'), mhC = await txt(C, '[data-el=RC-TELLS] .rc-memh');
  check(mhA.split(' · why')[0] === mhC.split(' · why')[0] && (mhA.includes(' · why') === mhC.includes(' · why')), 'member drawer: exit style line = classic', [mhA, mhC]);
  const moreA = await txt(A, '.rt-mem .cm-more'); check(!moreA || (await txt(C, '[data-el=RC-TELLS] .rc-mem > button')).includes(moreA.split(' ')[0]), 'member drawer: "+N more members" carried', [moreA]);
  const sym0 = memA[0][0];
  await A.locator('.rt-mem .rt-sym').first().click(); await C.locator('[data-el=RC-TELLS] .rc-mem .rc-sym').first().click(); await A.waitForTimeout(900); await C.waitForTimeout(900);
  const spA = (await txt(A, '.np-scrim')).slice(0, 100), spC = (await txt(C, '.np-scrim')).slice(0, 100);
  check(spA.length > 20 && spA === spC && spA.includes(sym0), `a symbol in the tells opens the same stock panel (${sym0})`, [spA.slice(0, 80), spC.slice(0, 80)]);
  await A.keyboard.press('Escape'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  check(await C.locator('.np-scrim').count() === 0, 'Escape closes the stock panel');

  // ---- rotation of themes (from theme_tells.json themes.*.rrg, as written)
  const dots = await C.$$eval('[data-el=RC-ROT] .rc-rdot', (e) => e.map((x) => [x.dataset.theme, +x.dataset.x, +x.dataset.y, x.dataset.quad, +x.dataset.n]));
  const want = Object.entries(TT.themes).filter(([, t]) => t.lens === 'sub' && t.rrg && isNum(t.rrg.x)).map(([id, t]) => [id, t.rrg.x, t.rrg.y, t.rrg.quadrant, t.n]);
  check(want.length > 10 && J(dots.sort()) === J(want.sort()), `rotation: one dot per theme, x / y / quadrant / stocks = theme_tells.json (${want.length})`, [dots.length, want.length]);
  const qc = {}; for (const d of want) qc[d[3]] = (qc[d[3]] || 0) + 1;
  const rotH = await txt(C, '[data-el=RC-ROTC] h2');
  check(rotH.includes(`${qc.LEADING || 0} sub-industry themes lead`) && rotH.includes(`${qc.IMPROVING || 0} are catching up`) && rotH.includes(`${qc.WEAKENING || 0} are slowing`) && rotH.includes(`${qc.LAGGING || 0} lag`), 'card 1 title = quadrant counts of the dots', [rotH, qc]);
  check((await txt(C, '[data-el=RC-T-LEAD] .dc-tile-v')) === `${qc.LEADING} of ${want.length}` && (await txt(C, '[data-el=RC-T-IMPR] .dc-tile-v')) === `${qc.IMPROVING} of ${want.length}`, 'tiles: leading and catching up = the dots');
  const lab0 = C.locator('[data-el=RC-ROT] .rc-rlab').first(); const labFor = await lab0.getAttribute('data-label-for'); await lab0.click(); await C.waitForTimeout(300);
  check((await C.locator('[data-el=RC-TPANEL] .rc-m').count()) === Math.min(12, TT.themes[labFor].members.length), 'a theme name in the rotation opens its stocks (same member list as the tells drawer)', labFor);
  const rrgA = await A.evaluate(async () => { const d = document.querySelector('.rd-rrg-drawer'); d.open = true; await new Promise((r) => setTimeout(r, 300)); const t = d.innerText; d.open = false; return t; });
  const sessA = (/(\d+) sessions of group history/.exec(rrgA) || [])[1];
  check(sessA && sessA === await attr(C, '[data-el=RC-RRG]', 'data-sessions') && (await txt(C, '[data-el=RC-RRG]')).includes(`${sessA} sessions of group history`), 'group rotation drawer message (sessions of history, builder not built) = classic', [rrgA.slice(-120), await txt(C, '[data-el=RC-RRG]')]);

  // ---- groups moving together (constellation)
  const readA = async () => { const t = await txt(A, '.cv-reading'); const m = /: (\d+) groups rising together, (\d+) falling together, (\d+) mixed\.(?: Strongest riser: (.+) \(([+-]?[\d.]+|missing)% with (\d+|missing)% of members up\))?/.exec(t); return m ? m.slice(1, 7).map((x) => x || '') : [t]; };
  const readC = async () => C.$eval('[data-el=RC-READOUT]', (x) => [x.dataset.rt, x.dataset.ft, x.dataset.mix, x.dataset.best, x.dataset.bx, x.dataset.by]);
  const r0A = await readA(), r0C = await readC();
  check(r0A.length === 6 && J(r0A) === J(r0C), 'readout: rising together, falling together, mixed, strongest riser and its numbers = classic', [r0A, r0C]);
  check((await txt(C, '[data-el=RC-TOGC] h2')).includes(`${r0A[0]} of `) && (await txt(C, '[data-el=RC-TOGC] h2')).includes(r0A[3]) && (await txt(C, '[data-el=RC-T-TOGETHER] .dc-tile-v')).startsWith(r0A[0] + ' of'), 'card 3 title and tile carry the readout');
  // every group's x / y from the payload (verifier's own computation: 5-session compounded median move, 5-session mean share up)
  const ind = (SL.groups.industry || []).filter((g) => Array.isArray(g.seq20) && g.seq20.length && Array.isArray(g.up20) && g.up20.length);
  await C.locator('[data-el=RC-TOG] > button.dc-ghost', { hasText: /^show all/ }).click(); await C.waitForTimeout(300);
  const rowsC = await C.$$eval('[data-el=RC-TOG] .rc-trow[data-group]', (e) => e.map((x) => [x.dataset.group, x.dataset.x, x.dataset.y, +x.dataset.n]));
  const T = ind[0].seq20.length, xy = (g, e) => { const x = comp(g.seq20.slice(e - 4, e + 1).map((d) => d[1])); const u = g.up20.slice(e - 4, e + 1).map((d) => d[1]); return [x == null ? '' : x.toFixed(4), u.every(isNum) ? (u.reduce((a, c) => a + c, 0) / 5).toFixed(4) : '', g.count]; };
  const badXY = rowsC.filter(([n, x, y, c]) => { const g = ind.find((q) => q.name === n); return !g || J(xy(g, T - 1)) !== J([x, y, c]); });
  check(rowsC.length === ind.length && badXY.length === 0, `every industry group (${ind.length}): 5-session move and share of stocks up = today_slice.json`, [rowsC.length, ind.length, badXY.slice(0, 2)]);
  // member dots = member_history compounded over the same 5 sessions
  const off = (() => { const i = ind[0].seq20.map((d) => d[0]).indexOf(MH.dates[0]); return i >= 0 ? i : Math.max(0, T - MH.dates.length); })();
  const dotsC = await C.$$eval('[data-el=RC-TOG] .rc-trow[data-group]', (e) => e.map((x) => [x.dataset.group, +x.dataset.dots]));
  const mcount = (g, e) => g.members.filter((s) => { const h = MH.members[s]; if (!h || !h.d1 || h.d1.length < 5) return false; const f = e - 4 - off, t = e - off; if (f < 0 || t >= h.d1.length) return false; return comp(h.d1.slice(f, t + 1).map((v) => (isNum(v) ? v : null))) != null; }).length;
  const badDots = dotsC.filter(([n, k]) => mcount(ind.find((q) => q.name === n), T - 1) !== k);
  check(badDots.length === 0 && dotsC.some(([, k]) => k > 0), 'one dot per member stock with a 5-session return (member_history.json)', badDots.slice(0, 3));
  // hover card values and zoom list for the strongest riser = classic
  const g0 = r0A[3];
  await A.locator(`[data-el=RD-CONST] g.cv-bub[data-name="${g0}"]`).dispatchEvent('mouseover'); await A.waitForTimeout(500);
  const hcA = await A.$$eval('.cv-card dl dd', (e) => e.map((x) => x.textContent.trim()));
  await C.locator(`[data-el=RC-TOG] .rc-trow[data-group="${g0}"] .rc-gname`).click(); await C.waitForTimeout(300);
  const hcC = await C.$$eval('[data-el=RC-GOPEN] dd', (e) => e.map((x) => x.textContent.trim()));
  check(hcA.length === 8 && J(hcA) === J(hcC), `"${g0}": momentum, stocks up, moving with group, spread, vs market 1M, 1D / 5D / 1M = the classic hover card`, [hcA, hcC]);
  await A.locator(`[data-el=RD-CONST] g.cv-bub[data-name="${g0}"]`).dispatchEvent('mouseout');
  await A.locator(`[data-el=RD-CONST] g.cv-bub[data-name="${g0}"]`).dispatchEvent('click'); await A.waitForTimeout(500);
  const zA = await A.$$eval('.cv-list .cv-row', (e) => e.map((x) => [x.querySelector('.cv-n').textContent, x.lastElementChild.textContent.trim()]));
  const zC = await C.$$eval('[data-el=RC-GLIST] .rc-gs', (e) => e.map((x) => [x.dataset.symBtn, x.querySelector('i').textContent.trim()]));
  check(zA.length > 0 && J(zA) === J(zC), `"${g0}": every stock and its 5-session move, strongest first = the classic zoom list (${zA.length})`, [zA.slice(0, 3), zC.slice(0, 3)]);
  await A.keyboard.press('Escape'); await A.waitForTimeout(300);
  await C.locator('[data-el=RC-GLIST] .rc-gs').first().click(); await C.waitForTimeout(900);
  check((await txt(C, '.np-scrim')).includes(zC[0][0]), 'a stock in the group list opens its stock panel'); await C.keyboard.press('Escape'); await C.waitForTimeout(200);
  // same at the first session of the scrubber
  await A.locator('[data-el=RD-CONST] input[type=range]').fill('0'); await C.locator('[data-el=RC-PLAY] input[type=range]').fill('0'); await A.waitForTimeout(400); await C.waitForTimeout(400);
  const r1A = await readA(), r1C = await readC();
  check(r1A.length === 6 && J(r1A) === J(r1C) && (await txt(A, '.cv-date')).startsWith((await txt(C, '.rc-pdate b'))), 'readout after moving to the first session = classic', [r1A, r1C]);
  const rowsC1 = await C.$$eval('[data-el=RC-TOG] .rc-trow[data-group]', (e) => e.map((x) => [x.dataset.group, x.dataset.x, x.dataset.y, +x.dataset.n]));
  const e1 = 4; check(rowsC1.every(([n, x, y, c]) => J(xy(ind.find((q) => q.name === n), e1)) === J([x, y, c])), 'every group at the first session = today_slice.json');
  await C.locator('[data-el=RC-PLAY] input[type=range]').fill(String(T - 5)); await A.locator('[data-el=RD-CONST] input[type=range]').fill(String(T - 5)); await C.waitForTimeout(300);
  const missA = await txt(A, '[data-el=RD-CONST] .cv-miss'), vsA = (/vs-market 1M missing for (\d+) groups/.exec(missA) || [])[1] || '0', memA2 = (/member history: (\d+) of/.exec(missA) || [])[1];
  check(vsA === ((await attr(C, '[data-el=RC-TOG-MISSING]', 'data-vs-missing')) || '0') && (!memA2 || memA2 === await attr(C, '[data-el=RC-TOG-MISSING]', 'data-member-sessions')), '"missing" line (groups without 1-month vs market, member history sessions) = classic', [missA, await txt(C, '[data-el=RC-TOG-MISSING]')]);

  // ---- lens groups: sub-industry lens (empty in this payload) then Illiquid and Micro
  const lifeTitleA = async () => { const t = await txt(A, '.rd-life [class*=lf-card] h3, .rd-life .lf-title'); return t || (await A.$eval('.rd-life', (x) => x.innerText.split('\n').map((s) => s.trim()).filter(Boolean)[1] || '')); };
  const nums = (s) => (s.match(/\d+/g) || []).map(Number);
  const cmpLife = async (tag) => {
    const tA = await lifeTitleA(), tC = (await txt(C, '[data-el=RC-ACTC] h2')).replace(/^4 · /, '');
    check(/losing steam/.test(tA) && J(nums(tA)) === J(nums(tC)), `${tag}lifecycle title (starting or moving together, losing steam) = classic`, [tA, tC]);
    const secA = await A.$$eval('.rd-life .rd-sec', (e) => e.map((x) => [x.querySelector('.rd-sec-head b').textContent, Number(x.querySelector('.rd-sec-head span').textContent.match(/\d+/)[0])]));
    const secC = await C.$$eval('[data-el=RC-STATES] .rc-sec', (e) => e.map((x) => [x.querySelector('.rc-st').textContent, +x.dataset.count]));
    check(J(secA) === J(secC), `${tag}state sections and their counts = classic`, [secA, secC]);
    const rowA = await A.$$eval('.rd-life .rd-sec:not(.rd-quiet) .viz-hs-row', (e) => e.map((x) => [x.querySelector('.viz-hs-name').textContent, x.querySelector('.viz-hs-end').textContent.trim()]));
    const rowC = await C.$$eval('[data-el=RC-STATES] .rc-srow', (e) => e.map((x) => { const d = +x.dataset.delta; return [x.querySelector('.rc-gname').textContent, `#${x.dataset.rank || '–'} ${d > 0 ? '▲' + d : d < 0 ? '▼' + -d : ''}`.trim()]; }));
    check(J(rowA) === J(rowC), `${tag}rows: name, rank now and places climbed or fell over 20 sessions = classic (${rowA.length})`, [rowA.slice(0, 3), rowC.slice(0, 3)]);
  };
  await cmpLife('sub-industry lens: ');
  const drawerText = async (cls) => A.evaluate(async (c) => { const d = document.querySelector(c); if (!d) return null; d.open = true; await new Promise((r) => setTimeout(r, 400)); const t = d.innerText; d.open = false; return t; }, cls);
  const tab = async (name) => { await C.locator('[data-el=RC-ACTC] .dc-seg button', { hasText: name }).click(); await C.waitForTimeout(300); return (await txt(C, '[data-el=RC-ACTC] h2')).replace(/^4 · /, ''); };
  const heatA = await drawerText('.rd-heat-drawer'), daysC = await tab('Day by day');
  check(heatA && sq(heatA).includes(daysC), 'day-by-day title = classic heat-strip drawer', [sq(heatA).slice(0, 120), daysC]);
  const tmA = await drawerText('.rd-tmc-drawer'), moneyC = await tab('By money today');
  check(tmA && (/No groups to show/.test(tmA) ? /^No groups to show/.test(moneyC) : sq(tmA).includes(moneyC)), 'by-money title = classic treemap drawer', [sq(tmA).slice(0, 120), moneyC]);
  const detA = await drawerText('.rd-detail-drawer');
  check(/No groups in this lens/.test(detA) === /No groups in this lens/.test(await txt(C, '[data-el=RC-DETC]')), 'group detail empty state = classic', [sq(detA), await txt(C, '[data-el=RC-DETC]')]);
  // Illiquid
  await A.locator('.rd-bar .sm-seg span', { hasText: /^Illiquid$/ }).click(); await C.locator('[data-el=RC-LENS] button[data-lens=illiquid]').click(); await A.waitForTimeout(600); await C.waitForTimeout(600);
  const illA = await A.$$eval('.rd-seis-card .rd-mr', (e) => e.map((x) => [x.querySelector('.rd-sname').textContent, x.querySelector('.cm-na').textContent, x.querySelector('.rd-ill').textContent, x.title]));
  const illC = await C.$$eval('[data-el=RC-LIST] .rc-lrow', (e) => e.map((x) => [x.querySelector('.rc-gname').textContent, x.querySelector('em').textContent, [...x.querySelectorAll('.rc-ill button')].map((y) => y.textContent).join(' · '), x.title]));
  check(illA.length > 0 && J(illA) === J(illC), `Illiquid lens: every group, movers not scored, top 3 names, warning = classic (${illA.length})`, [illA.slice(0, 2), illC.slice(0, 2)]);
  await tab('By state now'); await cmpLife('Illiquid lens: ');
  check((await txt(C, '[data-el=RC-T-MOVING] .dc-tile-v')) === String(nums(await lifeTitleA())[0]), 'tile: lens groups moving together = classic lifecycle count');
  const detailOf = async () => {
    const a = await A.evaluate(async () => { const d = document.querySelector('.rd-detail-drawer'); d.open = true; await new Promise((r) => setTimeout(r, 300)); const s = d.querySelector('.rd-detail');
      const o = { name: s.querySelector('.cm-h h2').textContent, state: s.querySelector('.cm-h .cm-state').textContent, kv: [...s.querySelectorAll('.rd-kv')].map((x) => (x.textContent.match(/(\d+)\/(\d+)/) || []).slice(1).join(' of ')), ex: [...s.querySelectorAll('.rd-exr b')].map((x) => x.textContent.replace(/[▲▼ ]/g, '').replace('−', '-')), ld: [...s.querySelectorAll('.rd-ld button')].map((x) => [x.textContent.replace(' · extended', ''), x.textContent.includes('extended'), x.title]) }; d.open = false; return o; });
    const c = await C.evaluate(() => { const s = document.querySelector('[data-el=RC-DET]'); if (!s) return null; return { name: document.querySelector('[data-el=RC-DETC] h2').textContent.replace(/^5 · /, '').split(':')[0], state: document.querySelector('[data-el=RC-DETC] h2').textContent.split(': ')[1].split(',')[0], kv: [...s.querySelectorAll('.rc-kv')].map((x) => (x.dataset.k === '' ? '' : `${x.dataset.k} of ${x.dataset.n}`)), ex: [...s.querySelectorAll('.rc-exr b')].map((x) => x.textContent.replace('−', '-')), ld: [...s.querySelectorAll('[data-el=RC-DET-LEAD] button')].map((x) => [x.dataset.symBtn, x.dataset.chasing === '1', x.title]) }; });
    return [a, c];
  };
  await tab('Not scored');
  for (const i of [0, 2]) {
    await A.locator('.rd-seis-card .rd-mr').nth(i).click(); await C.locator('[data-el=RC-LIST] .rc-gname').nth(i).click(); await A.waitForTimeout(300); await C.waitForTimeout(300);
    const [a, c] = await detailOf();
    check(c && a.name === c.name && a.state.toLowerCase() === c.state && J(a.kv) === J(c.kv) && J(a.ex.map((v) => (v === '–' ? v : String(Number(v))))) === J(c.ex.map((v) => (v === '–' ? v : String(Number(v))))) && J(a.ld) === J(c.ld), `group detail of "${a.name}": state, big buyers, big sellers, lead over the market 1 day to 20 sessions, leaders = classic`, [a, c]);
  }
  await C.locator('[data-el=RC-DET-LEAD] button').first().click(); await A.evaluate(() => { document.querySelector('.rd-detail-drawer').open = true; }); await A.locator('.rd-ld button').first().click(); await A.waitForTimeout(900); await C.waitForTimeout(900);
  check((await txt(A, '.np-scrim')).slice(0, 120) === (await txt(C, '.np-scrim')).slice(0, 120) && (await txt(C, '.np-scrim')).length > 20, 'a leader name opens the same stock panel as classic');
  await A.keyboard.press('Escape'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  // Theme lens: tells for super-themes, rotation follows
  await A.locator('.rd-bar .sm-seg span', { hasText: /^Theme$/ }).click(); await C.locator('[data-el=RC-LENS] button[data-lens=super]').click(); await A.waitForTimeout(600); await C.waitForTimeout(600);
  await cmpTells('Theme lens: ', 'super');
  check(await C.locator('[data-el=RC-ROT] .rc-rdot').count() === Object.values(TT.themes).filter((t) => t.lens === 'super' && t.rrg).length, 'Theme lens: the rotation draws the super-themes');
  await cmpLife('Theme lens: ');
  await A.locator('.rd-bar .sm-seg span', { hasText: /^Data-found$/ }).click(); await C.locator('[data-el=RC-LENS] button[data-lens=emergent]').click(); await A.waitForTimeout(600); await C.waitForTimeout(600);
  await cmpTells('Data-found lens (tells fall back to sub-industry): ', 'sub'); await cmpLife('Data-found lens: ');
  // Micro (the classic page throws on this payload: microClusters[].score is null; checked against cluster_radar.json instead)
  await C.locator('[data-el=RC-LENS] button[data-lens=micro]').click(); await C.waitForTimeout(500);
  const micC = await C.$$eval('[data-el=RC-LIST] .rc-lrow', (e) => e.map((x) => [x.dataset.name, x.querySelector('em').textContent, x.querySelector('[data-score]').dataset.score]));
  const micW = [...CR.microClusters].sort((a, b) => b.score - a.score).slice(0, 12).map((g) => [g.name, `${g.n} stocks`, g.score == null ? '' : String(g.score)]);
  check(micC.length === micW.length && J(micC) === J(micW), `Micro lens: 12 small groups, stocks, activity = cluster_radar.json (classic page errors on this lens)`, [micC.slice(0, 2), micW.slice(0, 2)]);

  // ---- classic face against the payload (proves the classic is unchanged by this work)
  check(rowsSub.length === Object.values(TT.themes).filter((t) => t.lens === 'sub').filter((t) => (t.exitPressure.state === 'ROLLING_OVER' && t.exitPressure.labels.length >= 3) || t.tag === 'TRENDING' || t.silentSurge.flag || t.preRotation).length, 'classic tells rows = theme_tells.json themes with a tell');
  check(classicErrs.filter((e) => !/toFixed/.test(e)).length === 0, 'classic: no page error other than the known Micro-lens crash', classicErrs);

  // ---- page rules
  const Cf = await open('clean');
  for (const el of ['RC-TILES', 'RC-CTRL', 'RC-ROTC', 'RC-TELLC', 'RC-TOGC', 'RC-ACTC', 'RC-DETC', 'RC-MORE', 'RC-MOODSTRIP']) check(await Cf.locator('main[data-el=RC] [data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await Cf.locator('main[data-el=RC] .dc-tile').count() === 6, 'six tiles');
  check(await Cf.locator('[data-el=RC-RIBBON] i').count() > 100, 'mood strip in the header (120 sessions)');
  const old = await Cf.$$eval('main[data-el=RC] *', (e) => e.filter((x) => !x.closest('[data-el=RC-MORE]') && /(^|\s)(rd-|rt-|cv-|t2-|sr-|sm-|lf-|viz-|cm-|m2-|tex-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (rd-, rt-, cv-, t2-, sr-, sm-, lf-, viz-, cm-, m2-) outside the explain card', old.slice(0, 5));
  const face = await Cf.evaluate(() => {
    const main = document.querySelector('main[data-el=RC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title,option')) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('.dc-tile, .dc-card, .dc-head, .fz-top, .rc-ctrl');
      out.push({ s, fs: parseFloat(cs.fontSize), ff: cs.fontFamily, tt: cs.textTransform, more: !!el.closest('[data-el=RC-MORE]'), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : '' }); }
    return out;
  });
  check(face.length > 100 && face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  check(face.filter((x) => /mono|courier|jetbrains/i.test(x.ff)).length === 0, 'no monospace type', face.filter((x) => /mono/i.test(x.ff)).slice(0, 3).map((x) => x.s));
  check(face.filter((x) => x.tt === 'uppercase').length === 0, 'no ALL-CAPS styled text', face.filter((x) => x.tt === 'uppercase').slice(0, 3).map((x) => x.s));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|dip-buy|n too small|presence|\b[A-Z]+_[A-Z_]+\b|\b(LEADING|LAGGING|IMPROVING|WEAKENING|EMERGING|ACTIVE|DORMANT|TRENDING|FAST|TIGHTEN|STANDARD|LET RUN)\b|rrg\[\]|\b(vsMarket1M|accBreadth|distBreadth|seq20|up20|silentSurge|exitPressure|microClusters)\b/.test(x.s));
  check(banned.length === 0, 'no banned words, status codes or field names on the face', banned.slice(0, 5).map((x) => x.s));
  const noWin = face.filter((x) => !x.more && /\d%|\d+ of \d+|\d+ in 100/.test(x.s) && !/today|session|day|week|month|tonight/.test(x.ctx));
  check(noWin.length === 0, 'every percentage and "N of M" has its time window in words in its card', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 80)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 6));
  const titles = await Cf.$$eval('main[data-el=RC] .dc-card h2', (e) => e.map((x) => x.textContent));
  check(titles.filter((t) => !/^Explain/.test(t)).every((t) => /\d/.test(t) && t.length > 20), 'every chart card title states a computed answer (numbers in the title)', titles);
  const nb = await Cf.$$eval('main[data-el=RC] [data-group-btn], main[data-el=RC] [data-theme-btn], main[data-el=RC] [data-sym-btn], main[data-el=RC] .rc-gname, main[data-el=RC] .rc-name', (e) => e.filter((x) => x.tagName !== 'BUTTON' && x.getAttribute('role') !== 'button').length);
  check(nb === 0, 'group, theme and stock names on the face are buttons');
  check(await Cf.locator('main[data-el=RC] svg circle').count() > 200, 'cards draw charts (rotation, member dots)');
  const P = await open('clean', 390);
  const ov = await P.evaluate(() => { const vw = window.innerWidth; const bad = [...document.querySelectorAll('main[data-el=RC] *')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > vw + 1 || r.left < -1) && !e.closest('svg'); }).map((e) => (e.getAttribute('class') || e.tagName).slice(0, 40)); const s = [...document.querySelectorAll('main[data-el=RC] svg')].filter((e) => e.getBoundingClientRect().right > vw + 1).length; return { bad: bad.slice(0, 5), s, main: document.querySelector('main[data-el=RC]').scrollWidth, vw, doc: document.documentElement.scrollWidth }; });
  check(ov.bad.length === 0 && ov.s === 0 && ov.main <= ov.vw, 'no horizontal overflow at 390 inside the page', ov);
  if (ov.doc > ov.vw) console.log(`NOTE  390: the document is ${ov.doc} px wide because of the navigation shell (outside this screen, being redesigned by another agent)`);
  check(await P.locator('[data-el=RC-ROT] .rc-rdot').count() === want.length && await P.locator('[data-el=RC-TELLS] .rc-tell').count() === rowsSub.length, '390: every theme dot and every tell row kept');

  // ---- study findings (14 Nov 2026): every evidence line = findings.json (numbers, verdict, colour role, window); see finding_checks.cjs
  { const { checkFindings } = require('./finding_checks.cjs'); const Fp = await open('clean'); await Fp.waitForSelector('main.dc p.cl-fnd[data-finding], main.dc .cl-ftrio-cell[data-finding]', { timeout: 30000 }).catch(() => {});
    const L = await checkFindings(Fp, check, 'study findings: ', ['sign_group_sympathy']);
  }
  // ---- the clean page as the loader serves it (16 Nov 2026): moved cards = the file the loader read; nightly-section cards = classic (via page C)
  { const FR = (() => { try { return JSON.parse(fs.readFileSync(path.resolve(DATA, '..', 'data_fresh', 'cluster_radar.json'), 'utf8')); } catch { return null; } })();
    const useFresh = !!FR && FR.meta?.session > CR.meta.session, Rf = useFresh ? FR : CR;
    const F = await open('clean');
    const mode = await F.locator('[data-el=RC-SEC-FRESH]').getAttribute('data-radar');
    check(mode === (useFresh ? 'fresh' : 'nightly'), `loader: the clean page reads ${useFresh ? `data_fresh/cluster_radar.json (${Rf.meta.session})` : 'the nightly cluster_radar.json'} (newer copy ${useFresh ? 'present' : 'absent'})`, mode);
    const G = [...Rf.lenses.sub.groups].filter((g) => g.rank != null).sort((a, b) => (a.rank ?? 999) - (b.rank ?? 999)), up = G.filter((g) => g.state === 'EMERGING' || g.state === 'ACTIVE').length, dn = G.filter((g) => g.state === 'EXIT_WATCH').length;
    const act = (await txt(F, '[data-el=RC-ACTC] h2')).replace(/^4 · /, ''), gid = await attr(F, '[data-el=RC-DET]', 'data-gid');
    check(act === `${up} ${up === 1 ? 'group is' : 'groups are'} starting to move or moving together, ${dn} ${dn === 1 ? 'is' : 'are'} losing steam` && gid === (G[0]?.id ?? null), `lens groups and group up close = the file the loader read (${G.length} ranked sub-industries, ${up} moving, first ${G[0]?.id})`, [act, gid]);
    for (const el of ['RC-ROTC', 'RC-TELLC', 'RC-TOGC']) { const a = await txt(F, `[data-el=${el}] h2`), c2 = await txt(C, `[data-el=${el}] h2`); check(a === c2 && !!a, `${el} (nightly section) is the same with or without the fresh copy (= classic, checked above)`, [a, c2]); }
    await F.close(); }
  check(errs.length === 0, 'no page error on the clean look', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
