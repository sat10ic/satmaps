"use strict";
/* S-38 admitted-path DOM tests (VM, no browser): the embedded payload path, result
 * interactions (counts/states, detail nav, shortlist handoff, freshness label) and the
 * honest disabled fallback. The REAL scan payload is read from disk; the missing-data
 * states are exercised with a LABELED FIXTURE (test-only, never product data).
 * Run: <codex-node> tools/s38_quant_admitted_test.cjs */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const payloadPath = path.join(root, "design/data/S38_QUANT_SCAN_2026-10-01.json");
assert.ok(fs.existsSync(payloadPath), "real scan payload missing: " + payloadPath);
const PAYLOAD_TEXT = fs.readFileSync(payloadPath, "utf8");
const PAYLOAD = JSON.parse(PAYLOAD_TEXT);

class NodeStub {
  constructor(tag) {
    this.tagName = tag; this.children = []; this.attrs = {}; this.dataset = {};
    this.className = ""; this.text = ""; this.handlers = {}; this.disabled = false; this.hidden = false;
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
const walk = (n, out = []) => { out.push(n); (n.children || []).forEach((c) => walk(c, out)); return out; };
const click = (n) => (n.handlers.click || []).forEach((f) => f({ preventDefault() {} }));
const byClass = (host, cls) => walk(host).filter((n) => n.className === cls || String(n.className).split(" ").indexOf(cls) >= 0);
const text = (n) => n.textContent;

function mountCtx(withWatch, withDrawer, payloadText) {
  const store = new Map();
  const calls = { drawer: [] };
  const watch = withWatch ? Object.freeze({
    list: () => [...store.keys()],
    has: (s) => store.has(String(s)),
    add: (s) => { if (store.has(String(s))) return { added: false, duplicate: true }; store.set(String(s), true); return { added: true, duplicate: false }; },
    remove: (s) => { if (!store.has(String(s))) return { removed: false }; store.delete(String(s)); return { removed: true }; },
  }) : undefined;
  const embedded = payloadText === undefined ? null : { textContent: payloadText };
  const context = {
    window: { SATMAPS_WATCH: watch, openDrawer: withDrawer ? (s) => calls.drawer.push(s) : undefined },
    document: {
      createElement: (tag) => new NodeStub(tag),
      getElementById: (id) => (id === "screener-quant-result" ? embedded : null),
    },
    Object, String, Array, Number, Boolean, JSON, Math,
  };
  vm.runInNewContext(fs.readFileSync(path.join(root, "ui/js/screener_eval.js"), "utf8"), context);
  vm.runInNewContext(fs.readFileSync(path.join(root, "ui/js/screener.js"), "utf8"), context);
  return { api: context.window.SATMAPS_SCREENER, store, calls };
}

const recomputeCounts = (rows) => {
  const c = { matched: 0, notMatched: 0, unavailable: 0, error: 0 };
  rows.forEach((r) => {
    if (r.outcome === "true") c.matched++;
    else if (r.outcome === "false") c.notMatched++;
    else if (r.outcome === "unavailable") c.unavailable++;
    else c.error++;
  });
  return c;
};
const countsLine = (c, total) => "matched " + c.matched + " · not matched " + c.notMatched +
  " · unavailable " + c.unavailable + " · error " + c.error +
  " · evaluated " + (c.matched + c.notMatched) + " of " + total;

let checks = 0;
const ok = (cond, msg) => { assert.ok(cond, msg); checks++; };

// ============================ A. real payload via the EMBEDDED script path ============================
{
  const { api, store, calls } = mountCtx(true, true, PAYLOAD_TEXT);
  const host = new NodeStub("div");
  api.mount(host); // product path: no opts -> embedded payload
  const nodes = walk(host);
  const t = text(host);

  // provenance: version/source/universe/timeframe/required fields/data-through + readable rule summary
  ok(t.indexOf("Version 1.0") >= 0, "A: preset version missing");
  ok(t.indexOf("https://chartink.com/screener/quant") >= 0, "A: source missing");
  ok(t.indexOf("NSE stock futures - master-built dated universe") >= 0, "A: universe provenance missing");
  ok(t.indexOf("15-minute candles") >= 0, "A: timeframe missing");
  ok(t.indexOf("O1, H1, L1, C1, C2") >= 0, "A: required fields missing");
  ok(t.indexOf("2026-10-01") >= 0, "A: data-through missing");
  ok(t.indexOf("Admitted") >= 0, "A: admission stamp missing");
  ok(t.indexOf("DEC-085") >= 0, "A: admission provenance (DEC-085) missing from tooltip");
  ok(t.indexOf("first 15-minute close ≤ open × 1.5") >= 0, "A: readable rule summary missing");
  ok(t.indexOf("Freshness: unverified") >= 0, "A: honest freshness label missing");

  // counts: rendered line equals an independent recomputation from the payload rows
  const rc = recomputeCounts(PAYLOAD.rows);
  const expectLine = countsLine(rc, PAYLOAD.rows.length);
  const countsNode = byClass(host, "sc-results-counts")[0];
  ok(countsNode && text(countsNode) === expectLine, "A: counts line mismatch: " + (countsNode && text(countsNode)));

  // one population: rows == cards == payload rows
  const trs = nodes.filter((n) => n.tagName === "tr");
  ok(trs.length === PAYLOAD.rows.length + 1, "A: table rows != payload rows (header included)");
  ok(byClass(host, "sc-card").length === PAYLOAD.rows.length, "A: cards != rows");
  ok(t.indexOf("unavailable (unknown)") >= 0 && t.indexOf("error (failed)") >= 0, "A: legend vocabulary missing");

  // states: matched rows render as matched; every state cell is a control
  const matchedRows = PAYLOAD.rows.filter((r) => r.outcome === "true");
  const domMatched = nodes.filter((n) => n.tagName === "tr" && n.getAttribute("data-outcome") === "true");
  ok(matchedRows.length === 6 && domMatched.length === 6, "A: matched row count mismatch");
  ok(byClass(host, "sc-state").length === PAYLOAD.rows.length, "A: state cells missing");

  // detail from a card: actual dated candles + rule/shape/performance separation
  const m = matchedRows[0];
  const card = byClass(host, "sc-card").find((n) => n.getAttribute("data-symbol") === m.symbol);
  click(card);
  const detail = byClass(host, "sc-detail")[0];
  const dt = text(detail);
  ok(detail.hidden === false, "A: detail did not open from the card");
  ok(dt.indexOf(m.symbol) >= 0, "A: detail symbol missing");
  ok(dt.indexOf("Actual dated candles — session 2026-10-01") >= 0, "A: actual dated candles heading missing");
  ok(dt.indexOf("09:15–09:30") >= 0, "A: first bar time missing");
  ok(dt.indexOf(String(m.bar1.open)) >= 0 && dt.indexOf(String(m.bar1.close)) >= 0, "A: actual bar1 values missing");
  ok(dt.indexOf(String(m.C2)) >= 0, "A: C2 value missing");
  ok(dt.indexOf("Rule match") >= 0 && dt.indexOf("Shape description") >= 0 && dt.indexOf("Tested performance") >= 0,
    "A: rule/shape/performance sections missing");
  ok(dt.indexOf("NOT EVALUATED") >= 0, "A: tested performance must be NOT EVALUATED");
  ok(dt.indexOf("All session candles (26 bars)") >= 0, "A: full session candle disclosure missing");
  ok(dt.indexOf(String(m.legs.leg2.ratio)) >= 0, "A: leg2 ratio value missing from detail");

  // detail actions: open stock detail + shortlist with source/session identity
  // (futures rows hand off through their underlying equity — labeled in the button)
  const openBtn = byClass(detail, "sc-detail-open")[0];
  ok(text(openBtn).indexOf(m.underlying) >= 0, "A: detail open button must label the underlying handoff");
  click(openBtn);
  ok(calls.drawer[calls.drawer.length - 1] === m.underlying, "A: detail did not open the existing stock detail (underlying)");
  const dWatch = byClass(detail, "sc-watch")[0];
  ok(dWatch.getAttribute("data-source") === "quant-chartink-v1" && dWatch.getAttribute("data-session") === "2026-10-01",
    "A: detail watch button missing source/session identity");
  ok(dWatch.getAttribute("data-watch-symbol") === m.underlying, "A: detail watch identity must be the underlying");
  click(dWatch);
  ok(store.has(m.underlying), "A: detail watch did not add the underlying to the shortlist");
  click(dWatch);
  ok(!store.has(m.underlying), "A: detail watch did not remove from the shortlist");

  // table: symbol click opens the existing detail (underlying); watch carries source/session; no auto-add
  const symCell = byClass(host, "sc-sym")[0];
  const symName = text(symCell);
  const payloadRow = PAYLOAD.rows.find((r) => r.symbol === symName);
  ok(payloadRow && payloadRow.underlying, "A: first table row must map to a payload row with an underlying");
  const before = store.size;
  click(symCell);
  ok(calls.drawer[calls.drawer.length - 1] === payloadRow.underlying,
    "A: symbol cell did not open the existing stock detail (underlying)");
  ok(store.size === before, "A: opening detail mutated the shortlist");
  const wbtn = byClass(host, "sc-watch").find((n) => n.getAttribute("data-symbol") === symName);
  ok(wbtn.getAttribute("data-source") === "quant-chartink-v1" && wbtn.getAttribute("data-session") === "2026-10-01",
    "A: watch button missing source/session identity");
  ok(wbtn.getAttribute("data-watch-symbol") === payloadRow.underlying, "A: watch identity must be the underlying");
  click(wbtn);
  ok(store.has(payloadRow.underlying) && store.size === before + 1, "A: watch add failed");
  click(wbtn);
  ok(!store.has(payloadRow.underlying), "A: watch remove failed");

  // typed sort: C2 header click sorts ascending, click again descending
  const c2btn = walk(host).find((n) => n.tagName === "button" && n.getAttribute("data-key") === "C2");
  const resultsRows = () => {
    const table = walk(host).find((n) => n.tagName === "table" && n.className === "sc-table");
    const tbody = table.children.find((c) => c.tagName === "tbody");
    return tbody.children;
  };
  const c2col = () => resultsRows().map((tr) => Number(tr.children[6].textContent));
  click(c2btn);
  const asc = c2col();
  ok(asc.every((v, i) => i === 0 || asc[i - 1] <= v), "A: C2 asc not sorted");
  ok(c2btn.getAttribute("aria-sort") === "ascending", "A: aria-sort asc missing");
  click(c2btn);
  const desc = c2col();
  ok(desc.every((v, i) => i === 0 || desc[i - 1] >= v), "A: C2 desc not sorted");
  ok(c2btn.getAttribute("aria-sort") === "descending", "A: aria-sort desc missing");
}

// ============================ B. duplicate identity never double-adds (labeled fixture) ============================
{
  const FX2 = {
    label: "LABELED FIXTURE — test-only, never product data",
    status: "admitted", session: "2026-10-01",
    preset: { id: "quant-chartink-v1", version: "1.0", name: "Quant", source: "s", sourceChecked: "2026-10-02", timeframe: "15-minute candles", fields: ["O1", "H1", "L1", "C1", "C2"] },
    universe: { kind: "LABELED FIXTURE universe", memberCount: 2, asOf: "2026-10-01", expiries: { "2026-10-27": 2 } },
    freshness: { class: "unverified", note: "fixture note" },
    scan: { gate: "fixture", requested: 2, withCandles: 2, candlesFetched: 4 },
    columns: [{ key: "symbol", label: "Symbol" }, { key: "state", label: "Rule state" }],
    rows: [
      { symbol: "DUPSYM", outcome: "true", state: "matched" },
      { symbol: "DUPSYM", outcome: "false", state: "not matched" },
    ],
    counts: { matched: 1, notMatched: 1, unavailable: 0, error: 0, evaluated: 2, total: 2 },
  };
  const { api, store } = mountCtx(true, true, undefined);
  const host = new NodeStub("div");
  api.mount(host, { result: FX2 });
  const dups = byClass(host, "sc-watch").filter((n) => n.getAttribute("data-symbol") === "DUPSYM");
  ok(dups.length === 2, "B: duplicate identity fixture needs two rows");
  click(dups[0]);
  ok(store.size === 1, "B: duplicate identity double-added");
  const dups2 = byClass(host, "sc-watch").filter((n) => n.getAttribute("data-symbol") === "DUPSYM");
  ok(dups2.every((b) => text(b) === "Watching ✓"), "B: identity state did not show on every row");
  ok(store.size === 1, "B: duplicate add appended a second entry");
}

// ============================ C. labeled fixture: missing-data states render honestly ============================
{
  const FX = {
    label: "LABELED FIXTURE — test-only, never product data",
    status: "admitted", session: "2026-10-01",
    preset: { id: "quant-chartink-v1", version: "1.0", name: "Quant", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02", timeframe: "15-minute candles", fields: ["O1", "H1", "L1", "C1", "C2"] },
    universe: { kind: "LABELED FIXTURE universe", memberCount: 4, asOf: "2026-10-01", expiries: { "2026-10-27": 4 } },
    freshness: { class: "unverified", note: "fixture note" },
    scan: { gate: "fixture", requested: 4, withCandles: 2, candlesFetched: 52 },
    columns: [{ key: "symbol", label: "Symbol" }, { key: "state", label: "Rule state" }, { key: "O1", label: "O1" }, { key: "C2", label: "C2" }],
    rows: [
      { symbol: "FIXA", outcome: "true", state: "matched", O1: 100, H1: 103, L1: 98, C1: 101, C2: 105, shape: "fixture shape A", legs: null },
      { symbol: "FIXB", outcome: "false", state: "not matched", O1: 100, H1: 103, L1: 90, C1: 160, C2: 105, shape: "fixture shape B", legs: null },
      { symbol: "FIXC", outcome: "unavailable", state: "unavailable", reason: "no_candles_for_session" },
      { symbol: "FIXD", outcome: "error", state: "error", reason: "zero_denominator" },
    ],
    counts: { matched: 1, notMatched: 1, unavailable: 1, error: 1, evaluated: 2, total: 4 },
  };
  const { api } = mountCtx(true, true, undefined);
  const host = new NodeStub("div");
  api.mount(host, { result: FX });
  const t = text(host);
  ok(t.indexOf(countsLine(recomputeCounts(FX.rows), 4)) >= 0, "C: fixture counts line wrong");
  const states = byClass(host, "sc-state").map((n) => text(n));
  ok(JSON.stringify(states) === JSON.stringify(["matched", "not matched", "unavailable", "error"]),
    "C: state labels wrong: " + JSON.stringify(states));

  // detail for the missing-data row: reason + no fake candles + tested performance NOT EVALUATED
  const cCard = byClass(host, "sc-card").find((n) => n.getAttribute("data-symbol") === "FIXC");
  click(cCard);
  const dt = text(byClass(host, "sc-detail")[0]);
  ok(dt.indexOf("No candles available") >= 0 && dt.indexOf("No 15-minute candles were returned") >= 0,
    "C: unavailable reason missing from detail");
  ok(dt.indexOf("NOT EVALUATED") >= 0, "C: unavailable detail lost the performance disclaimer");

  // detail for the error row: zero-denominator reason
  const dCard = byClass(host, "sc-card").find((n) => n.getAttribute("data-symbol") === "FIXD");
  click(dCard);
  const dt2 = text(byClass(host, "sc-detail")[0]);
  ok(dt2.indexOf("zero") >= 0 && dt2.indexOf("undefined") >= 0, "C: zero-denominator reason missing");
}

// ============================ D. honest disabled fallback ============================
{
  const { api } = mountCtx(true, true, PAYLOAD_TEXT);
  const host = new NodeStub("div");
  api.mount(host, { result: null }); // explicit null overrides the embedded payload
  const nodes = walk(host);
  ok(text(host).indexOf("This is not a zero-match result") >= 0, "D: disabled disclaimer missing");
  ok(nodes.filter((n) => n.tagName === "table").length === 0, "D: table rendered while disabled");
  ok(nodes.filter((n) => n.tagName === "button").length === 0, "D: buttons rendered while disabled");
}

// ============================ E. wiring greps ============================
{
  const builder = fs.readFileSync(path.join(root, "build_theme_matrix.py"), "utf8");
  const scr = fs.readFileSync(path.join(root, "ui/js/screener.js"), "utf8");
  const css = fs.readFileSync(path.join(root, "ui/css/app.css"), "utf8");
  ok(builder.indexOf("--screener-result") >= 0, "E: builder flag missing");
  ok(builder.indexOf('id="screener-quant-result"') >= 0, "E: builder payload script id missing");
  ok(scr.indexOf('getElementById("screener-quant-result")') >= 0, "E: screener payload read missing");
  ok(css.indexOf(".sc-detail") >= 0 && css.indexOf(".sc-freshness") >= 0, "E: detail/freshness CSS missing");
}

console.log("S-38 admitted-path DOM tests: " + checks + " checks PASS (real payload + labeled fixtures)");
