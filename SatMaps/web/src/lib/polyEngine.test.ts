// PE_UI selectors: pure functions over the producers' JSON. Inline fixtures pin the field names; the smoke block reads the real
// public/data files when they exist and asserts only shape (no invented values).
import { describe, expect, it } from "vitest";
import {
  at, marketLine, stateVector, stateTable, teacherChipsFor, teacherSetupWords, teacherSetupRows, stageFor, ipoClassFor,
  sizeNoteFor, kalmanFor, teacherLaneRows, switchboardModel, engineStateModel, exitPlanFor,
} from "./polyEngine";

const MS = {
  router: { state: { value: "CHOPPY", label: "CHOPPY: the index trend does not support full exposure" } },
  phase: { value: "FAILED_RALLY", label: "FAILED RALLY" },
  days_since_flush: { value: 4, label: "sessions since the last FLUSH day" },
  vix: { close: { value: 15.3, label: "India VIX close" }, pctile_1y: { value: 71.4, label: "VIX vs last year" }, gate_label: { value: "calm: below 18", label: "x" } },
  breadth: {
    pct_above_20d: { value: 25.1, label: "above 20d" }, pct_above_50d: { value: 22.8, label: "above 50d" }, pct_above_200d: { value: 44.2, label: "above 200d" },
    dispersion_sd_pct: { value: 2.99, label: "spread" }, dispersion_pctile_1y: { value: 97.6, label: "spread vs year" },
    breadth_thrust: { value: false, label: "no thrust" }, washout: { value: false, label: "no washout" },
  },
  correlation: { mean_pairwise_20d: { value: 0.251, label: "avg corr" } },
  fii_dii: { fii_net_cr: { value: 3598.54, label: "FII net" } },
  trend_tests: { hurst_H: { value: 0.522, label: "Hurst" }, adf_stationary_around_trend: { value: false, label: "ADF" } },
  sources: { bhav: { value: "2026-10-30", label: "src" } },
};

const T = {
  setups: [
    { setup_id: "MANAS_BOTTOM_REVERSAL", teacher: "MANAS", intended_states: ["CHOPPY"], intended_today: true, provisional: true, mechanism: "sellers exhausted" },
    { setup_id: "MANAS_TREND_CONTINUATION", teacher: "MANAS", intended_states: ["EXPANDING"], intended_today: false, provisional: true, mechanism: "chase" },
    { setup_id: "SAKATA_UR_ARCH", teacher: "SAKATA_DALTON", intended_states: ["CHOPPY"], intended_today: true, provisional: false, mechanism: "undercut" },
  ],
  stocks: {
    GREAVESCOT: { fired: [{ setup_id: "MANAS_BOTTOM_REVERSAL", teacher: "MANAS", mechanism: "down days falling", provisional: true }, { setup_id: "SAKATA_UR_ARCH", teacher: "SAKATA_DALTON", mechanism: "arch", provisional: false }, { setup_id: "X_Y", teacher: "CHHIRAG", mechanism: "third" }] },
  },
};

describe("market line (TONIGHT band)", () => {
  it("names the state, phase and setup on/off counts", () => {
    const l = marketLine(MS, T)!;
    expect(l.state).toBe("CHOPPY");
    expect(l.text).toContain("Market: CHOPPY · failed rally.");
    expect(l.on).toBe(2);
    expect(l.off).toBe(1);
    expect(l.text).toContain("1 setups off (they need EXPANDING)");
    expect(l.text).toContain("attention only");
  });
  it("is null when market_state.json is missing", () => {
    expect(marketLine(null, T)).toBeNull();
    expect(marketLine(undefined, null)).toBeNull();
  });
  it("says setup switches are not built when only teachers.json is missing", () => {
    expect(marketLine(MS, null)!.text).toContain("setup switches not built yet");
  });
});

describe("state vector", () => {
  it("returns gauges for breadth and VIX percentile and nothing when missing", () => {
    const cells = stateVector(MS);
    expect(cells.find((c) => c.k === "pct_above_20d" || c.k === "breadth.pct_above_20d")?.pct).toBe(25.1);
    expect(cells.find((c) => c.k === "vix")?.value).toContain("15.3");
    expect(cells.find((c) => c.k === "fii")?.value).toBe("₹3,599 cr");
    expect(stateVector(null)).toEqual([]);
  });
  it("flattens every reading for the LAB table and drops sources", () => {
    const rows = stateTable(MS);
    expect(rows.find((r) => r.k === "router.state")?.value).toBe("CHOPPY");
    expect(rows.find((r) => r.k === "breadth.washout")?.value).toBe("no");
    expect(rows.some((r) => r.k.startsWith("sources"))).toBe(false);
    expect(stateTable(undefined)).toEqual([]);
  });
});

describe("teacher chips", () => {
  it("returns at most two chips, labelled and carrying the mechanism", () => {
    const chips = teacherChipsFor(T, "GREAVESCOT");
    expect(chips).toHaveLength(2);
    expect(chips[0]!.label).toBe("MANAS · Bottom reversal");
    expect(chips[0]!.provisional).toBe(true);
    expect(chips[0]!.mechanism).toBe("down days falling");
    expect(chips[1]!.label).toBe("SAKATA · Undercut and reclaim");
  });
  it("returns nothing for an unknown stock or a missing file", () => {
    expect(teacherChipsFor(T, "NOPE")).toEqual([]);
    expect(teacherChipsFor(null, "GREAVESCOT")).toEqual([]);
  });
  it("turns setup ids into plain words", () => {
    expect(teacherSetupWords("CHHIRAG_IPO_ARCH")).toBe("IPO base entry");
    expect(teacherSetupWords("CHHIRAG_WIB_MOTHER_CHILD")).toBe("Tight pause inside a base");
    expect(teacherSetupRows(T)).toHaveLength(3);
    expect(teacherSetupRows(null)).toEqual([]);
  });
});

describe("stage chip", () => {
  const S = { stocks: { ABC: { fired: { stage_stage2: { aligned: true, ignitionDate: "2026-07-31", baseNo: 2, weight: 1.25 }, stage_base: { baseNo: 2, weight: 1.25, veto: false } } } }, defs: { stage_stage2: "weekly test" } };
  it("reads Stage 2 and base count with ignition in the hover", () => {
    const s = stageFor(S, "ABC")!;
    expect(s.headline).toBe("Stage 2 · base 2");
    expect(s.tip).toContain("ignited 2026-07-31");
    expect(s.veto).toBe(false);
  });
  it("preserves an explicit base veto", () => {
    const v = stageFor({ stocks: { Q: { fired: { stage_stage2: { aligned: true }, stage_base: { baseNo: 4, veto: true } } } } }, "Q")!;
    expect(v.headline).toContain("breakouts vetoed");
  });
  it("grades a late base without turning it into a hard veto", () => {
    const v = stageFor({ stocks: { Q: { fired: { stage_stage2: { aligned: true }, stage_base: { baseNo: 4, veto: false } } } } }, "Q")!;
    expect(v.headline).toContain("late base");
    expect(v.veto).toBe(false);
    expect(v.tip).toContain("lowers grade");
  });
  it("is null with no stage output or a missing file", () => {
    expect(stageFor(S, "NONE")).toBeNull();
    expect(stageFor(null, "ABC")).toBeNull();
  });
});

describe("IPO class", () => {
  const RULES = { shallowMaxDepth: 20, deepMaxDepth: 35, shallowNarrowMaxD: 15, deepNarrowMaxD: 25 };
  it("labels the class and takes its numbers from classRules", () => {
    expect(ipoClassFor("BOTTOM_CARVING", RULES)).toEqual({ label: "Long repair base", rule: "Long repair base: depth over 35%; a breakout needs a right-side pocket first" });
    expect(ipoClassFor("SHALLOW_NARROW", RULES)!.rule).toContain("up to 20%");
  });
  it("is null with no class and says so for unknown classes", () => {
    expect(ipoClassFor(null, RULES)).toBeNull();
    expect(ipoClassFor("NEW_ONE", RULES)!.label).toBe("new one");
  });
});

describe("survival sizing cell", () => {
  it("shows risk and the binding rule in plain words", () => {
    const n = sizeNoteFor({ shares: 36, loss: 3000, binding: "adtv", bindingRules: ["liquidity cap: 5% of 20-day volume"] })!;
    expect(n.text).toBe("₹3,000 risk · bound by: liquidity cap (ADV)");
    expect(n.hasRules).toBe(true);
  });
  it("says not sized when shares are 0", () => {
    expect(sizeNoteFor({ shares: 0, loss: 0, binding: "status" })!.text).toBe("not sized · bound by: status not READY");
  });
  it("reports a missing rule list instead of hiding it (older setups.json)", () => {
    const n = sizeNoteFor({ shares: 10, loss: 372, binding: "risk" })!;
    expect(n.hasRules).toBe(false);
    expect(sizeNoteFor(undefined)).toBeNull();
  });
});

describe("kalman hint", () => {
  it("reads velocity and residual for a listed symbol", () => {
    const k = { symbols: ["AAA", "BBB"], cols: { T: [0.01, -0.02], z: [0.3, -1.1], trail: [100, 50] } };
    const h = kalmanFor(k, "BBB")!;
    expect(h.trendPct).toBeCloseTo((Math.exp(-0.02) - 1) * 100);
    expect(h.text).toContain("residual z -1.10");
    expect(kalmanFor(k, "ZZZ")).toBeNull();
    expect(kalmanFor(null, "AAA")).toBeNull();
  });
});

describe("teacher lanes from decisions", () => {
  it("keeps only teacher-source rows, sorted by attention rank", () => {
    const rows = teacherLaneRows({
      rows: [
        { source: "archetypes", lane: "EARNINGS_REACTION", subject: "X", attention_rank: 1 },
        { source: "teachers", lane: "MANAS:MANAS_BOTTOM_REVERSAL", subject: "G", variant: "MANAS_BOTTOM_REVERSAL", maturity: "EXPERIMENTAL", lifecycle_state: "ARMED", attention_rank: 84 },
        { source: "teachers", lane: "SAKATA_DALTON:SAKATA_UR_ARCH", subject: "H", attention_rank: 3 },
      ],
    });
    expect(rows.map((r) => r.subject)).toEqual(["H", "G"]);
    expect(rows[1]!.maturity).toBe("EXPERIMENTAL");
    expect(teacherLaneRows(null)).toEqual([]);
  });
});

const nodeFs = "node:fs", nodeUrl = "node:url";
const { existsSync, readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { existsSync: (p: string) => boolean; readFileSync: (p: string, enc: "utf8") => string };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };

describe("real public/data files (shape only, when present)", () => {
  const read = (f: string): unknown | null => {
    const p = fileURLToPath(new URL(`../../public/data/${f}`, import.meta.url));
    return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
  };
  it("market_state.json yields a line and a non-empty vector", () => {
    const ms = read("market_state.json");
    if (!ms) return;
    expect(marketLine(ms, read("teachers.json"))?.state).toMatch(/EXPANDING|CHOPPY/);
    expect(stateVector(ms).length).toBeGreaterThan(5);
  });
  it("the top-band setup line never says the off setups need the state the market is already in", () => {
    const ms = read("market_state.json"), t = read("teachers.json");
    if (!ms || !t) return;
    const state = at(ms, "router", "state", "value") as string;
    const e = engineStateModel(ms, t)!;
    if (e.off > 0) expect(e.sub).not.toContain(`need ${state}`);
  });
});

describe("interlink models", () => {
  const SW = { ...T, shadow_would_fire: { MANAS_TREND_CONTINUATION: 7 }, setups: [...T.setups, { setup_id: "CHHIRAG_IPO_ARCH", teacher: "CHHIRAG", intended_states: ["CHOPPY"], intended_today: false, provisional: false, exit_policy: "CHHIRAG_IPO_TRAIL", horizon: 12 }, { setup_id: "MANAS_TREND_CONTINUATION", teacher: "MANAS", intended_states: ["EXPANDING"], intended_today: false, provisional: true, mechanism: "chase" }] };
  it("builds the teacher grid with fired counts, ON/OFF and shadow counts", () => {
    const m = switchboardModel(SW, MS)!;
    const manas = m.columns.find((c) => c.teacher === "MANAS")!;
    expect(manas.on).toBe(1);
    expect(manas.cells.find((c) => c.setupId === "MANAS_BOTTOM_REVERSAL")!.members).toEqual(["GREAVESCOT"]);
    expect(manas.cells.find((c) => c.setupId === "MANAS_TREND_CONTINUATION")!.shadow).toBe(7);
    expect(m.columns.find((c) => c.teacher === "SAKATA")!.fired).toBe(1);
    expect(switchboardModel(null)).toBeNull();
  });
  it("states the router tests and the on/off line", () => {
    const e = engineStateModel({ ...MS, router: { ...MS.router, trend_200sma: { value: false, label: "x" }, cycle_21ema_r81: { value: "OFF", label: "x" }, stress_test_r83: { value: "NONE", label: "x" }, post_flush_reclaim: { value: false, label: "x" } } }, SW)!;
    expect(e.head).toBe("CHOPPY · failed rally · day 4 after flush");
    expect(e.tests.map((x) => x.word)).toEqual(["fail", "off", "not running", "fail"]);
    expect(e.sub).toContain("setups off");
    expect(engineStateModel(null, SW)).toBeNull();
  });
  it("names the state the off setups actually need, never a hard-coded EXPANDING", () => {
    const ms = { ...MS, router: { ...MS.router, state: { value: "EXPANDING", label: "x" } }, phase: { value: "BOUNCE", label: "x" } };
    const t = { setups: [
      { setup_id: "MANAS_BOTTOM_REVERSAL", teacher: "MANAS", intended_states: ["CHOPPY"], intended_today: false },
      { setup_id: "SAKATA_UR_ARCH", teacher: "SAKATA_DALTON", intended_states: [], intended_today: false },
      { setup_id: "UMANG_UNVERIFIED_SURGE", teacher: "UMANG", intended_states: ["EXPANDING"], intended_today: false },
    ] };
    const e = engineStateModel(ms, t)!;
    expect(e.sub).toContain("need CHOPPY");
    expect(e.sub).not.toContain("need EXPANDING");
    expect(e.sub).toContain("1 no state stated");
    expect(e.sub).toContain("1 off for another reason");
  });
  it("gives the exit policy in plain words with the state, or nothing", () => {
    const x = exitPlanFor(SW, "CHHIRAG_IPO_ARCH", "CHOPPY")!;
    expect(x.line).toBe("Exit (CHOPPY): Chhirag IPO trail · horizon 12 sessions · EXPERIMENTAL");
    expect(exitPlanFor(null, "X", null)).toBeNull();
  });
});
