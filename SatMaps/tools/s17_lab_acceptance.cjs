#!/usr/bin/env node
/* S-17 — targeted acceptance measurement for the node's NAMED clauses.
 * Measures, on the cold-loaded product Lab:
 *   A. heatmap grid geometry (families x regimes x styles, populated, unknown, source)
 *   B. row 01 sample/statistics grain label
 *   C. row 29 zero-tested-bucket handling (insufficient, not zero return)
 *   D. the KEEP state styling (muted provisional, never a green validated KEEP)
 *   E. whether the ladder stage chips and the queue cards disagree on a number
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

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_acceptance.json";
if (!ART) { console.error("usage: node tools/s17_lab_acceptance.cjs <artifact.html> <out.json>"); process.exit(2); }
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

    /* A. heatmap: the .c / .u / .k classes measured in s17_lab_structure.cjs */
    const hm = document.getElementById("lab-v1-artboard-18e") || w.querySelector('[data-lab-artboard="18e"]');
    if (hm) {
      const cells = [...hm.querySelectorAll(".c")];
      const kindOf = (e) => {
        const t = norm(e.textContent);
        if (/unknown/i.test(t) && !/\+\s*0?\./.test(t)) return "unknown";
        if (/unknown/i.test(t) && /\+\s*0?\./.test(t)) return "unknown-with-value";
        return "populated";
      };
      const populated = cells.filter((e) => kindOf(e) === "populated");
      o.A_heatmap = {
        boardId: hm.id || "(data-lab-artboard)",
        totalCells: cells.length,
        populated: populated.length,
        unknown: cells.filter((e) => kindOf(e) === "unknown").length,
        unknownWithValue: cells.filter((e) => kindOf(e) === "unknown-with-value").length,
        axisFamilyCells: hm.querySelectorAll(".rh, .c.rh").length,
        headerRow: [...hm.querySelectorAll(".ch")].map((e) => norm(e.textContent)).slice(0, 12),
        sourceLine: (hm.querySelector(".lab-cap, .k9, .lab-kv") || {}).textContent ? norm((hm.querySelector(".lab-cap, .k9, .lab-kv")).textContent).slice(0, 200) : "",
        populatedSample: populated.slice(0, 3).map((e) => norm(e.textContent).slice(0, 60)),
        cellBgColors: [...new Set(populated.slice(0, 12).map((e) => getComputedStyle(e).backgroundColor))],
        statedCombinations: (norm(hm.textContent).match(/(\d+)\s+distinct family/g) || [])[0] || null,
      };
    } else o.A_heatmap = { present: false };

    /* B/C. queue cards that carry a number: text + any grain label */
    const cards = [...w.querySelectorAll(".qc")].filter((e) => /^#\d\d/.test(norm(e.textContent)));
    const byNum = {};
    cards.forEach((e) => { const m = norm(e.textContent).match(/^#(\d\d)/); if (m && !byNum[m[1]]) byNum[m[1]] = norm(e.textContent); });
    o.B_row01 = {
      text: byNum["01"] || null,
      namesSample: /\bsample\b/i.test(byNum["01"] || ""),
      namesStatistics: /\bstatistic/i.test(byNum["01"] || ""),
      labels: byNum["01"] ? (byNum["01"].match(/\b(sample|statistics|per[- ]share|per share|R units?|risk units?)\b/gi) || []) : [],
    };
    o.C_row29 = {
      text: byNum["29"] || null,
      saysInsufficient: /\binsufficient\b/i.test(byNum["29"] || ""),
      showsZeroReturn: /\b(0\.00|zero)\b/.test(byNum["29"] || "") && !/\binsufficient\b/i.test(byNum["29"] || ""),
      labels: byNum["29"] ? (byNum["29"].match(/\b(sample|statistics|insufficient|not enough evidence|zero|unknown|tested buckets?)\b/gi) || []) : [],
    };
    o.rowNumbers = Object.keys(byNum).sort();

    /* D. every KEEP-labelled element and its colour, plus any green */
    const keepEls = [...w.querySelectorAll("*")].filter((e) => e.children.length === 0 && /\b(KEPT|KEEP)\b/.test(norm(e.textContent)));
    o.D_keep = keepEls.slice(0, 8).map((e) => {
      const cs = getComputedStyle(e);
      return { text: norm(e.textContent).slice(0, 60), color: cs.color, bg: cs.backgroundColor, cls: String(e.className).slice(0, 40) };
    });
    const parseRGB = (s) => { const m = String(s).match(/(\d+)[, ]+(\d+)[, ]+(\d+)/); return m ? m.slice(1, 4).map(Number) : null; };
    const greenish = keepEls.filter((e) => {
      const c = parseRGB(getComputedStyle(e).color), b = parseRGB(getComputedStyle(e).backgroundColor);
      const isGreen = (v) => v && v[1] > v[0] + 20 && v[1] > v[2] + 20;
      return isGreen(c) || isGreen(b);
    }).map((e) => norm(e.textContent).slice(0, 60));
    o.D_keep.greenish = greenish;

    /* E. the promotion-ladder stage chips vs the same number on a queue card */
    o.E_ladder = [...w.querySelectorAll(".qc")].filter((e) => /^#\d\d/.test(norm(e.textContent)) && e.getBoundingClientRect().height < 60)
      .map((e) => norm(e.textContent).slice(0, 80));
    o.E_conflicts = [];
    for (const n of ["01", "02", "03"]) {
      const states = cards.filter((e) => norm(e.textContent).startsWith("#" + n)).map((e) => norm(e.textContent).slice(0, 60));
      if (states.length > 1) o.E_conflicts.push({ number: "#" + n, states });
    }

    /* Screen-level honesty gates the node names. */
    const full = norm(w.innerText);
    o.counts = {
      engineNotSafe: /has not passed safety review/i.test(full),
      provisional: (full.match(/PROVISIONAL/gi) || []).length,
      unknown: (full.match(/\bunknown\b/gi) || []).length,
      insufficient: (full.match(/insufficient|not enough evidence/gi) || []).length,
      dummy: /\bDUMMY\b/.test(full), nan: /\bNaN\b/.test(full), undef: /\bundefined\b/.test(full),
      overviewHeading: (full.match(/Lab overview:[^·]{0,60}/) || [null])[0],
      countsSentence: (full.match(/85 research items, 12 recorded runs/) || [null])[0],
    };
    return o;
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  console.log("\nWROTE " + path.resolve(OUT));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });