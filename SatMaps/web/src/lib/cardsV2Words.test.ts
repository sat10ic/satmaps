import { describe, expect, it } from "vitest";
import { exitRuleWords, bigBuyersLine, zBandWord, buyDistanceWords, themeVerdictLine, shareLine, CARD_HEAT_LEGEND } from "./plain";

describe("cards v2 words", () => {
  it("exit rule from the teacher exit policy", () => {
    expect(exitRuleWords("MANAS_MA20_TRAIL", 10)).toBe("Sell on a close below the 20-day line, or after 10 sessions");
    expect(exitRuleWords("UMANG_EMA20_CLOSE_TRAIL", null)).toBe("Sell on a close below the 20-day line");
    expect(exitRuleWords("X5", 5)).toBe("Exit rule X5: no plain description in any payload (horizon 5 sessions)");
    expect(exitRuleWords(null)).toBe("Exit rule: not in any payload for this name");
  });
  it("big buyers verdict only for PRESENT / IGNITED", () => {
    expect(bigBuyersLine("IGNITED")).toBe("Big buyers: on the list (ignited)");
    expect(bigBuyersLine("WATCH")).toBe("Big buyers: not on the list");
    expect(bigBuyersLine(undefined)).toBe("Big buyers: not on the list");
  });
  it("z against the own normal", () => {
    expect(zBandWord(0.11)).toBe("inside its normal");
    expect(zBandWord(1.2)).toBe("above its normal");
    expect(zBandWord(-1)).toBe("below its normal");
    expect(zBandWord(null)).toBe("not measured");
  });
  it("distance to the buy point", () => {
    expect(buyDistanceWords(24335, 24480)).toBe("0.6% below the buy point");
    expect(buyDistanceWords(102, 100)).toBe("2.0% above the buy point");
    expect(buyDistanceWords(100, 100)).toBe("at the buy point");
    expect(buyDistanceWords(null, 100)).toBeNull();
  });
  it("group verdict with the mood and the share line", () => {
    expect(themeVerdictLine("Cooling", "bumpy")).toBe("Cooling in a bumpy market");
    expect(themeVerdictLine("", "sunny")).toBe("Not read in a sunny market");
    expect(shareLine(6, 9, "today")).toBe("6 of 9 up today");
    expect(shareLine(2, 3, "today")).toBe("n too small (3)");
    expect(shareLine(0, 0, "today")).toBe("no members measured");
    expect(CARD_HEAT_LEGEND.split(" ").length).toBeLessThan(20);
  });
});
