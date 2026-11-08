#!/usr/bin/env node
/**
 * tools/tracktab_test.cjs — T3 Track-record tab: core-logic acceptance.
 *
 * Slices the CORE block out of ui/js/app.js by its two literal markers and drives
 * it with a SMALL fixture blob built in-test (gzip + base64 of a schema-3 doc:
 * 1 published v1 day + 1 snapshot array day, carrying an open cell whose stored
 * value is exactly 0 and a ba = 1 row). No browser, no build, no artifact read.
 *
 * The decode path exercised here is the SAME code the browser runs
 * (atob -> Blob.stream() -> DecompressionStream('gzip') -> Response.text() ->
 * JSON.parse) — Node 18+ exposes every one of those globals.
 *
 *   node tools/tracktab_test.cjs < /dev/null
 */
"use strict";

const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const REPO = path.resolve(__dirname, "..");
const APP_JS = path.join(REPO, "ui/js/app.js");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}
function eq(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
// every <td class="...">BODY</td> of a rendered row, so assertions read the CELL BODY
// rather than the whole string (titles legitimately carry to-date values).
function cellBodies(html) {
  const out = [];
  const re = /<td class="([^"]*)"[^>]*>([^<]*)<\/td>/g;
  let m;
  while ((m = re.exec(html)) !== null) out.push({ cls: m[1], body: m[2] });
  return out;
}

// ── slice the CORE block out of app.js by its literal markers ───────────────
const MARK_START = "// TRACK-RECORD TAB (T3) — CORE START";
const MARK_END = "// TRACK-RECORD TAB (T3) — CORE END";
const src = fs.readFileSync(APP_JS, "utf8");
function countOf(hay, needle) { let n = 0, i = 0; while ((i = hay.indexOf(needle, i)) !== -1) { n++; i += needle.length; } return n; }
const startHits = countOf(src, MARK_START), endHits = countOf(src, MARK_END);
check("app.js carries the CORE markers exactly once each", startHits === 1 && endHits === 1, `start=${startHits} end=${endHits}`);
const startIdx = src.indexOf(MARK_START);
const endIdx = src.indexOf(MARK_END, startIdx);
const CORE_SLICE = src.slice(startIdx, endIdx + MARK_END.length);
check("CORE slice extracted and non-trivial", CORE_SLICE.length > 2000, `${CORE_SLICE.length} chars`);
check("CORE slice has no DOM dependency (document. absent)", CORE_SLICE.indexOf("document.") === -1);
check("CORE slice hardcodes no date / no count (\"2026-\" and \"112475\" absent)",
  CORE_SLICE.indexOf("2026-") === -1 && CORE_SLICE.indexOf("112475") === -1 && CORE_SLICE.indexOf("112,475") === -1);

function makeCore(DATA) {
  const win = {};
  const mod = { exports: {} };
  const factory = new Function("window", "module", "DATA", CORE_SLICE + "\nreturn module.exports;");
  const core = factory(win, mod, DATA);
  core.__win = win;
  return core;
}
const CORE = makeCore({ trackRecord: null });
check("core factory returns the exported surface",
  CORE && typeof CORE.decodeOnce === "function" && typeof CORE.rowHtml === "function" && typeof CORE.headerLine === "function",
  Object.keys(CORE).length + " exports");
check("core attaches window.TrackTabCore for the browser probe", CORE.__win.TrackTabCore === CORE);

// ── fixture document (schema 3) ─────────────────────────────────────────────
const H = [1, 3, 5, 10, 21, 63];
// snapshot day: array rows aligned to entry_cols [s,k,p0,r1,r3,r5,r10,r21,r63,mfe,mae,on,ba]
const snapRows = [
  [0, 0, 100.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, -0.03, 63, 0],   // all windows closed
  [1, 1, 200.0, -0.01, -0.02, -0.03, 0.0, 0.0, 0.0, 0.01, -0.05, 3, 1],    // open at 5/10/21/63, ba = 1, r10 stored 0
  [2, 2, 50.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0],              // nothing elapsed: all 6 cells open, all stored 0
  [3, 3, 77.0, 0.05, 0.06, 0.07, 0.08, 0.09, 0.123, 0.2, -0.04, 21, 0]     // open at 63 only
];
const snapshotDay = {
  d: "2026-09-10", tier: "snapshot", entry_format: "array-v3-trim", entries: snapRows,
  n_entries: snapRows.length, families: { EP: 1, IPO: 1, PULLBACK: 1, SQUEEZE: 1 },
  pool: 4, rows: 12, non_empty_setups: 4, omissions: 0, source: "snapshot-reconstructed", variant: "ladder_only",
  snapshot_file: "history/snapshots/2026-09-10.parquet",
  approximations: ["ladder_recomputed"], approx_counts: {},
  aggregates: { by_family: { EP: { entries: 1, horizons: { "1": { n: 1, avg_mv: 0.01, med_mv: 0.01, pct_pos: 100.0, avg_mfe: 0.07, avg_mae: -0.03 } } } } }
};
// published day: v1 entry objects, verbatim
const pubEntries = [
  { s: "EMU", fam: "EP", conf: null, rank: 1, p0: 642.3, fwd: {
    "1": { mv: -0.0139, mfe: 0.012, mae: -0.05, open: false, elapsed: 1 },
    "3": { mv: 0.0307, mfe: 0.0447, mae: -0.0641, open: false, elapsed: 3 },
    "5": { mv: 0.0307, mfe: 0.0447, mae: -0.0641, open: true, elapsed: 3 },
    "10": { mv: 0.0307, mfe: 0.0447, mae: -0.0641, open: true, elapsed: 3 },
    "21": { mv: 0.0307, mfe: 0.0447, mae: -0.0641, open: true, elapsed: 3 },
    "63": { mv: 0.0307, mfe: 0.0447, mae: -0.0641, open: true, elapsed: 3 } } },
  { s: "CLOSED", fam: "IPO", conf: null, rank: 2, p0: 100.0, fwd: {
    "1": { mv: 0.01, mfe: 0.02, mae: -0.01, open: false, elapsed: 1 },
    "3": { mv: -0.02, mfe: 0.02, mae: -0.03, open: false, elapsed: 3 },
    "5": { mv: 0.03, mfe: 0.05, mae: -0.03, open: false, elapsed: 5 },
    "10": { mv: 0.04, mfe: 0.06, mae: -0.03, open: false, elapsed: 10 },
    "21": { mv: -0.05, mfe: 0.06, mae: -0.07, open: false, elapsed: 21 },
    "63": { mv: 0.06, mfe: 0.09, mae: -0.07, open: false, elapsed: 63 } } },
  { s: "FRESH", fam: "PULLBACK", conf: null, rank: 3, p0: 25.5, fwd: {
    "1": { mv: 0.0, mfe: 0.0, mae: 0.0, open: true, elapsed: 0 },
    "3": { mv: 0.0, mfe: 0.0, mae: 0.0, open: true, elapsed: 0 },
    "5": { mv: 0.0, mfe: 0.0, mae: 0.0, open: true, elapsed: 0 },
    "10": { mv: 0.0, mfe: 0.0, mae: 0.0, open: true, elapsed: 0 },
    "21": { mv: 0.0, mfe: 0.0, mae: 0.0, open: true, elapsed: 0 },
    "63": { mv: 0.0, mfe: 0.0, mae: 0.0, open: true, elapsed: 0 } } }
];
const publishedDay = {
  d: "2026-09-16", tier: "published", entry_format: "v1", entries: pubEntries,
  n_entries: pubEntries.length, families: { EP: 1, IPO: 1, PULLBACK: 1, SQUEEZE: 0 },
  pool: 3, rows: 9, omissions: 0, source: "published-html", variant: null,
  aggregates: { by_family: { EP: { entries: 1, horizons: { "1": { n: 1, avg_mv: -0.0139, med_mv: -0.0139, pct_pos: 0.0, avg_mfe: 0.012, avg_mae: -0.05 } } } } }
};
const FIX = {
  schema: 3, generated_at: "2026-09-21T21:33:56Z", session_end: "2026-09-21",
  tiers: { "published": 1, "reconstructed-validated": 0, "snapshot": 1 },
  counts: { entries: 7, days: 2, symbols: 4, by_tier: { "published": 1, "reconstructed-validated": 0, "snapshot": 1 },
    entries_by_tier: { "published": 3, "reconstructed-validated": 0, "snapshot": 4 }, basis_flagged_rows: 1, basis_unobserved_rows: 0, snapshot_rows_trimmed: 4 },
  entry_cols: ["s", "k", "p0", "r1", "r3", "r5", "r10", "r21", "r63", "mfe", "mae", "on", "ba"],
  entry_formats: { "v1": "v1 entry objects - verbatim", "array-v3-trim": "array rows laid out by entry_cols; open iff on < h" },
  symbols: ["AAA", "BBB", "CCC", "DDD"],
  days: [snapshotDay, publishedDay],   // deliberately OLDEST FIRST: the picker must sort newest-first
  aggregates_by_tier: {
    "published": { by_family: { EP: { entries: 1, horizons: { "1": { n: 1, avg_mv: -0.0139, med_mv: -0.0139, pct_pos: 0.0, avg_mfe: 0.012, avg_mae: -0.05 } } } } },
    "reconstructed-validated": { by_family: {} },
    "snapshot": { by_family: { EP: { entries: 1, horizons: { "1": { n: 1, avg_mv: 0.01, med_mv: 0.01, pct_pos: 100.0, avg_mfe: 0.07, avg_mae: -0.03 } } } } }
  },
  notes: ["OPEN CELLS ARE NEVER ZERO-FILLED"]
};
const FIX_B64 = zlib.gzipSync(Buffer.from(JSON.stringify(FIX), "utf8"), { mtime: 0 }).toString("base64");

// ── decode path + decode-once cache ─────────────────────────────────────────
(async function main() {
  console.log("== decode (DecompressionStream, the browser's own path) ==");
  const p1 = CORE.decodeOnce(FIX_B64);
  const doc = await p1;
  check("fixture blob decodes to the schema-3 doc", !!doc && doc.schema === 3 && doc.session_end === "2026-09-21", `session_end=${doc && doc.session_end}`);
  check("decode is timed (gunzipMs + parseMs are numbers)", typeof CORE.cache.gunzipMs === "number" && typeof CORE.cache.parseMs === "number",
    `gunzip ${CORE.cache.gunzipMs} ms + parse ${CORE.cache.parseMs} ms`);
  check("cache state is ok and doc identity is the decoded object", CORE.cache.state === "ok" && CORE.cache.doc === doc);
  const p2 = CORE.decodeOnce(FIX_B64);
  check("decodeOnce returns the SAME promise on a second call (decode-once)", p2 === p1 && CORE.cache.decodes === 1, `decodes=${CORE.cache.decodes}`);

  console.log("\n== tier grouping, counts, ordering ==");
  const days = CORE.days(doc);
  check("day picker is newest-first", days.length === 2 && days[0].date === "2026-09-16" && days[1].date === "2026-09-10",
    days.map((d) => d.date).join(" > "));
  const counts = CORE.tierCounts(days);
  check("tier counts equal the blob's tiers block", counts.published === doc.tiers.published && counts.snapshot === doc.tiers.snapshot && !counts["reconstructed-validated"],
    JSON.stringify(counts));
  check("entry counts come from the day objects", days[0].n === 3 && days[1].n === 4, `${days[0].n} / ${days[1].n}`);
  check("entry_format is read per day (v1 vs array-v3-trim)", days[0].format === "v1" && days[1].format === "array-v3-trim");
  const header = CORE.headerLine(doc);
  check("header line derives from tiers + counts", header === "published 1 day · reconstructed 0 · snapshots 1 · 7 entries", header);
  const realHeader = CORE.headerLine({ tiers: { "published": 3, "reconstructed-validated": 1, "snapshot": 126 }, counts: { entries: 112475 } });
  check("header line on the shipped numbers reads as specified",
    realHeader === "published 3 days · reconstructed 1 · snapshots 126 · 112,475 entries", realHeader);
  check("tier chip wording is All / Published / Reconstructed / Snapshots",
    CORE.TIER_CHIP["published"] === "Published" && CORE.TIER_CHIP["reconstructed-validated"] === "Reconstructed" && CORE.TIER_CHIP["snapshot"] === "Snapshots",
    JSON.stringify(CORE.TIER_CHIP));
  check("freshness line carries session_end + generated_at",
    CORE.freshnessLine(doc) === "record ends 2026-09-21 · generated 2026-09-21T21:33:56Z", CORE.freshnessLine(doc));

  console.log("\n== s -> symbol mapping + k -> family mapping ==");
  const snapRowsNorm = CORE.rows(doc, days[1]);
  check("array rows map s through the symbols table",
    eq(snapRowsNorm.map((r) => r.symbol), ["AAA", "BBB", "CCC", "DDD"]), snapRowsNorm.map((r) => r.symbol).join(","));
  check("k maps to the family the day's own families census declares",
    eq(snapRowsNorm.map((r) => r.fam), ["EP", "IPO", "PULLBACK", "SQUEEZE"]) &&
    snapRowsNorm.filter((r) => r.fam === "EP").length === snapshotDay.families.EP &&
    snapRowsNorm.filter((r) => r.fam === "IPO").length === snapshotDay.families.IPO &&
    snapRowsNorm.filter((r) => r.fam === "PULLBACK").length === snapshotDay.families.PULLBACK &&
    snapRowsNorm.filter((r) => r.fam === "SQUEEZE").length === snapshotDay.families.SQUEEZE,
    snapRowsNorm.map((r) => r.fam).join(","));
  check("array rows carry p0 verbatim", eq(snapRowsNorm.map((r) => r.p0), [100.0, 200.0, 50.0, 77.0]));

  console.log("\n== OPEN cells: on < h, never zero-filled ==");
  const rowB = snapRowsNorm[1];   // on = 3
  check("on < h decides openness per cell (row B: 1/3 closed, 5/10/21/63 open)",
    eq(rowB.cells.map((c) => c.open), [false, false, true, true, true, true]), JSON.stringify(rowB.cells.map((c) => c.open)));
  check("row C (on = 0) has all six horizons open", snapRowsNorm[2].cells.every((c) => c.open));
  check("row D (on = 21) is open at 63 only",
    eq(snapRowsNorm[3].cells.map((c) => c.open), [false, false, false, false, false, true]));
  const openHtml = CORE.rowHtml(rowB);
  const openCellsInHtml = cellBodies(openHtml).filter((c) => c.cls.indexOf("tr-open") !== -1);
  check("open cells RENDER as 'open' (row B: 4 cells, every body literally 'open')",
    openCellsInHtml.length === 4 && openCellsInHtml.every((c) => c.body === "open"), `${openCellsInHtml.length} open cells`);
  check("an open cell whose stored value is exactly 0 prints NO number in the cell body",
    openHtml.indexOf(">0.00%<") === -1 && /title="open · 3 of 10 sessions elapsed · to-date 0\.00%"/.test(openHtml),
    "r10 stored 0 -> body 'open', the to-date value rides the title only");
  const rowCHtml = CORE.rowHtml(snapRowsNorm[2]);
  check("a row with nothing elapsed renders six 'open' cells and claims no to-date value",
    cellBodies(rowCHtml).filter((c) => c.cls.indexOf("tr-open") !== -1).length === 6 &&
    rowCHtml.indexOf("to-date") === -1 && rowCHtml.indexOf('title="open · 0 of 1 sessions elapsed"') !== -1);
  check("an open cell's title carries elapsed/needed sessions (and the to-date value once one session elapsed)",
    openHtml.indexOf('title="open · 3 of 5 sessions elapsed · to-date -3.00%"') !== -1 &&
    openHtml.indexOf('title="open · 3 of 10 sessions elapsed · to-date 0.00%"') !== -1);
  const openCensus = snapRowsNorm.reduce((a, r) => a + r.cells.filter((c) => c.open).length, 0);
  check("open-cell census for the snapshot day (0+4+6+1 = 11 of 24)", openCensus === 11, `${openCensus} of ${snapRowsNorm.length * 6}`);
  check("every horizon cell body is either a signed percent or the word 'open' — never a bare zero-fill",
    snapRowsNorm.every((r) => cellBodies(CORE.rowHtml(r))
      .filter((c) => /(^|\s)tr-c(\s|$)/.test(c.cls) && !/(^|\s)tr-p0(\s|$)/.test(c.cls))
      .every((c) => c.body === "open" || /^[+-]?\d+\.\d{2}%$/.test(c.body))));
  check("p0 renders the stored close as a price, not a percent",
    cellBodies(CORE.rowHtml(snapRowsNorm[0])).filter((c) => /(^|\s)tr-p0(\s|$)/.test(c.cls))[0].body === "100.00");
  check("an open cell never carries the closed-cell shape (tr-open is a distinct class)",
    openCellsInHtml.every((c) => c.cls.split(" ").indexOf("tr-open") !== -1));

  console.log("\n== v1-object days ==");
  const v1Rows = CORE.rows(doc, days[0]);
  check("v1 rows read s/fam/p0 verbatim", eq(v1Rows.map((r) => r.symbol), ["EMU", "CLOSED", "FRESH"]) &&
    eq(v1Rows.map((r) => r.fam), ["EP", "IPO", "PULLBACK"]) && v1Rows[0].p0 === 642.3);
  check("v1 openness follows the stored open flag / elapsed < h (EMU: 4 open)",
    eq(v1Rows[0].cells.map((c) => c.open), [false, false, true, true, true, true]));
  check("v1 mfe/mae/on are the widest-window extremes as stored (EMU: 0.0447 / -0.0641 / 3)",
    v1Rows[0].mfe === 0.0447 && v1Rows[0].mae === -0.0641 && v1Rows[0].on === 3,
    `mfe=${v1Rows[0].mfe} mae=${v1Rows[0].mae} on=${v1Rows[0].on}`);
  check("a fully closed v1 row has no open cell and prints signed returns",
    v1Rows[1].cells.every((c) => !c.open) && CORE.rowHtml(v1Rows[1]).indexOf("+6.00%") !== -1 && CORE.rowHtml(v1Rows[1]).indexOf("-5.00%") !== -1);
  check("a v1 row with elapsed 0 renders six open cells and no zero-fill",
    v1Rows[2].cells.every((c) => c.open) &&
    cellBodies(CORE.rowHtml(v1Rows[2])).filter((c) => c.cls.indexOf("tr-open") !== -1).every((c) => c.body === "open") &&
    cellBodies(CORE.rowHtml(v1Rows[2])).filter((c) => c.cls.indexOf("tr-open") !== -1).length === 6);
  check("mfe/mae cells state how many sessions were measured (0 on a fresh row)",
    CORE.rowHtml(v1Rows[2]).indexOf("0 sessions measured") !== -1 && CORE.rowHtml(v1Rows[1]).indexOf("63 sessions measured") !== -1);
  check("v1 rows are marked 'no basis field' (the slice carries no ba), never silently blank",
    CORE.rowHtml(v1Rows[0]).indexOf("no basis field") !== -1);

  console.log("\n== basis flag (ba) chip ==");
  const flagged = snapRowsNorm.filter((r) => r.basis === true);
  check("ba = 1 marks exactly the flagged rows", flagged.length === 1 && flagged[0].symbol === "BBB", `${flagged.length} flagged`);
  const flaggedHtml = CORE.rowHtml(flagged[0]);
  check("a flagged row renders the 'basis flagged' chip with the window in its title",
    flaggedHtml.indexOf('class="tr-flag-ba"') !== -1 && flaggedHtml.indexOf(">basis flagged<") !== -1 &&
    flaggedHtml.indexOf("d+1 … d+3") !== -1, "chip + window");
  check("an unflagged snapshot row carries no chip", CORE.rowHtml(snapRowsNorm[0]).indexOf("tr-flag-ba") === -1);
  check("ba = 0 is not treated as 'unknown' (only v1 rows are)", CORE.rowHtml(snapRowsNorm[0]).indexOf("no basis field") === -1);

  console.log("\n== formatting ==");
  check("signed percent formatting", CORE.pct(0.0307) === "+3.07%" && CORE.pct(-0.0139) === "-1.39%" && CORE.pct(0) === "0.00%" && CORE.pct(null) === "—",
    [CORE.pct(0.0307), CORE.pct(-0.0139), CORE.pct(0), CORE.pct(null)].join(" "));
  check("thousands separator + price formatting", CORE.num(112475) === "112,475" && CORE.px(1746.4) === "1746.40" && CORE.num(null) === "—");
  check("sign classes", CORE.signClass(0.01) === "tr-pos" && CORE.signClass(-0.01) === "tr-neg" && CORE.signClass(0) === "tr-flat");
  check("aggregates print '—' for a horizon with no closed window, never 0",
    CORE.aggTableHtml("x", { EP: { entries: 1, horizons: { "1": { n: 0, avg_mv: null, med_mv: null, pct_pos: null, avg_mfe: null, avg_mae: null } } } }).indexOf(">—<") !== -1);

  console.log("\n== fallback when the blob cannot be decoded ==");
  const CORE2 = makeCore({ trackRecord: {
    days: [{ d: "2026-09-16", entries: pubEntries, omissions: 0 }],
    reconstructed_days: [{ d: "2026-09-17", entries: [pubEntries[0]] }]
  } });
  const broken = await CORE2.decodeOnce("!!! not gzip at all !!!");
  check("a broken blob resolves to null with an honest reason (no throw)",
    broken === null && CORE2.cache.state === "error" && CORE2.cache.reason.length > 0, CORE2.cache.reason);
  check("a second call after the failure does not re-decode", CORE2.decodeOnce("!!! not gzip at all !!!") === CORE2.decodeOnce("x") && CORE2.cache.decodes === 1);
  const fb = CORE2.v1FallbackDays();
  check("fallback days come from payload.trackRecord, newest-first, tier-labelled",
    fb.length === 2 && fb[0].date === "2026-09-17" && fb[0].tier === "reconstructed-validated" && fb[1].tier === "published",
    fb.map((d) => d.date + ":" + d.tier).join(" "));
  check("fallback days still render rows (v1 path, no symbols table needed)",
    CORE2.rows(null, fb[0]).length === 1 && CORE2.rows(null, fb[0])[0].symbol === "EMU");
  const CORE3 = makeCore({ trackRecord: null });
  const absent = await CORE3.decodeOnce(undefined);
  check("an absent blob reports its own reason", absent === null && CORE3.cache.state === "error" && CORE3.cache.reason === "payload.trackRecordGz is absent",
    CORE3.cache.reason);

  console.log("\nRECEIPT: " + passed + " passed, " + failed + " failed");
  if (failed) { console.log("FAILED: " + failures.join(" | ")); process.exit(1); }
})();
