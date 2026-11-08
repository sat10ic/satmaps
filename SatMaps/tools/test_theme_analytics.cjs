const assert = require("node:assert/strict");
const { buildGroupSnapshot, filterGroupSnapshot, sortMembers, summarizeReturns, selectMappedEquityCohort } = require("../ui/js/theme_analytics.js");
const appSource = require("node:fs").readFileSync(require("node:path").join(__dirname, "..", "ui", "js", "app.js"), "utf8");

const AttributionId = "attr-satmaps-luna-s41-theme-analytics-20261003-001";
const FollowupAttributionId = "attr-satmaps-luna-s41-numeric-cohort-20261003-001";
const ColdRepairAttributionId = "attr-satmaps-luna-s41-cold-repair-20261003-001";
const rows = [
  { s: "AAA", n: "Alpha", c: 2, c5: -1, c21: 4, c63: 8 },
  { s: "BBB", n: "Beta", c: -2, c5: 3, c21: null, c63: 5 },
  { s: "CCC", n: "Gamma", c: 0, c5: 0, c21: 1, c63: 2 },
];
const positions = { bySymbol: {
  AAA: { daily: { distanceAtr: -0.5, distanceAtrExact: -0.5 }, weekly: { distanceAtr: 0, distanceAtrExact: 0 }, state: "near_daily_within_weekly" },
  BBB: { daily: { distanceAtr: 1.1, distanceAtrExact: 1.1 }, weekly: { distanceAtr: 4.1, distanceAtrExact: 4.1 }, state: "above_daily_above_weekly" },
  CCC: { daily: { distanceAtr: 0, distanceAtrExact: 0 }, weekly: { distanceAtr: null, distanceAtrExact: null, reason: "Fewer than 10 completed weeks." }, state: "unavailable" },
} };
const snapshot = buildGroupSnapshot(rows, positions);
assert.equal(snapshot.total, 3);
assert.equal(snapshot.counts.evaluated, 2);
assert.equal(snapshot.counts.unavailable, 1);
assert.equal(snapshot.counts.dailyUnavailable, 0);
assert.equal(snapshot.counts.weeklyUnavailable, 1);
assert.equal(Object.values(snapshot.counts.byState).reduce((a, b) => a + b, 0) + snapshot.counts.unavailable, snapshot.total);
assert.equal(snapshot.members[0].daily, -0.5, "coordinates must not be rounded or adjusted");
assert.equal(snapshot.members[2].unavailableReason, "Fewer than 10 completed weeks.");

const near = filterGroupSnapshot(snapshot, "near_daily_within_weekly");
assert.deepEqual(near.members.map((member) => member.symbol), ["AAA"]);
assert.equal(near.shown + near.removedByFilter, near.total);
assert.equal(near.counts.evaluated + near.counts.unavailable, near.total);
const unavailable = filterGroupSnapshot(snapshot, "unavailable");
assert.deepEqual(unavailable.members.map((member) => member.symbol), ["CCC"]);
assert.equal(unavailable.mapMembers.length, 0);
assert.deepEqual(sortMembers(snapshot.members, "5D", "desc").map((member) => member.symbol), ["BBB", "CCC", "AAA"]);
assert.deepEqual(sortMembers(snapshot.members, "21D", "desc").map((member) => member.symbol), ["AAA", "CCC", "BBB"]);
const summary = summarizeReturns(snapshot.members, { 1: { medianPct: 1 }, 5: { medianPct: 0 } });
assert.equal(summary["1D"].medianPct, 0);
assert.equal(summary["1D"].differencePp, -1);
assert.equal(summary["21D"].differencePp, null, "missing benchmark stays unavailable");

const invalidNumbers = ["", "   ", "12", false, true, [], [2], NaN, Infinity, -Infinity];
invalidNumbers.forEach((value, index) => {
  const invalid = buildGroupSnapshot([{ s: "BAD" + index, c: value }], { bySymbol: {
    ["BAD" + index]: { daily: { distanceAtr: value, distanceAtrExact: value }, weekly: { distanceAtr: 0, distanceAtrExact: 0 }, state: "near_daily_within_weekly" },
  } });
  assert.equal(invalid.members[0].daily, null, "non-number position must stay unavailable: " + String(value));
  assert.equal(invalid.members[0].returns["1D"], null, "non-number return must stay unavailable: " + String(value));
  assert.equal(invalid.members[0].state, "unavailable");
  assert.equal(invalid.counts.evaluated, 0);
});
const exactZero = buildGroupSnapshot([{ s: "ZERO", c: 0 }], { bySymbol: {
  ZERO: { daily: { distanceAtr: 0, distanceAtrExact: 0 }, weekly: { distanceAtr: 0, distanceAtrExact: 0 }, state: "near_daily_within_weekly" },
} });
assert.equal(exactZero.members[0].daily, 0);
assert.equal(exactZero.members[0].returns["1D"], 0);
assert.equal(exactZero.counts.evaluated, 1);
const unknownState = buildGroupSnapshot([{ s: "ODD", c: 1 }], { bySymbol: {
  ODD: { daily: { distanceAtr: 0, distanceAtrExact: 0 }, weekly: { distanceAtr: 0, distanceAtrExact: 0 }, state: "<img onerror=bad>" },
} });
assert.equal(unknownState.members[0].state, "unavailable");
assert.equal(unknownState.counts.evaluated, 0);
assert.match(unknownState.members[0].unavailableReason, /Unrecognized position state/);

const cohortRows = [
  { s: "EQ1", sector: "Tech", sub: "Software" },
  { s: "ETF1", sector: "Tech", sub: "Software", etf: true },
  { s: "UNMAPPED1", sector: "Tech", sub: "(unmapped)" },
  { s: "OTHER", sector: "Finance", sub: "Banks" },
];
const pickedCohort = selectMappedEquityCohort(cohortRows, "sector", "Tech");
assert.deepEqual(pickedCohort.map((row) => row.s), ["EQ1"], "cohort mirrors position-map mapped non-ETF membership");
assert.equal(buildGroupSnapshot(pickedCohort, { bySymbol: { EQ1: positions.bySymbol.AAA } }).total, 1,
  "member denominator must use the same admitted cohort");

const positionBoundaryCases = [
  { symbol: "WNEG", daily: 0, weekly: -0.0004, state: "below_weekly_average", roundedWeekly: -0 },
  { symbol: "DLOW", daily: -0.5001, weekly: 0, state: "below_daily_within_weekly", roundedDaily: -0.5 },
  { symbol: "DHIGH", daily: 1.0001, weekly: 0, state: "above_daily_within_weekly", roundedDaily: 1 },
  { symbol: "WHIGH", daily: 0, weekly: 4.0001, state: "near_daily_above_weekly", roundedWeekly: 4 },
  { symbol: "EQUAL", daily: -0.5, weekly: 4, state: "near_daily_within_weekly", roundedDaily: -0.5, roundedWeekly: 4 },
];
const boundaryRows = positionBoundaryCases.map(({ symbol }) => ({ s: symbol, c: 0 }));
const boundaryPositions = { bySymbol: Object.fromEntries(positionBoundaryCases.map((item) => [item.symbol, {
  daily: { distanceAtr: item.roundedDaily ?? Math.round(item.daily * 1000) / 1000, distanceAtrExact: item.daily },
  weekly: { distanceAtr: item.roundedWeekly ?? Math.round(item.weekly * 1000) / 1000, distanceAtrExact: item.weekly },
  state: item.state,
}])) };
const boundarySnapshot = buildGroupSnapshot(boundaryRows, boundaryPositions);
positionBoundaryCases.forEach((expected, index) => {
  assert.equal(boundarySnapshot.members[index].daily, expected.daily);
  assert.equal(boundarySnapshot.members[index].weekly, expected.weekly);
  assert.equal(boundarySnapshot.members[index].state, expected.state);
});
assert.equal(AttributionId, "attr-satmaps-luna-s41-theme-analytics-20261003-001");
assert.equal(FollowupAttributionId, "attr-satmaps-luna-s41-numeric-cohort-20261003-001");
assert.equal(ColdRepairAttributionId, "attr-satmaps-luna-s41-cold-repair-20261003-001");
assert.match(appSource, /What you see: each dot is one stock/);
assert.match(appSource, /What it means: the daily and weekly positions compare its close with each average/);
assert.match(appSource, /What is missing: a missing measure means no position is shown/);
assert.match(appSource, /How this is measured/);
assert.match(appSource, /Daily distance = \(close − 21-session exponential moving average \(EMA21\)\) \/ 14-session Wilder average true range \(ATR14\)/);
assert.match(appSource, /last completed Monday–Sunday close − 10-completed-week simple moving average \(SMA10\)/);
console.log("S41 theme analytics: PASS");
