/* ui/js/heatmap.js — V1 Beginner heatmap (Finviz-style nested treemap).
 *
 * Implements BUILD_GUIDE_V1_REDESIGN_2026-09-22 §4.1–§4.5 exactly, and
 * VISUAL_SIGNATURE_V1_2026-09-22 §S3:
 *   §4.2  sector → industry (ind) → stock, sized by 20-day turnover (adtvCr);
 *         d3.hierarchy(...).sum(d => d.adtvCr ?? 0).sort(desc) +
 *         d3.treemap().tile(d3.treemapSquarify.ratio(1)).size([W, max(520, W*0.52)])
 *         .paddingOuter(2).paddingTop(18/13/0 by depth).paddingInner(1).round(true);
 *         ETFs + (unmapped) excluded and counted; adtvCr == null rows are LISTED
 *         below the map ("no turnover data (n)"), never sized as 0.
 *   §4.3  the exact 7-stop diverging palette, endpoints scaled per window
 *         (3D ±5 · 5D ±6 · 7D ±7 · 14D ±9 · 1M ±12 · 3M ±20 · 6M ±30);
 *         null return → #2a2e36 + diagonal hatch + "—"; gap/background #262931.
 *   §4.4  labels by tile size (13px/700 ticker + 11px return / 11px/700 ticker /
 *         hover only); sector bars uppercase 11px/700 #e6edf3 on #1c2027 with the
 *         sector median return right-aligned; industry bars 10px --ink-3.
 *         ONE canvas, DPR-scaled; only the hover tooltip is DOM.
 *   §4.5  hover = redraw scaled 1.06 + 1px #ffffff66 outline + DOM tooltip
 *         (name, industry, all windows as a mini bar strip, ADTV, setup);
 *         hit-testing = flat leaf-rect array + a uniform 40px grid index;
 *         sector-bar click = zoom (recompute at full W × H, every descendant rect
 *         springs on the `heavy` preset, breadcrumb All › <Sector>, Esc / breadcrumb
 *         springs back); stock click = openDrawer(sym); window change = diagonal
 *         wave, each tile snapping its colour after waveDelay(x, y, W, H, 300) ms.
 *
 * Motion rules this file must not break (guide §0.4): positions may animate,
 * values may not (a window change snaps each tile's value at its own delay and
 * only the timing is staggered); prefers-reduced-motion: reduce snaps every
 * transition; one global rAF loop (motion.js) — this file only schedules paints.
 *
 * Loadable in plain Node (tools/heatmap_test.cjs): every browser global is
 * guarded; d3 is taken from window.d3 (browser) or a global `d3` (Node).
 * The API is exported through module.exports and attached to
 * window.SatMapsHeatmap (+ window.renderHeatmap) in a browser.
 */
(function () {
  "use strict";

  var win = (typeof window !== "undefined") ? window : null;
  var doc = (typeof document !== "undefined") ? document : null;
  function signalOn() {
    return !!(doc && doc.documentElement && doc.documentElement.getAttribute("data-theme") === "signal");
  }

  function d3lib() {
    if (win && win.d3 && win.d3.treemap) return win.d3;
    if (typeof d3 !== "undefined" && d3 && d3.treemap) return d3;
    return null;
  }

  // ── §4.3 palette ───────────────────────────────────────────────────────────
  // The 1D stops, -3% → +3%. Other windows scale the endpoints only (§4.3), so
  // the stop positions become i * span / 3 for i = -3 … +3.
  //
  // HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27 §2.2/§5.7: these
  // seven stops are now READ FROM THE THEME TOKENS (--div-0..8), not dark literals.
  // The addon's diverging ramp has nine stops whose middle (index 4) is the
  // neutral, so the seven stops this view paints map to 0,1,2,4,6,7,8 — the
  // neutral lands on the 0% cell and the extremes are the ±span ends, which is
  // exactly the geometry the old literal array encoded. SIG_DARK_* below is only
  // the last-resort fallback when getComputedStyle is unavailable (a non-browser
  // harness); it is never the intended render.
  var SIG_DARK_PALETTE = ["#f63538", "#bf4045", "#8b444e", "#414554", "#35764e", "#2f9e4f", "#30cc5a"];
  var SIG_DARK_NULL = "#2a2e36";
  var SIG_DARK_BG = "#262931";
  var SIG_DARK_BAR = "#1c2027";
  var SIG_DARK_SECTOR_INK = "#e6edf3";
  var SIG_DARK_IND_INK = "#8b98a6";

  function token(name, fallback) {
    try {
      if (win && win.vz && win.vz.getVar) return win.vz.getVar(name, fallback);
      if (doc) {
        var v = String(getComputedStyle(doc.documentElement).getPropertyValue(name) || "").trim();
        return v || fallback;
      }
    } catch (e) { /* fall through to the literal */ }
    return fallback;
  }

  // The full nine-stop diverging ramp from the active theme.
  // Fallback ramp retains the legacy seven semantic stops at 0,1,2,4,6,7,8;
  // interpolate the two missing slots so the neutral remains index 4.
  function mixHex(a, b) {
    var x = hexToRgb(a), y = hexToRgb(b);
    return rgbToHex([0, 1, 2].map(function (i) { return (x[i] + y[i]) / 2; }));
  }
  var SIG_DARK_RAMP = [SIG_DARK_PALETTE[0], SIG_DARK_PALETTE[1], SIG_DARK_PALETTE[2],
    mixHex(SIG_DARK_PALETTE[2], SIG_DARK_PALETTE[3]), SIG_DARK_PALETTE[3],
    mixHex(SIG_DARK_PALETTE[3], SIG_DARK_PALETTE[4]), SIG_DARK_PALETTE[4], SIG_DARK_PALETTE[5], SIG_DARK_PALETTE[6]];
  function htmlDecode(s) {
  return String(s).replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");
}
function rampTokens() {
    var out = [];
    for (var i = 0; i < 9; i++) out.push(token("--div-" + i, SIG_DARK_RAMP[i]));
    return out;
  }
  // The seven stops this view paints and the legend labels.
  function paletteNow() {
    var r = rampTokens();
    return [r[0], r[1], r[2], r[4], r[6], r[7], r[8]];
  }

  var PALETTE = SIG_DARK_PALETTE.slice();  // last-resort literal; see paletteNow()
  function NULL_FILL_NOW() { return token("--div-4", SIG_DARK_NULL); }
  function BG_NOW() { return token("--bg", SIG_DARK_BG); }
  function BAR_FILL_NOW() { return token("--text", SIG_DARK_BAR); }
  function SECTOR_INK_NOW() { return token("--text", SIG_DARK_SECTOR_INK); }
  function IND_INK_NOW() { return token("--ink-3", SIG_DARK_IND_INK); }
  function HATCH_INK_NOW() { return token("--sig-hatch", "rgba(230,237,243,0.11)"); }
  var BG = SIG_DARK_BG;                 // retained for the exported surface + fallbacks
  var NULL_FILL = SIG_DARK_NULL;
  var BAR_FILL = SIG_DARK_BAR;
  var SECTOR_INK = SIG_DARK_SECTOR_INK;
  var IND_INK = SIG_DARK_IND_INK;
  var HOVER_OUTLINE = "#ffffff66";
  var HOVER_SCALE = 1.06;      // §4.5
  var HATCH_STEP = 6;          // px between hatch lines

  // window key → payload field + endpoint span (§4.3 table)
  var WINDOWS = {
    1:   { key: "c",    label: "1D",  span: 3 },
    3:   { key: "c3",   label: "3D",  span: 5 },
    5:   { key: "c5",   label: "5D",  span: 6 },
    7:   { key: "c7",   label: "7D",  span: 7 },
    14:  { key: "c14",  label: "14D", span: 9 },
    21:  { key: "c21",  label: "1M",  span: 12 },
    63:  { key: "c63",  label: "3M",  span: 20 },
    126: { key: "c126", label: "6M",  span: 30 }
  };
  var WINDOW_ORDER = [1, 3, 5, 7, 14, 21, 63, 126];

  // ── §4.4 label thresholds + bar heights ────────────────────────────────────
  var T_BIG = { w: 60, h: 34 };   // ticker 13px/700 + return 11px
  var T_MID = { w: 34, h: 18 };   // ticker 11px/700; smaller tiles stay hover-only
  var BAR_H = { sector: 18, industry: 13 };   // §4.2 paddingTop by depth
  var FONT_UI = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif';
  var FONT_TICKER_BIG = "700 13px " + FONT_UI;
  var FONT_RET_BIG = "11px " + FONT_UI;
  var FONT_TICKER_MID = "700 11px " + FONT_UI;
  var FONT_BAR_SECTOR = "700 11px " + FONT_UI;
  var FONT_BAR_IND = "11px " + FONT_UI;

  // §4.5 interaction constants
  var GRID = 40;          // uniform hit-test grid cell, px
  var WAVE_MS = 300;      // waveDelay total for a window change
  var HOVER_PAD = 16;     // dirty-region pad for the hover shadow
  var HOVER_PRESET = "heavy";
  // P3-63 §4.4: the arrival — the first paint draws every tile in ONE uniform
  // grey, then the colours snap into position ARRIVAL_MS later. Once per mount,
  // never under reduced motion.
  var ARRIVAL_MS = 600;
  var ARRIVAL_GREY = "#3a3f47";

  function isNum(v) { return typeof v === "number" && isFinite(v); }

  function hexToRgb(h) {
    var s = String(h).replace("#", "");
    if (s.length === 3) s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2];
    var n = parseInt(s, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function rgbToHex(c) {
    var f = function (v) {
      var s = Math.round(Math.max(0, Math.min(255, v))).toString(16);
      return s.length === 1 ? "0" + s : s;
    };
    return "#" + f(c[0]) + f(c[1]) + f(c[2]);
  }
  var PALETTE_RGB = PALETTE.map(hexToRgb);

  // colourFor(pct, span) — linear interpolation across the theme's nine-stop
  // diverging ramp. (Was the seven literal stops; see the palette note above.)
  // pct is the return in percent for the window; span is that window's ±endpoint.
  // Returns a lowercase hex string, or null when there is no observation.
  function colourFor(pct, span) {
    if (!isNum(pct)) return null;
    var s = isNum(span) && span > 0 ? span : 3;
    var t = pct / s;                       // -inf … +inf
    var stops = rampTokens();
    if (t <= -1) return stops[0];
    if (t >= 1) return stops[8];
    var seg = (t + 1) * 4;                 // 0 … 8 across nine stops
    var i = Math.floor(seg);
    if (i > 7) i = 7;
    if (i < 0) i = 0;
    var f = seg - i;
    var a = hexToRgb(stops[i]), b = hexToRgb(stops[i + 1]);
    return rgbToHex([
      a[0] + (b[0] - a[0]) * f,
      a[1] + (b[1] - a[1]) * f,
      a[2] + (b[2] - a[2]) * f
    ]);
  }

  function bestInk(fill) {
    var bg = hexToRgb(fill || "#d0d0d0");
    if (!bg) return "#121212";
    function lum(c) {
      var v = c.map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
      return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
    }
    var bl = lum(bg);
    function ratio(hex) {
      var rgb = hexToRgb(hex);
      var cl = lum(rgb);
      return (Math.max(bl, cl) + 0.05) / (Math.min(bl, cl) + 0.05);
    }
    return ratio("#121212") >= ratio("#F4F1EA") ? "#121212" : "#F4F1EA";
  }
  function labelInkFor(fill) {
    if (!fill) return null;
    var bg = hexToRgb(fill);
    if (!bg) return null;
    function lum(c) {
      var v = c.map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
      return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
    }
    var candidates = [token("--sig-ink", "#121212"), token("--sig-bone", "#F4F1EA")];
    var bl = lum(bg), best = null, bestRatio = 0;
    candidates.forEach(function (candidate) {
      var rgb = hexToRgb(candidate); if (!rgb) return;
      var cl = lum(rgb), ratio = (Math.max(bl, cl) + 0.05) / (Math.min(bl, cl) + 0.05);
      if (ratio > bestRatio) { best = candidate; bestRatio = ratio; }
    });
    return bestRatio >= 4.5 ? best : null;
  }

  function resolveWindow(w) {
    // idempotent: a spec object (the WINDOWS values) passes straight through
    if (w && typeof w === "object" && typeof w.key === "string" &&
        typeof w.label === "string" && isNum(w.span)) return w;
    if (isNum(w) && WINDOWS[w]) return WINDOWS[w];
    if (typeof w === "string") {
      var s = w.trim().toUpperCase();
      for (var i = 0; i < WINDOW_ORDER.length; i++) {
        if (WINDOWS[WINDOW_ORDER[i]].label === s) return WINDOWS[WINDOW_ORDER[i]];
      }
      if (/^\d+$/.test(s) && WINDOWS[Number(s)]) return WINDOWS[Number(s)];
    }
    return WINDOWS[1];
  }

  // §4.4 tier: 3 = ticker + return, 2 = ticker only, 0 = hover only.
  function labelTier(w, h) {
    if (w >= T_BIG.w && h >= T_BIG.h) return 3;
    if (w >= T_MID.w && h >= T_MID.h) return 2;
    return 0;
  }

  // Return formatting follows the app's convention (app.js / card.js):
  // "+" prefix for ≥ 0, plain "-" from toFixed for negatives.
  function fmtPct(v, d) {
    if (!isNum(v)) return "—";
    return (v >= 0 ? "+" : "") + v.toFixed(d == null ? 2 : d) + "%";
  }

  function median(arr) {
    var v = arr.filter(isNum).sort(function (a, b) { return a - b; });
    if (!v.length) return null;
    var m = Math.floor(v.length / 2);
    return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  }

  // ── §4.2 grouping, exclusions and the "no turnover data" list ──────────────
  var ETF_SECTOR = "Exchange Traded Funds";

  // A row is excluded from the treemap when it is an ETF or has no usable
  // taxonomy ("(unmapped)", "(lookup failed)", anything parenthesised or blank).
  function exclusionOf(r) {
    if (!r) return "unmapped";
    if (r.etf === true || r.sector === ETF_SECTOR) return "etf";
    var s = r.sector;
    if (s === null || s === undefined || String(s).trim() === "") return "unmapped";
    var t = String(s).trim().toLowerCase();
    if (t.charAt(0) === "(" || t.indexOf("unmapped") !== -1 ||
        t.indexOf("lookup failed") !== -1 || t.indexOf("no sector") !== -1) return "unmapped";
    return null;
  }

  function sizeFieldOf(sizeBy) { return sizeBy === "cap" ? "cap" : "adtvCr"; }
  // S-14f (2026-10-02 · E11): the Map halftone shading option. Area fills can
  // render as the shared print dot-screen (viz.js helpers) instead of a flat
  // wash. Helpers are absent in the Node harness → flat fill stays the fallback.
  function vzHalftone() {
    try {
      if (win && win.vz && typeof win.vz.halftoneFill === "function") return win.vz;
      if (typeof vz !== "undefined" && vz && typeof vz.halftoneFill === "function") return vz;
    } catch (e) { /* helpers absent → flat fill */ }
    return null;
  }
  function shadeOf(o) { return (o && o.shade === "halftone") ? "halftone" : "flat"; }
  function nowMs() {
    try { if (win && win.performance && win.performance.now) return win.performance.now(); } catch (e) {}
    return Date.now();
  }
  var SHADE_MIN_TILE = 18;   // below this the dot grid is unreadable — flat keeps it keen

  // groupRows(rows, sizeBy) → sectors/industries/stocks + the two disclosures.
  // Rows whose size field is null/undefined are collected in noData and are NOT
  // part of the hierarchy, so they can never be sized as 0 (§4.2).
  function groupRows(rows, sizeBy) {
    var field = sizeFieldOf(sizeBy);
    var bySector = new Map();
    var excluded = { etf: 0, unmapped: 0, total: 0 };
    var noData = [];
    var sized = 0;
    var list = rows || [];
    for (var i = 0; i < list.length; i++) {
      var r = list[i];
      var ex = exclusionOf(r);
      if (ex) { excluded[ex] += 1; excluded.total += 1; continue; }
      var v = r[field];
      if (v === null || v === undefined || !isFinite(v)) {
        noData.push({ s: r.s, sector: r.sector, ind: r.ind, row: r });
        continue;
      }
      var secName = String(r.sector);
      var indName = (r.ind === null || r.ind === undefined || r.ind === "") ? "(no industry)" : String(r.ind);
      if (!bySector.has(secName)) bySector.set(secName, new Map());
      var inds = bySector.get(secName);
      if (!inds.has(indName)) inds.set(indName, []);
      inds.get(indName).push(r);
      sized += 1;
    }
    var sectors = [];
    bySector.forEach(function (inds, secName) {
      var industries = [];
      inds.forEach(function (stocks, indName) {
        industries.push({
          name: indName,
          children: stocks.map(function (r) {
            return { name: r.s, row: r, adtvCr: isNum(r.adtvCr) ? r.adtvCr : null, cap: isNum(r.cap) ? r.cap : null };
          })
        });
      });
      sectors.push({ name: secName, children: industries });
    });
    // deterministic pre-sort: d3 re-sorts by value, this keeps equal values stable
    sectors.sort(function (a, b) { return a.name < b.name ? -1 : a.name > b.name ? 1 : 0; });
    return { sectors: sectors, excluded: excluded, noData: noData, sized: sized, field: field };
  }

  // ── §4.2 layout ────────────────────────────────────────────────────────────
  // topPad(depth) is the paddingTop function (18 for a sector bar, 13 for an
  // industry bar, 0 for the leaves) — depth 1 = sector, 2 = industry, 3 = stock.
  function signalBar(level) {
    if (!signalOn()) return BAR_H[level];
    return level === "sector" ? 26 : 16;
  }
  function sectorPad(depth) {
    if (depth === 1) return signalBar("sector");
    if (depth === 2) return signalBar("industry");
    return 0;
  }

  function layoutTree(data, W, H, topPad) {
    var d3 = d3lib();
    if (!d3) throw new Error("heatmap: d3 (d3-hierarchy) is not available");
    var field = (data && data.field) ? data.field : "adtvCr";
    var children = (data && data.sectors) ? data.sectors : (data || []);
    var pad = topPad || sectorPad;
    var root = d3.hierarchy({ children: children })
      .sum(function (d) { var v = d[field]; return v == null ? 0 : v; })
      .sort(function (a, b) { return b.value - a.value; });
    d3.treemap()
      .tile(d3.treemapSquarify.ratio(1))
      .size([W, H])
      .paddingOuter(2)
      .paddingTop(function (d) { var p = pad(d.depth); return isNum(p) ? p : 0; })
      .paddingInner(1)
      .round(true)(root);
    return root;
  }

  function rectOfNode(n) {
    var w = n.x1 - n.x0, h = n.y1 - n.y0;
    return { x: n.x0, y: n.y0, w: w > 0 ? w : 0, h: h > 0 ? h : 0 };
  }

  // A bar occupies only the top band of its node's rect (the paddingTop region
  // the treemap reserved for it) — never the whole node, or it would paint over
  // every tile inside it.
  function bandOf(rect, h) {
    return { x: rect.x, y: rect.y, w: rect.w, h: Math.min(h, rect.h) };
  }

  // collect(root, spec, levels) → the flat draw lists: sector bars, industry bars,
  // leaf tiles. `levels` maps a depth to its role ("sector" | "industry" | "leaf");
  // the default is the base view (sector → industry → stock).
  // Leaves carry their row so every value on screen is a real observation.
  var LEVELS_BASE = { 1: "sector", 2: "industry", 3: "leaf" };
  function collect(root, windowSpec, levels) {
    var spec = windowSpec || WINDOWS[1];
    var lv = levels || LEVELS_BASE;
    var sectors = [], industries = [], leaves = [];
    var zeroArea = 0;
    root.each(function (n) {
      var kind = lv[n.depth];
      if (kind === "sector") {
        var sr = rectOfNode(n);
        sectors.push({
          level: "sector", name: n.data.name, node: n, rect: sr, band: bandOf(sr, signalBar("sector")),
          median: median(n.leaves().map(function (l) { return l.data.row[spec.key]; }))
        });
      } else if (kind === "industry") {
        var ir = rectOfNode(n);
        industries.push({
          level: "industry", name: n.data.name, sector: n.parent.data.name, node: n, rect: ir,
          band: bandOf(ir, signalBar("industry")),
          median: median(n.leaves().map(function (l) { return l.data.row[spec.key]; }))
        });
      } else if (kind === "leaf") {
        var rect = rectOfNode(n);
        if (rect.w <= 0 || rect.h <= 0) zeroArea += 1;
        leaves.push({
          sym: n.data.name, row: n.data.row,
          sector: (n.parent && n.parent.data && n.parent.data.sector) || (n.parent && n.parent.parent && n.parent.parent.data && n.parent.parent.data.name) || "",
          ind: (n.parent && n.parent.data && n.parent.data.name) || "",
          rect: rect, node: n, spec: spec
        });
      }
    });
    return { sectors: sectors, industries: industries, leaves: leaves, zeroArea: zeroArea };
  }

  // ── §4.5 hit-testing: flat leaf array + a uniform 40px grid index ──────────
  function buildIndex(leaves, W, H) {
    var cols = Math.max(1, Math.ceil(W / GRID));
    var rows = Math.max(1, Math.ceil(H / GRID));
    var cells = new Array(cols * rows);
    for (var i = 0; i < leaves.length; i++) {
      var r = leaves[i].rect;
      if (r.w <= 0 || r.h <= 0) continue;
      var cx0 = Math.floor(r.x / GRID), cx1 = Math.floor((r.x + r.w - 1) / GRID);
      var cy0 = Math.floor(r.y / GRID), cy1 = Math.floor((r.y + r.h - 1) / GRID);
      for (var cy = cy0; cy <= cy1; cy++) {
        for (var cx = cx0; cx <= cx1; cx++) {
          var k = cy * cols + cx;
          if (k < 0 || k >= cells.length) continue;
          (cells[k] || (cells[k] = [])).push(i);
        }
      }
    }
    return { cols: cols, rows: rows, cells: cells, n: leaves.length };
  }

  function hitLeaf(index, leaves, x, y) {
    if (!index) return null;
    var cx = Math.floor(x / GRID), cy = Math.floor(y / GRID);
    if (cx < 0 || cy < 0 || cx >= index.cols || cy >= index.rows) return null;
    var bucket = index.cells[cy * index.cols + cx];
    if (!bucket) return null;
    for (var i = 0; i < bucket.length; i++) {
      var leaf = leaves[bucket[i]];
      var r = leaf.rect;
      if (x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h) return leaf;
    }
    return null;
  }

  function hitRect(list, x, y) {
    for (var i = 0; i < list.length; i++) {
      var r = list[i].rect;
      if (r.w > 0 && r.h > 0 && x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h) return list[i];
    }
    return null;
  }

  // Bars are hit-tested on their BAND (the 18/13px strip), never the whole node.
  function hitBand(inst, x, y) {
    for (var i = 0; i < inst.bandList.length; i++) {
      var b = inst.bandList[i], r = b.rect;
      if (r.w > 0 && r.h > 0 && x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h) return b;
    }
    return null;
  }

  function bandListOf(bars) {
    return bars.map(function (b) {
      return { rect: b.band || b.rect, level: b.level, name: b.name, sector: b.sector };
    });
  }

  // ── rendering: ONE DPR-scaled canvas (§4.4) ────────────────────────────────
  // A.1 (hover micro-copy): `key` names the term in the ONE registry
  // (ui/js/copy.js, inlined before this file) — the element is stamped with
  // data-explain + the registry's title at creation. No registry (a Node sandbox)
  // means no title, never a throw.
  function copyText(key, extra) {
    try {
      if (win && win.SATMapsCopy && typeof win.SATMapsCopy.title === "function") return win.SATMapsCopy.title(key, extra);
    } catch (e) { /* no registry */ }
    return "";
  }
  function copyAttrStr(key, extra) {
    try {
      if (win && win.SATMapsCopy && typeof win.SATMapsCopy.attrs === "function") return win.SATMapsCopy.attrs(key, extra);
    } catch (e) { /* no registry */ }
    return "";
  }
  function stampCopy(e, key, extra) {
    if (!e || !key || typeof e.setAttribute !== "function") return e;
    var t = copyText(key, extra);
    if (!t) return e;
    e.setAttribute("data-explain", key);
    e.setAttribute("title", t);
    return e;
  }
  function el(tag, cls, key) {
    var e = doc.createElement(tag);
    if (cls) e.className = cls;
    if (key) stampCopy(e, key);
    return e;
  }

  function scaledRect(r, s) {
    var w = r.w * s, h = r.h * s;
    return { x: r.x + (r.w - w) / 2, y: r.y + (r.h - h) / 2, w: w, h: h };
  }

  function intersects(a, b) {
    return !(a.x + a.w < b.x || b.x + b.w < a.x || a.y + a.h < b.y || b.y + b.h < a.y);
  }

  function unionRect(a, b) {
    if (!a) return b;
    if (!b) return a;
    var x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
    var x1 = Math.max(a.x + a.w, b.x + b.w), y1 = Math.max(a.y + a.h, b.y + b.h);
    return { x: x, y: y, w: x1 - x, h: y1 - y };
  }

  function padRect(r, p) {
    return { x: r.x - p, y: r.y - p, w: r.w + 2 * p, h: r.h + 2 * p };
  }

  // Defect 2 (Checkpoint E, 2026-09-22): ONE predicate for "this tile reaches the
  // canvas". paint() and drawLeaf() skip exactly the rects that fail it, and the
  // footer's "tiles too small to draw" count must be that same set — never a
  // second, drifting test. (d3's .round(true) gives integer rects, so the old
  // `w < 1` test happened to agree with `w <= 0`; sharing this predicate keeps
  // them identical even if rounding or animated rects ever change.)
  function drawableRect(r) { return !!r && r.w > 0 && r.h > 0; }

  // Fit text to a pixel budget: shrink, then ellipsis, then give up (null) so a
  // label is never wider than its tile (Checkpoint D: 0 violations).
  function fitText(ctx, text, maxW, font) {
    if (!text || maxW <= 2) return null;
    ctx.font = font;
    if (ctx.measureText(text).width <= maxW) return text;
    var cut = text;
    while (cut.length > 1) {
      cut = cut.slice(0, -1);
      if (ctx.measureText(cut + "…").width <= maxW) return cut + "…";
    }
    return null;
  }

  function drawHatch(ctx, r) {
    if (r.w < 3 || r.h < 3) return;
    ctx.save();
    ctx.beginPath();
    ctx.rect(r.x, r.y, r.w, r.h);
    ctx.clip();
    ctx.strokeStyle = HATCH_INK_NOW();
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (var d = -r.h; d < r.w; d += HATCH_STEP) {
      ctx.moveTo(r.x + d, r.y + r.h);
      ctx.lineTo(r.x + d + r.h, r.y);
    }
    ctx.stroke();
    ctx.restore();
  }

  function drawLeafLabels(ctx, leaf, r) {
    var tier = labelTier(r.w, r.h);
    if (!tier) return;
    // Missing-return tiles still have a real neutral fill and must retain the
    // guide's em-dash identity label; choose ink against that fill as usual.
    var ink = labelInkFor(leaf.colour || NULL_FILL_NOW());
    if (!ink) return;
    var cx = r.x + r.w / 2;
    var cy = r.y + r.h / 2;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    if (tier === 3) {
      var tick = fitText(ctx, leaf.sym, r.w - 6, FONT_TICKER_BIG);
      if (!tick) tick = fitText(ctx, leaf.sym, r.w - 6, FONT_TICKER_MID);
      if (!tick) return;
      var tickFont = ctx.measureText(tick).width > r.w - 6 ? FONT_TICKER_MID : FONT_TICKER_BIG;
      ctx.font = tickFont;
      ctx.fillStyle = ink;
      ctx.fillText(tick, cx, cy - 7);
      var ret = fmtPct(leaf.row[leaf.spec.key]);
      if (ctx.measureText(ret).width <= r.w - 4) {
        ctx.font = FONT_RET_BIG;
        ctx.fillStyle = ink;
        ctx.fillText(ret, cx, cy + 8);
      }
      return;
    }
    var t2 = fitText(ctx, leaf.sym, r.w - 4, FONT_TICKER_MID);
    if (!t2) return;
    ctx.font = FONT_TICKER_MID;
    ctx.fillStyle = ink;
    ctx.fillText(t2, cx, cy);
  }

  function strataOf(r, leaf, inst) {
    var spec = (inst && inst.windowSpec) || leaf.spec || WINDOWS[1];
    var on = !inst || inst.strata !== false;
    if (!on || r.h < 24) return [{ x: r.x, y: r.y, w: r.w, h: r.h, key: spec.key, span: spec.span, main: true }];
    var other = spec.key === "c5" ? ["c", "c21"] : spec.key === "c21" ? ["c", "c5"] : ["c5", "c21"];
    var spans = { c: WINDOWS[1].span, c5: WINDOWS[5].span, c21: WINDOWS[21].span };
    var hMain = Math.round(r.h * 0.72);
    var hA = Math.round(r.h * 0.14);
    var hB = r.h - hMain - hA;
    return [
      { x: r.x, y: r.y, w: r.w, h: hMain, key: spec.key, span: spec.span, main: true },
      { x: r.x, y: r.y + hMain, w: r.w, h: hA, key: other[0], span: spans[other[0]], main: false },
      { x: r.x, y: r.y + hMain + hA, w: r.w, h: hB, key: other[1], span: spans[other[1]], main: false }
    ];
  }
  function tileTier(w, h) {
    if (w >= 220 && h >= 140) return "D";
    if (w >= 150 && h >= 92) return "C";
    if (w >= 96 && h >= 56) return "B";
    return "A";
  }
  function sparkPoints(row) {
    if (row._spark) return row._spark;
    var bars = [];
    try { bars = (win && typeof win.getStockCandles === "function") ? (win.getStockCandles(row) || []) : []; } catch (e) { bars = []; }
    var closes = [];
    for (var i = Math.max(0, bars.length - 20); i < bars.length; i++) {
      var b = bars[i];
      var c = Array.isArray(b) ? b[3] : (b && b.c);
      if (isNum(c)) closes.push(c);
    }
    row._spark = closes;
    return closes;
  }
  function drawTier(ctx, leaf, main, inst) {
    if (!inst || !inst.zoomSector || inst.animLeft > 0) return;
    var tier = tileTier(main.w, main.h);
    if (tier === "A") return;
    ctx.save();
    ctx.beginPath();
    ctx.rect(main.x, main.y, main.w, main.h);
    ctx.clip();
    var closes = sparkPoints(leaf.row);
    if (closes.length >= 2) {
      var min = Math.min.apply(null, closes), max = Math.max.apply(null, closes);
      var span = max - min || 1;
      var top = main.y + main.h * 0.55;
      var bot = main.y + main.h - 6;
      ctx.beginPath();
      closes.forEach(function (c, i) {
        var x = main.x + 6 + (main.w - 12) * (i / (closes.length - 1));
        var y = bot - ((c - min) / span) * (bot - top);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.strokeStyle = "rgba(255,255,255,.75)";
      ctx.lineWidth = 1.25;
      ctx.stroke();
    }
    if (tier === "C" || tier === "D") {
      var rs = leaf.row.rs63Pctile;
      if (isNum(rs)) {
        var cx = main.x + main.w - 14, cy = main.y + 14;
        ctx.beginPath();
        ctx.strokeStyle = "rgba(255,255,255,.18)";
        ctx.lineWidth = 2;
        ctx.arc(cx, cy, 7, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.strokeStyle = "rgba(255,255,255,.85)";
        ctx.arc(cx, cy, 7, -Math.PI / 2, -Math.PI / 2 + (rs / 100) * Math.PI * 2);
        ctx.stroke();
        // TIER CONTENT: the RS and RV numbers beside the ring (Pro voice).
        ctx.font = FONT_TICKER_MID;
        ctx.fillStyle = "rgba(255,255,255,.9)";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        var rv = leaf.row.rvol20;
        ctx.fillText("RS " + Math.round(rs) + (isNum(rv) ? " · RV " + rv.toFixed(1) : ""),
          main.x + main.w - 26, cy);
      }
      // TIER CONTENT: the entry chip. pastAdr is NOT in the payload (153 columns,
      // verified 2026-09-26), so the distance is measured from the row's own
      // close and pivot — the same numbers the card shows (one formula, R5).
      var pxN = leaf.row.px, piv = leaf.row.planPivot;
      var chip = "";
      if (isNum(pxN) && isNum(piv) && piv > 0) {
        var rel = (pxN - piv) / piv * 100;
        chip = rel < -0.5 ? "needs to rise" : rel <= 0.5 ? "at trigger" : "extended";
      }
      if (chip) {
        ctx.font = "700 10px sans-serif";
        ctx.fillStyle = "rgba(0,0,0,.45)";
        var tw = ctx.measureText(chip).width + 8;
        ctx.fillRect(main.x + main.w - tw - 4, main.y + main.h - 16, tw, 12);
        ctx.fillStyle = "#fff";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(chip, main.x + main.w - 8, main.y + main.h - 10);
      }
    }
    if (tier === "D") {
      // TIER CONTENT: the money line — ADR in %, the day's turn in ₹ cr, and the
      // size in ₹ at the profile's default risk. Null is never zero (R3): a
      // missing value prints "—" with its reason, never 0.
      ctx.font = FONT_TICKER_MID;
      ctx.fillStyle = "rgba(255,255,255,.92)";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      var adr = leaf.row.adr20, turn = leaf.row.adtvCr;
      var money = [];
      money.push(isNum(adr) ? "ADR " + adr.toFixed(1) + "%" : "ADR —");
      money.push(isNum(turn) ? turn.toFixed(2) + " cr/day" : "turnover —");
      if (isNum(adr) && isNum(leaf.row.px)) {
        // ~₹1.5L at the standard 2% risk on a 1 ADR stop, shown as a rough band
        var perShareRisk = leaf.row.px * (adr / 100) * 0.5;   // half the stop sits inside the day
        var sh = perShareRisk > 0 ? Math.floor(150000 / perShareRisk) : 0;
        money.push(sh > 0 ? "≈ " + sh + " sh" : "size — (stop too wide)");
      }
      ctx.fillText(money.join("  ·  "), main.x + 6, main.y + main.h - 10);
    }
    ctx.restore();
  }
  function drawOverviewLeaf(ctx, leaf, hovered, r) {
    var spec = leaf.spec || WINDOWS[1];
    var col = colourFor(leaf.row[spec.key], spec.span);
    ctx.fillStyle = col || NULL_FILL_NOW();
    ctx.fillRect(r.x, r.y, r.w, r.h);
    if (!col) drawHatch(ctx, r);
    leaf.colour = col || leaf.colour;
    if (hovered) {
      ctx.strokeStyle = "#1F3BFF";
      ctx.lineWidth = 3;
      ctx.strokeRect(r.x + 1.5, r.y + 1.5, Math.max(0, r.w - 3), Math.max(0, r.h - 3));
    }
    if (r.w < 46 || r.h < 22) return;
    var ink = labelInkFor(leaf.colour || NULL_FILL_NOW()) || bestInk(leaf.colour);
    ctx.fillStyle = ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    var nameFont = "700 11px ui-monospace, SFMono-Regular, Menlo, monospace";
    var name = fitText(ctx, String(leaf.sym), r.w - 8, nameFont);
    if (!name) return;
    ctx.font = nameFont;
    ctx.fillText(htmlDecode(name), r.x + 4, r.y + 4);
    if (r.w >= 64 && r.h >= 34) {
      ctx.font = "700 11px ui-monospace, SFMono-Regular, Menlo, monospace";
      ctx.fillText(fmtPct(leaf.row[spec.key], 1), r.x + 4, r.y + 18);
    }
  }
  function drawLeaf(ctx, leaf, hovered, rectIn, inst) {
    var r = rectIn || (hovered ? scaledRect(leaf.rect, HOVER_SCALE) : leaf.rect);
    if (!drawableRect(r)) return;
    if (leaf.overview) { drawOverviewLeaf(ctx, leaf, hovered, r); return; }
    var bands = strataOf(r, leaf, inst);
    var main = bands[0];
    var shade = (inst && inst.shade === "halftone") ? vzHalftone() : null;
    bands.forEach(function (b) {
      var col = colourFor(leaf.row[b.key], b.span);
      if (col && shade && b.w >= SHADE_MIN_TILE && b.h >= SHADE_MIN_TILE) {
        // S-14f (E11): the area fill as a print dot-screen — dot radius carries
        // the move's magnitude, the tile colour is unchanged. One extra pass
        // per drawable band; paint() records the cost.
        var v = leaf.row[b.key];
        var w = isNum(v) ? Math.min(1, Math.max(0.18, Math.abs(v) / (b.span || 1))) : 0.18;
        var n = shade.halftoneFill(ctx, [
          { x: b.x, y: b.y }, { x: b.x + b.w, y: b.y },
          { x: b.x + b.w, y: b.y + b.h }, { x: b.x, y: b.y + b.h }
        ], { step: 6, alpha: 0.85, colour: col, weight: function () { return w; } });
        if (n) {
          inst._shadeDots += n;
          inst._shadeTiles += 1;
        } else {
          ctx.fillStyle = col;
          ctx.fillRect(b.x, b.y, b.w, b.h);
        }
      } else {
        ctx.fillStyle = col || NULL_FILL_NOW();
        ctx.fillRect(b.x, b.y, b.w, b.h);
      }
      if (!col) drawHatch(ctx, b);
      if (!b.main && b.y > r.y) {
        ctx.strokeStyle = "rgba(38,41,49,.7)";
        ctx.beginPath();
        ctx.moveTo(b.x, b.y + 0.5);
        ctx.lineTo(b.x + b.w, b.y + 0.5);
        ctx.stroke();
      }
    });
    leaf.colour = colourFor(leaf.row[main.key], main.span) || leaf.colour;
    if (hovered) {
      ctx.strokeStyle = signalOn() ? "#1F3BFF" : HOVER_OUTLINE;
      ctx.lineWidth = signalOn() ? 3 : 1;
      ctx.strokeRect(r.x + 0.5, r.y + 0.5, r.w - 1, r.h - 1);
    }
    drawLeafLabels(ctx, leaf, main);
    drawTier(ctx, leaf, main, inst);
  }

  function drawBar(ctx, bar) {
    var r = bar.band || bar.rect;
    if (r.w <= 0 || r.h <= 0) return;
    var isSector = bar.level === "sector";
    var sig = signalOn();
    ctx.fillStyle = sig ? token("--sig-ink", "#121212") : BAR_FILL_NOW();
    ctx.fillRect(r.x, r.y, r.w, r.h);
    var mid = r.y + r.h / 2;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.fillStyle = sig ? token("--sig-bone", "#F4F1EA") : (isSector ? SECTOR_INK_NOW() : IND_INK_NOW());
    var font = sig
      ? ((r.h <= 20) ? FONT_BAR_SECTOR : (isSector ? "700 14px system-ui, sans-serif" : "600 12px system-ui, sans-serif"))
      : (isSector ? FONT_BAR_SECTOR : FONT_BAR_IND);
    var label = isSector ? String(bar.name).toUpperCase() : String(bar.name);
    var medText = (isSector && isNum(bar.median)) ? fmtPct(bar.median) : null;
    ctx.font = font;
    var medW = medText ? ctx.measureText(medText).width + 8 : 0;
    var name = fitText(ctx, label, r.w - 8 - medW, font);
    if (name) {
      ctx.font = font;
      ctx.fillStyle = sig ? token("--sig-bone", "#F4F1EA") : (isSector ? SECTOR_INK_NOW() : IND_INK_NOW());
      ctx.fillText(name, r.x + 4, mid);      // left-aligned with 4px padding (§4.4)
    }
    if (medText) {
      ctx.font = font;
      ctx.fillStyle = sig ? token("--sig-bone", "#F4F1EA") : SECTOR_INK_NOW();
      ctx.textAlign = "right";
      ctx.fillText(medText, r.x + r.w - 4, mid);
      ctx.textAlign = "left";
    }
  }

  function writeExcl(inst) {
    inst.exclEl.textContent = inst.stats.excluded.total + " excluded (ETFs " +
      inst.stats.excluded.etf + " · unmapped " + inst.stats.excluded.unmapped + ")" +
      (inst.stats.subPixel ? " · " + inst.stats.subPixel + " tiles too small to draw (" +
        inst.stats.subPixelPct.toFixed(2) + "% of turnover)" : "");
  }
  function buildLegend(inst) {
    var legend = inst.legendEl;
    legend.innerHTML = "";
    if (inst && inst.overview) {
      var specOv = inst.windowSpec;
      var scaleOv = el("span", "hm-scale");
      rampTokens().forEach(function (hex) {
        var sw = el("i", "hm-swatch");
        sw.style.background = hex;
        scaleOv.appendChild(sw);
      });
      legend.appendChild(scaleOv);
      var spanLab = el("span", "hm-lg-span");
      spanLab.textContent = "\u2212" + specOv.span + "% \u2192 +" + specOv.span + "%";
      legend.appendChild(spanLab);
      writeExcl(inst);
      return;
    }
    if (!inst || inst.strata !== false) {
      var note = el("span", "hm-strata-note");
      note.textContent = (inst && inst.words)
        ? "A green tile with red strips = up today but falling over the week and month. All green = trend and today agree."
        : "top: today · strips: 5 days | 1 month";
      legend.appendChild(note);
    }
    var spec = inst.windowSpec;
    var scale = el("span", "hm-scale");
    for (var i = 0; i < PALETTE.length; i++) {
      var v = (i - 3) * spec.span / 3;
      var sw = el("i", "hm-swatch", "hm-scale");
      var lb = el("span", "hm-swatch-lab", "hm-scale");
      var dec = Math.abs(v - Math.round(v)) < 1e-9 ? 0 : 1;
      lb.textContent = i === 3 ? "0" : fmtPct(v, dec);
      // The label rounds some window stops (for example ±5D thirds) to one
      // decimal. Sample the same value the viewer sees so legend and tile agree.
      var shownValue = i === 3 ? 0 : Number(lb.textContent.replace("%", ""));
      sw.style.background = colourFor(shownValue, spec.span);
      var item = el("span", "hm-lg-item");
      item.appendChild(sw);
      item.appendChild(lb);
      scale.appendChild(item);
    }
    legend.appendChild(scale);
    var meta = el("span", "hm-lg-meta", "hm-size-meta");
    meta.textContent = "size: " + (inst.sizeBy === "cap" ? "market cap" : "20-day turnover") +
      " · window: " + spec.label + (inst.shade === "halftone" ? " · shade: halftone" : "");
    legend.appendChild(meta);
    writeExcl(inst);
  }

  function buildNoData(inst) {
    var box = inst.nodataEl;
    box.innerHTML = "";
    var list = inst.noDataList || [];
    if (!list.length) { box.hidden = true; return; }
    box.hidden = false;
    var head = el("span", "hm-nodata-h", "hm-nodata");
    head.textContent = "no turnover data (" + list.length + ")";
    box.appendChild(head);
    var ul = el("span", "hm-nodata-list");
    ul.textContent = list.map(function (n) { return n.s; }).join(" · ");
    box.appendChild(ul);
  }

  // ── instance ───────────────────────────────────────────────────────────────
  function motion() {
    if (win && win.SatMapsMotion) return win.SatMapsMotion;
    if (typeof SatMapsMotion !== "undefined" && SatMapsMotion) return SatMapsMotion;
    return null;
  }

  function waveDelayOf(x, y, W, H, total) {
    var M = motion();
    if (M && typeof M.waveDelay === "function") return M.waveDelay(x, y, W, H, total);
    var span = W + H;
    return span > 0 ? ((x + y) / span) * total : 0;
  }

  function rectNow(leaf) { return leaf.anim || leaf.rect; }
  function snapshotPaintRow(row, leafSpec) {
    // Keep only the row fields consumed by drawLeaf/drawTier: selected window,
    // strata, spark/candle source, and the visible tier metrics.
    var copy = {};
    var keys = ["s", "candles", "_spark", "rs63Pctile", "rvol20", "px", "planPivot", "adr20", "adtvCr",
      leafSpec && leafSpec.key, "c", "c5", "c21"];
    for (var i = 0; i < keys.length; i++) {
      var key = keys[i];
      if (key) copy[key] = row[key];
    }
    return copy;
  }

  function schedulePaint(inst) {
    if (inst.paintQueued || !inst.alive) return;
    inst.paintQueued = true;
    var run = function () { inst.paintQueued = false; if (inst.alive) paint(inst); };
    if (win && typeof win.requestAnimationFrame === "function") win.requestAnimationFrame(run);
    else setTimer(run, 16);
  }

  function updatePaintVisibility(inst) {
    if (!inst || !inst.alive) return;
    if (!paintIsVisible(inst)) {
      if (inst._paintJob) {
        inst._paintGeneration = (inst._paintGeneration == null ? 0 : inst._paintGeneration) + 1;
        cancelPaintJob(inst);
      }
      inst._paintPending = true;
      return;
    }
    if (inst._paintPending) schedulePaint(inst);
  }

  function setTimer(fn, ms) {
    if (typeof setTimeout === "function") return setTimeout(fn, ms);
    if (win && typeof win.setTimeout === "function") return win.setTimeout(fn, ms);
    fn();
    return null;
  }
  function killTimer(t) { if (t !== null && typeof clearTimeout === "function") clearTimeout(t); }

  // Large full-map paints are built offscreen in bounded requestAnimationFrame
  // slices and swapped only when complete. Hover-region paints stay synchronous.
  // The staging canvas keeps the visible map atomic while leaves are processed.
  var PAINT_SLICE_BUDGET_MS = 6;
  var paintFrameBatches = Object.create(null);
  var paintFrameOrder = [];
  function recordPaintFrame(timestamp, duration) {
    if (!win || !isNum(timestamp)) return;
    var key = String(timestamp);
    var batch = paintFrameBatches[key];
    if (!batch) {
      batch = paintFrameBatches[key] = { timestamp: timestamp, totalMs: 0, callbacks: 0 };
      paintFrameOrder.push(key);
      win.requestAnimationFrame(function () {
        var done = paintFrameBatches[key];
        if (!done) return;
        delete paintFrameBatches[key];
        var at = paintFrameOrder.indexOf(key);
        if (at !== -1) paintFrameOrder.splice(at, 1);
        var history = win.__satmapsShadeFrameTotals || (win.__satmapsShadeFrameTotals = []);
        history.push({ timestamp: done.timestamp, totalMs: Math.round(done.totalMs * 100) / 100, callbacks: done.callbacks });
        if (history.length > 120) history.shift();
      });
    }
    batch.totalMs += duration;
    batch.callbacks += 1;
  }
  function paintIsVisible(inst) {
    if (doc && doc.visibilityState === "hidden") return false;
    if (!inst.canvas || typeof inst.canvas.getBoundingClientRect !== "function" || !win) return true;
    var r;
    try { r = inst.canvas.getBoundingClientRect(); } catch (e) { return false; }
    var vw = isNum(win.innerWidth) ? win.innerWidth : 0, vh = isNum(win.innerHeight) ? win.innerHeight : 0;
    return !!r && r.width > 0 && r.height > 0 && r.right > 0 && r.bottom > 0 && r.left < vw && r.top < vh;
  }
  function paintStyleStamp() {
    var root = doc && doc.documentElement;
    var parts = [signalOn(), root && root.getAttribute ? root.getAttribute("data-theme") : "",
      root && root.getAttribute ? root.getAttribute("data-edition") : ""];
    for (var i = 0; i < 9; i++) parts.push(token("--div-" + i, ""));
    ["--bg", "--text", "--ink-3", "--sig-ink", "--sig-bone"].forEach(function (name) { parts.push(token(name, "")); });
    return parts.join("\u001f");
  }
  function cancelPaintJob(inst) {
    var job = inst && inst._paintJob;
    if (!job) return;
    job.cancelled = true;
    if (job.raf != null && win && typeof win.cancelAnimationFrame === "function") {
      try { win.cancelAnimationFrame(job.raf); } catch (e) { /* stale callbacks also check identity */ }
    }
    inst._paintJob = null;
  }
  function canSlicePaint(inst, region) {
    return !region && inst && inst.leaves && inst.leaves.length > 120 &&
      typeof module === "undefined" && win && typeof win.requestAnimationFrame === "function" &&
      inst.canvas && typeof inst.canvas.getContext === "function";
  }
  function chunkedPaint(inst) {
    if (inst._paintJob) cancelPaintJob(inst);
    if (!paintIsVisible(inst)) { inst._paintPending = true; return; }
    var setupStart = nowMs();
    var stage = inst.stageCanvas;
    if (!stage) {
      stage = doc.createElement("canvas");
      inst.stageCanvas = stage;
    }
    stage.width = inst.canvas.width;
    stage.height = inst.canvas.height;
    var sctx = stage.getContext && stage.getContext("2d");
    if (!sctx) { paintSync(inst); return; }
    var job = {
      cancelled: false, generation: inst._paintGeneration == null ? 0 : inst._paintGeneration,
      started: setupStart, setupMs: 0, slices: 0, maxFrameMs: 0, frameWorkMs: [],
      width: inst.W, height: inst.H, dpr: inst.dpr,
      shade: inst.shade || "flat", arriving: inst.arriving === true,
      hovered: inst.hovered, windowSpec: inst.windowSpec, strata: inst.strata, words: inst.words,
      styleStamp: paintStyleStamp(), signal: signalOn(), bg: signalOn() ? BG_NOW() : BG,
      leaves: inst.leaves.map(function (leaf) {
        var r = rectNow(leaf);
        var snap = Object.assign({}, leaf, { row: snapshotPaintRow(leaf.row, leaf.spec) });
        return { leaf: snap, rect: { x: r.x, y: r.y, w: r.w, h: r.h }, skip: leaf === inst.hovered };
      }).filter(function (item) { return !item.skip && drawableRect(item.rect); }),
      bars: inst.bars.map(function (bar) { return Object.assign({}, bar, { rect: bar.rect && Object.assign({}, bar.rect), band: bar.band && Object.assign({}, bar.band) }); }),
      cursor: 0, barCursor: 0,
      hoverRect: inst.hovered ? scaledRect(rectNow(inst.hovered), HOVER_SCALE) : null
    };
    inst._paintJob = job;
    inst._shadeDots = 0;
    inst._shadeTiles = 0;
    sctx.setTransform(job.dpr, 0, 0, job.dpr, 0, 0);
    sctx.fillStyle = job.bg;
    sctx.fillRect(0, 0, inst.W, inst.H);
    job.setupMs = nowMs() - job.started;

    function jobCurrent() {
      return inst.alive && !job.cancelled && inst._paintJob === job &&
        job.generation === (inst._paintGeneration == null ? 0 : inst._paintGeneration) && inst.W === job.width &&
        inst.H === job.height && inst.dpr === job.dpr && (inst.shade || "flat") === job.shade &&
        inst.windowSpec === job.windowSpec && inst.strata === job.strata && inst.words === job.words &&
        (inst.arriving === true) === job.arriving && inst.hovered === job.hovered &&
        signalOn() === job.signal && (job.signal ? BG_NOW() : BG) === job.bg && paintStyleStamp() === job.styleStamp;
    }

    function publishStats(frameMs, complete) {
      var elapsed = Math.round((nowMs() - job.started) * 100) / 100;
      inst.shadeStats = {
        mode: job.shade, ms: elapsed, totalMs: complete ? elapsed : null, setupMs: Math.round(job.setupMs * 100) / 100,
        sliceMs: Math.round(frameMs * 100) / 100, maxFrameMs: Math.round(job.maxFrameMs * 100) / 100,
        maxSliceMs: Math.round(job.maxFrameMs * 100) / 100, frames: job.slices,
        frameWorkMs: job.frameWorkMs.slice(), dots: inst._shadeDots, tiles: inst._shadeTiles,
        complete: !!complete
      };
      try { if (win) win.__satmapsShadeStats = inst.shadeStats; } catch (e) { /* probe hook */ }
    }
    function recoverStaleJob() {
      // A token/edition can change without a caller explicitly repainting. Only
      // retire this generation; never cancel a replacement installed meanwhile.
      if (inst._paintJob !== job) return;
      cancelPaintJob(inst);
      if (inst.alive && paintIsVisible(inst)) {
        inst._paintPending = true;
        schedulePaint(inst);
      }
    }
    function nextSlice(rafTimestamp) {
      var callbackStart = nowMs();
      var setupCharge = job.setupPending ? job.setupMs : 0;
      job.setupPending = false;
      function finishCallback(complete) {
        // The reported frame includes this callback's guard/draw/commit work,
        // scheduling, first stats publication, and synchronous setup charged
        // to the first RAF. Aggregation itself is diagnostic bookkeeping.
        publishStats(nowMs() - callbackStart + setupCharge, complete);
        var duration = nowMs() - callbackStart + setupCharge;
        job.maxFrameMs = Math.max(job.maxFrameMs, duration);
        job.frameWorkMs.push(Math.round(duration * 100) / 100);
        recordPaintFrame(rafTimestamp, duration);
        publishStats(duration, complete);
        return duration;
      }
      if (!jobCurrent()) {
        var ownsStaleJob = inst._paintJob === job;
        recoverStaleJob();
        if (ownsStaleJob) finishCallback(false);
        return;
      }
      if (!paintIsVisible(inst)) {
        cancelPaintJob(inst);
        inst._paintPending = true;
        finishCallback(false);
        return;
      }
      var sliceStart = nowMs();
      job.slices += 1;
      var drawInst = Object.assign({}, inst, {
        shade: job.shade, windowSpec: job.windowSpec, strata: job.strata, words: job.words,
        W: job.width, H: job.height, _shadeDots: 0, _shadeTiles: 0
      });
      while (job.cursor < job.leaves.length && nowMs() - sliceStart < PAINT_SLICE_BUDGET_MS) {
        var item = job.leaves[job.cursor++];
        var saved = null;
        if (job.arriving) { saved = item.leaf.colour; item.leaf.colour = ARRIVAL_GREY; }
        drawLeaf(sctx, item.leaf, false, item.rect, drawInst);
        if (saved !== null) item.leaf.colour = saved;
      }
      while (job.cursor >= job.leaves.length && job.barCursor < job.bars.length && nowMs() - sliceStart < PAINT_SLICE_BUDGET_MS) {
        drawBar(sctx, job.bars[job.barCursor++]);
      }
      if (job.cursor < job.leaves.length || job.barCursor < job.bars.length) {
        inst._shadeDots += drawInst._shadeDots;
        inst._shadeTiles += drawInst._shadeTiles;
        job.raf = win.requestAnimationFrame(nextSlice);
        // Include callback guards, drawing, scheduling, and stats publication.
        // First callback also carries synchronous staging/setup cost.
        finishCallback(false);
        return;
      }
      if (job.hovered) {
        var hoveredSnapshot = Object.assign({}, job.hovered, { row: Object.assign({}, job.hovered.row) });
        drawLeaf(sctx, hoveredSnapshot, true, job.hoverRect, drawInst);
      }
      inst._shadeDots += drawInst._shadeDots;
      inst._shadeTiles += drawInst._shadeTiles;
      if (!jobCurrent()) {
        var ownsStaleJobAtCommit = inst._paintJob === job;
        recoverStaleJob();
        if (ownsStaleJobAtCommit) finishCallback(false);
        return;
      }
      var ctx = inst.ctx;
      var stale = !jobCurrent() || !paintIsVisible(inst);
      var commitStart = nowMs();
      if (!stale) {
        ctx.setTransform(inst.dpr, 0, 0, inst.dpr, 0, 0);
        ctx.clearRect(0, 0, inst.W, inst.H);
        ctx.drawImage(stage, 0, 0, stage.width / inst.dpr, stage.height / inst.dpr);
      }
      var commitMs = nowMs() - commitStart;
      inst._paintJob = null;
      inst._paintPending = stale;
      if (stale && paintIsVisible(inst)) schedulePaint(inst);
      var frameMs = finishCallback(!stale);
      inst.shadeStats.commitMs = Math.round(commitMs * 100) / 100;
      try { if (win) win.__satmapsShadeStats = inst.shadeStats; } catch (e) { /* probe hook */ }
    }
    var initialMs = nowMs() - job.started;
    job.setupMs = initialMs;
    job.setupPending = true;
    // First slice also accounts for background and static overlays above.
    publishStats(initialMs, false);
    job.raf = win.requestAnimationFrame(nextSlice);
  }

  // ── the canvas paint pass (full, or one dirty region) ──────────────────────
  function paint(inst, region) {
    inst._paintGeneration = (inst._paintGeneration == null ? 0 : inst._paintGeneration) + 1;
    if (inst._paintJob) {
      cancelPaintJob(inst);
      region = null; // the staged full frame was discarded; repaint the whole current generation
    }
    if (!paintIsVisible(inst)) { inst._paintPending = true; return; }
    inst._paintPending = false;
    if (canSlicePaint(inst, region)) { chunkedPaint(inst); return; }
    paintSync(inst, region);
  }

  function paintSync(inst, region) {
    var ctx = inst.ctx;
    var t0 = nowMs();
    inst._shadeDots = 0;
    inst._shadeTiles = 0;
    var full = !region;
    ctx.fillStyle = signalOn() ? BG_NOW() : BG;
    if (full) ctx.fillRect(0, 0, inst.W, inst.H);
    else ctx.fillRect(region.x, region.y, region.w, region.h);
    // P3-63 §4.4: while the arrival is in flight every tile is painted in the
    // same uniform grey; the real colour lands when the timer repaints.
    var grey = (inst.arriving === true);
    var i;
    for (i = 0; i < inst.leaves.length; i++) {
      var l = inst.leaves[i];
      if (l === inst.hovered) continue;
      var r = rectNow(l);
      if (!drawableRect(r)) continue;         // the same predicate the footer counts (defect 2)
      var saved = null;
      if (grey) { saved = l.colour; l.colour = ARRIVAL_GREY; }
      if (full || intersects(padRect(r, 3), region)) drawLeaf(ctx, l, false, r, inst);
      if (grey) l.colour = saved;
    }
    for (i = 0; i < inst.bars.length; i++) {
      var br = inst.bars[i].band || inst.bars[i].rect;
      if (full || intersects(br, region)) drawBar(ctx, inst.bars[i]);
    }
    if (inst.hovered) {
      var hr = scaledRect(rectNow(inst.hovered), HOVER_SCALE);
      if (full || intersects(padRect(hr, HOVER_PAD), region)) drawLeaf(ctx, inst.hovered, true, hr, inst);
    }
    // S-14f (E11): the shading cost of THIS paint pass — on the instance and on
    // the window, so the probe can read it at treemap scale.
    var elapsed = Math.round((nowMs() - t0) * 100) / 100;
    inst.shadeStats = {
      mode: inst.shade || "flat",
      ms: elapsed,
      dots: inst._shadeDots,
      tiles: inst._shadeTiles,
      totalMs: elapsed,
      sliceMs: elapsed,
      maxSliceMs: elapsed,
      frames: 1, frameWorkMs: [elapsed], complete: true
    };
    try { if (win) win.__satmapsShadeStats = inst.shadeStats; } catch (e) { /* probe hook */ }
  }

  function repaintHover(inst, prev, next) {
    var a = prev ? padRect(scaledRect(rectNow(prev), HOVER_SCALE), HOVER_PAD) : null;
    var b = next ? padRect(scaledRect(rectNow(next), HOVER_SCALE), HOVER_PAD) : null;
    var u = unionRect(a, b);
    if (!u) return;
    paint(inst, {
      x: Math.max(0, Math.floor(u.x)), y: Math.max(0, Math.floor(u.y)),
      w: Math.ceil(u.w) + 2, h: Math.ceil(u.h) + 2
    });
  }

  // ── §4.5 hover: 1.06 + outline + DOM tooltip ──────────────────────────────
  function tipHtml(leaf) {
    var r = leaf.row;
    var cols = WINDOW_ORDER.map(function (k) {
      var w = WINDOWS[k];
      var v = r[w.key];
      var c = isNum(v) ? colourFor(v, w.span) : NULL_FILL_NOW();
      var hgt = isNum(v) ? Math.max(2, Math.min(14, Math.round(Math.abs(v) / w.span * 14))) : 2;
      return '<span class="hm-tip-col"><b class="hm-tip-lab">' + w.label + "</b>" +
        '<i class="hm-tip-bar' + (isNum(v) ? "" : " hm-tip-null") + '" style="background:' + c +
        ";height:" + hgt + 'px"></i>' +
        '<span class="hm-tip-val">' + fmtPct(v) + "</span></span>";
    }).join("");
    var adtv = (typeof win !== "undefined" && win && typeof win.fmtAdtv === "function")
      ? win.fmtAdtv(r.adtvCr) : (isNum(r.adtvCr) ? "₹" + r.adtvCr.toFixed(1) + "Cr" : "—");
    var setups = (r.setups && r.setups.length) ? r.setups.join(" · ") + (r.isNew ? " · NEW" : "") : null;
    var words = false;
    try { words = !!(win && win.STATE && win.STATE.mode === "beginner"); } catch (e) { words = false; }
    var meta = words
      ? (adtv + " traded per day")
      : ("ADTV " + adtv);
    var setupTxt = setups ? ("setup: " + setups) : "no setup";
    if (words && typeof win.scWordsScrub === "function") {
      meta = win.scWordsScrub(meta);
      setupTxt = win.scWordsScrub(setupTxt);
    } else if (words) {
      setupTxt = String(setupTxt)
        .replace(/\bHVC\b/g, "big-volume day").replace(/\bAVWAP\b/g, "average buyer's price")
        .replace(/\bT2T\b/g, "trade-for-trade").replace(/\bACCEL\b/g, "improving")
        .replace(/\brVol\b/g, "volume vs normal").replace(/\bRS63\b/g, "3-month strength")
        .replace(/\bADTV\b/g, "traded per day").replace(/@\d\/8/g, "of 8");
    }
    return '<div class="hm-tip-h"><b>' + leaf.sym + '</b><span>' + (leaf.ind || "—") + "</span></div>" +
      '<div class="hm-tip-strip">' + cols + "</div>" +
      '<div class="hm-tip-meta"><span' + copyAttrStr("hm-canvas") + '>' + meta + "</span>" +
      (setups ? '<span class="hm-tip-setup"' + copyAttrStr("hm-tip-setup") + '>' + setupTxt + "</span>"
              : '<span class="hm-tip-none"' + copyAttrStr("hm-tip-setup") + '>' + setupTxt + "</span>") +
      "</div>";
  }

  function placeTip(inst, mx, my) {
    var tip = inst.tipEl;
    var vw = (win && win.innerWidth) || 1600;
    var vh = (win && win.innerHeight) || 900;
    var w = tip.offsetWidth || 220, h = tip.offsetHeight || 90;
    var x = mx + 14, y = my + 14;
    if (x + w > vw - 8) x = mx - w - 14;
    if (y + h > vh - 8) y = my - h - 14;
    tip.style.left = Math.max(4, x) + "px";
    tip.style.top = Math.max(4, y) + "px";
  }

  function showTip(inst, leaf, mouse) {
    inst.tipEl.innerHTML = tipHtml(leaf);
    inst.tipEl.hidden = false;
    placeTip(inst, mouse.x, mouse.y);
  }

  function hideTip(inst) {
    inst.tipEl.hidden = true;
    inst.tipEl.innerHTML = "";
  }

  function toCanvas(inst, e) {
    var r = inst.canvas.getBoundingClientRect();
    return { x: (e.clientX - r.left), y: (e.clientY - r.top) };
  }

  function onMove(inst, e) {
    if (!inst.alive) return;
    var p = toCanvas(inst, e);
    inst.mouse = { x: e.clientX, y: e.clientY };
    var band = hitBand(inst, p.x, p.y);
    var leaf = hitLeaf(inst.index, inst.leaves, p.x, p.y);
    inst.canvas.style.cursor = (band && band.level === "sector") || leaf ? "pointer" : "default";
    if (leaf === inst.hovered) {
      if (leaf && !inst.tipEl.hidden) placeTip(inst, e.clientX, e.clientY);
      return;
    }
    var prev = inst.hovered;
    inst.hovered = leaf;
    repaintHover(inst, prev, leaf);
    if (leaf) showTip(inst, leaf, inst.mouse); else hideTip(inst);
  }

  function onLeave(inst) {
    if (!inst.alive) return;
    var prev = inst.hovered;
    inst.hovered = null;
    inst.tipLeaf = null;
    repaintHover(inst, prev, null);
    hideTip(inst);
  }

  // ── §4.5 zoom: springs on x/y/w/h for every descendant rect ────────────────
  function spring4(inst, start, target) {
    var M = motion();
    var anim = { x: start.x, y: start.y, w: start.w, h: start.h };
    if (!M || typeof M.springValue !== "function") { return { anim: null, n: 0 }; }
    var dims = [[start.x, target.x], [start.y, target.y], [start.w, target.w], [start.h, target.h]];
    // Only the dimensions that actually travel get a spring: an idle spring never
    // fires its settle event, so counting it would leave animLeft > 0 forever.
    var needed = dims.filter(function (d) { return d[0] !== d[1]; }).length;
    if (!needed) return { anim: null, n: 0 };
    var springs = dims.map(function (d) { return M.springValue(d[0], HOVER_PRESET); });
    var sx = springs[0], sy = springs[1], sw = springs[2], sh = springs[3];
    var step = function () {
      anim.x = sx.x; anim.y = sy.x; anim.w = sw.x; anim.h = sh.x;
      schedulePaint(inst);
    };
    var settled = 0;
    var done = function () {
      settled += 1;
      anim.x = sx.x; anim.y = sy.x; anim.w = sw.x; anim.h = sh.x;
      if (settled >= needed && inst.animLeft > 0) {
        inst.animLeft -= 4;
        if (inst.animLeft <= 0) finishAnim(inst);
      }
      schedulePaint(inst);
    };
    springs.forEach(function (s, i) {
      if (dims[i][0] === dims[i][1]) return;
      s._onStep = step;
      s._onSettle = done;
    });
    springs.forEach(function (s, i) { s.set(dims[i][1]); });
    // Reduced motion (or a zero-travel rect): set() already snapped every spring,
    // so there is no animation state to keep — the tile is drawn at its target
    // rect in the same frame (guide §0.4 rule 3: same capability, no frames).
    if (!springs.some(function (s) { return s.moving; })) return { anim: null, n: 0 };
    return { anim: anim, n: 4 };
  }

  function finishAnim(inst) {
    inst.leaves.forEach(function (l) { l.anim = null; });
    inst.index = buildIndex(inst.leaves, inst.W, inst.H);
    paint(inst);
  }

  // applyLayout swaps the draw lists, animating every leaf that survives the
  // change from its current rect to the new one.
  function applyLayout(inst, next, animate) {
    var oldBySym = new Map();
    inst.leaves.forEach(function (l) { oldBySym.set(l.sym, l); });
    var moving = 0, total = 0;
    next.leaves.forEach(function (nl) {
      var ol = oldBySym.get(nl.sym);
      var same = ol && ol.rect.x === nl.rect.x && ol.rect.y === nl.rect.y &&
        ol.rect.w === nl.rect.w && ol.rect.h === nl.rect.h;
      if (animate && ol && !same) {
        var st = rectNow(ol);
        var a = spring4(inst, st, nl.rect);
        nl.anim = a.anim;
        if (a.n) { moving += 1; total += a.n; }
      } else {
        nl.anim = null;
      }
    });
    inst.leaves = next.leaves;
    inst.sectors = next.sectors;
    inst.industries = next.industries;
    inst.bars = next.sectors.concat(next.industries);
    inst.bandList = bandListOf(inst.bars);
    inst.zeroArea = next.zeroArea;
    inst.index = buildIndex(next.leaves, inst.W, inst.H);
    inst.animLeft = moving ? total : 0;
    inst.hovered = null;
    hideTip(inst);
    paint(inst);
    if (inst.legendEl) buildLegend(inst);
    if (inst.rootEl && inst.rootEl.classList) inst.rootEl.classList.toggle("hm-overview", !!inst.overview);
    if (inst.overview && !inst.zoomSector) setOverviewCrumb(inst);
    return moving;
  }

  function industryTurnover(ind, field) {
    var sum = 0;
    var kids = ind.children || [];
    for (var i = 0; i < kids.length; i++) {
      var node = kids[i];
      var v = node[field];
      if (!isNum(v) && node.row) v = node.row[field];
      if (isNum(v) && v > 0) sum += v;
    }
    return sum;
  }
  function memberRows(ind) {
    var out = [];
    var kids = ind.children || [];
    for (var i = 0; i < kids.length; i++) if (kids[i].row) out.push(kids[i].row);
    return out;
  }
  // Screen 05: equal-height sector lanes. Each lane is an 18px ink header plus
  // industry cells sized by turnover. Stock squarify stays on layoutTree.
  function layoutRows(grouped, W, H, windowSpec) {
    var spec = windowSpec || WINDOWS[1];
    var field = (grouped && grouped.field) || "adtvCr";
    var HEADER = 18;
    var GAP = 4;
    var sectorsIn = (grouped && grouped.sectors) ? grouped.sectors.slice() : [];
    var sized = [];
    sectorsIn.forEach(function (sec) {
      var turn = 0;
      (sec.children || []).forEach(function (ind) { turn += industryTurnover(ind, field); });
      if (turn > 0) sized.push({ sec: sec, turn: turn });
    });
    sized.sort(function (a, b) {
      if (b.turn !== a.turn) return b.turn - a.turn;
      return a.sec.name < b.sec.name ? -1 : a.sec.name > b.sec.name ? 1 : 0;
    });
    var sectors = [], industries = [], leaves = [];
    var n = sized.length;
    if (!n || !(W > 0) || !(H > 0)) {
      return { sectors: sectors, industries: industries, leaves: leaves, zeroArea: 0, overview: true };
    }
    sized.forEach(function (item, si) {
      var y0 = Math.round(si * H / n);
      var y1 = Math.round((si + 1) * H / n);
      var headerH = Math.min(HEADER, Math.max(0, y1 - y0));
      var bodyY = y0 + headerH;
      var bodyH = Math.max(0, y1 - bodyY);
      var members = [];
      (item.sec.children || []).forEach(function (ind) {
        memberRows(ind).forEach(function (r) { members.push(r); });
      });
      sectors.push({
        level: "sector", name: item.sec.name, node: null, members: members,
        rect: { x: 0, y: y0, w: W, h: y1 - y0 },
        band: { x: 0, y: y0, w: W, h: headerH },
        median: median(members.map(function (r) { return r[spec.key]; }))
      });
      var inds = [];
      (item.sec.children || []).forEach(function (ind) {
        var turn = industryTurnover(ind, field);
        if (turn > 0) inds.push({ ind: ind, turn: turn, members: memberRows(ind) });
      });
      inds.sort(function (a, b) {
        if (b.turn !== a.turn) return b.turn - a.turn;
        return a.ind.name < b.ind.name ? -1 : a.ind.name > b.ind.name ? 1 : 0;
      });
      var total = 0;
      inds.forEach(function (d) { total += d.turn; });
      var gaps = Math.max(0, inds.length - 1) * GAP;
      var usable = Math.max(0, W - gaps);
      var x = 0;
      inds.forEach(function (d, ii) {
        var last = ii === inds.length - 1;
        var w = last ? Math.max(0, W - x) : Math.max(1, Math.round(d.turn / total * usable));
        var rect = { x: x, y: bodyY, w: w, h: bodyH };
        var indMed = median(d.members.map(function (r) { return r[spec.key]; }));
        var proxyRow = { adtvCr: d.turn };
        proxyRow[spec.key] = indMed;
        leaves.push({
          sym: d.ind.name, overview: true, sector: item.sec.name, ind: d.ind.name,
          members: d.members, row: proxyRow, rect: rect, spec: spec,
          colour: colourFor(indMed, spec.span)
        });
        industries.push({
          level: "industry", name: d.ind.name, sector: item.sec.name, node: null,
          members: d.members, rect: rect, band: { x: rect.x, y: rect.y, w: rect.w, h: 0 },
          median: indMed
        });
        x += last ? w : w + GAP;
      });
    });
    return { sectors: sectors, industries: industries, leaves: leaves, zeroArea: 0, overview: true };
  }

  function nextLayout(inst) {
    if (signalOn() && !inst.zoomSector && !inst.zoomIndustry) {
      inst.overview = true;
      return layoutRows(inst.grouped, inst.W, inst.H, inst.windowSpec);
    }
    inst.overview = false;
    return collect(layoutFor(inst, inst.zoomSector), inst.windowSpec);
  }

  function layoutFor(inst, sectorName) {
    var grouped = inst.grouped;
    if (sectorName) {
      // Zoom (§4.5): recompute the treemap for that sector alone at full W × H —
      // the sector node becomes the canvas-wide header, its industries keep their
      // 13px bars and the stocks fill what is left.
      var only = grouped.sectors.filter(function (s) { return s.name === sectorName; });
      return layoutTree({ sectors: only, field: grouped.field }, inst.W, inst.H, sectorPad);
    }
    return layoutTree({ sectors: grouped.sectors, field: grouped.field }, inst.W, inst.H, sectorPad);
  }

  function leavesWithColour(list, spec) {
    list.forEach(function (l) {
      l.spec = spec;
      l.colour = colourFor(l.row[spec.key], spec.span);
    });
    return list;
  }

  function zoomIndustry(inst, industryName) {
    if (!inst.alive || !inst.zoomSector || !industryName) return;
    var sec = null;
    for (var i = 0; i < inst.grouped.sectors.length; i++) {
      if (inst.grouped.sectors[i].name === inst.zoomSector) { sec = inst.grouped.sectors[i]; break; }
    }
    var ind = null;
    if (sec) {
      for (var j = 0; j < sec.children.length; j++) {
        if (sec.children[j].name === industryName) { ind = sec.children[j]; break; }
      }
    }
    if (!ind) return;
    inst.overview = false;
    var node = { name: industryName, sector: inst.zoomSector, children: ind.children };
    var root = layoutTree({ sectors: [node], field: inst.grouped.field }, inst.W, inst.H, function (d) {
      return d.depth === 1 ? BAR_H.industry : 0;
    });
    var next = collect(root, inst.windowSpec, { 1: "industry", 2: "leaf" });
    leavesWithColour(next.leaves, inst.windowSpec);
    inst.zoomIndustry = industryName;
    applyLayout(inst, next, true);
    setCrumb(inst);
  }
  function setOverviewCrumb(inst) {
    if (!inst.crumbEl || !signalOn()) return;
    inst.crumbEl.hidden = false;
    while (inst.crumbEl.children.length) inst.crumbEl.removeChild(inst.crumbEl.children[0]);
    var node = el("b");
    node.textContent = "ALL";
    inst.crumbEl.appendChild(node);
    if (inst.rootEl && inst.rootEl.classList) inst.rootEl.classList.remove("hm-zoomed");
  }
  function setCrumb(inst) {
    inst.crumbEl.hidden = false;
    while (inst.crumbEl.children.length) inst.crumbEl.removeChild(inst.crumbEl.children[0]);
    function add(label, fn, strong) {
      var node = strong ? el("b") : el("button", "hm-crumb-all");
      if (!strong) node.type = "button";
      node.textContent = label;
      if (fn) node.addEventListener("click", fn);
      inst.crumbEl.appendChild(node);
    }
    function sep() {
      var s = el("span", "hm-crumb-sep");
      s.textContent = "›";
      inst.crumbEl.appendChild(s);
    }
    add("All", function () { zoomOut(inst); }, false);
    sep();
    if (inst.zoomIndustry) {
      add(inst.zoomSector, function () { inst.zoomIndustry = null; zoomTo(inst, inst.zoomSector); }, false);
      sep();
      add(inst.zoomIndustry, null, true);
    } else {
      add(inst.zoomSector, null, true);
    }
    inst.rootEl.classList.add("hm-zoomed");
  }
  function zoomTo(inst, sectorName) {
    if (!inst.alive || !sectorName || inst.zoomSector === sectorName) return;
    inst.overview = false;
    var root = layoutFor(inst, sectorName);
    var next = collect(root, inst.windowSpec);
    leavesWithColour(next.leaves, inst.windowSpec);
    inst.zoomSector = sectorName;
    inst.zoomIndustry = null;
    applyLayout(inst, next, true);
    setCrumb(inst);
  }

  function zoomOut(inst) {
    if (!inst.alive || !inst.zoomSector) return;
    if (inst.zoomIndustry) {
      var sector = inst.zoomSector;
      inst.zoomIndustry = null;
      zoomTo(inst, sector);
      return;
    }
    inst.zoomSector = null;
    var next = nextLayout(inst);
    leavesWithColour(next.leaves, inst.windowSpec);
    if (inst.overview && signalOn()) setOverviewCrumb(inst);
    else {
      inst.crumbEl.hidden = true;
      while (inst.crumbEl.children.length) inst.crumbEl.removeChild(inst.crumbEl.children[0]);
      inst.rootEl.classList.remove("hm-zoomed");
    }
    applyLayout(inst, next, true);
  }

  // ── §4.5 window change: the diagonal wave ─────────────────────────────────
  function setWindow(inst, period) {
    var spec = resolveWindow(period);
    if (spec === inst.windowSpec) return inst;
    inst.windowSpec = spec;
    inst.waveGen += 1;
    var gen = inst.waveGen;
    inst.leaves.forEach(function (l) {
      var d = waveDelayOf(l.rect.x, l.rect.y, inst.W, inst.H, WAVE_MS);
      var t = setTimer(function () {
        if (!inst.alive || gen !== inst.waveGen) return;
        if (l.overview && l.members) {
          var med = median(l.members.map(function (r) { return r[spec.key]; }));
          l.row[spec.key] = med;
        }
        l.spec = spec;                                     // value snaps — never interpolated
        l.colour = colourFor(l.row[spec.key], spec.span);
        schedulePaint(inst);
      }, d);
      inst.timers.push(t);
    });
    inst.sectors.concat(inst.industries).forEach(function (b) {
      var vals = null;
      if (b.members) vals = b.members.map(function (r) { return r[spec.key]; });
      else if (b.node && typeof b.node.leaves === "function") vals = b.node.leaves().map(function (n) { return n.data.row[spec.key]; });
      if (vals) b.median = median(vals);
    });
    buildLegend(inst);
    schedulePaint(inst);
    if (inst.hovered) showTip(inst, inst.hovered, inst.mouse || { x: 0, y: 0 });
    return inst;
  }

  // ── instance lifecycle ─────────────────────────────────────────────────────
  // The beginner S2 cards legend describes the OLD view; while the heatmap is
  // mounted it stays hidden (destroy() restores it).
  function hideCardsLegend() {
    if (!doc) return undefined;
    var lg = doc.getElementById("map-legend");
    if (!lg) return undefined;
    var prev = lg.hidden;
    lg.hidden = true;
    return prev;
  }

  function onClick(inst, e) {
    if (!inst.alive) return;
    var p = toCanvas(inst, e);
    var band = hitBand(inst, p.x, p.y);
    if (band && band.level === "sector") { zoomTo(inst, band.name); return; }
    if (band && band.level === "industry" && inst.zoomSector && !inst.zoomIndustry) { zoomIndustry(inst, band.name); return; }
    var leaf = hitLeaf(inst.index, inst.leaves, p.x, p.y);
    if (!leaf) return;
    if (leaf.overview) {
      inst.zoomSector = leaf.sector;
      zoomIndustry(inst, leaf.ind);
      return;
    }
    // §7.1/§7.5: tile -> card. The tile's rect lives in canvas-local CSS px
    // (inst.W x inst.H, DPR-scaled backing store), so motion.js converts it to
    // page coordinates before the overlay is placed.
    var M = motion();
    var origin = (M && typeof M.pageRectOf === "function") ? M.pageRectOf(inst.canvas, rectNow(leaf)) : null;
    if (win && typeof win.openDrawerFromRect === "function") win.openDrawerFromRect(origin, leaf.sym);
    else if (win && typeof win.openDrawer === "function") win.openDrawer(leaf.sym);
  }

  function sizeCanvas(inst) {
    var dpr = inst.dpr;
    inst.canvas.width = Math.round(inst.W * dpr);
    inst.canvas.height = Math.round(inst.H * dpr);
    inst.canvas.style.width = inst.W + "px";
    inst.canvas.style.height = inst.H + "px";
    if (inst.ctx && inst.ctx.setTransform) inst.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function overviewCanvasHeight(container, fallback, sectorCount) {
    var lanes = Math.max(1, sectorCount || 8) * 95;
    var floorH = Math.max(fallback || 560, lanes);
    if (!signalOn() || !container) return floorH;
    var top = 0;
    try { top = container.getBoundingClientRect().top; } catch (e) { top = 0; }
    var viewH = (win && win.innerHeight) || 1000;
    // The host starts above the canvas: the ALL crumb sits in that gap. Measuring
    // the host and painting that height on the canvas pushed the last lane past
    // the laptop frame. Subtract the real gap once the canvas exists.
    var extra = 48;
    try {
      var canvas = container.querySelector("canvas.hm-canvas");
      if (canvas) {
        var gap = canvas.getBoundingClientRect().top - top;
        if (gap > 8 && gap < 140) extra = Math.round(gap) + 8;
      }
    } catch (e) {}
    var fromView = Math.round(viewH - top - extra);
    if (top > 40 && fromView >= 360) return fromView;
    var slot = container.parentElement;
    var h = slot && slot.clientHeight;
    if (!h || h < 360) return floorH;
    return Math.max(360, Math.round(h - 72));
  }

  function relayout(inst) {
    if (!inst.alive) return;
    var w = Math.round(inst.container.clientWidth || inst.W || 1200);
    inst.W = Math.max(320, w);
    var fallbackH = Math.max(560, Math.round(((win && win.innerHeight) || 1000) - 140 - 40));
    var sectorCount = (inst.grouped && inst.grouped.sectors) ? inst.grouped.sectors.length : 8;
    inst.H = overviewCanvasHeight(inst.container, fallbackH, sectorCount);
    sizeCanvas(inst);
    var next = nextLayout(inst);
    leavesWithColour(next.leaves, inst.windowSpec);
    applyLayout(inst, next, false);
    buildLegend(inst);
  }

  function destroy(inst) {
    if (!inst) return;
    inst.alive = false;
    cancelPaintJob(inst);
    inst.timers.forEach(killTimer);
    inst.timers = [];
    if (win && win.removeEventListener && inst.onResize) win.removeEventListener("resize", inst.onResize);
    if (doc && doc.removeEventListener && inst.onVisibilityChange) doc.removeEventListener("visibilitychange", inst.onVisibilityChange);
    if (inst.paintObserver) { try { inst.paintObserver.disconnect(); } catch (e) { /* teardown remains safe */ } inst.paintObserver = null; }
    if (doc && doc.removeEventListener && inst.onKey) doc.removeEventListener("keydown", inst.onKey);
    if (inst.tipEl && inst.tipEl.parentNode) inst.tipEl.parentNode.removeChild(inst.tipEl);
    if (inst.light && typeof inst.light.destroy === "function") inst.light.destroy();
    if (inst.rootEl && inst.rootEl.parentNode) inst.rootEl.parentNode.removeChild(inst.rootEl);
    if (doc && inst.prevLegendHidden !== undefined) {
      var lg = doc.getElementById("map-legend");
      if (lg) lg.hidden = inst.prevLegendHidden;      // restore the cards legend we hid
    }
    if (inst.container) inst.container.__satmapsHeatmap = null;
  }

  function create(container, rows, o) {
    var grouped = groupRows(rows, o.sizeBy);
    var W = Math.max(320, Math.round(container.clientWidth || 1200));
    var chrome = 140;
    var H = overviewCanvasHeight(container, Math.max(560, Math.round(((win && win.innerHeight) || 1000) - chrome - 40)), (grouped.sectors || []).length);
    var dpr = (win && win.devicePixelRatio) || 1;

    container.innerHTML = "";
    var rootEl = el("div", "hm-root");
    var crumbEl = el("div", "hm-crumb", "hm-crumb");
    crumbEl.hidden = true;
    var canvas = doc.createElement("canvas");
    canvas.className = "hm-canvas";
    stampCopy(canvas, "hm-canvas");   // A.1: the canvas-internal labels ride its title
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Sector map: tile size is 20-day turnover, colour is the return for the selected window");
    var legendEl = el("div", "hm-legend", "hm-scale");
    var exclEl = el("div", "hm-excl", "hm-excl");
    var nodataEl = el("div", "hm-nodata", "hm-nodata");
    nodataEl.hidden = true;
    var tipEl = el("div", "hm-tip", "hm-tip");
    tipEl.hidden = true;
    tipEl.setAttribute("role", "tooltip");
    rootEl.appendChild(crumbEl);
    rootEl.appendChild(canvas);
    // §7.2 cursor spotlight: a 160px light following the cursor, the rest of the
    // canvas at 92% brightness. It lives on its own overlay canvas right above
    // the map, so the light costs one gradient fill per frame and the map itself
    // is never repainted for it. motion.js returns null under reduced motion.
    var light = null;
    try {
      var ML = motion();
      if (ML && typeof ML.attachSpotlight === "function") light = ML.attachSpotlight(canvas);
    } catch (e) { light = null; }
    rootEl.appendChild(legendEl);
    rootEl.appendChild(exclEl);
    rootEl.appendChild(nodataEl);
    container.appendChild(rootEl);
    if (doc.body) doc.body.appendChild(tipEl);

    var inst = {
      alive: true, container: container, rootEl: rootEl, crumbEl: crumbEl, canvas: canvas,
      ctx: canvas.getContext ? canvas.getContext("2d") : null,
      light: light,                       // §7.2 cursor spotlight overlay (null under reduced motion)
      legendEl: legendEl, exclEl: exclEl, nodataEl: nodataEl, tipEl: tipEl,
      W: W, H: H, dpr: dpr, sizeBy: sizeFieldOf(o.sizeBy), sig: o.sig, grouped: grouped,
      windowSpec: o.spec, leaves: [], sectors: [], industries: [], bars: [], bandList: [], index: null,
      zeroArea: 0, zoomSector: null, zoomIndustry: null, strata: o.strata !== false,
      words: o.words === true, hovered: null, mouse: { x: 0, y: 0 }, shade: shadeOf(o),
      _paintGeneration: 0, _paintPending: false,
      animLeft: 0, waveGen: 0, paintQueued: false, timers: [], noDataList: grouped.noData
    };
    inst.stats = {
      rows: (rows || []).length, sized: grouped.sized, leaves: 0,
      excluded: grouped.excluded, noData: grouped.noData.length, zeroArea: 0
    };
    // the cards legend (beginner S2) belongs to the old view — the heatmap ships
    // its own §4.3 scale; remember its state so destroy() can put it back.
    if (doc) inst.prevLegendHidden = hideCardsLegend();
    sizeCanvas(inst);
    var next = nextLayout(inst);
    leavesWithColour(next.leaves, inst.windowSpec);
    inst.leaves = next.leaves;
    inst.sectors = next.sectors;
    inst.industries = next.industries;
    inst.bars = next.sectors.concat(next.industries);
    inst.bandList = bandListOf(inst.bars);
    inst.zeroArea = next.zeroArea;
    inst.index = buildIndex(next.leaves, inst.W, inst.H);
    if (inst.rootEl && inst.rootEl.classList) inst.rootEl.classList.toggle("hm-overview", !!inst.overview);
    if (inst.overview) setOverviewCrumb(inst);
    // Gate D (owner, option a, 2026-09-22) + defect 2 (Checkpoint E, 2026-09-22):
    // the count uses drawableRect — the SAME predicate paint()/drawLeaf() skip on —
    // so N is exactly the set of tiles that never reach the canvas, and the share
    // is their turnover over the total. Measured on the real payload at 1600×832:
    // 728 not drawn, 0 drawn with a sub-pixel rect, 0 zero-size rects drawn.
    var subPx = 0, subAdtv = 0, totAdtv = 0;
    next.leaves.forEach(function (l) {
      var a = isNum(l.row && l.row.adtvCr) ? l.row.adtvCr : 0;
      totAdtv += a;
      if (!drawableRect(l.rect)) { subPx += 1; subAdtv += a; }
    });
    inst.stats.subPixel = subPx;
    inst.stats.subPixelPct = totAdtv > 0 ? (subAdtv / totAdtv) * 100 : 0;
    inst.stats.leaves = next.leaves.length;
    inst.stats.zeroArea = next.zeroArea;
    buildLegend(inst);
    buildNoData(inst);
    // ── P3-63 §4.4 · the ARRIVAL ─────────────────────────────────────────────
    // The FIRST paint draws every tile in one uniform grey; ARRIVAL_MS later the
    // colours snap into position (ONCE per mount). Reduced motion paints in
    // colour immediately — no grey frame, no timer.
    var MArr = motion();
    var reducedArr = !!(MArr && MArr.prefersReducedMotion && MArr.prefersReducedMotion());
    // Documented TEST SEAM: the settled-state harness (tools/heatmap_test.cjs) sets
    // win.SatMapsHeatmapNoArrival = true so the recorded op list is the settled paint
    // (the arrival is covered by tools/tgt_probe.cjs's P3-63 checks instead).
    var noArr = !!(win && win.SatMapsHeatmapNoArrival === true);
    inst.arriving = !reducedArr && !noArr;
    paint(inst);
    if (inst.arriving) {
      var arrT = setTimer(function () {
        if (!inst.alive) return;
        inst.arriving = false;
        paint(inst);
      }, ARRIVAL_MS);
      if (arrT !== null) inst.timers.push(arrT);
    } else {
      inst.arriving = false;
    }

    inst.paint = function (region) { paint(inst, region); };
    inst.hitTest = function (x, y) { return hitLeaf(inst.index, inst.leaves, x, y); };
    inst.setWindow = function (p) { return setWindow(inst, p); };
    inst.zoomTo = function (name) { return zoomTo(inst, name); };
    inst.zoomOut = function () { return zoomOut(inst); };
    inst.relayout = function () { return relayout(inst); };
    inst.destroy = function () { return destroy(inst); };

    canvas.addEventListener("mousemove", function (e) { onMove(inst, e); });
    canvas.addEventListener("mouseleave", function () { onLeave(inst); });
    canvas.addEventListener("click", function (e) { onClick(inst, e); });
    if (win && win.addEventListener) {
      inst.resizeT = null;
      inst.onResize = function () {
        killTimer(inst.resizeT);
        inst.resizeT = setTimer(function () { relayout(inst); }, 150);
      };
      win.addEventListener("resize", inst.onResize);
    }
    if (doc && doc.addEventListener) {
      inst.onKey = function (e) {
        if ((e.key === "Escape" || e.keyCode === 27) && inst.alive && inst.zoomSector) zoomOut(inst);
      };
      doc.addEventListener("keydown", inst.onKey);
      inst.onVisibilityChange = function () { updatePaintVisibility(inst); };
      doc.addEventListener("visibilitychange", inst.onVisibilityChange);
    }
    if (win && typeof win.IntersectionObserver === "function") {
      inst.paintObserver = new win.IntersectionObserver(function (entries) {
        if (entries.some(function (entry) { return entry.target === canvas && entry.isIntersecting; })) updatePaintVisibility(inst);
        else if (entries.some(function (entry) { return entry.target === canvas && !entry.isIntersecting; })) updatePaintVisibility(inst);
      });
      inst.paintObserver.observe(canvas);
    }
    rootEl.__hm = inst;
    return inst;
  }

  // ── public API ─────────────────────────────────────────────────────────────
  function rowSignature(rows, sizeBy) {
    var list = rows || [];
    var sum = 0, n = 0;
    for (var i = 0; i < list.length; i++) {
      var v = list[i][sizeFieldOf(sizeBy)];
      if (isNum(v)) { sum += v; n += 1; }
    }
    return list.length + "|" + sizeFieldOf(sizeBy) + "|" + n + "|" + sum.toFixed(2) +
      "|" + (list.length ? list[0].s : "");
  }

  // renderHeatmap(container, rows, {window, sizeBy}) — §4.1: the Beginner Map
  // step's content. Re-rendering with the same row set and a new window only
  // recolours (the §4.5 wave); anything else rebuilds.
  function renderHeatmap(container, rows, opts) {
    if (!container || !doc) return null;
    var o = opts || {};
    var spec = resolveWindow(o.window);
    var sizeBy = sizeFieldOf(o.sizeBy);
    var shade = shadeOf(o);
    var sig = rowSignature(rows, sizeBy);
    var inst = container.__satmapsHeatmap;
    if (inst && inst.alive && inst.rootEl && inst.rootEl.parentNode === container &&
        inst.sig === sig && inst.sizeBy === sizeBy && (inst.shade || "flat") === shade) {
      hideCardsLegend();          // re-entering S2 must not resurrect the cards legend
      inst.strata = o.strata !== false;
      inst.words = o.words === true;
      inst.setWindow(spec);
      return inst;
    }
    if (inst) destroy(inst);
    var created = create(container, rows, { spec: spec, sizeBy: sizeBy, sig: sig, strata: o.strata, words: o.words, shade: shade });
    container.__satmapsHeatmap = created;
    last = created;
    return created;
  }

  var last = null;
  function lastInstance() { return last; }

  var API = {
    renderHeatmap: renderHeatmap,
    colourFor: colourFor,
    resolveWindow: resolveWindow,
    labelTier: labelTier,
    groupRows: groupRows,
    layoutTree: layoutTree,
    layoutRows: layoutRows,
    collect: collect,
    buildIndex: buildIndex,
    hitLeaf: hitLeaf,
    hitRect: hitRect,
    median: median,
    fmtPct: fmtPct,
    fitText: fitText,
    sectorPad: sectorPad,
    sizeFieldOf: sizeFieldOf,
    lastInstance: lastInstance,
    WINDOWS: WINDOWS,
    WINDOW_ORDER: WINDOW_ORDER,
    PALETTE: PALETTE,
    NULL_FILL: NULL_FILL,
    BG: BG,
    BAR_FILL: BAR_FILL,
    SECTOR_INK: SECTOR_INK,
    IND_INK: IND_INK,
    HOVER_OUTLINE: HOVER_OUTLINE,
    HOVER_SCALE: HOVER_SCALE,
    HATCH_STEP: HATCH_STEP,
    BAR_H: BAR_H,
    T_BIG: T_BIG,
    T_MID: T_MID,
    FONTS: {
      tickerBig: FONT_TICKER_BIG, retBig: FONT_RET_BIG, tickerMid: FONT_TICKER_MID,
      barSector: FONT_BAR_SECTOR, barInd: FONT_BAR_IND
    },
    GRID: GRID,
    WAVE_MS: WAVE_MS,
    drawableRect: drawableRect,
    /* test hooks — tools/heatmap_test.cjs only; not part of the §4.x API */
    _test: {
      drawLeaf: drawLeaf,
      drawTier: drawTier,
      drawLeafLabels: drawLeafLabels,
      labelInkFor: labelInkFor,
      drawBar: drawBar,
      buildLegend: buildLegend,
      paint: paint,
      chunkedPaint: chunkedPaint,
      rampTokens: rampTokens,
      tipHtml: tipHtml,
      spring4: spring4,
      recordPaintFrame: recordPaintFrame,
      paintStyleStamp: paintStyleStamp,
      snapshotPaintRow: snapshotPaintRow,
      paintIsVisible: paintIsVisible,
      updatePaintVisibility: updatePaintVisibility,
      cancelPaintJob: cancelPaintJob,
      destroy: destroy
    }
  };

  if (typeof module !== "undefined" && module && module.exports) module.exports = API;
  if (win) { win.SatMapsHeatmap = API; win.renderHeatmap = renderHeatmap; }
})();
