"use strict";
const fs = require("fs");
const vm = require("vm");
const assert = require("assert");

const source = fs.readFileSync(require("path").join(__dirname, "../ui/js/app.js"), "utf8");
function extractFunction(name) {
  const start = source.indexOf(`function ${name}(`);
  assert(start >= 0, `function ${name} must exist`);
  const open = source.indexOf("{", start);
  let depth = 0, quote = null, escaped = false;
  for (let i = open; i < source.length; i++) {
    const ch = source[i];
    if (quote) {
      if (escaped) escaped = false;
      else if (ch === "\\") escaped = true;
      else if (ch === quote) quote = null;
      continue;
    }
    if (ch === "\"" || ch === "'" || ch === "`") { quote = ch; continue; }
    if (ch === "{") depth++;
    else if (ch === "}" && --depth === 0) return source.slice(start, i + 1);
  }
  throw new Error(`unterminated function ${name}`);
}

let checks = 0;
function check(name, fn) {
  try { fn(); checks++; console.log(`PASS ${name}`); }
  catch (e) { console.error(`FAIL ${name}: ${e.message.split("\n")[0]}`); process.exitCode = 1; }
}

check("both saved mode values migrate to one plain-language renderer token", () => {
  for (const legacy of ["beginner", "pro"]) {
    let stored = legacy;
    const context = vm.createContext({ localStorage: { getItem: () => stored, setItem: (_key, value) => { stored = value; } } });
    vm.runInContext(extractFunction("migrateLegacyDisplayMode"), context);
    assert.equal(context.migrateLegacyDisplayMode(), "beginner");
    assert.equal(stored, "plain");
  }
  assert.ok(!/btn-mode-(beginner|pro)|dr-mode|function setMode\(/.test(source));
  const shell = fs.readFileSync(require("path").join(__dirname, "../ui/html/shell.html"), "utf8");
  assert.ok(!/btn-mode-(beginner|pro)|dr-mode/.test(shell));
});

check("mode-dependent CSS no longer hides routes or exact card details", () => {
  const css = ["app.css", "hero.css"].map(name => fs.readFileSync(require("path").join(__dirname, `../ui/css/${name}`), "utf8")).join("\n");
  assert.ok(!/body\.mode-(beginner|pro)/.test(css));
  assert.ok(/\.cardhead \.row2/.test(css));
  assert.ok(/\.cardhead \.hudpill/.test(css));
});

check("Words and Numbers retain the same explicit filtered row set", () => {
  const rows = [
    { s: "CASH", fno: false, etf: false, sector: "Health", ind: "Device", adtvCr: 40, setup: true },
    { s: "FNO", fno: true, etf: false, sector: "Health", ind: "Device", adtvCr: 40 },
    { s: "ETF", fno: false, etf: true, sector: "Health", ind: "Device", adtvCr: 40 },
    { s: "OTHER", fno: false, etf: false, sector: "Energy", ind: "Oil", adtvCr: 40 },
    { s: "SMALL", fno: false, etf: false, sector: "Health", ind: "Device", adtvCr: 1 },
  ];
  const state = { mode: "pro", universe: "cash", sector: "Health", industry: "Device", minAdtv: 10, liqMode: "hide", search: "", bShowFilter: "all", bSectorFilter: "" };
  const context = vm.createContext({ STATE: state, allActiveRows: () => rows });
  vm.runInContext(extractFunction("filteredRows"), context);
  const pro = context.filteredRows().map(r => r.s);
  state.mode = "beginner";
  const words = context.filteredRows().map(r => r.s);
  assert.deepEqual(words, pro);
  assert.deepEqual(words, ["CASH"]);
  state.mode = "pro";
  state.universe = "all";
  state.sector = "";
  state.industry = "";
  state.minAdtv = 0;
  state.bShowFilter = "fno";
  const numbersFno = context.filteredRows().map(r => r.s);
  state.mode = "beginner";
  assert.deepEqual(context.filteredRows().map(r => r.s), numbersFno);
});

check("card chip sorting uses one explicit sort intent and the selected return window", () => {
  const rows = [
    { s: "A", c: 2, c5: -4, rs63: 5, rvol20: 1 },
    { s: "B", c: 1, c5: 8, rs63: 2, rvol20: 3 },
    { s: "C", c: -2, c5: 1, rs63: 9, rvol20: 2 },
  ];
  const context = vm.createContext({
    STATE: { mode: "pro", bSortFilter: "winners", period: 5 },
    valueOf: (row, period) => period === 5 ? row.c5 : row.c,
  });
  vm.runInContext(extractFunction("compareCardChipRows"), context);
  const sorted = () => rows.slice().sort(context.compareCardChipRows).map(r => r.s);
  const numbers = sorted();
  assert.deepEqual(numbers, ["B", "C", "A"]);
  context.STATE.mode = "beginner";
  assert.deepEqual(sorted(), numbers);
  context.STATE.bSortFilter = "losers";
  assert.deepEqual(sorted(), ["A", "C", "B"]);
  context.STATE.bSortFilter = "rvol";
  assert.deepEqual(sorted(), ["B", "C", "A"]);
  context.STATE.bSortFilter = "rs";
  assert.deepEqual(sorted(), ["C", "A", "B"]);
  assert.ok(/\.sort\(compareCardChipRows\)/.test(source));
});

check("TODAY/Explore chip click opens the same stock drawer in both modes", () => {
  let opened = null;
  const context = vm.createContext({ openDrawerMorph: (el, symbol) => { opened = { el, symbol }; } });
  vm.runInContext(extractFunction("openCardChip"), context);
  for (const mode of ["beginner", "pro"]) {
    opened = null;
    context.openCardChip({ mode }, `SYM-${mode}`);
    assert.deepEqual(opened, { el: { mode }, symbol: `SYM-${mode}` });
  }
  assert.ok(/el\.addEventListener\("click", \(\) => openCardChip\(el, r\.s\)\)/.test(source));
});

check("pulse navigation and Classic Cards preserve the chosen presentation mode", () => {
  const state = { mode: "beginner", view: "cards" };
  let renderCount = 0;
  const button = { classList: { toggle() {} }, dataset: {} };
  const context = vm.createContext({
    STATE: state,
    localStorage: { setItem() {} },
    document: { querySelectorAll: () => [button], querySelector: () => null },
    render: () => { renderCount++; },
    setMode: mode => { state.mode = mode; },
  });
  vm.runInContext(extractFunction("pulseGo"), context);
  const pulse = { getAttribute: key => key === "data-pulse" ? "breadth" : null };
  assert.equal(context.pulseGo(pulse), true);
  assert.equal(state.mode, "beginner");
  assert.equal(state.view, "breadth");
  assert.equal(renderCount, 1);
  vm.runInContext(extractFunction("showClassicCards"), context);
  context.showClassicCards();
  assert.equal(state.mode, "beginner");
  assert.equal(state.view, "classic");
  assert.equal(renderCount, 2);
  assert.ok(/classicBtn\.addEventListener\("click", showClassicCards\)/.test(source));
});

check("legacy map step does not override an explicit Explore route or depend on density mode", () => {
  const state = { mode: "pro", beginnerStep: "s2", view: "cards" };
  const context = vm.createContext({ STATE: state });
  vm.runInContext(extractFunction("beginnerMapStepActive"), context);
  assert.equal(context.beginnerMapStepActive(), true);
  state.mode = "beginner";
  assert.equal(context.beginnerMapStepActive(), true);
  state.view = "rrg";
  assert.equal(context.beginnerMapStepActive(), false);
});

check("late candle refresh only repaints the explicit legacy Words step, not TODAY or Explore", () => {
  const context = vm.createContext({
    STATE: { mode: "beginner", beginnerStep: "s1", view: "cards" },
    todayScreenActive: () => false,
  });
  vm.runInContext(extractFunction("shouldRefreshLegacyBeginnerZone"), context);
  assert.equal(context.shouldRefreshLegacyBeginnerZone(), true);
  context.STATE.view = "rrg";
  assert.equal(context.shouldRefreshLegacyBeginnerZone(), false);
  context.STATE.view = "cards";
  context.todayScreenActive = () => true;
  assert.equal(context.shouldRefreshLegacyBeginnerZone(), false);
  context.todayScreenActive = () => false;
  context.STATE.mode = "pro";
  assert.equal(context.shouldRefreshLegacyBeginnerZone(), false);
  assert.ok(/else if \(shouldRefreshLegacyBeginnerZone\(\)\) renderS1\(\)/.test(source));
});

check("Matrix comparator sorts rank ascending, measures descending, and nulls last", () => {
  const comparator = extractFunction("matrixCompare");
  const context = vm.createContext({});
  vm.runInContext(comparator, context);
  const cmp = context.matrixCompare;
  assert(cmp({rankRs63:1},{rankRs63:5},"rankRs63",true) < 0);
  assert(cmp({medianRel20d:12},{medianRel20d:4},"medianRel20d",false) < 0);
  assert(cmp({turnoverCr:undefined,adtvSum:90},{turnoverCr:undefined,adtvSum:20},"turnoverCr",false) < 0);
  assert(cmp({rankRs63:null},{rankRs63:5},"rankRs63",true) > 0);
  assert(cmp({rankRs63:5},{rankRs63:null},"rankRs63",false) < 0);
  assert.equal(cmp({rankRs63:null},{rankRs63:null},"rankRs63",true), 0);
  const defaults = vm.createContext({});
  vm.runInContext(extractFunction("defaultMatrixSortAsc"), defaults);
  assert.equal(defaults.defaultMatrixSortAsc("rankRs63"), true);
  assert.equal(defaults.defaultMatrixSortAsc("name"), true);
  assert.equal(defaults.defaultMatrixSortAsc("stateToken"), true);
  assert.equal(defaults.defaultMatrixSortAsc("rankDelta5d"), false);
  assert.equal(defaults.defaultMatrixSortAsc("medianRel20d"), false);
  assert.equal(defaults.defaultMatrixSortAsc("turnoverCr"), false);
});

check("Matrix defaults and sort-select directions follow the selected metric", () => {
  assert.ok(/matrixSort:\s*["']rankRs63["'][\s\S]{0,80}matrixSortAsc:\s*true/.test(source));
  assert.ok(/return sortKey === "rankRs63" \|\| sortKey === "name" \|\| sortKey === "stateToken"/.test(source));
  assert.ok(/const asc = \(typeof STATE\.matrixSortAsc === "boolean"\) \? STATE\.matrixSortAsc : defaultMatrixSortAsc\(sortKey\)/.test(source));
  assert.ok(/list\.sort\(\(a, b\) => matrixCompare\(a, b, sortKey, asc\)\)/.test(source));
  assert.ok(/STATE\.matrixSortAsc = defaultMatrixSortAsc\(STATE\.matrixSort\)/.test(source));
});

console.log(`${checks}/10 mode-matrix parity checks passed`);
