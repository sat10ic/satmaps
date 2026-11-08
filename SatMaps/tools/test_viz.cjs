// tools/test_viz.cjs — smoke test for ui/js/viz.js (V0-B, VISUAL_UPGRADE_PLAN_2026-09-27 sec2.3)
// Loads viz.js in a fake window/document with stubbed getComputedStyle (returns
// '' for every property so the built-in fallback ramps are exercised), then
// asserts the documented contract: ramp differs by t, ramp returns rgb strings,
// spark on a recording ctx stub does not throw and returns real {min,max}.
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

function assert(cond, msg) {
  if (!cond) {
    console.error("FAIL: " + msg);
    process.exitCode = 1;
  } else {
    console.log("ok: " + msg);
  }
}

function makeFakeDom() {
  const listeners = {};
  const fakeStyle = { getPropertyValue: function () { return ""; } };
  const documentElement = {};
  const body = {
    contains: function () { return true; },
    appendChild: function (el) { body._appended = el; }
  };
  const document = {
    documentElement: documentElement,
    body: body,
    createElement: function () {
      return {
        style: {},
        classList: { add: function () {} },
        setAttribute: function () {},
        appendChild: function () {},
        getBoundingClientRect: function () { return { width: 100, height: 40 }; }
      };
    }
  };
  const window = {
    devicePixelRatio: 1,
    innerWidth: 1600,
    innerHeight: 1000,
    matchMedia: function () { return { matches: false }; }
  };
  window.document = document;
  return {
    window: window,
    document: document,
    getComputedStyle: function () { return fakeStyle; }
  };
}

function makeStubCtx() {
  const calls = [];
  const record = (name) => (...args) => { calls.push([name, args]); };
  return {
    calls: calls,
    canvas: { clientWidth: 120, clientHeight: 40, width: 120, height: 40 },
    clearRect: record("clearRect"),
    beginPath: record("beginPath"),
    moveTo: record("moveTo"),
    lineTo: record("lineTo"),
    closePath: record("closePath"),
    fill: record("fill"),
    stroke: record("stroke"),
    arc: record("arc"),
    save: record("save"),
    restore: record("restore"),
    setLineDash: record("setLineDash"),
    createLinearGradient: function () {
      return { addColorStop: record("addColorStop") };
    },
    set fillStyle(v) {},
    get fillStyle() { return ""; },
    set strokeStyle(v) {},
    get strokeStyle() { return ""; },
    set lineWidth(v) {},
    get lineWidth() { return 0; },
    set shadowColor(v) {},
    get shadowColor() { return ""; },
    set shadowBlur(v) {},
    get shadowBlur() { return 0; }
  };
}

const fakeDom = makeFakeDom();
const sandbox = {
  window: fakeDom.window,
  document: fakeDom.document,
  getComputedStyle: fakeDom.getComputedStyle,
  console: console
};
sandbox.window.window = sandbox.window; // self-reference some code may expect
vm.createContext(sandbox);

const src = fs.readFileSync(path.join(__dirname, "..", "ui", "js", "viz.js"), "utf8");
vm.runInContext(src, sandbox, { filename: "viz.js" });

const vz = sandbox.window.vz;
assert(vz && typeof vz === "object", "window.vz is exposed");

// ramp('div',0) vs ramp('div',1) differ
const d0 = vz.ramp("div", 0);
const d1 = vz.ramp("div", 1);
assert(d0 !== d1, "ramp('div',0) differs from ramp('div',1): " + d0 + " vs " + d1);

// ramp('seq',0.5) returns an rgb string
const s5 = vz.ramp("seq", 0.5);
assert(typeof s5 === "string" && /^rgb\(/.test(s5), "ramp('seq',0.5) returns an rgb(...) string: " + s5);

// spark on a stub ctx with a null gap does not throw, returns {min:1,max:4}
let result;
try {
  result = vz.spark(makeStubCtx(), [1, 2, null, 4], {});
} catch (e) {
  console.error("FAIL: vz.spark threw: " + e.stack);
  process.exitCode = 1;
}
if (result) {
  assert(result.min === 1 && result.max === 4, "spark([1,2,null,4]) returns {min:1,max:4}: got " + JSON.stringify(result));
}

if (process.exitCode) {
  console.error("test_viz.cjs: FAILED");
} else {
  console.log("test_viz.cjs: ALL PASS");
}
