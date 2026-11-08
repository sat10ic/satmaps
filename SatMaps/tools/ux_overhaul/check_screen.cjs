// UX overhaul screen checker. Report, not gate: always exits 0 (exit 2 only on bad usage).
// Usage: node tools/ux_overhaul/check_screen.cjs <route> [--round N] [--base http://127.0.0.1:5197]
const { chromium } = require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const { coherenceChecks } = require('./coherence_checks.cjs');

const SAT_ROOT = path.resolve(__dirname, '..', '..');
const OUT_ROOT = path.join(SAT_ROOT, 'design', 'screens', 'overhaul');
const EXE = 'C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe';
// Blue token: --signal in web/src/theme/tokens.css:21 (light #1f3bff); dark variant #5a78ff at tokens.css:70 (dark theme block).
const BLUE_TOKEN_FILE = 'web/src/theme/tokens.css';

// ---- args
const argv = process.argv.slice(2);
let route = null, round = 0, base = 'http://127.0.0.1:5197', cdp = null, openSel = null, outName = null; // --open <selector>: click it after load (e.g. a stock card), --dir <name>: output folder
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--cdp') cdp = String(argv[++i]);
  else if (a === '--open') openSel = String(argv[++i]);
  else if (a === '--dir') outName = String(argv[++i]);
  else if (a === '--round') round = Number(argv[++i]);
  else if (a === '--base') base = String(argv[++i] || '');
  else if (!route) route = a;
}
if (!route || !/^[a-z0-9-]+$/i.test(route) || !Number.isInteger(round) || round < 0) {
  console.error('usage: node tools/ux_overhaul/check_screen.cjs <route> [--round N] [--base URL]');
  process.exit(2);
}
base = base.replace(/\/+$/, '');
const dir = path.join(OUT_ROOT, outName || route);
const P = `r${round}`;
const files = {
  viewport: path.join(dir, `${P}_1600.png`),
  full: path.join(dir, `${P}_1600_full.png`),
  half: path.join(dir, `${P}_1600_half.png`),
  mobile: path.join(dir, `${P}_390.png`),
  check: path.join(dir, `${P}_check.json`),
};

// ---- jargon list: LEFT column of UI_OVERHAUL_SPEC §3 + regexes from the owner brief
const JARGON = [
  ['raw signal id', /\b[A-Z0-9]+(?:_[A-Z0-9]+){2,}\b/],
  ['PROVEN', /\bPROVEN\b/], ['NOT YET PROVEN', /NOT YET PROVEN/], ['PROMISING-IN-STATE', /PROMISING-IN-STATE/],
  ['WEAK-IN-STATE', /WEAK-IN-STATE/], ['IN-STATE', /IN-STATE/], ['UNPROVEN', /\bUNPROVEN\b/],
  ['INSUFFICIENT-N', /INSUFFICIENT-N/], ['CONTRADICTED', /CONTRADICTED/], ['ATTENTION-ONLY', /ATTENTION-ONLY/],
  ['WATCH LIST', /WATCH LIST/], ['UNDER_TEST', /UNDER_TEST/], ['STUDIED, NOT LIVE', /STUDIED, NOT LIVE/],
  ['UNTESTED', /\bUNTESTED\b/], ['FAILED · HISTORY STUDY / LIVE', /FAILED\s*\S{0,3}\s*(HISTORY STUDY|LIVE)/],
  ['ARMED · UNTESTED', /ARMED\s*\S{0,3}\s*UNTESTED/], ['STAND ASIDE', /STAND ASIDE/], ['PILOT 0.25x', /PILOT\s*0\.25/],
  ['EXPANDING', /\bEXPANDING\b/], ['day N after flush', /\bday \d+ after flush\b/], ['bounce', /\bbounce\b/],
  ['STRIKE', /\bSTRIKE\b/], ['strike day', /strike day/i], ['sizes x0.5', /\u00d70\.5|x0\.5\b/],
  ['in 100 rising', /in 100 rising/i], ['strong is 60+', /strong is 60\+/i], ['ADR', /\bADR\b/],
  ['R-multiple', /(^|[\s(+\-\u2212])[+\-\u2212]?\d+(\.\d+)?R\b/], ['mean R', /\bmean R\b/], ['R-bucket', /\bR\d{2}\b/],
  ['n count', /\bn\s?=?\s?\d+\b/], ['(n N)', /\(n \d+\)/], ['too few', /\btoo few\b/i], ['CI', /\bCI\b/],
  ['bootstrap', /bootstrap/i], ['HAC', /\bHAC\b/], ['BH q', /\bBH q\b/], ['FDR', /\bFDR\b/],
  ['D-horizon', /\bD\d{1,2}\b(?! Nov)/], ['router', /\brouter\b/i], ['chop', /\bchop\b/i],
  ['CHOPPY/TRENDING', /\b(CHOPPY|TRENDING)\b/], ['LEGACY/V1', /LEGACY|V1\b/], ['W3', /\bW3\b/], ['dip-buy', /dip-buy/i],
  ['PCA', /\bPCA\b/], ['PC1', /\bPC1\b/], ['GARCH', /\bGARCH\b/], ['realised/realized vol', /realised vol|realized vol/i],
  ['VWAP', /\b[DA]?VWAP\b/], ['dvz', /\bdvz\b/i], ['delivery z', /delivery z\b/i], ['turnover z', /turnover z\b/i],
  ['RS rank', /\bRS\s?\d+\b|\bRS rank\b/], ['ER', /\bER\b/], ['efficiency ratio', /efficiency ratio/i],
  ['footprint/presence/in_play', /\b(footprint|presence|in_play)\b/i], ['.json file', /\.json\b/],
  ['built HH:MM', /\bbuilt \d{1,2}:\d{2}\b/], ['Producing:', /Producing:/],
];

// ---- runs inside the page: one walk gathers visible text elements, plus stamps, toggles, blue, ACT
function analyse(routeName) {
  const LAB_RE = /lab(?!el)/i;               // matches lab / lab-x / LabPanel, not "label"
  const ACT_RE = /(^|[-_])act($|[-_])/i;     // matches act, is-act, act-blue, data-act; not action/react/contact
  const isVis = (cs) => cs.visibility !== 'hidden' && cs.visibility !== 'collapse' && cs.opacity !== '0';
  const norm = (s) => (s || '').replace(/\s+/g, ' ').trim();
  function pathOf(el) {
    const parts = []; let e = el;
    while (e && e.nodeType === 1 && e !== document.documentElement && parts.length < 7) {
      let p = e.tagName.toLowerCase();
      if (e.id) { parts.unshift(p + '#' + CSS.escape(e.id)); break; }
      p += (e.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2).map((c) => '.' + CSS.escape(c)).join('');
      const par = e.parentElement;
      if (par) { const same = [...par.children].filter((c) => c.tagName === e.tagName); if (same.length > 1) p += `:nth-of-type(${same.indexOf(e) + 1})`; }
      parts.unshift(p); e = e.parentElement;
    }
    return parts.join(' > ');
  }
  function hasAct(el) {
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      for (const a of e.attributes) {
        if (ACT_RE.test(a.name)) return true;
        if ((a.name === 'class' || a.name.startsWith('data-')) && a.value.split(/\s+/).some((t) => ACT_RE.test(t))) return true;
      }
    }
    return false;
  }
  // 1. walk visible text-bearing elements (skip display:none subtrees, closed <details> bodies)
  const recs = [];
  const stack = [[document.body, false, false]];
  while (stack.length) {
    const [el, hover0, lab0] = stack.pop();
    const cs = getComputedStyle(el);
    if (cs.display === 'none') continue;
    if (['SCRIPT', 'STYLE', 'TEMPLATE', 'NOSCRIPT', 'title', 'desc'].includes(el.tagName)) continue;
    const hover = hover0 || el.hasAttribute('title') || el.hasAttribute('data-hover') || el.matches('[role="tooltip"], .hover-card');
    const lab = lab0 || LAB_RE.test((el.getAttribute('class') || '') + ' ' + (el.id || ''));
    let txt = '';
    for (const n of el.childNodes) if (n.nodeType === 3) txt += ' ' + n.nodeValue;
    txt = norm(txt);
    if (txt && isVis(cs)) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) recs.push({ t: txt, path: pathOf(el), fs: parseFloat(cs.fontSize), hover, lab, wordPill: !!el.closest(".tn-verdict, .cm-verdict"), dataLabel: !!el.closest("[data-share],.cv-edge,.ipv2-card,.ipv2-row"), tag: el.tagName.toLowerCase() });
    }
    let kids = [...el.children];
    if (el.tagName === 'DETAILS' && !el.open) kids = kids.filter((k) => k.tagName === 'SUMMARY');
    for (let i = kids.length - 1; i >= 0; i--) stack.push([kids[i], hover, lab]);
  }
  // 2. stamps: deepest visible element whose whole text is exactly a dashed stamp
  const STAMPS = ['NOT YET PROVEN', 'UNDER_TEST', 'UNTESTED', 'ATTENTION-ONLY', 'CONTRADICTED', 'STUDIED, NOT LIVE', 'IN-STATE', 'PROMISING-IN-STATE', 'WEAK-IN-STATE'];
  const stamps = [];
  const toggles = [];
  const all = [...document.querySelectorAll('body *')];
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || !isVis(cs) || el.closest('.hover-card, [role=tooltip]') || !el.getClientRects().length) continue;
    const t = norm(el.textContent).toUpperCase();
    if (STAMPS.includes(t) && ![...el.children].some((c) => norm(c.textContent).toUpperCase() === t)) {
      stamps.push({ text: t, path: pathOf(el) });
    }
  }
  // 3. NEW / CLASSIC toggles (buttons)
  for (const el of document.querySelectorAll('button, [role="button"]')) {
    const t = norm(el.textContent);
    if ((t === 'NEW' || t === 'CLASSIC') && getComputedStyle(el).display !== 'none') toggles.push({ label: t, path: pathOf(el) });
  }
  // 4. blue: --signal (light and dark variant), topmost computed matches, no ACT marker
  const probe = (c) => { const p = document.createElement('i'); p.style.color = c; document.body.appendChild(p); const v = getComputedStyle(p).color; p.remove(); return v; };
  const rootSignal = getComputedStyle(document.documentElement).getPropertyValue('--signal').trim();
  const blueLight = probe(rootSignal || '#1f3bff');
  const blueDark = probe('#5a78ff');
  const BLUE = new Set([blueLight, blueDark]);
  const blueOutside = [];
  let blueTotal = 0;
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || !isVis(cs)) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const props = [];
    if (BLUE.has(cs.backgroundColor)) props.push('background');
    if (BLUE.has(cs.fill) && cs.fill !== 'rgb(0, 0, 0)') props.push('fill');
    if (BLUE.has(cs.stroke)) props.push('stroke');
    if (BLUE.has(cs.color) && el.parentElement && !BLUE.has(getComputedStyle(el.parentElement).color)) props.push('text');
    for (const side of ['Top', 'Right', 'Bottom', 'Left']) {
      if (cs['border' + side + 'Style'] !== 'none' && parseFloat(cs['border' + side + 'Width']) > 0 && BLUE.has(cs['border' + side + 'Color'])) { props.push('border'); break; }
    }
    if (!props.length) continue;
    blueTotal++;
    if (!hasAct(el) && !el.closest(".mast .brand, .sm-brand, .sm-nav a.is-selected")) blueOutside.push({ path: pathOf(el), props: [...new Set(props)].join('+'), text: norm(el.textContent).slice(0, 40) });
  }
  return {
    recs, stamps, toggles, blueOutside, blueTotal, blueLight, blueDark, rootSignal,
    sessionDate: (document.querySelector('[data-el="G-DATE"]') || {}).textContent ? document.querySelector('[data-el="G-DATE"]').textContent.trim() : null,
    scrollHeight: document.documentElement.scrollHeight, route: routeName,
  };
}

// ---- runs inside the page at 390 wide
function overflowCheck() {
  const vw = window.innerWidth;
  const flagged = [];
  for (const el of document.querySelectorAll('body *')) {
    const closed = el.closest('details:not([open])');
    if (closed && el !== closed && !closed.querySelector(':scope > summary')?.contains(el)) continue;
    if (el.closest('.hover-card, [role=tooltip]')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (el.scrollWidth > el.clientWidth + 1 || r.right > vw + 1 || r.left < -1) flagged.push(el);
  }
  const pathOf = (el) => {
    const parts = []; let e = el;
    while (e && e.nodeType === 1 && e !== document.documentElement && parts.length < 6) {
      let p = e.tagName.toLowerCase();
      if (e.id) { parts.unshift(p + '#' + CSS.escape(e.id)); break; }
      p += (e.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2).map((c) => '.' + CSS.escape(c)).join('');
      parts.unshift(p); e = e.parentElement;
    }
    return parts.join(' > ');
  };
  const set = new Set(flagged);
  const topmost = flagged.filter((el) => { for (let p = el.parentElement; p; p = p.parentElement) if (set.has(p)) return false; return true; });
  return {
    count: flagged.length, pageScrollWidth: document.documentElement.scrollWidth, innerWidth: vw,
    paths: topmost.slice(0, 10).map(pathOf),
  };
}

const JARGON_RUN = (recs, routeName) => {
  const hits = [];
  for (const r of recs) {
    if (r.hover) continue;
    if (r.lab && routeName !== 'lab') continue;
    for (const [label, re] of JARGON) {
      const g = new RegExp(re.source, re.flags.includes('g') ? re.flags : re.flags + 'g');
      let m;
      while ((m = g.exec(r.t)) !== null) {
        // Canonical coherence vocabulary is body copy, with definitions inline.
        if (label === 'UNTESTED' && /READY, UNTESTED/.test(r.t)) continue;
        if ((label === 'bounce' || label === 'strike day') && ['tonight','market','command','flow','ipo'].includes(routeName)) continue;
        const i = m.index, len = m[0].length;
        hits.push({ phrase: label, match: m[0], snippet: r.t.slice(Math.max(0, i - 40), i + len + 40), selector: r.path });
        if (len === 0) g.lastIndex++;
      }
    }
  }
  return hits;
};

const status = (ok) => (ok ? 'PASS' : 'FAIL');

(async () => {
  fs.mkdirSync(dir, { recursive: true });
  const check = { route, round, base, url: `${base}/#${route}`, generatedAt: new Date().toISOString(), viewport: '1600x1000', outputs: files, notes: [] };
  let browser, ctx;
  try {
    browser = cdp ? await chromium.connectOverCDP(cdp) : await chromium.launch({
      executablePath: EXE, headless: true,
      args: ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-extensions', '--js-flags=--max-old-space-size=128 --max-semi-space-size=2'],
    });
    ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    check.consoleErrors = []; check.pageErrors = [];
    page.on('console', (m) => { if (m.type() === 'error') check.consoleErrors.push(m.text().slice(0, 300)); });
    page.on('pageerror', (e) => check.pageErrors.push(String(e.message || e).slice(0, 300)));
    const settle = async () => {
      try { await page.waitForLoadState('networkidle', { timeout: 30000 }); } catch (e) { check.notes.push('networkidle timeout'); }
      try { await page.waitForFunction(() => !document.body.innerText.includes('Loading the frozen pack'), null, { timeout: 45000 }); }
      catch (e) { check.notes.push('loading indicator still visible after 45 s'); }
      await page.waitForTimeout(1000);
    };
    await page.goto(check.url, { waitUntil: 'load', timeout: 60000 });
    await settle();
    const openIt = async () => { if (!openSel) return; try { await page.locator(openSel).first().click({ timeout: 30000 }); await page.waitForTimeout(2500); check.opened = openSel; } catch (e) { check.notes.push('open failed: ' + String(e.message || e).split('\n')[0].slice(0, 200)); } };
    await openIt();

    // 1600 analysis
    const m = await page.evaluate(analyse, route);
    Object.assign(check, await page.evaluate(coherenceChecks, route));
    check.pageHeight = await page.evaluate(() => document.documentElement.scrollHeight);
    check.contentBottom = await page.evaluate(() => Math.max(0,...[...document.querySelectorAll('.tn-panel,.fl-drawers,.cm-secondary,.ipv2-drawers,.mk-overhaul .sm-footer')].filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect().bottom)));
    check.fitsOneViewport = check.pageHeight <= 1000 && check.contentBottom <= 1000;
    check.sessionDate = m.sessionDate;
    check.blueToken = { name: '--signal', file: BLUE_TOKEN_FILE, line: 21, light: m.rootSignal, darkCompared: '#5a78ff (tokens.css:70)', rgbLight: m.blueLight, rgbDark: m.blueDark };
    check.jargonHits = JARGON_RUN(m.recs, route);
    check.toggles = { count: m.toggles.length, newCount: m.toggles.filter((t) => t.label === 'NEW').length, classicCount: m.toggles.filter((t) => t.label === 'CLASSIC').length, paths: m.toggles.map((t) => t.path) };
    check.stamps = { count: m.stamps.length, items: m.stamps.slice(0, 20) };
    const byFs = [...m.recs].sort((a, b) => a.fs - b.fs);
    const ex = (arr) => arr.slice(0, 10).map((r) => ({ fs: r.fs, text: r.t.slice(0, 60), selector: r.path }));
    check.fontSizes = {
      min: m.recs.length ? byFs[0].fs : null,
      below12: m.recs.filter((r) => r.fs < 12).length,
      below13: m.recs.filter((r) => r.fs < 13).length,
      examplesBelow12: ex(m.recs.filter((r) => r.fs < 12)),
      examplesBelow13: ex(m.recs.filter((r) => r.fs < 13)),
    };
    check.blueOutsideAct = { count: m.blueOutside.length, totalBlueElements: m.blueTotal, items: m.blueOutside.slice(0, 10) };
    const dupMap = new Map();
    for (const r of m.recs) { if (r.hover || r.wordPill || r.dataLabel || r.t.length < 12) continue; dupMap.set(r.t, (dupMap.get(r.t) || 0) + 1); }
    check.duplicateSentences = [...dupMap].filter(([, c]) => c > 1).sort((a, b) => b[1] - a[1]).slice(0, 20).map(([text, count]) => ({ text: text.slice(0, 120), count }));

    // screenshots at 1600: viewport, full page, half scale (800x500 render of the viewport PNG)
    await page.screenshot({ path: files.viewport });
    await page.screenshot({ path: files.full, fullPage: true });
    const b64 = fs.readFileSync(files.viewport).toString('base64');
    const hctx = await browser.newContext({ viewport: { width: 800, height: 500 } });
    const hp = await hctx.newPage();
    await hp.setContent(`<!doctype html><html><body style="margin:0"><img id="i" src="data:image/png;base64,${b64}" style="width:800px;height:500px;display:block"></body></html>`);
    await hp.waitForFunction(() => document.getElementById('i').complete);
    await hp.screenshot({ path: files.half });
    await hctx.close();

    // 390 wide: reload, capture, overflow
    await page.setViewportSize({ width: 390, height: 1000 });
    await page.reload({ waitUntil: 'load', timeout: 60000 });
    await settle();
    await openIt();
    await page.screenshot({ path: files.mobile });
    check.overflow390 = await page.evaluate(overflowCheck);
    await ctx.close();
  } catch (e) {
    check.notes.push('FATAL: ' + String(e.message || e).split('\n')[0].slice(0, 300));
  } finally {
    if (ctx) await ctx.close().catch(() => {});
    if (browser && !cdp) await browser.close();
  }

  // defaults for anything not reached
  const d = (v, f) => (v === undefined ? f : v);
  const jh = d(check.jargonHits, []);
  const tg = d(check.toggles, { count: 0, paths: [] });
  const st = d(check.stamps, { count: 0, items: [] });
  const fs_ = d(check.fontSizes, { min: null, below12: 0, below13: 0, examplesBelow12: [], examplesBelow13: [] });
  const bl = d(check.blueOutsideAct, { count: 0, items: [] });
  const ce = d(check.consoleErrors, []), pe = d(check.pageErrors, []);
  /* a 390 measurement that never ran is "not measured" (FAIL), never a silent pass */
  const ov = d(check.overflow390, { count: null, paths: [] });
  const du = d(check.duplicateSentences, []);
  check.summary = { fitsOneViewport: d(check.fitsOneViewport, null), jargonHits: jh.length, toggles: tg.count, stamps: st.count, minFont: fs_.min, below12: fs_.below12, below13: fs_.below13, blueOutsideAct: bl.count, consoleErrors: ce.length, pageErrors: pe.length, overflow390: ov.count, duplicates: du.length };
  for (const key of ['windowless','rankBasis','explainers','glyphMeanings','minN','weakReasons']) check.summary[key] = check[key]?.count ?? null;
  fs.writeFileSync(files.check, JSON.stringify(check, null, 2), 'utf8');

  // compact stdout table
  const rel = (p) => path.relative(SAT_ROOT, p).split(path.sep).join('/');
  const rows = [
    ...['windowless','rankBasis','explainers','glyphMeanings','minN','weakReasons'].map(key => [key, String(check[key]?.count ?? 'not measured'), check[key]?.count === 0]),
    ['fitsOneViewport', `page ${check.pageHeight ?? '?'} / end ${Math.ceil(check.contentBottom ?? 0)}px`, check.fitsOneViewport === true],
    ['jargonHits', String(jh.length), jh.length === 0],
    ['toggles NEW/CLASSIC', `${tg.count} (NEW ${tg.newCount ?? 0} / CLASSIC ${tg.classicCount ?? 0})`, tg.count === 0],
    ['stamps', String(st.count), st.count === 0],
    ['min font / <12 / <13', `${fs_.min ?? '?'}px / ${fs_.below12} / ${fs_.below13}`, fs_.below12 === 0 && fs_.min !== null],
    ['blueOutsideAct', String(bl.count), bl.count === 0],
    ['errors console/page', `${ce.length} / ${pe.length}`, ce.length === 0 && pe.length === 0],
    ['overflow390', ov.count === null ? 'not measured' : String(ov.count), ov.count === 0],
    ['duplicates (lines)', String(du.length), du.length === 0],
  ];
  const lines = [];
  lines.push(`== ${route} round ${round}  base ${base}  session ${check.sessionDate ?? '?'}`);
  lines.push(`${'CHECK'.padEnd(22)}${'VALUE'.padEnd(38)}RESULT`);
  for (const [k, v, ok] of rows) lines.push(`${k.padEnd(22)}${v.padEnd(38)}${status(ok)}`);
  lines.push(`blue token: ${check.blueToken ? check.blueToken.name + ' ' + check.blueToken.light + ' (' + check.blueToken.file + ':21)' : 'not read'}`);
  lines.push(`out: ${rel(files.viewport)} | ${rel(files.full)} | ${rel(files.half)} | ${rel(files.mobile)} | ${rel(files.check)}`);
  if (check.notes.length) lines.push('notes: ' + check.notes.join('; '));
  console.log(lines.join('\n'));
  process.exit(0);
})();
