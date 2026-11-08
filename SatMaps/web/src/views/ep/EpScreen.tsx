/* EP tab: episodic pivots found from price + volume (chartforge rule, web/tools/build_ep.py -> /data/ep.json, /data/ep_series/<SYM>.json).
   Every tile names stocks. Price: Plot Deepvue OHLC bars. Learn: diagram-design flowchart + state diagram, full drift study. */
import { useDecisionRows, k1Hover, callWordFor } from "@/lib/chips";
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent } from "react";
import { NP } from "@/lib/echart";
import { PlotBox, ohlcMarks, volPlot, Strip, Bullet, Head, md, pct, type Series } from "../today/edge/EdgeDrawer";
import { candlestickEl } from "@/components/lieflat/F17Candlestick";
import { cpPlot, CpBadge, CP_HELP } from "@/lib/constructive";
import { EpRuleFlow, HoldStates } from "./epDiagrams";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../map/map.css";
import "../ipo/ipo.css";
import "./ep.css";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { ChartNote, PiNote, SpecialistNote, epLine } from "../setups/advisor";
import { useSetups, SelectionSummary } from "../setups/focus";
import { Masthead } from "@/components/nav/MastNav";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { takeLabIntent } from "@/lib/labIntent";
import { Tv } from "@/theme/theme";
import { ChartCard } from "@/components/lieflat/core";
import { G4DotWaffle, WAFFLE_FILL, type WaffleSeg } from "@/components/lieflat/G4DotWaffle";
import { OutcomeHorizonLadder } from "@/components/outcomes/OutcomeHorizonLadder";
import { adaptEPLadder, type EPLadderSource } from "@/components/outcomes/epLadderAdapter";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at } from "@/lib/polyEngine";

type Fwd = Record<string, number | null>;
export interface EpEvent { s: string; d: string; type: "EP" | "Thrust" | "Unknown"; shape: "Gap" | "Burst"; tag: string | null; q: string | null; gap: number; move: number; rvol: number; cl: number; adr: number | null;
  o: number; h: number; l: number; c: number; hold: number; turn: number; ph0: string | null; fwd: Fwd; brk: Record<string, boolean | null>; ft: boolean | null; ftHi: boolean;
  age: number; state: "Holding" | "Pulled back" | "Broken"; close: number; sma20: number | null; drift: number; adrNow: number; risk: number; riskAdr: number | null; entryAdr: number | null; delayed: boolean; actionable: boolean;
  ind: string | null; sub: string | null; sector: string | null; ph: string | null; rk: number | null; rk20: number | null; rs: number | null; cpUp: number; cpDn: number; cpN: number; cp10: number; cp20: number }
interface StudyRow { dim: string; b: string; n: number; [k: string]: number | string | null }
interface EpData { session: string; nInd: number; rules: Record<string, number | string>; counts: Record<string, any>; study: { all: StudyRow; rows: StudyRow[]; sessions: number; from_: string; to: string; ladder: EPLadderSource }; recent: EpEvent[] }

const ARTBOARD = 1600;
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: { stopPropagation: () => void }) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
function useZoom() { const c = () => ({ z: 1, h: window.innerHeight }); const [s, set] = useState(c); useEffect(() => { const f = () => set(c()); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []); return s; }
const ST_CLS: Record<string, string> = { Holding: "is-hold", "Pulled back": "is-pb", Broken: "is-brk" };
const TYPE_WORD: Record<string, string> = { EP: "EP · news", Thrust: "THRUST · no news", Unknown: "no news data" };
const TYPE_PLAIN: Record<string, string> = { EP: "on news (results or an order)", Thrust: "without news", Unknown: "(news not checked)" };
const dm = (d: string) => `${d.slice(8)}/${d.slice(5, 7)}`;
const ST_WORD: Record<string, string> = { Holding: "HOLDING", "Pulled back": "PULLED BACK", Broken: "GAVE IT BACK" };
const ST_TIP: Record<string, string> = { Holding: "Holding most of the jump: above the 70% line of the jump day and above the 20-day average.", "Pulled back": "Gave back some, still above the jump-day low: under the 70% line, above the event low.", Broken: "Gave it all back: closed under the jump-day low." };
export function StateStamp({ s }: { s: string }) { return <span className={"ep-st " + (ST_CLS[s] ?? "")} title={ST_TIP[s]}>{ST_WORD[s] ?? s.toUpperCase()}</span>; }
function Name({ e, on, note }: { e: EpEvent; on: (s: string) => void; note?: string }) { return <span className="iv-name" {...act(() => on(e.s))}><b>{e.s}</b>{note && <em>{note}</em>}</span>; }
/* Hold bar: today's close against the jump day. Left end = jump-day low (the stop), right end = jump-day high, dashed = 70% line. */
export function HoldBar({ e }: { e: EpEvent }) {
  const lo = Math.min(e.l, e.close), hi = Math.max(e.h, e.close), sc = (v: number) => 2 + ((v - lo) / (hi - lo || 1)) * 66, cx = sc(e.close);
  return <svg width="72" height="14" viewBox="0 0 72 14" role="img" aria-label={`Today's close against the jump day: ${e.state}`}><title>{`Today's close ${e.close.toFixed(1)} against the jump day: low ${e.l.toFixed(1)} (the stop), 70% line ${e.hold.toFixed(1)}, high ${e.h.toFixed(1)}. ${e.state}: ${e.state === "Holding" ? "solid blue dot" : e.state === "Pulled back" ? "hollow dot" : "cross"}`}</title>
    <rect x={sc(e.l)} y="4" width={Math.max(2, sc(e.h) - sc(e.l))} height="6" fill={Tv.g2} stroke={NP.ink} strokeWidth=".8" /><line x1={sc(e.hold)} x2={sc(e.hold)} y1="2" y2="12" stroke={Tv.g4} strokeDasharray="2 2" />
    {e.state === "Broken" ? <path d={`M${cx - 3.5},3.5 L${cx + 3.5},10.5 M${cx + 3.5},3.5 L${cx - 3.5},10.5`} stroke={NP.ink} strokeWidth="2" /> : <circle cx={cx} cy="7" r="4" fill={e.state === "Holding" ? Tv.signal : "var(--card)"} stroke={NP.ink} strokeWidth="1.2" />}</svg>;
}
/* close-in-range bar: where the event day closed inside its range (1 = the high) */
function ClBar({ v }: { v: number }) { return <svg width="44" height="12" viewBox="0 0 44 12" aria-label={`closed at ${Math.round(v * 100)}% of the day range`}><rect x="1" y="3" width="42" height="6" fill={Tv.g2} stroke={NP.ink} strokeWidth=".8" /><rect x="1" y="3" width={42 * 0.55} height="6" fill="none" stroke={Tv.g4} strokeDasharray="2 2" /><line x1={1 + 42 * v} x2={1 + 42 * v} y1="0" y2="12" stroke={v >= 0.55 ? NP.ink : NP.down} strokeWidth="2.5" /></svg>; }
const sv = (r: StudyRow | undefined, k: string) => (r ? (r[k] as number | null) : null);
const sp = (v: number | null) => (v == null ? "-" : `${v > 0 ? "+" : ""}${v.toFixed(1)}%`);

export function EpScreen({ onNav }: { onNav: (t: string) => void }) {
  const DR = useDecisionRows();
  const [D, setD] = useState<EpData | null>(null); const [err, setErr] = useState<string | null>(null);
  const shared = useSetups();
  const marketState = usePeDoc<unknown>("market_state.json");
  const routerValue = at(marketState.doc, "router", "state", "value");
  const currentRouterState = typeof routerValue === "string" ? routerValue : null;
  const [typ, setTyp] = useState<"all" | "EP" | "Thrust">("all"); const [stF, setStF] = useState<"all" | "Holding" | "Pulled back" | "Broken">("all");
  const [epTable, setEpTable] = useState(() => takeLabIntent("ep-table")); const [onlyAct, setOnlyAct] = useState(false); const [grpOnly, setGrpOnly] = useState(false); const [sort, setSort] = useState<"new" | "gap" | "vol">("new"); const [q, setQ] = useState("");
  const [sel, setSel] = useState<string | null>(null); const [learn, setLearn] = useState(false); const { z, h } = useZoom();
  useEffect(() => { fetch("/data/ep.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setD).catch((e: unknown) => setErr(String(e))); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { if (sel) setSel(null); else setLearn(false); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [sel]);
  const list = useMemo(() => {
    if (!D) return []; const n = q.trim().toUpperCase();
    const L = D.recent.filter((e) => (typ === "all" || e.type === typ) && (stF === "all" || e.state === stF) && (!onlyAct || e.actionable) && (!grpOnly || (e.state !== "Broken" && e.rk != null && e.rk <= 20)) && (!n || e.s.includes(n)));
    const key = (e: EpEvent) => (sort === "gap" ? -e.move : sort === "vol" ? -e.rvol : e.age);
    return [...L].sort((a, b) => key(a) - key(b));
  }, [D, typ, stF, onlyAct, grpOnly, q, sort]);
  if (err) return <div className="sm-root"><div className="sm-empty">EP data did not load ({err}). Run web/tools/build_ep.py.</div></div>;
  if (!D) return <div className="sm-root"><div className="sm-empty" aria-busy="true">Loading EPs.</div></div>;
  const R = D.recent, C = D.counts, item = sel ? R.find((e) => e.s === sel) ?? null : null;
  const rootStyle = { minHeight: h, maxWidth: ARTBOARD, width: "100%", margin: "0 auto" } as CSSProperties;
  const actn = R.filter((e) => e.actionable).sort((a, b) => (a.riskAdr ?? 9) - (b.riskAdr ?? 9));
  const topG = R.filter((e) => e.state !== "Broken" && e.rk != null && e.rk <= 20).sort((a, b) => a.rk! - b.rk! || a.age - b.age);
  const day2 = R.filter((e) => e.age >= 1 && e.age <= 10).sort((a, b) => a.age - b.age);
  const row = (dim: string, b: string) => D.study.rows.find((r) => r.dim.startsWith(dim) && r.b === b);
  const gapR = row("Shape", "Gap"), burR = row("Shape", "Burst"), ft1 = row("Second day", "Followed through"), ft0 = row("Second day", "No follow-through");
  const nHold = C.recentStates?.Holding ?? 0, nPb = C.recentStates?.["Pulled back"] ?? 0, nBrk = C.recentStates?.Broken ?? 0;
  const sample = (st: string) => R.find((e) => e.state === st)?.s;
  const gapMed = sv(gapR, "med20"), burMed = sv(burR, "med20");
  const readyN = R.filter((e) => shared?.stocks[e.s]?.selection?.status === "READY" && shared?.stocks[e.s]?.selection?.eligible).length;
  return (
    <div className="sm-root ip-root ep-root" style={rootStyle}>
      <Masthead current="ep" onNav={onNav} />
      <HonestyLine screen="ep" what="stocks that jumped on results" doText="watch the ones that hold" />
      <section className="ep-hero" aria-label="Stocks that jumped on news, in plain words">
        <div className="ep-hsay">
          <h2 className="ep-h2">{R.length} stocks jumped sharply in the last 60 days.</h2>
          <p className="ep-say">{nHold} still hold the jump, {nPb} pulled back. Study: 38 in 100 give it all back within a month; last 60 sessions: {nBrk} of {R.length}. <b>Watch the ones still holding.</b></p>
          <div className="ep-confirm" style={{ marginBottom: 6, fontSize: "12px", color: "var(--ink-muted)" }}>Did the next day confirm? <b>{day2.filter((e) => e.ft).length} of {day2.length} did.</b></div>
          <ChartCard id="G4" flush className="ep-wf" title={`${nHold} still hold the jump, ${nBrk} gave it all back`} sub="one dot = one stock · click a dot for its panel, click a row to filter the list" src="Dot waffle · EP scan · last 60 sessions">
            <G4DotWaffle cols={22} cell={14} legendW={250} segs={([["Holding", nHold, WAFFLE_FILL.hero, "Holding"], ["Pulled back", nPb, WAFFLE_FILL.ink, "Pulled back"], ["Broken", nBrk, WAFFLE_FILL.light, "Gave it back"]] as const).map(([st, n, fill, word]): WaffleSeg => ({
              key: st, label: word, fill, sub: sample(st) ? `e.g. ${sample(st)}` : "none", title: `${ST_TIP[st]} Click to show only these (${n}).`, active: stF === st, onLegend: () => setStF(stF === st ? "all" : st),
              dots: R.filter((e) => e.state === st).map((e) => ({ key: e.s + e.d, title: `${e.s}: jumped ${pct(e.move, 0)} on ${dm(e.d)}, ${ST_WORD[e.state]}`, onClick: () => setSel(e.s) })) }))} />
          </ChartCard>
        </div>
        <div className="ep-evid">
          <div className="ep-evl">Legacy pooled study context · 20 days · mixed router history <EvidenceBadge id="ep" /></div>
          <p>In the legacy pooled table, the 20-day median was <b className={(gapMed ?? 0) >= 0 ? "up" : "down"}>{sp(gapMed)}</b> after a gap and <b className={(burMed ?? 0) >= 0 ? "up" : "down"}>{sp(burMed)}</b> after a no-gap burst. These pooled figures do not answer the selected router-state view above.</p>
          <details className="ep-more" open={epTable} onToggle={(ev) => setEpTable((ev.currentTarget as HTMLDetailsElement).open)}><summary title={`Legacy pooled outcomes: ${D.study.all.n} price-pattern observations over ${D.study.sessions} sessions`}>the full legacy table</summary><p className="ep-head">Legacy pooled 20-day median: after a <b>gap</b> event it was <b className={(sv(gapR, "med20") ?? 0) >= 0 ? "up" : "down"}>{sp(sv(gapR, "med20"))}</b> (n {sv(gapR, "n20")}); after a no-gap <b>burst</b> it was <b className={(sv(burR, "med20") ?? 0) >= 0 ? "up" : "down"}>{sp(sv(burR, "med20"))}</b> (n {sv(burR, "n20")}). Router-history strata are not applied to these legacy figures.</p>
              <table className="ep-tbl"><thead><tr><th></th><th>n</th><th>5d</th><th>20d</th><th>60d</th><th>up at 20d</th><th>broken by 20d</th></tr></thead>
                <tbody>{D.study.rows.filter((r) => !r.dim.startsWith("Second") && !r.dim.startsWith("Volume")).map((r, i) => (
                  <tr key={i}><td><em>{String(r.dim).split(" (")[0]!.replace("Gap at the open", "Gap").replace("Group phase on the day", "Phase")}</em> {String(r.b).toLowerCase()}</td><td>{r.n}</td>
                    {["med5", "med20", "med60"].map((k) => <td key={k} className={(sv(r, k) ?? 0) >= 0 ? "up" : "down"}>{sp(sv(r, k))}</td>)}<td>{sv(r, "win20") ?? "-"}%</td><td>{sv(r, "brk20") ?? "-"}%</td></tr>))}</tbody></table>
              <p className="ip-tv"><span>News rows cover Apr 2026 on only (feed start). Full table with volume buckets in Learn.</span></p></details>
          <div className="ep-chips">
            <button type="button" className={"ep-chip" + (onlyAct ? " is-on" : "")} aria-pressed={onlyAct} onClick={() => setOnlyAct(!onlyAct)} title={`Can still be bought: within 1 average daily range of the jump-day close, or a delayed jump holding. ${readyN} also pass the shared stock check. ${C.delayed} are delayed jumps. ${C.topGroup} are in a top-20 group. Click to show only these.`}>Worth watching: <b>{C.actionable}</b></button>
            <button type="button" className={"ep-chip" + (grpOnly ? " is-on" : "")} aria-pressed={grpOnly} onClick={() => setGrpOnly(!grpOnly)} title={`Not gave-it-back, and in a group ranked top 20 of ${D.nInd}. Click to show only these.`}>In the strongest groups: <b>{topG.length}</b></button>
          </div>
        </div>
      </section>
      <section className="ep-ladder-row" aria-label="EP outcome horizons">
        <div className="mk-panel mk-wide" data-lf="OUTCOME-HORIZONS">
          <OutcomeHorizonLadder ladder={adaptEPLadder(D.study.ladder)} currentRouterState={currentRouterState} />
          <div className="lf-src">EP outcome ladder · observed price-pattern outcomes</div>
        </div>
      </section>
      <div className="sm-toolbar mp-toolbar ip-toolbar">
        <div className="sm-seg" role="group" aria-label="Type">{([["all", "All jumps"], ["EP", "Jumped on news"], ["Thrust", "Jumped without news"]] as const).map(([k, t]) => <span key={k} className={k === typ ? "is-selected" : ""} aria-pressed={k === typ} {...act(() => setTyp(k))}>{t}</span>)}</div>
        <div className="sm-seg" role="group" aria-label="Hold state">{(["all", "Holding", "Pulled back", "Broken"] as const).map((k) => <span key={k} className={k === stF ? "is-selected" : ""} aria-pressed={k === stF} {...act(() => setStF(k))}>{k === "all" ? "Any state" : ST_WORD[k]!.charAt(0) + ST_WORD[k]!.slice(1).toLowerCase()}</span>)}</div>
        <div className="sm-seg" role="group" aria-label="Actionable only"><span className={onlyAct ? "is-selected" : ""} aria-pressed={onlyAct} {...act(() => setOnlyAct(!onlyAct))}>Worth watching only</span></div>
        <select className="sm-select" aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value as "new")}><option value="new">newest first</option><option value="gap">biggest jump</option><option value="vol">most volume</option></select>
        <input className="sm-input" placeholder="find stock" aria-label="Find a stock" style={{ width: 120 }} value={q} onChange={(e) => setQ(e.target.value)} />
        <span className="ip-learn" {...act(() => setLearn(true))}>LEARN ▸ how a jump is found, the hold rule</span>
      </div>
      <div className="ip-main ep-main">
        <div className="ip-list ep-list" aria-label="Recent EPs">
          <div className="ip-lh"><span>jumpers · last 60 sessions</span><span title="Bar: today's close against the jump day. Left end = jump-day low (the stop). Right end = jump-day high. Dashed = 70% line.">bar = vs jump day</span></div>
          {list.map((e) => (
            <div key={e.s + e.d} className={"ep-row" + (sel === e.s ? " is-sel" : "")} {...act(() => setSel(e.s))} title={`${e.s}: ${TYPE_WORD[e.type]}${e.tag ? ` (${e.tag})` : ""}, ${e.state}${k1Hover(DR, e.s, "EARNINGS_REACTION")}`}>
              <StateStamp s={e.state} />
              <div className="ep-line"><b>{e.s}</b>{(() => { const cw = callWordFor(DR, e.s, "EARNINGS_REACTION"); return cw ? <span className="ep-cw" title="Call word from decisions.json (EARNINGS_REACTION lane)">{cw}</span> : null; })()}{e.actionable && <i className="ep-act" title="Worth watching: can still be bought">●</i>} jumped <b className="ep-mv">{pct(e.move, 0)}</b> on {dm(e.d)}, {e.rvol.toFixed(0)}× volume </div>
              <HoldBar e={e} />
            </div>))}
          {!list.length && <div className="sm-empty">No EPs match. Clear the filters.</div>}
        </div>
        <div className="iv-grid ep-grid">
          <div className="iv-col">
            <div className="ip-tile ep-tile ep-actn"><h4 title="Within 1 average daily range of the jump-day close, or a delayed jump that is holding. Lowest risk first.">Worth watching: can still be bought</h4>
              <div className="iv-rows">{actn.map((e, i) => (
                <div key={e.s} className="iv-row ep-arow" {...act(() => setSel(e.s))}>
                  <span className="iv-rank">{i + 1}</span><StateStamp s={e.state} /><span className="iv-sym"><b>{e.s}</b></span>
                  <span>{e.delayed ? <b className="ep-delay">delayed, day {e.age}</b> : <>{sp(e.drift)} <em>since jump</em></>}</span>
                  <span title={`Risk: today's close down to the jump-day low (the stop) is ${e.risk.toFixed(0)}%, or ${e.riskAdr?.toFixed(1)} average daily ranges`}>risk <b>{e.risk.toFixed(0)}%</b></span>
                </div>))}{!actn.length && <span className="iv-none">none today</span>}</div></div>
          </div>
          <div className="iv-col">
            <details className="ip-more"><summary title="Jumps from the last 10 sessions">Did the next day confirm? {day2.filter((e) => e.ft).length} of {day2.length} did.</summary><div className="ip-tile ep-tile ep-d2"><h4>Did the next day confirm? <span>jumps from the last 10 sessions</span></h4>
              <div className="iv-chips">{day2.map((e) => <Name key={e.s} e={e} on={setSel} note={e.ft ? "✓ confirmed" : "✕ no"} />)}</div>
              <p className="ip-tv"><span>History: buying on a follow-through day 2 gave {sp(sv(ft1, "med20"))} at 20 days (n {sv(ft1, "n20")}) vs {sp(sv(ft0, "med20"))} without (n {sv(ft0, "n20")}). Day 2 is not an edge here.</span></p></div></details>
          </div>
        </div>
      </div>
      {item && (
        <div className="np-scrim" onClick={() => setSel(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={item.s} onClick={(e) => e.stopPropagation()}>
            <EpPanel e={item} onClose={() => setSel(null)} />
          </div>
        </div>)}
      {learn && <Learn D={D} onClose={() => setLearn(false)} />}
    </div>
  );
}

type EpSeries = { d: string[]; o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; ma20: (number | null)[]; ma50: (number | null)[]; cp?: number[] };
function useEpSeries(sym: string) { const [s, set] = useState<EpSeries | null | "none">(null); useEffect(() => { set(null); fetch(`/data/ep_series/${encodeURIComponent(sym)}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then(set).catch(() => set("none")); }, [sym]); return s; }
export function EpPanel({ e, onClose }: { e: EpEvent; onClose: () => void }) {
  const shared = useSetups();
  const S = useEpSeries(e.s);
  const checks: [string, boolean, string][] = [
    [e.shape === "Gap" ? "Gap up" : "Big move", e.shape === "Gap" ? e.gap >= 6 : e.move >= 10, e.shape === "Gap" ? `gap ${pct(e.gap)}, day ${pct(e.move)}` : `day ${pct(e.move)}, no gap`],
    ["Heavy volume", e.rvol >= 2.5, `${e.rvol}× normal`], ["Strong close", e.cl >= 0.55, `closed at ${Math.round(e.cl * 100)}% of the range`],
    ["Above the 70% line", e.close >= e.hold, `₹${e.close} vs ₹${e.hold}`], ["Above 20-day avg", e.sma20 != null && e.close >= e.sma20, e.sma20 ? `₹${e.close} vs ₹${e.sma20}` : "-"]];
  const viz = [<Bullet v={e.shape === "Gap" ? e.gap : e.move} lo={0} hi={30} okLo={e.shape === "Gap" ? 6 : 10} okHi={30} label={e.shape === "Gap" ? "≥6%" : "≥10%"} />, <Bullet v={Math.min(e.rvol, 20)} lo={0} hi={20} okLo={2.5} okHi={20} label="≥2.5×" />,
    <Bullet v={e.cl * 100} lo={0} hi={100} okLo={55} okHi={100} label="≥55%" />, <Bullet v={((e.close - e.l) / Math.max(0.01, e.h - e.l)) * 100} lo={-50} hi={150} okLo={70} okHi={150} label="≥70%" />, <Bullet v={e.sma20 ? (e.close / e.sma20 - 1) * 100 : 0} lo={-15} hi={15} okLo={0} okHi={15} label="≥0" />];
  const why = ["a gap of 6%+ (or 1.5 ADR) and a day of 8%+, or a 10%+ burst from a tight week", "at least 2.5× the 50-day average volume", "close in the top 45% of the day range", "close at or above event low + 70% of the event range", "close at or above the 20-day average"];
  const hero = (w: number) => {
    const s = S as EpSeries, ser = { ...s, ma21: s.ma20 } as unknown as Series, { B, marks } = ohlcMarks(ser, 0), n = B.length, ei = s.d.indexOf(e.d);
    const lo = Math.min(...B.map((b) => b.l), e.l) * 0.97, hi = Math.max(...B.map((b) => b.h), e.h) * 1.02;
    const ticks = B.filter((_, j) => j % Math.max(10, Math.ceil(n / 8)) === 0).map((b) => b.i);
    const wrap = document.createElement("div");
    /* price pane = lieflat F17 Candlestick (hollow = up, solid = down); the jump-day range is the one Electric Blue band */
    wrap.append(candlestickEl({ bars: B.map((x) => ({ d: x.d, o: x.o, h: x.h, l: x.l, c: x.c })), width: w, height: 300, ml: 52, mr: 160, mt: 14, mb: 24, yDomain: [lo, hi], fmt: (v) => `₹${Math.round(v)}`, xTicks: ticks.map((i) => ({ i, t: md(B[i]?.d ?? "") })),
      lines: [{ key: "ma21", label: "20d", values: B.map((x) => x.ma21 ?? null), col: "var(--text-2)" }, { key: "ma50", label: "50d", values: B.map((x) => x.ma50 ?? null), dash: true, col: "var(--grey-5)" }],
      bands: [{ y0: e.l, y1: e.h, fill: "color-mix(in srgb, var(--text) 9%, transparent)", x0: ei - 0.5 }],
      rules: [{ y: e.l, label: `EVENT LOW ₹${e.l}`, style: "dash", col: "var(--text)", dy: 10 }, { y: e.hold, label: `70% LINE ₹${e.hold}`, style: "solid", col: "var(--text)", weight: 2, dy: -2 }, { y: e.h, label: `EVENT HIGH ₹${e.h}`, style: "dot", col: "var(--grey-5)", dy: -12 }],
      tag: ei >= 0 ? { i: ei, text: e.type === "EP" ? "EP" : "THRUST" } : undefined }));
    wrap.append(volPlot(ser, 0, w, 160, e.d));
    wrap.append(cpPlot(s, 0, w, 56, 160));
    return wrap;
  };
  const F: [string, string][] = [["Event day", `${e.d} · ${e.age} sessions ago`], ["Type", `${TYPE_WORD[e.type]}${e.tag ? ` · ${e.tag}` : ""}${e.q ? ` (Pulse: ${e.q})` : ""}`], ["Event range", `L ₹${e.l} · H ₹${e.h} · C ₹${e.c}`], ["Since the event", `${pct(e.drift)} · close ₹${e.close}`],
    ["Stop distance", `${e.risk}% · ${e.riskAdr ?? "-"} ADR (ADR ${e.adrNow}%)`], ["Delayed EP", e.delayed ? "yes: holding on day 3-15" : "no"], ["Second day", e.ft == null ? "-" : e.ft ? "followed through" : "no follow-through"],
    ["Group", [e.ind, e.sub].filter(Boolean).join(" › ") || "not mapped"], ["Group rank · phase", e.rk ? `#${e.rk} · ${e.ph ?? "-"}` : "-"], ["Phase on the event day", e.ph0 ?? "-"], ["RS rating", e.rs != null ? String(Math.round(e.rs)) : "-"]];
  const vtext = e.state === "Holding" ? `Holding: above the 70% line (₹${e.hold}) and the 20-day average.${e.delayed ? " A delayed EP entry is open." : ""}` : e.state === "Pulled back" ? `Pulled back: under the 70% line or the 20-day average, still above the event low ₹${e.l}.` : `Broken: closed under the event-day low ₹${e.l}. The setup is off.`;
  return (
    <div className="ed-root">
      <Head title={e.s} onClose={onClose} right={<span className="ed-px">₹{e.close} <span className={e.drift < 0 ? "down" : "up"}>{pct(e.drift, 1)} since the event</span></span>} sub={<>{e.sector ?? "sector not mapped"} · {TYPE_WORD[e.type]} on {e.d}</>} />
      <div className="ed-verdict"><StateStamp s={e.state} /><div className="ed-vtext">{vtext}</div></div>
      <SelectionSummary selection={shared?.stocks[e.s]?.selection} /><SpecialistNote kind="EP" text={epLine(e)} />
      <PiNote s={e.s} />
      <ChartNote s={e.s} />
      <Strip checks={checks} viz={viz} why={why} />
      <div className="ip-sig"><CpBadge up={e.cpUp} dn={e.cpDn} n={e.cpN} label="Since the event:" /><span className="cp-badge" title="Share of the last 20 days that were constructive (blue).">Last 20 days: <b className="cp-u">{e.cp20}%</b> constructive · last 10: <b className="cp-u">{e.cp10}%</b></span></div>
      <div className="ip-panel-body">
        <div className="ed-hero"><h3>Daily candles (hollow = up, solid = down) · blue band = event-day range, 70% line, event low (stop), 20-day average (grey) · day strip: constructive above the line, weak below</h3>
          {S === null ? <div className="ed-empty" aria-busy="true">Loading chart…</div> : S === "none" ? <div className="ed-empty">No price series.</div> : <PlotBox make={hero} deps={[e.s, S]} />}</div>
        <dl className="ip-facts">{F.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      </div>
    </div>
  );
}

function Learn({ D, onClose }: { D: EpData; onClose: () => void }) {
  const C = D.counts;
  return (
    <div className="np-scrim" onClick={onClose}>
      <div className="sm-drawer ed-drawer ip-learnd" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label="Learn: EPs" onClick={(e) => e.stopPropagation()}>
        <div className="ed-root">
          <Head title="LEARN · EPISODIC PIVOTS" sub="the rule, what happens after, and whether it pays on NSE · rules from chartforge nse-ipo-ep-strategy.pine" onClose={onClose} />
          <EpRuleFlow counts={{ ep: C.recentTypes?.EP ?? 0, thrust: C.recentTypes?.Thrust ?? 0 }} />
          <HoldStates counts={C.recentStates ?? {}} />
          <h3 className="ip-lh3">Drift study · every EP in our last {D.study.sessions} sessions ({D.study.from_} to {D.study.to}) · median return from the event close · broken = closed under the event low</h3>
          <table className="ep-tbl ep-full"><thead><tr><th>group</th><th>EPs</th><th>5 days · up</th><th>20 days · up</th><th>60 days · up</th><th>broken by 5d / 20d / 60d</th></tr></thead>
            <tbody>{[D.study.all as StudyRow & { dim?: string }, ...D.study.rows].map((r, i) => (
              <tr key={i} className={i === 0 ? "is-all" : ""}><td>{i === 0 ? <b>All</b> : <><em>{r.dim}</em> {r.b}</>}</td><td>{r.n}</td>
                {["5", "20", "60"].map((k) => <td key={k} className={(sv(r, "med" + k) ?? 0) >= 0 ? "up" : "down"}>{sp(sv(r, "med" + k))} · {sv(r, "win" + k) ?? "-"}% <em>n {sv(r, "n" + k)}</em></td>)}
                <td>{sv(r, "brk5") ?? "-"}% / {sv(r, "brk20") ?? "-"}% / {sv(r, "brk60") ?? "-"}%</td></tr>))}</tbody></table>
          <p className="iv-note">Phase on the day is recomputed from the industry's 3-month lead over the market and its 10-session change (the Map rule without the calming step). News tags exist only from {String(D.rules.newsFrom)}, so older events count as "no news data". Groups under 100 events are noisy.</p>
        </div>
      </div>
    </div>
  );
}
