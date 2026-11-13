// SHELL, clean look (12 Nov 2026): the masthead and honesty line drawn for the clean pages (nav/MastNav.tsx CleanMasthead,
// foundation/HonestyLine.tsx sn-hon, nav/nav-clean.css) must carry everything the classic shell carries, on every route.
// Clean, all 13 routes at 1600 and 390: clean masthead present and the classic one absent; 13 tabs in the 6 method groups in order;
// the route's tab is the current one (aria-current); the date pill = the classic G-DATE; the honesty line text, producing state,
// warning and disclosure list = the classic line for that route; no horizontal page overflow at 390; every shell word >= 12 px;
// no page error. Then: clicking each tab lands on its route and marks it current (both widths); the look switch flips to classic,
// the choice survives a reload, the desk switch flips back and that survives a reload too.
// Classic: masthead + honesty-line outerHTML on desk, tonight, flow (1600 and 390) = a snapshot taken before the clean shell existed.
// Usage: UX_BASE=http://127.0.0.1:5300 UX_SHELL_SNAP=<classic_snapshot.json> node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/verify_shell_clean.cjs
//        add UX_SHELL_SNAP_WRITE=1 to (re)write the snapshot from the current classic render instead of comparing.
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300';
const SNAP = process.env.UX_SHELL_SNAP || path.join(process.env.UX_OUT || os.tmpdir(), 'classic_shell_snapshot.json');
const ROUTES = ['desk', 'tonight', 'market', 'today', 'map', 'radar', 'command', 'flow', 'ep', 'ipo', 'setups', 'holdings', 'lab'];
const GROUPS = [['routine', ['desk', 'tonight']], ['1 WEATHER', ['market', 'today', 'map', 'radar']], ['2 UNUSUAL', ['command', 'flow']], ['3 ENTRY', ['ep', 'ipo', 'setups']], ['4 MANAGE', ['holdings']], ['PROOF', ['lab']]];
const LABELS = ['Desk', 'Tonight', 'Market', 'Today', 'Map', 'Radar', 'Command', 'Flow', 'EP', 'IPO', 'Setups', 'Holdings', 'Lab'];
let pass = 0, fail = 0;
const check = (ok, name, info) => { if (ok) pass++; else fail++; console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (ok ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 400))); };

(async () => {
  const b = await chromium.launch();
  const open = async (look, route, w, ctx) => {
    const c = ctx || await b.newContext({ viewport: { width: w, height: 1000 } }); const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
    await p.goto(BASE + '/?desk=' + look + '#' + route, { waitUntil: 'load' });
    await settle(p, look);
    return { p, c, errs };
  };
  // ready = mast + date digit + honesty line loaded and unchanged for 600 ms
  const settle = async (p, look) => {
    await p.waitForSelector(look === 'clean' ? '.sn-mast' : '.sm-masthead', { timeout: 30000 }).catch(() => {});
    await p.waitForSelector('[data-hon]', { timeout: 30000 }).catch(() => {});
    await p.waitForFunction(() => /\d/.test(document.querySelector('[data-el=G-DATE]')?.textContent || '') && !/Data is loading/.test(document.querySelector('[data-hon]')?.textContent || ''), null, { timeout: 30000 }).catch(() => {});
    let last = ''; for (let i = 0; i < 20; i++) { const t = await p.evaluate(() => (document.querySelector('[data-hon]')?.textContent || '') + '|' + (document.querySelector('[data-el=G-DATE]')?.textContent || '')); if (t === last) break; last = t; await p.waitForTimeout(600); }
  };
  const honOf = (p) => p.evaluate(() => {
    const h = [...document.querySelectorAll('[data-hon]')], e = h[0]; if (!e) return null;
    const d = e.querySelector('details > div');
    return { n: h.length, text: e.textContent.replace(/\s+/g, ' ').trim(), producing: e.dataset.producing, el: e.dataset.el, warn: [...e.querySelectorAll('.is-warn')].map((x) => x.textContent.trim()), list: d ? d.textContent.replace(/\s+/g, ' ').trim() : null, summary: e.querySelector('summary')?.textContent.trim() };
  });
  const dateOf = (p) => p.evaluate(() => (document.querySelector('[data-el=G-DATE]')?.textContent || '').replace(/\s+/g, ' ').trim());

  // ---- classic: the DOM is the one taken before the clean shell existed
  const snapNow = {};
  for (const r of ['desk', 'tonight', 'flow']) for (const w of [1600, 390]) {
    const { p, c } = await open('classic', r, w); await p.waitForTimeout(900);
    snapNow[r + '@' + w] = await p.evaluate(() => ({ mast: document.querySelector('.sm-masthead')?.outerHTML ?? null, hon: document.querySelector('[data-hon]')?.outerHTML ?? null }));
    await c.close();
  }
  if (process.env.UX_SHELL_SNAP_WRITE === '1') { fs.writeFileSync(SNAP, JSON.stringify(snapNow, null, 1)); console.log('wrote classic snapshot', SNAP); }
  const snap = fs.existsSync(SNAP) ? JSON.parse(fs.readFileSync(SNAP, 'utf8')) : null;
  check(!!snap, 'classic snapshot found (' + SNAP + ')');
  for (const k of Object.keys(snapNow)) {
    check(!!snap && snap[k] && snapNow[k].mast === snap[k].mast, `classic ${k}: masthead outerHTML unchanged`, snap && snap[k] ? [snapNow[k].mast?.length, snap[k].mast?.length] : 'no snapshot');
    check(!!snap && snap[k] && snapNow[k].hon === snap[k].hon, `classic ${k}: honesty line outerHTML unchanged`, snap && snap[k] ? [snapNow[k].hon?.length, snap[k].hon?.length] : 'no snapshot');
  }

  // ---- clean, every route at both widths, against the classic shell of the same route
  const classicOf = {};
  const jobs = ROUTES.map((r) => async () => {
    const A = await open('classic', r, 1600);
    classicOf[r] = { date: await dateOf(A.p), hon: await honOf(A.p) }; await A.c.close();
    for (const w of [1600, 390]) {
      const C = await open('clean', r, w); const p = C.p, T = `${r}@${w}`;
      const m = await p.evaluate(() => ({
        clean: document.querySelectorAll('.sn-mast').length, old: document.querySelectorAll('.sm-masthead, .sm-nav, .sm-brand').length,
        groups: [...document.querySelectorAll('.sn-mast .sn-grp')].map((g) => [g.dataset.stage, [...g.querySelectorAll('.sn-tab')].map((a) => a.dataset.nav)]),
        labels: [...document.querySelectorAll('.sn-mast .sn-tab')].map((a) => a.textContent.trim()),
        links: [...document.querySelectorAll('.sn-mast .sn-tab')].every((a) => a.tagName === 'A' && a.getAttribute('href') === '#' + a.dataset.nav),
        cur: [...document.querySelectorAll('.sn-mast [aria-current=page]')].map((a) => a.dataset.nav),
        look: !!document.querySelector('.sn-mast [data-el=G-LOOK] button[aria-pressed=true]') && document.querySelector('.sn-mast [data-el=G-LOOK] button[aria-pressed=true]').textContent.trim(),
        theme: !!document.querySelector('.sn-mast .sn-theme[aria-pressed]'),
        blue: [...document.querySelectorAll('.sn-mast *, [data-hon] *')].filter((e) => /rgb\(31, 59, 255\)|rgb\(90, 120, 255\)/.test(getComputedStyle(e).backgroundColor + getComputedStyle(e).color + getComputedStyle(e).borderTopColor)).map((e) => e.className),
        honClean: !!document.querySelector('[data-hon].sn-hon') && !document.querySelector('[data-hon].hon'),
        ov: document.documentElement.scrollWidth - window.innerWidth,
        ovWho: [...document.querySelectorAll('body *')].filter((e) => !e.closest('.sn-scroll, .sn-nav') && e.getBoundingClientRect().right > window.innerWidth + 1).slice(0, 4).map((e) => e.tagName + '.' + String(e.getAttribute('class')) + (e.closest('.sn-mast, [data-hon]') ? ' (shell)' : ' (page)')),
        shellOv: [...document.querySelectorAll('.sn-mast, .sn-in, .sn-brand, .sn-date, .sn-scroll, [data-hon]')].filter((e) => e.getBoundingClientRect().right > window.innerWidth + 1).map((e) => e.className),
        small: (() => { const out = []; for (const root of document.querySelectorAll('.sn-mast, [data-hon]')) { const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); for (let t = w.nextNode(); t; t = w.nextNode()) { const el = t.parentElement; if (!t.textContent.trim() || !el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') continue; const fs = parseFloat(getComputedStyle(el).fontSize); if (fs < 12) out.push([t.textContent.trim().slice(0, 30), fs]); } } return out; })(),
      }));
      check(m.clean === 1 && m.old === 0, `${T} clean masthead present, classic one absent`, m);
      check(JSON.stringify(m.groups) === JSON.stringify(GROUPS), `${T} 13 tabs in the 6 method groups, in order`, m.groups);
      check(JSON.stringify(m.labels) === JSON.stringify(LABELS) && m.links, `${T} tab names in sentence case, each a real link to its route`, m.labels);
      check(m.cur.length === 1 && m.cur[0] === r, `${T} the route's tab is current (aria-current)`, m.cur);
      check(m.blue.length === 1 && /sn-mark/.test(m.blue[0]), `${T} blue only on the brand mark`, m.blue);
      check(m.look === 'Clean' && m.theme, `${T} look switch (Clean pressed) and theme switch in the masthead`, [m.look, m.theme]);
      const cd = await dateOf(p);
      check(cd.replace(' · end of day', ' · EOD') === classicOf[r].date && /\d/.test(cd), `${T} date pill = classic date`, [cd, classicOf[r].date]);
      const h = await honOf(p), ch = classicOf[r].hon;
      check(m.honClean && h && ch && h.n === ch.n && h.el === ch.el && h.text === ch.text && h.producing === ch.producing && JSON.stringify(h.warn) === JSON.stringify(ch.warn), `${T} honesty line text, state and warning = classic`, h && ch ? { clean: [h.el, h.producing, h.warn, h.text.slice(0, 120)], classic: [ch.el, ch.producing, ch.warn, ch.text.slice(0, 120)] } : [h, ch]);
      // the disclosure opens the same list
      await p.locator('[data-hon] summary').first().click(); await p.waitForTimeout(150);
      const shown = await p.evaluate(() => { const d = document.querySelector('[data-hon] details > div'); return d && d.getClientRects().length ? d.textContent.replace(/\s+/g, ' ').trim() : null; });
      check(h && h.summary === 'Data behind this screen' && shown && shown === ch.list, `${T} "Data behind this screen" opens the same file list`, [shown && shown.slice(0, 100), ch && ch.list && ch.list.slice(0, 100)]);
      if (w === 390) check(m.shellOv.length === 0, `${T} the shell itself fits the phone width`, m.shellOv);
      if (w === 390) check(m.ov <= 0, `${T} no horizontal page overflow`, [m.ov, m.ovWho]);
      check(m.small.length === 0, `${T} every shell word 12 px or larger`, m.small.slice(0, 5));
      if (w === 390) {
        const row = await p.evaluate(() => { const r = [...document.querySelectorAll('.sn-brand, .sn-date, .sn-scroll')].map((e) => e.getBoundingClientRect()); const ce = document.querySelector('.sn-tab[aria-current]'), se = document.querySelector('.sn-scroll'), me = document.querySelector('.sn-mast'); if (!ce || !se || !me || r.length !== 3) return { tops: [0, 99], h: 0, inView: false, missing: true }; const a = ce.getBoundingClientRect(), s = se.getBoundingClientRect(); return { tops: r.map((x) => Math.round(x.top + x.height / 2)), h: Math.round(me.getBoundingClientRect().height), inView: a.left >= s.left - 1 && a.right <= s.right + 1 }; });
        check(Math.max(...row.tops) - Math.min(...row.tops) <= 4 && row.h <= 64, `${T} phone masthead is one row`, row);
        check(row.inView, `${T} the current tab is scrolled into view`, row);
      }
      check(C.errs.length === 0, `${T} no page error`, C.errs.slice(0, 2));
      await C.c.close();
    }
  });
  for (let i = 0; i < jobs.length; i += 3) await Promise.all(jobs.slice(i, i + 3).map((j) => j()));

  // ---- clicking every tab lands on its route and marks it current
  for (const w of [1600, 390]) {
    const C = await open('clean', 'desk', w); const bad = [];
    for (const r of ROUTES) {
      await C.p.locator(`.sn-mast .sn-tab[data-nav=${r}]`).click();
      await C.p.waitForFunction((r) => location.hash === '#' + r && document.querySelector('.sn-mast [aria-current=page]')?.dataset.nav === r, r, { timeout: 15000 }).catch(() => {});
      const s = await C.p.evaluate(() => [location.hash, document.querySelector('.sn-mast [aria-current=page]')?.dataset.nav, document.querySelectorAll('.sn-mast').length]);
      if (s[0] !== '#' + r || s[1] !== r || s[2] !== 1) bad.push([r, s]);
    }
    check(bad.length === 0, `${w}: clicking each of the 13 tabs lands on its route and marks it current`, bad);
    check(C.errs.length === 0, `${w}: no page error while clicking through`, C.errs.slice(0, 2));
    await C.c.close();
  }

  // ---- the look switch: clean -> classic (masthead), kept over a reload; classic -> clean (desk switch), kept over a reload
  {
    const C = await open('clean', 'flow', 1600); const p = C.p;
    await Promise.all([p.waitForEvent('load'), p.locator('.sn-mast [data-el=G-LOOK] button', { hasText: 'Classic' }).click()]); await settle(p, 'classic');
    const s1 = await p.evaluate(() => [document.documentElement.dataset.look, localStorage.getItem('satmaps.deskLook'), !!document.querySelector('.sm-masthead'), !document.querySelector('.sn-mast'), location.hash, location.search]);
    check(s1[0] === 'classic' && s1[1] === 'classic' && s1[2] && s1[3] && s1[4] === '#flow' && !/desk=/.test(s1[5]), 'look switch: Classic flips this screen to the classic look and remembers it', s1);
    await p.reload({ waitUntil: 'load' }); await settle(p, 'classic');
    const s2 = await p.evaluate(() => [document.documentElement.dataset.look, !!document.querySelector('.sm-masthead'), !!document.querySelector('[data-hon].hon')]);
    check(s2[0] === 'classic' && s2[1] && s2[2], 'look switch: classic survives a reload', s2);
    await p.evaluate(() => { location.hash = '#desk'; }); await p.waitForSelector('[data-el=DESK-LOOK] button', { timeout: 30000 });
    await p.locator('[data-el=DESK-LOOK] button', { hasText: 'Clean' }).click(); await p.waitForSelector('.sn-mast', { timeout: 15000 }).catch(() => {});
    const s3 = await p.evaluate(() => [document.documentElement.dataset.look, !!document.querySelector('.sn-mast'), !document.querySelector('.sm-masthead'), document.querySelector('.sn-mast [data-el=G-LOOK] button[aria-pressed=true]')?.textContent]);
    check(s3[0] === 'clean' && s3[1] && s3[2] && s3[3] === 'Clean', 'look switch: back to clean (the shell re-renders without a reload)', s3);
    await p.reload({ waitUntil: 'load' }); await settle(p, 'clean');
    const s4 = await p.evaluate(() => [document.documentElement.dataset.look, !!document.querySelector('.sn-mast'), !!document.querySelector('[data-hon].sn-hon')]);
    check(s4[0] === 'clean' && s4[1] && s4[2], 'look switch: clean survives a reload', s4);
    check(C.errs.length === 0, 'look switch: no page error', C.errs.slice(0, 2));
    await C.c.close();
  }

  await b.close();
  console.log(`\n${pass} of ${pass + fail} PASS`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
