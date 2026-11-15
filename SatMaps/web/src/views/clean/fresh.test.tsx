/* Tolerance of the fresh cards and the date chips (audit 16 Nov 2026, attr-satmaps-cloud-fresh-on-screens-audit-20261116-096).
   The node test environment runs no effects, so each card is rendered with its file state injected: React's useState returns the
   injected value wherever the initial state is undefined (the "loading" slot of useFile / useDataDates). Each card must render
   (never throw) on: loading (undefined), missing (null), an empty object, and older or partial shapes that pass the file checks. */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import type { ReactElement } from "react";

let injected: unknown = undefined;
vi.mock("react", async (orig) => {
  const R = await orig<typeof import("react")>();
  const useState = ((init?: unknown) => { const v = typeof init === "function" ? (init as () => unknown)() : init; return [v === undefined ? injected : v, () => {}]; }) as unknown as typeof R.useState;
  return { ...R, default: { ...R, useState }, useState };
});

const F = await import("./FreshCards");
const D = await import("./dates");

const render = (el: ReactElement, state: unknown) => { injected = state; return renderToStaticMarkup(el); };
const CARDS: [string, () => ReactElement][] = [
  ["market", () => <F.FreshMarketCard />], ["axes", () => <F.MarketAxesCard />], ["movers", () => <F.FreshMoversCard />],
  ["groups", () => <F.FreshGroupsCard el="PC-FRESH" />], ["buyers", () => <F.FreshBuyersCard el="CC-FRESH" />], ["listings", () => <F.FreshListingsCard />],
  ["panel", () => <F.AxesPanel sym="ABC" />], ["chips", () => <F.AxisChips sym="ABC" />], ["runline", () => <F.RunLine />], ["backdrop", () => <F.AxisBackdrop sym="ABC" />],
  ["lead-market", () => <F.FreshLead kind="market" el="X" />], ["lead-today", () => <F.FreshLead kind="today" el="X" />], ["lead-groups", () => <F.FreshLead kind="groups" el="X" />],
  ["lead-buyers", () => <F.FreshLead kind="buyers" el="X" />], ["lead-listings", () => <F.FreshLead kind="listings" el="X" />],
];
/* shapes that pass each file's check but lack most fields (an older or half-written build) */
const PARTIAL: unknown[] = [
  { today: {} }, { today: { state: "choppy", turnover_buckets: { large: {} } }, history: { date: "x", breadth_50d_pct: [null, 50] } },
  { market: {} }, { market: { current_run: { state: "choppy" }, run_lengths: { choppy: { lengths: [1, null, 3] } }, next_session: { rising: {} }, stop_trust: {} }, rows: { ABC: {} } },
  { rows: { ABC: { sizing: { profiles: { P: [1, 2, 3, "risk"] } }, backdrop: { group: { rank: 1, of: 1 } }, rs_velocity: { word: "rising" }, stop_trust: { word: "coin-flip" } } } },
  { lists: {}, stocks: {} }, { lists: { gainers_normal_days: { names: ["A", "B"] }, explosive: { names: ["A"] } }, stocks: { A: { normal_days: 1 } }, counts: {} },
  { levels: {} }, { levels: { sector: { rows: [{ name: "X" }, { name: "Y", rank: 1 }] } } },
  { rows: [] }, { rows: [{}, { sym: "A", signs: "not-an-array" }] }, { rows: [{ sym: "A", listing_flags: null }, { sym: "B", listing_flags: ["x"], sessions_since: 2 }] },
];

describe("fresh cards tolerate missing and older-shaped payloads", () => {
  beforeEach(() => { injected = undefined; });
  for (const [name, mk] of CARDS) {
    it(`${name}: loading, missing, empty and every partial shape render without throwing`, () => {
      expect(() => render(mk(), undefined)).not.toThrow();
      expect(() => render(mk(), null)).not.toThrow();
      expect(() => render(mk(), {})).not.toThrow();
      for (const s of PARTIAL) expect(() => render(mk(), s), JSON.stringify(s)).not.toThrow();
    });
  }
  it("a missing file says 'Not built yet' with the file name, not a blank card", () => {
    expect(render(<F.FreshMarketCard />, null)).toContain("Not built yet (cloud_market.json)");
    expect(render(<F.FreshListingsCard />, null)).toContain("Not built yet (cloud_listings.json)");
    expect(render(<F.AxesPanel sym="ABC" />, null)).toContain("Not built yet (stock_axes.json)");
  });
  it("the workbench says 'no plan tonight' instead of empty prices when the stock has no plan", () => {
    const h = render(<F.AxesPanel sym="ABC" />, { rows: { ABC: {} } });
    expect(h).toContain("no plan tonight"); expect(h).not.toContain("₹–");
  });
});

describe("pure helpers on empty and partial input", () => {
  it("axisChips: nothing for no row, no stop chip without a hit rate, at most six chips", () => {
    expect(F.axisChips(undefined)).toEqual([]);
    expect(F.axisChips({})).toEqual([]);
    expect(F.axisChips({ stop_trust: { word: "about usual" } }).some((c) => c.axis === "stop")).toBe(false);
    const full = F.axisChips({ rs_velocity: { word: "rising" }, base: { label: "UP_BASE" }, garch: { status: "ok", word: "normal" }, stop_trust: { word: "coin-flip", hit_within_3_pct: 50.4 }, dvwap120: { close_vs_pct: -2 }, backdrop: { layers: { L4: "X leading" } } });
    expect(full.length).toBe(6);
    expect(full.find((c) => c.axis === "stop")!.text).toBe("tight stop a coin-flip: 50 of 100 hit within 3 sessions");
    for (const c of full) expect(`${c.text} ${c.title}`).not.toMatch(/\bedge\b|\bproven\b|\bworks\b/i);
  });
  it("runSentence: null without a state or median", () => {
    expect(F.runSentence(undefined)).toBeNull();
    expect(F.runSentence({ current_run: { state: "choppy" } })).toBeNull();
    expect(F.runSentence({ current_run: { state: "choppy", median_past_run: 4, sessions: 5 } })).toBe("Choppy spells usually last about 4 sessions; this one is at 5.");
  });
  it("faceNot keeps the sentence and drops only a trailing file name", () => {
    expect(F.faceNot(undefined)).toBe("");
    expect(F.faceNot("Not a record. Not presence.json.")).toBe("Not a record.");
  });
  it("dShort: ISO day to '13 Nov', anything else 'no date'", () => {
    expect(D.dShort("2026-11-13")).toBe("13 Nov"); expect(D.dShort("2026-11-08T10:00")).toBe("8 Nov");
    expect(D.dShort(null)).toBe("no date"); expect(D.dShort(undefined)).toBe("no date"); expect(D.dShort("13/11/2026")).toBe("no date");
  });
  it("mastPill: empty data_dates gives 'no date', never throws", () => {
    expect(D.mastPill({}).text).toBe("prices no date · nightly no date");
    expect(D.mastPill({ prices: "2026-11-13", nightly: "2026-11-08", filings: { deals: "2026-11-08", insider: null } }).title).toContain("filings: deals 8 Nov");
  });
  it("CARD_SRC: every card names at least one payload", () => {
    for (const [el, src] of Object.entries(D.CARD_SRC)) expect(src.length, el).toBeGreaterThan(0);
  });
});

describe("date chip and section header on missing and partial data_dates", () => {
  it("DataDate: loading shows an ellipsis, missing says 'no date', a card without a map entry renders nothing", () => {
    expect(render(<D.DataDate src={["x.json"]} />, undefined)).toContain("…");
    expect(render(<D.DataDate src={["x.json"]} />, null)).toContain("no date");
    expect(render(<D.DataDate src={undefined} />, null)).toBe("");
    expect(render(<D.DataDate src={[]} />, null)).toBe("");
  });
  it("DataDate: amber 'older than prices' only when the card's file is older than prices", () => {
    const dd = { prices: "2026-11-13", files: { "a.json": "2026-11-08", "b.json": "2026-11-13" } };
    const old = render(<D.DataDate src={["a.json"]} />, dd), cur = render(<D.DataDate src={["b.json"]} />, dd), none = render(<D.DataDate src={["c.json"]} />, dd);
    expect(old).toContain("older than prices"); expect(old).toContain('data-older="1"');
    expect(cur).not.toContain("older than prices"); expect(cur).toContain("13 Nov");
    expect(none).toContain("no date"); expect(none).toContain('data-older="0"');
    expect(() => render(<D.DataDate src={["a.json", "stock_axes.json"]} />, { prices: "2026-11-13" })).not.toThrow();
  });
  it("SecHead: renders on missing data_dates and names 8 Nov for 'today' when nightly is 8 Nov", () => {
    expect(() => render(<D.SecHead kind="nightly" />, null)).not.toThrow();
    expect(render(<D.SecHead kind="nightly" />, { prices: "2026-11-13", nightly: "2026-11-08" })).toContain("On these cards ‘today’ means 8 Nov");
    expect(render(<D.SecHead kind="fresh" />, {})).toContain("no date");
  });
});
