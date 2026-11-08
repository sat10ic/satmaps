"use strict";
/**
 * test_quadrant_semantics.cjs - Desk v2 raw tightness/activity quadrant (build-graph node
 * QUADRANT_SEMANTICS; SPEC section 5 "Quadrant - raw tightness/activity scatter" + section 4.2
 * shared interaction, section 2 binding contracts, section 6 renderer boundaries;
 * design/DESK_V2_EXECUTION_MAP.md node 29 verify command;
 * design/DESIGN_OVERLAYS_20260921.md for the marked-list pop-up).
 *
 * Must FAIL when:
 *   1. modules/quadrant_model.js, views/quadrant.js or styles/quadrant.css is missing, imports a
 *      legacy presentation file, derives a metric inside a view, or the view is not mounted in the
 *      RESEARCH tab only;
 *   2. x is not the RAW rmv reading from its declared source/version REVERSED (higher contraction to
 *      the right), or y is not the continuous rvol20 reading - both spot-checked against the frozen
 *      stores per name, not against the module's own output;
 *   3. the axis declarations do not state definition, unit, domain, direction and source/session, or
 *      the visible exact range does not equal the computed available domain of the plotted cohort;
 *   4. a name missing one coordinate is plotted anyway, or is not listed in "Unplaced (N)" with its
 *      metric-specific exact reason (both missing stays there);
 *   5. an invented cutoff, percentile, normalisation or zero imputation appears (source scan AND
 *      rendered-copy scan), or any semantic four-quadrant action-gate language appears;
 *   6. dashed reference guides render although no ledger-bound threshold exists;
 *   7. trails are offered although the frozen pack cannot support them (no PIT history for every
 *      plotted observation, no explicit session control) - the declared reason must render instead;
 *   8. hover/selection do not carry 1px vs 2px + a label + aria-selected (colour alone), roving
 *      focus / Home / End does not work, the selection is not shared with the desk, or search does
 *      not focus a plotted name display-only;
 *   9. the keyboard lasso checklist (Space mark/toggle, arrows, Enter marked-list pop-up, Escape
 *      clears the draft) is missing, or it filters the plotted set, the display filter, or the
 *      analytic cohort;
 *  10. the surface overflows at 1440 / 420 / 200% zoom, drops below the 16px body floor, loses a
 *      44px target, breaks reduced-motion parity, or raises a page error.
 *
 *   node design/desk_v2/tests/test_quadrant_semantics.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium (no jsdom); the bundle is built by tools/build_desk_v2.cjs if absent.
 */
const path = require("path");
const fs = require("fs");
const cp = require("child_process");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const MODEL = path.join(V2, "modules", "quadrant_model.js");
const VIEW = path.join(V2, "views", "quadrant.js");
const CSS = path.join(V2, "styles", "quadrant.css");
const SRC_HTML = path.join(V2, "desk_v2.src.html");
const SHELL = path.join(V2, "views", "shell.js");
const BUNDLE = path.join(V2, "desk_v2.html");
const BUILD_TOOL = path.join(SATMAPS, "tools", "build_desk_v2.cjs");

/* ---- the frozen pack, verified at author time (design/prototype/rts_histories.js @ 2026-09-18,
   the last declared date of its 20-date window; design/prototype/rts_data.js units[].rvol20) ---- */
const SESSION = "2026-09-18";
const COHORT = 32;
const X_MIN = 13.9, X_MAX = 61.1;            /* raw RMV:  BAFNAPH .. MACPOWER */
const Y_MIN = 0.34, Y_MAX = 17.31;           /* rvol20:    TBZ .. VIJIFIN */
const SPOT = [
  { symbol: "BAFNAPH", rmv: 13.9, rvol: 0.55 },
  { symbol: "MACPOWER", rmv: 61.1, rvol: 4.78 },
  { symbol: "VIJIFIN", rmv: 17.7, rvol: 17.31 }
];
const AXIS_LABELS = { x: "Raw RMV (tightness)", y: "Activity ratio (rvol20)" };

/* vocabulary that must never reach the surface: an invented cutoff / normalisation / percentile */
const NO_CUTOFF = ["percentile", "normalis", "normaliz", "z-score", "cutoff", "cut-off",
  "sweet spot", "buy zone", "sell zone", "top-left", "top left", "bottom-right", "bottom right",
  "zero-fill", "zero fill", "best corner", "action zone"];
/* affirmative action-gate language: a gate may only ever be DENIED in copy ("never an action gate"),
   never asserted, so any other sentence mentioning one is a failure */
function gateSentences(text) {
  return (String(text).match(/[^.]*\bgate\b[^.]*/gi) || [])
    .filter((s) => !/never an action gate/i.test(s));
}
const GATE_AFFIRM = [/\bbuy\b/i, /\bsell\b/i, /\bbest\b/i, /\bscore\b/i, /\bsignal\b/i, /\branked\b/i];
/* the F5-style jargon boundary (shell + e2e + heat lists): internal ids stay behind raw drills */
const JARGON = ["survivorship", "V00D", "V05", "satmaps.screen-payload", "rs63_pp", "rts_data",
  "provenance", "point-in-time membership", "THIS IS NOT A POINT-IN-TIME UNIVERSE", "units[]"];
const LEGACY_TOKENS = ["rts_game", "rts_app", "rts_tokens", "rts_atlas", "rts_guru", "rts_intraday",
  "modules/desk_", "desk_chrome", "desk_analytics", "desk_tiers", "desk_contracts", "desk_p0",
  "desk_gameplay", "desk_events", "desk_guru", "desk_intraday"];

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function read(p) { try { return fs.readFileSync(p, "utf8"); } catch (e) { return null; } }
/* scan CODE, never prose: a comment denying a cutoff must not trip the cutoff scan */
function code(p) {
  return String(read(p) || "").replace(/\/\*[\s\S]*?\*\//g, " ").replace(/\/\/[^\n]*/g, " ");
}
function canon(v) { return JSON.stringify(v === undefined ? null : v); }
function eq(a, b) { return canon(a) === canon(b); }

function loadStores() {
  const scope = {};
  ["rts_data.js", "rts_metrics.js", "rts_histories.js", "rts_ohlc.js", "rts_events.js"].forEach((f) => {
    const src = fs.readFileSync(path.join(SATMAPS, "design", "prototype", f), "utf8");
    new Function("window", src + "\nreturn window;")(scope);
  });
  return scope;
}
function mutate(scope, fn) {
  const copy = JSON.parse(JSON.stringify(scope));
  fn(copy);
  return copy;
}

async function main() {
  console.log("=== DESK v2 QUADRANT: raw reversed RMV vs continuous rvol20, unplaced list, lasso checklist ===");

  const Payload = require(path.join(V2, "adapters", "payload_adapter.js"));
  const Domain = require(path.join(V2, "adapters", "domain_adapter.js"));
  let Q = null;
  try { Q = require(MODEL); } catch (e) { Q = null; }
  const stores = loadStores();
  const snapshot = Payload.readStores(stores);
  const domain = Domain;

  /* ---------------------------------------------------------------- 0. sources + boundary */
  section("0. SOURCES AND PRESENTATION BOUNDARY (new files only, no legacy, no arithmetic in views/)");
  const view = read(VIEW), css = read(CSS), model = read(MODEL);
  const src = read(SRC_HTML) || "";
  ok(model !== null, "modules/quadrant_model.js exists (design/desk_v2/modules/quadrant_model.js)");
  ok(view !== null, "views/quadrant.js exists (design/desk_v2/views/quadrant.js)");
  ok(css !== null, "styles/quadrant.css exists (design/desk_v2/styles/quadrant.css)");
  ok(Q !== null && typeof Q.scatter === "function" && typeof Q.VERSION === "string",
    "the model exports the pure scatter builder (" + (Q ? Q.VERSION : "model missing") + ")");
  const newText = String(model || "") + String(view || "") + String(css || "");
  const legacyHits = LEGACY_TOKENS.filter((t) => newText.indexOf(t) !== -1);
  ok(legacyHits.length === 0, "the quadrant files reference no legacy presentation token (" +
    (legacyHits.join(", ") || "clean of " + LEGACY_TOKENS.length + " tokens)"));
  const viewCode = code(VIEW);
  const arithmetic = ["Math.", "parseFloat", "parseInt", "toFixed(", "Number("].filter((t) => viewCode.indexOf(t) !== -1);
  ok(arithmetic.length === 0, "the quadrant view performs no arithmetic/parse helper - the arithmetic lives in modules/quadrant_model.js (" +
    (arithmetic.join(",") || "clean") + ")");
  const modelCode = code(MODEL);
  const badMath = (modelCode.match(/Math\.[a-zA-Z]+/g) || [])
    .filter((m) => ["Math.round", "Math.max", "Math.min", "Math.floor", "Math.ceil", "Math.abs"].indexOf(m) === -1);
  ok(modelCode.indexOf("Math.random") === -1 && modelCode.indexOf("Date.now") === -1 &&
    modelCode.indexOf("new Date") === -1 && badMath.length === 0,
    "the model is deterministic and stays inside the declared geometry allowlist (" +
    (badMath.join(",") || "no forbidden Math call") + ", no clock, no randomness)");
  ok(!/\bcreateStore\b|\bfunction reduceState\b/.test(modelCode + viewCode),
    "neither new file owns presentation state (the store in desk_v2.js stays the only owner)");
  /* boot wiring: the entry html loads the model BEFORE the view, and links the quadrant stylesheet */
  const modelAt = src.indexOf('<script src="modules/quadrant_model.js">');
  const viewAt = src.indexOf('<script src="views/quadrant.js">');
  const cssAt = src.indexOf("styles/quadrant.css");
  ok(modelAt !== -1 && viewAt !== -1 && modelAt < viewAt,
    "the entry html loads the model ahead of the view (dependency order)");
  ok(cssAt !== -1, "the entry html links the quadrant stylesheet (styles/quadrant.css)");
  /* the mount point: the RESEARCH tab owns it, and the desk tab does not */
  const shellText = read(SHELL) || "";
  ok(/dv2-quadrant/.test(shellText), "views/shell.js declares the quadrant mount point (#dv2-quadrant)");
  const researchPanel = shellText.slice(shellText.indexOf('tab.id === "research"'), shellText.indexOf('tab.id === "research"') + 900);
  ok(/dv2-quadrant/.test(researchPanel),
    "the mount point is created for the Research tab in particular (not by the shared panel branch)");
  /* stylesheet conventions (same house rules as styles/heat.css + styles/tray.css) */
  const cssRaw = String(css || "").replace(/\/\*[\s\S]*?\*\//g, "");
  const selectors = (cssRaw.match(/(^|})\s*([^{}@]+)\{/g) || [])
    .map((m) => m.replace(/^[}\s]*/, "").replace(/\{$/, "").trim())
    .filter((sel) => sel.length > 0 && sel.charAt(0) !== "@");
  ok(selectors.length > 0 && selectors.every((sel) => sel.split(",").every((one) => one.indexOf(".desk-v2") !== -1)),
    "every quadrant css rule is scoped under .desk-v2 (" + selectors.length + " rules)");
  const bodies = (cssRaw.match(/\{([^{}]*)\}/g) || []).map((b) => b.slice(1, -1))
    .filter((b) => !/--dv2-/.test(b));
  const literals = bodies.filter((b) => /(?:^|[\s:(])\d+(?:\.\d+)?px/.test(b) || /#[0-9a-fA-F]{3,8}\b/.test(b));
  ok(literals.length === 0, "quadrant css consumes tokens only - no raw px literal, no raw hex colour (" +
    (literals.slice(0, 2).join(" | ") || "clean") + ")");
  const fonts = (String(css || "").match(/font-size:\s*([^;}]+)/g) || []);
  const small = fonts.filter((decl) => {
    const m = /(\d+(?:\.\d+)?)px/.exec(decl);
    return m && parseFloat(m[1]) < 16;
  });
  ok(small.length === 0, "no quadrant type size sits below the 16px floor (" + (small.join(" | ") || fonts.length + " declarations)"));
  ok(/\/\* BLOCK: quadrant \*\//.test(String(css || "")) && /\/\* END BLOCK: quadrant \*\//.test(String(css || "")),
    "styles/quadrant.css declares its named '/* BLOCK: quadrant */ ... /* END BLOCK: quadrant */' region");

  /* ---------------------------------------------------------------- 1. the model, on the real pack */
  section("1. MODEL: RAW REVERSED X, CONTINUOUS Y, AVAILABLE DOMAIN, UNPLACED (frozen pack)");
  if (Q === null) {
    ok(false, "1. modules/quadrant_model.js is missing, so no model assertion can run");
  } else {
    const m1 = Q.scatter(snapshot, Payload, domain);
    const m2 = Q.scatter(snapshot, Payload, domain);
    ok(eq(m1, m2), "two scatters over the same snapshot are byte-identical (deterministic, no clock)");
    ok(m1.availability === "available" && m1.points.length === COHORT && m1.counts.plotted === COHORT &&
      m1.counts.unplacedCount === 0,
      "all " + COHORT + " declared names carry both coordinates and are plotted (" +
      m1.counts.plotted + " plotted, " + m1.counts.unplacedCount + " unplaced)");
    /* x: RAW rmv straight from the histories store, never a derived or scaled value */
    const xBad = m1.points.filter((p) => {
      const h = stores.RTS_HISTORIES.symbols[p.symbol];
      const idx = stores.RTS_HISTORIES.dates.indexOf(SESSION);
      return !h || h.rmv[idx] !== p.x.value;
    });
    ok(xBad.length === 0, "every plotted x IS the raw rmv leaf declared by the history store at " + SESSION +
      " (checked name by name, " + (xBad.map((p) => p.symbol).join(",") || "0 mismatches") + ")");
    const yBad = m1.points.filter((p) => {
      const u = stores.RTS.units.filter((x) => x.symbol === p.symbol)[0];
      return !u || u.rvol20 !== p.y.value;
    });
    ok(yBad.length === 0, "every plotted y IS the declared rvol20 leaf (continuous, unrounded, unbucketed: " +
      (yBad.map((p) => p.symbol).join(",") || m1.points.filter((p) => String(p.y.value).indexOf(".") !== -1).length +
      " of " + COHORT + " carry a fractional ratio)") + ")");
    const spotBad = SPOT.filter((s) => {
      const p = m1.points.filter((x) => x.symbol === s.symbol)[0];
      return !p || p.x.value !== s.rmv || p.y.value !== s.rvol;
    });
    ok(spotBad.length === 0, "spot checks against the stores: " +
      SPOT.map((s) => s.symbol + " rmv " + s.rmv + "/rvol " + s.rvol).join(", ") + " (" +
      (spotBad.map((s) => s.symbol).join(",") || "all match") + ")");
    /* the reversal: higher raw rmv sits further RIGHT */
    const leftMost = m1.points.slice().sort((a, b) => a.x.pct - b.x.pct)[0];
    const rightMost = m1.points.slice().sort((a, b) => a.x.pct - b.x.pct)[m1.points.length - 1];
    ok(leftMost.x.value === X_MAX && rightMost.x.value === X_MIN,
      "the x axis is REVERSED: the highest raw contraction (" + leftMost.symbol + " " + leftMost.x.value +
      ") is leftmost and the lowest (" + rightMost.symbol + " " + rightMost.x.value + ") is rightmost");
    const monotone = m1.points.slice().sort((a, b) => a.x.pct - b.x.pct)
      .every((p, i, arr) => i === 0 || arr[i - 1].x.value >= p.x.value);
    ok(monotone, "x position is monotone in the raw reading (no re-ordering, no bucketing)");
    const yUp = m1.points.slice().sort((a, b) => a.y.pct - b.y.pct);
    ok(yUp[yUp.length - 1].y.value === Y_MAX && yUp[0].y.value === Y_MIN &&
      yUp[yUp.length - 1].y.pct === 100 && yUp[0].y.pct === 0,
      "the y axis is NOT reversed: higher activity is plotted higher (" + yUp[yUp.length - 1].symbol + " " +
      yUp[yUp.length - 1].y.value + " at the top, " + yUp[0].symbol + " " + yUp[0].y.value + " at the bottom)");
    /* the visible exact range == the actual available domain of the plotted cohort */
    const xs = m1.points.map((p) => p.x.value), ys = m1.points.map((p) => p.y.value);
    ok(m1.domain.x.min === Math.min.apply(null, xs) && m1.domain.x.max === Math.max.apply(null, xs) &&
      m1.domain.x.min === X_MIN && m1.domain.x.max === X_MAX,
      "the x domain is the actual available domain of the plotted cohort (" + m1.domain.x.min + " - " + m1.domain.x.max + ")");
    ok(m1.domain.y.min === Math.min.apply(null, ys) && m1.domain.y.max === Math.max.apply(null, ys) &&
      m1.domain.y.min === Y_MIN && m1.domain.y.max === Y_MAX,
      "the y domain is the actual available domain of the plotted cohort (" + m1.domain.y.min + " - " + m1.domain.y.max + ")");
    ok(m1.legend.rangeText.indexOf(String(X_MIN)) !== -1 && m1.legend.rangeText.indexOf(String(X_MAX)) !== -1 &&
      m1.legend.rangeText.indexOf(String(Y_MIN)) !== -1 && m1.legend.rangeText.indexOf(String(Y_MAX)) !== -1,
      "the visible range line states the exact ends of both axes (" + JSON.stringify(m1.legend.rangeText) + ")");
    /* axis declarations: definition, unit, domain, direction, source, session */
    ["x", "y"].forEach((axis) => {
      const a = m1.axes[axis];
      const parts = { definition: /rmv|RVOL|activity|tightness/i.test(String(a.definition)),
        unit: String(a.unit).length > 3, domain: String(a.domainText).indexOf(axis === "x" ? String(X_MIN) : String(Y_MIN)) !== -1,
        direction: /revers/i.test(String(a.direction)), source: String(a.sourcePlain).length > 3,
        session: String(a.session) === SESSION };
      ok(parts.definition && parts.unit && parts.domain && parts.direction && parts.source && parts.session,
        "the " + axis + " axis declaration states definition, unit, domain, direction, source and session (" +
        JSON.stringify({ definition: String(a.definition).slice(0, 40), unit: String(a.unit).slice(0, 30),
          direction: String(a.direction).slice(0, 30), source: String(a.sourcePlain).slice(0, 40), session: a.session }) + ")");
    });
    ok(/^reversed/.test(String(m1.axes.x.direction)) && /^not reversed/.test(String(m1.axes.y.direction)),
      "x declares its direction as reversed and y as not reversed (" +
      JSON.stringify(String(m1.axes.x.direction).slice(0, 40)) + " / " +
      JSON.stringify(String(m1.axes.y.direction).slice(0, 40)) + ")");
    ok(String(m1.axes.x.unit) === "index (raw)" && String(m1.axes.x.label) === AXIS_LABELS.x,
      "the x axis carries the payload-declared label and unit (" + m1.axes.x.label + " / " + m1.axes.x.unit + ")");
    ok(m1.axes.y.key === "rvol20" && m1.axes.x.key === "rmv_raw" && m1.axes.x.metricKey === "rmv",
      "the declared axis keys are rmv_raw (metric rmv) and rvol20, as SPEC 4.1 declares them");
    ok(String(m1.axes.x.window).indexOf("33 sessions") !== -1,
      "the x axis names the store's own declared window (" + m1.axes.x.window + ")");
    /* no percentile / normalisation / zero imputation in anything the surface will show, and no
       affirmative action-gate sentence anywhere in the model's own copy */
    const modelCopy = JSON.stringify([m1.axes, m1.legend, m1.unplaced]);
    const modelNoCut = NO_CUTOFF.filter((t) => modelCopy.toLowerCase().indexOf(t) !== -1);
    ok(modelNoCut.length === 0, "no cutoff/percentile/normalisation wording reaches the model's visible copy (" +
      (modelNoCut.join(",") || "clean of " + NO_CUTOFF.length + " tokens") + ")");
    const modelGate = gateSentences(modelCopy);
    const modelAffirm = GATE_AFFIRM.filter((rx) => rx.test(modelCopy));
    ok(modelGate.length === 0 && modelAffirm.length === 0,
      "no affirmative action-gate language exists in the model's copy (" +
      (modelGate.concat(modelAffirm.map(String)).join(" | ") || "the only mention of a gate is its denial") + ")");
    ok(m1.points.every((p) => p.x.value !== 0 && p.y.value !== 0),
      "no zero imputation: every plotted reading is the declared leaf, and a missing one is never rendered 0");
    /* no four-quadrant action gates anywhere in the model's copy */
    ok(/never|not a rule|display only|display-only/i.test(String(m1.legend.boundaryText)),
      "the surface declares its own boundary: comparison, never an action gate (" +
      JSON.stringify(String(m1.legend.boundaryText).slice(0, 90)) + ")");

    /* ---- unplaced: the model-level (node) path ---- */
    const mutatedScope = mutate(stores, (s) => {
      const idx = s.RTS_HISTORIES.dates.indexOf(SESSION);
      s.RTS.units.filter((u) => u.symbol === "MENONBE")[0].rvol20 = null;      /* y missing, x present */
      s.RTS_HISTORIES.symbols.SSWL.rmv[idx] = null;                            /* x missing, y present */
      delete s.RTS.units.filter((u) => u.symbol === "VELJAN")[0].rvol20;       /* both missing */
      s.RTS_HISTORIES.symbols.VELJAN.rmv[idx] = null;
      /* a name outside the declared source cohort: the plot is the cohort, so it is neither plotted
         nor unplaced - it is simply not in scope */
      s.RTS_HISTORIES.symbols.ZZSTRAY = { rmv: [1, 2, 3] };
    });
    const mu = Q.scatter(Payload.readStores(mutatedScope), Payload, domain);
    ok(mu.counts.plotted === COHORT - 3 && mu.counts.unplacedCount === 3 &&
      mu.counts.cohort === COHORT && mu.unplaced.every((r) => r.symbol !== "ZZSTRAY"),
      "a name missing one coordinate is NOT plotted and lands in the unplaced list (" +
      mu.counts.plotted + " plotted, " + mu.counts.unplacedCount + " unplaced; a name outside the " +
      "cohort stays out of scope)");
    const rowFor = (sym) => mu.unplaced.filter((r) => r.symbol === sym)[0];
    ok(mu.points.every((p) => ["MENONBE", "SSWL", "VELJAN"].indexOf(p.symbol) === -1),
      "none of the three incomplete names appears in the plotted set");
    const men = rowFor("MENONBE"), ssw = rowFor("SSWL");
    ok(!!men && men.missing.join("|") === "y" && /rvol20|Activity ratio/i.test(String(men.reason)) &&
      /MENONBE/.test(String(men.reason)),
      "the unplaced row for a missing y names the metric and the name exactly: " + JSON.stringify(String(men && men.reason).slice(0, 150)));
    ok(!!ssw && ssw.missing.join("|") === "x" && /rmv|Raw RMV/i.test(String(ssw.reason)) &&
      String(ssw.reason).indexOf("symbols.SSWL.rmv") !== -1,
      "the unplaced row for a missing x carries the source's own exact reason: " + JSON.stringify(String(ssw && ssw.reason).slice(0, 170)));
    ok(rowFor("VELJAN").missing.join("|") === "x|y",
      "a name missing BOTH coordinates stays in the unplaced list with both reasons (" + JSON.stringify(rowFor("VELJAN").missing) + ")");
    /* a whole missing store: policy state, never a plotted zero */
    const noHist = mutate(stores, (s) => { delete s.RTS_HISTORIES; });
    const mp = Q.scatter(Payload.readStores(noHist), Payload, domain);
    ok(mp.points.length === 0 && mp.counts.unplacedCount === COHORT &&
      mp.unplaced.every((r) => r.missing.indexOf("x") !== -1),
      "with the history store absent nothing is plotted and all " + COHORT + " names are unplaced with reasons");
    const emptyCohort = Q.scatter(Payload.readStores(mutate(stores, (s) => { s.RTS.units = []; })), Payload, domain);
    ok(emptyCohort.availability === "empty" && emptyCohort.points.length === 0 &&
      /declares no name|no declared/i.test(String(emptyCohort.reason)),
      "an empty cohort renders the empty state with a reason instead of an invented plot (" +
      JSON.stringify(String(emptyCohort.reason).slice(0, 90)) + ")");
    /* degenerate single-value domain: no division by zero, no normalisation */
    const flat = Q.scatter(Payload.readStores(mutate(stores, (s) => {
      const idx = s.RTS_HISTORIES.dates.indexOf(SESSION);
      Object.keys(s.RTS_HISTORIES.symbols).forEach((k) => { s.RTS_HISTORIES.symbols[k].rmv[idx] = 40; });
    })), Payload, domain);
    ok(flat.points.length === COHORT && flat.domain.x.single === true &&
      flat.points.every((p) => p.x.pct === 50) && /single value/i.test(String(flat.domain.x.note)),
      "a single-value x domain renders every point on one column with a note instead of dividing by zero (" +
      flat.points[0].x.pct + "%, " + JSON.stringify(String(flat.domain.x.note).slice(0, 80)) + ")");
    /* guides + trails declarations */
    ok(m1.legend.guides.present === false && /no ledger-bound/i.test(String(m1.legend.guides.reason)) &&
      /research guide/i.test(String(m1.legend.guides.reason)) && /not a rule/i.test(String(m1.legend.guides.reason)),
      "no reference guide renders and the reason says why (no ledger-bound threshold): " +
      JSON.stringify(String(m1.legend.guides.reason).slice(0, 140)));
    ok(m1.legend.trails.available === false,
      "trails are UNAVAILABLE on this pack (no PIT history for every plotted observation)");
    const tReason = String(m1.legend.trails.reason);
    ok(/point-in-time/i.test(tReason) && /session control/i.test(tReason) &&
      String(m1.legend.trails.checks.xSeries.of) === String(COHORT) &&
      String(m1.legend.trails.checks.ySeries.of) === String(COHORT) &&
      m1.legend.trails.checks.futureDates === 0 && tReason.indexOf("32") !== -1,
      "the trail reason states its exact checks and counts (" + JSON.stringify(tReason.slice(0, 170)) + ")");
    ok(m1.legend.trails.checks.pit === false && m1.legend.trails.checks.sessionControl === false,
      "the two decisive checks are declared false: pit=" + m1.legend.trails.checks.pit +
      ", sessionControl=" + m1.legend.trails.checks.sessionControl);
    /* the declared order (SPEC 2: alphabetical or source-declared only) */
    const expectedOrder = m1.points.map((p) => p.symbol).slice().sort();
    ok(eq(m1.order, expectedOrder) && m1.order.length === COHORT,
      "the plotted order is alphabetical by symbol (" + m1.order.slice(0, 4).join(", ") + " ...)");
    ok(typeof Q.findPoint === "function" && Q.findPoint(m1, "BAFNAPH").index ===
      m1.points.filter((p) => p.symbol === "BAFNAPH")[0].index,
      "the model exposes the symbol -> point lookup the search-to-focus path needs");
  }

  /* ---------------------------------------------------------------- 2. built bundle + boot */
  section("2. BUILT BUNDLE AND BOOT (mounted in the RESEARCH tab only)");
  const bundle = read(BUNDLE);
  ok(bundle !== null, "the built bundle design/desk_v2/desk_v2.html exists" +
    (bundle === null && fs.existsSync(BUILD_TOOL) ? " (build it with tools/build_desk_v2.cjs)" : ""));
  if (bundle !== null) {
    ok(bundle.indexOf("data-v2-module=\"quadrant\"") !== -1 || /dv2-quad/.test(bundle),
      "the bundle inlines the quadrant view (its markers are present)");
    ok(bundle.indexOf("dv2-quad-point") !== -1, "the bundle inlines the quadrant stylesheet (component classes present)");
    ok((bundle.match(/<style>/g) || []).length === 1, "the bundle still carries exactly ONE stylesheet element");
  }

  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; }
  catch (e) { chromium = null; }
  ok(chromium !== null, "playwright is available for the quadrant checks");
  if (chromium === null || bundle === null) return finish();

  const url = "file:///" + BUNDLE.split(path.sep).join("/");
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto(url, { waitUntil: "load" });
  await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });

  const boot = await page.evaluate(() => ({
    model: typeof ((window.DeskV2 || {}).QuadrantModel || {}).scatter,
    viewMount: typeof ((((window.DeskV2 || {}).views || {}).quadrant) || {}).mount,
    viewInstall: typeof ((((window.DeskV2 || {}).views || {}).quadrant) || {}).install,
    root: !!document.querySelector("#dv2-quad"),
    mountInResearch: (() => {
      const mount = document.querySelector("#dv2-quadrant");
      const panel = document.querySelector("#dv2-panel-research");
      return !!(mount && panel && panel.contains(mount));
    })(),
    mountInDesk: (() => {
      const mount = document.querySelector("#dv2-quadrant");
      const panel = document.querySelector("#dv2-panel-desk");
      return !!(mount && panel && panel.contains(mount));
    })(),
    quadrantInDesk: !!document.querySelector("#dv2-panel-desk #dv2-quad"),
    points: document.querySelectorAll("#dv2-quad [data-dv2-point]").length
  }));
  ok(boot.model === "function" && boot.viewMount === "function" && boot.viewInstall === "function",
    "the page exposes the quadrant model and the view (mount + install)");
  ok(boot.root === true && boot.mountInResearch === true && boot.mountInDesk === false &&
    boot.quadrantInDesk === false,
    "the quadrant is mounted in the RESEARCH tab only (mount inside #dv2-panel-research, nothing in #dv2-panel-desk)");
  ok(boot.points === COHORT, "the surface renders one control per plotted name without opening the tab (" +
    boot.points + ")");

  /* switch to Research and inspect the surface as the reader sees it */
  await page.evaluate(() => {
    window.__qdispatch = [];
    window.DeskV2.app.store.subscribe((out, ev) => { window.__qdispatch.push({ ev: ev || null, kind: out.intent ? out.intent.kind : null }); });
    window.DeskV2.app.store.dispatch({ type: "workspace.changed", workspace: "research", surface: "test" });
  });
  await page.waitForTimeout(60);

  section("3. RENDERED SCATTER: declared axes, exact range, unplaced list, no cutoff");
  const rendered = await page.evaluate(() => {
    const root = document.querySelector("#dv2-quad");
    const txt = (sel) => { const n = document.querySelector(sel); return n ? n.textContent.trim() : null; };
    const axisX = document.querySelector('[data-dv2-axis="x"]');
    const axisY = document.querySelector('[data-dv2-axis="y"]');
    const points = Array.from(document.querySelectorAll("#dv2-quad [data-dv2-point]"));
    return {
      panelText: (document.querySelector("#dv2-panel-research") || {}).innerText || "",
      text: root ? root.innerText : "",
      axisX: axisX ? axisX.textContent : null,
      axisY: axisY ? axisY.textContent : null,
      rangeText: txt("#dv2-quad-range"),
      unplacedTitle: txt("#dv2-quad-unplaced-title"),
      unplacedText: txt("#dv2-quad-unplaced"),
      legend: root ? Array.from(root.querySelectorAll("[data-dv2-note]")).map((n) => n.getAttribute("data-dv2-note") + "::" + n.textContent) : [],
      guidesNote: txt('[data-dv2-note="guides"]'),
      trailsNote: txt('[data-dv2-note="trails"]'),
      lassoNote: txt('[data-dv2-note="lasso"]'),
      dashed: Array.from(document.querySelectorAll("#dv2-quad [stroke-dasharray]")).length,
      guides: Array.from(document.querySelectorAll("#dv2-quad [data-dv2-guide]")).length,
      trailToggle: Array.from(document.querySelectorAll("#dv2-quad input[type=checkbox], #dv2-quad [data-dv2-trail-toggle], #dv2-quad [role=switch]")).length,
      pointData: points.slice(0, 3).map((p) => ({ sym: p.getAttribute("data-dv2-point"), rx: p.getAttribute("data-dv2-raw-x"),
        ry: p.getAttribute("data-dv2-raw-y"), sel: p.getAttribute("aria-selected"), tab: p.getAttribute("tabindex") })),
      tabs0: points.filter((p) => p.getAttribute("tabindex") === "0").length,
      bodyPx: Array.from(document.querySelectorAll("#dv2-quad p, #dv2-quad dd, #dv2-quad li"))
        .map((n) => parseFloat(getComputedStyle(n).fontSize)).filter((v) => v > 0)
    };
  });
  ok(/Raw RMV/.test(String(rendered.axisX)) && /index \(raw\)/.test(String(rendered.axisX)) &&
    /reversed/i.test(String(rendered.axisX)) && /higher contraction/i.test(String(rendered.axisX)) &&
    rendered.axisX.indexOf(SESSION) !== -1 && rendered.axisX.indexOf(String(X_MIN)) !== -1 &&
    rendered.axisX.indexOf(String(X_MAX)) !== -1,
    "the rendered x axis states definition, unit, direction (reversed), source/session and the exact range: " +
    JSON.stringify(String(rendered.axisX).slice(0, 190)));
  ok(/rvol20|activity/i.test(String(rendered.axisY)) && /not reversed/i.test(String(rendered.axisY)) &&
    rendered.axisY.indexOf(String(Y_MIN)) !== -1 && rendered.axisY.indexOf(String(Y_MAX)) !== -1 &&
    rendered.axisY.indexOf(SESSION) !== -1,
    "the rendered y axis states definition, unit, direction (not reversed), source/session and the exact range: " +
    JSON.stringify(String(rendered.axisY).slice(0, 190)));
  const modelRange = await page.evaluate(() => {
    const P = window.DeskV2.PayloadAdapter, D = window.DeskV2.DomainAdapter;
    const snap = P.readStores(window);
    return window.DeskV2.QuadrantModel.scatter(snap, P, D).legend.rangeText;
  });
  ok(rendered.rangeText === modelRange && String(rendered.rangeText).indexOf(String(X_MIN)) !== -1 &&
    String(rendered.rangeText).indexOf(String(Y_MAX)) !== -1,
    "the visible exact range EQUALS the computed available domain (" + JSON.stringify(rendered.rangeText) + ")");
  ok(rendered.unplacedTitle === "Unplaced (0)" &&
    /never plotted|never be plotted|not plotted/i.test(String(rendered.unplacedText)),
    "the unplaced list is present and honest with all names placed (" + JSON.stringify(rendered.unplacedTitle) + ")");
  ok(rendered.pointData.every((p) => p.rx && p.ry && p.sel === "false") && rendered.tabs0 === 1,
    "each point carries both raw readings and exactly one point is the roving tab stop (" +
    JSON.stringify(rendered.pointData.map((p) => p.sym + " x" + p.rx + " y" + p.ry)) + ")");
  ok(rendered.dashed === 0 && rendered.guides === 0 && String(rendered.guidesNote).length > 20 &&
    /research guide/i.test(String(rendered.guidesNote)) && /not a rule/i.test(String(rendered.guidesNote)) &&
    /no ledger-bound/i.test(String(rendered.guidesNote)),
    "no dashed research-guide line renders and the legend says why (" +
    JSON.stringify(String(rendered.guidesNote).slice(0, 120)) + ")");
  ok(rendered.trailToggle === 0 && /unavailable/i.test(String(rendered.trailsNote)) &&
    /no trail toggle/i.test(String(rendered.trailsNote)),
    "no trail toggle exists and the declared unavailability reason renders instead: " +
    JSON.stringify(String(rendered.trailsNote).slice(0, 150)));
  ok(String(rendered.lassoNote).length > 20 && /Space/.test(String(rendered.lassoNote)) &&
    /Enter/.test(String(rendered.lassoNote)) && /Escape/.test(String(rendered.lassoNote)),
    "the lasso checklist documents its own keys (Space / Enter / Escape)");
  const cutoffHits = NO_CUTOFF.filter((t) => String(rendered.panelText).toLowerCase().indexOf(t) !== -1);
  ok(cutoffHits.length === 0, "the rendered Research panel carries no cutoff/percentile/normalisation language (" +
    (cutoffHits.join(",") || "clean of " + NO_CUTOFF.length + " tokens") + ")");
  const renderGate = gateSentences(rendered.panelText);
  const renderAffirm = GATE_AFFIRM.filter((rx) => rx.test(String(rendered.panelText)));
  ok(renderGate.length === 0 && renderAffirm.length === 0,
    "the rendered Research panel carries no affirmative action-gate language (" +
    (renderGate.concat(renderAffirm.map(String)).join(" | ") || "no gate claim, no buy/sell/score/signal wording") + ")");
  const jargonHits = JARGON.filter((t) => String(rendered.panelText).toLowerCase().indexOf(t.toLowerCase()) !== -1);
  ok(jargonHits.length === 0, "the rendered copy keeps internal ids out of reading copy (" +
    (jargonHits.join(",") || "clean of " + JARGON.length + " tokens") + ")");
  ok(rendered.bodyPx.length > 0 && rendered.bodyPx.every((v) => v >= 16),
    "every quadrant paragraph is at or above the 16px body floor (" +
    (rendered.bodyPx.length ? Math.min.apply(null, rendered.bodyPx) + "px minimum across " + rendered.bodyPx.length + " blocks" : "no blocks") + ")");

  /* the reversal, measured on the live DOM: the highest raw RMV is the rightmost point */
  const geometry = await page.evaluate(() => {
    const boxes = Array.from(document.querySelectorAll("#dv2-quad [data-dv2-point]")).map((p) => ({
      sym: p.getAttribute("data-dv2-point"), rx: parseFloat(p.getAttribute("data-dv2-raw-x")),
      ry: parseFloat(p.getAttribute("data-dv2-raw-y")),
      left: p.getBoundingClientRect().left, top: p.getBoundingClientRect().top,
      w: p.getBoundingClientRect().width, h: p.getBoundingClientRect().height
    }));
    const zero = boxes.filter((b) => !(b.w > 0 && b.h > 0));
    const maxRaw = boxes.reduce((m, b) => (b.rx > m.rx ? b : m), boxes[0]);
    const minRaw = boxes.reduce((m, b) => (b.rx < m.rx ? b : m), boxes[0]);
    const maxAct = boxes.reduce((m, b) => (b.ry > m.ry ? b : m), boxes[0]);
    const minAct = boxes.reduce((m, b) => (b.ry < m.ry ? b : m), boxes[0]);
    const small = boxes.filter((b) => b.w < 44 || b.h < 44).map((b) => b.sym + " " + Math.round(b.w) + "x" + Math.round(b.h));
    return { count: boxes.length, zero: zero.map((b) => b.sym), small: small.slice(0, 5),
      maxRaw: { sym: maxRaw.sym, rx: maxRaw.rx, left: Math.round(maxRaw.left) },
      minRaw: { sym: minRaw.sym, rx: minRaw.rx, left: Math.round(minRaw.left) },
      maxAct: { sym: maxAct.sym, ry: maxAct.ry, top: Math.round(maxAct.top) },
      minAct: { sym: minAct.sym, ry: minAct.ry, top: Math.round(minAct.top) } };
  });
  ok(geometry.count === COHORT && geometry.zero.length === 0,
    "all " + COHORT + " plotted points are laid out in the plot box (" + geometry.zero.join(",") + ")");
  ok(geometry.maxRaw.left < geometry.minRaw.left,
    "on the live surface the highest raw contraction sits LEFT of the lowest (" + geometry.maxRaw.sym + " " +
    geometry.maxRaw.rx + " at " + geometry.maxRaw.left + "px < " + geometry.minRaw.sym + " " + geometry.minRaw.rx +
    " at " + geometry.minRaw.left + "px), i.e. the axis is reversed so tightening runs to the right");
  ok(geometry.maxAct.top < geometry.minAct.top,
    "the highest activity sits HIGHER than the lowest (" + geometry.maxAct.sym + " " + geometry.maxAct.ry +
    " at " + geometry.maxAct.top + "px < " + geometry.minAct.sym + " " + geometry.minAct.ry + " at " + geometry.minAct.top + "px)");
  ok(geometry.small.length === 0, "every point keeps a >= 44x44 target (" + (geometry.small.join(", ") || "all " + COHORT + " pass") + ")");

  section("4. HOVER + SHARED SELECTION (1px vs 2px outline, label, aria-selected, colour never alone)");
  const hoverState = await page.evaluate(() => {
    const p = document.querySelector('#dv2-quad [data-dv2-point="BAFNAPH"]');
    p.dispatchEvent(new PointerEvent("pointerover", { bubbles: true }));
    return { outline: getComputedStyle(p).outlineWidth, aria: p.getAttribute("aria-selected"),
      labelText: (document.querySelector('#dv2-quad [data-dv2-label="BAFNAPH"]') || {}).textContent || "",
      rootHover: document.querySelector("#dv2-quad").getAttribute("data-dv2-hover"),
      readout: (document.querySelector("#dv2-quad-readout") || {}).textContent || "",
      selectedCount: document.querySelectorAll('#dv2-quad [aria-selected="true"]').length };
  });
  ok(hoverState.outline === "1px" && hoverState.aria === "false" && hoverState.labelText.trim() === "" &&
    hoverState.selectedCount === 0,
    "hover previews with a 1px outline and no label, and never sets aria-selected (" +
    hoverState.outline + ", aria-selected=" + hoverState.aria + ")");
  ok(hoverState.rootHover === "BAFNAPH" && /13\.9/.test(hoverState.readout) && /0\.55/.test(hoverState.readout),
    "the hovered name is announced with both raw readings in the live readout (" +
    JSON.stringify(hoverState.readout.slice(0, 120)) + ")");
  const selectState = await page.evaluate(() => {
    window.__qdispatch.length = 0;
    const p = document.querySelector('#dv2-quad [data-dv2-point="BAFNAPH"]');
    p.click();
    const label = document.querySelector('#dv2-quad [data-dv2-label="BAFNAPH"]');
    return { outline: getComputedStyle(p).outlineWidth, aria: p.getAttribute("aria-selected"),
      labelText: label ? label.textContent : null, ariaSelectedCount: document.querySelectorAll('#dv2-quad [aria-selected="true"]').length,
      storeSymbol: window.DeskV2.app.store.getState().presentation.selectedSymbol,
      events: window.__qdispatch.map((d) => d.ev && d.ev.type),
      surfaces: window.__qdispatch.map((d) => d.ev && d.ev.surface),
      statusText: (document.querySelector("#dv2-selected") || {}).textContent || "" };
  });
  ok(selectState.outline === "2px" && selectState.aria === "true" && selectState.ariaSelectedCount === 1,
    "selection carries a 2px outline + aria-selected with exactly one selected point (" +
    selectState.outline + ", " + selectState.ariaSelectedCount + " selected)");
  ok(/BAFNAPH/.test(String(selectState.labelText)) && /13\.9/.test(String(selectState.labelText)) &&
    /0\.55/.test(String(selectState.labelText)),
    "the selected point renders its own label naming the symbol and both readings: " +
    JSON.stringify(String(selectState.labelText).slice(0, 120)));
  ok(selectState.events.indexOf("selection.changed") !== -1 && selectState.storeSymbol === "BAFNAPH" &&
    selectState.surfaces.indexOf("quadrant.point") !== -1,
    "clicking a point dispatches the shared select-symbol event (surface quadrant.point) (" +
    JSON.stringify(selectState.events) + " / " + JSON.stringify(selectState.surfaces) + ")");
  ok(selectState.statusText.indexOf("BAFNAPH") !== -1,
    "the desk-wide status readout follows the quadrant's selection (" + JSON.stringify(selectState.statusText) + ")");
  const reverseSync = await page.evaluate(() => {
    window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: "MACPOWER", surface: "test.other" });
    const sel = Array.from(document.querySelectorAll('#dv2-quad [data-dv2-point]')).filter((p) => p.getAttribute("aria-selected") === "true");
    return { symbols: sel.map((p) => p.getAttribute("data-dv2-point")).join(","),
      outline: sel.length ? getComputedStyle(sel[0]).outlineWidth : null };
  });
  ok(reverseSync.symbols === "MACPOWER" && reverseSync.outline === "2px",
    "a selection made anywhere else on the desk marks the same point here (" + reverseSync.symbols + ")");
  await page.evaluate(() => {
    window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: null, surface: "test.reset" });
    window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: "BAFNAPH", surface: "test.setup" });
  });

  section("5. ROVING FOCUS AND KEYBOARD (arrows, Home/End, search-to-focus display-only)");
  const rove = await page.evaluate(() => {
    const points = Array.from(document.querySelectorAll("#dv2-quad [data-dv2-point]"));
    const first = points[0];
    first.focus();
    const seq = [];
    const snapshot = () => ({
      active: document.activeElement ? document.activeElement.getAttribute("data-dv2-point") : null,
      tabStops: points.filter((p) => p.getAttribute("tabindex") === "0").map((p) => p.getAttribute("data-dv2-point"))
    });
    const press = (key) => {
      document.activeElement.dispatchEvent(new KeyboardEvent("keydown", { key: key, bubbles: true, cancelable: true }));
      seq.push(snapshot());
    };
    seq.push(snapshot());
    press("ArrowRight");
    press("End");
    press("ArrowLeft");
    press("Home");
    press("ArrowUp");
    const last = { active: seq[seq.length - 1].active, tabStops: seq[seq.length - 1].tabStops };
    const ring = (() => {
      const a = document.activeElement;
      const cs = getComputedStyle(a);
      const dot = document.querySelector('#dv2-quad [data-dv2-dot="' + a.getAttribute("data-dv2-point") + '"]');
      return { outline: cs.outlineStyle, width: cs.outlineWidth, dot: !!dot };
    })();
    return { order: points.map((p) => p.getAttribute("data-dv2-point")), seq: seq, last: last, ring: ring,
      points: points.length };
  });
  ok(rove.seq[0].active === rove.order[0] && rove.seq[1].active === rove.order[1],
    "ArrowRight moves the roving focus to the next plotted name (" + rove.seq[0].active + " -> " + rove.seq[1].active + ")");
  ok(rove.seq[2].active === rove.order[rove.order.length - 1],
    "End jumps to the last plotted name (" + rove.seq[2].active + ")");
  ok(rove.seq[3].active === rove.order[rove.order.length - 2],
    "ArrowLeft steps back (" + rove.seq[3].active + ")");
  ok(rove.seq[4].active === rove.order[0], "Home jumps to the first plotted name (" + rove.seq[4].active + ")");
  ok(rove.seq[5].active === rove.order[0],
    "ArrowUp at the first plotted name stays there - the walk clamps and never wraps (" + rove.seq[5].active + ")");
  ok(rove.seq.every((s) => s.tabStops.length === 1 && s.tabStops[0] === s.active),
    "exactly one plotted point stays in the tab order - the roving one (" +
    JSON.stringify(rove.seq.map((s) => s.tabStops)) + ")");
  ok(rove.ring.outline !== "none" && rove.ring.dot === true && parseFloat(rove.ring.width) >= 2,
    "the focused point draws a visible focus ring and keeps its own dot on the surface (" +
    rove.ring.outline + " " + rove.ring.width + ")");
  const searchFocus = await page.evaluate(() => {
    const before = { points: document.querySelectorAll("#dv2-quad [data-dv2-point]").length,
      filter: JSON.stringify(window.DeskV2.app.store.getState().presentation.displayFilter),
      dispatched: window.DeskV2.app.store.dispatched };
    const input = document.querySelector("#dv2-quad-search");
    input.value = "BAFNAP";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    const after = { active: document.activeElement ? document.activeElement.getAttribute("data-dv2-point") : null,
      points: document.querySelectorAll("#dv2-quad [data-dv2-point]").length,
      filter: JSON.stringify(window.DeskV2.app.store.getState().presentation.displayFilter),
      dispatched: window.DeskV2.app.store.dispatched };
    return { before: before, after: after,
      note: (document.querySelector("#dv2-quad-search-note") || {}).textContent || "" };
  });
  ok(searchFocus.after.active === "BAFNAPH",
    "search-to-focus moves focus onto the matching plotted name (" + searchFocus.after.active + ")");
  ok(searchFocus.before.points === searchFocus.after.points &&
    searchFocus.before.filter === searchFocus.after.filter &&
    searchFocus.before.dispatched === searchFocus.after.dispatched,
    "search-to-focus is display-only: the plotted set, the display filter and the store are untouched (" +
    searchFocus.after.points + " points, " + searchFocus.after.dispatched + " dispatches)");
  ok(/display only|display-only/i.test(String(searchFocus.note)) && /never hides|does not hide|no point is hidden/i.test(String(searchFocus.note)),
    "the search control states its own boundary: " + JSON.stringify(String(searchFocus.note).slice(0, 110)));

  section("6. KEYBOARD LASSO CHECKLIST (mark / navigate / toggle / Enter list / Escape) - never a filter");
  const lasso = await page.evaluate(async () => {
    const store = window.DeskV2.app.store;
    const PA = window.DeskV2.PayloadAdapter;
    const snap = PA.readStores(window);
    const popBefore = PA.sourceCohortPopulation(snap, store.getState().presentation.cohortMode);
    const points = Array.from(document.querySelectorAll("#dv2-quad [data-dv2-point]"));
    const key = (node, k) => node.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true }));
    const marks = () => Array.from(document.querySelectorAll('#dv2-quad [data-dv2-marked="true"]')).map((p) => p.getAttribute("data-dv2-point"));
    store.dispatched = 0;
    points[0].focus();
    key(document.activeElement, " ");                       /* mark 1 */
    key(document.activeElement, "ArrowRight");              /* navigate */
    key(document.activeElement, " ");                       /* mark 2 */
    const afterMarks = { marks: marks(), dispatched: store.dispatched,
      status: (document.querySelector("#dv2-quad-lasso-status") || {}).textContent || "",
      plotted: document.querySelectorAll("#dv2-quad [data-dv2-point]").length };
    key(document.activeElement, " ");                       /* toggle the same point off again */
    const afterToggle = { marks: marks(), plotted: document.querySelectorAll("#dv2-quad [data-dv2-point]").length };
    key(document.activeElement, " ");                       /* mark it again for the list */
    const focused = document.activeElement.getAttribute("data-dv2-point");
    const overlay = window.DeskV2Overlay;
    key(document.activeElement, "Enter");                   /* open the marked list */
    const panel = document.querySelector(".dv2-overlay-panel");
    const openState = {
      open: !!(overlay && overlay.isOpen && overlay.isOpen()),
      title: (document.querySelector("#dv2-overlay-title") || {}).textContent || "",
      body: panel ? panel.innerText : "",
      rows: Array.from(document.querySelectorAll("#dv2-quad-marked-list [data-dv2-marked-row]")).map((r) => r.getAttribute("data-dv2-marked-row")),
      closeBox: (() => { const c = document.querySelector(".dv2-overlay-close"); if (!c) return null;
        const b = c.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })()
    };
    /* the pop-up's own select control is the keyboard path into the shared selection */
    const selectBtn = document.querySelector('#dv2-quad-marked-list [data-dv2-marked-row="' + focused +
      '"] [data-dv2-marked-select]');
    store.dispatched = 0;
    if (selectBtn) selectBtn.click();
    const afterSelect = { symbol: store.getState().presentation.selectedSymbol, dispatched: store.dispatched };
    if (overlay && overlay.isOpen && overlay.isOpen()) overlay.close("test");
    const afterClose = { open: overlay && overlay.isOpen ? overlay.isOpen() : null,
      active: document.activeElement ? document.activeElement.getAttribute("data-dv2-point") : null };
    const popAfter = PA.sourceCohortPopulation(snap, store.getState().presentation.cohortMode);
    points[0].focus();
    key(document.activeElement, "Escape");                  /* clear the draft */
    const afterEscape = { marks: marks(), plotted: document.querySelectorAll("#dv2-quad [data-dv2-point]").length,
      selected: store.getState().presentation.selectedSymbol,
      filter: JSON.stringify(store.getState().presentation.displayFilter) };
    return { afterMarks: afterMarks, afterToggle: afterToggle, focused: focused, openState: openState,
      afterSelect: afterSelect, afterClose: afterClose, afterEscape: afterEscape,
      popBefore: popBefore, popAfter: popAfter };
  });
  ok(lasso.afterMarks.marks.length === 2 &&
    lasso.afterMarks.marks.indexOf(lasso.focused) !== -1,
    "Space marks the focused point and the arrows keep the checklist order (" + JSON.stringify(lasso.afterMarks.marks) + ")");
  ok(lasso.afterMarks.dispatched === 0 && lasso.popBefore.total === 32,
    "marking dispatches NOTHING to the store (draft display selection only, " + lasso.afterMarks.dispatched + " dispatches)");
  ok(/2 marked/.test(String(lasso.afterMarks.status)) || (new RegExp(lasso.afterMarks.marks.join("|"))).test(String(lasso.afterMarks.status)),
    "the mark counter states the draft exactly: " + JSON.stringify(String(lasso.afterMarks.status).slice(0, 110)));
  ok(lasso.afterToggle.marks.length === 1,
    "Space toggles the same point off again (" + lasso.afterToggle.marks.length + " marked)");
  ok(lasso.afterToggle.plotted === COHORT && lasso.afterMarks.plotted === COHORT,
    "marking never filters the plotted set (" + lasso.afterToggle.plotted + " of " + COHORT + " still plotted)");
  ok(lasso.openState.open === true && /Marked names/.test(String(lasso.openState.title)) &&
    lasso.openState.rows.length === 2 &&
    lasso.openState.rows.indexOf(lasso.focused) !== -1 && /13\.9|Raw RMV/i.test(String(lasso.openState.body)),
    "Enter opens the marked-list pop-up through the overlay fabric with the marked names and their readings (" +
    "open=" + lasso.openState.open + ", " + JSON.stringify(String(lasso.openState.title).slice(0, 40)) + " / " +
    JSON.stringify(lasso.openState.rows) + " / body " + String(lasso.openState.body).length + " chars)");
  ok(lasso.openState.closeBox && lasso.openState.closeBox.w >= 44 && lasso.openState.closeBox.h >= 44,
    "the pop-up keeps the 44px Close control the overlay law requires (" + JSON.stringify(lasso.openState.closeBox) + ")");
  ok(lasso.afterSelect.dispatched >= 1 && lasso.afterSelect.symbol === lasso.focused,
    "the marked list is the keyboard path into the shared selection (" + lasso.afterSelect.symbol +
    " after " + lasso.afterSelect.dispatched + " dispatch)");
  ok(lasso.afterClose.open === false && lasso.afterClose.active === lasso.focused,
    "closing the pop-up returns focus to the point that opened it (" + lasso.afterClose.active + ")");
  ok(lasso.afterEscape.marks.length === 0 && lasso.afterEscape.plotted === COHORT &&
    lasso.afterEscape.selected === lasso.focused && /"query":""/.test(lasso.afterEscape.filter),
    "Escape clears only the draft: marks 0, still " + lasso.afterEscape.plotted + " plotted, the shared selection and the display filter untouched");
  ok(eq(lasso.popBefore, lasso.popAfter),
    "the analytic cohort is byte-identical after the whole lasso flow (total " + lasso.popAfter.total + ", never a filter)");

  section("7. SPACING, ZOOM, REDUCED MOTION, NO PAGE ERRORS");
  async function probe(width, height, zoom, opts) {
    const c = await browser.newContext({ viewport: { width: width, height: height }, reducedMotion: (opts && opts.reduced) ? "reduce" : "no-preference" });
    const p = await c.newPage();
    const localErrs = [];
    p.on("pageerror", (e) => localErrs.push(e.message));
    await p.goto(url, { waitUntil: "load" });
    await p.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
    await p.evaluate(() => window.DeskV2.app.store.dispatch({ type: "workspace.changed", workspace: "research", surface: "test" }));
    if (zoom !== 1) await p.evaluate((z) => { document.documentElement.style.zoom = z; }, zoom);
    await p.waitForTimeout(80);
    const out = await p.evaluate(() => {
      const doc = document.documentElement;
      const root = document.querySelector("#dv2-quad");
      const points = Array.from(document.querySelectorAll("#dv2-quad [data-dv2-point]"));
      const wide = Array.from(document.querySelectorAll("#dv2-panel-research *")).filter((n) => {
        const b = n.getBoundingClientRect();
        return b.width > 0 && (b.right > doc.clientWidth + 1 || b.left < -1);
      }).map((n) => String(n.className) || n.tagName);
      const small = points.filter((p) => { const b = p.getBoundingClientRect(); return b.width > 0 && (b.width < 44 || b.height < 44); })
        .map((p) => p.getAttribute("data-dv2-point"));
      const first = points[0];
      first.click();
      const trans = getComputedStyle(first).transitionDuration;
      return {
        horizontalScroll: doc.scrollWidth > doc.clientWidth + 1,
        offenders: wide.slice(0, 4), points: points.length, smallTargets: small.slice(0, 4),
        rootScroll: root ? root.scrollWidth > root.clientWidth + 1 : null,
        plotted: points.length, selectedOutline: getComputedStyle(first).outlineWidth,
        transition: trans, rootState: root ? root.getAttribute("data-dv2-state") : null
      };
    });
    await c.close();
    return Object.assign(out, { errs: localErrs });
  }
  const wide = await probe(1440, 900, 1);
  ok(wide.horizontalScroll === false && wide.offenders.length === 0 && wide.rootScroll === false,
    "1440x900: the quadrant reflows with no horizontal overflow (" + (wide.offenders.join(", ") || "clean") + ")");
  ok(wide.selectedOutline === "2px" && wide.transition === "0s",
    "1440x900: selection keeps the 2px outline and the surface declares no motion of its own (" + wide.transition + ")");
  const narrow = await probe(420, 900, 1);
  ok(narrow.horizontalScroll === false && narrow.offenders.length === 0 && narrow.points === COHORT,
    "420x900: no horizontal overflow and every plotted name is still on the surface (" +
    (narrow.offenders.join(", ") || narrow.points + " points") + ")");
  const zoom200 = await probe(1000, 780, 2);
  ok(zoom200.horizontalScroll === false && zoom200.offenders.length === 0 && zoom200.points === COHORT,
    "200% zoom on a 1000px viewport: no overflow, plotted set intact (" + (zoom200.offenders.join(", ") || zoom200.points + " points") + ")");
  const reduced = await probe(1440, 900, 1, { reduced: true });
  ok(reduced.points === COHORT && reduced.selectedOutline === "2px" && reduced.transition === "0s" &&
    reduced.errs.length === 0,
    "reduced-motion parity: the same " + reduced.points + " points, the same persistent 2px outline, no transition (" +
    reduced.transition + ")");
  const allErrs = errs.concat(wide.errs, narrow.errs, zoom200.errs, reduced.errs);
  ok(allErrs.length === 0, "zero page errors across every quadrant context (" + allErrs.length +
    (allErrs.length ? ": " + allErrs[0] : "") + ")");

  await ctx.close();
  await browser.close();
  finish();
}

function finish() {
  console.log("\n=== QUADRANT SUITES: " + pass + " passed, " + fail + " failed ===");
  if (fail) {
    console.error("FAILURES:\n - " + failures.join("\n - "));
    process.exit(1);
  }
}

main().catch((e) => { console.error("SUITE ERROR: " + (e && e.stack ? e.stack : e)); process.exit(1); });
