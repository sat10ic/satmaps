"use strict";
/* S-38 results-mechanics tests — LABELED FIXTURES ONLY (never product data).
 * Run: <codex-node> tools/screener_results_test.cjs */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const root = path.resolve(__dirname, "..");

class NodeStub {
  constructor(tag) {
    this.tagName = tag; this.children = []; this.attrs = {}; this.dataset = {};
    this.className = ""; this.text = ""; this.handlers = {}; this.disabled = false;
  }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(type, fn) { (this.handlers[type] = this.handlers[type] || []).push(fn); }
  set textContent(v) { this.text = String(v); this.children = []; }
  get textContent() { return this.text + this.children.map((c) => c.textContent).join(""); }
}
const click = (n) => (n.handlers.click || []).forEach((f) => f({ preventDefault() {} }));

function mountCtx(withWatch, withDrawer) {
  const store = new Map();
  const calls = { drawer: [] };
  const watch = withWatch ? Object.freeze({
    list: () => [...store.keys()],
    has: (s) => store.has(String(s)),
    add: (s) => { if (store.has(String(s))) return { added: false, duplicate: true }; store.set(String(s), true); return { added: true, duplicate: false }; },
    remove: (s) => { if (!store.has(String(s))) return { removed: false }; store.delete(String(s)); return { removed: true }; },
  }) : undefined;
  const context = {
    window: { SATMAPS_WATCH: watch, openDrawer: withDrawer ? (s) => calls.drawer.push(s) : undefined },
    document: { createElement: (tag) => new NodeStub(tag) },
    Object, String, Array, Number, Boolean,
  };
  vm.runInNewContext(fs.readFileSync(path.join(root, "ui/js/screener_eval.js"), "utf8"), context);
  vm.runInNewContext(fs.readFileSync(path.join(root, "ui/js/screener.js"), "utf8"), context);
  return { api: context.window.SATMAPS_SCREENER, E: context.window.SATMAPS_SCREENER_EVAL, store, calls };
}
const walk = (n, out = []) => { out.push(n); n.children.forEach((c) => walk(c, out)); return out; };
const tbodyOrder = (host) => {
  const tb = walk(host).find((n) => n.tagName === "tbody");
  return (tb ? tb.children : []).map((tr) => tr.getAttribute("data-symbol"));
};

// LABELED FIXTURE (not admitted product data; two rows share the AAA identity on purpose)
const RESULTS = {
  status: "admitted", session: "2026-10-01",
  columns: [ { key: "symbol", label: "Symbol" }, { key: "series", label: "Series" }, { key: "c63", label: "C63 %" } ],
  rows: [
    { symbol: "AAA", series: "EQ", c63: 120.5 },
    { symbol: "BBB", series: "EQ", c63: 2.0 },
    { symbol: "CCC", series: "EQ", c63: null },
    { symbol: "AA1", series: "EQ", c63: 10.0 },
    { symbol: "AAA", series: "EQ", c63: 99.0 },
  ],
  counts: { matched: 3, notMatched: 1, unavailable: 1, error: 0, evaluated: 4, total: 5 },
};

// T1) default mount stays unavailable: no table/cards/buttons (fixtures never publish)
{
  const { api } = mountCtx(true, true);
  const host = new NodeStub("div");
  api.mount(host);
  const nodes = walk(host);
  assert.equal(nodes.some((n) => n.tagName === "table"), false, "no table on unavailable default");
  assert.equal(nodes.some((n) => n.tagName === "button"), false, "no buttons on unavailable default");
  assert.match(host.textContent, /not a zero-match result/);
}

// T2) admitted: one population drives table rows + cards + counts line
{
  const { api } = mountCtx(true, true);
  const host = new NodeStub("div");
  api.mount(host, { result: RESULTS });
  const nodes = walk(host);
  const trs = nodes.filter((n) => n.tagName === "tr");
  assert.equal(trs.length, 6, "1 header + 5 rows");
  const cards = nodes.find((n) => n.className === "sc-cards");
  assert.equal(cards.children.length, 5, "cards count equals rows count");
  assert.match(host.textContent, /matched 3 · not matched 1 · unavailable 1 · error 0 · evaluated 4 of 5/);
}

// T3) typed numeric sort via header click; null stays LAST in both directions; aria-sort set
{
  const { api } = mountCtx(true, true);
  const host = new NodeStub("div");
  api.mount(host, { result: RESULTS });
  const btn = walk(host).find((n) => n.tagName === "button" && n.getAttribute("data-key") === "c63");
  click(btn); // asc
  assert.deepEqual(tbodyOrder(host), ["BBB", "AA1", "AAA", "AAA", "CCC"], "ascending numbers, nulls last");
  assert.equal(btn.getAttribute("aria-sort"), "ascending");
  click(btn); // desc
  assert.deepEqual(tbodyOrder(host), ["AAA", "AAA", "AA1", "BBB", "CCC"], "descending numbers, nulls STILL last");
  assert.equal(btn.getAttribute("aria-sort"), "descending");
}

// T4) sortRows unit: stability, no mutation of input
{
  const { E } = mountCtx(false, false);
  const rows = [ { k: 2, id: "a" }, { k: 10, id: "b" }, { k: 2, id: "c" }, { k: null, id: "d" } ];
  const before = rows.map((r) => r.id).join(",");
  const asc = E.sortRows(rows, "k", "asc");
  assert.deepEqual(asc.map((r) => r.id), ["a", "c", "b", "d"], "numeric asc, tie keeps order, null last");
  const desc = E.sortRows(rows, "k", "desc");
  assert.deepEqual(desc.map((r) => r.id), ["b", "a", "c", "d"], "desc, null last");
  assert.equal(rows.map((r) => r.id).join(","), before, "input array not mutated");
}

// T5) detail navigation: symbol click opens the existing drawer; watch store untouched
{
  const { api, store, calls } = mountCtx(true, true);
  const host = new NodeStub("div");
  api.mount(host, { result: RESULTS });
  const sym = walk(host).find((n) => n.className === "sc-sym");
  const firstSym = sym.textContent;
  click(sym);
  assert.deepEqual(calls.drawer, [firstSym], "opened the row's own symbol");
  assert.equal(store.size, 0, "detail open never auto-adds to the shortlist");
}

// T6) watch add/remove/reload through the shared contract
{
  const { api, store } = mountCtx(true, true);
  const host = new NodeStub("div");
  api.mount(host, { result: RESULTS });
  const firstWatch = walk(host).find((n) => n.tagName === "button" && n.className === "sc-watch");
  click(firstWatch);
  assert.equal(store.size, 1, "one identity added");
  const label = walk(host).find((n) => n.tagName === "button" && n.className === "sc-watch" && n.getAttribute("data-symbol") === [...store.keys()][0]);
  assert.equal(label.textContent, "Watching ✓", "label reflects the shared store");
  const host2 = new NodeStub("div");
  api.mount(host2, { result: RESULTS }); // reload/round-trip with same store
  const again = walk(host2).find((n) => n.tagName === "button" && n.className === "sc-watch" && n.getAttribute("data-symbol") === [...store.keys()][0]);
  assert.equal(again.textContent, "Watching ✓", "persisted identity shows on remount");
  click(again);
  assert.equal(store.size, 0, "remove works");
}

// T7) duplicate identity: same symbol on two rows never double-adds; identity-based state shows on both
{
  const { api, store } = mountCtx(true, true);
  const host = new NodeStub("div");
  api.mount(host, { result: RESULTS });
  let aaaBtns = walk(host).filter((n) => n.tagName === "button" && n.className === "sc-watch" && n.getAttribute("data-symbol") === "AAA");
  assert.equal(aaaBtns.length, 2, "two rows share the AAA identity");
  click(aaaBtns[0]);
  assert.equal(store.size, 1, "one identity entry only");
  aaaBtns = walk(host).filter((n) => n.tagName === "button" && n.className === "sc-watch" && n.getAttribute("data-symbol") === "AAA");
  aaaBtns.forEach((b) => assert.equal(b.textContent, "Watching ✓", "identity state shows on every row with that symbol"));
  assert.equal(store.size, 1, "still one entry after repaint");
}

// T8) watch-contract absence: buttons render disabled with an honest title
{
  const { api } = mountCtx(false, true);
  const host = new NodeStub("div");
  api.mount(host, { result: RESULTS });
  const btn = walk(host).find((n) => n.className === "sc-watch");
  assert.equal(btn.disabled, true);
  assert.match(btn.getAttribute("title"), /unavailable/);
}

// T9) wiring greps: builder bundles the evaluator before screener; app.js exposes the contract with refusal
{
  const builder = fs.readFileSync(path.join(root, "build_theme_matrix.py"), "utf8");
  const app = fs.readFileSync(path.join(root, "ui/js/app.js"), "utf8");
  assert.match(builder, /screener_eval_js/);
  assert.ok(builder.indexOf("{screener_eval_js}") < builder.indexOf("{screener_js}"), "eval bundled before screener");
  assert.match(app, /window\.SATMAPS_WATCH = Object\.freeze\(/);
  assert.match(app, /return \{ added: false, duplicate: true \}/);
}

console.log("Screener results-mechanics tests: all checks PASS (labeled fixtures only)");
