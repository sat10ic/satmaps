"use strict";
/**
 * views/shell.js - Desk v2 workspace shell (frame slice).
 *
 * Scope of this view: the shell row (compact wordmark, workspace tab strip, status line), the
 * source strip with its coach-linkable terms and the in-place Context Coach, the hidden-selection
 * disclosure chip, the workspace toolbar (the display filter lives in the region it filters) and
 * the workspace stage. The heat hero, candidate, quadrant, monitor, review, practice and journal
 * views are later slices.
 *
 * Design-review contract (design/DESIGN_REVIEW_LOG_DESK_V2.md findings F1-F6, F9-F13)
 *   - the chrome is built from flexible wrapping bands only: no fixed side column, nothing
 *     absolutely positioned, so 100/150/200% zoom reflows instead of overlapping;
 *   - one focal point: the current workspace region. The wordmark is a compact identity mark;
 *   - no developer chrome is rendered unless the page is opened with `?debug=1`;
 *   - the status line is labelled pairs with separators, each label said exactly once;
 *   - the chrome speaks plain language; technical terms are coach-linkable buttons, and the
 *     source strip caps its line measure at the declared strip measure.
 *
 * Fix-pass contract (F9-F13, same review log)
 *   - F9 fold order: the shell row keeps the DOM order [skip, wordmark+tabs+status, source strip]
 *     and the workspace region follows it. Below the 640px fold - a CONTAINER query on the app root,
 *     not a media query, because at 200% browser zoom the layout width halves while media queries
 *     keep reporting the unzoomed viewport - the stylesheet's flex `order` puts the brief band ABOVE
 *     the source strip: shell row -> brief -> source strip -> toolbar -> stage. READING ORDER
 *     (deliberate, asserted in test_v2_structure section 9): while the strip is collapsed it
 *     contributes NO tab stop (its body is `hidden`), so the tab sequence still runs strictly
 *     top-to-bottom - skip link, tabs, the brief's primary action, the strip disclosure, the filter.
 *     The strip's own coach terms are only laid out after the user expands the band, and inside the
 *     band they keep DOM order == visual order. Nothing moves visually without the tab order
 *     reading top-to-bottom in the state the page ships.
 *   - F9 disclosure: on narrow the strip collapses into one plain summary line; the 44px
 *     `#dv2-strip-toggle` inside the brief band (visually directly above the band it controls)
 *     expands it again. On desktop the strip is expanded by default and that toggle is not laid out.
 *   - F10 dates: the visible copy never breaks inside a date token. `appendVisibleCopy` copies the
 *     declared string VERBATIM (same characters, ASCII hyphens stay ASCII - the payload is never
 *     rewritten) and only wraps date-shaped tokens in a nowrap span.
 *   - F11: the status band draws its separator as ::before on the non-first pairs only, so a wrapped
 *     line can never end with a dangling bar.
 *   - F12: the brief says "industries" (never "groups") and closes with one concrete short note -
 *     selecting is optional, acknowledging is never a gate.
 *   - F13: only interactive elements are Tab-reachable. `#dv2-hero` and `#dv2-main` take programmatic
 *     focus (tabindex=-1) and the workspace panels are no longer tab stops.
 *
 * Node acceptance (build-graph EOD_SHELL_SOURCE_STRIP)
 *   - the shell carries the skip link (the first focusable element, targeting #dv2-main), the
 *     roving workspace tab strip, the complete source strip and the right-hand readout of mode,
 *     motion and the current selection;
 *   - the brief renders ONE sourced regime line (`regimeLineOf`: declared values only - an absent
 *     or partial store says so) and ONE primary action (`#dv2-next-action`) that hands focus to the
 *     hero mount point `#dv2-hero`. Acknowledging is never a gate: no acknowledgement wall exists;
 *   - F7 (carried review finding): every coach term is keyboard-activatable (Enter/Space opens the
 *     in-place coach), the coach is non-modal and in normal flow so it never covers the main
 *     region, and Escape closes it and RETURNS FOCUS to the term that opened it.
 *
 * Boundaries
 *   - the shell owns NO presentation state: it reads `store.getState()`, dispatches events, and
 *     renders. Every DOM handler dispatches an event; none of them calculates a metric. (The strip
 *     disclosure's open/closed flag and the coach's invoker are view-local UI details, exactly like
 *     the coach's own state: neither changes a rendered fact.)
 *   - it renders view models produced by the adapters (e.g. `domain.sourceStrip(payload)`), formats
 *     values, and shows a payload-declared blank instead of a zero when a value is null.
 *   - every selector it queries is v2-scoped (`#dv2-*` / `.dv2-*` / `[data-desk-v2...]`), so no
 *     legacy element can be reached from here.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else {
    root.DeskV2 = root.DeskV2 || {};
    root.DeskV2.views = root.DeskV2.views || {};
    root.DeskV2.views.shell = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var WORKSPACE_TABS = [
    { id: "desk", label: "Desk", hint: "End of day \u00b7 live monitor \u00b7 weekend review" },
    { id: "research", label: "Research", hint: "Quadrant \u00b7 events \u00b7 library" },
    { id: "practice", label: "Practice", hint: "Career sessions \u00b7 availability declared by the bundle" },
    { id: "journal", label: "Journal", hint: "Review and export \u00b7 a decision is never rewritten" }
  ];

  /* Placeholder copy only: the heat hero and the workspace views are later slices. */
  var PLACEHOLDER = {
    desk: { title: "Desk \u2014 end of day", body: "The theme and industry heat map lands here next. Until then this page carries the frame, the source line above and any name you select \u2014 no metric value appears without the inputs its declaration needs." },
    research: { title: "Research", body: "Quadrant, events and library. The quadrant below plots every name whose two declared readings exist; events and library land in later slices." },
    practice: { title: "Practice", body: "Career sessions land later, and only when a point-in-time bundle can pass the conceal/reveal checks." },
    journal: { title: "Journal", body: "Review and export land later. A review never rewrites a decision you already recorded." }
  };

  /* Status line: five labelled pairs, each label rendered exactly once. */
  var STATUS_PAIRS = [
    { id: "mode", key: "Mode" },
    { id: "lens", key: "Lens" },
    { id: "metric", key: "Metric" },
    { id: "selected", key: "Selected" },
    { id: "motion", key: "Motion" }
  ];

  /* Source strip cells: each key is a coach term, each value is plain language first. */
  var STRIP_CELLS = [
    { id: "screen", term: "screen", key: "Screen" },
    { id: "as-of", term: "as-of", key: "As of" },
    { id: "universe", term: "universe", key: "Universe" },
    { id: "metric", term: "metric", key: "Metric" },
    { id: "vers", term: "vers", key: "Version" },
    { id: "quality", term: "quality", key: "Source quality" },
    { id: "availability", term: "availability", key: "Availability" }
  ];

  /* The Context Coach (SPEC 4.3: plain-language definition, unit/formula, source, interpretation
     boundary). Copy is authored here; the DECLARED strings it shows come from the payload through
     the adapters, never from this file. */
  var COACH_TERMS = {
    "screen": {
      label: "Screen mode",
      plain: "A frozen end-of-day screen, written after the session closed. It is not a live feed and nothing here places an order.",
      boundary: "one session file, copied as it was written; never a live or simulated feed"
    },
    "as-of": {
      label: "As of",
      plain: "The session this screen was taken from. Every value on the page belongs to this date; nothing is carried over from a later session.",
      boundary: "one session only; no nearest-session or default-range substitution"
    },
    "universe": {
      label: "Universe",
      plain: "The stocks in scope: the strongest names in each covered industry, chosen at the final session. Ranking happened at the end, so this is not a point-in-time backtest universe \u2014 read it as a learning cohort, not as proof that these names were available to trade on that date.",
      boundary: "the pack declares this limitation itself; the desk neither corrects nor hides it"
    },
    "metric": {
      label: "Metric",
      plain: "Relative strength over 63 sessions, expressed as a position inside the cohort (percentile points). That is a rank position, not a percent return, and it is not a buy signal.",
      boundary: "declared per-member value; no cohort statistic is computed here"
    },
    "vers": {
      label: "Version",
      plain: "The version stamp of the data file this screen was built from. Values from different versions are not comparable.",
      boundary: "values are shown as declared; nothing is re-versioned or back-filled"
    },
    "quality": {
      label: "Source quality",
      plain: "How a value was produced. The source file carries its own short legend for every token it uses; the desk shows that legend rather than inventing a ranking.",
      boundary: "the token is read from the source; the desk adds no confidence score"
    },
    "availability": {
      label: "Availability",
      plain: "Whether every store this page reads is loaded in this build. When a store is missing, the page says which one and shows no number instead of a zero.",
      boundary: "a missing store renders blank with its reason; it is never zero-filled"
    }
  };

  var PLAIN_SCREEN = "End-of-day screen";
  var PLAIN_UNIVERSE_GLOSS = "top-4 stocks per industry";
  var PLAIN_NOT_PIT = "not a point-in-time backtest universe";
  var PLAIN_AVAILABLE = "all stores loaded";

  /* ---------------------------------------------------------------- one-line regime context
     SPEC 5 "Brief": the first screen carries ONE plain-language regime line with its source. This
     formatter is PURE: every value is copied from the declared regime record (window.RTS.regime),
     nothing is computed, and an absent or partially declared store renders its reason - the desk
     never invents a market state (and never zero-fills one). */
  function plainTokenOf(value) {
    var text = textOf(value);
    return text === null ? null : text.toLowerCase().replace(/_/g, " ");
  }
  function regimeLineOf(rts) {
    var regime = rts && typeof rts === "object" && rts.regime && typeof rts.regime === "object"
      ? rts.regime : null;
    if (!regime) {
      return {
        text: "Market: regime unavailable \u2014 this bundle carries no regime store, so no market " +
          "state is claimed (source: none)",
        state: "missing", session: null, provenance: null
      };
    }
    var state = textOf(regime.regime);
    var substate = plainTokenOf(regime.substate);
    var breadth = regime.breadth_above50;
    var session = textOf(regime.session);
    var head = state === null ? "state not declared" : state;
    if (substate !== null) head = head + " \u2014 " + substate;
    var breadthText = breadth === null || breadth === undefined
      ? "breadth not declared"
      : "breadth " + String(breadth) + "% above the 50-day";
    return {
      text: "Market: " + head + ", " + breadthText + " (source: regime store, " +
        (session === null ? "session not declared" : session) + ")",
      state: "declared", session: session, provenance: textOf(regime.provenance)
    };
  }

  function el(doc, tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  /* ---------------------------------------------------------------- visible-date policy (F10)
     Review finding F10: dates broke inside their own hyphens ("2026-" / "09-18") in the regime
     sentence and the UNIVERSE row on narrow. The fix never touches the declared string: it copies
     the text character for character (ASCII hyphens stay ASCII, no look-alike glyph swap, so the
     DOM text still equals the source text) and only wraps date-shaped tokens in a nowrap span -
     a display decision, taken here in the view's string builders. */
  var DATE_TOKEN = /\b\d{4}-\d{2}(?:-\d{2})?\b/g;
  function appendVisibleCopy(doc, host, text) {
    var s = textOf(text);
    if (s === null) return host;
    var at = 0;
    var found;
    DATE_TOKEN.lastIndex = 0;
    while ((found = DATE_TOKEN.exec(s)) !== null) {
      if (found.index > at) host.appendChild(doc.createTextNode(s.slice(at, found.index)));
      host.appendChild(el(doc, "span", "dv2-nb", found[0]));
      at = found.index + found[0].length;
    }
    if (at < s.length) host.appendChild(doc.createTextNode(s.slice(at)));
    return host;
  }
  function setVisibleCopy(doc, host, text) {
    host.textContent = "";
    return appendVisibleCopy(doc, host, text);
  }

  function isTypingTarget(node) {
    if (!node || !node.tagName) return false;
    var tag = String(node.tagName).toUpperCase();
    if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return true;
    return node.isContentEditable === true;
  }
  /* SELECTION_FABRIC: while a Desk v2 overlay (the P1 pin/compare tray) is open, NO view-level
     shortcut may act behind it (SPEC 4.2: shortcuts are ignored in dialogs; law 2: one surface at a
     time). The fabric swallows only Escape and Tab itself, so every other binding asks its own
     isOpen() report first. Absent fabric = nothing open. */
  function overlayOpen(doc) {
    var win = doc && doc.defaultView ? doc.defaultView : null;
    var overlay = win && win.DeskV2Overlay ? win.DeskV2Overlay : null;
    return !!(overlay && typeof overlay.isOpen === "function" && overlay.isOpen() === true);
  }
  /* `?debug=1` is the only way developer chrome can appear (design review F2). */
  function debugEnabled(doc) {
    var win = doc && doc.defaultView ? doc.defaultView : null;
    var loc = win && win.location ? win.location : null;
    var search = loc && typeof loc.search === "string" ? loc.search : "";
    return /(?:^\?|&)debug=1(?:&|$)/.test(search);
  }
  /* the status line reports the motion state this page is actually running in */
  function motionPreference(doc) {
    var win = doc && doc.defaultView ? doc.defaultView : null;
    var mq = win && typeof win.matchMedia === "function" ? win.matchMedia("(prefers-reduced-motion: reduce)") : null;
    return mq && mq.matches === true ? "reduced" : "full";
  }
  function labelForLens(lens) {
    var map = { flat: "Flat", pixel: "Pixel", iso: "Isometric" };
    return map[lens] === undefined ? String(lens) : map[lens];
  }
  function labelForMode(mode) {
    var map = { eod: "End of day", live: "Live monitor", weekend: "Weekend review" };
    return map[mode] === undefined ? String(mode) : map[mode];
  }
  function textOf(v) { return v === null || v === undefined ? null : String(v); }

  function mount(host, options) {
    var opts = options || {};
    var doc = host.ownerDocument;
    var store = opts.store;
    var payload = opts.payload || null;
    var domain = opts.domain || null;
    var payloadAdapter = opts.payloadAdapter || null;
    var debug = debugEnabled(doc);
    var blank = "\u2014";
    if (payloadAdapter && payloadAdapter.nullSemanticsOf) {
      var ns = payloadAdapter.nullSemanticsOf(payload);
      if (ns && typeof ns.render === "string") blank = ns.render;
    }

    /* ---- renderer contract: format a view model, never derive a value ---- */
    function renderMetricValue(vm) {
      if (!vm || vm.value === null || vm.value === undefined) return blank;
      return String(vm.value);
    }

    function sourceStripVM() {
      return domain && typeof domain.sourceStrip === "function" ? domain.sourceStrip(payload) : null;
    }
    /* how many of the audited payload stores are actually loaded in this build: a declared count,
       so the availability cell reports the bundle as it is (never an assumed "all good") */
    function loadedStoresText() {
      var records = payload && Array.isArray(payload.records) ? payload.records : null;
      if (!records || records.length === 0) return PLAIN_AVAILABLE;
      var present = records.filter(function (rec) { return rec && rec.present === true; });
      return present.length === records.length
        ? "all " + String(records.length) + " stores loaded"
        : String(present.length) + " of " + String(records.length) + " stores loaded";
    }
    function metricDescriptorOf(key) {
      return domain && typeof domain.metricDescriptor === "function" ? domain.metricDescriptor(key) : null;
    }
    function provenanceLegend() {
      return payloadAdapter && typeof payloadAdapter.provenanceLegendOf === "function"
        ? payloadAdapter.provenanceLegendOf(payload) : null;
    }
    function cohortPopulation(mode) {
      return payloadAdapter && typeof payloadAdapter.sourceCohortPopulation === "function"
        ? payloadAdapter.sourceCohortPopulation(payload, mode) : null;
    }

    /* ---------------------------------------------------------------- the shell frame */
    var shell = el(doc, "header", "dv2-shell");
    shell.id = "dv2-shell";

    /* skip-to-content: the FIRST focusable element on the page, collapsed until it is focused, and
       in normal flow (never absolutely positioned) so it can never cover the chrome it skips. */
    var skip = el(doc, "a", "dv2-skip", "Skip to the session desk");
    skip.id = "dv2-skip";
    skip.setAttribute("href", "#dv2-main");
    skip.addEventListener("click", function (event) {
      /* On desktop the browser's own fragment navigation moves focus to #dv2-main (it carries
         tabindex="-1"), and this handler focuses it too. Inside the 640px fold that region is
         flattened (display: contents) so it cannot take focus - there the fragment step is taken
         over here: the same hash, written without a navigation that would drop the focus, plus focus
         on the region's first band, which is the content the skip link names. */
      if (!mainFlattened()) { focusMainRegion(); return; }
      if (event && typeof event.preventDefault === "function") event.preventDefault();
      var win = doc.defaultView;
      if (win && win.history && typeof win.history.replaceState === "function") {
        win.history.replaceState(null, "", "#dv2-main");
      }
      focusMainRegion();
    });
    shell.appendChild(skip);

    var shellRow = el(doc, "div", "dv2-shell-row");
    shellRow.id = "dv2-shell-row";

    /* compact wordmark: identity, not the loudest thing on the desk */
    var brand = el(doc, "div", "dv2-brand");
    brand.appendChild(el(doc, "span", "dv2-wordmark", "SatMaps Desk v2"));
    brand.appendChild(el(doc, "span", "dv2-brand-sub", "end-of-day session desk"));
    shellRow.appendChild(brand);

    /* workspace tab strip: one horizontal strip on desktop, cards only under the narrow breakpoint */
    var tabs = el(doc, "div", "dv2-tabs");
    tabs.id = "dv2-tabs";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "Workspaces");
    var tabNodes = {};
    WORKSPACE_TABS.forEach(function (tab) {
      var btn = el(doc, "button", "dv2-tab");
      btn.id = "dv2-tab-" + tab.id;
      btn.setAttribute("type", "button");
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-controls", "dv2-panel-" + tab.id);
      btn.setAttribute("aria-selected", "false");
      btn.setAttribute("tabindex", "-1");
      btn.appendChild(el(doc, "span", "dv2-tab-label", tab.label));
      btn.appendChild(el(doc, "span", "dv2-tab-hint", tab.hint));
      btn.addEventListener("click", function () {
        store.dispatch({ type: "workspace.changed", workspace: tab.id, surface: "shell.tab" });
      });
      tabNodes[tab.id] = btn;
      tabs.appendChild(btn);
    });
    tabs.addEventListener("keydown", function (event) {
      var keys = { ArrowRight: 1, ArrowLeft: 1, Home: 1, End: 1 };
      if (!keys[event.key]) return;
      var order = WORKSPACE_TABS.map(function (t) { return t.id; });
      var active = order.filter(function (id) { return tabNodes[id].getAttribute("aria-selected") === "true"; })[0] || order[0];
      var at = order.indexOf(active);
      var next = at;
      if (event.key === "ArrowRight") next = at + 1 >= order.length ? 0 : at + 1;
      if (event.key === "ArrowLeft") next = at - 1 < 0 ? order.length - 1 : at - 1;
      if (event.key === "Home") next = 0;
      if (event.key === "End") next = order.length - 1;
      event.preventDefault();
      tabNodes[order[next]].focus();
      store.dispatch({ type: "workspace.changed", workspace: order[next], surface: "shell.tab.keyboard" });
    });
    shellRow.appendChild(tabs);

    /* status line: labelled pairs with separators; every label appears exactly once */
    var status = el(doc, "div", "dv2-status");
    status.id = "dv2-status";
    var statusCells = {};
    STATUS_PAIRS.forEach(function (pair) {
      var wrap = el(doc, "span", "dv2-status-pair");
      wrap.appendChild(el(doc, "span", "dv2-status-key", pair.key));
      var value = el(doc, "span", "dv2-status-value", blank);
      value.id = "dv2-" + pair.id;
      statusCells[pair.id] = value;
      wrap.appendChild(value);
      status.appendChild(wrap);
    });
    shellRow.appendChild(status);
    shell.appendChild(shellRow);

    /* ---------------------------------------------------------------- source strip (band)
       F9: on narrow the band collapses into ONE plain summary line (`#dv2-strip-headline`, declared
       values only) with the full declarations in `#dv2-strip-body` behind the brief's 44px
       `#dv2-strip-toggle` - so the tall metadata never precedes the brief on the fold. */
    var strip = el(doc, "section", "dv2-source-strip");
    strip.id = "dv2-source-strip";
    strip.setAttribute("aria-label", "Source strip");
    var stripHeadline = el(doc, "p", "dv2-strip-headline", "");
    stripHeadline.id = "dv2-strip-headline";
    strip.appendChild(stripHeadline);
    var stripBody = el(doc, "div", "dv2-strip-body");
    stripBody.id = "dv2-strip-body";
    var stripCells = {};
    STRIP_CELLS.forEach(function (decl) {
      var cell = el(doc, "span", "dv2-strip-cell");
      var key = el(doc, "button", "dv2-term dv2-strip-key", decl.key);
      key.setAttribute("type", "button");
      key.setAttribute("data-dv2-term", decl.term);
      key.addEventListener("click", function () { openCoach(decl.term, key); });
      var value = el(doc, "span", "dv2-strip-value", blank);
      cell.appendChild(key);
      cell.appendChild(value);
      stripCells[decl.id] = { cell: cell, key: key, value: value };
      stripBody.appendChild(cell);
    });
    var stripCaveat = el(doc, "span", "dv2-strip-value dv2-strip-caveat", "");
    stripCaveat.hidden = true;
    stripBody.appendChild(stripCaveat);
    var stripReason = el(doc, "p", "dv2-strip-reason", "");
    stripReason.id = "dv2-strip-reason";
    stripReason.hidden = true;
    stripBody.appendChild(stripReason);
    strip.appendChild(stripBody);
    shell.appendChild(strip);
    host.appendChild(shell);

    /* F9: the strip's collapsed state. The DEFAULT follows the 640px fold breakpoint (collapsed on
       narrow, expanded on desktop); after that the user's own toggle wins until the breakpoint
       changes. The stylesheet owns the other half of the breakpoint as a container query on the app
       root, because at 200% browser zoom the layout width halves while media queries keep reporting
       the unzoomed viewport. */
    var stripFoldMQ = doc.defaultView && typeof doc.defaultView.matchMedia === "function"
      ? doc.defaultView.matchMedia("(max-width: 640px)") : null;
    var stripCollapsed = !!(stripFoldMQ && stripFoldMQ.matches === true);
    function applyStripState() {
      if (stripCollapsed) strip.setAttribute("data-dv2-collapsed", "true");
      else strip.removeAttribute("data-dv2-collapsed");
      stripBody.hidden = stripCollapsed;
      stripHeadline.hidden = !stripCollapsed;
      stripToggle.setAttribute("aria-expanded", stripCollapsed ? "false" : "true");
      stripToggle.textContent = stripCollapsed ? "Show source details" : "Hide source details";
    }
    function setStripCollapsed(next) {
      stripCollapsed = next === true;
      applyStripState();
    }
    if (stripFoldMQ) {
      var onStripFoldChange = function () { setStripCollapsed(stripFoldMQ.matches === true); };
      if (typeof stripFoldMQ.addEventListener === "function") stripFoldMQ.addEventListener("change", onStripFoldChange);
      else if (typeof stripFoldMQ.addListener === "function") stripFoldMQ.addListener(onStripFoldChange);
    }
    /* the disclosure control is created with the band it controls but PLACED in the brief band below:
       at the narrow fold the brief renders above the strip, so a control inside the strip would sit
       visually below the brief while its DOM position is above it - placing it in the brief keeps the
       tab order reading top-to-bottom in the state the page ships (F9). */
    var stripToggle = el(doc, "button", "dv2-strip-toggle", "Show source details");
    stripToggle.id = "dv2-strip-toggle";
    stripToggle.setAttribute("type", "button");
    stripToggle.setAttribute("aria-controls", "dv2-strip-body");
    stripToggle.setAttribute("aria-expanded", "false");
    stripToggle.addEventListener("click", function () { setStripCollapsed(!stripCollapsed); });

    /* ---------------------------------------------------------------- Context Coach (non-modal) */
    var coach = el(doc, "aside", "dv2-coach");
    coach.id = "dv2-coach";
    coach.setAttribute("aria-label", "Context Coach");
    coach.hidden = true;
    var coachHead = el(doc, "div", "dv2-coach-head");
    coachHead.appendChild(el(doc, "h2", "dv2-coach-title", "Context Coach"));
    var coachClose = el(doc, "button", "dv2-coach-close", "Close");
    coachClose.id = "dv2-coach-close";
    coachClose.setAttribute("type", "button");
    coachHead.appendChild(coachClose);
    coach.appendChild(coachHead);
    var coachTermLabel = el(doc, "h3", "dv2-coach-term", "");
    coachTermLabel.id = "dv2-coach-term";
    coach.appendChild(coachTermLabel);
    var coachBody = el(doc, "p", "dv2-coach-body", "");
    coachBody.id = "dv2-coach-body";
    coach.appendChild(coachBody);
    var coachMeta = el(doc, "div", "dv2-coach-meta");
    coachMeta.id = "dv2-coach-meta";
    coach.appendChild(coachMeta);
    host.appendChild(coach);

    var coachTermId = null;
    var coachInvoker = null;

    /* the coach's declared line: the payload's own strings and declared tokens, never invented */
    function coachDeclaredLines(termId, state) {
      var vm = sourceStripVM();
      var desc = metricDescriptorOf(state.presentation.metric);
      var legend = provenanceLegend();
      var pop = cohortPopulation(state.presentation.cohortMode);
      var lines = [];
      if (termId === "screen") {
        lines.push("Declared screen id: " + (textOf(vm && vm.sourceMode) || blank));
      } else if (termId === "as-of") {
        lines.push("Declared session: " + (textOf(vm && vm.session) || blank));
      } else if (termId === "universe") {
        lines.push("Declared universe basis: " + (textOf(vm && vm.basis) || blank));
        if (pop && textOf(pop.total) !== null) lines.push("Names in the source cohort: " + textOf(pop.total));
        if (textOf(vm && vm.disclosure) !== null) lines.push("Exact source disclosure: " + textOf(vm.disclosure));
      } else if (termId === "metric") {
        lines.push("Declared label: " + (desc && textOf(desc.label) !== null ? textOf(desc.label) : blank));
        lines.push("Declared unit: " + (desc && textOf(desc.unit) !== null ? textOf(desc.unit) : blank));
        lines.push("Raw field: " + (desc && textOf(desc.key) !== null ? textOf(desc.key) : blank) +
          " \u00b7 version " + (textOf(vm && vm.metricVersion) || blank));
      } else if (termId === "vers") {
        lines.push("Declared version: " + (textOf(vm && vm.metricVersion) || blank));
      } else if (termId === "quality") {
        var token = textOf(vm && vm.provenance);
        lines.push("Declared token: " + (token || blank) +
          (token && legend && textOf(legend[token]) !== null ? " \u2014 " + textOf(legend[token]) : ""));
        lines.push("Source: the frozen session file this screen was built from; the desk reads it as data only");
      } else if (termId === "availability") {
        lines.push("Declared state: " + (textOf(vm && vm.availability) || blank));
        if (vm && textOf(vm.reason) !== null) lines.push("Reason: " + textOf(vm.reason));
      }
      return lines;
    }

    function openCoach(termId, invoker) {
      var term = COACH_TERMS[termId];
      if (!term) return;
      store.dispatch({ type: "coach.opened", termId: termId, surface: "shell.term" });
      coachTermId = termId;
      coachInvoker = invoker || null;
      coachTermLabel.textContent = term.label;
      coachBody.textContent = term.plain;
      var lines = coachDeclaredLines(termId, store.getState());
      lines.push("Boundary: " + term.boundary);
      coachMeta.textContent = "";
      lines.forEach(function (line) {
        var row = el(doc, "p", "dv2-coach-line", "");
        /* declared strings are copied verbatim; only date tokens get a nowrap span (F10) */
        appendVisibleCopy(doc, row, line);
        coachMeta.appendChild(row);
      });
      coach.hidden = false;
    }
    function closeCoach() {
      if (coach.hidden) return;
      coach.hidden = true;
      coachBody.textContent = "";
      coachMeta.textContent = "";
      coachTermLabel.textContent = "";
      var dismissed = coachTermId;
      coachTermId = null;
      if (dismissed) store.dispatch({ type: "coach.dismissed", termId: dismissed });
      if (coachInvoker && typeof coachInvoker.focus === "function") coachInvoker.focus();
      coachInvoker = null;
    }
    coachClose.addEventListener("click", function () { closeCoach(); });

    /* ---------------------------------------------------------------- workspace region */
    var main = el(doc, "div", "dv2-main");
    main.id = "dv2-main";
    /* the skip link's target must be able to take focus (tabindex="-1" keeps it out of tab order) */
    main.setAttribute("tabindex", "-1");

    /* The skip link lands on the main region on desktop. Inside the 640px fold that region's bands
       join the fold directly (`display: contents`, so the source strip can travel below the brief)
       and a `display: contents` element cannot take focus - the fold hands focus to the region's
       first band instead, which is the same content the skip link names. */
    function mainFlattened() {
      var win = doc.defaultView;
      if (!main || !win || typeof win.getComputedStyle !== "function") return false;
      return win.getComputedStyle(main).display === "contents";
    }
    function focusMainRegion() {
      var target = mainFlattened() && brief ? brief : main;
      if (target && typeof target.focus === "function") target.focus();
    }

    /* hidden-selection disclosure chip: a selection hidden by a lens/filter is never cleared */
    var chip = el(doc, "div", "dv2-chip");
    chip.id = "dv2-chip";
    chip.hidden = true;
    var chipLabel = el(doc, "span", "dv2-chip-label", "");
    chipLabel.id = "dv2-chip-label";
    var chipShow = el(doc, "button", "dv2-chip-action", "Show selected");
    chipShow.id = "dv2-chip-show";
    chipShow.setAttribute("type", "button");
    var chipClear = el(doc, "button", "dv2-chip-action", "Clear selection");
    chipClear.id = "dv2-chip-clear";
    chipClear.setAttribute("type", "button");
    chip.appendChild(chipLabel);
    chip.appendChild(chipShow);
    chip.appendChild(chipClear);
    main.appendChild(chip);

    /* ---------------------------------------------------------------- brief (SPEC 5 "Brief")
       ONE answerable context question, ONE sourced regime line and ONE primary action. Acknowledging
       is never a gate: the workspace below is usable as it is (no acknowledgement wall). */
    var brief = el(doc, "section", "dv2-brief");
    brief.id = "dv2-brief";
    brief.setAttribute("aria-label", "Session brief");
    /* programmatic focus target only (tabindex=-1): inside the 640px fold this band is where the
       skip link lands, because the flattened #dv2-main cannot take focus there (F9/F13) */
    brief.setAttribute("tabindex", "-1");
    var hero = null; /* the desk hero mount point, created with the desk panel below */
    /* the Research tab's own mount point (build-graph node QUADRANT_SEMANTICS): the raw
       tightness/activity scatter claims `#dv2-quadrant` at boot, exactly like the heat hero claims
       `#dv2-hero`. The shell only declares the mount point; the view owns its content. */
    var quadrantMount = null;
    var regimeLine = el(doc, "p", "dv2-regime", "");
    regimeLine.id = "dv2-regime";
    var regimeVM = regimeLineOf(payloadAdapter && typeof payloadAdapter.rawOf === "function"
      ? payloadAdapter.rawOf(payload, "RTS") : null);
    /* the line is one sentence, sourced, and says WHY when the store is absent (never invented).
       It is written through the visible-copy builder so the declared session date cannot break (F10). */
    setVisibleCopy(doc, regimeLine, regimeVM.text);
    brief.appendChild(regimeLine);
    var agenda = el(doc, "p", "dv2-agenda",
      "Which industries deserve inspection in this session? Start with the industries, then open " +
      "one name from the industry you choose.");
    agenda.id = "dv2-agenda";
    brief.appendChild(agenda);
    /* the single primary action of the page: it hands focus to the hero mount point (never a gate -
       the content below is already readable without it) */
    var nextAction = el(doc, "button", "dv2-next-action", "Explore industries");
    nextAction.id = "dv2-next-action";
    nextAction.setAttribute("type", "button");
    nextAction.setAttribute("data-dv2-primary", "next-action");
    nextAction.addEventListener("click", function () { focusHero(); });
    brief.appendChild(nextAction);
    /* ONE concrete closing line (F12): what is optional, said plainly - never an acknowledgment gate */
    var briefNote = el(doc, "p", "dv2-brief-note",
      "Selecting a name is optional \u2014 the desk below is ready to read.");
    briefNote.id = "dv2-brief-note";
    brief.appendChild(briefNote);
    /* the strip disclosure sits here, directly above the band it controls (F9) */
    brief.appendChild(stripToggle);
    main.appendChild(brief);

    /* the prompt's action: hand focus to the desk's own content. The route switches first, so the
       desk works from any workspace (workspace.changed retains the selection and comparison set). */
    function focusHero() {
      if (store.getState().presentation.workspace !== "desk") {
        store.dispatch({ type: "workspace.changed", workspace: "desk", surface: "shell.next-action" });
      }
      if (hero && typeof hero.focus === "function") hero.focus();
    }

    /* toolbar: the display filter lives in the region it filters (design review F3) */
    var toolbar = el(doc, "div", "dv2-toolbar");
    toolbar.id = "dv2-toolbar";
    var searchLabel = el(doc, "label", "dv2-search-label", "Filter (display only)");
    searchLabel.setAttribute("for", "dv2-search-input");
    var search = el(doc, "input", "dv2-search-input");
    search.id = "dv2-search-input";
    search.setAttribute("type", "search");
    search.setAttribute("placeholder", "Type to filter the list");
    search.addEventListener("input", function () {
      store.dispatch({ type: "filter.changed", query: search.value, surface: "shell.search" });
    });
    var toolbarNote = el(doc, "p", "dv2-toolbar-note", "");
    toolbarNote.id = "dv2-toolbar-note";
    toolbar.appendChild(searchLabel);
    toolbar.appendChild(search);
    toolbar.appendChild(toolbarNote);
    main.appendChild(toolbar);

    /* stage: one panel per workspace - the single focal region of the page */
    var stage = el(doc, "div", "dv2-stage");
    stage.id = "dv2-stage";
    var panels = {};
    WORKSPACE_TABS.forEach(function (tab) {
      var panel = el(doc, "section", "dv2-panel");
      panel.id = "dv2-panel-" + tab.id;
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", "dv2-tab-" + tab.id);
      /* F13: a panel is a region, not a control - it takes focus only when a script hands it over
         (tabindex=-1), so it is never a Tab stop carrying a ring for a beginner to puzzle over. */
      panel.setAttribute("tabindex", "-1");
      if (tab.id === "desk") {
        /* hero mount point: the heat hero claims #dv2-hero in a later slice; until then it carries
           the desk placeholder, and it is where the next-action prompt hands focus over. */
        hero = el(doc, "div", "dv2-hero");
        hero.id = "dv2-hero";
        hero.setAttribute("tabindex", "-1");
        hero.appendChild(el(doc, "h2", "dv2-panel-title", PLACEHOLDER[tab.id].title));
        hero.appendChild(el(doc, "p", "dv2-panel-body", PLACEHOLDER[tab.id].body));
        panel.appendChild(hero);
      } else if (tab.id === "research") {
        /* Research tab ONLY: the quadrant mount point lives here (nothing of this view is reachable
           from any other workspace; asserted by tests/test_quadrant_semantics.cjs). */
        panel.appendChild(el(doc, "h2", "dv2-panel-title", PLACEHOLDER[tab.id].title));
        panel.appendChild(el(doc, "p", "dv2-panel-body", PLACEHOLDER[tab.id].body));
        quadrantMount = el(doc, "div", "dv2-quadrant");
        quadrantMount.id = "dv2-quadrant";
        quadrantMount.setAttribute("tabindex", "-1");
        panel.appendChild(quadrantMount);
      } else {
        panel.appendChild(el(doc, "h2", "dv2-panel-title", PLACEHOLDER[tab.id].title));
        panel.appendChild(el(doc, "p", "dv2-panel-body", PLACEHOLDER[tab.id].body));
      }
      panels[tab.id] = panel;
      stage.appendChild(panel);
    });
    main.appendChild(stage);
    host.appendChild(main);

    /* ---------------------------------------------------------------- footer */
    var foot = el(doc, "footer", "dv2-foot");
    foot.id = "dv2-foot";
    foot.appendChild(el(doc, "p", "dv2-foot-note",
      "Activity is a participation proxy \u2014 never buyer identity or intent. No order placement, no fill, no P&L."));
    if (debug) {
      /* developer chrome: only ever rendered for `?debug=1` (design review F2) */
      var winNS = doc.defaultView && doc.defaultView.DeskV2 ? doc.defaultView.DeskV2 : null;
      foot.appendChild(el(doc, "p", "dv2-foot-note dv2-debug",
        "Debug: presentation store " + String(winNS && winNS.Store ? winNS.Store.STORE_VERSION : "store") +
        " \u00b7 this line is hidden unless the page is opened with ?debug=1."));
    }
    host.appendChild(foot);

    /* The shell re-resolves its mount points through v2-scoped selectors only: no legacy element
       (and nothing outside the v2 app root) is reachable from this view. */
    tabs = host.querySelector("#dv2-tabs");
    strip = host.querySelector("#dv2-source-strip");
    stripBody = host.querySelector("#dv2-strip-body");
    stripHeadline = host.querySelector("#dv2-strip-headline");
    stripToggle = host.querySelector("#dv2-strip-toggle");
    chip = host.querySelector("#dv2-chip");
    stage = host.querySelector("#dv2-stage");
    main = host.querySelector("#dv2-main");
    hero = host.querySelector("#dv2-hero");
    quadrantMount = host.querySelector("#dv2-quadrant");
    regimeLine = host.querySelector("#dv2-regime");
    nextAction = host.querySelector("#dv2-next-action");
    chipLabel = host.querySelector("#dv2-chip-label");
    chipShow = host.querySelector("#dv2-chip-show");
    chipClear = host.querySelector("#dv2-chip-clear");
    search = host.querySelector("#dv2-search-input");

    /* keyboard shortcuts (ignored while typing, and while an overlay is open): Escape closes the
       coach, / focuses search, C compares the VISIBLE selected name */
    host.addEventListener("keydown", function (event) {
      if (overlayOpen(doc)) return;
      if (isTypingTarget(event.target)) return;
      if (event.key === "Escape") {
        if (!coach.hidden) { closeCoach(); return; }
        var dismissed = store.getState().presentation.coachDismissed || {};
        var open = Object.keys(dismissed).filter(function (k) { return dismissed[k] === false; });
        if (open.length) store.dispatch({ type: "coach.dismissed", termId: open[open.length - 1] });
        return;
      }
      if (event.key === "/") {
        event.preventDefault();
        search.focus();
        return;
      }
      if (event.key === "C" || event.key === "c") {
        /* SPEC 4.2: C adds/removes compare only for an eligible VISIBLE entity. The desk's own
           reading of "focused entity" is the one selected name; when the display filter has hidden
           that name the chip above the brief already discloses it and this key stays out of the way
           (the chip's own 'show selected' is the deliberate way back). */
        var current = store.getState();
        var symbol = current.presentation.selectedSymbol;
        if (symbol && selectionVisible(current)) {
          store.dispatch({ type: "compare.toggled", symbol: symbol, surface: "shell.keyboard" });
        }
      }
    });

    /* the status line reports the live motion preference, so a change re-renders it once */
    var motionMQ = doc.defaultView && typeof doc.defaultView.matchMedia === "function"
      ? doc.defaultView.matchMedia("(prefers-reduced-motion: reduce)") : null;
    if (motionMQ) {
      var onMotionChange = function () { statusCells.motion.textContent = motionPreference(doc); };
      if (typeof motionMQ.addEventListener === "function") motionMQ.addEventListener("change", onMotionChange);
      else if (typeof motionMQ.addListener === "function") motionMQ.addListener(onMotionChange);
    }

    var lastIntent = null;

    function renderStrip(state) {
      var vm = sourceStripVM();
      var desc = metricDescriptorOf(state.presentation.metric);
      var pop = cohortPopulation(state.presentation.cohortMode);
      var legend = provenanceLegend();
      var missing = [];

      function set(cellId, text, reason) {
        var cell = stripCells[cellId];
        var value = textOf(text) === null || String(text).length === 0 ? blank : String(text);
        /* declared values are copied verbatim; only date tokens get a nowrap span (F10) */
        setVisibleCopy(doc, cell.value, value);
        if (value === blank) missing.push(cell.key.textContent + ": " + String(reason));
      }

      var declaredAvailable = !!vm && vm.availability === "available";
      set("screen", declaredAvailable ? PLAIN_SCREEN : null,
        vm && textOf(vm.reason) !== null ? textOf(vm.reason) : "no declared screen mode");
      set("as-of", declaredAvailable ? vm.session : null, "no declared session");
      var universe = declaredAvailable && textOf(vm.session) !== null
        ? PLAIN_UNIVERSE_GLOSS + ", frozen at " + textOf(vm.session) + " EOD" +
          (pop && textOf(pop.total) !== null ? " \u00b7 " + textOf(pop.total) + " names" : "") +
          (vm.notPointInTime === true ? " \u00b7 " + PLAIN_NOT_PIT : "")
        : null;
      set("universe", universe, "no declared universe basis");
      set("metric", desc && textOf(desc.label) !== null
        ? textOf(desc.label) + (textOf(desc.unit) !== null ? " \u00b7 " + textOf(desc.unit) : "")
        : null, "no declared metric for key " + String(state.presentation.metric));
      set("vers", declaredAvailable ? vm.metricVersion : null, "no declared version");
      set("quality", declaredAvailable && textOf(vm.provenance) !== null && legend && textOf(legend[vm.provenance]) !== null
        ? textOf(vm.provenance) + " \u2014 " + textOf(legend[vm.provenance]) : null,
        "the source declares no meaning for this token");
      set("availability", declaredAvailable ? loadedStoresText() : null,
        vm && textOf(vm.reason) !== null ? textOf(vm.reason) : "source state unknown");

      /* F9: the collapsed narrow form of the same declared facts, in ONE plain line - every value
         here is copied from the declaration (screen mode, session, loaded-store count), never derived */
      setVisibleCopy(doc, stripHeadline, declaredAvailable
        ? PLAIN_SCREEN + " \u00b7 session " + (textOf(vm.session) === null ? "not declared" : textOf(vm.session)) +
          " \u00b7 " + loadedStoresText()
        : "Source declarations not available \u2014 " +
          (vm && textOf(vm.reason) !== null ? textOf(vm.reason) : "the source state is unknown"));

      if (missing.length) {
        stripReason.hidden = false;
        stripReason.textContent = "Not shown: " + missing.join(" \u00b7 ");
      } else {
        stripReason.hidden = true;
        stripReason.textContent = "";
      }
      if (state.presentation.cohortMode !== "source-default") {
        stripCaveat.hidden = false;
        stripCaveat.textContent = "Population: the labelled cohort mode '" + String(state.presentation.cohortMode) +
          "' \u2014 the only control that changes the analytic population.";
      } else {
        stripCaveat.hidden = true;
        stripCaveat.textContent = "";
      }
    }

    function renderToolbarNote(state) {
      var pop = cohortPopulation(state.presentation.cohortMode);
      /* F18: the shortcut hint keeps its meaning but can no longer orphan the slash - the "/" is
         bound to the words on either side with NO-BREAK SPACE (U+00A0), so the key can never start
         or end a rendered line on its own at any width. */
      toolbarNote.textContent = "Filtering changes only what the list shows, never an analytic number. " +
        (pop && textOf(pop.total) !== null
          ? "The source cohort stays " + textOf(pop.total) + " names. "
          : "The source cohort is unchanged. ") +
        "A name you selected stays selected and a recorded decision is never altered. " +
        "Press\u00a0/\u00a0to jump here from anywhere on the page.";
    }

    function selectionVisible(state) {
      var pres = state.presentation;
      var symbol = pres.selectedSymbol;
      if (!symbol) return true;
      var filter = pres.displayFilter || {};
      var hiddenIds = Array.isArray(filter.hiddenIds) ? filter.hiddenIds : [];
      if (hiddenIds.indexOf(symbol) !== -1) return false;
      var query = typeof filter.query === "string" ? filter.query : "";
      if (query.length && String(symbol).toLowerCase().indexOf(query.toLowerCase()) === -1) return false;
      return true;
    }

    /* 'show selected' (SPEC 3): make the hidden selection visible again with a DISPLAY-ONLY change -
       the filter stops hiding that one symbol. The selection itself is never touched (the store's own
       filter intent declares selectionUnaffected), and the change is visible: the chip disappears
       because the symbol is displayed again. Focus follows the revealed name when the current surface
       renders its own control, else it stays on the hero region (a focus move would otherwise be
       swallowed by a node the reader cannot see). */
    function showSelected(symbol) {
      var state = store.getState();
      var filter = state.presentation.displayFilter || {};
      var hiddenIds = (Array.isArray(filter.hiddenIds) ? filter.hiddenIds : [])
        .filter(function (id) { return id !== symbol; });
      var query = typeof filter.query === "string" ? filter.query : "";
      if (query.length && String(symbol).toLowerCase().indexOf(query.toLowerCase()) === -1) query = "";
      store.dispatch({ type: "filter.changed", query: query, industryId: filter.industryId,
        themeIds: filter.themeIds, hiddenIds: hiddenIds, surface: "shell.chip.show" });
      var control = doc.querySelector('[data-dv2-name-select="' + symbol + '"]');
      if (control && typeof control.focus === "function") { control.focus(); return; }
      var heroNode = doc.querySelector("#dv2-hero");
      if (heroNode && typeof heroNode.focus === "function") heroNode.focus();
    }

    function renderChrome(state, intent) {
      lastIntent = intent;
      var pres = state.presentation;
      WORKSPACE_TABS.forEach(function (tab) {
        var active = pres.workspace === tab.id;
        tabNodes[tab.id].setAttribute("aria-selected", active ? "true" : "false");
        tabNodes[tab.id].setAttribute("tabindex", active ? "0" : "-1");
      });
      var desc = metricDescriptorOf(pres.metric);
      statusCells.mode.textContent = pres.deskMode === null ? blank : labelForMode(pres.deskMode);
      statusCells.lens.textContent = pres.lens === null ? blank : labelForLens(pres.lens);
      /* the status shows the payload's own label for the metric key; the raw key lives in the coach */
      statusCells.metric.textContent = desc && textOf(desc.label) !== null ? String(desc.label) : blank;
      /* the right readout reports the selection count as well: the pinned name and the compare tray */
      var compared = (pres.compareIds || []).filter(function (id) { return textOf(id) !== null; });
      statusCells.selected.textContent = pres.selectedSymbol === null
        ? "none"
        : String(pres.selectedSymbol) + (compared.length
          ? " \u00b7 " + String(compared.length) + " compared" : "");
      statusCells.motion.textContent = motionPreference(doc);
      WORKSPACE_TABS.forEach(function (tab) {
        panels[tab.id].hidden = pres.workspace !== tab.id;
      });

      /* hidden-selection disclosure: the selection is never cleared by a lens or a display filter */
      var visible = selectionVisible(state);
      var vm = store.hiddenSelectionDisclosure
        ? store.hiddenSelectionDisclosure(state, visible ? [pres.selectedSymbol] : [], visible ? "lens" : "filter")
        : null;
      if (vm) {
        chip.hidden = false;
        chipLabel.textContent = vm.label;
        chipShow.onclick = function () { showSelected(vm.symbol); };
        chipClear.onclick = function () {
          store.dispatch({ type: "selection.cleared", by: "shell.chip" });
        };
      } else {
        chip.hidden = true;
        chipShow.onclick = null;
        chipClear.onclick = null;
      }
      renderStrip(state);
      renderToolbarNote(state);
    }

    /* the strip's fold default (collapsed on narrow, expanded on desktop) is applied once up front,
       then owned by the user's toggle until the breakpoint changes (F9) */
    applyStripState();
    renderChrome(store.getState(), null);

    return {
      update: function (state, intent) { renderChrome(state, intent); },
      renderMetricValue: renderMetricValue,
      blankToken: blank,
      lastIntent: function () { return lastIntent; },
      coachTerm: function () { return coachTermId; },
      destroy: function () {
        [shell, coach, main, foot].forEach(function (node) { if (node.parentNode) node.parentNode.removeChild(node); });
      }
    };
  }

  return { mount: mount, WORKSPACE_TABS: WORKSPACE_TABS, PLACEHOLDER: PLACEHOLDER,
    COACH_TERMS: COACH_TERMS, STRIP_CELLS: STRIP_CELLS, STATUS_PAIRS: STATUS_PAIRS,
    regimeLineOf: regimeLineOf };
});
