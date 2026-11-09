/* LAB v2 data layer: every face number pinned to its payload field; display rules (not re-grades) pinned. */
import { describe, expect, it } from "vitest";
import { rungOf, ladder, heroSentence, paperRace, moodRows, studyRows, ledgerRows, plainLaneName, toneOf, evidenceWord } from "./labV2";

describe("evidence ladder", () => {
  it("puts CONTRADICTED on its rung only when the source is live forward paper", () => {
    expect(rungOf("CONTRADICTED", "live")).toEqual({ rung: "CONTRADICTED", mark: null });
    expect(rungOf("CONTRADICTED", "history")).toEqual({ rung: "UNTESTED", mark: "history-no" });
    expect(rungOf("CONTRADICTED", null)).toEqual({ rung: "UNTESTED", mark: "history-no" });
  });
  it("maps the other payload words without grading", () => {
    expect(rungOf("SUPPORTED").rung).toBe("PROVEN");
    expect(rungOf("PROMISING-IN-STATE").rung).toBe("PROMISING");
    expect(rungOf("EXPERIMENTAL")).toEqual({ rung: "UNTESTED", mark: null });
    expect(rungOf("HISTORICALLY_STUDIED")).toEqual({ rung: "UNTESTED", mark: "history-studied" });
  });
  const lanes = [
    { id: "A", name: "A", maturity: "EXPERIMENTAL", ledger_n_frozen: 3 },
    { id: "B", name: "B", maturity: "CONTRADICTED", maturitySource: "live" as const, ledger_n_frozen: 10 },
    { id: "C", name: "C", maturity: "CONTRADICTED", maturitySource: "history" as const, ledger_n_frozen: null },
    { id: "D", name: "D", maturity: "EXPERIMENTAL", ledger_n_frozen: 30 },
  ];
  it("counts every lane once and sorts a rung by paper entries", () => {
    const L = ladder(lanes);
    expect(L.total).toBe(4);
    expect(L.rungs.UNTESTED.map((s) => s.id)).toEqual(["D", "A", "C"]);
    expect(L.rungs.CONTRADICTED.map((s) => s.id)).toEqual(["B"]);
    expect(L.rungs.PROVEN).toHaveLength(0);
  });
  it("hero sentence carries the live counts", () => {
    expect(heroSentence(lanes)).toBe("Nothing is proven yet: 0 of 4 ideas passed the live test; 1 failed it live.");
    expect(heroSentence([])).toMatch(/not loaded/);
  });
  it("plain lane names strip the teacher prefix and keep the teacher", () => {
    expect(plainLaneName("CHHIRAG:CHHIRAG_AVWAP_POCKET_TAG", "x")).toBe("Avwap pocket tag (Chhirag)");
    expect(plainLaneName("SAKATA_DALTON:DALTON_3TO1_EOD", "x")).toBe("3to1 eod (Sakata & Dalton)");
    expect(plainLaneName("WASHOUT", "Washout / dip-buy")).toBe("Washout / dip-buy");
  });
});

describe("paper race", () => {
  it("sums lane_ledgers counts; scored = net_r.n", () => {
    const r = paperRace({ a: { n_frozen: 10, n_open: 8, n_unresolvable: 2, net_r: { n: 0 }, first_session: "2026-11-03" }, b: { n_frozen: 5, n_open: 4, n_void: 1, net_r: { n: 0 }, first_session: "2026-11-02" }, c: { n_frozen: 0 } });
    expect(r).toMatchObject({ frozen: 15, open: 12, unscorable: 3, scored: 0, lanes: 3, lanesWithEntries: 2, bestScored: 0, since: "2026-11-02" });
  });
});

describe("lane x mood", () => {
  const lane = { id: "IPO", label: "IPO shallow-narrow base", tonight_count: 0, by_mood: {
    sunny: { word: "PROMISING-IN-STATE", number: "ADR lift vs random at D20 +1.12 (n 93, CI +0.38 to +1.95, asof 2026-11-03, mood sunny)", n: 93, asof: "2026-11-03", insufficient: false },
    bumpy: { word: "UNTESTED", number: "lift +1.38 (n 56, CI +0.39 to +2.35) - not past the multiple-testing check", n: 56, asof: "2026-11-03", insufficient: false },
    stormy: { word: "UNTESTED", number: "ADR lift vs random at D20 +0.99 (n 7, CI -0.35 to +2.64)", n: 7, asof: "2026-11-03", insufficient: true },
  } };
  it("shade follows the payload word; a range above zero alone never paints green", () => {
    const [r] = moodRows([lane], null, "bumpy");
    expect(r!.cells.map((c) => c.tone)).toEqual(["up", "ink", "thin"]);
    expect(r!.cells[1]).toMatchObject({ mean: 1.38, lo: 0.39, hi: 2.35, word: "UNTESTED", n: 56 });
    expect(r!.cells[2]).toMatchObject({ mean: null, word: null, n: 7 });
    expect(r!.name).toBe("New listings resting in a tight base");
  });
  it("n < 20 is thin whatever the word says", () => {
    expect(toneOf(19, "PROMISING-IN-STATE", 1)).toBe("thin");
    expect(toneOf(20, "CONTRADICTED", -1)).toBe("down");
    expect(evidenceWord("PROMISING-IN-STATE")).toBe("PROMISING");
    expect(evidenceWord("UNPROVEN")).toBe("UNTESTED");
  });
  it("adds the live dip-buy ledger row from snipe byMood.last40, neutral shade", () => {
    const rows = moodRows([lane], { sunny: { last40: { n: 40, meanR: -0.465, ci95: [-0.985, -0.309] } }, bumpy: { last40: { n: 12, meanR: -0.3, ci95: null } } }, "bumpy");
    const led = rows[rows.length - 1]!;
    expect(led.unit).toBe("R");
    expect(led.cells[0]).toMatchObject({ tone: "ink", mean: -0.465, lo: -0.985, hi: -0.309 });
    expect(led.cells[1]!.tone).toBe("thin");
    expect(led.cells[2]!.n).toBeNull();
  });
});

describe("study forest", () => {
  it("reads the v1 headline keys, the headline cell's range and n", () => {
    const rows = studyRows([
      { id: "WASHOUT_W5A", name: "W", verdict_label: "NO EDGE SEEN", verdict: "", display: "", source_file: "f", metrics: { pooled_mean_net_r: -0.0752, pooled_ci95: [-0.1785, 0.0438], pooled_n: 3486 } },
      { id: "BATCH1_CATALOGUE", name: "B", verdict_label: "PROMISING", verdict: "", display: "", source_file: "f", headline_cell: "F04", metrics: { headline_mean_net_r: 0.1773 },
        families: [{ family: "F04", cell_id: "F04", n: 250, mean_net_r: 0.1773, net_r_ci95: [-0.2568, 0.6338] }, { family: "F17", cell_id: "F17", n: 1735, mean_net_r: -0.1044 }] },
      { id: "PA_DIALS", name: "P", verdict_label: "NO WORKING SETUP", verdict: "", display: "", source_file: "f", metrics: { candidates: 41, working_setups: 0 } },
    ]);
    expect(rows[0]).toMatchObject({ name: "Buying washout dips", mean: -0.0752, lo: -0.1785, hi: 0.0438, n: 3486, word: "No edge seen" });
    expect(rows[1]).toMatchObject({ mean: 0.1773, lo: -0.2568, hi: 0.6338, n: 250, word: "Not yet proven", rangeFrom: "families[F04].net_r_ci95" });
    expect(rows[1]!.fams).toHaveLength(2);
    expect(rows[2]).toMatchObject({ mean: null, countText: "41 tried, 0 working" });
  });
});

describe("live ledger by day type", () => {
  it("keeps only day types with trades, in the v1 order", () => {
    const rows = ledgerRows({ ALL: { all: { n: 10, meanR: -0.07 }, last40: { n: 10, meanR: -0.4, ci95: [-0.4, 0.1] } }, STRIKE: { all: { n: 5, meanR: 0.1 } }, FLUSH: { all: { n: 0 } } });
    expect(rows.map((r) => r.key)).toEqual(["STRIKE", "ALL"]);
    expect(rows[0]).toMatchObject({ label: "Strike window", last: null });
    expect(rows[1]).toMatchObject({ all: -0.07, last: -0.4, lo: -0.4, hi: 0.1, n: 10 });
  });
});
