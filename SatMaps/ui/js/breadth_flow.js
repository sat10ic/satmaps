/* ui/js/breadth_flow.js — V1 Breadth Flow (replaces the scatter's content).
 *
 * Implements BUILD_GUIDE_V1_REDESIGN_2026-09-22 §5.1–§5.4 exactly:
 *   §5.1  one column per sector (14 in this payload) ordered by MEDIAN return for
 *         the current window, desc (null medians last, ties by name);
 *         column width = (W − 60) / nColumns with a 60px left axis;
 *         y = yScale(return) with the domain clamped to the 2nd–98th percentile
 *         of that window's returns across the rows shown — clamped rows are drawn
 *         ON the edge with a small ▲/▼ marker;
 *         r = 2 + 4 * sqrt(adtvCr / maxAdtv) → 2–6px (null adtvCr → 2px);
 *         beeswarm dodge per column: sort by y, scan x offsets 0, +d, −d, +2d,
 *         −2d … (d = 1px), take the first that does not overlap any already-placed
 *         particle whose |Δy| < r₁ + r₂ + 0.5, cap at ±(colWidth/2 − 4); when no
 *         slot is free the particle stacks at the cap and the count is logged;
 *         a NULL return for the window goes into a TRAY under the column (grey
 *         strip labelled `no <win> data (n)`) — never drawn at 0%.
 *   §5.2  ONE canvas 2D, DPR-scaled. Draw order: column density violin (kernel
 *         density of y, 8% opacity) → zero line (--ink-muted, 1px) → particles
 *         (--ink-2 at 70%; lens colour when a lens is active) → hover layer.
 *   §5.3  column footers are DOM: breadth ▲ 78% (share of the column's rows with
 *         return > 0 over the rows that have data), median return (.num) and the
 *         change vs the previous window (↑ +12pp). Σ column n + Σ tray n == the
 *         rows shown; the total is printed in the corner.
 *   §5.4  window change: targets first, then x/y springs (smooth) with a 0–120ms
 *         stagger by column index; Play steps 1D→3D→5D→7D→14D→1M→3M→6M holding
 *         each 1.2s AFTER settle, with a fading trail (last 12 positions, 40%→0%);
 *         click a column to drill sector → ind → sub (particles spring over, the
 *         header shrinks into the breadcrumb `All › Health`), Esc goes up one
 *         level; hover = scale 1.6 + 6px --accent glow + neighbours within 20px
 *         pushed out up to 4px (snappy) returning on leave, with a DOM mini-card
 *         (symbol, the REAL return for every window as a bar strip, RS, ADTV,
 *         setup); brush = drag on the left axis → a return band, outside particles
 *         drop to 15% opacity and footers show `n in band`; lens toggle None / RS
 *         percentile / has setup / NEW tonight / stage recoloured as a left-to-right
 *         wave (60ms per column); shortlist toggle rings the radar's names 2px
 *         --accent and drops everything else to 15%.
 *
 * Motion rules this file must not break (guide §0.4): positions may animate,
 * values may not — a window change snaps each particle's value at its own column
 * delay and only the timing is staggered; the tooltip always prints
 * row[windowKey] verbatim, never an interpolated position. prefers-reduced-motion:
 * reduce snaps every spring (motion.js) and this file forces one paint so the new
 * state is on screen in the same frame. ONE global rAF loop (motion.js) — this
 * file only schedules paints, exactly like ui/js/heatmap.js.
 *
 * Loadable in plain Node (tools/breadth_flow_test.cjs): every browser global is
 * guarded; motion comes from window.SatMapsMotion (browser) or a global
 * SatMapsMotion (Node). The API is exported through module.exports and attached
 * to window.SatMapsFlow (+ window.renderBreadthFlow) in a browser.
 */
(function () {
  "use strict";

  var win = (typeof window !== "undefined") ? window : null;
  var doc = (typeof document !== "undefined") ? document : null;
  // S-14 (force re-sort): millisecond clock for the simulation budget, guarded
  // like every other browser global here so the Node harnesses drive the same path.
  var nowMs = (typeof performance !== "undefined" && performance && typeof performance.now === "function")
    ? function () { return performance.now(); }
    : function () { return Date.now(); };
  function signalOn() {
    return !!(doc && doc.documentElement && doc.documentElement.getAttribute("data-theme") === "signal");
  }
  function nightOn() {
    return signalOn() && !!doc && doc.documentElement.getAttribute("data-edition") === "night";
  }

  function motionLib() {
    if (win && win.SatMapsMotion) return win.SatMapsMotion;
    if (typeof SatMapsMotion !== "undefined" && SatMapsMotion) return SatMapsMotion;
    return null;
  }

  // ── §6.2 effects layer · S-14: the force layout library ───────────────────
  // d3-force (v3, ISC) is vendored in ui/vendor/ and inlined into the single-file
  // build (DEC-007: "d3 approved inline-only ... no CDN"). The three modules it
  // reads from the same `d3` global (quadtree / dispatch / timer) are inlined
  // BEFORE it by the build, so by the time a window change runs, the constructor
  // exists. Guarded: a build without the vendor files silently keeps the pre-S-14
  // spring re-sort — never a throw on a hot path.
  function forceLib() {
    var g = (win && win.d3) || (typeof d3 !== "undefined" ? d3 : null);
    return (g && typeof g.forceSimulation === "function" &&
            typeof g.forceX === "function" && typeof g.forceY === "function" &&
            typeof g.forceCollide === "function") ? g : null;
  }

  // The re-sort budget, taken from the effects reference (design/previews/
  // newsprint_effects.html E01): 5 simulation ticks per frame, capped at 60.
  var FORCE_TICKS = 60;
  var FORCE_TICKS_PER_FRAME = 5;
  var FORCE_COLLIDE_PAD = 0.6;   // reference E01: collide radius = r + 0.6
  var FRAME_MS = 1000 / 60;      // stagger ms -> simulation ticks

  function isNum(v) { return typeof v === "number" && isFinite(v); }
  function num(v) { return isNum(v) ? v : 0; }

  // ── §5.1 layout constants ─────────────────────────────────────────────────
  var AXIS_W = 60;        // §5.1.1 the left axis
  var PLOT_TOP = 24;      // column label band
  var TRAY_H = 26;        // §5.1.5 the tray strip under each column
  var TRAY_GAP = 8;
  var DODGE_D = 1;        // §5.1.4 d = 1px
  var DODGE_GAP = 0.5;    // §5.1.4 the |Δy| < r₁ + r₂ + 0.5 pre-filter
  var R_MIN = 3, R_MAX = 6;   // P3-63 §4.2: the particle radius floor is 3px (was 2) —
                              // 2px dots read as dust, not as a swarm
  var DENSITY_STEP = 4;   // px between kernel-density samples
  var DENSITY_BW = 12;    // kernel bandwidth (px)

  // ── §5.2 / §5.4 drawing + motion constants ────────────────────────────────
  var BG = "#080c10";
  var INK_2 = "#b4c0cc";       // --ink-2
  var INK_MUTED = "#6b7785";   // --ink-muted
  var ACCENT = "#4cc2ff";      // --accent
  var POSITIVE = "#3fbf7f";
  var NEGATIVE = "#f0616d";
  var CAUTION = "#f2b84b";
  var TRAY_FILL = "#232a33";
  var TRAY_STROKE = "#2f3945";
  var DENSITY_ALPHA = 0.14;    // P3-63 §4.3: the density glow reads as shape at 14% (was 8%)
  var PARTICLE_ALPHA = 0.70;
  var OUT_ALPHA = 0.15;        // brush / shortlist "everything else"
  var EDGE_MARK = 5;           // ▲/▼ half-width in px
  var HOVER_SCALE = 1.6;
  var HOVER_GLOW = 6;          // px --accent glow
  var PUSH_RADIUS = 20;        // neighbours within 20px …
  var PUSH_MAX = 4;            // … pushed out up to 4px
  var SHORTLIST_RING = 2;      // px steady --accent ring
  var XH_CONTEXT_ALPHA = 0.15; // cross-surface context dim; no row/value/order change
  function particleOutline() {
    try {
      if (win && win.vz && win.vz.getVar) return win.vz.getVar(signalOn() ? "--sig-ink" : "--sig-bone", signalOn() ? "#121212" : "#F4F1EA");
    } catch (e) { /* use the semantic fallback below */ }
    return nightOn() ? "#F4F1EA" : (signalOn() ? "#121212" : "#F4F1EA");
  }
  var COL_STAGGER_MS = 120;    // §5.4 0–120ms by column index
  var LENS_WAVE_MS = 60;       // §5.4 per column
  var HOLD_MS = 1200;          // §5.4 Play hold after settle
  var TRAIL_LEN = 12;          // §5.4 last 12 positions
  var TRAIL_ALPHA = 0.40;      // 40% → 0%
  var WAVE_MS = 300;           // Appendix A colour wave (lens wave = 60ms × columns)

  // window table — the same payload fields app.js uses (FIELDS, app.js:255)
  var FIELDS = { 1: "c", 3: "c3", 5: "c5", 7: "c7", 14: "c14", 21: "c21", 63: "c63", 126: "c126" };
  var WINDOW_LABEL = { 1: "1D", 3: "3D", 5: "5D", 7: "7D", 14: "14D", 21: "1M", 63: "3M", 126: "6M" };
  var WINDOW_ORDER = [1, 3, 5, 7, 14, 21, 63, 126];
  var FONT_UI = "-apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, sans-serif";
  var FONT_NUM = "\"JetBrains Mono\", ui-monospace, Consolas, monospace";
  var WINDOWS = {};
  WINDOW_ORDER.forEach(function (w) { WINDOWS[w] = { id: w, key: FIELDS[w], label: WINDOW_LABEL[w] }; });

  function resolveWindow(w) {
    if (w && typeof w === "object" && isNum(w.id) && typeof w.key === "string") return w;
    if (isNum(w) && WINDOWS[w]) return WINDOWS[w];
    if (typeof w === "string") {
      var s = w.trim().toUpperCase();
      for (var i = 0; i < WINDOW_ORDER.length; i++) {
        if (WINDOW_LABEL[WINDOW_ORDER[i]] === s) return WINDOWS[WINDOW_ORDER[i]];
      }
      if (/^\d+$/.test(s) && WINDOWS[Number(s)]) return WINDOWS[Number(s)];
    }
    return WINDOWS[126];   // §5.3's own example is 6M
  }

  // previous window = the step before this one in the Play order (1D → none).
  function previousWindow(spec) {
    var i = WINDOW_ORDER.indexOf(spec.id);
    return i > 0 ? WINDOWS[WINDOW_ORDER[i - 1]] : null;
  }

  // ── statistics ────────────────────────────────────────────────────────────
  function median(arr) {
    var v = arr.filter(isNum).sort(function (a, b) { return a - b; });
    if (!v.length) return null;
    var m = Math.floor(v.length / 2);
    return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  }

  // percentile: linear interpolation between closest ranks, index = (n−1)·q.
  function percentile(values, q) {
    var v = values.filter(isNum).sort(function (a, b) { return a - b; });
    if (!v.length) return null;
    var idx = (v.length - 1) * q;
    var lo = Math.floor(idx), hi = Math.min(lo + 1, v.length - 1);
    return v[lo] + (v[hi] - v[lo]) * (idx - lo);
  }

  // §5.1.2 the clamped domain. Degenerate windows (all rows equal) get ±0.5.
  function yDomain(values) {
    var v = values.filter(isNum);
    if (!v.length) return { lo: -1, hi: 1 };
    var lo = percentile(v, 0.02), hi = percentile(v, 0.98);
    if (!isNum(lo) || !isNum(hi) || !(hi > lo)) { lo = lo - 0.5; hi = hi + 0.5; }
    if (!(hi > lo)) { lo = -1; hi = 1; }
    return { lo: lo, hi: hi };
  }

  // yScale(return) — plotBottom at lo, PLOT_TOP at hi; values are clamped by the
  // caller so a clamped row lands exactly on the edge.
  function yScaleOf(domain, plotTop, plotBottom) {
    var span = domain.hi - domain.lo;
    return function (v) {
      var t = (Math.min(Math.max(num(v), domain.lo), domain.hi) - domain.lo) / span;
      return plotBottom - t * (plotBottom - plotTop);
    };
  }

  // §5.1.3 radius
  function radiusOf(adtvCr, maxAdtv) {
    var a = isNum(adtvCr) && adtvCr > 0 ? adtvCr : 0;
    var m = isNum(maxAdtv) && maxAdtv > 0 ? maxAdtv : 1;
    var r = R_MIN + 4 * Math.sqrt(a / m);
    if (!(r >= R_MIN)) r = R_MIN;
    return Math.min(R_MAX, r);
  }

  // ── §5.1.4 the beeswarm dodge (pure; the harness asserts on it directly) ───
  // particles: [{ y, r, … }] — y is already the target pixel row.
  // Returns { placed, capped } where every placed particle carries .x/.off and
  // .capped (true when it had to stack at the cap).
  // Cost note: the input is processed in the caller's order, which §5.1.4 fixes as
  // "sort by y" — so `placed` is y-ordered and the overlap scan only walks the
  // |Δy| ≤ 2·R_MAX + 0.5 window (nothing outside it can overlap). An unsorted
  // input falls back to the full scan and stays correct, just slower.
  function beeswarm(particles, cx, colW) {
    var cap = colW / 2 - 4;
    if (!(cap > 0)) cap = 0;
    var maxOff = Math.floor(cap);
    var placed = [];
    var capped = 0;
    var sorted = isSortedByY(particles);
    var yWin = 2 * R_MAX + DODGE_GAP;
    var lo = 0;
    for (var i = 0; i < particles.length; i++) {
      var p = particles[i];
      var chosen = null;
      if (sorted) { while (lo < placed.length && placed[lo].y < p.y - yWin) lo++; }
      for (var m = 0; m <= maxOff && chosen === null; m++) {
        var tries = m === 0 ? [0] : [m, -m];
        for (var t = 0; t < tries.length; t++) {
          var x = cx + tries[t] * DODGE_D;
          if (freeSlot(placed, p, x, sorted ? lo : 0, sorted ? p.y + yWin : null)) {
            chosen = { x: x, off: tries[t] * DODGE_D, capped: false };
            break;
          }
        }
      }
      if (chosen === null) {
        // no slot: stack at the cap and log the count (§5.1.4)
        var side = (capped % 2 === 0) ? cap : -cap;
        chosen = { x: cx + side, off: side, capped: true };
        capped += 1;
      }
      p.x = chosen.x;
      p.off = chosen.off;
      p.capped = chosen.capped;
      placed.push(p);
    }
    return { placed: placed, capped: capped };
  }

  function isSortedByY(arr) {
    for (var i = 1; i < arr.length; i++) if (arr[i].y < arr[i - 1].y) return false;
    return true;
  }

  // A slot is free when the candidate circle does not overlap any placed circle:
  // only placed particles with |Δy| < r₁ + r₂ + 0.5 are considered (§5.1.4) and
  // "overlap" is the real circle test (distance < r₁ + r₂). yLo/yHi bound the scan
  // when `placed` is known to be y-ordered (yHi null → scan to the end).
  function freeSlot(placed, p, x, yLo, yHi) {
    var from = yLo || 0;
    for (var i = from; i < placed.length; i++) {
      var q = placed[i];
      if (yHi !== null && yHi !== undefined && q.y > yHi) break;
      var dy = Math.abs(q.y - p.y);
      var rr = p.r + q.r;
      if (dy >= rr + DODGE_GAP) continue;
      var dx = Math.abs(q.x - x);
      if (dx * dx + dy * dy < rr * rr) return false;
    }
    return true;
  }

  // The tray dodge: same rule on a horizontal strip — lanes (y) × offsets (x),
  // with a uniform 12.5px grid so a full tray (hundreds of rows) stays cheap.
  function trayDodge(particles, cx, cy, trayW, trayH) {
    var halfW = trayW / 2 - 2;
    if (!(halfW > 0)) halfW = 0;
    var maxOff = Math.floor(halfW);
    var laneStep = 4;                                  // 2px particles → 2 lanes + core
    var maxLane = Math.max(0, Math.floor((trayH / 2 - 3) / laneStep));
    var cell = 2 * R_MAX + DODGE_GAP;
    var grid = new Map();
    var capped = 0;
    function bucketOf(x, y, r) {
      var gx = Math.floor(x / cell), gy = Math.floor(y / cell);
      for (var i = -1; i <= 1; i++) {
        for (var j = -1; j <= 1; j++) {
          var b = grid.get((gx + i) + ":" + (gy + j));
          if (!b) continue;
          for (var k = 0; k < b.length; k++) {
            var q = b[k];
            var dy = Math.abs(q.y - y);
            var rr = r + q.r;
            if (dy >= rr + DODGE_GAP) continue;
            var dx = Math.abs(q.x - x);
            if (dx * dx + dy * dy < rr * rr) return false;
          }
        }
      }
      return true;
    }
    for (var i = 0; i < particles.length; i++) {
      var p = particles[i];
      var chosen = null;
      for (var lane = 0; lane <= maxLane && chosen === null; lane++) {
        var lanes = lane === 0 ? [0] : [lane, -lane];
        for (var li = 0; li < lanes.length && chosen === null; li++) {
          var y = cy + lanes[li] * laneStep;
          for (var m = 0; m <= maxOff; m++) {
            var tries = m === 0 ? [0] : [m, -m];
            for (var t = 0; t < tries.length; t++) {
              var x = cx + tries[t] * DODGE_D;
              if (bucketOf(x, y, p.r)) {
                chosen = { x: x, y: y, off: tries[t] * DODGE_D, lane: lanes[li], capped: false };
                break;
              }
            }
            if (chosen) break;
          }
        }
      }
      if (chosen === null) {
        var side = (capped % 2 === 0) ? halfW : -halfW;
        chosen = { x: cx + side, y: cy, off: side, lane: 0, capped: true };
        capped += 1;
      }
      p.x = chosen.x;
      p.trayY = chosen.y;
      p.off = chosen.off;
      p.capped = chosen.capped;
      var key = Math.floor(chosen.x / cell) + ":" + Math.floor(chosen.y / cell);
      var b2 = grid.get(key);
      if (!b2) { b2 = []; grid.set(key, b2); }
      b2.push({ x: chosen.x, y: chosen.y, r: p.r });
    }
    return { capped: capped };
  }

  // kernel density of the column's y values, sampled every DENSITY_STEP px
  function densityProfile(ys, plotTop, plotBottom, bw) {
    var out = [];
    if (!ys.length) return out;
    var h = bw || DENSITY_BW;
    var step = DENSITY_STEP;
    var norm = 1 / (ys.length * h * Math.sqrt(2 * Math.PI));
    var twoH2 = 2 * h * h;
    for (var y = plotTop; y <= plotBottom; y += step) {
      var s = 0;
      for (var i = 0; i < ys.length; i++) {
        var d = y - ys[i];
        s += Math.exp(-(d * d) / twoH2);
      }
      out.push({ y: y, d: s * norm });
    }
    return out;
  }

  // ── the Checkpoint E overlap audit (on demand: O(n²) per column) ──────────
  // Counts pairs whose distance < r₁ + r₂ − 0.5 (the checkpoint's threshold) and
  // the smallest centre distance minus radii seen anywhere, so a pass is reported
  // with its margin rather than as a bare boolean.
  function overlapAudit(layout) {
    var pairs = 0, trayPairs = 0, checked = 0, minGap = Infinity, worst = null;
    if (!layout) return { pairs: 0, trayPairs: 0, checked: 0, minGap: null, worst: null };
    layout.columns.forEach(function (col) {
      var sets = [col.particles, col.tray];
      for (var s = 0; s < sets.length; s++) {
        var arr = sets[s];
        for (var i = 0; i < arr.length; i++) {
          for (var j = i + 1; j < arr.length; j++) {
            var a = arr[i], b = arr[j];
            var ay = s === 0 ? a.y : a.trayY;
            var by = s === 0 ? b.y : b.trayY;
            if (Math.abs(ay - by) >= a.r + b.r + DODGE_GAP) continue;
            checked += 1;
            var dx = a.x - b.x, dy = ay - by;
            var d = Math.sqrt(dx * dx + dy * dy);
            var gap = d - (a.r + b.r);
            if (gap < minGap) { minGap = gap; worst = { column: col.name, a: a.s, b: b.s }; }
            if (d < a.r + b.r - 0.5) { if (s === 0) pairs += 1; else trayPairs += 1; }
          }
        }
      }
    });
    return {
      pairs: pairs, trayPairs: trayPairs, checked: checked,
      minGap: isFinite(minGap) ? minGap : null, worst: worst
    };
  }

  // ── §5.3 footers ──────────────────────────────────────────────────────────
  function breadthOf(values) {
    var v = values.filter(isNum);
    if (!v.length) return null;
    var up = 0;
    for (var i = 0; i < v.length; i++) if (v[i] > 0) up += 1;
    return (up / v.length) * 100;
  }

  function fmtPct(v, d) {
    if (!isNum(v)) return "—";
    return (v >= 0 ? "+" : "") + v.toFixed(d == null ? 2 : d) + "%";
  }

  function fmtPp(v) {
    if (!isNum(v)) return "—";
    return (v >= 0 ? "+" : "") + v.toFixed(1) + "pp";
  }

  function fmtInt(n) {
    return String(Math.round(num(n))).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }

  // The footer model for one column. prevValues = the same column's values in the
  // previous window (null for 1D → no delta row, per §5.3).
  function footerModel(col, windowSpec, prevValues, brush) {
    var values = col.particles.map(function (p) { return p.value; });
    var breadth = breadthOf(values);
    var prev = prevValues ? breadthOf(prevValues) : null;
    var nInBand = 0;
    if (brush && isNum(brush.lo) && isNum(brush.hi)) {
      for (var i = 0; i < values.length; i++) {
        if (isNum(values[i]) && values[i] >= brush.lo && values[i] <= brush.hi) nInBand += 1;
      }
    }
    return {
      n: col.particles.length,
      trayN: col.tray.length,
      breadth: breadth,
      median: col.median,
      prevBreadth: prev,
      deltaPp: (isNum(breadth) && isNum(prev)) ? breadth - prev : null,
      nInBand: nInBand,
      window: windowSpec
    };
  }

  // ── §5.4 lens colours ─────────────────────────────────────────────────────
  // P3-63 (§4.2): "day" is the DEFAULT lens — the heatmap's own diverging scale
  // (7 stops, 1D endpoints ±3%), so the columns read red/green on arrival
  // instead of the old grey dust (`none`). It stays in the picker; `none` is
  // still selectable and still renders --ink-2.
  var LENSES = ["day", "none", "rs", "setup", "new", "stage"];
  var LENS_LABEL = { day: "day return", none: "None", rs: "RS percentile", setup: "has setup", new: "NEW tonight", stage: "stage" };

  // The heatmap's own 7-stop diverging palette, used when ui/js/heatmap.js is
  // loaded (it always is in the artifact bundle); the local stop table is the
  // same palette for harness sandboxes that load this file alone.
  var DAY_STOPS = ["#f63538", "#bf4045", "#8b444e", "#414554", "#35764e", "#2f9e4f", "#30cc5a"];
  function dayColour(pct) {
    if (!isNum(pct)) return INK_MUTED;
    try {
      if (win && win.SatMapsHeatmap && typeof win.SatMapsHeatmap.colourFor === "function") {
        return win.SatMapsHeatmap.colourFor(pct, 3);
      }
    } catch (e) { /* fall through to the local stops */ }
    var t = Math.max(-1, Math.min(1, num(pct) / 3));
    var i = Math.min(6, Math.max(0, Math.round(((t + 1) / 2) * 6)));
    return DAY_STOPS[i];
  }

  function stageColour(stage) {
    if (stage === null || stage === undefined || stage === "") return INK_MUTED;
    var s = String(stage).toLowerCase();
    if (s.indexOf("forming") !== -1) return CAUTION;      // base still building
    if (s.indexOf("played") !== -1) return NEGATIVE;      // base failed / played out
    if (s.indexOf("run") !== -1 || s.indexOf("broke") !== -1) return POSITIVE;
    return INK_MUTED;
  }

  function rsColour(p) {
    if (!isNum(p)) return INK_MUTED;
    var t = Math.min(1, Math.max(0, p / 100));
    // three stops: negative → caution → positive
    function lerp(a, b, f) {
      var hx = function (h) { return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; };
      var A = hx(a), B = hx(b);
      var f2 = function (i) { var v = Math.round(A[i] + (B[i] - A[i]) * f).toString(16); return v.length === 1 ? "0" + v : v; };
      return "#" + f2(0) + f2(1) + f2(2);
    }
    if (t <= 0.5) return lerp(NEGATIVE, CAUTION, t / 0.5);
    return lerp(CAUTION, POSITIVE, (t - 0.5) / 0.5);
  }

  function lensColour(lens, row) {
    if (lens === "day") return dayColour(row ? row.c : null);
    if (lens === "rs") return rsColour(row.rs63Pctile);
    if (lens === "setup") return (row.setups && row.setups.length) ? ACCENT : INK_MUTED;
    if (lens === "new") return row.isNew ? CAUTION : INK_MUTED;
    if (lens === "stage") return stageColour(row.stage);
    return INK_2;
  }

  // ── §5.1 the layout (pure; no DOM, no motion) ─────────────────────────────
  // opts: { W, H, window: spec, level: {key, value} | null, brush, lens, shortlist }
  //   level.key  "sector" (all rows) | "ind" (rows of level.value) | "sub"
  // The y domain always comes from ALL rows shown (every column), so the scale is
  // stable while drilling — only a window change moves it.
  function computeLayout(rows, opts) {
    var o = opts || {};
    var W = Math.max(320, Math.round(num(o.W) || 1200));
    var H = Math.max(240, Math.round(num(o.H) || 600));
    var spec = resolveWindow(o.window);
    var prevSpec = o.prevWindow === undefined ? previousWindow(spec) : o.prevWindow;
    var plotTop = PLOT_TOP;
    var trayH = TRAY_H;
    var plotBottom = H - trayH - TRAY_GAP;
    var trayTop = plotBottom + TRAY_GAP;

    var list = rows || [];
    var level = o.level || null;
    var inScope = list.filter(function (r) { return inLevel(r, level); });
    // Defect 3 (Checkpoint E): the pseudo-bucket rows are dropped BEFORE anything
    // is grouped, plotted or scaled — they are counted per bucket and disclosed in
    // the corner line, so plotted + trays + excluded still equals every row in
    // scope at this level. At depth 0 this removes (unmapped) / (lookup failed);
    // at a drill level it removes the "(no industry)" / "(no sub-industry)" bucket.
    var excludedRows = [];
    var excludedBy = {};
    var visible = inScope.filter(function (r) {
      var nm = levelName(r, level);
      if (!isPseudoBucket(nm)) return true;
      excludedRows.push(r);
      excludedBy[nm] = (excludedBy[nm] || 0) + 1;
      return false;
    });

    var allValues = visible.map(function (r) { return r[spec.key]; });
    var domain = yDomain(allValues);
    var yFor = yScaleOf(domain, plotTop, plotBottom);

    var maxAdtv = 0;
    visible.forEach(function (r) { if (isNum(r.adtvCr) && r.adtvCr > maxAdtv) maxAdtv = r.adtvCr; });

    // group by the level's own field
    var groups = new Map();
    visible.forEach(function (r) {
      var name = levelName(r, level);
      if (!groups.has(name)) groups.set(name, []);
      groups.get(name).push(r);
    });
    var names = Array.from(groups.keys());
    var medOf = {};
    names.forEach(function (nm) {
      medOf[nm] = median(groups.get(nm).map(function (r) { return r[spec.key]; }));
    });
    var sortBy = o.sortBy || "median", sortAsc = o.sortAsc === true;
    names.sort(function (a, b) {
      if (sortBy === "name") return (sortAsc ? 1 : -1) * a.localeCompare(b);
      var ma = sortBy === "count" ? groups.get(a).length : medOf[a];
      var mb = sortBy === "count" ? groups.get(b).length : medOf[b];
      var na = isNum(ma), nb = isNum(mb);
      if (na && nb && ma !== mb) return sortAsc ? ma - mb : mb - ma;
      if (na !== nb) return na ? -1 : 1;              // columns with data first
      return a < b ? -1 : (a > b ? 1 : 0);            // deterministic tie-break
    });

    var nCols = names.length || 1;
    var colW = (W - AXIS_W) / nCols;
    var shortlist = o.shortlist ? (o.shortlist instanceof Set ? o.shortlist : new Set(o.shortlist)) : null;

    var columns = [];
    var cappedTotal = 0, plottedTotal = 0, trayTotal = 0, edgeUp = 0, edgeDown = 0;
    names.forEach(function (nm, ci) {
      var rs = groups.get(nm);
      var x = AXIS_W + ci * colW;
      var cx = x + colW / 2;
      var plotted = [];
      var trayRows = [];
      rs.forEach(function (r) {
        var v = r[spec.key];
        var rr = radiusOf(r.adtvCr, maxAdtv);
        if (!isNum(v)) {
          trayRows.push({ row: r, s: r.s, value: null, r: rr, clamped: 0, tray: true });
          return;
        }
        var clamped = v > domain.hi ? 1 : (v < domain.lo ? -1 : 0);
        if (clamped > 0) edgeUp += 1;
        else if (clamped < 0) edgeDown += 1;
        plotted.push({ row: r, s: r.s, value: v, y: yFor(v), r: rr, clamped: clamped, tray: false });
      });
      plotted.sort(function (a, b) {
        if (a.y !== b.y) return a.y - b.y;                 // §5.1.4 sort by y
        return a.s < b.s ? -1 : (a.s > b.s ? 1 : 0);
      });
      var res = beeswarm(plotted, cx, colW);
      cappedTotal += res.capped;
      plottedTotal += plotted.length;
      trayRows.sort(function (a, b) { return a.s < b.s ? -1 : (a.s > b.s ? 1 : 0); });
      var trayInnerH = trayH - 6;
      var trayRes = trayDodge(trayRows, cx, trayTop + trayInnerH / 2, colW - 2, trayInnerH);
      trayTotal += trayRows.length;
      var values = plotted.map(function (p) { return p.value; });
      var ys = plotted.map(function (p) { return p.y; });
      var prof = densityProfile(ys, plotTop, plotBottom);
      var maxD = 0;
      prof.forEach(function (s) { if (s.d > maxD) maxD = s.d; });
      var prevVals = null;
      if (prevSpec) prevVals = rs.map(function (r) { return r[prevSpec.key]; });
      var col = {
        name: nm, index: ci, x: x, w: colW, cx: cx, rows: rs,
        particles: plotted, tray: trayRows,
        n: plotted.length, trayN: trayRows.length, rowsN: rs.length,
        median: medOf[nm],
        breadth: breadthOf(values),
        values: values,
        prevValues: prevVals,
        capped: res.capped, trayCapped: trayRes.capped,
        density: prof, maxDensity: maxD,
        domain: domain,
        x0: x, x1: x + colW
      };
      col.footer = footerModel(col, spec, prevVals, o.brush);
      columns.push(col);
    });

    var layout = {
      W: W, H: H, axisW: AXIS_W,
      plotTop: plotTop, plotBottom: plotBottom,
      trayTop: trayTop, trayH: trayH,
      colW: colW, nColumns: nCols,
      domain: domain, window: spec, prevWindow: prevSpec,
      columns: columns,
      sums: {
        rows: inScope.length,                       // every row in scope at this level
        plotted: plottedTotal,
        tray: trayTotal,
        excluded: excludedRows.length,              // defect 3: pseudo-bucket rows
        excludedBy: excludedBy,                     // bucket name → count, for the corner line
        total: plottedTotal + trayTotal,
        columnsPlusTrays: plottedTotal + trayTotal
      },
      edges: { up: edgeUp, down: edgeDown },
      cappedTotal: cappedTotal,
      trayCappedTotal: columns.reduce(function (s, c) { return s + c.trayCapped; }, 0),
      maxAdtv: maxAdtv,
      level: level || null,
      shortlist: shortlist
    };
    return layout;
  }

  // rows of the current drill level
  function inLevel(r, level) {
    if (!level || !level.depth) return true;
    if (level.depth >= 1 && (r.sector || "(no sector)") !== level.sector) return false;
    if (level.depth >= 2 && (r.ind || "(no industry)") !== level.ind) return false;
    return true;
  }

  // Defect 3 (Checkpoint E, 2026-09-22): a bucket whose name is a parenthesised
  // placeholder — "(unmapped)", "(lookup failed)", "(no sector)", "(no industry)",
  // "(no sub-industry)" — is not a sector/industry/sub-industry, so it must never
  // become a column (§5.1.1 "one column per sector"; the heatmap excludes the same
  // rows, guide §4.2). The rule is exact: the trimmed name starts with "(" — no
  // substring matching, so a real taxonomy name can never be caught by it.
  function isPseudoBucket(name) {
    var s = (name === null || name === undefined) ? "" : String(name).trim();
    return s.charAt(0) === "(";
  }

  // "(unmapped)" → "unmapped" for the corner line's breakdown
  function pseudoLabel(name) {
    var s = (name === null || name === undefined) ? "" : String(name).trim();
    var out = s.replace(/^\(+/, "").replace(/\)+$/, "");
    return out || s;
  }

  // deterministic breakdown: count desc, then name asc — "unmapped 19 · lookup failed 6"
  function exclusionBreakdown(by) {
    var keys = Object.keys(by || {});
    keys.sort(function (a, b) {
      if (by[b] !== by[a]) return by[b] - by[a];
      return a < b ? -1 : (a > b ? 1 : 0);
    });
    return keys.map(function (k) { return fmtInt(by[k]) + " " + plainBucket(k); }).join(", ");
  }

  /* Display-only rename for the corner line's breakdown. The row keys stay as they
     are; only the words a reader sees become plain. One term, one meaning. */
  var BUCKET_WORDS = {
    "unmapped": "with no group name",
    "lookup failed": "whose group lookup failed",
    "no sector": "with no sector name",
    "no industry": "with no industry name",
    "no sub-industry": "with no sub-industry name"
  };
  function plainBucket(name) {
    var key = pseudoLabel(name);
    return BUCKET_WORDS[key] || key;
  }

  function levelName(r, level) {
    var depth = level ? level.depth : 0;
    if (depth >= 2) return r.sub || "(no sub-industry)";
    if (depth === 1) return r.ind || "(no industry)";
    return r.sector || "(no sector)";
  }

  // ── §5.4 stagger ──────────────────────────────────────────────────────────
  // 0–120ms by column index: first column 0ms, last column COL_STAGGER_MS.
  function staggerMs(colIndex, nColumns) {
    if (!(nColumns > 1)) return 0;
    var i = Math.min(Math.max(colIndex, 0), nColumns - 1);
    return (i / (nColumns - 1)) * COL_STAGGER_MS;
  }

  // ── §5.4 trail ────────────────────────────────────────────────────────────
  function trailPush(p, x, y) {
    if (!p.trail) p.trail = [];
    p.trail.push([x, y]);
    while (p.trail.length > TRAIL_LEN) p.trail.shift();
  }

  // alpha for trail segment i of n, oldest first: 40% → 0%
  function trailAlpha(i, n) {
    if (n <= 1) return TRAIL_ALPHA;
    return TRAIL_ALPHA * (i / (n - 1));
  }

  // ── DOM helpers ───────────────────────────────────────────────────────────
  // A.1 (hover micro-copy): `key` names the term in the ONE registry
  // (ui/js/copy.js, inlined before this file). Passing it stamps data-explain and
  // the registry's title at the point the element is created, so a label and its
  // explanation are never worded twice. A sandbox without the registry (the Node
  // harnesses) stamps nothing and renders exactly what it rendered before.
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
  function el(tag, cls, key, extra) {
    var e = doc.createElement(tag);
    if (cls) e.className = cls;
    if (key) stampCopy(e, key, extra);
    return e;
  }
  function setTimer(fn, ms) {
    if (typeof setTimeout === "function") return setTimeout(fn, ms);
    if (win && typeof win.setTimeout === "function") return win.setTimeout(fn, ms);
    fn();
    return null;
  }
  function killTimer(t) { if (t !== null && t !== undefined && typeof clearTimeout === "function") clearTimeout(t); }

  function defaultHeight() {
    var vh = (win && win.innerHeight) || 900;
    return Math.max(420, Math.round(Math.min(760, vh - 300)));
  }

  // The container's CONTENT width: #bubblewrap carries 14px side padding, so
  // clientWidth (content + padding) would push the canvas past its own box.
  function contentWidth(container) {
    var w = num(container.clientWidth) || 1200;
    if (win && win.getComputedStyle) {
      try {
        var cs = win.getComputedStyle(container);
        w = w - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
      } catch (e) {}
    }
    return Math.max(320, Math.round(w));
  }

  // The flow is a whole-screen view: it may only answer keys while it is the
  // visible one (otherwise Esc in the cards view would drill a hidden chart).
  function isVisible(inst) {
    var c = inst.container;
    if (!c) return true;
    if (typeof c.offsetWidth === "number") return c.offsetWidth > 0;
    if (c.style && c.style.display === "none") return false;
    return true;
  }

  // ── the instance ──────────────────────────────────────────────────────────
  function create(container, rows, o) {
    var W = Math.round(num(o.W) || contentWidth(container));
    var H = Math.round(num(o.H) || defaultHeight());
    var dpr = (win && win.devicePixelRatio) || 1;

    container.innerHTML = "";
    var rootEl = el("div", "bf-root");
    var barEl = el("div", "bf-bar", "bf-bar");
    var crumbEl = el("div", "bf-crumb", "bf-crumb");
    var bandEl = el("div", "bf-band", "bf-band");
    var totalEl = el("div", "bf-total", "bf-total");
    var lensWrap = el("label", "bf-lens", "bf-lens");
    var lensLbl = el("span", "bf-lens-label", "bf-lens");
    lensLbl.textContent = "Color dots by";
    var lensSel = el("select", "bf-lens-sel", "bf-lens");
    lensSel.setAttribute("aria-label", "Color dots by");
    LENSES.forEach(function (k) {
      var opt = el("option");
      opt.value = k;
      opt.textContent = LENS_LABEL[k];
      lensSel.appendChild(opt);
    });
    lensWrap.appendChild(lensLbl);
    lensWrap.appendChild(lensSel);
    var btnPlay = el("button", "bf-btn bf-play", "bf-play");
    btnPlay.type = "button";
    btnPlay.textContent = "Play";
    btnPlay.setAttribute("aria-pressed", "false");
    var btnShort = el("button", "bf-btn bf-short", "bf-short");
    btnShort.type = "button";
    btnShort.textContent = "shortlist";
    btnShort.setAttribute("aria-pressed", "false");
    barEl.appendChild(crumbEl);
    barEl.appendChild(bandEl);
    barEl.appendChild(totalEl);
    barEl.appendChild(lensWrap);
    barEl.appendChild(btnPlay);
    barEl.appendChild(btnShort);
    function choice(label, values) {
      var wrap = el("label"), select = el("select");
      select.setAttribute("aria-label", label);
      var caption=el("span"); caption.textContent=label+" "; wrap.appendChild(caption);
      values.forEach(function (pair) { var option=el("option"); option.value=pair[0]; option.textContent=pair[1]; select.appendChild(option); });
      wrap.appendChild(select); barEl.appendChild(wrap); return select;
    }
    var windowSel = choice("Return window", WINDOW_ORDER.map(function(w){return [String(w),WINDOW_LABEL[w]];}));
    var sortSel = choice("Order groups by", [["median","Median return"],["name","Name"],["count","Stock count"]]);
    var directionSel = choice("Group direction", [["desc","Descending"],["asc","Ascending"]]);
    var back = el("button"); back.type="button"; back.textContent="Back one group"; barEl.appendChild(back);
    var reset = el("button"); reset.type="button"; reset.textContent="Reset selection"; barEl.appendChild(reset);

    var canvas = doc.createElement("canvas");
    canvas.className = "bf-canvas";
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Breadth flow: one column per sector, ordered by median return for the window, each particle is a stock placed by its return");
    stampCopy(canvas, "bf-canvas");   // A.1: the canvas-internal labels ride its title
    var footEl = el("div", "bf-foot");
    var cardEl = el("div", "bf-card", "bf-card");
    cardEl.hidden = true;
    cardEl.setAttribute("role", "tooltip");
    rootEl.appendChild(barEl);
    rootEl.appendChild(canvas);
    // §7.2 cursor spotlight: a 160px light following the cursor, the rest of the
    // flow canvas at 92% brightness — one gradient fill per frame on an overlay
    // canvas, so the 2,600 particles are never repainted for the light.
    var light = null;
    try {
      var ML = motionLib();
      if (ML && typeof ML.attachSpotlight === "function") light = ML.attachSpotlight(canvas);
    } catch (e) { light = null; }
    rootEl.appendChild(footEl);
    rootEl.appendChild(cardEl);
    var analysis = el("details", "bf-analysis");
    var analysisTitle = el("summary"); analysisTitle.textContent="Groups and stocks · select, compare, inspect";
    var analysisBody = el("div"); analysis.appendChild(analysisTitle); analysis.appendChild(analysisBody); rootEl.appendChild(analysis);
    container.appendChild(rootEl);

    var inst = {
      alive: true, container: container, rootEl: rootEl, barEl: barEl, crumbEl: crumbEl,
      bandEl: bandEl, totalEl: totalEl, canvas: canvas,
      footEl: footEl, cardEl: cardEl,
      light: light,                     // §7.2 cursor spotlight overlay (null under reduced motion)
      btnPlay: btnPlay, btnShort: btnShort, lensSel: lensSel,
      windowSel: windowSel, sortSel: sortSel, directionSel: directionSel, back: back,
      analysisBody: analysisBody, memberShown: 50, selectedGroup: null,
      sortBy: o.sortBy || "median", sortAsc: o.sortAsc === true,
      ctx: canvas.getContext ? canvas.getContext("2d") : null,
      W: W, H: H, dpr: dpr, rows: rows || [],
      windowSpec: resolveWindow(o.window),
      lens: o.lens || "day",     // P3-63 §4.2: the DAY-RETURN lens is the resting state
      shortlistOn: false, shortlistNames: [], shortlistSet: null,
      depth: 0, path: [],
      brush: null, brushDrag: null,
      layout: null, particles: [], byRow: new Map(),
      hover: null, hoverNeighbours: [], hoverColumn: -1, mouse: { x: 0, y: 0 },
      play: { on: false, idx: 0, timer: null, settleT: null, gen: 0 },
      lensWave: null,
      paintQueued: false, timers: [], gen: 0, stats: null,
      onOpen: typeof o.onOpen === "function" ? o.onOpen : null,
      shortlistProvider: typeof o.shortlist === "function" ? o.shortlist : null,
      crossHighlight: null, crossHighlightOff: null,
      hideTrailOnStop: true
    };

    // The shared bus dims Flow's canvas particles when another surface selects a
    // symbol. Registration returns a disposer so route rebuilds cannot retain an
    // obsolete canvas instance.
    if (win && typeof win.xhRegister === "function") {
      inst.crossHighlightOff = win.xhRegister(function (sym) {
        if (!inst.alive || inst.crossHighlight === sym) return;
        inst.crossHighlight = sym || null;
        schedulePaint(inst);
      });
    }

    windowSel.addEventListener("change", function(){setWindow(inst,Number(windowSel.value));});
    sortSel.addEventListener("change", function(){inst.sortBy=sortSel.value; refreshAfterState(inst);});
    directionSel.addEventListener("change", function(){inst.sortAsc=directionSel.value==="asc"; refreshAfterState(inst);});
    back.addEventListener("click", function(){drillUp(inst);});
    reset.addEventListener("click", function(){inst.depth=0;inst.path=[];inst.brush=null;inst.selectedGroup=null;refreshAfterState(inst);});
    sizeCanvas(inst);
    buildParticles(inst);
    inst.layout = relayout(inst, { animate: false });
    // ── P3-63 §4.4 · the ARRIVAL ─────────────────────────────────────────────
    // On the FIRST render only, the particles start on a flat zero line and
    // spring into position (~600ms, the `smooth` preset); reduced motion keeps
    // the single static frame (relayout above). `inst.arrived` makes it ONCE.
    if (!inst.arrived) {
      inst.arrived = true;
      var MA = motionLib();
      var reducedA = !!(MA && MA.prefersReducedMotion && MA.prefersReducedMotion());
      if (!reducedA && MA && typeof MA.springValue === "function" && inst.layout && inst.layout.columns && inst.layout.columns.length) {
        var L0 = inst.layout;
        var zeroY = (L0.domain.lo < 0 && L0.domain.hi > 0) ? yScaleOf(L0.domain, L0.plotTop, L0.plotBottom)(0) : L0.plotBottom;
        inst.particles.forEach(function (p) {
          p.sx = MA.springValue(0, "smooth");
          p.sy = MA.springValue(zeroY, "smooth");
        });
        relayout(inst, { animate: true });   // the springs travel to their targets
      }
    }
    paint(inst);
    wireEvents(inst);
    return inst;
  }

  function sizeCanvas(inst) {
    var c = inst.canvas;
    c.width = Math.round(inst.W * inst.dpr);
    c.height = Math.round(inst.H * inst.dpr);
    if (c.style) {
      c.style.width = inst.W + "px";
      c.style.height = inst.H + "px";
      c.style.display = "block";
    }
  }

  function buildParticles(inst) {
    inst.particles = [];
    inst.byRow = new Map();
    inst.rows.forEach(function (r) {
      var p = { row: r, s: r.s, sx: null, sy: null, px: null, py: null, trail: [], hidden: false, value: null, r: R_MIN };
      inst.particles.push(p);
      inst.byRow.set(r, p);
    });
  }

  // ── layout → instance (targets first, then springs, §5.4) ─────────────────
  function relayout(inst, o) {
    var opts = o || {};
    inst.timers.forEach(killTimer);            // a new layout cancels the old stagger
    inst.timers = [];
    var level = inst.depth === 0 ? null
      : { depth: inst.depth, sector: inst.path[0] ? inst.path[0].value : null, ind: inst.path[1] ? inst.path[1].value : null };
    var layout = computeLayout(inst.rows, {
      W: inst.W, H: inst.H, window: inst.windowSpec, level: level,
      brush: inst.brush, lens: inst.lens, shortlist: inst.shortlistSet,
      sortBy: inst.sortBy, sortAsc: inst.sortAsc
    });
    inst.layout = layout;
    var M = motionLib();
    var nCols = layout.nColumns;
    // reduced motion (guide §0.4 rule 3): no stagger, no travel — every spring
    // snaps to its target and the new state is on screen in one frame.
    var reduced = !!(M && M.prefersReducedMotion && M.prefersReducedMotion());
    var animate = opts.animate !== false && !reduced;
    // S-14: a WINDOW CHANGE re-sorts the beeswarm with d3-force (spec §6.2 "force-
    // directed beeswarm re-sorting on window change"). Only the travel is force-
    // driven — the resting layout is still the deterministic §5.1 dodge, and the
    // handoff snaps every particle onto its exact layout target. Reduced motion
    // and a missing library keep the plain spring path below.
    if (inst.force) cancelForce(inst);            // a second window change mid-flight
    var forced = (opts.force === true && animate) ? startForceResort(inst, layout) : null;
    inst.force = forced;
    // Only rows that are NOT part of this level are hidden. A staggered column's
    // particles stay visible (at their old positions) until their 0–120ms delay
    // fires — hiding them would flicker the chart for the length of the stagger.
    var present = new Set();
    layout.columns.forEach(function (col) {
      col.particles.forEach(function (pt) { present.add(pt.row); });
      col.tray.forEach(function (pt) { present.add(pt.row); });
    });
    inst.particles.forEach(function (p) { p.hidden = !present.has(p.row); });

    layout.columns.forEach(function (col) {
      var delay = animate ? staggerMs(col.index, nCols) : 0;
      var move = function () {
        if (!inst.alive) return;
        col.particles.forEach(function (pt) {
          var p = inst.byRow.get(pt.row);
          if (!p) return;
          p.value = pt.value;
          p.r = pt.r;
          p.clamped = pt.clamped;
          p.tray = false;
          p.colIndex = col.index;
          if (!forced) {
            setSpring(inst, p, "sx", pt.x);
            setSpring(inst, p, "sy", pt.y);
          }
        });
        col.tray.forEach(function (pt) {
          var p = inst.byRow.get(pt.row);
          if (!p) return;
          p.value = null;
          p.r = pt.r;
          p.clamped = 0;
          p.tray = true;
          p.colIndex = col.index;
          if (!forced) {
            setSpring(inst, p, "sx", pt.x);
            setSpring(inst, p, "sy", pt.trayY);
          }
        });
      };
      if (delay > 0) inst.timers.push(setTimer(move, delay));
      else move();
    });
    // particles outside the current drill level keep their springs untouched and
    // are skipped by the paint pass
    buildFooters(inst);
    updateChrome(inst);
    schedulePaint(inst);
    if (M && !M.activeCount()) paint(inst);   // reduced motion: one frame, same state
    return layout;
  }

  // ── S-14 · the force re-sort (spec §6.2 effects layer) ────────────────────
  // startForceResort(inst, layout): build the simulation for the NEW layout and
  // freeze every spring at its current position — from here the simulation owns
  // the travel and motion.js's loop must not fight it. Each node carries its
  // column's §5.4 stagger as a tick DELAY, a forceX/forceY pair pulling it to its
  // dodge slot and a collide radius — the reference E01 recipe. Returns the state,
  // or null when d3-force is not in the bundle (the plain spring path then runs).
  function startForceResort(inst, layout) {
    var d3g = forceLib();
    var M = motionLib();
    if (!d3g || !M) return null;
    var nodes = [];
    layout.columns.forEach(function (col) {
      var delay = Math.round(staggerMs(col.index, layout.nColumns) / FRAME_MS);
      var add = function (pt, ty) {
        var p = inst.byRow.get(pt.row);
        if (!p) return;
        // springs only — a live hover push is a decoration ON TOP of the flight,
        // never baked into the frozen spring (nowPos re-adds it every frame)
        var at = { x: p.sx ? p.sx.x : 0, y: p.sy ? p.sy.x : 0 };
        if (!p.sx) p.sx = M.springValue(at.x, "smooth");
        if (!p.sy) p.sy = M.springValue(at.y, "smooth");
        freezeSpring(p, "sx", at.x);
        freezeSpring(p, "sy", at.y);
        nodes.push({ p: p, x: at.x, y: at.y, tx: pt.x, ty: ty, r: pt.r, t: 0, t0: delay, s: 0 });
      };
      col.particles.forEach(function (pt) { add(pt, pt.y); });
      col.tray.forEach(function (pt) { add(pt, pt.trayY); });
    });
    if (!nodes.length) return null;
    var sim = d3g.forceSimulation(nodes)
      .force("x", d3g.forceX(function (d) { return d.tx; }).strength(function (d) { return d.s; }))
      .force("y", d3g.forceY(function (d) { return d.ty; }).strength(function (d) { return d.s; }))
      .force("collide", d3g.forceCollide(function (d) { return d.r + FORCE_COLLIDE_PAD; }).iterations(2))
      .stop();   // this file's paint loop drives it — never d3-timer's own loop
    var st = { sim: sim, nodes: nodes, ticks: 0, frames: 0, ms: 0, active: true, offscreen: 0 };
    nodes.forEach(function (n) { n.p.fx = n.x; n.p.fy = n.y; });
    return st;
  }

  function freezeSpring(p, key, x) {
    var s = p[key];
    if (!s) return;
    s.x = x; s.target = x; s.v = 0; s.moving = false;
  }

  // Cancel mid-flight (a second state change before the first settled): keep every
  // particle where it is, hand the frozen springs back, let the caller lay out the
  // new state from the current positions.
  function cancelForce(inst) {
    var st = inst.force;
    if (!st) return null;
    st.active = false;
    st.nodes.forEach(function (n) {
      n.p.fx = null; n.p.fy = null;
      // freeze where the simulation actually is — the springs still hold the
      // pre-flight position, and freezing there would teleport the particle back
      freezeSpring(n.p, "sx", n.x);
      freezeSpring(n.p, "sy", n.y);
    });
    inst.force = null;
    return st;
  }

  // One paint = one frame: step up to FORCE_TICKS_PER_FRAME ticks until every node
  // has had its full budget AFTER its column's stagger delay. Offscreen / hidden:
  // the remaining ticks run in ONE pass — the travel is never seen, no frame is
  // burned, and the handoff still snaps to the layout target (identical end state).
  function stepForce(inst) {
    var st = inst.force;
    if (!st || !st.active) return;
    var hidden = !!(doc && doc.hidden) || !isVisible(inst);
    if (hidden) st.offscreen += 1;
    var budget = hidden ? FORCE_TICKS + 16 : FORCE_TICKS_PER_FRAME;
    var t0 = nowMs();
    for (var i = 0; i < budget; i++) {
      st.sim.tick();
      st.ticks += 1;
      var all = true;
      for (var n = 0; n < st.nodes.length; n++) {
        var node = st.nodes[n];
        if (node.t < node.t0 + FORCE_TICKS) {
          node.t += 1;
          if (node.s === 0 && node.t > node.t0) node.s = 1;   // released: full pull
          if (node.t < node.t0 + FORCE_TICKS) all = false;
        }
      }
      if (all) break;
    }
    if (!hidden) { st.frames += 1; st.ms += (nowMs() - t0); }
    st.nodes.forEach(function (nd) { nd.p.fx = nd.x; nd.p.fy = nd.y; });
    var done = st.nodes.every(function (nd) { return nd.t >= nd.t0 + FORCE_TICKS; });
    if (done || hidden) finishForce(inst, st);
    else schedulePaint(inst);
  }

  // Hand off: every particle snaps to its EXACT layout target (the deterministic
  // §5.1 dodge — footers, hover hit-testing and the overlap audit keep reading the
  // geometry they always did); the residual the simulation left is recorded for the
  // probe so the receipt reports a measured number, not a claim.
  function finishForce(inst, st) {
    if (!st || !st.active) return;
    st.active = false;
    var maxd = 0;
    st.nodes.forEach(function (n) {
      var d = Math.max(Math.abs(n.x - n.tx), Math.abs(n.y - n.ty));
      if (d > maxd) maxd = d;
      n.p.fx = null; n.p.fy = null;
      freezeSpring(n.p, "sx", n.tx);
      freezeSpring(n.p, "sy", n.ty);
    });
    inst.forceStats = {
      nodes: st.nodes.length, ticks: st.ticks, frames: st.frames,
      ms: Math.round(st.ms * 100) / 100, offscreen: st.offscreen,
      maxResidual: Math.round(maxd * 100) / 100
    };
    inst.force = null;
    schedulePaint(inst);
  }

  // setSpring(inst, p, key, target) — springs are created lazily; x and y both
  // ride the `smooth` preset (§5.4). The column stagger is applied by the caller:
  // a staggered column's `move()` only runs when its 0–120ms delay has elapsed, so
  // a staggered particle simply does not move until its turn.
  function setSpring(inst, p, key, target) {
    var M = motionLib();
    if (!M) { p[key] = { x: target, settled: true, set: function () {} }; return; }
    if (!p[key]) p[key] = M.springValue(target, "smooth");
    var s = p[key];
    s._onStep = function () { schedulePaint(inst); };
    s.set(target);
    if (s.settled) schedulePaint(inst);
  }

  // push springs (hover): snappy, separate from the layout springs
  function setPush(inst, p, dx, dy) {
    var M = motionLib();
    if (!M) return;
    if (!dx && !dy && !p.px && !p.py) return;
    if (!p.px) p.px = M.springValue(0, "snappy");
    if (!p.py) p.py = M.springValue(0, "snappy");
    p.px._onStep = function () { schedulePaint(inst); };
    p.py._onStep = function () { schedulePaint(inst); };
    p.px.set(dx);
    p.py.set(dy);
  }

  function releasePush(inst) {
    inst.particles.forEach(function (p) {
      if (p.px || p.py) setPush(inst, p, 0, 0);
    });
  }

  function nowPos(p) {
    // S-14: while a force re-sort owns the travel, the simulation position
    // (fx/fy) IS the particle's position; the frozen layout springs are only
    // the fallback (undefined/null = no force in flight for this particle).
    var x = (p.fx !== undefined && p.fx !== null) ? p.fx : (p.sx ? p.sx.x : 0);
    var y = (p.fy !== undefined && p.fy !== null) ? p.fy : (p.sy ? p.sy.x : 0);
    if (p.px) x += p.px.x;
    if (p.py) y += p.py.x;
    return { x: x, y: y };
  }

  // ── §5.3 DOM footers + the corner total ───────────────────────────────────
  function buildFooters(inst) {
    var layout = inst.layout;
    if (!layout) return;
    var foot = inst.footEl;
    foot.innerHTML = "";
    var brush = inst.brush;
    layout.columns.forEach(function (col) {
      var d = el("div", "bf-foot-col");
      d.style.left = Math.round(col.x) + "px";
      d.style.width = Math.max(24, Math.round(col.w) - 2) + "px";
      d.setAttribute("data-col", col.name);
      var f = col.footer;
      var l1 = el("div", "bf-f1", "bf-f1");
      var up = isNum(f.breadth) ? f.breadth : null;
      var arrow = up === null ? "" : (up >= 50 ? "▲ " : "▼ ");
      l1.textContent = up === null ? "no data" : arrow + up.toFixed(0) + "%";
      l1.className = "bf-f1 " + (up === null ? "" : (up >= 50 ? "up" : "down"));
      var l2 = el("div", "bf-f2 num", "bf-f2");
      l2.textContent = isNum(f.median) ? fmtPct(f.median) : "—";
      var l3 = el("div", "bf-f3", "bf-f3");
      if (isNum(f.deltaPp)) {
        l3.textContent = (f.deltaPp >= 0 ? "↑ " : "↓ ") + fmtPp(f.deltaPp);
        l3.className = "bf-f3 " + (f.deltaPp >= 0 ? "up" : "down");
      } else {
        l3.textContent = "—";
      }
      d.appendChild(l1);
      d.appendChild(l2);
      d.appendChild(l3);
      if (brush) {
        var l4 = el("div", "bf-f4", "bf-f4");
        l4.textContent = "n in band " + f.nInBand;
        d.appendChild(l4);
      }
      foot.appendChild(d);
    });
  }

  function updateChrome(inst) {
    var layout = inst.layout;
    if (!layout) return;
    if (inst.canvas && typeof inst.canvas.setAttribute === "function") {
      var sectorNames = layout.columns.map(function (col) { return String(col.name || ""); });
      inst.canvas.setAttribute("aria-label", "Flow of " + sectorNames.length + " sectors for "
        + layout.window.label + ", ordered by median return: " + sectorNames.join(", ")
        + ". Header text is shortened visually to fit narrow columns; every dot is a stock.");
    }
    inst.crumbEl.textContent = "";
    var parts = ["All"];
    inst.path.forEach(function (step) { parts.push(step.value); });
    inst.crumbEl.textContent = parts.join(" › ");
    var sums = layout.sums;
    /* V1-C (2026-10-07, amateur-comprehension pass): the corner line was a
       middle-dot chain in a private vocabulary ("rows > plotted > trays > left
       out"). frontend-design's tell list rules middle-dot meta chains out, and an
       amateur reading it has no way to know what a ">tray>" is. Same numbers, same
       order, same additivity (drawn + trays + left out == rows), now as sentences.
       The data-sums / data-rows attributes and every count are unchanged. */
    var line = fmtInt(sums.rows) + " rows shown. "
      + fmtInt(sums.plotted) + " drawn as dots. "
      + fmtInt(sums.tray) + " in the trays.";
    // Defect 3 (Checkpoint E): the pseudo-bucket rows never become columns; they
    // are disclosed here with their breakdown so the three parts always add back
    // up to the rows in scope at this level (drawn + trays + left out == rows).
    if (sums.excluded > 0) {
      line += " " + fmtInt(sums.excluded) + " left out: " + exclusionBreakdown(sums.excludedBy) + ".";
    }
    inst.totalEl.textContent = line;
    inst.totalEl.setAttribute("data-sums", String(sums.plotted + sums.tray + sums.excluded));
    inst.totalEl.setAttribute("data-rows", String(sums.rows));
    if (inst.bandEl) {
      if (inst.brush) {
        inst.bandEl.textContent = "Showing " + fmtPct(inst.brush.lo) + " to " + fmtPct(inst.brush.hi) + ". Press Esc to clear the range.";
      } else {
        inst.bandEl.textContent = "Drag the left axis to filter by return range";
      }
    }
    if (inst.lensSel && inst.lensSel.value !== inst.lens) inst.lensSel.value = inst.lens;
    if (inst.btnShort) inst.btnShort.setAttribute("aria-pressed", inst.shortlistOn ? "true" : "false");
    if (inst.btnPlay) inst.btnPlay.setAttribute("aria-pressed", inst.play.on ? "true" : "false");
    if (inst.windowSel) inst.windowSel.value=String(inst.windowSpec.id);
    if (inst.sortSel) inst.sortSel.value=inst.sortBy;
    if (inst.directionSel) inst.directionSel.value=inst.sortAsc ? "asc" : "desc";
    if (inst.back) inst.back.disabled=inst.depth===0;
    buildAnalysis(inst);
  }

  function buildAnalysis(inst) {
    if (!inst.analysisBody) return;
    var host=inst.analysisBody; host.innerHTML="";
    var line=el("p"); line.textContent=inst.windowSpec.label+" return · "+(inst.sortAsc?"ascending":"descending")+" "+inst.sortBy+" · selection does not change source values"; host.appendChild(line);
    var groups=el("div");
    inst.layout.columns.forEach(function(col){
      var button=el("button");button.type="button";button.textContent=col.name+" · "+fmtPct(col.footer.median)+" · "+col.rows.length+" stocks";
      button.setAttribute("aria-pressed",inst.selectedGroup===col.name?"true":"false");
      button.addEventListener("click",function(){inst.selectedGroup=col.name;inst.memberShown=50;buildAnalysis(inst);});groups.appendChild(button);
      if(inst.depth<2){var drill=el("button");drill.type="button";drill.textContent="Inside "+col.name;drill.addEventListener("click",function(){inst.selectedGroup=null;drillDown(inst,col);});groups.appendChild(drill);}
    });host.appendChild(groups);
    var members=[];
    inst.layout.columns.forEach(function(col){if(!inst.selectedGroup||col.name===inst.selectedGroup)members=members.concat(col.rows);});
    if(inst.brush)members=members.filter(function(r){var v=r[inst.windowSpec.key];return isNum(v)&&v>=inst.brush.lo&&v<=inst.brush.hi;});
    if(inst.shortlistSet)members=members.filter(function(r){return inst.shortlistSet.has(r.s);});
    var count=el("p");count.textContent=members.length+" stocks in selected population · "+Math.min(members.length,inst.memberShown)+" displayed";host.appendChild(count);
    var table=el("table"),head=el("thead"),hr=el("tr");["Stock","Return (%)","20-day traded value (₹ Cr)"].forEach(function(t){var th=el("th");th.textContent=t;hr.appendChild(th);});head.appendChild(hr);table.appendChild(head);
    var body=el("tbody");members.slice(0,inst.memberShown).forEach(function(r){var tr=el("tr"),td=el("td"),button=el("button");button.type="button";button.textContent=r.s;button.addEventListener("click",function(){if(inst.onOpen)inst.onOpen(r.s,null);});td.appendChild(button);tr.appendChild(td);[fmtPct(r[inst.windowSpec.key]),isNum(r.adtvCr)?r.adtvCr.toFixed(2):"Unavailable"].forEach(function(t){var cell=el("td");cell.textContent=t;tr.appendChild(cell);});body.appendChild(tr);});table.appendChild(body);host.appendChild(table);
    if(members.length>inst.memberShown){var more=el("button");more.type="button";more.textContent="Show next 50 stocks";more.addEventListener("click",function(){inst.memberShown+=50;buildAnalysis(inst);});host.appendChild(more);}
  }

  // ── painting ──────────────────────────────────────────────────────────────
  function schedulePaint(inst) {
    if (inst.paintQueued || !inst.alive) return;
    inst.paintQueued = true;
    var run = function () { inst.paintQueued = false; if (inst.alive) paint(inst); };
    if (win && typeof win.requestAnimationFrame === "function") win.requestAnimationFrame(run);
    else setTimer(run, 16);
  }

  function paint(inst) {
    var ctx = inst.ctx;
    if (!ctx) return;
    var layout = inst.layout;
    var M = motionLib();
    ctx.setTransform(inst.dpr, 0, 0, inst.dpr, 0, 0);
    ctx.clearRect(0, 0, inst.W, inst.H);
    ctx.fillStyle = nightOn() ? "#121212" : (signalOn() ? "#F4F1EA" : BG);
    ctx.fillRect(0, 0, inst.W, inst.H);
    if (!layout) return;

    drawAxis(inst, ctx, layout);
    drawDensity(inst, ctx, layout);         // §5.2 order 1: violin, 8% opacity
    drawZeroLine(inst, ctx, layout);        // §5.2 order 2: zero line, --ink-muted 1px
    drawBand(inst, ctx, layout);
    if (inst.play.on) { pushTrails(inst, layout); drawTrails(inst, ctx); }
    drawParticles(inst, ctx, layout);       // §5.2 order 3
    drawTrays(inst, ctx, layout);
    drawColumnLabels(inst, ctx, layout);
    drawHover(inst, ctx, layout);           // §5.2 order 4

    // S-14: one paint = one frame. While a force re-sort is in flight, advance
    // the simulation AFTER the frame is drawn; stepForce schedules the next paint
    // until every node has had its budget (hidden/offscreen: one pass, then the
    // handoff to the exact layout target — identical end state, no frames burned).
    if (inst.force) stepForce(inst);
  }

  // §5.4 trail: with Play on, every visible particle keeps its last 12 positions.
  function pushTrails(inst, layout) {
    for (var i = 0; i < layout.columns.length; i++) {
      var col = layout.columns[i];
      var arrs = [col.particles, col.tray];
      for (var g = 0; g < arrs.length; g++) {
        for (var j = 0; j < arrs[g].length; j++) {
          var p = inst.byRow.get(arrs[g][j].row);
          if (!p || p.hidden) continue;
          var pos = nowPos(p);
          trailPush(p, pos.x, pos.y);
        }
      }
    }
  }

  function drawAxis(inst, ctx, layout) {
    var dom = layout.domain;
    ctx.save();
    ctx.strokeStyle = "rgba(107,119,133,0.35)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(layout.axisW - 0.5, layout.plotTop - 6);
    ctx.lineTo(layout.axisW - 0.5, layout.plotBottom);
    ctx.stroke();
    // 5 ticks from lo to hi, plus the zero line's own label when it is inside
    var ticks = [];
    for (var i = 0; i <= 4; i++) ticks.push(dom.lo + (dom.hi - dom.lo) * (i / 4));
    if (dom.lo < 0 && dom.hi > 0) ticks.push(0);
    ctx.font = (signalOn() ? "12px " : "10px ") + FONT_NUM;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    var yFor = yScaleOf(dom, layout.plotTop, layout.plotBottom);
    ticks.forEach(function (v) {
      var y = yFor(v);
      var zero = Math.abs(v) < 1e-9;
      ctx.strokeStyle = zero ? "rgba(107,119,133,0.5)" : "rgba(107,119,133,0.12)";
      ctx.beginPath();
      ctx.moveTo(layout.axisW, y + 0.5);
      ctx.lineTo(layout.W - 6, y + 0.5);
      ctx.stroke();
      ctx.fillStyle = nightOn() ? "#F4F1EA" : (signalOn() ? "#141414" : (zero ? INK_MUTED : "rgba(107,119,133,0.85)"));
      ctx.fillText((v >= 0 ? "+" : "") + v.toFixed(0) + "%", layout.axisW - 6, y);
    });
    ctx.restore();
  }

  function drawDensity(inst, ctx, layout) {
    ctx.save();
    ctx.fillStyle = (nightOn() ? "rgba(244,241,234," : (signalOn() ? "rgba(20,20,20," : "rgba(180,192,204,")) + DENSITY_ALPHA + ")";
    layout.columns.forEach(function (col) {
      if (!col.maxDensity || col.particles.length < 2) return;
      var half = Math.max(0, col.w / 2 - 2);
      ctx.beginPath();
      var first = true;
      col.density.forEach(function (s) {
        var x = col.cx + (s.d / col.maxDensity) * half;
        if (first) { ctx.moveTo(x, s.y); first = false; } else ctx.lineTo(x, s.y);
      });
      for (var i = col.density.length - 1; i >= 0; i--) {
        var s2 = col.density[i];
        ctx.lineTo(col.cx - (s2.d / col.maxDensity) * half, s2.y);
      }
      ctx.closePath();
      ctx.fill();
    });
    // P3-63 §4.3: a 1px median tick per column — the column's own median return,
    // so the glow's centre line is readable without hovering the footer.
    var yFor = yScaleOf(layout.domain, layout.plotTop, layout.plotBottom);
    ctx.strokeStyle = nightOn() ? "rgba(244,241,234,0.65)" : (signalOn() ? "rgba(20,20,20,0.55)" : "rgba(230,237,243,0.55)");
    ctx.lineWidth = 1;
    layout.columns.forEach(function (col) {
      if (!isNum(col.median) || col.particles.length < 2) return;
      var y = Math.round(yFor(col.median)) + 0.5;
      ctx.beginPath();
      ctx.moveTo(col.cx - 7, y);
      ctx.lineTo(col.cx + 7, y);
      ctx.stroke();
    });
    ctx.restore();
  }

  function drawZeroLine(inst, ctx, layout) {
    var dom = layout.domain;
    if (!(dom.lo < 0 && dom.hi > 0)) return;
    var yFor = yScaleOf(dom, layout.plotTop, layout.plotBottom);
    var y = Math.round(yFor(0)) + 0.5;
    ctx.save();
    ctx.strokeStyle = nightOn() ? "#F4F1EA" : (signalOn() ? "#141414" : INK_MUTED);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(layout.axisW, y);
    ctx.lineTo(layout.W - 6, y);
    ctx.stroke();
    ctx.restore();
  }

  function drawBand(inst, ctx, layout) {
    var brush = inst.brush || (inst.brushDrag ? inst.brushDrag.band : null);
    if (!brush) return;
    var yFor = yScaleOf(layout.domain, layout.plotTop, layout.plotBottom);
    var y1 = yFor(brush.hi), y2 = yFor(brush.lo);
    var top = Math.max(layout.plotTop, Math.min(y1, y2));
    var bot = Math.min(layout.plotBottom, Math.max(y1, y2));
    if (!(bot > top)) return;
    ctx.save();
    ctx.fillStyle = "rgba(76,194,255,0.08)";
    ctx.fillRect(layout.axisW, top, layout.W - 6 - layout.axisW, bot - top);
    ctx.strokeStyle = "rgba(76,194,255,0.55)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(layout.axisW - 4, top + 0.5); ctx.lineTo(layout.axisW, top + 0.5);
    ctx.moveTo(layout.axisW - 4, bot - 0.5); ctx.lineTo(layout.axisW, bot - 0.5);
    ctx.stroke();
    ctx.restore();
  }

  function particleColour(inst, p, colIndex) {
    if (inst.lens === "none") return INK_2;
    // §5.4 colour wave: a column flips to the new lens 60ms after the previous one
    var wave = inst.lensWave;
    if (wave && isNum(colIndex)) {
      var el2 = wave.perCol * colIndex;
      if (el2 > 0 && wave.elapsed < el2) return wave.prev === "none" ? INK_2 : lensColour(wave.prev, p.row);
    }
    return lensColour(inst.lens, p.row);
  }

  function drawParticles(inst, ctx, layout) {
    var brush = inst.brush;
    var shortlist = inst.shortlistOn ? inst.shortlistSet : null;
    // Batch fills by (colour, alpha): one path + one fill for all particles that
    // share them (guide "Risks": reduce draw cost first — batch fills by colour).
    // Past 64 distinct batches the pass falls back to per-particle fills, so an
    // interpolated lens can never turn the batching into its own cost.
    var batches = new Map();
    var extras = [];
    for (var i = 0; i < layout.columns.length; i++) {
      var col = layout.columns[i];
      for (var j = 0; j < col.particles.length; j++) {
        var pt = col.particles[j];
        var p = inst.byRow.get(pt.row);
        if (!p || p.hidden) continue;
        var pos = nowPos(p);
        var dim = false;
        if (brush && isNum(p.value) && (p.value < brush.lo || p.value > brush.hi)) dim = true;
        if (shortlist && !shortlist.has(p.s)) dim = true;
        var alpha = dim ? OUT_ALPHA : PARTICLE_ALPHA;
        if (inst.crossHighlight && inst.crossHighlight !== p.s) alpha *= XH_CONTEXT_ALPHA;
        var colour = particleColour(inst, p, col.index);
        var key = colour + "|" + alpha;
        var arr = batches.get(key);
        if (!arr) { arr = []; batches.set(key, arr); }
        arr.push(pos.x, pos.y, p.r);
        if (p.clamped || (shortlist && shortlist.has(p.s))) {
          extras.push({ p: p, pos: pos, alpha: alpha, colour: colour });
        }
      }
    }
    if (batches.size <= 64) {
      batches.forEach(function (arr, key) {
        var bar = key.lastIndexOf("|");
        ctx.fillStyle = key.slice(0, bar);
        ctx.globalAlpha = Number(key.slice(bar + 1));
        ctx.beginPath();
        for (var k = 0; k < arr.length; k += 3) {
          ctx.moveTo(arr[k] + arr[k + 2], arr[k + 1]);
          ctx.arc(arr[k], arr[k + 1], arr[k + 2], 0, Math.PI * 2);
        }
        ctx.fill();
        // Near-zero particles can be almost the same tone as paper. Keep the
        // real fill/size/alpha, but give each dot a contrasting ink edge.
        const fillAlpha = ctx.globalAlpha;
        ctx.globalAlpha = 1;
        ctx.strokeStyle = particleOutline();
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.globalAlpha = fillAlpha;
      });
    } else {
      batches.forEach(function (arr, key) {
        var bar = key.lastIndexOf("|");
        ctx.fillStyle = key.slice(0, bar);
        ctx.globalAlpha = Number(key.slice(bar + 1));
        for (var k = 0; k < arr.length; k += 3) {
          ctx.beginPath();
          ctx.arc(arr[k], arr[k + 1], arr[k + 2], 0, Math.PI * 2);
          ctx.fill();
          const fillAlpha = ctx.globalAlpha;
          ctx.globalAlpha = 1;
          ctx.strokeStyle = particleOutline();
          ctx.lineWidth = 1;
          ctx.stroke();
          ctx.globalAlpha = fillAlpha;
        }
      });
    }
    // edge markers (§5.1.2) and the shortlist ring (§5.4) are per-particle
    for (var e = 0; e < extras.length; e++) {
      var x = extras[e], p2 = x.p, pos2 = x.pos;
      if (p2.clamped) {
        ctx.globalAlpha = Math.min(1, x.alpha + 0.25);
        ctx.fillStyle = p2.clamped > 0 ? POSITIVE : NEGATIVE;
        var my = p2.clamped > 0 ? layout.plotTop + 3 : layout.plotBottom - 3;
        ctx.beginPath();
        if (p2.clamped > 0) {
          ctx.moveTo(pos2.x, my - 3);
          ctx.lineTo(pos2.x - EDGE_MARK / 2, my + 2);
          ctx.lineTo(pos2.x + EDGE_MARK / 2, my + 2);
        } else {
          ctx.moveTo(pos2.x, my + 3);
          ctx.lineTo(pos2.x - EDGE_MARK / 2, my - 2);
          ctx.lineTo(pos2.x + EDGE_MARK / 2, my - 2);
        }
        ctx.closePath();
        ctx.fill();
      }
      if (shortlist && shortlist.has(p2.s)) {
        ctx.globalAlpha = 1;
        ctx.strokeStyle = ACCENT;
        ctx.lineWidth = SHORTLIST_RING;
        ctx.beginPath();
        ctx.arc(pos2.x, pos2.y, p2.r + SHORTLIST_RING, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }

  // §5.4 trails, batched: one stroke per (alpha step × colour) instead of one per
  // segment, so 2,593 trails cost ≤ 12 × colours strokes per frame.
  function drawTrails(inst, ctx) {
    var layout = inst.layout;
    if (!layout) return;
    var trails = [];
    var maxLen = 0;
    for (var i = 0; i < layout.columns.length; i++) {
      var col = layout.columns[i];
      var arrs = [col.particles, col.tray];
      for (var g = 0; g < arrs.length; g++) {
        for (var j = 0; j < arrs[g].length; j++) {
          var p = inst.byRow.get(arrs[g][j].row);
          if (!p || p.hidden) continue;
          if (!p.trail || p.trail.length < 2) continue;
          if (p.trail.length > maxLen) maxLen = p.trail.length;
          trails.push({ t: p.trail, colour: particleColour(inst, p, col.index) });
        }
      }
    }
    if (!trails.length) return;
    ctx.save();
    ctx.lineWidth = 1;
    for (var k = 1; k < maxLen; k++) {
      ctx.globalAlpha = trailAlpha(k, maxLen);
      var byColour = new Map();
      for (var m = 0; m < trails.length; m++) {
        var tr = trails[m];
        if (tr.t.length <= k) continue;
        var segs = byColour.get(tr.colour);
        if (!segs) { segs = []; byColour.set(tr.colour, segs); }
        segs.push(tr.t[k - 1][0], tr.t[k - 1][1], tr.t[k][0], tr.t[k][1]);
      }
      byColour.forEach(function (segs, colour) {
        ctx.strokeStyle = colour;
        ctx.beginPath();
        var drawn = 0;
        for (var s = 0; s < segs.length; s += 4) {
          // sub-pixel segments are invisible: while a window holds, every trail
          // point is the same pixel, and drawing 2,593 × 11 of those per frame is
          // pure raster cost (guide "Risks": reduce draw cost first)
          var dx = segs[s + 2] - segs[s], dy = segs[s + 3] - segs[s + 1];
          if (dx * dx + dy * dy < 0.25) continue;
          ctx.moveTo(segs[s], segs[s + 1]);
          ctx.lineTo(segs[s + 2], segs[s + 3]);
          drawn += 1;
        }
        if (drawn) ctx.stroke();
      });
    }
    ctx.globalAlpha = 1;
    ctx.restore();
  }

  function drawTrays(inst, ctx, layout) {
    var spec = layout.window;
    ctx.save();
    layout.columns.forEach(function (col) {
      if (signalOn() && !col.trayN) return;
      var x = Math.round(col.x) + 1;
      var w = Math.max(6, Math.round(col.w) - 2);
      var y = layout.trayTop;
      var h = layout.trayH - 6;
      ctx.fillStyle = nightOn() ? "#1D1D1D" : (signalOn() ? "#141414" : TRAY_FILL);
      ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = TRAY_STROKE;
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
      var label = "no " + spec.label + " data (" + col.trayN + ")";
      ctx.font = (signalOn() ? "12px " : "9px ") + FONT_UI;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = nightOn() ? "#F4F1EA" : (signalOn() ? "#F2EFE5" : (col.trayN ? "rgba(180,192,204,0.85)" : "rgba(107,119,133,0.6)"));
      ctx.fillText(fitText(ctx, label, w - 4), x + w / 2, y + h / 2);
      // the tray's own particles (grey, never at 0%)
      for (var i = 0; i < col.tray.length; i++) {
        var pt = col.tray[i];
        var p = inst.byRow.get(pt.row);
        if (!p || p.hidden) continue;
        var pos = nowPos(p);
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, Math.min(3, p.r), 0, Math.PI * 2);
        ctx.fillStyle = "rgba(180,192,204,0.5)";
        ctx.fill();
      }
    });
    ctx.restore();
  }

  function drawColumnLabels(inst, ctx, layout) {
    ctx.save();
    ctx.font = (signalOn() ? "12px " : "11px ") + FONT_UI;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    layout.columns.forEach(function (col) {
      var flagW = Math.max(0, col.w - 4);
      var flagX = col.cx - flagW / 2;
      var hovered = inst.hoverColumn === col.index;
      var flagFill = hovered
        ? (nightOn() ? "#7A92FF" : (signalOn() ? "#2952FF" : ACCENT))
        : (nightOn() ? "#292929" : (signalOn() ? "#121212" : "#232a33"));
      var labelInk = hovered && signalOn()
        ? (nightOn() ? "#121212" : "#121212")
        : (nightOn() ? "#F4F1EA" : (signalOn() ? "#FFFDF7" : "#F4F1EA"));
      ctx.fillStyle = flagFill;
      ctx.fillRect(flagX, 3, flagW, 18);
      ctx.fillStyle = labelInk;
      var label = String(col.name || "").toUpperCase();
      ctx.fillText(fitText(ctx, label, Math.max(0, flagW - 8)), col.cx, 12);
    });
    ctx.restore();
  }

  function drawHover(inst, ctx, layout) {
    var h = inst.hover;
    if (!h || !h.p || h.p.hidden) return;
    var pos = nowPos(h.p);
    var r = h.p.r * HOVER_SCALE;
    ctx.save();
    ctx.globalAlpha = 0.9;
    ctx.shadowColor = signalOn() ? "transparent" : ACCENT;
    ctx.shadowBlur = signalOn() ? 0 : HOVER_GLOW;
    ctx.fillStyle = particleColour(inst, h.p, h.p.colIndex);
    ctx.beginPath();
    ctx.arc(pos.x, pos.y, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.globalAlpha = 1;
    ctx.strokeStyle = nightOn() ? "#F4F1EA" : (signalOn() ? "#141414" : ACCENT);
    ctx.lineWidth = signalOn() ? 3 : 1.5;
    ctx.beginPath();
    ctx.arc(pos.x, pos.y, r + 1, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // Text that fits a column: 6px per char, ellipsis when it does not.
  function fitText(ctx, text, maxW) {
    var s = String(text == null ? "" : text);
    if (!ctx || typeof ctx.measureText !== "function") {
      var approx = s.length * 6;
      if (approx <= maxW) return s;
      var keep = Math.max(1, Math.floor(maxW / 6) - 1);
      return s.slice(0, keep) + "…";
    }
    if (ctx.measureText(s).width <= maxW) return s;
    var cut = s;
    while (cut.length > 1 && ctx.measureText(cut + "…").width > maxW) cut = cut.slice(0, -1);
    return cut + "…";
  }

  // ── interaction ───────────────────────────────────────────────────────────
  function wireEvents(inst) {
    var canvas = inst.canvas;
    if (!canvas.addEventListener) return;
    canvas.addEventListener("pointermove", function (e) { onMove(inst, e); });
    canvas.addEventListener("pointerdown", function (e) { onDown(inst, e); });
    canvas.addEventListener("pointerup", function (e) { onUp(inst, e); });
    canvas.addEventListener("pointerleave", function () { onLeave(inst); });
    canvas.addEventListener("click", function (e) { onClick(inst, e); });
    if (inst.lensSel) inst.lensSel.addEventListener("change", function () { setLens(inst, inst.lensSel.value); });
    if (inst.btnPlay) inst.btnPlay.addEventListener("click", function () { setPlay(inst, !inst.play.on); });
    if (inst.btnShort) inst.btnShort.addEventListener("click", function () { setShortlist(inst, !inst.shortlistOn); });
    inst.onKey = function (e) { onKeyDown(inst, e); };
    if (win && win.addEventListener) {
      win.addEventListener("keydown", inst.onKey);
      inst.onResize = function () {
        killTimer(inst.resizeT);
        inst.resizeT = setTimer(function () { resize(inst); }, 150);
      };
      win.addEventListener("resize", inst.onResize);
    }
  }

  // a resized window (or a different display scale) re-measures and springs over
  function resize(inst) {
    if (!inst.alive) return;
    var W = contentWidth(inst.container);
    var H = defaultHeight();
    var dpr = (win && win.devicePixelRatio) || 1;
    if (W === inst.W && H === inst.H && dpr === inst.dpr) return;
    inst.W = W;
    inst.H = H;
    inst.dpr = dpr;
    sizeCanvas(inst);
    inst.layout = relayout(inst, { animate: true });
    paint(inst);
  }

  function localPoint(inst, e) {
    var rect = inst.canvas.getBoundingClientRect ? inst.canvas.getBoundingClientRect() : null;
    var x = num(e && e.clientX), y = num(e && e.clientY);
    if (rect) { x -= rect.left; y -= rect.top; }
    return { x: x, y: y };
  }

  function hitParticle(inst, x, y) {
    var best = null, bestD = Infinity;
    var layout = inst.layout;
    if (!layout) return null;
    for (var i = 0; i < layout.columns.length; i++) {
      var col = layout.columns[i];
      var groups = [col.particles, col.tray];
      for (var g = 0; g < groups.length; g++) {
        var arr = groups[g];
        for (var j = 0; j < arr.length; j++) {
          var p = inst.byRow.get(arr[j].row);
          if (!p || p.hidden) continue;
          var pos = nowPos(p);
          var dx = pos.x - x, dy = pos.y - y;
          var d = Math.sqrt(dx * dx + dy * dy);
          if (d <= Math.max(4, p.r + 3) && d < bestD) { bestD = d; best = p; }
        }
      }
    }
    return best;
  }

  function onMove(inst, e) {
    var pt = localPoint(inst, e);
    inst.mouse = pt;
    if (inst.brushDrag) {
      inst.brushDrag.y1 = pt.y;
      inst.brushDrag.band = bandFromPixels(inst, inst.brushDrag.y0, pt.y);
      schedulePaint(inst);
      return;
    }
    var col = columnAt(inst, pt.x);
    var ci = col ? col.index : -1;
    if (ci !== inst.hoverColumn) { inst.hoverColumn = ci; schedulePaint(inst); }
    var hit = hitParticle(inst, pt.x, pt.y);
    setHover(inst, hit, pt);
  }

  function setHover(inst, p, pt) {
    if (inst.hover && inst.hover.p === p) {
      if (p) placeCard(inst, p, pt || inst.mouse);
      return;
    }
    var previousSymbol = inst.hover && inst.hover.p ? inst.hover.p.s : null;
    inst.hover = p ? { p: p, x: pt ? pt.x : 0, y: pt ? pt.y : 0 } : null;
    if (win && typeof win.xhSet === "function") {
      if (p) win.xhSet(p.s);
      else if (previousSymbol && typeof win.xhClearIf === "function") win.xhClearIf(previousSymbol);
      else if (previousSymbol) win.xhSet(null);
    }
    applyPush(inst, p);
    if (p) showCard(inst, p, pt || inst.mouse); else hideCard(inst);
    schedulePaint(inst);
  }

  // §5.4 neighbours within 20px are pushed out by up to 4px (snappy)
  function applyPush(inst, hovered) {
    var layout = inst.layout;
    if (!layout) return;
    var keep = new Set();
    if (hovered) {
      var hp = nowPos(hovered);
      for (var i = 0; i < layout.columns.length; i++) {
        var col = layout.columns[i];
        for (var j = 0; j < col.particles.length; j++) {
          var p = inst.byRow.get(col.particles[j].row);
          if (!p || p.hidden || p === hovered) continue;
          var pos = nowPos(p);
          var dx = pos.x - hp.x, dy = pos.y - hp.y;
          var d = Math.sqrt(dx * dx + dy * dy);
          if (d > PUSH_RADIUS || d === 0) continue;
          var mag = PUSH_MAX * (1 - d / PUSH_RADIUS);
          setPush(inst, p, (dx / d) * mag, (dy / d) * mag);
          keep.add(p);
        }
      }
    }
    // everything that was pushed and is not a neighbour any more returns home
    inst.particles.forEach(function (p) {
      if (keep.has(p)) return;
      if (p.px || p.py) setPush(inst, p, 0, 0);
    });
    inst.hoverNeighbours = Array.from(keep);
  }

  function bandFromPixels(inst, y0, y1) {
    var layout = inst.layout;
    if (!layout) return null;
    var dom = layout.domain;
    var top = Math.min(y0, y1), bot = Math.max(y0, y1);
    var clampTop = Math.max(layout.plotTop, Math.min(layout.plotBottom, top));
    var clampBot = Math.max(layout.plotTop, Math.min(layout.plotBottom, bot));
    var t2v = function (y) {
      var t = (layout.plotBottom - y) / (layout.plotBottom - layout.plotTop);
      return dom.lo + t * (dom.hi - dom.lo);
    };
    var hi = t2v(clampTop), lo = t2v(clampBot);
    return { lo: Math.min(lo, hi), hi: Math.max(lo, hi), pixels: bot - top };
  }

  function onDown(inst, e) {
    var pt = localPoint(inst, e);
    if (pt.x <= inst.layout.axisW) {
      inst.brushDrag = { y0: pt.y, y1: pt.y, band: null };
      if (inst.canvas.setPointerCapture && e.pointerId !== undefined) {
        try { inst.canvas.setPointerCapture(e.pointerId); } catch (err) {}
      }
    }
  }

  function onUp(inst, e) {
    if (!inst.brushDrag) return;
    var drag = inst.brushDrag;
    inst.brushDrag = null;
    var band = drag.band || bandFromPixels(inst, drag.y0, drag.y1);
    if (!band || band.pixels < 3) {
      inst.brush = null;                      // a plain click on the axis clears
    } else {
      inst.brush = { lo: band.lo, hi: band.hi };
    }
    refreshAfterState(inst);
  }

  function onClick(inst, e) {
    var pt = localPoint(inst, e);
    if (inst.brushDrag) return;
    if (pt.x <= inst.layout.axisW) return;      // the axis belongs to the brush
    var hit = hitParticle(inst, pt.x, pt.y);
    if (hit && inst.onOpen) {
      // §7.1: particle -> card. The particle's centre is in canvas-local CSS px;
      // motion.js turns it into a page rect (its own bounding box) for the overlay.
      var M = motionLib();
      var pos = nowPos(hit);
      var origin = (M && typeof M.pageCircleRect === "function")
        ? M.pageCircleRect(inst.canvas, pos.x, pos.y, hit.r || 4) : null;
      inst.onOpen(hit.s, origin);
      return;
    }
    if (pt.y >= inst.layout.trayTop) return;                  // trays do not drill
    var col = columnAt(inst, pt.x);
    if (col) drillDown(inst, col);
  }

  function columnAt(inst, x) {
    var cols = inst.layout.columns;
    for (var i = 0; i < cols.length; i++) if (x >= cols[i].x && x < cols[i].x1) return cols[i];
    return null;
  }

  function onLeave(inst) {
    setHover(inst, null, null);
    inst.hoverColumn = -1;
  }

  function onKeyDown(inst, e) {
    if (!inst.alive) return;
    if (!isVisible(inst)) return;
    var tag = (doc && doc.activeElement && doc.activeElement.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e && e.key === "Escape") {
      if (inst.brush) { inst.brush = null; refreshAfterState(inst); return; }
      if (inst.depth > 0) { drillUp(inst); return; }
    }
  }

  // ── state changes ─────────────────────────────────────────────────────────
  function refreshAfterState(inst) {
    inst.layout = relayout(inst, { animate: false });
    updateChrome(inst);
    paint(inst);
  }

  function setWindow(inst, w) {
    var spec = resolveWindow(w);
    if (spec === inst.windowSpec) return inst;
    inst.windowSpec = spec;                    // values snap — never interpolated
    // S-14 (§6.2 effects layer): the window change is the ONE transition whose
    // travel is force-directed (d3-force). Reduced motion and a build without the
    // vendored library fall through to relayout's plain spring path.
    inst.layout = relayout(inst, { animate: true, force: true });
    updateChrome(inst);
    return inst;
  }

  function setLens(inst, lens) {
    if (LENSES.indexOf(lens) === -1) lens = "none";
    if (lens === inst.lens) return inst;
    inst.lensWave = { lens: lens, prev: inst.lens, perCol: LENS_WAVE_MS, elapsed: 0, gen: ++inst.gen };
    inst.lens = lens;
    updateChrome(inst);
    // left-to-right wave: 60ms per column (§5.4)
    var wave = inst.lensWave;
    var total = LENS_WAVE_MS * (inst.layout ? inst.layout.nColumns : 1) + WAVE_MS;
    var t0 = Date.now();
    var tick = function () {
      if (!inst.alive || wave.gen !== inst.gen) return;
      wave.elapsed = Date.now() - t0;
      schedulePaint(inst);
      if (wave.elapsed < total) inst.timers.push(setTimer(tick, 32));
      else { inst.lensWave = null; schedulePaint(inst); }
    };
    tick();
    return inst;
  }

  function setShortlist(inst, on) {
    inst.shortlistOn = !!on;
    if (inst.shortlistOn) {
      var names = [];
      if (inst.shortlistProvider) {
        try { names = inst.shortlistProvider() || []; } catch (e) { names = []; }
      }
      inst.shortlistNames = names.filter(function (s) { return !!s; });
      inst.shortlistSet = new Set(inst.shortlistNames);
    }
    updateChrome(inst);
    paint(inst);
    return inst;
  }

  function setBrush(inst, lo, hi) {
    if (!isNum(lo) || !isNum(hi)) inst.brush = null;
    else inst.brush = { lo: Math.min(lo, hi), hi: Math.max(lo, hi) };
    refreshAfterState(inst);
    return inst;
  }

  function drillDown(inst, col) {
    if (!col || inst.depth >= 2) return inst;
    var step = { key: inst.depth === 0 ? "sector" : "ind", value: col.name };
    inst.path = inst.path.slice(0, inst.depth).concat([step]);
    inst.depth += 1;
    inst.hover = null;
    hideCard(inst);
    inst.layout = relayout(inst, { animate: true });
    updateChrome(inst);
    return inst;
  }

  function drillUp(inst) {
    if (inst.depth === 0) return inst;
    inst.depth -= 1;
    inst.path = inst.path.slice(0, inst.depth);
    inst.hover = null;
    hideCard(inst);
    inst.layout = relayout(inst, { animate: true });
    updateChrome(inst);
    return inst;
  }

  function setPlay(inst, on) {
    inst.play.on = !!on;
    inst.play.gen += 1;
    var gen = inst.play.gen;
    killTimer(inst.play.timer);
    killTimer(inst.play.settleT);
    inst.play.timer = null;
    inst.play.settleT = null;
    updateChrome(inst);
    if (!inst.play.on) {
      if (inst.hideTrailOnStop) {
        inst.particles.forEach(function (p) { p.trail = []; });
        schedulePaint(inst);
      }
      return inst;
    }
    inst.play.idx = 0;
    stepPlay(inst, gen);
    return inst;
  }

  // Play: step 1D → 3D → … → 6M, holding each 1.2s AFTER settle (§5.4).
  function stepPlay(inst, gen) {
    if (!inst.alive || !inst.play.on || gen !== inst.play.gen) return;
    var idx = inst.play.idx;
    if (idx >= WINDOW_ORDER.length) { setPlay(inst, false); return; }
    var spec = WINDOWS[WINDOW_ORDER[idx]];
    inst.windowSpec = spec;
    inst.layout = relayout(inst, { animate: true });
    updateChrome(inst);
    inst.play.idx = idx + 1;
    waitSettle(inst, gen);
  }

  function waitSettle(inst, gen) {
    var M = motionLib();
    var check = function () {
      if (!inst.alive || !inst.play.on || gen !== inst.play.gen) return;
      var busy = M ? M.activeCount() > 0 : false;
      if (busy) { inst.play.settleT = setTimer(check, 60); return; }
      inst.play.timer = setTimer(function () { stepPlay(inst, gen); }, HOLD_MS);
    };
    check();
  }

  // ── hover mini-card (DOM, real values only) ───────────────────────────────
  function showCard(inst, p, pt) {
    var card = inst.cardEl;
    if (!card) return;
    var row = p.row;
    card.hidden = false;
    card.innerHTML = cardHtml(row, inst.windowSpec);
    placeCard(inst, p, pt);
  }

  function placeCard(inst, p, pt) {
    var card = inst.cardEl;
    if (!card || card.hidden) return;
    var pos = nowPos(p);
    var x = pos.x + 14, y = pos.y - 10;
    if (x + 240 > inst.W) x = pos.x - 254;
    if (y < 4) y = 4;
    if (y + 190 > inst.H) y = Math.max(4, inst.H - 194);
    card.style.left = Math.round(x) + "px";
    card.style.top = Math.round(y) + "px";
  }

  function hideCard(inst) { if (inst.cardEl) inst.cardEl.hidden = true; }

  var SPANS = { 1: 3, 3: 5, 5: 6, 7: 7, 14: 9, 21: 12, 63: 20, 126: 30 };

  function cardHtml(row, spec) {
    var out = [];
    out.push('<div class="bf-card-h"' + copyAttrStr("bf-card") + '><b>' + esc(row.s) + '</b><span class="bf-card-sub">'
      + esc(row.ind || row.sector || "") + '</span></div>');
    out.push('<div class="bf-strip"' + copyAttrStr("bf-strip") + '>');
    WINDOW_ORDER.forEach(function (w) {
      var key = FIELDS[w];
      var v = row[key];
      var has = isNum(v);
      var span = SPANS[w];
      var t = has ? Math.min(1, Math.abs(v) / span) : 0;
      var w2 = Math.round(t * 46);
      var cls = !has ? "flat" : (v > 0 ? "pos" : (v < 0 ? "neg" : "flat"));
      out.push('<div class="bf-strip-row' + (w === spec.id ? ' on' : '') + '"' + copyAttrStr("bf-strip") + '>'
        + '<span class="bf-strip-l"' + copyAttrStr("bf-window") + '>' + WINDOW_LABEL[w] + '</span>'
        + '<span class="bf-strip-bar"><i class="' + cls + '" style="width:' + (has ? Math.max(2, w2) : 0) + 'px;'
        + (has ? (v >= 0 ? 'margin-left:46px;' : 'margin-left:' + (46 - w2) + 'px;') : '') + '"></i></span>'
        + '<span class="bf-strip-v num"' + copyAttrStr("bf-strip") + '>' + (has ? fmtPct(v) : "—") + '</span>'
        + '</div>');
    });
    out.push('</div>');
    var rs = isNum(row.rs63Pctile) ? row.rs63Pctile.toFixed(0) + " pctile" : "—";
    var adtv = isNum(row.adtvCr) ? "₹" + row.adtvCr.toFixed(1) + " Cr" : "—";
    var setups = (row.setups && row.setups.length) ? row.setups.join(" · ") : "no setup";
    out.push('<div class="bf-card-f"' + copyAttrStr("bf-card") + '>'
      + '<span class="bf-card-rs"' + copyAttrStr("bf-card-rs") + '>RS ' + rs + '</span> · '
      + '<span class="bf-card-adtv"' + copyAttrStr("bf-card-adtv") + '>ADTV ' + adtv + '</span> · '
      + esc(setups) + '</div>');
    return out.join("");
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  // ── teardown ──────────────────────────────────────────────────────────────
  function destroy(inst) {
    if (!inst) return;
    var ownedHighlight = inst.hover && inst.hover.p ? inst.hover.p.s : null;
    inst.alive = false;
    if (ownedHighlight && win && typeof win.xhClearIf === "function") win.xhClearIf(ownedHighlight);
    else if (ownedHighlight && win && typeof win.xhSet === "function") win.xhSet(null);
    inst.play.gen += 1;
    killTimer(inst.play.timer);
    killTimer(inst.play.settleT);
    inst.timers.forEach(killTimer);
    inst.timers = [];
    if (typeof inst.crossHighlightOff === "function") {
      try { inst.crossHighlightOff(); } catch (e) { /* teardown remains best-effort */ }
      inst.crossHighlightOff = null;
    }
    if (win && win.removeEventListener && inst.onKey) win.removeEventListener("keydown", inst.onKey);
    if (win && win.removeEventListener && inst.onResize) win.removeEventListener("resize", inst.onResize);
    killTimer(inst.resizeT);
    if (inst.light && typeof inst.light.destroy === "function") inst.light.destroy();
    if (inst.rootEl && inst.rootEl.parentNode) inst.rootEl.parentNode.removeChild(inst.rootEl);
  }

  // ── entry point (same idempotence contract as renderHeatmap) ──────────────
  function renderBreadthFlow(container, rows, opts) {
    if (!container || !doc) return null;
    var o = opts || {};
    var inst = container.__satmapsFlow;
    // the row set is stable (DATA.rows objects) — identity compare keeps the
    // instance alive across re-renders so a window change springs instead of rebuilding
    var sameRows = inst && inst.alive && inst.rootEl && inst.rootEl.parentNode === container
      && inst.rows.length === (rows || []).length
      && inst.rows.every(function (r, i) { return r === rows[i]; });
    if (sameRows) {
      if (o.window !== undefined && resolveWindow(o.window) !== inst.windowSpec) setWindow(inst, o.window);
      if (o.lens !== undefined && o.lens !== inst.lens) setLens(inst, o.lens);
      return inst;
    }
    if (inst) destroy(inst);
    var created = create(container, rows, o);
    container.__satmapsFlow = created;
    last = created;
    return created;
  }

  var last = null;
  function lastInstance() { return last; }

  var API = {
    renderBreadthFlow: renderBreadthFlow,
    lastInstance: lastInstance,
    computeLayout: computeLayout,
    overlapAudit: overlapAudit,
    percentile: percentile,
    yDomain: yDomain,
    median: median,
    radiusOf: radiusOf,
    beeswarm: beeswarm,
    trayDodge: trayDodge,
    densityProfile: densityProfile,
    breadthOf: breadthOf,
    footerModel: footerModel,
    staggerMs: staggerMs,
    trailPush: trailPush,
    trailAlpha: trailAlpha,
    lensColour: lensColour,
    resolveWindow: resolveWindow,
    previousWindow: previousWindow,
    fmtPct: fmtPct,
    fmtPp: fmtPp,
    fitText: fitText,
    isPseudoBucket: isPseudoBucket,
    exclusionBreakdown: exclusionBreakdown,
    FIELDS: FIELDS,
    WINDOWS: WINDOWS,
    WINDOW_ORDER: WINDOW_ORDER,
    WINDOW_LABEL: WINDOW_LABEL,
    LENSES: LENSES,
    AXIS_W: AXIS_W,
    PLOT_TOP: PLOT_TOP,
    TRAY_H: TRAY_H,
    TRAY_GAP: TRAY_GAP,
    DODGE_D: DODGE_D,
    DODGE_GAP: DODGE_GAP,
    R_MIN: R_MIN,
    R_MAX: R_MAX,
    COL_STAGGER_MS: COL_STAGGER_MS,
    LENS_WAVE_MS: LENS_WAVE_MS,
    HOLD_MS: HOLD_MS,
    TRAIL_LEN: TRAIL_LEN,
    TRAIL_ALPHA: TRAIL_ALPHA,
    DENSITY_ALPHA: DENSITY_ALPHA,
    PARTICLE_ALPHA: PARTICLE_ALPHA,
    OUT_ALPHA: OUT_ALPHA,
    HOVER_SCALE: HOVER_SCALE,
    HOVER_GLOW: HOVER_GLOW,
    PUSH_RADIUS: PUSH_RADIUS,
    PUSH_MAX: PUSH_MAX,
    SHORTLIST_RING: SHORTLIST_RING,
    /* test hooks — tools/breadth_flow_test.cjs only; not part of the §5.x API */
    _test: {
      yScaleOf: yScaleOf,
      levelName: levelName,
      inLevel: inLevel,
      pseudoLabel: pseudoLabel,
      freeSlot: freeSlot,
      nowPos: nowPos,
      particleColourProbe: function (inst, colIndex, row) { return particleColour(inst, { row: row }, colIndex); },
      paint: paint,
      cardHtml: cardHtml,
      setHover: setHover,
      setLens: setLens,
      setShortlist: setShortlist,
      setBrush: setBrush,
      setWindow: setWindow,
      drillDown: drillDown,
      drillUp: drillUp,
      setPlay: setPlay,
      hitParticle: hitParticle,
      bandFromPixels: bandFromPixels,
      drawParticles: drawParticles,
      destroy: destroy
    }
  };

  if (typeof module !== "undefined" && module && module.exports) module.exports = API;
  if (win) { win.SatMapsFlow = API; win.renderBreadthFlow = renderBreadthFlow; }
})();
