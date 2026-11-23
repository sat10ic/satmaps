/* The four leak meters and plan-fill matching (spec 6.4, 7), each case worked out by hand in its comment. Every trade here is invented. */
import { describe, expect, it } from "vitest";
import { analyse, emptyJournal, episodes, readWindow, runOf, sessionsBetween, sizeByRule, valueAt, weeks13, type Fill, type Journal, type Plan, type Px } from "./model";

let n = 0;
const F = (symbol: string, side: "BUY" | "SELL", qty: number, price: number, traded_at: string): Fill => ({ fill_id: `f${++n}`, symbol, exchange: "NSE", side, qty, price, traded_at, source: "manual", imported_at: "x", updated_at: "x" });
const PL = (o: Partial<Plan> & Pick<Plan, "symbol" | "plan_date" | "buy_price" | "exit_price" | "shares">): Plan => ({
  plan_id: `p${++n}`, created_at: `${o.plan_date}T08:00:00`, updated_at: "x", valid_sessions: 3, entry_kind: "limit", exit_basis: "close", max_fill: null, risk_rs: 0, lane: "my own", reason: "",
  account_rs: 150000, risk_pct: 1, revisions: [], ...o });
const J = (plans: Plan[], fills: Fill[], s: Partial<Journal["settings"]> = {}): Journal => { const j = emptyJournal(); j.plans = plans; j.fills = fills; j.settings = { ...j.settings, ...s }; return j; };
/** weekday bars from a start date, one close each (open = high = low = close unless given) */
function bars(start: string, closes: (number | [number, number])[]): Px[] {
  const out: Px[] = []; const d = new Date(`${start}T00:00:00Z`);
  for (const c of closes) { while (d.getUTCDay() === 0 || d.getUTCDay() === 6) d.setUTCDate(d.getUTCDate() + 1); const [o, cl] = Array.isArray(c) ? c : [c, c]; out.push({ t: d.toISOString().slice(0, 10), o, h: Math.max(o, cl), l: Math.min(o, cl), c: cl }); d.setUTCDate(d.getUTCDate() + 1); }
  return out;
}

describe("the worked case (spec 7.6)", () => {
  /* b 100, s0 95, P 60 (R = 300), m 101.5; bought 60 at 101 -> gap (101-100)/5 = +0.20, rupees 60 x 1 = 60, not above m.
     Closes: Mon 3 Nov 101 (buy day), Tue 99, Wed 94.5 = d0, Thu 94, Fri 93 sold (two sessions after d0) -> k = 2 - 1 = 1;
     below exit (95-93)/5 = 0.40; rupees 60 x 2 = 120 late. Result 60 x (93-101) = -480 = -1.6 x R. Size A = 60 x 6 = 360 = 1.2 x plan: on plan. */
  const px = { AAA: bars("2026-11-03", [101, 99, 94.5, 94, 93]) };
  const j = J([PL({ symbol: "AAA", plan_date: "2026-11-03", buy_price: 100, exit_price: 95, shares: 60, max_fill: 101.5, created_at: "2026-11-02T20:00:00" })],
    [F("AAA", "BUY", 60, 101, "2026-11-03T09:30:00"), F("AAA", "SELL", 60, 93, "2026-11-07T15:00:00")]);
  const a = analyse(j, px), t = a.trades[0]!;
  it("entry gap +0.20 and Rs 60, not above the highest price", () => { expect(t.entry!.gap).toBeCloseTo(0.2, 9); expect(t.entry!.rs).toBeCloseTo(60, 9); expect(t.entry!.aboveMax).toBe(false); expect(t.entry!.off).toBe(true); });
  it("d0 = the first close under 95; k = 1; 0.40 below; Rs 120 late", () => { expect(t.exit!.d0).toBe("2026-11-05"); expect(t.exit!.k).toBe(1); expect(t.exit!.below).toBeCloseTo(0.4, 9); expect(t.exit!.rs).toBeCloseTo(120, 9); expect(t.exit!.late).toBe(true); });
  it("result -480 = -1.6 x planned risk", () => { expect(t.result).toBeCloseTo(-480, 9); expect(t.result! / t.R!).toBeCloseTo(-1.6, 9); });
  it("size 360 = 1.2 x plan: on plan, no size rupees", () => { expect(t.size!.A).toBeCloseTo(360, 9); expect(t.size!.vsPlan).toBeCloseTo(1.2, 9); expect(t.size!.off).toBe(false); expect(t.size!.rs).toBe(0); });
  it("the hero sums the dated amounts: sold late 120, bought late 60", () => {
    const w = readWindow(a, "all"); expect(w.hero.map((h) => [h.kind, Math.round(h.rs)])).toEqual([["exit", 120], ["entry", 60], ["size", 0], ["count", 0]]);
    expect(w.word).toBe("Leaking"); expect(w.say).toBe("Selling late cost ₹120 across all your trades, the most of four leaks; 1 of 1 trades went off plan."); expect(w.result).toBeCloseTo(-480, 9);
  });
});

describe("bought late (7.1)", () => {
  it("a gap at or under the tolerance is on plan and costs nothing; a buy above the highest price is off plan whatever the gap", () => {
    /* b 200, s0 190 (r 10): bought at 201 -> gap 0.10, not above 0.10: on plan. m 200.5: the 201 fill is above it -> off plan, rupees 50 x 1 = 50 */
    const px = { BBB: bars("2026-11-02", [200, 200, 200]) };
    const p1 = PL({ symbol: "BBB", plan_date: "2026-11-02", buy_price: 200, exit_price: 190, shares: 50, created_at: "2026-11-01T20:00:00" });
    const a1 = analyse(J([p1], [F("BBB", "BUY", 50, 201, "2026-11-02T10:00:00")]), px).trades[0]!;
    expect(a1.entry!.gap).toBeCloseTo(0.1, 9); expect(a1.entry!.off).toBe(false); expect(a1.entry!.rs).toBe(0);
    const p2 = { ...p1, plan_id: "p-m", max_fill: 200.5 };
    const a2 = analyse(J([p2], [F("BBB", "BUY", 50, 201, "2026-11-02T10:00:00")]), px).trades[0]!;
    expect(a2.entry!.aboveMax).toBe(true); expect(a2.entry!.off).toBe(true); expect(a2.entry!.rs).toBeCloseTo(50, 9);
  });
  it("next open: the planned buy is that session's real open when on file; rupees count only min(Q, P) shares", () => {
    /* estimate 100, s0 95; real open on the buy day 102 -> b = 102, r = 7; bought 80 at 103 (P 60): gap 1/7, rupees 60 x 1 = 60 */
    const px = { CCC: bars("2026-11-02", [[102, 104], 104]) };
    const p = PL({ symbol: "CCC", plan_date: "2026-11-02", buy_price: 100, exit_price: 95, shares: 60, entry_kind: "next_open", created_at: "2026-10-30T20:00:00" });
    const t = analyse(J([p], [F("CCC", "BUY", 80, 103, "2026-11-02T09:16:00")]), px).trades[0]!;
    expect(t.entry!.bSrc).toBe("open"); expect(t.entry!.b).toBe(102); expect(t.entry!.gap).toBeCloseTo(1 / 7, 9); expect(t.entry!.rs).toBeCloseTo(60, 9);
    const t2 = analyse(J([p], [F("CCC", "BUY", 80, 103, "2026-11-02T09:16:00")]), {}).trades[0]!;
    expect(t2.entry!.bSrc).toBe("estimate"); expect(t2.entry!.b).toBe(100);
  });
});

describe("sold late (7.2)", () => {
  const p = (o: Partial<Plan> = {}) => PL({ symbol: "DDD", plan_date: "2026-11-02", buy_price: 100, exit_price: 95, shares: 100, created_at: "2026-11-01T20:00:00", ...o });
  it("sold at the d0 close: k = 0, a grey gap, not a leak", () => {
    /* closes 100, 93 (d0), sold 100 at 93 the same session -> k = max(0, 0 - 0 - 1) = 0; Rs 200 under the exit, grey */
    const px = { DDD: bars("2026-11-02", [100, 93, 92]) };
    const a = analyse(J([p()], [F("DDD", "BUY", 100, 100, "2026-11-02T10:00:00"), F("DDD", "SELL", 100, 93, "2026-11-03T15:20:00")]), px);
    const t = a.trades[0]!; expect(t.exit!.k).toBe(0); expect(t.exit!.gap).toBe(true); expect(t.exit!.late).toBe(false); expect(t.exit!.rs).toBeCloseTo(200, 9);
    expect(a.leaks.filter((l) => l.kind === "exit")).toEqual([]); expect(a.greys.find((g) => g.kind === "exit")!.rs).toBeCloseTo(200, 9);
  });
  it("no prices on file: sessions not counted, the whole amount under the exit price counts as late", () => {
    const a = analyse(J([p()], [F("DDD", "BUY", 100, 100, "2026-11-02T10:00:00"), F("DDD", "SELL", 100, 93, "2026-11-03T15:20:00")]), {});
    const t = a.trades[0]!; expect(t.exit!.noPrices).toBe(true); expect(t.exit!.k).toBeNull(); expect(t.exit!.late).toBe(true); expect(a.leaks.find((l) => l.kind === "exit")!.rs).toBeCloseTo(200, 9);
  });
  it("open and late: pending rupees min(held, P) x (s - last close), not added to the total", () => {
    /* closes 100, 94 (d0), 93, 92 (last); still holding 100: k = 3 - 1 - 1 = 1; pending 100 x (95 - 92) = 300 */
    const px = { DDD: bars("2026-11-02", [100, 94, 93, 92]) };
    const a = analyse(J([p()], [F("DDD", "BUY", 100, 100, "2026-11-02T10:00:00")]), px), t = a.trades[0]!;
    expect(t.open).toBe(true); expect(t.exit!.k).toBe(1); expect(t.exit!.pending).toBeCloseTo(300, 9); expect(a.leaks).toEqual([]);
    const w = readWindow(a, "all"); expect(w.word).toBe("Past your exit"); expect(w.say).toBe("DDD is 1 session past the exit price you wrote: ₹300 under it at the 5 Nov close.");
  });
  it("a lowered exit price is ignored; a raised one is honoured from the next session", () => {
    /* original 95; closes 100, 96, 94 ... lowered to 90 on day 1: the meter keeps 95, d0 = day 3 (94 < 95).
       raised to 97 on day 1 (before day 2 opens): d0 = day 2 (96 < 97) */
    const px = { DDD: bars("2026-11-02", [100, 96, 94, 93]) };
    const fills = [F("DDD", "BUY", 100, 100, "2026-11-02T10:00:00"), F("DDD", "SELL", 100, 93, "2026-11-05T15:00:00")];
    const lowered = p({ exit_price: 90, revisions: [{ at: "2026-11-02T20:00:00", field: "exit_price", from: 95, to: 90 }] });
    const tl = analyse(J([lowered], fills), px).trades[0]!; expect(tl.s0).toBe(95); expect(tl.exit!.d0).toBe("2026-11-04"); expect(tl.exit!.s).toBe(95);
    const raised = p({ exit_price: 97, revisions: [{ at: "2026-11-02T20:00:00", field: "exit_price", from: 95, to: 97 }] });
    const tr = analyse(J([raised], fills), px).trades[0]!; expect(tr.exit!.d0).toBe("2026-11-03"); expect(tr.exit!.s).toBe(97);
    /* sold at 93 two sessions after d0 (day 2 -> day 4): k = 1; rupees 100 x (97 - 93) = 400; below = 4 / 5 (r from the original plan) */
    expect(tr.exit!.k).toBe(1); expect(tr.exit!.rs).toBeCloseTo(400, 9); expect(tr.exit!.below).toBeCloseTo(0.8, 9);
    expect(valueAt(raised, "exit_price", "2026-11-02T10:00:00")).toBe(95);
  });
});

describe("size off plan (7.3)", () => {
  const px = { EEE: bars("2026-11-02", [100, 98, 97]) };
  const p = PL({ symbol: "EEE", plan_date: "2026-11-02", buy_price: 100, exit_price: 95, shares: 100, created_at: "2026-11-01T20:00:00" });
  it("bigger on a loser: (Q - P) x (x - f) = 50 x (97 - 100) = -150 -> Rs 150; 1.5 x plan, off", () => {
    const t = analyse(J([p], [F("EEE", "BUY", 150, 100, "2026-11-02T10:00:00"), F("EEE", "SELL", 150, 97, "2026-11-04T15:00:00")]), px).trades[0]!;
    expect(t.size!.vsPlan).toBeCloseTo(1.5, 9); expect(t.size!.off).toBe(true); expect(t.size!.rs).toBeCloseTo(150, 9); expect(t.size!.saved).toBe(0);
  });
  it("smaller on a loser saved money (grey); micro against the rule: A / (150000 x 1%) under 0.5", () => {
    /* bought 40 of 100: A = 40 x 5 = 200 -> 0.4 x plan (off), 200 / 1500 = 0.13 x rule (much smaller); (40 - 100) x (97 - 100) = +180 saved */
    const a = analyse(J([p], [F("EEE", "BUY", 40, 100, "2026-11-02T10:00:00"), F("EEE", "SELL", 40, 97, "2026-11-04T15:00:00")]), px), t = a.trades[0]!;
    expect(t.size!.vsPlan).toBeCloseTo(0.4, 9); expect(t.size!.vsRule).toBeCloseTo(200 / 1500, 9); expect(t.size!.micro).toBe(true); expect(t.size!.rs).toBe(0); expect(t.size!.saved).toBeCloseTo(180, 9);
    expect(a.greys.find((g) => g.kind === "size")!.rs).toBeCloseTo(180, 9);
  });
  it("sizing by the plan step's rule: floor(min(150000 x 1% / 5, 150000 x 25% / 100)) = floor(min(300, 375)) = 300", () => {
    expect(sizeByRule(150000, 1, 100, 95)).toBe(300); expect(sizeByRule(150000, 1, 1000, 990)).toBe(37); expect(sizeByRule(150000, 1, 100, 100)).toBe(0);
  });
});

describe("too many trades (7.4)", () => {
  it("cap 2: the third new trade of a week is over; adds do not count; No plan trades do; rupees = min(0, sum of over-cap results)", () => {
    /* Mon 2 Nov: A buy; Tue: A add, B buy (no plan); Wed: C buy (3rd new trade -> over), D buy (4th -> over).
       C lost 100, D made 30: week sum over the cap = -70 -> Rs 70 */
    const fills = [F("A", "BUY", 10, 10, "2026-11-02T10:00:00"), F("A", "BUY", 10, 10, "2026-11-03T10:00:00"), F("B", "BUY", 10, 10, "2026-11-03T11:00:00"),
      F("C", "BUY", 10, 50, "2026-11-04T10:00:00"), F("C", "SELL", 10, 40, "2026-11-05T10:00:00"), F("D", "BUY", 10, 20, "2026-11-04T11:00:00"), F("D", "SELL", 10, 23, "2026-11-06T10:00:00")];
    const a = analyse(J([], fills, { week_cap: 2 }), {}), wk = a.weeks.get("2026-11-02")!;
    expect(wk.count).toBe(4); expect(wk.over).toBe(2); expect(wk.overRs).toBe(70);
    expect(a.trades.filter((t) => t.overCap).map((t) => t.symbol)).toEqual(["C", "D"]);
    expect(a.leaks).toEqual([{ kind: "count", date: "2026-11-06", rs: 70, sym: "C, D", key: "2026-11-02" }]);
    expect(weeks13(a).at(-1)!.monday).toBe("2026-11-02");
  });
});

describe("matching plans and fills (6.4)", () => {
  it("rule 1: a trade opens at a buy with no shares, adds stay in it, it closes at zero; rule 5: a sell with nothing held is an orphan", () => {
    const fs = [F("X", "SELL", 5, 10, "2026-11-02T09:30:00"), F("X", "BUY", 10, 10, "2026-11-02T10:00:00"), F("X", "BUY", 5, 11, "2026-11-03T10:00:00"), F("X", "SELL", 15, 12, "2026-11-04T10:00:00"), F("X", "BUY", 3, 12, "2026-11-05T10:00:00")];
    const e = episodes(fs); expect(e.eps.map((x) => x.length)).toEqual([3, 1]); expect(e.closed).toEqual([true, false]); expect(e.orphans.map((f) => f.fill_id)).toEqual([fs[0]!.fill_id]);
    const a = analyse(J([], fs), {}); expect(a.tray.filter((t) => t.kind === "orphan")).toHaveLength(1);
    expect(analyse({ ...J([], fs), ignored: [fs[0]!.fill_id] }, {}).tray.filter((t) => t.kind === "orphan")).toHaveLength(0);
  });
  it("rule 2: written before the first buy, within valid sessions of plan_date; no buy time = before 15:30 that day", () => {
    const fill = F("Y", "BUY", 10, 100, "2026-11-05T10:00:00");
    const ok = PL({ symbol: "Y", plan_date: "2026-11-03", buy_price: 100, exit_price: 95, shares: 10, created_at: "2026-11-02T20:00:00" }); /* Tue 3 -> Thu 5 = 2 sessions < 3 */
    const tooOld = PL({ symbol: "Y", plan_date: "2026-10-30", buy_price: 100, exit_price: 95, shares: 10, created_at: "2026-10-29T20:00:00" }); /* Fri 30 -> Thu 5 = 4 sessions */
    const after = PL({ symbol: "Y", plan_date: "2026-11-05", buy_price: 100, exit_price: 95, shares: 10, created_at: "2026-11-05T11:00:00" });
    expect(sessionsBetween("2026-11-03", "2026-11-05", null)).toBe(2); expect(sessionsBetween("2026-10-30", "2026-11-05", null)).toBe(4);
    expect(analyse(J([ok], [fill]), {}).trades[0]!.plan?.plan_id).toBe(ok.plan_id);
    expect(analyse(J([tooOld], [fill]), {}).trades[0]!.plan).toBeNull();
    expect(analyse(J([after], [fill]), {}).trades[0]!.plan).toBeNull();
    const noTime = F("Y", "BUY", 10, 100, "2026-11-05");
    const t = analyse(J([after], [noTime]), {}).trades[0]!; expect(t.timeUnknown).toBe(true); expect(t.plan?.plan_id).toBe(after.plan_id);
  });
  it("rule 3: of several qualifying plans the latest written wins, the others are not taken; rule 7: past validity with no buy = not taken", () => {
    const a1 = PL({ symbol: "Z", plan_date: "2026-11-03", buy_price: 100, exit_price: 95, shares: 10, created_at: "2026-11-02T19:00:00" });
    const a2 = PL({ symbol: "Z", plan_date: "2026-11-03", buy_price: 101, exit_price: 96, shares: 10, created_at: "2026-11-02T21:00:00" });
    const a = analyse(J([a1, a2], [F("Z", "BUY", 10, 101, "2026-11-03T10:00:00"), F("Q", "BUY", 1, 1, "2026-11-20T10:00:00")]), {});
    expect(a.trades.find((t) => t.symbol === "Z")!.plan?.plan_id).toBe(a2.plan_id);
    expect(a.plans.map((p) => p.status)).toEqual(["not taken", "matched"]);
  });
  it("rule 4: no qualifying plan = a No plan trade: counted in the verdict and the weekly count, not in the other meters", () => {
    const a = analyse(J([], [F("N", "BUY", 10, 100, "2026-11-03T10:00:00"), F("N", "SELL", 10, 90, "2026-11-04T10:00:00")]), {});
    const t = a.trades[0]!; expect(t.plan).toBeNull(); expect(t.entry).toBeNull(); expect(t.exit).toBeNull(); expect(t.size).toBeNull(); expect(a.weeks.get("2026-11-02")!.count).toBe(1);
    const w = readWindow(a, "all"); expect(w.word).toBe("Leaking"); expect(w.say).toBe("Nothing was lost to the four leaks across all your trades; 0 of 1 trades went off plan. 1 had no plan.");
    expect(a.tray.map((x) => x.kind)).toEqual(["noplan"]);
  });
  it("rule 6: a manual match wins; a manual match to a plan written after the buy is left out of entry and size", () => {
    const fill = F("M", "BUY", 10, 105, "2026-11-03T10:00:00");
    const late = PL({ symbol: "M", plan_date: "2026-11-03", buy_price: 100, exit_price: 95, shares: 10, created_at: "2026-11-03T18:00:00" });
    const j = J([late], [fill]); j.matches[fill.fill_id] = late.plan_id;
    const t = analyse(j, {}).trades[0]!; expect(t.how).toBe("after"); expect(t.entry).toBeNull(); expect(t.size).toBeNull(); expect(t.exit).not.toBeNull();
    const ok = PL({ symbol: "M", plan_date: "2026-11-03", buy_price: 100, exit_price: 95, shares: 10, created_at: "2026-11-02T18:00:00" });
    const j2 = J([ok], [fill]); j2.matches[fill.fill_id] = "none"; expect(analyse(j2, {}).trades[0]!.plan).toBeNull();
  });
  it("the verdict order: no trades, on plan; the window is a sum of dated amounts", () => {
    expect(readWindow(analyse(emptyJournal(), {}, "2026-11-23"), "4w").say).toBe("No trades on file for the last 4 weeks.");
    const pj = J([PL({ symbol: "P", plan_date: "2026-11-20", buy_price: 10, exit_price: 9, shares: 1 })], []);
    expect(readWindow(analyse(pj, {}, "2026-11-23"), "4w", 1).say).toBe("1 plan written, no fills yet.");
    const px = { OK: bars("2026-11-02", [100, 102, 104]) };
    const a = analyse(J([PL({ symbol: "OK", plan_date: "2026-11-02", buy_price: 100, exit_price: 95, shares: 100, created_at: "2026-11-01T20:00:00" })],
      [F("OK", "BUY", 100, 100, "2026-11-02T10:00:00"), F("OK", "SELL", 100, 104, "2026-11-04T15:00:00")]), px);
    const w = readWindow(a, "4w"); expect(w.word).toBe("On plan"); expect(w.say).toBe("The one trade in the last 4 weeks kept to its plan."); expect(w.result).toBe(400);
    expect(runOf(a, "exit")).toEqual([]);
  });
});
