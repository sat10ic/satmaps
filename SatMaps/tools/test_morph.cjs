// tools/test_morph.cjs — Checkpoint G (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §7.1/§7.2).
//
// Node harness for the shared-element morph and the micro-physics layer in
// ui/js/motion.js, with a stub DOM (no browser, no build):
//   rectTrace(morph): start = origin ±2px, end = target ±2px   |  pass
//   morph duration to settle                                   |  <= 650 ms
//   close returns to the SAME origin rect                      |  ±2px
//   reduced motion: 0 animation frames, capability kept        |  pass
//   press 0.94 · magnetic 6px/40px · tilt 6deg/8% · spotlight 260px/78% ·
//   ripple 400ms/12%                                           |  exact
//   (P1-17 uplift 2026-09-23: these were 0.96 / 3px·24px / 4deg / 160px·92%.)
//
// The trace is the overlay's own rect, one sample per integration frame (the
// harness drives the single rAF loop by hand through stepAll, exactly as
// tools/test_motion.cjs does), so the numbers below are MEASURED, not assumed.
//
//   node tools/test_morph.cjs < /dev/null
"use strict";

const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const DT = 1 / 60;                       // simulated frame step (60 fps)

let passed = 0, failed = 0;
let cardDrawerFrames = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}
function near(a, b, tol) { return typeof a === "number" && isFinite(a) && Math.abs(a - b) <= (tol === undefined ? 1e-9 : tol); }
function rectNear(r, e, tol) {
  return !!r && !!e && near(r.left, e.left, tol) && near(r.top, e.top, tol) &&
    near(r.width, e.width, tol) && near(r.height, e.height, tol);
}
function rstr(r) {
  return r ? `${r.left.toFixed(2)},${r.top.toFixed(2)} ${r.width.toFixed(2)}x${r.height.toFixed(2)}` : "null";
}

// ── stub DOM ────────────────────────────────────────────────────────────────
// rAF is deliberately ABSENT: the morph's springs land in the global registry and
// the harness steps them itself, so every frame is deterministic.
function makeEl(tag, opts) {
  const o = opts || {};
  const el = {
    nodeType: 1, tagName: String(tag).toUpperCase(), className: o.cls || "",
    children: [], parentNode: null, attrs: {}, listeners: {}, hidden: false,
    _css: o.css || {}, _rect: o.rect || { left: 0, top: 0, width: 0, height: 0 },
    _matches: o.matches || [], _qsa: o.qsa || [],
    classList: {
      add(c) { if (!el.classList.contains(c)) el.className = (el.className + " " + c).trim(); },
      remove(c) { el.className = el.className.split(" ").filter((x) => x && x !== c).join(" "); },
      contains(c) { return el.className.split(" ").indexOf(c) !== -1; },
      toggle(c, on) { if (on) el.classList.add(c); else el.classList.remove(c); }
    },
    setAttribute(k, v) { el.attrs[k] = v; },
    getAttribute(k) { return (k in el.attrs) ? el.attrs[k] : null; },
    appendChild(c) { el.children.push(c); c.parentNode = el; return c; },
    removeChild(c) { const i = el.children.indexOf(c); if (i >= 0) el.children.splice(i, 1); c.parentNode = null; return c; },
    insertBefore(c, ref) { const i = ref ? el.children.indexOf(ref) : -1; if (i < 0) el.children.push(c); else el.children.splice(i, 0, c); c.parentNode = el; return c; },
    querySelector() { return null; },
    querySelectorAll(sel) { return el._qsa.filter((x) => x._matches.indexOf(sel) !== -1 || x._cls === sel); },
    matches(sel) { return el._matches.indexOf(sel) !== -1; },
    closest(sel) { let n = el; while (n) { if (n._matches.indexOf(sel) !== -1 || n._cls === sel) return n; n = n.parentNode; } return null; },
    addEventListener(t, fn) { (el.listeners[t] || (el.listeners[t] = [])).push(fn); },
    removeEventListener(t, fn) { const a = el.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
    getBoundingClientRect() { return { left: el._rect.left, top: el._rect.top, width: el._rect.width, height: el._rect.height }; },
    offsetWidth: o.visible === false ? 0 : 100
  };
  el.style = {
    _p: {},
    setProperty(k, v) { el.style._p[k] = v; },
    removeProperty(k) { delete el.style._p[k]; },
    getPropertyValue(k) { return el.style._p[k] || ""; }
  };
  if (String(tag).toLowerCase() === "canvas") {
    el.width = 0; el.height = 0;
    el.ctx = makeCtx();
    el.getContext = () => el.ctx;
  }
  Object.defineProperty(el, "nextSibling", {
    get() {
      const p = el.parentNode;
      if (!p || !p.children) return null;
      const i = p.children.indexOf(el);
      return (i >= 0 && i < p.children.length - 1) ? p.children[i + 1] : null;
    }
  });
  return el;
}
function makeCtx() {
  const ops = [];
  let grad = null;
  const ctx = {
    ops, fillStyle: "#000", strokeStyle: "#000", lineWidth: 1, globalAlpha: 1,
    setTransform(...a) { ops.push({ op: "setTransform", a: a }); },
    clearRect(x, y, w, h) { ops.push({ op: "clearRect", x, y, w, h }); },
    fillRect(x, y, w, h) { ops.push({ op: "fillRect", x, y, w, h, fill: ctx.fillStyle }); },
    createRadialGradient(x0, y0, r0, x1, y1, r1) {
      grad = { x0, y0, r0, x1, y1, r1, stops: [], addColorStop(o, c) { grad.stops.push([o, c]); } };
      return grad;
    },
    get _grad() { return grad; }
  };
  return ctx;
}

const bodyEl = makeEl("body");
const htmlEl = makeEl("html");
const docStub = {
  body: bodyEl, documentElement: htmlEl, listeners: {},
  createElement: (t) => makeEl(t),
  getElementById(id) { return bodyEl.children.filter((c) => c.id === id)[0] || null; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  addEventListener(t, fn) { (docStub.listeners[t] || (docStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = docStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); }
};
const winStub = {
  devicePixelRatio: 2, innerWidth: 1600, innerHeight: 1000, listeners: {},
  getComputedStyle(el) {
    return { getPropertyValue(p) { if (p === "--surface-1") return "#141b24"; return (el && el._css && el._css[p]) || ""; } };
  },
  addEventListener(t, fn) { (winStub.listeners[t] || (winStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = winStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); }
};

global.window = winStub;
global.document = docStub;
// no global.requestAnimationFrame on purpose (deterministic stepping)

const M = require(path.join(REPO, "ui/js/motion.js"));
const CSS = fs.readFileSync(path.join(REPO, "ui/css/app.css"), "utf8");

function step(frames) { for (let i = 0; i < frames; i++) M.stepAll(DT); }
// frames between the first sample (t=0, exact origin) and the snap sample
function framesOf(trace) { return Math.max(0, trace.samples.length - 2); }
function simMs(trace) { return framesOf(trace) * DT * 1000; }

// ── fixtures (page px, 1600x1000 viewport) ──────────────────────────────────
function fixtures(pageHeight) {
  bodyEl.children.length = 0;
  const page = makeEl("div", { cls: "map", matches: ["#map, #bubblewrap, #screen-s1, #screen-s3, #screen-s4"],
    rect: { left: 0, top: 0, width: 1600, height: pageHeight || 0 } });
  const card = makeEl("div", { cls: "radar-card", rect: { left: 120, top: 700, width: 330, height: 320 }, css: { "background-color": "rgb(16, 23, 33)", "border-radius": "4px" } });
  card._matches = [".radar-card", ".sc-expanded, .hm-tip"];   // P1-17: tilt moved onto the expanded card
  card._cls = ".radar-card";
  page.appendChild(card);
  bodyEl.appendChild(page);
  const drawer = makeEl("aside", { rect: { left: 1160, top: 0, width: 440, height: 1000 }, css: { "background-color": "rgba(13, 19, 26, 0.97)", "border-radius": "0px" } });
  bodyEl.appendChild(drawer);
  const hmCanvas = makeEl("canvas", { rect: { left: 60, top: 180, width: 1440, height: 749 } });
  bodyEl.appendChild(hmCanvas);
  const flowCanvas = makeEl("canvas", { rect: { left: 60, top: 200, width: 1200, height: 700 } });
  bodyEl.appendChild(flowCanvas);
  const mini = makeEl("canvas", { rect: { left: 140, top: 900, width: 260, height: 64 }, css: { "background-color": "rgb(16, 23, 33)", "border-radius": "2px" } });
  bodyEl.appendChild(mini);
  const cw = makeEl("div", { rect: { left: 200, top: 120, width: 1000, height: 560 }, css: { "background-color": "rgb(10, 14, 19)", "border-radius": "6px" } });
  bodyEl.appendChild(cw);
  return { page, card, drawer, hmCanvas, flowCanvas, mini, cw };
}

console.log("test_morph.cjs — Checkpoint G (§7.1 morph + §7.2 micro-physics)");

// ═══ 1. §7.1 the morph: rectTrace, settle budget, close, page layer ═════════
console.log("\n=== §7.1 morph: radar card -> drawer ===");
{
  const F = fixtures(39322);
  M._clearTraces();
  let openDone = 0;
  const h = M.morph(F.card, F.drawer, { kind: "card-drawer", onDone: () => { openDone++; } });
  const ov = h.el;
  check("overlay created at the ORIGIN rect with the origin's bg + radius",
    !!ov && ov.attrs["data-satmaps-morph"] === "1" &&
    ov.style.left === "120px" && ov.style.top === "700px" &&
    ov.style.width === "330px" && ov.style.height === "320px" &&
    ov.style.background === "rgb(16, 23, 33)" && ov.style.borderRadius === "4px",
    ov ? `left=${ov.style.left} top=${ov.style.top} w=${ov.style.width} h=${ov.style.height} bg=${ov.style.background} r=${ov.style.borderRadius}` : "no overlay");
  check("target content starts hidden (opacity 0, transition none)",
    F.drawer.style.opacity === "0" && F.drawer.style.transition === "none");
  check("page layer behind the card gets the §7.1 step 6 dim/scale (0.96 / 0.60, applied once; P1-17 raised from 0.98 / 0.80)",
    F.page.classList.contains("mp-page") && Number(F.page.style._p["--mp-page-scale"]) === 0.96 &&
    Number(F.page.style._p["--mp-page-dim"]) === 0.6,
    `scale=${F.page.style._p["--mp-page-scale"]} dim=${F.page.style._p["--mp-page-dim"]}`);
  check("long scrolling map stays top-anchored while drawer is open",
    F.page.style.transformOrigin === "50% 0%", `origin=${F.page.style.transformOrigin}`);

  let cardDrawerFramesLocal = 0;
  const s0 = h.trace[0];
  check("rectTrace sample 0 = the origin rect exactly (start = origin ±2px)",
    !!s0 && rectNear(s0, { left: 120, top: 700, width: 330, height: 320 }, 2),
    rstr(s0));

  let fadeFrame = -1, bgFrame = -1, fr = 0, fadeTransition = null;
  while (M.activeCount() > 0 && fr < 400) {
    M.stepAll(DT); fr++;
    if (fadeFrame < 0 && F.drawer.style.opacity === "1") { fadeFrame = fr; fadeTransition = F.drawer.style.transition; }
    if (bgFrame < 0 && ov.style.background === "#141b24") bgFrame = fr;
    if (h.trace.length && h.trace[h.trace.length - 1].snap) break;
  }
  const tr = M.lastTrace("card-drawer");
  cardDrawerFramesLocal = framesOf(tr);
  cardDrawerFrames = cardDrawerFramesLocal;   // for the final MEASURED line
  const ms = simMs(tr);
  const last = tr.samples[tr.samples.length - 1];
  check("rectTrace last sample = the TARGET rect ±2px (snapped exactly)",
    rectNear(last, { left: 1160, top: 0, width: 440, height: 1000 }, 2) && last.snap === true,
    rstr(last));
  check("morph duration to settle <= 650 ms (heavy, simulated at 60 fps)",
    ms <= 650,
    cardDrawerFramesLocal + " frames = " + ms.toFixed(1) + " ms (budget 650)");
  check("the 70% fade lands inside the transition",
    fadeFrame > 0 && fadeFrame < cardDrawerFramesLocal,
    "content fade-in at frame " + fadeFrame + ", settle at frame " + cardDrawerFramesLocal + " (" + (fadeFrame / cardDrawerFramesLocal * 100).toFixed(0) + "% of the way)");
  check("background -> --surface-1 at the same 70% instant",
    bgFrame === fadeFrame && ov.style.background === "#141b24",
    `bg switched at frame ${bgFrame}`);
  check("the fade is the guide's 150 ms opacity transition (armed at 70%)",
    fadeTransition === "opacity 150ms linear",
    `drawer transition at the fade frame = "${fadeTransition}"`);
  step(60);   // drain the page-layer spring too (it is `smooth`, slower than heavy)
  check("overlay removed, target revealed, no springs left live",
    ov.parentNode === null && F.drawer.style.opacity === "" && M.activeCount() === 0,
    `live=${M.activeCount()}`);
  check("onDone fired exactly once, on the settle path",
    openDone === 1 && tr && tr.kind === "card-drawer" && tr.instant === false, `onDone=${openDone}`);
  check("page layer still holds scale 0.96 / dim 0.60 after the morph settles",
    Number(F.page.style._p["--mp-page-scale"]) === 0.96 && Number(F.page.style._p["--mp-page-dim"]) === 0.6,
    `scale=${F.page.style._p["--mp-page-scale"]} dim=${F.page.style._p["--mp-page-dim"]}`);
  const veil = bodyEl.children.filter((c) => c.className === "mp-veil")[0];
  check("§7.1 step 6: the dim rides a veil layer (40% => 60% brightness), the page only scales",
    !!veil && Number(veil.style._p["--mp-veil"]) > 0.39 && Number(veil.style._p["--mp-veil"]) <= 0.4 + 1e-9,
    veil ? `--mp-veil=${veil.style._p["--mp-veil"]}` : "no veil");

  // ── close: the reverse into the SAME stored origin rect ──────────────────
  M._clearTraces();
  let closed = false;
  h.close(() => { closed = true; });
  const cov = bodyEl.children.filter((c) => c.attrs && c.attrs["data-satmaps-morph"] === "1").pop();
  check("close opens an overlay at the TARGET rect with --surface-1",
    !!cov && cov.attrs["data-satmaps-morph"] === "1" && cov.style.left === "1160px" && cov.style.top === "0px" &&
    cov.style.width === "440px" && cov.style.height === "1000px" && cov.style.background === "#141b24",
    cov ? `${cov.style.left},${cov.style.top} ${cov.style.width}x${cov.style.height} bg=${cov.style.background}` : "none");
  let cframes = 0;
  while (M.activeCount() > 0 && cframes < 400) {
    M.stepAll(DT); cframes++;
    if (M.lastTrace("card-drawer:close") && M.lastTrace("card-drawer:close").samples.slice(-1)[0].snap) break;
  }
  const ctr = M.lastTrace("card-drawer:close");
  const clast = ctr.samples[ctr.samples.length - 1];
  check("close returns to the SAME origin rect ±2px",
    rectNear(clast, { left: 120, top: 700, width: 330, height: 320 }, 2) && clast.snap === true,
    rstr(clast));
  check("close duration <= 650 ms too", simMs(ctr) <= 650, `${framesOf(ctr)} frames = ${simMs(ctr).toFixed(1)} ms`);
  step(60);   // the page layer's restore spring is `smooth` — let it land
  check("close removed its overlay and released the page layer",
    cov.parentNode === null && !F.page.classList.contains("mp-page") && M.activeCount() === 0,
    `page class="${F.page.className}"`);
  check("close released the veil too (no dim left behind)",
    !!veil && veil.style._p["--mp-veil"] === undefined, veil ? `--mp-veil=${veil.style._p["--mp-veil"]}` : "no veil");
  check("close callback ran", closed === true);
  check("the stored origin is the one measured BEFORE the drawer opened",
    h.from.left === 120 && h.from.top === 700 && h.from.width === 330 && h.from.height === 320);
}

// A short page retains the established morph origin; only very tall scroll layers
// need top anchoring to prevent the scale transform from shifting content by a
// large fraction of the document height.
{
  const F = fixtures(1200);
  const h = M.morph(F.card, F.drawer, { kind: "card-drawer" });
  check("ordinary-height page keeps the existing 30% morph origin",
    F.page.style.transformOrigin === "50% 30%", `origin=${F.page.style.transformOrigin}`);
  h.close();
  step(60);
}

{
  const F = fixtures(39322);
  const h = M.morph(F.card, F.drawer, { kind: "card-drawer" });
  check("scrolling map taller than two viewports uses top morph origin",
    F.page.style.transformOrigin === "50% 0%", `origin=${F.page.style.transformOrigin}`);
  h.close();
  step(60);
}

// ═══ 2. §7.1 canvas items -> page coordinates ══════════════════════════════
console.log("\n=== §7.1 canvas items: heatmap tile / flow particle -> page coords ===");
{
  const F = fixtures();
  const tile = { x: 120, y: 200, width: 80, height: 40 };
  const pr = M.pageRectOf(F.hmCanvas, tile);
  check("pageRectOf: canvas page rect + tile rect (heatmap tile)",
    rectNear(pr, { left: 180, top: 380, width: 80, height: 40 }, 1e-9), rstr(pr));
  const pc = M.pageCircleRect(F.flowCanvas, 400, 250, 6);
  check("pageCircleRect: a particle's bounding box in page coordinates",
    rectNear(pc, { left: 454, top: 444, width: 12, height: 12 }, 1e-9), rstr(pc));
  check("pageRectOf accepts {x,y,w,h} as well as {x,y,width,height}",
    rectNear(M.pageRectOf(F.hmCanvas, { x: 10, y: 10, w: 20, h: 5 }), { left: 70, top: 190, width: 20, height: 5 }, 1e-9));
  check("pageRectOf guards a missing canvas / item", M.pageRectOf(null, tile) === null && M.pageRectOf(F.hmCanvas, null) === null);

  M._clearTraces();
  const h2 = M.morph(pr, F.drawer, { kind: "tile-drawer", pageEl: F.page });
  const s0 = h2.trace[0];
  check("tile -> card morph starts at the CONVERTED page rect ±2px",
    rectNear(s0, { left: 180, top: 380, width: 80, height: 40 }, 2), rstr(s0));
  let n = 0;
  while (M.activeCount() > 0 && n < 400) { M.stepAll(DT); n++; }
  const tr = M.lastTrace("tile-drawer");
  check("tile -> card ends at the drawer ±2px",
    rectNear(tr.samples[tr.samples.length - 1], { left: 1160, top: 0, width: 440, height: 1000 }, 2),
    rstr(tr.samples[tr.samples.length - 1]));
  check("tile -> card settles <= 650 ms", simMs(tr) <= 650, `${framesOf(tr)} frames = ${simMs(tr).toFixed(1)} ms`);

  M._clearTraces();
  const h3 = M.morph(pc, F.drawer, { kind: "particle-drawer", pageEl: F.page });
  check("particle -> card starts at the particle's box ±2px",
    rectNear(h3.trace[0], { left: 454, top: 444, width: 12, height: 12 }, 2), rstr(h3.trace[0]));
  let n3 = 0;
  while (M.activeCount() > 0 && n3 < 400) { M.stepAll(DT); n3++; }
  check("particle -> card ends at the drawer ±2px",
    rectNear(M.lastTrace("particle-drawer").samples.slice(-1)[0], { left: 1160, top: 0, width: 440, height: 1000 }, 2));

  M._clearTraces();
  const h4 = M.morph(F.mini, F.cw, { kind: "mini-chart" });
  check("mini-chart -> full chart starts at the mini canvas rect",
    rectNear(h4.trace[0], { left: 140, top: 900, width: 260, height: 64 }, 2), rstr(h4.trace[0]));
  check("mini-chart -> full chart: the canvas GROWS (both axes wider/taller at the target)",
    h4.to.width > h4.from.width && h4.to.height > h4.from.height,
    `${h4.from.width}x${h4.from.height} -> ${h4.to.width}x${h4.to.height}`);
  let n4 = 0;
  while (M.activeCount() > 0 && n4 < 400) { M.stepAll(DT); n4++; }
  const tr4 = M.lastTrace("mini-chart");
  check("mini-chart -> full chart ends at the workspace chart container ±2px",
    rectNear(tr4.samples[tr4.samples.length - 1], { left: 200, top: 120, width: 1000, height: 560 }, 2),
    rstr(tr4.samples[tr4.samples.length - 1]));
  check("mini-chart -> full chart settles <= 650 ms", simMs(tr4) <= 650, `${framesOf(tr4)} frames = ${simMs(tr4).toFixed(1)} ms`);
  check("every morph left the registry empty (no idle rAF)", M.activeCount() === 0);
}

// ═══ 3. reduced motion: instant, 0 animation frames, capability kept ═══════
console.log("\n=== §7.2 reduced motion: 0 animation frames ===");
{
  const F = fixtures();
  M._forceReducedMotion(true);
  M._clearTraces();
  const before = bodyEl.children.length;
  let done = 0;
  const h = M.morph(F.card, F.drawer, { kind: "card-drawer", onDone: () => { done++; } });
  check("reduced motion: morph is an instant handle (no overlay, 0 samples, 0 frames)",
    h.instant === true && h.el === null && h.trace.length === 0 && bodyEl.children.length === before,
    `instant=${h.instant} overlay=${h.el === null ? "none" : "created"} samples=${h.trace.length}`);
  check("reduced motion: onDone still runs (same capability)", done === 1);
  check("reduced motion: no springs were ever started", M.activeCount() === 0);
  check("reduced motion: the drawer is not left hidden (no inline opacity)",
    F.drawer.style.opacity === "" && F.drawer.style.transition === "");
  check("reduced motion: the page layer is untouched (no mp-page, no vars)",
    !F.page.classList.contains("mp-page") && F.page.style._p["--mp-page-scale"] === undefined);
  let cdone = 0;
  h.close(() => { cdone++; });
  check("reduced motion: close is instant and calls back", cdone === 1 && M.activeCount() === 0);
  const w = M.wirePhysics();
  check("reduced motion: wirePhysics binds NOTHING (press/magnetic/tilt all false)",
    w.press === false && w.magnetic === false && w.tilt === false && w.reduced === true,
    JSON.stringify(w));
  check("reduced motion: ripple and spotlight are no-ops",
    M.rippleAt(F.card, 10, 10) === null && M.attachSpotlight(F.hmCanvas) === null);
  const traceCount = M.traces().length;
  check("reduced motion: a trace is still recorded (instant, 0 samples) for the probe",
    M.lastTrace("card-drawer") && M.lastTrace("card-drawer").instant === true &&
    M.lastTrace("card-drawer").samples.length === 0, `traces=${traceCount}`);
  M._resetReducedMotion();
  check("reduced motion reset to the environment value", M.prefersReducedMotion() === false);
}

// ═══ 4. §7.2 micro-physics: the guide's own numbers ════════════════════════
console.log("\n=== §7.2 micro-physics parameters ===");
{
  const P = M.PHYS;
  // P1-17 (addendum §4.3): the raised amplitudes — these were 0.96 / 3px·24px /
  // 4deg / 160px·92% before the uplift.
  check("press = scale 0.94 on a snappy spring (P1-17: was 0.96)", P.press.scale === 0.94 && P.press.preset === "snappy");
  check("magnetic hover = 6px inside a 40px radius, snappy (P1-17: was 3px / 24px)",
    P.magnetic.maxPx === 6 && P.magnetic.radius === 40 && P.magnetic.preset === "snappy");
  check("card tilt = 6deg max + an 8% highlight (P1-17: was 4deg)", P.tilt.maxDeg === 6 && P.tilt.highlight === 0.08);
  check("cursor spotlight = 260px light, the rest at 78% brightness (dim 0.22; P1-17: was 160px / 0.08)",
    P.spotlight.radius === 260 && P.spotlight.dim === 0.22 && near(1 - P.spotlight.dim, 0.78));
  check("ripple = 400ms at 12% opacity", P.ripple.ms === 400 && P.ripple.alpha === 0.12);

  const rect = { left: 100, top: 100, width: 80, height: 40 };
  const at = (x, y) => M.magneticShift(rect, x, y);
  check("magnetic: full 6px at the edge (d = 0), direction toward the cursor",
    near(at(180, 120).mag, 6) && near(at(180, 120).dx, 6) && near(at(180, 120).dy, 0),
    JSON.stringify(at(180, 120)));
  check("magnetic: half (3px) at d = 20px (the radius is linear)",
    near(at(200, 120).mag, 3) && near(at(200, 120).dx, 3) && near(at(200, 120).dy, 0),
    JSON.stringify(at(200, 120)));
  check("magnetic: exactly 0 at the 40px boundary and beyond it",
    near(at(220, 120).mag, 0) && at(220, 120).dx === 0 && near(at(230, 120).mag, 0) &&
    at(230, 120).dx === 0 && at(100, 300).mag === 0,
    `d=40 -> ${at(220, 120).mag}, d=50 -> ${at(230, 120).mag}`);
  check("magnetic: never more than 6px, whatever the cursor does",
    [[100, 100], [180, 140], [140, 120], [99, 99], [1000, 1000]].every(([x, y]) => {
      const s = at(x, y);
      return Math.sqrt(s.dx * s.dx + s.dy * s.dy) <= 6 + 1e-9;
    }));
  check("magnetic: a cursor exactly at the centre pulls nowhere (no NaN)",
    at(140, 120).dx === 0 && at(140, 120).dy === 0 && at(140, 120).mag === 6);

  const card = { left: 0, top: 0, width: 200, height: 100 };
  const t0 = M.tiltFor(card, 100, 50);
  check("tilt: dead centre = 0deg on both axes, highlight at 50%/50%",
    t0.rx === 0 && t0.ry === 0 && t0.hx === 50 && t0.hy === 50, JSON.stringify(t0));
  const tr = M.tiltFor(card, 200, 0);
  check("tilt: top-right corner = -6deg / -6deg (toward the cursor), highlight 100%/0%",
    near(tr.rx, -6) && near(tr.ry, -6) && near(tr.hx, 100) && near(tr.hy, 0), JSON.stringify(tr));
  const bl = M.tiltFor(card, 0, 100);
  check("tilt: bottom-left corner = +6deg / +6deg, highlight 0%/100%",
    near(bl.rx, 6) && near(bl.ry, 6) && near(bl.hx, 0) && near(bl.hy, 100), JSON.stringify(bl));
  check("tilt: |angle| never exceeds 6deg, even for a cursor far outside",
    [[-500, -500], [900, 900], [0, 50], [200, 50]].every(([x, y]) => {
      const s = M.tiltFor(card, x, y);
      return Math.abs(s.rx) <= 6 + 1e-9 && Math.abs(s.ry) <= 6 + 1e-9;
    }));
  check("tilt: a degenerate rect (0x0) is guarded", M.tiltFor({ left: 0, top: 0, width: 0, height: 0 }, 5, 5).rx === 0);
}

// ═══ 5. §7.2 DOM effects: press, tilt wiring, ripple, spotlight ════════════
console.log("\n=== §7.2 DOM effects ===");
{
  const F = fixtures();
  const btn = makeEl("button", { cls: "sc-btn sc-btn-watch", rect: { left: 200, top: 900, width: 60, height: 28 } });
  btn._matches = ["button, .btn-toggle-col, .hm-crumb-all", ".sc-btn"];
  btn._cls = ".sc-btn";
  F.card.appendChild(btn);
  const docBefore = Object.keys(docStub.listeners).length;

  const w = M.wirePhysics(docStub);
  check("wirePhysics binds press (delegated) + tilt; magnetic finds nothing in this stub",
    w.press === true && w.tilt === true && w.reduced === false, JSON.stringify(w));
  check("press listeners are delegated on the document (pointerdown/up/cancel, capture)",
    (docStub.listeners.pointerdown || []).length === 1 && (docStub.listeners.pointerup || []).length === 1 &&
    (docStub.listeners.pointercancel || []).length === 1, `doc listener groups added: ${Object.keys(docStub.listeners).length - docBefore}`);

  // pointerdown on the button -> the press spring runs to PHYS.press.scale
  const ev = { target: btn, clientX: 210, clientY: 910 };
  (docStub.listeners.pointerdown || []).forEach((fn) => fn(ev));
  check("press: the button gets the mp-press class on pointer-down",
    btn.classList.contains("mp-press"));
  step(1);
  const v1 = Number(btn.style._p["--mp-scale"]);
  check("press: the scale spring is moving toward 0.94 (one frame in, still > 0.94)",
    v1 < 1 && v1 > 0.94, `--mp-scale=${btn.style._p["--mp-scale"]}`);
  step(60);
  check("press: after the snappy spring settles the class and the var are gone",
    !btn.classList.contains("mp-press") && btn.style._p["--mp-scale"] === undefined && M.activeCount() === 0,
    `scale=${btn.style._p["--mp-scale"]}`);
  (docStub.listeners.pointerup || []).forEach((fn) => fn(ev));
  check("press: pointer-up with nothing pressed is a clean no-op", M.activeCount() === 0);

  // tilt: the delegated pointermove finds the .radar-card under the cursor
  const mv = { target: btn, clientX: 130, clientY: 720 };   // inside F.card, left/top area
  const tiltFns = [];
  // tilt is bound on the document (scope = root passed to wirePhysics)
  Object.keys(docStub.listeners).forEach((k) => { if (k === "pointermove") tiltFns.push(...docStub.listeners[k]); });
  check("tilt: a pointermove listener is bound on the scope", tiltFns.length >= 1, `${tiltFns.length} listener(s)`);
  tiltFns.forEach((fn) => fn(mv));
  step(40);
  const rx = parseFloat(F.card.style._p["--mp-rx"]), ry = parseFloat(F.card.style._p["--mp-ry"]);
  check("tilt: the card under the cursor carries mp-tilt + rx/ry vars within ±6deg + a highlight position",
    F.card.classList.contains("mp-tilt") &&
    isFinite(rx) && isFinite(ry) && Math.abs(rx) <= 6 && Math.abs(ry) <= 6 &&
    F.card.style._p["--mp-hx"] !== undefined && F.card.style._p["--mp-hy"] !== undefined,
    `rx=${F.card.style._p["--mp-rx"]} ry=${F.card.style._p["--mp-ry"]} h=${F.card.style._p["--mp-hx"]}/${F.card.style._p["--mp-hy"]}`);

  // ripple: 400ms, 12%, centred on the click point
  const rp = M.rippleAt(btn, 210, 910);
  check("ripple: a span.mp-ripple lands in the button, 400ms, 12%",
    !!rp && rp.el.parentNode === btn && rp.el.style.animationDuration === "400ms" && rp.alpha === 0.12,
    `d=${rp && rp.el.style.width} ms=${rp && rp.el.style.animationDuration}`);
  check("ripple: the circle is centred on the click point and reaches every corner",
    near(rp.size, 2 * Math.max(
      Math.sqrt(10 * 10 + 10 * 10), Math.sqrt(50 * 50 + 10 * 10),
      Math.sqrt(10 * 10 + 18 * 18), Math.sqrt(50 * 50 + 18 * 18)), 1e-6),
    `size=${rp.size} (button 60x28, click at 10,10 from its corner)`);

  // spotlight: 260px light, the rest of the canvas at 78% (P1-17)
  const sp = M.attachSpotlight(F.hmCanvas);
  check("spotlight: an overlay canvas is inserted right after the map canvas",
    !!sp && sp.el.parentNode === F.hmCanvas.parentNode &&
    F.hmCanvas.parentNode.children.indexOf(sp.el) === F.hmCanvas.parentNode.children.indexOf(F.hmCanvas) + 1);
  check("spotlight: parameters are the addendum's (260px, dim 0.22 = 78% brightness)",
    sp.radius === 260 && near(sp.dim, 0.22));
  sp.draw({ clientX: 400, clientY: 500 });
  const g = sp.el.ctx._grad;
  check("spotlight: one gradient fill, centred on the cursor with r = 260",
    !!g && near(g.x1, 400 - 60) && near(g.y1, 500 - 180) && near(g.r1, 260) && near(g.r0, 0),
    g ? `c=(${g.x1},${g.y1}) r=${g.r1}` : "no gradient");
  check("spotlight: transparent at the centre, 22% black at the edge (the rest at 78%)",
    !!g && g.stops.length === 2 && g.stops[0][1] === "rgba(0,0,0,0)" && g.stops[1][1] === "rgba(0,0,0,0.22)",
    g ? JSON.stringify(g.stops) : "none");
  check("spotlight: the overlay is sized to the canvas and DPR-crisp (2x backing store)",
    sp.el.style.height === "749px" && sp.el.width === 1440 * 2 && sp.el.height === 749 * 2,
    `style.h=${sp.el.style.height} backing=${sp.el.width}x${sp.el.height} dpr=2`);
  sp.clear();
  check("spotlight: leaving the canvas hides the light again", sp.el.style.display === "none");
  sp.destroy();
  check("spotlight: destroy removes the overlay canvas", sp.el.parentNode === null);
}

// ═══ 6. the CSS ships with the effects + the reduced-motion guard ══════════
console.log("\n=== §7.1/§7.2 CSS ===");
{
  check("CSS: the morph overlay is pointer-transparent", /\[data-satmaps-morph\]\s*\{[^}]*pointer-events:\s*none/.test(CSS));
  check("CSS: .mp-page scales the page layer and .mp-veil carries the 20% dim",
    /\.mp-page\s*\{[^}]*scale\(var\(--mp-page-scale/.test(CSS) &&
    /\.mp-veil\s*\{[^}]*opacity:\s*var\(--mp-veil/.test(CSS) &&
    /\.mp-page\s*\{[^}]*will-change:\s*transform/.test(CSS));
  check("CSS: .mp-press scales by --mp-scale", /\.mp-press\s*\{[^}]*scale\(var\(--mp-scale/.test(CSS));
  check("CSS: .mp-magnet translates by --mp-mx/--mp-my", /\.mp-magnet\s*\{[^}]*translate3d\(var\(--mp-mx/.test(CSS));
  check("CSS: .radar-card.mp-tilt rotates by --mp-rx/--mp-ry", /\.radar-card\.mp-tilt\s*\{[^}]*rotateX\(var\(--mp-rx/.test(CSS) && /\.radar-card\.mp-tilt\s*\{[^}]*rotateY\(var\(--mp-ry/.test(CSS));
  check("CSS: the tilt highlight is a radial gradient at 8%", /\.radar-card\.mp-tilt::after\s*\{[\s\S]*?rgba\(255,255,255,0\.08\)/.test(CSS));
  check("CSS: the ripple is a 400ms keyframe at 12% white", /\.mp-ripple\s*\{[^}]*rgba\(255,255,255,0\.12\)/.test(CSS) && /@keyframes\s+mp-ripple/.test(CSS));
  check("CSS: the spotlight overlay canvas rule exists", /\.mp-light\s*\{[^}]*pointer-events:\s*none/.test(CSS));
  check("CSS: the drawer can be frozen while the morph runs (.mp-no-slide)",
    /\.drawer\.mp-no-slide\s*\{[^}]*transition:\s*none/.test(CSS));
  const rm = CSS.slice(CSS.indexOf("@media (prefers-reduced-motion: reduce)", CSS.indexOf("V1 Phase 7")));
  check("CSS: reduced motion kills every Phase 7 effect (transform:none + display:none)",
    /\.mp-page,\s*\.mp-press,\s*\.mp-magnet,\s*\.radar-card\.mp-tilt\s*\{\s*transform:none\s*!important/.test(rm) &&
    /\.mp-ripple,\s*\.mp-light(,\s*\.mp-veil)?\s*\{\s*display:none\s*!important/.test(rm) &&
    /\.drawer[^{]*\{\s*transition:none\s*!important/.test(rm));
}

console.log("");
console.log("MEASURED: card->drawer " + cardDrawerFrames + " frames = " + (cardDrawerFrames * DT * 1000).toFixed(1) +
  " ms simulated at 60 fps (the browser probe measures the wall-clock number)");
console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
if (failed) {
  console.log("FAILURES:");
  for (const f of failures) console.log("  - " + f);
  process.exit(1);
}
