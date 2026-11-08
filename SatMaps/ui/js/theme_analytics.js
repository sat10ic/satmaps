/* Source-backed calculations for the selected Theme/Sector drawer only. */
(function (root) {
  "use strict";

  const WINDOWS = [
    { key: "c", label: "1D", benchmark: 1 },
    { key: "c5", label: "5D", benchmark: 5 },
    { key: "c21", label: "21D", benchmark: 21 },
    { key: "c63", label: "63D", benchmark: 63 },
  ];
  const POSITION_STATES = new Set([
    "below_weekly_average",
    "below_daily_within_weekly",
    "near_daily_within_weekly",
    "above_daily_within_weekly",
    "below_daily_above_weekly",
    "near_daily_above_weekly",
    "above_daily_above_weekly",
  ]);
  const UNMAPPED_GROUP = "(unmapped)";

  function finite(value) {
    return typeof value === "number" && Number.isFinite(value);
  }

  function selectMappedEquityCohort(rows, groupKey, groupName) {
    return (Array.isArray(rows) ? rows : []).filter((row) => row && row.s
      && !row.etf && row.sub !== UNMAPPED_GROUP && row[groupKey] === groupName);
  }

  function buildGroupSnapshot(rows, positionMap) {
    const bySymbol = positionMap && positionMap.bySymbol && typeof positionMap.bySymbol === "object"
      ? positionMap.bySymbol : {};
    const members = (Array.isArray(rows) ? rows : []).filter((row) => row && row.s).map((row) => {
      const position = bySymbol[row.s] || null;
      const daily = position && position.daily && finite(position.daily.distanceAtrExact) ? position.daily.distanceAtrExact : null;
      const weekly = position && position.weekly && finite(position.weekly.distanceAtrExact) ? position.weekly.distanceAtrExact : null;
      const stateKnown = !!position && POSITION_STATES.has(position.state);
      const state = daily !== null && weekly !== null && stateKnown ? position.state : "unavailable";
      const returns = {};
      WINDOWS.forEach((window) => { returns[window.label] = finite(row[window.key]) ? Number(row[window.key]) : null; });
      return {
        symbol: String(row.s), name: String(row.n || row.s),
        daily, weekly, state,
        unavailableReason: state === "unavailable"
          ? String((daily !== null && weekly !== null && !stateKnown ? "Unrecognized position state in this payload." : null)
            || (position && position.reason) || (position && position.weekly && position.weekly.reason)
            || (position && position.daily && position.daily.reason)
            || "Position history is not available for both timeframes.") : null,
        returns,
        row,
      };
    });
    const counts = { evaluated: 0, unavailable: 0, dailyUnavailable: 0, weeklyUnavailable: 0, byState: {} };
    members.forEach((member) => {
      if (member.daily === null) counts.dailyUnavailable += 1;
      if (member.weekly === null) counts.weeklyUnavailable += 1;
      if (member.state === "unavailable") counts.unavailable += 1;
      else {
        counts.evaluated += 1;
        counts.byState[member.state] = (counts.byState[member.state] || 0) + 1;
      }
    });
    return { members, counts, total: members.length };
  }

  function filterGroupSnapshot(snapshot, state) {
    const wanted = String(state || "all");
    const members = snapshot.members.filter((member) => wanted === "all" || member.state === wanted);
    return {
      members,
      counts: snapshot.counts,
      total: snapshot.total,
      shown: members.length,
      removedByFilter: snapshot.total - members.length,
      mapMembers: members.filter((member) => member.state !== "unavailable"),
    };
  }

  function sortMembers(members, key, direction) {
    const dir = direction === "asc" ? 1 : -1;
    const sorted = members.slice();
    sorted.sort((a, b) => {
      let av, bv;
      if (key === "symbol" || key === "name" || key === "state") { av = String(a[key] || "").toLocaleLowerCase(); bv = String(b[key] || "").toLocaleLowerCase(); }
      else if (key === "daily" || key === "weekly") { av = a[key]; bv = b[key]; }
      else { av = a.returns[key]; bv = b.returns[key]; }
      if (av === null || av === undefined) return (bv === null || bv === undefined) ? a.symbol.localeCompare(b.symbol) : 1;
      if (bv === null || bv === undefined) return -1;
      if (av < bv) return -dir;
      if (av > bv) return dir;
      return a.symbol.localeCompare(b.symbol);
    });
    return sorted;
  }

  function summarizeReturns(members, benchmark) {
    const windows = {};
    WINDOWS.forEach((window) => {
      const values = members.map((member) => member.returns[window.label]).filter(finite).sort((a, b) => a - b);
      const market = benchmark && benchmark[String(window.benchmark)] && finite(benchmark[String(window.benchmark)].medianPct)
        ? Number(benchmark[String(window.benchmark)].medianPct) : null;
      const median = values.length ? (values.length % 2
        ? values[(values.length - 1) / 2]
        : (values[values.length / 2 - 1] + values[values.length / 2]) / 2) : null;
      windows[window.label] = {
        medianPct: median,
        covered: values.length,
        population: members.length,
        marketMedianPct: market,
        differencePp: median !== null && market !== null ? median - market : null,
      };
    });
    return windows;
  }

  const api = { WINDOWS, buildGroupSnapshot, filterGroupSnapshot, sortMembers, summarizeReturns, selectMappedEquityCohort };
  root.SatMapsThemeAnalytics = api;
  if (typeof module === "object" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
