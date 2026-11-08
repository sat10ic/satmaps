/* Learn drawer diagrams, drawn after cathrynlavery/diagram-design (editorial SVG, no shadows, one accent, labelled transitions):
   - Lifecycle phase map  (type-state.md, "Lifecycle phase map" semantic pattern)  -> IPO life from listing to breakout
   - Flowchart            (type-flowchart.md: oval start/end, rect step, diamond decision, every exit labelled) -> how the verdict is read
   - Schematic line glyphs (type-line.md, sparkline-sized)                           -> the 7 base shapes + "too fast"
   Skin: tokens from src/theme/tokens.css, accent = sky (one signal focal) (1-2 focal nodes), mono eyebrow labels. */
import { NP } from "@/lib/echart";
import { Tv } from "@/theme/theme";

const E = { fontFamily: NP.mono, fontSize: 11, letterSpacing: "0.12em" } as const;   // eyebrow
const N = { fontFamily: "Inter, system-ui, sans-serif", fontSize: 12, fontWeight: 600 } as const; // node-name
const A = { fontFamily: NP.mono, fontSize: 11 } as const;                           // arrow-label
function Arrow({ id }: { id: string }) { return <defs><marker id={id} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill={NP.ink} /></marker></defs>; }

/* Lifecycle phase map: 4 primary phases left->right, a wait/recovery band below, terminal outcomes on the right. */
export function IpoLifecycle({ counts }: { counts: Record<string, number> }) {
  const P: [string, string, string][] = [["LISTING WEEK", "days 1-5", "price is being found"], ["FINDING A BASE", "day 6 onward", "a pause of 35% or less"], ["NEAR THE BUY POINT", "within 5% below", "prior 20-day high"], ["BREAKOUT", "close above it", "volume 1.4x, above 20-day avg"]];
  const cnt = [counts.week ?? 0, counts.base ?? 0, counts.near ?? 0, counts.bo ?? 0];
  return (
    <svg viewBox="0 0 900 240" className="lr-dia" role="img" aria-label="IPO lifecycle: listing week, finding a base, near the buy point, breakout; side states bottom carving and broken listing">
      <Arrow id="lca" />
      <text x="0" y="12" style={E} fill={NP.muted}>LIFECYCLE PHASE MAP · ONE IPO, LEFT TO RIGHT</text>
      <circle cx="10" cy="72" r="6" fill={NP.ink} />
      <line x1="16" y1="72" x2="36" y2="72" stroke={NP.ink} strokeWidth="1.4" markerEnd="url(#lca)" />
      {P.map(([t, s, w], i) => { const x = 40 + i * 212, focal = i === 3; return (
        <g key={t}>
          <rect x={x} y="40" width="180" height="64" rx="8" fill={focal ? Tv.skyTint : NP.paper} stroke={focal ? NP.blue : NP.ink} strokeWidth={focal ? 2 : 1.4} />
          <text x={x + 10} y="58" style={E} fill={focal ? NP.blue : NP.muted}>{`0${i + 1} · ${s.toUpperCase()}`}</text>
          <text x={x + 10} y="76" style={N} fill={NP.ink}>{t}</text>
          <text x={x + 10} y="94" style={A} fill={NP.muted}>{w}</text>
          <text x={x + 170} y="76" style={{ ...N, fontFamily: NP.mono }} textAnchor="end" fill={focal ? NP.blue : NP.ink}>{cnt[i]}</text>
          {i < 3 && <line x1={x + 180} y1="72" x2={x + 210} y2="72" stroke={NP.ink} strokeWidth="1.4" markerEnd="url(#lca)" />}
        </g>); })}
      <text x="232" y="34" style={A} fill={NP.muted}>day 6</text><text x="444" y="34" style={A} fill={NP.muted}>gets within 5%</text><text x="656" y="34" style={A} fill={NP.muted}>closes above</text>
      {/* wait / recovery band */}
      <rect x="252" y="140" width="392" height="44" rx="8" fill="none" stroke={NP.ink} strokeDasharray="4 3" />
      <text x="262" y="156" style={E} fill={NP.muted}>WAIT · BAND</text>
      <text x="262" y="174" style={A} fill={NP.ink}>above the buy point, or still 5-15% below it: wait for a new pause</text>
      <path d="M 350 104 C 350 122, 350 126, 350 140" stroke={NP.ink} fill="none" markerEnd="url(#lca)" /><text x="356" y="124" style={A} fill={NP.muted}>pause too wide</text>
      <path d="M 560 140 C 560 126, 560 122, 560 106" stroke={NP.ink} fill="none" markerEnd="url(#lca)" /><text x="566" y="124" style={A} fill={NP.muted}>new pause forms</text>
      {/* terminal outcomes */}
      {[["BOTTOM CARVING", "more than 35% below its high", 196], ["BROKEN LISTING", "below issue price or day-1 low", 196]].map(([t, s], i) => { const y = 132 + i * 52; return (
        <g key={String(t)}>
          <rect x="690" y={y} width="200" height="42" rx="8" fill={NP.paper} stroke={NP.ink} strokeWidth="1.4" />
          <circle cx="878" cy={y + 21} r="7" fill="none" stroke={NP.ink} /><circle cx="878" cy={y + 21} r="4" fill={NP.ink} />
          <text x="700" y={y + 18} style={N}>{t}</text><text x="700" y={y + 33} style={A} fill={NP.muted}>{s}</text>
        </g>); })}
      <path d="M 210 104 C 196 236, 620 236, 688 206" stroke={NP.ink} fill="none" markerEnd="url(#lca)" /><text x="400" y="230" style={A} fill={NP.muted}>falls under issue / day-1 low (any time)</text>
      <path d="M 644 162 L 688 156" stroke={NP.ink} fill="none" markerEnd="url(#lca)" /><text x="648" y="181" style={A} fill={NP.muted}>keeps falling</text>
    </svg>
  );
}

/* Flowchart: how the verdict is read (top->down would be too tall; left->right with Yes = right, No = down). */
export function VerdictFlow() {
  const D = [["Real IPO?", "not one: no base is read"], ["Listing week?", "WATCH: price still found"], ["₹1 Cr a day?", "NO EDGE: too thin"], ["Above issue + day-1 low?", "NO EDGE: buyers losing"], ["Base > 35% deep?", "WATCH: V-shaped bottom (weak)"], ["Within 5% of buy point?", "WAIT / WATCH"]];
  const yes = [false, false, true, true, false, true]; // which answer continues to the right
  return (
    <svg viewBox="0 0 900 150" className="lr-dia lr-flow" role="img" aria-label="Verdict flowchart">
      <Arrow id="vfa" />
      <text x="0" y="12" style={E} fill={NP.muted}>FLOWCHART · HOW THE VERDICT IS READ (CONTINUE → , STOP ↓)</text>
      <rect x="0" y="40" width="46" height="34" rx="17" fill={NP.paper} stroke={NP.ink} /><text x="23" y="61" style={A} textAnchor="middle">IPO</text>
      {D.map(([q, stop], i) => { const cx = 92 + i * 128; return (
        <g key={q}>
          <line x1={cx - 50} y1="57" x2={cx - 34} y2="57" stroke={NP.ink} markerEnd="url(#vfa)" />
          <polygon points={`${cx},27 ${cx + 34},57 ${cx},87 ${cx - 34},57`} fill={NP.paper} stroke={NP.ink} strokeWidth="1.3" />
          <foreignObject x={cx - 30} y="40" width="60" height="36"><div className="lr-dq">{q}</div></foreignObject>
          <text x={cx + 38} y="50" style={A} fill={NP.muted}>{yes[i] ? "yes" : "no"}</text>
          <line x1={cx} y1="87" x2={cx} y2="106" stroke={NP.ink} markerEnd="url(#vfa)" />
          <text x={cx + 4} y="100" style={A} fill={NP.muted}>{yes[i] ? "no" : "yes"}</text>
          <foreignObject x={cx - 56} y="108" width="112" height="40"><div className="lr-stop">{stop}</div></foreignObject>
        </g>); })}
      <line x1="766" y1="57" x2="796" y2="57" stroke={NP.ink} markerEnd="url(#vfa)" />
      <rect x="800" y="38" width="96" height="38" rx="19" fill={Tv.skyTint} stroke={NP.blue} strokeWidth="2" /><text x="848" y="61" style={{ ...N, fontFamily: NP.mono }} fill={NP.blue} textAnchor="middle">EDGE</text>
    </svg>
  );
}

/* Base-shape glyphs (schematic, not price data): one line per shape, listing at left, the base box shaded. */
const G: Record<string, string> = {
  "IPO flag": "M2,40 L14,12 L18,16 L22,14 L26,17 L30,15 L34,16 L38,8",
  "J-curve": "M2,14 L8,30 L14,36 L20,32 L26,22 L32,14 L38,8",
  "Shallow base": "M2,34 L10,10 L16,18 L22,15 L28,19 L34,13 L38,8",
  "Shallow wide base": "M2,34 L6,10 L12,16 L18,13 L24,18 L30,14 L34,15 L38,8",
  "Deep base": "M2,34 L8,8 L14,24 L18,30 L24,24 L30,14 L38,8",
  "Deep wide base": "M2,34 L5,8 L10,22 L16,30 L22,28 L28,22 L34,14 L38,8",
  "Bottom carving": "M2,6 L8,18 L14,30 L20,38 L26,40 L32,39 L38,40",
  "Too fast": "M2,34 L8,8 L12,30 L16,10 L20,8",
};
export function ShapeGlyph({ name }: { name: string }) {
  const d = G[name] ?? G["Shallow base"]!;
  return <svg viewBox="0 0 40 44" width="72" height="56" aria-hidden="true"><line x1="0" y1="43" x2="40" y2="43" stroke={NP.rule} /><path d={d} fill="none" stroke={name === "Bottom carving" || name === "Too fast" ? NP.down : NP.ink} strokeWidth="2" strokeLinejoin="round" /><circle cx="2" cy={Number(d.split(",")[1]!.split(" ")[0])} r="2" fill={NP.blue} /></svg>;
}
export const SHAPES: [string, string, string][] = [
  ["IPO flag", "High made in the first week; 5-7 quiet days after it.", "Fast leaders. The flag high is the buy point."],
  ["J-curve", "Days 3-7: dips, then a tight right side near the top.", "Very early. The candle matters more than volume."],
  ["Shallow base", "10-20% deep, within about 3 weeks of the high.", "Strong demand. The best-known IPO base."],
  ["Shallow wide base", "Under 20% deep, over 3-6 months.", "Slow, orderly. Use large-base rules."],
  ["Deep base", "30-35% deep, 2-5 weeks long.", "Needs a strong recovery before the buy point."],
  ["Deep wide base", "30-35% deep, over 6 months.", "Old IPO; the base has to be rebuilt."],
  ["Bottom carving", "More than 35% below its high.", "Never EDGE. Past ~40%, wait for a developed bottom."],
  ["Too fast", "A deep base back near its high in under 2 weeks.", "Not a base yet: let it build one."],
];