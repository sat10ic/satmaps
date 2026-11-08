"use strict";
/**
 * test_desk_presentation_state.cjs - Desk v2 pure-reducer + saved-record migration semantics.
 * (SPEC 4.1 store contract / 4.2 selection and inputs / 7.1 pure reducer tests; build-graph node
 * PRESENTATION_ADAPTER acceptance 2/3/5.)
 *
 * Must FAIL when:
 *   - migration changes a decision (any legacy field rewritten, dropped or renumbered),
 *   - selection is cleared anywhere it should not be (lens, display filter, hidden selection),
 *   - a display filter changes the analytic denominator,
 *   - migration is not idempotent, or an unknown/future schema version is not refused,
 *   - a reducer mutates its input state.
 *
 *   node design/desk_v2/tests/test_desk_presentation_state.cjs < /dev/null
 */
const path = require("path");
const fs = require("fs");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const FIXTURES = path.join(SATMAPS, "design", "release", "fixtures");

const Store = require(path.join(V2, "desk_v2.js"));
const SavedRecord = require(path.join(V2, "adapters", "saved_record_adapter.js"));
const PayloadAdapter = require(path.join(V2, "adapters", "payload_adapter.js"));

const SPEC_PRESENTATION_KEYS = ["workspace", "deskMode", "selectedSymbol", "selectedThemeId",
  "hoveredId", "compareIds", "lens", "metric", "displayFilter", "cohortMode", "quadrant",
  "coachDismissed", "practice"];
const REQUIRED_EVENTS = ["selection.changed", "selection.hidden", "theme.drilled", "lens.changed",
  "metric.changed", "cohort.changed", "decision.recorded", "plan.locked", "practice.revealed",
  "coach.opened", "journal.reviewed"];

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
function canon(v) {
  if (Array.isArray(v)) return "[" + v.map(canon).join(",") + "]";
  if (isPlain(v)) return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + canon(v[k])).join(",") + "}";
  return JSON.stringify(v);
}
function eq(a, b) { return canon(a) === canon(b); }
/* every leaf of `before` must exist in `after` with the same value (superset check: additions ok) */
function noLoss(before, after) {
  const missing = [];
  (function walk(b, a, p) {
    if (Array.isArray(b)) { b.forEach((x, i) => walk(x, Array.isArray(a) ? a[i] : undefined, p + "[" + i + "]")); return; }
    if (isPlain(b)) { Object.keys(b).forEach((k) => walk(b[k], isPlain(a) ? a[k] : undefined, p + "." + k)); return; }
    if (a === undefined || canon(a) !== canon(b)) missing.push(p);
  })(before, after, "");
  return missing;
}
function loadStores() {
  const scope = {};
  ["rts_data.js", "rts_metrics.js", "rts_histories.js", "rts_ohlc.js", "rts_events.js"].forEach((f) => {
    const src = fs.readFileSync(path.join(SATMAPS, "design", "prototype", f), "utf8");
    new Function("window", src + "\nreturn window;")(scope);
  });
  return scope;
}
function fixture(name) { return JSON.parse(fs.readFileSync(path.join(FIXTURES, name), "utf8")); }
/* The migration is REQUIRED to change `schema_version` (that is the version stamp); every other
   legacy leaf must survive with its exact value, which is what the loss audit asserts. */
function beforeDocForLoss(doc) {
  const copy = JSON.parse(JSON.stringify(doc));
  copy.schema_version = SavedRecord.TARGET_VERSION;
  return copy;
}

const stores = loadStores();
const snapshot = PayloadAdapter.readStores(stores);
const store = Store.createStore();

/* ------------------------------------------------------------------ 1. store contract (SPEC 4.1) */
section("1. STORE CONTRACT (SPEC 4.1 exact presentation shape)");
const st0 = store.getState();
ok(isPlain(st0.presentation) === true, "the state carries a `presentation` branch");
ok(eq(Object.keys(st0.presentation).sort(), SPEC_PRESENTATION_KEYS.slice().sort()),
  "presentation carries exactly the SPEC 4.1 keys (" + Object.keys(st0.presentation).join(",") + ")");
ok(st0.presentation.workspace === "desk" && st0.presentation.deskMode === "eod" &&
  st0.presentation.lens === "flat" && st0.presentation.metric === "rs63_pp" &&
  st0.presentation.cohortMode === "source-default" &&
  st0.presentation.selectedSymbol === null && st0.presentation.selectedThemeId === null &&
  st0.presentation.hoveredId === null && eq(st0.presentation.compareIds, [null, null]) &&
  eq(st0.presentation.quadrant, { x: "rmv_raw", y: "rvol20", trails: false }) &&
  eq(st0.presentation.practice, { bundleId: null, visibility: "hidden", stage: null, decisionId: null }),
  "SPEC 4.1 defaults are exactly as declared (workspace/deskMode/lens/metric/cohortMode/quadrant/practice)");
ok(SPEC_PRESENTATION_KEYS.every((k) => k !== "displayFilter" || isPlain(st0.presentation.displayFilter)),
  "displayFilter is a plain object (display-only filter state)");
ok(isPlain(st0.records) && Array.isArray(st0.records.decisions) && isPlain(st0.records.plans),
  "appended decision/plan records live in a separate `records` branch (the presentation store is not extended with payload truth)");

section("2. SPEC 4.2 EVENT LIST IS IMPLEMENTED AND PURE");
ok(eq(Store.REQUIRED_EVENTS.slice().sort(), REQUIRED_EVENTS.slice().sort()),
  "desk_v2.js declares the eleven SPEC 4.2 events (" + Store.REQUIRED_EVENTS.length + ")");
const dispatchable = [];
REQUIRED_EVENTS.forEach((t) => {
  const ev = { type: t, symbol: "BAFNAPH", themeId: "auto-components", lens: "flat", metric: "rs63_pp",
    cohort: "source-default", mode: "source-default", command: "WATCH", planType: "DIRECT",
    bundleId: "b1", decisionId: "d1", termId: "rs63_pp", entryId: "j1", by: "lens", reason: "x" };
  try {
    const out = store.dispatch(ev);
    if (out && out.state && out.intent && typeof out.intent.kind === "string") dispatchable.push(t);
  } catch (e) { /* recorded below */ }
});
ok(dispatchable.length === REQUIRED_EVENTS.length,
  "every required event dispatches to {state, intent} (" + dispatchable.length + "/" + REQUIRED_EVENTS.length + ")");
const unknown = store.dispatch({ type: "not.an.event" });
ok(unknown.intent.kind === "event.unknown" && unknown.state === store.getState(),
  "an unknown event is refused without mutating state (intent " + unknown.intent.kind + ")");

section("3. REDUCERS ARE PURE (no input mutation, untouched branches keep identity)");
const before = store.getState();
const frozen = JSON.parse(JSON.stringify(before));
const after = store.dispatch({ type: "metric.changed", metric: "rvol20" });
ok(eq(frozen, before) && eq(JSON.parse(JSON.stringify(before)), frozen),
  "dispatching leaves the previously returned state object untouched");
ok(after.state.records === before.records,
  "a presentation change keeps the untouched records branch by reference (structural sharing, no deep clone-mutation)");
const direct = Store.reduce(before, { type: "lens.changed", lens: "pixel" });
ok(eq(before, frozen) && direct.state.presentation.lens === "pixel" && before.presentation.lens === "flat",
  "the exported reducer is pure: input unchanged, output carries the change");

/* ------------------------------------------------------------------ 4. selection survives */
section("4. SELECTION SURVIVES LENS/FILTER/HIDDEN SELECTION (SPEC 3/4.2)");
const s = Store.createStore();
s.dispatch({ type: "selection.changed", symbol: "SANSERA" });
const afterFilter = s.dispatch({ type: "filter.changed", query: "san", hiddenIds: ["SANSERA"] });
ok(afterFilter.state.presentation.selectedSymbol === "SANSERA",
  "a display filter that hides the selection does NOT clear it (" + afterFilter.state.presentation.selectedSymbol + ")");
ok(afterFilter.intent.kind === "display.only",
  "the display-filter intent is display-only (" + afterFilter.intent.kind + ")");
const afterLens = s.dispatch({ type: "lens.changed", lens: "iso" });
ok(afterLens.state.presentation.selectedSymbol === "SANSERA",
  "a lens change does NOT clear the selection (" + afterLens.state.presentation.selectedSymbol + ")");
const afterHidden = s.dispatch({ type: "selection.hidden", by: "lens", symbol: "SANSERA", reason: "hidden by lens" });
ok(afterHidden.state.presentation.selectedSymbol === "SANSERA" && afterHidden.intent.selectedPreserved === true,
  "selection.hidden discloses the hidden selection and preserves it (intent.selectedPreserved=" + afterHidden.intent.selectedPreserved + ")");
const chip = Store.hiddenSelectionDisclosure(s.getState(), ["MENONBE"], "lens");
ok(chip && chip.hidden === true && chip.symbol === "SANSERA" &&
  chip.by === "lens" && typeof chip.reason === "string" && eq(chip.actions, ["show selected", "clear selection"]),
  "the disclosure selector returns the 'Selected: SYMBOL - hidden by [lens/filter]' model without clearing state (" +
  JSON.stringify(chip) + ")");
const chipVisible = Store.hiddenSelectionDisclosure(s.getState(), ["SANSERA"], "lens");
ok(chipVisible === null, "no disclosure chip when the selected symbol is visible");
const cleared = s.dispatch({ type: "selection.cleared" });
ok(cleared.state.presentation.selectedSymbol === null && cleared.intent.kind === "selection.cleared",
  "only the explicit selection.cleared event clears the selection");

/* ------------------------------------------------------------------ 5. display filter != denominator */
section("5. DISPLAY FILTER CHANGES NO ANALYTIC DENOMINATOR (SPEC 2 ranking/filtering)");
const f = Store.createStore();
const pop0 = PayloadAdapter.sourceCohortPopulation(snapshot, f.getState().presentation.cohortMode);
ok(pop0.mode === "source-default" && pop0.total === 32 && pop0.coverage === null && pop0.eligible === null,
  "the source-default population is read from the payload declaration (total=" + pop0.total +
  ", coverage=" + pop0.coverage + ", eligible=" + pop0.eligible + " - never zero-filled or computed)");
ok(typeof pop0.basis === "string" && pop0.basis.indexOf("top-4 by rs63_pp") !== -1,
  "the cohort basis is the payload-declared universe basis (" + pop0.basis + ")");
const hides = f.dispatch({ type: "filter.changed", query: "", hiddenIds: ["MENONBE", "SSWL", "VELJAN", "SANSERA",
  "SHARDUL", "SHAREINDIA", "ALMONDZ", "GCSL", "UNIVASTU", "WELENT", "SETUINFRA", "IL&FSENGG", "TBZ", "BLUESTONE",
  "DPABHUSHAN", "UNIVPHOTO", "VIJIFIN", "TFCILTD", "PAISALO", "TAMBOLIIN", "CALSOFT", "SUBEXLTD", "3IINFOLTD",
  "63MOONS", "KABRAEXTRU", "SETL", "MACPOWER", "CYIENTDLM", "INDSWFTLAB", "MOREPENLAB"] });
const pop1 = PayloadAdapter.sourceCohortPopulation(snapshot, hides.state.presentation.cohortMode);
ok(eq(pop0, pop1),
  "hiding 30 of 32 constituents leaves the analytic population byte-identical (denominator " + pop1.total + ")");
ok(hides.intent.analyticPopulationChanged === false,
  "the filter intent states analyticPopulationChanged=false (" + hides.intent.analyticPopulationChanged + ")");
const pop2 = PayloadAdapter.sourceCohortPopulation(snapshot, f.dispatch({ type: "lens.changed", lens: "pixel" }).state.presentation.cohortMode);
ok(eq(pop0, pop2), "a lens change leaves the analytic population byte-identical");
const cohort = f.dispatch({ type: "cohort.changed", mode: "display-visible" });
ok(cohort.intent.kind === "cohort.unchanged" && f.getState().presentation.cohortMode === "source-default",
  "an undeclared cohort mode is refused with a reason instead of fabricating a population (" + cohort.intent.reason + ")");
const cohortOk = f.dispatch({ type: "cohort.changed", mode: "source-default" });
ok(cohortOk.state.presentation.cohortMode === "source-default" &&
  eq(PayloadAdapter.sourceCohortPopulation(snapshot, cohortOk.state.presentation.cohortMode), pop0),
  "the labelled source-default mode re-reads the same declared population (no recompute)");

/* ------------------------------------------------------------------ 6. migration */
section("6. SAVED-RECORD MIGRATION (schema v3 -> v4, field-exact, idempotent, fail-closed)");
ok(SavedRecord.SOURCE_VERSION === 3 && SavedRecord.TARGET_VERSION === 4,
  "declared migration pair is source v3 -> target v4 (" + SavedRecord.SOURCE_VERSION + " -> " + SavedRecord.TARGET_VERSION + ")");
[["saved_state_v1.json", 1], ["saved_state_v2.json", 2], ["saved_state_v3.json", 3],
 ["saved_state_v3_captured.json", 3]].forEach((pair) => {
  const doc = fixture(pair[0]);
  const beforeDoc = JSON.parse(JSON.stringify(doc));
  const res = SavedRecord.migrate(doc);
  ok(res.ok === true, "fixture " + pair[0] + " is accepted (" + (res.ok ? "ok" : res.reason) + ")");
  if (!res.ok) return;
  ok(res.record.migration_source_version === pair[1] && res.record.migration_target_version === 4,
    pair[0] + " emits migration_source_version=" + res.record.migration_source_version +
    " / migration_target_version=" + res.record.migration_target_version);
  const missing = noLoss(Object.assign(beforeDocForLoss(beforeDoc), {}), res.record);
  ok(missing.length === 0,
    pair[0] + ": every legacy field survives with its exact value (" + (missing.slice(0, 5).join(",") || "all present") + ")");
  ok(eq(beforeDoc.decisions, res.record.decisions.map((d) => {
    const copy = JSON.parse(JSON.stringify(d));
    delete copy.v2_record;
    return copy;
  })) === true || noLoss(beforeDoc.decisions, res.record.decisions).length === 0,
    pair[0] + ": no decision field is rewritten by the migration");
  ok(eq(JSON.parse(JSON.stringify(doc)), beforeDoc),
    pair[0] + ": the input document is not mutated by the migration");
  const second = SavedRecord.migrate(res.record);
  ok(second.ok === true && eq(second.record, res.record) && second.migration.idempotent === true,
    pair[0] + ": migrating the migrated record is an idempotent no-op (steps: " +
    JSON.stringify(second.migration.steps) + ")");
});
const v3 = fixture("saved_state_v3.json");
const m1 = SavedRecord.migrate(v3);
const m2 = SavedRecord.migrate(v3);
ok(eq(m1.record, m2.record), "two migrations of the same v3 document are byte-identical (deterministic, no clock)");
ok(eq(v3.decisions.map((d) => d.reason), m1.record.decisions.map((d) => d.reason)) &&
  eq(v3.plans.SANSERA, m1.record.plans.SANSERA),
  "the v3 decision reasons and the SANSERA hypothetical plan survive byte-exact (stop/trigger/status)");
ok(m1.record.plans.SANSERA.trigger === 4300 && m1.record.plans.SANSERA.stop === 3733.7 &&
  m1.record.plans.SANSERA.status === "PLANNED" && m1.record.plans.SANSERA.planType === "CONDITIONAL",
  "plan numbers are not rounded, rescaled or defaulted (" + JSON.stringify(m1.record.plans.SANSERA.trigger) + ")");

const future = fixture("saved_state_future_v99.json");
const futureBefore = JSON.stringify(future);
const rejected = SavedRecord.migrate(future);
ok(rejected.ok === false && /unknown schema_version/.test(rejected.reason),
  "a future schema version (99) is refused: " + rejected.reason);
ok(JSON.stringify(future) === futureBefore, "the refused document is not mutated");
const noId = JSON.parse(JSON.stringify(v3));
delete noId.schema_id;
const noIdRes = SavedRecord.migrate(noId);
ok(noIdRes.ok === false && /schema_id/.test(noIdRes.reason), "a document with no schema_id is refused: " + noIdRes.reason);
const adapterSrc = fs.readFileSync(path.join(V2, "adapters", "saved_record_adapter.js"), "utf8");
ok(!/localStorage|sessionStorage|indexedDB|XMLHttpRequest|\bfetch\s*\(|require\(\s*["']fs["']\s*\)/.test(adapterSrc),
  "no persistence and no network is wired into the saved-record adapter (no localStorage/session/fs/fetch)");
ok(typeof SavedRecord.routeLabel === "function" && SavedRecord.routeLabel("stack") === "desk" &&
  SavedRecord.routeLabel("quadrant") === "research" && SavedRecord.routeLabel("dispatch") === "journal" &&
  SavedRecord.routeLabel("nowhere") === null,
  "legacy route labels map to SPEC 3 workspaces and an unknown label maps to null (never guessed)");

/* ------------------------------------------------------------------ 7. decisions */
section("7. COMMANDS: APPEND-ONLY, REASON/PLAN REQUIREMENTS, NO REWARD");
const d = Store.createStore();
const watch = d.dispatch({ type: "decision.recorded", command: "WATCH", symbol: "BAFNAPH" });
ok(watch.state.records.decisions.length === 1 && watch.intent.kind === "decision.recorded" &&
  watch.intent.appendOnly === true && watch.intent.reward === null,
  "WATCH appends one record with no reward attached");
const skipNoReason = d.dispatch({ type: "decision.recorded", command: "SKIP", symbol: "GCSL" });
ok(skipNoReason.intent.kind === "decision.rejected" && d.getState().records.decisions.length === 1,
  "SKIP without a reason is rejected (" + skipNoReason.intent.reason + ")");
const skip = d.dispatch({ type: "decision.recorded", command: "SKIP", symbol: "GCSL", reason: "wide stop" });
ok(skip.state.records.decisions.length === 2 && skip.state.records.decisions[1].reason === "wide stop",
  "SKIP with a reason appends the record");
const actNoPlan = d.dispatch({ type: "decision.recorded", command: "ACT", symbol: "SANSERA" });
ok(actNoPlan.intent.kind === "decision.rejected", "ACT without DIRECT/CONDITIONAL is rejected (" + actNoPlan.intent.reason + ")");
const act = d.dispatch({ type: "decision.recorded", command: "ACT", symbol: "SANSERA", planType: "CONDITIONAL" });
ok(act.state.records.decisions.length === 3 && act.state.records.decisions[0].symbol === "BAFNAPH" &&
  act.state.records.decisions[0].command === "WATCH",
  "ACT appends without rewriting the earlier decisions (append-only order preserved)");
const plan = d.dispatch({ type: "plan.locked", symbol: "SANSERA", planType: "CONDITIONAL", trigger: 4300, invalidation: 3733.7 });
ok(plan.intent.kind === "plan.locked" && plan.intent.hypothetical === true && plan.intent.orderPlacement === false &&
  plan.state.records.plans.SANSERA.fill === null && plan.state.records.plans.SANSERA.trigger === 4300,
  "plan.locked records a hypothetical plan with no fill/order claim (fill=" + plan.state.records.plans.SANSERA.fill + ")");
const practiceBefore = JSON.parse(JSON.stringify(d.getState().records.decisions));
const reveal = d.dispatch({ type: "practice.revealed", bundleId: "b1", decisionId: "not-a-record" });
ok(reveal.intent.kind === "practice.reveal.rejected",
  "a reveal without a recorded pre-reveal decision is refused (" + reveal.intent.reason + ")");
const revealOk = d.dispatch({ type: "practice.revealed", bundleId: "b1", decisionId: d.getState().records.decisions[0].uid });
ok(revealOk.intent.kind === "practice.reveal" && revealOk.intent.mutatedDecision === false &&
  eq(practiceBefore, revealOk.state.records.decisions),
  "reveal never edits the pre-reveal decision (decision set byte-identical)");
const stateText = JSON.stringify(d.getState());
ok(!/"(?:pnl|p&l|score|streak|reward|speed|xpreward)"\s*:/i.test(stateText),
  "no P&L/score/streak/reward field exists anywhere in the store state");
const journalBefore = JSON.parse(JSON.stringify(d.getState().records));
d.dispatch({ type: "journal.reviewed", entryId: "d1" });
ok(eq(journalBefore, d.getState().records), "journal.review never mutates the recorded decisions, plans or journal");

/* re-run the full required-event sweep on a busy store to catch order-dependent mutation */
const busy = Store.createStore();
REQUIRED_EVENTS.forEach((t) => busy.dispatch({ type: t, symbol: "SANSERA", themeId: "auto-components",
  lens: "flat", metric: "rs63_pp", mode: "source-default", command: "WATCH", planType: "DIRECT",
  bundleId: "b1", decisionId: "d1", termId: "x", entryId: "j1", by: "filter", reason: "r" }));
ok(busy.dispatched >= REQUIRED_EVENTS.length, "the store reports the event count it applied (" + busy.dispatched + ")");

section("SUMMARY");
console.log("test_desk_presentation_state: " + pass + " PASSED, " + fail + " FAILED");
if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
process.exit(fail ? 1 : 0);
