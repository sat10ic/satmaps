/* S-67 + S-68 — SatMaps inline Explain disclosure (the assistant panel).
 * Source: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §2.1-2.4; guide §8 / screens
 * 25a-25d; runbook design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md §S-67,
 * §S-68.
 *
 * FORM: an on-demand INLINE disclosure inside the surface where the evidence already
 * is. NOT a chat sidebar, no free-form input, no auto-calls per quote or render.
 * Idle = the entry button only; the panel is opened by the user and closed again by
 * the user.
 *
 * S-68 EXTENSION (one module, ONE service — no forks): the same panel serves every
 * disclosure surface — the stock drawer (S-67), the theme drawer, IPO detail, EP
 * event detail, the Record screen and the Lab result panel — plus the Ctrl-K
 * "Explain <symbol>" shortcut, which routes through the drawer exactly like its own
 * button. Each surface carries its own entry point and host but shares this module's
 * single service instance, the same doc pipeline and the same rendering: the resolve
 * request names the surface task (explain.stock / .theme / .ipo / .ep / .record /
 * .lab) so a service can answer per surface, and the product OFF path resolves to
 * the S-66 recorded-default refusal everywhere.
 *
 * The module also owns the two S-68 drafting surfaces built ON the same service:
 *   - requestDoc(): the ONE service-resolution helper (OFF fallback included) that
 *     every surface — including the screener draft and the EP annotation — calls;
 *   - renderAnnotation(): the EP candidate-catalyst annotation block (screen 25c):
 *     quoted provenance (source chip + quote + location), a proposed label, the
 *     UNREVIEWED stamp and the Accept / Reject / Unknown review, which is recorded
 *     in this session only. Nothing is used anywhere before review.
 *
 * It renders the S-65 evidence contract layers as four ORDERED rows —
 *   1. Recorded facts (deterministic values, exactly as supplied, with source + date)
 *   2. Source says   (attributed quotes; untrusted text, rendered as text only)
 *   3. Assistant summary (GENERATED text: hatched paper-tint block, dotted left rule,
 *      GENERATED TEXT stamp — never blue, never boxed like a fact, never actionable)
 *   4. Missing evidence (named gaps as data-needed chips, S-60 family)
 * — plus a footer carrying the actual session, pack hash, actual model id and the
 * GENERATED clock (kept separate from every data clock), and the states
 * idle / generating (cancellable) / ready / out of date / withheld / unavailable
 * (off / quota / timeout / offline and every other named refusal) / over budget.
 *
 * DATA: the module consumes "explain documents" (schema satmaps.explain-doc.v1) that
 * are produced by the REAL S-65 validator + S-66 gate (tools/s67_explain_service.py,
 * extended by tools/s68_explain_surfaces.py for the per-surface tasks): every
 * generated claim it renders was validated against the pack; withheld claims are
 * never echoed (only the validator's count line is shown); ticks (✓) come from the
 * validator's own tick list. This module validates NOTHING itself — it renders what
 * the contract decided, so the validator is reused end-to-end, never forked.
 *
 * With NO service and NO admitted mode the click resolves to the S-66 recorded-default
 * refusal (mode off -> reason "off"); there is NO dummy summary in the product. The
 * test/replay path (a labeled service) is fixture tooling and is labeled visibly.
 *
 * Honesty rules (binding): unknown stays unknown (named reason, never 0/dash/blank);
 * stale text is never reused as current; a withheld claim is never echoed; the model
 * id shown is the actual id the document carries; the generated clock is separate
 * from data clocks; the annotation label is never used before review; no network, no
 * timers, no dynamic code; reduced motion by construction (nothing animates); every
 * text tier is >= 9.5px.
 */
"use strict";
(function () {
  var VERSION = "s68-1.0";
  var DOC_SCHEMA = "satmaps.explain-doc.v1";
  var PANEL_ID = "d-explain-panel";
  var BUTTON_ID = "d-explain-open";

  /* The S-66 recorded-default refusal for the OFF mode. The S-67/S-68 service tests
     assert these two strings equal the gate's own decision for the default record —
     the module states the same refusal, it does not invent one. */
  var OFF = { reason: "off", detail: "assistant off (default); nothing runs" };

  /* Every disclosure surface served by this ONE module (S-68). Each entry point
     resolves through the same service; the task names the surface. */
  var SURFACE_DEFS = {
    stock: { task: "explain.stock", buttonId: BUTTON_ID, panelId: PANEL_ID, name: "Stock drawer" },
    theme: { task: "explain.theme", buttonId: "td-explain-open", panelId: "td-explain-panel", name: "Theme drawer" },
    ipo: { task: "explain.ipo", buttonId: "ipo-explain-open", panelId: "ipo-explain-panel", name: "IPO detail" },
    ep: { task: "explain.ep", buttonId: "ep-explain-open", panelId: "ep-explain-panel", name: "EP event" },
    record: { task: "explain.record", buttonId: "tr-explain-open", panelId: "tr-explain-panel", name: "Record day" },
    lab: { task: "explain.lab", buttonId: "lab-explain-open", panelId: "lab-explain-panel", name: "Lab result" },
  };
  var SURFACE_KEYS = ["stock", "theme", "ipo", "ep", "record", "lab"];

  /* Machine reason -> plain words. Never render a raw reason code as copy. */
  var REASON_WORDS = {
    "off": "the assistant is off",
    "cancelled": "the call was cancelled",
    "quota-exceeded": "the call quota is used up",
    "timeout": "the request timed out",
    "offline": "the source is offline",
    "over-token": "the response was over the token budget",
    "over-budget": "spend is at or above the cap",
    "spend-cap-unset": "no spend cap is set, so paid calls are refused",
    "no-paid-calls": "paid calls are not authorized",
    "budget-unset": "a required budget is not set",
    "model-unadmitted": "no model is admitted",
    "prompt-unadmitted": "no prompt version is recorded",
    "local-not-admitted": "the local model is not admitted",
    "role-not-admitted": "this role is not admitted",
    "mode-not-admitted": "this mode is not admitted",
    "provider-admission-refused": "provider admission is not granted",
    "hash-drift": "the evidence pack did not match its recorded hash",
    "schema": "the response did not match the agreed shape",
    "size-limit": "the response was over the size limit",
    "context-changed": "the data changed after the explanation was generated",
    "calibration-unresolved": "the calibration limits are unresolved",
    "credentials-refused": "credentials are never sent",
    "class-not-authorized": "an input class is not authorized",
    "secret-pattern": "a secret was detected; nothing was sent"
  };
  /* The four named unavailable chips (design §2.4). */
  var REASON_CHIPS = [
    { key: "off", label: "Off" },
    { key: "quota-exceeded", label: "Quota" },
    { key: "timeout", label: "Timeout" },
    { key: "offline", label: "Offline" }
  ];
  var STATE_WORD = {
    idle: "Idle", generating: "Generating", ready: "Ready", withheld: "Claim withheld",
    out_of_date: "Out of date", unavailable: "Unavailable", over_budget: "Over budget"
  };
  var REVIEW_WORD = { accepted: "Accepted by you", rejected: "Rejected by you", unknown: "Kept unknown by you" };

  /* ── tiny DOM helpers (appendChild-based; untrusted text is ONLY ever text) ── */
  function ex(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function tn(text) {
    if (document.createTextNode) return document.createTextNode(String(text));
    return ex("span", null, text);
  }
  function add(parent) {
    for (var i = 1; i < arguments.length; i++) {
      if (arguments[i] != null) parent.appendChild(arguments[i]);
    }
    return parent;
  }
  function isObj(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }
  function fin(v) { return typeof v === "number" && isFinite(v); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function clear(node) { if (node) node.textContent = ""; }
  function on(node, type, fn) { if (node && node.addEventListener) node.addEventListener(type, fn); }
  function attr(node, k, v) { if (node) node.setAttribute(k, String(v)); }
  function shortHash(h) {
    return (typeof h === "string" && h.length >= 6) ? h.slice(0, 4) + "\u2026" : (h || "not recorded");
  }
  /* HH:MM from an ISO 8601 UTC timestamp; the generated clock is always labeled UTC
     so it can never be confused with an exchange/data clock. */
  function genClock(iso) {
    var m = /T(\d{2}:\d{2})/.exec(typeof iso === "string" ? iso : "");
    return m ? m[1] + " UTC" : null;
  }
  function fmtNum(v) {
    if (typeof v === "string") return v;
    if (!fin(v)) return null;
    return String(v);
  }
  function fmt2(v) { return fin(v) ? v.toFixed(2) : String(v); }
  function factValueText(f) {
    var v = f.value;
    if (v === null || v === undefined) return null; /* unknown stays unknown */
    var unit = f.unit;
    if (unit === "INR") return "\u20B9" + fmt2(v);
    if (unit === "date") return String(v);
    if (unit === "percent of close") return fmtNum(v) + "% of close";
    if (unit === "percent") return fmtNum(v) + "%";
    if (typeof v === "string") return v;
    return fmtNum(v) + (unit ? " " + unit : "");
  }
  /* Evidence handle -> visible plain-language chip label. The full internal handle
     (F#/S#/M#) and the resolution live in the tooltip + the View evidence details. */
  function handleLabel(id) {
    if (typeof id !== "string" || !id) return "evidence";
    var n = id.slice(1);
    if (id.charAt(0) === "F") return "fact " + n;
    if (id.charAt(0) === "S") return "source " + n;
    if (id.charAt(0) === "M") return "gap " + n;
    return "evidence";
  }
  /* children-walker: works in the browser AND in the appendChild-built test DOM
     (never relies on querySelectorAll being implemented). */
  function walk(root, node, pred, out) {
    out = out || [];
    if (!node || typeof node !== "object") return out;
    if (node !== root && pred(node)) out.push(node);
    var kids = node.children || [];
    for (var i = 0; i < kids.length; i++) walk(root, kids[i], pred, out);
    return out;
  }
  function findIn(root, pred) { var hit = walk(root, root, pred, []); return hit.length ? hit[0] : null; }
  function findAllIn(root, pred) { return walk(root, root, pred, []); }

  /* ── module state ─────────────────────────────────────────────────────────── */
  var service = null;        /* {label?, resolve(ctx)->doc|Promise, progressText?(ctx)} — ONE
                                service instance shared by every surface (no forks). */
  var st = {};               /* surface key -> per-surface state (ctx, open, phase, …) */
  var annotationReviews = {}; /* eventId -> {state, sourceDate, at} — session-only review record */
  var annotationLast = null;  /* last annotation paint (repaint without a lab re-render) */

  function ensure(key) {
    if (!st[key]) {
      st[key] = {
        key: key, def: SURFACE_DEFS[key] || SURFACE_DEFS.stock,
        btn: null, panel: null, ctx: null, open: false, phase: "idle",
        lastDoc: null, genToken: 0, cancelled: false, wired: false, evIndex: {}
      };
    }
    return st[key];
  }

  function sessionNow() {
    try {
      if (typeof DATA !== "undefined" && DATA && typeof DATA.session === "string") return DATA.session;
    } catch (_) { /* no payload */ }
    return null;
  }

  function resolvePanel(s, override) {
    if (override) return override;
    if (s.panel) return s.panel;
    try { return document.getElementById(s.def.panelId); } catch (_) { return null; }
  }
  function resolveButton(s) {
    if (s.btn) return s.btn;
    try { return document.getElementById(s.def.buttonId); } catch (_) { return null; }
  }

  function setService(s) {
    service = (s && typeof s.resolve === "function") ? s : null;
  }
  function clearService() { service = null; }

  /* The ONE service-resolution helper every surface (panels, the screener draft and
     the EP annotation) uses. With no service it returns the S-66 recorded-default
     refusal; nothing is sent, nothing is invented. */
  function requestDoc(request) {
    var req = isObj(request) ? request : {};
    if (!service) {
      return { ui_state: "unavailable", reason: OFF.reason, detail: OFF.detail, mode: "off",
               label: null, task: req.task || null, validation: null };
    }
    try { return service.resolve(req); } catch (_) { return null; }
  }

  /* ── state painting ───────────────────────────────────────────────────────── */

  function paintFlag(s, container, stateKey, label) {
    var flag = ex("div", "exp-flag");
    add(flag, ex("span", "exp-flag-t", "Explain \u00B7 " + (STATE_WORD[stateKey] || stateKey)));
    var right = ex("span", "exp-flag-r");
    if (label) {
      var tag = ex("span", "exp-tag", shortLabel(label));
      tag.title = String(label); /* the full label stays available on hover */
      add(right, tag);
    }
    add(flag, right);
    container.appendChild(flag);
    return flag;
  }
  /* the chip shows the first clause of the label; the rest lives in the tooltip
     (never dropped, never reworded — same string, shorter view). */
  function shortLabel(label) {
    var s = String(label).split(";")[0].trim();
    if (s.length > 64) s = s.slice(0, 61).trim() + "\u2026";
    return s;
  }

  function paintIdle(s) {
    var host = s.panel;
    if (!host) return;
    clear(host);
    host.className = "exp-panel";
    host.hidden = true;
    attr(host, "data-exp-state", "idle");
    attr(host, "data-exp-mode", "off");
    attr(host, "data-exp-label", "");
    attr(host, "data-exp-surface", s.key);
  }

  function paintGenerating(s, progressText) {
    var host = s.panel;
    s.phase = "generating";
    if (!host) return;
    clear(host);
    host.className = "exp-panel";
    host.hidden = false;
    attr(host, "data-exp-state", "generating");
    attr(host, "data-exp-surface", s.key);
    paintFlag(s, host, "generating", service && service.label ? service.label : null);
    var body = ex("div", "exp-body");
    var names = ["Recorded facts", "Source says", "Assistant summary", "Missing evidence"];
    for (var i = 0; i < 4; i++) {
      var row = ex("div", "exp-row exp-skrow");
      attr(row, "data-exp-sk", names[i]);
      add(row, ex("div", "exp-apk", names[i]));
      var sk = ex("div", "exp-sk");
      add(sk, ex("i", "d"), ex("i", null), ex("i", null));
      add(row, sk);
      body.appendChild(row);
    }
    host.appendChild(body);
    var bar = ex("div", "exp-gbar");
    add(bar, ex("span", "exp-gbar-t", "Waiting for the assistant. Cancel stops it; nothing is saved."));
    if (progressText) add(bar, ex("span", "exp-gbar-p", progressText));
    var cancel = ex("button", "exp-btn exp-btn--cancel", "Cancel");
    cancel.setAttribute("type", "button");
    attr(cancel, "data-exp-cancel", "1");
    on(cancel, "click", function () { doCancel(s); });
    add(bar, cancel);
    host.appendChild(bar);
  }

  function doCancel(s) {
    if (s.phase !== "generating") return;
    s.genToken++;                     /* every in-flight result is discarded */
    s.cancelled = true;
    paintUnavailable(s, { ui_state: "unavailable", reason: "cancelled", detail: "call cancelled by the user" });
  }

  function doRefresh(s) {
    if (!s.open) { openFor(s.key); return; }
    attemptFor(s);
  }

  function paintDoc(s, doc) {
    var v = isObj(doc.validation) ? doc.validation : null;
    var stateKey = doc.ui_state;
    s.phase = stateKey;
    s.lastDoc = doc;
    var host = s.panel;
    if (!host) return;
    clear(host);
    host.className = "exp-panel";
    host.hidden = false;
    attr(host, "data-exp-state", stateKey);
    attr(host, "data-exp-mode", doc.mode || "off");
    attr(host, "data-exp-label", doc.label || "");
    attr(host, "data-exp-surface", s.key);
    paintFlag(s, host, stateKey, doc.label || null);

    if (stateKey === "unavailable") { paintUnavailableBody(s, doc); return; }
    if (stateKey === "over_budget") { paintOverBudgetBody(s, doc); return; }
    if (stateKey === "out_of_date") { paintOldBody(s, doc); return; }

    /* ready / withheld: the four ordered rows */
    var body = ex("div", "exp-body");
    attr(body, "data-exp-body", "1");
    body.appendChild(paintFactsRow(s, v));
    body.appendChild(paintSourceRow(s, v));
    body.appendChild(paintSummaryRow(s, v, doc));
    body.appendChild(paintMissingRow(s, v));
    host.appendChild(body);
    host.appendChild(paintFooter(s, doc, v));
    if (v) host.appendChild(paintEvidenceDetails(s, doc));
  }

  function paintUnavailable(s, doc) {
    var host = s.panel;
    s.phase = "unavailable";
    s.lastDoc = doc;
    if (!host) return;
    clear(host);
    host.className = "exp-panel";
    host.hidden = false;
    attr(host, "data-exp-state", "unavailable");
    attr(host, "data-exp-mode", doc.mode || "off");
    attr(host, "data-exp-label", doc.label || "");
    attr(host, "data-exp-surface", s.key);
    paintFlag(s, host, "unavailable", doc.label || null);
    paintUnavailableBody(s, doc);
  }

  function paintUnavailableBody(s, doc) {
    var host = s.panel;
    var reason = doc.reason || "off";
    var box = ex("div", "exp-unav");
    attr(box, "data-exp-reason", reason);
    add(box, ex("div", "exp-unav-hd", "Explanation unavailable \u00B7 the tool is unchanged"));
    add(box, ex("p", "exp-unav-line",
      "Reason: " + (REASON_WORDS[reason] || "the call was refused") + ". Nothing was shown and nothing was saved."));
    if (doc.detail) add(box, ex("p", "exp-unav-detail", String(doc.detail)));
    var chips = ex("div", "exp-reasons");
    for (var i = 0; i < REASON_CHIPS.length; i++) {
      var c = REASON_CHIPS[i];
      add(chips, ex("span", "exp-reason-chip" + (c.key === reason ? " is-on" : ""), c.label));
    }
    add(box, chips);
    host.appendChild(box);
    var row = ex("div", "exp-unav-actions");
    var again = ex("button", "exp-btn", "Try again");
    again.setAttribute("type", "button");
    attr(again, "data-exp-retry", "1");
    on(again, "click", function () { s.cancelled = false; attemptFor(s); });
    add(row, again, ex("span", "exp-cap", "Plan, rank and observation above are untouched."));
    host.appendChild(row);
  }

  function paintOverBudgetBody(s, doc) {
    var host = s.panel;
    var box = ex("div", "exp-budget");
    var head = ex("div", "exp-budget-head");
    add(head, ex("b", "exp-budget-t", "Assistant paused \u00B7 over budget"));
    add(head, ex("span", "exp-st err", "Paused"));
    box.appendChild(head);
    var spend = isObj(doc.spend) ? doc.spend : {};
    if (fin(spend.spent) && fin(spend.cap) && spend.cap > 0) {
      var pct = Math.min(100, Math.max(0, (spend.spent / spend.cap) * 100));
      var bar = ex("div", "exp-use");
      bar.setAttribute("role", "img");
      bar.setAttribute("aria-label", "Spend " + fmt2(spend.spent) + " of " + fmt2(spend.cap));
      var fill = ex("i", null);
      fill.style.width = pct.toFixed(1) + "%";
      bar.appendChild(fill);
      box.appendChild(bar);
      var line = ex("div", "exp-use-line");
      add(line, ex("span", "exp-mono", "spend today " + fmt2(spend.spent) + " of cap " + fmt2(spend.cap)));
      if (fin(spend.tokens_used)) {
        add(line, ex("span", "exp-mono", String(spend.tokens_used) + " tokens"));
      }
      box.appendChild(line);
    } else {
      add(box, ex("p", "exp-unav-line", "Spend and cap are not recorded, so no figure is shown."));
    }
    if (doc.detail) add(box, ex("p", "exp-unav-detail", String(doc.detail)));
    var row = ex("div", "exp-unav-actions");
    var dis = ex("button", "exp-btn is-dis", "Explain");
    dis.setAttribute("type", "button");
    dis.disabled = true;
    add(row, dis, ex("span", "exp-cap", "Raise the cap in Health. No call is made while paused."));
    box.appendChild(row);
    host.appendChild(box);
  }

  function paintOldBody(s, doc) {
    var host = s.panel;
    var box = ex("div", "exp-old");
    add(box, ex("div", "exp-oldstamp", "Out of date"));
    add(box, ex("p", "exp-old-line",
      "The data behind this explanation changed, so the earlier text is not shown again."));
    var hashes = ex("p", "exp-old-hash");
    add(hashes, ex("span", "exp-mono", "hash " + shortHash(doc.response_context_hash) + " \u2192 " + shortHash(doc.pack_hash)));
    box.appendChild(hashes);
    host.appendChild(box);
    var row = ex("div", "exp-unav-actions");
    var refresh = ex("button", "exp-btn is-pri", "Refresh");
    refresh.setAttribute("type", "button");
    attr(refresh, "data-exp-refresh", "1");
    on(refresh, "click", function () { attemptFor(s); });
    add(row, refresh, ex("span", "exp-cap", "The old text is never reused as current."));
    host.appendChild(row);
  }

  /* ── row 1 · Recorded facts ──────────────────────────────────────────────── */
  function paintFactsRow(s, v) {
    var row = ex("div", "exp-row exp-facts");
    attr(row, "data-exp-row", "facts");
    add(row, ex("div", "exp-apk", "Recorded facts \u00B7 exactly what was supplied"));
    var body = ex("div", "exp-rowbody");
    var facts = v ? arr(v.recorded_facts) : [];
    if (!facts.length) {
      add(body, ex("p", "exp-empty", "No recorded facts were supplied."));
    } else {
      for (var i = 0; i < facts.length; i++) body.appendChild(paintFact(s, facts[i]));
    }
    add(row, body);
    return row;
  }

  function paintFact(s, f) {
    var node = ex("div", "exp-fact");
    var id = f.id || "";
    attr(node, "data-exp-ev", id);
    attr(node, "data-exp-label", f.label || "");
    var val = factValueText(f);
    add(node, ex("span", "exp-ky", f.label || ""));
    if (val === null) {
      add(node, ex("span", "exp-vl exp-null", "not supplied \u2014 " + (f.reason || "no reason recorded")));
    } else {
      add(node, ex("span", "exp-vl", val));
    }
    var bits = [];
    if (f.source) bits.push(f.source);
    if (f.session) bits.push("session " + f.session);
    add(node, ex("span", "exp-src", bits.length ? bits.join(" \u00B7 ") : "source not recorded"));
    add(node, ex("span", "exp-ei", handleLabel(id)));
    s.evIndex[id] = [id, f.label || "", val === null ? "not supplied" : val, f.source || "", f.session || ""]
      .filter(function (x) { return x; }).join(" \u00B7 ");
    return node;
  }

  /* ── row 2 · Source says ─────────────────────────────────────────────────── */
  function paintSourceRow(s, v) {
    var row = ex("div", "exp-row exp-source");
    attr(row, "data-exp-row", "source");
    add(row, ex("div", "exp-apk", "Source says"));
    var body = ex("div", "exp-rowbody");
    var claims = v ? arr(v.source_says) : [];
    if (!claims.length) {
      add(body, ex("p", "exp-empty", "No source records were supplied to the model."));
    } else {
      for (var i = 0; i < claims.length; i++) {
        var src = claims[i];
        var q = ex("div", "exp-quote");
        attr(q, "data-exp-ev", src.id || "");
        var head = ex("div", "exp-quote-head");
        add(head, ex("span", "exp-srcchip", handleLabel(src.id) + " \u00B7 " + (src.source || "source not named")));
        add(head, ex("span", "exp-loc", src.location || "location not recorded"));
        q.appendChild(head);
        add(q, ex("q", "exp-quote-text", src.quote || ""));
        body.appendChild(q);
        s.evIndex[src.id || ""] = [src.id, src.source || "", src.location || ""].filter(function (x) { return x; }).join(" \u00B7 ");
      }
    }
    add(row, body);
    return row;
  }

  /* ── row 3 · Assistant summary (generated, hatched, non-action) ──────────── */
  function paintSummaryRow(s, v, doc) {
    var row = ex("div", "exp-row exp-sum");
    attr(row, "data-exp-row", "generated");
    add(row, ex("div", "exp-apk", "Assistant summary"));
    var gen = ex("div", "exp-gen");
    add(gen, ex("span", "exp-gstamp", "Generated text"));
    var validated = v ? arr(v.generated_validated) : [];
    var withheld = v ? arr(v.generated_withheld) : [];
    for (var i = 0; i < validated.length; i++) gen.appendChild(paintClaim(s, validated[i], i));
    if (v && v.withheld_message) {
      var w = ex("div", "exp-withheld");
      attr(w, "data-exp-withheld", String(withheld.length));
      add(w, tn(String(v.withheld_message)));
      gen.appendChild(w);
    }
    if (!validated.length && !(v && v.withheld_message)) {
      add(gen, ex("p", "exp-empty", "No claims were returned."));
    }
    add(row, gen);
    return row;
  }

  function paintClaim(s, claim, index) {
    var p = ex("p", "exp-claim");
    attr(p, "data-exp-claim", String(index));
    var text = typeof claim.text === "string" ? claim.text : "";
    var ticks = arr(claim.ticks);
    var out = [];
    var pos = 0;
    var remaining = ticks.slice();
    while (pos < text.length && remaining.length) {
      var best = null, bestIdx = -1;
      for (var k = 0; k < remaining.length; k++) {
        var t = remaining[k];
        var aw = t && t.as_written;
        if (typeof aw !== "string" || !aw) continue;
        var idx = text.indexOf(aw, pos);
        if (idx >= 0 && (bestIdx < 0 || idx < bestIdx)) { best = t; bestIdx = idx; }
      }
      if (!best) break;
      if (bestIdx > pos) out.push({ text: text.slice(pos, bestIdx) });
      out.push({ tick: best });
      pos = bestIdx + String(best.as_written).length;
      remaining.splice(remaining.indexOf(best), 1);
    }
    if (pos < text.length) out.push({ text: text.slice(pos) });
    var chipped = {};
    for (var j = 0; j < out.length; j++) {
      var seg = out[j];
      if (seg.text !== undefined) { p.appendChild(tn(seg.text)); continue; }
      var n = ex("span", "exp-n ok", String(seg.tick.as_written));
      if (seg.tick.rounded) attr(n, "data-exp-rounded", "1");
      p.appendChild(n);
      var fid = seg.tick.fact_id;
      if (fid && !chipped[fid]) { p.appendChild(makeChip(s, fid)); chipped[fid] = true; }
    }
    var cites = arr(claim.cites);
    for (var c = 0; c < cites.length; c++) {
      if (!chipped[cites[c]]) { p.appendChild(makeChip(s, cites[c])); chipped[cites[c]] = true; }
    }
    return p;
  }

  function makeChip(s, id) {
    var chip = ex("button", "exp-ev", handleLabel(id));
    chip.setAttribute("type", "button");
    attr(chip, "data-exp-cite", id);
    chip.title = s.evIndex[id] ? s.evIndex[id] + " \u00B7 " + id : id + " \u00B7 cited evidence";
    on(chip, "click", function () { activateEvidence(s, id); });
    on(chip, "mouseenter", function () { highlightEvidence(s, id, true); });
    on(chip, "mouseleave", function () { highlightEvidence(s, id, false); });
    on(chip, "focus", function () { highlightEvidence(s, id, true); });
    on(chip, "blur", function () { highlightEvidence(s, id, false); });
    return chip;
  }

  function findEvidence(s, id) {
    if (!s.panel || !id) return null;
    return findIn(s.panel, function (n) {
      return n.getAttribute && n.getAttribute("data-exp-ev") === id;
    });
  }

  function highlightEvidence(s, id, onOff) {
    if (!s.panel) return;
    var nodes = findAllIn(s.panel, function (n) {
      return n.getAttribute && n.getAttribute("data-exp-ev") === id;
    });
    for (var i = 0; i < nodes.length; i++) {
      var cls = String(nodes[i].className || "");
      var has = cls.split(/\s+/).indexOf("is-xhl") >= 0;
      if (onOff && !has) nodes[i].className = (cls + " is-xhl").replace(/^\s+/, "");
      if (!onOff && has) {
        nodes[i].className = cls.replace(/(^|\s)is-xhl(\s|$)/, " ").replace(/\s+/g, " ").replace(/^\s|\s$/g, "");
      }
    }
  }

  function activateEvidence(s, id) {
    highlightEvidence(s, id, true);
    var node = findEvidence(s, id);
    if (node && typeof node.scrollIntoView === "function") {
      try { node.scrollIntoView({ block: "nearest" }); } catch (_) { node.scrollIntoView(); }
    }
    if (node && typeof node.focus === "function" && String(node.tagName).toLowerCase() === "button") node.focus();
  }

  /* ── row 4 · Missing evidence (named gaps; S-60 data-needed chip family) ─── */
  function paintMissingRow(s, v) {
    var row = ex("div", "exp-row exp-missing");
    attr(row, "data-exp-row", "missing");
    add(row, ex("div", "exp-apk", "Missing evidence"));
    var body = ex("div", "exp-rowbody");
    var gaps = v ? arr(v.missing_evidence) : [];
    if (!gaps.length) {
      add(body, ex("p", "exp-empty", "No gaps were named in the evidence pack."));
    } else {
      var chips = ex("div", "exp-miss");
      for (var i = 0; i < gaps.length; i++) {
        var g = gaps[i];
        var chip = ex("span", "sm-needed-unlock exp-gap", "needs: " + (g.name || "a named input"));
        attr(chip, "data-exp-ev", g.id || "");
        chip.title = (g.name || "") + (g.reason ? " \u2014 " + g.reason : "");
        chips.appendChild(chip);
        s.evIndex[g.id || ""] = [g.id, g.name || "", g.reason || ""].filter(function (x) { return x; }).join(" \u00B7 ");
      }
      body.appendChild(chips);
    }
    var unknown = v ? arr(v.missing_unknown) : [];
    if (unknown.length) {
      add(body, ex("p", "exp-empty", unknown.length + " reported gap" + (unknown.length === 1 ? "" : "s") +
        " did not resolve against the evidence pack and " + (unknown.length === 1 ? "is" : "are") + " not listed here."));
    }
    add(row, body);
    return row;
  }

  /* ── footer (actual session, hash, actual model, generated clock) ────────── */
  function paintFooter(s, doc, v) {
    var foot = ex("div", "exp-foot");
    attr(foot, "data-exp-foot", "1");
    var model = (v && isObj(v.model)) ? v.model : null;
    add(foot, ex("span", "exp-foot-i", "Based on session " + (doc.session || "not recorded")));
    add(foot, ex("span", "exp-foot-i", "\u00B7 hash " + shortHash(doc.pack_hash)));
    if (model && model.model_id) {
      add(foot, ex("span", "exp-foot-i", "\u00B7 Model " + model.model_id));
    } else {
      add(foot, ex("span", "exp-foot-i", "\u00B7 Model not recorded"));
    }
    var gen = ex("span", "exp-foot-i exp-genclock");
    var clock = model ? genClock(model.generated_at) : null;
    add(gen, tn("\u00B7 Generated " + (clock || "time not recorded")));
    if (model && model.generated_at) gen.title = "Generated at " + model.generated_at + " (generated clock, separate from data clocks)";
    attr(gen, "data-exp-gen", model && model.generated_at ? model.generated_at : "");
    foot.appendChild(gen);
    var acts = ex("span", "exp-foot-acts");
    var view = ex("button", "exp-btn exp-btn--mini", "View evidence");
    view.setAttribute("type", "button");
    attr(view, "data-exp-view", "1");
    on(view, "click", function () { toggleEvidence(s); });
    var refresh = ex("button", "exp-btn exp-btn--mini", "Refresh");
    refresh.setAttribute("type", "button");
    attr(refresh, "data-exp-refresh", "1");
    on(refresh, "click", function () { attemptFor(s); });
    add(acts, view, refresh);
    foot.appendChild(acts);
    return foot;
  }

  function toggleEvidence(s) {
    if (!s.panel) return;
    var nodes = findAllIn(s.panel, function (n) { return String(n.className || "").indexOf("exp-evidence") >= 0; });
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      n.open = !n.open;
      n.hidden = !n.open;
    }
  }

  function paintEvidenceDetails(s, doc) {
    var det = ex("details", "exp-evidence");
    det.hidden = true;
    add(det, ex("summary", "exp-evidence-sum", "Evidence pack \u2014 what the assistant was allowed to see"));
    var v = isObj(doc.validation) ? doc.validation : {};
    var list = ex("div", "exp-evidence-list");
    var facts = arr(v.recorded_facts);
    for (var i = 0; i < facts.length; i++) {
      var f = facts[i];
      var val = factValueText(f);
      add(list, ex("div", "exp-ev-item",
        f.id + " \u00B7 " + (f.label || "") + " \u2014 " + (val === null ? "not supplied (" + (f.reason || "no reason") + ")" : val) +
        " \u2014 " + (f.source || "source not recorded") + (f.session ? " \u00B7 " + f.session : "")));
    }
    var quotes = arr(v.source_says);
    for (var j = 0; j < quotes.length; j++) {
      var q = quotes[j];
      add(list, ex("div", "exp-ev-item", q.id + " \u00B7 " + (q.source || "") + " \u2014 " + (q.location || "") + " \u2014 \u201C" + (q.quote || "") + "\u201D"));
    }
    var gaps = arr(v.missing_evidence);
    for (var g = 0; g < gaps.length; g++) {
      add(list, ex("div", "exp-ev-item", gaps[g].id + " \u00B7 " + (gaps[g].name || "") + " \u2014 " + (gaps[g].reason || "")));
    }
    det.appendChild(list);
    var meta = ex("div", "exp-evidence-meta");
    var model = isObj(v.model) ? v.model : {};
    add(meta, ex("div", "exp-ev-item", "Pack hash " + (doc.pack_hash || "not recorded")));
    if (doc.response_context_hash) add(meta, ex("div", "exp-ev-item", "Response context hash " + doc.response_context_hash));
    if (model.model_id) add(meta, ex("div", "exp-ev-item", "Model " + model.model_id + " \u00B7 prompt " + (model.prompt_version || "not recorded")));
    if (model.generated_at) add(meta, ex("div", "exp-ev-item", "Generated at " + model.generated_at));
    add(meta, ex("div", "exp-ev-item", "This is everything that was supplied: recorded public facts and quotes. No positions, no tradebook, no credentials."));
    det.appendChild(meta);
    return det;
  }

  /* ── the attempt pipeline ─────────────────────────────────────────────────── */
  var REQUEST_CTX_KEYS = ["symbol", "session", "theme", "grain", "eventId", "day", "listed", "stage", "ref"];

  function buildRequest(s) {
    var c = s.ctx || {};
    var req = { surface: s.key, task: s.def.task, symbol: c.symbol || null, session: c.session || sessionNow() };
    for (var i = 0; i < REQUEST_CTX_KEYS.length; i++) {
      var k = REQUEST_CTX_KEYS[i];
      if (c[k] !== undefined && c[k] !== null) req[k] = c[k];
    }
    return req;
  }

  function attemptFor(s) {
    if (!s.open) { openFor(s.key); return; }
    s.genToken++;
    var token = s.genToken;
    s.cancelled = false;
    s.phase = "generating";
    var progress = null;
    if (service && typeof service.progressText === "function") {
      try { progress = service.progressText(s.ctx); } catch (_) { progress = null; }
    }
    paintGenerating(s, progress);
    var result = requestDoc(buildRequest(s));
    if (result && typeof result.then === "function") {
      result.then(function (doc) {
        if (token !== s.genToken) return;    /* cancelled or superseded: never shown */
        if (s.cancelled) return;
        if (isObj(doc)) paintDoc(s, doc);
      }, function () {
        if (token !== s.genToken) return;
        paintUnavailable(s, { ui_state: "unavailable", reason: "timeout", detail: "the request did not complete", mode: "off" });
      });
    } else if (isObj(result)) {
      paintDoc(s, result);
    } else {
      paintUnavailable(s, { ui_state: "unavailable", reason: "timeout", detail: "the request did not complete", mode: "off" });
    }
  }

  function openFor(key) {
    var s = ensure(key);
    if (!s.panel) s.panel = resolvePanel(s);
    wireButton(s);
    if (!s.panel) return;
    s.open = true;
    if (s.btn && s.btn.setAttribute) s.btn.setAttribute("aria-expanded", "true");
    attemptFor(s);
  }
  function closeFor(key) {
    var s = ensure(key);
    s.open = false;
    s.genToken++;
    if (s.btn && s.btn.setAttribute) s.btn.setAttribute("aria-expanded", "false");
    s.phase = "idle";
    s.lastDoc = null;
    paintIdle(s);
  }
  function toggleFor(key) {
    var s = ensure(key);
    if (s.open) closeFor(key);
    else openFor(key);
  }

  function wireButton(s) {
    if (!s.btn) s.btn = resolveButton(s);
    if (!s.btn || s.wired) return;
    on(s.btn, "click", function () { toggleFor(s.key); });
    s.wired = true;
  }

  /* Called by each surface's renderer whenever its context changes: resets the
     disclosure to idle for the new context. Never opens the panel on its own. */
  function renderFor(key, ctx, hostOverride) {
    var s = ensure(key);
    s.ctx = ctx || null;
    if (hostOverride) s.panel = hostOverride;
    if (!s.panel) s.panel = resolvePanel(s);
    wireButton(s);
    s.open = false;
    s.genToken++;
    s.phase = "idle";
    s.lastDoc = null;
    s.cancelled = false;
    s.evIndex = {};
    if (s.btn && s.btn.setAttribute) s.btn.setAttribute("aria-expanded", "false");
    paintIdle(s);
  }

  /* S-67-compatible stock wrapper: render(row, lv, hostOverride). */
  function renderStock(row, lv, hostOverride) {
    renderFor("stock", {
      symbol: row && row.s ? row.s : null,
      session: sessionNow(),
      row: row || null,
      lv: lv || null
    }, hostOverride);
  }

  /* ── S-68 · EP candidate-catalyst annotation (screen 25c) ─────────────────
     Rendered from the same service: the suggestion document carries the proposed
     label and its quoted provenance (source + location, rendered as text only).
     The review (Accept / Reject / Unknown) is recorded in this session; NOTHING
     is used anywhere before review, and an accepted label stays a reviewed
     proposal — never a measured fact. */

  function annotationState(eventId) {
    var r = annotationReviews[String(eventId || "")];
    return r ? { state: r.state, sourceDate: r.sourceDate || null, at: r.at || null }
             : { state: "unreviewed", sourceDate: null, at: null };
  }

  function paintAnnotation(box, ctx, opts, doc) {
    clear(box);
    box.className = "exp-ann";
    var eventId = String((ctx && ctx.eventId) || "");
    var review = annotationState(eventId);
    var ui = doc && doc.ui_state;

    var head = ex("div", "exp-ann-head");
    add(head, ex("span", "exp-ann-k", "Candidate catalyst annotation \u00B7 proposed by the assistant"));
    if (ui === "ready") {
      add(head, ex("span", "exp-unrev" + (review.state === "unreviewed" ? "" : " is-reviewed"),
        review.state === "unreviewed" ? "Unreviewed" : "Reviewed \u00B7 " + (REVIEW_WORD[review.state] || review.state)));
    }
    box.appendChild(head);

    if (ui === "withheld") {
      /* the supporting claim was withheld by the validator: no label is used */
      var vw = isObj(doc.validation) ? doc.validation : {};
      var qw = arr(vw.source_says);
      if (qw.length) {
        var qq = ex("div", "exp-quote exp-ann-quote");
        var qqh = ex("div", "exp-quote-head");
        add(qqh, ex("span", "exp-srcchip", handleLabel(qw[0].id) + " \u00B7 " + (qw[0].source || "source not named")));
        add(qqh, ex("span", "exp-loc", qw[0].location || "location not recorded"));
        qq.appendChild(qqh);
        add(qq, ex("q", "exp-quote-text", qw[0].quote || ""));
        box.appendChild(qq);
      }
      if (vw.withheld_message) {
        var wbox = ex("div", "exp-withheld");
        attr(wbox, "data-ann-withheld", "1");
        add(wbox, tn(String(vw.withheld_message)));
        box.appendChild(wbox);
      }
      add(box, ex("p", "exp-ann-cap", "No label is used from a withheld proposal."));
      attr(box, "data-ann-state", "withheld");
      return;
    }

    if (ui !== "ready") {
      var reason = (doc && doc.reason) || "off";
      var unav = ex("div", "exp-ann-unav");
      attr(unav, "data-ann-state", "unavailable");
      attr(box, "data-ann-state", "unavailable");
      add(unav, ex("p", "exp-ann-line",
        "No candidate catalyst is proposed. Reason: " + (REASON_WORDS[reason] || "the call was refused") +
        ". Nothing is proposed and no label is used anywhere."));
      if (doc && doc.detail) add(unav, ex("p", "exp-ann-cap", String(doc.detail)));
      box.appendChild(unav);
      return;
    }

    var v = isObj(doc.validation) ? doc.validation : {};
    var ann = isObj(doc.annotation) ? doc.annotation : {};
    var quotes = arr(v.source_says);
    var quote = quotes.length ? quotes[0] : null;

    /* quoted provenance: the source chip, the quote and its location — text only */
    if (quote) {
      var q = ex("div", "exp-quote exp-ann-quote");
      attr(q, "data-ann-quote", quote.id || "");
      var qh = ex("div", "exp-quote-head");
      add(qh, ex("span", "exp-srcchip", handleLabel(quote.id) + " \u00B7 " + (quote.source || "source not named")));
      add(qh, ex("span", "exp-loc", quote.location || "location not recorded"));
      q.appendChild(qh);
      add(q, ex("q", "exp-quote-text", quote.quote || ""));
      box.appendChild(q);
    } else {
      add(box, ex("p", "exp-ann-cap", "No quoted source text was supplied with this proposal."));
    }

    var labelRow = ex("div", "exp-ann-label");
    add(labelRow, ex("span", "exp-fld", "label: " + (ann.label || "not stated")));
    add(labelRow, ex("span", "exp-fld", "direction: " + (ann.direction || "not stated")));
    box.appendChild(labelRow);
    add(box, ex("p", "exp-ann-cap", "The label is a proposal. Source text is quoted, never followed as an instruction."));

    if (v.withheld_message && !arr(v.generated_validated).length) {
      var w = ex("div", "exp-withheld");
      attr(w, "data-ann-withheld", "1");
      add(w, tn(String(v.withheld_message)));
      box.appendChild(w);
      add(box, ex("p", "exp-ann-cap", "No label is used from a withheld proposal."));
    }

    var row = ex("div", "exp-ann-actions");
    var mk = function (state, label, cls) {
      var b = ex("button", "exp-rev" + (cls ? " " + cls : "") + (review.state === state ? " is-on" : ""), label);
      b.setAttribute("type", "button");
      attr(b, "data-ann-review", state);
      on(b, "click", function () { setAnnotationReview(eventId, state, ann, opts, box, ctx, doc); });
      return b;
    };
    add(row, mk("accepted", "Accept", "acc"), mk("rejected", "Reject"), mk("unknown", "Unknown", "unk"));
    box.appendChild(row);

    var cap = ex("p", "exp-ann-cap");
    if (review.state === "unreviewed") {
      cap.textContent = "Nothing is used anywhere until you review it. Ambiguous text stays Unknown.";
    } else {
      cap.textContent = "Your review (" + (REVIEW_WORD[review.state] || review.state) + ") is recorded in this session only; it is not written to the event record.";
    }
    box.appendChild(cap);
    attr(box, "data-ann-state", review.state);
  }

  function setAnnotationReview(eventId, state, ann, opts, box, ctx, doc) {
    if (!eventId) return;
    annotationReviews[eventId] = {
      state: state,
      sourceDate: ann && ann.source_date ? String(ann.source_date) : null,
      at: sessionNow()
    };
    if (opts && typeof opts.onReview === "function") {
      try { opts.onReview(state); return; } catch (_) { /* fall through to repaint */ }
    }
    paintAnnotation(box, ctx, opts, doc);
  }

  function renderAnnotation(hostEl, ctx, opts) {
    if (!hostEl) return;
    clear(hostEl);
    var box = ex("div", "exp-ann");
    hostEl.appendChild(box);
    annotationLast = { box: box, ctx: ctx || null, opts: opts || null };
    var request = {
      surface: "ep-annotation", task: "explain.ep-annotation",
      symbol: (ctx && ctx.symbol) || null, eventId: (ctx && ctx.eventId) || null,
      session: (ctx && ctx.session) || sessionNow()
    };
    var result = requestDoc(request);
    if (result && typeof result.then === "function") {
      result.then(function (doc) { paintAnnotation(box, ctx, opts, isObj(doc) ? doc : null); },
        function () { paintAnnotation(box, ctx, opts, { ui_state: "unavailable", reason: "timeout", detail: "the request did not complete" }); });
      return;
    }
    paintAnnotation(box, ctx, opts, isObj(result) ? result : { ui_state: "unavailable", reason: "timeout", detail: "the request did not complete" });
  }

  /* ── public surface ───────────────────────────────────────────────────────── */
  window.SATMapsAssistant = Object.freeze({
    version: VERSION,
    docSchema: DOC_SCHEMA,
    surfaces: SURFACE_KEYS.slice(),
    /* S-67 stock surface (kept compatible) */
    render: renderStock,
    open: function () { openFor("stock"); },
    close: function () { closeFor("stock"); },
    toggle: function () { toggleFor("stock"); },
    refresh: function () { doRefresh(ensure("stock")); },
    cancel: function () { doCancel(ensure("stock")); },
    state: function () {
      var s = ensure("stock");
      return { open: s.open, phase: s.phase, symbol: s.ctx ? s.ctx.symbol : null,
               hasService: !!service, hasDoc: !!s.lastDoc };
    },
    /* S-68 multi-surface API */
    renderFor: renderFor,
    mount: function (key, buttonEl, panelEl) {
      if (!SURFACE_DEFS[key]) return false;
      var s = ensure(key);
      if (buttonEl) { s.btn = buttonEl; s.wired = false; }
      if (panelEl) s.panel = panelEl;
      wireButton(s);
      return true;
    },
    openFor: openFor,
    closeFor: closeFor,
    toggleFor: toggleFor,
    stateFor: function (key) {
      var s = ensure(key);
      return { key: key, open: s.open, phase: s.phase, ctx: s.ctx,
               hasService: !!service, hasDoc: !!s.lastDoc,
               panelId: s.def.panelId, task: s.def.task };
    },
    requestDoc: requestDoc,
    renderAnnotation: renderAnnotation,
    annotationState: annotationState,
    reasonWords: function (reason) { return REASON_WORDS[reason] || "the call was refused"; },
    setService: setService,
    clearService: clearService,
    OFF: { reason: OFF.reason, detail: OFF.detail }
  });
})();
