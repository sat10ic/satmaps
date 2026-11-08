// ui/js/viz.js — shared chart grammar (VISUAL_UPGRADE_PLAN_2026-09-27 sec2.3)
// Plain ES2019, no dependencies. Exposes window.vz. Every canvas view (heatmap,
// breadth_flow, breadth_command, card, today) calls this instead of rolling its
// own axis/gradient/tooltip code, so charts read as one system (fixes S7).
(function () {
  "use strict";

  // ---- ramp: cached CSS custom-property reads --------------------------
  var RAMP_FALLBACK = {
    div: ["#7a1220", "#a3283a", "#c94a4a", "#e08a6b", "#7c8896", "#6bbf8f", "#3fae6a", "#22c55e", "#0f7a3d"],
    seq: ["#0d1117", "#16324f", "#1d4f7a", "#2a76a8", "#4cc2ff", "#8fdcff", "#d6f2ff"]
  };
  var rampCache = null;

  function readRootRamps() {
    if (rampCache) return rampCache;
    rampCache = { div: [], seq: [] };
    try {
      var cs = (typeof getComputedStyle === "function")
        ? getComputedStyle(document.documentElement)
        : null;
      for (var i = 0; i < 9; i++) {
        var v = cs ? String(cs.getPropertyValue("--div-" + i) || "").trim() : "";
        rampCache.div.push(v || RAMP_FALLBACK.div[i]);
      }
      for (var j = 0; j < 7; j++) {
        var v2 = cs ? String(cs.getPropertyValue("--seq-" + j) || "").trim() : "";
        rampCache.seq.push(v2 || RAMP_FALLBACK.seq[j]);
      }
    } catch (e) {
      console.error("[vz.ramp] getComputedStyle failed, using fallback ramps", e);
      rampCache.div = RAMP_FALLBACK.div.slice();
      rampCache.seq = RAMP_FALLBACK.seq.slice();
    }
    return rampCache;
  }

  function hexToRgb(hex) {
    hex = String(hex || "").trim();
    var m = /^#?([0-9a-f]{6})$/i.exec(hex);
    if (!m) {
      // rgb(...)/rgba(...) passthrough attempt
      var mm = /rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/i.exec(hex);
      if (mm) return [parseFloat(mm[1]), parseFloat(mm[2]), parseFloat(mm[3])];
      return [124, 136, 150]; // --ink-3-ish neutral fallback
    }
    var n = parseInt(m[1], 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function lerp(a, b, t) { return a + (b - a) * t; }

  function rampAt(stops, t) {
    t = Math.max(0, Math.min(1, isFinite(t) ? t : 0));
    var n = stops.length;
    if (n === 1) return stops[0];
    var pos = t * (n - 1);
    var i0 = Math.floor(pos);
    var i1 = Math.min(n - 1, i0 + 1);
    var f = pos - i0;
    var c0 = hexToRgb(stops[i0]);
    var c1 = hexToRgb(stops[i1]);
    var r = Math.round(lerp(c0[0], c1[0], f));
    var g = Math.round(lerp(c0[1], c1[1], f));
    var b = Math.round(lerp(c0[2], c1[2], f));
    return "rgb(" + r + "," + g + "," + b + ")";
  }

  function ramp(name, t) {
    var r = readRootRamps();
    var stops = name === "seq" ? r.seq : r.div;
    return rampAt(stops, t);
  }

  // ---- dpr: device-pixel-ratio-aware canvas backing store --------------
  function dpr(canvas, w, h) {
    var ratio = (typeof window !== "undefined" && window.devicePixelRatio) || 1;
    var ctx = canvas.getContext("2d");
    try {
      canvas.width = Math.max(1, Math.round(w * ratio));
      canvas.height = Math.max(1, Math.round(h * ratio));
      canvas.style.width = w + "px";
      canvas.style.height = h + "px";
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    } catch (e) {
      console.error("[vz.dpr] failed to size canvas", e);
    }
    return ctx;
  }

  // ---- glow --------------------------------------------------------------
  function glow(ctx, colour, blur) {
    try {
      ctx.shadowColor = colour;
      ctx.shadowBlur = blur || 6;
    } catch (e) {
      console.error("[vz.glow] failed", e);
    }
  }

  function clearGlow(ctx) {
    ctx.shadowColor = "transparent";
    ctx.shadowBlur = 0;
  }

  // ---- spark: line/area with gradient fill, trigger/stop dashes ---------
  // opts: { w, h, mode:'line'|'area', color, trigger, stop, dot:true }
  // series may contain null for gaps. Returns {min, max} over non-null values.
  function spark(ctx, series, opts) {
    opts = opts || {};
    var w = opts.w || (ctx.canvas ? ctx.canvas.clientWidth || ctx.canvas.width : 120);
    var h = opts.h || (ctx.canvas ? ctx.canvas.clientHeight || ctx.canvas.height : 40);
    var vals = [];
    for (var i = 0; i < series.length; i++) {
      var v = series[i];
      if (v !== null && v !== undefined && isFinite(v)) vals.push(v);
    }
    var min = vals.length ? Math.min.apply(null, vals) : 0;
    var max = vals.length ? Math.max.apply(null, vals) : 0;
    if (min === max) { min -= 1; max += 1; }

    try {
      ctx.clearRect(0, 0, w, h);
      if (!series.length) return { min: min, max: max };

      var n = series.length;
      var stepX = n > 1 ? w / (n - 1) : w;
      var color = opts.color || ramp("seq", 0.7);

      function xAt(i) { return i * stepX; }
      function yAt(v) { return h - ((v - min) / (max - min)) * h; }

      // trigger/stop dashed lines (drawn first, under the series)
      if (typeof opts.trigger === "number") {
        drawDash(ctx, w, yAt(opts.trigger), getVar("--info", "#4cc2ff"));
      }
      if (typeof opts.stop === "number") {
        drawDash(ctx, w, yAt(opts.stop), getVar("--down", "#f04e5e"));
      }

      var mode = opts.mode === "area" ? "area" : (opts.mode || "area");

      // build path, skipping nulls (gap = new subpath)
      var segments = [];
      var cur = null;
      for (var j = 0; j < n; j++) {
        var vv = series[j];
        if (vv === null || vv === undefined || !isFinite(vv)) {
          cur = null;
          continue;
        }
        if (!cur) { cur = []; segments.push(cur); }
        cur.push([xAt(j), yAt(vv)]);
      }

      if (mode === "area") {
        var grad = ctx.createLinearGradient(0, 0, 0, h);
        var rgbMatch = /rgb\(([\d.]+),([\d.]+),([\d.]+)\)/.exec(color);
        if (rgbMatch) {
          grad.addColorStop(0, "rgba(" + rgbMatch[1] + "," + rgbMatch[2] + "," + rgbMatch[3] + ",0.35)");
          grad.addColorStop(1, "rgba(" + rgbMatch[1] + "," + rgbMatch[2] + "," + rgbMatch[3] + ",0.02)");
        } else {
          grad.addColorStop(0, color);
          grad.addColorStop(1, "transparent");
        }
        segments.forEach(function (seg) {
          if (seg.length < 2) return;
          ctx.beginPath();
          ctx.moveTo(seg[0][0], h);
          for (var k = 0; k < seg.length; k++) ctx.lineTo(seg[k][0], seg[k][1]);
          ctx.lineTo(seg[seg.length - 1][0], h);
          ctx.closePath();
          ctx.fillStyle = grad;
          ctx.fill();
        });
      }

      segments.forEach(function (seg) {
        if (seg.length < 2) return;
        ctx.beginPath();
        ctx.moveTo(seg[0][0], seg[0][1]);
        for (var k = 1; k < seg.length; k++) ctx.lineTo(seg[k][0], seg[k][1]);
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.stroke();
      });

      if (opts.dot !== false) {
        var lastSeg = segments[segments.length - 1];
        if (lastSeg && lastSeg.length) {
          var lp = lastSeg[lastSeg.length - 1];
          ctx.beginPath();
          ctx.arc(lp[0], lp[1], 2.4, 0, Math.PI * 2);
          ctx.fillStyle = color;
          ctx.fill();
        }
      }
    } catch (e) {
      console.error("[vz.spark] draw failed", e);
    }
    return { min: min, max: max };
  }

  function drawDash(ctx, w, y, colour) {
    ctx.save();
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.strokeStyle = colour;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  }

  function getVar(name, fallback) {
    try {
      var cs = getComputedStyle(document.documentElement);
      var v = String(cs.getPropertyValue(name) || "").trim();
      return v || fallback;
    } catch (e) {
      console.error("[vz.getVar] failed for " + name, e);
      return fallback;
    }
  }

  // ---- theme tokens for canvas modules -----------------------------------
  // HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27 §5.7/§5.8/§5.9:
  // every canvas view must paint the ACTIVE theme's colours. heatmap.js,
  // breadth_flow.js and breadth_command.js each carried their own dark literal
  // palette, so switching html[data-theme] left Map and Flow on the old dark
  // ramp while the CSS switched to newsprint. They now read these helpers.
  //
  // Values are resolved on every call, not cached: a canvas paint happens on
  // navigation/hover/window change, never per frame, so one getComputedStyle per
  // token per paint is not a measured cost, and it means a theme switch needs no
  // invalidation step to be correct. The ramp arrays (readRootRamps) are the one
  // thing that IS cached; invalidateRamps() drops them.
  function themed(prop, fallback) {
    return getVar("--" + prop, fallback);
  }

  var tokens = {
    // semantic state
    up: function () { return themed("up", "#22c55e"); },
    down: function () { return themed("down", "#f04e5e"); },
    warn: function () { return themed("warn", "#f5b83d"); },
    select: function () { return themed("select", "#3b82f6"); },
    // surfaces + ink
    canvas: function () { return themed("bg", "#07090d"); },
    paper: function () { return themed("surface-1", "#0d1117"); },
    ink: function () { return themed("sig-ink", "#e8edf3"); },
    inkMuted: function () { return themed("ink-3", "#7c8896"); },
    rule: function () { return themed("border", "#1f2833"); },
    // the diverging ramp's two ends + its neutral middle (0 / 4 / 8)
    divLow: function () { return readRootRamps().div[0]; },
    divMid: function () { return readRootRamps().div[4]; },
    divHigh: function () { return readRootRamps().div[8]; },
    ramp: function () { return readRootRamps(); },
    invalidateRamps: function () { rampCache = null; return readRootRamps(); }
  };

  // ---- horizon: 3-band mirrored horizon chart ----------------------------
  function horizon(ctx, series, opts) {
    opts = opts || {};
    var w = opts.w || (ctx.canvas ? ctx.canvas.clientWidth || ctx.canvas.width : 120);
    var h = opts.h || (ctx.canvas ? ctx.canvas.clientHeight || ctx.canvas.height : 40);
    var bands = opts.bands || 3;
    try {
      ctx.clearRect(0, 0, w, h);
      var vals = series.filter(function (v) { return v !== null && v !== undefined && isFinite(v); });
      if (!vals.length) return { min: 0, max: 0 };
      var absMax = Math.max.apply(null, vals.map(Math.abs)) || 1;
      var bandH = h / 2;
      var n = series.length;
      var stepX = n > 1 ? w / (n - 1) : w;
      var upColor = getVar("--up", "#22c55e");
      var downColor = getVar("--down", "#f04e5e");

      for (var b = 0; b < bands; b++) {
        var lo = (b / bands) * absMax;
        var hi = ((b + 1) / bands) * absMax;
        var alpha = 0.3 + 0.25 * b;
        for (var i = 0; i < n; i++) {
          var v = series[i];
          if (v === null || v === undefined || !isFinite(v)) continue;
          var mag = Math.abs(v);
          if (mag < lo) continue;
          var clipped = Math.min(mag, hi) - lo;
          var bandSpan = hi - lo || 1;
          var barH = (clipped / bandSpan) * (bandH / bands);
          var x = i * stepX;
          ctx.fillStyle = colourWithAlpha(v >= 0 ? upColor : downColor, alpha);
          if (v >= 0) {
            ctx.fillRect(x, bandH - barH - (bandH / bands) * b, Math.max(1, stepX - 1), barH);
          } else {
            ctx.fillRect(x, bandH + (bandH / bands) * b, Math.max(1, stepX - 1), barH);
          }
        }
      }
      return { min: -absMax, max: absMax };
    } catch (e) {
      console.error("[vz.horizon] draw failed", e);
      return { min: 0, max: 0 };
    }
  }

  function colourWithAlpha(hexOrRgb, alpha) {
    var rgb = hexToRgb(hexOrRgb);
    return "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + "," + alpha + ")";
  }

  // ---- tooltip: single shared glass tooltip ------------------------------
  var tooltipEl = null;
  function ensureTooltipEl() {
    if (tooltipEl && document.body.contains(tooltipEl)) return tooltipEl;
    try {
      tooltipEl = document.createElement("div");
      tooltipEl.className = "glass vz-tip";
      tooltipEl.style.position = "fixed";
      tooltipEl.style.zIndex = "9999";
      tooltipEl.style.pointerEvents = "none";
      tooltipEl.style.display = "none";
      document.body.appendChild(tooltipEl);
    } catch (e) {
      console.error("[vz.tooltip] failed to create element", e);
    }
    return tooltipEl;
  }

  var tooltip = {
    show: function (x, y, html) {
      var el = ensureTooltipEl();
      if (!el) return;
      try {
        el.innerHTML = html;
        el.style.display = "block";
        var vw = (typeof window !== "undefined" && window.innerWidth) || 1600;
        var vh = (typeof window !== "undefined" && window.innerHeight) || 1000;
        var rect = el.getBoundingClientRect();
        var px = x + 12, py = y + 12;
        if (px + rect.width > vw) px = Math.max(0, x - rect.width - 12);
        if (py + rect.height > vh) py = Math.max(0, y - rect.height - 12);
        el.style.left = px + "px";
        el.style.top = py + "px";
      } catch (e) {
        console.error("[vz.tooltip.show] failed", e);
      }
    },
    hide: function () {
      try {
        if (tooltipEl) tooltipEl.style.display = "none";
      } catch (e) {
        console.error("[vz.tooltip.hide] failed", e);
      }
    }
  };

  // ---- highlight bus: cross-view symbol highlight ------------------------
  var highlightListeners = [];
  var highlightCurrent = null;
  var highlight = {
    on: function (fn) {
      if (typeof fn !== "function") return function () {};
      highlightListeners.push(fn);
      return function () {
        var idx = highlightListeners.indexOf(fn);
        if (idx >= 0) highlightListeners.splice(idx, 1);
      };
    },
    set: function (sym) {
      highlightCurrent = sym || null;
      highlightListeners.forEach(function (fn) {
        try { fn(highlightCurrent); } catch (e) { console.error("[vz.highlight] listener failed", e); }
      });
    },
    get: function () { return highlightCurrent; }
  };

  // ---- reducedMotion ------------------------------------------------------
  function reducedMotion() {
    try {
      return !!(typeof window !== "undefined" && window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    } catch (e) {
      console.error("[vz.reducedMotion] matchMedia failed", e);
      return false;
    }
  }

  // ---- halftone: the print dot-screen (spec §6.2 effects layer · S-14) -----
  // The brutalist signature: an AREA FILL rendered as a dot-screen instead of a
  // flat wash. Scanline-based: cost is O(rows × edges), not O(points × edges),
  // so a 1300×200 band (~7k dots) is ~1–3 ms — and every caller caches the
  // result on an offscreen canvas, so a repaint is one drawImage.
  //
  // halftoneDots(polygon, opts) -> [{x, y, r}]   (pure — no canvas, no DOM)
  //   polygon  [{x,y}, …] ring in CSS px (implicitly closed)
  //   opts.step        grid pitch in px (default 6 — the reference's screen)
  //   opts.minR/maxR   dot radius range (default step*0.16 / step*0.42)
  //   opts.weight      optional (x, y) -> 0..1 coverage; default 1
  // Dots sit on grid centres INSIDE the ring only: each row's spans are the
  // ring's own x-intervals, so no dot can leak outside the fill.
  function halftoneDots(polygon, opts) {
    var o = opts || {};
    var pts = polygon || [];
    var dots = [];
    if (pts.length < 3) return dots;
    var step = (o.step > 0) ? o.step : 6;
    var minR = (typeof o.minR === "number") ? o.minR : step * 0.16;
    var maxR = (typeof o.maxR === "number") ? o.maxR : step * 0.42;
    var weight = (typeof o.weight === "function") ? o.weight : function () { return 1; };
    var minY = Infinity, maxY = -Infinity;
    for (var i = 0; i < pts.length; i++) {
      if (pts[i].y < minY) minY = pts[i].y;
      if (pts[i].y > maxY) maxY = pts[i].y;
    }
    var xs = [];
    var y0 = Math.floor(minY / step) * step + step / 2;
    for (var y = y0; y < maxY; y += step) {
      if (y < minY) continue;
      xs.length = 0;
      for (var e = 0; e < pts.length; e++) {
        var a = pts[e], b = pts[(e + 1) % pts.length];
        var ay = a.y, by = b.y;
        if ((ay <= y && by > y) || (by <= y && ay > y)) {
          xs.push(a.x + (y - ay) / (by - ay) * (b.x - a.x));
        }
      }
      if (xs.length < 2) continue;
      xs.sort(function (m, n) { return m - n; });
      for (var k = 0; k + 1 < xs.length; k += 2) {
        var spanA = xs[k], spanB = xs[k + 1];
        if (!(spanB > spanA)) continue;
        var xStart = Math.ceil((spanA + step / 2) / step) * step;
        for (var x = xStart; x < spanB; x += step) {
          var w = weight(x, y);
          if (!(w > 0)) continue;
          if (w > 1) w = 1;
          dots.push({ x: x, y: y, r: minR + (maxR - minR) * w });
        }
      }
    }
    return dots;
  }

  // halftoneFill(ctx, polygon, opts) — the canvas painter. Returns the dot count
  // (0 = nothing drawn: no ctx / degenerate ring / weight 0 everywhere).
  function halftoneFill(ctx, polygon, opts) {
    var o = opts || {};
    if (!ctx || !polygon || polygon.length < 3) return 0;
    var dots = halftoneDots(polygon, o);
    if (!dots.length) return 0;
    if (ctx.save) ctx.save();
    if (typeof o.alpha === "number") ctx.globalAlpha = o.alpha;
    ctx.fillStyle = o.colour || "rgba(20,20,20,0.75)";
    ctx.beginPath();
    for (var i = 0; i < dots.length; i++) {
      var d = dots[i];
      ctx.moveTo(d.x + d.r, d.y);
      ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
    }
    ctx.fill();
    if (ctx.restore) ctx.restore();
    return dots.length;
  }

  // halftoneCanvas(w, h, dpr, polygon, opts) — an offscreen dot-screen, drawn once
  // and blitted by every repaint (drawImage). Returns null when there is no DOM
  // (the Node harness) so callers fall back to a flat fill.
  function halftoneCanvas(w, h, ratio, polygon, opts) {
    try {
      if (typeof document === "undefined" || !document.createElement) return null;
      var cv = document.createElement("canvas");
      var r = ratio || 1;
      cv.width = Math.max(1, Math.round(w * r));
      cv.height = Math.max(1, Math.round(h * r));
      var cx = cv.getContext("2d");
      if (!cx) return null;
      if (cx.setTransform) cx.setTransform(r, 0, 0, r, 0, 0);
      var n = halftoneFill(cx, polygon, opts);
      if (cx.globalAlpha !== undefined) cx.globalAlpha = 1;
      return n ? cv : null;
    } catch (e) {
      console.error("[vz.halftone] offscreen screen failed, flat fill stays", e);
      return null;
    }
  }

  window.vz = {
    dpr: dpr,
    ramp: ramp,
    spark: spark,
    horizon: horizon,
    glow: glow,
    clearGlow: clearGlow,
    tooltip: tooltip,
    highlight: highlight,
    reducedMotion: reducedMotion,
    halftoneDots: halftoneDots,
    halftoneFill: halftoneFill,
    halftoneCanvas: halftoneCanvas,
    tokens: tokens,
    getVar: getVar
  };
})();
