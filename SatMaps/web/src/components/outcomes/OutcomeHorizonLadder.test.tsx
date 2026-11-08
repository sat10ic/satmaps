import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { OutcomeHorizonLadder, type HorizonValue, type OutcomeLadderData, type OutcomeLadderCell } from "./OutcomeHorizonLadder";

const horizons = Object.fromEntries(["D1", "D3", "D5", "D10", "D20", "D60"].map((h, i) => [h, {
  n: i === 5 ? 0 : 4, median_return_pct: i === 5 ? null : i + 0.5, win_pct: 50, median_mfe_pct: 2,
  plus_2adr_before_low_close_pct: 25, target_n: 4, target_stopped_n: 1, target_unknown_adr_n: 0,
  scale_break_excluded_n: 0, not_mature_n: 0,
}]));
const cell = (router_state: string, row: string, executionMissing = 0): OutcomeLadderCell => ({
  cohort: "EP", router_state, row, shape: "gap", n_candidates: router_state === "CHOPPY" ? 4 : 20,
  fills: {
    day2_open: { n_filled: 4, unfilled_n: 0, missing_fill_n: 0, execution_evidence_missing_n: executionMissing, horizons },
    day2_high_touch: { n_filled: 4, unfilled_n: 0, missing_fill_n: 0, execution_evidence_missing_n: executionMissing, trigger_basis: "day-1-high touch; tick increment unavailable", horizons },
  },
});
const ladder: OutcomeLadderData = {
  horizons: ["D1", "D3", "D5", "D10", "D20", "D60"], drift_horizon: "D60", cohorts: { EP: "EP-shaped event", dEP: "Delayed event" },
  rows: ["<6%", "6-8%", "8-12%", "12-20%", "20%+"], row_label: "Gap bucket", shapes: ["gap", "no_gap", "unknown_shape"],
  router_states: ["EXPANDING", "CHOPPY", "UNKNOWN_HISTORY", "UNKNOWN_STATE"],
  fill_definitions: { day2_open: "next open", day2_high_touch: "touch; no tick increment" }, fill_labels: { day2_open: "Next open", day2_high_touch: "High touch" },
  evidence_status: "UNPROVEN", use_note: "Descriptive study only.", caveat: "No holdout claim.",
  cells: [cell("CHOPPY", "<6%"), cell("UNKNOWN_HISTORY", "<6%")],
};

describe("OutcomeHorizonLadder", () => {
  it("keeps unknown router history separate and prints per-horizon n, including empty D60", () => {
    const html = renderToStaticMarkup(<OutcomeHorizonLadder ladder={ladder} currentRouterState="CHOPPY" />);
    expect(html).toContain("What happens after this setup?");
    expect(html).toContain("NOT YET PROVEN");
    expect(html).toContain("UNKNOWN_HISTORY");
    expect(html).toContain("4 router-known / 20 history-unknown observations; unknowns stay separate.");
    expect(html).toContain("n=4");
    expect(html).toContain("D60 drift");
    expect(html).toContain("—");
    expect(html).toContain("n=0");
    expect(html).toContain("ohl-point is-small");
    expect(html).toContain("No setup or entry recommendation.");
    expect(html).toContain("<table class=\"ohl-table\"");
    expect(html).toContain("Shared scale:");
  });

  it("supports a different horizon and row dimension without changing chart code", () => {
    const ipo: OutcomeLadderData = { ...ladder, horizons: ["D3", "D5", "D10", "D20", "D40"], drift_horizon: undefined, rows: ["New listing"], row_label: "Cohort row", cells: [] };
    const html = renderToStaticMarkup(<OutcomeHorizonLadder ladder={ipo} currentRouterState="EXPANDING" />);
    expect(html).toContain("Cohort row");
    expect(html).toContain("D40");
    expect(html).not.toContain("D60 drift");
  });

  it("replaces a zero-only plot with a reason and a deliberate unknown-history action", () => {
    const immature = Object.fromEntries(ladder.horizons.map((h) => [h, {
      n: 0, median_return_pct: null, win_pct: null, median_mfe_pct: null, plus_2adr_before_low_close_pct: null,
      target_n: 0, target_stopped_n: 0, target_unknown_adr_n: 0, scale_break_excluded_n: 0, not_mature_n: 4,
    }])) as Record<string, HorizonValue>;
    const empty: OutcomeLadderData = {
      ...ladder,
      cells: [{ ...cell("CHOPPY", "<6%"), fills: { day2_open: { n_filled: 4, unfilled_n: 0, missing_fill_n: 0, horizons: immature }, day2_high_touch: { n_filled: 4, unfilled_n: 0, missing_fill_n: 0, horizons: immature } } }],
    };
    const html = renderToStaticMarkup(<OutcomeHorizonLadder ladder={empty} currentRouterState="CHOPPY" />);
    expect(html).toContain("none has a mature horizon observation yet");
    expect(html).toContain("The empty chart does not mean a zero return.");
    expect(html).toContain("View unknown-history outcomes separately");
    expect(html).not.toContain("<svg");
    expect(html).toContain("n=0");
  });

  it("keeps missing execution-bar evidence visible when outcomes are plotted", () => {
    const html = renderToStaticMarkup(<OutcomeHorizonLadder ladder={{ ...ladder, cells: [cell("CHOPPY", "<6%", 3)] }} currentRouterState="CHOPPY" />);
    expect(html).toContain("3 selected lack execution-bar evidence.");
  });
});
