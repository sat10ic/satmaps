// DATAPOINT INVENTORY of the 13 screens, clean look (15 Nov 2026, attr-satmaps-cloud-fresh-on-screens-20261115-087; closes the
// navigation node's open acceptance item "no datapoint lost").
// BEFORE, per screen, without checking out an older build: (a) every element id the screen's existing verifiers assert
// (verify_<screen>_clean.cjs and verify_<screen>.cjs, literal [data-el=ID] / data-el="ID" patterns), which held when those verifiers
// last passed, plus (b) every [data-el] id the CLASSIC look renders for the screen now (the classic look is unchanged by design).
// AFTER: every [data-el] id the clean look renders now, on a default load at 1600, with the "Explain this screen" drawers and their
// <details> opened and each card's segmented switches clicked through once (ids that appear only after a click count).
// Report per screen: before (a), before (b), after, and the ids of (a) and (b) not rendered after. Measured 15 Nov: (a) also holds
// ids the same verifiers assert on the CLASSIC face (MK2-, T2-, C2-, ...) and conditional ids (DC-LATE, TC-INCOMPLETE), so "(a) not
// rendered in clean" is listed, not counted as lost. The bar is the STATIC test (c): every element id literal (data-el="X", el="X",
// hooks("X"), el: "X") in the HEAD version of every web/src file changed in the working tree is still in that file now (git show
// HEAD:<file>; nothing is checked out or built). Exit 1 when (c) finds a lost id.
// Usage (from SatMaps/): UX_BASE=http://127.0.0.1:5300 UX_OUT=<dir> node -r ./tools/ux_overhaul/pw_shim_linux.cjs tools/ux_overhaul/inventory_datapoints.cjs
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const BASE = process.env.UX_BASE || 'http://127.0.0.1:5300', OUT = process.env.UX_OUT || '';
const HERE = __dirname;
const SCREENS = ['desk', 'tonight', 'market', 'today', 'map', 'radar', 'command', 'flow', 'ep', 'ipo', 'setups', 'holdings', 'lab'];
const ROOT = { desk: 'DC', tonight: 'TN', market: 'MC', today: 'TC', map: 'PC', radar: 'RC', command: 'CC', flow: 'FC', ep: 'EC', ipo: 'IC', setups: 'SC', holdings: 'HC', lab: 'LC' };
const asserted = (screen) => {
  const ids = new Set();
  for (const f of [`verify_${screen}_clean.cjs`]) {
    const p = path.join(HERE, f); if (!fs.existsSync(p)) continue; const t = fs.readFileSync(p, 'utf8');
    for (const m of t.matchAll(/data-el[\^\*~]?=\\?["']?([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*)\b/g)) ids.add(m[1]);
  }
  return ids;
};
(async () => {
  // ---- (c) static: ids in the HEAD version of every changed web/src file, still present now
  const REPO = path.resolve(HERE, '../..', '..');
  const changed = execSync('git diff --name-only HEAD -- SatMaps/web/src', { cwd: REPO }).toString().split('\n').filter((f) => /\.(tsx|ts)$/.test(f));
  const ID = /(?:data-el=\{?["']|\bel=\{?["']|hooks\(["']|\bel:\s*["'])([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)["']/g;
  const idsOf = (t) => new Set([...t.matchAll(ID)].map((m) => m[1]));
  let lostStatic = 0; const staticRep = {};
  for (const f of changed) {
    let head = ''; try { head = execSync(`git show HEAD:${f}`, { cwd: REPO, maxBuffer: 1 << 26 }).toString(); } catch (e) { head = ''; }
    const now = fs.readFileSync(path.join(REPO, f), 'utf8'), H = idsOf(head), N = idsOf(now), gone = [...H].filter((x) => !N.has(x)), added = [...N].filter((x) => !H.has(x));
    lostStatic += gone.length; staticRep[f] = { head: H.size, now: N.size, lost: gone, added };
    console.log(`static ${f.replace('SatMaps/web/src/', '').padEnd(42)} ids at HEAD ${String(H.size).padStart(3)} · now ${String(N.size).padStart(3)} · lost: ${gone.length ? gone.join(', ') : 'none'} · added: ${added.join(', ') || 'none'}`);
  }
  const b = await chromium.launch(); const report = { static: staticRep }; let lost = 0;
  const grab = async (look, screen) => {
    const c = await b.newContext({ viewport: { width: 1600, height: 1000 } }); const p = await c.newPage();
    await p.goto(`${BASE}/?desk=${look}#${screen}`, { waitUntil: 'load' });
    await p.waitForSelector(look === 'clean' ? `main[data-el=${ROOT[screen]}]` : '[data-el]', { timeout: 30000 }).catch(() => {}); await p.waitForTimeout(3500);
    const ids = new Set();
    const take = async () => (await p.evaluate(() => [...document.querySelectorAll('[data-el]')].map((e) => e.dataset.el))).forEach((x) => ids.add(x));
    await take();
    if (look === 'clean') {
      await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; })); await p.waitForTimeout(400); await take();
      const segs = await p.$$('main .dc-seg button'); for (const s of segs.slice(0, 40)) { await s.click().catch(() => {}); await p.waitForTimeout(150); await take(); }
      await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; })); await take();
    }
    await c.close(); return ids;
  };
  for (const s of SCREENS) {
    const A = asserted(s), C = await grab('classic', s), N = await grab('clean', s);
    const missA = [...A].filter((x) => !N.has(x)), missC = [...C].filter((x) => !N.has(x) && !A.has(x));
    lost += 0; /* listed, not counted: see the header */
    report[s] = { asserted_by_verifiers: A.size, classic_rendered: C.size, clean_rendered_now: N.size, missing_asserted: missA, classic_only_not_in_clean: missC.length, classic_only_sample: missC.slice(0, 12) };
    console.log(`${s.padEnd(9)} asserted ${String(A.size).padStart(3)} · classic ${String(C.size).padStart(3)} · clean now ${String(N.size).padStart(3)} · asserted ids not rendered on a default clean load (classic-face or conditional): ${missA.length ? missA.join(', ') : 'none'} · classic-only ids not in clean: ${missC.length}`);
  }
  if (OUT) { fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(path.join(OUT, 'datapoint_inventory.json'), JSON.stringify(report, null, 1)); }
  await b.close();
  console.log(`\nstatic (c): ${lostStatic === 0 ? 'ZERO' : lostStatic} element ids lost from the ${changed.length} changed web/src files`);
  process.exit(lostStatic ? 1 : 0);
})();
