#!/usr/bin/env node
/* S-17 — structural outline of the Lab artboards + named row states.
 * Facts only. Written because the first facts pass guessed heatmap selectors and
 * found 0 cells, which proves guessing selectors fabricates "passing" evidence.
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

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_lab_structure.json";
if (!ART) { console.error("usage: node tools/s17_lab_structure.cjs <artifact.html> <out.json>"); process.exit(2); }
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
    const o = { boards: {}, rows: {}, keptLabels: {} };
    if (!w) return { error: "no #labwrap" };

    /* Class histogram inside the heatmap artboard: what element actually carries a cell? */
    const hm = document.getElementById("lab-v1-artboard-18e") || w.querySelector('[data-lab-artboard="18e"]');
    if (hm) {
      const hist = {};
      for (const e of hm.querySelectorAll("*")) {
        const c = String(e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className || "").trim();
        const tag = e.tagName.toLowerCase();
        for (const name of c.split(/\s+/).filter(Boolean)) hist[name] = (hist[name] || 0) + 1;
        hist["<" + tag + ">"] = (hist["<" + tag + ">"] || 0) + 1;
      }
      const top = Object.entries(hist).sort((a, b) => b[1] - a[1]).slice(0, 30);
      o.boards["18e"] = { classHistogram: top, text: norm(hm.textContent).slice(0, 1400) };

      /* The densest repeated class with text in it is the cell; sample it honestly. */
      const cand = Object.keys(hist).filter((k) => /cell|hm|grid|tile|square|box|node/i.test(k));
      const samples = {};
      for (const cls of cand.slice(0, 8)) {
        const els = [...hm.querySelectorAll("." + cls.split(".").pop())];
        samples[cls] = {
          n: els.length,
          texts: els.slice(0, 5).map((e) => norm(e.textContent).slice(0, 40)),
          unknown: els.filter((e) => /unknown/i.test(e.textContent || "")).length,
          style: els[0] ? (() => { const cs = getComputedStyle(els[0]); return { bg: cs.backgroundColor, color: cs.color, border: cs.borderColor }; })() : null,
        };
      }
      o.boards["18e"].candidateCells = samples;
    }

    /* Named rows: state + label for the numbered queue rows. */
    const qc = [...w.querySelectorAll(".qc")];
    const labelled = qc.filter((e) => /^#\d\d/.test(norm(e.textContent))).map((e) => {
      const r = e.getBoundingClientRect();
      return { text: norm(e.textContent).slice(0, 120), w: Math.round(r.width), h: Math.round(r.height) };
    });
    o.rows.totalQc = qc.length;
    o.rows.numbered = labelled.length;
    o.rows.first5 = labelled.slice(0, 5);
    const byId = {};
    labelled.forEach((r) => { const m = r.text.match(/^#(\d\d)/); if (m) byId[m[1]] = r.text; });
    o.rows.row01 = byId["01"] || null;
    o.rows.row29 = byId["29"] || null;
    o.rows.row29Matches = labelled.filter((r) => /^#(29|0?29)\b/.test(r.text)).map((r) => r.text);

    /* How is a kept row styled? The acceptance forbids a green VALIDATED KEEP. */
    const kept = labelled.filter((r) => /\bKept\b|\bKEPT\b/.test(r.text));
    o.keptLabels.count = kept.length;
    o.keptLabels.samples = kept.slice(0, 4);
    const anyEl = kept.length ? [...w.querySelectorAll("*")].find((e) => /\bKEPT\b/.test(norm(e.textContent)) && e.children.length === 0) : null;
    if (anyEl) { const cs = getComputedStyle(anyEl); o.keptLabels.style = { color: cs.color, bg: cs.backgroundColor, cls: String(anyEl.className).slice(0, 60) }; }
    const full = norm(w.innerText);
    o.keptLabels.provisionalKeep = (full.match(/PROVISIONAL\s+KEEP/gi) || []).length;
    o.keptLabels.validatedKeep = (full.match(/VALIDATED\s+KEEP/gi) || []).length;
    o.keptLabels.green = /\bgreen\b/i.test(full);
    return o;
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 7000));
  console.log("\nWROTE " + path.resolve(OUT));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });