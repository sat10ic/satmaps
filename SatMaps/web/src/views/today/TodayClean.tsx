/* TODAY in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same lib functions as the classic face (moveRows, groupsRose, dayType, todayV2Headline, climbRows, climbScale,
   scatterDots, quadrantCounts, buildRibbon, moodWords), fed the same lists TodayScreen builds once, so no number can differ between looks.
   Every datapoint of the classic face is here, drawn by question: a tile row; the themes that moved as diverging bars with one segment per
   member stock and their last 20 sessions; the whole market as stacked bars and a 50-day scale; broad or narrow as a scatter with plain
   quadrant words; themes starting to climb as small multiples of rank slope lines. The classic drawers sit unchanged in the last card. */
import { useMemo, useState, type ReactNode } from "react";
import { buildRibbon, MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { todayV2Headline } from "@/lib/plain";
import { fmtPct, PERIODS, PERIOD_WORDS, stateOf, type Period } from "@/lib/todaySlice";
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { useWidth } from "@/views/command/commandFace";
import { shareWords, shortName, windowPhrase, reasonLabel } from "./todayWords";
import { climbRows, climbScale, dayType, groupsRose, moveRows, quadrant, quadrantCounts, rankYIn, scatterDots, type ClimbRow, type Dot, type MoveRow } from "./todayV2Data";
import { moodWords, type TodayV2Props } from "./TodayV2Face";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./today-clean.css";

const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const QUAD = [["broad rise", "rose, with most of its stocks"], ["narrow rise", "rose on a few of its stocks"], ["narrow fall", "fell, though most of its stocks rose"], ["broad fall", "fell, with most of its stocks"]] as const;

export interface TodayControls {
  period: Period; setPeriod: (p: Period) => void; grain: "theme" | "industry"; setGrain: (g: "theme" | "industry") => void; q: string; setQ: (s: string) => void;
  sort: string; setSort: (k: string) => void; sorts: [string, string][]; risingCount: number; surgeOnly: boolean; setSurgeOnly: (v: boolean) => void;
  edgeOnly: boolean; setEdgeOnly: (v: boolean) => void; edgeReady: boolean; scope: string; scopeHover: string;
}
export interface TodayCleanProps extends Omit<TodayV2Props, "controls"> { ctl: TodayControls; drawers: ReactNode; explain: string; onStock: (s: string) => void }

export function TodayClean(p: TodayCleanProps) {
  const { ds, cal } = p.docs;
  const router = ds?.state?.router ?? null, eff = ds?.state?.effective_state ?? null;
  const tonight = String(cal?.tonight_session ?? p.session);
  const effMood: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  /* today's cell = the headline (small and mid caps) mood, past cells large caps: the classic face's rule, same expression */
  const tm: Mood | null = (ds?.tonight_mood?.effective_mood as Mood | undefined) ?? effMood ?? (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null);
  const ribbon = useMemo(() => buildRibbon(cal?.sessions ?? {}, tonight, 120, { mood: tm, router, phase: p.docs.phase }), [cal, tonight, tm, router, p.docs.phase]);
  const moodOf = useMemo(() => {
    const S = cal?.sessions ?? {};
    return (d: string): Mood | null => { const s = S[d]; if (d === tonight) return tm; if (s) return ((s.mood as Mood | null) ?? (s.router ? MOOD_OF_STATE[s.router] ?? null : null)); return d >= tonight ? tm ?? null : null; };
  }, [cal, tonight, tm]);
  const rows = useMemo(() => moveRows(p.list, p.rowsBy, p.period, p.docs.bigBuyers), [p.list, p.rowsBy, p.period, p.docs.bigBuyers]);
  const { rose, of } = useMemo(() => groupsRose(p.groups, p.period), [p.groups, p.period]);
  const kind = dayType(rose, of);
  const leader = p.leader ? shortName(p.leader) : null;
  const headline = todayV2Headline(kind, effMood, rose, of, windowPhrase(p.period), leader).replace(/\bthemes\b/, p.grainWord);
  const climbs = useMemo(() => climbRows(p.emerging, p.themeFlow), [p.emerging, p.themeFlow]);
  const [moodMain, moodRest] = moodWords(eff, router);
  const median = p.incomplete.includes("tw");
  const dots = useMemo(() => scatterDots(p.groups, p.period), [p.groups, p.period]);
  const qc = quadrantCounts(dots);
  const win = windowPhrase(p.period), one = p.grainWord.replace(/ies$/, "y").replace(/s$/, "");
  const lead = p.list.find((g) => g.name === p.leader) ?? null, lw = lead?.win[p.period];
  const top = rows[0] ?? null, withMost = rows.filter((r) => r.n > 0 && r.up / r.n >= 0.5).length;
  const bigQ = (Object.entries(qc) as [string, number][]).sort((a, b) => b[1] - a[1])[0];
  const mostClimb = [...climbs].sort((a, b) => b.climb - a.climb)[0] ?? null;
  const retWord = median ? "median return (money-weighted not written yet)" : "weighted by money traded";

  return (
    <main className="dc tc" data-el="TC" data-screen="today-clean">
      <header className="dc-head tc-head">
        <div className="tc-headl">
          <h1>Where money went today</h1>
          <p className="tc-hero" data-el="TC-HEAD" title={`Groups of 5 or more stocks, return ${median ? "(median; money-weighted not written yet)" : "weighted by money traded"} ${win}. Rising day = 60% or more of them rose; falling day = 40% or fewer; else mixed.`}>{headline}</p>
          <p className="dc-meta" data-el="TC-META">{day(p.session)} close · <span data-el="TC-MOOD" title={p.stateHover}>{moodMain} · {moodRest}</span></p>
        </div>
        <div className="cc-mood tc-mood" data-el="TC-MOODSTRIP">
          <p className="cc-mood-h">Market mood, last {ribbon.length} sessions</p>
          {ribbon.length > 1 ? <div className="dc-ribbon cc-ribbon" data-el="TC-RIBBON" data-n={ribbon.length} role="img" aria-label={`Mood by session, last ${ribbon.length} sessions, today outlined at the right`}>
            {ribbon.map((c) => <i key={c.date} className={`is-${c.mood ?? "none"}${c.today ? " is-today" : ""}`} data-date={c.date} data-mood={c.mood ?? ""} data-phase={c.phase ?? ""} data-tick={c.tick ? "1" : ""}
              title={`${day(c.date)}: ${c.mood ?? "not recorded"}${c.today ? " (today: small and mid caps)" : " (large caps)"}${c.phase ? ` · ${c.phase.toLowerCase()}` : ""}${c.tick ? " · large-cap state changed" : ""}`} />)}
          </div> : <p className="dc-empty">Mood history not built yet.</p>}
          <p className="dc-legend cc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined (small and mid caps)</span></p>
        </div>
      </header>

      {p.incomplete.length > 0 && <p className="tc-warn" data-el="TC-INCOMPLETE" title={`today_slice.json has no ${p.incomplete.join(", ")} on any group: the nightly writes this file in two steps and the second has not landed.`}>Tonight's file is still being written: money-weighted returns and climbing themes are not in yet. Reload after the nightly finishes.</p>}

      <div className="dc-tiles" data-el="TC-TILES">
        <Tile el="TC-T-ROSE" tone={kind === "Rising day" ? "teal" : kind === "Falling day" ? "amber" : "ink"} label={`${cap1(p.grainWord)} that rose`} value={of ? <>{rose}<small> of {of}</small></> : "–"} sub={kind ? `${kind.toLowerCase()} · groups of 5+ stocks, ${win}` : `no ${p.grainWord} measured`} />
        <Tile el="TC-T-LEAD" label={`Strongest ${one}`} value={leader ?? "–"} sub={lead && lw ? `${fmtPct(lw.tw ?? null, 1)} ${win} · ${lw.up} of ${lw.n} stocks up` : "no leader in this window"} />
        <Tile el="TC-T-BROAD" tone={bigQ && /fall/.test(bigQ[0]) ? "amber" : "teal"} label="Rose with most stocks" value={dots.length ? <>{qc["broad rise"]}<small> of {dots.length}</small></> : "–"} sub={`${p.grainWord} where half or more of the stocks rose ${win}`} />
        <Tile el="TC-T-STOCKS" tone={p.advances >= p.declines ? "teal" : "amber"} label="Stocks that rose" value={<>{p.advances}<small> vs {p.declines} fell</small></>} sub="today, wider NSE list" />
        <Tile el="TC-T-A50" label="Above their 50-day average" value={p.above50 == null ? "–" : <>{Math.round(p.above50)}<small> of 100</small></>} sub={p.above50 == null ? "not read today" : "stocks, today"} />
        <Tile el="TC-T-CLIMB" tone={climbs.length ? "teal" : "ink"} label="Starting to climb" value={p.emergingCount ? <>{climbs.length}<small> of {p.emergingCount}</small></> : "0"} sub="themes busier than usual and rising in rank" />
      </div>

      <Controls c={p.ctl} />

      <div className="dc-grid">
        <Card el="TC-MOVESC" span="is-7" title={top ? `1 · ${shortName(top.name)} led ${win} (${fmtPct(top.ret, 1)}); ${withMost} of the top ${rows.length} rose with most of their stocks` : `1 · Which ${p.grainWord} moved?`}
          sub={<span data-el="TC-MOVES-BASIS">Top {rows.length} {p.grainWord} with 5+ stocks, ranked by {p.rankWord}</span>}>
          <Moves rows={rows} period={p.period} median={median} moodOf={moodOf} onOpen={p.onOpen} />
        </Card>

        <Card el="TC-MARKETC" span="is-5" title={`2 · Whole market: ${p.advances} stocks rose and ${p.declines} fell today`} sub="Every stock on the wider NSE list, then every group">
          <Market p={p} rose={rose} of={of} qc={qc} dots={dots.length} win={win} />
        </Card>

        <Card el="TC-SCATTERC" span="is-12" title={dots.length && bigQ ? `3 · ${bigQ[0] === "broad rise" ? "Broad" : bigQ[0] === "broad fall" ? "Broad fall" : "Narrow"}: ${bigQ[1]} of ${dots.length} ${p.grainWord} ${QUAD.find((x) => x[0] === bigQ[0])![1]} ${win}` : "3 · Broad or narrow?"}
          sub={<span data-el="TC-SCATTER-SUB">One dot per {one} with 5+ stocks · right = it rose {win} ({retWord}) · up = more of its stocks rose · broad = half or more of its stocks moved with it · dot size = stocks in it</span>}>
          <Scatter dots={dots} period={p.period} hero={rows.map((r) => r.name)} grainWord={p.grainWord} onOpen={p.onOpen} />
        </Card>

        <Card el="TC-CLIMBC" span="is-12" title={climbs.length ? `4 · ${climbs.length} of ${p.emergingCount} themes are busier than usual and climbing the ranks${mostClimb ? `; ${shortName(mostClimb.name)} climbed most (${mostClimb.climb} places, 3 months to 1 week)` : ""}` : "4 · Which themes are starting to climb?"}
          sub={<span data-el="TC-CLIMB-BASIS" title={`Emerging themes: climbing the ranks (3 months → 1 week, ranked by the top 3 stocks' return) and busier than usual (20%+ of stocks in a volume surge, or 2+ surging with strong closes at least matching weak ones). Not tested against past results yet. Industries new to the 5-session top 5: ${p.firstRotation.length ? p.firstRotation.join(", ") : "none"}.`}>{climbs.length ? `${climbs.length} of ${p.emergingCount} · ` : ""}ranked by share in a volume surge · each line = rank by the top 3 stocks' return, of {p.totalThemes} themes, #1 = best</span>}>
          <Climb rows={climbs} total={p.totalThemes} firstRotation={p.firstRotation} incomplete={p.incomplete.includes("lead") || p.incomplete.includes("surgeShare")} onOpen={p.onOpenTheme} onStock={p.onStock} />
        </Card>

        <Card el="TC-MORE" span="is-12" title="Explain this screen" sub="What each word means and every list behind the page, in full">
          <p className="coherence-explainer tc-explain" data-explains="today" data-el="TC-EXPLAIN">{p.explain}</p>
          {p.drawers}
        </Card>
      </div>
      <p className="dc-foot" title="Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.">Analytics, not advice</p>
    </main>
  );
}

/* ---------- controls: window, grain, filter, more filters, scope line ---------- */
function Controls({ c }: { c: TodayControls }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="tc-ctrl" data-el="TC-CTRL">
      <span title="1D = today; 5D = last 5 sessions; 1M = last month"><Seg label="Window" value={c.period} set={c.setPeriod} options={PERIODS.map((x) => [x, x] as [Period, string])} /></span>
      <Seg label="Group by" value={c.grain} set={c.setGrain} options={[["theme", "Themes"], ["industry", "Industries"]]} />
      <input className="tc-input" placeholder="filter theme or stock" aria-label="Filter groups or stocks" value={c.q} onChange={(e) => c.setQ(e.target.value)} />
      <span className="tc-morewrap">
        <button type="button" className="tc-btn" aria-expanded={open} onClick={() => setOpen(!open)} data-el="TC-MOREBTN">More filters {open ? "▴" : "▾"}</button>
        {open && <div className="tc-pop" role="dialog" aria-label="More filters" data-el="TC-POP">
          <label>Order by <select aria-label="Sort order" value={c.sort} onChange={(e) => c.setSort(e.target.value)}>
            {c.sorts.map(([k, l]) => <option key={k} value={k}>{l}{k === "rising" ? ` (${c.risingCount})` : ""}</option>)}</select></label>
          <label title="Show only groups with at least one stock surging today (unusual activity 5.0 or more)"><input type="checkbox" checked={c.surgeOnly} onChange={(e) => c.setSurgeOnly(e.target.checked)} /> Surging only (activity 5.0+, today)</label>
          <label title="Groups with an edge or narrow theme verdict, or a member stock marked edge. It does not mean the member passed stock selection; check the stock card."><input type="checkbox" checked={c.edgeOnly} disabled={!c.edgeReady} onChange={(e) => c.setEdgeOnly(e.target.checked)} /> Edge engine only</label>
          <p className="tc-pop-k">Marks in the full list: EP = big news-driven jump (EP·E: results within 10 sessions) · IPO = listed within 60 sessions · E = results within 10 sessions · square = another setup is present · dot = trades under ₹50 lakh a day</p>
        </div>}
      </span>
      <span className="tc-scope" data-el="TC-SCOPE" title={c.scopeHover}>{c.scope}</span>
    </div>
  );
}

/* ---------- 1 · themes that moved: diverging return bar, one segment per member stock, last 20 sessions ---------- */
function Moves({ rows, period, median, moodOf, onOpen }: { rows: MoveRow[]; period: Period; median: boolean; moodOf: (d: string) => Mood | null; onOpen: (n: string, rank?: number) => void }) {
  if (!rows.length) return <p className="dc-empty">No group matches.</p>;
  const win = windowPhrase(period), retWord = median ? "median return (money-weighted not written yet)" : "weighted by money traded";
  const rets = rows.map((r) => r.ret ?? 0), lo = Math.min(0, ...rets), hi = Math.max(0, ...rets), rng = hi - lo || 1, X = (v: number) => ((v - lo) / rng) * 100;
  const span = Math.max(0.5, Math.min(5, Math.max(0, ...rows.flatMap((r) => r.days.map((d) => Math.abs(d.v ?? 0))))));
  const W = 140, H = 30, mid = H / 2;
  return (
    <div className="tc-moves" data-el="TC-MOVES" data-span={span.toFixed(1)}>
      <div className="tc-mrow tc-mrow-h" aria-hidden="true">
        <span />
        <span>move {win}</span>
        <span>its stocks {win}, one segment each</span>
        <span className="tc-mh-days">
          <svg viewBox={`0 0 ${W} 6`} width="100%" height={6} preserveAspectRatio="none" data-el="TC-MOODROW">{rows[0]!.days.map((d, j) => { const m = moodOf(d.d), bw = W / Math.max(1, rows[0]!.days.length), last = j === rows[0]!.days.length - 1; return <rect key={d.d} x={j * bw} y={0} width={bw - 1} height={6} className={`tc-m is-${m ?? "none"}`} data-mood={m ?? ""}><title>{`${d.d}: ${m ?? "mood not recorded"}${last ? " (today: small and mid caps)" : " (large caps)"}`}</title></rect>; })}</svg>
          last 20 sessions, mood above
        </span>
      </div>
      {rows.map((r, i) => {
        const reason = reasonLabel(r.up, r.n, i + 1, win), st = stateOf(r.state), bw = W / Math.max(1, r.days.length);
        return (
          <div key={r.name} className={`tc-mrow${r.small ? " is-small" : ""}`} data-theme={r.name} data-rank={i + 1} data-ret={r.ret ?? ""} data-up={r.up} data-n={r.n} data-count={r.count} data-small={r.small ? "1" : ""} data-reason={reason ?? ""}
            title={`#${i + 1} ${r.name}: ${fmtPct(r.ret, 2)} ${retWord} ${win}; ${shareWords(r.up, r.n, period)}; ${r.count} stocks; older 1-month label: ${st.word} (${st.plain}). Click to open.`}>
            <span className="tc-mn"><button type="button" className="tn-sym tc-theme" data-theme-btn={r.name} onClick={() => onOpen(r.name, i + 1)}>{shortName(r.name)}</button><em>{r.count} stocks</em></span>
            <span className="tc-ret">
              <span className="tc-ret-t"><i className="tc-zero" style={{ left: `${X(0)}%` }} /><i className={`tc-ret-b ${(r.ret ?? 0) >= 0 ? "is-up" : "is-dn"}`} style={{ left: `${Math.min(X(0), X(r.ret ?? 0))}%`, width: `${Math.abs(X(r.ret ?? 0) - X(0))}%` }} /></span>
              <b className={(r.ret ?? 0) >= 0 ? "is-up" : "is-dn"}>{`${fmtPct(r.ret, 1)} ${PERIOD_WORDS[period]}`}</b>
            </span>
            <span className="tc-share" data-el="TC-SHARE" title={reason ?? shareWords(r.up, r.n, period)}>
              <span className="tc-cells">{r.cells.map((c) => <i key={c.s} data-s={c.s} className={`${c.v == null ? "is-na" : c.v > 0 ? "is-up" : c.v < 0 ? "is-dn" : "is-flat"}${c.big ? " is-big" : ""}${r.small ? " is-few" : ""}`} title={`${c.s} ${fmtPct(c.v, 1)}${c.big ? " · big buyers present" : ""}`} />)}</span>
              <em className={reason ? "is-dn" : ""}>{reason ? "only " : ""}{r.up} of {r.n} up{r.small ? " · under 5 stocks" : ""}</em>
            </span>
            <svg className="tc-days" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} preserveAspectRatio="none" role="img" aria-label={`${r.name}: 20 sessions of daily moves, today last`}>
              <line x1={0} x2={W} y1={mid} y2={mid} className="tc-axis" />
              {r.days.map((d, j) => { const v = Math.max(-span, Math.min(span, d.v ?? 0)), h = (Math.abs(v) / span) * (mid - 1), today = j === r.days.length - 1;
                return <rect key={d.d} data-bar="1" data-today={today ? "1" : undefined} className={`tc-b ${v >= 0 ? "is-up" : "is-dn"}${today ? " is-today" : ""}`} x={j * bw + bw * 0.14} y={v >= 0 ? mid - h : mid} width={bw * 0.72} height={Math.max(0.8, h)}><title>{`${d.d}: ${d.v == null ? "no data" : fmtPct(d.v, 2)}${today ? " (today)" : ""}`}</title></rect>; })}
            </svg>
          </div>);
      })}
      <p className="dc-legend tc-key"><span><i className="is-teal" />rose</span><span><i className="is-amber" />fell</span><span><i className="is-grey" />flat or not traded</span><span><i className="tc-k-big" />big buyers present</span><span>last bar = today, outlined · same scale on every row, ±{span.toFixed(1)}% a day</span></p>
    </div>
  );
}

/* ---------- 2 · whole market: stocks rose vs fell, groups rose vs fell, groups broad vs narrow, the 50-day scale ---------- */
function Market({ p, rose, of, qc, dots, win }: { p: TodayCleanProps; rose: number; of: number; qc: Record<string, number>; dots: number; win: string }) {
  const tot = p.advances + p.declines, a = tot ? (100 * p.advances) / tot : 50, gr = of ? (100 * rose) / of : 0;
  const pct = p.above50;
  return (
    <div className="tc-mkt">
      <div className="tc-stack" data-el="TC-BREADTH" data-adv={p.advances} data-dec={p.declines} title={`${p.advances} stocks rose and ${p.declines} fell today (wider NSE list). Nifty 500 ${fmtPct(p.n500, 2)} today. Open trades from the trade journal.`}>
        <h3 className="tc-h3">Stocks, today</h3>
        <span className="tc-sbar"><i className="is-up" style={{ width: `${a}%` }} /><i className="is-dn" style={{ width: `${100 - a}%` }} /></span>
        <span className="tc-sl"><b className="is-up">{p.advances} rose</b><b className="is-dn">{p.declines} fell</b></span>
      </div>
      <div className="tc-stack" data-el="TC-GROUPS" data-rose={rose} data-of={of}>
        <h3 className="tc-h3">{cap1(p.grainWord)} with 5+ stocks, {win}</h3>
        <span className="tc-sbar"><i className="is-up" style={{ width: `${gr}%` }} /><i className="is-dn" style={{ width: `${100 - gr}%` }} /></span>
        <span className="tc-sl"><b className="is-up">{rose} rose</b><b className="is-dn">{of - rose} did not</b></span>
      </div>
      <div className="tc-stack" data-el="TC-QUADBAR">
        <h3 className="tc-h3">Broad or narrow, {win}</h3>
        <span className="tc-sbar">{QUAD.map(([k]) => <i key={k} className={`q-${k.replace(" ", "-")}`} style={{ width: `${dots ? (100 * qc[k]!) / dots : 0}%` }} title={`${k}: ${qc[k]} of ${dots}`} />)}</span>
        <span className="tc-sl tc-sl4">{QUAD.map(([k]) => <span key={k} className={`q-${k.replace(" ", "-")}`} data-share="label"><i />{k} {qc[k]}</span>)}</span>
      </div>
      <div className="tc-a50" data-el="TC-ABOVE50" data-pct={pct == null ? "" : Math.round(pct)} title={pct == null ? p.above50Hover : `${p.above50Hover} Market breadth word lives on MARKET.`}>
        <h3 className="tc-h3">{pct == null ? "50-day average not read" : `${Math.round(pct)} in 100 stocks above their 50-day average today`}</h3>
        {pct != null && <><span className="tc-scale"><i className="is-weak" style={{ width: "40%" }} /><i className="is-mixed" style={{ width: "20%" }} /><i className="is-strong" style={{ width: "40%" }} /><b style={{ left: `${Math.max(0, Math.min(100, pct))}%` }} /></span>
          <span className="tc-scale-l"><em style={{ left: "0%" }}>0</em><em style={{ left: "40%" }}>40 weak</em><em style={{ left: "60%" }}>60 strong</em><em style={{ left: "100%" }}>100</em></span></>}
      </div>
      <div className="tc-facts">
        <span data-el="TC-N500"><b className={(p.n500 ?? 0) >= 0 ? "is-up" : "is-dn"}>{`${fmtPct(p.n500, 1)} today`}</b>Nifty 500</span>
        <span data-el="TC-OPEN"><b>{p.openTrades}</b>open trades in your journal</span>
      </div>
    </div>
  );
}

/* ---------- 3 · broad or narrow: one dot per group, plain quadrant words, the top rows labelled ---------- */
function Scatter({ dots, period, hero, grainWord, onOpen }: { dots: Dot[]; period: Period; hero: string[]; grainWord: string; onOpen: (n: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(1200);
  if (!dots.length) return <p className="dc-empty" data-el="TC-SCATTER">No {grainWord} with 5+ stocks in this window.</p>;
  const small = W < 600, H = 340, L = 40, R = 12, T = 12, B = 26;
  const xs = dots.map((d) => Math.abs(d.x)).sort((a, b) => a - b), span = Math.max(0.5, (xs[xs.length - 1] ?? 1) * 1.04);
  const X = (v: number) => L + ((Math.max(-span, Math.min(span, v)) + span) / (2 * span)) * (W - L - R), Y = (v: number) => T + (1 - v / 100) * (H - T - B);
  const q = quadrantCounts(dots), heroSet = new Set(hero), win = windowPhrase(period);
  const placed: { x: number; y: number; w: number; name: string; full: string }[] = [];
  for (const d of dots.filter((z) => heroSet.has(z.name)).slice(0, small ? 4 : 8).sort((a, b) => Y(a.y) - Y(b.y))) {
    const name = shortName(d.name).slice(0, 22), w = name.length * 7.4 + 6;
    let x = X(d.x) + 8; if (x + w > W - R) x = X(d.x) - 8 - w;
    let y = Y(d.y) - 4;
    for (let k = 0; k < 14; k++) { const hit = placed.find((z) => Math.abs(z.y - y) < 15 && z.x < x + w && x < z.x + z.w); if (!hit) break; y = hit.y + 15; }
    placed.push({ x, y, w, name, full: d.name });
  }
  const qPos: Record<string, [number, number, "start" | "end"]> = { "broad rise": [X(0) + 8, T + 16, "start"], "narrow rise": [X(0) + 8, H - B - 8, "start"], "narrow fall": [X(0) - 8, T + 16, "end"], "broad fall": [X(0) - 8, H - B - 8, "end"] };
  return (
    <div className="tc-scatter" data-el="TC-SCATTER" ref={ref}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Return against share of stocks up, one dot per group">
        <rect x={X(0)} y={T} width={W - R - X(0)} height={Y(50) - T} className="tc-q-br" />
        <rect x={L} y={Y(50)} width={X(0) - L} height={H - B - Y(50)} className="tc-q-bf" />
        <line x1={X(0)} x2={X(0)} y1={T} y2={H - B} className="tc-axis-s" />
        <line x1={L} x2={W - R} y1={Y(50)} y2={Y(50)} className="tc-axis-s is-soft" />
        {QUAD.map(([k, words]) => { const [x, y, a] = qPos[k]!; return <text key={k} x={x} y={y} textAnchor={a} className={`tc-ql q-${k.replace(" ", "-")}${small ? " is-off" : ""}`} data-q={k} data-n={q[k]}><tspan className="tc-qn">{k} {q[k]}</tspan>{!small && <tspan className="tc-qw"> · {words}</tspan>}</text>; })}
        <text x={L - 6} y={T + 4} textAnchor="end" className="tc-tick">100%</text>
        <text x={L - 6} y={Y(50) + 4} textAnchor="end" className="tc-tick">50%</text>
        <text x={L - 6} y={H - B} textAnchor="end" className="tc-tick">0</text>
        <text x={X(-span)} y={H - 6} className="tc-tick">{fmtPct(-span, 1)}</text>
        <text x={X(0)} y={H - 6} textAnchor="middle" className="tc-tick">0 · move {win}</text>
        <text x={X(span)} y={H - 6} textAnchor="end" className="tc-tick">{fmtPct(span, 1)}</text>
        {dots.map((d) => (
          <circle key={d.name} data-dot={d.name} data-x={d.x} data-y={d.y} cx={X(d.x)} cy={Y(d.y)} r={Math.min(9, 1.8 + Math.sqrt(d.n) * 0.9)} className={`tc-dot ${d.x >= 0 ? "is-up" : "is-dn"}${heroSet.has(d.name) ? " is-hero" : ""}`} onClick={() => onOpen(d.name)}>
            <title>{`${d.name}: ${fmtPct(d.x, 2)} ${win}, ${d.y.toFixed(0)}% of ${d.n} stocks up · ${quadrant(d.x, d.y)}`}</title>
          </circle>))}
        {placed.map((d) => <text key={`l${d.full}`} x={d.x} y={d.y} className="tc-dl" role="button" tabIndex={0} data-label={d.full} data-theme-btn={d.full} onClick={() => onOpen(d.full)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(d.full); } }}>{d.name}</text>)}
      </svg>
      {small && <p className="dc-legend tc-qkey">{QUAD.map(([k, w]) => <span key={k} className={`q-${k.replace(" ", "-")}`}><i /><b>{k} {q[k]}</b>: {w}</span>)}</p>}
      <p className="dc-legend tc-key"><span><i className="is-teal" />rose {win}</span><span><i className="is-amber" />fell {win}</span><span><i className="tc-k-ring" />top {Math.min(hero.length, 8)} of card 1, labelled</span><span>click a dot to open its group</span></p>
    </div>
  );
}

/* ---------- 4 · starting to climb: small multiples of rank slope lines (3 months, 1 month, 1 week, today) ---------- */
function Climb({ rows, total, incomplete, onOpen, onStock }: { rows: ClimbRow[]; total: number; firstRotation: string[]; incomplete: boolean; onOpen: (n: string) => void; onStock: (s: string) => void }) {
  if (!rows.length) return <p className="dc-empty" data-el="TC-CLIMB">{incomplete ? "Climbing themes are not in tonight's file yet; reload after the nightly finishes." : "No theme is both busier than usual and climbing today."}</p>;
  const sc = climbScale(rows), W = 240, H = 70, X = (i: number) => 40 + (i * (W - 56)) / 3;
  return (
    <div className="tc-climb" data-el="TC-CLIMB" data-lo={sc[0]} data-hi={sc[1]}>
      <div className="tc-cgrid">
        {rows.map((r) => {
          const pts = r.ranks.map((k, i) => (k == null ? null : [X(i), rankYIn(k, sc, H - 18, 8)] as const));
          const solid = pts.slice(0, 3).filter(Boolean).map((q, i) => `${i ? "L" : "M"}${q![0].toFixed(1)},${q![1].toFixed(1)}`).join("");
          const [r3, , r5, r1] = r.ranks;
          const below = r.fellBack && r1 != null && r3 != null ? r1 - r3 : null;
          return (
            <div key={r.name} className={`tc-cpanel${r.small ? " is-small" : ""}${r.fellBack ? " is-back" : ""}`} data-climb={r.name} data-n={r.count} data-ranks={r.ranks.map((k) => k ?? "").join(",")} data-climbn={r.climb} data-rising={r.rising ? "1" : ""} data-fellback={r.fellBack ? "1" : ""} data-below={below ?? ""}
              data-cells={(r.cells ?? []).map((v) => v ?? "").join(",")} data-surge={r.surge ?? ""} data-busiest={r.busiest ?? ""}
              title={`${r.name}${r.small ? ` (${r.count} stocks, n too small)` : ""}: rank by return #${r.ranks.map((k) => k ?? "–").join(" → #")} of ${total} (3 months → 1 month → 1 week → today); ▲ ${r.climb} places from 3 months to 1 week${below != null ? `; today ${below} places below its 3-month rank` : r1 != null && r5 != null && r1 > r5 ? `; gave back ${r1 - r5} places today` : ""}; ${shareWords(r.up, r.n, "1D")}; ${r.surge ?? 0}% of stocks in a volume surge${r.busiest ? `; busiest ${r.busiest}` : ""}${r.rising ? "; ▲ money flowing in" : ""}. Click to open.`}>
              <div className="tc-ch">
                {r.rising && <i className="tc-in" data-el="TC-INFLOW" title="Rising inflow: rank improved from 3 months to 1 month to 1 week, climbed at least 15% of the list, today no worse than 3 months ago, at least half its stocks rose over 5 sessions, 3+ stocks.">▲ inflow</i>}
                <button type="button" className="tn-sym tc-theme" data-theme-btn={r.name} onClick={() => onOpen(r.name)}>{shortName(r.name)}</button><em>{r.count} stocks</em>
              </div>
              <div className="tc-cnum"><b className={r.fellBack || r.small ? "" : "is-up"}>▲ {r.climb}</b><span data-share="label">places, 3 months to 1 week</span>{below != null && <em className="is-dn">today ▼ {below} below its 3-month rank</em>}</div>
              <svg className="tc-slope" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} role="img" aria-label={`${r.name} rank line, 3 months to today`}>
                {pts[0] && <line x1={36} x2={W} y1={pts[0][1]} y2={pts[0][1]} className="tc-start" />}
                <path d={solid} className="tc-rl" />
                {pts[2] && pts[3] && <path d={`M${pts[2][0].toFixed(1)},${pts[2][1].toFixed(1)}L${pts[3][0].toFixed(1)},${pts[3][1].toFixed(1)}`} className="tc-rl-now" />}
                {pts.map((q, i) => q && <circle key={i} data-pt-kind={["3m", "1m", "1w", "today"][i]} cx={q[0]} cy={q[1]} r={i >= 2 ? 4 : 2.6} className={i === 3 ? `tc-rd is-now${r.fellBack ? " is-back" : ""}` : i === 2 ? "tc-rd is-end" : "tc-rd"} />)}
                {pts[0] && <text x={0} y={pts[0][1] + 4} className="tc-rk">#{r3}</text>}
                {pts[2] && <text x={pts[2][0]} y={pts[2][1] > 16 ? pts[2][1] - 8 : pts[2][1] + 17} textAnchor="middle" className="tc-rk is-b">#{r5}</text>}
                {["3 mo", "1 mo", "1 wk", "today"].map((w, i) => <text key={w} x={X(i)} y={H - 2} textAnchor="middle" className="tc-tick">{w}</text>)}
              </svg>
              <div className="tc-heat"><span className="tc-hc">{(r.cells ?? Array.from({ length: 10 }, () => null)).map((v, i, a) => { const back = a.length - 1 - i; return <i key={i} className={`${v == null || r.small ? "is-na" : ""}${i === a.length - 1 ? " is-today" : ""}`} style={v == null || r.small ? undefined : { opacity: 0.15 + 0.85 * (v / 100) }} title={`${back === 0 ? "today" : `${back} ${back === 1 ? "session" : "sessions"} ago`}: ${v == null ? "no breadth recorded this session" : `${v}% of stocks up`}`} />; })}</span><span data-share="label">share of its stocks up, last 10 sessions</span></div>
              <div className="tc-surge"><span className="tc-sg-t"><i style={{ width: `${Math.max(0, Math.min(100, r.surge ?? 0))}%` }} /></span><span><b>{r.surge ?? 0}%</b> <span data-share="label">of its stocks in a volume surge today</span>{r.busiest ? <> · busiest <button type="button" className="tn-sym" data-sym={r.busiest} onClick={() => onStock(r.busiest!)}>{r.busiest}</button></> : null}</span></div>
            </div>);
        })}
      </div>
      <p className="dc-legend tc-key"><span><i className="tc-k-dot" />3 months, 1 month</span><span><i className="tc-k-end" />1 week (end of the climb count)</span><span><i className="tc-k-now" />today</span><span><i className="tc-k-back" />today below its 3-month rank</span><span>grey = under 5 stocks · one rank scale for every panel, higher = better</span></p>
    </div>
  );
}
