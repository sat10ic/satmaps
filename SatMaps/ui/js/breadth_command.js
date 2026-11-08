/* ui/js/breadth_command.js — V1 Breadth Command (breadth as a first-class screen).
 *
 * Implements BUILD_GUIDE_V1_REDESIGN_2026-09-22 §6.2 + §6.3 (spec: VISUAL_SIGNATURE S2):
 *   §6.1  the regime bands read `DATA.breadth.regimeSeries` — one entry per session,
 *         regime string where the snapshot store knows the session, null elsewhere
 *         (emitted by build_theme_matrix.py). Bands are drawn ONLY where the entry
 *         is non-null: a partial store shades a partial window and never invents a
 *         regime for a session nobody classified.
 *   §6.2  instruments, exactly:
 *         · Heartbeat (hero, full width, 180px): series.above50dma area, --accent
 *           line 1.5px + 12% fill, regime bands behind at 6% opacity
 *           (BULL #3fbf7f / CHOP #f2b84b / BEAR #f0616d), 50% dashed reference line.
 *         · Net breadth gauge: 180° gauge, needle on a `smooth` spring, the last 20
 *           sessions as faint ticks on the arc.
 *         · A/D river: advances up / declines down streamgraph around a centre line,
 *           last 60 sessions (window ENDS at the scrubbed session).
 *         · Participation ridgeline: above10/20/50/200dma as four stacked 40px
 *           ridgelines sharing the heartbeat's x.
 *         · NH − NL: diverging bars (highs up / lows down) with the net as a line.
 *         · Thrust lamps: up15in5 / down15in5 / up25in20 / down25in20 — lit when the
 *           displayed value >= its OWN 90th percentile over the full series (computed
 *           here, client-side); lighting = ONE 600ms bloom, then steady (no loop).
 *         · Stockbee ratios: ratio5 + ratio10 as two needles on one dial, 1.0 marked.
 *         · XP dial: series.xp + DATA.breadth.xp, large radial, needle on a spring,
 *           history arc of the last 60 sessions.
 *   §6.3  pointer-down + drag on the Heartbeat selects a session index; EVERY
 *         instrument renders that session's real values — needles spring to them,
 *         displayed numbers SNAP (never interpolate); a vertical cursor line + the
 *         date show on the Heartbeat; release returns to today; the pin icon keeps
 *         the scrubbed date.
 *
 * Motion rules this file must not break (guide §0.4): positions may animate, values
 * may not — every displayed number is `series[key][i]` formatted, written once per
 * index change, never a spring position. ONE global rAF loop (motion.js) drives the
 * springs; this file only coalesces paints, exactly like ui/js/heatmap.js and
 * ui/js/breadth_flow.js. prefers-reduced-motion: reduce snaps every needle
 * (motion.js) and one paint puts the new state on screen.
 *
 * Part B (design/DESIGN_UPLIFT_V1_2026-09-23.md §B; plan tasks P3-30…P3-34):
 *   B1  the XP dial reads its band thresholds from `DATA.breadth.xp.bands` (the
 *       builder emits them from manas_os/regime/snapshot.py:33-35). The local
 *       defaults below are a documented FALLBACK for a payload built before that
 *       key existed — never a silent hard-code: `xpBands()` reports which one is
 *       in use and the band chip carries it as `data-band-source`. Scale 0 →
 *       max(120, p99 of the series); the last 60 sessions stay as faint arc ticks;
 *       the needle rides the same `smooth` spring; hovering the dial prints that
 *       session's up45 · down45 · p10 · p20 from `series.xp_inputs`; `xp.suspect`
 *       renders `check inputs` instead of a band (§B0.4); the title drops
 *       `own-map replay` for `XP (MidSmallcap 400)`.
 *   B2  the McClellan oscillator — ONE implementation (`mcclellanRana`): ratio
 *       adjusted, rana = (adv − dec)/(adv + dec) × 1000 (null if either is null or
 *       the sum is 0), ema19 k=0.10 / ema39 k=0.05 each seeded with the first
 *       non-null rana, osc = ema19 − ema39, drawn from the 40th non-null session
 *       on. It is a DOM/SVG instrument on purpose: the §6.2 canvas set (7 canvases,
 *       one paint per instrument per frame) is exactly what the Phase-6 harness
 *       pins, so Part B instruments are additive. Area 35% above/below zero,
 *       1.5px --ink-1 line, dashed ±100 guides; the window ends at the scrubbed
 *       session and the number snaps (R4: values never animate).
 *   B3  the regime clock — a 180px ring, one DOM segment per session for the last
 *       60, coloured by `regimeSeries` (BULL/CHOP/BEAR, null grey + hatch), the
 *       regime word centred at 20px/700, the state sentence + the base-rate
 *       sentence under it (`too few sessions to judge` when baseRate.insufficient).
 *       The segments light clockwise over 600ms ONCE (CSS; static under reduced
 *       motion).
 *   B5  the 2×3 grid — heartbeat full width, then XP · Regime clock · McClellan,
 *       then A/D river · Participation · Thrust lamps; the remaining instruments
 *       (net-breadth gauge, NH−NL) stay reachable below. The grid itself lives in
 *       the `.bc-*` block appended at the end of ui/css/app.css.
 *
 * Loadable in plain Node (tools/breadth_command_test.cjs): every browser global is
 * guarded; motion comes from window.SatMapsMotion (browser) or a global
 * SatMapsMotion (Node). The API is exported through module.exports and attached to
 * window.SatMapsBreadthCommand (+ window.renderBreadthCommand) in a browser.
 */
(function () {
  "use strict";

  var win = (typeof window !== "undefined") ? window : null;
  var doc = (typeof document !== "undefined") ? document : null;

  function motionLib() {
    if (win && win.SatMapsMotion) return win.SatMapsMotion;
    if (typeof SatMapsMotion !== "undefined" && SatMapsMotion) return SatMapsMotion;
    return null;
  }
  function rafFn() {
    if (win && typeof win.requestAnimationFrame === "function") return win.requestAnimationFrame;
    if (typeof requestAnimationFrame === "function") return requestAnimationFrame;
    return null;
  }
  function nowFn() {
    if (typeof performance !== "undefined" && performance && typeof performance.now === "function") return performance.now();
    return Date.now();
  }

  function isNum(v) { return typeof v === "number" && isFinite(v); }
  function num(v) { return isNum(v) ? v : 0; }
  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function clean(v) { return (v === null || v === undefined || v === "") ? null : v; }

  // ── §6.2 constants (every number the guide fixes, in one place) ───────────
  var BAND_COLOUR = { BULL: "#3fbf7f", CHOP: "#f2b84b", BEAR: "#f0616d" };
  // Keep the §6.2/default 6% contract. DEC035 authorizes a separate 10% band
  // treatment only while rendering the signal/newsprint presentation.
  var BAND_ALPHA = 0.06;          // §6.2 regime bands behind the heartbeat
  var HEARTBEAT_H = 180;          // §6.2 hero height
  var LINE_W = 1.5;               // §6.2 --accent line
  var AREA_ALPHA = 0.12;          // §6.2 fill
  var REF_PCT = 50;               // §6.2 50% reference line, dashed
  var HB_DRAWIN_MS = 1800;        // S-14: E04 line draw-in, once per mount (reference: 1800ms linear)
  var HB_DOT_MS = 400;            // S-14: the leading dot fades in after the draw (reference: 400ms)
  var HB_DOT_R = 5;               // S-14: reference E04 glow-dot radius
  var HT_STEP = 6;                // S-14: halftone grid pitch (reference E11)
  var HT_ALPHA = 0.85;            // S-14: halftone dot alpha (reference E11)
  var GAUGE_TICKS = 20;           // §6.2 last 20 sessions as faint ticks
  var RIVER_N = 60;               // §6.2 last 60 sessions
  var RIDGE_H = 40;               // §6.2 four stacked ridgelines, 40px each
  var RIDGE_KEYS = ["above10dma", "above20dma", "above50dma", "above200dma"];
  var LAMP_KEYS = ["up15in5", "down15in5", "up25in20", "down25in20"];
  var LAMP_PCTL = 0.90;           // §6.2 lit iff value >= own p90
  var BLOOM_MS = 600;             // §6.2 one bloom, then steady
  var RATIO_KEYS = ["ratio5", "ratio10"];
  var RATIO_MARK = 1.0;           // §6.2 the 1.0 line marked
  var XP_HIST_N = 60;             // §6.2 history arc
  var GAUGE_FLOOR = 20;           // net-breadth gauge half-range floor
  // Stockbee ratio dial: FIXED domain 0 → 4, never auto-scaled to the series max
  // (a few days with a tiny denominator used to blow the auto-scale out to ~24,
  // pinning both needles near 0 and overlapping every tick label). A value above
  // the domain pins the needle at the end and gets a small "▶ <value>" marker
  // instead of stretching the dial.
  var RATIO_DIAL_MAX = 4;
  var RATIO_FLOOR = RATIO_DIAL_MAX;  // kept for API back-compat (ratioMax() below)
  var XP_FLOOR = 120;             // B1: the XP dial runs 0 → max(120, p99 of the series)
  var MCC_K19 = 0.10;             // B2: ema19 smoothing constant
  var MCC_K39 = 0.05;             // B2: ema39 smoothing constant
  var MCC_START = 40;             // B2: draw from the 40th non-null session on
  var MCC_WINDOW = 60;            // B2: the drawn window (last 60 sessions to the cursor)
  var MCC_GUIDE = 100;            // B2: dashed guides at ±100
  var MCC_AREA_ALPHA = 0.35;      // B2: --positive 35% above / --negative 35% below zero
  var MCC_LINE_W = 1.5;           // B2: the --ink-1 line
  var MCC_VB_W = 600;             // B2: SVG viewBox width (re-measured in layout())
  var MCC_VB_H = 170;             // B2: SVG viewBox height
  var CLOCK_N = 60;               // B3: one ring segment per session, last 60
  var CLOCK_SWEEP_MS = 600;       // B3: the first-paint light-up, once (CSS, see app.css)
  var XP_CAPTION = "How hard the market is pushing: counts of big up-days vs down-days plus how many stocks sit above their short averages.";
  var MCC_CAPTION = "Momentum of breadth: above 0 = advances gaining on declines; crossing 0 often marks a turn.";
  // B4: the sector participation strip — the payload's own 60-session window, one
  // row per sector. The heat scale is DATA, not a token (DESIGN_UPLIFT §B4):
  // #f0616d at 0% → #414554 at 50% → #3fbf7f at 100%. DOM by design — the
  // Phase-6 harness pins 7 canvases / 7 paints per frame, so no 8th canvas.
  var SECTOR_N = 60;              // B4: one column per session of the window
  var SECTOR_ROW_H = 16;          // B4: row height
  var SECTOR_SCALE = [
    { at: 0, rgb: [240, 97, 109] },     // #f0616d
    { at: 50, rgb: [65, 69, 84] },      // #414554
    { at: 100, rgb: [63, 191, 127] }    // #3fbf7f
  ];
  var SECTOR_CAPTION = "Which sectors are joining the move (green) or leaving it (red), over 60 sessions.";
  // B1 band thresholds — FALLBACK ONLY, used when the payload carries no
  // DATA.breadth.xp.bands. Doc source: design/DESIGN_UPLIFT_V1_2026-09-23.md §B1,
  // from manas_os/regime/snapshot.py:33-35 (LOW < 15 · BUILDING < 40 · STRONG < 100 ·
  // EXTREME ≥ 100). xpBands() reports which source is live; nothing here is silent.
  var XP_BANDS_DEFAULT = { low: 15, building: 40, strong: 100 };
  var SVG_NS = "http://www.w3.org/2000/svg";

  // Fallback palette — browser paints resolve semantic CSS tokens at each theme
  // transition; the defaults keep Node/headless renders deterministic.
  var ACCENT = "#4cc2ff", POSITIVE = "#3fbf7f", NEGATIVE = "#f0616d", CAUTION = "#f2b84b";
  var INK_1 = "#e6edf3", INK_2 = "#b4c0cc", INK_3 = "#8b98a6", INK_MUTED = "#6b7785";
  var BORDER = "#1f2833", TRACK = "#18202a", PANEL = "#0d131a";
  var paletteTheme = null;
  function cssToken(name, fallback) {
    if (!win || !doc || !doc.documentElement || typeof win.getComputedStyle !== "function") return fallback;
    var value = win.getComputedStyle(doc.documentElement).getPropertyValue(name);
    return value && value.trim() ? value.trim() : fallback;
  }
  function syncPalette() {
    var theme = (doc && doc.documentElement && doc.documentElement.getAttribute("data-theme")) || "";
    if (theme === paletteTheme) return;
    paletteTheme = theme;
    ACCENT = cssToken("--info", "#4cc2ff");
    POSITIVE = cssToken("--up", "#3fbf7f");
    NEGATIVE = cssToken("--down", "#f0616d");
    CAUTION = cssToken("--warn", "#f2b84b");
    INK_1 = cssToken("--ink-1", "#e6edf3");
    INK_2 = cssToken("--ink-2", "#b4c0cc");
    INK_3 = cssToken("--ink-3", "#8b98a6");
    INK_MUTED = cssToken("--ink-3", "#6b7785");
    BORDER = cssToken("--border", "#1f2833");
    TRACK = cssToken("--surface-2", "#18202a");
    PANEL = cssToken("--surface-1", "#0d131a");
  }
  function signalOn() {
    return !!(doc && doc.documentElement && doc.documentElement.getAttribute("data-theme") === "signal");
  }
  function labelFont(px) {
    var n = signalOn() ? Math.max(px, 11) : px;
    return n + "px system-ui, sans-serif";
  }

  // A.1: each instrument box names its own registry key, so a canvas-internal
  // label is covered by the nearest DOM control's title.
  var BOX_KEY = { gauge: "bc-gauge", river: "bc-dir", ridge: "bc-part", nhnl: "bc-nhnl", ratios: "bc-ratios", xp: "bc-xp" };

  var GAP = 10;                   // px between the three §6.2 columns
  var H = { gauge: 170, river: 150, ridge: RIDGE_H * 4 + 16, nhnl: 180, ratios: 180, xp: 180, heartbeat: 200, dma: 200 };

  // §6.2 displayed numbers: the payload rounds every float to 2 decimals, so the
  // display keeps 2 decimals for those keys and the shown string parses back to
  // the EXACT series value (Checkpoint F: "every displayed number at scrub index
  // i equals series[key][i]"). Counts are integers in the payload — shown as-is.
  var FMT_DP = { above10dma: 2, above20dma: 2, above50dma: 2, above200dma: 2,
                 netBreadth: 2, netNhNl: 2, ratio5: 2, ratio10: 2, xp: 2,
                 mcclellan: 2 };   // B2: the oscillator is derived here, printed to 2dp

  // A.1: instrument -> the KEY of its sentence in the ONE registry
  // (ui/js/copy.js). The sentences themselves live there, once, so the tape rows
  // and these readouts can never disagree about what "above 50d" means.
  var HELP = {
    above50dma: "tape-breadth50",
    above10dma: "bc-above10dma",
    above20dma: "tape-above20200",
    above200dma: "tape-above20200",
    netBreadth: "tape-netbreadth",
    ratio5: "bc-ratios",
    ratio10: "bc-ratios",
    newHighs: "bc-nhl",
    newLows: "bc-nhl",
    netNhNl: "tape-nhnnl",
    up15in5: "bc-lamp-up15in5",
    down15in5: "bc-lamp-down15in5",
    up25in20: "bc-lamp-up25in20",
    down25in20: "bc-lamp-down25in20",
    xp: "bc-xp"
  };
  function helpText(key, extra) { return copyText(HELP[key] || "bc-readout", extra); }

  // ── §6.2 pure helpers (all independently asserted by the harness) ─────────
  // pctile(values, q): the q-quantile of the NON-NULL values, linear interpolation
  // between closest ranks — the same definition the guide's "own 90th percentile
  // over the 253 sessions" needs, and one the harness re-implements. ONE
  // implementation, two named users: p90 (thrust lamps, §6.2) and p99 (B1's dial
  // scale, "0 → max(120, p99 of the series)").
  function pctile(values, q) {
    var v = [], i, x;
    for (i = 0; i < ((values && values.length) || 0); i++) {
      x = values[i];
      if (isNum(x)) v.push(x);
    }
    if (!v.length) return null;
    v.sort(function (a, b) { return a - b; });
    var idx = (v.length - 1) * num(q);
    var lo = Math.floor(idx), hi = Math.min(lo + 1, v.length - 1);
    return v[lo] + (v[hi] - v[lo]) * (idx - lo);
  }
  function p90(values) { return pctile(values, LAMP_PCTL); }
  function p99(values) { return pctile(values, 0.99); }

  // B1: band thresholds. The builder emits DATA.breadth.xp.bands (design/
  // DESIGN_UPLIFT_V1_2026-09-23.md §B1, from manas_os/regime/snapshot.py:33-35);
  // build_theme_matrix.py's xp_band_edges() writes them as {"LOW","BUILDING",
  // "STRONG","EXTREME"} and a lowercase {low,building,strong} shape is accepted
  // too. XP_BANDS_DEFAULT is the documented fallback and `source` says which is
  // live, so nothing here is ever a silent hard-code.
  function xpBands(breadth) {
    var raw = ((breadth || {}).xp || {}).bands;
    var out = { low: XP_BANDS_DEFAULT.low, building: XP_BANDS_DEFAULT.building,
                strong: XP_BANDS_DEFAULT.strong, source: "defaults" };
    if (raw && typeof raw === "object") {
      var got = 0;
      function pick() {
        for (var i = 0; i < arguments.length; i++) {
          var v = raw[arguments[i]];
          if (isNum(v)) { got++; return v; }
        }
        return null;
      }
      var lo = pick("low", "LOW"), bu = pick("building", "BUILDING"), st = pick("strong", "STRONG");
      if (lo !== null) out.low = lo;
      if (bu !== null) out.building = bu;
      if (st !== null) out.strong = st;
      out.source = (got === 3) ? "payload" : ((got > 0) ? "payload(partial)" : "defaults");
    }
    return out;
  }

  // B1/B3 display helpers — plain text, no locale surprises in Node or the browser.
  function withCommas(n) {
    if (!isNum(n)) return "—";
    var s = String(Math.round(n)), out = "", c = 0;
    for (var i = s.length - 1; i >= 0; i--) {
      out = s.charAt(i) + out;
      if (++c % 3 === 0 && i > 0 && s.charAt(i - 1) !== "-") out = "," + out;
    }
    return out;
  }
  // 41.2 and 0.412 both print as 41 (the design's sentences carry whole percents)
  function pctNum(v) { return isNum(v) ? Math.round(v <= 1 ? v * 100 : v) : null; }
  function pctText(v) { return isNum(v) ? (Math.round(v * 10) / 10) + "%" : "—"; }
  function cntText(v) { return isNum(v) ? String(Math.round(v)) : "—"; }
  function f2(x) { return Math.round(x * 100) / 100; }
  // date labels (defect fix, 2026-09-25: regime clock + heartbeat axis need
  // short human dates). Parses the payload's own "YYYY-MM-DD" strings only —
  // never a locale-dependent Date() parse, so it renders the same in Node,
  // the browser and the artifact.
  var MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function parseIsoDate(s) {
    if (!s || typeof s !== "string") return null;
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (!m) return null;
    return { y: +m[1], mo: +m[2], d: +m[3] };
  }
  function dateLabelDDMon(iso) {   // "12 Jul" — regime clock
    var p = parseIsoDate(iso);
    return p ? (p.d + " " + MONTH_ABBR[p.mo - 1]) : "—";
  }
  function dateLabelMonDD(iso) {   // "Sep 25" — heartbeat x-axis
    var p = parseIsoDate(iso);
    return p ? (MONTH_ABBR[p.mo - 1] + " " + p.d) : "—";
  }
  function lastNonNullIndex(values) {
    for (var i = ((values && values.length) || 0) - 1; i >= 0; i--) if (isNum(values[i])) return i;
    return -1;
  }
  function maxAbs(values) {
    var m = 0;
    for (var i = 0; i < ((values && values.length) || 0); i++) {
      var x = values[i];
      if (isNum(x) && Math.abs(x) > m) m = Math.abs(x);
    }
    return m;
  }
  function maxOf(values) {
    var m = null;
    for (var i = 0; i < ((values && values.length) || 0); i++) {
      var x = values[i];
      if (isNum(x) && (m === null || x > m)) m = x;
    }
    return m;
  }

  // §6.1: maximal runs of EQUAL non-null regime. Bands are drawn per segment, so
  // every drawn pixel column belongs to a session whose regime is known.
  function bandSegments(regimeSeries) {
    var out = [], run = null, i, n = (regimeSeries && regimeSeries.length) || 0;
    for (i = 0; i < n; i++) {
      var r = clean(regimeSeries[i]);
      var name = (r === null) ? null : String(r);
      if (name !== null && run && run.regime === name) { run.end = i; continue; }
      if (run) { out.push(run); run = null; }
      if (name !== null) run = { start: i, end: i, regime: name };
    }
    if (run) out.push(run);
    return out;
  }

  // §6.2: lamp state — the displayed value against that series' own p90 over the
  // WHOLE series (not the window), computed here rather than shipped in the payload.
  function lampState(series, key, index) {
    var arr = (series && series[key]) || [];
    var p = p90(arr);
    var i = (index === null || index === undefined) ? lastNonNullIndex(arr) : index;
    var raw = (i >= 0 && i < arr.length) ? arr[i] : null;
    var v = isNum(raw) ? raw : null;
    return { key: key, value: v, p90: p, lit: (v !== null && p !== null && v >= p), index: i };
  }

  // ── B2: the McClellan oscillator (ratio adjusted) — ONE implementation ────
  //   rana_t = (adv_t − dec_t) / (adv_t + dec_t) × 1000     (null if either input
  //            is null or the sum is 0)
  //   ema19  = EMA with k = 0.10 ; ema39 = EMA with k = 0.05 — each seeded with
  //            the FIRST non-null rana, so the pair starts together, never from 0
  //   osc_t  = ema19_t − ema39_t — drawn only from the 40th non-null session on
  //            (`firstDrawn`), because the two EMAs need that much history to
  //            separate. A null rana keeps the EMAs (they carry forward) but
  //            yields a null osc: a hole is a hole, never a zero.
  // design R5: the painter, the readout and tools/test_breadth_math.cjs all call
  // THIS function and nothing else.
  function mcclellanRana(adv, dec) {
    var A = adv || [], D = dec || [];
    var n = Math.max(A.length || 0, D.length || 0);
    var rana = new Array(n), ema19 = new Array(n), ema39 = new Array(n), osc = new Array(n);
    var i, a, d, seed = -1, seen = 0, firstDrawn = -1;
    for (i = 0; i < n; i++) {
      a = A[i]; d = D[i];
      osc[i] = null;                     // a hole is a hole: pre-seed and null sessions stay null
      if (!isNum(a) || !isNum(d) || (a + d) === 0) { rana[i] = null; continue; }
      rana[i] = ((a - d) / (a + d)) * 1000;
      if (seed < 0) seed = i;
    }
    if (seed < 0) return { rana: rana, ema19: ema19, ema39: ema39, osc: osc, firstDrawn: -1, seed: -1 };
    ema19[seed] = rana[seed];
    ema39[seed] = rana[seed];
    for (i = seed + 1; i < n; i++) {
      if (rana[i] === null) { ema19[i] = ema19[i - 1]; ema39[i] = ema39[i - 1]; continue; }
      ema19[i] = ema19[i - 1] + MCC_K19 * (rana[i] - ema19[i - 1]);
      ema39[i] = ema39[i - 1] + MCC_K39 * (rana[i] - ema39[i - 1]);
    }
    for (i = seed; i < n; i++) {
      if (rana[i] === null) { osc[i] = null; continue; }
      seen++;
      if (seen === MCC_START && firstDrawn < 0) firstDrawn = i;
      osc[i] = ema19[i] - ema39[i];
    }
    return { rana: rana, ema19: ema19, ema39: ema39, osc: osc, firstDrawn: firstDrawn, seed: seed };
  }
  function oscSeries(breadth) {
    var s = (breadth && breadth.series) || {};
    return mcclellanRana(s.advances || [], s.declines || []);
  }
  // B2 geometry: a symmetric scale around zero, never smaller than the ±100 guides
  // so the guides always sit inside the box. Pure — the harness and the probe can
  // re-derive every point from the returned strings.
  function mccGeometry(osc, from, to, W, H) {
    var mid = H / 2, half = H / 2 - 12, scale = MCC_GUIDE, i, j, v, pts = [];
    for (i = from; i <= to; i++) if (isNum(osc[i])) scale = Math.max(scale, Math.abs(osc[i]));
    for (j = from; j <= to; j++) {
      v = osc[j];
      if (!isNum(v)) continue;
      pts.push({ x: (to > from) ? ((j - from) / (to - from)) * W : W / 2,
                 y: mid - (v / scale) * half, v: v });
    }
    var dLine = "", dPos = "", dNeg = "";
    if (pts.length) {
      dLine = "M" + f2(pts[0].x) + "," + f2(pts[0].y);
      for (j = 1; j < pts.length; j++) dLine += "L" + f2(pts[j].x) + "," + f2(pts[j].y);
      dPos = "M" + f2(pts[0].x) + "," + f2(mid);
      for (j = 0; j < pts.length; j++) dPos += "L" + f2(pts[j].x) + "," + f2(mid - (Math.max(pts[j].v, 0) / scale) * half);
      dPos += "L" + f2(pts[pts.length - 1].x) + "," + f2(mid) + "Z";
      dNeg = "M" + f2(pts[0].x) + "," + f2(mid);
      for (j = 0; j < pts.length; j++) dNeg += "L" + f2(pts[j].x) + "," + f2(mid - (Math.min(pts[j].v, 0) / scale) * half);
      dNeg += "L" + f2(pts[pts.length - 1].x) + "," + f2(mid) + "Z";
    }
    return { dLine: dLine, dPos: dPos, dNeg: dNeg, scale: scale, mid: mid,
             guideY: (MCC_GUIDE / scale) * half, from: from, to: to, drawn: pts.length };
  }
  // the drawn window for a session index: from the 40th non-null session on, and
  // never more than the last MCC_WINDOW sessions up to the cursor. -1 = nothing to
  // draw yet (fewer than 40 non-null rana sessions in the payload).
  function mccWindow(firstDrawn, index) {
    if (!(firstDrawn >= 0) || !(index >= 0)) return -1;
    return Math.max(firstDrawn, index - MCC_WINDOW + 1);
  }

  // ── B3: the regime clock (pure model, harness- and probe-assertable) ──────
  // The regime/baseRate blocks live at DATA.regime / DATA.baseRate (top level, the
  // builder's contract), while this module is handed DATA.breadth — so resolve them
  // from the page payload when the host exposes it, and accept them explicitly for
  // a pure call. `breadth.regime` / `breadth.baseRate` win when a payload carries
  // them inline (older/newer builder shapes both work).
  function dataRoot() {
    if (win && win.DATA) return win.DATA;
    if (typeof DATA !== "undefined" && DATA) return DATA;
    return null;
  }
  function regimeInfo(breadth) {
    var b = breadth || {};
    if (b.regime && typeof b.regime === "object") return b.regime;
    var root = dataRoot();
    return (root && root.regime && typeof root.regime === "object") ? root.regime : {};
  }
  function baseRateInfo(breadth) {
    var b = breadth || {};
    if (b.baseRate && typeof b.baseRate === "object") return b.baseRate;
    var root = dataRoot();
    return (root && root.baseRate && typeof root.baseRate === "object") ? root.baseRate : {};
  }
  // One timeline cell per session for the last CLOCK_N sessions ENDING AT the
  // scrubbed session (the whole screen reads one date, §6.3), oldest at j=0,
  // newest (the scrubbed session itself) always at j=CLOCK_N-1. Colour comes
  // from regimeSeries; a null/missing session is grey + hatched, never invented.
  // `from` is deliberately allowed to go negative — early in the record there
  // are fewer than CLOCK_N sessions behind the cursor, and the padding that
  // represents "no session yet" belongs on the LEFT (oldest) side so the
  // scrubbed/current session always lands on the rightmost cell. (Defect fix,
  // 2026-09-25: the previous `Math.max(0, ...)` clamp pushed that padding to the
  // RIGHT instead, so the current session drifted away from the newest edge.)
  function regimeClockSegments(breadth, index) {
    var rs = (breadth && breadth.regimeSeries) || [];
    var dates = (breadth && breadth.dates) || [];
    var n = dates.length;
    var i = (index === null || index === undefined) ? n - 1 : clamp(Math.round(index), 0, Math.max(0, n - 1));
    var from = i - CLOCK_N + 1;
    var out = [], j, k;
    for (j = 0; j < CLOCK_N; j++) {
      k = from + j;
      out.push((k >= 0 && k <= i && k < rs.length) ? clean(rs[k]) : null);
    }
    return { segs: out, from: from, to: i };
  }
  function clockModel(breadth, index, ctx) {
    var b = breadth || {};
    var rs = b.regimeSeries || [];
    var dates = b.dates || [];
    var payload = (ctx && ctx.regime) || regimeInfo(b);
    var rate = (ctx && ctx.baseRate) || baseRateInfo(b);
    var n = dates.length;
    if (!n) return null;
    var i = (index === null || index === undefined) ? n - 1 : clamp(Math.round(index), 0, Math.max(0, n - 1));
    var seg = regimeClockSegments(b, i);
    var own = clean(rs[i]);
    var word = own || clean(payload.regime) || "—";
    var runStart = i, runLen = 1;
    if (own) {
      while (runStart > 0 && clean(rs[runStart - 1]) === own) runStart--;
      runLen = i - runStart + 1;
    }
    // on today, the payload's own count wins when it describes the same state
    if (i === n - 1 && isNum(payload.sessionsSinceFlip) && payload.sessionsSinceFlip > 0 && clean(payload.regime) === word) {
      runLen = Math.round(payload.sessionsSinceFlip);
      runStart = Math.max(0, i - runLen + 1);
    }
    var since = (i === n - 1 && clean(payload.flipSession)) ? String(payload.flipSession) : (dates[runStart] || "—");
    var line1 = word + " for " + runLen + (runLen === 1 ? " session" : " sessions") + " (since " + since + ")";
    return { index: i, segs: seg.segs, from: seg.from, word: word, runLen: runLen, runStart: runStart,
             since: since, line1: line1, line2: baseRateText(b, rate), substate: clean(payload.substate) };
  }
  // B3: the base-rate sentence. Numbers first (the design fixes the sentence);
  // `displayText` is only the fallback when the payload carries no rates.
  function baseRateText(breadth, rate) {
    var br = rate || baseRateInfo(breadth);
    if (br.insufficient) return "too few sessions to judge";
    var sw = pctNum(br.stateWinRate), bw = pctNum(br.baselineWinRate);
    if (sw === null || bw === null) return br.displayText ? String(br.displayText) : "—";
    var reported = br.displayText ? String(br.displayText) : ("State sample " + sw + "% (n=" + withCommas(br.stateCount) +
      "); baseline " + bw + "% (n=" + withCommas(br.baselineCount) + ").");
    return "EXPERIMENTAL HISTORICAL DESCRIPTION · NOT A VALIDATED EDGE. " + reported +
      " Source lookback window and net/cost basis are not supplied in this payload.";
  }

  // B1: the hover line — that session's up45 · down45 · p10 · p20 from xp_inputs.
  function xpInputAt(breadth, index) {
    var xi = ((breadth || {}).series || {}).xp_inputs || [];
    var v = (index >= 0 && index < xi.length) ? xi[index] : null;
    return (v && typeof v === "object") ? v : null;
  }
  function xpHoverText(breadth, index) {
    var dates = (breadth && breadth.dates) || [];
    var n = dates.length;
    var i = (index === null || index === undefined) ? n - 1 : clamp(Math.round(index), 0, Math.max(0, n - 1));
    var d = dates[i] || "—";
    var v = xpInputAt(breadth, i);
    if (!v) return d + " · up45 — · down45 — · p10 — · p20 —";
    return d + " · up45 " + cntText(v.up45_count) + " (" + pctText(v.up45) + ")" +
           " · down45 " + cntText(v.down45_count) + " (" + pctText(v.down45) + ")" +
           " · p10 " + pctText(v.p10) + " · p20 " + pctText(v.p20);
  }
  var XP_SURVIVOR_NOTE = "the constituent list is today's, so older sessions are approximate";

  // §6.2 displayed numbers: a fixed precision per key so the string parses back to
  // the exact payload value (the payload is already rounded to that precision).
  function fmt(key, v) {
    if (!isNum(v)) return "—";
    if (FMT_DP[key] !== undefined) {
      var s = v.toFixed(FMT_DP[key]);
      if (key.indexOf("dma") >= 0) s += "%";
      return s;
    }
    return String(Math.round(v));
  }
  function unFmt(text) {
    var m = String(text == null ? "" : text).replace(/[^0-9.\-]/g, "");
    if (!m || m === "-" || m === ".") return null;
    var v = Number(m);
    return isFinite(v) ? v : null;
  }

  // every displayed number, at one session index — the object the DOM is written
  // from and the object the harness compares against series[key][i]
  function numbers(breadth, index) {
    var s = (breadth && breadth.series) || {};
    var n = ((breadth && breadth.dates) || []).length;
    var i = (index === null || index === undefined) ? n - 1 : clamp(Math.round(index), 0, Math.max(0, n - 1));
    function at(k) { var a = s[k] || []; var v = a[i]; return isNum(v) ? v : null; }
    var out = { index: i };
    for (var j = 0; j < RIDGE_KEYS.length; j++) out[RIDGE_KEYS[j]] = at(RIDGE_KEYS[j]);
    out.above50dma = at("above50dma");
    out.netBreadth = at("netBreadth");
    out.advances = at("advances");
    out.declines = at("declines");
    out.newHighs = at("newHighs");
    out.newLows = at("newLows");
    out.netNhNl = at("netNhNl");
    out.ratio5 = at("ratio5");
    out.ratio10 = at("ratio10");
    out.xp = at("xp");
    // B2: the McClellan oscillator is derived from advances/declines by the ONE
    // implementation above — never a second formula, never a shipped copy.
    var mcc = oscSeries(breadth);
    out.mcclellan = (i >= 0 && i < mcc.osc.length && isNum(mcc.osc[i])) ? mcc.osc[i] : null;
    for (var k = 0; k < LAMP_KEYS.length; k++) out[LAMP_KEYS[k]] = at(LAMP_KEYS[k]);
    return out;
  }
  function readout(breadth, index) {
    var s = (breadth && breadth.series) || {};
    var dates = (breadth && breadth.dates) || [];
    var nums = numbers(breadth, index);
    var i = nums.index;
    var lamps = {};
    for (var j = 0; j < LAMP_KEYS.length; j++) lamps[LAMP_KEYS[j]] = lampState(s, LAMP_KEYS[j], i);
    var mcc = oscSeries(breadth);
    var mFrom = mccWindow(mcc.firstDrawn, i);
    return {
      index: i,
      date: dates[i] || null,
      heartbeat: nums.above50dma,
      gauge: nums.netBreadth,
      river: { advances: nums.advances, declines: nums.declines, from: Math.max(0, i - RIVER_N + 1), to: i },
      ridge: { above10dma: nums.above10dma, above20dma: nums.above20dma, above50dma: nums.above50dma, above200dma: nums.above200dma },
      nhnl: { newHighs: nums.newHighs, newLows: nums.newLows, netNhNl: nums.netNhNl },
      lamps: lamps,
      ratios: { ratio5: nums.ratio5, ratio10: nums.ratio10 },
      xp: nums.xp,
      // B2/B3: the two Part B instruments, at the same one date as everything else
      mcclellan: { value: nums.mcclellan, from: mFrom, to: i, firstDrawn: mcc.firstDrawn },
      regimeClock: clockModel(breadth, i),
      numbers: nums
    };
  }

  // ── needle target maths (degrees, canvas-independent; §6.2 dials) ─────────
  // net-breadth gauge: 180° gauge, ZERO AT 12 O'CLOCK. Degrees measured
  // clockwise from 12 o'clock: −90 = 9 o'clock (left, −max), 0 = up, +90 = right.
  function gaugeAngleDeg(value, max) {
    var m = num(max) || 1;
    return clamp((num(value) / m) * 90, -90, 90);
  }
  // Stockbee ratio dial: 0 at the left end, 180° at the right end, sweeping
  // through the upper semicircle (canvas angles increase clockwise on screen).
  function dialAngleDeg(value, max) {
    var m = num(max) || 1;
    return clamp((num(value) / m) * 180, 0, 180);
  }
  // XP dial: 270° sweep from the lower-left, clockwise. 0 = start, 270 = end.
  function xpAngleDeg(value, max) {
    var m = num(max) || 1;
    return clamp((num(value) / m) * 270, 0, 270);
  }
  function degToRad(deg) { return deg * Math.PI / 180; }
  // canvas angle for the 12-o'clock gauge. Canvas angles run clockwise from
  // 3 o'clock (0 rad) with +y DOWN, so 12 o'clock is −90° (−PI/2), not +90° —
  // the previous `degToRad(90 - angle)` put the needle at +90° (canvas DOWN),
  // which is why it rendered pointing under the hub instead of into the arc.
  // angle(0)=−PI/2 (up) · angle(+max)=0 (3 o'clock) · angle(−max)=−PI (9 o'clock).
  function gaugeRad(value, max) { return degToRad(gaugeAngleDeg(value, max) - 90); }
  // canvas angle for the left→right, upper-half dial: π → 3π/2 → 2π.
  function dialRad(value, max) { return degToRad(180 + dialAngleDeg(value, max)); }
  // canvas angle for the 270° dial (135° = lower-left, +270° = lower-right)
  function xpRad(value, max) { return degToRad(135 + xpAngleDeg(value, max)); }

  // The signal gauge is an instrument-count view, derived from the published
  // advances/declines arrays. The legacy gauge remains on netBreadth (%).
  function gaugeCountSeries(breadth) {
    var s = (breadth && breadth.series) || {}, adv = s.advances || [], dec = s.declines || [];
    var n = Math.max(adv.length, dec.length), out = new Array(n);
    for (var i = 0; i < n; i++) out[i] = isNum(adv[i]) && isNum(dec[i]) ? adv[i] - dec[i] : null;
    return out;
  }
  function gaugeMax(breadth, countMode) {
    var values = countMode ? gaugeCountSeries(breadth) : (((breadth || {}).series || {}).netBreadth || []);
    return Math.max(GAUGE_FLOOR, Math.ceil(maxAbs(values) / 10) * 10);
  }
  function gaugeValueAt(breadth, index, countMode) {
    var i = (index === null || index === undefined) ? ((breadth && breadth.dates || []).length - 1) : index;
    if (i < 0) return null;
    var s = (breadth && breadth.series) || {};
    if (!countMode) return isNum((s.netBreadth || [])[i]) ? s.netBreadth[i] : null;
    return isNum((s.advances || [])[i]) && isNum((s.declines || [])[i])
      ? s.advances[i] - s.declines[i] : null;
  }
  function countGaugeOn(inst) {
    return !!(inst && inst.opts && inst.opts.gaugeMode === "count");
  }
  function syncGaugeTarget(inst) {
    var countMode = countGaugeOn(inst);
    if (inst.gaugeCountMode === countMode) return;
    inst.gaugeCountMode = countMode;
    var value = gaugeValueAt(inst.breadth, inst.controller.activeIndex(), countMode);
    if (isNum(value)) inst.springs.gauge.set(value);
  }
  // Fixed domain (defect fix, 2026-09-25): the dial always runs 0 → RATIO_DIAL_MAX
  // regardless of the series' own max — see RATIO_DIAL_MAX above. `breadth` stays
  // a parameter (contract unchanged) even though it's unused now.
  function ratioMax(breadth) { return RATIO_DIAL_MAX; }
  // B1: the dial runs 0 → max(120, p99 of the series) — the floor keeps the LOW
  // band readable on a quiet year, the p99 keeps a hot year off the end-stop.
  function xpMax(breadth) {
    var p = p99(((breadth.series || {}).xp) || []);
    return Math.max(XP_FLOOR, (p === null) ? 0 : p);
  }

  // x mapping shared by the heartbeat, the ridgeline and the cursor (§6.2/§6.3):
  // every session owns ONE column of width w/n and the series is plotted at the
  // column's CENTRE. That is what lets a regime band cover a known session
  // exactly — including the last session, whose column ends on the canvas edge —
  // without ever bleeding into a null neighbour.
  function stepOf(n, w) { return (n > 0) ? (w / n) : w; }
  function xOf(i, n, w) { return (i + 0.5) * stepOf(n, w); }
  function colOf(i, n, w) { var s = stepOf(n, w); return { x0: i * s, x1: (i + 1) * s }; }
  function indexFromX(x, w, n) {
    if (!(n > 0) || !(w > 0)) return 0;
    return clamp(Math.floor(num(x) / (w / n)), 0, n - 1);
  }

  // ── §6.3 the scrub / pin state machine (pure, harness-asserted) ───────────
  function createController(breadth) {
    var dates = (breadth && breadth.dates) || [];
    var st = { index: null, dragging: false, pinned: false };   // index null = today
    var subs = [];
    function todayIndex() { return dates.length ? dates.length - 1 : null; }
    function clampIndex(i) {
      if (!dates.length) return null;
      return clamp(Math.round(num(i)), 0, dates.length - 1);
    }
    function notify() {
      for (var i = 0; i < subs.length; i++) { try { subs[i](ctl); } catch (e) {} }
    }
    var ctl = {
      today: todayIndex,
      index: function () { return st.index; },
      activeIndex: function () { return st.index === null ? todayIndex() : st.index; },
      isDragging: function () { return st.dragging; },
      isPinned: function () { return st.pinned; },
      date: function () { var i = ctl.activeIndex(); return (i === null) ? null : (dates[i] || null); },
      scrubbed: function () { return st.index !== null; },
      begin: function () { st.dragging = true; notify(); return ctl; },
      scrub: function (i) { st.index = clampIndex(i); notify(); return ctl; },
      // release: back to today unless the pin holds the scrubbed date
      end: function () {
        st.dragging = false;
        if (!st.pinned) st.index = null;
        notify();
        return ctl;
      },
      togglePin: function () {
        st.pinned = !st.pinned;
        if (!st.pinned && !st.dragging) st.index = null;
        notify();
        return ctl;
      },
      setPin: function (on) {
        st.pinned = !!on;
        if (!st.pinned && !st.dragging) st.index = null;
        notify();
        return ctl;
      },
      onChange: function (fn) { if (typeof fn === "function") subs.push(fn); return ctl; }
    };
    return ctl;
  }

  // ── DOM helpers ───────────────────────────────────────────────────────────
  // A.1 (hover micro-copy): attrs.key names the term in the ONE registry
  // (ui/js/copy.js, inlined before this file) — it stamps data-explain and the
  // registry's title on the element at creation. An explicit attrs.title wins, so
  // a value-bearing line keeps its own numbers and still carries the key.
  function copyText(key, extra) {
    try {
      if (win && win.SATMapsCopy && typeof win.SATMapsCopy.title === "function") return win.SATMapsCopy.title(key, extra);
    } catch (e) { /* no registry */ }
    return "";
  }
  function el(tag, cls, attrs) {
    var e = doc.createElement(tag);
    if (cls) e.className = cls;
    if (attrs && attrs.key) {
      var kt = copyText(attrs.key);
      if (kt) {
        e.setAttribute("data-explain", attrs.key);
        e.setAttribute("title", kt);
      }
    }
    if (attrs) {
      for (var k in attrs) {
        if (!attrs.hasOwnProperty(k)) continue;
        if (k === "text") e.textContent = attrs[k];
        else if (k === "title") e.title = attrs[k];
        else if (k === "aria") e.setAttribute("aria-label", attrs[k]);
        else e.setAttribute(k, attrs[k]);
      }
    }
    return e;
  }
  function setText(node, txt) { if (node && node.textContent !== txt) node.textContent = txt; }
  // B2: SVG nodes are built in the SVG namespace in a browser and fall back to
  // createElement in the Node harness. Every attribute goes through setAttribute —
  // className on an SVG element is read-only in a browser — and a `text` key sets
  // textContent (an SVG <text> renders its child text node, never an attribute).
  function svgNode(tag, attrs) {
    var e;
    try { e = doc.createElementNS ? doc.createElementNS(SVG_NS, tag) : doc.createElement(tag); }
    catch (err) { e = doc.createElement(tag); }
    if (attrs) {
      for (var k in attrs) {
        if (!attrs.hasOwnProperty(k)) continue;
        if (k === "text") e.textContent = attrs[k];
        else e.setAttribute(k, attrs[k]);
      }
    }
    return e;
  }

  // ── canvas plumbing ───────────────────────────────────────────────────────
  // Width comes from the canvas's OWN laid-out width (clientWidth) so any
  // padding/border on the wrapping boxes is honoured; height is set from the
  // module's constants (§6.2) and the CSS keeps it. style.width = 100% so the
  // canvas follows its container on resize instead of freezing at first layout.
  function sizeCanvas(canvas, w, h, dpr) {
    canvas.width = Math.max(1, Math.round(w * dpr));
    canvas.height = Math.max(1, Math.round(h * dpr));
    if (canvas.style) { canvas.style.width = "100%"; canvas.style.height = h + "px"; }
  }
  function fallbackWidth(inst, key) {
    var W = Math.max(320, Math.floor((inst.rootEl && inst.rootEl.clientWidth) || inst.container.clientWidth || 1200));
    if (key === "heartbeat" || key === "xp" || key === "ratios" || key === "nhnl" || key === "dma") return W;
    return Math.max(200, Math.floor((W - 2 * GAP) / 3));
  }
  function measureWidth(inst, key) {
    var cv = inst.canvases[key];
    if (!cv) return fallbackWidth(inst, key);
    // A canvas with no CSS width reports its intrinsic 300px — set the 100% rule
    // first so the clientWidth read below (which flushes layout) is the real
    // laid-out width, padding-safe and resize-safe.
    if (cv.style && cv.style.width !== "100%") cv.style.width = "100%";
    var cw = cv.clientWidth;
    return (cw && cw > 0) ? cw : fallbackWidth(inst, key);
  }
  function ctxOf(inst, key) {
    var cv = inst.canvases[key];
    if (!cv) return null;
    var c = inst.ctxs[key];
    if (!c) { c = cv.getContext("2d"); inst.ctxs[key] = c; }
    return c;
  }
  function smoothPath(ctx, pts) {
    if (!pts.length) return;
    ctx.moveTo(pts[0].x, pts[0].y);
    for (var i = 1; i < pts.length; i++) {
      var p0 = pts[i - 1], p1 = pts[i];
      var mx = (p0.x + p1.x) / 2, my = (p0.y + p1.y) / 2;
      ctx.quadraticCurveTo(p0.x, p0.y, mx, my);
    }
    var lastP = pts[pts.length - 1];
    ctx.lineTo(lastP.x, lastP.y);
  }

  // ── layout ────────────────────────────────────────────────────────────────
  function layout(inst) {
    var dpr = (win && win.devicePixelRatio) || 1;
    inst.geo = { meta: {} };
    for (var i = 0; i < INSTR_ORDER.length; i++) {
      var key = INSTR_ORDER[i];
      var h = (key === "heartbeat") ? HEARTBEAT_H : H[key];
      var w = measureWidth(inst, key);
      inst.geo.meta[key] = { w: w, h: h };
      var cv = inst.canvases[key];
      if (!cv) continue;
      sizeCanvas(cv, w, h, dpr);
      var ctx = ctxOf(inst, key);
      if (ctx && ctx.setTransform) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    inst.geo.W = inst.geo.meta.heartbeat.w;
    inst.geo.colW = inst.geo.meta.gauge.w;
    inst.w = inst.geo.W;
    inst.rootW = (inst.rootEl && inst.rootEl.clientWidth) || 0;
    // B2: the McClellan SVG is measured like a canvas — its viewBox is set to the
    // laid-out width so the drawing is 1:1 with CSS pixels (a stretched viewBox
    // would distort the stroke).
    var svg = inst.mccSvg;
    if (svg && svg.setAttribute) {
      var sw = (svg.clientWidth && svg.clientWidth > 0) ? svg.clientWidth : inst.geo.colW;
      inst.mccW = (sw && sw > 0) ? sw : MCC_VB_W;
      svg.setAttribute("viewBox", "0 0 " + Math.round(inst.mccW) + " " + MCC_VB_H);
    }
    return inst.geo;
  }

  // ── §6.2 painters ─────────────────────────────────────────────────────────
  function vizLib() {
    if (win && win.vz && typeof win.vz.halftoneCanvas === "function") return win.vz;
    if (typeof vz !== "undefined" && vz && typeof vz.halftoneCanvas === "function") return vz;
    return null;
  }

  // S-14 (§6.2 effects layer, reference E11): the heartbeat's area fill renders
  // as a halftone dot-screen — the brutalist signature — built once onto an
  // offscreen canvas and blitted by every repaint. No DOM (Node harness) or a
  // failed screen returns null and the flat 12% wash stays the fallback (the
  // §6.3 test pins that wash, so it is never weakened, only superseded on screen).
  function heartbeatScreen(inst, w, h, pts) {
    var vz = vizLib();
    if (!vz) return null;
    var key = Math.round(w) + "x" + Math.round(h) + "x" + pts.length;
    var cache = inst.hbScreen;
    if (cache && cache.key === key) return cache.cv;
    var ring = [{ x: pts[0].x, y: h }];
    for (var i = 0; i < pts.length; i++) ring.push({ x: pts[i].x, y: pts[i].y });
    ring.push({ x: pts[pts.length - 1].x, y: h });
    // reference E11: the dot radius follows the column's own value — 0.4+0.6·v
    var step = HT_STEP;
    var cols = Math.ceil(w / step) + 2;
    var colV = [];
    var j = 0;
    for (var c = 0; c < cols; c++) {
      var cx = c * step;
      while (j + 1 < pts.length && pts[j + 1].x < cx) j++;
      var a = pts[j], b2 = pts[j + 1] || pts[j];
      var f = (b2.x > a.x) ? Math.max(0, Math.min(1, (cx - a.x) / (b2.x - a.x))) : 0;
      var yc = a.y + (b2.y - a.y) * f;
      colV.push(Math.max(0, Math.min(1, (h - 3 - yc) / (h - 6))));
    }
    var cv = vz.halftoneCanvas(w, h, (win && win.devicePixelRatio) || 1, ring, {
      step: step,
      colour: ACCENT,
      alpha: HT_ALPHA,
      weight: function (x) {
        var ci = Math.floor(x / step);
        if (ci < 0) ci = 0;
        if (ci > cols - 1) ci = cols - 1;
        return 0.4 + 0.6 * colV[ci];
      }
    });
    inst.hbScreen = { key: key, cv: cv };     // cv may be null: the wash fallback stays
    return cv;
  }

  // S-14 draw-in (reference E04): the --accent heartbeat line draws left→right
  // once per mount, then its leading dot (the glow dot at the final point) fades
  // in and stays. Reduced motion, a hidden page and a context without clip()
  // all draw the complete line immediately and schedule no frame (E04's rule).
  function heartbeatReveal(inst, ctx) {
    var r = inst.hbReveal;
    if (!r) {
      var M = motionLib();
      var reduced = !!(M && M.prefersReducedMotion && M.prefersReducedMotion());
      var hidden = !!(doc && doc.hidden);
      var canClip = !!(ctx && ctx.save && ctx.rect && ctx.clip);
      r = inst.hbReveal = { t0: nowFn(), done: false, skip: reduced || hidden || !canClip, t: 0, dot: 0 };
    }
    if (r.skip) { r.t = 1; r.done = true; return r; }
    if (!r.done && doc && doc.hidden) { r.done = true; r.skip = true; r.t = 1; return r; }
    if (!r.done) {
      var t = (nowFn() - r.t0) / HB_DRAWIN_MS;
      if (t >= 1) { r.done = true; r.dotT0 = nowFn(); r.t = 1; }
      else r.t = t;
    }
    if (r.done) {
      if (r.dotT0 === undefined) r.dotT0 = nowFn() - HB_DOT_MS;
      var d = (nowFn() - r.dotT0) / HB_DOT_MS;
      r.dot = d >= 1 ? 1 : d;
    }
    return r;
  }

  function paintHeartbeat(inst, ctx) {
    var m = inst.geo.meta.heartbeat, w = m.w, h = m.h;
    var dates = inst.breadth.dates || [], n = dates.length;
    var s = inst.breadth.series || {};
    var series = s.above50dma || [];
    ctx.clearRect(0, 0, w, h);

    // (1) regime bands behind — ONLY where regimeSeries[i] != null (§6.1/§6.2).
    // A segment covers the exact column span of its known sessions, so no band
    // pixel ever belongs to a null session (and the last session is included).
    var segs = bandSegments(inst.breadth.regimeSeries);
    for (var si = 0; si < segs.length; si++) {
      var seg = segs[si];
      var c0 = colOf(seg.start, n, w), c1 = colOf(seg.end, n, w);
      ctx.fillStyle = BAND_COLOUR[seg.regime] || BAND_COLOUR.CHOP;
      ctx.globalAlpha = signalOn() ? 0.10 : BAND_ALPHA;
      ctx.fillRect(c0.x0, 0, Math.max(0, c1.x1 - c0.x0), h);
    }
    ctx.globalAlpha = 1;

    // (2) 50% reference line, dashed
    var y50 = h - (REF_PCT / 100) * (h - 6) - 3;
    ctx.strokeStyle = INK_MUTED;
    ctx.lineWidth = 1;
    if (ctx.setLineDash) ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(0, y50);
    ctx.lineTo(w, y50);
    ctx.stroke();
    if (ctx.setLineDash) ctx.setLineDash([]);
    ctx.fillStyle = INK_MUTED;
    ctx.font = labelFont(9);
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("50%", 3, y50 - 2);

    // (3) the area + the --accent line (1.5px) for % above 50 DMA.
    // S-14 (§6.2 effects layer): the area renders as the reference-E11 halftone
    // dot-screen (the flat 12% wash stays the no-DOM fallback), and the line
    // draws in left→right under an E04-style clip with a leading dot at the end.
    var pts = [];
    for (var i = 0; i < n; i++) {
      var v = series[i];
      if (!isNum(v)) continue;
      pts.push({ x: xOf(i, n, w), y: h - (v / 100) * (h - 6) - 3 });
    }
    if (pts.length > 1) {
      var rev = heartbeatReveal(inst, ctx);
      var headX = pts[0].x + (pts[pts.length - 1].x - pts[0].x) * rev.t;
      if (!rev.done) {
        // mid draw-in: only the part left of the head is visible
        ctx.save();
        ctx.beginPath();
        ctx.rect(-4, -4, Math.max(0.5, headX) + 4, h + 8);
        ctx.clip();
      }
      var screen = heartbeatScreen(inst, w, h, pts);
      if (screen) {
        ctx.globalAlpha = 1;
        ctx.drawImage(screen, 0, 0, w, h);
      } else {
        ctx.beginPath();
        ctx.moveTo(pts[0].x, h);
        for (var a = 0; a < pts.length; a++) ctx.lineTo(pts[a].x, pts[a].y);
        ctx.lineTo(pts[pts.length - 1].x, h);
        ctx.closePath();
        ctx.fillStyle = ACCENT;
        ctx.globalAlpha = AREA_ALPHA;
        ctx.fill();
        ctx.globalAlpha = 1;
      }

      ctx.beginPath();
      for (var b = 0; b < pts.length; b++) { if (b === 0) ctx.moveTo(pts[b].x, pts[b].y); else ctx.lineTo(pts[b].x, pts[b].y); }
      ctx.strokeStyle = ACCENT;
      ctx.lineWidth = LINE_W;
      ctx.stroke();
      if (!rev.done) {
        ctx.restore();
        schedulePaint(inst);              // keep the draw-in moving
      } else if (!rev.skip) {
        var lp = pts[pts.length - 1];
        ctx.globalAlpha = rev.dot;        // the leading dot, fading in at the end
        ctx.beginPath();
        ctx.arc(lp.x, lp.y, HB_DOT_R, 0, Math.PI * 2);
        ctx.fillStyle = ACCENT;
        ctx.fill();
        ctx.globalAlpha = 1;
        if (rev.dot < 1) schedulePaint(inst);
      }
    }

    // (3b) the % above 200 DMA line (amber)
    var series200 = s.above200dma || [];
    var pts200 = [];
    for (var i2 = 0; i2 < n; i2++) {
      var v2 = series200[i2];
      if (!isNum(v2)) continue;
      pts200.push({ x: xOf(i2, n, w), y: h - (v2 / 100) * (h - 6) - 3 });
    }
    if (pts200.length > 1) {
      ctx.beginPath();
      for (var b2 = 0; b2 < pts200.length; b2++) {
        if (b2 === 0) ctx.moveTo(pts200[b2].x, pts200[b2].y);
        else ctx.lineTo(pts200[b2].x, pts200[b2].y);
      }
      ctx.strokeStyle = CAUTION;
      ctx.lineWidth = LINE_W;
      ctx.stroke();
    }

    // (3c) Y-axis bounds & legend
    ctx.fillStyle = INK_MUTED;
    ctx.font = labelFont(9);
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText("100%", 3, 3);
    ctx.textBaseline = "bottom";
    ctx.fillText("0%", 3, h - 14);

    ctx.font = labelFont(11);
    ctx.textAlign = "right";
    ctx.textBaseline = "top";
    ctx.fillStyle = ACCENT;
    ctx.fillText("■ >50 DMA", w - 100, 3);
    ctx.fillStyle = CAUTION;
    ctx.fillText("■ >200 DMA", w - 20, 3);

    // (3.5) defect fix, 2026-09-25: 5 evenly spaced date labels under the x-axis
    // (the hero had no date axis at all). Indices at 0/25/50/75/100% of the
    // series so the labels are evenly spaced regardless of window length.
    if (n > 1) {
      var axisIdx = [0, Math.round((n - 1) * 0.25), Math.round((n - 1) * 0.5), Math.round((n - 1) * 0.75), n - 1];
      ctx.fillStyle = INK_MUTED;
      ctx.font = labelFont(9);
      ctx.textBaseline = "bottom";
      for (var ax = 0; ax < axisIdx.length; ax++) {
        var axi = axisIdx[ax], axx = xOf(axi, n, w);
        ctx.textAlign = (ax === 0) ? "left" : (ax === axisIdx.length - 1) ? "right" : "center";
        ctx.fillText(dateLabelMonDD(dates[axi]), axx, h - 1);
      }
    }

    // (4) §6.3 the scrub cursor: a vertical line + the date, on the heartbeat
    var idx = inst.controller.activeIndex();
    if (idx !== null && inst.controller.scrubbed()) {
      var cx = xOf(idx, n, w);
      ctx.strokeStyle = INK_1;
      ctx.lineWidth = 1;
      if (ctx.setLineDash) ctx.setLineDash([3, 2]);
      ctx.beginPath();
      ctx.moveTo(cx, 0);
      ctx.lineTo(cx, h);
      ctx.stroke();
      if (ctx.setLineDash) ctx.setLineDash([]);
      var label = String(dates[idx] || "");
      ctx.font = (signalOn() ? "11px " : "10px ") + "ui-monospace, monospace";
      ctx.textAlign = (cx > w - 60) ? "right" : "left";
      ctx.textBaseline = "top";
      ctx.fillStyle = INK_1;
      ctx.fillText(label, cx + (cx > w - 60 ? -4 : 4), 3);
    }
    inst.paints++;
  }

  function paintGauge(inst, ctx) {
    var m = inst.geo.meta.gauge, w = m.w, h = m.h;
    var s = inst.breadth.series || {};
    var countMode = countGaugeOn(inst);
    var max = gaugeMax(inst.breadth, countMode);
    ctx.clearRect(0, 0, w, h);
    var cx = w / 2, cy = h - 16, R = Math.min(w * 0.42, h - 40);   // B5: leaves the "0" label room inside the taller box
    // track
    ctx.beginPath();
    ctx.arc(cx, cy, R, Math.PI, 2 * Math.PI);
    ctx.strokeStyle = TRACK;
    ctx.lineWidth = 7;
    ctx.stroke();
    // last 20 sessions as faint ticks on the arc
    var series = countMode ? gaugeCountSeries(inst.breadth) : (s.netBreadth || []);
    var end = inst.controller.activeIndex();
    var ticks = 0;
    if (end !== null) {
      var from = Math.max(0, end - GAUGE_TICKS + 1);
      for (var i = from; i <= end; i++) {
        if (!isNum(series[i])) continue;
        var a = gaugeRad(series[i], max);
        var recency = 0.10 + 0.20 * ((i - from + 1) / Math.max(1, end - from + 1));
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(a) * (R - 5), cy + Math.sin(a) * (R - 5));
        ctx.lineTo(cx + Math.cos(a) * (R + 5), cy + Math.sin(a) * (R + 5));
        ctx.strokeStyle = ACCENT;
        ctx.globalAlpha = recency;
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ticks++;
      }
      ctx.globalAlpha = 1;
    }
    inst.gaugeTicks = ticks;
    // zero tick at 12 o'clock + end labels
    ctx.beginPath();
    ctx.moveTo(cx, cy - R - 7);
    ctx.lineTo(cx, cy - R + 3);
    ctx.strokeStyle = INK_MUTED;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = INK_MUTED;
    ctx.font = labelFont(9);
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText("0", cx, cy - R - 19);
    ctx.textAlign = "left";
    ctx.fillText("−" + max, cx - R - 2, cy - 4);
    ctx.textAlign = "right";
    ctx.fillText("+" + max, cx + R + 2, cy - 4);
    // needle: springs to the scrubbed value (positions animate, values do not)
    var needle = countMode ? gaugeValueAt(inst.breadth, end, true) : inst.springs.gauge.x;
    if (isNum(needle)) {
      var na = gaugeRad(needle, max);
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(na) * (R - 10), cy + Math.sin(na) * (R - 10));
      ctx.strokeStyle = ACCENT;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx, cy, 3.2, 0, 2 * Math.PI);
      ctx.fillStyle = INK_2;
      ctx.fill();
    } else {
      ctx.fillStyle = INK_MUTED;
      ctx.font = labelFont(11);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("n/a", cx, cy);
    }
    inst.paints++;
  }

  function paintRiver(inst, ctx) {
    var m = inst.geo.meta.river, w = m.w, h = m.h;
    var s = inst.breadth.series || {};
    var adv = s.advances || [], dec = s.declines || [];
    ctx.clearRect(0, 0, w, h);
    var end = inst.controller.activeIndex();
    if (end === null) { inst.paints++; return; }
    var from = Math.max(0, end - RIVER_N + 1);
    var count = end - from + 1;
    var scale = 1;
    for (var i = from; i <= end; i++) {
      if (isNum(adv[i])) scale = Math.max(scale, adv[i]);
      if (isNum(dec[i])) scale = Math.max(scale, dec[i]);
    }
    var centre = h / 2, half = h / 2 - 6;
    var up = [], down = [];
    for (var j = 0; j < count; j++) {
      var i2 = from + j;
      var x = (count > 1) ? (j / (count - 1)) * w : 0;
      up.push({ x: x, y: centre - (num(adv[i2]) / scale) * half });
      down.push({ x: x, y: centre + (num(dec[i2]) / scale) * half });
    }
    // advances flow up (--positive), declines flow down (--negative)
    ctx.beginPath();
    smoothPath(ctx, [{ x: up[0].x, y: centre }].concat(up));
    ctx.lineTo(up[up.length - 1].x, centre);
    ctx.closePath();
    ctx.fillStyle = POSITIVE;
    ctx.globalAlpha = 0.45;
    ctx.fill();
    ctx.beginPath();
    smoothPath(ctx, [{ x: down[0].x, y: centre }].concat(down));
    ctx.lineTo(down[down.length - 1].x, centre);
    ctx.closePath();
    ctx.fillStyle = NEGATIVE;
    ctx.globalAlpha = 0.45;
    ctx.fill();
    ctx.globalAlpha = 1;
    // the centre line the river flows around
    ctx.beginPath();
    ctx.moveTo(0, centre);
    ctx.lineTo(w, centre);
    ctx.strokeStyle = INK_MUTED;
    ctx.lineWidth = 1;
    ctx.stroke();
    inst.riverWindow = { from: from, to: end, scale: scale };
    inst.paints++;
  }

  function paintRidge(inst, ctx) {
    var m = inst.geo.meta.ridge, w = m.w, h = m.h;
    var s = inst.breadth.series || {};
    var dates = inst.breadth.dates || [], n = dates.length;
    ctx.clearRect(0, 0, w, h);
    for (var j = 0; j < RIDGE_KEYS.length; j++) {
      var key = RIDGE_KEYS[j];
      var series = s[key] || [];
      var top = j * RIDGE_H, base = top + RIDGE_H - 6;
      var pts = [];
      for (var i = 0; i < n; i++) {
        var v = series[i];
        if (!isNum(v)) continue;
        pts.push({ x: xOf(i, n, w), y: base - (v / 100) * (RIDGE_H - 14) });
      }
      if (pts.length > 1) {
        ctx.beginPath();
        smoothPath(ctx, [{ x: pts[0].x, y: base }].concat(pts));
        ctx.lineTo(pts[pts.length - 1].x, base);
        ctx.closePath();
        ctx.fillStyle = (j === 0) ? ACCENT : (j === 1) ? POSITIVE : (j === 2) ? CAUTION : INK_3;
        ctx.globalAlpha = 0.16;
        ctx.fill();
        ctx.globalAlpha = 1;
        ctx.beginPath();
        for (var b = 0; b < pts.length; b++) { if (b === 0) ctx.moveTo(pts[b].x, pts[b].y); else ctx.lineTo(pts[b].x, pts[b].y); }
        ctx.strokeStyle = (j === 0) ? ACCENT : (j === 1) ? POSITIVE : (j === 2) ? CAUTION : INK_2;
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
      // 50% reference + strip baseline
      ctx.beginPath();
      ctx.moveTo(0, base - 0.5 * (RIDGE_H - 14));
      ctx.lineTo(w, base - 0.5 * (RIDGE_H - 14));
      ctx.strokeStyle = BORDER;
      ctx.lineWidth = 1;
      if (ctx.setLineDash) ctx.setLineDash([2, 3]);
      ctx.stroke();
      if (ctx.setLineDash) ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(0, base + 0.5);
      ctx.lineTo(w, base + 0.5);
      ctx.strokeStyle = BORDER;
      ctx.stroke();
      ctx.fillStyle = INK_3;
      ctx.font = labelFont(9);
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(key.replace("above", ">").replace("dma", "DMA"), 3, top + 1);
    }
    inst.paints++;
  }

  function paintNhNl(inst, ctx) {
    var m = inst.geo.meta.nhnl, w = m.w, h = m.h;
    var s = inst.breadth.series || {};
    var dates = inst.breadth.dates || [];
    var nh = s.newHighs || [], nl = s.newLows || [], net = s.netNhNl || [];
    ctx.clearRect(0, 0, w, h);
    var end = inst.controller.activeIndex();
    if (end === null) end = dates.length - 1;
    if (end === null || end < 0) { inst.paints++; return; }
    var from = Math.max(0, end - RIVER_N + 1);
    var count = end - from + 1;
    var scale = 1, netScale = 0;
    for (var i = from; i <= end; i++) {
      if (isNum(nh[i])) scale = Math.max(scale, nh[i]);
      if (isNum(nl[i])) scale = Math.max(scale, nl[i]);
      if (isNum(net[i])) netScale = Math.max(netScale, Math.abs(net[i]));
    }
    if (!netScale) netScale = 1;
    var bottomPad = 18;
    var chartH = h - bottomPad;
    var centre = chartH / 2, half = chartH / 2 - 8;
    var step = w / Math.max(1, count);
    var bw = Math.max(1, step * 0.62);

    // 1. Bars
    for (var j = 0; j < count; j++) {
      var i2 = from + j;
      var x = j * step + (step - bw) / 2;
      if (isNum(nh[i2])) {
        var uh = (nh[i2] / scale) * half;
        ctx.fillStyle = POSITIVE;
        ctx.globalAlpha = 0.55;
        ctx.fillRect(x, centre - uh, bw, uh);
      }
      if (isNum(nl[i2])) {
        var dh = (nl[i2] / scale) * half;
        ctx.fillStyle = NEGATIVE;
        ctx.globalAlpha = 0.55;
        ctx.fillRect(x, centre, bw, dh);
      }
    }
    ctx.globalAlpha = 1;

    // 2. Fosback High-Low Logic Index line: 10-day mean of min(NH, NL)
    var fosbackPts = [];
    for (var k = 0; k < count; k++) {
      var curIdx = from + k;
      var sumMin = 0, nMin = 0;
      for (var bIdx = Math.max(0, curIdx - 9); bIdx <= curIdx; bIdx++) {
        var hVal = isNum(nh[bIdx]) ? nh[bIdx] : 0;
        var lVal = isNum(nl[bIdx]) ? nl[bIdx] : 0;
        sumMin += Math.min(hVal, lVal);
        nMin++;
      }
      var fMean = nMin > 0 ? (sumMin / nMin) : 0;
      var fy = centre - (fMean / scale) * half;
      fosbackPts.push({ x: k * step + step / 2, y: fy });
    }
    if (fosbackPts.length > 1) {
      ctx.beginPath();
      for (var fp = 0; fp < fosbackPts.length; fp++) {
        if (fp === 0) ctx.moveTo(fosbackPts[fp].x, fosbackPts[fp].y);
        else ctx.lineTo(fosbackPts[fp].x, fosbackPts[fp].y);
      }
      ctx.strokeStyle = CAUTION;
      ctx.lineWidth = 1.8;
      ctx.stroke();
    }

    // 3. Zero baseline
    ctx.beginPath();
    ctx.moveTo(0, centre);
    ctx.lineTo(w, centre);
    ctx.strokeStyle = INK_MUTED;
    ctx.lineWidth = 1;
    ctx.stroke();

    // 4. Date x-axis with 5 labels
    if (count > 1 && dates.length > 0) {
      var axisIdx = [from, from + Math.round((count - 1) * 0.25), from + Math.round((count - 1) * 0.5), from + Math.round((count - 1) * 0.75), end];
      ctx.fillStyle = INK_MUTED;
      ctx.font = labelFont(9);
      ctx.textBaseline = "bottom";
      for (var ax = 0; ax < axisIdx.length; ax++) {
        var axi = axisIdx[ax];
        if (axi < dates.length) {
          var axx = (axi - from) * step + step / 2;
          ctx.textAlign = (ax === 0) ? "left" : (ax === axisIdx.length - 1) ? "right" : "center";
          ctx.fillText(dateLabelMonDD(dates[axi]), axx, h - 2);
        }
      }
    }

    // 5. Legend
    ctx.font = labelFont(11);
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillStyle = POSITIVE;
    ctx.fillText("■ New Highs (up)", 4, 3);
    ctx.fillStyle = NEGATIVE;
    ctx.fillText("■ New Lows (down)", 105, 3);
    ctx.fillStyle = CAUTION;
    ctx.fillText("— Fosback HL Logic (10d mean)", 215, 3);

    inst.nhnlWindow = { from: from, to: end, scale: scale, netScale: netScale };
    inst.paints++;
  }

  function paintRatiosDial(inst, ctx) {
    var m = inst.geo.meta.ratios, w = m.w, h = m.h;
    var max = ratioMax(inst.breadth);
    ctx.clearRect(0, 0, w, h);
    var cx = w / 2, cy = h - 14, R = Math.min(w * 0.42, h - 56);
    ctx.beginPath();
    ctx.arc(cx, cy, R, Math.PI, 2 * Math.PI);
    ctx.strokeStyle = TRACK;
    ctx.lineWidth = 7;
    ctx.stroke();
    var stepV = max / 4;
    for (var v = 0; v <= max + 1e-9; v += stepV) {
      var a = dialRad(v, max);
      var ca = Math.cos(a), sa = Math.sin(a);
      var isMark = Math.abs(v - RATIO_MARK) < 1e-9;
      ctx.beginPath();
      ctx.moveTo(cx + ca * (R + 8), cy + sa * (R + 8));
      ctx.lineTo(cx + ca * (R + (isMark ? 16 : 13)), cy + sa * (R + (isMark ? 16 : 13)));
      ctx.strokeStyle = isMark ? INK_2 : INK_MUTED;
      ctx.lineWidth = isMark ? 2 : 1;
      ctx.stroke();
      ctx.fillStyle = isMark ? INK_2 : INK_MUTED;
      ctx.font = "11px system-ui, sans-serif";
      ctx.textAlign = (ca > 0.35) ? "left" : ((ca < -0.35) ? "right" : "center");
      ctx.textBaseline = (sa > 0.35) ? "top" : ((sa < -0.35) ? "bottom" : "middle");
      ctx.fillText(isMark ? "1.0" : String(Math.round(v)), cx + ca * (R + 26), cy + sa * (R + 26));
    }
    var curNums = numbers(inst.breadth, inst.controller.activeIndex());
    var defs = [
      { key: "ratio5", label: "5d", colour: ACCENT, spring: inst.springs.ratio5, real: curNums.ratio5, labelR: R - 30 },
      { key: "ratio10", label: "10d", colour: CAUTION, spring: inst.springs.ratio10, real: curNums.ratio10, labelR: R - 42 }
    ];
    for (var d = 0; d < defs.length; d++) {
      var val = defs[d].spring.x;
      var ang = dialRad(val, max);
      var cang = Math.cos(ang), sang = Math.sin(ang);
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + cang * (R - 10), cy + sang * (R - 10));
      ctx.strokeStyle = defs[d].colour;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx + cang * (R - 10), cy + sang * (R - 10), 2.4, 0, 2 * Math.PI);
      ctx.fillStyle = defs[d].colour;
      ctx.fill();
      ctx.fillStyle = defs[d].colour;
      ctx.font = "700 " + labelFont(9);
      ctx.textAlign = (cang > 0.35) ? "left" : ((cang < -0.35) ? "right" : "center");
      ctx.textBaseline = (sang > 0.35) ? "top" : ((sang < -0.35) ? "bottom" : "middle");
      ctx.fillText(defs[d].label, cx + cang * defs[d].labelR, cy + sang * defs[d].labelR);
      if (isNum(defs[d].real) && defs[d].real > max) {
        ctx.fillStyle = defs[d].colour;
        ctx.font = labelFont(9);
        ctx.textAlign = (cang > 0.35) ? "left" : ((cang < -0.35) ? "right" : "center");
        ctx.textBaseline = (sang > 0.35) ? "bottom" : ((sang < -0.35) ? "top" : "middle");
        ctx.fillText("▶ " + f2(defs[d].real), cx + cang * (R + 26), cy + sang * (R + 40));
      }
    }
    ctx.beginPath();
    ctx.arc(cx, cy, 3.2, 0, 2 * Math.PI);
    ctx.fillStyle = INK_2;
    ctx.fill();
    inst.ratioDialMax = max;
    inst.paints++;
  }

  function paintRatiosLine(inst, ctx) {
    var m = inst.geo.meta.ratios, w = m.w, h = m.h;
    var dates = inst.breadth.dates || [], n = dates.length;
    var s = inst.breadth.series || {};
    var r5 = s.ratio5 || [], r10 = s.ratio10 || [];
    var maxVal = 3.5;
    for (var i = 0; i < n; i++) {
      if (isNum(r5[i]) && r5[i] > maxVal) maxVal = r5[i];
      if (isNum(r10[i]) && r10[i] > maxVal) maxVal = r10[i];
    }
    maxVal = Math.min(Math.ceil(maxVal * 1.1), 10);

    ctx.clearRect(0, 0, w, h);
    var bottomPad = 18;
    var chartH = h - bottomPad;

    function yOfVal(v) {
      return chartH - (clamp(v, 0, maxVal) / maxVal) * (chartH - 8) - 4;
    }

    // 1. Reference 1.0 line
    var y1 = yOfVal(1.0);
    ctx.strokeStyle = INK_1;
    ctx.lineWidth = 1;
    if (ctx.setLineDash) ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(0, y1);
    ctx.lineTo(w, y1);
    ctx.stroke();
    if (ctx.setLineDash) ctx.setLineDash([]);
    ctx.fillStyle = INK_1;
    ctx.font = labelFont(9);
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("1.0 ref", 3, y1 - 1);

    // 2. 5-day ratio line (green / positive)
    var pts5 = [];
    for (var j5 = 0; j5 < n; j5++) {
      var v5 = r5[j5];
      if (!isNum(v5)) continue;
      pts5.push({ x: xOf(j5, n, w), y: yOfVal(v5) });
    }
    if (pts5.length > 1) {
      ctx.beginPath();
      for (var p5 = 0; p5 < pts5.length; p5++) {
        if (p5 === 0) ctx.moveTo(pts5[p5].x, pts5[p5].y);
        else ctx.lineTo(pts5[p5].x, pts5[p5].y);
      }
      ctx.strokeStyle = POSITIVE;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 3. 10-day ratio line (accent / blue)
    var pts10 = [];
    for (var j10 = 0; j10 < n; j10++) {
      var v10 = r10[j10];
      if (!isNum(v10)) continue;
      pts10.push({ x: xOf(j10, n, w), y: yOfVal(v10) });
    }
    if (pts10.length > 1) {
      ctx.beginPath();
      for (var p10 = 0; p10 < pts10.length; p10++) {
        if (p10 === 0) ctx.moveTo(pts10[p10].x, pts10[p10].y);
        else ctx.lineTo(pts10[p10].x, pts10[p10].y);
      }
      ctx.strokeStyle = ACCENT;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // 4. Date x-axis with 5 labels
    if (n > 1) {
      var axisIdx = [0, Math.round((n - 1) * 0.25), Math.round((n - 1) * 0.5), Math.round((n - 1) * 0.75), n - 1];
      ctx.fillStyle = INK_MUTED;
      ctx.font = labelFont(9);
      ctx.textBaseline = "bottom";
      for (var ax = 0; ax < axisIdx.length; ax++) {
        var axi = axisIdx[ax], axx = xOf(axi, n, w);
        ctx.textAlign = (ax === 0) ? "left" : (ax === axisIdx.length - 1) ? "right" : "center";
        ctx.fillText(dateLabelMonDD(dates[axi]), axx, h - 2);
      }
    }

    // 5. Legend
    ctx.font = labelFont(11);
    ctx.textAlign = "right";
    ctx.textBaseline = "top";
    ctx.fillStyle = POSITIVE;
    ctx.fillText("■ 5d ratio", w - 120, 3);
    ctx.fillStyle = ACCENT;
    ctx.fillText("■ 10d ratio", w - 40, 3);

    inst.ratioDialMax = 4;
    inst.paints++;
  }

  function paintRatios(inst, ctx) {
    var m = inst.geo.meta.ratios, w = m.w;
    if (signalOn() || w <= 480) return paintRatiosDial(inst, ctx);
    return paintRatiosLine(inst, ctx);
  }

  function paintXpDial(inst, ctx) {
    var m = inst.geo.meta.xp, w = m.w, h = m.h;
    var max = xpMax(inst.breadth);
    var xp = inst.breadth.xp || {};
    var bands = inst.xpBands || xpBands(inst.breadth);
    var suspect = xp.suspect === true;
    ctx.clearRect(0, 0, w, h);
    var cx = w / 2, cy = h / 2 + 10, R = Math.min(w * 0.30, h / 2 - 8, (h / 2 - 26) / 0.7071);
    ctx.beginPath();
    ctx.arc(cx, cy, R, degToRad(135), degToRad(405));
    ctx.strokeStyle = TRACK;
    ctx.lineWidth = 9;
    ctx.stroke();
    var bandDefs = [
      { from: 0, to: bands.low, colour: INK_MUTED },
      { from: bands.low, to: bands.building, colour: CAUTION },
      { from: bands.building, to: bands.strong, colour: POSITIVE },
      { from: bands.strong, to: max, colour: NEGATIVE }
    ];
    inst.xpBandArcs = 0;
    if (!suspect) {
      for (var bd = 0; bd < bandDefs.length; bd++) {
        var def = bandDefs[bd];
        var to = Math.min(def.to, max);
        if (!(to > def.from)) continue;
        ctx.beginPath();
        ctx.arc(cx, cy, R, xpRad(def.from, max), xpRad(to, max));
        ctx.strokeStyle = def.colour;
        ctx.globalAlpha = 0.30;
        ctx.lineWidth = 9;
        ctx.stroke();
        inst.xpBandArcs++;
      }
      ctx.globalAlpha = 1;
    }
    var series = ((inst.breadth.series || {}).xp) || [];
    var end = inst.controller.activeIndex();
    var drawn = 0;
    if (end !== null) {
      var from = Math.max(0, end - XP_HIST_N + 1);
      for (var i = from; i <= end; i++) {
        if (!isNum(series[i])) continue;
        var a = xpRad(series[i], max);
        var recency = 0.14 + 0.30 * ((i - from + 1) / Math.max(1, end - from + 1));
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(a) * (R - 9), cy + Math.sin(a) * (R - 9));
        ctx.lineTo(cx + Math.cos(a) * (R + 9), cy + Math.sin(a) * (R + 9));
        ctx.strokeStyle = CAUTION;
        ctx.globalAlpha = recency;
        ctx.lineWidth = 2;
        ctx.stroke();
        drawn++;
      }
      ctx.globalAlpha = 1;
    }
    inst.xpHistoryTicks = drawn;
    if (!suspect) {
      var marks = [bands.low, bands.building, bands.strong];
      for (var k = 0; k < marks.length; k++) {
        if (marks[k] > max) continue;
        var ab = xpRad(marks[k], max);
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(ab) * (R + 6), cy + Math.sin(ab) * (R + 6));
        ctx.lineTo(cx + Math.cos(ab) * (R + 14), cy + Math.sin(ab) * (R + 14));
        ctx.strokeStyle = INK_MUTED;
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = INK_MUTED;
        ctx.font = "11px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(String(marks[k]), cx + Math.cos(ab) * (R + 26), cy + Math.sin(ab) * (R + 26));
      }
    }
    var val = inst.springs.xp.x;
    var an = xpRad(val, max);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(an) * (R - 14), cy + Math.sin(an) * (R - 14));
    ctx.strokeStyle = ACCENT;
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx, cy, 4, 0, 2 * Math.PI);
    ctx.fillStyle = INK_2;
    ctx.fill();
    if (suspect) {
      ctx.fillStyle = CAUTION;
      ctx.font = "700 12px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("check inputs", cx, cy + 26);
    }
    inst.xpDialMax = max;
    inst.paints++;
  }

  function paintXpLine(inst, ctx) {
    var m = inst.geo.meta.xp, w = m.w, h = m.h;
    var dates = inst.breadth.dates || [], n = dates.length;
    var series = ((inst.breadth.series || {}).xp) || [];
    var bands = inst.xpBands || xpBands(inst.breadth);
    var maxVal = 120;
    for (var i = 0; i < n; i++) {
      if (isNum(series[i]) && series[i] > maxVal) maxVal = series[i];
    }
    maxVal = Math.ceil(maxVal * 1.05);

    ctx.clearRect(0, 0, w, h);
    var bottomPad = 18;
    var chartH = h - bottomPad;

    function yOfVal(v) {
      return chartH - (clamp(v, 0, maxVal) / maxVal) * (chartH - 8) - 4;
    }

    // 1. Shaded bands
    var y15 = yOfVal(bands.low || 15);
    var y40 = yOfVal(bands.building || 40);
    var y100 = yOfVal(bands.strong || 100);
    var y0 = yOfVal(0);

    ctx.fillStyle = INK_MUTED;
    ctx.globalAlpha = 0.05;
    ctx.fillRect(0, y15, w, y0 - y15);
    ctx.fillStyle = CAUTION;
    ctx.globalAlpha = 0.08;
    ctx.fillRect(0, y40, w, y15 - y40);
    ctx.fillStyle = POSITIVE;
    ctx.globalAlpha = 0.10;
    ctx.fillRect(0, y100, w, y40 - y100);
    ctx.fillStyle = NEGATIVE;
    ctx.globalAlpha = 0.10;
    ctx.fillRect(0, 0, w, y100);
    ctx.globalAlpha = 1;

    // 2. Dashed guide lines at 15, 40, 100
    ctx.strokeStyle = INK_MUTED;
    ctx.lineWidth = 1;
    if (ctx.setLineDash) ctx.setLineDash([3, 3]);
    [bands.low || 15, bands.building || 40, bands.strong || 100].forEach(function(lvl) {
      var yL = yOfVal(lvl);
      ctx.beginPath();
      ctx.moveTo(0, yL);
      ctx.lineTo(w, yL);
      ctx.stroke();
      ctx.fillStyle = INK_MUTED;
      ctx.font = labelFont(9);
      ctx.textAlign = "left";
      ctx.textBaseline = "bottom";
      ctx.fillText(String(lvl), 3, yL - 1);
    });
    if (ctx.setLineDash) ctx.setLineDash([]);

    // 3. XP line
    var pts = [];
    for (var j = 0; j < n; j++) {
      var v = series[j];
      if (!isNum(v)) continue;
      pts.push({ x: xOf(j, n, w), y: yOfVal(v) });
    }
    if (pts.length > 1) {
      ctx.beginPath();
      for (var p = 0; p < pts.length; p++) {
        if (p === 0) ctx.moveTo(pts[p].x, pts[p].y);
        else ctx.lineTo(pts[p].x, pts[p].y);
      }
      ctx.strokeStyle = ACCENT;
      ctx.lineWidth = 1.8;
      ctx.stroke();
    }

    // 4. Date x-axis with 5 labels
    if (n > 1) {
      var axisIdx = [0, Math.round((n - 1) * 0.25), Math.round((n - 1) * 0.5), Math.round((n - 1) * 0.75), n - 1];
      ctx.fillStyle = INK_MUTED;
      ctx.font = labelFont(9);
      ctx.textBaseline = "bottom";
      for (var ax = 0; ax < axisIdx.length; ax++) {
        var axi = axisIdx[ax], axx = xOf(axi, n, w);
        ctx.textAlign = (ax === 0) ? "left" : (ax === axisIdx.length - 1) ? "right" : "center";
        ctx.fillText(dateLabelMonDD(dates[axi]), axx, h - 2);
      }
    }

    // 5. Legend
    ctx.font = labelFont(11);
    ctx.textAlign = "right";
    ctx.textBaseline = "top";
    ctx.fillStyle = INK_MUTED;
    ctx.fillText("■ LOW (<15)", w - 240, 3);
    ctx.fillStyle = CAUTION;
    ctx.fillText("■ BUILDING (15-40)", w - 165, 3);
    ctx.fillStyle = POSITIVE;
    ctx.fillText("■ STRONG (40-100)", w - 85, 3);
    ctx.fillStyle = NEGATIVE;
    ctx.fillText("■ EXTREME (≥100)", w - 10, 3);

    inst.xpHistoryTicks = 60;
    inst.paints++;
  }

  function paintXp(inst, ctx) {
    var m = inst.geo.meta.xp, w = m.w;
    if (signalOn() || w <= 480) return paintXpDial(inst, ctx);
    return paintXpLine(inst, ctx);
  }

  var PAINTERS = {
    heartbeat: paintHeartbeat, gauge: paintGauge, river: paintRiver, ridge: paintRidge,
    nhnl: paintNhNl, ratios: paintRatios, xp: paintXp
  };

  var INSTR_ORDER = ["heartbeat", "gauge", "river", "ridge", "nhnl", "ratios", "xp"];

  function paint(inst) {
    inst.paintRaf = null;
    if (!inst.alive || !inst.geo) return;
    syncPalette();
    syncGaugeTarget(inst);
    // a hidden container measures 0: re-measure only when the root really changed
    var rw = (inst.rootEl && inst.rootEl.clientWidth) || 0;
    if (rw && rw !== inst.rootW) layout(inst);
    for (var i = 0; i < INSTR_ORDER.length; i++) {
      var key = INSTR_ORDER[i];
      var ctx = ctxOf(inst, key);
      if (ctx) PAINTERS[key](inst, ctx);
    }
  }

  function schedulePaint(inst) {
    if (!inst.alive) return;
    var raf = rafFn();
    if (!raf) { paint(inst); return; }               // no rAF host (Node harness)
    if (inst.paintRaf !== null) return;              // one coalesced paint
    inst.paintRaf = raf(function () { paint(inst); });
  }

  // ── §6.3 value application: numbers SNAP, needles spring ──────────────────
  function applyIndex(inst) {
    var breadth = inst.breadth;
    var ctl = inst.controller;
    var i = ctl.activeIndex();
    var nums = numbers(breadth, i);
    // (1) every displayed number: exact series value, written once
    for (var k in inst.numNodes) {
      if (!inst.numNodes.hasOwnProperty(k)) continue;
      setText(inst.numNodes[k], fmt(k, nums[k]));
    }
    // (2) the cursor date + the scrub/pin affordances
    var scrubbed = ctl.scrubbed();
    setText(inst.dateNode, ctl.date() || "—");
    if (inst.dateNode) inst.dateNode.setAttribute("data-scrub", scrubbed ? "on" : "off");
    if (inst.pinBtn) inst.pinBtn.setAttribute("aria-pressed", ctl.isPinned() ? "true" : "false");
    if (inst.pinBtn && inst.pinBtn.classList) inst.pinBtn.classList.toggle("on", ctl.isPinned());
    setText(inst.stateNode, ctl.isPinned() ? "pinned" : (ctl.isDragging() ? "scrubbing" : "today"));
    // (3) window labels for the rolling instruments (they end at the scrubbed day)
    if (inst.windowNodes) {
      setText(inst.windowNodes.river, "last " + RIVER_N + " sessions to " + (ctl.date() || "—"));
      setText(inst.windowNodes.nhnl, "last " + RIVER_N + " sessions to " + (ctl.date() || "—"));
    }
    // (4) lamps: value + lit state (one bloom per transition, then steady)
    for (var j = 0; j < LAMP_KEYS.length; j++) {
      var key2 = LAMP_KEYS[j];
      var st = lampState(breadth.series || {}, key2, i);
      setLamp(inst, key2, st);
    }
    // (5) needles spring to the real values (positions animate; numbers do not)
    var countMode = countGaugeOn(inst);
    inst.gaugeCountMode = countMode;
    var gaugeValue = gaugeValueAt(breadth, i, countMode);
    if (isNum(gaugeValue)) inst.springs.gauge.set(gaugeValue);
    if (isNum(nums.ratio5)) inst.springs.ratio5.set(nums.ratio5);
    if (isNum(nums.ratio10)) inst.springs.ratio10.set(nums.ratio10);
    if (isNum(nums.xp)) inst.springs.xp.set(nums.xp);
    // (6) the Part B instruments, at the same one date as everything else:
    //     B1 band chip (payload bands / `check inputs`), B2 oscillator window
    //     (snapped — the value never animates), B3 clock segments + sentences.
    updateXpHead(inst);
    updateMcClellan(inst, i);
    updateClock(inst, i);
    updateSectorStrip(inst, i);
    renderBreadthDetail(inst, ctl.date());
    setText(inst.xpHoverNode, xpHoverText(breadth, i));
    if (inst.waffles) {
      for (var wi = 0; wi < inst.waffles.length; wi++) {
        var waffle = inst.waffles[wi];
        var values = breadth.series && breadth.series[waffle.key];
        var value = values && values[i];
        var valid = isNum(value) && value >= 0 && value <= 100;
        var activeCells = valid ? Math.round(value) : 0;
        setText(waffle.readout, waffle.name + " · " + (valid ? value.toFixed(2) + "%" : "n/a"));
        waffle.grid.setAttribute("aria-label", waffle.name + " participation: " + (valid
          ? value.toFixed(2) + "%; 100-cell grid rounds to nearest percentage point"
          : "unavailable for this session"));
        for (var ci = 0; ci < waffle.cells.length; ci++) {
          waffle.cells[ci].classList.toggle("is-active", valid && ci < activeCells);
          waffle.cells[ci].classList.toggle("is-na", !valid);
        }
      }
    }
    if (inst.canvases.xp) inst.canvases.xp.title = xpHoverText(breadth, i) + " · " + XP_SURVIVOR_NOTE;
    inst.readout = readout(breadth, i);
    var selectedDate = inst.readout.date || "—";
    var selectedSeries = breadth.series || {};
    var xpValue = ((selectedSeries.xp || [])[i]);
    var advancesValue = ((selectedSeries.advances || [])[i]);
    var declinesValue = ((selectedSeries.declines || [])[i]);
    setText(inst.xpReadout, "Selected " + selectedDate + " · XP " + (isNum(xpValue) ? xpValue.toFixed(2) : "n/a"));
    setText(inst.riverReadout, "Selected " + selectedDate + " · advances " + (isNum(advancesValue) ? String(advancesValue) : "n/a")
      + " · declines " + (isNum(declinesValue) ? String(declinesValue) : "n/a") + " instruments");
    var currentGauge = gaugeValueAt(breadth, i, countMode);
    setText(inst.gaugeReadout, "Selected " + (inst.readout.date || "—") + " · " + (isNum(currentGauge)
      ? (countMode ? currentGauge.toLocaleString() + " instruments" : currentGauge.toFixed(2) + "%")
      : "n/a"));
    setText(inst.ratioReadout, "Selected " + (inst.readout.date || "—") + " · 5d " + (isNum(nums.ratio5) ? nums.ratio5.toFixed(2) : "n/a")
      + " · 10d " + (isNum(nums.ratio10) ? nums.ratio10.toFixed(2) : "n/a"));
    setText(inst.ridgeReadout, ["above10dma", "above20dma", "above50dma", "above200dma"].map(function (key) {
      return key.replace("above", "") + "D " + (isNum(nums[key]) ? nums[key].toFixed(2) + "%" : "n/a");
    }).join(" · "));
    updateMbiBullets(inst, inst.readout.date);
    schedulePaint(inst);
  }

  // ── B1/B2/B3: value application for the Part B instruments ────────────────
  // Every one of these writes TEXT or ATTRIBUTES for one session index — a value
  // snapping into place (R4). Nothing here animates.
  function updateXpHead(inst) {
    var xp = (inst.breadth && inst.breadth.xp) || {};
    var suspect = xp.suspect === true;
    var bands = xpBands(inst.breadth);
    inst.xpBands = bands;
    // §B0.4: suspect inputs → the dial shows `check inputs` instead of a band
    setText(inst.xpBandChip, suspect ? " · check inputs" : (xp.band ? " · " + String(xp.band) : ""));
    if (inst.xpBandChip && inst.xpBandChip.setAttribute) {
      inst.xpBandChip.setAttribute("data-band-source", bands.source);
      inst.xpBandChip.setAttribute("data-suspect", suspect ? "1" : "0");
    }
    if (inst.xpBandChip) {
      inst.xpBandChip.title = suspect
        ? "XP inputs look wrong on this map's own universe (the cap was hit, or the series stayed extreme for too long), so the dial shows no band — " + XP_SURVIVOR_NOTE
        : "bands read from the payload (low < " + bands.low + " · building < " + bands.building + " · strong < " + bands.strong + " · extreme ≥ " + bands.strong + ", source: " + bands.source + ") — " + XP_SURVIVOR_NOTE;
    }
  }

  function updateMcClellan(inst, i) {
    if (!inst.mccPaths) return;
    var mcc = oscSeries(inst.breadth);
    var dates = (inst.breadth && inst.breadth.dates) || [];
    var n = dates.length;
    var to = (i === null || i === undefined) ? n - 1 : i;
    var from = mccWindow(mcc.firstDrawn, to);
    var W = inst.mccW || MCC_VB_W, mid = MCC_VB_H / 2;
    var geo = (from < 0)
      ? { dLine: "", dPos: "", dNeg: "", guideY: 0, scale: null, from: -1, to: to, drawn: 0 }
      : mccGeometry(mcc.osc, from, to, W, MCC_VB_H);
    inst.mccPaths.line.setAttribute("d", geo.dLine);
    inst.mccPaths.pos.setAttribute("d", geo.dPos);
    inst.mccPaths.neg.setAttribute("d", geo.dNeg);
    var gy = isNum(geo.guideY) ? geo.guideY : 0;
    inst.mccPaths.guideHi.setAttribute("y1", f2(mid - gy));
    inst.mccPaths.guideHi.setAttribute("y2", f2(mid - gy));
    inst.mccPaths.guideLo.setAttribute("y1", f2(mid + gy));
    inst.mccPaths.guideLo.setAttribute("y2", f2(mid + gy));
    inst.mccPaths.guideHiK.setAttribute("y", f2(mid - gy + 12));
    inst.mccPaths.guideLoK.setAttribute("y", f2(mid + gy - 4));
    inst.mccWindow = { from: geo.from, to: geo.to, drawn: geo.drawn, scale: geo.scale };
    setText(inst.mccWindowNode, "last " + MCC_WINDOW + " sessions to " + (dates[to] || "—"));
    if (inst.mccSvg && inst.mccSvg.setAttribute) inst.mccSvg.setAttribute("data-window", geo.from + ".." + geo.to);
    if (inst.mccDateFirst && dates.length) {
      var fIdx = Math.max(0, geo.from >= 0 ? geo.from : 0);
      setText(inst.mccDateFirst, dateLabelDDMon(dates[fIdx]));
      setText(inst.mccDateMid, dateLabelDDMon(dates[Math.floor((fIdx + to) / 2)]));
      setText(inst.mccDateLast, dateLabelDDMon(dates[to]));
    }
  }

  function updateClock(inst, i) {
    if (!inst.clockSegs) return;
    var m = clockModel(inst.breadth, i);
    if (!m) return;
    var dates = (inst.breadth && inst.breadth.dates) || [];
    var n = inst.clockSegs.length;
    for (var j = 0; j < n; j++) {
      var seg = inst.clockSegs[j];
      var name = m.segs[j];
      var cls = (name === "BULL") ? "bc-seg-bull"
              : (name === "CHOP") ? "bc-seg-chop"
              : (name === "BEAR") ? "bc-seg-bear" : "bc-seg-null";
      var want = "bc-seg " + cls;
      if (seg.className !== want) seg.className = want;
      if (seg.setAttribute) seg.setAttribute("data-regime", (name === null) ? "" : String(name));
      // hover (title): date + regime per cell, oldest→newest left→right
      var cellIdx = m.from + j;
      var cellDate = (cellIdx >= 0 && cellIdx <= m.index && cellIdx < dates.length) ? dates[cellIdx] : null;
      seg.title = cellDate ? (cellDate + " · " + (name || "no data")) : "no data";
    }
    // date labels under the first / middle / last cell ("12 Jul")
    if (inst.clockDateFirst) {
      var firstIdx = m.from, midIdx = m.from + Math.floor((n - 1) / 2), lastIdx = m.index;
      setText(inst.clockDateFirst, dateLabelDDMon(dates[firstIdx]));
      setText(inst.clockDateMid, dateLabelDDMon(dates[midIdx]));
      setText(inst.clockDateLast, dateLabelDDMon(dates[lastIdx]));
    }
    setText(inst.clockLine1, m.line1);
    setText(inst.clockLine2, m.line2);
    inst.clockState = m;
  }

  function setLamp(inst, key, st) {
    var node = inst.lampNodes[key];
    if (!node) return;
    var wasLit = !!node.__lit;
    var nowLit = !!st.lit;
    node.__lit = nowLit;
    if (node.classList) node.classList.toggle("lit", nowLit);
    if (node.setAttribute) node.setAttribute("data-lit", nowLit ? "1" : "0");
    node.title = helpText(key, "value " + fmt(key, st.value) +
      " · own p90 " + fmt(key, st.p90) + " over the whole series" + (nowLit ? " — LIT" : ""));
    // §6.2: lighting = ONE 600ms bloom, then steady — never a loop
    if (nowLit && !wasLit && node.classList) {
      node.classList.add("bloom");
      if (inst.bloomTimers[key] && typeof clearTimeout === "function") clearTimeout(inst.bloomTimers[key]);
      inst.bloomTimers[key] = setTimeout(function () {
        if (node.classList) node.classList.remove("bloom");
        inst.bloomTimers[key] = null;
      }, BLOOM_MS);
    }
  }

  // ── B4: the sector participation strip — pure model ────────────────────────
  // The colour scale is DATA (#f0616d 0% → #414554 50% → #3fbf7f 100%), linear
  // inside each half and rounded per channel. A null cell is NOT a colour: it is
  // the hatched class. Pure, so the Node harness and the browser probe both
  // recompute from the payload and compare against the DRAWN cells.
  function sectorCellColour(pct) {
    if (!isNum(pct)) return null;
    var p = clamp(pct, 0, 100);
    var lo = SECTOR_SCALE[0], hi = SECTOR_SCALE[1];
    if (p > SECTOR_SCALE[1].at) { lo = SECTOR_SCALE[1]; hi = SECTOR_SCALE[2]; }
    var t = (p - lo.at) / (hi.at - lo.at);
    var r = Math.round(lo.rgb[0] + (hi.rgb[0] - lo.rgb[0]) * t);
    var g = Math.round(lo.rgb[1] + (hi.rgb[1] - lo.rgb[1]) * t);
    var b = Math.round(lo.rgb[2] + (hi.rgb[2] - lo.rgb[2]) * t);
    return { rgb: [r, g, b], css: "rgb(" + r + "," + g + "," + b + ")" };
  }
  // The strip's own window is the payload's dates — never the 253-session hero.
  function sectorWindow(sa) {
    var dates = (sa && sa.dates) || [];
    return { dates: dates, n: dates.length };
  }
  // The latest KNOWN cell for a sector. The payload's last column can be null for
  // every sector (the panel ends a session before the artifact), so "latest" is
  // the latest NON-null value — never the last cell blindly.
  function sectorLatest(sa, name) {
    var arr = ((sa && sa.sectors) || {})[name] || [];
    for (var i = arr.length - 1; i >= 0; i--) if (isNum(arr[i])) return { pct: arr[i], i: i };
    return { pct: null, i: -1 };
  }
  // Rows sorted by the latest value, green/joining first; a sector with no known
  // cell is sorted last, never dropped.
  function sectorRows(sa) {
    var out = [];
    var s = (sa && sa.sectors) || {};
    for (var name in s) {
      if (!s.hasOwnProperty(name)) continue;
      var last = sectorLatest(sa, name);
      out.push({ name: name, pct: last.pct, i: last.i, n: ((sa && sa.n) || {})[name] });
    }
    out.sort(function (a, b) {
      if (a.pct === null && b.pct === null) return a.name < b.name ? -1 : (a.name > b.name ? 1 : 0);
      if (a.pct === null) return 1;
      if (b.pct === null) return -1;
      if (b.pct !== a.pct) return b.pct - a.pct;
      return a.name < b.name ? -1 : (a.name > b.name ? 1 : 0);
    });
    return out;
  }
  // One cell's hover text: the design's own three facts (date · % · n).
  function sectorCellTitle(sa, name, j) {
    var d = (((sa && sa.dates) || [])[j]) || "—";
    var v = (((sa && sa.sectors) || {})[name] || [])[j];
    var n = ((((sa && sa.counts) || {})[name] || [])[j]);
    var above = ((((sa && sa.aboveCounts) || {})[name] || [])[j]);
    return d + " · " + (isNum(v) ? f2(v) + "% above" : "no measured value")
      + " · " + (isNum(above) && isNum(n) ? above + " of " + n + " measured" : "no measured members")
      + " · sector names use today’s labels";
  }

  function breadthDetailRows(breadth, kind, name, date, filter) {
    var source, symbols, stateBySymbol, expectedCount, expectedAbove, status = "available";
    if (kind === "market") {
      source = breadth && breadth.market50Detail;
      if (!source) return { status: "unavailable", reason: "Member detail was not included in this payload." };
      symbols = source.symbols || [];
      var mi = (source.dates || []).indexOf(date);
      if (mi < 0) return { status: "unavailable", reason: "This date is outside the market member window in this payload." };
      expectedCount = (source.counts || [])[mi];
      expectedAbove = (source.aboveCounts || [])[mi];
      stateBySymbol = Object.keys(source.states || {}).reduce(function (out, sym) {
        out[sym] = source.states[sym] && source.states[sym][mi]; return out;
      }, {});
    } else {
      source = breadth && breadth.sectorAbove50;
      if (!source || !source.members || !source.cohorts) return { status: "unavailable", reason: "Sector member detail was not included in this payload." };
      var si = (source.dates || []).indexOf(date);
      if (si < 0) return { status: "unavailable", reason: "This date is outside the sector panel window in this payload." };
      symbols = (source.cohorts[name] || []).slice();
      stateBySymbol = Object.keys((source.members || {})[name] || {}).reduce(function (out, sym) {
        out[sym] = source.members[name][sym] && source.members[name][sym][si]; return out;
      }, {});
      expectedCount = (((source.counts || {})[name] || [])[si]);
      expectedAbove = (((source.aboveCounts || {})[name] || [])[si]);
      status = (((source.detailStatus || {})[name] || [])[si]) || "unavailable";
    }
    var rows = symbols.map(function (sym) {
      var state = stateBySymbol[sym];
      return { symbol: sym, state: state === "1" || state === "0" ? state : "." };
    });
    var eligible = rows.filter(function (row) { return row.state !== "."; }).length;
    var above = rows.filter(function (row) { return row.state === "1"; }).length;
    if (status === "duplicate_panel_rows") return { status: status, reason: "Repeated panel rows prevent member-level attribution for this group and date. The published aggregate is unchanged." };
    if (status !== "available" && status !== "no_panel_rows" && status !== "no_eligible_measures") {
      return { status: "unavailable", reason: "The source does not provide a recognized dated detail status; member detail is withheld." };
    }
    if (status === "available" && (!isNum(expectedCount) || !isNum(expectedAbove))) {
      return { status: "unavailable", reason: "The dated count or member total is missing; member detail is withheld." };
    }
    if (isNum(expectedCount) && (eligible !== expectedCount || above !== expectedAbove)) {
      return { status: "count_mismatch", reason: "Member states do not match the published count and total; detail is withheld." };
    }
    if (status === "no_panel_rows") status = "no_panel_rows";
    else if (status === "no_eligible_measures" || !eligible) status = "no_eligible_measures";
    else status = "available";
    var filtered = rows.filter(function (row) {
      return filter === "above" ? row.state === "1"
        : filter === "at_or_below" ? row.state === "0"
        : filter === "not_counted" ? row.state === "." : true;
    });
    return { status: status, rows: filtered, population: rows.length, eligible: eligible,
      above: above, atOrBelow: eligible - above, notCounted: rows.length - eligible,
      numerator: isNum(expectedAbove) ? expectedAbove : null,
      denominator: isNum(expectedCount) ? expectedCount : null,
      source: kind === "market" ? source.source : source.panelSource,
      sourceThrough: kind === "market" ? source.sourceThrough : source.panelObservedThrough,
      sourceSessionCount: kind === "market" ? source.sourceSessionCount : null,
      mappingAsOf: kind === "sector" ? source.mappingAsOf : null,
      calendarNote: kind === "market" ? source.calendarNote : "Panel dates are recorded rows, not a verified exchange calendar." };
  }

  function renderBreadthDetail(inst, date) {
    if (!inst.detail) return;
    var ui = inst.detail;
    var kind = ui.kind.value || "sector";
    var name = ui.group ? (ui.group.value || "") : "";
    var filter = ui.filter.value || "all";
    var result = breadthDetailRows(inst.breadth, kind, name, date, filter);
    setText(ui.heading, (kind === "market" ? "Market" : name + " sector")
      + " · stocks above the 50-day average · " + (date || "date unavailable"));
    setText(ui.summary, "Each row is one stock. The market and sector views can count different stocks. "
      + (kind === "sector"
        ? "Older dates use today’s sector labels. Panel file " + ((inst.breadth.sectorAbove50 || {}).panelSource || "unavailable")
          + " has recorded rows through " + ((inst.breadth.sectorAbove50 || {}).panelObservedThrough || "unavailable")
          + ". A group may still have no rows on a date. No separate cache date is included."
        : "Source: data/bhavcopy/*.csv through " + ((inst.breadth.market50Detail || {}).sourceThrough || "unavailable")
          + " across " + ((inst.breadth.market50Detail || {}).sourceSessionCount || "unknown")
          + " observed sessions. No separate cache date is included.")
      + " These are recorded dates; exchange-calendar completeness is not confirmed. Move the main chart cursor to change date.");
    setText(ui.method, kind === "sector"
      ? "Selected-date calculation: c > sma50. Count only panel rows with both a close (c) and 50-session simple moving average (sma50). State 1 means above; 0 means at or below; . means not counted. Sector names use the current mapping as of "
        + (((inst.breadth.sectorAbove50 || {}).mappingAsOf) || "unavailable") + ". The legacy n field is the latest non-null date’s count; this view uses the selected date’s counts."
      : "Existing measure above50dma = 100 × stocks with close above their 50-session simple moving average, divided by stocks with both values. This table shows those same dated inputs. Source session count: "
        + ((inst.breadth.market50Detail || {}).sourceSessionCount || "unknown") + "; through "
        + ((inst.breadth.market50Detail || {}).sourceThrough || "unavailable") + ".");
    if (!result.rows) {
      setText(ui.status, result.reason || "Member detail is unavailable for this date.");
      setText(ui.counts, "Counts withheld · no member table shown");
      ui.rows.textContent = "";
      return;
    }
    var statusCopy = result.status === "no_panel_rows"
      ? "No rows were recorded for this group on this date. This does not establish that the market was closed."
      : result.status === "no_eligible_measures"
        ? "Rows exist, but none have both a closing price and a 50-day average."
        : "Member counts match this date.";
    setText(ui.status, statusCopy);
    setText(ui.counts, "Above " + result.above + " · at or below " + result.atOrBelow
      + " · not counted " + result.notCounted + " · all stocks " + result.population
      + (result.denominator !== null ? " · measured " + result.numerator + " of " + result.denominator : " · measured total unavailable")
      + " · shown by filter " + result.rows.length
      + (result.mappingAsOf ? " · sector labels as of " + result.mappingAsOf : ""));
    ui.rows.textContent = "";
    for (var i = 0; i < result.rows.length; i++) {
      var row = result.rows[i];
      var tr = el("div", "bc-detail-row", { role: "row" });
      tr.appendChild(el("span", "bc-detail-symbol", { text: row.symbol, role: "cell" }));
      tr.appendChild(el("span", "bc-detail-state", { text: row.state === "1" ? "Above average" : row.state === "0" ? "At or below average" : "Not counted", role: "cell" }));
      ui.rows.appendChild(tr);
    }
  }

  function appendBreadthDetail(inst, host, sectorRows) {
    var detail = el("section", "bc-breadth-detail", { "aria-label": "Dated member detail" });
    var detailControls = el("div", "bc-detail-controls");
    var kindSelect = el("select", "bc-detail-select", { "aria-label": "Member measure" });
    var kindOptions = [];
    if (sectorRows && sectorRows.length && inst.breadth.sectorAbove50) kindOptions.push(["sector", "Sector 50-day average"]);
    if (inst.breadth.market50Detail) kindOptions.push(["market", "Market 50-day average"]);
    kindOptions.forEach(function (pair) {
      var option = doc.createElement("option"); option.value = pair[0]; option.textContent = pair[1]; kindSelect.appendChild(option);
    });
    var groupSelect = el("select", "bc-detail-select", { "aria-label": "Sector group" });
    for (var gi = 0; gi < (sectorRows || []).length; gi++) {
      var groupOption = doc.createElement("option"); groupOption.value = sectorRows[gi].name;
      groupOption.textContent = sectorRows[gi].name; groupSelect.appendChild(groupOption);
    }
    var filterSelect = el("select", "bc-detail-select", { "aria-label": "Member filter" });
    [["all", "All stocks"], ["above", "Above average"], ["at_or_below", "At or below"], ["not_counted", "Not counted"]].forEach(function (pair) {
      var option = doc.createElement("option"); option.value = pair[0]; option.textContent = pair[1]; filterSelect.appendChild(option);
    });
    kindSelect.value = kindOptions.length && kindOptions[0][0] === "sector" ? "sector" : "market";
    if (sectorRows && sectorRows.length) groupSelect.value = sectorRows[0].name;
    filterSelect.value = "all";
    detailControls.appendChild(kindSelect);
    if (sectorRows && sectorRows.length) detailControls.appendChild(groupSelect);
    else groupSelect = null;
    detailControls.appendChild(filterSelect);
    detail.appendChild(detailControls);
    var detailHeading = el("h3", "bc-detail-heading", { text: "Dated stock detail" }); detail.appendChild(detailHeading);
    var detailSummary = el("p", "bc-detail-summary", { text: "" }); detail.appendChild(detailSummary);
    var detailStatus = el("p", "bc-detail-status", { "aria-live": "polite", text: "" }); detail.appendChild(detailStatus);
    var detailCounts = el("p", "bc-detail-counts", { text: "" }); detail.appendChild(detailCounts);
    var method = el("details", "bc-detail-method");
    method.appendChild(el("summary", "bc-detail-method-title", { text: "Source and calculation" }));
    var methodText = el("p", "bc-detail-method-copy", { text: "" }); method.appendChild(methodText);
    detail.appendChild(method);
    var detailRows = el("div", "bc-detail-rows", { role: "table", "aria-label": "Stocks and dated state" });
    var detailHeader = el("div", "bc-detail-row bc-detail-header", { role: "row" });
    detailHeader.appendChild(el("span", "bc-detail-symbol", { text: "Symbol", role: "columnheader" }));
    detailHeader.appendChild(el("span", "bc-detail-state", { text: "State on selected date", role: "columnheader" }));
    detailRows.appendChild(detailHeader);
    var detailBody = el("div", "bc-detail-body", { role: "rowgroup" });
    detailRows.appendChild(detailBody);
    detail.appendChild(detailRows);
    host.appendChild(detail);
    inst.detail = { kind: kindSelect, group: groupSelect, filter: filterSelect,
      heading: detailHeading, summary: detailSummary, status: detailStatus, counts: detailCounts,
      method: methodText, rows: detailBody };
    if (inst.sector) inst.sector.detail = inst.detail;
    kindSelect.addEventListener("change", function () { renderBreadthDetail(inst, inst.controller.date()); });
    if (groupSelect) groupSelect.addEventListener("change", function () { renderBreadthDetail(inst, inst.controller.date()); });
    filterSelect.addEventListener("change", function () { renderBreadthDetail(inst, inst.controller.date()); });
  }

  // ── B4: the strip's ONE writer ────────────────────────────────────────────
  // The cells are the payload's own window (static); what moves is the 1px
  // --accent cursor column at the scrubbed session. A scrubbed date outside the
  // window hides the cursor instead of clamping to a wrong column.
  function updateSectorStrip(inst, i) {
    if (!inst.sector) return;
    var win = inst.sector.win;
    var dates = (inst.breadth && inst.breadth.dates) || [];
    var idx = (i === null || i === undefined) ? dates.length - 1 : i;
    var date = dates[idx];
    var j = -1;
    for (var k = 0; k < win.n; k++) if (win.dates[k] === date) { j = k; break; }
    var cur = inst.sectorCursor;
    if (cur && cur.setAttribute) cur.setAttribute("data-i", String(j));
    var firstCell = inst.sector.cellNodes.length ? inst.sector.cellNodes[0] : null;
    var cellsEl = (firstCell && firstCell.parentNode) ? firstCell.parentNode : null;
    var w = (cellsEl && cellsEl.clientWidth) ? cellsEl.clientWidth : 0;
    if (cur && cur.style) {
      if (j < 0 || !w) cur.style.display = "none";
      else {
        cur.style.display = "block";
        cur.style.left = f2((j + 0.5) * (w / win.n)) + "px";
      }
    }
    var sa = inst.sector.sa || {};
    setText(inst.sectorWindowNode, win.n + " recorded sessions · selected date " + (date || "—")
      + " · current sector mapping as of " + (sa.mappingAsOf || "unavailable")
      + " · panel source " + (sa.panelSource || "unavailable")
      + " · panel observed through " + (sa.panelObservedThrough || "unavailable")
      + " · no separate cache-through date in this payload");
  }

  // ── Owner-gate defect 3 (2026-09-27): the MBI's NH-vs-NL column and the ──
  // NH−NL panel (Block 5) turned out to read TWO DIFFERENT counts under two
  // different "new high/low" definitions:
  //   - mbiDays[i].cols.nhnl / .colours.nhnl come from tools/mbi.py's
  //     mbi_columns(), fed newHighs52w/newLows52w — build_theme_matrix.py's
  //     own ~250-SESSION (year) rolling high/low count.
  //   - the Block 5 NH−NL panel (paintNhNl above) reads breadth.series.newHighs
  //     / .newLows — a ~126-SESSION (six-month) rolling high/low count.
  // Investigated (2026-09-27): mbi.py's own nhnl branch never set `nhnlValue`
  // except in the "no lows" case (a real bug — the cell showed "—" no matter
  // the colour, confirmed reading tools/mbi.py:84-102 verbatim), which is
  // fixed in mbi.py directly. But even with that fixed, the TWO series can
  // legitimately disagree (95/83 on the 126-session count vs whatever the
  // 250-session count reads for the same date) because they measure different
  // windows — not a bug in either calculation alone, just two names for two
  // different things. Per the owner's instruction ("both use ONE source — the
  // payload's breadth newHighs/newLows series unless it is demonstrably
  // wrong"): the 126-session series is the one already on screen in Block 5,
  // so THIS is the "one source" — the MBI's nhnl column, score, day colour and
  // day score are recomputed HERE, client-side, from that same series (dates
  // matched 1:1 against `breadth.dates`), rather than trusting mbiDays' own
  // (differently-windowed) nhnl. Recomputing needs the FULL history, not just
  // the last 20 rows, because `carried` folds forward from day to day (mbi.py
  // compute_mbi's own rule, ported verbatim below) — patching only the visible
  // 20 would misstate every carried day's colour.
  function bcMbiNhNlRule(nh, nl) {
    if (!isNum(nh) || !isNum(nl)) return { score: 0, colour: "WHITE" };
    if (nl <= 0) {
      var s = nh > 0 ? 1 : 0;
      return { score: s, colour: s === 1 ? "GREEN" : "WHITE" };
    }
    if (nh >= 2 * nl) return { score: 1, colour: "GREEN" };
    if (nl > nh) return { score: -1, colour: "RED" };
    return { score: 0, colour: "WHITE" };
  }
  var MBI_SIX_KEYS = ["r10", "r20", "r50", "r200", "nhnl", "r45"];
  function bcReconcileMbiDays(days, breadth) {
    if (!Array.isArray(days) || !days.length) return days;
    var dates = (breadth && breadth.dates) || [];
    var nhSeries = (breadth && breadth.series && breadth.series.newHighs) || [];
    var nlSeries = (breadth && breadth.series && breadth.series.newLows) || [];
    var dateIdx = {};
    for (var i = 0; i < dates.length; i++) dateIdx[dates[i]] = i;
    var prevColour = null;
    return days.map(function (day) {
      var idx = day && day.date && dateIdx.hasOwnProperty(day.date) ? dateIdx[day.date] : -1;
      var nh = idx >= 0 && isNum(nhSeries[idx]) ? nhSeries[idx] : null;
      var nl = idx >= 0 && isNum(nlSeries[idx]) ? nlSeries[idx] : null;
      var rule = bcMbiNhNlRule(nh, nl);
      var scores = {}, colours = {};
      for (var k = 0; k < MBI_SIX_KEYS.length; k++) {
        var key = MBI_SIX_KEYS[k];
        scores[key] = (day.scores && isNum(day.scores[key])) ? day.scores[key] : 0;
        colours[key] = (day.colours && day.colours[key]) || "WHITE";
      }
      scores.nhnl = rule.score;
      colours.nhnl = rule.colour;
      var score = 0;
      for (var k2 = 0; k2 < MBI_SIX_KEYS.length; k2++) score += scores[MBI_SIX_KEYS[k2]];
      var nRed = 0;
      for (var k3 = 0; k3 < MBI_SIX_KEYS.length; k3++) if (colours[MBI_SIX_KEYS[k3]] === "RED") nRed++;
      var dayColour, carried;
      if (score >= 3) { dayColour = "GREEN"; carried = false; }
      else if (score <= -3) { dayColour = "RED"; carried = false; }
      else { dayColour = prevColour || "WHITE"; carried = true; }
      prevColour = dayColour;
      var cols = Object.assign({}, day.cols || {});
      return Object.assign({}, day, {
        scores: scores, colours: colours, cols: cols, score: score,
        dayColour: dayColour, carried: carried, warning: nRed >= 3, redColumns: nRed,
        nhnlPair: (isNum(nh) && isNum(nl)) ? { nh: nh, nl: nl } : null,
      });
    });
  }

  // ── DOM build ─────────────────────────────────────────────────────────────
  // ── Block 1: MBI Table ──────────────────────────────────────────────────
  function buildMbiTable(inst) {
    var sec = el("section", "bc-block bc-block-mbi", { "data-block": "mbi" });
    var head = el("div", "bc-block-head");
    head.appendChild(el("div", "bc-block-title", { text: "1. Market breadth index (MBI) · last 20 sessions" }));
    head.appendChild(el("div", "bc-block-desc", { text: "The daily score combines six published breadth measures: shares above or below the 10-, 20-, 50-, and 200-day averages; new highs versus new lows; and stocks up at least 4.5%. A score of +3 or more is GREEN. A score of −3 or less is RED. Other scores keep the prior colour. Three or more red measures raise a WARNING." }));
    sec.appendChild(head);

    var rawDays = (inst.breadth && inst.breadth.mbiDays) || (typeof DATA !== "undefined" && (DATA.breadth && DATA.breadth.mbiDays || DATA.mbiDays)) || [];
    // Owner-gate defect 3: reconcile the NH-vs-NL column (and everything that
    // folds from it — score/day colour/carried/warning) against the SAME
    // breadth.series the Block 5 NH−NL panel already reads, over the FULL
    // history so `carried` chains correctly (see bcReconcileMbiDays above).
    // Claude review 2026-09-27: do NOT rescore from the NH-NL panel's series (a
    // 6-month window) — the MBI column is defined on 52-week highs/lows and is scored
    // once, in tools/mbi.py, so TODAY (which reads the same mbiDays) cannot disagree
    // with this table. Only attach the 52-week counts for display.
    var days = rawDays.map(function (d) {
      var c = (d && d.cols) || {};
      var nh = c.nhnlNh, nl = c.nhnlNl;
      var o = Object.assign({}, d);
      o.nhnlPair = (isNum(nh) && isNum(nl)) ? { nh: nh, nl: nl } : null;
      return o;
    });
    inst.mbiDays = days;
    var recent = days.slice(-20).reverse();
    var tableWrap = el("div", "bc-mbi-table-wrap");
    var tbl = el("table", "bc-mbi-table");
    var thead = el("thead");
    var trh = el("tr");
    var headers = ["Date", "above 10-day avg", "above 20-day avg", "above 50-day avg", "above 200-day avg", "new highs vs new lows", "up 4.5% or more", "score", "colour", "warning"];
    for (var h = 0; h < headers.length; h++) {
      trh.appendChild(el("th", null, { text: headers[h] }));
    }
    thead.appendChild(trh);
    tbl.appendChild(thead);

    var tbody = el("tbody");
    for (var d = 0; d < recent.length; d++) {
      var row = recent[d];
      var tr = el("tr", "bc-mbi-row");
      tr.appendChild(el("td", "bc-mbi-date num", { text: row.date || "—" }));
      var cols = row.cols || {};
      var colColours = row.colours || {};
      var colKeys = [
        { k: "r10", fmt: function(v){ return isNum(v) ? Math.round(v) : "—"; } },
        { k: "r20", fmt: function(v){ return isNum(v) ? Math.round(v) : "—"; } },
        { k: "r50", fmt: function(v){ return isNum(v) ? Math.round(v) : "—"; } },
        { k: "r200", fmt: function(v){ return isNum(v) ? Math.round(v) : "—"; } },
        { k: "r45", fmt: function(v){ return isNum(v) ? Math.round(v) : "—"; } }
      ];
      for (var ck = 0; ck < colKeys.length; ck++) {
        var key = colKeys[ck].k;
        var valStr = colKeys[ck].fmt(cols[key]);
        var colState = String(colColours[key] || "WHITE").toLowerCase();
        var td = el("td", "bc-mbi-cell num bc-mbi-" + colState, { text: valStr });
        tr.appendChild(td);
        // the NH-vs-NL cell sits between r200 and r45 (the header order is
        // unchanged) — Owner-gate defect 3: shown as the actual "NH / NL"
        // pair (never a bare "—"), coloured/scored by bcReconcileMbiDays above.
        if (key === "r200") {
          var pair = row.nhnlPair;
          var nhnlState = String((row.colours && row.colours.nhnl) || "WHITE").toLowerCase();
          // A bare "—" reads as a rendering gap; older sessions genuinely lack this
          // pair because the 52-week high/low window needs >=200 sessions of
          // history per stock (item 4, 2026-09-27) — say so with "n/a" + a title,
          // never a silent dash. Data untouched: nh/nl are shown whenever present.
          var nhnlTxt = pair ? (pair.nh + " / " + pair.nl) : "n/a";
          var nhnlTitle = pair
            ? ("new highs " + pair.nh + " vs new lows " + pair.nl + " (breadth.series.newHighs/newLows, the same count as the NH−NL panel below) — NH ≥ 2×NL green, NL > NH red, else white")
            : "52-week high/low needs 200+ sessions of history per stock — not yet available for this session (no matching date in breadth.series)";
          var nhnlTd = el("td", "bc-mbi-cell num bc-mbi-" + nhnlState, { text: nhnlTxt });
          nhnlTd.title = nhnlTitle;
          tr.appendChild(nhnlTd);
        }
      }
      var scStr = isNum(row.score) ? (row.score > 0 ? "+" + row.score : String(row.score)) : "—";
      tr.appendChild(el("td", "bc-mbi-score num", { text: scStr }));
      var dc = String(row.dayColour || "WHITE").toLowerCase();
      var dcCell = el("td", "bc-mbi-daycol bc-mbi-" + dc);
      dcCell.appendChild(el("span", "bc-mbi-daycol-word", { text: row.dayColour || "WHITE" }));
      // "(carried)" as its own block line under the colour word, not appended
      // inline on the same baseline — audit 2026-09-27 flagged every
      // "<COLOUR> x (carried)" pair as an overlap (the 9px inline span sat on
      // the same line as the colour word with no vertical gap).
      if (row.carried) dcCell.appendChild(el("span", "bc-mbi-carried", { text: "(carried)" }));
      tr.appendChild(dcCell);
      var warnCell = el("td", "bc-mbi-warn", { text: row.warning ? "⚠ WARNING" : "—" });
      if (row.warning) warnCell.classList.add("is-warn");
      tr.appendChild(warnCell);

      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    tableWrap.appendChild(tbl);
    sec.appendChild(tableWrap);
    sec.appendChild(el("div", "bc-mbi-bullet-note", { text: "Selected session. Ratios compare stocks above with stocks below each moving average, then multiply by 100. Scales expand to fit the values. Highs and lows are shown as separate 52-week counts." }));
    var bullets = el("div", "bc-mbi-bullets", { role: "group", "aria-label": "Selected-session MBI values and thresholds" });
    var bulletDefs = [
      { key: "r10", label: "10-day avg: above / below ×100", min: 100, marks: [50, 75] },
      { key: "r20", label: "20-day avg: above / below ×100", min: 100, marks: [50, 75] },
      { key: "r50", label: "50-day avg: above / below ×100", min: 100, marks: [60, 85] },
      { key: "r200", label: "200-day avg: above / below ×100", min: 100, marks: [60, 85] },
      { key: "nhnl", label: "52-week new highs / lows", pair: true },
      { key: "r45", label: "+4.5% movers: up / down ×100", min: 400, marks: [50, 200, 400] }
    ];
    inst.mbiBulletNodes = [];
    bulletDefs.forEach(function (def) {
      var item = el("div", "bc-mbi-bullet", { "data-key": def.key });
      var label = el("span", "bc-mbi-bullet-label", { text: def.label });
      var value = el("span", "bc-mbi-bullet-value num", { text: "n/a" });
      var track = el("span", "bc-mbi-bullet-track", { "aria-hidden": "true" });
      var fill = el("span", "bc-mbi-bullet-fill");
      track.appendChild(fill);
      var marks = [];
      (def.marks || []).forEach(function (mark) {
        var tick = el("i", "bc-mbi-bullet-mark", { "data-value": String(mark) });
        tick.title = "Reference " + mark;
        marks.push(tick);
        track.appendChild(tick);
      });
      var pairFill = null;
      if (def.pair) {
        pairFill = el("span", "bc-mbi-bullet-pair");
        pairFill.appendChild(el("i", "bc-mbi-bullet-nh"));
        pairFill.appendChild(el("i", "bc-mbi-bullet-nl"));
        track.appendChild(pairFill);
      }
      item.appendChild(label);
      item.appendChild(value);
      item.appendChild(track);
      bullets.appendChild(item);
      inst.mbiBulletNodes.push({ def: def, item: item, value: value, track: track, fill: fill, marks: marks, pairFill: pairFill });
    });
    sec.appendChild(bullets);
    return sec;
  }

  function updateMbiBullets(inst, date) {
    if (!inst.mbiBulletNodes) return;
    var day = (inst.mbiDays || []).find(function (d) { return d && d.date === date; });
    inst.mbiBulletNodes.forEach(function (node) {
      var def = node.def;
      node.item.classList.remove("is-green", "is-red", "is-orange");
      node.fill.style.width = "0%";
      if (node.pairFill) {
        node.pairFill.children[0].style.width = "0%";
        node.pairFill.children[1].style.width = "0%";
      }
      node.marks.forEach(function (mark) { mark.style.left = "0%"; });
      if (!day || !day.cols) {
        node.value.textContent = "n/a · not published for selected date";
        node.item.title = "No MBI row matches the selected session.";
        return;
      }
      var colour = String((day.colours || {})[def.key] || "").toLowerCase();
      if (["green", "red", "orange"].indexOf(colour) >= 0) node.item.classList.add("is-" + colour);
      if (def.pair) {
        var nh = day.cols.nhnlNh, nl = day.cols.nhnlNl;
        if (!isNum(nh) || !isNum(nl)) {
          node.value.textContent = "n/a · 52W counts unavailable";
          node.item.title = "52-week new-high and new-low counts are unavailable for this date.";
          return;
        }
        var pairMax = Math.max(1, nh, nl);
        var netText = isNum(day.cols.nhnl) ? (day.cols.nhnl > 0 ? "+" : "") + day.cols.nhnl : "n/a";
        node.value.textContent = nh + " NH / " + nl + " NL · net " + netText;
        node.pairFill.children[0].style.width = (nh / pairMax * 100) + "%";
        node.pairFill.children[1].style.width = (nl / pairMax * 100) + "%";
        node.item.title = nh + " new 52-week highs / " + nl + " new 52-week lows; net " + netText + "; existing MBI colour: " + (day.colours.nhnl || "unavailable");
        return;
      }
      var raw = day.cols[def.key];
      if (!isNum(raw)) {
        node.value.textContent = "n/a · ratio unavailable";
        node.item.title = (day.reasons && day.reasons[def.key]) || "Ratio not published for selected date.";
        return;
      }
      var step = def.min === 400 ? 100 : 25;
      var max = Math.ceil(Math.max(def.min, raw) / step) * step;
      node.value.textContent = raw.toFixed(2) + " · 0–" + max;
      node.fill.style.width = (Math.min(100, raw / max * 100)) + "%";
      node.marks.forEach(function (mark) { mark.style.left = (Number(mark.getAttribute("data-value")) / max * 100) + "%"; });
      node.item.title = def.label + ": " + raw.toFixed(2) + "; displayed scale 0–" + max + "; classification supplied by the published MBI payload.";
    });
  }

  // ── DOM build (8 blocks per Desk V2 §5) ───────────────────────────────────
  function buildDom(inst) {
    var root = el("div", "bc-root bc-blocks");
    inst.rootEl = root;

    var head = el("div", "bc-head");
    /* V1-C (2026-10-07, amateur-comprehension pass): "BREADTH COMMAND" was an all-caps
       internal name for the screen, and the screen header directly above it already says
       "Breadth" with a one-sentence purpose. frontend-design's tell list rules out
       all-caps labels that carry no information. The anchor stays, at the same size and
       weight; only the shouting goes. */
    head.appendChild(el("span", "bc-title", { text: "Market breadth" }));
    var dates = inst.breadth.dates || [];
    head.appendChild(el("span", "bc-sub", {
      /* V1-C (2026-10-07, amateur-comprehension pass): a date range is not a middle-dot
         chain and the "→" is a frontend-design tell. Same count, same two dates. */
      text: dates.length + " recorded sessions, from " + (dates[0] || "—") + " to " + (dates[dates.length - 1] || "—")
    }));
    inst.stateNode = el("span", "bc-state", { text: "today" });
    head.appendChild(inst.stateNode);
    inst.dateNode = el("span", "bc-date", { text: "—" });
    head.appendChild(inst.dateNode);
    inst.pinBtn = el("button", "bc-pin", { type: "button", "aria-pressed": "false" });
    inst.pinBtn.setAttribute("title", "Keep the scrubbed date after you let go of the heartbeat");
    inst.pinBtn.appendChild(el("span", "bc-pin-label", { text: "pin date" }));
    head.appendChild(inst.pinBtn);
    root.appendChild(head);

    function blockCard(num, title, desc, cls) {
      var sec = el("section", "bc-block " + (cls || ""));
      var h = el("div", "bc-block-head");
      h.appendChild(el("div", "bc-block-title", { text: num + ". " + title }));
      if (desc) h.appendChild(el("div", "bc-block-desc", { text: desc }));
      sec.appendChild(h);
      return sec;
    }

    // Block 1: MBI Table
    root.appendChild(buildMbiTable(inst));

    // Block 2: % Above 50 DMA & % Above 200 DMA
    var b2 = blockCard(2, "% ABOVE 50-DAY & 200-DAY AVERAGES",
      "Share of stocks above their 50-day and 200-day moving averages. Above 50% means more than half of the stocks are above that average.",
      "bc-block-dma");
    var cvDma = el("canvas", "bc-cv bc-cv-heartbeat", { "data-instr": "heartbeat", tabindex: "0", role: "img",
      aria: "Market heartbeat — % of stocks above their 50-day and 200-day averages" });
    inst.canvases.heartbeat = cvDma;
    b2.appendChild(cvDma);
    root.appendChild(b2);

    // Block 3: XP Line with Band Shading
    var b3 = blockCard(3, "EXPANSION POTENTIAL (XP) · MIDSMALLCAP 400",
      "XP measures breadth energy and thrust intensity. LOW (< 15) · BUILDING (15–40) · STRONG (40–100) · EXTREME (≥ 100).",
      "bc-block-xp");
    var cvXp = el("canvas", "bc-cv bc-cv-xp", { "data-instr": "xp", role: "img", aria: "XP line chart with band shading" });
    inst.canvases.xp = cvXp;
    b3.appendChild(cvXp);
    inst.xpReadout = el("div", "bc-current-readout", { "aria-live": "polite", "aria-label": "Selected-session XP dial value" });
    b3.appendChild(inst.xpReadout);
    root.appendChild(b3);

    // Block 4: Stockbee 5-day / 10-day Ratio Lines
    var b4 = blockCard(4, "STOCKBEE 5-DAY & 10-DAY RATIOS",
      "Ratio of stocks up 4% or more to stocks down over 5 and 10 days. A value above 1.0 means more strong rises than declines.",
      "bc-block-ratios");
    var cvRatios = el("canvas", "bc-cv bc-cv-ratios", { "data-instr": "ratios", role: "img", aria: "Stockbee 5-day and 10-day ratio lines with 1.0 reference" });
    inst.canvases.ratios = cvRatios;
    b4.appendChild(cvRatios);
    inst.ratioReadout = el("div", "bc-current-readout", { "aria-live": "polite", "aria-label": "Current 5-day and 10-day mover ratios" });
    b4.appendChild(inst.ratioReadout);
    root.appendChild(b4);

    // Block 5: NH − NL Bars + Fosback High-Low Logic Index
    var b5 = blockCard(5, "6-MONTH NEW HIGHS & LOWS · FOSBACK HL LOGIC",
      "Bars count new 6-month highs (green) and lows (red). MBI uses 52-week counts. Fosback HL Logic is the 10-day average of the lower count (NH or NL); it can flag distribution when both counts rise.",
      "bc-block-nhnl");
    var cvNhnl = el("canvas", "bc-cv bc-cv-nhnl", { "data-instr": "nhnl", role: "img", aria: "6-month new highs and new lows with Fosback HL Logic index" });
    inst.canvases.nhnl = cvNhnl;
    b5.appendChild(cvNhnl);
    root.appendChild(b5);

    // Block 6: McClellan Oscillator (RANA)
    var b6 = blockCard(6, "MCCLELLAN OSCILLATOR (RANA)",
      "A ratio-adjusted measure of market breadth. Above zero means advancing breadth. Ongoing divergence can warn that the trend is weakening.",
      "bc-block-mcc");
    var svg = svgNode("svg", {
      "class": "bc-mcc-svg", viewBox: "0 0 " + MCC_VB_W + " " + MCC_VB_H,
      preserveAspectRatio: "none", role: "img", "data-instr": "mcclellan",
      "aria-label": "McClellan oscillator"
    });
    inst.mccSvg = svg;
    inst.mccPaths = {};
    inst.mccPaths.guideHi = svgNode("line", { "class": "bc-mcc-guide", x1: 0, y1: 0, x2: MCC_VB_W, y2: 0 });
    inst.mccPaths.guideLo = svgNode("line", { "class": "bc-mcc-guide", x1: 0, y1: 0, x2: MCC_VB_W, y2: 0 });
    inst.mccPaths.zero = svgNode("line", { "class": "bc-mcc-zero", x1: 0, y1: MCC_VB_H / 2, x2: MCC_VB_W, y2: MCC_VB_H / 2 });
    inst.mccPaths.pos = svgNode("path", { "class": "bc-mcc-pos", d: "" });
    inst.mccPaths.neg = svgNode("path", { "class": "bc-mcc-neg", d: "" });
    inst.mccPaths.line = svgNode("path", { "class": "bc-mcc-line", d: "", "vector-effect": "non-scaling-stroke" });
    inst.mccPaths.guideHiK = svgNode("text", { "class": "bc-mcc-guide-k", x: 6, y: 0, text: "+100" });
    inst.mccPaths.guideLoK = svgNode("text", { "class": "bc-mcc-guide-k", x: 6, y: 0, text: "−100" });
    var mccOrder = ["guideHi", "guideLo", "guideHiK", "guideLoK", "zero", "pos", "neg", "line"];
    for (var mo = 0; mo < mccOrder.length; mo++) svg.appendChild(inst.mccPaths[mccOrder[mo]]);
    b6.appendChild(svg);
    var mccDatesRow = el("div", "bc-axis-dates");
    inst.mccDateFirst = el("span", "bc-axis-date", { text: "—" });
    inst.mccDateMid = el("span", "bc-axis-date", { text: "—" });
    inst.mccDateLast = el("span", "bc-axis-date", { text: "—" });
    mccDatesRow.appendChild(inst.mccDateFirst);
    mccDatesRow.appendChild(inst.mccDateMid);
    mccDatesRow.appendChild(inst.mccDateLast);
    b6.appendChild(mccDatesRow);
    inst.mccWindowNode = el("span", "bc-window", { text: "" });
    b6.appendChild(inst.mccWindowNode);
    root.appendChild(b6);

    // Block 7: Sector Participation Strip
    var sa = inst.breadth.sectorAbove50;
    inst.sector = null;
    if (sa && sa.sectors && ((sa.dates || []).length > 0)) {
      var b7 = blockCard(7, "SECTOR SHARE · ABOVE 50-DAY AVERAGE",
        "Each cell shows the share of panel rows above their 50-day average on a recorded session. Older dates use today’s sector labels. This panel and the market measure can count different stocks. Badges show n = the latest sample count.",
        "bc-block-sector");
      var secWrap = el("div", "bc-sector", { "data-instr": "sector" });
      var win = sectorWindow(sa);
      var srows = sectorRows(sa);
      var rowsWrap = el("div", "bc-sector-rows", { role: "group",
        aria: "Sector participation history — one row per sector, one column per recorded session for the last 60" });
      inst.sector = { sa: sa, win: win, rows: srows, rowNodes: [], cellNodes: [], valNodes: [], detail: null };
      for (var sri = 0; sri < srows.length; sri++) {
        var sr = srows[sri];
        var srowEl = el("div", "bc-sector-row", {
          "data-sector": sr.name,
          "data-latest": isNum(sr.pct) ? String(f2(sr.pct)) : "",
          "data-latest-i": String(sr.i)
        });
        // A real span (not a bare text node) for the label so overflow:hidden +
        // min-width:0 clip ITS OWN layout box in the flex row below — a bare
        // text node's bounding rect stays full-width even when visually
        // ellipsis-clipped, which is what made every long sector name's box
        // measure as overlapping the "n=" badge (audit 2026-09-27).
        var nameEl = el("span", "bc-sector-name", { title: sr.name });
        nameEl.appendChild(el("span", "bc-sector-label", { text: sr.name }));
        var nBadge = el("i", "bc-sector-n num", { text: isNum(sr.n) ? "n=" + sr.n : "n=—" });
        nBadge.title = "latest non-null sample count";
        nameEl.appendChild(nBadge);
        srowEl.appendChild(nameEl);
        var cellsEl = el("div", "bc-sector-cells");
        var arr = (sa.sectors[sr.name] || []);
        for (var sj = 0; sj < win.n; sj++) {
          var sv = arr[sj];
          var col = sectorCellColour(sv);
          var cell = el("span", "bc-sector-cell" + (col ? "" : " is-null"), {
            "data-i": String(sj),
            "data-pct": isNum(sv) ? String(f2(sv)) : "",
            role: "button", tabindex: "0", aria: sectorCellTitle(sa, sr.name, sj)
          });
          if (col && cell.style) cell.style.background = col.css;
          cell.title = sectorCellTitle(sa, sr.name, sj);
          (function (sectorName, sessionIndex, cellNode) {
            function selectCell(e) {
              if (e && e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
              if (e && e.preventDefault) e.preventDefault();
              inst.sector.detail.kind.value = "sector";
              inst.sector.detail.group.value = sectorName;
              var date = win.dates[sessionIndex];
              var globalIndex = ((inst.breadth.dates || []).indexOf(date));
              if (globalIndex >= 0 && inst.controller) {
                inst.controller.setPin(true);
                inst.controller.scrub(globalIndex);
              } else renderBreadthDetail(inst, date);
            }
            cellNode.addEventListener("click", selectCell);
            cellNode.addEventListener("keydown", selectCell);
          })(sr.name, sj, cell);
          cellsEl.appendChild(cell);
          inst.sector.cellNodes.push(cell);
        }
        srowEl.appendChild(cellsEl);
        var valEl = el("span", "bc-sector-val num", { text: isNum(sr.pct) ? f2(sr.pct) + "%" : "—" });
        srowEl.appendChild(valEl);
        inst.sector.valNodes.push(valEl);
        inst.sector.rowNodes.push(srowEl);
        rowsWrap.appendChild(srowEl);
      }
      inst.sectorCursor = el("div", "bc-sector-cursor", { "data-i": "-1" });
      rowsWrap.appendChild(inst.sectorCursor);
      secWrap.appendChild(rowsWrap);
      var secDatesRow = el("div", "bc-axis-dates");
      secDatesRow.appendChild(el("span", "bc-axis-date", { text: dateLabelDDMon(win.dates[0]) }));
      secDatesRow.appendChild(el("span", "bc-axis-date", { text: dateLabelDDMon(win.dates[Math.floor(win.n / 2)]) }));
      secDatesRow.appendChild(el("span", "bc-axis-date", { text: dateLabelDDMon(win.dates[win.n - 1]) }));
      secWrap.appendChild(secDatesRow);
      inst.sectorWindowNode = el("span", "bc-window", { text: "" });
      secWrap.appendChild(inst.sectorWindowNode);
      appendBreadthDetail(inst, secWrap, srows);
      b7.appendChild(secWrap);
      root.appendChild(b7);
    }
    if (!inst.sector && inst.breadth.market50Detail) {
      var marketDetailCard = blockCard(7, "MARKET STOCKS · ABOVE 50-DAY AVERAGE",
        "Filter the same stocks used by the market measure. Move the main chart cursor to change date. Missing sector-panel data does not hide this market view.",
        "bc-block-market-detail");
      appendBreadthDetail(inst, marketDetailCard, []);
      root.appendChild(marketDetailCard);
    }

    // Block 8: Regime Timeline
    var b8 = blockCard(8, "MARKET REGIME TIMELINE",
      "Daily classification from market regime engine. Replaces the regime clock with a linear chronological timeline.",
      "bc-block-regime");
    inst.clockLine1 = el("div", "bc-clock-line bc-clock-head", { text: "—" });
    b8.appendChild(inst.clockLine1);
    var timeline = el("div", "bc-clock-timeline", { role: "img", aria: "Regime timeline" });
    var track = el("div", "bc-clock-track");
    inst.clockSegs = [];
    for (var ci = 0; ci < CLOCK_N; ci++) {
      var seg = el("span", "bc-seg bc-seg-null", { "data-i": String(ci), "data-regime": "" });
      track.appendChild(seg);
      inst.clockSegs.push(seg);
    }
    timeline.appendChild(track);
    var datesRow = el("div", "bc-clock-dates");
    inst.clockDateFirst = el("span", "bc-clock-date bc-clock-date-first", { text: "—" });
    inst.clockDateMid = el("span", "bc-clock-date bc-clock-date-mid", { text: "—" });
    inst.clockDateLast = el("span", "bc-clock-date bc-clock-date-last", { text: "—" });
    datesRow.appendChild(inst.clockDateFirst);
    datesRow.appendChild(inst.clockDateMid);
    datesRow.appendChild(inst.clockDateLast);
    timeline.appendChild(datesRow);
    b8.appendChild(timeline);
    b8.appendChild(el("div", "bc-clock-legend", { text: "■ BULL   ■ CHOP   ■ BEAR   ▨ no data" }));
    inst.clockLine2 = el("div", "bc-clock-line", { text: "—" });
    b8.appendChild(inst.clockLine2);
    root.appendChild(b8);

    // Stubs for off-DOM canvases and nodes for test harness / unused instruments
    if (!inst.canvases.gauge) inst.canvases.gauge = el("canvas", "bc-cv");
    if (!inst.canvases.river) inst.canvases.river = el("canvas", "bc-cv");
    if (!inst.canvases.ridge) inst.canvases.ridge = el("canvas", "bc-cv");
    for (var li = 0; li < LAMP_KEYS.length; li++) {
      var lk = LAMP_KEYS[li];
      if (!inst.lampNodes[lk]) {
        var lamp = el("div", "bc-lamp", { "data-k": lk, "data-lit": "0" });
        lamp.appendChild(el("i", "bc-dot"));
        lamp.appendChild(el("span", "bc-lamp-k", { text: lk }));
        var nn = el("span", "bc-num bc-lamp-v num", { "data-k": lk });
        lamp.appendChild(nn);
        inst.numNodes[lk] = nn;
        inst.lampNodes[lk] = lamp;
      }
    }
    var allKeys = ["above50dma", "netBreadth", "advances", "declines", "above10dma", "above20dma", "above200dma", "newHighs", "newLows", "netNhNl", "ratio5", "ratio10", "xp"];
    for (var ak = 0; ak < allKeys.length; ak++) {
      var keyName = allKeys[ak];
      if (!inst.numNodes[keyName]) {
        inst.numNodes[keyName] = el("span", "bc-num num", { "data-k": keyName });
      }
    }
    for (var hk in HELP) {
      if (HELP.hasOwnProperty(hk) && !inst.numNodes[hk]) {
        inst.numNodes[hk] = el("span", "bc-num num", { "data-k": hk });
      }
    }

    // Signal/newsprint adds the existing advanced painters as visible panels.
    // Keep the original eight-block sequence above unchanged; these hosts are
    // hidden in the legacy theme and reveal on a theme switch without rebuild.
    var advanced = el("div", "bc-signal-advanced", { "aria-label": "Additional breadth instruments" });
    function addAdvancedCanvas(title, desc, key, aria) {
      var sec = blockCard("", title, desc, "bc-advanced-" + key);
      var cv = inst.canvases[key];
      cv.classList.add("bc-advanced-canvas");
      cv.setAttribute("role", "img");
      cv.setAttribute("aria-label", aria);
      sec.appendChild(cv);
      advanced.appendChild(sec);
      return sec;
    }
    var gaugeCard = addAdvancedCanvas("Net breadth gauge", "Advances minus declines; instrument count, not a percentage.",
      "gauge", "Net breadth gauge from the published advances-minus-declines count series");
    inst.gaugeReadout = el("div", "bc-current-readout", { "aria-live": "polite", "aria-label": "Current net breadth gauge value" });
    gaugeCard.appendChild(inst.gaugeReadout);
    var riverCard = addAdvancedCanvas("Advances / declines · instrument counts",
      "Daily EQ/BE/BZ instruments, ETFs included · rolling 60 sessions · turnover is not published here.",
      "river", "Daily advancing and declining instrument counts; no turnover series");
    inst.riverReadout = el("div", "bc-current-readout", { "aria-live": "polite", "aria-label": "Selected-session daily advancing and declining instrument counts" });
    riverCard.appendChild(inst.riverReadout);
    var ridgeCard = addAdvancedCanvas("Participation ridgelines", "Share above each moving average; sessions with no data remain gaps.",
      "ridge", "Four participation series above 10, 20, 50 and 200 day moving averages");
    inst.ridgeReadout = el("div", "bc-current-readout", { "aria-live": "polite", "aria-label": "Current participation values" });
    ridgeCard.appendChild(inst.ridgeReadout);

    var lamps = blockCard("", "Thrust lamps", "Each lamp lights at or above its own series p90.", "bc-advanced-lamps");
    var lampGrid = el("div", "bc-lamp-grid");
    var lampLabels = {
      up15in5: "15%+ up · 5d", down15in5: "15%+ down · 5d",
      up25in20: "25%+ up · 20d", down25in20: "25%+ down · 20d"
    };
    for (var lj = 0; lj < LAMP_KEYS.length; lj++) {
      var lk = LAMP_KEYS[lj], lampNode = inst.lampNodes[lk];
      var labelNode = lampNode.querySelector ? lampNode.querySelector(".bc-lamp-k") : null;
      if (labelNode) labelNode.textContent = lampLabels[lk];
      lampNode.classList.add("bc-lamp-readable");
      lampGrid.appendChild(lampNode);
    }
    lamps.appendChild(lampGrid);
    advanced.appendChild(lamps);

    var waffles = blockCard("", "Participation waffles", "Each cell represents one percentage point; values follow the selected session.", "bc-advanced-waffles");
    var waffleGrid = el("div", "bc-waffle-grid");
    inst.waffles = [];
    ["above20dma", "above50dma", "above200dma"].forEach(function (key) {
      var item = el("div", "bc-waffle-item");
      /* V1-C (2026-10-07, amateur-comprehension pass): "DMA" is an abbreviation an
         amateur reader has no way to expand from this screen. Key names are unchanged;
         only the words the reader sees become plain. Same three measures, same order. */
      var name = key === "above20dma" ? "Above 20-day average" : key === "above50dma" ? "Above 50-day average" : "Above 200-day average";
      var readoutNode = el("div", "bc-waffle-readout", { text: name + " · n/a" });
      var grid = el("div", "bc-waffle-cells", { role: "img", "aria-label": name + " participation; unavailable" });
      var cells = [];
      for (var wi = 0; wi < 100; wi++) {
        var cell = el("span", "bc-waffle-cell is-na", { "aria-hidden": "true" });
        cells.push(cell);
        grid.appendChild(cell);
      }
      item.appendChild(readoutNode);
      item.appendChild(grid);
      waffleGrid.appendChild(item);
      inst.waffles.push({ key: key, name: name, readout: readoutNode, grid: grid, cells: cells });
    });
    waffles.appendChild(waffleGrid);
    advanced.appendChild(waffles);
    root.appendChild(advanced);

    inst.container.appendChild(root);
  }

  // ── §6.3 interaction wiring ───────────────────────────────────────────────
  function wireScrub(inst) {
    var cv = inst.canvases.heartbeat;
    var ctl = inst.controller;
    if (!cv || !cv.addEventListener) return;
    function idxFromEvent(e) {
      var rect = (cv.getBoundingClientRect) ? cv.getBoundingClientRect() : { left: 0, width: inst.geo.meta.heartbeat.w };
      var w = rect.width || inst.geo.meta.heartbeat.w || 1;
      return indexFromX(num(e.clientX) - num(rect.left), w, (inst.breadth.dates || []).length);
    }
    cv.addEventListener("pointerdown", function (e) {
      if (e.preventDefault) e.preventDefault();
      ctl.begin();
      ctl.scrub(idxFromEvent(e));
      if (cv.setPointerCapture && e.pointerId !== undefined) { try { cv.setPointerCapture(e.pointerId); } catch (err) {} }
    });
    cv.addEventListener("pointermove", function (e) {
      if (!ctl.isDragging()) return;
      ctl.scrub(idxFromEvent(e));
    });
    var end = function () { if (ctl.isDragging()) ctl.end(); };
    cv.addEventListener("pointerup", end);
    cv.addEventListener("pointercancel", end);
    // keyboard: arrows scrub and hold (equivalent of holding a drag), Esc releases
    cv.addEventListener("keydown", function (e) {
      var n = (inst.breadth.dates || []).length;
      if (!n) return;
      var cur = ctl.activeIndex();
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        if (e.preventDefault) e.preventDefault();
        if (!ctl.isPinned()) ctl.setPin(true);
        ctl.scrub(clamp(num(cur) + (e.key === "ArrowLeft" ? -1 : 1), 0, n - 1));
      } else if (e.key === "Home" || e.key === "End") {
        if (e.preventDefault) e.preventDefault();
        if (!ctl.isPinned()) ctl.setPin(true);
        ctl.scrub(e.key === "Home" ? 0 : n - 1);
      } else if (e.key === "Escape") {
        ctl.setPin(false);
      }
    });
    if (inst.pinBtn && inst.pinBtn.addEventListener) {
      inst.pinBtn.addEventListener("click", function () { ctl.togglePin(); });
    }
    // B1: hovering the dial prints that session's up45 · down45 · p10 · p20 (from
    // series.xp_inputs) — the hover reads the SESSION UNDER THE POINTER and changes
    // TEXT only: it never moves the needle and never schedules a paint.
    var xpCv = inst.canvases.xp;
    if (xpCv && xpCv.addEventListener) {
      var xpHover = function (e) {
        var rect = (xpCv.getBoundingClientRect) ? xpCv.getBoundingClientRect() : { left: 0, width: inst.geo.meta.xp.w };
        var w = rect.width || inst.geo.meta.xp.w || 1;
        var i = indexFromX(num(e.clientX) - num(rect.left), w, (inst.breadth.dates || []).length);
        var txt = xpHoverText(inst.breadth, i);
        setText(inst.xpHoverNode, txt);
        xpCv.title = txt + " · " + XP_SURVIVOR_NOTE;
      };
      xpCv.addEventListener("pointermove", xpHover);
      xpCv.addEventListener("pointerleave", function () {
        var txt = xpHoverText(inst.breadth, inst.controller.activeIndex());
        setText(inst.xpHoverNode, txt);
        xpCv.title = txt + " · " + XP_SURVIVOR_NOTE;
      });
    }
  }

  // ── instance lifecycle ────────────────────────────────────────────────────
  // ── injected CSS (this file may only touch ui/js/breadth_command.js — never
  // ui/css/app.css) — every rule a 2026-09-25 defect fix needed that plain
  // element/attribute changes couldn't cover on their own: the sector name/n
  // column split, the regime timeline (replaces the old rotated-ring CSS), the
  // heartbeat legend line and the ratio-dial pin marker have no room to move.
  // Idempotent: the tag is created once per document and reused on re-render.
  function injectV2Styles() {
    if (!doc || !doc.head || !doc.getElementById) return;
    if (doc.getElementById("bc-v2-fixes")) return;
    var style = doc.createElement("style");
    style.id = "bc-v2-fixes";
    style.textContent = [
      /* B4 sector strip: flexbox (not absolute+padding) so the truncated label's
         OWN box shrinks to its clipped width instead of a text node whose layout
         box still reports the full untruncated width underneath an
         absolutely-positioned "n=" badge (audit 2026-09-27: 12/12 sector rows
         flagged as name-x-n overlaps, and the label was invisible — ink-2 was
         resolving to the dark-theme grey, ~1.6:1 on newsprint). Both children
         get an explicit ink colour here so newsprint rendering never depends on
         app.css's (not-yet-landed) signal-theme token block. */
      ".bc-sector-name{display:flex;align-items:center;gap:4px;box-sizing:border-box;}",
      ".bc-sector-label{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#121212;}",
      ".bc-sector-n{flex:0 0 auto;width:34px;text-align:right;white-space:nowrap;color:#6B6558;position:static;transform:none;}",
      /* heartbeat: one-line legend under the hero explaining the background bands
         (defect 5). */
      ".bc-heartbeat-legend{font-size:var(--fs-micro,10px);color:var(--ink-3,#8b98a6);margin-top:3px;}",
      /* regime clock: horizontal timeline replacing the rotated 60-segment ring
         (defect 3) — oldest cell left, newest cell right, date labels under the
         first/middle/last cell, legend line below. */
      ".bc-clock-head{margin-bottom:4px;}",
      ".bc-clock-timeline{margin:4px 0 2px;}",
      ".bc-clock-track{display:flex;align-items:stretch;height:22px;border-radius:3px;overflow:hidden;gap:1px;background:var(--panel,#0d131a);}",
      ".bc-clock-track{position:relative;}",
      ".bc-clock-track .bc-seg{position:static;inset:auto;flex:1 1 0;display:block;min-width:1px;animation:none;}",
      ".bc-clock-track .bc-seg-bull{background:var(--positive,#3fbf7f);}",
      ".bc-clock-track .bc-seg-chop{background:var(--caution,#f2b84b);}",
      ".bc-clock-track .bc-seg-bear{background:var(--negative,#f0616d);}",
      ".bc-clock-track .bc-seg-null{background:repeating-linear-gradient(45deg,var(--ink-muted,#6b7785) 0 2px,var(--panel,#0d131a) 2px 4px);}",
      ".bc-clock-dates{display:flex;justify-content:space-between;font-size:var(--fs-micro,10px);color:var(--ink-3,#8b98a6);margin-top:2px;}",
      ".bc-clock-date-mid{flex:1;text-align:center;}",
      ".bc-clock-date-last{text-align:right;}",
      ".bc-clock-legend{font-size:var(--fs-micro,10px);color:var(--ink-3,#8b98a6);margin-top:3px;}",
      'html[data-theme="signal"] .bc-clock-line{color:var(--sig-ink);font:600 11px/1.35 var(--font-num);white-space:normal;overflow-wrap:anywhere;opacity:1;}',
      ".bc-mbi-bullet-note{padding:8px 10px 0;color:var(--ink-3,#58616d);font:600 11px/1.35 var(--font-num,monospace);}",
      ".bc-mbi-bullets{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px 12px;padding:8px 10px;color:var(--ink,#121212);}",
      ".bc-mbi-bullet{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:3px 8px;min-width:0;color:var(--ink,#121212);}",
      ".bc-mbi-bullet-label,.bc-mbi-bullet-value{font:600 11px/1.25 var(--font-num,monospace);}",
      ".bc-mbi-bullet-value{text-align:right;white-space:nowrap;}",
      ".bc-mbi-bullet-track{position:relative;grid-column:1/-1;display:block;height:8px;background:var(--panel,#f1eee6);border:1px solid var(--ink-muted,#6b7785);overflow:hidden;}",
      ".bc-mbi-bullet-fill{display:block;height:100%;background:var(--ink-muted,#6b7785);}",
      ".bc-mbi-bullet-mark{position:absolute;top:-2px;height:10px;border-left:1px solid var(--ink,#121212);}",
      ".bc-mbi-bullet.is-green .bc-mbi-bullet-fill{background:var(--positive,#1b9e69);}",
      ".bc-mbi-bullet.is-red .bc-mbi-bullet-fill{background:var(--negative,#d04452);}",
      ".bc-mbi-bullet.is-orange .bc-mbi-bullet-fill{background:var(--warning,#9b5b08);}",
      ".bc-mbi-bullet-pair{position:absolute;inset:0;display:grid;grid-template-rows:1fr 1fr;}",
      ".bc-mbi-bullet-pair i{display:block;height:100%;}",
      ".bc-mbi-bullet-nh{background:var(--positive,#1b9e69);}",
      ".bc-mbi-bullet-nl{background:var(--negative,#d04452);}",
      ".bc-current-readout{padding:4px 10px 8px;color:var(--ink,#121212);font:600 11px/1.35 var(--font-num,monospace);}",
      /* ratio dial: the pin marker ("▶ 6.2") when a value sits above the fixed
         0→4 domain is drawn on the canvas itself (paintRatios) — no CSS needed,
         listed here only so this block stays the one place every v2 fix lives. */

      /* Newsprint/Signal Brutalism §5.9 (2026-09-27 add-on handoff), applied here
         because app.css carries no [data-theme="signal"] token block yet: every
         instrument panel gets an ink flag header bar (newsprint text on ink),
         hardcoded so it renders correctly whether or not that token block lands
         later. Scoped to html[data-theme="signal"] so the plain/dark build is
         untouched. */
      'html[data-theme="signal"] .bc-block{background:#FFFDF7;border:2px solid #121212;box-shadow:none;}',
      'html[data-theme="signal"] .bc-block-head{background:#121212;margin:0;padding:6px 10px;}',
      'html[data-theme="signal"] .bc-block-title{color:#F4F1EA;text-transform:uppercase;font-weight:700;font-size:13px;letter-spacing:0.04em;}',
      'html[data-theme="signal"] .bc-block-desc{color:#F4F1EA;opacity:1;font-size:11px;line-height:1.3;margin-top:2px;}',

      /* MBI table: every label >=11px (audit: th/daycol at 10px, carried at 9px),
         "(carried)" on its own line so it never shares a baseline with the
         colour word, cell tints at 18% per §5.9 (was 8%). */
      'html[data-theme="signal"] .bc-mbi-table th{font-size:11px;}',
      'html[data-theme="signal"] .bc-mbi-daycol{font-size:11px;}',
      'html[data-theme="signal"] .bc-mbi-daycol-word{display:block;}',
      'html[data-theme="signal"] .bc-mbi-carried{display:block;font-size:11px;color:#6B6558;font-weight:400;margin-top:1px;}',
      'html[data-theme="signal"] .bc-mbi-table td.bc-mbi-green{background:rgba(0,122,80,0.18);color:#007A50;}',
      'html[data-theme="signal"] .bc-mbi-table td.bc-mbi-red{background:rgba(200,16,46,0.18);color:#C8102E;}',
      'html[data-theme="signal"] .bc-mbi-table td.bc-mbi-orange{background:rgba(149,83,0,0.18);color:#955300;}',
      'html[data-theme="signal"] .bc-mbi-warn.is-warn{background:rgba(200,16,46,0.18);color:#C8102E;border-radius:0;}',
      'html[data-theme="signal"] .bc-mbi-bullets{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px 12px;padding:10px;border-top:1px solid var(--sig-muted);}',
      'html[data-theme="signal"] .bc-mbi-bullet{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:3px 8px;min-width:0;color:var(--sig-ink);}',
      'html[data-theme="signal"] .bc-mbi-bullet-label,html[data-theme="signal"] .bc-mbi-bullet-value{font:600 11px/1.25 var(--font-num);}',
      'html[data-theme="signal"] .bc-mbi-bullet-value{text-align:right;white-space:nowrap;}',
      'html[data-theme="signal"] .bc-mbi-bullet-track{position:relative;grid-column:1/-1;display:block;height:8px;background:var(--sig-bone);border:1px solid var(--sig-muted);overflow:hidden;}',
      'html[data-theme="signal"] .bc-mbi-bullet-fill{display:block;height:100%;background:var(--sig-muted);}',
      'html[data-theme="signal"] .bc-mbi-bullet-mark{position:absolute;top:-2px;height:10px;border-left:1px solid var(--sig-ink);}',
      'html[data-theme="signal"] .bc-mbi-bullet.is-green .bc-mbi-bullet-fill{background:var(--sig-up);}',
      'html[data-theme="signal"] .bc-mbi-bullet.is-red .bc-mbi-bullet-fill{background:var(--sig-down);}',
      'html[data-theme="signal"] .bc-mbi-bullet.is-orange .bc-mbi-bullet-fill{background:var(--sig-warn-ink);}',
      'html[data-theme="signal"] .bc-mbi-bullet-pair{position:absolute;inset:0;display:grid;grid-template-rows:1fr 1fr;}',
      'html[data-theme="signal"] .bc-mbi-bullet-pair i{display:block;height:100%;}',
      'html[data-theme="signal"] .bc-mbi-bullet-nh{background:var(--sig-up);}',
      'html[data-theme="signal"] .bc-mbi-bullet-nl{background:var(--sig-down);}',
      'html[data-theme="signal"] .bc-current-readout{padding:4px 10px 8px;color:var(--sig-ink);font:600 11px/1.35 var(--font-num);}',

      /* Sector strip caption / title stay >=11px too (base app.css already sets
         11px for these via --fs-micro=--fs-11, kept here only as a hard floor). */
      'html[data-theme="signal"] .bc-sector-title,html[data-theme="signal"] .bc-sector-caption{font-size:11px;}',
      /* app.css:.bc-axis-dates is 10px (real DOM text: the McClellan and Sector
         Participation date rows — "1 Jul"/"12 Aug"/"25 Sep"/"14 Aug" in the
         2026-09-27 audit's tiny-text list). app.css is owned by another lane
         this wave, so the floor is applied here with !important instead. */
      ".bc-axis-dates{font-size:11px !important;}",
      ".bc-signal-advanced{display:none;}",
      'html[data-theme="signal"] .bc-signal-advanced{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:12px;}',
      'html[data-theme="signal"] .bc-signal-advanced .bc-block{min-width:0;margin:0;background:var(--sig-paper);border:2px solid var(--sig-ink);border-radius:0;box-shadow:none;}',
      'html[data-theme="signal"] .bc-signal-advanced .bc-block-head{background:var(--sig-ink);padding:6px 10px;}',
      'html[data-theme="signal"] .bc-signal-advanced .bc-block-title{color:var(--sig-bone);font-size:13px;line-height:1.25;}',
      'html[data-theme="signal"] .bc-signal-advanced .bc-block-desc{color:var(--sig-bone);font-size:11px;line-height:1.35;opacity:1;}',
      'html[data-theme="signal"] .bc-advanced-ridge,html[data-theme="signal"] .bc-advanced-lamps,html[data-theme="signal"] .bc-advanced-waffles{grid-column:1/-1;}',
      'html[data-theme="signal"] .bc-advanced-canvas{display:block;width:100%;}',
      'html[data-theme="signal"] .bc-lamp-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:10px;}',
      'html[data-theme="signal"] .bc-lamp-readable{min-width:0;background:var(--sig-paper);border:1px solid var(--sig-ink);border-radius:0;}',
      'html[data-theme="signal"] .bc-lamp-readable .bc-lamp-k{font-size:11px;color:var(--sig-ink);line-height:1.25;}',
      'html[data-theme="signal"] .bc-lamp-readable .bc-lamp-v{font-size:12px;color:var(--sig-ink);}',
      'html[data-theme="signal"] .bc-lamp-readable[data-lit="1"] .bc-lamp-k{color:var(--sig-ink);}',
      'html[data-theme="signal"] .bc-waffle-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:10px;}',
      'html[data-theme="signal"] .bc-waffle-item{min-width:0;}',
      'html[data-theme="signal"] .bc-waffle-readout{font:700 11px/1.35 var(--font-num);color:var(--sig-ink);margin-bottom:5px;}',
      'html[data-theme="signal"] .bc-waffle-cells{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:2px;max-width:220px;}',
      'html[data-theme="signal"] .bc-waffle-cell{aspect-ratio:1;background:var(--sig-bone);border:1px solid var(--sig-muted);}',
      'html[data-theme="signal"] .bc-waffle-cell.is-active{background:var(--sig-up);border-color:var(--sig-up);}',
      'html[data-theme="signal"] .bc-waffle-cell.is-na{background:repeating-linear-gradient(45deg,var(--sig-bone) 0 3px,var(--sig-muted) 3px 4px);}',
      '@media(max-width:760px){.bc-mbi-bullets{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;}html[data-theme="signal"] .bc-signal-advanced{grid-template-columns:minmax(0,1fr);}html[data-theme="signal"] .bc-signal-advanced .bc-block{grid-column:1;}html[data-theme="signal"] .bc-lamp-grid{grid-template-columns:repeat(2,minmax(0,1fr));}html[data-theme="signal"] .bc-waffle-grid{grid-template-columns:minmax(0,1fr);}html[data-theme="signal"] .bc-mbi-bullet{grid-template-columns:minmax(0,1fr);}}',
      ""
    ].join("\n");
    doc.head.appendChild(style);
  }

  function create(container, breadth, opts) {
    var M = motionLib();
    if (!M) return null;
    injectV2Styles();
    var inst = {
      alive: true, container: container, breadth: breadth, opts: opts || {},
      canvases: {}, ctxs: {}, numNodes: {}, lampNodes: {}, bloomTimers: {}, windowNodes: {},
      paints: 0, paintRaf: null, w: 0, readout: null
    };
    inst.controller = createController(breadth);
    var nums = numbers(breadth, null);
    inst.springs = {
      gauge: M.springValue(isNum(nums.netBreadth) ? nums.netBreadth : 0, "smooth"),
      ratio5: M.springValue(isNum(nums.ratio5) ? nums.ratio5 : 0, "smooth"),
      ratio10: M.springValue(isNum(nums.ratio10) ? nums.ratio10 : 0, "smooth"),
      xp: M.springValue(isNum(nums.xp) ? nums.xp : 0, "smooth")
    };
    buildDom(inst);
    layout(inst);
    var onStep = function () { schedulePaint(inst); };
    inst.springs.gauge._onStep = onStep;
    inst.springs.ratio5._onStep = onStep;
    inst.springs.ratio10._onStep = onStep;
    inst.springs.xp._onStep = onStep;
    inst.controller.onChange(function () { applyIndex(inst); });
    wireScrub(inst);
    if (win && win.addEventListener) {
      inst.onResize = function () {
        if (inst.resizeT && typeof clearTimeout === "function") clearTimeout(inst.resizeT);
        inst.resizeT = setTimeout(function () { layout(inst); paint(inst); }, 120);
      };
      win.addEventListener("resize", inst.onResize);
    }
    applyIndex(inst);
    paint(inst);
    inst.lastPaintAt = nowFn();
    return inst;
  }

  function destroy(inst) {
    if (!inst) return;
    inst.alive = false;
    var keys = Object.keys(inst.bloomTimers || {});
    for (var i = 0; i < keys.length; i++) {
      if (inst.bloomTimers[keys[i]] && typeof clearTimeout === "function") clearTimeout(inst.bloomTimers[keys[i]]);
    }
    if (inst.resizeT && typeof clearTimeout === "function") clearTimeout(inst.resizeT);
    if (win && win.removeEventListener && inst.onResize) win.removeEventListener("resize", inst.onResize);
    if (inst.rootEl && inst.rootEl.parentNode) inst.rootEl.parentNode.removeChild(inst.rootEl);
  }

  // ── entry point (idempotent: the payload object is stable across renders) ──
  function renderBreadthCommand(container, breadth, opts) {
    if (!container || !doc || !breadth) return null;
    var inst = container.__satmapsBreadth;
    if (inst && inst.alive && inst.rootEl && inst.rootEl.parentNode === container && inst.breadth === breadth) {
      inst.opts = opts || {};
      applyIndex(inst);
      layout(inst);
      paint(inst);
      return inst;
    }
    if (inst) destroy(inst);
    var created = create(container, breadth, opts);
    container.__satmapsBreadth = created;
    last = created;
    return created;
  }

  var last = null;
  function lastInstance() { return last; }

  // labels only: returns overlapping pairs (used by the browser probe; the Node
  // stub has no layout, so it reports none)
  function overlapAudit(root) {
    var out = [];
    if (!root || !root.querySelectorAll) return out;
    var nodes = root.querySelectorAll(".bc-instr-head, .bc-readout, .bc-lamp-k, .bc-window, .bc-mbi, .bc-xp-band, .bc-sector-title, .bc-sector-name, .bc-sector-val, .bc-sector-caption");
    var rects = [];
    for (var i = 0; i < nodes.length; i++) {
      var r = nodes[i].getBoundingClientRect ? nodes[i].getBoundingClientRect() : null;
      if (!r || !r.width || !r.height) continue;
      rects.push({ el: nodes[i], r: r });
    }
    for (var a = 0; a < rects.length; a++) {
      for (var b = a + 1; b < rects.length; b++) {
        var elA = rects[a].el, elB = rects[b].el;
        // a container and its own child are not an overlap (the audit measures labels)
        if ((elA.contains && elA.contains(elB)) || (elB.contains && elB.contains(elA))) continue;
        var A = rects[a].r, B = rects[b].r;
        var ox = Math.min(A.left + A.width, B.left + B.width) - Math.max(A.left, B.left);
        var oy = Math.min(A.top + A.height, B.top + B.height) - Math.max(A.top, B.top);
        if (ox > 1 && oy > 1) out.push({ a: elA.textContent, b: elB.textContent, ox: ox, oy: oy });
      }
    }
    return out;
  }

  var API = {
    renderBreadthCommand: renderBreadthCommand,
    lastInstance: lastInstance,
    createController: createController,
    p90: p90,
    pctile: pctile,
    p99: p99,
    xpBands: xpBands,
    mcclellanRana: mcclellanRana,
    mccGeometry: mccGeometry,
    mccWindow: mccWindow,
    regimeClockSegments: regimeClockSegments,
    clockModel: clockModel,
    regimeInfo: regimeInfo,
    baseRateInfo: baseRateInfo,
    baseRateText: baseRateText,
    xpInputAt: xpInputAt,
    xpHoverText: xpHoverText,
    withCommas: withCommas,
    pctNum: pctNum,
    bandSegments: bandSegments,
    lampState: lampState,
    numbers: numbers,
    readout: readout,
    fmt: fmt,
    unFmt: unFmt,
    xOf: xOf,
    colOf: colOf,
    stepOf: stepOf,
    indexFromX: indexFromX,
    gaugeAngleDeg: gaugeAngleDeg,
    dialAngleDeg: dialAngleDeg,
    xpAngleDeg: xpAngleDeg,
    gaugeRad: gaugeRad,
    dialRad: dialRad,
    xpRad: xpRad,
    gaugeCountSeries: gaugeCountSeries,
    gaugeValueAt: gaugeValueAt,
    gaugeMax: gaugeMax,
    ratioMax: ratioMax,
    xpMax: xpMax,
    overlapAudit: overlapAudit,
    bcReconcileMbiDays: bcReconcileMbiDays,
    bcMbiNhNlRule: bcMbiNhNlRule,
    HELP: HELP,
    BAND_COLOUR: BAND_COLOUR,
    BAND_ALPHA: BAND_ALPHA,
    HEARTBEAT_H: HEARTBEAT_H,
    LINE_W: LINE_W,
    AREA_ALPHA: AREA_ALPHA,
    REF_PCT: REF_PCT,
    GAUGE_TICKS: GAUGE_TICKS,
    RIVER_N: RIVER_N,
    RIDGE_H: RIDGE_H,
    RIDGE_KEYS: RIDGE_KEYS,
    LAMP_KEYS: LAMP_KEYS,
    LAMP_PCTL: LAMP_PCTL,
    BLOOM_MS: BLOOM_MS,
    RATIO_KEYS: RATIO_KEYS,
    RATIO_MARK: RATIO_MARK,
    XP_HIST_N: XP_HIST_N,
    /* Part B (B1/B2/B3/B5) — the constants the uplift fixes, exposed for the
       harnesses and the browser probe */
    XP_FLOOR: XP_FLOOR,
    XP_BANDS_DEFAULT: XP_BANDS_DEFAULT,
    XP_CAPTION: XP_CAPTION,
    MCC_K19: MCC_K19,
    MCC_K39: MCC_K39,
    MCC_START: MCC_START,
    MCC_WINDOW: MCC_WINDOW,
    MCC_GUIDE: MCC_GUIDE,
    MCC_AREA_ALPHA: MCC_AREA_ALPHA,
    MCC_LINE_W: MCC_LINE_W,
    MCC_VB_W: MCC_VB_W,
    MCC_VB_H: MCC_VB_H,
    MCC_CAPTION: MCC_CAPTION,
    SECTOR_SCALE: SECTOR_SCALE,
    SECTOR_N: SECTOR_N,
    SECTOR_ROW_H: SECTOR_ROW_H,
    SECTOR_CAPTION: SECTOR_CAPTION,
    sectorCellColour: sectorCellColour,
    sectorWindow: sectorWindow,
    sectorLatest: sectorLatest,
    sectorRows: sectorRows,
    sectorCellTitle: sectorCellTitle,
    CLOCK_N: CLOCK_N,
    CLOCK_SWEEP_MS: CLOCK_SWEEP_MS,
    /* test hooks — tools/breadth_command_test.cjs only; not part of the §6.x API */
    _test: {
      layout: layout,
      paint: paint,
      create: create,
      destroy: destroy,
      applyIndex: applyIndex,
      setLamp: setLamp,
      updateXpHead: updateXpHead,
      updateMcClellan: updateMcClellan,
      updateClock: updateClock,
      updateSectorStrip: updateSectorStrip,
      renderBreadthDetail: renderBreadthDetail,
      breadthDetailRows: breadthDetailRows,
      instrOrder: function () { return INSTR_ORDER.slice(); },
      metaOf: function (inst, key) { return inst.geo.meta[key]; }
    }
  };

  if (typeof module !== "undefined" && module && module.exports) module.exports = API;
  if (win) { win.SatMapsBreadthCommand = API; win.renderBreadthCommand = renderBreadthCommand; }
})();
