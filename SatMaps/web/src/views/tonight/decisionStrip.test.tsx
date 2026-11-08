import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { DecisionStrip, laneEvidence, type DecisionStripDoc } from "./DecisionStrip";

const noop = () => undefined;
const doc: DecisionStripDoc = {
  schema: "satmaps.decision-strip.v1",
  session: "2026-11-04",
  state: {
    router: "EXPANDING", phase: "BOUNCE", pct_above_50d: 38.5, nifty_1m_pct: 6.23, smallcap_1m_pct: -1.46,
    spread_pct: 7.69, fii_long_share_pct: 11.12, fii_long_share_dir: "up", fii_asof: "2026-10-30",
    small_mid_state: "CHOPPY", large_caps: "lifting",
  },
  sentence: {
    header: "MARKET: CHOPPY for small/mid · large caps lifting (FII covering shorts)",
    numbers: "Nifty50 +6.2% vs Smallcap250 −1.5% (1M) · 39/100 in uptrend · FII futures long 11% ↑",
    implication: "favour liquid pullback reclaims; skip small-cap breakouts",
  },
  lanes: [
    { id: "IPO", label: "IPO shallow-narrow base", tonight_count: 2, state_used: "CHOPPY", examples: ["BONFIG"], evidence_word: "PROMISING-IN-STATE", evidence_number: "+0.68 ADR", action: "PILOT 0.25×", source: "design/research/ipo.md" },
    { id: "EP", label: "EP gap 8-12%", tonight_count: 3, state_used: "CHOPPY", examples: ["PARAGMILK"], evidence_word: "PROMISING-IN-STATE", evidence_number: "D20 +3.9%", action: "WATCH", source: "design/research/ep.md" },
    { id: "A1", label: "Pullback reclaim", tonight_count: 5, state_used: "EXPANDING", examples: [], evidence_word: "UNTESTED", evidence_number: "R3 pending", action: "WATCH", source: "design/agent_briefs/r3.md" },
    { id: "WASHOUT", label: "Washout dip", tonight_count: 1, state_used: "CHOPPY", examples: [], evidence_word: "CONTRADICTED", evidence_number: "−0.58R", action: "STAND ASIDE", source: "design/washout.md" },
    { id: "PRESENCE", label: "Presence / unusual buying", tonight_count: 29, state_used: "CHOPPY", examples: [], evidence_word: "ATTENTION-ONLY", evidence_number: "13.8% vs 3.2%", action: "WATCH LIST", source: "design/presence.md" },
  ],
  forward_paper: { text: "Forward paper: 2 of 5 decision days frozen in the last 5 sessions · EP 74 unresolvable", decision_days_frozen: 2, sessions: 5, unresolvable: [{ lane: "EP", rows: 74 }] },
  missing: {},
};

const html = (d: DecisionStripDoc | null = doc) => renderToStaticMarkup(<DecisionStrip doc={d} onOpen={noop} />);
const face = (h: string) => h.replace(/<[^>]*>/g, " ").replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ");

describe("DecisionStrip: the owner-approved TONIGHT wireframe", () => {
  it("renders the header, numbers, implication, the lane table and the forward-paper line", () => {
    const t = face(html());
    expect(t).toContain("MARKET: CHOPPY for small/mid · large caps lifting (FII covering shorts)");
    expect(t).toContain("Nifty50 +6.2% vs Smallcap250 −1.5% (1M) · 39/100 in uptrend · FII futures long 11% ↑");
    expect(t).toContain("favour liquid pullback reclaims; skip small-cap breakouts");
    expect(t).toContain("Lane Tonight Status Names");
    for (const word of ["New listings resting in a tight base", "Jumped 8–12% on results", "Works in choppy markets", "Being tested", "Not working in choppy markets", "Small test size"]) expect(t).toContain(word);
    for (const raw of ["+0.68 ADR", "D20 +3.9%", "R3 pending", "−0.58R"]) expect(t).toContain(raw);
    expect(t).toContain("Forward paper: 2 of 5 decision days frozen in the last 5 sessions · EP 74 unresolvable");
  });

  it("a proven lane never claims it has not been live-tested", () => {
    const text = laneEvidence({ ...doc.lanes![0]!, evidence_word: "PROVEN", evidence_number: "+0.3R over 300 trades" });
    expect(text).toContain("Passed the live test"); expect(text).toContain("+0.3R over 300 trades"); expect(text).not.toContain("Not yet live-tested");
  });
  it("renders exactly one row per evidence cell", () => {
    const h = html();
    expect([...h.matchAll(/data-lane="([^"]+)"/g)].map((m) => m[1])).toEqual(["IPO", "EP", "A1", "WASHOUT", "PRESENCE"]);
  });

  it("why ▸ opens the evidence source path as text", () => {
    const h = html();
    expect(h).toContain("<summary>Why this state</summary>");
    expect(h).toContain("design/research/ipo.md");
    expect(h).toContain("design/presence.md");
  });

  it("example symbols are buttons that open the stock drawer", () => {
    const h = html();
    expect(h).toContain('class="tn-ds-sym"');
    expect(h).toContain("BONFIG ▸");
    expect(h).toContain("PARAGMILK ▸");
  });

  it("is ink only: no data-act, no ACT class, no blue token", () => {
    const h = html();
    expect(h).not.toContain("data-act");
    expect(h).not.toContain("is-act");
    expect(h).not.toMatch(/--(?:signal|blue)/);
    expect(h.toLowerCase()).not.toContain("blue");
  });

  it("a missing file is a calm line, not an empty decision", () => {
    expect(face(html(null))).toContain("Market read not built yet.");
  });

  it("null fields say not read and keep the missing reason in the hover", () => {
    const broken: DecisionStripDoc = {
      ...doc,
      sentence: { header: null, numbers: null, implication: null },
      lanes: [{ ...doc.lanes![2]!, tonight_count: null, evidence_word: null, evidence_number: null, action: null, missing: { tonight_count: "ipo.json missing" } }],
      forward_paper: null,
      missing: { "sentence.header": "market_state.json is for 2026-11-03, not 2026-11-04" },
    };
    const t = face(html(broken));
    expect(t).toContain("Market read unavailable tonight.");
    expect(t).toContain("Numbers not read.");
    expect(t).toContain("not read");
    expect(t).toContain("Watch");
    expect(t).toContain("Forward paper not read.");
  });
});
