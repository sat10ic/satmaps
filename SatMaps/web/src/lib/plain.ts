import { sizeWords, type BrakeLike } from "./regimeSay";

function at(obj: unknown, ...path: string[]): unknown {
  let cur=obj;
  for(const key of path) {
    if(!cur || typeof cur !== "object" || Array.isArray(cur)) return undefined;
    cur=(cur as Record<string,unknown>)[key];
  }
  return cur;
}

/** Display contracts, not trading-engine gates. One source for all four screens. */
export const DEFINITIONS = { breadthUniverse: 785, breadthWindow: "today, above the 50-day average", ultra: 10, tight: 15, coiled: 25, strong: 75, tightestStrength: 85, minimumCount: 5, cluster: 2, volumeSurge: 5 } as const;
export function breadthWord(pct: number | null | undefined): string | null {
  if (pct == null || !Number.isFinite(pct)) return null;
  const n = Math.round(pct);
  return n < 40 ? "weak" : n > 60 ? "strong" : "mixed";
}
export const breadthSentence = (pct: number | null | undefined): string => breadthWord(pct) == null ? "Breadth not read" : `${Math.round(pct!)} of every 100 stocks are above their 50-day average today: ${breadthWord(pct)}`;
export function tightBand(v: number | null | undefined): "ULTRA" | "TIGHT" | "NEAR" | "LOOSE" | null {
  return v == null || !Number.isFinite(v) ? null : v <= DEFINITIONS.ultra ? "ULTRA" : v <= DEFINITIONS.tight ? "TIGHT" : v <= DEFINITIONS.coiled ? "NEAR" : "LOOSE";
}
export const isTight = (v: number | null | undefined) => v != null && Number.isFinite(v) && v <= DEFINITIONS.tight;
export const isCoiled = (v: number | null | undefined) => v != null && Number.isFinite(v) && v <= DEFINITIONS.coiled;
export const isTightest = (v: number | null | undefined, rs: number | null | undefined) => isTight(v) && rs != null && Number.isFinite(rs) && rs >= DEFINITIONS.tightestStrength;
export const roseToday = (adv: number, dec: number): number | null => adv + dec > 0 ? Math.round(100 * adv / (adv + dec)) : null;
export const unusualBuying = (tier: string) => tier === "PRESENT" || tier === "IGNITED";
export function callWords(act: boolean, ready = false, avoid = false): string { return avoid ? "AVOID" : act ? "BUY" : ready ? "READY, UNTESTED" : "WATCH"; }
export const readyUntested = (lifecycle: string | null | undefined, maturity: string | null | undefined, stale = false): boolean => !stale && (lifecycle === "ARMED" || lifecycle === "TRIGGER_READY") && (maturity === "UNTESTED" || maturity === "EXPERIMENTAL");
export const PHASE_WORDS: Record<string,string> = { FLUSH: "washout", BOUNCE: "bounce", FAILED_RALLY: "failed rally", ROTATION: "rotation", TREND: "trend" };
const explainers: Record<string,string> = {
  mood: "Market mood: sunny (expanding), bumpy (choppy), stormy (washout).",
  graded: "A 0-to-100 report card, not a pass/fail checklist: a stock that scores 89.9 is not thrown out because a rule said 90.",
  engines: "Four specialist coaches: Manas runs the 15-minute morning and evening routine; Umang hunts big news catalysts and checks market health; Sakata & Dalton read the multi-day buyer/seller tug-of-war; Chhirag maps new listings and early low-risk entries inside calm pockets.",
  presence: "Following the footprints of market elephants: shares actually taken home (delivery), huge shopping carts (ticket size), and the average price big buyers paid over six months (so you buy near their cost).",
  sensors: "Kalman = a smart trend line that resets after big news gaps; Hurst = are trends sticking or snapping back; PCA = are all stocks falling together in herd panic; GARCH = are daily swings calming like a coiling spring.",
  sizing: "Never going broke while pressing winners: size shrinks in a cold streak, grows from profits, never more than a quarter of the account in one stock, a server-side stop so a freak gap never ruins the year.",
  reg30: "A night-shift PDF intern that reads exchange notices from small companies nobody covers and flags order wins big against yearly sales.",
  tonight: "Unusual buying = big buyers present or buyers plus price moving; flags are ten signs against a stock’s own normal today. Half size = half the normal amount for the cause shown; strike day = the market is pushing. Lanes = setup families; evidence = the study; works = passed in that mood; being tested = no proven entry; not working = the test lost money. Moved big = 1.5 normal daily ranges; catalyst = results news; results ahead counts trading sessions; trades today = count / daily cap; F&O ban = exchange restrictions on new derivative positions.",
  market: "Trend = market direction; washout = a sharp market fall; nerves = daily swings versus their own year (calm below 33, high above 67, normal between). Breadth = share of the 785-name list above its 50-day average today. Foreign index bets = long contracts ÷ long plus short contracts; cash buying is a separate reading.",
  command: "Unusual buying = big buyers present or buyers plus price moving. Big buyers = delivery and large tickets above the stock’s own normal today. Beats N in 100 = stronger than N of 100 stocks over 3 months; strong = 75+. Support = price floors; one risk up = entry plus the entry-to-stop distance. Quiet = no unusual signs. Late lift = buying near the close. Other setups = forming patterns. 4+ signs on = lit names today.",
  flow: "Coiling = daily range has shrunk (tightness score 25 or less) · tight = 15 or less · strong = stronger than 75 of 100 stocks over 3 months · tightest zone = tight and 85+. Ultra tight = 10 or less; edge case = tight and 75+; ring = tightest zone. Shape describes the base; pivot = reference price at the base high. Hatched blocks: n too small (fewer than 5 names), unranked.",
};
export function explainer(term: string): string {
  const aliases:Record<string,string>={"market mood":"mood","graded score":"graded","four engines":"engines",kalman:"sensors",hurst:"sensors",pca:"sensors",garch:"sensors","reg 30":"reg30","reg 30 reader":"reg30"};
  const key=term.toLowerCase();
  return explainers[aliases[key] ?? key] ?? "";
}
export function moodLabel(state: string | null | undefined): string {
  const key = (state ?? "").toUpperCase();
  return ({ EXPANDING: "Mood: sunny (expanding)", CHOPPY: "Mood: bumpy (choppy)", CHOP: "Mood: bumpy (choppy)", FLUSH: "Mood: stormy (washout)" } as Record<string,string>)[key] ?? "Mood: not read";
}

const verdicts: Record<string, string> = {
  PROVEN: "Proven", SUPPORTED: "Proven", "PROMISING-IN-STATE": "Working so far",
  "WEAK-IN-STATE": "Not enough proof yet", UNPROVEN: "Not enough proof yet", "INSUFFICIENT-N": "Not enough proof yet",
  CONTRADICTED: "Not working now", "ATTENTION-ONLY": "Watch only", "WATCH LIST": "Watch only", "NOT YET PROVEN": "Watch only",
  UNDER_TEST: "Being tested", UNTESTED: "Being tested", "STUDIED NOT LIVE": "Being tested", "STUDIED, NOT LIVE": "Being tested", EXPERIMENTAL: "Being tested",
};
export function verdictWord(term: string | null | undefined, stateUsed?: string | null): string {
  const key = (term ?? "").trim().toUpperCase();
  const state = (stateUsed ?? /\b(CHOPPY|CHOP|EXPANDING|TRENDING|FLUSH|RECOVERING|RECOVERY|POOLED|ALL MOODS)\b/i.exec(term ?? "")?.[1] ?? "").toUpperCase();
  if (/POOLED|ALL.MOODS/.test(state)) return "Tested across all moods";
  const mood = ({ CHOPPY: "choppy", CHOP: "choppy", EXPANDING: "expanding", TRENDING: "trending", FLUSH: "washout", RECOVERY: "recovering", RECOVERING: "recovering" } as Record<string,string>)[state];
  if (mood) {
    if (/CONTRADICTED|FAILED|WEAK-IN-STATE/.test(key)) return `Not working in ${mood} markets`;
    if (/PROVEN|SUPPORTED/.test(key) && !/UNPROVEN/.test(key) || key.startsWith("PROMISING-IN-STATE")) return `Works in ${mood} markets`;
    if (/UNDER_TEST|UNTESTED|STUDIED|EXPERIMENTAL/.test(key)) return `Being tested in ${mood} markets`;
    return `Not enough proof yet (${mood})`;
  }
  if (key.startsWith("FAILED")) return "Failed the test";
  return verdicts[key] ?? "Not enough proof yet";
}
export function moodWord(state: string | null | undefined): string {
  const word = ({ CHOPPY: "choppy, be selective", CHOP: "choppy, be selective", TRENDING: "trending", EXPANDING: "expanding", RECOVERING: "recovering", RECOVERY: "recovering", STRIKE: "strike day: the market is pushing", FLUSH: "washout day" } as Record<string, string>)[(state ?? "").toUpperCase()] ?? (state ?? "not read");
  return `Trend: ${word}`;
}
export function sizeWord(multiplier: number | null | undefined, brake?: BrakeLike | null): string {
  return sizeWords(multiplier, brake).face;
}
const microTells: Record<string, string> = {
  T1: "late lift with real buying", T1_LATE_LIFT_DELIV: "late lift with real buying",
  T2: "absorbed a washout", T2_WASHOUT_ABSORB: "absorbed a washout",
  T3: "quiet coil, big tickets", T3_COIL_TICKETS: "quiet coil, big tickets",
  T4: "block deal today", T4_DEAL_DAY: "block deal today",
  T5: "short covering", T5_SHORT_COVER: "short covering",
  T1B_NAV_FIX_POST_RMS_SWEEP: "quiet recovery after a sweep lower",
};
export function microTellWord(id: string): { body: string; hover: string } {
  return { body: microTells[id] ?? "signal being tested", hover: id };
}
/** Shared selection for the hero and the marked phase, including older regime labels. */
export function marketPhase(ms: unknown, _fallback?: string | null): string | null {
  const value = (key: string) => at(ms, ...key.split("."), "value") ?? at(ms, ...key.split("."));
  const raw = value("phase");
  if (typeof raw !== "string") return null;
  return Object.hasOwn(PHASE_WORDS,raw) ? raw : null;
}
const vocabulary: Record<string, [string, string]> = {
  IGNITED: ["buyers + price moving", "Big buyers are present and price is moving; the IGNITED tier is attention, not an entry signal."],
  PRESENT: ["big buyers present", "The PRESENT tier flags buying above this stock's own normal."],
  BUILDING: ["building", "The BUILDING tier is a weaker buying signal."],
  SELLING: ["selling (avoid)", "Unusual selling or a distribution footprint; avoid for now."],
  DISTRIBUTION: ["big holders selling", "DISTRIBUTION is the footprint classification, not a buy signal."],
  "+1R": ["one risk up", "One risk is the entry price minus the stop price; +1R is that distance above entry."],
  RECLAIMED: ["recovered the buy level", "RECLAIMED: today's bar recovered the trigger level."],
  WAIT_RECLAIM: ["waiting to recover the buy level", "WAIT_RECLAIM: no reclaim bar yet; wait for a close above the trigger."],
  "timeStopAboveSupply": ["Day-3 hurdle is above sellers", "The day-3 +0.5R hurdle lies above the first supply level."],
  "RESULTS_AHEAD": ["results ahead", "The event guard counts trading sessions, not calendar days."],
  "JUST_REPORTED": ["results just out", "Results have just been reported; inspect the entry guard and catalyst window."],
  "FII index-futures long share": ["foreign index bets", "Long contracts divided by long plus short contracts; not cash ownership."],
  "bottom decile": ["lowest tenth of history", "At or below the expanding tenth-percentile threshold, using history available that session."],
  "cap spread": ["big vs small companies", "Nifty 50 return minus Nifty Smallcap 250 return over 20 trading sessions."],
  "block turnover tier": ["block buying by daily trading size", "Fund and insurer block net by daily traded-value tier, not company market capitalisation."],
  "stop_trust": ["how reliable stops are today", "Stop-trust research reading; never inferred from Hurst or co-movement."],
  "INDIA VIX": ["market nerves", "India VIX versus its own last 252 sessions; display zones are descriptive, never sizing rules."],
  "ARMED · UNTESTED": ["Ready, untested", "Gates passed; the setup has not been tested."],
  "STAND ASIDE": ["Stand aside", "Wait; the setup does not permit a new entry."],
  "PILOT 0.25×": ["Small test size", "A quarter of normal size, because it is still being tested."],
  ADR: ["a normal day's move", "ADR = average daily range over 20 sessions."],
  R: ["per ₹1 risked", "R = profit divided by the risk taken at entry."],
  "mean R": ["per ₹1 risked", "R = profit divided by the risk taken at entry; mean is the average across trades."],
  "95% CI": ["likely range", "95% of resamples fall inside this band."],
  "bootstrap CI": ["likely range", "95% of resamples fall inside this band."],
  "CI-low": ["lower end of the likely range", "Lower confidence bound."],
  "HAC t": ["strength of proof", "HAC t statistic; weak, moderate or strong depends on the study."],
  "BH q": ["strength of proof", "Multiple-test adjusted q value."], FDR: ["strength of proof", "False discovery rate."],
  D1: ["next day", "1 trading session"], D5: ["1 week", "5 trading sessions"], D20: ["1 month", "20 trading sessions"], D60: ["3 months", "60 trading sessions"],
  router: ["market mood", "Engine state id"], "router state": ["market mood", "Engine state id"], chop: ["choppy", "CHOPPY engine state"], CHOPPY: ["choppy", "CHOPPY engine state"], TRENDING: ["trending", "TRENDING engine state"],
  "W3 index": ["", "Retired model; retained for inspection."], "legacy dip-buy model": ["", "Retired model; retained for inspection."], V1: ["", "Retired model; retained for inspection."],
  "PCA absorption": ["how much stocks move together", "Principal component absorption."], "PC1 share": ["how much stocks move together", "PC1 variance share."],
  "GARCH vol": ["how jumpy prices are now", "GARCH conditional volatility."], "realised vol pct": ["how jumpy prices are now", "Realised volatility percentile."],
  DVWAP: ["average price paid", "Delivery-weighted average price."], AVWAP: ["average price paid since the event", "Anchored volume-weighted average price."], VWAP: ["average price paid", "Volume-weighted average price."],
  dvz: ["far more shares changed hands than usual", "Delivery z value."], "delivery z": ["far more shares changed hands than usual", "Delivery z value."], "turnover z": ["far more shares changed hands than usual", "Turnover z value."],
  "RS rank": ["stronger than other stocks", "Relative strength rank; inspect the window."], ER: ["how straight the trend is", "Efficiency ratio."], "efficiency ratio": ["how straight the trend is", "Efficiency ratio."],
  RMV: ["daily swing", "range measure of volatility: 20-day average daily range as % of price."],
  "true RMV": ["tightness score", "Range-contraction score from 0 to 100 on today's true range; 15 or less is tight, 10 or less is ultra."],
  footprint: ["signs of big buyers", "Which signals fired."], presence: ["signs of big buyers", "Which signals fired."], in_play: ["signs of big buyers", "Which signals fired."],
};
export function plain(term: string): { body: string; hover: string } {
  if (verdicts[term] || term.startsWith("FAILED")) return { body: verdictWord(term), hover: `${term}. ${term === "PROVEN" ? "Passed the live test: n ≥ 300 trades, lower confidence bound > 0, last 12 months ≥ 0." : "Inspect the study, sample size and live-test evidence."}` };
  const drift = /PROMISING-IN-STATE \(([+−-]?[\d.]+) ADR vs random at D(\d+) \(n (\d+)\)\) \(chop\)/.exec(term);
  if (drift) return { body: verdictWord(term), hover: `${term}. In choppy markets, names like this moved ${drift[1]} of a normal day more than random picks over ${drift[2]} days, in ${drift[3]} cases. Not yet live-tested.` };
  const contradicted = /CONTRADICTED \(live paper ([−-]?[\d.]+)R over (\d+) trades\)/.exec(term);
  if (contradicted) return { body: "Not working now", hover: `${term}. Last ${contradicted[2]} paper trades averaged ${contradicted[1]} per ₹1 risked. Watch only.` };
  if (/^EXPANDING · bounce · day \d+ after flush$/.test(term)) return { body: stateSentence({ state: "EXPANDING", phase: "BOUNCE", daysSinceFlush: Number(term.match(/day (\d+)/)?.[1]) }), hover: term };
  const breadth = /^(\d+) in 100 rising: (weak|mixed|strong) \(strong is 60\+\)$/.exec(term);
  if (breadth) return { body: breadthSentence(Number(breadth[1])), hover: `${term}. Rounded share of the 785-name list: weak below 40, mixed 40–60 inclusive, strong above 60.` };
  if (/sizes [×x]0\.5/.test(term)) return { body: "Half size today", hover: `${term}. Strike day = the market itself is pushing; today it is not, so size is halved.` };
  const horizon = /^(D1|D5|D20|D60) drift$/.exec(term);
  if (horizon) return { body: vocabulary[horizon[1]!]![0], hover: `${term}: ${vocabulary[horizon[1]!]![1]}` };
  const adr = /^([+−-]?[\d.]+) ADR$/.exec(term);
  if (adr) return { body: `${adr[1]} normal days' moves`, hover: `${term}. ADR = average daily range over 20 sessions.` };
  const risk = /^([−-]?[\d.]+)R$/.exec(term);
  if (risk) return { body: `per ₹1 risked: ${Number(risk[1]!.replace("−", "-")) < 0 ? "lost" : "made"} ₹${risk[1]!.replace(/[−-]/, "")}`, hover: `${term}. R = profit divided by the risk taken at entry.` };
  const v = vocabulary[term];
  if (v) return { body: v[0], hover: `${term}: ${v[1]}` };
  const rs = /^RS (\d+)$/.exec(term); if (rs) return { body: `stronger than ${rs[1]} of 100 stocks over 3 months`, hover: `${term}: RS63 percentile over 3 months.` };
  const n = /^n\s*=?\s*(\d+)$/.exec(term); if (n) return { body: Number(n[1]) === 0 ? "no cases yet" : `${n[1]} cases`, hover: term };
  return { body: term, hover: "" };
}
export function stateSentence(ms: unknown): string {
  const value = (key: string) => at(ms, ...key.split("."), "value") ?? at(ms, ...key.split("."));
  const state = value("router.state") ?? value("state");
  const days = value("days_since_flush") ?? value("daysSinceFlush");
  const phase = marketPhase(ms);
  if (!state) return "Market weather not read tonight.";
  if (phase && PHASE_WORDS[phase]) return `Market phase: ${PHASE_WORDS[phase]}${typeof days === "number" ? ` · day ${days} since the washout` : ""}.`;
  return `Market is ${moodWord(String(state)).replace(/^Trend: /, "")}${typeof days === "number" ? `: ${days} days since the washout` : ""}.`;
}

/** Event windows keep trading-session units explicit; no invented calendar dates. */
export function resultsWord(status: string, sessions?: number | null, catalyst = false): string {
  if (status === "RESULTS_AHEAD") return sessions == null || sessions < 0 ? plain(status).body : sessions === 0 ? "results today" : `results in ${sessions} trading ${sessions === 1 ? "day" : "days"}`;
  if (status === "JUST_REPORTED") return `${plain(status).body}${catalyst ? ": setup window" : ": no fresh entry"}`;
  return "Event risk: don't enter";
}

/* FLOW (coil view) words. Units: flowCohort.rmv is the 20-day average daily range in % ("daily swing");
   today_slice rows[].rmv is a 0-100 range-contraction score ("tightness score", tight at 15 or less, ultra at 10 or less). */
const flowTiers: Record<string, [string, string]> = {
  STRICT_READY: ["READY, UNTESTED", "The published checks pass; this is untested, not an ACT decision."],
  NEAR_MISS_READY: ["WATCH", "One check is near its line, not yet passed."],
  FORMING_WATCH: ["WATCH", "The setup is still forming; watch it, do not act yet."],
  VETOED: ["AVOID", "A safety veto blocks this name for now."],
};
export function flowTierWord(tier: string | null | undefined): { body: string; hover: string } {
  const t = flowTiers[tier ?? ""];
  return t ? { body: t[0], hover: `${tier}. ${t[1]}` } : { body: "–", hover: "No setup tier on this name." };
}
export function strengthWord(rs: number | null | undefined): string {
  if (rs == null || !Number.isFinite(rs)) return "strength not read";
  return `stronger than ${Math.round(rs)} of 100 stocks over 3 months`;
}
export const TIGHTEST_ZONE = { body: "tightest and strongest (strength 85+, tightness score 15 or less)", hover: "Strength percentile 85 or more over 3 months and today's tightness score 15 or less." };
export const BOTH_TIGHT_STRONG = { body: "both tight and strong", hover: "Tight or ultra-tight AND strength percentile 75 or more. Always shown on the list." };

/* IPO words (overhaul 2026-11-08): the IPO specialist's raw verdict code is shown in the hover only. */
const IPO_SPECIALIST: Record<string, [string, string]> = {
  EDGE: ["near a buy point", "The IPO specialist rates it near a buy point and it passes its checks."],
  WAIT: ["wait", "The IPO specialist says wait: a base may still form; no buy yet."],
  WATCH: ["watch", "The IPO specialist says watch it: keep it on the list, no entry yet."],
  "NO EDGE": ["no setup", "The IPO specialist finds no valid setup under the IPO rules."],
  "NOT AN IPO": ["not an IPO", "A relisting, demerger or direct listing: the IPO rules do not apply."],
};
export function ipoSpecialistWord(verdict: string | null | undefined): { body: string; hover: string } {
  const key = (verdict ?? "").trim().toUpperCase();
  const hit = IPO_SPECIALIST[key];
  return hit ? { body: hit[0], hover: `${key}. ${hit[1]}` } : { body: "no read yet", hover: verdict ? `Specialist verdict: ${verdict}` : "No specialist verdict on this listing." };
}
/* The data keeps its shape name ("Bottom carving"); the screen says what it looks like. */
export function shapeWord(shape: string | null | undefined): { body: string; hover: string } {
  if (!shape) return { body: "no base", hover: "No base shape read." };
  if (shape === "Bottom carving") return { body: "a V-shaped bottom (weak)", hover: "Bottom carving: a base more than 35% below its high, drawn as a V-shaped bottom. Never EDGE." };
  return { body: shape, hover: shape };
}

/* SETUPS coaches (polymorphic overhaul, 2026-11-08). One engine = one teacher; the edge line is the v2.6 §2 core edge in plain words. */
export type CoachId = "MANAS" | "UMANG" | "SAKATA" | "CHHIRAG";
export const COACHES: { id: CoachId; name: string; edge: string; teacher: string; types: string[] }[] = [
  { id: "MANAS", name: "Manas", edge: "strong trend leaders pulling back quietly to their 20-day line", teacher: "MANAS", types: ["MA_PULLBACK", "HVC_RECLAIM", "SQUEEZE", "HTF", "BASE_ON_BASE", "D2_CONTINUATION"] },
  { id: "UMANG", name: "Umang", edge: "results jumps and clean bases", teacher: "UMANG", types: ["EP_EVENT", "EP_DELAYED", "EP_AHEAD", "UNVERIFIED", "REACTOR_SURGE"] },
  { id: "SAKATA", name: "Sakata/Homma", edge: "pivots out of long bases, first pullbacks, springs", teacher: "SAKATA_DALTON", types: ["UNDERCUT_RALLY", "MA_RECLAIM", "THREE_BAR_RESET"] },
  { id: "CHHIRAG", name: "Chhirag", edge: "new listings and entries nested inside weekly bases", teacher: "CHHIRAG", types: ["IPO_BREAKOUT", "IPO_SETUP", "AVWAP_PP", "FLAT_BASE_CHEAT", "ACCUM_IN_BASE"] },
];
export function coachOf(setupType: string | null | undefined): CoachId | null {
  return COACHES.find((c) => c.types.includes(setupType ?? ""))?.id ?? null;
}
/* teacher setup ids that the setups.json types already show: not repeated as teacher-only rows. */
export const TEACHER_TYPE: Record<string, string> = {
  MANAS_MA_PULLBACK: "MA_PULLBACK", MANAS_HVC_RECLAIM: "HVC_RECLAIM", MANAS_SQUEEZE: "SQUEEZE", MANAS_HTF: "HTF", MANAS_BASE_ON_BASE: "BASE_ON_BASE", MANAS_D2_CONTINUATION: "D2_CONTINUATION",
  SAKATA_UR_ARCH: "UNDERCUT_RALLY", SAKATA_UNDERCUT_RALLY_TAG: "UNDERCUT_RALLY", SAKATA_MA_RECLAIM_TAG: "MA_RECLAIM", SAKATA_THREE_BAR_RESET_TAG: "THREE_BAR_RESET",
  UMANG_EP_EVENT_TAG: "EP_EVENT", UMANG_EP_DELAYED_TAG: "EP_DELAYED", UMANG_EP_AHEAD_TAG: "EP_AHEAD", UMANG_UNVERIFIED_SURGE: "UNVERIFIED",
  CHHIRAG_IPO_SETUP_TAG: "IPO_SETUP", CHHIRAG_FLAT_BASE_CHEAT_TAG: "FLAT_BASE_CHEAT", CHHIRAG_AVWAP_POCKET_TAG: "AVWAP_PP",
};
/* Plain names for teacher setups that never reached a card (v2.6 delta ledger, 8 Nov). Unknown ids fall back to the id in words. */
export const TEACHER_PLAIN: Record<string, string> = {
  MANAS_SVRO: "settled-volume breakout (end-of-day only)",
  SAKATA_SAN_PO_DELIVERY: "three-day rest after a big up day, buyers holding",
  UMANG_RECURSION: "small pullback inside a fresh rise",
  UMANG_SPURT: "sudden push off a moving-average cluster",
  DALTON_3TO1_EOD: "strong close after a one-sided day (unverified rule)",
  CHHIRAG_MOMENTUM_BURST: "fast run, sell a quarter at 4× the risk",
  MANAS_INSIDE_WEEK_FRIDAY: "Friday close through an inside week's high",
  MANAS_LINEAR_50_PULLBACK: "brief test of the rising 50-session average",
  MANAS_TREND_CONTINUATION: "orderly low-volume reset inside an advance",
  MANAS_QUIET_BASE_BREAKOUT: "quiet shallow base after an advance",
  MANAS_BOTTOM_REVERSAL: "selling dries up, then the first close up",
  UMANG_EP_GAP_VOLUME: "results gap on heavy volume closing near the high",
  UMANG_EP_ARCH: "results day with a strong reaction",
  UMANG_DEP_ARCH: "delayed results drift, breakout taken later",
  UMANG_EP_SPRING_ARCH: "results undercut that recovers",
  UMANG_OVERSOLD_UNDERCUT: "bottom-fishing undercut and engulfing reclaim",
  SAKATA_STAGE2_PIVOT: "stage-2 pivot under the base high",
  SAKATA_CHEAT_PIVOT: "early entry from a tight range inside a base",
  SAKATA_CONTRACTION_PIVOT: "three shallower pullbacks on shrinking volume",
  SAKATA_SHAKEOUT_RECLAIM: "support broken and quickly reclaimed",
  SAKATA_FLAG: "pole, flag and breakout",
  DALTON_ONE_TIMEFRAMING: "higher lows and rising closes",
  SAKATA_OOPS_REVERSAL: "gap below the prior low, same-day reclaim",
  SAKATA_FLUSH_RECLAIM: "flush below a 20-day low, reclaim of the 20-day average",
  CHHIRAG_FIRST_POCKET_PIVOT: "first clean up-day out of tightness, on heavy volume",
  CHHIRAG_CONTINUATION_PIVOT: "brief pullback near the rising 20-session line, then an up day on volume",
};
export function teacherName(id: string): string { return TEACHER_PLAIN[id] ?? id.toLowerCase().replace(/_/g, " "); }

export type SubKind = "base" | "nature" | "readiness" | "presence";
export const SUB_LABEL: Record<SubKind, string> = { base: "base", nature: "mover", readiness: "readiness", presence: "big buyers" };
/** Presence state the payload uses when the stock is not on the presence list at all: a fact about the list, not a measured zero. */
export const ABSENT_PRESENCE = "absent_from_presence_list";
export const NOT_ON_PRESENCE = "not on the presence list";
/** 0-1 sub-score to a word. Null or non-finite = not measured (hatched on the card). */
export function subWord(kind: SubKind, v: number | null | undefined, presenceState?: string | null): string {
  if (kind === "presence" && presenceState === ABSENT_PRESENCE) return NOT_ON_PRESENCE;
  if (v == null || !Number.isFinite(v)) return "not measured";
  const x = Math.max(0, Math.min(1, v));
  if (kind === "base") return x >= 0.67 ? "strong" : x >= 0.34 ? "ok" : "weak";
  if (kind === "nature") return x >= 0.67 ? "clean" : x >= 0.34 ? "mixed" : "choppy";
  if (kind === "readiness") return x >= 0.67 ? "ready" : x >= 0.34 ? "nearly ready" : "not ready yet";
  return x >= 0.67 ? "present" : x > 0 ? "some" : "none";
}
/** One line of words for the desk row: base · mover · readiness · big buyers. */
export function whyLine(g: { base: number | null; nature: number | null; readiness: number | null; presence: number | null; presence_state?: string }): string {
  return `base ${subWord("base", g.base)} · mover ${subWord("nature", g.nature)} · ${subWord("readiness", g.readiness)} · big buyers: ${subWord("presence", g.presence, g.presence_state)}`;
}
export const WEAK_SUB_WORDS = ["weak", "choppy", "not ready yet", "none", NOT_ON_PRESENCE] as const;
export const isWeakSub = (word: string) => (WEAK_SUB_WORDS as readonly string[]).includes(word);
/** Plain sentence for the trigger outcome funnel; every number carries its window. */
export function triggerSentence(n: number | null | undefined, up1: number | null | undefined, stopped: number | null | undefined, sessions: number | null | undefined): string {
  if (!n) return "No resolved triggers in the recent window yet.";
  if (up1 == null || stopped == null) return `Of the last ${n} triggers, outcomes not read yet.`;
  const win = sessions ? `over ${sessions} sessions` : "in the recent window";
  return `Of the last ${n} triggers ${win}, ${Math.round((100 * up1) / n)} in 100 went up one risk-unit or more and ${Math.round((100 * stopped) / n)} in 100 hit their stop.`;
}
export function rankBasisWords(graded: boolean): string { return graded ? "ranked by graded score" : "ranked by the older rules (graded score shadow)"; }
export function deskHeadline(ready: number, onDesk: number, allUntested: boolean): string {
  return `${ready} setups are ready tonight; ${onDesk} are on the desk. ${allUntested ? "All are being tested, none proven." : "Some have a proven edge; each coach shows its own verdict."}`;
}
/** A coach's header word: the best measured cell in the router state the payload used; no measured cell = not enough proof. */
export function coachVerdict(rows: { status?: string | null; state_used?: string | null }[]): string {
  const measured = rows.filter((r) => r.status === "MEASURED");
  const count = `${measured.length} of ${rows.length} types measured`;
  if (!measured.length) return `Not enough proof in any mood yet (${count})`;
  return `${verdictWord("UNDER_TEST", measured[0]!.state_used ?? "pooled")} (${count})`;
}
export const SETUPS_EXPLAIN = "ready = at trigger, liquid, sane stop · report card = 0–100 shape score · coach = one of four specialists";
export const SETUPS_HOW_TO_BUY_NOTE = "Trigger = the buy level; wrong below = the stop; first sell point = the first target from the plan.";

/* TODAY (UX overhaul 8 Nov): legacy Edge-engine verdict codes as plain words. The raw code stays in the hover. Context only, never eligibility. */
const EDGE_VERDICT_WORDS: Record<string, string> = { EDGE: "likes it", NARROW: "narrow", WAIT: "wait", CHECK: "check", "NO EDGE": "no edge", THIN: "thin trading" };
export function edgeVerdictWord(code: string | null | undefined): { body: string; hover: string } {
  const key = (code ?? "").trim().toUpperCase();
  const word = EDGE_VERDICT_WORDS[key];
  return word ? { body: word, hover: `Edge engine verdict ${key}: legacy context, not shared stock eligibility.` } : { body: "", hover: "" };
}

/* MAP vocabulary (UX overhaul brief 6, 8 Nov). Legend and tile words are plain; the raw engine code stays in the hover (title). */
const MAP_EDGE_WORDS: Record<string, string> = { EDGE: "edge engine likes", WAIT: "wait", WATCH: "watch", CHECK: "check", "NO EDGE": "no edge", THIN: "thin trading", NARROW: "narrow" };
export function mapEdgeWord(code: string | null | undefined): { body: string; hover: string } {
  const key = (code ?? "").trim().toUpperCase();
  const word = MAP_EDGE_WORDS[key];
  return word ? { body: word, hover: `Edge engine verdict ${key}.` } : { body: "", hover: "" };
}
/* Unusual activity (the Reactor score) as the four legend chips, in words. */
export const MAP_REACTOR_CHIPS: [string, string][] = [["none", "none"], ["some", "some"], ["20%+ surging", "20%+ surging"], ["40%+ surging", "40%+ surging"]];

export interface MapBlock { label: string; ret: number | null; v: number }
/* Hero for MAP: the two largest-by-money blocks that rose and the two that fell, named in words. */
export function mapHeroSentence(blocks: MapBlock[], windowWords: string): { text: string; title: string } {
  const pick = (up: boolean) => blocks
    .filter((b) => b.ret != null && (up ? b.ret > 0 : b.ret < 0))
    .sort((a, b) => b.v - a.v).slice(0, 2);
  const ups = pick(true), downs = pick(false);
  const join = (xs: MapBlock[]) => xs.map((x) => x.label).join(" and ");
  if (!ups.length && !downs.length) return { text: "No group has a return for this window yet.", title: "No block has a money-weighted return for this window." };
  const title = [...ups, ...downs].map((b) => `${b.label} ${b.ret! > 0 ? "+" : ""}${b.ret!.toFixed(1)}% (${Math.round(b.v)} Cr traded a day)`).join("; ") + ". Ranked by money traded; returns are money-weighted.";
  if (ups.length && downs.length) return { text: `Money went to ${join(ups)} ${windowWords}; ${join(downs)} lost.`, title };
  if (ups.length) return { text: `Money went to ${join(ups)} ${windowWords}; nothing lost.`, title };
  return { text: `Nothing gained ${windowWords}; ${join(downs)} lost.`, title };
}

/* RADAR (UX brief 7, 8 Nov): the screen's status word, the lens tip (count from data), theme-tell badge words and RRG quadrant words. Raw codes stay in the hover. */
export function radarStatusWord(): { body: string; hover: string } {
  return { body: "Watch only (being tested)", hover: "Cluster radar is a watch tool, not a buy signal. Its evidence and maturity status stay in LAB." };
}
export function radarLensTip(subCount?: number | null): string {
  return subCount != null ? `The ${subCount} ranked sub-industries (5+ liquid stocks)` : "The ranked sub-industries (5+ liquid stocks)";
}
const THEME_BADGE_WORDS: Record<string, string> = { ROLLING: "Rolling over", TRENDING: "Trending", SILENT: "Quietly bought", EARLY: "Warming up early", FADE: "Fades on breakouts" };
export function themeBadgeWord(key: string): { body: string; hover: string } {
  const word = THEME_BADGE_WORDS[key];
  return word ? { body: word, hover: `Theme tell ${key}: a watch signal, never a buy signal.` } : { body: "", hover: "" };
}
const RRG_QUADRANT_WORDS: Record<string, string> = { LEADING: "leading", WEAKENING: "weakening", LAGGING: "lagging", IMPROVING: "improving" };
export function rrgQuadrantWord(quadrant: string): string {
  return RRG_QUADRANT_WORDS[quadrant.trim().toUpperCase()] ?? quadrant.trim().toLowerCase();
}

/* RADAR (UX brief 7): theme-tell reason labels from the data, in plain words: "60d" becomes "60 sessions", "ADR" becomes "normal days' moves". */
export function themeLabelPlain(label: string): string {
  return label.replace(/(\d+(?:\.\d+)?)\s*ADR\b/g, "$1 normal days' moves").replace(/\b(\d+)d\b/g, "$1 sessions");
}
/* STOCK CARD (UX stock-card brief, 8 Nov): one verdict word for a SETUPS desk row AND the stock card it opens. The card never recomputes it. */
export function moodPlace(state: string | null | undefined): string {
  const key = (state ?? "").toUpperCase();
  return ({ CHOPPY: "a bumpy market", CHOP: "a bumpy market", BUMPY: "a bumpy market", SUNNY: "a sunny market", STORMY: "a stormy market", EXPANDING: "a sunny market", FLUSH: "a stormy market", RECOVERING: "a recovering market", RECOVERY: "a recovering market", TRENDING: "a trending market" } as Record<string, string>)[key] ?? "a market not read yet";
}
export function deskVerdictWord(tier: string | null | undefined, trend: string | null | undefined): string {
  return `${tier === "STRICT_READY" ? "Ready" : "Watch"} in ${moodPlace(trend)}`;
}
/* The old five-signal edge score: named by what it is, shown once as a secondary line, never as the verdict. */
export function oldEdgeScoreLine(passes: number | null | undefined, total = 5): string {
  return `Older edge score (momentum, accumulation, catalyst, …): ${passes ?? "–"} of ${total} — being retired`;
}

/* ---------- MARKET v2 (overhaul v2, 8 Nov 2026): appended, no existing export changed ---------- */
/** Face label for one of the nine readings (stateVector keys); avoids vocabulary terms that need their own explainer. */
export const MARKET_GAUGE_LABEL: Record<string, string> = {
  vix: "Nerves", "breadth.pct_above_20d": "Above 20-day", "breadth.pct_above_50d": "Above 50-day", "breadth.pct_above_200d": "Above 200-day",
  dispersion: "Spread of moves", corr: "Moving together", thrust: "Strong buying day", fii: "Foreign cash", hurst: "Moves sticking",
};
/** One word per reading versus its own normal: thirds of the band, with the reading's own words where thirds do not apply. */
export function marketGaugeWord(k: string, pct: number | null | undefined, value?: number | string | null): string {
  if (pct == null) return "not read yet";
  if (k === "fii") return pct > 50 ? "buying" : "selling";
  if (k === "thrust") return pct === 100 ? "yes" : "no";
  if (k === "hurst") { const h = Number(value); return !Number.isFinite(h) || h.toFixed(2) === "0.50" ? "near random" : h < 0.5 ? "snapping back" : "sticking"; }
  if (pct < 33) return k === "vix" ? "calm" : "low";
  if (pct > 67) return "high";
  return "normal";
}
/** Herd reading from the absorption tercile label (low / mid / high). */
export function herdWord(tercile: string | null | undefined): string {
  return ({ low: "on their own", mid: "normal", high: "moving as a herd" } as Record<string, string>)[(tercile ?? "").toLowerCase()] ?? "not read yet";
}
/** Chance a market state still holds after h sessions, in words. */
export function holdOddsWord(p: number | null | undefined): string {
  if (p == null || !Number.isFinite(p)) return "not computed yet";
  if (p <= 0) return "never in history";
  return `about 1 in ${Math.max(1, Math.round(1 / p))}`;
}
export const MARKET_V2_EXPLAIN = "Nerves = India VIX against its own year · above 50-day (breadth) = share of the 785 liquid names above their 50-day average.";
/** MARKET v2 repair (9 Nov): the same line with the name count read from the payload (market_state.breadth.universe.value), not the constant above. */
export function marketV2Explain(universeN: number | null | undefined): string {
  const n = typeof universeN === "number" && Number.isFinite(universeN) ? `${Math.round(universeN)} ` : "";
  return `Nerves = India VIX against its own year · above 50-day (breadth) = share of the ${n}liquid names above their 50-day average.`;
}
/* TONIGHT v2 (8 Nov 2026): the verdict word in the plain mood register (sunny / bumpy / stormy), with the minimum count.
   n below 20 always reads "Not enough proof yet in <mood> markets", whatever the study word says. */
export function moodVerdictWord(evidenceWord: string | null | undefined, mood: "sunny" | "bumpy" | "stormy" | string | null | undefined, n?: number | null): string {
  const m = mood && /^(sunny|bumpy|stormy)$/.test(mood) ? mood : null;
  const where = m ? ` in ${m} markets` : "";
  const key = (evidenceWord ?? "").trim().toUpperCase();
  if (n != null && n < 20) return `Not enough proof yet${where}`;
  if (/CONTRADICTED|FAILED|WEAK-IN-STATE/.test(key)) return `Not working${where}`;
  if (key.startsWith("PROMISING-IN-STATE") || (/PROVEN|SUPPORTED/.test(key) && !/UNPROVEN/.test(key))) return `Works${where}`;
  if (/UNDER_TEST|UNTESTED|STUDIED|EXPERIMENTAL/.test(key)) return `Being tested${where}`;
  if (/ATTENTION-ONLY|WATCH LIST|NOT YET PROVEN/.test(key)) return `Watch only${where}`;
  return `Not enough proof yet${where}`;
}
/* TONIGHT v2 explainer line: three terms, one line. */
export const TONIGHT_V2_EXPLAIN = "Unusual buying = big buyers above own normal · half size = half the usual amount · being tested = unproven";
/* COMMAND v2 (8 Nov 2026): three terms, one line; the hero sentence and the once-only watch rule. */
export const COMMAND_V2_EXPLAIN = "Big buyers = delivery and order size far above the stock's own 20-session normal · cost = their six-month average price · other setups = patterns still forming";
export const COMMAND_V2_WATCH = "Big buyers are a watch signal, never an entry on their own";
export function commandV2Hero(n: number, scored: number, onReady: number): string {
  if (n === 0) return "No stock had big buyers today.";
  const who = `${n} ${n === 1 ? "name" : "names"} had big buyers today`;
  const card = scored === 0 ? "none has a report card" : `${scored} ${scored === 1 ? "has" : "have"} a report card`;
  const ready = onReady === 0 ? "none is on the ready list" : `${onReady} ${onReady === 1 ? "is" : "are"} on the ready list`;
  return `${who}; ${card}, ${ready}.`;
}
/* TODAY v2 (8 Nov 2026): three terms, one line; the list-state tag; the answer headline carrying the mood. */
export const TODAY_V2_EXPLAIN = "Money-weighted = stocks count by money traded (max 25%) · volume surge = volume far above its own usual · ▲ inflow = rank rising since 3 months";
export const TODAY_V2_STATE_TAG = "all states (no per-mood data yet)";
export function todayV2Headline(kind: string | null, mood: string | null | undefined, rose: number, of: number, win: string, leader: string | null): string {
  const m = mood && /^(sunny|bumpy|stormy)$/.test(mood) ? ` in a ${mood} market` : "";
  if (!kind || of <= 0) return leader ? `${leader} led ${win}.` : "No theme data yet.";
  const head = `${kind}${m}: ${rose} of ${of} themes rose ${win}.`;
  return leader ? `${head} ${leader} led.` : head;
}
/* MAP v2 (8 Nov 2026): three terms, one line; the lead word for a group from its 20- and 5-session return vs the Nifty 500; phase words in plain case. */
export const MAP_V2_EXPLAIN = "Money-weighted = bigger trades count more · vs Nifty 500 = return minus the index · phase = where a group is in its 3-month trend";
export function mapLeadWord(rel20: number | null | undefined, rel5: number | null | undefined): string {
  if (rel20 == null || rel5 == null || !Number.isFinite(rel20) || !Number.isFinite(rel5)) return "not read";
  if (rel20 > 0) return rel5 > 0 ? "still leading" : "leading, fading";
  return rel5 > 0 ? "new: turning up" : "still lagging";
}
const MAP_PHASE_WORDS: Record<string, string> = { "POWERING UP": "powering up", "TURNING UP": "turning up", "COOLING OFF": "cooling off", "FALLING BACK": "falling back" };
export function mapPhaseWord(ph: string | null | undefined): string { return ph ? MAP_PHASE_WORDS[ph] ?? ph.toLowerCase() : "no phase"; }
export function mapEdgeStatus(likes: number | null, watch: number | null): string {
  if (likes == null) return "edge engine not read";
  const ind = (k: number) => `${k} ${k === 1 ? "industry" : "industries"}`;
  return `edge engine likes ${ind(likes)}, watches ${watch ?? 0}`;
}
/* MAP v2 hero: where the money went = the blocks that moved the most money (return × money traded a day), two up and two down.
   v1 `mapHeroSentence` ranked by money traded alone, so a big flat block (+0.1%) out-ranked a smaller block that rose 2%. */
export function mapFlowHero(blocks: MapBlock[], windowWords: string): { text: string; title: string } {
  const flow = (b: MapBlock) => (b.ret ?? 0) * b.v;
  const ups = blocks.filter((b) => b.ret != null && b.ret > 0).sort((a, b) => flow(b) - flow(a)).slice(0, 2);
  const downs = blocks.filter((b) => b.ret != null && b.ret < 0).sort((a, b) => flow(a) - flow(b)).slice(0, 2);
  const join = (xs: MapBlock[]) => xs.map((x) => x.label).join(" and ");
  if (!ups.length && !downs.length) return { text: "No group has a return for this window yet.", title: "No block has a money-weighted return for this window." };
  const title = [...ups, ...downs].map((b) => `${b.label} ${b.ret! > 0 ? "+" : ""}${b.ret!.toFixed(1)}% on ${Math.round(b.v)} Cr a day`).join("; ") + ". Ranked by money moved (return × money traded a day).";
  if (ups.length && downs.length) return { text: `Money went to ${join(ups)} ${windowWords}; ${join(downs)} lost.`, title };
  if (ups.length) return { text: `Money went to ${join(ups)} ${windowWords}; nothing lost.`, title };
  return { text: `Nothing gained ${windowWords}; ${join(downs)} lost.`, title };
}

/* ---------- CARDS v2 (overhaul v2, 8 Nov 2026, Opus): stock card and theme card words. Appended, no existing export changed. ---------- */
/** Exit rule in words from a teacher exit_policy id and its horizon. Only the parts the id names are said; anything else is "not described". */
export function exitRuleWords(policy: string | null | undefined, horizon?: number | null): string {
  const p = (policy ?? "").toUpperCase();
  const after = horizon != null && Number.isFinite(horizon) ? `, or after ${horizon} sessions` : "";
  if (!p) return "Exit rule: not in any payload for this name";
  const ma = p.match(/(?:^|_)E?MA(\d+)(?:_|$)/);
  if (ma && /TRAIL/.test(p)) return `Sell on a close below the ${ma[1]}-day line${after}`;
  return `Exit rule ${policy}: no plain description in any payload${after ? ` (horizon ${horizon} sessions)` : ""}`;
}
/** Big buyers verdict for the stock card: on the presence list only for PRESENT / IGNITED. */
export function bigBuyersLine(tier: string | null | undefined): string {
  const t = (tier ?? "").toUpperCase();
  return t === "PRESENT" || t === "IGNITED" ? `Big buyers: on the list (${t.toLowerCase()})` : "Big buyers: not on the list";
}
/** A z-score against the stock's own normal, in words. */
export function zBandWord(z: number | null | undefined): string {
  if (z == null || !Number.isFinite(z)) return "not measured";
  return z >= 1 ? "above its normal" : z <= -1 ? "below its normal" : "inside its normal";
}
/** Live distance from today's price to the buy point. */
export function buyDistanceWords(px: number | null | undefined, pivot: number | null | undefined): string | null {
  if (px == null || pivot == null || !pivot || !Number.isFinite(px)) return null;
  const d = ((px - pivot) / pivot) * 100;
  if (Math.abs(d) < 0.05) return "at the buy point";
  return `${Math.abs(d).toFixed(1)}% ${d < 0 ? "below" : "above"} the buy point`;
}
/** Group verdict with the mood: "Cooling in a bumpy market". */
export function themeVerdictLine(word: string | null | undefined, mood: string | null | undefined): string {
  return `${word && word.trim() ? word.trim() : "Not read"} in ${moodPlace(mood)}`;
}
/** k of n up, with the window; under 5 members the share is not judged. */
export function shareLine(k: number | null | undefined, n: number | null | undefined, windowWord: string): string {
  if (n == null || !Number.isFinite(n) || n <= 0) return "no members measured";
  if (n < 5) return `n too small (${n})`;
  return `${k ?? 0} of ${n} up ${windowWord}`;
}
export const CARD_HEAT_LEGEND = "Row = member, cell = session (last 20): green rose, rust fell, darker = bigger move";
