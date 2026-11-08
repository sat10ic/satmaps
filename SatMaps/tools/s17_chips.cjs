#!/usr/bin/env node
/* S-17 — locate the three ladder state chips by text search and read their container.
 * Tries several candidate selectors instead of guessing one (the guess in
 * s17_ladder_conflict.cjs found nothing — recorded, not hidden).
 */
"use strict";
const path = require("path"), fs = require("fs");
const CAND = [
  path.join(__dirname, "..", "unidesk_terminal", "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const U = (f) => "file:///" + path.resolve(f).split(path.sep).join("/");
const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_chips.json";
if (!ART) { console.error("usage: node tools/s17_chips.cjs <artifact.html> <out.json>"); process.exit(2); }
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(U(ART), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });
  await page.evaluate(() => { const l = [...document.querySelectorAll("a,button")].find((e) => /^lab$/i.test((e.textContent || "").trim())); if (l) l.click(); });
  await page.waitForTimeout(2500);

  const out = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
    if (!w) return { error: "no #labwrap" };
    const o = { hits: [] };

    /* Every element whose OWN text mentions KEEP/KEPT with a #NN prefix nearby, deepest first. */
    const all = [...w.querySelectorAll("*")].filter((e) => norm(e.textContent).length < 400);
    const seen = new Set();
    for (const e of all) {
      const t = norm(e.textContent);
      if (!/#\s*0?\d/.test(t)) continue;
      if (!/\b(KEPT|KEEP|KEEPING)\b/i.test(t)) continue;
      const key = t.slice(0, 80);
      if (seen.has(key)) continue;
      seen.add(key);
      const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      o.hits.push({
        tag: e.tagName.toLowerCase(), cls: String(e.className || "").slice(0, 60),
        text: t.slice(0, 220), color: cs.color, bg: cs.backgroundColor,
        border: cs.borderTopColor, borderW: cs.borderTopWidth,
        box: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
        title: e.getAttribute("title"),
      });
      if (o.hits.length > 14) break;
    }

    /* The promotion-ladder container: whatever holds the 4 stage labels. */
    const stage = [...w.querySelectorAll("*")].find((e) => /RESEARCH ONLY/.test(norm(e.textContent)) && /INFORMATION ONLY/.test(norm(e.textContent)) && norm(e.textContent).length < 3000);
    if (stage) {
      const sec = stage.closest("section, [data-lab-artboard], .lab-board") || stage.parentElement;
      o.stageBlock = {
        text: norm(sec.textContent).slice(0, 1600),
        exampleWord: /\b(example|examples|for instance|illustrat\w*)\b/i.test(norm(sec.textContent)),
        headings: [...sec.querySelectorAll("h1,h2,h3,h4,.lab-h,.lab-cap")].slice(0, 10).map((e) => norm(e.textContent).slice(0, 120)),
        titles: [...sec.querySelectorAll("[title]")].slice(0, 12).map((e) => ({ t: norm(e.textContent).slice(0, 60), title: e.getAttribute("title") })),
      };
    }

    /* Where the chips sit relative to the stage boxes: overlap measured, not eyeballed. */
    const boxOf = (e) => { const r = e.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
    const stageBoxes = [...w.querySelectorAll("*")].filter((e) => /^\d+\s*·\s*(RESEARCH|INFORMATION|OWNER|REJECTED)/i.test(norm(e.textContent)) && norm(e.textContent).length < 200);
    o.stageBoxes = stageBoxes.slice(0, 8).map((e) => ({ text: norm(e.textContent).slice(0, 60), cls: String(e.className).slice(0, 40), box: boxOf(e) }));
    const chipEls = o.hits.map((h) => h.text.slice(0, 40));
    o.chipHitsByBox = o.hits.map((h) => h.box);
    return o;
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });