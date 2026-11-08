"use strict";
/**
 * test_v2_payload_parity.cjs - the v2 adapters preserve payload/null/provenance semantics.
 * (SPEC 2 Evidence/ranking bindings + section 6 metric schema + section 5 heat/scale rules;
 * build-graph node PRESENTATION_ADAPTER acceptance 5.)
 *
 * Must FAIL when the adapters change payload semantics: a value is zero-filled, smoothed,
 * rounded or derived; a null loses its source-specific reason; provenance/version/as-of is
 * replaced by a fabricated one; a colour-scale domain is computed instead of declared;
 * a coverage denominator becomes 0; or the payload stores are mutated by reading them.
 *
 *   node design/desk_v2/tests/test_v2_payload_parity.cjs < /dev/null
 */
const path = require("path");
const fs = require("fs");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const Payload = require(path.join(V2, "adapters", "payload_adapter.js"));
const Domain = require(path.join(V2, "adapters", "domain_adapter.js"));

const SECTION6_KEYS = ["key", "label", "value", "unit", "formula", "window", "asOf", "source",
  "provenance", "availability", "reason", "cohort", "version"];
const AVAILABILITY = ["available", "missing", "empty", "build-degraded", "unavailable-policy"];

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function eq(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
/* independent read of a dotted payload path - the test never trusts the adapter's own accessor */
function rawAt(obj, dotted) {
  return dotted.split(".").reduce((o, k) => (o === null || o === undefined ? undefined : o[k]), obj);
}

function loadStores() {
  const scope = {};
  ["rts_data.js", "rts_metrics.js", "rts_histories.js", "rts_ohlc.js", "rts_events.js"].forEach((f) => {
    const src = fs.readFileSync(path.join(SATMAPS, "design", "prototype", f), "utf8");
    new Function("window", src + "\nreturn window;")(scope);
  });
  return scope;
}
const stores = loadStores();
const storesBefore = JSON.stringify(stores).length;
const snapshot = Payload.readStores(stores);

/* ------------------------------------------------------------------ 1. store reading */
section("1. PAYLOAD STORES ARE READ AS DATA (declared provenance, no transformation)");
ok(snapshot.records.length === 5, "all five audited payload stores are read (" + snapshot.records.length + "/5)");
ok(snapshot.records.every((r) => r.present === true), "each record reports present=true");
ok(snapshot.records.every((r) => typeof r.attribution_id === "string" && r.attribution_id.length > 8),
  "each record carries the payload's own attribution id");
ok(snapshot.records.filter((r) => r.global === "RTS")[0].attribution_id === stores.RTS.attribution_id,
  "rts_data attribution id is passed through verbatim (" + stores.RTS.attribution_id + ")");
ok(snapshot.records.filter((r) => r.global === "RTS_EVENTS")[0].asof === stores.RTS_EVENTS.asof,
  "rts_events as-of session is passed through verbatim (" + stores.RTS_EVENTS.asof + ")");
const empty = Payload.readStores({});
ok(empty.records.every((r) => r.present === false) &&
  Payload.unitMetricVMs(empty, "BAFNAPH").every((vm) => vm.value === null &&
    vm.availability === "unavailable-policy" && typeof vm.reason === "string" && vm.reason.length > 0),
  "with no payload loaded every metric is unavailable-policy with a named reason (never a fabricated value)");

/* ------------------------------------------------------------------ 2. section 6 shape */
section("2. METRIC VIEW MODELS HAVE EXACTLY THE SECTION 6 SHAPE");
ok(eq(Payload.SECTION6_KEYS, SECTION6_KEYS), "the adapter declares the thirteen section-6 keys");
ok(Payload.METRICS.length >= 8, "the declared metric registry covers " + Payload.METRICS.length + " payload-declared metrics");
const sample = Payload.unitMetricVMs(snapshot, "MENONBE");
ok(sample.length === Payload.METRICS.length, "every registry metric yields a view model for a present symbol (" + sample.length + ")");
const shapeBad = sample.filter((vm) => !eq(Object.keys(vm).sort(), SECTION6_KEYS.slice().sort()));
ok(shapeBad.length === 0, "every view model has exactly the section-6 key set (" + (shapeBad.length ? JSON.stringify(Object.keys(shapeBad[0])) : "clean") + ")");
const cohortBad = sample.filter((vm) => !vm.cohort ||
  !eq(Object.keys(vm.cohort).sort(), ["basis", "coverage", "eligible", "total"]) ||
  Object.keys(vm.cohort).some((k) => typeof vm.cohort[k] !== "string" && typeof vm.cohort[k] !== "number" && vm.cohort[k] !== null));
ok(cohortBad.length === 0, "every cohort block is {eligible,total,coverage,basis} with nullable numbers/basis");

/* ------------------------------------------------------------------ 3. value parity */
section("3. VALUE PARITY ACROSS EVERY DECLARED METRIC AND EVERY UNIT");
const unitMetrics = Payload.METRICS.filter((m) => m.kind === "unit");
let comparisons = 0, mismatches = [], nulls = 0, nullBad = [];
stores.RTS.units.forEach((u) => {
  const vms = Payload.unitMetricVMs(snapshot, u.symbol);
  vms.forEach((vm) => {
    const def = Payload.METRICS.filter((m) => m.key === vm.key)[0];
    const raw = rawAt(u, def.field);
    comparisons++;
    if (vm.value !== raw) mismatches.push(u.symbol + "." + vm.key + " raw=" + JSON.stringify(raw) + " vm=" + JSON.stringify(vm.value));
    if (raw === null || raw === undefined) {
      nulls++;
      if (vm.value !== null || typeof vm.reason !== "string" || !vm.reason.length) {
        nullBad.push(u.symbol + "." + vm.key + " value=" + JSON.stringify(vm.value) + " reason=" + JSON.stringify(vm.reason));
      }
      if (vm.availability !== "missing") nullBad.push(u.symbol + "." + vm.key + " availability=" + vm.availability);
    }
  });
});
ok(comparisons === stores.RTS.units.length * unitMetrics.length && mismatches.length === 0,
  "value parity holds for " + comparisons + " unit metric view models (" + (mismatches.slice(0, 3).join("; ") || "no change, no derivation") + ")");
ok(nullBad.length === 0, "every null stays null with a non-empty reason and availability 'missing' (" +
  nulls + " null values, " + (nullBad.slice(0, 3).join("; ") || "clean") + ")");
const zeroFill = sample.filter((vm) => vm.value === 0 || vm.value === "").length;
ok(zeroFill === 0, "no metric is zero-filled or empty-string filled (" + zeroFill + ")");

/* ------------------------------------------------------------------ 4. provenance/version/as-of parity */
section("4. PROVENANCE, VERSION, AS-OF, SOURCE ARE PASSED THROUGH (never fabricated)");
const menonbe = stores.RTS.units.filter((u) => u.symbol === "MENONBE")[0];
const provBad = Payload.unitMetricVMs(snapshot, "MENONBE").filter((vm) => {
  const def = Payload.METRICS.filter((m) => m.key === vm.key)[0];
  if (!def.provenancePath) return vm.provenance !== null;
  return vm.provenance !== menonbe[def.provenancePath.split(".")[0]][def.provenancePath.split(".")[1]];
});
ok(provBad.length === 0, "provenance tokens are the payload's own ('real'/'derived'/'fixture'/'calibrated') for all " +
  Payload.unitMetricVMs(snapshot, "MENONBE").length + " view models");
ok(sample.every((vm) => vm.asOf === stores.RTS.session), "as-of is the payload session (" + stores.RTS.session + ")");
ok(sample.every((vm) => vm.version === stores.RTS.schema_version), "version is the payload schema version (" + stores.RTS.schema_version + ")");
ok(sample.every((vm) => vm.source.indexOf("rts_data:") === 0 && vm.source.indexOf(vm.key) !== -1),
  "source names the declaring store field path (" + sample[0].source + ")");
const formulas = sample.map((vm) => vm.formula).filter((f) => f !== null);
const declaredFormulaCount = Payload.METRICS.filter((m) => m.formulaPath).length;
ok(formulas.length === declaredFormulaCount && formulas.length > 0 &&
  formulas.every((f) => Object.keys(stores.RTS.proxy_formulas).some((k) => stores.RTS.proxy_formulas[k] === f)),
  "the only non-null formulas are the " + declaredFormulaCount + " the payload declares in proxy_formulas");
const undeclaredFormula = sample.filter((vm) => vm.formula === null);
ok(undeclaredFormula.every((vm) => typeof vm.reason === "string" && /formula/.test(vm.reason)),
  "where the payload declares no formula the vm carries null and says so in reason (" + undeclaredFormula.length + " metrics)");
const rmv = Payload.storeMetricVMs(snapshot, "MENONBE").filter((vm) => vm.key === "rmv")[0];
ok(rmv && typeof rmv.window === "string" && rmv.window.indexOf(String(stores.RTS_METRICS.rmvWindow.sessions)) !== -1 &&
  rmv.window.indexOf(stores.RTS_METRICS.rmvWindow.first) !== -1 && rmv.window.indexOf(stores.RTS_METRICS.rmvWindow.last) !== -1,
  "the rmv window is assembled from the payload's declared rmvWindow only: " + (rmv ? rmv.window : "missing"));
const noDeclaredWindow = sample.filter((vm) => vm.window === null);
ok(noDeclaredWindow.length === sample.length,
  "no view model invents a window where the payload declares none (" + noDeclaredWindow.length + "/" + sample.length + ")");
const availSet = Array.from(new Set(sample.concat(Payload.storeMetricVMs(snapshot, "MENONBE")).map((vm) => vm.availability)));
ok(availSet.every((a) => AVAILABILITY.indexOf(a) !== -1), "every availability value is from the declared state vocabulary (" + availSet.join(",") + ")");

/* ------------------------------------------------------------------ 5. cohort / coverage semantics */
section("5. COHORT AND COVERAGE STAY DECLARED (coverage null, never 0)");
ok(sample.every((vm) => vm.cohort.coverage === null),
  "coverage is null because the payload declares no per-metric denominator (never 0)");
ok(sample.every((vm) => vm.cohort.total === stores.RTS.universe.symbols_in_cohort),
  "the source cohort total is the payload declaration (" + stores.RTS.universe.symbols_in_cohort + ")");
ok(sample.every((vm) => vm.cohort.basis === stores.RTS.universe.basis),
  "the cohort basis is the payload's universe basis string");
const theme = Domain.themeRecord(snapshot, "auto-components");
ok(theme.cohort.eligible === null && theme.cohort.total === null && theme.cohort.coverage === null &&
  theme.cohort.basis === "source-default",
  "a theme cohort reports null eligible/total/coverage rather than a computed count");

/* ------------------------------------------------------------------ 6. absence reasons are the source's own */
section("6. ABSENCE IS REPORTED WITH THE SOURCE'S OWN REASON");
const declared = stores.RTS_EVENTS.unavailable.filter((u) => u.symbol === "MENONBE" && u.field === "ep.post_earnings_gap_pct")[0];
const looked = Payload.declaredAbsenceReason(snapshot, "MENONBE", "ep.post_earnings_gap_pct");
ok(declared && looked === declared.reason,
  "a declared per-field absence reason is returned verbatim: " + looked);
const missingSymbol = Payload.unitMetricVMs(snapshot, "NO_SUCH_SYMBOL");
ok(missingSymbol.every((vm) => vm.value === null && vm.availability === "empty" &&
  /NO_SUCH_SYMBOL/.test(vm.reason)),
  "'empty' is reported when the store carries no record for the entity, naming it (" + missingSymbol[0].reason + ")");
const missingStore = Payload.unitMetricVMs(Payload.readStores({ RTS: null }), "MENONBE");
ok(missingStore.every((vm) => vm.availability === "unavailable-policy" && vm.value === null),
  "an absent store yields unavailable-policy, never a nearest-session substitute");

/* ------------------------------------------------------------------ 7. stores are read-only */
section("7. READING THE PAYLOAD DOES NOT MUTATE IT");
ok(JSON.stringify(stores).length === storesBefore,
  "the payload globals are byte-identical after every adapter read (" + storesBefore + " chars)");
const reread = Payload.unitMetricVMs(snapshot, "MENONBE").filter((vm) => vm.key === "rs63_pp")[0];
ok(reread.value === menonbe.rs63_pp,
  "a second read returns the same payload value (" + JSON.stringify(reread.value) + " === " + JSON.stringify(menonbe.rs63_pp) + ")");

/* ------------------------------------------------------------------ 8. domain pass-through */
section("8. DOMAIN CONTRACTS PASS PAYLOAD FIELDS THROUGH (no formula invention)");
const raw = stores.RTS.territories.filter((t) => t.id === "auto-components")[0];
ok(eq(theme.members, raw.members) && theme.membersDeclared === raw.member_count,
  "theme members and the declared member count are passed through verbatim (" + theme.membersDeclared + " members)");
ok(eq(theme.provenance, raw.provenance) && eq(theme.formula, raw.formula),
  "the theme provenance map and formula strings are passed through verbatim");
ok(theme.colourScale.metricKey === "rs63_pp" && eq(theme.colourScale.domain, [null, null]) &&
  theme.colourScale.availability === "unavailable-policy" &&
  theme.colourScale.reason === "scale unavailable: metadata missing",
  "colour-scale domain is NOT computed: declared-missing renders '" + theme.colourScale.reason + "'");
ok(sample.every((vm) => vm.cohort.basis !== theme.colourScale.cohortBasis || theme.colourScale.cohortBasis === "source-default"),
  "the colour scale names its cohort basis (source-default) and never rescales silently");
const unit = Domain.unitRecord(snapshot, "MENONBE");
ok(unit.symbol === "MENONBE" && unit.industry === menonbe.industry &&
  eq(unit.pillars, menonbe.pillars) && unit.fogged === menonbe.fogged,
  "the unit record passes declared identity/industry/pillars through verbatim");
const rail = Domain.evidenceRail(unit);
ok(rail.for.length + rail.against.length + rail.unknown.length === menonbe.pillars.length &&
  ["for", "against", "unknown"].every((k) => Array.isArray(rail[k])),
  "the evidence rail classifies payload-declared pillars into for/against/unknown without dropping any (" +
  [rail.for.length, rail.against.length, rail.unknown.length].join("/") + ")");
ok(rail.unknown.some((p) => p.state === "unavailable"),
  "policy-unavailable pillars land in the unknown rail (risk stays visibly unavailable)");
const strip = Domain.sourceStrip(snapshot);
ok(strip.basis === stores.RTS.universe.basis && strip.disclosure === stores.RTS.source_disclosure &&
  strip.session === stores.RTS.session && strip.metricVersion === stores.RTS.schema_version,
  "the source strip carries the declared basis/session/metric version and the non-PIT disclosure verbatim");
ok(/THIS IS NOT A POINT-IN-TIME UNIVERSE/.test(strip.disclosure),
  "the non-PIT disclosure is not softened or removed");
ok(Domain.PORTED_HELPERS.length === 0,
  "no legacy helper was ported into the domain adapter (documented port list is empty)");

section("SUMMARY");
console.log("test_v2_payload_parity: " + pass + " PASSED, " + fail + " FAILED");
if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
process.exit(fail ? 1 : 0);
