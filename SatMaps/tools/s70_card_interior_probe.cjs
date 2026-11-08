/*
 * Why are all four proposal cards exactly 96px tall?
 *
 * The mech probe's V70-02 check "no equal-height stretch wasting card interiors"
 * FAILED with heights [96,96,96,96] on orch18. Two opposite defects produce an
 * identical number: (a) a grid/stretch equalising them and padding the short
 * ones, or (b) content CLAMPED so a rich card (plan bar + 2 thesis lines) is
 * cropped to the same box as an empty refusal card. (a) is what the audit
 * complained about; (b) would be worse - silently hidden data. This probe
 * measures scrollHeight vs clientHeight per card and reports which blocks each
 * card actually contains, so the two are told apart by measurement.
 *
 * CLI: <node> tools/s70_card_interior_probe.cjs <artifact.html> [outdir]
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
const OUT = process.argv[3] || path.join(REPO, "views", "audit", "s70", "cardbox");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", e => errs.push(String(e)));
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

  const rows = await page.evaluate(() => {
    const sheet = document.getElementById("analyst-sheet");
    if (!sheet) return null;
    const cs = getComputedStyle;
    const cards = [...sheet.querySelectorAll(".an-card")];
    const list = cards[0] ? cards[0].parentElement : null;
    return {
      listStyle: list ? { display: cs(list).display, flexDir: cs(list).flexDirection, alignItems: cs(list).alignItems, height: cs(list).height } : null,
      cardCss: cards[0] ? {
        display: cs(cards[0]).display, height: cs(cards[0]).height, minHeight: cs(cards[0]).minHeight,
        maxHeight: cs(cards[0]).maxHeight, overflow: cs(cards[0]).overflow,
      } : null,
      cards: cards.map((c) => {
        const r = c.getBoundingClientRect();
        /* every direct child block, with the box the browser actually gave it */
        const kids = [...c.children].map(k => {
          const kr = k.getBoundingClientRect();
          return {
            cls: k.className || k.tagName,
            h: Math.round(kr.height),
            sh: k.scrollHeight,
            clipped: k.scrollHeight - k.clientHeight > 1,
            overflowY: cs(k).overflowY,
          };
        });
        const deep = [...c.querySelectorAll("*")].filter(e => e.scrollHeight - e.clientHeight > 1)
          .map(e => ({ cls: e.className || e.tagName, sh: e.scrollHeight, ch: e.clientHeight, overflowY: cs(e).overflowY }));
        return {
          symbol: (c.querySelector(".an-tick") || {}).textContent || "?",
          h: Math.round(r.height), scrollH: c.scrollHeight, clientH: c.clientHeight,
          overflowY: cs(c).overflowY,
          verticallyClipped: c.scrollHeight - c.clientHeight > 1,
          hasPlanBar: !!c.querySelector(".an-planbar, .an-planbar-svg"),
          hasThesis: !!c.querySelector(".an-thesis"),
          thesisItems: c.querySelectorAll(".an-thesis li").length,
          text: (c.innerText || "").replace(/\s+/g, " ").slice(0, 90),
          kids, deepClipped: deep,
        };
      }),
    };
  });
  fs.writeFileSync(path.join(OUT, "card_interior_report.json"), JSON.stringify({ artifact, errs, ...rows }, null, 1));
  console.log(JSON.stringify({ listStyle: rows && rows.listStyle, cardCss: rows && rows.cardCss, pageErrors: errs }, null, 1));
  if (rows) {
    for (const c of rows.cards) {
      console.log(`\n${c.symbol}  h=${c.h} scrollH=${c.scrollH} clientH=${c.clientH} clipped=${c.verticallyClipped} planBar=${c.hasPlanBar} thesisItems=${c.thesisItems}`);
      for (const k of c.kids) console.log(`   - ${k.cls}  h=${k.h} sh=${k.sh} clipped=${k.clipped} ovf=${k.overflowY}`);
      for (const d of c.deepClipped) console.log(`   ! DEEP CLIPPED ${d.cls} sh=${d.sh} ch=${d.ch} ovf=${d.overflowY}`);
    }
  }
  await page.screenshot({ path: path.join(OUT, "s70_cards_1600.png") });
  await browser.close();
  console.log("\nscreenshot:", path.join(OUT, "s70_cards_1600.png"));
})().catch(e => { console.error("FATAL", e); process.exit(1); });
