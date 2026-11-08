#!/usr/bin/env node
"use strict";

// Exercise the real RRG Play controller with deterministic animation-frame time.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const app = fs.readFileSync(path.join(__dirname, "..", "ui/js/app.js"), "utf8");
const start = app.indexOf("function validRrgPoint(point) {");
const end = app.indexOf("\nfunction drawRrg(frameCount)", start);
assert(start >= 0 && end > start, "RRG Play controller source boundary must exist");
const controller = app.slice(start, end);

function fixture({ reduced = false, view = "rrg", hidden = false, visible = true,
  rrg = { tails: 10, sectors: [{ sector: "Fixture", x: 100, y: 100, tail: Array.from({ length: 10 }, () => ({ x: 100, y: 100 })) }] } } = {}) {
  let now = 0;
  let rafId = 0;
  const queued = new Map();
  const frames = [];
  const button = { disabled: false, textContent: "Play RRG tail" };
  const status = { textContent: "Full tail shown" };
  const canvas = { getBoundingClientRect() { return visible ? { left: 0, top: 100, right: 640, bottom: 520, width: 640, height: 420 } : { left: 0, top: 900, right: 640, bottom: 1320, width: 640, height: 420 }; } };
  const listeners = new Map();
  const sandbox = {
    DATA: { rrg },
    STATE: { view },
    performance: { now: () => now },
    document: {
      hidden,
      documentElement: { clientWidth: 800, clientHeight: 800 },
      getElementById(id) { return id === "btn-rrg-play" ? button : id === "rrg-play-status" ? status : id === "rrg" ? canvas : null; },
      addEventListener(name, cb) { listeners.set(name, cb); },
      removeEventListener(name, cb) { if (listeners.get(name) === cb) listeners.delete(name); },
    },
    drawRrg(frame) { frames.push(frame); },
    window: {
      innerWidth: 800, innerHeight: 800,
      matchMedia: () => ({ matches: reduced }),
      requestAnimationFrame(cb) { const id = ++rafId; queued.set(id, cb); return id; },
      cancelAnimationFrame(id) { queued.delete(id); },
    },
  };
  vm.runInNewContext(controller + "\nplayRrgTail();", sandbox, { filename: "RRG Play controller fixture" });
  return {
    frames, button, status, queued, listeners, setTime(value) { now = value; },
    setView(value) { sandbox.STATE.view = value; },
    setHidden(value) { sandbox.document.hidden = value; },
    setVisible(value) { visible = value; },
    hideDocument() { sandbox.document.hidden = true; listeners.get("visibilitychange")?.(); },
    runFrame() {
      const first = queued.entries().next().value;
      assert(first, "an animation frame should be queued");
      queued.delete(first[0]);
      first[1](now);
    },
  };
}

const replay = fixture();
assert.deepStrictEqual(replay.frames, [1], "play begins at the current endpoint with one visible point");
assert.strictEqual(replay.button.disabled, true, "play control locks only for its 1.2s one-shot");
for (const time of [360, 720, 1200]) {
  replay.setTime(time);
  replay.runFrame();
}
assert.deepStrictEqual(replay.frames, [1, 3, 6, 10, undefined], "preview milestones reveal n=3, n=6, n=10 then restore the static default");
assert.strictEqual(replay.button.disabled, false, "play control unlocks after completion");
assert.strictEqual(replay.button.textContent, "Replay RRG tail");
assert(replay.status.textContent.includes("all 10 sessions shown"));

const reduced = fixture({ reduced: true });
assert.deepStrictEqual(reduced.frames, [undefined], "reduced motion goes directly to the unchanged static graph");
assert(reduced.status.textContent.includes("Reduced motion"));
assert.strictEqual(reduced.button.disabled, false);

const routeChange = fixture();
routeChange.setTime(120);
routeChange.runFrame(); // first RAF while still on RRG
routeChange.setView("cards");
routeChange.setTime(240);
routeChange.runFrame();
assert.deepStrictEqual(routeChange.frames, [1, undefined], "leaving RRG cancels the reveal and restores the static chart");
assert.strictEqual(routeChange.queued.size, 0);
assert.strictEqual(routeChange.button.disabled, false);

const missing = fixture({ rrg: null });
assert.deepStrictEqual(missing.frames, [], "missing RRG payload does not start a fake one-frame replay");
assert.strictEqual(missing.button.disabled, false, "missing history does not strand the control disabled");
assert.strictEqual(missing.status.textContent, "No RRG history available");

const empty = fixture({ rrg: { tails: 10, sectors: [{ sector: "Fixture", x: 100, y: 100, tail: [] }] } });
assert.deepStrictEqual(empty.frames, [], "an empty RRG history does not start a fake replay");
assert.strictEqual(empty.status.textContent, "No RRG history available");

const invalidCoordinates = fixture({ rrg: { tails: 10, sectors: [
  { sector: "Valid", x: 3, y: 4, tail: [null, { x: null, y: 1 }, { x: "", y: 3 }, { x: 2, y: undefined }, { x: 3, y: 4 }] },
  { sector: "", tail: [{ x: 9, y: 9 }] },
  null,
] } });
assert.deepStrictEqual(invalidCoordinates.frames, [1], "null, blank, missing coordinates and malformed sectors cannot create fake plotted points");
invalidCoordinates.setTime(1200);
invalidCoordinates.runFrame();
assert.deepStrictEqual(invalidCoordinates.frames, [1, undefined], "controller uses the same one-point valid dataset as the painter");
assert(invalidCoordinates.status.textContent.includes("all 1 sessions shown"));

const metadataMismatch = fixture({ rrg: { tails: 10, sectors: [{ sector: "Fixture", x: 100, y: 100, tail: Array.from({ length: 3 }, () => ({ x: 100, y: 100 })) }] } });
for (const time of [360, 720, 1200]) {
  metadataMismatch.setTime(time);
  metadataMismatch.runFrame();
}
assert.deepStrictEqual(metadataMismatch.frames, [1, 2, 3, undefined], "replay length follows three available points, not a stale ten-session metadata field");
assert(metadataMismatch.status.textContent.includes("all 3 sessions shown"));

const hidden = fixture();
hidden.hideDocument();
assert.deepStrictEqual(hidden.frames, [1, undefined], "hidden-document transition cancels replay and restores the static RRG");
assert.strictEqual(hidden.queued.size, 0);
assert.strictEqual(hidden.button.disabled, false);
assert(hidden.status.textContent.includes("hidden"));
assert.strictEqual(hidden.listeners.has("visibilitychange"), false, "visibility listener is removed after cancellation");

const offscreen = fixture();
offscreen.setVisible(false);
offscreen.setTime(120);
offscreen.runFrame();
assert.deepStrictEqual(offscreen.frames, [1, undefined], "offscreen RRG cancels at the next frame and restores static output");
assert.strictEqual(offscreen.queued.size, 0);
assert(offscreen.status.textContent.includes("viewport"));

console.log("RRG Play controller: milestones, static default and reduced-motion snap passed");
