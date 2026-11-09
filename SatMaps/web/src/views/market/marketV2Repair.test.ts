/* MARKET v2 repair (9 Nov 2026): pins the payload-honesty helpers to the 8 Nov Muhurat payload shapes. */
import { describe, expect, it } from "vitest";
import { betsCover, calendarShort, calendarLine, fiiWord, holdState, plainReason, ribbonWithGaps, specialSessions } from "./marketV2Data";
import { marketV2Explain } from "@/lib/plain";
import { SPECIAL_SESSIONS } from "@/lib/specialSessions";

describe("MARKET v2 repair", () => {
  it("hold: a null run count is 'not computed' with the payload reason, never a count", () => {
    const tr = { state: null, n_runs: null, p_holds: null, median_run_sessions: null, not_covered: "no router state recorded for this session" };
    expect(holdState(tr)).toEqual({ kind: "none", reason: "no large-cap state recorded this session" });
    expect(holdState({ state: "EXPANDING", n_runs: 7 })).toEqual({ kind: "few", runs: 7 });
    expect(holdState({ state: "EXPANDING", n_runs: 125 })).toEqual({ kind: "dots" });
    expect(holdState(undefined).kind).toBe("none");
  });
  it("foreign futures: NOT-COVERED prints the payload reason", () => {
    const b = betsCover({ positioning: { status: "NOT-COVERED", reason: "NOT-COVERED: no participant OI for this session", value: null } });
    expect(b.covered).toBe(false);
    expect(b.reason).toBe("no data this session");
    expect(betsCover({ positioning: { sparkline: [] } }).covered).toBe(true);
    expect(plainReason(null)).toBeNull();
  });
  it("special sessions: payload field wins; the stopgap list flags 8 Nov on the calendar", () => {
    expect(specialSessions(null)["2026-11-08"]).toMatchObject({ kind: "MUHURAT", minutes: 60, source: "stopgap" });
    expect(specialSessions({ special_session: { date: "2026-12-01", kind: "SPECIAL_SESSION" } })["2026-12-01"]?.source).toBe("payload");
    expect(SPECIAL_SESSIONS["2026-11-08"]).toMatch(/one-hour/);
    const ms = { session: "2026-11-08", calendar: { next_expiry: { value: "2026-11-23" }, results_season: { value: true } } };
    expect(calendarShort(ms, null)).toBe("Calendar: Muhurat 08/11 · expiry 23/11 · results season");
    expect(calendarLine(ms, null)).toMatch(/Muhurat session 08\/11, one hour: prices counted, volume not compared/);
    expect(calendarShort({ ...ms, session: "2026-11-06" }, null)).toBe("Calendar: expiry 23/11 · results season");
  });
  it("foreign cash: flat inside the payload's noise band or on a special session, else the sign", () => {
    const ms = (v: number, band: boolean) => ({ fii_dii: { fii_net_cr: { value: v }, fii_noise_band: { value: band } } });
    expect(fiiWord(ms(-0.25, true), false)).toEqual({ word: "flat", flat: true });
    expect(fiiWord(ms(-3000, false), true)?.word).toBe("flat");
    expect(fiiWord(ms(-3000, false), false)?.word).toBe("selling");
    expect(fiiWord(ms(4000, false), false)?.word).toBe("buying");
    expect(fiiWord({}, false)).toBeNull();
  });
  it("explainer prints the payload's name count", () => {
    expect(marketV2Explain(771)).toMatch(/share of 771 liquid names/);
    expect(marketV2Explain(null)).not.toMatch(/785/);
  });
  it("ribbon: sessions missing from mood_calendar are gap cells, today carries the given mood", () => {
    const cells = ribbonWithGaps({ "2026-11-03": { mood: "sunny", router: "EXPANDING" }, "2026-10-30": { mood: "sunny", router: "EXPANDING" } }, ["2026-10-30", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-08"], "2026-11-08", 6, { mood: "bumpy", router: "EXPANDING", phase: "BOUNCE" });
    expect(cells.map((c) => c.date)).toEqual(["2026-10-30", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-08"]);
    expect(cells.filter((c) => c.mood == null).map((c) => c.date)).toEqual(["2026-11-04", "2026-11-05", "2026-11-06"]);
    expect(cells[5]).toMatchObject({ mood: "bumpy", today: true, tick: false });
  });
});
