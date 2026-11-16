/* The one glossary of the step screens (design v3, 16 Nov 2026: design/LAYMAN_DESIGN_V3_2026-11-16.md section 5).
   Left: the workshop word. Right: what a step screen says. Every label on a step screen comes from here or from plain() below,
   and words.test.ts fails when a step screen's rendered text carries a workshop word from the left column.
   The per-₹1 figure is allowed only inside a "the maths" expand (marked data-maths); the test skips that expand. */

/** design section 5, exactly: workshop word -> on the screen */
export const GLOSSARY: readonly (readonly [workshop: string, screen: string])[] = [
  ["playbook", "kind of setup"],
  ["pooled, all markets", "all market conditions together"],
  ["liquid stock", "actively traded stock"],
  ["breadth, % above 50-day", "stocks in an uptrend, out of 100"],
  ["normal day, ADR", "its usual daily move"],
  ["per ₹1 risked, R", "rupees made per Rs 100 risked"],
  ["footprint, accumulation", "signs of steady buying"],
  ["surge (Reactor)", "unusually busy today"],
  ["beats random only", "better than picking at random, but has not made money"],
  ["stop", "exit price if wrong"],
  ["trigger", "buy-above price"],
] as const;

const say = (workshop: string): string => GLOSSARY.find(([w]) => w === workshop)![1];
/** the words a step screen uses, named by their workshop key */
export const W = {
  kind: say("playbook"),                    // "kind of setup"
  kinds: "kinds of setup",
  allMarkets: say("pooled, all markets"),   // "all market conditions together"
  active: say("liquid stock"),              // "actively traded stock"
  uptrend: say("breadth, % above 50-day"),  // "stocks in an uptrend, out of 100"
  usualMove: say("normal day, ADR"),        // "its usual daily move"
  per100: say("per ₹1 risked, R"),          // "rupees made per Rs 100 risked"
  steady: say("footprint, accumulation"),   // "signs of steady buying"
  busy: say("surge (Reactor)"),             // "unusually busy today"
  beats: say("beats random only"),          // "better than picking at random, but has not made money"
  exitPrice: say("stop"),                   // "exit price if wrong"
  buyAbove: say("trigger"),                 // "buy-above price"
} as const;

/** market state word (design section 4, step 1): rising = Helping, choppy = Mixed, falling = Hurting */
export const MARKET_WORD: Record<string, "Helping" | "Mixed" | "Hurting"> = { rising: "Helping", choppy: "Mixed", falling: "Hurting" };
export const marketWord = (state: string | undefined | null) => (state ? MARKET_WORD[state] ?? "Mixed" : "Mixed");

/** engine phrases -> step-screen words (used on the payload's own sentences, e.g. a row's `why`) */
const REPLACE: [RegExp, string][] = [
  [/\bnormal days?\b/gi, "usual daily moves"],
  [/\bnormal volume\b/gi, "usual volume"],
  [/\bplaybooks?\b/gi, "kind of setup"],
  [/\bpooled, all (?:states|markets)\b/gi, "all market conditions together"],
  [/\bliquid stocks?\b/gi, "actively traded stocks"],
  [/\bbreadth\b/gi, "stocks in an uptrend"],
  [/\bfootprint\b/gi, "signs of steady buying"],
  [/\baccumulation\b/gi, "steady buying"],
  [/\bbeats (?:a )?random(?: stock)?(?: only)?\b/gi, "better than picking at random"],
  [/\bstrength rank\b/gi, "strength"],
  [/(\d+)-session\b/g, "$1-day"],
  [/\bsessions?\b/g, "trading days"],
  [/\btrigger\b/gi, "buy-above price"],
];
export function plain(s: string): string { let o = s; for (const [re, to] of REPLACE) o = o.replace(re, to); return o; }

/** the workshop words a step screen must never show (left column of section 5, as the task brief lists them) */
export const WORKSHOP: readonly [name: string, re: RegExp][] = [
  ["playbook", /\bplaybooks?\b/i],
  ["pooled", /\bpooled\b/i],
  ["liquid", /\bliquid\b/i],
  ["breadth", /\bbreadth\b/i],
  ["per ₹1 risked", /per\s*(?:₹|Rs\.?\s*)1\s+risked/i],
  [" R ", /(^|[\s(])[+−-]?\d*\.?\d*R(?=[\s).,;]|$)|\sR\s/],
  ["footprint", /\bfootprint\b/i],
  ["surge", /\bsurg(?:e|es|ing)\b/i],
  ["trigger", /\btriggers?\b/i],
  ["beats random only", /beats random only/i],
];
/** the workshop words found in a text (empty = clean) */
export function workshopIn(text: string): string[] { return WORKSHOP.filter(([, re]) => re.test(text)).map(([n]) => n); }

/** "visible words" for the text budget: whitespace tokens that hold a letter (a bare number or ₹ amount is not a word) */
export const wordCount = (s: string) => s.split(/\s+/).filter((t) => /[A-Za-z]/.test(t)).length;
