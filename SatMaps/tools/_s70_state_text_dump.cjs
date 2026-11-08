const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();
const artifact = process.argv[2];
const FIX = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const state = process.argv[4];

(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(700);
  const doc = FIX[state] || {};
  await page.evaluate((d) => {
    window.__SATMAPS_S69_PACK__ = d.pack || null;
    window.__SATMAPS_S69_REPORT__ = d.report || null;
    window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = d.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach(n => n.parentNode && n.parentNode.removeChild(n));
    if (window.SatMapsAnalyst && window.SatMapsAnalyst.boot) window.SatMapsAnalyst.boot();
  }, doc);
  await page.waitForTimeout(400);
  await page.evaluate(() => { if (window.SatMapsAnalyst && window.SatMapsAnalyst.openSheet) window.SatMapsAnalyst.openSheet(); });
  await page.waitForTimeout(600);
  const out = await page.evaluate(() => {
    const root = document.getElementById('analyst-sheet');
    if (!root) return { text: null };
    return {
      text: (root.innerText || '').replace(/\n{2,}/g, '\n'),
      resolvedState: window.SatMapsAnalyst ? String(window.SatMapsAnalyst.resolveState && window.SatMapsAnalyst.resolveState().state) : '?',
      hasGate: !!root.querySelector('.an-gate, [data-role="analyst-gate"]'),
      classes: root.className,
    };
  });
  console.log(JSON.stringify(out, null, 1));
  await b.close();
})();
