/* Concept 3 adapter (MARKET breadth river): the last 60 sessions of monitor.json breadth and legacy desk stance (chart.verdict),
   the separate legacy dip-buy state, cluster scores and group moves. None of these are PE router history.
   Missing days stay null and the view says so; nothing is interpolated. */
import { useMemo } from "react";
import { useJsonOnce } from "@/components/viz/dataOnce";
import { isNum } from "./conceptLayout";
import type { TodayIn } from "./conceptConstellation";

export const BREADTH_N = 60;
type Num = number | null;

export interface MonitorIn {
  hist?: Record<string, (Num | string | undefined)[]> & { d?: string[] };
  chart?: { d?: string[]; verdict?: (string | null)[] };
  verdict?: {
    verdict?: string | null; since?: string | null; sessions?: number | null; regimeLabel?: string | null; breadthPct?: number | null;
    regime?: { state?: string | null; daysSinceFlush?: number | null; lastFlush?: string | null } | null;
  } | null;
}
export interface RadarIn { history?: { dates?: string[]; groups?: Record<string, { score?: Num[]; rank?: Num[] } | undefined> } }

export const BREADTH_KEYS = ["adv", "dec", "up4", "dn4", "a20", "a50", "a200", "nh", "nl"] as const;
export interface BreadthModel {
  d: string[];
  adv: Num[]; dec: Num[]; up4: Num[]; dn4: Num[]; a20: Num[]; a50: Num[]; a200: Num[]; nh: Num[]; nl: Num[];
  verdict: (string | null)[];
  regime: { state: string | null; since: string | null; sessions: number | null; label: string | null; breadthPct: number | null; daysSinceFlush: number | null; lastFlush: string | null };
  /* cluster score by industry name, per radar date (`radarDates` is the index base of each score array) */
  radarDates: string[];
  groupScore: Record<string, { score: Num[]; rank: Num[] }>;
  /* per date, every group with at least 5 members: its median move that day (percent) */
  groupMove: Map<string, { name: string; n: number; v: number }[]>;
  missing: string[];
}

export function buildBreadth(m: MonitorIn, radar: RadarIn | null, today: TodayIn | null, N = BREADTH_N): BreadthModel {
  const h = m.hist ?? {};
  const d = (h.d as string[] | undefined) ?? [];
  const from = Math.max(0, d.length - N);
  const slice = (k: string): Num[] => ((h[k] as (Num | string)[] | undefined) ?? []).slice(from).map((v) => (isNum(v) ? v : null));
  const dates = d.slice(from);
  const regimeByDay = new Map<string, string | null>();
  (m.chart?.d ?? []).forEach((day, i) => regimeByDay.set(day, m.chart?.verdict?.[i] ?? null));
  const v = m.verdict ?? null;
  const groupScore: Record<string, { score: Num[]; rank: Num[] }> = {};
  for (const [k, g] of Object.entries(radar?.history?.groups ?? {})) {
    if (!k.startsWith("ind:") || !g) continue;
    groupScore[k.slice(4)] = { score: g.score ?? [], rank: g.rank ?? [] };
  }
  const groupMove = new Map<string, { name: string; n: number; v: number }[]>();
  for (const g of today?.groups?.industry ?? []) {
    if (g.count < 5 || !g.seq20) continue;
    for (const [day, val] of g.seq20) {
      if (!isNum(val)) continue;
      groupMove.set(day, [...(groupMove.get(day) ?? []), { name: g.name, n: g.count, v: val }]);
    }
  }
  const missing: string[] = [];
  const verdictNull = regimeByDay.size ? dates.filter((day) => !regimeByDay.get(day)).length : dates.length;
  if (verdictNull) missing.push(`legacy desk stance missing for ${verdictNull} of ${dates.length} days (monitor.json chart.verdict)`);
  if (!Object.keys(groupScore).length) missing.push("group cluster scores: missing (cluster_radar.json history)");
  const scoreDates = radar?.history?.dates ?? [];
  const lastScore = scoreDates[scoreDates.length - 1];
  const firstMove = [...groupMove.keys()].sort()[0];
  if (firstMove) missing.push(`group median moves are kept for the last ${groupMove.size} sessions only (from ${firstMove}, today_slice groups[].seq20)`);
  if (lastScore && dates.length) missing.push(`cluster scores run to ${lastScore}`);
  return {
    d: dates,
    adv: slice("adv"), dec: slice("dec"), up4: slice("up4"), dn4: slice("dn4"), a20: slice("a20"), a50: slice("a50"), a200: slice("a200"), nh: slice("nh"), nl: slice("nl"),
    verdict: dates.map((day) => regimeByDay.get(day) ?? null),
    regime: {
      state: v?.regime?.state ?? v?.verdict ?? null, since: v?.since ?? null, sessions: v?.sessions ?? null, label: v?.regimeLabel ?? null,
      breadthPct: v?.breadthPct ?? null, daysSinceFlush: v?.regime?.daysSinceFlush ?? null, lastFlush: v?.regime?.lastFlush ?? null,
    },
    radarDates: scoreDates, groupScore, groupMove, missing,
  };
}

export function useBreadth(): { model: BreadthModel | null; err: string | null } {
  const mon = useJsonOnce<MonitorIn>("/data/monitor.json");
  const rad = useJsonOnce<RadarIn>("/data/cluster_radar.json");
  const tod = useJsonOnce<TodayIn>("/data/today_slice.json");
  const model = useMemo(
    () => (mon.data ? buildBreadth(mon.data, rad.data ?? null, tod.data ?? null) : null),
    [mon.data, rad.data, tod.data],
  );
  return { model, err: mon.err ?? null };
}
