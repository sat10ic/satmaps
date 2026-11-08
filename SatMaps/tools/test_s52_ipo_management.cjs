"use strict";
// S-52 fixture suite: management + setup-specific exits on the Plans/detail
// explanation model. Node-only, no browser.
//   · source/exception fixtures   (the attributed copy and its standing)
//   · hold-versus-pivot fixtures  (source HOLD vs S-43's undefined PIVOT)
//   · unknown event / liquidity / concentration checklist fixtures
//     (a missing measure reads Not evaluated; nothing becomes 0 or a verdict)
//   · guardrails: no stop/size/order/signal field, no recommendation language,
//     and every existing S-42/S-51 surface unchanged.
// Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const api = require("../ui/js/setup_explanations.js");
const { buildSetupExplanation, buildManagementGuide } = api;

const SESSION = "2026-10-01";
let checks = 0;
function check(label, fn) {
  checks += 1;
  try {
    fn();
    console.log("[PASS] " + label);
  } catch (err) {
    console.log("[FAIL] " + label + " :: " + err.message);
    process.exitCode = 1;
  }
}

// ---- 1. the full model on a labelled fixture row ------------------------------
const row = {
  setups: ["IPO_BREAKOUT", "MA_PULLBACK"],
  adtvCr: 4.25,
  circuitBand: "20%",
  circuit: "NONE",
  isT2T: false,
  hazards: [],
  volCaveat: false,
  epEvent: { filingSession: "2026-07-31", edLow: 191.1 }
};
const model = buildSetupExplanation(row, SESSION);
check("model keeps the S-42 detector standing", () => assert.equal(model.status, "Not evaluated"));
check("model keeps the S-51 registry version", () => assert.equal(model.registryVersion, "s51-entry-timeframes-v1.0"));
check("S-42 concepts unchanged", () => assert.deepEqual(model.items.map((i) => i.id), ["breakout", "pullback"]));
check("S-51 stages/alternatives/timeframes unchanged", () => {
  assert.deepEqual(model.stages.map((s) => s.id), ["context", "setup", "trigger", "entry", "invalidation"]);
  assert.equal(model.alternatives.length, 8);
  assert.equal(model.timeframes.status, "Data needed");
  assert.equal(model.invalidation.length, 5);
  assert.equal(model.conflicts.length, 3);
});

// ---- 2. the S-52 management block ---------------------------------------------
const mgmt = model.management;
check("management version is frozen", () => assert.equal(mgmt.version, "s52-management-exits-v1.0"));
check("management standing is Not evaluated", () => assert.equal(mgmt.status, "Not evaluated"));
check("management carries a reason, never a silent blank", () => assert.ok(mgmt.statusReason.length > 40));
check("snapshot is date-bound to the payload session", () => assert.match(mgmt.snapshot, /2026-10-01/));
check("nine management questions, source order preserved", () =>
  assert.deepEqual(mgmt.items.map((i) => i.id), [
    "eight-week-hold", "add-valid-setup", "add-concentration", "reduce-warning-signs",
    "core-exit-definition", "setup-specific-exit", "structural-risk",
    "liquidity-slippage", "imminent-event"]));
check("every question answers Definition needed", () =>
  mgmt.items.forEach((i) => assert.equal(i.answer, "Definition needed", i.id)));
check("every item carries a source attribution", () =>
  mgmt.items.forEach((i) => assert.ok(/\b(S[1-5]-NOL|S[1-5]|NOL)-[A-Z0-9-]+/.test(i.source), i.id)));
check("the refusal sentence names what is not created", () => {
  assert.match(mgmt.refusal, /Definition needed - this panel reads no position, no order, no fill and no forward event calendar/);
  assert.match(mgmt.refusal, /No stop, size, target, order or trailing reference is created, changed or implied/);
});

// ---- 3. hold-versus-pivot fixture (the node's central separation) -------------
check("eight-week HOLD is the source holding period", () =>
  assert.match(mgmt.items[0].detail, /eight-week hold when the stock sustains above the pivot for about three weeks after breakout, unless the initial stop is hit/));
check("HOLD is explicitly not the S-43 PIVOT", () =>
  assert.match(mgmt.items[0].detail, /not the undefined eight-week PIVOT hypothesis \(S-43\)/));
check("PIVOT stays Definition needed / Not tested", () =>
  assert.match(mgmt.holdVersusPivot.pivot, /S-43/));
check("PIVOT is undefined and untested", () => {
  assert.match(mgmt.holdVersusPivot.pivot, /undefined pivot hypothesis/);
  assert.match(mgmt.holdVersusPivot.pivot, /Definition needed \/ Not tested/);
});
check("holdVersusPivot asserts distinctness", () => assert.equal(mgmt.holdVersusPivot.distinct, true));
check("hold and pivot are never merged into one sentence", () => {
  assert.notEqual(mgmt.holdVersusPivot.hold, mgmt.holdVersusPivot.pivot);
  assert.ok(!/eight-week hold[^.]*eight-week pivot/.test(mgmt.holdVersusPivot.hold));
});

// ---- 4. unknown event / liquidity / concentration checklist fixtures ---------
const bare = buildManagementGuide({ setups: [] }, SESSION);
const lineValue = (m, id) => (m.risk.lines.find((l) => l.id === id) || {}).value;
check("missing ADTV reads Not evaluated, never 0", () => {
  assert.equal(lineValue(bare, "adtv"), "Not evaluated");
  assert.ok(!/^0(\.00)?$/.test(lineValue(bare, "adtv")));
});
check("missing circuit band reads Not evaluated", () => assert.equal(lineValue(bare, "circuit"), "Not evaluated"));
check("missing circuit state reads Not evaluated", () => assert.equal(lineValue(bare, "circuit-state"), "Not evaluated"));
check("missing T2T flag reads Not evaluated, not 'no'", () => assert.equal(lineValue(bare, "t2t"), "Not evaluated"));
check("missing hazards read Not evaluated, not an empty pass", () => assert.equal(lineValue(bare, "hazards"), "Not evaluated"));
check("an empty hazard array is an observation, not a missing measure", () => {
  assert.equal(lineValue(buildManagementGuide({ hazards: [] }, SESSION), "hazards"), "none flagged in this row");
  assert.equal(lineValue(buildManagementGuide({ hazards: ["ILLIQUID"] }, SESSION), "hazards"), "ILLIQUID");
});
check("missing volume comparability reads Not evaluated", () => assert.equal(lineValue(bare, "volume-caveat"), "Not evaluated"));
check("missing earnings join reads Not evaluated", () => assert.equal(lineValue(bare, "last-earnings"), "Not evaluated"));
check("forward event calendar is always Not evaluated", () => assert.equal(lineValue(bare, "forward-calendar"), "Not evaluated"));
check("risk standing is Not evaluated as a whole", () => assert.equal(bare.risk.status, "Not evaluated"));
check("a null row still yields the same nine questions", () => {
  const none = buildManagementGuide(null, null);
  assert.equal(none.items.length, 9);
  assert.equal(none.snapshot, "Snapshot date unavailable · source labels only.");
  assert.equal(lineValue(none, "adtv"), "Not evaluated");
});
check("observed measures are shown, not verdicts", () => {
  assert.equal(lineValue(mgmt, "adtv"), "₹4.25 Cr");
  assert.equal(lineValue(mgmt, "circuit"), "20%");
  assert.equal(lineValue(mgmt, "t2t"), "no");
  assert.equal(lineValue(mgmt, "last-earnings"), "2026-07-31");
});
check("circuit day flips the volume comparability line and keeps the hazard visible", () => {
  const c = buildManagementGuide({ adtvCr: 0.11, circuitBand: "2%", circuit: "COLLAR_2PCT", isT2T: true,
    hazards: ["T2T", "CIRCUIT_2PCT", "ILLIQUID"], volCaveat: true }, SESSION);
  assert.equal(lineValue(c, "circuit-state"), "COLLAR 2PCT");
  assert.equal(lineValue(c, "hazards"), "T2T, CIRCUIT_2PCT, ILLIQUID");
  assert.match(lineValue(c, "volume-caveat"), /circuit session - volume not comparable/);
  assert.equal(lineValue(c, "t2t"), "yes");
});
check("concentration stays a question with no cap", () => {
  const item = mgmt.items.find((i) => i.id === "add-concentration");
  assert.equal(item.answer, "Definition needed");
  assert.match(item.detail, /No concentration limit, open-risk budget or cap is defined in the source/);
  assert.ok(!/\d+(\.\d+)?\s*%/.test(item.detail), "no invented concentration percentage");
});
check("reduction severity stays discretionary", () => {
  const item = mgmt.items.find((i) => i.id === "reduce-warning-signs");
  assert.match(item.standing, /Discretionary/);
  assert.match(item.detail, /discretionary and not defined/);
});
check("event imminence is refused, not guessed", () => {
  const item = mgmt.items.find((i) => i.id === "imminent-event");
  assert.match(item.standing, /No admitted forward calendar/);
  assert.match(item.detail, /no future event date is admitted/);
});
check("setup-specific exit keeps the fast / slow / episodic families apart", () => {
  const item = mgmt.items.find((i) => i.id === "setup-specific-exit");
  assert.match(item.detail, /fast J-Curve or IPO Flag/);
  assert.match(item.detail, /slower deep or wide structure/);
  assert.match(item.detail, /climactic or changed character/);
  assert.equal(item.answer, "Definition needed");
});
check("the 50 DEMA core exit is not presented as every exit", () => {
  const item = mgmt.items.find((i) => i.id === "core-exit-definition");
  assert.match(item.detail, /do not collapse all exits into the 50 DEMA rule/i);
  assert.match(item.standing, /not the only exit/);
});
check("source examples are attributed and never certified", () => {
  assert.ok(mgmt.examples.length >= 6);
  mgmt.examples.forEach((e) => assert.match(e.source, /^S[1-5]-/));
  assert.ok(mgmt.examples.some((e) => /DMART/.test(e.text) && /three weeks/.test(e.text)));
  assert.ok(mgmt.examples.some((e) => /JUBLINGREA/.test(e.text) && /50 DEMA break/.test(e.text)));
  assert.ok(mgmt.examples.some((e) => /four trades would create excessive concentration/.test(e.text)));
  assert.ok(mgmt.examples.some((e) => /possibly climactic/.test(e.text)));
});

// ---- 5. guardrails: no new rule, order, size or signal surface --------------
const flat = JSON.stringify(mgmt);
check("no stop/size/order/signal fields anywhere in the model", () =>
  assert.ok(!/"(stopPct|stopPercent|stop|size|quantity|qty|orderType|order|signal|trailingStop|target|positionSize)"\s*:/.test(flat)));
check("no recommendation or certainty language", () =>
  assert.ok(!/we recommend|recommended for you|best choice|guaranteed|risk[- ]free/i.test(flat)));
check("no slippage/fill/circuit arithmetic is invented", () =>
  assert.ok(!/(slippagePct|fillPrice|expectedFill|impactCost|exitPrice)/.test(flat)));
check("the model reads no candle, quote or forward-event source", () =>
  assert.ok(!/candleBuffer|window\.DATA|candles\[/.test(flat)));

// ---- 6. determinism / purity -------------------------------------------------
check("the guide is deterministic for the same input", () =>
  assert.equal(JSON.stringify(buildManagementGuide(row, SESSION)), JSON.stringify(buildManagementGuide(row, SESSION))));
check("an absent session date never fabricates one", () => {
  assert.ok(!/\d{4}-\d{2}-\d{2}/.test(buildManagementGuide(row, null).snapshot));
});
check("the guide does not mutate the input row", () => {
  const copy = JSON.parse(JSON.stringify(row));
  buildManagementGuide(row, SESSION);
  assert.deepEqual(row, copy);
});

// ---- 7. manifest cross-check -------------------------------------------------
const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "design", "data", "ipo_manual_coverage_manifest.json"), "utf8"));
const own = manifest.entries.filter((e) => (e.mapping || {}).owning_node === "S-52").map((e) => e.uid).sort();
check("managementSourceUnits equals the manifest S-52 ownership set",
  () => assert.deepEqual([...api.managementSourceUnits].sort(), own));
check("S-51 sourceUnits unchanged", () => assert.equal(api.sourceUnits.length, 29));
check("every unit ref in the checklist resolves to a frozen unit", () => {
  const units = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "design", "data", "ipo_manual_units.json"), "utf8")).units;
  const known = new Set(units.map((u) => u.uid));
  const refs = [];
  mgmt.items.forEach((i) => refs.push(...(i.source.match(/\b(S[1-5]-[A-Z0-9-]+|NOL-[A-Z0-9-]+)\b/g) || [])));
  mgmt.examples.forEach((e) => refs.push(...(e.source.match(/\b(S[1-5]-[A-Z0-9-]+|NOL-[A-Z0-9-]+)\b/g) || [])));
  refs.push(...(mgmt.holdVersusPivot.source.match(/\b(S[1-5]-[A-Z0-9-]+|NOL-[A-Z0-9-]+)\b/g) || []));
  refs.forEach((r) => assert.ok(known.has(r), "unit " + r));
  assert.ok(refs.length >= 20, "unit refs checked: " + refs.length);
});

// ---- 8. wiring ---------------------------------------------------------------
const read = (name) => fs.readFileSync(path.join(__dirname, "..", name), "utf8");
const shell = read("ui/html/shell.html");
const app = read("ui/js/app.js");
const css = read("ui/css/app.css");
check("shell hosts the S-52 blocks", () => {
  ["d-mgmt-status", "d-mgmt-status-reason", "d-setup-explain-mgmt", "d-setup-explain-risk",
   "d-setup-explain-holdpivot", "d-setup-explain-examples"].forEach((id) =>
    assert.ok(shell.includes('id="' + id + '"'), "shell host " + id));
});
check("painter renders every S-52 host", () => {
  ["d-mgmt-status", "d-setup-explain-mgmt", "d-setup-explain-risk",
   "d-setup-explain-holdpivot", "d-setup-explain-examples"].forEach((id) =>
    assert.ok(app.includes('document.getElementById("' + id + '")'), "painter " + id));
});
check("painter never writes plan, level, order or storage surfaces", () => {
  const fn = app.match(/function paintSetupExplanation[\s\S]*?\n}\n/);
  assert.ok(fn, "painter found");
  assert.ok(!/d-plan-|computeLevels|localStorage|sessionStorage|d-alerts|d-drop/.test(fn[0]), fn[0].slice(0, 120));
});
check("css carries the S-52 classes", () =>
  [".setup-explain-mgmt", ".setup-explain-group", ".setup-explain-answer", ".setup-explain-risk-grid",
   ".setup-explain-risk-cell", ".setup-explain-holdpivot", ".setup-explain-examples"]
    .forEach((cls) => assert.ok(css.includes(cls), "css " + cls)));

console.log("");
console.log("RECEIPT: " + (process.exitCode ? "0 passed, " + checks + " failed" : checks + " passed, 0 failed"));
if (!process.exitCode) console.log("S-52 management/exit fixtures: all cases passed");
