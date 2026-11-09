import { describe, expect, it } from "vitest";
import { brokeShare, buyRows, day2, day2History, epVerdict, multiples, yMax, waffleGroups, type EventLite, type Ladder } from "./epV2Data";

const ev = (s: string, state: EventLite["state"], o: Partial<EventLite> = {}): EventLite => ({ s, d: "2026-11-01", state, actionable: false, move: 10, age: 3, ft: null, riskAdr: null, risk: 5, drift: 0, delayed: false, ...o });

describe("EP v2 data", () => {
  it("waffle groups keep every event and count rings", () => {
    const g = waffleGroups([ev("A", "Holding", { actionable: true }), ev("B", "Broken"), ev("C", "Pulled back", { actionable: true }), ev("D", "Holding")]);
    expect(g.map((x) => [x.label, x.items.length, x.ringed])).toEqual([["Holding", 2, 1], ["Pulled back", 1, 1], ["Gave it back", 1, 0]]);
  });
  it("broken share is computed from study.all, not typed", () => {
    expect(brokeShare({ brk20: 37, n20: 680 })).toBe("37 in 100 gave it all back within a month (study of 680 jumps)");
    expect(brokeShare({})).toBeNull();
  });
  it("verdict carries the mood; evidence word stays out of the face word", () => {
    const lane = { id: "EP_8_12_GAP", by_mood: { bumpy: { word: "UNTESTED", n: 56, number: "lift +1.38 (n 56, CI +0.39 to +2.35)" }, stormy: { word: "UNTESTED", n: 7, insufficient: true } } };
    const v = epVerdict(lane, "bumpy");
    expect(v.word).toBe("Being tested in bumpy markets");
    expect(v.sentence).toMatch(/beat random picks so far/);
    expect(v.word).not.toMatch(/UNTESTED|PROVEN/);
    expect(epVerdict(lane, "stormy").word).toBe("Not enough proof yet in stormy markets");
    expect(epVerdict(null, "sunny").word).toBe("Not enough proof yet in sunny markets");
  });
  it("small multiples read EP cohort, next-open fill, per router state; min n 20", () => {
    const L: Ladder = { cells: [
      { cohort: "EP", router_state: "CHOPPY", gap_bucket: "8-12%", shape: "gap", n_candidates: 69, day2_open: { horizons: { D1: { n: 69, median_return_pct: 1.48 }, D60: { n: 19, median_return_pct: 5 } } } },
      { cohort: "dEP", router_state: "CHOPPY", gap_bucket: "8-12%", shape: "gap", n_candidates: 50, day2_open: { horizons: { D1: { n: 50, median_return_pct: -9 } } } },
    ] };
    const p = multiples(L, ["CHOPPY", "EXPANDING"]);
    expect(p).toHaveLength(4);
    const lane = p.find((x) => x.lane)!;
    expect(lane.series).toHaveLength(1);
    expect(lane.series[0]!.pts.map((x) => x.enough)).toEqual([true, false, false, false, false, false]);
    expect(lane.series[0]!.pts[0]!.med).toBe(1.48);
    expect(yMax(p)).toBe(5);
  });
  it("buy rows: actionable only, closest stop first", () => {
    const r = buyRows([ev("A", "Holding", { actionable: true, riskAdr: 3 }), ev("B", "Pulled back", { actionable: true, riskAdr: 0.4 }), ev("C", "Holding", { riskAdr: 0.1 })]);
    expect(r.map((x) => x.s)).toEqual(["B", "A"]);
  });
  it("day 2: last 10 sessions and a computed comparison", () => {
    expect(day2([ev("A", "Holding", { age: 0 }), ev("B", "Holding", { age: 4 }), ev("C", "Holding", { age: 1 }), ev("D", "Holding", { age: 11 })]).map((x) => x.s)).toEqual(["C", "B"]);
    const h = day2History([{ dim: "Second day (returns from day-2 close)", b: "Followed through", n: 159, med20: -4.05, n20: 153 }, { dim: "Second day (returns from day-2 close)", b: "No follow-through", n: 548, med20: -2.02, n20: 527 }]);
    expect(h?.sentence).toBe("1 month later, confirmed jumps did worse (−4.0% vs −2.0%).");
    expect(day2History([])).toBeNull();
  });
});
