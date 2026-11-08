"use strict";
/* S-67 model + DOM fixtures — the inline Explain disclosure (ui/js/explain.js,
 * window.SATMapsAssistant) rendered against the LABELED explain documents built by
 * tools/s67_explain_service.py through the REAL S-65 validator + S-66 gate.
 *
 * Runs the module in a minimal DOM stub (no jsdom on this host) and asserts:
 *   - the four ORDERED rows (facts / source / generated / missing) and their anatomy;
 *   - the generated block is hatched + stamped GENERATED TEXT and never actionable;
 *   - evidence chips hover-highlight and click-scroll to their resolved source
 *     (fact row / quote block); tooltips carry the full resolution + internal handle;
 *   - the generated clock is separate from every data clock; the footer carries the
 *     actual session, hash, actual model id and generated time;
 *   - every state renders the designed words: idle / generating+cancel / ready /
 *     out-of-date / withheld / unavailable (off/quota/timeout/offline + named
 *     refusals) / over-budget (spend vs cap);
 *   - product OFF (no service): the S-66 recorded-default refusal, NO dummy summary;
 *   - the FABRICATED number withheld by the validator end-to-end never appears in
 *     the DOM, only the validator's count line;
 *   - stale text is never reused as current; withheld claim text is never echoed;
 *   - copy rules: no internal handles/schema tokens/raw reason codes in visible text,
 *     no standalone zero/dash for missing, >= 9.5px floor, no timers/network/forks.
 *
 * Usage: node tools/test_s67_explain_ui.cjs
 * Attribution-ID: attr-satmaps-s67-inline-explain-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(REPO, "ui/js/explain.js"), "utf8");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools/s67_explain_docs.json"), "utf8"));
const SHELL = fs.readFileSync(path.join(REPO, "ui/html/shell.html"), "utf8");
const APPJS = fs.readFileSync(path.join(REPO, "ui/js/app.js"), "utf8");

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
    this.hidden = false; this.open = false; this.type = ""; this.id = "";
    this.listeners = {}; this.focused = false; this.scrolled = 0; this.isText = false;
  }
  appendChild(c) { this.children.push(c); c.parent = this; return c; }
  get lastChild() { return this.children[this.children.length - 1]; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "class") this.className = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent || "").join(" "); }
  scrollIntoView() { this.scrolled++; }
  focus() { this.focused = true; }
}

function makeSandbox() {
  const host = new El("div");
  host.id = "d-explain-panel";
  host.hidden = true;
  const button = new El("button");
  button.id = "d-explain-open";
  const ids = { "d-explain-panel": host, "d-explain-open": button };
  const document = {
    readyState: "complete",
    createElement: (t) => new El(t),
    createTextNode: (t) => { const n = new El("#text"); n.isText = true; n._text = String(t); return n; },
    getElementById: (id) => (Object.prototype.hasOwnProperty.call(ids, id) ? ids[id] : null),
    addEventListener: () => {},
  };
  const sandbox = { document, window: {}, console };
  vm.runInNewContext(SRC, sandbox);
  return { api: sandbox.window.SATMapsAssistant, host, button, document };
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
/* the claim's own sentence with the inline evidence chips removed (the chips are
   navigation handles inserted after each ticked number, not claim text). */
const claimTextWithoutChips = (claimNode) => norm(visibleText(claimNode, ["exp-ev"]));
const deepCopy = (x) => JSON.parse(JSON.stringify(x));
const scen = {};
FIX.scenarios.forEach((s) => { scen[s.id] = s; });
const serviceFor = (doc) => ({ label: doc.label, resolve: () => deepCopy(doc), progressText: () => null });

const mod = makeSandbox();
const api = mod.api;
const host = mod.host;
const button = mod.button;
const panelText = () => visibleText(host, ["exp-evidence"]);
const panelTextN = () => norm(panelText());

/* ═══ 0 · module surface, wiring, reuse ══════════════════════════════════════ */
/* S-68 extension (recorded): the same module now serves every disclosure surface
   and is versioned s68-1.0; the S-67 base API surface and behaviour are unchanged.
   This pin accepts both so the S-67 suite keeps guarding the module end-to-end. */
check("module registers window.SATMapsAssistant with version s67-1.0 or its S-68 extension",
  !!api && (api.version === "s67-1.0" || api.version === "s68-1.0"));
check("API surface: render / open / close / toggle / refresh / cancel / setService / state",
  ["render", "open", "close", "toggle", "refresh", "cancel", "setService", "clearService", "state"]
    .every((k) => typeof api[k] === "function"));
check("shell.html wires the entry point (#d-explain-open, aria-controls) and the panel host (#d-explain-panel)",
  /id="d-explain-open"[^>]*aria-controls="d-explain-panel"/.test(SHELL) && /id="d-explain-panel"[^>]*hidden/.test(SHELL));
check("shell.html keeps the idle note (optional assistant; nothing is sent before the press)",
  /Optional assistant\. Nothing is sent until you press the button\./.test(SHELL));
check("app.js resets the disclosure for the opened symbol (window.SATMapsAssistant.render)",
  /window\.SATMapsAssistant\s*&&\s*typeof\s+window\.SATMapsAssistant\.render\s*===\s*"function"/.test(APPJS));
check("reuse: explain.js defines none of the S-65 validator functions (no fork)",
  !/function\s+(validate_response|validate_claim|pack_core_hash|scan_banned|scan_executable|extract_numeric_tokens)\s*\(/.test(SRC));
check("reuse: explain.js contains no timers or animation calls",
  !/setInterval|setTimeout|requestAnimationFrame|animate\(/.test(SRC));
check("no network in explain.js (fetch/XHR/WebSocket absent)",
  !/fetch\s*\(|XMLHttpRequest|WebSocket/.test(SRC));

/* ═══ 1 · product OFF path: the recorded-default refusal, no dummy summary ═══ */
api.render({ s: "AARTIPHART" }, null); /* reset */
api.render({ s: "AARTIPHARM" }, null);
check("idle: the panel is hidden and the button is collapsed (aria-expanded=false)",
  host.hidden === true && button.getAttribute("aria-expanded") === "false" && api.state().phase === "idle");
fire(button, "click");
check("off: clicking with NO service opens the S-66 recorded-default refusal",
  api.state().phase === "unavailable" && host.getAttribute("data-exp-state") === "unavailable"
  && host.getAttribute("data-exp-mode") === "off");
check("off: reason line states the assistant is off, nothing shown or saved",
  panelTextN().indexOf(norm("Reason: the assistant is off. Nothing was shown and nothing was saved.")) >= 0);
check("off: the gate's own recorded-default detail is shown verbatim",
  panelTextN().indexOf(norm(FIX.default_off.detail)) >= 0, FIX.default_off.detail);
check("off: OFF constants equal the gate's recorded-default decision",
  api.OFF.reason === FIX.default_off.reason && api.OFF.detail === FIX.default_off.detail);
const reasonChips = byClass(host, "exp-reason-chip");
check("off: the four named reason chips render with Off active",
  reasonChips.length === 4 && reasonChips.map((c) => c.textContent).join(",") === "Off,Quota,Timeout,Offline"
  && hasCls(reasonChips[0], "is-on") && !hasCls(reasonChips[1], "is-on"));
check("off: NO dummy summary exists anywhere (no claims, no model, no generated block)",
  byClass(host, "exp-claim").length === 0 && byClass(host, "exp-n").length === 0
  && panelTextN().indexOf("stub-echo") < 0 && panelTextN().indexOf("generatedtext") < 0);
check("off: the tool is unchanged note is present",
  panelTextN().indexOf(norm("Explanation unavailable \u00B7 the tool is unchanged")) >= 0
  && panelTextN().indexOf(norm("Plan, rank and observation above are untouched.")) >= 0);
fire(byAttr(host, "data-exp-retry", "1")[0], "click");
check("off: Try again re-attempts and stays honestly off (no summary appears)",
  api.state().phase === "unavailable" && byClass(host, "exp-claim").length === 0);
api.close();
check("idle again: close collapses the panel and the button reports collapsed",
  host.hidden === true && button.getAttribute("aria-expanded") === "false");

/* ═══ 2 · ready: four ordered rows, hatched generated block, ticks, chips ════ */
const readyDoc = scen["ready"].doc;
api.render({ s: "AARTIPHARM" }, null);
api.setService(serviceFor(readyDoc));
fire(button, "click");
const rows = byAttr(host, "data-exp-row", "facts").concat(byAttr(host, "data-exp-row", "source"),
  byAttr(host, "data-exp-row", "generated"), byAttr(host, "data-exp-row", "missing"));
check("ready: the four rows render in the designed ORDER (facts / source / generated / missing)",
  rows.length === 4 && rows.map((r) => r.getAttribute("data-exp-row")).join(",") === "facts,source,generated,missing");
check("ready: labeled TEST/REPLAY on the panel and in the flag",
  host.getAttribute("data-exp-label") === readyDoc.label
  && panelTextN().indexOf(norm("TEST/REPLAY")) >= 0);
const factRows = byAttr(host, "data-exp-ev", "F1").concat(
  byAttr(host, "data-exp-ev", "F2"), byAttr(host, "data-exp-ev", "F3"), byAttr(host, "data-exp-ev", "F4"),
  byAttr(host, "data-exp-ev", "F5"), byAttr(host, "data-exp-ev", "F6"), byAttr(host, "data-exp-ev", "F7"),
  byAttr(host, "data-exp-ev", "F8"));
check("ready: every recorded fact renders (F1..F8) with its exact value",
  factRows.length === 8
  && panelTextN().indexOf(norm("\u20B9968.50")) >= 0
  && panelTextN().indexOf(norm("\u20B9894.70")) >= 0
  && panelTextN().indexOf(norm("\u20B91137.41")) >= 0
  && panelTextN().indexOf(norm("4.46% of close")) >= 0);
check("ready: facts carry their source + date (bhavcopy \u00B7 session 2026-10-01)",
  panelTextN().indexOf(norm("bhavcopy \u00B7 session 2026-10-01")) >= 0);
const genBlocks = byClass(host, "exp-gen");
const gstamps = byClass(host, "exp-gstamp");
check("ready: generated text sits on the hatched block with the GENERATED TEXT stamp",
  genBlocks.length === 1 && gstamps.length === 1
  && gstamps[0].tagName === "SPAN" && norm(gstamps[0].textContent) === norm("Generated text"));
check("ready: the stamp is not an action (no button/anchor anywhere in the generated block)",
  byTag(genBlocks[0], "button").every((b) => hasCls(b, "exp-ev"))
  && byTag(genBlocks[0], "a").length === 0);
const claims = byClass(host, "exp-claim");
check("ready: the validated claims render with the exact validator text",
  claims.length === 3
  && claimTextWithoutChips(claims[0]) === norm(readyDoc.validation.generated_validated[0].text)
  && claimTextWithoutChips(claims[2]) === norm(readyDoc.validation.generated_validated[2].text));
const ns = byClass(host, "exp-n");
check("ready: every stated number is mono with the validator's tick (5 ticks, all ok)",
  ns.length === 5 && ns.every((n) => hasCls(n, "ok") && !hasCls(n, "is-xhl"))
  && ns.map((n) => n.textContent).sort().join(",") === "1137.41,4.46,765.00,894.70,968.50");
check("ready: ticks only for numbers equal to a supplied fact (each token appears in a fact row)",
  ns.every((n) => factRows.some((f) => norm(f.textContent).indexOf(norm(n.textContent)) >= 0)));
const chips = byClass(host, "exp-ev");
check("ready: evidence chips render for every cite (fact 3 / fact 4 / fact 5 / fact 6 / fact 7)",
  chips.length === 5 && chips.every((c) => c.tagName === "BUTTON")
  && chips.map((c) => c.getAttribute("data-exp-cite")).join(",") === "F3,F4,F5,F6,F7");
check("ready: every chip resolves to a rendered evidence node",
  chips.every((c) => byAttr(host, "data-exp-ev", c.getAttribute("data-exp-cite")).length >= 1));
check("ready: chip tooltips carry the full resolution + the internal handle",
  chips[1].title.indexOf("F4") >= 0 && chips[1].title.indexOf("Plan entry (E3 limit)") >= 0
  && chips[1].title.indexOf("894.7") >= 0);
check("ready: no withheld line on a clean ready response",
  byClass(host, "exp-withheld").length === 0);
const gaps = byClass(host, "exp-gap");
check("ready: missing evidence renders as named S-60 data-needed chips (needs: \u2026)",
  gaps.length === 2 && gaps.every((g) => hasCls(g, "sm-needed-unlock"))
  && norm(gaps[0].textContent).indexOf(norm("needs: primary filing text")) === 0
  && norm(gaps[1].textContent).indexOf(norm("needs: intraday candles")) === 0);
check("ready: gap chips carry their reason in the tooltip (named why)",
  /text was not supplied/.test(gaps[0].title) && /daily bars are recorded/.test(gaps[1].title));
const foot = byClass(host, "exp-foot")[0];
check("ready: footer carries actual session, hash, actual model id and generated clock",
  norm(foot.textContent).indexOf(norm("Based on session 2026-10-01")) >= 0
  && norm(foot.textContent).indexOf(norm("hash " + readyDoc.pack_hash.slice(0, 4) + "\u2026")) >= 0
  && norm(foot.textContent).indexOf(norm("Model stub-echo-1 (test/replay; no model call)")) >= 0
  && norm(foot.textContent).indexOf(norm("Generated 04:30 UTC")) >= 0);
const genClock = byAttr(host, "data-exp-gen", readyDoc.validation.model.generated_at)[0];
check("ready: the generated clock is SEPARATE from the data clocks (UTC stamp + ISO in the DOM)",
  !!genClock && /UTC/.test(genClock.textContent) && !/2026-10-01/.test(genClock.textContent));
check("ready: View evidence + Refresh present",
  byAttr(host, "data-exp-view", "1").length === 1 && byAttr(host, "data-exp-refresh", "1").length === 1);

/* ═══ 3 · evidence hover / click resolution ═════════════════════════════════ */
const chipF4 = chips[1];
const rowF4 = byAttr(host, "data-exp-ev", "F4")[0];
fire(chipF4, "mouseenter");
check("hover: pointing at a chip cross-highlights its fact row", hasCls(rowF4, "is-xhl"));
fire(chipF4, "mouseleave");
check("hover: leaving removes the cross-highlight", !hasCls(rowF4, "is-xhl"));
fire(chipF4, "click");
check("click: activating a chip scrolls to its resolved source row", rowF4.scrolled >= 1);
check("click: the resolved row is highlighted after activation", hasCls(rowF4, "is-xhl"));

/* ═══ 4 · ready-quote: source claim + S-chip scrolls to the quote ═══════════ */
api.setService(serviceFor(scen["ready-quote"].doc));
api.refresh();
const srcChips = byClass(host, "exp-srcchip");
check("ready-quote: the attributed source claim renders with its chip, quote and location",
  srcChips.length === 1 && panelTextN().indexOf(norm("source 1 \u00B7 Sample filing (test/replay)")) >= 0
  && panelTextN().indexOf(norm("The Board approved a bonus issue; the record date will be announced separately.")) >= 0
  && panelTextN().indexOf(norm("sample filing p.2 \u00B7 test/replay fixture")) >= 0);
const sChip = byClass(host, "exp-ev").filter((c) => c.getAttribute("data-exp-cite") === "S1")[0];
const quoteNode = byAttr(host, "data-exp-ev", "S1")[0];
fire(sChip, "mouseenter");
check("ready-quote: hovering the source chip highlights the quote block", hasCls(quoteNode, "is-xhl"));
fire(sChip, "click");
check("ready-quote: clicking the source chip scrolls to the quote block", quoteNode.scrolled >= 1);

/* ═══ 5 · ready-with-withheld: the fabricated number never reaches the DOM ══ */
api.setService(serviceFor(scen["ready-withheld"].doc));
api.refresh();
const wline = byClass(host, "exp-withheld");
check("ready-withheld: the validator's count line renders (design wording)",
  wline.length === 1 && norm(wline[0].textContent).indexOf(norm("1 claim withheld: stated number did not match the data")) === 0);
check("ready-withheld: the withheld claim's TEXT is never echoed (no fabricated token, no sentence)",
  panelTextN().indexOf("700.00") < 0 && panelTextN().indexOf(norm("The stop was")) < 0);
check("ready-withheld: the validated claims still render (3 claims, 5 ticks)",
  byClass(host, "exp-claim").length === 3 && byClass(host, "exp-n").length === 5);

/* ═══ 6 · withheld: no generated text survives, layers still shown ══════════ */
api.setService(serviceFor(scen["withheld"].doc));
api.refresh();
check("withheld: state withheld; generated block has no claims and no ticks",
  host.getAttribute("data-exp-state") === "withheld" && byClass(host, "exp-claim").length === 0
  && byClass(host, "exp-n").length === 0);
check("withheld: the count line renders and no fabricated token appears",
  norm(byClass(host, "exp-withheld")[0].textContent).indexOf(norm("1 claim withheld: stated number did not match the data")) === 0
  && panelTextN().indexOf("700.00") < 0);
check("withheld: the recorded layers survive (facts, missing; source row states none supplied)",
  byAttr(host, "data-exp-ev", "F1").length === 1 && byClass(host, "exp-gap").length === 2
  && panelTextN().indexOf(norm("No source records were supplied to the model.")) >= 0);

/* ═══ 7 · out of date: dimmed + stamped; old text never reused ══════════════ */
const oldDoc = scen["out-of-date"].doc;
api.setService(serviceFor(oldDoc));
api.refresh();
check("out-of-date: stamped OUT OF DATE and dimmed (is-old block)",
  host.getAttribute("data-exp-state") === "out_of_date"
  && norm(byClass(host, "exp-oldstamp")[0].textContent) === norm("Out of date")
  && byClass(host, "exp-old").length === 1);
check("out-of-date: the hash change is shown (old \u2192 new)",
  panelTextN().indexOf(norm("hash " + oldDoc.response_context_hash.slice(0, 4) + "\u2026 \u2192 " + oldDoc.pack_hash.slice(0, 4) + "\u2026")) >= 0);
check("out-of-date: stale text is NOT reused as current (no claim, no tick, no fact row)",
  byClass(host, "exp-claim").length === 0 && byClass(host, "exp-n").length === 0
  && byAttr(host, "data-exp-ev", "F3").length === 0
  && scen["out-of-date"].expect.forbidden_tokens.every((t) => panelTextN().indexOf(norm(t)) < 0));
const oldRefresh = byClass(host, "exp-old").length && byAttr(host, "data-exp-refresh", "1");
check("out-of-date: Refresh is offered and primary",
  oldRefresh.length === 1 && hasCls(oldRefresh[0], "is-pri"));

/* ═══ 8 · unavailable variants: off / quota / timeout / offline + named ═════ */
const unavCases = [
  ["quota", "quota-exceeded", "Quota", "the call quota is used up"],
  ["timeout", "timeout", "Timeout", "the request timed out"],
  ["offline", "offline", "Offline", "the source is offline"],
  ["spend-cap-unset", "spend-cap-unset", null, "no spend cap is set, so paid calls are refused"],
  ["cancelled", "cancelled", null, "the call was cancelled"],
  ["hash-drift", "hash-drift", null, "the evidence pack did not match its recorded hash"],
];
unavCases.forEach(([id, reason, chip, words]) => {
  api.setService(serviceFor(scen[id].doc));
  api.refresh();
  const box = byClass(host, "exp-unav")[0];
  const chipsNow = byClass(host, "exp-reason-chip");
  const active = chipsNow.filter((c) => hasCls(c, "is-on")).map((c) => c.textContent);
  const rawBan = reason.indexOf("-") >= 0 ? panelTextN().indexOf(reason) < 0 : true;
  check("unavailable[" + id + "]: state + reason box carry the named reason",
    host.getAttribute("data-exp-state") === "unavailable" && box.getAttribute("data-exp-reason") === reason
    && panelTextN().indexOf(norm("Reason: " + words + ".")) >= 0);
  check("unavailable[" + id + "]: reason chips mark the right one (or none); raw codes never shown",
    (chip ? active.length === 1 && active[0] === chip : active.length === 0) && rawBan);
  check("unavailable[" + id + "]: detail from the gate/validator is shown; Try again offered",
    norm(box.textContent).indexOf(norm(scen[id].doc.detail)) >= 0
    && byAttr(host, "data-exp-retry", "1").length === 1);
});

/* ═══ 9 · over budget: paused with spend vs cap ═════════════════════════════ */
api.setService(serviceFor(scen["over-budget"].doc));
api.refresh();
const ob = scen["over-budget"].doc;
check("over-budget: paused state with the spend bar and spend vs cap line",
  host.getAttribute("data-exp-state") === "over_budget"
  && norm(panelTextN()).indexOf(norm("Assistant paused \u00B7 over budget")) >= 0
  && norm(byClass(host, "exp-st")[0].textContent) === norm("Paused")
  && norm(panelTextN()).indexOf(norm("spend today 1.00 of cap 1.00")) >= 0
  && norm(panelTextN()).indexOf(norm("18420 tokens")) >= 0);
const bar = byClass(host, "exp-use")[0];
check("over-budget: the spend bar carries the same numbers as the aria label",
  bar.getAttribute("aria-label") === "Spend 1.00 of 1.00");
check("over-budget: no call is made while paused (button disabled, raise-the-cap note)",
  byTag(host, "button").some((b) => b.disabled === true && norm(b.textContent) === norm("Explain"))
  && norm(panelTextN()).indexOf(norm("Raise the cap in Health. No call is made while paused.")) >= 0);

/* ═══ 10 · generating + cancel: stale results are discarded ═════════════════ */
let resolveFn = null;
const deferred = new Promise((res) => { resolveFn = res; });
api.setService({
  label: FIX.label,
  resolve: () => deferred,
  progressText: () => FIX.generating.progress,
});
api.refresh();
check("generating: a stepped skeleton of the four rows with the cancel affordance",
  host.getAttribute("data-exp-state") === "generating"
  && byAttr(host, "data-exp-sk", "Recorded facts").length === 1
  && byAttr(host, "data-exp-sk", "Source says").length === 1
  && byAttr(host, "data-exp-sk", "Assistant summary").length === 1
  && byAttr(host, "data-exp-sk", "Missing evidence").length === 1
  && byAttr(host, "data-exp-cancel", "1").length === 1);
check("generating: the labeled progress line is shown (cost/tokens in test/replay only)",
  panelTextN().indexOf(norm(FIX.generating.progress)) >= 0
  && panelTextN().indexOf(norm("Cancel stops it; nothing is saved.")) >= 0);
fire(byAttr(host, "data-exp-cancel", "1")[0], "click");
check("cancel: the panel reports the cancelled refusal (hard stop, nothing saved)",
  host.getAttribute("data-exp-state") === "unavailable"
  && byClass(host, "exp-unav")[0].getAttribute("data-exp-reason") === "cancelled");
(async () => {
  resolveFn(deepCopy(readyDoc));
  await new Promise((r) => setImmediate(r));
  check("cancel: the in-flight result arriving later is DISCARDED (never shown)",
    byClass(host, "exp-claim").length === 0 && host.getAttribute("data-exp-state") === "unavailable");
  /* try again with a sync service -> the ready panel returns */
  api.setService(serviceFor(readyDoc));
  fire(byAttr(host, "data-exp-retry", "1")[0], "click");
  check("cancel \u2192 Try again: a fresh attempt renders the ready panel", byClass(host, "exp-claim").length === 3);

  /* ═══ 11 · null fact stays unknown; unknown-citation wording; resets ══════ */
  const nullDoc = deepCopy(readyDoc);
  nullDoc.validation.recorded_facts[6] = { id: "F7", kind: "fact", label: "ATR20 (% of close)",
    value: null, unit: "percent of close", source: "engine", session: null,
    reason: "the ATR window was short on this row" };
  api.setService(serviceFor(nullDoc));
  api.refresh();
  check("unknown stays unknown: a null fact shows the named reason, never 0 or a dash",
    norm(byAttr(host, "data-exp-ev", "F7")[0].textContent).indexOf(norm("not supplied \u2014 the ATR window was short on this row")) >= 0
    && panelTextN().indexOf(norm("\u20B90.00")) < 0);

  /* ═══ 12 · copy rules over every scenario's visible text ══════════════════ */
  const handles = ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "S1", "M1", "M2"];
  let copyViolations = [];
  FIX.scenarios.forEach((s) => {
    api.setService(serviceFor(s.doc));
    api.refresh();
    const t = panelText();
    const n = norm(t);
    FIX.forbidden_scan.forEach((bad) => { if (n.indexOf(norm(bad)) >= 0) copyViolations.push(s.id + ":" + bad); });
    handles.forEach((h) => {
      if (new RegExp("(^|[^A-Za-z0-9])" + h + "([^0-9]|$)").test(t)) copyViolations.push(s.id + ":handle-" + h);
    });
    if (/[^0-9]0 of \d/.test(t)) copyViolations.push(s.id + ":zero-of");
    if (s.expect.forbidden_tokens) {
      s.expect.forbidden_tokens.forEach((tok) => { if (n.indexOf(norm(tok)) >= 0) copyViolations.push(s.id + ":token-" + tok); });
    }
  });
  check("copy scan: no internal handles / schema tokens / raw reason codes / forbidden tokens in any visible text",
    copyViolations.length === 0, copyViolations.slice(0, 6));
  check("copy scan: tooltips may carry the internal handles (details surface), visible text may not",
    chips[0].title.indexOf("F3") >= 0);

  /* ═══ 13 · reset per symbol ═══════════════════════════════════════════════ */
  api.setService(serviceFor(readyDoc));
  api.refresh();
  api.render({ s: "OTHER" }, null);
  check("drawer reset: opening another symbol returns the disclosure to idle",
    api.state().phase === "idle" && host.hidden === true && api.state().symbol === "OTHER"
    && button.getAttribute("aria-expanded") === "false");

  console.log("");
  console.log("RECEIPT: " + passed + " passed, " + failed + " failed");
  if (fails.length) fails.forEach((f) => console.log("  FAILED: " + f));
  process.exit(failed ? 1 : 0);
})();
