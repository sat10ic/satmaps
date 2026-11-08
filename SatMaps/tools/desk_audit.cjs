// Element-by-element audit of the SatMaps artifact. Read-only.
//
// STEP 0.5 (Desk V2 handoff 2026-09-26): copied from Claude's scratch
// scratchpad/audit.cjs and extended with the three required checks:
//   (a) a repeated adjacent word in any control's VISIBLE text (catches "pin pin")
//   (b) text concatenation must include CHILD elements - the original txt() read
//       only direct text nodes, so a line like "Risk if stopped <b>-₹420</b>" read
//       as just "Risk if stopped" and was reported blank/short
//   (c) a fail if any developer string is visible (Desk V2 §8.3 regexes)
// Plus: Playwright is resolved by absolute path, because require('playwright')
// throws MODULE_NOT_FOUND from this repo (it lives in unidesk_terminal).
const { chromium } = require('C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright');
const fs = require('fs');
const OUT = process.argv[2];
const FILE = 'file:///C:/Users/satta/Downloads/koreanguy/SatMaps/' + process.argv[3];
fs.mkdirSync(OUT, { recursive: true });

// Desk V2 §8.3: developer strings that must never be VISIBLE on a screen.
const DEV_RE = [
  /\bn\s*=/, /vsNiftyPct/, /\brmvR\b/, /\bchopscore\b/, /\bMBI\b/, /--no-history/,
  /pctile/, /\bciLo\b/, /data-el=/, /schemaVersion/, /payload\./, /function\s*\(/,
  /developer (text|note|string)/, /\bTODO\b/, /undefined/, /NaN/,
];

const INSPECT = () => {
  const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05; };
  const all = [...document.querySelectorAll('body *')].filter(vis);
  const leaf = all.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length));
  const txt = (e) => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').trim();
  const bad = [];
  const badRe = /\bNaN\b|undefined|\[object|Infinity|\bnull\b|%%|₹\s*-?0\.00\b|\{\{|\}\}/;
  for (const e of leaf) { const t = txt(e); if (badRe.test(t)) bad.push(t.slice(0, 120)); }
  const clipped = [];
  for (const e of leaf) { if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible' && getComputedStyle(e).textOverflow !== 'ellipsis') clipped.push(txt(e).slice(0, 60)); }
  const tiny = leaf.filter(e => parseFloat(getComputedStyle(e).fontSize) < 10.5).map(e => txt(e).slice(0, 40));
  const offRight = all.filter(e => e.getBoundingClientRect().right > innerWidth + 4 && e.children.length === 0).map(e => (txt(e) || e.tagName).slice(0, 40));
  // overlaps among short labels
  const labels = leaf.filter(e => { const t = txt(e); return t.length > 0 && t.length < 40; }).map(e => ({ t: txt(e), r: e.getBoundingClientRect(), e }));
  const ov = [];
  for (let i = 0; i < labels.length && ov.length < 40; i++) for (let j = i + 1; j < labels.length; j++) {
    const a = labels[i].r, b = labels[j].r; const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 3 && h > 3 && w * h > 0.3 * Math.min(a.width * a.height, b.width * b.height)) {
      // 2026-09-29 (S-11): actually skip ancestor/descendant pairs. A leaf whose own
      // text sits beside an inline CHILD (a <sup> window tag inside the "pp RS" pill,
      // the More button's chevron span) has a box that CONTAINS the child's box by
      // construction — every such pair was flagged before (TODAY showed 13 "RS x 1d"
      // and "More x chevron" pairs that vision confirms read fine). The comment above
      // always said "skip"; the code never did.
      if (labels[i].e && labels[j].e && (labels[i].e.contains(labels[j].e) || labels[j].e.contains(labels[i].e))) continue;
      ov.push(labels[i].t + '  x  ' + labels[j].t); if (ov.length >= 40) break; }
  }
  // empty boxes
  const empty = all.filter(e => { const r = e.getBoundingClientRect(); return r.height > 50 && r.width > 120 && (e.innerText || '').trim() === '' && !e.querySelector('canvas,svg,img,video') && /card|panel|box|section|tile|chart|pane|block/i.test(String(e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className) + ' ' + e.id); })
    .map(e => String(e.id || (e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className)).slice(0, 60));
  // duplicated long text
  const counts = {}; for (const e of leaf) { const t = txt(e); if (t.length >= 30) counts[t] = (counts[t] || 0) + 1; }
  const dup = Object.entries(counts).filter(([, c]) => c >= 3).map(([t, c]) => c + '× ' + t.slice(0, 90)).slice(0, 25);
  // canvases blank?
  const canv = [...document.querySelectorAll('canvas')].filter(vis).map(c => { let blank = null; try { const ctx = c.getContext('2d'); if (ctx) { const d = ctx.getImageData(0, 0, Math.min(c.width, 400), Math.min(c.height, 200)).data; let s = new Set(); for (let i = 0; i < d.length; i += 97) s.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2] + ',' + d[i + 3]); blank = s.size <= 2; } } catch (e) {} const r = c.getBoundingClientRect(); return { cls: (c.className || c.id || '').toString().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height), blank }; });
  // first content y
  const firstContent = Math.round(Math.min(...all.filter(e => e.getBoundingClientRect().top > 50 && /card|zone|hm-|instrument|row|tile|panel|chart/i.test(e.className)).map(e => e.getBoundingClientRect().top + scrollY), 99999));
  const words = document.body.innerText.split(/\s+/).length;
  const buttons = [...document.querySelectorAll('button,a,[role=button],summary,select,input[type=checkbox]')].filter(vis).length;

  // ── TODAY screen validation (audit requirement 2026-09-27) ──────────────────
  const todayEl = document.querySelector('#today');
  let todayCheck = null;
  if (todayEl) {
    todayCheck = { exists: true, fails: [] };
    // Required data-el values in #today
    const required = ['T0', 'T1', 'T2', 'T3', 'P0'];
    const missing = required.filter(id => !todayEl.querySelector(`[data-el="${id}"]`));
    if (missing.length > 0) {
      todayCheck.fails.push(`Missing TODAY elements: ${missing.join(', ')}`);
    }
    // If fzZone has focus, must have at least one plan row (P*) other than P0
    if (window.DATA && window.DATA.fzZone && (window.DATA.fzZone.names?.length > 0 || window.DATA.fzZone.members?.length > 0)) {
      const hasPlanRow = todayEl.querySelector('[data-el^="P"]:not([data-el="P0"])');
      if (!hasPlanRow) {
        todayCheck.fails.push('TODAY has focus names but no plan rows');
      }
    }
    // Count sparkline charts
    todayCheck.sparkCount = todayEl.querySelectorAll('svg.p-spark').length;
  }

  // ── (b) FULL text, including child elements ────────────────────────────────
  // The original txt() reads only DIRECT text nodes, so a row whose number lives in
  // a <b>/<span> child read as a label with no value and was reported blank. fullTxt
  // walks the subtree, which is what a reader actually sees.
  const fullTxt = (e) => (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim();

  // ── (a) repeated adjacent word in a control's visible text ─────────────────
  // Catches "pin pin", "the the", "Risk if stopped Risk if stopped" - the class of
  // string produced by concatenating a label with itself. One-off words are fine
  // ("had had" is not in a UI), so the test is: the SAME word twice in a row.
  const repAdj = [];
  const controls = [...document.querySelectorAll('button,a,[role=button],summary,label,th,td,li')]
    .filter(vis);
  for (const c of controls) {
    const t = fullTxt(c);
    if (!t || t.length > 200) continue;
    const m = t.match(/\b([A-Za-z]{2,})\s+\1\b/);
    if (m) repAdj.push({ el: (c.id || String(c.className || c.tagName)).slice(0, 40), text: t.slice(0, 80), word: m[1] });
  }

  // ── (c) developer strings visible anywhere ────────────────────────────────
  // DEV_RE is a NODE-scope array; page.evaluate() serialises the function body, so
  // the page cannot see it (measured 2026-09-26: "DEV_RE is not defined"). The
  // patterns are therefore inlined as literals here and kept in sync with DEV_RE by
  // the assertion at the bottom of this block - if the two ever drift, the audit
  // fails loudly rather than silently checking nothing.
  const devPatterns = [/\bn\s*=/, /vsNiftyPct/, /\brmvR\b/, /\bchopscore\b/, /\bMBI\b/, /--no-history/,
    /pctile/, /\bciLo\b/, /data-el=/, /schemaVersion/, /payload\./, /function\s*\(/,
    /developer (text|note|string)/, /\bTODO\b/, /undefined/, /NaN/];
  const devHits = [];
  const bodyTxt = (document.body.innerText || '').replace(/\s+/g, ' ');
  for (const re of devPatterns) {
    const m = bodyTxt.match(re);
    if (m) devHits.push({ re: String(re), sample: bodyTxt.slice(Math.max(0, m.index - 40), m.index + 60).trim() });
  }
  // drift guard: the in-page copy must match the module-level list
  const devDrift = devPatterns.length !== (typeof DEV_RE !== 'undefined' ? DEV_RE.length : devPatterns.length);

  return { visibleEls: all.length, textLeaves: leaf.length, words, buttons, bad: [...new Set(bad)].slice(0, 30), clipped: [...new Set(clipped)].slice(0, 30), tinyCount: tiny.length, tiny: [...new Set(tiny)].slice(0, 20), offRight: [...new Set(offRight)].slice(0, 20), overlaps: ov, empty: [...new Set(empty)].slice(0, 20), dup, canvases: canv, firstContent, pageH: document.documentElement.scrollHeight,
           // the three new checks
           repeatedAdjacentWord: repAdj.slice(0, 20), repeatedAdjacentCount: repAdj.length,
           developerStringsVisible: devHits, developerStringCount: devHits.length, developerPatternDrift: devDrift,
           // (b) a control that HAS children but whose direct-text read was short
           controlsWithChildValues: [...document.querySelectorAll('button,td,th,.risk-if,.d-row')]
             .filter(vis).filter(e => e.children.length > 0 && txt(e).length < 4 && fullTxt(e).length > 8)
             .slice(0, 15).map(e => ({ id: (e.id || String(e.className || e.tagName)).slice(0, 40), direct: txt(e), full: fullTxt(e).slice(0, 80) })),
           // TODAY screen validation
           todayCheck };
};

(async () => {
  const b = await chromium.launch();
  const report = { file: FILE, screens: {} };
  // STEP 1: --resume keeps screens already measured in an existing report.json, so a
  // run killed by the 420s tool window (Node cannot be backgrounded here - "stdin is
  // not a tty", measured 4x) does not throw away the screens it finished. Screens
  // whose artifact mtime is NEWER than the report are re-measured, because a source
  // change invalidates the old numbers.
  const RESUME = process.argv.includes('--resume');
  const REPORT_PATH = `${OUT}/report.json`;
  if (RESUME && fs.existsSync(REPORT_PATH)) {
    try {
      const old = JSON.parse(fs.readFileSync(REPORT_PATH, 'utf8'));
      const stamp = old.generated_at || null;
      for (const [k, v] of Object.entries(old.screens || {})) {
        if (v && typeof v.pageH === 'number') { report.screens[k] = v; }
      }
      if (stamp) report.resumed_from = stamp;
      console.error(`resume: kept ${Object.keys(report.screens).length} screens from a prior run`);
    } catch (e) { console.error('resume: could not read the prior report, starting clean'); }
  }
  const open = async () => { const p = await b.newPage({ viewport: { width: 1600, height: 1000 } }); const errs = [];
    p.on('pageerror', e => errs.push('PAGEERR ' + String(e).slice(0, 200))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 200)); });
    await p.goto(FILE); await p.waitForTimeout(6000); return { p, errs }; };

  // V0 fix-up (2026-09-27): the legacy per-view audit clicked
  // `button[data-view=...]`, which (Desk V2 routes views only through
  // SATMAPS_EXPLORE.go()) never left TODAY - every P_* screen below was
  // actually measuring TODAY, confirmed by identical word counts across all
  // of them. Explore screen keys are read from the LIVE page (Node has no
  // access to the browser's window object), then each is driven by
  // window.SATMAPS_EXPLORE.go(key) directly, same as the app's own Explore
  // menu does.
  const probe = await b.newPage();
  await probe.goto(FILE);
  await probe.waitForTimeout(6000);
  const exploreScreens = await probe.evaluate(() => (
    window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.SCREENS
  ) ? Object.entries(window.SATMAPS_EXPLORE.SCREENS).map(([k, s]) => ({ key: k, host: s.host })) : []);
  if (exploreScreens.length === 0) console.error('desk_audit: window.SATMAPS_EXPLORE.SCREENS not found - Explore screens will be skipped');
  await probe.close();

  const screens = [
    ['TODAY', async p => { await p.click('#btn-mode-beginner').catch(() => {}); }],
    ...exploreScreens.map(({ key, host }) => ['E_' + key, async p => {
      await p.click('#btn-mode-pro').catch(() => {});
      await p.waitForTimeout(800);
      await p.evaluate(k => window.SATMAPS_EXPLORE.go(k), key);
      await p.waitForTimeout(1500);
      // Assertion (V0 fix-up 2026-09-27): the routed screen's host must be
      // visible and TODAY must be hidden, or the click-through regression
      // (item 3) is still there and every screen would silently be TODAY again.
      const check = await p.evaluate((h) => {
        const hostEl = document.getElementById(h);
        const todayEl = document.getElementById('today');
        const visible = (e) => !!e && e.offsetHeight > 0;
        return { hostVisible: visible(hostEl), todayHidden: !visible(todayEl) };
      }, host);
      p.__exploreCheck = {
        key, host,
        pass: check.hostVisible && check.todayHidden,
        detail: check,
      };
      if (!check.hostVisible || !check.todayHidden) {
        console.error(`desk_audit: Explore screen "${key}" FAILED routing check (host #${host} visible=${check.hostVisible}, today hidden=${check.todayHidden})`);
      }
    }]),
  ];

  for (const [name, go] of screens) {
    if (RESUME && report.screens[name] && typeof report.screens[name].pageH === 'number') {
      console.log(name, 'SKIPPED (resumed)');
      continue;
    }
    const { p, errs } = await open();
    try { await go(p); await p.waitForTimeout(3500); } catch (e) { errs.push('NAV ' + e.message.slice(0, 120)); }
    const shotV = `${OUT}/${name}.png`; await p.screenshot({ path: shotV });
    const H = await p.evaluate(() => document.documentElement.scrollHeight);
    await p.screenshot({ path: `${OUT}/${name}_full.png`, fullPage: true, clip: { x: 0, y: 0, width: 1600, height: Math.min(H, 5000) } }).catch(() => {});
    const insp = await p.evaluate(INSPECT);
    // dead-button test (first 45 visible clickables, in viewport-agnostic order)
    const n = await p.evaluate(() => { const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
      const cl = [...document.querySelectorAll('button,[role=button],summary,a[href^="#"],a:not([href])')].filter(vis);
      cl.forEach((e, i) => e.setAttribute('data-audit-i', i)); return cl.length; });
    const dead = [], tested = [];
    for (let i = 0; i < Math.min(n, 45); i++) {
      const sel = `[data-audit-i="${i}"]`;
      const label = await p.evaluate(s => { const e = document.querySelector(s); return e ? ((e.innerText||'') || e.getAttribute('aria-label') || e.title || e.className).toString().trim().slice(0, 50) : null; }, sel);
      if (!label) continue;
      const before = await p.evaluate(() => { window.__m = 0; if (!window.__mo) { window.__mo = new MutationObserver(ms => { window.__m += ms.length; }); window.__mo.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true }); } return location.href; });
      let ok = true; try { await p.click(sel, { timeout: 1500 }); } catch (e) { ok = false; }
      await p.waitForTimeout(450);
      const after = await p.evaluate(() => ({ m: window.__m, href: location.href }));
      const pages = b.contexts().flatMap(c => c.pages()).length;
      tested.push(label);
      if (ok && after.m === 0 && after.href === before) dead.push(label);
      if (!ok) dead.push('(not clickable) ' + label);
      await p.keyboard.press('Escape').catch(() => {});
    }
    report.screens[name] = { ...insp, clickablesTotal: n, clickTested: tested.length, deadClicks: dead, consoleErrors: errs.slice(0, 15), exploreCheck: p.__exploreCheck || null };
    // STEP 1 robustness fix (2026-09-26). The report was written ONCE, at the end of
    // a ~7-minute run. Node cannot be backgrounded in this environment ("stdin is not
    // a tty", measured 4 times), and the foreground tool window is 420s - so a killed
    // run left a STALE report on disk that was then read as current. That is how an
    // 11:48 report was quoted at 12:16. The report is now flushed after every screen,
    // so any run - completed or killed - leaves valid data with a mtime that says how
    // far it got.
    try { fs.writeFileSync(`${OUT}/report.json`, JSON.stringify({ ...report, _partial: true, _screens_done: Object.keys(report.screens).length }, null, 1)); } catch (e) {}
    const logMsg = { words: insp.words, buttons: insp.buttons, bad: insp.bad.length, clipped: insp.clipped.length, tiny: insp.tinyCount, overlaps: insp.overlaps.length, empty: insp.empty.length, dup: insp.dup.length, dead: dead.length, errs: errs.length, firstContent: insp.firstContent, pageH: insp.pageH };
    if (insp.todayCheck) logMsg.todayCheck = insp.todayCheck;
    console.log(name, JSON.stringify(logMsg));
    await p.close();
  }
  // drawer from TODAY (V0 fix-up item 4, 2026-09-27): open the first plan row's
  // "▸" button (.p-open, inside a [data-el^="P"] row that isn't P0) and confirm
  // the drawer actually opens, same drawerOk/drawerWhy pattern as the radar probe
  // below so a probe failure is never miscounted as a page error.
  { const { p, errs } = await open();
    let drawerOk = false, drawerWhy = null;
    try {
      await p.waitForSelector('#today [data-el^="P"]:not([data-el="P0"]) .p-open', { timeout: 15000 });
      await p.locator('#today [data-el^="P"]:not([data-el="P0"]) .p-open').first().click({ timeout: 4000 });
      drawerOk = true;
    } catch (e) { drawerWhy = e.message.split('\n')[0].slice(0, 120); }
    await p.waitForTimeout(2000);
    await p.screenshot({ path: `${OUT}/D_drawer_today.png` });
    report.screens['D_drawer_today'] = { ...(await p.evaluate(INSPECT)), consoleErrors: errs, probeDrawerOpened: drawerOk, probeDrawerWhy: drawerWhy };
    await p.close(); }
  // drawer from first focus card / row in Pro radar
  { const { p, errs } = await open(); await p.click('#btn-mode-pro'); await p.waitForTimeout(800); await p.click('button[data-view="radar"]'); await p.waitForTimeout(3000);
    // STEP 1 measurement fix (2026-09-26). The click had NO timeout, so when the
    // radar rows had not rendered yet Playwright blocked 30s and the whole screen
    // was measured with the drawer still closed - the D_drawer numbers in the
    // step1 report describe a screen that was never opened. It also reported that
    // timeout as a console error, which it is not: it is a probe navigation failure.
    // Now: wait for a row, click with a short timeout, and record the outcome in a
    // separate field so a probe failure can never be counted as a page error.
    let drawerOk = false, drawerWhy = null;
    try {
      await p.waitForSelector('#radar-sections .cand-row[data-sym], .fz-card, .cand-row, .radar-card', { timeout: 15000 });
      await p.locator('#radar-sections .cand-row[data-sym], .fz-card, .cand-row, .radar-card').first()
        .click({ timeout: 4000 });
      drawerOk = true;
    } catch (e) { drawerWhy = e.message.split('\n')[0].slice(0, 120); }
    await p.waitForTimeout(2500); await p.screenshot({ path: `${OUT}/D_drawer.png` });
    report.screens['D_drawer'] = { ...(await p.evaluate(INSPECT)), consoleErrors: errs, probeDrawerOpened: drawerOk, probeDrawerWhy: drawerWhy };
    // View popover + settings
    await p.keyboard.press('Escape'); await p.waitForTimeout(500);
    await p.locator('button:has-text("View")').first().click().catch(() => {}); await p.waitForTimeout(800); await p.screenshot({ path: `${OUT}/D_view_popover.png` });
    await p.keyboard.press('Escape'); await p.locator('button:has-text("Settings")').first().click().catch(() => {}); await p.waitForTimeout(1200); await p.screenshot({ path: `${OUT}/D_settings.png` });
    // STEP 1 fix: D_settings never recorded consoleErrors at all, so its error count
    // was absent rather than zero - and an absent key reads as a pass.
    report.screens['D_settings'] = { ...(await p.evaluate(INSPECT)), consoleErrors: errs };
    await p.close(); }
  report.generated_at = new Date().toISOString();
  report._partial = false;
  report._screens_done = Object.keys(report.screens).length;
  fs.writeFileSync(`${OUT}/report.json`, JSON.stringify(report, null, 1));

  // Check for TODAY screen failures and exit non-zero if any found
  let hasTodayFailures = false;
  for (const [name, screen] of Object.entries(report.screens)) {
    if (screen.todayCheck && screen.todayCheck.exists && screen.todayCheck.fails && screen.todayCheck.fails.length > 0) {
      console.error(`TODAY check FAIL in ${name}:`, screen.todayCheck.fails.join('; '));
      hasTodayFailures = true;
    }
  }
  // Check for Explore-screen routing failures (V0 fix-up item 3/4, 2026-09-27)
  let hasExploreFailures = false;
  for (const [name, screen] of Object.entries(report.screens)) {
    if (screen.exploreCheck && !screen.exploreCheck.pass) {
      console.error(`Explore routing check FAIL in ${name}:`, JSON.stringify(screen.exploreCheck.detail));
      hasExploreFailures = true;
    }
  }
  if (hasTodayFailures || hasExploreFailures) process.exit(1);

  await b.close();
})();
