// SatMaps glossary: one map from raw code to the plain words a person reads on the face,
// and the hover text behind it. Source: design/UX_SPEC_V2_2026-11-01.md §2.12 (codes),
// §2.8 (decision-record words), §2.3 (ACT gate), §4 (words used on screens).
//
// Rules this file enforces:
// - the face never shows a raw code: scanFace() rejects BANNED_ON_FACE and patterns like "1.86R" or "ER15".
// - an unknown code renders as "[unmapped: CODE]" so a missing word is loud, not silent.
// - hover may show the code name (UX v2 §2.5 L1), so hover text is not scanned.
//
// Assumption: keys for words that have no code in the spec (EP_*, theme states, HOLD/TRIM/EXIT, THIN/FAR,
// CANT_BUY_THIN, breadth.*) are named here by me. Tell me if the real codes differ.

export type Lifecycle = "DISCOVERED" | "FORMING" | "ARMED" | "TRIGGERED" | "INVALIDATED" | "EXPIRED";
export type Maturity = "EXPERIMENTAL" | "HISTORICALLY_STUDIED" | "FORWARD_OBSERVED" | "SUPPORTED" | "CONTRADICTED";

export interface GlossaryEntry {
  /** The words a person reads on the face. Empty when hidden. */
  readonly face: string;
  /** Plain explanation for the L1 hover. May include the code name. */
  readonly hover: string;
  /** true = counted but not shown on the face (UX v2 §2.12 NOISE). */
  readonly hidden?: true;
}

const e = (face: string, hover: string): GlossaryEntry => ({ face, hover });

export const GLOSSARY: Readonly<Record<string, GlossaryEntry>> = {
  // §2.12 vocabulary codes
  STRIKE: e("Bounce window", "Bounce window (code STRIKE, legacy name): the market is bouncing after a sell-off."),
  lp: e("Strong stock that dipped", "Leader pullback (code lp): a strong stock that dipped."),
  FLUSH: e("Sell-off day", "Sell-off day (code FLUSH): the market sold off hard that day."),
  coil3Adr: e("Coiling tight", "Coiling tight (code coil3Adr): the range is at or under 1.1 on coil3Adr."),
  PRESENT: e("Unusual buying", "Presence state PRESENT: unusual buying seen."),
  IGNITED: e("Already jumped", "Presence state IGNITED: the stock has already jumped."),
  BUILDING: e("Quietly building", "Presence state BUILDING: buying is building quietly."),
  NOISE: { face: "", hover: "Presence state NOISE: counted, hidden from the face.", hidden: true },
  "brake.ON": e("Sizes halved: recent dip-buys lost money", "Brake ON (x0.5): sizes halved because recent dip-buys lost money. Code: brake.active."),
  "brake.OFF": e("Sizes normal", "Brake off: sizes normal. Code: brake.active."),
  R: e("× the risk", "R (R-multiple): profit or loss divided by the risk taken. Format numbers with faceR()."),
  ADR: e("a normal day moves", "ADR: average daily range as a percent of price. Format numbers with faceAdr()."),

  // §2.8 lifecycle (LC). Face rule: ARMED = watch with trigger; TRIGGERED = buy word only if ACT (see callWord).
  DISCOVERED: e("Watch", "Lifecycle DISCOVERED: found, not yet forming."),
  FORMING: e("Watch", "Lifecycle FORMING: the setup is taking shape."),
  ARMED: e("Watch · trigger set", "Lifecycle ARMED: a trigger price is set."),
  TRIGGERED: e("Triggered, not proven", "Lifecycle TRIGGERED without the ACT gate: the trigger hit, the edge is not proven."),
  READY_TO_BUY: e("Ready to buy", "Lifecycle TRIGGERED with the ACT gate passed (UX v2 §2.3)."),
  INVALIDATED: e("Avoid for now", "Lifecycle INVALIDATED: the setup broke. Give the reason beside the words."),
  EXPIRED: e("Expired", "Lifecycle EXPIRED: the window passed. Dropped next session."),

  // §2.8 maturity (MT). Halftone unless SUPPORTED (component rule).
  EXPERIMENTAL: e("Not yet proven", "Maturity EXPERIMENTAL: no historical study passed yet."),
  HISTORICALLY_STUDIED: e("Studied, not live", "Maturity HISTORICALLY_STUDIED: studied on past data, not watched live."),
  FORWARD_OBSERVED: e("Watching live", "Maturity FORWARD_OBSERVED: being checked on live days."),
  SUPPORTED: e("Proven", "Maturity SUPPORTED: passed the machine gate (can_act)."),
  CONTRADICTED: e("Failed", "Maturity CONTRADICTED: live results went against it."),

  // §4.1 and §4.2 regime phases
  SELL_OFF: e("Sell-off", "Regime phase SELL_OFF: the market is in a sell-off."),
  BOUNCE: e("Bounce window", "Regime phase BOUNCE: a bounce after a sell-off."),
  RECOVERING: e("Recovering", "Regime phase RECOVERING: breadth is climbing back."),
  NORMAL: e("Normal", "Regime phase NORMAL: no sell-off or bounce in force."),

  // §4.2 and §4.1 breadth words (zones: under 40 weak, over 60 strong). See breadthWord().
  "breadth.weak": e("weak", "Under 40 of 100 stocks rising."),
  "breadth.mixed": e("mixed", "40 to 60 of 100 stocks rising."),
  "breadth.strong": e("strong", "Over 60 of 100 stocks rising."),

  // §4.2 presence state
  DISTRIBUTION: e("Avoid for now: big sellers", "Presence state DISTRIBUTION: large sellers seen."),

  // §4.1 and §4.8 row words (call, risk)
  HOLD: e("Hold", "Holding call: keep the position."),
  TRIM: e("Trim", "Trim call: sell part of the position."),
  EXIT: e("Exit", "Exit call: sell the position."),
  CANT_BUY_THIN: e("Can't buy (thin)", "Capacity veto: the stock trades too thinly to buy a size."),
  THIN: e("thin", "Thin: low traded value per day."),
  FAR: e("far", "Stop far: the stop sits a long way from the price."),

  // §4.7 and §4.11 lanes
  LEADER_PULLBACK: e("Strong stock that dipped", "Lane LEADER_PULLBACK (leader pullback)."),
  EP: e("Results jump", "Lane EP: a jump on results day."),
  EP_BURST: e("Results-day burst", "Results-day burst (EP_BURST): a day-1 burst on results day, a jump to trigger on. Engine classify_day1 emits it after the section 5.2 fix."),
  dEP: e("Delayed results jump", "Archetype dEP: a results jump that was delayed a few sessions before the stock broke out."),
  SNAP: e("Snap-back bounce", "Archetype SNAP (stretch snap-back): a bounce after the stock stretched far below its average."),
  UR_RECLAIM: e("Pullback reclaim", "Archetype U&R (undercut and reclaim): a pullback that dipped under support and reclaimed it."),

  // §4.7 results-day holder states (keys are my names)
  EP_HOLDING: e("Holding", "Results-day jump still holding."),
  EP_PULLED_BACK: e("Pulled back", "Results-day jump pulled back since the jump (spec §4.7)."),
  EP_GAVE_BACK: e("Gave it back", "Results-day jump gave its gain back (spec §4.7)."),

  // §4.3 and §4.4 theme and group states (keys are my names, except EXIT_WATCH which §4.10 names)
  RISING_FAST: e("Rising fast", "Theme new to the top 25 (rising fast, spec §4.3)."),
  STEADY: e("steady", "Theme holding its place."),
  EXIT_WATCH: e("exit watch", "Exit signs on the theme, 3 of 4 or more."),
  ROLLING_OVER: e("rolling over", "Theme losing relative strength."),
  EARLY_ROTATION: e("early rotation", "Theme starting to rotate in."),
  QUIET_BUYING: e("quiet buying", "Group bought together quietly (spec §4.4)."),
};

// Raw codes that must never appear on a face. Exact-token, case-sensitive match.
// "1.86R" is an example; scanFace() also catches any "<n>R" (R-multiples) and "ER<n>".
export const BANNED_ON_FACE: readonly string[] = [
  // §2.12 raw codes
  "STRIKE", "FLUSH", "PRESENT", "IGNITED", "BUILDING", "NOISE", "DISTRIBUTION",
  "coil3Adr", "coil", "lp", "dvz", "volumeZ", "retAdr", "tz", "ls", "LS", "dcr", "rs21", "dEP",
  "ADR", "ER15", "1.86R",
  // decision-record enums (§2.8)
  "DISCOVERED", "FORMING", "ARMED", "TRIGGERED", "INVALIDATED", "EXPIRED",
  "EXPERIMENTAL", "HISTORICALLY_STUDIED", "FORWARD_OBSERVED", "SUPPORTED", "CONTRADICTED",
  // regime, lane and flags
  "SELL_OFF", "BOUNCE", "RECOVERING", "LEADER_PULLBACK", "EXIT_WATCH", "NO_POSITIONS",
  "ACT", "ACT NOW", "ON DESK", "UNTESTED", "UNPROVEN", "PROVISIONAL",
];

const R_MULTIPLE = /(?<![A-Za-z0-9_.])[-−+]?\d+(?:\.\d+)?R(?![A-Za-z0-9_])/g;
const ER_CODE = /(?<![A-Za-z0-9_])ER\d+(?![A-Za-z0-9_])/g;
const COIL_CODE = /(?<![A-Za-z0-9_])coil\d+[A-Za-z]*(?![A-Za-z0-9_])/g;

const escapeRe = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Returns every banned raw code or pattern found in face text. Empty array = clean. */
export function scanFace(text: string): string[] {
  // The coherence brief explicitly permits this complete call; a raw UNTESTED stamp still fails.
  text = text.replace(/READY, UNTESTED/g, "Ready, untested");
  const hits = new Set<string>();
  for (const code of BANNED_ON_FACE) {
    const re = new RegExp(`(?<![A-Za-z0-9_.])${escapeRe(code)}(?![A-Za-z0-9_])`, "g");
    for (const m of text.matchAll(re)) hits.add(m[0]);
  }
  for (const re of [R_MULTIPLE, ER_CODE, COIL_CODE]) {
    for (const m of text.matchAll(re)) hits.add(m[0]);
  }
  return [...hits];
}

const unmapped = (code: string) => `[unmapped: ${code}]`;

/** The face text for a code. Hidden codes return "". Unknown codes return "[unmapped: CODE]". */
export function face(code: string): string {
  if (!Object.hasOwn(GLOSSARY, code)) return unmapped(code);
  const entry = GLOSSARY[code]!;
  return entry.hidden ? "" : entry.face;
}

/** The hover text for a code. Unknown codes return "[unmapped: CODE]". */
export function hover(code: string): string {
  if (!Object.hasOwn(GLOSSARY, code)) return unmapped(code);
  return GLOSSARY[code]!.hover;
}

export function isHidden(code: string): boolean {
  return Object.hasOwn(GLOSSARY, code) && GLOSSARY[code]!.hidden === true;
}

/** UX v2 §2.3 ACT gate. Data blue and the buy word need all four. */
export function isAct(dr: { actionable: boolean; maturity: Maturity | string; lifecycle: Lifecycle | string; stale: boolean }): boolean {
  return dr.actionable === true
    && dr.maturity === "SUPPORTED"
    && (dr.lifecycle === "ARMED" || dr.lifecycle === "TRIGGERED")
    && dr.stale !== true;
}

/** The call word for a lifecycle state. The buy word appears only when act is true (UX v2 §2.8 LC). */
export function callWord(lifecycle: Lifecycle, act: boolean): string {
  if (lifecycle === "TRIGGERED") return face(act ? "READY_TO_BUY" : "TRIGGERED");
  return face(lifecycle);
}

/** Breadth words by zone: under 40 weak, over 60 strong, between mixed. Null when not a finite number (show E1). */
export function breadthWord(pct: number | null | undefined): string | null {
  return plainBreadthWord(pct);
}

/** "1.86" -> "1.9× the risk". Minus sign is U+2212. */
export function faceR(multiple: number): string {
  if (!Number.isFinite(multiple)) return "× the risk: not read";
  return `${multiple.toFixed(1).replace("-", "−")}× the risk`;
}

/** 4.8 -> "a normal day moves 4.8%". */
export function faceAdr(pct: number): string {
  if (!Number.isFinite(pct)) return "a normal day: not read";
  return `a normal day moves ${pct.toFixed(1)}%`;
}
import { breadthWord as plainBreadthWord } from "./plain";
