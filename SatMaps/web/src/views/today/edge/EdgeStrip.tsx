/* Structural edge strip: the three structural readings of one stock on one line, directly under the setup verdict and above the hero chart (W3 Move 2).
   SUPPORT FLOORS (how many of six floors meet under the pullback: jlaw_edges.json), RS QUALITY (is the strength earned on buying days: rs_quality.json), THEME STATE (theme_tells.json, with the exit it implies).
   Each cell renders only when its data exists, so an older build degrades silently. Provisional and untested: readings, never gates.
   Visual grammar: lieflat F5 / L15 tick rows (one tick = one thing, inked = present; the number is printed so colour is never the only cue), brutalist tokens, Electric Blue for the one "present" ink.
   Sources: ~/.claude/skills/lieflat-charts (tick grammar, card anatomy: the conclusion first) and ~/.claude/skills/visualization-builder (one message per cell, direct words, no chart junk). */
import { TickInline } from "@/components/lieflat/F5TickRows";
import { floorsOf, rsQualityOf, themeStateOf, useJlaw, useRsQuality, useThemeTellsMap } from "@/lib/edges";
import type { SnipeEdgeFields } from "@/lib/snipes";

const FLOORS: [string, string][] = [["ma_zone", "21-day average"], ["sma50", "50-day average"], ["old_ceiling", "old ceiling now floor"], ["trendline", "rising trendline"], ["weekly_ma20", "20-week average"], ["weekly_pivot", "prior weekly low"]];

export function EdgeStrip({ sym, theme, rs63, fields, exitPlan }: { sym: string; theme: string | undefined; rs63?: number | null; fields?: SnipeEdgeFields; exitPlan?: { exitWhy?: string | null; themeState?: string | null; mode?: string | null } | null }) {
  const RSQ = useRsQuality(), JL = useJlaw(), TT = useThemeTellsMap();
  const row = JL?.get(sym), fl = floorsOf(fields, row), present = new Set(fields?.confluence?.present ?? row?.confluence?.present ?? []);
  const rq = rsQualityOf(fields, RSQ?.get(sym)), th = themeStateOf(TT, theme, sym, exitPlan);
  const rs = rs63 ?? RSQ?.get(sym)?.rs63 ?? null;
  if (fl.n == null && !rq && !th) return null;
  return (
    <div className="ed-es" aria-label="Structural edge: support floors, RS quality, theme state">
      {fl.n != null && (
        <div className="ed-es-c" title={`${fl.label} meet under the pullback low. ${fl.text}. Provisional, untested: a reading, not a gate.`}>
          <h5>Support floors</h5>
          <div className="ed-es-v"><b>{fl.label}</b>{present.size > 0 && <span> · {FLOORS.filter(([k]) => present.has(k)).map(([, w]) => w).join(", ")}</span>}</div>
          <svg width={FLOORS.length * 16 + 2} height="16" viewBox={`0 0 ${FLOORS.length * 16 + 2} 16`} role="img" aria-label={`${fl.label} of ${FLOORS.length} possible`}>
            {FLOORS.map(([k, w], i) => <rect key={k} x={1 + i * 16} y="2" width="12" height="12" fill={present.has(k) ? "var(--text)" : "none"} stroke={present.has(k) ? "var(--text)" : "var(--hair-strong)"} strokeWidth="1.2"><title>{`${w}: ${present.has(k) ? "a floor here" : "not under the pullback"}`}</title></rect>)}
          </svg>
        </div>
      )}
      {rq && (
        <div className="ed-es-c" title={rq.tip}>
          <h5>RS quality</h5>
          <div className="ed-es-v">{rs != null && <b>RS {Math.round(rs)}</b>}<span className={rq.warn ? "is-warn" : ""}>{rs != null ? " · " : ""}{rq.warn ? "⚠ " : ""}{rq.word}</span></div>
          {rq.rsFp != null && <TickInline value={Math.max(0, Math.min(1, rq.rsFp)) * 100} unit={5} of={100} end={`${Math.round(rq.rsFp * 100)}% earned`} w={190} title={`${Math.round(rq.rsFp * 100)}% of the excess return over the market came on days the big players were buying (one tick = 5 points)`} />}
        </div>
      )}
      {th && (
        <div className="ed-es-c" title={th.tip}>
          <h5>Theme state</h5>
          <div className="ed-es-v"><b className={th.tone === "warn" ? "is-warn" : ""}>{th.tone === "warn" ? "⚠ " : ""}{th.word}</b>{th.name && <span> · {th.name}</span>}</div>
          <div className="ed-es-w">Exit: {th.exit}</div>
        </div>
      )}
    </div>
  );
}
