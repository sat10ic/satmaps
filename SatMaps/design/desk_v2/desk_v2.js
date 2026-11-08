"use strict";
/**
 * desk_v2.js - Desk v2 app root: the ONE presentation state owner (SPEC 4.1) + pure reducers.
 *
 * Contract
 *   - `state.presentation` is exactly the SPEC 4.1 store shape:
 *       workspace, deskMode, selectedSymbol, selectedThemeId, hoveredId, compareIds, lens, metric,
 *       displayFilter, cohortMode, quadrant, coachDismissed, practice.
 *     The SPEC 4.1 shape is FROZEN (tests/test_desk_presentation_state.cjs asserts it key-for-key), so
 *     the SELECTION_FABRIC node's pin slot lives in its own third state branch, `state.pins`:
 *       pins: { pinnedSymbol: string|null }
 *     `pins` is presentation state owned by this one owner exactly like `presentation`; it is not
 *     payload truth, it is never persisted, and the reducers below are the only writers. One pin
 *     slot, not a set: the tray shows ONE pinned name (SPEC 5 "Inspector and compare").
 *   - `state.records` holds the append-only decision / plan / journal records the desk produces
 *     (legacy-shaped fields, migrated by adapters/saved_record_adapter.js). No persistence, no
 *     clock, no random source: every record is content-addressed by a deterministic sequence.
 *   - `reduce(state, event)` is a pure function: it never mutates its input, untouched branches keep
 *     their identity, and it returns `{state, intent}`. The INTENT is what the analytic layer is
 *     asked to do; reducers themselves compute no metric.
 *   - DOM handlers in `views/` dispatch events and render view models. They never calculate metrics,
 *     never own state and never touch payload globals.
 *
 * Boundaries the reducers enforce
 *   - display filters and lens changes are display-only: they can never change the analytic
 *     population (`analyticPopulationChanged:false` on their intent), and they never clear a
 *     selection. An explicit, labelled cohort mode is the only thing that moves the population; an
 *     undeclared mode is refused instead of fabricating one.
 *   - a selection hidden by a lens/filter stays selected (`selection.hidden` preserves it,
 *     `hiddenSelectionDisclosure()` returns the chip model); only `selection.cleared` clears it.
 *   - SKIP requires a reason; ACT requires DIRECT|CONDITIONAL; reveal requires a recorded
 *     pre-reveal decision and never edits it; no reward/P&L/streak field exists anywhere.
 *
 * Loaded as a plain browser script by the v2 builder and required directly by the v2 tests.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else {
    root.DeskV2 = root.DeskV2 || {};
    root.DeskV2.Store = api;
    root.DeskV2.boot = function (options) { return api.boot(options); };
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var STORE_VERSION = "desk_v2.presentation-store.v1";
  var WORKSPACES = ["desk", "research", "practice", "journal"];
  var DESK_MODES = ["eod", "live", "weekend"];
  var LENSES = ["flat", "pixel", "iso"];
  var QUADRANT_AXES = ["x", "y"];
  var QUADRANT_AXIS_DEFAULT = { x: "rmv_raw", y: "rvol20" };
  var COHORT_MODES = ["source-default"];
  var COMMANDS = ["WATCH", "ACT", "SKIP"];
  var PLAN_TYPES = ["DIRECT", "CONDITIONAL"];
  var PRACTICE_VISIBILITY = ["hidden", "visible", "revealed"];

  /* The eleven events SPEC 4.2 requires, plus the shell/interaction events SPEC 3 and section 5
     need (workspace, desk mode, compare, hover, display filter, explicit clear, quadrant, coach)
     and the SELECTION_FABRIC additions: `pin.toggled` (the P1 tray's one pin slot - SPEC 3 requires
     a route change to preserve the pinned symbol) and `compare.cleared` (the tray's own "Clear
     compare" action; `compare.toggled` stays the add/remove toggle on one entity). */
  var REQUIRED_EVENTS = ["selection.changed", "selection.hidden", "theme.drilled", "lens.changed",
    "metric.changed", "cohort.changed", "decision.recorded", "plan.locked", "practice.revealed",
    "coach.opened", "journal.reviewed"];
  var EXTENSION_EVENTS = ["workspace.changed", "deskMode.changed", "compare.toggled", "hover.changed",
    "filter.changed", "selection.cleared", "quadrant.axis.changed", "quadrant.trails.changed",
    "coach.dismissed", "pin.toggled", "compare.cleared"];
  var EVENT_TYPES = REQUIRED_EVENTS.concat(EXTENSION_EVENTS);

  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function text(v) { return typeof v === "string" && v.length > 0; }

  function initialState() {
    return {
      presentation: {
        workspace: "desk",
        deskMode: "eod",
        selectedSymbol: null,
        selectedThemeId: null,
        hoveredId: null,
        compareIds: [null, null],
        lens: "flat",
        metric: "rs63_pp",
        displayFilter: { query: "", industryId: null, themeIds: [], hiddenIds: [] },
        cohortMode: "source-default",
        quadrant: { x: QUADRANT_AXIS_DEFAULT.x, y: QUADRANT_AXIS_DEFAULT.y, trails: false },
        coachDismissed: {},
        practice: { bundleId: null, visibility: "hidden", stage: null, decisionId: null }
      },
      records: { decisions: [], plans: {}, journal: [] },
      /* the SELECTION_FABRIC pin slot: one pinned name, owned here like the presentation store (see
         the header). Kept OUT of `presentation` so the frozen SPEC 4.1 shape stays key-for-key. */
      pins: { pinnedSymbol: null }
    };
  }

  function pinsBranchOf(state) {
    return state && isPlain(state.pins) ? state.pins : { pinnedSymbol: null };
  }
  function withPresentation(state, patch) {
    var pres = state.presentation, next = {};
    Object.keys(pres).forEach(function (k) { next[k] = has(patch, k) ? patch[k] : pres[k]; });
    return { presentation: next, records: state.records, pins: pinsBranchOf(state) };
  }
  function withRecords(state, records) {
    return { presentation: state.presentation, records: records, pins: pinsBranchOf(state) };
  }
  function withPins(state, pins) {
    return { presentation: state.presentation, records: state.records, pins: pins };
  }
  /* `applied` = the patch was accepted into state; `noOp` = refused, state identity preserved. */
  function applied(state, intent) { return { state: state, intent: intent }; }
  function noOp(state, intent) { return { state: state, intent: intent }; }

  function describeFilter(filter) {
    var parts = [];
    if (isPlain(filter)) {
      if (text(filter.query)) parts.push("query \"" + filter.query + "\"");
      if (text(filter.industryId)) parts.push("industry " + filter.industryId);
      if (Array.isArray(filter.themeIds) && filter.themeIds.length) parts.push(filter.themeIds.length + " theme(s)");
      if (Array.isArray(filter.hiddenIds) && filter.hiddenIds.length) parts.push(filter.hiddenIds.length + " hidden id(s)");
    }
    return parts.length ? parts.join(", ") : "an empty filter";
  }

  /* ------------------------------------------------------------------ the pure reducer */
  function reduce(state, event) {
    var ev = isPlain(event) ? event : {};
    var pres = state.presentation;
    switch (ev.type) {
      case "selection.changed": {
        var symbol = text(ev.symbol) ? ev.symbol : null;
        var changed = symbol !== pres.selectedSymbol;
        return applied(withPresentation(state, { selectedSymbol: symbol }),
          { kind: "selection", symbol: symbol, changed: changed, surface: ev.surface ? ev.surface : null,
            selectionCleared: symbol === null, compareUnaffected: true, metricsCalculated: false });
      }
      case "selection.hidden":
        /* a selection hidden by a lens/filter stays selected; the chip is rendered from this intent */
        return noOp(state, { kind: "selection.hidden", symbol: pres.selectedSymbol,
          by: ev.by ? ev.by : "lens/filter", reason: text(ev.reason) ? ev.reason : "hidden by the current lens or display filter",
          selectedPreserved: true, selectionCleared: false });
      case "theme.drilled": {
        var themeId = text(ev.themeId) ? ev.themeId : null;
        var parentId = text(ev.parentId) ? ev.parentId : null;
        var crumb = [];
        if (parentId) crumb.push(parentId);
        if (themeId) crumb.push(themeId);
        return applied(withPresentation(state, { selectedThemeId: themeId }),
          { kind: "theme.drill", themeId: themeId, parentId: parentId, breadcrumb: crumb,
            opensCandidateWorkspace: false, metricsCalculated: false });
      }
      case "lens.changed": {
        if (!text(ev.lens) || LENSES.indexOf(ev.lens) === -1) {
          return noOp(state, { kind: "lens.rejected", lens: ev.lens === undefined ? null : ev.lens,
            reason: "lens must be one of " + LENSES.join("|"), supported: LENSES.slice() });
        }
        return applied(withPresentation(state, { lens: ev.lens }),
          { kind: "lens", lens: ev.lens, analyticValuesUnchanged: true, analyticPopulationChanged: false,
            selectionUnaffected: true });
      }
      case "metric.changed": {
        if (!text(ev.metric)) {
          return noOp(state, { kind: "metric.rejected", reason: "a metric key is required" });
        }
        return applied(withPresentation(state, { metric: ev.metric }),
          { kind: "metric", metric: ev.metric, requires: "payload-declared values only",
            analyticPopulationChanged: false, selectionUnaffected: true, rendersViewModelsOnly: true });
      }
      case "cohort.changed": {
        var mode = text(ev.mode) ? ev.mode : null;
        if (!mode || COHORT_MODES.indexOf(mode) === -1) {
          return noOp(state, { kind: "cohort.unchanged", mode: mode,
            reason: "cohort mode " + JSON.stringify(mode) + " is not declared; only the labelled source cohort can change the analytic population",
            declared: COHORT_MODES.slice(), analyticPopulationChanged: false });
        }
        return applied(withPresentation(state, { cohortMode: mode }),
          { kind: "cohort.changed", mode: mode, labelled: true, populationSource: "payload-declared",
            analyticPopulationChanged: mode !== pres.cohortMode });
      }
      case "decision.recorded": {
        var command = text(ev.command) ? String(ev.command).toUpperCase() : null;
        var subject = text(ev.symbol) ? ev.symbol : null;
        if (!command || COMMANDS.indexOf(command) === -1) {
          return noOp(state, { kind: "decision.rejected", reason: "command must be one of " + COMMANDS.join("|"),
            command: ev.command === undefined ? null : ev.command });
        }
        if (!subject) {
          return noOp(state, { kind: "decision.rejected", reason: "a decision record needs a symbol", command: command });
        }
        if (command === "SKIP" && !text(ev.reason)) {
          return noOp(state, { kind: "decision.rejected", reason: "SKIP requires a reason", command: command });
        }
        if (command === "ACT" && (!text(ev.planType) || PLAN_TYPES.indexOf(String(ev.planType).toUpperCase()) === -1)) {
          return noOp(state, { kind: "decision.rejected",
            reason: "ACT requires a hypothetical plan type " + PLAN_TYPES.join("|"), command: command });
        }
        var seq = state.records.decisions.length + 1;
        var record = {
          uid: "v2-d" + seq,
          seq: seq,
          command: command,
          symbol: subject,
          reason: text(ev.reason) ? ev.reason : null,
          planType: command === "ACT" ? String(ev.planType).toUpperCase() : null,
          trigger: has(ev, "trigger") ? ev.trigger : null,
          invalidation: has(ev, "invalidation") ? ev.invalidation : null,
          hypothetical: command === "ACT",
          claimsOrder: false,
          claimsFill: false,
          fill: null,
          sizing: command === "ACT" ? "withheld (no approved risk policy)" : null,
          at_session: null
        };
        var journal = state.records.journal.concat([{ uid: record.uid, symbol: subject, action: command,
          note: text(ev.reason) ? ev.reason : null }]);
        return applied(withRecords(state, { decisions: state.records.decisions.concat([record]),
          plans: state.records.plans, journal: journal }),
          { kind: "decision.recorded", command: command, symbol: subject, uid: record.uid,
            appendOnly: true, reward: null, score: null, claimsOrder: false, claimsFill: false });
      }
      case "plan.locked": {
        var sym = text(ev.symbol) ? ev.symbol : null;
        var planType = text(ev.planType) ? String(ev.planType).toUpperCase() : null;
        if (!sym) return noOp(state, { kind: "plan.rejected", reason: "a plan needs a symbol" });
        if (!planType || PLAN_TYPES.indexOf(planType) === -1) {
          return noOp(state, { kind: "plan.rejected",
            reason: "a plan must be " + PLAN_TYPES.join("|") + " (hypothetical only)" });
        }
        var plans = {};
        Object.keys(state.records.plans).forEach(function (k) { plans[k] = state.records.plans[k]; });
        plans[sym] = {
          planType: planType,
          trigger: has(ev, "trigger") ? ev.trigger : null,
          invalidation: has(ev, "invalidation") ? ev.invalidation : null,
          stop: has(ev, "stop") ? ev.stop : null,
          status: "PLANNED",
          hypothetical: true,
          orderPlacement: false,
          fill: null,
          sizing: "withheld (no approved risk policy)"
        };
        return applied(withRecords(state, { decisions: state.records.decisions, plans: plans,
          journal: state.records.journal }),
          { kind: "plan.locked", symbol: sym, planType: planType, hypothetical: true,
            orderPlacement: false, fill: null, sizing: "withheld (no approved risk policy)" });
      }
      case "practice.revealed": {
        var bundleId = text(ev.bundleId) ? ev.bundleId : null;
        var decisionId = text(ev.decisionId) ? ev.decisionId : null;
        var found = state.records.decisions.filter(function (d) { return d.uid === decisionId; })[0];
        if (!decisionId || !found) {
          return noOp(state, { kind: "practice.reveal.rejected",
            reason: "no recorded pre-reveal decision " + JSON.stringify(decisionId) + " for bundle " + JSON.stringify(bundleId) +
              "; a reveal follows a pre-reveal decision only" });
        }
        var practice = { bundleId: bundleId, visibility: "revealed",
          stage: pres.practice ? pres.practice.stage : null, decisionId: decisionId };
        return applied(withPresentation(state, { practice: practice }),
          { kind: "practice.reveal", bundleId: bundleId, decisionId: decisionId, mutatedDecision: false,
            futureDataExcluded: true, postSessionMembershipHidden: true, score: null, reward: null });
      }
      case "coach.opened": {
        var term = text(ev.termId) ? ev.termId : null;
        if (!term) return noOp(state, { kind: "coach.rejected", reason: "a coach term id is required" });
        var dismissed = {};
        Object.keys(pres.coachDismissed).forEach(function (k) { dismissed[k] = pres.coachDismissed[k]; });
        dismissed[term] = false;
        return applied(withPresentation(state, { coachDismissed: dismissed }),
          { kind: "coach.opened", termId: term, modal: false, coversSelectedPoint: false,
            definitionSource: "payload-declared terms only" });
      }
      case "journal.reviewed":
        return noOp(state, { kind: "journal.review", entryId: text(ev.entryId) ? ev.entryId : null,
          mutatedDecision: false, filterDisplayOnly: true, exportable: true });
      case "workspace.changed": {
        if (!text(ev.workspace) || WORKSPACES.indexOf(ev.workspace) === -1) {
          return noOp(state, { kind: "workspace.rejected", reason: "workspace must be one of " + WORKSPACES.join("|"),
            supported: WORKSPACES.slice() });
        }
        return applied(withPresentation(state, { workspace: ev.workspace }),
          { kind: "workspace.changed", workspace: ev.workspace,
            retains: { selectedSymbol: pres.selectedSymbol, compareIds: pres.compareIds.slice(),
              pinnedSymbol: pinsBranchOf(state).pinnedSymbol, session: null },
            decisionsUnaffected: true });
      }
      case "deskMode.changed": {
        if (!text(ev.mode) || DESK_MODES.indexOf(ev.mode) === -1) {
          return noOp(state, { kind: "deskMode.rejected", reason: "desk mode must be one of " + DESK_MODES.join("|") });
        }
        return applied(withPresentation(state, { deskMode: ev.mode }),
          { kind: "deskMode.changed", mode: ev.mode, retainsDecisions: true, retainsSelection: true });
      }
      case "compare.toggled": {
        if (!text(ev.symbol)) return noOp(state, { kind: "compare.rejected", reason: "a symbol is required" });
        var current = pres.compareIds.slice();
        var at = current.indexOf(ev.symbol);
        if (at !== -1) current[at] = null;
        else if (current[0] === null) current[0] = ev.symbol;
        else if (current[1] === null) current[1] = ev.symbol;
        else current = [current[1], ev.symbol];
        return applied(withPresentation(state, { compareIds: current }),
          { kind: "compare.toggled", symbol: ev.symbol, compareIds: current.slice(),
            createsRanking: false, suppressesMissingFields: false });
      }
      case "compare.cleared": {
        /* the tray's own "Clear compare": both slots empty, nothing else moves (the pin, the selection
           and the records are untouched; the intent names exactly which entities were cleared) */
        var had = (pres.compareIds || []).filter(function (id) { return text(id); });
        if (had.length === 0) {
          return noOp(state, { kind: "compare.cleared", cleared: [], createsRanking: false,
            reason: "no comparison slot is filled; nothing to clear" });
        }
        return applied(withPresentation(state, { compareIds: [null, null] }),
          { kind: "compare.cleared", cleared: had, createsRanking: false, pinUnaffected: true,
            selectionUnaffected: true });
      }
      case "pin.toggled": {
        /* the P1 tray's one pin slot (SPEC 3: a route change preserves the pinned symbol). Toggling a
           different name REPLACES the pin; toggling the pinned name unpins it. No ordering, no score. */
        if (!text(ev.symbol)) return noOp(state, { kind: "pin.rejected", reason: "a symbol is required" });
        var pins = pinsBranchOf(state);
        var pinnedNow = text(pins.pinnedSymbol) ? pins.pinnedSymbol : null;
        var nextPin = pinnedNow === ev.symbol ? null : ev.symbol;
        return applied(withPins(state, { pinnedSymbol: nextPin }),
          { kind: "pin.toggled", symbol: ev.symbol, pinnedSymbol: nextPin, pinned: nextPin !== null,
            createsRanking: false, compareUnaffected: true, selectionUnaffected: true });
      }
      case "hover.changed":
        return applied(withPresentation(state, { hoveredId: text(ev.id) ? ev.id : null }),
          { kind: "hover", id: text(ev.id) ? ev.id : null, selectionUnaffected: true });
      case "filter.changed": {
        var filter = {
          query: text(ev.query) ? ev.query : "",
          industryId: text(ev.industryId) ? ev.industryId : null,
          themeIds: Array.isArray(ev.themeIds) ? ev.themeIds.slice() : [],
          hiddenIds: Array.isArray(ev.hiddenIds) ? ev.hiddenIds.slice() : []
        };
        return applied(withPresentation(state, { displayFilter: filter }),
          { kind: "display.only", filter: filter, description: describeFilter(filter),
            analyticPopulationChanged: false, analyticDenominatorUnchanged: true, selectionUnaffected: true,
            rendersDisclosure: "displaying a subset; analytics remain the source cohort" });
      }
      case "selection.cleared":
        return applied(withPresentation(state, { selectedSymbol: null }),
          { kind: "selection.cleared", previous: pres.selectedSymbol, by: ev.by ? ev.by : "explicit",
            explicit: true });
      case "quadrant.axis.changed": {
        if (!text(ev.axis) || QUADRANT_AXES.indexOf(ev.axis) === -1) {
          return noOp(state, { kind: "quadrant.axis.rejected", reason: "axis must be x|y" });
        }
        var quadrant = { x: pres.quadrant.x, y: pres.quadrant.y, trails: pres.quadrant.trails };
        if (ev.axis === "x") quadrant.x = ev.value; else quadrant.y = ev.value;
        return applied(withPresentation(state, { quadrant: quadrant }),
          { kind: "quadrant.axis", axis: ev.axis, value: ev.value === undefined ? null : ev.value,
            raw: true, xReversed: ev.axis === "x", gatesActions: false, ranksEntities: false });
      }
      case "quadrant.trails.changed":
        return applied(withPresentation(state, { quadrant: { x: pres.quadrant.x, y: pres.quadrant.y,
          trails: ev.trails === true } }),
          { kind: "quadrant.trails", trails: ev.trails === true, requiresPitHistory: true,
            futureDatesExcluded: true, displayOnly: true });
      case "coach.dismissed": {
        var termId = text(ev.termId) ? ev.termId : null;
        if (!termId) return noOp(state, { kind: "coach.rejected", reason: "a coach term id is required" });
        var dismissedMap = {};
        Object.keys(pres.coachDismissed).forEach(function (k) { dismissedMap[k] = pres.coachDismissed[k]; });
        dismissedMap[termId] = true;
        return applied(withPresentation(state, { coachDismissed: dismissedMap }),
          { kind: "coach.dismissed", termId: termId, returnsFocusToInvoker: true });
      }
      default:
        return noOp(state, { kind: "event.unknown", type: ev.type === undefined ? null : ev.type,
          mutated: false, reason: "the store ignores events it does not declare", declared: EVENT_TYPES.slice() });
    }
  }

  /* ------------------------------------------------------------------ the store handle */
  function createStore(seed) {
    var current = isPlain(seed) && isPlain(seed.presentation) ? seed : initialState();
    var listeners = [];
    var api = {
      version: STORE_VERSION,
      dispatched: 0,
      getState: function () { return current; },
      dispatch: function (event) {
        var out = reduce(current, event);
        current = out.state;
        api.dispatched = api.dispatched + 1;
        listeners.slice().forEach(function (fn) { fn(out, event); });
        return out;
      },
      subscribe: function (fn) {
        listeners.push(fn);
        return function () {
          var i = listeners.indexOf(fn);
          if (i !== -1) listeners.splice(i, 1);
        };
      },
      listenerCount: function () { return listeners.length; },
      /* the chip model belongs to the same state owner: pure, reads state, clears nothing */
      hiddenSelectionDisclosure: hiddenSelectionDisclosure
    };
    return api;
  }

  /* The hidden-selection chip model (SPEC 3): a selection hidden by a lens/filter stays selected and
     is disclosed with 'show selected' / 'clear selection' actions. Pure: it reads state only. */
  function hiddenSelectionDisclosure(state, visibleIds, by) {
    var pres = state && isPlain(state.presentation) ? state.presentation : null;
    if (!pres || !text(pres.selectedSymbol)) return null;
    var ids = Array.isArray(visibleIds) ? visibleIds : [];
    if (ids.indexOf(pres.selectedSymbol) !== -1) return null;
    var kind = by === "filter" ? "filter" : (by === "lens" ? "lens" : "lens/filter");
    var reason = kind === "filter"
      ? "hidden by display filter (" + describeFilter(pres.displayFilter) + ")"
      : (kind === "lens" ? "hidden by lens '" + pres.lens + "'" : "hidden by the current lens or display filter");
    return {
      hidden: true,
      symbol: pres.selectedSymbol,
      by: kind,
      reason: reason,
      label: "Selected: " + pres.selectedSymbol + " \u2014 hidden by " + kind,
      actions: ["show selected", "clear selection"],
      selectedRemainsSet: true,
      clearsSelection: false
    };
  }

  /* ------------------------------------------------------------------ boot (browser only) */
  function boot(options) {
    var opt = options || {};
    var scope = opt.scope || (typeof globalThis !== "undefined" ? globalThis : null);
    var doc = opt.document || (typeof document !== "undefined" ? document : null);
    var NS = opt.namespace || (scope ? scope.DeskV2 : null);
    if (!NS || !NS.views || !NS.views.shell || !doc) {
      return { mounted: false, reason: "views or document missing; nothing is mounted" };
    }
    var payload = NS.PayloadAdapter.readStores(scope);
    var store = createStore();
    var host = doc.querySelector("[data-desk-v2-app]") || doc.body;
    var mount = NS.views.shell.mount(host, {
      store: store, payload: payload, domain: NS.DomainAdapter, saved: NS.SavedRecordAdapter,
      payloadAdapter: NS.PayloadAdapter
    });
    store.subscribe(function (out) { mount.update(out.state, out.intent); });
    mount.update(store.getState(), null);
    if (doc.body && doc.body.setAttribute) doc.body.setAttribute("data-desk-v2-ready", "true");
    NS.app = { store: store, mount: mount, payload: payload, version: STORE_VERSION };
    return { mounted: true, store: store, mount: mount, payload: payload };
  }

  return {
    STORE_VERSION: STORE_VERSION,
    WORKSPACES: WORKSPACES,
    DESK_MODES: DESK_MODES,
    LENSES: LENSES,
    COHORT_MODES: COHORT_MODES,
    COMMANDS: COMMANDS,
    PLAN_TYPES: PLAN_TYPES,
    PRACTICE_VISIBILITY: PRACTICE_VISIBILITY,
    REQUIRED_EVENTS: REQUIRED_EVENTS,
    EXTENSION_EVENTS: EXTENSION_EVENTS,
    EVENT_TYPES: EVENT_TYPES,
    initialState: initialState,
    reduce: reduce,
    createStore: createStore,
    hiddenSelectionDisclosure: hiddenSelectionDisclosure,
    boot: boot
  };
});
