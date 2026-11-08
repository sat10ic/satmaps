/* S-60 — SatMaps shared "Data needed" component.
 * Source: design/DATA_NEEDED_GRAPHIC_2026-10-04.md (owner-approved 2026-10-04; node S-60,
 * runbook design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md).
 *
 * ONE reusable component for honest missing-data states, driven by the ACTUAL
 * present / missing / not-applicable flags of the panel that calls it — never by
 * hard-coded text. It never implies a result:
 *   - requirement bar: one segment per required input (present = ink fill,
 *     missing = hatch, not applicable = muted outline) + a count on the right;
 *   - one line per input: name, why it matters (or why it is missing) and its
 *     unlock chip ("needs: ...") for missing inputs;
 *   - ghost chart (riskbar | candles | timeline | table) with NO axis values,
 *     stamped "PLACEHOLDER · NO VALUES";
 *   - footer stamp "NOT EVALUATED" by default; the Screener variant uses
 *     "Scan not run";
 *   - unknown is NEVER zero, never "no base", never a blank/dash.
 *
 * It is DISTINCT from a gate that failed WITH measurements available: that state
 * shows the measured value against its requirement (the close-location bar) and
 * must NOT render this graphic. Use resolveState() to decide.
 *
 * The count rule (denominator): not-applicable inputs are excluded from the
 * denominator ("1 of 3 present" when one of four inputs does not apply). When no
 * applicable input is present the count reads "none of N present" — the digit 0 is
 * never printed for a missing-data state. An empty requirement list renders the
 * header + "No requirement list is available for this panel." and no bar; it never
 * prints "0 of 0". A spec whose inputs are all present (nothing missing) returns
 * null: the component must not impersonate a missing-data state.
 *
 * CSS family: sm-needed* in ui/css/newsprint_needed.css. No dependencies. The file
 * is optional by construction (same contract as every other ui/js module): a
 * missing file leaves consumers with their prior prose, never a broken page.
 */
"use strict";
(function () {
  var SVG_NS = "http://www.w3.org/2000/svg";
  var VALID_STATES = ["present", "missing", "na"];

  function dn(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  /* appendChild-based (works on every host DOM, including the minimal stubs the
     source tests run in — .append() is not assumed). */
  function add(parent) {
    for (var i = 1; i < arguments.length; i++) {
      if (arguments[i] != null) parent.appendChild(arguments[i]);
    }
    return parent;
  }

  function svgEl(tag, attrs, text) {
    var node = document.createElementNS ? document.createElementNS(SVG_NS, tag)
                                        : document.createElement(tag);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k)) node.setAttribute(k, String(attrs[k]));
      }
    }
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  /* ---- pure flag arithmetic (the ONE denominator rule) ---------------------- */

  function stateOf(input) {
    var s = input && input.state;
    return VALID_STATES.indexOf(s) >= 0 ? s : "invalid";
  }

  function countText(present, applicable, total) {
    if (total === 0) return "";
    if (applicable === 0) return "not applicable in this panel";
    if (present === 0) return "none of " + applicable + " present";
    return present + " of " + applicable + " present";
  }

  function summarize(inputs) {
    var list = Array.isArray(inputs) ? inputs : [];
    var present = 0, missing = 0, na = 0, invalid = 0;
    for (var i = 0; i < list.length; i++) {
      var s = stateOf(list[i]);
      if (s === "present") present++;
      else if (s === "na") na++;
      else if (s === "missing") missing++;
      else { missing++; invalid++; } // an unrecognised state is conservatively MISSING, never present
    }
    var applicable = present + missing; // not-applicable inputs never enter the denominator
    return {
      total: list.length, present: present, missing: missing, na: na, invalid: invalid,
      applicable: applicable,
      countText: countText(present, applicable, list.length),
    };
  }

  /* Denominator/count reconciliation for callers and fixtures: the flag partition
     must sum to the total and the rendered count text must state the same numbers
     the segments carry. Returns {ok, errors, ...counts}. */
  function reconcile(spec) {
    var o = spec || {};
    var inputs = Array.isArray(o.inputs) ? o.inputs : [];
    var s = summarize(inputs);
    var errors = [];
    if (s.invalid > 0) errors.push("input state must be present|missing|na");
    if (s.present + s.missing + s.na !== s.total) errors.push("input partition does not sum to the total");
    if (countText(s.present, s.applicable, s.total) !== s.countText) errors.push("count text does not reconcile with the flags");
    return {
      ok: errors.length === 0, total: s.total, present: s.present, missing: s.missing,
      na: s.na, applicable: s.applicable, countText: s.countText, errors: errors,
    };
  }

  /* Missing evidence vs a gate that failed with measurements available.
     required: the same input list the panel computed; gateFailed: the gate's own
     flag. Returns 'data-needed' (this graphic), 'gate-failed-with-measurements'
     (measured value vs requirement — NOT this graphic), 'not-applicable', 'ready'. */
  function resolveState(flags) {
    var f = flags || {};
    var required = Array.isArray(f.required) ? f.required : [];
    var s = summarize(required);
    if (s.missing > 0) return "data-needed";
    if (s.total > 0 && s.present === 0 && s.na === s.total) return "not-applicable";
    if (f.gateFailed === true) return "gate-failed-with-measurements";
    return "ready";
  }

  /* ---- ghost chart: the shape of what will appear — never any values -------- */

  function ghostSvg(kind) {
    var w = 520;
    var svg = svgEl("svg", {
      viewBox: "0 0 " + w + " 78", class: "sm-needed-ghost", role: "img",
      "aria-label": "Placeholder outline of the chart that will appear. No values.",
    });
    if (svg.style) svg.style.maxWidth = w + "px";
    if (kind === "riskbar") {
      add(svg, svgEl("rect", { x: 40, y: 22, width: 120, height: 26, class: "gf" }),
              svgEl("rect", { x: 160, y: 22, width: 320, height: 26, class: "gs" }));
      [[40, "STOP"], [160, "ENTRY"], [480, "TARGET"]].forEach(function (m) {
        add(svg, svgEl("line", { x1: m[0], y1: 12, x2: m[0], y2: 58, class: "gs" }),
                 svgEl("text", { x: m[0], y: 74, "text-anchor": "middle" }, m[1]));
      });
    } else if (kind === "candles") {
      for (var i = 0; i < 14; i++) {
        var x = 24 + i * 34, h = 14 + ((i * 7) % 5) * 6, y = 38 - h / 2 + ((i * 3) % 4) * 3;
        add(svg, svgEl("line", { x1: x, y1: y - 8, x2: x, y2: y + h + 8, class: "gs" }),
                 svgEl("rect", { x: x - 7, y: y, width: 14, height: h, class: i % 3 ? "gf" : "gs" }));
      }
    } else if (kind === "timeline") {
      add(svg, svgEl("line", { x1: 8, y1: 40, x2: 512, y2: 40, class: "gs" }));
      [[110, "EVENT"], [170, "RESPONSE"], [400, "FOLLOW-THROUGH"]].forEach(function (m, idx) {
        add(svg, svgEl("line", { x1: m[0], y1: 14, x2: m[0], y2: 60, class: "gs" }),
                 svgEl("text", { x: m[0], y: 74, "text-anchor": "middle" }, m[1]));
        if (idx) add(svg, svgEl("rect", { x: m[0] - 8, y: 26, width: 16, height: 28, class: "gf" }));
      });
    } else { /* table skeleton */
      add(svg, svgEl("rect", { x: 6, y: 6, width: 508, height: 14, class: "gf" }));
      for (var r = 0; r < 3; r++) {
        add(svg, svgEl("rect", { x: 6, y: 26 + r * 17, width: 508, height: 11, class: "gs" }));
        [130, 260, 390].forEach(function (cx) {
          add(svg, svgEl("line", { x1: cx, y1: 26 + r * 17, x2: cx, y2: 37 + r * 17, class: "gs" }));
        });
      }
    }
    return svg;
  }

  /* ---- the component -------------------------------------------------------- */

  function chipFor(input) {
    var s = renderState(input);
    if (s === "present") return { text: "present", cls: "sm-needed-unlock" };
    if (s === "na") return { text: "not applicable", cls: "sm-needed-unlock is-na" };
    var unlock = (input && input.unlock != null && String(input.unlock).length)
      ? String(input.unlock) : "a named source";
    return { text: "needs: " + unlock, cls: "sm-needed-unlock" };
  }

  /* Visual state for one input: an unrecognised state renders conservatively as
     MISSING (never as present); reconcile() still flags it to the caller. */
  function renderState(input) {
    var s = stateOf(input);
    return s === "invalid" ? "missing" : s;
  }

  function dataNeeded(spec) {
    var o = spec || {};
    var inputs = Array.isArray(o.inputs) ? o.inputs : [];
    var s = summarize(inputs);

    // Nothing missing in a non-empty requirement list: this is not a data-needed
    // state (the gate-failed-with-measurements path or a ready state). Never
    // impersonate missing data.
    if (s.total > 0 && s.missing === 0) return null;

    var root = dn("section", "sm-needed" + (o.compact ? " sm-needed--compact" : ""));
    root.setAttribute("role", "group");
    root.setAttribute("aria-label", "Data needed: " + String(o.title || "panel"));

    var head = dn("div", "sm-needed-h");
    add(head, dn("span", "sm-needed-ico"), dn("span", "sm-needed-tag", "Data needed"),
            dn("span", "sm-needed-name", String(o.title || "panel")));
    add(root, head);

    if (s.total > 0) {
      var req = dn("div", "sm-needed-req");
      var bar = dn("div", "sm-needed-bar");
      bar.setAttribute("aria-hidden", "true"); // the list below carries the same states as text
      for (var i = 0; i < inputs.length; i++) {
        var seg = dn("i", "sm-needed-seg is-" + renderState(inputs[i]));
        seg.setAttribute("title", String((inputs[i] && inputs[i].name) || "input") + " · " + renderState(inputs[i]));
        add(bar, seg);
      }
      add(req, bar);
      if (s.countText) add(req, dn("span", "sm-needed-count", s.countText));
      add(root, req);

      var ul = dn("ul", "sm-needed-list");
      for (var j = 0; j < inputs.length; j++) {
        var inp = inputs[j] || {};
        var st = renderState(inp);
        var li = dn("li", "is-" + st);
        var chip = chipFor(inp);
        add(li, dn("span", "in", String(inp.name || "input")),
                dn("span", "why", String(inp.why || "")),
                dn("span", chip.cls, chip.text));
        add(ul, li);
      }
      add(root, ul);
    } else {
      add(root, dn("div", "sm-needed-note", "No requirement list is available for this panel."));
    }

    if (o.note) add(root, dn("div", "sm-needed-note", String(o.note)));

    if (o.ghost) {
      var gw = dn("div", "sm-needed-ghostwrap");
      add(gw, ghostSvg(o.ghost), dn("span", "sm-needed-stamp", "PLACEHOLDER · NO VALUES"));
      add(root, gw);
    }

    var foot = dn("div", "sm-needed-foot");
    add(foot, dn("span", "sm-stamp sm-stamp--dashed", String(o.footer || "NOT EVALUATED")));
    add(root, foot);
    return root;
  }

  /* ---- spec builders: driven by the panel's OWN flags ----------------------- */

  /* Quant screener preset (ui/js/screener.js PRESETS[]): the disabled state's
     missing-data graphic. Returns null when the preset carries an admitted dated
     result — a scan that ran is a result, not a missing-data state. */
  function screenerSpec(preset) {
    var p = preset || {};
    var admitted = p.status === "admitted" && !!p.dataThrough;
    if (admitted) return null;
    var sourcePresent = typeof p.source === "string" && p.source.length > 0
      && typeof p.sourceChecked === "string" && p.sourceChecked.length > 0;
    return {
      title: String(p.name || "Quant") + " scan",
      inputs: [
        { name: "Source rule", state: sourcePresent ? "present" : "missing",
          why: sourcePresent ? "Reference and check date recorded" : "The rule text is not readable",
          unlock: "a readable source rule" },
        { name: "Dated futures universe", state: "missing",
          why: "Decides which names are eligible", unlock: "admitted dated universe" },
        { name: "15-minute candles", state: "missing",
          why: "The rule reads the first two candles", unlock: "admitted intraday candles" },
        { name: "Session observation", state: "missing",
          why: "The scan must be anchored to one session", unlock: "a dated provider session" },
      ],
      ghost: "table",
      footer: "Scan not run",
      note: "Not run is not a zero-match result.",
    };
  }

  /* Plan-unavailable graphic. state carries the flags the plan panel already
     computes: {pricesPresent, planPresent, levelsPresent, sizingPresent}. */
  function planSpec(state) {
    var f = state || {};
    return {
      title: "Plan unavailable",
      inputs: [
        { name: "Saved daily prices", state: f.pricesPresent ? "present" : "missing",
          why: "They anchor every measured level", unlock: "a dated price series" },
        { name: "Admitted engine plan", state: f.planPresent ? "present" : "missing",
          why: "Without it no level is trusted", unlock: "admitted engine plan" },
        { name: "Entry · stop · target", state: f.levelsPresent ? "present" : "missing",
          why: "These set reward-to-risk", unlock: "admitted engine plan" },
        { name: "Sizing inputs", state: f.sizingPresent ? "present" : "missing",
          why: "These set share count", unlock: "owner risk setting" },
      ],
      ghost: "riskbar",
      footer: "NOT EVALUATED",
    };
  }

  /* Source-stale freshness graphic. src carries the dates the panel holds:
     {dataDate, sessionDate}. A matching pair means nothing is stale. */
  function staleSourceSpec(src) {
    var s = src || {};
    var dated = typeof s.dataDate === "string" && s.dataDate.length > 0;
    var session = typeof s.sessionDate === "string" && s.sessionDate.length > 0;
    var match = dated && session && s.dataDate === s.sessionDate;
    return {
      title: "Source stale",
      inputs: [
        { name: "Dated observation", state: dated ? "present" : "missing",
          why: "Only dated data can be read", unlock: "a dated source record" },
        { name: "Session under review", state: session ? "present" : "missing",
          why: "Freshness is measured against it", unlock: "the session being reviewed" },
        { name: "Freshness match", state: match ? "present" : "missing",
          why: "Data is behind the session under review", unlock: "an observation dated to this session" },
      ],
      ghost: "candles",
      footer: "NOT EVALUATED",
      note: "Stale data is not current data.",
    };
  }

  window.SATMapsNeeded = Object.freeze({
    dataNeeded: dataNeeded,
    ghostSvg: ghostSvg,
    summarize: summarize,
    reconcile: reconcile,
    resolveState: resolveState,
    screenerSpec: screenerSpec,
    planSpec: planSpec,
    staleSourceSpec: staleSourceSpec,
    version: "s60-1.0",
  });
})();
