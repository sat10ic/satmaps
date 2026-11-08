/* PORT of lieflat catalogue L3 "Barcode Lollipop".
   Source: ~/.claude/skills/lieflat-charts/templates/lupi-gallery.html, card "Ninety days as a barcode", block `// ════ 2 · barcode lollipop ════`.
   Encoding kept from the template: the BARCODE - one hairline per day across the full height (grid grey .7), drawn whether or not anything happened; on each day a lollipop whose
   dot HEIGHT is the day's reading (r 2.7, 4.6 for the labelled peaks) with a stem; the top peaks are labelled with a halo; month/date labels in spaced caps. Dots and stems pop in with
   a tiny per-day stagger. The one binary the template spends on the dot FILL (weekend = hollow) is spent here on the day's class instead.
   Adaptations (each is a rule, not taste):
   - in level mode the stem keeps the template's deterministic gravity length (14 + rnd*26, never past the floor); in diverging mode (`base`) the stem runs to the zero line so it carries the value,
   - `base` turns it into a diverging barcode (position above / below a zero line carries the sign, so no red/green is needed),
   - `cls` (0 / 1 / 2 = three classes max) picks the fill: 0 = Electric Blue (the HERO signal), 1 = mid grey, 2 = ink; null = hollow dashed ("not measured", never drawn as quiet),
   - a second `late` row (thin triangles up / down) so the footprint strip keeps exactly two pre-attentive attributes per row (height + class colour),
   - `slots` / `idx` / margins let the strip share an x scale with a price chart above it. Every day has a full-height hit column with a <title> (> 50 marks rule). */
import { INK, PAPER, MUTED, FAINT, HERO, clamp, rnd, LfChart } from "./core";

export interface L3Day { d: string; v: number | null; cls?: 0 | 1 | 2 | null; late?: number | null; title: string; label?: string }
export const L3_FILL = [HERO, "var(--grey-4)", INK] as const;
export function L3BarcodeLollipop({ days, domain, base, h = 120, fixedW, marginL = 4, marginR = 4, slots, idx, peaks = 0, compact, withLate, fmt = (v: number) => v.toFixed(1), hot, edgeLabels, ariaLabel }: {
  days: L3Day[]; domain?: [number, number]; base?: number | null; h?: number; fixedW?: number; marginL?: number; marginR?: number; slots?: number; idx?: number[];
  peaks?: number; compact?: boolean; withLate?: boolean; fmt?: (v: number) => string; hot?: number | null; edgeLabels?: boolean; ariaLabel?: string;
}) {
  const n = slots ?? days.length;
  return (
    <LfChart fixedWidth={fixedW} replay={!compact}>
      {(w) => {
        const lateH = withLate ? (compact ? 6 : 14) : 0, labelH = edgeLabels ? 14 : 0, top = peaks > 0 ? 14 : 3, bot = h - lateH - labelH - (base != null && peaks > 0 ? 15 : 2);
        const vs = days.map((x) => x.v).filter((v): v is number => v != null);
        const lo = domain?.[0] ?? Math.min(...vs, base ?? Infinity, 0), hi = domain?.[1] ?? Math.max(...vs, base ?? -Infinity);
        const cw = (w - marginL - marginR) / n;
        const X = (i: number) => marginL + (i + 0.5) * cw, Y = (v: number) => bot - ((clamp(v, lo, hi) - lo) / (hi - lo || 1)) * (bot - top);
        const dotR = compact ? Math.min(2.4, Math.max(1.6, cw * 0.32)) : Math.min(3.2, Math.max(2, cw * 0.3));
        const slot = (k: number) => (idx ? idx[k]! : k);
        const pk: number[] = [];
        if (peaks > 0) for (const k of [...days.keys()].filter((k) => days[k]!.v != null).sort((a, b) => Math.abs(days[b]!.v! - (base ?? 0)) - Math.abs(days[a]!.v! - (base ?? 0)))) { if (pk.every((t) => Math.abs(slot(t) - slot(k)) >= 6)) pk.push(k); if (pk.length === peaks) break; }
        const zeroY = base != null ? Y(base) : bot;
        return (
          <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={ariaLabel ?? `Barcode lollipop, ${days.length} sessions`}>
            {/* the barcode: one hairline per slot, full height */}
            {days.map((_, k) => <line key={k} x1={X(slot(k))} x2={X(slot(k))} y1={top - 2} y2={bot + 1} stroke="var(--hair)" strokeWidth={0.7} className="lf-fade" style={{ animationDelay: `${k * 0.004}s` }} />)}
            {base != null && <line x1={marginL} x2={w - marginR} y1={zeroY} y2={zeroY} stroke={FAINT} strokeWidth={0.9} className="lf-fade" />}
            {days.map((x, k) => {
              if (x.v == null && x.cls == null) return null;
              const i = slot(k), cx = X(i), cy = x.v == null ? zeroY : Y(x.v), big = pk.includes(k), r = big ? dotR + 1.6 : dotR;
              const fill = x.cls == null ? PAPER : L3_FILL[x.cls], hollow = x.cls == null;
              return (
                <g key={x.d + k}>
                  <line x1={cx} x2={cx} y1={cy} y2={base != null ? zeroY : Math.min(bot, cy + 14 + rnd(k + 1, 9) * 26)} stroke={hollow ? FAINT : fill === "var(--grey-4)" ? FAINT : fill} strokeWidth={1.1} className="lf-fade" style={{ animationDelay: `${0.3 + k * 0.008}s` }} />
                  <circle cx={cx} cy={cy} r={r} fill={fill} stroke={hollow ? INK : hot === k ? INK : "none"} strokeWidth={hollow ? 1.1 : 1} strokeDasharray={hollow && x.v == null ? "2 2" : undefined} className="lf-pop" style={{ animationDelay: `${0.3 + k * 0.008}s` }} />
                  {big && x.v != null && <text x={cx} y={cy + (base != null && x.v < base ? 16 : -8)} fontSize={11} fontWeight={800} fill={INK} textAnchor="middle" className="lf-fade lf-halo" style={{ animationDelay: ".9s" }}>{x.label ?? fmt(x.v)}</text>}
                </g>
              );
            })}
            {withLate && days.map((x, k) => {
              if (x.late == null) return null; const cx = X(slot(k)), y = h - lateH / 2 - labelH, s = compact ? 2.2 : 3.4, up = x.late >= 0;
              return <path key={"l" + k} d={up ? `M${cx - s},${y + s * 0.7} L${cx + s},${y + s * 0.7} L${cx},${y - s * 0.9} Z` : `M${cx - s},${y - s * 0.7} L${cx + s},${y - s * 0.7} L${cx},${y + s * 0.9} Z`} fill={up ? INK : PAPER} stroke={INK} strokeWidth={0.8} className="lf-fade" style={{ animationDelay: `${0.4 + k * 0.008}s` }} />;
            })}
            {edgeLabels && days.length > 1 && [0, days.length - 1].map((k) => <text key={k} x={X(slot(k))} y={h - 3} fontSize={11} fill={MUTED} textAnchor={k === 0 ? "start" : "end"} className="lf-fade">{days[k]!.label ?? days[k]!.d}</text>)}
            {/* hit columns: every day is a real record */}
            {days.map((x, k) => <rect key={"h" + k} x={X(slot(k)) - cw / 2} y={0} width={cw} height={h} fill="transparent" data-viz-mark={"day" + k} data-hc-title="Session" data-hc-lines={x.title}></rect>)}
          </svg>
        );
      }}
    </LfChart>
  );
}
