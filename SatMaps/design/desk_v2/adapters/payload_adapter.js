"use strict";
/**
 * adapters/payload_adapter.js - Desk v2 audited payload boundary (build-graph node
 * PRESENTATION_ADAPTER, SPEC section 6 "Metric/provenance schema and renderer boundaries").
 *
 * This is the ONLY v2 module that touches payload globals. The five audited payload stores are
 * consumed as DATA: `window.RTS` (frozen cohort payload), `RTS_METRICS`, `RTS_HISTORIES`,
 * `RTS_OHLC`, `RTS_EVENTS`. Nothing is computed, derived, smoothed, rounded, zero-filled or
 * invented here:
 *
 *   - `value` is the payload leaf itself (nullable); a null stays null.
 *   - `formula` / `window` are the payload's own declarations or null. A metric whose formula or
 *     window the payload does not declare renders them as an em dash and names the absence in
 *     `reason` - no formula is authored by the presentation layer.
 *   - `provenance` is the payload's declared provenance token ('real'/'derived'/'calibrated'/
 *     'fixture'/'unavailable').
 *   - `cohort` reports the declared source cohort (universe.symbols_in_cohort + basis).
 *     `eligible` and `coverage` stay null unless the payload declares them - never 0.
 *   - `asOf`, `source`, `version` are declared store fields (session/asof, store:path, schema
 *     version or attribution id).
 *
 * availability vocabulary (SPEC 4.3 states, applied to a metric value):
 *   'unavailable-policy' - the payload store is not present in this bundle,
 *   'empty'              - the store is present but carries no record for the entity,
 *   'missing'            - the payload leaf is null/absent (reason = the source's own reason),
 *   'build-degraded'     - a value exists but the source/provenance/version declaration is absent,
 *   'available'          - a value exists and its source declarations exist.
 * `reason` is non-empty whenever the value is null or any declaration (formula/window/unit/
 * provenance/version) is absent.
 *
 * No formula, range, population, ranking or sort is produced here.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else { root.DeskV2 = root.DeskV2 || {}; root.DeskV2.PayloadAdapter = api; }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var SECTION6_KEYS = ["key", "label", "value", "unit", "formula", "window", "asOf", "source",
    "provenance", "availability", "reason", "cohort", "version"];
  var AVAILABILITY_STATES = ["available", "missing", "empty", "build-degraded", "unavailable-policy"];

  /* The audited payload stores. Each global is read once, as declared data. */
  var STORES = [
    { global: "RTS", file: "design/prototype/rts_data.js", role: "frozen 32-name cohort payload (NOT point-in-time)",
      attributionPath: "attribution_id", asofPath: "session", versionPath: "schema_version" },
    { global: "RTS_METRICS", file: "design/prototype/rts_metrics.js", role: "raw-RMV metrics store",
      attributionPath: "attribution_id", asofPath: "asof", versionPath: null },
    { global: "RTS_HISTORIES", file: "design/prototype/rts_histories.js", role: "raw-RMV history store",
      attributionPath: "attribution_id", asofPath: "asof", versionPath: null },
    { global: "RTS_OHLC", file: "design/prototype/rts_ohlc.js", role: "observed OHLC bars store",
      attributionPath: "attribution_id", asofPath: "asof", versionPath: null },
    { global: "RTS_EVENTS", file: "design/prototype/rts_events.js", role: "event store (E1)",
      attributionPath: "attribution_id", asofPath: "asof", versionPath: null }
  ];

  /* Declared metric registry: only fields the payload sources with a declared provenance appear
     here. `field` is a dotted path inside a payload record; the adapter reads it, it never
     computes it. `formulaPath` points at a proxy formula DECLARED BY THE PAYLOAD (all others stay
     null). `windowPath` points at a declared window object (none for per-unit fields). */
  var METRICS = [
    { key: "px", label: "Last price", unit: "INR", kind: "unit", field: "px",
      provenancePath: "provenance.px", formulaPath: null, windowPath: null },
    { key: "rs63_pp", label: "Relative strength 63D", unit: "percentile points (pp)", kind: "unit",
      field: "rs63_pp", provenancePath: "provenance.rs63_pp", formulaPath: null, windowPath: null },
    { key: "adtv_cr", label: "Average traded value", unit: "INR crore", kind: "unit", field: "adtv_cr",
      provenancePath: "provenance.adtv_cr", formulaPath: null, windowPath: null },
    { key: "base_hi", label: "Base high (pivot)", unit: "INR", kind: "unit", field: "base_hi",
      provenancePath: "provenance.base_hi", formulaPath: null, windowPath: null },
    { key: "hist_sessions", label: "History available", unit: "sessions", kind: "unit", field: "hist_sessions",
      provenancePath: "provenance.hist_sessions", formulaPath: null, windowPath: null },
    { key: "dist_pivot_pct", label: "Distance to pivot", unit: "percent", kind: "unit", field: "dist_pivot_pct",
      provenancePath: "provenance.dist_pivot_pct", formulaPath: null, windowPath: null },
    { key: "stop_pct", label: "Base low distance", unit: "percent", kind: "unit", field: "stop_pct",
      provenancePath: "provenance.stop_pct", formulaPath: null, windowPath: null },
    { key: "base_depth_pct", label: "Base depth", unit: "percent", kind: "unit", field: "base_depth_pct",
      provenancePath: "provenance.base_depth_pct", formulaPath: "proxy_formulas.base_depth_pct", windowPath: null },
    { key: "coil_proxy", label: "Coil proxy (tightness)", unit: "index 0-100", kind: "unit", field: "composites.coil",
      provenancePath: "provenance.coil_proxy", formulaPath: "proxy_formulas.coil", windowPath: null },
    { key: "accum_proxy", label: "Activity proxy", unit: "index 0-100", kind: "unit", field: "composites.accum",
      provenancePath: "provenance.accum_proxy", formulaPath: "proxy_formulas.accum", windowPath: null },
    { key: "thrust_proxy", label: "Thrust proxy", unit: "index 0-100", kind: "unit", field: "composites.thrust",
      provenancePath: "provenance.thrust_proxy", formulaPath: "proxy_formulas.thrust", windowPath: null }
  ];

  /* Store-level metrics (raw-RMV family). Read by declared date/session key, never recomputed. */
  var STORE_METRICS = [
    { key: "rmv", label: "Raw RMV (tightness)", unit: "index (raw)", kind: "store", store: "RTS_HISTORIES",
      access: "historiesDateArray", field: "rmv", provenancePath: null, formulaPath: null,
      windowPath: "RTS_METRICS.rmvWindow" },
    { key: "rmv_state", label: "RMV state", unit: "state label", kind: "store", store: "RTS_METRICS",
      access: "metricsDateMap", field: "state", provenancePath: null, formulaPath: null,
      windowPath: "RTS_METRICS.rmvWindow" }
  ];

  var DECLARED_COHORT_MODES = ["source-default"];
  var NOTHING_TO_INVENT = "the presentation layer declares no formula, window, range, population or rank of its own";

  /* ---------------------------------------------------------------- small pure helpers */
  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function at(obj, dotted) {
    if (!dotted) return undefined;
    var parts = dotted.split("."), cur = obj, i = 0;
    for (i = 0; i < parts.length; i++) {
      if (cur === null || cur === undefined) return undefined;
      cur = cur[parts[i]];
    }
    return cur;
  }
  function valueOrNull(v) { return v === undefined ? null : v; }

  /* ---------------------------------------------------------------- store reading */
  function readStores(scope) {
    var out = { records: [], stores: {} };
    STORES.forEach(function (decl) {
      var raw = scope && scope[decl.global] ? scope[decl.global] : null;
      var rec = {
        global: decl.global,
        file: decl.file,
        role: decl.role,
        present: isPlain(raw),
        attribution_id: isPlain(raw) ? valueOrNull(at(raw, decl.attributionPath)) : null,
        asof: isPlain(raw) ? valueOrNull(at(raw, decl.asofPath)) : null,
        version: isPlain(raw) ? valueOrNull(decl.versionPath ? at(raw, decl.versionPath) : at(raw, decl.attributionPath)) : null,
        raw: isPlain(raw) ? raw : null
      };
      out.records.push(rec);
      out.stores[decl.global] = rec;
    });
    out.legacyPresentationLoaded = scope
      ? ["__RTS_STATE", "__RTS_API", "RTS_ATLAS"].filter(function (g) { return !!scope[g]; }).length
      : 0;
    return out;
  }

  function recordOf(snapshot, global) {
    return snapshot && snapshot.stores ? snapshot.stores[global] || null : null;
  }
  function rawOf(snapshot, global) {
    var rec = recordOf(snapshot, global);
    return rec && rec.present ? rec.raw : null;
  }
  function asOf(snapshot, global) {
    var rec = recordOf(snapshot, global);
    return rec ? rec.asof : null;
  }
  function storeVersion(snapshot, global) {
    var rec = recordOf(snapshot, global);
    return rec ? rec.version : null;
  }
  function unitsOf(snapshot) {
    var rts = rawOf(snapshot, "RTS");
    return rts && Array.isArray(rts.units) ? rts.units : [];
  }
  function unitOf(snapshot, symbol) {
    var units = unitsOf(snapshot), i = 0;
    for (i = 0; i < units.length; i++) { if (units[i].symbol === symbol) return units[i]; }
    return null;
  }
  function territoriesOf(snapshot) {
    var rts = rawOf(snapshot, "RTS");
    return rts && Array.isArray(rts.territories) ? rts.territories : [];
  }
  function territoryOf(snapshot, id) {
    var t = territoriesOf(snapshot), i = 0;
    for (i = 0; i < t.length; i++) { if (t[i].id === id) return t[i]; }
    return null;
  }
  function universeOf(snapshot) {
    var rts = rawOf(snapshot, "RTS");
    return rts && isPlain(rts.universe) ? rts.universe : null;
  }
  function proxyFormulasOf(snapshot) {
    var rts = rawOf(snapshot, "RTS");
    return rts && isPlain(rts.proxy_formulas) ? rts.proxy_formulas : null;
  }
  function nullSemanticsOf(snapshot) {
    var rts = rawOf(snapshot, "RTS");
    return rts && isPlain(rts.null_semantics) ? rts.null_semantics : null;
  }
  function provenanceLegendOf(snapshot) {
    var rts = rawOf(snapshot, "RTS");
    return rts && isPlain(rts.provenance_legend) ? rts.provenance_legend : null;
  }

  /* Declared absence reasons: the payload's own per-symbol/per-field `unavailable` / `missing`
     tables. The adapter never composes a reason of its own when the source declares one. */
  function declaredAbsenceReason(snapshot, symbol, field) {
    var tables = [rawOf(snapshot, "RTS_EVENTS"), rawOf(snapshot, "RTS_OHLC"), rawOf(snapshot, "RTS_METRICS")];
    var i = 0, j = 0, rows, row;
    for (i = 0; i < tables.length; i++) {
      rows = tables[i] && Array.isArray(tables[i].unavailable) ? tables[i].unavailable
        : (tables[i] && Array.isArray(tables[i].missing) ? tables[i].missing : null);
      if (!rows) continue;
      for (j = 0; j < rows.length; j++) {
        row = rows[j];
        if (!isPlain(row) || typeof row.reason !== "string") continue;
        if (row.symbol === symbol && (row.field === field || row.field === symbol + "." + field)) return row.reason;
      }
    }
    return null;
  }

  function cohortFor(snapshot, eligibleDeclared) {
    var u = universeOf(snapshot);
    return {
      eligible: typeof eligibleDeclared === "number" ? eligibleDeclared : null,
      total: u && has(u, "symbols_in_cohort") ? valueOrNull(u.symbols_in_cohort) : null,
      /* coverage is null whenever the payload declares no denominator - never 0 */
      coverage: null,
      basis: u ? valueOrNull(u.basis) : null
    };
  }

  /* The analytic population. It is read from payload declarations and can only change when an
     explicitly declared, labelled cohort mode changes - display filters and lenses never do. */
  function sourceCohortPopulation(snapshot, mode) {
    var m = mode === null || mode === undefined ? "source-default" : mode;
    var declared = DECLARED_COHORT_MODES.indexOf(m) !== -1;
    var u = declared ? universeOf(snapshot) : null;
    var total = u && has(u, "symbols_in_cohort") && typeof u.symbols_in_cohort === "number" ? u.symbols_in_cohort : null;
    return {
      mode: m,
      basis: u ? valueOrNull(u.basis) : null,
      disclosure: u ? valueOrNull(u.disclosure) : null,
      eligible: null,
      total: total,
      coverage: null,
      availability: !declared ? "unavailable-policy"
        : (u && u.basis !== undefined && total !== null ? "available" : "build-degraded"),
      reason: !declared
        ? "cohort mode " + m + " is not declared by any payload source; no analytical population is fabricated"
        : (u && u.basis !== undefined && total !== null ? null
          : "the payload declares no source cohort for this mode; no analytical population is fabricated"),
      source: "rts_data:universe",
      basis_is_declared_only: true
    };
  }

  /* ---------------------------------------------------------------- declaration resolution */
  function declaredFormula(snapshot, def) {
    if (!def.formulaPath) return null;
    return valueOrNull(at(rawOf(snapshot, "RTS"), def.formulaPath));
  }
  function declaredWindow(snapshot, def) {
    if (!def.windowPath) return null;
    var parts = def.windowPath.split(".");
    var win = at(rawOf(snapshot, parts[0]), parts.slice(1).join("."));
    if (!isPlain(win)) return null;
    if (has(win, "sessions") && has(win, "first") && has(win, "last")) {
      return String(win.sessions) + " sessions (" + String(win.first) + ".." + String(win.last) + ")";
    }
    return null;
  }

  /* ---------------------------------------------------------------- value reading */
  function readUnitValue(snapshot, symbol, def) {
    var unit = unitOf(snapshot, symbol);
    if (!unit) return { entity: false, value: null, store: "RTS", path: "units[]." + def.field };
    return { entity: true, value: valueOrNull(at(unit, def.field)), store: "RTS", path: "units[]." + def.field };
  }
  function readStoreValue(snapshot, symbol, def) {
    var store = def.store;
    var raw = rawOf(snapshot, store);
    if (!raw) return { entity: true, value: null, store: store, path: def.field };
    if (def.access === "historiesDateArray") {
      var dates = Array.isArray(raw.dates) ? raw.dates : [];
      var hist = raw.symbols && raw.symbols[symbol] ? raw.symbols[symbol] : null;
      if (!hist) return { entity: false, value: null, store: store, path: "symbols." + symbol + "." + def.field };
      var idx = dates.indexOf(asOf(snapshot, store));
      if (idx === -1) {
        return { entity: true, value: null, store: store,
          path: "symbols." + symbol + "." + def.field,
          absentInput: "session " + asOf(snapshot, store) + " is not present in " + store + ".dates" };
      }
      var arr = hist[def.field];
      return { entity: true, value: valueOrNull(Array.isArray(arr) ? arr[idx] : undefined), store: store,
        path: "symbols." + symbol + "." + def.field + "[" + String(idx) + "] (declared date " + String(dates[idx]) + ")" };
    }
    /* metricsDateMap: declared {date: {v, state}} map keyed by the store's own as-of session */
    var sym = raw.symbols && raw.symbols[symbol] ? raw.symbols[symbol] : null;
    if (!sym) return { entity: false, value: null, store: store, path: "symbols." + symbol + "." + def.field };
    var byDate = sym.rmvByDate && sym.rmvByDate[asOf(snapshot, store)] ? sym.rmvByDate[asOf(snapshot, store)] : null;
    if (!byDate) {
      return { entity: true, value: null, store: store, path: "symbols." + symbol + ".rmvByDate." + asOf(snapshot, store),
        absentInput: "the declared as-of session is not present in " + store + ".symbols." + symbol + ".rmvByDate" };
    }
    return { entity: true, value: valueOrNull(byDate[def.field]), store: store,
      path: "symbols." + symbol + ".rmvByDate." + asOf(snapshot, store) + "." + def.field };
  }

  function reasonText(parts) {
    var kept = parts.filter(function (p) { return typeof p === "string" && p.length > 0; });
    return kept.length ? kept.join(" - ") : null;
  }

  /* The source address of a declaration: store name + the payload path that was read. A metric
     whose payload field name differs from its presentation key carries the key in the address. */
  function sourceLabel(rec, def, read) {
    var storeName = def.kind === "unit" ? "rts_data" : (rec ? String(rec.global).toLowerCase() : String(def.store).toLowerCase());
    var path = def.kind === "unit" ? "units[]." + def.field : read.path;
    var suffix = def.field === def.key ? "" : " (metric key " + def.key + ")";
    return storeName + ":" + path + suffix;
  }

  /* ---------------------------------------------------------------- the metric view model */
  function buildVM(snapshot, symbol, def) {
    var rec = recordOf(snapshot, def.kind === "unit" ? "RTS" : def.store);
    var storePresent = !!(rec && rec.present);
    var read = def.kind === "unit"
      ? (storePresent ? readUnitValue(snapshot, symbol, def) : { entity: true, value: null, store: "RTS", path: "units[]." + def.field })
      : readStoreValue(snapshot, symbol, def);
    var unitDeclared = def.unit !== null && def.unit !== undefined;
    var provenance = def.kind === "unit" && storePresent ? valueOrNull(at(unitOf(snapshot, symbol), def.provenancePath))
      : (def.provenancePath ? valueOrNull(at(rawOf(snapshot, def.store), def.provenancePath)) : null);
    var formula = storePresent ? declaredFormula(snapshot, def) : null;
    var win = storePresent ? declaredWindow(snapshot, def) : null;
    var version = storePresent ? storeVersion(snapshot, def.kind === "unit" ? "RTS" : def.store) : null;
    var source = sourceLabel(rec, def, read);

    var absent = [];
    if (formula === null) absent.push("formula");
    if (win === null) absent.push("window");
    if (!unitDeclared) absent.push("unit");
    if (provenance === null) absent.push("provenance");
    if (version === null) absent.push("version");

    var availability;
    var reason;
    if (!storePresent) {
      availability = "unavailable-policy";
      reason = "payload store " + (def.kind === "unit" ? "RTS" : def.store) + " (" + rec.file + ") is not present in this bundle";
    } else if (!read.entity) {
      availability = "empty";
      reason = "no record for " + symbol + " in " + (def.kind === "unit" ? "rts_data.units[]" : def.store) +
        "; nothing is substituted or zero-filled";
    } else if (read.value === null || read.value === undefined) {
      availability = "missing";
      var declaredReason = declaredAbsenceReason(snapshot, symbol, def.field.replace(/^ep\./, ""));
      reason = reasonText([declaredReason, read.absentInput,
        "value is null in " + (def.kind === "unit" ? "rts_data:" : "") + read.path + " at " + String(asOf(snapshot, def.kind === "unit" ? "RTS" : def.store))]);
    } else if (provenance === null || version === null) {
      availability = "build-degraded";
      reason = reasonText([absent.join(", ") + " not declared by the payload for " + def.key, NOTHING_TO_INVENT]);
    } else {
      availability = "available";
      reason = absent.length
        ? reasonText([absent.join(", ") + " not declared by the payload for " + def.key +
          "; rendered as an em dash", NOTHING_TO_INVENT])
        : null;
    }

    return {
      key: def.key,
      label: def.label,
      value: valueOrNull(read.value),
      unit: unitDeclared ? def.unit : null,
      formula: formula,
      window: win,
      asOf: storePresent ? asOf(snapshot, def.kind === "unit" ? "RTS" : def.store) : null,
      source: source,
      provenance: provenance,
      availability: availability,
      reason: reason,
      cohort: cohortFor(snapshot, undefined),
      version: version
    };
  }

  function unitMetricVMs(snapshot, symbol) {
    return METRICS.map(function (def) { return buildVM(snapshot, symbol, def); });
  }
  function storeMetricVMs(snapshot, symbol) {
    return STORE_METRICS.map(function (def) { return buildVM(snapshot, symbol, def); });
  }
  function metricVM(snapshot, symbol, key) {
    var all = METRICS.concat(STORE_METRICS).filter(function (d) { return d.key === key; });
    return all.length ? buildVM(snapshot, symbol, all[0]) : null;
  }
  /* Theme metric view models: the declared members of a theme, no group statistic is computed. */
  function themeMetricVMs(snapshot, themeId) {
    var t = territoryOf(snapshot, themeId);
    if (!t) return null;
    return { members: Array.isArray(t.members) ? t.members.slice() : [],
      membersDeclared: valueOrNull(t.member_count),
      metrics: {}, cohort: cohortFor(snapshot, undefined) };
  }

  return {
    SECTION6_KEYS: SECTION6_KEYS,
    AVAILABILITY_STATES: AVAILABILITY_STATES,
    DECLARED_COHORT_MODES: DECLARED_COHORT_MODES,
    STORES: STORES,
    METRICS: METRICS,
    STORE_METRICS: STORE_METRICS,
    NOTHING_TO_INVENT: NOTHING_TO_INVENT,
    readStores: readStores,
    recordOf: recordOf,
    rawOf: rawOf,
    unitsOf: unitsOf,
    unitOf: unitOf,
    territoriesOf: territoriesOf,
    territoryOf: territoryOf,
    universeOf: universeOf,
    proxyFormulasOf: proxyFormulasOf,
    nullSemanticsOf: nullSemanticsOf,
    provenanceLegendOf: provenanceLegendOf,
    declaredAbsenceReason: declaredAbsenceReason,
    cohortFor: cohortFor,
    sourceCohortPopulation: sourceCohortPopulation,
    metricVM: metricVM,
    unitMetricVMs: unitMetricVMs,
    storeMetricVMs: storeMetricVMs,
    themeMetricVMs: themeMetricVMs
  };
});
