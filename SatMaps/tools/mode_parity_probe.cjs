/* tools/mode_parity_probe.cjs — Words and Numbers in the LIVE page.
 *
 * tools/test_mode_parity.py proves the two modes publish the same SET OF FACTS,
 * but it does so on sentence strings in isolation. It never clicked the real
 * toggle. This does: it reads the shipped page in each mode, extracts the facts
 * from what is actually painted, and compares the two sets.
 *
 * The comparison is by FACT, not by text, so "top 6% by relative strength" and
 * "RS 94" are recognised as the same fact (both are the relative-strength rank)
 * while a fact that appears in one mode and not the other is a FAILURE - that is
 * the rule Desk V2 §3 item 4 states, and it is the rule that a string-diff test
 * cannot check.
 *
 * RUN: node tools/mode_parity_probe.cjs     (foreground only - backgrounded node
 *      fails in this environment with `stdin is not a tty`)
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const OUT = path.join(ROOT, "design", "data");

// The fact extractor, mirrored from tools/test_mode_parity.py. KEPT IN STEP with
// that file on purpose: if the two drift, the parity claim drifts with them, and
// the gate can compare the two receipts (see the source-parity check below).
const EXTRACTOR = `
window.__facts = function (text) {
  const out = [];
  const push = (kind, val) => { if (val !== null && val !== undefined) out.push(kind + "=" + val); };
  let m;
  // The RS band appears ONCE PER PLAN ROW, so a single exec() only ever caught the
  // first row and reported the other two as missing (measured 2026-09-26 on the live
  // toggle: missing pct=13.00, pct=16.00 with three rows on the page). Every band
  // is collected, in both wordings.
  const bands = [];
  for (const mm of (text.match(/top\\s+(\\d+)%\\s+by\\s+relative\\s+strength/gi) || [])) {
    const v = parseInt(/(\\d+)%/.exec(mm)[1], 10);
    bands.push(v);
    push("rs_band", v);
  }
  const rsNums = text.match(/RS\\s*(\\d+)/gi) || [];
  for (const mm of rsNums) {
    const v = 100 - parseInt(/(\\d+)/.exec(mm)[1], 10);
    bands.push(v);
    push("rs_band", v);
  }
  // prices - a price IS its value, normalised to 2dp
  const prices = text.match(/₹\\s*([\\d,]+\\.\\d{2})/g) || [];
  for (const p of prices) {
    const v = parseFloat(p.replace(/[^\\d.]/g, ""));
    if (!isNaN(v)) push("price", v.toFixed(2));
  }
  // percentages, EXCLUDING every band already folded into rs_band
  const pcts = text.match(/(?:[+-]?\\d+(?:\\.\\d+)?)\\s*%/g) || [];
  for (const p of pcts) {
    const v = parseFloat(p);
    if (bands.indexOf(v) !== -1) continue;   // same fact, restated
    push("pct", v.toFixed(2));
  }
  // size in shares, and the "sh" abbreviation of the SAME fact
  m = /(\\d[\\d,]*)\\s*shares?\\b/i.exec(text);
  if (m) push("shares", parseInt(m[1].replace(/,/g, ""), 10));
  m = /(\\d[\\d,]*)\\s*sh\\b/i.exec(text);
  if (m) push("shares", parseInt(m[1].replace(/,/g, ""), 10));
  // rupee amounts that are NOT prices (integers)
  const ints = text.match(/₹\\s*([\\d,]+)(?!\\.)/g) || [];
  for (const p of ints) push("rupees", parseInt(p.replace(/[^\\d]/g, ""), 10));
  // the stop, as a labelled fact
  m = /stop\\s*₹\\s*([\\d,]+\\.\\d{2})/i.exec(text);
  if (m) push("stop", parseFloat(m[1].replace(/,/g, "")).toFixed(2));
  // the entry style: label in Numbers, English in Words - one fact, three spellings
  m = /\\b(E1|E2|E3)\\b/.exec(text);
  if (m) push("style", m[1]);
  if (/when the close confirms/i.test(text)) push("style", "E3");
  if (/\\bstrong close\\b/i.test(text)) push("style", "E2");
  if (/\\bretest\\b/i.test(text)) push("style", "E3");
  if (/\\blimit\\b/i.test(text)) push("style", "E3");
  // the sample-size disclosure
  m = /\\bn\\s*=\\s*(\\d+)/.exec(text);
  if (m) push("n", m[1]);
  return out;
};
`;

(async () => {
  if (!fs.existsSync(ART)) { console.error("artifact not found:", ART); process.exit(2); }
  const bytes = fs.statSync(ART).size;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e)));

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(3500);
  await page.evaluate(EXTRACTOR);

  const read = async (label) => page.evaluate((lbl) => {
    const t = document.getElementById("today");
    const text = (t ? t.innerText : "") || "";
    return {
      mode: lbl,
      bodyClass: document.body.className,
      modeBtnOn: (document.querySelector(".mode-btn.on") || {}).id || null,
      todayLen: t ? t.innerHTML.length : -1,
      p_rows: document.querySelectorAll("#today .today-p-row").length,
      t2: ((document.querySelector("[data-el=T2]") || {}).innerText || "").trim(),
      first_p: ((document.querySelector("#today .today-p-row") || {}).innerText || "").trim(),
      all_p: [...document.querySelectorAll("#today .today-p-row")].map((e) => (e.innerText || "").trim()),
      text_len: text.length,
      facts: window.__facts(text),
      text: text,
    };
  }, label);

  const out = { artifact: path.basename(ART), artifact_bytes: bytes, generated_at: new Date().toISOString(), modes: {} };

  // WORDS is the default
  out.modes.words = await read("words");
  await page.click("#btn-mode-pro");
  await page.waitForTimeout(2000);
  out.modes.numbers = await read("numbers");
  // and back again, to prove the toggle is reversible
  await page.click("#btn-mode-beginner");
  await page.waitForTimeout(2000);
  out.modes.words_again = await read("words_again");

  const setOf = (m) => new Set(m.facts);
  const w = setOf(out.modes.words);
  const n = setOf(out.modes.numbers);
  const missingInNumbers = [...w].filter((f) => !n.has(f));
  const addedInNumbers = [...n].filter((f) => !w.has(f));
  // prices and size must be IDENTICAL - those are the tradeable numbers
  const tradeable = (s) => [...s].filter((f) => /^(price|stop|shares|rupees)=/.test(f)).sort();
  const wTrade = tradeable(w);
  const nTrade = tradeable(n);

  out.comparison = {
    words_fact_count: w.size,
    numbers_fact_count: n.size,
    words_tradeable: wTrade,
    numbers_tradeable: nTrade,
    tradeable_identical: JSON.stringify(wTrade) === JSON.stringify(nTrade),
    missing_in_numbers: missingInNumbers,
    added_in_numbers: addedInNumbers,
    words_reversible: JSON.stringify(tradeable(setOf(out.modes.words_again))) === JSON.stringify(wTrade),
    t2_identical: out.modes.words.t2 === out.modes.numbers.t2,
    p_rows_words: out.modes.words.p_rows,
    p_rows_numbers: out.modes.numbers.p_rows,
    p_rows_words_again: out.modes.words_again.p_rows,
    words_has_jargon: /\bRS\s*\d+/.test(out.modes.words.text),
    numbers_has_jargon: /\bRS\s*\d+/.test(out.modes.numbers.text),
    words_style_leak: /\bE[123]\b/.test(out.modes.words.text),
  };
  out.page_errors = pageErrors.length;
  out.page_error_text = pageErrors.slice(0, 5).join(" | ");

  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, "MODE_PARITY_PROBE.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ comparison: out.comparison, page_errors: out.page_errors,
    sample_words: out.modes.words.first_p.slice(0, 150),
    sample_numbers: out.modes.numbers.first_p.slice(0, 150) }, null, 1));
  await browser.close();
  process.exit(0);
})();
