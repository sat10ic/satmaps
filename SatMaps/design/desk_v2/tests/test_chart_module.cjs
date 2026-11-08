"use strict";
/**
 * test_chart_module.cjs - Desk v2 central price chart module (INTERFACES.md section 3, frozen).
 *
 * CONTRACT UNDER TEST (design/desk_v2/INTERFACES.md section 3, plus SPEC section 5
 * "Central price chart" and section 4.2 "Shared selection and inputs"):
 *   1. UMD factory DeskV2Chart; module.exports = factory(); no DOM at import time.
 *   2. create(container, options) -> { render(vm), destroy() }; options.onReadout(entry|null).
 *   3. vm values are source-verbatim; the module formats, it never computes a metric.
 *   4. ONE AVWAP maximum - a second avwap overlay is refused with a RECORDED reason.
 *   5. RMV tags: discrete T/U glyphs, each with <title> text, display-only: never a trigger,
 *      never a band/rect shading the plot.
 *   6. Pointer scrub AND arrow-key scrub both drive onReadout with the bar {t,o,h,l,c,v}
 *      verbatim (same object, no copy, no rounding).
 *   7. hover = 1px outline ONLY (no label); selection = 2px outline + text label;
 *      aria-selected true only for the selection.
 *   8. Keyboard parity: chart region tabindex=0; ArrowRight/Left move the scrub index;
 *      Home/End jump to first/last.
 *   9. prefers-reduced-motion (matchMedia) removes the 120ms selection snap transition.
 *  10. No animation loop; deterministic markup (no Date.now / Math.random / timers);
 *      render(vm) twice -> identical outerHTML; the vm is never mutated.
 *  11. Candles by shape: up bars hollow (fill none), down bars filled, wick kept.
 *  12. baseBounds: source-verbatim hi/lo reference lines; null renders an honest
 *      "not supplied" note and no line. No depth/base % label exists (SPEC section 8
 *      stop condition: 7.31% vs 6.8% unreconciled).
 *
 * FIXTURE - read verbatim from the frozen stores; no invented market values:
 *   bars       <- design/prototype/rts_ohlc.js   window.RTS_OHLC.bars[symbol]
 *                 (33 rows per symbol; the 2026-09-11 row is duplicated in source and must be
 *                 rendered AS GIVEN - the module marks, it does not dedupe)
 *   rmvTags    <- design/prototype/rts_metrics.js window.RTS_METRICS.symbols[symbol].rmvMarkers
 *                 (state TIGHT -> 'T', ULTRA -> 'U'; v verbatim)
 *   baseBounds <- design/prototype/rts_data.js   window.RTS.units[].base_hi / base_lo (verbatim)
 *   overlays   <- TEST FIXTURES ONLY: no MA or AVWAP series exists in the frozen stores, so the
 *                 one 'ma' and the one 'avwap' overlay are plain running means of the source
 *                 closes (5 and 10 sessions) whose label/provenance text says exactly that. They
 *                 are fixtures for rendering the declared overlay kinds, not production AVWAPs.
 *   symbol     <- deterministic pick: the symbol with the most rmvMarkers whose dates are inside
 *                 the session bars, ties broken by store order (today: BAFNAPH).
 *
 * Run: node design/desk_v2/tests/test_chart_module.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium from ../unidesk_terminal/node_modules (no jsdom dependency).
 */
const path = require("path");
const fs = require("fs");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const CHART = path.join(SATMAPS, "design", "desk_v2", "modules", "chart.js");
const PROTO = path.join(SATMAPS, "design", "prototype");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function eq(actual, expected, msg) {
  const a = JSON.stringify(actual), b = JSON.stringify(expected);
  ok(a === b, msg + (a === b ? "" : " (got " + a + ", expected " + b + ")"));
}
function section(t) { console.log("\n--- " + t + " ---"); }

/* ---------------------------------------------------------------- fixture */

function loadStore(file, marker) {
  const text = fs.readFileSync(path.join(PROTO, file), "utf8");
  const i = text.indexOf(marker);
  if (i < 0) throw new Error(marker + " not found in design/prototype/" + file);
  return JSON.parse(text.slice(i + marker.length).replace(/;\s*$/, ""));
}

function pickSymbol(ohlc, metrics) {
  let best = null;
  for (const s of Object.keys(ohlc.bars)) {
    const bars = ohlc.bars[s];
    const dates = new Set(bars.map((b) => b.t));
    const markers = (((metrics.symbols || {})[s] || {}).rmvMarkers || []);
    const placed = markers.filter((m) => dates.has(m.date));
    if (!best || placed.length > best.placed.length) best = { symbol: s, bars, markers, placed };
  }
  return best;
}

/* rolling mean of the source closes - TEST FIXTURE only, declared as such in the label */
function fixtureOverlay(kind, id, label, bars, window) {
  const points = [];
  for (let i = window - 1; i < bars.length; i++) {
    let sum = 0;
    for (let k = i - window + 1; k <= i; k++) sum += bars[k].c;
    points.push({ t: bars[i].t, v: Math.round((sum / window) * 100) / 100 });
  }
  return { kind, id, label, points, provenance: "TEST FIXTURE (rolling mean of source closes) - not a production " + kind.toUpperCase() };
}

const HARNESS = '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>desk v2 chart harness</title>'
  + '<style>html,body{margin:0;padding:0;background:#0b0e13;color:#e6edf3;'
  + 'font:16px/1.4 system-ui,sans-serif}.dv2-chart-svg{display:block;width:960px;height:auto}</style>'
  + '</head><body><div id="host"></div></body></html>';

/* page-side helpers, installed once per page (no node closures) */
function pageSetup(vm) {
  const host = document.getElementById("host");
  window.__vm = vm;
  window.__vmSnapshot = JSON.stringify(vm);
  window.__readouts = [];
  window.__chart = window.DeskV2Chart.create(host, {
    onReadout: function (e) { window.__readouts.push(e === null ? null : e); }
  });
  window.__chart.render(vm);
  /* a second host + instance for the refusal / empty-vm / destroy checks */
  const host2 = document.createElement("div");
  host2.id = "host2";
  document.body.appendChild(host2);
  window.__q = function (s, root) { return (root || document).querySelector(s); };
  window.__qa = function (s, root) { return Array.from((root || document).querySelectorAll(s)); };
  window.__chartFacts = function (rootSel) {
    const root = document.querySelector(rootSel || '[data-v2-module="chart"]');
    if (!root) return { missing: true };
    const one = function (sel) { return root.querySelector(sel); };
    const attr = function (el, name) { return el ? el.getAttribute(name) : "@no-el"; };
    const outline = function (role) {
      const el = root.querySelector('[data-v2-role="' + role + '"]');
      return el ? {
        strokeWidth: el.getAttribute("stroke-width"),
        fill: el.getAttribute("fill"),
        ariaSelected: el.getAttribute("aria-selected")
      } : null;
    };
    const group = function (part) {
      const g = one('[data-v2-part="' + part + '"]');
      return g ? {
        active: g.getAttribute("data-v2-active"),
        index: g.getAttribute("data-v2-index"),
        visibility: g.getAttribute("visibility"),
        transform: g.getAttribute("transform"),
        textCount: g.querySelectorAll("text").length,
        label: (function () { const t = g.querySelector('[data-v2-part="selection-label"]'); return t ? t.textContent : null; }()),
        style: g.getAttribute("style")
      } : null;
    };
    return {
      motion: root.getAttribute("data-v2-motion"),
      state: root.getAttribute("data-v2-state"),
      symbol: root.getAttribute("data-v2-symbol"),
      session: root.getAttribute("data-v2-session"),
      svgTabindex: attr(one('[data-v2-part="chart"]'), "tabindex"),
      svgRole: attr(one('[data-v2-part="chart"]'), "role"),
      svgLabel: attr(one('[data-v2-part="chart"]'), "aria-label"),
      viewBox: attr(one('[data-v2-part="chart"]'), "viewBox"),
      preserveAspectRatio: attr(one('[data-v2-part="chart"]'), "preserveAspectRatio"),
      readoutRole: attr(one('[data-v2-part="readout"]'), "role"),
      readoutLive: attr(one('[data-v2-part="readout"]'), "aria-live"),
      readoutText: one('[data-v2-part="readout"]') ? one('[data-v2-part="readout"]').textContent : null,
      readoutIndex: attr(one('[data-v2-part="readout"]'), "data-v2-index"),
      volScale: (function () { const t = one('[data-v2-part="volscale"]'); return t ? t.textContent : null; })(),
      volBars: root.querySelectorAll('[data-v2-part="vol"]').length,
      candles: root.querySelectorAll('[data-v2-part="candle"]').length,
      avwap: root.querySelectorAll('[data-v2-avwap="1"]').length,
      avwapIds: Array.from(root.querySelectorAll('[data-v2-avwap="1"]')).map(function (g) { return g.getAttribute("data-id"); }),
      avwapLabels: Array.from(root.querySelectorAll('[data-v2-avwap="1"]')).map(function (g) {
        const t = g.querySelector("text"); return t ? t.textContent : "";
      }),
      avwapIsPath: Array.from(root.querySelectorAll('[data-v2-avwap="1"]')).map(function (g) {
        const p = g.querySelector("path"); return p ? String(p.getAttribute("d")).charAt(0) : "";
      }),
      ma: root.querySelectorAll('[data-v2-overlay="ma"]').length,
      refused: Array.from(root.querySelectorAll('[data-v2-avwap-refused="1"]')).map(function (g) {
        const t = g.querySelector("title");
        return {
          id: g.getAttribute("data-id"),
          reason: g.getAttribute("data-v2-refused-reason") || (t ? t.textContent : ""),
          paths: g.querySelectorAll("path").length
        };
      }),
      notes: Array.from(root.querySelectorAll('[data-v2-part="notes"] [data-v2-note]')).map(function (n) {
        return { code: n.getAttribute("data-v2-note"), text: n.textContent };
      }),
      base: (function () {
        const layer = one('[data-v2-part="base"]');
        return layer ? {
          mode: layer.getAttribute("data-v2-base"),
          lines: Array.from(layer.querySelectorAll("line")).map(function (l) { return Number(l.getAttribute("y1")); }),
          texts: Array.from(layer.querySelectorAll("text")).map(function (t) { return t.textContent; }),
          hasPercent: Array.from(layer.querySelectorAll("*")).some(function (n) { return /%/.test(n.textContent || ""); })
        } : null;
      })(),
      rmv: (function () {
        const layer = one('[data-v2-part="rmv"]');
        if (!layer) return null;
        const tags = Array.from(layer.querySelectorAll("[data-v2-rmv-tag]"));
        return {
          count: tags.length,
          glyphs: tags.map(function (t) { const x = t.querySelector("text"); return x ? x.textContent : ""; }),
          states: tags.map(function (t) { return t.getAttribute("data-v2-state"); }),
          titles: tags.map(function (t) { const ti = t.querySelector("title"); return ti ? ti.textContent : ""; }),
          tagsInteractive: tags.filter(function (t) { return t.hasAttribute("tabindex") || t.getAttribute("role"); }).length,
          pointerEvents: layer.getAttribute("pointer-events"),
          layerShapes: Array.from(layer.querySelectorAll("rect,path,polygon,polyline,line,circle,ellipse,use")).map(function (n) { return n.tagName.toLowerCase(); }),
          wideInLayer: Array.from(layer.querySelectorAll("*")).filter(function (n) { return typeof n.getBBox === "function"; })
            .filter(function (n) { return n.getBBox().width > 40; })
            .map(function (n) { return { tag: n.tagName, w: Math.round(n.getBBox().width) }; }),
          layerWidth: Math.round(layer.getBBox().width)
        };
      })(),
      hoverOutline: outline("hover"),
      hoverGroup: group("hover"),
      selOutline: outline("selection"),
      selGroup: group("selection"),
      ariaSelectedTrue: root.querySelectorAll('[aria-selected="true"]').length,
      ariaSelectedFalse: root.querySelectorAll('[aria-selected="false"]').length,
      animations: root.querySelectorAll("animate,animateTransform,animateMotion,set").length,
      inlineAnimation: Array.from(root.querySelectorAll("[style]"))
        .filter(function (n) { return /animation/i.test(n.getAttribute("style")); }).length,
      cursor: (function () { const c = one('[data-v2-part="cursor"]'); return c ? { active: c.getAttribute("data-v2-active"), x1: c.getAttribute("x1") } : null; })(),
      rects: root.querySelectorAll("rect").length
    };
  };
  window.__candleFacts = function () {
    const root = document.querySelector('[data-v2-module="chart"]');
    const bars = window.__vm.bars;
    const gs = Array.from(root.querySelectorAll('[data-v2-part="candle"]'));
    const cls = function (g) { return String(g.getAttribute("class")); };
    const body = function (g) { return g.querySelector(".dv2-chart-body"); };
    const wick = function (g) { return g.querySelector(".dv2-chart-wick"); };
    return {
      count: gs.length,
      indices: gs.map(function (g) { return Number(g.getAttribute("data-i")); }),
      upHollow: gs.filter(function (g) { const b = body(g); return cls(g).indexOf("dv2-candle-up") >= 0 && b && b.getAttribute("fill") === "none"; }).length,
      upCount: gs.filter(function (g) { return cls(g).indexOf("dv2-candle-up") >= 0; }).length,
      downFilled: gs.filter(function (g) { const b = body(g); return cls(g).indexOf("dv2-candle-down") >= 0 && b && b.getAttribute("fill") !== null && b.getAttribute("fill") !== "none"; }).length,
      downCount: gs.filter(function (g) { return cls(g).indexOf("dv2-candle-down") >= 0; }).length,
      upExpected: bars.filter(function (b) { return Number(b.c) >= Number(b.o); }).length,
      downExpected: bars.filter(function (b) { return Number(b.c) < Number(b.o); }).length,
      wicks: gs.map(function (g) { return g.querySelectorAll(".dv2-chart-wick").length; }),
      wickLen: gs.map(function (g) {
        const w = wick(g);
        return w ? Number(w.getAttribute("y2")) - Number(w.getAttribute("y1")) : null;
      }),
      hgtL: bars.map(function (b) { return Number(b.h) > Number(b.l); }),
      dup: gs.map(function (g) { return String(g.getAttribute("data-v2-duplicate")); }),
      geo: gs.map(function (g) {
        const b = body(g), w = wick(g);
        return {
          by: b ? b.getAttribute("y") : null, bh: b ? b.getAttribute("height") : null,
          wy1: w ? w.getAttribute("y1") : null, wy2: w ? w.getAttribute("y2") : null
        };
      })
    };
  };
  window.__where = function (i) {
    const body = document.querySelector('[data-v2-part="candle"][data-i="' + i + '"] .dv2-chart-body');
    const svg = document.querySelector('[data-v2-part="chart"]');
    const br = body.getBoundingClientRect(), sr = svg.getBoundingClientRect();
    return { x: br.left + br.width / 2, y: sr.top + sr.height * 0.35 };
  };
  window.__outside = function () {
    const sr = document.querySelector('[data-v2-part="chart"]').getBoundingClientRect();
    return { x: sr.right + 40, y: sr.bottom + 40 };
  };
  window.__geom = function () {
    const svg = document.querySelector('[data-v2-part="chart"]');
    const vb = String(svg.getAttribute("viewBox")).split(/[\s,]+/).map(Number);
    const r = svg.getBoundingClientRect();
    return { sx: r.width / vb[2], sy: r.height / vb[3], left: r.left, top: r.top, width: r.width, height: r.height, vb: vb };
  };
  window.__readoutFacts = function () {
    const r = window.__readouts;
    const last = r.length ? r[r.length - 1] : "none";
    const usable = last !== "none";
    return {
      emissions: r.length,
      lastIsNull: last === null,
      last: (usable && last !== null) ? { t: last.t, o: last.o, h: last.h, l: last.l, c: last.c, v: last.v } : null,
      lastIdentityIndex: (usable && last !== null) ? window.__vm.bars.indexOf(last) : null,
      nulls: r.filter(function (e) { return e === null; }).length,
      fabricated: r.filter(function (e) { return e !== null && window.__vm.bars.indexOf(e) < 0; }).length
    };
  };
  window.__vmAudit = function () {
    return {
      mutated: JSON.stringify(window.__vm) !== window.__vmSnapshot,
      barsLength: window.__vm.bars.length
    };
  };
  window.__markup = function (sel) {
    const el = document.querySelector(sel || '[data-v2-module="chart"]');
    return el ? el.outerHTML : null;
  };
}

/* --------------------------------------------------------------- the suite */

async function main() {
  /* ------------------------------------------------------- fixture (node) */
  section("FIXTURE (frozen stores, verbatim)");
  const ohlc = loadStore("rts_ohlc.js", "window.RTS_OHLC = ");
  const metrics = loadStore("rts_metrics.js", "window.RTS_METRICS = ");
  const data = loadStore("rts_data.js", "window.RTS = ");
  const pick = pickSymbol(ohlc, metrics);
  const bars = pick.bars;
  const unit = (data.units || []).find((u) => u.symbol === pick.symbol);
  const markers = pick.placed;

  ok(Array.isArray(bars) && bars.length === 33, "source store supplies 33 session rows for " + pick.symbol + " (got " + (bars && bars.length) + ")");
  ok(bars[27] && bars[28] && bars[27].t === "2026-09-11" && bars[28].t === "2026-09-11"
    && JSON.stringify(bars[27]) === JSON.stringify(bars[28]),
    "the store's 2026-09-11 duplicate row is present and identical in source (rows 27/28 verbatim)");
  ok(markers.length >= 2 && new Set(markers.map((m) => m.state)).size === 2,
    "fixture covers both RMV tag states (" + markers.map((m) => m.date + "=" + m.state).join(", ") + ")");
  ok(unit && Number.isFinite(unit.base_hi) && Number.isFinite(unit.base_lo),
    "fixture has source base bounds for " + pick.symbol + " (hi " + (unit && unit.base_hi) + " / lo " + (unit && unit.base_lo) + ")");
  ok(bars.every((b) => Number.isFinite(b.o) && Number.isFinite(b.h) && Number.isFinite(b.l) && Number.isFinite(b.c) && Number.isFinite(b.v)),
    "every fixture bar carries finite o/h/l/c/v");

  const vm = {
    symbol: pick.symbol,
    session: ohlc.asof,
    bars: bars,
    overlays: [
      fixtureOverlay("ma", "ma5-fixture", "MA5", bars, 5),
      fixtureOverlay("avwap", "avwap-fixture", "AVWAP 10-session", bars, 10)
    ],
    baseBounds: { hi: unit.base_hi, lo: unit.base_lo },
    rmvTags: markers.map((m) => ({ t: m.date, state: m.state === "TIGHT" ? "T" : "U", v: m.v })),
    readoutFormat: "OHLCV"
  };
  console.log("  fixture symbol " + vm.symbol + " - session " + vm.session + " - " + bars.length + " bars - "
    + vm.rmvTags.length + " rmv tags - base " + vm.baseBounds.lo + ".." + vm.baseBounds.hi);

  /* -------------------------------------------------- module static checks */
  section("MODULE STATIC (UMD, no DOM at import, deterministic source)");
  ok(fs.existsSync(CHART), "design/desk_v2/modules/chart.js exists");
  let mod = null;
  if (fs.existsSync(CHART)) {
    try { mod = require(CHART); } catch (e) { ok(false, "chart.js imports cleanly under node: " + e.message); }
  }
  ok(mod !== null && mod !== undefined, "chart.js requires under bare node (no DOM at import time)");
  ok(!!mod && typeof mod.create === "function", "exports the frozen API: create(container, options)");
  if (mod) {
    const h = (typeof mod.render === "function") ? mod : null;
    ok(!h, "exports an instance object, not a bare renderer");
    const src = fs.readFileSync(CHART, "utf8");
    /* strip comments first: the header deliberately NAMES the primitives it forbids */
    const code = src.replace(/\/\*[\s\S]*?\*\//g, " ").replace(/(^|[^:"'\\])\/\/[^\n]*/g, "$1 ");
    const hazards = ["Date.now", "new Date", "Math.random", "performance.now", "setInterval", "setTimeout", "requestAnimationFrame"]
      .filter((t) => code.indexOf(t) >= 0);
    eq(hazards, [], "code (comments stripped) carries no nondeterministic/looping primitive (Date.now, Math.random, timers, rAF)");
    const decl = ["baseBounds", "rmvTags", "readoutFormat", "overlays", "onReadout"].filter((t) => src.indexOf(t) < 0);
    eq(decl, [], "source documents the frozen vm/option keys it implements");
    const umd = src.indexOf("module.exports") >= 0 && src.indexOf("DeskV2Chart") >= 0;
    ok(umd, "source is the UMD factory DeskV2Chart with module.exports");
  }
  if (!mod || typeof mod.create !== "function") {
    ok(false, "REQUIRED: chart.js with create() before the browser contract can run");
    return finish();
  }

  /* ------------------------------------------------------------- browser */
  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; } catch (e) { chromium = null; }
  ok(chromium !== null, "playwright chromium is available (" + NM + ")");
  if (!chromium) return finish();

  const chartSrc = fs.readFileSync(CHART, "utf8");
  const browser = await chromium.launch({ headless: true });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 }, reducedMotion: "no-preference" });
    const page = await ctx.newPage();
    const pageErrors = [];
    page.on("pageerror", (e) => pageErrors.push(e.message));
    await page.setContent(HARNESS);
    await page.addScriptTag({ content: chartSrc });
    await page.evaluate(pageSetup, vm);

    /* ---------- A. mount, keyboard region, layout ------------------------ */
    section("A. MOUNT / KEYBOARD REGION / VIEWBOX");
    let f = await page.evaluate(() => window.__chartFacts());
    ok(!f.missing, "root [data-v2-module=chart] is mounted in the container");
    eq(f.symbol, vm.symbol, "root carries the vm symbol verbatim");
    eq(f.session, vm.session, "root carries the vm session verbatim");
    eq(f.svgTabindex, "0", "chart region is keyboard focusable (tabindex=0)");
    ok(f.svgRole === "group" || f.svgRole === "img", "chart region declares an ARIA role (" + f.svgRole + ")");
    ok(typeof f.svgLabel === "string" && f.svgLabel.indexOf(vm.symbol) >= 0 && /arrow/i.test(f.svgLabel),
      "chart region aria-label names the symbol and the arrow-key scrub");
    eq(f.readoutRole, "status", "readout is an ARIA status region");
    eq(f.readoutLive, "polite", "readout announces politely, not assertively");
    ok(typeof f.viewBox === "string" && f.viewBox.split(/[\s,]+/).length === 4, "chart renders a fixed viewBox (" + f.viewBox + ")");
    eq(f.preserveAspectRatio, "none", "viewBox maps linearly onto the box (pointer -> bar math is exact)");
    eq(f.animations, 0, "no SMIL <animate>/<set> element exists");
    eq(f.inlineAnimation, 0, "no element declares a CSS animation (no animation loop)");
    const geom = await page.evaluate(() => window.__geom());
    ok(Math.abs(geom.sx - geom.sy) / Math.max(geom.sx, geom.sy) < 0.01,
      "harness renders the viewBox at a uniform scale (sx " + geom.sx.toFixed(3) + ", sy " + geom.sy.toFixed(3) + ")");

    /* ---------- B. candles ---------------------------------------------- */
    section("B. CANDLES (shape carries the direction, wick kept, duplicate-session as given)");
    const cf = await page.evaluate(() => window.__candleFacts());
    eq(cf.count, bars.length, "one candle per source bar (" + bars.length + ", duplicate row included - nothing deduped)");
    eq(cf.indices, bars.map((_, i) => i), "candles are in source order with stable data-i indices");
    eq(cf.upCount, cf.upExpected, "up bars (c >= o) classified from the source values (" + cf.upExpected + ")");
    eq(cf.upHollow, cf.upExpected, "every up bar is HOLLOW (fill none) - the wick stays visible");
    eq(cf.downCount, cf.downExpected, "down bars (c < o) classified from the source values (" + cf.downExpected + ")");
    eq(cf.downFilled, cf.downExpected, "every down bar is FILLED (fill is not none)");
    eq(cf.wicks, bars.map(() => 1), "every candle keeps exactly one wick element");
    const wickZero = cf.wickLen.map((len, i) => ({ len, i })).filter((r) => r.len === 0);
    ok(cf.wickLen.every((len, i) => (cf.hgtL[i] ? len > 0 : len === 0)),
      "wick length follows the source h/l (non-zero whenever h > l; flat bar " +
      (wickZero.length ? "at index " + wickZero.map((r) => r.i).join(",") : "none") + " renders a zero-length wick)");
    eq(cf.dup[27], "1", "the second 2026-09-11 row is marked duplicate-session (display-only)");
    eq(cf.dup[28], "1", "the first 2026-09-11 row is marked duplicate-session too (both rows rendered as given)");
    eq(cf.geo[27], cf.geo[28], "both duplicate rows render identical source geometry (no dedupe, no zero-fill)");
    const dupNote = f.notes.filter((n) => n.code === "bars.duplicate-session");
    eq(dupNote.length, 1, "the duplicate-session condition is disclosed in the notes layer");
    eq(f.volScale, String(Math.max.apply(null, bars.map((b) => b.v))),
      "the volume pane declares its scale from the source maximum, verbatim (" + f.volScale + ")");
    eq(f.volBars, bars.filter((b) => Number.isFinite(b.v) && b.v > 0).length, "one volume bar per source bar with a finite v");

    /* ---------- C. one AVWAP maximum ------------------------------------ */
    section("C. ONE AVWAP MAXIMUM");
    eq(f.avwap, 1, "exactly one avwap overlay is rendered for a vm with one avwap");
    eq(f.ma, 1, "the ma overlay renders alongside it (the limit is on avwap, not on overlays)");
    eq(f.avwapIsPath, ["M"], "the avwap overlay renders as a path (no fill, source points only)");
    ok(f.avwapLabels.length === 1 && /TEST FIXTURE/.test(f.avwapLabels[0]) && /AVWAP/.test(f.avwapLabels[0]),
      "the single avwap is provenance-labelled (" + f.avwapLabels[0] + ")");
    const two = JSON.parse(JSON.stringify(vm));
    two.overlays = [vm.overlays[0], vm.overlays[1], Object.assign({}, vm.overlays[1], { id: "avwap-second", label: "AVWAP second" })];
    const refusal = await page.evaluate((vm2) => {
      const host2 = document.getElementById("host2");
      window.__refusalsSeen = [];
      window.__chart2 = window.DeskV2Chart.create(host2, {
        onReadout: function (e) { window.__readouts2 = window.__readouts2 || []; window.__readouts2.push(e); }
      });
      window.__chart2.render(vm2);
      window.__refusalsSeen = window.__chart2.refusals || [];
      return {
        refusals: window.__chart2.refusals || [],
        facts: window.__chartFacts("#host2 [data-v2-module=chart]")
      };
    }, two);
    eq(refusal.facts.avwap, 1, "a second avwap is NOT rendered (one avwap maximum holds)");
    eq(refusal.facts.avwapIds, ["avwap-fixture"], "the first avwap in source order wins (deterministic)");
    eq(refusal.facts.refused.length, 1, "the refused second avwap is marked in the DOM");
    eq(refusal.facts.refused[0].id, "avwap-second", "the refusal names the refused overlay id");
    ok(/AVWAP/i.test(refusal.facts.refused[0].reason) && /1/.test(refusal.facts.refused[0].reason) && refusal.facts.refused[0].reason.length > 20,
      "the refusal records a reason (" + refusal.facts.refused[0].reason + ")");
    eq(refusal.facts.refused[0].paths, 0, "the refused avwap draws nothing");
    eq(refusal.refusals.length, 1, "the refusal is recorded on the handle (recorded reason, not silence)");
    eq(refusal.refusals[0].code, "avwap.limit", "the recorded refusal carries a stable code");
    ok(refusal.facts.notes.some((n) => n.code === "avwap.limit" && /AVWAP/i.test(n.text)),
      "the refusal is visible in the notes layer, not swallowed");

    /* ---------- D. RMV tags (display-only) ------------------------------ */
    section("D. RMV TAGS (discrete glyphs, titled, display-only, never a band)");
    eq(f.rmv.count, vm.rmvTags.length, "one tag per vm.rmvTags entry (" + vm.rmvTags.length + ")");
    eq(f.rmv.glyphs, vm.rmvTags.map((t) => t.state), "each glyph is the discrete T/U state verbatim");
    eq(f.rmv.states, vm.rmvTags.map((t) => t.state), "each tag carries its state as a data attribute");
    ok(f.rmv.titles.every((t, i) => t.length > 0 && t.indexOf(vm.rmvTags[i].t) >= 0 && t.indexOf(String(vm.rmvTags[i].v)) >= 0),
      "every tag has <title> text naming its date and raw v (e.g. " + f.rmv.titles[0] + ")");
    ok(f.rmv.titles.every((t) => /display only/i.test(t)), "every tag title states display only");
    eq(f.rmv.layerShapes, [], "the rmv layer contains no rect/path/line/polygon - nothing can shade the plot");
    eq(f.rmv.wideInLayer, [], "no element inside the rmv layer is wider than a glyph (layer width " + f.rmv.layerWidth + "px)");
    eq(f.rmv.tagsInteractive, 0, "no rmv tag has a role or tabindex (never a trigger)");
    eq(f.rmv.pointerEvents, "none", "the rmv layer declares pointer-events=none (display-only)");
    ok(typeof f.rmv.pointerEvents === "string", "rmv layer exists in the v2 chart namespace (" + f.rmv.count + " tags)");

    /* ---------- E. readout: pointer + keyboard -------------------------- */
    section("E. READOUT - POINTER SCRUB (verbatim bar) AND KEYBOARD SCRUB");
    const probe = [5, 12, 0, 32];
    for (const i of probe) {
      const p = await page.evaluate((idx) => window.__where(idx), i);
      await page.mouse.move(p.x, p.y);
      const rf = await page.evaluate(() => window.__readoutFacts());
      eq(rf.last, { t: bars[i].t, o: bars[i].o, h: bars[i].h, l: bars[i].l, c: bars[i].c, v: bars[i].v },
        "pointer over bar " + i + " emits that bar's {t,o,h,l,c,v} verbatim");
      eq(rf.lastIdentityIndex, i, "the emitted entry IS the source bar object for index " + i + " (no copy, no rounding)");
      const rd = await page.evaluate(() => String(document.querySelector('[data-v2-part="readout"]').textContent));
      ok(rd.indexOf(bars[i].t) >= 0 && rd.indexOf(String(bars[i].c)) >= 0 && rd.indexOf(String(bars[i].v)) >= 0 && rd.indexOf(String(vm.session)) >= 0,
        "the visible readout names date, close, volume and session for bar " + i);
    }
    const reset = await page.evaluate(() => {
      window.__chart.render(window.__vm); /* same page-side clone: the identity audit stays valid */
      const root = document.querySelector('[data-v2-module="chart"]');
      return { text: root.querySelector('[data-v2-part="readout"]').textContent, state: root.getAttribute("data-v2-state") };
    });
    ok(reset.state === "idle" && /\u2014/.test(reset.text),
      "re-rendering the vm returns the scrub to an honest idle readout (\"" + reset.text.slice(0, 34) + "...\")");
    await page.evaluate(() => document.querySelector('[data-v2-part="chart"]').focus());
    const focused = await page.evaluate(() => document.activeElement === document.querySelector('[data-v2-part="chart"]'));
    ok(focused, "the chart region accepts keyboard focus");
    const keys = [
      ["ArrowRight", 0, "ArrowRight enters the scrub at the first bar"],
      ["ArrowRight", 1, "ArrowRight advances the scrub index"],
      ["ArrowLeft", 0, "ArrowLeft retreats the scrub index"],
      ["ArrowLeft", 0, "ArrowLeft clamps at the first bar (no wrap, no fake bar)"],
      ["End", 32, "End jumps to the last bar"],
      ["Home", 0, "Home jumps to the first bar"],
      ["ArrowRight", 1, "ArrowRight advances again from the first bar"]
    ];
    for (const [key, idx, label] of keys) {
      await page.keyboard.press(key);
      const rf = await page.evaluate(() => window.__readoutFacts());
      eq(rf.last, { t: bars[idx].t, o: bars[idx].o, h: bars[idx].h, l: bars[idx].l, c: bars[idx].c, v: bars[idx].v },
        label + " -> bar " + idx + " values verbatim");
      eq(rf.lastIdentityIndex, idx, label + " -> emitted entry is the source bar object");
    }
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.state, "scrub", "after keyboard scrub the honest root state is scrub (not hover)");
    eq(f.hoverGroup.active, "false", "keyboard scrub sets no hover outline (no fake hover)");
    eq(f.hoverOutline.ariaSelected, "false", "the hover outline never claims selection");
    eq(f.cursor.active, "true", "the scrub cursor line is active while reading a bar");
    await page.mouse.move((await page.evaluate(() => window.__outside())).x, (await page.evaluate(() => window.__outside())).y);
    let rf = await page.evaluate(() => window.__readoutFacts());
    ok(rf.lastIsNull, "leaving the chart emits onReadout(null) (the readout stops claiming a bar)");
    const audit = await page.evaluate(() => window.__readoutFacts());
    eq(audit.fabricated, 0, "no emission ever carried a bar that is not in vm.bars (all " + audit.emissions + " emissions identity-checked)");
    const vmAudit = await page.evaluate(() => window.__vmAudit());
    ok(vmAudit.mutated === false && vmAudit.barsLength === bars.length, "the module never mutated the vm or the source bars array");

    /* ---------- F. hover vs selection ---------------------------------- */
    section("F. HOVER (1px, no label) vs SELECTION (2px + label + aria-selected)");
    const p5 = await page.evaluate(() => window.__where(5));
    await page.mouse.move(p5.x, p5.y);
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.hoverOutline.strokeWidth, "1", "hover outline is 1px");
    eq(f.hoverOutline.fill, "none", "hover draws an outline only, never a fill");
    eq(f.hoverOutline.ariaSelected, "false", "hover is not selected (aria-selected=false)");
    eq(f.hoverGroup.active, "true", "hover state is active while the pointer is on bar 5");
    eq(f.hoverGroup.index, "5", "hover is bound to bar 5");
    eq(f.hoverGroup.textCount, 0, "hover carries NO text label (outline only)");
    eq(f.ariaSelectedTrue, 0, "nothing claims aria-selected=true before a selection is made");
    await page.mouse.click(p5.x, p5.y);
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.selOutline.strokeWidth, "2", "selection outline is 2px (wider than hover, so width carries it)");
    eq(f.selOutline.fill, "none", "selection draws an outline only (no value-bearing fill)");
    eq(f.selOutline.ariaSelected, "true", "selection sets aria-selected=true");
    eq(f.selGroup.active, "true", "selection state is active after click");
    eq(f.selGroup.index, "5", "click selected bar 5");
    ok(f.selGroup.textCount >= 1 && typeof f.selGroup.label === "string" && f.selGroup.label.length > 0,
      "selection carries a text label (" + f.selGroup.label + ")");
    ok(f.selGroup.label.indexOf(bars[5].t) >= 0 && /select/i.test(f.selGroup.label),
      "the selection label names the date and the state in words (colour is never the only carrier)");
    eq(f.ariaSelectedTrue, 1, "exactly one element claims aria-selected=true (the selection)");
    eq(f.state, "selected", "root state reports the selection");
    await page.mouse.move((await page.evaluate(() => window.__where(9))).x, (await page.evaluate(() => window.__where(9))).y);
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.hoverGroup.index, "9", "hover moved to bar 9");
    eq(f.selGroup.index, "5", "the selection stayed on bar 5 while the pointer moved (selection persists independently)");
    eq(f.ariaSelectedTrue, 1, "still exactly one selection while hovering elsewhere");
    await page.mouse.move((await page.evaluate(() => window.__outside())).x, (await page.evaluate(() => window.__outside())).y);
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.hoverGroup.active, "false", "hover clears when the pointer leaves");
    eq(f.selGroup.active, "true", "the selection survives the pointer leaving");
    await page.keyboard.press("End");
    await page.keyboard.press("Enter");
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.selGroup.index, "32", "Enter selects the bar the keyboard scrub is on (keyboard parity with click)");
    eq(f.ariaSelectedTrue, 1, "keyboard selection is announced through the same single aria-selected");
    await page.keyboard.press("Home");
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.state, "selected", "root state stays selected after the scrub returns to the first bar");

    /* ---------- G. base bounds ------------------------------------------ */
    section("G. BASE BOUNDS (source-verbatim reference lines, no derived %)");
    f = await page.evaluate(() => window.__chartFacts());
    eq(f.base.mode, "supplied", "base bounds layer reports supplied bounds");
    eq(f.base.lines.length, 2, "base hi and base lo render as two reference lines");
    ok(f.base.lines.every((y) => y > 0 && Number.isFinite(y)), "base lines sit at computed reference rows (" + f.base.lines.join(", ") + ")");
    ok(f.base.texts.some((t) => t.indexOf(String(vm.baseBounds.hi)) >= 0) && f.base.texts.some((t) => t.indexOf(String(vm.baseBounds.lo)) >= 0),
      "base labels carry the source values verbatim (" + f.base.texts.join(" | ") + ")");
    eq(f.base.hasPercent, false, "no base label states a % depth (SPEC section 8 stop condition)");
    const empty = JSON.parse(JSON.stringify(vm));
    empty.bars = [];
    empty.overlays = [];
    empty.baseBounds = null;
    empty.rmvTags = [];
    const emptyFacts = await page.evaluate((vmE) => {
      const host3 = document.createElement("div");
      host3.id = "host3";
      document.body.appendChild(host3);
      let threw = null;
      window.__chart3 = window.DeskV2Chart.create(host3, {});
      try { window.__chart3.render(vmE); } catch (e) { threw = String(e && e.message); }
      return { threw: threw, facts: window.__chartFacts("#host3 [data-v2-module=chart]") };
    }, empty);
    eq(emptyFacts.threw, null, "an empty vm (no bars, no overlays, no base bounds) renders without throwing");
    eq(emptyFacts.facts.candles, 0, "empty vm renders no candles (no fabrication)");
    eq(emptyFacts.facts.avwap, 0, "empty vm renders no avwap");
    eq(emptyFacts.facts.base.mode, "none", "absent base bounds are declared absent, not zero-filled");
    ok(emptyFacts.facts.base.texts.some((t) => t.length > 0 && /not supplied|—/.test(t)),
      "absent base bounds render an honest note (" + emptyFacts.facts.base.texts.join(" | ") + ")");
    ok(emptyFacts.facts.notes.some((n) => n.code === "bars.empty"),
      "empty bars are disclosed in the notes layer");

    /* ---------- H. determinism ------------------------------------------ */
    section("H. DETERMINISM (same vm -> identical markup)");
    const pristine = await page.evaluate((vmDet) => { window.__chart.render(vmDet); return window.__markup(); }, vm);
    const twice = await page.evaluate((vmDet) => { window.__chart.render(vmDet); return window.__markup(); }, vm);
    ok(pristine !== null && pristine === twice, "render(vm) twice on the same instance -> identical outerHTML (" + (pristine || "").length + " bytes)");
    const cross = await page.evaluate((vmDet) => {
      const host4 = document.createElement("div");
      host4.id = "host4";
      document.body.appendChild(host4);
      const fresh = window.DeskV2Chart.create(host4, {});
      fresh.render(vmDet);
      return host4.querySelector('[data-v2-module="chart"]').outerHTML;
    }, vm);
    ok(pristine === cross, "a fresh instance renders the same vm identically (no per-instance ids or counters)");
    const p7 = await page.evaluate(() => window.__where(7));
    await page.mouse.move(p7.x, p7.y);
    const interacted = await page.evaluate(() => window.__chartFacts());
    eq(interacted.state, "hover", "the interaction before the re-render really moved the chart off its idle markup");
    const afterInteraction = await page.evaluate((vmDet) => { window.__chart.render(vmDet); return window.__markup(); }, vm);
    ok(pristine === afterInteraction, "render(vm) after an interaction returns the pristine markup (interaction state is not smuggled into the render)");

    /* ---------- I. destroy ---------------------------------------------- */
    section("I. DESTROY");
    const destroyed = await page.evaluate(() => {
      const before = document.querySelectorAll('[data-v2-module="chart"]').length;
      window.__chart2.destroy();
      let afterThrow = null;
      try { window.__chart2.render({ symbol: "X", session: "S", bars: [], overlays: [], baseBounds: null, rmvTags: [], readoutFormat: "OHLCV" }); }
      catch (e) { afterThrow = String(e && e.message); }
      return {
        before: before,
        host2Empty: document.getElementById("host2").childNodes.length === 0,
        afterThrow: afterThrow,
        after: document.querySelectorAll('[data-v2-module="chart"]').length
      };
    });
    ok(destroyed.host2Empty, "destroy() removes the mounted chart from its container");
    eq(destroyed.afterThrow, null, "render() after destroy() is a no-op, not an exception");
    ok(destroyed.after < destroyed.before, "the destroyed chart is gone from the document");
    eq(pageErrors, [], "no page errors were raised during the whole chart run");
    await ctx.close();

    /* ---------- J. reduced motion --------------------------------------- */
    section("J. REDUCED MOTION (matchMedia reduce removes the 120ms snap)");
    const ctxR = await browser.newContext({ viewport: { width: 1200, height: 900 }, reducedMotion: "reduce" });
    const pageR = await ctxR.newPage();
    const errsR = [];
    pageR.on("pageerror", (e) => errsR.push(e.message));
    await pageR.setContent(HARNESS);
    await pageR.addScriptTag({ content: chartSrc });
    await pageR.evaluate(pageSetup, vm);
    const motionPref = await pageR.evaluate(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    ok(motionPref, "the harness really reports prefers-reduced-motion: reduce");
    let fR = await pageR.evaluate(() => window.__chartFacts());
    eq(fR.motion, "reduce", "reduced motion is reflected on the mounted chart");
    eq(fR.selGroup.style, null, "reduced motion sets no inline transition at all (no movement, not a faster animation)");
    const p5R = await pageR.evaluate(() => window.__where(5));
    await pageR.mouse.click(p5R.x, p5R.y);
    fR = await pageR.evaluate(() => window.__chartFacts());
    eq(fR.selGroup.index, "5", "selection still works under reduced motion");
    eq(fR.selOutline.strokeWidth, "2", "the 2px selection outline persists under reduced motion (state is not motion-only)");
    eq(fR.selOutline.ariaSelected, "true", "aria-selected still announces the selection under reduced motion");
    eq(fR.selGroup.style, null, "no transition is introduced by the selection under reduced motion");
    const a11yR = await pageR.evaluate(() => {
      const svg = document.querySelector('[data-v2-part="chart"]');
      svg.focus();
      return { tabindex: svg.getAttribute("tabindex"), focused: document.activeElement === svg };
    });
    ok(a11yR.tabindex === "0" && a11yR.focused, "keyboard access is identical under reduced motion");
    eq(errsR, [], "no page errors under reduced motion");
    await ctxR.close();

    const ctxM = await browser.newContext({ viewport: { width: 1200, height: 900 }, reducedMotion: "no-preference" });
    const pageM = await ctxM.newPage();
    await pageM.setContent(HARNESS);
    await pageM.addScriptTag({ content: chartSrc });
    await pageM.evaluate(pageSetup, vm);
    const fM = await pageM.evaluate(() => window.__chartFacts());
    eq(fM.motion, "snap", "with motion allowed the chart declares the snap budget");
    ok(typeof fM.selGroup.style === "string" && /transition/.test(fM.selGroup.style) && /120ms/.test(fM.selGroup.style),
      "the 120ms selection snap transition is declared when motion is allowed (" + fM.selGroup.style + ")");
    await ctxM.close();
  } finally {
    await browser.close();
  }
  return finish();
}

function finish() {
  section("SUMMARY");
  console.log("test_chart_module: " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
