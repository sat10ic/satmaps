/*
 * S-70 / V70-02 card geometry probe.  Measures, per proposal card: total height,
 * the height of every direct child block, and how much of the card is EMPTY
 * (no painted child box) at the default collapsed state.  The owner audit found
 * "short WATCH cards inherit large blank lower regions"; the fix moved the grid
 * to a single column but the card interior was never re-measured.
 *
 * CLI: <node> tools/s70_card_geometry_probe.cjs <artifact.html> [outdir]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2];
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s70/cardgeom");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  const d = FIX.ready;
  await page.evaluate((doc) => {
    window.__SATMAPS_S69_PACK__ = doc.pack || null;
    window.__SATMAPS_S69_REPORT__ = doc.report || null;
    window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = doc.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach((n) => n.parentNode && n.parentNode.removeChild(n));
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, d);
  await page.waitForTimeout(400);
  await page.evaluate(() => { const b = document.getElementById("btn-open-briefing"); if (b) b.click(); });
  await page.waitForTimeout(700);

  const out = await page.evaluate(() => {
    const cards = Array.from(document.querySelectorAll(".an-card"));
    return {
      cardCount: cards.length,
      cards: cards.map((c) => {
        const bb = c.getBoundingClientRect();
        const kids = Array.from(c.children).map((k) => {
          const kb = k.getBoundingClientRect();
          const cs = getComputedStyle(k);
          return {
            cls: String(k.getAttribute("class") || k.tagName.toLowerCase()).slice(0, 60),
            tag: k.tagName.toLowerCase(),
            open: k.tagName.toLowerCase() === "details" ? k.open : null,
            y: +kb.y.toFixed(1), h: +kb.height.toFixed(1),
            display: cs.display,
          };
        });
        /* the largest vertical gap between consecutive visible child boxes =
           dead space in the card */
        const vis = kids.filter((k) => k.display !== "none" && k.h > 0).sort((a, b) => a.y - b.y);
        let maxGap = 0, gapAt = null;
        for (let i = 1; i < vis.length; i++) {
          const g = vis[i].y - (vis[i - 1].y + vis[i - 1].h);
          if (g > maxGap) { maxGap = g; gapAt = vis[i].cls; }
        }
        return {
          cls: String(c.getAttribute("class") || ""),
          text: c.textContent.replace(/\s+/g, " ").trim().slice(0, 90),
          y: +bb.y.toFixed(1), h: +bb.height.toFixed(1), w: +bb.width.toFixed(1),
          childCount: kids.length,
          kids,
          maxGapPx: +maxGap.toFixed(1), gapAt,
        };
      }),
      layout: (() => {
        const l = document.querySelector(".an-layout");
        const m = document.querySelector(".an-main");
        const r = document.querySelector(".an-rail");
        const g = (n) => { if (!n) return null; const b = n.getBoundingClientRect(); const cs = getComputedStyle(n); return { x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), cols: cs.gridTemplateColumns }; };
        return { layout: g(l), main: g(m), rail: g(r), cardsBox: g(document.querySelector(".an-cards")) };
      })(),
      planbarsVisible: (() => {
        /* is any plan bar actually painted in the default state? */
        return Array.from(document.querySelectorAll(".an-planbar")).map((p) => {
          const bb = p.getBoundingClientRect();
          let vis = p;
          let hidden = false;
          while (vis) { if (vis.tagName && vis.tagName.toLowerCase() === "details" && !vis.open) hidden = true; vis = vis.parentElement; }
          const cs = getComputedStyle(p);
          return { w: +bb.width.toFixed(1), h: +bb.height.toFixed(1), inCollapsedDetails: hidden, display: cs.display };
        });
      })(),
    };
  });

  await page.screenshot({ path: path.join(OUT, "s70_card_geometry_1600.png") });
  fs.writeFileSync(path.join(OUT, "s70_card_geometry_report.json"), JSON.stringify({ artifact, at: new Date().toISOString(), out, errs }, null, 2));
  await browser.close();
  console.log(JSON.stringify(out, null, 2));
})();
