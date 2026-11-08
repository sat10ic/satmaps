import { describe, expect, it } from "vitest";
import { breadthWord, breadthSentence, tightBand, isTight, isCoiled, isTightest, roseToday, verdictWord, sizeWord, callWords, explainer } from "./plain";
import { breadthWord as glossaryBreadth } from "./glossary";
import { sizeWords } from "./regimeSay";
import { callOf } from "./conceptPresence";
import { buildCoil } from "./conceptCoil";
import { buildLadder, DEFAULT_LADDER } from "./coilLadder";
describe("coherence display contracts", () => {
  it("bands the rounded breadth, including both mixed boundaries", () => {
    for (const [n,w] of [[39.49,"weak"],[39.5,"mixed"],[40,"mixed"],[60,"mixed"],[60.49,"mixed"],[60.5,"strong"]] as const) {
      expect(breadthWord(n)).toBe(w); expect(glossaryBreadth(n)).toBe(w); expect(breadthSentence(n)).toContain("50-day average today");
    }
    for (const n of [null,undefined,NaN,Infinity]) expect(breadthWord(n)).toBeNull();
  });
  it("keeps tight, coiled and tightest separate at every boundary", () => {
    for (const [v,b] of [[10,"ULTRA"],[10.01,"TIGHT"],[15,"TIGHT"],[15.01,"NEAR"],[25,"NEAR"],[25.01,"LOOSE"]] as const) expect(tightBand(v)).toBe(b);
    expect(isTight(15)).toBe(true); expect(isTight(15.01)).toBe(false);
    expect(isCoiled(25)).toBe(true); expect(isCoiled(null)).toBe(false);
    expect(isTightest(15,85)).toBe(true); expect(isTightest(15.01,100)).toBe(false); expect(isTightest(10,84.99)).toBe(false);
  });
  it("derives cohort bands rather than trusting conflicting legacy flags", () => {
    const m=buildCoil({flowCohort:[{s:"A",rmvTrue:20,tightState:"ULTRA",primeCoil:true,rsPct:99},{s:"B",rmvTrue:15,tightState:"LOOSE",primeCoil:false,rsPct:85}]});
    expect(m.rows.map(r=>r.tight)).toEqual(["NEAR","TIGHT"]); expect(m.counts).toMatchObject({coiling:2,tight:1,prime:1});
    expect(DEFAULT_LADDER).toMatchObject({rsMin:75,tightMax:15});
    const l=buildLadder([{s:"A",ind:"I",sub:null,rs63Pctile:75,rmv:15,adtvCr:5},{s:"B",ind:"I",sub:null,rs63Pctile:80,rmv:20,adtvCr:5}],new Set(),{...DEFAULT_LADDER,minTight:1},new Map(),new Map());
    expect(l.strongCount).toBe(2); expect(l.qualifying).toBe(1);
  });
  it("includes explicit or evidence-embedded moods and pooled scope", () => {
    expect(verdictWord("PROMISING-IN-STATE","CHOPPY")).toBe("Works in choppy markets");
    expect(verdictWord("UNDER_TEST","EXPANDING")).toBe("Being tested in expanding markets");
    expect(verdictWord("CONTRADICTED (chop)")).toBe("Not working in choppy markets");
    expect(verdictWord("UNPROVEN","CHOPPY")).toBe("Not enough proof yet (choppy)");
    expect(verdictWord("PROVEN","POOLED")).toBe("Tested across all moods");
  });
  it("uses the same cause without changing the engine multiplier", () => {
    const b={active:true,n:40}; expect(sizeWord(.5,b)).toBe(sizeWords(.5,b).face);
    expect(sizeWord(.5,b)).toBe("Half size tonight: brake on (last 40 dip-buys lost)");
    expect(sizeWord(.5,{active:false})).toBe("Half size tonight: not a strike day");
  });
  it("reserves BUY for all ACT conditions; unknown evidence never grants it", () => {
    expect(callOf(true,"SUPPORTED",false,"ARMED",false)).toBe("BUY");
    expect(callOf(true,"SUPPORTED",false,"ARMED",true)).toBe("WATCH");
    expect(callOf(false,"CONTRADICTED",false,"ARMED")).toBe("WATCH");
    expect(callOf(true,"UNTESTED",false,"ARMED")).toBe("READY, UNTESTED");
    expect(callOf(true,null,false)).toBe("WATCH"); expect(callOf(true,"SUPPORTED",true,"ARMED")).toBe("AVOID");
    expect(callWords(false,true)).toBe("READY, UNTESTED");
    expect(roseToday(36,64)).toBe(36); expect(roseToday(0,0)).toBeNull();
  });
  it("retains every author analogy", () => { for(const term of ["mood","graded","engines","presence","sensors","sizing","reg30"]) expect(explainer(term).length).toBeGreaterThan(30); });
});
