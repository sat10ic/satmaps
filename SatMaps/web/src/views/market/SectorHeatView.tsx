/* Sector breadth, "where the move is". NEW = compact group constellation (concept 01, industry groups by momentum and breadth).
   CLASSIC = the sector strip (MK11, the view that was NEW: row = sector, column = session, cell = % of its stocks above the 50-day average, sorted by the
   change over the last 10 sessions). DOT HEAT = the F10 dot heat (passed in as `classic`, unchanged). Sector breadth per session is in monitor.json secHeat. */
import type { ReactNode } from "react";
import { HeatStrip, type HeatRow } from "@/components/viz";
import { PickedView, useViewPick, ViewPick } from "@/components/viz/ViewPick";
import { GroupConstellationPanel } from "@/views/radar/GroupConstellation";

export interface SecHeat { d: string[]; rows: { sector: string; n: number; v: (number | null)[] }[] }

export function SectorHeatView({ S, classic, holding = null, highlightMembers = null }: { S: SecHeat; classic: ReactNode; holding?: Set<string> | null; highlightMembers?: readonly string[] | null }) {
  const [view, setView] = useViewPick<"new" | "strip" | "dots">("MK-C1", ["new", "strip", "dots"], "new");
  return (
    <div className="viz-mk11">
      <div className="rd-viz-bar"><ViewPick id="MK-C1" value={view} options={[["new", "NEW"], ["strip", "CLASSIC"], ["dots", "DOT HEAT"]] as const} onChange={setView} label="Sector breadth view" /></div>
      <PickedView value={view} views={{ new: <GroupConstellationPanel compact highlightMembers={highlightMembers} />, strip: <SectorStrip S={S} holding={holding} />, dots: classic }} />
    </div>
  );
}

export function SectorStrip({ S, holding = null }: { S: SecHeat; holding?: Set<string> | null }) {
  const change = (v: (number | null)[]) => { const a = v[v.length - 1], b = v[Math.max(0, v.length - 11)]; return a != null && b != null ? a - b : -999; };
  const sorted = [...S.rows].sort((a, b) => change(b.v) - change(a.v));
  const rows: HeatRow[] = sorted.map((r) => {
    const last = r.v[r.v.length - 1] ?? null;
    return {
      key: r.sector, label: `${r.sector} (${r.n})`, cells: r.v, count: r.n,
      /* while a switchboard setup is hovered: its sectors stay lit, the others dim (group null = no VizScope dim on top) */
      highlight: holding ? holding.has(r.sector) : false, dim: holding ? !holding.has(r.sector) : false, group: holding ? null : undefined,
      title: `${r.sector}: ${last == null ? "–" : `${last}%`} of its stocks above the 50-day average today`,
      end: <span>{last == null ? "–" : `${last}%`}</span>,
    };
  });
  const strong = S.rows.filter((r) => (r.v[r.v.length - 1] ?? 0) >= 50).length;
  return (
    <HeatStrip rows={rows} dates={S.d} mode="sequential" sortLabel="Sorted by the change over the last 10 sessions (largest rise first)." ariaLabel={`Sector breadth, ${strong} of ${S.rows.length} sectors at 50% or more`}
      labelW={250} cellW={11} cellH={16} gap={2} />
  );
}
