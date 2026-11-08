"use strict";
/**
 * views/candidate.js - Desk v2 candidate workspace (build-graph node CANDIDATE_WORKSPACE;
 * SPEC section 5 "Central price chart" / "Evidence rail" / "Plan and W/A/S decision" /
 * "Inspector and compare" / "Candidate queue", section 4.2 interaction, section 4.3 coach,
 * section 2 binding contracts; INTERFACES.md sections 1-3; design review protocol sections 2/5).
 *
 * What this view owns
 *   - the header strip (symbol, the payload-declared name context, one plain source line);
 *   - the central price chart, mounted through the VERIFIED chart module
 *     (design/desk_v2/modules/chart.js: create(container, options) -> { render(vm), destroy() });
 *   - the three-part evidence rail: Evidence for / Evidence against / Unknown or unavailable,
 *     every item classified from a DECLARED payload field with its source, session date, a short
 *     explanation, a coach term and a raw drill;
 *   - the Context Coach for the terms the rail uses (non-modal, in normal flow, Escape closes and
 *     returns focus to the invoking term), and its SPEC 4.3 raw-evidence control: the drill of the item
 *     the term was opened from, opened and focused in place through aria-controls - in-app only, never
 *     an external href (the Library route lands with the Library node);
 *   - the disclosure grain of the reading surface: the declared short unit on every numeric rail value
 *     (FIELD_UNITS, taken from the unit the coach already declares - never invented here), one
 *     plain-language interaction hint above the rail sections, a state glyph on every raw summary whose
 *     SHAPE carries open/closed, and dl/dt/dd around every label/value pair;
 *   - the W/A/S decision footer: three equal-weight controls, controlled forms, an append-only
 *     decision record (WATCH / ACT / hypothetical plan / SKIP with a required reason);
 *   - the inspector summary (declared metrics with label + unit + window + source, the two
 *     unreconciled depth readings shown side by side, the pin control for the selected name and the
 *     compare slot);
 *   - the P1 PIN / COMPARE TRAY (build-graph node SELECTION_FABRIC; design/DESIGN_OVERLAYS_20260921.md
 *     law + the API contract in views/overlay.js): the inspector's compare line now carries a VISIBLE
 *     opener whose click hands this view's OWN tray node to `DeskV2Overlay.open({title, body})`. The
 *     tray is built ONCE and re-used on every open (the fabric detaches/re-attaches the node, never
 *     rewrites it), it subscribes to the store so an open tray re-renders live, and it renders
 *     DECLARED facts only: the pinned name and up to two compared names, each with the declared
 *     strength reading + unit + source + session, the EXACT declared reason when a reading is absent,
 *     and the plain statement that the synchronized-cursor chart compare is a later slice. It opens
 *     NOTHING by itself (only the opener click or a caller that hands the node over), it orders no
 *     name against another (no score/rank anywhere), and every control it offers writes through the
 *     store: 'Remove from compare' (compare.toggled), 'Clear compare' (compare.cleared) and the
 *     inspector's 'Pin this name' / 'Unpin this name' (pin.toggled).
 *   - the P2 DECISIONS DRAWER (design/DESIGN_OVERLAYS_20260921.md conversion row P2, same law): the
 *     decision footer's recorded-decisions box STAYS in flow exactly as it was (its heading, the
 *     append-only list #dv2-cand-record-list, the rows with uid/command/reason and the raw drill) and
 *     gains ONE visible opener ("Decisions - open drawer (N)"). The opener hands the SAME list node to
 *     `DeskV2Overlay.open({ title: 'Decisions', body: recordList })`: the fabric moves that node into
 *     the panel and the view takes it back to its box the moment the drawer closes, so the rows (and
 *     the reader's place in them) survive every cycle. The list is re-rendered from state.records on
 *     every store update, so an OPEN drawer follows live; while the drawer holds it, the list states
 *     its own emptiness (a sibling line would stay behind in the footer). It opens nothing by itself
 *     (only the opener click), it deletes nothing, and it lists only what the store recorded.
 *
 * Hard boundaries
 *   - NO metric value is computed, derived, smoothed, rounded, zero-filled or invented here. This
 *     file formats view models built by the adapters (or by the payload's own declared leaves) and
 *     contains no arithmetic and no parse helper at all - the shared structure test scans it.
 *   - Shortcuts are gated on the fabric: while a tray (or any Desk v2 overlay) is open, W/A/S and the
 *     dismissal keys do NOT act behind it (SPEC 4.2: shortcuts are ignored in dialogs). The fabric
 *     swallows Escape and Tab itself; this view asks DeskV2Overlay.isOpen() before its own bindings.
 *   - The rail is a CLASSIFICATION OF DECLARED FIELDS against the boundary the payload itself
 *     states (a positive change, above its own average, setups present, a lit pillar). A value the
 *     payload leaves null/absent lands in "Unknown or unavailable" with its reason - absence stays
 *     absence and is never counted as evidence against.
 *   - No moving average and no second AVWAP is invented: the chart receives exactly the overlays a
 *     source declares (the events pack's one anchored average per name), and its absence is stated
 *     in plain language instead of being drawn.
 *   - Reading copy stays plain: internal keys, field paths and the exact source wording live behind
 *     a collapsed "Raw" drill (SPEC 4.3, design review F5). Raw drills are `<details>`, so they are
 *     out of the reading surface until asked for.
 *   - No reward, score, streak or P&L field exists anywhere in this view or in the records it
 *     writes; a decision is append-only and the only undo is closing a form before confirming.
 */
(function (root, factory) {
  if (typeof module === "object" && module && module.exports) {
    module.exports = factory(require("../modules/chart.js"));
  } else {
    root.DeskV2 = root.DeskV2 || {};
    root.DeskV2.views = root.DeskV2.views || {};
    root.DeskV2.views.candidate = factory(root.DeskV2Chart);
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function (Chart) {
  "use strict";

  var VERSION = "1.0.0";
  var ATTRIBUTION_ID = "attr-satmaps-desk-v2-candidate-20260921-222";
  var BLANK = "\u2014";
  var SOURCE_UNITS = "frozen session pack";
  var SOURCE_TIGHTNESS = "tightness store \u00b7 per-session values";
  var SOURCE_EVENTS = "events pack";

  /* ---------------------------------------------------------------- the P1 tray (SELECTION_FABRIC)
     Copy only: every value the tray renders is read from the declared payload through the adapters,
     so nothing on this node re-derives a reading. TRAY_LATER_SLICE declares the synchronized-cursor
     chart compare as not-yet instead of implying a comparison series exists. */
  var TRAY_TITLE = "Pinned & compared";
  var TRAY_LATER_SLICE = "Synchronized-cursor chart compare is not built yet: this tray lists the declared " +
    "facts, and the shared plot lands in a later slice.";
  var TRAY_NOTE = "Declared facts only: the pinned name and the compared names exactly as this session " +
    "declares them. Names are never ordered against each other here, and nothing is derived.";

  /* the P2 drawer's own declared copy (design/DESIGN_OVERLAYS_20260921.md conversion row P2): the same
     append-only list the in-flow box already renders, opened as a pop-up inside the same screen. */
  var RECORDS_TITLE = "Decisions";

  /* the two declared tightness tokens the metrics pack emits, mapped to the frozen chart tag
     vocabulary (chart suite: "state TIGHT -> 'T', ULTRA -> 'U'; v verbatim"). Any other token is
     passed through verbatim so nothing is invented. */
  var RMV_TAG = { TIGHT: "T", ULTRA: "U" };
  var RMV_TAG_WORD = { T: "tight", U: "ultra-tight" };

  /* Inspector metrics: keys the payload's own declared metric registry defines, plus the two
     raw-tightness store metrics whose window the store declares. Order is fixed (deterministic). */
  var INSPECTOR_KEYS = ["px", "rs63_pp", "adtv_cr", "base_hi", "dist_pivot_pct", "base_depth_pct", "stop_pct"];
  var INSPECTOR_STORE_KEYS = ["rmv", "rmv_state"];

  /* ---------------------------------------------------------------- declared rail units (review F-A)
     ONE declaration point for the short unit token a NUMERIC field rule renders after its value, so the
     rail stops printing bare numbers ("Distance to the stored base high -0.4"). Every token is a
     shortening of the unit the COACH for that field already declares (COACH_TERMS below): the desk
     renders a unit the source declares, it never invents one. A rule whose value is a boolean or a
     declared word list (above50, above200, setups) declares no numeric unit and is deliberately ABSENT
     from this table - its value line stays the declared value, untouched.
     The PILLAR items are not in this table either: their value strings arrive from the payload with
     their unit already inside the string ("Pharmaceuticals & Biotechnology +108.4pp", "7.3% deep",
     "rVol 0.55x", "+0.00% to pivot"), so the view appends nothing there and must never restate them. */
  var FIELD_UNITS = {
    rs63_pp: "pp",       /* COACH_TERMS.rs63.unit: "percentile points (pp), declared per name" */
    c1: "percent",       /* COACH_TERMS.c1.unit: "percent, as declared" */
    dist_hi: "percent",  /* COACH_TERMS.dist_hi.unit: "percent, as declared" */
    rvol20: "ratio"      /* COACH_TERMS.rvol20.unit: "ratio (1.0 = its own average)" */
  };

  /* the raw-drill disclosure glyph. One text glyph; the OPEN state is carried by its SHAPE (the CSS
     `[open]` rule rotates it a quarter turn), never by colour, and the view keeps no state for it -
     a rotation is the only transform used, and it is declared in styles/candidate.css. */
  var RAW_GLYPH = "\u25b8";

  /* ---------------------------------------------------------------- declared-field rail rules
     Every rule reads ONE declared payload leaf and states which of the three sections it belongs
     to. The boundary is the one the payload itself prints (zero, true/false, "the stored average",
     setups present). Nothing is derived and no threshold is authored here. */
  var FIELD_RULES = [
    {
      field: "rs63_pp", label: "Relative strength 63D", term: "rs63",
      judge: function (u) {
        if (typeof u.rs63_pp !== "number") return "unknown";
        return u.rs63_pp > 0 ? "for" : "against";
      },
      value: function (u) { return String(u.rs63_pp); },
      note: function (s) {
        return s === "for" ? "the declared 63-session rank position is above its own zero line"
          : "the declared 63-session rank position is at or below its own zero line";
      }
    },
    {
      field: "above50", label: "Trading above its 50-day average", term: "above50",
      judge: function (u) { return u.above50 === true ? "for" : (u.above50 === false ? "against" : "unknown"); },
      value: function (u) { return String(u.above50); },
      note: function (s) {
        return s === "for" ? "the source declares the latest close above the 50-session average"
          : (s === "against" ? "the source declares the latest close below the 50-session average"
            : "the source declares no value for this field at this session - absence, not a negative");
      }
    },
    {
      field: "above200", label: "Trading above its 200-day average", term: "above200",
      judge: function (u) { return u.above200 === true ? "for" : (u.above200 === false ? "against" : "unknown"); },
      value: function (u) { return String(u.above200); },
      note: function (s) {
        return s === "for" ? "the source declares a long trend that is still intact"
          : (s === "against" ? "the source declares the latest close below the 200-session average"
            : "the source declares no value here (short listing history) - it stays unknown, never a negative");
      }
    },
    {
      field: "setups", label: "Source setups declared tonight", term: "setups",
      judge: function (u) { return Array.isArray(u.setups) && u.setups.length ? "for" : "unknown"; },
      value: function (u) { return Array.isArray(u.setups) ? u.setups.join(", ") : ""; },
      note: function (s) {
        return s === "for" ? "the source lists its own setup flags for this session - descriptive labels, never a score"
          : "the source lists no setup for this name tonight - absence, not evidence against";
      }
    },
    {
      field: "c1", label: "Latest session change", term: "c1",
      judge: function (u) {
        if (typeof u.c1 !== "number") return "unknown";
        if (u.c1 > 0) return "for";
        if (u.c1 < 0) return "against";
        return "unknown";
      },
      value: function (u) { return String(u.c1); },
      note: function (s) {
        return s === "for" ? "the declared change of the latest session is positive"
          : (s === "against" ? "the declared change of the latest session is negative"
            : "the declared change of the latest session is flat - read as unknown, not as support");
      }
    },
    {
      field: "dist_hi", label: "Distance to the stored base high", term: "dist_hi",
      judge: function (u) {
        if (typeof u.dist_hi !== "number") return "unknown";
        return u.dist_hi < 0 ? "against" : "for";
      },
      value: function (u) { return String(u.dist_hi); },
      note: function (s) {
        return s === "against" ? "the close still sits below the stored base high (the pivot)"
          : "the close sits at or above the stored base high";
      }
    },
    {
      field: "rvol20", label: "Activity against its own 20-day average", term: "rvol20",
      judge: function (u) {
        if (typeof u.rvol20 !== "number") return "unknown";
        return u.rvol20 >= 1 ? "for" : "against";
      },
      value: function (u) { return String(u.rvol20); },
      note: function (s) {
        return s === "for" ? "traded value is at or above the name's own 20-session average (1.0 = the average)"
          : "traded value is below the name's own 20-session average (1.0 = the average); activity is a proxy, never buyer identity";
      }
    }
  ];

  /* ---------------------------------------------------------------- coach copy (authored here)
     Declared values shown inside the coach come from the adapters/payload, never from this table. */
  var COACH_TERMS = {
    rs63: {
      label: "Relative strength 63D",
      definition: "How strong this name has been against the cohort over the last 63 sessions, expressed as a position inside the cohort in percentile points. It is a rank position, not a percent return, and it is not a buy signal.",
      unit: "percentile points (pp), declared per name",
      source: "the frozen session pack, declared per name, plus the session the pack was taken from",
      boundary: "the cohort was picked at the final session, so read this as a learning cohort rather than as proof that these names were available to trade on that date."
    },
    above50: {
      label: "Above the 50-day average",
      definition: "Whether the latest close sits above the plain average of the last 50 sessions. The source declares a yes or a no for this session; the desk does not recalculate it.",
      unit: "yes / no, as declared",
      source: "the frozen session pack, declared per name",
      boundary: "in a weak tape plenty of names still sit above it, so a yes is context, not a reason to act."
    },
    above200: {
      label: "Above the 200-day average",
      definition: "Whether the latest close sits above the average of the last 200 sessions. A name with a short listing history has no value here at all.",
      unit: "yes / no, as declared; blank when the source declares nothing",
      source: "the frozen session pack, declared per name",
      boundary: "a blank stays blank on this desk: it is listed as unknown and is never counted against the name."
    },
    setups: {
      label: "Setups",
      definition: "The names of the source's own setup flags for this session, listed exactly as the source writes them. They are descriptive labels produced by the source's rules.",
      unit: "a list of declared labels; empty when the source declares none",
      source: "the frozen session pack, declared per name",
      boundary: "a setup label is not a score and not an instruction; an empty list is absence of evidence, not evidence against."
    },
    c1: {
      label: "Latest session change",
      definition: "The change of the latest close against the previous close, as the source declares it, in percent.",
      unit: "percent, as declared",
      source: "the frozen session pack, declared per name",
      boundary: "one session of movement says nothing about the base or about the next session."
    },
    dist_hi: {
      label: "Distance to the stored base high",
      definition: "How far the latest close sits from the stored base high (the pivot), in percent. A negative value means the close is still below that pivot.",
      unit: "percent, as declared",
      source: "the frozen session pack, declared per name",
      boundary: "this is the source's own distance field; the desk keeps it separate from every other distance reading."
    },
    rvol20: {
      label: "Activity against its own average",
      definition: "Traded value this session against the name's own 20-session average, as a ratio. 1.0 means in line with its own recent average.",
      unit: "ratio (1.0 = its own average)",
      source: "the frozen session pack, declared per name",
      boundary: "activity is a participation proxy; it is never buyer identity, institutional intent or a recommendation."
    },
    pillars: {
      label: "Evidence pillars",
      definition: "The source's six evidence pillars for a name (environment, theme, base, fresh activity, trigger, risk). One that is lit lists supporting evidence, one that is dark is evidence against, and one the source marks unavailable is unknown.",
      unit: "six declared pillars per name, each with the source's own state word",
      source: "the frozen session pack, declared per name",
      boundary: "an unavailable pillar is never counted as evidence against, and no pillar is scored or summed."
    },
    rmv: {
      label: "Raw range tightness",
      definition: "How tight the trading range has been over the store's declared window, on the source's raw scale. Lower means tighter. It is display only.",
      unit: "raw index, over the window the store declares",
      source: "the tightness store, per session, with its declared window",
      boundary: "the desk states the source's scale and never rescales it, ranks it or turns it into a trigger."
    },
    rmv_state: {
      label: "Tightness state",
      definition: "The state word the tightness store declares for the latest session (tight or ultra-tight), with the value it was derived from.",
      unit: "declared state word",
      source: "the tightness store, per session",
      boundary: "state words are labels for a range condition, never an entry signal."
    },
    depth: {
      label: "Base depth and base low distance",
      definition: "Depth is declared twice on two different bases: base depth (how tall the base is against its low) and base low distance (the stop distance). Both are shown side by side.",
      unit: "percent, each on its own declared basis",
      source: "the frozen session pack, declared per name",
      boundary: "the two readings are not merged, averaged or restated as a single depth claim."
    }
  };

  /* ---------------------------------------------------------------- small pure helpers */
  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function textOf(v) { return v === null || v === undefined ? null : String(v); }
  function el(doc, tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function isTypingTarget(node) {
    if (!node || !node.tagName) return false;
    var tag = String(node.tagName).toUpperCase();
    if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return true;
    return node.isContentEditable === true;
  }
  function unitOf(payload, symbol, payloadAdapter) {
    if (!payload || !symbol || !payloadAdapter || typeof payloadAdapter.unitOf !== "function") return null;
    return payloadAdapter.unitOf(payload, symbol);
  }
  /* the deterministic id of a rail item's raw drill ("field:dist_hi" -> "dv2-cand-raw-field-dist_hi"),
     so a control can name the exact drill it opens with aria-controls. A string substitution only -
     the view keeps no lookup table and performs no arithmetic. */
  function rawIdOf(itemId) {
    return "dv2-cand-raw-" + String(itemId).replace(/:/g, "-");
  }
  /* every raw drill is a <details> disclosure built through this one place: the summary carries the
     state glyph (its SHAPE flips when the drill is open - see styles/candidate.css) and the label. */
  function rawSummary(doc, label) {
    var summary = el(doc, "summary", "dv2-raw-summary");
    summary.appendChild(el(doc, "span", "dv2-raw-glyph", RAW_GLYPH));
    summary.appendChild(el(doc, "span", "dv2-raw-label", label));
    return summary;
  }
  function sessionOf(payload, payloadAdapter) {
    if (!payload || !payloadAdapter || typeof payloadAdapter.recordOf !== "function") return null;
    var rec = payloadAdapter.recordOf(payload, "RTS");
    return rec ? rec.asof : null;
  }

  /* ---------------------------------------------------------------- pure models (DOM-free) */

  /* Why a name cannot be acted on. Read through the domain adapter (SPEC 5 "Candidate queue":
     a blocked/ineligible name stays non-actionable). */
  function blockedReason(payload, symbol, domain) {
    if (!symbol) return null;
    var unit = domain && typeof domain.unitRecord === "function" ? domain.unitRecord(payload, symbol) : null;
    if (!unit || unit.availability !== "available") {
      return "No declared record for " + symbol + " in this session's cohort, so this name is ineligible: " +
        "nothing is estimated for it and no decision can be recorded against it" +
        (unit && unit.reason ? " (" + unit.reason + ")" : "") + ".";
    }
    if (unit.fogged === true) {
      return symbol + " is declared fogged by the source, so it stays non-actionable until the source clears it.";
    }
    return null;
  }

  /* The payload-declared name context (industry / sub-industry / rank inside its industry). */
  function nameContext(payload, symbol, payloadAdapter) {
    var raw = unitOf(payload, symbol, payloadAdapter);
    if (!raw) return "";
    var parts = [];
    if (textOf(raw.industry) !== null) parts.push(String(raw.industry));
    if (textOf(raw.sub_industry) !== null && raw.sub_industry !== raw.industry) parts.push(String(raw.sub_industry));
    var rank = raw.rank_in_industry;
    if (isPlain(rank) && typeof rank.rank_within_industry === "number" && typeof rank.industry_universe_size === "number") {
      parts.push("rank " + String(rank.rank_within_industry) + " of " + String(rank.industry_universe_size) + " in its industry");
    }
    return parts.join(" \u00b7 ");
  }

  /* The one-line source statement of the header (plain language; the exact declared wording lives
     in the collapsed raw drill next to it). */
  function sourceLine(payload, symbol, payloadAdapter, domain) {
    var session = textOf(sessionOf(payload, payloadAdapter));
    var universe = payloadAdapter && typeof payloadAdapter.universeOf === "function" ? payloadAdapter.universeOf(payload) : null;
    var parts = ["session " + (session === null ? BLANK : session)];
    if (universe) {
      var names = textOf(universe.symbols_in_cohort);
      var covered = textOf(universe.industries_covered);
      var excluded = textOf(universe.industries_excluded);
      if (names !== null) parts.push(names + " names in the frozen cohort");
      if (covered !== null) parts.push(covered + " industries covered");
      if (excluded !== null) parts.push(excluded + " industries excluded");
      parts.push("groups picked at the final session, so read the cohort as a learning set rather than as opportunity");
    } else {
      parts.push("the frozen session pack is not present in this build, so the cohort is not described");
    }
    if (domain && typeof domain.sourceStrip === "function") {
      var strip = domain.sourceStrip(payload);
      if (strip && textOf(strip.reason) !== null) parts.push(String(strip.reason));
    }
    return parts.join(" \u00b7 ");
  }

  /* The exact declared wording behind the header line (kept off the reading surface: the shell's
     source strip and coach already carry it in plain language). */
  function sourceRaw(payload, symbol, payloadAdapter, domain) {
    var strip = domain && typeof domain.sourceStrip === "function" ? domain.sourceStrip(payload) : null;
    var universe = payloadAdapter && typeof payloadAdapter.universeOf === "function" ? payloadAdapter.universeOf(payload) : null;
    var lines = [];
    lines.push("source file: rts_data.js");
    if (strip) {
      lines.push("declared screen: " + String(strip.sourceMode) + " \u00b7 session: " + String(strip.session) +
        " \u00b7 version: " + String(strip.metricVersion));
      lines.push("exact universe basis: " + String(strip.basis));
      lines.push("exact source disclosure: " + String(strip.disclosure));
    } else {
      lines.push("no source strip is declared by the payload in this build");
    }
    if (universe && textOf(universe.disclosure) !== null && (!strip || textOf(strip.disclosure) === null)) {
      lines.push("exact cohort disclosure: " + String(universe.disclosure));
    }
    lines.push("selected name: " + (textOf(symbol) === null ? "none" : String(symbol)));
    return lines.join(" \u00b7 ");
  }

  /* The chart view model: every value is a declared payload leaf, mapped 1:1 (no computation). */
  function chartVM(payload, symbol, payloadAdapter) {
    if (!payload || !symbol || !payloadAdapter) return null;
    var unit = unitOf(payload, symbol, payloadAdapter);
    if (!unit) return null;
    var ohlc = payloadAdapter.rawOf(payload, "RTS_OHLC");
    var bars = ohlc && isPlain(ohlc.bars) && Array.isArray(ohlc.bars[symbol]) ? ohlc.bars[symbol] : [];
    var events = payloadAdapter.rawOf(payload, "RTS_EVENTS");
    var cohort = events && isPlain(events.cohort) && isPlain(events.cohort[symbol]) ? events.cohort[symbol] : null;
    var overlays = [];
    if (cohort && Array.isArray(cohort.avwap)) {
      var points = [];
      cohort.avwap.forEach(function (p) {
        if (isPlain(p)) points.push({ t: p.date, v: p.v });
      });
      var anchor = isPlain(cohort.avwapAnchor) ? cohort.avwapAnchor : null;
      overlays.push({
        kind: "avwap",
        id: "declared-avwap" + (anchor && textOf(anchor.date) !== null ? "-" + String(anchor.date) : ""),
        label: anchor && textOf(anchor.label) !== null ? String(anchor.label) : "declared anchored average",
        points: points,
        provenance: SOURCE_EVENTS
      });
    }
    var metrics = payloadAdapter.rawOf(payload, "RTS_METRICS");
    var symMetrics = metrics && isPlain(metrics.symbols) && isPlain(metrics.symbols[symbol]) ? metrics.symbols[symbol] : null;
    var rmvTags = [];
    if (symMetrics && Array.isArray(symMetrics.rmvMarkers)) {
      symMetrics.rmvMarkers.forEach(function (m) {
        if (!isPlain(m)) return;
        var state = textOf(m.state);
        rmvTags.push({ t: m.date, state: RMV_TAG[state] === undefined ? state : RMV_TAG[state], v: m.v });
      });
    }
    var baseBounds = null;
    if (typeof unit.base_hi === "number" && typeof unit.base_lo === "number") {
      baseBounds = { hi: unit.base_hi, lo: unit.base_lo };
    }
    return {
      symbol: symbol,
      session: sessionOf(payload, payloadAdapter),
      bars: bars,
      overlays: overlays,
      baseBounds: baseBounds,
      rmvTags: rmvTags,
      readoutFormat: "OHLCV"
    };
  }

  /* The three rail sections. Pillars are classified by the domain adapter (declared states only);
     the declared fields below use the boundary the payload itself prints. */
  function railSections(payload, symbol, domain, payloadAdapter) {
    var sections = { for: [], against: [], unknown: [] };
    if (!symbol) return sections;
    var session = sessionOf(payload, payloadAdapter);
    var unit = unitOf(payload, symbol, payloadAdapter);
    if (!unit) return sections;
    var rail = domain && typeof domain.evidenceRail === "function" ? domain.evidenceRail(payload, symbol) : null;
    if (rail) {
      ["for", "against", "unknown"].forEach(function (bucket) {
        (Array.isArray(rail[bucket]) ? rail[bucket] : []).forEach(function (p) {
          var section = bucket;
          sections[section].push({
            id: "pillar:" + String(p.key),
            field: "pillars." + String(p.key),
            value: textOf(p.state) === null ? "" : String(p.state),
            label: textOf(p.label) === null ? String(p.key) : String(p.label),
            term: "pillars",
            section: section,
            source: SOURCE_UNITS + " \u00b7 pillars",
            date: textOf(session),
            note: textOf(p.note) === null ? "the source declares this pillar without a note" : String(p.note),
            valueLine: (textOf(p.state) === null ? BLANK : String(p.state)) +
              (textOf(p.value) === null ? "" : " \u00b7 " + String(p.value)),
            raw: "source file: rts_data.js \u00b7 path: units[].pillars[" + String(p.n === undefined ? "" : p.n) +
              "] \u00b7 declared state: " + String(p.state) + " \u00b7 lit: " + String(p.lit) +
              " \u00b7 source token: " + String(p.provenance) + " \u00b7 session: " + String(session)
          });
        });
      });
    }
    FIELD_RULES.forEach(function (rule) {
      var section = rule.judge(unit);
      var value = rule.value(unit);
      /* review F-A: the value line carries the unit the COACH declares for this field (FIELD_UNITS,
         one declaration point above). A rule with no declared numeric unit - the booleans and the
         declared setup list - renders its value alone. */
      var declaredUnit = FIELD_UNITS[rule.field];
      var item = {
        id: "field:" + rule.field,
        field: rule.field,
        value: value,
        label: rule.label,
        term: (COACH_TERMS[rule.term] === undefined ? "pillars" : rule.term),
        section: section,
        source: SOURCE_UNITS,
        date: textOf(session),
        note: rule.note(section),
        valueLine: declaredUnit === undefined ? value : value + " " + declaredUnit,
        raw: "source file: rts_data.js \u00b7 path: units[]." + rule.field + " \u00b7 declared value: " + value +
          " \u00b7 session: " + String(session)
      };
      sections[section].push(item);
    });
    /* the two raw-tightness store metrics: their window is declared, their source token is not, so
       they are unknown rather than trusted (the adapter declares build-degraded) */
    if (payloadAdapter && typeof payloadAdapter.storeMetricVMs === "function") {
      payloadAdapter.storeMetricVMs(payload, symbol).forEach(function (vm) {
        if (!vm) return;
        var section = vm.availability === "available" ? "for" : "unknown";
        sections[section].push({
          id: "store:" + String(vm.key),
          field: "store:" + String(vm.key),
          value: String(vm.availability),
          label: textOf(vm.label) === null ? String(vm.key) : String(vm.label),
          term: vm.key === "rmv" ? "rmv" : "rmv_state",
          section: section,
          source: SOURCE_TIGHTNESS,
          date: textOf(session),
          note: vm.availability === "available"
            ? "the store declares this value with its window and its source token"
            : "the store declares the value and its window but no source token, so the value stays unknown instead of trusted",
          valueLine: (vm.value === null ? BLANK : String(vm.value)) +
            (textOf(vm.window) === null ? "" : " \u00b7 " + String(vm.window)),
          raw: "source file: rts_metrics.js \u00b7 path: " + String(vm.source) + " \u00b7 declared value: " +
            String(vm.value) + " \u00b7 availability: " + String(vm.availability) +
            " \u00b7 exact declared reason: " + String(vm.reason) + " \u00b7 session: " + String(session)
        });
      });
    }
    /* every declared metric whose value the payload does not carry lands here with its own reason */
    if (payloadAdapter && typeof payloadAdapter.unitMetricVMs === "function") {
      payloadAdapter.unitMetricVMs(payload, symbol).forEach(function (vm) {
        if (!vm || vm.availability === "available" || vm.availability === "build-degraded") return;
        sections.unknown.push({
          id: "metric:" + String(vm.key),
          field: "metric:" + String(vm.key),
          value: String(vm.availability),
          label: textOf(vm.label) === null ? String(vm.key) : String(vm.label),
          term: "pillars",
          section: "unknown",
          source: SOURCE_UNITS,
          date: textOf(session),
          note: "the source declares no value for this metric at this session, so it is listed here as unknown rather than " +
            "estimated, filled in or counted against the name",
          valueLine: BLANK + " \u00b7 no declared value",
          raw: "source file: rts_data.js \u00b7 path: " + String(vm.source) + " \u00b7 availability: " +
            String(vm.availability) + " \u00b7 exact declared reason: " + String(vm.reason)
        });
      });
    }
    return sections;
  }

  /* Inspector rows: declared label/value/unit/window/source per metric, with the exact declared
     wording (which can contain internal keys) behind a raw drill. */
  function metricRows(payload, symbol, payloadAdapter) {
    var rows = [];
    if (!payload || !symbol || !payloadAdapter) return rows;
    var session = textOf(sessionOf(payload, payloadAdapter)) || BLANK;
    var sessionSource = "the frozen session pack \u00b7 session " + session;
    function push(vm, kind) {
      if (!vm) return;
      var missing = [];
      if (vm.value === null) missing.push("no value");
      if (vm.formula === null) missing.push("no formula");
      if (vm.window === null) missing.push("no window");
      if (vm.provenance === null) missing.push("no source token");
      rows.push({
        key: String(vm.key),
        label: textOf(vm.label) === null ? String(vm.key) : String(vm.label),
        value: vm.value === null ? BLANK : String(vm.value),
        unit: textOf(vm.unit) === null ? BLANK + " no unit declared" : String(vm.unit),
        window: textOf(vm.window) === null ? BLANK + " not declared by the source" : String(vm.window),
        source: kind === "store" ? "the tightness store \u00b7 per-session values \u00b7 session " + session : sessionSource,
        reason: missing.length
          ? "the source declares " + missing.join(", ") + " for this value \u2014 see the raw drill"
          : "the source declares a value, unit, formula, window and source token for this value",
        availability: String(vm.availability),
        raw: "source file: rts_data.js \u00b7 path: " + String(vm.source) + " \u00b7 declared value: " + String(vm.value) +
          " \u00b7 unit: " + String(vm.unit) + " \u00b7 formula: " + String(vm.formula) + " \u00b7 window: " +
          String(vm.window) + " \u00b7 source token: " + String(vm.provenance) + " \u00b7 availability: " +
          String(vm.availability) + " \u00b7 version: " + String(vm.version) + " \u00b7 exact declared reason: " +
          String(vm.reason)
      });
    }
    INSPECTOR_KEYS.forEach(function (key) { push(payloadAdapter.metricVM(payload, symbol, key), "unit"); });
    INSPECTOR_STORE_KEYS.forEach(function (key) { push(payloadAdapter.metricVM(payload, symbol, key), "store"); });
    return rows;
  }

  /* The two declared depth readings, side by side, never merged (SPEC section 8 stop condition;
     design review protocol 5.7: both render labelled, never one silently). */
  function depthNote(rows) {
    function find(key) {
      var hit = rows.filter(function (r) { return r.key === key; })[0];
      return hit || null;
    }
    var depth = find("base_depth_pct");
    var stop = find("stop_pct");
    var head = "Depth is declared twice, on two different bases, so both readings are shown and never merged into one number: ";
    if (!depth || !stop || depth.value === BLANK || stop.value === BLANK) {
      return head + "one of the two declared readings is missing (base depth " +
        (depth ? depth.value : BLANK) + ", base low distance " + (stop ? stop.value : BLANK) +
        "), so no depth claim is made from it.";
    }
    return head + "base depth " + depth.value + " percent (the height of the base against its low) and base low distance " +
      stop.value + " percent (the stop distance). A single combined depth wording is withheld until those two bases are reconciled.";
  }

  /* ---------------------------------------------------------------- the view */
  function mount(host, options) {
    if (!host || !host.ownerDocument) throw new Error("DeskV2.views.candidate.mount(host, options): a host element is required");
    var opts = options || {};
    var doc = host.ownerDocument;
    var store = opts.store;
    var payload = opts.payload || null;
    var domain = opts.domain || null;
    var payloadAdapter = opts.payloadAdapter || null;
    var chartModule = opts.chart || Chart || null;
    if (!store) throw new Error("DeskV2.views.candidate.mount: the presentation store is required");

    /* ---- skeleton (created once; render() only fills it, so focus and scroll survive) ---- */
    var root = el(doc, "section", "dv2-cand");
    root.id = "dv2-candidate";
    root.setAttribute("data-dv2-view", "candidate");
    root.setAttribute("data-dv2-state", "pending");
    root.setAttribute("data-dv2-symbol", "");
    root.setAttribute("aria-labelledby", "dv2-cand-title");

    var head = el(doc, "header", "dv2-cand-head");
    head.id = "dv2-cand-head";
    var headTitle = el(doc, "h2", "dv2-cand-title", "Candidate workspace");
    headTitle.id = "dv2-cand-title";
    head.appendChild(headTitle);
    var who = el(doc, "p", "dv2-cand-who");
    var symbolNode = el(doc, "span", "dv2-cand-symbol", "No name selected");
    symbolNode.id = "dv2-cand-symbol";
    var contextNode = el(doc, "span", "dv2-cand-context", "");
    contextNode.id = "dv2-cand-context";
    who.appendChild(symbolNode);
    who.appendChild(contextNode);
    head.appendChild(who);
    var sourceNode = el(doc, "p", "dv2-cand-source", "");
    sourceNode.id = "dv2-cand-source";
    head.appendChild(sourceNode);
    var sourceRawBox = el(doc, "details", "dv2-raw");
    sourceRawBox.id = "dv2-cand-source-raw";
    sourceRawBox.appendChild(rawSummary(doc, "Exact source wording"));
    var sourceRawCode = el(doc, "code", "dv2-raw-code", "");
    sourceRawCode.id = "dv2-cand-source-raw-code";
    sourceRawBox.appendChild(sourceRawCode);
    head.appendChild(sourceRawBox);
    var blockedNode = el(doc, "p", "dv2-cand-blocked", "");
    blockedNode.id = "dv2-cand-blocked";
    blockedNode.hidden = true;
    head.appendChild(blockedNode);
    root.appendChild(head);

    var grid = el(doc, "div", "dv2-cand-grid");
    var column = el(doc, "div", "dv2-cand-column");

    /* chart band */
    var chartBand = el(doc, "section", "dv2-cand-chart");
    chartBand.id = "dv2-cand-chart";
    chartBand.setAttribute("aria-labelledby", "dv2-cand-chart-title");
    var chartTitle = el(doc, "h3", "dv2-cand-subtitle", "Price, base and activity");
    chartTitle.id = "dv2-cand-chart-title";
    chartBand.appendChild(chartTitle);
    var chartNote = el(doc, "p", "dv2-cand-note", "");
    chartNote.id = "dv2-cand-chart-note";
    chartBand.appendChild(chartNote);
    var chartHost = el(doc, "div", "dv2-cand-chart-host");
    chartHost.id = "dv2-cand-chart-host";
    chartBand.appendChild(chartHost);
    var chartEmpty = el(doc, "div", "dv2-cand-empty");
    chartEmpty.id = "dv2-cand-chart-empty";
    chartBand.appendChild(chartEmpty);
    column.appendChild(chartBand);

    /* evidence rail */
    var rail = el(doc, "section", "dv2-cand-rail");
    rail.id = "dv2-cand-rail";
    rail.setAttribute("aria-labelledby", "dv2-cand-rail-title");
    var railTitle = el(doc, "h3", "dv2-cand-subtitle", "Evidence");
    railTitle.id = "dv2-cand-rail-title";
    rail.appendChild(railTitle);
    var railRule = el(doc, "p", "dv2-cand-note",
      "Three equal sections, filled only from fields the source declares, each with its source, its session date and a raw drill. " +
      "A missing value is listed as unknown with its reason and is never counted against the name.");
    rail.appendChild(railRule);
    /* review P2: one plain-language line that names the interaction, so "Raw" is not a word the reader
       has to guess at (jevocks names its own disclosure the same way, in its own voice). */
    var railHint = el(doc, "p", "dv2-cand-hint", "Open a Raw row to read the exact source wording behind it.");
    rail.appendChild(railHint);
    var railCols = el(doc, "div", "dv2-rail-cols");
    var RAIL_SECTIONS = [
      { id: "for", heading: "Evidence for" },
      { id: "against", heading: "Evidence against" },
      { id: "unknown", heading: "Unknown or unavailable" }
    ];
    var railNodes = {};
    RAIL_SECTIONS.forEach(function (decl) {
      var sec = el(doc, "section", "dv2-rail-sec");
      sec.id = "dv2-cand-rail-" + decl.id;
      sec.setAttribute("data-dv2-rail", decl.id);
      sec.setAttribute("aria-labelledby", "dv2-cand-rail-head-" + decl.id);
      var h = el(doc, "h4", "dv2-rail-heading", decl.heading);
      h.id = "dv2-cand-rail-head-" + decl.id;
      sec.appendChild(h);
      var count = el(doc, "p", "dv2-rail-count", "");
      sec.appendChild(count);
      var list = el(doc, "ul", "dv2-rail-items");
      sec.appendChild(list);
      var empty = el(doc, "p", "dv2-rail-empty", "");
      empty.hidden = true;
      sec.appendChild(empty);
      railNodes[decl.id] = { sec: sec, count: count, list: list, empty: empty };
      railCols.appendChild(sec);
    });
    rail.appendChild(railCols);
    column.appendChild(rail);
    grid.appendChild(column);

    /* inspector */
    var inspector = el(doc, "aside", "dv2-cand-inspector");
    inspector.id = "dv2-cand-inspector";
    inspector.setAttribute("aria-labelledby", "dv2-cand-inspector-title");
    var insTitle = el(doc, "h3", "dv2-cand-subtitle", "Inspector");
    insTitle.id = "dv2-cand-inspector-title";
    inspector.appendChild(insTitle);
    var insLine = el(doc, "p", "dv2-cand-ins-line");
    insLine.appendChild(el(doc, "span", "dv2-cand-ins-key", "Selected"));
    var insSymbol = el(doc, "span", "dv2-cand-ins-value", "none");
    insSymbol.id = "dv2-cand-ins-symbol";
    insLine.appendChild(insSymbol);
    inspector.appendChild(insLine);
    /* SELECTION_FABRIC: the pin control for the selected name. One pin slot; the label states the
       action it will take and aria-pressed carries the current state (never colour alone). */
    var pinLine = el(doc, "p", "dv2-cand-pin-line");
    var pinBtn = el(doc, "button", "dv2-cand-pin", "Pin this name");
    pinBtn.id = "dv2-cand-pin";
    pinBtn.setAttribute("type", "button");
    pinBtn.setAttribute("aria-pressed", "false");
    pinBtn.setAttribute("data-dv2-pin", "selected");
    pinBtn.disabled = true;
    pinBtn.addEventListener("click", function () {
      var sym = symbolOf();
      if (!sym) return;
      store.dispatch({ type: "pin.toggled", symbol: sym, surface: "candidate.pin" });
    });
    pinLine.appendChild(pinBtn);
    inspector.appendChild(pinLine);
    var metricList = el(doc, "ul", "dv2-cand-metrics");
    metricList.id = "dv2-cand-metrics";
    inspector.appendChild(metricList);
    var depthNode = el(doc, "p", "dv2-cand-note dv2-cand-depth");
    depthNode.id = "dv2-cand-depth-note";
    inspector.appendChild(depthNode);
    /* the compare slot: the declared comparison line (unchanged wording - the e2e suite reads this
       exact text) plus the tray's own VISIBLE opener, in the same spot the line always occupied. */
    var compareNode = el(doc, "div", "dv2-cand-compare");
    compareNode.id = "dv2-cand-compare";
    var compareLine = el(doc, "p", "dv2-cand-compare-line", "");
    compareLine.id = "dv2-cand-compare-line";
    compareNode.appendChild(compareLine);
    var trayOpenBtn = el(doc, "button", "dv2-cand-tray-open", "");
    trayOpenBtn.id = "dv2-cand-tray-open";
    trayOpenBtn.setAttribute("type", "button");
    trayOpenBtn.setAttribute("aria-haspopup", "dialog");
    trayOpenBtn.setAttribute("aria-expanded", "false");
    trayOpenBtn.addEventListener("click", function () { openTray(); });
    compareNode.appendChild(trayOpenBtn);
    var compareNote = el(doc, "p", "dv2-cand-compare-note",
      "The tray opens inside this screen; closing it loses neither the pin nor the comparison set.");
    compareNode.appendChild(compareNote);
    inspector.appendChild(compareNode);
    grid.appendChild(inspector);
    root.appendChild(grid);

    /* decision footer */
    var decision = el(doc, "section", "dv2-cand-decision");
    decision.id = "dv2-cand-decision";
    decision.setAttribute("aria-labelledby", "dv2-cand-decision-title");
    var decTitle = el(doc, "h3", "dv2-cand-subtitle", "Record your decision");
    decTitle.id = "dv2-cand-decision-title";
    decision.appendChild(decTitle);
    decision.appendChild(el(doc, "p", "dv2-cand-note",
      "Three equal choices, one append-only record. Nothing here places an order or claims a fill: an ACT entry is a " +
      "hypothetical plan, locked as planned, never as executed, and it cannot be edited afterwards."));
    var decBoundary = el(doc, "p", "dv2-cand-boundary", "");
    decBoundary.id = "dv2-cand-decision-note";
    decBoundary.textContent = "No order, no fill, no P&L: ACT is hypothetical, SKIP needs a reason, and no choice is scored.";
    decision.appendChild(decBoundary);
    var cmdRow = el(doc, "div", "dv2-cmd-row");
    cmdRow.setAttribute("role", "group");
    cmdRow.setAttribute("aria-label", "Decision commands");
    var CMD_DECL = [
      { id: "WATCH", hint: "keep under observation" },
      { id: "ACT", hint: "record a hypothetical plan" },
      { id: "SKIP", hint: "record why" }
    ];
    var cmdNodes = {};
    CMD_DECL.forEach(function (decl) {
      var btn = el(doc, "button", "dv2-cmd");
      btn.id = "dv2-cmd-" + String(decl.id).toLowerCase();
      btn.setAttribute("type", "button");
      btn.setAttribute("data-dv2-cmd", decl.id);
      btn.setAttribute("aria-expanded", "false");
      btn.appendChild(el(doc, "span", "dv2-cmd-label", decl.id));
      btn.appendChild(el(doc, "span", "dv2-cmd-hint", decl.hint));
      btn.addEventListener("click", function () { openForm(decl.id); });
      cmdNodes[decl.id] = btn;
      cmdRow.appendChild(btn);
    });
    decision.appendChild(cmdRow);
    var formsWrap = el(doc, "div", "dv2-cand-forms");
    formsWrap.id = "dv2-cand-forms";

    /* WATCH form */
    var watchForm = el(doc, "form", "dv2-cand-form");
    watchForm.id = "dv2-cand-form-watch";
    watchForm.setAttribute("data-dv2-form", "WATCH");
    watchForm.hidden = true;
    watchForm.setAttribute("novalidate", "");
    watchForm.appendChild(el(doc, "h4", "dv2-form-title", "WATCH"));
    watchForm.appendChild(el(doc, "p", "dv2-form-caveat",
      "WATCH keeps this name under observation. One append-only record is written for this session; nothing else changes, " +
      "no order is placed and no fill is claimed."));
    var watchConfirm = el(doc, "button", "dv2-form-confirm", "Record WATCH");
    watchConfirm.id = "dv2-cand-watch-confirm";
    watchConfirm.setAttribute("type", "submit");
    watchForm.appendChild(formActions(doc, watchConfirm));
    formsWrap.appendChild(watchForm);

    /* ACT form */
    var actForm = el(doc, "form", "dv2-cand-form");
    actForm.id = "dv2-cand-form-act";
    actForm.setAttribute("data-dv2-form", "ACT");
    actForm.hidden = true;
    actForm.setAttribute("novalidate", "");
    actForm.appendChild(el(doc, "h4", "dv2-form-title", "ACT a hypothetical plan"));
    actForm.appendChild(el(doc, "p", "dv2-form-caveat dv2-form-caveat-strong",
      "This is hypothetical: no order is placed, no fill is claimed, and sizing is withheld because no approved risk policy is wired. " +
      "The plan is locked as PLANNED."));
    var actFieldset = el(doc, "fieldset", "dv2-form-field");
    actFieldset.appendChild(el(doc, "legend", "dv2-form-legend", "Plan type (required)"));
    var actRadios = el(doc, "div", "dv2-form-choices");
    [["DIRECT", "Direct: one declared condition."], ["CONDITIONAL", "Conditional: only if the trigger is met."]].forEach(function (pair) {
      var label = el(doc, "label", "dv2-choice");
      var input = el(doc, "input", "dv2-choice-input");
      input.setAttribute("type", "radio");
      input.setAttribute("name", "dv2-plan-type");
      input.setAttribute("value", pair[0]);
      if (pair[0] === "DIRECT") input.id = "dv2-act-direct"; else input.id = "dv2-act-conditional";
      input.addEventListener("change", refreshFormGuards);
      label.appendChild(input);
      label.appendChild(el(doc, "span", "dv2-choice-label", pair[1]));
      actRadios.appendChild(label);
    });
    actFieldset.appendChild(actRadios);
    actForm.appendChild(actFieldset);
    actForm.appendChild(field(doc, "dv2-act-trigger", "Trigger (required)", "What would have to happen before this plan could be considered."));
    actForm.appendChild(field(doc, "dv2-act-invalidation", "Invalidation", "What would make this plan wrong."));
    actForm.appendChild(field(doc, "dv2-act-reason", "Reason", "Why this name, in your own words."));
    var actConfirm = el(doc, "button", "dv2-form-confirm", "Record hypothetical plan");
    actConfirm.id = "dv2-cand-act-confirm";
    actConfirm.setAttribute("type", "submit");
    actForm.appendChild(formActions(doc, actConfirm));
    formsWrap.appendChild(actForm);

    /* SKIP form */
    var skipForm = el(doc, "form", "dv2-cand-form");
    skipForm.id = "dv2-cand-form-skip";
    skipForm.setAttribute("data-dv2-form", "SKIP");
    skipForm.hidden = true;
    skipForm.setAttribute("novalidate", "");
    skipForm.appendChild(el(doc, "h4", "dv2-form-title", "SKIP"));
    skipForm.appendChild(el(doc, "p", "dv2-form-caveat",
      "SKIP records why this name is passed over tonight. A reason is required; it is stored exactly as written."));
    skipForm.appendChild(field(doc, "dv2-skip-reason", "Why this name is skipped (required)",
      "One honest sentence is enough. No action is required of you at all."));
    var skipConfirm = el(doc, "button", "dv2-form-confirm", "Record SKIP");
    skipConfirm.id = "dv2-cand-skip-confirm";
    skipConfirm.setAttribute("type", "submit");
    skipForm.appendChild(formActions(doc, skipConfirm));
    formsWrap.appendChild(skipForm);
    decision.appendChild(formsWrap);

    var announce = el(doc, "p", "dv2-cand-announce", "");
    announce.id = "dv2-cand-announce";
    announce.setAttribute("role", "status");
    announce.setAttribute("aria-live", "polite");
    decision.appendChild(announce);

    var recordsBox = el(doc, "div", "dv2-cand-records");
    recordsBox.id = "dv2-cand-records";
    recordsBox.appendChild(el(doc, "h4", "dv2-form-title", "Recorded decisions for this name (append-only)"));
    var recordList = el(doc, "ol", "dv2-record-list");
    recordList.id = "dv2-cand-record-list";
    recordsBox.appendChild(recordList);
    var recordEmpty = el(doc, "p", "dv2-record-empty", "");
    recordEmpty.id = "dv2-cand-record-empty";
    recordsBox.appendChild(recordEmpty);
    /* the P2 conversion's ONE way in (law 2: opening is always a deliberate action): a visible opener
       that hands the SAME list node above to the fabric. The list keeps its in-flow home: it is moved
       into the panel on open and taken back here the moment the drawer closes. */
    var recordsOpenBtn = el(doc, "button", "dv2-cand-records-open", "");
    recordsOpenBtn.id = "dv2-cand-records-open";
    recordsOpenBtn.setAttribute("type", "button");
    recordsOpenBtn.setAttribute("aria-haspopup", "dialog");
    recordsOpenBtn.setAttribute("aria-expanded", "false");
    recordsOpenBtn.addEventListener("click", function () { openRecordsDrawer(); });
    recordsBox.appendChild(recordsOpenBtn);
    recordsBox.appendChild(el(doc, "p", "dv2-cand-records-note",
      "The drawer opens inside this screen and holds this same append-only list; closing it loses no record."));
    decision.appendChild(recordsBox);
    root.appendChild(decision);

    /* in-view Context Coach: non-modal, in normal flow, below the rail */
    var coach = el(doc, "aside", "dv2-cand-coach");
    coach.id = "dv2-cand-coach";
    coach.setAttribute("aria-label", "Context Coach");
    coach.hidden = true;
    var coachHead = el(doc, "div", "dv2-cand-coach-head");
    coachHead.appendChild(el(doc, "h3", "dv2-cand-coach-kicker", "Context Coach"));
    var coachClose = el(doc, "button", "dv2-cand-coach-close", "Close");
    coachClose.id = "dv2-cand-coach-close";
    coachClose.setAttribute("type", "button");
    coachHead.appendChild(coachClose);
    coach.appendChild(coachHead);
    var coachTerm = el(doc, "h4", "dv2-cand-coach-term", "");
    coachTerm.id = "dv2-cand-coach-term";
    coach.appendChild(coachTerm);
    var coachLines = el(doc, "div", "dv2-cand-coach-lines");
    coachLines.id = "dv2-cand-coach-lines";
    coach.appendChild(coachLines);
    /* SPEC 4.3 requires the coach to carry a link to raw evidence/library. The Library route does not
       exist yet (it lands with the journal/Library node), so this control wires to the originating
       item's OWN raw drill instead: an in-app disclosure target named by aria-controls, keyboard
       operable like any button, and never an external href (the bundle is offline: zero runtime
       network fetches, manifest.offline). When the Library node lands, its link joins this line
       rather than replacing the in-app target. */
    var coachEvidence = el(doc, "p", "dv2-cand-coach-line dv2-cand-coach-evidence");
    coachEvidence.id = "dv2-cand-coach-evidence-line";
    coachEvidence.hidden = true;
    coachEvidence.appendChild(el(doc, "span", "dv2-cand-coach-key", "Raw evidence: "));
    var coachEvidenceBtn = el(doc, "button", "dv2-cand-coach-evidence-open", "Open this item's raw drill");
    coachEvidenceBtn.id = "dv2-cand-coach-evidence";
    coachEvidenceBtn.setAttribute("type", "button");
    coachEvidenceBtn.setAttribute("aria-expanded", "false");
    coachEvidenceBtn.addEventListener("click", openEvidence);
    coachEvidence.appendChild(coachEvidenceBtn);
    coachEvidence.appendChild(el(doc, "span", "dv2-cand-coach-value",
      " the exact declared wording for the item this term came from; the Library view does not exist yet, so the drill opens in place."));
    coach.appendChild(coachEvidence);
    root.appendChild(coach);

    host.appendChild(root);

    /* ---- state ---- */
    var openFormId = null;
    var chartInstance = null;
    var chartSignature = null;
    var coachTermId = null;
    var coachInvoker = null;
    var coachEvidenceRawId = null;
    var lastRecordUid = null;

    function formActions(d, confirmBtn) {
      var wrap = el(d, "div", "dv2-form-actions");
      wrap.appendChild(confirmBtn);
      var close = el(d, "button", "dv2-form-close", "Close");
      close.setAttribute("type", "button");
      close.setAttribute("data-dv2-close", "1");
      close.addEventListener("click", function () { closeForm(); });
      wrap.appendChild(close);
      return wrap;
    }
    function field(d, id, labelText, hintText) {
      var wrap = el(d, "div", "dv2-form-field");
      var label = el(d, "label", "dv2-form-label", labelText);
      label.setAttribute("for", id);
      wrap.appendChild(label);
      var control = el(d, "textarea", "dv2-form-input");
      control.id = id;
      control.setAttribute("rows", "2");
      control.addEventListener("input", refreshFormGuards);
      wrap.appendChild(control);
      wrap.appendChild(el(d, "p", "dv2-form-hint", hintText));
      return wrap;
    }

    /* ---- guards: the two refusals the contract demands, enforced before the store sees them ---- */
    function actPlanType() {
      var inputs = actForm.querySelectorAll("input[name=\"dv2-plan-type\"]");
      var value = null;
      Array.prototype.slice.call(inputs).forEach(function (n) { if (n.checked) value = n.value; });
      return value;
    }
    function textValue(id) {
      var node = doc.getElementById(id);
      if (!node || typeof node.value !== "string") return "";
      return node.value.replace(/^\s+|\s+$/g, "");
    }
    function refreshFormGuards() {
      var planType = actPlanType();
      var trigger = textValue("dv2-act-trigger");
      actConfirm.disabled = !(planType !== null && trigger.length > 0);
      skipConfirm.disabled = textValue("dv2-skip-reason").length === 0;
    }

    /* ---- forms ---- */
    function openForm(id) {
      if (!id || cmdNodes[id] === undefined) return;
      if (cmdNodes[id].disabled === true) return;
      openFormId = id;
      ["WATCH", "ACT", "SKIP"].forEach(function (key) {
        var form = formOf(key);
        if (form) form.hidden = key !== id;
        cmdNodes[key].setAttribute("aria-expanded", key === id ? "true" : "false");
      });
      refreshFormGuards();
      var first = formOf(id) ? formOf(id).querySelector("textarea, input[type=\"radio\"]") : null;
      if (first && typeof first.focus === "function") first.focus();
    }
    function closeForm() {
      var previous = openFormId;
      openFormId = null;
      ["WATCH", "ACT", "SKIP"].forEach(function (key) {
        var form = formOf(key);
        if (form) form.hidden = true;
        cmdNodes[key].setAttribute("aria-expanded", "false");
      });
      announce.textContent = "";
      /* focus returns to the command that opened the form: leaving it on a hidden field would
         swallow the next keystroke (and W/A/S would stop reaching the desk) */
      var back = previous === null ? null : cmdNodes[previous];
      if (back && back.disabled !== true && typeof back.focus === "function") back.focus();
    }
    function formOf(id) {
      if (id === "WATCH") return watchForm;
      if (id === "ACT") return actForm;
      if (id === "SKIP") return skipForm;
      return null;
    }

    function symbolOf() {
      var state = store.getState();
      return state && state.presentation ? state.presentation.selectedSymbol : null;
    }
    function blockedNow() {
      return blockedReason(payload, symbolOf(), domain);
    }

    /* ---- the P1 pin / compare tray (SELECTION_FABRIC; design/DESIGN_OVERLAYS_20260921.md law) ----
       The tray node is built ONCE per mount and kept here: open() is handed the SAME node every time,
       so the fabric only detaches/re-attaches it and everything the reader set survives close/reopen
       (law 3). renderTray() re-reads the store and is called from render(), so an OPEN tray updates
       live when any surface changes the pin or the comparison set. Nothing here opens a surface by
       itself: the opener's click is the only entry point (law 2). */
    var trayNode = null;
    var trayParts = null;
    var lastTrayCloseReason = null;
    /* the P2 drawer's own declared observation surface (same shape as the tray's) */
    var recordsOpen = false;
    var lastRecordsCloseReason = null;

    function overlayApi() {
      var scope = doc.defaultView;
      return scope && scope.DeskV2Overlay ? scope.DeskV2Overlay : null;
    }
    function trayIsOpen() {
      var api = overlayApi();
      return !!(api && typeof api.isOpen === "function" && api.isOpen() === true);
    }
    function pinsOf(state) {
      return state && isPlain(state.pins) ? state.pins : { pinnedSymbol: null };
    }
    function comparedIds() {
      var state = store.getState();
      var ids = state && state.presentation && Array.isArray(state.presentation.compareIds)
        ? state.presentation.compareIds : [];
      return ids.filter(function (id) { return textOf(id) !== null; });
    }
    /* the declared strength reading, copied from the payload's own metric view model; an absent value
       renders the EXACT declared reason the adapter carries - never a blank, never a substitute. */
    function declaredReadingLine(symbol) {
      var vm = payloadAdapter && typeof payloadAdapter.metricVM === "function"
        ? payloadAdapter.metricVM(payload, symbol, "rs63_pp") : null;
      if (!vm) {
        return "declared reading: the payload adapters are not loaded in this build, so no declared value is shown";
      }
      var label = textOf(vm.label) === null ? "declared reading" : String(vm.label);
      if (vm.value === null || vm.value === undefined) {
        return label + ": not declared \u2014 " + (textOf(vm.reason) === null
          ? "the source declares no value here and gives no reason for it" : String(vm.reason));
      }
      return label + " " + String(vm.value) + (textOf(vm.unit) === null ? "" : " " + String(vm.unit)) +
        " \u00b7 source: " + SOURCE_UNITS + " \u00b7 session " +
        (textOf(vm.asOf) === null ? "not declared" : String(vm.asOf));
    }
    /* Whether a price series is declared for this name, using the pack's own row count (never a
       computed statistic). None declared is stated plainly - and no comparison is drawn either way. */
    function declaredSeriesLine(symbol) {
      var ohlc = payloadAdapter && typeof payloadAdapter.rawOf === "function"
        ? payloadAdapter.rawOf(payload, "RTS_OHLC") : null;
      var bars = ohlc && isPlain(ohlc.bars) && Array.isArray(ohlc.bars[symbol]) ? ohlc.bars[symbol] : null;
      if (!bars || bars.length === 0) {
        return "declared price series: none in this session's pack, so nothing could be plotted against another name";
      }
      return "declared price series: " + String(bars.length) + " observed rows for this session";
    }

    function trayBuild() {
      trayNode = el(doc, "div", "dv2-tray");
      trayNode.setAttribute("data-dv2-tray", "");
      var note = el(doc, "p", "dv2-tray-note", TRAY_NOTE);
      note.id = "dv2-tray-note";
      trayNode.appendChild(note);

      var pinSec = el(doc, "section", "dv2-tray-sec");
      pinSec.setAttribute("data-dv2-tray-pin", "");
      pinSec.id = "dv2-tray-pin";
      pinSec.appendChild(el(doc, "h3", "dv2-tray-heading", "Pinned name"));
      var pinBody = el(doc, "div", "dv2-tray-pin-body");
      pinBody.id = "dv2-tray-pin-body";
      pinSec.appendChild(pinBody);
      trayNode.appendChild(pinSec);

      var cmpSec = el(doc, "section", "dv2-tray-sec");
      cmpSec.id = "dv2-tray-compares";
      cmpSec.setAttribute("data-dv2-tray-word", "compared names");
      cmpSec.appendChild(el(doc, "h3", "dv2-tray-heading", "Compared names"));
      var cmpCount = el(doc, "p", "dv2-tray-count", "");
      cmpCount.id = "dv2-tray-count";
      cmpSec.appendChild(cmpCount);
      var list = el(doc, "ul", "dv2-tray-list");
      list.id = "dv2-tray-list";
      list.setAttribute("data-dv2-tray-compares", "");
      cmpSec.appendChild(list);
      var empty = el(doc, "p", "dv2-tray-empty", "");
      empty.id = "dv2-tray-empty";
      cmpSec.appendChild(empty);
      var clear = el(doc, "button", "dv2-tray-clear", "Clear compare");
      clear.id = "dv2-tray-clear";
      clear.setAttribute("type", "button");
      clear.addEventListener("click", function () {
        store.dispatch({ type: "compare.cleared", surface: "tray.clear" });
      });
      cmpSec.appendChild(clear);
      var later = el(doc, "p", "dv2-tray-note dv2-tray-later", TRAY_LATER_SLICE);
      later.id = "dv2-tray-later";
      cmpSec.appendChild(later);
      trayNode.appendChild(cmpSec);

      trayParts = { pinBody: pinBody, cmpCount: cmpCount, list: list, empty: empty, clear: clear };
      return trayNode;
    }

    function trayCard(symbol) {
      var li = el(doc, "li", "dv2-tray-card");
      li.setAttribute("data-dv2-tray-compare", symbol);
      li.appendChild(el(doc, "span", "dv2-tray-sym", symbol));
      li.appendChild(el(doc, "p", "dv2-tray-line", declaredReadingLine(symbol)));
      li.appendChild(el(doc, "p", "dv2-tray-line", declaredSeriesLine(symbol)));
      li.appendChild(el(doc, "p", "dv2-tray-line dv2-tray-later", TRAY_LATER_SLICE));
      var remove = el(doc, "button", "dv2-tray-remove", "Remove from compare");
      remove.setAttribute("type", "button");
      remove.setAttribute("data-dv2-tray-remove", symbol);
      remove.addEventListener("click", function () {
        store.dispatch({ type: "compare.toggled", symbol: symbol, surface: "tray.remove" });
      });
      li.appendChild(remove);
      return li;
    }

    function renderTray() {
      if (!trayNode || !trayParts) return;
      var state = store.getState();
      var pinned = textOf(pinsOf(state).pinnedSymbol);
      var compares = comparedIds();
      /* A control inside the tray that this rebuild detaches gets its focus handed to the EQUIVALENT
         node (same Remove target), else to the tray's first control - the tray is a modal surface, so
         focus must never fall out of it, and it must never jump to the bottom of the tray either. */
      var prev = doc.activeElement;
      var prevRemove = prev && prev.getAttribute ? prev.getAttribute("data-dv2-tray-remove") : null;
      var focusWasInside = !!(prev && trayNode.contains(prev));
      var open = trayIsOpen();

      trayParts.pinBody.textContent = "";
      if (pinned === null) {
        trayParts.pinBody.appendChild(el(doc, "p", "dv2-tray-line dv2-tray-empty-line",
          "No name is pinned yet. Use \"Pin this name\" in the inspector for the selected name, then open this tray again."));
      } else {
        trayParts.pinBody.appendChild(el(doc, "p", "dv2-tray-line dv2-tray-sym", pinned));
        trayParts.pinBody.appendChild(el(doc, "p", "dv2-tray-line", declaredReadingLine(pinned)));
        trayParts.pinBody.appendChild(el(doc, "p", "dv2-tray-line", declaredSeriesLine(pinned)));
      }

      trayParts.cmpCount.textContent = "Compared names: " + String(compares.length) +
        " of 2 \u00b7 in the order this desk recorded them.";
      trayParts.list.textContent = "";
      compares.forEach(function (sym) { trayParts.list.appendChild(trayCard(sym)); });
      if (compares.length) {
        trayParts.empty.hidden = true;
        trayParts.empty.textContent = "";
      } else {
        trayParts.empty.hidden = false;
        trayParts.empty.textContent = "No name is compared yet. Select a name on the desk and press " +
          "C there (a comparison is never added by this tray).";
      }
      trayParts.clear.disabled = compares.length === 0;

      if (open && focusWasInside && !(doc.activeElement && trayNode.contains(doc.activeElement))) {
        var back = prevRemove === null ? null : trayNode.querySelector('[data-dv2-tray-remove="' + prevRemove + '"]');
        if (!back || back.disabled === true) {
          var all = trayNode.querySelectorAll("button");
          back = null;
          for (var i = 0; i < all.length; i++) {
            if (all[i].disabled !== true) { back = all[i]; break; }
          }
        }
        if (back && back.disabled !== true && typeof back.focus === "function") back.focus();
      }
    }

    function syncTrayOpenState(isOpenNow) {
      trayOpenBtn.setAttribute("aria-expanded", isOpenNow ? "true" : "false");
    }
    /* the ONE entry point (law 2): a deliberate click on the opener. The tray is never opened by a
       store change, a timer, a key or a render. */
    function openTray() {
      if (!trayNode) trayBuild();
      renderTray();
      var api = overlayApi();
      if (!api || typeof api.open !== "function") {
        announce.textContent = "The overlay fabric is not loaded in this build, so the tray cannot open.";
        return;
      }
      api.open({
        title: TRAY_TITLE,
        body: trayNode,
        modal: true,
        onOpen: function () { syncTrayOpenState(true); renderTray(); },
        onClose: function (reason) {
          lastTrayCloseReason = reason === undefined || reason === null ? null : String(reason);
          syncTrayOpenState(false);
        }
      });
    }

    /* ---- the P2 decisions drawer (design/DESIGN_OVERLAYS_20260921.md conversion row P2; the same
       law as the tray). The in-flow box above stays exactly as it was; this adds the ONE deliberate
       entry point and the store-following re-render. The drawer's body is the in-flow append-only list
       node ITSELF (not a copy): open() moves it into the panel, the close callback takes it straight
       back to its box, so the rows - and anything a row carries - survive every cycle. Nothing here
       opens a surface by itself: the opener's click is the only entry point (law 2). */
    function recordEmptyText(symbol) {
      return symbol === null
        ? "No name is selected, so no decision is recorded."
        : "No decision is recorded yet for " + symbol + ". Recording nothing is a valid outcome too.";
    }
    /* The absence statement travels with the node: while the drawer holds the list there is no sibling
       line inside the panel (the box's own <p> stays behind in the footer), so the list states its own
       emptiness - and in flow the list carries no such row at all. Only this one row is touched, so a
       re-render can never detach a drill the reader is standing on. */
    function syncRecordAbsence(symbol, empty) {
      var wanted = !!(empty && recordsOpen);
      var have = recordList.querySelector("[data-dv2-record-none]");
      if (wanted && !have) {
        var none = el(doc, "li", "dv2-record-empty dv2-record-none", recordEmptyText(symbol));
        none.setAttribute("data-dv2-record-none", "");
        recordList.appendChild(none);
      } else if (!wanted && have) {
        recordList.removeChild(have);
      }
    }
    function recordsEmptyNow() {
      return recordCount() === 0;
    }
    /* how many append-only records the selected name holds (the opener's own declared count) */
    function recordCount() {
      return currentRecords(symbolOf()).length;
    }
    /* the opener states what it opens and how many records the selected name holds; the aria state is
       the fabric's own report, never a guess */
    function syncRecordsOpener() {
      recordsOpenBtn.textContent = RECORDS_TITLE + " \u2014 open drawer (" + String(recordCount()) + ")";
      recordsOpenBtn.setAttribute("aria-expanded", recordsOpen ? "true" : "false");
    }
    /* the ONE entry point (law 2). renderRecordsNow() runs first so the list that is handed over is
       already current for the selected name. */
    function openRecordsDrawer() {
      renderRecordsNow();
      var api = overlayApi();
      if (!api || typeof api.open !== "function") {
        announce.textContent = "The overlay fabric is not loaded in this build, so the decisions drawer cannot open.";
        return;
      }
      api.open({
        title: RECORDS_TITLE,
        body: recordList,
        modal: true,
        onOpen: function () {
          recordsOpen = true;
          syncRecordsOpener();
          syncRecordAbsence(symbolOf(), recordsEmptyNow());
        },
        onClose: function (reason) {
          lastRecordsCloseReason = reason === undefined || reason === null ? null : String(reason);
          recordsOpen = false;
          /* law 3: the record is never lost. The list goes home BEFORE the fabric's fade teardown runs,
             so the decision footer is whole the moment the drawer is closed. */
          if (recordList.parentNode !== recordsBox) recordsBox.insertBefore(recordList, recordEmpty);
          syncRecordAbsence(symbolOf(), recordsEmptyNow());
          syncRecordsOpener();
        }
      });
    }

    /* ---- the only writes this view performs: store events ---- */
    function recordWatch() {
      var symbol = symbolOf();
      if (!symbol) return;
      var out = store.dispatch({ type: "decision.recorded", symbol: symbol, command: "WATCH", surface: "candidate.watch" });
      afterRecord("WATCH", out, symbol);
    }
    function recordSkip() {
      var symbol = symbolOf();
      var reason = textValue("dv2-skip-reason");
      if (!symbol || !reason.length) return;
      var out = store.dispatch({ type: "decision.recorded", symbol: symbol, command: "SKIP", reason: reason, surface: "candidate.skip" });
      afterRecord("SKIP", out, symbol);
    }
    function recordAct() {
      var symbol = symbolOf();
      var planType = actPlanType();
      var trigger = textValue("dv2-act-trigger");
      if (!symbol || planType === null || !trigger.length) return;
      var invalidation = textValue("dv2-act-invalidation");
      var reason = textValue("dv2-act-reason");
      store.dispatch({ type: "plan.locked", symbol: symbol, planType: planType, trigger: trigger,
        invalidation: invalidation, surface: "candidate.act" });
      var out = store.dispatch({ type: "decision.recorded", symbol: symbol, command: "ACT", planType: planType,
        trigger: trigger, invalidation: invalidation, reason: reason, surface: "candidate.act" });
      afterRecord("ACT", out, symbol);
    }
    function afterRecord(label, out, symbol) {
      var refused = out && out.intent && /rejected/.test(String(out.intent.kind));
      closeForm();
      if (refused) {
        announce.textContent = "Refused: " + String(out.intent.reason) + " Nothing was recorded.";
      } else {
        announce.textContent = "Recorded " + label + " for " + symbol +
          ". One append-only record; no order is placed and no fill is claimed.";
      }
      render();
    }
    watchForm.addEventListener("submit", function (event) { if (event.preventDefault) event.preventDefault(); recordWatch(); });
    skipForm.addEventListener("submit", function (event) { if (event.preventDefault) event.preventDefault(); recordSkip(); });
    actForm.addEventListener("submit", function (event) { if (event.preventDefault) event.preventDefault(); recordAct(); });

    /* ---- coach ---- */
    function renderCoach() {
      if (coachTermId === null) {
        coach.hidden = true; coachLines.textContent = ""; coachTerm.textContent = "";
        renderCoachEvidence();
        return;
      }
      var term = COACH_TERMS[coachTermId];
      if (!term) { coach.hidden = true; renderCoachEvidence(); return; }
      coachTerm.textContent = term.label;
      coachLines.textContent = "";
      [["Definition", term.definition], ["Unit", term.unit], ["Source", term.source], ["Boundary", term.boundary]]
        .forEach(function (pair) {
          var line = el(doc, "p", "dv2-cand-coach-line");
          line.appendChild(el(doc, "span", "dv2-cand-coach-key", pair[0] + ": "));
          line.appendChild(el(doc, "span", "dv2-cand-coach-value", pair[1]));
          coachLines.appendChild(line);
        });
      coach.hidden = false;
      /* the rail is rebuilt on update: re-resolve the invoking term so focus can return to it */
      var invoker = root.querySelector("[data-dv2-cand-term=\"" + coachTermId + "\"]");
      if (invoker) coachInvoker = invoker;
      renderCoachEvidence();
    }
    /* ---- the coach's raw-evidence control (SPEC 4.3) ----
       The drill of the item the open coach came from, resolved from the invoking term button so the
       coach always names the item the reader actually asked about. No network, no external href: the
       Library route does not exist yet, so this is the item's own in-app <details> drill. */
    function evidenceTarget() {
      if (coachInvoker === null || typeof coachInvoker.closest !== "function") return null;
      var li = coachInvoker.closest("[data-dv2-item]");
      if (!li) return null;
      var raw = li.querySelector("details.dv2-raw");
      if (!raw || !raw.id) return null;
      var itemId = textOf(li.getAttribute("data-dv2-item"));
      return { raw: raw, itemId: itemId === null ? raw.id : itemId };
    }
    function syncEvidenceState(event) {
      var raw = event && event.target ? event.target : null;
      if (!raw || raw.id !== coachEvidenceRawId) return;
      coachEvidenceBtn.setAttribute("aria-expanded", raw.open === true ? "true" : "false");
    }
    function renderCoachEvidence() {
      var target = coachTermId === null ? null : evidenceTarget();
      if (!target) {
        coachEvidenceRawId = null;
        coachEvidence.hidden = true;
        coachEvidenceBtn.removeAttribute("aria-controls");
        coachEvidenceBtn.removeAttribute("data-dv2-coach-evidence");
        coachEvidenceBtn.setAttribute("aria-expanded", "false");
        return;
      }
      coachEvidenceRawId = target.raw.id;
      coachEvidence.hidden = false;
      coachEvidenceBtn.setAttribute("aria-controls", target.raw.id);
      coachEvidenceBtn.setAttribute("data-dv2-coach-evidence", String(target.itemId));
      coachEvidenceBtn.setAttribute("aria-expanded", target.raw.open === true ? "true" : "false");
      if (target.raw.__dv2EvidenceBound !== true) {
        target.raw.__dv2EvidenceBound = true;
        target.raw.addEventListener("toggle", syncEvidenceState);
      }
    }
    function openEvidence() {
      if (coachEvidenceRawId === null) return;
      var raw = doc.getElementById(coachEvidenceRawId);
      if (!raw) return;
      raw.open = true;
      coachEvidenceBtn.setAttribute("aria-expanded", "true");
      /* focus moves INTO the drill the reader asked for (its own summary) */
      var landing = raw.querySelector("summary") || raw;
      if (landing && typeof landing.focus === "function") landing.focus();
    }
    function openCoach(termId, invoker) {
      if (COACH_TERMS[termId] === undefined) return;
      coachTermId = termId;
      coachInvoker = invoker || null;
      store.dispatch({ type: "coach.opened", termId: termId, surface: "candidate.term" });
      renderCoach();
      /* keyboard parity: the coach is a disclosure panel, so focus enters it (its Close button) and
         Escape returns focus to the term that opened it */
      if (coachClose && typeof coachClose.focus === "function") coachClose.focus();
    }
    function closeCoach() {
      if (coachTermId === null) return;
      var dismissed = coachTermId;
      coachTermId = null;
      coach.hidden = true;
      coachLines.textContent = "";
      coachTerm.textContent = "";
      renderCoachEvidence();
      store.dispatch({ type: "coach.dismissed", termId: dismissed });
      if (coachInvoker && typeof coachInvoker.focus === "function" && doc.contains(coachInvoker)) coachInvoker.focus();
      coachInvoker = null;
    }
    coachClose.addEventListener("click", function () { closeCoach(); });

    /* ---- keyboard: Escape closes the coach / the open form, W/A/S opens a command form.
       The handler is exported as handleKey so the boot wiring can bind it at the app root: the
       W/A/S commands are desk-level bindings (they work with focus anywhere in the desk), while
       every typed character inside an input/select/textarea is left alone (SPEC 4.2). ---- */
    function handleKey(event) {
      if (!event || event.__dv2CandidateHandled === true) return;
      /* SELECTION_FABRIC gate (SPEC 4.2: shortcuts are ignored in dialogs): while a Desk v2 overlay -
         the P1 tray or any later conversion - is open, this view's bindings (W/A/S and the Escape
         paths) do NOT act behind it. The fabric swallows Escape and Tab itself; the desk-level
         binding is bound at the document, so it is the one that needs this gate. */
      if (trayIsOpen()) return;
      var key = event.key;
      /* Escape is a dismissal key, not a shortcut letter: it closes the coach or the open form from
         any target (including a form field), so the pre-confirm close is always reachable. */
      if (key === "Escape") {
        if (coachTermId !== null) {
          event.__dv2CandidateHandled = true;
          if (event.preventDefault) event.preventDefault();
          closeCoach();
          return;
        }
        if (openFormId !== null) {
          event.__dv2CandidateHandled = true;
          if (event.preventDefault) event.preventDefault();
          closeForm();
        }
        return;
      }
      if (isTypingTarget(event.target)) return;
      var upper = key === undefined || key === null ? "" : String(key).toUpperCase();
      if (upper === "W" || upper === "A" || upper === "S") {
        var state = store.getState();
        var pres = state && state.presentation ? state.presentation : null;
        if (!pres || pres.workspace !== "desk") return;
        event.__dv2CandidateHandled = true;
        /* the key opens the form; it is never also typed into the field the form focuses */
        if (event.preventDefault) event.preventDefault();
        openForm(upper === "W" ? "WATCH" : (upper === "A" ? "ACT" : "SKIP"));
      }
    }
    root.addEventListener("keydown", handleKey);
    coach.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { if (event.preventDefault) event.preventDefault(); closeCoach(); }
    });

    /* ---- render ---- */
    function railItemNode(item) {
      var li = el(doc, "li", "dv2-rail-item");
      li.setAttribute("data-dv2-item", item.id);
      li.setAttribute("data-dv2-field", item.field);
      li.setAttribute("data-dv2-value", item.value);
      li.setAttribute("data-dv2-source", item.source);
      li.setAttribute("data-dv2-date", item.date === null ? "" : item.date);
      li.setAttribute("data-dv2-section", item.section);
      /* review P3: the item is a definition list - the label (the coach-linked term) is the dt and
         each value/description is a dd, so a screen reader ties every value to its own term. The
         wrappers are presentation-neutral: the default dl/dd margins are zeroed in candidate.css. */
      var pairs = el(doc, "dl", "dv2-rail-pairs");
      var term = el(doc, "dt", "dv2-rail-term");
      var label = el(doc, "button", "dv2-cand-term dv2-rail-label", item.label);
      label.setAttribute("type", "button");
      label.setAttribute("data-dv2-cand-term", item.term);
      label.addEventListener("click", function () { openCoach(item.term, label); });
      term.appendChild(label);
      pairs.appendChild(term);
      pairs.appendChild(el(doc, "dd", "dv2-rail-value", item.valueLine));
      pairs.appendChild(el(doc, "dd", "dv2-rail-src",
        "source " + item.source + " \u00b7 session " + (item.date === null ? BLANK : item.date)));
      pairs.appendChild(el(doc, "dd", "dv2-rail-note", item.note));
      li.appendChild(pairs);
      var raw = el(doc, "details", "dv2-raw");
      /* the drill's own id is what the coach's raw-evidence control names with aria-controls */
      raw.id = rawIdOf(item.id);
      raw.appendChild(rawSummary(doc, "Raw"));
      var code = el(doc, "code", "dv2-raw-code", item.raw);
      raw.appendChild(code);
      li.appendChild(raw);
      return li;
    }
    function renderRail(symbol) {
      var sections = railSections(payload, symbol, domain, payloadAdapter);
      RAIL_SECTIONS.forEach(function (decl) {
        var node = railNodes[decl.id];
        var items = sections[decl.id] || [];
        /* rebuild only when the declared content changed: a store update that does not change the
           rail (hover, coach open/close, compare) must not steal focus from a term button */
        var signature = String(symbol) + "|" + items.map(function (i) { return i.id + ":" + i.value; }).join(",");
        if (node.signature !== signature) {
          node.signature = signature;
          node.list.textContent = "";
          items.forEach(function (item) { node.list.appendChild(railItemNode(item)); });
        }
        node.count.textContent = items.length === 1 ? "1 declared item"
          : String(items.length) + " declared items";
        if (items.length === 0) {
          node.empty.hidden = false;
          node.empty.textContent = symbol === null
            ? "Nothing to list yet: no name is selected, so no evidence is claimed for this section."
            : "Nothing is listed here for " + symbol + " at this session: the source declares no item for this section, " +
              "and the desk does not invent one.";
        } else {
          node.empty.hidden = true;
          node.empty.textContent = "";
        }
      });
    }
    function metricRowNode(row) {
      var li = el(doc, "li", "dv2-metric");
      li.setAttribute("data-dv2-metric", row.key);
      li.setAttribute("data-dv2-availability", row.availability);
      /* review P3: label/value pairs are a definition list (dt = the declared label, dd = its value
         and its qualifiers), so the association a screen reader announces is the declared one. */
      var pairs = el(doc, "dl", "dv2-metric-pairs");
      pairs.appendChild(el(doc, "dt", "dv2-metric-label", row.label));
      var figures = el(doc, "dd", "dv2-metric-figures");
      figures.appendChild(el(doc, "span", "dv2-metric-value", row.value));
      figures.appendChild(el(doc, "span", "dv2-metric-unit", row.unit));
      pairs.appendChild(figures);
      pairs.appendChild(el(doc, "dd", "dv2-metric-window", "window: " + row.window));
      pairs.appendChild(el(doc, "dd", "dv2-metric-source", "source: " + row.source));
      pairs.appendChild(el(doc, "dd", "dv2-metric-reason", row.reason));
      li.appendChild(pairs);
      var raw = el(doc, "details", "dv2-raw");
      raw.appendChild(rawSummary(doc, "Raw"));
      raw.appendChild(el(doc, "code", "dv2-raw-code", row.raw));
      li.appendChild(raw);
      return li;
    }
    function renderInspector(symbol, blocked) {
      insSymbol.textContent = symbol === null ? "none" : symbol;
      var rows = symbol === null || blocked ? [] : metricRows(payload, symbol, payloadAdapter);
      var signature = String(symbol) + "|" + String(blocked) + "|" +
        rows.map(function (r) { return r.key + ":" + r.value; }).join(",");
      if (metricList.signature !== signature) {
        metricList.signature = signature;
        metricList.textContent = "";
        rows.forEach(function (row) { metricList.appendChild(metricRowNode(row)); });
        if (rows.length === 0) {
          var li = el(doc, "li", "dv2-metric dv2-metric-empty", symbol === null
            ? "No name is selected, so no metric is shown."
            : "No declared metric is available for this name: no value is estimated or filled in.");
          li.setAttribute("data-dv2-metric-empty", symbol === null ? "no-selection" : "blocked");
          metricList.appendChild(li);
        }
      }
      depthNode.textContent = rows.length ? depthNote(rows)
        : "Depth is declared twice on two different bases (base depth and base low distance). Neither is shown without a selected name, and the two are never merged.";
      var state = store.getState();
      var pinned = textOf(pinsOf(state).pinnedSymbol);
      var pinnedHere = symbol !== null && pinned === symbol;
      pinBtn.disabled = symbol === null;
      pinBtn.textContent = pinnedHere ? "Unpin this name" : "Pin this name";
      pinBtn.setAttribute("aria-pressed", pinnedHere ? "true" : "false");
      var compares = state && state.presentation && Array.isArray(state.presentation.compareIds)
        ? state.presentation.compareIds.filter(function (id) { return textOf(id) !== null; }) : [];
      if (compares.length === 0) {
        compareLine.textContent = "comparison: none selected";
      } else {
        compareLine.textContent = "comparison: " + compares.join(", ") +
          " \u00b7 no comparison series is drawn here: two names can only be plotted together once a shared, " +
          "declared scale exists, so none is invented.";
      }
      /* the opener states what the tray currently holds (the pinned name + the compared names) and
         reports its own open state; the tray node is the same one every time (see openTray) */
      var inTray = (pinned === null ? 0 : 1) + compares.length;
      trayOpenBtn.textContent = "Pinned & compared \u2014 open tray (" + String(inTray) + ")";
      trayOpenBtn.setAttribute("aria-expanded", trayIsOpen() ? "true" : "false");
    }
    function renderDecision(symbol, blocked) {
      var state = store.getState();
      var disabled = symbol === null || !!blocked;
      ["WATCH", "ACT", "SKIP"].forEach(function (key) {
        cmdNodes[key].disabled = disabled;
        if (disabled) cmdNodes[key].setAttribute("aria-disabled", "true");
        else cmdNodes[key].removeAttribute("aria-disabled");
      });
      if (disabled && openFormId !== null) closeForm();
      refreshFormGuards();
      if (disabled) {
        skipConfirm.disabled = true;
        actConfirm.disabled = true;
        watchConfirm.disabled = true;
      } else {
        watchConfirm.disabled = false;
      }
      var records = state && state.records && Array.isArray(state.records.decisions) ? state.records.decisions : [];
      var mine = symbol === null ? [] : records.filter(function (r) { return r && r.symbol === symbol; });
      renderRecords(symbol, mine);
    }
    /* ---- the recorded-decisions list: ONE node serves both the in-flow box and the P2 drawer body,
       so this is the single place the list is rendered. The rows are rebuilt only when the record set
       for the selected name actually changed; the absence statement and the opener's own copy are
       refreshed on every pass (an OPEN drawer therefore follows the store live - law 3/7). A rebuild
       that detaches a raw drill the reader had focused hands focus to the equivalent drill, so focus
       can never fall out of an open drawer (law 4). ---- */
    function currentRecords(symbol) {
      var state = store.getState();
      var records = state && state.records && Array.isArray(state.records.decisions) ? state.records.decisions : [];
      return symbol === null ? [] : records.filter(function (r) { return r && r.symbol === symbol; });
    }
    function renderRecordsNow() {
      var symbol = symbolOf();
      renderRecords(symbol, currentRecords(symbol));
    }
    function renderRecords(symbol, mine) {
      var rows = Array.isArray(mine) ? mine : currentRecords(symbol);
      var prev = doc.activeElement;
      var prevUid = null;
      if (recordsOpen === true && prev && typeof prev.closest === "function" && recordList.contains(prev)) {
        var row = prev.closest("[data-dv2-record]");
        if (row) prevUid = row.getAttribute("data-dv2-record");
      }
      var recordSignature = String(symbol) + "|" + rows.map(function (r) { return String(r.uid); }).join(",");
      if (recordList.signature !== recordSignature) {
        recordList.signature = recordSignature;
        recordList.textContent = "";
        appendRecords(rows);
        if (prevUid !== null && !(doc.activeElement && recordList.contains(doc.activeElement))) {
          var again = recordList.querySelector("li[data-dv2-record=\"" + prevUid + "\"] summary");
          if (again && typeof again.focus === "function") again.focus();
        }
      }
      if (rows.length === 0) {
        recordEmpty.hidden = false;
        recordEmpty.textContent = recordEmptyText(symbol);
      } else {
        recordEmpty.hidden = true;
        recordEmpty.textContent = "";
      }
      /* while the drawer holds the list, the absence statement lives INSIDE it (the box's own line
         stays behind in the footer); in flow the list carries no such row */
      syncRecordAbsence(symbol, rows.length === 0);
      syncRecordsOpener();
    }
    function appendRecords(mine) {
      mine.forEach(function (record, index) {
        var li = el(doc, "li", "dv2-record");
        li.setAttribute("data-dv2-record", String(record.uid));
        li.setAttribute("data-dv2-record-command", String(record.command));
        var head = el(doc, "p", "dv2-record-head");
        head.appendChild(el(doc, "span", "dv2-record-index", String(index + 1) + "."));
        head.appendChild(el(doc, "span", "dv2-record-command", String(record.command)));
        head.appendChild(el(doc, "span", "dv2-record-uid", String(record.uid)));
        li.appendChild(head);
        if (record.planType !== null && record.planType !== undefined) {
          li.appendChild(el(doc, "p", "dv2-record-body",
            "hypothetical plan \u00b7 " + String(record.planType) + " \u00b7 no order, no fill \u00b7 sizing " +
            String(record.sizing)));
        }
        if (record.reason !== null && record.reason !== undefined) {
          li.appendChild(el(doc, "p", "dv2-record-body", "reason: " + String(record.reason)));
        }
        var raw = el(doc, "details", "dv2-raw");
        raw.appendChild(rawSummary(doc, "Raw record"));
        raw.appendChild(el(doc, "code", "dv2-raw-code", JSON.stringify({
          uid: record.uid, seq: record.seq, command: record.command, symbol: record.symbol,
          reason: record.reason, planType: record.planType, trigger: record.trigger,
          invalidation: record.invalidation, hypothetical: record.hypothetical,
          claimsOrder: record.claimsOrder, claimsFill: record.claimsFill, fill: record.fill,
          sizing: record.sizing
        })));
        li.appendChild(raw);
        recordList.appendChild(li);
        lastRecordUid = record.uid;
      });
    }
    function chartSigFor(symbol) {
      var vm = chartVM(payload, symbol, payloadAdapter);
      if (!vm) return null;
      var overlayIds = vm.overlays.map(function (o) { return String(o.id); }).join("+");
      var base = vm.baseBounds ? String(vm.baseBounds.hi) + "/" + String(vm.baseBounds.lo) : "none";
      var tags = vm.rmvTags.length;
      if (vm.bars.length === 0) return null;
      return [String(symbol), String(vm.session), String(vm.bars.length), overlayIds, base, String(tags)].join("|");
    }
    function destroyChart() {
      if (chartInstance) { chartInstance.destroy(); chartInstance = null; }
      chartSignature = null;
    }
    function renderChart(symbol, blocked) {
      if (symbol === null || blocked) {
        destroyChart();
        chartHost.hidden = true;
        chartEmpty.hidden = false;
        chartEmpty.textContent = symbol === null
          ? "No name is selected, so no chart is drawn. Pick a name in the group view and this workspace fills in: " +
            "price and activity, the evidence for and against it, and the decision footer. Nothing is estimated before that."
          : "No chart is drawn for this name: the source declares no record for it, so there are no bars to draw and none are invented.";
        chartNote.textContent = "Bars come from the session's own observed price rows. No moving average and no anchored " +
          "average is drawn unless a source declares one; tightness markers are display only, never a trigger.";
        return;
      }
      var vm = chartVM(payload, symbol, payloadAdapter);
      var signature = chartSigFor(symbol);
      if (signature === null) {
        destroyChart();
        chartHost.hidden = true;
        chartEmpty.hidden = false;
        chartEmpty.textContent = "The source declares no observed price rows for " + symbol + " at this session, so nothing is plotted.";
        return;
      }
      chartHost.hidden = false;
      chartEmpty.hidden = true;
      chartEmpty.textContent = "";
      if (!chartModule || typeof chartModule.create !== "function") {
        chartNote.textContent = "The chart module is not available in this build, so no chart is drawn. The evidence below is unaffected.";
        return;
      }
      if (!chartInstance) chartInstance = chartModule.create(chartHost, {});
      if (chartSignature !== signature) {
        chartInstance.render(vm);
        chartSignature = signature;
      }
      var declared = vm.overlays.length;
      var markers = vm.rmvTags.filter(function (t) { return RMV_TAG_WORD[String(t.state)] !== undefined; }).length;
      chartNote.textContent = "Bars: " + String(vm.bars.length) + " observed rows for this session, drawn as supplied " +
        "(a repeated session row is kept and marked, never merged). Overlays: " +
        (declared ? "one anchored average line from the events pack, labelled with its anchor date; " : "none are declared; ") +
        "no moving average is declared by any source, so none is drawn. Base bounds: " +
        (vm.baseBounds ? "the stored base high and base low, verbatim. " : "not declared, so no base claim is made. ") +
        (markers ? "Tightness markers render as display-only glyphs (T = tight, U = ultra-tight, as the source declares them) " +
          "with their date and raw value; they are never a trigger." : "No tightness marker is declared for this session.");
    }
    function renderHeader(symbol, blocked) {
      var pending = symbol === null;
      symbolNode.textContent = pending ? "No name selected" : symbol;
      contextNode.textContent = pending ? " \u00b7 choose a name from the group view to open its workspace" :
        (nameContext(payload, symbol, payloadAdapter) ? " \u00b7 " + nameContext(payload, symbol, payloadAdapter) : "");
      sourceNode.textContent = sourceLine(payload, symbol, payloadAdapter, domain);
      sourceRawCode.textContent = sourceRaw(payload, symbol, payloadAdapter, domain);
      if (blocked) {
        blockedNode.hidden = false;
        blockedNode.textContent = blocked;
      } else {
        blockedNode.hidden = true;
        blockedNode.textContent = "";
      }
    }
    function render() {
      var state = store.getState();
      var symbol = state && state.presentation ? state.presentation.selectedSymbol : null;
      var blocked = blockedReason(payload, symbol, domain);
      var mode = symbol === null ? "pending" : (blocked ? "blocked" : "open");
      root.setAttribute("data-dv2-state", mode);
      root.setAttribute("data-dv2-symbol", symbol === null ? "" : String(symbol));
      renderHeader(symbol, blocked);
      renderChart(symbol, blocked);
      renderRail(symbol);
      renderInspector(symbol, blocked);
      renderDecision(symbol, blocked);
      renderCoach();
      /* the tray re-reads the store on every change, so an OPEN tray follows live updates (the pin,
         the comparison set) without a reopen (design/DESIGN_OVERLAYS law 3/7) */
      renderTray();
      return { mode: mode, symbol: symbol, blocked: blocked };
    }

    render();

    var lastIntent = null;
    return {
      root: root,
      update: function (state, intent) {
        lastIntent = intent === undefined ? null : intent;
        render();
      },
      render: render,
      state: function () { return { mode: root.getAttribute("data-dv2-state"), symbol: root.getAttribute("data-dv2-symbol") }; },
      lastIntent: function () { return lastIntent; },
      coachTerm: function () { return coachTermId; },
      openForm: function () { return openFormId; },
      handleKey: handleKey,
      chart: function () { return chartInstance; },
      lastRecordUid: function () { return lastRecordUid; },
      /* the tray's declared observation surface (same shape as coachTerm/openForm): what the fabric
         reported on the last close, whether the tray is open, and the same entry point the opener
         uses - never a second way in for the reader. */
      trayCloseReason: function () { return lastTrayCloseReason; },
      trayOpen: function () { return trayIsOpen(); },
      openTray: openTray,
      /* the P2 drawer's declared observation surface (same shape as the tray's) */
      recordsCloseReason: function () { return lastRecordsCloseReason; },
      recordsDrawerOpen: function () { return recordsOpen === true; },
      openRecordsDrawer: openRecordsDrawer,
      destroy: function () {
        /* if this view goes away while its tray or its drawer is open, the layer is closed first: the
           fabric must never keep a detached view's node (law 2: one surface, owned by its caller) */
        if (trayIsOpen()) {
          var api = overlayApi();
          if (api && typeof api.close === "function") api.close("candidate.destroy");
        }
        closeForm();
        destroyChart();
        if (root.parentNode) root.parentNode.removeChild(root);
      }
    };
  }

  /* ------------------------------------------------------------------ boot wiring
     The candidate workspace mounts its OWN container inside the desk workspace panel (the shell
     keeps its hero mount point #dv2-hero for the heat hero slice) and subscribes to the one
     presentation store. Nothing here computes a metric; it is host discovery only. */
  function install(options) {
    var opt = options || {};
    var scope = opt.window || (typeof window !== "undefined" ? window : null);
    var doc = opt.document || (scope && scope.document ? scope.document : null);
    var ns = opt.namespace || (scope && scope.DeskV2 ? scope.DeskV2 : null);
    var app = opt.app || (ns && ns.app ? ns.app : null);
    if (!doc || !ns || !app || !app.store) {
      return { mounted: false, reason: "the presentation store or the document is missing; the candidate workspace is not mounted" };
    }
    var hostRoot = doc.querySelector("[data-desk-v2-app]") || doc.body;
    var panel = doc.querySelector("#dv2-panel-desk") || hostRoot;
    var host = doc.createElement("div");
    host.className = "dv2-cand-host";
    host.id = "dv2-cand-host";
    panel.appendChild(host);
    var handle = mount(host, {
      store: app.store, payload: app.payload, domain: ns.DomainAdapter,
      payloadAdapter: ns.PayloadAdapter, chart: scope.DeskV2Chart || Chart
    });
    app.store.subscribe(function (out) { handle.update(out.state, out.intent); });
    /* desk-level keyboard bindings: the W/A/S commands work with focus anywhere on the page
       (never while typing, and only in the desk workspace), and Escape closes the in-view coach
       from wherever focus sits. The handle marks the events it consumed, so the view's own
       listener and this one never act twice on the same key. */
    var keyTarget = doc && typeof doc.addEventListener === "function" ? doc : hostRoot;
    if (keyTarget && typeof keyTarget.addEventListener === "function") {
      keyTarget.addEventListener("keydown", function (event) { handle.handleKey(event); });
    }
    handle.render();
    if (ns.views) ns.views.candidate.handle = handle;
    return { mounted: true, handle: handle, host: host };
  }

  return {
    mount: mount,
    install: install,
    VERSION: VERSION,
    ATTRIBUTION_ID: ATTRIBUTION_ID,
    COACH_TERMS: COACH_TERMS,
    FIELD_RULES: FIELD_RULES,
    INSPECTOR_KEYS: INSPECTOR_KEYS,
    INSPECTOR_STORE_KEYS: INSPECTOR_STORE_KEYS,
    RMV_TAG: RMV_TAG,
    blockedReason: blockedReason,
    chartVM: chartVM,
    railSections: railSections,
    metricRows: metricRows,
    depthNote: depthNote,
    nameContext: nameContext,
    sourceLine: sourceLine,
    sourceRaw: sourceRaw
  };
});
