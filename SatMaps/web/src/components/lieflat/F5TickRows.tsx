/* PORT of lieflat catalogue F5 "Tick Rows".
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "Six teams, shipped and counted", block `// ════ C1 · tick rows ════`.
   Encoding kept from the template: one row per entity = a queue of hairline ticks, one tick = one honest unit (the unit is named in the subtitle);
   tick height 9 + rnd*6, opacity .55 + rnd*.45, stroke .9; a faint hairline baseline under the full row; a small dot under every fifth tick; the count is a bold 800 number at the row end;
   spaced-caps entity label at the left. Deterministic rnd (no Math.random).
   Adaptations: px per tick is fitted to the measured width, an `inline` single-row form (table cells) reuses the same row renderer, `hero` rows ink in Electric Blue (one hero only),
   `ink` can be turned off for an "unfilled" ghost row. Rows are clickable when onRow is given (data-lf-hit). */
import { INK, MUTED, FAINT, GRID, HERO, rnd, LfChart, act } from "./core";

export interface TickRow { key: string; label: string; value: number; of?: number; title?: string; hero?: boolean; end?: string }
interface RowProps { x0: number; by: number; px: number; n: number; of?: number; i: number; hero?: boolean; endText: string; title?: string; h0?: number; hv?: number; showDots?: boolean; delay?: number }

/* one row of ticks: baseline hairline, n ticks, dot every 5th, end number */
function TickRowMarks({ x0, by, px, n, of, i, hero, endText, title, h0 = 9, hv = 6, showDots = true, delay = 0 }: RowProps) {
  const full = Math.max(n, of ?? n);
  return (
    <g>
      <line x1={x0} y1={by} x2={x0 + full * px} y2={by} stroke={GRID} strokeWidth={0.6} className="lf-fade" style={{ animationDelay: `${delay}s` }} />
      {Array.from({ length: n }, (_, k) => {
        const x = x0 + k * px + px / 2, h = h0 + rnd(k + 1, i + 2) * hv;
        return (
          <g key={k}>
            <line x1={x} y1={by} x2={x} y2={by - h} stroke={hero ? HERO : INK} strokeWidth={hero ? 1.1 : 0.9} opacity={0.55 + rnd(k + 3, i + 5) * 0.45} className="lf-fade" style={{ animationDelay: `${delay + k * 0.012}s` }} />
            {showDots && k % 5 === 4 && <circle cx={x} cy={by + 4} r={0.8} fill={FAINT} className="lf-fade" style={{ animationDelay: `${delay + k * 0.012}s` }} />}
          </g>
        );
      })}
      <text x={x0 + n * px + 8} y={by - 1} fontSize={12} fontWeight={800} fill={hero ? HERO : INK} className="lf-fade lf-ui" style={{ animationDelay: `${0.4 + delay}s` }}>{endText}{title && <title>{title}</title>}</text>
    </g>
  );
}

export function F5TickRows({ rows, unitCount, labelW = 96, rowH = 30, onRow, endFmt = (n: number) => String(n), maxPx = 6.9, labelMax = 15, endRoom = 54 }: { rows: TickRow[]; unitCount?: number; labelW?: number; rowH?: number; onRow?: (key: string) => void; endFmt?: (n: number) => string; maxPx?: number; labelMax?: number; endRoom?: number }) {
  const mx = Math.max(unitCount ?? 0, ...rows.map((r) => Math.max(r.value, r.of ?? 0)), 1);
  return (
    <LfChart>
      {(w) => {
        const px = Math.max(1.6, Math.min(maxPx, (w - labelW - endRoom) / mx)), H = rows.length * rowH + 4;
        return (
          <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={rows.map((r) => `${r.label} ${r.value}`).join(", ")}>
            {rows.map((r, i) => {
              const y0 = i * rowH, by = y0 + rowH - 9;
              return (
                <g key={r.key} {...(onRow ? { ...act(() => onRow(r.key)), className: "lf-hit" } : {})}>
                  {onRow && <rect x={0} y={y0} width={w} height={rowH} fill="transparent" />}
                  <text x={labelW - 8} y={by - 3} fontSize={11} fontWeight={700} fill={MUTED} textAnchor="end" letterSpacing=".06em" className="lf-fade" style={{ animationDelay: `${i * 0.08}s` }}>{r.label.length > labelMax ? r.label.slice(0, labelMax - 1) + "…" : r.label}{r.title && <title>{r.title}</title>}</text>
                  <TickRowMarks x0={labelW} by={by} px={px} n={Math.round(r.value)} of={r.of} i={i} hero={r.hero} endText={r.end ?? endFmt(r.value)} title={r.title} delay={i * 0.08} />
                </g>
              );
            })}
          </svg>
        );
      }}
    </LfChart>
  );
}

/* Inline single row for table cells: `value` ticks of `unit` each, up to `of`. No replay (the whole row is already a button). */
export function TickInline({ value, unit = 1, of, hero, end, title, w = 110, label }: { value: number; unit?: number; of?: number; hero?: boolean; end?: string; title?: string; w?: number; label?: string }) {
  const n = Math.max(0, Math.round(value / unit)), full = Math.max(n, Math.round((of ?? value) / unit), 1), endText = end ?? String(Math.round(value * 100) / 100);
  const px = Math.max(1.4, Math.min(6.9, (w - endText.length * 7.5 - 12) / full));
  return (
    <LfChart fixedWidth={w} replay={false}>
      {() => (
        <svg width={w} height={22} viewBox={`0 0 ${w} 22`} role="img" aria-label={label ?? `${endText}${title ? ", " + title : ""}`}>
          <TickRowMarks x0={2} by={17} px={px} n={n} of={of != null ? Math.round(of / unit) : undefined} i={n} hero={hero} endText={endText} title={title} h0={7} hv={5} showDots={false} />
          <title>{title ?? endText}</title>
        </svg>
      )}
    </LfChart>
  );
}
