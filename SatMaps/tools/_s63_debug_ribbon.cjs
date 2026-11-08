"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const REPO = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(REPO, "ui/js/obs_facet.js"), "utf8");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools/live_shortlist/fixtures/s63_fixture_docs.json"), "utf8"));
class El {
  constructor(tag) { this.tagName = tag; this.className = ""; this.children = []; this._text = ""; this.style = {}; this.attrs = {}; this.title = ""; this.hidden = false; }
  appendChild(c) { this.children.push(c); return c; }
  get lastChild() { return this.children[this.children.length - 1]; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "class") this.className = String(v); }
  getAttribute(k) { return this.attrs[k] || null; }
  addEventListener() {}
  set innerHTML(v) { this.children = []; this._text = ""; }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent || "").join(" "); }
}
const document = { createElement: (t) => new El(t), createElementNS: (n, t) => new El(t), getElementById: () => null, addEventListener: () => {} };
const window = {};
vm.runInNewContext(SRC, { document, window, console });
const sc = FIX.scenarios.filter((s) => s.id === "first-above")[0];
const v = window.SatMapsObsFacet.buildView(sc.doc, FIX.symbol, { nowMs: Date.parse(sc.now_iso), row: FIX.row, lv: { pivot: FIX.levels.trigger, stop: FIX.levels.invalidation, target: null, px: FIX.row.px } });
console.log("ribbon:", JSON.stringify(v.ribbon));
const r = window.SatMapsObsFacet.renderInto(new El("div"), v, window.SatMapsObsFacet.readStore(sc.doc));
function walk(n, out) { out = out || []; out.push(n); (n.children || []).forEach((c) => walk(c, out)); return out; }
const all = walk(r);
const cls = all.filter((n) => /is-cur|is-nev/.test(n.className)).map((n) => n.className + " => " + n.textContent);
console.log("ribbon-classed nodes:", JSON.stringify(cls, null, 1));
