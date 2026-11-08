import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { OutcomeHorizonLadder, type HorizonValue } from "./OutcomeHorizonLadder";
import { adaptIpoLadder, type IpoLadderSource } from "./ipoLadderAdapter";

const horizons = Object.fromEntries(["D3", "D5", "D10", "D20", "D40"].map((day) => [day, {
  n: 1, median_return_pct: 1.2, win_pct: 100, median_mfe_pct: 2, mfe_n: 1,
  plus_2adr_before_low_close_pct: 0, target_n: 0, target_stopped_n: 0, target_unknown_adr_n: 0,
  target_unknown_base_low_n: 0, target_censored_n: 0, scale_break_excluded_n: 0,
  missing_bar_censored_n: 0, not_mature_n: 0,
}])) as Record<string, HorizonValue & { mfe_n: number; target_unknown_base_low_n: number; target_censored_n: number; missing_bar_censored_n: number }>;

const source: IpoLadderSource = {
  horizons: ["D3", "D5", "D10", "D20", "D40"],
  classes: [{ key: "J_CURVE", label: "J-curve" }],
  age_buckets: [{ key: "d15-29", start_inclusive: 15, end_exclusive: 30, basis: "zero-based NSE sessions since listing" }],
  router_states: ["EXPANDING", "CHOPPY", "UNKNOWN_HISTORY", "UNKNOWN_STATE"],
  signal_types: ["base_breakout", "initial_high_breakout"],
  fill_definition: "Following-session level touch fills at max(open, trigger), with positive volume and unlocked OHLC.",
  horizon_basis: "Fill session counts as day 1.", target_basis: "Entry plus two ADR.",
  market_index_context: "Market index not used in class calculation.", evidence_status: "UNPROVEN", order_cooldown_sessions: 0,
  reference_meta: { source_rows: 239, unique_symbols: 239, exact_identity_join_rows: 239, historical_point_in_time: false, cohort_note: "Retrospective current IPO tracker.", metadata_note: "Today's identity file is not point-in-time." },
  listing_coverage: { n_reference_rows: 239, statuses: { observed_listing_day: 144, missing_listing_day_bar: 91, missing_price_history: 4 }, identity_join_unmatched_n: 0 },
  limitations: ["Not a complete or point-in-time certified universe."],
  cells: [{
    class_code: "J_CURVE", age_bucket: "d15-29", router_state: "CHOPPY", signal_type: "base_breakout", n_candidates: 1,
    buy_stop: { n_candidates: 1, n_filled: 1, unfilled_n: 0, missing_fill_n: 0, execution_evidence_missing_n: 0, scale_break_excluded_n: 0, horizons },
  }],
};

describe("IPO ladder adapter", () => {
  it("maps class rows, listing age, signal type, buy stop, and IPO coverage without EP wording", () => {
    const html = renderToStaticMarkup(<OutcomeHorizonLadder ladder={adaptIpoLadder(source)} currentRouterState="CHOPPY" />);
    expect(html).toContain("Listing age");
    expect(html).toContain("15–29 sessions");
    expect(html).toContain("Listing age · since listing");
    expect(html).toContain("J-curve");
    expect(html).toContain("Signal type");
    expect(html).toContain("Base setup");
    expect(html).toContain("Initial-high setup");
    expect(html).toContain("Buy stop");
    expect(html).toContain("239 retrospective tracker identities");
    expect(html).toContain("144 with listing-day bars, 91 missing that bar, 4 without price history");
    expect(html).toContain("D40");
    expect(html).not.toContain("D60 drift");
    expect(html).not.toContain("EP event cohort");
    expect(html).not.toContain("dEP");
  });
});
