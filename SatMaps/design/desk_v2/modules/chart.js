/*! ---------------------------------------------------------------------------------------------
 * chart.js - Desk v2 central price chart module.
 * Attribution-ID: attr-satmaps-desk-v2-chart-20260921-220
 *
 * FROZEN CONTRACT: design/desk_v2/INTERFACES.md section 3 (implemented literally)
 *   - UMD factory DeskV2Chart; module.exports = factory(); no DOM touched at import time.
 *   - API: create(container, options) -> { render(vm), destroy() }; options.onReadout(entry|null).
 *   - vm (input; every value is source-verbatim - this module FORMATS, it never computes a metric):
 *       { symbol, session, bars:[{t,o,h,l,c,v}],
 *         overlays:[{kind:'ma'|'avwap', id, label, points:[{t,v}], provenance}],
 *         baseBounds:{hi,lo}|null, rmvTags:[{t,state:'T'|'U',v}], readoutFormat:'OHLCV' }
 *
 * BEHAVIOUR (SPEC section 5 "Central price chart" + section 4.2 "Shared selection and inputs")
 *   1. ONE AVWAP maximum. A second avwap overlay is REFUSED: nothing is drawn for it, the refusal
 *      is recorded on the handle (handle.refusals: [{code,id,reason}]) and shown in the notes
 *      layer. The FIRST avwap in vm.overlays order wins (deterministic). 'ma' overlays are not
 *      limited - the one-avwap rule is a coherence rule, not an overlay-count rule.
 *   2. RMV tags: discrete T/U glyphs in a row under the volume pane, each carrying <title> text
 *      (source date, raw v, "display only"). The layer declares pointer-events="none", the glyphs
 *      carry no role/tabindex and no listener: display-only, never a trigger, never a band - no
 *      rect/path of any kind covers the plot for RMV.
 *   3. Candles by SHAPE: up bars (c >= o) hollow (fill none), down bars filled; the wick is always
 *      kept. Bars are rendered as given - the 2026-09-11 duplicate-session row is not deduped; both
 *      occurrences are marked data-v2-duplicate="1" and disclosed in the notes layer.
 *   4. Pointer scrub AND arrow-key scrub both drive onReadout with the source bar object VERBATIM
 *      (same object reference: {t,o,h,l,c,v}, no copy, no rounding, no locale formatting).
 *      A pointer outside the chart box reads nothing (no clamp-to-edge from the chrome), and
 *      pointer leave emits onReadout(null).
 *   5. hover = a 1px outline and nothing else (no label, aria-selected="false");
 *      selection = a 2px outline + a text label naming symbol/date/"selected", the only element
 *      with aria-selected="true". Width + words carry both states - colour never carries either.
 *   6. Keyboard: the chart region is focusable (tabindex=0, role=group, labelled). ArrowRight/
 *      ArrowDown / ArrowLeft/ArrowUp move the scrub index (clamped, no wrap); Home/End jump to
 *      first/last; Enter/Space selects the scrubbed bar. First arrow press enters the scrub at the
 *      first bar (Right) or the last bar (Left); nothing is read out before an interaction.
 *   7. Motion: one 120ms selection snap transition, declared inline on the selection group so the
 *      integrator owns no timing. prefers-reduced-motion: reduce removes the transition entirely
 *      (no movement at all, and no 0ms substitute); the 2px outline, the label and aria-selected
 *      survive. A matchMedia change listener re-applies that live. No animation loop of any kind.
 *   8. Deterministic: no Date.now / new Date / Math.random / performance.now / timers / rAF, no
 *      per-instance ids, fixed layer order - render(vm) twice yields byte-identical markup. The vm
 *      is never mutated; each render resets interaction state (selection lives in the store, not
 *      in the chart).
 *   9. The volume pane is a declared scale, not a default range: its label is the source maximum
 *      volume verbatim (— when no bar carries a finite v). Empty / degenerate vms still render the
 *      frame and say what is missing.
 *
 * DECLARED CHOICES / DEVIATIONS (all deliberate, all visible in the markup)
 *   a. Fixed viewBox coordinate system with preserveAspectRatio="none": the integrator sizes the
 *      box (width/height attributes give the intrinsic 960x392 ratio, so `height:auto` is exact),
 *      and pointer -> bar mapping stays a pure linear map with no letterbox offset.
 *   b. Numbers are rendered verbatim (String(value)); no locale digit grouping, so the visible
 *      readout provably matches the source bar ("values match source bar" is the SPEC acceptance
 *      criterion). Missing values render "-" with a reason, never 0.
 *   c. Structural classes + data-v2-* hooks only; colours come from CSS tokens (currentColor).
 *      Shape/state attributes are set inline where the contract fixes them (fill for hollow/filled
 *      bodies, stroke-width 1 vs 2 for hover vs selection).
 *   d. Base bounds render as source-verbatim hi/lo reference lines only. No % depth label exists:
 *      SPEC section 8 stops unified depth/base wording until 7.31% vs 6.8% is reconciled.
 *   e. The optional 2-4px selection "pixel burst" (SPEC 4.2 "may appear") is NOT implemented, so
 *      reduced-motion has exactly one motion to remove.
 *   f. RMV glyphs are not native-hover targets (pointer-events:none). The <title> stays the
 *      accessible name; the readout panel is the single reading path for a scrubbed date.
 *   g. An empty/degenerate vm still renders the frame with an honest note (empty, flat range,
 *      unplottable bars) - nothing is zero-filled, interpolated or substituted.
 * --------------------------------------------------------------------------------------------- */
(function (root, factory) {
  if (typeof module === "object" && module.exports) { module.exports = factory(); }
  else { root.DeskV2Chart = factory(); }
})(typeof globalThis !== "undefined" ? globalThis : (typeof self !== "undefined" ? self : this), function () {
  "use strict";

  var VERSION = "1.0.0";
  var ATTRIBUTION_ID = "attr-satmaps-desk-v2-chart-20260921-220";
  var STATE_WORD = { T: "tight", U: "ultra-tight" };

  var DEFAULTS = {
    width: 960, height: 392, padTop: 18, padLeft: 68, padRight: 16,
    volH: 44, volGap: 22, axisGap: 14, rmvGap: 28, rmvPad: 20, snapMs: 120, yTicks: 5
  };

  /* ---------------------------------------------------------------- helpers */

  function numOr(v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; }
  function r2(v) { return Math.round(v * 100) / 100; }
  /* deterministic coordinate string (never exponential, never -0) */
  function n2(v) { var x = r2(v); return String(x === 0 ? 0 : x); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return c === "&" ? "&amp;" : c === "<" ? "&lt;" : c === ">" ? "&gt;" : c === '"' ? "&quot;" : "&#39;";
    });
  }
  function att(name, v) { return (v === null || v === undefined || v === "") ? "" : " " + name + '="' + esc(v) + '"'; }
  function isNum(v) { return typeof v === "number" && isFinite(v); }
  function fmt(v) { return isNum(v) ? String(v) : (v === null || v === undefined ? "\u2014" : String(v)); }
  function hasOHLC(b) { return !!b && isNum(b.o) && isNum(b.h) && isNum(b.l) && isNum(b.c); }
  function dateOf(b) { return (b && b.t !== null && b.t !== undefined) ? String(b.t) : null; }

  function layoutFor(options) {
    var o = options || {};
    var w = numOr(o.width, DEFAULTS.width);
    var h = numOr(o.height, DEFAULTS.height);
    var padLeft = numOr(o.padLeft, DEFAULTS.padLeft);
    var padRight = numOr(o.padRight, DEFAULTS.padRight);
    var padTop = numOr(o.padTop, DEFAULTS.padTop);
    var volH = numOr(o.volH, DEFAULTS.volH);
    var volGap = numOr(o.volGap, DEFAULTS.volGap);
    var axisGap = numOr(o.axisGap, DEFAULTS.axisGap);
    var rmvGap = numOr(o.rmvGap, DEFAULTS.rmvGap);
    var rmvPad = numOr(o.rmvPad, DEFAULTS.rmvPad);
    var rmvY = h - rmvPad;
    var axisY = rmvY - rmvGap;
    var volBot = axisY - axisGap;
    var volTop = volBot - volH;
    var priceBot = volTop - volGap;
    return {
      w: w, h: h, plotX: padLeft, plotY: padTop, plotW: w - padLeft - padRight, plotH: priceBot - padTop,
      priceBot: priceBot, volTop: volTop, volBot: volBot, volH: volH, axisY: axisY, rmvY: rmvY,
      snapMs: numOr(o.snapMs, DEFAULTS.snapMs), yTicks: Math.max(2, Math.round(numOr(o.yTicks, DEFAULTS.yTicks)))
    };
  }

  function prefersReduce(win, options) {
    if (options && typeof options.reducedMotion === "boolean") return options.reducedMotion;
    try {
      if (win && typeof win.matchMedia === "function") return !!win.matchMedia("(prefers-reduced-motion: reduce)").matches;
    } catch (e) { /* no matchMedia (non-browser host): motion allowed */ }
    return false;
  }

  /* ------------------------------------------------------------- the model */
  /* Pure: vm -> geometry + refusals + notices. Never mutates vm. */
  function buildModel(vm, L) {
    var v = vm || {};
    var bars = Array.isArray(v.bars) ? v.bars : [];
    var overlays = Array.isArray(v.overlays) ? v.overlays : [];
    var rmvTags = Array.isArray(v.rmvTags) ? v.rmvTags : [];
    var baseBounds = (v.baseBounds && isNum(v.baseBounds.hi) && isNum(v.baseBounds.lo)) ? v.baseBounds : null;
    var readoutFormat = v.readoutFormat === null || v.readoutFormat === undefined ? "OHLCV" : String(v.readoutFormat);
    var n = bars.length;
    var refusals = [], notices = [];

    var dateIndex = {}, dateCount = {}, duplicateDates = {}, i, b, t;

    if (n === 0) notices.push({ code: "bars.empty", text: "no bars supplied for this session - nothing is plotted (no zero-fill, no nearest-session substitution)" });

    var unplottable = 0;
    for (i = 0; i < n; i++) {
      b = bars[i];
      if (!b || typeof b !== "object") { unplottable++; continue; }
      t = dateOf(b);
      if (t !== null) {
        dateCount[t] = (dateCount[t] || 0) + 1;
        if (!Object.prototype.hasOwnProperty.call(dateIndex, t)) dateIndex[t] = i;
      }
      if (!hasOHLC(b)) unplottable++;
    }
    var duplicateCount = 0;
    for (t in dateCount) {
      if (Object.prototype.hasOwnProperty.call(dateCount, t) && dateCount[t] > 1) { duplicateDates[t] = dateCount[t]; duplicateCount += dateCount[t]; }
    }
    if (duplicateCount) {
      var sh = Object.keys(duplicateDates).sort().map(function (d) { return d + " x" + duplicateDates[d]; }).join(", ");
      notices.push({
        code: "bars.duplicate-session",
        text: duplicateCount + " rows share a session already present (" + sh + "); every row is rendered as supplied - no dedupe, no zero-fill"
      });
    }
    if (unplottable) notices.push({ code: "bars.missing-values", text: unplottable + " bar(s) lack a finite o/h/l/c - not plotted and not interpolated (counted here, never zero-filled)" });
    if (readoutFormat !== "OHLCV") notices.push({ code: "readout.undeclared-format", text: 'readoutFormat "' + readoutFormat + '" is not a declared format; the readout renders OHLCV source-verbatim' });

    /* price domain: source highs/lows plus any finite overlay point (rendering scale, not analytics) */
    var hi = -Infinity, lo = Infinity;
    for (i = 0; i < n; i++) {
      b = bars[i];
      if (hasOHLC(b)) { if (b.h > hi) hi = b.h; if (b.l < lo) lo = b.l; }
    }
    var ovPrepared = [];
    var avwapSeen = null;
    for (i = 0; i < overlays.length; i++) {
      var ov = overlays[i] || {};
      var kind = ov.kind === undefined || ov.kind === null ? null : String(ov.kind);
      if (kind !== "ma" && kind !== "avwap") {
        refusals.push({ code: "overlay.unknown-kind", id: ov.id === undefined ? null : ov.id, reason: 'overlay kind "' + kind + '" is not declared (ma|avwap) - nothing rendered for it' });
        continue;
      }
      if (kind === "avwap") {
        if (avwapSeen !== null) {
          refusals.push({
            code: "avwap.limit", id: ov.id === undefined ? null : ov.id,
            reason: "AVWAP refused: " + countAvwap(overlays) + " avwap overlays supplied, maximum is 1 - rendered "
              + JSON.stringify(avwapSeen) + " (first in source order), refused " + JSON.stringify(ov.id === undefined ? null : ov.id)
              + ". No second AVWAP is drawn."
          });
          continue;
        }
        avwapSeen = ov.id === undefined ? null : ov.id;
      }
      var pts = Array.isArray(ov.points) ? ov.points : [];
      var placed = [], unresolved = 0;
      for (var k = 0; k < pts.length; k++) {
        var p = pts[k] || {};
        var pt = p.t === null || p.t === undefined ? null : String(p.t);
        if (pt === null || !Object.prototype.hasOwnProperty.call(dateIndex, pt) || !isNum(p.v)) { unresolved++; continue; }
        placed.push({ i: dateIndex[pt], v: p.v });
        if (p.v > hi) hi = p.v;
        if (p.v < lo) lo = p.v;
      }
      if (placed.length < 2) {
        refusals.push({
          code: "overlay.unresolved-points", id: ov.id === undefined ? null : ov.id,
          reason: (placed.length + " of " + pts.length + " points map to session bars and no interpolation is allowed - nothing rendered for this overlay")
        });
        continue;
      }
      if (unresolved) notices.push({ code: "overlay.unresolved-points", text: ov.id + ": " + unresolved + " of " + pts.length + " points are outside this session's bars; skipped, never interpolated" });
      ovPrepared.push({
        kind: kind, id: ov.id === undefined ? null : ov.id, label: ov.label === undefined ? null : ov.label,
        provenance: ov.provenance === undefined ? null : ov.provenance, placed: placed
      });
    }
    if (!isFinite(hi) || !isFinite(lo)) { hi = 1; lo = 0; }
    var flatRange = !((hi - lo) > 0);
    if (flatRange && n > 0 && !unplottable) notices.push({ code: "range.flat", text: "session range is a single value (" + fmt(lo) + "); the chart renders it neutrally on one row rather than dividing by zero" });

    var slot = L.plotW / Math.max(1, n);
    var maxV = 0;
    for (i = 0; i < n; i++) { if (bars[i] && isNum(bars[i].v) && bars[i].v > maxV) maxV = bars[i].v; }

    function slotLeft(idx) { return L.plotX + idx * slot; }
    function slotX(idx) { return slotLeft(idx) + slot / 2; }
    function yOf(val) { return flatRange ? (L.plotY + L.plotH / 2) : (L.plotY + L.plotH * (hi - val) / (hi - lo)); }
    function clampY(y) { return Math.max(L.plotY + 1, Math.min(L.plotY + L.plotH - 1, y)); }

    var bodyW = Math.max(2, Math.min(14, slot * 0.62));
    var ticks = [];
    for (i = 0; i < L.yTicks; i++) {
      var f = L.yTicks === 1 ? 0 : i / (L.yTicks - 1);
      var val = lo + (hi - lo) * f;
      ticks.push({ v: val, y: yOf(val), label: n2(val) });
    }

    var baseLines = null, baseClamped = false;
    if (baseBounds) {
      var hy = clampY(yOf(baseBounds.hi)), ly = clampY(yOf(baseBounds.lo));
      if (hy !== r2(yOf(baseBounds.hi)) || ly !== r2(yOf(baseBounds.lo))) baseClamped = true;
      baseLines = { hi: { v: baseBounds.hi, y: hy }, lo: { v: baseBounds.lo, y: ly } };
    }
    if (baseClamped) notices.push({ code: "base.clamped", text: "a base bound sits outside the session price range and is drawn at the plot edge - the value label stays source-verbatim" });

    var rmvPrepared = [];
    var unplacedRmv = [];
    for (i = 0; i < rmvTags.length; i++) {
      var tag = rmvTags[i] || {};
      var st = tag.state === undefined || tag.state === null ? null : String(tag.state);
      var tt = tag.t === null || tag.t === undefined ? null : String(tag.t);
      var row = { t: tt, state: st, v: tag.v };
      if (tt !== null && Object.prototype.hasOwnProperty.call(dateIndex, tt)) {
        row.index = dateIndex[tt];
        rmvPrepared.push(row);
      } else {
        row.unplaced = true;
        unplacedRmv.push(row);
      }
    }
    if (unplacedRmv.length) {
      notices.push({
        code: "rmv.unplaced",
        text: unplacedRmv.length + " RMV tag(s) name a date outside this session's bars (" +
          unplacedRmv.map(function (r) { return r.t === null ? "no date" : r.t; }).join(", ") + "); listed without a plot position rather than guessed"
      });
    }

    return {
      L: L, w: L.w, h: L.h, vbW: L.w, plotX: L.plotX, symbol: v.symbol === undefined || v.symbol === null ? "" : String(v.symbol),
      session: v.session === undefined || v.session === null ? "" : String(v.session),
      bars: bars, n: n, slot: slot, slotLeft: slotLeft, slotX: slotX, yOf: yOf, clampY: clampY,
      bodyW: bodyW, ticks: ticks, hi: hi, lo: lo, flatRange: flatRange, maxV: maxV,
      dateIndex: dateIndex, duplicateDates: duplicateDates, overlays: ovPrepared, refusals: refusals,
      notices: notices, baseBounds: baseBounds, baseLines: baseLines, baseClamped: baseClamped,
      rmvPlaced: rmvPrepared, rmvUnplaced: unplacedRmv, readoutFormat: readoutFormat, unplottable: unplottable
    };
  }

  function countAvwap(overlays) {
    var c = 0;
    for (var i = 0; i < overlays.length; i++) {
      var o = overlays[i] || {};
      if (o.kind !== undefined && o.kind !== null && String(o.kind) === "avwap") c++;
    }
    return c;
  }

  /* ------------------------------------------------------------- the markup */

  function candleTitle(b) {
    if (!b || typeof b !== "object") return "bar unavailable (no object supplied)";
    return fmt(b.t) + " - O " + fmt(b.o) + " - H " + fmt(b.h) + " - L " + fmt(b.l) + " - C " + fmt(b.c) + " - V " + fmt(b.v);
  }

  function gridMarkup(m) {
    var L = m.L, s = '<g class="dv2-chart-layer dv2-chart-grid" data-v2-part="grid">';
    s += '<rect class="dv2-chart-frame" data-v2-part="frame" x="' + n2(L.plotX) + '" y="' + n2(L.plotY)
      + '" width="' + n2(L.plotW) + '" height="' + n2(L.plotH) + '" fill="none" stroke="currentColor" stroke-width="1"></rect>';
    for (var i = 0; i < m.ticks.length; i++) {
      var tk = m.ticks[i];
      s += '<g class="dv2-chart-tick" data-v2-part="tick" data-i="' + i + '">';
      s += '<line class="dv2-chart-gridline" x1="' + n2(L.plotX) + '" x2="' + n2(L.plotX + L.plotW) + '" y1="' + n2(tk.y)
        + '" y2="' + n2(tk.y) + '" stroke="currentColor" stroke-width="1"></line>';
      s += '<text class="dv2-chart-ylabel" data-v2-part="ylabel" x="' + n2(L.plotX - 8) + '" y="' + n2(tk.y + 5)
        + '" text-anchor="end">' + esc(tk.label) + '</text></g>';
    }
    var marks = m.n ? [0, Math.floor((m.n - 1) / 2), m.n - 1] : [];
    var seen = {};
    var names = ["first", "mid", "last"];
    for (var k = 0; k < marks.length; k++) {
      var idx = marks[k];
      if (seen[idx]) continue;
      seen[idx] = true;
      var b = m.bars[idx];
      s += '<text class="dv2-chart-xlabel" data-v2-part="xlabel" data-v2-x="' + names[k] + '" x="' + n2(m.slotX(idx))
        + '" y="' + n2(L.axisY) + '" text-anchor="middle">' + esc(dateOf(b) === null ? "\u2014" : dateOf(b)) + '</text>';
    }
    return s + '</g>';
  }

  function volumeMarkup(m) {
    var L = m.L, s = '<g class="dv2-chart-layer dv2-chart-volume" data-v2-part="volume">';
    s += '<line class="dv2-chart-volaxis" data-v2-part="volaxis" x1="' + n2(L.plotX) + '" x2="' + n2(L.plotX + L.plotW)
      + '" y1="' + n2(L.volBot) + '" y2="' + n2(L.volBot) + '" stroke="currentColor" stroke-width="1"></line>';
    /* volume scale is declared from the source values themselves (max observed), never a default range */
    s += '<text class="dv2-chart-volscale" data-v2-part="volscale" x="' + n2(L.plotX - 8) + '" y="' + n2(L.volTop + 10)
      + '" text-anchor="end">' + esc(m.maxV > 0 ? String(m.maxV) : "\u2014") + '</text>';
    for (var i = 0; i < m.n; i++) {
      var b = m.bars[i];
      if (!b || !isNum(b.v) || m.maxV <= 0) continue;
      var hgt = L.volH * (b.v / m.maxV);
      if (!(hgt > 0)) hgt = 0.5;
      var up = hasOHLC(b) ? Number(b.c) >= Number(b.o) : true;
      s += '<rect class="dv2-chart-vol ' + (up ? "dv2-vol-up" : "dv2-vol-down") + '" data-v2-part="vol" data-i="' + i
        + '" x="' + n2(m.slotX(i) - m.bodyW / 2) + '" y="' + n2(L.volBot - hgt) + '" width="' + n2(m.bodyW)
        + '" height="' + n2(hgt) + '" fill="currentColor" opacity="0.35"></rect>';
    }
    return s + '</g>';
  }

  function candlesMarkup(m) {
    var s = '<g class="dv2-chart-layer dv2-chart-candles" data-v2-part="candles">';
    for (var i = 0; i < m.n; i++) {
      var b = m.bars[i];
      var t = dateOf(b);
      var dup = (t !== null && Object.prototype.hasOwnProperty.call(m.duplicateDates, t)) ? "1" : null;
      if (!hasOHLC(b)) {
        s += '<g class="dv2-chart-candle dv2-candle-missing" data-v2-part="candle" data-i="' + i + '" data-v2-bar="' + i
          + att("data-t", t) + att("data-v2-missing", "1") + att("data-v2-duplicate", dup) + '><title>'
          + esc(candleTitle(b)) + ' - not plotted (incomplete source values; never zero-filled)</title></g>';
        continue;
      }
      var up = Number(b.c) >= Number(b.o);
      var cx = m.slotX(i);
      var yO = m.yOf(Number(b.o)), yC = m.yOf(Number(b.c));
      var top = Math.min(yO, yC), bh = Math.max(1, Math.abs(yC - yO));
      s += '<g class="dv2-chart-candle ' + (up ? "dv2-candle-up" : "dv2-candle-down") + '" data-v2-part="candle" data-i="' + i
        + '" data-v2-bar="' + i + att("data-t", t) + att("data-v2-duplicate", dup) + '>';
      s += '<title>' + esc(candleTitle(b)) + (dup ? " - duplicate-session row rendered as supplied" : "") + '</title>';
      s += '<line class="dv2-chart-wick" data-v2-part="wick" x1="' + n2(cx) + '" x2="' + n2(cx) + '" y1="' + n2(m.yOf(Number(b.h)))
        + '" y2="' + n2(m.yOf(Number(b.l))) + '" stroke="currentColor" stroke-width="1"></line>';
      s += '<rect class="dv2-chart-body ' + (up ? "dv2-candle-up" : "dv2-candle-down") + '" data-v2-part="body" data-i="' + i
        + '" x="' + n2(cx - m.bodyW / 2) + '" y="' + n2(top) + '" width="' + n2(m.bodyW) + '" height="' + n2(bh)
        + '" fill="' + (up ? "none" : "currentColor") + '" stroke="currentColor" stroke-width="1"></rect>';
      s += '</g>';
    }
    return s + '</g>';
  }

  function overlaysMarkup(m) {
    var s = '<g class="dv2-chart-layer dv2-chart-overlays" data-v2-part="overlays">';
    for (var i = 0; i < m.overlays.length; i++) {
      var ov = m.overlays[i];
      var d = "";
      for (var k = 0; k < ov.placed.length; k++) {
        var p = ov.placed[k];
        d += (k === 0 ? "M" : "L") + n2(m.slotX(p.i)) + "," + n2(m.yOf(p.v));
      }
      var last = ov.placed[ov.placed.length - 1];
      var label = (ov.label === null || ov.label === "") ? (ov.kind + " " + ov.id) : ov.label;
      var text = label + " \u00b7 " + (ov.provenance === null || ov.provenance === "" ? "provenance \u2014" : ov.provenance);
      var isAvwap = ov.kind === "avwap" ? "1" : "0";
      s += '<g class="dv2-chart-overlay dv2-overlay-' + esc(ov.kind) + '" data-v2-overlay="' + esc(ov.kind) + '" data-v2-avwap="' + isAvwap
        + '" data-id="' + esc(ov.id) + '">';
      s += '<title>' + esc(text) + '</title>';
      s += '<path class="dv2-chart-ov-line" data-v2-part="ov-line" d="' + d + '" fill="none" stroke="currentColor" stroke-width="1"></path>';
      s += '<text class="dv2-chart-ov-label" data-v2-part="ov-label" x="' + n2(m.slotX(last.i) + 6) + '" y="' + n2(m.yOf(last.v) - 6)
        + '">' + esc(text) + '</text>';
      s += '</g>';
    }
    for (var r = 0; r < m.refusals.length; r++) {
      var rf = m.refusals[r];
      if (rf.code !== "avwap.limit") continue;
      s += '<g class="dv2-chart-overlay dv2-chart-overlay-refused" data-v2-avwap-refused="1" data-id="' + esc(rf.id)
        + '" data-v2-refused-reason="' + esc(rf.reason) + '">';
      s += '<title>' + esc(rf.reason) + '</title>';
      s += '</g>';
    }
    return s + '</g>';
  }

  function rmvMarkup(m) {
    /* display-only: no shape of any kind may cover the plot for RMV (asserted by the suite) */
    var s = '<g class="dv2-chart-layer dv2-chart-rmv" data-v2-part="rmv" pointer-events="none">';
    function tag(row, x, y) {
      var st = row.state === null || row.state === "" ? "\u2014" : row.state;
      var word = STATE_WORD[st] || ("state " + st + " (not a declared T/U state - shown verbatim)");
      var title = "RMV " + word + " (" + st + ") \u00b7 " + (row.t === null ? "no date" : row.t) + " \u00b7 v " + fmt(row.v)
        + " \u00b7 display only, never a trigger";
      return '<g class="dv2-chart-rmv-tag" data-v2-rmv-tag="1" data-v2-state="' + esc(st) + '"' + att("data-t", row.t)
        + ' data-v2-display-only="1"><title>' + esc(title) + '</title><text class="dv2-chart-rmv-glyph" data-v2-part="rmv-glyph" x="'
        + n2(x) + '" y="' + n2(y) + '" text-anchor="middle">' + esc(st) + '</text></g>';
    }
    for (var i = 0; i < m.rmvPlaced.length; i++) s += tag(m.rmvPlaced[i], m.slotX(m.rmvPlaced[i].index), m.L.rmvY);
    if (m.rmvUnplaced.length) {
      s += '<g class="dv2-chart-rmv-unplaced" data-v2-part="rmv-unplaced">';
      for (var k = 0; k < m.rmvUnplaced.length; k++) s += tag(m.rmvUnplaced[k], m.L.plotX + 6 + k * 14, m.L.rmvY);
      s += '</g>';
    }
    return s + '</g>';
  }

  function baseMarkup(m) {
    var L = m.L, s = '<g class="dv2-chart-layer dv2-chart-base" data-v2-part="base"';
    if (!m.baseBounds) {
      return s + ' data-v2-base="none"><text class="dv2-chart-base-note" data-v2-part="base-note" x="' + n2(L.plotX + 4)
        + '" y="' + n2(L.plotY + 16) + '">base bounds \u2014 not supplied (vm.baseBounds null); no base claim is made</text></g>';
    }
    s += ' data-v2-base="supplied"' + att("data-v2-clamped", m.baseClamped ? "1" : null) + '>';
    s += '<line class="dv2-chart-base-line dv2-base-hi" data-v2-base-line="hi" x1="' + n2(L.plotX) + '" x2="' + n2(L.plotX + L.plotW)
      + '" y1="' + n2(m.baseLines.hi.y) + '" y2="' + n2(m.baseLines.hi.y) + '" stroke="currentColor" stroke-width="1" stroke-dasharray="6 3"></line>';
    s += '<text class="dv2-chart-base-label" data-v2-base-label="hi" x="' + n2(L.plotX + 4) + '" y="' + n2(m.baseLines.hi.y - 4)
      + '">base hi ' + esc(fmt(m.baseLines.hi.v)) + '</text>';
    s += '<line class="dv2-chart-base-line dv2-base-lo" data-v2-base-line="lo" x1="' + n2(L.plotX) + '" x2="' + n2(L.plotX + L.plotW)
      + '" y1="' + n2(m.baseLines.lo.y) + '" y2="' + n2(m.baseLines.lo.y) + '" stroke="currentColor" stroke-width="1" stroke-dasharray="6 3"></line>';
    s += '<text class="dv2-chart-base-label" data-v2-base-label="lo" x="' + n2(L.plotX + 4) + '" y="' + n2(m.baseLines.lo.y + 14)
      + '">base lo ' + esc(fmt(m.baseLines.lo.v)) + '</text>';
    return s + '</g>';
  }

  function statesMarkup(m) {
    var L = m.L;
    var s = '<g class="dv2-chart-layer dv2-chart-cursor" data-v2-part="cursor-layer">';
    s += '<line class="dv2-chart-cursor" data-v2-part="cursor" data-v2-active="false" visibility="hidden" x1="'
      + n2(m.slotX(0)) + '" x2="' + n2(m.slotX(0)) + '" y1="' + n2(L.plotY) + '" y2="' + n2(L.volBot)
      + '" stroke="currentColor" stroke-width="1"></line></g>';

    s += '<g class="dv2-chart-hover" data-v2-part="hover" data-v2-active="false" data-v2-index="" visibility="hidden" transform="translate('
      + n2(m.slotLeft(0)) + ',0)"><rect class="dv2-chart-hover-outline" data-v2-role="hover" aria-selected="false" x="0" y="' + n2(L.plotY)
      + '" width="' + n2(m.slot) + '" height="' + n2(L.plotH) + '" fill="none" stroke="currentColor" stroke-width="1"></rect></g>';

    s += '<g class="dv2-chart-selection" data-v2-part="selection" data-v2-active="false" data-v2-index="" visibility="hidden" transform="translate('
      + n2(m.slotLeft(0)) + ',0)">';
    s += '<rect class="dv2-chart-selection-outline" data-v2-role="selection" aria-selected="false" x="0" y="' + n2(L.plotY)
      + '" width="' + n2(m.slot) + '" height="' + n2(L.plotH) + '" fill="none" stroke="currentColor" stroke-width="2"></rect>';
    s += '<text class="dv2-chart-selection-label" data-v2-part="selection-label" x="' + n2(m.slot / 2) + '" y="' + n2(L.plotY - 6)
      + '" text-anchor="middle"></text></g>';

    s += '<text class="dv2-chart-hint" data-v2-part="hint" x="' + n2(L.plotX) + '" y="' + n2(L.rmvY + 18)
      + '">pointer or \u2190 \u2192 scrub \u00b7 Home/End first/last \u00b7 Enter/Space select</text>';
    return s;
  }

  function notesMarkup(m) {
    var s = '<div class="dv2-chart-notes" data-v2-part="notes">';
    for (var i = 0; i < m.refusals.length; i++) s += note(m.refusals[i].code, m.refusals[i].reason);
    for (var k = 0; k < m.notices.length; k++) s += note(m.notices[k].code, m.notices[k].text);
    return s + '</div>';
  }
  function note(code, text) {
    return '<p class="dv2-chart-note" data-v2-note="' + esc(code) + '">' + esc(text) + '</p>';
  }

  function chartLabel(m) {
    return m.symbol + " price chart, session " + (m.session || "\u2014")
      + ". Arrow keys scrub bars; Home and End jump to the first and last bar; Enter selects the scrubbed bar.";
  }

  function idleReadout(m) {
    if (!m || m.n === 0) return "\u2014 \u00b7 no bars supplied for this session (nothing to read)";
    return "\u2014 \u00b7 point at the chart, or focus it and use \u2190 \u2192, to read a bar (Home/End first/last)";
  }

  function buildMarkup(m) {
    var s = "";
    s += '<div class="dv2-chart-head" data-v2-part="head">';
    s += '<span class="dv2-chart-symbol" data-v2-part="symbol">' + esc(m.symbol || "\u2014") + '</span>';
    s += '<span class="dv2-chart-session" data-v2-part="session">session ' + esc(m.session || "\u2014") + '</span>';
    s += '<span class="dv2-chart-readout" data-v2-part="readout" data-v2-index="" role="status" aria-live="polite">'
      + esc(idleReadout(m)) + '</span>';
    s += '</div>';
    s += '<svg class="dv2-chart-svg" data-v2-part="chart" role="group" tabindex="0" preserveAspectRatio="none"'
      + ' viewBox="0 0 ' + n2(m.w) + ' ' + n2(m.h) + '" width="' + n2(m.w) + '" height="' + n2(m.h) + '" aria-label="'
      + esc(chartLabel(m)) + '">';
    s += gridMarkup(m);
    s += baseMarkup(m);
    s += volumeMarkup(m);
    s += candlesMarkup(m);
    s += overlaysMarkup(m);
    s += rmvMarkup(m);
    s += statesMarkup(m);
    s += '</svg>';
    s += notesMarkup(m);
    return s;
  }

  /* ------------------------------------------------------------- instances */

  function create(container, options) {
    if (!container || typeof container.appendChild !== "function" || !container.ownerDocument) {
      throw new Error("DeskV2Chart.create(container, options): a container element is required");
    }
    var opts = options || {};
    var doc = container.ownerDocument;
    var win = doc.defaultView || null;
    var L = layoutFor(opts);
    var onReadout = typeof opts.onReadout === "function" ? opts.onReadout : null;

    var root = doc.createElement("div");
    root.className = "dv2-chart";
    root.setAttribute("data-v2-module", "chart");
    root.setAttribute("data-v2-version", VERSION);
    root.setAttribute("data-v2-part", "chart-root");

    var state = { model: null, hoverIndex: null, cursorIndex: null, selectedIndex: null, refusals: [] };
    var refs = {};
    var motion = prefersReduce(win, opts) ? "reduce" : "snap";
    var destroyed = false;
    var mql = null;

    var handle = {
      render: render,
      destroy: destroy,
      version: VERSION,
      attributionId: ATTRIBUTION_ID,
      layout: L,
      refusals: [],
      state: function () {
        return { hover: state.hoverIndex, cursor: state.cursorIndex, selected: state.selectedIndex, motion: motion, bars: state.model ? state.model.n : 0 };
      }
    };

    function render(vm) {
      if (destroyed) return handle;
      var model = buildModel(vm, L);
      state.model = model;
      state.hoverIndex = null;
      state.cursorIndex = null;
      state.selectedIndex = null;
      state.refusals = model.refusals;
      root.setAttribute("data-v2-symbol", model.symbol);
      root.setAttribute("data-v2-session", model.session);
      root.setAttribute("data-v2-bars", String(model.n));
      root.setAttribute("data-v2-avwap", String(model.overlays.filter(function (o) { return o.kind === "avwap"; }).length));
      root.setAttribute("data-v2-avwap-rule", "max-1");
      root.innerHTML = buildMarkup(model);
      refs = {
        svg: root.querySelector('[data-v2-part="chart"]'),
        readout: root.querySelector('[data-v2-part="readout"]'),
        hover: root.querySelector('[data-v2-part="hover"]'),
        hoverRect: root.querySelector('[data-v2-role="hover"]'),
        selection: root.querySelector('[data-v2-part="selection"]'),
        selRect: root.querySelector('[data-v2-role="selection"]'),
        selLabel: root.querySelector('[data-v2-part="selection-label"]'),
        cursor: root.querySelector('[data-v2-part="cursor"]')
      };
      handle.refusals = state.refusals;
      applyMotion();
      applyState();
      return handle;
    }

    function applyMotion() {
      root.setAttribute("data-v2-motion", motion === "reduce" ? "reduce" : "snap");
      if (!refs.selection) return;
      if (motion === "reduce") refs.selection.removeAttribute("style");
      else refs.selection.setAttribute("style", "transition:transform " + L.snapMs + "ms cubic-bezier(0.2,0,0,1)");
    }

    function readoutText() {
      var m = state.model;
      if (!m) return "\u2014";
      if (!m.n) return idleReadout(m);
      var i = state.cursorIndex;
      if (i === null) return idleReadout(m);
      var b = m.bars[i] || {};
      var t = dateOf(b);
      var parts = [t === null ? "\u2014" : t];
      parts.push("O " + fmt(b.o));
      parts.push("H " + fmt(b.h));
      parts.push("L " + fmt(b.l));
      parts.push("C " + fmt(b.c));
      parts.push("V " + fmt(b.v));
      parts.push("session " + (m.session || "\u2014"));
      parts.push("row " + (i + 1) + "/" + m.n);
      if (t !== null && Object.prototype.hasOwnProperty.call(m.duplicateDates, t)) parts.push("duplicate-session row");
      for (var k = 0; k < m.rmvPlaced.length; k++) {
        if (m.rmvPlaced[k].t === t) parts.push("RMV " + (STATE_WORD[m.rmvPlaced[k].state] || m.rmvPlaced[k].state) + " " + fmt(m.rmvPlaced[k].v));
      }
      return parts.join(" \u00b7 ");
    }

    function applyState() {
      var m = state.model;
      if (!m || !refs.svg) return;
      var hov = state.hoverIndex, cur = state.cursorIndex, sel = state.selectedIndex;

      if (refs.cursor) {
        refs.cursor.setAttribute("data-v2-active", cur === null ? "false" : "true");
        refs.cursor.setAttribute("visibility", cur === null ? "hidden" : "visible");
        if (cur !== null) {
          var cx = n2(m.slotX(cur));
          refs.cursor.setAttribute("x1", cx);
          refs.cursor.setAttribute("x2", cx);
        }
      }
      if (refs.hover) {
        var hi = hov === null ? 0 : hov;
        refs.hover.setAttribute("data-v2-active", hov === null ? "false" : "true");
        refs.hover.setAttribute("data-v2-index", hov === null ? "" : String(hov));
        refs.hover.setAttribute("visibility", hov === null ? "hidden" : "visible");
        refs.hover.setAttribute("transform", "translate(" + n2(m.slotLeft(hi)) + ",0)");
      }
      if (refs.selection) {
        var si = sel === null ? 0 : sel;
        refs.selection.setAttribute("data-v2-active", sel === null ? "false" : "true");
        refs.selection.setAttribute("data-v2-index", sel === null ? "" : String(sel));
        refs.selection.setAttribute("visibility", sel === null ? "hidden" : "visible");
        refs.selection.setAttribute("transform", "translate(" + n2(m.slotLeft(si)) + ",0)");
      }
      if (refs.selRect) refs.selRect.setAttribute("aria-selected", sel === null ? "false" : "true");
      if (refs.selLabel) {
        var sb = sel === null ? null : m.bars[sel];
        refs.selLabel.textContent = sel === null ? "" : (m.symbol + " " + (dateOf(sb) === null ? "\u2014" : dateOf(sb)) + " selected");
      }
      if (refs.readout) {
        refs.readout.textContent = readoutText();
        refs.readout.setAttribute("data-v2-index", cur === null ? "" : String(cur));
      }
      root.setAttribute("data-v2-state",
        sel !== null ? "selected" : (hov !== null ? "hover" : (cur !== null ? "scrub" : "idle")));
    }

    function emit(i) {
      if (!onReadout) return;
      var m = state.model;
      onReadout(i === null || !m ? null : m.bars[i]);
    }

    function pointerInsideChart(clientX, clientY) {
      if (!refs.svg || typeof refs.svg.getBoundingClientRect !== "function") return false;
      var r = refs.svg.getBoundingClientRect();
      if (!r || !r.width) return false;
      return clientX >= r.left && clientX <= r.right && clientY >= r.top && clientY <= r.bottom;
    }

    function indexAtClientX(clientX) {
      var m = state.model;
      if (!m || !m.n || !refs.svg || typeof refs.svg.getBoundingClientRect !== "function") return null;
      var r = refs.svg.getBoundingClientRect();
      if (!r || !r.width) return null;
      var vbX = (clientX - r.left) * (m.vbW / r.width);
      var i = Math.floor((vbX - m.plotX) / m.slot);
      if (i < 0) i = 0;
      if (i > m.n - 1) i = m.n - 1;
      return i;
    }

    function clearHover() {
      if (state.hoverIndex === null && state.cursorIndex === null) return;
      state.hoverIndex = null;
      state.cursorIndex = null;
      applyState();
      emit(null);
    }

    function onPointerMove(evt) {
      if (destroyed) return;
      /* honest scrub: only a pointer INSIDE the chart box reads a bar (the module never reads a bar
         from the head/notes chrome, and never from a clamp to the nearest edge outside the plot) */
      if (!pointerInsideChart(evt.clientX, evt.clientY)) return;
      var i = indexAtClientX(evt.clientX);
      if (i === null) return;
      if (i === state.hoverIndex && i === state.cursorIndex) return;
      state.hoverIndex = i;
      state.cursorIndex = i;
      applyState();
      emit(i);
    }

    function onPointerExit(evt) {
      if (destroyed) return;
      var svg = refs.svg;
      if (!svg) return;
      var rel = evt && evt.relatedTarget;
      if (rel && rel.nodeType === 1 && svg.contains(rel)) return;
      clearHover();
    }

    function activate(i) {
      if (destroyed || i === null || i === undefined) return;
      var moved = state.cursorIndex !== i;
      state.selectedIndex = i;
      state.cursorIndex = i;
      applyState();
      if (moved) emit(i);
    }

    function onClick(evt) {
      if (destroyed) return;
      var i = indexAtClientX(evt.clientX);
      if (i === null) return;
      activate(i);
    }

    function onKeyDown(evt) {
      if (destroyed) return;
      var m = state.model;
      if (!m || !m.n) return;
      var k = evt.key, cur = state.cursorIndex, next = null;
      if (k === "ArrowRight" || k === "ArrowDown") next = cur === null ? 0 : Math.min(m.n - 1, cur + 1);
      else if (k === "ArrowLeft" || k === "ArrowUp") next = cur === null ? m.n - 1 : Math.max(0, cur - 1);
      else if (k === "Home") next = 0;
      else if (k === "End") next = m.n - 1;
      else if (k === "Enter" || k === " " || k === "Spacebar") {
        if (evt.preventDefault) evt.preventDefault();
        if (cur !== null) activate(cur);
        return;
      } else return;
      if (evt.preventDefault) evt.preventDefault();
      if (next === cur) return;
      state.cursorIndex = next;
      state.hoverIndex = null; /* keyboard scrub never fakes a pointer hover */
      applyState();
      emit(next);
    }

    function onMotionChange() {
      if (destroyed) return;
      motion = mql.matches ? "reduce" : "snap";
      applyMotion();
    }

    root.addEventListener("pointermove", onPointerMove);
    root.addEventListener("mousemove", onPointerMove);
    root.addEventListener("pointerleave", onPointerExit, true);
    root.addEventListener("mouseleave", onPointerExit, true);
    root.addEventListener("pointerout", onPointerExit);
    root.addEventListener("mouseout", onPointerExit);
    root.addEventListener("click", onClick);
    root.addEventListener("keydown", onKeyDown);

    if (typeof opts.reducedMotion !== "boolean" && win && typeof win.matchMedia === "function") {
      try {
        mql = win.matchMedia("(prefers-reduced-motion: reduce)");
        if (mql && typeof mql.addEventListener === "function") mql.addEventListener("change", onMotionChange);
        else if (mql && typeof mql.addListener === "function") mql.addListener(onMotionChange);
      } catch (e) { mql = null; }
    }

    container.appendChild(root);

    function destroy() {
      if (destroyed) return;
      destroyed = true;
      root.removeEventListener("pointermove", onPointerMove);
      root.removeEventListener("mousemove", onPointerMove);
      root.removeEventListener("pointerleave", onPointerExit, true);
      root.removeEventListener("mouseleave", onPointerExit, true);
      root.removeEventListener("pointerout", onPointerExit);
      root.removeEventListener("mouseout", onPointerExit);
      root.removeEventListener("click", onClick);
      root.removeEventListener("keydown", onKeyDown);
      if (mql) {
        try {
          if (typeof mql.removeEventListener === "function") mql.removeEventListener("change", onMotionChange);
          else if (typeof mql.removeListener === "function") mql.removeListener(onMotionChange);
        } catch (e) { /* nothing to detach */ }
      }
      root.innerHTML = "";
      if (root.parentNode) root.parentNode.removeChild(root);
      refs = {};
      state.model = null;
    }

    return handle;
  }

  /* plot geometry lives on the model so pointer math never re-derives layout */

  return {
    create: create,
    VERSION: VERSION,
    attributionId: ATTRIBUTION_ID,
    LAYOUT: layoutFor({}),
    defaults: DEFAULTS
  };
});
