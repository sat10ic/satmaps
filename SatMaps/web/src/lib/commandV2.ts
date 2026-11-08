/* COMMAND v2 (overhaul v2 grammar pass, 8 Nov 2026). Pure data functions for the big-buyer screen.
   Brief: design/ux_overhaul/briefs/V2_COMMAND_2026-11.md. Sources: presence.json rows (footprint stack), setups.json stocks[].graded + readyAll (report card / ready list),
   snipe_ledger_summary.json byMood (strong stocks that dipped), the wheel model's industries (today_slice.json). No study, sizing or ranking rule changes. */
import type { PresRow } from "./presence";
import { unusualBuying, moodVerdictWord } from "./plain";

/* the band strips: delivery and order size are z-scores against the stock's own last 20 sessions; "normal" = within one deviation.
   Price vs the big buyers' cost = close vs the delivery-weighted average price of the last 120 sessions (about six months); "at their cost" = within 5 %. */
export const Z_DOMAIN: [number, number] = [-2, 8];
export const Z_NORMAL: [number, number] = [-1, 1];
export const COST_DOMAIN: [number, number] = [-25, 35];
export const COST_NEAR: [number, number] = [-5, 5];
export const MOVE_MAX = 20; /* today-move bar: full width = 20 % */

export const unit = (v: number, [lo, hi]: [number, number]): number => Math.max(0, Math.min(1, (v - lo) / (hi - lo)));

export interface Strip { key: "deliv" | "tickets" | "cost"; value: number | null; x: number | null; band: [number, number]; clipped: boolean; word: string; hover: string }
export interface FpRow {
  s: string; rank: number; score100: number; signs: number; tier: string; move: number | null;
  strips: Strip[]; graded: number | null; ready: boolean; weakReason: string | null; hover: string;
}

export function zWord(z: number | null | undefined, what: string): string {
  if (z == null || !Number.isFinite(z)) return `${what}: not read`;
  if (z >= 3) return `${what} far above its normal`;
  if (z >= 1) return `${what} above its normal`;
  if (z > -1) return `${what} about normal`;
  return `${what} below its normal`;
}
export function costWord(pct: number | null | undefined): string {
  if (pct == null || !Number.isFinite(pct)) return "price vs big buyers' cost: not read";
  if (pct < COST_NEAR[0]) return `${Math.abs(pct).toFixed(0)}% below the big buyers' six-month cost`;
  if (pct <= COST_NEAR[1]) return "near the big buyers' six-month cost";
  return `${pct.toFixed(0)}% above the big buyers' six-month cost`;
}

function strip(key: Strip["key"], v: number | null | undefined, dom: [number, number], band: [number, number], word: string, hover: string): Strip {
  const ok = v != null && Number.isFinite(v);
  return { key, value: ok ? v! : null, x: ok ? unit(v!, dom) : null, band: [unit(band[0], dom), unit(band[1], dom)], clipped: ok ? v! < dom[0] || v! > dom[1] : false, word, hover };
}

type PresRowV2 = PresRow & { deliv_z_20d?: number | null; ticket_z_20d?: number | null; close_vs_dvwap120_pct?: number | null; dvwap120?: number | null; deliv_accum_ratio_10_50?: number | null; graded_absorption_score?: number | null; dvwap_chip_state?: string | null; backdrop_sentence?: string | null };

/* consistency rule 5: a top row whose drawn strip sits inside or below the normal band says so on the row */
export function weakReasonOf(r: PresRowV2): string | null {
  const w: string[] = [];
  if (r.deliv_z_20d != null && r.deliv_z_20d < Z_NORMAL[1]) w.push("delivery normal");
  if (r.ticket_z_20d != null && r.ticket_z_20d < Z_NORMAL[1]) w.push("order size normal");
  if (r.close_vs_dvwap120_pct != null && r.close_vs_dvwap120_pct < COST_NEAR[0]) w.push("below their cost");
  return w.length ? w.join(" · ") : null;
}

export interface GradedLite { score_0_100?: number | null }
export function fpRows(rows: PresRow[], stocks: Record<string, { graded?: GradedLite | null }> | null | undefined, readyAll: string[] | null | undefined): FpRow[] {
  const ready = new Set(readyAll ?? []);
  const top = rows.filter((r) => unusualBuying(r.tier)).sort((a, b) => (a.rank ?? 1e9) - (b.rank ?? 1e9) || b.score - a.score);
  return top.map((r0, i) => {
    const r = r0 as PresRowV2;
    const g = stocks?.[r.s]?.graded?.score_0_100;
    const graded = typeof g === "number" && Number.isFinite(g) ? g : null;
    const d = strip("deliv", r.deliv_z_20d, Z_DOMAIN, Z_NORMAL, zWord(r.deliv_z_20d, "delivery"), `Delivery today vs its own last 20 sessions: ${r.deliv_z_20d?.toFixed(1) ?? "not read"} deviations. Delivery 10-day vs 50-day: ${r.deliv_accum_ratio_10_50?.toFixed(2) ?? "not read"}×.`);
    const t = strip("tickets", r.ticket_z_20d, Z_DOMAIN, Z_NORMAL, zWord(r.ticket_z_20d, "order size"), `Average order size today vs its own last 20 sessions: ${r.ticket_z_20d?.toFixed(1) ?? "not read"} deviations.`);
    const c = strip("cost", r.close_vs_dvwap120_pct, COST_DOMAIN, COST_NEAR, costWord(r.close_vs_dvwap120_pct), `Close vs the delivery-weighted average price of the last 120 sessions (₹${r.dvwap120?.toFixed(1) ?? "not read"}): ${r.close_vs_dvwap120_pct?.toFixed(1) ?? "not read"}%. Reading: ${(r.dvwap_chip_state ?? "not read").toLowerCase().replace(/_/g, " ")}. Absorption score ${r.graded_absorption_score?.toFixed(2) ?? "not read"}.`);
    return {
      s: r.s, rank: i + 1, score100: Math.round(Math.max(0, Math.min(1, r.score)) * 100), signs: r.exceptionCount ?? 0, tier: String(r.tier), move: r.retPct ?? null,
      strips: [d, t, c], graded, ready: ready.has(r.s), weakReason: weakReasonOf(r),
      hover: `${r.plain}${r.backdrop_sentence ? `\n${r.backdrop_sentence}` : ""}`,
    };
  });
}

/* the ready-list link: how many big-buyer names carry a report card, how many are on tonight's ready list */
export function readyLink(rows: FpRow[]): { total: number; scored: number; onReady: number } {
  return { total: rows.length, scored: rows.filter((r) => r.graded != null).length, onReady: rows.filter((r) => r.ready).length };
}

/* the swarm under the 0-100 report card: one dot per scored stock, binned by 2 points and stacked */
export interface SwarmDot { s: string; x: number; k: number; big: boolean; ready: boolean; score: number }
export function swarm(stocks: Record<string, { graded?: GradedLite | null }> | null | undefined, big: Set<string>, ready: Set<string>): SwarmDot[] {
  const all = Object.entries(stocks ?? {}).flatMap(([s, v]) => { const g = v.graded?.score_0_100; return typeof g === "number" && Number.isFinite(g) ? [{ s, score: g }] : []; }).sort((a, b) => a.score - b.score || a.s.localeCompare(b.s));
  const bins = new Map<number, number>();
  return all.map(({ s, score }) => { const b = Math.max(0, Math.min(49, Math.floor(score / 2))); const k = bins.get(b) ?? 0; bins.set(b, k + 1); return { s, x: (b * 2 + 1) / 100, k, big: big.has(s), ready: ready.has(s), score }; });
}

/* industries with two or more big-buyer names: one stacked bar each, one segment per name, width = signs on */
export interface IndStack { ind: string; names: { s: string; signs: number }[]; signs: number }
export function industryStacks(items: { s: string; ind: string | null | undefined; exc: number | null | undefined }[], min = 2): { stacks: IndStack[]; singles: number; noIndustry: number } {
  const by = new Map<string, { s: string; signs: number }[]>();
  let noIndustry = 0;
  for (const it of items) {
    if (!it.ind) { noIndustry++; continue; }
    by.set(it.ind, [...(by.get(it.ind) ?? []), { s: it.s, signs: it.exc ?? 0 }]);
  }
  const all = [...by].map(([ind, names]) => ({ ind, names: names.sort((a, b) => b.signs - a.signs || a.s.localeCompare(b.s)), signs: names.reduce((a, n) => a + n.signs, 0) }));
  const stacks = all.filter((x) => x.names.length >= min).sort((a, b) => b.signs - a.signs || a.ind.localeCompare(b.ind));
  return { stacks, singles: all.filter((x) => x.names.length < min).length, noIndustry };
}

/* strong stocks that dipped: the paper ledger of the dip-buy entry in tonight's mood, last 40 trades */
export interface SnipeWin { n?: number; sessions?: number; meanR?: number | null; ci95?: [number, number] | null; insufficient?: boolean }
export function dipVerdict(byMood: Record<string, { last40?: SnipeWin }> | null | undefined, mood: string | null | undefined): { word: string; window: string; n: number | null; hover: string } {
  const w = mood ? byMood?.[mood]?.last40 : undefined;
  if (!mood || !w || typeof w.n !== "number") return { word: moodVerdictWord(null, mood, 0), window: "all states (no per-mood data yet)", n: null, hover: "snipe_ledger_summary.json byMood has no row for tonight's mood." };
  const ev = w.n < 20 || w.insufficient ? "INSUFFICIENT-N" : w.ci95 && w.ci95[1] < 0 ? "CONTRADICTED" : w.ci95 && w.ci95[0] > 0 ? "PROMISING-IN-STATE" : "UNDER_TEST";
  return {
    word: moodVerdictWord(ev, mood, w.n),
    window: `in this state · last ${w.n} trades${typeof w.sessions === "number" ? ` (${w.sessions} sessions)` : ""}`,
    n: w.n,
    hover: `Dip-buy paper ledger in ${mood} markets, last ${w.n} trades over ${w.sessions ?? "?"} sessions: average ${w.meanR != null ? (w.meanR >= 0 ? "+" : "") + w.meanR.toFixed(2) : "not read"} per 1 risked${w.ci95 ? `, likely range ${w.ci95[0].toFixed(2)} to ${w.ci95[1].toFixed(2)}` : ""}. Evidence word ${ev}.`,
  };
}
