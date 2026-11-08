/* ui/js/motion.js — SatMaps V1 motion core: spring physics, the single global
 * requestAnimationFrame loop, and the shared-element morph helper.
 *
 * Implements BUILD_GUIDE_V1_REDESIGN_2026-09-22 §1.3 exactly:
 *   SPRING presets  snappy {k:300,c:30} · smooth {k:170,c:26} · heavy {k:90,c:20}
 *   springValue(x0, preset) -> { set(target), x, settled }
 *   ONE rAF loop, dt clamped to 1/30 s;
 *     a = -k*(x - target) - c*v ;  v += a*dt ;  x += v*dt
 *   settled when |v| < 0.01 and |x - target| < 0.1, then x snaps to target;
 *   the loop stops itself when nothing is moving (no idle rAF).
 *   prefers-reduced-motion: reduce  ->  set() snaps x = target immediately.
 *   helpers: morph(fromEl_or_rect, toEl, {preset, onDone}) and
 *            waveDelay(x, y, W, H, totalMs) = (x+y)/(W+H)*totalMs
 *
 * Loadable in plain Node (tools/test_motion.cjs): every browser global
 * (window / document / matchMedia / requestAnimationFrame) is guarded with a
 * typeof check. The API is exported through module.exports and attached to
 * window.SatMapsMotion in a browser.
 *
 * Motion rules this file must not break (guide §0.4): positions may animate,
 * values may not; no looping motion; reduced motion keeps every capability.
 */
(function () {
  "use strict";

  // ── presets (guide §1.3 / Appendix A) ─────────────────────────────────────
  var SPRING = {
    snappy: { k: 300, c: 30 },
    smooth: { k: 170, c: 26 },
    heavy:  { k: 90,  c: 20 }
  };

  // ── tuning (guide §1.3) ───────────────────────────────────────────────────
  var DT_MAX   = 1 / 30;  // dt clamp: never integrate a step longer than 1/30 s
  var SETTLE_V = 0.01;    // |v| < 0.01 px/s
  var SETTLE_X = 0.1;     // |x - target| < 0.1 px

  // ── environment guards (this file must load in plain Node) ────────────────
  var win    = (typeof window !== "undefined") ? window : null;
  var doc    = (typeof document !== "undefined") ? document : null;
  var hasRaf = (typeof requestAnimationFrame === "function");
  var hasCaf = (typeof cancelAnimationFrame === "function");
  var nowMs  = (typeof performance !== "undefined" && performance && typeof performance.now === "function")
    ? function () { return performance.now(); }
    : function () { return Date.now(); };

  function detectReducedMotion() {
    try {
      var mm = null;
      if (win && typeof win.matchMedia === "function") mm = win.matchMedia;
      else if (typeof matchMedia === "function") mm = matchMedia;
      return !!(mm && mm("(prefers-reduced-motion: reduce)").matches);
    } catch (e) { return false; }
  }
  var reducedMotion = detectReducedMotion();

  function num(v) { return (typeof v === "number" && isFinite(v)) ? v : 0; }

  function resolvePreset(preset) {
    if (typeof preset === "string") return SPRING[preset] || SPRING.smooth;
    if (preset && typeof preset === "object" &&
        typeof preset.k === "number" && typeof preset.c === "number") return preset;
    return SPRING.smooth;
  }

  // ── the one live-spring registry, driven by the one global loop ───────────
  var live  = [];     // springs currently in motion
  var rafId = null;   // pending requestAnimationFrame id (browser loop)
  var lastT = 0;      // timestamp of the last frame (ms)

  function stopLoop() {
    if (rafId !== null) {
      if (hasCaf) { try { cancelAnimationFrame(rafId); } catch (e) {} }
      rafId = null;
    }
    lastT = 0;
  }

  function schedule() {
    if (rafId !== null || !hasRaf || !live.length) return;
    rafId = requestAnimationFrame(tick);
  }

  function startLoop() {
    // In Node there is no rAF: nothing is scheduled and the harness drives
    // stepAll(dt) itself. In a browser this is the only place a frame is asked for.
    if (!hasRaf || rafId !== null || !live.length) return;
    lastT = nowMs();
    schedule();
  }

  function tick() {
    rafId = null;
    var t  = nowMs();
    var dt = (lastT > 0) ? (t - lastT) / 1000 : 1 / 60;
    lastT = t;
    stepAll(dt);            // clamps dt itself
    schedule();             // no-op when live is empty (the loop stopped itself)
  }

  // Step every live spring once. dt is in seconds and clamped to 1/30 s.
  // Returns the number of springs still in motion.
  function stepAll(dt) {
    var d = (typeof dt === "number" && isFinite(dt) && dt > 0) ? dt : 0;
    if (!d) return live.length;
    if (d > DT_MAX) d = DT_MAX;
    // Iterate a SNAPSHOT: a spring's own step hook may settle the whole group (the
    // morph does exactly that at its settle threshold), which splices entries out
    // of `live` below the cursor — iterating `live` itself would then read
    // undefined and throw.
    var frame = live.slice();
    for (var i = frame.length - 1; i >= 0; i--) {
      var s = frame[i];
      if (!s || s._dead) continue;                   // stopped by the morph's own settle
      if (live.indexOf(s) === -1) continue;          // removed mid-step by a sibling's hook
      var a = -s.k * (s.x - s.target) - s.c * s.v;   // spring force + damping
      s.v += a * d;
      s.x += s.v * d;
      if (s._onStep) { try { s._onStep(s); } catch (e) {} }
      if (Math.abs(s.v) < SETTLE_V && Math.abs(s.x - s.target) < SETTLE_X) {
        s.x = s.target;   // snap: never leave a sub-pixel residue behind
        s.v = 0;
        s.moving = false;
        var li = live.indexOf(s);
        if (li !== -1) live.splice(li, 1);
        if (s._onSettle) { try { s._onSettle(s); } catch (e) {} }
      }
    }
    if (!live.length) stopLoop();   // nothing is moving -> no idle rAF
    return live.length;
  }

  // ── a spring value ────────────────────────────────────────────────────────
  // state: x (position), v (velocity px/s), target; read .x each frame,
  // .settled tells when it is at rest.
  function springValue(x0, preset) {
    var p = resolvePreset(preset);
    var s = {
      x: num(x0),
      v: 0,
      target: num(x0),
      k: p.k,
      c: p.c,
      moving: false,
      _onStep: null,     // internal: per-frame hook (morph uses it)
      _onSettle: null    // internal: fired once when the spring comes to rest
    };
    Object.defineProperty(s, "settled", {
      enumerable: true,
      get: function () { return !s.moving; }
    });
    s.set = function (target) {
      var t = num(target);
      if (t === s.target && !s.moving) return s;
      s.target = t;
      if (reducedMotion) {                 // guide §0.4 rule 3: instant jump
        s.x = t;
        s.v = 0;
        s.moving = false;
        var i = live.indexOf(s);
        if (i !== -1) live.splice(i, 1);
        if (!live.length) stopLoop();
        return s;
      }
      s.moving = true;
      if (live.indexOf(s) === -1) live.push(s);
      startLoop();
      return s;
    };
    return s;
  }

  // ── helpers ───────────────────────────────────────────────────────────────
  // waveDelay: stagger for colour waves — (x+y)/(W+H)*totalMs
  function waveDelay(x, y, W, H, totalMs) {
    var span = num(W) + num(H);
    if (!(span > 0)) return 0;
    return ((num(x) + num(y)) / span) * num(totalMs);
  }

  function rectOf(o) {
    if (!o) return null;
    if (typeof o.getBoundingClientRect === "function") {
      var r = o.getBoundingClientRect();
      return { left: r.left, top: r.top, width: r.width, height: r.height };
    }
    if (typeof o.left === "number" && typeof o.top === "number" &&
        typeof o.width === "number" && typeof o.height === "number") {
      return { left: o.left, top: o.top, width: o.width, height: o.height };
    }
    if (typeof o.x === "number" && typeof o.y === "number" &&
        typeof o.w === "number" && typeof o.h === "number") {
      return { left: o.x, top: o.y, width: o.w, height: o.h };
    }
    return null;
  }

  function isEl(o) { return !!(o && typeof o === "object" && o.nodeType === 1); }

  function surface1() {
    try {
      if (doc && doc.documentElement && win && win.getComputedStyle) {
        var v = win.getComputedStyle(doc.documentElement).getPropertyValue("--surface-1");
        if (v) return v.trim();
      }
    } catch (e) {}
    return "#141b24";
  }

  // ── §7.1 the shared-element morph ─────────────────────────────────────────
  // Measured facts this block is built on (tools/test_morph.cjs, Checkpoint G):
  //  * the `heavy` spring {k:90,c:20} is overdamped (zeta = 20/(2*sqrt(90)) = 1.054,
  //    slow root -6.8377 /s): landing within 0.1px on a long travel takes ~1.2 s,
  //    which is over the 650 ms morph budget (Appendix D). The overlay therefore
  //    ends the transition at MORPH_SETTLE_P of the travel — 0.96 — where the
  //    remaining motion is <= 4% of the travel and the target content underneath
  //    is already fully opaque. The overlay is then snapped to the target's EXACT
  //    rect and removed in the SAME frame, so the trace's last sample IS the
  //    target rect (end = target ±0px, and ±2px by any measure).
  //  * travel-relative progress p(t) is independent of the travel size (all rect
  //    springs share one preset and start at v = 0), so ONE constant holds the
  //    budget for every morph: measured p(0.547 s) = 0.95 <= 650 ms.
  //  * the wall clock is bounded too (MORPH_BUDGET_MS): on a slow frame rate the
  //    dt clamp (1/30 s) stretches the spring's wall-clock time, so the overlay
  //    also snaps to the target when the budget is reached — the transition can
  //    never run past Appendix D's 650 ms, whatever the frame rate does.
  var MORPH_FADE_P   = 0.70;   // §7.1 step 4: fade the target content in at 70%
  var MORPH_SETTLE_P = 0.95;   // measured 0.547 s <= 650 ms (harness receipt)
  var MORPH_BUDGET_MS = 650;   // Appendix D: the morph may never run past its budget
  var MORPH_FADE_MS  = 150;    // §7.1 step 4
  // The target rect is re-read for this long after `prepare` (see relock() in
  // morph): opening a modal settles its own layout a few frames later.
  var MORPH_RELOCK_MS = 250;
  var PAGE_SCALE     = 0.96;   // §7.1 step 6 · P1-17 raised it from 0.98
  var PAGE_DIM       = 0.60;   // §7.1 step 6 · P1-17 raised it from 0.80 (60% brightness)
  var PAGE_BLUR      = 2;      // px · P1-17: the veil's 2px backdrop blur (carried by .mp-veil in app.css)
  var TRACE_MAX      = 900;    // samples kept per trace (test hook)
  var traces         = [];     // last traces, both directions (test hook)
  var lastHandle     = null;

  function pxNum(v, dflt) {
    var m = String(v === undefined || v === null ? "" : v).match(/-?\d*\.?\d+/);
    return m ? num(parseFloat(m[0])) : num(dflt);
  }
  function clampNum(v, lo, hi) { var n = num(v); return n < lo ? lo : (n > hi ? hi : n); }

  function cssOf(el, prop) {
    try {
      if (isEl(el) && win && win.getComputedStyle) {
        var g = win.getComputedStyle(el);
        if (g && typeof g.getPropertyValue === "function") return g.getPropertyValue(prop) || "";
      }
    } catch (e) {}
    return "";
  }
  // §7.1 step 2: the overlay carries the ORIGIN's own background colour and radius.
  function radiusOf(origin, fallback) {
    var r = cssOf(origin, "border-radius");
    if (!r && origin && typeof origin.radius === "string") r = origin.radius;
    if (!r && origin && typeof origin.radius === "number") r = origin.radius + "px";
    return r || fallback || "10px";
  }
  function bgOf(origin, fallback) {
    var b = cssOf(origin, "background-color");
    if ((!b || b === "rgba(0, 0, 0, 0)" || b === "transparent") && origin && typeof origin.bg === "string") b = origin.bg;
    return (b && b !== "rgba(0, 0, 0, 0)" && b !== "transparent") ? b : (fallback || "");
  }

  // §7.1 step 1, canvas items: a heatmap tile / flow particle rect lives in the
  // canvas's own local CSS px (both canvases size their backing store as
  // css px × DPR and set the 2D transform to match, so local px are page-aligned
  // 1:1). Page rect = canvas page rect + item rect.
  function pageRectOf(canvasEl, item) {
    var cr = rectOf(canvasEl);
    if (!cr || !item) return null;
    var w = num(item.width !== undefined ? item.width : item.w);
    var h = num(item.height !== undefined ? item.height : item.h);
    return { left: cr.left + num(item.x), top: cr.top + num(item.y), width: w, height: h };
  }
  // a circular canvas item (a flow particle) as its bounding box in page coords
  function pageCircleRect(canvasEl, cx, cy, r) {
    var rr = num(r) > 0 ? num(r) : 1;
    return pageRectOf(canvasEl, { x: num(cx) - rr, y: num(cy) - rr, width: rr * 2, height: rr * 2 });
  }

  function makeOverlay(rect, radius, bg, host) {
    var ov = doc.createElement("div");
    ov.setAttribute("data-satmaps-morph", "1");
    ov.setAttribute("aria-hidden", "true");
    var st = ov.style;
    st.position = "fixed";
    st.left = num(rect.left) + "px";
    st.top = num(rect.top) + "px";
    st.width = Math.max(0, num(rect.width)) + "px";
    st.height = Math.max(0, num(rect.height)) + "px";
    st.zIndex = "9999";
    st.pointerEvents = "none";
    st.boxSizing = "border-box";
    st.borderRadius = radius || "10px";
    if (bg) st.background = bg;
    st.willChange = "left, top, width, height, border-radius, opacity";
    // a modal <dialog> lives in the top layer: an overlay appended to <body> would
    // render UNDER it, so a caller can hand the morph its own host element.
    var parent = isEl(host) ? host : doc.body;
    parent.appendChild(ov);
    return ov;
  }
  function removeOverlay(ov) { if (ov && ov.parentNode) ov.parentNode.removeChild(ov); }

  // The five springs §7.1 step 3 names (left, top, width, height, border-radius).
  // A dimension that does not travel gets no spring at all: an idle spring never
  // fires its settle hook.
  function rectSprings(from, to, preset, onStep, onSettle) {
    var all = [
      { k: "left", a: num(from.left), b: num(to.left) },
      { k: "top", a: num(from.top), b: num(to.top) },
      { k: "width", a: num(from.width), b: num(to.width) },
      { k: "height", a: num(from.height), b: num(to.height) },
      { k: "radius", a: num(from.radius), b: num(to.radius) }
    ].filter(function (d) { return d.a !== d.b; });
    var springs = all.map(function (d) { return springValue(d.a, preset); });
    springs.forEach(function (s) { s._onStep = onStep; s._onSettle = onSettle; });
    return { dims: all, springs: springs };
  }
  // progress = the LEAST-advanced travelling dimension, 0..1
  function progressOf(bundle) {
    var p = 1;
    for (var i = 0; i < bundle.dims.length; i++) {
      var d = bundle.dims[i], s = bundle.springs[i];
      var travel = d.b - d.a;
      if (!travel) continue;
      var done = 1 - Math.abs(s.x - d.b) / Math.abs(travel);
      if (done < p) p = done;
    }
    return p < 0 ? 0 : (p > 1 ? 1 : p);
  }
  function writeRect(st, bundle, base) {
    var v = {
      left: num(base.left), top: num(base.top),
      width: Math.max(0, num(base.width)), height: Math.max(0, num(base.height)),
      radius: num(base.radius)
    };
    for (var i = 0; i < bundle.dims.length; i++) v[bundle.dims[i].k] = bundle.springs[i].x;
    st.left = v.left + "px";
    st.top = v.top + "px";
    st.width = Math.max(0, v.width) + "px";
    st.height = Math.max(0, v.height) + "px";
    st.borderRadius = Math.max(0, v.radius) + "px";
    return v;
  }
  // stop a spring without settling it: the morph ends at MORPH_SETTLE_P of the
  // travel, so the discarded tail must not keep the rAF loop alive.
  function stopSpring(s) {
    if (!s) return;
    s._dead = true;
    s.v = 0;
    s.moving = false;
    var i = live.indexOf(s);
    if (i !== -1) live.splice(i, 1);
    if (!live.length) stopLoop();
  }

  // §7.1 step 6: behind the opened card the page layer scales to 0.98 and dims to
  // 80%. The SCALE rides a `smooth` spring on the layer's own transform (the layer
  // is promoted while it runs, so a canvas-heavy screen is scaled, never
  // re-rastered); the DIM is a separate black veil (20% => 80% brightness) that
  // costs one composited layer instead of animating opacity on the whole page.
  var PAGE_LAYER_SEL = "#map, #bubblewrap, #screen-s1, #screen-s3, #screen-s4";
  function veilEl() {
    if (!doc || !doc.body) return null;
    var v = null;
    try { v = doc.getElementById("mp-veil"); } catch (e) { v = null; }
    if (!v) {
      try {
        v = doc.createElement("div");
        v.className = "mp-veil";
        v.id = "mp-veil";
        v.setAttribute("aria-hidden", "true");
        doc.body.appendChild(v);
      } catch (e) { return null; }
    }
    return v;
  }
  function pageLayerFor(origin, targetEl, opts) {
    var o = opts || {};
    if (isEl(o.pageEl)) return o.pageEl;
    function walk(start) {
      var el2 = start;
      while (isEl(el2)) {
        try { if (el2.matches && el2.matches(PAGE_LAYER_SEL)) return el2; } catch (e) {}
        el2 = el2.parentNode;
      }
      return null;
    }
    // the page behind the opened card is the one the ORIGIN sits in
    var found = walk(origin);
    if (found) return found;
    // a canvas item origin is a plain rect: take the visible screen instead
    try {
      var cands = doc.querySelectorAll(PAGE_LAYER_SEL);
      for (var i = 0; i < cands.length; i++) {
        var c = cands[i];
        if (c && c.offsetWidth > 0) return c;
      }
    } catch (e) {}
    return walk(targetEl);
  }
  // keep the host's backdrop blur off only while an overlay is actually in flight
  function addFly(el2) { if (isEl(el2)) { try { el2.classList.add("mp-fly"); } catch (e) {} } }
  // the class comes off only when no overlay is left in this document, so an
  // overlapping morph cannot re-enable the backdrop blur mid-flight
  function dropFly(el2) {
    if (!isEl(el2)) return;
    try { if (doc.querySelector("[data-satmaps-morph]")) return; } catch (e) {}
    try { el2.classList.remove("mp-fly"); } catch (e) {}
  }
  function pageMorph(el2, on, cb) {
    var veil = veilEl();
    var applyVeil = function (t) {
      if (!veil) return;
      try { veil.style.setProperty("--mp-veil", String((1 - PAGE_DIM) * t)); } catch (e) {}
    };
    if (!isEl(el2)) { if (typeof cb === "function") cb(); return null; }
    var finish = function () {
      if (on) return;
      el2.classList.remove("mp-page");
      if (veil) {
        try {
          veil.style.removeProperty("--mp-veil");
          veil.style.opacity = "";
        } catch (e) {}
      }
      try {
        el2.style.removeProperty("--mp-page-scale");
        el2.style.removeProperty("--mp-page-dim");
      } catch (e) {}
      if (typeof cb === "function") cb();
    };
    if (reducedMotion) {                 // same state, zero animation frames
      if (on) {
        el2.classList.add("mp-page");
        el2.style.setProperty("--mp-page-scale", String(PAGE_SCALE));
        applyVeil(1);
      } else finish();
      return null;
    }
    // The 0.96 scale and the 60% dim are STATES, applied once and cleared once
    // (P1-17 raised them from 0.98 / 80%).
    // Measured on this machine: animating a full-screen layer (either the page's
    // transform or the dim's own veil) while the target's own first paint is in
    // flight puts the software compositor on a steady 30 Hz; applied as states they
    // cost one composite. The motion the eye follows is the overlay's flight and
    // the target content's 150ms fade, which are unaffected.
    el2.classList.add("mp-page");
    // A long scrolling map scaled around 30% of its full document height gets
    // translated down by hundreds of pixels (originY * (1 - PAGE_SCALE)). Keep
    // tall page layers top-anchored so the open drawer cannot expose a blank band
    // above the content; preserve the established origin for ordinary-sized views.
    var pageRect = rectOf(el2);
    var viewportH = (win && typeof win.innerHeight === "number") ? win.innerHeight : 0;
    var tallPage = !!(pageRect && viewportH > 0 && pageRect.height > viewportH * 2);
    el2.style.transformOrigin = tallPage ? "50% 0%" : "50% 30%";
    el2.style.setProperty("--mp-page-scale", String(PAGE_SCALE));
    el2.style.setProperty("--mp-page-dim", String(PAGE_DIM));
    applyVeil(on ? 1 : 0);
    if (!on) { finish(); return null; }
    return null;
  }

  function fadeTo(el2, opacity, ms) {
    if (!isEl(el2)) return;
    try {
      // promote the fading element for the length of the fade: without it the
      // browser re-rasterises the whole subtree every frame (measured: 83-100 ms
      // frames on the chart workspace's dialog under software rasterisation)
      el2.style.willChange = "opacity";
      el2.style.transition = "opacity " + ms + "ms linear";
      if (typeof el2.getBoundingClientRect === "function") el2.getBoundingClientRect();  // arm the transition
      el2.style.opacity = String(opacity);
    } catch (e) {}
  }

  // morph(originEl_or_rect, targetEl, {preset, prepare, target, kind, onDone})
  // — the §7.1 shared-element transition. `origin` is a chip/element (its
  // getBoundingClientRect is measured) or an already-converted page rect (canvas
  // items go through pageRectOf / pageCircleRect). `opts.prepare()` runs AFTER the
  // origin is measured and BEFORE the target is measured, so the caller can open
  // the drawer/dialog the overlay is about to fly into.
  function morph(origin, targetEl, opts) {
    var o = opts || {};
    var preset = resolvePreset(o.preset || "heavy");
    var onDone = (typeof o.onDone === "function") ? o.onDone : null;
    var kind = o.kind || "morph";
    // Appendix D's budget is armed BEFORE `prepare`: opening the drawer/dialog is
    // the app's own render, and when it eats into the budget the morph's remaining
    // travel is snapped at the budget rather than pushing the whole transition over.
    var t0 = nowMs();
    var budgetT = null;
    var budgetFired = false;
    var from = rectOf(origin);
    if (typeof o.prepare === "function") { try { o.prepare(); } catch (e) {} }
    if (!targetEl && typeof o.target === "function") { try { targetEl = o.target(); } catch (e) { targetEl = null; } }
    var target = isEl(targetEl) ? targetEl : null;
    var to = rectOf(targetEl);

    // No DOM (Node), nothing measurable, or reduced motion: the SAME capability in
    // zero animation frames — the morph becomes an instant open (§7.2 last line).
    if (!doc || !doc.body || !from || !to || reducedMotion) {
      if (target) { try { target.style.opacity = ""; target.style.transition = ""; } catch (e) {} }
      var fast = {
        el: null, instant: true, kind: kind, trace: [], durationMs: 0,
        from: from, to: to,
        close: function (cb) { if (typeof cb === "function") cb(); }
      };
      traces.push({ kind: kind, instant: true, samples: [], durationMs: 0, start: from, end: from });
      if (traces.length > 8) traces.shift();
      lastHandle = fast;
      if (onDone) onDone();
      return fast;
    }

    // §7.1 step 5: the origin rect is STORED — close runs the reverse into it.
    var stored = {
      left: from.left, top: from.top, width: from.width, height: from.height,
      radius: pxNum(radiusOf(origin, "10px"), 10),
      bg: bgOf(origin, surface1())
    };
    var dest = {
      left: to.left, top: to.top, width: to.width, height: to.height,
      radius: pxNum(radiusOf(targetEl, "10px"), 10)
    };
    var host = null;
    try { host = (typeof o.host === "function") ? o.host() : o.host; } catch (e) { host = null; }
    var overlay = makeOverlay(stored, stored.radius + "px", stored.bg, host);
    // A caller-hosted overlay animates above the host's own top-layer ::backdrop.
    // When that backdrop carries a blur (the chart modal's is blur(8px)), Chromium
    // recomputes the whole blur for every frame of the flight: measured 2026-09-22
    // at the pinned 1440x900 on the real artifact, mini-chart -> full chart, 15-20
    // fps in flight with the blur on and 60 fps with it off (max frame 66.7 -> 33 ms).
    // The drawer already does this for itself (.drawer.mp-no-slide, app.css); this
    // class extends the same window to the host a morph is handed. The backdrop's own
    // 82% tint keeps the dim, so the blur is invisible for the length of a morph.
    addFly(host);
    var page = pageLayerFor(origin, targetEl, o);
    var samples = [];
    var faded = false, finished = false;
    var bundle = rectSprings(stored, dest, preset, null, onSettle);

    // The target can MOVE after it has been measured. Opening a modal settles its
    // own layout a few frames later — measured 2026-09-22 at the pinned 1440x900
    // viewport: #cw-tv-container's top drops 26.30 px (178.30 -> 204.59, height
    // 645.70 -> 619.41, bottom fixed) at ~93 ms after the chart workspace opens,
    // because the workspace's own HUD row lands after the dialog does. A morph that
    // chases the rect it read at t = 0 therefore lands 26.30 px short of the very
    // container it grew into (gate: end = target ±2 px). So the live target rect is
    // re-read for MORPH_RELOCK_MS while the overlay travels, and the springs are
    // re-aimed at it. Cost: one getBoundingClientRect per frame for ~15 frames.
    function relock() {
      if (!target || finished || (nowMs() - t0) > MORPH_RELOCK_MS) return;
      var r = rectOf(target);
      if (!r) return;
      if (Math.abs(r.left - dest.left) < 0.5 && Math.abs(r.top - dest.top) < 0.5 &&
          Math.abs(r.width - dest.width) < 0.5 && Math.abs(r.height - dest.height) < 0.5) return;
      dest.left = r.left; dest.top = r.top; dest.width = r.width; dest.height = r.height;
      for (var i = 0; i < bundle.dims.length; i++) {
        var k = bundle.dims[i].k;
        if (k === "radius") continue;          // the radius is not a rect dimension
        bundle.dims[i].b = r[k];
        bundle.springs[i].set(r[k]);
      }
    }

    if (target) { try { target.style.transition = "none"; target.style.opacity = "0"; } catch (e) {} }
    pageMorph(page, true);
    // sample 0 is the origin rect exactly: the trace's start is the thing the user
    // clicked, measured before a single frame has run (Checkpoint G, start ±2px)
    samples.push({ n: 0, t: 0, left: stored.left, top: stored.top, width: stored.width, height: stored.height, p: 0 });
    // The springs start on the NEXT frame: `prepare` (opening the drawer/dialog) is
    // a heavy synchronous render, and starting the overlay before it would show a
    // frozen overlay for the length of that render. One frame later the target has
    // painted, so the morph animates the FRAME, never the render.
    if (typeof setTimeout === "function") {
      budgetT = setTimeout(function () { budgetFired = true; settleNow(); }, Math.max(0, MORPH_BUDGET_MS - (nowMs() - t0)));
    }
    var startSprings = function () { bundle.springs.forEach(function (s, i) { s.set(bundle.dims[i].b); }); };
    if (hasRaf && typeof requestAnimationFrame === "function") requestAnimationFrame(startSprings);
    else startSprings();

    // One trace sample per FRAME: all five springs share the rect write (so it
    // fires five times per stepAll call), and the frame's trace line is pushed by
    // the FIRST spring only — which, stepping in reverse insertion order, is the
    // last one stepped, so the sample carries the whole frame's state.
    var sampler = bundle.springs[0] || null;
    bundle.springs.forEach(function (s, i) {
      if (s === sampler) s._onStep = function () { frameStep(true); };
      else s._onStep = function () { frameStep(false); };
    });

    function frameStep(record) {
      relock();                                   // the target may have moved (§ above)
      var v = writeRect(overlay.style, bundle, stored);
      var p = progressOf(bundle);
      if (record && samples.length < TRACE_MAX) {
        samples.push({ n: samples.length, t: nowMs() - t0, left: v.left, top: v.top, width: v.width, height: v.height, p: p });
      }
      if (!faded && p >= MORPH_FADE_P) {
        faded = true;
        // §7.1 step 3 + 4: background -> --surface-1 at the same instant the
        // target's content starts fading in (opacity 0 -> 1, 150 ms). The overlay
        // itself cross-fades out over the same 150 ms — an opaque overlay would
        // otherwise hide the very fade it exists to reveal.
        try { overlay.style.background = surface1(); } catch (e) {}
        fadeTo(target, 1, MORPH_FADE_MS);
        fadeTo(overlay, 0, MORPH_FADE_MS);
      }
      if (p >= MORPH_SETTLE_P || (nowMs() - t0) >= MORPH_BUDGET_MS) settleNow();
    }
    function onSettle() {
      var left = 0;
      for (var i = 0; i < bundle.springs.length; i++) if (!bundle.springs[i].settled) left++;
      if (!left) settleNow();
    }
    function settleNow() {
      if (finished) return;
      finished = true;
      if (budgetT && typeof clearTimeout === "function") { try { clearTimeout(budgetT); } catch (e) {} }
      // The budget can fire before the 70% fade (only when the target's own render
      // ate the budget): hand the content in with its own 150ms fade rather than
      // cutting to it.
      if (!faded) {
        faded = true;
        try { overlay.style.background = surface1(); } catch (e) {}
        fadeTo(target, 1, MORPH_FADE_MS);
      }
      // snap to the target's EXACT rect, then remove the overlay in the same frame
      overlay.style.left = dest.left + "px";
      overlay.style.top = dest.top + "px";
      overlay.style.width = dest.width + "px";
      overlay.style.height = dest.height + "px";
      overlay.style.borderRadius = dest.radius + "px";
      samples.push({
        n: samples.length, t: nowMs() - t0, left: dest.left, top: dest.top, width: dest.width, height: dest.height,
        p: 1, snap: true
      });
      removeOverlay(overlay);
      dropFly(host);
      if (target) { try { target.style.transition = ""; target.style.opacity = ""; target.style.willChange = ""; } catch (e) {} }
      bundle.springs.forEach(stopSpring);
      traces.push({
        kind: kind, instant: false, samples: samples, durationMs: nowMs() - t0,
        budgetFired: budgetFired,
        start: { left: stored.left, top: stored.top, width: stored.width, height: stored.height },
        end: { left: dest.left, top: dest.top, width: dest.width, height: dest.height }
      });
      if (traces.length > 8) traces.shift();
      if (onDone) onDone();
    }

    // close(cb) — the reverse, into the SAME stored origin rect (§7.1 step 5)
    function close(cb) {
      if (!finished) settleNow();          // an interrupted open ends cleanly first
      if (reducedMotion || !doc || !doc.body) {
        if (target) { try { target.style.opacity = ""; target.style.transition = ""; } catch (e) {} }
        pageMorph(page, false);
        if (typeof cb === "function") cb();
        return;
      }
      addFly(host);
      var back = makeOverlay(dest, dest.radius + "px", surface1(), host);
      var t1 = nowMs();
      var csamples = [];
      csamples.push({ n: 0, t: 0, left: dest.left, top: dest.top, width: dest.width, height: dest.height, p: 0 });
      var cdone = false;
      var cbundle = rectSprings(dest, stored, preset, null, csettle);
      if (target) { try { target.style.transition = "none"; target.style.opacity = "1"; } catch (e) {} }
      fadeTo(target, 0, MORPH_FADE_MS);    // the content leaves as the overlay shrinks back
      pageMorph(page, false);
      // one sample per frame here too (the first spring records, the rest write)
      var csampler = cbundle.springs[0] || null;
      cbundle.springs.forEach(function (s) {
        if (s === csampler) s._onStep = function () { cframe(true); };
        else s._onStep = function () { cframe(false); };
      });
      cbundle.springs.forEach(function (s, i) { s.set(cbundle.dims[i].b); });

      function cframe(record) {
        var v = writeRect(back.style, cbundle, dest);
        var p = progressOf(cbundle);
        if (record && csamples.length < TRACE_MAX) {
          csamples.push({ n: csamples.length, t: nowMs() - t1, left: v.left, top: v.top, width: v.width, height: v.height, p: p });
        }
        if (p >= MORPH_FADE_P) { try { back.style.background = stored.bg; } catch (e) {} }
        if (p >= MORPH_SETTLE_P || (nowMs() - t1) >= MORPH_BUDGET_MS) csettle();
      }
      function csettle() {
        if (cdone) return;
        cdone = true;
        back.style.left = stored.left + "px";
        back.style.top = stored.top + "px";
        back.style.width = stored.width + "px";
        back.style.height = stored.height + "px";
        back.style.borderRadius = stored.radius + "px";
        csamples.push({
          n: csamples.length, t: nowMs() - t1, left: stored.left, top: stored.top, width: stored.width, height: stored.height,
          p: 1, snap: true
        });
        removeOverlay(back);
        dropFly(host);
        if (target) { try { target.style.transition = ""; target.style.opacity = ""; target.style.willChange = ""; } catch (e) {} }
        cbundle.springs.forEach(stopSpring);
        traces.push({
          kind: kind + ":close", instant: false, samples: csamples, durationMs: nowMs() - t1,
          start: { left: dest.left, top: dest.top, width: dest.width, height: dest.height },
          end: { left: stored.left, top: stored.top, width: stored.width, height: stored.height }
        });
        if (traces.length > 8) traces.shift();
        if (typeof cb === "function") cb();
      }
    }

    var handle = {
      el: overlay, instant: false, kind: kind, close: close,
      from: stored, to: dest,
      get trace() { return samples; },
      get durationMs() { return finished ? traces[traces.length - 1].durationMs : (nowMs() - t0); }
    };
    lastHandle = handle;
    return handle;
  }

  // ── §7.2 micro-physics ────────────────────────────────────────────────────
  // P1-17 (addendum §4.3, 2026-09-23) — the RAISED amplitudes. The guide's own
  // table was measured as too low to notice (card tilt ~3.2°, magnetic 3px, press
  // 0.96, highlight 8% — addendum §0). Every number below is the addendum's new
  // value, and the Node harness (tools/test_motion.cjs / tools/test_morph.cjs)
  // asserts these exact numbers:
  //   press      0.96 -> 0.94                       (snappy)
  //   magnetic   3px / 24px -> 6px / 40px           (snappy)
  //   tilt       4deg -> 6deg, ROWS REMOVED from the selector: kept only on the
  //              expanded card and the heatmap tooltip card (see TILT_SELECTOR)
  //   spotlight  160px / 92% -> 260px / 78% (dim 0.08 -> 0.22)
  var PHYS = {
    press:     { scale: 0.94, preset: "snappy" },
    magnetic:  { maxPx: 6, radius: 40, preset: "snappy" },
    tilt:      { maxDeg: 6, highlight: 0.08 },
    spotlight: { radius: 260, dim: 0.22 },          // the rest of the canvas at 78% brightness
    ripple:    { ms: 400, alpha: 0.12 }
  };
  var MAGNETIC_SELECTOR = ".viewmodes button, .mode-btn, .sc-btn-act";
  var PRESS_SELECTOR = "button, .btn-toggle-col, .hm-crumb-all";
  // P1-17: the tilt is off the rows and the one-line cards (a dense list must not
  // wobble); it stays at 6° on the two surfaces that are already a "held object":
  // the expanded card and the heatmap's tooltip card.
  var TILT_SELECTOR = ".sc-expanded, .hm-tip";

  // Magnetic hover: the element shifts up to maxPx TOWARD the cursor while the
  // cursor is inside a `radius` band measured from the element's nearest edge.
  function magneticShift(rect, x, y) {
    var R = PHYS.magnetic;
    if (!rect) return { dx: 0, dy: 0, d: 0, mag: 0 };
    var cx = clampNum(x, rect.left, rect.left + rect.width);
    var cy = clampNum(y, rect.top, rect.top + rect.height);
    var vx = num(x) - cx, vy = num(y) - cy;
    var d = Math.sqrt(vx * vx + vy * vy);
    if (d > R.radius) return { dx: 0, dy: 0, d: d, mag: 0 };
    var mag = R.maxPx * (1 - d / R.radius);
    if (d === 0) {
      // cursor inside the element: pull toward the cursor from the rect's centre
      var ux = num(x) - (rect.left + rect.width / 2);
      var uy = num(y) - (rect.top + rect.height / 2);
      var ud = Math.sqrt(ux * ux + uy * uy);
      if (!ud) return { dx: 0, dy: 0, d: 0, mag: R.maxPx };
      return { dx: (ux / ud) * R.maxPx, dy: (uy / ud) * R.maxPx, d: 0, mag: R.maxPx };
    }
    return { dx: (vx / d) * mag, dy: (vy / d) * mag, d: d, mag: mag };
  }

  // Card tilt: at most maxDeg on each axis, leaning toward the cursor, plus the
  // moving highlight's position as a percentage of the card.
  function tiltFor(rect, x, y) {
    var T = PHYS.tilt;
    if (!rect || !(rect.width > 0) || !(rect.height > 0)) {
      return { rx: 0, ry: 0, hx: 50, hy: 50 };
    }
    var fx = clampNum((num(x) - rect.left) / rect.width, 0, 1) - 0.5;
    var fy = clampNum((num(y) - rect.top) / rect.height, 0, 1) - 0.5;
    // CSS rotateX(+): the top edge goes away from the viewer — so a cursor above
    // the centre (fy < 0) needs a negative angle to bring the top edge forward.
    return {
      rx: 2 * fy * T.maxDeg,
      ry: -2 * fx * T.maxDeg,
      hx: 50 + fx * 100,
      hy: 50 + fy * 100
    };
  }

  // Cursor spotlight: a 160px radial light at the cursor, the rest of the canvas
  // at 92% brightness (one gradient fill on an overlay canvas — the main canvas is
  // never repainted for the light, so the cost is a single fillRect per frame).
  function attachSpotlight(canvasEl, opts) {
    var o = opts || {};
    if (!doc || !isEl(canvasEl) || reducedMotion) return null;
    var S = PHYS.spotlight;
    var radius = num(o.radius) || S.radius;
    var dim = (o.dim === undefined) ? S.dim : num(o.dim);
    var ov = null;
    try {
      ov = doc.createElement("canvas");
      ov.className = "mp-light";
      ov.setAttribute("aria-hidden", "true");
      var st = ov.style;
      st.position = "static";
      st.display = "none";
      st.pointerEvents = "none";
      st.width = "100%";
      var parent = canvasEl.parentNode;
      if (parent && parent.insertBefore) parent.insertBefore(ov, canvasEl.nextSibling || null);
      else return null;
    } catch (e) { return null; }
    var ctx = (ov.getContext ? ov.getContext("2d") : null);
    if (!ctx) return null;

    function place() {
      var r = canvasEl.getBoundingClientRect ? canvasEl.getBoundingClientRect() : null;
      if (!r || !(r.width > 0) || !(r.height > 0)) return null;
      var dpr = (win && win.devicePixelRatio) || 1;
      var w = Math.round(r.width), h = Math.round(r.height);
      if (ov.width !== Math.round(w * dpr)) { ov.width = Math.round(w * dpr); ov.height = Math.round(h * dpr); }
      ov.style.height = h + "px";
      ov.style.marginTop = (-r.height) + "px";   // sits exactly over the main canvas
      ov.style.display = "block";
      return { r: r, w: w, h: h, dpr: dpr };
    }

    function draw(e) {
      var m = place();
      if (!m) return;
      var lx = num(e && e.clientX) - m.r.left;
      var ly = num(e && e.clientY) - m.r.top;
      ctx.setTransform(m.dpr, 0, 0, m.dpr, 0, 0);
      ctx.clearRect(0, 0, m.w, m.h);
      var g = null;
      try { g = ctx.createRadialGradient(lx, ly, 0, lx, ly, radius); } catch (err) { g = null; }
      if (!g) return;
      g.addColorStop(0, "rgba(0,0,0,0)");
      g.addColorStop(1, "rgba(0,0,0," + dim + ")");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, m.w, m.h);
    }
    function clear() {
      try { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, ov.width, ov.height); } catch (e) {}
      ov.style.display = "none";
    }
    var onMove = function (e) { draw(e); };
    var onLeave = function () { clear(); };
    try {
      canvasEl.addEventListener("pointermove", onMove);
      canvasEl.addEventListener("mouseleave", onLeave);
      canvasEl.addEventListener("pointerleave", onLeave);
    } catch (e) { return null; }
    return {
      el: ov, radius: radius, dim: dim, draw: draw, clear: clear,
      destroy: function () {
        try {
          canvasEl.removeEventListener("pointermove", onMove);
          canvasEl.removeEventListener("mouseleave", onLeave);
          canvasEl.removeEventListener("pointerleave", onLeave);
        } catch (e) {}
        if (ov.parentNode) ov.parentNode.removeChild(ov);
      }
    };
  }

  // Ripple: an expanding circle from the click point, 400 ms, 12% opacity.
  function rippleAt(el, clientX, clientY) {
    if (!doc || !isEl(el) || reducedMotion) return null;
    var r = el.getBoundingClientRect ? el.getBoundingClientRect() : null;
    if (!r) return null;
    var x = num(clientX) - r.left, y = num(clientY) - r.top;
    if (!isFinite(x) || !isFinite(y)) { x = r.width / 2; y = r.height / 2; }
    var span = Math.max(
      Math.sqrt(x * x + y * y),
      Math.sqrt((r.width - x) * (r.width - x) + y * y),
      Math.sqrt(x * x + (r.height - y) * (r.height - y)),
      Math.sqrt((r.width - x) * (r.width - x) + (r.height - y) * (r.height - y))
    );
    var size = Math.max(4, span * 2);
    var sp = doc.createElement("span");
    sp.className = "mp-ripple";
    sp.setAttribute("aria-hidden", "true");
    var st = sp.style;
    st.left = (x - size / 2) + "px";
    st.top = (y - size / 2) + "px";
    st.width = size + "px";
    st.height = size + "px";
    st.animationDuration = PHYS.ripple.ms + "ms";
    if (!el.appendChild) return null;
    el.appendChild(sp);
    var kill = function () { if (sp.parentNode) sp.parentNode.removeChild(sp); };
    if (typeof setTimeout === "function") setTimeout(kill, PHYS.ripple.ms + 60);
    return { el: sp, size: size, ms: PHYS.ripple.ms, alpha: PHYS.ripple.alpha };
  }

  // ── the DOM wiring for §7.2 (delegated, so it covers cards built later) ────
  function pressScaleOf() { return PHYS.press.scale; }

  function wirePress() {
    if (!doc || !doc.addEventListener || reducedMotion) return false;
    var press = new Map();          // element -> spring (scale)
    function springFor(el) {
      var s = press.get(el);
      if (!s) {
        s = springValue(1, PHYS.press.preset);
        s._onStep = function () {
          try { el.style.setProperty("--mp-scale", String(s.x)); } catch (e) {}
        };
        s._onSettle = function () {
          try {
            el.classList.remove("mp-press");
            el.style.removeProperty("--mp-scale");
          } catch (e) {}
          press.delete(el);
        };
        press.set(el, s);
      }
      return s;
    }
    function down(el) {
      if (!el) return;
      var s = springFor(el);
      try { el.classList.add("mp-press"); } catch (e) {}
      s.set(PHYS.press.scale);
      if (s.settled) { try { el.style.setProperty("--mp-scale", String(PHYS.press.scale)); } catch (e) {} }
    }
    function up(el) {
      var s = el ? press.get(el) : null;
      if (!s) return;
      s.set(1);
      if (s.settled) { try { el.classList.remove("mp-press"); el.style.removeProperty("--mp-scale"); } catch (e) {} press.delete(el); }
    }
    function targetOf(ev) {
      var t = ev && ev.target;
      try { return (t && t.closest) ? t.closest(PRESS_SELECTOR) : null; } catch (e) { return null; }
    }
    doc.addEventListener("pointerdown", function (ev) { down(targetOf(ev)); }, true);
    doc.addEventListener("pointerup", function (ev) { up(targetOf(ev)); }, true);
    doc.addEventListener("pointercancel", function () {
      Array.from(press.keys()).forEach(up);
    }, true);
    return true;
  }

  function wireMagnetic(root) {
    if (!doc || reducedMotion) return false;
    var scope = root || doc;
    var list = [];
    try { list = Array.prototype.slice.call(scope.querySelectorAll(MAGNETIC_SELECTOR)); } catch (e) { list = []; }
    if (!list.length) return false;
    var wired = list.map(function (el) {
      var sx = springValue(0, PHYS.magnetic.preset);
      var sy = springValue(0, PHYS.magnetic.preset);
      var apply = function () {
        try {
          el.style.setProperty("--mp-mx", sx.x.toFixed(3) + "px");
          el.style.setProperty("--mp-my", sy.x.toFixed(3) + "px");
        } catch (e) {}
      };
      sx._onStep = apply; sy._onStep = apply;
      return { el: el, sx: sx, sy: sy, apply: apply, on: false };
    });
    var off = function (w) {
      if (!w.on) return;
      w.on = false;
      try { w.el.classList.remove("mp-magnet"); } catch (e) {}
      w.sx.set(0); w.sy.set(0);
      if (w.sx.settled && w.sy.settled) {
        try { w.el.style.removeProperty("--mp-mx"); w.el.style.removeProperty("--mp-my"); } catch (e) {}
      }
    };
    function register(el) {
      var sx = springValue(0, PHYS.magnetic.preset);
      var sy = springValue(0, PHYS.magnetic.preset);
      var apply = function () {
        try {
          el.style.setProperty("--mp-mx", sx.x.toFixed(3) + "px");
          el.style.setProperty("--mp-my", sy.x.toFixed(3) + "px");
        } catch (e) {}
      };
      sx._onStep = apply; sy._onStep = apply;
      var w = { el: el, sx: sx, sy: sy, apply: apply, on: false };
      wired.push(w);
      return w;
    }
    // ONE delegated listener: the 24px band lives OUTSIDE the element too, so the
    // element's own pointermove would never see the cursor that pulls it.
    // Rects are read for every magnetic element first, then written — no thrash.
    var onMove = function (ev) {
      var x = num(ev && ev.clientX), y = num(ev && ev.clientY);
      // cards are built after boot: register a magnetic button the first time the
      // cursor reaches it (the query above only sees what existed at boot)
      var t = ev && ev.target;
      var fresh = null;
      try { fresh = (t && t.closest) ? t.closest(MAGNETIC_SELECTOR) : null; } catch (e) { fresh = null; }
      if (fresh && !wired.some(function (w) { return w.el === fresh; })) register(fresh);
      var rects = wired.map(function (w) {
        var r = w.el.getBoundingClientRect ? w.el.getBoundingClientRect() : null;
        return r ? { left: r.left, top: r.top, width: r.width, height: r.height } : null;
      });
      wired.forEach(function (w, i) {
        if (!rects[i]) return;
        var s = magneticShift(rects[i], x, y);
        if (s.mag <= 0) { off(w); return; }
        if (!w.on) { w.on = true; try { w.el.classList.add("mp-magnet"); } catch (e) {} }
        w.sx.set(s.dx); w.sy.set(s.dy);
        if (w.sx.settled) w.apply();
      });
    };
    scope.addEventListener("pointermove", onMove, { passive: true });
    scope.addEventListener("pointerleave", function () { wired.forEach(off); }, { passive: true });
    if (win && win.addEventListener) win.addEventListener("scroll", function () { wired.forEach(off); }, { passive: true });
    return true;
  }

  function wireTilt(root) {
    if (!doc || reducedMotion) return false;
    var scope = root || doc;
    var current = null, sx = null, sy = null;
    var apply = function () {
      if (!current) return;
      try {
        current.style.setProperty("--mp-rx", sx.x.toFixed(3) + "deg");
        current.style.setProperty("--mp-ry", sy.x.toFixed(3) + "deg");
      } catch (e) {}
    };
    var clear = function () {
      if (!current) return;
      var el = current;
      current = null;
      try {
        el.classList.remove("mp-tilt");
        el.style.removeProperty("--mp-rx");
        el.style.removeProperty("--mp-ry");
        el.style.removeProperty("--mp-hx");
        el.style.removeProperty("--mp-hy");
      } catch (e) {}
    };
    var onMove = function (ev) {
      var t = ev && ev.target;
      var card = null;
      try { card = (t && t.closest) ? t.closest(TILT_SELECTOR) : null; } catch (e) { card = null; }
      if (!card) { clear(); return; }
      var r = card.getBoundingClientRect ? card.getBoundingClientRect() : null;
      if (!r) return;
      if (card !== current) {
        clear();
        current = card;
        sx = springValue(0, "snappy");
        sy = springValue(0, "snappy");
        sx._onStep = apply; sy._onStep = apply;
        card.classList.add("mp-tilt");
      }
      var t2 = tiltFor({ left: r.left, top: r.top, width: r.width, height: r.height }, ev.clientX, ev.clientY);
      sx.set(t2.rx); sy.set(t2.ry);
      if (sx.settled) apply();
      try {
        card.style.setProperty("--mp-hx", t2.hx.toFixed(2) + "%");
        card.style.setProperty("--mp-hy", t2.hy.toFixed(2) + "%");
      } catch (e) {}
    };
    scope.addEventListener("pointermove", onMove, { passive: true });
    scope.addEventListener("pointerleave", clear, { passive: true });
    if (win && win.addEventListener) win.addEventListener("scroll", clear, { passive: true });
    return true;
  }

  // one call from app.js after boot: press on every button, magnetic on the
  // primary/view-switcher set, tilt on radar cards
  function wirePhysics(root) {
    if (reducedMotion) return { press: false, magnetic: false, tilt: false, reduced: true };
    return {
      press: wirePress(),
      magnetic: wireMagnetic(root),
      tilt: wireTilt(root),
      reduced: false
    };
  }

  // ── API ───────────────────────────────────────────────────────────────────
  var API = {
    SPRING: SPRING,
    springValue: springValue,
    stepAll: stepAll,              // manual stepping: Node harness / non-rAF hosts
    morph: morph,
    waveDelay: waveDelay,
    TUNING: { dtMax: DT_MAX, settleV: SETTLE_V, settleX: SETTLE_X },
    prefersReducedMotion: function () { return reducedMotion; },
    activeCount: function () { return live.length; },

    /* §7.1 morph surface */
    pageRectOf: pageRectOf,        // canvas item rect -> page coordinates
    pageCircleRect: pageCircleRect,
    MORPH: {
      fadeP: MORPH_FADE_P, settleP: MORPH_SETTLE_P, fadeMs: MORPH_FADE_MS,
      pageScale: PAGE_SCALE, pageDim: PAGE_DIM, pageBlur: PAGE_BLUR
    },
    lastMorph: function () { return lastHandle; },
    traces: function () { return traces.slice(); },
    lastTrace: function (kind) {
      for (var i = traces.length - 1; i >= 0; i--) {
        if (!kind || traces[i].kind === kind) return traces[i];
      }
      return null;
    },
    _clearTraces: function () { traces = []; lastHandle = null; },

    /* §7.2 micro-physics surface */
    PHYS: PHYS,
    magneticShift: magneticShift,
    tiltFor: tiltFor,
    attachSpotlight: attachSpotlight,
    rippleAt: rippleAt,
    wirePhysics: wirePhysics,

    /* test hooks — tools/test_motion.cjs / tools/test_morph.cjs only */
    _forceReducedMotion: function (v) { reducedMotion = !!v; },
    _resetReducedMotion: function () { reducedMotion = detectReducedMotion(); }
  };

  if (typeof module !== "undefined" && module && module.exports) module.exports = API;
  if (win) win.SatMapsMotion = API;
})();
