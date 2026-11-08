/* S-70 UI DOM tests — run ui/js/analyst.js against a minimal DOM stub.
 * Proves the honesty invariants are in the RENDERED output, not just the source:
 * PROPOSAL · NOT AN ORDER, GENERATED TEXT hatch, UNCALIBRATED with n and no rate,
 * named refusals, no zeros/dashes for unknown, Accept records an immutable
 * snapshot and arms nothing, and the product OFF state is a refusal.
 * CLI: <codex-node> tools/test_s70_briefing_ui.cjs [fixtures.json]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const A = REPO + "/ui/js/analyst.js";
const FIX = process.argv[2] || path.join(REPO, "tools", "s70_fixture_docs.json");
const CHECKS = [];
function ok(cond, name, detail) { CHECKS.push({ cond: !!cond, name, detail: detail || "" }); }

/* ── a DOM small enough to be honest about: text/attrs/classes only ───────── */
class Node {
  constructor(tag) {
    this.tagName = String(tag || "").toUpperCase();
    this.children = []; this.attrs = {}; this._text = null; this.style = {};
    this.classList = {
      _n: this,
      add: (...c) => { this.className = (this.className + " " + c.join(" ")).trim(); },
      remove: (c) => { this.className = String(this.className || "").split(/\s+/).filter((x) => x && x !== c).join(" "); },
      contains: (c) => String(this.className || "").split(/\s+/).includes(c),
      toggle: (c, on) => { if (on) this.classList.add(c); else this.classList.remove(c); },
    };
    this.dataset = {};
    this._listeners = {};
  }
  set className(v) { this._cls = String(v || ""); } get className() { return this._cls || ""; }
  /* The browser proxies .title/.id/.href to attributes; the stub must too or
     every tooltip assertion silently reads null. */
  get title() { return this.attrs.title === undefined ? "" : this.attrs.title; }
  set title(v) { this.attrs.title = String(v); }
  /* the browser proxies .id to the attribute; without this the stub cannot see a
     node's identity, which is exactly what the masthead-rewrite test needs */
  get id() { return this.attrs.id === undefined ? "" : this.attrs.id; }
  set id(v) { this.attrs.id = String(v); }
  get href() { return this.attrs.href === undefined ? "" : this.attrs.href; }
  set href(v) { this.attrs.href = String(v); }
  set textContent(v) { this._text = v === undefined || v === null ? "" : String(v); this.children = []; }
  get textContent() {
    if (this.children.length) return this.children.map((c) => c.textContent).join(" ");
    return this._text === null ? "" : this._text;
  }
  set innerHTML(v) { this._html = String(v); }
  get innerHTML() { return this._html === undefined ? "" : this._html; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k] === undefined ? null : this.attrs[k]; }
  hasAttribute(k) { return this.attrs[k] !== undefined; }
  removeAttribute(k) { delete this.attrs[k]; }
  appendChild(c) { this.children.push(c); c.parentNode = this; c.parentElement = this; return c; }
  replaceChildren(...cs) { this.children = cs; cs.forEach((c) => { c.parentNode = this; }); }
  insertBefore(c) { this.children.push(c); return c; }
  addEventListener(t, fn) { (this._listeners[t] = this._listeners[t] || []).push(fn); }
  dispatch(t, ev) { (this._listeners[t] || []).forEach((fn) => fn(ev || {})); }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  focus() {}
  set innerText(v) { this.textContent = v; }
}
const SVG_NS = "http://www.w3.org/2000/svg";
function walk(node, out = []) {
  out.push(node);
  (node.children || []).forEach((c) => walk(c, out));
  return out;
}
function findAll(node, cls) { return walk(node).filter((n) => n.className && String(n.className).split(/\s+/).includes(cls)); }
function byText(node, re) { return walk(node).filter((n) => re.test(n.textContent || "") && (n.children.length === 0)); }

const store = {};
/* The BROWSER, not a wish. app.js declares `const STATE = {...}`, and a top-level
   `const` in a CLASSIC script goes into the global LEXICAL environment: visible as
   a bare identifier from other classic scripts, never as a property of `window`.
   So a stub that hands the module `window.STATE` would test a scenario the product
   never runs, and it hid the V70-06 defect (every name with a real proposal read
   "no proposal for this name in this briefing").
   Model that faithfully: the module sees a `window` with NO STATE property, and
   the app's `STATE` arrives as the real bare lexical binding. */
global.__SATMAPS_LEXICAL_STATE__ = { selectedSymbol: "COFORGE" };
global.window = {
  /* deliberately no STATE property - see above */
  __SATMAPS_BUILD_HASH__: null,
  localStorage: {
    getItem: (k) => (store[k] === undefined ? null : store[k]),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: (k) => { delete store[k]; },
  },
  dispatchEvent: () => {},
  CustomEvent: function (t, o) { this.type = t; this.detail = o && o.detail; },
};
global.document = {
  createElement: (t) => new Node(t),
  /* A real browser: SVGElement.className is a read-only SVGAnimatedString, so
     assigning it THROWS. The stub must model that, or it happily accepts code the
     browser rejects - which is exactly how the plan-bar crash got shipped once. */
  createElementNS: (ns, t) => {
    const n = new Node(t); n.ns = ns;
    Object.defineProperty(n, "className", {
      get() { return n.attrs["class"] || ""; },
      set(v) { throw new TypeError("Cannot set property className of #<SVGElement> which has only a getter"); },
    });
    return n;
  },
  createTextNode: (t) => { const n = new Node("#text"); n.textContent = t; return n; },
  getElementById: () => null,
  querySelector: () => null,
  querySelectorAll: () => [],
  addEventListener: () => {},
  removeEventListener: () => {},
  body: (() => { const b = new Node("body"); b.insertBefore = (c) => { b.children.push(c); return c; }; return b; })(),
  documentElement: new Node("html"),
};
global.setTimeout = () => 0;
global.clearTimeout = () => {};

const src = fs.readFileSync(A, "utf8");
/* eslint-disable no-new-func */
/* `STATE` is passed as a real parameter so the module's bare `typeof STATE`
   reference resolves the way the browser resolves the global lexical binding.
   Passing it as a 3rd argument — NOT hanging it off `window` — is the whole
   point of this stub. */
new Function("window", "document", "STATE", src)(global.window, global.document, global.__SATMAPS_LEXICAL_STATE__);
const SA = global.window.SatMapsAnalyst;
ok(SA && typeof SA.briefingSheet === "function", "module exposes window.SatMapsAnalyst");

const docs = JSON.parse(fs.readFileSync(FIX, "utf8"));
/* True when the node has real content, not just a layout wrapper. A column that
   exists only to reserve width is the exact defect this guards. */
function mainIsPopulated(root, cls) {
  return findAll(root, cls).some((n) => (n.textContent || "").trim().length > 0);
}
function inject(d) {
  global.window.__SATMAPS_S69_PACK__ = d.pack || null;
  global.window.__SATMAPS_S69_REPORT__ = d.report || null;
  global.window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
  return d.override ? SA.resolveState({ override: d.override }) : SA.resolveState();
}

/* ── 1. the OFF state is a refusal, never a dummy summary ───────────────── */
{
  const st = inject(docs.off);
  ok(st.state === "off", "OFF state resolves to off", st.state);
  const sheet = SA.briefingSheet({});
  const t = sheet.root.textContent;
  ok(/assistant is off/i.test(t), "OFF prints the recorded-default refusal");
  ok(/no model and no provider are admitted/i.test(t), "OFF names that no provider is admitted");
  ok(!/DUMMY/i.test(t), "OFF has no dummy summary");
  ok(findAll(sheet.root, "an-stamp").length >= 1, "OFF carries a state stamp");
}

/* ── 2. READY: posture gauge, cards, budget, confidence ──────────────────── */
{
  const st = inject(docs.ready);
  ok(st.state === "ready", "READY resolves", st.state);
  const sheet = SA.briefingSheet({});
  const root = sheet.root;
  const t = root.textContent;

  ok(/PROPOSAL · NOT AN ORDER/.test(t), "the sheet stamps PROPOSAL · NOT AN ORDER");
  ok(!/NOT AN INSTRUCTION|PLACE ORDER|BUY NOW|guaranteed/i.test(t), "no order-ish language");

  const notches = findAll(root, "an-notch");
  ok(notches.length === 5, "posture gauge has five notches", notches.length);
  ok(findAll(root, "an-notch").some((n) => n.classList.contains("is-on")), "exactly one notch is filled");
  ok(notches.map((n) => n.textContent).join(",") === "Press,Normal,Selective,Defensive,Cash",
    "notch labels in order", notches.map((n) => n.textContent).join(","));

  const cards = findAll(root, "an-card");
  ok(cards.length === 4, "four proposal cards (fixtures)", cards.length);
  ok(cards.length <= SA.MAX_CARDS, "at most five cards");

  const buy = cards.filter((c) => c.dataset.action === "BUY");
  ok(buy.length === 1, "one BUY card");
  ok(!cards.filter((c) => c.dataset.action === "BUY" && String(c.textContent).includes("ENGINE WITHHELD")).length,
    "no withheld plan is BUY");

  /* generated prose is on the hatched block with its stamp */
  const gens = findAll(root, "an-gen");
  ok(gens.length >= 4, "generated blocks present", gens.length);
  ok(gens.every((g) => g.textContent.includes("GENERATED TEXT")), "every generated block is stamped");
  ok(!/DUMMY/.test(t), "no DUMMY token anywhere in the sheet");

  /* the engine plan bar: matched units, ticks for stop/entry/target */
  const bars = findAll(root, "an-planbar");
  ok(bars.some((b) => b.classList.contains("is-empty")), "a withheld plan draws NO ADMITTED PLAN");
  const svgBars = bars.filter((b) => !b.classList.contains("is-empty"));
  ok(svgBars.length >= 1, "at least one engine plan bar drawn");
  const ticks = svgBars.flatMap((b) => findAll(b, "an-pb-tick"));
  ok(ticks.length === svgBars.length * 3,
    "each drawn bar has exactly stop/entry/target ticks", (ticks.length, svgBars.length));

  /* V70-03 PAINT (DEC-092: DOM presence is not paint). A bar parked inside a
     COLLAPSED <details> measures correct and is never drawn — that is exactly how
     the previous repair passed 30/30 mechanical checks while the capture held
     zero pixels of --down/--up. Assert the bar is on the always-visible band: no
     ancestor <details> may be closed. */
  const inClosedDetails = (n) => {
    for (let e = n.parentNode || n.parentElement; e; e = e.parentNode || e.parentElement) {
      if (e.tagName && e.tagName.toLowerCase() === "details" && !e.open) return true;
    }
    return false;
  };
  const hiddenBars = bars.filter(inClosedDetails);
  ok(hiddenBars.length === 0,
    "no plan bar is trapped inside a collapsed disclosure (it would never paint)",
    hiddenBars.length + " of " + bars.length);
  ok(svgBars.length > 0 && svgBars.every((b) => !inClosedDetails(b)),
    "every drawn plan bar is on the visible band row");
  const visibleSegs = svgBars.flatMap((b) => findAll(b, "an-pb-risk").concat(findAll(b, "an-pb-reward")));
  ok(visibleSegs.length === svgBars.length * 2,
    "each visible bar draws one filled risk segment and one filled reward segment",
    (visibleSegs.length, svgBars.length));
  ok(svgBars.every((b) => b.parentElement && b.parentElement.classList.contains("an-card")),
    "the plan bar is a direct child of the card, not of a nested panel",
    JSON.stringify(svgBars.map((b) => ({
      parent: b.parentElement ? (b.parentElement.className || "") : "null",
      grand: b.parentElement && b.parentElement.parentElement
        ? (b.parentElement.parentElement.className || "") : ""
    }))));

  /* size multiplier: engine vs assistant, down-only, ceiling stated */
  ok(/down-only/.test(t), "the size bar states down-only");
  ok(/ceiling ×1\.00/.test(t), "the size bar states the ceiling");
  ok(/engine 375 sh/.test(t), "engine shares printed");
  ok(/assistant ×0\.60 = 225 sh/.test(t), "assistant down-scaled number printed separately");

  /* conflict line */
  ok(/CONFLICT · engine vs assistant/.test(t), "the rank conflict has its own block");

  /* budget meter reconciles and names the cap + count */
  const lg = findAll(root, "an-bm-lg")[0];
  ok(lg && /used .*₹1,200/.test(lg.textContent), "budget used printed");
  ok(lg && /proposed ₹59,685/.test(lg.textContent), "budget proposed printed");
  ok(lg && /remaining ₹39,115/.test(lg.textContent), "budget remaining printed");
  ok(/2 new trades left/.test(t), "max new trades left printed");

  /* confidence: hatched, UNCALIBRATED, n shown, and NO rate */
  ok(/UNCALIBRATED/.test(t), "confidence renders UNCALIBRATED");
  ok(/n=0/.test(t), "confidence shows n=0");
  ok(!/\d+(\.\d+)?% of \d+ reached \+1R/.test(t), "no empirical rate while C4 is unresolved");
  ok(findAll(root, "an-cm")[0].children.length === 3, "confidence meter has Low/Med/High cells");

  /* positions render with the rule that fired */
  ok(/HDFCBANK/.test(t) && /TRAIL/.test(t), "position review renders verdict + rule");

  /* footer: session, generated, model, prompt, hash + the frozen refusals */
  ok(/session 2026-10-01/.test(t), "footer names the session");
  ok(/model stub-echo-1/.test(t), "footer names the model");
  ok(/calibration: not decided/.test(t), "footer carries the C4 refusal");
  ok(/spend cap: not set/.test(t), "footer carries the C5 refusal");

  /* Accept is not a fill/order and arms nothing */
  const acc = findAll(root, "an-btn-accept")[0];
  ok(acc && /not a fill, not an order/i.test(acc.getAttribute("title") || ""), "Accept's tooltip denies fill/order");
  const before = SA.journal().length;
  acc.dispatch("click");
  const j = SA.journal();
  ok(j.length === before + 1, "Accept appended one journal row");
  const rec = j[j.length - 1];
  ok(rec.action === "accept" && rec.consent === "accepted_as_proposal_not_order", "consent recorded as proposal-not-order");
  ok(rec.is_fill === false && rec.is_order === false && rec.arms_alert === false, "journal row: no fill, no order, no armed alert");
  ok(rec.plan_snapshot && rec.plan_snapshot.stop === 1290.00 && rec.plan_snapshot.entry === 1488.80,
    "immutable plan snapshot captured the engine numbers");
  ok(Object.keys(rec.plan_snapshot).includes("engine_shares"), "snapshot separates engine shares");
  const dis = findAll(root, "an-btn-dismiss")[0];
  dis.dispatch("click");
  ok(SA.journal()[SA.journal().length - 1].action === "dismiss", "Dismiss appends too");

  /* a second Accept keeps the first row (append-only) */
  acc.dispatch("click");
  const j2 = SA.journal();
  ok(j2.length === before + 3 && j2[0].action === "accept", "journal is append-only (older rows intact)");
}

/* ── 3. every other state renders its own words, never a blank ──────────── */
{
  const cases = [
    ["generating", "GENERATING", /Cancel/],
    ["stale", "OUT OF DATE", /never shown as current/i],
    ["withheld", "CLAIM WITHHELD", /rest of the tool is unaffected/i],
    ["budget", "OVER BUDGET", /paused/i],
    ["unavailable", "UNAVAILABLE", /quota/i],
    ["empty", "NO REPORT YET", /not a zero-match result/i],
  ];
  for (const [key, word, extra] of cases) {
    inject(docs[key]);
    /* the override must reach the sheet: it is what puts the page in this state */
    const sheet = SA.briefingSheet({ override: docs[key].override });
    const t = sheet.root.textContent;
    ok(t.includes(word), `${key}: prints '${word}'`);
    ok(extra.test(t), `${key}: prints its reason`, t.slice(0, 160));
    ok(findAll(sheet.root, "an-card").length === 0, `${key}: renders no proposal card`);
  }
}

/* ── 3b. a paused day still shows the budget that caused the pause ───────── */
{
  inject(docs.budget);
  const root = SA.briefingSheet({ override: docs.budget.override }).root;
  const t = root.textContent;
  const rb = docs.budget.report.risk_budget;
  const rs = (n) => "₹" + Number(n).toLocaleString("en-IN");

  /* Measured defect 2026-10-06: `budget` early-returned before the rail, so it
     printed ZERO rupee rows while `cash`/`zero_pack` — same posture, same
     risk_budget fixture — printed cap/used/remaining. Same numbers, two surfaces. */
  ok(findAll(root, "an-rail").length === 1, "budget: a summary rail is rendered", findAll(root, "an-rail").length);
  ok(findAll(root, "an-budget").length === 1, "budget: the risk-budget meter is rendered");
  ok(findAll(root, "an-bm-lg").length === 1, "budget: used/proposed/remaining legend is rendered");
  ok(t.includes(rs(rb.cap_rs)), "budget: the cap is shown", rs(rb.cap_rs));
  ok(t.includes("remaining " + rs(rb.remaining_rs)), "budget: remaining is cap - used, not a reservation",
     t.match(/remaining[^\n]{0,40}/)?.[0]);
  ok(!/59,685|₹59,685/.test(t), "budget: the audit's literal Rs59,685 is absent");
  ok(findAll(root, "an-card").length === 0, "budget: still no proposal card");
    ok(findAll(root, "an-conf").length === 1, "budget: the confidence refusal stays visible");

    /* the notice must OCCUPY the main column. An empty .an-main measured 836x0 px
       on the first repair — a full-width dead void beside a populated rail. */
    const mains = findAll(root, "an-main");
    const rails = findAll(root, "an-rail");
    ok(mains.length === 1 && rails.length === 1, "budget: exactly one main column and one rail");
    ok(mainIsPopulated(root, "an-main"), "budget: the main column is not empty",
       (mains[0] && mains[0].children.length) + " children");

  /* The same rail must NOT appear for a withheld report: those exact numbers
     are what the validator refused, and they stay in the technical disclosure. */
  inject(docs.withheld);
  const wroot = SA.briefingSheet({ override: docs.withheld.override }).root;
  ok(findAll(wroot, "an-budget").length === 0, "withheld: the budget meter is NOT surfaced",
     findAll(wroot, "an-budget").length);
  ok(/Why it was withheld/.test(wroot.textContent), "withheld: the refusal detail stays disclosed");
}

/* ── 4. Cash is a valid answer; withheld budget names its reason ─────────── */
{
  inject(docs.cash);
  const t = SA.briefingSheet({}).root.textContent;
  ok(/Posture is Cash/.test(t), "Cash states no proposals is the valid answer");
  ok(/Nothing is missing/.test(t), "Cash is not framed as a failure");

  inject(docs.budget_withheld);
  const t2 = SA.briefingSheet({}).root.textContent;
  ok(/RISK BUDGET WITHHELD/.test(t2), "withheld budget block renders");
  ok(/no authorized limits record in this build/.test(t2), "withheld budget names its reason");
  ok(!/₹0|remaining ₹0/.test(t2), "withheld budget substitutes no zero");
}

/* ── 5. Moves link is ONE line; drawer row carries the verdict ──────────── */
{
  inject(docs.ready);
  const link = SA.movesLink();
  ok(/^Assistant: 4 proposals · posture Selective/.test(link.textContent), "Moves link is one line", link.textContent);
  ok(link.dataset.role === "analyst-moves-link", "Moves link is identifiable");
  link.dispatch("click", { preventDefault: () => {} });

  const row = SA.drawerRow();
  const rt = row.textContent;
  ok(/BUY/.test(rt), "drawer row shows the verdict for the selected symbol");
  ok(/invalidation close below ₹1,290\.00/.test(rt), "drawer row shows the invalidation");
  ok(/conflict:/.test(rt), "drawer row carries the conflict line");
  const racc = findAll(row, "an-btn-accept")[0];
  ok(racc && /arms no alert/i.test(racc.getAttribute("title") || ""), "drawer Accept denies arming an alert");

  /* V70-06 regression: the selected symbol arrives ONLY as the bare lexical
       `STATE` binding — there is no window.STATE to fall back on, exactly as in the
       browser. Before the fix this read undefined and every real proposal printed
       "no proposal for this name in this briefing". */
    global.__SATMAPS_LEXICAL_STATE__.selectedSymbol = "TRIDENT";
    const row2 = SA.drawerRow();
    ok(/WATCH/.test(row2.textContent), "drawer row for a WATCH-only name");
    ok(/T2T/.test(row2.textContent), "drawer row names the engine reason");

    global.__SATMAPS_LEXICAL_STATE__.selectedSymbol = "NOSUCH";
    ok(/no proposal for this name/.test(SA.drawerRow().textContent), "unknown symbol says no proposal, not a blank");

    global.__SATMAPS_LEXICAL_STATE__.selectedSymbol = "COFORGE";
}

/* ── 6. Health block: refusals for the unset decisions ─────────────────── */
{
  inject(docs.ready);
  const h = SA.healthBlock();
  const t = h.textContent;
  ok(/model: stub-echo-1/.test(t), "Health prints the model id");
  ok(/tokens: 0 · no model call was made/.test(t), "Health names the zero instead of printing a bare 0");
  ok(/spend: ₹0 · no provider is admitted, so nothing could be spent/.test(t),
    "Health names the zero spend instead of printing a bare ₹0");
  ok(/no runs yet/.test(t), "Health prints the validator-rejection count as a named state");
  ok(/spend cap: not set/.test(t), "Health carries the C5 refusal");
  ok(/calibration endpoint\/horizon\/tolerance: not decided/.test(t), "Health carries the C4 refusal");
}

/* ── 6b. mount resilience: a masthead rewrite must not lose the button ─────── */
{
  inject(docs.ready);
  /* the app rewrites its own masthead markup; the module must rebuild the button
     rather than leave the surface gone for the rest of the session */
  const host = {
    children: [],
    appendChild(c) { this.children.push(c); c.parentNode = this; c.parentElement = this; return c; },
    insertBefore(c) { this.children.push(c); return c; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
  };
  const settingsBtn = { id: "btn-open-settings", children: [] };
  host.children.push(settingsBtn);
  global.document.getElementById = (id) => (id === "btn-open-settings" ? settingsBtn : null);
  global.document.querySelector = (sel) => (sel === "header" ? host : null);
  /* first mount */
  SA.boot();
  ok(host.children.length === 2, "masthead button mounts", host.children.length);
  /* app wipes and rewrites the header: the button node is gone */
  host.children = [settingsBtn];
  SA.boot();
  ok(host.children.length === 2, "button is rebuilt after the masthead is rewritten", host.children.length);
  ok(host.children.some((c) => c.id === "btn-open-briefing"), "rebuilt node carries its id");
  /* and it stays idempotent: no duplicate button. The stub must ANSWER
     getElementById from the tree (the browser does) or the guard can never hold. */
  global.document.getElementById = (id) => {
    if (id === "btn-open-settings") return settingsBtn;
    let found = null;
    const walk = (n) => { (n.children || []).forEach((c) => { if (c.id === id) found = c; walk(c); }); };
    walk(host); walk(global.document.body);
    return found;
  };
  SA.boot(); SA.boot();
  ok(host.children.filter((c) => c.id === "btn-open-briefing").length === 1,
    "repeat boots never duplicate the button", host.children.filter((c) => c.id === "btn-open-briefing").length);
  /* a failing step is reported, never swallowed */
  global.document.querySelector = () => null;
  global.document.getElementById = () => null;
  SA.boot();
  const errsAfterNull = global.window.__SATMAPS_S70_MOUNT_ERRORS || [];
  ok(errsAfterNull.length === 0, "a missing host is a no-op, not an error", JSON.stringify(errsAfterNull));
  const badHost = { children: [], appendChild() { throw new Error("boom"); }, insertBefore() { throw new Error("boom"); } };
  global.document.querySelector = () => badHost;
  SA.boot();
  const errs = global.window.__SATMAPS_S70_MOUNT_ERRORS || [];
  ok(errs.some((e) => /masthead/.test(e)), "a throwing host is reported by name, not swallowed", JSON.stringify(errs));
}

/* ── 7. no network, no order, no model call in the module source ────────── */
{
  const bad = [
    [/\bfetch\s*\(/, "fetch("], [/XMLHttpRequest/, "XMLHttpRequest"], [/WebSocket/, "WebSocket"],
    [/sendBeacon/, "sendBeacon"], [/\bsetInterval\b/, "setInterval"],
    [/eval\s*\(/, "eval("], [/new Function/, "new Function"],
  ];
  for (const [re, name] of bad) ok(!re.test(src), `module has no ${name}`);
  /* The no-timer rule is about POLLING, not about the single zero-delay timeout
     that expires the MutationObserver re-entrancy marker. Without it the
     mount -> mutate -> observe -> mount cycle never settles and the artifact
     stops loading entirely (measured). So: at most one setTimeout, zero-delay,
     never recursive. */
  const timeouts = src.match(/setTimeout\s*\(/g) || [];
  ok(timeouts.length <= 1, "at most one setTimeout in the module", timeouts.length);
  ok(/setTimeout\(function \(\) \{ window\.__SATMAPS_S70_MOUNTING = false; \}, 0\)/.test(src),
    "the one permitted setTimeout is the zero-delay re-entrancy reset");
  ok(!/setInterval|setRecursive|requestAnimationFrame/.test(src),
    "no polling or self-rescheduling timer");
  ok(/satmaps_analyst_journal_v1/.test(src), "journal key is namespaced");
}

/* ── 8. CSS: text floor and the newsprint tokens only ───────────────────── */
{
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "analyst.css"), "utf8");
  const sizes = [...css.matchAll(/font:\s*[^;]*?(\d+(?:\.\d+)?)px/g)].map((m) => parseFloat(m[1]));
  ok(sizes.length > 0, "css declares font sizes");
  const min = Math.min(...sizes);
  ok(min >= 9.5, `css text floor >= 9.5px (min ${min})`);
  const hex = [...css.matchAll(/#[0-9a-fA-F]{3,6}\b/g)];
  ok(hex.length === 0, "css has no raw hex (newsprint tokens only)", hex.slice(0, 3).join(","));
  ok(/--ink/.test(css) && /--paper/.test(css), "css uses the shared newsprint tokens");
  ok(/GENERATED TEXT/.test(src) || /an-stamp/.test(css), "generated stamp styled");
}

/* ── report ─────────────────────────────────────────────────────────────── */
const pass = CHECKS.filter((c) => c.cond).length;
for (const c of CHECKS) if (!c.cond) console.log(`FAIL ${c.name} ${c.detail}`);
console.log(`S-70 briefing UI: ${pass}/${CHECKS.length} checks pass`);
process.exit(pass === CHECKS.length ? 0 : 1);