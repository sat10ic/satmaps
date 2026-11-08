"use strict";

const assert = require("assert");
const vm = require("vm");
const installCanvasProbe = require("./canvas_probe_installer.cjs");

class FakeContext {
  constructor(canvas) { this.canvas = canvas; this.fillStyle = "#123456"; this.strokeStyle = "#654321"; this.font = "11px monospace"; this.globalAlpha = 1; this.originalCalls = []; }
  fillText(...args) { this.originalCalls.push({ method: "fillText", receiver: this, args }); return `fillText:${args.length}`; }
  strokeText(...args) { this.originalCalls.push({ method: "strokeText", receiver: this, args }); return `strokeText:${args.length}`; }
  fillRect(...args) { this.originalCalls.push({ method: "fillRect", receiver: this, args }); return `fillRect:${args.length}`; }
  stroke(...args) { this.originalCalls.push({ method: "stroke", receiver: this, args }); return `stroke:${args.length}`; }
  fill(...args) { this.originalCalls.push({ method: "fill", receiver: this, args }); return `fill:${args.length}`; }
}

function canvas(className, symbol) {
  const owner = { parentElement: null, getAttribute: name => name === "data-symbol" ? symbol : null, querySelector: () => null };
  return { parentElement: owner, getAttribute: () => null, classList: { contains: name => name === className }, getBoundingClientRect: () => ({ x: 4, y: 5, width: 104, height: 40 }) };
}

const window = { CanvasRenderingContext2D: FakeContext };
vm.runInNewContext(`(${installCanvasProbe.toString()})({targetClass:"cr-spark"})`, { window });

const target = canvas("cr-spark", "ABCD");
const ctx = new FakeContext(target);
assert.strictEqual(ctx.fillText("stop ↓", 3, 5), "fillText:3", "missing maxWidth keeps the native three-argument call");
assert.strictEqual(ctx.fillText("wide", 1, 2, 19), "fillText:4", "explicit maxWidth keeps the native four-argument call");
assert.strictEqual(ctx.originalCalls[0].args.length, 3);
assert.strictEqual(ctx.originalCalls[1].args.length, 4);
assert.strictEqual(ctx.originalCalls[0].receiver, ctx);
assert.strictEqual(ctx.originalCalls[1].receiver, ctx);
assert.strictEqual(ctx.originalCalls[1].args[3], 19);
const records = window.__setupSparkRecords;
assert.strictEqual(records.length, 2);
assert.strictEqual(records[0].canvasId, records[1].canvasId);
assert.strictEqual(records[0].ownerSymbol, "ABCD");
assert.strictEqual(records[1].maxWidth, 19);

const other = new FakeContext(canvas("other", "EFGH"));
assert.strictEqual(other.fillText("not sampled", 0, 0), "fillText:3");
assert.strictEqual(other.originalCalls[0].args.length, 3, "non-target calls still preserve their native signature");
assert.strictEqual(records.length, 2, "non-target canvas is not attributed to Setup sparks");

console.log("canvas probe wrapper 8 checks passed");
