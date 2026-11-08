/* PORT of lieflat catalogue F10 "Dot Heat".
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "When support gets loud", block `// ════ C6 · dot heat ════`.
   Encoding kept from the template: a grid of dots whose AREA is the value (r = 1.2 + sqrt(v / max) * k, never the raw value as radius), lightness steps in three levels
   (> 66 % of the peak = ink, > 33 % = mid grey, below = light grey), an empty cell keeps a very small dot (so silence stays visible), the single biggest cell wears a dashed ring,
   column labels every few cells. Dots pop in row by row (50 ms) and cell by cell (15 ms).
   Adaptations: rows are entities of any count, the label column is optional (the host screen draws names beside it so rows stay clickable), `frame` rows get a one-pixel Electric Blue
   frame (the single HERO), a selected row gets a flat lightness band, every dot carries a real-record <title>. */
import { INK, MUTED, FAINT, GRID, HERO, LADDER, LfChart, act } from "./core";

export interface HeatRow { key: string; values: (number | null)[]; frame?: boolean; label?: string }
export function F10DotHeat({ rows, colLabels, rowH = 24, colW = 20, labelW = 0, maxV, quiet = 0, selected, onRow, title, rLimit, rowLines = true, endText, ring = true }: {
  rows: HeatRow[]; colLabels: Record<number, string>; rowH?: number; colW?: number; labelW?: number; maxV?: number; quiet?: number; selected?: string | null;
  onRow?: (key: string) => void; title: (row: HeatRow, j: number, v: number) => string; rLimit?: number; rowLines?: boolean; endText?: (row: HeatRow) => string; ring?: boolean;
}) {
  const n = Math.max(0, ...rows.map((r) => r.values.length));
  const mx = maxV ?? Math.max(0.0001, ...rows.flatMap((r) => r.values.map((v) => v ?? 0)));
  let pk: [number, number] | null = null, pv = -Infinity;
  rows.forEach((r, i) => r.values.forEach((v, j) => { if (v != null && v > pv) { pv = v; pk = [i, j]; } }));
  const rMax = rLimit ?? Math.min(colW, rowH) / 2 - 1.5;
  const endW = endText ? 46 : 0, W = labelW + n * colW + 6 + endW, H = rows.length * rowH + (Object.keys(colLabels).length ? 22 : 2);
  return (
    <LfChart fixedWidth={W} style={{ width: W, maxWidth: "100%" }} replay={false}>
      {() => (
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Dot heat: dot area is the value, a tiny dot is a quiet cell">
          {rows.map((r, i) => {
            const y = i * rowH + rowH / 2;
            return (
              <g key={r.key} {...(onRow ? { ...act(() => onRow(r.key)), className: "lf-hit" } : {})}>
                {selected === r.key && <rect x={0} y={i * rowH} width={W} height={rowH} fill="var(--sunken)" />}
                {rowLines && <line x1={0} x2={W} y1={i * rowH + rowH} y2={i * rowH + rowH} stroke={GRID} strokeWidth={0.7} />}
                {r.label && <text x={labelW - 8} y={y + 4} fontSize={11} fontWeight={700} fill={MUTED} textAnchor="end" letterSpacing=".04em">{r.label}</text>}
                {r.values.map((v, j) => {
                  if (v == null) return null;
                  const x = labelW + j * colW + colW / 2, t = v - quiet;
                  if (t <= 0) return <g key={j}><circle cx={x} cy={y} r={1.1} fill="var(--grey-3)" className="lf-pop" style={{ animationDelay: `${i * 0.05 + j * 0.015}s` }} /><rect x={x - colW / 2} y={y - rowH / 2} width={colW} height={rowH} fill="transparent"><title>{title(r, j, v)}</title></rect></g>;
                  const q = t / (mx - quiet || 1), rad = 1.4 + Math.sqrt(Math.min(1, q)) * (rMax - 1.4);
                  return <circle key={j} cx={x} cy={y} r={rad} fill={q > 0.66 ? INK : q > 0.33 ? LADDER[2] : LADDER[3]} className="lf-pop" style={{ animationDelay: `${i * 0.05 + j * 0.015}s` }}><title>{title(r, j, v)}</title></circle>;
                })}
                {endText && <text x={labelW + n * colW + 8} y={y + 4} fontSize={11} fontWeight={800} fill={INK}>{endText(r)}</text>}
                {r.frame && <rect x={0.5} y={i * rowH + 1} width={W - 1} height={rowH - 2} fill="none" stroke={HERO} strokeWidth={2} />}
              </g>
            );
          })}
          {ring && pk && (() => { const [i, j] = pk as [number, number], q = Math.min(1, (pv - quiet) / (mx - quiet || 1)), rad = 1.4 + Math.sqrt(q) * (rMax - 1.4);
            return <circle cx={labelW + j * colW + colW / 2} cy={i * rowH + rowH / 2} r={rad + 3.2} fill="none" stroke={INK} strokeWidth={1} strokeDasharray="2 3" className="lf-fade" style={{ animationDelay: "1s" }} pointerEvents="none" />; })()}
          {Object.entries(colLabels).map(([j, t]) => { const jj = Number(j); return <text key={j} x={labelW + jj * colW + colW / 2} y={H - 6} fontSize={11} fill={FAINT} textAnchor={jj === 0 ? "start" : jj >= n - 1 ? "end" : "middle"} className="lf-fade">{t}</text>; })}
        </svg>
      )}
    </LfChart>
  );
}
