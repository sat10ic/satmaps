/* PE_UI round 2 components (brief items 1, 3, 4, 8, 9). Static render; a missing file renders the calm line. */
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ExitPlanLineView, EngineFilterPill } from "./PeLinks";
import { PeStateStripView, PeStateTableView } from "./PeEngine";
import { TonightView } from "@/views/tonight/TonightView";
import { noPositions, tonightData } from "@/test/fixtures";

const MS = {
  router: { state: { value: "CHOPPY", label: "x" } }, phase: { value: "FAILED_RALLY", label: "x" }, days_since_flush: { value: 4, label: "x" },
  breadth: { pct_above_20d: { value: 25.1, label: "above 20d" } }, trend_tests: { hurst_H: { value: 0.52, label: "h" } },
};
const VX = {
  poly_default: {
    label: "Default for new plans", close_rule: "R81",
    CHOPPY: { partial: "R1_OR_5PCT", frac: 1 / 3, be: "AFTER_PARTIAL", trail: "SELECT", trims: [] },
    EXPANDING: { partial: null, frac: 1 / 3, be: 2.5, trail: "SELECT", trims: [] },
  },
  legacy_be1r: {
    label: "Legacy", close_rule: "ONE",
    CHOPPY: { partial: "R1_OR_SUPPLY", frac: 1 / 3, be: "AFTER_PARTIAL", trail: "EMA10", trims: [] },
    EXPANDING: { partial: "R2", frac: 1 / 3, be: null, trail: "EMA21", trims: [] },
  },
};

describe("item 8: ExitPlanLine", () => {
  it("is a calm line when exit_versions.json is missing", () => {
    const html = renderToStaticMarkup(<ExitPlanLineView vx={null} state="CHOPPY" />);
    expect(html).toContain("Exit wording not built yet");
    expect(html).toContain("exit_versions.json");
  });
  it("shows today's branch and puts the other branch and legacy in the hover", () => {
    const html = renderToStaticMarkup(<ExitPlanLineView vx={VX} state="CHOPPY" />);
    expect(html).toContain('data-exit-state="CHOPPY"');
    expect(html).toContain("Exit (CHOPPY): sell 1/3 at +1R or +5%");
    expect(html).toContain("Other branch (EXPANDING)");
    expect(html).toContain("Legacy rule for CHOPPY (legacy_be1r)");
  });
  it("an unknown version is said, not guessed", () => {
    expect(renderToStaticMarkup(<ExitPlanLineView vx={VX} state="CHOPPY" version="nope" />)).toContain("Exit version nope is not in exit_versions.json");
  });
});

describe("item 3: state strip draws one bar per reading", () => {
  it("omits duplicate router/phase tiles while preserving them in the full LAB vector", () => {
    const html = renderToStaticMarkup(<PeStateStripView ms={MS} />);
    expect((html.match(/class="pe-bar/g) ?? []).length).toBe(9);
    expect(html).not.toContain('data-pe-cell="router"');
    expect(html).not.toContain('data-pe-cell="phase"');
    expect(html).not.toContain("State and phase are above");
    expect(html).toContain("has-mark");
    expect(html).toContain('data-pe-cell="hurst"');
    expect(html).toContain("--pe-mark:50%");
    expect(html).toContain("is-unread");
    const lab = renderToStaticMarkup(<PeStateTableView ms={MS} />);
    expect(lab).toContain("CHOPPY");
    expect(lab).toContain("FAILED_RALLY");
  });
});

describe("item 4: filter pill", () => {
  it("renders nothing without a filter", () => {
    expect(renderToStaticMarkup(<EngineFilterPill eng={null} onClear={() => undefined} />)).toBe("");
  });
  it("names the setup and offers a clear control", () => {
    const html = renderToStaticMarkup(<EngineFilterPill eng="MANAS_BOTTOM_REVERSAL" label="Bottom reversal (2 stocks)" onClear={() => undefined} />);
    expect(html).toContain("Showing: Bottom reversal (2 stocks)");
    expect(html).toContain('aria-label="Clear the setup filter"');
  });
});

describe("item 9: holdings rows show the exit branch and the sizing cell, calm when absent", () => {
  const pos = {
    ...noPositions,
    positions: [
      { symbol: "ABC", decision: { state: "HOLD", headline: "h" }, exit_policy: { primary: "Hold the stop. At +1R sell one third.", hover: "legacy rule would say: x", router_state: "CHOPPY", version: "poly_default" }, size: { shares: 36, loss: 372, binding: "risk", bindingRules: ["profile risk"] }, levels: { trading_stop: 97 }, trade: { close: 100 } },
      { symbol: "XYZ", decision: { state: "HOLD", headline: "h" }, exit_policy: { primary: "Keep the original stop.", hover: "y", router_state: "EXPANDING" } },
    ],
  };
  const html = renderToStaticMarkup(<TonightView data={tonightData({ pos: pos as never })} st={{ current: "holdings", visited: [] }} onGo={() => undefined} onNext={() => undefined} onUnpin={() => undefined} onOpen={() => undefined} />);
  it("the position's exit text is shown with its legacy hover", () => {
    expect(html).toContain("Hold the stop. At +1R sell one third.");
    expect(html).toContain("legacy rule would say: x");
  });
  it("a position with a size object shows the sizing cell", () => {
    expect(html).toContain("36 shares (limited by risk budget)"); expect(html).toContain("₹372 risk · bound by: risk budget");
  });
  it("a position without a size field says sizing is not built yet, and does not invent a number", () => {
    expect(html).toContain("Sizing not built yet."); expect(html).toContain("This position has no size field in positions_copilot.json");
  });
  it("the entry-state banner is absent when entry_state is not in the file", () => {
    expect(html).not.toContain("tighter exit applies");
    expect(html).not.toContain("Entered in");
  });
});
