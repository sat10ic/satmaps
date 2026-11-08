/*
 * Dump the real DOM of ONE .an-card plus the geometry of every block inside it,
 * so a fixed-height / equal-height reading can be told apart from natural
 * content height. Prints the card's outerHTML (structure) and a per-descendant
 * box table. Read-only; no assertions, this is a diagnostic.
 *
 * CLI: <node> tools/s70_card_dom_dump.cjs <artifact.html> [outdir]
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
const OUT = process.argv[3] || path.join(REPO, "views", "audit", "s70", "carddom");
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
    const sheet = document.getElementById("analyst-sheet");
    const cards = [...sheet.querySelectorAll(".an-card")];
    const box = (e) => {
      const r = e.getBoundingClientRect();
      return { y: Math.round(r.top), h: Math.round(r.height), w: Math.round(r.width) };
    };
    const detail = cards.map(c => {
      const rows = [];
      for (const e of c.querySelectorAll("*")) {
        const b = box(e);
        rows.push({
          tag: e.tagName, cls: typeof e.className === "string" ? e.className : e.getAttribute("class") || "",
          ...b,
          disp: getComputedStyle(e).display,
          vis: getComputedStyle(e).visibility,
          open: e.tagName === "DETAILS" ? e.open : undefined,
        });
      }
      return { html: c.outerHTML, rows };
    });
    /* which CSS rules actually set height on .an-card, from the STYLESHEETS the
       artifact ships - not from the repo copy, which may differ. */
    const rules = [];
    for (const ss of document.styleSheets) {
      let list; try { list = ss.cssRules; } catch (_) { continue; }
      for (const r of list) {
        if (r.selectorText && /\.an-card\b/.test(r.selectorText) && /height|min-height|max-height|display|flex/.test(r.cssText))
          rules.push(r.cssText);
      }
    }
    return { n: cards.length, detail, rules };
  });
  fs.writeFileSync(path.join(OUT, "card_dom.json"), JSON.stringify(out, null, 1));
  console.log("cards:", out.n);
  console.log("\n--- css rules matching .an-card with height/display ---");
  out.rules.forEach(r => console.log("  " + r));
  console.log("\n--- card 1 box table (tag .cls @ y h w [display]) ---");
  out.detail[0].rows.forEach(r => console.log(`  ${String(r.y).padStart(5)} ${String(r.h).padStart(4)} ${String(r.w).padStart(4)} ${r.tag}.${r.cls} [${r.disp}${r.open !== undefined ? " open=" + r.open : ""}]`));
  console.log("\n--- card 1 HTML ---\n" + out.detail[0].html.slice(0, 4000));
  await browser.close();
})().catch(e => { console.error("FATAL", e); process.exit(1); });
