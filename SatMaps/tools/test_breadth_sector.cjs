#!/usr/bin/env node
/**
 * tools/test_breadth_sector.cjs — Part B, task P3-33 (design/DESIGN_UPLIFT_V1_2026-09-23.md §B4).
 * Node-only: no browser, no build. It loads ui/js/breadth_command.js in plain Node
 * (the module guards every browser global) with the same stub DOM the Phase-6
 * harness uses, builds the real breadth screen from the REAL payload, and asserts
 * the sector participation strip against an INDEPENDENT re-implementation written
 * in this file.
 *
 * What is asserted
 *   1. the colour scale, hand-worked: 0% → #f0616d, 50% → #414554, 100% → #3fbf7f,
 *      plus the two half-midpoints (25% → rgb(153,83,97), 75% → rgb(64,130,106)),
 *      clamping outside 0..100 and null → NO colour (the hatched class);
 *   2. sorting: rows by the latest KNOWN value, descending, null-last, name ties
 *      broken alphabetically — including the payload's own case where the LAST
 *      column is null for every sector;
 *   3. the real payload: 12 rows × 60 columns built from DATA.breadth.sectorAbove50,
 *      EVERY cell's data-pct and drawn background vs the independent computation
 *      (720 cells), the latest % text, the hover text, the caption, the canvas
 *      count (still 7 — no 8th), and the scrub cursor's column.
 *
 * Run:  node tools/test_breadth_sector.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const MOD = path.join(REPO, "ui/js/breadth_command.js");
const ARTIFACT = path.join(REPO, "market_map_2026-09-22.html");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}
function section(t) { console.log("\n=== " + t + " ==="); }
function eqJson(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

// ── stub DOM (the same shape tools/breadth_command_test.cjs uses) ───────────
function makeEl(tag, cls) {
  const kids = [];
  const el = {
    tagName: String(tag).toUpperCase(), className: cls || "", style: {}, children: kids,
    hidden: false, textContent: "", title: "", attrs: {}, listeners: {}, value: "",
    clientWidth: 0, clientHeight: 0, parentNode: null,
    classList: {
      add(c) { if (!el.classList.contains(c)) el.className = (el.className + " " + c).trim(); },
      remove(c) { el.className = el.className.split(" ").filter((x) => x && x !== c).join(" "); },
      contains(c) { return el.className.split(" ").indexOf(c) >= 0; },
      toggle(c, on) { const want = (on === undefined) ? !el.classList.contains(c) : !!on; if (want) el.classList.add(c); else el.classList.remove(c); }
    },
    setAttribute(k, v) { el.attrs[k] = v; },
    getAttribute(k) { return el.attrs[k]; },
    appendChild(c) { kids.push(c); c.parentNode = el; return c; },
    removeChild(c) { const i = kids.indexOf(c); if (i >= 0) kids.splice(i, 1); c.parentNode = null; return c; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    addEventListener(t, fn) { (el.listeners[t] || (el.listeners[t] = [])).push(fn); },
    removeEventListener(t, fn) { const a = el.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
    getBoundingClientRect() { return { left: 0, top: 0, width: 1440, height: 600 }; },
    focus() {}
  };
  let html = "";
  Object.defineProperty(el, "innerHTML", {
    get() { return html; },
    set(v) { html = String(v); if (html === "") kids.length = 0; }
  });
  if (String(tag).toLowerCase() === "canvas") {
    el.ctx = { ops: [], clearRect() {}, save() {}, restore() {}, beginPath() {}, moveTo() {}, lineTo() {}, stroke() {}, fill() {}, arc() {}, fillText() {}, setTransform() {}, quadraticCurveTo() {}, closePath() {}, fillRect() {}, rect() {} };
    el.width = 0; el.height = 0;
    el.getContext = () => el.ctx;
  }
  return el;
}
const documentStub = {
  body: makeEl("body"), documentElement: makeEl("html"), activeElement: { tagName: "BODY" }, listeners: {},
  createElement: (t) => makeEl(t),
  getElementById() { return null; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  addEventListener(t, fn) { (documentStub.listeners[t] || (documentStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = documentStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); }
};
const winStub = {
  devicePixelRatio: 1, innerWidth: 1440, innerHeight: 900, listeners: {},
  addEventListener(t, fn) { (winStub.listeners[t] || (winStub.listeners[t] = [])).push(fn); },
  removeEventListener(t, fn) { const a = winStub.listeners[t] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); }
};
global.window = winStub;
global.document = documentStub;
const M = require(path.join(REPO, "ui/js/motion.js"));
winStub.SatMapsMotion = M;

const BC = require(MOD);

// ── 1. the colour scale, re-implemented HERE and worked by hand ─────────────
// The design's scale (DESIGN_UPLIFT §B4): #f0616d at 0% → #414554 at 50% → #3fbf7f
// at 100%, linear inside each half, rounded per channel.
//   #f0616d = (240, 97,109)   #414554 = (65, 69, 84)   #3fbf7f = (63,191,127)
//   25%  → t = 0.5 in [0..50]:  240+(65−240)/2 = 152.5 → 153 ; 97+(69−97)/2 = 83 ; 109+(84−109)/2 = 96.5 → 97
//   75%  → t = 0.5 in [50..100]: 65+(63−65)/2 = 64 ; 69+(191−69)/2 = 130 ; 84+(127−84)/2 = 105.5 → 106
function expectedCss(pct) {
  if (pct === null || pct === undefined || !isFinite(pct)) return null;
  const p = Math.max(0, Math.min(100, pct));
  const stops = [[0, 240, 97, 109], [50, 65, 69, 84], [100, 63, 191, 127]];
  const half = p > 50 ? 1 : 0;
  const [at0, r0, g0, b0] = stops[half];
  const [at1, r1, g1, b1] = stops[half + 1];
  const t = (p - at0) / (at1 - at0);
  const r = Math.round(r0 + (r1 - r0) * t), g = Math.round(g0 + (g1 - g0) * t), b = Math.round(b0 + (b1 - b0) * t);
  return "rgb(" + r + "," + g + "," + b + ")";
}

console.log("test_breadth_sector.cjs — Part B §B4 (the sector participation strip)");

section("the colour scale (hand-worked anchors + clamp + null)");
const HAND = [[0, "rgb(240,97,109)"], [25, "rgb(153,83,97)"], [50, "rgb(65,69,84)"], [75, "rgb(64,130,106)"], [100, "rgb(63,191,127)"]];
let handOk = true, handDetail = [];
for (const [pct, want] of HAND) {
  const got = BC.sectorCellColour(pct);
  const ok = !!got && got.css === want;
  if (!ok) handOk = false;
  handDetail.push(pct + "%→" + (got ? got.css : "null"));
}
check("scale: the five hand-worked anchors", handOk, handDetail.join(" "));
check("scale: 0% is the design's red end", BC.sectorCellColour(0).rgb.join(",") === "240,97,109");
check("scale: 50% is the design's neutral", BC.sectorCellColour(50).rgb.join(",") === "65,69,84");
check("scale: 100% is the design's green end", BC.sectorCellColour(100).rgb.join(",") === "63,191,127");
check("scale: below 0 clamps to the red end", BC.sectorCellColour(-5).css === expectedCss(0));
check("scale: above 100 clamps to the green end", BC.sectorCellColour(120).css === expectedCss(100));
check("scale: null / undefined / NaN → NO colour (the hatched class)", BC.sectorCellColour(null) === null && BC.sectorCellColour(undefined) === null && BC.sectorCellColour(NaN) === null);
check("scale: each half is monotone per channel (no sign flip inside a half)",
  (() => {
    let ok = true;
    // first half (0..50): r 240→65, g 97→69, b 109→84 — all falling
    for (let p = 0; p < 50; p++) {
      const a = BC.sectorCellColour(p).rgb, b = BC.sectorCellColour(p + 1).rgb;
      if (!(a[0] >= b[0] && a[1] >= b[1] && a[2] >= b[2])) ok = false;
    }
    // second half (50..100): g 69→191 and b 84→127 rising, r 65→63 falling
    for (let p = 50; p < 100; p++) {
      const a = BC.sectorCellColour(p).rgb, b = BC.sectorCellColour(p + 1).rgb;
      if (!(b[1] >= a[1] && b[2] >= a[2] && a[0] >= b[0])) ok = false;
    }
    return ok;
  })());
check("scale: the green channel bottoms out exactly at the 50% neutral",
  BC.sectorCellColour(50).rgb[1] === 69 && BC.sectorCellColour(49).rgb[1] > 69 && BC.sectorCellColour(51).rgb[1] > 69);

section("sorting (latest KNOWN value, descending, null-last, name tie-break)");
const FIX = {
  dates: ["d1", "d2", "d3"],
  sectors: {
    "Alpha": [10, 20, null],      // latest known = 20 @ d2
    "Beta": [30, 40, 50],         // latest known = 50 @ d3
    "Gamma": [null, null, null],  // nothing known
    "Delta": [40, 40, 40],        // 40
    "Epsilon": [40, 40, null]     // 40 (tie with Delta → name order)
  },
  n: { "Alpha": 10, "Beta": 20, "Gamma": 0, "Delta": 30, "Epsilon": 40 }
};
const frows = BC.sectorRows(FIX);
check("sort: order is Beta, Delta, Epsilon, Alpha, Gamma", eqJson(frows.map((r) => r.name), ["Beta", "Delta", "Epsilon", "Alpha", "Gamma"]),
  frows.map((r) => r.name + ":" + r.pct).join(" "));
check("sort: the last column being null does NOT decide the order", BC.sectorRows(FIX).filter((r) => r.name === "Alpha")[0].pct === 20);
check("sort: a sector with no known cell is kept, sorted last", frows[4].name === "Gamma" && frows[4].pct === null && frows[4].i === -1);
check("sort: latest index is the KNOWN cell's index", frows[0].i === 2 && frows[3].i === 1);
check("sort: n is carried through", frows[0].n === 20 && frows[4].n === 0);
check("sort: an empty / missing payload → no rows, no crash", BC.sectorRows(null).length === 0 && BC.sectorRows({}).length === 0);
check("sectorLatest: returns the last non-null", eqJson(BC.sectorLatest(FIX, "Alpha"), { pct: 20, i: 1 }));

// ── 2. the real payload, through the module's own DOM build ────────────────
function extractPayload(html) {
  const marker = "const DATA = window.DATA = ";
  const i = html.indexOf(marker) + marker.length;
  let depth = 0, instr = false, esc = false, j = i;
  for (; j < html.length; j++) {
    const c = html[j];
    if (instr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') instr = false; }
    else { if (c === '"') instr = true; else if (c === "{") depth++; else if (c === "}") { depth--; if (!depth) break; } }
  }
  return JSON.parse(html.slice(i, j + 1));
}
function walk(node, out, pred) {
  if (!node) return out;
  if (pred(node)) out.push(node);
  const kids = node.children || [];
  for (const k of kids) walk(k, out, pred);
  return out;
}
function byClass(node, cls) { return walk(node, [], (n) => String(n.className || "").split(" ").indexOf(cls) >= 0); }
function textOf(node) { return node ? String(node.textContent == null ? "" : node.textContent) : ""; }

section("the real payload (market_map_2026-09-22.html) through the module's DOM build");
if (!fs.existsSync(ARTIFACT)) {
  check("artifact present", false, ARTIFACT + " not found");
} else {
  const raw = fs.readFileSync(ARTIFACT, "utf8");
  const sha = crypto.createHash("sha256").update(raw).digest("hex");
  const DATA = extractPayload(raw);
  const RB = DATA.breadth;
  const sa = RB && RB.sectorAbove50;
  check("payload: DATA.breadth.sectorAbove50 is present", !!sa && !!sa.sectors, "keys=" + (sa ? Object.keys(sa).join(",") : "none"));
  check("payload: the window is 60 sessions", !!sa && (sa.dates || []).length === 60, sa ? (sa.dates[0] + ".." + sa.dates[59]) : "");
  check("payload: the strip's window is a suffix of the 253-session hero window",
    !!sa && (RB.dates || []).slice(-60).join("|") === sa.dates.join("|"));

  const container = makeEl("div");
  container.clientWidth = 1440; container.clientHeight = 900;
  const inst = BC._test.create(container, RB, {});
  check("create(): the breadth screen builds against the real payload", !!inst);
  const root = inst && inst.rootEl;
  const canvasKeys = inst ? Object.keys(inst.canvases) : [];
  check("B4 keeps the Phase-6 invariant: still exactly 7 canvases", canvasKeys.length === 7, canvasKeys.join(","));

  const secs = byClass(root, "bc-sector");
  check("DOM: one .bc-sector block exists", secs.length === 1);
  if (secs.length === 1) {
    const sec = secs[0];
    const rowEls = byClass(sec, "bc-sector-row");
    const cellsEls = byClass(sec, "bc-sector-cells");
    const cellEls = byClass(sec, "bc-sector-cell");
    const valEls = byClass(sec, "bc-sector-val");
    const nameEls = byClass(sec, "bc-sector-name");
    const caps = byClass(sec, "bc-sector-caption");
    const srows = BC.sectorRows(sa);
    const win = BC.sectorWindow(sa);
    check("DOM: one row per sector", rowEls.length === srows.length, rowEls.length + " rows");
    check("DOM: one cells container per row", cellsEls.length === rowEls.length);
    check("DOM: 60 cells per row (one per session)", cellEls.length === srows.length * win.n, cellEls.length + " cells");
    check("DOM: one name node and one latest-% node per row", nameEls.length === rowEls.length && valEls.length === rowEls.length);
    check("DOM: the caption is the design's own sentence",
      caps.length === 1 && textOf(caps[0]) === BC.SECTOR_CAPTION, textOf(caps[0]));
    check("DOM: the caption text is exactly the doc's",
      BC.SECTOR_CAPTION === "Which sectors are joining the move (green) or leaving it (red), over 60 sessions.");

    // every cell, against the independent computation
    let cellBad = [], pctBad = [], nullCount = 0;
    for (let ri = 0; ri < rowEls.length; ri++) {
      const row = srows[ri];
      const cells = byClass(rowEls[ri], "bc-sector-cell");
      const arr = sa.sectors[row.name] || [];
      for (let j = 0; j < win.n; j++) {
        const v = arr[j];
        const cell = cells[j];
        const wantPct = (v === null || v === undefined) ? "" : String(Math.round(v * 100) / 100);
        const gotPct = cell.getAttribute("data-pct");
        if (gotPct !== wantPct) pctBad.push(row.name + "@" + j + " " + gotPct + "≠" + wantPct);
        const wantCss = expectedCss(v);
        if (wantCss === null) {
          nullCount++;
          if (!cell.classList.contains("is-null")) cellBad.push(row.name + "@" + j + " null not hatched");
        } else {
          if (cell.classList.contains("is-null")) cellBad.push(row.name + "@" + j + " hatched but has data");
          if ((cell.style.background || "") !== wantCss) cellBad.push(row.name + "@" + j + " " + (cell.style.background || "(none)") + "≠" + wantCss);
        }
        const wantTitle = sa.dates[j] + " · " + (v === null || v === undefined ? "no data" : (Math.round(v * 100) / 100) + "%") + " · n=" + sa.n[row.name];
        if (cell.title !== wantTitle) cellBad.push(row.name + "@" + j + " title '" + cell.title + "'");
      }
    }
    check("cells: every cell's data-pct equals the payload value (720 cells)", pctBad.length === 0, pctBad.slice(0, 3).join(" · "));
    check("cells: every drawn colour equals the independent scale, nulls hatched (720 cells)", cellBad.length === 0, cellBad.slice(0, 3).join(" · "));
    check("cells: the null cells are exactly the payload's nulls", nullCount === srows.length * win.n - srows.reduce((a, r) => a + (sa.sectors[r.name] || []).filter((v) => v !== null && v !== undefined).length, 0), nullCount + " hatched");

    // latest % on the right, name + n on the left
    let valBad = [], nameBad = [];
    for (let ri = 0; ri < rowEls.length; ri++) {
      const row = srows[ri];
      const wantVal = (row.pct === null) ? "—" : (Math.round(row.pct * 100) / 100) + "%";
      if (textOf(valEls[ri]) !== wantVal) valBad.push(row.name + " '" + textOf(valEls[ri]) + "'≠'" + wantVal + "'");
      const nameText = textOf(nameEls[ri]);
      const nNode = byClass(nameEls[ri], "bc-sector-n")[0];
      if (nameText !== row.name || !nNode || textOf(nNode) !== "n=" + row.n) nameBad.push(row.name + " '" + nameText + "' n='" + (nNode ? textOf(nNode) : "missing") + "'");
      if (rowEls[ri].getAttribute("data-sector") !== row.name) nameBad.push(row.name + " data-sector mismatch");
      const wantLatestAttr = (row.pct === null) ? "" : String(Math.round(row.pct * 100) / 100);
      if (rowEls[ri].getAttribute("data-latest") !== wantLatestAttr) nameBad.push(row.name + " data-latest mismatch");
    }
    check("rows: the latest % is the latest KNOWN value, right-aligned node", valBad.length === 0, valBad.slice(0, 3).join(" · "));
    check("rows: the name node carries the sector name and its n", nameBad.length === 0, nameBad.slice(0, 3).join(" · "));
    check("rows: sorted descending by the latest KNOWN value (the payload's last column is null for all sectors)",
      srows.every((r, i) => i === 0 || (srows[i - 1].pct === null ? false : (r.pct === null || srows[i - 1].pct >= r.pct))),
      srows.map((r) => r.name + ":" + (r.pct === null ? "—" : Math.round(r.pct * 100) / 100)).join(" "));
    check("payload fact: every sector's LAST column is null (so a naive sort would tie everywhere)",
      srows.every((r) => { const a = sa.sectors[r.name] || []; return a[a.length - 1] === null; }),
      srows.map((r) => r.name + " latest@i=" + r.i).join(" "));

    // the scrub cursor
    const cur = byClass(sec, "bc-sector-cursor");
    check("cursor: exactly one cursor node", cur.length === 1);
    if (cur.length === 1) {
      const n = (RB.dates || []).length;
      BC._test.updateSectorStrip(inst, n - 1);
      check("cursor: the last session sits on the strip's last column", cur[0].getAttribute("data-i") === String(win.n - 1), "data-i=" + cur[0].getAttribute("data-i"));
      const firstWinDate = win.dates[0];
      const jWin = (RB.dates || []).indexOf(firstWinDate);
      BC._test.updateSectorStrip(inst, jWin);
      check("cursor: the window's first session sits on column 0", cur[0].getAttribute("data-i") === "0", "data-i=" + cur[0].getAttribute("data-i"));
      BC._test.updateSectorStrip(inst, 0);
      check("cursor: a scrubbed date OUTSIDE the window hides (never clamps to a wrong column)", cur[0].getAttribute("data-i") === "-1", "hero[0]=" + RB.dates[0] + " window starts " + firstWinDate);
      check("cursor: hidden means display:none in the stub (no layout width)", cur[0].style.display === "none");
    }
  }

  // absent payload → nothing drawn (no placeholder)
  const bare = JSON.parse(JSON.stringify(RB));
  delete bare.sectorAbove50;
  const c2 = makeEl("div"); c2.clientWidth = 1440;
  const inst2 = BC._test.create(c2, bare, {});
  check("absent payload: no .bc-sector block, no placeholder", inst2 && byClass(inst2.rootEl, "bc-sector").length === 0);
  check("absent payload: the rest of the screen still builds", inst2 && Object.keys(inst2.canvases).length === 7);

  console.log("\nRECEIPT test_breadth_sector.cjs: " + (failed === 0 ? "PASS" : "FAIL") +
    " · " + passed + " checks passed, " + failed + " failed" +
    " · payload " + path.basename(ARTIFACT) + " sha256=" + sha.slice(0, 16) +
    " · scale #f0616d 0% → #414554 50% → #3fbf7f 100% (hand-worked 25/50/75)" +
    " · 720 cells re-computed independently" +
    " · ui/js/breadth_command.js sectorCellColour / sectorRows (ONE implementation, R5)");
}
console.log("\n=== summary ===");
console.log("checks: " + passed + " passed, " + failed + " failed");
if (failed) { console.log("FAILED: " + failures.join(" | ")); process.exit(1); }
console.log("test_breadth_sector: PASS");
