/* EP Learn diagrams after cathrynlavery/diagram-design (editorial SVG, no shadows, one blue accent, every exit labelled).
   - Flowchart (type-flowchart): the EP rule, left to right, continue → / stop ↓
   - State machine (type-state): the hold rule, Holding ⇄ Pulled back → Broken (terminal) */
import { NP } from "@/lib/echart";
import { Tv } from "@/theme/theme";

const E = { fontFamily: NP.mono, fontSize: 11, letterSpacing: "0.12em" } as const;
const N = { fontFamily: "Inter, system-ui, sans-serif", fontSize: 12, fontWeight: 600 } as const;
const A = { fontFamily: NP.mono, fontSize: 11 } as const;
function Arrow({ id }: { id: string }) { return <defs><marker id={id} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill={NP.ink} /></marker></defs>; }

export function EpRuleFlow({ counts }: { counts: { ep: number; thrust: number } }) {
  const D: [string, string][] = [["Gap 6%+ (or 1.5 ADR)?", "big burst instead? (10%+, tight week before)"], ["Day 8%+ (or 2 ADR)?", "not an EP"], ["Volume 2.5×+ normal?", "not an EP"], ["Closed in top 45%?", "not an EP: sellers won"], ["Quiet before, or 4×+ volume?", "not an EP: already running"], ["Locked at the circuit?", "skipped: could not be bought"]];
  const cont = ["yes", "yes", "yes", "yes", "yes", "no"];
  return (
    <svg viewBox="0 0 900 156" className="lr-dia lr-flow ep-flow" role="img" aria-label="EP rule flowchart">
      <Arrow id="epa" />
      <text x="0" y="12" style={E} fill={NP.muted}>FLOWCHART · HOW A DAY BECOMES AN EP (CONTINUE → , STOP ↓)</text>
      <rect x="0" y="40" width="46" height="34" rx="17" fill={NP.paper} stroke={NP.ink} /><text x="23" y="61" style={A} textAnchor="middle">DAY</text>
      {D.map(([q, stop], i) => { const cx = 92 + i * 120; return (
        <g key={q}>
          <line x1={cx - 42} y1="57" x2={cx - 36} y2="57" stroke={NP.ink} markerEnd="url(#epa)" />
          <polygon points={`${cx},25 ${cx + 36},57 ${cx},89 ${cx - 36},57`} fill={NP.paper} stroke={NP.ink} strokeWidth="1.3" />
          <foreignObject x={cx - 32} y="38" width="64" height="38"><div className="lr-dq">{q}</div></foreignObject>
          <text x={cx + 38} y="49" style={A} fill={NP.muted}>{cont[i]}</text>
          <line x1={cx} y1="89" x2={cx} y2="106" stroke={NP.ink} markerEnd="url(#epa)" />
          <text x={cx + 4} y="101" style={A} fill={NP.muted}>{cont[i] === "yes" ? "no" : "yes"}</text>
          <foreignObject x={cx - 56} y="108" width="112" height="44"><div className="lr-stop">{stop}</div></foreignObject>
        </g>); })}
      <line x1="756" y1="57" x2="770" y2="57" stroke={NP.ink} markerEnd="url(#epa)" />
      <polygon points="800,33 830,57 800,81 770,57" fill={NP.paper} stroke={NP.ink} strokeWidth="1.3" />
      <foreignObject x="774" y="44" width="52" height="26"><div className="lr-dq">News that day?</div></foreignObject>
      <line x1="830" y1="45" x2="846" y2="38" stroke={NP.ink} markerEnd="url(#epa)" /><line x1="830" y1="69" x2="846" y2="78" stroke={NP.ink} markerEnd="url(#epa)" />
      <rect x="848" y="22" width="52" height="28" rx="14" fill={Tv.skyTint} stroke={NP.blue} strokeWidth="2" /><text x="874" y="40" style={{ ...A, fontWeight: 700 }} fill={NP.blue} textAnchor="middle">EP {counts.ep}</text>
      <rect x="848" y="66" width="52" height="28" rx="14" fill={NP.paper} stroke={NP.ink} strokeWidth="1.4" /><text x="874" y="84" style={{ ...A, fontWeight: 700 }} textAnchor="middle">THR {counts.thrust}</text>
      <text x="836" y="34" style={A} fill={NP.muted}>yes</text><text x="836" y="92" style={A} fill={NP.muted}>no</text>
    </svg>
  );
}

export function HoldStates({ counts }: { counts: Record<string, number> }) {
  const S: [string, string, string, number, boolean][] = [["HOLDING", "≥ 70% line and ≥ 20-day avg", "Holding", 300, true], ["PULLED BACK", "under 70% line or 20-day avg", "Pulled back", 600, false]];
  return (
    <svg viewBox="0 0 900 200" className="lr-dia ep-hold" role="img" aria-label="Hold rule state diagram">
      <Arrow id="eha" />
      <text x="0" y="12" style={E} fill={NP.muted}>STATE DIAGRAM · WHAT HAPPENS AFTER THE EVENT DAY (LAST 60 SESSIONS IN BRACKETS)</text>
      <rect x="20" y="58" width="190" height="64" rx="8" fill={NP.paper} stroke={NP.ink} strokeWidth="1.4" />
      <text x="30" y="76" style={E} fill={NP.muted}>DAY 0</text><text x="30" y="94" style={N}>EVENT DAY</text><text x="30" y="111" style={A} fill={NP.muted}>marks the low, high and 70% line</text>
      <line x1="210" y1="90" x2="276" y2="90" stroke={NP.ink} markerEnd="url(#eha)" /><text x="216" y="84" style={A} fill={NP.muted}>next close</text>
      {S.map(([t, s, k, x, focal]) => (
        <g key={t}>
          <rect x={x - 20} y="58" width="210" height="64" rx="8" fill={focal ? Tv.skyTint : NP.paper} stroke={focal ? NP.blue : NP.ink} strokeWidth={focal ? 2 : 1.4} />
          <text x={x - 10} y="78" style={N} fill={focal ? NP.blue : NP.ink}>{t}</text>
          <text x={x + 180} y="78" style={{ ...N, fontFamily: NP.mono }} textAnchor="end" fill={focal ? NP.blue : NP.ink}>{counts[k] ?? 0}</text>
          <text x={x - 10} y="112" style={A} fill={NP.muted}>{s}</text>
        </g>))}
      <path d="M 490 80 L 578 80" stroke={NP.ink} markerEnd="url(#eha)" /><text x="534" y="74" style={A} fill={NP.muted} textAnchor="middle">slips</text>
      <path d="M 578 100 L 490 100" stroke={NP.ink} markerEnd="url(#eha)" /><text x="534" y="114" style={A} fill={NP.muted} textAnchor="middle">recovers</text>
      <rect x="630" y="140" width="266" height="50" rx="8" fill={NP.paper} stroke={NP.down} strokeWidth="1.8" />
      <circle cx="882" cy="158" r="7" fill="none" stroke={NP.down} /><circle cx="882" cy="158" r="4" fill={NP.down} />
      <text x="640" y="160" style={N} fill={NP.down}>BROKEN · {counts.Broken ?? 0}</text><text x="640" y="178" style={A} fill={NP.muted}>closed under the event-day low: setup off</text>
      <path d="M 700 122 C 704 130, 706 134, 708 138" stroke={NP.ink} fill="none" markerEnd="url(#eha)" />
      <path d="M 380 122 C 400 176, 540 178, 628 172" stroke={NP.ink} fill="none" markerEnd="url(#eha)" /><text x="410" y="186" style={A} fill={NP.muted}>closes under the event low (any time)</text>
      <text x="282" y="140" style={A} fill={NP.blue}>DELAYED EP = holding on days 3-15, ≤ 15% above the event close</text>
    </svg>
  );
}
