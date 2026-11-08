#!/usr/bin/env node
"use strict";

// Regression for a primary tab clicked before app.js initializes lexical STATE.
// Execute the real explore.js go() source in a minimal DOM/storage context with
// STATE deliberately absent; boot later reads satmaps_view from localStorage.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const root = path.resolve(__dirname, "..");
const explore = fs.readFileSync(path.join(root, "ui", "js", "explore.js"), "utf8");
const app = fs.readFileSync(path.join(root, "ui", "js", "app.js"), "utf8");
const todayJs = fs.readFileSync(path.join(root, "ui", "js", "today.js"), "utf8");
/* The slice starts at publishScreen, not at go: go() publishes the active route on
   <html> through that helper, and the harness must run the real implementation rather
   than a stub, otherwise the data-screen write is never exercised. */
const start = explore.indexOf("function publishScreen(screen) {");
const end = explore.indexOf("\n  function goToday()", start);
assert(start >= 0 && end > start, "Explore publishScreen+go source boundary exists");
assert(explore.indexOf("function go(screen) {", start) < end, "the slice carries go() as well as publishScreen()");
const goSource = explore.slice(start, end);
assert(/localStorage\.getItem\("satmaps_view"\)/.test(app), "app boot hydrates STATE.view from persisted satmaps_view");
assert(/if \(!screen \|\| screen === "today"\) return "cards";[\s\S]*?if \(!stored\) return "cards";/.test(app), "app boot only defaults to Cards when no Explore view was persisted");
assert(/if \(todayScreenActive\(\)\) \{ t\.style\.display = ""; window\.renderToday\(t\); \}[\s\S]{0,50}else t\.style\.display = "none";/.test(app), "app boot does not reopen Today over a stored Explore route");
const bootStart = app.indexOf("function renderBootScreen() {");
const bootEnd = app.indexOf("\n}", bootStart);
assert(bootStart >= 0 && bootEnd > bootStart, "app has a testable boot-screen restoration function");
const bootSource = app.slice(bootStart, bootEnd + 2);
const bootInvocation = app.lastIndexOf("try { renderBootScreen(); }");
assert(bootInvocation > app.indexOf("const TRACK_CACHE =") && bootInvocation > app.indexOf("const TRACK_UI ="), "boot route restoration runs after Track cache and UI lexical initialization");
assert(bootInvocation > app.indexOf("window.SatMapsExplain ="), "boot route restoration runs after the module's final initialization block");
const bootCalls = [];
const restored = vm.runInNewContext(`${bootSource}\nrenderBootScreen;`, {
  window: { SATMAPS_EXPLORE: { currentScreen: () => "breadth", go: screen => bootCalls.push(["go", screen]) } },
  render: () => bootCalls.push(["render"])
})();
assert.strictEqual(restored, "explore", "boot chooses the persisted non-Today route");
assert.deepStrictEqual(JSON.parse(JSON.stringify(bootCalls)), [["go", "breadth"]], "boot delegates shell/layout restoration exactly once and does not double-render");
const todayCalls = [];
const todayBoot = vm.runInNewContext(`${bootSource}\nrenderBootScreen;`, {
  window: { SATMAPS_EXPLORE: { currentScreen: () => "today", go: screen => todayCalls.push(["go", screen]) } },
  render: () => todayCalls.push(["render"])
})();
assert.strictEqual(todayBoot, "today", "default Today boot remains the existing render path");
assert.deepStrictEqual(JSON.parse(JSON.stringify(todayCalls)), [["render"]], "Today boot retains one normal render");
assert(/const isToday = !E \|\| typeof E\.currentScreen !== "function" \|\| E\.currentScreen\(\) === "today";[\s\S]{0,100}if \(!isToday\) \{\s*t\.style\.display = "none";\s*return true;/.test(todayJs), "late Today painter preserves an already-selected Explore route");

const routes = [
  ["breadth", "breadthwrap", "breadth"],
  ["market", "map", "map"],
  ["setups", "radarwrap", "radar"],
  ["record", "trackwrap", "track"]
];
for (const [screen, hostId, view] of routes) {
  const values = new Map();
  const hosts = Object.fromEntries(routes.map(([, id]) => [id, { style: { display: "none" }, children: [], querySelector: () => null }]));
  const layout = { classList: { remove() {}, add() {}, toggle() {} } };
  const cardsHero = { style: { display: "" } };
  const today = { style: { display: "block" } };
  /* <html> carries the active route for app.css's band-hiding rule. The stub used to
     omit documentElement entirely, which was masked by explore.js wrapping the write;
     it is provided here so each route's attribute write is actually exercised. */
  const htmlEl = { dataset: {} };
  const document = {
    documentElement: htmlEl,
    getElementById(id) {
      if (id === "today-hero-layout") return layout;
      if (id === "cards-hero") return cardsHero;
      if (id === "today") return today;
      return hosts[id] || null;
    }
  };
  const screens = Object.fromEntries(routes.map(([key, id, routeView]) => [key, { host: id, view: routeView }]));
  const ctx = {
    document,
    window: {},
    SCREENS: screens,
    localStorage: { setItem: (k, v) => values.set(k, String(v)) },
    hideAll: () => Object.values(hosts).forEach(h => { h.style.display = "none"; }),
    mountPurpose() {}, showMissing() {}, wipe() {}, focusScreen() {}, syncPrimaryNav() {}
  };
  const invoke = vm.runInNewContext(`${goSource}\ngo;`, ctx, { filename: "explore.js:go" });
  assert.strictEqual(typeof STATE, "undefined", "test context keeps app STATE uninitialized");
  invoke(screen);
  assert.strictEqual(values.get("satmaps_screen"), screen, `${screen}: accepted route persists screen`);
  assert.strictEqual(values.get("satmaps_view"), view, `${screen}: accepted route persists matching view before app boot`);
  assert.strictEqual(hosts[hostId].style.display, "", `${screen}: route host becomes visible`);
  assert.strictEqual(today.style.display, "none", `${screen}: Today is exclusive`);
  assert.strictEqual(htmlEl.dataset.screen, screen,
    `${screen}: the active route is published on <html> so app.css hides the unrelated bands above it`);
}
console.log(`early Explore route intent: ${routes.length}/${routes.length}; boot route selection: 2/2 pass`);
