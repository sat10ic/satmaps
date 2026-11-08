/* TODAY v2 data layer (pure; brief design/ux_overhaul/briefs/V2_TODAY_2026-11.md). No React, no fetching. */
import { up20Cells, type Up20 } from "@/lib/up20";
import type { Flow, Group, Period, Row } from "@/lib/todaySlice";
import { isSmallShare } from "./todayWords";

export const MIN_GROUP = 5; /* groups under 5 stocks leave the ranked views (same rule as the v1 list, MICRO_MIN) */
export const HERO_ROWS = 8;
export const CLIMB_ROWS = 8;
export const RIBBON_DAYS = 20;

/* Money-weighted return of a group in a window; falls back to the plain median while the nightly enrichment is absent. */
export const groupRet = (g: Group, p: Period): number | null => {
  const w = g.win[p];
  if (!w) return null;
  return w.tw ?? w.median ?? null;
};
export const ranked = (g: Group): boolean => g.name !== "(unmapped)" && g.count >= MIN_GROUP;

export interface MoveDay { d: string; v: number | null }
export interface MemberCell { s: string; v: number | null; big: boolean }
export interface MoveRow { name: string; count: number; ret: number | null; up: number; n: number; days: MoveDay[]; cells: MemberCell[]; small: boolean }

/* The last N sessions of the group's daily money-weighted move (seq20tw, else seq20), oldest first. */
export function moveDays(g: Group, n = RIBBON_DAYS): MoveDay[] {
  const seq = g.seq20tw ?? g.seq20 ?? [];
  return seq.slice(-n).map(([d, v]) => ({ d, v: typeof v === "number" && Number.isFinite(v) ? v : null }));
}

/* One cell per member stock: rose first (largest first), then flat, then fell. big = big buyers present (presence.json). */
export function memberCells(g: Group, rowsBy: Map<string, Row>, p: Period, bigBuyers: Set<string>): MemberCell[] {
  return g.members
    .map((s) => { const r = rowsBy.get(s); const v = r?.ret[p]; return { s, v: typeof v === "number" ? v : null, big: bigBuyers.has(s) }; })
    .sort((a, b) => (b.v ?? -1e9) - (a.v ?? -1e9));
}

export function moveRows(list: Group[], rowsBy: Map<string, Row>, p: Period, bigBuyers: Set<string>, n = HERO_ROWS): MoveRow[] {
  return list.slice(0, n).map((g) => {
    const w = g.win[p];
    return { name: g.name, count: g.count, ret: groupRet(g, p), up: w?.up ?? 0, n: w?.n ?? 0, days: moveDays(g), cells: memberCells(g, rowsBy, p, bigBuyers), small: isSmallShare(w?.n ?? 0) };
  });
}

/* How many ranked groups rose in the window (for the headline). */
export function groupsRose(groups: Group[], p: Period): { rose: number; of: number } {
  const L = groups.filter(ranked).map((g) => groupRet(g, p)).filter((v): v is number => v != null);
  return { rose: L.filter((v) => v > 0).length, of: L.length };
}

/* Day type from the share of groups that rose: broad rise (60%+), broad fall (40% or less rose), else mixed. */
export function dayType(rose: number, of: number): "Broad rise" | "Broad fall" | "Mixed day" | null {
  if (of <= 0) return null;
  const s = rose / of;
  return s >= 0.6 ? "Broad rise" : s <= 0.4 ? "Broad fall" : "Mixed day";
}

export interface ClimbRow { name: string; count: number; small: boolean; ranks: (number | null)[]; climb: number; rising: boolean; cells: (number | null)[] | null; surge: number | null; busiest: string | null; up: number; n: number }
/* Emerging themes (producer rule unchanged, todaySlice.emergingThemes) as rank lines: 3 months, 1 month, 1 week, today. */
export function climbRows(emerging: Group[], flow: Map<string, Flow>, n = CLIMB_ROWS): ClimbRow[] {
  return emerging.slice(0, n).map((g) => {
    const f = flow.get(g.name);
    const w = g.win["1D"];
    return {
      name: g.name, count: g.count, small: g.count < MIN_GROUP,
      ranks: [f?.r3M ?? null, f?.r1M ?? null, f?.r5D ?? null, f?.r1D ?? null], climb: f?.climb ?? 0, rising: !!f?.rising,
      cells: up20Cells(g.up20 as Up20 | undefined, 10), surge: g.surgeShare ?? null, busiest: g.reactorTop?.[0] ?? null, up: w?.up ?? 0, n: w?.n ?? 0,
    };
  });
}

export interface Dot { name: string; x: number; y: number; n: number }
/* Every ranked group as one dot: x = money-weighted return in the window, y = share of its stocks up (0-100). */
export function scatterDots(groups: Group[], p: Period): Dot[] {
  const out: Dot[] = [];
  for (const g of groups) {
    if (!ranked(g)) continue;
    const x = groupRet(g, p); const w = g.win[p];
    if (x == null || !w || !w.n) continue;
    out.push({ name: g.name, x, y: (100 * w.up) / w.n, n: g.count });
  }
  return out;
}
/* Named quadrant of one dot: broad = at least half its stocks moved with the group's return. */
export function quadrant(x: number, y: number): "broad rise" | "narrow rise" | "narrow fall" | "broad fall" {
  if (x >= 0) return y >= 50 ? "broad rise" : "narrow rise";
  return y < 50 ? "broad fall" : "narrow fall";
}
export function quadrantCounts(dots: Dot[]): Record<ReturnType<typeof quadrant>, number> {
  const c = { "broad rise": 0, "narrow rise": 0, "narrow fall": 0, "broad fall": 0 };
  for (const d of dots) c[quadrant(d.x, d.y)]++;
  return c;
}

/* Rank-line geometry helper: y position for a rank (1 = top) within [0, h]. */
export const rankY = (r: number, worst: number, h: number, pad = 3): number => pad + ((Math.max(1, r) - 1) / Math.max(1, worst - 1)) * (h - 2 * pad);
