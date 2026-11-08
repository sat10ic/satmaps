/* PORT of lieflat catalogue F8 "Plumb Scatter".
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "Price against satisfaction, twelve products", block `// ════ C4 · plumb scatter ════`.
   Encoding kept from the template: every dot hangs a hairline plumb line (stroke .55, opacity .6) down to a barcode floor (21 hairlines, every fifth taller, ink .6) so x is read
   at the foot of the line and y by the height; ordinary dots r 2.6 in a mid grey, hero dots r 4.6 with a halo label; floor captions at both ends in small caps; rotated y caption.
   Dots pop in with a 50 ms stagger, plumb lines fade in just before them. <= 20 points (catalogue limit), each point is a real record with a <title> and, if wanted, a click.
   Adaptations: domains/ticks are parameters; hero labels stack upward (with a dashed leader) when two names would touch; one optional reference band (a flat lightness
   step, no border) and one optional dashed vertical rule; heroes are Electric Blue (the single HERO), the rest stay grey. */
import { INK, MUTED, FAINT, GRID, HERO, clamp, LfChart, act } from "./core";

export interface PlumbPt { key: string; label: string; x: number; y: number; hero?: boolean; title: string; onClick?: () => void }
export interface PlumbProps {
  pts: PlumbPt[]; xDomain: [number, number]; yDomain: [number, number]; xTicks: number[]; yTicks: number[];
  xLo?: string; xHi?: string; yCaption?: string; band?: { x0: number; x1: number; y0: number; y1: number; label?: string }; vline?: { x: number; label?: string };
  height?: number; empty?: string; xFmt?: (v: number) => string;
}

export function F8PlumbScatter({ pts, xDomain, yDomain, xTicks, yTicks, xLo, xHi, yCaption, band, vline, height = 236, empty, xFmt = (v) => String(v) }: PlumbProps) {
  return (
    <LfChart>
      {(w) => {
        const L = 44, R = 14, T = 44, B = 34, base = height - B, W = w - L - R;
        const X = (v: number) => L + ((clamp(v, xDomain[0], xDomain[1]) - xDomain[0]) / (xDomain[1] - xDomain[0] || 1)) * W;
        const Y = (v: number) => base - ((clamp(v, yDomain[0], yDomain[1]) - yDomain[0]) / (yDomain[1] - yDomain[0] || 1)) * (base - T);
        const heroes = pts.filter((p) => p.hero).sort((a, b) => X(a.x) - X(b.x));
        const placed: { x0: number; x1: number; y: number }[] = []; const lab = new Map<string, { x: number; y: number; lv: number }>();
        for (const p of heroes) {
          const cx = X(p.x), wd = p.label.length * 7.2 + 6, x0 = cx - wd / 2, x1 = cx + wd / 2; let lv = 0;
          const yy = (l: number) => Y(p.y) - 11 - l * 13;
          while (placed.some((q) => q.x1 > x0 - 2 && q.x0 < x1 + 2 && Math.abs(q.y - yy(lv)) < 12) && lv < 5) lv++;
          placed.push({ x0, x1, y: yy(lv) }); lab.set(p.key, { x: cx, y: yy(lv), lv });
        }
        return (
          <svg width={w} height={height} viewBox={`0 0 ${w} ${height}`} role="img" aria-label="Plumb scatter: every dot hangs a line to the floor, read x at the foot and y by the height">
            {band && <rect x={X(band.x0)} y={Y(band.y1)} width={Math.max(0, X(band.x1) - X(band.x0))} height={Math.max(0, Y(band.y0) - Y(band.y1))} fill="var(--sunken)" className="lf-fade" />}
            {band?.label && <text x={X(band.x1)} y={Y(band.y1) - 7} fontSize={11} fontWeight={600} fill={MUTED} textAnchor="end" className="lf-fade">{band.label}</text>}
            {/* barcode floor */}
            {Array.from({ length: 21 }, (_, g) => { const x = L + (g / 20) * W; return <line key={g} x1={x} y1={base} x2={x} y2={base - (g % 5 === 0 ? 7 : 4)} stroke="var(--grey-3)" strokeWidth={0.7} className="lf-fade" style={{ animationDelay: `${g * 0.01}s` }} />; })}
            <line x1={L - 6} y1={base} x2={L + W + 6} y2={base} stroke={GRID} strokeWidth={0.9} className="lf-fade" />
            {xTicks.map((t) => <text key={t} x={X(t)} y={base + 16} fontSize={11} fill={MUTED} textAnchor="middle" className="lf-fade">{xFmt(t)}</text>)}
            {yTicks.map((t) => <g key={t} className="lf-fade"><line x1={L - 4} x2={L} y1={Y(t)} y2={Y(t)} stroke={FAINT} /><text x={L - 7} y={Y(t) + 4} fontSize={11} fill={MUTED} textAnchor="end">{t}</text></g>)}
            {vline && <g className="lf-fade"><line x1={X(vline.x)} x2={X(vline.x)} y1={T - 6} y2={base} stroke={FAINT} strokeDasharray="3 3" />{vline.label && <text x={X(vline.x) + 4} y={base - 8} fontSize={11} fill={MUTED}>{vline.label}</text>}</g>}
            {xLo && <text x={L} y={height - 4} fontSize={11} fontWeight={600} fill={MUTED} letterSpacing=".06em" className="lf-fade">{xLo}</text>}
            {xHi && <text x={L + W} y={height - 4} fontSize={11} fontWeight={600} fill={MUTED} textAnchor="end" letterSpacing=".06em" className="lf-fade">{xHi}</text>}
            {yCaption && <text x={10} y={(T + base) / 2} fontSize={11} fontWeight={600} fill={MUTED} letterSpacing=".06em" textAnchor="middle" transform={`rotate(-90 10 ${(T + base) / 2})`} className="lf-fade">{yCaption}</text>}
            {pts.map((p, i) => {
              const x = X(p.x), y = Y(p.y), lb = lab.get(p.key);
              return (
                <g key={p.key} {...(p.onClick ? { ...act(p.onClick), className: "lf-hit" } : {})}>
                  <line x1={x} y1={base} x2={x} y2={y} stroke={p.hero ? INK : FAINT} strokeWidth={p.hero ? 0.9 : 0.55} opacity={p.hero ? 0.8 : 0.6} className="lf-fade" style={{ animationDelay: `${0.2 + i * 0.05}s` }} />
                  <circle cx={x} cy={y} r={p.hero ? 4.6 : 2.8} fill={p.hero ? HERO : "var(--grey-5)"} className="lf-pop" style={{ animationDelay: `${0.25 + i * 0.05}s` }}><title>{p.title}</title></circle>
                  <circle cx={x} cy={y} r={9} fill="transparent"><title>{p.title}</title></circle>
                  {lb && <>
                    {lb.lv > 0 && <line x1={x} x2={x} y1={lb.y + 3} y2={y - 6} stroke={INK} strokeWidth={0.8} strokeDasharray="2 2" className="lf-fade" style={{ animationDelay: ".8s" }} />}
                    <text x={x} y={lb.y} fontSize={11} fontWeight={800} fill={INK} textAnchor="middle" className="lf-fade lf-halo" style={{ animationDelay: ".8s" }}>{p.label}</text>
                  </>}
                </g>
              );
            })}
            {!pts.length && <text x={w / 2} y={height / 2} fontSize={12} fill={MUTED} textAnchor="middle">{empty ?? "No points."}</text>}
          </svg>
        );
      }}
    </LfChart>
  );
}
