"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "ui/js/app.js"), "utf8");
const css = fs.readFileSync(path.join(root, "ui/css/app.css"), "utf8");
const theme = fs.readFileSync(path.join(root, "ui/css/hero.css"), "utf8");

const painter = app.match(/function paintTdRankHistory\(meta\) \{([\s\S]*?)\n\}/);
assert(painter, "rank-history painter exists");
const gapBlock = painter[1].match(/if \(point\.coverageStatus === "known-incomplete-source"[\s\S]*?parts\.push\(([\s\S]*?)\);/);
assert(gapBlock, "coverage-gap SVG line is rendered");
const gapStroke = gapBlock[1].match(/stroke="var\((--[\w-]+)\)"/);
assert(gapStroke, "coverage-gap SVG line has a semantic stroke token");
const tokenName = gapStroke[1];
assert(new RegExp(`--${tokenName.slice(2)}\\s*:`).test(theme), `${tokenName} is declared by the Signal theme`);

const gapLegend = css.match(/\.td-rank-history-legend i\.gap\s*\{([^}]+)\}/);
assert(gapLegend, "coverage-gap legend swatch exists");
const legendToken = gapLegend[1].match(/border-top:[^;]*var\((--[\w-]+)\)/);
assert(legendToken, "coverage-gap legend uses a semantic color token");
assert.strictEqual(legendToken[1], tokenName, "gap line and legend use the same color token");

const dateRange = css.match(/\.td-rank-history-date-range\s*\{([^}]+)\}/);
assert(dateRange, "date-range layout rule exists");
assert(/display\s*:\s*flex\b/.test(dateRange[1]), "date endpoints use a flex row");
assert(/justify-content\s*:\s*space-between\b/.test(dateRange[1]), "date endpoints stay separated");
assert(/gap\s*:\s*\d+px\b/.test(dateRange[1]), "date endpoints retain a minimum gap");

console.log("Rank-history paint contract: semantic visible gaps and separated endpoints PASS");
