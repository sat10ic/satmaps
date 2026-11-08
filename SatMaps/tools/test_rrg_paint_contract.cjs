#!/usr/bin/env node
"use strict";

// Run the real RRG painter against recording canvas/DOM stubs for Day and Night.
// This checks paint contracts and composited label contrast, not payload analytics.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const app = fs.readFileSync(path.join(root, "ui/js/app.js"), "utf8");
const exploreCopy = fs.readFileSync(path.join(root, "ui/js/explore.js"), "utf8");
const appCss = fs.readFileSync(path.join(root, "ui/css/app.css"), "utf8");
const heroCss = fs.readFileSync(path.join(root, "ui/css/hero.css"), "utf8");
assert(exploreCopy.includes("Relative Rotation Graph vs the equal-weight universe composite (bhavcopy)"),
  "RRG guidance names its published equal-weight universe benchmark, not an unavailable NIFTY 50 series");
assert(/\.rrg-multiples\[hidden\]\s*\{\s*display\s*:\s*none\s*;/.test(appCss),
  "small-multiples author display does not override the collapsed hidden state");
assert(/html\[data-theme="signal"\]\[data-edition="night"\] \.rrg-mini\s*\{[^}]*background:\s*var\(--sig-paper\)[^}]*border-color:\s*var\(--sig-ink\)/s.test(heroCss) &&
  /html\[data-theme="signal"\]\[data-edition="night"\] \.rrg-mini-cap\s*\{\s*color:\s*var\(--sig-ink\)/s.test(heroCss),
  "Night small multiples pair light semantic ink with the existing dark semantic paper");
const helperStart = app.indexOf("function validRrgPoint(point) {");
const helperEnd = app.indexOf("\nlet RRG_TAIL_PLAY_RAF", helperStart);
assert(helperStart >= 0 && helperEnd > helperStart, "shared RRG payload validator source boundary must be present");
const validators = app.slice(helperStart, helperEnd);
const selectStart = app.indexOf("function selectRrgSector(name) {");
const selectEnd = app.indexOf("\nfunction drawRrg(frameCount)", selectStart);
assert(selectStart >= 0 && selectEnd > selectStart, "RRG sector selection source boundary must be present");
const selectRrgSector = app.slice(selectStart, selectEnd);
const start = app.indexOf("function drawRrg(frameCount) {");
const end = app.indexOf("\n// Screen 2:", start);
assert(start >= 0 && end > start, "drawRrg source boundary must be present");
const drawRrg = app.slice(start, end);
const multiplesStart = app.indexOf("function drawRrgMultiples() {");
const multiplesEnd = app.indexOf("\nfunction ", multiplesStart + 1);
assert(multiplesStart >= 0 && multiplesEnd > multiplesStart, "drawRrgMultiples source boundary must be present");
const drawRrgMultiples = app.slice(multiplesStart, multiplesEnd);

const parseHex = (s) => {
  const m = /^#([0-9a-f]{6})$/i.exec(s);
  return m ? [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)) : null;
};
function parseColor(s) {
  const h = parseHex(s);
  if (h) return [...h, 1];
  const m = /^rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)$/.exec(String(s));
  return m ? [Number(m[1]), Number(m[2]), Number(m[3]), Number(m[4])] : null;
}
function over(fg, bg) {
  const a = fg[3];
  return [0, 1, 2].map((i) => Math.round(fg[i] * a + bg[i] * (1 - a)));
}
function contrast(fg, bg) {
  const lum = (c) => {
    const v = c.map((x) => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  };
  const a = lum(fg), b = lum(bg);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

function run(edition, frameCount, options = {}) {
  const night = edition === "night";
  const ink = night ? "#F4F1EA" : "#121212";
  const paper = night ? "#1D1D1D" : "#FFFDF7";
  const pageBg = night ? "#121212" : "#F4F1EA";
  const ops = [];
  let pathOps = [];
  const ctx = {
    fillStyle: "#000", strokeStyle: "#000", font: "10px sans-serif", globalAlpha: 1,
    setTransform() {}, clearRect() {}, beginPath() { pathOps = []; }, closePath() {},
    moveTo(x, y) { pathOps.push(["M", x, y]); },
    lineTo(x, y) { pathOps.push(["L", x, y]); },
    arc(x, y, radius) { ops.push({ type: "arc", x, y, radius, color: this.fillStyle }); },
    fill() { ops.push({ type: "fill", color: this.fillStyle, points: pathOps.slice() }); },
    stroke() { ops.push({ type: "path", color: this.strokeStyle, alpha: this.globalAlpha, points: pathOps.slice() }); },
    measureText(text) { return { width: String(text).length * 6 }; },
    fillRect(x, y, w, h) { ops.push({ type: "rect", x, y, w, h, color: this.fillStyle }); },
    strokeRect(x, y, w, h) { ops.push({ type: "strokeRect", x, y, w, h, color: this.strokeStyle }); },
    fillText(text, x, y) { ops.push({ type: "text", text: String(text), x, y, color: this.fillStyle, font: this.font }); },
  };
  const attrs = {};
  const canvas = { clientWidth: 640, clientHeight: 420, width: 0, height: 0, getContext: () => ctx,
    setAttribute(name, value) { attrs[name] = value; } };
  const note = { textContent: "" };
  const tbody = { innerHTML: "", children: [], appendChild(row) { this.children.push(row); } };
  const legend = { innerHTML: "" };
  const nodes = { rrg: canvas, rrgnote: note, rrgtable: { querySelector: () => tbody }, "rrg-legend": legend };
  const tokens = { "--sig-ink": ink, "--ink-1": ink, "--sig-paper": paper, "--surface-1": paper,
    "--sig-blue": "#2C5CFF", "--info": "#2C5CFF" };
  const document = { documentElement: { dataset: { edition }, getAttribute: () => "signal" },
    getElementById: (id) => nodes[id] || null,
    querySelector: (selector) => selector === "#rrgtable tbody" ? tbody : null,
    createElement: () => ({ innerHTML: "" }) };
  const tail = Array.from({ length: 6 }, (_, i) => ({ x: 95 + i, y: 94 + i }));
  const defaultSectors = [{
    sector: "Fixture Sector", tail,
    quadrant: "LAGGING", x: 100, y: 99, angle: -45, members: 4,
  }];
  const DATA = { rrg: { sectors: options.sectors === undefined ? defaultSectors : options.sectors,
    benchmark: "NIFTY 500", tails: options.tails === undefined ? 6 : options.tails,
    excludedSymbols: 0, excludedSectors: 0 } };
  if (options.omitSectors) delete DATA.rrg.sectors;
  const sandbox = {
    DATA, document, window: { devicePixelRatio: 1 },
    getComputedStyle: () => ({ getPropertyValue: (key) => tokens[key] || "" }),
    sectorColour: (name) => name === "Fixture Sector" ? "#5FB892" : "#D18A31",
    RRG_SELECTED_SECTOR: options.selectedSector || null,
    Math, Number, String,
  };
  vm.runInNewContext(validators + "\n" + drawRrg + "\ndrawRrg(" + (frameCount === undefined ? "undefined" : String(frameCount)) + ");", sandbox, { filename: "drawRrg fixture" });
  return { ops, ink, paper, pageBg, note: note.textContent, tableRows: tbody.children.length,
    tableHtml: tbody.children.map((row) => row.innerHTML).join(""), tail, attrs };
}

function runMultiples(sectors, edition = "day") {
  const wrappers = [];
  const ctx = { clearRect() {}, beginPath() {}, moveTo() {}, lineTo() {}, stroke() {}, arc() {}, fill() {},
    fillText(text) { this.labels.push({ text: String(text), color: this.fillStyle, font: this.font }); }, labels: [] };
  const wrap = { children: [], set innerHTML(_value) { this.children = []; }, appendChild(node) { this.children.push(node); } };
  const document = { getElementById: (id) => id === "rrg-multiples" ? wrap : null,
    createElement(tag) {
      const node = { tagName: tag.toUpperCase(), children: [], appendChild(child) { this.children.push(child); } };
      if (tag === "canvas") node.getContext = () => ctx;
      wrappers.push(node);
      return node;
    } };
  const ink = edition === "night" ? "#F4F1EA" : "#121212";
  const sandbox = { DATA: { rrg: { sectors } }, document, Math,
    getComputedStyle: () => ({ getPropertyValue: (name) => name === "--sig-ink" ? ink : "" }),
    sectorColour: () => "#2C5CFF" };
  vm.runInNewContext(validators + "\n" + drawRrgMultiples + "\ndrawRrgMultiples();", sandbox, { filename: "RRG multiples fixture" });
  return { panels: wrap.children, labels: ctx.labels };
}

const selected = run("day", undefined, { selectedSector: "Selected Sector", sectors: [
  { sector: "Selected Sector", tail: [{ x: 98, y: 99 }, { x: 100, y: 101 }], quadrant: "LEADING", x: 100, y: 101, members: 5 },
  { sector: "Other Sector", tail: [{ x: 99, y: 98 }, { x: 101, y: 100 }], quadrant: "WEAKENING", x: 101, y: 100, members: 3 },
] });
assert(selected.ops.some((op) => op.type === "path" && op.color === "#2C5CFF"),
  "the explicitly selected sector path uses semantic blue selection ink");
assert(selected.ops.some((op) => op.type === "path" && op.color === "#D18A31"),
  "unselected sector paths retain their identity colors");
assert(selected.ops.some((op) => op.type === "arc" && op.color === "#2C5CFF"),
  "the selected latest point shares the selection color");
assert(selected.tableHtml.includes('data-rrg-sector="Selected Sector"') && selected.tableHtml.includes('aria-pressed="true"'),
  "sector table exposes the selected identity as a native pressed button");
assert(selected.tableHtml.includes('data-rrg-sector="Other Sector"') && selected.tableHtml.includes('aria-pressed="false"'),
  "other sector identities remain independently selectable");

let selectionRedraws = 0;
const selectionState = { RRG_SELECTED_SECTOR: null,
  DATA: { rrg: { sectors: [
    { sector: "Alpha", x: 100, y: 100, tail: [{ x: 100, y: 100 }] },
    { sector: "Beta", x: 101, y: 99, tail: [{ x: 101, y: 99 }] },
  ] } },
  drawRrg() { selectionRedraws++; } };
vm.runInNewContext(validators + "\n" + selectRrgSector + "\nselectRrgSector('Beta');", selectionState, { filename: "RRG selection fixture" });
assert.strictEqual(selectionState.RRG_SELECTED_SECTOR, "Beta", "a valid sector selection stores its exact identity");
assert.strictEqual(selectionRedraws, 1, "selecting a sector repaints without changing any payload values");
vm.runInNewContext("selectRrgSector('Missing');", selectionState, { filename: "RRG invalid selection fixture" });
assert.strictEqual(selectionState.RRG_SELECTED_SECTOR, "Beta", "an unavailable sector cannot replace the selected identity");
assert.strictEqual(selectionRedraws, 1, "an invalid sector selection does not trigger a paint");

for (const edition of ["day", "night"]) {
  const result = run(edition);
  const expectedInk = edition === "night" ? "#F4F1EA" : "#121212";
  const expectedPaper = edition === "night" ? "#1D1D1D" : "#FFFDF7";
  const quadrantTexts = result.ops.filter((o) => o.type === "text" && ["LEADING", "IMPROVING", "LAGGING", "WEAKENING"].includes(o.text));
  const allEssentialText = result.ops.filter((o) => o.type === "text");
  assert.strictEqual(quadrantTexts.length, 4, `${edition}: all four quadrant labels are painted`);
  assert(allEssentialText.every((o) => o.color === expectedInk), `${edition}: all canvas text uses semantic axis ink`);
  assert(allEssentialText.every((o) => Number.parseFloat(o.font) >= 11), `${edition}: all canvas text has >=11px declared size`);
  assert.strictEqual(result.tableRows, 1, `${edition}: sector identity also reaches the adjacent table`);
  const qFills = result.ops.filter((o) => o.type === "rect" && o.color.startsWith("rgba("));
  assert.strictEqual(qFills.length, 4, `${edition}: four quadrant color fills are painted`);
  assert(qFills.every((rect) => {
    const fill = parseColor(rect.color), bg = parseHex(result.pageBg), fg = parseHex(expectedInk);
    return fill && bg && fg && contrast(fg, over(fill, bg)) >= 4.5;
  }), `${edition}: each quadrant label ink is >=4.5:1 against its actual translucent fill over canvas background`);
  const paperPlates = result.ops.filter((o) => o.type === "rect" && o.color === expectedPaper);
  assert(paperPlates.length >= 2, `${edition}: axis/sector label plates use the active paper token`);
  assert(parseHex(expectedInk) && parseHex(expectedPaper) && contrast(parseHex(expectedInk), parseHex(expectedPaper)) >= 4.5,
    `${edition}: axis/sector text contrasts with its paper plate`);
  console.log(`${edition}: RRG ${allEssentialText.length} canvas labels, 4 quadrants, semantic ink/paper and contrast contracts passed`);
}

function tailSegments(result) {
  return result.ops.filter((o) => o.type === "path" && o.color === "#5FB892")
    .reduce((sum, o) => sum + o.points.filter((p) => p[0] === "L").length, 0);
}
const fullTail = run("day");
const threePointTail = run("day", 3);
const onePointTail = run("day", 1);
assert.strictEqual(tailSegments(fullTail), 5, "default RRG remains the complete six-session tail");
assert.strictEqual(tailSegments(threePointTail), 2, "three-frame reveal draws only the last three dated points");
assert.strictEqual(tailSegments(onePointTail), 0, "first reveal frame shows the current point without a false connecting segment");
const arrowhead = (result) => result.ops.find((op) => op.type === "fill" && op.points.length === 3 && op.points[0][0] === "M");
const finalSegment = fullTail.ops.filter((op) => op.type === "path" && op.color === "#5FB892" && op.points.length === 2).at(-1);
const arrow = arrowhead(fullTail);
assert(arrow && finalSegment, "full RRG tail paints a heading arrow after its final segment");
const [previous, latest] = finalSegment.points;
const [_, tipX, tipY] = arrow.points[0];
assert((tipX - latest[1]) * (latest[1] - previous[1]) + (tipY - latest[2]) * (latest[2] - previous[2]) > 0,
  "heading arrow tip extends forward along the latest tail vector");
assert.strictEqual(arrowhead(onePointTail), undefined, "single-point reveal has no fabricated heading arrow");
const tip = (result) => result.ops.find((o) => o.type === "arc" && o.radius === 5.5);
assert.deepStrictEqual([tip(onePointTail).x, tip(onePointTail).y], [tip(fullTail).x, tip(fullTail).y],
  "every reveal frame keeps the actual latest point fixed while extending its tail backward");
assert(threePointTail.note.includes("3 of 6 sessions"), "RRG reveal announces its visible historical depth");
const staleMetadata = run("day", 3, { tails: 10 });
assert(staleMetadata.note.includes("showing 3 of 6 sessions"), "painted session count follows available points, not stale payload metadata");
assert(staleMetadata.attrs["aria-label"].includes("final 6 available sessions"), "accessible summary uses the actual available tail depth");
for (const malformed of [run("day", undefined, { omitSectors: true }), run("day", undefined, { sectors: [null, { tail: null }] })]) {
  assert.strictEqual(malformed.tableRows, 0, "missing or malformed sector entries degrade to an empty chart instead of throwing");
  assert(malformed.ops.some((op) => op.type === "text" && op.text.includes("No RRG history available")),
    "missing or malformed tail has a named visible state");
}
const invalidCoordinates = run("day", undefined, { sectors: [{ sector: "Valid", x: 100, y: 101, tail: [
  null, { x: null, y: 1 }, { x: "", y: 3 }, { x: 2, y: undefined },
]}] });
assert.strictEqual(invalidCoordinates.tableRows, 0, "null/blank/missing coordinates are not coerced into RRG observations");
assert(invalidCoordinates.ops.some((op) => op.type === "text" && op.text.includes("No RRG history available")),
  "invalid-only point history is explicitly unavailable instead of a fabricated origin");
for (const current of [
  { x: null, y: 101 }, { x: "", y: 101 }, { y: 101 }, { x: 100, y: "101" },
]) {
  const invalidCurrent = run("day", undefined, { sectors: [{ sector: "Tail without current coordinates",
    tail: [{ x: 99, y: 100 }, { x: 100, y: 101 }], ...current }] });
  assert.strictEqual(invalidCurrent.tableRows, 0,
    "a valid tail without a finite numeric current endpoint is not published as a current sector row");
  assert(invalidCurrent.ops.some((op) => op.type === "text" && op.text.includes("No RRG history available")),
    "invalid current endpoints produce the existing named unavailable state without throwing");
}
const malformedMultiples = runMultiples([
  { sector: "Null x", x: null, y: 101, tail: [{ x: 99, y: 100 }, { x: 100, y: 101 }] },
  { sector: "Blank y", x: 100, y: "", tail: [{ x: 99, y: 100 }, { x: 100, y: 101 }] },
  { sector: "Missing x", y: 101, tail: [{ x: 99, y: 100 }, { x: 100, y: 101 }] },
]);
assert.strictEqual(malformedMultiples.panels.length, 0,
  "small multiples share the current-endpoint guard and cannot throw or display invalid sectors");
const validMultiples = runMultiples([{ sector: "Measured", x: 100.25, y: 99.75,
  tail: [{ x: 99.5, y: 99.25 }, { x: 100.25, y: 99.75 }] }]);
assert.strictEqual(validMultiples.panels.length, 1, "valid current sector remains available in small multiples");
assert(validMultiples.labels.some((label) => label.text === "100 / 100" && label.color === "#121212"),
  "Day small multiples retain the valid published endpoint in semantic ink on the paper panel");
const validNightMultiples = runMultiples([{ sector: "Measured", x: 100.25, y: 99.75,
  tail: [{ x: 99.5, y: 99.25 }, { x: 100.25, y: 99.75 }] }], "night");
assert(validNightMultiples.labels.some((label) => label.text === "100 / 100" && label.color === "#F4F1EA"),
  "Night small multiples use the existing light semantic ink instead of Day-only pale text");
console.log("RRG comet reveal: static default, last-point anchoring and dated depth passed");
