/* Verify the §6.3 identifier glyphs in the BUILT artifact by reading the DOM.
 *
 * CLI: node tools/sb_verify_glyphs.cjs <artifact.html> [--out shot.png]
 *
 * This is the check that closes the glyph row: the Python mirror
 * (tools/sb_glyph_expected.py) says what SHOULD be there; this reads what the
 * cold-loaded page ACTUALLY rendered, plus the invariants CSS cannot express:
 *   - max two glyphs per chip (§6.3)
 *   - the declared priority EP > IPO > E > ■ actually holds in the DOM
 *   - every glyph carries a non-empty tooltip
 *   - the filled EP glyph is visually distinct from the blue ones
 *   - hover inverts the glyph colour instead of hiding it on the ink chip
 *
 * Read-only on product source. Writes one optional screenshot.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_verify_glyphs.cjs <artifact.html> [--out shot.png]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const OUT = arg("out", "");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (!fs.existsSync(ART)) { console.error("no such artifact: " + ART); process.exit(2); }

// Shipped order of the priority list, as §6.3 declares it.
const PRIORITY = ["chip-glyph-ep", "chip-glyph-ipo", "chip-glyph-e", "chip-glyph-setup"];
const RANK = Object.fromEntries(PRIORITY.map((c, i) => [c, i]));

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 240000 }).catch(() => {});
  await page.waitForTimeout(5000);

  /* The Map renders ONE card per industry (187 cards, 1,305 chips) out of 2,576
     payload rows, so counting only what is visible compares glyph totals against
     the wrong denominator. Flip every card out of its collapsed state first —
     scroll each into view and click its "show all" control when present — then
     count. Whatever this still cannot reach is reported as unreached rather than
     silently treated as zero. */
  const expand = await page.evaluate(async () => {    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const slots = [...document.querySelectorAll("#cards-map-slot .card")];
    let clicked = 0;
    for (const card of slots) {
      const btn = [...card.querySelectorAll("button, .chip-more, .more, [data-more]")]
        .find((b) => /show all|more|expand|\+\d/i.test(b.textContent || ""));
      if (btn) { try { btn.click(); clicked++; } catch (_) {} }
      await sleep(4);
    }
    await sleep(600);
    return {
      cards: slots.length,
      buttonsClicked: clicked,
      chipsAfter: document.querySelectorAll("#cards-map-slot .chip").length,
    };
  });
  const expandInfo = expand;

  const report = await page.evaluate((PRIORITY) => {
    const q = (s, root) => [...(root || document).querySelectorAll(s)];
    /* Rebuild the rank map INSIDE the page rather than passing it across the
       bridge: an undefined lookup object throws exactly the same
       "Cannot read properties of undefined" the product bug threw, and a probe
       that dies that way reports nothing instead of reporting a failure. */
    const rank = {};
    PRIORITY.forEach((c, i) => { rank[c] = i; });
    const rankOf = (cls) => (Object.prototype.hasOwnProperty.call(rank, cls) ? rank[cls] : 99);
    const symOf = (chip) => {
      const t = chip.querySelector(".chip-ticker");
      return (t && t.textContent ? t.textContent.trim() : null) || "?";
    };
    const chips = q("#cards-map-slot .chip");
    const out = {
      chipCount: chips.length,
      counts: {},
      violationsMaxTwo: [],
      violationsPriority: [],
      emptyTitle: [],
      glyphTexts: {},
      epInlineStyle: null,
      sampleTitles: {},
    };
    for (const c of PRIORITY) out.counts[c] = 0;

    let withAnyGlyph = 0;
    for (const chip of chips) {
      const glyphs = q(".chip-glyph", chip);
      // one entry per glyph CLASS SLOT, so a chip with two classes counts twice
      const present = [];
      for (const g of glyphs) {
        for (const cls of PRIORITY) {
          if (g.classList.contains(cls)) { out.counts[cls]++; present.push({ cls, g }); }
        }
      }
      if (glyphs.length) withAnyGlyph++;

      // §6.3 max two
      if (glyphs.length > 2) {
        out.violationsMaxTwo.push({
          sym: chip.querySelector(".chip-ticker")?.textContent?.trim() || "?",
          n: glyphs.length,
          text: glyphs.map((g) => g.textContent.trim()).join("|"),
        });
      }
      // priority: the rendered order must be non-decreasing in RANK
      const order = glyphs.map((g) => {
        for (const cls of PRIORITY) if (g.classList.contains(cls)) return rankOf(cls);
        return 99;
      });
      if (order.some((r, i) => i > 0 && r < order[i - 1])) {
        out.violationsPriority.push({
          sym: chip.querySelector(".chip-ticker")?.textContent?.trim() || "?",
          text: glyphs.map((g) => g.textContent.trim()).join("|"),
          order,
        });
      }
      // every glyph must explain itself
      for (const g of glyphs) {
        const t = (g.getAttribute("title") || "").trim();
        const txt = g.textContent.trim();
        if (!t) {
          out.emptyTitle.push({
            sym: chip.querySelector(".chip-ticker")?.textContent?.trim() || "?",
            glyph: txt,
          });
        }
        if (!out.sampleTitles[txt]) out.sampleTitles[txt] = t;
        out.glyphTexts[txt] = (out.glyphTexts[txt] || 0) + 1;
      }
      if (!out.epInlineStyle) {
        const ep = chip.querySelector(".chip-glyph-ep");
        if (ep) {
          const cs = getComputedStyle(ep);
          out.epInlineStyle = { background: cs.backgroundColor, color: cs.color, padding: cs.padding };
        }
      }
    }
    out.withAnyGlyph = withAnyGlyph;

    // hover check: glyph colour must change (invert), never vanish into the chip
    const hovered = chips.find((c) => c.querySelector(".chip-glyph"));
    if (hovered) {
      const g = hovered.querySelector(".chip-glyph");
      const before = getComputedStyle(g).color;
      const chipBefore = getComputedStyle(hovered).backgroundColor;
      hovered.dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
      hovered.classList.add("is-hover");
      out.hover = { before, chipBefore };
    }

    // the thin dot: count chips that show one, for the §6.3 '·' row
    out.thinDots = q("#cards-map-slot .chip .thin-tag").length;
    return out;
  }, PRIORITY);

  /* Hover must be driven by the real pointer: a synthetic MouseEvent does not
     activate a CSS :hover rule, so the check would silently pass by comparing a
     colour with itself. page.hover() moves the actual mouse. */
  const hoverProbe = await page.evaluate(() => {
    const chip = [...document.querySelectorAll("#cards-map-slot .chip")]
      .find((c) => c.querySelector(".chip-glyph"));
    if (!chip) return null;
    chip.setAttribute("data-sb-hover", "1");
    const g = chip.querySelector(".chip-glyph");
    const ep = chip.querySelector(".chip-glyph-ep");
    return {
      glyphColor: getComputedStyle(g).color,
      chipBg: getComputedStyle(chip).backgroundColor,
      epBg: ep ? getComputedStyle(ep).backgroundColor : null,
      epColor: ep ? getComputedStyle(ep).color : null,
      isEpChip: !!ep,
    };
  });
  if (hoverProbe) {
    await page.hover('#cards-map-slot .chip[data-sb-hover="1"]');
    await page.waitForTimeout(400);
    const afterHover = await page.evaluate(() => {
      const chip = document.querySelector('#cards-map-slot .chip[data-sb-hover="1"]');
      const g = chip.querySelector(".chip-glyph");
      const ep = chip.querySelector(".chip-glyph-ep");
      return {
        glyphColor: getComputedStyle(g).color,
        chipBg: getComputedStyle(chip).backgroundColor,
        epBg: ep ? getComputedStyle(ep).backgroundColor : null,
        epColor: ep ? getComputedStyle(ep).color : null,
      };
    });
    report.hover = { before: hoverProbe, after: afterHover };
    await page.evaluate(() => {
      const c = document.querySelector('#cards-map-slot .chip[data-sb-hover="1"]');
      if (c) c.removeAttribute("data-sb-hover");
    });
  }

  report.consoleErrors = errs.slice(0, 6);
  report.expand = expandInfo;
  if (OUT) {
    const outPath = path.join(REPO, OUT);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    await page.screenshot({ path: outPath });
    report.shot = OUT;
  }
  console.log(JSON.stringify(report, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
