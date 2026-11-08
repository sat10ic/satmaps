// SETUPS polymorphic face (2026-11-08): coach mapping, graded words, funnel sentence and the desk card render.
// Rendered with renderToStaticMarkup like the other face tests; the card reads only the props it is given.
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { COACHES, coachOf, coachVerdict, deskHeadline, rankBasisWords, subWord, teacherName, triggerSentence, verdictWord, whyLine, TEACHER_PLAIN } from "@/lib/plain";
import { CoachBand, DeskCard, DeskHead, DeskRow, weakReasonOf, type DeskItem, type Graded } from "./EngineBoard";

const TYPES = ["EP_EVENT", "EP_DELAYED", "UNVERIFIED", "EP_AHEAD", "IPO_BREAKOUT", "IPO_SETUP", "MA_PULLBACK", "MA_RECLAIM", "HVC_RECLAIM", "UNDERCUT_RALLY", "SQUEEZE", "FLAT_BASE_CHEAT", "BASE_ON_BASE", "AVWAP_PP", "HTF", "D2_CONTINUATION", "THREE_BAR_RESET", "REACTOR_SURGE", "ACCUM_IN_BASE"];

const graded: Graded = { score_0_100: 43.81, base: 0.5, nature: 0.75, readiness: 0.4187, presence: 0, presence_state: "absent_from_presence_list", not_covered: ["base_duration_ratio", "depth_duration"], rescued_by_graded: true, legacy_pass: false, graded_rank: 47 };

function item(over: Partial<DeskItem> = {}): DeskItem {
  return { s: "NYKAA", typeName: "Back above the big-volume day", coach: "MANAS", typeVerdict: "Tested across all moods", group: "trend", ep: false, ipo: false, graded, rank: 1,
    pivot: 353.3, stop: 344.55, stopPct: 2.5, target: 396.69, rr: 1.6, state: "at the trigger", legacyScore: 75.8, trend: 8, rs: 94.4, cp10: 8,
    backdrop: "World: yields falling · Nerves: high", ...over };
}

describe("coach lanes", () => {
  it("assigns every setup type on the desk to exactly one coach", () => {
    for (const t of TYPES) {
      const hits = COACHES.filter((c) => c.types.includes(t));
      expect(hits.length, t).toBe(1);
      expect(coachOf(t)).toBe(hits[0]!.id);
    }
    expect(coachOf("NOT_A_TYPE")).toBeNull();
  });
  it("names the four coaches with their one-line edges", () => {
    expect(COACHES.map((c) => c.name)).toEqual(["Manas", "Umang", "Sakata/Homma", "Chhirag"]);
    expect(COACHES.find((c) => c.id === "MANAS")!.edge).toContain("20-day line");
  });
  it("gives the six teacher setups from the v2.6 delta ledger a plain name", () => {
    expect(teacherName("MANAS_SVRO")).toBe("settled-volume breakout (end-of-day only)");
    expect(teacherName("SAKATA_SAN_PO_DELIVERY")).toBe("three-day rest after a big up day, buyers holding");
    expect(teacherName("UMANG_RECURSION")).toBe("small pullback inside a fresh rise");
    expect(teacherName("UMANG_SPURT")).toBe("sudden push off a moving-average cluster");
    expect(teacherName("DALTON_3TO1_EOD")).toBe("strong close after a one-sided day (unverified rule)");
    expect(teacherName("CHHIRAG_MOMENTUM_BURST")).toBe("fast run, sell a quarter at 4× the risk");
    expect(Object.keys(TEACHER_PLAIN).length).toBeGreaterThanOrEqual(6);
  });
});

describe("graded words and sentences", () => {
  it("turns 0-1 sub-scores into words with cut-offs", () => {
    expect(subWord("base", 0.67)).toBe("strong");
    expect(subWord("base", 0.5)).toBe("ok");
    expect(subWord("base", 0.2)).toBe("weak");
    expect(subWord("nature", 0.75)).toBe("clean");
    expect(subWord("nature", 0.1)).toBe("choppy");
    expect(subWord("readiness", 0.4187)).toBe("nearly ready");
    expect(subWord("readiness", 0.1)).toBe("not ready yet");
    expect(subWord("presence", 0)).toBe("none");
    expect(subWord("presence", 0.4)).toBe("some");
    expect(subWord("presence", null)).toBe("not measured");
  });
  it("says 'not on the presence list' for a stock the presence list does not carry, not a measured zero", () => {
    expect(subWord("presence", 0, "absent_from_presence_list")).toBe("not on the presence list");
    expect(subWord("presence", 0.7, "absent_from_presence_list")).toBe("not on the presence list");
    expect(whyLine({ base: 0.5, nature: 0.75, readiness: 0.4187, presence: 0, presence_state: "absent_from_presence_list" })).toBe("base ok · mover clean · nearly ready · big buyers: not on the presence list");
  });
  it("names the weakest measured sub-score as the reason, and only when it is weak", () => {
    expect(weakReasonOf(graded)).toBe("big buyers: not on the presence list");
    expect(weakReasonOf({ ...graded, presence: 0.9, readiness: 0.9, base: 0.9, nature: 0.9 })).toBeNull();
    expect(weakReasonOf(null)).toBeNull();
  });
  it("writes the trigger outcome sentence with its window and rounded shares", () => {
    expect(triggerSentence(169, 52, 91, 15)).toBe("Of the last 169 triggers over 15 sessions, 31 in 100 went up one risk-unit or more and 54 in 100 hit their stop.");
    expect(triggerSentence(0, 0, 0, 15)).toMatch(/No resolved triggers/);
    expect(triggerSentence(169, null, null, 15)).toMatch(/not read yet/);
  });
  it("keeps the rank basis and the headline honest", () => {
    expect(rankBasisWords(true)).toBe("ranked by graded score");
    expect(rankBasisWords(false)).toContain("older rules");
    expect(deskHeadline(16, 8, true)).toBe("16 setups are ready tonight; 8 are on the desk. All are being tested, none proven.");
    expect(deskHeadline(3, 2, false)).toContain("Some have a proven edge");
  });
  it("shows the in-state word with its mood, and pooled cells as all moods", () => {
    expect(verdictWord("UNDER_TEST", "pooled")).toBe("Tested across all moods");
    expect(verdictWord("UNDER_TEST", "CHOPPY")).toBe("Being tested in choppy markets");
    expect(coachVerdict([{ status: "MEASURED", state_used: "pooled" }, { status: "LOW_SAMPLE", state_used: "pooled" }])).toBe("Tested across all moods (1 of 2 types measured)");
    expect(coachVerdict([{ status: "LOW_SAMPLE", state_used: "pooled" }])).toBe("Not enough proof in any mood yet (0 of 1 types measured)");
  });
});

describe("desk card", () => {
  it("renders the three levels and the graded bars with words", () => {
    const html = renderToStaticMarkup(<DeskCard x={item()} onOpen={() => undefined} onNav={() => undefined} />);
    expect(html).toContain("BUY AT");
    expect(html).toContain("₹353.3");
    expect(html).toContain("WRONG BELOW");
    expect(html).toContain("2.5% below buy");
    expect(html).toContain("FIRST SELL POINT");
    expect(html).toContain("/100 report card");
    expect(html).toContain("big buyers");
    expect(html).toContain("not on the presence list");
    expect(html).toContain("old rules would have missed this");
    expect(html).toContain('data-weak="true"');
    expect(html).toContain("ranked by graded score; big buyers: not on the presence list");
  });
  it("falls back to the older score when no graded block exists", () => {
    const html = renderToStaticMarkup(<DeskCard x={item({ graded: null, rank: 2 })} onOpen={() => undefined} onNav={() => undefined} />);
    expect(html).toContain("scored by the older rules");
    expect(html).toContain("trend 8 of 8 checks");
    expect(html).not.toContain("old rules would have missed this");
    expect(html).not.toContain("report card");
  });
  it("omits the backdrop line when the payload has none", () => {
    const html = renderToStaticMarkup(<DeskCard x={item({ backdrop: null })} onOpen={() => undefined} onNav={() => undefined} />);
    expect(html).not.toContain("World:");
  });
});

describe("desk table and coach band", () => {
  it("collapses a row to one line: rank, name, coach, setup, score bar, three levels and the why line", () => {
    const html = renderToStaticMarkup(<DeskRow x={item()} onOpen={() => undefined} onToggle={() => undefined} />);
    expect(html).toContain('aria-expanded="false"');
    expect(html).toContain("44/100");
    expect(html).toContain("₹353.3");
    expect(html).toContain("(−2.5% below buy)");
    expect(html).toContain("base ok · mover clean · nearly ready · big buyers: not on the presence list");
    expect(html).not.toContain("BUY AT");
  });
  it("shows the column labels once in the desk head", () => {
    const html = renderToStaticMarkup(<DeskHead />);
    expect(html).toContain("report card");
    expect(html).toContain("why (one line)");
  });
  it("gives a coach with nobody on the desk its fired counts and one 'none' line", () => {
    const html = renderToStaticMarkup(<CoachBand name="Umang" edge="results jumps and clean bases" verdict="Not enough proof in any mood yet (0 of 5 types measured)" onDesk={0} session="6 Nov" teacherRows={[{ id: "UMANG_RECURSION", name: "small pullback inside a fresh rise", fired: 22 }, { id: "UMANG_SPURT", name: "sudden push off a moving-average cluster", fired: 3 }]} />);
    expect(html).toContain("on the desk: 0 · none on the desk tonight");
    expect(html).toContain("fired on 6 Nov: small pullback inside a fresh rise 22 · sudden push off a moving-average cluster 3");
  });
});
