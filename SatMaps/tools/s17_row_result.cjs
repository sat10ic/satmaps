#!/usr/bin/env node
/* S-17 — the two clauses still unmeasured, on the 18b row-result panel:
 *   row 01 : is its sample/statistics labelled at its ACTUAL report grain?
 *   row 29 : is a zero-tested bucket shown as insufficient, never as zero return?
 * And the KEEP stamp on that panel: does a PROVISIONAL/unverified badge sit beside it?
 * Also: which row does the panel open on, and does its source row stamp name the grain?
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
const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_rowresult.json";
if (!ART) { console.error("usage: node tools/s17_row_result.cjs <artifact.html> <out.json>"); process.exit(2); }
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

  const readPanel = async () => page.evaluate(() => {
    const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
    const b = document.getElementById("lab-v1-artboard-18b");
    const res = b ? b.querySelector(".lab-res, .lab-title") : null;
    const title = res ? norm(res.textContent) : null;
    const stampEls = res ? [...res.querySelectorAll(".sm-stamp, .lab-prov, .lab-real, .lab-illus")].map((e) => {
      const cs = getComputedStyle(e);
      return { text: norm(e.textContent), cls: String(e.className), color: cs.color, bg: cs.backgroundColor };
    }) : [];
    return { title, stamps: stampEls, panelText: res ? norm(res.parentElement.textContent).slice(0, 1500) : null };
  });

  const out = {};
  out.row01Default = await readPanel();

  /* Click the real #01 card in 18b's queue sample rows, then re-read the panel. */
  await page.evaluate(() => {
    const nrm = (s) => (s || "").replace(/\s+/g, " ").trim();
    const b = document.getElementById("lab-v1-artboard-18b");
    const c = [...b.querySelectorAll(".qc")].find((e) => /^#0?1\b/.test(nrm(e.textContent)) || /\bEntry styles\b/.test(e.textContent));
    if (c) c.click();
  });
  await page.waitForTimeout(1500);
  out.afterClick01 = await readPanel();

  /* Row 29 through the same real control. */
  await page.evaluate(() => {
    const all = [...document.querySelectorAll(".qc")];
    const c = all.find((e) => /\bSetup-age decay\b/.test(e.textContent));
    if (c) c.click();
  });
  await page.waitForTimeout(1500);
  out.afterClick29 = await readPanel();

  /* The report grain the payloads actually name, read from the DOM, not guessed. */
  out.grainScan = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    const t = (w.innerText || "").replace(/\s+/g, " ");
    const grab = (re, n) => (t.match(re) || []).slice(0, n);
    return {
      sampleLabels: grab(/[^.;]{0,60}\bsample\b[^.;]{0,60}/gi, 8),
      statLabels: grab(/[^.;]{0,60}\bstatistic[^.;]{0,60}/gi, 8),
      notEnoughEvidence: grab(/[^.;]{0,70}(not enough evidence|insufficient|no completed study)[^.;]{0,70}/gi, 8),
      sourceRows: grab(/source row[^.;]{0,60}/gi, 6),
      riskUnits: grab(/[^.;]{0,60}risk units?[^.;]{0,60}/gi, 6),
    };
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });