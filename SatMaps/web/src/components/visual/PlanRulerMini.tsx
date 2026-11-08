/* Mini plan ruler (lieflat hairline grammar, F12 dumbbell logic on an R scale), shared by COMMAND (snipe rows, Other setups) and the stock drawer.
   Sources: ~/.claude/skills/lieflat-charts (F12 Dumbbell Queue: one scale for every row, hairline marks, the number printed so colour is never the only cue)
   and ~/.claude/skills/visualization-builder (one scale for every row so rows compare honestly; direct label at the end of the mark; no chart junk).
   ONE scale for every row, -1R (the stop) to +2.5R, so a stub of 0.23R and a bar of 2.10R of room read at a glance.
   Two tones: risk = the hatched grey run from the stop to the entry, reward = the solid blue run from the entry to the first supply. Stop = ink square, entry = ink tick, +1R = hollow diamond.
   The room is also printed ("+0.23R") so colour is never the only cue. Under 1R of room is amber with a warning glyph. */
export interface RulerPlan { entry: number; stop: number; room?: { firstSupplyPrice?: number | null; firstSupplyR?: number | null; openSky?: boolean | null } | null; optionalExit?: { oneR?: number } }

const px = (v: number | null | undefined) => (v == null ? "–" : v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(1));
/* a very large room (a tiny stop makes it huge) prints as "10R+" so the number stays readable */
const rr = (v: number) => (v >= 10 ? "10×+" : `${v.toFixed(1)}×`);

export function PlanRuler({ p, w = 176, na = "–", ink }: { p?: RulerPlan | null; w?: number; na?: string; ink?: boolean }) {
  if (!p || !(p.entry > p.stop)) return <span className="cm-na">{na}</span>;
  const risk = p.entry - p.stop, sup = p.room?.firstSupplyPrice ?? null, sr = p.room?.firstSupplyR ?? (sup != null ? +((sup - p.entry) / risk).toFixed(2) : null), open = !!p.room?.openSky && sr == null;
  const A = 4, B = Math.min(98, w - 70), MAXR = 2.5, X = (r: number) => A + ((Math.max(-1, Math.min(MAXR, r)) + 1) / (MAXR + 1)) * (B - A), reward = open ? MAXR : Math.min(sr ?? 0, MAXR), thin = sr != null && sr < 1;
  const lab = open ? "open" : sr != null ? rr(sr) : "–", run = ink ? "var(--text)" : "var(--text)"; /* ink: blue is reserved for ACT, so every plan that is not a buy window draws its room run in ink (attention grammar, wave 1) */
  return (
    <svg width={w} height="24" viewBox={`0 0 ${w} 24`} role="img" aria-label={`Risk 1R, room to first supply ${lab}`} className="cm-ruler">
      <title>{`Stop ${px(p.stop)} (square, -1R) · entry ${px(p.entry)} (tick, 0R) · +1R ${px(p.optionalExit?.oneR ?? p.entry + risk)} (hollow diamond)${sup != null ? ` · first supply ${px(sup)}, ${sr}R above entry (end of the room run)` : open ? " · open sky above" : ""}`}</title>
      <rect x={X(-1)} y="8" width={X(0) - X(-1)} height="8" fill="var(--grey-4)" opacity=".55" />
      <line x1={X(-1)} x2={X(0)} y1="12" y2="12" stroke="var(--text)" strokeWidth="1" strokeDasharray="2 2" />
      {reward > 0 && <rect x={X(0)} y="8" width={Math.max(2, X(reward) - X(0))} height="8" fill={run} />}
      {open && <path d={`M${X(MAXR) - 1},7 L${X(MAXR) + 4},12 L${X(MAXR) - 1},17 Z`} fill={run} />}
      <rect x={X(-1) - 3.5} y="8.5" width="7" height="7" fill="var(--text)" />
      <line x1={X(0)} x2={X(0)} y1="3" y2="21" stroke="var(--text)" strokeWidth="2" />
      <path d={`M${X(1)},7 L${X(1) + 4},12 L${X(1)},17 L${X(1) - 4},12 Z`} fill="var(--card)" stroke="var(--text)" strokeWidth="1.3" />
      <text x={B + 6} y="16" fontSize="12" fontWeight="800" fill={thin ? "var(--amber)" : "var(--text)"} className="lf-ui">{thin ? "⚠ " : ""}{lab}</text>
    </svg>
  );
}
