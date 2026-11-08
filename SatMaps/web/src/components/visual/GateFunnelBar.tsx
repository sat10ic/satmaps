import "./visual_primitives.css";

/* VG-11a: the 5-gate bottleneck funnel. Counts come from setups.json gateBottleneck,
   which counts the same ready + almost cohort the panels below draw. */
export interface BottleneckGate { pass: number; near: number; fail: number; total: number }
export interface Bottleneck {
  cohorts?: number;
  gates?: Record<string, BottleneckGate & { soft?: boolean }>;
  tiers?: Record<string, number>;
}
const ORDER: [string, string][] = [["cap", "Turnover"], ["path", "Path (label)"], ["tight", "Tight base"], ["vol", "Daily swing"], ["room", "Clear room"]];
const TIER_WORD: Record<string, string> = { STRICT_READY: "4 of 4 hard gates", NEAR_MISS_READY: "one gate near", FORMING: "forming", VETOED: "vetoed" };

export function GateFunnelBar({ bn, active, onPick }: { bn?: Bottleneck | null; active?: string | null; onPick?: (id: string) => void }) {
  const gates = bn?.gates;
  if (!gates) return null;
  const cohorts = bn?.cohorts ?? 0;
  return (
    <div className="vz-funnel" role="group" aria-label="How many stocks pass each quality gate">
      {ORDER.map(([id, label]) => {
        const g = gates[id];
        if (!g) return null;
        const pct = (n: number) => `${(100 * n) / Math.max(1, g.total)}%`;
        return (
          <button key={id} type="button" className={"vz-fgate" + (g.soft ? " is-label" : "") + (active === id ? " is-active" : "")}
            onClick={() => onPick?.(id)} title={g.soft ? "Path is a label (smooth or choppy), not a gate: a choppy path is flagged, never blocked." : `${label}: ${g.pass} pass, ${g.near} are near, ${g.fail} fail, of ${g.total}`}>
            <span className="vz-fgate-l">{label}</span>
            <span className="vz-fstack">
              <em className="is-pass" style={{ width: pct(g.pass) }} />
              <em className="is-near" style={{ width: pct(g.near) }} />
              <em className="is-fail" style={{ width: pct(g.fail) }} />
            </span>
            <span className="vz-fgate-v">{g.soft ? <i>label</i> : <>{g.pass}<i>/{g.total}</i></>}</span>
          </button>
        );
      })}
      <span className="vz-fnote">{cohorts} stocks in the funnel · {bn?.tiers?.STRICT_READY ?? 0} clear all 4 hard gates</span>
    </div>
  );
}

/* VG-11b: setup family expectancy. Replaces the dead "Backtest pending" box. */
export interface SetupEdge {
  setupType: string; name: string; code: string; family: string;
  triggeredCount: number; winRate1R: number | null; meanR15d?: number | null; meanR15dCI95?: [number, number] | null; meanR15dN?: number | null;
  avgRoomR: number | null; readyCount: number; nearMissCount: number; status: string;
}

export function SetupEdgeMatrix({ rows, onPick, studyOf }: { rows?: SetupEdge[] | null; onPick?: (name: string) => void; studyOf?: (setupType: string) => { label: string; tip: string } | null }) {
  if (!rows?.length) return <p className="ste-line">No trigger history is long enough to measure yet.</p>;
  return (
    <div className="vz-edge" role="table" aria-label="Setup family results after the trigger">
      {rows.map((r) => {
        const v = r.meanR15d ?? null;
        const lo = -1, hi = 2;
        const clamped = v == null ? 0 : Math.max(lo, Math.min(hi, v));
        const zero = ((0 - lo) / (hi - lo)) * 100;
        const pos = ((clamped - lo) / (hi - lo)) * 100;
        const width = Math.abs(pos - zero);
        const left = Math.min(pos, zero);
        return (
          <button key={r.setupType} type="button" className="vz-erow" role="row" onClick={() => onPick?.(r.name)}
            title={`${r.name}: ${r.triggeredCount} triggers, ${r.winRate1R ?? "–"}% reached one R, median ${v == null ? "–" : v.toFixed(1)}R after 15 sessions`}>
            <span className="vz-ename" role="cell">{r.name}</span>
            <span className="vz-en" role="cell">{r.triggeredCount}</span>
            <span className="vz-ebar" role="cell">
              <i style={{ left: `${left}%`, width: `${width}%`, background: v != null && v >= 0 ? "var(--up)" : "var(--down)" }} />
              <u style={{ left: `${zero}%` }} aria-hidden="true" />
            </span>
            <span className={"vz-eval " + (v == null ? "" : v >= 0 ? "is-up" : "is-down")} role="cell">{v == null ? "–" : `${v > 0 ? "+" : ""}${v.toFixed(1)}R`}</span>
            <span className="vz-ewin" role="cell">{r.winRate1R == null ? "–" : `${r.winRate1R}%`}</span>
            <span className="vz-ecount" role="cell">{r.readyCount}<i>+{r.nearMissCount}</i></span>
            {(() => { const st = studyOf ? studyOf(r.setupType) : null; return <span className="vz-estudy" role="cell" title={st?.tip ?? "No lab study tests this setup type yet"}>{st ? st.label : "not studied"}</span>; })()}
          </button>
        );
      })}
      <div className="vz-ehead">
        <span>median result 15 sessions after the trigger, in R · right of the line wins</span>
        <span>win % = reached +1R · study = lab verdict</span>
      </div>
    </div>
  );
}

export { TIER_WORD };
