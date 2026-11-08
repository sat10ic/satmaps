import { useEffect, useMemo, useState } from "react";
import { loadJson, type HistoryStore, type MetricsStore } from "@/lib/stores";
import SegmentedControl from "@/components/arc/segmented-control/segmented-control";
import { fmtNum, type Dir, type Pack, cmpNum } from "@/lib/pack";
import { useSelection } from "@/lib/store";

type Pt = { symbol: string; rmv: number; rvol: number; industry: string };

const AXIS_W = 48, H = 460, PAD = { t: 26, r: 16, b: 40 };

/* Flow = the cohort distribution on two declared readings (RMV tightness x,
   rvol20 activity y) with ascending/descending ordering controls and industry
   drill through member lists. Scatter x-axis is reversed: higher contraction
   right, matching the desk quadrant semantics. */
export function FlowView({ pack, onOpenSymbol }: { pack: Pack; onOpenSymbol: (s: string) => void }) {
  const [hist, setHist] = useState<HistoryStore | null>(null);
  const [mets, setMets] = useState<MetricsStore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [order, setOrder] = useState<"name" | "rmv" | "rvol">("rmv");
  const [dir, setDir] = useState<Dir>("desc");
  const [group, setGroup] = useState<string>("all");
  const sel = useSelection();

  useEffect(() => {
    Promise.all([
      loadJson<HistoryStore>("/data/rts_histories.json"),
      loadJson<MetricsStore>("/data/rts_metrics.json"),
    ]).then(([h, m]) => { setHist(h); setMets(m); }).catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
  }, []);

  const industries = useMemo(() => Array.from(new Set(pack.units.map((u) => u.industry))).sort(), [pack]);

  const points = useMemo<Pt[]>(() => {
    if (!hist || !mets) return [];
    const last = hist.dates[hist.dates.length - 1] ?? hist.asof;
    const out: Pt[] = [];
    for (const u of pack.units) {
      const hs = hist.symbols[u.symbol];
      const rmvSeries = mets.symbols[u.symbol]?.rmvByDate;
      let rmv: number | null = null;
      if (rmvSeries && rmvSeries[last] != null) rmv = rmvSeries[last];
      else if (hs?.rmv?.length) rmv = hs.rmv[hs.rmv.length - 1] ?? null;
      const rvol = u.rvol20;
      if (rmv == null || rvol == null) continue; // a missing coordinate is never plotted
      out.push({ symbol: u.symbol, rmv, rvol, industry: u.industry });
    }
    return out;
  }, [hist, mets, pack]);

  const filtered = useMemo(() => {
    let out = group === "all" ? points : points.filter((p) => p.industry === group);
    const val = (p: Pt) => (order === "rmv" ? p.rmv : order === "rvol" ? p.rvol : 0);
    if (order === "name") out = [...out].sort((a, b) => (dir === "asc" ? a.symbol.localeCompare(b.symbol) : b.symbol.localeCompare(a.symbol)));
    else out = [...out].sort((a, b) => cmpNum(dir)(val(a), val(b)) || a.symbol.localeCompare(b.symbol));
    return out;
  }, [points, group, order, dir]);

  const domains = useMemo(() => {
    const xs = points.map((p) => p.rmv), ys = points.map((p) => p.rvol);
    return {
      x: { lo: Math.min(...xs, 0), hi: Math.max(...xs, 100) },
      y: { lo: Math.min(...ys, 0), hi: Math.max(...ys, 1) },
    };
  }, [points]);

  if (error) return <div className="satmaps-panel satmaps-error" role="alert"><h2>Histories unavailable</h2><p>{error}</p></div>;

  const W = Math.max(560, filtered.length * 26 + AXIS_W * 2);

  return (
    <section className="satmaps-view" aria-label="Flow">
      <div className="satmaps-panel">
        <h2>Flow — how the cohort distributes on tightness and activity</h2>
        <p className="satmaps-hint">
          Each point is one name whose two declared readings exist. Vertical axis = activity (rvol20);
          horizontal axis = tightness (Raw RMV, reversed: more contracted sits further right). Missing
          readings are never plotted — a name with one missing reading is absent from this view.
        </p>
        <div className="satmaps-controls">          <SegmentedControl
            label="Group"
            options={[{ value: "all", label: "All industries" }, ...industries.slice(0, 8).map((i) => ({ value: i, label: i }))]}
            value={group}
            onValueChange={(v: string) => setGroup(v)}
          />          <SegmentedControl
            label="Order by"
            options={[{ value: "rmv", label: "Tightness" }, { value: "rvol", label: "Activity" }, { value: "name", label: "Name" }]}
            value={order}
            onValueChange={(v: string) => setOrder(v as typeof order)}
          />          <SegmentedControl
            label="Direction"
            options={[{ value: "desc", label: "Descending" }, { value: "asc", label: "Ascending" }]}
            value={dir}
            onValueChange={(v: string) => setDir(v as Dir)}
          />
        </div>
        {points.length === 0 && <p>Loading histories…</p>}
        {points.length > 0 && (
          <svg role="img" aria-label="Cohort distribution scatter" style={{ width: "100%", maxWidth: "100%", border: "1px solid var(--border-subtle)", background: "var(--surface)" }} viewBox={`0 0 ${W} ${H}`}>
            {/* y grid */}
            {[0, 0.25, 0.5, 0.75, 1].map((f) => {
              const y = PAD.t + f * (H - PAD.t - PAD.b);
              const v = domains.y.hi - f * (domains.y.hi - domains.y.lo);
              return (
                <g key={f}>
                  <line x1={AXIS_W} x2={W - AXIS_W} y1={y} y2={y} stroke="var(--border-subtle)" strokeWidth={1} />
                  <text x={AXIS_W - 6} y={y + 3} textAnchor="end" fontSize={11} fill="var(--text-muted)" className="satmaps-num">{fmtNum(v, 1)}</text>
                </g>
              );
            })}
            {/* y axis label */}
            <text x={12} y={PAD.t - 8} fontSize={11} fill="var(--text-secondary)">more activity ↑ (rvol20)</text>
            {/* x axis label */}
            <text x={AXIS_W} y={H - 8} fontSize={11} fill="var(--text-secondary)">← looser · more contracted (higher RMV) →</text>
            {filtered.map((p, i) => {
              const cx = AXIS_W + (i + 0.5) * ((W - AXIS_W * 2) / filtered.length);
              const cy = PAD.t + (1 - (p.rvol - domains.y.lo) / (domains.y.hi - domains.y.lo || 1)) * (H - PAD.t - PAD.b);
              const isSel = sel.symbol === p.symbol;
              return (
                <g key={p.symbol} data-nav>
                  <circle
                    cx={cx} cy={cy} r={isSel ? 6 : 4.5}
                    fill={isSel ? "var(--text)" : group === "all" ? "var(--foreground)" : "var(--text)"}
                    stroke={isSel ? "var(--border-strong)" : "none"}
                    strokeWidth={isSel ? 2 : 0}
                  />
                  <text x={cx} y={H - PAD.b + 14} textAnchor="middle" fontSize={11}
                    fill={isSel ? "var(--text)" : "var(--text-muted)"} className="satmaps-num"
                    style={{ cursor: "pointer" }}
                    onClick={() => onOpenSymbol(p.symbol)}
                  >{p.symbol}</text>
                  <title>{`${p.symbol} · ${p.industry} · RMV ${fmtNum(p.rmv, 1)} · rvol ${fmtNum(p.rvol, 2)}x`}</title>
                </g>
              );
            })}
          </svg>
        )}
        <p className="satmaps-hint" style={{ marginTop: 10 }}>
          Plotted: {filtered.length} of {points.length} names · group filter + ordering change display only;
          the plotted population is exactly the names whose two declared readings exist this session.
          Click a symbol under a point to open its detail.
        </p>
      </div>
    </section>
  );
}
