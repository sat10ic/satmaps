/* S-68 — Screener draft: an editable controlled-catalogue rule tree with an explicit
 * Accept that loads the tree into the DETERMINISTIC evaluator.
 *
 * Source: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §2.2 (Screener row);
 * guide §8 / screen 25b; runbook §S-68.
 *
 * Contract:
 *   - The rule tree is a list of chips: field · operator · value. Every chip is
 *     validated against the CONTROLLED CATALOGUE below (a fixed, product-owned set
 *     of real payload fields with units and recorded ranges) by this module's own
 *     deterministic validator — a green check or a red cross with a plain reason.
 *   - The tree is EDITABLE: change a field, operator or value in place, remove a
 *     chip, or add conditions by hand. The hand path works with the assistant OFF.
 *   - `Accept` is disabled until EVERY chip passes the validator. Accept compiles
 *     the tree and runs window.SATMAPS_SCREENER_EVAL.evaluate(tree, rows) — the
 *     S-38 deterministic evaluator, reused, never forked. There is NO code path in
 *     this module that lets model output touch the rows: the model (optional) only
 *     ever proposes chips, chips are data validated against the catalogue, and the
 *     one evaluator call site is accept(). The model NEVER runs the scan.
 *   - A draft proposed by the assistant is visually non-actionable until accepted:
 *     its chips render hatched with the `Unreviewed` stamp, and nothing is
 *     evaluated before Accept. In the product OFF path no draft is proposed at all
 *     and the status line says so; the manual builder and the evaluator still work.
 *   - Missing data: when there is nothing to evaluate, the shared S-60 "Data
 *     needed" graphic (window.SATMapsNeeded) renders from this panel's OWN flags —
 *     never a zero-match claim, never a fabricated count.
 *
 * The service call goes through window.SATMapsAssistant.requestDoc — the SAME
 * explain service instance every other disclosure surface uses (no forks).
 *
 * No network, no timers, no dynamic code, no innerHTML; every text tier >= 9.5px.
 * Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01
 */
"use strict";
(function () {
  var VERSION = "s68-1.0";

  /* ── the controlled catalogue (real payload row fields; units + recorded ranges) ── */
  var FIELDS = [
    { key: "rs63Pctile", label: "RS percentile (63-session)", unit: "percentile 0 to 100", min: 0, max: 100 },
    { key: "rvol20", label: "Relative volume (20-session)", unit: "ratio", min: 0, max: 100 },
    { key: "atrp20", label: "ATR20", unit: "percent of close", min: 0, max: 50 },
    { key: "adr20", label: "ADR20", unit: "percent of close", min: 0, max: 50 },
    { key: "c", label: "Day change", unit: "percent", min: -60, max: 60 },
    { key: "c63", label: "63-session change", unit: "percent", min: -100, max: 500 },
    { key: "adtvCr", label: "Traded value", unit: "crore rupees", min: 0, max: 100000 },
    { key: "distHi", label: "Distance below the 52-week high", unit: "percent", min: 0, max: 100 },
  ];
  var OPERATORS = [
    { key: "<=", label: "\u2264", arity: 1 },
    { key: ">=", label: "\u2265", arity: 1 },
    { key: "<", label: "<", arity: 1 },
    { key: ">", label: ">", arity: 1 },
    { key: "between", label: "between", arity: 2 },
  ];

  function fieldDef(key) {
    for (var i = 0; i < FIELDS.length; i++) if (FIELDS[i].key === key) return FIELDS[i];
    return null;
  }
  function opDef(key) {
    for (var i = 0; i < OPERATORS.length; i++) if (OPERATORS[i].key === key) return OPERATORS[i];
    return null;
  }
  function num(v) {
    if (typeof v === "number") return isFinite(v) ? v : null;
    var t = String(v === null || v === undefined ? "" : v).trim();
    if (!t) return null;
    var n = Number(t);
    return isFinite(n) ? n : null;
  }

  /* ── deterministic chip validator (the controlled-catalogue gate) ─────────── */
  function validateChip(chip) {
    var c = chip || {};
    var f = fieldDef(c.field);
    if (!f) return { ok: false, why: "Unknown field: not in the controlled catalogue" };
    var o = opDef(c.op);
    if (!o) return { ok: false, why: "Operator is not in the controlled catalogue" };
    var v1 = num(c.v1);
    if (v1 === null) return { ok: false, why: "Value must be a number" };
    if (v1 < f.min || v1 > f.max) {
      return { ok: false, why: "Value is outside the recorded range " + f.min + " to " + f.max + " " + f.unit };
    }
    if (o.arity === 2) {
      var v2 = num(c.v2);
      if (v2 === null) return { ok: false, why: "Both range values must be numbers" };
      if (v2 < f.min || v2 > f.max) {
        return { ok: false, why: "The range end is outside the recorded range " + f.min + " to " + f.max + " " + f.unit };
      }
      if (v1 > v2) return { ok: false, why: "Range start must not be above range end" };
    }
    return { ok: true, why: (c.origin === "edited" ? "Edited by you \u00B7 " : "") +
      "In catalogue \u00B7 numeric \u00B7 unit " + f.unit };
  }

  function validateTree(tree) {
    var list = Array.isArray(tree) ? tree : [];
    var problems = [];
    if (!list.length) problems.push({ index: -1, why: "No condition is in the tree" });
    for (var i = 0; i < list.length; i++) {
      var v = validateChip(list[i]);
      if (!v.ok) problems.push({ index: i, why: v.why });
    }
    return { ok: problems.length === 0, problems: problems };
  }

  /* ── compile: validated chips -> the S-38 evaluator tree (data only) ──────── */
  function compile(tree) {
    var list = Array.isArray(tree) ? tree : [];
    if (!validateTree(list).ok) return null;
    var children = [];
    for (var i = 0; i < list.length; i++) {
      var c = list[i];
      var v1 = num(c.v1);
      if (c.op === "between") {
        children.push({ op: ">=", lhs: c.field, rhs: v1 });
        children.push({ op: "<=", lhs: c.field, rhs: num(c.v2) });
      } else {
        children.push({ op: c.op, lhs: c.field, rhs: v1 });
      }
    }
    return { op: "ALL", children: children };
  }

  /* ── rows + the ONE evaluator call site ───────────────────────────────────── */
  function rowsNow() {
    try {
      if (typeof window.allActiveRows === "function") {
        var rows = window.allActiveRows();
        if (Array.isArray(rows) && rows.length) return rows;
      }
    } catch (_) { /* no universe in this host */ }
    return [];
  }

  function runEvaluator() {
    var E = window.SATMAPS_SCREENER_EVAL;
    if (!E || typeof E.evaluate !== "function") return { ok: false, why: "The rule evaluator is not present in this build." };
    var compiled = compile(state.tree);
    if (!compiled) return { ok: false, why: "The tree did not pass the catalogue validator, so nothing was evaluated." };
    var rows = rowsNow();
    if (!rows.length) return { ok: false, why: "No rows are present to evaluate.", rows: [] };
    var res = E.evaluate(compiled, rows);
    return { ok: true, counts: res.counts, outcomes: res.outcomes, rows: rows, version: res.version, compiled: compiled };
  }

  /* ── tiny DOM helpers (appendChild-based; text is ONLY ever text) ─────────── */
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function on(node, type, fn) { if (node && node.addEventListener) node.addEventListener(type, fn); }
  function attr(node, k, v) { if (node) node.setAttribute(k, String(v)); }
  function clear(node) { if (node) node.textContent = ""; }
  function assistant() {
    return (typeof window !== "undefined" && window.SATMapsAssistant && typeof window.SATMapsAssistant.requestDoc === "function")
      ? window.SATMapsAssistant : null;
  }
  function reasonWords(reason) {
    var A = assistant();
    if (A && typeof A.reasonWords === "function") { try { return A.reasonWords(reason); } catch (_) { /* fall through */ } }
    return "the call was refused";
  }

  /* The shared shortlist + stock-detail handoffs (same contract as screener.js). */
  function watchApi() {
    var W = window.SATMAPS_WATCH;
    if (W && typeof W.has === "function" && typeof W.add === "function" && typeof W.remove === "function") return W;
    return null;
  }
  function openStock(symbol) {
    try { if (typeof window.openDrawer === "function") window.openDrawer(String(symbol)); } catch (_) { /* no drawer in this host */ }
  }

  /* ── module state (one mount; the screener screen is a single page) ───────── */
  var state = null;
  function freshState(host, opts) {
    return {
      host: host, opts: opts || {},
      page: null,               /* THIS panel's own node inside the shared host */
      tree: [],                 /* chips: {field, op, v1, v2, origin} */
      draftStatus: "idle",      /* idle | ready | unavailable | withheld | generating */
      draftDoc: null,
      accepted: false,
      results: null,            /* {ok, counts, rows, version, why} */
      proposed: false,          /* an unaccepted assistant-proposed tree is on screen */
      modelCalls: 0,
    };
  }

  function chipFromDraft(t) {
    return { field: String(t.field || ""), op: String(t.op || ""),
             v1: t.value === undefined || t.value === null ? "" : String(t.value),
             v2: t.value2 === undefined || t.value2 === null ? "" : String(t.value2),
             origin: "assistant" };
  }

  /* ── render ───────────────────────────────────────────────────────────────── */
  /* V1-C (2026-10-07, BananaPatterns audit order item 4 "evidence is recoverable,
     not removed"): this panel used to clear the WHOLE host on every repaint, and
     it shares #screenerwrap with the S-38 preset card that explore.js mounts first.
     Measured on the built artifact: #screenerwrap contained ONLY .sd-draft — source,
     universe, timeframe, required fields, data-through, admission and the source
     rule were all destroyed before the reader could see them. Remove only this
     panel's own node; every other surface in the host is left alone. */
  function dropPrev(node) {
    if (!node || !node.parentNode) return;
    var parent = node.parentNode;
    if (typeof node.remove === "function") { node.remove(); return; }
    if (typeof parent.removeChild === "function") { parent.removeChild(node); return; }
    if (Array.isArray(parent.children)) {           /* stub-DOM fallback */
      var at = parent.children.indexOf(node);
      if (at >= 0) parent.children.splice(at, 1);
    }
  }

  function render() {
    if (!state || !state.host) return;
    var host = state.host;
    dropPrev(state.page);
    var page = el("section", "sd-draft");
    page.id = "sd-draft";

    /* 1 · Draft a rule (the optional assistant entry; OFF path stays usable) */
    var head = el("div", "sd-head");
    /* The heading used to repeat the button's own label ("Draft a rule" twice): the
       heading names the job, the button names the one assistant action. */
    head.appendChild(el("h3", "sd-title", "Build a rule"));
    page.appendChild(head);

    /* What happens after a rule passes (the audit's operator workflow: choose rules ->
       see matching names -> open the same stock drawer -> add to the existing
       shortlist -> test only if the name is eligible). It sits above the input so the
       reader knows where the button leads before pressing it. */
    var flow = el("ol", "sd-flow");
    ["Build the rule below. Every condition must pass.",
      "Accept it. The deterministic check runs over the market map you are looking at.",
      "Read the matching names. A match is not a trade instruction.",
      "Open a name to review its story, or add it to the shortlist the other screens use.",
      "Test the idea only in the research queue, and only when its inputs exist.",
    ].forEach(function (step) { flow.appendChild(el("li", null, step)); });
    page.appendChild(flow);

    var draftRow = el("div", "sd-draftrow");
    var words = el("input", "sd-words");
    words.setAttribute("type", "text");
    words.id = "sd-words";
    words.setAttribute("placeholder", "Describe the screen in words");
    words.setAttribute("aria-label", "Describe the screen in words");
    if (state.opts.initialPrompt) words.value = String(state.opts.initialPrompt);
    var draftBtn = el("button", "sd-draft-btn", "Draft a rule");
    draftBtn.setAttribute("type", "button");
    draftBtn.id = "sd-draft-btn";
    on(draftBtn, "click", requestDraft);
    draftRow.appendChild(words);
    draftRow.appendChild(draftBtn);
    page.appendChild(draftRow);
    page.appendChild(el("p", "sd-cap", "Optional assistant. Nothing is sent until you press the button; the assistant only proposes chips."));

    var status = el("p", "sd-status");
    status.id = "sd-status";
    attr(status, "data-draft-status", state.draftStatus);
    if (state.draftStatus === "generating") {
      status.textContent = "Waiting for the assistant. Nothing is saved.";
    } else if (state.draftStatus === "ready") {
      status.textContent = "Draft proposed by the assistant. Review every chip before you accept \u2014 the proposal is not a rule yet.";
    } else if (state.draftStatus === "withheld") {
      status.textContent = (state.draftDoc && state.draftDoc.validation && state.draftDoc.validation.withheld_message)
        ? String(state.draftDoc.validation.withheld_message) : "The draft was withheld by the validator.";
    } else if (state.draftStatus === "unavailable") {
      var reason = state.draftDoc && state.draftDoc.reason ? state.draftDoc.reason : "off";
      status.textContent = "No draft is proposed: " + reasonWords(reason) +
        ". Build the rule by hand below \u2014 the same validator and the same evaluator apply.";
    } else {
      status.textContent = "No draft is proposed yet. Build a rule by hand, or ask the assistant to draft one.";
    }
    page.appendChild(status);

    /* 2 · The editable rule tree */
    var v = validateTree(state.tree);
    var treeHead = el("div", "sd-treehead");
    /* V1-C (2026-10-07, amateur-comprehension pass): "Rule tree · editable · validator
       found N problems" was a middle-dot chain of three unrelated ideas, and "validator"
       is the tool's word for its own check. Same facts, now sentences. The .sd-k class,
       the node order and problemText's counts are unchanged. */
    treeHead.appendChild(el("span", "sd-k", "Your rule, in order. Every part below is editable. " + problemText(v.problems.length)));
    if (state.tree.length) treeHead.appendChild(el("span", "sd-count-note", state.tree.length + (state.tree.length === 1 ? " condition" : " conditions") + ", applied in this order."));
    if (state.proposed && !state.accepted) treeHead.appendChild(el("span", "sd-unrev", "Unreviewed"));
    if (state.accepted) treeHead.appendChild(el("span", "sd-unrev is-accepted", "Accepted"));
    page.appendChild(treeHead);
    var tree = el("div", "sd-tree");
    attr(tree, "data-sd-tree", "1");
    for (var i = 0; i < state.tree.length; i++) tree.appendChild(chipNode(state.tree[i], i, v));
    if (!state.tree.length) tree.appendChild(el("p", "sd-empty", "No condition yet. Add one below."));
    page.appendChild(tree);
    /* The same rule in plain English, beside the exact structured chips above. */
    if (state.tree.length) {
      var all = plainTree(state.tree);
      page.appendChild(el("p", "sd-plain-all", all ? "In words: " + all : ""));
    }

    var addRow = el("div", "sd-addrow");
    var addBtn = el("button", "sd-add", "Add condition");
    addBtn.setAttribute("type", "button");
    addBtn.id = "sd-add";
    on(addBtn, "click", function () {
      state.tree.push({ field: FIELDS[0].key, op: ">=", v1: "", v2: "", origin: "manual" });
      state.results = null;
      render();
    });
    addRow.appendChild(addBtn);
    page.appendChild(addRow);

    /* 3 · Accept — explicit, gated on the validator, then the deterministic evaluator */
    var accRow = el("div", "sd-acceptrow");
    var accept = el("button", "sd-accept", "Accept");
    accept.setAttribute("type", "button");
    accept.id = "sd-accept";
    accept.disabled = !v.ok || state.accepted;
    on(accept, "click", acceptTree);
    accRow.appendChild(accept);
    var accCap = el("span", "sd-cap");
    if (state.accepted) {
      accCap.textContent = "Accepted \u2014 the tree was loaded into the deterministic evaluator. It did not run the scan.";
    } else if (!v.ok && !state.tree.length) {
      /* No chip exists, so "fix or remove the red chip" pointed at nothing. */
      accCap.textContent = "Accept is off until every chip passes the validator. Add a condition first.";
    } else if (!v.ok) {
      accCap.textContent = "Accept is off until every chip passes the validator. Fix or remove the condition marked with a red cross.";
    } else {
      accCap.textContent = "Accept loads this tree into the deterministic evaluator. It does not run the scan.";
    }
    accRow.appendChild(accCap);
    page.appendChild(accRow);

    if (state.accepted) page.appendChild(resultsNode());

    /* 4 · Data needed (S-60 family) from this panel's OWN flags */
    var needed = neededNode();
    if (needed) page.appendChild(needed);

    /* 5 · The controlled catalogue (what a chip is checked against) */
    page.appendChild(catalogueNode());

    state.page = page;   /* the node this panel owns inside the shared host */
    host.appendChild(page);
  }

  function problemText(n) {
    if (n === 0) return "The check found no problems.";
    return "The check found " + n + " problem" + (n === 1 ? "" : "s") + ".";
  }

  /* ── the same rule in plain English ──────────────────────────────────────────
     The audit asks for the rule in plain English ALONGSIDE its exact structured
     definition. The chips stay the structured definition; these sentences are the
     reading of the chips — generated from the catalogue, never from the model. */
  var OP_WORDS = { "<=": "is at most", ">=": "is at least", "<": "is less than", ">": "is greater than" };
  /* catalogue unit -> words a reader uses, so the sentence does not read as
     "is at most 5 (percent)" */
  var UNIT_WORDS = {
    "percent": " percent",
    "percent of close": " percent of close",
    "percentile 0 to 100": " on a 0 to 100 scale",
    "ratio": "",
    "crore rupees": " crore rupees",
  };
  function plainChip(chip) {
    var f = fieldDef(chip.field), o = opDef(chip.op);
    var name = f ? f.label : (chip.field ? String(chip.field) : "the field");
    var v1 = (chip.v1 === "" || chip.v1 === null || chip.v1 === undefined) ? "?" : String(chip.v1);
    var v2 = (chip.v2 === "" || chip.v2 === null || chip.v2 === undefined) ? "?" : String(chip.v2);
    var say;
    if (!o) say = name + " uses an operator that is not in the catalogue";
    else if (chip.op === "between") say = name + " is between " + v1 + " and " + v2;
    else say = name + " " + (OP_WORDS[chip.op] || "is compared with") + " " + v1;
    var unit = f ? (Object.prototype.hasOwnProperty.call(UNIT_WORDS, f.unit) ? UNIT_WORDS[f.unit] : " (" + f.unit + ")") : "";
    return say + unit + ".";
  }
  /* A chip outside the catalogue has no reading as a rule, and the chip's own red
     note already says why — so say only that it is not readable yet. */
  function plainLine(chip) {
    return validateChip(chip).ok ? plainChip(chip) : "This condition cannot be read as a rule yet.";
  }
  /* The whole rule in one sentence. Empty while any condition is unreadable: a
     half-stated rule reads as a complete one. */
  function plainTree(tree) {
    if (!validateTree(tree).ok) return "";
    var list = Array.isArray(tree) ? tree : [];
    var parts = [];
    for (var i = 0; i < list.length; i++) parts.push(plainChip(list[i]));
    return "a name is kept when all of these hold: " + parts.join(" And ");
  }

  function chipNode(chip, index, treeV) {
    var check = validateChip(chip);
    var bad = !check.ok;
    var node = el("div", "sd-rule" + (bad ? " is-bad" : "") +
      (chip.origin === "assistant" && !state.accepted ? " is-proposed" : ""));
    attr(node, "data-sd-chip", String(index));
    attr(node, "data-sd-ok", check.ok ? "1" : "0");
    node.appendChild(el("span", "sd-ck " + (check.ok ? "ok" : "bad"), check.ok ? "\u2713" : "\u2717"));

    var fSel = el("select", "sd-fld");
    fSel.setAttribute("aria-label", "Field");
    for (var i = 0; i < FIELDS.length; i++) {
      var fo = el("option", null, FIELDS[i].key);
      fo.value = FIELDS[i].key;
      fo.title = FIELDS[i].label + " \u00B7 " + FIELDS[i].unit;
      fSel.appendChild(fo);
    }
    fSel.value = chip.field;
    if (chip.field && !fieldDef(chip.field)) {
      var xo = el("option", null, chip.field);
      xo.value = chip.field;
      fSel.appendChild(xo);
      fSel.value = chip.field;
    }
    fSel.title = fieldDef(chip.field) ? fieldDef(chip.field).label + " \u00B7 " + fieldDef(chip.field).unit
      : "Not in the controlled catalogue";
    on(fSel, "change", function () { editChip(index, { field: fSel.value }); });
    node.appendChild(fSel);

    var oSel = el("select", "sd-op");
    oSel.setAttribute("aria-label", "Operator");
    for (var j = 0; j < OPERATORS.length; j++) {
      var oo = el("option", null, OPERATORS[j].label);
      oo.value = OPERATORS[j].key;
      oSel.appendChild(oo);
    }
    oSel.value = chip.op;
    if (chip.op && !opDef(chip.op)) {
      var xop = el("option", null, chip.op);
      xop.value = chip.op;
      oSel.appendChild(xop);
      oSel.value = chip.op;
    }
    on(oSel, "change", function () { editChip(index, { op: oSel.value }); });
    node.appendChild(oSel);

    var vIn = el("input", "sd-val");
    vIn.setAttribute("type", "text");
    vIn.setAttribute("inputmode", "decimal");
    vIn.setAttribute("aria-label", "Value");
    vIn.value = chip.v1 === undefined || chip.v1 === null ? "" : String(chip.v1);
    on(vIn, "input", function () { editChip(index, { v1: vIn.value }, true); });
    node.appendChild(vIn);

    if (chip.op === "between") {
      node.appendChild(el("span", "sd-and", "and"));
      var v2In = el("input", "sd-val");
      v2In.setAttribute("type", "text");
      v2In.setAttribute("inputmode", "decimal");
      v2In.setAttribute("aria-label", "Range end");
      v2In.value = chip.v2 === undefined || chip.v2 === null ? "" : String(chip.v2);
      on(v2In, "input", function () { editChip(index, { v2: v2In.value }, true); });
      node.appendChild(v2In);
    }

    /* the plain-English reading of this chip. It sits after the controls (so the
       field select, the operator select and the value input keep their positions in
       the row, which the source tests index by position) and before the check note,
       which is a full-width line of its own next to Remove. */
    node.appendChild(el("span", "sd-plain", plainLine(chip)));
    node.appendChild(el("span", "sd-why " + (check.ok ? "" : "bad"), check.why));
    var rm = el("button", "sd-rm", "Remove");
    rm.setAttribute("type", "button");
    attr(rm, "data-sd-remove", String(index));
    on(rm, "click", function () {
      state.tree.splice(index, 1);
      state.results = null;
      render();
    });
    node.appendChild(rm);
    return node;
  }

  /* An edit is the USER's act: the chip stops being an unreviewed proposal (it is
     now "edited by you"), the tree keeps its Unreviewed stamp until Accept. */
  function editChip(index, patch, soft) {
    var chip = state.tree[index];
    if (!chip) return;
    for (var k in patch) if (Object.prototype.hasOwnProperty.call(patch, k)) chip[k] = patch[k];
    if (chip.origin === "assistant") chip.origin = "edited";
    state.results = null;
    if (soft) {
      /* live typing: repaint the chip's own state only (keeps the caret) */
      var node = findChipNode(index);
      if (node) repaintChip(node, index);
    } else {
      render();
    }
  }

  function findChipNode(index) {
    if (!state || !state.host) return null;
    var nodes = [];
    collect(state.host, function (n) { return n.getAttribute && n.getAttribute("data-sd-chip") === String(index); }, nodes);
    return nodes.length ? nodes[0] : null;
  }
  function collect(node, pred, out) {
    if (!node || typeof node !== "object") return out;
    if (pred(node)) out.push(node);
    var kids = node.children || [];
    for (var i = 0; i < kids.length; i++) collect(kids[i], pred, out);
    return out;
  }
  function hasCls(n, cls) { return String((n && n.className) || "").split(/\s+/).indexOf(cls) >= 0; }
  function repaintChip(node, index) {
    var chip = state.tree[index];
    var check = validateChip(chip);
    node.className = "sd-rule" + (check.ok ? "" : " is-bad") +
      (chip.origin === "assistant" && !state.accepted ? " is-proposed" : "");
    attr(node, "data-sd-ok", check.ok ? "1" : "0");
    var ck = null, why = null, plain = null;
    var kids = node.children || [];
    for (var i = 0; i < kids.length; i++) {
      var c = String(kids[i].className || "");
      if (c.indexOf("sd-ck") >= 0) ck = kids[i];
      if (c.indexOf("sd-why") >= 0) why = kids[i];
      if (c.indexOf("sd-plain") >= 0) plain = kids[i];
    }
    if (ck) { ck.className = "sd-ck " + (check.ok ? "ok" : "bad"); ck.textContent = check.ok ? "\u2713" : "\u2717"; }
    if (why) { why.className = "sd-why " + (check.ok ? "" : "bad"); why.textContent = check.why; }
    if (plain) plain.textContent = plainLine(chip);
    /* the tree header + accept row follow the validator live (parentNode in the
       real DOM; `parent` is the stub-DOM alias the source tests set) */
    var v = validateTree(state.tree);
    var page = node.parentNode || node.parent;
    while (page && !hasCls(page, "sd-draft")) page = page.parentNode || page.parent;
    if (page) {
      var heads = collect(page, function (n) { return hasCls(n, "sd-k"); }, []);
      if (heads.length) heads[0].textContent = "Your rule, in order. Every part below is editable. " + problemText(v.problems.length);
      var accepts = collect(page, function (n) {
        return n.tagName === "BUTTON" && hasCls(n, "sd-accept") && !hasCls(n, "sd-acceptrow");
      }, []);
      if (accepts.length) accepts[0].disabled = !v.ok || state.accepted;
      var plainAll = collect(page, function (n) { return hasCls(n, "sd-plain-all"); }, []);
      var tree = plainTree(state.tree);
      if (plainAll.length) plainAll[0].textContent = tree ? "In words: " + tree : "";
      var counts = collect(page, function (n) { return hasCls(n, "sd-count-note"); }, []);
      if (counts.length) counts[0].textContent = state.tree.length +
        (state.tree.length === 1 ? " condition" : " conditions") + ", applied in this order.";
    }
  }

  /* ── the draft request (same service; OFF refusal otherwise) ──────────────── */
  function requestDraft() {
    var A = assistant();
    var words = "";
    try { var w = document.getElementById("sd-words"); if (w && typeof w.value === "string") words = w.value; } catch (_) {}
    if (!A) {
      state.draftStatus = "unavailable";
      state.draftDoc = { ui_state: "unavailable", reason: "off", detail: "assistant off (default); nothing runs" };
      render();
      return;
    }
    state.draftStatus = "generating";
    state.modelCalls++;
    render();
    var result = null;
    try {
      result = A.requestDoc({ surface: "screener", task: "explain.screener-draft", prompt: words,
        session: (typeof DATA !== "undefined" && DATA && DATA.session) || null });
    } catch (_) { result = null; }
    var finish = function (doc) {
      state.draftDoc = doc || null;
      if (doc && doc.ui_state === "ready" && doc.draft && Array.isArray(doc.draft.tree) && doc.draft.tree.length) {
        state.tree = doc.draft.tree.map(chipFromDraft);
        state.proposed = true;
        state.accepted = false;
        state.results = null;
        state.draftStatus = "ready";
      } else if (doc && doc.ui_state === "withheld") {
        state.draftStatus = "withheld";
      } else {
        state.draftStatus = "unavailable";
      }
      render();
    };
    if (result && typeof result.then === "function") {
      result.then(finish, function () { finish({ ui_state: "unavailable", reason: "timeout", detail: "the request did not complete" }); });
    } else {
      finish(result);
    }
  }

  /* ── Accept -> the deterministic evaluator (the ONLY evaluate call site) ──── */
  function acceptTree() {
    var v = validateTree(state.tree);
    if (!v.ok || state.accepted) return;
    state.accepted = true;
    state.proposed = false;
    state.results = runEvaluator();
    render();
  }

  /* ── results block ────────────────────────────────────────────────────────── */
  function resultsNode() {
    var box = el("div", "sd-results");
    attr(box, "data-sd-results", "1");
    var r = state.results;
    if (!r || !r.ok) {
      box.appendChild(el("p", "sd-results-line",
        "The scan did not run: " + ((r && r.why) || "no result is available") + " No count is shown for a scan that did not run."));
      return box;
    }
    var c = r.counts || {};
    box.appendChild(el("p", "sd-results-line",
      "Draft scan \u00B7 session " + ((typeof DATA !== "undefined" && DATA && DATA.session) || "not recorded") +
      " \u00B7 evaluated over the market map universe (" + (c.total | 0) + " rows)"));
    box.appendChild(el("p", "sd-counts",
      "matched " + (c.matched | 0) + " \u00B7 not matched " + (c.notMatched | 0) +
      " \u00B7 unavailable " + (c.unavailable | 0) + " \u00B7 error " + (c.error | 0) +
      " \u00B7 evaluated " + (c.evaluated | 0) + " of " + (c.total | 0)));
    /* The audit's order item 4: one selected stock persists through result ->
       detail -> shortlist. The matched names were a comma string, so a name could
       not be opened or added. They are now the same two handoffs every other screen
       uses: window.openDrawer(symbol) for the stock story, and the shared
       window.SATMAPS_WATCH store for the shortlist (no second store, no new one). */
    var matched = [];
    for (var i = 0; i < (r.outcomes || []).length; i++) {
      if (r.outcomes[i] === "true") matched.push(r.rows[i] || {});
    }
    var matches = el("div", "sd-matches");
    if (!matched.length) {
      matches.appendChild(el("p", "sd-matchhead", "No name matched this tree."));
      box.appendChild(matches);
      box.appendChild(el("p", "sd-note",
        "Computed by the exact rule evaluator (window.SATMAPS_SCREENER_EVAL) \u00B7 evaluator version " +
        String(r.version || "not recorded") + ". The assistant did not run this scan, and a match is not a trade instruction or tested performance."));
      return box;
    }
    matches.appendChild(el("p", "sd-matchhead", matched.length +
      (matched.length === 1 ? " name matched" : " names matched") +
      ". Open one to read its story, or add it to the shortlist the other screens use."));
    var W = watchApi();
    var list = el("ul", "sd-matchlist");
    for (var j = 0; j < matched.length && j < 12; j++) {
      var sym = String((matched[j] || {}).s || (matched[j] || {}).symbol || "").trim();
      if (!sym) continue;
      var li = el("li", "sd-match");
      var open = el("button", "sd-open", sym);
      open.setAttribute("type", "button");
      attr(open, "data-symbol", sym);
      attr(open, "title", "Open the stock story for " + sym);
      (function (symbol) {
        on(open, "click", function () { openStock(symbol); });
      })(sym);
      li.appendChild(open);
      var w = el("button", "sd-watch", W && W.has(sym) ? "Watching \u2713" : "Watch");
      w.setAttribute("type", "button");
      attr(w, "data-watch-symbol", sym);
      if (!W) {
        w.disabled = true;
        attr(w, "title", "Watchlist unavailable in this build");
      } else {
        attr(w, "title", "Add " + sym + " to the same shortlist as every other screen");
        (function (button, symbol) {
          on(button, "click", function () {
            if (W.has(symbol)) W.remove(symbol); else W.add(symbol);
            button.textContent = W.has(symbol) ? "Watching \u2713" : "Watch";
          });
        })(w, sym);
      }
      li.appendChild(w);
      list.appendChild(li);
    }
    matches.appendChild(list);
    if (matched.length > 12) matches.appendChild(el("p", "sd-note", (matched.length - 12) + " more matched. Narrow the rule to see them."));
    box.appendChild(matches);
    box.appendChild(el("p", "sd-note",
      "Computed by the exact rule evaluator (window.SATMAPS_SCREENER_EVAL) \u00B7 evaluator version " +
      String(r.version || "not recorded") + ". The assistant did not run this scan, and a match is not a trade instruction or tested performance."));
    return box;
  }

  /* ── Data needed block (S-60) from this panel's OWN flags ─────────────────── */
  function neededNode() {
    var NEEDED = window.SATMapsNeeded;
    if (!NEEDED || typeof NEEDED.dataNeeded !== "function") return null;
    if (state.accepted && state.results && state.results.ok) return null; /* a scan that ran is a result */
    var rows = rowsNow();
    var spec = {
      compact: true,
      title: "Scan results",
      inputs: [
        { name: "Draft rule tree", state: state.tree.length ? "present" : "missing",
          why: state.tree.length ? "Conditions are on screen" : "No condition is in the tree",
          unlock: "a rule tree" },
        { name: "Accepted tree", state: state.accepted ? "present" : "missing",
          why: state.accepted ? "Loaded into the deterministic evaluator" : "Nothing is evaluated before Accept",
          unlock: "your Accept on a valid tree" },
        { name: "Market map universe", state: rows.length ? "present" : "missing",
          why: rows.length ? "Rows are present in this payload" : "This payload carries no rows",
          unlock: "a built session" },
      ],
      footer: "Scan not run",
      note: state.accepted
        ? "The accepted tree could not be evaluated over this payload."
        : (state.tree.length
          ? "A rule is drafted but not accepted, so there is nothing to evaluate."
          : "No rule is drafted yet, so there is nothing to evaluate."),
    };
    return NEEDED.dataNeeded(spec);
  }

  /* ── catalogue card ───────────────────────────────────────────────────────── */
  function catalogueNode() {
    var card = el("div", "sd-cat");
    var head = el("div", "sd-cat-head");
    head.appendChild(el("span", "sd-k", "Controlled catalogue"));
    card.appendChild(head);
    var body = el("div", "sd-cat-body");
    body.appendChild(el("span", "sd-cat-label", "Allowed fields"));
    var fwrap = el("div", "sd-cat-chips");
    for (var i = 0; i < FIELDS.length; i++) {
      var chip = el("span", "sd-fldchip", FIELDS[i].key);
      chip.title = FIELDS[i].label + " \u00B7 " + FIELDS[i].unit;
      fwrap.appendChild(chip);
    }
    body.appendChild(fwrap);
    body.appendChild(el("span", "sd-cat-label", "Operators"));
    var owrap = el("div", "sd-cat-chips");
    for (var j = 0; j < OPERATORS.length; j++) {
      owrap.appendChild(el("span", "sd-fldchip sd-opchip", OPERATORS[j].label));
    }
    body.appendChild(owrap);
    body.appendChild(el("p", "sd-cap", "A chip is valid only if its field, operator, value type and unit all exist here. Anything else gets a red cross and a reason."));
    card.appendChild(body);
    return card;
  }

  /* ── mount ────────────────────────────────────────────────────────────────── */
  function mount(host, opts) {
    if (!host) return;
    state = freshState(host, opts);
    render();
  }

  window.SATMapsScreenerDraft = Object.freeze({
    version: VERSION,
    FIELDS: FIELDS,
    OPERATORS: OPERATORS,
    mount: mount,
    validateChip: validateChip,
    validateTree: validateTree,
    compile: compile,
    _state: function () { return state; },
    _accept: function () { acceptTree(); },
    _requestDraft: function () { requestDraft(); },
  });
})();
