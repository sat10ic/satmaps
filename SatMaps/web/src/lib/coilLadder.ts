/* FL1 coil ladder population and row building (pure). Spec: VISUAL_REDESIGN_SPEC_2026-11-01.md, FL1.
   Tightness is the TRUE RMV (today_slice.rows[].rmv). flowCohort.rmv is the 20-day average daily range and is never used as tightness. */
import { coilState, isTightState, type CoilState } from "@/components/viz/vizCore";
import { DEFINITIONS } from "./plain";

export interface LadderIn { s: string; ind: string | null; sub: string | null; rs63Pctile: number | null; rmv: number | null; adtvCr: number | null; ret1D?: number | null }
export interface LadderOpts { liqCr: number; rsMin: number; minTight: number; groupBy: "ind" | "sub"; tightMax?: number }
export interface LadderMember { s: string; rmv: number; rs: number; state: CoilState; ready: boolean; group: string }
export interface LadderRow {
  key: string; name: string; rank: number | null; n: number; strong: number; tight: number; coiling: number;
  members: LadderMember[]; upToday: number | null; tightest: LadderMember | null; own: boolean;
}
export interface Ladder { rows: LadderRow[]; own: LadderMember[]; population: number; strongCount: number; qualifying: number }

export const DEFAULT_LADDER: LadderOpts = { liqCr: 3, rsMin: DEFINITIONS.strong, minTight: 3, groupBy: "ind", tightMax: DEFINITIONS.tight };

/* groupRank: industry name -> rankTrajectory[-1] (1 = strongest). upByGroup: industry name -> win.1D.upPct (0-100). */
export function buildLadder(rows: LadderIn[], ready: Set<string>, opts: LadderOpts, groupRank: Map<string, number>, upByGroup: Map<string, number>): Ladder {
  const pop = rows.filter((r) => r.rmv != null && Number.isFinite(r.rmv) && r.rs63Pctile != null && Number.isFinite(r.rs63Pctile) && (r.adtvCr ?? 0) >= opts.liqCr);
  const tightMax = opts.tightMax ?? 15;
  const strong = pop.filter((r) => (r.rs63Pctile ?? 0) >= opts.rsMin);
  const member = (r: LadderIn, group: string): LadderMember => {
    const rmv = r.rmv ?? 0;
    return { s: r.s, rmv, rs: r.rs63Pctile ?? 0, state: coilState(rmv), ready: ready.has(r.s), group };
  };
  const byGroup = new Map<string, LadderIn[]>();
  for (const r of strong) {
    const g = opts.groupBy === "ind" ? r.ind : r.sub;
    if (!g) continue;
    byGroup.set(g, [...(byGroup.get(g) ?? []), r]);
  }
  const popCount = new Map<string, number>();
  for (const r of pop) { const g = opts.groupBy === "ind" ? r.ind : r.sub; if (g) popCount.set(g, (popCount.get(g) ?? 0) + 1); }

  const rowsOut: LadderRow[] = [], own: LadderMember[] = [];
  for (const [g, list] of byGroup) {
    const mem = list.map((r) => member(r, g)).sort((a, b) => a.rmv - b.rmv);
    const tightN = mem.filter((m) => (m.rmv <= tightMax)).length;
    if (tightN < opts.minTight) { mem.filter((m) => m.rmv <= tightMax).forEach((m) => own.push(m)); continue; }
    const coilN = mem.filter((m) => m.rmv <= 25).length;
    const rank = opts.groupBy === "ind" ? groupRank.get(g) ?? null : null;
    const up = opts.groupBy === "ind" ? upByGroup.get(g) ?? null : (() => {
      const pool = pop.filter((r) => r.sub === g && r.ret1D != null);
      return pool.length ? Math.round((100 * pool.filter((r) => (r.ret1D ?? 0) > 0).length) / pool.length) : null;
    })();
    rowsOut.push({ key: g, name: g, rank, n: popCount.get(g) ?? list.length, strong: mem.length, tight: tightN, coiling: coilN, members: mem, upToday: up, tightest: mem[0] ?? null, own: false });
  }
  /* rows: strongest group first (rank asc, unranked last), then most coiling */
  rowsOut.sort((a, b) => (a.rank ?? 1e9) - (b.rank ?? 1e9) || b.coiling / Math.max(1, b.strong) - a.coiling / Math.max(1, a.strong) || (a.key < b.key ? -1 : 1));
  own.sort((a, b) => a.rmv - b.rmv || (a.s < b.s ? -1 : 1));
  const qualifying = strong.filter((r) => (r.rmv ?? 99) <= tightMax).length;
  return { rows: rowsOut, own, population: pop.length, strongCount: strong.length, qualifying };
}

/* Tightest strong names for the right rail (RS >= rsMin only, RMV ascending). */
export function tightestRail(l: Ladder, rsMin: number, n = 12): LadderMember[] {
  const uniq = new Map<string, LadderMember>();
  for (const m of [...l.rows.flatMap((r) => r.members), ...l.own]) if (m.rs >= rsMin && !uniq.has(m.s)) uniq.set(m.s, m);
  return [...uniq.values()].sort((a, b) => a.rmv - b.rmv || (a.s < b.s ? -1 : 1)).slice(0, n);
}

/* Direct-label candidates (FL1 order): Ready names (at most 3), the 4 lowest-RMV strong names, the 3 highest-RS names with RMV <= 15. */
export function directLabelOrder(l: Ladder, rsMin: number): { key: string; priority: number }[] {
  const strong = [...l.rows.flatMap((r) => r.members), ...l.own].filter((m) => m.rs >= rsMin);
  const uniq = [...new Map(strong.map((m) => [m.s, m])).values()];
  const ready = uniq.filter((m) => m.ready).sort((a, b) => a.rmv - b.rmv).slice(0, 3);
  const lowest = [...uniq].sort((a, b) => a.rmv - b.rmv).slice(0, 4);
  const hiRs = uniq.filter((m) => m.rmv <= 15).sort((a, b) => b.rs - a.rs).slice(0, 3);
  const order = [...ready, ...lowest, ...hiRs];
  const out: { key: string; priority: number }[] = [];
  for (const m of order) if (!out.some((o) => o.key === m.s) && out.length < 10) out.push({ key: m.s, priority: 10 - out.length });
  return out;
}
