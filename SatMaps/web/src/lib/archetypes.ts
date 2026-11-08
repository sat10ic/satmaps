/* Archetype candidates (web/tools/archetypes.py -> public/data/archetypes.json): dEP, U&R pullback reclaim, IPO lifecycle, snap-back (and EP when it fires).
   Everything here is UNTESTED: nothing may look like a buy signal. This file holds the types, the loader and the plain-English words
   (what to do, the one-line trigger, the gates per archetype) shared by COMMAND "Other setups to watch" and the stock drawer. */
import { useEffect, useState } from "react";
import { face } from "@/lib/glossary";
import type { RulerPlan } from "@/components/visual/PlanRulerMini";
import type { EventRow } from "@/lib/eventGuard";

export interface DualSide { entry: number | null; stop: number | null; risk: number | null; firstSupplyPrice: number | null; firstSupplyR: number | null; openSky: boolean | null }
export interface DualMode { reclaimMode: DualSide; breakoutMode: DualSide; verdict: string }
export interface Tranche { n: number; size: string; at: string; level: number | null; then: string }
export interface ArchCand {
  archetype: string; s: string; status: string; state?: string; dayCount?: number;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  anchors: Record<string, any>;
  trigger: { type: string; price: number | null; why: string } | null; stop: { price: number | null; why: string } | null;
  R: number | null; riskPct: number | null; firstSupplyR: number | null; openSky?: boolean | null;
  invalidations: { rule: string; hit: boolean }[]; exitPlan?: { mode?: string; rule?: string; tested?: boolean; tranches?: Tranche[]; exitWhy?: string | null; theme?: string | null; themeState?: string | null };
  why: string; px: number; dualMode?: DualMode; untested?: boolean; blocked?: string[]; warnings?: string[] | null; window?: string;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  lockinState?: any;
  /* wave 3 (archetypes.py / event_guard.py): optional, rendered only when present */
  catalystWindow?: boolean | null; eventStatus?: string | null; eventChip?: string | null;
  confluence?: { count?: number | null; present?: string[]; text?: string | null } | null; rsQuality?: string | { class?: string | null; state?: string | null; rsFp?: number | null; why?: string | null } | null;
}
export interface ArchData { session: string; status?: string; regime?: { state?: string; label?: string }; counts: Record<string, Record<string, number>>; defs: Record<string, string>; candidates: ArchCand[] }

let cache: Promise<ArchData | null> | null = null;
export function useArchetypes(): ArchData | null {
  const [d, setD] = useState<ArchData | null>(null);
  useEffect(() => { cache ??= fetch("/data/archetypes.json").then((r) => (r.ok ? (r.json() as Promise<ArchData>) : null)).catch(() => null); let live = true; void cache.then((x) => live && setD(x)); return () => { live = false; }; }, []);
  return d;
}

/* ---------------------------------------------------------------- groups */
export type GroupKey = "dEP" | "U&R" | "IPO" | "SNAP" | "EP";
export const GROUP_ORDER: GroupKey[] = ["dEP", "U&R", "IPO", "SNAP", "EP"];
export const GROUP_OF: Record<string, GroupKey> = { dEP: "dEP", UR_PULLBACK: "U&R", IPO: "IPO", STRETCH_SNAPBACK: "SNAP", EP: "EP", EP_SPRING: "EP" };
export const GROUP_META: Record<GroupKey, { tag: string; word: string; short: string; reg: string | null }> = {
  dEP: { tag: face("dEP"), word: "Delayed earnings pivot", short: "Delayed jump", reg: "dep" },
  "U&R": { tag: face("UR_RECLAIM"), word: "Undercut-and-reclaim pullback", short: "Pullback reclaim", reg: null },
  IPO: { tag: "IPO", word: "IPO setup", short: "IPO", reg: "ipo_near_buy_point" },
  SNAP: { tag: face("SNAP"), word: "Snap-back bounce", short: "Snap-back", reg: "snapback" },
  EP: { tag: face("EP"), word: "Earnings jump", short: "Results jump", reg: "ep" },
};
export const groupOf = (c: ArchCand): GroupKey => GROUP_OF[c.archetype] ?? "EP";
/* the engine's own one-paragraph definition, for hovers */
export const archDef = (d: ArchData | null, c: ArchCand) => d?.defs?.[c.archetype] ?? "";

export const STATUS_WORD: Record<string, { word: string; tip: string }> = {
  TRIGGER_READY: { word: "Watch · trigger set", tip: "All the conditions are met: it triggers when price crosses the buy level. Untested: a watch list, never a buy signal." },
  STALK: { word: "Watch", tip: "The setup is forming but is not ready: keep it on the list." },
  WATCH: { word: "Watch", tip: "Watch only: already triggered, stopped out, blocked today or too early. No fresh entry now." },
  INVALIDATED: { word: "Avoid for now", tip: "The setup broke. Nothing to do." },
  EXPIRED: { word: "Expired", tip: "The window for this setup has closed." },
  UNBUYABLE: { word: "Can't buy", tip: "Cannot be bought now (for example the IPO lock-in blackout)." },
};
export const statusWord = (s: string) => STATUS_WORD[s] ?? { word: s, tip: "" };

/* An archetype is untested unless the engine says otherwise (every shipped candidate carries untested: true). */
export const isUntested = (c: ArchCand) => c.untested !== false;
/* The status stamp for one candidate. A READY / TRIGGER_READY archetype that has no backtest reads "ARMED · UNTESTED" and is drawn as an
   outline (armedStyle), never a filled block: only the PROVEN leader-pullback ACT may look like a buy. `armed` tells the caller to apply armedStyle. */
export function statusLabel(c: ArchCand): { word: string; tip: string; armed: boolean } {
  const s = statusWord(c.status);
  if (c.status === "TRIGGER_READY" && isUntested(c)) return { word: `${face("ARMED")} · ${face("EXPERIMENTAL").toLowerCase()}`, tip: s.tip, armed: true };
  return { ...s, armed: false };
}
export const armedStyle = { background: "transparent", color: "var(--text-2)", border: "1px solid var(--hair-strong)", fontWeight: 600, whiteSpace: "nowrap" } as const;

/* Any R above 10 reads "10R+": a tiny stop makes the number huge and unreadable. */
export const capR = (v: number) => (v > 10 ? "10R+" : `${Math.round(v * 10) / 10}R`);
/* the engine's verdict sentence with every "+15.0R" above 10 shown as "10R+" */
export const capVerdictR = (t: string) => t.replace(/\+?(\d+(?:\.\d+)?)R\b/g, (m, n) => (Number(n) > 10 ? "10R+" : m));

/* A STALK whose price has already run more than 2% above its trigger: the trigger is stale, the setup has gone without us. */
export const STALE_TRIGGER_PCT = 2;
export const staleTrigger = (c: ArchCand): boolean => c.status === "STALK" && c.trigger?.price != null && c.trigger.price > 0 && c.px > c.trigger.price * (1 + STALE_TRIGGER_PCT / 100);
export const STALE_WORD = "price already above the trigger: wait for a new setup";

/* ---------------------------------------------------------------- plain words */
export const rs = (v: number | null | undefined) => (v == null ? "–" : `₹${v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(1)}`);

/* the one-line trigger in plain speech: "buy above ₹795.7" */
/* the exact trigger price (up to 2 decimals, never rounded to the rupee): the number the reader will type into an order, so it must read in full */
export const rsExact = (v: number) => `₹${v.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`;
export function plainTrigger(c: ArchCand): string {
  const p = c.trigger?.price; if (p == null) return "no trigger yet";
  if (staleTrigger(c)) return STALE_WORD;
  switch (c.trigger?.type) {
    case "dEP-A": case "dEP-B": case "IPO_PIVOT_BREAK": case "EP_BREAK": return `trigger above ${rsExact(p)}`;
    case "RECLAIM_CLOSE": return c.status === "TRIGGER_READY" ? `trigger near ${rsExact(p)}` : `trigger on a close above ${rsExact(p)}`;
    case "LISTING_AVWAP_RECLAIM": return `trigger on a close above ${rsExact(p)}`;
    case "SNAPBACK_CLOSE": return `bounce trigger near ${rsExact(p)}`;
    default: return `trigger ${rsExact(p)}`;
  }
}
export const plainStop = (c: ArchCand) => (c.stop?.price != null ? `stop ${rs(c.stop.price)}` : "no stop yet");

/* the ruler plan: entry = the trigger price, stop = the engine stop, room = the engine's room to first supply in R */
export function archPlan(c: ArchCand): RulerPlan | undefined {
  const e = c.trigger?.price, s = c.stop?.price; if (e == null || s == null || !(e > s) || staleTrigger(c)) return undefined;
  const sup = e + (c.firstSupplyR ?? 0) * (e - s);
  return { entry: e, stop: s, room: { firstSupplyR: c.firstSupplyR, firstSupplyPrice: c.firstSupplyR != null ? +sup.toFixed(2) : null, openSky: c.openSky ?? (c.firstSupplyR == null ? true : null) } };
}

/* ---------------------------------------------------------------- the Other setups list */
const ACTIVE = new Set(["TRIGGER_READY", "STALK"]);
export interface GroupLine { g: GroupKey; ready: number; stalk: number; hold: number; total: number }
export function groupLines(cs: ArchCand[]): GroupLine[] {
  return GROUP_ORDER.map((g) => { const L = cs.filter((c) => groupOf(c) === g); return { g, ready: L.filter((c) => c.status === "TRIGGER_READY").length, stalk: L.filter((c) => c.status === "STALK").length, hold: L.filter((c) => c.status === "WATCH").length, total: L.length }; }).filter((x) => x.total > 0);
}
/* Up to n rows: every READY name first (a results-day warning pushes a name down inside its tier, it is never hidden), then the best STALK of each group not yet shown, then the best remaining STALK.
   Within a tier the tighter stop (smaller % risk) comes first: that is the thing a small account can act on. */
export function otherRows(cs: ArchCand[], ev: Map<string, EventRow> | undefined, n: number): { rows: ArchCand[]; more: number } {
  const live = cs.filter((c) => ACTIVE.has(c.status) && c.trigger?.price != null && c.stop?.price != null);
  const sev = (c: ArchCand) => (String(ev?.get(c.s)?.severity ?? "").toUpperCase() === "HIGH" ? 1 : 0);
  const cmp = (a: ArchCand, b: ArchCand) => sev(a) - sev(b) || (a.riskPct ?? 99) - (b.riskPct ?? 99) || a.s.localeCompare(b.s);
  const ready = live.filter((c) => c.status === "TRIGGER_READY").sort(cmp), stalk = live.filter((c) => c.status === "STALK").sort(cmp);
  const out: ArchCand[] = ready.slice(0, n);
  for (const g of GROUP_ORDER) { if (out.length >= n) break; if (out.some((c) => groupOf(c) === g)) continue; const b = stalk.find((c) => groupOf(c) === g && !out.includes(c)); if (b) out.push(b); }
  for (const c of stalk) { if (out.length >= n) break; if (!out.includes(c)) out.push(c); }
  return { rows: out, more: live.length - out.length };
}

/* the plain lead sentence: what is happening / what to do */
export function otherLead(cs: ArchCand[], regime: string | undefined): string {
  void regime; /* UX v2 section 4.2: the word "ready" is reserved for ACT, which no setup earns today, so the lead says what is true: they are forming and watch only */
  const n = cs.filter((c) => c.status === "STALK").length;
  return n > 0 ? `OTHER SETUPS · ${n} forming · watch only` : "No other setup is close to triggering today";
}

/* ---------------------------------------------------------------- gates per archetype (the drawer) */
export type GateState = "pass" | "wait" | "fail";
export interface ArchGate { name: string; state: GateState; value: string; why: string; bar?: { v: number; lo: number; hi: number; okLo: number; okHi: number; label: string } }
const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const f1 = (v: number) => (Math.round(v * 10) / 10).toString();
const LOCK_WORD: Record<string, string> = { anchor_30d: "anchor investors unlock (day 30)", anchor_90d: "anchor investors unlock (day 90)", pre_ipo_pe_vc_180d: "pre-IPO investors unlock (day 180)" };

export function archGates(c: ArchCand, regime: string | undefined): ArchGate[] {
  const A = c.anchors ?? {}, dual = c.dualMode, hit = (re: RegExp) => c.invalidations.some((i) => i.hit && re.test(i.rule));
  switch (c.archetype) {
    case "dEP": {
      const gap = num(A.gapPct), adr = num(A.adrPct), dg = A.digestion as { vwapHold?: boolean; depthAdr?: number; depthOk?: boolean; pauseVolRatio?: number; volumeOk?: boolean } | undefined;
      const day = c.dayCount ?? null;
      return [
        { name: "DAY-1 REACTION", state: gap != null ? "pass" : "fail", value: `${({ EP_BURST: face("EP_BURST"), DEP_BURST: `${face("dEP")} (day-1 burst, fix pending: may be a results-day burst)`, DEP_CAP: "big gap day", DEP_LEAK: "gap after a run-up", EP: "gap day" } as Record<string, string>)[String(A.kind)] ?? "reaction day"}, ${gap != null ? `${gap >= 0 ? "+" : ""}${f1(gap)}% open` : "–"}${num(A.rvol1) != null ? `, ${f1(num(A.rvol1)!)}× volume` : ""}`, why: "Day 1 after results: a gap or burst of 2.5%+ above the 10-day high, on heavy volume" },
        { name: "HOLDS DAY-1 AVERAGE", state: dg ? (dg.vwapHold ? "pass" : "fail") : "wait", value: dg ? (dg.vwapHold ? `closing above ${rs(num(A.VWAP1))}` : `closed under ${rs(num(A.VWAP1))}`) : "the flag has not started", why: "Price keeps closing above the day-1 average price (VWAP1)" },
        { name: "SHALLOW REST", state: dg ? (dg.depthOk ? "pass" : "fail") : "wait", value: dg && dg.depthAdr != null ? `${f1(dg.depthAdr)} daily ranges deep` : "–", why: "The pullback after the gap stays shallow" },
        { name: "QUIET VOLUME", state: dg ? (dg.volumeOk ? "pass" : "fail") : "wait", value: dg && dg.pauseVolRatio != null ? `${Math.round(dg.pauseVolRatio * 100)}% of day-1 volume` : "–", why: "Volume shrinks while it rests: sellers are not rushing out" },
        { name: "STILL IN WINDOW", state: day != null && day <= 8 ? "pass" : "fail", value: day != null ? `day ${day} of 8` : "–", why: "A delayed earnings pivot only counts on days 2 to 8 after the gap; day 9 expires", bar: day != null ? { v: day, lo: 0, hi: 10, okLo: 2, okHi: 8, label: "2–8" } : undefined },
      ];
    }
    case "UR_PULLBACK": {
      const run = num(A.run), dcr = num(A.reclaimDcr), room = num(A.roomR) ?? dual?.reclaimMode.firstSupplyR ?? null, open = dual?.reclaimMode.openSky === true;
      return [
        { name: "UPTREND INTACT", state: hit(/sma50|stop_hit/) || c.status === "INVALIDATED" ? "fail" : "pass", value: hit(/sma50/) ? "closed under the 50-day" : "above a rising 50-day", why: "The stock must sit above a rising 50-day average before it dips" },
        { name: "DIPPED TO SUPPORT", state: run != null && run >= 2 ? "pass" : "wait", value: run != null ? `${run} sessions down to the ${A.touched === "SMA50" ? "50" : "21"}-day average` : "–", why: "Two or more down sessions into the 21-day average or the 50-day average, on quiet volume" },
        { name: "STRONG RECLAIM BAR", state: dcr != null ? (dcr >= 0.58 ? "pass" : "fail") : "wait", value: dcr != null ? `closed back above, strength ${dcr.toFixed(2)}` : `needs a close above ${rs(c.trigger?.price)}`, why: "An up-bar that closes back above the average in the top part of its range (0.58 or more)", bar: dcr != null ? { v: dcr, lo: 0, hi: 1, okLo: 0.58, okHi: 1, label: "≥.58" } : undefined },
        { name: "ROOM TO RUN", state: open ? "pass" : room != null ? (room >= 1.2 ? "pass" : "fail") : "wait", value: open ? "open sky above" : room != null ? `${room > 10 ? "" : "+"}${capR(room)} to the first supply` : "–", why: "At least 1.2R of room before the 20-day high", bar: room != null && !open ? { v: Math.min(room, 5), lo: 0, hi: 5, okLo: 1.2, okHi: 5, label: "≥1.2R" } : undefined },
      ];
    }
    case "IPO": {
      const win = String(A.window ?? c.window ?? ""), days = num(A.daysSinceListing), lk = c.lockinState as { next?: string; events?: { name: string; daysTo: number; state: string }[] } | undefined;
      const nx = lk?.events?.find((e) => e.name === lk.next);
      return [
        { name: "LISTING WINDOW", state: win === "CLEAN" ? "pass" : "fail", value: `${win ? win.toLowerCase().replace(/_/g, " ") : "–"}${days != null ? ` · day ${days}` : ""}`, why: "Clean windows are day 15-75 and 95-150. Days 25-35 and 85-95 are anchor-unlock watch, days 160-195 are a blackout before the pre-IPO lock-in ends" },
        { name: "ABOVE LISTING-DAY AVERAGE", state: A.aboveListingAvwap === true ? "pass" : A.aboveListingAvwap === false ? "fail" : "wait", value: num(A.listingAvwap) != null ? `average price since listing ${rs(num(A.listingAvwap))}` : "–", why: "Price holds above the average price paid since the listing day (anchored VWAP)" },
        { name: "NEXT LOCK-IN", state: nx ? (nx.daysTo > 10 || nx.state === "passed" ? "pass" : "fail") : "wait", value: nx ? `${LOCK_WORD[nx.name] ?? nx.name} ${nx.daysTo >= 0 ? `in about ${nx.daysTo} days` : "has passed"}` : "–", why: "Supply can arrive when a lock-in ends. The dates are unverified: the feed has no allotment date" },
        { name: "TRIGGER", state: "wait", value: c.trigger?.price != null ? `${plainTrigger(c)}` : "–", why: c.trigger?.why ?? "A break of the 20-session high while above the listing-day average, or a reclaim of that average" },
      ];
    }
    case "STRETCH_SNAPBACK": {
      const st = num(A.stretchAdr), flush = regime === "FLUSH" || (c.blocked ?? []).some((b) => /flush/i.test(b));
      return [
        { name: "STRETCHED DOWN", state: st != null && st >= 2.5 ? "pass" : "fail", value: st != null ? `${f1(st)} daily ranges under the 21-day average` : "–", why: "Closed 2.5 or more daily ranges under its 21-day average", bar: st != null ? { v: Math.min(st, 6), lo: 0, hi: 6, okLo: 2.5, okHi: 6, label: "≥2.5" } : undefined },
        { name: "LONG TREND INTACT", state: c.status === "INVALIDATED" ? "fail" : "pass", value: "above a rising 50- or 200-day", why: "Only stocks still above a rising long-term average, so the dip is a pause and not a break" },
        { name: "LEGACY DIP-BUY STATE", state: flush ? "fail" : !regime || regime === "UNKNOWN" ? "wait" : "pass", value: flush ? "W3 flush: not allowed" : !regime || regime === "UNKNOWN" ? "W3 state not read" : "W3: no flush", why: "The legacy snap-back rule uses the W3 dip-buy model's flush state, separate from the market router." },
        { name: "TARGET", state: "pass", value: dual?.reclaimMode.firstSupplyPrice != null ? `${rs(dual.reclaimMode.firstSupplyPrice)}, ${f1(dual.reclaimMode.firstSupplyR ?? 0)}R above entry` : "–", why: "The aim is the 21-day average: all out there, no thirds" },
      ];
    }
    default:
      return c.invalidations.map((i) => ({ name: invalWord(i.rule).toUpperCase(), state: i.hit ? "fail" as const : "pass" as const, value: i.hit ? "hit" : "not hit", why: "Invalidation rule" }));
  }
}

const INVAL_WORD: Record<string, string> = {
  gap_and_crap: "gapped up, then sold off", day2_dump: "dumped on day 2", two_closes_below_vwap1_minus_half_adr: "two closes under the day-1 average minus half a range", l1_kill_switch: "broke the day-1 low",
  stop_hit: "stop hit", closed_under_sma50_during_shakeout_watch: "closed under the 50-day average", second_stop_out: "stopped out twice", closed_under_listing_day_low: "closed under the listing-day low", absorption_trigger_stop_hit: "the reclaim trade hit its stop",
};
export const invalWord = (r: string) => INVAL_WORD[r] ?? r.replace(/_/g, " ");

/* the exit plan in one plain line */
export function exitLine(c: ArchCand): string | null {
  const T = c.exitPlan?.tranches; if (!T?.length) return null;
  if (T.length === 1) return `Exit all at ${rs(T[0]!.level)} (${T[0]!.at.toLowerCase()}).`;
  const [a, b, d] = T;
  return `Sell a third at ${rs(a!.level)}, then move the stop to breakeven · a third near ${rs(b!.level)} · trail the last third under the 10-day average (${rs(d!.level)}).${c.exitPlan?.mode ? ` Exit style today: ${String(c.exitPlan.mode).toLowerCase()} market. Untested.` : ""}`;
}

/** Forming excludes the distinct ready state; never parse a display sentence. */
export const formingCount = (cs: ArchCand[]): number => cs.filter(c => c.status === "STALK").length;
