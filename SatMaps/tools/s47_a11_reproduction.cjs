#!/usr/bin/env node
"use strict";
// S-47 regression-first reproduction — root audit A11 (attr-satmaps-root-sizing-input-audit-20261002-001):
// "entered 0 becomes 150000 capital, 2 risk percent and 25 exposure percent".
//
// This script runs the SAME scenarios against the PRE-FIX sources and the CURRENT
// sources, so the regression is demonstrated to FAIL on the old code and PASS on
// the repaired code:
//   1. A11 settings handlers — ui/js/app.js.bak_s14e_20260929_155518 (line-verified
//      `Number(e.target.value) || 150000` etc.) vs the current ui/js/app.js.
//   2. Shared-caller defect found during the S-47 trace — the chart workspace's
//      calculator passed its parsed value (null when the entered value is invalid)
//      into computeLevels, whose old pick() fell back to STATE: an entered 0 in the
//      workspace's own capital field silently became the app's stored capital.
//      Pre-edit levels.js = views/audit/owner_visual_20261004/before/levels.js.
//
// Exit 0 iff: the defect REPRODUCES on both pre-fix sources AND both current
// sources refuse with a named reason. Usage: node tools/s47_a11_reproduction.cjs
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const app = fs.readFileSync(path.join(ROOT, "ui/js/app.js"), "utf8");
const appBefore = fs.readFileSync(path.join(ROOT, "ui/js/app.js.bak_s14e_20260929_155518"), "utf8");
const levels = fs.readFileSync(path.join(ROOT, "ui/js/levels.js"), "utf8");
const levelsBefore = fs.readFileSync(path.join(ROOT, "views/audit/owner_visual_20261004/before/levels.js"), "utf8");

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

const SIZING_HELPERS = app.slice(app.indexOf("const SIZING_INPUT_RULES = {"), app.indexOf("// Words/Numbers was a presentation switch"));

function makeHandlerEnv() {
  const elements = new Map();
  const element = (value = "") => ({
    value, textContent: "",
    addEventListener(name, fn) { this.listeners = this.listeners || {}; this.listeners[name] = fn; },
    listeners: {},
  });
  for (const id of ["inp-capital", "inp-risk-pct", "inp-max-exp", "sizing-input-status"]) elements.set(id, element());
  const stored = new Map();
  const STATE = { capital: 150000, riskPct: 2, maxExpPct: 25 };
  const ctx = {
    STATE,
    document: { getElementById: (id) => elements.get(id) || null, querySelector() { return null; }, documentElement: { dataset: {} } },
    localStorage: { getItem: (k) => (stored.has(k) ? stored.get(k) : null), setItem: (k, v) => stored.set(k, String(v)) },
    renderRadar() {}, renderWithFlip() {}, window: {},
    Event: class { constructor(t) { this.type = t; } },
    isFinite, Number, String, Object,
  };
  return { elements, STATE, ctx };
}
const change = (elements, id, value) => {
  const el = elements.get(id);
  el.value = value;
  el.listeners.change({ target: el });
};

// ── 1. A11 BEFORE — the pre-fix Settings handlers ───────────────────────────
{
  const { elements, STATE, ctx } = makeHandlerEnv();
  vm.createContext(ctx);
  const block = appBefore.slice(
    appBefore.indexOf('const inpCapital = document.getElementById("inp-capital");'),
    appBefore.indexOf("// Phase 2b (guide §2.2 / master §2.5): risk profile"));
  assert(block.includes("Number(e.target.value) || 150000"), "pre-fix capital handler found in the snapshot");
  vm.runInContext(block, ctx);
  change(elements, "inp-capital", "0");
  change(elements, "inp-risk-pct", "0");
  change(elements, "inp-max-exp", "0");
  console.log(`A11 BEFORE (pre-fix snapshot): entered 0 -> capital=${STATE.capital} riskPct=${STATE.riskPct} maxExpPct=${STATE.maxExpPct}`);
  assert.strictEqual(STATE.capital, 150000);
  assert.strictEqual(STATE.riskPct, 2);
  assert.strictEqual(STATE.maxExpPct, 25);
  console.log("  -> DEFECT REPRODUCED (invalid entered values silently became the defaults)");
}

// ── 1. A11 AFTER — the current handlers ─────────────────────────────────────
{
  const { elements, STATE, ctx } = makeHandlerEnv();
  vm.createContext(ctx);
  const getStoredNumSrc = sourceFunction(app, "getStoredNum");
  const settingsBindings = app.slice(
    app.indexOf('const inpCapital = document.getElementById("inp-capital");'),
    app.indexOf("// Phase 2b (guide §2.2 / master §2.5): risk profile"));
  assert(settingsBindings.includes("commitSizingInput"), "current capital handler routes through commitSizingInput");
  vm.runInContext(`${getStoredNumSrc}\n${SIZING_HELPERS}\n${settingsBindings}`, ctx);
  change(elements, "inp-capital", "0");
  change(elements, "inp-risk-pct", "0");
  change(elements, "inp-max-exp", "0");
  console.log(`A11 AFTER (current source): entered 0 -> capital=${STATE.capital} riskPct=${STATE.riskPct} maxExpPct=${STATE.maxExpPct}`);
  assert.strictEqual(STATE.capital, null);
  assert.strictEqual(STATE.riskPct, null);
  assert.strictEqual(STATE.maxExpPct, null);
  const status = elements.get("sizing-input-status").textContent;
  assert.match(status, /withheld/i);
  console.log(`  -> REFUSED with a named message: ${status}`);
}

// ── 2. Shared-caller BEFORE/AFTER — the chart-workspace calculator ──────────
function cwScenario(levelsSrc, label) {
  const els = new Map();
  els.set("cw-inp-cap", { value: "0" });
  els.set("cw-inp-risk", { value: "2" });
  const ctx = {
    window: {}, isFinite, Math, Number, String, Object, Array, Map, Set, RegExp,
    CW_STATE: {
      row: { s: "CWX", px: 100, adr20: 4, rvol20: 1, listedSessions: 253, planPivot: 100, planStop: 95, planTarget: 110 },
      customEntry: null, customStop: null,
    },
    STATE: { capital: 150000, riskPct: 2, maxExpPct: 25 },
    document: { getElementById: (id) => els.get(id) || null },
  };
  vm.createContext(ctx);
  vm.runInContext(`${SIZING_HELPERS}\n${levelsSrc}\n${sourceFunction(app, "cwPlanLevels")}`, ctx);
  const lv = ctx.cwPlanLevels();
  const out = { shares: lv ? lv.shares : null, refused: !!(lv && lv.stopBand === "refuse"), reason: lv ? lv.refuseReason : null };
  console.log(`CW ${label}: entered capital 0 -> shares=${out.shares} refused=${out.refused}${out.reason ? ` reason="${out.reason}"` : ""}`);
  return out;
}
{
  const before = cwScenario(levelsBefore, "BEFORE (pre-edit levels.js)");
  assert.strictEqual(before.refused, false, "the pre-edit pick() fell back — the defect path exists");
  assert.ok(before.shares > 0, "the entered 0 produced an actionable size off STATE capital");
  console.log("  -> DEFECT REPRODUCED (the entered 0 silently used STATE capital 150000)");
  const after = cwScenario(levels, "AFTER (current levels.js)");
  assert.strictEqual(after.refused, true, "current levels.js refuses the explicit invalid value");
  assert.strictEqual(after.shares, 0);
  assert.match(after.reason || "", /capital/i);
  console.log("  -> REFUSED (named)");
}

console.log("\nREPRODUCTION RECEIPT: defect reproduces on the pre-fix sources; current sources refuse by name. 2/2 scenarios as expected.");
