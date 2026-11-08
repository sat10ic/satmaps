"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { buildSetupExplanation } = require("../ui/js/setup_explanations.js");

const explained = buildSetupExplanation({
  setups: ["IPO_BREAKOUT", "MA_PULLBACK", "RETEST_SHORT"],
  setupEvidence: { status: "detected", ruleVersion: "invented", candles: [{ date: "2026-10-01" }] }
}, "2026-10-01");
assert.equal(explained.observed, "Source labels: IPO_BREAKOUT, MA_PULLBACK, RETEST_SHORT · snapshot date 2026-10-01.");
assert.equal(explained.status, "Not evaluated");
assert.match(explained.statusReason, /No dated candles or saved rule version/);
assert.deepEqual(explained.items.map((item) => item.id), ["breakout", "pullback", "retest"]);
assert.ok(explained.items.every(item => /^A (breakout|pullback|retest) means /.test(item.interpretation)), "concept copy defines labels instead of asserting a price move");
assert.ok(explained.items.every(item => /label alone does not show/.test(item.interpretation)), "concept copy does not treat a label as a confirmed observation");
assert.ok(explained.items.every(item => !/Price (moved|returned)/.test(item.interpretation)), "no setup explanation asserts source price action");
assert.match(explained.items[2].interpretation, /does not show that it happened/);
assert.ok(explained.items.every((item) => item.illustration.length > 1));

const shortHistory = buildSetupExplanation({ setups: ["VCP_BREAKOUT"], hist: 4 }, "2026-10-01");
assert.equal(shortHistory.status, "Not evaluated");
assert.match(shortHistory.statusReason, /No dated candles or saved rule version/);
assert.equal(shortHistory.items.length, 1);

const unsupported = buildSetupExplanation({ setups: ["MA_RECLAIM", "UNKNOWN_TAG"] }, null);
assert.equal(unsupported.status, "Not evaluated");
assert.equal(unsupported.items.length, 0);
assert.match(unsupported.observed, /snapshot date unavailable/);
assert.match(unsupported.statusReason, /No plain-language explanation is registered/);

const absent = buildSetupExplanation({ setups: [] }, "2026-10-01");
assert.equal(absent.status, "Not evaluated");
assert.equal(absent.items.length, 0);
assert.match(absent.observed, /No setup label is present/);

const read = (name) => fs.readFileSync(path.join(__dirname, "..", name), "utf8");
const shell = read("ui/html/shell.html");
const app = read("ui/js/app.js");
const builder = read("build_theme_matrix.py");
assert.match(shell, /id="d-setup-explain-toggle"[^>]*aria-expanded="false"[^>]*aria-controls="d-setup-explanation"/);
assert.match(shell, /id="d-setup-explanation" hidden/);
assert.match(app, /paintSetupExplanation\(r\)/);
assert.match(app, /item\.illustration\.forEach/);
assert.match(builder, /ui' \/ 'js' \/ 'setup_explanations\.js/);

console.log("setup explanation fixtures: 5 cases passed");
