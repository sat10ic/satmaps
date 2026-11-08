/* One-shot DOM read of the budget-paused sheet. Vision and the render check
   disagreed on the cap figure (Rs1,90,000 vs Rs1,00,000); this prints the actual
   text nodes so the number is settled by the DOM, not by pixels (DEC-092). */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "node_modules", "playwright"),
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();

const artifact = process.argv[2];
const state = process.argv[3] || "budget";
const OUT = process.argv[4];
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", e => errs.push(String(e)));
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(600);

  const doc = FIX[state] || {};
  await page.evaluate((d) => {
    window.__SATMAPS_S69_PACK__ = d.pack || null;
    window.__SATMAPS_S69_REPORT__ = d.report || null;
    window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = d.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach(n => n.parentNode && n.parentNode.removeChild(n));
    const b = document.getElementById("btn-open-briefing");
    const dot = b && b.querySelector(".an-dot"); if (dot) dot.hidden = true;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, doc);
  await page.waitForTimeout(400);
  await page.evaluate(() => { if (window.SatMapsAnalyst && window.SatMapsAnalyst.openSheet) window.SatMapsAnalyst.openSheet(); });
  await page.waitForTimeout(550);

  const out = await page.evaluate(() => {
    const root = document.getElementById("analyst-sheet");
    if (!root) return null;
    const grab = (sel) => Array.from(root.querySelectorAll(sel)).map(n => ({
      cls: n.className || n.classList.value || "",
      text: (n.textContent || "").replace(/\s+/g, " ").trim(),
    }));
    const cs = (sel) => {
      const n = root.querySelector(sel);
      if (!n) return null;
      const s = getComputedStyle(n);
      return { fg: s.color, bg: s.backgroundColor, fontSize: s.fontSize };
    };
    return {
      rupeeLines: (root.innerText.match(/.*₹.*/g) || []).map(s => s.trim()),
      railBlocks: grab(".an-rail .an-blk .an-bh"),
      budgetLegend: grab(".an-bm-lg span"),
      confidence: grab(".an-ct b"),
      heading: cs(".an-root-h h2"),
      railRect: (() => { const r = root.querySelector(".an-rail"); if (!r) return null;
        const b = r.getBoundingClientRect(); return { x: Math.round(b.x), w: Math.round(b.width), h: Math.round(b.height) }; })(),
      mainRect: (() => { const r = root.querySelector(".an-main"); if (!r) return null;
        const b = r.getBoundingClientRect(); return { x: Math.round(b.x), w: Math.round(b.width), h: Math.round(b.height) }; })(),
      scrollW: root.scrollWidth, clientW: root.clientWidth,
    };
  });
  out.pageErrors = errs;
  if (OUT) fs.writeFileSync(OUT, JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out, null, 2));
  await browser.close();
})();