import { describe, expect, it } from "vitest";
import { CON_WIN, buildConstellation, firstDotFrame, groupFrames, memberFrame, type MemberHistoryIn, type TodayIn } from "./conceptConstellation";

const DATES = ["2026-10-23", "2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"];
const flat = (v: number) => DATES.map((d) => [d, v] as [string, number]);

/* six group sessions. Member history is a separate file: the last `len` sessions, one row per member, daily d1 values. */
function today(): TodayIn {
  return {
    session: "2026-10-30",
    groups: {
      industry: [
        { name: "Banks", count: 6, state: "ACTIVE", vsMarket1M: 1.2, members: ["X", "Y"], seq20: flat(1), up20: DATES.map((d) => [d, 60, 6] as [string, number, number]), win: { "5D": { median: 4.1, upPct: 80, spread: 2 } } },
        { name: "Chemicals", count: 4, state: null, members: ["Z"], seq20: flat(-0.5), up20: DATES.map((d) => [d, 30, 4] as [string, number, number]) },
        { name: "No history", count: 3, members: [], seq20: undefined, up20: undefined },
      ],
    },
    rows: [
      { s: "X", ind: "Banks", ret: { "1D": 1, "5D": 5, "1M": 9 }, rs63Pctile: 70, adtvCr: 12 },
      { s: "Y", ind: "Banks", ret: {} },
      { s: "Z", ind: "Chemicals" },
    ],
  };
}

/* member_history.json shape: dates[] and members {SYM: {d1, r5}} covering the last `len` sessions */
function history(len: number, xD1?: (number | null)[]): MemberHistoryIn {
  return {
    dates: DATES.slice(DATES.length - len),
    members: {
      X: { d1: xD1 ?? Array.from({ length: len }, () => 1), r5: [] },
      Y: { d1: Array.from({ length: len }, (_, i) => (i % 2 ? 1 : 0)), r5: [] },
    },
  };
}

describe("concept 1 adapter: groups from today_slice, members from member_history.json", () => {
  it("keeps only groups with 20-session series and aligns member history to the group dates", () => {
    const c = buildConstellation(today(), history(5));
    expect(c.groups.map((g) => g.name)).toEqual(["Banks", "Chemicals"]);
    expect(c.dates.length).toBe(6);
    expect(c.memberSessions).toBe(5);
    expect(c.memberOffset).toBe(1);
  });

  it("names the file and the coverage when member history is shorter than the session series", () => {
    const c = buildConstellation(today(), history(5));
    expect(c.missing.some((m) => m.startsWith("member history: 5 of 6 sessions") && m.includes("member_history.json"))).toBe(true);
    expect(c.missing.some((m) => m.startsWith("vs-market 1M missing for 1 groups"))).toBe(true);
  });

  it("member dots start only where the whole window is covered", () => {
    const c = buildConstellation(today(), history(5));
    expect(firstDotFrame(c)).toBe(5);
    const banks = c.groups[0]!;
    expect(memberFrame(c, banks, 4)).toEqual([]);
    expect(memberFrame(c, banks, 5).map((m) => m.s)).toEqual(["X", "Y"]);
  });

  it("a full 20-session member history gives dots from the first full window and no gap note", () => {
    const c = buildConstellation(today(), history(6));
    expect(c.memberOffset).toBe(0);
    expect(firstDotFrame(c)).toBe(CON_WIN - 1);
    expect(c.missing.some((m) => m.startsWith("member history"))).toBe(false);
  });

  it("a null day drops that member from the frame, not the whole group", () => {
    const c = buildConstellation(today(), history(6, [1, 1, null, 1, 1, 1]));
    const banks = c.groups[0]!;
    /* the null sits at index 2, inside both 5-day windows that exist here: X drops out, Y stays */
    expect(memberFrame(c, banks, 4).map((m) => m.s)).toEqual(["Y"]);
    expect(memberFrame(c, banks, 5).map((m) => m.s)).toEqual(["Y"]);
  });

  it("with no member file the calm note says it is not loaded and there are no dots", () => {
    const c = buildConstellation(today(), null);
    expect(c.memberSessions).toBe(0);
    expect(c.missing.some((m) => m.includes("not loaded (member_history.json)"))).toBe(true);
    expect(memberFrame(c, c.groups[0]!, 5)).toEqual([]);
  });

  it("group frames are null before the window fills and compound the window after", () => {
    const c = buildConstellation(today(), history(5));
    const { x, y } = groupFrames(c.groups[0]!, 6);
    expect(x.slice(0, 4)).toEqual([null, null, null, null]);
    expect(x[4]).toBeCloseTo((Math.pow(1.01, 5) - 1) * 100, 6);
    expect(y[4]).toBeCloseTo(60, 6);
  });
});

