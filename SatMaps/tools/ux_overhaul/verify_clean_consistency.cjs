// Clean look, consistency (13 Nov 2026): the thirteen clean screens were built by thirteen builders. This script measures whether they read
// as ONE product, in light and dark, at 1600 and 390, and fails on every drift it finds. It changes nothing and writes nothing unless asked.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_clean_consistency.cjs
// Options: CONSIST_ROUTES=desk,map  CONSIST_THEMES=dark  CONSIST_WIDTHS=390  (narrow a run)
//          CONSIST_SHEET=<dir>  also save the top 1000 px of every screen at 1600 and a contact sheet per theme (sheet_light.png, sheet_dark.png)
//          CONSIST_DUMP=<file>  write every face text and measurement as JSON (for the terminology table)
//
// Categories (each FAIL line starts with one):
//  [skeleton]  one main.dc; one h1 with the same size, weight and colour on every screen; a meta line; 4-6 tiles sharing one tile family
//              (padding, label size, value size); cards sharing one card family (padding, radius, title size); one gap between cards;
//              "Explain this screen" is the last card (DESK reported, not failed)
//  [mood]      the 120-session mood strip sits in the header, drawn by the shared kit component (data-kit="mood-strip"), with the same legend
//              words and the same rule for today's cell (today = the large-cap mood, tonight_mood.mood; the classic majority)
//  [words]     banned words / status codes / raw field names on the face (outside the explain card and hovers); one name per concept
//  [colour]    hues other than teal / amber / grey / ink; blue outside the brand mark and [data-act]; good/bad roles swapped
//  [contrast]  text vs its effective background >= 4.5:1 (3:1 at 18 px+, or bold 14 px+); chart strokes and candles visible (>= 1.3:1 / 2:1)
//  [dark]      in dark: no light surface (white card, light tint) and no near-black text left from the light theme
//  [phone]     no horizontal page overflow; no text clipped without an ellipsis, and every ellipsis has a hover
//  [font]      rendered text >= 12 px (svg text measured after its viewBox scale)
//  [focus]     every keyboard-reachable control shows a visible change when focused by keyboard
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const DATA = path.resolve(__dirname, '..', '..', 'web', 'public', 'data');
const ALL = ['desk', 'tonight', 'market', 'today', 'map', 'radar', 'command', 'flow', 'ep', 'ipo', 'setups', 'holdings', 'lab'];
const ROUTES = process.env.CONSIST_ROUTES ? process.env.CONSIST_ROUTES.split(',') : ALL;
/* DESK opens on one tab of four; "desk-all" also measures every DESK card (the "Everything" tab) for colour, contrast, dark, font and phone.
   It is left out of the across-screen comparisons and the terminology table (it is the same screen). */
const EXTRA = process.env.CONSIST_ROUTES ? [] : ['desk-all'];
const urlOf = (r) => (r === 'desk-all' ? '/?desk=clean&deskTab=all#desk' : '/?desk=clean#' + r);
const THEMES = process.env.CONSIST_THEMES ? process.env.CONSIST_THEMES.split(',') : ['light', 'dark'];
const WIDTHS = process.env.CONSIST_WIDTHS ? process.env.CONSIST_WIDTHS.split(',').map(Number) : [1600, 390];
const SHEET = process.env.CONSIST_SHEET || '';
const DUMP = process.env.CONSIST_DUMP || '';
const strip = JSON.parse(fs.readFileSync(path.join(DATA, 'decision_strip.json'), 'utf8'));
const LARGE_MOOD = (strip.tonight_mood && strip.tonight_mood.mood) || null;

let pass = 0; const fails = []; const infos = [];
const check = (ok, cat, name, info) => { if (ok) { pass++; return; } fails.push({ cat, line: `FAIL  [${cat}] ${name}${info === undefined ? '' : '  ' + JSON.stringify(info).slice(0, 700)}` }); };
const info = (s) => infos.push('INFO  ' + s);
const J = (x) => JSON.stringify(x);
const majority = (arr) => { const c = new Map(); arr.forEach((a) => c.set(a, (c.get(a) || 0) + 1)); return [...c.entries()].sort((a, b) => b[1] - a[1])[0]?.[0]; };

/* banned on a clean face (outside the explain card and hovers) */
const BANNED = [[/too few/i, 'too few'], [/\bUNTESTED\b/, 'UNTESTED'], [/R-multiple/i, 'R-multiple'], [/dip-buy/i, 'dip-buy'], [/n too small/i, 'n too small'], [/\bRRG\b/, 'RRG'], [/\bpresence\b/i, 'presence']];
const CODES = ['ACTIVE', 'APPROVED', 'ARMED', 'AWAKENING', 'BLOCKED', 'BORROWED', 'BROKE', 'BROKEN', 'BUILDING', 'CONTRADICTED', 'COOLING', 'COILING', 'DEFENSIVE', 'DETERIORATION', 'DORMANT', 'EASING',
  'ELEVATED', 'EMERGING', 'EXPANDING', 'CONTRACTING', 'CHOPPY', 'EXPERIMENTAL', 'EXPIRED', 'FADING', 'FAILED', 'HELD', 'IGNITED', 'INSUFFICIENT', 'INVALIDATED', 'KEEP', 'LAGGARD', 'LEADING', 'MATURE',
  'MEASURED', 'PARTIAL', 'PILOT', 'PROMISING', 'PROVEN', 'PROVISIONAL', 'QUALIFIED', 'RECLAIMED', 'RECOVERY', 'REJECTED', 'ROTATION', 'SCORED', 'SELECTIVE', 'SPENT', 'STALKING', 'TRIGGERED', 'TRENDING',
  'UNBUYABLE', 'UNPROVEN', 'VETOED', 'BULL', 'BEAR', 'CHOP', 'BOUNCE', 'FLUSH', 'WEAKENING', 'IMPROVING', 'LAGGING'];
const CODE_RE = new RegExp('\\b(' + CODES.join('|') + ')\\b', 'g');
const SNAKE_RE = /\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b/g;
const CAMEL_RE = /\b[a-z]+(?:[A-Z][a-z0-9]+)+\b/g;
/* one concept, one name. Each group: [concept, [[variant label, regex], ...]]. Reported as a table; groups in UNIFIED must use one variant. */
const TERMS = [
  ['market mood words', [['sunny/bumpy/stormy', /\b(sunny|bumpy|stormy)\b/gi], ['rising/choppy/falling', /\b(rising|choppy|falling) market/gi]]],
  ['risk unit', [['R (e.g. +0.4 R)', /[+−-]?\d(?:\.\d+)? ?R\b/g], ['risk unit(s)', /\brisk units?\b/gi], ['times the risk', /times (?:the|your) risk/gi]]],
  ['report card', [['report card', /report cards?/gi], ['scorecard', /score ?cards?/gi], ['grade(d)', /\bgraded?\b/gi]]],
  ['big buyers', [['big buyers', /big[- ]buyers?/gi], ['unusual buying', /unusual buying/gi], ['quiet buying', /quiet buying/gi], ['footprint', /footprints?/gi], ['smart money', /smart money/gi]]],
  ['watch list', [['watch list', /watch list/gi], ['watchlist', /watchlist/gi], ['my list', /\bmy list\b/gi]]],
  ['stop', [['stop', /\bstop\b/gi], ['out below', /out below/gi], ['wrong below', /wrong below/gi], ['stop line', /stop line/gi]]],
  ['buy point', [['trigger', /\btriggers?\b/gi], ['buy point', /buy point/gi], ['buy line', /buy line/gi], ['pivot', /\bpivot\b/gi], ['buy in', /\bbuy in\b/gi]]],
];
const UNIFIED = (process.env.CONSIST_UNIFIED || 'watch list').split(',').filter(Boolean);

/* ---------------- in-page measurement ---------------- */
function measure(args) {
  const { wantFocus } = args;
  const out = { fails: [] };
  const main = document.querySelectorAll('main.dc');
  out.mains = main.length;
  const M = main[0]; if (!M) return out;
  const cs = (e) => getComputedStyle(e);
  const parse = (s) => { if (!s) return null; let m = /rgba?\(([^)]+)\)/.exec(s); if (m) { const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
    m = /color\(srgb ([^)]+)\)/.exec(s); if (m) { const p = m[1].split(/[ /]+/).filter(Boolean).map(Number); return [p[0] * 255, p[1] * 255, p[2] * 255, p.length > 3 ? p[3] : 1]; } return null; };
  const lin = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const lum = (c) => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const over = (top, bot) => { const a = top[3]; return [top[0] * a + bot[0] * (1 - a), top[1] * a + bot[1] * (1 - a), top[2] * a + bot[2] * (1 - a), 1]; };
  const role = (c) => { const [r, g, b] = c.slice(0, 3).map((v) => v / 255); const mx = Math.max(r, g, b), mn = Math.min(r, g, b), ch = mx - mn; if (ch < 0.1) return 'neutral';
    let h; if (mx === r) h = ((g - b) / ch) % 6; else if (mx === g) h = (b - r) / ch + 2; else h = (r - g) / ch + 4; h = (h * 60 + 360) % 360;
    if (h >= 155 && h <= 200) return 'teal'; if (h >= 20 && h <= 50) return 'amber'; if (h > 200 && h <= 260) return 'blue'; if (h < 20 || h > 330) return 'red'; return 'other:' + Math.round(h); };
  const desc = (e) => { const d = e.closest('[data-el]'); const cls = (typeof e.className === 'string' ? e.className : (e.className && e.className.baseVal) || '').trim().split(/\s+/).slice(0, 2).join('.');
    return `${d ? d.dataset.el + ' ' : ''}${e.tagName.toLowerCase()}${cls ? '.' + cls : ''}`; };
  const pageBg = parse(cs(document.body).backgroundColor) || [255, 255, 255, 1];
  /* effective background: ancestors' backgrounds composed; with a point, an ancestor whose box does not hold the point (a label set outside its track) is skipped */
  const solidBg = (e, pt) => { const stack = []; let x = e; while (x && x.nodeType === 1) { if (pt && x !== e) { const r = x.getBoundingClientRect(); if (!(pt[0] >= r.left && pt[0] <= r.right && pt[1] >= r.top && pt[1] <= r.bottom)) { x = x.parentElement; continue; } }
      const s = cs(x); if (s.backgroundImage && s.backgroundImage !== 'none' && !/url\(/.test(s.backgroundImage)) return null; const c = parse(s.backgroundColor); if (c && c[3] > 0) { stack.push(c); if (c[3] >= 1) break; } x = x.parentElement; }
    let base = stack.length && stack[stack.length - 1][3] >= 1 ? stack.pop() : pageBg; while (stack.length) base = over(stack.pop(), base); return base; };
  const opac = (e) => { let o = 1, x = e; while (x && x.nodeType === 1) { o *= Number(cs(x).opacity); x = x.parentElement; } return o; };
  const vis = (e) => { if (!e.checkVisibility || !e.checkVisibility({ checkOpacity: false, checkVisibilityCSS: true })) return false; const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  /* the explain card (last card titled "Explain this screen") is exempt from the words check */
  const cards = [...M.querySelectorAll('.dc-card')];
  const explain = cards.filter((c) => /^Explain this screen/.test((c.querySelector('h2') || {}).textContent || ''));
  const inExplain = (n) => explain.some((c) => c.contains(n));
  /* skeleton */
  const h1 = [...M.querySelectorAll('h1')].filter(vis); out.h1 = h1.map((h) => { const s = cs(h); return { fs: s.fontSize, fw: s.fontWeight, color: s.color, ls: s.letterSpacing, text: h.textContent.trim() }; });
  const head = M.querySelector('.dc-head');
  out.meta = !!(head && head.querySelector('.dc-meta'));
  const tilesBox = M.querySelector('.dc-tiles'); const tiles = tilesBox ? [...tilesBox.children].filter((t) => t.classList.contains('dc-tile') && vis(t)) : [];
  out.tiles = tiles.map((t) => { const s = cs(t), l = t.querySelector('.dc-tile-l'), v = t.querySelector('.dc-tile-v'); return { el: t.dataset.el, sig: [s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft, s.borderTopWidth, l ? cs(l).fontSize : '-', v ? cs(v).fontSize : '-', v ? cs(v).fontWeight : '-'].join(' '), h: Math.round(t.getBoundingClientRect().height) }; });
  out.tileGap = tilesBox ? cs(tilesBox).columnGap + '/' + cs(tilesBox).rowGap : null;
  const grid = M.querySelector('.dc-grid'); out.gridGap = grid ? cs(grid).columnGap + '/' + cs(grid).rowGap : null;
  const topCards = cards.filter((c) => vis(c) && !c.parentElement.closest('.dc-card'));
  out.cards = topCards.map((c) => { const s = cs(c), h2 = c.querySelector(':scope > .dc-card-h h2, :scope > header h2, h2'); return { el: c.dataset.el, sig: [s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft, s.borderTopLeftRadius, h2 ? cs(h2).fontSize : '-', h2 ? cs(h2).fontWeight : '-', s.backgroundColor].join(' '), title: h2 ? h2.textContent.trim().slice(0, 60) : '' }; });
  const lastCard = topCards[topCards.length - 1]; out.lastCard = lastCard ? { el: lastCard.dataset.el, title: ((lastCard.querySelector('h2') || {}).textContent || '').trim().slice(0, 60) } : null;
  /* mood strip */
  const kit = head ? head.querySelector('[data-kit="mood-strip"]') : null;
  const anyStrip = head ? head.querySelector('[role="img"][data-n]') : null;
  const sEl = kit || anyStrip;
  out.strip = { inHead: !!sEl, shared: !!kit, size: kit ? kit.dataset.size || 'small' : null };
  if (sEl) { const box = kit || sEl.parentElement; const rib = kit ? kit.querySelector('[role="img"][data-n]') : sEl; const cells = rib ? [...rib.children].filter((i) => i.tagName === 'I') : [];
    const today = cells.find((i) => i.classList.contains('is-today'));
    const lg = box.querySelector('.dc-legend, [data-kit-legend]');
    out.strip.n = cells.length; out.strip.todayLast = !!today && cells[cells.length - 1] === today;
    out.strip.todayMood = today ? today.dataset.mood || ((/is-(sunny|bumpy|stormy)/.exec(today.className) || [])[1]) || '' : null;
    out.strip.legend = lg ? [...lg.querySelectorAll('span')].map((x) => x.textContent.trim()).filter(Boolean).join(' | ') : null; }
  else { const elsewhere = M.querySelector('.dc-ribbon, .mc-ribbon'); out.strip.elsewhere = elsewhere ? desc(elsewhere) : null; }
  /* walk every visible element once */
  const els = [...M.querySelectorAll('*')];
  const faceText = []; const colourHits = new Map(); const swapped = []; const contrast = []; const small = []; const clipped = []; const strokes = []; const themeCand = {}; const keyCount = new Map();
  const isDark = document.documentElement.dataset.theme === 'dark';
  const addColour = (e, prop, c) => { if (!c || c[3] === 0) return; const r = role(c); if (r === 'neutral' || r === 'teal' || r === 'amber') return;
    if (r === 'blue' && (e.closest('[data-act]') || e.closest('.brand, .sn-mark, .sm-brand'))) return;
    const k = `${r} ${prop} rgb(${c.slice(0, 3).map(Math.round).join(',')})`; const v = colourHits.get(k) || { n: 0, at: new Set() }; v.n++; if (v.at.size < 4) v.at.add(desc(e)); colourHits.set(k, v); };
  for (const e of els) {
    if (!vis(e) || e.closest('defs, clipPath, mask')) continue;
    const s = cs(e); const svg = e instanceof SVGElement; const tag = e.tagName.toLowerCase();
    const directText = [...e.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).map((n) => n.textContent.trim()).join(' ');
    /* colours */
    if (directText) addColour(e, 'text', parse(svg ? s.fill : s.color));
    if (!svg) { addColour(e, 'background', parse(s.backgroundColor)); for (const side of ['Top', 'Left', 'Bottom', 'Right']) if (parseFloat(s['border' + side + 'Width']) > 0 && s['border' + side + 'Style'] !== 'none') addColour(e, 'border', parse(s['border' + side + 'Color'])); }
    else if (tag !== 'svg' && tag !== 'g') { if (s.fill !== 'none') addColour(e, 'fill', parse(s.fill)); if (s.stroke !== 'none' && parseFloat(s.strokeWidth) > 0) addColour(e, 'stroke', parse(s.stroke)); }
    /* swapped roles: the class names a role, the colour shows the other */
    const cn = typeof e.className === 'string' ? e.className : (e.className && e.className.baseVal) || '';
    const good = /\bis-(up|teal|good|works|rising|sunny|won|fired|tail)\b/.test(cn), bad = /\bis-(dn|down|amber|falling|stormy|lost|late|neg|head)\b/.test(cn);
    if (good || bad) { const c = parse(directText ? (svg ? s.fill : s.color) : svg ? (s.fill !== 'none' ? s.fill : s.stroke) : s.backgroundColor !== 'rgba(0, 0, 0, 0)' ? s.backgroundColor : s.borderTopColor); const r = c && c[3] > 0 ? role(c) : null;
      if ((good && r === 'amber') || (bad && r === 'teal')) swapped.push(`${desc(e)} is ${good ? 'good' : 'bad'} but drawn ${r}`); }
    /* light surfaces / tints / near-black text, keyed by position; a fault in dark only when the light theme drew the very same value (hard-coded) */
    { const d0 = e.closest('[data-el]'); const kb = (d0 ? d0.dataset.el : '') + '|' + desc(e).split(' ').pop(); const ord = (keyCount.get(kb) || 0); keyCount.set(kb, ord + 1); const key = kb + '#' + ord;
      if (!svg) { const bg = parse(s.backgroundColor); const r = e.getBoundingClientRect();
        if (bg && bg[3] >= 0.3 && lum(bg) > 0.45 && r.width * r.height > 400 && !e.closest('[data-act]')) themeCand[key + ' bg'] = `${desc(e)} light background ${s.backgroundColor}`;
        if (bg && bg[3] > 0 && bg[3] < 0.3 && lum(bg) > 0.6 && r.width * r.height > 400) themeCand[key + ' tint'] = `${desc(e)} light tint ${s.backgroundColor}`;
        const tc = parse(s.color); if (directText && tc && tc[3] > 0 && lum(tc) < 0.05) themeCand[key + ' text'] = `${desc(e)} near-black text ${s.color}`; }
      else if ((tag === 'rect' || tag === 'path' || tag === 'circle') && s.fill !== 'none') { const f = parse(s.fill); const bb = e.getBoundingClientRect(); if (f && f[3] * Number(s.fillOpacity) * opac(e) >= 0.5 && lum(f) > 0.6 && bb.width * bb.height > 80) themeCand[key + ' fill'] = `${desc(e)} light fill ${s.fill}`; }
      else if (tag === 'text') { const f = parse(s.fill); if (f && lum(f) < 0.05) themeCand[key + ' text'] = `${desc(e)} near-black svg text ${s.fill}`; } }
    /* chart strokes and candles visible */
    if (svg && (tag === 'line' || tag === 'polyline' || (tag === 'path' && s.fill === 'none')) && s.stroke !== 'none' && parseFloat(s.strokeWidth) > 0) {
      const c = parse(s.stroke), bg = solidBg(e.ownerSVGElement || e); if (c && bg) { const a = c[3] * Number(s.strokeOpacity) * opac(e); const eff = over([c[0], c[1], c[2], a], bg); const rr = ratio(eff, bg); if (rr < 1.3) strokes.push(`${desc(e)} stroke ${rr.toFixed(2)}:1`); } }
    if (svg && tag === 'rect' && e.parentElement && /\bis-(up|dn|down)\b/.test(e.parentElement.getAttribute('class') || '') && e.closest('[class*="cdl"], [class*="candle"]')) { const c = parse(s.fill), bg = solidBg(e.ownerSVGElement); if (c && bg) { const eff = over([c[0], c[1], c[2], c[3] * Number(s.fillOpacity) * opac(e)], bg); const rr = ratio(eff, bg); if (rr < 2) strokes.push(`${desc(e)} candle ${rr.toFixed(2)}:1`); } }
    if (!directText) continue;
    if (!inExplain(e)) faceText.push(directText);
    /* rendered font size */
    let fs = parseFloat(s.fontSize); if (svg && e.getScreenCTM) { const m = e.getScreenCTM(); if (m) fs *= Math.hypot(m.a, m.b); }
    if (fs < 11.95) small.push(`${desc(e)} ${fs.toFixed(1)}px "${directText.slice(0, 30)}"`);
    /* contrast */
    const fg = parse(svg ? s.fill : s.color); if (fg && fg[3] > 0) {
      let bg = null;
      if (svg) { const r = e.getBoundingClientRect(); const st = document.elementsFromPoint(r.left + r.width / 2, r.top + r.height / 2); const i = st.indexOf(e); const below = (i >= 0 ? st.slice(i + 1) : st).filter((x) => x !== e && !(x.tagName.toLowerCase() === 'text') && !x.contains(e));
        let acc = []; for (const x of below) { if (x instanceof SVGElement && x.tagName.toLowerCase() !== 'svg' && x.tagName.toLowerCase() !== 'g') { if (!/^(rect|circle|ellipse|polygon|path)$/.test(x.tagName.toLowerCase())) continue;   /* a line never paints its fill */ const xs = cs(x); const f = parse(xs.fill); if (f && xs.fill !== 'none' && f[3] > 0) { acc.push([f[0], f[1], f[2], f[3] * Number(xs.fillOpacity) * opac(x)]); if (acc[acc.length - 1][3] >= 0.99) break; } } else if (!(x instanceof SVGElement)) { const b0 = solidBg(x); if (b0) { bg = b0; } break; } }
        if (!bg) bg = solidBg(e.ownerSVGElement || e.parentElement); if (bg) { for (let k = acc.length - 1; k >= 0; k--) bg = over(acc[k], bg); } }
      else { const r = e.getBoundingClientRect(); bg = solidBg(e, [r.left + r.width / 2, r.top + r.height / 2]); }
      /* an svg label with a halo (paint-order: stroke, 2 px+) is read against its halo */
      if (svg && bg && /^stroke/.test(s.paintOrder || '') && s.stroke !== 'none' && parseFloat(s.strokeWidth) >= 2) { const h = parse(s.stroke); if (h && h[3] > 0) bg = over(h, bg); }
      if (bg) { const o = opac(e) * (svg ? Number(s.fillOpacity) : 1); const eff = over([fg[0], fg[1], fg[2], fg[3] * o], bg); const rr = ratio(eff, bg); const fw = Number(s.fontWeight) || 400; const need = fs >= 18 || (fw >= 700 && fs >= 14) ? 3 : 4.5;
        if (rr < need - 0.005) contrast.push(`${desc(e)} ${rr.toFixed(2)}:1 < ${need} (${fs.toFixed(0)}px ${fw}) "${directText.slice(0, 32)}" fg rgb(${eff.slice(0, 3).map(Math.round)}) bg rgb(${bg.slice(0, 3).map(Math.round)})`); } }
    /* clipped text */
    if (!svg && (s.overflowX === 'hidden' || s.overflowX === 'clip' || s.textOverflow === 'ellipsis') && e.scrollWidth > e.clientWidth + 1) {
      if (s.textOverflow !== 'ellipsis') clipped.push(`${desc(e)} clipped without an ellipsis "${directText.slice(0, 30)}"`);
      else if (!e.closest('[title], [aria-label], [data-tip]') && !e.hasAttribute('title')) clipped.push(`${desc(e)} ellipsis without a hover "${directText.slice(0, 30)}"`); }
  }
  out.faceText = faceText.join(' \n ');
  out.colour = [...colourHits.entries()].map(([k, v]) => `${k} x${v.n} at ${[...v.at].join('; ')}`);
  out.swapped = swapped; out.contrast = contrast; out.themeCand = themeCand; out.small = small; out.clipped = clipped; out.strokes = strokes;
  out.overflow = [document.documentElement.scrollWidth, window.innerWidth];
  out.focusables = wantFocus ? [...M.querySelectorAll('button, a[href], input, select, textarea, summary, [tabindex]:not([tabindex="-1"])')].filter((e) => vis(e) && !e.closest('[inert]') && !e.disabled).length : 0;
  return out;
}

/* focus: tab once for keyboard modality, then focus each control and compare its look (and its first descendants') before and after */
async function focusCheck(p) {
  await p.keyboard.press('Tab');
  return p.evaluate(() => {
    const M = document.querySelector('main.dc'); if (!M) return [];
    const vis = (e) => { if (!e.checkVisibility || !e.checkVisibility({ checkOpacity: false, checkVisibilityCSS: true })) return false; const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
    const list = [...M.querySelectorAll('button, a[href], input, select, textarea, summary, [tabindex]:not([tabindex="-1"])')].filter((e) => vis(e) && !e.disabled);
    const look = (e) => { const xs = [e, ...[...e.querySelectorAll('*')].slice(0, 4)]; return xs.map((x) => { const s = getComputedStyle(x); return [s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0 ? s.outlineStyle + s.outlineWidth + s.outlineColor : '', s.boxShadow, s.backgroundColor, s.borderTopColor, s.stroke, s.strokeWidth, s.textDecorationLine, s.fill].join('|'); }).join('#'); };
    const bad = []; const seen = new Set();
    for (const e of list.slice(0, 260)) {
      const before = look(e); e.focus({ preventScroll: true }); const fv = e.matches(':focus-visible'); const after = look(e); e.blur();
      if (!fv || before === after) { const d = e.closest('[data-el]'); const k = (d ? d.dataset.el + ' ' : '') + e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/)[0] : (e.className && e.className.baseVal ? '.' + e.className.baseVal.trim().split(/\s+/)[0] : ''));
        if (!seen.has(k)) { seen.add(k); bad.push(k + (fv ? ' no visible change on focus' : ' not :focus-visible')); } }
    }
    return bad;
  });
}

(async () => {
  const b = await chromium.launch(); const errs = []; const R = {}; const shots = {};
  if (SHEET) fs.mkdirSync(SHEET, { recursive: true });
  for (const theme of THEMES) for (const w of WIDTHS) for (const route of [...ROUTES, ...EXTRA]) {
    const ctx = await b.newContext({ viewport: { width: w, height: 1000 } });
    await ctx.addInitScript((t) => { try { window.localStorage.setItem('satmaps-theme', t); } catch (e) { /* storage blocked */ } }, theme);
    const p = await ctx.newPage(); p.on('pageerror', (e) => errs.push(`${route} ${theme} ${w}: ${String(e).slice(0, 200)}`));
    const key = `${route} ${theme} ${w}`;
    try {
      await p.goto(BASE + urlOf(route), { waitUntil: 'load' });
      await p.waitForSelector('main.dc .dc-tile', { timeout: 90000 });
      await p.waitForLoadState('networkidle', { timeout: 30000 }).catch(() => {});
      await p.waitForTimeout(2500);
      const th = await p.evaluate(() => document.documentElement.dataset.theme || 'light');
      check(th === theme, 'skeleton', `${key}: theme applied`, th);
      if (SHEET && w === 1600 && route !== 'desk-all') { const f = path.join(SHEET, `${route}_${theme}.png`); await p.screenshot({ path: f, clip: { x: 0, y: 0, width: 1600, height: 1000 } }); (shots[theme] = shots[theme] || []).push([route, f]); }
      const m = await p.evaluate(measure, { wantFocus: w === 1600 });
      if (w === 1600) m.focusBad = await focusCheck(p);
      R[key] = m;
    } catch (e) { check(false, 'skeleton', `${key}: page measured`, String(e).slice(0, 200)); }
    await ctx.close();
  }
  /* ---------- per-page assertions ---------- */
  for (const [key, m] of Object.entries(R)) {
    const [route, theme, w] = key.split(' ');
    check(m.mains === 1, 'skeleton', `${key}: one main.dc`, m.mains);
    check((m.h1 || []).length === 1, 'skeleton', `${key}: one h1`, (m.h1 || []).map((h) => h.text));
    check(m.meta, 'skeleton', `${key}: meta line (.dc-meta) in the header`);
    check(m.tiles && m.tiles.length >= 4 && m.tiles.length <= 6, 'skeleton', `${key}: 4 to 6 tiles`, (m.tiles || []).length);
    check(new Set((m.tiles || []).map((t) => t.sig)).size <= 1, 'skeleton', `${key}: every tile in the row shares one family`, [...new Set((m.tiles || []).map((t) => t.sig))]);
    if (route !== 'desk' && route !== 'desk-all') check(m.lastCard && /^Explain this screen/.test(m.lastCard.title), 'skeleton', `${key}: "Explain this screen" is the last card`, m.lastCard);
    else if (theme === 'light' && w === '1600') info(`DESK last card: ${J(m.lastCard)} (DESK has no explain card; its classic blocks sit under "More on the desk")`);
    const s = m.strip || {};
    check(s.inHead, 'mood', `${key}: mood strip in the header`, s.elsewhere ? 'found outside the header: ' + s.elsewhere : 'none');
    check(s.shared, 'mood', `${key}: mood strip drawn by the shared kit component`);
    if (s.inHead) { check(s.n === 120, 'mood', `${key}: strip has 120 sessions`, s.n); check(s.todayLast, 'mood', `${key}: today is the last cell, outlined`);
      check(s.todayMood === LARGE_MOOD, 'mood', `${key}: today's cell = the large-cap mood (classic majority rule)`, [s.todayMood, LARGE_MOOD]); }
    /* words */
    const t = m.faceText || '';
    for (const [re, name] of BANNED) { const hit = t.match(new RegExp(re.source, re.flags.includes('g') ? re.flags : re.flags + 'g')); check(!hit, 'words', `${key}: no "${name}" on the face`, hit ? t.split('\n').filter((l) => re.test(l)).slice(0, 3).map((l) => l.trim().slice(0, 120)) : ''); }
    const codes = [...new Set(t.match(CODE_RE) || [])]; check(!codes.length, 'words', `${key}: no all-caps status code on the face`, codes);
    const raw = [...new Set([...(t.match(SNAKE_RE) || []), ...(t.match(CAMEL_RE) || [])])]; check(!raw.length, 'words', `${key}: no raw field name on the face`, raw.slice(0, 12));
    /* colour */
    check(!(m.colour || []).length, 'colour', `${key}: only teal / amber / grey / ink (blue only on the brand and [data-act])`, m.colour);
    check(!(m.swapped || []).length, 'colour', `${key}: good and bad roles not swapped`, (m.swapped || []).slice(0, 8));
    /* contrast + dark */
    check(!(m.contrast || []).length, 'contrast', `${key}: text contrast (${(m.contrast || []).length} below the bar)`, (m.contrast || []).slice(0, 10));
    check(!(m.strokes || []).length, 'contrast', `${key}: chart strokes and candles visible (${(m.strokes || []).length} too faint)`, (m.strokes || []).slice(0, 8));
    if (theme === 'dark') { const L = (R[`${route} light ${w}`] || {}).themeCand; if (L) { const left = Object.entries(m.themeCand || {}).filter(([k, v]) => L[k] === v).map(([, v]) => v);
      check(!left.length, 'dark', `${key}: no light surface, light tint or near-black text kept from the light theme (${left.length})`, left.slice(0, 10)); } else info(`${key}: dark hard-coded check skipped (no light run at this width)`); }
    /* phone, font, focus */
    if (w === '390') check(m.overflow && m.overflow[0] <= m.overflow[1], 'phone', `${key}: no horizontal page overflow`, m.overflow);
    check(!(m.clipped || []).length, 'phone', `${key}: no text clipped without an ellipsis and a hover`, (m.clipped || []).slice(0, 8));
    check(!(m.small || []).length, 'font', `${key}: rendered text >= 12 px (${(m.small || []).length} smaller)`, (m.small || []).slice(0, 8));
    if (w === '1600') check(!(m.focusBad || []).length, 'focus', `${key}: every control shows focus (${m.focusables} controls)`, (m.focusBad || []).slice(0, 10));
  }
  /* ---------- across screens: one product ---------- */
  for (const theme of THEMES) for (const w of WIDTHS.map(String)) {
    const keys = ROUTES.map((r) => `${r} ${theme} ${w}`).filter((k) => R[k]);
    if (keys.length < 2) continue;
    const cmp = (cat, what, get) => { const vals = keys.map((k) => [k.split(' ')[0], get(R[k])]); const ref = majority(vals.map((v) => J(v[1]))); const off = vals.filter((v) => J(v[1]) !== ref);
      for (const [r, v] of off) check(false, cat, `${r} ${theme} ${w}: ${what} differs from the other screens`, { this: v, most: JSON.parse(ref) }); pass += vals.length - off.length; };
    cmp('skeleton', 'h1 size / weight / colour', (m) => (m.h1 || [])[0] ? [m.h1[0].fs, m.h1[0].fw, m.h1[0].color, m.h1[0].ls] : null);
    cmp('skeleton', 'tile family (padding, top rule, label size, value size, weight)', (m) => (m.tiles || [])[0] ? m.tiles[0].sig : null);
    cmp('skeleton', 'gap between tiles', (m) => m.tileGap);
    cmp('skeleton', 'gap between cards', (m) => m.gridGap);
    cmp('skeleton', 'card family (padding, radius, title size, weight, panel)', (m) => majority((m.cards || []).map((c) => c.sig)) || null);
    for (const k of keys) { const sigs = new Set((R[k].cards || []).map((c) => c.sig)); check(sigs.size <= 1, 'skeleton', `${k}: every card on the screen shares one family`, [...sigs].map((sg) => [sg, (R[k].cards || []).filter((c) => c.sig === sg).map((c) => c.el).slice(0, 4)])); }
    cmp('mood', 'strip legend words', (m) => (m.strip || {}).legend || null);
  }
  /* ---------- terminology table ---------- */
  const lightKeys = ROUTES.map((r) => [r, R[`${r} ${THEMES[0]} ${WIDTHS[0]}`]]).filter(([, m]) => m);
  const table = [];
  for (const [concept, variants] of TERMS) {
    const row = { concept, by: {} };
    for (const [label, re] of variants) { const per = {}; for (const [r, m] of lightKeys) { const n = ((m.faceText || '').match(re) || []).length; if (n) per[r] = n; } if (Object.keys(per).length) row.by[label] = per; }
    table.push(row);
    const used = Object.keys(row.by);
    if (UNIFIED.includes(concept)) check(used.length <= 1, 'words', `one name for "${concept}" across the screens`, row.by);
  }
  info('TERMS (face text, ' + THEMES[0] + ' ' + WIDTHS[0] + '; screen: count):');
  for (const row of table) { info(`  ${row.concept}:`); for (const [label, per] of Object.entries(row.by)) info(`    ${label.padEnd(24)} ${Object.entries(per).map(([r, n]) => `${r} ${n}`).join(', ')}`); }
  check(errs.length === 0, 'skeleton', 'no page error', errs.slice(0, 5));
  /* ---------- contact sheets ---------- */
  if (SHEET) for (const [theme, list] of Object.entries(shots)) {
    const p = await b.newPage({ viewport: { width: 3250, height: 1000 } });
    const imgs = list.map(([r, f]) => `<figure><img src="data:image/png;base64,${fs.readFileSync(f).toString('base64')}"><figcaption>${r}</figcaption></figure>`).join('');
    await p.setContent(`<html><body style="margin:0;background:${theme === 'dark' ? '#000' : '#888'};font:600 16px sans-serif;color:${theme === 'dark' ? '#fff' : '#000'}"><div style="display:grid;grid-template-columns:repeat(5,640px);gap:10px;padding:10px">${imgs}</div><style>figure{margin:0}img{width:640px;height:400px;display:block}figcaption{padding:4px 0}</style></body></html>`);
    await p.waitForTimeout(500); await p.screenshot({ path: path.join(SHEET, `sheet_${theme}.png`), fullPage: true }); await p.close();
  }
  if (DUMP) fs.writeFileSync(DUMP, JSON.stringify(R, null, 1));
  const cats = {}; for (const f of fails) cats[f.cat] = (cats[f.cat] || 0) + 1;
  for (const f of fails) console.log(f.line);
  for (const l of infos) console.log(l);
  console.log('BY CATEGORY ' + J(cats));
  console.log(`${pass} of ${pass + fails.length} PASS`);
  await b.close(); process.exit(fails.length ? 1 : 0);
})();
