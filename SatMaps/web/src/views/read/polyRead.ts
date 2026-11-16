/* Tonight's read (15 Nov 2026): the shapes the clean screens read from web/public/data/poly_read.json (web/tools/build_poly_read.py
   over web/tools/poly_core.py). Display only: every number and word drawn comes from the file; nothing is recomputed here. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";

export type StateKey = "rising" | "choppy" | "falling";
export const STATES: StateKey[] = ["rising", "choppy", "falling"];
export interface Band { mean: number; lo: number; hi: number; days: number }
export interface Cell {
  row: string; tested: boolean; tier: string | null; tier_words: string; scope: string; trades: number | null; days?: number;
  net_r_per_day?: Band; excess_over_random_per_day?: Band; net_r_per_trade?: number; tier_class: string; tonight: boolean; stocks_routed_tonight?: number;
  concentration?: { top5_stocks: string[]; top5_share_of_gross_r: number; net_r_per_trade_without_top5: number };
  explosion_next_day?: { p_next_day_pct?: number; p_pct?: number; lift?: number; bin?: string };
  tonight_state?: { state: string; days?: number; trades?: number; net_r_per_trade?: number; net_r_per_day?: Band; excess_over_random_per_day?: Band; note: string };
  window?: string;
  /** a dated tier correction applied by the builder on top of the audited study file (design/data/tier_corrections.json) */
  correction?: TierCorrection; original?: { tier: string | null; tier_words: string; tier_class: string; trades?: number; net_r_per_day?: Band; excess_over_random_per_day?: Band; net_r_per_trade?: number };
}
export interface TierCorrection { date: string; original_tier: string; corrected_tier: string; short: string; original_short: string; reason: string; file: string; source: string; audit_commit: string; note: string; not_corrected: string[];
  concentration_after?: { top5_stocks: string[]; net_r_per_trade_without_top5: number; net_r_per_day_without_top5: number; top5_share_of_gross_r: null; note: string } }
export interface BoardCorrection { playbooks: string[]; names: string[]; date: string; playbook?: string; name?: string; face?: string; routed_tonight?: number; routed_stop_too_wide?: number; wide_note?: string | null; headline_part?: string; legend_money?: string; note: string }
export interface Plan {
  entry_kind: string; status: string; trigger: number | null; reference_entry: number; stop: number; risk_pct: number; plus3r?: number; shares?: number;
  position_rs?: number; risk_rs?: number; reason?: string; entry_note?: string; stop_rule: string; exit: string;
}
export interface PolyRow {
  sym: string; theme?: string; close: number;
  state: { market: string; type: string; overlays: string[] };
  playbook: { id: string; name: string; why: string };
  evidence: { tier: string | null; tier_words: string; tier_class: string };
  plan: Plan; ext: Record<string, unknown>;
}
export interface Playbook { id: string; kind: string; name: string; what: string; routed_tonight: number; entry: { kind: string; words: string }; stop: { kind: string; words: string }; exit: { kind: string; words: string } }
export interface PolyRead {
  headline: string;
  _meta: { session: string; built_at: string; inputs: { capital_rs: number; risk_pct_per_trade: number; position_cap_pct: number; cost_round_trip_pct: number }; not_a_recommendation: string; results_feed?: { stale: boolean; reason: string } };
  market: {
    session: string; state: string; breadth_pct_above_50d_average: number; breadth_rule: string; thresholds: { rising_at_or_above_pct: number; falling_at_or_below_pct: number };
    liquid_stocks: number; current_run: { state: string; sessions: number }; previous_six_runs: { state: string; sessions: number }[]; runs_counted_from: string;
    explosions_today: { tonight: number; sessions: number; sessions_with_fewer: number; sessions_with_more: number; min: number; median: number; max: number; hot_tape: boolean };
    explosion_definition: string; playbooks_tonight: Record<string, number>;
  };
  playbooks: Record<string, Playbook>;
  board: {
    market_state: string; matrix: Record<string, Record<StateKey, Cell>>;
    shown_to_make_money: { header: string; names: (string | { sym: string })[]; count: number; routed_but_stop_too_wide: number; why_empty: string };
    nothing_to_do: boolean; nothing_to_do_sentence: string; rows_counted: number;
    correction?: BoardCorrection;
  };
  rows: PolyRow[];
}

/** poly_read.json, fetched once per page load (lib/fileMeta cache) and shared by the page, the read band and the stock page */
export function usePolyRead(on = true): PolyRead | null | undefined {
  const [v, setV] = useState<PolyRead | null | undefined>(undefined);
  useEffect(() => { if (!on) return; let live = true; void loadJson<PolyRead>("poly_read.json").then((j) => { if (live) setV(j && Array.isArray(j.rows) && j.board ? j : null); }); return () => { live = false; }; }, [on]);
  return v;
}

/* the verdict word on the face (owner's rule: tool screens = verdict word + plain sentence); the file's full phrase stays in the hover */
export type TierClass = "money" | "beats" | "none" | "not_tested";
export const tierClassOf = (tier: string | null | undefined, cls?: string): TierClass =>
  cls === "money" || cls === "beats" || cls === "none" || cls === "not_tested" ? cls
    : tier === "EDGE" || tier === "MAKES MONEY" ? "money" : tier === "LEAD" || tier === "BEATS RANDOM ONLY" ? "beats" : tier === "NONE" || tier === "NOTHING" ? "none" : "not_tested";
export const TIER_WORD: Record<TierClass, string> = { money: "Made money", beats: "Beats random only", none: "No advantage", not_tested: "Not tested" };
/** colour role: teal = made money, grey = beats random only, amber = no advantage, hollow = not tested */
export const TIER_TONE: Record<TierClass, string> = { money: "teal", beats: "grey", none: "amber", not_tested: "hollow" };
/** "pooled, all states; late 40% of evenings (the last ...)" -> "pooled, all states; late 40% of evenings": the scope's lead clause */
export const scopeLead = (s: string) => (s.split(/[:(]/)[0] ?? s).trim();
/** the scope on the face: "pooled, all states; late 40% of evenings" -> "all markets pooled; late 40% of evenings" (full scope in the hover) */
export const scopeFace = (s: string) => scopeLead(s).replace(/^pooled, all states/, "all markets pooled");
export const isPooled = (c: Cell) => /^pooled, all states/.test(c.scope);

const MINUS = "−";
export const sg = (v: number, d = 2) => { const s = Math.abs(v).toFixed(d); return `${v < 0 && Number(s) !== 0 ? MINUS : "+"}${s}`; };
export const px = (v: number | null | undefined) => (typeof v === "number" ? v.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : "n/a");
export const rs = (v: number) => `₹${Math.round(v).toLocaleString("en-IN")}`;
export const dayShort = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }); };
export const dayLong = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
export const firstSentence = (s: string) => { const m = /^(.*?[.!?])(\s|$)/.exec(s); return (m ? m[1] : s) ?? s; };
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const stateWord = (s: string) => cap1(s);

/** the ceiling a "stop too wide" plan names in its reason ("... ceiling of 2.5 normal days (17.35%)"), as the file prints it */
export const ceilingOf = (p: Plan): number | null => { const m = /ceiling of [^(]*\(([\d.]+)%\)/.exec(p.reason ?? ""); return m ? Number(m[1]) : null; };
export const hasPlan = (p: Plan) => p.status === "plan";
export const entryOf = (p: Plan) => (p.entry_kind === "NEXT_OPEN" ? p.reference_entry : p.trigger ?? p.reference_entry);
export const entryWord = (p: Plan) => (p.entry_kind === "NEXT_OPEN" ? "buy next open, ref." : "buy-stop");
/** the order as text only (the button copies it; nothing is placed) */
export function orderText(r: PolyRow, capital: number): string {
  const p = r.plan;
  if (!hasPlan(p)) return "";
  const ent = p.entry_kind === "NEXT_OPEN" ? `Buy ${r.sym} at the next open (reference: tonight's close ${px(p.reference_entry)})` : `Buy-stop ${r.sym} at ${px(p.trigger)} next session`;
  return `${ent}; stop ${px(p.stop)} (${p.risk_pct}% risk); sell half at ${px(p.plus3r)} (3x the risk), trail the rest; ${p.shares ?? 0} shares on ${rs(capital)} (${p.risk_rs != null ? rs(p.risk_rs) : "n/a"} at risk). ${r.playbook.name}: ${r.evidence.tier_words}. Research output, not a recommendation.`;
}
