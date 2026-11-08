import { describe, expect, it } from "vitest";
import { callOf, catalystWords, chipOf, excCells, hindcastLine, hindcastTip, presenceChips, replayParam, splitRows, windowNames, type Hindcast, type PresRow } from "./presence";
import { EXC_ORDER } from "./attention";

const base: PresRow = { s: "ACUTAAS", tier: "IGNITED", score: 0.85, rank: 1, exceptions: ["dvz", "tz", "ls", "volumeZ", "pocketPivot", "retAdr", "rs21"], exceptionCount: 7, retPct: 13.27, adrPct: 3.1324,
  parts: { dvz: 4.19, tz: 3.18, ls: 0.65, dcr: 0.8, catalystWindow: "results filed today" },
  chips: ["ACCUMULATION", "delivery z 4.19", "tickets z 3.18", "late lift 0.65", "volume z 5.38", "pocket pivot", "up 13.27%", "RS21 97", "13 peers with delivery up"],
  catalystKey: "filed_today", entry: { basis: "next-session buy-stop above today's high", level: 3900.05, alt: "next open" }, stop: { basis: "today's low", level: 3360.5, note: "wide" }, plain: "Big buyers were here on Tuesday: delivery far above its normal." };

describe("exception bar cells", () => {
  it("always ten cells in the PES 9.1 order", () => { const c = excCells(base); expect(c.map((x) => x.key)).toEqual([...EXC_ORDER]); expect(c).toHaveLength(10); });
  it("lit cells equal the exceptions array", () => { const c = excCells(base); expect(c.filter((x) => x.on).map((x) => x.key)).toEqual(["dvz", "tz", "ls", "volumeZ", "pocketPivot", "retAdr", "rs21"]); expect(c.filter((x) => x.on)).toHaveLength(base.exceptionCount); });
  it("lit cells carry words, the raw z lives in .raw only", () => { const d = excCells(base)[0]!; expect(d.words).toBe("delivery rare for this stock"); expect(d.raw).toMatch(/z 4\.19/); expect(d.words).not.toMatch(/4\.19/); });
  it("an unlit cell has neither words nor raw", () => { const c = excCells(base).find((x) => x.key === "dcr")!; expect(c.on).toBe(false); expect(c.words).toBeNull(); expect(c.raw).toBeNull(); });
});

describe("chips: at most 3, words only", () => {
  it("max 3 shown, all kept for the hover", () => { const { shown, all } = presenceChips(base); expect(shown).toHaveLength(3); expect(all.length).toBeGreaterThan(3); });
  it("no raw z, no code in the shown chips", () => { for (const c of presenceChips(base).shown) expect(c.text).not.toMatch(/\bz \d|RS21|dvz/); });
  it("class word, then delivery, then the up move", () => { expect(presenceChips(base).shown.map((c) => c.text)).toEqual(["buyers adding", "delivery rare for this stock", "up 13.3% on the day"]); });
  it("a class chip is words; DISTRIBUTION is marked", () => { expect(chipOf("DISTRIBUTION")!.text).toBe("✕ big sellers"); expect(chipOf("ACCUMULATION")!.text).toBe("buyers adding"); });
  it("RS21 becomes tenths", () => { expect(chipOf("RS21 97")!.text).toBe("beating 9 in 10 stocks this month"); });
});

describe("catalyst words", () => {
  it("reads the plain sentence first", () => expect(catalystWords({ ...base, plain: "Unusual activity on Tuesday. Results due tomorrow.", catalystKey: "results_in_1" })).toBe("Results due tomorrow"));
  it("falls back to the catalyst key", () => { expect(catalystWords(base)).toBe("Results filed today"); expect(catalystWords({ ...base, catalystKey: "results_in_3" })).toBe("Results in 3 sessions"); expect(catalystWords({ ...base, catalystKey: "none" })).toBe(""); });
});

describe("the call (audit D6, amended by PRESENCE_T1: the buy-stop lost money)", () => {
  it("a row with a plan is WATCH on the face, the levels are hover-only reference with the evidence", () => {
    const c = callOf(base); expect(c.kind).toBe("WATCH"); expect(c.text).toBe("WATCH"); expect(c.text).not.toMatch(/BUY|STOP|3,900/);
    expect(c.tip).toMatch(/3,900\.05/); expect(c.tip).toMatch(/3,360\.5/); expect(c.tip).toMatch(/reference only/); expect(c.tip).toMatch(/−0\.07R avg \(1,511 trades, last 12 months\)/);
  });
  it("no entry plan is WATCH too", () => { const c = callOf({ ...base, entry: null }); expect(c.kind).toBe("WATCH"); expect(c.tip).toMatch(/do not place an order/); });
  it("a negative (NOISE) row is STAND ASIDE, never a buy", () => expect(callOf({ ...base, tier: "NOISE", entry: null, stop: null }).kind).toBe("STAND ASIDE"));
  it("a veto is STAND ASIDE with the reason in words", () => { const c = callOf({ ...base, veto: "DISTRIBUTION" }); expect(c.kind).toBe("STAND ASIDE"); expect(c.text).toBe("STAND ASIDE: big players were selling (distribution)"); });
  it("a capacityNote adds a thin chip on the face and keeps WATCH", () => { const c = callOf({ ...base, capacityNote: "thin: median daily turnover Rs 1.4 Cr", mdvtCr: 1.4 }); expect(c.kind).toBe("WATCH"); expect(c.thin).toBe("thin ₹1.4 Cr/day"); expect(callOf(base).thin).toBeUndefined(); });
  it("a wide stop shows its size on the face", () => { expect(callOf(base).wide).toBe("wide stop 13.8%"); expect(callOf({ ...base, stop: { level: 3360.5 } }).wide).toBeUndefined(); });
});

describe("ordering and header", () => {
  const mk = (s: string, tier: string, rank: number | null): PresRow => ({ ...base, s, tier, rank });
  it("PRESENT+IGNITED by rank, BUILDING and NOISE kept apart, null rank last", () => {
    const r = splitRows([mk("C", "PRESENT", 3), mk("A", "IGNITED", 1), mk("B", "BUILDING", 2), mk("N", "NOISE", null), mk("D", "PRESENT", 2)]);
    expect(r.top.map((x) => x.s)).toEqual(["A", "D", "C"]); expect(r.building.map((x) => x.s)).toEqual(["B"]); expect(r.standAside.map((x) => x.s)).toEqual(["N"]);
  });
  it("window names sorted by rank", () => expect(windowNames([{ s: "Z", sessionsAhead: 1, rank: 9 }, { s: "Y", sessionsAhead: 2, rank: 2 }, { s: "X", sessionsAhead: 3, rank: null }])).toEqual(["Y", "Z", "X"]));
  /* fixture = the hindcast block of web/public/data/presence.json on 2026-10-28 (rows / byTier trimmed) */
  const HC: Hindcast = {
   "status": "SCORED",
   "asOf": "2026-10-27",
   "listSession": "2026-10-26",
   "generated": "2026-10-28T09:58:05+05:30",
   "source": "web/tools/top_movers_audit.py",
   "presentSetRows": 29,
   "scored": 29,
   "counts": {
    "PRESENCE_HIT": 4,
    "PRESENCE_MISS": 21,
    "PRESENCE_FALSE": 1,
    "PRESENCE_OTHER": 3,
    "noData": 0
   },
   "hitRate": 0.138,
   "falseRate": 0.034,
   "rowsShown": 101,
   "movers": 22,
   "moversCaught": 5,
   "precision": 0.0495,
   "recall": 0.2273,
   "replay": true,
   "replayNote": "List session 2026-10-26 is a backfilled replay (presence.py built 2026-10-28, data capped at 26-Oct). First live score: the 27-Oct list against 28-Oct, tonight."
  };
  it("hindcast line: null is the first night", () => expect(hindcastLine(null)).toBe("hindcast: first night"));
  it("hindcast line: the writer's real SCORED shape, with the replay mark", () => {
    expect(hindcastLine(HC)).toBe("yesterday's list: 4/29 moved ≥1.75 ADR, 1 fell · caught 5 of 22 big movers (replay)");
    expect(hindcastLine({ ...HC, replay: false })).toBe("yesterday's list: 4/29 moved ≥1.75 ADR, 1 fell · caught 5 of 22 big movers");
    expect(hindcastTip(HC)).toMatch(/backfilled replay/);
  });
  it("hindcast line: not SCORED prints the note, or the status in words", () => {
    expect(hindcastLine({ status: "NO_LIST", note: "no list for 2026-10-26 in the archive" })).toBe("hindcast: no list for 2026-10-26 in the archive");
    expect(hindcastLine({ status: "NOT_SCORED_YET" })).toBe("hindcast: not scored yet");
  });
  it("replay param only accepts a date", () => { expect(replayParam("?presence=2026-10-26")).toBe("2026-10-26"); expect(replayParam("?presence=../x")).toBeNull(); expect(replayParam("")).toBeNull(); });
});

describe("auction close (RB_AUCTION_FIX: F&O close is an auction price from 3 Aug 2026)", () => {
  const auc: PresRow = { ...base, s: "RELIANCE", exceptions: ["dvz", "tz"], exceptionCount: 2, auctionClose: true, auctionNote: "close is an auction price since 3 Aug 2026; late-session read unavailable", parts: { dvz: 2.4, tz: 1.7, ls: null, ls_auction: 0.4, dcr: 0.8 }, chips: ["HEAVY_DELIVERY_UP", "delivery z 2.40", "tickets z 1.70"] };
  it("the late-lift cell stays unlit, the other cells are unchanged", () => { const c = excCells(auc); expect(c.find((x) => x.key === "ls")!.on).toBe(false); expect(c.filter((x) => x.on).map((x) => x.key)).toEqual(["dvz", "tz"]); });
  it("the call is unchanged by the flag", () => expect(callOf(auc).kind).toBe(callOf({ ...auc, auctionClose: false }).kind));
});
