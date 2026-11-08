"use strict";
/**
 * views/heat_hero.js - Desk v2 flat heat hero (build-graph node HEAT_FLAT_HERO; SPEC section 5
 * "Theme and industry heatmap" / "Coverage and degenerate scale", section 4.2 shared selection).
 *
 * Scope of this view
 *   - the EOD hero surface: compact cohort/coverage context, the seven-lens control, the fixed
 *     colour-scale legend, and the FLAT readable tile surface: industry groups (alphabetical) each
 *     with their declared sub-industry tiles. Every tile carries its name, the one selected lens
 *     reading the pack declares for that group, that reading's source quality, the declared detector
 *     evidence and eligible / total / coverage;
 *   - drill: click/tap SELECTS a tile, Enter DRILLS into it (industry -> sub-industry -> the names
 *     it declares), the breadcrumb and Back restore the stable parent, and selecting a constituent
 *     opens it in the candidate workspace (it never records anything by itself);
 *   - the display filter is honoured as DECLARED: it hides tiles, never a number;
 *   - Inspect: every tile and every constituent row carries an always-visible Inspect control that
 *     opens that item's own declared component evidence (click/Enter opens, Escape closes and
 *     returns focus to the control that opened it).
 *
 * Boundaries
 *   - this view computes NO metric and performs NO arithmetic: every value, count, ratio and colour
 *     index arrives from `DeskV2.HeatModel` (pure, DOM-free) or the audited adapters. The view
 *     formats and places; it never derives (tests/test_v2_structure.cjs section 4);
 *   - colour comes from the fixed colour-scale artifact through the model: the tile fill is the
 *     artifact's own palette stop for the value in the artifact's own domain. Nothing rescales, and
 *     a neutral tile always says why (missing metadata, a null domain, a single-value range or a
 *     missing reading);
 *   - every DOM query it makes is v2-scoped, and it renders no internal id into reading copy: the
 *     raw drills sit in CLOSED disclosures, the technical wording lives in the scale legend;
 *   - one declared store, no view state that changes a rendered fact: the lens, the drill level, the
 *     open Inspect region and the roving-focus id are UI position, exactly like the shell's coach.
 *
 * DECLARED DEVIATION (reported to the orchestrator): the lens control dispatches `metric.changed`
 * with the lens's declared metric key for every lens whose key the payload can label or that reads
 * as plain language. The Change lens is the single exception: its declared key carries an internal
 * token, and the shell's own undeclared-key fallback prints the raw key into the source strip
 * ("no declared metric for key ..."), so the desk withholds that key instead of leaking it into the
 * chrome (the shell is not this view's file). The hero still reports the lens and its declared key
 * on the tiles; the shell chrome stays jargon-clean, which the suite asserts.
 *
 * DESIGN-REVIEW PASS (F15/F16/F17, same slice, same day). Composition and copy only - no number,
 * count, ratio, colour index or wording owned by the payload changed:
 *   F15 the hero opens the tile surface inside the first 1440x900 viewport. One-sentence lede; the
 *       lens label and its note share one heading row; the legend keeps its swatch ramp, its declared
 *       range line and its how-to-read line while the metadata pairs move into the closed "Scale
 *       details" disclosure; the cohort disclosure and the two raw drills sit BELOW the first tile
 *       group; at the flat root the crumb row and the Back row take no space (there is nowhere to go);
 *       the group name and the group's declared reading share one heading line;
 *   F16 the legend is adaptive: the direction sentence appears only while a scale is actually in
 *       effect (model.scaleLive), and with no declared range the line says so, the ramp is marked
 *       not-in-effect and the artifact's own reason stays on the range line;
 *   F17 the coverage reason names the side the pack does NOT declare: a declared denominator with no
 *       declared per-name reading says exactly that; "unknown denominator" is reserved for a
 *       denominator the pack leaves undeclared. The reason is the model's own field, mirrored in a
 *       data attribute so the suite reads what the reader reads.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else {
    root.DeskV2 = root.DeskV2 || {};
    root.DeskV2.views = root.DeskV2.views || {};
    root.DeskV2.views.heat_hero = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var VERSION = "desk_v2.views.heat_hero.v1";
  var ATTRIBUTION_ID = "attr-satmaps-desk-v2-heat-flat-hero-20260921";
  var BLANK = "\u2014";
  var LEVELS = ["all", "industry", "sub-industry"];
  /* the reading the Coverage lens measures: the pack's own declared strength reading */
  var COVERAGE_OF_KEY = "rs63_pp";

  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function textOf(v) { return v === null || v === undefined ? null : String(v); }
  function el(doc, tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function figureText(value) {
    /* display formatting only: the adapter's own value, never re-derived */
    var s = textOf(value);
    return s === null || s.length === 0 ? BLANK : s;
  }
  function isTypingTarget(node) {
    if (!node || !node.tagName) return false;
    var tag = String(node.tagName).toUpperCase();
    return tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA" || node.isContentEditable === true;
  }

  /* ---------------------------------------------------------------- mount */
  function mount(host, options) {
    if (!host || !host.ownerDocument) throw new Error("DeskV2.views.heat_hero.mount(host, options): a host element is required");
    var opts = options || {};
    var doc = host.ownerDocument;
    var scope = doc.defaultView || null;
    var store = opts.store;
    var payload = opts.payload || null;
    var domain = opts.domain || null;
    var payloadAdapter = opts.payloadAdapter || null;
    var model = opts.model || (scope && scope.DeskV2 ? scope.DeskV2.HeatModel : null);
    var registry = opts.registry || (domain && Array.isArray(domain.LENS_REGISTRY) ? domain.LENS_REGISTRY : []);
    /* THEME_HEAT_SEMANTICS: the declared descriptive reducers (modules/analytics_reducers.js, loaded
       as a plain script BEFORE this view) are handed to the display model as data. The view never
       calls a reducer itself and never computes a reading - it only passes the module through. */
    var analytics = opts.analytics || (scope && scope.DeskV2Analytics ? scope.DeskV2Analytics : null);
    if (!store) throw new Error("DeskV2.views.heat_hero.mount: the presentation store is required");
    if (!model) throw new Error("DeskV2.views.heat_hero.mount: DeskV2.HeatModel is required");

    /* ---- view-local UI position only (never a rendered fact) ---- */
    var lensId = "strength";
    var lastSeenMetric = null;    /* the store metric this view last followed (lens sync guard) */
    var lastSignature = null;     /* what the current DOM was built for (see signatureOf) */
    var level = { kind: "all", id: null, name: null, parentId: null };
    var openDetailId = null;      /* the Inspect region that is open, or null */
    var openDetailOwner = null;   /* the control that opened it (focus returns here) */
    var rovingId = null;
    var lastIntent = null;

    function artifactOf() {
      /* read lazily on every render, so the artifact stays the single source of the scale */
      return scope && scope.DeskV2ColourScales ? scope.DeskV2ColourScales : null;
    }
    function modelCtx() {
      /* the model's declared inputs: the reducers module, the fixed colour-scale artifact and the
         domain adapter (for the payload's own metric descriptor). Passed as data - the view reads
         nothing out of it and computes nothing. */
      return { analytics: analytics, artifact: artifactOf(), domain: domain };
    }
    /* Source-quality tokens, glossed in plain words for reading copy. The payload's own legend text
       (which names the build script) stays in the closed raw drill: internal file names never enter
       reading copy. A token the pack does not gloss is reported verbatim - the desk invents nothing. */
    var TOKEN_GLOSS = {
      real: "copied unchanged from a source file",
      derived: "computed by the pack from real inputs (formula declared)",
      calibrated: "carried by a ledger-approved experiment (its study is recorded)",
      fixture: "synthetic prototype state, not calibrated and not production evidence",
      unavailable: "the source does not carry it and no approved policy supplies it"
    };
    function legendOf(token) {
      var legend = payloadAdapter && typeof payloadAdapter.provenanceLegendOf === "function"
        ? payloadAdapter.provenanceLegendOf(payload) : null;
      var known = TOKEN_GLOSS[token] !== undefined ? TOKEN_GLOSS[token] : null;
      if (known !== null) return String(token) + " \u2014 " + known;
      var declared = legend && textOf(legend[token]) !== null ? textOf(legend[token]) : null;
      return declared === null ? String(token) : String(token) + " \u2014 " + String(declared);
    }
    /* the cohort basis, in plain words for the legend; the artifact's exact wording is kept verbatim
       in the legend's data attribute and in the closed raw drill. */
    var COHORT_PLAIN = "top-4 stocks per industry, frozen at the last covered session";
    function lensDecls() {
      /* the seven lenses as the frozen registry declares them, in SPEC order */
      return model.LENS_IDS.map(function (id) {
        var declared = registry.filter(function (l) { return l.id === id; })[0] || null;
        var rule = model.lensRule(id);
        return {
          id: id,
          label: declared && textOf(declared.label) !== null ? String(declared.label) : (rule ? rule.label : id),
          metricKey: declared && textOf(declared.metricKey) !== null ? String(declared.metricKey) : (rule ? rule.metricKey : null),
          note: rule && textOf(rule.note) !== null ? rule.note : null
        };
      });
    }
    function findLensDecl(id) {
      var list = lensDecls();
      return list.filter(function (l) { return l.id === id; })[0] || list[0];
    }
    function lensForMetric(key) {
      var hit = lensDecls().filter(function (l) { return l.metricKey === key; })[0];
      return hit ? hit.id : null;
    }
    /* the ONE declared rule that keeps the shell chrome clean (see the view header): a lens whose
       metric key the payload cannot label keeps the last live metric instead of printing an
       internal token into the shell's source strip. */
    function storeKeyAllowed(decl) {
      var key = decl && decl.metricKey;
      if (textOf(key) === null) return false;
      var desc = domain && typeof domain.metricDescriptor === "function" ? domain.metricDescriptor(key) : null;
      if (desc) return true;
      return String(key).indexOf("rs63") === -1 && String(key).indexOf("rts_") === -1 &&
        String(key).indexOf("V00") === -1 && String(key).indexOf("_pp") === -1;
    }

    /* ---------------------------------------------------------------- skeleton */
    var root = el(doc, "section", "dv2-heat");
    root.id = "dv2-heat";
    root.setAttribute("data-dv2-view", "heat");
    root.setAttribute("data-dv2-heat-level", "all");
    root.setAttribute("data-dv2-heat-lens", "strength");
    root.setAttribute("data-dv2-heat-focus", "");
    root.setAttribute("aria-labelledby", "dv2-heat-title");

    var title = el(doc, "h2", "dv2-panel-title", "Industry heat \u2014 end of day");
    title.id = "dv2-heat-title";
    root.appendChild(title);

    /* F15 (design review): ONE sentence, so the tile surface starts inside the first 900px viewport
       instead of being pushed below it by hero furniture. */
    var lede = el(doc, "p", "dv2-heat-lede",
      "One tile per sub-industry: click to select it, Enter to look inside, I for its evidence.");
    lede.id = "dv2-heat-lede";
    root.appendChild(lede);

    /* The cohort disclosure keeps the model's full declared wording, but it is placed BELOW the first
       tile group by renderBody (F15): reading context no longer sits between the reader and the tiles. */
    var coverage = el(doc, "p", "dv2-heat-coverage", "");
    coverage.id = "dv2-heat-coverage";

    /* lens control: the section label and its note share ONE heading row (F15).
       F18: the heading names what the control DOES. It was labelled "Lens", which collided with the
       shell's own status cell ("Lens" = the layout lens, e.g. "Flat") while this control actually
       dispatches metric.changed - a reader who met both words read two different things. The seven
       pill labels below are unchanged. */
    var lensBand = el(doc, "div", "dv2-heat-band");
    var lensHead = el(doc, "div", "dv2-heat-band-head");
    var lensHeading = el(doc, "h3", "dv2-heat-band-title", "Read tiles by");
    lensHeading.id = "dv2-heat-lens-title";
    lensBand.setAttribute("aria-labelledby", "dv2-heat-lens-title");
    lensHead.appendChild(lensHeading);
    lensHead.appendChild(el(doc, "p", "dv2-heat-band-note",
      "The selected lens drives the colour on every tile; it changes what is read, never who is in the cohort."));
    lensBand.appendChild(lensHead);
    var lensRow = el(doc, "div", "dv2-heat-lenses");
    lensRow.id = "dv2-heat-lenses";
    lensRow.setAttribute("role", "group");
    lensRow.setAttribute("aria-label", "Heat lens (one metric drives the colour)");
    lensBand.appendChild(lensRow);
    root.appendChild(lensBand);

    /* the fixed colour-scale legend: the swatch ramp, the declared range line and the how-to-read
       line stay VISIBLE; the metadata pairs (metric, version, range, palette, validity) move into the
       closed "Scale details" disclosure below them (F15). The ramp itself is marked not-in-effect
       whenever the selected lens declares no usable range (F16). */
    var scaleSec = el(doc, "section", "dv2-heat-scale");
    scaleSec.id = "dv2-heat-scale";
    scaleSec.setAttribute("aria-labelledby", "dv2-heat-scale-title");
    var scaleTitle = el(doc, "h3", "dv2-heat-band-title", "Colour scale \u2014 one metric, fixed for this version");
    scaleTitle.id = "dv2-heat-scale-title";
    scaleSec.appendChild(scaleTitle);
    /* F18: the caption alone read ambiguously beside the pill row's blurb, so the legend states what
       is fixed and what is chosen. Additive only: the caption above stays verbatim, and no number,
       range, palette stop or reason moves - this line only says which part of the legend is the
       fixed artifact and which part the reader picks. */
    var scaleClarify = el(doc, "p", "dv2-heat-scale-clarify",
      "The scale definition is fixed for this bundle; the pill row above chooses which declared metric it reads.");
    scaleClarify.id = "dv2-heat-scale-clarify";
    scaleSec.appendChild(scaleClarify);
    var scaleHead = el(doc, "div", "dv2-heat-scale-head");
    var scaleRamp = el(doc, "div", "dv2-heat-ramp");
    scaleRamp.id = "dv2-heat-ramp";
    scaleHead.appendChild(scaleRamp);
    var scaleRampNote = el(doc, "p", "dv2-heat-ramp-note", "palette declared \u2014 not in effect");
    scaleRampNote.id = "dv2-heat-ramp-note";
    scaleRampNote.hidden = true;
    scaleHead.appendChild(scaleRampNote);
    scaleSec.appendChild(scaleHead);
    var scaleNote = el(doc, "p", "dv2-heat-scale-note", "");
    scaleNote.id = "dv2-heat-scale-note";
    scaleSec.appendChild(scaleNote);
    var scaleKey = el(doc, "p", "dv2-heat-scale-key", "");
    scaleKey.id = "dv2-heat-scale-key";
    scaleSec.appendChild(scaleKey);
    var scaleDisclosures = el(doc, "div", "dv2-heat-scale-disclosures");
    var scaleDetails = el(doc, "details", "dv2-heat-raw");
    scaleDetails.appendChild(el(doc, "summary", "dv2-heat-raw-summary", "Scale details"));
    var scaleFacts = el(doc, "p", "dv2-heat-scale-facts");
    scaleFacts.id = "dv2-heat-scale-facts";
    scaleDetails.appendChild(scaleFacts);
    scaleDisclosures.appendChild(scaleDetails);
    var scaleRaw = el(doc, "details", "dv2-heat-raw");
    scaleRaw.appendChild(el(doc, "summary", "dv2-heat-raw-summary", "Exact scale metadata"));
    var scaleRawCode = el(doc, "code", "dv2-heat-raw-code", "");
    scaleRawCode.id = "dv2-heat-scale-raw";
    scaleRaw.appendChild(scaleRawCode);
    scaleDisclosures.appendChild(scaleRaw);
    scaleSec.appendChild(scaleDisclosures);
    root.appendChild(scaleSec);

    /* drill path */
    var crumbNav = el(doc, "nav", "dv2-heat-crumbs");
    crumbNav.id = "dv2-heat-crumbs";
    crumbNav.setAttribute("aria-label", "Industry drill path");
    root.appendChild(crumbNav);
    var backRow = el(doc, "div", "dv2-heat-back-row");
    var backBtn = el(doc, "button", "dv2-heat-back", "Back");
    backBtn.setAttribute("type", "button");
    backBtn.setAttribute("data-dv2-back", "1");
    backBtn.hidden = true;
    backRow.appendChild(backBtn);
    root.appendChild(backRow);

    /* the tile/name surface */
    var body = el(doc, "div", "dv2-heat-body");
    body.id = "dv2-heat-body";
    root.appendChild(body);

    var display = el(doc, "p", "dv2-heat-display", "");
    display.id = "dv2-heat-display";
    root.appendChild(display);

    host.appendChild(root);

    /* ---------------------------------------------------------------- helpers */
    function dismissOpenDetail() {
      openDetailId = null;
      openDetailOwner = null;
    }
    function closeOpenDetail() {
      openDetailId = null;
    }
    function activeDescriptor() {
      var a = doc.activeElement;
      if (!a || !a.getAttribute) return null;
      if (a.getAttribute("data-dv2-lens") !== null) return { kind: "lens", id: a.getAttribute("data-dv2-lens") };
      if (a.getAttribute("data-dv2-tile-select") !== null) return { kind: "tile", id: a.getAttribute("data-dv2-tile-select") };
      if (a.getAttribute("data-dv2-inspect") !== null) return { kind: "inspect", id: a.getAttribute("data-dv2-inspect") };
      if (a.getAttribute("data-dv2-name-select") !== null) return { kind: "name-select", id: a.getAttribute("data-dv2-name-select") };
      if (a.getAttribute("data-dv2-name-inspect") !== null) return { kind: "name-inspect", id: a.getAttribute("data-dv2-name-inspect") };
      if (a.getAttribute("data-dv2-industry-open") !== null) return { kind: "industry-open", id: a.getAttribute("data-dv2-industry-open") };
      if (a.getAttribute("data-dv2-crumb") !== null) return { kind: "crumb", id: a.getAttribute("data-dv2-crumb") };
      if (a.getAttribute("data-dv2-back") !== null) return { kind: "back", id: "1" };
      return null;
    }
    function restoreFocus(desc) {
      if (!desc) return;
      var sel = null;
      if (desc.kind === "lens") sel = '[data-dv2-lens="' + desc.id + '"]';
      else if (desc.kind === "tile") sel = '[data-dv2-tile-select="' + desc.id + '"]';
      else if (desc.kind === "inspect") sel = '[data-dv2-inspect="' + desc.id + '"]';
      else if (desc.kind === "name-select") sel = '[data-dv2-name-select="' + desc.id + '"]';
      else if (desc.kind === "name-inspect") sel = '[data-dv2-name-inspect="' + desc.id + '"]';
      else if (desc.kind === "industry-open") sel = '[data-dv2-industry-open="' + desc.id + '"]';
      else if (desc.kind === "crumb") sel = '[data-dv2-crumb="' + desc.id + '"]';
      else if (desc.kind === "back") sel = "[data-dv2-back]";
      var node = sel ? root.querySelector(sel) : null;
      if (node && typeof node.focus === "function") node.focus();
    }

    /* ---------------------------------------------------------------- event handlers */
    /* one re-render entry point: every path reads the store fresh (a bare render() would pass
       `undefined` state, and the view never owns the state anyway).
       WIRING FIX (EOD_THEME_HERO slice): the local re-render must NOT pass a null intent. Every
       local path that re-draws (drill, Back, breadcrumb, lens) dispatches FIRST and then re-draws,
       so a null here erased the very intent the view had just produced - `state().lastIntent`
       (the view's declared observation surface) reported null for exactly the drill/entry events
       the umbrella node's acceptance reads. Passing `undefined` keeps the intent render() already
       recorded (`intent === undefined ? lastIntent : intent`). */
    function draw() { return render(store.getState(), undefined); }
    /* selection and disclosure are updated IN PLACE: a click never destroys the control that was
       clicked, so focus, hover and the browser's own activation all survive the update */
    function syncSelection() {
      var state = store.getState();
      var symbol = state.presentation.selectedSymbol;
      var theme = state.presentation.selectedThemeId;
      Array.from(root.querySelectorAll("[data-dv2-tile]")).forEach(function (li) {
        var main = li.querySelector("[data-dv2-tile-select]");
        if (!main) return;
        var isSel = theme === li.getAttribute("data-dv2-tile");
        main.setAttribute("aria-selected", isSel ? "true" : "false");
        var label = li.querySelector(".dv2-heat-tile-selected");
        if (label) label.hidden = !isSel;
      });
      Array.from(root.querySelectorAll("[data-dv2-name]")).forEach(function (li) {
        var pick = li.querySelector("[data-dv2-name-select]");
        if (!pick) return;
        pick.textContent = symbol === li.getAttribute("data-dv2-name") ? "Selected" : "Select this name";
      });
    }
    function syncInspect() {
      Array.from(root.querySelectorAll("[data-dv2-inspect]")).forEach(function (btn) {
        var id = btn.getAttribute("data-dv2-inspect");
        var detail = doc.getElementById(btn.getAttribute("aria-controls"));
        btn.setAttribute("aria-expanded", openDetailId === id ? "true" : "false");
        if (detail) detail.hidden = openDetailId !== id;
      });
      Array.from(root.querySelectorAll("[data-dv2-name-inspect]")).forEach(function (btn) {
        var id = "name:" + btn.getAttribute("data-dv2-name-inspect");
        var detail = doc.getElementById(btn.getAttribute("aria-controls"));
        btn.setAttribute("aria-expanded", openDetailId === id ? "true" : "false");
        if (detail) detail.hidden = openDetailId !== id;
      });
    }
    function dispatchEvent(event) {
      var out = store.dispatch(event);
      lastIntent = out && out.intent ? out.intent : null;
      return out;
    }
    function selectTile(id, parentId) {
      dispatchEvent({ type: "theme.drilled", themeId: id, parentId: parentId, surface: "heat.tile" });
    }
    function drillTo(id, parentId, kind, name) {
      dispatchEvent({ type: "theme.drilled", themeId: id, parentId: parentId, surface: "heat.drill" });
      level = { kind: kind, id: id, name: name, parentId: parentId };
      dismissOpenDetail();
      draw();
      var head = root.querySelector(".dv2-heat-group-name");
      if (head && typeof head.focus === "function") head.focus();
    }
    function goBack() {
      if (level.kind === "sub-industry") {
        drillTo(level.parentId, null, "industry", null);
        return;
      }
      level = { kind: "all", id: null, name: null, parentId: null };
      dismissOpenDetail();
      draw();
      var all = root.querySelector('[data-dv2-crumb="all"]');
      if (all && typeof all.focus === "function") all.focus();
    }
    function toggleInspect(ownerId, ownerKind) {
      if (openDetailId === ownerId) {
        dismissOpenDetail();
        syncInspect();
        restoreFocus({ kind: ownerKind, id: ownerId });
        return;
      }
      openDetailId = ownerId;
      openDetailOwner = { kind: ownerKind, id: ownerId };
      syncInspect();
    }
    function selectName(symbol) {
      dispatchEvent({ type: "selection.changed", symbol: symbol, surface: "heat.name" });
    }
    function tileControls() {
      /* the roving group: the tiles themselves, in render order. Tab keeps exactly ONE stop (the
         current roving tile); each tile's Inspect affordance is opened with the documented `I`
         shortcut (aria-keyshortcuts), so a keyboard reader reaches the evidence without adding a
         Tab stop per tile - the shell's own gate walks the Tab order from the hero onward. */
      return Array.from(root.querySelectorAll("[data-dv2-tile-select]"))
        .filter(function (n) { return n.getClientRects().length > 0 && !n.disabled; });
    }
    function setAnchor(nodes, node) {
      nodes.forEach(function (n) { n.setAttribute("tabindex", n === node ? "0" : "-1"); });
      rovingId = node === null ? rovingId : (node.getAttribute("data-dv2-tile-select") || rovingId);
      if (node && typeof node.focus === "function") node.focus();
    }
    function moveFocus(step) {
      var nodes = tileControls();
      if (!nodes.length) return;
      var at = nodes.indexOf(doc.activeElement);
      var next = at === -1 ? (step > 0 ? 0 : nodes.length - 1) : (at + step + nodes.length) % nodes.length;
      setAnchor(nodes, nodes[next]);
    }
    function onKeydown(event) {
      var key = event.key;
      var target = event.target;
      /* dismissal first: Escape is never a shortcut letter and works from anywhere in the hero */
      if (key === "Escape") {
        if (openDetailId !== null) {
          var owner = openDetailOwner;
          dismissOpenDetail();
          syncInspect();
          if (owner) restoreFocus(owner);
          else if (target && typeof target.focus === "function") target.focus();
          return;
        }
        return;
      }
      if (isTypingTarget(target)) return;
      var tileSelect = target && target.getAttribute ? target.getAttribute("data-dv2-tile-select") : null;
      if (key === "Enter" && tileSelect !== null) {
        if (typeof event.preventDefault === "function") event.preventDefault();
        var tile = body.querySelector('[data-dv2-tile-select="' + tileSelect + '"]');
        var holder = tile ? tile.closest("[data-dv2-tile]") : null;
        drillTo(tileSelect, tile ? tile.getAttribute("data-dv2-parent") : null, "sub-industry",
          holder ? (holder.querySelector(".dv2-heat-tile-name") || {}).textContent : null);
        return;
      }
      if ((key === " " || key === "Spacebar") && tileSelect !== null) {
        if (typeof event.preventDefault === "function") event.preventDefault();
        selectTile(tileSelect, target.getAttribute("data-dv2-parent"));
        syncSelection();
        restoreFocus({ kind: "tile", id: tileSelect });
        return;
      }
      var groupOpen = target && target.getAttribute ? target.getAttribute("data-dv2-industry-open") : null;
      if (key === "Enter" && groupOpen !== null) {
        if (typeof event.preventDefault === "function") event.preventDefault();
        var head = target.closest("[data-dv2-industry]");
        drillTo(groupOpen, null, "industry", head ? (head.querySelector(".dv2-heat-group-name") || {}).textContent : null);
        return;
      }
      if ((key === "i" || key === "I") && tileSelect !== null) {
        /* documented keyboard parity for the tile's always-visible Inspect affordance */
        if (typeof event.preventDefault === "function") event.preventDefault();
        toggleInspect(tileSelect, "inspect");
        return;
      }
      if (key === "ArrowRight" || key === "ArrowDown" || key === "ArrowLeft" || key === "ArrowUp") {
        if (tileSelect === null) return;
        if (typeof event.preventDefault === "function") event.preventDefault();
        moveFocus(key === "ArrowRight" || key === "ArrowDown" ? 1 : -1);
        return;
      }
      if ((key === "Home" || key === "End") && tileSelect !== null) {
        if (typeof event.preventDefault === "function") event.preventDefault();
        var all = Array.from(root.querySelectorAll("[data-dv2-tile-select]")).filter(function (n) { return n.getClientRects().length > 0; });
        if (!all.length) return;
        var pick = key === "Home" ? all[0] : all[all.length - 1];
        setAnchor(tileControls(), pick);
        return;
      }
    }
    root.addEventListener("keydown", onKeydown);
    backBtn.addEventListener("click", function () { goBack(); });

    /* ---------------------------------------------------------------- render */
    function renderLensRow(decls, activeId) {
      lensRow.textContent = "";
      decls.forEach(function (decl) {
        var btn = el(doc, "button", "dv2-heat-lens", decl.label);
        btn.setAttribute("type", "button");
        btn.setAttribute("data-dv2-lens", decl.id);
        btn.setAttribute("aria-pressed", decl.id === activeId ? "true" : "false");
        var rule = model.lensRule(decl.id);
        /* the lens's own declared note where it has one (the reducers landed for Change/Breadth/
           Participation/Tightness, so the old "not declared yet" reasons are gone); the reason is
           still used where a lens genuinely carries none (Catalysts). */
        btn.setAttribute("title", rule && textOf(rule.note) !== null ? String(rule.note)
          : (rule && textOf(rule.reason) !== null ? String(rule.reason) : "One lens drives the colour"));
        btn.setAttribute("data-dv2-lens-reading", rule && textOf(rule.reading) !== null ? String(rule.reading) : "");
        btn.setAttribute("data-dv2-lens-reducer", rule && textOf(rule.reducerKey) !== null ? String(rule.reducerKey) : "");
        btn.addEventListener("click", function () {
          lensId = decl.id;
          var allowed = storeKeyAllowed(decl);
          if (allowed) dispatchEvent({ type: "metric.changed", metric: decl.metricKey, surface: "heat.lens" });
          draw();
          var focusBack = root.querySelector('[data-dv2-lens="' + decl.id + '"]');
          if (focusBack && typeof focusBack.focus === "function") focusBack.focus();
        });
        lensRow.appendChild(btn);
      });
    }

    function renderScale(scale, decl) {
      var stops = Array.isArray(scale.stops) ? scale.stops : [];
      scaleSec.setAttribute("data-dv2-scale-metric", scale.metricKey === null ? "" : String(scale.metricKey));
      scaleSec.setAttribute("data-dv2-scale-version", textOf(scale.metricVersion) === null ? "" : String(scale.metricVersion));
      scaleSec.setAttribute("data-dv2-scale-domain", String(scale.domain[0]) + ".." + String(scale.domain[1]));
      scaleSec.setAttribute("data-dv2-scale-transform", textOf(scale.transform) === null ? "" : String(scale.transform));
      scaleSec.setAttribute("data-dv2-scale-palette", textOf(scale.paletteVersion) === null ? "" : String(scale.paletteVersion));
      scaleSec.setAttribute("data-dv2-scale-cohort", textOf(scale.cohortBasis) === null ? "" : String(scale.cohortBasis));
      scaleSec.setAttribute("data-dv2-scale-from", textOf(scale.validFrom) === null ? "" : String(scale.validFrom));
      scaleSec.setAttribute("data-dv2-scale-to", textOf(scale.validTo) === null ? "" : String(scale.validTo));
      scaleSec.setAttribute("data-dv2-scale-availability", String(scale.availability));
      /* the declared metadata as labelled pairs (plain language first) */
      var desc = domain && typeof domain.metricDescriptor === "function" ? domain.metricDescriptor(decl.metricKey) : null;
      var rows = [
        ["Metric", desc && textOf(desc.label) !== null ? String(desc.label) : String(decl.label) +
          " \u2014 " + String(rule0(decl))],
        ["Version", figureText(scale.metricVersion)],
        ["Range", (scale.domain[0] === null ? BLANK + " not declared" : String(scale.domain[0]) + " \u2013 " + String(scale.domain[1])) +
          (textOf(scale.unit) !== null ? " " + String(scale.unit) : "")],
        ["Transform", figureText(scale.transform)],
        ["Palette", figureText(scale.paletteVersion) + " \u00b7 " + String(stops.length) + " stops"],
        ["Cohort", COHORT_PLAIN],
        ["Valid from", figureText(scale.validFrom)],
        ["Valid to", scale.validTo === null ? BLANK + " no end declared" : String(scale.validTo)]
      ];
      scaleFacts.textContent = "";
      /* the declared metadata as ONE compact, labelled line (plain language first) */
      scaleFacts.appendChild(el(doc, "span", "dv2-heat-scale-fact",
        rows.map(function (pair) { return pair[0] + ": " + pair[1]; }).join("  \u00b7  ")));
      /* the ramp: the artifact's own stops, tinted and labelled low -> high */
      scaleRamp.textContent = "";
      stops.forEach(function (hex, i) {
        var swatch = el(doc, "span", "dv2-heat-swatch");
        swatch.setAttribute("data-dv2-stop", String(i));
        swatch.setAttribute("data-dv2-fill", String(hex));
        swatch.style.setProperty("--dv2-heat-fill", String(hex));
        swatch.style.setProperty("--dv2-heat-fill-ink", model.inkKindFor(hex) === "light" ? "var(--dv2-on-accent)" : "var(--dv2-ink)");
        scaleRamp.appendChild(swatch);
      });
      scaleNote.textContent = model.scaleNote(scale, stops);
      scaleNote.setAttribute("data-dv2-scale-reason", textOf(scale.reason) === null ? "" : String(scale.reason));
      /* F16: is a colour scale actually IN EFFECT for this lens? A declared-and-usable range only. The
         legend may not read as if a scale were live when the artifact declares none (missing entry,
         null domain, or a single-value range). */
      var live = model.scaleLive(scale, stops);
      scaleSec.setAttribute("data-dv2-scale-live", live ? "true" : "false");
      scaleRamp.setAttribute("data-dv2-scale-live", live ? "true" : "false");
      scaleRampNote.hidden = live;
      if (live) {
        var directionWord = scale.direction === "lower-darker"
          ? "darker = lower value (the tightest reading is the darkest)"
          : "darker = higher value";
        scaleKey.textContent = "How to read the colour: " + directionWord +
          " \u00b7 every tile prints its value and its palette band, so colour never carries a reading alone.";
      } else {
        /* no direction sentence without a live scale: the artifact's own reason stays on the range line
           directly above, and the tiles print their own reason (F16). */
        scaleKey.textContent = "No colour scale is in effect for this lens right now \u2014 each tile prints its reason instead.";
      }
      scaleRawCode.textContent = JSON.stringify({
        metricKey: scale.metricKey, metricVersion: scale.metricVersion, domain: scale.domain,
        transform: scale.transform, paletteVersion: scale.paletteVersion, cohortBasis: scale.cohortBasis,
        validFrom: scale.validFrom, validTo: scale.validTo, direction: scale.direction, unit: scale.unit,
        availability: scale.availability, reason: scale.reason, source: scale.source
      });
      function rule0(d) {
        var r = model.lensRule(d.id);
        return r && textOf(r.note) !== null ? String(r.note) : "one selected reading per group";
      }
    }

    function tileNode(tile, scale, stops, decl, state) {
      var colour = model.tileColour(tile.reading.value, scale, stops);
      var reading = tile.reading || {};
      var li = el(doc, "li", "dv2-heat-tile");
      li.setAttribute("data-dv2-tile", tile.id);
      li.setAttribute("data-dv2-kind", tile.kind);
      if (colour.kind === "coloured") li.setAttribute("data-dv2-neutral", "");
      else li.setAttribute("data-dv2-neutral", colour.neutral);
      li.setAttribute("role", "presentation");

      var main = el(doc, "button", "dv2-heat-tile-main");
      main.setAttribute("type", "button");
      main.setAttribute("role", "option");
      main.setAttribute("data-dv2-tile-select", tile.id);
      main.setAttribute("data-dv2-parent", tile.parentId === null ? "" : String(tile.parentId));
      main.setAttribute("data-dv2-metric", decl.metricKey === null ? "" : String(decl.metricKey));
      main.setAttribute("data-dv2-value", tile.reading.value === null || tile.reading.value === undefined ? "" : String(tile.reading.value));
      main.setAttribute("data-dv2-fill-index", colour.index === null ? "" : String(colour.index));
      /* THEME_HEAT_SEMANTICS: which declared reducer metric this reading came from, the raw
         unrounded reducer value (so the artifact's declared display precision is auditable) and the
         declared distribution summary where the reading is a distribution */
      main.setAttribute("data-dv2-reading", textOf(reading.reducerMetricKey) === null ? "" : String(reading.reducerMetricKey));
      main.setAttribute("data-dv2-value-raw", reading.rawValue === null || reading.rawValue === undefined ? "" : String(reading.rawValue));
      if (textOf(reading.summary) !== null) main.setAttribute("data-dv2-summary", String(reading.summary));
      var selected = state.presentation.selectedThemeId === tile.id;
      main.setAttribute("aria-selected", selected ? "true" : "false");
      main.setAttribute("tabindex", "-1");
      if (colour.kind === "coloured") {
        main.style.setProperty("--dv2-heat-fill", String(colour.fill));
        main.style.setProperty("--dv2-heat-fill-ink", colour.ink === "light" ? "var(--dv2-on-accent)" : "var(--dv2-ink)");
      }
      var ariaLabel = tile.name + " \u2014 " + String(decl.label) + " reading " +
        (tile.reading.value === null ? "not available" : String(tile.reading.value) + " " + String(tile.reading.unit === null ? "" : tile.reading.unit));
      main.setAttribute("aria-label", ariaLabel);
      main.appendChild(el(doc, "span", "dv2-heat-tile-name", tile.name));
      main.appendChild(el(doc, "span", "dv2-heat-tile-label", textOf(tile.reading.label) === null ? String(decl.label) : String(tile.reading.label)));
      var readingLine = el(doc, "span", "dv2-heat-tile-reading");
      readingLine.appendChild(el(doc, "span", "dv2-heat-tile-value", figureText(tile.reading.value)));
      if (tile.reading.unit !== null) readingLine.appendChild(el(doc, "span", "dv2-heat-tile-unit", String(tile.reading.unit)));
      main.appendChild(readingLine);
      main.appendChild(el(doc, "span", "dv2-heat-tile-band", colour.band === null
        ? "no colour band \u2014 " + (colour.neutral === "scale-missing" ? "no declared scale" :
          (colour.neutral === "scale-null-domain" ? "no declared range" :
            (colour.neutral === "single-value" ? "single-value range" : "no declared reading")))
        : "band " + String(colour.band) + " of " + String(colour.bandCount) +
          (scale.direction === "lower-darker" ? " \u00b7 darker = lower" : " \u00b7 darker = higher")));
      /* the declared distribution summary (Tightness): the reducer's own quantiles, never a range the
         desk invents. Rendered only where the reading IS a distribution. */
      if (textOf(reading.summary) !== null) {
        main.appendChild(el(doc, "span", "dv2-heat-tile-summary", String(reading.summary)));
      }
      /* a declared group median that disagrees with the reduced one is DISCLOSED here (never
         silently substituted); on the frozen pack the two agree and the line stays absent. */
      if (reading.reconcile && reading.reconcile.agree === false && textOf(reading.reconcile.reason) !== null) {
        var rec = el(doc, "span", "dv2-heat-tile-reconcile", String(reading.reconcile.reason));
        rec.setAttribute("data-dv2-reconcile-agree", "false");
        main.appendChild(rec);
      }
      var sourceLine = tile.reading.value !== null && textOf(tile.reading.source) !== null
        ? String(tile.reading.source) + (tile.reading.token === null ? "" : " \u00b7 source: " + legendOf(tile.reading.token))
        : (textOf(tile.reading.reason) !== null ? String(tile.reading.reason) : "no declared reading for this group on this lens");
      main.appendChild(el(doc, "span", "dv2-heat-tile-source", sourceLine));
      /* F17: the reason names the side the pack does NOT declare. A declared denominator with no
         declared per-name reading is NOT an unknown denominator - that wording is reserved for a
         denominator the pack leaves undeclared. The reason is the model's own view-model field. */
      var cover = el(doc, "span", "dv2-heat-tile-cover");
      var coverReason = tile.coverage === null
        ? (textOf(tile.coverageReason) === null ? "the pack declares no denominator \u2014 never a zero" : String(tile.coverageReason))
        : "";
      cover.textContent = "Eligible " + (tile.eligible === null ? BLANK : String(tile.eligible)) +
        " of " + (tile.memberCount === null ? BLANK : String(tile.memberCount)) + " declared names \u00b7 coverage " +
        (tile.coverage === null ? BLANK + " (" + coverReason + ")" : String(tile.coverage) + "%");
      cover.setAttribute("data-dv2-coverage-reason", coverReason);
      main.appendChild(cover);
      main.appendChild(el(doc, "span", "dv2-heat-tile-detect",
        "Detector evidence: " + String(tile.evidence.withSetup) + " of " + String(tile.evidence.memberCount) +
        " names carry declared setups" + (tile.evidence.tagsText.length ? " (" + tile.evidence.tagsText + ")" : "") +
        (tile.evidence.declaredRichness === null ? "" : " \u00b7 declared richness tier " + String(tile.evidence.declaredRichness)) +
        (tile.evidence.declaredWithSetup === null ? "" : " \u00b7 declared with-setup " + String(tile.evidence.declaredWithSetup))));
      main.appendChild(el(doc, "span", "dv2-heat-tile-reason", textOf(tile.reading.reason) === null ? "" : String(tile.reading.reason)));
      var sel = el(doc, "span", "dv2-heat-tile-selected", "Selected");
      sel.hidden = !selected;
      main.appendChild(sel);
      main.addEventListener("click", function () {
        selectTile(tile.id, tile.parentId);
        syncSelection();
      });
      li.appendChild(main);

      var detailId = "dv2-heat-tile-detail-" + tile.id;
      var inspect = el(doc, "button", "dv2-heat-inspect", "Inspect");
      inspect.setAttribute("type", "button");
      inspect.setAttribute("data-dv2-inspect", tile.id);
      inspect.setAttribute("aria-expanded", openDetailId === tile.id ? "true" : "false");
      inspect.setAttribute("aria-controls", detailId);
      inspect.setAttribute("aria-keyshortcuts", "I");
      /* not a Tab stop of its own: the tile's roving focus + `I` reaches the same region, which
         keeps the desk's tab order one stop long in the hero (shell gate 8D walks it) */
      inspect.setAttribute("tabindex", "-1");
      inspect.addEventListener("click", function () { toggleInspect(tile.id, "inspect"); });
      li.appendChild(inspect);

      var detail = el(doc, "div", "dv2-heat-tile-detail");
      detail.id = detailId;
      detail.hidden = openDetailId !== tile.id;
      detail.setAttribute("data-dv2-detail-tile", tile.id);
      detail.appendChild(el(doc, "p", "dv2-heat-detail-note",
        "Component evidence, declared by the pack for this group. The proposed group detectors (hot / emerging) are " +
        "displayed in this industry's own \"Proposed detectors\" disclosure below the tiles: they are uncalibrated and " +
        "carry no label, so nothing here ranks, filters, sizes or acts on any group."));
      var ul = el(doc, "ul", "dv2-heat-members");
      var rule = model.lensRule(lensId) || {};
      var memberKey = textOf(rule.memberKeyDisplay) !== null ? rule.memberKeyDisplay : rule.memberKey;
      var priorSession = textOf(tile.reading.priorSession) !== null ? tile.reading.priorSession : null;
      tile.members.forEach(function (sym) {
        var row = el(doc, "li", "dv2-heat-member");
        var r = model.memberReading(payload, payloadAdapter, sym, memberKey);
        var prior = priorSession !== null && rule.matched === true
          ? model.priorReadingOf(payload, payloadAdapter, sym, priorSession) : null;
        row.setAttribute("data-dv2-member", sym);
        row.appendChild(el(doc, "span", "dv2-heat-member-sym", sym));
        row.appendChild(el(doc, "span", "dv2-heat-member-reading",
          (r && textOf(r.value) !== null ? String(r.value) + (r.unit === null ? "" : " " + String(r.unit)) : BLANK) +
          " \u00b7 " + (r ? String(r.availability) : "unknown") +
          (r && textOf(r.value) === null ? " \u00b7 no declared value for this name" : "") +
          (prior && textOf(prior.value) !== null
            ? " \u00b7 five sessions earlier (" + String(prior.session) + ") it read " + String(prior.value) + " " + String(prior.unit)
            : "")));
        ul.appendChild(row);
      });
      detail.appendChild(ul);
      /* the group's DECLARED METRIC SET: one row per declared reducer metric for this group, with
         its value, its availability and - where it carries none - the reducer's exact reason. This is
         where a schema-blocked metric is named: never a 0, never a silent gap. */
      var rows = model.metricRowsOf(tile);
      if (rows.length) {
        var mset = el(doc, "div", "dv2-heat-metric-set");
        mset.setAttribute("data-dv2-metric-set", tile.id);
        mset.appendChild(el(doc, "p", "dv2-heat-detail-note",
          "Declared group readings for this group, one row per declared metric (read one group at a time; " +
          "a metric the pack cannot feed says so in its own words instead of showing a zero)."));
        var mlist = el(doc, "ul", "dv2-heat-metric-list");
        rows.forEach(function (row) {
          var item = el(doc, "li", "dv2-heat-metric-state");
          item.setAttribute("data-dv2-metric-state", row.key);
          item.setAttribute("data-dv2-metric-availability", textOf(row.eligibility) === null ? "" : String(row.eligibility));
          item.setAttribute("data-dv2-metric-reason", textOf(row.reason) === null ? "" : String(row.reason));
          item.appendChild(el(doc, "span", "dv2-heat-metric-label", String(row.label)));
          item.appendChild(el(doc, "span", "dv2-heat-metric-value", String(row.printed) +
            " \u00b7 " + (textOf(row.eligibilityPlain) === null ? "no declared state" : String(row.eligibilityPlain))));
          if (textOf(row.reason) !== null) item.appendChild(el(doc, "span", "dv2-heat-metric-reason", String(row.reason)));
          mlist.appendChild(item);
        });
        mset.appendChild(mlist);
        detail.appendChild(mset);
      }
      detail.appendChild(el(doc, "p", "dv2-heat-detail-note",
        "Coverage: " + (tile.coverage === null
          ? BLANK + " " + (textOf(tile.coverageReason) === null ? "unknown denominator" : String(tile.coverageReason))
          : String(tile.coverage) + "% of the declared names carry this reading") +
        ". A count the pack does not declare stays unknown, and a missing reading is never rendered as 0."));
      var raw = el(doc, "details", "dv2-heat-raw");
      raw.appendChild(el(doc, "summary", "dv2-heat-raw-summary", "Raw declaration"));
      raw.appendChild(el(doc, "code", "dv2-heat-raw-code", model.groupRaw(tile, payloadAdapter, lensId)));
      detail.appendChild(raw);
      li.appendChild(detail);
      return li;
    }

    /* ---------------------------------------------------------------- the PROPOSED detector block
       DISPLAY-ONLY, one per rendered group: HOT v0 / EMERGING v0 with their components and near
       misses, plainly worded, labelled PROPOSED / UNCALIBRATED, and with the categorical label
       withheld while the coverage floor is absent. It never ranks, filters, sizes or acts, and it
       sits BELOW the group's tiles so it cannot push the first tile row out of the first viewport
       (design review F15). Every internal name (config versions, the reducers' own sentences, the
       exact store paths) stays inside the closed raw drill. */
    function detectorBlock(entry) {
      var dd = entry.group.detectors || { available: false, detectors: [], reason: null, status: "PROPOSED_UNCALIBRATED", labelReason: null };
      var details = el(doc, "details", "dv2-heat-detect");
      details.setAttribute("data-dv2-detect-group", entry.group.id);
      details.setAttribute("data-dv2-detect-status", textOf(dd.status) === null ? "PROPOSED_UNCALIBRATED" : String(dd.status));
      details.setAttribute("data-dv2-detect-label", "");
      details.setAttribute("data-dv2-detect-floor", "");
      details.setAttribute("data-dv2-detect-proposed", "true");
      details.appendChild(el(doc, "summary", "dv2-heat-detect-summary",
        "Proposed detectors for this industry: HOT v0 / EMERGING v0 \u2014 PROPOSED, uncalibrated"));
      details.appendChild(el(doc, "p", "dv2-heat-detect-note",
        "Display only. These are proposed component checks on this industry's own declared readings, for research. " +
        "They carry no calibration and no coverage floor, so no HOT or EMERGING label is claimed and nothing here " +
        "ranks, filters, rosters, sizes or acts on any group."));
      if (!dd.detectors.length) {
        details.appendChild(el(doc, "p", "dv2-heat-detect-note",
          "No detector components are shown for this industry: " +
          (textOf(dd.reason) === null ? "the declared reducers returned no evaluation for this group" : String(dd.reason))));
        return details;
      }
      if (textOf(dd.labelReason) !== null) {
        details.appendChild(el(doc, "p", "dv2-heat-detect-note", String(dd.labelReason)));
      }
      dd.detectors.forEach(function (det) {
        var box = el(doc, "div", "dv2-heat-detect-one");
        box.setAttribute("data-dv2-detector", textOf(det.detectorId) === null ? "" : String(det.detectorId));
        box.setAttribute("data-dv2-detector-state", textOf(det.state) === null ? "" : String(det.state));
        box.setAttribute("data-dv2-detector-status", textOf(det.status) === null ? "" : String(det.status));
        box.setAttribute("data-dv2-detector-proposed", "true");
        /* the categorical label is ALWAYS empty here: labelsWithheld is the display's own contract */
        box.setAttribute("data-dv2-detector-label", det.label === null || det.label === undefined ? "" : String(det.label));
        box.setAttribute("data-dv2-detector-coverage-floor", det.coverageFloor === null || det.coverageFloor === undefined ? "" : String(det.coverageFloor));
        box.setAttribute("data-dv2-detector-components", String(det.componentCount));
        box.setAttribute("data-dv2-detector-near-misses", String(det.nearMisses.length));
        box.appendChild(el(doc, "h4", "dv2-heat-detect-title",
          String(det.detectorId) + " \u00b7 " + String(det.status)));
        box.appendChild(el(doc, "p", "dv2-heat-detect-state", String(det.stateText)));
        var list = el(doc, "ul", "dv2-heat-detect-components");
        det.components.forEach(function (c) {
          var li = el(doc, "li", "dv2-heat-detect-component");
          li.setAttribute("data-dv2-detector-component", textOf(c.key) === null ? "" : String(c.key));
          li.setAttribute("data-dv2-component-holds", textOf(c.holds) === null ? "" : String(c.holds));
          li.textContent = String(c.text);
          list.appendChild(li);
        });
        box.appendChild(list);
        if (det.nearMisses.length) {
          box.appendChild(el(doc, "h5", "dv2-heat-detect-sub", "Near misses"));
          var misses = el(doc, "ul", "dv2-heat-detect-misses");
          det.nearMisses.forEach(function (n) {
            var li = el(doc, "li", "dv2-heat-detect-miss");
            li.setAttribute("data-dv2-detector-near-miss", textOf(n.key) === null ? "" : String(n.key));
            li.textContent = String(n.text);
            misses.appendChild(li);
          });
          box.appendChild(misses);
        }
        var raw = el(doc, "details", "dv2-heat-raw");
        raw.appendChild(el(doc, "summary", "dv2-heat-raw-summary", "Raw declaration"));
        raw.appendChild(el(doc, "code", "dv2-heat-raw-code",
          "config " + String(det.configId) + " \u00b7 version " + String(det.configVersion) + " \u00b7 status " + String(det.status) +
          " \u00b7 state " + String(det.state) + " \u00b7 held " + String(det.heldCount) + " \u00b7 failed " + String(det.failedCount) +
          " \u00b7 undecided " + String(det.undecidedCount) + " \u00b7 coverage floor: " + String(det.coverageFloor) +
          " \u00b7 " + String(det.coverageFloorReason) + " \u00b7 label reason: " + String(det.configLabelReason) +
          " \u00b7 why: " + String(det.why) + " \u00b7 boundary: " + String(det.boundary) +
          " \u00b7 cohort basis: " + String(det.cohortBasis) + " \u00b7 cutoffs from: " + String(det.cutoffSource) +
          " \u00b7 source versions: " + JSON.stringify(det.sourceVersions)));
        box.appendChild(raw);
        details.appendChild(box);
      });
      if (textOf(dd.detectors[0].boundary) !== null) {
        var boundary = el(doc, "p", "dv2-heat-detect-boundary", String(dd.detectors[0].boundary));
        boundary.setAttribute("data-dv2-detect-boundary", "1");
        details.appendChild(boundary);
      }
      return details;
    }

    function renderBody(state, hero, scale, stops, decl) {
      body.textContent = "";
      var groups = hero.groups;
      var filter = state.presentation.displayFilter || {};
      var query = typeof filter.query === "string" ? filter.query.toLowerCase() : "";
      var hiddenIds = Array.isArray(filter.hiddenIds) ? filter.hiddenIds : [];
      var shownTiles = 0, totalTiles = 0;

      function matches(text) {
        return query.length === 0 || String(text).toLowerCase().indexOf(query) !== -1;
      }
      function groupVisible(entry) {
        if (hiddenIds.indexOf(entry.group.id) !== -1) return false;
        if (!query.length) return true;
        if (matches(entry.group.name)) return true;
        if (entry.group.members.some(matches)) return true;
        return entry.tiles.some(function (t) {
          return matches(t.name) || t.members.some(matches);
        });
      }

      var visible = groups.filter(groupVisible);
      if (level.kind === "industry" || level.kind === "sub-industry") {
        visible = visible.filter(function (e) { return e.group.id === level.id || e.group.id === level.parentId; });
      }

      visible.forEach(function (entry, entryIndex) {
        var sec = el(doc, "section", "dv2-heat-group");
        sec.setAttribute("data-dv2-industry", entry.group.id);
        sec.setAttribute("aria-labelledby", "dv2-heat-group-" + entry.group.id);
        var head = el(doc, "header", "dv2-heat-group-head");
        /* F15: the industry name and the group's declared reading share the first heading line; the
           counts/detector line and the Open control take the next one at full width (a wrapped flex
           row would otherwise squeeze the counts into a narrow column). */
        var headRow = el(doc, "div", "dv2-heat-group-head-row");
        var h = el(doc, "h3", "dv2-heat-group-name", entry.group.name);
        h.id = "dv2-heat-group-" + entry.group.id;
        h.setAttribute("tabindex", "-1");
        headRow.appendChild(h);
        headRow.appendChild(el(doc, "p", "dv2-heat-group-line",
          (entry.group.reading.value === null ? BLANK + " " + (textOf(entry.group.reading.reason) === null ? "" : String(entry.group.reading.reason))
            : String(entry.group.reading.value) + (entry.group.reading.unit === null ? "" : " " + String(entry.group.reading.unit))) +
          " \u00b7 " + String(decl.label) + " \u00b7 declared for this industry"));
        head.appendChild(headRow);
        var groupCoverReason = entry.group.coverage === null
          ? (textOf(entry.group.coverageReason) === null ? "the pack declares no denominator \u2014 never a zero"
            : String(entry.group.coverageReason))
          : "";
        var groupMeta = el(doc, "p", "dv2-heat-group-meta",
          "Eligible " + (entry.group.eligible === null ? BLANK : String(entry.group.eligible)) + " of " +
          (entry.group.memberCount === null ? BLANK : String(entry.group.memberCount)) + " declared names \u00b7 coverage " +
          (entry.group.coverage === null ? BLANK + " (" + groupCoverReason + ")" : String(entry.group.coverage) + "%") +
          " \u00b7 detector evidence: " + String(entry.group.evidence.withSetup) + " of " +
          String(entry.group.evidence.memberCount) + " names carry declared setups" +
          (entry.group.evidence.tagsText.length ? " (" + entry.group.evidence.tagsText + ")" : ""));
        groupMeta.setAttribute("data-dv2-coverage-reason", groupCoverReason);
        head.appendChild(groupMeta);
        var open = el(doc, "button", "dv2-heat-group-open", "Open this industry");
        open.setAttribute("type", "button");
        open.setAttribute("data-dv2-industry-open", entry.group.id);
        open.addEventListener("click", function () {
          drillTo(entry.group.id, null, "industry", entry.group.name);
        });
        head.appendChild(open);
        sec.appendChild(head);

        if (level.kind === "sub-industry") {
          var sub = entry.tiles.filter(function (t) { return t.id === level.id; })[0] || null;
          if (sub) sec.appendChild(nameList(sub, state, decl));
        } else {
          var ul = el(doc, "ul", "dv2-heat-tiles");
          ul.setAttribute("role", "listbox");
          ul.setAttribute("aria-label", "Sub-industries in " + entry.group.name);
          entry.tiles.forEach(function (t) {
            totalTiles = totalTiles + 1;
            var visibleTile = !query.length || matches(t.name) || t.members.some(matches) || matches(entry.group.name);
            var node = tileNode(t, scale, stops, decl, state);
            if (!visibleTile) node.hidden = true; else shownTiles = shownTiles + 1;
            ul.appendChild(node);
          });
          sec.appendChild(ul);
        }
        /* the PROPOSED detector disclosure sits BELOW this group's tiles (never above the first tile
           row): design review F15 keeps the tile surface inside the first viewport. */
        sec.appendChild(detectorBlock(entry));
        body.appendChild(sec);
        /* F15: the cohort disclosure sits directly BELOW the first tile group (its full declared
           wording is kept - only its position in the hero changed). */
        if (entryIndex === 0) body.appendChild(coverage);
      });
      if (coverage.parentNode !== body) body.appendChild(coverage);

      if (totalTiles === 0) {
        /* the drill surface (constituents) counts its own rows below */
        var rows = root.querySelectorAll("[data-dv2-name]").length;
        totalTiles = rows;
        shownTiles = rows;
      }
      /* roving focus anchor: exactly ONE visible tile is in the tab order */
      var visibleMains = Array.from(root.querySelectorAll("[data-dv2-tile-select]"))
        .filter(function (n) { return n.getClientRects().length > 0; });
      var anchor = visibleMains.filter(function (n) { return n.getAttribute("data-dv2-tile-select") === rovingId; })[0] || visibleMains[0] || null;
      visibleMains.forEach(function (n) { n.setAttribute("tabindex", n === anchor ? "0" : "-1"); });
      if (anchor) rovingId = anchor.getAttribute("data-dv2-tile-select");
      var note = "Display filter: showing " + String(shownTiles) + " of " + String(totalTiles) + " items on this surface.";
      if (query.length) {
        note = note + " Filtering changes only what is displayed \u2014 every number stays the value the pack declares, " +
          "the cohort stays the denominator, and a selected name stays selected.";
      } else {
        note = note + " No filter is applied; the display filter never changes a number or the cohort.";
      }
      display.textContent = note;
      return { shown: shownTiles, total: totalTiles };
    }

    function nameList(sub, state, decl) {
      var wrap = el(doc, "div", "dv2-heat-names");
      wrap.appendChild(el(doc, "h4", "dv2-heat-names-title", "Names declared in " + sub.name));
      var ul = el(doc, "ul", "dv2-heat-name-list");
      var rule = model.lensRule(lensId);
      var memberKey = rule && textOf(rule.memberKeyDisplay) !== null ? rule.memberKeyDisplay : (rule ? rule.memberKey : null);
      sub.members.forEach(function (sym) {
        var row = el(doc, "li", "dv2-heat-name");
        row.setAttribute("data-dv2-name", sym);
        var r = model.memberReading(payload, payloadAdapter, sym, memberKey);
        row.appendChild(el(doc, "span", "dv2-heat-name-sym", sym));
        var valueLine = el(doc, "span", "dv2-heat-name-reading");
        var v = el(doc, "span", "dv2-heat-name-value",
          (r && textOf(r.value) !== null ? String(r.value) + (r.unit === null ? "" : " " + String(r.unit)) : BLANK) +
          " \u00b7 " + String(decl.label));
        v.setAttribute("data-dv2-name-value", (r && textOf(r.value) !== null ? String(r.value) : ""));
        valueLine.appendChild(v);
        row.appendChild(valueLine);
        /* plain reading copy: the adapter's exact declared reason (which can name the metric key) sits
           in the closed raw drill below, never in the line a reader scans */
        row.appendChild(el(doc, "span", "dv2-heat-name-meta",
          "Declared reading: " + (r && textOf(r.value) !== null ? "present" : "not declared") +
          " \u00b7 the frozen session pack, declared per name" +
          (r && textOf(r.value) !== null ? "" : " \u00b7 the pack declares no value for this name on this reading")));
        var pick = el(doc, "button", "dv2-heat-name-select", state.presentation.selectedSymbol === sym ? "Selected" : "Select this name");
        pick.setAttribute("type", "button");
        pick.setAttribute("data-dv2-name-select", sym);
        pick.addEventListener("click", function () { selectName(sym); syncSelection(); });
        row.appendChild(pick);
        var detailId = "dv2-heat-name-detail-" + sym;
        var inspect = el(doc, "button", "dv2-heat-inspect", "Inspect");
        inspect.setAttribute("type", "button");
        inspect.setAttribute("data-dv2-name-inspect", sym);
        inspect.setAttribute("aria-expanded", openDetailId === "name:" + sym ? "true" : "false");
        inspect.setAttribute("aria-controls", detailId);
        inspect.addEventListener("click", function () { toggleInspect("name:" + sym, "name-inspect"); });
        row.appendChild(inspect);
        var detail = el(doc, "div", "dv2-heat-name-detail");
        detail.id = detailId;
        detail.hidden = openDetailId !== "name:" + sym;
        var details = payloadAdapter && typeof payloadAdapter.unitMetricVMs === "function"
          ? payloadAdapter.unitMetricVMs(payload, sym).concat(payloadAdapter.storeMetricVMs(payload, sym)) : [];
        var dl = el(doc, "ul", "dv2-heat-metric-rows");
        details.forEach(function (vm) {
          if (!vm) return;
          var item = el(doc, "li", "dv2-heat-metric-row");
          item.setAttribute("data-dv2-metric-row", String(vm.key));
          item.appendChild(el(doc, "span", "dv2-heat-metric-label", textOf(vm.label) === null ? String(vm.key) : String(vm.label)));
          item.appendChild(el(doc, "span", "dv2-heat-metric-value",
            (vm.value === null ? BLANK : String(vm.value)) + (textOf(vm.unit) === null ? "" : " " + String(vm.unit)) +
            " \u00b7 " + String(vm.availability)));
          dl.appendChild(item);
        });
        detail.appendChild(dl);
        var raw = el(doc, "details", "dv2-heat-raw");
        raw.appendChild(el(doc, "summary", "dv2-heat-raw-summary", "Raw declaration"));
        var exact = details.map(function (vm) {
          return vm ? String(vm.key) + " \u00b7 value: " + String(vm.value) + " \u00b7 unit: " + String(vm.unit) +
            " \u00b7 availability: " + String(vm.availability) + " \u00b7 source: " + String(vm.source) +
            " \u00b7 window: " + String(vm.window) + " \u00b7 exact declared reason: " + String(vm.reason) : "";
        }).join(" \u00b7\u00b7 ");
        raw.appendChild(el(doc, "code", "dv2-heat-raw-code",
          "source file: design/prototype/rts_data.js \u00b7 path: units[].symbol = " + sym +
          " \u00b7 declared sub_industry: " + String(sub.name) + " \u00b7 declared members of the group: " + sub.members.join(", ") +
          " \u00b7 readings are read through design/desk_v2/adapters/payload_adapter.js \u00b7 declared metric records: " + exact));
        detail.appendChild(raw);
        row.appendChild(detail);
        ul.appendChild(row);
      });
      wrap.appendChild(ul);
      return wrap;
    }

    function renderCrumbs(hero) {
      crumbNav.textContent = "";
      var industryEntry = null;
      if (level.kind !== "all") {
        industryEntry = hero.groups.filter(function (e) { return e.group.id === level.id; })[0] ||
          hero.groups.filter(function (e) { return e.group.id === level.parentId; })[0] || null;
      }
      var items = [{ id: "all", label: "All industries", current: level.kind === "all" }];
      if (level.kind !== "all") {
        items.push({ id: industryEntry ? industryEntry.group.id : String(level.id),
          label: industryEntry ? industryEntry.group.name : String(level.id), current: level.kind === "industry" });
      }
      if (level.kind === "sub-industry") {
        var subEntry = null;
        if (industryEntry) subEntry = industryEntry.tiles.filter(function (t) { return t.id === level.id; })[0] || null;
        items.push({ id: String(level.id), label: subEntry ? subEntry.name : String(level.name === null ? level.id : level.name), current: true });
      }
      items.forEach(function (item, i) {
        if (i > 0) crumbNav.appendChild(el(doc, "span", "dv2-heat-crumb-sep", "/"));
        var btn = el(doc, "button", "dv2-heat-crumb", item.label);
        btn.setAttribute("type", "button");
        btn.setAttribute("data-dv2-crumb", item.id);
        if (item.current) btn.setAttribute("aria-current", "page");
        btn.addEventListener("click", function () {
          if (item.current) return;
          if (item.id === "all") {
            level = { kind: "all", id: null, name: null, parentId: null };
            dismissOpenDetail();
            draw();
            return;
          }
          var entry = hero.groups.filter(function (e) { return e.group.id === item.id; })[0] || null;
          if (entry) {
            level = { kind: "industry", id: entry.group.id, name: entry.group.name, parentId: null };
            dismissOpenDetail();
            draw();
            return;
          }
          /* a sub-industry crumb: restore that sub-industry's own level */
          var parent = null;
          hero.groups.forEach(function (e) {
            e.tiles.forEach(function (t) { if (t.id === item.id) parent = e.group.id; });
          });
          if (parent !== null) {
            level = { kind: "sub-industry", id: item.id, name: item.label, parentId: parent };
            dismissOpenDetail();
            draw();
          }
        });
        crumbNav.appendChild(btn);
      });
      backBtn.hidden = level.kind === "all";
      backBtn.textContent = level.kind === "industry" ? "Back to all industries"
        : (level.kind === "sub-industry" ? "Back to the industry" : "Back");
      /* F15: at the flat root there is no drill path to show and nothing to go back to, so neither
         the crumb row nor the Back row takes vertical space above the tiles. */
      crumbNav.hidden = level.kind === "all";
      backRow.hidden = level.kind === "all";
    }

    function signatureOf(state, scale, stops) {
      /* What forces a structural rebuild: the drill level, the lens, the display filter, the selected
         metric, and the DECLARED SCALE itself (domain/palette/availability/stops - so a change in the
         colour-scale artifact re-renders the tiles). A selection (symbol/theme), a hover or a recorded
         decision does NOT - those sync in place, so a click never destroys the control it came from. */
      var f = state.presentation.displayFilter || {};
      return [
        String(level.kind), level.id === null ? "" : String(level.id), String(lensId),
        typeof f.query === "string" ? f.query : "",
        Array.isArray(f.hiddenIds) ? f.hiddenIds.join(",") : "",
        state.presentation.metric === null ? "" : String(state.presentation.metric),
        String(scale.domain[0]) + ".." + String(scale.domain[1]),
        String(scale.transform), String(scale.paletteVersion), String(scale.availability),
        String(scale.reason), String(scale.displayDecimals), (stops || []).join(",")
      ].join("\u0000");
    }

    function render(state, intent) {
      lastIntent = intent === undefined ? lastIntent : intent;
      var decls = lensDecls();
      /* The lens follows the ONE declared metric whenever that metric changes (any surface may set
         it), and otherwise keeps the lens the reader chose: a lens whose declared key the desk
         withholds from the shell chrome (see the header) must not snap back on the next render. */
      if (state.presentation.metric !== lastSeenMetric) {
        var fromMetric = lensForMetric(state.presentation.metric);
        if (fromMetric !== null) lensId = fromMetric;
        lastSeenMetric = state.presentation.metric;
      }
      var decl = findLensDecl(lensId);
      var artifact = artifactOf();
      var rule = model.lensRule(lensId);
      var scale = model.scaleFor(artifact, decl.metricKey);
      var stops = Array.isArray(artifact && artifact.palette && artifact.palette.stops)
        ? artifact.palette.stops.slice() : scale.stops;
      var hero = model.heroModel(payload, payloadAdapter, domain, lensId, modelCtx());
      var coverageVM = model.cohortDisclosure(payload, payloadAdapter);

      root.setAttribute("data-dv2-heat-level", String(level.kind));
      root.setAttribute("data-dv2-heat-lens", String(lensId));
      root.setAttribute("data-dv2-heat-focus", level.id === null ? "" : String(level.id));

      var signature = signatureOf(state, scale, stops);
      if (signature !== lastSignature) {
        lastSignature = signature;
        /* the declared coverage counts, in plain words; the artifact's exact cohort wording stays in
           the legend's data attribute and the closed raw drill (internal tokens never enter copy) */
        coverage.textContent = coverageVM.text + " (cohort basis: " + COHORT_PLAIN + ")";
        renderLensRow(decls, lensId);
        renderScale(scale, decl);
        renderCrumbs(hero);
        renderBody(state, hero, scale, stops, decl);
      }
      /* selection + disclosure are always synced in place, cheap and non-destructive */
      syncSelection();
      syncInspect();
      return { lensId: lensId, level: level.kind, tiles: body.querySelectorAll("[data-dv2-tile]").length };
    }

    render(store.getState(), null);

    return {
      version: VERSION,
      update: function (state, intent) { render(state, intent); },
      render: function () { return render(store.getState(), null); },
      state: function () {
        return { lens: lensId, level: level.kind, focus: level.id, openDetail: openDetailId,
          roving: rovingId, lastIntent: lastIntent,
          reducers: analytics && textOf(analytics.VERSION) !== null ? String(analytics.VERSION) : null };
      },
      lensDecls: lensDecls,
      storeKeyAllowed: storeKeyAllowed,
      goBack: goBack,
      drillTo: drillTo,
      selectName: selectName,
      selectTile: selectTile,
      destroy: function () { if (root.parentNode) root.parentNode.removeChild(root); }
    };
  }

  /* ------------------------------------------------------------------ boot wiring
     The heat hero claims the shell's own hero mount point (#dv2-hero) and subscribes to the one
     presentation store. */
  function install(options) {
    var opt = options || {};
    var scope = opt.window || (typeof window !== "undefined" ? window : null);
    var doc = opt.document || (scope && scope.document ? scope.document : null);
    var ns = opt.namespace || (scope && scope.DeskV2 ? scope.DeskV2 : null);
    var app = opt.app || (ns && ns.app ? ns.app : null);
    if (!doc || !ns || !app || !app.store) {
      return { mounted: false, reason: "the presentation store or the document is missing; the heat hero is not mounted" };
    }
    var host = doc.querySelector("#dv2-hero") || doc.querySelector("[data-desk-v2-app]") || doc.body;
    while (host.firstChild) host.removeChild(host.firstChild);
    var handle = mount(host, {
      store: app.store, payload: app.payload, domain: ns.DomainAdapter,
      payloadAdapter: ns.PayloadAdapter, model: ns.HeatModel, analytics: ns.DeskV2Analytics
    });
    app.store.subscribe(function (out) { handle.update(out.state, out.intent); });
    if (ns.views) ns.views.heat_hero.handle = handle;
    return { mounted: true, handle: handle, host: host };
  }

  return {
    mount: mount,
    install: install,
    VERSION: VERSION,
    ATTRIBUTION_ID: ATTRIBUTION_ID,
    LEVELS: LEVELS,
    COVERAGE_OF_KEY: COVERAGE_OF_KEY
  };
});
