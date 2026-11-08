/* PORT of lieflat catalogue G21 "Rank Strip".
   Source: ~/.claude/skills/lieflat-charts/templates/glance-gallery.html, card "Flows climbs to the top", block `// ════ G21 · rank strip ════`.
   Encoding kept from the template: no lines, no crossings - one ROW per entity, one CELL per discrete time step, the cell's lightness is the rank (#1 wears the darkest ink, five shade levels),
   the rank number is printed inside every cell (so lightness is never the only cue), column labels above, the entity label right-aligned in front of the row, and an arrival flag at the row end
   that always prints a glyph and a number (up N = climbed, down N = fell, a dash = held). Cells pop in row by row (70 ms) then cell by cell (35 ms).
   Adaptations: rank buckets (<= 3, <= 10, <= 25, <= 60, rest) because the field has ~90 entities instead of 5; square corners (brutalist radius); `header` rows let the host group
   rows into labelled sections (the lifecycle states) without leaving the strip; rows are clickable; the selected row gets a flat lightness band; missing ranks stay empty (hollow). */
import { INK, PAPER, MUTED, FAINT, LADDER, LfChart, act } from "./core";

export interface RankRow { key: string; label: string; ranks: (number | null)[]; title: string; selected?: boolean }
export interface RankHeader { key: string; header: string; count: number; title?: string }
export type RankItem = RankRow | RankHeader;
const isHeader = (x: RankItem): x is RankHeader => "header" in x;
const SHADE = [INK, LADDER[1], LADDER[3], LADDER[4], LADDER[5]] as const;
const shadeOf = (r: number, cuts: readonly number[]) => { let k = 0; while (k < cuts.length && r > cuts[k]!) k++; return k; };

export function G21RankStrip({ items, colLabels, cuts = [3, 10, 25, 60], onRow, labelW = 156, cw = 30, ch = 19, gap = 4 }: {
  items: RankItem[]; colLabels: string[]; cuts?: readonly number[]; onRow?: (key: string) => void; labelW?: number; cw?: number; ch?: number; gap?: number;
}) {
  const n = colLabels.length, rowH = ch + gap + 1, headH = 22;
  return (
    <LfChart>
      {(w) => {
        const X0 = labelW + 8; let y = 18; const pos = items.map((it) => { const yy = y; y += isHeader(it) ? headH : rowH; return yy; }); const H = y + 6;
        return (
          <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label="Rank strip: one row per group, one cell per session, darker is a higher rank">
            {colLabels.map((c, k) => <text key={k} x={X0 + k * (cw + gap) + cw / 2} y={11} fontSize={11} fontWeight={600} fill={MUTED} textAnchor="middle" className="lf-fade" style={{ animationDelay: `${k * 0.04}s` }}>{c}</text>)}
            {items.map((it, i) => {
              const yy = pos[i]!;
              if (isHeader(it)) return <g key={it.key} className="lf-fade"><text x={0} y={yy + 15} fontSize={11} fontWeight={700} fill={INK} letterSpacing=".06em">{it.header.toUpperCase()}</text><text x={labelW} y={yy + 15} fontSize={11} fontWeight={700} fill={MUTED} textAnchor="end">{it.count}</text><line x1={0} x2={X0 + n * (cw + gap)} y1={yy + 19} y2={yy + 19} stroke={INK} strokeWidth={1} />{it.title && <title>{it.title}</title>}</g>;
              const first = it.ranks.find((r) => r != null) ?? null, last = [...it.ranks].reverse().find((r) => r != null) ?? null, d = first != null && last != null ? first - last : null;
              return (
                <g key={it.key} {...(onRow ? { ...act(() => onRow(it.key)), className: "lf-hit" } : {})}>
                  {it.selected && <rect x={0} y={yy - 1} width={X0 + n * (cw + gap) + 46} height={rowH} fill="var(--sunken)" />}
                  {onRow && <rect x={0} y={yy - 1} width={w} height={rowH} fill="transparent" />}
                  <text x={labelW} y={yy + ch / 2 + 4} fontSize={12} fontWeight={it.selected ? 800 : 600} fill={INK} textAnchor="end" className="lf-fade lf-ui" style={{ animationDelay: `${i * 0.05}s` }}>{it.label.length > 24 ? it.label.slice(0, 23) + "…" : it.label}<title>{it.title}</title></text>
                  {it.ranks.map((r, k) => {
                    const x = X0 + k * (cw + gap);
                    if (r == null) return <rect key={k} x={x + 0.5} y={yy + 0.5} width={cw - 1} height={ch - 1} fill="none" stroke={FAINT} strokeDasharray="2 2" strokeWidth={0.8}><title>{`${colLabels[k]}: not ranked`}</title></rect>;
                    const s = shadeOf(r, cuts);
                    return (
                      <g key={k} className="lf-pop" style={{ animationDelay: `${i * 0.05 + k * 0.035}s` }}>
                        <rect x={x} y={yy} width={cw} height={ch} fill={SHADE[s]} stroke="var(--hair)" strokeWidth={0.5}><title>{`${it.label}: rank ${r} on ${colLabels[k]}`}</title></rect>
                        <text x={x + cw / 2} y={yy + ch / 2 + 4} fontSize={11} fontWeight={800} fill={s <= 1 ? PAPER : INK} textAnchor="middle" pointerEvents="none">{r}</text>
                      </g>
                    );
                  })}
                  <text x={X0 + n * (cw + gap) + 4} y={yy + ch / 2 + 4} fontSize={12} fontWeight={800} fill={INK} className="lf-fade" style={{ animationDelay: `${0.5 + i * 0.05}s` }}>{d == null ? "–" : d > 0 ? `▲${d}` : d < 0 ? `▼${-d}` : "■0"}</text>
                </g>
              );
            })}
          </svg>
        );
      }}
    </LfChart>
  );
}
