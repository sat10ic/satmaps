/* Master 4.2 #3 + #4 (V1_MASTER_2026-09-22.md §4.2, TAIL-1) - chart anchor
 * nearest-session fallback + honest layer notes.
 *
 * Runs the REAL ui/js/chart_tv.js in a vm sandbox with a stub DOM (layer pills
 * carry real title attributes, the container tracks children) and a recording
 * 2d context, and proves:
 *   #3 the +/-2-session nearest-session fallback for the AVWAP anchor (EP /
 *      IPO dates) and the base-start anchor, and that the label SAYS so
 *      (' (anchor 1 session off)'); exactly ONE AVWAP line series stays;
 *   #4 'needs 20 bars of history' when Donchian has <20 bars, and 'anchor
 *      unavailable for this symbol' when a named anchor cannot be placed even
 *      with the fallback - on the layer pill's title AND as one small
 *      .cw-layer-note chart-corner element;
 *   the notes clear again when the layer draws / goes off.
 *
 * Lives in the repo tools/ dir; run: node tools/chart_anchor_note_test.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = "C:/Users/satta/Downloads/koreanguy/SatMaps";
const CHART = path.join(REPO, "ui/js/chart_tv.js");

let pass = 0, fail = 0;
function ok(cond, label, extra) {
  if (cond) { pass++; console.log("PASS  " + label); }
  else { fail++; console.log("FAIL  " + label + (extra !== undefined ? "  :: " + JSON.stringify(extra) : "")); }
}
function eq(a, b, label) { ok(JSON.stringify(a) === JSON.stringify(b), label, { got: a, want: b }); }

// ---------------------------------------------------------------- recording ctx
function makeCtx(rec) {
  const c = {};
  const R = (n) => function (...args) { rec.push({ op: n, args: args, fillStyle: c._fill, strokeStyle: c._stroke, lineWidth: c._lw }); };
  ["save", "restore", "setTransform", "clearRect", "fillRect", "strokeRect", "beginPath", "closePath",
   "stroke", "fill", "setLineDash", "clip", "rect", "fillText", "strokeText"].forEach((n) => { c[n] = R(n); });
  c.moveTo = R("moveTo"); c.lineTo = R("lineTo"); c.arc = R("arc");
  c.measureText = (t) => ({ width: String(t).length * 4.4 });
  ["fillStyle", "strokeStyle", "lineWidth", "font", "textAlign", "textBaseline", "globalAlpha"].forEach((p) => {
    let v = null;
    Object.defineProperty(c, p, { get: () => v, set: (nv) => { v = nv; rec.push({ op: "set:" + p, args: [nv] }); } });
  });
  return c;
}

// ---------------------------------------------------------------- stub DOM
function makeEl(tag, w, h) {
  const el = {
    tagName: tag, className: "", style: {}, textContent: "", innerHTML: "",
    width: 0, height: 0, clientWidth: w || 0, clientHeight: h || 0,
    children: [], parentNode: null, attrs: {}, _rec: [],
    getContext() { return this._ctx || (this._ctx = makeCtx(this._rec)); },
    appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
    removeChild(c) { const i = this.children.indexOf(c); if (i >= 0) this.children.splice(i, 1); c.parentNode = null; return c; },
    getBoundingClientRect() { return { width: w || 0, height: h || 0, top: 0, left: 0, right: w || 0, bottom: h || 0 }; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
    removeAttribute(k) { delete this.attrs[k]; },
  };
  return el;
}
function makeContainer(w, h) {
  const c = makeEl("div", w, h);
  Object.defineProperty(c, "innerHTML", {
    get() { return ""; },
    set() { c.children.length = 0; },
  });
  return c;
}
const PILLS = {};
function makePill(layer, title) {
  const p = makeEl("button", 0, 0);
  p.setAttribute("data-layer", layer);
  if (title) p.setAttribute("title", title);
  PILLS[layer] = p;
  return p;
}
const HUD = {};
const documentStub = {
  createElement: (tag) => (tag === "canvas" ? makeEl("canvas", 640, 340) : makeEl(tag, 0, 0)),
  getElementById: (id) => (HUD[id] = HUD[id] || makeEl("span", 0, 0)),
  querySelector: (sel) => {
    const m = /\[data-layer="([^"]+)"\]/.exec(String(sel));
    return m ? (PILLS[m[1]] || null) : null;
  },
};

// ---------------------------------------------------------------- stub LightweightCharts
const LINE_SERIES = [];
function makeSeries(priceToCoord, opts) {
  return {
    opts: opts || {}, visible: true, _setData: [], markers: null, _data: null,
    applyOptions(o) { Object.assign(this.opts, o); Object.assign(this, o); },
    setData(d) { this._setData.push(d); this._data = d; },
    update() {}, setMarkers(m) { this.markers = m; }, setMarkersData(m) { this.markers = m; },
    createPriceLine(o) { return { o }; }, removePriceLine() {},
    priceToCoordinate: priceToCoord || ((p) => p),
  };
}
function makeChartLib() {
  const candle = makeSeries((p) => p);   // y == price
  const vol = makeSeries();
  const lines = [];
  const chart = {
    _ts: {
      logicalToCoordinate: (i) => i * 10,
      subscribeVisibleLogicalRangeChange() {}, applyOptions() {}, fitContent() {}, setVisibleLogicalRange() {},
      options: () => ({ barSpacing: 10 }),
    },
    addCandlestickSeries: () => candle,
    addHistogramSeries: () => vol,
    addLineSeries: (o) => { const s = makeSeries(null, o); lines.push(s); LINE_SERIES.push(s); return s; },
    priceScale: () => ({ applyOptions() {} }),
    timeScale: () => chart._ts,
    paneSize: () => ({ width: 640, height: 170 }),
    subscribeCrosshairMove() {}, unsubscribeCrosshairMove() {}, resize() {}, remove() {}, applyOptions() {},
  };
  return { chart: chart, candle: candle, vol: vol, lines: lines };
}

function loadEngine(container, isWorkspace) {
  const LC = makeChartLib();
  const sandbox = {
    console: console, Math: Math, Number: Number, Array: Array, Object: Object, String: String,
    isFinite: isFinite, Infinity: Infinity, NaN: NaN, Date: Date, JSON: JSON,
    document: documentStub,
    window: {
      devicePixelRatio: 1,
      LightweightCharts: {
        createChart: () => LC.chart,
        CrosshairMode: { Normal: 0 },
        LineStyle: { Solid: 0, Dotted: 1, Dashed: 2 },
      },
      // AVWAP + EMA path (the real artifact always has this module)
      SatMapsIndicators: {
        calculateEMA: (candles, n) => candles.map((c, i) => (i >= n - 1 ? c[3] : null)),
        calculateAVWAP: (candles, anchorIdx) => candles.map((c, i) => (i >= anchorIdx ? c[3] : null)),
      },
    },
  };
  sandbox.window.document = documentStub;
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(CHART, "utf8"), sandbox, { filename: CHART });
  const Engine = sandbox.window.SatMapsTVChart;
  const eng = new Engine(container, { isWorkspace: isWorkspace !== false });   // the pill row belongs to the workspace chart
  eng._lc = LC;
  eng._lines = LC.lines;   // line series created by THIS engine only
  return eng;
}

// ---------------------------------------------------------------- helpers
function quiet(eng) {
  eng.activeLayers.tightzones = false;
  eng.activeLayers.rmvstrip = false;
  eng.activeLayers.squeezedots = false;
  eng.activeLayers.donchian20 = false;
  eng.activeLayers.base = false;
  eng.activeLayers.plan = false;
  eng.activeLayers.ema = false;
  eng.activeLayers.avwap = false;
  return eng;
}
function sessions(n, startISO) {
  const out = [];
  const d = new Date(startISO + "T00:00:00Z");
  while (out.length < n) {
    const dow = d.getUTCDay();
    if (dow !== 0 && dow !== 6) out.push(d.toISOString().substring(0, 10));
    d.setUTCDate(d.getUTCDate() + 1);
  }
  return out;
}
const DATES = sessions(40, "2026-01-05");   // 40 real business days from Mon 2026-01-05
function bars(dates, o, h, l, c) {
  return dates.map((d) => [o || 100, h || 105, l || 90, c || 101, 1000, d]);
}
const notesIn = (container) => container.children.filter((c) => c.className === "cw-layer-note");
const lastMarkerTexts = (eng) => ((eng._lc.candle.markers || []).map((m) => m.text));
const pick = (res) => (res ? { idx: res.idx, off: res.off, exact: res.exact } : null);

ok(/^2026-01-05$/.test(DATES[0]) && /^2026-01-09$/.test(DATES[4]) && /^2026-01-12$/.test(DATES[5]),
  "fixture sanity: session calendar starts Mon 2026-01-05, Fri 01-09 is bar 4, Mon 01-12 is bar 5",
  DATES.slice(0, 6));

// ---------------------------------------------------------------- (a) resolver
console.log("\n=== (a) resolveAnchorIdx: exact match + +/-2-session nearest-session fallback ===");
{
  const container = makeContainer(640, 340);
  const eng = quiet(loadEngine(container));
  const d = DATES.slice(0, 7);   // Mon..Fri, Mon, Tue
  eq(pick(eng.resolveAnchorIdx(d, "2026-01-07")), { idx: 2, off: 0, exact: true }, "a1 exact session date resolves exactly (off 0)");
  eq(pick(eng.resolveAnchorIdx(d, "2026-01-07T09:15:00")), { idx: 2, off: 0, exact: true }, "a2 an ISO timestamp matches its session (substring 0..10)");
  eq(pick(eng.resolveAnchorIdx(d, "2026-01-10")), { idx: 4, off: 1, exact: false }, "a3 Saturday anchor -> nearest session is Fri (bar 4), 1 session off");
  eq(pick(eng.resolveAnchorIdx(d, "2026-01-11")), { idx: 5, off: 1, exact: false }, "a4 Sunday anchor -> nearest session is Mon (bar 5), 1 session off");
  eq(pick(eng.resolveAnchorIdx(["2026-01-08", "2026-01-13"], "2026-01-10")), { idx: 0, off: 1, exact: false },
    "a5 holiday-bridge anchor -> nearest LISTED session (Thu, 2 days away), 1 session off");
  eq(eng.resolveAnchorIdx(d, "2019-01-01"), null, "a6 an anchor far outside the window is NOT resolved (no silent wrong session)");
  eq(eng.resolveAnchorIdx(d, "2026-03-01"), null, "a7 an anchor past the window end is NOT resolved");
  eq(eng.resolveAnchorIdx([], "2026-01-05"), null, "a8 empty session list -> null");
  eq(eng.resolveAnchorIdx(d, ""), null, "a9 empty anchor date -> null");
  eq(eng.resolveAnchorIdx(d, null), null, "a10 null anchor date -> null");
}

// ---------------------------------------------------------------- (b) AVWAP anchor label
console.log("\n=== (b) AVWAP anchor: nearest-session fallback + the '(anchor N session(s) off)' note ===");
{
  const container = makeContainer(640, 340);
  const eng = quiet(loadEngine(container));
  eng.activeLayers.avwap = true;
  eng.renderStock({ s: "AAA", epCatalyst: { session: "2026-01-10", period: "Q2" } }, bars(DATES));
  const t1 = lastMarkerTexts(eng);
  eq(t1.filter((t) => /^EP Q2 \(anchor 1 session off\)$/.test(t)).length, 1,
    "b1 EP on a non-session day (Sat 01-10) anchors to Fri 01-09 and the label SAYS ' (anchor 1 session off)'", t1);
  eq(eng.activeAnchorLabel, "EP Q2 (anchor 1 session off)", "b2 the engine's active anchor label carries the note");
  ok(String(HUD["cw-hud-ema"].innerHTML).indexOf("EP Q2 (anchor 1 session off)") !== -1,
    "b3 the HUD AVWAP readout shows the same anchored label", HUD["cw-hud-ema"].innerHTML);
  eq(eng.activeAnchorType, "EP", "b4 the anchor type stays EP (the fallback did not re-anchor to the 40D low)");

  eng.renderStock({ s: "AAA", epCatalyst: { session: "2026-01-09", period: "Q2" } }, bars(DATES));
  eq(lastMarkerTexts(eng).filter((t) => t === "EP Q2").length, 1,
    "b5 EP on a real session day keeps the plain label (no note)", lastMarkerTexts(eng));

  eng.renderStock({ s: "AAA", epCatalyst: { session: "2025-06-01", period: "Q2" } }, bars(DATES));
  const t3 = lastMarkerTexts(eng);
  ok(t3.length === 1 && /^40D Low /.test(t3[0]) && t3[0].indexOf("session off") === -1,
    "b6 an EP date outside the window falls back to the 40D-low anchor with NO false off-note", t3);

  eng.renderStock({ s: "AAA", listed: "2026-01-10", ipo: true, epCatalyst: null }, bars(DATES));
  eq(lastMarkerTexts(eng).filter((t) => /^IPO Listing \(anchor 1 session off\)$/.test(t)).length, 1,
    "b7 an IPO listing date on a non-session day gets the same fallback + note", lastMarkerTexts(eng));

  const avwapSeries = eng._lines.filter((s) => s.opts && s.opts.title === "AVWAP");
  eq(avwapSeries.length, 1, "b8 exactly ONE AVWAP line series exists on the engine");
  eq(avwapSeries[0]._setData.length, 4, "b9 the one AVWAP series is re-fed once per render (still one line)");
  const fed = avwapSeries[0]._setData[avwapSeries[0]._setData.length - 1];
  ok(Array.isArray(fed) && fed.length > 1 && fed.every((p) => typeof p.value === "number"),
    "b10 the AVWAP series data is one plain value-per-bar line", fed && fed.length);
}

// ---------------------------------------------------------------- (c) base-start anchor marker
console.log("\n=== (c) base-start anchor: same fallback, note on the marker text ===");
{
  const container = makeContainer(640, 340);
  const eng = quiet(loadEngine(container));
  eng.activeLayers.base = true;
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2026-01-10" }, bars(DATES));
  eq(lastMarkerTexts(eng).filter((t) => t === "base start (anchor 1 session off)").length, 1,
    "c1 base-start on a Saturday -> marker at Fri 01-09, text says ' (anchor 1 session off)'", lastMarkerTexts(eng));
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2026-01-09", baseYoung: true }, bars(DATES));
  eq(lastMarkerTexts(eng).filter((t) => t === "base start \u00b7 young").length, 1,
    "c2 an exact base-start keeps the shipped marker text (young tag preserved)", lastMarkerTexts(eng));
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2026-01-10", baseYoung: true }, bars(DATES));
  eq(lastMarkerTexts(eng).filter((t) => t === "base start \u00b7 young (anchor 1 session off)").length, 1,
    "c3 young + fallback compose in one marker text", lastMarkerTexts(eng));
}

// ---------------------------------------------------------------- (d) Donchian note
console.log("\n=== (d) layer note: Donchian with <20 bars ===");
{
  const DONCH_TITLE = "Donchian 20 high/low channel (display-only)";
  const container = makeContainer(640, 340);
  makePill("donchian20", DONCH_TITLE);
  makePill("base", null);   // shell.html ships the Base Box pill without a title
  const eng = quiet(loadEngine(container));
  eng.activeLayers.donchian20 = true;
  eng.candleData = DATES.slice(0, 19).map((t) => ({ time: t, high: 101, low: 99 }));
  eng.currentStock = { s: "AAA" };
  container.children.forEach((c) => { if (c._rec) c._rec.length = 0; });
  eng.drawDonchian20();
  eq(notesIn(container).length, 1, "d1 ON + 19 bars -> exactly one .cw-layer-note element exists");
  eq(notesIn(container)[0].textContent, "needs 20 bars of history (has 19)", "d2 the note text is the honest reason");
  ok(String(PILLS.donchian20.getAttribute("title")).indexOf("needs 20 bars of history") !== -1,
    "d3 the layer pill's title carries the same note", PILLS.donchian20.getAttribute("title"));
  eq(container.children.filter((c) => c._rec).reduce((n, c) => n + c._rec.length, 0), 0,
    "d4 the layer drew no canvas op (no fake bars)");
  ok(notesIn(container)[0].parentNode === container, "d5 the note sits in the chart container");
  eq(notesIn(container)[0].style.pointerEvents, "none", "d6 the note never eats pointer events");

  eng.candleData = DATES.slice(0, 25).map((t) => ({ time: t, high: 101, low: 99 }));
  eng.drawDonchian20();
  eq(notesIn(container).length, 0, "d7 25 bars -> the note element is dropped");
  eq(PILLS.donchian20.getAttribute("title"), DONCH_TITLE, "d8 the pill title is restored to the shipped text");

  eng.activeLayers.donchian20 = false;
  eng.candleData = DATES.slice(0, 19).map((t) => ({ time: t, high: 101, low: 99 }));
  eng.drawDonchian20();
  eq(notesIn(container).length, 0, "d9 layer OFF -> no note (nothing claims to be missing)");

  eng.activeLayers.donchian20 = true;
  eng.candleData = [];
  eng.drawDonchian20();
  eq(notesIn(container).length === 1 && notesIn(container)[0].textContent === "needs 20 bars of history (has 0)",
    true, "d10 empty candle buffer -> the note says it (has 0)", notesIn(container).map((n) => n.textContent));
}

// ---------------------------------------------------------------- (e) anchor-unavailable note
console.log("\n=== (e) layer note: an anchor that cannot be placed even with the fallback ===");
{
  const container = makeContainer(640, 340);
  makePill("donchian20", "Donchian 20 high/low channel (display-only)");
  makePill("base", null);
  const eng = quiet(loadEngine(container));
  eng.activeLayers.base = true;

  // (e1) anchor named, but it cannot be placed on this session window
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2019-01-01" }, bars(DATES));
  eq(notesIn(container).length, 1, "e1 a named but unplaceable base-start anchor raises one note");
  eq(notesIn(container)[0].textContent, "anchor unavailable for this symbol", "e2 the note wording is the honest one");
  eq(PILLS.base.getAttribute("title"), "anchor unavailable for this symbol",
    "e3 the Base Box pill (no shipped title) carries the note alone");
  container.children.forEach((c) => { if (c._rec) c._rec.length = 0; });
  eng.drawBaseBox();
  const boxOps = container.children.filter((c) => c._rec).reduce((a, c) => a.concat(c._rec), [])
    .filter((o) => o.op === "fillRect" || o.op === "strokeRect" || o.op === "lineTo");
  eq(boxOps.length, 0, "e4 no base box is painted for an unplaceable anchor (nothing invented)");

  // (e5) the fallback rescues a non-session anchor -> box drawn on the nearest session, no note
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2026-01-10" }, bars(DATES));
  eq(notesIn(container).length, 0, "e5 a fallback-resolved anchor leaves no note");
  container.children.forEach((c) => { if (c._rec) c._rec.length = 0; });
  eng.drawBaseBox();
  const fills = container.children.filter((c) => c._rec).reduce((a, c) => a.concat(c._rec), []).filter((o) => o.op === "fillRect");
  eq(fills.length, 1, "e6 the base box paints once for a fallback-resolved anchor");
  eq(fills[0].args[0], 35, "e7 the box's left edge sits on the nearest session (bar 4 -> x = 4*10 - 5px half-bar pad)");

  // (e8) layer OFF -> no note even when the anchor is unplaceable
  eng.activeLayers.base = false;
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2019-01-01" }, bars(DATES));
  eq(notesIn(container).length, 0, "e8 Base Box layer OFF -> no note (the note is for a layer that is ON)");

  // (e9) no anchor named at all -> nothing claimed
  eng.activeLayers.base = true;
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95 }, bars(DATES));
  eq(notesIn(container).length, 0, "e9 a row with no baseStart claims nothing and stays silent");

  // (e9b) an intraday buffer is a different frame, not a session-window failure
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2026-01-09" }, bars(DATES));
  eng.renderIntraday([[1700000000, 100, 105, 90, 101, 1000]]);
  eng.drawBaseBox();
  eq(notesIn(container).length, 0, "e9b intraday minute bars raise no session-anchor note (different frame)");

  // (e10) two notes at once -> ONE element, both reasons visible
  eng.renderStock({ s: "AAA", baseHi: 110, baseLo: 95, baseStart: "2019-01-01" }, bars(DATES));
  eng.activeLayers.donchian20 = true;
  eng.candleData = DATES.slice(0, 12).map((t) => ({ time: t, high: 101, low: 99 }));
  eng.drawDonchian20();
  eq(notesIn(container).length, 1, "e10 two failing layers still produce exactly ONE note element");
  eq(notesIn(container)[0].textContent,
    "anchor unavailable for this symbol \u00b7 needs 20 bars of history (has 12)",
    "e11 both reasons ride the one note, joined", notesIn(container)[0].textContent);
  ok(String(PILLS.donchian20.getAttribute("title")).indexOf("needs 20 bars of history") !== -1 &&
     String(PILLS.base.getAttribute("title")).indexOf("anchor unavailable for this symbol") !== -1,
    "e12 each layer's pill title carries its own reason");

  // (e13) the note element goes with the chart
  eng.destroy();
  eq(notesIn(container).length, 0, "e13 destroy() removes the note element with the chart");
}

// ---------------------------------------------------------------- (f) two engines, one pill row
console.log("\n=== (f) drawer vs workspace engine: the shared pill row is workspace-only ===");
{
  const container = makeContainer(640, 340);
  const DONCH_TITLE = "Donchian 20 high/low channel (display-only)";
  makePill("donchian20", DONCH_TITLE);
  makePill("base", null);
  const drawer = quiet(loadEngine(container, false));   // the drawer chart engine
  drawer.activeLayers.donchian20 = true;
  drawer.candleData = DATES.slice(0, 19).map((t) => ({ time: t, high: 101, low: 99 }));
  drawer.currentStock = { s: "AAA" };
  drawer.drawDonchian20();
  eq(notesIn(container).length, 1, "f1 the drawer engine still shows its own chart-corner note");
  eq(PILLS.donchian20.getAttribute("title"), DONCH_TITLE,
    "f2 the drawer engine does NOT rewrite the workspace pill row", PILLS.donchian20.getAttribute("title"));
}

console.log("\nRECEIPT: " + pass + " passed, " + fail + " failed  (chart_tv.js=" + CHART + ")");
process.exit(fail ? 1 : 0);
