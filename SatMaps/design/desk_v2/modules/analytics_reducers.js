"use strict";
/**
 * modules/analytics_reducers.js - Desk v2 DECLARED DESCRIPTIVE ANALYTICS (build-graph node
 * ANALYTICS_REDUCERS; SPEC section 5 "Declared descriptive analytics" table + "Hot/Emerging research
 * detectors", section 6 metric/provenance schema, section 2 evidence/ranking contracts).
 *
 * What this module is: the eight declared descriptive reducers, one pure deterministic function per
 * SPEC key, each returning the declared view model
 *   {metricKey, value|null, unit, formula, window, version, source, cohortBasis,
 *    eligible, total, coverage|null, availability, reason}
 * plus the SPEC-6 bridge fields (key, label, asOf, cohort:{eligible,total,coverage,basis}) and, for
 * the reducers that measure a change, the judged readings themselves (matchedSymbols, currentMedian,
 * priorMedian, currentPct, priorPct) so a renderer can show components without recomputing anything.
 *
 * NON-NEGOTIABLE RULES IMPLEMENTED HERE
 *   - every reducer takes the store objects it needs as ARGUMENTS (no globals, no DOM, no clock, no
 *     randomness) and never writes to them; loading the module as a plain script only registers
 *     `window.DeskV2Analytics` (the node suites `require()` the same factory);
 *   - absent input -> value null + an EXACT reason. Nothing is zero-filled, imputed, smoothed or
 *     substituted from another session, another population or a default range;
 *   - eligible / total are COUNTS OF DECLARED RECORDS only: `total` is the group's declared
 *     membership (member_count, else the declared member list length, else null), `eligible` is the
 *     number of declared members that carry the reading this reducer reads. A counted 0 against a
 *     declared denominator is a real 0 (and coverage 0); an unknown denominator is coverage NULL,
 *     never 0;
 *   - no ranking anywhere: a reducer describes ONE declared group/cohort at a time. The HOT
 *     detector's cross-group percentile is a DECLARED INPUT read from the source pack
 *     (territories[].median_rs63_pctile); this module never ranks groups to obtain it;
 *   - arithmetic is confined to this module and to the declared module allowlist (Math.round/max/
 *     min/floor/ceil/abs only; no parse helper, no fixed-precision formatting).
 *
 * THE EIGHT REDUCERS (key -> exact reducer, unit, formula, window, source of the reading)
 *   median_rs63_pp  pp      median of the declared per-name rs63_pp readings over the group's
 *                           declared members, equal member weight; an even member count takes the
 *                           UPPER of the two middle values - the convention the frozen pack's own
 *                           declared group medians use (median_rs63_pp in rts_data territories[]).
 *                           window: the declared as-of session (no smoothing). source:
 *                           rts_data:units[].rs63_pp
 *   delta5_median_rs63_pp   pp  median of (rs63_pp(as-of) - rs63_pp(t-5)) over the declared members
 *                           carrying BOTH readings (the current/five-session member intersection).
 *                           window: as-of minus the session five declared sessions earlier. source:
 *                           rts_data:units[].rs63_pp + units[].replay[] (replay rows are matched by
 *                           their own declared session label, never by position)
 *   breadth_above20 percent 100 x count(declared above20 === true) / count(members carrying a
 *                           declared above20 state). window: the as-of session (above20 is the
 *                           payload's own 20-session moving-average state). source:
 *                           rts_data:units[].above20
 *   delta5_breadth  pp      matched-member breadth at the as-of session minus matched-member breadth
 *                           at the t-5 session. window: as-of minus t-5. source:
 *                           rts_data:units[].above20 + units[].replay[].above20
 *   median_rvol20   ratio   median of the declared per-name rvol20 activity ratios, equal member
 *                           weight (an activity proxy; never buyer identity or intent). window: the
 *                           as-of session. source: rts_data:units[].rvol20
 *   rmv_distribution raw index  the declared raw RMV readings of the group's members at the as-of
 *                           date, sorted ascending, with nearest-rank quantiles (min/p25/median/
 *                           p75/max) on that same sorted list; no grouped range is invented.
 *                           window: the as-of session in the raw-RMV store. source:
 *                           rts_histories:symbols[].rmv at the declared date
 *   event_count     count   distinct declared event ids dated <= the as-of session whose declared
 *                           member (or group) link names a member of this group; a record without a
 *                           declared id refuses the whole count instead of guessing. window: all
 *                           declared events dated <= the as-of session. source:
 *                           rts_events:records[].id + .date + .symbols/.symbol/.themeId
 *   observed_value_concentration  share (0-1)  max(observed traded value) / sum(observed traded
 *                           value) over the group's members carrying a declared observed traded
 *                           value; a non-positive denominator returns null + reason and NO proxy
 *                           (a declared average traded value is a different measure and is never
 *                           substituted). window: the as-of session. source:
 *                           rts_data:units[].observed_value
 *
 * DECLARED PROPOSED DETECTORS (display-only; SPEC section 5 "Hot/Emerging research detectors", R1/R7)
 *   HOT v0 / EMERGING v0 ship as a DECLARATIVE config (DETECTORS) carrying {version, cohortBasis,
 *   cutoffs, coverageFloor, sourceVersions, effectiveDate}. They are PROPOSED / UNCALIBRATED, are not
 *   installed or promoted, and `coverageFloor` is NULL: until a coverage floor is chosen and
 *   versioned, categorical labels are WITHHELD and only raw component evidence is returned.
 *   `evaluateDetector(input, id)` returns components (each with the declared cutoff, the observed
 *   value and whether it holds), nearMisses (which condition failed and by how much), a plain `why`
 *   sentence and a state:
 *     INSUFFICIENT_DATA  the versioned coverage floor is absent (the shipped config), or a required
 *                        component is missing/unavailable, or the declared coverage floor is not met;
 *     MIXED              a floor is declared and the present components conflict with each other;
 *     COMPONENTS_ONLY    a floor is declared and the components agree, but the config is not a
 *                        promoted rule, so no label is emitted.
 *   The evaluator describes ONE group: it never ranks, filters, rosters, sizes or acts.
 *
 * UMD: loaded as a plain browser script by the v2 builder (root.DeskV2Analytics) and required
 * directly by the node suites. DOM-free.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else { root.DeskV2Analytics = api; }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var VERSION = "desk_v2.analytics-reducers.v1";
  var ATTRIBUTION_ID = "attr-satmaps-desk-v2-analytics-reducers-20260921";

  /* ---------------------------------------------------------------- availability vocabulary
     INTERFACES.md section 2 (SPEC 4.3 states applied to a metric value). This module emits:
       'available'          a value exists and the caller declared the payload version + cohort basis
       'build-degraded'     a value exists but the declared version and/or cohort basis is absent
       'missing'            no value: the records exist but carry no valid reading for this group, or
                            the as-of session the caller declares is not the newest declared session
       'empty'              no declared name to count (no group, no membership, no records)
       'unavailable-policy' the store this reducer reads is not present in the bundle at all */
  var AVAILABILITY_STATES = ["available", "missing", "empty", "build-degraded", "unavailable-policy"];

  /* EXACT reasons. Every null value carries one of these, verbatim, and never a bare zero. */
  var REASONS = {
    NO_INPUT: "no store input was supplied to this reducer: there is nothing to count and no value is substituted (never a zero fill)",
    NO_UNITS: "the payload declares no per-name store (units[]) in this bundle, so this reading is not countable",
    NO_GROUP: "the caller supplied no declared group: this reducer describes one declared group at a time and never derives membership",
    NO_MEMBERSHIP: "the group declares no membership list, so no name can be counted (never a zero-filled denominator)",
    EMPTY_COHORT: "the group declares no names, so there is nothing to read and no reading is claimed",
    NO_MEMBER_RECORDS: "the store declares no per-name records at all for this group, so no declared member can be read (a counted 0 of the declared membership, never a filled-in reading)",
    ASOF_MISMATCH: "the as-of session the caller declares is not the newest declared session, so no reading is taken from another session",
    NO_VALID_VALUES: "no declared member of this group carries a valid numeric reading for this metric at the as-of session",
    NO_VALID_MA_STATE: "no declared member of this group carries a valid above-or-below state for this metric",
    NO_VALID_RATIO: "no declared member of this group carries a valid activity ratio at the as-of session",
    NO_MATCHED_MEMBERS: "no declared member carries valid readings at both the as-of session and the session five sessions earlier, so no matched change is claimed",
    PRIOR_SESSION_UNDECLARED: "the declared session list does not reach five sessions back, so the t-5 session is undeclared and no prior reading is claimed",
    NO_MATCHED_MA_STATE: "the matched members carry no valid above-or-below state at the prior session, so no breadth change is claimed",
    NO_RAW_RMV: "the raw-RMV history store declares no reading for this group's members at the as-of date, so no distribution is claimed",
    EVENTS_ABSENT: "the event store declares no event records with a stable id, a date and a member link, so no event count is claimed",
    EVENT_ID_ABSENT: "a declared event record carries no stable id, so distinct events cannot be counted and no count is guessed",
    NO_OBSERVED_VALUE: "the payload declares no per-member observed traded value for this group; a declared average traded value is a different measure and is never substituted",
    DENOMINATOR_NOT_POSITIVE: "the declared observed traded values sum to zero or less, so the concentration ratio has no defined denominator and is not computed",
    BUILD_DEGRADED: "the value is computed but the declared payload version and/or the declared cohort basis is absent, so the reading is build-degraded (never silently available)"
  };

  /* ---------------------------------------------------------------- the declared metric registry
     One row per SPEC key: unit, formula and window are the exact declarations that also travel in
     every returned view model, and `source` is the store path the reading is taken from. */
  var METRICS = [
    { key: "median_rs63_pp", label: "Median relative strength 63D - group median",
      unit: "percentile points (pp)",
      formula: "median of the declared per-name rs63_pp readings over the group's declared members, equal member weight; an even member count takes the upper of the two middle values, the convention the frozen pack's own declared group medians use",
      window: "the declared as-of session only (a single session; nothing is smoothed or interpolated)",
      source: "rts_data:units[].rs63_pp" },
    { key: "delta5_median_rs63_pp", label: "Change in the group median over five sessions",
      unit: "percentile points (pp)",
      formula: "median of (rs63_pp at the as-of session minus rs63_pp at the session five declared sessions earlier) over the declared members carrying both readings",
      window: "the as-of session minus the t-5 session (five declared sessions back)",
      source: "rts_data:units[].rs63_pp and units[].replay[] (replay rows matched by their own declared session label)" },
    { key: "breadth_above20", label: "Share of the group above its 20-session average",
      unit: "percent (%)",
      formula: "100 times the count of declared members whose declared above20 state is true, divided by the count of declared members carrying a declared above20 state",
      window: "the declared as-of session (above20 is the payload's own 20-session moving-average state)",
      source: "rts_data:units[].above20" },
    { key: "delta5_breadth", label: "Change in the group's breadth over five sessions",
      unit: "percentage points (pp)",
      formula: "the matched members' breadth at the as-of session minus the same matched members' breadth at the t-5 session",
      window: "the as-of session minus the t-5 session (five declared sessions back)",
      source: "rts_data:units[].above20 and units[].replay[].above20" },
    { key: "median_rvol20", label: "Median relative volume 20D (activity proxy)",
      unit: "ratio (multiple of the name's own 20-session normal)",
      formula: "median of the declared per-name rvol20 activity ratios, equal member weight; an activity proxy, never buyer identity or intent",
      window: "the declared as-of session (rvol20 is the payload's own 20-session relative-volume declaration)",
      source: "rts_data:units[].rvol20" },
    { key: "rmv_distribution", label: "Raw range-tightness distribution",
      unit: "raw RMV index (as declared)",
      formula: "the declared raw RMV readings of the group's members at the as-of date, sorted ascending, with nearest-rank quantiles (min, p25, median, p75, max) taken from that same sorted list; no grouped range is invented",
      window: "the as-of session inside the raw-RMV store",
      source: "rts_histories:symbols[].rmv at the declared date" },
    { key: "event_count", label: "Declared catalysts dated on or before the as-of session",
      unit: "events (count)",
      formula: "the number of distinct declared event ids dated on or before the as-of session whose declared member (or group) link names a member of this group",
      window: "every declared event dated on or before the as-of session",
      source: "rts_events:records[].id + records[].date + records[].symbols/.symbol/.themeId" },
    { key: "observed_value_concentration", label: "Observed traded value concentration",
      unit: "share of the group's observed traded value (0 to 1)",
      formula: "the largest declared observed traded value divided by the sum of the declared observed traded values over the group's members carrying one",
      window: "the declared as-of session only",
      source: "rts_data:units[].observed_value" }
  ];
  var REDUCER_KEYS = ["median_rs63_pp", "delta5_median_rs63_pp", "breadth_above20", "delta5_breadth",
    "median_rvol20", "rmv_distribution", "event_count", "observed_value_concentration"];
  var metricDef = {};
  METRICS.forEach(function (d) { metricDef[d.key] = d; });

  /* ---------------------------------------------------------------- small pure helpers */
  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function isNum(v) { return typeof v === "number" && v === v; }
  function numOrNull(v) { return isNum(v) ? v : null; }
  function isBool(v) { return typeof v === "boolean"; }
  function textOrNull(v) { return v === null || v === undefined ? null : String(v); }
  function sortedNums(values) {
    var out = [];
    values.forEach(function (v) { if (isNum(v)) out.push(v); });
    out.sort(function (a, b) { return a < b ? -1 : (a > b ? 1 : 0); });
    return out;
  }
  /* nearest-rank position on a sorted list: floor(p * n), clamped. p=0.5 therefore reproduces the
     upper middle element for even counts (n=4 -> index 2), the convention the frozen pack's own
     declared group medians use. */
  function quantileIndex(p, n) {
    if (!(n > 0)) return null;
    var idx = Math.floor(p * n);
    if (idx < 0) idx = 0;
    if (idx > n - 1) idx = n - 1;
    return idx;
  }
  function medianOfSorted(sorted) {
    if (!sorted.length) return null;
    return sorted[quantileIndex(0.5, sorted.length)];
  }
  function medianOf(values) { return medianOfSorted(sortedNums(values)); }
  /* eligible / total, both counted from declared records. NULL whenever either side is unknown - a
     denominator the group does not declare, or an unknown numerator - and never 0 in that case. A
     counted zero against a declared denominator (0 of 4) is a real 0. */
  function coveragePercent(eligible, total) {
    if (!isNum(eligible) || !isNum(total) || total <= 0) return null;
    var pct = (eligible / total) * 100;
    if (pct < 0) pct = 0;
    if (pct > 100) pct = 100;
    return Math.round(pct);
  }

  /* ---------------------------------------------------------------- resolving the declared group
     Everything a reducer may look at is declared by the caller: the per-name store, the group (id,
     membership list, declared member count), the declared session list and as-of session, the raw
     stores it needs. Nothing is derived from a global, and a name outside the declared membership
     never enters a denominator. */
  function context(input) {
    var ctx = { input: input, state: "ok", reason: null, units: null, unitsDeclared: false,
      group: null, members: null, declaredCount: null, total: null, records: [], duplicates: [],
      asOf: null, sessions: null, mismatch: false, version: null, cohortBasis: null };
    if (!isPlain(input)) { ctx.state = "store-absent"; ctx.reason = REASONS.NO_INPUT; return ctx; }
    ctx.unitsDeclared = Array.isArray(input.units);
    ctx.units = ctx.unitsDeclared ? input.units : null;
    ctx.sessions = Array.isArray(input.sessions) ? input.sessions : null;
    ctx.version = textOrNull(input.version);
    ctx.cohortBasis = textOrNull(input.cohortBasis);
    ctx.asOf = textOrNull(input.asOf);
    if (ctx.asOf === null && ctx.sessions && ctx.sessions.length) ctx.asOf = textOrNull(ctx.sessions[ctx.sessions.length - 1]);
    if (!ctx.sessions || !ctx.sessions.length) {
      ctx.mismatch = false;
    } else {
      var newest = textOrNull(ctx.sessions[ctx.sessions.length - 1]);
      var declared = textOrNull(input.asOf);
      ctx.mismatch = declared !== null && declared !== newest;
    }
    if (!isPlain(input.group)) { ctx.state = "no-group"; ctx.reason = REASONS.NO_GROUP; return ctx; }
    ctx.group = input.group;
    ctx.declaredCount = numOrNull(input.group.member_count);
    ctx.members = Array.isArray(input.group.members) ? input.group.members.slice() : null;
    if (ctx.members === null) { ctx.state = "no-membership"; ctx.reason = REASONS.NO_MEMBERSHIP; ctx.total = ctx.declaredCount; return ctx; }
    if (!ctx.members.length) { ctx.state = "empty-cohort"; ctx.reason = REASONS.EMPTY_COHORT;
      ctx.total = ctx.declaredCount === null ? 0 : ctx.declaredCount; return ctx; }
    ctx.total = ctx.declaredCount === null ? ctx.members.length : ctx.declaredCount;
    return ctx;
  }
  /* one record per declared member, first declaration wins; extra records for the same member are
     disclosed as duplicates and never averaged or merged */
  function resolveRecords(ctx) {
    if (ctx.state !== "ok" || ctx.records.length || !ctx.members) return ctx;
    if (ctx.units === null) { ctx.state = "store-absent"; ctx.reason = REASONS.NO_UNITS; return ctx; }
    if (!ctx.units.length) { ctx.state = "no-records"; ctx.reason = REASONS.NO_MEMBER_RECORDS; return ctx; }
    var bySymbol = {};
    var i = 0, j = 0;
    for (i = 0; i < ctx.units.length; i++) {
      var u = ctx.units[i];
      if (!isPlain(u) || textOrNull(u.symbol) === null) continue;
      var sym = String(u.symbol);
      if (bySymbol[sym]) { bySymbol[sym].extra = bySymbol[sym].extra + 1; continue; }
      bySymbol[sym] = { symbol: sym, unit: u, extra: 0 };
    }
    ctx.members.forEach(function (m) {
      var sym = textOrNull(m);
      if (sym === null) return;
      var hit = bySymbol[String(sym)];
      if (!hit) return;
      ctx.records.push(hit);
    });
    var kept = {};
    ctx.records.forEach(function (r) { kept[r.symbol] = true; });
    Object.keys(bySymbol).forEach(function (sym) {
      if (bySymbol[sym].extra > 0 && kept[sym]) ctx.duplicates.push(sym);
    });
    if (!ctx.records.length) { ctx.state = "no-records"; ctx.reason = REASONS.NO_MEMBER_RECORDS; }
    return ctx;
  }
  /* the replay row a name declares for one session label - matched on the row's OWN declared
     session, never by position */
  function replayRowAt(unit, session) {
    if (!isPlain(unit) || textOrNull(session) === null) return null;
    var rows = Array.isArray(unit.replay) ? unit.replay : null;
    if (!rows) return null;
    var i = 0;
    for (i = 0; i < rows.length; i++) {
      if (isPlain(rows[i]) && textOrNull(rows[i].session) === textOrNull(session)) return rows[i];
    }
    return null;
  }
  /* the declared t-5 session, or null when the declared session list does not reach that far back */
  function priorSession(ctx) {
    if (!ctx.sessions || ctx.sessions.length < 6) return null;
    return textOrNull(ctx.sessions[ctx.sessions.length - 6]);
  }

  /* ---------------------------------------------------------------- the view model assembly */
  function viewModel(def, ctx, parts) {
    var coverage = coveragePercent(parts.eligible, parts.total);
    var vm = {
      metricKey: def.key,
      value: parts.value === undefined ? null : parts.value,
      unit: def.unit,
      formula: def.formula,
      window: parts.window === undefined ? def.window : parts.window,
      version: parts.version === undefined ? ctx.version : parts.version,
      source: def.source,
      cohortBasis: parts.cohortBasis === undefined ? ctx.cohortBasis : parts.cohortBasis,
      eligible: parts.eligible === undefined ? null : parts.eligible,
      total: parts.total === undefined ? ctx.total : parts.total,
      coverage: coverage,
      availability: parts.availability,
      reason: parts.reason === undefined ? null : parts.reason,
      /* SPEC section 6 bridge, so a renderer can consume either shape without deriving anything */
      key: def.key,
      label: def.label,
      asOf: ctx.asOf,
      cohort: { eligible: parts.eligible === undefined ? null : parts.eligible,
        total: parts.total === undefined ? ctx.total : parts.total,
        coverage: coverage, basis: parts.cohortBasis === undefined ? ctx.cohortBasis : parts.cohortBasis }
    };
    var extras = parts.extras || {};
    Object.keys(extras).forEach(function (k) { vm[k] = extras[k]; });
    return vm;
  }
  /* availability + reason from the context state and the computed value */
  function outcome(def, ctx, parts) {
    var p = { value: parts.value, eligible: parts.eligible, total: parts.total === undefined ? ctx.total : parts.total,
      window: parts.window, extras: parts.extras };
    if (ctx.state === "store-absent") {
      p.value = null; p.eligible = null; p.total = null;
      p.availability = "unavailable-policy"; p.reason = ctx.reason;
      return viewModel(def, ctx, p);
    }
    if (ctx.state === "no-group" || ctx.state === "no-membership") {
      p.value = null; p.eligible = null;
      p.availability = "empty"; p.reason = ctx.reason;
      return viewModel(def, ctx, p);
    }
    if (ctx.state === "empty-cohort" || ctx.state === "no-records") {
      p.value = null; p.eligible = 0;
      p.availability = "empty"; p.reason = ctx.reason;
      return viewModel(def, ctx, p);
    }
    if (ctx.mismatch) {
      p.value = null; p.eligible = null;
      p.availability = "missing"; p.reason = REASONS.ASOF_MISMATCH;
      return viewModel(def, ctx, p);
    }
    if (p.value === null || p.value === undefined) {
      p.availability = parts.unavailable ? "unavailable-policy" : "missing";
      p.reason = parts.reason === undefined ? REASONS.NO_VALID_VALUES : parts.reason;
      return viewModel(def, ctx, p);
    }
    if (ctx.version === null || ctx.cohortBasis === null) {
      p.availability = "build-degraded"; p.reason = REASONS.BUILD_DEGRADED;
      return viewModel(def, ctx, p);
    }
    p.availability = "available"; p.reason = null;
    return viewModel(def, ctx, p);
  }

  /* ---------------------------------------------------------------- reducer 1: median_rs63_pp */
  function medianRs63Pp(input) {
    var ctx = resolveRecords(context(input));
    var def = metricDef.median_rs63_pp;
    var parts = { value: null, eligible: null, extras: { duplicates: ctx.duplicates.slice(), matchedSymbols: [] } };
    if (ctx.state !== "ok" || ctx.mismatch) return outcome(def, ctx, parts);
    var values = [], symbols = [];
    ctx.records.forEach(function (r) {
      var v = numOrNull(r.unit.rs63_pp);
      if (v === null) return;
      values.push(v); symbols.push(r.symbol);
    });
    parts.eligible = values.length;
    parts.extras.matchedSymbols = symbols;
    if (!values.length) { parts.reason = REASONS.NO_VALID_VALUES; return outcome(def, ctx, parts); }
    parts.value = medianOf(values);
    parts.extras.memberCount = values.length;
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 2: delta5_median_rs63_pp */
  function delta5MedianRs63Pp(input) {
    var ctx = resolveRecords(context(input));
    var def = metricDef.delta5_median_rs63_pp;
    var parts = { value: null, eligible: null,
      extras: { matchedSymbols: [], currentMedian: null, priorMedian: null, priorSession: null, duplicates: ctx.duplicates.slice() } };
    if (ctx.state !== "ok" || ctx.mismatch) return outcome(def, ctx, parts);
    var prior = priorSession(ctx);
    parts.extras.priorSession = prior;
    if (prior === null) { parts.reason = REASONS.PRIOR_SESSION_UNDECLARED; return outcome(def, ctx, parts); }
    var deltas = [], currents = [], priors = [], symbols = [];
    ctx.records.forEach(function (r) {
      var cur = numOrNull(r.unit.rs63_pp);
      var row = replayRowAt(r.unit, prior);
      var old = row ? numOrNull(row.rs63_pp) : null;
      if (cur === null || old === null) return;
      deltas.push(cur - old); currents.push(cur); priors.push(old); symbols.push(r.symbol);
    });
    parts.eligible = deltas.length;
    parts.extras.matchedSymbols = symbols;
    if (!deltas.length) { parts.reason = REASONS.NO_MATCHED_MEMBERS; return outcome(def, ctx, parts); }
    parts.value = medianOf(deltas);
    parts.extras.currentMedian = medianOf(currents);
    parts.extras.priorMedian = medianOf(priors);
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 3: breadth_above20 */
  function breadthAbove20(input) {
    var ctx = resolveRecords(context(input));
    var def = metricDef.breadth_above20;
    var parts = { value: null, eligible: null, extras: { trueCount: null, validCount: null, duplicates: ctx.duplicates.slice() } };
    if (ctx.state !== "ok" || ctx.mismatch) return outcome(def, ctx, parts);
    var valid = 0, yes = 0;
    ctx.records.forEach(function (r) {
      if (!isBool(r.unit.above20)) return;
      valid = valid + 1;
      if (r.unit.above20 === true) yes = yes + 1;
    });
    parts.eligible = valid;
    parts.extras.validCount = valid;
    parts.extras.trueCount = yes;
    if (!valid) { parts.reason = REASONS.NO_VALID_MA_STATE; return outcome(def, ctx, parts); }
    parts.value = Math.round((yes / valid) * 100);
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 4: delta5_breadth */
  function breadthPct(states) {
    var valid = states.filter(isBool);
    if (!valid.length) return null;
    var yes = valid.filter(function (v) { return v === true; }).length;
    return Math.round((yes / valid.length) * 100);
  }
  function delta5Breadth(input) {
    var ctx = resolveRecords(context(input));
    var def = metricDef.delta5_breadth;
    var parts = { value: null, eligible: null,
      extras: { matchedSymbols: [], currentPct: null, priorPct: null, priorSession: null, duplicates: ctx.duplicates.slice() } };
    if (ctx.state !== "ok" || ctx.mismatch) return outcome(def, ctx, parts);
    var prior = priorSession(ctx);
    parts.extras.priorSession = prior;
    if (prior === null) { parts.reason = REASONS.PRIOR_SESSION_UNDECLARED; return outcome(def, ctx, parts); }
    var cur = [], old = [], symbols = [];
    ctx.records.forEach(function (r) {
      var row = replayRowAt(r.unit, prior);
      if (!isBool(r.unit.above20)) return;
      if (!row || !isBool(row.above20)) return;
      cur.push(r.unit.above20); old.push(row.above20); symbols.push(r.symbol);
    });
    parts.eligible = symbols.length;
    parts.extras.matchedSymbols = symbols;
    if (!symbols.length) { parts.reason = REASONS.NO_MATCHED_MA_STATE; return outcome(def, ctx, parts); }
    var c = breadthPct(cur), o = breadthPct(old);
    if (c === null || o === null) { parts.reason = REASONS.NO_VALID_MA_STATE; return outcome(def, ctx, parts); }
    parts.extras.currentPct = c;
    parts.extras.priorPct = o;
    parts.value = c - o;
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 5: median_rvol20 */
  function medianRvol20(input) {
    var ctx = resolveRecords(context(input));
    var def = metricDef.median_rvol20;
    var parts = { value: null, eligible: null, extras: { duplicates: ctx.duplicates.slice(), matchedSymbols: [] } };
    if (ctx.state !== "ok" || ctx.mismatch) return outcome(def, ctx, parts);
    var values = [], symbols = [];
    ctx.records.forEach(function (r) {
      var v = numOrNull(r.unit.rvol20);
      if (v === null) return;
      values.push(v); symbols.push(r.symbol);
    });
    parts.eligible = values.length;
    parts.extras.matchedSymbols = symbols;
    if (!values.length) { parts.reason = REASONS.NO_VALID_RATIO; return outcome(def, ctx, parts); }
    parts.value = medianOf(values);
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 6: rmv_distribution */
  function rmvDistribution(input) {
    var ctx = context(input);
    var def = metricDef.rmv_distribution;
    var parts = { value: null, eligible: null, extras: { quantiles: null, symbols: [], duplicates: [] } };
    if (ctx.state === "no-group" || ctx.state === "no-membership" || ctx.state === "empty-cohort" || ctx.mismatch) {
      return outcome(def, ctx, parts);
    }
    if (ctx.state === "store-absent") return outcome(def, ctx, parts);
    var history = isPlain(input.history) ? input.history : null;
    if (!history) {
      parts.unavailable = true; parts.reason = REASONS.NO_RAW_RMV;
      return outcome(def, ctx, parts);
    }
    var date = ctx.asOf !== null ? ctx.asOf : textOrNull(history.asof);
    var dates = Array.isArray(history.dates) ? history.dates : null;
    var symbolsMap = isPlain(history.symbols) ? history.symbols : null;
    var idx = dates ? dates.indexOf(date) : -1;
    if (!dates || !symbolsMap || idx === -1) {
      parts.reason = REASONS.NO_RAW_RMV; parts.eligible = 0;
      return outcome(def, ctx, parts);
    }
    var values = [], symbols = [];
    ctx.members.forEach(function (m) {
      var sym = textOrNull(m);
      var row = sym !== null && isPlain(symbolsMap[sym]) ? symbolsMap[sym] : null;
      var series = row && Array.isArray(row.rmv) ? row.rmv : null;
      var v = series ? numOrNull(series[idx]) : null;
      if (v === null) return;
      values.push(v); symbols.push(sym);
    });
    parts.eligible = values.length;
    parts.extras.symbols = symbols;
    if (!values.length) { parts.reason = REASONS.NO_RAW_RMV; return outcome(def, ctx, parts); }
    var sorted = sortedNums(values);
    parts.value = sorted;
    parts.extras.quantiles = {
      min: sorted[quantileIndex(0, sorted.length)],
      p25: sorted[quantileIndex(0.25, sorted.length)],
      median: sorted[quantileIndex(0.5, sorted.length)],
      p75: sorted[quantileIndex(0.75, sorted.length)],
      max: sorted[quantileIndex(1, sorted.length)]
    };
    parts.window = def.window + " (declared date " + String(date) + ")";
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 7: event_count */
  function eventCount(input) {
    var ctx = context(input);
    var def = metricDef.event_count;
    var parts = { value: null, eligible: null, extras: { eventIds: [], declaredRecords: 0, excluded: [] } };
    if (ctx.state === "no-group" || ctx.state === "no-membership" || ctx.state === "empty-cohort" || ctx.mismatch) {
      return outcome(def, ctx, parts);
    }
    if (ctx.state === "store-absent") return outcome(def, ctx, parts);
    var events = isPlain(input.events) ? input.events : null;
    if (!events || !Array.isArray(events.records)) {
      parts.unavailable = true; parts.reason = REASONS.EVENTS_ABSENT;
      return outcome(def, ctx, parts);
    }
    var records = events.records;
    parts.extras.declaredRecords = records.length;
    var missingId = records.some(function (r) { return !isPlain(r) || textOrNull(r.id) === null || String(r.id).length === 0; });
    if (missingId) { parts.reason = REASONS.EVENT_ID_ABSENT; parts.eligible = 0; return outcome(def, ctx, parts); }
    var memberOf = {};
    ctx.members.forEach(function (m) { var s = textOrNull(m); if (s !== null) memberOf[s] = true; });
    var groupId = textOrNull(ctx.group.id);
    var seen = {}, ids = [], eligible = 0;
    records.forEach(function (r) {
      var when = textOrNull(r.date);
      var linked = (Array.isArray(r.symbols) && r.symbols.some(function (s) { return memberOf[String(s)] === true; })) ||
        (textOrNull(r.symbol) !== null && memberOf[String(r.symbol)] === true) ||
        (Array.isArray(r.members) && r.members.some(function (s) { return memberOf[String(s)] === true; })) ||
        (groupId !== null && (textOrNull(r.themeId) === groupId || textOrNull(r.groupId) === groupId));
      if (when === null) { parts.extras.excluded.push({ id: String(r.id), reason: "the record declares no date" }); return; }
      if (ctx.asOf !== null && when > ctx.asOf) { parts.extras.excluded.push({ id: String(r.id), reason: "dated after the as-of session" }); return; }
      if (!linked) { parts.extras.excluded.push({ id: String(r.id), reason: "no declared member link for this group" }); return; }
      eligible = eligible + 1;
      var key = String(r.id);
      if (!seen[key]) { seen[key] = true; ids.push(key); }
    });
    parts.eligible = eligible;
    parts.extras.eventIds = ids;
    parts.value = ids.length;
    return outcome(def, ctx, parts);
  }

  /* ---------------------------------------------------------------- reducer 8: concentration */
  function observedValueConcentration(input) {
    var ctx = resolveRecords(context(input));
    var def = metricDef.observed_value_concentration;
    var parts = { value: null, eligible: null, extras: { max: null, sum: null, duplicates: ctx.duplicates.slice() } };
    if (ctx.state !== "ok" || ctx.mismatch) return outcome(def, ctx, parts);
    var values = [];
    ctx.records.forEach(function (r) {
      var v = numOrNull(r.unit.observed_value);
      if (v === null) return;
      values.push(v);
    });
    parts.eligible = values.length;
    if (!values.length) { parts.reason = REASONS.NO_OBSERVED_VALUE; return outcome(def, ctx, parts); }
    var sum = 0, max = values[0], i = 0;
    for (i = 0; i < values.length; i++) {
      sum = sum + values[i];
      if (values[i] > max) max = values[i];
    }
    parts.extras.sum = sum;
    parts.extras.max = max;
    if (!(sum > 0)) { parts.reason = REASONS.DENOMINATOR_NOT_POSITIVE; return outcome(def, ctx, parts); }
    parts.value = max / sum;
    return outcome(def, ctx, parts);
  }

  var REDUCERS = {
    median_rs63_pp: medianRs63Pp,
    delta5_median_rs63_pp: delta5MedianRs63Pp,
    breadth_above20: breadthAbove20,
    delta5_breadth: delta5Breadth,
    median_rvol20: medianRvol20,
    rmv_distribution: rmvDistribution,
    event_count: eventCount,
    observed_value_concentration: observedValueConcentration
  };

  /* the eight view models for ONE declared group; the caller passes the stores it has */
  function groupMetrics(input) {
    var ctx = context(input);
    var metrics = {};
    REDUCER_KEYS.forEach(function (k) { metrics[k] = REDUCERS[k](input); });
    return {
      groupId: ctx.group ? textOrNull(ctx.group.id) : null,
      groupName: ctx.group ? textOrNull(ctx.group.name) : null,
      asOf: ctx.asOf,
      version: ctx.version,
      cohortBasis: ctx.cohortBasis,
      basis: ctx.group && ctx.group.basis !== undefined ? ctx.group.basis : null,
      order: REDUCER_KEYS.slice(),
      metrics: metrics
    };
  }

  /* ---------------------------------------------------------------- PROPOSED detector configs
     DECLARATIVE, DISPLAY-ONLY, PROPOSED / UNCALIBRATED. Nothing here is installed, promoted or
     validated: the cutoffs are arbitrary proposals (SPEC section 5, risk register R1/R7), the
     coverage floor is deliberately absent, and no categorical label may be emitted while it is. */
  var CUTOFF_SOURCE = "SPEC section 5 'Hot/Emerging research detectors' (proposed cutoffs, arbitrary and uncalibrated)";
  var DETECTORS = {
    HOT: {
      id: "HOT-v0",
      label: "HOT (v0, PROPOSED)",
      status: "PROPOSED_UNCALIBRATED",
      declared: false,
      version: "desk_v2.detector.HOT.v0",
      cohortBasis: "source-default: the pack's own frozen cohort (not point-in-time; disclosed by the pack itself)",
      cutoffs: {
        medianRs63Pp: { op: ">", value: 0 },
        crossGroupPercentile: { op: ">=", value: 75 },
        breadthAbove20Pct: { op: ">", value: 50 },
        medianRvol20: { op: ">=", value: 1 }
      },
      cutoffSource: CUTOFF_SOURCE,
      coverageFloor: null,
      coverageFloorReason: "no coverage floor is chosen or versioned, so the components cannot be promoted into a categorical label",
      labelPolicy: "categorical labels are withheld while the coverage floor is absent; raw component evidence remains",
      sourceVersions: {
        payload: "rts_data.js (schema_version 1.0.0, session 2026-09-18)",
        metrics: "rts_data.js units[].rs63_pp / units[].rvol20 / units[].above20 (declared per name)",
        crossGroupPercentile: "rts_data.js territories[].median_rs63_pctile (declared per group)"
      },
      crossGroupPercentileNote: "the cross-group percentile is a DECLARED input read from the source pack (territories[].median_rs63_pctile); this module never ranks groups to obtain it",
      effectiveDate: null,
      proposedOn: "2026-09-21",
      boundary: "display-only evidence: never ranks, filters, rosters, sizes or acts on any group; missing components stay missing",
      note: "PROPOSED / UNCALIBRATED - arbitrary cutoffs, never installed or promoted; HOT measures group strength and participation, never turnover or popularity"
    },
    EMERGING: {
      id: "EMERGING-v0",
      label: "EMERGING (v0, PROPOSED)",
      status: "PROPOSED_UNCALIBRATED",
      declared: false,
      version: "desk_v2.detector.EMERGING.v0",
      cohortBasis: "source-default: the pack's own frozen cohort (not point-in-time; disclosed by the pack itself)",
      cutoffs: {
        priorMatchedMedianRs63Pp: { op: "<=", value: 0 },
        delta5MedianRs63Pp: { op: ">", value: 0 },
        delta5BreadthPp: { op: ">", value: 0 },
        medianRvol20: { op: ">=", value: 1 }
      },
      cutoffSource: CUTOFF_SOURCE,
      coverageFloor: null,
      coverageFloorReason: "no coverage floor is chosen or versioned, so the components cannot be promoted into a categorical label",
      labelPolicy: "categorical labels are withheld while the coverage floor is absent; raw component evidence remains",
      sourceVersions: {
        payload: "rts_data.js (schema_version 1.0.0, session 2026-09-18)",
        metrics: "rts_data.js units[].rs63_pp / units[].replay[].rs63_pp / units[].above20 / units[].rvol20",
        crossGroupPercentile: "not used by EMERGING v0 (one group at a time)"
      },
      crossGroupPercentileNote: "EMERGING v0 needs no cross-group percentile: it compares one group with its own five-session prior reading",
      effectiveDate: null,
      proposedOn: "2026-09-21",
      boundary: "display-only evidence: never ranks, filters, rosters, sizes or acts on any group; missing components stay missing",
      note: "PROPOSED / UNCALIBRATED - arbitrary cutoffs, never installed or promoted; a prior-weak group waking up is a research prompt, never a buy signal"
    }
  };
  var DETECTOR_IDS = ["HOT", "EMERGING"];
  var DETECTOR_STATES = ["INSUFFICIENT_DATA", "MIXED", "COMPONENTS_ONLY"];

  function configFor(detectorId, override) {
    var base = DETECTORS[String(detectorId)];
    if (!base) return null;
    if (!isPlain(override)) return base;
    var cfg = {};
    Object.keys(base).forEach(function (k) { cfg[k] = base[k]; });
    Object.keys(override).forEach(function (k) { cfg[k] = override[k]; });
    return cfg;
  }
  function holds(op, value, cutoff) {
    if (!isNum(value) || !isNum(cutoff)) return null;
    if (op === ">") return value > cutoff;
    if (op === ">=") return value >= cutoff;
    if (op === "<") return value < cutoff;
    if (op === "<=") return value <= cutoff;
    return null;
  }
  /* how much more is needed to hold: 0 when it holds or cannot be decided, positive when it fails */
  function shortfallFor(op, value, cutoff) {
    if (!isNum(value) || !isNum(cutoff)) return null;
    if (op === ">" || op === ">=") return value > cutoff ? 0 : cutoff - value;
    if (op === "<" || op === "<=") return value < cutoff ? 0 : value - cutoff;
    return null;
  }
  function componentOf(def, key, label, metricKey, value, unit, note) {
    var cutoff = def.cutoffs[key] || { op: null, value: null };
    var met = holds(cutoff.op, value, cutoff.value);
    var short = shortfallFor(cutoff.op, value, cutoff.value);
    var printed = value === null || value === undefined ? "no declared reading" : String(value);
    var text = label + " " + (cutoff.op === null ? "" : cutoff.op + " " + String(cutoff.value) + ": ") + printed +
      (met === null ? " - undecided (no declared reading)" : (met ? " - holds" : " - fails, short by " + String(short)));
    return {
      key: key, label: label, metricKey: metricKey === undefined ? null : metricKey,
      op: cutoff.op === undefined ? null : cutoff.op,
      cutoff: cutoff.value === undefined ? null : cutoff.value,
      value: value === undefined ? null : value,
      unit: unit === undefined ? null : unit,
      met: met, shortfall: short, text: text,
      note: note === undefined ? null : note
    };
  }
  function hotComponents(cfg, metrics, input) {
    return [
      componentOf(cfg, "medianRs63Pp", "current group median relative strength", "median_rs63_pp",
        metrics.median_rs63_pp.value, "pp", "the group median over its declared members"),
      componentOf(cfg, "crossGroupPercentile", "cross-group percentile of the group median", null,
        numOrNull(input && input.crossGroupPercentile), "percentile", cfg.crossGroupPercentileNote),
      componentOf(cfg, "breadthAbove20Pct", "share of the group above its 20-session average", "breadth_above20",
        metrics.breadth_above20.value, "%", "declared above-or-below states only"),
      componentOf(cfg, "medianRvol20", "median relative volume 20D", "median_rvol20",
        metrics.median_rvol20.value, "ratio", "an activity proxy, never buyer identity")
    ];
  }
  function emergingComponents(cfg, metrics) {
    return [
      componentOf(cfg, "priorMatchedMedianRs63Pp", "matched group median five sessions earlier", "delta5_median_rs63_pp",
        metrics.delta5_median_rs63_pp.priorMedian, "pp", "the same members' median at the t-5 session"),
      componentOf(cfg, "delta5MedianRs63Pp", "change in the matched group median over five sessions", "delta5_median_rs63_pp",
        metrics.delta5_median_rs63_pp.value, "pp", "median of the matched per-name changes"),
      componentOf(cfg, "delta5BreadthPp", "change in the matched breadth over five sessions", "delta5_breadth",
        metrics.delta5_breadth.value, "pp", "a matched-member change, never a fresh population"),
      componentOf(cfg, "medianRvol20", "median relative volume 20D", "median_rvol20",
        metrics.median_rvol20.value, "ratio", "an activity proxy, never buyer identity")
    ];
  }
  /* the declared coverage floor applies to the READINGS THIS DETECTOR USES: the coverage of the
     metrics its own components read (a metric whose coverage is unknown fails the floor - an unknown
     denominator never satisfies a floor). Components with no metric key (a declared pass-through
     input) are not coverage-checked here. */
  function coverageFloorMet(cfg, metrics, components) {
    var floor = cfg.coverageFloor;
    if (!isNum(floor)) return null;
    var checked = 0, worst = null, unknown = false;
    components.forEach(function (c) {
      if (textOrNull(c.metricKey) === null) return;
      var vm = metrics[c.metricKey];
      if (!vm || vm.value === null || vm.value === undefined) return;
      checked = checked + 1;
      if (vm.coverage === null) { unknown = true; return; }
      if (worst === null || vm.coverage < worst) worst = vm.coverage;
    });
    if (unknown) return false;
    if (!checked || worst === null) return null;
    return worst >= floor;
  }
  /* evaluate ONE declared group against ONE proposed config. Components, near misses and a plain why
     sentence only; the categorical label is emitted only by a PROMOTED config whose floor is met. */
  function evaluateDetector(input, detectorId, override) {
    var cfg = configFor(detectorId, override);
    if (!cfg) return null;
    var group = groupMetrics(input);
    var metrics = group.metrics;
    var components = String(detectorId) === "EMERGING"
      ? emergingComponents(cfg, metrics) : hotComponents(cfg, metrics, input);
    var floor = isNum(cfg.coverageFloor) ? cfg.coverageFloor : null;
    var floorMet = coverageFloorMet(cfg, metrics, components);
    var undecided = components.filter(function (c) { return c.met === null; });
    var heldCount = components.filter(function (c) { return c.met === true; }).length;
    var failed = components.filter(function (c) { return c.met === false; });
    var nearMisses = failed.map(function (c) {
      return { key: c.key, label: c.label, value: c.value, cutoff: c.cutoff, op: c.op,
        unit: c.unit, shortfall: c.shortfall,
        text: c.label + " is " + String(c.value) + " and needs " + String(c.op) + " " + String(c.cutoff) +
          " - short by " + String(c.shortfall) + " " + String(c.unit) };
    });
    var state;
    if (floor === null) state = "INSUFFICIENT_DATA";
    else if (undecided.length) state = "INSUFFICIENT_DATA";
    else if (floorMet === false) state = "INSUFFICIENT_DATA";
    else if (heldCount > 0 && failed.length > 0) state = "MIXED";
    else state = "COMPONENTS_ONLY";
    var promotable = cfg.status === "PROMOTED" && floor !== null && floorMet === true && failed.length === 0 && !undecided.length;
    var label = promotable ? textOrNull(cfg.label) : null;
    var labelReason;
    if (floor === null) {
      labelReason = "no label is emitted: the versioned coverage floor is absent (coverageFloor is null), so " +
        String(cfg.id) + " stays PROPOSED / UNCALIBRATED and only raw component evidence is shown";
    } else if (cfg.status !== "PROMOTED") {
      labelReason = "no label is emitted: " + String(cfg.id) + " is " + String(cfg.status) +
        " - a coverage floor alone does not promote a rule (not promoted), so the components stand alone";
    } else if (floorMet === false) {
      labelReason = "no label is emitted: the declared coverage floor " + String(floor) + " is not met by this group's readings";
    } else if (undecided.length || failed.length) {
      labelReason = "no label is emitted: " + String(undecided.length) + " component(s) undecided and " +
        String(failed.length) + " component(s) failing";
    } else {
      labelReason = null;
    }
    var heldText = components.filter(function (c) { return c.met === true; })
      .map(function (c) { return c.label + " " + String(c.value) + " " + String(c.op) + " " + String(c.cutoff) + " holds"; });
    var failedText = failed.map(function (c) {
      return c.label + " " + String(c.value) + " misses " + String(c.op) + " " + String(c.cutoff) + " by " + String(c.shortfall);
    });
    var undecidedText = undecided.map(function (c) { return c.label + " has no declared reading"; });
    var why = String(cfg.id) + " (" + String(cfg.status) + ") on " + String(group.groupId) + " at " + String(group.asOf) +
      ": " + String(heldCount) + " of " + String(components.length) + " conditions hold" +
      (heldText.length ? " [" + heldText.join("; ") + "]" : "") +
      (failedText.length ? "; misses: [" + failedText.join("; ") + "]" : "") +
      (undecidedText.length ? "; undecided: [" + undecidedText.join("; ") + "]" : "") +
      ". State " + state + " because " + (floor === null
        ? "the versioned coverage floor is absent"
        : (floorMet === false ? "the declared coverage floor is not met" : "the components " + (state === "MIXED" ? "conflict with each other" : "agree"))) +
      ". " + String(labelReason);
    return {
      detectorId: textOrNull(detectorId),
      configId: cfg.id,
      configVersion: cfg.version,
      status: cfg.status,
      cohortBasis: cfg.cohortBasis,
      coverageFloor: floor,
      coverageFloorMet: floorMet,
      cutoffs: cfg.cutoffs,
      cutoffSource: cfg.cutoffSource,
      components: components,
      nearMisses: nearMisses,
      heldCount: heldCount,
      failedCount: failed.length,
      undecidedCount: undecided.length,
      state: state,
      states: DETECTOR_STATES.slice(),
      label: label,
      labelReason: labelReason,
      labelsWithheld: label === null,
      why: why,
      boundary: cfg.boundary,
      groupId: group.groupId,
      asOf: group.asOf,
      basis: group.cohortBasis
    };
  }

  return {
    VERSION: VERSION,
    ATTRIBUTION_ID: ATTRIBUTION_ID,
    AVAILABILITY_STATES: AVAILABILITY_STATES,
    REASONS: REASONS,
    METRICS: METRICS,
    REDUCER_KEYS: REDUCER_KEYS,
    REDUCERS: REDUCERS,
    DETECTORS: DETECTORS,
    DETECTOR_IDS: DETECTOR_IDS,
    DETECTOR_STATES: DETECTOR_STATES,
    INPUT_FIELDS: ["units", "group{id,name,members,member_count}", "sessions", "asOf", "history",
      "events", "crossGroupPercentile", "cohortBasis", "version", "source"],
    coveragePercent: coveragePercent,
    quantileIndex: quantileIndex,
    medianOf: medianOf,
    medianOfSorted: medianOfSorted,
    sortedNums: sortedNums,
    context: context,
    groupMetrics: groupMetrics,
    detectorConfig: function (detectorId, override) { return configFor(detectorId, override); },
    evaluateDetector: evaluateDetector,
    medianRs63Pp: medianRs63Pp,
    delta5MedianRs63Pp: delta5MedianRs63Pp,
    breadthAbove20: breadthAbove20,
    delta5Breadth: delta5Breadth,
    medianRvol20: medianRvol20,
    rmvDistribution: rmvDistribution,
    eventCount: eventCount,
    observedValueConcentration: observedValueConcentration
  };
});
