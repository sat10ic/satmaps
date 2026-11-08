/* PORT of lieflat catalogue F11 "Tick Gauge".
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "How far to the quarter's goal", block `// ════ C7 · tick gauge ════`.
   Encoding kept from the template: a 210-degree dial (A0 = -195deg, sweep 210deg) of hairline ticks, one tick = one unit (1 % of target);
   inked ticks (length 13 + rnd*6, stroke 1) = earned, un-inked ticks (5 + rnd*2.5, stroke .6, faint) = still to go; milestone dots + small numbers on an inner ring;
   an inked tip bead just outside the dial; big 800-weight centre number with a spaced-caps sub-line.
   Adaptations: radius in px (1 SVG unit = 1 CSS px so text stays >= 11px), `ticks`/`max` instead of a fixed 100, optional `ghost` (hollow bead = the value some sessions ago),
   `marks` generalise the 25/50/75/100 milestones (zone thresholds + "typical"). Palette = brutalist tokens, the tip bead is the single HERO. */
import { INK, PAPER, MUTED, FAINT, HERO, rnd, pol, LfChart } from "./core";

export interface GaugeMark { v: number; label?: string }
export interface TickGaugeProps {
  value: number; max?: number; ticks?: number; r?: number; marks?: GaugeMark[]; ghost?: number | null; ghostTitle?: string;
  center?: string; sub?: string; hero?: boolean; title?: string; label?: string; compact?: boolean;
}
/* Sweep: the template uses 210 degrees (-195 to +15). Here the dial is a symmetric half circle (-180 to 0, i.e. 9 o'clock over 12 to 3 o'clock) so both halves are equal and nothing reads as clipped;
   un-inked ticks are as long as inked ones (the template's 5-7 px stubs made the right half look missing). */
const A0 = -180, SW = 180;

export function TickGaugeSvg({ value, max = 100, ticks = 100, r = 104, marks = [], ghost = null, ghostTitle, center, sub, hero = true, title, label, compact }: TickGaugeProps) {
  const s = r / 104, Ro = r + 22 * s, pad = 6;
  const vbW = Math.ceil(2 * Ro + 2 * pad), cx = vbW / 2, cy = Math.ceil(Ro + pad);
  const vbH = Math.ceil(cy + (compact ? 2 : 26 * s) + pad);
  const v = Math.max(0, Math.min(max, value)), goal = Math.round((v / max) * ticks);
  const aT = A0 + (v / max) * SW, [ex, ey] = pol(cx, cy, r + 20 * s, aT);
  return (
    <svg width={vbW} height={vbH} viewBox={`0 0 ${vbW} ${vbH}`} role="img" aria-label={label ?? `${center ?? value} of ${max}`}>
      {Array.from({ length: ticks }, (_, k) => {
        const a = A0 + (k / ticks) * SW, inked = k < goal, len = (inked ? 13 + rnd(k + 1, 3) * 6 : 9 + rnd(k + 1, 7) * 3) * s;
        const [x1, y1] = pol(cx, cy, r, a), [x2, y2] = pol(cx, cy, r + len, a);
        /* the whole 180-degree dial is always drawn: the un-inked ticks are the scale (structure), so they carry no entrance animation and a screenshot taken mid-entrance still shows the full arc;
           only the inked ticks (the value) animate in, quickly (0.6 s of stagger in all). */
        return inked
          ? <line key={k} x1={x1} y1={y1} x2={x2} y2={y2} stroke={INK} strokeWidth={1.1} className="lf-fade" style={{ animationDelay: `${(k / ticks) * 0.6}s` }} />
          : <line key={k} x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--hair-strong)" strokeWidth={1.1} />;
      })}
      {marks.map((m) => {
        const a = A0 + (Math.max(0, Math.min(max, m.v)) / max) * SW, [dx, dy] = pol(cx, cy, r - 7 * s, a), [tx, ty] = pol(cx, cy, r - 19 * s, a);
        return (
          <g key={m.v} className="lf-fade" style={{ animationDelay: ".4s" }}>
            <circle cx={dx} cy={dy} r={1.4} fill={FAINT} />
            {!compact && m.label != null && <text x={tx} y={ty + 4} fontSize={11} fontWeight={600} fill={MUTED} textAnchor="middle">{m.label}</text>}
          </g>
        );
      })}
      {ghost != null && (() => { const [gx, gy] = pol(cx, cy, r + 20 * s, A0 + (Math.max(0, Math.min(max, ghost)) / max) * SW); return <circle cx={gx} cy={gy} r={3.2 * Math.max(0.7, s)} fill={PAPER} stroke={INK} strokeWidth={1.2} className="lf-pop" style={{ animationDelay: ".5s" }}><title>{ghostTitle ?? `before: ${ghost}`}</title></circle>; })()}
      <circle cx={ex} cy={ey} r={2.4 * Math.max(0.8, s)} fill={hero ? HERO : INK} className="lf-pop" style={{ animationDelay: ".6s" }} />
      {center != null && (
        <text x={cx} y={cy - 4 * s} fontSize={Math.max(14, Math.round(34 * s))} fontWeight={800} fill={INK} textAnchor="middle" className="lf-fade lf-ui" style={{ animationDelay: ".5s" }}>
          {center}{title && <title>{title}</title>}
        </text>
      )}
      {sub != null && !compact && <text x={cx} y={cy + 17 * s} fontSize={11} fontWeight={600} fill={MUTED} textAnchor="middle" letterSpacing=".1em" className="lf-fade" style={{ animationDelay: ".55s" }}>{sub}</text>}
    </svg>
  );
}

/* LfChart wrapper: plays on scroll, centred. */
export function F11TickGauge(p: TickGaugeProps) {
  const r = p.r ?? 104, Ro = r + 22 * (r / 104);
  return <LfChart fixedWidth={Math.ceil(2 * Ro + 12)} style={{ margin: "0 auto", width: Math.ceil(2 * Ro + 12) }}>{() => <TickGaugeSvg {...p} />}</LfChart>;
}

/* F11 straightened (the same ticks as the dial, laid on a line - exactly what L15 Ballot Tally does with the same tick grammar):
   n ticks, one tick = one step (here one session since a flush). Ticks up to `value` are inked, the current one is tall and the single HERO, the rest are short and faint.
   `labels` name stretches of ticks underneath (position carries the phase, so no colour is needed). */
export function TickLine({ n, value, w, labels = [], hero = true, title, label }: { n: number; value: number | null; w: number; labels?: { from: number; to: number; text: string }[]; hero?: boolean; title?: string; label?: string }) {
  const slot = w / n, labH = labels.length ? 30 : 0, h = 34 + labH, base = 32;
  return (
    <LfChart fixedWidth={w} replay={false} style={{ width: w }}>
      {() => (
        <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={label ?? title ?? `step ${value ?? "unknown"} of ${n}`}>
          {Array.from({ length: n }, (_, k) => {
            const x = k * slot + slot / 2, inked = value != null && k <= value, cur = value === k, len = cur ? 30 : inked ? 16 + rnd(k + 1, 3) * 6 : 9 + rnd(k + 1, 7) * 3;
            return <line key={k} x1={x} x2={x} y1={base} y2={base - len} stroke={cur && hero ? HERO : inked ? INK : "var(--hair-strong)"} strokeWidth={cur ? 2.4 : inked ? 1.2 : 1} className="lf-fade" style={{ animationDelay: `${k * 0.03}s` }} />;
          })}
          <line x1={0} x2={w} y1={base + 1} y2={base + 1} stroke="var(--hair)" strokeWidth={0.8} />
          {labels.map((l, li) => <text key={l.text} x={li === labels.length - 1 ? w : l.from * slot} y={h - 2 - (li % 2 ? 0 : 14)} fontSize={11} fontWeight={700} fill={value != null && value >= l.from && value <= l.to ? INK : MUTED} textAnchor={li === labels.length - 1 ? "end" : "start"} letterSpacing=".04em" className="lf-fade">{l.text}</text>)}
          {title && <title>{title}</title>}
        </svg>
      )}
    </LfChart>
  );
}
