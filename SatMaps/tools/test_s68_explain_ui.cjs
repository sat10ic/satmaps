"use strict";
/* S-68 model + DOM fixtures — the multi-surface Explain disclosure (ui/js/explain.js,
 * window.SATMapsAssistant) and the Screener draft (ui/js/screener_draft.js,
 * window.SATMapsScreenerDraft), rendered against the LABELED per-surface documents
 * built by tools/s68_explain_surfaces.py through the REAL S-65 validator + S-66 gate.
 *
 * Asserts:
 *   - ONE module serves every disclosure surface (stock / theme / IPO / EP / Record /
 *     Lab) through ONE service instance; each surface's request names its task;
 *   - the product OFF path resolves to the S-66 recorded-default refusal on EVERY
 *     surface, with no dummy summary;
 *   - the EP candidate-catalyst annotation renders quoted provenance + the proposed
 *     label + the UNREVIEWED stamp; Accept / Reject / Unknown record the review;
 *     nothing is used before review; a withheld proposal never shows its label;
 *   - the Screener draft is an editable controlled-catalogue tree: unsupported
 *     field / operator / value are refused with reasons; Accept is gated on the
 *     validator; Accept runs the S-38 deterministic evaluator over the rows and the
 *     result equals a direct evaluate() call — and NO evaluation happens before
 *     Accept (the model never runs the scan);
 *   - copy rules: no internal handles / schema tokens / raw reason codes in visible
 *     text; >= 9.5px floor; no timers/network/innerHTML/dynamic code in the modules.
 *
 * Usage: node tools/test_s68_explain_ui.cjs
 * Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(REPO, "ui/js/explain.js"), "utf8");
const DRAFT_SRC = fs.readFileSync(path.join(REPO, "ui/js/screener_draft.js"), "utf8");
const EVAL_SRC = fs.readFileSync(path.join(REPO, "ui/js/screener_eval.js"), "utf8");
const NEEDED_SRC = fs.readFileSync(path.join(REPO, "ui/js/needed.js"), "utf8");
const SHELL = fs.readFileSync(path.join(REPO, "ui/html/shell.html"), "utf8");
const APPJS = fs.readFileSync(path.join(REPO, "ui/js/app.js"), "utf8");
const LABJS = fs.readFileSync(path.join(REPO, "ui/js/lab.js"), "utf8");
const EXPLOREJS = fs.readFileSync(path.join(REPO, "ui/js/explore.js"), "utf8");
const BUILD = fs.readFileSync(path.join(REPO, "build_theme_matrix.py"), "utf8");
const CSS = fs.readFileSync(path.join(REPO, "ui/css/explain.css"), "utf8");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools/s68_surface_docs.json"), "utf8"));

let passed = 0, failed = 0;
const fails = [];
function check(name, ok, detail) {
  if (ok) { passed++; process.stdout.write("PASS " + name + "\n"); }
  else { failed++; fails.push(name + (detail !== undefined ? " :: " + JSON.stringify(detail) : "")); process.stdout.write("FAIL " + name + (detail !== undefined ? " :: " + JSON.stringify(detail) : "") + "\n"); }
}

/* ── minimal DOM stub (appendChild-built; multiple listeners per type) ─────── */
class El {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.className = ""; this.children = []; this._text = "";
    this.style = {}; this.attrs = {}; this.title = ""; this.disabled = false;
    this.hidden = false; this.open = false; this.type = ""; this._id = "";
    this.listeners = {}; this.focused = false; this.scrolled = 0; this.isText = false;
    this.value = "";
  }
  set id(v) { this._id = String(v); this.attrs["id"] = String(v); }
  get id() { return this._id; }
  appendChild(c) { this.children.push(c); c.parent = this; c.parentNode = this; return c; }
  get lastChild() { return this.children[this.children.length - 1]; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "class") this.className = String(v); if (k === "id") this._id = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent || "").join(" "); }
  scrollIntoView() { this.scrolled++; }
  focus() { this.focused = true; }
}

function makeSandbox() {
  const ids = {};
  const mk = (id, tag, hidden) => { const e = new El(tag || "div"); e.id = id; e.hidden = !!hidden; ids[id] = e; return e; };
  const panels = {
    stock: mk("d-explain-panel", "div", true), theme: mk("td-explain-panel", "div", true),
    ipo: mk("ipo-explain-panel", "div", true), ep: mk("ep-explain-panel", "div", true),
    record: mk("tr-explain-panel", "div", true), lab: mk("lab-explain-panel", "div", true),
  };
  const buttons = {
    stock: mk("d-explain-open", "button"), theme: mk("td-explain-open", "button"),
    ipo: mk("ipo-explain-open", "button"), ep: mk("ep-explain-open", "button"),
    record: mk("tr-explain-open", "button"), lab: mk("lab-explain-open", "button"),
  };
  const document = {
    readyState: "complete",
    createElement: (t) => new El(t),
    createElementNS: (ns, t) => new El(t),
    createTextNode: (t) => { const n = new El("#text"); n.isText = true; n._text = String(t); return n; },
    getElementById: (id) => (Object.prototype.hasOwnProperty.call(ids, id) ? ids[id] : null),
    addEventListener: () => {},
  };
  const sandbox = { document, window: {}, console, DATA: { session: FIX.session }, allActiveRows: () => [] };
  sandbox.window.document = document;
  vm.runInNewContext(SRC, sandbox);
  vm.runInNewContext(NEEDED_SRC, sandbox);
  vm.runInNewContext(EVAL_SRC, sandbox);
  vm.runInNewContext(DRAFT_SRC, sandbox);
  return { api: sandbox.window.SATMapsAssistant, draft: sandbox.window.SATMapsScreenerDraft,
           ev: sandbox.window.SATMAPS_SCREENER_EVAL, sandbox, panels, buttons };
}

/* ── walkers + helpers ─────────────────────────────────────────────────────── */
function findAll(node, pred, out) {
  out = out || [];
  if (!node || typeof node !== "object") return out;
  if (pred(node)) out.push(node);
  (node.children || []).forEach((c) => findAll(c, pred, out));
  return out;
}
const hasCls = (n, cls) => String(n.className || "").split(/\s+/).indexOf(cls) >= 0;
const byClass = (root, cls) => findAll(root, (n) => hasCls(n, cls));
const byAttr = (root, k, v) => findAll(root, (n) => n.getAttribute && n.getAttribute(k) === v);
const byTag = (root, t) => findAll(root, (n) => n.tagName === t.toUpperCase());
const fire = (el, type, ev) => { (el.listeners[type] || []).forEach((fn) => fn(ev || {})); };
const norm = (s) => String(s || "").replace(/\s+/g, "");
function visibleText(node, skipClasses) {
  if (!node || typeof node !== "object") return "";
  if (node.isText) return node._text;
  const cls = String(node.className || "");
  if (skipClasses && cls.split(/\s+/).some((c) => skipClasses.indexOf(c) >= 0)) return "";
  let t = node._text || "";
  (node.children || []).forEach((c) => { t += " " + visibleText(c, skipClasses); });
  return t;
}
const deepCopy = (x) => JSON.parse(JSON.stringify(x));
const DOCS = FIX.docs;
const EXP = FIX.expect;
function serviceFor(task, opts) {
  const doc = DOCS[task] || DOCS["off"];
  return {
    label: doc.label || null,
    resolve: (req) => {
      const o = opts || {};
      if (o.record) o.record.push(req);
      if (o.mutate) return o.mutate(req, deepCopy(doc));
      return deepCopy(doc);
    },
    progressText: () => null,
  };
}

const mod = makeSandbox();
const api = mod.api;
const draft = mod.draft;
const SURFACES = ["stock", "theme", "ipo", "ep", "record", "lab"];
const SURFACE_TASK = { stock: "explain.stock", theme: "explain.theme", ipo: "explain.ipo",
  ep: "explain.ep", record: "explain.record", lab: "explain.lab" };
const panelFor = (k) => mod.panels[k];
const panelText = (k) => visibleText(panelFor(k), ["exp-evidence"]);

/* ═══ 0 · module surface, wiring, reuse ══════════════════════════════════════ */
check("module registers window.SATMapsAssistant with version s68-1.0", !!api && api.version === "s68-1.0");
check("S-67 base API kept: render / open / close / toggle / refresh / cancel / setService / state",
  ["render", "open", "close", "toggle", "refresh", "cancel", "setService", "clearService", "state"]
    .every((k) => typeof api[k] === "function"));
check("S-68 API: renderFor / mount / openFor / closeFor / toggleFor / stateFor / requestDoc / renderAnnotation / annotationState / reasonWords",
  ["renderFor", "mount", "openFor", "closeFor", "toggleFor", "stateFor", "requestDoc", "renderAnnotation", "annotationState", "reasonWords"]
    .every((k) => typeof api[k] === "function"));
check("six disclosure surfaces are served by the ONE module", Array.isArray(api.surfaces)
  && SURFACES.every((k) => api.surfaces.indexOf(k) >= 0) && api.surfaces.length === 6);
check("reuse: explain.js defines none of the S-65 validator functions (no fork)",
  !/function\s+(validate_response|validate_claim|pack_core_hash|scan_banned|scan_executable|extract_numeric_tokens)\s*\(/.test(SRC));
check("reuse: explain.js contains no timers or animation calls",
  !/setInterval|setTimeout|requestAnimationFrame|animate\(/.test(SRC));
check("no network in explain.js or screener_draft.js",
  !/fetch\s*\(|XMLHttpRequest|WebSocket/.test(SRC) && !/fetch\s*\(|XMLHttpRequest|WebSocket/.test(DRAFT_SRC));
check("no innerHTML / dynamic code in screener_draft.js",
  !/\.innerHTML\s*=/.test(DRAFT_SRC) && !/[^A-Za-z0-9_.]eval\s*\(/.test(DRAFT_SRC) && !/new Function/.test(DRAFT_SRC));
check("shell.html wires the theme drawer entry (#td-explain-open -> #td-explain-panel)",
  /id="td-explain-open"[^>]*aria-controls="td-explain-panel"/.test(SHELL) && /id="td-explain-panel"[^>]*hidden/.test(SHELL));
check("shell.html wires the Record entry (#tr-explain-open -> #tr-explain-panel)",
  /id="tr-explain-open"[^>]*aria-controls="tr-explain-panel"/.test(SHELL) && /id="tr-explain-panel"[^>]*hidden/.test(SHELL));
check("shell.html keeps the stock entry (#d-explain-open -> #d-explain-panel)",
  /id="d-explain-open"[^>]*aria-controls="d-explain-panel"/.test(SHELL) && /id="d-explain-panel"[^>]*hidden/.test(SHELL));
check("app.js resets the stock disclosure for the opened symbol (S-67 pattern kept)",
  /window\.SATMapsAssistant\s*&&\s*typeof\s+window\.SATMapsAssistant\.render\s*===\s*"function"/.test(APPJS));
check("app.js wires the theme drawer through renderFor(\"theme\")",
  /renderFor\(\s*"theme"/.test(APPJS));
check("app.js wires the Record screen through renderFor(\"record\")",
  /renderFor\(\s*"record"/.test(APPJS));
check("lab.js mounts the ipo / ep / lab explain slots through the ONE module",
  /labExplainSlot\(\s*"ipo"/.test(LABJS) && /labExplainSlot\(\s*"ep"/.test(LABJS) && /labExplainSlot\(\s*"lab"/.test(LABJS)
  && /SATMapsAssistant\.mount\(/.test(LABJS));
check("lab.js renders the annotation through the ONE module and gates the checklist on the RECORDED review",
  /SATMapsAssistant\.renderAnnotation\(/.test(LABJS) && /epCauseChecklistModel\(row, epReviewState\(row\)\)/.test(LABJS));
check("lab.js keeps the 25c review rule visible",
  LABJS.indexOf("Only your Accept can mark a row Known, and only with a dated primary source.") >= 0);
check("explore.js offers the Ctrl-K Explain shortcut and mounts the draft on the Screener screen",
  /"Explain "\s*\+\s*topSym/.test(EXPLOREJS) && /SATMapsScreenerDraft\.mount\(host\)/.test(EXPLOREJS)
  && /SATMapsAssistant\.open\(\)/.test(EXPLOREJS));
check("build_theme_matrix.py embeds screener_draft.js after screener.js",
  BUILD.indexOf("screener_draft.js") >= 0 && BUILD.indexOf("{screener_draft_js}") >= 0);
check("CSS floor: every exp-/sd- font size is >= 9.5px",
  (() => {
    const sizes = [];
    const re = /font:\s*(?:[^;]*?)(\d+(?:\.\d+)?)px/g;
    let m;
    while ((m = re.exec(CSS)) !== null) sizes.push(Number(m[1]));
    const re2 = /font-size:\s*(\d+(?:\.\d+)?)px/g;
    while ((m = re2.exec(CSS)) !== null) sizes.push(Number(m[1]));
    return sizes.length > 20 && sizes.every((s) => s >= 9.5);
  })());

/* ═══ 1 · the OFF product path on EVERY surface (no service, no dummy) ══════ */
SURFACES.forEach((k) => {
  api.renderFor(k, { symbol: "AARTIPHARM", session: FIX.session });
  api.openFor(k);
  const p = panelFor(k);
  check("OFF[" + k + "]: the entry opens the recorded-default refusal (off) with no dummy summary",
    p.hidden === false && p.getAttribute("data-exp-state") === "unavailable"
    && p.getAttribute("data-exp-mode") === "off"
    && byClass(p, "exp-claim").length === 0
    && norm(visibleText(p)).indexOf(norm("assistant off (default); nothing runs")) >= 0);
  api.closeFor(k);
  check("OFF[" + k + "]: closing returns the surface to idle (panel hidden)",
    p.hidden === true && mod.buttons[k].getAttribute("aria-expanded") === "false");
});
check("OFF detail equals the gate's own decision", api.OFF.reason === FIX.default_off.reason && api.OFF.detail === FIX.default_off.detail);

/* ═══ 2 · ONE service, per-surface tasks ════════════════════════════════════ */
const seen = [];
api.setService({
  label: FIX.label,
  resolve: (req) => { seen.push(req.task + "|" + req.surface); return deepCopy(DOCS[req.task] || DOCS["off"]); },
  progressText: () => null,
});
SURFACES.forEach((k) => {
  api.renderFor(k, { symbol: "AARTIPHARM", theme: "Telecom - Infrastructure", eventId: FIX.ep_event_id, day: "2026-10-01", session: FIX.session });
  api.openFor(k);
});
check("ONE service answers every surface; each request names its own task (no forks)",
  seen.length === 6 && SURFACES.every((k) => seen.indexOf(SURFACE_TASK[k] + "|" + k) >= 0), seen);
check("setService is module-wide (stateFor reports hasService for every surface)",
  SURFACES.every((k) => api.stateFor(k).hasService === true && api.stateFor(k).task === SURFACE_TASK[k]));

/* ═══ 3 · every surface renders its own labeled document ════════════════════ */
SURFACES.forEach((k) => {
  const p = panelFor(k);
  const exp = EXP[SURFACE_TASK[k]];
  const vtexts = exp.validated_texts || [];
  const allClaims = byClass(p, "exp-claim").map((c) => norm(visibleText(c, ["exp-ev"])));
  check("ready[" + k + "]: four ordered rows (facts / source / generated / missing)",
    byAttr(p, "data-exp-row", "facts").length === 1 && byAttr(p, "data-exp-row", "source").length === 1
    && byAttr(p, "data-exp-row", "generated").length === 1 && byAttr(p, "data-exp-row", "missing").length === 1);
  check("ready[" + k + "]: every validated claim renders exactly (validator text)",
    vtexts.every((t) => allClaims.indexOf(norm(t)) >= 0), vtexts.slice(0, 2));
  check("ready[" + k + "]: the generated block is hatched + stamped GENERATED TEXT (non-action)",
    byClass(p, "exp-gen").length === 1 && norm(visibleText(byClass(p, "exp-gen")[0])).indexOf(norm("Generated text")) >= 0
    && byTag(byClass(p, "exp-gen")[0], "a").length === 0 && byTag(byClass(p, "exp-gen")[0], "input").length === 0);
  check("ready[" + k + "]: footer carries session, hash, model and the generated clock",
    byAttr(p, "data-exp-foot", "1").length === 1
    && norm(visibleText(byAttr(p, "data-exp-foot", "1")[0])).indexOf(norm("Based on session " + FIX.session)) >= 0
    && norm(visibleText(byAttr(p, "data-exp-foot", "1")[0])).indexOf(norm("Generated")) >= 0);
});
api.clearService();

/* ═══ 4 · withheld never echoes; stale never current ════════════════════════ */
api.setService(serviceFor("explain.lab-withheld"));
api.renderFor("lab", { session: FIX.session }); api.openFor("lab");
{
  const p = panelFor("lab");
  const t = norm(visibleText(p));
  check("lab-withheld: the count line renders and the misstated number never appears",
    t.indexOf(norm("1 claim withheld: stated number did not match the data")) >= 0
    && t.indexOf(norm("passed with")) < 0 && t.indexOf(norm("median of 0.9")) < 0);
  check("lab-withheld: the frozen verdict fact still renders (NOT SAFE stays)",
    t.indexOf(norm("NOT SAFE")) >= 0);
}
api.closeFor("lab");
api.setService(serviceFor("explain.lab"));
api.renderFor("lab", { session: FIX.session }); api.openFor("lab");
check("lab ready: the frozen verdict and interval facts render; a second surface can reuse the same service",
  norm(visibleText(panelFor("lab"))).indexOf(norm("NOT SAFE")) >= 0);
api.clearService();

/* ═══ 5 · copy scan across every surface document ══════════════════════════ */
{
  const handles = ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "S1", "M1", "M2"];
  let copyViolations = [];
  SURFACES.forEach((k) => {
    api.setService(serviceFor(SURFACE_TASK[k]));
    api.renderFor(k, { session: FIX.session }); api.openFor(k);
    const t = panelText(k);
    const n = norm(t);
    FIX.forbidden_scan.forEach((bad) => { if (n.indexOf(norm(bad)) >= 0) copyViolations.push(k + ":" + bad); });
    handles.forEach((h) => {
      if (new RegExp("(^|[^A-Za-z0-9])" + h + "([^0-9]|$)").test(t)) copyViolations.push(k + ":handle-" + h);
    });
  });
  check("copy scan: no internal handles / schema tokens / raw reason codes in any surface's visible text",
    copyViolations.length === 0, copyViolations.slice(0, 8));
  api.clearService();
}

/* ═══ 6 · EP annotation: provenance, UNREVIEWED, no use before review ═══════ */
{
  const host = new El("div");
  const reviews = [];
  api.setService(serviceFor("explain.ep-annotation"));
  check("annotation: unreviewed before any review (module state)",
    api.annotationState(FIX.ep_event_id).state === "unreviewed");
  api.renderAnnotation(host, { symbol: FIX.ipo_symbol, eventId: FIX.ep_event_id, session: FIX.session },
    { onReview: (s) => reviews.push(s) });
  const t = norm(visibleText(host));
  const annDoc = DOCS["explain.ep-annotation"];
  const quote = annDoc.validation.source_says[0];
  check("annotation: the quoted provenance renders (source chip + quote + location, as text)",
    t.indexOf(norm(quote.quote)) >= 0 && t.indexOf(norm(quote.location)) >= 0
    && byClass(host, "exp-quote-text").length === 1);
  check("annotation: the proposed label + direction render, with the UNREVIEWED stamp",
    t.indexOf(norm("label: Earnings result")) >= 0 && t.indexOf(norm("direction: not stated")) >= 0
    && byClass(host, "exp-unrev").length === 1 && norm(visibleText(byClass(host, "exp-unrev")[0])) === norm("Unreviewed"));
  check("annotation: Accept / Reject / Unknown are offered with the review caption",
    byAttr(host, "data-ann-review", "accepted").length === 1 && byAttr(host, "data-ann-review", "rejected").length === 1
    && byAttr(host, "data-ann-review", "unknown").length === 1
    && t.indexOf(norm("Nothing is used anywhere until you review it. Ambiguous text stays Unknown.")) >= 0);
  check("annotation: the label is marked a proposal, not a fact",
    t.indexOf(norm("The label is a proposal. Source text is quoted, never followed as an instruction.")) >= 0);
  fire(byAttr(host, "data-ann-review", "accepted")[0], "click");
  check("annotation: Accept records the review (session state + onReview callback)",
    api.annotationState(FIX.ep_event_id).state === "accepted"
    && api.annotationState(FIX.ep_event_id).sourceDate === (annDoc.annotation.source_date || null)
    && reviews.length === 1 && reviews[0] === "accepted");
  fire(byAttr(host, "data-ann-review", "rejected")[0], "click");
  check("annotation: Reject re-records the review (session-only; nothing written elsewhere)",
    api.annotationState(FIX.ep_event_id).state === "rejected" && reviews.length === 2 && reviews[1] === "rejected");
  fire(byAttr(host, "data-ann-review", "unknown")[0], "click");
  check("annotation: Unknown keeps the ambiguous text unknown",
    api.annotationState(FIX.ep_event_id).state === "unknown");

  /* withheld proposal: no label is used anywhere */
  const host2 = new El("div");
  api.setService(serviceFor("explain.ep-annotation-withheld"));
  api.renderAnnotation(host2, { symbol: FIX.ipo_symbol, eventId: "EP:WITHHELD:TEST", session: FIX.session }, {});
  const t2 = norm(visibleText(host2));
  check("annotation-withheld: the count line renders and the label is never shown",
    t2.indexOf(norm("1 claim withheld: cited evidence was not found")) >= 0
    && t2.indexOf(norm("Earnings result")) < 0
    && t2.indexOf(norm("No label is used from a withheld proposal.")) >= 0
    && byAttr(host2, "data-ann-state", "withheld").length === 1);
  api.clearService();

  /* OFF product path for the annotation */
  const host3 = new El("div");
  api.renderAnnotation(host3, { symbol: "MIRCELECTR", eventId: "EP:OFF:TEST", session: FIX.session }, {});
  const t3 = norm(visibleText(host3));
  check("annotation OFF: no proposal, named reason, nothing used",
    t3.indexOf(norm("No candidate catalyst is proposed.")) >= 0
    && t3.indexOf(norm("assistant off (default); nothing runs")) >= 0
    && t3.indexOf(norm("Earnings result")) < 0);
}

/* ═══ 7 · Screener draft: catalogue validation (refusals) ═══════════════════ */
{
  check("draft: the controlled catalogue exposes real payload fields + operators",
    Array.isArray(draft.FIELDS) && draft.FIELDS.length >= 6
    && draft.FIELDS.every((f) => typeof f.key === "string" && typeof f.min === "number" && typeof f.max === "number")
    && ["<=", ">=", "<", ">", "between"].every((op) => draft.OPERATORS.some((o) => o.key === op)));
  check("draft: unsupported FIELD refused with a plain reason",
    draft.validateChip({ field: "momentum_quality", op: ">", v1: "0.7" }).ok === false
    && /Unknown field/.test(draft.validateChip({ field: "momentum_quality", op: ">", v1: "0.7" }).why));
  check("draft: unsupported OPERATOR refused with a plain reason",
    draft.validateChip({ field: "rvol20", op: "~=", v1: "1.2" }).ok === false
    && /Operator is not in the controlled catalogue/.test(draft.validateChip({ field: "rvol20", op: "~=", v1: "1.2" }).why));
  check("draft: non-numeric VALUE refused with a plain reason",
    draft.validateChip({ field: "rvol20", op: ">=", v1: "abc" }).ok === false
    && /Value must be a number/.test(draft.validateChip({ field: "rvol20", op: ">=", v1: "abc" }).why));
  check("draft: out-of-range VALUE refused with the recorded range named",
    draft.validateChip({ field: "rs63Pctile", op: ">=", v1: "180" }).ok === false
    && /outside the recorded range 0 to 100/.test(draft.validateChip({ field: "rs63Pctile", op: ">=", v1: "180" }).why));
  check("draft: an inverted 'between' range refused",
    draft.validateChip({ field: "atrp20", op: "between", v1: "5", v2: "1" }).ok === false
    && /Range start must not be above range end/.test(draft.validateChip({ field: "atrp20", op: "between", v1: "5", v2: "1" }).why));
  check("draft: a valid chip passes with the catalogue reason",
    draft.validateChip({ field: "rvol20", op: ">=", v1: "1.2" }).ok === true
    && /In catalogue/.test(draft.validateChip({ field: "rvol20", op: ">=", v1: "1.2" }).why));
}

/* ═══ 8 · Screener draft: the flow (mount -> draft -> edit -> Accept) ═══════ */
{
  const rows = [];
  for (let i = 0; i < 40; i++) {
    rows.push({ s: "SYM" + i, rvol20: 0.5 + (i % 10) * 0.2, atrp20: 1 + (i % 7),
      rs63Pctile: (i * 7) % 100, adr20: 2 + (i % 5), c: (i % 9) - 4, c63: i - 20,
      adtvCr: i * 3, distHi: i % 30 });
  }
  mod.sandbox.allActiveRows = () => rows;
  mod.sandbox.window.allActiveRows = () => rows;
  /* spy on the deterministic evaluator: record every evaluate() call */
  const evalCalls = [];
  const realEval = mod.ev;
  const spy = { VERSION: realEval.VERSION, evaluate: (t, r) => { evalCalls.push(deepCopy(t)); return realEval.evaluate(t, r); },
    evalNode: realEval.evalNode, evalExpr: realEval.evalExpr, sortRows: realEval.sortRows };
  mod.sandbox.window.SATMAPS_SCREENER_EVAL = spy;

  const host = new El("div");
  draft.mount(host);
  check("draft mount: the editable tree + Accept render; an empty tree cannot be accepted",
    byAttr(host, "data-sd-tree", "1").length === 1
    && byClass(host, "sd-accept").length === 1 && byClass(host, "sd-accept")[0].disabled === true
    && norm(visibleText(host)).indexOf(norm("No condition yet")) >= 0);
  check("draft mount: the controlled catalogue card lists the allowed fields and operators",
    byClass(host, "sd-fldchip").length >= draft.FIELDS.length + draft.OPERATORS.length);
  check("draft mount: the Data needed block renders with 'Scan not run' before any accept",
    byClass(host, "sm-needed").length >= 1 && norm(visibleText(host)).indexOf(norm("Scan not run")) >= 0
    && norm(visibleText(host)).indexOf(norm("A rule is drafted but not accepted")) < 0);
  check("draft mount: no evaluation happened at mount (nothing to evaluate)", evalCalls.length === 0);

  /* the model proposes a tree (same service) — one chip outside the catalogue */
  mod.sandbox.window.SATMapsAssistant.setService(serviceFor("explain.screener-draft"));
  fire(byAttr(host, "id", "sd-draft-btn")[0], "click");
  const st1 = draft._state();
  check("draft: the assistant proposal loads as chips, marked unreviewed (non-actionable)",
    st1.tree.length === 4 && st1.tree.every((c) => c.origin === "assistant")
    && byClass(host, "sd-unrev").length === 1 && norm(visibleText(byClass(host, "sd-unrev")[0])) === norm("Unreviewed")
    && byClass(host, "sd-rule").filter((r) => hasCls(r, "is-proposed")).length === 4);
  check("draft: the validator flags exactly the one chip outside the catalogue (red cross + reason)",
    byAttr(host, "data-sd-ok", "0").length === 1 && byAttr(host, "data-sd-ok", "1").length === 3
    && norm(visibleText(host)).indexOf(norm("Unknown field: not in the controlled catalogue")) >= 0
    /* V1-C CHANGE (2026-10-07, amateur-comprehension pass): the tree head no longer
       chains "Rule tree · editable · validator found 1 problem". Same facts, now
       sentences, and "validator" became "the check". Expectation updated only. */
    && norm(visibleText(host)).indexOf(norm("Your rule, in order. Every part below is editable. The check found 1 problem.")) >= 0);
  check("draft: Accept is OFF while a chip fails the validator",
    byClass(host, "sd-accept")[0].disabled === true
    && norm(visibleText(host)).indexOf(norm("Accept is off until every chip passes the validator")) >= 0);
  check("draft: the model did NOT run a scan — no evaluate() call after the proposal", evalCalls.length === 0);

  /* the user edits the bad chip in place (field select) -> becomes valid */
  const badChip = byAttr(host, "data-sd-chip", "3")[0];
  const fieldSel = byTag(badChip, "select")[0];
  fieldSel.value = "atrp20";
  fire(fieldSel, "change");
  const st2 = draft._state();
  check("draft: editing a chip re-validates it and marks it as edited by you",
    st2.tree[3].field === "atrp20" && st2.tree[3].origin === "edited"
    && norm(visibleText(host)).indexOf(norm("Edited by you")) >= 0);
  const valInput = byTag(byAttr(host, "data-sd-chip", "3")[0], "input")[0];
  valInput.value = "4";
  fire(valInput, "input");
  check("draft: the tree is fully valid now; Accept becomes available",
    draft.validateTree(draft._state().tree).ok === true && byClass(host, "sd-accept")[0].disabled === false);

  /* Accept -> the deterministic evaluator runs over the rows */
  fire(byClass(host, "sd-accept")[0], "click");
  const st3 = draft._state();
  check("draft: Accept runs the S-38 deterministic evaluator (exactly one call, compiled tree)",
    st3.accepted === true && evalCalls.length === 1
    && JSON.stringify(evalCalls[0]) === JSON.stringify(draft.compile(st3.tree)));
  const direct = realEval.evaluate(draft.compile(st3.tree), rows);
  check("draft: the rendered counts equal a direct evaluate() call over the same rows (no model scan)",
    st3.results && st3.results.ok && JSON.stringify(st3.results.counts) === JSON.stringify(direct.counts)
    && norm(visibleText(host)).indexOf(norm("matched " + direct.counts.matched)) >= 0
    && norm(visibleText(host)).indexOf(norm("evaluated " + direct.counts.evaluated + " of " + direct.counts.total)) >= 0);
  check("draft: the result names the exact evaluator and denies the model ran the scan",
    norm(visibleText(host)).indexOf(norm("The assistant did not run this scan")) >= 0
    && norm(visibleText(host)).indexOf(norm("window.SATMAPS_SCREENER_EVAL")) >= 0);
  check("draft: after Accept the needed block is gone and the Accepted stamp shows",
    byClass(host, "sm-needed").length === 0 && byClass(host, "sd-unrev").length === 1
    && norm(visibleText(byClass(host, "sd-unrev")[0])) === norm("Accepted"));

  /* between compiles to two deterministic leaves */
  const compiled = draft.compile([{ field: "atrp20", op: "between", v1: "1", v2: "4", origin: "manual" }]);
  check("draft: 'between' compiles to the evaluator's two ordered leaves (no new evaluator code)",
    compiled && compiled.children.length === 2 && compiled.children[0].op === ">="
    && compiled.children[1].op === "<=");
  check("draft: only ONE evaluate call site exists in the module source (accept-only path)",
    (DRAFT_SRC.replace(/\/\*[\s\S]*?\*\//g, "").match(/\.evaluate\(/g) || []).length === 1);

  /* OFF product path: no service -> refusal, manual building still works */
  mod.sandbox.window.SATMapsAssistant.clearService();
  const host4 = new El("div");
  draft.mount(host4);
  fire(byAttr(host4, "id", "sd-draft-btn")[0], "click");
  check("draft OFF: no proposal is made; the refusal names the reason and the manual path stays",
    norm(visibleText(host4)).indexOf(norm("No draft is proposed: the assistant is off")) >= 0
    && norm(visibleText(host4)).indexOf(norm("Build the rule by hand below")) >= 0);
  fire(byAttr(host4, "id", "sd-add")[0], "click");
  const chip0 = byAttr(host4, "data-sd-chip", "0")[0];
  const v0 = byTag(chip0, "input")[0];
  v0.value = "50";
  fire(v0, "input");
  fire(byClass(host4, "sd-accept")[0], "click");
  check("draft OFF: a hand-built valid rule still Accepts and evaluates (tool complete without the model)",
    draft._state().accepted === true && evalCalls.length === 2);
  check("draft: 'Add condition' starts invalid until a value is entered (never a guessed value)",
    (() => {
      const host5 = new El("div");
      draft.mount(host5);
      fire(byAttr(host5, "id", "sd-add")[0], "click");
      const c = draft._state().tree[0];
      return draft.validateChip(c).ok === false && /Value must be a number/.test(draft.validateChip(c).why);
    })());
}

console.log("");
console.log("RECEIPT: " + passed + " passed, " + failed + " failed");
if (fails.length) fails.forEach((f) => console.log("  FAILED: " + f));
process.exit(failed ? 1 : 0);
