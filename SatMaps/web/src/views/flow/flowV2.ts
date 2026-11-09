/* FLOW v2 (overhaul v2 grammar pass, 9 Nov 2026): pure data helpers for the face. No React.
   Brief: design/ux_overhaul/briefs/V2_FLOW_2026-11.md. Every value comes from lib/conceptCoil (setups.json flowCohort)
   or today_slice.json groups.industry[].up20; nothing here changes a rule or a definition (display only). */
import { DEFINITIONS } from "@/lib/plain";
import { isEdge, type CoilInd, type CoilModel, type CoilRow } from "@/lib/conceptCoil";
import type { Up20 } from "@/lib/up20";
import { SPECIAL_SESSION_INFO } from "@/lib/specialSessions";

/* one line, three terms (coherence rule 6) */
export const FLOW_V2_EXPLAIN = "Coiling = daily range shrunk to a tightness score of 25 or less · tight = 15 or less · strong = stronger than 75 of 100 stocks over 3 months";
export const FLOW_V2_WATCH = "a coil is a watch signal, not an entry";
export const FLOW_V2_STATE_TAG = "all states (no per-mood data yet)";
/* the shared tightness axis: 60 at the left (loose) to 0 at the right (tightest). flowCohort rmvTrue tops out near 61.5; beyond 60 pins to the edge, the hover keeps the true value. */
export const AXIS_MAX = 60;
export const RULER_MAX = 40;
export const HEAT_N = 20;

export interface Stack { total: number; loose: number; near: number; tight: number; ultra: number; none: number; edges: number; prime: number; coiling: number; tightAll: number }
/* the four tightness states of the whole list (ULTRA / TIGHT / NEAR / LOOSE as conceptCoil writes them) */
export function stackCounts(m: CoilModel): Stack {
  const c = (st: CoilRow["tight"]) => m.rows.filter((r) => r.tight === st).length;
  return {
    total: m.counts.total, loose: c("LOOSE"), near: c("NEAR"), tight: c("TIGHT"), ultra: c("ULTRA"), none: c(null),
    edges: m.counts.edges, prime: m.counts.prime, coiling: m.counts.coiling, tightAll: m.counts.tight,
  };
}

export interface GroupRow {
  name: string; n: number; coiling: number; tight: number; edge: number; prime: number; share: number;
  med: number | null; medRs: number | null; arr: CoilRow[]; up: (number | null)[] | null; upDates: string[]; small: boolean;
}
/* rank basis: share coiling (coiling ÷ n), then coiling count, then size, then name; only groups with the minimum count are ranked (rule 3) */
export function groupRows(m: CoilModel, up20: Map<string, Up20>): { ranked: GroupRow[]; small: GroupRow | null; smallNames: string[]; smallRows: GroupRow[] } {
  const toRow = (g: CoilInd): GroupRow => {
    const u = up20.get(g.name) ?? null;
    return {
      name: g.name, n: g.n, coiling: g.coiling, tight: g.tight, edge: g.edge.length, prime: g.prime, share: g.share, med: g.med, medRs: g.medRs, arr: g.arr,
      up: u && u.length ? u.slice(-HEAT_N).map((e) => (e[1] == null ? null : e[1])) : null, upDates: (u ?? []).slice(-HEAT_N).map((e) => e[0]), small: g.n < DEFINITIONS.minimumCount,
    };
  };
  const rows = m.inds.map(toRow);
  const ranked = rows.filter((r) => !r.small).sort((a, b) => b.share - a.share || b.coiling - a.coiling || b.n - a.n || a.name.localeCompare(b.name));
  const smalls = rows.filter((r) => r.small).sort((a, b) => b.coiling - a.coiling || a.name.localeCompare(b.name));
  if (!smalls.length) return { ranked, small: null, smallNames: [], smallRows: [] };
  const arr = smalls.flatMap((r) => r.arr);
  const coiling = smalls.reduce((s, r) => s + r.coiling, 0);
  const small: GroupRow = {
    name: `${smalls.length} small groups`, n: arr.length, coiling, tight: smalls.reduce((s, r) => s + r.tight, 0), edge: smalls.reduce((s, r) => s + r.edge, 0),
    prime: smalls.reduce((s, r) => s + r.prime, 0), share: arr.length ? coiling / arr.length : 0, med: null, medRs: null, arr, up: null, upDates: [], small: true,
  };
  return { ranked, small, smallNames: smalls.map((r) => r.name), smallRows: smalls };
}

/* x on the shared tightness axis: tighter to the right */
export const tx = (v: number | null | undefined, w: number, max = AXIS_MAX): number => {
  const c = Math.max(0, Math.min(max, v ?? max));
  return ((max - c) / max) * w;
};

/* deterministic swarm: dots sorted by x take the first lane that is free; lanes alternate around the centre line */
export function swarm(xs: number[], r: number, lanes: number): number[] {
  const order = xs.map((x, i) => [x, i] as const).sort((a, b) => a[0] - b[0]);
  const last = Array.from({ length: lanes }, () => -Infinity);
  const out = new Array<number>(xs.length).fill(0);
  for (const [x, i] of order) {
    let k = last.findIndex((l) => x - l >= 2 * r + 0.4);
    if (k < 0) k = last.indexOf(Math.min(...last));
    last[k] = x;
    out[i] = k;
  }
  return out.map((k) => (k === 0 ? 0 : k % 2 ? -Math.ceil(k / 2) : Math.ceil(k / 2)));
}

export type DotKind = "edge" | "strong" | "weak";
export const dotKind = (c: CoilRow): DotKind => (isEdge(c) ? "edge" : c.rs != null && c.rs >= DEFINITIONS.strong ? "strong" : "weak");

/* heat cell: share of the industry's stocks up that session. Green above half, rust below, paper at half; null = hatched */
export function heatFill(v: number | null): string {
  if (v == null) return "rgba(18,17,16,0.05)"; /* session not recorded: faint, never a share */
  const d = (v - 50) / 50;
  const a = (0.08 + 0.62 * Math.min(1, Math.abs(d))).toFixed(2);
  return d >= 0 ? `rgba(47,125,79,${a})` : `rgba(179,65,43,${a})`;
}

export const fx1 = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : v.toFixed(1));

/* 8 Nov 2026 was a one-hour Muhurat session: volume figures for it are marked, from the shared lib/specialSessions constant (never a second copy) */
export function specialFlag(date: string | null | undefined): string {
  const s = date ? SPECIAL_SESSION_INFO[date] : undefined;
  return s ? `${date} was a short special session (${s.kind === "MUHURAT" ? "Muhurat" : s.kind.toLowerCase()}${s.minutes ? `, ${s.minutes} minutes` : ""}): volume not comparable` : "";
}
