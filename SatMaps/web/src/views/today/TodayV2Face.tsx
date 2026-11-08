/* TODAY v2 face (overhaul v2 grammar pass, brief design/ux_overhaul/briefs/V2_TODAY_2026-11.md).
   One question: which themes moved today, was the move broad or narrow, and which are starting to climb?
   One picture per block; numbers live in hovers. No blue (TODAY has no ACT). Green / rust = rose / fell only. */
import { useEffect, useMemo, useState, type KeyboardEvent, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HeatCells } from "@/components/viz";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type Mood, type CalSession } from "@/lib/deskData";
import { TODAY_V2_STATE_TAG, todayV2Headline } from "@/lib/plain";
import { fmtPct, type Flow, type Group, type Period, type Row } from "@/lib/todaySlice";
import { shareWords, shortName, windowPhrase, reasonLabel } from "./todayWords";
import { climbRows, dayType, groupsRose, moveRows, quadrant, quadrantCounts, rankY, scatterDots, type ClimbRow, type Dot, type MoveRow } from "./todayV2Data";
import "./today-v2.css";

export interface TodayV2Docs {
  ds: { state?: { router?: string; effective_state?: string; small_mid_state?: string; phase?: string }; tonight_mood?: { mood?: string } } | null;
  cal: { tonight_session?: string; sessions?: Record<string, CalSession> } | null;
  phase: string | null;
  bigBuyers: Set<string>;
}
export interface TodayV2Props {
  docs: TodayV2Docs;
  session: string;
  list: Group[];            /* the ranked list (filters and order applied), groups of 5+ */
  groups: Group[];          /* every group in the grain */
  grainWord: string;        /* "themes" | "industries" */
  rankWord: string;         /* what the list is ranked by, in words */
  leader: string | null;    /* highest money-weighted return in the window (same rule as the list) */
  period: Period;
  rowsBy: Map<string, Row>;
  emerging: Group[];
  themeFlow: Map<string, Flow>;
  totalThemes: number;
  advances: number; declines: number; n500: number | null; openTrades: number;
  stateHover: string;
  firstRotation: string[];
  controls: ReactNode;
  onOpen: (name: string, rank?: number) => void;
  onOpenTheme: (name: string) => void;
}

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const MOOD_FILL: Record<Mood, string> = { sunny: "#accab4", bumpy: "#ece7da", stormy: "#e1b2a5" };
const onKey = (f: () => void) => (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } };

export function TodayV2Face(p: TodayV2Props) {
  const small = useSmall();
  const { ds, cal } = p.docs;
  const router = ds?.state?.router ?? null;
  const eff = ds?.state?.effective_state ?? null;
  const tonight = String(cal?.tonight_session ?? p.session);
  const tm = (ds?.tonight_mood?.mood as Mood | undefined) ?? null;
  const effMood: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const ribbon = useMemo(() => buildRibbon(cal?.sessions ?? {}, tonight, small ? 40 : 120, { mood: tm ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase: p.docs.phase }), [cal, tonight, small, tm, router, p.docs.phase]);
  const moodOf = useMemo(() => {
    const S = cal?.sessions ?? {};
    return (d: string): Mood | null => {
      const s = S[d];
      if (s) return ((s.mood as Mood | null) ?? (s.router ? MOOD_OF_STATE[s.router] ?? null : null));
      return d >= tonight ? tm ?? null : null;
    };
  }, [cal, tonight, tm]);

  const rows = useMemo(() => moveRows(p.list, p.rowsBy, p.period, p.docs.bigBuyers), [p.list, p.rowsBy, p.period, p.docs.bigBuyers]);
  const { rose, of } = useMemo(() => groupsRose(p.groups, p.period), [p.groups, p.period]);
  const leader = p.leader ? shortName(p.leader) : null;
  const headline = todayV2Headline(dayType(rose, of), effMood, rose, of, windowPhrase(p.period), leader).replace(/\bthemes\b/, p.grainWord);
  const climbs = useMemo(() => climbRows(p.emerging, p.themeFlow), [p.emerging, p.themeFlow]);
  const dots = useMemo(() => scatterDots(p.groups, p.period), [p.groups, p.period]);

  return (
    <main className="td2" data-today-v2="1">
      <header className="td2-state">
        <p className="td2-mood" data-el="TD2-MOOD" title={p.stateHover}>{tierHeadline(eff, "small")} <span>· {tierHeadline(router, "large")}</span></p>
        <div className="td2-ribbon" title="Large-cap mood by session from mood_calendar (small and mid history not recorded yet); dotted top = bounce, tick = state changed; today outlined">
          <StateRibbon cells={ribbon} label={`Last ${ribbon.length} sessions by mood, today at the right edge`} />
        </div>
      </header>
      <section className="td2-answer">
        <h1 data-el="TD2-HEAD" title={`Groups of 5 or more stocks, return weighted by money traded ${windowPhrase(p.period)}. Broad rise = 60% or more of them rose; broad fall = 40% or fewer.`}>{headline}</h1>
        <BreadthBar adv={p.advances} dec={p.declines} n500={p.n500} open={p.openTrades} />
      </section>
      {p.controls}
      <div className="td2-mid">
        <Moves rows={rows} period={p.period} rankWord={p.rankWord} grainWord={p.grainWord} moodOf={moodOf} small={small} onOpen={p.onOpen} />
        <Climb rows={climbs} total={p.totalThemes} firstRotation={p.firstRotation} onOpen={p.onOpenTheme} />
      </div>
      <Scatter dots={dots} period={p.period} grainWord={p.grainWord} hero={new Set(rows.map((r) => r.name))} small={small} onOpen={p.onOpen} />
    </main>
  );
}

/* ---------- T1 market breadth bar ---------- */
function BreadthBar({ adv, dec, n500, open }: { adv: number; dec: number; n500: number | null; open: number }) {
  const tot = adv + dec;
  const a = tot ? (100 * adv) / tot : 50;
  return (
    <div className="td2-breadth" data-el="TD2-BREADTH" title={`${adv} stocks rose and ${dec} fell today (wider NSE list). Nifty 500 ${fmtPct(n500, 2)} today. Open trades from the trade journal.`}>
      <span className="td2-bbar" role="img" aria-label={`${adv} rose, ${dec} fell`}><i className="td2-bup" data-seg="rose" style={{ width: `${a}%` }} /><i className="td2-bdn" data-seg="fell" style={{ width: `${100 - a}%` }} /></span>
      <span className="td2-blab" data-chart-label="1"><b className="up">{adv} rose</b> · <b className="down">{dec} fell</b>{` today · Nifty 500 ${fmtPct(n500, 1)} today · ${open} open trades`}</span>
    </div>
  );
}

/* ---------- T2 hero: small multiples, one 20-session ribbon per top group ---------- */
function Moves({ rows, period, rankWord, grainWord, moodOf, small, onOpen }: { rows: MoveRow[]; period: Period; rankWord: string; grainWord: string; moodOf: (d: string) => Mood | null; small: boolean; onOpen: (n: string, rank?: number) => void }) {
  const span = Math.max(0.5, Math.min(5, Math.max(0, ...rows.flatMap((r) => r.days.map((d) => Math.abs(d.v ?? 0))))));
  const W = small ? 230 : 280, H = 30, mid = H / 2;
  return (
    <section className="td2-moves" data-el="TD2-MOVES" aria-label={`Which ${grainWord} moved`}>
      <h2 data-rank-header="1" title={`Top ${rows.length} ${grainWord} (5+ stocks). Each row: the last 20 sessions of the group's daily move weighted by money traded (same scale on every row, ±${span.toFixed(1)}%), background = market mood that session; today's bar solid. Right: one cell per stock, green rose, rust fell ${windowPhrase(period)}; a dot = big buyers present.`}>
        Which {grainWord} moved <span className="td2-basis">ranked by {rankWord} · {TODAY_V2_STATE_TAG}</span>
      </h2>
      <div className="td2-mrows">
        {rows[0] && (
          <div className="td2-mrow td2-mhead" aria-hidden="true">
            <span className="td2-cap" data-chart-label="1">mood each session</span>
            <svg className="td2-rib" viewBox={`0 0 ${W} 8`} preserveAspectRatio="none" width={W} height={8}>
              {rows[0].days.map((d, j) => { const m = moodOf(d.d); const bw = W / Math.max(1, rows[0]!.days.length); return <rect key={d.d} x={j * bw} y={0} width={bw - 1} height={8} fill={m ? (m === "bumpy" ? "#d8cfb9" : MOOD_FILL[m]) : "none"}><title>{`${d.d}: ${m ?? "mood not recorded"}`}</title></rect>; })}
            </svg>
            <span />
            <span className="td2-cap" data-chart-label="1">one cell per stock</span>
          </div>
        )}
        {rows.map((r, i) => {
          const bw = W / Math.max(1, r.days.length);
          const reason = reasonLabel(r.up, r.n, i + 1, windowPhrase(period));
          return (
            <div key={r.name} className="td2-mrow" data-theme={r.name} role="button" tabIndex={0} aria-label={`Open ${r.name}`} onClick={() => onOpen(r.name, i + 1)} onKeyDown={onKey(() => onOpen(r.name, i + 1))}
              title={`#${i + 1} ${r.name}: ${fmtPct(r.ret, 2)} weighted by money traded ${windowPhrase(period)}; ${shareWords(r.up, r.n, period)}; ${r.count} stocks. Click to open.`}>
              <span className="td2-mn" data-chart-label="1">{shortName(r.name)}<em>{r.count}</em></span>
              <svg className="td2-rib" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" width={W} height={H} role="img" aria-label={`${r.name}: 20 sessions of daily moves, today last`}>
                <line x1={0} x2={W} y1={mid} y2={mid} className="td2-axis-l" />
                {r.days.map((d, j) => {
                  const v = Math.max(-span, Math.min(span, d.v ?? 0)); const h = (Math.abs(v) / span) * (mid - 1);
                  const today = j === r.days.length - 1;
                  return <rect key={d.d} data-bar="1" data-today={today ? "1" : undefined} className={`td2-b ${v >= 0 ? "is-up" : "is-dn"}${today ? " is-today" : ""}`} x={j * bw + bw * 0.14} y={v >= 0 ? mid - h : mid} width={bw * 0.72} height={Math.max(0.8, h)}><title>{`${d.d}: ${d.v == null ? "no data" : fmtPct(d.v, 2)}${today ? " (today)" : ""}`}</title></rect>;
                })}
              </svg>
              <svg className="td2-ret" viewBox="0 0 64 20" width={64} height={20} aria-label={`${fmtPct(r.ret, 1)} ${windowPhrase(period)}`}><text x={62} y={15} textAnchor="end" className={r.ret != null && r.ret < 0 ? "td2-rt is-dn" : "td2-rt is-up"}>{fmtPct(r.ret, 1)}</text></svg>
              <ShareStrip row={r} period={period} reason={reason} />
            </div>
          );
        })}
        {!rows.length && <p className="td2-grey">No group matches.</p>}
      </div>
    </section>
  );
}

function ShareStrip({ row, period, reason }: { row: MoveRow; period: Period; reason: string | null }) {
  const n = row.cells.length;
  const cw = Math.max(2, Math.min(10, Math.floor(144 / Math.max(1, n)) - 1));
  const label = row.small ? `${row.up} of ${row.n} up ${windowPhrase(period)} · n too small` : reason ? reason.replace(/^ranked by [^;]+; /, "") : `${row.up} of ${row.n} up ${windowPhrase(period)}`;
  return (
    <span className={`td2-share${row.small ? " is-small" : ""}`} data-el="TD2-SHARE" data-n={row.n} data-unranked={row.small ? "true" : undefined} title={reason ?? shareWords(row.up, row.n, period)}>
      <span className="td2-cells" aria-hidden="true">
        {row.small ? <i className="td2-hatch" style={{ width: Math.max(30, n * (cw + 1)) }} /> :
          row.cells.map((c) => <i key={c.s} className={c.v == null ? "c-na" : c.v > 0 ? "c-up" : c.v < 0 ? "c-dn" : "c-flat"} style={{ width: cw }} title={`${c.s} ${fmtPct(c.v, 1)}${c.big ? " · big buyers present" : ""}`}>{c.big && <u />}</i>)}
      </span>
      <span className="td2-sl" data-chart-label="1">{label}</span>
    </span>
  );
}

/* ---------- T3 who is starting to climb: rank lines ---------- */
function Climb({ rows, total, firstRotation, onOpen }: { rows: ClimbRow[]; total: number; firstRotation: string[]; onOpen: (n: string) => void }) {
  const W = 120, H = 28;
  return (
    <section className="td2-climb" data-el="TD2-CLIMB" aria-label="Themes starting to climb">
      <h2 data-rank-header="1" title={`Emerging themes: climbing the ranks (3 months → 1 week, ranked by the top 3 stocks' return) and busier than usual (20%+ of stocks in a volume surge, or 2+ surging with strong closes at least matching weak ones). Not tested against past results: Not enough proof yet. Shown when a theme has 3+ stocks; under 5 drawn grey. Industries new to the 5-session top 5: ${firstRotation.length ? firstRotation.join(", ") : "none"}.`}>
        Starting to climb <span className="td2-basis">ranked by share in a volume surge · {TODAY_V2_STATE_TAG}</span>
      </h2>
      <p className="td2-cap" data-chart-label="1"><span>rank, 3 months → today</span><span>stocks up, 10 sessions</span></p>
      <div className="td2-crows">
        {rows.map((r) => {
          const pts = r.ranks.map((k, i) => (k == null ? null : [6 + (i * (W - 12)) / 3, rankY(k, total, H)] as const));
          const path = pts.filter(Boolean).map((q, i) => `${i ? "L" : "M"}${q![0].toFixed(1)},${q![1].toFixed(1)}`).join("");
          return (
            <div key={r.name} className={`td2-crow${r.small ? " is-small" : ""}`} data-climb={r.name} data-n={r.count} role="button" tabIndex={0} onClick={() => onOpen(r.name)} onKeyDown={onKey(() => onOpen(r.name))}
              title={`${r.name}: rank ${r.ranks.map((k) => k ?? "–").join(" → ")} of ${total} (3 months → today); ${shareWords(r.up, r.n, "1D")}; ${r.surge ?? 0}% of stocks in a volume surge${r.busiest ? `; busiest ${r.busiest}` : ""}${r.rising ? "; ▲ money flowing in" : ""}. Click to open.`}>
              <span className="td2-cn" data-chart-label="1">{r.rising && <i className="td2-in" aria-label="inflow" title="Rising inflow: rank improved from 3 months to 1 month to 1 week, climbed at least 15% of the list, today no worse than 3 months ago, at least half its stocks rose over 5 sessions, 3+ stocks.">▲</i>}{r.name}<em>{r.small ? `${r.count} · n too small` : r.count}</em></span>
              <svg className="td2-rank" viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" aria-label={`${r.name} rank line`}>
                <line x1={0} x2={W} y1={H - 1} y2={H - 1} className="td2-axis-l" />
                <path d={path} className="td2-rl" />
                {pts.map((q, i) => q && <circle key={i} data-pt="1" cx={q[0]} cy={q[1]} r={i === 3 ? 3.2 : 2} className={i === 3 ? "td2-rd is-now" : "td2-rd"} />)}
              </svg>
              <b className="td2-cl" data-chart-label="1">▲ {r.climb}</b>
              <span className="td2-heat"><HeatCells cells={r.cells} count={r.count} cellW={11} cellH={13} label="stocks up, by session" /></span>
            </div>
          );
        })}
        {!rows.length && <p className="td2-grey">No theme is both busier than usual and climbing today.</p>}
      </div>
    </section>
  );
}

/* ---------- T4 broad or narrow: every group as a dot ---------- */
function Scatter({ dots, period, grainWord, hero, small, onOpen }: { dots: Dot[]; period: Period; grainWord: string; hero: Set<string>; small: boolean; onOpen: (n: string) => void }) {
  if (!dots.length) return <section className="td2-scatter" data-el="TD2-SCATTER"><p className="td2-grey">No {grainWord} with 5+ stocks in this window.</p></section>;
  const W = small ? 358 : 1552, H = small ? 260 : 250, L = 34, R = 10, T = 8, B = 18;
  const xs = dots.map((d) => Math.abs(d.x)).sort((a, b) => a - b);
  const span = Math.max(0.5, (xs[xs.length - 1] ?? 1) * 1.04);
  const X = (v: number) => L + ((Math.max(-span, Math.min(span, v)) + span) / (2 * span)) * (W - L - R);
  const Y = (v: number) => T + (1 - v / 100) * (H - T - B);
  const q = quadrantCounts(dots);
  /* Labels for the hero groups: placed right of the dot, nudged down past any label already placed (greedy, no overlap). */
  const placed: { x: number; y: number; w: number; name: string }[] = [];
  for (const d of dots.filter((q) => hero.has(q.name)).slice(0, small ? 4 : 8).sort((a, b) => Y(a.y) - Y(b.y))) {
    const name = shortName(d.name).slice(0, 22); const w = name.length * 7.2 + 4;
    let x = X(d.x) + 7; if (x + w > W - R) x = X(d.x) - 7 - w;
    let y = Y(d.y) - 5;
    for (let k = 0; k < 12; k++) { const hit = placed.find((p) => Math.abs(p.y - y) < 13 && p.x < x + w && x < p.x + p.w); if (!hit) break; y = hit.y + 13; }
    placed.push({ x, y, w, name });
  }
  const labelled = placed;
  return (
    <section className="td2-scatter" data-el="TD2-SCATTER" aria-label="Broad or narrow">
      <h2 title={`Every ${grainWord.replace(/s$/, "")} with 5+ stocks. Right = rose ${windowPhrase(period)} (weighted by money traded); up = more of its stocks rose. Broad = most stocks moved with the group; narrow = a few big stocks moved it. Dot size = stocks in the group; outlined dots = the rows above.`}>
        Broad or narrow? <span className="td2-basis">every {grainWord.replace(/s$/, "")} {windowPhrase(period)}, dot = one group</span>
      </h2>
      <svg viewBox={`0 0 ${W} ${H}`} className="td2-ssvg" role="img" aria-label="Return against share of stocks up, one dot per group">
        <rect x={X(0)} y={T} width={W - R - X(0)} height={Y(50) - T} className="td2-q-br" />
        <rect x={L} y={Y(50)} width={X(0) - L} height={H - B - Y(50)} className="td2-q-bf" />
        <line x1={X(0)} x2={X(0)} y1={T} y2={H - B} className="td2-axis" />
        <line x1={L} x2={W - R} y1={Y(50)} y2={Y(50)} className="td2-axis-l" />
        <text x={X(0) + 6} y={T + 12} className="td2-ql td2-halo" data-chart-label="1">broad rise {q["broad rise"]}</text>
        <text x={X(0) + 6} y={H - B - 4} className="td2-ql td2-halo" data-chart-label="1">narrow rise {q["narrow rise"]}</text>
        <text x={X(0) - 6} y={H - B - 4} textAnchor="end" className="td2-ql td2-halo" data-chart-label="1">broad fall {q["broad fall"]}</text>
        <text x={X(0) - 6} y={T + 12} textAnchor="end" className="td2-ql td2-halo" data-chart-label="1">narrow fall {q["narrow fall"]}</text>
        <text x={L - 4} y={T + 8} textAnchor="end" className="td2-tl" data-chart-label="1">100%</text>
        <text x={L - 4} y={Y(50) + 4} textAnchor="end" className="td2-tl" data-chart-label="1">50%</text>
        <text x={L - 4} y={H - B} textAnchor="end" className="td2-tl" data-chart-label="1">0</text>
        <text x={X(-span)} y={H - 4} className="td2-tl" data-chart-label="1">{fmtPct(-span, 1)}</text>
        <text x={X(0)} y={H - 4} textAnchor="middle" className="td2-tl" data-chart-label="1">0</text>
        <text x={X(span)} y={H - 4} textAnchor="end" className="td2-tl" data-chart-label="1">{fmtPct(span, 1)}</text>
        {dots.map((d) => (
          <circle key={d.name} data-dot="1" cx={X(d.x)} cy={Y(d.y)} r={Math.min(9, 1.6 + Math.sqrt(d.n) * 0.9)} className={`td2-dot ${d.x >= 0 ? "is-up" : "is-dn"}${hero.has(d.name) ? " is-hero" : ""}`} onClick={() => onOpen(d.name)}>
            <title>{`${d.name}: ${fmtPct(d.x, 2)} ${windowPhrase(period)}, ${d.y.toFixed(0)}% of ${d.n} stocks up · ${quadrant(d.x, d.y)}`}</title>
          </circle>
        ))}
        {labelled.map((d) => <text key={`l${d.name}`} x={d.x} y={d.y} className="td2-dl td2-halo" data-chart-label="1">{d.name}</text>)}
      </svg>
    </section>
  );
}

