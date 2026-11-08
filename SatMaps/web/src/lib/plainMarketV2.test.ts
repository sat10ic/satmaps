import { describe, expect, it } from "vitest";
import { herdWord, holdOddsWord, MARKET_GAUGE_LABEL, MARKET_V2_EXPLAIN, marketGaugeWord } from "./plain";
import { backdropCells, herdBandPos, holdDots, industryBars, layerTone, riverDays, risersWon, sectorRows, calendarLine, cashBars, tierBars, blockBars, betsSeries } from "@/views/market/marketV2Data";

describe("MARKET v2 plain words", () => {
  it("gauge words read thirds of the own-normal band", () => {
    expect(marketGaugeWord("vix", 81)).toBe("high");
    expect(marketGaugeWord("vix", 20)).toBe("calm");
    expect(marketGaugeWord("dispersion", 20)).toBe("low");
    expect(marketGaugeWord("breadth.pct_above_50d", 43.3)).toBe("normal");
    expect(marketGaugeWord("fii", 75)).toBe("buying");
    expect(marketGaugeWord("thrust", 0)).toBe("no");
    expect(marketGaugeWord("hurst", 50, 0.499)).toBe("near random");
    expect(marketGaugeWord("hurst", 60, 0.6)).toBe("sticking");
    expect(marketGaugeWord("corr", null)).toBe("not read yet");
  });
  it("labels avoid the vocabulary terms that need their own explainer", () => {
    expect(Object.keys(MARKET_GAUGE_LABEL)).toHaveLength(9);
    for (const v of Object.values(MARKET_GAUGE_LABEL)) expect(v).not.toMatch(/\btrend|thrust|breadth|washout|stocks moving together/i);
    expect(MARKET_V2_EXPLAIN).toMatch(/nerves/i);
    expect(MARKET_V2_EXPLAIN).toMatch(/above 50-day/);
    expect(MARKET_V2_EXPLAIN).toMatch(/breadth/);
  });
  it("herd and hold-odds words", () => {
    expect(herdWord("mid")).toBe("normal");
    expect(herdWord("high")).toBe("moving as a herd");
    expect(herdWord(undefined)).toBe("not read yet");
    expect(holdOddsWord(0.495507)).toBe("about 1 in 2");
    expect(holdOddsWord(0.240885)).toBe("about 1 in 4");
    expect(holdOddsWord(0)).toBe("never in history");
    expect(holdOddsWord(null)).toBe("not computed yet");
  });
});

describe("MARKET v2 data layer", () => {
  const ms = {
    backdrop: { L0: { id: "L0", word: "yields falling", us10y: 4.9 }, L1: { id: "L1", word: "high", value: 81 }, L2: { id: "L2", word: "foreign funds buying" }, L3: { id: "L3", word: "recovering" }, L4: { id: "L4", word: "Financial Services leading", value: 43 }, L5: { id: "L5", word: null, not_covered: "per company" } },
    groups: { "20d": { top: { value: [{ name: "Autos", share_up_pct: 83.3, members: 12 }, { name: "Tiny", share_up_pct: 100, members: 3 }] }, bottom: { value: [{ name: "(unmapped)", share_up_pct: 21, members: 19 }, { name: "Oil", share_up_pct: 28.6, members: 7 }] } }, "5d": { top: { value: [{ name: "Autos", share_up_pct: 100, members: 12 }] } } },
    calendar: { fo_expiry_week: { value: false }, next_expiry: { value: "2026-11-23" }, days_to_next_expiry: { value: 17 }, results_season: { value: true }, results_filings_21d: { value: 1485 } },
  };
  it("backdrop: seven cells L0-L6, tone from the payload word, L1 carries its band, missing layers say not built", () => {
    const c = backdropCells(ms);
    expect(c.map((x) => x.id)).toEqual(["L0", "L1", "L2", "L3", "L4", "L5", "L6"]);
    expect(c[0]!.tone).toBe("tail");
    expect(c[1]!.tone).toBe("head");
    expect(c[1]!.band).toBe(81);
    expect(c[5]!.word).toBeNull();
    expect(c[6]!.tone).toBe("none");
    expect(c[6]!.hover).toMatch(/not built/);
    expect(layerTone("L2", { word: "foreign funds selling" })).toBe("head");
  });
  it("river joins the mood by session and counts risers-won sessions", () => {
    const days = riverDays({ d: ["a", "b", "c"], adv: [10, 5, 7], dec: [2, 9, 7], a50: [40, 41, 42] }, { b: { mood: "bumpy" }, c: { router: "EXPANDING" } }, 2);
    expect(days.map((x) => x.d)).toEqual(["b", "c"]);
    expect(days[1]!.mood).toBe("sunny");
    expect(risersWon(days)).toBe(0);
  });
  it("herd band position: thirds of the band are the payload's own tercile cuts", () => {
    expect(herdBandPos(25.49, [25.49, 32.9])).toBeCloseTo(33, 5);
    expect(herdBandPos(32.9, [25.49, 32.9])).toBeCloseTo(67, 5);
    expect(herdBandPos(25.8866, [25.49, 32.9])!).toBeGreaterThan(33);
    expect(herdBandPos(25.8866, [25.49, 32.9])!).toBeLessThan(67);
    expect(herdBandPos(null, [1, 2])).toBeNull();
    expect(herdBandPos(90, [25, 33])).toBe(100);
  });
  it("hold dots at 5/10/20 sessions", () => {
    expect(holdDots({ p_holds: { "5": 0.5, "10": 0.25, "20": 0 } }).map((d) => d.word)).toEqual(["about 1 in 2", "about 1 in 4", "never in history"]);
  });
  it("sectors ranked by the latest value; industries skip unmapped, flag n < 5, carry the 5-session share", () => {
    const r = sectorRows({ d: ["x", "y"], rows: [{ sector: "A", n: 10, v: [1, 20] }, { sector: "B", n: 10, v: [1, 60] }, { sector: "C", n: 3, v: [1, 99] }] });
    expect(r.map((x) => x.sector)).toEqual(["B", "A", "C"]);
    const b = industryBars(ms);
    expect(b.map((x) => x.name)).toEqual(["Autos", "Tiny", "Oil"]);
    expect(b[1]!.small).toBe(true);
    expect(b[0]!.d5).toBe(100);
  });
  it("money multiples and calendar line read their payload fields", () => {
    const flow = { positioning: { sparkline: [{ date: "d1", long_pct: 20, p10: 17 }, { date: "d2", long_pct: 24.6, p10: 17.1 }] }, cash: { daily_series: { fii: [{ date: "d1", net_cr: 10 }], dii: [{ date: "d1", net_cr: -5 }] } }, cap_spread: { tiers: [{ tier: "Large caps", return_pct: 12.6 }] }, blocks: { net_by_turnover_tier_cr: { lt10cr: 0, "10-50cr": 46.4, ge50cr: 76.9 } } };
    expect(betsSeries(flow).last).toBe(24.6);
    expect(betsSeries(flow).p10).toBe(17.1);
    expect(cashBars(flow)).toEqual([{ d: "d1", fii: 10, dii: -5 }]);
    expect(tierBars(flow)).toEqual([{ label: "Large", v: 12.6 }]);
    expect(blockBars(flow).map((x) => x.v)).toEqual([0, 46.4, 76.9]);
    expect(calendarLine(ms, { special_session: { date: "2026-11-08", kind: "MUHURAT" } })).toBe("Calendar: next monthly expiry 23/11 (in 17 days) · results season (1485 companies filed in 21 days) · Muhurat session 08/11: prices counted, volume not compared");
  });
});
