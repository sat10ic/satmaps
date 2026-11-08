#!/usr/bin/env node
"use strict";

// Exercise the real card spark painter with deterministic candles and plan levels.
// The harness checks visible output, not a source-string match.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const src = fs.readFileSync(path.join(root, "ui/js/card.js"), "utf8");
const window = { devicePixelRatio: 1 };
const context = {
  window,
  computeLevels(row) {
    if (row.withoutPlan) return null;
    return { pivot: 100, stop: row.stop, stopAdr: 1 };
  },
  console,
};
vm.runInNewContext(src + "\nwindow.__sparkTest = { paintCandSpark };", context, { filename: "card.js" });

function paint(stop, withoutPlan = false) {
  const calls = [];
  const ctx = {
    font: "",
    setTransform() {}, clearRect() {}, beginPath() {}, moveTo() {}, lineTo() {}, stroke() {},
    fillRect() {}, setLineDash() {}, closePath() {}, fill() {},
    measureText(text) { return { width: String(text).length * 6 }; },
    fillText(text, x, y) { calls.push({ text: String(text), font: this.font, x, y }); },
  };
  const canvas = { style: {}, getContext: () => ctx };
  const host = { querySelector: () => canvas };
  const row = {
    s: "FIXTURE", adr20: 2, stop, withoutPlan,
    candles: Array.from({ length: 8 }, () => ({ o: 100, h: 101, l: 99, c: 100 })),
  };
  const painted = window.__sparkTest.paintCandSpark(host, row);
  return { painted, calls };
}

const above = paint(103);
assert.strictEqual(above.painted, true, "above-range stop should paint");
assert.deepStrictEqual(above.calls.map((c) => c.text), ["stop ↑"]);
assert(parseFloat(above.calls[0].font) >= 11, `above-range stop label font must be >=11px, got ${above.calls[0].font}`);

const below = paint(97);
assert.strictEqual(below.painted, true, "below-range stop should paint");
assert.deepStrictEqual(below.calls.map((c) => c.text), ["stop ↓"]);
assert(parseFloat(below.calls[0].font) >= 11, `below-range stop label font must be >=11px, got ${below.calls[0].font}`);

const inRange = paint(100);
assert.strictEqual(inRange.painted, true, "in-range stop should paint");
assert.deepStrictEqual(inRange.calls, [], "in-range stop must not create an edge caption");

const missing = paint(null, true);
assert.strictEqual(missing.painted, true, "missing plan still paints the real candle marks");
assert.deepStrictEqual(missing.calls, [], "missing plan must not invent an edge caption");

console.log("4 Radar spark stop-label branch checks passed");
