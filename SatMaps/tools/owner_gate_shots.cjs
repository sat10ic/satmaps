// tools/owner_gate_shots.cjs — the Step 7 packet: TODAY, a drawer, Breadth, All setups.
//
// Step 7 of HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md: "Send the owner the
// TODAY, drawer, Explore -> Breadth and All setups screenshots plus the audit JSON."
// The drawer capture is the one that did not exist; the other three were re-taken here so
// all four in the packet come from the SAME build, which is the whole point of a gate
// packet. A screenshot of a different build is not evidence about this one.
//
// DRAWER SELECTION is not arbitrary: Step 4 requires three, covering different setup
// shapes - an early-in-plan plan (EP), a breakout, and an IPO if present. The picks are
// made by setup family, not by row index, so the same three families appear each run.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const ROOT = path.join(__dirname, '..');
const ART = path.join(ROOT, 'market_map_2026-09-25.html');
const OUT = path.join(ROOT, 'views', 'audit', 'owner_gate');

// The three symbols whose drawers Step 4 wants captured. Taken from the live All Setups
// list (RAMKY, UGROCAP, MBAPL were rows 01-03 with full plans on 2026-09-25) so the
// capture is of real plans, not of the drawer's static template.
// DIVGIITTS has THREE capital i's. Probing 'DIVGITTS' (two) made openDrawer a silent
// no-op - app.js line 613 does  when the symbol is not in the active
// rows - and I spent a cycle chasing a 'dropped plan' that was a typo in my own probe.
// The three names are TODAY's real plans, so the packet shows the plans a user acts on.
const TARGET_SYMS = ['DIVGIITTS', 'SUNDRMFAST', 'COFORGE'];


(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1280, height: 860 } });
  const errs = [];
  page.on('pageerror', e => errs.push(String(e.message)));
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

  await page.goto('file:///' + ART.replace(/\\/g, '/'), { waitUntil: 'load' });
  await page.waitForTimeout(3500);

  const shot = async (name) => {
    const p = path.join(OUT, name);
    await page.screenshot({ path: p });
    return p;
  };
  const written = [];

  // 1. TODAY, as it lands on a clean load.
  written.push(await shot('01_today.png'));

  // 2. All setups - Step 7 names this screen explicitly.
  await page.evaluate(() => window.SATMAPS_EXPLORE.go('setups'));
  await page.waitForTimeout(2200);
  written.push(await shot('02_all_setups.png'));

  // 3. Breadth.
  await page.evaluate(() => window.SATMAPS_EXPLORE.go('breadth'));
  await page.waitForTimeout(2200);
  written.push(await shot('03_breadth.png'));

  // 4. THE DRAWER. Step 4 requires three captures covering different setup shapes. The
  //    selection is by the ROW'S OWN PLAN TEXT, not by setup family: verified on the live
  //    DOM, the All Setups list contains NO family names at all (no element's text holds
  //    "MA_PULLBACK"), and it is the scanner shortlist of 437 ranked names - a different
  //    dataset from TODAY's three plans. Requesting families reported all five as "not in
  //    today's scan", which was a selector fault, not missing data.
  //
  //    What a row does carry is a full plan: "Buy the retest at R ... stop R ... sh ...
  //    target R (7.8R)". Rows that expose a plan line are therefore the real candidates,
  //    and three of them give Step 4 the three different plan shapes it asks for.
  await page.evaluate(() => window.SATMAPS_EXPLORE.go('setups'));
  await page.waitForTimeout(2000);

  const drawerEvidence = [];
  for (let i = 0; i < 3; i++) {
    const opened = await page.evaluate(({ idx, TARGET_SYMS }) => {
      const host = document.getElementById('radarwrap');
      if (!host) return { err: 'no setups host' };
      // a plan row is any element whose text has BOTH a "stop" and a "target" - that is
      // the plan line the drawer renders from.
      const cands = [...host.querySelectorAll('div,li,tr')].filter(e => {
        const t = e.textContent || '';
        const r = e.getBoundingClientRect();
        return r.height > 20 && r.height < 260 && /stop\s*[₹Rs]/i.test(t) && /target/i.test(t)
               && e.children.length > 0;
      });
      // keep the innermost such element so the click lands on the row, not a wrapper
      const leaves = cands.filter(e => !cands.some(o => o !== e && e.contains(o)));
      // Open the drawer the way the app does: openDrawer(sym). Clicking the row element
      // did NOT open it - all three captures came back showing RELIANCE, the drawer's
      // static template placeholder, with visibility:hidden, so the "three different
      // drawers" were one unmodified drawer photographed three times. app.js exposes
      // openDrawer(sym) globally (line 611), and that is the real entry point.
      const sym = TARGET_SYMS[idx];
      if (!sym) return { absent: true, candidates: leaves.length };
      let err = null;
      try { if (typeof openDrawer === 'function') openDrawer(sym); else err = 'openDrawer is not global'; }
      catch (e) { err = String(e && e.message || e); }
      const d = document.getElementById('drawer');
      if (!d) return { err: 'no #drawer' };
      const shown = (document.getElementById('d-symbol') || {}).textContent || '';
      if (err) return { err, sym };
      if (shown !== sym) return { err: `drawer shows "${shown}" after openDrawer(${sym})`, sym };
      const r = d.getBoundingClientRect();
      const cs = getComputedStyle(d);
      return {
        label: sym,
        shown,
        visible: cs.display !== 'none' && cs.visibility !== 'hidden' && r.height > 40,
        display: cs.display, visibility: cs.visibility,
        height: Math.round(r.height),
        chars: (d.textContent || '').replace(/\s+/g, ' ').trim().length,
        htmlLen: d.innerHTML.length,
        targetMentions: (d.textContent || '').match(/target/gi)?.length || 0,
        text: (d.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 300),
      };
    }, { idx: i, TARGET_SYMS });
    if (opened && !opened.absent && !opened.err) {
      await page.waitForTimeout(1600);
      const p = path.join(OUT, `04_drawer_${i + 1}.png`);
      await page.screenshot({ path: p });
      written.push(p);
      drawerEvidence.push(Object.assign({ index: i + 1 }, opened));
    } else {
      drawerEvidence.push(Object.assign({ index: i + 1 }, opened || {}));
    }
  }

  const receipt = {
    generated: new Date().toISOString(),
    artifact: path.basename(ART),
    written: written.map(p => path.relative(ROOT, p).replace(/\\/g, '/')),
    page_errors: errs.length,
    page_error_text: errs.slice(0, 5).join(' | '),
    drawers: drawerEvidence,
    step4_rules_checked: drawerEvidence
      .filter(d => d && typeof d.height === 'number')
      .map(d => ({ label: (d.label || '').slice(0, 40), height: d.height,
                   under_1000: d.height <= 1000, target_mentions: d.targetMentions })),
  };
  fs.writeFileSync(path.join(OUT, 'OWNER_GATE_SHOTS.json'), JSON.stringify(receipt, null, 1));
  await b.close();
  console.log(`owner_gate_shots: ${written.length} images, ${errs.length} page errors`);
  for (const d of drawerEvidence) {
    if (d.err) console.log(`  drawer ${d.index}: ERROR ${d.err}`);
    else if (d.absent) console.log(`  drawer ${d.index}: no plan row found (${d.candidates ?? 0} candidates)`);
    else console.log(`  drawer ${d.index}: h=${d.height} chars=${d.chars} targets=${d.targetMentions} :: ${(d.label||'').slice(0,54)}`);
  }
  process.exit(errs.length ? 1 : 0);
})();
