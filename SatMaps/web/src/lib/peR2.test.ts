/* PE_UI round 2 (brief CODEX_PE_UI_R2_2026-11-01): pure readers for items 1, 3, 4, 7, 8 and 9. Each has a missing-file fallback. */
import { describe, expect, it } from "vitest";
import {
  engSymbols, engPillText, panelFromHash, exitLegWords, exitPlanModel, marketHead, routerSentence, stateVector, teacherSetupWords, EXIT_VERSION_DEFAULT,
  phaseSequence, sectorsHolding,
} from "./polyEngine";
import { laneFace } from "./lists";
import { hashWithEng, engFromHash } from "./useEngineFilter";

const MS = {
  router: { state: { value: "CHOPPY", label: "CHOPPY: the index trend or the 21-session cycle does not support full exposure" }, trend_200sma: { value: false, label: "x" } },
  phase: { value: "FAILED_RALLY", label: "FAILED RALLY" },
  days_since_flush: { value: 4, label: "sessions since the last FLUSH day" },
  vix: { close: { value: 15.3, label: "VIX" }, pctile_1y: { value: 40, label: "pct" } },
  breadth: { pct_above_20d: { value: 25.1, label: "a" }, pct_above_50d: { value: 30, label: "b" }, pct_above_200d: { value: 50, label: "c" }, dispersion_sd_pct: { value: 1.2, label: "d" }, dispersion_pctile_1y: { value: 60, label: "e" }, breadth_thrust: { value: false, label: "t" }, washout: { value: true, label: "w" } },
  correlation: { mean_pairwise_20d: { value: 0.25, label: "c" } },
  fii_dii: { fii_net_cr: { value: -1200, label: "f" } },
  trend_tests: { hurst_H: { value: 0.52, label: "h" } },
};
const T = {
  setups: [{ setup_id: "MANAS_BOTTOM_REVERSAL", teacher: "MANAS", intended_states: ["CHOPPY"], intended_today: true, provisional: true }],
  stocks: {
    AAA: { fired: [{ setup_id: "MANAS_BOTTOM_REVERSAL" }] },
    BBB: { fired: [{ setup_id: "SAKATA_SHAKEOUT" }] },
    CCC: { fired: [{ setup_id: "MANAS_BOTTOM_REVERSAL" }, { setup_id: "SAKATA_SHAKEOUT" }] },
    DDD: { fired: [] },
  },
};
const VX = {
  poly_default: {
    label: "Default for new plans",
    close_rule: "R81",
    CHOPPY: { partial: "R1_OR_5PCT", frac: 1 / 3, be: "AFTER_PARTIAL", trail: "SELECT", trims: ["ADR_STRETCH"] },
    EXPANDING: { partial: null, frac: 1 / 3, be: 2.5, trail: "SELECT", trims: [] },
  },
  legacy_be1r: {
    label: "Legacy",
    close_rule: "ONE",
    CHOPPY: { partial: "R1_OR_SUPPLY", frac: 1 / 3, be: "AFTER_PARTIAL", trail: "EMA10", trims: ["ADR_STRETCH"] },
    EXPANDING: { partial: "R2", frac: 1 / 3, be: null, trail: "EMA21", trims: [] },
  },
};

describe("item 1: one regime story from market_state (router + phase)", () => {
  it("the headline is router, plain phase, and days after the flush", () => {
    expect(marketHead(MS)).toBe("CHOPPY · failed rally · day 4 after flush");
  });
  it("the router sentence is the router's own label, with a full stop", () => {
    expect(routerSentence(MS)).toBe("CHOPPY: the index trend or the 21-session cycle does not support full exposure.");
  });
  it("the old 'Recovering' word is not produced by the headline", () => {
    expect(marketHead(MS)).not.toMatch(/Recover|Rebound/);
  });
  it("missing market_state.json gives null, so callers fall back and never invent a state", () => {
    expect(marketHead(null)).toBeNull();
    expect(routerSentence(undefined)).toBeNull();
  });
});

describe("item 3: every state-strip box carries a bar on its own scale", () => {
  const cells = stateVector(MS);
  it("there is one bar per reading (11 readings)", () => {
    expect(cells).toHaveLength(11);
    expect(cells.every((c) => c.pct === null || (c.pct >= 0 && c.pct <= 100))).toBe(true);
  });
  it("router and phase and thrust and FII and Hurst all have a value on a fixed scale", () => {
    const by = Object.fromEntries(cells.map((c) => [c.k, c]));
    expect(by.router!.pct).toBe(0);
    expect(by.phase!.pct).toBe(40);
    expect(by.thrust!.pct).toBe(0);
    expect(by.fii!.pct).toBe(25);
    expect(by.fii!.mark).toBe(50);
    expect(by.hurst!.pct).toBeCloseTo(52, 5);
    expect(by.hurst!.mark).toBe(50);
  });
  it("an unread reading has no bar value (empty track), not a made-up one", () => {
    expect(stateVector({}).every((c) => c.pct === null)).toBe(true);
    expect(stateVector(null)).toEqual([]);
    const partial = Object.fromEntries(stateVector({ router: { state: { value: "EXPANDING" } } }).map((c) => [c.k, c]));
    expect(partial.router!.pct).toBe(100);
    expect(partial.hurst!.pct).toBeNull();
  });
});

describe("item 4: ?eng= filter members and pill", () => {
  it("members are the symbols that fired that setup", () => {
    expect([...engSymbols(T, "MANAS_BOTTOM_REVERSAL")!].sort()).toEqual(["AAA", "CCC"]);
    expect([...engSymbols(T, "SAKATA_SHAKEOUT")!].sort()).toEqual(["BBB", "CCC"]);
  });
  it("no filter, or no teachers.json, means no filter (null), never an empty list", () => {
    expect(engSymbols(T, null)).toBeNull();
    expect(engSymbols(null, "MANAS_BOTTOM_REVERSAL")).toBeNull();
  });
  it("a setup nobody fired is an empty set, which hides every row", () => {
    expect(engSymbols(T, "UMANG_NOBODY")!.size).toBe(0);
  });
  it("the pill names the setup in plain words with the count", () => {
    expect(engPillText(T, "MANAS_BOTTOM_REVERSAL")).toBe("Bottom reversal (2 stocks)");
    expect(engPillText(T, "SAKATA_SHAKEOUT")).toBe("Shakeout (2 stocks)");
    expect(engPillText(null, "MANAS_BOTTOM_REVERSAL")).toContain("teachers.json not built yet");
    expect(engPillText(T, null)).toBeNull();
  });
  it("the hash keeps the route and other parameters and round-trips eng", () => {
    const h = hashWithEng("#radar?panel=x", "MANAS_BOTTOM_REVERSAL");
    expect(engFromHash(h)).toBe("MANAS_BOTTOM_REVERSAL");
    expect(hashWithEng(h, null)).toBe("#radar?panel=x");
  });
  it("teacherSetupWords reads the id without the teacher token", () => {
    expect(teacherSetupWords("MANAS_BOTTOM_REVERSAL")).toBe("Bottom reversal");
  });
});

describe("item 6: the state line targets the state panel", () => {
  it("the panel parameter is read from the hash", () => {
    expect(panelFromHash("#market?panel=state")).toBe("state");
    expect(panelFromHash("#market")).toBeNull();
    expect(panelFromHash("#market?other=1")).toBeNull();
  });
});

describe("item 7: TEACHER lanes are labelled experimental", () => {
  it("a teacher lane reads EXPERIMENTAL · attention only", () => {
    expect(laneFace("TEACHER:MANAS_BOTTOM_REVERSAL")).toBe("Teacher setup · EXPERIMENTAL · attention only");
  });
  it("other lanes keep their own label", () => {
    expect(laneFace("PRESENCE")).not.toContain("EXPERIMENTAL");
  });
});

describe("item 8: today's exit branch in plain words, other branch and legacy in the hover", () => {
  it("the leg wording states the partial, the stop and the trail", () => {
    expect(exitLegWords(VX.poly_default.CHOPPY, "R81")).toBe("sell 1/3 at +1R or +5%, whichever first · stop to entry after the partial · trail the average this stock has held most · extension trims · exit on a second close below the prior low");
    expect(exitLegWords(VX.poly_default.EXPANDING, "R81")).toContain("original stop until +2.5R");
    expect(exitLegWords(undefined, "R81")).toBe("not in exit_versions.json");
  });
  it("today's branch is the line; the other branch and legacy are in the hover", () => {
    const m = exitPlanModel({ ...VX }, "CHOPPY")!;
    expect(m.version).toBe(EXIT_VERSION_DEFAULT);
    expect(m.line.startsWith("Exit (CHOPPY): sell 1/3 at +1R or +5%")).toBe(true);
    expect(m.line).not.toContain("original stop until");
    expect(m.hover).toContain("Other branch (EXPANDING): ");
    expect(m.hover).toContain("original stop until +2.5R");
    expect(m.hover).toContain("Legacy rule for CHOPPY (legacy_be1r): sell 1/3 at +1R or first supply");
  });
  it("an EXPANDING position reads the EXPANDING leg", () => {
    const m = exitPlanModel(VX, "EXPANDING")!;
    expect(m.line.startsWith("Exit (EXPANDING): ")).toBe(true);
    expect(m.line).toContain("original stop until +2.5R");
  });
  it("without a router state both branches are in the hover and the line says so", () => {
    const m = exitPlanModel(VX, null)!;
    expect(m.line).toContain("router state not read");
    expect(m.hover).toContain("CHOPPY:");
    expect(m.hover).toContain("EXPANDING:");
  });
  it("a missing version or file is null, so the UI shows a calm line", () => {
    expect(exitPlanModel(null, "CHOPPY")).toBeNull();
    expect(exitPlanModel(VX, "CHOPPY", "no_such_version")).toBeNull();
  });
});

describe("item 9: holdings exit line reads the same branch as the position", () => {
  it("the holdings exit line for a CHOPPY position is the CHOPPY leg", () => {
    expect(exitPlanModel(VX, "CHOPPY")!.line).toBe(`Exit (CHOPPY): ${exitLegWords(VX.poly_default.CHOPPY, "R81")}`);
  });
});

describe("round 3, item 1: the weather phase sequence is market_state's own vocabulary", () => {
  it("the sequence is FLUSH, BOUNCE, FAILED RALLY, ROTATION, TREND with today's phase marked", () => {
    const s = phaseSequence(MS)!;
    expect(s.items.map((x) => x.key)).toEqual(["FLUSH", "BOUNCE", "FAILED_RALLY", "ROTATION", "TREND"]);
    expect(s.items.map((x) => x.word)).toEqual(["washout", "bounce", "failed rally", "rotation", "trend"]);
    expect(s.items.filter((x) => x.today).map((x) => x.key)).toEqual(["FAILED_RALLY"]);
  });
  it("no market_state.json means no sequence (the old control stays as the fallback)", () => {
    expect(phaseSequence(null)).toBeNull();
  });
});

describe("round 3, item 5: sectors that hold a fired stock of the hovered setup", () => {
  const rows = [{ s: "AAA", ind: "Chemicals" }, { s: "BBB", ind: "Banks" }, { s: "CCC", ind: "Banks" }, { s: "DDD", ind: null }];
  it("returns the industries of the members only", () => {
    expect([...sectorsHolding(rows, ["AAA", "CCC"])].sort()).toEqual(["Banks", "Chemicals"]);
  });
  it("no members, no rows, or a member with no industry gives an empty set", () => {
    expect(sectorsHolding(rows, []).size).toBe(0);
    expect(sectorsHolding(null, ["AAA"]).size).toBe(0);
    expect(sectorsHolding(rows, ["DDD"]).size).toBe(0);
  });
});
