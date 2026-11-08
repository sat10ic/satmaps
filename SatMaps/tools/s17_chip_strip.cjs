#!/usr/bin/env node
/* S-17 — final: the three short "#0N <State> <title>" chips on the promotion ladder.
 * Resolves the measured contradiction:
 *     ladder count line : "0 kept"
 *     ladder chip strip : "#01 Kept"
 *     queue board card  : "#01 Waiting"
 * The chip strip is only honest if its container labels it as an EXAMPLE of card
 * states. This probe reads the chip's ancestor chain, any caption sibling, and the
 * exact strings, so the contradiction is either cleared or reported with evidence.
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
const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_chip_strip.json";
if (!ART) { console.error("usage: node tools/s17_chip_strip.cjs <artifact.html> <out.json>"); process.exit(2); }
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
    const o = {};
    const chips = [...w.querySelectorAll(".qc")].filter((e) => {
      const t = norm(e.textContent);
      return /^#0?\d/.test(t) && t.length < 60 && e.getBoundingClientRect().height < 60;
    });
    o.chips = chips.map((e) => {
      const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      return { text: norm(e.textContent), cls: String(e.className), color: cs.color, bg: cs.backgroundColor,
               borderW: cs.borderTopWidth, border: cs.borderTopColor, box: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }, title: e.getAttribute("title") };
    });
    /* Ancestor chain of the FIRST chip, with each level's own caption text. */
    if (chips[0]) {
      const chain = []; let n = chips[0];
      for (let i = 0; i < 6 && n && n !== w; i++) {
        chain.push({
          level: i, tag: n.tagName.toLowerCase(), cls: String(n.className || "").slice(0, 60),
          text: norm(n.textContent).slice(0, 900),
          exampleWord: /\b(example|examples|for instance|illustrat\w*|if it were|suppose)\b/i.test(norm(n.textContent)),
          headings: [...n.querySelectorAll(":scope > h1,:scope > h2,:scope > h3,:scope > h4,:scope > .lab-h,:scope > .lab-cap,:scope > .nm,:scope > .st-h")].slice(0, 8).map((e) => norm(e.textContent).slice(0, 160)),
        });
        n = n.parentElement;
      }
      o.chain = chain;
    }
    /* Any caption on the whole screen that names these three states as examples. */
    const full = norm(w.innerText);
    o.screenExampleWords = {
      example: (full.match(/[^.]{0,120}\bexample\b[^.]{0,120}/gi) || []).slice(0, 6),
      cardStates: (full.match(/[^.]{0,120}card state[^.]{0,120}/gi) || []).slice(0, 6),
      shownStates: (full.match(/[^.]{0,120}(these|the) (three )?states?[^.]{0,120}/gi) || []).slice(0, 6),
    };
    return o;
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 8000));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });