/* PORT of lieflat catalogue G15 "Jitter Strip" (SVG redraw of an ECharts template).
   Source: ~/.claude/skills/lieflat-charts/templates/glance-gallery.html, card "Response times, spread out", block `// ════ mono-fancy3 · 4: jitter strip ════`.
   Encoding kept from the template: one row per group (spaced-caps label at the left), every record is ONE dot on a shared value axis (symbolSize 7 = r 3.5, opacity .62 so overlaps
   darken instead of hiding), a deterministic vertical jitter (rnd, +-.29 of a row, never Math.random), the row's lightness steps down the ladder (ink -> grey), faint vertical split lines,
   a small spaced-caps axis name, entrance by row (260 ms) then dot (9 ms), cubic-out 450 ms.
   Adaptations: dots are clickable records with a <title>; a hit radius of r + 3 keeps >50 small marks usable; an optional ring (Electric Blue, the single HERO) marks the records the
   screen is about; a dot beyond the axis is pinned to the edge with a dashed outline (its title keeps the true figure); one optional reference rule (e.g. the IPO price) in ink. */
import { INK, MUTED, FAINT, GRID, HERO, LADDER, rnd, clamp, LfChart, act } from "./core";

export interface JitterPt { key: string; x: number; title: string; ring?: boolean; warn?: boolean; onClick?: () => void }
export interface JitterGroup { key: string; label: string; pts: JitterPt[] }
export function G15JitterStrip({ groups, domain, ticks, tickFmt, rule, axisName, rowH = 40, labelW = 92 }: {
  groups: JitterGroup[]; domain: [number, number]; ticks: number[]; tickFmt: (v: number) => string; rule?: { x: number; label: string }; axisName?: string; rowH?: number; labelW?: number;
}) {
  return (
    <LfChart>
      {(w) => {
        const R = 16, top = 8, H = groups.length * rowH + top + 42, W = w - labelW - R;
        const X = (v: number) => labelW + ((clamp(v, domain[0], domain[1]) - domain[0]) / (domain[1] - domain[0] || 1)) * W;
        let c = 0;
        return (
          <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label="Jitter strip: one dot per record on a shared axis">
            {ticks.map((t) => <line key={t} x1={X(t)} x2={X(t)} y1={top} y2={top + groups.length * rowH} stroke={GRID} strokeWidth={0.8} className="lf-fade" />)}
            {rule && <g className="lf-fade"><line x1={X(rule.x)} x2={X(rule.x)} y1={top - 2} y2={top + groups.length * rowH} stroke={INK} strokeWidth={2} /><text x={X(rule.x) + 5} y={top + 9} fontSize={11} fontWeight={700} fill={INK} className="lf-halo">{rule.label}</text></g>}
            {groups.map((g, gi) => (
              <g key={g.key}>
                <text x={labelW - 10} y={top + gi * rowH + rowH / 2 + 4} fontSize={11} fontWeight={700} fill={MUTED} textAnchor="end" letterSpacing=".06em" className="lf-fade" style={{ animationDelay: `${gi * 0.26}s` }}>{g.label}<title>{`${g.pts.length}`}</title></text>
                {g.pts.map((p, i) => {
                  const cx = X(p.x), cy = top + gi * rowH + rowH / 2 + (rnd(i + 13, gi + 5) - 0.5) * 0.58 * rowH, off = p.x < domain[0] || p.x > domain[1];
                  const dly = gi * 0.26 + (c++ % 37) * 0.009;
                  return (
                    <g key={p.key} {...(p.onClick ? { ...act(p.onClick), className: "lf-hit", "aria-label": p.title } : {})}>
                      <circle cx={cx} cy={cy} r={4.2} fill={LADDER[Math.min(gi, 5)]} opacity={0.7} stroke={off ? INK : "none"} strokeDasharray={off ? "2 1" : undefined} className="lf-pop" style={{ animationDelay: `${dly}s` }}><title>{p.title}</title></circle>
                      {p.ring && <circle cx={cx} cy={cy} r={6} fill="none" stroke={HERO} strokeWidth={2} className="lf-fade" style={{ animationDelay: `${dly + 0.3}s` }} />}
                      {p.warn && <circle cx={cx} cy={cy} r={7.5} fill="none" stroke={INK} strokeWidth={1.2} strokeDasharray="2 2" className="lf-fade" style={{ animationDelay: `${dly + 0.3}s` }} />}
                      <circle cx={cx} cy={cy} r={6.5} fill="transparent"><title>{p.title}</title></circle>
                    </g>
                  );
                })}
              </g>
            ))}
            {ticks.map((t) => <text key={t} x={X(t)} y={top + groups.length * rowH + 16} fontSize={11} fill={MUTED} textAnchor="middle" className="lf-fade">{tickFmt(t)}</text>)}
            {axisName && <text x={labelW} y={H - 3} fontSize={11} fill={FAINT} letterSpacing=".08em" className="lf-fade">{axisName}</text>}
          </svg>
        );
      }}
    </LfChart>
  );
}
