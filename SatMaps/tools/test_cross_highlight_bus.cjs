"use strict";

// Execute the real app.js bus body with only its browser boundary stubbed.
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const src = fs.readFileSync(path.join(__dirname, "..", "ui/js/app.js"), "utf8");
const marker = "function initCrossHighlightBus() {";
const start = src.indexOf(marker);
if (start < 0) throw new Error("initCrossHighlightBus not found");
let depth = 0, end = -1;
for (let i = src.indexOf("{", start); i < src.length; i++) {
  if (src[i] === "{") depth++;
  else if (src[i] === "}" && --depth === 0) { end = i + 1; break; }
}
if (end < 0) throw new Error("initCrossHighlightBus body is unbalanced");

let listeners = {};
let windowListeners = {};
let symbols = ["AERO", "TEMBO"].map(symbol => ({
  symbol,
  classes: new Set(),
  classList: { toggle(name, on) { if (on) this.owner.classes.add(name); else this.owner.classes.delete(name); }, owner: null },
  getAttribute(name) { return name === "data-symbol" ? this.symbol : null; }
}));
symbols.forEach(el => { el.classList.owner = el; el.closest = selector => selector === "[data-sym],[data-symbol]" ? el : null; });
const document = {
  visibilityState: "visible",
  addEventListener(type, fn) { (listeners[type] || (listeners[type] = [])).push(fn); },
  querySelectorAll() { return symbols; }
};
const window = { addEventListener(type, fn) { (windowListeners[type] || (windowListeners[type] = [])).push(fn); } };
const sandbox = { window, document };
vm.runInNewContext(src.slice(start, end) + "\nthis.runBus = initCrossHighlightBus;", sandbox);
const xhSet = sandbox.runBus();
let changes = [];
const unsubscribe = window.xhRegister(sym => changes.push(sym));

function assert(name, ok) {
  if (!ok) throw new Error("FAIL: " + name);
  console.log("PASS: " + name);
}
assert("bus installs pointer, keyboard focus, and tab-visibility listeners", ["mouseover", "focusin", "focusout", "pointerout", "visibilitychange"].every(k => listeners[k]?.length === 1) && windowListeners.blur?.length === 1);
assert("register synchronizes the current null state", changes.length === 1 && changes[0] === null);
listeners.focusin[0]({ target: symbols[0] });
assert("focusin publishes the focused symbol", changes.at(-1) === "AERO");
assert("nonmatching DOM symbol is dimmed while matching stays clear", !symbols[0].classes.has("xh-dim") && symbols[1].classes.has("xh-dim"));
listeners.focusout[0]({ relatedTarget: symbols[1] });
assert("focusout transfers highlight to the next focused symbol", changes.at(-1) === "TEMBO" && symbols[0].classes.has("xh-dim") && !symbols[1].classes.has("xh-dim"));
listeners.focusout[0]({ relatedTarget: null });
assert("focus leaving symbol content clears dim state", changes.at(-1) === null && symbols.every(el => !el.classes.has("xh-dim")));
listeners.pointerout[0]({ relatedTarget: null });
assert("pointer leaving the document clears cross-highlight", changes.at(-1) === null);
document.visibilityState = "hidden";
listeners.visibilitychange[0]();
assert("hidden-tab transition clears cross-highlight", changes.at(-1) === null);
document.visibilityState = "visible";
windowListeners.blur[0]();
assert("window blur clears cross-highlight", changes.at(-1) === null);
listeners.mouseover[0]({ target: symbols[1] });
const n = changes.length;
xhSet("TEMBO");
assert("same-symbol publish is idempotent", changes.length === n);
assert("conditional clear cannot erase a newer surface selection", window.xhClearIf("AERO") === false && changes.at(-1) === "TEMBO");
assert("conditional clear releases only its matching source symbol", window.xhClearIf("TEMBO") === true && changes.at(-1) === null);
const beforeUnsubscribe = changes.length;
assert("registration disposer removes callback", unsubscribe() === true);
xhSet("AERO");
assert("unsubscribed callback receives no later state", changes.length === beforeUnsubscribe);
assert("bus initialization is idempotent", sandbox.runBus() === xhSet && listeners.mouseover.length === 1);
const exploreSrc = fs.readFileSync(path.join(__dirname, "..", "ui/js/explore.js"), "utf8");
assert("Explore route transition clears stale cross-highlight before replacing screens", /function go\(screen\)\s*\{\s*if \(typeof window\.xhSet === "function"\) window\.xhSet\(null\);/.test(exploreSrc));
console.log("cross-highlight bus: 16 assertions passed");
