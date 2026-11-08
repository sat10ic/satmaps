#!/usr/bin/env node
"use strict";

// Attribution-ID: attr-satmaps-luna-s46-input-refusal-classification-20261003-001
// S47 source harness: executes the real Settings helpers/listeners and shared
// computeLevels implementation without building or changing a product artifact.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const app = fs.readFileSync(path.join(ROOT, "ui/js/app.js"), "utf8");
const levels = fs.readFileSync(path.join(ROOT, "ui/js/levels.js"), "utf8");
const card = fs.readFileSync(path.join(ROOT, "ui/js/card.js"), "utf8");
const shell = fs.readFileSync(path.join(ROOT, "ui/html/shell.html"), "utf8");

function sourceFunction(source, name) {
  const start = source.indexOf(`function ${name}(`);
  assert(start >= 0, `source function ${name} exists`);
  const brace = source.indexOf("{", start);
  let depth = 0;
  for (let i = brace; i < source.length; i++) {
    if (source[i] === "{") depth++;
    if (source[i] === "}" && --depth === 0) return source.slice(start, i + 1);
  }
  throw new Error(`unclosed source function ${name}`);
}

const getStoredNumSrc = sourceFunction(app, "getStoredNum");
const sizingHelpers = app.slice(app.indexOf("const SIZING_INPUT_RULES = {"), app.indexOf("// Words/Numbers was a presentation switch"));
assert(sizingHelpers.length > 0, "actual startup and commit helpers found");
const settingsBindings = app.slice(app.indexOf("const inpCapital = document.getElementById(\"inp-capital\");"), app.indexOf("// Phase 2b (guide §2.2 / master §2.5): risk profile"));
assert(settingsBindings.length > 0, "real Settings change handlers found");
const displayRiskSrc = sourceFunction(app, "applyDisplayRisk");

const elements = new Map();
function element(value = "") {
  return {
    value, textContent: "", listeners: {}, attributes: {},
    addEventListener(name, fn) { this.listeners[name] = fn; },
    dispatchEvent(event) { if (this.listeners[event.type]) this.listeners[event.type]({ target: this }); },
    setAttribute(name, value) { this.attributes[name] = value; },
    removeAttribute(name) { delete this.attributes[name]; },
  };
}
for (const id of ["inp-capital", "inp-risk-pct", "inp-max-exp", "sizing-input-status", "dr-risk-pct", "dr-max-exp", "dr-saved"])
  elements.set(id, element());
const stored = new Map();
let renders = 0;
const STATE = { capital: 150000, riskPct: 2, maxExpPct: 25 };
const document = {
  getElementById(id) { return elements.get(id) || null; },
  querySelector() { return null; },
  documentElement: { dataset: { edition: "signal" } },
};
const appContext = {
  STATE, document,
  localStorage: { getItem: (key) => stored.has(key) ? stored.get(key) : null, setItem: (key, value) => stored.set(key, String(value)) },
  renderRadar() { renders++; }, renderWithFlip() {}, window: {}, Event: class Event { constructor(type) { this.type = type; } },
  isFinite, Number, String,
};
vm.createContext(appContext);
vm.runInContext(`${getStoredNumSrc}\n${sizingHelpers}\n${settingsBindings}\n${displayRiskSrc}`, appContext);

let checks = 0;
function check(name, fn) {
  try { fn(); checks++; console.log(`[PASS] ${name}`); }
  catch (error) { console.error(`[FAIL] ${name}: ${error.message}`); process.exitCode = 1; }
}
function change(id, value) {
  const el = elements.get(id); el.value = value; el.listeners.change({ target: el });
}

check("fresh storage keeps the explicitly configured capital", () => {
  assert.strictEqual(appContext.getStoredNum("satmaps_user_capital", 150000), 150000);
});
check("zero/blank/corrupt saved numbers do not become configured defaults", () => {
  stored.set("satmaps_user_capital", "0");
  assert.strictEqual(appContext.readSizingInput("capital"), null);
  stored.set("satmaps_user_capital", "  ");
  assert.strictEqual(appContext.readSizingInput("capital"), null);
  stored.set("satmaps_user_capital", "not-a-number");
  assert.strictEqual(appContext.readSizingInput("capital"), null);
  appContext.updateSizingInputStatus();
  assert.match(elements.get("sizing-input-status").textContent, /not a finite number/i);
  stored.set("satmaps_user_capital", "175000");
  assert.strictEqual(appContext.readSizingInput("capital"), 175000);
});
check("actual capital handler refuses zero with a visible message", () => {
  change("inp-capital", "0");
  assert.notStrictEqual(STATE.capital, 150000);
  assert.match(elements.get("sizing-input-status").textContent, /capital/i);
  assert.strictEqual(stored.get("satmaps_user_capital"), "0");
});
check("actual risk and exposure handlers refuse zero instead of substituting", () => {
  change("inp-risk-pct", "0"); change("inp-max-exp", "0");
  assert.notStrictEqual(STATE.riskPct, 2);
  assert.notStrictEqual(STATE.maxExpPct, 25);
  assert.match(elements.get("sizing-input-status").textContent, /exposure/i);
});
check("actual handlers refuse negative, blank, nonfinite and out-of-domain entries", () => {
  for (const [id, value, key] of [
    ["inp-capital", "", "capital"], ["inp-capital", "-1", "capital"], ["inp-capital", "Infinity", "capital"],
    ["inp-risk-pct", "-0.5", "riskPct"], ["inp-risk-pct", "10.1", "riskPct"], ["inp-risk-pct", "NaN", "riskPct"],
    ["inp-max-exp", "4.9", "maxExpPct"], ["inp-max-exp", "101", "maxExpPct"],
  ]) {
    change(id, value);
    assert.strictEqual(STATE[key], null, `${key}=${value}`);
    assert.match(elements.get("sizing-input-status").textContent, /withheld/i);
  }
});
check("actual Settings handlers retain valid values", () => {
  change("inp-capital", "200000"); change("inp-risk-pct", "1.5"); change("inp-max-exp", "30");
  assert.deepStrictEqual([STATE.capital, STATE.riskPct, STATE.maxExpPct], [200000, 1.5, 30]);
});
check("actual display-risk handler diagnoses blank and out-of-range values", () => {
  elements.get("dr-risk-pct").value = "";
  elements.get("dr-max-exp").value = "101";
  appContext.applyDisplayRisk();
  assert.match(elements.get("sizing-input-status").textContent, /risk|exposure/i);
});

const levelContext = { window: {}, isFinite, Math, Number, String, Object, Array, Map, Set, RegExp };
vm.createContext(levelContext);
vm.runInContext(levels, levelContext);
const computeLevels = levelContext.window.computeLevels || levelContext.computeLevels;
const plan = { pivot: 100, stop: 95, target: 110 };
const bucketContext = { Array, RegExp, Object, Number };
vm.createContext(bucketContext);
vm.runInContext(`${sourceFunction(app, "paBucketOf")}\n${sourceFunction(app, "paCollapsedLine")}`, bucketContext);
check("shared sizing refuses absent or invalid settings with zero actionable shares", () => {
  for (const settings of [
    { capital: 150000, riskPct: null, maxExpPct: 25 }, { capital: 150000, riskPct: "", maxExpPct: 25 },
    { capital: 150000, riskPct: 0, maxExpPct: 25 }, { capital: 150000, riskPct: -1, maxExpPct: 25 },
    { capital: 150000, riskPct: 10.1, maxExpPct: 25 }, { capital: 150000, riskPct: Infinity, maxExpPct: 25 },
    { capital: 150000, riskPct: 2, maxExpPct: 0 }, { capital: 150000, riskPct: 2, maxExpPct: 101 },
    { capital: NaN, riskPct: 2, maxExpPct: 25 }, { capital: 0, riskPct: 2, maxExpPct: 25 },
  ]) {
    const result = computeLevels(plan, settings);
    assert(result && result.stopBand === "refuse" && result.shares === 0, JSON.stringify(settings));
    assert.match(result.refuseReason || "", /capital|risk|exposure/i);
  }
});
check("invalid Settings refusal is not mislabeled as a stop-width refusal", () => {
  const refused = computeLevels(plan, { capital: 150000, riskPct: 0, maxExpPct: 25 });
  const settingsBucket = bucketContext.paBucketOf({}, refused);
  assert.strictEqual(settingsBucket.bucket, "hidden");
  assert.strictEqual(settingsBucket.why, "settings");
  const summary = bucketContext.paCollapsedLine({
    hidden: [1], why: { settings: [1], thin: [], wide: [], chase: [], hard: [], risk: [], other: [] },
  });
  assert.match(summary, /withheld because a Settings input is invalid/);
  assert.doesNotMatch(summary, /stop is wider/);
  const genuinelyWide = computeLevels({ pivot: 100, stop: 70, target: 110 }, { capital: 150000, riskPct: 2, maxExpPct: 25 });
  assert.strictEqual(genuinelyWide.flags.includes("refuse-stop-too-wide"), true);
  const wideBucket = bucketContext.paBucketOf({}, genuinelyWide);
  assert.strictEqual(wideBucket.bucket, "hidden");
  assert.strictEqual(wideBucket.why, "wide");
  const widthSummary = bucketContext.paCollapsedLine({
    hidden: [1], why: { settings: [], thin: [], wide: [1], chase: [], hard: [], risk: [], other: [] },
  });
  // F5 copy fix 2026-10-04 (AUDIT_OWNER_TEXT_PASS): "N with a stop wider than the
  // allowed limit". The assertion that matters is the settings/width DISTINCTION;
  // the wording is the orchestrator-blessed FIXPASS text.
  assert.match(widthSummary, /with a stop wider than the allowed limit/);
});
check("valid settings retain existing risk budget and position-size arithmetic", () => {
  const result = computeLevels(plan, { capital: 150000, riskPct: 2, maxExpPct: 25 });
  assert.notStrictEqual(result.stopBand, "refuse");
  assert.strictEqual(result.shares, 375);
  assert.strictEqual(result.capital, 150000);
  assert.strictEqual(result.riskRupees, 1875);
  const riskBudgetDirect = 150000 * (2 / 100);
  const riskBudgetFraction = 150000 / 50;
  assert.strictEqual(riskBudgetDirect, riskBudgetFraction);
  assert.strictEqual(result.shares, Math.floor((150000 * 25 / 100) / 100));
  const context = levelContext.window.planSizingInputsLine(result);
  assert.match(context, /Capital ₹1,50,000 · Risk per trade 2% · Maximum exposure 25% · Entry basis: trigger ₹100 · Plan stop ₹95/);
});
check("sizing labels identify each user-controlled input", () => {
  for (const label of ["Capital ₹", "Risk per trade (%)", "Maximum exposure (%)"])
    assert(shell.includes(label), `missing label ${label}`);
  assert(shell.includes('id="sizing-input-status"'), "visible refusal status node exists");
  assert(app.includes("window.planSizingInputsLine(lvD)"), "drawer size line includes settings and entry/stop basis");
  assert(app.includes("window.planSizingInputsLine(lvW)"), "workspace size line includes settings and entry/stop basis");
  assert(card.includes("window.planSizingInputsLine(lv)"), "card size line includes settings and entry/stop basis");
  assert(!/maxExpPct:\s*STATE\.maxExpPct\s*\|\|/.test(app), "shared sizing consumers do not restore exposure default");
  assert(!/capital\s*=\s*parseFloat\([^\n]+\)\s*\|\|\s*150000/.test(app), "calculator handlers do not restore capital default");
});

// ── S-47 additions (2026-10-04): full input × path matrix ────────────────────
// The old pick() fell back to STATE when a caller passed an EXPLICIT invalid
// value — the chart workspace's calculator and the portfolio heat's bare-row
// branch both re-substituted 150000/2/25 for an entered invalid value. These
// checks pin the repaired contract on the actual sources.
check("shared sizing refuses every invalid class on all three inputs (named, zero actionable shares)", () => {
  const cases = [
    { capital: null, riskPct: 2, maxExpPct: 25 }, { capital: "", riskPct: 2, maxExpPct: 25 },
    { capital: "  ", riskPct: 2, maxExpPct: 25 }, { capital: -1, riskPct: 2, maxExpPct: 25 },
    { capital: 0, riskPct: 2, maxExpPct: 25 }, { capital: NaN, riskPct: 2, maxExpPct: 25 },
    { capital: Infinity, riskPct: 2, maxExpPct: 25 },
    { capital: 150000, riskPct: null, maxExpPct: 25 }, { capital: 150000, riskPct: "", maxExpPct: 25 },
    { capital: 150000, riskPct: 0, maxExpPct: 25 }, { capital: 150000, riskPct: -1, maxExpPct: 25 },
    { capital: 150000, riskPct: 0.09, maxExpPct: 25 }, { capital: 150000, riskPct: 10.01, maxExpPct: 25 },
    { capital: 150000, riskPct: NaN, maxExpPct: 25 }, { capital: 150000, riskPct: Infinity, maxExpPct: 25 },
    { capital: 150000, riskPct: 2, maxExpPct: null }, { capital: 150000, riskPct: 2, maxExpPct: "" },
    { capital: 150000, riskPct: 2, maxExpPct: -5 }, { capital: 150000, riskPct: 2, maxExpPct: 4.99 },
    { capital: 150000, riskPct: 2, maxExpPct: 101 }, { capital: 150000, riskPct: 2, maxExpPct: NaN },
    { capital: 150000, riskPct: 2, maxExpPct: Infinity },
  ];
  for (const settings of cases) {
    const result = computeLevels(plan, settings);
    assert(result && result.stopBand === "refuse" && result.shares === 0, JSON.stringify(settings));
    assert(result.flags.indexOf("refuse-sizing-input") >= 0, JSON.stringify(settings));
    assert.match(result.refuseReason || "", /capital|risk|exposure/i);
  }
});
check("explicit caller keys are authoritative; only absent keys read STATE", () => {
  const ctx = { window: {}, isFinite, Math, Number, String, Object, Array, Map, Set, RegExp,
    STATE: { capital: 150000, riskPct: 2, maxExpPct: 25 } };
  vm.createContext(ctx);
  vm.runInContext(levels, ctx);
  const cl = ctx.window.computeLevels;
  const fallback = cl(plan, {});
  assert(fallback && fallback.shares === 375 && fallback.stopBand !== "refuse", "absent keys read STATE");
  const explicitNull = cl(plan, { capital: null });
  assert(explicitNull && explicitNull.stopBand === "refuse" && explicitNull.shares === 0, "explicit null refuses despite a valid STATE capital");
  const explicitBad = cl(plan, { riskPct: 0 });
  assert(explicitBad && explicitBad.stopBand === "refuse" && /risk/i.test(explicitBad.refuseReason), "explicit invalid risk refuses");
});
check("chart-workspace calculator: entered invalid values refuse instead of re-substituting STATE", () => {
  const els = new Map();
  const mk = (value) => ({ value });
  els.set("cw-inp-cap", mk("150000"));
  els.set("cw-inp-risk", mk("2"));
  const cwRow = { s: "CWX", px: 100, adr20: 4, rvol20: 1, listedSessions: 253, planPivot: 100, planStop: 95, planTarget: 110 };
  const ctx = { window: {}, isFinite, Math, Number, String, Object, Array, Map, Set, RegExp,
    CW_STATE: { row: cwRow, customEntry: null, customStop: null },
    STATE: { capital: 150000, riskPct: 2, maxExpPct: 25 },
    document: { getElementById: (id) => els.get(id) || null } };
  vm.createContext(ctx);
  vm.runInContext(`${sizingHelpers}\n${levels}\n${sourceFunction(app, "cwPlanLevels")}`, ctx);
  const cwPlanLevels = ctx.cwPlanLevels;
  for (const [cap, risk] of [["0", "2"], ["", "2"], ["-5", "2"], ["150000", "0"], ["150000", "11"]]) {
    els.get("cw-inp-cap").value = cap; els.get("cw-inp-risk").value = risk;
    const lv = cwPlanLevels();
    assert(lv && lv.stopBand === "refuse" && lv.shares === 0, `cw cap=${cap} risk=${risk}`);
    assert.match(lv.refuseReason || "", /capital|risk/i);
  }
  els.get("cw-inp-cap").value = "200000"; els.get("cw-inp-risk").value = "1.5";
  const lvOk = cwPlanLevels();
  const direct = computeLevels(cwRow, { capital: 200000, riskPct: 1.5, maxExpPct: 25 });
  assert(lvOk && lvOk.shares === direct.shares && lvOk.riskRupees === direct.riskRupees && lvOk.shares > 0, "valid cw inputs size at the entered values");
});
check("portfolio heat: a bare row never gets 2%/25% substituted for invalid settings", () => {
  const ctx = { window: {}, isFinite, Math, Number, String, Object, Array, Map, Set, RegExp };
  vm.createContext(ctx);
  vm.runInContext(`${levels}\n${sourceFunction(card, "portfolioHeat")}`, ctx);
  const heat = ctx.portfolioHeat;
  const bare = { s: "BARE", px: 100, adr20: 4, rvol20: 1, listedSessions: 253, planPivot: 100, planStop: 95, planTarget: 110 };
  const good = heat([bare], { capital: 150000, riskPct: 2, maxExpPct: 25 });
  assert(good.segments[0].riskRupees > 0, "valid settings size the bare row");
  for (const bad of [
    { capital: 150000, riskPct: null, maxExpPct: 25 }, { capital: 150000, riskPct: 2, maxExpPct: null },
    { capital: null, riskPct: 2, maxExpPct: 25 }, { capital: 150000, riskPct: 0, maxExpPct: 25 },
  ]) {
    const h = heat([bare], bad);
    assert.strictEqual(h.segments[0].riskRupees, 0, JSON.stringify(bad));
  }
  const lv = computeLevels(bare, { capital: 150000, riskPct: 2, maxExpPct: 25 });
  const paired = heat([{ row: bare, lv }], { capital: null, riskPct: null, maxExpPct: null });
  assert.strictEqual(paired.segments[0].riskRupees, lv.riskRupees, "the {row, lv} shape keeps the caller's own plan read");
});
check("S4 heat line withholds the percentage when a settings input is invalid (no NaN%)", () => {
  const heatEl = { textContent: "", innerHTML: "", classList: { remove() {}, toggle() {} } };
  const ctx = { window: {}, isFinite, Math, Number, String, Object, Array, Map, Set, RegExp,
    STATE: { capital: null, riskPct: 2, maxExpPct: 25, riskProfile: "standard", maxOpenRisk: 8 },
    document: { getElementById: (id) => (id === "s4-heat" ? heatEl : null), querySelectorAll: () => [{ dataset: { symbol: "BARE" } }] },
    allActiveRows: () => [{ s: "BARE", px: 100, adr20: 4, rvol20: 1, listedSessions: 253, planPivot: 100, planStop: 95, planTarget: 110 }],
    formatRupees: (v) => `₹${Math.round(v)}` };
  vm.createContext(ctx);
  vm.runInContext(`${levels}\n${sourceFunction(app, "updateS4Heat")}`, ctx);
  ctx.updateS4Heat();
  assert.match(heatEl.textContent, /withheld/i);
  ctx.STATE.capital = 150000; ctx.STATE.riskPct = null;
  ctx.updateS4Heat();
  assert.match(heatEl.textContent, /withheld/i);
  ctx.STATE.riskPct = 2;
  ctx.updateS4Heat();
  assert.match(heatEl.innerHTML, /% of/);
  assert.doesNotMatch(heatEl.innerHTML, /NaN/);
});
check("source sweep: no silent sizing-default substitution remains", () => {
  assert(!/Number\(e\.target\.value\)\s*\|\|\s*150000/.test(app), "capital handler");
  assert(!/Number\(e\.target\.value\)\s*\|\|\s*2\.0/.test(app), "risk handler");
  assert(!/typeof s\.riskPct === "number" \? s\.riskPct : 2\b/.test(card), "heat risk substitution");
  assert(!/typeof s\.maxExpPct === "number" \? s\.maxExpPct : 25\b/.test(card), "heat exposure substitution");
  assert(/hasOwnProperty\.call\(o, key\)/.test(levels), "explicit caller key wins in computeLevels");
  assert(/Combined risk withheld/.test(app), "S4 heat withheld copy present");
});

console.log(`RECEIPT: ${checks} passed, ${process.exitCode ? "failures present" : "0 failed"}`);
