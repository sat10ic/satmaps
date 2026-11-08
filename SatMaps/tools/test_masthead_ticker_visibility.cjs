"use strict";

// Exercise E10's real ticker controller without pretending headless Chromium can
// create a native hidden-tab transition in this environment.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const app = fs.readFileSync(path.join(__dirname, "..", "ui/js/app.js"), "utf8");
const match = app.match(/^function renderMastheadTicker\(\) \{[\s\S]*?^\}/m);
assert(match, "the production masthead ticker controller must be present");

const listeners = new Map();
const frames = new Map();
let frameId = 0;
let observe;
let observerOptions;
let hidden = false;
let visibilityRegistrations = 0;
let reduced = false;
const track = { style: {}, scrollWidth: 200, innerHTML: "" };
const hostListeners = new Map();
const host = {
  hidden: false,
  __mtickAnim: false,
  classList: { toggle() {} },
  querySelector(selector) { return selector === ".mtick-track" ? track : null; },
  addEventListener(name, fn) { hostListeners.set(name, fn); },
};
const header = {
  querySelector() { return null; },
  insertBefore() {},
};
const document = {
  get hidden() { return hidden; },
  querySelector() { return header; },
  getElementById(id) { return id === "masthead-ticker" ? host : null; },
  addEventListener(name, fn) { if (name === "visibilitychange") visibilityRegistrations++; listeners.set(name, fn); },
};
class IntersectionObserver {
  constructor(fn, options) { observe = fn; observerOptions = options; }
  observe() {}
}
const window = {
  matchMedia() { return { matches: reduced }; },
  requestAnimationFrame(fn) { const id = ++frameId; frames.set(id, fn); return id; },
};
hidden = true; // A page may initialize while already backgrounded.
const sandbox = {
  document, window, IntersectionObserver,
  allActiveRows: () => [{ s: "TEST", c: 2, adtvCr: 10 }],
  mtickItemHtml: () => "<span>TEST</span>",
  requestAnimationFrame: window.requestAnimationFrame,
  isFinite,
};
vm.runInNewContext(`${match[0]}\nrenderMastheadTicker();`, sandbox, { filename: "renderMastheadTicker fixture" });

function runFrame() {
  const next = frames.entries().next().value;
  assert(next, "ticker queues its next animation frame");
  frames.delete(next[0]);
  next[1]();
}
function setHidden(value) {
  hidden = value;
  listeners.get("visibilitychange")();
}

assert.deepStrictEqual([...listeners.keys()], ["visibilitychange"]);
assert.strictEqual(visibilityRegistrations, 1);
assert.strictEqual(observerOptions.threshold.length, 2);
assert.strictEqual(observerOptions.threshold[0], 0);
assert.strictEqual(observerOptions.threshold[1], 0.000001);
runFrame();
assert.strictEqual(track.style.transform, undefined, "ticker initialized in a hidden document does not advance");
setHidden(false);
runFrame();
const moving = track.style.transform;
assert(moving.includes("-0.6px"), "visible ticker advances before hidden transition");
observe([{ target: host, isIntersecting: true, intersectionRatio: 0 }], null);
runFrame();
assert.strictEqual(track.style.transform, moving, "zero-area edge intersection is paused");
observe([{ target: host, isIntersecting: true, intersectionRatio: 0.0001 }], null);
runFrame();
const movedAfterIntersection = track.style.transform;
assert.notStrictEqual(movedAfterIntersection, moving, "positive-area intersection resumes ticker");
setHidden(true);
runFrame();
const paused = track.style.transform;
assert.strictEqual(paused, movedAfterIntersection, "document.hidden freezes ticker position");
setHidden(false);
runFrame();
assert.notStrictEqual(track.style.transform, paused, "visibilitychange resumes ticker movement");
assert(hostListeners.has("mouseenter") && hostListeners.has("mouseleave"));
vm.runInNewContext(`${match[0]}\nrenderMastheadTicker();`, sandbox, { filename: "renderMastheadTicker repeated fixture" });
assert.strictEqual(visibilityRegistrations, 1, "repeat render does not register duplicate visibility controllers");

// A separate reduced-motion fixture must remain static and install no RAF loop.
reduced = true;
hidden = false;
const reducedFrames = new Map();
const reducedTrack = { style: {}, scrollWidth: 200, innerHTML: "" };
const reducedHost = {
  hidden: false, __mtickAnim: false, classList: { toggle(name, value) { this.static = value; } },
  querySelector: selector => selector === ".mtick-track" ? reducedTrack : null,
};
const reducedSandbox = {
  document: { hidden: false, querySelector: () => header, getElementById: id => id === "masthead-ticker" ? reducedHost : null,
    addEventListener() { throw new Error("reduced-motion ticker must not add a hidden-tab loop"); } },
  window: { matchMedia: () => ({ matches: true }), requestAnimationFrame: fn => reducedFrames.set(1, fn) },
  allActiveRows: () => [{ s: "TEST", c: 2, adtvCr: 10 }], mtickItemHtml: () => "<span>TEST</span>",
  requestAnimationFrame: fn => reducedFrames.set(1, fn), isFinite,
};
vm.runInNewContext(`${match[0]}\nrenderMastheadTicker();`, reducedSandbox, { filename: "renderMastheadTicker reduced fixture" });
assert.strictEqual(reducedHost.classList.static, true);
assert.strictEqual(reducedTrack.style.transform, "");
assert.strictEqual(reducedFrames.size, 0, "reduced-motion ticker does not start a RAF loop");

console.log("E10 ticker visibility controller: hidden, IO edge, resume, idempotence and reduced-motion checks passed");
