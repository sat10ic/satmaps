/* temp: dump the rendered Health block text */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
class Node {
  constructor(tag) {
    this.tagName = String(tag || "").toUpperCase();
    this.children = []; this.attrs = {}; this._text = null; this.style = {};
    this.classList = { add(){}, remove(){}, contains(){return false;}, toggle(){} };
    this.dataset = {}; this._listeners = {};
  }
  set className(v) { this._cls = String(v || ""); } get className() { return this._cls || ""; }
  get title() { return this.attrs.title === undefined ? "" : this.attrs.title; }
  set title(v) { this.attrs.title = String(v); }
  set textContent(v) { this._text = v === undefined || v === null ? "" : String(v); this.children = []; }
  get textContent() { return this.children.length ? this.children.map((c) => c.textContent).join(" ") : (this._text === null ? "" : this._text); }
  set innerHTML(v) { this._html = String(v); } get innerHTML() { return this._html === undefined ? "" : this._html; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k] === undefined ? null : this.attrs[k]; }
  hasAttribute(k) { return this.attrs[k] !== undefined; }
  removeAttribute(k) { delete this.attrs[k]; }
  appendChild(c) { this.children.push(c); c.parentNode = this; return c; }
  replaceChildren(...cs) { this.children = cs; }
  insertBefore(c) { this.children.push(c); return c; }
  addEventListener() {} dispatch() {} querySelector() { return null; } querySelectorAll() { return []; } focus() {}
}
const store = {};
global.window = { STATE: { selectedSymbol: "COFORGE" }, localStorage: { getItem: () => null, setItem() {}, removeItem() {} }, dispatchEvent: () => {}, CustomEvent: function () {} };
global.document = {
  createElement: (t) => new Node(t), createElementNS: (ns, t) => new Node(t),
  createTextNode: (t) => { const n = new Node("#text"); n.textContent = t; return n; },
  getElementById: () => null, querySelector: () => null, querySelectorAll: () => [],
  addEventListener() {}, removeEventListener() {}, body: new Node("body"), documentElement: new Node("html"),
};
global.setTimeout = () => 0; global.clearTimeout = () => {};
new Function("window", "document", fs.readFileSync(path.join(REPO, "ui/js/analyst.js"), "utf8"))(global.window, global.document);
const SA = global.window.SatMapsAnalyst;
const docs = JSON.parse(fs.readFileSync(path.join(REPO, "tools/s70_fixtures.json"), "utf8"));
const d = docs.ready;
global.window.__SATMAPS_S69_PACK__ = d.pack;
global.window.__SATMAPS_S69_REPORT__ = d.report;
global.window.__SATMAPS_BUILD_HASH__ = d.build_hash;
console.log(JSON.stringify(SA.healthBlock().textContent));