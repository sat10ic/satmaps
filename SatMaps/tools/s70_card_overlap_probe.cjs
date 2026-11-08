/*
 * Are the four proposal cards OVERLAPPING? The mech probe read every card as
 * exactly 96px tall while their descendants span ~357px each. If the cards are
 * flex items that shrank inside a height-constrained column, their boxes
 * overlap and the sheet renders a pile. This measures card rects, pairwise
 * overlap, and the constraint chain above .an-cards (heights / flex / grid rows)
 * to locate what pinned the height.
 *
 * CLI: <node> tools/s70_card_overlap_probe.cjs <artifact.html> [outdir]
 */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();
const artifact = process.argv[2];
const OUT = process.argv[3] || path.join(REPO, "views", "audit", "s70", "overlap");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.evaluate((fx) => {
    window.__S70_FIXTURES = fx;
    window.__SATMAPS_S69_PACK__ = fx.ready.pack;
    window.__SATMAPS_S69_REPORT__ = fx.ready.report;
    window.__SATMAPS_BUILD_HASH__ = fx.ready.build_hash;
    window.__SATMAPS_S70_OVERRIDE__ = null;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, FIX);
  await page.waitForTimeout(600);
  await page.evaluate(() => window.SatMapsAnalyst.openSheet());
  await page.waitForTimeout(800);

  const out = await page.evaluate(() => {
    const cs = getComputedStyle;
    const sheet = document.getElementById("analyst-sheet");
    const cards = [...sheet.querySelectorAll(".an-card")];
    const rects = cards.map(c => {
      const r = c.getBoundingClientRect();
      const last = c.querySelector(".an-acts");
      const lr = last ? last.getBoundingClientRect() : null;
      return {
        sym: (c.querySelector(".an-tick") || c.querySelector(".an-verdict") || {}).textContent || "?",
        top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height),
        contentBottom: lr ? Math.round(lr.bottom) : null,
        flexShrink: cs(c).flexShrink, flexGrow: cs(c).flexGrow, flexBasis: cs(c).flexBasis,
        position: cs(c).position,
      };
    });
    const overlaps = [];
    for (let i = 0; i < rects.length - 1; i++) {
      const a = rects[i], b = rects[i + 1];
      const ov = Math.min(a.contentBottom ?? a.bottom, b.bottom) - Math.max(a.top, b.top);
      overlaps.push({ pair: i + "->" + (i + 1), overlapPx: ov, cardsCollide: ov > 2 });
    }
    /* the chain above .an-cards that could pin a height */
    const chain = [];
    let n = cards[0] ? cards[0].parentElement : null;
    while (n && n !== document.body && chain.length < 8) {
      const r = n.getBoundingClientRect();
      chain.push({
        tag: n.tagName, cls: typeof n.className === "string" ? n.className : "",
        h: Math.round(r.height), sh: n.scrollHeight, ch: n.clientHeight,
        display: cs(n).display, flexDir: cs(n).flexDirection, alignItems: cs(n).alignItems,
        overflowY: cs(n).overflowY,
        gridTemplateRows: cs(n).gridTemplateRows,
        height: cs(n).height, minHeight: cs(n).minHeight, maxHeight: cs(n).maxHeight,
        flex: cs(n).flex,
      });
      n = n.parentElement;
    }
    /* hit-test: what element is actually at the centre of each card's box? if
       the answer is not that card or its descendant, something covers it. */
    const hits = cards.map(c => {
      const r = c.getBoundingClientRect();
      const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      return { sym: (c.querySelector(".an-tick") || {}).textContent || "?", topEl: el ? (el.tagName + "." + (el.className || "")) : null, insideCard: !!(el && c.contains(el)) };
    });
    return { rects, overlaps, chain, hits, viewportH: window.innerHeight, listScrollH: cards[0] ? cards[0].parentElement.scrollHeight : null };
  });
  fs.writeFileSync(path.join(OUT, "card_overlap_report.json"), JSON.stringify({ artifact, ...out }, null, 1));
  console.log(JSON.stringify(out, null, 1));
  /* element-scoped shot of the card list, plus the full sheet */
  const sheetEl = await page.$(".an-cards");
  if (sheetEl) await sheetEl.screenshot({ path: path.join(OUT, "cards_list_1600.png") });
  const cardsEl = await page.$$(".an-card");
  if (cardsEl[0]) await cardsEl[0].screenshot({ path: path.join(OUT, "card0_1600.png") });
  await page.screenshot({ path: path.join(OUT, "sheet_1600.png") });
  await browser.close();
  console.log("\nshots:", path.join(OUT, "cards_list_1600.png"), "|", path.join(OUT, "sheet_1600.png"));
})().catch(e => { console.error("FATAL", e); process.exit(1); });
