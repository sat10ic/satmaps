"use strict";
// S-51 fixture suite: source alternative coverage, multi-timeframe checklist,
// missing-intraday and discretion refusal fixtures, plan-surface guardrails.
// Node-only; no browser. Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const api = require("../ui/js/setup_explanations.js");
const { buildSetupExplanation } = api;

// --- full model on a labelled fixture row -----------------------------------
const model = buildSetupExplanation({ setups: ["IPO_BREAKOUT", "MA_PULLBACK", "RETEST_SHORT"] }, "2026-10-01");
assert.equal(model.status, "Not evaluated");
assert.equal(model.registryVersion, "s51-entry-timeframes-v1.0");

// stages: five, exact order, attributed copy
assert.deepEqual(model.stages.map((s) => s.id), ["context", "setup", "trigger", "entry", "invalidation"]);
model.stages.forEach((s) => {
  assert.ok(s.definition.length > 10, s.id + " definition");
  assert.ok(/^(S1-|NOL-)/.test(s.source), s.id + " carries a source ref");
  assert.ok(s.checks.length > 10, s.id + " check line");
});
assert.match(model.stages[2].checks, /left-side-high breakout, low or mid cheat, right-side tight area, inside bar or mini coil, expansion-bar reversal, PDH or ORB refinement/);
assert.match(model.stages[2].checks, /does not choose one/);
assert.match(model.stages[4].checks, /Is the stop structural\?/);

// alternatives: all eight source alternatives, each attributed and not selected
assert.deepEqual(model.alternatives.map((a) => a.id),
  ["left-side-high", "low-cheat", "mid-cheat", "right-side-tight-area", "inside-bar-mini-coil", "expansion-reversal", "pdh", "orb"]);
model.alternatives.forEach((a) => {
  assert.equal(a.standing, "Source alternative - not selected here.", a.id + " standing");
  assert.ok(a.source.length > 3, a.id + " attribution");
  assert.ok(a.detail.length > 30, a.id + " detail");
});
assert.match(model.alternatives[5].detail, /not automatically an entry/);
assert.match(model.alternatives[4].detail, /mini coil or opening-range trigger/);
assert.match(model.alternatives[0].detail, /first five weeks/);
assert.match(model.alternatives[1].detail, /4\.5%/);

// timeframe checklist: daily available; intraday = Data needed, never synthesized
const tf = model.timeframes;
assert.deepEqual(tf.rows.map((r) => r.id), ["daily", "75-minute", "15-minute"]);
assert.equal(tf.rows[0].standing, "Available - this screen's data is end-of-day.");
assert.equal(tf.rows[1].standing, "Data needed");
assert.equal(tf.rows[2].standing, "Data needed");
assert.equal(tf.status, "Data needed");
assert.match(tf.reason, /never creates 75-minute or 15-minute candles from daily bars or sampled quotes/);
assert.ok(tf.notes.some((n) => /not the daily\/weekly position map/.test(n)), "hierarchy separated from the position map");

// refusal fixture A: a row WITH daily candles still refuses intraday
const withDaily = buildSetupExplanation({ setups: ["MA_PULLBACK"], candles: [{ date: "2026-10-01", c: 659.55 }], hist: 5 }, "2026-10-01");
assert.equal(withDaily.timeframes.status, "Data needed");
assert.match(withDaily.timeframes.reason, /never creates 75-minute or 15-minute candles from daily bars or sampled quotes/);

// refusal fixture B: a row that CLAIMS intraday candles still refuses (no admission path exists)
const claimsIntraday = buildSetupExplanation({ setups: ["MA_PULLBACK"], intradayCandles: [{ date: "2026-10-01" }], admittedIntraday: true }, "2026-10-01");
assert.equal(claimsIntraday.timeframes.status, "Data needed");

// invalidation: structural + gaps + slippage + failure; widths are examples, not defaults
const inv = model.invalidation.map((b) => b.text).join(" ");
assert.match(inv, /structural invalidation and entry type/);
assert.match(inv, /Gaps can skip a stop/);
assert.match(inv, /slippage as an explicit reason/);
assert.match(inv, /Failure is still possible/);
assert.match(inv, /not defaults/);

// conflicts: exactly the three kept-separate conflicts
assert.deepEqual(model.conflicts.map((c) => c.id), ["breakout-volume", "stop-distance", "earnings-risk"]);

// no new rule/field surface: no stop/size/order/signal fields, no recommendation language
const flat = JSON.stringify(model);
assert.ok(!/"(stopPct|stopPercent|size|quantity|qty|orderType|signal|recommendation)"\s*:/.test(flat), "no stop/size/order/signal fields");
assert.ok(!/we recommend|recommended for you|best choice|guaranteed/.test(flat), "no recommendation language");
assert.match(flat, /scenario planning, not prediction certainty/);

// discretion fixtures: below-15-minutes stays advanced advice; expansion needs discretion
assert.match(flat, /advanced and can increase stop-outs/);
assert.match(flat, /decision point/);

// unsupported/absent labels: same S-42 behavior, stage copy still present
const unsupported = buildSetupExplanation({ setups: ["MA_RECLAIM", "UNKNOWN_TAG"] }, null);
assert.equal(unsupported.items.length, 0);
assert.equal(unsupported.stages.length, 5);
assert.equal(unsupported.alternatives.length, 8);

// S-42 regression: concept items still behave unchanged
const regression = buildSetupExplanation({ setups: ["IPO_BREAKOUT"] }, "2026-10-01");
assert.deepEqual(regression.items.map((i) => i.id), ["breakout"]);
assert.equal(regression.status, "Not evaluated");

// manifest cross-check: sourceUnits equals the S-51 ownership set exactly
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "design", "data", "ipo_manual_coverage_manifest.json"), "utf8"));
const own = manifest.entries.filter((e) => (e.mapping || {}).owning_node === "S-51").map((e) => e.uid).sort();
assert.deepEqual([...api.sourceUnits].sort(), own, "sourceUnits equals the manifest S-51 ownership set");

// every source ref token must be an S-51 owned unit (S3 cites are cross-node explained copy)
const refs = [];
for (const s of model.stages) { refs.push(s.source); for (const n of s.notes) refs.push(n.source); }
for (const a of model.alternatives) refs.push(a.source);
for (const b of model.invalidation) refs.push(b.source);
for (const c of model.conflicts) refs.push(c.source);
const unitSet = new Set(api.sourceUnits);
const tokenRe = /\b(S[1-5]-[A-Z0-9-]+|NOL-[A-Z0-9-]+)\b/g;
let verified = 0;
for (const ref of refs) {
  for (const token of ref.match(tokenRe) || []) {
    if (/^S3-/.test(token)) continue;
    assert.ok(unitSet.has(token), "source ref " + token + " is an S-51 owned unit");
    verified++;
  }
}
assert.ok(verified >= 25, "unit references verified (" + verified + ")");

// wiring: shell hosts, painter, css, builder embedding
const read = (name) => fs.readFileSync(path.join(__dirname, "..", name), "utf8");
const shell = read("ui/html/shell.html");
const app = read("ui/js/app.js");
const css = read("ui/css/app.css");
const builder = read("build_theme_matrix.py");
for (const id of ["d-setup-explain-stages", "d-setup-explain-alternatives", "d-setup-explain-timeframes", "d-setup-explain-invalidation", "d-setup-explain-conflicts"]) {
  assert.ok(shell.includes('id="' + id + '"'), "shell host " + id);
}
assert.match(app, /const stagesHost = document\.getElementById\("d-setup-explain-stages"\)/);
assert.match(app, /const timeframesHost = document\.getElementById\("d-setup-explain-timeframes"\)/);
assert.match(css, /\.setup-explain-subhead/);
assert.match(builder, /ui' \/ 'js' \/ 'setup_explanations\.js/);

// painter must never touch plan/level/size surfaces
const paintFn = app.match(/function paintSetupExplanation[\s\S]*?\n}\n/);
assert.ok(paintFn, "painter function found");
assert.ok(!/d-plan-|computeLevels|levels\.js/.test(paintFn[0]), "painter does not touch plan/level surfaces");

console.log("S-51 entry/timeframe fixtures: all cases passed (" + verified + " unit refs verified)");
