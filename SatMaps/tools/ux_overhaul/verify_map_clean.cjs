// MAP, clean look (12 Nov 2026): the native build (web/src/views/map/MapClean.tsx) must show the same datapoints as the classic face
// Page-open waits (13 Nov 2026): 90 s each, and a timeout is a counted FAIL ("page ready within 90 s") instead of an uncaught crash. No assertion changed.
// (MapScreen v2, which verify_map.cjs checks). This script renders both looks, compares them value by value (also after switching the
// window, grouping, colour, a filter and a drill), then checks the clean page's own rules (every card present, no classic class or
// monospace outside the explain card, plain words, 12 px minimum, repeated text marked, names are buttons, no horizontal overflow at 390,
// no page error, a click on a name opens what the classic opens).
// Usage: UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_map_clean.cjs
// Writes nothing.
//
// INVENTORY of the classic face (#map, 8 Nov 2026 payload) and where each item lives on the clean face:
//  band    "Mood: <mood> for small and mid caps (<state>)" + hover (effective state, small_mid_state, state sentence)   -> PC-HEAD-SMALL (+ title)
//          "large caps <mood> (<state>) · <phase> · N sessions since the washout"                                    -> PC-HEAD-LARGE
//          120-session large-cap mood ribbon (date, mood, phase per cell, today outlined); "today, small and mid: <m>" -> PC-RIBBON cells, PC-RIB-SMALL
//          "Market read loading / not built" and "Mood history not built yet" states                                   -> same words in PC-META / PC-RIBBON-NONE
//  hero    hero sentence (two biggest money movers up, two down, "yet most of their stocks rose") + hover            -> PC-HERO (+ title); tiles PC-T-UP / PC-T-DOWN
//  status  "₹80.7k Cr a day on the map" + hover (mapped stocks)                                                      -> tile PC-T-MONEY (+ title, stock count)
//          above-50 dot strip "N in 100 above the 50-day average: <word>" + hover                                    -> tile PC-T-A50 (data-pct, scale, word, title)
//          "edge engine likes k industries, watches w · Not enough proof yet in <mood> markets" + hover             -> PC-EDGE (+ data-edge / data-watch / title)
//  block 1 window row 1D..6M; crumbs; "area = money traded a day" (+ hover: names not drawn: unmapped, no turnover,
//          filtered, the no-turnover list); colour key (ramp −span…+span with window, or the legend of the chosen colour);
//          scope "all states (no per-mood data yet)"; popover: group Sector/Industry/Sub-industry, colour 7 options,
//          rank window 5/20 days, find box (Enter opens stock / industry), theme filter, universe, minimum traded value,
//          dim/hide, reset                                                                                           -> PC-CTRL, PC-POP, PC-CAP, PC-NOTDRAWN, PC-KEY, PC-SCOPE
//          sector bands: name, ₹ Cr a day, return with window (+ hover with all three, zoom/open action);
//          tailwind bar and "edge panel" link at industry / sub level                                               -> PC-BLOCK (data-head-title = classic band title), PC-TAILWIND, .pc-open
//          tiles: name with sign, figure for the colour mode, colour, "+N more" folds, breadth underline (k of n up),
//          one-stock stripes, dim when filtered; hover: 8 window returns, Cr/day, vs Nifty 500, surge %, busiest,
//          n stocks, edge verdict, phase (+ was), rank and rank moves, warnings, divergence, one-stock note            -> .pc-tile (aria = classic aria, data-v/val/up/n/more), PC-TIP
//          key "+N more" and "stripes = one stock", "Older views: LAB › Retired"                                    -> PC-KEY, PC-OLDER
//  block 2 rotation map: per sector x = 20-session lead, y = 5-session lead, quadrant, 3-session tail, dot size =
//          money, hollow under 5 stocks, full hover sentence; quadrant names; mood of the 20 sessions; footer         -> PC-ROT (.pc-rdot same data + same title), PC-RMOOD
//  block 3 industry rank slope: top 8 climbers, rank 20 / 5 sessions ago / now, ▲ climb, "new", hover; #N weakest     -> PC-SLOPE (g.pc-sl same data + same title), card title, tile PC-T-CLIMB (climbed 10+)
//  block 4 phase shift: industries by phase a week ago and now (counts), total, phase key, first moves (2 at 1600,
//          4 at 390) with from→to and "▲ rose to / ▼ slipped to"                                                     -> PC-PH (same counts), PC-PH-CHANGE (diverging change), PC-MOVES (all moves)
//  foot    explainer line, five drawers (values table, sector lead 20 sessions, sector returns 1D·1M·3M, all moves
//          this week, sub-industries climbing), "Analytics, not advice"                                              -> PC-MORE (drawers reused as-is), PC-EXPLAIN, dc-foot
//  click   band drills a sector, Esc goes back; tile opens (drill / stock card); industry name opens the industry
//          drawer; dot drills its sector; move opens its sector / industry                                           -> same handlers
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const DATA = path.resolve(__dirname, '..', '..', 'web', 'public', 'data');
const Jf = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 600))); };
const J = (x) => JSON.stringify(x);
const sq = (s) => String(s || '').replace(/\s+/g, ' ').trim();
const unm = (s) => !s || s.startsWith('(') || s.includes('unmapped') || s.includes('lookup failed');

(async () => {
  const b = await chromium.launch(); const errs = [];
  const open = async (look, w, route) => {
    const p = await b.newPage({ viewport: { width: w || 1600, height: 1000 } }); p.on('pageerror', (e) => errs.push(look + ': ' + String(e)));
    if (route) await route(p);
    await p.goto(BASE + '/?desk=' + look + '#map', { waitUntil: 'load' });
    if (route) { await p.waitForTimeout(4000); return p; }
    if (look === 'clean') { await p.waitForSelector('[data-el=PC-TM] .pc-tile', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=PC-TM] .pc-tile'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=PC-ROT] .pc-rdot', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=PC-ROT] .pc-rdot'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=PC-RIBBON] i', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=PC-RIBBON] i'), String(e).slice(0, 160))); }
    else { await p.waitForSelector('[data-el=M2-B1] .lf-tm-tile', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=M2-B1] .lf-tm-tile'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=M2-SEC] .m2-rdot', { timeout: 90000, state: 'attached' }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=M2-SEC] .m2-rdot'), String(e).slice(0, 160))); await p.waitForSelector('[data-el=M2-BAND] [data-ribbon]', { timeout: 90000 }).catch((e) => check(false, 'page ready within 90 s: ' + ('[data-el=M2-BAND] [data-ribbon]'), String(e).slice(0, 160))); }
    await p.waitForTimeout(1200); return p;
  };
  const A = await open('classic'), C = await open('clean');
  const txt = (p, sel) => p.locator(sel).first().innerText().then(sq).catch(() => '');
  const attr = (p, sel, a) => p.locator(sel).first().getAttribute(a).catch(() => null);
  check(await C.locator('[data-screen=map-clean] main[data-el=PC]').count() === 1 && await A.locator('main.m2').count() === 1 && await C.locator('main.m2').count() === 0, 'each look renders its own component');

  // ---- band
  const headA = await A.evaluate(() => { const e = document.querySelector('[data-el=M2-HEAD-SMALL]').cloneNode(true); const t = e.querySelector('[role=tooltip]'); const d = t ? t.lastElementChild.textContent : ''; t && t.remove(); return [e.textContent.trim(), d]; });
  check(headA[0].length > 0 && headA[0] === await txt(C, '[data-el=PC-HEAD-SMALL]'), 'small and mid-cap mood line = classic', [headA[0], await txt(C, '[data-el=PC-HEAD-SMALL]')]);
  check(headA[1].length > 20 && (await attr(C, '[data-el=PC-HEAD-SMALL]', 'title')).includes(headA[1]), 'mood hover (effective state, state sentence, breadth) = classic');
  check((await txt(A, '[data-el=M2-HEAD-LARGE]')) === (await txt(C, '[data-el=PC-HEAD-LARGE]')), 'large-cap line (mood, phase, sessions since the washout) = classic', [await txt(A, '[data-el=M2-HEAD-LARGE]'), await txt(C, '[data-el=PC-HEAD-LARGE]')]);
  const ribA = await A.$$eval('[data-el=M2-BAND] .sr-cell', (e) => e.map((x) => [x.dataset.date, (/\bm-(sunny|bumpy|stormy)\b/.exec(x.className) || [])[1] || '', (/\bph-(\S+)/.exec(x.className) || [])[1], x.classList.contains('is-today')]));
  const ribC = await C.$$eval('[data-el=PC-RIBBON] i', (e) => e.map((x) => [x.dataset.date, x.dataset.mood, (x.dataset.phase || 'none').toLowerCase(), x.classList.contains('is-today')]));
  check(ribA.length === 120 && J(ribA) === J(ribC), 'mood ribbon: same 120 sessions, mood and phase each, today outlined last', [ribA.length, ribC.length, ribA.slice(-2), ribC.slice(-2)]);
  check(sq(await txt(A, '[data-el=M2-RIB-SMALL]')) === sq(await txt(C, '[data-el=PC-RIB-SMALL]')), 'today\'s small and mid-cap mood beside the ribbon = classic', [await txt(A, '[data-el=M2-RIB-SMALL]'), await txt(C, '[data-el=PC-RIB-SMALL]')]);

  // ---- hero and status
  const heroA = await txt(A, '[data-el=M2-HERO]'), heroC = await txt(C, '[data-el=PC-HERO]');
  check(heroA.length > 0 && heroA === heroC, 'hero sentence = classic', [heroA, heroC]);
  check((await attr(A, '[data-el=M2-HERO]', 'title')) === (await attr(C, '[data-el=PC-HERO]', 'title')), 'hero hover (every named group, its money and breadth) = classic');
  const up1 = /^Money went to (.+?) ([+−]\d+\.\d%)/.exec(heroA), dn1 = /; (.+?) ([+−-]\d+\.\d%)/.exec(heroA);
  check(!up1 || ((await txt(C, '[data-el=PC-T-UP] .pc-tname')) === up1[1] && (await txt(C, '[data-el=PC-T-UP] .dc-tile-s')).startsWith(up1[2])), 'tile: gained most money = first group of the hero, same return', [up1 && up1.slice(1), await txt(C, '[data-el=PC-T-UP]')]);
  check(!dn1 || ((await txt(C, '[data-el=PC-T-DOWN] .pc-tname')) === dn1[1] && (await txt(C, '[data-el=PC-T-DOWN] .dc-tile-s')).startsWith(dn1[2].replace('-', '−'))), 'tile: lost most money = first falling group of the hero, same return', [dn1 && dn1.slice(1), await txt(C, '[data-el=PC-T-DOWN]')]);
  const st0 = A.locator('[data-el=M2-STATUS] > span').first();
  const moneyA = await st0.locator('b').innerText(), moneyTA = await st0.getAttribute('title');
  check(moneyA === await txt(C, '[data-el=PC-T-MONEY] .dc-tile-v') && moneyTA === await attr(C, '[data-el=PC-T-MONEY] .dc-tile-v span', 'title'), 'money on the map and its hover = classic', [moneyA, await txt(C, '[data-el=PC-T-MONEY] .dc-tile-v')]);
  check((await txt(C, '[data-el=PC-T-MONEY] .dc-tile-s')).includes(`${parseInt(moneyTA, 10)} stocks`), 'tile: mapped stock count = classic hover count');
  const b50A = await attr(A, '[data-el=M2-B50]', 'data-pct'), b50C = await attr(C, '[data-el=PC-T-A50]', 'data-pct');
  const b50wA = await txt(A, '[data-el=M2-B50] [data-chart-label]');
  check(b50A && Number(b50A) === Number(b50C) && b50wA.startsWith((await txt(C, '[data-el=PC-T-A50] .dc-tile-v')).replace(/ in 100$/, '') + ' in 100') && b50wA.endsWith(': ' + (await txt(C, '[data-el=PC-B50]')).split(': ').pop()), 'above-50 share and its word = classic', [b50A, b50C, b50wA, await txt(C, '[data-el=PC-T-A50]')]);
  check((await attr(A, '[data-el=M2-B50]', 'title')) === (await attr(C, '[data-el=PC-T-A50]', 'title')), 'above-50 hover = classic');
  const edA = A.locator('[data-el=M2-STATUS] > span').last();
  check(sq(await edA.innerText()) === await txt(C, '[data-el=PC-EDGE]') && (await edA.getAttribute('title')) === await attr(C, '[data-el=PC-EDGE]', 'title'), 'edge-engine status, mood verdict and hover = classic', [await edA.innerText(), await txt(C, '[data-el=PC-EDGE]')]);
  check((await attr(A, '[data-el=M2-STATUS]', 'data-edge')) === (await attr(C, '[data-el=PC-EDGE]', 'data-edge')) && (await attr(A, '[data-el=M2-STATUS]', 'data-watch')) === (await attr(C, '[data-el=PC-EDGE]', 'data-watch')), 'EDGE and WATCH counts = classic');

  // ---- controls
  check(J(await A.$$eval('[data-el=M2-WIN] button', (e) => e.map((x) => x.textContent))) === J(await C.$$eval('[data-el=PC-CTRL] [aria-label=Window] button', (e) => e.map((x) => x.textContent))), 'window options = classic');
  check(J(await A.$$eval('[aria-label="Group by"] span:not(.mp-seglab)', (e) => e.map((x) => x.textContent))) === J(await C.$$eval('[data-el=PC-CTRL] [aria-label="Group by"] button', (e) => e.map((x) => x.textContent))), 'group options = classic');
  check(J(await A.$$eval('[aria-label="Colour by"] span:not(.mp-seglab)', (e) => e.map((x) => x.textContent))) === J(await C.$$eval('[data-el=PC-CTRL] select[aria-label="Colour by"] option', (e) => e.map((x) => x.textContent))), 'colour options (7) = classic');
  await C.locator('[data-el=PC-MOREBTN]').click(); await C.waitForTimeout(200);
  for (const lab of ['Theme filter', 'Universe', 'Minimum traded value']) check(J(await A.$$eval(`select[aria-label="${lab}"] option`, (e) => e.map((x) => [x.value, x.textContent]))) === J(await C.$$eval(`[data-el=PC-POP] select[aria-label="${lab}"] option`, (e) => e.map((x) => [x.value, x.textContent]))), `filter "${lab}" options = classic`);
  await C.locator('[data-el=PC-MOREBTN]').click();
  check((await txt(A, '[data-el=M2-SCOPE]')).includes(await txt(C, '[data-el=PC-SCOPE]')), 'scope words = classic');
  const ndA = await A.evaluate(() => document.querySelector('[data-el=M2-CAP] .hover-term [role=tooltip]').lastElementChild.textContent);
  check(ndA.length > 5 && (await attr(C, '[data-el=PC-NOTDRAWN]', 'title')) === 'Names not drawn: ' + ndA, '"names not drawn" hover (unmapped, no turnover, filtered, list) = classic', [ndA.slice(0, 80)]);

  // ---- 1 treemap: bands, tiles, values (compared after each switch too)
  const valueTable = async (p, root) => { const d = p.locator(`${root} [data-el=M2-D-VALUES]`); await d.locator('summary').click(); await p.waitForTimeout(300);
    const rows = await d.locator('table.mp-vt tbody tr').evaluateAll((trs) => trs.map((tr) => [...tr.querySelectorAll('td')].map((x) => x.textContent.trim())));
    const sum = await d.locator('summary').innerText(); await d.locator('summary').click(); return { rows, sum }; };
  const cmpMap = async (tag, period) => {
    const bA = (await A.$$eval('[data-el=M2-B1] .lf-tm-band', (e) => e.map((x) => x.title))).sort(), bC = (await C.$$eval('[data-el=PC-BLOCK] .pc-bh', (e) => e.map((x) => x.dataset.headTitle))).sort();
    check(bA.length > 0 && J(bA) === J(bC), `${tag}bands: every block name, ₹ a day, return and action = classic (${bA.length})`, [bA.slice(0, 3), bC.slice(0, 3)]);
    check((await txt(A, '[data-el=M2-HERO]')) === (await txt(C, '[data-el=PC-HERO]')), `${tag}hero = classic`, [await txt(A, '[data-el=M2-HERO]'), await txt(C, '[data-el=PC-HERO]')]);
    const crA = sq((await txt(A, '[data-el=M2-CAP] .m2-crumbs')).replace(/^All(?= |$)/, 'All')), crC = await txt(C, '[data-el=PC-CRUMBS]');
    check(crA === crC || (crA.replace(/^All/, 'All sectors') === crC), `${tag}crumbs = classic`, [crA, crC]);
    const vA = await valueTable(A, '[data-el=M2-DRAWERS]'), vC = await valueTable(C, '[data-el=PC-MORE]');
    check(vA.rows.length > 0 && J(vA) === J(vC), `${tag}value table (every item at this level: ₹ a day, 1D, 1M, 3M, vs Nifty 500, surging, edge) = classic (${vA.rows.length} rows)`, [vA.sum, vC.sum]);
    const byName = new Map(vA.rows.map((r) => [r[0], r]));
    const tC = await C.$$eval('[data-el=PC-TM] .pc-tile', (e) => e.map((x) => ({ k: x.dataset.key, kind: x.dataset.kind, l: x.dataset.label, v: Number(x.dataset.v), val: x.dataset.val, tone: x.dataset.tone, aria: x.getAttribute('aria-label'), more: x.dataset.more })));
    const lab = (k) => k.replace(/^(ind|sub|sec):/, '');
    const drawn = new Set(tC.filter((t) => t.kind !== 'more').map((t) => t.l)); for (const t of tC.filter((x) => x.kind === 'more')) for (const k of (t.more || '').split('|')) drawn.add(lab(k));
    const names = [...byName.keys()].sort(), got = [...drawn].sort();
    /* known classic limit, shared by both looks (MapScreen squarify / layoutFolded): a sector box under a few px tall gets no tiles, and a block whose
       folding leaves one tile drops the rest. An item may be undrawn here only if the classic does not draw it either and its sector band is present. */
    const missing = names.filter((n) => !drawn.has(n)), aNames = await A.$$eval('[data-el=M2-B1] .lf-tm-tile', (e) => e.map((x) => x.getAttribute('aria-label')));
    const bandT = await C.$$eval('[data-el=PC-BLOCK]', (e) => e.map((x) => x.dataset.block));
    const okMiss = missing.every((n) => !aNames.some((a) => a.startsWith(n + ' ') && /^([+−-]?\d+\.\d%|—|–)?$/.test(a.slice(n.length + 1))) && bandT.includes(byName.get(n)[1] || ''));
    check(got.every((n) => byName.has(n)) && okMiss, `${tag}clean tiles plus "+N more" members = every item in the value table (${missing.length} undrawn in both looks: ${missing.join(', ') || 'none'})`, [names.length, got.length, missing.map((n) => [n, byName.get(n)[1]])]);
    const bad = tC.filter((t) => t.kind !== 'more').filter((t) => { const r = byName.get(t.l); return !r || r[2] !== t.v.toFixed(1); });
    check(bad.length === 0, `${tag}every clean tile: money a day = value table`, bad.slice(0, 3));
    const aA = new Set(await A.$$eval('[data-el=M2-B1] .lf-tm-tile:not(.is-more)', (e) => e.map((x) => x.getAttribute('aria-label'))));
    const shared = tC.filter((t) => t.kind !== 'more' && [...aA].some((a) => a.startsWith(t.l + ' ')));
    check(shared.length > 0 && shared.every((t) => aA.has(t.aria)), `${tag}tiles drawn in both looks carry the same name and return (${shared.length})`, shared.filter((t) => !aA.has(t.aria)).slice(0, 3).map((t) => t.aria));
    const tone = tC.filter((t) => t.kind !== 'more' && t.val !== '' && ((t.tone === 'up' && !(+t.val > 0)) || (t.tone === 'dn' && !(+t.val < 0))));
    check(tone.length === 0, `${tag}tile colour follows the sign of its value (teal up, amber down)`, tone.slice(0, 3));
    return { vA, tC };
  };
  const m0 = await cmpMap('', '1D');
  // breadth underline and one-stock mark, from the payload (the classic draws the same per tile)
  const slice = Jf('today_slice.json'), edge = Jf('edge.json');
  const br = new Map(); for (const r of slice.rows) { const v = r.ret['1D']; if (v == null) continue; for (const k of [`ind:${r.ind}`, `sub:${r.sub}`, `sec:${r.sector}`]) { const e = br.get(k) || { up: 0, n: 0 }; e.n++; if (v > 0) e.up++; br.set(k, e); } }
  const ul = await C.$$eval('[data-el=PC-TM] .pc-tile.is-industry', (e) => e.map((x) => [x.dataset.key, +x.dataset.up, +x.dataset.members, x.classList.contains('is-one')]));
  check(ul.length > 0 && ul.every(([k, u, n]) => { const e = br.get(k); return e && e.up === u && e.n === n; }), 'every industry tile: stocks up of members today (underline) = today_slice', ul.filter(([k, u, n]) => { const e = br.get(k); return !e || e.up !== u || e.n !== n; }).slice(0, 3));
  check(ul.every(([k, , , one]) => one === !!(edge.phase.industries[k.slice(4)] || {}).one), 'one-stock-move mark on exactly the industries edge.json flags');
  const hatchA = await A.locator('[data-el=M2-B1] .mp-hatch').count();
  check(hatchA === 0 || ul.some((x) => x[3]), 'one-stock marks shown when the classic shows stripes', hatchA);
  // hover readout carries every window
  await C.locator('[data-el=PC-TM] .pc-tile.is-industry').first().hover(); await C.waitForTimeout(200);
  const tip = await txt(C, '[data-el=PC-TIP]');
  check(['1D', '3D', '5D', '7D', '14D', '1M', '3M', '6M'].every((w) => tip.includes(w)) && /a day · vs Nifty 500 today/.test(tip) && /rank #\d+ of \d+/.test(tip), 'tile hover: 8 windows, money, vs Nifty 500, surge, rank', tip.slice(0, 200));
  await C.mouse.move(5, 5);

  // ---- 2 rotation
  const dotsOf = (p, sel) => p.$$eval(sel, (e) => e.map((x) => ({ s: x.dataset.sector, x: x.dataset.x, y: x.dataset.y, q: x.dataset.quad, tail: x.dataset.tail, un: x.dataset.unranked, t: x.querySelector('title').textContent })).sort((a, b) => (a.s < b.s ? -1 : 1)));
  const dA = await dotsOf(A, '[data-el=M2-SEC] .m2-rdot'), dC = await dotsOf(C, '[data-el=PC-ROT] .pc-rdot');
  check(dA.length >= 10 && J(dA) === J(dC), `rotation: same ${dA.length} sectors, 20- and 5-session lead, quadrant, tail, hover sentence`, [dA.length, dC.length, dA.find((d, i) => J(d) !== J(dC[i]))]);
  check(J((await A.$$eval('[data-el=M2-SEC] [data-quad-name]', (e) => e.map((x) => x.textContent))).sort()) === J((await C.$$eval('[data-el=PC-ROT] [data-quad-name]', (e) => e.map((x) => x.childNodes[x.childNodes.length - 1].textContent))).sort()), 'rotation: four quadrant names = classic');
  check(J(await A.$$eval('[data-el=M2-SEC] .m2-rmood i', (e) => e.map((x) => x.title))) === J(await C.$$eval('[data-el=PC-RMOOD] i', (e) => e.map((x) => x.title))), 'rotation: mood of each of the 20 sessions = classic');
  const rad = await C.$$eval('[data-el=PC-ROT] .pc-rdot', (e) => e.map((x) => [x.dataset.sector, +x.querySelector('circle').getAttribute('r')]));
  const money = new Map(); for (const r of slice.rows) { if (unm(r.sector) || unm(r.ind) || !(r.adtvCr > 0)) continue; money.set(r.sector, (money.get(r.sector) || 0) + r.adtvCr); }
  check(rad.sort((a, b) => b[1] - a[1])[0][0] === [...money].sort((a, b) => b[1] - a[1])[0][0], 'rotation: biggest dot = most money traded a day');
  const labs = await C.$$eval('[data-el=PC-ROT] .pc-rlab', (e) => e.map((x) => { const r = x.getBoundingClientRect(); return { t: x.dataset.labelFor, x: r.x, y: r.y, w: r.width, h: r.height }; }));
  const ov2 = []; for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) { const P = labs[i], Q = labs[j]; const o = Math.max(0, Math.min(P.x + P.w, Q.x + Q.w) - Math.max(P.x, Q.x)) * Math.max(0, Math.min(P.y + P.h, Q.y + Q.h) - Math.max(P.y, Q.y)); if (o > 6) ov2.push(`${P.t}/${Q.t} ${o.toFixed(0)}`); }
  check(labs.length === dC.length && ov2.length === 0, 'rotation: every sector labelled, no two labels overlap', ov2);
  const qc = { lead: 0, new: 0, lag: 0 }; for (const d of dA) if (d.q in qc) qc[d.q]++;
  const rotH = await txt(C, '[data-el=PC-ROTC] h2');
  check(rotH.includes(`${qc.lead} sector`) && rotH.includes(`and ${qc.new} `) && rotH.includes(`${qc.lag} still lag`), 'card 2 title states the quadrant counts', [rotH, qc]);
  check((await txt(C, '[data-el=PC-T-LEAD] .dc-tile-v')) === `${qc.lead} of ${dA.length}`, 'tile: sectors still leading = classic dots', await txt(C, '[data-el=PC-T-LEAD] .dc-tile-v'));

  // ---- 3 slope
  const sA = await A.$$eval('[data-el=M2-IND] li.m2-irow', (e) => e.map((x) => [x.dataset.ind, x.dataset.from, x.dataset.mid, x.dataset.now, x.querySelector('.m2-climb').textContent, x.title]));
  const sC = await C.$$eval('[data-el=PC-SLOPE] g.pc-sl', (e) => e.map((x) => [x.dataset.ind, x.dataset.from, x.dataset.mid, x.dataset.now, x.querySelector('.pc-sl-c').textContent, x.querySelector('title').textContent]));
  check(sA.length === 8 && J(sA) === J(sC), 'rank slope: same 8 industries, ranks 20 / 5 sessions ago / now, climb, "new", hover', [sA[0], sC[0]]);
  const NA = Number((/#(\d+) weakest/.exec(await txt(A, '[data-el=M2-IND] .m2-iax')) || [])[1]);
  check(NA > 0 && NA === Number(await attr(C, '[data-el=PC-SLOPE]', 'data-n')), 'rank slope: ranking size = classic', NA);
  const c10 = await attr(A, '[data-el=M2-IND]', 'data-climbed10');
  check((await txt(C, '[data-el=PC-T-CLIMB] .dc-tile-v')).startsWith(c10 + ' of ' + NA) && (await txt(C, '[data-el=PC-SLOPEC] h2')).includes(`; ${c10} industr`) && (await txt(C, '[data-el=PC-SLOPEC] h2')).includes(sA[0][0]), 'tile and card 3 title: climbed 10+ count and top climber = classic', [c10, await txt(C, '[data-el=PC-SLOPEC] h2')]);

  // ---- 4 phases
  check((await attr(A, '[data-el=M2-PH]', 'data-total')) === (await attr(C, '[data-el=PC-PH]', 'data-total')), 'phase: industries counted = classic');
  for (const w of ['wk', 'now']) check(J(await A.$$eval(`[data-el=M2-PH] [data-when=${w}] [data-count]`, (e) => e.map((x) => [x.dataset.phase, x.dataset.count, x.title]))) === J(await C.$$eval(`[data-el=PC-PH] [data-when=${w}] [data-count]`, (e) => e.map((x) => [x.dataset.phase, x.dataset.count, x.title]))), `phase counts ${w === 'wk' ? 'a week ago' : 'now'} (with hovers) = classic`);
  const chg = await C.$$eval('[data-el=PC-PH-CHANGE] [data-phase]', (e) => e.map((x) => +x.dataset.change));
  check(chg.length === 4 && chg.every((v, i) => i === 0 || chg[i - 1] >= v), 'phase change bars sorted, most gained first');
  const mvA = await A.$$eval('[data-el=M2-PH] .m2-move', (e) => e.map((x) => [x.querySelector('.m2-mname').textContent, x.querySelector('em').textContent, x.dataset.move, x.title]));
  const mvC = await C.$$eval('[data-el=PC-MOVES] .pc-move', (e) => e.map((x) => [x.querySelector('.pc-mname').textContent, x.querySelector('em').textContent, x.dataset.move, x.title]));
  check(mvA.length >= 1 && J(mvA) === J(mvC.slice(0, mvA.length)), `phase moves: the classic face's ${mvA.length} come first, same words`, [mvA, mvC.slice(0, 2)]);
  const PH = { 'POWERING UP': 3, 'TURNING UP': 2, 'COOLING OFF': 1, 'FALLING BACK': 0 }; let nMv = 0;
  for (const src of [edge.phase.sectors, edge.phase.industries]) for (const [n, q] of Object.entries(src)) if (!unm(n) && !q.few && q.ph && q.phWk && q.ph !== q.phWk && q.ph in PH && q.phWk in PH) nMv++;
  check((await txt(C, '[data-el=PC-PHC] .pc-ph-r h3')).endsWith(`(${nMv})`), 'phase moves: every move of the week is one click away', nMv);

  // ---- drawers and explainer
  const sumA = await A.locator('[data-el=M2-DRAWERS] > .t2-drow > details > summary').allInnerTexts(), sumC = await C.locator('[data-el=PC-MORE] [data-el=M2-DRAWERS] > .t2-drow > details > summary').allInnerTexts();
  check(sumA.length === 5 && J(sumA) === J(sumC), 'all five drawers carried in the explain card (same counts)', [sumA, sumC]);
  check((await txt(A, '[data-el=M2-EXPLAIN]')) === (await txt(C, '[data-el=PC-EXPLAIN]')), 'explainer line = classic');
  const opened = await C.evaluate(async () => { const out = []; for (const d of document.querySelectorAll('[data-el=PC-MORE] [data-el=M2-DRAWERS] details')) { d.open = true; await new Promise((r) => setTimeout(r, 500)); out.push(d.children.length > 1 && d.textContent.length > 40); d.open = false; await new Promise((r) => setTimeout(r, 100)); } return out; });
  check(opened.length === 5 && opened.every(Boolean), 'every drawer opens with content', opened);

  // ---- switches through the same state: window, grouping, colour, filter, drill
  const win = async (w) => { await A.locator('[data-el=M2-WIN] button', { hasText: new RegExp(`^${w}$`) }).click(); await C.locator('[data-el=PC-CTRL] [aria-label=Window] button', { hasText: new RegExp(`^${w}$`) }).click(); await A.waitForTimeout(700); };
  const pop = async (f) => { await A.locator('[data-el=M2-POP] summary').click(); await f(); await A.locator('[data-el=M2-POP] summary').click(); await A.waitForTimeout(500); };
  await win('1M'); await cmpMap('1M ', '1M');
  check((await txt(C, '[data-el=PC-KEY]')).includes('over 1 month'), '1M: colour key names its window', await txt(C, '[data-el=PC-KEY]'));
  await pop(async () => { await A.locator('[aria-label="Group by"] span', { hasText: /^Industry$/ }).click(); await A.locator('[aria-label="Colour by"] span', { hasText: /^Phase$/ }).click(); });
  await C.locator('[data-el=PC-CTRL] [aria-label="Group by"] button', { hasText: /^Industry$/ }).click(); await C.selectOption('[data-el=PC-CTRL] select[aria-label="Colour by"]', 'phase'); await C.waitForTimeout(700);
  await cmpMap('1M industry phase ', '1M');
  const fA = await A.$$eval('[data-el=M2-B1] .lf-tm-tile:not(.is-more)', (e) => e.map((x) => [x.getAttribute('aria-label'), x.querySelector('.lf-tm-val') ? x.querySelector('.lf-tm-val').textContent : ''])), fC = new Map(await C.$$eval('[data-el=PC-TM] .pc-tile:not(.is-more)', (e) => e.map((x) => [x.getAttribute('aria-label'), x.querySelector('.pc-tv') ? x.querySelector('.pc-tv').textContent : ''])));
  const figBad = fA.filter(([a, v]) => v && fC.has(a) && fC.get(a) && fC.get(a) !== v);
  check(fA.some(([, v]) => v) && figBad.length === 0, 'phase colour: tile figures shown in both looks agree', figBad.slice(0, 3));
  await pop(async () => { await A.locator('[aria-label="Group by"] span', { hasText: /^Sector$/ }).click(); await A.locator('[aria-label="Colour by"] span', { hasText: /^Return$/ }).click(); });
  await C.locator('[data-el=PC-CTRL] [aria-label="Group by"] button', { hasText: /^Sector$/ }).click(); await C.selectOption('[data-el=PC-CTRL] select[aria-label="Colour by"]', 'ret'); await win('1D');
  const theme = (await A.$$eval('select[aria-label="Theme filter"] option', (e) => e.map((x) => x.value)))[3];
  await pop(async () => { await A.selectOption('select[aria-label="Theme filter"]', theme); });
  await C.locator('[data-el=PC-MOREBTN]').click(); await C.selectOption('[data-el=PC-POP] select[aria-label="Theme filter"]', theme); await C.locator('[data-el=PC-MOREBTN]').click(); await C.waitForTimeout(600);
  await cmpMap(`theme "${theme}" `, '1D');
  await pop(async () => { await A.locator('.mp-reset').click(); });
  await C.locator('[data-el=PC-MOREBTN]').click(); await C.locator('[data-el=PC-POP] button', { hasText: 'Reset filters' }).click(); await C.locator('[data-el=PC-MOREBTN]').click(); await C.waitForTimeout(600);
  const sec = 'Financial Services';
  await A.locator(`[data-el=M2-B1] .lf-tm-band.is-click[title^="${sec} "]`).click(); await C.locator(`[data-el=PC-BLOCK][data-block="${sec}"] button.pc-bt`).click(); await C.waitForTimeout(600);
  await cmpMap('drilled into Financial Services ', '1D');
  // a clean industry tile opens the same level the classic tile opens
  const indC = (await C.$$eval('[data-el=PC-TM] .pc-tile.is-industry', (e) => e.map((x) => x.getAttribute('aria-label')))).find(Boolean);
  if (indC) { await C.locator(`[data-el=PC-TM] .pc-tile[aria-label="${indC}"]`).click(); await A.locator(`[data-el=M2-B1] .lf-tm-tile[aria-label="${indC}"]`).click(); await C.waitForTimeout(600); await cmpMap('drilled into an industry ', '1D');
    check((await C.locator('[data-el=PC-TAILWIND]').count()) === (await A.locator('[data-el=M2-B1] .rd-tw').count()) && (await attr(C, '[data-el=PC-TAILWIND]', 'aria-label')) === (await attr(A, '[data-el=M2-B1] .rd-tw', 'aria-label')), 'industry level: tailwind reading = classic');
    await C.locator('[data-el=PC-TM] .pc-open').click(); await C.waitForTimeout(600); await A.locator('[data-el=M2-B1] .lf-tm-band.is-click').first().click(); await A.waitForTimeout(600);
    check((await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === (await attr(A, '.np-scrim [role=dialog]', 'aria-label')) && await C.locator('.np-scrim [role=dialog]').count() === 1, 'industry level: "open the industry panel" opens the same drawer as the classic band');
    await C.keyboard.press('Escape'); await A.keyboard.press('Escape'); await C.waitForTimeout(300); }
  await C.keyboard.press('Escape'); await C.keyboard.press('Escape'); await A.keyboard.press('Escape'); await A.keyboard.press('Escape'); await C.waitForTimeout(400);
  check(!/›/.test(await txt(C, '[data-el=PC-CRUMBS]')), 'Escape walks back to all sectors');

  // ---- names open what the classic opens
  const ind0 = sA[0][0];
  await C.locator(`[data-el=PC-SLOPE] .pc-sl-name[data-group-btn="${ind0}"]`).click(); await C.waitForTimeout(600);
  check((await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === ind0, 'an industry name in the slope chart opens its industry drawer'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  check(await C.locator('.np-scrim').count() === 0, 'Escape closes the drawer');
  await C.locator('[data-el=PC-ROT] .pc-rlab').first().click(); await C.waitForTimeout(600);
  check(/›/.test(await txt(C, '[data-el=PC-CRUMBS]')) && (await txt(C, '[data-el=PC-CRUMBS]')).includes(await attr(C, '[data-el=PC-ROT] .pc-rlab', 'data-label-for')), 'a sector label in the rotation map drills the treemap into that sector'); await C.keyboard.press('Escape'); await C.waitForTimeout(300);
  const sym = slice.rows.find((r) => !unm(r.ind) && r.adtvCr > 0).s;
  await C.fill('[data-el=PC-CTRL] input', sym); await C.press('[data-el=PC-CTRL] input', 'Enter'); await C.waitForTimeout(800);
  check((await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === sym, 'find box + Enter opens the stock card (same handler)', sym); await C.keyboard.press('Escape'); await C.fill('[data-el=PC-CTRL] input', ''); await C.waitForTimeout(300);
  const mv0 = C.locator('[data-el=PC-MOVES] .pc-move').first(); const mvKind = await mv0.getAttribute('data-kind'), mvName = await mv0.getAttribute('data-name');
  await mv0.locator('button').click(); await C.waitForTimeout(600);
  check(mvKind === 'sector' ? (await txt(C, '[data-el=PC-CRUMBS]')).includes(mvName) : (await attr(C, '.np-scrim [role=dialog]', 'aria-label')) === mvName, 'a phase move opens its sector (drill) or industry (drawer), as classic');
  await C.keyboard.press('Escape'); await C.waitForTimeout(300);

  // ---- page rules
  const Cf = await open('clean');
  for (const el of ['PC-TILES', 'PC-CTRL', 'PC-TMC', 'PC-ROTC', 'PC-SLOPEC', 'PC-PHC', 'PC-MORE']) check(await Cf.locator('main[data-el=PC] [data-el=' + el + ']').count() === 1, 'card ' + el + ' present');
  check(await Cf.locator('main[data-el=PC] .dc-tile').count() === 6, 'six tiles');
  const old = await Cf.$$eval('main[data-el=PC] *', (e) => e.filter((x) => !x.closest('[data-el=PC-MORE]') && /(^|\s)(mp2-|mp-|mm-|m2-|t2-|sr-|sm-|lf-|viz-|tex-|rd-)/.test(x.getAttribute('class') || '')).map((x) => x.getAttribute('class')));
  check(old.length === 0, 'no old class (mp2-, mp-, mm-, m2-, t2-, sr-, sm-, lf-, viz-, tex-, rd-) outside the explain card', old.slice(0, 5));
  const face = await Cf.evaluate(() => {
    const main = document.querySelector('main[data-el=PC]'), out = [];
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement, s = t.textContent.replace(/\s+/g, ' ').trim(); if (!s || !el || el.closest('title,option')) continue; const d = el.closest('details:not([open])'); if (d && !d.querySelector(':scope > summary').contains(el)) continue; const cs = getComputedStyle(el); if (cs.display === 'none' || !el.getClientRects().length) continue;
      const box = el.closest('.dc-tile, .dc-card, .dc-head, .fz-top, .pc-ctrl');
      out.push({ s, fs: parseFloat(cs.fontSize), ff: cs.fontFamily, more: !!el.closest('[data-el=PC-MORE]'), share: !!el.closest('[data-share]'), ctx: box ? box.textContent.replace(/\s+/g, ' ') : '' }); }
    return out;
  });
  check(face.length > 100 && face.every((x) => x.fs >= 12), 'every word on the face is 12 px or larger', face.filter((x) => x.fs < 12).slice(0, 5));
  const mono = face.filter((x) => !x.more && /mono|courier|plex mono|jetbrains/i.test(x.ff));
  check(mono.length === 0, 'no monospace type outside the explain card', mono.slice(0, 5).map((x) => [x.s, x.ff]));
  const banned = face.filter((x) => /too few|UNTESTED|R-multiple|dip-buy|n too small|\b(adtvCr|rel20|rel5|rk5|rk20|phWk|idx|turnoverCr|n500r|netBreadth|breadthPct)\b/.test(x.s));
  check(banned.length === 0, 'no banned words or field names on the face', banned.slice(0, 5));
  const noWin = face.filter((x) => !x.more && /\d%|\d+ of \d+|\d+ in 100/.test(x.s) && !/today|session|day|week|month|tonight|\b\d+[DM]\b/.test(x.ctx));
  check(noWin.length === 0, 'every percentage and "N of M" has its time window in words in its card', noWin.slice(0, 5).map((x) => [x.s, x.ctx.slice(0, 80)]));
  const counts = new Map(); for (const x of face) if (x.s.length >= 12 && !x.share) counts.set(x.s, (counts.get(x.s) || 0) + 1);
  const dup = [...counts].filter(([, n]) => n > 1);
  check(dup.length === 0, 'repeated text of 12+ characters carries data-share="label"', dup.slice(0, 5));
  const nb = await Cf.$$eval('main[data-el=PC] [data-group-btn], main[data-el=PC] .pc-tile, main[data-el=PC] .pc-rdot', (e) => e.filter((x) => x.tagName !== 'BUTTON' && x.getAttribute('role') !== 'button').length);
  check(nb === 0 && await Cf.locator('main[data-el=PC] [data-el=PC-SLOPE] [data-group-btn]').count() === 8, 'sector, industry and stock names on the face are buttons');
  check(await Cf.locator('main[data-el=PC] svg circle').count() > 10 && await Cf.locator('main[data-el=PC] .pc-tile').count() > 20, 'every card draws a chart (treemap, quadrant, slope, phase bars)');
  const P = await open('clean', 390); const ov = await P.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  check(ov[0] <= ov[1], 'no horizontal overflow at 390', ov);
  check(await P.locator('[data-el=PC-RIBBON] i').count() === 120 && await P.locator('[data-el=PC-ROT] .pc-rdot').count() === dA.length && await P.locator('[data-el=PC-SLOPE] g.pc-sl').count() === 8, '390: full ribbon, every sector dot and all eight climbers kept');
  check(J(await P.$$eval('[data-el=PC-BLOCK]', (e) => e.map((x) => x.dataset.block))) === J(['All sectors']), '390: treemap shows sector boxes only, like classic');
  const A390 = await open('classic', 390);
  const mv390 = await A390.$$eval('[data-el=M2-PH] .m2-move', (e) => e.map((x) => x.title)), mvC390 = await P.$$eval('[data-el=PC-MOVES] .pc-move', (e) => e.map((x) => x.title));
  check(mv390.length === 4 && J(mv390) === J(mvC390.slice(0, 4)), '390: the classic face\'s 4 phase moves come first');
  const bA390 = (await A390.$$eval('[data-el=M2-B1] .lf-tm-band', (e) => e.map((x) => x.title))), bC390 = await P.$$eval('[data-el=PC-BLOCK] .pc-bh', (e) => e.map((x) => x.dataset.headTitle));
  check(J(bA390) === J(bC390), '390: the sector-box band (total money) = classic', [bA390, bC390]);

  // ---- missing payloads: plain sentences, no page error
  for (const [file, sel, re] of [['today_slice.json', '[data-el=M2-NODATA]', /could not load/], ['mood_calendar.json', '[data-el=PC-RIBBON-NONE]', /Mood history not built yet/]]) {
    const n0 = errs.length; const pm = await open('clean', 1600, (p) => p.route(`**/${file}*`, (r) => r.abort()));
    const t = await txt(pm, sel);
    check(re.test(t) && errs.length === n0 && (await pm.locator('main[data-el=PC]').count()) === 1 && (await pm.locator('.t2-root, main.m2').count()) === 0, `missing ${file}: plain sentence in the clean page, no page error`, t.slice(0, 100));
  }

  check(errs.length === 0, 'no page error', errs);
  console.log(pass + ' of ' + (pass + fail) + ' PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
