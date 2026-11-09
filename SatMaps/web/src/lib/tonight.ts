/* TONIGHT (UX v2 section 4.1): the pure parts. Step order and navigation, the answer sentences, row models, the finished-evenings strip.
   Everything on the face is built from glossary words (face()/callWord()); codes only go into `hover`, which is an attribute and never face text.
   Interim sources (DR not built for a field): presence.json rows[].entry/stop for levels, setups.json regime.breadthPct, snipe_ledger_summary.json brake. */
import { attLevel, capLevel3, staleOverride, type AttLevel } from "./attention";
import { breadthWord, callWord, face, hover, isAct } from "./glossary";
import { sizeWords } from "./regimeSay";
import { microTellWord as plainMicroTell, callWords, readyUntested } from "./plain";
import { callOf, catalystWords, excCells, splitRows, px2, unusualCount, type Hindcast, type Presence, type PresRow } from "./presence";
import type { DecisionRow } from "./decisions";
import type { CallKind } from "@/components/foundation/DecisionRow";

/* ---------------------------------------------------------------- steps */
export const STEPS = ["weather", "unusual", "mylist", "holdings", "done"] as const;
export type StepId = (typeof STEPS)[number];
export const STEP_NO: Record<StepId, number> = { weather: 1, unusual: 2, mylist: 3, holdings: 4, done: 5 };
export const STEP_TITLE: Record<StepId, string> = { weather: "WHAT IS THE WEATHER", unusual: "WHO HAD BIG BUYERS TODAY", mylist: "MY LIST", holdings: "HOLDINGS", done: "DONE" };
export const STEP_LABEL: Record<StepId, string> = { weather: "Weather", unusual: "Unusual", mylist: "My list", holdings: "Holdings", done: "Done" };
export const NEXT_LABEL: Record<StepId, string> = { weather: "NEXT → UNUSUAL", unusual: "NEXT → MY LIST", mylist: "NEXT → HOLDINGS", holdings: "NEXT → DONE", done: "AGAIN → WEATHER" };

export const stepIndex = (s: StepId): number => STEPS.indexOf(s);
/* n goes forward and stops at done; N goes back and stops at weather. The button at done restarts (the Next control never disappears). */
export function nextStep(s: StepId, wrap = false): StepId { const i = stepIndex(s); return i >= STEPS.length - 1 ? (wrap ? STEPS[0]! : s) : STEPS[i + 1]!; }
export function prevStep(s: StepId): StepId { const i = stepIndex(s); return i <= 0 ? s : STEPS[i - 1]!; }

export interface SpineState { current: StepId; visited: StepId[] }
export type SpineMark = "current" | "done" | "skipped" | "todo";
export function goTo(st: SpineState, to: StepId): SpineState { return { current: to, visited: st.visited.includes(st.current) || st.current === to ? st.visited : [...st.visited, st.current] }; }
/* done = left after being on it; skipped = passed over (an earlier step never visited); todo = still ahead. `auto` marks a step already complete by itself (E3 quiet day). */
export function markOf(st: SpineState, s: StepId, auto: StepId[] = []): SpineMark {
  if (s === st.current) return "current";
  if (st.visited.includes(s) || (auto.includes(s) && stepIndex(s) < stepIndex(st.current))) return "done";
  return stepIndex(s) < stepIndex(st.current) ? "skipped" : "todo";
}

/* ---------------------------------------------------------------- weather */
const PHASE_KEY: Record<string, string> = { FLUSH: "SELL_OFF", STRIKE: "BOUNCE", RECOVERY: "RECOVERING", NORMAL: "NORMAL" };
export const PHASES = ["SELL_OFF", "BOUNCE", "RECOVERING", "NORMAL"] as const;
export const phaseOf = (state: string | null | undefined): (typeof PHASES)[number] | null => (state && PHASE_KEY[state] ? (PHASE_KEY[state] as (typeof PHASES)[number]) : null);
const breadthTail = (pct: number | null | undefined): string => { const w = breadthWord(pct); return w === face("breadth.weak") ? "Most stocks are still weak." : w === face("breadth.strong") ? "Most stocks are strong." : w ? "The market is mixed." : ""; };
export const breadthInt = (pct: number | null | undefined): number | null => (pct == null || !Number.isFinite(pct) ? null : Math.round(pct));

export function weatherAnswer(state: string | null | undefined, day: number | null | undefined, breadthPct: number | null | undefined): string {
  const d = day ?? "?";
  switch (state) {
    case "STRIKE": return `${face("STRIKE")}, day ${d} after the sell-off. ${breadthTail(breadthPct)}`.trim();
    case "FLUSH": return `${face("FLUSH")}. Wait for the close: no new buys today.`;
    case "RECOVERY": return `${face("RECOVERING")}, day ${d} after the sell-off. Be selective.`;
    case "NORMAL": return "Normal market. No sell-off in the last 10 days.";
    default: return "Weather not read tonight.";
  }
}
/* One tick per session, last n sessions (UX v2 section 4.1, step 1). The phase of a session comes from the last flush: day 0 sell-off, days 1-2 bounce, 3-10 recovering, 11+ normal.
   Sessions before the last flush are not read (this file carries only the last flush), so they draw as a hatch: missing, never guessed. */
export interface PhaseTick { date: string; phase: (typeof PHASES)[number] | null }
export function phaseHistory(sessions: readonly string[], lastFlush: string | null | undefined, n = 10): PhaseTick[] {
  const tail = sessions.slice(-n), fi = lastFlush ? sessions.indexOf(lastFlush) : -1;
  return tail.map((date) => {
    const i = sessions.indexOf(date); if (fi < 0 || i < fi) return { date, phase: null };
    const d = i - fi; return { date, phase: d === 0 ? "SELL_OFF" : d <= 2 ? "BOUNCE" : d <= 10 ? "RECOVERING" : "NORMAL" };
  });
}
export const firstSentence = (s: string): string => s.split(/(?<=\.)\s/)[0] ?? s;
export interface BrakeIn { active?: boolean; strikeMultiplier?: number; n?: number; meanR?: number; reason?: string }
/* the size words come from sizeWords (one source with COMMAND and TOP BAND). mult = snipes.sizeMultiplier when known. */
export function brakeFace(b: BrakeIn | null | undefined, mult?: number | null): string {
  if (mult == null && (!b || b.active == null)) return "brake not read";
  return sizeWords(mult ?? (b?.active ? b.strikeMultiplier ?? 0.5 : 1), b).face;
}
/* the gauge's own words: "24 in 100 rising: weak (strong is 60+)" */
export function breadthLine(pct: number | null | undefined): string {
  const n = breadthInt(pct), w = breadthWord(pct); return n == null || !w ? "breadth not read tonight" : `${n} in 100 rising: ${w} (strong is 60+)`;
}

/* ---------------------------------------------------------------- unusual */
export function hindFace(h: Hindcast | null | undefined): string {
  if (h == null) return "First night: no score yet.";
  /* a missing archive is a failed step, not a first night: say so */
  if (h.status === "NO_ARCHIVE") return `Yesterday's list was not saved (${h.note ?? "no archive"}); no score tonight.`;
  if (h.status !== "SCORED") return "First night: no score yet.";
  const c = h.counts ?? {};
  if (typeof c.PRESENCE_HIT !== "number" || typeof h.scored !== "number") return "Yesterday's list: scored, fields not recognised.";
  /* Assumption: presence.json carries no base rate and no 5-night history, so "watch, don't chase" shows while the last scored night's hit rate is under half. Tell me if wrong. */
  const chase = typeof h.hitRate === "number" && h.hitRate < 0.5 ? " Watch, don't chase." : "";
  return `Yesterday's list: ${c.PRESENCE_HIT} of ${h.scored} moved big, ${c.PRESENCE_FALSE ?? 0} fell.${chase}`;
}
const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
export function catalystShort(r: PresRow): string {
  if (r.catalystKey === "filed_today") return "results out";
  if (r.catalystKey === "results_in_1") return "results tomorrow";
  const d = r.meetingDate; if (d && /^\d{4}-\d{2}-\d{2}$/.test(d)) { const t = new Date(`${d}T00:00:00Z`); return `results ${DOW[t.getUTCDay()]}`; }
  return catalystWords(r) ? "results soon" : "";
}
/* one plain reason, 6 words or fewer */
export function reasonOf(r: PresRow): string {
  const cat = catalystShort(r);
  if (r.tier === "IGNITED") return `big buyers and price moving (${(r.retPct ?? 0) >= 0 ? "+" : ""}${Math.round(r.retPct ?? 0)}%)`;
  if (r.tier === "PRESENT") return cat ? `big buyers present · ${cat}` : "big buyers present";
  if (r.tier === "BUILDING") return "building";
  return cat;
}
export function callKindOf(word: string): CallKind {
  return word === "BUY" || word === "READY, UNTESTED" ? "ready" : word.startsWith("AVOID") ? "avoid" : word === face("HOLD") ? "hold" : word === face("TRIM") ? "trim" : word === face("EXIT") ? "exit" : word === face("EXPIRED") ? "muted" : "watch";
}

export interface UnusualRowModel {
  sym: string; name: string; reason: string; call: string; callKind: CallKind; risk: string; att: AttLevel; act: boolean; mt: string; hover: string; cells: boolean[]; n: number; muted: boolean;
  dims: Record<string, number> | null; seqWords: string[];
}
const SEQ_WORDS: Record<string, string> = { QUIET_COIL: "quiet coil", POST_WASH_ABSORB: "absorbed a washout", DISTRIB_STREAK: "distribution streak" };
export function microTellWord(tells: string[] | undefined): string | null {
  const t = (tells ?? [])[0];
  if (!t) return null;
  return plainMicroTell(t).body;
}
/* DR first (lane PRESENCE, subject = the symbol); the interim source is the presence row's own call. */
export function callFor(r: PresRow, dr: DecisionRow | undefined): { word: string; act: boolean; mt: string } {
  if (dr) {
    const act = isAct({ actionable: dr.actionable.value, maturity: dr.maturity, lifecycle: dr.lifecycle_state, stale: dr.stale });
    const word = callWords(act, readyUntested(dr.lifecycle_state,dr.maturity,dr.stale), dr.lifecycle_state === "INVALIDATED");
    const sell = r.tier === "NOISE" || r.veto === "DISTRIBUTION";
    return { word: sell || r.veto ? "AVOID" : word, act: act && !sell && !r.veto, mt: dr.maturity };
  }
  const c = callOf(r);
  return { word: c.kind === "STAND ASIDE" ? "AVOID" : "WATCH", act: false, mt: "EXPERIMENTAL" };
}
export function riskOf(r: PresRow): string { const c = callOf(r); return c.thin ? "thin volume" : c.wide ? "far from the stop" : ""; }

export function unusualRows(P: Presence, drFor: (sym: string) => DecisionRow | undefined, stale: boolean, max = 5): UnusualRowModel[] {
  const top = splitRows(P.rows).top;
  const lv = staleOverride(capLevel3(top.map((r) => attLevel(r.exceptions ?? [], r.stackCount ?? 0)), 5), stale);
  return top.slice(0, max).map((r, i) => {
    const rawCall = callFor(r, drFor(r.s));
    const c = stale && rawCall.word !== "AVOID" ? {...rawCall,word:"WATCH",act:false} : rawCall;
    const cells = excCells(r);
    const micro = microTellWord(r.microTells);
    const seqWords = (r.sequenceTags ?? []).map((s) => SEQ_WORDS[s] ?? s.toLowerCase());
    const hov = [
      `${r.s}: ${r.plain}`,
      ...(r.microTells ?? []).map((id) => `Micro-tell: ${plainMicroTell(id).body} (${plainMicroTell(id).hover})`),
      seqWords.length ? `Sequence: ${seqWords.join(", ")}` : null,
      ...cells.filter((x) => x.on).map((x) => `${x.name}: ${x.words ?? "unusual for this stock"}${x.raw ? ` (${x.raw})` : ""}`),
      `${r.exceptionCount} of 10 signs are on today, each measured against the stock's own normal. Presence state ${r.tier}; lane ${r.lane ?? "PRESENCE"}; ${hover(c.mt)}`,
      callOf(r).tip,
    ].filter((x): x is string => x !== null).join("\n");
    return { sym: r.s, name: r.s, reason: micro ?? reasonOf(r), call: c.word, callKind: callKindOf(c.word), risk: riskOf(r), att: lv[i]!, act: c.act, mt: c.mt, hover: hov, cells: cells.map((x) => x.on), n: r.exceptionCount, muted: false, dims: r.dim_scores ?? null, seqWords };
  });
}
export function unusualAnswer(P: Presence, nAct: number): string {
  const n = unusualCount(P);
  if (n === 0) return "Quiet day: nothing unusual. Done in one step.";
  return `${n} names had unusual buying. ${nAct === 0 ? "None is a buy yet." : `${nAct} ${nAct === 1 ? "is" : "are"} ready to buy.`}`;
}
export function moreLine(P: Presence, shown: number): string {
  const top = splitRows(P.rows).top.length, more = Math.max(0, top - shown), win = P.windowRows?.length ?? 0;
  return `+${more} more on the Unusual screen · results due this week: ${win}`;
}

/* ---------------------------------------------------------------- my list */
export interface PinModel { sym: string; reason: string; risk: string; call: string; callKind: CallKind; act: boolean; mt: string; att: AttLevel; entry: number | null; stop: number | null; hover: string; muted: boolean }
export function pinModel(sym: string, P: Presence | null, dr: DecisionRow | undefined, stale: boolean): PinModel {
  const r = P?.rows.find((x) => x.s === sym);
  const trig = dr?.trigger?.price ?? r?.entry?.level ?? null, stop = dr?.plan.stop ?? r?.stop?.level ?? null;
  const c = r ? callFor(r, dr) : dr ? { word: callWord(dr.lifecycle_state, isAct({ actionable: dr.actionable.value, maturity: dr.maturity, lifecycle: dr.lifecycle_state, stale: dr.stale })), act: false, mt: dr.maturity } : { word: "Watch", act: false, mt: "EXPERIMENTAL" };
  const act = c.act && !stale;
  const word = c.word === "AVOID" || dr?.lifecycle_state === "INVALIDATED" ? "AVOID" : act ? "BUY" : stale ? "WATCH" : c.word === "READY, UNTESTED" ? c.word : "WATCH";
  const reason = trig != null ? `reference level ₹${px2(trig)} (not a trigger until proven)` : r && catalystShort(r) ? "Wait for a quiet day after results" : "";
  return {
    sym, reason, risk: stop != null ? `wrong if < ₹${px2(stop)}` : "no wrong-if level", call: word, callKind: callKindOf(word), act, mt: c.mt, att: 0, entry: trig, stop,
    hover: `${sym}: ${r?.plain ?? "no presence row tonight"}\nTrigger and wrong-if levels are reference only until the edge is proven. ${hover(c.mt)}`, muted: !r && !dr,
  };
}
export function ordersLine(models: PinModel[]): string {
  const n = models.filter((m) => m.act).length;
  return `Orders to place tomorrow: ${n}${n === 0 && models.length > 0 ? " · nothing pinned is proven yet" : ""}`;
}

/* ---------------------------------------------------------------- done strip */
const DONE_KEY = "satmaps.tonight.done", LOG_KEY = "satmaps.tonight.log";
type Store = Pick<Storage, "getItem" | "setItem">;
const def = (): Store | null => { try { return typeof window !== "undefined" ? window.localStorage : null; } catch { return null; } };
export function loadDone(storage: Store | null = def()): string[] { try { const v: unknown = JSON.parse(storage?.getItem(DONE_KEY) ?? "[]"); return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []; } catch { return []; } }
export function markDone(session: string, storage: Store | null = def()): string[] {
  const next = [...new Set([...loadDone(storage), session])].sort().slice(-60);
  try { storage?.setItem(DONE_KEY, JSON.stringify(next)); } catch { /* ignore */ } return next;
}
/* the routine timer is not on the face (section 4.1 kill list): step entries are logged silently with a timestamp */
export function logStep(step: StepId, storage: Store | null = def(), now = Date.now()): void {
  try { const v: unknown = JSON.parse(storage?.getItem(LOG_KEY) ?? "[]"); const a = Array.isArray(v) ? v : []; a.push({ step, t: now }); storage?.setItem(LOG_KEY, JSON.stringify(a.slice(-200))); } catch { /* ignore */ }
}
/* Assumption: the strip is the last 20 weekdays ending at the expected session (holidays are not modelled), finished or not. Tell me if wrong.
   9 Nov repair: `extra` lists weekend dates that were sessions (Muhurat, special Saturdays: lib/specialSessions.ts, plus the payload's own session),
   so a special session on a Sunday can be marked done. Without `extra` the result is unchanged. */
export function lastWeekdays(end: string, n = 20, extra: readonly string[] = []): string[] {
  const out: string[] = []; const d = new Date(`${end}T00:00:00Z`); if (Number.isNaN(d.getTime())) return out;
  const plus = new Set(extra);
  while (out.length < n) { const w = d.getUTCDay(), day = d.toISOString().slice(0, 10); if ((w !== 0 && w !== 6) || plus.has(day)) out.unshift(day); d.setUTCDate(d.getUTCDate() - 1); }
  return out;
}
