"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
class NodeStub {
  constructor(tag) { this.tagName = tag; this.children = []; this.attrs = {}; this.dataset = {}; this.className = ""; this.text = ""; }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; }
  setAttribute(key, value) { this.attrs[key] = String(value); }
  set textContent(value) { this.text = String(value); this.children = []; }
  get textContent() { return this.text + this.children.map((c) => c.textContent).join(""); }
}
const host = new NodeStub("div");
const context = {
  window: {},
  document: { createElement: (tag) => new NodeStub(tag) },
  Object, String,
};
vm.runInNewContext(fs.readFileSync(path.join(root, "ui/js/screener.js"), "utf8"), context);
const api = context.window.SATMAPS_SCREENER;
assert.ok(api, "screener module is registered");
assert.equal(api.PRESETS.length, 1, "only the source-observed preset is registered");
const quant = api.PRESETS[0];
assert.equal(quant.id, "quant-chartink-v1");
assert.equal(quant.version, "1.0");
assert.equal(quant.source, "https://chartink.com/screener/quant");
assert.equal(quant.sourceChecked, "2026-10-02");
assert.equal(quant.timeframe, "15-minute candles");
assert.equal(quant.dataThrough, null, "no session is invented without an admitted source");
assert.equal(quant.status, "unavailable");
assert.deepEqual(Array.from(quant.fields), ["O1", "H1", "L1", "C1", "C2"]);
assert.throws(() => { quant.version = "2.0"; }, TypeError, "preset version is immutable");

api.mount(host);
const text = host.textContent;
assert.match(text, /Intraday candle data needed/);
assert.match(text, /No dated futures universe/);
assert.match(text, /This is not a zero-match result/);
assert.match(text, /No results are shown because this scan was not run/);
assert.match(text, /The source labels =1 and =2 as the first and second candles of the day/);
assert.match(text, /use the existing Watch control/);
assert.equal(host.children.length, 1);
assert.equal(host.children[0].children[1].dataset.presetId, "quant-chartink-v1");
const nodes = [];
const walk = (node) => { nodes.push(node); node.children.forEach(walk); };
walk(host);
assert.equal(nodes.some((n) => n.tagName === "tr"), false, "unavailable input cannot yield result rows");
assert.equal(nodes.some((n) => n.tagName === "button"), false, "no fake result-to-shortlist action");

const router = fs.readFileSync(path.join(root, "ui/js/explore.js"), "utf8");
const shell = fs.readFileSync(path.join(root, "ui/html/shell.html"), "utf8");
const builder = fs.readFileSync(path.join(root, "build_theme_matrix.py"), "utf8");
assert.match(router, /screener:\s*\{\s*host:\s*"screenerwrap"/);
const secondary = (router.match(/const SECONDARY = \[([^\]]*)\]/) || [])[1] || "";
const secondaryRoutes = secondary.split(",").map((s) => s.trim().replace(/^"|"$/g, "")).filter(Boolean);
for (const required of ["themes", "flow", "rrg", "matrix", "health", "lab", "screener"]) {
  assert.ok(secondaryRoutes.includes(required), `SECONDARY routes must contain "${required}" — got ${JSON.stringify(secondaryRoutes)}`);
}
assert.match(router, /SATMAPS_SCREENER\.mount\(host\)/);
assert.match(shell, /id="screenerwrap"/);
assert.match(builder, /ui" \/ "js" \/ "screener\.js"/);
console.log("Screener source gate and unavailable-state tests: 26/26 PASS");
