/* Regression guards for the final UX audit (design/FINAL_AUDIT_UX_2026-11-01.md): one count, one size wording, one near-buy rule, no false "no score" line. */
import { describe, expect, it } from "vitest";
import { hindFace } from "./tonight";
import { sizeWords } from "./regimeSay";
import { unusualCount, type PresRow } from "./presence";
import { formatK4Shape, formatBreadthPrint } from "./finetune";
import { callWordFor } from "./chips";
import type { DecisionRow } from "./decisions";
import { nearBuy, ipoVerdict } from "../views/ipo/ipoPlain";
import type { IpoItem } from "../views/ipo/IpoScreen";

const row = (tier: string, s: string) => ({ s, tier, score: 1, plain: "" } as unknown as PresRow);

describe("M1: a failed archive is not a first night", () => {
  it("NO_ARCHIVE says the list was not saved", () => {
    const t = hindFace({ status: "NO_ARCHIVE", note: "no candidate archive for 2026-10-29" } as never);
    expect(t).toBe("Yesterday's list was not saved (no candidate archive for 2026-10-29); no score tonight.");
    expect(t).not.toMatch(/first night/i);
  });
  it("a null hindcast is still a first night", () => {
    expect(hindFace(null)).toBe("First night: no score yet.");
  });
});

describe("M2: one unusual count", () => {
  it("counts PRESENT + IGNITED rows, the list COMMAND prints", () => {
    const P = { rows: [row("PRESENT", "A"), row("PRESENT", "B"), row("IGNITED", "C"), row("BUILDING", "D"), row("NOISE", "E")] };
    expect(unusualCount(P as never)).toBe(3);
    expect(unusualCount(null)).toBe(0);
  });
});

describe("M4: one size wording", () => {
  it("the same multiplier gives the same words", () => {
    const off = { active: false, strikeMultiplier: 1 };
    expect(sizeWords(0.5, off).face).toBe("Half size tonight: not a strike day");
    expect(sizeWords(1, off).face).toBe("Full size tonight: engine allows normal size");
    expect(sizeWords(0.5, { active: true, strikeMultiplier: 0.5, n: 40 }).face).toBe("Half size tonight: brake on (last 40 dip-buys lost)");
    expect(sizeWords(0, off).face).toBe("No new buys tonight: new entries blocked");
    expect(sizeWords(null, off).face).toBe("Size guidance unavailable");
  });
});

describe("M5: breadth KPI fits one line", () => {
  it("prints N in 100 with no trailing words", () => {
    expect(formatBreadthPrint(23.5, "above50").face).toBe("24 in 100");
  });
});

describe("B4: no named shape is an empty cell", () => {
  it("a detector list with no named shape gives an empty face", () => {
    expect(formatK4Shape(["mtf_ladder", "volume_profile"]).face).toBe("");
  });
});

describe("M13/M14: one near-buy rule", () => {
  const base = { kind: "ipo", liq: true, retI: 5, bo: false, dist: 2, shape: "Flag", age: 9 } as unknown as IpoItem;
  it("a breakout or a name within 5% below the buy point is near, and the verdict agrees", () => {
    expect(nearBuy(base)).toBe(true);
    expect(ipoVerdict(base)).toBe("near");
    expect(nearBuy({ ...base, dist: 7 } as IpoItem)).toBe(false);
    expect(nearBuy({ ...base, bo: true, dist: -3 } as IpoItem)).toBe(true);
  });
  it("an illiquid or below-issue name is never near", () => {
    expect(nearBuy({ ...base, liq: false } as IpoItem)).toBe(false);
    expect(nearBuy({ ...base, retI: -2 } as IpoItem)).toBe(false);
  });
});

describe("#10: call words come from decisions.json through the glossary", () => {
  const rows = [
    { subject: "DHANUKA", lane: "EARNINGS_REACTION", lifecycle_state: "ARMED", actionable: { value: true } },
    { subject: "BONFIG", lane: "IPO_WINDOW", lifecycle_state: "INVALIDATED", actionable: { value: false } },
    { subject: "TRIG", lane: "EARNINGS_REACTION", lifecycle_state: "TRIGGERED", actionable: { value: false } },
  ] as unknown as DecisionRow[];
  it("maps lifecycle to the call word", () => {
    expect(callWordFor(rows, "DHANUKA", "EARNINGS_REACTION")).toBe("Watch · trigger set");
    expect(callWordFor(rows, "BONFIG", "IPO_WINDOW")).toBe("Avoid for now");
    expect(callWordFor(rows, "TRIG", "EARNINGS_REACTION")).toBe("Triggered, not proven");
  });
  it("is null when the record has no row for that subject and lane", () => {
    expect(callWordFor(rows, "NOPE", "EARNINGS_REACTION")).toBeNull();
    expect(callWordFor([{ subject: "SHIPROCKET", lane: "PRESENCE", lifecycle_state: "EXPIRED", actionable: { value: false } } as unknown as DecisionRow],
      "SHIPROCKET", "IPO_WINDOW")).toBeNull();   // H4: near-buy IPO must not wear another lane's "Expired"
  });
});
