/* EP v2 (overhaul v2 grammar pass, 9 Nov 2026): pure data functions for the face. Brief: design/ux_overhaul/briefs/V2_EP_2026-11.md.
   Display only: no rule, rank or number definition changes. Every number reads a named ep.json / decision_strip.json field. */
import { moodVerdictWord } from "@/lib/plain";
import { liftOf } from "@/lib/tonightV2";
import type { Mood } from "@/lib/deskData";

export const N_MIN = 20;
export type HoldState = "Holding" | "Pulled back" | "Broken";
export const STATES: HoldState[] = ["Holding", "Pulled back", "Broken"];
export const STATE_PLAIN: Record<HoldState, string> = { Holding: "Holding", "Pulled back": "Pulled back", Broken: "Gave it back" };

export interface EventLite { s: string; d: string; state: HoldState; actionable: boolean; move: number; age: number; ft: boolean | null; riskAdr: number | null; risk: number; drift: number; delayed: boolean }

/* ---------- block 1: grouped waffle ---------- */
export interface WaffleGroup<E> { state: HoldState; label: string; items: E[]; ringed: number }
export function waffleGroups<E extends EventLite>(recent: E[]): WaffleGroup<E>[] {
  return STATES.map((st) => { const items = recent.filter((e) => e.state === st); return { state: st, label: STATE_PLAIN[st], items, ringed: items.filter((e) => e.actionable).length }; });
}
/* "37 in 100 gave it all back within a month (study of 680 jumps)" from study.all.brk20 / n20; null when absent (v1 hard-coded 38). */
export function brokeShare(all: { brk20?: number | null; n20?: number | null } | null | undefined): string | null {
  if (!all || typeof all.brk20 !== "number" || typeof all.n20 !== "number") return null;
  return `${Math.round(all.brk20)} in 100 gave it all back within a month (study of ${all.n20} jumps)`;
}

/* ---------- verdict by mood (EP lane in decision_strip) ---------- */
export interface ByMoodCell { word?: string; number?: string; n?: number | null; insufficient?: boolean; fdr_q?: number | null }
export interface EpLane { id: string; label?: string; by_mood?: Record<string, ByMoodCell> | null }
export interface Verdict { mood: Mood | null; word: string; sentence: string; evidence: string; number: string; n: number | null }
export function epVerdict(lane: EpLane | null | undefined, mood: Mood | null): Verdict {
  const c = mood ? lane?.by_mood?.[mood] : undefined;
  const n = typeof c?.n === "number" ? c.n : null;
  const evidence = c?.word ?? "UNTESTED";
  const word = moodVerdictWord(evidence, mood, n ?? 0);
  const lift = liftOf(c?.number).mean;
  let sentence: string;
  if (!c || n == null || n < N_MIN) sentence = `Fewer than ${N_MIN} past 8–12% jump days in this mood to judge.`;
  else if (word.startsWith("Works")) sentence = "Jump days of 8–12% beat random picks in this mood.";
  else if (word.startsWith("Not working")) sentence = "Jump days of 8–12% did worse than random picks in this mood.";
  else if (lift != null && lift > 0) sentence = "Jump days of 8–12% beat random picks so far, not yet by enough to trust.";
  else sentence = "Jump days of 8–12% show no clear gain over random picks yet.";
  return { mood, word, sentence, evidence, number: c?.number ?? "no row for this mood in decision_strip.json", n };
}

/* ---------- block 2: small multiples from study.ladder ---------- */
export const HORIZONS = ["D1", "D3", "D5", "D10", "D20", "D60"] as const;
export const HORIZON_WORD: Record<string, string> = { D1: "next day", D3: "3 days", D5: "1 week", D10: "2 weeks", D20: "1 month", D60: "3 months" };
export const HORIZON_TICK: Record<string, string> = { D1: "1d", D3: "3d", D5: "1w", D10: "2w", D20: "1m", D60: "3m" };
export interface HorizonCell { n?: number; median_return_pct?: number | null; win_pct?: number | null }
export interface LadderCell { cohort: string; router_state: string; gap_bucket: string; shape: string; n_candidates: number; day2_open?: { n_filled?: number; horizons?: Record<string, HorizonCell> } }
export interface Ladder { horizons?: string[]; cells?: LadderCell[]; sample_window?: { from?: string; to?: string } }
export const PANELS = [
  { key: "6-8", label: "6–8% gap day", bucket: "6-8%", shape: "gap", lane: false },
  { key: "8-12", label: "8–12% gap day", bucket: "8-12%", shape: "gap", lane: true },
  { key: "12-20", label: "12–20% gap day", bucket: "12-20%", shape: "gap", lane: false },
  { key: "burst", label: "no gap, burst day", bucket: "<6%", shape: "no_gap", lane: false },
] as const;
/* router state in the ladder → mood word (mood_calendar rule: CHOPPY → bumpy, EXPANDING → sunny; FLUSH days sit inside CHOPPY in this ladder) */
export const ROUTER_MOOD: Record<string, Mood> = { CHOPPY: "bumpy", EXPANDING: "sunny" };
export const MOOD_ROUTER: Partial<Record<Mood, string>> = { bumpy: "CHOPPY", sunny: "EXPANDING" };
export const SERIES_ORDER = ["CHOPPY", "EXPANDING", "UNKNOWN_STATE", "UNKNOWN_HISTORY"] as const;
export const SERIES_WORD: Record<string, string> = { CHOPPY: "bumpy (choppy days)", EXPANDING: "sunny", UNKNOWN_STATE: "mood not read", UNKNOWN_HISTORY: "mood not recorded" };
export interface Pt { h: string; n: number; med: number | null; win: number | null; enough: boolean }
export interface Series { router: string; word: string; pts: Pt[]; candidates: number }
export interface Panel { key: string; label: string; lane: boolean; series: Series[] }
export function multiples(ladder: Ladder | null | undefined, routers: readonly string[]): Panel[] {
  const cells = ladder?.cells ?? [];
  return PANELS.map((p) => ({
    key: p.key, label: p.label, lane: p.lane,
    series: routers.map((r): Series | null => {
      const c = cells.find((x) => x.cohort === "EP" && x.router_state === r && x.gap_bucket === p.bucket && x.shape === p.shape);
      if (!c || !c.n_candidates) return null;
      const H = c.day2_open?.horizons ?? {};
      return { router: r, word: SERIES_WORD[r] ?? r.toLowerCase(), candidates: c.n_candidates,
        pts: HORIZONS.map((h) => { const v = H[h] ?? {}; const n = v.n ?? 0; const med = typeof v.median_return_pct === "number" ? v.median_return_pct : null; return { h, n, med, win: typeof v.win_pct === "number" ? v.win_pct : null, enough: n >= N_MIN && med != null }; }) };
    }).filter((s): s is Series => !!s),
  }));
}
export function yMax(panels: Panel[]): number {
  const m = Math.max(5, ...panels.flatMap((p) => p.series.flatMap((s) => s.pts.filter((x) => x.med != null && x.n > 0).map((x) => Math.abs(x.med!)))));
  return Math.ceil(m / 5) * 5;
}
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const monYear = (d?: string | null): string => (d && /^\d{4}-\d{2}/.test(d) ? `${MON[Number(d.slice(5, 7)) - 1]} ${d.slice(0, 4)}` : "?");
export const sgn = (v: number | null | undefined, d = 1): string => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);

/* ---------- block 3: can still be bought, ranked by distance to the stop (riskAdr), closest first (v1 sort kept) ---------- */
export function buyRows<E extends EventLite>(recent: E[]): E[] {
  return recent.filter((e) => e.actionable).sort((a, b) => (a.riskAdr ?? 9) - (b.riskAdr ?? 9));
}

/* ---------- block 5: next-day confirmation ---------- */
export interface StudyRow { dim: string; b: string; n: number; [k: string]: number | string | null }
export function day2<E extends EventLite>(recent: E[]): E[] { return recent.filter((e) => e.age >= 1 && e.age <= 10).sort((a, b) => a.age - b.age); }
export function day2History(rows: StudyRow[] | null | undefined): { yes: { med: number | null; n: number | null }; no: { med: number | null; n: number | null }; sentence: string } | null {
  const f = (b: string) => rows?.find((r) => String(r.dim).startsWith("Second day") && r.b === b);
  const y = f("Followed through"), n = f("No follow-through");
  if (!y || !n) return null;
  const num = (r: StudyRow, k: string) => (typeof r[k] === "number" ? (r[k] as number) : null);
  const ym = num(y, "med20"), nm = num(n, "med20");
  const sentence = ym == null || nm == null ? "1 month later: not measured." : Math.abs(ym - nm) < 0.5 ? `1 month later, about the same either way (${sgn(ym)}% vs ${sgn(nm)}%).` : `1 month later, confirmed jumps did ${ym > nm ? "better" : "worse"} (${sgn(ym)}% vs ${sgn(nm)}%).`;
  return { yes: { med: ym, n: num(y, "n20") }, no: { med: nm, n: num(n, "n20") }, sentence };
}

/* face copy */
export const EP_V2_EXPLAIN = "holding = still above 70% of the jump-day range · ring = can still be bought · stop = the jump-day low";
