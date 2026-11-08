import { HoverTerm } from "./HoverTerm";
import { phaseHistory, breadthInt } from "@/lib/tonight";
import { dayLabel } from "@/lib/honesty";
import { at } from "@/lib/polyEngine";
import { marketPhase, breadthSentence, breadthWord, PHASE_WORDS, moodLabel } from "@/lib/plain";
import type { ReactNode } from "react";
export function StateCard({ pct, sessions, lastFlush, phase, marketState, children, density }: { density?: "compact"; pct: number | null; sessions: string[]; lastFlush?: string | null; phase: string | null; marketState: unknown; children?: ReactNode }) {
  const n = breadthInt(pct), ticks = phaseHistory(sessions, lastFlush);
  const heights: Record<string, number> = { SELL_OFF: 26, BOUNCE: 19, RECOVERING: 12, NORMAL: 5 };
  const rawPhase = at(marketState, "phase", "value");
  const current = marketPhase(marketState, phase);
  if (children) return <section className={`state-card state-card-expanded${density === "compact" ? " state-card-compact" : ""}`} aria-label="The market weather">{children}</section>;
  return <div className="state-card" data-el="T-W-GAUGE">
    {n == null ? <p>Breadth reading unavailable.</p> : <>
      <div className="state-reading"><HoverTerm term={`Breadth ${n}/100`} detail="785-name list, today. Rounded share: weak below 40, mixed 40–60 inclusive, strong above 60.">{breadthSentence(n)}</HoverTerm></div>
      <svg className="state-strip" viewBox="0 0 600 48" role="img" aria-label={breadthSentence(n)}>
        <rect x="10" y="8" width="580" height="12" fill="var(--sunken)" /><rect x="358" y="8" width="232" height="12" fill="var(--hair)" />
        {[0,40,60,100].map(v => <g key={v}><line x1={10+v*5.8} x2={10+v*5.8} y1="5" y2="25" stroke="var(--text)"/><text x={10+v*5.8} y="42" textAnchor="middle">{v}</text></g>)}
        <circle cx={10+Math.max(0,Math.min(100,n))*5.8} cy="14" r="7" fill="var(--text)" />
      </svg>
    </>}
    <HoverTerm term="Legacy dip-buy timeline · inferred from last flush" detail={`Last 10 sessions, tall = sell-off, short = normal, hatched = not read.\n${ticks.map(t => `${dayLabel(t.date)}: ${t.phase ?? "not read"}`).join("\n")}`}>
      <span className="tn-hist"><svg width={ticks.length*14} height="30" viewBox={`0 0 ${ticks.length*14} 30`} aria-hidden="true">{ticks.map((t,i) => t.phase ? <rect key={t.date} x={i*14+2} y={30-heights[t.phase]!} width="9" height={heights[t.phase]} fill="var(--text)" /> : <rect key={t.date} x={i*14+2} y="24" width="9" height="6" fill="none" stroke="var(--hair-strong)" strokeDasharray="2 2" />)}</svg><span>last 10 sessions</span></span>
    </HoverTerm>
    <ol className="tn-phase">{Object.entries(PHASE_WORDS).map(([key,word]) => <li key={key} className={current === key ? "is-now" : ""}><HoverTerm term={`${key}; older labels FLUSH / STRIKE / RECOVERY / NORMAL`} detail={`Engine phase: ${rawPhase ?? "not read"}`}>{word}{current === key ? " ●" : ""}</HoverTerm></li>)}</ol>
    <p>{moodLabel((at(marketState,"router","state","value") ?? at(marketState,"state")) as string | null)}</p>
  </div>;
}

/* One line for TODAY (UX overhaul 8 Nov): the same phrase, mood chip and breadth word as the full card; legacy detail lives in `hover`. */
export function StateCardCompact({ sentence, mood, pct, hover, strip = false }: { sentence: string; mood: string; pct: number | null; hover: string; strip?: boolean }) {
  const n = breadthInt(pct);
  return <div className="state-card-compact" data-el="T-W-STATE-LINE" title={hover}>
    <span className="scc-sentence">{sentence}</span>
    <span className="scc-chip">{mood}</span>
    {n != null && <span className="scc-breadth">{n} in 100 above their 50-day average: {breadthWord(pct)}</span>}
    {strip && n != null && <svg className="scc-strip" width="120" height="12" viewBox="0 0 120 12" aria-hidden="true"><rect x="0" y="4" width="120" height="4" fill="var(--sunken)" /><rect x="48" y="4" width="24" height="4" fill="var(--hair)" /><circle cx={Math.max(0, Math.min(100, n)) * 1.2} cy="6" r="4" fill="var(--text)" /></svg>}
  </div>;
}
