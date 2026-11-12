/* IPO tab: verdict-first new-listings screen. Data: /data/ipo.json (web/tools/build_ipo.py, chartforge rules).
   Price charts: Observable Plot Deepvue OHLC bars (shared with the stock panel). Analytics tiles: Apache ECharts + one
   diagram-design funnel. Learn drawer: diagram-design lifecycle map, verdict flowchart, base-shape cards, legacy casebook.
   2026-11-08 overhaul: one viewport (hero, strip, three controls, listings + two tiles); RS tile, outcome ladder and Learn are drawers. */
import { useDecisionRows, k1Hover, callWordFor } from "@/lib/chips";
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import type { Row, Slice } from "@/lib/todaySlice";
import { EChart, NP, VERDICT_FILL } from "@/lib/echart";
import { useEdge, EdgeStockDrawer, VerdictStamp, PHASES, Plot, PlotBox, ohlcMarks, volPlot, Strip, Bullet, Head, Kpi, base, md, pct, type Series } from "../today/edge/EdgeDrawer";
import { candlestickEl } from "@/components/lieflat/F17Candlestick";
import { ChangedTile, BuyPointTile, RsTile, HistoryTable, TrendTemplate, type HistRow } from "./IpoTilesV2";
import { IpoLifecycle, VerdictFlow, ShapeGlyph, SHAPES } from "./ipoDiagrams";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../map/map.css";
import "./ipo.css";
import { cpPlot, CpBadge } from "@/lib/constructive";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { ChartNote, PiNote, SpecialistNote, ipoLine } from "../setups/advisor";
import { useSetups, SelectionSummary, type SelectionDecision } from "../setups/focus";
import { Masthead } from "@/components/nav/MastNav";
import { RowDetails } from "../setups/rowChips";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { takeLabIntent } from "@/lib/labIntent";
import { IpoChip, DotStrip, ipoVerdict, nearBuy, IPO_VERDICT, ageWord, ipoState, type IpoState } from "./ipoPlain";
import { NearCard, RestBar, WhatToDo, watchOrder, isWorth, TileLegend, CountStrip, answerLine, type BarRow } from "./IpoNearCards";
import { LockChip } from "./ipoLock";
import { Tc } from "@/theme/theme";
import { IpoClassChipView, usePeDoc } from "@/components/pe/PeEngine";
import { OutcomeHorizonLadder } from "@/components/outcomes/OutcomeHorizonLadder";
import { adaptIpoLadder, type IpoLadderSource } from "@/components/outcomes/ipoLadderAdapter";
import { ipoClassFor } from "@/lib/polyEngine";
import { HoverTerm } from "@/components/HoverTerm";
import { IpoBand, IpoMoodBlock, Block, type IpoStrip, type IpoCal, type IpoMState } from "./IpoV2Face";
import "../tonight/tonight-v2.css";
import { IpoClean } from "./IpoClean";
import { breadthSentence, stateSentence, ipoSpecialistWord, shapeWord } from "@/lib/plain";

export type Check = [string, boolean, string];
export interface IpoItem { s: string; baseClass?: string | null;kind: "ipo" | "other" | "unconfirmed"; sme: boolean; listed: string; company: string | null; issue: number | null; cf: string | null;
  v: string; why: string; checks: Check[]; passes: number; age: number; close: number; ldh: number; ldl: number; ldc: number; retI: number | null; retL: number; turn: number | null; liq: boolean;
  top: number; since: number; depth: number | null; adr?: number | null; classNote?: string | null; shape: string | null; fast: boolean; pivot: number | null; pause: number | null; dist: number | null; rvol: number | null; bo: boolean; sma20: number | null; sq: number; pk: number; inBase: boolean;
  volTrend?: number | null; baseLow?: number | null; cpBase?: [number, number, number] | null; cp10?: number; cp20?: number; tt?: { checks: [string, boolean | null][]; pass_: number; can: number }; rsPct?: number | null; rsNhBefore?: boolean; hist: [string, string, boolean, boolean, boolean][]; sector: string | null; ind: string | null; sub: string | null; phase: string | null; months: number; mkt: number | null; vsMkt: number | null; selection?: SelectionDecision }
export interface IpoData { session: string; classRules?: unknown;nseListAsOf: string; windowFrom: string; rules: Record<string, number>; sources: Record<string, string>; counts: Record<string, unknown>; cohort: { m: string; n: number; ret: number; mkt: number; up: number }[]; items: IpoItem[]; history?: { rows: HistRow[]; listings: number; fromYear: string | null; events: number; note: string }; study?: { ladder?: IpoLadderSource } }
interface Casebook { categories: { id: string; label: string; definition: string }[]; cases: { uid: string; title: string; facts: string[]; groups: string[] }[] }

const ARTBOARD = 1600;
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const VORDER: Record<string, number> = { EDGE: 0, WAIT: 1, WATCH: 2, "NO EDGE": 3, "—": 4 };
const KIND_WORD = { ipo: "IPO", other: "Not an IPO", unconfirmed: "Not on IPO list yet" };
/* rank basis in words (coherence rule 4): the header and the top-5 reason labels read this */
const SORT_WORD: Record<Sort, string> = { edge: "near a buy point first, then distance to the buy point", near: "distance to the buy point", new: "newest listing first" };
type Sort = "edge" | "new" | "near";
type Filt = { shape?: string; v?: string; step?: number; syms?: Set<string>; label?: string; state?: IpoState } | null;
type DrawerKey = "all" | "todo" | "changed" | "rs" | "ladder" | "learn";

function useZoom() { const c = () => ({ z: 1, h: window.innerHeight, w: window.innerWidth }); const [s, set] = useState(c); useEffect(() => { const f = () => set(c()); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []); return s; }
const monthsAgo = (session: string, n: number) => { const d = new Date(session + "T00:00:00Z"); d.setUTCMonth(d.getUTCMonth() - n); return d.toISOString().slice(0, 10); };
export const FUNNEL = ["Real IPOs in window", "Above issue price", "Base formed", "Within 5% of buy point", "Tradeable (₹1 Cr/day)"];
// steps use checks: 0 above issue, 2 base formed, 3 near buy point, 4 tradeable (the listing-day-high check is a context signal, not a funnel step)
const stepOk = (x: IpoItem, step: number) => { const idx = [null, 0, 2, 3, 4]; for (let i = 1; i <= step; i++) if (!x.checks[idx[i]!]![1]) return false; return x.kind === "ipo" && x.age >= 5; };

/* Range bar: issue, listing-day range, close and buy point on one % scale around the issue price (or day-1 close). */
function RangeBar({ x }: { x: IpoItem }) {
  const ref = x.issue ?? x.ldc, P = (v: number) => (v / ref - 1) * 100;
  const pts = [P(x.ldl), P(x.ldh), P(x.close), x.pivot ? P(x.pivot) : 0, 0, P(x.top)], lo = Math.min(-30, ...pts), hi = Math.max(30, ...pts);
  const X = (p: number) => 4 + ((p - lo) / (hi - lo)) * 172;
  return <svg viewBox="0 0 180 24" width="150" height="22" className="ip-rb" aria-label={`close ${pct(P(x.close))} vs ${x.issue ? "issue" : "day-1 close"}`}>
    <line x1="4" x2="176" y1="12" y2="12" stroke={NP.rule} strokeWidth="2" />
    <rect x={X(P(x.ldl))} y="7" width={Math.max(2, X(P(x.ldh)) - X(P(x.ldl)))} height="10" fill={NP.grey} fillOpacity=".55" />
    <line x1={X(0)} x2={X(0)} y1="3" y2="21" stroke={NP.ink} strokeDasharray="2 2" />
    {x.pivot && <line x1={X(P(x.pivot))} x2={X(P(x.pivot))} y1="2" y2="22" stroke={NP.ink} strokeWidth="2" />}
    <circle cx={X(P(x.close))} cy="12" r="4.5" fill={x.close >= (x.issue ?? x.ldc) ? NP.ink : NP.paper} stroke={NP.ink} strokeWidth="1.4"><title>{x.close >= (x.issue ?? x.ldc) ? "at or above the issue price (solid dot)" : "under the issue price (hollow dot)"}</title></circle>
  </svg>;
}
function baseText(x: IpoItem) {
  if (x.kind !== "ipo") return x.kind === "other" ? "Direct listing / demerger / relisting: no IPO base" : "First traded after the NSE IPO list date: check before trusting";
  if (x.age < 5) return `Listing week, day ${x.age + 1}`;
  const b = x.shape ? `${shapeWord(x.shape).body}${x.depth != null ? `, ${x.depth.toFixed(0)}% deep` : ""}${x.since ? `, ${x.since} days since the high` : ""}` : "no base";
  const d = x.dist == null ? "" : x.bo ? " · breaking out today" : x.dist >= 0 ? ` · ${x.dist.toFixed(1)}% under the buy point` : ` · ${(-x.dist).toFixed(1)}% above the buy point`;
  return b + d + (x.fast ? " · too fast" : "");
}

export function IpoScreen({ onNav }: { onNav: (t: string) => void }) {
  const DR = useDecisionRows();
  const [D, setD] = useState<IpoData | null>(null); const [err, setErr] = useState<string | null>(null);
  const [slice, setSlice] = useState<Slice | null>(null); const [cb, setCb] = useState<Casebook | null>(null);
  const [win, setWin] = useState(6); const [seg, setSeg] = useState<"all" | "main" | "sme">("all"); const [kinds, setKinds] = useState<"ipo" | "all">("ipo");
  const [rsOpen] = useState(() => takeLabIntent("ipo-research")); const [edgeOnly, setEdgeOnly] = useState(false); const [sort, setSort] = useState<Sort>("edge"); const [q, setQ] = useState("");
  const [filt, setFilt] = useState<Filt>(null); const [sel, setSel] = useState<string | null>(null); const [full, setFull] = useState(false);
  const edge = useEdge(); const shared = useSetups(); const { z, h, w } = useZoom(); const small = w < 760;
  const [drawer, setDrawer] = useState<DrawerKey | null>(() => (rsOpen ? "rs" : null));
  const marketStateDoc = usePeDoc<unknown>("market_state.json");
  const strip = usePeDoc<IpoStrip>("decision_strip.json"), cal = usePeDoc<IpoCal>("mood_calendar.json");
  const stateValue = (marketStateDoc.doc as { router?: { state?: { value?: unknown } } } | null)?.router?.state?.value;
  const currentRouterState = typeof stateValue === "string" ? stateValue : null;
  const breadth = (shared as unknown as { regime?: { context?: { breadthPct?: number | null } } } | null)?.regime?.context?.breadthPct ?? null;
  useEffect(() => { fetch("/data/ipo.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setD).catch((e: unknown) => setErr(String(e)));
    fetch("/data/today_slice.json").then((r) => r.json()).then(setSlice).catch(() => undefined); fetch("/data/ipo_casebook.json").then((r) => r.json()).then(setCb).catch(() => undefined); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { if (full) setFull(false); else if (sel) setSel(null); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [sel, full]);
  const rowsBy = useMemo(() => new Map<string, Row>((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const inWin = useMemo(() => (D ? D.items.filter((x) => x.listed >= monthsAgo(D.session, win)) : []), [D, win]);
  const base0 = useMemo(() => inWin.filter((x) => (kinds === "all" || x.kind === "ipo") && (seg === "all" || (seg === "sme") === x.sme))
    .map((x) => ({ ...x, selection: shared?.stocks[x.s]?.selection })), [inWin, kinds, seg, shared]);
  const list = useMemo(() => {
    const n = q.trim().toUpperCase();
    const L = base0.filter((x) => (!edgeOnly || ipoVerdict(x) === "near") && (!n || x.s.includes(n) || (x.company ?? "").toUpperCase().includes(n))
      && (!filt || ((!filt.shape || x.shape === filt.shape) && (!filt.v || x.v === filt.v) && (filt.step == null || stepOk(x, filt.step)) && (!filt.syms || filt.syms.has(x.s)) && (!filt.state || (ipoState(x) === filt.state && !nearBuy(x))))));
    const key = (x: IpoItem) => sort === "new" ? -Date.parse(x.listed) : sort === "near" ? (x.dist == null ? 999 : Math.abs(x.dist)) : IPO_VERDICT[ipoVerdict(x)].rank * 1000 + (x.dist == null ? 500 : Math.abs(x.dist));
    return [...L].sort((a, b) => key(a) - key(b));
  }, [base0, edgeOnly, q, filt, sort]);
  if (err) return <div className="sm-root"><div className="sm-empty">IPO data did not load ({err}). Run web/tools/build_ipo.py.</div></div>;
  if (!D) return <div className="sm-root"><div className="sm-empty" aria-busy="true">Loading IPOs.</div></div>;
  const real = base0.filter((x) => x.kind === "ipo"), grown = real.filter((x) => x.age >= 5);
  const share = (f: (x: IpoItem) => boolean, L: IpoItem[]) => (L.length ? Math.round((100 * L.filter(f).length) / L.length) : 0);
  // KPI sparklines over the last 20 sessions from each IPO's evaluated history
  const days = Array.from(new Set(real.flatMap((x) => x.hist.map((h0) => h0[0])))).sort().slice(-20);
  const at = (i: number) => real.map((x) => x.hist.find((h0) => h0[0] === days[i])).filter(Boolean) as IpoItem["hist"];
  const series = (f: (h0: IpoItem["hist"][0]) => boolean, asPct: boolean) => days.map((_, i) => { const H = at(i); return H.length ? (asPct ? (100 * H.filter(f).length) / H.length : H.filter(f).length) : null; });
  const sIssue = series((h0) => h0[2], true), sLdh = series((h0) => h0[3], true), sBase = series((h0) => h0[4], false), sEdge = series((h0) => h0[1] === "EDGE", false);
  const dlt = (s: (number | null)[], unit: string) => { const a = s[s.length - 6], b = s[s.length - 1]; if (a == null || b == null) return ""; const d = Math.round(b - a); return `${d >= 0 ? "▲" : "▼"} ${Math.abs(d)}${unit} vs 5 sessions ago`; };
  const item = sel ? (() => { const x = D.items.find((r) => r.s === sel); return x ? { ...x, selection: shared?.stocks[x.s]?.selection } : null; })() : null;
  const rootStyle = { minHeight: h, maxWidth: ARTBOARD, width: "100%", margin: "0 auto" } as CSSProperties;
  const nEdge = base0.filter((x) => x.v === "EDGE").length;
  /* one count per number: near buy point = nearBuy over the whole IPO set; above IPO price = over every IPO with a price (the DotStrip set) */
  const nNear = base0.filter(nearBuy).length, nBase = real.filter((x) => x.inBase).length;
  const pricedIpos = real.filter((x) => x.retI != null), nAbovePrice = pricedIpos.filter((x) => x.retI! > 0).length;
  const aboveTxt = pricedIpos.length === real.length ? `${nAbovePrice}` : `${nAbovePrice} of ${pricedIpos.length}`;
  const nSharedReady = base0.filter((x) => x.selection?.status === "READY" && x.selection.eligible).length;
  const asOf = new Date(D.session + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  const filtCount = (filt ? 1 : 0) + (kinds !== "ipo" ? 1 : 0) + (sort !== "edge" ? 1 : 0) + (q.trim() ? 1 : 0);
  const others = real.length - nNear;
  const restL = real.filter((x) => !nearBuy(x));
  const callOf = (s: string) => callWordFor(DR, s, "IPO_WINDOW");
  const near6 = base0.filter(nearBuy).sort((a, b) => watchOrder(a, callOf(a.s)) - watchOrder(b, callOf(b.s)));
  const worthN = near6.filter((x) => isWorth(x, callOf(x.s))).length;
  const closestL = real.filter((x) => x.dist != null && x.liq).sort((a, b) => Math.abs(a.dist!) - Math.abs(b.dist!)).slice(0, 4);
  const cardXs = near6.length ? near6 : closestL;
  const barRows: BarRow[] = (["rest", "up", "down"] as const).map((k) => ({ k, label: ({ rest: "resting", up: "rising", down: "falling" } as Record<string, string>)[k]!, n: restL.filter((x) => ipoState(x) === k).length }));
  const pickState = (k: string) => { setFilt({ state: k as IpoState }); setDrawer("all"); };
  const DRAWERS: [DrawerKey, string][] = [["all", `All ${real.length} listings`], ["todo", "What to do"], ["changed", "Changed this week"], ["rs", "Leading before price"], ["ladder", "After a breakout"], ["learn", "Learn the bases"]];
  const bandHover = `${stateSentence(marketStateDoc.doc)} ${breadthSentence(breadth)} (breadth: share of liquid stocks above their 50-day average today). IPO data as of the ${asOf} close.`;
  /* drawers and the IPO panel are held in variables so both looks render the same elements */
  const drawersEl = (<>
      <nav className="ipv2-drawers" aria-label="More on this screen">
        {DRAWERS.map(([k, t]) => <button key={k} type="button" className={"ipv2-dbtn" + (drawer === k ? " is-open" : "")} aria-expanded={drawer === k} onClick={() => { if (drawer === k) setDrawer(null); else { if (k === "all") setFilt((f) => (f?.state ? null : f)); setDrawer(k); } }}>{drawer === k ? "▾ " : "▸ "}{t}</button>)}
      </nav>
      {drawer && <section className="ipv2-dbody" aria-label="Drawer contents">
        {drawer === "todo" && <>
          <p className="ipv2-note">{stateSentence(marketStateDoc.doc)} · {breadthSentence(breadth)} · as of the {asOf} close.</p>
          <WhatToDo xs={cardXs} closest={!nNear} onOpen={setSel} />
        </>}
        {drawer === "all" && <>
        <DotStrip L={base0} onOpen={setSel} session={D.session} />
        <div className="ip-hchips">
          <HoverTerm term="Above first-day high" detail={`Of the ${grown.length} IPOs at least 5 sessions old, the share closing above their listing-day high now. ${dlt(sLdh, " pts")}`}>Above first-day high, IPOs 5+ sessions old: <b>{grown.length < 5 ? "n too small" : `${share((x) => x.checks[1]![1], grown)} in 100`}</b></HoverTerm>
          <HoverTerm term="Resting" detail={`Building a base: moving sideways after the listing run. ${dlt(sBase, "")}`}>Resting in a base: <b>{nBase}</b> ({nBase - restL.filter((x) => x.inBase).length} of them near their 20-session high, on the face; block 3 counts the other {restL.filter((x) => x.inBase).length})</HoverTerm>
          <HoverTerm term="Above the IPO price" detail="Real IPOs in this window whose close is above their IPO price (ipo.json items[].retI > 0), out of those with an IPO price on file.">Trade above their IPO price: <b>{nAbovePrice} of {pricedIpos.length}</b> IPOs</HoverTerm>
          <HoverTerm term="Near a buy point" detail={`${nEdge} also rate EDGE on the IPO specialist, ${nSharedReady} pass the shared stock check. ${dlt(sEdge, "")}`}>Near a buy point now: <b>{nNear}</b> · <EvidenceBadge id="ipo_near_buy_point" label="Being tested" className="ip-evb" /></HoverTerm>
        </div>
      <div className="sm-toolbar ip-toolbar" role="toolbar" aria-label="IPO list controls">
        <div className="sm-seg" role="group" aria-label="Listed within"><span className="mp-seglab">LISTED</span>{[3, 6, 8].map((m) => <span key={m} className={m === win ? "is-selected" : ""} aria-pressed={m === win} {...act(() => setWin(m))}>{m}M</span>)}</div>
        <div className="sm-seg" role="group" aria-label="Segment">{([["all", "All"], ["main", "Mainboard"], ["sme", "SME"]] as const).map(([k, t]) => <span key={k} className={k === seg ? "is-selected" : ""} aria-pressed={k === seg} {...act(() => setSeg(k))}>{t}</span>)}</div>
        <div className="sm-seg" role="group" aria-label="Near a buy point only"><span className={edgeOnly ? "is-selected" : ""} aria-pressed={edgeOnly} {...act(() => setEdgeOnly(!edgeOnly))}>Near a buy point only</span></div>
        <details className="ip-more-filters">
          <summary>More filters{filtCount ? ` · ${filtCount} active` : ""}</summary>
          <div className="ip-more-body">
            <div className="sm-seg" role="group" aria-label="Listing kind">{([["ipo", "Real IPOs"], ["all", "All new listings"]] as const).map(([k, t]) => <span key={k} className={k === kinds ? "is-selected" : ""} aria-pressed={k === kinds} {...act(() => setKinds(k))}>{t}</span>)}</div>
            <select className="sm-select" aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value as Sort)}><option value="edge">near a buy point first</option><option value="near">closest to buy point</option><option value="new">newest listing</option></select>
            <input className="sm-input" placeholder="find IPO" aria-label="Find an IPO" style={{ width: 130 }} value={q} onChange={(e) => setQ(e.target.value)} />
            {filt && <span className="ip-filt" {...act(() => setFilt(null))}>filter: {filt.shape ?? ""}{filt.v ? ` ${filt.v}` : ""}{filt.step != null ? FUNNEL[filt.step] : ""}{filt.syms ? filt.label ?? `${filt.syms.size} picked` : ""}{filt.state ? `${({ rest: "resting", up: "rising", down: "falling" } as Record<string, string>)[filt.state]}, not near a buy point` : ""} ✕</span>}
          </div>
        </details>
      </div>
          <div className="ip-main">
        <div className="ip-list" aria-label="IPO board">
          <div className="ip-words"><b>Verdict words:</b> <b>Near buy point</b> = within 5% of its buy point, above IPO price, liquid · <b>Resting</b> = in a base · <b>Too far</b> = past its buy point or no base · <b>Below IPO price</b> · <b>can't buy (thin)</b> · <b>Not an IPO</b></div>
          <div className="ip-lh"><span>{list.length} listings{filt?.state ? `, ${({ rest: "resting", up: "rising", down: "falling" } as Record<string, string>)[filt.state]}, not near a buy point` : ""} · sorted: {SORT_WORD[sort]}</span><HoverTerm term="How to read a row" detail="Line = IPO price · bar = first day · dot = today · mark = buy point">How to read a row</HoverTerm></div>
          {list.map((x, i) => { const passes = x.checks.filter((c) => c[1]).length; return (
            <div key={x.s} className="ip-entry">
              <div className={"ip-row" + (sel === x.s ? " is-sel" : "")} data-passes={passes} {...act(() => setSel(x.s))} title={x.why + k1Hover(DR, x.s, "IPO_WINDOW")}>
                <IpoChip x={x} />
                <span className="ip-line"><b>{x.s}</b>{(() => { const cw = callWordFor(DR, x.s, "IPO_WINDOW"); return cw ? <span className="ip-cw" title="Call word from decisions.json (IPO_WINDOW lane): a separate rule from the verdict chip">IPO rules: {cw}</span> : null; })()}<IpoClassChipView info={ipoClassFor(x.baseClass, D.classRules)} />{x.sme && <i className="ip-tag">SME</i>} &middot; {ageWord(x)} &middot; <b className={(x.retI ?? x.retL) >= 0 ? "up" : "down"}>{pct(x.retI ?? x.retL, 0)}</b> vs IPO price, {asOf} <LockChip listed={x.listed} session={D.session} kind={x.kind} /></span>
                <RangeBar x={x} />
              </div>
              {i < 5 && passes <= 1 && <div className="ip-reason">ranked by {SORT_WORD[sort]}; passes {passes} of {x.checks.length} checks</div>}
              <div className="ip-entry-meta"><RowDetails><span className="ep-facts">{baseText(x)}</span><SpecialistNote kind="IPO" text={ipoLine(x)} /><SelectionSummary selection={shared?.stocks[x.s]?.selection} compact /><PiNote s={x.s} /><ChartNote s={x.s} /></RowDetails></div>
            </div>); })}
          {!list.length && <div className="sm-empty">No listings match. Clear the filters.</div>}
        </div>
            <div className="iv-col"><BuyPointTile L={base0} on={setSel} session={D.session} /></div>
          </div>
        </>}
        {drawer === "changed" && <ChangedTile L={base0} on={setSel} filter={(syms, label) => { setFilt({ syms, label }); setDrawer("all"); }} />}
        {drawer === "rs" && <RsTile L={base0} on={setSel} />}
        {drawer === "ladder" && (D.study?.ladder
          ? <section className="ip-ladder-row" aria-label="IPO outcome horizons" data-lf="IPO-OUTCOME-HORIZONS">
              <OutcomeHorizonLadder ladder={adaptIpoLadder(D.study.ladder)} currentRouterState={currentRouterState} />
              <div className="lf-src"><HoverTerm term="retrospective reference cohort" detail="IPO buy-stop ladder · retrospective reference cohort: past listings replayed against the rules, not a live test.">Past IPOs, not live-tested</HoverTerm></div>
            </section>
          : <div className="sm-empty">No outcome ladder in the data yet.</div>)}
        {drawer === "learn" && <Learn D={D} cb={cb} L={base0} onStep={(k) => setFilt({ step: k })} />}
      </section>}
  </>);
  const overlayEl = (<>
      {item && (
        <div className="np-scrim" onClick={() => setSel(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={item.s} onClick={(e) => e.stopPropagation()}>
            {full && edge ? <EdgeStockDrawer sym={item.s} r={rowsBy.get(item.s)} e={edge.stocks[item.s]} edge={edge} rowsBy={rowsBy} onGroup={() => undefined} onClose={() => setFull(false)} legacy={<div className="sm-empty">Opened from the IPO tab.</div>} />
              : <IpoPanel x={item} onClose={() => setSel(null)} onFull={edge?.stocks[item.s] ? () => setFull(true) : null} />}
          </div>
        </div>)}
  </>);
  /* clean look (12 Nov 2026): the same documents and the same computed lists drawn natively in the DESK's language (IpoClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="ipo-clean" data-look="clean">
      <div className="sm-root"><Masthead current="ipo" onNav={onNav} /></div>
      <HonestyLine screen="ipo" what="recent IPOs and how they trade" doText="watch the ones holding up" />
      <IpoClean ds={strip.doc} cal={cal.doc} ms={marketStateDoc.doc as IpoMState | null} marketReady={strip.ready && cal.ready && marketStateDoc.ready} bandHover={bandHover}
        session={D.session} answer={answerLine(nNear, worthN)} nNear={nNear} worthN={worthN} cards={cardXs} closest={!nNear} callOf={callOf}
        real={real} base0={base0} restL={restL} barRows={barRows} nBase={nBase} nAbovePrice={nAbovePrice} nPriced={pricedIpos.length} winMonths={win}
        classRules={(D.classRules ?? null) as Record<string, number> | null} onOpen={setSel} onPickState={pickState}
        onFilter={(syms, label) => { setFilt({ syms, label }); setDrawer("all"); }} drawers={drawersEl} drawerOpen={drawer} />
      {overlayEl}
    </div>);
  return (
    <div className="sm-root ip-root" style={rootStyle}>
      <Masthead current="ipo" onNav={onNav} />
      <HonestyLine screen="ipo" what="recent IPOs and how they trade" doText="watch the ones holding up" />
      <main className="i2" data-el="I2-FACE">
        <IpoBand ds={strip.doc} cal={cal.doc} ms={marketStateDoc.doc as IpoMState | null} small={small} ready={strip.ready && cal.ready && marketStateDoc.ready}
          hover={bandHover} />
        <section className="i2-answer" aria-label="Answer">
          <h1 className="ipv2-h2" data-el="I2-ANSWER">{answerLine(nNear, worthN)}</h1>
          <p className="ipv2-exp coherence-explainer" data-explains="buy point"><HoverTerm term="Near (price rule)" detail="Within 5% below the highest price of the prior 20 sessions, or breaking out today, above the IPO price, at least ₹1 Cr traded a day (ipoPlain.tsx nearBuy, unchanged). No base is needed, so this alone is not a buy. That high is called the buy point only once a base has formed.">near = within 5% below the 20-session high</HoverTerm> · <HoverTerm term="Worth watching" detail="The IPO rules (decisions.json IPO_WINDOW lane) say Watch; or, when a listing has no IPO-rules row, the IPO specialist rates its base setup ready (ipo.json v = EDGE); or the shared check says Ready. Rule: IpoNearCards.tsx isWorth, unchanged.">worth watching = IPO rules: Watch, or setup ready</HoverTerm></p>
        </section>
        <Block n={1} q={nNear ? "Which listings are near their 20-session high?" : "Which listings are closest to their 20-session high?"} el="I2-B1"
          side={<p className="t2-list-h" data-rank-header data-scope="pooled" title="Sorted worth watching first, then by distance to the 20-session high. The word at the top right of each tile is the IPO rules' call (decisions.json IPO_WINDOW lane), else the IPO specialist word.">sorted: worth watching first · all states (no per-mood data yet)</p>}>
          <CountStrip xs={cardXs} worth={(x) => isWorth(x, callOf(x.s))} />
          <TileLegend />
          <div className="ipv2-cards">{cardXs.map((x) => <NearCard key={x.s} x={x} closest={!nNear} callWord={callOf(x.s)} onOpen={setSel} />)}</div>
        </Block>
        <div className="i2-row">
          <IpoMoodBlock ds={strip.doc} tiles={cardXs} />
          <Block n={3} q={`What are the other ${restL.length} doing?`} el="I2-B3">
            <p className="t2-list-h" data-scope="pooled">today · all states (no per-mood data yet)</p>
            <RestBar total={restL.length} rows={barRows} onPick={pickState} legend />
          </Block>
        </div>
      </main>
      {drawersEl}
      {overlayEl}
    </div>
  );
}

/* ---------- analytics tiles (ECharts + one diagram-design funnel) ---------- */
function Tiles({ D, L, filt, setFilt }: { D: IpoData; L: IpoItem[]; filt: Filt; setFilt: (f: Filt) => void }) {
  const real = L.filter((x) => x.kind === "ipo");
  return (
    <div className="ip-tiles">
      <div className="ip-tile"><h4>Are IPOs working? Middle IPO return since listing, by listing month</h4><CohortChart D={D} /><p className="ip-tv">{cohortVerdict(D)}</p></div>
      <div className="ip-tile"><h4>How close to a buy point? Each dot is an IPO in a base (drag to pick)</h4><DistChart L={real} onBrush={(s) => setFilt(s ? { syms: s } : null)} /><p className="ip-tv">{real.filter((x) => x.dist != null && x.dist >= 0 && x.dist <= 5 && x.inBase).length} IPOs sit in the buy zone (0-5% under the buy point).</p></div>
      <div className="ip-tile"><h4>Where do they drop out? IPOs passing each step in turn</h4><Funnel L={real} on={filt?.step} pick={(k) => setFilt(filt?.step === k ? null : { step: k })} /><p className="ip-tv">Click a step to list the IPOs that pass it.</p></div>
      <div className="ip-tile"><h4>Which base shapes, and which IPO specialist verdicts? Box size = number of IPOs</h4><ShapeTree L={real} pick={(shape, v) => setFilt({ shape, v })} /><p className="ip-tv">Bottom carving can never be EDGE. Click a box to list it.</p></div>
    </div>
  );
}
export function cohortVerdict(D: IpoData) { const C = D.cohort.filter((c) => c.n >= 5); const beat = C.filter((c) => c.ret > c.mkt).length; return `${beat} of ${C.length} listing months beat the market over the same span (months with 5+ IPOs; fewer than 5 is too small to read).`; }
export function cohortOption(D: IpoData) {
  const C = D.cohort, mo = (m: string) => ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(m.slice(5)) - 1]!;
  return { grid: { left: 44, right: 12, top: 26, bottom: 34 }, legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11 }, data: ["middle IPO", "market, same span"] },
    tooltip: { trigger: "axis", formatter: (p: { dataIndex: number }[]) => { const c = C[p[0]!.dataIndex]!; return `<b>${mo(c.m)} ${c.m.slice(0, 4)} listings · ${c.n}</b><br/>middle IPO ${c.ret > 0 ? "+" : ""}${c.ret}%<br/>market ${c.mkt > 0 ? "+" : ""}${c.mkt}%<br/>${c.up} of ${c.n} are up`; } },
    xAxis: { type: "category", data: C.map((c) => `${mo(c.m)}\n${c.n}`), axisLabel: { lineHeight: 12, fontSize: 11 } }, yAxis: { type: "value", axisLabel: { formatter: "{value}%" } },
    series: [{ name: "middle IPO", type: "bar", barWidth: "58%", data: C.map((c) => ({ value: c.ret, itemStyle: { color: c.n < 5 ? Tc.g3 : c.ret >= c.mkt ? NP.blue : NP.pink, borderColor: NP.ink, borderWidth: 1 } })), label: { show: true, position: "top", formatter: (p: { value: number }) => `${Math.round(p.value)}`, fontSize: 11 } },
      { name: "market, same span", type: "line", data: C.map((c) => c.mkt), symbol: "rect", symbolSize: [16, 3], lineStyle: { width: 0 }, itemStyle: { color: NP.ink } }] };
}
export function CohortChart({ D }: { D: IpoData }) { const o = useMemo(() => cohortOption(D), [D]); return <EChart option={o} height={210} />; }

export function distRows(L: IpoItem[]) { return L.filter((x) => x.dist != null && x.age >= 5 && x.shape && x.shape !== "Listing week").map((x) => ({ x: Math.max(-20, Math.min(40, -x.dist!)), s: x.s, v: x.v, d: x.dist! })); }
export function DistChart({ L, onBrush }: { L: IpoItem[]; onBrush: (s: Set<string> | null) => void }) {
  const R = useMemo(() => distRows(L), [L]);
  const VV = ["EDGE", "WAIT", "WATCH", "NO EDGE"];
  const o = useMemo(() => ({ grid: { left: 64, right: 14, top: 10, bottom: 34 }, toolbox: { show: false }, brush: { toolbox: [], xAxisIndex: 0, brushStyle: { color: Tc.skyTint, borderColor: NP.blue } },
    tooltip: { trigger: "item", formatter: (p: { data: [number, number, string, number] }) => `<b>${p.data[2]}</b><br/>${p.data[3] >= 0 ? `${p.data[3].toFixed(1)}% under` : `${(-p.data[3]).toFixed(1)}% above`} the buy point` },
    xAxis: { type: "value", min: -20, max: 40, name: "% vs buy point  (left = below it)", nameLocation: "middle", nameGap: 22, nameTextStyle: { fontSize: 11 }, axisLabel: { formatter: (v: number) => (v === 0 ? "0" : `${v > 0 ? "+" : ""}${v}`) }, splitLine: { show: false } },
    yAxis: { type: "category", data: VV, inverse: true, axisLabel: { fontWeight: 700 } },
    series: [{ type: "scatter", symbolSize: 9, data: R.map((r) => [r.x, VV.indexOf(r.v) + (((r.s.charCodeAt(0) + r.s.length * 7) % 9) - 4) * 0.06, r.s, r.d]),
      itemStyle: { color: (p: { data: [number, number] }) => VERDICT_FILL[VV[Math.round(p.data[1])] ?? "WATCH"], borderColor: NP.ink, borderWidth: 0.8 },
      markArea: { silent: true, itemStyle: { color: Tc.upTint }, label: { position: "insideTop", color: NP.up, fontWeight: 700, fontSize: 11 }, data: [[{ name: "BUY ZONE", xAxis: -5 }, { xAxis: 0 }]] },
      markLine: { silent: true, symbol: "none", lineStyle: { color: NP.blue, width: 2, type: "solid" }, label: { formatter: "buy point", color: NP.blue, fontSize: 11 }, data: [{ xAxis: 0 }] } }] }), [R]);
  const [c, setC] = useState<import("echarts").ECharts | null>(null);
  useEffect(() => { c?.dispatchAction({ type: "takeGlobalCursor", key: "brush", brushOption: { brushType: "lineX", brushMode: "single" } }); }, [c, o]);
  const ev = useMemo(() => ({ brushEnd: (p: { areas: { coordRange: [number, number] }[] }) => { const a = p.areas[0]; if (!a) return onBrush(null); const [lo, hi] = a.coordRange; onBrush(new Set(R.filter((r) => r.x >= lo && r.x <= hi).map((r) => r.s))); } }), [R, onBrush]);
  return <EChart option={o} height={210} onEvents={ev} onReady={setC} />;
}
/* Funnel (diagram-design 'process' type adapted: one row per step, bar = count, the drop between steps printed). */
export function Funnel({ L, on, pick }: { L: IpoItem[]; on?: number; pick: (k: number) => void }) {
  const base = L.filter((x) => x.age >= 5), N = FUNNEL.map((_, k) => base.filter((x) => stepOk(x, k)).length), max = Math.max(1, N[0]!);
  return <svg viewBox="0 0 400 210" className="ip-funnel" role="img" aria-label="IPO funnel">
    {FUNNEL.map((t, k) => { const w = (N[k]! / max) * 160, y = 6 + k * 40, last = k === FUNNEL.length - 1; return (
      <g key={t} className={"ip-fs" + (on === k ? " is-on" : "")} onClick={() => pick(k)} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter") pick(k); }}>
        <rect x="0" y={y} width="400" height="34" fill="transparent" />
        <text x="0" y={y + 18} fontFamily={NP.mono} fontSize="11" fontWeight="700">{`0${k + 1}`}</text>
        <text x="22" y={y + 18} fontFamily="Inter, system-ui, sans-serif" fontSize="12" fontWeight="600">{t}</text>
        <rect x={192 + (160 - w) / 2} y={y + 4} width={Math.max(2, w)} height="22" fill={last ? NP.blue : on === k ? NP.ink : Tc.g2} stroke={NP.ink} strokeWidth="1.2" />
        <text x="398" y={y + 20} textAnchor="end" fontFamily={NP.mono} fontSize="12" fontWeight="700" fill={last ? NP.blue : NP.ink}>{N[k]}</text>
        {k > 0 && <text x="272" y={y + 1} textAnchor="middle" fontFamily={NP.mono} fontSize="11" fill={NP.down}>{`−${N[k - 1]! - N[k]!}`}</text>}
      </g>); })}
  </svg>;
}
export function shapeTreeData(L: IpoItem[]) {
  const by = new Map<string, Map<string, number>>(); L.filter((x) => x.shape).forEach((x) => { const m = by.get(x.shape!) ?? new Map(); m.set(x.v, (m.get(x.v) ?? 0) + 1); by.set(x.shape!, m); });
  return [...by].map(([s, m]) => ({ name: s, children: [...m].sort((a, b) => VORDER[a[0]]! - VORDER[b[0]]!).map(([v, n]) => ({ name: v, value: n, shape: s, itemStyle: { color: VERDICT_FILL[v] } })) }));
}
export function ShapeTree({ L, pick }: { L: IpoItem[]; pick: (s: string, v: string) => void }) {
  const o = useMemo(() => ({ tooltip: { formatter: (p: { data: { shape?: string; name: string; value: number } }) => (p.data.shape ? `<b>${p.data.shape}</b><br/>${p.data.name}: ${p.data.value}` : `<b>${p.data.name}</b>`) },
    series: [{ type: "treemap", roam: false, nodeClick: false, breadcrumb: { show: false }, top: 4, left: 2, right: 2, bottom: 2, data: shapeTreeData(L),
      levels: [{ itemStyle: { borderWidth: 0, gapWidth: 3 } }, { itemStyle: { borderColor: NP.ink, borderWidth: 2, gapWidth: 2 }, upperLabel: { show: true, height: 18, color: Tc.onSolid, backgroundColor: NP.ink, fontWeight: 700, fontSize: 11 } },
        { itemStyle: { borderColor: NP.ink, borderWidth: 1 }, label: { show: true, formatter: (p: { name: string; value: number }) => `${p.name}\n${p.value}`, color: NP.ink, fontSize: 11, fontWeight: 700 } }] }] }), [L]);
  const ev = useMemo(() => ({ click: (p: { data: { shape?: string; name: string } }) => { if (p.data.shape) pick(p.data.shape, p.data.name); } }), [pick]);
  return <EChart option={o} height={210} onEvents={ev} />;
}

/* ---------- IPO panel: verdict, signal strip, Deepvue bars since listing ---------- */
function useIpoSeries(sym: string) { const [s, set] = useState<Series | null | "none">(null); useEffect(() => { set(null); fetch(`/data/ipo_series/${encodeURIComponent(sym)}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then(set).catch(() => set("none")); }, [sym]); return s; }
export function IpoPanel({ x, onClose, onFull }: { x: IpoItem; onClose: () => void; onFull: (() => void) | null }) {
  const S = useIpoSeries(x.s);
  const why = ["close at or above the issue price", "close above the listing-day high", "a named base, a pause of 35% or less, not a V-shaped bottom (weak)", "within 5% under the buy point (prior 20-day high), or breaking out today", "at least ₹1 Cr traded a day (20-day middle)"];
  const viz = [<Bullet v={x.retI ?? 0} lo={-40} hi={80} okLo={0} okHi={80} label="≥ issue" />, <Bullet v={(x.close / x.ldh - 1) * 100} lo={-40} hi={60} okLo={0} okHi={60} label="≥ day-1 high" />,
    <Bullet v={x.pause ?? 60} lo={0} hi={60} okLo={0} okHi={35} label="≤35%" />, <Bullet v={x.dist == null ? 30 : x.dist} lo={-10} hi={30} okLo={0} okHi={5} label="0-5%" />, <Bullet v={Math.min(x.turn ?? 0, 10)} lo={0} hi={10} okLo={1} okHi={10} label="≥₹1 Cr" />];
  const hero = (w: number) => {
    const s = S as Series, { B, marks } = ohlcMarks(s, 0), n = B.length, last = B[n - 1]!;
    const lv = [x.issue, x.ldl, x.ldh, x.pivot].filter((v): v is number => v != null), lo = Math.min(...B.map((b) => b.l), ...lv), hi = Math.max(...B.map((b) => b.h), ...lv);
    const ticks = B.filter((_, j) => j % Math.max(10, Math.ceil(n / 8)) === 0).map((b) => b.i);
    const wrap = document.createElement("div");
    /* price pane = lieflat F17 Candlestick (hollow = up, solid = down); listing-day range = a flat lightness band, buy point = the one Electric Blue rule */
    wrap.append(candlestickEl({ bars: B.map((q) => ({ d: q.d, o: q.o, h: q.h, l: q.l, c: q.c })), width: w, height: 300, ml: 52, mr: 160, mt: 28, mb: 24, yDomain: [lo * 0.97, hi * 1.02], fmt: (v) => `₹${Math.round(v)}`, xTicks: ticks.map((i) => ({ i, t: md(B[i]?.d ?? "") })),
      lines: [{ key: "ma21", label: "21d", values: B.map((q) => q.ma21 ?? null), col: "var(--text-2)" }, { key: "ma50", label: "50d", values: B.map((q) => q.ma50 ?? null), dash: true, col: "var(--grey-5)" }],
      bands: [{ y0: x.ldl, y1: x.ldh, fill: "var(--sunken)" }, ...(x.age >= 5 ? [{ y0: x.top * (1 - (x.depth ?? 0) / 100), y1: x.top, fill: "none", stroke: "var(--text)", dash: "2 3", x0: Math.max(0, n - 1 - x.since) }] : [])],
      rules: [{ y: (x.ldl + x.ldh) / 2, label: `LISTING-DAY RANGE ₹${x.ldl}–${x.ldh}`, style: "none" as const, col: "var(--text-muted)" }, ...(x.issue ? [{ y: x.issue, label: `ISSUE ₹${x.issue}`, style: "dash" as const, col: "var(--text)", dy: x.issue < (x.ldl + x.ldh) / 2 ? 10 : -10 }] : []), ...(x.pivot ? [{ y: x.pivot, label: `BUY POINT ₹${x.pivot}`, style: "solid" as const, col: "var(--text)", weight: 2, dy: -10 }] : [])],
      headline: x.v }));
    wrap.append(volPlot(s, 0, w, 160, null));
    wrap.append(cpPlot(s as Series & { cp?: number[] }, 0, w, 56, 160));
    const rs = (s as Series & { rs?: (number | null)[]; rsnh?: number[] }).rs, nh = new Set((s as Series & { rsnh?: number[] }).rsnh ?? []);
    if (rs && rs.some((v) => v != null)) {
      const P = rs.map((v, i) => ({ i, v })).filter((p) => p.v != null) as { i: number; v: number }[], lastP = P[P.length - 1]!;
      wrap.append(Plot.plot({ ...base, width: w, height: 96, marginTop: 8, marginBottom: 6, marginLeft: 56, marginRight: 160, x: { axis: null, domain: [-1, n] }, y: { axis: "left", ticks: 3, tickSize: 0, label: null, grid: true },
        marks: [Plot.lineY(P, { x: "i", y: "v", stroke: NP.blue, strokeWidth: 1.8 }),
          Plot.dot(P.filter((p) => nh.has(p.i)), { x: "i", y: "v", r: 3, fill: NP.blue, stroke: NP.paper }),
          Plot.text([lastP], { x: "i", y: "v", text: () => `RS LINE vs NIFTY 500${x.rsNhBefore ? " · NEW HIGH BEFORE PRICE" : ""}`, dx: 6, textAnchor: "start", fill: NP.blue, fontWeight: 700, fontSize: 11, lineWidth: 14 })] }));
    }
    return wrap;
  };
  const F: [ReactNode, ReactNode][] = [["Listed", `${x.listed} · ${x.age + 1} sessions`], ["Kind", `${KIND_WORD[x.kind]}${x.sme ? " · SME" : " · Mainboard"}`], ["Issue price", x.issue ? `₹${x.issue}` : "not on the NSE IPO list"], ["Listing day", `O ${x.ldc} · H ${x.ldh} · L ${x.ldl}`],
    [<HoverTerm term={x.shape ?? "Base"} detail={shapeWord(x.shape).hover}>Base</HoverTerm>, x.shape ? `${shapeWord(x.shape).body}${x.depth != null ? `, ${x.depth}% deep` : ""}, ${x.since} days since the high` : "—"],
    ["Pause (20d high vs 10d low)", x.pause != null ? `${x.pause}%` : "—"], ["Volume today", x.rvol != null ? `${x.rvol}× normal` : "—"], ["20-day average", x.sma20 ? `₹${x.sma20}` : "too young"],
    ["Weak closes near the high", String(x.sq)], ["Failed breaks above the high", String(x.pk)], ["Group", [x.ind, x.sub].filter(Boolean).join(" › ") || "not mapped"], ["Group phase", x.phase ?? "—"],
    [<HoverTerm term="stage (chartforge)" detail="chartforge stage: where this listing sits in the chartforge IPO rule set (nse-ipo-ep-strategy).">Stage</HoverTerm>, x.cf ?? "—"]];
  const sp = ipoSpecialistWord(x.v);
  return (
    <div className="ed-root">
      <Head title={x.s} onClose={onClose} right={<span className="ed-px">₹{x.close} <span className={(x.retI ?? x.retL) < 0 ? "down" : "up"}>{pct(x.retI ?? x.retL, 1)} {x.issue ? "vs issue" : "vs day-1"}</span></span>} sub={<>{x.company ?? ""} · {x.sector ?? "sector not mapped"}{onFull && <> · <button type="button" className="ed-link" onClick={onFull}>open the full stock panel ▸</button></>}</>} />
      {x.kind === "ipo"
        ? <><div className="sm-flag-bar">What the IPO rules say</div><div className="ed-verdict"><span className={`ed-stamp ${x.v === "EDGE" ? "is-edge" : "is-wait"}`} title={sp.hover}>{x.v === "EDGE" ? "setup ready" : sp.body}</span><div className="ed-vtext">{x.why}</div></div></>
        : <div className="ed-verdict"><span className="ed-stamp is-wait" title={ipoSpecialistWord("NOT AN IPO").hover}>not an IPO</span><div className="ed-vtext">{x.why}</div></div>}
      <SelectionSummary selection={x.selection} /><SpecialistNote kind="IPO" text={ipoLine(x)} />
      <PiNote s={x.s} />
      <ChartNote s={x.s} />
      <Strip checks={x.checks} viz={viz} why={why} />
      <div className="ip-sig">{x.tt && <TrendTemplate tt={x.tt} />}
        {x.cpBase && <CpBadge up={x.cpBase[0]} dn={x.cpBase[1]} n={x.cpBase[2]} label="In the base:" />}
        {x.cp20 != null && <span className="cp-badge" title="Share of the last 20 days that were constructive (blue). Above 60% = buyers in control.">Last 20 days: <b className="cp-u">{x.cp20}%</b> constructive · last 10: <b className="cp-u">{x.cp10}%</b></span>}</div>
      <div className="ip-panel-body">
        <div className="ed-hero"><h3>Price since listing, with the buy point and the base</h3>
          {S === null ? <div className="ed-empty" aria-busy="true">Loading chart…</div> : S === "none" ? <div className="ed-empty">No price series.</div> : <PlotBox make={hero} deps={[x.s, S]} />}</div>
        <dl className="ip-facts">{F.map(([k, v], i) => <div key={i}><dt>{k}</dt><dd>{v}</dd></div>)}{x.phase && PHASES[x.phase] && <div><dt>What the phase means</dt><dd>{PHASES[x.phase]!.sub}</dd></div>}</dl>
      </div>
    </div>
  );
}

/* ---------- Learn (now a drawer body on the screen) ---------- */
function Learn({ D, cb, L, onStep }: { D: IpoData; cb: Casebook | null; L: IpoItem[]; onStep: (k: number) => void }) {
  const [cat, setCat] = useState("all"); const real = D.items.filter((x) => x.kind === "ipo");
  const counts = { week: real.filter((x) => x.age < 5).length, base: real.filter((x) => x.inBase && !(x.dist != null && x.dist >= 0 && x.dist <= 5) && !x.bo).length, near: real.filter((x) => x.inBase && x.dist != null && x.dist >= 0 && x.dist <= 5).length, bo: real.filter((x) => x.bo).length };
  const nShape = (s: string) => (s === "Too fast" ? real.filter((x) => x.fast).length : real.filter((x) => x.shape === s).length);
  const cases = (cb?.cases ?? []).filter((c) => cat === "all" || c.groups.includes(cat));
  return (
    <div className="ip-learn-body">
      {D.history && <><h3 className="ip-lh3">Does the IPO buy point work here? Every IPO base breakout in our price history</h3><HistoryTable H={D.history} /></>}
      <h3 className="ip-lh3">Are IPOs working this year? Middle IPO return since listing, by listing month</h3>
      <CohortChart D={D} />
      <p className="ip-tv">{cohortVerdict(D)}</p>
      <h3 className="ip-lh3">Where do IPOs drop out? IPOs passing each step in turn · click a step to list them</h3>
      <div className="iv-funnel"><Funnel L={L.filter((x) => x.kind === "ipo")} pick={onStep} /></div>
      <IpoLifecycle counts={counts} />
      <VerdictFlow />
      <h3 className="ip-lh3">The seven base shapes, plus “too fast” · counts are IPOs in that shape now</h3>
      <div className="ip-shapes">{SHAPES.map(([s, rule, mean]) => { const w = shapeWord(s); return (
        <div key={s} className={"ip-shape" + (s === "Bottom carving" || s === "Too fast" ? " is-warn" : "")}><ShapeGlyph name={s} /><div>
          <b><HoverTerm term={s} detail={w.hover}>{s === "Bottom carving" ? w.body : s}</HoverTerm> <em>{nShape(s)}</em></b><p>{rule}</p><p className="ip-mean">{mean}</p></div></div>); })}</div>
      <h3 className="ip-lh3">Casebook · {cb?.cases.length ?? 0} IPO cases reported by the source books (not tested by SatMaps)</h3>
      <div className="sm-seg ip-cats">{[["all", "All"], ...(cb?.categories ?? []).map((c) => [c.id, c.label.split(" - ")[0]!.split(" (")[0]!] as [string, string])].map(([k, t]) => <span key={k} className={k === cat ? "is-selected" : ""} {...act(() => setCat(k as string))}>{t}</span>)}</div>
      <div className="ip-cases">{cases.map((c) => <div key={c.uid} className="ip-case"><b>{c.title}</b><ul>{c.facts.slice(0, 3).map((f, i) => <li key={i}>{f}</li>)}</ul></div>)}</div>
    </div>
  );
}
