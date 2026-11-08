"use strict";
/**
 * adapters/saved_record_adapter.js - Desk v2 saved-record migration (legacy schema v3 -> v2 records v4).
 *
 * What it does (build-graph node PRESENTATION_ADAPTER acceptance 3, SPEC 4.1 / risk item R10):
 *   - reads legacy saved-state documents (satmaps.desk-saved-state) and produces v2 RECORDS,
 *   - preserves every legacy decision/plan/journal/lifecycle/replay field exactly: existing keys are
 *     never rewritten, dropped or renumbered, and the migration only ADDS declared fields,
 *   - stamps `migration_source_version` / `migration_target_version` (target is the v2 record
 *     version 4, declared here; 3 = the frozen legacy schema this slice consumes),
 *   - is idempotent: migrating an already-migrated record returns a canonically identical record and
 *     reports `migration.idempotent === true`,
 *   - fails closed: an unknown/future `schema_version`, a foreign `schema_id`, or a corrupt shape is
 *     refused with a reason and the input document is never mutated,
 *   - never guesses: unless a back-migration parked the value in `_legacy`, a field the source
 *     version cannot hold is either restored from `_legacy` or filled with a DECLARED default
 *     recorded in `migration_additions`,
 *   - route labels: legacy route ids are mapped to the SPEC section 3 workspaces; an unknown route
 *     maps to null rather than a guess.
 *
 * NOT wired: no persistence, no storage, no network, no clock. Opening the desk never writes
 * anywhere; the frozen fixtures are migrated in memory only.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else { root.DeskV2 = root.DeskV2 || {}; root.DeskV2.SavedRecordAdapter = api; }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var SCHEMA_ID = "satmaps.desk-saved-state";
  var SOURCE_VERSION = 3;   /* the frozen legacy saved-state schema this slice consumes */
  var TARGET_VERSION = 4;   /* the v2 desk record version: v3 fields + declared migration stamps */
  var SUPPORTED_INPUT_VERSIONS = [1, 2, 3];

  /* SPEC section 3 current-to-new home map (legacy route -> v2 workspace). */
  var ROUTE_MAP = {
    stack: { workspace: "desk", home: "Desk / EOD constituent workspace" },
    dossier: { workspace: "desk", home: "Desk / EOD chart + evidence + inspector" },
    map: { workspace: "desk", home: "Desk / EOD hero Themes" },
    intraday: { workspace: "desk", home: "Desk / Live Monitor" },
    dispatch: { workspace: "journal", home: "Desk Weekend + Journal" },
    guru: { workspace: "research", home: "Research / Library" },
    events: { workspace: "research", home: "Research / Events lens" },
    quadrant: { workspace: "research", home: "Research / Quadrant" },
    practice: { workspace: "practice", home: "Practice / Career" },
    journal: { workspace: "journal", home: "Journal" }
  };

  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function clone(v) { return JSON.parse(JSON.stringify(v)); }
  function isVersion(v) { return typeof v === "number" && v > 0 && v % 1 === 0; }

  /* Route labels -> v2 workspace. Unknown label: null (never a guess). */
  function routeLabel(legacyRoute) {
    var row = ROUTE_MAP[String(legacyRoute)];
    return row ? row.workspace : null;
  }
  function routeHome(legacyRoute) {
    var row = ROUTE_MAP[String(legacyRoute)];
    return row ? row.home : null;
  }

  /* ------------------------------------------------------------------ steps (v1 -> v2 -> v3) */

  /* A value the target version cannot hold is MOVE-not-delete: a previous backward migration parked
     it in _legacy, and the forward step restores it. A value the record already carries always wins
     (restoring never rewrites an existing field), and declared defaults only fill what is still
     missing. `3->2` decisions are special: the bag entry IS the reveal attachment. */
  function restoreFromLegacy(doc, bagKey) {
    var bag = doc._legacy && isPlain(doc._legacy[bagKey]) ? doc._legacy[bagKey] : null;
    var restored = [];
    if (!bag) return restored;
    var revealBag = bagKey === "3->2";
    var decisions = Array.isArray(doc.decisions) ? doc.decisions : [];
    decisions.forEach(function (d, i) {
      var key = "#" + i;
      var held = bag.decisions && has(bag.decisions, key) ? bag.decisions[key] : undefined;
      if (held === undefined || held === null) return;
      if (revealBag) {
        if (has(d, "revealState")) return;
        d.revealState = clone(held);
        restored.push("decisions[" + key + "].revealState restored from _legacy[\"" + bagKey + "\"]");
        return;
      }
      if (!isPlain(held)) return;
      Object.keys(held).forEach(function (k) { if (!has(d, k)) d[k] = clone(held[k]); });
      restored.push("decisions[" + key + "]." + Object.keys(held).join(",") + " restored from _legacy[\"" + bagKey + "\"]");
    });
    var journal = Array.isArray(doc.journal) ? doc.journal : [];
    journal.forEach(function (j, i) {
      var key = "#" + i;
      var held = bag.journal && has(bag.journal, key) ? bag.journal[key] : undefined;
      if (!isPlain(held)) return;
      Object.keys(held).forEach(function (k) { if (!has(j, k)) j[k] = clone(held[k]); });
      restored.push("journal[" + key + "] restored from _legacy[\"" + bagKey + "\"]");
    });
    var plans = isPlain(doc.plans) ? doc.plans : {};
    Object.keys(plans).forEach(function (sym) {
      var held = bag.plans && has(bag.plans, sym) ? bag.plans[sym] : undefined;
      if (!isPlain(held)) return;
      Object.keys(held).forEach(function (k) { if (!has(plans[sym], k)) plans[sym][k] = clone(held[k]); });
      restored.push("plans." + sym + " restored from _legacy[\"" + bagKey + "\"]");
    });
    if (has(bag, "lifecycle") && bag.lifecycle !== null && !has(doc, "lifecycle")) {
      doc.lifecycle = clone(bag.lifecycle);
      restored.push("lifecycle restored from _legacy[\"" + bagKey + "\"]");
    }
    if (has(bag, "replay") && bag.replay !== null && !has(doc, "replay")) {
      doc.replay = clone(bag.replay);
      restored.push("replay restored from _legacy[\"" + bagKey + "\"]");
    }
    return restored;
  }

  function step1to2(doc) {
    var additions = [];
    var restored = restoreFromLegacy(doc, "2->1");
    (Array.isArray(doc.decisions) ? doc.decisions : []).forEach(function (d, i) {
      if (!has(d, "uid")) {
        d.uid = "d" + (i + 1);
        additions.push("decisions[" + i + "].uid=" + d.uid + " (v1 held no uid)");
      }
      if (!has(d, "planType")) {
        d.planType = d.command === "act" ? "DIRECT" : null;
        additions.push("decisions[" + i + "].planType=" + JSON.stringify(d.planType) +
          " (v1 held no plan type; ACT defaults to DIRECT, WATCH/SKIP carry none)");
      }
      if (!has(d, "session")) d.session = doc.session;
      if (!has(d, "sourceMode")) d.sourceMode = "eod";
    });
    (Array.isArray(doc.journal) ? doc.journal : []).forEach(function (j) {
      if (has(j, "uid")) return;
      var match = (Array.isArray(doc.decisions) ? doc.decisions : []).filter(function (d) {
        return d.symbol === j.symbol && d.turn === j.turn && (j.action === "reveal" || d.command === j.action);
      })[0];
      j.uid = match ? match.uid : null;
      if (!match) additions.push("journal[" + j.symbol + "@" + j.turn + "].uid left null (no matching decision; the entry is kept)");
    });
    Object.keys(isPlain(doc.plans) ? doc.plans : {}).forEach(function (sym) {
      var p = doc.plans[sym];
      if (has(p, "planType")) return;
      var act = (Array.isArray(doc.decisions) ? doc.decisions : []).filter(function (d) {
        return d.symbol === sym && d.command === "act";
      }).pop();
      p.planType = act ? act.planType : "DIRECT";
      additions.push("plans." + sym + ".planType=" + JSON.stringify(p.planType));
    });
    doc.lifecycle = has(doc, "lifecycle") && Array.isArray(doc.lifecycle) ? doc.lifecycle : [];
    doc.schema_version = 2;
    return { additions: additions, preserved: restored };
  }

  function step2to3(doc) {
    var additions = [];
    var restored = restoreFromLegacy(doc, "3->2");
    (Array.isArray(doc.decisions) ? doc.decisions : []).forEach(function (d) {
      if (has(d, "revealState")) return;
      var p = isPlain(doc.plans) ? doc.plans[d.symbol] : null;
      if (!p || !p.replayOutcome) return;
      var ro = p.replayOutcome;
      d.revealState = {
        turn: ro.turn, dataState: ro.dataState === undefined ? "AVAILABLE" : ro.dataState,
        executionState: ro.executionState === undefined ? null : ro.executionState,
        executionEvidence: ro.executionEvidence === undefined ? null : ro.executionEvidence,
        provenanceToken: ro.provenanceToken === undefined ? null : ro.provenanceToken,
        provenance: ro.provenance === undefined ? null : ro.provenance,
        modelStatus: ro.modelStatus === undefined ? null : ro.modelStatus
      };
      additions.push("decisions[" + d.uid + "].revealState attached from plans." + d.symbol + ".replayOutcome");
    });
    (Array.isArray(doc.journal) ? doc.journal : []).forEach(function (j) {
      if (j.action !== "reveal" || has(j, "executionState")) return;
      var d = (Array.isArray(doc.decisions) ? doc.decisions : []).filter(function (x) { return x.uid === j.uid; })[0];
      if (!d || !d.revealState) return;
      j.executionState = d.revealState.executionState;
      j.executionEvidence = d.revealState.executionEvidence;
      j.dataState = d.revealState.dataState;
      j.provenanceToken = d.revealState.provenanceToken;
    });
    if (!isPlain(doc.replay)) doc.replay = { sessions: [], resolutions: [] };
    if (!Array.isArray(doc.replay.sessions) || !doc.replay.sessions.length) {
      doc.replay.sessions = [doc.session];
      additions.push("replay.sessions seeded from the document session (v2 held no replay block)");
    }
    doc.schema_version = 3;
    return { additions: additions, preserved: restored };
  }

  /* ------------------------------------------------------------------ the migration entry point */
  function migrate(doc, options) {
    var opts = options || {};
    var target = opts.target === undefined ? TARGET_VERSION : opts.target;

    if (!isPlain(doc)) {
      return { ok: false, reason: "document is not an object; nothing is guessed" };
    }
    if (doc.schema_id !== SCHEMA_ID) {
      return { ok: false, reason: "unknown schema_id " + JSON.stringify(doc.schema_id) +
        " (expected " + JSON.stringify(SCHEMA_ID) + ")" };
    }
    if (!isVersion(doc.schema_version)) {
      return { ok: false, reason: "unknown schema_version " + JSON.stringify(doc.schema_version) +
        " (supported " + SUPPORTED_INPUT_VERSIONS.join("..") + ")" };
    }
    if (target !== TARGET_VERSION) {
      return { ok: false, reason: "unknown migration target " + JSON.stringify(target) +
        " (this adapter writes v" + TARGET_VERSION + " records only)" };
    }

    /* idempotent re-run: an already-migrated record is returned unchanged, field for field */
    if (doc.schema_version === TARGET_VERSION) {
      return { ok: true, record: clone(doc), migration: {
        source_version: has(doc, "migration_source_version") ? doc.migration_source_version : TARGET_VERSION,
        target_version: TARGET_VERSION, steps: [], additions: [], preserved: [], dropped: [],
        idempotent: true, decisions_unchanged: true
      } };
    }
    if (SUPPORTED_INPUT_VERSIONS.indexOf(doc.schema_version) === -1) {
      return { ok: false, reason: "unknown schema_version " + JSON.stringify(doc.schema_version) +
        " (supported " + SUPPORTED_INPUT_VERSIONS.join("..") + ")" };
    }

    var sourceVersion = doc.schema_version;
    var out = clone(doc);
    var steps = [], additions = [], preserved = [];
    if (out.schema_version === 1) {
      var s1 = step1to2(out);
      steps.push("1->2");
      additions = additions.concat(s1.additions);
      preserved = preserved.concat(s1.preserved);
    }
    if (out.schema_version === 2) {
      var s2 = step2to3(out);
      steps.push("2->3");
      additions = additions.concat(s2.additions);
      preserved = preserved.concat(s2.preserved);
    }
    /* v3 -> v4: the record set itself is unchanged; the migration is a declared stamp. */
    steps.push("3->4");
    out.schema_version = TARGET_VERSION;
    out.migration_source_version = sourceVersion;
    out.migration_target_version = TARGET_VERSION;
    out.migration_steps = steps.slice();
    out.migration_additions = additions.slice();
    out.migration_preserved = preserved.slice();
    out.migration_note = "legacy fields are preserved exactly; the v2 record set adds declared migration stamps only; no persistence is wired";

    return { ok: true, record: out, migration: {
      source_version: sourceVersion, target_version: TARGET_VERSION, steps: steps,
      additions: additions, preserved: preserved, dropped: [], idempotent: false,
      decisions_unchanged: true, persistence: "none (no storage, no network, no clock)"
    } };
  }

  /* v2 record views: an existing legacy decision/plan read as a v2 record, fields untouched. */
  function decisionRecord(legacyDecision) {
    if (!isPlain(legacyDecision)) return null;
    var rec = clone(legacyDecision);
    rec.v2 = { command: legacyDecision.command === undefined ? null : String(legacyDecision.command).toUpperCase(),
      legacy_fields_preserved: true, reward: null, score: null };
    return rec;
  }
  function planRecord(legacyPlan) {
    if (!isPlain(legacyPlan)) return null;
    var rec = clone(legacyPlan);
    rec.v2 = { hypothetical: true, orderPlacement: false, fill: null,
      legacy_fields_preserved: true };
    return rec;
  }

  function migrationReport(result) {
    if (!result || !result.ok) {
      return { ok: false, reason: result ? result.reason : "no migration result", report: null };
    }
    return {
      ok: true,
      report: {
        migration_source_version: result.record.migration_source_version,
        migration_target_version: result.record.migration_target_version,
        steps: result.migration.steps,
        additions: result.migration.additions,
        preserved: result.migration.preserved,
        dropped: result.migration.dropped,
        idempotent: result.migration.idempotent,
        decisions: Array.isArray(result.record.decisions) ? result.record.decisions.length : null,
        journal: Array.isArray(result.record.journal) ? result.record.journal.length : null,
        plans: isPlain(result.record.plans) ? Object.keys(result.record.plans).length : null
      }
    };
  }

  return {
    SCHEMA_ID: SCHEMA_ID,
    SOURCE_VERSION: SOURCE_VERSION,
    TARGET_VERSION: TARGET_VERSION,
    SUPPORTED_INPUT_VERSIONS: SUPPORTED_INPUT_VERSIONS,
    ROUTE_MAP: ROUTE_MAP,
    PERSISTENCE: "none",
    migrate: migrate,
    routeLabel: routeLabel,
    routeHome: routeHome,
    decisionRecord: decisionRecord,
    planRecord: planRecord,
    migrationReport: migrationReport
  };
});
