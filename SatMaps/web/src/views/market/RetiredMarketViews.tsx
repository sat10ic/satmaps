import { useState } from "react";
import { usePeDoc } from "@/components/pe/PeEngine";
import { GroupConstellationPanel } from "@/views/radar/GroupConstellation";
import { ChartCard } from "@/components/lieflat/core";
import { F10DotHeat } from "@/components/lieflat/F10DotHeat";
import type { SecHeat } from "./SectorHeatView";

/** Alternate drawings remain inspectable here; MARKET has one sector rendering. */
export function RetiredMarketViews() {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary>Retired MARKET drawings · moved 8 Nov 2026</summary>
    {open && <RetiredMarketContent />}
  </details>;
}

function RetiredMarketContent() {
  const monitor = usePeDoc<{ secHeat: SecHeat }>("monitor.json");
  const S = monitor.doc?.secHeat;
  const rows = S?.rows.map(r => ({ key: r.sector, label: `${r.sector} (${r.n})`, values: r.v, last: r.v[r.v.length-1] })) ?? [];
  const strong = rows.filter(r => (r.last ?? 0) >= 50).length;
  const labels: Record<number,string> = {};
  [0,5,10,15,20,25,(S?.d.length ?? 1)-1].forEach(j => { if(S?.d[j]) labels[j] = `${S.d[j]!.slice(8)}/${S.d[j]!.slice(5,7)}`; });
  return <>
    <p>MARKET uses the faster sector strip. The constellation also remains on RADAR. These alternate drawings retain their data and hover facts.</p>
    <GroupConstellationPanel compact />
    {S ? <ChartCard id="F10" title={`${strong} of ${rows.length} sectors have half or more of their stocks in an uptrend`} sub="one dot = one sector on one session · dot area = share of its stocks above the 50-day average · tiny dot = under 5 % · last 30 sessions" src="Dot heat · NSE end-of-day breadth by sector">
      <F10DotHeat rows={rows} colLabels={labels} rowH={22} colW={15} labelW={236} maxV={100} quiet={5} rowLines={false} rLimit={8}
        endText={r => { const v = rows.find(x => x.key === r.key)?.last; return v == null ? "–" : `${v}%`; }}
        title={(r,j,v) => `${rows.find(x => x.key === r.key)?.label ?? r.key} · ${S.d[j]}: ${v}% above the 50-day average`} />
    </ChartCard> : <p>Sector history is not available yet.</p>}
  </>;
}
