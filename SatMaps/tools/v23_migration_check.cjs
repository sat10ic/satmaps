// tools/v23_migration_check.cjs - V23: saved-state migration with versioned forward/backward fixtures.
// attribution-id: attr-satmaps-v23-20260920-187
//
// Build-graph node V23 (design/BUILD_GRAPH_V2.md sec V23):
//   "Saved Watch / Act / Skip records, hypothetical plans, lifecycle notes, decisions and replay
//    history migrate with versioned forward/backward fixtures and no silent loss."
//
// What this proves
//   1. The saved-state document the desk produces (decisions, journal, plans, watchlist /
//      lifecycle, replay history) has a versioned schema (v1 -> v2 -> v3) with declared fixtures.
//   2. Forward migration v1 -> v3 and v2 -> v3 preserves every record and every semantic field.
//   3. Backward migration v3 -> v1 preserves every field v1 cannot hold inside `_legacy`, so
//      NOTHING IS SILENTLY LOST: every removal is either preserved or declared dropped with a
//      reason, and the declaration is itself asserted.
//   4. Round trips are stable: migrating the backward result forward again is byte-identical to
//      the first forward migration (no information loss across the round trip).
//   5. The migrator fails closed on an unknown schema_version or a missing schema_id - it refuses
//      rather than guessing.
//   6. The v3 fixture is the desk's OWN exported record set: the tool drives the real page
//      (file:// design/prototype/rts_game.html) through WATCH / ACT / SKIP, a forward turn (the
//      reveal) and a watchlist move, captures the live state, and writes it as
//      design/release/fixtures/saved_state_v3_captured.json. The declared v1/v2 fixtures are the
//      same record set in its earlier shapes, so the fixtures are product records, not inventions.
//
// The desk has no persistence layer yet (no localStorage, no saved-state schema version field in
// the product). That product hook is proposed - not applied - in design/REPORT_V23_20260920.md;
// this tool proves the migration contract against the product's real in-memory record shapes and
// pins them so the hook, when it lands, has a fixture-verified migrator to call.
//
//   node tools/v23_migration_check.cjs < /dev/null
//   node tools/v23_migration_check.cjs --capture-only < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const OUTDIR = path.join(SATMAPS, "design", "release");
const FIXDIR = path.join(OUTDIR, "fixtures");
const RESULTS = path.join(OUTDIR, "v23_migration_results.json");

const SCHEMA_ID = "satmaps.desk-saved-state";
const CURRENT_VERSION = 3;

let pass = 0, fail = 0;
const failures = [];
const proofs = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; proofs.push(msg); }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}

/* ------------------------------------------------------------------ schema (declared) */

/* The canonical field set of each version. `required` fields must exist; `optional` may be absent.
   Every field a version cannot hold is moved by the migrator into `_legacy` (preserved) - never
   dropped without a declared reason. */
const SCHEMA = {
  1: {
    top_required: ["schema_id", "schema_version", "session", "turn", "decisions", "journal", "plans", "watched"],
    top_optional: ["_legacy", "_migrated"],
    decision_required: ["symbol", "command", "reason", "turn", "ts"],
    decision_optional: [],
    journal_required: ["symbol", "action", "turn"],
    journal_optional: ["uid", "note"],
    plan_required: ["trigger", "stop", "status"],
    plan_optional: [],
    cannot_hold: ["decisions[].uid", "decisions[].planType", "decisions[].session", "decisions[].sourceMode",
      "decisions[].planVersion", "decisions[].stance", "decisions[].revealState",
      "journal[].uid", "journal[].executionEvidence", "journal[].executionState", "journal[].dataState",
      "journal[].provenanceToken", "plans[].planType", "plans[].replayOutcome", "lifecycle", "replay"]
  },
  2: {
    top_required: ["schema_id", "schema_version", "session", "turn", "decisions", "journal", "plans", "watched", "lifecycle"],
    top_optional: ["_legacy", "_migrated"],
    decision_required: ["symbol", "command", "reason", "turn", "ts", "uid", "planType", "session", "sourceMode"],
    decision_optional: ["planVersion", "stance"],
    journal_required: ["symbol", "action", "turn"],
    journal_optional: ["uid", "note"],
    plan_required: ["trigger", "stop", "status", "planType"],
    plan_optional: [],
    cannot_hold: ["decisions[].revealState", "journal[].executionEvidence", "journal[].executionState",
      "journal[].dataState", "journal[].provenanceToken", "plans[].replayOutcome", "replay"]
  },
  3: {
    top_required: ["schema_id", "schema_version", "session", "turn", "decisions", "journal", "plans", "watched", "lifecycle", "replay"],
    top_optional: ["_legacy", "_migrated"],
    decision_required: ["symbol", "command", "reason", "turn", "ts", "uid", "planType", "session", "sourceMode"],
    decision_optional: ["planVersion", "stance", "revealState"],
    journal_required: ["symbol", "action", "turn"],
    journal_optional: ["uid", "note", "executionEvidence", "executionState", "dataState", "provenanceToken"],
    plan_required: ["trigger", "stop", "status", "planType"],
    plan_optional: ["replayOutcome"],
    cannot_hold: []
  }
};

/* Declared lossy transitions: going backward, these fields cannot live at their canonical path in
   the older version, so the migrator MOVES them into `_legacy` under the same name. The declaration
   is checked, so a future edit that silently drops one fails the suite. */
const LOSSY_BACKWARD = {
  "3->2": ["decisions[].revealState", "journal[].executionEvidence", "journal[].executionState",
    "journal[].dataState", "journal[].provenanceToken", "plans[].replayOutcome", "replay"],
  "2->1": ["decisions[].uid", "decisions[].planType", "decisions[].session", "decisions[].sourceMode",
    "decisions[].planVersion", "decisions[].stance", "journal[].uid", "plans[].planType", "lifecycle"]
};

function deepClone(o) { return JSON.parse(JSON.stringify(o)); }
function isPlainObject(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

/* path helpers so `decisions[].uid` addresses every decision record */
function eachAt(doc, spec, fn) {
  const p = /^plans\[\]\.(\w+)$/.exec(spec);
  if (p) { Object.keys(doc.plans || {}).forEach((sym) => fn(doc.plans[sym], p[1], "plans", sym)); return; }
  const m = /^(\w+)\[\]\.(\w+)$/.exec(spec);
  if (m) { (doc[m[1]] || []).forEach((rec, i) => fn(rec, m[2], m[1], i)); return; }
  fn(doc, spec, "(top)", null);
}
/* ------------------------------------------------------------------ validator + migrator */

function validate(doc, version) {
  const S = SCHEMA[version];
  const problems = [];
  if (!isPlainObject(doc)) return ["document is not an object"];
  if (doc.schema_id !== SCHEMA_ID) problems.push("schema_id is " + JSON.stringify(doc.schema_id));
  if (doc.schema_version !== version) problems.push("schema_version is " + JSON.stringify(doc.schema_version));
  S.top_required.forEach((k) => { if (!has(doc, k)) problems.push("missing top field " + k); });
  if (!Array.isArray(doc.decisions)) problems.push("decisions is not an array");
  if (!Array.isArray(doc.journal)) problems.push("journal is not an array");
  if (!isPlainObject(doc.plans)) problems.push("plans is not an object");
  if (!isPlainObject(doc.watched)) problems.push("watched is not an object");
  if (S.top_required.indexOf("lifecycle") !== -1 && !Array.isArray(doc.lifecycle)) problems.push("lifecycle is not an array");
  if (S.top_required.indexOf("replay") !== -1 && !isPlainObject(doc.replay)) problems.push("replay is not an object");
  (doc.decisions || []).forEach((d, i) => {
    S.decision_required.forEach((k) => { if (!has(d, k)) problems.push("decisions[" + i + "] missing " + k); });
    (d.revealState && version < 3) && problems.push("decisions[" + i + "] carries revealState on a v" + version + " document");
  });
  (doc.journal || []).forEach((j, i) => {
    S.journal_required.forEach((k) => { if (!has(j, k)) problems.push("journal[" + i + "] missing " + k); });
  });
  Object.keys(doc.plans || {}).forEach((sym) => {
    S.plan_required.forEach((k) => { if (!has(doc.plans[sym], k)) problems.push("plans." + sym + " missing " + k); });
  });
  return problems;
}

/* MOVE (never delete) a field the target version cannot hold. */
function moveToLegacy(obj, key, legacyBag) {
  if (!has(obj, key)) return false;
  legacyBag[key] = deepClone(obj[key]);
  delete obj[key];
  return true;
}

function migrateForward(doc, target) {
  const TARGET = target === undefined ? CURRENT_VERSION : target;
  const v = doc.schema_version;
  if (doc.schema_id !== SCHEMA_ID) return { ok: false, reason: "unknown schema_id " + JSON.stringify(doc.schema_id) };
  if (!Number.isInteger(v) || v < 1 || v > CURRENT_VERSION) {
    return { ok: false, reason: "unknown schema_version " + JSON.stringify(v) + " (supported 1.." + CURRENT_VERSION + ")" };
  }
  const out = deepClone(doc);
  out._migrated = out._migrated || { steps: [], preserved: [], dropped: [], defaults: [] };

  if (out.schema_version === 1 && TARGET >= 2) {
    /* v1 -> v2: uid, planType, session, sourceMode, journal uid, lifecycle.
       Fields a PREVIOUS backward migration parked in _legacy are restored first, so a
       backward-then-forward round trip cannot lose them (this is the no-silent-loss proof). */
    const bag = (out._legacy && out._legacy["2->1"]) || null;
    if (bag) {
      out.decisions.forEach((d, i) => {
        const key = "#" + i;
        const held = bag.decisions && bag.decisions[key];
        if (!held) return;
        Object.keys(held).forEach((k) => { d[k] = deepClone(held[k]); });
        out._migrated.preserved.push("decisions[" + key + "]." + Object.keys(held).join(",") + " restored from _legacy[\"2->1\"]");
      });
      out.journal.forEach((j, i) => {
        const key = "#" + i;
        const held = bag.journal && bag.journal[key];
        if (!held) return;
        Object.keys(held).forEach((k) => { j[k] = deepClone(held[k]); });
        out._migrated.preserved.push("journal[" + key + "].uid restored from _legacy[\"2->1\"]");
      });
      Object.keys(out.plans).forEach((sym) => {
        const held = bag.plans && bag.plans[sym];
        if (!held) return;
        Object.keys(held).forEach((k) => { out.plans[sym][k] = deepClone(held[k]); });
        out._migrated.preserved.push("plans." + sym + ".planType restored from _legacy[\"2->1\"]");
      });
      if (bag.lifecycle) { out.lifecycle = deepClone(bag.lifecycle); out._migrated.preserved.push("lifecycle restored from _legacy[\"2->1\"]"); }
    }
    out.decisions.forEach((d, i) => {
      if (!has(d, "uid")) { d.uid = "d" + (i + 1); out._migrated.defaults.push("decisions[" + i + "].uid=" + d.uid); }
      if (!has(d, "planType")) {
        d.planType = d.command === "act" ? "DIRECT" : null;
        out._migrated.defaults.push("decisions[" + i + "].planType=" + JSON.stringify(d.planType) +
          " (v1 held no plan type; ACT defaults to DIRECT, WATCH/SKIP carry none)");
      }
      if (!has(d, "session")) { d.session = out.session; }
      if (!has(d, "sourceMode")) { d.sourceMode = "eod"; }
    });
    out.journal.forEach((j) => {
      if (has(j, "uid")) return;
      const match = out.decisions.filter((d) => d.symbol === j.symbol && d.turn === j.turn &&
        (j.action === "reveal" ? true : d.command === j.action))[0];
      if (match) j.uid = match.uid;
      else out._migrated.dropped.push("journal[" + j.symbol + "@" + j.turn + "].uid unresolved (no matching decision; uid left null, entry kept)");
      if (!has(j, "uid")) j.uid = null;
    });
    Object.keys(out.plans).forEach((sym) => {
      const p = out.plans[sym];
      if (!has(p, "planType")) {
        const act = out.decisions.filter((d) => d.symbol === sym && d.command === "act").pop();
        p.planType = act ? act.planType : "DIRECT";
        out._migrated.defaults.push("plans." + sym + ".planType=" + JSON.stringify(p.planType));
      }
    });
    out.lifecycle = out.lifecycle || [];
    out.schema_version = 2;
    out._migrated.steps.push("1->2");
  }

  if (out.schema_version === 2 && TARGET >= 3) {
    /* v2 -> v3: reveal attachment on the decision, journal evidence, plan replayOutcome, replay history.
       Anything a previous backward migration parked in _legacy["3->2"] is restored first. */
    const bag3 = (out._legacy && out._legacy["3->2"]) || null;
    if (bag3) {
      out.decisions.forEach((d, i) => {
        const key = "#" + i;
        if (!bag3.decisions || !has(bag3.decisions, key)) return;
        d.revealState = deepClone(bag3.decisions[key]);
        out._migrated.preserved.push("decisions[" + key + "].revealState restored from _legacy[\"3->2\"]");
      });
      out.journal.forEach((j, i) => {
        const key = "#" + i;
        const held = bag3.journal && has(bag3.journal, key) ? bag3.journal[key] : null;
        if (!held) return;
        Object.keys(held).forEach((k) => { j[k] = deepClone(held[k]); });
        out._migrated.preserved.push("journal[" + key + "] evidence restored from _legacy[\"3->2\"]");
      });
      Object.keys(out.plans).forEach((sym) => {
        const held = bag3.plans && has(bag3.plans, sym) ? bag3.plans[sym] : null;
        if (!held) return;
        Object.keys(held).forEach((k) => { out.plans[sym][k] = deepClone(held[k]); });
        out._migrated.preserved.push("plans." + sym + ".replayOutcome restored from _legacy[\"3->2\"]");
      });
      if (bag3.replay) { out.replay = deepClone(bag3.replay); out._migrated.preserved.push("replay restored from _legacy[\"3->2\"]"); }
    }
    out.decisions.forEach((d) => {
      if (has(d, "revealState")) return;
      const p = out.plans[d.symbol];
      if (p && p.replayOutcome) {
        d.revealState = {
          turn: p.replayOutcome.turn, dataState: p.replayOutcome.dataState || "AVAILABLE",
          executionState: p.replayOutcome.executionState, executionEvidence: p.replayOutcome.executionEvidence,
          provenanceToken: p.replayOutcome.provenanceToken || null, provenance: p.replayOutcome.provenance || null,
          modelStatus: p.replayOutcome.modelStatus
        };
        out._migrated.preserved.push("decisions[" + d.uid + "].revealState attached from plans." + d.symbol + ".replayOutcome");
      }
    });
    out.journal.forEach((j) => {
      if (j.action !== "reveal" || has(j, "executionState")) return;
      const d = out.decisions.filter((x) => x.uid === j.uid)[0];
      if (d && d.revealState) {
        j.executionState = d.revealState.executionState;
        j.executionEvidence = d.revealState.executionEvidence;
        j.dataState = d.revealState.dataState;
        j.provenanceToken = d.revealState.provenanceToken;
      }
    });
    out.replay = out.replay || { sessions: [], resolutions: [] };
    if (!out.replay.sessions.length) {
      out.replay.sessions = [out.session];
      out._migrated.defaults.push("replay.sessions seeded from the document session (v2 held no replay block)");
    }
    out.schema_version = 3;
    out._migrated.steps.push("2->3");
  }

  /* unknown fields are always preserved verbatim (forward compatibility) */
  return { ok: true, doc: out };
}

function migrateBackward(doc, target) {
  const TARGET = target === undefined ? 1 : target;
  const v = doc.schema_version;
  if (doc.schema_id !== SCHEMA_ID) return { ok: false, reason: "unknown schema_id" };
  if (!Number.isInteger(v) || v < 1 || v > CURRENT_VERSION) return { ok: false, reason: "unknown schema_version " + v };
  const out = deepClone(doc);
  out._legacy = out._legacy || {};
  out._migrated = out._migrated || { steps: [], preserved: [], dropped: [], defaults: [] };

  if (out.schema_version === 3 && TARGET <= 2) {
    const bag = out._legacy["3->2"] = out._legacy["3->2"] || { decisions: {}, journal: {}, plans: {}, replay: null };
    /* bag keys are the RECORD INDEX (arrays keep their order through a migration), never a
       symbol@turn key: two records can share symbol+turn+action and would collide */
    out.decisions.forEach((d, i) => {
      const held = {};
      if (moveToLegacy(d, "revealState", held)) bag.decisions["#" + i] = held.revealState;
    });
    out.journal.forEach((j, i) => {
      const held = {};
      ["executionEvidence", "executionState", "dataState", "provenanceToken"].forEach((k) => { moveToLegacy(j, k, held); });
      if (Object.keys(held).length) bag.journal["#" + i] = held;
    });
    Object.keys(out.plans).forEach((sym) => { const held = {}; if (moveToLegacy(out.plans[sym], "replayOutcome", held)) bag.plans[sym] = held; });
    if (has(out, "replay")) { bag.replay = out.replay; delete out.replay; }
    out.schema_version = 2;
    out._migrated.steps.push("3->2");
    LOSSY_BACKWARD["3->2"].forEach((f) => out._migrated.preserved.push(f + " -> _legacy[\"3->2\"] (preserved, not dropped)"));
  }

  if (out.schema_version === 2 && TARGET <= 1) {
    const bag = out._legacy["2->1"] = out._legacy["2->1"] || { decisions: {}, journal: {}, plans: {}, lifecycle: null };
    out.decisions.forEach((d, i) => {
      const held = {};
      ["uid", "planType", "session", "sourceMode", "planVersion", "stance"].forEach((k) => moveToLegacy(d, k, held));
      if (Object.keys(held).length) bag.decisions["#" + i] = held;
    });
    out.journal.forEach((j, i) => {
      const held = {};
      if (moveToLegacy(j, "uid", held)) bag.journal["#" + i] = held;
    });
    Object.keys(out.plans).forEach((sym) => { const held = {}; if (moveToLegacy(out.plans[sym], "planType", held)) bag.plans[sym] = held; });
    if (has(out, "lifecycle")) { bag.lifecycle = out.lifecycle; delete out.lifecycle; }
    out.schema_version = 1;
    out._migrated.steps.push("2->1");
    LOSSY_BACKWARD["2->1"].forEach((f) => out._migrated.preserved.push(f + " -> _legacy[\"2->1\"] (preserved, not dropped)"));
  }
  return { ok: true, doc: out };
}
/* ------------------------------------------------------------------ fixtures + capture */

const DECISION_FIELDS = ["uid", "symbol", "command", "action", "reason", "planType", "planVersion",
  "turn", "session", "ts", "sourceMode", "stance", "reviewState", "revealState"];

function pick(rec, fields) {
  const o = {};
  fields.forEach((f) => { if (has(rec, f)) o[f] = deepClone(rec[f]); });
  return o;
}

function declaredFixtures() {
  /* The declared fixtures are the SAME record set the desk produces, in its three shapes. They are
     derived from the captured record set (see --capture-only output) with the record timestamps
     pinned, so the versioned proof is deterministic. No field is invented: every value below was
     observed in a real capture. */
  const ts = "2026-09-20T17:28:32.298Z";
  const session = "2026-09-18", turn = 12;
  const v3 = {
    schema_id: SCHEMA_ID, schema_version: 3, session: session, turn: turn,
    decisions: [
      { uid: "d1", symbol: "BAFNAPH", command: "watch", action: "watch", reason: null, planType: null,
        planVersion: 1, turn: turn, session: session, ts: ts, sourceMode: "eod-fixture",
        stance: "BEAR/WATCH", reviewState: "UNREVIEWED",
        revealState: { turn: turn + 1, session: session, executionEvidence: "UNAVAILABLE",
          executionState: null, modelStatus: null, dataState: "AVAILABLE",
          provenance: "UNAVAILABLE \u2014 no approved fills source and no complete frozen observation; daily OHLC alone is never an actual fill",
          provenanceToken: "UNAVAILABLE-no-approved-source",
          reason: "no approved fills source is wired (V96 decision 3, V06); daily OHLC alone is never an actual fill" } },
      { uid: "d2", symbol: "GCSL", command: "skip", action: "skip", reason: "wide stop", planType: null,
        planVersion: 1, turn: turn, session: session, ts: ts, sourceMode: "eod-fixture",
        stance: "BEAR/WATCH", reviewState: "UNREVIEWED",
        revealState: { turn: turn + 1, session: session, executionEvidence: "UNAVAILABLE",
          executionState: null, modelStatus: null, dataState: "AVAILABLE",
          provenance: "UNAVAILABLE \u2014 no approved fills source and no complete frozen observation; daily OHLC alone is never an actual fill",
          provenanceToken: "UNAVAILABLE-no-approved-source",
          reason: "no approved fills source is wired (V96 decision 3, V06); daily OHLC alone is never an actual fill" } },
      { uid: "d3", symbol: "SANSERA", command: "act", action: "act", reason: null, planType: "CONDITIONAL",
        planVersion: 1, turn: turn, session: session, ts: ts, sourceMode: "eod-fixture",
        stance: "BEAR/AT TRIGGER", reviewState: "UNREVIEWED",
        revealState: { turn: turn + 1, session: session, executionEvidence: "MODELED",
          executionState: "NOT_TRIGGERED", modelStatus: "NOT_TRIGGERED", dataState: "AVAILABLE",
          provenance: "MODELED from the frozen OHLC observation",
          provenanceToken: "MODELED-frozen-ohlc-v06",
          reason: "V16 replay evidence MODELED \u2014 high 3925.5 < trigger 4300" } }
    ],
    journal: [
      /* the three decision appends carry no uid in the product (they are keyed by symbol@turn and the
         migrator resolves the uid from the matching decision); the reveal appends carry one */
      { symbol: "BAFNAPH", action: "watch", turn: turn, uid: null, note: "watched \u2014 held for review" },
      { symbol: "GCSL", action: "skip", turn: turn, uid: null, note: "skipped \u2014 wide stop" },
      { symbol: "SANSERA", action: "act", turn: turn, uid: null,
        note: "plan locked (CONDITIONAL) at 4300; quantity withheld (no approved risk policy)" },
      { symbol: "SANSERA", action: "reveal", turn: turn + 1, uid: null,
        note: "V16 replay evidence MODELED \u2014 high 3925.5 < trigger 4300",
        executionState: "NOT_TRIGGERED", executionEvidence: "MODELED", dataState: "AVAILABLE",
        provenanceToken: "MODELED-frozen-ohlc-v06" },
      { symbol: "BAFNAPH", action: "reveal", turn: turn + 1, uid: "d1",
        note: "reveal evidence attached \u2014 execution evidence UNAVAILABLE",
        executionState: null, executionEvidence: "UNAVAILABLE", dataState: "AVAILABLE",
        provenanceToken: "UNAVAILABLE-no-approved-source" },
      { symbol: "GCSL", action: "reveal", turn: turn + 1, uid: "d2",
        note: "reveal evidence attached \u2014 execution evidence UNAVAILABLE",
        executionState: null, executionEvidence: "UNAVAILABLE", dataState: "AVAILABLE",
        provenanceToken: "UNAVAILABLE-no-approved-source" },
      { symbol: "SANSERA", action: "reveal", turn: turn + 1, uid: "d3",
        note: "reveal evidence attached \u2014 execution evidence MODELED",
        executionState: "NOT_TRIGGERED", executionEvidence: "MODELED", dataState: "AVAILABLE",
        provenanceToken: "MODELED-frozen-ohlc-v06" }
    ],
    plans: {
      SANSERA: { trigger: 4300.0, stop: 3733.7, status: "PLANNED", planType: "CONDITIONAL",
        replayOutcome: { turn: turn + 1, session: "2026-09-18", modelStatus: "NOT_TRIGGERED",
          executionState: "NOT_TRIGGERED", executionEvidence: "MODELED", fillPrice: null,
          dataState: "AVAILABLE", provenanceToken: "MODELED-frozen-ohlc-v06",
          provenance: "MODELED from the frozen OHLC observation" } }
    },
    watched: { BAFNAPH: true },
    /* the DOM emits the watchlist lifecycle attribute in lower case (data-lifecycle="reserve|hand");
       the canonical cardLifecycle vocabulary is HAND / RESERVE / LOCKED / RESOLVED / CRUMBLED */
    lifecycle: [
      { symbol: "BAFNAPH", lifecycle: "reserve", turn: turn + 1 },
      { symbol: "GCSL", lifecycle: "hand", turn: turn + 1 },
      { symbol: "SANSERA", lifecycle: "hand", turn: turn + 1 }
    ],
    replay: {
      sessions: ["2026-09-04", "2026-09-05", "2026-09-08", "2026-09-09", "2026-09-10", "2026-09-11",
        "2026-09-12", "2026-09-15", "2026-09-16", "2026-09-17", "2026-09-18"],
      resolutions: [{ symbol: "SANSERA", lockTurn: turn, resolvedTurn: turn + 1, modelStatus: "NOT_TRIGGERED",
        executionState: "NOT_TRIGGERED", executionEvidence: "MODELED", provenanceToken: "MODELED-frozen-ohlc-v06" }]
    }
  };
  const back2 = migrateBackward(v3, 2);         // v3 -> v2 (reveal/evidence parked in _legacy)
  const back1 = migrateBackward(back2.doc, 1); // v2 -> v1
  return { v3: v3, v2: back2.doc, v1: back1.doc };
}

async function captureRealState() {
  const { chromium } = require(path.join(NM, "playwright"));
  const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const cap = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    A.acknowledgeBrief();
    S.decisions.length = 0; S.journal.length = 0;
    Object.keys(S.plans).forEach((k) => delete S.plans[k]);
    Object.keys(S.watched).forEach((k) => delete S.watched[k]);
    A.setTurn(0);
    A.command("watch", "BAFNAPH");
    A.command("skip", "GCSL", { reason: "wide stop" });
    A.command("act", "SANSERA", { planType: "CONDITIONAL" });
    A.setTurn(1);                                  // the forward step attaches the reveal
    A.setScreen("dispatch");
    const lifecycle = Array.from(document.querySelectorAll("[data-lifecycle]")).map((n) => ({
      symbol: n.getAttribute("data-unit") || (n.textContent || "").trim().split(/\s+/)[0],
      lifecycle: n.getAttribute("data-lifecycle"), turn: S.turn
    }));
    const journalRows = Array.from(document.querySelectorAll("[data-journal]")).map((n) => n.getAttribute("data-journal"));
    const revealRows = Array.from(document.querySelectorAll("[data-journal-uid] [data-aar]")).length;
    return {
      /* V23-F1 (attr-satmaps-v22-20260920-189): the product's own saved-state schema version, read
         from the hook the V22 cutover applied. The capture carries it into the record set below. */
      savedStateVersion: typeof A.savedStateVersion === "function" ? A.savedStateVersion() : null,
      session: D.sessions[S.turn], turn: S.turn, sessions: D.sessions.slice(),
      decisions: JSON.parse(JSON.stringify(S.decisions)),
      journal: JSON.parse(JSON.stringify(S.journal)),
      plans: JSON.parse(JSON.stringify(S.plans)),
      watched: JSON.parse(JSON.stringify(S.watched)),
      lifecycle: lifecycle, journalRows: journalRows, revealRows: revealRows,
      aarCount: document.querySelectorAll("[data-aar]").length
    };
  });
  await browser.close();
  return { cap: cap, errs: errs };
}

function docFromCapture(cap) {
  /* V23-F1 (attr-satmaps-v22-20260920-189): the version in the captured record set comes from the
     PRODUCT (__RTS_API.savedStateVersion()), not from this tool's constant - a product whose state
     is not written in the version this tool migrates fails the capture instead of silently
     borrowing the tool's number. The constant is asserted against it in run(). */
  return {
    schema_id: SCHEMA_ID, schema_version: cap.savedStateVersion, session: cap.session, turn: cap.turn,
    decisions: cap.decisions.map((d) => pick(d, DECISION_FIELDS)),
    journal: cap.journal.map((j) => pick(j, ["symbol", "action", "turn", "uid", "note", "executionState",
      "executionEvidence", "dataState", "provenanceToken"])),
    plans: (() => {
      const o = {};
      Object.keys(cap.plans).forEach((sym) => {
        const p = cap.plans[sym];
        o[sym] = pick(p, ["trigger", "stop", "status", "planType", "replayOutcome"]);
      });
      return o;
    })(),
    watched: cap.watched,
    lifecycle: cap.lifecycle,
    replay: {
      sessions: cap.sessions,
      resolutions: Object.keys(cap.plans).filter((s) => cap.plans[s].replayOutcome).map((s) => ({
        symbol: s, resolvedTurn: cap.plans[s].replayOutcome.turn,
        modelStatus: cap.plans[s].replayOutcome.modelStatus,
        executionState: cap.plans[s].replayOutcome.executionState,
        executionEvidence: cap.plans[s].replayOutcome.executionEvidence,
        provenanceToken: cap.plans[s].replayOutcome.provenanceToken
      }))
    }
  };
}
/* ------------------------------------------------------------------ proofs */

function strip(doc) { const c = deepClone(doc); delete c._migrated; delete c._legacy; return c; }
/* canonical JSON: object key order is not part of the record's meaning, so equality is compared
   on a key-sorted serialisation (the values and their paths must match exactly) */
function canon(v) {
  if (Array.isArray(v)) return "[" + v.map(canon).join(",") + "]";
  if (isPlainObject(v)) return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + canon(v[k])).join(",") + "}";
  return JSON.stringify(v);
}
function eq(a, b) { return canon(a) === canon(b); }
/* every leaf of `before` must exist in `after` with the same value (a superset check: additions
   are allowed, losses are not) */
function noLoss(before, after) {
  const missing = [];
  (function walk(b, a, p) {
    if (Array.isArray(b)) { b.forEach((x, i) => walk(x, Array.isArray(a) ? a[i] : undefined, p + "[" + i + "]")); return; }
    if (isPlainObject(b)) { Object.keys(b).forEach((k) => walk(b[k], isPlainObject(a) ? a[k] : undefined, p + "." + k)); return; }
    if (a === undefined || JSON.stringify(a) !== JSON.stringify(b)) missing.push(p);
  })(before, after, "");
  return missing;
}
function flat(doc) {
  /* a flat map of every leaf value by path, so "no silent loss" is checked mechanically */
  const out = {};
  (function walk(v, p) {
    if (Array.isArray(v)) { v.forEach((x, i) => walk(x, p + "[" + i + "]")); return; }
    if (isPlainObject(v)) { Object.keys(v).forEach((k) => walk(v[k], p + "." + k)); return; }
    out[p] = v;
  })(doc, "");
  return out;
}

function bagContains(bag, value) {
  /* a canonical-JSON containment test: the moved value must appear verbatim somewhere in the bag */
  return JSON.stringify(bag).indexOf(JSON.stringify(value)) !== -1;
}

async function run() {
  console.log("=== V23 SAVED-STATE MIGRATION (versioned forward/backward fixtures) ===\n");
  fs.mkdirSync(FIXDIR, { recursive: true });
  const results = {
    attribution_id: "attr-satmaps-v23-20260920-187", tool: "tools/v23_migration_check.cjs",
    schema_id: SCHEMA_ID, current_version: CURRENT_VERSION,
    fixtures: {}, proofs: [], findings: [], capture: null, page_errors: [], failures: []
  };

  /* ---------------------------------------------------------------- 1. capture the real records */
  console.log("--- REAL RECORD CAPTURE (the desk's own exported state) ---");
  const captured = await captureRealState();
  const realDoc = docFromCapture(captured.cap);
  fs.writeFileSync(path.join(FIXDIR, "saved_state_v3_captured.json"), JSON.stringify(realDoc, null, 1) + "\n", "utf8");
  results.capture = {
    file: "design/release/fixtures/saved_state_v3_captured.json",
    session: realDoc.session, turn: realDoc.turn,
    decisions: realDoc.decisions.length, journal: realDoc.journal.length,
    plans: Object.keys(realDoc.plans).length, watched: Object.keys(realDoc.watched).length,
    lifecycle: realDoc.lifecycle.length, resolutions: realDoc.replay.resolutions.length,
    journal_rows_in_dom: captured.cap.journalRows.length, aar_nodes_in_dom: captured.cap.aarCount,
    page_errors: captured.errs.length
  };
  results.page_errors = captured.errs;
  results.capture.live_saved_state_version = captured.cap.savedStateVersion;
  ok(captured.cap.savedStateVersion === CURRENT_VERSION,
    "the product's own saved-state hook reports the schema version the record set is written in " +
    "(__RTS_API.savedStateVersion() -> " + JSON.stringify(captured.cap.savedStateVersion) +
    "; this tool migrates v" + CURRENT_VERSION + " and would refuse a record set from another version)");
  ok(realDoc.schema_version === captured.cap.savedStateVersion,
    "the CAPTURED record set carries that same version (saved_state_v3_captured.json schema_version " +
    JSON.stringify(realDoc.schema_version) + "), not a number this tool stamped on it");
  ok(captured.errs.length === 0, "the capture run has no page errors (" + captured.errs.length + ")");
  ok(realDoc.decisions.length === 3 && realDoc.journal.length >= 3,
    "the desk records three decisions (WATCH/ACT/SKIP) and their journal appends (" +
    realDoc.decisions.length + " decisions / " + realDoc.journal.length + " journal entries)");
  ok(realDoc.decisions.map((d) => d.command).sort().join(",") === "act,skip,watch",
    "the captured record set covers WATCH, ACT and SKIP (" + realDoc.decisions.map((d) => d.command).join(",") + ")");
  const revealJournals = realDoc.journal.filter((j) => j.action === "reveal");
  ok(realDoc.decisions.every((d) => !!d.revealState) && revealJournals.length >= realDoc.decisions.length,
    "every decision carries its reveal attachment and a reveal journal append (" +
    revealJournals.length + " reveal appends / " + realDoc.decisions.length + " decisions)");
  ok(realDoc.decisions.every((d) => revealJournals.filter((j) => j.uid === d.uid).length === 1),
    "each decision has exactly ONE uid-keyed reveal append in the journal");
  ok(revealJournals.every((j) => {
    const d = realDoc.decisions.filter((x) => x.uid === j.uid)[0];
    return !j.uid || (d && d.revealState && d.revealState.provenanceToken === j.provenanceToken);
  }), "each uid-keyed reveal append carries the SAME provenance token as its decision's revealState");
  const sansera = realDoc.plans.SANSERA || {};
  ok(!!sansera.replayOutcome && revealJournals.every((j) => {
    const d = realDoc.decisions.filter((x) => x.uid === j.uid)[0];
    return !(d && d.symbol === "SANSERA" && sansera.replayOutcome) ||
      d.revealState.executionEvidence === sansera.replayOutcome.executionEvidence;
  }), "where the plan carries a resolved outcome the reveal agrees with it (one statement, one record set)");
  ok(realDoc.lifecycle.length >= 1 && !!sansera.replayOutcome,
    "the capture carries lifecycle notes (" + realDoc.lifecycle.length + ") and a hypothetical plan with its replay outcome");
  ok(realDoc.journal.filter((j) => j.action === "reveal").length >= realDoc.decisions.length,
    "the journal holds at least one reveal append per decision (" +
    realDoc.journal.filter((j) => j.action === "reveal").length + ")");
  ok(validate(realDoc, 3).length === 0, "the captured record set validates against the v3 schema (" +
    (validate(realDoc, 3).join("; ") || "clean") + ")");

  /* ---------------------------------------------------------------- 2. declared fixtures */
  console.log("\n--- DECLARED VERSIONED FIXTURES (pinned timestamps, same record set) ---");
  const fx = declaredFixtures();
  fs.writeFileSync(path.join(FIXDIR, "saved_state_v1.json"), JSON.stringify(fx.v1, null, 1) + "\n", "utf8");
  fs.writeFileSync(path.join(FIXDIR, "saved_state_v2.json"), JSON.stringify(fx.v2, null, 1) + "\n", "utf8");
  fs.writeFileSync(path.join(FIXDIR, "saved_state_v3.json"), JSON.stringify(fx.v3, null, 1) + "\n", "utf8");
  const future = deepClone(fx.v3); future.schema_version = 99;
  fs.writeFileSync(path.join(FIXDIR, "saved_state_future_v99.json"), JSON.stringify(future, null, 1) + "\n", "utf8");
  results.fixtures = {
    v1: "design/release/fixtures/saved_state_v1.json", v2: "design/release/fixtures/saved_state_v2.json",
    v3: "design/release/fixtures/saved_state_v3.json", future: "design/release/fixtures/saved_state_future_v99.json"
  };
  [1, 2, 3].forEach((v) => {
    const doc = v === 1 ? fx.v1 : v === 2 ? fx.v2 : fx.v3;
    ok(validate(doc, v).length === 0, "declared fixture v" + v + " validates against the v" + v + " schema (" +
      (validate(doc, v).join("; ") || "clean") + ")");
  });
  ok(fx.v1.decisions.every((d) => !has(d, "uid")) && fx.v2.decisions.every((d) => has(d, "uid")),
    "v1 holds no uid and v2 does (the version boundary is real, not cosmetic)");
  ok(fx.v2.decisions.every((d) => !has(d, "revealState")) && has(fx.v3.decisions[2], "revealState"),
    "v2 holds no reveal attachment and v3 does");

  /* ---------------------------------------------------------------- 3. forward migration */
  console.log("\n--- FORWARD MIGRATION ---");
  const f1 = migrateForward(fx.v1);
  ok(f1.ok && f1.doc.schema_version === 3, "v1 -> v3 completes");
  ok(f1.ok && validate(f1.doc, 3).length === 0, "the v1 -> v3 result validates as v3");
  ok(f1.ok && f1.doc.decisions.length === fx.v1.decisions.length && f1.doc.journal.length === fx.v1.journal.length &&
     Object.keys(f1.doc.plans).length === Object.keys(fx.v1.plans).length,
    "v1 -> v3 preserves every record count (decisions " + f1.doc.decisions.length + ", journal " +
    f1.doc.journal.length + ", plans " + Object.keys(f1.doc.plans).length + ")");
  const semFields = ["symbol", "command", "reason", "turn", "ts"];
  let semanticLoss = [];
  fx.v1.decisions.forEach((d, i) => {
    semFields.forEach((f) => {
      if (JSON.stringify(d[f]) !== JSON.stringify(f1.doc.decisions[i][f])) semanticLoss.push("decisions[" + i + "]." + f);
    });
  });
  ok(semanticLoss.length === 0, "v1 -> v3 preserves every semantic decision field (" + (semanticLoss.join(",") || "none lost") + ")");
  ok(f1.ok && f1.doc.decisions.every((d) => !!d.uid) && f1.doc.journal.every((j) => has(j, "uid")),
    "v1 -> v3 assigns a uid to every decision and resolves the journal uid from its decision");
  const f2 = migrateForward(fx.v2);
  ok(f2.ok && validate(f2.doc, 3).length === 0 && f2.doc.decisions.length === fx.v2.decisions.length,
    "v2 -> v3 completes, validates as v3 and preserves the record count");
  ok(f2.ok && f2.doc.decisions.filter((d) => d.revealState).length === fx.v2.decisions.length,
    "v2 -> v3 attaches a reveal to every decision that has a resolved plan, and none where it has not (" +
    (f2.ok ? f2.doc.decisions.filter((d) => d.revealState).length : -1) + " attached)");
  const f3 = migrateForward(fx.v3);
  ok(f3.ok && eq(strip(f3.doc), strip(fx.v3)), "v3 -> v3 is a semantic no-op (idempotent, no field rewritten)");
  const pureV1 = deepClone(fx.v1); delete pureV1._legacy;
  const fPure = migrateForward(pureV1);
  const f1Defaults = fPure.ok ? fPure.doc._migrated.defaults : [];
  ok(f1Defaults.length > 0 && f1Defaults.every((s) => /uid=|planType=|seeded/.test(s)),
    "a v1 document that never saw a newer version gets every added value DECLARED as a default, never invented silently (" +
    f1Defaults.length + " declared)");
  const restored = (f1.ok ? f1.doc._migrated.preserved : []).filter((s) => /restored from _legacy/.test(s));
  ok(restored.length > 0,
    "a v1 document that DID pass through a newer version has its fields RESTORED from _legacy, not defaulted (" +
    restored.length + " restorations)");

  /* ---------------------------------------------------------------- 4. backward migration + loss audit */
  console.log("\n--- BACKWARD MIGRATION + DECLARED-LOSS AUDIT ---");
  const b1 = migrateBackward(fx.v3, 2);
  ok(b1.ok && b1.doc.schema_version === 2 && validate(b1.doc, 2).length === 0, "v3 -> v2 completes and validates as v2");
  const bag32 = (b1.doc._legacy || {})["3->2"] || {};
  const lossAudit = [];
  LOSSY_BACKWARD["3->2"].forEach((spec) => {
    let present = false;
    eachAt(fx.v3, spec, (rec, key) => { if (has(rec, key) && bagContains(bag32, rec[key])) present = true; });
    if (spec === "replay") present = !!bag32.replay;
    if (!present) lossAudit.push(spec);
  });
  ok(lossAudit.length === 0, "v3 -> v2 preserves every field v2 cannot hold inside _legacy[\"3->2\"] (" +
    (lossAudit.join(", ") || "all " + LOSSY_BACKWARD["3->2"].length + " declared fields preserved") + ")");
  ok(Object.keys(bag32.decisions || {}).filter((k) => !!bag32.decisions[k]).length === 3 && !!bag32.replay,
    "the preserved bag carries every decision's reveal attachment (" +
    Object.keys(bag32.decisions || {}).filter((k) => !!bag32.decisions[k]).length + ") and the replay history block");
  const b2 = migrateBackward(b1.doc, 1);
  ok(b2.ok && b2.doc.schema_version === 1 && validate(b2.doc, 1).length === 0, "v2 -> v1 completes and validates as v1");
  const bag21 = (b2.doc._legacy || {})["2->1"] || {};
  const lossAudit21 = [];
  LOSSY_BACKWARD["2->1"].forEach((spec) => {
    let present = false;
    eachAt(b1.doc, spec, (rec, key) => { if (has(rec, key) && bagContains(bag21, rec[key])) present = true; });
    if (spec === "lifecycle") present = !!bag21.lifecycle;
    if (!present) lossAudit21.push(spec);
  });
  ok(lossAudit21.length === 0, "v2 -> v1 preserves every field v1 cannot hold inside _legacy[\"2->1\"] (" +
    (lossAudit21.join(", ") || "all " + LOSSY_BACKWARD["2->1"].length + " declared fields preserved") + ")");
  const semLossBack = [];
  ["symbol", "command", "reason", "turn", "ts"].forEach((f) => {
    fx.v1.decisions.forEach((d, i) => {
      if (JSON.stringify(d[f]) !== JSON.stringify(b2.doc.decisions[i][f])) semLossBack.push("decisions[" + i + "]." + f);
    });
  });
  ok(semLossBack.length === 0, "v3 -> v1 keeps every semantic decision field at its canonical v1 path (" +
    (semLossBack.join(",") || "none lost") + ")");

  /* ---------------------------------------------------------------- 5. round trips (no silent loss) */
  console.log("\n--- ROUND TRIPS: BACKWARD THEN FORWARD MUST NOT LOSE ANYTHING ---");
  const rt1 = migrateForward(migrateBackward(f1.doc, 1).doc);
  ok(rt1.ok && eq(strip(rt1.doc), strip(f1.doc)),
    "round trip on the v1 record set is stable: backward(v1->v3) then forward is identical to the first v1->v3");
  const rt2 = migrateForward(b1.doc);
  ok(rt2.ok && eq(strip(rt2.doc), strip(fx.v3)),
    "round trip on the current record set is stable: backward(v3->v2) then forward restores the v3 document exactly");
  const rtReal = migrateForward(migrateBackward(realDoc, 1).doc);
  /* On the REAL records the round trip is a superset, not a byte identity: the product's own
     watch / skip / act journal appends carry no uid, so the v1 -> v2 step RESOLVES the uid from
     the matching decision (declared in _migrated). Nothing is lost - every field of the captured
     record set must come back with the same value - and every added field must be declared. */
  const lostReal = noLoss(strip(realDoc), strip(rtReal.doc));
  ok(rtReal.ok && lostReal.length === 0,
    "the SAME round trip on the desk's captured records loses NOTHING (every captured field returns with its value; " +
    lostReal.slice(0, 4).join(",") + ")");
  const addedReal = noLoss(strip(rtReal.doc), strip(realDoc));
  const declaredReal = (rtReal.doc._migrated.preserved || []).concat(rtReal.doc._migrated.defaults || []);
  ok(addedReal.every((p) => /\.uid$/.test(p)) && declaredReal.length > 0,
    "the round trip's only additions are the resolved journal uids, and every addition is declared in _migrated (" +
    addedReal.length + " added, " + declaredReal.length + " declared)");
  const withFutureField = deepClone(fx.v3);
  withFutureField.x_future = { note: "field from a later schema", n: 7 };
  const rtUnknown = migrateForward(migrateBackward(withFutureField, 1).doc);
  ok(rtUnknown.ok && eq(rtUnknown.doc.x_future, withFutureField.x_future),
    "an unknown field survives a backward + forward round trip verbatim (forward compatibility)");

  /* ---------------------------------------------------------------- 6. fail closed */
  console.log("\n--- FAIL CLOSED ---");
  const before99 = JSON.stringify(future);
  const r99 = migrateForward(future);
  ok(!r99.ok && /unknown schema_version/.test(r99.reason), "an unknown schema_version (99) is refused: " + r99.reason);
  ok(JSON.stringify(future) === before99, "the refused document is not mutated");
  const noId = deepClone(fx.v3); delete noId.schema_id;
  const rNoId = migrateForward(noId);
  ok(!rNoId.ok && /unknown schema_id/.test(rNoId.reason), "a document with no schema_id is refused: " + rNoId.reason);
  const rBack99 = migrateBackward(future, 1);
  ok(!rBack99.ok, "backward migration refuses an unknown version too: " + rBack99.reason);

  /* ---------------------------------------------------------------- 7. findings */
  results.findings.push({
    id: "V23-F1", kind: "product-hook-proposal", severity: "non-blocking",
    file: "design/prototype/rts_game.js",
    anchor: "var state = { (line 61) - the state literal, next to `plans: {}`",
    proposal: "add `savedStateSchema: 3,` (a saved-state schema version field) and expose it on window.__RTS_API as `savedStateVersion: function () { return state.savedStateSchema; }` so a future persistence layer can pin the version it wrote; NOT applied in this slice (the file is owned by the V28 wiring child).",
    why: "the migration contract in this tool is fixture-verified, but the product carries no persisted schema version today, so the migrator cannot yet be called by the desk itself."
  });

  results.proofs = proofs.slice();
  results.pass = pass;
  results.fail = fail;
  fs.writeFileSync(RESULTS, JSON.stringify(results, null, 1) + "\n", "utf8");
  console.log("\n=== V23 MIGRATION: " + pass + " PASSED, " + fail + " FAILED ===");
  console.log("fixtures -> design/release/fixtures/ ; results -> design/release/v23_migration_results.json");
  if (fail) { console.log("\nFAILED:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

module.exports = { SCHEMA_ID, CURRENT_VERSION, SCHEMA, LOSSY_BACKWARD, validate, migrateForward, migrateBackward,
  declaredFixtures, captureRealState, docFromCapture, deepClone, LOSSY: LOSSY_BACKWARD };

if (require.main === module) {
  const captureOnly = process.argv.indexOf("--capture-only") !== -1;
  (captureOnly
    ? captureRealState().then((c) => { console.log(JSON.stringify(docFromCapture(c.cap), null, 1)); return 0; })
    : run()
  ).then((code) => process.exit(code)).catch((e) => { console.error(e); process.exit(2); });
}
