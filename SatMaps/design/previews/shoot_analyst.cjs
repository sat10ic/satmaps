// Playwright shot + contrast script for newsprint_analyst.html. Serve from SatMaps/: python -m http.server 8799
// NODE_PATH=/c/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules node shoot_live.cjs [check]
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const P = 'C:/Users/satta/Downloads/koreanguy/SatMaps/design/previews/screens/';
  const errs = [];
  const p = await b.newPage({ viewport: { width: 1780, height: 1200 } });
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8799/design/previews/newsprint_analyst.html', { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  const names = { '26a': '26a_Briefing_sheet', '26b': '26b_Proposal_cards', '26c': '26c_Stock_drawer_analyst_view', '26d': '26d_Positions_review', '26e': '26e_Analyst_ledger', '26f': '26f_Analyst_states', '26g': '26g_Second_opinion_live' };

  const checkJS = () => {
    const ab = document.querySelector('.lv-ab[data-theme="dark"]') ? 'dark' : 'light';
    const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (m) { const a = m[1].split(/[ ,\/]+/).map(Number); return [a[0], a[1], a[2], a[3] === undefined ? 1 : a[3]]; }
      const k = c.match(/color\(srgb ([^)]+)\)/); if (k) { const a = k[1].split(/[ \/]+/).map(Number); return [a[0] * 255, a[1] * 255, a[2] * 255, a[3] === undefined ? 1 : a[3]]; } return null; };
    const lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
    const cr = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05); };
    const over = (top, bot) => [top[0] * top[3] + bot[0] * (1 - top[3]), top[1] * top[3] + bot[1] * (1 - top[3]), top[2] * top[3] + bot[2] * (1 - top[3]), 1];
    const bgs = el => { // list of candidate background colours (gradient stops -> worst case)
      let layers = []; let e = el;
      while (e && e.nodeType === 1) {
        const cs = getComputedStyle(e);
        const bi = cs.backgroundImage;
        const bc = parse(cs.backgroundColor);
        if (bi && bi !== 'none') { const cols = (bi.match(/rgba?\([^)]+\)|color\(srgb [^)]+\)/g) || []).map(parse).filter(Boolean); if (cols.length) { layers.push({ cols, solid: false }); } }
        if (bc && bc[3] > 0) { layers.push({ cols: [bc], solid: bc[3] >= 1 }); if (bc[3] >= 1) break; }
        e = e.parentElement;
      }
      return layers;
    };
    const resolve = layers => { // combine bottom-up; worst-case across gradient stops
      let cands = [[255, 255, 255, 1]];
      const root = parse(getComputedStyle(document.querySelector('.lv-ab')).backgroundColor);
      if (root) cands = [root];
      for (let i = layers.length - 1; i >= 0; i--) { const L = layers[i]; const next = []; for (const c of L.cols) for (const base of cands) next.push(over(c, base)); cands = next.length > 8 ? next.slice(0, 8) : next; }
      return cands;
    };
    const out = []; window.__n=0;
    const walker = document.createTreeWalker(document.querySelector('body'), NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      const t = n.textContent.trim(); if (!t) continue;
      const el = n.parentElement; if (!el.closest('.lv-ab')) continue;
      const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none') continue;
      const rect = el.getBoundingClientRect(); if (rect.width === 0) continue;
      let fg = parse(cs.color); if (el instanceof SVGElement) { fg = parse(cs.fill) || fg; }
      if (!fg) continue;
      let layers = bgs(el);
      // svg: look for a painted rect under the text centre
      if (el instanceof SVGElement) {
        const svg = el.ownerSVGElement; const cx = rect.left + rect.width / 2, cy = rect.top + rect.height / 2;
        const rects = [...svg.querySelectorAll('rect')].filter(r => { const q = r.getBoundingClientRect(); return cx >= q.left && cx <= q.right && cy >= q.top && cy <= q.bottom; });
        const rl = []; rects.reverse().forEach(r => { const f = parse(getComputedStyle(r).fill); if (f && f[3] > 0) rl.push({ cols: [f], solid: true }); else { const fl = getComputedStyle(r).fill; if (fl && fl.startsWith('url')) rl.push({ cols: [parse(getComputedStyle(document.documentElement).getPropertyValue('--paper') ? 'rgb(255,253,247)' : 'rgb(255,253,247)'), parse('rgb(107,101,88)')], solid: true }); } });
        // cs.fill for color-mix may come as color(srgb ...)
        layers = rl.concat(layers);
      }
      window.__n++; const cands = resolve(layers);
      const fg2 = fg[3] < 1 ? over(fg, cands[0]) : fg;
      const worst = Math.min(...cands.map(b => cr(fg2, b)));
      const fs = parseFloat(cs.fontSize);
      const issues = [];
      let scale = 1; if (el instanceof SVGElement) { const svg = el.ownerSVGElement; const vb = svg.viewBox.baseVal; if (vb && vb.width) scale = svg.getBoundingClientRect().width / vb.width; }
      if (worst < 4.5) issues.push('contrast ' + worst.toFixed(2));
      if (fs * scale < 11 - 0.01) issues.push('font ' + (fs * scale).toFixed(1) + 'px');
      if (issues.length) out.push({ ab: el.closest('.lv-ab').id, t: t.slice(0, 40), issues: issues.join(','), cls: el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className });
    }
    return out;
  };

  const mode = process.argv[2] || 'all';
  const report = [];
  async function runCheck(tag) {
    const o = await p.evaluate(checkJS);
    o.forEach(x => report.push(tag + ' ' + JSON.stringify(x)));
  }
  await runCheck('LIGHT');
  if (mode !== 'check') {
    for (const k of Object.keys(names)) await p.locator('#ab-' + k).screenshot({ path: P + names[k] + '.png' });
  }
  for (const k of ['26a', '26e']) {
    await p.evaluate(id => document.getElementById(id).setAttribute('data-theme', 'dark'), 'ab-' + k);
    await p.waitForTimeout(300);
  }
  await runCheck('NIGHT');
  if (mode !== 'check') {
    for (const k of ['26a', '26e']) await p.locator('#ab-' + k).screenshot({ path: P + names[k] + '_night.png' });
  }
  console.log('nodes checked', await p.evaluate(()=>window.__n)); console.log('contrast/size issues:', report.length);
  report.slice(0, 80).forEach(r => console.log(r));
  console.log('console errors:', errs.length, errs.slice(0, 5));
  await b.close();
})();
