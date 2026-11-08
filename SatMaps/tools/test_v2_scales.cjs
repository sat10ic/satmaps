#!/usr/bin/env node
"use strict";
/**
 * tools/test_v2_scales.cjs - independent verifier for design/data/v2_colour_scales.json
 * (frozen contract: design/desk_v2/INTERFACES.md section 4).
 *
 * Independence: this file NEVER requires the builder. It re-reads the same frozen stores through
 * its own parse path (a `new Function("window", src)` sandbox, as the v1 payload-parity test does)
 * and recomputes every domain with its own sort/scan reduction, then cross-checks the artifact.
 * The builder slices `window.X = {...};` and JSON.parses it - two different implementations.
 *
 * Must FAIL when: a metric entry loses domain/unit/source/window/cohortBasis/direction/version and
 * carries no reason; a domain drifts from the stores; a domain endpoint is not an exact store
 * value (invented number); a hand-checked unit is no longer the extreme; the artifact mixes
 * sessions; cohortBasis/cohortDisclosure stop matching the payload verbatim; the palette is not
 * monotone light->dark; the artifact is not a byte-identical rebuild; or the builder imports
 * design/desk_v2/**.
 *
 *   node tools/test_v2_scales.cjs < /dev/null
 */
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const SATMAPS = path.resolve(__dirname, "..");
const ARTIFACT_PATH = path.join(SATMAPS, "design", "data", "v2_colour_scales.json");
const BUILDER_PATH = path.join(SATMAPS, "tools", "build_desk_v2_scales.cjs");
const PROTOTYPE = path.join(SATMAPS, "design", "prototype");

const ENTRY_KEYS = ["domain", "unit", "source", "window", "cohortBasis", "direction", "version"];
const DISPLAY_KEYS = ["displayDecimals"];
const DIRECTIONS = ["higher-darker", "lower-darker"];
const EXPECTED_METRICS = ["rs63_pp", "rvol20", "rmv", "coverage",
  "delta5_median_rs63_pp", "delta5_breadth", "event_count", "observed_value_concentration"];
/* THEME_HEAT_SEMANTICS: the reducer lenses were regenerated when ANALYTICS_REDUCERS landed.
   delta5_median_rs63_pp is now a DECLARED range computed from the frozen pack's matched per-name
   changes; the other three cannot be fed by this pack at all, so they keep a null domain with a
   schema-blocked reason. The old "reducers node not yet landed" placeholder must be gone. */
const OBSOLETE_REASON = "reducers node not yet landed; regenerate via this tool";
const SCHEMA_BLOCKED_METRICS = ["delta5_breadth", "event_count", "observed_value_concentration"];
const DELTA_METRIC = "delta5_median_rs63_pp";
const DELTA_DECIMALS = 2;

/* Hand-checked identities (read from the payload below, not hardcoded magnitudes):
   IL&FSENGG / VIJIFIN are the rs63_pp extremes, TBZ / VIJIFIN the rvol20 extremes. */
const RS_EXTREME_UNITS = ["IL&FSENGG", "VIJIFIN"];
const RV_EXTREME_UNITS = ["TBZ", "VIJIFIN"];

let pass = 0;
let fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass += 1; }
  else { console.error("  [FAIL] " + msg); fail += 1; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function eq(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
function isNum(v) { return typeof v === "number" && Number.isFinite(v); }

/* ---------------------------------------------------------------- independent store reads */

function loadStores() {
  const scope = {};
  ["rts_data.js", "rts_metrics.js", "rts_histories.js"].forEach((f) => {
    const src = fs.readFileSync(path.join(PROTOTYPE, f), "utf8");
    new Function("window", src + "\nreturn window;")(scope);
  });
  return scope;
}

/* Own reduction: collect, then sort and take the ends (no Math.min/max scan as the builder uses). */
function sortedEnds(values) {
  if (values.length === 0) return null;
  const s = values.slice().sort((a, b) => a - b);
  return [s[0], s[s.length - 1]];
}

/* ---------------------------------------------------------------- fixtures */

const stores = loadStores();
const RTS = stores.RTS;
const METRICS = stores.RTS_METRICS;
const HISTORIES = stores.RTS_HISTORIES;

const rawText = fs.readFileSync(ARTIFACT_PATH, "utf8");
let artifact = null;
try { artifact = JSON.parse(rawText); } catch (e) { /* reported below */ }

console.log("test_v2_scales.cjs - colour-scale artifact verifier");
console.log("artifact " + path.relative(SATMAPS, ARTIFACT_PATH) + " (" + Buffer.byteLength(rawText, "utf8") + " bytes)");

/* ---------------------------------------------------------------- 1. shape */
section("1. ARTIFACT SHAPE AND VERSIONING (section 4)");
ok(artifact !== null, "the artifact parses as JSON");
if (artifact === null) {
  console.error("\nFAILED: " + fail + " check(s); " + (failures.join(" | ")));
  process.exit(1);
}
const M = artifact.metrics || {};
["attribution_id", "version", "paletteVersion", "asOf", "cohortBasis", "palette", "metrics"]
  .forEach((k) => ok(Object.prototype.hasOwnProperty.call(artifact, k), "top-level key present: " + k));
ok(artifact.version === "1.0.0", "version is 1.0.0 (" + artifact.version + ")");
ok(artifact.paletteVersion === "dv2-seq-1", "paletteVersion is dv2-seq-1 (" + artifact.paletteVersion + ")");
ok(artifact.palette && artifact.palette.id === artifact.paletteVersion,
  "palette.id matches paletteVersion (one palette per palette version)");
ok(artifact.asOf === RTS.session, "asOf equals the payload session (" + artifact.asOf + " === " + RTS.session + ")");
ok(METRICS.asof === artifact.asOf,
  "both stores agree on the session: RTS_METRICS.asof " + METRICS.asof + " === asOf " + artifact.asOf);
ok(!/\d{4}-\d{2}-\d{2}/.test(artifact.version),
  "the artifact version is semantic, not a session date (" + artifact.version + ")");

/* ---------------------------------------------------------------- 2. cohort basis verbatim */
section("2. COHORT BASIS IS THE PAYLOAD'S OWN TEXT, VERBATIM");
ok(artifact.cohortBasis === RTS.universe.basis,
  "cohortBasis is universe.basis verbatim (" + JSON.stringify(artifact.cohortBasis) + ")");
ok(artifact.cohortDisclosure === RTS.source_disclosure,
  "cohortDisclosure is source_disclosure verbatim (" + artifact.cohortDisclosure.length + " chars)");
ok(artifact.cohort && artifact.cohort.symbols_in_cohort === RTS.universe.symbols_in_cohort &&
  artifact.cohort.symbols_excluded === RTS.universe.symbols_excluded &&
  artifact.cohort.industries_covered === RTS.universe.industries_covered &&
  artifact.cohort.industries_excluded === RTS.universe.industries_excluded,
  "cohort counts are pass-through (" + RTS.universe.symbols_in_cohort + " of " +
  (RTS.universe.symbols_in_cohort + RTS.universe.symbols_excluded) + " symbols, " +
  RTS.universe.industries_covered + " of " +
  (RTS.universe.industries_covered + RTS.universe.industries_excluded) + " industries)");

/* ---------------------------------------------------------------- 3. entry completeness */
section("3. EVERY METRIC ENTRY CARRIES METADATA OR A DECLARED REASON");
ok(eq(Object.keys(M).slice().sort(), EXPECTED_METRICS.slice().sort()),
  "the artifact declares exactly the 8 contract lenses (" + Object.keys(M).sort().join(", ") + ")");
Object.keys(M).forEach((key) => {
  const e = M[key];
  const hasReason = typeof e.reason === "string" && e.reason.length > 0;
  const complete = ENTRY_KEYS.every((k) => Object.prototype.hasOwnProperty.call(e, k));
  ok(complete, key + ": declares all of " + ENTRY_KEYS.join("/"));
  ok(complete || hasReason, key + ": complete metadata OR a declared reason");
  ok(hasReason || e.domain !== null, key + ": has a domain when no reason is declared");
  ok(e.cohortBasis === artifact.cohortBasis, key + ": cohortBasis matches the artifact line");
  ok(e.version === artifact.version, key + ": version matches the artifact version");
  ok(DISPLAY_KEYS.every((k) => Object.prototype.hasOwnProperty.call(e, k)) &&
    (e.displayDecimals === null || (typeof e.displayDecimals === "number" && e.displayDecimals >= 0 && e.displayDecimals <= 8)),
    key + ": declares its display precision (displayDecimals " + JSON.stringify(e.displayDecimals) + "; null = verbatim)");
  if (hasReason) {
    ok(e.domain === null, key + ": a reason is only used where the domain is undeclared (domain null)");
    ok(e.direction === null || DIRECTIONS.indexOf(e.direction) >= 0, key + ": direction null or declared");
  } else {
    ok(Array.isArray(e.domain) && e.domain.length === 2 && e.domain.every(isNum),
      key + ": domain is a numeric [min,max] pair (" + JSON.stringify(e.domain) + ")");
    ok(e.domain[0] <= e.domain[1], key + ": domain min <= max");
    ok(typeof e.unit === "string" && typeof e.source === "string" && typeof e.window === "string",
      key + ": unit/source/window are declared strings");
    ok(DIRECTIONS.indexOf(e.direction) >= 0, key + ": direction is " + e.direction);
  }
});
ok(rawText.indexOf(OBSOLETE_REASON) < 0,
  "the obsolete 'reducers node not yet landed' placeholder is gone from the artifact");
ok(SCHEMA_BLOCKED_METRICS.every((k) => typeof M[k].reason === "string" && /^schema-blocked:/.test(M[k].reason) &&
  M[k].domain === null && M[k].unit === null && M[k].direction === null),
  "the three metrics the frozen pack cannot feed carry a DECLARED schema-blocked reason and no range (" +
  SCHEMA_BLOCKED_METRICS.map((k) => k + ": " + String(M[k].reason).slice(0, 34) + "…").join(" | ") + ")");
ok(SCHEMA_BLOCKED_METRICS.every((k) => /never (?:substituted|imputed|zero-filled|invented|inferred|computed|estimated|interpolated)/i.test(M[k].reason)),
  "every schema-blocked reason says what is NOT done instead (never a proxy, never a zero fill)");
ok(M[DELTA_METRIC].domain !== null && M[DELTA_METRIC].displayDecimals === DELTA_DECIMALS &&
  M[DELTA_METRIC].direction === "higher-darker" && M[DELTA_METRIC].unit === "percentile points (pp)",
  "the Change metric now declares a live range with its own display precision (" +
  JSON.stringify(M[DELTA_METRIC].domain) + ", prints to " + M[DELTA_METRIC].displayDecimals + " decimals)");
ok(M.rs63_pp.displayDecimals === null && M.rmv.displayDecimals === null && M.coverage.displayDecimals === null &&
  M[DELTA_METRIC].displayDecimals === DELTA_DECIMALS,
  "only the metric whose readings are exact store differences declares a precision; every store-carried reading prints verbatim");
ok(M.rs63_pp.direction === "higher-darker" && M.rvol20.direction === "higher-darker" &&
  M.rmv.direction === "lower-darker" && M.coverage.direction === "higher-darker",
  "directions: rs63_pp/rvol20/coverage higher-darker, rmv lower-darker (0 is tightest)");

/* ---------------------------------------------------------------- 4. domains recompute */
section("4. DOMAINS RECOMPUTE FROM THE FROZEN STORES (independent reduction)");
const rsValues = RTS.units.map((u) => u.rs63_pp).filter(isNum);
const rvValues = RTS.units.map((u) => u.rvol20).filter(isNum);
ok(rsValues.length === RTS.units.length && rvValues.length === RTS.units.length,
  "every cohort unit carries rs63_pp and rvol20 (no missing readings: " + rsValues.length + " units)");

const win = METRICS.rmvWindow;
ok(win && typeof win.first === "string" && typeof win.last === "string",
  "the metrics payload declares the RMV window (RTS_METRICS.rmvWindow " + (win && win.first) + ".." + (win && win.last) + ")");
const rmvValues = [];
const rmvMissing = [];
const rmvDates = new Set();
let rmvOutside = 0;
Object.keys(METRICS.symbols).sort().forEach((s) => {
  const byDate = METRICS.symbols[s].rmvByDate || {};
  Object.keys(byDate).forEach((d) => {
    const v = byDate[d].v;
    if (d < win.first || d > win.last) { if (isNum(v)) rmvOutside += 1; return; }
    rmvDates.add(d);
    if (isNum(v)) rmvValues.push(v);
    else rmvMissing.push(s + "@" + d);
  });
});
ok(rmvDates.size === win.sessions,
  "the declared window's " + win.sessions + " sessions are all present (" + rmvDates.size + ")");
ok(rmvMissing.length === 0,
  "the declared window carries " + rmvValues.length + " raw readings over " +
  Object.keys(METRICS.symbols).length + " symbols and " + rmvMissing.length + " missing");

/* raw, unsmoothed: the store's own as-of reading must equal the last in-window reading */
const rmvSmoothProbe = Object.keys(METRICS.symbols).sort().every((s) => {
  const last = METRICS.symbols[s].rmvByDate[win.last];
  const hist = HISTORIES.symbols[s];
  if (!last || !hist) return false;
  const idx = HISTORIES.dates.indexOf(win.last);
  return last.v === hist.rmv[idx];
});
ok(rmvSmoothProbe,
  "rmv is the raw store reading (RTS_METRICS.rmvByDate[asOf].v === RTS_HISTORIES.rmv[asOf] for every symbol)");

const recomputed = {
  rs63_pp: sortedEnds(rsValues),
  rvol20: sortedEnds(rvValues),
  rmv: sortedEnds(rmvValues),
  coverage: [0, 100]
};
["rs63_pp", "rvol20", "rmv", "coverage"].forEach((k) => {
  ok(eq(M[k].domain, recomputed[k]),
    k + " domain " + JSON.stringify(M[k].domain) + " === independent recompute " + JSON.stringify(recomputed[k]));
});
ok(eq(M.coverage.domain, [0, 100]) && M.coverage.unit === "%",
  "coverage is the fixed [0,100] with unit % (bounded ratio, not store-derived)");
ok(/bounded ratio/.test(M.coverage.window),
  "coverage declares in 'window' that it is a bounded ratio by definition");

/* observations must agree with the recomputed denominators */
ok(M.rs63_pp.observations && M.rs63_pp.observations.values === rsValues.length,
  "rs63_pp observation count matches the recompute (" + rsValues.length + ")");
ok(M.rvol20.observations && M.rvol20.observations.values === rvValues.length,
  "rvol20 observation count matches the recompute (" + rvValues.length + ")");
ok(M.rmv.observations && M.rmv.observations.values === rmvValues.length,
  "rmv observation count matches the recompute (" + rmvValues.length + ")");

/* ---------------------------------------------------------------- 5. no invented numbers */
section("5. NO INVENTED NUMBERS (traceability + hand-checked extremes)");
["rs63_pp", "rvol20", "rmv"].forEach((k) => {
  const pool = k === "rs63_pp" ? rsValues : (k === "rvol20" ? rvValues : rmvValues);
  M[k].domain.forEach((edge) => {
    ok(pool.indexOf(edge) >= 0, k + ": domain endpoint " + edge + " is an exact store value");
  });
  ok(pool.filter((v) => v === M[k].domain[0]).length >= 1 && pool.filter((v) => v === M[k].domain[1]).length >= 1,
    k + ": both endpoints occur in the store (min=" + M[k].domain[0] + ", max=" + M[k].domain[1] + ")");
});
const unitOf = (sym) => RTS.units.filter((u) => u.symbol === sym)[0];
const rsLo = unitOf(RS_EXTREME_UNITS[0]);
const rsHi = unitOf(RS_EXTREME_UNITS[1]);
const rvLo = unitOf(RV_EXTREME_UNITS[0]);
const rvHi = unitOf(RV_EXTREME_UNITS[1]);
ok(!!rsLo && !!rsHi && !!rvLo && !!rvHi, "the hand-checked units exist in the payload (" +
  RS_EXTREME_UNITS.join("/") + ", " + RV_EXTREME_UNITS.join("/") + ")");
ok(rsLo.rs63_pp === M.rs63_pp.domain[0] && rsHi.rs63_pp === M.rs63_pp.domain[1],
  "hand-checked rs63_pp: " + rsLo.symbol + "=" + rsLo.rs63_pp + " is the min, " + rsHi.symbol + "=" +
  rsHi.rs63_pp + " is the max");
ok(rvLo.rvol20 === M.rvol20.domain[0] && rvHi.rvol20 === M.rvol20.domain[1],
  "hand-checked rvol20: " + rvLo.symbol + "=" + rvLo.rvol20 + " is the min, " + rvHi.symbol + "=" +
  rvHi.rvol20 + " is the max");
ok(sortedEnds(rsValues)[0] === rsLo.rs63_pp && sortedEnds(rsValues)[1] === rsHi.rs63_pp,
  "no unit in the payload sits outside the hand-checked rs63_pp extremes");
ok(sortedEnds(rvValues)[0] === rvLo.rvol20 && sortedEnds(rvValues)[1] === rvHi.rvol20,
  "no unit in the payload sits outside the hand-checked rvol20 extremes");
const rmvMaxSym = Object.keys(METRICS.symbols).filter((s) =>
  Object.keys(METRICS.symbols[s].rmvByDate).some((d) =>
    METRICS.symbols[s].rmvByDate[d].v === M.rmv.domain[1] && d >= win.first && d <= win.last));
ok(rmvMaxSym.length >= 1, "the rmv maximum " + M.rmv.domain[1] + " traces to " + rmvMaxSym.join(","));
ok(rmvValues.indexOf(M.rmv.domain[0]) >= 0,
  "the rmv minimum " + M.rmv.domain[0] + " is an in-window reading (tightest = 0)");

/* ---------------------------------------------------------------- 5B. the regenerated Change range */
section("5B. THE CHANGE RANGE (delta5_median_rs63_pp) RECOMPUTES FROM THE FROZEN PACK");
const sessions = RTS.sessions;
ok(Array.isArray(sessions) && sessions.length >= 6,
  "the payload declares its session list, so the t-5 session is selectable (" +
  (Array.isArray(sessions) ? sessions.length : 0) + " declared sessions)");
const deltaPrior = Array.isArray(sessions) && sessions.length >= 6 ? sessions[sessions.length - 6] : null;
const roundTo = (v, d) => { const f = Math.pow(10, d); return Math.round(v * f) / f; };
const deltaValues = [];
const deltaRows = [];
RTS.units.forEach((u) => {
  const row = (Array.isArray(u.replay) ? u.replay : []).filter((r) => r.session === deltaPrior)[0] || null;
  const cur = isNum(u.rs63_pp) ? u.rs63_pp : null;
  const old = row && isNum(row.rs63_pp) ? row.rs63_pp : null;
  if (cur === null || old === null) return;
  deltaValues.push(roundTo(cur - old, DELTA_DECIMALS));
  deltaRows.push({ symbol: u.symbol, asOf: cur, prior: old, raw: cur - old });
});
ok(deltaPrior !== null && deltaPrior !== RTS.session && deltaValues.length > 0,
  "the matched per-name changes reduce over " + deltaValues.length + " of " + RTS.units.length +
  " declared names at " + deltaPrior + " vs " + RTS.session + " (own selection, replay rows matched by session label)");
ok(eq(M[DELTA_METRIC].domain, sortedEnds(deltaValues)),
  "the Change domain " + JSON.stringify(M[DELTA_METRIC].domain) + " === independent recompute " +
  JSON.stringify(sortedEnds(deltaValues)));
ok(M[DELTA_METRIC].observations && M[DELTA_METRIC].observations.values === deltaValues.length &&
  M[DELTA_METRIC].observations.missing === RTS.units.length - deltaValues.length &&
  M[DELTA_METRIC].observations.matched_at === deltaPrior,
  "the Change observations count what the recompute counts (" + M[DELTA_METRIC].observations.values + " matched, " +
  M[DELTA_METRIC].observations.missing + " unmatched, matched at " + M[DELTA_METRIC].observations.matched_at + ")");
["min", "max"].forEach((which) => {
  const trace = M[DELTA_METRIC].observations && M[DELTA_METRIC].observations.raw_endpoints
    ? M[DELTA_METRIC].observations.raw_endpoints[which] : null;
  const edge = which === "min" ? M[DELTA_METRIC].domain[0] : M[DELTA_METRIC].domain[1];
  const unit = trace ? unitOf(trace.symbol) : null;
  ok(!!trace && !!unit && trace.declared_value === edge && unit.rs63_pp === trace.as_of_reading &&
    roundTo(trace.as_of_reading - trace.prior_reading, DELTA_DECIMALS) === edge && isNum(trace.raw_difference),
    "the " + which + " endpoint " + edge + " traces to " + (trace ? trace.symbol : "?") + " (" +
    (trace ? trace.as_of_reading + " - " + trace.prior_reading + " = " + trace.raw_difference : "no trace") + ")");
});
ok(deltaValues.every((v) => v >= M[DELTA_METRIC].domain[0] && v <= M[DELTA_METRIC].domain[1]),
  "no declared name's matched change sits outside the declared Change range");
const declaredGroups = RTS.territories.concat(
  RTS.territories.map((t) => t.sub_territories || []).reduce((a, b) => a.concat(b), []));
const outsideGroups = declaredGroups.filter((g) => {
  const vals = (g.members || []).map((sym) => deltaRows.filter((r) => r.symbol === sym)[0])
    .filter(Boolean).map((r) => roundTo(r.asOf - r.prior, DELTA_DECIMALS)).sort((a, b) => a - b);
  if (!vals.length) return false;
  const median = vals[Math.floor(0.5 * vals.length)];
  return median < M[DELTA_METRIC].domain[0] || median > M[DELTA_METRIC].domain[1];
});
ok(outsideGroups.length === 0,
  "every declared group's median change lies inside the declared range, so no rendered reading ever needs a rescaled domain (" +
  declaredGroups.length + " declared groups checked)");
ok(/never re-normalised|never re-normalized/.test(M.rs63_pp.window) && /never re-normalised|never re-normalized/.test(M.rmv.window),
  "the per-name lenses now declare in their own window that the desk renders a group reading inside that extent (fixed scale, never re-normalised)");

/* ---------------------------------------------------------------- 6. palette */
section("6. PALETTE IS ONE MONOTONE LIGHT->DARK RAMP");
const stops = (artifact.palette && artifact.palette.stops) || [];
ok(stops.length === 6, "the ramp has 6 stops (" + stops.length + ")");
ok(stops.every((s) => typeof s === "string" && /^#[0-9a-f]{6}$/.test(s)),
  "every stop is a lowercase 6-digit hex (" + stops.join(" ") + ")");
ok(new Set(stops).size === stops.length, "no stop repeats");
function relLuminance(hex) {
  const c = [1, 3, 5].map((i) => parseInt(hex.substr(i, 2), 16) / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
const lums = stops.map(relLuminance);
ok(lums.every((v, i) => i === 0 || lums[i - 1] > v),
  "relative luminance strictly decreases light->dark (" + lums.map((v) => v.toFixed(4)).join(" > ") + ")");

/* ---------------------------------------------------------------- 7. determinism */
section("7. DETERMINISM (byte-identical rebuild, no wall-clock)");
const check = spawnSync(process.execPath, [BUILDER_PATH, "--check"], { encoding: "utf8" });
ok(check.status === 0, "node tools/build_desk_v2_scales.cjs --check exits 0 (byte-identical rebuild)");
if (check.status !== 0) console.error("    builder --check output: " + (check.stdout + check.stderr).trim());
const second = spawnSync(process.execPath, [BUILDER_PATH, "--check"], { encoding: "utf8" });
ok(second.status === 0 && second.stdout === check.stdout,
  "a second --check run prints identical output (no wall-clock in the build)");
const twice = spawnSync(process.execPath, [BUILDER_PATH, "--check"], { encoding: "utf8" });
ok(twice.stdout.indexOf("byte-identical") >= 0, "the builder reports 'byte-identical'");
ok(!/[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:/.test(rawText),
  "the artifact contains no ISO timestamp (no generated-at field)");
ok(!/"(generatedAt|generated_at|timestamp|buildTime|now)"/.test(rawText),
  "the artifact contains no wall-clock key");
ok(/\n$/.test(rawText) && rawText.indexOf("\r") < 0, "the artifact is LF-terminated with no CR bytes");

/* ---------------------------------------------------------------- 8. isolation */
section("8. ISOLATION FROM THE PRESENTATION SHELL (no desk_v2 import)");
/* comments cite the frozen interface on purpose; scan the CODE only, and build the needle at
   runtime so this scan can never match the verifier's own source text. */
function codeOnly(src) {
  return src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/[^\n]*/g, "");
}
function requireTargets(src) {
  const out = [];
  const re = /require\(\s*["']([^"']+)["']\s*\)/g;
  let m;
  while ((m = re.exec(src)) !== null) out.push(m[1]);
  return out.sort();
}
const BUILTINS = ["child_process", "crypto", "fs", "path"];
const SHELL_DIR = "design/" + "desk" + "_v2";
const builderSrc = fs.readFileSync(BUILDER_PATH, "utf8");
ok(codeOnly(builderSrc).indexOf(SHELL_DIR) < 0,
  "the builder's code (comments aside) never references " + SHELL_DIR + "/**");
ok(requireTargets(builderSrc).every((t) => BUILTINS.indexOf(t) >= 0),
  "the builder requires only node builtins (" + requireTargets(builderSrc).join(", ") + ")");
ok(codeOnly(fs.readFileSync(__filename, "utf8")).indexOf(SHELL_DIR) < 0,
  "the verifier's code never reaches into " + SHELL_DIR + "/** either");
ok(requireTargets(codeOnly(fs.readFileSync(__filename, "utf8"))).every((t) => BUILTINS.indexOf(t) >= 0),
  "the verifier requires only node builtins and never requires the builder");
ok(Object.keys(stores).sort().join(",") === "RTS,RTS_HISTORIES,RTS_METRICS",
  "the verifier loaded only the three frozen stores (" + Object.keys(stores).sort().join(", ") + ")");

/* ---------------------------------------------------------------- report */
console.log("\n" + (fail === 0 ? "PASS" : "FAIL") + " - " + pass + " passed, " + fail + " failed");
if (fail > 0) {
  console.error("failures:\n  - " + failures.join("\n  - "));
  process.exitCode = 1;
}
