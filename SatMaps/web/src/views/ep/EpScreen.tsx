/* EP tab: episodic pivots found from price + volume (chartforge rule, web/tools/build_ep.py -> /data/ep.json, /data/ep_series/<SYM>.json).
   Every tile names stocks. Price: Plot Deepvue OHLC bars. Learn: diagram-design flowchart + state diagram, full drift study. */
import { useDecisionRows, k1Hover, callWordFor } from "@/lib/chips";
import { useEffect, useMemo, useState, type KeyboardEvent } from "react";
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
import { OutcomeHorizonLadder } from "@/components/outcomes/OutcomeHorizonLadder";
import { adaptEPLadder, type EPLadderSource } from "@/components/outcomes/epLadderAdapter";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at } from "@/lib/polyEngine";
import { HoverTerm } from "@/components/HoverTerm";
import { MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { useFitRows, Band, Block, BuyBars, Holders, JumpList, Multiples, NextDay, EP_V2_EXPLAIN, type MState, type MoodCal, type ShowF, type SortF, type StF, type Strip as EpStrip, type TypF } from "./EpV2";
import { brokeShare, epVerdict, type EpLane, type Ladder } from "./epV2Data";
import "../tonight/tonight-v2.css";
import "./ep-v2.css";
import { EpClean } from "./EpClean";

type Fwd = Record<string, number | null>;
export interface EpEvent { s: string; d: string; type: "EP" | "Thrust" | "Unknown"; shape: "Gap" | "Burst"; tag: string | null; q: string | null; gap: number; move: number; rvol: number; cl: number; adr: number | null;
  o: number; h: number; l: number; c: number; hold: number; turn: number; ph0: string | null; fwd: Fwd; brk: Record<string, boolean | null>; ft: boolean | null; ftHi: boolean;
  age: number; state: "Holding" | "Pulled back" | "Broken"; close: number; sma20: number | null; drift: number; adrNow: number; risk: number; riskAdr: number | null; entryAdr: number | null; delayed: boolean; actionable: boolean;
  ind: string | null; sub: string | null; sector: string | null; ph: string | null; rk: number | null; rk20: number | null; rs: number | null; cpUp: number; cpDn: number; cpN: number; cp10: number; cp20: number }
interface StudyRow { dim: string; b: string; n: number; [k: string]: number | string | null }
export interface EpData { session: string; nInd: number; rules: Record<string, number | string>; counts: Record<string, any>; study: { all: StudyRow; rows: StudyRow[]; sessions: number; from_: string; to: string; ladder: EPLadderSource }; recent: EpEvent[] }

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: { stopPropagation: () => void }) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const ST_CLS: Record<string, string> = { Holding: "is-hold", "Pulled back": "is-pb", Broken: "is-brk" };
const TYPE_WORD: Record<string, string> = { EP: "EP · news", Thrust: "THRUST · no news", Unknown: "no news data" };
const TYPE_PLAIN: Record<string, string> = { EP: "on news (results or an order)", Thrust: "without news", Unknown: "(news not checked)" };
const dm = (d: string) => `${d.slice(8)}/${d.slice(5, 7)}`;
const ST_WORD: Record<string, string> = { Holding: "HOLDING", "Pulled back": "PULLED BACK", Broken: "GAVE IT BACK" };
const ST_TIP: Record<string, string> = { Holding: "Holding most of the jump: above the 70% line of the jump day and above the 20-day average.", "Pulled back": "Gave back some, still above the jump-day low: under the 70% line, above the event low.", Broken: "Gave it all back: closed under the jump-day low." };
export function StateStamp({ s }: { s: string }) { return <span className={"ep-st " + (ST_CLS[s] ?? "")} title={ST_TIP[s]}>{ST_WORD[s] ?? s.toUpperCase()}</span>; }
/* Hold bar: today's close against the jump day. Left end = jump-day low (the stop), right end = jump-day high, dashed = 70% line. */
export function HoldBar({ e }: { e: EpEvent }) {
  const lo = Math.min(e.l, e.close), hi = Math.max(e.h, e.close), sc = (v: number) => 2 + ((v - lo) / (hi - lo || 1)) * 66, cx = sc(e.close);
  return <svg width="72" height="14" viewBox="0 0 72 14" role="img" aria-label={`Today's close against the jump day: ${e.state}`}><title>{`Today's close ${e.close.toFixed(1)} against the jump day: low ${e.l.toFixed(1)} (the stop), 70% line ${e.hold.toFixed(1)}, high ${e.h.toFixed(1)}. ${e.state}: ${e.state === "Holding" ? "solid blue dot" : e.state === "Pulled back" ? "hollow dot" : "cross"}`}</title>
    <rect x={sc(e.l)} y="4" width={Math.max(2, sc(e.h) - sc(e.l))} height="6" fill={Tv.g2} stroke={NP.ink} strokeWidth=".8" /><line x1={sc(e.hold)} x2={sc(e.hold)} y1="2" y2="12" stroke={Tv.g4} strokeDasharray="2 2" />
    {e.state === "Broken" ? <path d={`M${cx - 3.5},3.5 L${cx + 3.5},10.5 M${cx + 3.5},3.5 L${cx - 3.5},10.5`} stroke={NP.ink} strokeWidth="2" /> : <circle cx={cx} cy="7" r="4" fill={e.state === "Holding" ? Tv.signal : "var(--card)"} stroke={NP.ink} strokeWidth="1.2" />}</svg>;
}
const sv = (r: StudyRow | undefined, k: string) => (r ? (r[k] as number | null) : null);
const sp = (v: number | null) => (v == null ? "-" : `${v > 0 ? "+" : ""}${v.toFixed(1)}%`);

export function EpScreen({ onNav }: { onNav: (t: string) => void }) {
  const DR = useDecisionRows();
  const [D, setD] = useState<EpData | null>(null); const [err, setErr] = useState<string | null>(null);
  const shared = useSetups();
  const ds = usePeDoc<EpStrip>("decision_strip.json"), cal = usePeDoc<MoodCal>("mood_calendar.json"), ms = usePeDoc<MState & { router?: { state?: { value?: string } } }>("market_state.json");
  const routerValue = at(ms.doc, "router", "state", "value");
  const currentRouterState = typeof routerValue === "string" ? routerValue : null;
  const small = useSmall();
  const [typ, setTyp] = useState<TypF>("all"); const [stF, setStF] = useState<StF>("all"); const [show, setShow] = useState<ShowF>("all");
  const [epTable, setEpTable] = useState(() => takeLabIntent("ep-table")); const [sort, setSort] = useState<SortF>("new"); const [q, setQ] = useState("");
  const [allStates, setAllStates] = useState(false); const [more, setMore] = useState<"buy" | "list" | null>(null);
  const [buyRef, buyN] = useFitRows(small, !!D); const [listRef, listN] = useFitRows(small, !!D); const [valsOpen, setValsOpen] = useState(false);
  const [sel, setSel] = useState<string | null>(null); const [learn, setLearn] = useState(false);
  useEffect(() => { fetch("/data/ep.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setD).catch((e: unknown) => setErr(String(e))); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { if (sel) setSel(null); else if (more) setMore(null); else setLearn(false); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [sel, more]);
  const list = useMemo(() => {
    if (!D) return []; const n = q.trim().toUpperCase();
    const L = D.recent.filter((e) => (typ === "all" || e.type === typ) && (stF === "all" || e.state === stF) && (show !== "act" || e.actionable) && (show !== "grp" || (e.state !== "Broken" && e.rk != null && e.rk <= 20)) && (!n || e.s.includes(n)));
    const key = (e: EpEvent) => (sort === "gap" ? -e.move : sort === "vol" ? -e.rvol : e.age);
    return [...L].sort((a, b) => key(a) - key(b));
  }, [D, typ, stF, show, q, sort]);
  if (err) return <div className="sm-root"><div className="sm-empty">EP data did not load ({err}). Run web/tools/build_ep.py.</div></div>;
  if (!D) return <div className="sm-root"><div className="sm-empty" aria-busy="true">Loading EPs.</div></div>;
  const R = D.recent, C = D.counts, item = sel ? R.find((e) => e.s === sel) ?? null : null;
  const topG = R.filter((e) => e.state !== "Broken" && e.rk != null && e.rk <= 20);
  const readyN = R.filter((e) => shared?.stocks[e.s]?.selection?.status === "READY" && shared?.stocks[e.s]?.selection?.eligible).length;
  const eff = (() => { const s = ds.doc?.state.effective_state ?? ds.doc?.state.small_mid_state; return s ? MOOD_OF_STATE[s] ?? null : null; })();
  const large = (() => { const s = ds.doc?.state.router ?? ms.doc?.router?.state?.value; return s ? MOOD_OF_STATE[s] ?? null : null; })();
  const lane = ds.doc?.lanes?.find((l) => l.id === "EP_8_12_GAP") ?? null;
  const drawersEl = (
    <div className="t2-drawers" data-el="E2-DRAWERS">
      <p className="t2-explain coherence-explainer" data-explains="ep">{EP_V2_EXPLAIN}</p>
      <div className="t2-drow">
        <details className="t2-drawer e2-drawer" data-el="E2-FULL" open={epTable} onToggle={(ev) => setEpTable((ev.currentTarget as HTMLDetailsElement).open)}><summary>Full study</summary>
          {epTable && <div className="t2-dbody e2-dbody"><FullStudy D={D} currentRouterState={ds.doc?.state.effective_state ?? currentRouterState} /></div>}</details>
        <details className="t2-drawer e2-drawer" data-el="E2-VALUES" onToggle={(ev) => setValsOpen((ev.currentTarget as HTMLDetailsElement).open)}><summary>Read all values</summary>
          {valsOpen && <div className="t2-dbody"><ReadAll D={D} lane={lane} readyN={readyN} topG={topG.length} /></div>}</details>
        <button type="button" className="t2-open" data-el="E2-LEARN" onClick={() => setLearn(true)}>Learn: how a jump is found →</button>
      </div>
    </div>
  );
  const modalsEl = (
    <div className="sm-root ip-root ep-root e2-modals">
      {item && (
        <div className="np-scrim" onClick={() => setSel(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={item.s} onClick={(e) => e.stopPropagation()}>
            <EpPanel e={item} rules={D.rules} onClose={() => setSel(null)} />
          </div>
        </div>)}
      {learn && <Learn D={D} onClose={() => setLearn(false)} />}
      {more && !item && (
        <div className="np-scrim" onClick={() => setMore(null)}>
          <div className="sm-drawer ed-drawer e2-fulllist" role="dialog" aria-modal="true" aria-label={more === "buy" ? "Every name that can still be bought" : "Every jump, last 60 sessions"} onClick={(e) => e.stopPropagation()}>
            <div className="e2 e2-fl"><p className="e2-flh"><b>{more === "buy" ? `Which can I still buy? · all ${C.actionable}` : `How is each jump doing? · ${list.length} of ${R.length}`}</b><button type="button" className="t2-open" onClick={() => setMore(null)}>close ✕</button></p>
              {more === "buy" ? <BuyBars R={R} onOpen={setSel} small={small} /> : <JumpList list={list} total={R.length} nAct={C.actionable} nGrp={topG.length} typ={typ} setTyp={setTyp} stF={stF} setStF={setStF} show={show} setShow={setShow} sort={sort} setSort={setSort} q={q} setQ={setQ} sel={sel} onOpen={setSel} callWord={(s) => callWordFor(DR, s, "EARNINGS_REACTION")} hoverExtra={(s) => k1Hover(DR, s, "EARNINGS_REACTION")} />}</div>
          </div>
        </div>)}
    </div>
  );
  /* clean look (12 Nov 2026): the same documents and the same computed rows drawn natively in the DESK's language (EpClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="ep-clean" data-look="clean">
      <div className="sm-root"><Masthead current="ep" onNav={onNav} /></div>
      <HonestyLine screen="ep" el="E-HON" what="stocks that jumped on news" doText="watch the ones that hold" files={["ep.json", "decision_strip.json", "mood_calendar.json"]} primary="ep.json" />
      <EpClean D={D} list={list} ds={ds.doc} cal={cal.doc} ms={ms.doc} marketReady={ds.ready && cal.ready && ms.ready} eff={eff} large={large} lane={lane}
        typ={typ} setTyp={setTyp} stF={stF} setStF={setStF} show={show} setShow={setShow} sort={sort} setSort={setSort} q={q} setQ={setQ} allStates={allStates} setAllStates={setAllStates} nGrp={topG.length}
        callWord={(s) => callWordFor(DR, s, "EARNINGS_REACTION")} hoverExtra={(s) => k1Hover(DR, s, "EARNINGS_REACTION")} onOpen={setSel} drawers={drawersEl} />
      {modalsEl}
    </div>);
  return (
    <div className="satmaps-app t2-root e2-root" data-screen="ep-v2">
      <div className="sm-root"><Masthead current="ep" onNav={onNav} /></div>
      <HonestyLine screen="ep" el="E-HON" what="stocks that jumped on news" doText="watch the ones that hold" files={["ep.json", "decision_strip.json", "mood_calendar.json"]} primary="ep.json" />
      <main className="t2 e2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc} small={small} ready={ds.ready && cal.ready && ms.ready} />
        <div className="e2-top">
          <Block n={1} q="Which recent jumps still hold?" el="E2-B1"><Holders R={R} all={D.study.all} lane={lane} eff={eff} large={large} onOpen={setSel} onState={(s) => setStF(stF === s ? "all" : s)} stF={stF} small={small} /></Block>
          <Block n={2} q="What usually happens after a jump?" el="E2-B2" side={<button type="button" className="t2-open" data-el="E2-ALLSTATES" aria-pressed={allStates} onClick={() => setAllStates(!allStates)}>{allStates ? "in this state only" : "all states"}</button>}>
            <Multiples ladder={D.study.ladder as unknown as Ladder} eff={eff} allStates={allStates} setAll={setAllStates} />
          </Block>
        </div>
        <div className="e2-bot">
          <Block n={3} q="Which can I still buy?" el="E2-B3" side={<span className="t2-side">{`${C.actionable} worth watching`}</span>}><BuyBars R={R} onOpen={setSel} small={small} limit={buyN} onMore={() => setMore("buy")} listRef={buyRef} /></Block>
          <Block n={4} q="How is each jump doing?" el="E2-B4"><JumpList list={list} total={R.length} nAct={C.actionable} nGrp={topG.length} typ={typ} setTyp={setTyp} stF={stF} setStF={setStF} show={show} setShow={setShow} sort={sort} setSort={setSort} q={q} setQ={setQ} sel={sel} onOpen={setSel} callWord={(s) => callWordFor(DR, s, "EARNINGS_REACTION")} hoverExtra={(s) => k1Hover(DR, s, "EARNINGS_REACTION")} limit={listN} onMore={() => setMore("list")} listRef={listRef} /></Block>
          <Block n={5} q="Did the next day confirm?" el="E2-B5"><NextDay R={R} rows={D.study.rows} onOpen={setSel} /></Block>
        </div>
        {drawersEl}
      </main>
      {modalsEl}
    </div>
  );
}

/* Full study drawer: the v1 legacy pooled box, the legacy table and the whole outcome ladder (five selects), kept whole. */
function FullStudy({ D, currentRouterState }: { D: EpData; currentRouterState: string | null }) {
  const row = (dim: string, b: string) => D.study.rows.find((r) => r.dim.startsWith(dim) && r.b === b);
  const gapR = row("Shape", "Gap"), burR = row("Shape", "Burst");
  const share = brokeShare(D.study.all as { brk20?: number; n20?: number });
  return (
    <div className="sm-root ip-root ep-root e2-legacy">
      <div className="ep-evid">
        {share && <p data-el="E2-SHARE">{`History: ${share}, ${D.study.from_} to ${D.study.to}.`}</p>}
        <div className="ep-evl">Older pooled study · 20 days · all market moods mixed <EvidenceBadge id="ep" /></div>
        <p>In the older pooled table, the 20-day median was <b className={(sv(gapR, "med20") ?? 0) >= 0 ? "up" : "down"}>{sp(sv(gapR, "med20"))}</b> after a gap (n {sv(gapR, "n20")}) and <b className={(sv(burR, "med20") ?? 0) >= 0 ? "up" : "down"}>{sp(sv(burR, "med20"))}</b> after a no-gap burst (n {sv(burR, "n20")}). These pooled figures mix every market mood; the ladder below splits them by mood. Legacy pooled outcomes: {D.study.all.n} price-pattern observations over {D.study.sessions} sessions.</p>
        <table className="ep-tbl"><thead><tr><th></th><th>n</th><th>5d</th><th>20d</th><th>60d</th><th>up at 20d</th><th>broken by 20d</th></tr></thead>
          <tbody>{D.study.rows.filter((r) => !r.dim.startsWith("Second") && !r.dim.startsWith("Volume")).map((r, i) => (
            <tr key={i}><td><em>{String(r.dim).split(" (")[0]!.replace("Gap at the open", "Gap").replace("Group phase on the day", "Phase")}</em> {String(r.b).toLowerCase()}</td><td>{r.n}</td>
              {["med5", "med20", "med60"].map((k) => <td key={k} className={(sv(r, k) ?? 0) >= 0 ? "up" : "down"}>{sp(sv(r, k))}</td>)}<td>{sv(r, "win20") ?? "-"}%</td><td>{sv(r, "brk20") ?? "-"}%</td></tr>))}</tbody></table>
        <p className="ip-tv"><span>{`News rows cover ${String(D.rules.newsFrom)} on only (feed start). Full table with volume buckets in Learn.`}</span></p>
      </div>
      <div className="mk-panel mk-wide" data-lf="OUTCOME-HORIZONS">
        <OutcomeHorizonLadder ladder={adaptEPLadder(D.study.ladder)} currentRouterState={currentRouterState} />
        <div className="lf-src">EP outcome ladder · observed price-pattern outcomes</div>
      </div>
    </div>
  );
}

/* Read all values: every count v1 printed in chips and tooltips, and the verdict for all three moods (evidence words in hovers). */
function ReadAll({ D, lane, readyN, topG }: { D: EpData; lane: EpLane | null; readyN: number; topG: number }) {
  const C = D.counts;
  return (
    <ul className="e2-values">
      <li>{`Worth watching (can still be bought: within 1 usual daily move of the jump-day close, or a delayed jump holding): ${C.actionable}. Of these, ${readyN} also pass the shared stock check.`}</li>
      <li>{`Delayed jumps (still holding on day ${D.rules.dEpMin}–${D.rules.dEpMax}): ${C.delayed}. In a top-20 group of ${D.nInd}: ${C.topGroup} (not gave-it-back: ${topG}).`}</li>
      <li>{`Jumped on news: ${C.recentTypes?.EP ?? 0} · without news: ${C.recentTypes?.Thrust ?? 0} · news checked from ${String(D.rules.newsFrom)}.`}</li>
      <li>{`Every jump in the study: ${C.events} (gap ${C.shapes?.Gap ?? 0}, burst ${C.shapes?.Burst ?? 0}); last 60 sessions: ${C.recent}, ${C.brokenShareRecent}% gave it back so far.`}</li>
      {(["sunny", "bumpy", "stormy"] as Mood[]).map((m) => { const v = epVerdict(lane, m); return <li key={m}><HoverTerm term={`Evidence ${v.evidence} · ${m}`} detail={v.number}>{`Jumps of 8–12% in ${m} markets: ${v.word}.`}</HoverTerm></li>; })}
    </ul>
  );
}

type EpSeries = { d: string[]; o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; ma20: (number | null)[]; ma50: (number | null)[]; cp?: number[] };
function useEpSeries(sym: string) { const [s, set] = useState<EpSeries | null | "none">(null); useEffect(() => { set(null); fetch(`/data/ep_series/${encodeURIComponent(sym)}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then(set).catch(() => set("none")); }, [sym]); return s; }
export function EpPanel({ e, onClose, rules }: { e: EpEvent; onClose: () => void; rules?: Record<string, number | string> }) {
  const shared = useSetups();
  const S = useEpSeries(e.s);
  /* coherence C-17/C-18: the first check reads the same floors build_ep.py uses (ep.json rules), gap AND day move, each with its ADR alternative */
  const rn = (k: string, d: number) => (typeof rules?.[k] === "number" ? (rules[k] as number) : d), adr = e.adr ?? null;
  const gapMin = rn("gapMin", 6), moveMin = rn("moveMin", 8), burstMin = rn("burstMin", 10);
  const gapOk = e.gap >= gapMin || (adr != null && e.gap >= rn("gapAdr", 1.5) * adr), moveOk = e.move >= moveMin || (adr != null && e.move >= rn("moveAdr", 2) * adr), burstOk = e.move >= burstMin || (adr != null && e.move >= rn("burstAdr", 2.5) * adr);
  const checks: [string, boolean, string][] = [
    [e.shape === "Gap" ? "Gap up" : "Big move", e.shape === "Gap" ? gapOk && moveOk : burstOk, e.shape === "Gap" ? `gap ${pct(e.gap)}, day ${pct(e.move)}` : `day ${pct(e.move)}, no gap`],
    ["Heavy volume", e.rvol >= 2.5, `${e.rvol}× normal`], ["Strong close", e.cl >= 0.55, `closed at ${Math.round(e.cl * 100)}% of the range`],
    ["Above the 70% line", e.close >= e.hold, `₹${e.close} vs ₹${e.hold}`], ["Above 20-day avg", e.sma20 != null && e.close >= e.sma20, e.sma20 ? `₹${e.close} vs ₹${e.sma20}` : "-"]];
  const viz = [<Bullet v={e.shape === "Gap" ? e.gap : e.move} lo={0} hi={30} okLo={e.shape === "Gap" ? gapMin : burstMin} okHi={30} label={e.shape === "Gap" ? `≥${gapMin}%` : `≥${burstMin}%`} />, <Bullet v={Math.min(e.rvol, 20)} lo={0} hi={20} okLo={2.5} okHi={20} label="≥2.5×" />,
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
