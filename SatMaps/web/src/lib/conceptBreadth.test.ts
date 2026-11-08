import { describe, expect, it } from "vitest";
import { buildBreadth, type MonitorIn } from "./conceptBreadth";
import type { TodayIn } from "./conceptConstellation";

const N = 8;
const days = Array.from({ length: N }, (_, i) => `2026-10-${String(20 + i).padStart(2, "0")}`);
const series = (base: number) => days.map((_, i) => base + i);

const monitor: MonitorIn = {
  hist: { d: days, adv: series(100), dec: series(200), up4: series(3), dn4: series(1), a20: series(20), a50: series(30), a200: series(40), nh: series(5), nl: series(2) },
  chart: { d: days, verdict: ["ATTACK", "ATTACK", "SELECTIVE", null, "DEFENSIVE", "DEFENSIVE", "STAND ASIDE", "RECOVERY"] },
  verdict: { verdict: "RECOVERY", since: "2026-10-13", sessions: 13, regimeLabel: "day 4", breadthPct: 22.8, regime: { state: "RECOVERY", daysSinceFlush: 4, lastFlush: "2026-10-26" } },
};
const radar = {
  history: {
    dates: days.slice(2),
    groups: {
      "ind:Banks": { score: [1, 2, 3, 4, 5, 6], rank: [6, 5, 4, 3, 2, 1] },
      "ind:Chem": { score: [-1, -1, -1, -1, -1, -1], rank: [9, 9, 9, 9, 9, 9] },
      "sub:Ignored": { score: [9, 9, 9, 9, 9, 9] },
    },
  },
};
const today: TodayIn = {
  groups: {
    industry: [
      { name: "Big", count: 10, members: [], seq20: [[days[0]!, 4], [days[1]!, -2]] },
      { name: "Small", count: 3, members: [], seq20: [[days[0]!, 9]] },
    ],
  },
};

describe("concept 3 adapter: breadth river from monitor.json", () => {
  const b = buildBreadth(monitor, radar, today, 5);

  it("keeps the last N sessions only", () => {
    expect(b.d.length).toBe(5);
    expect(b.d[0]).toBe(days[3]);
    expect(b.adv).toEqual([103, 104, 105, 106, 107]);
  });

  it("aligns the desk stance to each day and names the days that have none", () => {
    expect(b.verdict).toEqual([null, "DEFENSIVE", "DEFENSIVE", "STAND ASIDE", "RECOVERY"]);
    expect(b.missing.some((m) => m.startsWith("legacy desk stance missing for 1 of 5 days"))).toBe(true);
  });

  it("reads the regime from the verdict block and keeps its field names", () => {
    expect(b.regime.state).toBe("RECOVERY");
    expect(b.regime.daysSinceFlush).toBe(4);
    expect(b.regime.lastFlush).toBe("2026-10-26");
  });

  it("keeps cluster scores for industries only, indexed by the radar dates", () => {
    expect(Object.keys(b.groupScore)).toEqual(["Banks", "Chem"]);
    expect(b.radarDates.length).toBe(6);
  });

  it("group moves: only groups with at least 5 members count, per day", () => {
    expect(b.groupMove.get(days[0]!)).toEqual([{ name: "Big", n: 10, v: 4 }]);
    expect(b.groupMove.get(days[1]!)).toEqual([{ name: "Big", n: 10, v: -2 }]);
    expect(b.missing.some((m) => m.includes("kept for the last 2 sessions"))).toBe(true);
  });

  it("with no monitor history the river has no days and says so through the empty series", () => {
    const e = buildBreadth({}, null, null, 60);
    expect(e.d.length).toBe(0);
    expect(e.regime.state).toBeNull();
  });
});
