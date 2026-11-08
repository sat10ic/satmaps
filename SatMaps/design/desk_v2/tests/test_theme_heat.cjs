"use strict";
/**
 * test_theme_heat.cjs - Desk v2 flat heat hero (build-graph node HEAT_FLAT_HERO; SPEC section 5
 * "Theme and industry heatmap" + "Coverage and degenerate scale", section 4.2 interaction, section 2
 * binding contracts; design/DESK_V2_EXECUTION_MAP.md node 24).
 *
 * Must FAIL when:
 *   1. the heat view / stylesheet / display model is missing, imports a legacy presentation file, or
 *      performs arithmetic inside views/ (the strict renderer rule: format, never derive);
 *   2. the flat hero is not the default surface: industry -> sub-industry tiles, alphabetical and
 *      stable, each carrying name + one selected lens value + availability/provenance + detector
 *      evidence + eligible/total/coverage, with the seven declared lenses;
 *   3. colour is driven by anything other than the one selected metric: the tile fill is recomputed
 *      here from the colour-scale artifact's fixed domain and palette and must match the DOM;
 *   4. the colourScale metadata is not the declared artifact's {metricKey,metricVersion,domain,
 *      transform,paletteVersion,cohortBasis,validFrom,validTo}, or it moves across drill/lens;
 *   5. a null domain does not render neutral with the artifact's declared reason, missing metadata
 *      does not render neutral + "scale unavailable: metadata missing", or min===max is not neutral;
 *   6. coverage is 0 (or any number) where its denominator is unknown - coverage must be null there;
 *   7. click/tap does not select (outline + label + aria-selected), Enter does not drill, the
 *      breadcrumb/back does not restore the parent, the display search changes a number, Inspect is
 *      not always visible, a target is under 44px, or selection is carried by colour alone;
 *   8. the heat region leaks internal ids into reading copy, drops below 16px body type, overflows at
 *      the capture widths, or breaks reduced-motion parity.
 *
 *   node design/desk_v2/tests/test_theme_heat.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium (no jsdom); the bundle is built by tools/build_desk_v2.cjs if absent.
 */
const path = require("path");
const fs = require("fs");
const cp = require("child_process");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const BUNDLE = path.join(V2, "desk_v2.html");
const BUILD_TOOL = path.join(SATMAPS, "tools", "build_desk_v2.cjs");
const SRC_HTML = path.join(V2, "desk_v2.src.html");
const VIEW = path.join(V2, "views", "heat_hero.js");
const CSS = path.join(V2, "styles", "heat.css");
const MODEL = path.join(V2, "modules", "heat_model.js");
const SCALES_JSON = path.join(SATMAPS, "design", "data", "v2_colour_scales.json");

/* the seven declared lenses, in the order the SPEC lists them (SPEC section 5 heat element) */
const LENS_IDS = ["strength", "change", "breadth", "participation", "tightness", "catalysts", "coverage"];
const LENS_LABELS = ["Strength", "Change", "Breadth", "Participation", "Tightness", "Catalysts", "Coverage"];
const SCALE_KEYS = ["metricKey", "metricVersion", "domain", "transform", "paletteVersion", "cohortBasis", "validFrom", "validTo"];
const SCALE_MISSING = "scale unavailable: metadata missing";
/* the F5 jargon boundary (shell + e2e lists) plus the store-path token the heat drills must keep hidden */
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
function code(p) {
  return String(read(p) || "").replace(/\/\*[\s\S]*?\*\//g, " ").replace(/\/\/[^\n]*/g, " ");
}

async function main() {
  console.log("=== DESK v2 HEAT FLAT HERO: flat industry tiles, seven lenses, fixed colourScale metadata, honest coverage ===");

  /* ---------------------------------------------------------------- 0. sources + boundary */
  section("0. HEAT SLICE SOURCES AND THE PRESENTATION BOUNDARY");
  const viewText = read(VIEW);
  const cssText = read(CSS);
  const modelText = read(MODEL);
  ok(viewText !== null, "views/heat_hero.js exists (design/desk_v2/views/heat_hero.js)");
  ok(cssText !== null, "styles/heat.css exists (design/desk_v2/styles/heat.css)");
  ok(modelText !== null, "modules/heat_model.js exists (the pure display model: palette mapping, coverage ratio)");
  ok(fs.existsSync(SCALES_JSON), "design/data/v2_colour_scales.json is present (the fixed colour-scale artifact)");
  const viewCode = code(VIEW);
  const modelCode = code(MODEL);
  const legacyHits = LEGACY_TOKENS.filter((t) =>
    String(viewText || "").indexOf(t) !== -1 || String(cssText || "").indexOf(t) !== -1 || String(modelText || "").indexOf(t) !== -1);
  ok(legacyHits.length === 0, "no heat source references a legacy presentation token (" +
    (legacyHits.join(", ") || "clean of " + LEGACY_TOKENS.length + " tokens)"));
  const arithmetic = ["Math.", "parseFloat", "parseInt", "toFixed(", "Number("].filter((t) => viewCode.indexOf(t) !== -1);
  ok(arithmetic.length === 0, "the heat VIEW performs no arithmetic/parse helper - it formats view models, never derives (" +
    (arithmetic.join(",") || "clean") + ")");
  const MODEL_MATH_ALLOW = ["Math.round", "Math.max", "Math.min", "Math.floor", "Math.ceil", "Math.abs", "Number("];
  const modelMath = (modelCode.match(/Math\.[a-zA-Z]+/g) || []).filter((m) => MODEL_MATH_ALLOW.indexOf(m) === -1);
  const modelParsers = ["parseFloat", "parseInt", "toFixed("].filter((t) => modelCode.indexOf(t) !== -1);
  ok(modelText !== null && modelMath.length === 0 && modelParsers.length === 0,
    "the display model stays inside the declared module allowlist (no Math.* outside round/max/min/floor/ceil/abs, no parse helper) (" +
    (modelMath.concat(modelParsers).join(",") || "clean") + ")");
  const forbidden = ["pnl", "reward", "score", "streak"].filter((f) =>
    new RegExp("(^|[\\{\\s,'\".])" + f + "\\s*:", "i").test(viewCode + " " + modelCode));
  ok(forbidden.length === 0, "no heat module declares a reward/score/streak/P&L field (" +
    (forbidden.join(",") || "clean of 4 field names") + ")");
  const srcHtml = read(SRC_HTML) || "";
  ok(/styles\/heat\.css/.test(srcHtml) && /views\/heat_hero\.js/.test(srcHtml) && /modules\/heat_model\.js/.test(srcHtml),
    "the entry html loads the heat stylesheet, the display model and the heat view");
  const order = [srcHtml.indexOf("modules/heat_model.js"), srcHtml.indexOf("views/heat_hero.js")];
  ok(order[0] !== -1 && order[1] !== -1 && order[0] < order[1],
    "the display model is inlined before the view that consumes it (dependency order)");
  ok(/views\.heat_hero\.install\(/.test(srcHtml), "the entry html boots the heat hero (views.heat_hero.install())");
  ok(/data-dv2-json="DeskV2ColourScales"|v2_colour_scales\.json/.test(srcHtml),
    "the entry html points at the fixed colour-scale artifact (inlined as data, never re-authored)");
  /* Scan DECLARATIONS, not prose or at-rules: the file header documents the type scale in px (as the
     shared token header does) and a breakpoint lives in a media-query prelude (the same house style
     desk_v2.css uses), so - exactly like the structure gate - the literal scan covers RULE BODIES;
     raw hex is additionally refused anywhere in the file. */
  const cssRaw = String(cssText || "").replace(/\/\*[\s\S]*?\*\//g, "");
  const bodyLiterals = [];
  const bodyRe = /\{([^{}]*)\}/g;
  let bodyMatch;
  while ((bodyMatch = bodyRe.exec(cssRaw)) !== null) {
    const body = bodyMatch[1];
    const hex = body.match(/#[0-9a-fA-F]{3,8}\b/g) || [];
    const px = body.match(/(?:^|[\s:(])\d+(?:\.\d+)?px/g) || [];
    if (px.length || hex.length) bodyLiterals.push((px.concat(hex)).join(","));
  }
  const anyHex = (cssRaw.match(/#[0-9a-fA-F]{3,8}\b/g) || []);
  ok(cssRaw.length > 0 && bodyLiterals.length === 0 && anyHex.length === 0,
    "styles/heat.css declares no raw px literal and no raw hex colour in any rule body - components consume tokens and artifact data only (" +
    (bodyLiterals.concat(anyHex).join(",") || "clean") + ")");
  ok(/\/\* BLOCK: heat \*\//.test(String(cssText || "")) && /\/\* END BLOCK: heat \*\//.test(String(cssText || "")),
    "styles/heat.css declares its named '/* BLOCK: heat */ ... /* END BLOCK: heat */' region");
  /* THEME_HEAT_SEMANTICS (this slice): the heat lenses consume the declared descriptive reducers
     (modules/analytics_reducers.js) instead of the desk authoring its own group statistics. The two
     source-level checks below are the wiring contract; the functional checks live in section 1
     (unit) and section 6 (browser). */
  ok(/DeskV2Analytics/.test(String(viewText || "")),
    "the heat view resolves the declared reducers (window.DeskV2Analytics) instead of authoring statistics");
  ok(/groupMetrics/.test(String(modelText || "")) && /evaluateDetector/.test(String(modelText || "")),
    "the display model consumes the reducers' own group reader (groupMetrics) and detector evaluator (evaluateDetector)");
  /* the declared reducers, loaded here as a plain module: this suite reads the SAME reason strings
     the desk must render (never re-typed by hand, so the browser assertions can be exact) */
  const analyticsLib = (() => {
    try { return require(path.join(V2, "modules", "analytics_reducers.js")); } catch (e) { return null; }
  })();
  ok(analyticsLib !== null && typeof analyticsLib.REASONS === "object",
    "modules/analytics_reducers.js loads in node so this suite can assert its exact reason strings (" +
    (analyticsLib ? Object.keys(analyticsLib.REASONS).length + " declared reasons" : "not loadable") + ")");
  const scoped = (cssRaw.replace(/\/\*[\s\S]*?\*\//g, "").match(/(^|})\s*([^{}@]+)\{/g) || [])
    .map((m) => m.replace(/^[}\s]*/, "").replace(/\{$/, "").trim())
    .filter((sel) => sel.length > 0 && sel.charAt(0) !== "@");
  ok(scoped.length > 0 && scoped.every((sel) => sel.split(",").every((one) => one.indexOf(".desk-v2") !== -1)),
    "every heat css rule is scoped under .desk-v2 (" + scoped.length + " rules)");

  /* ---------------------------------------------------------------- 1. the model unit contract */
  section("1. DISPLAY MODEL: one metric per colour, fixed domain, neutral on degenerate scales");
  let model = null;
  try { model = require(MODEL); } catch (e) { model = null; }
  ok(model !== null && typeof model.fillIndexFor === "function" && typeof model.coveragePercent === "function",
    "modules/heat_model.js exports the pure display helpers (fillIndexFor, coveragePercent)");
  if (model) {
    const artifact = JSON.parse(fs.readFileSync(SCALES_JSON, "utf8"));
    ok(typeof model.SCALE_MISSING_REASON === "string" && model.SCALE_MISSING_REASON === SCALE_MISSING,
      "the model declares the exact missing-metadata string (" + JSON.stringify(model.SCALE_MISSING_REASON) + ")");
    ok(Array.isArray(model.LENS_READINGS) && model.LENS_READINGS.length === LENS_IDS.length,
      "the model declares one reading rule per lens (" + (model.LENS_READINGS || []).length + " of " + LENS_IDS.length + ")");
    const lensIds = (model.LENS_READINGS || []).map((l) => l.id);
    ok(LENS_IDS.every((id) => lensIds.indexOf(id) !== -1),
      "the model covers the seven declared lenses exactly: " + LENS_IDS.join("/") + " (" + lensIds.join("/") + ")");
    const scaleVM = model.scaleFor(artifact, "rs63_pp");
    ok(scaleVM !== null && SCALE_KEYS.every((k) => Object.prototype.hasOwnProperty.call(scaleVM, k)),
      "a resolved colour scale carries the SPEC 4.5 metadata keys (" + (scaleVM ? Object.keys(scaleVM).join(",") : "none") + ")");
    ok(scaleVM && scaleVM.metricKey === "rs63_pp" && scaleVM.domain[0] === artifact.metrics.rs63_pp.domain[0] &&
      scaleVM.domain[1] === artifact.metrics.rs63_pp.domain[1] && scaleVM.paletteVersion === artifact.paletteVersion &&
      scaleVM.transform === "linear" && scaleVM.validFrom === artifact.asOf && scaleVM.validTo === null,
      "the resolved scale copies the artifact's own domain/transform/palette/validity, never a computed range (" +
      JSON.stringify(scaleVM && { m: scaleVM.metricKey, d: scaleVM.domain, p: scaleVM.paletteVersion, f: scaleVM.validFrom, t: scaleVM.validTo }) + ")");
    ok(scaleVM && scaleVM.cohortBasis === artifact.cohortBasis,
      "the resolved scale carries the artifact's cohort basis verbatim");
    const stops = artifact.palette.stops.length;
    const idxHi = model.fillIndexFor(253.9, scaleVM, stops);
    const idxLo = model.fillIndexFor(33.4, scaleVM, stops);
    ok(idxHi === stops - 1 && idxLo === 0,
      "a higher value maps to the darker end of the declared palette (" + idxLo + " .. " + idxHi + " of " + stops + ")");
    const lower = model.scaleFor(artifact, "rmv");
    ok(lower && lower.direction === "lower-darker" && model.fillIndexFor(lower.domain[0], lower, stops) === stops - 1 &&
      model.fillIndexFor(lower.domain[1], lower, stops) === 0,
      "the declared lower-darker direction inverts the ramp (0 is the darkest tightness)");
    ok(model.fillIndexFor(50, { domain: [10, 10], direction: "higher-darker" }, stops) === null,
      "min===max renders NEUTRAL (null index) - never a divide-by-zero or a silent rescale");
    ok(model.fillIndexFor(50, { domain: [null, null], direction: null }, stops) === null,
      "an undeclared domain renders NEUTRAL (null index)");
    ok(model.fillIndexFor(null, scaleVM, stops) === null && model.fillIndexFor("x", scaleVM, stops) === null,
      "a missing value renders NEUTRAL (null index) - no value is invented for the colour");
    const missing = model.scaleFor(artifact, "breadth_above20");
    ok(missing && missing.availability !== "available" && missing.reason === SCALE_MISSING && missing.domain[0] === null,
      "a metric the artifact does not declare resolves to the exact missing-metadata reason (" + JSON.stringify(missing && missing.reason) + ")");
    /* THEME_HEAT_SEMANTICS: delta5_median_rs63_pp was the null-domain placeholder ("reducers node
       not yet landed"). The reducers landed and the artifact was regenerated, so the Change metric
       is now a DECLARED range like the others; the null-domain honesty rule is asserted on the
       metrics that stay schema-blocked (event_count / delta5_breadth / observed_value_concentration)
       and the missing-entry rule on a metric the artifact does not declare at all. */
    const changeScale = model.scaleFor(artifact, "delta5_median_rs63_pp");
    ok(changeScale && changeScale.availability === "available" && changeScale.reason === null &&
      JSON.stringify(changeScale.domain) === JSON.stringify(artifact.metrics.delta5_median_rs63_pp.domain),
      "the regenerated Change scale is a DECLARED range now (" + JSON.stringify(changeScale && changeScale.domain) + ")");
    ok(changeScale && changeScale.displayDecimals === artifact.metrics.delta5_median_rs63_pp.displayDecimals &&
      typeof changeScale.displayDecimals === "number",
      "the scale carries the artifact's declared display precision (matched changes are exact store differences, " +
      "so the artifact declares how many decimals the reading prints: " + JSON.stringify(changeScale && changeScale.displayDecimals) + ")");
    const blockedScale = model.scaleFor(artifact, "event_count");
    ok(blockedScale && blockedScale.availability !== "available" && blockedScale.domain[0] === null &&
      blockedScale.reason === artifact.metrics.event_count.reason,
      "a schema-blocked metric resolves to the artifact's OWN declared reason, never a placeholder range (" +
      JSON.stringify(blockedScale && blockedScale.reason).slice(0, 110) + ")");
    ok(artifact.metrics.event_count.reason !== artifact.metrics.delta5_median_rs63_pp.reason &&
      /schema-blocked/.test(String(artifact.metrics.event_count.reason)),
      "the schema-blocked reasons replaced the obsolete 'reducers node not yet landed' placeholder");

    /* coverage: null when the denominator is unknown, never 0 */
    ok(model.coveragePercent(4, 4) === 100 && model.coveragePercent(3, 4) === 75,
      "coverage is a declared ratio of counted names (3 of 4 -> 75%)");
    ok(model.coveragePercent(0, 4) === 0,
      "a genuinely empty numerator with a declared denominator is 0 (a counted zero, not a zero-fill)");
    ok(model.coveragePercent(null, 4) === null && model.coveragePercent(4, null) === null &&
      model.coveragePercent(4, 0) === null && model.coveragePercent(4, undefined) === null,
      "coverage is NULL when its denominator (or its numerator) is unknown - never 0");
    const inkDark = model.inkKindFor("#f1e8d8");
    const inkLight = model.inkKindFor("#2a2013");
    ok(inkDark !== inkLight && typeof inkDark === "string" && typeof inkLight === "string",
      "the model picks a readable ink for a light and a dark palette stop (" + inkDark + " / " + inkLight + ")");
    /* F17 (design-review copy defect): the coverage reason must name the UNDECLARED side. When the
       pack declares the denominator (member_count) and the LENS declares no per-name reading
       (memberKey null - Catalysts; Change before its reducer landed), the reason is the missing
       reading, not a missing denominator. "unknown denominator" stays reserved for a denominator the
       pack does not declare. THEME_HEAT_SEMANTICS: the lens this rule is pinned to is now Catalysts
       (the Change lens reads the declared reducer, so it carries counted coverage of its own). */
    const unitKnownDenom = model.groupVM(null, null, null,
      { id: "unit-known", name: "Unit industry, declared denominator", members: ["A", "B", "C", "D"],
        member_count: 4, median_rs63_pp: 41.2, richness: null, with_setup: 2, provenance: {} },
      "industry", null, "catalysts", model.lensRule("catalysts"));
    ok(unitKnownDenom.memberCount === 4 && unitKnownDenom.eligible === null && unitKnownDenom.coverage === null &&
      /no per-name reading declared for this lens/.test(String(unitKnownDenom.coverageReason)) &&
      !/unknown denominator|denominator is unknown/i.test(String(unitKnownDenom.coverageReason)),
      "F17 a KNOWN denominator with no declared per-name reading says exactly that (" +
      JSON.stringify(String(unitKnownDenom.coverageReason)) + ")");
    const unitNoDenom = model.groupVM(null, null, null,
      { id: "unit-none", name: "Unit industry, no declared denominator", members: [] },
      "industry", null, "catalysts", model.lensRule("catalysts"));
    ok(unitNoDenom.memberCount === null && unitNoDenom.coverage === null &&
      /denominator/.test(String(unitNoDenom.coverageReason)) && !/per-name/i.test(String(unitNoDenom.coverageReason)),
      "F17 an UNDECLARED denominator keeps the unknown-denominator reason (" +
      JSON.stringify(String(unitNoDenom.coverageReason)) + ")");

    /* ---------------------------------------------------------------- 1B. THE LIVE REDUCERS
       THEME_HEAT_SEMANTICS: Change / Breadth / Participation / Tightness read
       window.DeskV2Analytics.groupMetrics; Strength keeps the pack-declared median (with the reduced
       median reconciled and any disagreement disclosed); the schema-blocked reducers (delta5_breadth,
       event_count, observed_value_concentration) render unavailable with the reducer's EXACT reason
       and are never zero-filled. This block pins the model contract on a self-contained fixture whose
       expected values are computed here, by hand (no call into the reducers for the expectation). */
    section("1B. THE LENS READINGS CONSUME THE DECLARED REDUCERS (unit fixture, hand-computed)");
    const ANALYTICS_PATH = path.join(V2, "modules", "analytics_reducers.js");
    let analytics = null;
    try { analytics = require(ANALYTICS_PATH); } catch (e) { analytics = null; }
    const payloadAdapter = require(path.join(V2, "adapters", "payload_adapter.js"));
    ok(analytics !== null && typeof analytics.groupMetrics === "function" && typeof analytics.evaluateDetector === "function",
      "the declared descriptive reducers load as a plain module (READ-ONLY consume of modules/analytics_reducers.js)");
    const LENS_WIRING = {
      strength: ["declared-group-median", "median_rs63_pp"],
      change: ["reducer-metric", "delta5_median_rs63_pp"],
      breadth: ["reducer-metric", "breadth_above20"],
      participation: ["reducer-metric", "median_rvol20"],
      tightness: ["reducer-distribution", "rmv_distribution"],
      catalysts: ["reducer-blocked", "event_count"],
      coverage: ["group-coverage", null]
    };
    const wiringBad = Object.keys(LENS_WIRING).filter((id) => {
      const r = model.lensRule(id);
      return !r || r.reading !== LENS_WIRING[id][0] || (r.reducerKey === undefined ? null : r.reducerKey) !== LENS_WIRING[id][1];
    });
    ok(wiringBad.length === 0, "every lens declares the reading kind and the reducer metric it consumes (" +
      Object.keys(LENS_WIRING).map((id) => id + "=" + model.lensRule(id).reading).join(" ") + ")");
    if (analytics !== null) {
      const dupReasons = Object.keys(analytics.REASONS).map((k) => analytics.REASONS[k])
        .filter((v) => String(modelText || "").indexOf(v) !== -1);
      ok(dupReasons.length === 0,
        "the display model re-declares NONE of the reducers' reasons - it reads them live, so a blocked metric can never drift (" +
        (dupReasons.join(" | ").slice(0, 90) || "0 of " + Object.keys(analytics.REASONS).length + " reasons copied") + ")");
      const FXS = ["s1", "s2", "s3", "s4", "s5", "s6"];
      const fxUnits = [
        { symbol: "A", rs63_pp: 20, rvol20: 2, above20: true, replay: [{ session: "s1", rs63_pp: 10 }, { session: "s6", rs63_pp: 20 }] },
        { symbol: "B", rs63_pp: 10, rvol20: 1, above20: false, replay: [{ session: "s1", rs63_pp: 12 }, { session: "s6", rs63_pp: 10 }] },
        { symbol: "C", rs63_pp: 30, rvol20: 3, above20: true, replay: [{ session: "s1", rs63_pp: 25 }, { session: "s6", rs63_pp: 30 }] },
        { symbol: "D", rs63_pp: 40, rvol20: 4, above20: true, replay: [{ session: "s1", rs63_pp: 35 }, { session: "s6", rs63_pp: 40 }] }
      ];
      const fxSnapshot = { stores: {
        RTS: { present: true, asof: "s6", version: "1.0.0", raw: { units: fxUnits, sessions: FXS, session: "s6",
          schema_version: "1.0.0", universe: { basis: "declared for this unit fixture only" } } },
        RTS_HISTORIES: { present: true, asof: "s6", version: "h1", raw: { asof: "s6", dates: ["s6"], symbols: { A: { rmv: [8] }, B: { rmv: [12] }, C: { rmv: [20] }, D: { rmv: [30] } } } },
        RTS_EVENTS: { present: true, asof: "s6", version: "e1", raw: { asof: "s6" } }
      } };
      const fxGroup = { id: "unit-industry", name: "Unit industry", members: ["A", "B", "C", "D"], member_count: 4,
        median_rs63_pp: 30, richness: null, with_setup: 2, provenance: {}, sub_territories: [] };
      const ctx = { analytics: analytics, artifact: artifact };
      const changeVM = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "change", model.lensRule("change"), ctx);
      ok(changeVM.reading.value === 5 && changeVM.reading.unit === "percentile points (pp)" && changeVM.reading.reason === null &&
        changeVM.reading.metricKey === "delta5_median_rs63_pp",
        "the Change lens renders the reducer's matched five-session median (deltas 10/-2/5/5 -> 5, got " +
        JSON.stringify(changeVM.reading.value) + ")");
      ok(changeVM.eligible === 4 && changeVM.memberCount === 4 && changeVM.coverage === 100 && changeVM.reading.matched === 4,
        "the Change tile's eligible/total/coverage are the reducer's own counted records (" + changeVM.eligible + "/" +
        changeVM.memberCount + " -> " + changeVM.coverage + "%)");
      ok(changeVM.reading.priorSession === "s1" && changeVM.reading.currentMedian === 30 && changeVM.reading.priorMedian === 25,
        "the Change reading carries the reducer's declared components (t-5 = s1, current 30, prior 25)");
      const breadthVM = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "breadth", model.lensRule("breadth"), ctx);
      ok(breadthVM.reading.value === 75 && breadthVM.reading.reason === null && breadthVM.reading.metricKey === "breadth_above20",
        "the Breadth lens renders the reducer's declared share (3 of 4 declared states -> 75, got " + JSON.stringify(breadthVM.reading.value) + ")");
      const partVM = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "participation", model.lensRule("participation"), ctx);
      ok(partVM.reading.value === 3 && partVM.reading.reason === null && /median relative volume/i.test(String(partVM.reading.label)),
        "the Participation lens renders the reducer's median activity ratio (1/2/3/4 -> 3, got " + JSON.stringify(partVM.reading.value) + ")");
      const tightVM = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "tightness", model.lensRule("tightness"), ctx);
      ok(tightVM.reading.value === 20 && tightVM.reading.quantiles && tightVM.reading.quantiles.min === 8 &&
        tightVM.reading.quantiles.max === 30 && tightVM.reading.metricKey === "rmv_distribution",
        "the Tightness lens renders the reducer's declared distribution (median 20 of 8/12/20/30, got " +
        JSON.stringify(tightVM.reading.value) + " " + JSON.stringify(tightVM.reading.quantiles) + ")");
      ok(/min 8/.test(String(tightVM.reading.summary)) && /max 30/.test(String(tightVM.reading.summary)) &&
        /4 declared names/.test(String(tightVM.reading.summary)),
        "the Tightness reading carries the whole declared distribution summary, never a single invented range (" +
        JSON.stringify(String(tightVM.reading.summary).slice(0, 120)) + ")");
      const strengthVM = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "strength", model.lensRule("strength"), ctx);
      ok(strengthVM.reading.value === 30 && strengthVM.reading.source === "the pack declares this group median for its covered groups",
        "the Strength lens keeps the PACK'S OWN declared group median (same semantics as before the reducers landed)");
      ok(strengthVM.reading.reconcile && strengthVM.reading.reconcile.declared === 30 && strengthVM.reading.reconcile.reduced === 30 &&
        strengthVM.reading.reconcile.agree === true && strengthVM.reading.reconcile.reason === null,
        "the Strength reading reconciles the pack's declared median with the reduced one (30 === 30)");
      const disagree = model.groupVM(fxSnapshot, payloadAdapter, null,
        Object.assign({}, fxGroup, { median_rs63_pp: 31 }), "industry", null, "strength", model.lensRule("strength"), ctx);
      ok(!!disagree.reading.reconcile && disagree.reading.value === 31 && disagree.reading.reconcile.agree === false &&
        /disagree/i.test(String(disagree.reading.reconcile.reason)),
        "a declared median that disagrees with the reduction is DISCLOSED - the desk keeps the pack's own number and never " +
        "silently substitutes the reduced one (" + JSON.stringify(String((disagree.reading.reconcile || {}).reason)).slice(0, 110) + ")");
      const catalystsVM = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "catalysts", model.lensRule("catalysts"), ctx);
      ok(catalystsVM.reading.value === null && catalystsVM.reading.reason === analytics.REASONS.EVENTS_ABSENT &&
        catalystsVM.coverage === null && /no per-name reading declared for this lens/.test(String(catalystsVM.coverageReason)),
        "Catalysts renders unavailable with the reducer's EXACT reason, never 0: " + JSON.stringify(catalystsVM.reading.reason));
      const unavailable = typeof model.unavailableReadings === "function" ? model.unavailableReadings(catalystsVM) : [];
      ok(unavailable.map((r) => r.key).sort().join(",") ===
        ["delta5_breadth", "event_count", "observed_value_concentration"].sort().join(",") &&
        unavailable.every((r) => typeof r.reason === "string" && r.reason.length > 0 && /never|no |not /i.test(r.reason)),
        "the group's declared metric set names every schema-blocked reading with the reducer's exact reason (" +
        unavailable.map((r) => r.key).join(", ") + ")");
      ok((unavailable.filter((r) => r.key === "delta5_breadth")[0] || {}).reason === analytics.REASONS.NO_MATCHED_MA_STATE &&
        (unavailable.filter((r) => r.key === "observed_value_concentration")[0] || {}).reason === analytics.REASONS.NO_OBSERVED_VALUE,
        "the blocked reasons are the reducers' own strings, byte-for-byte (no desk-authored substitute)");
      const noReducers = model.groupVM(fxSnapshot, payloadAdapter, null, fxGroup, "industry", null, "change", model.lensRule("change"), {});
      ok(noReducers.reading.value === null && noReducers.reading.reason === model.REDUCER_ABSENT_REASON &&
        noReducers.coverage === null,
        "with the reducers absent from the bundle the lens claims nothing and says exactly why (never a zero): " +
        JSON.stringify(noReducers.reading.reason));
      /* display precision: the artifact declares how many decimals a reducer reading prints (matched
         changes are exact store differences, so their raw doubles carry float noise) */
      const noisy = typeof model.displayValue === "function" ? model.displayValue(5.099999999999994, model.scaleFor(artifact, "delta5_median_rs63_pp")) : null;
      ok(noisy === 5.1 && model.displayValue(12.34, model.scaleFor(artifact, "rs63_pp")) === 12.34,
        "a declared display precision rounds only where the artifact declares one (5.099999999999994 -> " + noisy +
        "), and leaves every other reading verbatim");
      /* the detector display (display-only, PROPOSED / UNCALIBRATED, labels withheld) */
      const dd = typeof model.detectorDisplayFor === "function"
        ? model.detectorDisplayFor(fxSnapshot, payloadAdapter, fxGroup, ctx)
        : { available: false, reason: null, detectors: [], labelsWithheld: false };
      ok(dd.available === true && dd.detectors.length === 2 && dd.detectors.map((d) => d.detectorId).join("|") === "HOT-v0|EMERGING-v0",
        "the group detail carries BOTH proposed detectors in the declared order (HOT v0, EMERGING v0)");
      const hot = dd.detectors[0] || { components: [], nearMisses: [], heldCount: null, label: "x", labelsWithheld: false, status: null, state: null, labelReason: null };
      ok(hot.status === "PROPOSED_UNCALIBRATED" && hot.label === null && hot.labelsWithheld === true &&
        hot.state === "INSUFFICIENT_DATA" && /coverage floor/i.test(String(hot.labelReason)),
        "HOT v0 displays as PROPOSED / UNCALIBRATED with the categorical label WITHHELD while the coverage floor is absent (" +
        JSON.stringify(String(hot.labelReason).slice(0, 100)) + ")");
      ok(hot.components.length === 4 && hot.components.every((c) => typeof c.text === "string" && c.text.length > 0) &&
        hot.heldCount === 3 && hot.components.filter((c) => c.met === null).length === 1,
        "HOT v0 carries its four declared components with observed values and holds/fails/undecided (3 hold, 1 undecided)");
      const em = dd.detectors[1] || { components: [], nearMisses: [], failedCount: -1, label: "x", text: "" };
      ok(em.components.length === 4 && em.nearMisses.length === em.failedCount && em.nearMisses.length >= 1 &&
        /short by/.test(String((em.nearMisses[0] || {}).text)) && em.label === null,
        "EMERGING v0 lists its components and its near misses with how far each falls short (" +
        JSON.stringify(String((em.nearMisses[0] || {}).text).slice(0, 130)) + ")");
      const breadthComp = em.components.filter((c) => c.metricKey === "delta5_breadth")[0] || null;
      ok(!!breadthComp && breadthComp.value === null && breadthComp.met === null &&
        breadthComp.reason === analytics.REASONS.NO_MATCHED_MA_STATE &&
        /no declared reading/i.test(String(breadthComp.text)),
        "the blocked breadth-change component is undecided AND carries the reducer's exact reason - never a zero (" +
        JSON.stringify(String((breadthComp || {}).reason).slice(0, 110)) + ")");
      ok(dd.detectors.every((d) => d.label === null && d.labelsWithheld === true) && dd.labelsWithheld === true &&
        !/rank|top-?\d|best/i.test(dd.detectors.map((d) => d.stateText + " " + d.components.map((c) => c.text).join(" ")).join(" ")),
        "no detector emits a categorical label and nothing in the display ranks, filters, sizes or orders the groups");
      const ddNone = typeof model.detectorDisplayFor === "function"
        ? model.detectorDisplayFor(fxSnapshot, payloadAdapter, fxGroup, {})
        : { available: null, reason: null, detectors: [] };
      ok(ddNone.available === false && ddNone.reason === model.REDUCER_ABSENT_REASON && ddNone.detectors.length === 0,
        "with the reducers absent the detector display claims nothing (never an empty label): " + JSON.stringify(ddNone.reason));
    }
  }

  /* ---------------------------------------------------------------- 2. built bundle */
  section("2. BUILT BUNDLE CARRIES THE HEAT HERO, THE MODEL AND THE COLOUR-SCALE ARTIFACT");
  if (!fs.existsSync(BUNDLE)) {
    ok(fs.existsSync(BUILD_TOOL), "the v2 build tool exists");
    if (fs.existsSync(BUILD_TOOL)) {
      try {
        cp.execFileSync(process.execPath, [BUILD_TOOL], { cwd: SATMAPS, stdio: "pipe" });
        console.log("  [note] built design/desk_v2/desk_v2.html for this test run");
      } catch (e) {
        ok(false, "tools/build_desk_v2.cjs builds the bundle (" + (e.message || e) + ")");
      }
    }
  }
  const bundle = read(BUNDLE);
  ok(bundle !== null, "the built bundle design/desk_v2/desk_v2.html exists");
  if (bundle !== null) {
    ok(bundle.indexOf("dv2-heat") !== -1, "the bundle inlines the heat view and stylesheet (dv2-heat markers present)");
    ok(bundle.indexOf("DeskV2.HeatModel") !== -1, "the bundle inlines the display model");
    const marker = "window.DeskV2ColourScales = ";
    const occurrences = bundle.split(marker).length - 1;
    ok(occurrences === 1, "the colour-scale artifact is inlined EXACTLY once as data (" + occurrences + ")");
    const sheets = (bundle.match(/<style>/g) || []).length;
    ok(sheets === 1, "the bundle still carries exactly ONE stylesheet element: " + sheets);
  }

  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; } catch (e) { chromium = null; }
  ok(chromium !== null, "playwright is available for the heat hero checks");
  if (chromium === null || bundle === null) return finish();

  const artifact = JSON.parse(fs.readFileSync(SCALES_JSON, "utf8"));
  const url = "file:///" + BUNDLE.split(path.sep).join("/");
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto(url, { waitUntil: "load" });
  await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });

  /* ---------------------------------------------------------------- 2B. regenerated scales artifact */
  section("2B. THE COLOUR-SCALE ARTIFACT IS A REGENERATED, BYTE-IDENTICAL DATA ARTIFACT");
  const SCALES_BUILDER = path.join(SATMAPS, "tools", "build_desk_v2_scales.cjs");
  const scalesCheck1 = cp.spawnSync(process.execPath, [SCALES_BUILDER, "--check"], { encoding: "utf8", cwd: SATMAPS });
  const scalesCheck2 = cp.spawnSync(process.execPath, [SCALES_BUILDER, "--check"], { encoding: "utf8", cwd: SATMAPS });
  ok(scalesCheck1.status === 0 && /byte-identical/.test(String(scalesCheck1.stdout)),
    "the colour-scale artifact rebuilds byte-identically from the frozen stores (builder --check exits " +
    scalesCheck1.status + ")");
  ok(scalesCheck2.status === 0 && scalesCheck2.stdout === scalesCheck1.stdout,
    "a second rebuild prints identical output (no wall-clock, no drift in the regenerated domains)");
  if (scalesCheck1.status !== 0) console.error("    builder output: " + String(scalesCheck1.stdout + scalesCheck1.stderr).trim().slice(0, 300));

  /* ---------------------------------------------------------------- 3. flat hero structure */
  section("3. FLAT HERO: industry -> sub-industry tiles, seven lenses, declared scale legend");
  const hero = await page.evaluate(() => {
    const root = document.querySelector("#dv2-heat");
    const mount = document.querySelector("#dv2-hero");
    const panel = document.querySelector("#dv2-panel-desk");
    const lenses = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-lens]"));
    const scale = document.querySelector("#dv2-heat-scale");
    const ramp = Array.from(document.querySelectorAll("#dv2-heat-ramp [data-dv2-stop]"));
    return {
      exists: !!root, inHero: !!(root && mount && mount.contains(root)),
      mountInPanel: !!(mount && panel && panel.contains(mount)),
      heroTabIndex: mount ? mount.getAttribute("tabindex") : null,
      titleText: (document.querySelector("#dv2-heat-title") || {}).textContent || "",
      titleCls: (document.querySelector("#dv2-heat-title") || {}).className || "",
      level: root ? root.getAttribute("data-dv2-heat-level") : null,
      lensIds: lenses.map((b) => b.getAttribute("data-dv2-lens")),
      lensLabels: lenses.map((b) => b.textContent.trim()),
      lensTag: lenses.length ? lenses[0].tagName : null,
      pressed: lenses.filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.getAttribute("data-dv2-lens")),
      lensBox: lenses.length ? (() => { const b = lenses[0].getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })() : null,
      coverageNote: (document.querySelector("#dv2-heat-coverage") || {}).textContent || "",
      displayNote: (document.querySelector("#dv2-heat-display") || {}).textContent || "",
      scale: scale ? {
        metric: scale.getAttribute("data-dv2-scale-metric"), version: scale.getAttribute("data-dv2-scale-version"),
        domain: scale.getAttribute("data-dv2-scale-domain"), transform: scale.getAttribute("data-dv2-scale-transform"),
        palette: scale.getAttribute("data-dv2-scale-palette"), cohort: scale.getAttribute("data-dv2-scale-cohort"),
        from: scale.getAttribute("data-dv2-scale-from"), to: scale.getAttribute("data-dv2-scale-to"),
        availability: scale.getAttribute("data-dv2-scale-availability"),
        note: (document.querySelector("#dv2-heat-scale-note") || {}).textContent || "",
        key: (document.querySelector("#dv2-heat-scale-key") || {}).textContent || ""
      } : null,
      rampStops: ramp.map((n) => n.getAttribute("data-dv2-stop")),
      rampFills: ramp.map((n) => n.getAttribute("data-dv2-fill")),
      titlePx: (() => { const t = document.querySelector("#dv2-heat-title"); return t ? parseFloat(getComputedStyle(t).fontSize) : null; })()
    };
  });
  ok(hero.exists && hero.inHero && hero.mountInPanel,
    "the heat hero mounts inside the shell's hero mount point (#dv2-heat inside #dv2-hero inside the desk panel)");
  if (!hero.exists) {
    ok(false, "the heat hero is not mounted, so the tile/lens/interaction sections cannot run (see sections 0-2)");
    await ctx.close();
    await browser.close();
    return finish();
  }
  ok(hero.heroTabIndex === "-1", "the hero mount keeps programmatic-only focus (tabindex=-1)");
  ok(/industry/i.test(hero.titleText) && /dv2-panel-title/.test(hero.titleCls) && hero.titlePx >= 28,
    "the hero carries the desk panel title (the workspace focal point): " + JSON.stringify(hero.titleText) + " " + hero.titlePx + "px");
  ok(hero.level === "all", "the flat hero is the DEFAULT level: all industries at once (" + hero.level + ")");
  ok(hero.lensIds.join("|") === LENS_IDS.join("|") && hero.lensTag === "BUTTON",
    "the seven declared lenses render as one control row (" + hero.lensIds.join("/") + ")");
  ok(hero.lensLabels.join("|") === LENS_LABELS.join("|"),
    "the lens labels are the SPEC's words, in order (" + hero.lensLabels.join("/") + ")");
  ok(hero.pressed.join("|") === "strength",
    "exactly ONE lens is pressed at rest - the one metric that drives colour (" + hero.pressed.join("/") + ")");
  ok(hero.lensBox && hero.lensBox.w >= 44 && hero.lensBox.h >= 44,
    "every lens control is a >=44px target (" + JSON.stringify(hero.lensBox) + ")");
  ok(/32/.test(hero.coverageNote) && /3,?045/.test(hero.coverageNote) && /324/.test(hero.coverageNote) && /8/.test(hero.coverageNote),
    "the hero states the declared cohort coverage counts (32 names / 8 industries / 3,045 and 324 excluded): " +
    JSON.stringify(String(hero.coverageNote).slice(0, 150)));
  ok(hero.scale !== null && hero.scale.metric === "rs63_pp" && hero.scale.version === String(artifact.metrics.rs63_pp.version) &&
    hero.scale.domain === artifact.metrics.rs63_pp.domain.join("..") &&
    hero.scale.transform === "linear" && hero.scale.palette === artifact.paletteVersion &&
    hero.scale.from === artifact.asOf && hero.scale.to === "" && hero.scale.availability === "available",
    "the scale legend renders all eight declared colourScale fields for the selected metric (" +
    JSON.stringify(hero.scale && { m: hero.scale.metric, v: hero.scale.version, d: hero.scale.domain, t: hero.scale.to }) + ")");
  ok(hero.rampStops.join(",") === "0,1,2,3,4,5" && hero.rampFills.join("|") === artifact.palette.stops.join("|"),
    "the legend's ramp shows the artifact's own palette, stop for stop (" + hero.rampFills.join(" ") + ")");
  ok(hero.scale !== null && /darker|band/i.test(hero.scale.key),
    "the legend states how the colour reads and that the band + value are printed on every tile: " +
    JSON.stringify(String(hero.scale ? hero.scale.key : "").slice(0, 110)));

  /* ---------------------------------------------------------------- 3B. F15 composition */
  section("3B. COMPOSITION: THE FIRST TILE ROW LANDS INSIDE THE FIRST VIEWPORT AT 1440x900");
  /* The design-review MAJOR: at a 1440x900 laptop viewport the first tile row sat 937px below
     #dv2-hero top, so ZERO tiles were in the first screenful even after the "Explore industries"
     prompt handed focus to the hero. The measurement here IS the acceptance evidence: scroll
     #dv2-hero to the top of the viewport, then read the first tile row's own offset from it. */
  const compose = await page.evaluate(() => {
    const mount = document.querySelector("#dv2-hero");
    mount.scrollIntoView({ block: "start" });
    const heroTop = mount.getBoundingClientRect().top;
    const mains = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile-select]"));
    const rects = mains.map((n) => n.getBoundingClientRect());
    const firstTop = Math.min.apply(null, rects.map((r) => r.top));
    const firstRow = rects.filter((r) => Math.abs(r.top - firstTop) < 2);
    return {
      heroTop: Math.round(heroTop), firstRowTop: Math.round(firstTop),
      delta: Math.round(firstTop - heroTop),
      rowHeight: Math.round(Math.max.apply(null, firstRow.map((r) => r.bottom)) - firstTop),
      rowTiles: firstRow.length,
      visibleTiles: rects.filter((r) => r.top < window.innerHeight).map((r) => true).length,
      width: window.innerWidth, height: window.innerHeight
    };
  });
  ok(compose.delta <= 600,
    "F15 at " + compose.width + "x" + compose.height + " the FIRST TILE ROW sits within 600px of #dv2-hero top " +
    "(measured " + compose.delta + "px: hero top " + compose.heroTop + " -> first tile row top " + compose.firstRowTop + ")");
  ok(compose.rowHeight >= 200 && compose.rowTiles >= 1 && compose.visibleTiles >= 1,
    "F15 the first tile row is inside the first viewport and reads as a row of tiles (" + compose.rowTiles +
    " tiles, " + compose.rowHeight + "px tall, " + compose.visibleTiles + " tiles started above the fold)");
  /* the reviewer's own scenario: the prompt's CTA hands focus to #dv2-hero, the browser brings the hero
     top to the top of the viewport, and the tile surface must already be there (not 937px below it) */
  const cta = await page.evaluate(() => new Promise((resolve) => {
    const prompt = document.querySelector("[data-dv2-primary]");
    if (prompt) prompt.click();
    window.setTimeout(() => {
      const mount = document.querySelector("#dv2-hero");
      const rects = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile-select]")).map((n) => n.getBoundingClientRect());
      const firstTop = Math.min.apply(null, rects.map((r) => r.top));
      const row = rects.filter((r) => Math.abs(r.top - firstTop) < 2);
      resolve({
        heroTop: Math.round(mount.getBoundingClientRect().top),
        firstRowTop: Math.round(firstTop), firstRowBottom: Math.round(Math.max.apply(null, row.map((r) => r.bottom))),
        viewportH: window.innerHeight
      });
    }, 300);
  }));
  ok(Math.abs(cta.heroTop) <= 2 && cta.firstRowTop >= 0 && cta.firstRowBottom <= cta.viewportH,
    "F15 after the 'Explore industries' prompt lands on the hero the first tile row is FULLY inside the " +
    cta.viewportH + "px viewport (hero top " + cta.heroTop + ", row " + cta.firstRowTop + ".." + cta.firstRowBottom + ")");

  /* ---------------------------------------------------------------- 4. tiles + traceability */
  section("4. TILES: alphabetical/stable, every value traceable to the payload through the adapters");
  const tiles = await page.evaluate(() => {
    const groups = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-industry]"));
    const list = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]"));
    return {
      groups: groups.map((g) => ({
        id: g.getAttribute("data-dv2-industry"),
        name: (g.querySelector(".dv2-heat-group-name") || {}).textContent || "",
        hasOpen: !!g.querySelector("[data-dv2-industry-open]")
      })),
      tiles: list.map((t) => {
        const main = t.querySelector("[data-dv2-tile-select]");
        const inspect = t.querySelector("[data-dv2-inspect]");
        const detail = t.querySelector(".dv2-heat-tile-detail");
        const box = main ? main.getBoundingClientRect() : null;
        const insBox = inspect ? inspect.getBoundingClientRect() : null;
        return {
          id: t.getAttribute("data-dv2-tile"),
          kind: t.getAttribute("data-dv2-kind"),
          parent: main ? main.getAttribute("data-dv2-parent") : null,
          metric: main ? main.getAttribute("data-dv2-metric") : null,
          value: main ? main.getAttribute("data-dv2-value") : null,
          fillIndex: main ? main.getAttribute("data-dv2-fill-index") : null,
          neutral: t.getAttribute("data-dv2-neutral"),
          selected: main ? main.getAttribute("aria-selected") : null,
          role: main ? main.getAttribute("role") : null,
          tabindex: main ? main.getAttribute("tabindex") : null,
          text: main ? main.innerText : "",
          hasInspect: !!inspect && !inspect.hidden,
          inspectExpanded: inspect ? inspect.getAttribute("aria-expanded") : null,
          hasDetail: !!detail,
          valueBox: box ? { w: Math.round(box.width), h: Math.round(box.height) } : null,
          inspectBox: insBox ? { w: Math.round(insBox.width), h: Math.round(insBox.height) } : null
        };
      }),
      payloadIds: Object.keys((window.DeskV2.app.payload.stores || {})).length,
      store: window.DeskV2.app.store.getState().presentation
    };
  });
  const nameOf = (id) => tiles.groups.filter((g) => g.id === id)[0];
  ok(tiles.groups.length === 8, "the flat hero renders all eight declared industries (" + tiles.groups.length + ")");
  const groupNames = tiles.groups.map((g) => g.name.toLowerCase());
  const sortedNames = groupNames.slice().sort();
  ok(groupNames.join("|") === sortedNames.join("|"),
    "the industry groups are in a stable alphabetical order (" + tiles.groups.map((g) => g.name).join(" / ").slice(0, 90) + ")");
  const declaredSubCount = await page.evaluate(() => (window.RTS.territories || [])
    .reduce((n, t) => n + (Array.isArray(t.sub_territories) ? t.sub_territories.length : 0), 0));
  ok(tiles.tiles.length === declaredSubCount,
    "one tile per declared sub-industry (" + tiles.tiles.length + " of " + declaredSubCount + " declared)");
  ok(tiles.tiles.length >= 8 && tiles.tiles.every((t) => t.kind === "sub-industry" && t.role === "option" && t.metric === "rs63_pp"),
    "every tile declares its kind, its option role and the ONE metric the colour reads");
  ok(tiles.tiles.filter((t) => t.selected === "true").length === 0 && tiles.tiles.filter((t) => t.tabindex === "0").length === 1,
    "at rest nothing is selected and exactly one tile is in the tab order (roving focus)");
  ok(tiles.tiles.every((t) => t.hasInspect && t.inspectExpanded === "false" && t.hasDetail),
    "every tile carries an always-visible Inspect affordance wired to its own detail region");
  ok(tiles.tiles.every((t) => t.valueBox && t.valueBox.w >= 44 && t.valueBox.h >= 44 &&
    t.inspectBox && t.inspectBox.w >= 44 && t.inspectBox.h >= 44),
    "the tile body and its Inspect control are >=44px targets on every tile");
  const traceBad = await page.evaluate(() => {
    const bad = [];
    const territories = {};
    (window.RTS.territories || []).forEach((t) => {
      territories[t.id] = t;
      (t.sub_territories || []).forEach((s) => { territories[s.id] = s; });
    });
    Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).forEach((node) => {
      const id = node.getAttribute("data-dv2-tile");
      const main = node.querySelector("[data-dv2-tile-select]");
      const group = territories[id];
      if (!group) { bad.push(id + ": no declared sub-industry in the payload"); return; }
      const declared = group.median_rs63_pp === undefined ? null : String(group.median_rs63_pp);
      if (main.getAttribute("data-dv2-value") !== (declared === null ? "" : declared)) {
        bad.push(id + ": value " + main.getAttribute("data-dv2-value") + " vs payload " + declared);
      }
      const text = main.innerText;
      if (declared !== null && text.indexOf(declared) === -1) bad.push(id + ": declared value not rendered in the tile text");
      const members = Array.isArray(group.members) ? group.members : [];
      const eligible = members.filter((sym) => {
        const u = (window.RTS.units || []).filter((x) => x.symbol === sym)[0];
        return !!u && u.rs63_pp !== null && u.rs63_pp !== undefined;
      }).length;
      if (text.indexOf(String(eligible) + " of " + String(group.member_count)) === -1) {
        bad.push(id + ": eligible/total not rendered (" + eligible + " of " + group.member_count + ")");
      }
      if (text.indexOf("100%") === -1 && eligible === group.member_count) bad.push(id + ": coverage percentage missing");
      if (!/detector evidence/i.test(text)) bad.push(id + ": no detector evidence line");
      if (!/declared|source/i.test(text)) bad.push(id + ": no availability/source line");
      const inspect = node.querySelector("[data-dv2-inspect]");
      const detail = inspect ? document.getElementById(inspect.getAttribute("aria-controls")) : null;
      if (!detail) { bad.push(id + ": Inspect does not control a detail region"); return; }
      const raw = detail.querySelector("details code");
      if (!raw || !String(raw.textContent).length) bad.push(id + ": no raw drill in the detail region");
    });
    return bad;
  });
  ok(traceBad.length === 0, "every tile value, count and coverage is the payload's own declared number, read through the adapters (" +
    (traceBad.slice(0, 3).join(" | ") || tiles.tiles.length + " tiles verified against rts_data") + ")");

  /* ---------------------------------------------------------------- 5. colour semantics */
  section("5. ONE COLOUR = ONE METRIC: the tile fill recomputed from the artifact, fixed across drill and lens");
  const fills = await page.evaluate(() => Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => {
    const main = t.querySelector("[data-dv2-tile-select]");
    const cs = main ? getComputedStyle(main) : null;
    return {
      id: t.getAttribute("data-dv2-tile"),
      value: main ? main.getAttribute("data-dv2-value") : null,
      index: main ? main.getAttribute("data-dv2-fill-index") : null,
      fill: main ? (main.style.getPropertyValue("--dv2-heat-fill") || "").trim() : "",
      ink: main ? (main.style.getPropertyValue("--dv2-heat-fill-ink") || "").trim() : "",
      bg: cs ? cs.backgroundColor : "",
      text: main ? main.innerText : ""
    };
  }));
  const scale = artifact.metrics.rs63_pp,
    stops = artifact.palette.stops,
    dir = scale.direction;
  const expectIndex = (value) => {
    const t = (value - scale.domain[0]) / (scale.domain[1] - scale.domain[0]);
    const pos = dir === "lower-darker" ? 1 - t : t;
    const clamped = pos < 0 ? 0 : (pos > 1 ? 1 : pos);
    return Math.round(clamped * (stops.length - 1));
  };
  const fillBad = fills.filter((f) => {
    const v = parseFloat(f.value);
    if (!isFinite(v)) return true;
    const i = expectIndex(v);
    return String(i) !== f.index || f.fill !== stops[i];
  });
  ok(fills.length > 0 && fillBad.length === 0,
    "every tile colour is the declared palette stop for its own value in the metric's FIXED domain (" +
    fills.length + " tiles; e.g. " + (fills[0] ? fills[0].id + " value " + fills[0].value + " -> stop " + fills[0].index +
    " " + fills[0].fill : "n/a") + ")");
  const rampPx = await page.evaluate((sel) => {
    const n = document.querySelector(sel);
    return n ? n.getBoundingClientRect().height : 0;
  }, "#dv2-heat-ramp");
  ok(rampPx > 0, "the ramp is laid out (the legend is not a hidden explanation): " + Math.round(rampPx) + "px tall");
  const bandCarrier = fills.filter((f) => !/band \d+ of \d+/i.test(f.text) || !new RegExp(String(parseFloat(f.value))).test(f.text));
  ok(bandCarrier.length === 0,
    "colour is never the only carrier: every coloured tile prints its value AND its palette band (" +
    (bandCarrier.slice(0, 2).map((f) => f.id).join(", ") || fills.length + " tiles") + ")");
  const inkBad = fills.filter((f) => {
    const v = parseFloat(f.value);
    const i = expectIndex(v);
    const want = model ? model.inkKindFor(stops[i]) : null;
    return f.ink.length === 0 || (want !== null && f.ink.indexOf(want === "light" ? "on-accent" : "ink") === -1);
  });
  ok(inkBad.length === 0,
    "the tile's ink follows the palette stop's luminance, so the reading stays legible on every band (" +
    (inkBad.slice(0, 2).map((f) => f.id).join(", ") || fills.length + " tiles") + ")");

  const scaleSnapshot = () => page.evaluate(() => {
    const s = document.querySelector("#dv2-heat-scale");
    if (!s) return "no-scale-element";
    return ["metric", "version", "domain", "transform", "palette", "cohort", "from", "to", "availability"]
      .map((k) => s.getAttribute("data-dv2-scale-" + k)).join("|") + "||" + (document.querySelector("#dv2-heat-scale-note") || {}).textContent;
  });
  const scaleBefore = await scaleSnapshot();
  /* drill into the first industry, then back: the scale metadata must not move */
  await page.evaluate(() => {
    const open = document.querySelector("#dv2-heat [data-dv2-industry-open]");
    if (open) open.click();
  });
  const drilled = await page.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    focus: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-focus"),
    crumbIds: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-crumb]")).map((b) => b.getAttribute("data-dv2-crumb")),
    groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length,
    tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length,
    backVisible: !!document.querySelector("#dv2-heat [data-dv2-back]"),
    storeTheme: window.DeskV2.app.store.getState().presentation.selectedThemeId
  }));
  ok(drilled.level === "industry" && drilled.groups === 1 && drilled.tiles >= 1,
    "Enter/drill opens ONE industry at its own level (" + drilled.level + ", " + drilled.groups + " group, " + drilled.tiles + " tiles)");
  ok(drilled.crumbIds.length >= 2 && drilled.crumbIds[0] === "all" && drilled.crumbIds[1] === drilled.focus &&
    drilled.backVisible && drilled.storeTheme === drilled.focus,
    "the drill renders a breadcrumb (all -> industry) with a Back control and the store follows (theme " + drilled.storeTheme + ")");
  const scaleAfterDrill = await scaleSnapshot();
  ok(scaleAfterDrill === scaleBefore, "the colourScale metadata is byte-identical after the drill (fixed across drill)");
  await page.evaluate(() => { const b = document.querySelector("#dv2-heat [data-dv2-back]"); if (b) b.click(); });
  const restored = await page.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length,
    tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length
  }));
  ok(restored.level === "all" && restored.groups === 8 && restored.tiles === tiles.tiles.length,
    "Back restores the stable parent level exactly (all / 8 groups / " + restored.tiles + " tiles)");

  /* ---------------------------------------------------------------- 6. lens switching + honesty */
  section("6. LENS HONESTY AND THE LIVE REDUCERS: reducer values, one metric per colour, neutral rules unchanged");
  const lensProbe = async (lens) => page.evaluate((l) => {
    const btn = document.querySelector('#dv2-heat [data-dv2-lens="' + l + '"]');
    if (btn) btn.click();
    const scale = document.querySelector("#dv2-heat-scale");
    const tiles = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]"));
    return {
      pressed: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-lens]"))
        .filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.getAttribute("data-dv2-lens")),
      metricAttr: tiles.length ? tiles[0].querySelector("[data-dv2-tile-select]").getAttribute("data-dv2-metric") : null,
      storeMetric: window.DeskV2.app.store.getState().presentation.metric,
      scaleMetric: scale.getAttribute("data-dv2-scale-metric"),
      availability: scale.getAttribute("data-dv2-scale-availability"),
      live: scale.getAttribute("data-dv2-scale-live"),
      domain: scale.getAttribute("data-dv2-scale-domain"),
      note: (document.querySelector("#dv2-heat-scale-note") || {}).textContent || "",
      fills: tiles.map((t) => {
        const m = t.querySelector("[data-dv2-tile-select]");
        return { id: t.getAttribute("data-dv2-tile"), index: m.getAttribute("data-dv2-fill-index"),
          fill: (m.style.getPropertyValue("--dv2-heat-fill") || "").trim(), value: m.getAttribute("data-dv2-value"),
          valueRaw: m.getAttribute("data-dv2-value-raw"), reading: m.getAttribute("data-dv2-reading"),
          summary: m.getAttribute("data-dv2-summary") || "",
          cover: String((t.querySelector(".dv2-heat-tile-cover") || {}).textContent || ""),
          neutral: t.getAttribute("data-dv2-neutral"), text: m.innerText };
      }),
      readingsNote: Array.from(document.querySelectorAll("#dv2-heat .dv2-heat-tile-reason")).map((n) => n.textContent)[0] || ""
    };
  }, lens);

  /* the test's OWN reduction over the frozen pack (no call into the desk, the model or the reducers):
     per declared group, the matched five-session change of the group median, the breadth share, the
     median activity ratio and the raw-RMV distribution - each with this test's own sort/median. */
  const recomputed = await page.evaluate(() => {
    const R = window.RTS, H = window.RTS_HISTORIES;
    const asOf = R.session;
    const prior = R.sessions[R.sessions.length - 6];
    const med = (vs) => { const s = vs.slice().sort((a, b) => a - b); return s.length ? s[Math.floor(0.5 * s.length)] : null; };
    const round2 = (v) => (v === null ? null : Math.round(v * 100) / 100);
    const groups = {};
    const all = R.territories.concat(R.territories.map((t) => t.sub_territories || []).reduce((a, b) => a.concat(b), []));
    all.forEach((g) => {
      const units = (g.members || []).map((sym) => (R.units || []).filter((u) => u.symbol === sym)[0]).filter(Boolean);
      const deltas = units.map((u) => {
        const row = (u.replay || []).filter((r) => r.session === prior)[0];
        return row && typeof row.rs63_pp === "number" && typeof u.rs63_pp === "number" ? u.rs63_pp - row.rs63_pp : null;
      }).filter((v) => v !== null);
      const states = units.map((u) => u.above20).filter((v) => typeof v === "boolean");
      const rvols = units.map((u) => u.rvol20).filter((v) => typeof v === "number");
      const idx = H.dates.indexOf(H.asof);
      const rmvs = units.map((u) => {
        const row = H.symbols[u.symbol];
        const v = row && Array.isArray(row.rmv) ? row.rmv[idx] : null;
        return typeof v === "number" ? v : null;
      }).filter((v) => v !== null).sort((a, b) => a - b);
      groups[g.id] = {
        members: (g.members || []).length,
        matched: deltas.length,
        deltaMedian: round2(med(deltas)),
        deltaRaw: med(deltas),
        breadth: states.length ? Math.round((states.filter((v) => v === true).length / states.length) * 100) : null,
        rvolMedian: med(rvols),
        rmvMedian: rmvs.length ? rmvs[Math.floor(0.5 * rmvs.length)] : null,
        rmvCount: rmvs.length,
        rmvSorted: rmvs
      };
    });
    return { asOf: asOf, prior: prior, groups: groups };
  });

  /* ---- Change: the reducer is LIVE, the artifact declares its range, the colour is the artifact's -- */
  const changeDomain = artifact.metrics.delta5_median_rs63_pp.domain;
  const changeLens = await lensProbe("change");
  ok(changeLens.pressed.join("|") === "change" && changeLens.metricAttr === "delta5_median_rs63_pp" &&
    changeLens.scaleMetric === "delta5_median_rs63_pp",
    "switching to Change re-points the ONE colour metric to the lens's declared key (" + changeLens.metricAttr + ")");
  ok(changeLens.availability === "available" && changeLens.live === "true" &&
    changeLens.domain === changeDomain.join("..") &&
    changeLens.note.indexOf(String(changeDomain[0])) !== -1 && changeLens.note.indexOf(String(changeDomain[1])) !== -1 &&
    /darker = higher value/.test(changeLens.note),
    "the Change legend renders the REGENERATED artifact range, not the old null-domain placeholder (" +
    JSON.stringify(String(changeLens.note).slice(0, 150)) + ")");
  const changeBad = changeLens.fills.filter((f) => {
    const want = recomputed.groups[f.id] ? recomputed.groups[f.id].deltaMedian : null;
    return want === null || parseFloat(f.value) !== want;
  });
  ok(changeLens.fills.length > 0 && changeBad.length === 0,
    "every Change tile shows the reducer's matched five-session group median, independently recomputed here (" +
    changeLens.fills.length + " tiles; e.g. " + changeLens.fills[0].id + " value " + changeLens.fills[0].value +
    " vs recompute " + (recomputed.groups[changeLens.fills[0].id] || {}).deltaMedian + ")");
  const changeRawBad = changeLens.fills.filter((f) => {
    const raw = recomputed.groups[f.id] ? recomputed.groups[f.id].deltaRaw : null;
    return String(f.valueRaw) !== String(raw);
  });
  ok(changeRawBad.length === 0,
    "the raw reduced value is printed alongside (data attribute), so the artifact's declared precision is auditable (" +
    String(changeLens.fills[0].valueRaw) + " -> " + changeLens.fills[0].value + ")");
  const changeFillBad = changeLens.fills.filter((f) => {
    const v = parseFloat(f.value);
    if (!isFinite(v)) return true;
    const t = (v - changeDomain[0]) / (changeDomain[1] - changeDomain[0]);
    const clamped = t < 0 ? 0 : (t > 1 ? 1 : t);
    const want = Math.round(clamped * (stops.length - 1));
    return String(want) !== f.index || f.fill !== stops[want];
  });
  ok(changeFillBad.length === 0,
    "every Change tile colour is the declared palette stop for its own value in the artifact's FIXED new domain " +
    "(no rescale: " + changeLens.fills.length + " tiles, e.g. " + changeLens.fills[0].value + " -> stop " + changeLens.fills[0].index + ")");
  ok(changeLens.fills.every((f) => f.reading === "delta5_median_rs63_pp" && /band \d+ of \d+/.test(f.text)),
    "every Change tile declares the reducer metric it read and still prints its value AND its palette band");
  ok(changeLens.fills.every((f) => !/\d\.\d{6,}/.test(f.text)),
    "no binary-arithmetic tail reaches reading copy: every Change tile prints its value at the artifact's declared precision");

  /* ---- Breadth: the reducer is LIVE, the artifact declares no scale for it (honest neutral) -------- */
  const breadthLens = await lensProbe("breadth");
  ok(breadthLens.pressed.join("|") === "breadth" && breadthLens.metricAttr === "breadth_above20" &&
    breadthLens.scaleMetric === "breadth_above20",
    "switching to Breadth re-points the ONE colour metric to the lens's declared key (" + breadthLens.metricAttr + ")");
  const breadthBad = breadthLens.fills.filter((f) => {
    const want = recomputed.groups[f.id] ? recomputed.groups[f.id].breadth : null;
    return want === null || parseFloat(f.value) !== want;
  });
  ok(breadthLens.fills.length > 0 && breadthBad.length === 0,
    "the Breadth tiles show the reducer's declared share of names above their 20-session average (" +
    breadthLens.fills.length + " tiles, e.g. " + breadthLens.fills[0].id + " " + breadthLens.fills[0].value + "% vs recompute " +
    (recomputed.groups[breadthLens.fills[0].id] || {}).breadth + "%)");
  ok(breadthLens.fills.every((f) => f.index === "" && f.fill === "" && f.neutral === "scale-missing"),
    "the artifact still declares no scale for this metric, so Breadth renders NEUTRAL tiles flagged scale-missing (" +
    breadthLens.fills.length + " tiles) - live reading, no colour, never a silent rescale");
  ok(String(breadthLens.note).indexOf(SCALE_MISSING) !== -1 && breadthLens.live === "false",
    "the legend states the exact missing-metadata string: " + JSON.stringify(String(breadthLens.note).slice(0, 140)));
  ok(breadthLens.fills.every((f) => f.value !== "" && f.text.indexOf(String(f.value)) !== -1 &&
    /no declared scale/i.test(f.text)),
    "no reading is invented and none is hidden: each neutral Breadth tile prints its reducer value and says why it has no colour");

  /* ---- Participation: the reducer's median activity ratio, coloured in the declared rvol20 domain ---- */
  const partDomain = artifact.metrics.rvol20.domain;
  const participationLens = await lensProbe("participation");
  const partBad = participationLens.fills.filter((f) => {
    const want = recomputed.groups[f.id] ? recomputed.groups[f.id].rvolMedian : null;
    return want === null || parseFloat(f.value) !== want || f.reading !== "median_rvol20";
  });
  ok(participationLens.fills.length > 0 && partBad.length === 0 && participationLens.live === "true" &&
    participationLens.domain === partDomain.join(".."),
    "the Participation tiles show the reducer's median activity ratio in the artifact's declared rvol20 domain (" +
    participationLens.fills.length + " tiles, e.g. " + participationLens.fills[0].id + " " + participationLens.fills[0].value +
    " vs recompute " + ((recomputed.groups[participationLens.fills[0].id] || {}).rvolMedian) + ")");

  /* ---- Tightness: the reducer's declared distribution, summarised and coloured -------------------- */
  const tightLens = await lensProbe("tightness");
  const tightBad = tightLens.fills.filter((f) => {
    const want = recomputed.groups[f.id] ? recomputed.groups[f.id].rmvMedian : null;
    return want === null || parseFloat(f.value) !== want || f.reading !== "rmv_distribution";
  });
  ok(tightLens.fills.length > 0 && tightBad.length === 0,
    "the Tightness tiles show the reducer's distribution median, independently recomputed (" + tightLens.fills.length +
    " tiles, e.g. " + tightLens.fills[0].id + " " + tightLens.fills[0].value + " vs recompute " +
    ((recomputed.groups[tightLens.fills[0].id] || {}).rmvMedian) + ")");
  ok(tightLens.fills.every((f) => /min /.test(f.summary) && /max /.test(f.summary) && /declared names/.test(f.summary)),
    "every Tightness tile carries the whole declared distribution summary (min/p25/median/p75/max over the counted names): " +
    JSON.stringify(String(tightLens.fills[0].summary).slice(0, 130)));
  const tightFillBad = tightLens.fills.filter((f) => {
    const v = parseFloat(f.value);
    const d = artifact.metrics.rmv.domain;
    const t = 1 - (v - d[0]) / (d[1] - d[0]);
    const clamped = t < 0 ? 0 : (t > 1 ? 1 : t);
    return String(Math.round(clamped * (stops.length - 1))) !== f.index;
  });
  ok(tightFillBad.length === 0,
    "the Tightness colour uses the artifact's declared lower-darker rmv domain (the tightest reading is the darkest)");

  /* ---- Catalysts: SCHEMA-BLOCKED - unavailable with the reducer's exact reason, never 0 ------------ */
  const catalystsLens = await lensProbe("catalysts");
  const catalystReason = analyticsLib ? analyticsLib.REASONS.EVENTS_ABSENT : null;
  ok(catalystsLens.fills.every((f) => f.index === "" && f.neutral === "scale-null-domain"),
    "Catalysts renders neutral too (its declared scale carries a null domain) with the artifact's reason");
  ok(catalystReason !== null && catalystsLens.fills.every((f) => f.value === "" && f.text.indexOf(catalystReason) !== -1),
    "every Catalysts tile states the reducer's EXACT blocked reason and carries no value (" +
    JSON.stringify(String(catalystReason).slice(0, 120)) + ")");
  ok(catalystsLens.fills.every((f) => !/coverage\s*0\s*%/i.test(f.text) && !/\b0\b/.test(f.text.replace(/of \d+/g, ""))),
    "no blocked metric is ever rendered as a zero (no 0 value, no 0% coverage)");
  ok(catalystsLens.note.indexOf(artifact.metrics.event_count.reason) !== -1 && /schema-blocked/.test(catalystsLens.note),
    "the legend keeps the artifact's own schema-blocked reason for this metric: " +
    JSON.stringify(String(catalystsLens.note).slice(0, 150)));

  /* ---- Coverage: unchanged (the same declared per-name reading, counted on the desk) --------------- */
  const coverageLens = await lensProbe("coverage");
  ok(coverageLens.fills.every((f) => f.neutral === null || f.neutral === "") && coverageLens.fills.some((f) => f.index !== ""),
    "the Coverage lens is live: tiles carry a declared percentage and a colour band");
  const coveragePctOk = coverageLens.fills.every((f) => {
    if (f.neutral) return true;
    const v = parseFloat(f.value);
    return isFinite(v) && v >= 0 && v <= 100 && f.text.indexOf(String(f.value) + "%") !== -1;
  });
  ok(coveragePctOk, "every coverage reading is a percentage printed verbatim on the tile (" +
    coverageLens.fills.slice(0, 3).map((f) => f.value).join("/") + ")");
  const coverageStops = coverageLens.fills.filter((f) => !f.neutral).map((f) => {
    const t = parseFloat(f.value) / 100;
    return { v: f.value, i: String(Math.round((t < 0 ? 0 : (t > 1 ? 1 : t)) * (stops.length - 1))), got: f.index };
  });
  ok(coverageStops.every((s) => s.i === s.got),
    "the coverage colour uses the artifact's fixed [0,100] domain, not a re-normalised range (" +
    coverageStops.slice(0, 3).map((s) => s.v + "->" + s.got).join(", ") + ")");
  const nullCoverage = await page.evaluate(() => {
    const out = [];
    Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).forEach((t) => {
      const text = t.querySelector("[data-dv2-tile-select]").innerText;
      out.push({ id: t.getAttribute("data-dv2-tile"), text: text });
    });
    return out;
  });
  ok(nullCoverage.every((t) => tc(t.text)), "where the denominator is unknown the coverage reads — with its reason, never 0% (" +
    nullCoverage.filter((t) => !tc(t.text)).length + " offenders)");
  function tc(text) { return !/coverage\s*0\s*%/i.test(text) && !/\b0 of 0\b/i.test(text); }

  /* The declared deviation, asserted: switching lenses must never push an internal id into the
     shell's own chrome (the Change lens's declared key is withheld from the store for exactly this
     reason - the shell prints a raw key when the payload has no label for it). */
  const chromeWalk = await page.evaluate((lenses) => {
    return lenses.map((l) => {
      const b = document.querySelector('#dv2-heat [data-dv2-lens="' + l + '"]');
      if (b) b.click();
      const shell = document.querySelector("#dv2-shell");
      return { lens: l, metric: window.DeskV2.app.store.getState().presentation.metric,
        text: shell ? shell.innerText : "" };
    });
  }, LENS_IDS);
  const chromeHits = [];
  chromeWalk.forEach((row) => {
    JARGON.forEach((t) => {
      if (String(row.text).toLowerCase().indexOf(t.toLowerCase()) !== -1) chromeHits.push(row.lens + " -> " + t);
    });
  });
  ok(chromeHits.length === 0,
    "switching through all seven lenses never leaks an internal id into the shell chrome (" +
    (chromeHits.join(", ") || "clean of " + JARGON.length + " tokens across " + chromeWalk.length + " lenses)"));
  ok(chromeWalk.filter((r) => r.lens === "breadth")[0].metric === "breadth_above20",
    "the lenses that the payload can label keep the ONE selected metric in the store (" +
    chromeWalk.map((r) => r.lens + "=" + r.metric).join(" ") + ")");

  const strengthBack = await lensProbe("strength");
  ok(strengthBack.pressed.join("|") === "strength" && strengthBack.scaleMetric === "rs63_pp" &&
    strengthBack.fills.every((f) => f.index !== ""),
    "returning to Strength restores the live fixed scale with no drift (" + strengthBack.scaleMetric + ")");
  const scaleAfterLenses = await scaleSnapshot();
  ok(scaleAfterLenses === scaleBefore,
    "after seven lens switches the colourScale metadata is byte-identical to the first render (fixed across lens)");

  /* ---- the same group's numbers do not move with the drill level (per-group value identity) -------- */
  const levelIdentity = await page.evaluate(() => {
    const read = () => Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => {
      const m = t.querySelector("[data-dv2-tile-select]");
      return { id: t.getAttribute("data-dv2-tile"), value: m.getAttribute("data-dv2-value"),
        raw: m.getAttribute("data-dv2-value-raw"), index: m.getAttribute("data-dv2-fill-index"),
        cover: String((t.querySelector(".dv2-heat-tile-cover") || {}).textContent || "") };
    });
    const change = document.querySelector('#dv2-heat [data-dv2-lens="change"]');
    if (change) change.click();
    const all = read();
    const open = document.querySelector("#dv2-heat [data-dv2-industry-open]");
    const industryId = open ? open.getAttribute("data-dv2-industry-open") : null;
    if (open) open.click();
    const drilled = read();
    const back = document.querySelector("#dv2-heat [data-dv2-back]");
    if (back) back.click();
    const strength = document.querySelector('#dv2-heat [data-dv2-lens="strength"]');
    if (strength) strength.click();
    return { industryId: industryId, all: all, drilled: drilled };
  });
  const sameIds = levelIdentity.drilled.filter((d) => levelIdentity.all.some((a) => a.id === d.id));
  const levelDrift = sameIds.filter((d) => {
    const a = levelIdentity.all.filter((x) => x.id === d.id)[0];
    return a.value !== d.value || a.raw !== d.raw || a.index !== d.index || a.cover !== d.cover;
  });
  ok(sameIds.length >= 1 && levelDrift.length === 0,
    "one metric at every drill level: a group's Change value, raw reduced value, palette band and coverage are identical " +
    "inside the industry and at the flat root (" + sameIds.length + " tiles compared, " +
    (levelDrift.map((d) => d.id).join(",") || "no drift") + ")");

  /* ---------------------------------------------------------------- 6B. F16 + F17 honesty copy
     F16: when the selected lens declares NO range, the legend line must not read as if a scale were
     in effect: the direction sentence belongs to a LIVE scale only, the swatch ramp must read as
     not-in-effect, and the artifact's own reason must stay visible.
     F17: where the pack DOES declare the denominator (member_count) and the LENS declares no per-name
     reading, the coverage reason must say that - "unknown denominator" is reserved for a denominator
     the pack does not declare. */
  section("6B. LEGEND HONESTY FOR A NO-SCALE LENS + COVERAGE REASON WORDING (F16/F17)");
  const legendProbe = (lens) => page.evaluate((l) => {
    const btn = document.querySelector('#dv2-heat [data-dv2-lens="' + l + '"]');
    if (btn) btn.click();
    const sec = document.querySelector("#dv2-heat-scale");
    const ramp = document.querySelector("#dv2-heat-ramp");
    const rampNote = document.querySelector("#dv2-heat-ramp-note");
    return {
      lens: l,
      live: sec ? sec.getAttribute("data-dv2-scale-live") : null,
      rampLive: ramp ? ramp.getAttribute("data-dv2-scale-live") : null,
      swatches: Array.from(document.querySelectorAll("#dv2-heat-ramp [data-dv2-stop]")).map((s) => {
        const cs = getComputedStyle(s);
        return { stop: s.getAttribute("data-dv2-stop"), opacity: parseFloat(cs.opacity), filter: cs.filter };
      }),
      rampNote: rampNote ? { text: rampNote.textContent, hidden: !!rampNote.hidden } : null,
      keyText: (document.querySelector("#dv2-heat-scale-key") || {}).textContent || "",
      noteText: (document.querySelector("#dv2-heat-scale-note") || {}).textContent || "",
      cover: Array.from(document.querySelectorAll("#dv2-heat .dv2-heat-tile-cover")).map((n) => n.textContent),
      coverReasons: Array.from(document.querySelectorAll("#dv2-heat .dv2-heat-tile-cover"))
        .map((n) => n.getAttribute("data-dv2-coverage-reason")),
      groupMetas: Array.from(document.querySelectorAll("#dv2-heat .dv2-heat-group-meta")).map((n) => n.textContent),
      groupReasons: Array.from(document.querySelectorAll("#dv2-heat .dv2-heat-group-meta"))
        .map((n) => n.getAttribute("data-dv2-coverage-reason")),
      detailNotes: Array.from(document.querySelectorAll("#dv2-heat .dv2-heat-detail-note")).map((n) => n.textContent)
    };
  }, lens);
  const muted = (s) => s.opacity < 1 || /grayscale/.test(String(s.filter));

  const liveLegend = await legendProbe("strength");
  ok(liveLegend.live === "true" && liveLegend.rampLive === "true" && /darker/.test(liveLegend.keyText) &&
    liveLegend.swatches.length > 0 && !liveLegend.swatches.some(muted) &&
    (!liveLegend.rampNote || liveLegend.rampNote.hidden),
    "F16 a lens WITH a live scale keeps the direction sentence and a fully saturated ramp (" +
    JSON.stringify({ live: liveLegend.live, key: String(liveLegend.keyText).slice(0, 60), ramp: liveLegend.rampNote }) + ")");

  const changeLegend = await legendProbe("change");
  ok(changeLegend.live === "true" && changeLegend.rampLive === "true" && /darker/.test(changeLegend.keyText) &&
    changeLegend.swatches.length > 0 && !changeLegend.swatches.some(muted) &&
    changeLegend.noteText.indexOf(String(artifact.metrics.delta5_median_rs63_pp.domain[0])) !== -1 &&
    /printed to/.test(changeLegend.noteText),
    "F16 the Change lens now carries a LIVE declared scale - direction sentence present, ramp saturated, the artifact's " +
    "declared range and precision printed (" + JSON.stringify(String(changeLegend.noteText).slice(0, 130)) + ")");

  const catalystsLegend = await legendProbe("catalysts");
  ok(catalystsLegend.live === "false" && catalystsLegend.rampLive === "false" &&
    /no colour scale is in effect/i.test(catalystsLegend.keyText) && /reason/i.test(catalystsLegend.keyText) &&
    !/darker/.test(catalystsLegend.keyText),
    "F16 with NO declared range the legend line is adaptive - no direction, the tiles carry the reason (" +
    JSON.stringify(String(catalystsLegend.keyText).slice(0, 130)) + ")");
  ok(catalystsLegend.swatches.length > 0 && catalystsLegend.swatches.every(muted) &&
    catalystsLegend.rampNote !== null && !catalystsLegend.rampNote.hidden && /not in effect/i.test(catalystsLegend.rampNote.text),
    "F16 the swatch ramp is marked NOT IN EFFECT (muted swatches + a note) while the artifact's reason stays visible: " +
    JSON.stringify({ ramp: catalystsLegend.rampNote, first: catalystsLegend.swatches[0] }));
  ok(catalystsLegend.noteText.indexOf(artifact.metrics.event_count.reason) !== -1,
    "F16 the artifact's OWN (schema-blocked) reason is still on the legend for the no-range lens: " +
    JSON.stringify(String(catalystsLegend.noteText).slice(0, 120)));

  const breadthLegend = await legendProbe("breadth");
  ok(breadthLegend.live === "false" && /no colour scale is in effect/i.test(breadthLegend.keyText) &&
    !/darker/.test(breadthLegend.keyText) && breadthLegend.swatches.every(muted) &&
    breadthLegend.rampNote !== null && !breadthLegend.rampNote.hidden &&
    breadthLegend.noteText.indexOf(SCALE_MISSING) !== -1,
    "F16 a metric the artifact does not declare takes the same adaptive legend (no scale in effect, muted ramp, " +
    "exact missing-metadata reason kept) even though its reading is now live");

  const coverageCopy = await lensProbe("catalysts");
  ok(coverageCopy.fills.length > 0, "the Catalysts lens still renders its tiles for the coverage-copy check");
  const changeCover = catalystsLegend.cover;
  ok(changeCover.length > 0 && changeCover.every((t) => /no per-name reading declared for this lens/.test(t)) &&
    !changeCover.some((t) => /unknown denominator/i.test(t)) &&
    changeCover.every((t) => /\b\d+ declared names\b/.test(t)),
    "F17 with a KNOWN denominator and no declared per-name reading every tile says exactly that, never \"unknown denominator\" (" +
    JSON.stringify(String(changeCover[0]).slice(0, 150)) + ")");
  ok(changeCover.every((t, i) => /no per-name reading declared for this lens/.test(String(changeCover[i]))) &&
    changeCover.every((t) => !/coverage\s*0\s*%/i.test(t)),
    "F17 the corrected reason never becomes a zero: no tile prints a 0% coverage for the Catalysts lens");
  ok(catalystsLegend.coverReasons.length === changeCover.length &&
    catalystsLegend.coverReasons.every((r) => /no per-name reading declared for this lens/.test(String(r))),
    "F17 the reason is a declared view-model field on every tile cover line, not chrome invented in the DOM");
  ok(catalystsLegend.groupMetas.length > 0 &&
    catalystsLegend.groupMetas.every((t) => /no per-name reading declared for this lens/.test(t)) &&
    !catalystsLegend.groupMetas.some((t) => /unknown denominator/i.test(t)) &&
    catalystsLegend.groupReasons.every((r) => /no per-name reading declared for this lens/.test(String(r))),
    "F17 the group-level cover line carries the same corrected reason (" +
    JSON.stringify(String(catalystsLegend.groupMetas[0]).slice(0, 150)) + ")");
  ok(catalystsLegend.detailNotes.some((t) => /no per-name reading declared for this lens/.test(t)) ||
    catalystsLegend.detailNotes.every((t) => !/unknown denominator/i.test(t)),
    "F17 the Inspect region's coverage sentence does not contradict the tile");

  /* THEME_HEAT_SEMANTICS: the lenses that read a reducer now carry counted coverage of their own -
     the same coverage the reducer declares, never an em dash and never a zero. */
  const changeCoverage = await legendProbe("change");
  ok(changeCoverage.cover.length > 0 &&
    changeCoverage.cover.every((t) => /coverage\s*\d+%/i.test(t) || /no declared reading/i.test(t)) &&
    !changeCoverage.cover.some((t) => /per-name reading declared for this lens/i.test(t)),
    "the Change lens prints the reducer's counted coverage of the matched members, not the old \"no per-name reading\" line (" +
    JSON.stringify(String(changeCoverage.cover[0]).slice(0, 130)) + ")");
  const changeCoverNums = changeCoverage.cover.map((t) => String(t).match(/Eligible (\d+|—) of (\d+|—)/)).filter(Boolean);
  ok(changeCoverNums.length === changeCoverage.cover.length &&
    changeCoverNums.every((m) => m[1] !== "—" && m[2] !== "—"),
    "every Change tile counts its own denominator (eligible/total are the reducer's declared counts, never an em dash)");

  const strengthCover = await legendProbe("strength");
  ok(strengthCover.cover.length > 0 && strengthCover.cover.every((t) => /coverage\s*\d+%/i.test(t)) &&
    !strengthCover.cover.some((t) => /per-name reading declared/i.test(t)),
    "F17 a lens WITH a declared per-name reading keeps the counted coverage percentage (" +
    JSON.stringify(String(strengthCover.cover[0]).slice(0, 110)) + ")");
  const scaleAfterCopy = await scaleSnapshot();
  ok(scaleAfterCopy === scaleBefore,
    "the colourScale metadata is still byte-identical after the F16/F17 probe (nothing moved with the copy)");

  /* ---------------------------------------------------------------- 7. interaction */
  section("7. INTERACTION: click selects, Enter drills, breadcrumb/back restores, search is display-only");
  const firstTile = await page.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    const m = t.querySelector("[data-dv2-tile-select]");
    m.scrollIntoView({ block: "center" });
    return { id: t.getAttribute("data-dv2-tile"), parent: m.getAttribute("data-dv2-parent") };
  });
  await page.evaluate((id) => {
    const t = document.querySelector('#dv2-heat [data-dv2-tile="' + id + '"]');
    t.querySelector("[data-dv2-tile-select]").click();
  }, firstTile.id);
  const selected = await page.evaluate((id) => {
    const t = document.querySelector('#dv2-heat [data-dv2-tile="' + id + '"]');
    const m = t.querySelector("[data-dv2-tile-select]");
    const cs = getComputedStyle(m);
    const label = t.querySelector(".dv2-heat-tile-selected");
    return {
      aria: m.getAttribute("aria-selected"),
      outline: cs.outlineStyle !== "none" ? parseFloat(cs.outlineWidth) : 0,
      outlineColour: cs.outlineColor,
      label: label && !label.hidden ? label.textContent.trim() : "",
      anySelected: document.querySelectorAll('#dv2-heat [aria-selected="true"]').length,
      storeTheme: window.DeskV2.app.store.getState().presentation.selectedThemeId,
      storeIntent: null
    };
  }, firstTile.id);
  ok(selected.aria === "true" && selected.storeTheme === firstTile.id && selected.anySelected === 1,
    "click/tap SELECTS exactly one tile and the store follows (theme " + selected.storeTheme + ")");
  ok(selected.outline >= 2 && selected.label.length > 0 && /selected/i.test(selected.label),
    "selection is carried by a >=2px outline AND a text label, never by colour alone (outline " + selected.outline +
    "px, label " + JSON.stringify(selected.label) + ")");
  await page.evaluate((id) => { const t = document.querySelector('#dv2-heat [data-dv2-tile="' + id + '"]'); t.querySelector("[data-dv2-tile-select]").focus(); }, firstTile.id);
  await page.keyboard.press("Enter");
  const drilledToNames = await page.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    focus: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-focus"),
    names: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-name]")).map((n) => n.getAttribute("data-dv2-name")),
    crumbIds: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-crumb]")).map((b) => b.getAttribute("data-dv2-crumb")),
    selectButtons: document.querySelectorAll("#dv2-heat [data-dv2-name-select]").length,
    inspectButtons: document.querySelectorAll("#dv2-heat [data-dv2-name-inspect]").length
  }));
  ok(drilledToNames.level === "sub-industry" && drilledToNames.focus === firstTile.id && drilledToNames.names.length >= 1,
    "Enter DRILLS the focused tile to its constituents (" + drilledToNames.level + ", " + drilledToNames.names.length + " names)");
  ok(drilledToNames.crumbIds.join("|") === "all|" + firstTile.parent + "|" + firstTile.id,
    "the breadcrumb names the whole drill path (all -> industry -> sub-industry: " + drilledToNames.crumbIds.join(" / ") + ")");
  ok(drilledToNames.selectButtons === drilledToNames.names.length && drilledToNames.inspectButtons === drilledToNames.names.length,
    "every constituent carries its own Select and Inspect control (" + drilledToNames.selectButtons + " of " + drilledToNames.names.length + ")");
  const nameTrace = await page.evaluate(() => {
    const bad = [];
    const subs = {};
    (window.RTS.territories || []).forEach((t) => (t.sub_territories || []).forEach((s) => { subs[s.id] = s; }));
    Array.from(document.querySelectorAll("#dv2-heat [data-dv2-name]")).forEach((row) => {
      const sym = row.getAttribute("data-dv2-name");
      const unit = (window.RTS.units || []).filter((u) => u.symbol === sym)[0];
      if (!unit) { bad.push(sym + ": not a declared cohort unit"); return; }
      const text = row.innerText;
      if (text.indexOf(String(unit.rs63_pp)) === -1) bad.push(sym + ": declared strength reading not rendered");
      const readout = row.querySelector("[data-dv2-name-value]");
      if (!readout) bad.push(sym + ": no declared reading element");
      const raw = row.querySelector("details code");
      if (!raw) bad.push(sym + ": no raw drill");
      const inspect = row.querySelector("[data-dv2-name-inspect]");
      if (inspect && !document.getElementById(inspect.getAttribute("aria-controls"))) bad.push(sym + ": Inspect controls nothing");
    });
    return bad;
  });
  ok(nameTrace.length === 0, "every constituent row cites the payload's own declared reading and drills to it (" +
    (nameTrace.slice(0, 3).join(" | ") || "4 name rows verified") + ")");
  await page.evaluate(() => { const b = document.querySelector("#dv2-heat [data-dv2-back]"); if (b) b.click(); });
  const backToOne = await page.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length
  }));
  ok(backToOne.level === "industry" && backToOne.groups === 1,
    "Back restores the exact parent level (industry, " + backToOne.groups + " group)");
  const crumbJump = await page.evaluate(() => {
    const all = document.querySelector('#dv2-heat [data-dv2-crumb="all"]');
    if (all) all.click();
    return { level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
      groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length };
  });
  ok(crumbJump.level === "all" && crumbJump.groups === 8,
    "the breadcrumb's root crumb restores the full flat hero (" + crumbJump.groups + " groups)");

  /* search: display only */
  const before = await page.evaluate(() => ({
    tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length,
    numbers: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => t.innerText)
  }));
  await page.evaluate(() => { const i = document.querySelector("#dv2-search-input"); if (i) { i.focus(); i.value = "pharmaceuticals"; i.dispatchEvent(new Event("input", { bubbles: true })); } });
  const filtered = await page.evaluate(() => ({
    tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length,
    visible: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).filter((t) => t.getClientRects().length > 0)
      .map((t) => t.getAttribute("data-dv2-tile")),
    numbers: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => t.innerText),
    note: (document.querySelector("#dv2-heat-display") || {}).textContent || "",
    storeFilter: window.DeskV2.app.store.getState().presentation.displayFilter.query
  }));
  ok(filtered.storeFilter === "pharmaceuticals" && filtered.tiles < before.tiles,
    "the display search filters the tiles (" + before.tiles + " -> " + filtered.tiles + ")");
  ok(filtered.numbers.length > 0 && filtered.numbers.every((n) => before.numbers.indexOf(n) !== -1),
    "filtering changes only what is DISPLAYED: every rendered tile number is byte-identical to the unfiltered render");
  ok(/display/i.test(filtered.note) && /cohort/i.test(filtered.note),
    "the hero discloses that the filter is display-only and the cohort stays the denominator: " +
    JSON.stringify(String(filtered.note).slice(0, 130)));
  const analyticPopulation = await page.evaluate(() => {
    const out = window.DeskV2.app.store.dispatch({ type: "filter.changed", query: "pharmaceuticals" });
    return { changed: out.intent.analyticPopulationChanged, denominator: out.intent.analyticDenominatorUnchanged };
  });
  ok(analyticPopulation.changed === false && analyticPopulation.denominator === true,
    "the store confirms the filter never moves the analytic population (" + JSON.stringify(analyticPopulation) + ")");
  await page.evaluate(() => { const i = document.querySelector("#dv2-search-input"); i.value = ""; i.dispatchEvent(new Event("input", { bubbles: true })); });

  /* Inspect: always visible, opens, Escape returns focus */
  const inspectFlow = await page.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    const btn = t.querySelector("[data-dv2-inspect]");
    const wasVisible = btn.getClientRects().length > 0 && !btn.hidden;
    btn.focus();
    btn.click();
    const detail = document.getElementById(btn.getAttribute("aria-controls"));
    return { wasVisible: wasVisible, expanded: btn.getAttribute("aria-expanded"),
      detailHidden: detail ? detail.hidden : null, focused: document.activeElement === btn,
      text: detail ? detail.innerText : "" };
  });
  ok(inspectFlow.wasVisible && inspectFlow.expanded === "true" && inspectFlow.detailHidden === false,
    "Inspect is visible at rest and opens the tile's own evidence region (aria-expanded=" + inspectFlow.expanded + ")");
  ok(/member|name/i.test(inspectFlow.text) && /declared/i.test(inspectFlow.text),
    "the Inspect region states the declared component evidence: " + JSON.stringify(String(inspectFlow.text).slice(0, 130)));
  await page.evaluate(() => { const b = document.querySelector("#dv2-heat [data-dv2-inspect][aria-expanded=\"true\"]"); if (b) b.focus(); });
  await page.keyboard.press("Escape");
  const afterEscape = await page.evaluate(() => {
    const open = document.querySelectorAll("#dv2-heat [data-dv2-inspect][aria-expanded=\"true\"]").length;
    return { open: open, focusId: document.activeElement ? (document.activeElement.getAttribute("data-dv2-inspect") || document.activeElement.getAttribute("data-dv2-name-inspect")) : null };
  });
  ok(afterEscape.open === 0 && afterEscape.focusId !== null,
    "Escape closes the Inspect region and RETURNS FOCUS to the control that opened it (" + afterEscape.focusId + ")");

  /* keyboard roving */
  const rove = await page.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    t.querySelector("[data-dv2-tile-select]").focus();
    return document.activeElement.getAttribute("data-dv2-tile-select");
  });
  await page.keyboard.press("ArrowRight");
  const roved = await page.evaluate(() => ({
    focus: document.activeElement ? document.activeElement.getAttribute("data-dv2-tile-select") : null,
    tabbable: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile-select]")).filter((b) => b.tabIndex === 0).length
  }));
  await page.keyboard.press("End");
  const rovedEnd = await page.evaluate(() => (document.activeElement ? document.activeElement.getAttribute("data-dv2-tile-select") : null));
  await page.keyboard.press("Home");
  const rovedHome = await page.evaluate(() => (document.activeElement ? document.activeElement.getAttribute("data-dv2-tile-select") : null));
  ok(roved.focus !== null && roved.focus !== rove && roved.tabbable === 1,
    "Arrow keys move a roving focus across tiles and keep exactly ONE tile in the tab order (" + rove + " -> " + roved.focus + ")");
  ok(rovedHome === rove && rovedEnd !== null && rovedEnd !== rove,
    "Home/End move to the first/last tile (" + rovedHome + " / " + rovedEnd + ")");

  /* keyboard parity for the always-visible Inspect affordance (aria-keyshortcuts="I") */
  await page.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    t.querySelector("[data-dv2-tile-select]").focus();
  });
  await page.keyboard.press("i");
  const keyInspect = await page.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    const btn = t.querySelector("[data-dv2-inspect]");
    const detail = document.getElementById(btn.getAttribute("aria-controls"));
    return { expanded: btn.getAttribute("aria-expanded"), hidden: detail ? detail.hidden : null,
      shortcut: btn.getAttribute("aria-keyshortcuts") };
  });
  ok(keyInspect.expanded === "true" && keyInspect.hidden === false && keyInspect.shortcut === "I",
    "the I shortcut on a focused tile opens the same Inspect region as the button (aria-keyshortcuts=" +
    keyInspect.shortcut + ")");
  await page.keyboard.press("Escape");
  const keyInspectClosed = await page.evaluate(() =>
    document.querySelectorAll('#dv2-heat [data-dv2-inspect][aria-expanded="true"]').length);
  ok(keyInspectClosed === 0, "Escape closes it again from the keyboard path (" + keyInspectClosed + " open)");

  /* constituent selection opens the candidate workspace (never auto-selects) */
  await page.evaluate(() => { const b = document.querySelector("#dv2-heat [data-dv2-back]"); if (b) b.click(); });
  await page.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    t.querySelector("[data-dv2-tile-select]").focus();
  });
  await page.keyboard.press("Enter");
  const constituent = await page.evaluate(() => {
    const btn = document.querySelector("#dv2-heat [data-dv2-name-select]");
    if (!btn) return null;
    const sym = btn.getAttribute("data-dv2-name-select");
    btn.click();
    const state = window.DeskV2.app.store.getState().presentation;
    const cand = document.querySelector("#dv2-candidate");
    return { sym: sym, selected: state.selectedSymbol,
      candidateSymbol: (document.querySelector("#dv2-cand-symbol") || {}).textContent || "",
      candidateState: cand ? cand.getAttribute("data-dv2-state") : null,
      decisions: window.DeskV2.app.store.getState().records.decisions.length };
  });
  ok(constituent !== null && constituent.selected === constituent.sym &&
    constituent.candidateSymbol.indexOf(constituent.sym) !== -1 && constituent.decisions === 0,
    "selecting a constituent opens it in the candidate workspace without recording anything (" +
    (constituent ? constituent.sym + " -> " + constituent.candidateState + ", 0 decisions" : "no name control") + ")");

  /* ---------------------------------------------------------------- 8. honesty of the neutral states + a11y */
  section("8. HONESTY, LEGIBILITY AND LAYOUT");
  /* the honesty pass runs on the default surface: level 0, the Strength lens (the drill and the
     Coverage probe above left the desk elsewhere) */
  await page.evaluate(() => {
    const strength = document.querySelector('#dv2-heat [data-dv2-lens="strength"]');
    if (strength) strength.click();
    const all = document.querySelector('#dv2-heat [data-dv2-crumb="all"]');
    if (all) all.click();
    const i = document.querySelector("#dv2-search-input");
    if (i && i.value) { i.value = ""; i.dispatchEvent(new Event("input", { bubbles: true })); }
  });
  const atRoot = await page.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    lens: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-lens"),
    metric: window.DeskV2.app.store.getState().presentation.metric,
    tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length
  }));
  ok(atRoot.level === "all" && atRoot.lens === "strength" && atRoot.metric === "rs63_pp" &&
    atRoot.tiles === declaredSubCount,
    "the root crumb and the Strength lens return the flat hero to its default state before the honesty pass (" +
    atRoot.tiles + " tiles, metric " + atRoot.metric + ")");
  const jargon = await page.evaluate(() => {
    const main = document.querySelector("#dv2-main");
    return { text: main ? main.innerText : "", drillsOpen: Array.from(document.querySelectorAll("#dv2-heat details")).filter((d) => d.open).length };
  });
  const jargonHits = JARGON.filter((t) => jargon.text.toLowerCase().indexOf(t.toLowerCase()) !== -1);
  ok(jargonHits.length === 0, "the heat reading copy carries no raw internal id - technical paths stay behind the closed raw drill (" +
    (jargonHits.join(", ") || "clean of " + JARGON.length + " tokens; " + jargon.drillsOpen + " drills open") + ")");
  const capsRuns = jargon.text.match(/\b[A-Z]{2,}(?: [A-Z][A-Z'\u2019-]*){3,}\b/g) || [];
  ok(capsRuns.length === 0, "no all-caps sentence wall in the heat region (" +
    (capsRuns.length ? JSON.stringify(capsRuns[0].slice(0, 40)) : "0 runs") + ")");
  const zeroFill = await page.evaluate(() => {
    const back = () => { const s = document.querySelector('#dv2-heat [data-dv2-lens="strength"]'); if (s) s.click(); };
    /* THEME_HEAT_SEMANTICS: the lens this probe uses is Catalysts - the schema-blocked one that must
       render unavailable with its reason. Change is now live, so it can no longer stand in here. */
    const blocked = document.querySelector('#dv2-heat [data-dv2-lens="catalysts"]');
    if (blocked) blocked.click();
    const bad = [];
    Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).forEach((t) => {
      const main = t.querySelector("[data-dv2-tile-select]");
      if (!main) return;
      const v = main.getAttribute("data-dv2-value");
      const text = main.innerText;
      const neutral = t.getAttribute("data-dv2-neutral");
      if ((v === "" || v === null) && !neutral) bad.push(t.getAttribute("data-dv2-tile") + ": no value but not flagged neutral");
      if (neutral && v !== "" && v !== null) bad.push(t.getAttribute("data-dv2-tile") + ": neutral tile still carries a value");
      if (/\b0(\.0+)?\b/.test(text.replace(/[0-9]{2,}/g, ""))) bad.push(t.getAttribute("data-dv2-tile") + ": a zero is rendered where a reading is absent");
    });
    back();
    return bad;
  });
  ok(zeroFill.length === 0, "under a lens with no declared reading no tile renders a zero or a value: every tile is flagged neutral with its reason (" +
    (zeroFill.slice(0, 3).join(" | ") || "13 neutral tiles, no zeros") + ")");
  const coverTiles = await page.evaluate(() => {
    const btn = document.querySelector('#dv2-heat [data-dv2-lens="coverage"]');
    if (btn) btn.click();
    const out = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => ({
      id: t.getAttribute("data-dv2-tile"), neutral: t.getAttribute("data-dv2-neutral"),
      text: t.querySelector("[data-dv2-tile-select]").innerText
    })).filter((t) => t.neutral !== null && t.neutral !== "");
    const back = document.querySelector('#dv2-heat [data-dv2-lens="strength"]');
    if (back) back.click();
    return out;
  });
  ok(coverTiles.every((t) => /not declared|no readings|unknown/i.test(t.text)),
    "where a coverage denominator is unknown the tile says why instead of printing a number (" +
    (coverTiles.slice(0, 2).map((t) => t.id + ": " + String(t.text).slice(0, 40)).join(" | ") || "no unknown-denominator tile in this cohort") + ")");

  /* ---- min===max: a single-value declared domain must render NEUTRAL, never a divide-by-zero ---- */
  const singleValueProbe = await page.evaluate(() => {
    const artifact = window.DeskV2ColourScales;
    const key = "rs63_pp";
    const original = artifact.metrics[key].domain.slice();
    artifact.metrics[key].domain = [original[0], original[0]];
    window.DeskV2.app.store.dispatch({ type: "hover.changed", id: null });
    const single = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => {
      const m = t.querySelector("[data-dv2-tile-select]");
      return { neutral: t.getAttribute("data-dv2-neutral"),
        fill: (m.style.getPropertyValue("--dv2-heat-fill") || "").trim(), index: m.getAttribute("data-dv2-fill-index") };
    });
    const note = (document.querySelector("#dv2-heat-scale-note") || {}).textContent || "";
    const domainAttr = document.querySelector("#dv2-heat-scale").getAttribute("data-dv2-scale-domain");
    artifact.metrics[key].domain = original;
    window.DeskV2.app.store.dispatch({ type: "hover.changed", id: null });
    const restored = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]")).map((t) => {
      const m = t.querySelector("[data-dv2-tile-select]");
      return { neutral: t.getAttribute("data-dv2-neutral"), index: m.getAttribute("data-dv2-fill-index") };
    });
    return { single: single, note: note, domainAttr: domainAttr, restored: restored };
  });
  ok(singleValueProbe.single.length > 0 &&
    singleValueProbe.single.every((s) => s.index === "" && s.fill === "" && s.neutral === "single-value"),
    "a declared min===max domain renders NEUTRAL single-value tiles (no normalisation, no division: " +
    singleValueProbe.single.length + " tiles)");
  ok(/single/i.test(singleValueProbe.note) && String(singleValueProbe.domainAttr) === "33.4..33.4",
    "the legend states the single-value range instead of hiding it (" + JSON.stringify(String(singleValueProbe.note).slice(0, 120)) + ")");
  ok(singleValueProbe.restored.every((s) => s.index !== "" && (s.neutral === null || s.neutral === "")),
    "restoring the artifact's declared range restores the live colour with the SAME fixed domain (no drift)");

  /* ---------------------------------------------------------------- 9. PROPOSED DETECTORS (display-only) */
  section("9. PROPOSED DETECTORS IN THE GROUP DETAIL: HOT v0 / EMERGING v0, components + near misses, no label");
  const detectorProbe = await page.evaluate(() => {
    const strength = document.querySelector('#dv2-heat [data-dv2-lens="strength"]');
    if (strength) strength.click();
    const crumb = document.querySelector('#dv2-heat [data-dv2-crumb="all"]');
    if (crumb) crumb.click();
    const blocks = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-detect-group]"));
    const first = blocks[0] || null;
    const summary = first ? first.querySelector("summary") : null;
    const closedText = first ? String(first.innerText || "") : "";
    if (first) first.open = true;
    const openText = first ? String(first.innerText || "") : "";
    const detectors = first ? Array.from(first.querySelectorAll("[data-dv2-detector]")) : [];
    const out = {
      blocks: blocks.length,
      group: first ? first.getAttribute("data-dv2-detect-group") : null,
      status: first ? first.getAttribute("data-dv2-detect-status") : null,
      label: first ? first.getAttribute("data-dv2-detect-label") : null,
      floor: first ? first.getAttribute("data-dv2-detect-floor") : null,
      summaryText: summary ? String(summary.textContent) : "",
      closedText: closedText, openText: openText,
      detectors: detectors.map((d) => ({
        id: d.getAttribute("data-dv2-detector"), state: d.getAttribute("data-dv2-detector-state"),
        proposed: d.getAttribute("data-dv2-detector-proposed"), label: d.getAttribute("data-dv2-detector-label"),
        floor: d.getAttribute("data-dv2-detector-coverage-floor"),
        components: Array.from(d.querySelectorAll("[data-dv2-detector-component]")).map((c) => ({
          key: c.getAttribute("data-dv2-detector-component"), holds: c.getAttribute("data-dv2-component-holds"),
          text: String(c.textContent) })),
        nearMisses: Array.from(d.querySelectorAll("[data-dv2-detector-near-miss]")).map((n) => String(n.textContent)),
        text: String(d.innerText || "")
      }))
    };
    if (first) first.open = false;
    return out;
  });
  ok(detectorProbe.blocks === 8,
    "every industry group carries its own proposed-detector disclosure (" + detectorProbe.blocks + " of 8 declared groups)");
  ok(detectorProbe.status === "PROPOSED_UNCALIBRATED" && detectorProbe.label === "" && detectorProbe.floor === "",
    "the disclosure is labelled PROPOSED / UNCALIBRATED, the categorical label is EMPTY and no coverage floor is claimed (" +
    JSON.stringify({ status: detectorProbe.status, label: detectorProbe.label, floor: detectorProbe.floor }) + ")");
  ok(/PROPOSED/.test(detectorProbe.summaryText) && /uncalibrated/i.test(detectorProbe.summaryText) &&
    /HOT v0/.test(detectorProbe.summaryText) && /EMERGING v0/.test(detectorProbe.summaryText),
    "the summary names both proposed detectors in plain words: " + JSON.stringify(detectorProbe.summaryText));
  ok(!/coverage floor/i.test(detectorProbe.closedText) && /coverage floor/i.test(detectorProbe.openText),
    "the components stay behind a CLOSED disclosure (nothing is claimed until the reader opens it)");
  ok(detectorProbe.detectors.length === 2 &&
    detectorProbe.detectors.map((d) => d.id).join("|") === "HOT-v0|EMERGING-v0" &&
    detectorProbe.detectors.every((d) => d.proposed === "true" && d.label === "" && d.floor === ""),
    "both detectors render display-only, each with an EMPTY label and no coverage floor (" +
    detectorProbe.detectors.map((d) => d.id + ":" + d.state).join(", ") + ")");
  ok(detectorProbe.detectors.every((d) => d.components.length === 4 &&
    d.components.every((c) => /holds|fails|no declared reading/i.test(c.text))),
    "each detector carries its four declared components with the observed values and the holds/fails/undecided verdict (" +
    detectorProbe.detectors.map((d) => d.id + " " + d.components.map((c) => c.key).join("/")).join(" | ") + ")");
  ok(detectorProbe.detectors.length > 1 && detectorProbe.detectors[1].nearMisses.length >= 1 &&
    detectorProbe.detectors[1].nearMisses.every((t) => /short by|no declared reading/i.test(t)),
    "EMERGING v0 lists its near misses with how far each condition falls short: " +
    JSON.stringify(String(((detectorProbe.detectors[1] || {}).nearMisses || [])[0]).slice(0, 140)));
  ok(/no HOT or EMERGING label is claimed/i.test(detectorProbe.openText) && /coverage floor/i.test(detectorProbe.openText),
    "the disclosure states, in plain words, why no label is claimed while the coverage floor is absent");
  ok(/never ranks, filters, rosters, sizes or acts/i.test(detectorProbe.openText),
    "the disclosure keeps the detectors' own boundary sentence: display-only evidence, never a rank/filter/size/action");
  ok(!/\d\.\d{6,}/.test(detectorProbe.openText),
    "no binary-arithmetic tail reaches the detector copy either (every observed value and shortfall prints at the declared precision)");
  const detectorTruth = await page.evaluate((groupId) => {
    const lib = window.DeskV2Analytics;
    const R = window.RTS, H = window.RTS_HISTORIES, E = window.RTS_EVENTS;
    const all = R.territories.concat(R.territories.map((t) => t.sub_territories || []).reduce((a, b) => a.concat(b), []));
    const group = all.filter((g) => g.id === groupId)[0] || null;
    if (!group) return { ok: false, err: "no declared group " + groupId };
    const input = { units: R.units, group: group, sessions: R.sessions, asOf: R.session, history: H, events: E,
      crossGroupPercentile: group.median_rs63_pctile, cohortBasis: R.universe.basis, version: R.schema_version,
      source: "rts_data.js" };
    try {
      return { ok: true, hot: lib.evaluateDetector(input, "HOT"), em: lib.evaluateDetector(input, "EMERGING") };
    } catch (e) { return { ok: false, err: String(e && e.message) }; }
  }, detectorProbe.group);
  const node = detectorProbe.detectors;
  const verdictOf = (met) => (met === null ? "undecided" : (met ? "holds" : "fails"));
  ok(detectorTruth.ok === true &&
    node[0].state === detectorTruth.hot.state && node[1].state === detectorTruth.em.state &&
    node[0].components.map((c) => c.holds).join("|") === detectorTruth.hot.components.map((c) => verdictOf(c.met)).join("|") &&
    node[1].components.map((c) => c.holds).join("|") === detectorTruth.em.components.map((c) => verdictOf(c.met)).join("|") &&
    node[1].nearMisses.length === detectorTruth.em.nearMisses.length,
    "what the group detail shows IS the reducers' own evaluation for that group (state, component verdicts, near-miss count): " +
    JSON.stringify({ hot: node[0].state, em: node[1].state, near: node[1].nearMisses.length }) + ")");

  /* ---------------------------------------------------------------- 10. the declared metric set */
  section("10. THE GROUP'S DECLARED METRIC SET: live values, blocked metrics with their EXACT reasons, never 0");
  const metricSet = await page.evaluate(() => {
    const tile = document.querySelector("#dv2-heat [data-dv2-tile]");
    const btn = tile.querySelector("[data-dv2-inspect]");
    btn.click();
    const detail = document.getElementById(btn.getAttribute("aria-controls"));
    const rows = Array.from(detail.querySelectorAll("[data-dv2-metric-state]")).map((r) => ({
      key: r.getAttribute("data-dv2-metric-state"), availability: r.getAttribute("data-dv2-metric-availability"),
      reason: r.getAttribute("data-dv2-metric-reason"), text: String(r.textContent) }));
    const text = String(detail.innerText || "");
    btn.click();
    return { rows: rows, text: text, group: tile.getAttribute("data-dv2-tile") };
  });
  const REASONS = analyticsLib ? analyticsLib.REASONS : {};
  const rowOf = (k) => metricSet.rows.filter((r) => r.key === k)[0] || null;
  ok(metricSet.rows.length === 8 && metricSet.rows.map((r) => r.key).sort().join(",") ===
    ["median_rs63_pp", "delta5_median_rs63_pp", "breadth_above20", "delta5_breadth", "median_rvol20",
      "rmv_distribution", "event_count", "observed_value_concentration"].sort().join(","),
    "the group detail lists all eight declared metrics of this group (" + metricSet.rows.length + " rows)");
  ok(["median_rs63_pp", "delta5_median_rs63_pp", "breadth_above20", "median_rvol20", "rmv_distribution"]
    .every((k) => rowOf(k) && rowOf(k).availability === "available" && /—/.test(rowOf(k).text) === false),
    "the five reducers that are READY on the frozen pack render as available readings (" +
    ["median_rs63_pp", "delta5_median_rs63_pp", "breadth_above20", "median_rvol20", "rmv_distribution"]
      .map((k) => k + "=" + (rowOf(k) || {}).availability).join(" ") + ")");
  ok(rowOf("delta5_breadth") && rowOf("delta5_breadth").reason === REASONS.NO_MATCHED_MA_STATE &&
    rowOf("event_count") && rowOf("event_count").reason === REASONS.EVENTS_ABSENT &&
    rowOf("observed_value_concentration") && rowOf("observed_value_concentration").reason === REASONS.NO_OBSERVED_VALUE,
    "the three schema-blocked metrics carry the reducers' EXACT reasons, byte-for-byte (" +
    ["delta5_breadth", "event_count", "observed_value_concentration"].map((k) => k + ": " + String((rowOf(k) || {}).availability)).join(" | ") + ")");
  ok(["delta5_breadth", "event_count", "observed_value_concentration"].every((k) =>
    rowOf(k) && rowOf(k).availability !== "available" && /—/.test(rowOf(k).text) && !/\b0\b/.test(rowOf(k).text.replace(/of \d+/g, ""))),
    "a blocked metric renders the blank token with its reason - never a 0 and never a blank chart with no explanation");
  ok(/\b\d+\b/.test(metricSet.text) && !/undefined|null/.test(metricSet.text),
    "the metric set never prints a raw null/undefined into reading copy");

  /* ---------------------------------------------------------------- 11. declared scope */
  section("11. SCOPE DECISION: THE ALTERNATE LENS SURFACES (PIXEL / ISOMETRIC / LIST) ARE NOT BUILT HERE");
  const notYet = await page.evaluate(() => ({
    heatRoots: document.querySelectorAll("#dv2-heat").length,
    tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length,
    lensControl: document.querySelectorAll("#dv2-heat [data-dv2-lens]").length,
    alternate: ["[data-dv2-lens-surface]", "[data-dv2-pixel]", "[data-dv2-isometric]", "[data-dv2-list-lens]",
      ".dv2-pixel", ".dv2-isometric", ".dv2-list-lens"].filter((s) => document.querySelector(s) !== null)
  }));
  ok(notYet.heatRoots === 1 && notYet.tiles > 0 && notYet.alternate.length === 0,
    "the desk renders exactly ONE heat surface - the flat tile hero (" + notYet.tiles + " tiles, " + notYet.lensControl +
    " lens controls); no pixel / isometric / list surface exists in this build (" +
    (notYet.alternate.join(", ") || "0 of 6 alternates present") + ")");
  /* DECLARED NOT-YET (THEME_HEAT_SEMANTICS scope decision, reported to the orchestrator): the
     PARITY-ACROSS-LENSES criterion - "one declared reading renders identically (value, band, coverage)
     in the flat, pixel, isometric and list lenses" - is NOT asserted here, because three of those four
     surfaces do not exist yet. What this suite DOES assert is everything such a criterion would have to
     preserve: one metric drives the colour, the colour is the artifact's own stop for its FIXED domain
     (no rescale, no re-normalisation between lenses), coverage honesty (a null denominator is never 0),
     a group's value/band/coverage byte-identical across drill levels, and selection syncing without
     moving a number. A future lens-parity slice must add the cross-surface equality assertions (same
     group + same lens => same value, same band, same coverage in every surface) plus F15/F16/F17 in
     each new surface. */
  console.log("  [NOTE] PARITY-ACROSS-LENSES: NOT YET - the pixel / isometric / list lens surfaces are not built in this " +
    "build (declared scope decision, THEME_HEAT_SEMANTICS); the criterion is recorded here, not tested.");

  const bodyPx = await page.evaluate(() => getComputedStyle(document.body).fontSize);
  ok(bodyPx === "16px", "body text stays 16px (" + bodyPx + ")");
  async function layoutProbe(width, height) {
    const c = await browser.newContext({ viewport: { width: width, height: height } });
    const p = await c.newPage();
    const localErrs = [];
    p.on("pageerror", (e) => localErrs.push(e.message));
    await p.goto(url, { waitUntil: "load" });
    await p.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
    const out = await p.evaluate(() => {
      const doc = document.documentElement;
      const wide = Array.from(document.querySelectorAll("#dv2-heat *")).filter((n) => {
        const b = n.getBoundingClientRect();
        return b.width > 0 && (b.right > doc.clientWidth + 1 || b.left < -1);
      }).map((n) => String(n.className) || n.tagName);
      const tiles = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile]"));
      const rows = new Set(tiles.map((t) => Math.round(t.getBoundingClientRect().top))).size;
      return { overflow: doc.scrollWidth > doc.clientWidth + 1, offenders: wide.slice(0, 4),
        tiles: tiles.length, rows: rows,
        minTile: tiles.length ? Math.round(Math.min.apply(null, tiles.map((t) => t.getBoundingClientRect().width))) : null };
    });
    await c.close();
    return { out: out, errs: localErrs };
  }
  for (const vp of [[1440, 900], [1024, 768], [420, 900]]) {
    const probe = await layoutProbe(vp[0], vp[1]);
    ok(probe.out.overflow === false && probe.out.offenders.length === 0 &&
      probe.out.tiles === declaredSubCount && probe.out.minTile >= 168 && probe.errs.length === 0,
      "at " + vp[0] + "px the flat tiles reflow without horizontal overflow (min tile " + probe.out.minTile +
      "px, " + probe.out.rows + " row(s), " + probe.out.tiles + " tiles, " + probe.errs.length + " page errors)");
  }

  /* reduced motion parity */
  const rmCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
  const rmPage = await rmCtx.newPage();
  const rmErrs = [];
  rmPage.on("pageerror", (e) => rmErrs.push(e.message));
  await rmPage.goto(url, { waitUntil: "load" });
  await rmPage.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
  const rm = await rmPage.evaluate(() => {
    const t = document.querySelector("#dv2-heat [data-dv2-tile]");
    const m = t.querySelector("[data-dv2-tile-select]");
    m.click();
    const cs = getComputedStyle(m);
    const trans = cs.transitionDuration;
    return { aria: m.getAttribute("aria-selected"), outline: cs.outlineStyle !== "none" ? parseFloat(cs.outlineWidth) : 0,
      label: t.querySelector(".dv2-heat-tile-selected").hidden === false,
      transition: trans, band: /band \d+ of \d+/i.test(t.innerText) };
  });
  ok(rm.aria === "true" && rm.outline >= 2 && rm.label && rm.band,
    "reduced motion keeps the persistent outline, the label and the printed band (animation removed, state kept) (" +
    JSON.stringify(rm) + ")");
  ok(rm.transition === "0s" || rm.transition === "0s, 0s", "reduced motion removes the movement budget (" + rm.transition + ")");
  ok(rmErrs.length === 0, "the reduced-motion pass raises zero page errors (" + rmErrs.length + ")");
  await rmCtx.close();

  ok(errs.length === 0, "the heat hero interactions raised zero page errors (" + errs.length +
    (errs.length ? ": " + errs[0] : "") + ")");
  await ctx.close();
  await browser.close();
  return finish();
}

function finish() {
  section("SUMMARY");
  console.log("test_theme_heat (HEAT_FLAT_HERO): " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
