"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
// Attribution-ID: attr-satmaps-luna-s46-lab-copy-regression-20261003-001
const source = fs.readFileSync(path.join(__dirname, "..", "ui", "js", "lab.js"), "utf8");
const labCss = fs.readFileSync(path.join(__dirname, "..", "ui", "css", "lab.css"), "utf8");
const queueSource = fs.readFileSync(path.join(__dirname, "..", "design", "lab", "queue.json"), "utf8");
const sandbox = { window: {}, document: {} };
vm.runInNewContext(source, sandbox, { filename: "ui/js/lab.js" });
const { sourceFieldCoverage, queueStatusLabel } = sandbox.window.SATMAPS_LAB;

const constant = sourceFieldCoverage([{ s: "A", x: 7 }, { s: "B", x: 7 }, { s: "C", x: 7 }], "x");
assert.strictEqual(constant.binMode, "constant");
assert.strictEqual(JSON.stringify(constant.bins), JSON.stringify([{ from: 7, to: 7, n: 3 }]));

const sparseTailRows = Array.from({ length: 99 }, (_, i) => ({ s: `Z${i}`, x: 0 })).concat({ s: "OUTLIER", x: 1 });
const sparseTail = sourceFieldCoverage(sparseTailRows, "x");
assert.strictEqual(sparseTail.binMode, "full-range-fallback");
assert(sparseTail.bins.every(bin => bin.from <= bin.to), "no reversed interval when p2 and p98 coincide");
assert.strictEqual(sparseTail.bins.reduce((sum, bin) => sum + bin.n, 0), 100);
assert.strictEqual(sparseTail.bins[4].n, 1, "upper extreme remains visible in the last edge bin");

const empty = sourceFieldCoverage([{ s: "NULL", x: null }, { s: "EMPTY", x: "" }, { s: "NAN", x: "NaN" }], "x");
assert.strictEqual(empty.binMode, "empty");
assert.strictEqual(empty.n, 0);
assert.strictEqual(empty.bins.length, 0);

const mixed = sourceFieldCoverage([0, 1, 2, 3, 4, 100].map((x, i) => ({ s: `S${i}`, x })), "x");
assert.strictEqual(mixed.binMode, "p2-p98-linear");
assert.strictEqual(mixed.bins.reduce((sum, bin) => sum + bin.n, 0), 6);
assert(mixed.bins.every(bin => bin.from <= bin.to));
assert(source.includes("research items") && source.includes("recorded runs"), "Lab overview names counts in plain language");
assert(source.includes("Counts below mean kept, not enough evidence, blocked, and waiting"), "Lab overview defines status counts visibly");
assert(source.includes("What we know and what is missing"), "Lab disclosure uses plain English");
assert(source.includes("Before any test:") && source.includes("Still needed:") && source.includes("Source details:"), "Lab disclosure keeps test requirements and source details accessible");
assert(source.includes("escapeHtml(r.annex"), "exact source title and claim remain available in the disclosure");
/* 2026-10-10: the visible wording was rewritten in the amateur-comprehension pass, so this
   assertion is pinned to the CURRENT copy rather than the older "one dot per name" string.
   The intent is unchanged and still enforced: the map must explain what the dots are AND what
   happens to a name whose measure is unavailable. */
assert(source.includes("What you see: one dot for each name with both measures") && source.includes("What is missing: if either measure is unavailable"), "IPO map copy explains the display and missing measure");
assert(source.includes("How this is measured") && source.includes("21-session exponential moving average (EMA21)"), "IPO map keeps exact method in expandable details");
assert(source.includes("seeded with the first source close") && source.includes("last completed Monday–Sunday close") && source.includes("weekly Wilder ATR14"), "IPO map preserves indicator seed and completed-week method");
assert(/\.lab-board\s+\.qc\s*\{[^}]*height:\s*auto;[^}]*overflow:\s*visible;/s.test(labCss), "expanded queue card content must not be clipped by the compact card height");
assert(/\.lab-board\s+\.qc\s+\.i\s*\{[^}]*white-space:\s*normal;[^}]*overflow:\s*visible;/s.test(labCss), "queue summaries must wrap instead of hiding their remaining text");
const hypothesis = JSON.parse(queueSource).find(row => row.row === 85);
assert(hypothesis && /Before testing/i.test(hypothesis.test), "hypothesis instructions use direct plain English");
assert(["what counts as a pivot", "how far back to look", "which momentum stocks qualify", "when to check the price", "how much listing history is needed", "what outcome and time period to measure"].every(term => hypothesis.test.includes(term)), "all six research definitions stay explicit");
assert(/No detector, result, signal, or Telegram alert exists\./.test(hypothesis.test), "no detector or result is represented as available");
assert(hypothesis.annex.includes("The 8-week pivot in momentum names is an under appreciated edge. Study it."), "source quote remains exact and inspectable");
assert(source.includes("Not enough evidence") && source.includes("Waiting"), "Lab status badges use plain labels");
assert(source.includes("Recorded runs") && source.includes("Review pending"), "Lab run table uses plain headings and pending-review label");
assert(source.includes("1R equals one entry-to-stop risk unit"), "Lab defines its return-risk unit in visible copy");
assert.strictEqual(queueStatusLabel({ status: "definition_needed" }), "Definition needed / Not tested");
assert.strictEqual(queueStatusLabel({ status: "queued" }), "Waiting");
assert.strictEqual(queueStatusLabel({ status: "blocked", blocked_by: "source" }), "Blocked");
assert.strictEqual(queueStatusLabel({ status: "unrecognized" }), "Waiting", "legacy fallback remains unchanged");
console.log("Lab renderer coverage bins: 4/4 PASS; visible copy and detail disclosure: 6/6 PASS");
