import { describe, expect, it } from "vitest";
import {
  BANNED_ON_FACE, GLOSSARY, callWord, breadthWord, face, faceAdr, faceR, hover, isAct, isHidden, scanFace,
} from "./glossary";

describe("§2.12 vocabulary codes: face text", () => {
  const cases: Array<[string, string]> = [
    ["STRIKE", "Bounce window"],
    ["lp", "Strong stock that dipped"],
    ["FLUSH", "Sell-off day"],
    ["coil3Adr", "Coiling tight"],
    ["PRESENT", "Unusual buying"],
    ["IGNITED", "Already jumped"],
    ["BUILDING", "Quietly building"],
    ["brake.ON", "Sizes halved: recent dip-buys lost money"],
    ["brake.OFF", "Sizes normal"],
    ["R", "× the risk"],
    ["ADR", "a normal day moves"],
  ];
  it.each(cases)("%s shows %s", (code, words) => expect(face(code)).toBe(words));

  it("NOISE is counted but hidden from the face", () => {
    expect(face("NOISE")).toBe("");
    expect(isHidden("NOISE")).toBe(true);
    expect(isHidden("PRESENT")).toBe(false);
  });

  it("every hover has text, and hover keeps the code name where the spec puts it", () => {
    expect(hover("lp")).toContain("lp");
    expect(hover("brake.ON")).toContain("brake.active");
    for (const entry of Object.values(GLOSSARY)) expect(entry.hover.length).toBeGreaterThan(0);
  });
});

describe("§2.8 decision-record words", () => {
  it("lifecycle faces", () => {
    expect(face("DISCOVERED")).toBe("Watch");
    expect(face("FORMING")).toBe("Watch");
    expect(face("ARMED")).toBe("Watch · trigger set");
    expect(face("TRIGGERED")).toBe("Triggered, not proven");
    expect(face("INVALIDATED")).toBe("Avoid for now");
    expect(face("EXPIRED")).toBe("Expired");
  });

  it("maturity faces", () => {
    expect(face("EXPERIMENTAL")).toBe("Not yet proven");
    expect(face("HISTORICALLY_STUDIED")).toBe("Studied, not live");
    expect(face("FORWARD_OBSERVED")).toBe("Watching live");
    expect(face("SUPPORTED")).toBe("Proven");
    expect(face("CONTRADICTED")).toBe("Failed");
  });

  it("the buy word appears only with the ACT gate (callWord)", () => {
    expect(callWord("TRIGGERED", true)).toBe("Ready to buy");
    expect(callWord("TRIGGERED", false)).toBe("Triggered, not proven");
    for (const lc of ["DISCOVERED", "FORMING", "ARMED", "INVALIDATED", "EXPIRED"] as const) {
      expect(callWord(lc, true)).not.toBe("Ready to buy");
      expect(callWord(lc, false)).not.toBe("Ready to buy");
    }
    expect(callWord("ARMED", true)).toBe("Watch · trigger set");
  });

  it("isAct needs actionable, SUPPORTED, ARMED or TRIGGERED, and not stale (§2.3)", () => {
    const ok = { actionable: true, maturity: "SUPPORTED", lifecycle: "TRIGGERED", stale: false };
    expect(isAct(ok)).toBe(true);
    expect(isAct({ ...ok, lifecycle: "ARMED" })).toBe(true);
    expect(isAct({ ...ok, actionable: false })).toBe(false);
    expect(isAct({ ...ok, maturity: "FORWARD_OBSERVED" })).toBe(false);
    expect(isAct({ ...ok, lifecycle: "FORMING" })).toBe(false);
    expect(isAct({ ...ok, stale: true })).toBe(false);
  });

  it("breadth zones: under 40 weak, over 60 strong, between mixed, not-read is null", () => {
    expect(breadthWord(24)).toBe("weak");
    expect(breadthWord(40)).toBe("mixed");
    expect(breadthWord(60)).toBe("mixed");
    expect(breadthWord(61)).toBe("strong");
    expect(breadthWord(null)).toBeNull();
    expect(breadthWord(Number.NaN)).toBeNull();
  });
});

describe("§2.12 numbers are formatted, never shown as codes", () => {
  it("1.86R becomes 1.9× the risk", () => {
    expect(faceR(1.86)).toBe("1.9× the risk");
    expect(faceR(-1)).toBe("−1.0× the risk");
  });
  it("ADR 4.8% becomes a normal day moves 4.8%", () => {
    expect(faceAdr(4.8)).toBe("a normal day moves 4.8%");
  });
  it("non-finite input is shown as not read, not as NaN", () => {
    expect(faceR(Number.NaN)).toBe("× the risk: not read");
    expect(faceAdr(Number.NaN)).toBe("a normal day: not read");
  });
});

describe("unknown codes are loud, not silent", () => {
  it("an unmapped code renders as [unmapped: CODE] on face and hover", () => {
    expect(face("noSuchCode")).toBe("[unmapped: noSuchCode]");
    expect(hover("noSuchCode")).toBe("[unmapped: noSuchCode]");
  });
  it("prototype keys are not treated as entries", () => {
    expect(face("constructor")).toBe("[unmapped: constructor]");
    expect(face("__proto__")).toBe("[unmapped: __proto__]");
  });
});

describe("glossary coverage", () => {
  it("every spec §2.12 code is mapped", () => {
    for (const code of ["STRIKE", "lp", "FLUSH", "coil3Adr", "PRESENT", "IGNITED", "BUILDING", "NOISE", "brake.ON", "brake.OFF", "R", "ADR"]) {
      expect(Object.hasOwn(GLOSSARY, code), code).toBe(true);
    }
  });
  it("every lifecycle, maturity and regime word is mapped", () => {
    for (const code of ["DISCOVERED", "FORMING", "ARMED", "TRIGGERED", "READY_TO_BUY", "INVALIDATED", "EXPIRED",
      "EXPERIMENTAL", "HISTORICALLY_STUDIED", "FORWARD_OBSERVED", "SUPPORTED", "CONTRADICTED",
      "SELL_OFF", "BOUNCE", "RECOVERING", "NORMAL"]) {
      expect(Object.hasOwn(GLOSSARY, code), code).toBe(true);
    }
  });
  it("entry count is locked (update with the spec)", () => {
    expect(Object.keys(GLOSSARY)).toHaveLength(53) // round 2: + EP_BURST (Results-day burst, F4 word);
  });
  it("no mapped face shows a banned raw code", () => {
    for (const [code, entry] of Object.entries(GLOSSARY)) {
      expect(scanFace(entry.face), code).toEqual([]);
    }
  });
});

describe("scanFace: the banned-code scanner", () => {
  it("flags raw codes as whole tokens", () => {
    expect(scanFace("PRESENT 3 names")).toEqual(["PRESENT"]);
    expect(scanFace("ADR 4.8%")).toEqual(["ADR"]);
    expect(scanFace("coil3Adr 1.0")).toEqual(["coil3Adr"]);
    expect(scanFace("tz gate")).toEqual(["tz"]);
    expect(scanFace("ls")).toEqual(["ls"]);
    expect(scanFace("ACT NOW")).toContain("ACT NOW");
  });

  it("flags R-multiples and ER codes, including ones not in the list", () => {
    expect(scanFace("1.86R stop")).toEqual(["1.86R"]);
    expect(scanFace("stop at 2R")).toEqual(["2R"]);
    expect(scanFace("ER15 fired")).toEqual(["ER15"]);
    expect(scanFace("ER7 fired")).toEqual(["ER7"]);
  });

  it("does not flag plain words that only contain a code", () => {
    expect(scanFace("Presence is a word")).toEqual([]);
    expect(scanFace("present tense")).toEqual([]);
    expect(scanFace("ADRIAN Cement")).toEqual([]);
    expect(scanFace("tzdata")).toEqual([]);
    expect(scanFace("Coiling tight")).toEqual([]);
    expect(scanFace("1.9× the risk")).toEqual([]);
  });

  it("passes the spec's own face strings", () => {
    for (const s of ["Watch · trigger set", "Triggered, not proven", "Ready to buy", "Avoid for now: big sellers",
      "Sizes halved: recent dip-buys lost money", "a normal day moves 4.8%", "Bounce window", "Quietly building"]) {
      expect(scanFace(s), s).toEqual([]);
    }
  });

  it("archetype tags have faces and the codes stay banned", () => {
    expect(face("dEP")).toBe("Delayed results jump"); expect(face("SNAP")).toBe("Snap-back bounce"); expect(face("UR_RECLAIM")).toBe("Pullback reclaim");
    expect(scanFace("dEP and EP")).toContain("dEP");
    for (const k of ["dEP", "SNAP", "UR_RECLAIM"]) expect(scanFace(face(k)), k).toEqual([]);
  });

  it("the banned list holds the spec's required entries", () => {
    for (const code of ["STRIKE", "FLUSH", "PRESENT", "IGNITED", "BUILDING", "NOISE", "coil3Adr", "dvz", "tz", "ls", "LS", "1.86R", "ADR", "ER15"]) {
      expect(BANNED_ON_FACE, code).toContain(code);
    }
  });
});
