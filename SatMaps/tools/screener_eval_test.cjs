"use strict";
/* S-38 evaluator mechanics tests — LABELED FIXTURES ONLY (not admitted product data).
 * Run: <codex-node> tools/screener_eval_test.cjs  */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const context = { window: {}, Object, Array };
vm.runInNewContext(fs.readFileSync(path.join(root, "ui/js/screener_eval.js"), "utf8"), context);
const E = context.window.SATMAPS_SCREENER_EVAL;
assert.ok(E && typeof E.evaluate === "function", "evaluator registered");

// The preserved source tree (mechanics fixture; shape pending S39 admission reconciliation):
// ALL[ C1 <= O1*1.5, (O1-L1)/(C1-O1) >= 2 (signed), ANY[ C2 > H1, C2 < L1 ] ]
const TREE = {
  op: "ALL",
  children: [
    { lhs: "C1", op: "<=", rhs: { op: "mul", l: "O1", r: 1.5 } },
    { lhs: { op: "div", l: { op: "sub", l: "O1", r: "L1" }, r: { op: "sub", l: "C1", r: "O1" } }, op: ">=", rhs: 2 },
    { op: "ANY", children: [ { lhs: "C2", op: ">", rhs: "H1" }, { lhs: "C2", op: "<", rhs: "L1" } ] },
  ],
};
const row = (o) => Object.assign({ O1: 100, H1: 103, L1: 90, C1: 104, C2: 105 }, o);

// 1) full pass (ratio exactly 2.5; C2 above H1)
assert.equal(E.evalNode(TREE, row({})), "true");

// 2) equality boundaries (checked at their own edges)
assert.equal(E.evalNode({ lhs: "C1", op: "<=", rhs: { op: "mul", l: "O1", r: 1.5 } }, { O1: 100, C1: 150 }), "true");
assert.equal(E.evalNode({ lhs: "C1", op: "<=", rhs: { op: "mul", l: "O1", r: 1.5 } }, { O1: 100, C1: 150.01 }), "false");
const ratioEq = { O1: 100, H1: 103, L1: 98, C1: 101, C2: 105 };   // (100-98)/(101-100) = 2 exactly
assert.equal(E.evalNode(TREE, ratioEq), "true");
assert.equal(E.evalNode(TREE, { O1: 100, H1: 103, L1: 98, C1: 101, C2: 103 }), "false"); // C2 == H1 fails both ANY legs

// 3) definite fail dominates weaker states: C1=160 (fail) even though C2 missing
assert.equal(E.evalNode(TREE, { O1: 100, H1: 103, L1: 90, C1: 160 }), "false");

// 4) missing data is unavailable, NOT false
assert.equal(E.evalNode(TREE, { O1: 100, H1: 103, L1: 90, C1: 104 }), "unavailable"); // C2 missing

// 5) zero denominator -> error, not false/unavailable
assert.equal(E.evalNode(TREE, { O1: 100, H1: 103, L1: 90, C1: 100, C2: 105 }), "error");

// 6) negative denominator stays signed (no absolute value): (100-90)/(98-100) = -5 -> false
assert.equal(E.evalNode(TREE, { O1: 100, H1: 103, L1: 90, C1: 98, C2: 105 }), "false");

// 7) ANY with a true child outranks an error child
const anyErrTrue = { op: "ANY", children: [
  { lhs: "C2", op: ">", rhs: "H1" },
  { lhs: { op: "div", l: 1, r: { op: "sub", l: "C1", r: "O1" } }, op: ">=", rhs: 2 },
]};
assert.equal(E.evalNode(anyErrTrue, { O1: 100, H1: 103, C1: 100, C2: 105 }), "true");

// 8) partition counts over one fixture row per outcome
const rows = [
  row({}),                                        // true
  row({ C1: 160 }),                               // false
  { O1: 100, H1: 103, L1: 90, C1: 104 },          // unavailable (missing C2)
  { O1: 100, H1: 103, L1: 90, C1: 100, C2: 105 }, // error (zero denominator)
];
const out = E.evaluate(TREE, rows);
assert.deepEqual(Object.assign({}, out.counts), { total: 4, matched: 1, notMatched: 1, unavailable: 1, error: 1, evaluated: 2 });
assert.equal(out.counts.matched + out.counts.notMatched + out.counts.unavailable + out.counts.error, out.counts.total);
assert.equal(out.version, "screener-eval/1.0");

// 9) constant + unknown-op guards
assert.equal(E.evalNode({ lhs: 1, op: "==", rhs: 1 }, {}), "error");
assert.equal(E.evalNode({ op: "ALL", children: [] }, {}), "error");

console.log("Screener evaluator mechanics tests: 12 checks PASS (labeled fixtures only)");
