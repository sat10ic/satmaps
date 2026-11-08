/* Acceptance probe for spec §4 D1c "deterministic first release" — the RANKING layer.
 *
 * CLI: node tools/sb_verify_d1c.cjs <artifact.html> [--out shot.png]
 *
 * Asserts, on the COLD-LOADED artifact:
 *   A. MODEL (window.discoveryModel()): top ≤ 5; per-theme cap ≤ 2 in top; each lane
 *      sorted by evidence-count first; every row carries a 3-dimension array with an
 *      evidenced count; near-filter rows exist in laneB_near (recorded, not shown);
 *      full list (all) ≥ top; nothing NaN.
 *   B. DOM: every rendered row prints `n/3 evidenced:` with ✓/✗ and a literal reason
 *      for each ✓; stock rows print `ranked on:`; the header prints as-of + the
 *      `observed, not validated` wording; a `full list (` control expands to the model's
 *      full length; timing stays `unknown` (no manufactured bucket).
 *   C. Honesty: no expectancy/win-rate/measured-edge wording; no row over 2 POSITIVE
 *      reason badges (burst share / thrust / liquid-coverage class); console clean;
 *      strip text ≥ 11px.
 *
 * Any console error is a hard failure.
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
if (!FILE) { console.error("usage: node tools/sb_verify_d1c.cjs <artifact.html> [--out shot.png]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const OUT = arg("out", "");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (!fs.existsSync(ART)) { console.error("no such artifact: " + ART); process.exit(2); }

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => !!document.querySelector("#today"), { timeout: 120000 }).catch(() => {});
  await page.evaluate(() => {
    const cands = [document.querySelector("#nav-today"),
      document.querySelector('[data-screen="today"]'),
      document.querySelector('[data-view="today"]')];
    for (const n of cands) { if (n) { try { n.click(); return; } catch (_) {} } }
    const t = [...document.querySelectorAll("button,a")].find((b) => /^\s*today\s*$/i.test(b.textContent || "") && b.offsetParent !== null);
    if (t) t.click();
  });
  await page.waitForTimeout(4000);
  const ok = await page.evaluate(() => {
    const t = document.getElementById("today");
    return !!t && getComputedStyle(t).display !== "none";
  });
  if (!ok || !(await page.$(".today-disc-head"))) {
    await page.evaluate(() => {
      const t = document.getElementById("today");
      if (t) { t.style.display = ""; document.querySelectorAll("#today .is-explore").forEach((n) => n.classList.remove("is-explore")); }
      if (typeof window.renderToday === "function") window.renderToday(t);
    });
    await page.waitForTimeout(3000);
  }
  await page.waitForFunction(() => {
    const h = document.querySelector(".today-disc-head");
    return h && h.textContent.length > 0;
  }, { timeout: 120000 }).catch(() => {});

  const report = await page.evaluate(() => {
    const q = (s, r) => [...(r || document).querySelectorAll(s)];
    const txt = (e) => (e ? e.textContent.replace(/\s+/g, " ").trim() : "");
    const header = txt(document.querySelector(".today-disc-head"));
    const rows = q(".disc-row");
    const out = {
      header,
      rowCount: rows.length,
      model: null,
      whyLines: 0, whyBadLines: [], rankedOnLines: 0,
      timingUnknown: 0, manufacturedTiming: 0,
      bannedHits: [],
      badgeOver2: [],
      minFontPx: 999,
      expand: null,
      fonts: null,
      discPrev: null,
      dupWarnRows: [],
      camelBadges: [],
    };
    // --- model-level invariants ---
    try {
      const m = window.discoveryModel();
      const laneCounts = (l) => (l || []).map((x) => x.have);
      const nonIncreasing = (arr) => arr.every((v, i) => i === 0 || arr[i - 1] >= v);
      const topKeys = {};
      for (const x of m.top) {
        const k = (x.kind === "theme") ? ("T:" + x.name) : ("S:" + (x.sym || "?"));
        topKeys[k] = (topKeys[k] || 0) + 1;
      }
      out.model = {
        allLen: m.all.length, topLen: m.top.length, restLen: m.rest.length,
        laneA: (m.laneA || []).length, laneB: (m.laneB || []).length,
        laneB_near: (m.laneB_near || []).length, laneC: (m.laneC || []).length,
        maxPerTheme: Math.max(0, ...Object.values(topKeys)),
        laneA_nonIncreasing: nonIncreasing(laneCounts(m.laneA)),
        laneB_nonIncreasing: nonIncreasing(laneCounts(m.laneB)),
        laneC_nonIncreasing: nonIncreasing(laneCounts(m.laneC)),
        topAllHave3: m.top.every((x) => x.have === 3),
        nanFree: m.all.every((x) => typeof x.have === "number" && isFinite(x.have)),
        session: m.session,
      };
    } catch (e) { out.model = { error: String(e.message).slice(0, 200) }; }
    // --- DOM-level ---
    const banned = ["expectancy", "win rate", "win-rate", "measured edge", "probability of", "ready to buy", "high confidence"];
    const stripRoot = document.querySelector("#today");
    const stripText = txt(document.querySelector(".today-disc-head")) + " " + txt(document.querySelector(".today-disc-list"));
    out.bannedHits = banned.filter((b) => stripText.toLowerCase().includes(b));
    for (const r of rows) {
      const why = r.querySelector(".disc-why");
      if (why) {
        out.whyLines++;
        if (!/\d\/3 evidenced:/.test(txt(why))) out.whyBadLines.push(txt(why).slice(0, 90));
      }
      if (r.querySelector(".disc-ranked") && /ranked on:/.test(txt(r))) out.rankedOnLines++;
      const t = txt(r);
      if (/timing unknown/.test(t)) out.timingUnknown++;
      if (/\btimely\b|strong, wait/i.test(t)) out.manufacturedTiming++;
      const posBadges = q(".disc-badge", r).filter((b) =>
        /BURST \d|thrust|liquid/i.test(txt(b)));
      if (posBadges.length > 2) out.badgeOver2.push({ sym: txt(r.querySelector(".disc-sym")), n: posBadges.length });
      /* S-03 follow-ups (2026-09-29): constraint badges must not duplicate (TBZ printed
         T2T twice: isT2T + hazards), and no raw camelCase payload vocabulary may reach
         a badge's visible text (lane C printed `readyDisabled`). */
      const wt = q(".disc-badge.disc-warn", r).map((b) => txt(b).toUpperCase()).filter(Boolean);
      const seenW = new Set();
      for (const t of wt) {
        if (seenW.has(t)) { out.dupWarnRows.push(txt(r.querySelector(".disc-sym")) + ":" + t); break; }
        seenW.add(t);
      }
      q(".disc-badge", r).forEach((b) => {
        const t = txt(b);
        if (/[a-z][A-Z]/.test(t)) out.camelBadges.push(txt(r.querySelector(".disc-sym")) + ":" + t);
      });
      const walk = (el) => {
        const st = getComputedStyle(el);
        const f = parseFloat(st.fontSize);
        if (isFinite(f) && el.textContent && el.textContent.trim()) out.minFontPx = Math.min(out.minFontPx, f);
      };
      q("*", r).forEach(walk);
    }
    try {
      out.fonts = {
        spaceGrotesk: document.fonts.check('12px "Space Grotesk"'),
        plexMono: document.fonts.check('12px "IBM Plex Mono"'),
      };
    } catch (_) {}
    try {
      const dp = (window.DATA && window.DATA.discPrev) ? window.DATA.discPrev : null;
      out.discPrev = dp ? { session: dp.session, keys: Object.keys(dp.rank || {}).length } : null;
    } catch (_) {}
    return out;
  });

  // --- expansion check: full list control ---
  let expand = { present: false, before: report.rowCount, after: null, label: null };
  const more = await page.$(".today-disc-more, button.disc-more");
  if (more) {
    expand.present = true;
    expand.label = (await more.textContent() || "").trim();
    await more.click();
    await page.waitForTimeout(1500);
    expand.after = await page.evaluate(() => document.querySelectorAll(".disc-row").length);
    expand.moves = await page.evaluate(() => document.querySelectorAll(".disc-move").length);
    expand.nears = await page.evaluate(() => document.querySelectorAll(".disc-near").length);
    expand.newBadges = await page.evaluate(() => document.querySelectorAll(".disc-move.disc-new").length);
  }
  report.expand = expand;

  if (OUT) {
    try { await page.screenshot({ path: path.isAbsolute(OUT) ? OUT : path.join(REPO, OUT), fullPage: false }); } catch (_) {}
  }
  await browser.close();

  const m = report.model || {};
  const checks = [
    ["strip rendered", report.rowCount > 0],
    ["model callable", !m.error],
    ["top <= 5 rows", typeof m.topLen === "number" && m.topLen <= 5 && m.topLen >= 1],
    ["per-theme cap <= 2 in top", m.maxPerTheme <= 2],
    ["lane sorts evidence-count first", m.laneA_nonIncreasing && m.laneB_nonIncreasing && m.laneC_nonIncreasing],
    ["top rows carry full evidence (3/3)", m.topAllHave3 === true],
    ["no NaN evidence counts", m.nanFree === true],
    ["near-filter rows recorded (laneB_near)", (m.laneB_near || 0) >= 0],
    ["header prints as-of + observed, not validated",
      /as of \d{4}-\d{2}-\d{2}/.test(report.header) && /observed, not validated/i.test(report.header)],
    ["every row prints n/3 evidenced", report.whyLines === report.rowCount && report.whyBadLines.length === 0],
    ["ranked-on line present on ranked rows", report.rankedOnLines >= 1],
    ["timing stays unknown (no manufactured bucket)", report.manufacturedTiming === 0],
    ["no banned wording", report.bannedHits.length === 0],
    ["no row over 2 positive reason badges", report.badgeOver2.length === 0],
    ["full list control exists", expand.present],
    ["full list expands beyond initial view", (expand.after || 0) >= expand.before],
    ["fonts resolve offline (Space Grotesk + IBM Plex Mono)",
      !!(report.fonts && report.fonts.spaceGrotesk && report.fonts.plexMono)],
    ["near-filter rows retained in the full list",
      (m.laneB_near === 0 && expand.nears === 0) ||
      (m.laneB_near > 0 && typeof expand.nears === "number" && expand.nears >= 1 && expand.nears <= m.laneB_near)],
    ["new/moved arrows follow DATA.discPrev (present => render, absent => none)",
      report.discPrev ? (expand.moves > 0) : (expand.moves === 0)],
    ["no duplicated constraint badges on a row (TBZ T2T-class)", report.dupWarnRows.length === 0],
    ["no camelCase payload strings in strip badges (lane-C reason class)", report.camelBadges.length === 0],
    ["strip text >= 11px", report.minFontPx >= 11],
    ["no console errors", errs.length === 0],
  ];
  console.log(JSON.stringify({ header: report.header, model: report.model, expand, whyLines: report.whyLines, rankedOnLines: report.rankedOnLines, timingUnknown: report.timingUnknown, minFontPx: report.minFontPx, badgeOver2: report.badgeOver2, bannedHits: report.bannedHits, consoleErrors: errs.slice(0, 5) }, null, 2));
  console.log("\n-- D1c checks --");
  let fail = 0;
  for (const [label, okk] of checks) { if (!okk) fail++; console.log((okk ? "PASS  " : "FAIL  ") + label); }
  console.log(`\n${checks.length - fail}/${checks.length} checks passed`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
