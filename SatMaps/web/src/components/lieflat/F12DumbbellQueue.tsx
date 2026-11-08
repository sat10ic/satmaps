/* PORT of lieflat catalogue F12 "Dumbbell Queue" (the catalogue's replacement for the removed Slope Beads).
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "Onboarding, before and after the redesign", block `// ════ C8 · dumbbell queue ════`.
   Encoding kept from the template: one row per category on a hairline track; a HOLLOW dot (paper fill, ink ring r 4.2) = before, a SOLID ink dot (r 4.6) = after; between them a string
   of small grey beads, one bead = one honest unit of change (count = |after - before| / unit, r 1.5 + rnd*.9, y jitter +-1.3), so the gap can be counted; the before value is a small faint number
   beside the hollow dot, the after value a bold 800 number beside the solid dot; spaced-caps row label at the left. No crossings, no connecting slopes.
   Adaptations: the domain can run in either direction (rank charts put rank 1 at the right), an optional 95 % whisker behind the solid dot (ledger), an optional dashed reference rule
   (zero), a delta column that always prints a sign and a glyph (colour-blind rule), a hero row whose solid dot is Electric Blue. Rows are clickable when onRow is given. */
import { INK, PAPER, MUTED, FAINT, HERO, rnd, clamp, LfChart, act, sgnGlyph } from "./core";

export interface DumbRow { key: string; label: string; from: number; to: number; whisker?: [number, number] | null; hero?: boolean; title: string; note?: string }
export function F12DumbbellQueue({ rows, domain, ticks = [], unit, fmt = (v: number) => String(v), delta, zero, labelW = 118, rowH = 34, onRow, fromWord = "before", toWord = "after", deltaW = 62, maxBeads = 80 }: {
  rows: DumbRow[]; domain: [number, number]; ticks?: number[]; unit: number; fmt?: (v: number) => string; delta?: (r: DumbRow) => string; zero?: number;
  labelW?: number; rowH?: number; onRow?: (key: string) => void; fromWord?: string; toWord?: string; deltaW?: number; maxBeads?: number;
}) {
  return (
    <LfChart>
      {(w) => {
        const X0 = labelW + 10, X1 = Math.max(X0 + 80, w - (delta ? deltaW + 8 : 14)), H = rows.length * rowH + (ticks.length ? 26 : 8);
        const mapX = (v: number) => X0 + ((clamp(v, Math.min(...domain), Math.max(...domain)) - domain[0]) / (domain[1] - domain[0] || 1)) * (X1 - X0);
        return (
          <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={`Dumbbell queue: hollow dot = ${fromWord}, solid dot = ${toWord}, one bead = ${unit}`}>
            {zero != null && <line x1={mapX(zero)} x2={mapX(zero)} y1={0} y2={rows.length * rowH} stroke={INK} strokeWidth={1} strokeDasharray="3 3" className="lf-fade" />}
            {rows.map((r, i) => {
              const y = i * rowH + rowH / 2, xa = mapX(r.from), xb = mapX(r.to), nb = Math.min(maxBeads, Math.round(Math.abs(r.to - r.from) / unit)), dir = xb >= xa ? 1 : -1;
              const d = r.to - r.from, near = Math.abs(xb - xa) < 12; /* the two dots would touch (a move smaller than a dot): the hollow dot becomes a ring AROUND the solid one, so both stay visible and neither hides the other */
              return (
                <g key={r.key} {...(onRow ? { ...act(() => onRow(r.key)), className: "lf-hit" } : {})}>
                  {onRow && <rect x={0} y={i * rowH} width={w} height={rowH} fill="transparent" />}
                  <text x={labelW} y={y + 4} fontSize={11} fontWeight={700} fill={MUTED} textAnchor="end" letterSpacing=".04em" className="lf-fade" style={{ animationDelay: `${i * 0.08}s` }}>{r.label.length > 17 ? r.label.slice(0, 16) + "…" : r.label}<title>{r.title}</title></text>
                  <line x1={X0 - 6} y1={y} x2={X1 + 6} y2={y} stroke="var(--hair)" strokeWidth={0.8} className="lf-fade" style={{ animationDelay: `${i * 0.08}s` }} />
                  {r.whisker && <g className="lf-fade" style={{ animationDelay: `${0.5 + i * 0.08}s` }} stroke={INK} strokeWidth={1}><line x1={mapX(r.whisker[0])} x2={mapX(r.whisker[1])} y1={y} y2={y} /><line x1={mapX(r.whisker[0])} x2={mapX(r.whisker[0])} y1={y - 4} y2={y + 4} /><line x1={mapX(r.whisker[1])} x2={mapX(r.whisker[1])} y1={y - 4} y2={y + 4} /></g>}
                  {Array.from({ length: nb }, (_, k) => { const t = (k + 0.5) / nb, x = xb + t * (xa - xb), yy = y + (rnd(k + 1, i + 3) - 0.5) * 2.6; return <circle key={k} cx={x} cy={yy} r={1.5 + rnd(k + 2, i + 4) * 0.9} fill="var(--grey-5)" opacity={0.85} className="lf-pop" style={{ animationDelay: `${0.3 + i * 0.08 + k * 0.03}s` }} />; })}
                  <circle cx={xa} cy={y} r={near ? 8 : 4.2} fill={PAPER} stroke={INK} strokeWidth={1.3} className="lf-pop" style={{ animationDelay: `${0.2 + i * 0.08}s` }} />
                  <circle cx={xb} cy={y} r={4.6} fill={r.hero ? HERO : INK} className="lf-pop" style={{ animationDelay: `${0.6 + i * 0.08}s` }} data-viz-mark={r.key} data-hc-title={r.label} data-hc-lines={r.title}></circle>
                  {!(zero != null && r.from === zero) && <text x={xa - dir * 10} y={y - 9} fontSize={11} fontWeight={700} fill={FAINT} textAnchor={dir > 0 ? "end" : "start"} className="lf-fade lf-halo" style={{ animationDelay: `${0.3 + i * 0.08}s` }}>{fmt(r.from)}</text>}
                  <text x={xb + dir * 10} y={y - 9} fontSize={12} fontWeight={800} fill={r.hero ? HERO : INK} textAnchor={dir > 0 ? "start" : "end"} className="lf-fade lf-halo" style={{ animationDelay: `${0.7 + i * 0.08}s` }}>{fmt(r.to)}</text>
                  {delta && <text x={w - 2} y={y + 4} fontSize={12} fontWeight={800} fill={INK} textAnchor="end" className="lf-fade" style={{ animationDelay: `${0.8 + i * 0.08}s` }}>{sgnGlyph(d)} {delta(r)}</text>}
                </g>
              );
            })}
            {ticks.map((t) => <text key={t} x={mapX(t)} y={H - 6} fontSize={11} fill={FAINT} textAnchor="middle" className="lf-fade">{fmt(t)}</text>)}
          </svg>
        );
      }}
    </LfChart>
  );
}
