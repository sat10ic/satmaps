import { describe, expect, it } from "vitest";
import { face } from "@/lib/glossary";
import {
  formatStudyVerdict,
  formatRegimeWord,
  formatBreadthPrint,
  formatSessionDate,
  formatShortDate,
  isDataBlueAllowed,
  sanitizeCaption,
  formatMaturityWord,
  formatK1Chip,
  formatK2Evidence,
  formatK3Flow,
  formatK4Shape,
  formatK5LaneLedger,
  formatK6Study,
  formatK7Risk,
} from "./finetune";

describe("Step F0 - Shared helpers (X1–X7)", () => {
  it("X1: one plain-English regime word everywhere", () => {
    // Words come from glossary.ts face(): one STRIKE word on every tab.
    expect(formatRegimeWord("FLUSH").face).toBe("Sell-off day");
    expect(formatRegimeWord("SELL_OFF").face).toBe("Sell-off day");
    expect(formatRegimeWord("RECOVERY").face).toBe("Recovering");
    expect(formatRegimeWord("RECOVERY", 2).face).toBe("Recovering, day 2");
    expect(formatRegimeWord("STRIKE").face).toBe("Bounce window");
    expect(formatRegimeWord("STRIKE", 2).face).toBe("Bounce window, day 2");
    expect(formatRegimeWord("STRIKE").face).toBe(face("STRIKE"));
    expect(formatRegimeWord("NORMAL").face).toBe("Normal");
    expect(formatRegimeWord("UNKNOWN").face).toBe("Unclear");
    expect(formatRegimeWord(null).face).toBe("Unclear");

    // hover keeps raw code
    expect(formatRegimeWord("FLUSH").hover).toContain("FLUSH");
    expect(formatRegimeWord("STRIKE").hover).toContain("STRIKE");
    expect(formatRegimeWord("RECOVERY", 2).hover).toContain("RECOVERY, day 2");
  });

  it("X2: one breadth print everywhere", () => {
    const b1 = formatBreadthPrint(23.5, "above50");
    expect(b1.face).toBe("24 in 100");
    expect(b1.hover).toBe("23.5% of stocks above their 50-day moving average.");
    expect(b1.count).toBe(24);

    const b2 = formatBreadthPrint(24.0, "roseToday");
    expect(b2.face).toBe("24 of 100 rose today");
    expect(b2.hover).toBe("24.0% of stocks rose today across Nifty 500 universe.");

    const bNull = formatBreadthPrint(null);
    expect(bNull.face).toBe("breadth not read");
  });

  it("X3: session date helper formats clean date with secondary sources in hover", () => {
    const d1 = formatSessionDate("2026-10-28", {
      positions: "2026-10-23",
      radar: "2026-10-30",
    });
    expect(d1.face).toBe("28 Oct · EOD");
    expect(d1.hover).toContain("2026-10-28");
    expect(d1.hover).toContain("positions: 2026-10-23");
    expect(d1.hover).toContain("radar: 2026-10-30");
  });

  it("X5: data-blue allowed strictly under ACT, captions sanitized", () => {
    expect(isDataBlueAllowed(false)).toBe(false);
    expect(isDataBlueAllowed(true)).toBe(true);

    const dirty = "Barcode: blue = today · blue = listed · blue ring · blue frame";
    const clean = sanitizeCaption(dirty);
    expect(clean).toBe("Barcode: ink = today · ink = listed · ink ring · ink frame");
  });

  it("X7: unified maturity word", () => {
    const unproven = formatMaturityWord("FAILED");
    expect(unproven.face).toBe("watch — not yet proven");
    expect(unproven.isProven).toBe(false);

    const exp = formatMaturityWord("EXPERIMENTAL");
    expect(exp.face).toBe("watch — not yet proven");

    const prov = formatMaturityWord("SUPPORTED");
    expect(prov.face).toBe("Proven");
    expect(prov.isProven).toBe(true);
  });
});

describe("Step F0 - Plain-word chip kit (K1–K7)", () => {
  it("K1: lifecycle and maturity chip with calm states", () => {
    const k1 = formatK1Chip("ARMED", "HISTORICALLY_STUDIED", {
      lane: "LEADER_PULLBACK",
      strategy_version: "lp-v2",
      lifecycle_reason: "within 1.5 ADR of pivot",
    });
    expect(k1.face).toBe("Watch · trigger set · Studied, not live");
    expect(k1.hover).toContain("Lane: LEADER_PULLBACK");
    expect(k1.hover).toContain("Strategy: lp-v2");

    const k1Triggered = formatK1Chip("TRIGGERED", "EXPERIMENTAL");
    expect(k1Triggered.face).toBe("Triggered, not proven · Not yet proven");
  });

  it("K2: evidence glyphs (■ disclosed · ◇ inferred)", () => {
    const disc = formatK2Evidence("disclosed", "promoter bought 2% stake", { source: "BSE SAST" });
    expect(disc.face).toBe("■ promoter bought 2% stake");
    expect(disc.glyph).toBe("■");
    expect(disc.hover).toContain("BSE SAST");

    const inf = formatK2Evidence("inferred", "delivery spike above 2.5z", { ref: "dvz" });
    expect(inf.face).toBe("◇ delivery spike above 2.5z");
    expect(inf.glyph).toBe("◇");
    expect(inf.hover).toContain("inferred");
  });

  it("K3: flow word with calm empty state when structure.json is absent", () => {
    const empty = formatK3Flow(null);
    expect(empty.calm).toBe(true);
    expect(empty.face).toBe("shape and flow reads: not built yet");

    const prom = formatK3Flow({ promoter_conviction: true, score: 0.85, basis: "SAST" });
    expect(prom.calm).toBe(false);
    expect(prom.face).toBe("promoter bought ■");

    const funds = formatK3Flow({ fund_footprint: true, basis: "MDVT 3.2x" });
    expect(funds.face).toBe("funds added ■");

    const shorts = formatK3Flow({ short_covering: true });
    expect(shorts.face).toBe("short covering ◇");
  });

  it("K4: shape detector word with priority and calm empty state", () => {
    const empty = formatK4Shape([]);
    expect(empty.calm).toBe(true);
    expect(empty.face).toBe("shape and flow reads: not built yet");

    const shape = formatK4Shape(["flag", "order_block", "three_weeks_tight"], { price: 540, adrDistance: 0.8 });
    expect(shape.calm).toBe(false);
    // three_weeks_tight has higher priority than flag in SHAPE_PRIORITY
    expect(shape.face).toBe("3 weeks tight");
    expect(shape.hover).toContain("untested");
    expect(shape.hover).toContain("₹540");
  });

  it("K5: lane ledger dot formatter", () => {
    const k5 = formatK5LaneLedger({ n: 14, netR: -0.2, ci: [-0.4, 0.1], version: "lp-v2" });
    expect(k5.dot).toBe("●");
    expect(k5.face).toBe("paper n 14, net −0.2×");
    expect(k5.hover).toContain("14 trades");
    expect(k5.hover).toContain("[-0.4R, 0.1R]");
  });

  it("K6: study stamp formatter", () => {
    const k6 = formatK6Study({
      verdict: "didn't replicate 2023–25",
      n: 40,
      ci: [-0.178, 0.044],
      preregHash: "sha256-abc123",
      filePath: "design/data/studies/washout_w5a.json",
    });
    expect(k6.face).toBe("didn't replicate 2023–25");
    expect(k6.hover).toContain("prereg: sha256-abc123");
    expect(k6.hover).toContain("n=40");
    expect(k6.hover).toContain("design/data/studies/washout_w5a.json");
  });

  it("K7: risk word formatter", () => {
    expect(formatK7Risk(null)).toBeNull();
    expect(formatK7Risk({ foBan: false })).toBeNull();

    const ban = formatK7Risk({ foBan: true, asOf: "30-Oct", source: "fo_ban.jsonl" });
    expect(ban).not.toBeNull();
    expect(ban?.face).toBe("F&O ban");
    expect(ban?.isRisk).toBe(true);
    expect(ban?.hover).toContain("fo_ban.jsonl");
  });
});

describe("Study verdict stamp (defect d)", () => {
  it("a PROMISING label with negative net R prints the maturity word, never a positive word", () => {
    const out = formatStudyVerdict("PROMISING", -0.15, [-0.25, -0.05]);
    expect(out.face).toBe("Not yet proven");
    expect(out.positive).toBe(false);
    expect(out.hover).toContain("PROMISING");
    expect(out.hover).toContain("Net R is negative");
  });
  it("LIFT ONLY and CONFIRMED never print as proof; only the machine gate prints Proven", () => {
    expect(formatStudyVerdict("LIFT ONLY", 0.09).face).toBe("Not yet proven");
    expect(formatStudyVerdict("CONFIRMED", null).face).toBe("Not yet proven");
    expect(formatStudyVerdict("SUPPORTED", 0.2).face).toBe("Proven");
  });
  it("NOT CONFIRMED and NO CONDITIONAL EDGE SEEN keep their plain negative words", () => {
    expect(formatStudyVerdict("NOT CONFIRMED", -0.14).face).toBe("Not confirmed");
    expect(formatStudyVerdict("NO CONDITIONAL EDGE SEEN", -0.02).face).toBe("No edge seen");
  });
});

