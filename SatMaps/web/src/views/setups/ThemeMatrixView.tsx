/* SU7 "Where do setups cluster by theme?" NEW view: transposed. Rows = the top 15 named themes, columns = up to 8 setup types, cell = count of names (ink ramp).
   Numbers live in the hover card only (title); the theme names are readable on the axis. CLASSIC = the old ECharts heatmap (passed in). */
import type { ReactNode } from "react";
import { inkMix, ViewSwap, ViewToggle, useViewMode } from "@/components/viz";

export interface MatrixCell { w: number; n: number; names: string[] }
export interface MatrixRow { theme: string; rank: number; n: number; lead: number; cells: Record<string, MatrixCell>; score: number }

export function ThemeMatrixView({ matrix, nm, onPick, classic }: { matrix: MatrixRow[]; nm: (k: string | null) => string; onPick: (title: string, names: string[]) => void; classic: ReactNode }) {
  const [mode, setMode] = useViewMode("SU7");
  return (
    <div className="viz-su7">
      <div className="rd-viz-bar"><ViewToggle id="SU7" mode={mode} onMode={setMode} label="Setup by theme view" /></div>
      <ViewSwap mode={mode} views={{ new: <TransposedMatrix matrix={matrix} nm={nm} onPick={onPick} />, classic }} />
    </div>
  );
}

export function TransposedMatrix({ matrix, nm, onPick }: { matrix: MatrixRow[]; nm: (k: string | null) => string; onPick: (title: string, names: string[]) => void }) {
  const rows = [...matrix].sort((a, b) => a.rank - b.rank).slice(0, 15);
  const totals = new Map<string, number>();
  for (const r of rows) for (const [k, c] of Object.entries(r.cells)) totals.set(k, (totals.get(k) ?? 0) + (c.n ?? 0));
  const cols = [...totals.entries()].filter(([, t]) => t > 0).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([k]) => k);
  if (!rows.length || !cols.length) return <p className="ste-line">No setup names sit under the top themes yet.</p>;
  const maxN = Math.max(1, ...rows.flatMap((r) => cols.map((k) => r.cells[k]?.n ?? 0)));
  return (
    <div className="viz-su7-grid" data-viz-chart="" role="table" aria-label="Setup type by theme, transposed">
      <div className="viz-su7-row viz-su7-head" role="row">
        <span role="columnheader" className="viz-su7-name">Theme (rank)</span>
        {cols.map((k) => <span key={k} role="columnheader" className="viz-su7-colh">{nm(k)}</span>)}
      </div>
      {rows.map((r) => (
        <div key={r.theme} className="viz-su7-row" role="row">
          <span role="rowheader" className="viz-su7-name">#{r.rank} {r.theme}</span>
          {cols.map((k) => {
            const c = r.cells[k]; const n = c?.n ?? 0;
            return (
              <i key={k} role="cell" data-viz-mark={`${r.theme}:${k}`} className="viz-su7-cell" style={{ background: n ? inkMix(0.12 + 0.8 * (n / maxN)) : "var(--card)" }}
                data-hc-title={r.theme} data-viz-g={r.theme} data-hc-lines={`${nm(k)}: ${n} name${n === 1 ? "" : "s"}${c?.names?.length ? `
${c.names.slice(0, 6).join(", ")}` : ""}`}
                onClick={() => { if (c?.names?.length) onPick(`${nm(k)} · ${r.theme}`, c.names); }} />
            );
          })}
        </div>
      ))}
    </div>
  );
}
