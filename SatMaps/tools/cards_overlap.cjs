#!/usr/bin/env node
/* tools/cards_overlap.cjs — the visual check the owner asked for, as a measurement.
 *
 * The owner's complaint, verbatim (2026-09-26): "why are the cards such a visual mess...
 * didn't i ask you to do visual checks?" — with a screenshot showing sparklines drawn
 * THROUGH ticker names, percentage text clipped at the tile edge, money lines
 * ("257.9 Cr/d - ADR 1.6%") overlapping tickers, and RS rings on top of content.
 *
 * An earlier vision pass DID report the sparkline collision. It was noted, a fix was
 * written down, and the fix was never applied — the work moved to other waves. This
 * file turns "it looked wrong to me" into numbers that either pass or fail, so the
 * same thing cannot be described as shipped again.
 *
 * WHAT IT MEASURES, per tile:
 *   1. text overflow   - scrollWidth > clientWidth on the ticker or the % (CLIPPED)
 *   2. text overlap    - the ticker/% rects intersect the sparkline or money rects
 *   3. spark-vs-text   - the sparkline's box intersects any text rect
 *   4. strip intrusion - text rects extend below the main band (into the strips)
 *   5. ring collision  - the RS ring intersects text
 *   6. min font size   - anything under 11px
 * Every offender is reported with the symbol, so the fix is aimed, not guessed.
 *
 * Run: node tools/cards_overlap.cjs [artifact]
 * Node rules: plain foreground, never piped, never backgrounded.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const ROOT = path.resolve(__dirname, "..");
const file = path.join(ROOT, process.argv[2] || "market_map_2026-09-25.html");

(async () => {
  const html = fs.readFileSync(file, "utf8");
  const m = html.match(/"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"([0-9-]+)"/);
  const session = m ? m[1] : "UNKNOWN";
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(4000);
  // go to the cards view
  await page.evaluate(() => {
    const bs = [...document.querySelectorAll("button,[data-view],.tab")];
    const hit = bs.find((b) => /cards/i.test(b.textContent || "") || b.dataset.view === "cards");
    if (hit) hit.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await page.waitForTimeout(2500);

  const d = await page.evaluate(() => {
    // The intersection helper must live INSIDE the page: passing it as an argument
    // serialises it to a string, and the page then calls a string (measured
    // 2026-09-26: "inter is not a function").
    const overlaps = (a, b) => !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
    const chips = [...document.querySelectorAll(".chip")];
    const out = {
      chips: chips.length,
      clipped: [], textOverlap: [], sparkText: [], stripIntrusion: [], ringText: [], smallFont: [],
      tileH: 0, mainBand: 0, textNeed: 0, sparkH: 0,
    };
    const one = chips[0];
    if (one) {
      const r = one.getBoundingClientRect();
      out.tileH = Math.round(r.height);
      out.tileW = Math.round(r.width);
      out.mainBand = Math.round(r.height * 0.72);
      const sp = one.querySelector(".chip-spark");
      if (sp) out.sparkH = Math.round(sp.getBoundingClientRect().height);
      const bEl = one.querySelector("b");
      if (bEl) out.textNeed = Math.round(bEl.getBoundingClientRect().height);
    }
    const R = (el) => { const r = el.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; };
    for (const c of chips) {
      const sym = c.dataset.symbol || "?";
      const bEl = c.querySelector("b");
      const sEl = c.querySelector("span:not(.chip-strip):not(.badge):not(.thin-tag)");
      const sp = c.querySelector(".chip-spark");
      const money = c.querySelector(".chip-money");
      const ring = c.querySelector(".chip-rs-ring");
      const texts = [bEl, sEl].filter(Boolean);
      const rects = texts.map(R);
      // 1. clipped text
      for (const [i, t] of texts.entries()) {
        if (t.scrollWidth > t.clientWidth + 1) {
          out.clipped.push({ sym, el: t.className || t.tagName, need: t.scrollWidth, have: t.clientWidth });
        }
      }
      // 2/3. sparkline or money line over text
      for (const deco of [sp, money]) {
        if (!deco) continue;
        const dr = R(deco);
        for (const [i, tr] of rects.entries()) {
          if (overlaps(dr, tr)) {
            // An SVG element's className is an SVGAnimatedString, not a String, so
            // .includes() is not a function on it (measured 2026-09-26). Read the
            // attribute instead - it is the same value and always a string.
            const decoClass = (typeof deco.className === "string") ? deco.className
              : (deco.getAttribute && deco.getAttribute("class")) || "";
            const rec = { sym, deco: decoClass,
                          over: decoClass.indexOf("spark") >= 0 ? "spark" : "money",
                          text: (texts[i].textContent || "").trim().slice(0, 12) };
            if (rec.over === "spark") out.sparkText.push(rec); else out.textOverlap.push(rec);
          }
        }
      }
      // 4. text intruding into the strips (below 72% of the tile)
      const cr = c.getBoundingClientRect();
      const bandBottom = cr.top + cr.height * 0.72;
      for (const tr of rects) {
        if (tr.bottom > bandBottom + 1) {
          out.stripIntrusion.push({ sym, text: (texts[rects.indexOf(tr)].textContent || "").trim().slice(0, 12),
                                    pxBelow: Math.round(tr.bottom - bandBottom) });
          break;
        }
      }
      // 5. ring over text
      if (ring) {
        const rr = R(ring);
        for (const tr of rects) if (overlaps(rr, tr)) { out.ringText.push({ sym }); break; }
      }
      // 6. tiny type
      for (const t of texts) {
        const fs = parseFloat(getComputedStyle(t).fontSize);
        if (fs && fs < 11) out.smallFont.push({ sym, px: fs, text: (t.textContent || "").trim().slice(0, 10) });
      }
    }
    return out;
  });

  const errCount = errs.length;
  console.log(`# cards_overlap — the visual check, as numbers`);
  console.log(`  session proved: ${session} · ${path.basename(file)}`);
  console.log(`  chips measured: ${d.chips}`);
  console.log(`  ARITHMETIC: tile ${d.tileW}x${d.tileH}px · main band (72%) ${d.mainBand}px · ticker line ${d.textNeed}px · sparkline ${d.sparkH}px`);
  const deficit = (d.textNeed || 0) - (d.mainBand || 0);
  console.log(`  -> text needs ${d.textNeed}px in a ${d.mainBand}px band: ${deficit > 0 ? `SHORT BY ${deficit}px` : "fits"}` +
              (d.sparkH ? `, and a ${d.sparkH}px sparkline shares the same band` : ""));
  console.log("");
  const n = (a) => a.length;
  console.log(`  [1] clipped text        : ${n(d.clipped)}`);
  console.log(`  [2] money over text     : ${n(d.textOverlap)}`);
  console.log(`  [3] spark over text     : ${n(d.sparkText)}`);
  console.log(`  [4] text into the strips: ${n(d.stripIntrusion)}`);
  console.log(`  [5] ring over text      : ${n(d.ringText)}`);
  console.log(`  [6] type under 11px     : ${n(d.smallFont)}`);
  const sample = (arr, keys) => arr.slice(0, 4).map((o) => keys.map((k) => `${k}=${o[k]}`).join(" ")).join(" | ");
  if (d.clipped.length) console.log(`      clipped e.g. ${sample(d.clipped, ["sym", "need", "have"])}`);
  if (d.sparkText.length) console.log(`      spark e.g. ${sample(d.sparkText, ["sym", "text"])}`);
  if (d.textOverlap.length) console.log(`      money e.g. ${sample(d.textOverlap, ["sym", "text"])}`);
  if (d.stripIntrusion.length) console.log(`      strips e.g. ${sample(d.stripIntrusion, ["sym", "pxBelow"])}`);
  if (d.smallFont.length) console.log(`      small e.g. ${sample(d.smallFont, ["sym", "px"])}`);
  console.log(`  page errors: ${errCount}`);
  const total = n(d.clipped) + n(d.textOverlap) + n(d.sparkText) + n(d.stripIntrusion) + n(d.ringText) + n(d.smallFont);
  console.log("");
  console.log(total === 0
    ? "OVERLAP: PASS — nothing collides, nothing is clipped."
    : `OVERLAP: FAIL — ${total} collisions across ${d.chips} tiles. The cards are not shippable.`);
  const outDir = path.join(ROOT, "views", "build_checkpoints", "OVERLAP");
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(path.join(outDir, "overlap.json"), JSON.stringify({ session, ...d, errors: errCount }, null, 1));
  await browser.close();
  process.exit(total === 0 ? 0 : 1);
})().catch((e) => { console.error("OVERLAP PROBE FAIL: " + e.message); process.exit(2); });
