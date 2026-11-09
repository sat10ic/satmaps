/* MAP v2 blocks (overhaul v2 grammar pass, brief design/ux_overhaul/briefs/V2_MAP_2026-11.md).
   Band (two-tier mood + StateRibbon), block 2 sector heat strip, block 3 industry rank slope, block 4 phase shift.
   Rules not boxes; no black bars, no chips, no tables. No blue: MAP has no ACT. Numbers live in hovers. */
import { useMemo, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type Mood } from "@/lib/deskData";
import { PHASE_WORDS, mapPhaseWord, breadthWord } from "@/lib/plain";
import { PHASE_ORDER, type SectorStrip, type Slope, type PhaseMove } from "./mapV2Data";

export type Strip = { state: { router?: string; phase?: string; small_mid_state?: string; effective_state?: string | null }; tonight_mood?: { mood?: string } | null };
export interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }

/* phase in plain words for the band ("bounce" is on the checker's jargon list; the large-cap phase BOUNCE reads "rebounding") */
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" };
const sg = (v: number | null | undefined, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);

export function Block({ n, q, el, side, children, className }: { n: number; q: string; el: string; side?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`t2-block m2-block${className ? ` ${className}` : ""}`} data-el={el} aria-label={q}>
      <header className="t2-bh"><h2><span className="t2-num">{n}</span>{q}</h2>{side}</header>
      {children}
    </section>
  );
}

/* ---------- band: where is the market (same grammar as TONIGHT / COMMAND v2) ---------- */
/* above-50 breadth as a 0-100 dot strip (review FIX-2: v1 r5 drew a gauge; v2 r7 had moved it into hover prose). Value = regime.breadthPct (bug B2: the one breadth number). */
function Above50({ pct, hover }: { pct: number | null | undefined; hover: string }) {
  if (pct == null || !Number.isFinite(pct)) return <p className="m2-b50" data-el="M2-B50" title={hover}>breadth not read</p>;
  const w = 200, x = (v: number) => 6 + (Math.max(0, Math.min(100, v)) / 100) * (w - 12);
  return (
    <p className="m2-b50" data-el="M2-B50" data-pct={pct} title={hover}>
      <svg width={w} height="14" viewBox={`0 0 ${w} 14`} role="img" aria-label={`${Math.round(pct)} in 100 stocks above their 50-day average: ${breadthWord(pct)}`}>
        <line className="tr" x1={x(0)} x2={x(100)} y1="7" y2="7" />
        {[0, 40, 60, 100].map((t) => <line key={t} className="tk" x1={x(t)} x2={x(t)} y1="3" y2="11" />)}
        <circle className="dt" cx={x(pct)} cy="7" r="5" />
      </svg>
      <span data-chart-label>{Math.round(pct)} in 100 above the 50-day average: {breadthWord(pct)}</span>
    </p>
  );
}

export function Band({ ds, cal, ms, small, ready, hover, b50, b50Hover }: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; small: boolean; ready: boolean; hover: string; b50?: number | null; b50Hover?: string }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: ((ds?.tonight_mood as { large_cap_mood?: string } | null | undefined)?.large_cap_mood as Mood | undefined) ?? (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  const effMood = eff ? MOOD_OF_STATE[eff] ?? null : null;
  if (!ready) return <section className="t2-band" data-el="M2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="M2-BAND"><p className="t2-grey">Market read not built tonight.</p></section>;
  return (
    <section className="t2-band" data-el="M2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="M2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${hover}`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="M2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
        <Above50 pct={b50} hover={b50Hover ?? ""} />
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`} /> : <p className="t2-grey">Mood history not built yet.</p>}
        {cells.length > 1 && <p className="t2-cap" data-chart-label data-el="M2-RIB-CAP"><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span>{effMood && <span className="m2-ribtoday" data-el="M2-RIB-SMALL" title="The ribbon is the large-cap mood (mood_calendar history is router-based; the small and mid-cap state is computed live and not kept in the history: decision_strip.tonight_mood.small_mid_basis). Today's small and mid-cap mood is shown here so it is not read off the large-cap cell."><i className={`sw m-${effMood}`} />today, small and mid: {effMood}</span>}</p>}
      </div>
    </section>
  );
}

/* ---------- block 2: which sectors lead, new or continuing (heat strip vs the Nifty 500) ---------- */
const GREEN = "47,125,79", RUST = "179,65,43";
export function cellFill(v: number | null): string {
  if (v == null) return "transparent";
  const a = 0.1 + 0.85 * Math.min(1, Math.abs(v) / 1.5);
  return `rgba(${v >= 0 ? GREEN : RUST},${a.toFixed(2)})`;
}
/* 9 Nov: the running-lead bars moved off the face into the drawer "Sector lead, 20 sessions" (block 2 is now RotationMap.tsx). Unchanged data. */
export function SectorHeat({ rows, onOpen, moodOf }: { rows: SectorStrip[]; onOpen: (s: string) => void; moodOf?: (d: string) => Mood | null }) {
  if (!rows.length) return <p className="t2-grey" data-el="M2-SEC">Sector history not in the edge file yet.</p>;
  const max = Math.max(0.3, ...rows.filter((r) => !r.small).map((r) => Math.abs(r.today ?? 0)));
  const cmax = Math.max(0.5, ...rows.filter((r) => !r.small).flatMap((r) => r.cum.map((v) => Math.abs(v ?? 0))));
  const d = rows[0]!.dates;
  return (
    <div className="m2-sec" data-el="M2-SEC">
      <p className="t2-list-h" data-rank-header>ranked by lead over Nifty 500 · all states (no per-mood data yet)</p>
      <div className="m2-srow m2-shead" aria-hidden="true" data-chart-label><span /><span className="m2-mood" title="Market mood each of these sessions (mood_calendar, large-cap basis); the bars below are the sector's running lead over the Nifty 500">{d.map((x) => { const m = moodOf?.(x) ?? null; return <i key={x} data-mood={m ?? "none"} className={m ? `m-${m}` : "m-none"} title={`${x}: ${m ?? "mood not recorded"}`} />; })}</span><span title="today's session return minus the Nifty 500's (not the plain return the map shows)">today vs index</span><span /></div>
      <ol className="m2-slist">
        {rows.map((r) => {
          const n = r.cum.length, bw = 100 / Math.max(1, n);
          return (
          <li key={r.sector} className={`m2-srow${r.small ? " is-small" : ""}`} data-sector={r.sector} data-rel20={r.rel20 ?? ""} data-unranked={r.small ? "true" : "false"}
            title={`${r.sector} (${r.n} stocks on the map): ${sg(r.rel20)} points ahead of the Nifty 500 over 20 sessions, ${sg(r.rel5)} over 5 sessions, ${sg(r.today, 2)} today. Bars: running lead since ${r.dates[0]} (edge.json idx.sectors, money-weighted).${r.small ? " Fewer than 5 stocks: not ranked." : ""}`}>
            <button type="button" className="m2-sname" data-chart-label onClick={() => onOpen(r.sector)}>{SHORT[r.sector] ?? r.sector}</button>
            <svg className="m2-cum" viewBox="0 0 100 20" preserveAspectRatio="none" role="img" aria-label={`${r.sector} lead over the Nifty 500, ${n} sessions`}>
              <line x1="0" x2="100" y1="10" y2="10" className="m2-cz" vectorEffect="non-scaling-stroke" />
              {r.cum.map((v, i) => { const h = v == null || r.small ? 0 : Math.min(10, (Math.abs(v) / cmax) * 10); return <rect key={i} data-cell="1" x={i * bw + bw * 0.12} width={bw * 0.76} y={v != null && v >= 0 ? 10 - h : 10} height={Math.max(h, v == null ? 0 : 0.4)} className={r.small ? "is-small" : v != null && v >= 0 ? "is-up" : "is-down"}><title>{`${r.sector} ${r.dates[i]}: ${sg(v, 2)} points ahead of the Nifty 500 since ${r.dates[0]}`}</title></rect>; })}
            </svg>
            <span className="m2-zbar" data-today={r.today ?? ""}>
              <i className="m2-z0" />
              {!r.small && r.today != null && <b className={r.today >= 0 ? "is-up" : "is-down"} style={{ [r.today >= 0 ? "left" : "right"]: "50%", width: `${Math.max(2, (Math.abs(r.today) / max) * 50).toFixed(1)}%` }} />}
            </span>
            <em className={`m2-word${/leading/.test(r.word) ? " is-lead" : /new/.test(r.word) ? " is-new" : ""}`} data-chart-label>{r.word}</em>
          </li>
          );
        })}
      </ol>
      <p className="m2-foot" data-chart-label><i className="m2-k" style={{ background: "var(--m2-green)" }} /> ahead of the index <i className="m2-k" style={{ background: "var(--m2-rust)" }} /> behind · {d.length} sessions · top strip = mood that day</p>
    </div>
  );
}
const SHORT: Record<string, string> = { "Fast Moving Consumer Goods": "FMCG", "Consumer Discretionary": "Consumer disc.", "Information Technology": "IT", "Telecommunication": "Telecom", "Financial Services": "Financials" };

/* ---------- block 3: which industries are climbing the ranks (rank slope, 20 -> 5 -> now) ---------- */
export function IndustrySlope({ rows, N, climbed10, onOpen }: { rows: Slope[]; N: number; climbed10: number; onOpen: (n: string) => void }) {
  if (!rows.length) return <p className="t2-grey" data-el="M2-IND">No industry has a 20-session rank history yet.</p>;
  const x = (r: number) => 4 + ((N - r) / Math.max(1, N - 1)) * 92; /* rank N at the left, 1 (strongest) at the right, in % */
  return (
    <div className="m2-ind" data-el="M2-IND" data-climbed10={climbed10}>
      <p className="t2-list-h" data-rank-header>ranked by places climbed, 20 sessions · all states (no per-mood data yet)</p>
      <div className="m2-irow m2-ihead" aria-hidden="true" data-chart-label><span /><span className="m2-iax"><b>#{N} weakest</b><b>3-month strength</b><b>strongest #1</b></span><span /></div>
      <ol className="m2-ilist">
        {rows.map((r) => (
          <li key={r.name} className="m2-irow" data-ind={r.name} data-from={r.from} data-mid={r.mid} data-now={r.now}
            title={`${r.name}: rank ${r.from} twenty sessions ago, ${r.mid} five sessions ago, ${r.now} now (of ${N}; 1 = strongest 3-month strength)${r.verdict ? ` · edge engine: ${r.verdict}` : ""}`}>
            <button type="button" className="m2-iname" data-chart-label onClick={() => onOpen(r.name)}>{r.name}</button>
            <svg className="m2-slope" viewBox="0 0 100 14" preserveAspectRatio="none" role="img" aria-label={`${r.name} from rank ${r.from} to ${r.now}`}>
              <line x1="0" x2="100" y1="7" y2="7" className="m2-track" vectorEffect="non-scaling-stroke" />
              <line x1={x(r.from)} x2={x(r.now)} y1="7" y2="7" className={r.climb >= 0 ? "m2-run is-up" : "m2-run is-down"} vectorEffect="non-scaling-stroke" />
              <line x1={x(r.mid)} x2={x(r.mid)} y1="2" y2="12" className="m2-mid" vectorEffect="non-scaling-stroke" />
            </svg>
            <span className="m2-pins" aria-hidden="true"><i className="m2-from" style={{ left: `${x(r.from)}%` }} /><i className="m2-now" style={{ left: `${x(r.now)}%` }} /></span>
            <em className="m2-climb" data-chart-label>{r.climb > 0 ? "▲" : r.climb < 0 ? "▼" : ""}{Math.abs(r.climb)}{r.isNew ? " new" : ""}</em>
          </li>
        ))}
      </ol>
      <p className="m2-foot" data-chart-label><i className="m2-kfrom" /> 20 sessions ago <i className="m2-kmid" /> 5 ago <i className="m2-know" /> now · new = most of the climb in 5 sessions</p>
    </div>
  );
}

/* ---------- block 4: what changed this week (industries by phase, a week ago vs now) ---------- */
export const PHASE_FILL: Record<string, string> = { "POWERING UP": "#2f7d4f", "TURNING UP": "#accab4", "COOLING OFF": "#e3cf9a", "FALLING BACK": "#e1b2a5" };
export function PhaseShiftBlock({ wk, now, total, moves, onOpen, face = 4 }: { wk: Record<string, number>; now: Record<string, number>; total: number; moves: PhaseMove[]; onOpen: (m: PhaseMove) => void; face?: number }) {
  if (!total) return <p className="t2-grey" data-el="M2-PH">No phase history for industries yet.</p>;
  const bar = (c: Record<string, number>, when: "wk" | "now", label: string) => (
    <div className="m2-prow" data-when={when}>
      <span className="m2-plab" data-chart-label>{label}</span>
      <span className="m2-pbar">
        {PHASE_ORDER.map((p) => c[p]! > 0 && <i key={p} data-phase={p} data-count={c[p]} style={{ flexGrow: c[p], background: PHASE_FILL[p] }} className={p === "POWERING UP" ? "is-dark" : ""} title={`${mapPhaseWord(p)}: ${c[p]} of ${total} industries ${when === "wk" ? "a week ago" : "now"}`}><span data-chart-label>{c[p]}</span></i>)}
      </span>
    </div>
  );
  return (
    <div className="m2-ph" data-el="M2-PH" data-total={total}>
      <p className="t2-list-h" data-rank-header title={`${total} industries with a phase both times, 5 sessions apart (edge.json phase.industries ph / phWk)`}>{total} industries sorted by phase · all states (no per-mood data yet)</p>
      {bar(wk, "wk", "a week ago")}
      {bar(now, "now", "now")}
      <p className="m2-foot m2-pkey" data-chart-label>{PHASE_ORDER.map((p) => <span key={p}><i className="m2-k" style={{ background: PHASE_FILL[p] }} />{mapPhaseWord(p)}</span>)}</p>
      {moves.length > 0 && (
        <ol className="m2-moves">
          {moves.slice(0, face).map((m) => (
            <li key={m.kind + m.name} className="m2-move" data-move={m.up ? "up" : "down"} title={`${m.name} (${m.kind}): ${mapPhaseWord(m.from)} a week ago, ${mapPhaseWord(m.to)} now`}>
              <span className="m2-sw2" aria-hidden="true"><i style={{ background: PHASE_FILL[m.from] }} /><b>→</b><i style={{ background: PHASE_FILL[m.to] }} /></span>
              <button type="button" className="m2-mname" data-chart-label onClick={() => onOpen(m)}>{m.name}{m.kind === "sector" ? " (sector)" : ""}</button>
              <em className={m.up ? "is-up" : "is-down"} data-chart-label data-dir={m.up ? "up" : "down"}>{m.up ? "▲ rose to" : "▼ slipped to"} {mapPhaseWord(m.to)}</em>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
