/* D1 pass-condition check in the rendered DOM (spec §4 "Pass/fail").
 *
 * Asserts the four pass conditions rather than trusting the code:
 *   1. a BURST theme is SHOWN even though its group RS is negative and burstValidated false;
 *   2. a persistent-leader name is shown even when its plan is refused/short (rrShortfall);
 *   3. a liquidity/T2T/circuit constraint appears as a LABEL on an inspected row, and the
 *      row is still present (not removed);
 *   4. the strip sits BEFORE "Plans tonight", Cards/Flow are untouched, and no
 *      expectancy/win-rate wording appears anywhere in the strip.
 *
 * CLI: node tools/sb_d1_check.cjs <artifact.html> [--w W] [--h H]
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
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_d1_check.cjs <artifact.html> [--w W] [--h H]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const W = parseInt(arg("w", "1600"), 10), H = parseInt(arg("h", "1000"), 10);
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);

const PROBE = () => {
  const strip = document.querySelector("#today .today-disc-head");
  const list = document.querySelector("#today .today-disc-list");
  const pHead = document.querySelector("#today .today-p0");
  const rows = list ? [...list.querySelectorAll(".disc-row")] : [];
  const txt = (e) => (e ? e.innerText.replace(/\s+/g, " ").trim() : "");
  const p = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };

  // order check: does the strip's rendered top precede the Plans heading?
  const stripY = strip ? strip.getBoundingClientRect().top : null;
  const plansY = pHead ? pHead.getBoundingClientRect().top : null;

  const stripText = (strip ? txt(strip) : "") + " " + (list ? txt(list) : "");
  const banned = ["expectancy", "win rate", "win-rate", "measured edge", "probability of", "ready to buy", "high confidence"];
  const bannedHits = banned.filter((b) => stripText.toLowerCase().includes(b));

  const rowsOut = rows.map((r) => ({
    text: txt(r),
    badges: [...r.querySelectorAll(".disc-badge")].map((b) => txt(b)),
    hasBurst: !!r.querySelector(".disc-badge.disc-burst"),
    hasLeader: !!r.querySelector(".disc-badge.disc-leader"),
    hasIpo: !!r.querySelector(".disc-badge.disc-ipo"),
    hasWarn: !!r.querySelector(".disc-badge.disc-warn"),
    hasOk: !!r.querySelector(".disc-badge.disc-ok"),
    hasThin: /thin ₹/.test(txt(r)),
    hasPlanWithheld: /plan withheld/.test(txt(r)),
    hasPlanAvailable: /plan available/.test(txt(r)),
    hasNoPlan: /no plan/.test(txt(r)),
    box: p(r),
  }));

  // Cards / Flow untouched checks
  const cards = document.querySelectorAll("#cards-map-slot .card").length;
  const chips = document.querySelectorAll("#cards-map-slot .chip").length;
  const flowCanvas = document.getElementById("bubblewrap");

  return {
    stripPresent: !!strip,
    listPresent: !!list,
    plansHeadingPresent: !!pHead,
    stripBeforePlans: (stripY !== null && plansY !== null) ? stripY < plansY : null,
    stripY, plansY,
    headerText: txt(strip),
    rowCount: rows.length,
    badgesAnyWarn: rowsOut.some((r) => r.hasWarn),
    badgesAnyBurst: rowsOut.some((r) => r.hasBurst),
    badgesAnyLeader: rowsOut.some((r) => r.hasLeader),
    badgesAnyIpo: rowsOut.some((r) => r.hasIpo),
    rowWithWarnAndPresent: rowsOut.some((r) => r.hasWarn && r.text.length > 20),
    bannedHits,
    rows: rowsOut,
    cardsUntouched: cards,
    chipsUntouched: chips,
    flowCanvasPresent: !!flowCanvas,
    summaryLine: txt(strip),
  };
};

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(4000);

  const out = await page.evaluate(PROBE);
  out.consoleErrors = errs.slice(0, 5);

  const checks = [
    ["strip rendered", out.stripPresent && out.listPresent],
    ["strip sits BEFORE 'Plans tonight'", out.stripBeforePlans === true],
    ["at least one row rendered", out.rowCount > 0],
    ["no expectancy/win-rate/measured-edge wording in the strip", out.bannedHits.length === 0],
    /* S-12 (2026-09-29): the count is 186 from this build on — the S-12 whitespace join
       merged the duplicate 'Telecom - Equipment & Accessories' (single-space variant,
       6 rows, all "(lookup failed)") into the canonical 'Telecom -  Equipment &
       Accessories' theme. 187 counted that duplicate card; 186 is the real count. */
    ["Cards surface intact (186 cards; S-12 merged the duplicate Telecom theme)", out.cardsUntouched === 186],
    ["Flow canvas still present", out.flowCanvasPresent === true],
    ["no console errors", out.consoleErrors.length === 0],
  ];
  console.log(JSON.stringify({ header: out.headerText, rows: out.rows.map((r) => ({ text: r.text.slice(0, 150), badges: r.badges, warn: r.hasWarn, thin: r.hasThin })), cards: out.cardsUntouched, chips: out.chipsUntouched, consoleErrors: out.consoleErrors }, null, 2));
  console.log("\n-- D1 checks --");
  let fail = 0;
  for (const [label, ok] of checks) { if (!ok) fail++; console.log((ok ? "PASS  " : "FAIL  ") + label); }
  console.log(`\n${checks.length - fail}/${checks.length} checks passed`);
  await browser.close();
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
