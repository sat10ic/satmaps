import { describe, expect, it } from "vitest";
import { attLevel, capLevel3, effectiveFlags, say, zWord, EXC_ORDER, type AttLevel } from "./attention";

describe("attLevel (flag count -> loudness)", () => {
  it("0 flags is level 0", () => expect(attLevel(0, 0)).toBe(0));
  it("1-3 flags is level 1", () => { for (const n of [1, 2, 3]) expect(attLevel(n, 0)).toBe(1); });
  it("4-5 flags is level 2", () => { for (const n of [4, 5]) expect(attLevel(n, 0)).toBe(2); });
  it("6 or more flags is level 3", () => { for (const n of [6, 7, 8, 10]) expect(attLevel(n, 0)).toBe(3); });
  it("bad input is quiet, not loud", () => { expect(attLevel(NaN, 0)).toBe(0); expect(attLevel(-2, 0)).toBe(0); });
  it("stackCount is accepted and does not move the level yet", () => { expect(attLevel(6, 0)).toBe(3); expect(attLevel(6, 5)).toBe(3); expect(attLevel(3, 5)).toBe(1); });
});

describe("correlated flags: dvz, volumeZ, retAdr are one family, at most 2 together", () => {
  it("effectiveFlags caps the family at 2", () => { expect(effectiveFlags(["dvz", "volumeZ", "retAdr"])).toBe(2); expect(effectiveFlags(["dvz", "volumeZ"])).toBe(2); expect(effectiveFlags(["dvz"])).toBe(1); expect(effectiveFlags(["tz", "ls", "dcr"])).toBe(3); });
  it("six flags that include the whole family are only 5 effective: level 2, not 3", () => { expect(attLevel(["dvz", "volumeZ", "retAdr", "tz", "ls", "dcr"])).toBe(2); });
  it("six independent flags still reach level 3", () => { expect(attLevel(["dvz", "volumeZ", "tz", "ls", "dcr", "rs21"])).toBe(3); expect(attLevel(["dvz", "retAdr", "tz", "ls", "dcr", "rs21", "coil"])).toBe(3); });
  it("a bare number is taken as already independent", () => expect(attLevel(6)).toBe(3));
});

describe("capLevel3: at most 5 rows stay at level 3, in rank order", () => {
  it("rows beyond the 5th level-3 row render as level 2", () => { const l: AttLevel[] = [3, 3, 2, 3, 3, 3, 3, 1, 3]; expect(capLevel3(l, 5)).toEqual([3, 3, 2, 3, 3, 3, 2, 1, 2]); });
  it("fewer than 5 is unchanged, other levels never move", () => { expect(capLevel3([3, 2, 1, 0, 3], 5)).toEqual([3, 2, 1, 0, 3]); });
  it("the default cap is 5", () => expect(capLevel3([3, 3, 3, 3, 3, 3]).filter((x) => x === 3)).toHaveLength(5));
});

describe("zWord ladder (1-2 above, 2-3 well above, >= 3 rare)", () => {
  it("under 1 is not an exception", () => { expect(zWord(0.99)).toBeNull(); expect(zWord(null)).toBeNull(); expect(zWord(-3)).toBeNull(); });
  it("1 to under 2", () => { expect(zWord(1)).toBe("above its usual"); expect(zWord(1.99)).toBe("above its usual"); });
  it("2 to under 3", () => { expect(zWord(2)).toBe("well above"); expect(zWord(2.99)).toBe("well above"); });
  it("3 and over", () => { expect(zWord(3)).toBe("rare for this stock"); expect(zWord(7.3)).toBe("rare for this stock"); });
});

/* one test per UAR B.2 routing row */
describe("say() per B.2 row: words when an exception, null when not, never a bare z or a code", () => {
  it("dvz", () => { expect(say("dvz", 1.2)).toBe("delivery above its usual"); expect(say("dvz", 2.4)).toBe("delivery well above its usual"); expect(say("dvz", 3.4)).toBe("delivery rare for this stock"); expect(say("dvz", 0.5)).toBeNull(); });
  it("tz (threshold 1.5)", () => { expect(say("tz", 1.4)).toBeNull(); expect(say("tz", 1.5)).toBe("ticket size above its usual"); expect(say("tz", 2.2)).toBe("ticket size well above its usual"); expect(say("tz", 3.2)).toBe("ticket size rare for this stock"); });
  it("ls (threshold 0.5 ADR)", () => { expect(say("ls", 0.49)).toBeNull(); expect(say("ls", 0.5)).toBe("bought into the close"); });
  it("dcr (threshold 0.85)", () => { expect(say("dcr", 0.84)).toBeNull(); expect(say("dcr", 0.93)).toBe("closed at 93% of its range"); });
  it("volumeZ (threshold 1, ladder)", () => { expect(say("volumeZ", 0.9)).toBeNull(); expect(say("volumeZ", 2.1)).toBe("volume well above its usual"); expect(say("volumeZ", 5.4)).toBe("volume rare for this stock"); });
  it("pocketPivot (true only)", () => { expect(say("pocketPivot", true)).toBe("up-volume beat every down day in 2 weeks"); expect(say("pocketPivot", false)).toBeNull(); });
  it("retAdr (threshold 1.5)", () => { expect(say("retAdr", 1.49)).toBeNull(); expect(say("retAdr", 4.2)).toBe("moved 4.2× a normal day"); expect(say("retAdr", 2)).toBe("moved 2× a normal day"); });
  it("rs21 (threshold 90, in tenths, never a percentile)", () => { expect(say("rs21", 89)).toBeNull(); expect(say("rs21", 90)).toBe("beating 9 in 10 stocks this month"); expect(say("rs21", 97)).toBe("beating 9 in 10 stocks this month"); expect(say("rs21", 100)).toBe("beating 10 in 10 stocks this month"); });
  it("compression (NR7 / inside day)", () => { expect(say("compression", true)).toBe("tightest day in 7"); expect(say("compression", false)).toBeNull(); });
  it("coil (threshold 1.1 ADR)", () => { expect(say("coil", 1.2)).toBeNull(); expect(say("coil", 0.96)).toBe("3 days inside 1 normal days"); expect(say("coil", 1.1)).toBe("3 days inside 1.1 normal days"); });
  it("0, false, null, undefined are no exception, for every metric", () => { for (const m of EXC_ORDER) { for (const v of [0, false, null, undefined]) expect(say(m, v as never)).toBeNull(); } });
  it("null / undefined never say anything", () => { for (const m of EXC_ORDER) { expect(say(m, null)).toBeNull(); expect(say(m, undefined)).toBeNull(); } });
  it("default copy contains no bare z value, no metric code and no percentile word", () => {
    const all = [say("dvz", 3.4), say("tz", 2.1), say("ls", 0.7), say("dcr", 0.9), say("volumeZ", 3), say("pocketPivot", true), say("retAdr", 3), say("rs21", 95), say("compression", true), say("coil", 0.9)];
    for (const t of all) { expect(t).toBeTruthy(); expect(t!).not.toMatch(/\bz\b|dvz|volumeZ|percentile|\bRS21\b/i); }
  });
});
