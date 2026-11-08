#!/usr/bin/env node
/* S-17 — resolve the ladder/queue contradiction and the row 01 / row 29 clauses.
 *
 * Measured tension: the promotion ladder shows chips "#01 Kept / #02 Waiting /
 * #03 Waiting", the same numbered rows on the queue board show #01 Waiting, and
 * the ladder's own count line says "0 kept". Either the chips are a labelled
 * EXAMPLE of card states (no claim) or the screen contradicts itself. This probe
 * finds which, by reading the chip's own container, caption and computed colour.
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

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_ladder_conflict.json";
if (!ART) { console.error("usage: node tools/s17_ladder_conflict.cjs <artifact.html> <out.json>"); process.exit(2); }
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));

  await page.goto(U(ART), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });
  await page.evaluate(() => {
    const l = [...document.querySelectorAll("a,button")].find((e) => /^lab$/i.test((e.textContent || "").trim()));
    if (l) l.click();
  });
  await page.waitForTimeout(2500);

  const out = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
    if (!w) return { error: "no #labwrap" };
    const o = {};

    /* The short (#01 Kept) chips: walk up until the container text stops growing. */
    const chip = [...w.querySelectorAll("*")].find((e) => e.children.length === 0 && /^#0\d\s*(Kept|Waiting)/i.test(norm(e.textContent)));
    if (chip) {
      const chain = [];
      let n = chip;
      for (let i = 0; i < 5 && n; i++) {
        const cs = getComputedStyle(n), r = n.getBoundingClientRect();
        chain.push({ tag: n.tagName.toLowerCase(), cls: String(n.className || "").slice(0, 60), text: norm(n.textContent).slice(0, 320), color: cs.color, bg: cs.backgroundColor, border: cs.borderTopColor, w: Math.round(r.width), h: Math.round(r.height) });
        n = n.parentElement;
      }
      o.chipChain = chain;
      /* is there a heading/caption anywhere near that says these are examples? */
      const host = chip.closest("section, .lab-board, [data-lab-artboard]") || w;
      o.hostHeadings = [...host.querySelectorAll("h1,h2,h3,h4,.lab-board-h,.lab-cap,.lab-h")].slice(0, 12).map((e) => norm(e.textContent).slice(0, 140));
      o.hostExampleWords = {
        example: /\bexample\b/i.test(norm(host.textContent)),
        illustrative: /illustrat/i.test(norm(host.textContent)),
        forExample: /\bfor example\b/i.test(norm(host.textContent)),
        notCalculated: /values not calculated|illustrative/i.test(norm(host.textContent)),
      };
    }

    /* The ladder count line vs the chips. */
    const full = norm(w.innerText);
    o.ladderCounts = {
      researchOnly: (full.match(/\d+ kept\.? \d+ with not enough evidence[^|]{0,80}/i) || [null])[0],
      keptMentions: (full.match(/(\d+) kept/g) || []),
      stageChips: [...w.querySelectorAll("*")].filter((e) => e.children.length === 0 && /^#\d\d/.test(norm(e.textContent)) && e.getBoundingClientRect().height < 60).map((e) => norm(e.textContent)),
    };

    /* Row 01 and 29 as the QUEUE renders them, full text, plus any grain word. */
    const cards = [...w.querySelectorAll(".qc")].filter((e) => /^#\d\d/.test(norm(e.textContent)) && e.getBoundingClientRect().height >= 60);
    const cardFor = (n) => {
      const c = cards.find((e) => norm(e.textContent).startsWith("#" + n));
      if (!c) return null;
      const t = norm(c.textContent);
      return {
        state: (t.match(/^#\d\d\s*([A-Za-z]+)/) || [])[1],
        text: t.slice(0, 700),
        grainWords: (t.match(/\b(sample|statistics|statistic|per[- ]share|per share|R units?|risk units?|n\s*=|insufficient|not enough evidence|zero)\b/gi) || []),
      };
    };
    o.row01 = cardFor("01");
    o.row29 = cardFor("29");

    /* 18b row-result artboard: does it carry a grain label / forest plot? */
    const b = document.getElementById("lab-v1-artboard-18b");
    if (b) {
      const t = norm(b.textContent);
      o.artboard18b = {
        text: t.slice(0, 1200),
        grain: (t.match(/\b(sample|statistics|per[- ]share|per share|R units?|risk units?)\b/gi) || []),
        insufficient: (t.match(/insufficient|not enough evidence/gi) || []),
        svg: b.querySelectorAll("svg").length,
        rect: b.querySelectorAll("rect, path, line").length,
      };
    }
    /* 18a overview: any 'provisional' badge and its colour. */
    const a = document.getElementById("lab-v1-artboard-18a");
    if (a) {
      const t = norm(a.textContent);
      o.artboard18a = { provisional: (t.match(/PROVISIONAL[^|]{0,40}/gi) || []), keepWords: (t.match(/[A-Z ]*KEEP[A-Z ]*/g) || []).slice(0, 10) };
    }
    return o;
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  console.log("\nWROTE " + path.resolve(OUT));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });