/* PORT of lieflat catalogue G4 "Dot Waffle" (catalogue alternative: L14 Hundred Field for the editorial version).
   Source: ~/.claude/skills/lieflat-charts/templates/glance-gallery.html, card "Where sign-ups come from", block `// ════ mono-redesign · donut → waffle of dots ════`.
   Encoding kept from the template: the whole is a grid of equal dots filled row by row in group order, ONE DOT = ONE UNIT, each group a step on the lightness ladder; a legend column to
   the right with the group name (10.5 / 600) and a large 800 count; dots pop in with a per-dot stagger (8 ms) plus a per-group offset (50 ms).
   Adaptations: the unit is a real record (one dot = one stock), so the whole is N, not forced to 100 - the caption says so; each dot carries a <title> and can open its record;
   the legend rows are buttons (the screen's filter) with aria-pressed; the hero group is Electric Blue (single HERO), the others stay on the ink / grey ladder. */
import { INK, MUTED, HERO, LADDER, LfChart, act } from "./core";

export interface WaffleDot { key: string; title: string; onClick?: () => void }
export interface WaffleSeg { key: string; label: string; dots: WaffleDot[]; fill: string; sub?: string; title?: string; active?: boolean; onLegend?: () => void }
export const WAFFLE_FILL = { hero: HERO, ink: LADDER[1], light: LADDER[4] } as const;
export function G4DotWaffle({ segs, cols = 22, cell = 15, legendW = 230 }: { segs: WaffleSeg[]; cols?: number; cell?: number; legendW?: number }) {
  const total = segs.reduce((a, s) => a + s.dots.length, 0), rows = Math.max(1, Math.ceil(total / cols)), R = cell * 0.36;
  return (
    <LfChart>
      {(w) => {
        const gw = cols * cell, H = Math.max(rows * cell + 10, segs.length * 38 + 8); let idx = 0;
        return (
          <svg width={Math.min(w, gw + legendW + 24)} height={H} viewBox={`0 0 ${Math.min(w, gw + legendW + 24)} ${H}`} style={{ overflow: "visible" }} role="img" aria-label={`Dot waffle, one dot per stock: ${segs.map((s) => `${s.label} ${s.dots.length}`).join(", ")}`}>
            {segs.map((s, g) => {
              const base = idx; idx += s.dots.length;
              return (
                <g key={s.key}>
                  {s.dots.map((d, k) => {
                    const c = base + k, row = Math.floor(c / cols), col = c % cols, cx = 2 + col * cell + cell / 2, cy = 4 + row * cell + cell / 2;
                    return (
                      <g key={d.key} {...(d.onClick ? { ...act(d.onClick), className: "lf-hit", "aria-label": d.title } : {})}>
                        <circle cx={cx} cy={cy} r={R} fill={s.fill} data-viz-mark={s.key + ":" + k} data-hc-title={s.label} data-hc-lines={d.title} className="lf-pop" style={{ animationDelay: `${c * 0.004 + g * 0.04}s` }}></circle>
                        <circle cx={cx} cy={cy} r={cell / 2} fill="transparent" style={{ pointerEvents: "none" }}></circle>
                      </g>
                    );
                  })}
                  <g {...(s.onLegend ? { ...act(s.onLegend), className: "lf-hit", "aria-pressed": !!s.active } : {})}>
                    <rect x={gw + 14} y={g * 38 + 2} width={legendW + 8} height={34} fill={s.active ? "var(--sunken)" : "transparent"} stroke={s.active ? INK : "none"} strokeWidth={2} />
                    <circle cx={gw + 28} cy={g * 38 + 19} r={6} fill={s.fill} />
                    <text x={gw + 42} y={g * 38 + 15} fontSize={11} fontWeight={600} fill={MUTED} className="lf-ui">{s.label}{s.title && <title>{s.title}</title>}</text>
                    <text x={gw + 42} y={g * 38 + 31} fontSize={15} fontWeight={800} fill={INK} className="lf-ui">{s.dots.length}{s.sub && <tspan fontSize={11} fontWeight={500} fill={MUTED}>  {s.sub}</tspan>}</text>
                  </g>
                </g>
              );
            })}
          </svg>
        );
      }}
    </LfChart>
  );
}
