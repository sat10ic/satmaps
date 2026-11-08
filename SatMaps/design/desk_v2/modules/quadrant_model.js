"use strict";
/**
 * modules/quadrant_model.js - Desk v2 pure DISPLAY model for the raw tightness/activity quadrant
 * (build-graph node QUADRANT_SEMANTICS; SPEC section 5 "Quadrant - raw tightness/activity scatter",
 * section 4.2 shared interaction, section 2 evidence/ranking contracts, section 6 renderer
 * boundaries).
 *
 * What this module is, and nothing else:
 *   - it reads TWO declared per-name readings and reports them as declared:
 *       x = the raw `rmv` leaf of the raw-RMV history store at that store's own as-of session
 *           (through design/desk_v2/adapters/payload_adapter.js, metric key `rmv`);
 *       y = the declared `rvol20` ratio leaf of the frozen pack's per-name record.
 *     Nothing is smoothed, bucketed, interpolated, scaled or filled in. A reading the pack does not
 *     declare stays null and carries the source's own exact reason.
 *   - the x axis is REVERSED for display (higher contraction to the right) and the y axis is not;
 *     both directions are stated in the returned axis declarations.
 *   - the axis DOMAIN is the ACTUAL available domain of the plotted cohort: the smallest and
 *     largest declared reading among the names that carry both coordinates. It is reported verbatim
 *     (no rounding of the ends) and the visible range line is built from those two numbers. No
 *     invented boundary, no percentile, no rescaling, no substitution of a default range.
 *   - a name that carries only one of the two readings is NEVER plotted: it is returned in
 *     `unplaced` with its metric-specific exact reason(s), so the surface can list it and say why.
 *   - trails are reported UNAVAILABLE with the declared checks behind that verdict (the frozen pack
 *     is not a point-in-time universe and declares no session control), and the research-guide
 *     state is reported as "nothing to draw" (no ledger-bound split threshold is declared to this
 *     bundle). Neither has a rendering path here: there is no trail geometry and no guide geometry
 *     in this module at all.
 *   - the plot geometry (fractions, percentages, tick and label coordinates) is computed HERE, in a
 *     fixed viewBox, because views/ must stay arithmetic-free (tests/test_v2_structure.cjs section 4).
 *     The module stays inside the declared geometry allowlist (Math.round/max/min/floor/ceil/abs),
 *     authors no formula, uses no clock and no randomness: two calls over the same snapshot return
 *     byte-identical output.
 *
 * UMD: loaded as a plain browser script by the v2 builder (root.DeskV2.QuadrantModel) and required
 * directly by design/desk_v2/tests/test_quadrant_semantics.cjs. DOM-free.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else { root.DeskV2 = root.DeskV2 || {}; root.DeskV2.QuadrantModel = api; }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var VERSION = "desk_v2.quadrant-model.v1";
  var ATTRIBUTION_ID = "attr-satmaps-desk-v2-quadrant-semantics-20260921";

  /* the fixed drawing box: one viewBox for the grid, the ticks and the point layer, so a percentage
     of the plot box means the same thing in the svg and in the DOM point layer above it. */
  var VB = { w: 960, h: 560, padLeft: 72, padRight: 32, padTop: 36, padBottom: 72, tickCount: 5 };

  /* ---------------------------------------------------------------- the two declared axes
     Each axis states definition, unit, domain, direction and source/session. `metricKey` is the
     payload key the reading is read by; `key` is the SPEC 4.1 quadrant axis id. */
  var AXIS_X = {
    id: "x",
    key: "rmv_raw",
    metricKey: "rmv",
    label: "Raw RMV (tightness)",
    definition: "Raw RMV (range-move value) - the raw tightness reading the history store declares for " +
      "this name at the session. It is a raw index: not a return, and not a position in any list.",
    direction: "reversed - higher contraction is plotted further right (a higher raw RMV sits right)",
    reversed: true,
    sourcePlain: "the raw-RMV history store (the frozen session pack)",
    store: "RTS_HISTORIES"
  };
  var AXIS_Y = {
    id: "y",
    key: "rvol20",
    metricKey: "rvol20",
    label: "Activity ratio (rvol20)",
    definition: "rvol20 - the activity reading the frozen pack declares per name. The pack's own declared " +
      "activity-proxy formula reads it directly (100 * min(rvol20, 3) / 3, \"activity proxy over real " +
      "rvol20\"). Activity is a participation proxy - never buyer identity or intent.",
    direction: "not reversed - a higher activity ratio is plotted higher",
    reversed: false,
    sourcePlain: "the frozen session pack, declared per name",
    store: "RTS"
  };

  /* the readings a trail would need, and what a trail is allowed to require (SPEC quadrant element) */
  var TRAIL_RULE = {
    conditions: [
      "point-in-time history exists for every plotted observation",
      "the session control is explicit",
      "no future date is included"
    ]
  };

  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function textOf(v) { return v === null || v === undefined ? null : String(v); }
  function numberOrNull(v) { return typeof v === "number" && isFinite(v) ? v : null; }
  function has(v, k) { return !!v && Object.prototype.hasOwnProperty.call(v, k); }

  /* deterministic display numbers: 2 decimals, never exponential, never -0 (same discipline as the
     chart module - formatting only, the raw value is reported separately) */
  function round2(v) { return Math.round(v * 100) / 100; }
  function tickText(v) { var x = round2(v); return String(x === 0 ? 0 : x); }

  /* ---------------------------------------------------------------- reading one coordinate */
  function readingX(payload, payloadAdapter, symbol) {
    var vm = payloadAdapter && typeof payloadAdapter.metricVM === "function"
      ? payloadAdapter.metricVM(payload, symbol, AXIS_X.metricKey) : null;
    if (!vm) {
      return { axis: "x", symbol: symbol, key: AXIS_X.key, label: AXIS_X.label, value: null,
        unit: "index (raw)", availability: "unavailable-policy",
        reason: "the raw tightness reading is not declared by this bundle (the audited payload adapter " +
          "is missing or declares no " + AXIS_X.metricKey + " reading)",
        source: null, sourcePath: null, session: null, window: null, provenance: null };
    }
    return {
      axis: "x", symbol: symbol, key: AXIS_X.key, label: textOf(vm.label) || AXIS_X.label,
      value: numberOrNull(vm.value), unit: textOf(vm.unit), availability: textOf(vm.availability),
      reason: textOf(vm.reason), source: textOf(vm.source), sourcePath: textOf(vm.source),
      session: textOf(vm.asOf), window: textOf(vm.window), provenance: textOf(vm.provenance)
    };
  }

  function readingY(payload, payloadAdapter, symbol) {
    var unit = payloadAdapter && typeof payloadAdapter.unitOf === "function"
      ? payloadAdapter.unitOf(payload, symbol) : null;
    var rts = payloadAdapter && typeof payloadAdapter.rawOf === "function"
      ? payloadAdapter.rawOf(payload, "RTS") : null;
    var session = null;
    var rec = payloadAdapter && typeof payloadAdapter.recordOf === "function"
      ? payloadAdapter.recordOf(payload, "RTS") : null;
    if (rec) session = textOf(rec.asof);
    var raw = unit ? unit[AXIS_Y.metricKey] : undefined;
    var declared = has(unit || {}, AXIS_Y.metricKey) && raw !== undefined && raw !== null;
    var out = {
      axis: "y", symbol: symbol, key: AXIS_Y.key, label: AXIS_Y.label, value: null,
      unit: "ratio - the pack declares a bare ratio number and no unit string for this field",
      availability: "unavailable-policy", reason: null, source: AXIS_Y.sourcePlain,
      sourcePath: "design/prototype/rts_data.js - path: units[].symbol = " + symbol +
        " - field: " + AXIS_Y.metricKey,
      session: session, window: null, provenance: null
    };
    if (!rts) {
      out.reason = "the frozen session pack is not present in this bundle, so no activity reading exists";
      return out;
    }
    if (!unit) {
      out.availability = "empty";
      out.reason = "the frozen pack declares no record for " + symbol + ", so no activity reading exists " +
        "(nothing is substituted)";
      return out;
    }
    if (!declared) {
      out.availability = "missing";
      var own = payloadAdapter && typeof payloadAdapter.declaredAbsenceReason === "function"
        ? textOf(payloadAdapter.declaredAbsenceReason(payload, symbol, AXIS_Y.metricKey)) : null;
      out.reason = (own === null
        ? "the frozen pack declares no " + AXIS_Y.metricKey + " reading for " + symbol +
          " at the frozen session"
        : own + " - the frozen pack declares no " + AXIS_Y.metricKey + " reading for " + symbol);
      return out;
    }
    if (typeof raw !== "number" || !isFinite(raw)) {
      out.availability = "missing";
      out.reason = "the declared " + AXIS_Y.metricKey + " reading for " + symbol + " is not a number (" +
        JSON.stringify(raw) + "); it is never coerced to one";
      return out;
    }
    /* the value exists but the pack declares no formula, window or provenance token for this field:
       the reading is reported as declared and nothing more is claimed for it */
    out.value = raw;
    out.availability = "build-degraded";
    out.reason = "the frozen pack declares the reading but no formula, window or source token for " +
      AXIS_Y.metricKey + " - the reading is shown as declared and nothing more is claimed for it";
    return out;
  }

  /* the declared source cohort of the pack: one entry per declared name, alphabetical (SPEC 2:
     new visual order is alphabetical or source-declared only - never a computed ranking) */
  function cohortSymbols(payload, payloadAdapter) {
    var units = payloadAdapter && typeof payloadAdapter.unitsOf === "function"
      ? payloadAdapter.unitsOf(payload) : [];
    var seen = {}, out = [], i = 0;
    for (i = 0; i < units.length; i++) {
      var sym = textOf(units[i] && units[i].symbol);
      if (sym === null || seen[sym]) continue;
      seen[sym] = true;
      out.push(sym);
    }
    out.sort(function (a, b) { return a < b ? -1 : (a > b ? 1 : 0); });
    return out;
  }

  /* ---------------------------------------------------------------- domain + geometry */
  function domainOf(values, axisId, label) {
    var min = null, max = null, i = 0;
    for (i = 0; i < values.length; i++) {
      var v = values[i];
      if (typeof v !== "number") continue;
      if (min === null || v < min) min = v;
      if (max === null || v > max) max = v;
    }
    var single = min !== null && max !== null && min === max;
    return {
      axis: axisId, label: label, min: min, max: max, single: single, count: values.length,
      text: min === null ? null : tickText(min) + " - " + tickText(max),
      note: min === null
        ? "no declared reading exists for this axis in the plotted cohort, so no range is claimed"
        : (single
          ? "every plotted name declares the same single value (" + tickText(min) + ") for this axis, " +
            "so the points sit on one line; the range is neither widened nor rescaled"
          : null)
    };
  }

  /* the reversed/straight position of a value inside the plot box, as a percentage of the box */
  function pctOf(value, dom, reversed) {
    if (typeof value !== "number" || dom.min === null) return null;
    if (dom.single) return 50;
    var t = (value - dom.min) / (dom.max - dom.min);
    if (reversed) t = 1 - t;
    if (t < 0) t = 0;
    if (t > 1) t = 1;
    return round2(t * 100);
  }

  /* a value's coordinate inside the drawing box (viewBox units), used for the grid and the labels */
  function vbX(pct) {
    var plotW = VB.w - VB.padLeft - VB.padRight;
    return round2(VB.padLeft + (pct / 100) * plotW);
  }
  function vbY(pct) {
    var plotH = VB.h - VB.padTop - VB.padBottom;
    /* y runs upward: 100% of the reading is the TOP of the plot box */
    return round2(VB.padTop + (1 - pct / 100) * plotH);
  }
  /* the DOM point layer is positioned in percentages of the whole box, so the svg and the layer
     agree without the view doing any arithmetic */
  function leftPctFor(pct) { return round2((vbX(pct) / VB.w) * 100); }
  function topPctFor(pct) { return round2((vbY(pct) / VB.h) * 100); }

  function ticksOf(dom, reversed, axisId) {
    var out = [], i = 0, n = VB.tickCount;
    if (dom.min === null) return out;
    for (i = 0; i < n; i++) {
      var t = n === 1 ? 0 : i / (n - 1);
      var value = dom.single ? dom.min : dom.min + (dom.max - dom.min) * t;
      var readingPct = dom.single ? 50 : (reversed ? 100 - t * 100 : t * 100);
      var pos = axisId === "x" ? vbX(readingPct) : vbY(readingPct);
      out.push({
        value: value, text: tickText(value), pos: pos, at: tickText(value),
        line: axisId === "x"
          ? { x1: pos, y1: VB.padTop, x2: pos, y2: VB.h - VB.padBottom }
          : { x1: VB.padLeft, y1: pos, x2: VB.w - VB.padRight, y2: pos },
        label: axisId === "x"
          ? { x: pos, y: VB.h - VB.padBottom + 22, anchor: "middle" }
          : { x: VB.padLeft - 10, y: pos + 5, anchor: "end" }
      });
    }
    return out;
  }

  /* ---------------------------------------------------------------- trails and guides
     Trails stay UNAVAILABLE unless the rule's three conditions all hold, and the reported checks are
     counts of DECLARED rows only. Nothing here builds trail geometry: a trail has no rendering path
     in this slice. */
  function trailAvailability(payload, payloadAdapter, plottedSymbols, domain) {
    var hist = payloadAdapter && typeof payloadAdapter.rawOf === "function"
      ? payloadAdapter.rawOf(payload, "RTS_HISTORIES") : null;
    var histRec = payloadAdapter && typeof payloadAdapter.recordOf === "function"
      ? payloadAdapter.recordOf(payload, "RTS_HISTORIES") : null;
    var asof = histRec ? textOf(histRec.asof) : null;
    var dates = hist && Array.isArray(hist.dates) ? hist.dates : null;
    var xSeries = 0, ySeries = 0, future = 0, i = 0;
    for (i = 0; i < plottedSymbols.length; i++) {
      var sym = plottedSymbols[i];
      var h = hist && isPlain(hist.symbols) ? hist.symbols[sym] : null;
      if (h && Array.isArray(h.rmv) && h.rmv.length > 0 && dates && asof !== null && dates.indexOf(asof) !== -1) {
        xSeries = xSeries + 1;
      }
      var unit = payloadAdapter && typeof payloadAdapter.unitOf === "function"
        ? payloadAdapter.unitOf(payload, sym) : null;
      var replay = unit && Array.isArray(unit.replay) ? unit.replay : null;
      if (replay && replay.length >= 2) {
        var complete = true, k = 0;
        for (k = 0; k < replay.length; k++) {
          var row = replay[k];
          if (!row || typeof row[AXIS_Y.metricKey] !== "number" || typeof row.session !== "string") { complete = false; }
          if (row && typeof row.session === "string" && asof !== null && row.session > asof) { future = future + 1; }
        }
        if (complete) ySeries = ySeries + 1;
      }
    }
    var strip = domain && typeof domain.sourceStrip === "function" ? domain.sourceStrip(payload) : null;
    var pit = !!(strip && strip.notPointInTime === false);
    var pitEvidence = strip && textOf(strip.disclosure) !== null
      ? "the pack's own source disclosure states that it is not a point-in-time universe (rank was taken at " +
        "the final session)"
      : (strip && strip.availability === "available"
        ? "the pack declares no point-in-time statement for this build"
        : "the source disclosure is not present in this bundle, so point-in-time history cannot be established");
    var sessionControl = false;
    var sessionControlEvidence = "no session control is declared to this build: the pack carries one frozen " +
      "as-of session and declares no session-selection artifact";
    var conditions = [];
    if (!(xSeries === plottedSymbols.length && ySeries === plottedSymbols.length)) {
      conditions.push("a declared series exists for " + xSeries + " of " + plottedSymbols.length +
        " plotted names on x and " + ySeries + " of " + plottedSymbols.length + " on y");
    }
    if (!pit) conditions.push("no point-in-time history is established for the plotted observations (" +
      pitEvidence + ")");
    if (!sessionControl) conditions.push(sessionControlEvidence);
    if (future > 0) conditions.push(future + " declared row(s) are dated after the as-of session");
    var available = conditions.length === 0;
    return {
      available: available,
      trailRendered: false,
      toggleOffered: false,
      conditions: TRAIL_RULE.conditions.slice(),
      checks: {
        xSeries: { declared: xSeries, of: plottedSymbols.length },
        ySeries: { declared: ySeries, of: plottedSymbols.length },
        futureDates: future,
        pit: pit,
        sessionControl: sessionControl
      },
      reason: available
        ? "trails are available: every plotted observation carries declared point-in-time history, the " +
          "session control is explicit and no future date is included"
        : "trails unavailable: " + conditions.join("; ") + ". The declared series cover " + xSeries +
          " of " + plottedSymbols.length + " plotted names on x and " + ySeries + " of " +
          plottedSymbols.length + " on y, with " + future + " future-dated row(s). A trail is drawn only " +
          "when all three conditions hold, so no trail is drawn here and no trail toggle is offered."
    };
  }

  function guideState(payload) {
    return {
      present: false,
      dashed: false,
      label: "research guide - not a rule",
      reason: "no dashed reference line is drawn: a research guide may appear only as a dashed " +
        "\"research guide - not a rule\" line when a ledger-bound split threshold exists, and no " +
        "ledger-bound threshold is declared to this bundle. Nothing here is a boundary for a decision."
    };
  }

  /* ---------------------------------------------------------------- the scatter */
  function scatter(payload, payloadAdapter, domain) {
    var symbols = cohortSymbols(payload, payloadAdapter);
    var units = payloadAdapter && typeof payloadAdapter.unitsOf === "function"
      ? payloadAdapter.unitsOf(payload) : [];
    var points = [], unplaced = [], i = 0;

    for (i = 0; i < symbols.length; i++) {
      var sym = symbols[i];
      var x = readingX(payload, payloadAdapter, sym);
      var y = readingY(payload, payloadAdapter, sym);
      var missing = [];
      if (typeof x.value !== "number") missing.push("x");
      if (typeof y.value !== "number") missing.push("y");
      if (missing.length === 0) {
        points.push({ index: points.length, symbol: sym, x: x, y: y, missing: [] });
      } else {
        var reasons = [];
        if (missing.indexOf("x") !== -1) reasons.push("x - " + AXIS_X.label + ": " + x.reason);
        if (missing.indexOf("y") !== -1) reasons.push("y - " + AXIS_Y.label + ": " + y.reason);
        unplaced.push({
          symbol: sym,
          missing: missing,
          reasons: reasons,
          reason: "not plotted - " + reasons.join(" - "),
          x: x, y: y
        });
      }
    }

    var xValues = [], yValues = [];
    for (i = 0; i < points.length; i++) { xValues.push(points[i].x.value); yValues.push(points[i].y.value); }
    var domX = domainOf(xValues, "x", AXIS_X.label);
    var domY = domainOf(yValues, "y", AXIS_Y.label);

    for (i = 0; i < points.length; i++) {
      var p = points[i];
      p.x.pct = pctOf(p.x.value, domX, AXIS_X.reversed);
      p.y.pct = pctOf(p.y.value, domY, AXIS_Y.reversed);
      p.left = leftPctFor(p.x.pct) + "%";
      p.top = topPctFor(p.y.pct) + "%";
      p.vb = { x: vbX(p.x.pct), y: vbY(p.y.pct) };
      /* the visible label's own anchor: middle in the body of the plot, pushed inwards at the two
         vertical edges so an svg label can never run past the plot box (and never widen the page) */
      p.vbLabel = {
        x: p.x.pct > 80 ? round2(p.vb.x - 12) : (p.x.pct < 20 ? round2(p.vb.x + 12) : p.vb.x),
        y: round2(p.vb.y - 12),
        anchor: p.x.pct > 80 ? "end" : (p.x.pct < 20 ? "start" : "middle")
      };
      p.shortLabel = p.symbol + " \u00b7 RMV " + tickText(p.x.value) + " \u00b7 activity " + tickText(p.y.value);
      p.reading = p.symbol + " - " + AXIS_X.label + " " + tickText(p.x.value) + " (" + String(p.x.unit) +
        ") - " + AXIS_Y.key + " " + tickText(p.y.value) + " (" + AXIS_Y.label + ")";
      p.ariaLabel = p.symbol + ": " + AXIS_X.label + " " + tickText(p.x.value) + " " + String(p.x.unit) +
        " at session " + String(p.x.session) + "; " + AXIS_Y.label + " " + tickText(p.y.value) +
        ". Both readings are declared, so this name is plotted.";
    }

    var order = points.map(function (p) { return p.symbol; });
    var trails = trailAvailability(payload, payloadAdapter, order, domain);
    var guides = guideState(payload);
    var cohort = payloadAdapter && typeof payloadAdapter.sourceCohortPopulation === "function"
      ? payloadAdapter.sourceCohortPopulation(payload, "source-default") : null;

    var availability = symbols.length === 0 ? "empty" : "available";
    var reason = symbols.length === 0
      ? "the frozen pack declares no name in the source cohort, so nothing is plotted and no reading is claimed"
      : null;

    /* the visible exact range, built from the two reported ends of each axis */
    var rangeText = availability === "available"
      ? "Plotted range: x " + domX.text + " (" + AXIS_X.label + ", reversed) - y " + domY.text + " (" +
        AXIS_Y.label + ") - " + String(points.length) + " of " + String(symbols.length) +
        " declared names plotted - the session's available domain, not a chosen one"
      : "no range to show: " + String(reason);

    return {
      version: VERSION,
      attributionId: ATTRIBUTION_ID,
      availability: availability,
      reason: reason,
      session: points.length ? points[0].x.session : null,
      cohort: {
        basis: cohort ? textOf(cohort.basis) : null,
        declaredTotal: cohort ? cohort.total : null,
        counted: symbols.length,
        coverage: null
      },
      symbols: symbols,
      order: order,
      points: points,
      unplaced: unplaced,
      counts: { cohort: symbols.length, plotted: points.length, unplacedCount: unplaced.length },
      domain: { x: domX, y: domY },
      axes: {
        x: {
          id: AXIS_X.id, key: AXIS_X.key, metricKey: AXIS_X.metricKey, label: AXIS_X.label,
          definition: AXIS_X.definition, direction: AXIS_X.direction, reversed: AXIS_X.reversed,
          unit: points.length ? points[0].x.unit : "index (raw)",
          domainText: domX.text, session: points.length ? points[0].x.session : null,
          window: points.length ? points[0].x.window : null,
          sourcePlain: AXIS_X.sourcePlain, sourcePath: points.length ? points[0].x.sourcePath : null,
          reason: points.length && !domX.single ? null : domX.note
        },
        y: {
          id: AXIS_Y.id, key: AXIS_Y.key, metricKey: AXIS_Y.metricKey, label: AXIS_Y.label,
          definition: AXIS_Y.definition, direction: AXIS_Y.direction, reversed: AXIS_Y.reversed,
          unit: "ratio - the pack declares a bare ratio number and no unit string for this field",
          domainText: domY.text, session: points.length ? points[0].y.session : null,
          window: null, sourcePlain: AXIS_Y.sourcePlain,
          sourcePath: points.length ? points[0].y.sourcePath : null,
          reason: null
        }
      },
      ticks: { x: ticksOf(domX, AXIS_X.reversed, "x"), y: ticksOf(domY, false, "y") },
      plot: {
        vbW: VB.w, vbH: VB.h, x: VB.padLeft, y: VB.padTop,
        w: VB.w - VB.padLeft - VB.padRight, h: VB.h - VB.padTop - VB.padBottom,
        /* the two direction captions of each axis, ready to render: orientation words only, never a
           boundary and never a threshold. The x captions sit below the axis row, the y captions at
           the top and bottom of the reading band, so the two never run together. */
        captions: [
          { id: "x-left", x: VB.padLeft, y: VB.h - 26, anchor: "start", text: "higher contraction" },
          { id: "x-right", x: VB.w - VB.padRight, y: VB.h - 26, anchor: "end", text: "lower contraction" },
          { id: "y-top", x: VB.padLeft, y: VB.padTop - 12, anchor: "start", text: "more activity" },
          { id: "y-bottom", x: VB.padLeft, y: VB.h - VB.padBottom, anchor: "start", text: "less activity" }
        ]
      },
      legend: {
        rangeText: rangeText,
        boundaryText: "This is a comparison surface: structure and activity side by side, for reading - " +
          "never an action gate, a selection rule or a filter. Marks made below change what this surface " +
          "displays and nothing else.",
        marksText: "Marked names are a draft list held by this surface only. Marking changes no reading, " +
          "no order and no filter - it is never a selection of eligible names.",
        notes: [
          { id: "stack", text: "Every plotted name carries two declared readings and appears once. Hovering " +
            "previews a name with a 1px outline; the selected name carries a 2px outline and its own label." },
          { id: "lasso", text: "Marking checklist: Space marks or unmarks the focused name, the arrow keys " +
            "move between names, Enter opens the marked list, Escape clears the marks. Marks change this " +
            "surface's display only - never the plot and never a filter." },
          { id: "guides", text: guides.reason },
          { id: "trails", text: trails.reason },
          { id: "scale", text: "The vertical scale is linear across the declared range, so one high-activity " +
            "name compresses the lower readings; no different scale is substituted for it." }
        ],
        guides: guides,
        trails: trails
      },
      unplacedTitle: "Unplaced (" + String(unplaced.length) + ")",
      unplacedEmptyText: "Every name in the source cohort declares both readings at this session, so all " +
        String(points.length) + " are plotted. A name missing either reading would never be plotted and " +
        "would be listed here with its own exact reason."
    };
  }

  function findPoint(model, symbol) {
    if (!model || !Array.isArray(model.points)) return null;
    var i = 0;
    for (i = 0; i < model.points.length; i++) {
      if (model.points[i].symbol === symbol) return model.points[i];
    }
    return null;
  }

  /* the first plotted name matching a display-only search query (prefix first, then contains) */
  function matchSymbol(model, query) {
    var q = textOf(query);
    if (q === null || q.length === 0) return null;
    var needle = q.toLowerCase();
    var i = 0, starts = null;
    for (i = 0; i < model.points.length; i++) {
      var sym = model.points[i].symbol;
      var low = sym.toLowerCase();
      if (low.indexOf(needle) === 0) return sym;
      if (starts === null && low.indexOf(needle) !== -1) starts = sym;
    }
    return starts;
  }

  return {
    VERSION: VERSION,
    ATTRIBUTION_ID: ATTRIBUTION_ID,
    AXIS_X: AXIS_X,
    AXIS_Y: AXIS_Y,
    VB: VB,
    TRAIL_RULE: TRAIL_RULE,
    tickText: tickText,
    round2: round2,
    readingX: readingX,
    readingY: readingY,
    cohortSymbols: cohortSymbols,
    domainOf: domainOf,
    pctOf: pctOf,
    scatter: scatter,
    findPoint: findPoint,
    matchSymbol: matchSymbol,
    trailAvailability: trailAvailability,
    guideState: guideState
  };
});
