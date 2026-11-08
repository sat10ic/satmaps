#!/usr/bin/env node
"use strict";

// Pure renderer contract for source-backed, non-executable drawer references.
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const app = fs.readFileSync(path.join(__dirname, "..", "ui", "js", "app.js"), "utf8");
const start = app.indexOf("function mountDrawerPlanGraphics(");
if (start < 0) throw new Error("mountDrawerPlanGraphics missing");
const brace = app.indexOf("{", start);
let depth = 0, mode = "code", quote = "", escaped = false, end = brace;
const templateEnds = [];
for (; end < app.length; end++) {
  const ch = app[end];
  const next = app[end + 1];
  if (mode === "single" || mode === "double") {
    if (escaped) escaped = false;
    else if (ch === "\\") escaped = true;
    else if ((mode === "single" && ch === "'") || (mode === "double" && ch === '"')) mode = "code";
  } else if (mode === "line-comment") {
    if (ch === "\n") mode = "code";
  } else if (mode === "block-comment") {
    if (ch === "*" && next === "/") { mode = "code"; end++; }
  } else if (mode === "template") {
    if (escaped) escaped = false;
    else if (ch === "\\") escaped = true;
    else if (ch === "`") mode = "code";
    else if (ch === "$" && next === "{") { depth++; templateEnds.push(depth); mode = "code"; end++; }
  } else if (ch === "/" && next === "/") { mode = "line-comment"; end++; }
  else if (ch === "/" && next === "*") { mode = "block-comment"; end++; }
  else if (ch === "'") mode = "single";
  else if (ch === '"') mode = "double";
  else if (ch === "`") mode = "template";
  else if (ch === "{") depth++;
  else if (ch === "}") {
    depth--;
    if (templateEnds[templateEnds.length - 1] === depth + 1) { templateEnds.pop(); mode = "template"; }
    if (depth === 0) { end++; break; }
  }
}
if (depth !== 0) throw new Error("mountDrawerPlanGraphics body is unterminated");
const functionSource = `(${app.slice(start, end)})`;

function makeElement() {
  return {
    children: [], style: {}, attrs: {}, className: "", textContent: "",
    appendChild(node) { this.children.push(node); return node; },
    append(...nodes) { this.children.push(...nodes); },
    insertBefore(node) { this.children.unshift(node); return node; },
    querySelector(selector) {
      if (selector === ":scope > .ticket-viz") return null;
      if (selector === ".ticket-viz-label") return this.children.find(x => x.className === "ticket-viz-label") || null;
      return null;
    },
    setAttribute(key, value) { this.attrs[key] = String(value); },
    getAttribute(key) { return this.attrs[key] || null; }
  };
}
function renderFixture(lv, row, state) {
  const hosts = Array.from({ length: 4 }, makeElement);
  const document = { getElementById(id) { return hosts[["d-plan-entry-val", "d-plan-stop-val", "d-plan-size-val", "d-plan-exit-val"].indexOf(id)] || null; }, createElement: makeElement };
  const render = vm.runInNewContext(functionSource, { document, Number, Math, String, Array });
  render(lv, row, state, document);
  return hosts.map(host => host.children);
}
function vizByLabel(host, text) {
  return host.find(node => node.children?.some(child => child.className === "ticket-viz-label" && child.textContent.includes(text)));
}
function assert(ok, message) { if (!ok) throw new Error(message); }

const gated = renderFixture({ stopBand: "normal", distAdr: -0.56, stopPct: 2, stopAdr: 1.1 }, { clRange: 0.44 }, {
  gated: true, entryCopy: "Close Range 44% < 55% (Dump Wick)"
});
const gateViz = vizByLabel(gated[0], "Entry · gate closed");
const triggerViz = vizByLabel(gated[0], "Close ↔ trigger · context only · ±4 ADR");
const closeViz = vizByLabel(gated[0], "Close location · bar-range context only");
assert(gateViz && gateViz.children.some(x => x.textContent?.includes("Close Range 44% < 55%")), "actual gate reason must remain primary entry copy");
assert(triggerViz && triggerViz.children.some(x => x.className === "ticket-track is-entry"), "finite source trigger distance must draw its context bar");
assert(triggerViz.children.some(x => x.textContent?.includes("reference does not indicate that the gate passed")), "trigger distance must be explicitly non-verdict context");
assert(triggerViz.children.find(x => x.className === "ticket-track is-entry").children[0].style.width === "7%", "signed trigger mapping must preserve the source distance");
assert(closeViz && closeViz.children.find(x => x.className === "ticket-track is-close").children[0].style.width === "44%", "close-location bar must use the published fractional clRange");
assert(closeViz.children.some(x => x.textContent?.includes("not the gate verdict")), "close-location bar must not imply gate causality");

const missing = renderFixture({ stopBand: "normal", distAdr: null, stopPct: null, stopAdr: null }, { clRange: null }, {
  gated: true, entryCopy: "Published gate is not passed"
});
assert(vizByLabel(missing[0], "Entry · gate closed"), "missing metrics must preserve gate copy");
assert(!missing[0].some(node => node.children?.some(child => String(child.className || "").startsWith("ticket-track"))), "null metrics must not become zero-width/zero-value bars");
assert(!missing[1].some(node => node.children?.some(child => String(child.className || "").startsWith("ticket-track"))), "missing stop ADR must not become a zero-width stop reference");

const refused = renderFixture({ stopBand: "refuse", stopAdr: 3, stopPct: 27.7, sharesLiq: 29, liqCapPct: 1, refuseReason: "stop is over the width ceiling", flags: ["refuse-stop-too-wide"] }, { clRange: null }, {
  gated: true, entryCopy: "Turnover gate is closed"
});
const stopReference = vizByLabel(refused[1], "Stop distance · reference only · 0–4 ADR");
const stopTrack = stopReference?.children.find(x => x.className === "ticket-track is-stop-reference");
assert(stopTrack && stopTrack.children[0].style.width === "75%", "finite stopAdr must map to the non-executable 0–4 ADR scale");
assert(stopReference.children.some(x => x.textContent?.includes("not an active stop order")), "hatched stop reference must not imply an active order");
const overScale = renderFixture({ stopBand: "refuse", stopAdr: 5.695, stopPct: 27.7, sharesLiq: 29, liqCapPct: 1, refuseReason: "stop is over the width ceiling", flags: ["refuse-stop-too-wide"] }, { clRange: null }, {
  gated: true, entryCopy: "Turnover gate is closed"
});
const overScaleReference = vizByLabel(overScale[1], "Stop distance · reference only · 0–4 ADR");
const overScaleTrack = overScaleReference?.children.find(x => x.className === "ticket-track is-stop-reference");
assert(overScaleTrack?.children[0]?.style.width === "100%", "stop reference remains visually clamped at the declared 0–4 ADR scale");
assert(overScaleReference.children.some(x => x.textContent?.includes("5.70 ADR · beyond scale")), "a stop beyond the reference range must disclose saturation while retaining its actual value");
const sizing = vizByLabel(refused[2], "Size · withheld / capacity only");
assert(sizing && sizing.children.some(x => x.textContent?.includes("No executable share quantity")), "blocked sizing must say no executable quantity");
assert(sizing.children.some(x => x.textContent?.includes("Configured ADTV cap permits")), "ADTV remains secondary capacity, not executable shares");

console.log("drawer plan graphics contract: 15/15 pass (gate context, non-executable stop reference, saturation disclosure, and separate sizing capacity)");
