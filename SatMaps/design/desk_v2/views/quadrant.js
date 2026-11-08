"use strict";
/**
 * views/quadrant.js - Desk v2 raw tightness/activity quadrant (build-graph node QUADRANT_SEMANTICS).
 *
 * SPEC section 5 "Quadrant - raw tightness/activity scatter" + section 4.2 shared interaction,
 * section 2 evidence/ranking contracts, section 6 renderer boundaries.
 * design/DESIGN_OVERLAYS_20260921.md is the law for the marked-list pop-up (the fabric owns the
 * open/close surface; this view only hands it a body node and asks for it deliberately).
 *
 * What this view is responsible for
 *   - the DOM surface of the scatter, built from a view model produced by modules/quadrant_model.js.
 *     It FORMATS and LAYS OUT; it derives nothing: every number, coordinate and sentence shown here
 *     comes from the model (x = the raw rmv reading from the raw-RMV history store, reversed so
 *     higher contraction is to the right; y = the continuous rvol20 reading). No arithmetic, no
 *     parse helper, no `Number(` call exists in this file (tests/test_v2_structure.cjs section 4).
 *   - the shared selection: clicking a point (or the marked list's own Select control) dispatches
 *     `selection.changed` with surface "quadrant.point"; a selection made anywhere else on the desk
 *     marks the same point here. Selected = 2px outline + a text label + aria-selected; hover = 1px
 *     outline only. Colour never carries either state.
 *   - roving focus over the plotted names, in the declared alphabetical order (SPEC 2: alphabetical
 *     or source-declared order only): one point is in the tab order at a time, ArrowRight/Down and
 *     ArrowLeft/Up step, Home/End jump to the first/last.
 *   - the keyboard lasso CHECKLIST: focus a point -> Space marks or unmarks it; the arrows navigate;
 *     Space toggles; Enter opens the marked list; Escape clears the draft. Every mark is DRAFT
 *     display state held by this view: marking dispatches nothing, filters nothing, and changes no
 *     plotted name and no analytic population (asserted by this node's suite).
 *   - search-to-focus: typing moves focus to the first plotted name that matches. Display only: no
 *     point is ever hidden by it and no reading changes.
 *   - the declared reasons render instead of the surfaces the frozen pack cannot support: no trail
 *     toggle (trails unavailable - no point-in-time history for every plotted observation and no
 *     explicit session control), and no dashed research-guide line (no ledger-bound split threshold
 *     is declared to this bundle). Both come from the model, not from this file.
 *   - the Unplaced (N) list: a name with one declared coordinate is never plotted and is listed here
 *     with its metric-specific exact reason, as the model reports it.
 *
 * Deliberate choices / deviations (all visible in the markup)
 *   a. The plot is a fixed-viewBox svg (grid, ticks, the selected point's label) with a DOM layer of
 *      real >=44px point controls above it. The point buttons are the interactive elements: a pointer
 *      or a touch lands on a true target, and the keyboard walks the same controls. Where two 44px
 *      targets overlap in a crowded corner of a raw linear axis, the later one in DOM order receives
 *      the pointer; the keyboard path (arrows + Home/End + search-to-focus) reaches every name
 *      exactly, and the hovered/focused/selected reading is always printed in the readout line.
 *   b. The selected or focused point's label is svg text inside the plot box, so a long label can
 *      never push the page wider (the svg clips at its own edge). It carries the symbol and both raw
 *      readings, and the same values stand in the readout line in normal flow.
 *   c. This surface declares NO motion of its own: no transition, no animation, no auto-play. The
 *      2px/1px outlines, the label and the state words carry every state change, so
 *      `prefers-reduced-motion: reduce` needs nothing removed and parity is structural.
 *   d. The marks are keyed by symbol in the view (draft display state, like the shell's coach
 *      invoker), never in the store: `quadrant.trails`/`quadrant.axes` stay the only quadrant state
 *      the one store owner carries.
 *
 * Attribution-ID: attr-satmaps-desk-v2-quadrant-semantics-20260921
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else {
    root.DeskV2 = root.DeskV2 || {};
    root.DeskV2.views = root.DeskV2.views || {};
    root.DeskV2.views.quadrant = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var VERSION = "1.0.0";
  var ATTRIBUTION_ID = "attr-satmaps-desk-v2-quadrant-semantics-20260921";
  var MOUNT_ID = "dv2-quadrant";
  var LIST_TITLE = "Marked names - display only";
  var READOUT_IDLE = "Point at a plotted name, or focus the plot and use the arrow keys, to read its two " +
    "declared readings. Enter opens the marked list; Escape clears the marks.";

  function mount(host, options) {
    if (!host || typeof host.appendChild !== "function" || !host.ownerDocument) {
      throw new Error("DeskV2.views.quadrant.mount(host, options): a container element is required");
    }
    var opt = options || {};
    var doc = host.ownerDocument;
    var store = opt.store;
    var payload = opt.payload || null;
    var domain = opt.domain || null;
    var payloadAdapter = opt.payloadAdapter || null;
    var model = opt.model || null;
    if (!store || !model) {
      throw new Error("DeskV2.views.quadrant.mount: the presentation store and the quadrant model are required");
    }

    function el(tag, cls, text) {
      var node = doc.createElement(tag);
      if (cls) node.className = cls;
      if (text !== undefined && text !== null) node.textContent = text;
      return node;
    }
    function esc(s) {
      return String(s).replace(/[&<>"']/g, function (c) {
        return c === "&" ? "&amp;" : c === "<" ? "&lt;" : c === ">" ? "&gt;" : c === '"' ? "&quot;" : "&#39;";
      });
    }
    function att(name, v) {
      return (v === null || v === undefined || v === "") ? "" : " " + name + '="' + esc(v) + '"';
    }
    function setText(node, text) {
      if (node) node.textContent = text === null || text === undefined ? "" : String(text);
    }
    function overlayApi() {
      var win = doc.defaultView;
      return win && win.DeskV2Overlay ? win.DeskV2Overlay : null;
    }
    function overlayIsOpen() {
      var api = overlayApi();
      return !!(api && typeof api.isOpen === "function" && api.isOpen() === true);
    }
    function selectedSymbol() {
      var st = store.getState();
      var pres = st && st.presentation ? st.presentation : null;
      return pres && pres.selectedSymbol ? pres.selectedSymbol : null;
    }

    /* ---------------------------------------------------------------- draft display state
       held by this view only: the hovered name, the focused name, the roving index and the marks. */
    var state = { vm: null, signature: null, hover: null, focus: null, roving: 0, marks: [] };
    var pointNodes = [];
    var labelNodes = {};

    /* ---------------------------------------------------------------- the surface frame */
    var root = el("section", "dv2-quad");
    root.id = "dv2-quad";
    root.setAttribute("data-v2-module", "quadrant");
    root.setAttribute("data-v2-version", VERSION);
    root.setAttribute("data-dv2-state", "pending");
    root.setAttribute("aria-label", "Quadrant - raw tightness against activity");

    var head = el("header", "dv2-quad-head");
    head.appendChild(el("h3", "dv2-quad-title", "Quadrant - raw tightness against activity"));
    var lede = el("p", "dv2-quad-lede", "");
    lede.id = "dv2-quad-lede";
    head.appendChild(lede);
    var rangeLine = el("p", "dv2-quad-range", "");
    rangeLine.id = "dv2-quad-range";
    head.appendChild(rangeLine);
    root.appendChild(head);

    /* the two axis declarations: definition, unit, domain, direction, source and session */
    var axes = el("div", "dv2-quad-axes");
    ["x", "y"].forEach(function (axisId) {
      var block = el("section", "dv2-quad-axis");
      block.setAttribute("data-dv2-axis", axisId);
      block.appendChild(el("h4", "dv2-quad-axis-title", ""));
      block.appendChild(el("p", "dv2-quad-axis-def", ""));
      block.appendChild(el("p", "dv2-quad-axis-meta", ""));
      axes.appendChild(block);
    });
    root.appendChild(axes);

    /* the plot: the svg surface (grid, ticks, the selected point's label) + the point controls */
    var plot = el("div", "dv2-quad-plot");
    plot.id = "dv2-quad-plot";
    var svgHost = el("div", "dv2-quad-svg-host");
    svgHost.id = "dv2-quad-svg-host";
    plot.appendChild(svgHost);
    var pointLayer = el("div", "dv2-quad-points");
    pointLayer.id = "dv2-quad-points";
    pointLayer.setAttribute("role", "group");
    pointLayer.setAttribute("aria-label", "Plotted names");
    plot.appendChild(pointLayer);
    root.appendChild(plot);

    var readout = el("p", "dv2-quad-readout", READOUT_IDLE);
    readout.id = "dv2-quad-readout";
    readout.setAttribute("role", "status");
    readout.setAttribute("aria-live", "polite");
    root.appendChild(readout);

    /* the legend notes: the model owns the sentences, this view only places them */
    var notes = el("div", "dv2-quad-notes");
    root.appendChild(notes);
    var noteNodes = {};
    ["stack", "lasso", "guides", "trails", "scale"].forEach(function (id) {
      var note = el("p", "dv2-quad-note");
      note.setAttribute("data-dv2-note", id);
      noteNodes[id] = note;
      notes.appendChild(note);
    });

    /* search-to-focus: display only */
    var searchRow = el("div", "dv2-quad-search-row");
    var searchLabel = el("label", "dv2-quad-search-label", "Find a plotted name (display only)");
    searchLabel.setAttribute("for", "dv2-quad-search");
    var search = el("input", "dv2-quad-search");
    search.id = "dv2-quad-search";
    search.setAttribute("type", "search");
    search.setAttribute("placeholder", "Type a symbol");
    searchRow.appendChild(searchLabel);
    searchRow.appendChild(search);
    var searchNote = el("p", "dv2-quad-search-note", "Display only: no point is hidden and no reading changes.");
    searchNote.id = "dv2-quad-search-note";
    searchRow.appendChild(searchNote);
    root.appendChild(searchRow);

    /* the lasso checklist's own controls (the keyboard flow is the primary path) */
    var lassoRow = el("div", "dv2-quad-lasso");
    var lassoStatus = el("p", "dv2-quad-lasso-status", "");
    lassoStatus.id = "dv2-quad-lasso-status";
    lassoStatus.setAttribute("role", "status");
    lassoStatus.setAttribute("aria-live", "polite");
    lassoRow.appendChild(lassoStatus);
    var listBtn = el("button", "dv2-quad-btn", "Show marked list (0)");
    listBtn.id = "dv2-quad-lasso-list";
    listBtn.setAttribute("type", "button");
    lassoRow.appendChild(listBtn);
    var clearBtn = el("button", "dv2-quad-btn", "Clear the marks");
    clearBtn.id = "dv2-quad-lasso-clear";
    clearBtn.setAttribute("type", "button");
    lassoRow.appendChild(clearBtn);
    root.appendChild(lassoRow);

    /* the unplaced list */
    var unplaced = el("section", "dv2-quad-unplaced");
    unplaced.id = "dv2-quad-unplaced";
    var unplacedTitle = el("h4", "dv2-quad-unplaced-title", "");
    unplacedTitle.id = "dv2-quad-unplaced-title";
    unplaced.appendChild(unplacedTitle);
    var unplacedBody = el("div", "dv2-quad-unplaced-body");
    unplaced.appendChild(unplacedBody);
    root.appendChild(unplaced);

    /* the raw declaration (closed by default: internal paths and adapter strings live here) */
    var raw = el("details", "dv2-quad-raw");
    raw.appendChild(el("summary", "dv2-quad-raw-summary", "Raw declaration"));
    var rawCode = el("code", "dv2-quad-raw-code", "");
    raw.appendChild(rawCode);
    root.appendChild(raw);

    host.appendChild(root);

    /* ---------------------------------------------------------------- the pop-up (P4-style)
       Build a FRESH body node for every open (the fabric detaches the node it was handed) and hand
       it to the fabric. One deliberate open per action; the fabric owns close/Escape/backdrop. */
    function openMarkedList() {
      var api = overlayApi();
      var vm = state.vm;
      if (!api || !vm) return;
      var body = el("section", "dv2-quad-marked-list");
      body.id = "dv2-quad-marked-list";
      var intro = el("p", "dv2-quad-marked-intro", vm.legend.marksText);
      body.appendChild(intro);
      if (state.marks.length === 0) {
        body.appendChild(el("p", "dv2-quad-marked-empty",
          "No name is marked yet. Focus a plotted name and press Space to mark it; the marks stay a draft " +
          "on this surface."));
      } else {
        state.marks.forEach(function (symbol) {
          var p = model.findPoint(vm, symbol);
          if (!p) return;
          var row = el("div", "dv2-quad-marked-row");
          row.setAttribute("data-dv2-marked-row", symbol);
          row.appendChild(el("p", "dv2-quad-marked-reading", p.reading));
          var btn = el("button", "dv2-quad-btn", "Select " + symbol);
          btn.setAttribute("type", "button");
          btn.setAttribute("data-dv2-marked-select", symbol);
          btn.addEventListener("click", function () { selectPoint(symbol, "quadrant.marked-list"); });
          row.appendChild(btn);
          body.appendChild(row);
        });
      }
      api.open({ title: LIST_TITLE + " (" + String(state.marks.length) + ")", body: body, modal: true });
    }

    /* ---------------------------------------------------------------- interaction */
    function selectPoint(symbol, surface) {
      store.dispatch({ type: "selection.changed", symbol: symbol, surface: surface || "quadrant.point" });
    }
    function setRoving(index) {
      var vm = state.vm;
      if (!vm || !vm.points.length) return;
      if (index < 0) index = 0;
      if (index > vm.points.length - 1) index = vm.points.length - 1;
      state.roving = index;
      var btn = pointNodes[index];
      if (btn && typeof btn.focus === "function") btn.focus();
    }
    function focusSymbol(symbol) {
      var vm = state.vm;
      var p = vm ? model.findPoint(vm, symbol) : null;
      if (!p) return false;
      setRoving(p.index);
      return true;
    }
    function step(delta) {
      var vm = state.vm;
      if (!vm || !vm.points.length) return;
      var next = state.roving + delta;
      if (next < 0) next = 0;
      if (next > vm.points.length - 1) next = vm.points.length - 1;
      if (next === state.roving) return;
      setRoving(next);
    }
    function indexOfSymbol(symbol) {
      var vm = state.vm;
      var p = vm ? model.findPoint(vm, symbol) : null;
      return p ? p.index : -1;
    }
    function symbolAt(index) {
      var vm = state.vm;
      return vm && vm.points[index] ? vm.points[index].symbol : null;
    }
    function toggleMark(symbol) {
      if (!symbol) return;
      var at = state.marks.indexOf(symbol);
      if (at === -1) state.marks.push(symbol);
      else state.marks.splice(at, 1);
      syncStates();
    }
    function clearMarks() {
      if (state.marks.length === 0) return;
      state.marks = [];
      syncStates();
    }
    function onPointKeydown(event) {
      var btn = event.target && event.target.closest ? event.target.closest("[data-dv2-point]") : null;
      if (!btn) return;
      var symbol = btn.getAttribute("data-dv2-point");
      var key = event.key;
      if (key === "ArrowRight" || key === "ArrowDown") { step(1); event.preventDefault(); return; }
      if (key === "ArrowLeft" || key === "ArrowUp") { step(-1); event.preventDefault(); return; }
      if (key === "Home") { setRoving(0); event.preventDefault(); return; }
      if (key === "End") { setRoving(state.vm.points.length - 1); event.preventDefault(); return; }
      if (key === " ") {
        /* SPEC 4.2 forbids the browser's own button activation here: Space marks, it never selects */
        event.preventDefault();
        toggleMark(symbol);
        return;
      }
      if (key === "Enter") {
        event.preventDefault();
        openMarkedList();
        return;
      }
      if (key === "Escape") {
        event.preventDefault();
        clearMarks();
        return;
      }
    }
    function onRootKeydown(event) {
      if (event.key !== "Escape") return;
      if (overlayIsOpen()) return;      /* the fabric owns Escape while a surface is open */
      clearMarks();
    }
    function onSearchInput() {
      var vm = state.vm;
      if (!vm) return;
      var query = search.value === undefined || search.value === null ? "" : String(search.value);
      var matched = query.length === 0 ? null : model.matchSymbol(vm, query);
      if (matched === null) {
        setText(searchNote, query.length === 0
          ? "Display only: no point is hidden and no reading changes."
          : "No plotted name matches \"" + query + "\". Display only: no point is hidden and no reading changes.");
        return;
      }
      focusSymbol(matched);
      setText(searchNote, "Focused " + matched + " on the plot. Display only: no point is hidden and no " +
        "reading changes.");
    }

    search.addEventListener("input", onSearchInput);
    listBtn.addEventListener("click", function () { openMarkedList(); });
    clearBtn.addEventListener("click", function () { clearMarks(); });
    pointLayer.addEventListener("keydown", onPointKeydown);
    pointLayer.addEventListener("focusin", function (event) {
      var btn = event.target && event.target.closest ? event.target.closest("[data-dv2-point]") : null;
      if (!btn) return;
      var symbol = btn.getAttribute("data-dv2-point");
      var at = indexOfSymbol(symbol);
      if (at !== -1) state.roving = at;
      state.focus = symbol;
      syncStates();
    });
    pointLayer.addEventListener("focusout", function () {
      state.focus = null;
      syncStates();
    });
    root.addEventListener("keydown", onRootKeydown);

    /* ---------------------------------------------------------------- the surface build */
    function svgMarkup(vm) {
      var p = vm.plot;
      var s = '<svg class="dv2-quad-svg" viewBox="0 0 ' + esc(String(vm.plot.vbW)) + " " + esc(String(vm.plot.vbH)) +
        '" role="img" aria-hidden="true" focusable="false">';
      s += '<rect class="dv2-quad-frame" x="' + esc(String(p.x)) + '" y="' + esc(String(p.y)) + '" width="' +
        esc(String(p.w)) + '" height="' + esc(String(p.h)) + '" fill="none" stroke="currentColor" stroke-width="1"></rect>';
      vm.ticks.x.concat(vm.ticks.y).forEach(function (t) {
        s += '<line class="dv2-quad-gridline" x1="' + esc(String(t.line.x1)) + '" y1="' + esc(String(t.line.y1)) +
          '" x2="' + esc(String(t.line.x2)) + '" y2="' + esc(String(t.line.y2)) +
          '" stroke="currentColor" stroke-width="1"></line>';
      });
      vm.ticks.x.forEach(function (t) {
        s += '<text class="dv2-quad-tick" data-dv2-tick="x" x="' + esc(String(t.label.x)) + '" y="' +
          esc(String(t.label.y)) + '" text-anchor="' + esc(t.label.anchor) + '">' + esc(t.text) + "</text>";
      });
      vm.ticks.y.forEach(function (t) {
        s += '<text class="dv2-quad-tick" data-dv2-tick="y" x="' + esc(String(t.label.x)) + '" y="' +
          esc(String(t.label.y)) + '" text-anchor="' + esc(t.label.anchor) + '">' + esc(t.text) + "</text>";
      });
      /* the direction captions of both axes: orientation words only - never a boundary */
      vm.plot.captions.forEach(function (c) {
        s += '<text class="dv2-quad-caption" data-dv2-caption="' + esc(c.id) + '" x="' + esc(String(c.x)) +
          '" y="' + esc(String(c.y)) + '" text-anchor="' + esc(c.anchor) + '">' + esc(c.text) + "</text>";
      });
      /* the dot of every plotted name (display geometry only: the dot carries no state and no
         reading on its own - the outline, the label and aria-selected carry the states) */
      s += '<g class="dv2-quad-marks">';
      vm.points.forEach(function (pt) {
        s += '<circle class="dv2-quad-mark" data-dv2-dot="' + esc(pt.symbol) + '" cx="' +
          esc(String(pt.vb.x)) + '" cy="' + esc(String(pt.vb.y)) + '" r="5"></circle>';
      });
      s += "</g>";
      s += '<g class="dv2-quad-labels">';
      vm.points.forEach(function (pt) {
        s += '<text class="dv2-quad-point-label" data-dv2-label="' + esc(pt.symbol) + '" x="' +
          esc(String(pt.vbLabel.x)) + '" y="' + esc(String(pt.vbLabel.y)) + '" text-anchor="' +
          esc(pt.vbLabel.anchor) + '"></text>';
      });
      s += "</g></svg>";
      return s;
    }

    function rebuild(vm) {
      lede.textContent = vm.legend.boundaryText;
      setText(rangeLine, vm.legend.rangeText);
      root.setAttribute("data-dv2-state", String(vm.availability));
      root.setAttribute("data-dv2-plotted", String(vm.counts.plotted));
      root.setAttribute("data-dv2-unplaced", String(vm.counts.unplacedCount));
      root.setAttribute("data-dv2-session", String(vm.session));

      var blocks = axes.querySelectorAll("[data-dv2-axis]");
      ["x", "y"].forEach(function (axisId, i) {
        var vmAxis = vm.axes[axisId];
        var block = blocks[i];
        setText(block.querySelector(".dv2-quad-axis-title"),
          axisId + " axis - " + String(vmAxis.label) + (vmAxis.reversed ? " (reversed)" : ""));
        setText(block.querySelector(".dv2-quad-axis-def"), vmAxis.definition);
        setText(block.querySelector(".dv2-quad-axis-meta"),
          "unit: " + String(vmAxis.unit) + " - domain: " + String(vmAxis.domainText) +
          " (the session's available domain of the plotted names) - direction: " + String(vmAxis.direction) +
          " - source: " + String(vmAxis.sourcePlain) + " - session: " + String(vmAxis.session) +
          (vmAxis.window === null ? "" : " - declared window: " + String(vmAxis.window)));
      });

      svgHost.innerHTML = svgMarkup(vm);
      labelNodes = {};
      Array.prototype.forEach.call(svgHost.querySelectorAll("[data-dv2-label]"), function (n) {
        labelNodes[n.getAttribute("data-dv2-label")] = n;
      });

      pointLayer.textContent = "";
      pointNodes = [];
      vm.points.forEach(function (pt) {
        var btn = el("button", "dv2-quad-point");
        btn.setAttribute("type", "button");
        btn.setAttribute("data-dv2-point", pt.symbol);
        btn.setAttribute("data-dv2-raw-x", String(pt.x.value));
        btn.setAttribute("data-dv2-raw-y", String(pt.y.value));
        btn.setAttribute("data-dv2-index", String(pt.index));
        btn.setAttribute("aria-selected", selectedSymbol() === pt.symbol ? "true" : "false");
        btn.setAttribute("aria-label", pt.ariaLabel);
        btn.setAttribute("tabindex", pt.index === state.roving ? "0" : "-1");
        btn.setAttribute("style", "left:" + String(pt.left) + ";top:" + String(pt.top));
        btn.addEventListener("click", function () { selectPoint(pt.symbol, "quadrant.point"); });
        btn.addEventListener("pointerover", function () { state.hover = pt.symbol; syncStates(); });
        btn.addEventListener("pointerout", function () { if (state.hover === pt.symbol) state.hover = null; syncStates(); });
        btn.addEventListener("focus", function () { state.roving = pt.index; });
        pointNodes.push(btn);
        pointLayer.appendChild(btn);
      });

      setText(noteNodes.stack, vm.legend.notes.filter(function (n) { return n.id === "stack"; })[0].text);
      setText(noteNodes.lasso, vm.legend.notes.filter(function (n) { return n.id === "lasso"; })[0].text);
      setText(noteNodes.guides, vm.legend.guides.reason);
      setText(noteNodes.trails, vm.legend.trails.reason);
      setText(noteNodes.scale, vm.legend.notes.filter(function (n) { return n.id === "scale"; })[0].text);

      setText(unplacedTitle, vm.unplacedTitle);
      unplacedBody.textContent = "";
      if (vm.unplaced.length === 0) {
        unplacedBody.appendChild(el("p", "dv2-quad-unplaced-empty", vm.unplacedEmptyText));
      } else {
        var list = el("ul", "dv2-quad-unplaced-list");
        vm.unplaced.forEach(function (row) {
          var item = el("li", "dv2-quad-unplaced-row");
          item.setAttribute("data-dv2-unplaced", row.symbol);
          item.appendChild(el("p", "dv2-quad-unplaced-symbol", row.symbol + " - " + row.reason));
          list.appendChild(item);
        });
        unplacedBody.appendChild(list);
      }

      setText(rawCode, "source files: design/prototype/rts_histories.js (raw " + String(vm.axes.x.metricKey) +
        " leaf, read through design/desk_v2/adapters/payload_adapter.js, metric key " + String(vm.axes.x.metricKey) +
        ", declared window " + String(vm.axes.x.window) + ") and design/prototype/rts_data.js (declared " +
        String(vm.axes.y.metricKey) + " leaf). x readings: " + vm.points.map(function (pt) {
          return pt.symbol + "=" + String(pt.x.value);
        }).join(", ") + ". y readings: " + vm.points.map(function (pt) {
          return pt.symbol + "=" + String(pt.y.value);
        }).join(", ") + ". Declaration notes: " + (vm.points[0] ? String(vm.points[0].x.reason) + " / " +
          String(vm.points[0].y.reason) : "no plotted name") + ". Unplaced: " +
        (vm.unplaced.length === 0 ? "none on this pack" : vm.unplaced.map(function (r) {
          return r.symbol + ": " + r.reason;
        }).join(" | ")));
    }

    function markCount() { return state.marks.length; }
    function lassoText() {
      if (markCount() === 0) {
        return "No name is marked. Marking changes no reading, no order and no filter - it is a draft on " +
          "this surface only.";
      }
      return String(markCount()) + " marked: " + state.marks.join(", ") +
        ". Marking changes no reading, no order and no filter - it is a draft on this surface only.";
    }
    function readoutText() {
      var vm = state.vm;
      if (!vm) return READOUT_IDLE;
      var symbol = state.hover || state.focus || selectedSymbol();
      var p = symbol ? model.findPoint(vm, symbol) : null;
      if (!p) return READOUT_IDLE;
      var lead = state.hover === p.symbol ? "Hover" : (state.focus === p.symbol ? "Focus" :
        (selectedSymbol() === p.symbol ? "Selected" : "Read"));
      return lead + ": " + p.symbol + " - " + String(p.x.label) + " " + String(p.x.value) + " (" +
        String(p.x.unit) + ", session " + String(p.x.session) + ") - " + String(p.y.label) + " " +
        String(p.y.value) + " (" + String(p.y.key) + ", declared per name" +
        (state.marks.indexOf(p.symbol) !== -1 ? ", marked" : "") + ")";
    }

    function syncStates() {
      var vm = state.vm;
      if (!vm) return;
      var selected = selectedSymbol();
      pointNodes.forEach(function (btn, i) {
        var pt = vm.points[i];
        var isSel = selected === pt.symbol;
        var isHover = state.hover === pt.symbol;
        var isFocus = state.focus === pt.symbol;
        var isMarked = state.marks.indexOf(pt.symbol) !== -1;
        btn.setAttribute("aria-selected", isSel ? "true" : "false");
        btn.setAttribute("data-dv2-hover", isHover ? "true" : "false");
        btn.setAttribute("data-dv2-focused", isFocus ? "true" : "false");
        btn.setAttribute("data-dv2-marked", isMarked ? "true" : "false");
        btn.setAttribute("tabindex", i === state.roving ? "0" : "-1");
        var label = labelNodes[pt.symbol];
        if (label) setText(label, (isSel || isFocus) ? pt.shortLabel : "");
      });
      pointLayer.setAttribute("data-dv2-roving", symbolAt(state.roving) === null ? "" : symbolAt(state.roving));
      root.setAttribute("data-dv2-hover", state.hover === null ? "" : state.hover);
      root.setAttribute("data-dv2-selected", selected === null ? "" : selected);
      root.setAttribute("data-dv2-marks", String(markCount()));
      setText(readout, readoutText());
      setText(lassoStatus, lassoText());
      setText(listBtn, "Show marked list (" + String(markCount()) + ")");
    }

    function signatureOf(vm) {
      return [String(vm.availability), String(vm.session), String(vm.domain.x.text), String(vm.domain.y.text),
        String(vm.counts.plotted), String(vm.counts.unplacedCount), vm.order.join(","),
        String(vm.legend.trails.reason)].join("\u0000");
    }

    function render(stateIn, intent) {
      lastIntent = intent === undefined ? lastIntent : intent;
      var vm = model.scatter(payload, payloadAdapter, domain);
      state.vm = vm;
      var signature = signatureOf(vm);
      if (signature !== state.signature) {
        state.signature = signature;
        rebuild(vm);
      }
      /* the roving index clamps to the plotted set (a rebuild may change the population) */
      if (vm.points.length === 0) state.roving = 0;
      else if (state.roving > vm.points.length - 1) state.roving = vm.points.length - 1;
      /* drop marks for names that are no longer plotted: the list never claims an unplotted name */
      state.marks = state.marks.filter(function (symbol) { return model.findPoint(vm, symbol) !== null; });
      syncStates();
      return { plotted: vm.counts.plotted, unplaced: vm.counts.unplacedCount, marks: markCount(),
        availability: vm.availability };
    }

    var lastIntent = null;
    render(store.getState(), null);

    return {
      version: VERSION,
      attributionId: ATTRIBUTION_ID,
      update: function (stateIn, intent) { render(stateIn, intent); },
      render: function () { return render(store.getState(), null); },
      state: function () {
        return { plotted: state.vm ? state.vm.counts.plotted : 0, roving: state.roving,
          hover: state.hover, focus: state.focus, marks: state.marks.slice(), lastIntent: lastIntent };
      },
      focusSymbol: focusSymbol,
      toggleMark: toggleMark,
      clearMarks: clearMarks,
      openMarkedList: openMarkedList,
      model: function () { return state.vm; },
      destroy: function () {
        if (root.parentNode) root.parentNode.removeChild(root);
      }
    };
  }

  /* ------------------------------------------------------------------ boot wiring
     The quadrant claims the shell's Research-tab mount point (#dv2-quadrant) and subscribes to the
     one presentation store. Nothing is mounted while the mount point is absent. */
  function install(options) {
    var opt = options || {};
    var scope = opt.window || (typeof window !== "undefined" ? window : null);
    var doc = opt.document || (scope && scope.document ? scope.document : null);
    var ns = opt.namespace || (scope && scope.DeskV2 ? scope.DeskV2 : null);
    var app = opt.app || (ns && ns.app ? ns.app : null);
    if (!doc || !ns || !app || !app.store) {
      return { mounted: false, reason: "the presentation store or the document is missing; the quadrant is not mounted" };
    }
    var host = doc.querySelector("#" + MOUNT_ID);
    if (!host) {
      return { mounted: false, reason: "the Research tab's mount point (#" + MOUNT_ID + ") is missing; " +
        "the quadrant is not mounted" };
    }
    var handle = mount(host, {
      store: app.store, payload: app.payload, domain: ns.DomainAdapter,
      payloadAdapter: ns.PayloadAdapter, model: ns.QuadrantModel
    });
    app.store.subscribe(function (out) { handle.update(out.state, out.intent); });
    if (ns.views) ns.views.quadrant.handle = handle;
    return { mounted: true, handle: handle, host: host };
  }

  return { mount: mount, install: install, VERSION: VERSION, ATTRIBUTION_ID: ATTRIBUTION_ID, MOUNT_ID: MOUNT_ID };
});
