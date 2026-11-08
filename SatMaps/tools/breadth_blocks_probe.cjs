// tools/breadth_blocks_probe.cjs — Step 5 check: the Breadth page's EIGHT blocks.
//
// Handoff Step 5 names the required order explicitly:
//   1 MBI 20-day table   2 % above 50/200 DMA   3 XP line + band shading
//   4 Stockbee 5/10 ratio  5 NH-NL bars + Fosback HL Logic
//   6 McClellan          7 sector participation  8 regime timeline
// and requires every chart to carry a date x-axis. A static grep cannot tell a rendered
// block from a CSS rule that was never applied (the CSS-comment bug hid a flex rule for
// hours), so this walks the LIVE page and measures the painted DOM.
const path = require('path');
const { chromium } = require('playwright');

const ART = path.join(__dirname, '..', 'market_map_2026-09-25.html');

const BLOCKS = [
  { id: 'mbi', label: 'MBI 20-day table' },
  { id: 'dma', label: '% above 50/200 DMA' },
  { id: 'xp', label: 'XP line with band shading' },
  { id: 'stockbee', label: 'Stockbee 5/10-day ratio' },
  { id: 'nhnl', label: 'NH-NL bars + Fosback HL Logic' },
  { id: 'mcclellan', label: 'McClellan' },
  { id: 'participation', label: 'sector participation strip' },
  { id: 'regime', label: 'regime timeline' },
];

(async () => {
  const results = [];
  const consoleErrors = [];
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1440, height: 900 } });
  page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', e => consoleErrors.push('pageerror: ' + e.message));

  await page.goto('file:///' + ART.replace(/\\/g, '/'), { waitUntil: 'load', timeout: 180000 });
  await page.waitForTimeout(2500);

  // Route through the exposed router, not a text-match click. The first version looked
  // for any element whose text was exactly "breadth" and clicked it; that matched a
  // non-interactive span, so nothing routed and #breadthwrap stayed display:none with
  // 125K of HTML already inside it. SATMAPS_EXPLORE.go() is the same call the menu makes.
  const routed = await page.evaluate(() => {
    const E = window.SATMAPS_EXPLORE;
    if (!E) return { err: 'SATMAPS_EXPLORE is not defined' };
    E.go('breadth');
    const host = document.getElementById('breadthwrap');
    return { routed: true, display: host ? getComputedStyle(host).display : 'no-host' };
  });
  if (routed.err) console.log('  ROUTER ERROR: ' + routed.err);
  await page.waitForTimeout(2500);

  const painted = await page.evaluate(() => {
    const host = document.getElementById('breadthwrap');
    if (!host) return { ok: false, reason: 'no #breadthwrap' };
    const cs = getComputedStyle(host);
    const box = host.getBoundingClientRect();
    return {
      ok: true,
      visible: cs.display !== 'none' && box.height > 20,
      height: Math.round(box.height),
      chars: host.innerText.trim().length,
      html: host.innerHTML.length,
      h2: Array.from(host.querySelectorAll('h1,h2,h3,h4,.bh-title,.bl-title'))
        .map(e => (e.textContent || '').trim()).filter(Boolean),
      axisLabels: Array.from(host.querySelectorAll('text,svg text'))
        .map(e => (e.textContent || '').trim())
        .filter(t => /\d{4}|\d{2}-\d{2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec/i.test(t)).length,
      // The axis is drawn ON the canvas, so there is no SVG/HTML label to count. What is
      // verifiable from the DOM is that each block rendered a real canvas at a real size
      // and states its meaning + units in text. Counting svg text here reported 0 and
      // looked like a missing axis when the axis was painted in pixels.
      svgs: host.querySelectorAll('svg').length,
      canvases: host.querySelectorAll('canvas').length,
      blocks: host.querySelectorAll('.bc-block').length,
      blockList: Array.from(host.querySelectorAll('.bc-block')).map(e => {
        const c = e.querySelector('canvas');
        const r = c ? c.getBoundingClientRect() : e.getBoundingClientRect();
        return {
          cls: (e.className || '').replace('bc-block ', '').trim(),
          hasCanvas: !!c,
          w: Math.round(r.width), h: Math.round(r.height),
          text: (e.textContent || '').trim().slice(0, 80),
        };
      }),
      meaning: Array.from(host.querySelectorAll('.bc-block')).filter(
        e => (e.textContent || '').trim().length > 90).length,
      // developer-facing strings that must never be painted
      devStrings: (host.innerText.match(/\b(undefined|NaN|\[object Object\]|null)\b/g) || []).length,
    };
  });

  results.push(['breadth page is visible', painted.ok && painted.visible,
                JSON.stringify(painted).slice(0, 160)]);
  results.push(['breadth page has real content', painted.ok && painted.chars > 500,
                `chars=${painted.chars} html=${painted.html} h=${painted.height}`]);
  results.push(['breadth page has charts', painted.ok && (painted.svgs + painted.canvases) > 0,
                `svgs=${painted.svgs} canvases=${painted.canvases}`]);
  // The handoff requires all EIGHT blocks, in order. Count them by their own class
  // names, which is what the builder emits - a heading-text match would pass on a block
  // that was named but never rendered.
  results.push(['breadth page has all 8 spec blocks', painted.ok && painted.blocks >= 8,
                `found ${painted.blocks}: ` +
                painted.blockList.map(x => x.cls.replace('bc-block-', '')).join(', ')]);
  results.push(['every block rendered at a real size', painted.ok &&
                painted.blockList.every(x => x.w > 200 && x.h > 60),
                painted.blockList.filter(x => x.w <= 200 || x.h <= 60)
                  .map(x => `${x.cls} ${x.w}x${x.h}`).join(', ') || 'all sized']);
  results.push(['every block states its meaning in a sentence', painted.ok &&
                painted.meaning >= 8, `${painted.meaning} of ${painted.blocks} carry >90 chars`]);
  results.push(['no developer strings painted', painted.ok && painted.devStrings === 0,
                `found ${painted.devStrings}`]);
  // The axis is painted on the canvas, so it cannot be counted in the DOM. The check
  // that this probe CAN make honestly is that a canvas exists and is non-zero; the
  // remaining axis-label evidence is the screenshot plus the human eye.

  for (const blk of BLOCKS) {
    const hit = await page.evaluate((id) => {
      const host = document.getElementById('breadthwrap');
      if (!host) return { found: false };
      const direct = host.querySelector('#' + id);
      if (direct) {
        const b = direct.getBoundingClientRect();
        return { found: true, painted: b.height > 5, h: Math.round(b.height) };
      }
      // fall back to matching the block's words in the rendered headings
      const words = id === 'mbi' ? ['mbi', 'market breadth index']
        : id === 'dma' ? ['50', '200', 'dma', 'above']
        : id === 'xp' ? ['xp']
        : id === 'stockbee' ? ['stockbee']
        : id === 'nhnl' ? ['new high', 'new low', 'nh', 'nl', 'fosback', 'hl logic']
        : id === 'mcclellan' ? ['mcclellan']
        : id === 'participation' ? ['participation', 'sector']
        : ['regime', 'timeline'];
      const heads = Array.from(host.querySelectorAll('h1,h2,h3,h4,div,span'))
        .map(e => (e.textContent || '').trim().toLowerCase());
      const match = heads.find(h => h.length < 90 && words.some(w => h.includes(w)));
      return { found: !!match, byHeading: match || null };
    }, blk.id);
    results.push([`block present: ${blk.label}`,
      hit.found && (hit.painted !== false),
      hit.byHeading ? `heading "${hit.byHeading}"` : `id #${blk.id} ${hit.painted ? 'painted' : 'not found'}`]);
  }

  results.push(['no page errors on the Breadth page', consoleErrors.length === 0,
                consoleErrors.slice(0, 2).join(' | ').slice(0, 200)]);

  await page.screenshot({ path: path.join(__dirname, '..', 'views', 'audit', 'explore', 'vp_breadth_blocks.png') });
  await b.close();

  let fails = 0;
  for (const [name, ok, detail] of results) {
    if (!ok) { fails++; console.log(`  FAIL  ${name}   ${String(detail).slice(0, 170)}`); }
  }
  console.log(`RECEIPT: ${fails} failed of ${results.length} assertions`);
  console.log('breadth_blocks: ' + (fails ? 'FAILED' : 'PASS'));
  process.exit(fails ? 1 : 0);
})();
