"use strict";
/**
 * modules/heat_model.js - Desk v2 pure DISPLAY model for the flat heat hero (build-graph node
 * HEAT_FLAT_HERO; SPEC section 5 "Theme and industry heatmap" + "Coverage and degenerate scale",
 * section 6 renderer boundaries). THEME_HEAT_SEMANTICS slice: the lens readings now consume the
 * declared descriptive reducers (build-graph node ANALYTICS_REDUCERS).
 *
 * What this module is allowed to do - and nothing else:
 *   - read the FIXED colour-scale artifact (design/data/v2_colour_scales.json) and report the
 *     declared metadata as-is: `{metricKey,metricVersion,domain,transform,paletteVersion,cohortBasis,
 *     validFrom,validTo,displayDecimals}` plus the artifact's own `reason` when it declares no range.
 *     Domains are never computed, widened or re-normalised from the values on screen;
 *   - map a DECLARED value into the artifact's palette (display geometry: band index, fill, ink) or
 *     refuse to: min===max, a null domain, a missing metric and a missing value all resolve to a
 *     NEUTRAL tile with the precise reason;
 *   - build the LENS READINGS by calling `window.DeskV2Analytics.groupMetrics(input)` for ONE
 *     declared group at a time (passed in as `ctx.analytics`; the reducers module is consumed
 *     READ-ONLY and is never copied, re-implemented or shadowed here - a search of this file finds
 *     none of the reducers' reason strings). Where a reducer is READY the lens renders ITS value,
 *     unit, window, counted eligible/total/coverage; where a reducer is SCHEMA-BLOCKED the lens
 *     renders unavailable with the reducer's EXACT reason and never a 0; where the reducers are not
 *     present in the bundle at all the lens claims nothing and says exactly that;
 *   - Strength keeps the pack's OWN declared group median (valueField `median_rs63_pp`) and simply
 *     RECONCILES it against the reduced group median: agreement is recorded, disagreement is
 *     disclosed on the reading and the pack's declared number stays on screen (the desk never
 *     silently substitutes one for the other);
 *   - display precision: a value the artifact tags with `displayDecimals` is rounded ONCE, in this
 *     module, and that same number is what the tile prints AND what the palette band is computed
 *     from (so the printed reading and the colour can never drift apart). Every metric the artifact
 *     does not tag prints verbatim, exactly as it arrives;
 *   - the PROPOSED detector display (HOT v0 / EMERGING v0): `detectorDisplayFor` returns the
 *     reducers' own evaluation for one group, plainly worded, with the status PROPOSED /
 *     UNCALIBRATED, every component, every near miss and the categorical label WITHHELD while the
 *     versioned coverage floor is absent. It is display-only: it never ranks, filters, rosters, sizes
 *     or acts on any group, and it never orders groups against each other;
 *   - count declared payload records (group members carrying a declared reading) and report
 *     eligible / total / coverage, where coverage is NULL whenever the denominator is unknown and
 *     never 0. Where a reducer declares those counts, the reducer's own counts are rendered.
 *
 * Arithmetic is confined to this module on purpose: views/ and adapters/ stay arithmetic-free
 * (tests/test_v2_structure.cjs section 4), and the module stays inside the declared module
 * allowlist (Math.round/max/min/floor/ceil/abs only, no parse helper, no toFixed).
 *
 * UMD: loaded as a plain browser script by the v2 builder (root.DeskV2.HeatModel) and required
 * directly by the node suites. DOM-free.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else { root.DeskV2 = root.DeskV2 || {}; root.DeskV2.HeatModel = api; }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var VERSION = "desk_v2.heat-model.v2";
  /* the exact SPEC string for a metric the artifact does not declare */
  var SCALE_MISSING_REASON = "scale unavailable: metadata missing";
  var SCALE_SOURCE = "design/data/v2_colour_scales.json";
  var BLANK = "\u2014";
  /* the desk's own two reasons for a lens that cannot reach the declared reducers. They are NOT
     copies of any reducer reason (the reducer reasons are read live, per group, and are asserted
     byte-for-byte against modules/analytics_reducers.js by tests/test_theme_heat.cjs). */
  var REDUCER_ABSENT_REASON = "the declared descriptive reducers are not present in this bundle, so no group reading is claimed for this lens (a missing reading is never a zero)";
  var REDUCER_GROUP_ABSENT_REASON = "the declared descriptive reducers returned no view model for this group, so no group reading is claimed (a missing reading is never a zero)";

  /* ---------------------------------------------------------------- lens reading rules
     One rule per declared lens (the lens ids, labels and metric keys come from the frozen
     DomainAdapter.LENS_REGISTRY; this table declares what the DESK renders for each of them and how
     its per-name denominator is counted).
       reading:
         'declared-group-median'  the pack's own declared group median (Strength)
         'reducer-metric'         one scalar metric from window.DeskV2Analytics.groupMetrics(input)
         'reducer-distribution'   a declared distribution; the tile prints its median AND the summary
         'reducer-blocked'        a reducer the frozen pack cannot feed: unavailable + exact reason
         'group-coverage'         counted on the desk from the declared per-name reading
       reducerKey: the SPEC metric key the lens reads from the reducers (null = none)
       memberKey:  the payload field whose declared value makes a name count as carrying a reading
                   (null = the pack declares no per-name reading for this lens, so the counted
                   eligible/total/coverage stay null instead of being zero-filled)
       matched:    the reading compares a member with its own t-5 reading (the tile detail then
                   prints the declared prior reading next to the current one) */
  var LENS_READINGS = [
    { id: "strength", metricKey: "rs63_pp", label: "Strength", reading: "declared-group-median",
      valueField: "median_rs63_pp", memberKey: "rs63_pp", memberKeyDisplay: "rs63_pp", reducerKey: "median_rs63_pp", matched: false,
      note: "the group median the pack declares for the covered groups, reconciled against the declared reducer" },
    { id: "change", metricKey: "delta5_median_rs63_pp", label: "Change", reading: "reducer-metric",
      valueField: null, memberKey: null, memberKeyDisplay: "rs63_pp", reducerKey: "delta5_median_rs63_pp", matched: true,
      note: "the matched five-session change of the group median, reduced from the declared per-name readings" },
    { id: "breadth", metricKey: "breadth_above20", label: "Breadth", reading: "reducer-metric",
      valueField: null, memberKey: null, memberKeyDisplay: "above20", reducerKey: "breadth_above20", matched: false,
      note: "the share of the group's declared names above their 20-session average, reduced from the declared states" },
    { id: "participation", metricKey: "rvol20", label: "Participation", reading: "reducer-metric",
      valueField: null, memberKey: null, memberKeyDisplay: "rvol20", reducerKey: "median_rvol20", matched: false,
      note: "the group's median 20-session activity ratio - an activity proxy, never buyer identity" },
    { id: "tightness", metricKey: "rmv", label: "Tightness", reading: "reducer-distribution",
      valueField: null, memberKey: null, memberKeyDisplay: "rmv", reducerKey: "rmv_distribution", matched: false,
      note: "the declared raw range-tightness distribution of the group's names, summarised by its median" },
    { id: "catalysts", metricKey: "event_count", label: "Catalysts", reading: "reducer-blocked",
      valueField: null, memberKey: null, memberKeyDisplay: null, reducerKey: "event_count", matched: false,
      reason: "the pack declares no stable event-to-name link, so no group catalyst count is claimed" },
    { id: "coverage", metricKey: "coverage", label: "Coverage", reading: "group-coverage",
      valueField: null, memberKey: "rs63_pp", memberKeyDisplay: "rs63_pp", reducerKey: null, matched: false,
      note: "the share of this group's declared names that carry the pack's declared strength reading" }
  ];
  /* the declared lens ids in SPEC order (the view renders the control from the registry; this list
     is the model's own contract and the two are asserted equal by the suite) */
  var LENS_IDS = ["strength", "change", "breadth", "participation", "tightness", "catalysts", "coverage"];
  /* the reducer metric keys in the order the reducers declare them (used only to keep the group's
     declared metric set in a stable order when the reducers hand back no order of their own) */
  var REDUCER_KEYS = ["median_rs63_pp", "delta5_median_rs63_pp", "breadth_above20", "delta5_breadth",
    "median_rvol20", "rmv_distribution", "event_count", "observed_value_concentration"];
  var DETECTOR_IDS = ["HOT", "EMERGING"];
  /* plain-language gloss for the reducers' availability states (the enum itself is kept in a data
     attribute; the sentence is what a reader scans) */
  var AVAILABILITY_PLAIN = {
    available: "declared",
    missing: "no declared reading for this group",
    empty: "nothing declared to read",
    "build-degraded": "declared readings only, without the version/cohort declarations",
    "unavailable-policy": "the store this reading needs is not in this bundle"
  };

  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function textOf(v) { return v === null || v === undefined ? null : String(v); }
  function numberOrNull(v) { return typeof v === "number" ? v : null; }
  function lensRule(lensId) {
    var i = 0;
    for (i = 0; i < LENS_READINGS.length; i++) { if (LENS_READINGS[i].id === lensId) return LENS_READINGS[i]; }
    return null;
  }
  /* a rule whose reading has to come out of the declared reducers */
  function isReducerRule(rule) {
    return !!rule && (rule.reading === "reducer-metric" || rule.reading === "reducer-distribution" || rule.reading === "reducer-blocked");
  }

  /* ---------------------------------------------------------------- the declared reducers
     Consumed READ-ONLY through the caller's `ctx.analytics` (the view hands in
     window.DeskV2Analytics; the node suites hand in the required module). The desk never reaches a
     global from here, so the model stays testable and the wiring stays explicit. */
  function analyticsOf(ctx) {
    if (ctx && ctx.analytics && typeof ctx.analytics.groupMetrics === "function") return ctx.analytics;
    return null;
  }
  function artifactsOf(ctx) { return ctx && isPlain(ctx.artifact) ? ctx.artifact : null; }
  function rawStoreOf(payload, payloadAdapter, global) {
    if (!payloadAdapter || typeof payloadAdapter.rawOf !== "function") return null;
    var raw = payloadAdapter.rawOf(payload, global);
    return isPlain(raw) ? raw : null;
  }
  /* the declared reducer input for ONE declared group: exactly the stores the reducers declare they
     need, read as data. Nothing here derives, ranks or completes a reading. */
  function reducerInputFor(payload, payloadAdapter, group) {
    var rts = rawStoreOf(payload, payloadAdapter, "RTS");
    if (!rts) return null;
    return {
      units: Array.isArray(rts.units) ? rts.units : null,
      group: isPlain(group) ? group : null,
      sessions: Array.isArray(rts.sessions) ? rts.sessions : null,
      asOf: textOf(rts.session),
      history: rawStoreOf(payload, payloadAdapter, "RTS_HISTORIES"),
      events: rawStoreOf(payload, payloadAdapter, "RTS_EVENTS"),
      crossGroupPercentile: isPlain(group) ? numberOrNull(group.median_rs63_pctile) : null,
      cohortBasis: rts.universe && textOf(rts.universe.basis) !== null ? textOf(rts.universe.basis) : null,
      version: textOf(rts.schema_version),
      source: "the declared reducer over the frozen session pack"
    };
  }
  /* one declared group's eight view models, exactly as the reducers return them */
  function groupMetricsFor(payload, payloadAdapter, group, ctx) {
    var out = { available: false, reason: REDUCER_ABSENT_REASON, metrics: {}, order: REDUCER_KEYS.slice(),
      groupId: isPlain(group) ? textOf(group.id) : null, asOf: null, version: null, cohortBasis: null };
    var analytics = analyticsOf(ctx);
    if (!analytics) return out;
    var input = reducerInputFor(payload, payloadAdapter, group);
    if (!input) { out.reason = REDUCER_GROUP_ABSENT_REASON; return out; }
    var vm = null;
    try { vm = analytics.groupMetrics(input); } catch (e) { vm = null; }
    if (!vm || !isPlain(vm.metrics)) { out.reason = REDUCER_GROUP_ABSENT_REASON; return out; }
    out.available = true;
    out.reason = null;
    out.metrics = vm.metrics;
    out.order = Array.isArray(vm.order) && vm.order.length ? vm.order.slice() : REDUCER_KEYS.slice();
    out.groupId = textOf(vm.groupId);
    out.asOf = textOf(vm.asOf);
    out.version = textOf(vm.version);
    out.cohortBasis = textOf(vm.cohortBasis);
    return out;
  }
  /* the artifact's declared display precision for one metric key (null = print verbatim). A reducer
     metric that has no artifact entry of its own resolves through the desk's OWN declared
     reading-to-colour table (LENS_READINGS): median_rvol20 -> rvol20, median_rs63_pp -> rs63_pp,
     rmv_distribution -> rmv. The mapping is declared here, never guessed from the values. */
  function colourKeyOf(reducerKey) {
    var i = 0;
    for (i = 0; i < LENS_READINGS.length; i++) {
      if (LENS_READINGS[i].reducerKey !== null && LENS_READINGS[i].reducerKey === reducerKey) return LENS_READINGS[i].metricKey;
    }
    return null;
  }
  function decimalsFor(ctx, metricKey) {
    var artifact = artifactsOf(ctx);
    var metrics = artifact && isPlain(artifact.metrics) ? artifact.metrics : null;
    if (!metrics) return null;
    var key = textOf(metricKey) === null ? null : metrics[String(metricKey)] ? String(metricKey) : colourKeyOf(metricKey);
    var entry = key === null ? null : metrics[key];
    return entry && isPlain(entry) && typeof entry.displayDecimals === "number" ? entry.displayDecimals : null;
  }
  /* the ONE display rounding in the desk: a value the artifact tags with displayDecimals is rounded
     here, once, and that same number is printed, banded and reported. Everything else is verbatim.
     `scaleOrDecimals` accepts a resolved scale (its displayDecimals) or a plain number. */
  function displayValue(value, scaleOrDecimals) {
    if (typeof value !== "number" || value !== value) return value === undefined ? null : value;
    var d = typeof scaleOrDecimals === "number" ? scaleOrDecimals
      : (isPlain(scaleOrDecimals) && typeof scaleOrDecimals.displayDecimals === "number" ? scaleOrDecimals.displayDecimals : null);
    if (d === null || d < 0 || d > 8) return value;
    var factor = 1, i = 0;
    for (i = 0; i < d; i++) factor = factor * 10;
    return Math.round(value * factor) / factor;
  }
  function plainAvailability(state) {
    var key = textOf(state);
    return key !== null && has(AVAILABILITY_PLAIN, key) ? AVAILABILITY_PLAIN[key] : (key === null ? null : key);
  }

  /* ---------------------------------------------------------------- the fixed colour scale
     The artifact is the ONLY source of a domain. A metric the artifact does not declare resolves to
     the exact missing-metadata reason; a declared entry with a null domain keeps the artifact's OWN
     declared reason. Nothing here looks at the values on screen. */
  function scaleFor(artifact, metricKey) {
    var key = textOf(metricKey);
    var metrics = artifact && isPlain(artifact.metrics) ? artifact.metrics : null;
    var palette = artifact && isPlain(artifact.palette) ? artifact.palette : null;
    var entry = metrics && textOf(key) !== null && isPlain(metrics[key]) ? metrics[key] : null;
    var domain = entry && Array.isArray(entry.domain) && entry.domain.length === 2 &&
      typeof entry.domain[0] === "number" && typeof entry.domain[1] === "number"
      ? [entry.domain[0], entry.domain[1]] : [null, null];
    var declared = domain[0] !== null && domain[1] !== null;
    return {
      metricKey: textOf(key),
      metricVersion: entry && textOf(entry.version) !== null ? textOf(entry.version)
        : (artifact && textOf(artifact.version) !== null ? textOf(artifact.version) : null),
      domain: domain,
      transform: entry && textOf(entry.transform) !== null ? textOf(entry.transform) : null,
      paletteVersion: artifact && textOf(artifact.paletteVersion) !== null ? textOf(artifact.paletteVersion)
        : (palette && textOf(palette.id) !== null ? textOf(palette.id) : null),
      cohortBasis: entry && textOf(entry.cohortBasis) !== null ? textOf(entry.cohortBasis)
        : (artifact && textOf(artifact.cohortBasis) !== null ? textOf(artifact.cohortBasis) : null),
      validFrom: artifact && textOf(artifact.asOf) !== null ? textOf(artifact.asOf) : null,
      validTo: artifact && has(artifact, "validTo") ? artifact.validTo : null,
      direction: entry && textOf(entry.direction) !== null ? textOf(entry.direction) : null,
      unit: entry && textOf(entry.unit) !== null ? textOf(entry.unit) : null,
      /* the artifact's declared display precision for this metric (null = print verbatim) */
      displayDecimals: entry && typeof entry.displayDecimals === "number" ? entry.displayDecimals : null,
      source: SCALE_SOURCE,
      /* availability: 'available' = a declared numeric domain; 'missing' = no entry at all;
         'unavailable-policy' = an entry whose domain the artifact leaves null */
      availability: !entry ? "missing" : (declared ? "available" : "unavailable-policy"),
      reason: !entry ? SCALE_MISSING_REASON : (declared ? null : textOf(entry.reason)),
      stops: palette && Array.isArray(palette.stops) ? palette.stops.slice() : []
    };
  }

  /* ---------------------------------------------------------------- is a scale IN EFFECT?
     Display-model question, answered from declarations only: a scale is in effect when the artifact
     declares the metric AND a usable range for it (a two-sided numeric domain that is not a single
     value) AND there are palette stops to colour with. Everything else (no entry, a null domain, a
     single-value range, an empty ramp) leaves the legend line adaptive and the ramp marked
     not-in-effect (design review F16) - the colour carries no reading there. */
  function scaleLive(scale, stops) {
    var list = Array.isArray(stops) ? stops : (isPlain(scale) && Array.isArray(scale.stops) ? scale.stops : []);
    if (!isPlain(scale) || scale.availability !== "available") return false;
    if (list.length === 0) return false;
    var d = scale.domain;
    if (!Array.isArray(d) || d[0] === null || d[1] === null) return false;
    return d[0] !== d[1];
  }

  /* ---------------------------------------------------------------- palette display geometry
     Band index for a declared value in a DECLARED domain. Returns null (neutral) for: no scale, no
     declared domain, a missing value, and a single-value domain (min===max) - never a divide-by-zero
     and never a re-normalised range. `direction` is the artifact's own declaration:
     'higher-darker' (default) or 'lower-darker' (0 is the darkest tightness). */
  function fillIndexFor(value, scale, stopCount) {
    if (!isPlain(scale) || typeof value !== "number") return null;
    var d = scale.domain;
    if (!Array.isArray(d) || typeof d[0] !== "number" || typeof d[1] !== "number") return null;
    var min = d[0] < d[1] ? d[0] : d[1];
    var max = d[0] < d[1] ? d[1] : d[0];
    if (min === max) return null;
    var stops = typeof stopCount === "number" && stopCount > 1 ? stopCount : 1;
    if (stops === 1) return 0;
    var t = (value - min) / (max - min);
    if (t < 0) t = 0;
    if (t > 1) t = 1;
    if (scale.direction === "lower-darker") t = 1 - t;
    return Math.round(t * (stops - 1));
  }

  /* a hex stop's perceived brightness -> which ink stays readable on it. Declared display geometry
     for a fixed 6-stop ramp; the pair is always printed with the value, so colour never carries the
     meaning alone. */
  function hexBytes(hex) {
    var s = textOf(hex);
    if (s === null || s.charAt(0) !== "#") return null;
    var h = s.slice(1);
    if (h.length === 3) h = h.charAt(0) + h.charAt(0) + h.charAt(1) + h.charAt(1) + h.charAt(2) + h.charAt(2);
    if (h.length < 6) return null;
    var out = [], i = 0, c, v;
    for (i = 0; i < 3; i++) {
      c = h.slice(i * 2, i * 2 + 2).toLowerCase();
      v = 0;
      for (var j = 0; j < 2; j++) {
        var ch = c.charAt(j), digit = -1;
        if (ch >= "0" && ch <= "9") digit = ch.charCodeAt(0) - 48;
        else if (ch >= "a" && ch <= "f") digit = ch.charCodeAt(0) - 87;
        if (digit < 0) return null;
        v = v * 16 + digit;
      }
      out.push(v);
    }
    return out;
  }
  function inkKindFor(hex) {
    var rgb = hexBytes(hex);
    if (!rgb) return "dark";
    /* perceived brightness (0-255); light fills take the desk's dark ink, dark fills the paper ink */
    var y = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000;
    return y < 128 ? "light" : "dark";
  }

  /* ---------------------------------------------------------------- coverage
     eligible / total, both COUNTS of declared records. `null` whenever either side is unknown - a
     denominator the pack does not declare, or a numerator that does not exist - and never 0 in that
     case. A counted zero (0 of 4 declared names carry the reading) is a real 0. */
  function coveragePercent(eligible, total) {
    if (typeof eligible !== "number" || typeof total !== "number" || total <= 0) return null;
    var pct = (eligible / total) * 100;
    if (pct < 0) pct = 0;
    if (pct > 100) pct = 100;
    return Math.round(pct);
  }

  /* ---------------------------------------------------------------- one tile's colour decision */
  function tileColour(value, scale, stops) {
    var list = Array.isArray(stops) ? stops : (scale && Array.isArray(scale.stops) ? scale.stops : []);
    var out = { kind: "neutral", neutral: "", index: null, fill: null, ink: "dark", band: null,
      bandCount: list.length, reason: null };
    if (list.length === 0) {
      out.neutral = "scale-missing";
      out.reason = SCALE_MISSING_REASON;
      return out;
    }
    if (!isPlain(scale) || scale.availability === "missing") {
      out.neutral = "scale-missing";
      out.reason = scale && textOf(scale.reason) !== null ? textOf(scale.reason) : SCALE_MISSING_REASON;
      return out;
    }
    if (!Array.isArray(scale.domain) || scale.domain[0] === null || scale.domain[1] === null) {
      out.neutral = "scale-null-domain";
      out.reason = textOf(scale.reason) !== null ? textOf(scale.reason) : SCALE_MISSING_REASON;
      return out;
    }
    if (scale.domain[0] === scale.domain[1]) {
      out.neutral = "single-value";
      out.reason = "the declared range is a single value (" + String(scale.domain[0]) +
        "), so every tile renders neutral instead of normalising a range of one";
      return out;
    }
    if (typeof value !== "number") {
      out.neutral = "value-missing";
      out.reason = "no reading is declared for this group on this lens";
      return out;
    }
    var idx = fillIndexFor(value, scale, list.length);
    out.kind = "coloured";
    out.index = idx;
    out.fill = list[idx];
    out.ink = inkKindFor(list[idx]);
    out.band = idx + 1;
    return out;
  }

  /* the plain-language legend line for the selected metric's declared scale */
  function scaleNote(scale, stops) {
    var list = Array.isArray(stops) ? stops : [];
    if (!isPlain(scale)) return SCALE_MISSING_REASON;
    if (scale.availability === "missing") {
      return SCALE_MISSING_REASON + " \u2014 the colour-scale artifact declares no entry for this reading";
    }
    if (scale.availability !== "available") {
      return "the colour-scale artifact " + String(scale.metricVersion) + " declares no range for this reading \u2014 its own reason: \"" +
        String(scale.reason) + "\"";
    }
    if (scale.domain[0] === scale.domain[1]) {
      return "single-value range: " + String(scale.domain[0]) + " \u2014 every tile renders neutral (a range of one is never normalised)";
    }
    var unit = scale.unit === null ? "" : " " + String(scale.unit);
    return "range " + String(scale.domain[0]) + " \u2013 " + String(scale.domain[1]) + unit +
      ", fixed for this version \u00b7 " + (scale.direction === "lower-darker" ? "darker = lower value" : "darker = higher value") +
      " \u00b7 " + String(list.length) + " palette stops" +
      (typeof scale.displayDecimals === "number"
        ? " \u00b7 values printed to " + String(scale.displayDecimals) + " decimal" + (scale.displayDecimals === 1 ? "" : "s")
        : "");
  }

  /* ---------------------------------------------------------------- group / tile view model */
  function unitsOf(payload, payloadAdapter) {
    return payloadAdapter && typeof payloadAdapter.unitsOf === "function" ? payloadAdapter.unitsOf(payload) : [];
  }
  function unitOf(payload, payloadAdapter, symbol) {
    return payloadAdapter && typeof payloadAdapter.unitOf === "function" ? payloadAdapter.unitOf(payload, symbol) : null;
  }
  function memberReading(payload, payloadAdapter, symbol, memberKey) {
    /* every per-name reading comes out of the audited adapters: a metric view model for declared
       metrics, the declared unit leaf for a declared state field. Nothing is computed here.
       `source` is plain reading copy; `sourcePath` is the exact store path and is only ever rendered
       inside a closed raw drill (the jargon boundary: internal paths never enter reading copy). */
    var vm = payloadAdapter && typeof payloadAdapter.metricVM === "function" && memberKey !== "above20"
      ? payloadAdapter.metricVM(payload, symbol, memberKey) : null;
    if (vm) {
      return { symbol: symbol, key: String(vm.key), label: textOf(vm.label), value: vm.value,
        unit: textOf(vm.unit), availability: String(vm.availability), reason: textOf(vm.reason),
        source: "the frozen session pack, declared per name", sourcePath: textOf(vm.source),
        window: textOf(vm.window) };
    }
    var unit = unitOf(payload, payloadAdapter, symbol);
    var raw = unit && memberKey ? unit[memberKey] : undefined;
    var declared = raw !== undefined && raw !== null;
    return { symbol: symbol, key: String(memberKey), label: null, value: declared ? raw : null,
      unit: memberKey === "above20" ? "declared state" : null,
      availability: !unit ? "empty" : (declared ? "available" : "missing"),
      reason: !unit ? "no declared record for " + symbol + " in the frozen pack"
        : (declared ? null : "the pack declares no value for this name on this reading"),
      source: "the frozen session pack, declared per name",
      sourcePath: "rts_data.js \u00b7 path: units[].symbol = " + symbol + " \u00b7 field: " + String(memberKey),
      window: null };
  }
  /* the declared t-5 reading of one name, read as a leaf of the declared replay store (no arithmetic
     here: this is the pack's own prior value, used only to sit beside the current one) */
  function priorReadingOf(payload, payloadAdapter, symbol, priorSession) {
    if (textOf(priorSession) === null) return null;
    var unit = unitOf(payload, payloadAdapter, symbol);
    var rows = unit && Array.isArray(unit.replay) ? unit.replay : null;
    if (!rows) return null;
    var i = 0;
    for (i = 0; i < rows.length; i++) {
      if (isPlain(rows[i]) && textOf(rows[i].session) === textOf(priorSession)) {
        return { symbol: symbol, session: textOf(priorSession), value: numberOrNull(rows[i].rs63_pp),
          unit: "percentile points (pp)", source: "the frozen session pack, declared per name for the five-session prior" };
      }
    }
    return null;
  }
  function countEligible(payload, payloadAdapter, members, memberKey) {
    if (textOf(memberKey) === null) return null;
    var n = 0, i = 0;
    for (i = 0; i < members.length; i++) {
      var r = memberReading(payload, payloadAdapter, members[i], memberKey);
      if (r.value !== null && r.value !== undefined) n = n + 1;
    }
    return n;
  }
  function detectorEvidenceOf(payload, payloadAdapter, group) {
    var tags = {}, withSetup = 0, completeness = {}, i = 0;
    var members = Array.isArray(group.members) ? group.members : [];
    for (i = 0; i < members.length; i++) {
      var unit = unitOf(payload, payloadAdapter, members[i]);
      var setups = unit && Array.isArray(unit.setups) ? unit.setups : [];
      if (setups.length) withSetup = withSetup + 1;
      setups.forEach(function (tag) {
        var key = String(tag);
        tags[key] = (tags[key] === undefined ? 0 : tags[key]) + 1;
      });
      if (unit && textOf(unit.evidence) !== null) completeness[String(unit.evidence)] = true;
    }
    var tagNames = Object.keys(tags).sort();
    return {
      withSetup: withSetup,
      memberCount: members.length,
      tags: tagNames.map(function (t) { return { tag: t, count: tags[t] }; }),
      tagsText: tagNames.map(function (t) { return t + " \u00d7" + String(tags[t]); }).join(", "),
      completeness: Object.keys(completeness).sort(),
      declaredWithSetup: numberOrNull(group.with_setup),
      declaredRichness: numberOrNull(group.richness),
      declaredFormula: group.formula && textOf(group.formula.richness) !== null ? textOf(group.formula.richness) : null
    };
  }

  /* ---------------------------------------------------------------- the lens reading
     One reading per ONE declared group and ONE selected lens. Every value, unit, window, count and
     reason comes from the declared reducers (or from the pack's own declared group median for the
     Strength lens); the desk adds no statistic of its own. */
  function readingFor(rule, group, ctx, metricsWrap, scale) {
    var reading = { value: null, unit: null, label: null, source: null, token: null, reason: null,
      formula: null, window: null, version: null, metricKey: null, availability: null,
      reducerMetricKey: null, matched: null, priorSession: null, currentMedian: null, priorMedian: null,
      quantiles: null, summary: null, rawValue: null, reconcile: null, availabilityPlain: null };
    var wrap = metricsWrap && metricsWrap.available ? metricsWrap : null;
    var rvm = rule.reducerKey !== null && wrap && isPlain(wrap.metrics[rule.reducerKey]) ? wrap.metrics[rule.reducerKey] : null;
    var decimals = decimalsFor(ctx, rule.reducerKey);
    var i = 0;

    if (rule.reading === "declared-group-median") {
      /* the pack's own declared group median: rendered exactly as before the reducers landed */
      var declared = numberOrNull(group[rule.valueField]);
      var desc = ctx && ctx.domain && typeof ctx.domain.metricDescriptor === "function"
        ? ctx.domain.metricDescriptor("rs63_pp") : null;
      reading.value = declared;
      reading.unit = desc && textOf(desc.unit) !== null ? textOf(desc.unit) : null;
      reading.label = (desc && textOf(desc.label) !== null ? textOf(desc.label) : "Relative strength 63D") +
        " \u2014 group median";
      reading.source = "the pack declares this group median for its covered groups";
      reading.token = group.provenance && textOf(group.provenance[rule.valueField]) !== null
        ? textOf(group.provenance[rule.valueField]) : null;
      if (reading.value === null) {
        reading.reason = "the pack declares no group median for this group";
      }
      /* reconciliation (disclosure only): the desk keeps the pack's number either way */
      if (!wrap) {
        reading.reconcile = { metricKey: rule.reducerKey, declared: declared, reduced: null, availability: null,
          agree: null, reason: metricsWrap && metricsWrap.reason ? metricsWrap.reason : REDUCER_ABSENT_REASON };
      } else {
        var reduced = rvm ? numberOrNull(rvm.value) : null;
        var agrees = reduced !== null && declared !== null ? reduced === declared : null;
        reading.reconcile = {
          metricKey: rule.reducerKey, declared: declared, reduced: reduced,
          availability: rvm ? textOf(rvm.availability) : null, agree: agrees,
          reason: rvm === null
            ? "the declared reducer returned no group median for this group, so the two readings cannot be reconciled"
            : (declared === null
              ? "the pack declares no group median for this group to reconcile against the reduced reading"
              : (agrees === true ? null
                : "the pack's declared group median (" + String(declared) + ") and the declared reducer's median (" +
                  String(reduced) + ") disagree: the desk shows the pack's own declared value and never substitutes the reduced one"))
        };
      }
      return reading;
    }

    if (rule.reading === "group-coverage") {
      /* the value itself is filled in by groupVM once the counted records are known */
      reading.label = "Coverage \u2014 names carrying the declared strength reading";
      reading.source = "counted on the desk from the pack's declared names (no value is estimated)";
      return reading;
    }

    /* every other lens reads one declared reducer metric */
    reading.reducerMetricKey = rule.reducerKey;
    reading.metricKey = rule.reducerKey;
    if (!rvm) {
      reading.reason = metricsWrap && metricsWrap.reason ? metricsWrap.reason : REDUCER_ABSENT_REASON;
      reading.label = rule.label + " \u2014 declared reducer";
      return reading;
    }
    reading.label = textOf(rvm.label) !== null ? textOf(rvm.label) : rule.label;
    reading.formula = textOf(rvm.formula);
    reading.window = textOf(rvm.window);
    reading.version = textOf(rvm.version);
    reading.availability = textOf(rvm.availability);
    reading.availabilityPlain = plainAvailability(rvm.availability);
    reading.unit = scale && textOf(scale.unit) !== null ? textOf(scale.unit) : textOf(rvm.unit);
    reading.source = "the declared reducer over the frozen session pack";
    reading.rawValue = typeof rvm.value === "number" ? rvm.value : null;

    if (rule.reading === "reducer-blocked") {
      /* a reducer the frozen pack cannot feed: unavailable, with the reducer's EXACT reason */
      reading.value = null;
      reading.reason = textOf(rvm.reason) !== null ? textOf(rvm.reason)
        : (rule.reason === undefined ? "no group reading is declared for this lens" : rule.reason);
      return reading;
    }

    if (rule.reading === "reducer-distribution") {
      var sorted = Array.isArray(rvm.value) ? rvm.value.slice() : [];
      var q = isPlain(rvm.quantiles) ? rvm.quantiles : null;
      if (!q || !sorted.length) {
        reading.reason = textOf(rvm.reason) !== null ? textOf(rvm.reason) : "the declared distribution carries no reading for this group";
        return reading;
      }
      var disp = { min: displayValue(q.min, decimals), p25: displayValue(q.p25, decimals),
        median: displayValue(q.median, decimals), p75: displayValue(q.p75, decimals), max: displayValue(q.max, decimals) };
      reading.quantiles = disp;
      reading.values = sorted.map(function (v) { return displayValue(v, decimals); });
      reading.value = disp.median;
      reading.rawValue = typeof q.median === "number" ? q.median : null;
      reading.count = sorted.length;
      reading.summary = "declared distribution over " + String(sorted.length) + " declared names: min " + String(disp.min) +
        " \u00b7 p25 " + String(disp.p25) + " \u00b7 median " + String(disp.median) + " \u00b7 p75 " + String(disp.p75) +
        " \u00b7 max " + String(disp.max);
      return reading;
    }

    /* 'reducer-metric': one scalar reading out of the reducers */
    if (typeof rvm.value !== "number") {
      reading.value = null;
      reading.reason = textOf(rvm.reason) !== null ? textOf(rvm.reason) : "the declared reducer carries no reading for this group";
      return reading;
    }
    reading.value = displayValue(rvm.value, decimals);
    reading.matched = numberOrNull(rvm.eligible);
    reading.priorSession = textOf(rvm.priorSession);
    reading.currentMedian = displayValue(rvm.currentMedian, decimals);
    reading.priorMedian = displayValue(rvm.priorMedian, decimals);
    reading.reason = null;
    return reading;
  }

  function groupVM(payload, payloadAdapter, domain, group, kind, parentId, lensId, rule, ctx) {
    var members = Array.isArray(group.members) ? group.members.slice() : [];
    var artifacts = artifactsOf(ctx);
    var colourScale = scaleFor(artifacts, rule === null ? null : rule.metricKey);
    var metricsWrap = groupMetricsFor(payload, payloadAdapter, group, ctx);
    var reading = readingFor(rule, group, ctx, metricsWrap, colourScale);
    var declaredCount = numberOrNull(group.member_count);
    var countedTotal = declaredCount === null ? (members.length > 0 ? members.length : null) : declaredCount;
    var eligible, total, percent, coverageSource;
    var rvmForCounts = isReducerRule(rule) && metricsWrap.available && rule.reducerKey !== null &&
      isPlain(metricsWrap.metrics[rule.reducerKey]) ? metricsWrap.metrics[rule.reducerKey] : null;
    if (rvmForCounts) {
      /* the reducer's own counted records: eligible / total / coverage exactly as it declares them */
      eligible = rvmForCounts.eligible === undefined ? null : rvmForCounts.eligible;
      total = rvmForCounts.total === undefined || rvmForCounts.total === null ? countedTotal : rvmForCounts.total;
      percent = rvmForCounts.coverage === undefined ? null : rvmForCounts.coverage;
      coverageSource = "the declared reducer's own counted records";
    } else {
      eligible = countEligible(payload, payloadAdapter, members, rule === null ? null : rule.memberKey);
      total = countedTotal;
      percent = coveragePercent(eligible, total);
      coverageSource = "counted on the desk from the pack's declared names";
    }
    /* the Coverage lens renders the counted ratio itself (the same number the cover line prints) */
    if (rule !== null && rule.reading === "group-coverage") {
      reading.value = percent;
      reading.unit = "%";
      if (percent === null) {
        reading.reason = total === null
          ? "the pack declares no denominator for this group, so coverage stays unknown (never a zero)"
          : "no declared strength reading to carry, so coverage stays unknown (never a zero)";
      }
    }
    return {
      id: String(group.id),
      kind: kind,
      parentId: parentId,
      name: String(group.name),
      level: textOf(group.level),
      members: members,
      memberCount: total,
      eligible: eligible,
      coverage: percent,
      coverageSource: coverageSource,
      coverageReason: percent === null
        ? (total === null
          ? "the pack declares no denominator for this group \u2014 never a zero"
          : (textOf(rule === null ? null : rule.memberKey) === null
            /* the denominator IS declared; what is missing is the per-name reading this lens would
               count (design review F17) - "unknown denominator" would name the wrong side */
            ? "no per-name reading declared for this lens \u2014 never a zero"
            : "the pack declares no name to count in this group \u2014 never a zero"))
        : null,
      reading: reading,
      /* the group's declared metric set, exactly as the reducers returned it (one group at a time) */
      metrics: metricsWrap.metrics,
      metricsOrder: metricsWrap.order,
      metricsAvailable: metricsWrap.available,
      metricsReason: metricsWrap.reason,
      metricsAsOf: metricsWrap.asOf,
      detectors: detectorDisplayFor(payload, payloadAdapter, group, ctx, metricsWrap),
      provenance: group.provenance && isPlain(group.provenance) ? group.provenance : null,
      evidence: detectorEvidenceOf(payload, payloadAdapter, group),
      raw: "source file: design/prototype/rts_data.js \u00b7 path: territories[] / sub_territories[] \u00b7 declared id: " +
        String(group.id) + " \u00b7 declared member_count: " + String(group.member_count) +
        " \u00b7 declared median_rs63_pp: " + String(group.median_rs63_pp) +
        " \u00b7 declared richness: " + String(group.richness) + " \u00b7 members: " + members.join(", ")
    };
  }

  /* the group's declared metric set as display rows: one row per declared reducer metric, with the
     value the reducer returned (or the blank token), its availability AND its exact reason. This is
     the desk's disclosure of the blocked metrics: nothing is zero-filled and nothing is hidden. */
  function metricRowsOf(groupVMIn) {
    var wrap = groupVMIn && isPlain(groupVMIn.metrics) ? groupVMIn.metrics : null;
    if (!wrap) return [];
    var order = groupVMIn.metricsOrder && groupVMIn.metricsOrder.length ? groupVMIn.metricsOrder : Object.keys(wrap);
    var out = [];
    order.forEach(function (k) {
      var vm = wrap[k];
      if (!isPlain(vm)) return;
      var text;
      if (Array.isArray(vm.value)) {
        text = String(vm.value.length) + " declared readings (min " + String(vm.value[0]) + " \u00b7 max " +
          String(vm.value[vm.value.length - 1]) + ")";
      } else if (typeof vm.value === "number") {
        text = String(vm.value) + (textOf(vm.unit) === null ? "" : " " + String(vm.unit));
      } else {
        text = BLANK;
      }
      out.push({
        key: k,
        label: textOf(vm.label) === null ? k : textOf(vm.label),
        value: vm.value === undefined ? null : vm.value,
        unit: textOf(vm.unit),
        eligibility: textOf(vm.availability),
        eligibilityPlain: plainAvailability(vm.availability),
        reason: textOf(vm.reason),
        eligible: vm.eligible === undefined ? null : vm.eligible,
        total: vm.total === undefined ? null : vm.total,
        coverage: vm.coverage === undefined ? null : vm.coverage,
        printed: text
      });
    });
    return out;
  }
  /* every declared metric of this group that carries NO reading (used by the disclosure AND by the
     suite: a blocked metric is named with its exact reason, never rendered as a 0) */
  function unavailableReadings(groupVMIn) {
    return metricRowsOf(groupVMIn).filter(function (r) { return r.value === null || r.value === undefined; });
  }

  /* ---------------------------------------------------------------- the PROPOSED detector display
     DISPLAY-ONLY. HOT v0 / EMERGING v0 are PROPOSED / UNCALIBRATED configs: their coverage floor is
     not chosen or versioned, so NO categorical label is claimed, and this display never ranks,
     filters, rosters, sizes or acts on any group - it reports one group's own components and the
     near misses. Every sentence the reader sees here is this desk's own plain wording; the reducers'
     own sentences (`why`, the config's label reason, the source versions) stay in the closed raw
     drill so internal names never enter reading copy. */
  var STATE_PLAIN = {
    INSUFFICIENT_DATA: "not enough declared readings to decide yet",
    MIXED: "the conditions disagree with each other",
    COMPONENTS_ONLY: "the conditions agree with each other"
  };
  function detectorDisplayFor(payload, payloadAdapter, group, ctx, metricsWrapIn) {
    var out = { available: false, reason: REDUCER_ABSENT_REASON, proposed: true, status: "PROPOSED_UNCALIBRATED",
      labelsWithheld: true, groupId: isPlain(group) ? textOf(group.id) : null, groupName: isPlain(group) ? textOf(group.name) : null,
      asOf: null, detectors: [], labelReason: "no HOT or EMERGING label is claimed: the proposed detectors are not present in this bundle at all" };
    var analytics = analyticsOf(ctx);
    if (!analytics || typeof analytics.evaluateDetector !== "function") return out;
    var input = reducerInputFor(payload, payloadAdapter, group);
    if (!input) { out.reason = REDUCER_GROUP_ABSENT_REASON; return out; }
    /* the group's eight view models are computed ONCE per group (the caller hands its own wrap in) */
    var metricsWrap = metricsWrapIn && has(metricsWrapIn, "available") ? metricsWrapIn
      : groupMetricsFor(payload, payloadAdapter, group, ctx);
    var ids = Array.isArray(analytics.DETECTOR_IDS) && analytics.DETECTOR_IDS.length ? analytics.DETECTOR_IDS : DETECTOR_IDS;
    var detectors = [];
    ids.forEach(function (id) {
      var ev = null;
      try { ev = analytics.evaluateDetector(input, id); } catch (e) { ev = null; }
      if (!isPlain(ev) || !Array.isArray(ev.components)) return;
      var components = ev.components.map(function (c) {
        var vm = c.metricKey !== null && metricsWrap.available && isPlain(metricsWrap.metrics[c.metricKey])
          ? metricsWrap.metrics[c.metricKey] : null;
        var shown = displayValue(c.value, decimalsFor(ctx, c.metricKey));
        var holds = c.met === null ? "undecided" : (c.met ? "holds" : "fails");
        var reason = vm ? textOf(vm.reason) : (c.value === null || c.value === undefined ? metricsWrap.reason : null);
        var text = String(c.label) + " " + (c.op === null ? "" : String(c.op) + " " + String(c.cutoff) + ": ") +
          (c.value === null || c.value === undefined
            ? "no declared reading for this group - undecided"
            : "observed " + String(shown) + (textOf(c.unit) === null ? "" : " " + String(c.unit)) + " - " + holds +
              (holds === "fails" && isPlain(c) && typeof c.shortfall === "number" ? ", short by " + String(displayValue(c.shortfall, decimalsFor(ctx, c.metricKey))) + " " + String(c.unit) : ""));
        if (reason !== null && (c.value === null || c.value === undefined)) text = text + " \u00b7 " + reason;
        return {
          key: c.key, label: c.label, metricKey: c.metricKey, op: c.op, cutoff: c.cutoff,
          value: c.value === undefined ? null : c.value, valueDisplayed: shown, unit: c.unit,
          met: c.met === undefined ? null : c.met, holds: holds, shortfall: c.shortfall === undefined ? null : c.shortfall,
          reason: reason, note: c.note === undefined ? null : c.note, text: text
        };
      });
      var nearMisses = Array.isArray(ev.nearMisses) ? ev.nearMisses.map(function (n) {
        /* the reducers' near misses name the condition but not always the metric: the component the
           condition came from carries it, so the display precision is resolved through that key */
        var metricKey = n.metricKey === undefined || n.metricKey === null ? null : n.metricKey;
        if (metricKey === null && n.key !== null && n.key !== undefined) {
          var from = ev.components.filter(function (c) { return c.key === n.key; })[0] || null;
          metricKey = from ? from.metricKey : null;
        }
        var dec = decimalsFor(ctx, metricKey);
        var shownValue = displayValue(n.value, dec);
        var shownShort = displayValue(n.shortfall, dec);
        var unit = textOf(n.unit) === null ? "" : " " + String(n.unit);
        return { key: n.key, label: n.label, metricKey: metricKey,
          value: n.value === undefined ? null : n.value, valueDisplayed: shownValue,
          cutoff: n.cutoff, op: n.op, unit: n.unit, shortfall: n.shortfall === undefined ? null : n.shortfall,
          /* this desk's own sentence (the reducer's wording is kept in the closed raw drill): the
             observed value and the shortfall are printed at the declared display precision, so a
             binary-arithmetic tail (0.30000000000000004) never reaches reading copy */
          text: (n.value === null || n.value === undefined
            ? String(n.label) + " has no declared reading for this group"
            : String(n.label) + " is " + String(shownValue) + unit + " and needs " + String(n.op) + " " + String(n.cutoff) +
              " \u2014 short by " + String(shownShort) + unit),
          reducerText: textOf(n.text) };
      }) : [];
      var state = textOf(ev.state);
      detectors.push({
        /* what the reader sees is the DECLARED config id (HOT-v0 / EMERGING-v0); the evaluator's own
           key (HOT / EMERGING) is kept beside it for traceability */
        detectorId: textOf(ev.configId) !== null ? textOf(ev.configId) : textOf(ev.detectorId),
        detectorKey: textOf(ev.detectorId),
        configId: textOf(ev.configId), configVersion: textOf(ev.configVersion),
        status: textOf(ev.status), state: state,
        stateText: (has(STATE_PLAIN, state === null ? "" : state) ? STATE_PLAIN[state] : "state not declared") +
          " \u00b7 " + String(ev.heldCount) + " of " + String(components.length) + " conditions hold",
        components: components, nearMisses: nearMisses,
        heldCount: ev.heldCount, failedCount: ev.failedCount, undecidedCount: ev.undecidedCount,
        componentCount: components.length,
        /* the categorical label is ALWAYS null here: the config is not promoted and no floor is declared */
        label: ev.label === undefined ? null : ev.label,
        labelsWithheld: ev.label === null || ev.label === undefined,
        labelReason: "No HOT or EMERGING label is claimed for this industry: the coverage floor that would gate a label has " +
          "not been chosen or versioned yet, so these components stand alone.",
        configLabelReason: textOf(ev.labelReason),
        coverageFloor: ev.coverageFloor === undefined ? null : ev.coverageFloor,
        coverageFloorReason: textOf(ev.coverageFloorReason),
        cohortBasis: textOf(ev.cohortBasis), cutoffSource: textOf(ev.cutoffSource),
        why: textOf(ev.why), boundary: textOf(ev.boundary),
        sourceVersions: isPlain(ev.sourceVersions) ? ev.sourceVersions : null,
        asOf: textOf(ev.asOf), groupId: textOf(ev.groupId)
      });
    });
    out.detectors = detectors;
    out.available = detectors.length > 0;
    out.reason = detectors.length > 0 ? null : REDUCER_GROUP_ABSENT_REASON;
    out.asOf = detectors.length ? detectors[0].asOf : null;
    out.labelReason = detectors.length
      ? detectors[0].labelReason
      : "no HOT or EMERGING label is claimed: the declared reducers returned no detector evaluation for this group";
    return out;
  }

  /* the whole flat hero model: alphabetical industries, each with its declared sub-industries */
  function heroModel(payload, payloadAdapter, domain, lensId, ctx) {
    var rule = lensRule(lensId);
    var scope = ctx || {};
    if (!scope.domain && domain) scope.domain = domain;
    var territories = payloadAdapter && typeof payloadAdapter.territoriesOf === "function"
      ? payloadAdapter.territoriesOf(payload) : [];
    if (!rule || !territories.length) {
      return { lensId: lensId, rule: rule, groups: [], availability: territories.length ? "available" : "empty",
        reason: territories.length ? null : "the pack declares no covered industry in this bundle" };
    }
    var groups = territories.slice().sort(function (a, b) {
      var x = String(a.name).toLowerCase(), y = String(b.name).toLowerCase();
      return x < y ? -1 : (x > y ? 1 : 0);
    }).map(function (t) {
      var subs = (Array.isArray(t.sub_territories) ? t.sub_territories.slice() : []).sort(function (a, b) {
        var x = String(a.name).toLowerCase(), y = String(b.name).toLowerCase();
        return x < y ? -1 : (x > y ? 1 : 0);
      });
      return {
        group: groupVM(payload, payloadAdapter, domain, t, "industry", null, lensId, rule, scope),
        tiles: subs.map(function (s) { return groupVM(payload, payloadAdapter, domain, s, "sub-industry", String(t.id), lensId, rule, scope); })
      };
    });
    return { lensId: lensId, rule: rule, groups: groups, availability: "available", reason: null,
      metricsAvailable: groups.length ? groups[0].group.metricsAvailable : false,
      metricsReason: groups.length ? groups[0].group.metricsReason : REDUCER_ABSENT_REASON };
  }

  /* the payload's own coverage disclosure for the hero band: declared counts only, no arithmetic */
  function cohortDisclosure(payload, payloadAdapter) {
    var u = payloadAdapter && typeof payloadAdapter.universeOf === "function" ? payloadAdapter.universeOf(payload) : null;
    if (!u) {
      return { availability: "unavailable-policy",
        text: "the frozen pack is not present in this bundle, so the cohort coverage is not described",
        reason: "payload store RTS is not present in this bundle", covered: null, excluded: null };
    }
    var names = numberOrNull(u.symbols_in_cohort), namesOut = numberOrNull(u.symbols_excluded);
    var inds = numberOrNull(u.industries_covered), indsOut = numberOrNull(u.industries_excluded);
    return {
      availability: "available",
      covered: { industries: inds, names: names },
      excluded: { industries: indsOut, names: namesOut },
      /* the pack declares no industry-wide denominator for this cohort, so market coverage is
         reported as unknown - never as a percentage, never as 0 */
      marketCoverage: null,
      marketCoverageReason: "the pack declares no industry-wide denominator: " +
        String(namesOut) + " names are excluded without an industry attribution, so market coverage stays unknown",
      text: "Coverage of this pack: " + String(inds) + " industries covered \u00b7 " + String(indsOut) +
        " industries excluded \u00b7 " + String(names) + " names in the cohort \u00b7 " + String(namesOut) +
        " names excluded \u00b7 market-wide coverage is not shown (" +
        "the pack declares no industry-wide denominator, so coverage stays unknown \u2014 never a zero)",
      basis: textOf(u.basis)
    };
  }

  /* the raw drill for one group (paths and store names live behind the closed disclosure) */
  function groupRaw(group, payloadAdapter, lensId) {
    return "source file: design/prototype/rts_data.js \u00b7 path: " + (group.parentId === null ? "territories[]" : "territories[].sub_territories[]") +
      " \u00b7 declared id: " + group.id + " \u00b7 declared members: " + group.members.join(", ") +
      " \u00b7 declared member_count: " + String(group.memberCount) + " \u00b7 declared provenance tokens: " +
      JSON.stringify(group.provenance) + " \u00b7 lens: " + String(lensId) + " \u00b7 declared richness: " +
      String(group.evidence.declaredRichness) + " \u00b7 declared formula: " + String(group.evidence.declaredFormula) +
      " \u00b7 per-name readings are read through design/desk_v2/adapters/payload_adapter.js (units[] and the raw-RMV store)" +
      " \u00b7 group readings are read through design/desk_v2/modules/analytics_reducers.js (window.DeskV2Analytics.groupMetrics)";
  }

  return {
    VERSION: VERSION,
    ATTRIBUTION_ID: "attr-satmaps-desk-v2-heat-flat-hero-20260921",
    SCALE_MISSING_REASON: SCALE_MISSING_REASON,
    SCALE_SOURCE: SCALE_SOURCE,
    BLANK: BLANK,
    REDUCER_ABSENT_REASON: REDUCER_ABSENT_REASON,
    REDUCER_GROUP_ABSENT_REASON: REDUCER_GROUP_ABSENT_REASON,
    REDUCER_KEYS: REDUCER_KEYS,
    LENS_READINGS: LENS_READINGS,
    LENS_IDS: LENS_IDS,
    lensRule: lensRule,
    isReducerRule: isReducerRule,
    scaleFor: scaleFor,
    scaleNote: scaleNote,
    scaleLive: scaleLive,
    fillIndexFor: fillIndexFor,
    inkKindFor: inkKindFor,
    hexBytes: hexBytes,
    coveragePercent: coveragePercent,
    displayValue: displayValue,
    decimalsFor: decimalsFor,
    tileColour: tileColour,
    memberReading: memberReading,
    priorReadingOf: priorReadingOf,
    countEligible: countEligible,
    detectorEvidenceOf: detectorEvidenceOf,
    reducerInputFor: reducerInputFor,
    groupMetricsFor: groupMetricsFor,
    metricRowsOf: metricRowsOf,
    unavailableReadings: unavailableReadings,
    detectorDisplayFor: detectorDisplayFor,
    heroModel: heroModel,
    groupVM: groupVM,
    groupRaw: groupRaw,
    cohortDisclosure: cohortDisclosure
  };
});
