"use strict";
/**
 * test_analytics_reducers.cjs - Desk v2 declared descriptive analytics (build-graph node
 * ANALYTICS_REDUCERS; SPEC section 5 "Declared descriptive analytics" table + "Hot/Emerging research
 * detectors", section 6 metric/provenance schema, section 2 evidence/ranking contracts).
 *
 * Must FAIL when:
 *   1. modules/analytics_reducers.js does not export the eight declared reducers, or any reducer
 *      leaves the declared view-model shape ({metricKey,value,unit,formula,window,version,source,
 *      cohortBasis,eligible,total,coverage,availability,reason});
 *   2. an absent input is zero-filled, imputed, substituted from another session, or returns a
 *      number instead of null + an exact reason; coverage is 0 when its denominator is unknown;
 *   3. eligible/total are counted from anything other than declared records;
 *   4. the PROPOSED/UNCALIBRATED detector config ships a coverage floor or a categorical label, or
 *      evaluation does not return components + near misses + a plain why sentence + a state;
 *   5. the reducers are not deterministic / mutate their inputs / read a clock or randomness;
 *   6. the REAL frozen stores do not reduce to the independently recomputed median/delta over one
 *      real group in the built bundle, or the bundle raises page errors.
 *
 *   node design/desk_v2/tests/test_analytics_reducers.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium (no jsdom); the bundle is built by tools/build_desk_v2.cjs if absent.
 */
const path = require("path");
const fs = require("fs");
const cp = require("child_process");
const vm = require("vm");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const MODEL = path.join(V2, "modules", "analytics_reducers.js");
const SRC_HTML = path.join(V2, "desk_v2.src.html");
const BUNDLE = path.join(V2, "desk_v2.html");
const BUILD_TOOL = path.join(SATMAPS, "tools", "build_desk_v2.cjs");
const PROTOTYPE = path.join(SATMAPS, "design", "prototype");

/* the eight declared reducers, in SPEC table order */
const REDUCER_KEYS = ["median_rs63_pp", "delta5_median_rs63_pp", "breadth_above20", "delta5_breadth",
  "median_rvol20", "rmv_distribution", "event_count", "observed_value_concentration"];
const VM_KEYS = ["metricKey", "value", "unit", "formula", "window", "version", "source", "cohortBasis",
  "eligible", "total", "coverage", "availability", "reason"];
const AVAILABILITY_STATES = ["available", "missing", "empty", "build-degraded", "unavailable-policy"];
const DETECTOR_STATES = ["INSUFFICIENT_DATA", "MIXED", "COMPONENTS_ONLY"];
const NO_RANKING_TOKENS = ["rank", "ranked", "ranking", "roster", "size", "order", "weight", "score"];

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function read(p) { try { return fs.readFileSync(p, "utf8"); } catch (e) { return null; } }
function clone(o) { return JSON.parse(JSON.stringify(o)); }
function deepFreeze(o) {
  if (o && typeof o === "object" && !Object.isFrozen(o)) {
    Object.freeze(o);
    Object.keys(o).forEach((k) => deepFreeze(o[k]));
  }
  return o;
}

/* ------------------------------------------------------------------ fixtures (synthetic, declared) */
const S = ["s1", "s2", "s3", "s4", "s5", "s6"];   /* six declared sessions; as-of = s6, t-5 = s1 */
const ASOF = "s6";
function unit(symbol, rs63, rvol, above20, priorRs63, priorAbove20, obsValue) {
  const cur = { session: ASOF, rs63_pp: rs63, rvol20: rvol, above20: above20 };
  const prior = { session: S[0], rs63_pp: priorRs63 === undefined ? null : priorRs63,
    rvol20: rvol, above20: priorAbove20 === undefined ? null : priorAbove20 };
  const u = { symbol: symbol, rs63_pp: rs63, rvol20: rvol, above20: above20, replay: [prior, cur] };
  if (obsValue !== undefined) u.observed_value = obsValue;
  return u;
}
function fixture() {
  return {
    units: [unit("AAA", 10, 2, true, 4, false, 100), unit("BBB", 20, 0.5, true, 18, false, 50),
      unit("CCC", 30, 1.2, false, 25, true, 30), unit("DDD", 40, 1, true, 44, true, 20)],
    group: { id: "g1", name: "Group One", members: ["AAA", "BBB", "CCC", "DDD"], member_count: 4,
      median_rs63_pctile: 80 },
    sessions: S.slice(),
    asOf: ASOF,
    history: { asof: ASOF, dates: ["h1", "h2", ASOF],
      symbols: { AAA: { rmv: [11, 12, 13] }, BBB: { rmv: [40, 41, 42] }, CCC: { rmv: [21, 22, 23] },
        DDD: { rmv: [30, 31, 32] } } },
    events: { asof: ASOF, records: [
      { id: "E1-1", date: "s4", symbols: ["AAA"] },
      { id: "E1-2", date: "s5", symbols: ["CCC"] },
      { id: "E1-1", date: "s4", symbols: ["AAA"] },
      { id: "E1-3", date: "s9", symbols: ["BBB"] },
      { id: "E1-4", date: "s2", symbols: ["ZZZ"] }] },
    crossGroupPercentile: 80,
    cohortBasis: "source-default (declared cohort, frozen at the as-of session)",
    version: "1.0.0",
    source: "rts_data.js (schema 1.0.0)"
  };
}
function vmsOf(model, input) {
  const out = {};
  REDUCER_KEYS.forEach((k) => { out[k] = model.REDUCERS[k](input); });
  return out;
}
function shapeOk(vm) {
  return !!vm && VM_KEYS.every((k) => Object.prototype.hasOwnProperty.call(vm, k));
}

/* ------------------------------------------------------------------ independent raw-store reader */
/* the test reads the frozen stores ITSELF (vm sandbox, data only) so the spot check never borrows
   the module's arithmetic: median/delta are recomputed here from the raw records */
function loadStore(globalName, files) {
  const sandbox = {};
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  files.forEach((f) => vm.runInContext(fs.readFileSync(path.join(PROTOTYPE, f), "utf8"), sandbox, { filename: f }));
  return sandbox[globalName];
}
function upperMedian(values) {
  const v = values.slice().sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return v.length ? v[Math.floor(v.length / 2)] : null;
}

async function main() {
  console.log("=== ANALYTICS_REDUCERS: eight declared descriptive reducers, PROPOSED detectors, real-store spot check ===");

  /* ---------------------------------------------------------------- 1. module + view-model contract */
  section("1. THE MODULE AND THE EIGHT DECLARED REDUCERS");
  let model = null, requireError = null;
  try { model = require(MODEL); } catch (e) { model = null; requireError = (e && e.message) || String(e); }
  ok(model !== null, "modules/analytics_reducers.js exists and loads as a node module" +
    (model === null ? " (require failed: " + requireError + ")" : ""));
  if (!model) {
    ok(false, "the eight declared reducers are exported (module absent, so nothing is verified)");
    console.log("  [note] RED-first run: the module does not exist yet; the suite below stays red until it does");
    return finish();
  }
  ok(typeof model.VERSION === "string" && /analytics/i.test(String(model.VERSION)),
    "the module declares its own version (" + String(model.VERSION) + ")");
  ok(Array.isArray(model.REDUCER_KEYS) && REDUCER_KEYS.every((k) => model.REDUCER_KEYS.indexOf(k) !== -1) &&
    model.REDUCER_KEYS.length === REDUCER_KEYS.length,
    "the module declares exactly the eight SPEC reducer keys (" + (model.REDUCER_KEYS || []).join(", ") + ")");
  const missing = REDUCER_KEYS.filter((k) => !model.REDUCERS || typeof model.REDUCERS[k] !== "function");
  ok(missing.length === 0, "all eight reducers are exported as functions (" + (missing.join(",") || "complete") + ")");
  ok(typeof model.groupMetrics === "function", "a group reader returns the eight view models for one group at a time");
  const fx = fixture();
  const fvms = vmsOf(model, fx);
  const badShape = REDUCER_KEYS.filter((k) => !shapeOk(fvms[k]));
  ok(badShape.length === 0, "every reducer returns the declared view-model shape (" + (badShape.join(",") || "all 8 complete") + ")");
  ok(REDUCER_KEYS.every((k) => fvms[k].metricKey === k), "each view model names its own metric key");
  ok(REDUCER_KEYS.every((k) => typeof fvms[k].unit === "string" && fvms[k].unit.length > 0),
    "every reducer declares a unit (" + REDUCER_KEYS.map((k) => fvms[k].unit).join(" | ") + ")");
  ok(REDUCER_KEYS.every((k) => typeof fvms[k].formula === "string" && fvms[k].formula.length > 20 &&
    typeof fvms[k].window === "string" && fvms[k].window.length > 3),
    "every reducer states its formula and window in the returned object");
  ok(REDUCER_KEYS.every((k) => typeof fvms[k].source === "string" && fvms[k].source.indexOf("rts_") !== -1),
    "every reducer states the store path it read as its source");
  ok(REDUCER_KEYS.every((k) => AVAILABILITY_STATES.indexOf(fvms[k].availability) !== -1),
    "every reducer reports a declared availability state (" + REDUCER_KEYS.map((k) => fvms[k].availability).join(",") + ")");
  ok(REDUCER_KEYS.every((k) => fvms[k].cohortBasis === fx.cohortBasis),
    "every reducer carries the caller's declared cohort basis verbatim");
  const gm = model.groupMetrics(fx);
  ok(gm && gm.groupId === "g1" && gm.metrics && REDUCER_KEYS.every((k) => shapeOk(gm.metrics[k])),
    "groupMetrics returns one group's eight view models (groupId " + (gm && gm.groupId) + ")");
  ok(gm && Array.isArray(gm.order) && gm.order.join(",") === REDUCER_KEYS.join(","),
    "groupMetrics declares the SPEC order of the eight metrics");

  /* ---------------------------------------------------------------- 2. the declared values */
  section("2. THE EIGHT VALUES OVER ONE DECLARED GROUP (fixture)");
  ok(fvms.median_rs63_pp.value === 30, "median_rs63_pp = the upper median of the declared values (30, got " + fvms.median_rs63_pp.value + ")");
  ok(fvms.median_rs63_pp.eligible === 4 && fvms.median_rs63_pp.total === 4 && fvms.median_rs63_pp.coverage === 100,
    "median_rs63_pp counts eligible/total from declared records (" + fvms.median_rs63_pp.eligible + "/" + fvms.median_rs63_pp.total +
    " -> " + fvms.median_rs63_pp.coverage + "%)");
  ok(fvms.delta5_median_rs63_pp.value === 5,
    "delta5_median_rs63_pp = median of the matched (as-of - t-5) changes (5, got " + fvms.delta5_median_rs63_pp.value + ")");
  ok(fvms.delta5_median_rs63_pp.currentMedian === 30 && fvms.delta5_median_rs63_pp.priorMedian === 25,
    "the change view model also states the matched current and prior medians (" + fvms.delta5_median_rs63_pp.currentMedian +
    " / " + fvms.delta5_median_rs63_pp.priorMedian + ")");
  ok(fvms.breadth_above20.value === 75 && fvms.breadth_above20.eligible === 4,
    "breadth_above20 = declared true / members with a declared state (75%, got " + fvms.breadth_above20.value + ")");
  ok(fvms.delta5_breadth.value === 25,
    "delta5_breadth = matched current breadth minus matched t-5 breadth (25 pp, got " + fvms.delta5_breadth.value + ")");
  ok(fvms.median_rvol20.value === 1.2, "median_rvol20 = median of the declared ratios (1.2, got " + fvms.median_rvol20.value + ")");
  ok(Array.isArray(fvms.rmv_distribution.value) && fvms.rmv_distribution.value.join(",") === "13,23,32,42",
    "rmv_distribution is the sorted list of declared raw RMV readings (" + JSON.stringify(fvms.rmv_distribution.value) + ")");
  ok(fvms.event_count.value === 2,
    "event_count = distinct declared event ids dated <= as-of with a member link (2, got " + fvms.event_count.value +
    ": a duplicate id counts once, a future date and a non-member link are excluded)");
  ok(fvms.observed_value_concentration.value === 0.5,
    "observed_value_concentration = max / sum over valid observed values (0.5, got " + fvms.observed_value_concentration.value + ")");

  /* ---------------------------------------------------------------- 3. absent input -> null + reason */
  section("3. ABSENT INPUT -> NULL + AN EXACT REASON (never a zero fill, never an imputation)");
  const noInput = vmsOf(model, undefined);
  ok(REDUCER_KEYS.every((k) => shapeOk(noInput[k]) && noInput[k].value === null),
    "a call with no store input returns null values (never 0) for all eight reducers");
  ok(REDUCER_KEYS.every((k) => typeof noInput[k].reason === "string" && noInput[k].reason.length > 20 &&
    noInput[k].reason === model.REASONS.NO_INPUT),
    "each of the eight names the absent input in its reason (" + noInput.median_rs63_pp.reason + ")");
  ok(REDUCER_KEYS.every((k) => noInput[k].availability === "unavailable-policy" || noInput[k].availability === "empty"),
    "an absent store is unavailable-policy/empty, never available (" + REDUCER_KEYS.map((k) => noInput[k].availability).join(",") + ")");

  const noUnits = clone(fx); delete noUnits.units;
  const nuVms = vmsOf(model, noUnits);
  ok(nuVms.median_rs63_pp.value === null && nuVms.median_rs63_pp.availability === "unavailable-policy" &&
    nuVms.median_rs63_pp.reason === model.REASONS.NO_UNITS,
    "a missing per-name store returns null + the declared no-store reason (" + nuVms.median_rs63_pp.reason + ")");

  const emptyUnits = clone(fx); emptyUnits.units = [];
  const euVms = vmsOf(model, emptyUnits);
  ok(euVms.median_rs63_pp.value === null && euVms.median_rs63_pp.eligible === 0 && euVms.median_rs63_pp.total === 4 &&
    euVms.median_rs63_pp.coverage === 0,
    "a counted 0 of a DECLARED denominator is a real 0 (0 of 4 -> coverage 0) with a null value and a reason");
  ok(euVms.median_rs63_pp.reason === model.REASONS.NO_MEMBER_RECORDS && /records/.test(euVms.median_rs63_pp.reason),
    "an absent per-name record set names exactly that side (" + euVms.median_rs63_pp.reason + ")");

  const noDenom = clone(fx);
  noDenom.group = { id: "g1", name: "Group One", members: [] };
  const ndVms = vmsOf(model, noDenom);
  ok(ndVms.median_rs63_pp.value === null && ndVms.median_rs63_pp.total === 0 && ndVms.median_rs63_pp.coverage === null &&
    ndVms.median_rs63_pp.reason === model.REASONS.EMPTY_COHORT,
    "an empty declared membership keeps coverage NULL (never 0) and total 0, with the empty-cohort reason (" +
    ndVms.median_rs63_pp.reason + ")");
  const noGroup = clone(fx); delete noGroup.group;
  const ngVms = vmsOf(model, noGroup);
  ok(ngVms.median_rs63_pp.value === null && ngVms.median_rs63_pp.total === null && ngVms.median_rs63_pp.coverage === null &&
    ngVms.median_rs63_pp.reason === model.REASONS.NO_GROUP,
    "with no group declared, nothing is counted and coverage stays null (" + ngVms.median_rs63_pp.reason + ")");
  ok(ngVms.median_rs63_pp.eligible === null,
    "an undeclared membership yields an unknown numerator, not a zero-filled 0");

  const oneValid = clone(fx);
  oneValid.units = oneValid.units.map((u) => (u.symbol === "AAA" ? u : Object.assign({}, u, { rs63_pp: null })));
  const ovVms = vmsOf(model, oneValid);
  ok(ovVms.median_rs63_pp.value === 10 && ovVms.median_rs63_pp.eligible === 1 && ovVms.median_rs63_pp.coverage === 25,
    "a single valid reading still yields that median, with eligible/total/coverage stating the coverage (1 of 4)");
  ok(ovVms.median_rs63_pp.availability === "available" && ovVms.median_rs63_pp.reason === null,
    "a computed value with declared provenance/version is available with no reason");

  const noVersion = clone(fx); noVersion.version = null;
  const nvVms = vmsOf(model, noVersion);
  ok(nvVms.median_rs63_pp.value === 30 && nvVms.median_rs63_pp.availability === "build-degraded" &&
    typeof nvVms.median_rs63_pp.reason === "string" && nvVms.median_rs63_pp.reason.indexOf("version") !== -1,
    "a value whose declared version is absent is build-degraded, never silently available (" + nvVms.median_rs63_pp.reason + ")");
  const noBasis = clone(fx); noBasis.cohortBasis = null;
  ok(vmsOf(model, noBasis).median_rs63_pp.availability === "build-degraded",
    "a value whose declared cohort basis is absent is build-degraded too");

  /* ---------------------------------------------------------------- 4. degenerate + conflicting input */
  section("4. SINGLE VALUE, NULL DENOMINATOR, CONFLICTING / INVALID RECORDS");
  const single = clone(fx);
  single.group = { id: "g1", name: "Group One", members: ["AAA"], member_count: 1, median_rs63_pctile: 80 };
  single.units = [single.units[0]];
  const sVms = vmsOf(model, single);
  ok(sVms.median_rs63_pp.value === 10 && sVms.rmv_distribution.value.length === 1 &&
    sVms.rmv_distribution.quantiles.min === 13 && sVms.rmv_distribution.quantiles.max === 13,
    "a single value (min===max) is reported as that value - no normalisation, no invented range");
  ok(sVms.breadth_above20.value === 100 && sVms.median_rvol20.value === 2,
    "degenerate single-member breadth/ratio are computed from the one declared record");
  ok(sVms.observed_value_concentration.value === 1,
    "a one-name cohort concentrates 100% of its own observed value (1, got " + sVms.observed_value_concentration.value + ")");

  const zeroSum = clone(fx);
  zeroSum.units = zeroSum.units.map((u) => Object.assign({}, u, { observed_value: 0 }));
  const zsVms = vmsOf(model, zeroSum);
  ok(zsVms.observed_value_concentration.value === null &&
    zsVms.observed_value_concentration.reason === model.REASONS.DENOMINATOR_NOT_POSITIVE &&
    zsVms.observed_value_concentration.eligible === 4,
    "a zero denominator returns null + the declared reason (never 0, never a division) (" +
    zsVms.observed_value_concentration.reason + ")");
  const noObs = clone(fx);
  noObs.units = noObs.units.map((u) => { const c = Object.assign({}, u); delete c.observed_value; return c; });
  const noObsVms = vmsOf(model, noObs);
  ok(noObsVms.observed_value_concentration.value === null &&
    noObsVms.observed_value_concentration.reason === model.REASONS.NO_OBSERVED_VALUE &&
    noObsVms.observed_value_concentration.eligible === 0 && noObsVms.observed_value_concentration.total === 4,
    "an undeclared observed-value field is named exactly and no proxy (average traded value) is substituted (" +
    noObsVms.observed_value_concentration.reason + ")");

  const stringy = clone(fx);
  stringy.units = stringy.units.map((u) => (u.symbol === "BBB" ? Object.assign({}, u, { rs63_pp: "20" }) : u));
  const stVms = vmsOf(model, stringy);
  ok(stVms.median_rs63_pp.value === 30 && stVms.median_rs63_pp.eligible === 3,
    "a non-numeric declared reading is not coerced into the median (eligible 3, median 30)");

  const dupes = clone(fx);
  dupes.units = dupes.units.concat([Object.assign({}, dupes.units[0], { rs63_pp: 999 })]);
  const dupVms = vmsOf(model, dupes);
  ok(dupVms.median_rs63_pp.value === 30 && dupVms.median_rs63_pp.eligible === 4 &&
    Array.isArray(dupVms.median_rs63_pp.duplicates) && dupVms.median_rs63_pp.duplicates.length === 1,
    "a duplicate record for the same declared member is resolved first-declared-wins and disclosed as a duplicate " +
    "(" + JSON.stringify(dupVms.median_rs63_pp.duplicates) + ")");

  const strayMember = clone(fx);
  strayMember.units = strayMember.units.concat([unit("ZZZ", 500, 3, true, 1, false, 5)]);
  const strayVms = vmsOf(model, strayMember);
  ok(strayVms.median_rs63_pp.value === 30 && strayVms.median_rs63_pp.total === 4,
    "a record outside the declared membership never enters the group's denominator (median 30, total 4)");

  /* ---------------------------------------------------------------- 5. matched sets, sessions, MA state */
  section("5. MATCHED SETS, DECLARED SESSIONS AND MISSING MA STATE");
  const noMatch = clone(fx);
  noMatch.units = noMatch.units.map((u) => Object.assign({}, u, { replay: [u.replay[1]] }));
  const nmVms = vmsOf(model, noMatch);
  ok(nmVms.delta5_median_rs63_pp.value === null && nmVms.delta5_median_rs63_pp.reason === model.REASONS.NO_MATCHED_MEMBERS &&
    nmVms.delta5_median_rs63_pp.eligible === 0,
    "with no member carrying both readings the change is null + an exact reason (never 0) (" +
    nmVms.delta5_median_rs63_pp.reason + ")");
  const shortSessions = clone(fx); shortSessions.sessions = S.slice(3);
  ok(vmsOf(model, shortSessions).delta5_median_rs63_pp.value === null &&
    vmsOf(model, shortSessions).delta5_median_rs63_pp.reason === model.REASONS.PRIOR_SESSION_UNDECLARED,
    "a session list that does not reach five sessions back refuses the change (undeclared t-5)");
  const wrongAsof = clone(fx); wrongAsof.asOf = "s5";
  const waVms = vmsOf(model, wrongAsof);
  ok(waVms.median_rs63_pp.value === null && waVms.median_rs63_pp.reason === model.REASONS.ASOF_MISMATCH &&
    waVms.delta5_median_rs63_pp.value === null,
    "an as-of that is not the newest declared session refuses every reading - no session is substituted (" +
    waVms.median_rs63_pp.reason + ")");
  const noAbove = clone(fx);
  noAbove.units = noAbove.units.map((u) => Object.assign({}, u, {
    replay: u.replay.map((r) => { const c = Object.assign({}, r); delete c.above20; return c; }) }));
  const naVms = vmsOf(model, noAbove);
  ok(naVms.breadth_above20.value === 75 && naVms.delta5_breadth.value === null &&
    naVms.delta5_breadth.reason === model.REASONS.NO_MATCHED_MA_STATE,
    "current breadth survives while the matched MA state is missing: the change is null + an exact reason (" +
    naVms.delta5_breadth.reason + ")");
  const noState = clone(fx);
  noState.units = noState.units.map((u) => { const c = Object.assign({}, u); delete c.above20;
    c.replay = u.replay.map((r) => { const d = Object.assign({}, r); d.above20 = null; return d; }); return c; });
  const nsVms = vmsOf(model, noState);
  ok(nsVms.breadth_above20.value === null && nsVms.breadth_above20.reason === model.REASONS.NO_VALID_MA_STATE,
    "with no declared above-or-below state breadth is null, never 0 (" + nsVms.breadth_above20.reason + ")");
  const diffSession = clone(fx);
  diffSession.units = diffSession.units.map((u) => Object.assign({}, u, {
    replay: [{ session: "s0", rs63_pp: 3, rvol20: 1, above20: true }, u.replay[1]] }));
  const dsVms = vmsOf(model, diffSession);
  ok(dsVms.delta5_median_rs63_pp.value === null && dsVms.delta5_median_rs63_pp.eligible === 0,
    "a replay row from another session is never used as the t-5 reading (no substitution)");

  /* ---------------------------------------------------------------- 6. store absences (rmv / events / observed) */
  section("6. STORE ABSENCES: RAW RMV, EVENT IDS, OBSERVED VALUE");
  const noHistory = clone(fx); delete noHistory.history;
  ok(vmsOf(model, noHistory).rmv_distribution.value === null &&
    vmsOf(model, noHistory).rmv_distribution.reason === model.REASONS.NO_RAW_RMV,
    "with no raw-RMV store the distribution is null + an exact reason");
  const shortHistory = clone(fx);
  shortHistory.history = { asof: ASOF, dates: ["h1"], symbols: fx.history.symbols };
  ok(vmsOf(model, shortHistory).rmv_distribution.value === null,
    "a raw-RMV store that does not declare the as-of date yields null (never another date)");
  ok(!JSON.stringify(vmsOf(model, fx).rmv_distribution).match(/bin/i),
    "no bin vocabulary appears in the distribution view model (no invented bins)");
  const noEvents = clone(fx); delete noEvents.events;
  ok(vmsOf(model, noEvents).event_count.value === null && vmsOf(model, noEvents).event_count.reason === model.REASONS.EVENTS_ABSENT,
    "with no declared event records the count is null + an exact reason");
  const badEvents = clone(fx);
  badEvents.events = { asof: ASOF, records: [{ date: "s4", symbols: ["AAA"] }] };
  ok(vmsOf(model, badEvents).event_count.value === null && vmsOf(model, badEvents).event_count.reason === model.REASONS.EVENT_ID_ABSENT,
    "an event record without an id refuses the count instead of inventing one (" + vmsOf(model, badEvents).event_count.reason + ")");

  /* ---------------------------------------------------------------- 7. determinism / purity / no clock */
  section("7. DETERMINISM, PURITY, NO CLOCK OR RANDOMNESS");
  const frozen = deepFreeze(clone(fx));
  let frozenThrow = null, frozenVms = null;
  try { frozenVms = vmsOf(model, frozen); } catch (e) { frozenThrow = e; }
  ok(frozenThrow === null, "the reducers never mutate their input (a deep-frozen store is accepted)" +
    (frozenThrow ? ": " + frozenThrow.message : ""));
  const runA = JSON.stringify(vmsOf(model, fixture()));
  const runB = JSON.stringify(vmsOf(model, fixture()));
  ok(runA === runB && runA.length > 100, "two runs over the same declared records are byte-identical (" + runA.length + " chars)");
  const src = read(MODEL) || "";
  ok(!/\bDate\b|\bMath\.random\b|new Date/.test(src.replace(/\/\*[\s\S]*?\*\//g, " ").replace(/\/\/[^\n]*/g, " ")),
    "the module reads no clock and no randomness (deterministic by construction)");
  const mathTokens = (src.replace(/\/\*[\s\S]*?\*\//g, " ").replace(/\/\/[^\n]*/g, " ")
    .match(/Math\.[a-zA-Z]+/g) || []).filter((m) =>
    ["Math.round", "Math.max", "Math.min", "Math.floor", "Math.ceil", "Math.abs"].indexOf(m) === -1);
  ok(mathTokens.length === 0, "the module stays inside the declared module arithmetic allowlist (" + (mathTokens.join(",") || "clean") + ")");
  ok(["parseFloat", "parseInt", "toFixed("].every((t) => src.indexOf(t) === -1),
    "no parse helper and no fixed-precision formatting in the module");

  /* ---------------------------------------------------------------- 8. detectors (PROPOSED) */
  section("8. HOT / EMERGING v0: PROPOSED, UNCALIBRATED, NO FLOOR, NO LABEL");
  const D = model.DETECTORS || {};
  ok(D.HOT && D.EMERGING, "the module ships the two PROPOSED detector configs (HOT v0, EMERGING v0)");
  const cfgKeys = ["version", "cohortBasis", "cutoffs", "coverageFloor", "sourceVersions", "effectiveDate"];
  ok(D.HOT && cfgKeys.every((k) => Object.prototype.hasOwnProperty.call(D.HOT, k)) &&
    cfgKeys.every((k) => Object.prototype.hasOwnProperty.call(D.EMERGING, k)),
    "both configs declare version / cohort basis / cutoffs / coverage floor / source versions / effective date");
  ok(D.HOT.coverageFloor === null && D.EMERGING.coverageFloor === null,
    "no coverage floor ships in either config (coverageFloor is null)");
  ok(D.HOT.status === "PROPOSED_UNCALIBRATED" && D.EMERGING.status === "PROPOSED_UNCALIBRATED" &&
    String(D.HOT.note || "").indexOf("PROPOSED / UNCALIBRATED") !== -1,
    "both configs are labelled PROPOSED / UNCALIBRATED");
  const hotC = D.HOT.cutoffs || {};
  ok(hotC.medianRs63Pp && hotC.medianRs63Pp.op === ">" && hotC.medianRs63Pp.value === 0 &&
    hotC.crossGroupPercentile && hotC.crossGroupPercentile.op === ">=" && hotC.crossGroupPercentile.value === 75 &&
    hotC.breadthAbove20Pct && hotC.breadthAbove20Pct.op === ">" && hotC.breadthAbove20Pct.value === 50 &&
    hotC.medianRvol20 && hotC.medianRvol20.op === ">=" && hotC.medianRvol20.value === 1,
    "HOT v0 cutoffs match the SPEC exactly (median RS pp > 0, cross-group percentile >= 75, breadth > 50%, median RVOL >= 1)");
  const emC = D.EMERGING.cutoffs || {};
  ok(emC.priorMatchedMedianRs63Pp && emC.priorMatchedMedianRs63Pp.op === "<=" && emC.priorMatchedMedianRs63Pp.value === 0 &&
    emC.delta5MedianRs63Pp && emC.delta5MedianRs63Pp.op === ">" && emC.delta5MedianRs63Pp.value === 0 &&
    emC.delta5BreadthPp && emC.delta5BreadthPp.op === ">" && emC.delta5BreadthPp.value === 0 &&
    emC.medianRvol20 && emC.medianRvol20.op === ">=" && emC.medianRvol20.value === 1,
    "EMERGING v0 cutoffs match the SPEC exactly (prior matched median RS pp <= 0, delta5 median RS pp > 0, matched breadth delta > 0, median RVOL >= 1)");
  ok(/coverage floor/i.test(String(D.HOT.coverageFloorReason || "")) &&
    /withheld/i.test(String(D.HOT.labelPolicy || D.HOT.labelPolicyNote || "")),
    "the config states why no label may be emitted (coverage floor absent -> labels withheld)");
  ok(NO_RANKING_TOKENS.every((t) => !new RegExp("[\"']" + t + "[\"']\\s*:").test(JSON.stringify(D.HOT))),
    "the HOT config declares no rank/roster/size/weight/score field");

  const evHot = model.evaluateDetector(fx, "HOT");
  ok(evHot && evHot.detectorId === "HOT" && DETECTOR_STATES.indexOf(evHot.state) !== -1,
    "evaluateDetector returns one group's component evidence with a declared state (" + (evHot && evHot.state) + ")");
  ok(evHot && evHot.state === "INSUFFICIENT_DATA" && evHot.label === null,
    "with the coverage floor absent the state is INSUFFICIENT_DATA and NO categorical label is emitted");
  ok(evHot && typeof evHot.why === "string" && /coverage floor/i.test(evHot.why) && /not labelled|no label/i.test(evHot.why),
    "the plain why sentence names the missing versioned coverage floor (" + (evHot && evHot.why) + ")");
  ok(evHot && Array.isArray(evHot.components) && evHot.components.length === 4 &&
    evHot.components.every((c) => typeof c.key === "string" && typeof c.met === "boolean" && typeof c.text === "string"),
    "all four HOT components are reported with their declared outcome");
  ok(evHot && Array.isArray(evHot.nearMisses) && evHot.nearMisses.length === 0,
    "a component set that all holds produces no near miss (" + JSON.stringify(evHot && evHot.nearMisses) + ")");

  const weak = clone(fx);
  weak.units = weak.units.map((u) => Object.assign({}, u, { rs63_pp: -5, rvol20: 0.5,
    replay: [Object.assign({}, u.replay[0], { rs63_pp: -12 }), Object.assign({}, u.replay[1], { rs63_pp: -5 })] }));
  weak.crossGroupPercentile = 40;
  const evWeak = model.evaluateDetector(weak, "HOT");
  ok(evWeak && evWeak.state === "INSUFFICIENT_DATA" && evWeak.label === null,
    "a failing component set is still refused a label (floor absent)");
  ok(evWeak && evWeak.nearMisses.length === 3 &&
    evWeak.nearMisses.every((n) => typeof n.shortfall === "number" && n.shortfall > 0 && typeof n.text === "string"),
    "the near misses name which condition failed and by how much (" +
    (evWeak && evWeak.nearMisses.map((n) => n.key + " short by " + n.shortfall).join("; ")) + ")");
  const medMiss = (evWeak && evWeak.nearMisses.filter((n) => n.key === "medianRs63Pp")[0]) || null;
  ok(medMiss && medMiss.value === -5 && medMiss.cutoff === 0 && medMiss.shortfall === 5,
    "the median near miss states value, cutoff and the exact shortfall (5, got " + JSON.stringify(medMiss && medMiss.shortfall) + ")");
  const pctMiss = (evWeak && evWeak.nearMisses.filter((n) => n.key === "crossGroupPercentile")[0]) || null;
  ok(pctMiss && pctMiss.shortfall === 35, "the percentile near miss measures the exact gap (35, got " + JSON.stringify(pctMiss && pctMiss.shortfall) + ")");

  const noPct = clone(fx); delete noPct.crossGroupPercentile;
  const evNoPct = model.evaluateDetector(noPct, "HOT");
  ok(evNoPct && evNoPct.state === "INSUFFICIENT_DATA" && evNoPct.label === null &&
    evNoPct.components.filter((c) => c.key === "crossGroupPercentile")[0].met === null,
    "a missing component is reported as undecided (met null), never as failed-by-default");
  ok(evNoPct && /never ranks|is not ranked|declared input/i.test(noPct ? String(model.DETECTORS.HOT.crossGroupPercentileNote || "") : ""),
    "the config declares the cross-group percentile as a DECLARED input (this module never ranks groups to obtain it)");

  const ember = clone(fx);
  ember.units = [unit("AAA", 12, 2, true, 1, false, 100), unit("BBB", 12, 0.5, true, 2, false, 50),
    unit("CCC", 12, 1.2, false, 3, true, 30), unit("DDD", 12, 1, true, 4, true, 20)];
  const evEm = model.evaluateDetector(ember, "EMERGING");
  ok(evEm && evEm.state === "INSUFFICIENT_DATA" && evEm.label === null && evEm.components.length === 4 &&
    evEm.nearMisses.length === 1,
    "EMERGING v0 evaluates its four conditions on the same declared records (prior matched median 3 > 0, so the prior condition fails and is the only near miss)");
  const emPrior = evEm && evEm.components.filter((c) => c.key === "priorMatchedMedianRs63Pp")[0];
  ok(emPrior && emPrior.met === false && emPrior.value === 3 && emPrior.shortfall === 3,
    "the prior-level condition names its exact shortfall against the declared prior median (" +
    JSON.stringify(emPrior && { v: emPrior.value, s: emPrior.shortfall }) + ")");
  const emDelta = evEm && evEm.components.filter((c) => c.key === "delta5MedianRs63Pp")[0];
  ok(emDelta && emDelta.met === true && emDelta.value === 10,
    "the matched five-session change holds on the same records (10 pp, got " + JSON.stringify(emDelta && emDelta.value) + ")");

  const override = { coverageFloor: 80 };
  const mixedIn = clone(fx); mixedIn.crossGroupPercentile = 40;
  const evMixed = model.evaluateDetector(mixedIn, "HOT", override);
  ok(evMixed && evMixed.state === "MIXED" && evMixed.label === null,
    "with a study-supplied floor and conflicting components the state is MIXED, and the label is still withheld (" +
    (evMixed && evMixed.state) + ")");
  const evOnly = model.evaluateDetector(fx, "HOT", override);
  ok(evOnly && evOnly.state === "COMPONENTS_ONLY" && evOnly.label === null &&
    /not promoted/i.test(String(evOnly.why)),
    "components that all hold with a floor present are COMPONENTS_ONLY: raw evidence without a promoted label (" +
    (evOnly && evOnly.why) + ")");
  ok(model.evaluateDetector(fx, "NOPE") === null || (model.evaluateDetector(fx, "NOPE") || {}).state === "INSUFFICIENT_DATA",
    "an unknown detector id is refused (no invented detector)");
  const emptyEval = model.evaluateDetector(Object.assign(clone(fx), { units: [] }), "HOT");
  ok(emptyEval && emptyEval.state === "INSUFFICIENT_DATA" && emptyEval.label === null && Array.isArray(emptyEval.components),
    "an empty cohort is honest: INSUFFICIENT_DATA with components, no label");
  const hotJson = JSON.stringify(model.evaluateDetector(fx, "HOT"));
  ok(!/"rank"|"roster"|"action"|"size"/.test(hotJson),
    "detector evaluation returns components only - it never ranks, filters, rosters or sizes");
  ok(D.HOT && D.HOT.declared === false && /never/i.test(String(D.HOT.boundary || "")),
    "the config declares its boundary in plain words (never ranks/filters/rosters/sizes/acts)");

  /* ---------------------------------------------------------------- 9. REAL-STORE SPOT CHECK */
  section("9. REAL-STORE SPOT CHECK IN THE BUILT BUNDLE (independent recomputation)");
  if (!fs.existsSync(BUNDLE)) {
    try {
      cp.execFileSync(process.execPath, [BUILD_TOOL], { cwd: SATMAPS, stdio: "pipe" });
      console.log("  [note] built design/desk_v2/desk_v2.html for this test run");
    } catch (e) { ok(false, "tools/build_desk_v2.cjs builds the bundle (" + (e.message || e) + ")"); }
  }
  const srcHtml = read(SRC_HTML) || "";
  ok(/modules\/analytics_reducers\.js/.test(srcHtml), "the entry html loads modules/analytics_reducers.js");
  const order = [srcHtml.indexOf("modules/heat_model.js"), srcHtml.indexOf("modules/analytics_reducers.js")];
  ok(order[0] !== -1 && order[1] !== -1 && order[0] < order[1],
    "the reducers are loaded after the heat display model (dependency order)");
  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; } catch (e) { chromium = null; }
  ok(chromium !== null, "playwright is available for the real-store check");
  const bundle = read(BUNDLE);
  ok(bundle !== null, "the built bundle design/desk_v2/desk_v2.html exists");
  if (chromium === null || bundle === null) return finish();
  ok(bundle.indexOf("DeskV2Analytics") !== -1, "the bundle inlines the analytics reducers");

  const R = loadStore("RTS", ["rts_data.js"]);
  const H = loadStore("RTS_HISTORIES", ["rts_histories.js"]);
  const E = loadStore("RTS_EVENTS", ["rts_events.js"]);
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + BUNDLE.split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });

  const out = await page.evaluate(() => {
    const lib = window.DeskV2Analytics;
    if (!lib) return { missing: true };
    const R = window.RTS, H = window.RTS_HISTORIES, E = window.RTS_EVENTS;
    const group = R.territories.filter((t) => t.id === "industrial-manufacturing")[0];
    const input = {
      units: R.units, group: group, sessions: R.sessions, asOf: R.session,
      history: H, events: E, crossGroupPercentile: group.median_rs63_pctile,
      cohortBasis: R.universe.basis, version: R.schema_version, source: "rts_data.js (schema " + R.schema_version + ")"
    };
    const run1 = lib.groupMetrics(input);
    const run2 = lib.groupMetrics(input);
    const members = group.members.slice();
    const raw = members.map((s) => {
      const u = R.units.filter((x) => x.symbol === s)[0];
      return { symbol: s, rs63_pp: u.rs63_pp, rvol20: u.rvol20, above20: u.above20, adtv_cr: u.adtv_cr,
        replay: u.replay.map((r) => ({ session: r.session, rs63_pp: r.rs63_pp, rvol20: r.rvol20 })) };
    });
    const rmvDate = H.dates.indexOf(H.asof);
    return {
      missing: false,
      declaredMedian: group.median_rs63_pp,
      metrics: run1.metrics,
      identical: JSON.stringify(run1) === JSON.stringify(run2),
      detector: lib.evaluateDetector(input, "HOT"),
      raw: raw,
      sessions: R.sessions.slice(), asOf: R.session,
      historyAsof: H.asof,
      rmv: members.map((s) => (H.symbols[s] ? H.symbols[s].rmv[rmvDate] : null)),
      eventsRecords: Array.isArray(E.records) ? E.records.length : null,
      eventStoreKeys: Object.keys(E).length,
      legacyGlobals: typeof window.__RTS_STATE !== "undefined" || typeof window.__RTS_API !== "undefined"
    };
  });
  ok(out && out.missing === false, "the built bundle exposes window.DeskV2Analytics (loaded as a plain script)");
  if (out && !out.missing) {
    const m = out.metrics;
    /* independent recomputation from the raw records, in this test, with its own sort/index */
    const rs63 = out.raw.map((r) => r.rs63_pp).filter((v) => typeof v === "number");
    const expectMedian = upperMedian(rs63);
    const prior = out.sessions[out.sessions.length - 6];
    const pairs = out.raw.map((r) => {
      const cur = r.replay.filter((x) => x.session === out.asOf)[0];
      const old = r.replay.filter((x) => x.session === prior)[0];
      return cur && old && typeof cur.rs63_pp === "number" && typeof old.rs63_pp === "number"
        ? cur.rs63_pp - old.rs63_pp : null;
    }).filter((v) => v !== null);
    const expectDelta = upperMedian(pairs);
    const rvols = out.raw.map((r) => r.rvol20).filter((v) => typeof v === "number");
    const expectRvol = upperMedian(rvols);
    const expectRmv = out.rmv.slice().sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
    const above = out.raw.map((r) => r.above20).filter((v) => typeof v === "boolean");
    const expectBreadth = above.length ? Math.round((above.filter((v) => v === true).length / above.length) * 100) : null;

    ok(m.median_rs63_pp.value === expectMedian,
      "real store: median_rs63_pp equals this test's own recomputation over the raw records (" +
      m.median_rs63_pp.value + " === " + expectMedian + ")");
    ok(m.median_rs63_pp.value === out.declaredMedian,
      "the reduced median reproduces the pack's own declared group median (" + out.declaredMedian + ")");
    ok(m.delta5_median_rs63_pp.value === expectDelta,
      "real store: delta5_median_rs63_pp equals this test's own recomputation over the matched replay pairs at " +
      prior + " (" + m.delta5_median_rs63_pp.value + " === " + expectDelta + ")");
    ok(m.median_rs63_pp.eligible === 4 && m.median_rs63_pp.total === 4 && m.median_rs63_pp.coverage === 100 &&
      m.median_rs63_pp.availability === "available",
      "real store: eligible/total/coverage are counted from the four declared members (" +
      m.median_rs63_pp.eligible + "/" + m.median_rs63_pp.total + " -> " + m.median_rs63_pp.coverage + "%)");
    ok(m.breadth_above20.value === expectBreadth && m.breadth_above20.eligible === above.length,
      "real store: breadth_above20 matches the recomputed share (" + m.breadth_above20.value + " === " + expectBreadth + ")");
    ok(m.median_rvol20.value === expectRvol,
      "real store: median_rvol20 matches the recomputed median (" + m.median_rvol20.value + " === " + expectRvol + ")");
    ok(JSON.stringify(m.rmv_distribution.value) === JSON.stringify(expectRmv),
      "real store: rmv_distribution matches the recomputed sorted list from rts_histories (" + JSON.stringify(m.rmv_distribution.value) + ")");
    ok(m.delta5_breadth.value === null && m.delta5_breadth.availability !== "available" &&
      m.delta5_breadth.reason === model.REASONS.NO_MATCHED_MA_STATE,
      "real store: the breadth change is null + an exact reason (the replay rows declare no above20 state) (" +
      m.delta5_breadth.reason + ")");
    ok(m.event_count.value === null && m.event_count.reason === model.REASONS.EVENTS_ABSENT && out.eventsRecords === null,
      "real store: the event count is null because the event store declares no record list with stable ids (" +
      m.event_count.reason + ")");
    ok(m.observed_value_concentration.value === null &&
      m.observed_value_concentration.reason === model.REASONS.NO_OBSERVED_VALUE &&
      out.raw.every((r) => typeof r.adtv_cr === "number"),
      "real store: concentration is null + a reason naming the undeclared observed value, and the declared average " +
      "traded value is NOT substituted (" + m.observed_value_concentration.reason + ")");
    ok(REDUCER_KEYS.every((k) => shapeOk(m[k]) && m[k].version === R.schema_version &&
      m[k].cohortBasis === R.universe.basis),
      "real store: every view model carries the declared version and cohort basis of the frozen pack");
    ok(String(m.median_rs63_pp.source).indexOf("units[]") !== -1 || String(m.median_rs63_pp.source).indexOf("rts_data") !== -1,
      "real store: every view model names the store path it read (" + m.median_rs63_pp.source + ")");
    ok(out.identical === true, "real store: two evaluations over the same stores are byte-identical");
    ok(out.detector && out.detector.state === "INSUFFICIENT_DATA" && out.detector.label === null &&
      out.detector.components.length === 4,
      "real store: HOT v0 reports components with no label (coverage floor absent), state " +
      (out.detector && out.detector.state));
    ok(out.legacyGlobals === false, "the reducers do not resurrect legacy global presentation state");
  }

  /* ---------------------------------------------------------------- 10. zero page errors */
  section("10. ZERO PAGE ERRORS");
  await page.reload({ waitUntil: "load" });
  await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });
  ok(errs.length === 0, "loading the bundle with the reducers raises zero page errors (" + errs.length +
    (errs.length ? ": " + errs[0] : "") + ")");
  const legacy = await page.evaluate(() => typeof window.__RTS_STATE !== "undefined" || typeof window.__RTS_API !== "undefined" ||
    typeof window.RTS_ATLAS !== "undefined");
  ok(legacy === false, "no legacy renderer/global state is present after the reducers load");
  await ctx.close();
  await browser.close();
  return finish();
}

function finish() {
  section("SUMMARY");
  console.log("test_analytics_reducers (ANALYTICS_REDUCERS): " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
