import { explainer, moodLabel } from "@/lib/plain";
import { StateCard } from "@/components/StateCard";
import { HoverTerm } from "@/components/HoverTerm";
import { moodWord, sizeWord, stateSentence, verdictWord } from "@/lib/plain";
import { MarketGauges, StockBehaviour, Band } from "./MarketReadings";
import { SectorStrip } from "./SectorHeatView";
import { FlowPanel } from "./FlowPanel";
import { BreadthRiverPanel } from "./BreadthRiver";
import { MarketEngineBlock } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at, engineStateModel, routerSentence, sectorsHolding } from "@/lib/polyEngine";
import { useHoverGroup } from "@/components/viz/HoverBus";
/* MARKET tab (v2, chart-led dashboard like markets.ashwinraghavan.com + preview 07/07b): breadth monitor built from NSE end-of-day data (web/tools/build_monitor.py -> /data/monitor.json, /data/monitor_days/<date>.json).
   Plan: audit_20261010/breadth/MARKET_MONITOR_PLAN.md. Every count opens the stocks behind it. Charts: Observable Plot only where a line says more than a number. */
import { face } from "@/lib/glossary";
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { pct, useEdge, EdgeStockDrawer, EdgeThemeDrawer } from "../today/edge/EdgeDrawer";
import { EChart, NP } from "@/lib/echart";
import type { Slice, Group } from "@/lib/todaySlice";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../map/map.css";
import "../ipo/ipo.css";
import "../ep/ep.css";
import "./market.css";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { Masthead } from "@/components/nav/MastNav";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { regimeSay } from "@/lib/regimeSay";
import { takeLabIntent } from "@/lib/labIntent";
import { HEADLINE, plainTile, type PlainTile } from "./MarketHero";
import { Tc } from "@/theme/theme";
import { ChartCard } from "@/components/lieflat/core";
import { F2HairlineLine, F2Spark, type F2Event } from "@/components/lieflat/F2HairlineLine";

import { F5TickRows } from "@/components/lieflat/F5TickRows";
import { MarketV2Face, type V2Docs } from "./MarketV2Face";
import { MarketClean } from "./MarketClean";
import { marketV2Explain } from "@/lib/plain";
import { dayLabel } from "@/lib/honesty";
import { specialSessions } from "./marketV2Data";
import { loadJson } from "@/lib/fileMeta";

type Name = [string, number | null, string | null];
interface Input { k: string; label: string; ok: boolean; val: string; pct: number | null }
interface Verdict { verdict: string; raw: string; since: string; sessions: number; inputs: Input[]; calmK: number; flipsPerYear: number; meanSpell: number; medianSpell: number; rawFlipsPerYear: number; distN: number; rallyDay: number }
interface Row { d: string; n: number; adv: number; dec: number; up4: number; dn4: number; r5: number | null; r10: number | null; q25up: number; q25dn: number; m25up: number; m25dn: number; a40: number; a50: number; a200: number; nh: number; nl: number; n500r: number | null; pct: Record<string, number | null>; tags: string[] }
interface Cluster { theme: string; n: number; size: number; share: number; ind: string | null; ph: string | null; names: [string, number | null, string][] }
interface HL { s: string; d: string; th: string | null; ret1m: number | null; first: boolean }
interface Sec { sector: string; n: number; a50: number; a50Then: number; nh10: number; nl10: number; r1m: number | null; vsN500: number | null; top: [string, number][] }
interface Ev { d: string; t: string; f20: number | null; f20sc: number | null; why: string | null; n500r: number | null }
interface Stat { n: number; measured: number; hit: number | null; avg: number | null; avgSc: number | null }
export interface MonitorData { session: string; rules: { move4: number; ftdMin: number; distMax: number; distLife: number; distCancel: number; distMany: number; [k: string]: number }; thrustUp4Pct: number; universe: { n: number; minN: number; maxN: number; rule: string; splitEvents: number }; verdict: Verdict; changed: string[]; table: Row[];
  clusters: Record<"up1" | "up5" | "dn1" | "dn5", Cluster[]>; highsLows: Record<"nhToday" | "nlToday" | "nh10" | "nl10", HL[]>; sectors: Sec[];
  chart: { d: string[]; a40: (number | null)[]; a50: (number | null)[]; a200: (number | null)[]; nh: number[]; nl: number[]; nhnl10: (number | null)[]; n500: (number | null)[]; verdict: string[]; turns: Record<string, { d: string; v: number; kind: string }[]> };
  events: { log: Ev[]; stats: Record<string, Stat>; counts: Record<string, number> }; tt?: { series: [string, number, number][]; today: number; d: string; n: number; ago10: number | null; note: string } | null; badPrices: { s: string; d: string }[]; historyFrom: string }

const ARTBOARD = 1600;
export const V_CLS: Record<string, string> = { ATTACK: "is-attack", SELECTIVE: "is-selective", DEFENSIVE: "is-defensive", "STAND ASIDE": "is-aside" };
export const V_PLAIN: Record<string, string> = { ATTACK: "Breadth is broad and rising: full size, take breakouts.", SELECTIVE: "Most checks pass: trade the strongest groups only, normal size.", DEFENSIVE: "Half the checks fail: small size, only the best setups.", "STAND ASIDE": "Breadth is weak: protect capital, few or no new trades." };
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: { stopPropagation: () => void }) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
function useZoom() { const c = () => ({ z: 1, h: window.innerHeight }); const [s, set] = useState(c); useEffect(() => { const f = () => set(c()); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []); return s; }
const dm = (d: string) => `${d.slice(8)}/${d.slice(5, 7)}`;
const shade = (p: number | null | undefined) => (p == null ? "" : p >= 90 ? "is-hi" : p <= 10 ? "is-lo" : "");
const COUNT_WORD: Record<string, string> = { up4: "up 4%+ on higher volume", dn4: "down 4%+ on higher volume", q25up: "up 25%+ in a quarter (from the 65-day low)", q25dn: "down 25%+ in a quarter (from the 65-day high)", m25up: "up 25%+ in a month (from the 20-day low)", m25dn: "down 25%+ in a month (from the 20-day high)", nh: "new 52-week closing high", nl: "new 52-week closing low" };

type Ser = (number | null)[];
interface Hist { d: string[]; adv: Ser; dec: Ser; ad: Ser; ad10: Ser; up4: Ser; dn4: Ser; r10: Ser; a20: Ser; a50: Ser; a200: Ser; nh: Ser; nl: Ser; nhnl: Ser; nhnl10: Ser; tt: Ser; q25up: Ser; q25dn: Ser; q25net: Ser; n500: Ser; sc250: Ser; events: { d: string; t: string }[] }
interface Kpi { k: string; label: string; v: number | null; unit: string; pct: number | null; d5: number | null; spark: Ser; sub: string | null }
interface Ann { k: string; d: string; v: number | null; t: string }
type Dash = MonitorData & { hist: Hist; bands: Record<string, { p10: number; p50: number; p90: number }>; kpis: Kpi[]; secHeat: { d: string[]; rows: { sector: string; n: number; v: Ser }[] }; ann: Ann[] };
const RANGES: [string, number][] = [["3M", 63], ["6M", 126], ["1Y", 252], ["3Y", 756], ["ALL", 99999]];
const C_ = { get ink() { return NP.ink; }, get blue() { return NP.ink; }, get pink() { return NP.pink; }, get up() { return NP.up; }, get grey() { return Tc.g4; }, get band() { return Tc.sunken; }, get amber() { return Tc.g5; } };
const fmtN = (v: number | null | undefined, n = 0) => (v == null ? "–" : v.toFixed(n));
const sgn = (v: number | null | undefined, n = 0) => (v == null ? "–" : `${v > 0 ? "+" : ""}${v.toFixed(n)}`);

function Spark({ v }: { v: Ser; color?: string }) { return <F2Spark values={v} w={124} h={32} hero={false} title="120 sessions" />; }
function KpiTile({ k, pt, onOpen }: { k: Kpi; pt: PlainTile; onOpen: () => void }) {
  return (
    <div className="mk-kpi" {...act(onOpen)} title={`${pt.tip}${k.k !== "a50" && k.pct != null ? `. Higher than ${k.pct}% of all sessions since 2016` : ""}${k.sub ? `. ${k.sub}` : ""}. Click to jump to its chart.`}>
      <div className="mk-kl">{pt.label}</div>
      <div className="mk-kv"><b>{fmtN(k.v, k.k === "r10" ? 2 : 0)}{k.unit}</b></div>
      <Spark v={k.spark} />
      <div className="mk-range" aria-label={`${k.k === "a50" ? "Above the 50-day average today" : "position against normal"}: ${k.pct ?? "unknown"} of 100`}><em>weak</em><span className="mk-track"><span className="mk-dot" style={{ left: `${k.pct ?? 50}%` }} /></span><em>strong</em></div>
      <div className="mk-ks mk-plain">{pt.line}</div>
    </div>
  );
}

export function MarketScreen({ onNav }: { onNav: (t: string) => void }) {
  const marketState = usePeDoc<unknown>("market_state.json");
  const flow = usePeDoc<import("./FlowPanel").FlowPayload>("flow_panel.json");
  const [D, setD] = useState<Dash | null>(null); const [err, setErr] = useState<string | null>(null);
  const [slice, setSlice] = useState<Slice | null>(null); const edge = useEdge();
  const [cell, setCell] = useState<{ d: string; k: string } | null>(null); const [panel, setPanel] = useState<{ kind: "stock"; sym: string } | { kind: "theme"; name: string } | null>(null);
  const [labOpen, setLabOpen] = useState(() => takeLabIntent("market-breadth")); const [moveOpen, setMoveOpen] = useState(() => takeLabIntent("market-move")); const [learn, setLearn] = useState(false); const [range, setRange] = useState(252);
  const [setupOpen, setSetupOpen] = useState(() => new URLSearchParams(window.location.hash.split("?")[1]).get("panel") === "state");
  const [indexOpen, setIndexOpen] = useState(false);
  const [allOpen, setAllOpen] = useState(false);
  const [v2, setV2] = useState<{ ds: V2Docs["ds"]; cal: V2Docs["cal"]; fresh: unknown }>({ ds: null, cal: null, fresh: null });
  useEffect(() => { let live = true; Promise.all([loadJson<V2Docs["ds"]>("decision_strip.json"), loadJson<V2Docs["cal"]>("mood_calendar.json"), loadJson("freshness.json")]).then(([ds, cal, fresh]) => { if (live) setV2({ ds, cal, fresh }); }); return () => { live = false; }; }, []);
  const [clW, setClW] = useState<"1" | "5">("5"); const [clDir, setClDir] = useState<"up" | "dn">("up"); const [clOpen, setClOpen] = useState<Cluster | null>(null);
  const { h } = useZoom();
  useEffect(() => { fetch("/data/monitor.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setD).catch((e: unknown) => setErr(String(e))); }, []);
  useEffect(() => { fetch("/data/today_slice.json").then((r) => r.json()).then(setSlice).catch(() => undefined); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { if (panel) setPanel(null); else if (cell) setCell(null); else if (clOpen) setClOpen(null); else setLearn(false); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [panel, cell, clOpen]);
  const rowsBy = useMemo(() => new Map((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const themeBy = useMemo(() => new Map<string, Group>((slice?.groups.theme ?? []).map((g) => [g.name, g])), [slice]);
  const { regime, brake, ledger, snipes } = useRegimeEngine(); const flushOn = regime && (regime.state === "FLUSH" || regime.state === "STRIKE" || regime.state === "RECOVERY") ? regime.lastFlush ?? null : null;
  const opts = useMemo(() => (D ? buildOptions(D, range, flushOn) : null), [D, range, flushOn]);
  if (err) return <div className="sm-root"><div className="sm-empty">Market data did not load ({err}). Run web/tools/build_monitor.py.</div></div>;
  if (!D || !opts) return <div className="sm-root"><div className="sm-empty" aria-busy="true">Loading the market monitor.</div></div>;
  const V = D.verdict;
  const rootStyle = { minHeight: h, maxWidth: ARTBOARD, width: "100%", margin: "0 auto" } as CSSProperties;
  const openStock = (s: string) => setPanel({ kind: "stock", sym: s });
  const last30 = new Set(D.table.map((r) => r.d));
  const clickDay = (k: string) => (p: { name?: string; seriesName?: string }) => { const d = p.name; if (!d) return; const kk = k === "up4" && p.seriesName?.startsWith("4% down") ? "dn4" : k === "nh" && p.seriesName?.startsWith("new lows") ? "nl" : k; if (last30.has(d)) setCell({ d, k: kk }); };
  const jump = (id: string) => { const go = () => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" }); if (labOpen) go(); else { setLabOpen(true); setTimeout(go, 120); } };
  const openGroupChart = () => { setMoveOpen(true); window.setTimeout(() => document.getElementById("mk-move")?.scrollIntoView({ behavior: "smooth", block: "start" }), 120); };
  const cl = D.clusters[`${clDir}${clW}` as "up1"].slice(0, 12);
  const panelHead = (n: number, title: string, right: ReactNode, expert?: string) => <div className="mk-ph"><span className="mk-pn">{n}</span><b title={expert}>{title}</b><span className="mk-pr">{right}</span></div>;
  const last = <T,>(a: T[]) => a[a.length - 1];
  const Hh = D.hist;
  const HLg = HEADLINE[V.verdict] ?? HEADLINE["STAND ASIDE"]!; const say = regimeSay(regime, brake, ledger);
  const HL = say ? { head: say.head, todo: say.todo } : HLg;
  const currentState = engineStateModel(marketState.doc, null);
  const mDays = marketState.ready ? at(marketState.doc, "days_since_flush", "value") : null;
  const nA = Hh.a50.length; /* B2: the headline breadth is regime.breadthPct (regime.py), the number COMMAND / TODAY / MAP print. No canonical 5-session history exists yet, so the hollow "ago" bead is dropped rather than mixed in from the older monitor series (chart.a50 is a different universe rule). */ const a50Now = regime?.breadthPct ?? null; const typA50 = D.bands.a50?.p50 ?? null;
  /* 9 Nov repair: a special session (Muhurat, one hour) is flagged on the honesty line and in the two drawers whose counts need volume */
  const msSession = String(at(marketState.doc, "session") ?? "");
  const spT = specialSessions(v2.fresh)[msSession];
  const spToday = spT ? `${dayLabel(msSession)} was a ${spT.kind.toLowerCase() === "muhurat" ? "Muhurat" : "special"} session${spT.minutes === 60 ? ", one hour" : ""}: volume not compared` : null;
  const spFace = spT ? `${spT.minutes === 60 ? "one-hour " : ""}${spT.kind.toLowerCase() === "muhurat" ? "Muhurat" : "special session"}` : null;
  const spNote = spToday ? <p className="mk2-cap" data-el="MK2-SPECIAL-NOTE">{spToday}. Counts that need volume (4% moves on higher volume) are not comparable for that session.</p> : null;
  /* v2 face (overhaul v2 grammar pass): MarketV2Face answers on the face; every v1 panel below lives in a "Read more" drawer, unchanged. */
  const explainText = marketV2Explain(typeof at(marketState.doc, "breadth", "universe", "value") === "number" ? Number(at(marketState.doc, "breadth", "universe", "value")) : null);
  const drawers = (
        <div className="mk2-more" data-el="MK2-MORE">
        <details className="mk-lab mk-evidence"><summary>Why this state</summary>
          <div className="mk-weather-grid mk2-old-state">
          <StateCard pct={a50Now} sessions={Hh.d} lastFlush={regime?.lastFlush} phase={regime?.state ?? null} marketState={marketState.doc}>
            <h1><HoverTerm term={`Older headline: ${HL.head}`} detail={`${V.verdict}: ${V.inputs.filter(i => i.ok).length} of 4 checks. ${V_PLAIN[V.verdict] ?? ""}. Older regime: ${regime?.label ?? regime?.state ?? "not read"}; day ${mDays ?? "not read"} after the flush.`}>{stateSentence(marketState.doc)}</HoverTerm></h1>
            <p className="mk-size"><HoverTerm term="Size guidance" detail={`${brake?.reason ?? "Size brake not read"}. Current engine headline: ${currentState?.head ?? "not read"}. Current engine explanation: ${routerSentence(marketState.doc) ?? "not read"}. Older call: ${HL.todo}`}>{sizeWord(snipes?.sizeMultiplier ?? (brake?.active == null ? null : brake.active ? brake.strikeMultiplier ?? 0.5 : 1), brake)}</HoverTerm></p>
            <div className="mk-mood"><HoverTerm term="router state" detail={`${currentState?.tests.map(t => `${t.label}: ${t.word}`).join("; ") ?? "Router tests not read"}. Current state: ${at(marketState.doc,"router","state","value") ?? "not read"}. ${routerSentence(marketState.doc) ?? "Trend explanation not read"}`}>{moodWord(String(at(marketState.doc,"router","state","value") ?? "not read"))}</HoverTerm>
              <HoverTerm term="INDIA VIX" detail={`${typeof at(marketState.doc,"vix","close","value") === "number" ? Number(at(marketState.doc,"vix","close","value")).toFixed(1) : "VIX not read"}, higher than ${at(marketState.doc,"vix","pctile_1y","value") ?? "not read"}% of the last year's sessions; the older rule called anything under 18 calm. Display thirds: calm / normal / high; never a sizing rule.`}>Nerves: {typeof at(marketState.doc,"vix","pctile_1y","value") !== "number" ? "not read" : Number(at(marketState.doc,"vix","pctile_1y","value")) < 33 ? "calm" : Number(at(marketState.doc,"vix","pctile_1y","value")) > 67 ? "high" : "normal"}<Band value={typeof at(marketState.doc,"vix","pctile_1y","value") === "number" ? Number(at(marketState.doc,"vix","pctile_1y","value")) : null} label="Market nerves: calm / normal / high versus its own year" /></HoverTerm>
            </div>
            <p>{moodLabel(String(at(marketState.doc,"router","state","value") ?? "not read"))}</p>
            <p className="mk-governance"><HoverTerm term="Context, not a trigger" detail={`${flow.doc?.governance_banner ?? "Governance banner not read"}; stamps L0?L2 state vector; never gates or sizes trades`}>These panels describe the weather. They never pick a stock or change your size.</HoverTerm></p>
          </StateCard>
          </div>
          <p className="mk2-cap">{explainer("market")}</p>
          <div className="mk-lamps">{V.inputs.map(i => <HoverTerm key={i.k} term={i.label} detail={i.val}>{i.ok ? "✓" : "✗"} {i.label}</HoverTerm>)}</div>
          <p><HoverTerm term={V.verdict} detail={`Since ${V.since}; ${V.sessions} sessions; ${V.calmK} consecutive sessions to change; ${V.flipsPerYear} changes per year since 2016. Raw checks: ${V.raw}`}>Older rule’s call: {V.verdict === "ATTACK" ? "broad and rising" : V.verdict === "SELECTIVE" ? "be selective" : V.verdict === "DEFENSIVE" ? "be defensive" : "stand aside"}</HoverTerm></p>
          <ul>{currentState?.tests.map(t => <li key={t.label}><HoverTerm term={t.label} detail={t.word}>{t.pass === true ? "✓" : t.pass === false ? "✗" : "–"} {t.label.replace(/\s*\(R\d+\)/g, "").replace(/Post-flush/gi,"After-washout")}: {t.word === "UNDER_TEST" ? verdictWord(t.word) : t.word}</HoverTerm></li>)}</ul>
          <ul>{D.changed.map(text => <li key={text}>{text}</li>)}</ul>
        </details>
        <details className="mk-lab mk-evidence" open={setupOpen} onToggle={e => setSetupOpen(e.currentTarget.open)}><summary title={`${verdictWord("UNDER_TEST", String(at(marketState.doc,"router","state","value") ?? ""))} · attention only`}>Which setups fire today</summary>{setupOpen && <MarketEngineBlock onOpenGroupChart={openGroupChart} />}</details>
        <details className="mk-lab mk-evidence" onToggle={e => setIndexOpen(e.currentTarget.open)}><summary>Index lines</summary>
        {indexOpen && <>
        <div className="mk-rangebar"><span className="mk-bl" title={`${Hh.d[0]} to ${last(Hh.d)}`}>CHARTS</span><details className="mk-how"><summary>how to read</summary><p>Grey band = the usual range (10th to 90th percentile since 2016). The crosshair is shared across charts. Drag inside a chart to zoom all of them.</p></details>
          <div className="sm-seg" role="group" aria-label="Range">{RANGES.map(([l, n]) => <span key={l} className={n === range ? "is-selected" : ""} aria-pressed={n === range} {...act(() => setRange(n))}>{l}</span>)}</div></div>


        <section className="mk-grid" aria-label="Nifty chart">
          <div className="mk-panel mk-wide" id="mk-n500">{panelHead(1, V.inputs.find((i) => i.k === "index")?.ok ? "The Nifty 500 is in an uptrend" : "The Nifty 500 is not in an uptrend", <><span className="mk-key">Nifty 500 {fmtN(last(Hh.n500), 0)}</span><span className="mk-key">Smallcap 250 {fmtN(last(Hh.sc250), 0)}</span></>)}<Nifty500Chart H={Hh} range={range} flushOn={flushOn} /></div>
        </section>
        </>}
        </details>
        <details className="mk-lab" open={labOpen} onToggle={(e) => setLabOpen((e.currentTarget as HTMLDetailsElement).open)}>
          <summary title="Six numbers and five breadth charts, for when you want the evidence">Breadth in detail</summary>
          {labOpen && <>{spNote}
        <BreadthRiverPanel compact currentPct={a50Now} typical={typA50} />
        <section className="mk-kpis" aria-label="Key numbers">{D.kpis.map((k0) => { /* B2: the breadth tile is regime.breadthPct too. Its old history, percentile and "typical" belong to a different universe rule, so they are dropped for this tile and the words use the gauge zones (weak under 40, strong over 60). */ const k = k0.k === "a50" && regime?.breadthPct != null ? { ...k0, v: regime.breadthPct, pct: Math.round(regime.breadthPct), spark: [], d5: null, sub: "" } : k0; return <KpiTile key={k.k} k={k} pt={plainTile(k, Hh as unknown as Record<string, (number | null)[]>, k0.k === "a50" && regime?.breadthPct != null ? null : typA50, last as (a: (number | null)[]) => number | null | undefined)} onOpen={() => jump("mk-" + k.k)} />; })}</section>
            <section className="mk-grid" aria-label="Breadth charts">
          <div className="mk-panel" id="mk-ad10">{panelHead(4, "STOCKS RISING VS FALLING EACH DAY", <>10-day net <b className={(last(Hh.ad10) ?? 0) >= 0 ? "up" : "down"}>{sgn(last(Hh.ad10))}</b></>)}<EChart group="mk" height={200} option={opts.ad} /></div>
          <div className="mk-panel" id="mk-r10">{panelHead(5, "BIG UP DAYS VS BIG DOWN DAYS (4%+ MOVES)", <>10-day ratio <b>{fmtN(last(Hh.r10), 2)}</b> · click a bar for names</>)}<EChart group="mk" height={150} option={opts.m4} onEvents={{ click: clickDay("up4") }} /><EChart group="mk" height={56} option={opts.m4r} /></div>
          <div className="mk-panel" id="mk-a50">{panelHead(6, "STOCKS IN AN UPTREND: ABOVE THEIR 20 / 50 / 200-DAY AVERAGE", <><span className="mk-key"><i style={{ background: C_.blue }} />20d {fmtN(last(Hh.a20))}%</span><span className="mk-key"><i style={{ background: C_.ink }} />50d {fmtN(last(Hh.a50))}%</span><span className="mk-key"><i style={{ background: C_.amber }} />200d {fmtN(last(Hh.a200))}%</span></>)}<EChart group="mk" height={200} option={opts.dma} /></div>
          <div className="mk-panel" id="mk-nhnl10">{panelHead(7, "STOCKS AT YEARLY HIGHS VS YEARLY LOWS", <>10-day net <b className={(last(Hh.nhnl10) ?? 0) >= 0 ? "up" : "down"}>{sgn(last(Hh.nhnl10))}</b> · click a bar for names</>)}<EChart group="mk" height={200} option={opts.hl} onEvents={{ click: clickDay("nh") }} /></div>
          <div className="mk-panel" id="mk-tt">{panelHead(8, "STOCKS IN A HEALTHY LONG UPTREND", <>today <b>{fmtN(last(Hh.tt), 1)}%</b> &middot; Leaders board rules</>)}<EChart group="mk" height={200} option={opts.tt} /></div>
          <div className="mk-panel" id="mk-q25net">{panelHead(9, "STOCKS UP 25%+ VS DOWN 25%+ IN 3 MONTHS", <><span className="mk-key"><i style={{ background: C_.blue }} />up {fmtN(last(Hh.q25up))}</span><span className="mk-key"><i style={{ background: C_.pink }} />down {fmtN(last(Hh.q25dn))}</span></>)}<EChart group="mk" height={200} option={opts.q25} onEvents={{ click: clickDay("q25up") }} /></div>
            </section>
          <OldTable D={D} onCell={setCell} /></>}
        </details>
        <details id="mk-move" className="mk-lab" open={moveOpen} onToggle={(e) => setMoveOpen((e.currentTarget as HTMLDetailsElement).open)}>
          <summary title="Which sectors and themes have the most stocks in an uptrend, and where the 4% movers are">Where the move is</summary>
          {moveOpen && spNote}
          {moveOpen && <section className="mk-grid" aria-label="Where the move is">
          <div className="mk-panel" id="mk-sector">{panelHead(2, "SECTORS: SHARE OF STOCKS IN AN UPTREND, LAST 30 DAYS", <>darker = more stocks above</>)}<SectorHeat D={D} slice={slice} /></div>
          <div className="mk-panel" id="mk-clusters">{panelHead(3, "WHICH THEMES HAVE THE BIG MOVERS?", <><span className="sm-seg mk-mini" role="group" aria-label="Direction">{(["up", "dn"] as const).map((k) => <span key={k} className={k === clDir ? "is-selected" : ""} aria-pressed={k === clDir} {...act(() => setClDir(k))}>{k === "up" ? "up 4%" : "down 4%"}</span>)}</span><span className="sm-seg mk-mini" role="group" aria-label="Window">{(["1", "5"] as const).map((k) => <span key={k} className={k === clW ? "is-selected" : ""} aria-pressed={k === clW} {...act(() => setClW(k))}>{k === "1" ? "today" : "5 sessions"}</span>)}</span></>)}
            <ClusterRows cl={cl} dir={clDir} w={clW} onOpen={setClOpen} />
            {!cl.length && <div className="sm-empty">No theme had 2+ stocks moving 4%.</div>}</div>
        </section>}
        </details>
        <details className="mk-lab mk-evidence" onToggle={e => setAllOpen(e.currentTarget.open)}><summary>Read all values</summary>{allOpen && <>
          <FlowPanel data={flow.doc} />
          <MarketGauges ms={marketState.doc} />
          <StockBehaviour docs={[marketState.doc, flow.doc, D]} />
        </>}</details>
        <details className="mk-lab mk-evidence" open={learn} onToggle={e => setLearn(e.currentTarget.open)}><summary>Learn</summary>{learn && <Learn D={D} inline onClose={() => setLearn(false)} />}</details>
        </div>
  );
  const footer = (
        <div className="sm-footer mk2-footer" title={`Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Computed from end-of-day NSE data (${D.universe.rule}); percentiles compare with every session since 2016.`}>Analytics, not advice</div>
  );
  const overlays = (<>
      {cell && <NamesDrawer cell={cell} D={D} onClose={() => setCell(null)} onStock={openStock} />}
      {clOpen && <ClusterDrawer c={clOpen} dir={clDir} w={clW} onClose={() => setClOpen(null)} onStock={openStock} onTheme={themeBy.has(clOpen.theme) ? () => setPanel({ kind: "theme", name: clOpen.theme }) : undefined} />}
      {panel && (
        <div className="np-scrim" onClick={() => setPanel(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={"sym" in panel ? panel.sym : panel.name} onClick={(e) => e.stopPropagation()}>
            {!edge || !slice ? <div className="sm-empty">Loading…</div> : panel.kind === "theme" ? (() => { const g = themeBy.get(panel.name)!;
              return <EdgeThemeDrawer parents={{ ind: g.ind ?? undefined, sector: g.sector ?? undefined }} kind="theme" name={panel.name} t={edge.themes[panel.name]} edge={edge} rowsBy={rowsBy} members={g.members}
                meta={`${g.sector} › ${g.ind} · ${g.count} stocks`} onStock={openStock} onClose={() => setPanel(null)} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />; })()
              : <EdgeStockDrawer sym={panel.sym} r={rowsBy.get(panel.sym)} e={edge.stocks[panel.sym]} edge={edge} rowsBy={rowsBy} onClose={() => setPanel(null)}
                onGroup={(n) => { if (themeBy.has(n)) setPanel({ kind: "theme", name: n }); }} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />}
          </div>
        </div>)}
  </>);
  /* clean look (12 Nov 2026): the same documents and the same lib functions drawn natively in the DESK's language (MarketClean.tsx);
     the classic drawers, footer and overlays are handed in unchanged. This component stays the classic look. */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="market-clean" data-look="clean">
      <div className="sm-root"><Masthead current="market" onNav={onNav} /></div>
      <HonestyLine screen="market" what="where the market is" doText={spFace ? `read before sizing · ${spFace}` : "read before sizing"} />
      <MarketClean docs={{ ms: marketState.doc, ds: v2.ds, cal: v2.cal, mon: D, flow: flow.doc, fresh: v2.fresh }} explain={explainText} drawers={drawers} footer={footer} onNav={onNav} />
      <div className="sm-root ip-root ep-root mm-root mk-root mk-overhaul mk2-root mc-overlays">{overlays}</div>
    </div>);
  return (
    <div className="sm-root ip-root ep-root mm-root mk-root mk-overhaul mk2-root" style={rootStyle}>
      <Masthead current="market" onNav={onNav} />
      <HonestyLine screen="market" what="where the market is" doText={spFace ? `read before sizing · ${spFace}` : "read before sizing"} />
      <MarketV2Face docs={{ ms: marketState.doc, ds: v2.ds, cal: v2.cal, mon: D, flow: flow.doc, fresh: v2.fresh }} />
      <p className="coherence-explainer mk2-explain" data-explains="market">{explainText}</p>
      <div>
        {drawers}
        {footer}
      </div>

      {overlays}
    </div>
  );
}

/* ---------- ECharts options: one shared x (dates), linked via group "mk"; band = p10..p90 since 2016; direct labels at the right edge ---------- */
function buildOptions(D: Dash, range: number, flushOn: string | null = null) {
  const H = D.hist, n = H.d.length, start = Math.max(0, 100 - (range / n) * 100), B = D.bands;
  const zoom = [{ type: "inside", start, end: 100, zoomOnMouseWheel: false, moveOnMouseWheel: false, moveOnMouseMove: false }];
  const grid = { left: 58, right: 78, top: 14, bottom: 24 };
  const xAxis = { type: "category", data: H.d, boundaryGap: true, axisLabel: { hideOverlap: true, interval: (i: number) => i > 0 && H.d[i]!.slice(5, 7) !== H.d[i - 1]!.slice(5, 7), formatter: (v: string) => (v.slice(5, 7) === "01" ? v.slice(0, 4) : ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(v.slice(5, 7)) - 1]!) }, axisPointer: { show: true, type: "line", lineStyle: { color: NP.blue, width: 1 } } };
  const tooltip = { trigger: "axis", axisPointer: { type: "line" }, confine: true, valueFormatter: (v: number | null) => (v == null ? "–" : String(Math.round(v * 100) / 100)) };
  const band = (k: string, label = "usual range") => (B[k] ? { silent: true, itemStyle: { color: C_.band }, label: { show: true, position: "insideTopLeft", color: Tc.g4, fontSize: 11, formatter: label }, data: [[{ yAxis: B[k]!.p10 }, { yAxis: B[k]!.p90 }]] } : undefined);
  const endLabel = (txt: (v: number) => string, color: string) => ({ show: true, formatter: (p: { value: number }) => txt(p.value), color, fontWeight: 700, fontSize: 11, distance: 6 });
  const ann = (k: string, color = NP.ink) => ({ symbol: "pin", symbolSize: 0, label: { show: true, formatter: "{b}", color, backgroundColor: NP.paper, borderColor: color, borderWidth: 1, padding: [1, 3], fontSize: 11, position: "top", distance: 4 },
    data: D.ann.filter((a) => a.k === k && a.v != null).slice(-1).map((a) => ({ name: a.t, coord: [a.d, a.v], label: { offset: [-62, -6] } })) });
  const neg = (a: Ser) => a.map((x) => (x == null ? null : -x));
  const base = (o: Record<string, unknown>) => ({ animation: false, grid, xAxis, tooltip, dataZoom: zoom, ...o });
  const line = (name: string, data: Ser, color: string, extra: Record<string, unknown> = {}) => ({ name, type: "line", data, showSymbol: false, lineStyle: { color, width: 1.6 }, itemStyle: { color }, ...extra });
  const bars = (name: string, data: Ser, color: string, extra: Record<string, unknown> = {}) => ({ name, type: "bar", data, itemStyle: { color }, barCategoryGap: "10%", large: true, stack: "s", ...extra });
  const ev = (t: string) => H.events.filter((e) => e.t === t).map((e) => { const i = H.d.indexOf(e.d); return i >= 0 ? [e.d, H.n500[i]] : null; }).filter(Boolean);
  return {
    ad: base({ yAxis: { type: "value", splitNumber: 3 }, series: [bars("rising", H.adv, Tc.up), bars("falling", neg(H.dec), Tc.down), line("net, 10-day avg", H.ad10, C_.ink, { markArea: band("ad10"), markPoint: ann("ad10"), endLabel: endLabel((v) => sgn(v), C_.ink) })] }),
    m4: base({ yAxis: { type: "value", splitNumber: 3 }, series: [bars("4% up", H.up4, C_.blue), bars("4% down", neg(H.dn4), C_.pink)] }),
    /* MK6 ratio: its own panel under the bars (one axis each, shared crosshair through the mk group) */
    m4r: base({ yAxis: { type: "value", splitNumber: 2 }, series: [line("10-day ratio", H.r10, C_.ink, { markArea: band("r10"), markPoint: ann("r10"), markLine: { silent: true, symbol: "none", lineStyle: { color: C_.ink, type: "dashed" }, label: { formatter: "ratio 1", position: "insideStartTop", color: C_.ink, fontSize: 11 }, data: [{ yAxis: 1 }] }, endLabel: endLabel((v) => `ratio ${v.toFixed(2)}`, C_.ink) })] }),
    dma: base({ yAxis: { type: "value", min: 0, max: 100, splitNumber: 4, axisLabel: { formatter: "{value}%" } }, series: [
      line("above 20-day", H.a20, C_.blue, { lineStyle: { color: C_.blue, width: 1.1, opacity: 0.8 } }),
      line("above 50-day", H.a50, C_.ink, { lineStyle: { color: C_.ink, width: 1.8 }, endLabel: endLabel((v) => `50d ${v.toFixed(0)}%`, C_.ink), markArea: band("a50", "usual range (50d)"), markPoint: ann("a50", C_.ink) }),
      line("above 200-day", H.a200, C_.amber, { endLabel: endLabel((v) => `200d ${v.toFixed(0)}%`, C_.amber) })] }),
    hl: base({ yAxis: { type: "value", splitNumber: 3 }, series: [bars("new highs", H.nh, C_.blue), bars("new lows", neg(H.nl), C_.pink), line("net, 10-day avg", H.nhnl10, C_.ink, { markArea: band("nhnl10"), markPoint: ann("nhnl10"), endLabel: endLabel((v) => sgn(v), C_.ink) })] }),
    tt: base({ yAxis: { type: "value", min: 0, splitNumber: 3, axisLabel: { formatter: "{value}%" } }, series: [line("trend template %", H.tt, C_.blue, { areaStyle: { color: Tc.skyTint }, markArea: band("tt"), markPoint: ann("tt"), endLabel: endLabel((v) => `${v.toFixed(1)}%`, C_.blue) })] }),
    q25: base({ yAxis: { type: "value", splitNumber: 3 }, series: [line("up 25% in a quarter", H.q25up, C_.blue, { endLabel: endLabel((v) => `up ${v.toFixed(0)}`, C_.blue), markArea: band("q25up") }), line("down 25% in a quarter", H.q25dn, C_.pink, { endLabel: endLabel((v) => `down ${v.toFixed(0)}`, C_.pink), markPoint: ann("q25net", C_.pink) })] }),
  };
}
/* Nifty 500 vs Smallcap 250: lieflat F2 Hairline Line. One shared scale (both rebased to 100 at the start of the range, no second axis); the days that carry a market event are the only dots
   (strong buying day = blue triangle up, buying confirmed = blue dot, heavy selling day = ink triangle down: shape carries the meaning, not hue). */
function Nifty500Chart({ H, range, flushOn }: { H: Hist; range: number; flushOn: string | null }) {
  const n = H.d.length, from = Math.max(0, n - range), d = H.d.slice(from), a = H.n500.slice(from), b = H.sc250.slice(from);
  const k0 = a.findIndex((v, i) => v != null && b[i] != null), a0 = k0 >= 0 ? a[k0]! : 1, b0 = k0 >= 0 ? b[k0]! : 1;
  const reb = (v: number | null, base: number) => (v == null ? null : (v / base) * 100);
  const events: F2Event[] = H.events.map((e): F2Event | null => { const i = d.indexOf(e.d); if (i < 0) return null;
    return e.t === "THRUST" ? { i, shape: "up", title: `${e.d}: strong buying day (4% breadth thrust)` } : e.t === "FTD" ? { i, shape: "dot", title: `${e.d}: buying confirmed (follow-through day)` } : e.t === "DIST" ? { i, shape: "down", title: `${e.d}: heavy selling day (distribution)` } : null; }).filter((x): x is F2Event => x != null);
  const fi = flushOn ? d.indexOf(flushOn) : -1;
  const lastA = [...a].reverse().find((v) => v != null) ?? null, lastB = [...b].reverse().find((v) => v != null) ?? null;
  const chA = lastA != null ? (lastA / a0 - 1) * 100 : null, chB = lastB != null ? (lastB / b0 - 1) * 100 : null;
  const sg = (v: number | null) => (v == null ? "–" : `${v >= 0 ? "▲ +" : "▼ −"}${Math.abs(v).toFixed(1)}%`);
  return (
    <ChartCard id="F2" title={`Over this range the Nifty 500 is ${sg(chA)} and the Smallcap 250 is ${sg(chB)}`} sub={`both lines start at 100 on ${d[Math.max(0, k0)] ?? "–"} · ▲ strong buying day · ● buying confirmed · ▼ heavy selling day · ${d[0]} to ${d[d.length - 1]}`} src="Hairline line · NSE end-of-day index closes · Nifty 500, Smallcap 250">
      <F2HairlineLine dates={d} height={230} dots="events" events={events} peaks={0} band={fi >= 0 ? { i0: fi, i1: Math.min(d.length - 1, fi + 2), label: `${face("FLUSH")} → ${face("STRIKE")}` } : undefined}
        series={[{ key: "n500", label: "Nifty 500", values: a.map((v) => reb(v, a0)), raw: a, rawFmt: (v) => Math.round(v).toLocaleString("en-IN"), hero: true }, { key: "sc", label: "Smallcap 250", values: b.map((v) => reb(v, b0)), raw: b, rawFmt: (v) => Math.round(v).toLocaleString("en-IN") }]}
        fmt={(v) => `${v >= 100 ? "+" : "−"}${Math.abs(v - 100).toFixed(0)}%`} label="Nifty 500 and Smallcap 250 rebased to 100" />
    </ChartCard>
  );
}

/* Sector breadth: lieflat F10 Dot Heat. Row = sector, column = session, dot area = share of its stocks above their 50-day average (0 to 100). */
function SectorHeat({ D, slice }: { D: Dash; slice: { rows: { s?: string; ind?: string | null }[] } | null }) {
  /* a switchboard cell on the same screen (HoverBus setup:<ID>) dims the sectors that hold none of its fired stocks */
  const bus = useHoverGroup();
  const holdingSet = bus.groupId?.startsWith("setup:") ? sectorsHolding(slice?.rows, bus.members) : null;
  const holding = bus.groupId?.startsWith("setup:") ? holdingSet : null;
  return <SectorStrip S={D.secHeat} holding={holding} />;
}

/* Themes with the big movers: lieflat F5 Tick Rows, one tick = one stock. */
function ClusterRows({ cl, dir, w, onOpen }: { cl: Cluster[]; dir: "up" | "dn"; w: "1" | "5"; onOpen: (c: Cluster) => void }) {
  const arrow = dir === "up" ? "▲" : "▼";
  return (
    <ChartCard id="F5" title={cl.length ? `${cl.length} themes have 2+ stocks moving ${dir === "up" ? "up" : "down"} 4% on more volume ${w === "1" ? "today" : "this week"}; ${cl[0]!.theme} leads with ${cl[0]!.n}` : "No theme had 2+ stocks moving 4%"} sub={`one tick = one stock · ${arrow} = ${dir === "up" ? "up" : "down"} 4% on higher volume · ${w === "1" ? "today" : "last 5 sessions"} · click a row for the names`} src="Tick rows · NSE end-of-day movers by theme">
      <F5TickRows rows={cl.map((c) => ({ key: c.theme, label: c.theme, value: c.n, title: `${c.theme}: ${c.n} of ${c.size} stocks\n${c.names.slice(0, 8).map((x) => `${x[0]} ${x[1] != null ? (x[1] > 0 ? "+" : "") + x[1] + "%" : ""}`).join("\n")}`, end: `${arrow} ${c.n} · ${c.names.slice(0, 2).map((x) => x[0]).join(", ")}${c.names.length > 2 ? "…" : ""}` }))}
        labelW={236} labelMax={30} rowH={26} endRoom={190} onRow={(k) => { const c = cl.find((x) => x.theme === k); if (c) onOpen(c); }} />
    </ChartCard>
  );
}

function ClusterDrawer({ c, dir, w, onClose, onStock, onTheme }: { c: Cluster; dir: string; w: string; onClose: () => void; onStock: (s: string) => void; onTheme?: () => void }) {
  return (
    <div className="np-scrim" onClick={onClose}>
      <div className="sm-drawer ed-drawer mm-names" role="dialog" aria-modal="true" aria-label={c.theme} onClick={(e) => e.stopPropagation()}>
        <div className="mm-nh"><div><div className="ep-kl">{dir === "up" ? "UP" : "DOWN"} 4% ON HIGHER VOLUME · {w === "1" ? "TODAY" : "LAST 5 SESSIONS"}</div><h2>{c.theme}: {c.n} of {c.size} stocks</h2>{c.ph && <div className="mm-iv">Map phase: {c.ph}</div>}</div><button type="button" className="ed-close" onClick={onClose} aria-label="Close">CLOSE ✕</button></div>
        <div className="mm-chips">{c.names.map(([s, v, d]) => <span key={s + d} className={"mm-chip " + ((v ?? 0) >= 0 ? "up" : "down")} {...act(() => onStock(s))}><b>{s}</b> {pct(v)} <i>{d.slice(8)}/{d.slice(5, 7)}</i></span>)}</div>
        {onTheme && <p><span className="ip-learn" {...act(onTheme)}>OPEN THE THEME PANEL ▸</span></p>}
      </div>
    </div>
  );
}
function OldTable({ D, onCell }: { D: MonitorData; onCell: (c: { d: string; k: string }) => void }) {
  const T = D.table;
  const num = (r: Row, k: keyof Row & string, cls = "") => <td className={"mm-c " + cls + " " + shade(r.pct[k])} {...act(() => onCell({ d: r.d, k }))}><u>{r[k] as number}</u></td>;
  return (
    <section className="mm-sec" aria-label="Daily table">
      <h3 className="mm-h">The last 30 sessions · click any count for the stocks · ink = top 10% of days since 2016, pink = bottom 10%</h3>
      <div className="mm-tw"><table className="mm-tbl">
        <thead><tr><th>date</th><th>Nifty 500</th><th>up / down</th><th>4% up</th><th>4% down</th><th>ratio 5d · 10d</th><th>25% qtr up</th><th>25% qtr down</th><th>25% month up</th><th>25% month down</th><th>% above 40d</th><th>50d</th><th>200d</th><th>52w highs</th><th>52w lows</th><th>day</th></tr></thead>
        <tbody>{T.map((r) => <tr key={r.d}><td className="mm-d">{r.d.slice(8)}/{r.d.slice(5, 7)}</td><td className={(r.n500r ?? 0) >= 0 ? "up" : "down"}>{pct(r.n500r, 2)}</td><td>{r.adv} / {r.dec}</td>
          {num(r, "up4", "up")}{num(r, "dn4", "down")}<td className={shade(r.pct.r10)}>{r.r5?.toFixed(2) ?? "–"} · <b>{r.r10?.toFixed(2) ?? "–"}</b></td>
          {num(r, "q25up", "up")}{num(r, "q25dn", "down")}{num(r, "m25up", "up")}{num(r, "m25dn", "down")}
          <td className={shade(r.pct.a40)}>{r.a40.toFixed(0)}</td><td className={shade(r.pct.a50)}>{r.a50.toFixed(0)}</td><td className={shade(r.pct.a200)}>{r.a200.toFixed(0)}</td>{num(r, "nh", "up")}{num(r, "nl", "down")}
          <td>{r.tags.map((t) => <span key={t} className={"mm-tag is-" + t.toLowerCase()}>{t}</span>)}</td></tr>)}</tbody>
      </table></div>
    </section>
  );
}

function NamesDrawer({ cell, D, onClose, onStock }: { cell: { d: string; k: string }; D: MonitorData; onClose: () => void; onStock: (s: string) => void }) {
  const [J, setJ] = useState<Record<string, Name[]> | null | "none">(null);
  useEffect(() => { setJ(null); fetch(`/data/monitor_days/${cell.d}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then(setJ).catch(() => setJ("none")); }, [cell.d]);
  const L = J && J !== "none" ? (J[cell.k] ?? []) : [];
  const by = new Map<string, Name[]>(); for (const n of L) { const t = n[2] ?? "(no theme)"; by.set(t, [...(by.get(t) ?? []), n]); }
  const groups = [...by.entries()].sort((a, b) => b[1].length - a[1].length);
  const row = D.table.find((r) => r.d === cell.d);
  return (
    <div className="np-scrim" onClick={onClose}>
      <div className="sm-drawer ed-drawer mm-names" role="dialog" aria-modal="true" aria-label="Stocks behind the count" onClick={(e) => e.stopPropagation()}>
        <div className="mm-nh"><div><div className="ep-kl">{cell.d}</div><h2>{L.length} stocks {COUNT_WORD[cell.k]}</h2>{row && <div className="mm-iv">{row.n} stocks in the universe that day &middot; % shown = {cell.k.startsWith("q25") || cell.k.startsWith("m25") ? "move over the window" : "the day’s move"}</div>}</div><button type="button" className="ed-close" onClick={onClose} aria-label="Close">CLOSE ✕</button></div>
        {J === null && <div className="sm-empty">Loading names.</div>}{J === "none" && <div className="sm-empty">No names saved for this day.</div>}
        <div className="mm-ng">{groups.map(([t, ns]) => <div key={t} className="mm-ngr"><div className="mm-ngt"><b>{t}</b> <em>{ns.length}</em></div><div className="mm-chips">{ns.map(([s, v]) => <span key={s} className={"mm-chip " + ((v ?? 0) >= 0 ? "up" : "down")} {...act(() => onStock(s))}><b>{s}</b> {pct(v)}</span>)}</div></div>)}</div>
      </div>
    </div>
  );
}

function Learn({ D, onClose, inline = false }: { D: MonitorData; onClose: () => void; inline?: boolean }) {
  const R = D.rules, V = D.verdict, st = D.events.stats;
  const items: [string, string][] = [
    ["The universe", `${D.universe.rule}. Today ${D.universe.n} stocks; since ${D.historyFrom.slice(0, 4)} between ${D.universe.minN} and ${D.universe.maxN}. Prices are adjusted for splits and bonuses (${D.universe.splitEvents} found). A one-day move beyond 20% that no split or bonus explains is treated as a bad price: it is left out of that day's counts and of any window that contains it.`],
    ["4% up / down", `A stock closing ${R.move4 * 100}% or more above (below) the previous close on more volume than the previous day (Stockbee). A cluster of 4% movers in one theme often marks a theme starting to move. A breadth thrust is a day whose 4% up count is in the top 3% of days since ${D.historyFrom.slice(0, 4)} (${D.thrustUp4Pct}% of the universe or more).`],
    ["5- and 10-day ratio", "4% up days divided by 4% down days over 5 and 10 sessions. Above 1: buyers are pushing harder than sellers; above 2 is unusually one-sided."],
    ["25% in a quarter / month", "Stocks up 25% or more from their lowest close of the last 65 (20) sessions, or down 25% from the highest. Stockbee uses the quarter count as the main trend gauge: when 25% risers outnumber 25% fallers, the market is in an up phase."],
    ["% above the 40/50/200-day", "The share of stocks closing above their own 40, 50 or 200-day average. The 40-day share is Stockbee's T2108: under 20% is a washout, which often comes near lows; over 70% is stretched. Dots on the chart mark turns: the line reversed by 10 points or more."],
    ["52-week highs and lows", "A close above (below) every close of the previous 252 sessions. The 10-day average of highs minus lows matters more than any one day; a falling line while still above zero means fewer breakouts."],
    ["Follow-through day", `After the Nifty 500 closes at a 25-session low, a rally attempt starts on the first up day. On day 4 or later, a gain of ${R.ftdMin}% or more on higher volume than the day before confirms it (O'Neil). An undercut of the low restarts the count.`],
    ["Distribution day", `The Nifty 500 falls ${Math.abs(R.distMax)}% or more on higher volume than the day before. Each one counts for ${R.distLife} sessions, or until the index closes ${R.distCancel}% above it. ${R.distMany} or more is a warning.`],
    ["The verdict", `Four checks: more 52-week highs than lows (10-day average); the share above the 50-day higher than 10 sessions ago; the 10-day 4% ratio at 1 or more; the Nifty 500 above its 50-day average with fewer than ${R.distMany} distribution days. Four pass = ATTACK, three = SELECTIVE, two = DEFENSIVE, one or none = STAND ASIDE. Raw checks would change the label about ${V.rawFlipsPerYear} times a year, so the shown verdict moves only after a new level has held ${V.calmK} sessions in a row: about ${V.flipsPerYear} changes a year (average spell ${V.meanSpell} sessions). It is a read of risk, not a forecast.`],
    ["What followed", `Since ${D.historyFrom.slice(0, 4)}: after a thrust the Nifty 500 was up 20 sessions later ${st.THRUST?.hit ?? "–"}% of the time (average ${pct(st.THRUST?.avg)}); after a follow-through day ${st.FTD?.hit ?? "–"}% (${pct(st.FTD?.avg)}); after a distribution day ${st.DIST?.hit ?? "–"}% (${pct(st.DIST?.avg)}); on any day ${st["ALL DAYS"]?.hit ?? "–"}% (${pct(st["ALL DAYS"]?.avg)}). Events overlap and are not independent; this is a description, not a tested edge (the trade-level backtest comes next).`],
    ["What we left out", "Legacy dials and gauges (XP, McClellan, net-breadth gauge, A/D river, ridgelines, waffles): they repeated the same counts without naming a stock. Weighting breadth by money traded: breadth here counts each stock once on purpose."],
  ];
  return (
    <div className={inline ? "mk-learn-inline" : "np-scrim"} onClick={inline ? undefined : onClose}>
      <div className={inline ? "mm-learn" : "sm-drawer ed-drawer ip-learnd mm-learn"} role={inline ? undefined : "dialog"} aria-modal={inline ? undefined : true} aria-label="Learn: market monitor" onClick={(e) => e.stopPropagation()}>
        <div className="mm-nh"><div><div className="ep-kl">LEARN</div><h2>How the market monitor works</h2></div>{!inline && <button type="button" className="ed-close" onClick={onClose} aria-label="Close">CLOSE ✕</button>}</div>
        <div className="mm-flow" aria-label="Verdict ladder">{["ATTACK", "SELECTIVE", "DEFENSIVE", "STAND ASIDE"].map((v, i) => <div key={v} className={"mm-fstep " + (V_CLS[v] ?? "") + (v === V.verdict ? " is-now" : "")}><b>{4 - i === 1 ? "0–1" : 4 - i} checks</b><span className={"mm-stamp is-small " + (V_CLS[v] ?? "")}>{v}</span><em>{V_PLAIN[v]}</em></div>)}</div>
        <dl className="mm-dl">{items.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      </div>
    </div>
  );
}
