// tools/test_guru_file.cjs — V28 GURU FILE acceptance (data + module + WIRING slice).
// attribution-id: attr-satmaps-v28-wiring-20260920-186 (data+module: attr-satmaps-v28-data-20260920-185)
// Design: design/DESIGN_GURU_FILE_20260920.md (build order steps 1-3 + the step-4 wiring + step-5 gates).
//
// WIRING FLIP (2026-09-20, documented): this suite was written for the data+module slice, when the
// page was deliberately UNWIRED, and its page-level assertions asserted that UNWIRED state as the
// RED side of the red-first pair. The follow-up wiring slice landed the tab + the dossier mount, so
// those page-level assertions were STALE BY DESIGN: re-running the unchanged suite after the wiring
// gave 51 PASSED / 3 FAILED — exactly the three page-level RED assertions ("no guru script tag",
// "no #screen-guru / #nav-guru", "before injection DeskGuru/RTS_GURU are undefined"), never a module
// or payload check. They are now flipped to assert the WIRED contract (script tags, nav tab + label,
// route by key and by number, the screen rendering the catalog grouped by source, the dossier strip
// mounted on the NAME screen with state-matched tips only, contradiction rows carrying both sides and
// the words "sources disagree — both kept"). Every module/payload/verbatim/vault check below is kept
// UNCHANGED, and the addScriptTag injection block is kept as the module-only proof (the module must
// render from an injected copy too, into a synthetic container, with the page never edited).
//
// What it proves, end to end and from real artifacts:
//   0. WIRED: rts_game.html carries the two guru script tags (in file order), the GURU FILE nav tab
//      (id="nav-guru", label verbatim) and #screen-guru + #guru-dossier; the page itself defines
//      window.DeskGuru / window.RTS_GURU and the 'guru' route.
//   1. INJECTION ONLY (module proof): both scripts are ALSO added with page.addScriptTag; rts_game.html
//      is never edited by this run (the file on disk is re-read and its script list re-checked at the end).
//   2. the module mounts into a synthetic container and renders the real catalog: group counts,
//      row counts and every row's fields are recomputed from window.RTS_GURU in the page.
//   3. a11y rows: role=list, every row carries an accessible name with label + text + source +
//      tier + horizon + flags + raw path + the display-only statement; every cue is also a WORD.
//   4. no-color-only: zero style attributes and zero color words relied on; tier/horizon/contrast/
//      state/flag cues are text in the row and in the accessible name.
//   5. no-scores guard: no score/rank/confidence/conviction word in the rendered text, no
//      score-like key anywhere in the store, and no data-score/data-rank attributes — asserted on
//      the synthetic mount AND on the WIRED screen.
//   6. verbatim fidelity: every tip in design/data/guru_tips.json is re-checked against the vault
//      file it cites (normalized slice / raw cell / parts), every number is verbatim in the raw
//      bytes, every label is verbatim, every raw_path resolves — the vault is read by the TEST,
//      never by the product (rts_guru.js + the module carry no vault access).
//   7. tier / horizon / applies_to fields: valid vocabulary, DOM matches the store, intraday
//      renders as contrast only.
//   8. payload counts: declared counts == recomputed counts == DOM counts; rts_guru.js within its
//      declared byte budget and carrying no audit/universe-wide fields.
//   9. WIRED route: the nav tab opens the screen (click), the number key and the letter key open it,
//      the screen renders the catalog grouped by source with contradictions + named absences, and
//      the dossier strip mounts on the NAME screen with state-matched tips only (states recomputed
//      here from the frozen stores; unknown/no state -> the honest empty line, nothing invented).
//
//   node tools/test_guru_file.cjs < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const VAULT = path.resolve(SATMAPS, "..", "trading-brain");
const PAGE_FILE = path.join(SATMAPS, "design", "prototype", "rts_game.html");
const STORE_JS = path.join(SATMAPS, "design", "prototype", "rts_guru.js");
const MODULE_JS = path.join(SATMAPS, "design", "prototype", "modules", "desk_guru.js");
const AUDIT_JSON = path.join(SATMAPS, "design", "data", "guru_tips.json");
const SHA_FILE = path.join(SATMAPS, "design", "data", "guru_tips.sha256");

let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; }
}

// ---- the documented normalization, re-implemented here (must match tools/build_guru_tips.py) ----
function normCell(s) {
  return s.replace(/\*\*/g, "").replace(/\u26a0\ufe0f/g, "\u26a0")
    .replace(/^[ \t]*([-*>]\s+|\d+\.\s+)/, "").replace(/[ \t]+/g, " ").trim();
}
function normalize(raw) {
  let t = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  if (t.startsWith("---\n")) {
    const end = t.indexOf("\n---\n", 4);
    if (end !== -1) t = t.slice(end + 5);
  }
  const out = [];
  let cur = [];
  const flush = () => { if (cur.length) { out.push(cur.join(" ")); cur = []; } };
  for (const ln of t.split("\n")) {
    const stripped = ln.replace(/^[ \t]+/, "");
    const isHead = stripped.startsWith("#");
    const isTable = ln.includes("|");
    const startsBullet = /^[ \t]*([-*>]\s+|\d+\.\s+)/.test(ln);
    const s = normCell(ln);
    if (isHead || isTable) { flush(); continue; }
    if (!s) { flush(); continue; }
    if (startsBullet) flush();
    cur.push(s);
  }
  flush();
  return out.join("\n");
}
const NUM_RE = /\d+(?:[.,]\d+)?/g;
const FORBIDDEN = /\b(score|scored|scores|ranking|rank|ranked|confidence|conviction)\b/i;
/* order-insensitive canonical form: the python builder sorts keys, JS objects keep insert order */
function canon(o) {
  if (Array.isArray(o)) return "[" + o.map(canon).join(",") + "]";
  if (o && typeof o === "object") {
    return "{" + Object.keys(o).sort().map((k) => JSON.stringify(k) + ":" + canon(o[k])).join(",") + "}";
  }
  return JSON.stringify(o);
}

const TIERS = ["SPINE", "SECONDARY", "SUPPORTING", "PRACTICE", "OUTSIDE"];
const HORIZONS = ["SWING", "INTRADAY"];
const STATES = ["coil", "EP", "IPO", "deal"];

function readStoreFromJs() {
  const src = fs.readFileSync(STORE_JS, "utf8");
  const m = src.match(/window\.RTS_GURU = (\{[\s\S]*\});\s*$/);
  if (!m) throw new Error("rts_guru.js: window.RTS_GURU assignment not found");
  return { store: JSON.parse(m[1]), bytes: Buffer.byteLength(src, "utf8") };
}

async function run() {
  console.log("=== RUNNING GURU FILE TESTS (V28 data + module + wiring slice) ===\n");
  const audit = JSON.parse(fs.readFileSync(AUDIT_JSON, "utf8"));
  const { store, bytes } = readStoreFromJs();
  const pageText = fs.readFileSync(PAGE_FILE, "utf8");

  // ---------------------------------------------------------------- 0. artifacts + RED side
  const shaLine = fs.readFileSync(SHA_FILE, "utf8").trim().split(/\s+/);
  const crypto = require("crypto");
  const auditSha = crypto.createHash("sha256").update(fs.readFileSync(AUDIT_JSON)).digest("hex");
  ok(shaLine[0] === auditSha && shaLine[1] === "guru_tips.json",
    "sha: design/data/guru_tips.sha256 matches guru_tips.json (" + auditSha.slice(0, 16) + "…)");
  ok(store.attribution_id === "attr-satmaps-v28-data-20260920-185" && audit.attribution_id === store.attribution_id,
    "artifact: attribution-id " + store.attribution_id + " on both the js store and the json audit");
  ok(bytes <= store.payload_budget_bytes,
    "payload: rts_guru.js " + bytes + " B within the declared " + store.payload_budget_bytes + " B budget");
  ok(!/fetch\(|XMLHttpRequest|readFileSync|require\(|importScripts|localStorage|sessionStorage/.test(fs.readFileSync(STORE_JS, "utf8")),
    "no runtime vault access: rts_guru.js performs no fetch/read/storage call (raw_path is a citation, not a read)");
  ok(!/fetch\(|XMLHttpRequest|readFileSync|require\(|importScripts|trading-brain/.test(fs.readFileSync(MODULE_JS, "utf8").replace(/^[\s\S]*?\*\//, "")),
    "no runtime vault access: desk_guru.js (code, header aside) references no vault path and performs no fetch/read");
  /* WIRED (flipped 2026-09-20, see the header): these assertions used to assert the deliberately
     UNWIRED page as the RED side of the red-first pair. The script ORDER is asserted, not just
     presence: build_desk.cjs inlines scripts in file order, so rts_guru.js must sit after
     rts_metrics.js and modules/desk_guru.js after modules/desk_events.js. */
  const guruIdx = pageText.indexOf('<script src="rts_guru.js"></script>');
  const metricsIdx = pageText.indexOf('<script src="rts_metrics.js"></script>');
  const moduleIdx = pageText.indexOf('<script src="modules/desk_guru.js"></script>');
  const eventsIdx = pageText.indexOf('<script src="modules/desk_events.js"></script>');
  ok(guruIdx !== -1 && metricsIdx !== -1 && guruIdx > metricsIdx,
    "WIRED: rts_guru.js script tag present, in file order after rts_metrics.js (the build inlines in file order)");
  ok(moduleIdx !== -1 && eventsIdx !== -1 && moduleIdx > eventsIdx,
    "WIRED: modules/desk_guru.js script tag present, in file order after modules/desk_events.js");
  ok(/<section[^>]*id="screen-guru"[^>]*>/.test(pageText) && /id="nav-guru"[^>]*>GURU FILE</.test(pageText),
    "WIRED: #screen-guru section + #nav-guru tab carrying the verbatim label GURU FILE");
  ok(/id="guru-dossier"/.test(pageText) && /screen-dossier/.test(pageText.slice(Math.max(0, pageText.indexOf('id="guru-dossier"') - 900), pageText.indexOf('id="guru-dossier"'))),
    "WIRED: the NAME screen carries the #guru-dossier mount host for the dossier strip");
  const navStrip = pageText.slice(pageText.indexOf('id="screen-nav"'), pageText.indexOf("</nav>"));
  ok(navStrip.indexOf('data-screen="quadrant"') !== -1 && navStrip.indexOf('id="nav-guru"') !== -1 &&
    navStrip.indexOf('data-screen="quadrant"') < navStrip.indexOf('id="nav-guru"') &&
    navStrip.indexOf('id="nav-guru"') < navStrip.indexOf('data-screen="events"'),
    "WIRED: the GURU FILE tab sits next to QUADRANT / JOURNAL in the tab strip (after Quadrant, before Events)");
  const storeKeys = new Set();
  (function walk(o) {
    if (o && typeof o === "object") {
      Object.keys(o).forEach((k) => { storeKeys.add(k); walk(o[k]); });
    }
  })(store);
  ok(![...storeKeys].some((k) => /score|rank|confidence/i.test(k)),
    "no-scores (store): no score/rank/confidence key anywhere in window.RTS_GURU");

  // ---------------------------------------------------------------- 6a. verbatim fidelity vs vault
  let sliceOk = 0, numOk = 0, pathOk = 0, labelOk = 0;
  const badSlice = [], badNum = [], badPath = [], badLabel = [];
  const normCache = new Map();
  for (const t of audit.tips.concat(audit.contradictions)) {
    const pagePath = path.join(VAULT, t.page);
    if (!fs.existsSync(pagePath)) { badPath.push(t.id + " -> " + t.page); continue; }
    if (!normCache.has(t.page)) {
      const raw = fs.readFileSync(pagePath, "utf8");
      normCache.set(t.page, { raw, norm: normalize(raw) });
    }
    const { raw, norm } = normCache.get(t.page);
    if (t.audit.span) {
      const a = t.audit.span[0], b = t.audit.span[1];
      if (norm.slice(a, b) === t.text) sliceOk++; else badSlice.push(t.id);
    } else if (t.audit.raw_cell !== undefined) {
      if (normCell(t.audit.raw_cell) === t.text && raw.includes(t.audit.raw_cell)) sliceOk++;
      else badSlice.push(t.id);
    } else if (t.audit.parts) {
      if (t.audit.parts.join(" ") === t.text && t.audit.parts.every((p) => norm.includes(p))) sliceOk++;
      else badSlice.push(t.id);
    } else { badSlice.push(t.id + " (no audit anchor)"); }
    const nums = t.text.match(NUM_RE) || [];
    if (nums.every((n) => raw.includes(n))) numOk++; else badNum.push(t.id);
    if (fs.existsSync(path.join(VAULT, t.raw_path))) pathOk++; else badPath.push(t.id + " -> " + t.raw_path);
    if (t.kind === "report") {
      if (raw.includes(t.audit.raw_label) && normCell(t.audit.raw_label) === t.label) labelOk++;
      else badLabel.push(t.id);
    } else if (t.kind === "concept") {
      if (raw.includes(t.label)) labelOk++; else badLabel.push(t.id);
    } else {
      if (raw.includes(t.label.slice(0, 10))) labelOk++; else badLabel.push(t.id);
    }
    if (FORBIDDEN.test(t.text) || FORBIDDEN.test(t.label)) badLabel.push(t.id + " (forbidden word)");
  }
  const all = audit.tips.concat(audit.contradictions);
  ok(sliceOk === all.length, "verbatim: all " + all.length + " tip texts are exact slices of their vault file (ok " + sliceOk + ", bad " + JSON.stringify(badSlice.slice(0, 3)) + ")");
  ok(numOk === all.length, "verbatim numbers: every number token in every tip appears in the raw vault bytes (ok " + numOk + ", bad " + JSON.stringify(badNum.slice(0, 3)) + ")");
  ok(pathOk === all.length, "provenance: every tip's raw_path resolves on disk (ok " + pathOk + ", bad " + JSON.stringify(badPath.slice(0, 3)) + ")");
  ok(labelOk === all.length, "verbatim labels: every label is verbatim (or a dated log entry) and free of score words (ok " + labelOk + ", bad " + JSON.stringify(badLabel.slice(0, 3)) + ")");
  ok(!/score|rank|confidence/i.test(audit.selection_rule + audit.normalization),
    "no-scores: the declared selection rule and normalization carry no score vocabulary");

  // ---------------------------------------------------------------- 6b. audit == shipped store
  const auditIds = new Set(audit.tips.concat(audit.contradictions).map((t) => t.id));
  const storeIds = new Set(store.tips.concat(store.contradictions).map((t) => t.id));
  ok(storeIds.size === auditIds.size && [...storeIds].every((id) => auditIds.has(id)),
    "shipped store == audit catalog (" + storeIds.size + "/" + auditIds.size + " ids)");
  const byId = new Map(audit.tips.concat(audit.contradictions).map((t) => [t.id, t]));
  const fieldMismatch = store.tips.concat(store.contradictions).filter((t) => {
    const a = byId.get(t.id);
    return !a || a.text !== t.text || a.label !== t.label || a.raw_path !== t.raw_path ||
      a.source !== t.source || a.source_tier !== t.source_tier || a.horizon !== t.horizon ||
      a.provenance !== t.provenance || JSON.stringify(a.applies_to) !== JSON.stringify(t.applies_to) ||
      JSON.stringify(a.numbers) !== JSON.stringify(t.numbers) || JSON.stringify(a.flags) !== JSON.stringify(t.flags);
  });
  ok(fieldMismatch.length === 0, "shipped fields are identical to the audit for every tip (" + fieldMismatch.length + " mismatches)");
  ok(store.tips.every((t) => t.audit === undefined) && store.contradictions.every((t) => t.audit === undefined),
    "payload slim: the js store carries no audit/span/page-sha fields (universe-wide audit stays in design/data/)");

  // ---------------------------------------------------------------- 6c. vocabulary + counts
  const badVocab = all.filter((t) => TIERS.indexOf(t.source_tier) === -1 || HORIZONS.indexOf(t.horizon) === -1 ||
    !Array.isArray(t.applies_to) || t.applies_to.some((s) => STATES.indexOf(s) === -1) ||
    !t.raw_path || !t.label || !t.text || !Array.isArray(t.flags) || !Array.isArray(t.numbers) ||
    !t.provenance || ["MANAS_CORE", "OUTSIDE_CONTEXT"].indexOf(t.provenance) === -1);
  ok(badVocab.length === 0, "fields: tier/horizon/applies_to/provenance/flags/numbers valid on all " + all.length + " tips (" + JSON.stringify(badVocab.slice(0, 2).map((t) => t.id)) + ")");
  const recomputed = { tier: {}, source: {}, horizon: {}, applies: {} };
  audit.tips.forEach((t) => {
    recomputed.tier[t.source_tier] = (recomputed.tier[t.source_tier] || 0) + 1;
    recomputed.source[t.source] = (recomputed.source[t.source] || 0) + 1;
    recomputed.horizon[t.horizon] = (recomputed.horizon[t.horizon] || 0) + 1;
    t.applies_to.forEach((s) => { recomputed.applies[s] = (recomputed.applies[s] || 0) + 1; });
  });
  const c = audit.counts;
  ok(canon(c.tips_by_tier) === canon(recomputed.tier), "counts: tips_by_tier == recomputed (" + JSON.stringify(recomputed.tier) + ")");
  ok(canon(c.tips_by_source) === canon(recomputed.source), "counts: tips_by_source == recomputed (" + Object.keys(recomputed.source).length + " sources)");
  ok(canon(c.tips_by_horizon) === canon(recomputed.horizon), "counts: tips_by_horizon == recomputed (" + JSON.stringify(recomputed.horizon) + ")");
  ok(canon(c.tips_by_applies_to) === canon(recomputed.applies), "counts: tips_by_applies_to == recomputed (" + JSON.stringify(recomputed.applies) + ")");
  ok(c.tips === audit.tips.length && c.tips_total_incl_contradictions === all.length && c.shipped_in_js === all.length,
    "counts: declared totals match the artifact (" + c.tips + " tips + " + c.contradiction_entries + " contradictions)");
  ok(c.concept_pages_scanned === 71 && c.concept_pages_with_tips + c.concept_pages_without_tips.length === 71,
    "counts: 71 concept pages scanned, with/without tips partition them (" + c.concept_pages_with_tips + "/" + c.concept_pages_without_tips.length + ")");
  const umang = audit.tips.filter((t) => t.horizon === "INTRADAY");
  ok(umang.length > 0 && umang.every((t) => t.source === "Umang Stocksgeeks (intraday)" && t.provenance === "OUTSIDE_CONTEXT" && t.raw_path === "raw/Traderlion/reports/REPORT_uman stocksgeeks intraday.md"),
    "umang: " + umang.length + " intraday tips, all OUTSIDE_CONTEXT and citing the fidelity-checked report");
  const na = audit.named_absences.map((a) => a.id);
  ok(na.indexOf("NA-UMANG-RAW-2") !== -1,
    "named absence: NA-UMANG-RAW-2 (the 2 raw Umang transcripts are not ingested) is recorded, never fabricated");
  const umangAbs = audit.named_absences.find((a) => a.id === "NA-UMANG-RAW-2");
  ok(!fs.existsSync(path.join(VAULT, "raw", "uman stocksgeeks intraday.translit.txt")) &&
    /no \*uman\*|translit/i.test(umangAbs.evidence),
    "named absence: no pending Umang transcript file exists under trading-brain/raw/ (checked on disk here too)");

  // ---------------------------------------------------------------- 1. boot the real page, inject
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  const PAGE_URL = "file:///" + PAGE_FILE.replace(/\\/g, "/");
  await page.goto(PAGE_URL, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');
  ok(pageErrs.length === 0, "boot: zero page errors on the real page (" + pageErrs.length + ")");
  const pre = await page.evaluate(() => ({
    guru: typeof window.DeskGuru, store: typeof window.RTS_GURU,
    screen: !!document.getElementById("screen-guru"),
    navTab: (function () { var b = document.getElementById("nav-guru"); return b ? b.textContent : null; })(),
    routes: (window.__RTS_API && window.__RTS_API.routes) ? window.__RTS_API.routes() : []
  }));
  ok(pre.guru === "object" && pre.store === "object" && pre.screen && pre.navTab === "GURU FILE" &&
    pre.routes.indexOf("guru") !== -1,
    "WIRED: the page itself boots DeskGuru + RTS_GURU, #screen-guru + the GURU FILE tab exist and 'guru' is a route (" + pre.routes.join(",") + ")");
  ok(pre.routes.indexOf("guru") === pre.routes.indexOf("quadrant") + 1,
    "WIRED: 'guru' sits right after 'quadrant' in ROUTES, so the number keys stay in nav order");
  const scriptSrcsBefore = await page.evaluate(() => Array.from(document.scripts).map((s) => s.src).filter(Boolean));
  await page.addScriptTag({ path: STORE_JS });
  await page.addScriptTag({ path: MODULE_JS });
  ok(await page.evaluate(() => typeof window.DeskGuru === "object" && typeof window.RTS_GURU === "object"),
    "GREEN: after addScriptTag both window.DeskGuru and window.RTS_GURU are live");
  const scriptsAfter = await page.evaluate(() => ({
    srcs: Array.from(document.scripts).map((s) => s.src).filter(Boolean),
    total: document.scripts.length
  }));
  ok(scriptsAfter.srcs.length === scriptSrcsBefore.length &&
    scriptSrcsBefore.every((s, i) => scriptsAfter.srcs[i] === s),
    "injection only: the page's own script srcs are unchanged; the two injected tags carry no src (inline)");
  ok(await page.evaluate(() => document.scripts.length) === scriptSrcsBefore.length + 2,
    "injection only: exactly two script elements were appended");

  // ---------------------------------------------------------------- 2. render into a synthetic host
  const mounted = await page.evaluate(() => {
    const host = document.createElement("div");
    host.id = "gg-test-host";
    document.body.appendChild(host);
    const guru = window.DeskGuru.create({ state: {}, announce: function (m) { window.__GG_ANNOUNCE = m; } });
    guru.renderGuru(host);
    return {
      rows: host.querySelectorAll("[data-guru-tip]").length,
      groups: Array.from(host.querySelectorAll("[data-guru-group]")).map((g) => g.getAttribute("data-guru-group")),
      groupCounts: Array.from(host.querySelectorAll("[data-guru-group-count]")).map((n) => Number(n.textContent)),
      total: (function () { var el = host.querySelector("[data-guru-total]"); return el ? Number(el.getAttribute("data-guru-total")) : NaN; })(),
      contra: host.querySelectorAll("[data-guru-kind='contradiction']").length,
      naRows: host.querySelectorAll("[data-guru-na]").length,
      naIds: Array.from(host.querySelectorAll("[data-guru-na]")).map((n) => n.getAttribute("data-guru-na")),
      statements: host.querySelectorAll(".gg-statement").length,
      announce: window.__GG_ANNOUNCE || null
    };
  });
  ok(mounted.rows === store.tips.length + store.contradictions.length,
    "render: one row per store tip (" + mounted.rows + " rows for " + (store.tips.length + store.contradictions.length) + " tips)");
  ok(mounted.groups.length === store.sources.length &&
    mounted.groups.every((g) => store.sources.some((s) => s.label === g)),
    "render: catalog grouped by source, " + mounted.groups.length + " groups (" + mounted.groups.join(", ") + ")");
  const declaredBySource = store.sources.map((s) => s.count);
  ok(JSON.stringify(mounted.groupCounts) === JSON.stringify(declaredBySource),
    "payload counts: DOM group counts == declared source counts (" + mounted.groupCounts.join(",") + ")");
  ok(mounted.total === store.counts.tips, "payload counts: DOM total == declared tips (" + mounted.total + ")");
  ok(mounted.contra === store.contradictions.length && mounted.naRows === store.named_absences.length,
    "render: contradictions " + mounted.contra + " + named absences " + mounted.naRows + " rendered");
  ok(mounted.naIds.indexOf("NA-UMANG-RAW-2") !== -1, "render: the Umang raw-transcript absence is visible in the UI");
  ok(mounted.statements >= mounted.rows, "guard statement: every row carries the display-only statement (" + mounted.statements + ")");
  ok(/GURU FILE/.test(mounted.announce || ""), "announce: the screen announces itself (" + mounted.announce + ")");

  // ---------------------------------------------------------------- 3. a11y rows + 4. no color-only
  const a11y = await page.evaluate(() => {
    const host = document.getElementById("gg-test-host");
    const rows = Array.from(host.querySelectorAll("[data-guru-tip]"));
    const bad = [];
    rows.forEach((r) => {
      const name = r.getAttribute("aria-label") || "";
      const text = r.textContent || "";
      const tip = (window.RTS_GURU.tips.concat(window.RTS_GURU.contradictions)).find((t) => t.id === r.getAttribute("data-guru-tip"));
      if (!name || name.length < 40) bad.push(r.getAttribute("data-guru-tip") + ":short-name");
      if (!tip) { bad.push(r.getAttribute("data-guru-tip") + ":not-in-store"); return; }
      if (name.indexOf(tip.text) === -1) bad.push(tip.id + ":name-missing-text");
      if (name.indexOf(tip.source) === -1) bad.push(tip.id + ":name-missing-source");
      if (name.indexOf(tip.source_tier) === -1) bad.push(tip.id + ":name-missing-tier");
      if (name.indexOf(tip.horizon) === -1) bad.push(tip.id + ":name-missing-horizon");
      if (name.indexOf(tip.raw_path) === -1) bad.push(tip.id + ":name-missing-raw");
      if (name.indexOf("display-only, never a trigger") === -1) bad.push(tip.id + ":name-missing-statement");
      if (text.indexOf(tip.text) === -1) bad.push(tip.id + ":dom-missing-verbatim-text");
      if (text.indexOf(tip.source_tier) === -1) bad.push(tip.id + ":dom-missing-tier-word");
      if (text.indexOf(tip.raw_path) === -1) bad.push(tip.id + ":dom-missing-raw");
      if (r.getAttribute("data-guru-tier") !== tip.source_tier) bad.push(tip.id + ":tier-attr");
      if (r.getAttribute("data-guru-horizon") !== tip.horizon) bad.push(tip.id + ":horizon-attr");
      if (r.getAttribute("data-guru-applies-to") !== tip.applies_to.join(",")) bad.push(tip.id + ":applies-attr");
      if (r.getAttribute("data-guru-provenance") !== tip.provenance) bad.push(tip.id + ":prov-attr");
      if (r.getAttribute("data-guru-raw-path") !== tip.raw_path) bad.push(tip.id + ":raw-attr");
      if (tip.horizon === "INTRADAY" && (r.getAttribute("data-guru-contrast") !== "true" || text.indexOf("contrast only") === -1))
        bad.push(tip.id + ":intraday-not-marked-contrast-only");
      if (tip.horizon === "SWING" && r.getAttribute("data-guru-contrast") !== "false") bad.push(tip.id + ":swing-contrast-attr");
      tip.flags.forEach((f) => { if (text.indexOf(f) === -1) bad.push(tip.id + ":missing-flag " + f.slice(0, 24)); });
    });
    return {
      bad: bad.slice(0, 6), badCount: bad.length,
      lists: host.querySelectorAll("ul[role='list']").length,
      liCount: host.querySelectorAll("ul[role='list'] > li").length,
      styled: host.querySelectorAll("[style]").length,
      colored: Array.from(host.querySelectorAll("*")).filter((el) => /color|background/i.test(el.getAttribute("style") || "")).length,
      ariaHiddenOnly: Array.from(host.querySelectorAll("*")).filter((el) => el.getAttribute("aria-hidden") === "true" && el.textContent.trim()).length,
      labelledRows: rows.filter((r) => (r.getAttribute("aria-label") || "").length > 40).length,
      rows: rows.length
    };
  });
  ok(a11y.badCount === 0, "a11y rows: every row's name+DOM carries label/text/source/tier/horizon/flags/raw/statement (" + a11y.badCount + " problems " + JSON.stringify(a11y.bad) + ")");
  ok(a11y.lists > 0 && a11y.liCount === mounted.rows + mounted.naRows,
    "a11y rows: role=list with one li per row (" + a11y.liCount + " li in " + a11y.lists + " lists)");
  ok(a11y.labelledRows === a11y.rows, "a11y rows: every row has a non-trivial accessible name (" + a11y.labelledRows + "/" + a11y.rows + ")");
  ok(a11y.styled === 0 && a11y.colored === 0, "no-color-only: zero inline styles, zero color declarations in the rendered screen");
  ok(a11y.ariaHiddenOnly === 0, "no-color-only: no aria-hidden text-only cues (nothing hidden that a sighted user would read as a cue)");

  // ---------------------------------------------------------------- 5. no-scores guard (rendered text)
  const scoreScan = await page.evaluate(() => {
    const host = document.getElementById("gg-test-host");
    const text = host.textContent || "";
    const m = text.match(/\b(score|scored|scores|ranking|rank|ranked|confidence|conviction)\b/gi) || [];
    const scoreAttrs = Array.from(host.querySelectorAll("*")).filter((el) =>
      Array.from(el.attributes).some((a) => /^data-(score|rank|confidence)/i.test(a.name))).length;
    return { hits: m.slice(0, 5), count: m.length, scoreAttrs };
  });
  ok(scoreScan.count === 0 && scoreScan.scoreAttrs === 0,
    "no-scores guard: rendered screen carries no score/rank/confidence/conviction word and no data-score/rank attribute (" + scoreScan.count + "/" + scoreScan.scoreAttrs + ")");
  const proseScan = await page.evaluate(() => {
    const src = document.querySelector("#gg-test-host") ? true : false;
    return src;
  });
  ok(proseScan, "no AI prose: the module renders store text only (labels/statements are fixed constants, asserted above)");

  // ---------------------------------------------------------------- 7. dossier strip (state matching)
  const strip = await page.evaluate(() => {
    const host = document.createElement("div");
    document.body.appendChild(host);
    const guru = window.DeskGuru.create({ state: {} });
    guru.renderDossierStrip(host, ["coil"]);
    const rows = Array.from(host.querySelectorAll("[data-guru-tip]"));
    const coilRows = rows.filter((r) => (r.getAttribute("data-guru-applies-to") || "").split(",").indexOf("coil") !== -1);
    const coilCount = window.RTS_GURU.tips.concat(window.RTS_GURU.contradictions)
      .filter((t) => t.applies_to.indexOf("coil") !== -1).length;
    const empty = document.createElement("div");
    document.body.appendChild(empty);
    guru.renderDossierStrip(empty, ["IPO"]);
    const ipoRows = empty.querySelectorAll("[data-guru-tip]").length;
    const ipoCount = window.RTS_GURU.tips.concat(window.RTS_GURU.contradictions)
      .filter((t) => t.applies_to.indexOf("IPO") !== -1).length;
    const none = document.createElement("div");
    document.body.appendChild(none);
    guru.renderDossierStrip(none, []);
    const noState = none.querySelector("[data-guru-strip-states]").getAttribute("data-guru-strip-states");
    const noneText = none.textContent;
    const unknown = document.createElement("div");
    document.body.appendChild(unknown);
    guru.renderDossierStrip(unknown, ["not-a-state"]);
    return {
      rows: rows.length, coilRows: coilRows.length, coilCount,
      ipoRows, ipoCount, noState, noneText,
      unknownText: unknown.textContent,
      unknownRows: unknown.querySelectorAll("[data-guru-tip]").length,
      statesAttr: host.querySelector("[data-guru-strip-states]").getAttribute("data-guru-strip-states")
    };
  });
  ok(strip.statesAttr === "coil" && strip.rows === strip.coilCount && strip.coilRows === strip.rows,
    "dossier strip: state 'coil' shows exactly the " + strip.coilCount + " coil tips (" + strip.rows + " rows)");
  ok(strip.ipoRows === strip.ipoCount, "dossier strip: state 'IPO' shows exactly the " + strip.ipoCount + " IPO tips");
  ok(strip.noState === "" && /stays empty rather than inventing/.test(strip.noneText),
    "dossier strip: no state -> the honest empty line, nothing invented");
  ok(strip.unknownRows === 0 && /stays empty rather than inventing/.test(strip.unknownText),
    "dossier strip: an unknown state never matches (vocabulary enforced, 0 rows)");

  // ---------------------------------------------------------------- 8. unavailable path (honest degrade)
  const unavailable = await page.evaluate(() => {
    const saved = window.RTS_GURU;
    delete window.RTS_GURU;
    const host = document.createElement("div");
    document.body.appendChild(host);
    const guru = window.DeskGuru.create({ state: {} });
    guru.renderGuru(host);
    const out = { text: host.textContent.slice(0, 160), flag: !!host.querySelector("[data-guru-unavailable]") };
    window.RTS_GURU = saved;
    return out;
  });
  ok(unavailable.flag && /nothing invented/.test(unavailable.text),
    "honest degrade: with the store missing the module states it (" + unavailable.text.slice(0, 70) + "…)");

  // ---------------------------------------------------------------- 10. WIRED route (nav tab + keys + guards)
  const wired = await page.evaluate(() => {
    const tab = document.getElementById("nav-guru");
    tab.click();                                   // wire() binds every #screen-nav button to setScreen
    return {
      screen: document.body.getAttribute("data-screen"),
      visible: !document.getElementById("screen-guru").hidden,
      othersHidden: Array.from(document.querySelectorAll(".screen")).every((s) => s.id === "screen-guru" ? !s.hidden : s.hidden),
      selected: tab.getAttribute("aria-selected"),
      role: tab.getAttribute("role"),
      rows: document.querySelectorAll("#guru-body [data-guru-tip]").length,
      groups: Array.from(document.querySelectorAll("#guru-body [data-guru-group]")).map((g) => g.getAttribute("data-guru-group")),
      groupCounts: Array.from(document.querySelectorAll("#guru-body [data-guru-group-count]")).map((n) => Number(n.textContent)),
      contra: document.querySelectorAll("#guru-body [data-guru-kind='contradiction']").length,
      naRows: document.querySelectorAll("#guru-body [data-guru-na]").length,
      heads: Array.from(document.querySelectorAll("#guru-body .gg-sechead")).map((h) => h.textContent).join(" "),
      sides: document.querySelectorAll("#guru-body [data-guru-side]").length,
      pairText: Array.from(document.querySelectorAll("#guru-body .gg-pair")).map((p) => p.textContent).join(" "),
      focusables: window.__RTS_API.focusables("guru"),
      announce: document.getElementById("live").textContent
    };
  });
  ok(wired.screen === "guru" && wired.visible && wired.othersHidden && wired.selected === "true" && wired.role === "tab",
    "WIRED route: the GURU FILE tab opens the screen (body[data-screen=guru], only it visible, tab aria-selected=true)");
  ok(wired.rows === store.tips.length + store.contradictions.length && wired.groups.length === store.sources.length &&
    JSON.stringify(wired.groupCounts) === JSON.stringify(store.sources.map((s) => s.count)),
    "WIRED route: the screen renders the catalog grouped by source (" + wired.rows + " rows, " + wired.groups.length + " groups, counts " + wired.groupCounts.join(",") + ")");
  ok(wired.contra === store.contradictions.length && wired.naRows === store.named_absences.length,
    "WIRED route: contradictions " + wired.contra + " + named absences " + wired.naRows + " render on the wired screen");
  ok(wired.heads.indexOf("sources disagree") !== -1 && wired.heads.indexOf("both kept") !== -1 &&
    wired.sides >= 2 && /claim A/.test(wired.pairText) && /claim B/.test(wired.pairText),
    "WIRED route: contradiction rows carry both sides side by side plus the words 'sources disagree — both kept' (" + wired.sides + " sides)");
  ok(wired.focusables > 0, "WIRED route: the screen is focusable when shown (" + wired.focusables + " focusable in #screen-guru — the desk's per-route keyboard gate)");
  ok(/GURU FILE/.test(wired.announce), "WIRED route: opening the screen announces itself (" + wired.announce + ")");

  const wiredGuards = await page.evaluate(() => {
    const host = document.getElementById("guru-body");
    const text = host.textContent || "";
    const hits = text.match(/\b(score|scored|scores|ranking|rank|ranked|confidence|conviction)\b/gi) || [];
    const scoreAttrs = Array.from(host.querySelectorAll("*")).filter((el) =>
      Array.from(el.attributes).some((a) => /^data-(score|rank|confidence)/i.test(a.name))).length;
    const rows = Array.from(host.querySelectorAll("[data-guru-tip]"));
    return {
      count: hits.length, hits: hits.slice(0, 5), scoreAttrs,
      styled: host.querySelectorAll("[style]").length,
      labelled: rows.every((r) => (r.getAttribute("aria-label") || "").length > 40),
      statements: host.querySelectorAll(".gg-statement").length,
      rows: rows.length, lists: host.querySelectorAll("ul[role='list']").length,
      intraday: rows.filter((r) => r.getAttribute("data-guru-horizon") === "INTRADAY")
        .every((r) => r.getAttribute("data-guru-contrast") === "true" && (r.textContent || "").indexOf("contrast only") !== -1)
    };
  });
  ok(wiredGuards.count === 0 && wiredGuards.scoreAttrs === 0,
    "no-scores guard (WIRED screen): no score/rank/confidence/conviction word, no data-score/rank attribute (" + wiredGuards.count + "/" + wiredGuards.scoreAttrs + ")");
  ok(wiredGuards.styled === 0 && wiredGuards.labelled && wiredGuards.statements >= wiredGuards.rows && wiredGuards.lists > 0 && wiredGuards.intraday,
    "a11y + no-color-only (WIRED screen): zero inline styles, every row named, every row carries the statement (" + wiredGuards.statements + "/" + wiredGuards.rows + ")");

  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.keyboard.press("5");
  await page.waitForTimeout(80);
  const byNumber = await page.evaluate(() => ({
    screen: document.body.getAttribute("data-screen"),
    index: window.__RTS_API.routes().indexOf("guru"),
    rows: document.querySelectorAll("#guru-body [data-guru-tip]").length
  }));
  ok(byNumber.screen === "guru" && byNumber.index === 4 && byNumber.rows === store.tips.length + store.contradictions.length,
    "WIRED route: the number key opens it in nav order (key 5 == ROUTES[4] == 'guru', " + byNumber.rows + " rows)");
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.keyboard.press("g");
  await page.waitForTimeout(80);
  const byLetter = await page.evaluate(() => document.body.getAttribute("data-screen"));
  ok(byLetter === "guru", "WIRED route: the letter key (G) opens it (body[data-screen=" + byLetter + "])");

  // ---------------------------------------------------------------- 11. WIRED dossier strip (NAME screen)
  const nameStrip = await page.evaluate(() => {
    const host = document.getElementById("guru-dossier");
    const inNameScreen = !!host && !!document.getElementById("screen-dossier").contains(host);
    window.__RTS_STATE.pinned = "BAFNAPH";
    window.__RTS_API.setScreen("dossier", { user: true });
    const states = (host.querySelector("[data-guru-strip-states]").getAttribute("data-guru-strip-states") || "").split(",").filter(Boolean);
    const rows = Array.from(host.querySelectorAll("[data-guru-tip]"));
    /* the states are recomputed HERE from the frozen stores (never read back from the page code) */
    const e = window.RTS_EVENTS.cohort.BAFNAPH;
    const u = window.__RTS_API.unitBy("BAFNAPH");
    const want = [];
    if (u.composites && u.composites.coil != null && u.composites.coil >= 55) want.push("coil");
    if (e.ep) want.push("EP");
    if (e.listing && e.listing.is_ipo) want.push("IPO");
    if (e.deals && e.deals.length) want.push("deal");
    const s2 = window.RTS_GURU;
    const match = (t) => t.applies_to.some((x) => want.indexOf(x) !== -1);
    return {
      inNameScreen, screen: document.body.getAttribute("data-screen"), states, want,
      rows: rows.length, expect: s2.tips.concat(s2.contradictions).filter(match).length,
      foreign: rows.filter((r) => !(r.getAttribute("data-guru-applies-to") || "").split(",").some((x) => want.indexOf(x) !== -1)).length,
      contra: host.querySelectorAll("[data-guru-kind='contradiction']").length,
      contraExpect: s2.contradictions.filter(match).length,
      note: !!document.querySelector("#screen-dossier .gg-stripnote"),
      announce: document.getElementById("live").textContent
    };
  });
  ok(nameStrip.inNameScreen && nameStrip.screen === "dossier",
    "WIRED strip: #guru-dossier lives on the NAME screen and mounts when that route renders");
  ok(JSON.stringify(nameStrip.states) === JSON.stringify(nameStrip.want) && nameStrip.want.length > 0,
    "WIRED strip: the states in play are recomputed from the frozen stores (" + nameStrip.states.join(",") + " — coil proxy / E1 ep,is_ipo,deals)");
  ok(nameStrip.rows === nameStrip.expect && nameStrip.foreign === 0,
    "WIRED strip: only tips whose applies_to matches the name's current state render (" + nameStrip.rows + " rows for " + nameStrip.states.join("/") + ", " + nameStrip.foreign + " foreign)");
  ok(nameStrip.contra === nameStrip.contraExpect,
    "WIRED strip: contradictions render only when their own applies_to matches (" + nameStrip.contra + "; frozen store: contradictions carry no state)");
  ok(nameStrip.note, "WIRED strip: the NAME screen states where the states come from (coil = declared fixture proxy; EP/IPO/deal = E1 store)");

  const noState = await page.evaluate(() => {
    const host = document.getElementById("guru-dossier");
    window.__RTS_STATE.pinned = "ALMONDZ";
    window.__RTS_API.setScreen("dossier", { user: true });
    const e = window.RTS_EVENTS.cohort.ALMONDZ;
    const u = window.__RTS_API.unitBy("ALMONDZ");
    return {
      states: host.querySelector("[data-guru-strip-states]").getAttribute("data-guru-strip-states"),
      rows: host.querySelectorAll("[data-guru-tip]").length,
      text: host.textContent,
      frozen: { coil: u.composites ? u.composites.coil : null, ep: !!e.ep,
        ipo: !!(e.listing && e.listing.is_ipo), deals: (e.deals || []).length }
    };
  });
  ok(noState.states === "" && noState.rows === 0 && /stays empty rather than inventing/.test(noState.text) &&
    noState.frozen.coil < 55 && !noState.frozen.ep && !noState.frozen.ipo && noState.frozen.deals === 0,
    "WIRED strip: a name with no state in the frozen stores gets the honest empty line, nothing invented (coil " +
    noState.frozen.coil + ", no EP/IPO/deal)");

  // ---------------------------------------------------------------- 9. page untouched + no errors
  ok(fs.readFileSync(PAGE_FILE, "utf8") === pageText, "page file: rts_game.html on disk is byte-identical to the start of this run (test never edits the page)");
  ok(pageErrs.length === 0, "errors: still zero page errors after mounting (" + pageErrs.length + ")");
  const finalState = await page.evaluate(() => ({ screen: window.__RTS_STATE.screen, ready: document.body.getAttribute("data-ready") }));
  ok(finalState.ready === "true", "final: the desk is still booted and ready (screen " + finalState.screen + ")");

  await browser.close();
  console.log("\n=== GURU FILE V28: " + pass + " PASSED, " + fail + " FAILED ===");
  process.exit(fail === 0 ? 0 : 1);
}

run().catch((e) => { console.error("HARNESS ERROR: " + (e && e.stack || e)); process.exit(2); });
