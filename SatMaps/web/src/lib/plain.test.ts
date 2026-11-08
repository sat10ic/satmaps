import { describe, expect, it } from "vitest";
import { deskVerdictWord, oldEdgeScoreLine } from "./plain";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { StateCard } from "@/components/StateCard";
import { plain, verdictWord, moodWord, sizeWord, stateSentence, microTellWord, resultsWord, flowTierWord, strengthWord, TIGHTEST_ZONE, BOTH_TIGHT_STRONG, ipoSpecialistWord, shapeWord, edgeVerdictWord, mapEdgeWord, mapHeroSentence, radarStatusWord, radarLensTip, themeBadgeWord, rrgQuadrantWord, themeLabelPlain } from "./plain";

/* UX overhaul 8 Nov (TODAY): legacy edge verdicts as plain words; the raw code stays in the hover. */
describe("edgeVerdictWord (TODAY vocabulary)", () => {
  it("maps each legacy edge verdict to its plain word", () => {
    expect(edgeVerdictWord("EDGE").body).toBe("likes it");
    expect(edgeVerdictWord("NARROW").body).toBe("narrow");
    expect(edgeVerdictWord("WAIT").body).toBe("wait");
    expect(edgeVerdictWord("CHECK").body).toBe("check");
    expect(edgeVerdictWord("NO EDGE").body).toBe("no edge");
    expect(edgeVerdictWord("THIN").body).toBe("thin trading");
  });
  it("keeps the raw code in the hover and returns empty text for unknown codes", () => {
    expect(edgeVerdictWord("NARROW").hover).toContain("NARROW");
    expect(edgeVerdictWord("READY")).toEqual({ body: "", hover: "" });
    expect(edgeVerdictWord(null)).toEqual({ body: "", hover: "" });
  });
});
describe("plain vocabulary", () => {
  const groups: Record<string,string[]> = { "Proven": ["PROVEN","SUPPORTED"], "Working so far": ["PROMISING-IN-STATE"], "Being tested": ["UNDER_TEST","UNTESTED","STUDIED NOT LIVE","STUDIED, NOT LIVE","EXPERIMENTAL"], "Not working now": ["CONTRADICTED"], "Watch only": ["ATTENTION-ONLY","WATCH LIST","NOT YET PROVEN"], "Failed the test": ["FAILED","FAILED · HISTORY STUDY","FAILED · LIVE"], "Not enough proof yet": ["WEAK-IN-STATE","UNPROVEN","INSUFFICIENT-N","unknown"] };
  for (const [expected, terms] of Object.entries(groups)) for (const term of terms) it(term, () => expect(verdictWord(term)).toBe(expected));
  for (const [term,expected] of Object.entries({ CHOPPY: "choppy, be selective", TRENDING: "trending", EXPANDING: "expanding", RECOVERING: "recovering", RECOVERY: "recovering", STRIKE: "strike day: the market is pushing", FLUSH: "washout day" })) it(`mood ${term}`, () => expect(moodWord(term)).toBe(`Trend: ${expected}`));
  for (const [n,expected] of [[1,"Full size tonight"],[.5,"Half size tonight"],[.25,"Quarter size tonight"],[0,"No new buys tonight"]] as const) it(`size ${n}`, () => expect(sizeWord(n)).toMatch(new RegExp(`^${expected}: `)));
  it("missing size is unavailable", () => expect(sizeWord(null)).toBe("Size guidance unavailable"));
  it("unknown stays unchanged", () => expect(plain("unknown term")).toEqual({ body: "unknown term", hover: "" }));
  const words: Record<string,string> = { ADR: "a normal day's move", R: "per ₹1 risked", "95% CI": "likely range", "bootstrap CI": "likely range", "CI-low": "lower end of the likely range", "HAC t": "strength of proof", "BH q": "strength of proof", FDR: "strength of proof", D1:"next day",D5:"1 week",D20:"1 month",D60:"3 months",router:"market mood","router state":"market mood",chop:"choppy",CHOPPY:"choppy",TRENDING:"trending","W3 index":"","legacy dip-buy model":"",V1:"","PCA absorption":"how much stocks move together","PC1 share":"how much stocks move together","GARCH vol":"how jumpy prices are now","realised vol pct":"how jumpy prices are now",DVWAP:"average price paid",AVWAP:"average price paid since the event",VWAP:"average price paid",dvz:"far more shares changed hands than usual","delivery z":"far more shares changed hands than usual","turnover z":"far more shares changed hands than usual","RS rank":"stronger than other stocks",ER:"how straight the trend is","efficiency ratio":"how straight the trend is",footprint:"signs of big buyers",presence:"signs of big buyers",in_play:"signs of big buyers","ARMED · UNTESTED":"Ready, untested","STAND ASIDE":"Stand aside","PILOT 0.25×":"Small test size" };
  for (const [term,body] of Object.entries(words)) it(`word ${term}`, () => { expect(plain(term).body).toBe(body); expect(plain(term).hover).toContain(term); });
  it("full study examples retain their numbers", () => {
    const promising=plain("PROMISING-IN-STATE (+0.68 ADR vs random at D20 (n 183)) (chop)");
    expect(promising.body).toBe("Works in choppy markets"); expect(promising.hover).toContain("183 cases"); expect(promising.hover).toContain("+0.68");
    expect(plain("CONTRADICTED (live paper −0.58R over 40 trades)").body).toBe("Not working now");
    expect(plain("EXPANDING · bounce · day 9 after flush").body).toContain("phase: bounce · day 9 since the washout");
    expect(plain("mean R").body).toBe("per ₹1 risked");
    expect(plain("D20 drift").body).toBe("1 month");
    expect(plain("43 in 100 rising: mixed (strong is 60+)").body).toBe("43 of every 100 stocks are above their 50-day average today: mixed");
    expect(plain("sizes ×0.5: not a strike day").body).toBe("Half size today");
    expect(plain("1.5 ADR").body).toBe("1.5 normal days' moves");
    expect(plain("−0.58R").body).toBe("per ₹1 risked: lost ₹0.58");
  });
  it("rank", () => expect(plain("RS 97").body).toBe("stronger than 97 of 100 stocks over 3 months"));
  it("cases", () => { expect(plain("n 183").body).toBe("183 cases"); expect(plain("n=0").body).toBe("no cases yet"); });
  it("wrapped router state", () => expect(stateSentence({router:{state:{value:"EXPANDING"}},phase:{value:"BOUNCE"},days_since_flush:{value:9}})).toBe("Market phase: bounce · day 9 since the washout."));
  it("regime fallback", () => expect(stateSentence({state:"RECOVERING",daysSinceFlush:2})).toBe("Market is recovering: 2 days since the washout."));
  it("labels the trend separately from the bounce phase", () => {
    expect(moodWord("EXPANDING")).toBe("Trend: expanding");
    expect(moodWord(null)).toBe("Trend: not read");
    expect(moodWord("FUTURE_STATE")).toBe("Trend: FUTURE_STATE");
    expect(stateSentence({state:"CHOPPY"})).toBe("Market is choppy, be selective.");
    expect(stateSentence({state:"EXPANDING",phase:"BOUNCE",daysSinceFlush:9})).toBe("Market phase: bounce · day 9 since the washout.");
  });
  it("missing state", () => expect(stateSentence(null)).toBe("Market weather not read tonight."));
});

describe("hero phase matches the marked phase", () => {
  for (const [phase, word, heroWord] of [["FLUSH", "washout", "washout"], ["BOUNCE", "bounce", "bounce"], ["FAILED_RALLY", "failed rally", "failed rally"], ["ROTATION", "rotation", "rotation"], ["TREND", "trend", "trend"]]) {
    for (const wrapped of [true, false]) it(`${phase}, wrapped=${wrapped}`, () => {
      const ms = { state: "EXPANDING", phase: wrapped ? { value: phase } : phase, daysSinceFlush: 9 };
      const html = renderToStaticMarkup(createElement(StateCard, { pct: 43, sessions: [], phase: null, marketState: ms }));
      const marked = html.match(/<li class="is-now">([\s\S]*?)<\/li>/)?.[1];
      expect(marked).toContain(`${word} ●`);
      expect(stateSentence(ms)).toContain(`Market phase: ${heroWord}`);
    });
  }
});

describe("micro-tell names", () => {
  const names = { T1: "late lift with real buying", T1_LATE_LIFT_DELIV: "late lift with real buying", T2: "absorbed a washout", T2_WASHOUT_ABSORB: "absorbed a washout", T3: "quiet coil, big tickets", T3_COIL_TICKETS: "quiet coil, big tickets", T4: "block deal today", T4_DEAL_DAY: "block deal today", T5: "short covering", T5_SHORT_COVER: "short covering", T1B_NAV_FIX_POST_RMS_SWEEP: "quiet recovery after a sweep lower" };
  for (const [id, body] of Object.entries(names)) it(id, () => expect(microTellWord(id)).toEqual({ body, hover: id }));
  it("unknown id stays in hover only", () => expect(microTellWord("FUTURE_SIGNAL_UNKNOWN")).toEqual({ body: "signal being tested", hover: "FUTURE_SIGNAL_UNKNOWN" }));
});

describe("MARKET vocabulary", () => {
  for(const [term,body] of Object.entries({"FII index-futures long share":"foreign index bets","bottom decile":"lowest tenth of history","cap spread":"big vs small companies","block turnover tier":"block buying by daily trading size","stop_trust":"how reliable stops are today","INDIA VIX":"market nerves"})) {
    it(term, () => { expect(plain(term).body).toBe(body); expect(plain(term).hover).toContain(term); });
  }
});

describe("COMMAND words", () => {
  for (const [term, body] of Object.entries({IGNITED:"buyers + price moving", PRESENT:"big buyers present", BUILDING:"building", SELLING:"selling (avoid)", DISTRIBUTION:"big holders selling", "+1R":"one risk up", RECLAIMED:"recovered the buy level", WAIT_RECLAIM:"waiting to recover the buy level", timeStopAboveSupply:"Day-3 hurdle is above sellers", RESULTS_AHEAD:"results ahead", JUST_REPORTED:"results just out"})) {
    it(term, () => { expect(plain(term).body).toBe(body); expect(plain(term).hover).toContain(term); });
  }
  it("does not invent calendar-day windows", () => {
    expect(resultsWord("RESULTS_AHEAD", 3)).toBe("results in 3 trading days");
    expect(resultsWord("RESULTS_AHEAD", 1)).toBe("results in 1 trading day");
    expect(resultsWord("RESULTS_AHEAD", 0)).toBe("results today");
    expect(resultsWord("RESULTS_AHEAD", null)).toBe("results ahead");
    expect(resultsWord("RESULTS_AHEAD", -1)).toBe("results ahead");
    expect(resultsWord("JUST_REPORTED", 0, true)).toBe("results just out: setup window");
    expect(resultsWord("JUST_REPORTED", -1)).toBe("results just out: no fresh entry");
    expect(resultsWord("unknown")).toBe("Event risk: don't enter");
  });
});

describe("FLOW words", () => {
  it("tier words are plain and keep the id in hover", () => {
    expect(flowTierWord("STRICT_READY").body).toBe("READY, UNTESTED");
    expect(flowTierWord("NEAR_MISS_READY").body).toBe("WATCH");
    expect(flowTierWord("FORMING_WATCH").body).toBe("WATCH");
    expect(flowTierWord("VETOED").body).toBe("AVOID");
    expect(flowTierWord("STRICT_READY").hover).toContain("STRICT_READY");
    expect(flowTierWord(null).body).toBe("–");
  });
  it("strength is read as a rank of 100 stocks", () => {
    expect(strengthWord(85)).toBe("stronger than 85 of 100 stocks over 3 months");
    expect(strengthWord(84.6)).toBe("stronger than 85 of 100 stocks over 3 months");
    expect(strengthWord(null)).toBe("strength not read");
  });
  it("daily swing and tightness score are separate words", () => {
    expect(plain("RMV").body).toBe("daily swing");
    expect(plain("RMV").hover).toContain("20-day average daily range as % of price");
    expect(plain("true RMV").body).toBe("tightness score");
  });
  it("zone and both-tight-and-strong carry their thresholds", () => {
    expect(TIGHTEST_ZONE.body).toContain("strength 85+");
    expect(TIGHTEST_ZONE.body).toContain("tightness score 15 or less");
    expect(BOTH_TIGHT_STRONG.body).toBe("both tight and strong");
  });
});

describe("IPO words", () => {
  it("specialist verdict codes read as plain words; the raw code stays in hover", () => {
    expect(ipoSpecialistWord("EDGE").body).toBe("near a buy point");
    expect(ipoSpecialistWord("WAIT").body).toBe("wait");
    expect(ipoSpecialistWord("WATCH").body).toBe("watch");
    expect(ipoSpecialistWord("NO EDGE").body).toBe("no setup");
    expect(ipoSpecialistWord("NOT AN IPO").body).toBe("not an IPO");
    expect(ipoSpecialistWord("EDGE").hover).toContain("EDGE");
    expect(ipoSpecialistWord(null).body).toBe("no read yet");
  });
  it("bottom carving is drawn as a V-shaped bottom, with the term in hover", () => {
    expect(shapeWord("Bottom carving").body).toBe("a V-shaped bottom (weak)");
    expect(shapeWord("Bottom carving").hover).toContain("Bottom carving");
    expect(shapeWord("Shallow base").body).toBe("Shallow base");
    expect(shapeWord(null).body).toBe("no base");
  });
});

/* UX overhaul brief 6 (MAP): legend words and the hero sentence. */
describe("mapEdgeWord (MAP legend)", () => {
  it("prints plain words and keeps the raw code in the hover", () => {
    expect(mapEdgeWord("EDGE").body).toBe("edge engine likes");
    expect(mapEdgeWord("WAIT").body).toBe("wait");
    expect(mapEdgeWord("WATCH").body).toBe("watch");
    expect(mapEdgeWord("CHECK").body).toBe("check");
    expect(mapEdgeWord("NO EDGE").body).toBe("no edge");
    expect(mapEdgeWord("THIN").body).toBe("thin trading");
    expect(mapEdgeWord("EDGE").hover).toContain("EDGE");
  });
  it("returns empty for an unknown code", () => {
    expect(mapEdgeWord("PROVEN").body).toBe("");
  });
});

describe("mapHeroSentence (MAP hero)", () => {
  const blocks = [
    { label: "Banks", ret: 1.9, v: 900 },
    { label: "Finance", ret: 1.2, v: 500 },
    { label: "Insurance", ret: 0.4, v: 50 },
    { label: "Electrical equipment", ret: -2.2, v: 400 },
    { label: "IT software", ret: -2.4, v: 300 },
  ];
  it("names the two largest rising and falling blocks by money traded", () => {
    const h = mapHeroSentence(blocks, "today");
    expect(h.text).toBe("Money went to Banks and Finance today; Electrical equipment and IT software lost.");
  });
  it("says nothing lost when no block fell", () => {
    expect(mapHeroSentence(blocks.slice(0, 3), "over 1 month").text).toBe("Money went to Banks and Finance over 1 month; nothing lost.");
  });
  it("says nothing gained when no block rose", () => {
    expect(mapHeroSentence(blocks.slice(3), "today").text).toBe("Nothing gained today; Electrical equipment and IT software lost.");
  });
  it("handles no return at all", () => {
    expect(mapHeroSentence([], "today").text).toBe("No group has a return for this window yet.");
  });
});

/* UX overhaul brief 7 (RADAR): plain words for the radar status, lens tip, theme-tell badges and RRG quadrants. */
describe("RADAR vocabulary (plain.ts)", () => {
  it("status word is the watch-only phrase, never a stamp", () => {
    expect(radarStatusWord().body).toBe("Watch only (being tested)");
    expect(radarStatusWord().body).not.toMatch(/PROVEN|UNTESTED/);
  });
  it("lens tip reads the sub-industry count from data, not a constant", () => {
    expect(radarLensTip(72)).toBe("The 72 ranked sub-industries (5+ liquid stocks)");
    expect(radarLensTip(null)).toBe("The ranked sub-industries (5+ liquid stocks)");
    expect(radarLensTip(72)).not.toContain("87");
  });
  it("theme badges are plain words with the raw key in the hover", () => {
    expect(themeBadgeWord("ROLLING").body).toBe("Rolling over");
    expect(themeBadgeWord("SILENT").body).toBe("Quietly bought");
    expect(themeBadgeWord("FADE").body).toBe("Fades on breakouts");
    expect(themeBadgeWord("NOPE")).toEqual({ body: "", hover: "" });
  });
  it("RRG quadrants read as plain words", () => {
    expect(rrgQuadrantWord("LEADING")).toBe("leading");
    expect(rrgQuadrantWord("weakening")).toBe("weakening");
    expect(rrgQuadrantWord("LAGGING")).toBe("lagging");
    expect(rrgQuadrantWord("IMPROVING")).toBe("improving");
  });
});

describe("themeLabelPlain (RADAR reason labels)", () => {
  it("turns day counts and ADR into plain words", () => {
    expect(themeLabelPlain("follow-through 36% vs 61% over 60d")).toBe("follow-through 36% vs 61% over 60 sessions");
    expect(themeLabelPlain("leader ANTELOPUS lagged the market by 1.5 ADR over 3 sessions")).toBe("leader ANTELOPUS lagged the market by 1.5 normal days' moves over 3 sessions");
  });
});
describe("stock card verdict (UX stock-card brief)", () => {
  it("the desk verdict word carries the mood", () => {
    expect(deskVerdictWord("STRICT_READY", "CHOPPY")).toBe("Ready in a bumpy market");
    expect(deskVerdictWord("WATCH", "EXPANDING")).toBe("Watch in a sunny market");
    expect(deskVerdictWord("STRICT_READY", null)).toBe("Ready in a market not read yet");
  });
  it("the old five-signal score is named as older and being retired", () => {
    expect(oldEdgeScoreLine(2)).toBe("Older edge score (momentum, accumulation, catalyst, …): 2 of 5 — being retired");
    expect(oldEdgeScoreLine(null)).toContain("– of 5");
  });
});
describe("MAP v2 words", () => {
  it("lead word reads 20 sessions against the last 5", async () => {
    const { mapLeadWord } = await import("./plain");
    expect(mapLeadWord(4, 1)).toBe("still leading");
    expect(mapLeadWord(4, -1)).toBe("leading, fading");
    expect(mapLeadWord(-2, 0.5)).toBe("new: turning up");
    expect(mapLeadWord(-2, -0.5)).toBe("still lagging");
    expect(mapLeadWord(null, 1)).toBe("not read");
  });
  it("phase words are plain and the edge status names both counts", async () => {
    const { mapPhaseWord, mapEdgeStatus, MAP_V2_EXPLAIN } = await import("./plain");
    expect(mapPhaseWord("COOLING OFF")).toBe("cooling off");
    expect(mapPhaseWord(null)).toBe("no phase");
    expect(mapEdgeStatus(0, 1)).toBe("edge engine likes 0 industries, watches 1");
    expect(mapEdgeStatus(1, 0)).toBe("edge engine likes 1 industry, watches 0");
    expect(mapEdgeStatus(null, null)).toBe("edge engine not read");
    expect(MAP_V2_EXPLAIN.split(" · ")).toHaveLength(3);
  });
  it("hero ranks by money moved, not money traded", async () => {
    const { mapFlowHero } = await import("./plain");
    const h = mapFlowHero([{ label: "Finance", ret: 0.1, v: 9000 }, { label: "Industrial Products", ret: 2, v: 3000 }, { label: "Cement", ret: 1, v: 500 }, { label: "Banks", ret: -0.2, v: 10000 }, { label: "IT", ret: -1, v: 300 }], "today");
    expect(h.text).toBe("Money went to Industrial Products and Finance today; Banks and IT lost.");
    expect(h.title).toContain("Ranked by money moved");
    expect(mapFlowHero([], "today").text).toBe("No group has a return for this window yet.");
  });
});
