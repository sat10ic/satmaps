/* SU3 view switch: NEW = win-rate dot plot (share of triggers that reached +1R, n printed, types under 10 triggers hatched and labelled "too few").
   CLASSIC = the old bars (SetupEdgeMatrix, unchanged). No -1.0R bars: the median of a stop-heavy sample is the stop itself
   (setups.json setupTypeEdge.medianR15d), so no R column is drawn. Mean R per type is not in the data yet (meanR15d) and the chart says so. */
import { ViewSwap, ViewToggle, useViewMode } from "@/components/viz";
import { SetupEdgeMatrix, type SetupEdge } from "./GateFunnelBar";

export function SetupEdgeChart({ rows, onPick, studyOf }: { rows?: SetupEdge[] | null; onPick?: (name: string) => void; studyOf?: (setupType: string) => { label: string; tip: string } | null }) {
  const [mode, setMode] = useViewMode("SU3");
  return (
    <div className="viz-su3">
      <div className="rd-viz-bar"><ViewToggle id="SU3" mode={mode} onMode={setMode} label="Setup type view" /></div>
      <ViewSwap mode={mode} views={{ new: <WinRateDots rows={rows} onPick={onPick} />, classic: <SetupEdgeMatrix rows={rows} onPick={onPick} studyOf={studyOf} /> }} />
    </div>
  );
}

export function WinRateDots({ rows, onPick }: { rows?: SetupEdge[] | null; onPick?: (name: string) => void }) {
  if (!rows?.length) return <p className="ste-line">No trigger history is long enough to measure yet.</p>;
  const sorted = [...rows].sort((a, b) => (b.winRate1R ?? -1) - (a.winRate1R ?? -1) || b.triggeredCount - a.triggeredCount);
  return (
    <div className="viz-wr" data-viz-chart="" role="table" aria-label="Win rate by setup type">
      <div className="viz-wr-sort">Sorted by win rate (share of triggers that reached +1R). Mean R is net of snipe costs at session 15, with its 95% bootstrap CI. Hatched and "too few" = under 10 triggers.</div>
      <div className="viz-wr-axis" aria-hidden="true"><span /><span className="viz-wr-ticks">{[0, 25, 50, 75, 100].map((t) => <span key={t} style={{ left: `${t}%` }}>{t}%</span>)}</span><span /><span /><span /></div>
      <div className="viz-wr-head"><span>setup type</span><span>win rate (reached +1R)</span><span>%</span><span>triggers</span><span>mean R, 15 sessions (95% CI)</span></div>
      {sorted.map((r) => {
        const few = r.triggeredCount < 10, w = r.winRate1R;
        return (
          <div key={r.setupType} role="row" className={"viz-wr-row" + (few ? " is-few" : "")} onClick={() => onPick?.(r.name)} title={`${r.name}: ${r.triggeredCount} triggers, ${w ?? "–"}% reached +1R`}>
            <span role="cell" className="viz-wr-name">{r.name}</span>
            <span role="cell" className="viz-wr-track">
              {few && <i className="viz-wr-hatch tex-hatch" />}
              {w != null && <b className="viz-wr-dot" data-viz-mark={r.setupType} data-hc-title={r.name} data-hc-lines={`${w}% of ${r.triggeredCount} triggers reached +1R${few ? " (too few to read: under 10)" : ""}`} style={{ left: `${Math.max(0, Math.min(100, w))}%` }} />}
            </span>
            <span role="cell" className="viz-wr-val">{w == null ? "–" : `${w}%`}</span>
            <span role="cell" className="viz-wr-n">n {r.triggeredCount}{few ? " · too few" : ""}</span>
            <span role="cell" className="viz-wr-mean">{r.meanR15d == null ? "not in data" : `${r.meanR15d > 0 ? "+" : r.meanR15d < 0 ? "−" : ""}${Math.abs(r.meanR15d).toFixed(2)}R${r.meanR15dCI95 ? ` · CI ${r.meanR15dCI95[0].toFixed(2)} to ${r.meanR15dCI95[1].toFixed(2)}` : ""} · n ${r.meanR15dN ?? "–"}`}</span>
          </div>
        );
      })}
    </div>
  );
}
