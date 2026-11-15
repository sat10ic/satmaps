/* Edge-spotter drawers for the Today screen: verdict line, hero chart (Observable Plot, newsprint styling), 5-signal strip,
   and a Details toggle with the v2 charts restyled in newsprint. Data: /data/edge.json + /data/edge_series/<SYM>.json
   (web/tools/build_edge.py). Rules: audit_20261010/today_rebuild/deeper_drawers/EDGE_RULES.md. */
import { useDecisionRows, useStructure } from "@/lib/chips";
import { KitRow, FlowChip } from "@/components/evidence/KitChips";
import { useReadings, ReadingPanel, TailwindBar } from "@/components/readings/Readings";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { StockDates } from "@/components/freshness/Freshness";
import { cpPlot } from "@/lib/constructive";
import { twAvg } from "@/lib/groupStats";
import * as PlotNS from "@observablehq/plot";
import type { Row } from "@/lib/todaySlice";
import { edgeVerdictWord, oldEdgeScoreLine } from "@/lib/plain";
import { ReportCardHero, ThemeCardHero, OldScoreLine, ContextTheme, type CardHero } from "./StockCardHero";
import "./edge.css";
import { useLeaders, useRsSeries } from "@/lib/leaders";
import { StockSetups, rsPane, GroupTTLine } from "../leaders/LeaderPanel";
import { AdvTape, BarfiPanel, SharedAnalysisStock, PiNote, ChartNote } from "../../setups/advisor";
import { useSetups, SelectionSummary } from "../../setups/focus";
import { ARMED_TIP, ARMED_WORD, gatesAllPass } from "@/lib/armed";
import { labelW3Reason } from "@/lib/regimeSay";
import { Tv, plotStyle } from "@/theme/theme";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { useFootprint, FootprintPane, FootprintNone, type StockFootprint, avwapLines, stretchSeries, pctile, quantile, FORENSIC_WORDS, FP_LEGEND, FP_SWATCH, type FpState } from "./footprint";
import { candlestickEl } from "@/components/lieflat/F17Candlestick";
import { F2HairlineLine } from "@/components/lieflat/F2HairlineLine";
import { F2Spark } from "@/components/lieflat/F2HairlineLine";
import { footprintWord, fpClass } from "@/components/visual/FootprintStrip";
import { SnipeChips } from "@/components/visual/SnipeChips";
import { lpGates, type LpContext } from "@/lib/snipes";
import { archPlan, type ArchCand, type ArchData } from "@/lib/archetypes";
import { useEventGuard } from "@/lib/eventGuard";
import { EventChip } from "@/components/visual/EventChip";
import { ArchPanel } from "./ArchPanel";
import { EdgeStrip } from "./EdgeStrip";
import { StockCharacter } from "./StockCharacter";
import { PeerScatter, type PeerPoint } from "./PeerScatter";
import { WhyFiredBlockLive } from "@/components/pe/PeLinks";
import { DeskStrip } from "@/views/desk/DeskStrip";
import { StockCardV2 } from "./StockCardV2";
import { ThemeCardV2, type RowWin } from "./ThemeCardV2";

// Plot's option types are very strict for channel callbacks; the charts below are typed at the data level instead.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const Plot: any = PlotNS;

export type Check = [string, boolean, string];
export interface EdgeStock {
  c: number; ind: { adr20: number; adrmax: number | null; rvol20: number | null; dcr: number; dcr10: number; chop: number | null; chop20: number | null; ti: number | null; tiRising: boolean; vscore: number | null; vcount: number | null; deliv: number | null; todayRange: number | null; thrust: boolean };
  checks: Check[]; passes: number; verdict: [string, string]; state: "in" | "near" | "stretched" | "below"; ext: number; pivot: number; pivotSrc: string;
  zone: [number, number]; stretch: number; risk: number; rr: number | null; nA: number; nD: number; ep: boolean; eSess: number | null; eDate: string | null; ca: boolean; caDate: string | null; sf?: [string, number, string, number | null][];
}
export interface EdgeTheme { checks: Check[]; passes: number; verdict: [string, string]; since: string; sinceTxt: string; climb: number; nA: number; nD: number; t20: number | null; ind20: number | null; rank: number[]; breadth: (number | null)[]; top: [string, number, string][]; n: number }
export interface EdgeRules { leaderRs: number; tiStrong: number; inZoneLoAdr: number; zoneAdr: number; stretchAdr: number; minRr: number; catalystSess: number; minAdtvCr: number; climbPlaces: number; climbWindow: number; broadPct: number; minAccum: number; tradeablePasses: number; rankSessions: number }
export interface EdgeData { session: string; rules: EdgeRules; rankDates: string[]; counts: Record<string, unknown>; stocks: Record<string, EdgeStock>; themes: Record<string, EdgeTheme>; industries: Record<string, EdgeTheme>; idxDates: string[]; idx: { market: (number | null)[]; themes: Record<string, (number | null)[]>; industries: Record<string, (number | null)[]>; sectors: Record<string, (number | null)[]> }; missing: Record<string, string>; phase?: { rules: Record<string, number>; sectors: Record<string, PhaseInfo>; industries: Record<string, PhaseInfo>; themes: Record<string, PhaseInfo> } }
export interface Series { d: string[]; o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; ma21: (number | null)[]; ma50: (number | null)[]; ti: (number | null)[]; dl: (number | null)[]; dcr: number[]; greens: number[]; k: number }

/* Map phases: level = 3-month money-weighted return vs the Nifty 500; direction = change of that gap over 10 sessions (rank change breaks near-ties). */
export interface PhaseInfo { few?: boolean; ph: string | null; phWk: string | null; rel: number | null; d10: number | null; rk: number; rk5: number; rk20: number; rkWk: number; n: number; br: number | null; dbr: number | null; t20: number | null; nA: number; nD: number; warn: "acc" | "dist" | null; div: "narrowing" | "early" | null; one: [string, number] | null; edge: boolean | null; edgeWk: boolean | null }
export const PHASES: Record<string, { sub: string; fill: string; ink: string }> = {
  "TURNING UP": { sub: "still weak but moving (early movers)", fill: Tv.sky, ink: Tv.text },
  "POWERING UP": { sub: "strong and gaining (where setups work best)", fill: Tv.up, ink: Tv.onSolid },
  "FALLING BACK": { sub: "weak and still fading (nothing to do here)", fill: Tv.g3, ink: Tv.text },
  "COOLING OFF": { sub: "strong but losing steam (late in the move)", fill: Tv.amber, ink: Tv.text },
};
export const WARN_WORDS = { acc: "Quiet accumulation: strong-close surges and rising breadth, price not yet up", dist: "Distribution: weak-close surges or falling breadth while price holds" };
export const DIV_WORDS = { narrowing: "Breadth divergence: price up but fewer stocks above their 50-day average (narrowing leadership)", early: "Breadth divergence: price flat/down but more stocks above their 50-day average (early accumulation)" };
export function PhaseNote({ p }: { p: PhaseInfo | undefined }) {
  if (p?.few) return <div className="ed-phase"><span className="ed-phase-tag" style={{ background: Tv.sunken }}>FEW STOCKS</span><span>fewer than 4 stocks — no phase is given</span></div>;
  if (!p || !p.ph) return null; const M = PHASES[p.ph]!;
  return (
    <div className="ed-phase">
      <span className="ed-phase-tag" style={{ background: M.fill, color: M.ink }}>{p.ph}</span>
      <span>{M.sub} · {p.rel != null ? `${p.rel > 0 ? "+" : ""}${p.rel} pts vs Nifty 500 (3M, money-weighted)` : ""}, {p.d10 != null ? `${p.d10 > 0 ? "+" : ""}${p.d10} in 10 sessions` : ""} · rank #{p.rk} ({p.rk5 >= 0 ? "▲" : "▼"}{Math.abs(p.rk5)} in 5D, {p.rk20 >= 0 ? "▲" : "▼"}{Math.abs(p.rk20)} in 20D){p.phWk && p.phWk !== p.ph ? ` · was ${p.phWk} a week ago` : ""}</span>
      {p.warn && <em className={"ed-flag " + p.warn}>{WARN_WORDS[p.warn]}</em>}
      {p.div && <em className="ed-flag div">{DIV_WORDS[p.div]}</em>}
      {p.one && <em className="ed-flag one">One-stock move: {p.one[0]} made {Math.round(p.one[1] * 100)}% of the members' gains over 20 sessions</em>}
    </div>
  );
}

let edgeCache: Promise<EdgeData> | null = null;
export function useEdge(): EdgeData | null {
  const [d, setD] = useState<EdgeData | null>(null);
  useEffect(() => { edgeCache ??= fetch("/data/edge.json").then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); }); edgeCache.then(setD).catch(() => setD(null)); }, []);
  return d;
}
function useSeries(sym: string) {
  const [s, setS] = useState<Series | null | "none">(null);
  useEffect(() => { setS(null); fetch(`/data/edge_series/${encodeURIComponent(sym)}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then(setS).catch(() => setS("none")); }, [sym]);
  return s;
}

/* ---------- palette (newsprint tokens; Deepvue-style bar colours: blue up, pink down) ---------- */
export const INK = Tv.text, BLUE = Tv.sky, UP = Tv.up, DOWN = Tv.down, PINK = Tv.down, GREY = Tv.g4, PAPER = Tv.card, MONO = "IBM Plex Mono, ui-monospace, monospace";
export const base = { style: { ...plotStyle, fontSize: "12px" }, marginTop: 14, marginBottom: 22 };
export const tip = { fill: PAPER, stroke: INK, fontFamily: MONO, fontSize: 11 };
export const md = (d: string) => { const [, m, day] = d.split("-"); return `${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(m) - 1]} ${Number(day)}`; };
export const pct = (v: number | null | undefined, n = 1) => (v == null ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(n)}%`);

export function PlotBox({ make, deps }: { make: (w: number) => Element; deps: unknown[] }) {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(0);
  useEffect(() => { const el = ref.current; if (!el) return; const ro = new ResizeObserver(() => setW(el.clientWidth)); ro.observe(el); setW(el.clientWidth); return () => ro.disconnect(); }, []);
  useEffect(() => { const el = ref.current; if (!el || w < 50) return; const p = make(w); el.replaceChildren(p); return () => p.remove(); }, [w, ...deps]); // eslint-disable-line react-hooks/exhaustive-deps
  return <div ref={ref} className="ed-plot" />;
}

export function VerdictStamp({ v, small, prefix, gatesPass }: { v: string | undefined; small?: boolean; prefix?: string; gatesPass?: boolean }) {
  if (!v) return null;
  const cls = v === "READY" ? (gatesPass === true || prefix ? "is-armed" : "is-check") : v === "EDGE" ? "is-edge" : v === "BLOCKED" ? "is-none" : v === "CHECK" ? "is-check" : v === "NO EDGE" || v === "THIN" ? "is-none" : "is-wait";
  /* Plain words for the legacy edge verdicts (UX overhaul 8 Nov); the raw code stays in the title. */
  const label = v === "READY" && !prefix ? (gatesPass === true ? ARMED_WORD : gatesPass === false ? "NEAR" : "CHECK GATES") : prefix ? `${prefix} ${v}` : (edgeVerdictWord(v).body || v);
  const title = prefix ? `${prefix} specialist verdict: ${v}` : v === "READY" && gatesPass === true ? `Setups plan: ${ARMED_WORD}. ${ARMED_TIP}` : v === "READY" ? "Setups plan: READY, but its hard gates are not all shown as passing. Not armed, not sized." : v === "WATCH" || v === "BLOCKED" ? `Setups plan: ${v}` : `Edge verdict: ${v}`;
  return <span className={`ed-stamp ${cls}${small ? " is-small" : ""}`} title={title}>{label}</span>;
}

/* ---------- OHLC bars (Deepvue style): thick high-low bar, left open tick, right close tick; 21/50-day lines; volume below ---------- */
export function ohlcMarks(S: Series, from: number) {
  const B = S.d.slice(from).map((d, j) => { const i = from + j; return { i: j, d, o: S.o[i]!, h: S.h[i]!, l: S.l[i]!, c: S.c[i]!, v: S.v[i]!, up: S.c[i]! >= S.o[i]!, ma21: S.ma21[i], ma50: S.ma50[i] }; });
  const col = (b: { up: boolean }) => (b.up ? BLUE : PINK);
  return { B, marks: [
    Plot.lineY(B.filter((b) => b.ma50 != null), { x: "i", y: "ma50", stroke: DOWN, strokeOpacity: 0.55, strokeWidth: 1 }),
    Plot.lineY(B.filter((b) => b.ma21 != null), { x: "i", y: "ma21", stroke: Tv.plum, strokeOpacity: 0.7, strokeWidth: 1 }),
    Plot.ruleX(B, { x: "i", y1: "l", y2: "h", stroke: col, strokeWidth: 2.6 }),
    Plot.link(B, { x1: (b: { i: number }) => b.i - 0.45, x2: "i", y1: "o", y2: "o", stroke: col, strokeWidth: 2.2 }),
    Plot.link(B, { x1: "i", x2: (b: { i: number }) => b.i + 0.45, y1: "c", y2: "c", stroke: col, strokeWidth: 2.2 }),
  ] };
}
export function volPlot(S: Series, from: number, w: number, marginRight: number, eDate: string | null) {
  const B = S.d.slice(from).map((d, j) => ({ i: j, d, v: S.v[from + j]! / 1e6, up: S.c[from + j]! >= S.o[from + j]! }));
  const ei = eDate ? B.findIndex((b) => b.d >= eDate) : -1;
  return Plot.plot({ ...base, width: w, height: 70, marginTop: 4, marginBottom: 4, marginLeft: 52, marginRight, x: { axis: null, domain: [-1, B.length] }, y: { axis: "left", ticks: 2, tickSize: 0, label: null, tickFormat: (v: number) => `${v}M` },
    marks: [Plot.rectY(B, { x1: (b: { i: number }) => b.i - 0.4, x2: (b: { i: number }) => b.i + 0.4, y: "v", fill: (b: { up: boolean }) => (b.up ? PAPER : INK), stroke: INK, strokeWidth: 1 }),
      ...(ei >= 0 ? [Plot.text([ei], { x: (d: number) => d, frameAnchor: "top", text: () => "E", fill: DOWN, fontWeight: 700, fontSize: 12, dy: 2 })] : []),
      Plot.tip(B, Plot.pointerX({ x: "i", y: "v", ...tip, title: (b: { d: string; v: number }) => `${md(b.d)} · ${b.v.toFixed(2)} M shares` }))] });
}

/* Hero volume track (W3 Move 3). One track instead of volume + 60 delivery lollipops + 60 late-strength triangles: each volume bar is COLOURED by what the big players did that day
   (the footprint class, three words): Solid ink = buyers adding or soaking up supply, ink = sellers (distribution), grey = quiet or churning, hollow = not measured that day.
   A reactor-surge day keeps a triangle above its bar (filled = strong close, hollow = weak close). Delivery-value z and late strength moved into each bar's hover, so no reading is lost.
   Sources: ~/.claude/skills/lieflat-charts (L3 barcode lollipop's three-class fill, F17 candle floor; colour never alone: the hover and the "? Legend" name every class)
   and ~/.claude/skills/visualization-builder (direct encoding on the bar, legend demoted to a hover, shared x scale with the candles above). */
export function volFpPlot(S: Series, from: number, w: number, marginRight: number, eDate: string | null, fp: StockFootprint | null, reactors: { i: number; sc: number; dir: string }[]) {
  const FP = new Map((fp?.strip ?? []).map((x) => [x.d, x]));
  const B = S.d.slice(from).map((d, j) => { const f = FP.get(d), k = f ? fpClass(f.cls) : null; return { i: j, d, v: S.v[from + j]! / 1e6, f, k, rx: reactors.find((x) => x.i === j) }; });
  const ei = eDate ? B.findIndex((b) => b.d >= eDate) : -1;
  const fill = (b: { k: number | null }) => (b.k === 0 ? "var(--text-2)" : b.k === 2 ? "var(--text)" : b.k === 1 ? "var(--grey-4)" : "var(--card)");
  const ttl = (b: typeof B[number]) => `${md(b.d)} · ${b.v.toFixed(2)} M shares\n${b.f ? `${footprintWord(b.f.cls)}${b.f.dvz != null ? ` · delivery value z ${b.f.dvz.toFixed(1)}` : ""}${b.f.ls != null ? ` · late strength ${b.f.ls >= 0 ? "▲ +" : "▼ "}${b.f.ls.toFixed(2)} ADR` : ""}` : "footprint not measured this day"}${b.rx ? `\nReactor surge ${b.rx.sc} (${b.rx.dir === "A" ? "strong" : "weak"} close)` : ""}`;
  const mx = Math.max(...B.map((b) => b.v), 0.001);
  return Plot.plot({ ...base, width: w, height: 84, marginTop: 14, marginBottom: 4, marginLeft: 52, marginRight, x: { axis: null, domain: [-1, B.length] }, y: { axis: "left", ticks: 2, tickSize: 0, label: null, tickFormat: (v: number) => `${v}M`, domain: [0, mx * 1.08] },
    marks: [Plot.rectY(B, { x1: (b: { i: number }) => b.i - 0.4, x2: (b: { i: number }) => b.i + 0.4, y: "v", fill, stroke: (b: { k: number | null }) => (b.k == null ? "var(--hair-strong)" : "var(--text)"), strokeWidth: 0.7, strokeDasharray: (b: { k: number | null }) => (b.k == null ? "2 2" : undefined) }),
      Plot.text(B.filter((b) => b.rx), { x: "i", y: "v", text: (b: { rx?: { dir: string } }) => (b.rx?.dir === "A" ? "▲" : "▽"), dy: -7, fontSize: 11, fill: "var(--text)", fontWeight: 700 }),
      ...(ei >= 0 ? [Plot.text([ei], { x: (d: number) => d, frameAnchor: "top", text: () => "E", fill: DOWN, fontWeight: 700, fontSize: 12, dy: 2 })] : []),
      Plot.tip(B, Plot.pointerX({ x: "i", y: "v", ...tip, title: ttl }))] });
}

/* ---------- 5-signal strip: one bullet chart per signal (value vs pass band) ---------- */
export function Bullet({ v, lo, hi, okLo, okHi, label }: { v: number; lo: number; hi: number; okLo: number; okHi: number; label?: string }) {
  const W = 200, X = (x: number) => 4 + ((Math.max(lo, Math.min(hi, x)) - lo) / (hi - lo)) * (W - 8);
  return <svg viewBox={`0 0 ${W} 26`} height="26" preserveAspectRatio="none" className="ed-bullet"><rect x="4" y="9" width={W - 8} height="8" fill={GREY} fillOpacity=".35" /><rect x={X(okLo)} y="9" width={X(okHi) - X(okLo)} height="8" fill={UP} fillOpacity=".35" /><rect x={X(v) - 2} y="3" width="4" height="20" fill={INK} />{label && <text x={X(okLo) + 2} y="8" fontFamily={MONO} fontSize="11" fill={UP}>{label}</text>}</svg>;
}
function Units({ a, d }: { a: number; d: number }) {
  return <svg viewBox="0 0 200 26" height="26" className="ed-bullet">{Array.from({ length: Math.min(a, 8) }, (_, i) => <rect key={"a" + i} x={100 + i * 12} y="6" width="9" height="14" fill={UP} />)}{Array.from({ length: Math.min(d, 8) }, (_, i) => <rect key={"d" + i} x={91 - i * 12} y="6" width="9" height="14" fill={DOWN} />)}<line x1="100" x2="100" y1="2" y2="24" stroke={INK} /></svg>;
}
export function Strip({ checks, viz, why }: { checks: Check[]; viz: ReactNode[]; why: string[] }) {
  return <div className="ed-strip">{checks.map(([k, ok, v], i) => (
    <div key={k} className={`ed-ck ${ok ? "ok" : "no"}`} title={why[i]}><div className="ed-ck-h"><span>{k}</span><span className="ed-pf">{ok ? "PASS" : "FAIL"}</span></div><div className="ed-ck-v">{v}</div>{viz[i]}<div className="ed-ck-w">{why[i]}</div></div>))}</div>;
}
export function Head({ title, sub, right, onClose }: { title: string; sub: ReactNode; right?: ReactNode; onClose: () => void }) {
  return <div className="ed-head"><h2>{title}</h2>{right}<span className="ed-crumb">{sub}</span><button type="button" className="ed-close" onClick={onClose}>✕ CLOSE</button></div>;
}
export function Verdict({ v, gatesPass }: { v: [string, string]; gatesPass?: boolean }) {
  return <div className="ed-verdict"><VerdictStamp v={v[0]} gatesPass={gatesPass} /><div className="ed-vtext">{v[1]}</div></div>;
}
export function Tile({ q, sub, children, verdict, wide, tone, compact, badge }: { q: string; sub: string; children: ReactNode; verdict?: string; wide?: boolean; tone?: "up" | "down"; compact?: boolean; badge?: string }) {
  return <div className={"ed-tile" + (wide ? " is-wide" : "") + (compact ? " is-compact" : "")}><h4>{q}{badge && <EvidenceBadge id={badge} className="ed-evb" />}</h4><div className="ed-tb"><div className="ed-sub">{sub}</div>{children}</div>{verdict && <div className={"ed-tv" + (tone ? " " + tone : "")}>{verdict}</div>}</div>;
}
/* KPI tile: big mono number, delta arrow, tiny sparkline (newsprint, black ink, blue last point). */
export function Kpi({ label, value, delta, spark, good }: { label: string; value: string; delta?: string; spark?: (number | null)[]; good?: boolean | null }) {
  const v = (spark ?? []).filter((x): x is number => x != null); const lo = Math.min(...v), hi = Math.max(...v);
  const pts = v.map((y, i) => `${((i * 88) / Math.max(1, v.length - 1)).toFixed(1)},${(2 + 20 * (1 - (y - lo) / (hi - lo || 1))).toFixed(1)}`);
  return <div className="ed-kpi"><span>{label}</span><b className={good == null ? "" : good ? "up" : "down"}>{value}</b>{delta && <em className={good == null ? "" : good ? "up" : "down"}>{delta}</em>}
    {v.length > 2 && <svg width="90" height="24" aria-hidden="true"><polyline points={pts.join(" ")} fill="none" stroke={INK} strokeWidth="1.3" /><circle cx={pts[pts.length - 1]!.split(",")[0]} cy={pts[pts.length - 1]!.split(",")[1]} r="2.6" fill={BLUE} /></svg>}</div>;
}
function pickLabels<T extends { rs: number; ti: number }>(P: T[], n: number, tiSpan: number): T[] {
  const out: T[] = []; for (const p of P) { if (out.length >= n) break; if (out.every((q) => Math.abs(q.rs - p.rs) > 14 || Math.abs(q.ti - p.ti) > tiSpan * 0.09)) out.push(p); } return out;
}
const med = (a: (number | null | undefined)[]) => { const v = a.filter((x): x is number => x != null && Number.isFinite(x)).sort((x, y) => x - y); return v.length ? v[Math.floor(v.length / 2)]! : null; };
/* Direct end labels that never collide: spread label y positions to a minimum gap (in data units). */
function spreadLabels<T extends { y: number }>(L: T[], gap: number): (T & { ly: number })[] {
  const s = [...L].sort((a, b) => a.y - b.y).map((x) => ({ ...x, ly: x.y }));
  for (let i = 1; i < s.length; i++) if (s[i]!.ly - s[i - 1]!.ly < gap) s[i]!.ly = s[i - 1]!.ly + gap;
  return s;
}
/* Rebased lines (since window start, %): lieflat F2 Hairline Line, multi-series, one hero in ink, direct labels at the right end, dashed zero rule. */
function Lines({ D, series }: { D: string[]; series: { name: string; v: (number | null)[]; hi?: boolean; dash?: boolean }[] }) {
  return <F2HairlineLine dates={D} height={210} peaks={0} dots="none" zero={0} yTicks={3} fmt={(v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(0)}%`} series={series.map((s) => ({ key: s.name, label: s.name, values: s.v, hero: s.hi, dash: s.dash }))} label="Rebased return lines" />;
}
function surgeTile(w: number, rows: { lab: string; f: number | null; sc: number; dir: string; d: string }[]) {
  return Plot.plot({ ...base, width: w, height: Math.max(150, 24 * rows.length + 40), marginLeft: Math.max(...rows.map((s) => s.lab.length)) * 7.4 + 10, marginRight: 70, x: { grid: true, label: null, tickFormat: (v: number) => `${v}%` }, y: { label: null, domain: rows.map((s) => s.lab), tickSize: 0 },
    marks: [Plot.ruleX([0], { stroke: INK }), Plot.ruleY(rows.filter((s) => s.f != null), { y: "lab", x1: 0, x2: "f", stroke: (s: { f: number }) => (s.f >= 0 ? UP : DOWN), strokeWidth: 2.2 }),
      Plot.dot(rows, { y: "lab", x: (s: { f: number | null }) => s.f ?? 0, r: 5.5, fill: (s: { f: number | null }) => (s.f == null ? PAPER : s.f >= 0 ? UP : DOWN), stroke: INK, symbol: (s: { dir: string }) => (s.dir === "A" ? "triangle" : "circle"), tip: tip, title: (s: { d: string; sc: number; dir: string; f: number | null }) => `${s.d} reactor ${s.sc} (${s.dir === "A" ? "strong" : "weak"} close)\n+5 sessions ${s.f == null ? "too recent" : pct(s.f)}` }),
      Plot.text(rows, { y: "lab", x: (s: { f: number | null }) => Math.max(0, s.f ?? 0), text: (s: { f: number | null }) => (s.f == null ? "too recent" : pct(s.f)), dx: 10, textAnchor: "start", fontSize: 11.5, fontWeight: 700 })] });
}

/* =============================== STOCK =============================== */
/* One plan per stock (2026-10-11): when Setups (build_setups.py) has a plan for this name, its trigger, stop and READY/WATCH/BLOCKED
   light replace build_edge's pivot, zone and verdict here, so the drawer can never disagree with the Focus Zone card. */
export interface PlanOverride { pivot: number; stop: number; light: string; status: string; adr: number | null; type: string; listLine?: string }
/* Leader-pullback judgement (opened from COMMAND / snipes): the drawer judges the stock by the archetype it came from, never by the breakout rubric.
   Shows the engine's verdict, the plan (entry, stop, first supply, time stop), the flag chips (only when the engine sends them) and the three LP gates (strong leader, dipped, trend intact). */
function LpPanel({ lp }: { lp: LpContext }) {
  const c = lp.cand, P = c?.plan, G = lpGates(lp), status = c ? c.status : "BLOCKED";
  const word = status === "ACT" ? "BUY WINDOW" : status === "STALK" ? "STALK" : "BLOCKED", cls = status === "ACT" ? "is-edge" : status === "STALK" ? "is-wait" : "is-none";
  const why = (c?.reasons ?? lp.blocked?.reasons ?? []).map(labelW3Reason).join(" · "), room = P?.room?.firstSupplyR, sup = P?.room?.firstSupplyPrice;
  const pxs = (v: number | null | undefined) => (v == null ? "–" : v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(1));
  const rs63 = c?.rs63 ?? lp.blocked?.rs63 ?? 0, rs5 = c?.rs5 ?? lp.blocked?.rs5 ?? 0;
  return (
    <>
      <div className="ed-verdict lp-verdict"><span className={`ed-stamp ${cls}`} title="Leader-pullback verdict from the snipe engine (lp_post_flush)">{word}</span>
        <div className="ed-vtext"><div>Leader pullback: {c ? (status === "ACT" ? "buy window, enter at today's close." : "watch only, today is not a buy day for this setup.") : "the engine blocked this stock."}<small className="lp-why">{why}</small></div></div></div>
      {c && <div className="lp-chiprow"><SnipeChips f={c} status={c.status} /></div>}
      {P && (
        <div className="ed-levels lp-plan" title={`Plan from the snipe engine: entry ${P.entry}, stop ${P.stop}${P.size ? `. ${P.size.shares} shares in the sized plan, shown only on a buy-window (ACT) card` : ""}`}>
          <span><b>₹{pxs(P.entry)}</b> entry</span><span><b>₹{pxs(P.stop)}</b> stop ({P.riskPct}% below, {P.riskAdr} ADR)</span>
          <span><b>{room != null ? `${room}R` : P.room?.openSky ? "open sky" : "–"}</b> room to first supply{sup != null ? ` (₹${pxs(sup)})` : ""}</span>
          {P.timeStop && <span><b>{md(P.timeStop.date)}</b> day-3 time stop (₹{pxs(P.timeStop.level)})</span>}
          {P.size && c?.status === "ACT" && <span><b>{P.size.shares}</b> shares</span>}
        </div>
      )}
      <div className="lp-gates"><Strip checks={G.map((g): Check => [g.name, g.ok, g.value])} why={G.map((g) => g.why)}
        viz={[<Bullet v={rs63} lo={0} hi={100} okLo={70} okHi={100} label="≥70" />, <Bullet v={rs5} lo={0} hi={100} okLo={0} okHi={50} label="≤50" />, <></>]} /></div>
    </>
  );
}

/* 12 Nov 2026: the desk's verdict band sits above every stock card (views/desk/DeskStrip.tsx); the card below is unchanged. */
export function EdgeStockDrawer(props: { sym: string; r: Row | undefined; e: EdgeStock | undefined; edge: EdgeData; rowsBy: Map<string, Row>; onGroup: (n: string) => void; onClose: () => void; legacy: ReactNode; plan?: PlanOverride; lp?: LpContext; arch?: ArchCand; archData?: ArchData; card?: CardHero }) {
  return <><DeskStrip sym={props.sym} last={typeof props.e?.c === "number" ? props.e.c : typeof props.r?.px === "number" ? props.r.px : null} /><EdgeStockDrawerCard {...props} /></>;
}
function EdgeStockDrawerCard({ sym, r, e: e0, edge, rowsBy, onGroup, onClose, legacy, plan, lp, arch, archData, card }: { sym: string; r: Row | undefined; e: EdgeStock | undefined; edge: EdgeData; rowsBy: Map<string, Row>; onGroup: (n: string) => void; onClose: () => void; legacy: ReactNode; plan?: PlanOverride; lp?: LpContext; arch?: ArchCand; archData?: ArchData; card?: CardHero }) {
  const RD = useReadings();
  const [moreOpen, setMoreOpen] = useState(false);
  const setupData = useSetups();
  const KDR = useDecisionRows(); const KST = useStructure();
  const planCard = setupData?.cards[sym];
  /* U11: READY reads ARMED only when every hard gate of the setups card passes; no card or no gate list reads CHECK GATES (undefined) */
  const gateSm = planCard?.softMargin; const gatesPass = gateSm?.gates?.some((g) => !g.soft) ? gatesAllPass(gateSm) : undefined;
  const e: EdgeStock | undefined = e0 && plan ? (() => { const z1 = +(plan.pivot * (1 + 0.5 * (plan.adr ?? e0.ind.adr20 ?? 0) / 100)).toFixed(2); const px = r?.px ?? plan.pivot;
    return { ...e0, pivot: plan.pivot, risk: plan.stop, zone: [plan.pivot, z1] as typeof e0.zone, pivotSrc: `Setups trigger (${plan.type})`, state: px > z1 ? "stretched" : px >= plan.pivot ? "in" : "below",
      verdict: e0.verdict }; })() : e0;
  const S = useSeries(sym);
  const LD = useLeaders(); const RSS = useRsSeries(sym); const FP = useFootprint(sym);
  const R = edge.rules; const MR = 204 /* right margin shared by every hero pane: the right-rail labels and "CONSTRUCTIVE 14/20 · WEAK 3/20" never clip */; const EVG = useEventGuard(); const ev = EVG?.byS.get(sym); const ctx = !!(lp || arch); const regimeNow = archData?.regime?.state;
  if (!e || !r) return <><Head title={sym} sub="" right={<EventChip ev={ev} head />} onClose={onClose} />{arch && <ArchPanel a={arch} data={archData} regime={regimeNow} />}<div className="ed-empty">No edge data for {sym}{edge.missing[sym] ? `: ${edge.missing[sym]}` : ""}.</div><details className="ed-details ed-layer2" open={ctx}><summary>LAYER 2 ▸ stock character: how this stock usually behaves</summary><StockCharacter sym={sym} /></details><details className="ed-details"><summary>DETAILS ▸ previous panel</summary>{legacy}</details></>;
  const d1 = r.ret["1D"];
  const why = [`3M RS percentile ≥ ${R.leaderRs}`, `Trend Intensity ≥ ${R.tiStrong} and rising`, "more strong-close than weak-close reactor surges (40 sessions)", `price inside the entry zone (pivot ${R.inZoneLoAdr} ADR to pivot + ${R.zoneAdr} ADR)${e.rr != null ? `, R:R ≥ ${R.minRr}` : ""}`, `earnings pivot, or results within ${R.catalystSess} sessions`];
  const viz = [<Bullet v={r.rs63Pctile ?? 0} lo={0} hi={100} okLo={R.leaderRs} okHi={100} label={`≥${R.leaderRs}`} />, <Bullet v={e.ind.ti ?? 0} lo={0.85} hi={1.4} okLo={R.tiStrong} okHi={1.4} label={`≥${R.tiStrong}`} />,
    <Units a={e.nA} d={e.nD} />, <Bullet v={e.ext} lo={-1.5} hi={5} okLo={R.inZoneLoAdr} okHi={R.zoneAdr} label="zone" />,
    <Bullet v={e.eSess ?? 99} lo={0} hi={60} okLo={0} okHi={R.catalystSess} label={`≤${R.catalystSess}d`} />];
  const annot = e.state === "in" ? `EDGE: in the entry zone ₹${e.zone[0]}–${e.zone[1]}` : e.state === "near" ? `Just above the zone: wait for ₹${e.zone[0]}–${e.zone[1]}` : e.state === "stretched" ? `${e.ext.toFixed(1)} ADR above the pivot: wait for ₹${e.zone[0]}–${e.zone[1]}` : `Below the pivot: needs to reclaim ₹${e.pivot}`;
  const from0 = S && S !== "none" ? Math.max(0, S.d.length - 90) : 0;
  /* price pane = lieflat F17 Candlestick (hollow = up, solid = down, no red / green); the zone is the one Electric Blue band, levels are labelled at the right edge */
  const heroTop = (w: number) => {
    const s = S as Series, from = from0, { B } = ohlcMarks(s, from), n = B.length;
    const P = lp?.cand?.plan ?? (arch ? archPlan(arch) : undefined), oneR = P ? P.optionalExit?.oneR ?? P.entry + (P.entry - P.stop) : null, sup = P?.room?.firstSupplyPrice ?? null;
    const lo = Math.min(...B.map((b) => b.l), P ? P.stop : e.risk), hi = Math.max(...B.map((b) => b.h), P ? Math.max(oneR!, sup ?? 0) * 1.01 : e.stretch * 1.02);
    const SG = (r.reactorHist ?? []).map(([d, sc, dir]) => ({ i: B.findIndex((b) => b.d === d), sc, dir })).filter((x) => x.i >= 0);
    const wrap = document.createElement("div");
    wrap.append(candlestickEl({ bars: B.map((x) => ({ d: x.d, o: x.o, h: x.h, l: x.l, c: x.c })), width: w, height: 300, ml: 52, mr: MR, mt: 34, mb: 24, yDomain: [lo * 0.98, hi], fmt: (v) => `₹${Math.round(v)}`,
      xTicks: B.filter((_, j) => j % 15 === 0).map((x) => ({ i: x.i, t: md(x.d) })),
      lines: [{ key: "ma21", label: "", values: B.map((x) => x.ma21 ?? null), col: "var(--text-2)" }, { key: "ma50", label: "", values: B.map((x) => x.ma50 ?? null), dash: true, col: "var(--grey-5)" }, ...avwapLines(FP.status === "ok" ? FP.fp : null, s, from, n)],
      bands: ctx ? [] : [{ y0: e.stretch, y1: hi, fill: "var(--sunken)" }, { y0: e.zone[0], y1: e.zone[1], fill: "color-mix(in srgb, var(--text) 14%, transparent)", stroke: "var(--text)" }],
      rules: ctx ? (P ? [{ y: P.entry, label: `ENTRY ₹${Math.round(P.entry)}`, style: "solid" as const, col: lp?.cand?.status === "ACT" ? "var(--text)" : "var(--text)", weight: 2 }, { y: P.stop, label: `STOP ₹${Math.round(P.stop)}`, style: "dash" as const, col: "var(--text)" }, { y: oneR!, label: `+1R ₹${Math.round(oneR!)}`, style: "dot" as const, col: "var(--grey-5)" }, ...(sup != null ? [{ y: sup, label: `FIRST SUPPLY ₹${Math.round(sup)}`, style: "dot" as const, col: "var(--text)" }] : [])] : [])
        : [{ y: e.stretch, label: "STRETCHED > 2 ADR", style: "none" as const, col: "var(--grey-5)" }, { y: (e.zone[0] + e.zone[1]) / 2, label: `ZONE ₹${Math.round(e.zone[0])}–${Math.round(e.zone[1])}`, style: "none" as const, col: "var(--text)" }, { y: e.risk, label: `RISK BELOW ₹${e.risk}`, style: "dash" as const, col: "var(--text)" }, { y: e.pivot, label: `PIVOT ₹${e.pivot}`, style: "dot" as const, col: "var(--text)", weight: 1.6 }],
      headline: arch ? `${arch.archetype === "UR_PULLBACK" ? "Undercut-and-reclaim" : arch.archetype === "STRETCH_SNAPBACK" ? "Snap-back" : arch.archetype}: ${arch.status.toLowerCase().replace(/_/g, " ")}` : lp ? `Leader pullback: ${lp.cand ? lp.cand.status.toLowerCase() : "blocked"}` : annot, tip: (i) => [`${(((B[i]!.c - e.pivot) / (e.pivot * e.ind.adr20 / 100))).toFixed(1)} ADR from pivot`] }));
    wrap.append(FP.status === "ok" ? volFpPlot(s, from, w, MR, e.eDate, FP.fp, SG) : volPlot(s, from, w, MR, e.eDate));
    return wrap;
  };
  const heroBottom = (w: number) => { const s = S as Series, wrap = document.createElement("div"); wrap.append(cpPlot(s, from0, w, 52, MR)); if (RSS && RSS !== "none") wrap.append(rsPane(s, from0, w, 52, MR, RSS)); return wrap; };
  /* CARDS v2 (8 Nov 2026): a card opened from a desk row gets the designed face (StockCardV2: hero, ladder, mother/child chart, big buyers,
     why, exit, backdrop, group, older-signal ticks). Every v1 panel keeps a place one tier down in "Everything else on this name";
     the v1 "Where is the edge?" chart became the mother/child chart (not repeated); the five tiles and the trend-template / base / RS /
     burst boxes are ticks on the face and full panels in LAB > Retired. */
  if (card) return (
    <div className="ed-root sc-card scv-root">
      <StockCardV2 sym={sym} r={r} e={e} card={card} S={S} FP={FP} onGroup={onGroup} onClose={onClose} />
      <details className="scv-more" data-el="SC-MORE" onToggle={(ev) => setMoreOpen((ev.currentTarget as HTMLDetailsElement).open)}>
        <summary title="The v1 panels, unchanged: dates, context, weekly structure, selection, shared analysis, call tape, why-fired block, edge strip, barfi, closes strip and RS line, stock character, readings, KPIs, forensics, plan chart">Everything else on this name ▸</summary>
        {moreOpen && <>
          <div className="kit-drawer" style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", padding: "2px 0" }}><KitRow rows={KDR} sym={sym} /><FlowChip st={KST} sym={sym} /></div>
          <StockDates eDate={e.eDate} />
          <CandidateContext sym={sym} hideScore />
          {S && (S !== "none" || isCleanLook()) && <StructureLayers series={S === "none" ? NO_SERIES : S} reference={e.pivot} stop={e.risk} sym={sym}/>}
          <SelectionSummary selection={planCard?.selection ?? setupData?.stocks[sym]?.selection} />
          <SharedAnalysisStock session={setupData?.session ?? ""} symbol={sym} hideWhenPending />
          <Verdict v={e.verdict} gatesPass={gatesPass} />
          {planCard && <AdvTape s={sym} c={planCard} />}
          <WhyFiredBlockLive sym={sym} />
          <EdgeStrip sym={sym} theme={r.sub} rs63={r.rs63Pctile} fields={lp?.cand ?? arch} exitPlan={arch?.exitPlan} />
          <BarfiPanel s={sym} />
          {S && S !== "none" && <div className="ed-hero"><h3><span className="ed-h3t">Closes strip and RS line (v1)</span></h3><PlotBox make={heroBottom} deps={[sym, S, RSS]} />{FP.status !== "ok" && <FootprintNone state={FP.status} />}</div>}
          <StockCharacter sym={sym} />
          <div className="sc-prose"><PiNote s={sym} /><ChartNote s={sym} /></div>
          {(() => { const R0 = RD?.stocks[sym]; return <ReadingPanel r={R0} g={R0?.theme ? RD?.groups.theme[R0.theme] : undefined} />; })()}
          <div className="ed-kpis">
            <Kpi label="PRICE · 1D" value={`₹${e.c}`} delta={pct(d1, 2)} good={d1 == null ? null : d1 >= 0} spark={S && S !== "none" ? S.c.slice(-40) : undefined} />
            <Kpi label="RS PERCENTILE" value={`${Math.round(r.rs63Pctile ?? 0)}`} delta={(r.rs63Pctile ?? 0) >= R.leaderRs ? "leader" : `needs ${R.leaderRs}`} good={(r.rs63Pctile ?? 0) >= R.leaderRs} />
            <Kpi label="TREND INTENSITY" value={(e.ind.ti ?? 0).toFixed(2)} delta={e.ind.tiRising ? "▲ rising" : "▼ falling"} good={e.ind.tiRising} spark={S && S !== "none" ? S.ti.slice(-40) : undefined} />
            <Kpi label="ADR vs ADRMAX" value={`${e.ind.adr20}%`} delta={`max ${e.ind.adrmax ?? "—"}%`} good={null} />
            <Kpi label="RVOL" value={`${e.ind.rvol20 ?? "—"}×`} delta={(e.ind.rvol20 ?? 0) >= 1.5 ? "busy" : "quiet"} good={(e.ind.rvol20 ?? 0) >= 1.5 ? true : null} spark={S && S !== "none" ? S.v.slice(-40) : undefined} />
            <Kpi label="REACTOR" value={r.reactor != null ? r.reactor.toFixed(1) : "—"} delta={`${e.nA}▲ ${e.nD}▼ surges`} good={e.nA > e.nD ? true : e.nD > e.nA ? false : null} />
            <Kpi label="DCR10" value={e.ind.dcr10.toFixed(2)} delta={e.ind.dcr10 >= 0.6 ? "strong closes" : e.ind.dcr10 <= 0.4 ? "weak closes" : "mixed"} good={e.ind.dcr10 >= 0.6 ? true : e.ind.dcr10 <= 0.4 ? false : null} spark={S && S !== "none" ? S.dcr : undefined} />
          </div>
          {S && S !== "none" && <StockDetails S={S} e={e} r={r} edge={edge} rowsBy={rowsBy} fp={FP} />}
          {S && S !== "none" && <StockPlan S={S} e={e} r={r} />}
          <div className="ed-legacy">{legacy}</div>
        </>}
      </details>
    </div>
  );
  return (
    <div className={"ed-root" + (card ? " sc-card" : "")}>
      {!card && <div className="kit-drawer" style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", padding: "2px 0" }}><KitRow rows={KDR} sym={sym} /><FlowChip st={KST} sym={sym} /></div>}
      <Head title={sym} onClose={onClose} right={<><span className="ed-px">₹{e.c} <span className={d1 != null && d1 < 0 ? "down" : "up"}>{pct(d1, 2)}</span></span><EventChip ev={ev} head /></>}
        sub={<>{r.sector} › {r.ind} › <button type="button" className="ed-link" onClick={() => onGroup(r.sub)}>{r.sub}</button></>} />
      {card && <ReportCardHero card={card} />}
      <StockDates eDate={e.eDate} />
      <CandidateContext sym={sym} hideScore={!!card} />
      {S && (S !== "none" || isCleanLook()) && <StructureLayers series={S === "none" ? NO_SERIES : S} reference={e.pivot} stop={e.risk} sym={sym}/>}
      {!ctx && !card && <SelectionSummary selection={planCard?.selection ?? setupData?.stocks[sym]?.selection} />}
      <SharedAnalysisStock session={setupData?.session ?? ""} symbol={sym} hideWhenPending />
      {arch ? <ArchPanel a={arch} data={archData} regime={regimeNow} /> : lp ? <LpPanel lp={lp} /> : card ? <OldScoreLine passes={e.passes} checks={e.checks} /> : <Verdict v={e.verdict} gatesPass={gatesPass} />}
      {!ctx && !card && planCard && <AdvTape s={sym} c={planCard} />}
      {!card && <WhyFiredBlockLive sym={sym} />}
      {plan && <div className="ed-levels" title={plan.listLine}><span><b>₹{plan.pivot}</b> trigger</span><span><b>₹{plan.stop}</b> stop</span></div>}
      {!ctx && !card && <Strip checks={e.checks} viz={viz} why={why} />}
      {card ? <ContextTheme sym={sym} theme={r.sub} /> : <EdgeStrip sym={sym} theme={r.sub} rs63={r.rs63Pctile} fields={lp?.cand ?? arch} exitPlan={arch?.exitPlan} />}
      <BarfiPanel s={sym} />
      {!ctx && <StockSetups sym={sym} L={LD} />}
      <div className="ed-hero"><h3><span className="ed-h3t">Where is the edge?</span>
        <span className="ed-lg" tabIndex={0}><button type="button" aria-label="Chart legend">? Legend</button>
          <span className="ed-lg-pop" role="tooltip">
            <p><b>Candles.</b> Hollow body = closed up, solid = closed down. Thin line = 21-day EMA, dashed = 50-day SMA{FP.status === "ok" && FP.fp.avwap ? ", other lines = anchored VWAP from the event, the listing and the base low" : ""}.{!ctx && <> Ink band = entry zone (pivot to pivot + 1 ADR, {e.ind.adr20}%), grey = stretched.</>}</p>
            <p><b>Volume bars.</b>{FP.status === "ok" ? <> Colour = what the big players did that day (delivery value against the stock's own normal): <i style={{ background: FP_SWATCH.ACC }} />buyers adding or soaking up supply <i style={{ background: FP_SWATCH.NEU }} />quiet or churning <i style={{ background: FP_SWATCH.DIS }} />sellers (distribution) <i style={{ background: "var(--card)", borderStyle: "dashed" }} />not measured. Hover a bar for delivery z and late strength.</> : <> Hollow = up day, ink = down day (no footprint file for this stock yet).</>} ▲ = reactor surge with a strong close, ▽ = weak close. E = results filed.</p>
            <p><b>Strip under the volume.</b> Constructive days stand above the line in ink, weak days hang below in ink. The label counts the last 20 days.</p>
            <p><b>Bottom line.</b> RS line against the Nifty 500; a dot = an RS new high (ink if price was not yet at a high). NSE bhavcopy, split and bonus adjusted.</p>
          </span></span></h3>
        {S === null ? <div className="ed-empty" aria-busy="true">Loading chart…</div> : S === "none" ? <div className="ed-empty">No price series.</div> : <>
          <PlotBox make={heroTop} deps={[sym, S, RSS, FP.status]} />
          {FP.status !== "ok" && <FootprintNone state={FP.status} />}
          <PlotBox make={heroBottom} deps={[sym, S, RSS]} />
        </>}
      </div>
      <details className="ed-details ed-layer2" open={ctx}><summary title="Plain words about how this stock usually behaves, then the raw readings behind the verdict (theme tailwind, trend quality, coil) and the 7 raw tiles. Untested, descriptive only.">{card ? "Stock character ▸" : "LAYER 2 ▸ stock character and raw readings: how this stock usually behaves, the readings bars, the 7 raw tiles"}</summary><StockCharacter sym={sym} />
      <div className="sc-prose"><PiNote s={sym} /><ChartNote s={sym} /></div>
      {(() => { const R = RD?.stocks[sym]; return <ReadingPanel r={R} g={R?.theme ? RD?.groups.theme[R.theme] : undefined} />; })()}
      <div className="ed-kpis">
        <Kpi label="PRICE · 1D" value={`₹${e.c}`} delta={pct(d1, 2)} good={d1 == null ? null : d1 >= 0} spark={S && S !== "none" ? S.c.slice(-40) : undefined} />
        <Kpi label="RS PERCENTILE" value={`${Math.round(r.rs63Pctile ?? 0)}`} delta={(r.rs63Pctile ?? 0) >= R.leaderRs ? "leader" : `needs ${R.leaderRs}`} good={(r.rs63Pctile ?? 0) >= R.leaderRs} />
        <Kpi label="TREND INTENSITY" value={(e.ind.ti ?? 0).toFixed(2)} delta={e.ind.tiRising ? "▲ rising" : "▼ falling"} good={e.ind.tiRising} spark={S && S !== "none" ? S.ti.slice(-40) : undefined} />
        <Kpi label="ADR vs ADRMAX" value={`${e.ind.adr20}%`} delta={`max ${e.ind.adrmax ?? "—"}%`} good={null} />
        <Kpi label="RVOL" value={`${e.ind.rvol20 ?? "—"}×`} delta={(e.ind.rvol20 ?? 0) >= 1.5 ? "busy" : "quiet"} good={(e.ind.rvol20 ?? 0) >= 1.5 ? true : null} spark={S && S !== "none" ? S.v.slice(-40) : undefined} />
        <Kpi label="REACTOR" value={r.reactor != null ? r.reactor.toFixed(1) : "—"} delta={`${e.nA}▲ ${e.nD}▼ surges`} good={e.nA > e.nD ? true : e.nD > e.nA ? false : null} />
        <Kpi label="DCR10" value={e.ind.dcr10.toFixed(2)} delta={e.ind.dcr10 >= 0.6 ? "strong closes" : e.ind.dcr10 <= 0.4 ? "weak closes" : "mixed"} good={e.ind.dcr10 >= 0.6 ? true : e.ind.dcr10 <= 0.4 ? false : null} spark={S && S !== "none" ? S.dcr : undefined} />
      </div>
</details>
      {ctx && <details className="ed-details ed-layer2"><summary title="The breakout checklist (Minervini trend template, base shape, RS line). It is the rubric for breakouts, so it sits here and never decides a pullback or reclaim setup.">LAYER 2 ▸ the breakout checklist: trend template 8/8, base, RS line</summary><StockSetups sym={sym} L={LD} /></details>}
      {S && S !== "none" && <details className="ed-details ed-layer2"><summary title="Descriptive tiles: they explain the stock, they never reject it">{card ? "Forensics ▸" : "LAYER 2 ▸ forensics: the 8 stock tiles (fresh or spent, big players, closes, peers, entry ruler)"}</summary><StockDetails S={S} e={e} r={r} edge={edge} rowsBy={rowsBy} fp={FP} /></details>}
      <details className="ed-details"><summary>{card ? "More ▸" : "MORE ▸ plan chart (6 months) and the previous panel"}</summary>{S && S !== "none" && <StockPlan S={S} e={e} r={r} />}<div className="ed-legacy">{legacy}</div></details>
    </div>
  );
}

function StockDetails({ S, e, r, edge, rowsBy, fp }: { S: Series; e: EdgeStock; r: Row; edge: EdgeData; rowsBy: Map<string, Row>; fp: FpState }) {
  const TI = S.ti.map((v, i) => ({ i, d: S.d[i]!, v })).filter((x) => x.v != null) as { i: number; d: string; v: number }[];
  const pk = TI.reduce((a, b) => (b.v > a.v ? b : a), TI[0] ?? { i: 0, d: "", v: 1 });
  const DL = S.dl.slice(-60).map((v, j) => ({ i: j, d: S.d[S.d.length - 60 + j]!, v, up: S.c[S.d.length - 60 + j]! >= S.o[S.d.length - 60 + j]! }));
  const sf = (e.sf ?? []).map(([d, sc, dir, f]) => ({ d, sc, dir, f, lab: md(d) + (dir === "A" ? " ▲" : " ▼") }));
  const DC = S.dcr.map((v, j) => ({ i: j, d: S.d[S.d.length - 20 + j]!, v }));
  const peers = [...rowsBy.values()].filter((x) => x.ind === r.ind).map((x) => ({ s: x.s, rs: x.rs63Pctile, ti: edge.stocks[x.s]?.ind.ti, th: x.sub === r.sub })).filter((p) => p.rs != null && p.ti != null) as { s: string; rs: number; ti: number; th: boolean }[];
  /* SC5 data: every industry member with RS and TI; "k of n above their 50-day average" over the whole industry */
  const pcPts: PeerPoint[] = peers.map((p) => ({ s: p.s, rs: p.rs, ti: p.ti, inSub: p.th, above50: rowsBy.get(p.s)?.above50 ?? null }));
  const indRows = [...rowsBy.values()].filter((x) => x.ind === r.ind);
  const indAbove = { k: indRows.filter((x) => x.above50 === true).length, n: indRows.filter((x) => x.above50 != null).length };
  const G = S.greens, k = S.k, top = G[k - 1] ?? 0;
  const bins: { x0: number; x1: number; n: number }[] = []; const mx = Math.ceil(Math.max(...G, 1)); const bw = Math.max(0.5, mx / 16);
  for (let x = 0; x < mx; x += bw) bins.push({ x0: x, x1: x + bw, n: G.filter((g) => g >= x && g < x + bw).length });
  const ticks = (n: number, step: number, D: { d: string }[]) => ({ domain: [-1, n], ticks: Array.from({ length: Math.ceil(n / step) }, (_, j) => j * step), tickFormat: (i: number) => md(D[i]?.d ?? ""), tickSize: 3, label: null });
  // RS lines: stock vs its theme vs market, rebased on the same 120 dates as the indexes.
  const D = edge.idxDates, c0i = S.d.indexOf(D[0]!); const sx = D.map((d) => { const i = S.d.indexOf(d); return i >= 0 && c0i >= 0 ? +((S.c[i]! / S.c[c0i]! - 1) * 100).toFixed(2) : null; });
  const thI = edge.idx.themes[r.sub] ?? [], mk = edge.idx.market;
  const last = (a: (number | null)[]) => { for (let i = a.length - 1; i >= 0; i--) if (a[i] != null) return a[i]!; return null; };
  const vsT = (last(sx) ?? 0) - (last(thI) ?? 0), vsM = (last(sx) ?? 0) - (last(mk) ?? 0);
  const tSp = Math.max(...peers.map((p) => p.ti)) - Math.min(...peers.map((p) => p.ti)) || 0.2; const self = peers.filter((p) => p.s === r.s); const pkS = pickLabels([...self, ...[...peers].sort((a, b) => b.rs * b.ti - a.rs * a.ti).filter((p) => p.s !== r.s)], 4, tSp).filter((p) => p.s !== r.s);
  return (
    <div className="ed-grid">
      {(() => {
        // Decline forensics: only when the stock is down at least 1 ADR over 3 days. Needs the footprint file's `forensics` block (TODO(producer): footprint.decline_forensics per stock).
        const n = S.c.length, down3 = n > 3 ? (S.c[n - 1]! / S.c[n - 4]! - 1) * 100 : 0, adrs = e.ind.adr20 ? -down3 / e.ind.adr20 : 0;
        if (!(adrs >= 1)) return null;
        const fx = fp.status === "ok" ? fp.fp.forensics : undefined;
        return (
          <Tile badge="decline_forensics" q="Why did it fall?" sub={`Down ${(-down3).toFixed(1)}% in 3 days: ${adrs.toFixed(1)} daily ranges`} verdict={fx ? FORENSIC_WORDS[fx.label] ?? fx.label : "Cause not known yet"} tone={fx?.label === "DISTRIBUTION" ? "down" : undefined}>
            {fx ? <div className="ed-fx"><b>{fx.label.replace(/_/g, " ")}</b>{fx.damageAdr != null && <span>its own damage {fx.damageAdr.toFixed(1)} ADR</span>}{fx.distShare != null && <span>{Math.round(fx.distShare * 100)}% of down days were distribution</span>}{fx.reason && <span>{fx.reason}</span>}</div>
              : <div className="ed-empty is-compact">{fp.status === "loading" ? "Loading…" : "Needs the stock's footprint file (forensics block). Not built for this stock yet."}</div>}
          </Tile>
        );
      })()}
      <Tile q="Is it beating its theme and the market?" sub="Return since the window start, 120 sessions (rebased %)" verdict={`${vsT >= 0 ? "Ahead of" : "Behind"} its theme by ${Math.abs(vsT).toFixed(1)} pts · ${vsM >= 0 ? "ahead of" : "behind"} the market by ${Math.abs(vsM).toFixed(1)} pts`} tone={vsT >= 0 && vsM >= 0 ? "up" : "down"}>
        <Lines D={D} series={[{ name: "market", v: mk, dash: true }, { name: "theme", v: thI }, { name: r.s, v: sx, hi: true }]} />
      </Tile>
      {(() => {
        const ST = stretchSeries(S, e.ind.adr20), L = ST.slice(-120).map((x, j) => ({ ...x, j })), own = ST.slice(-250).map((x) => x.v), cur = ST[ST.length - 1]?.v ?? 0, pc = pctile(own, cur), p50 = quantile(own, 0.5), p80 = quantile(own, 0.8);
        const word = pc == null ? "no history yet" : pc >= 80 ? "spent" : pc <= 40 ? "fresh" : "in between";
        const top0 = Math.max(p80 + 0.5, ...L.map((x) => x.v)), bot = Math.min(0, ...L.map((x) => x.v)), top = top0 + 0.18 * (top0 - bot + 0.4) /* headroom above the data: the "spent zone" label sits in it, so it can never be drawn across the price line */;
        return (
          <Tile badge="stretch_fresh_vs_spent" q="Is it fresh or spent?" sub="Close above its 21-day average, in daily ranges (ADR), against the stock's own last 250 days" verdict={`${Math.abs(cur).toFixed(1)} ADR ${cur >= 0 ? "above" : "below"} its 21-day average · ${pc ?? "–"}th pct of its own days: ${word}`} tone={pc != null && pc >= 80 ? "down" : pc != null && pc <= 40 ? "up" : undefined}>
            <PlotBox deps={[S]} make={(w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 40, marginRight: 80, x: ticks(L.length, 30, L), y: { grid: true, tickSize: 0, label: null, domain: [bot - 0.2, top + 0.2] },
              marks: [Plot.rectY([1], { x1: -1, x2: L.length, y1: p80, y2: top + 0.2, fill: DOWN, fillOpacity: 0.08 }), Plot.text([1], { x: 0, y: top + 0.2, text: () => "spent zone: top 20% of its own days", dy: 13, textAnchor: "start", fill: DOWN, fontSize: 11, fontWeight: 700 }),
                Plot.ruleY([p50], { stroke: INK, strokeDasharray: "3 3" }), Plot.text([1], { x: L.length, y: p50, text: () => "its typical", dx: 6, dy: cur >= p50 ? 12 : -4, textAnchor: "start", fontSize: 11, fill: INK }),
                Plot.lineY(L, { x: "j", y: "v", stroke: INK, strokeWidth: 1.8 }), Plot.dot([L[L.length - 1]], { x: "j", y: "v", fill: BLUE, r: 4.5 }),
                Plot.text([L[L.length - 1]], { x: "j", y: "v", text: (t: { v: number }) => `${t.v.toFixed(1)} now`, dx: 8, textAnchor: "start", fontWeight: 700, fill: BLUE }),
                Plot.tip(L, Plot.pointerX({ x: "j", y: "v", ...tip, title: (t: { d: string; v: number }) => `${md(t.d)} · ${t.v.toFixed(2)} ADR from the 21-day average` }))] })} />
          </Tile>
        );
      })()}
      <Tile badge="footprint_classes" q="What are the big players doing?" sub={fp.status === "ok" ? "Delivery value against its own normal (height), what the day looked like (colour, three classes), late strength (triangle row), 60 sessions" : fp.status === "loading" ? "Footprint loading" : "Footprint not built for this stock. Delivery % is shown instead; it is biased by sector, so read it loosely"}
        verdict={fp.status === "ok" ? `Latest: ${footprintWord(fp.fp.latest)} · z ${fp.fp.dvz != null ? fp.fp.dvz.toFixed(1) : "n/a"} · late ${fp.fp.ls != null ? (fp.fp.ls >= 0 ? "+" : "") + fp.fp.ls.toFixed(2) : "n/a"}` : `Today ${e.ind.deliv ?? "—"}% delivered · volume ${e.ind.rvol20 ?? "—"}× the 20-day usual`} tone={fp.status === "ok" ? (fp.fp.latest === "ACCUMULATION" || fp.fp.latest === "HEAVY_DELIVERY_UP" ? "up" : fp.fp.latest === "DISTRIBUTION" ? "down" : undefined) : (e.ind.deliv ?? 0) >= 60 ? "up" : undefined}>
        {fp.status === "ok" ? <><FootprintPane fp={fp.fp} S={S} from={Math.max(0, S.d.length - 60)} mr={20} h={200} /><div className="ed-legend ed-fp-leg">{FP_LEGEND.map(([k, w]) => <span key={k}><i style={{ background: FP_SWATCH[k] }} /> {w}</span>)} · triangle row = late strength (▲ strong, ▼ weak)</div></> : <PlotBox deps={[S]} make={(w) => { const SU = sf.map((s) => ({ ...s, i: DL.findIndex((x) => x.d === s.d) })).filter((s) => s.i >= 0); return Plot.plot({ ...base, width: w, height: 200, marginLeft: 40, marginRight: 20, x: ticks(60, 15, DL), y: { grid: true, tickSize: 0, label: null, domain: [0, 108], ticks: [0, 25, 50, 75, 100], tickFormat: (v: number) => `${v}%` },
          marks: [Plot.rectY(DL.filter((x) => x.v != null), { x1: (x: { i: number }) => x.i - 0.38, x2: (x: { i: number }) => x.i + 0.38, y: "v", fill: (x: { v: number }) => (x.v >= 60 ? BLUE : GREY) }), Plot.ruleY([60], { stroke: INK, strokeDasharray: "3 3" }),
            Plot.text(SU.map((s, j) => ({ ...s, j })), { x: "i", y: (s: { j: number }) => 104 - (s.j % 3) * 12, text: (s: { dir: string }) => (s.dir === "A" ? "▲" : "▼"), fill: (s: { dir: string }) => (s.dir === "A" ? UP : DOWN), fontSize: 13 }),
            Plot.tip(DL, Plot.pointerX({ x: "i", y: "v", ...tip, title: (x: { d: string; v: number | null }) => `${md(x.d)} delivery ${x.v ?? "—"}%` }))] }); }} />}
      </Tile>
      <Tile q="How big can a day get?" sub={`Ranges of the ${G.length} up days in 250 sessions; ink = biggest 15% (ADRMAX)`} verdict={`ADRMAX ${e.ind.adrmax ?? "—"}% · usual ${e.ind.adr20}% · today ${e.ind.todayRange ?? "—"}%${e.ind.thrust ? " — a thrust day" : ""}`} tone={e.ind.thrust ? "up" : undefined}>
        <PlotBox deps={[S]} make={(w) => { const M = ([[e.ind.adr20, "usual", INK], [e.ind.todayRange, "today", DOWN], [e.ind.adrmax, "ADRMAX", BLUE]] as [number | null, string, string][]).filter(([v]) => v != null).sort((a, b) => a[0]! - b[0]!);
          return Plot.plot({ ...base, width: w, height: 200, marginTop: 50, marginLeft: 34, marginRight: 24, x: { label: null, tickFormat: (v: number) => `${v}%` }, y: { grid: true, tickSize: 0, label: null },
          marks: [Plot.rectY(bins, { x1: "x0", x2: "x1", y: "n", inset: 1, fill: (b: { x0: number }) => (b.x0 + bw > top ? BLUE : GREY) }),
            ...M.flatMap(([v, t, c], j) => [Plot.ruleX([v], { stroke: c, strokeWidth: 1.6, strokeDasharray: "4 3" }), Plot.text([v], { x: (x: number) => x, frameAnchor: "top", text: () => `${t} ${v}%`, dy: -44 + j * 14, textAnchor: "middle", fill: c, fontWeight: 700, fontSize: 11 })])] }); }} />
      </Tile>
      <Tile q="Are closes strong?" sub="Where each day closed in its range (DCR), 20 sessions; 1 = at the high" verdict={`DCR10 ${e.ind.dcr10.toFixed(2)} · ${S.dcr.filter((v) => v >= 0.7).length} strong, ${S.dcr.filter((v) => v <= 0.3).length} weak closes`} tone={e.ind.dcr10 >= 0.6 ? "up" : e.ind.dcr10 <= 0.4 ? "down" : undefined}>
        <PlotBox deps={[S]} make={(w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 34, marginRight: 20, x: ticks(20, 5, DC), y: { grid: true, tickSize: 0, label: null, domain: [0, 1] },
          marks: [Plot.rectY([1], { x1: -1, x2: 20, y1: 0.7, y2: 1, fill: UP, fillOpacity: 0.1 }), Plot.rectY([1], { x1: -1, x2: 20, y1: 0, y2: 0.3, fill: DOWN, fillOpacity: 0.07 }), Plot.ruleX(DC, { x: "i", y1: 0, y2: "v", stroke: (x: { v: number }) => (x.v >= 0.7 ? UP : x.v <= 0.3 ? DOWN : GREY), strokeWidth: 2.4 }),
            Plot.dot(DC, { x: "i", y: "v", r: 4.5, fill: (x: { v: number }) => (x.v >= 0.7 ? UP : x.v <= 0.3 ? DOWN : GREY), stroke: INK, strokeWidth: 0.6, tip: tip, title: (x: { d: string; v: number }) => `${md(x.d)} DCR ${x.v.toFixed(2)}` }),
            Plot.text([1], { x: 19, y: 0.97, text: () => "strong", textAnchor: "end", fill: UP, fontSize: 11 }), Plot.text([1], { x: 19, y: 0.03, text: () => "weak", textAnchor: "end", fill: DOWN, fontSize: 11 })] })} />
      </Tile>
      <Tile compact={!sf.length} q="Did surges follow through?" sub={sf.length ? "Move 5 sessions after each reactor surge (▲ strong close, ▼ weak), 40 sessions" : "No surges to follow"} verdict={sf.length ? `${sf.filter((s) => (s.f ?? 0) > 0).length} of ${sf.filter((s) => s.f != null).length} higher 5 sessions later` : "No surges in 40 sessions"}>
        {sf.length ? <PlotBox deps={[S]} make={(w) => surgeTile(w, sf)} /> : <div className="ed-empty is-compact">No reactor surges in 40 sessions. The footprint tile shows what the big players did instead.</div>}
      </Tile>
      <Tile q="Is it the best in its industry?" sub="Industry peers: RS rank (→) vs Trend Intensity (↑)" verdict={`${r.s}: RS ${Math.round(r.rs63Pctile ?? 0)}, TI ${(e.ind.ti ?? 0).toFixed(2)} · ${peers.filter((p) => p.rs > (r.rs63Pctile ?? 0) && p.ti > (e.ind.ti ?? 0)).length} peers stronger on both`}>
        <PeerScatter points={pcPts} self={r.s} subName={r.sub} subN={indRows.filter((x) => x.sub === r.sub).length} above={indAbove} classic={<PlotBox deps={[S]} make={(w) => Plot.plot({ ...base, width: w, height: 200, marginLeft: 40, marginRight: 24, x: { domain: [0, 100], grid: true, label: "RS percentile →", labelAnchor: "right" }, y: { grid: true, label: null },
          marks: [Plot.rect([1], { x1: 50, x2: 100, y1: 1, y2: Math.max(1.1, ...peers.map((p) => p.ti)) + 0.03, fill: UP, fillOpacity: 0.08 }), Plot.ruleY([1], { stroke: INK, strokeDasharray: "3 3" }),
            Plot.dot(peers.filter((p) => p.s !== r.s), { x: "rs", y: "ti", r: 3.5, fill: (p: { th: boolean }) => (p.th ? INK : GREY), fillOpacity: 0.75, tip: tip, title: (p: { s: string; rs: number; ti: number }) => `${p.s}\nRS ${Math.round(p.rs)} · TI ${p.ti.toFixed(2)}` }),
            Plot.text(pkS, { x: "rs", y: "ti", text: "s", dy: -9, fontSize: 11, fill: INK }),
            Plot.dot(peers.filter((p) => p.s === r.s), { x: "rs", y: "ti", r: 7, fill: BLUE, stroke: INK }), Plot.text(peers.filter((p) => p.s === r.s), { x: "rs", y: "ti", text: "s", dx: -11, textAnchor: "end", fill: BLUE, fontWeight: 700, fontSize: 12, stroke: PAPER, strokeWidth: 3, paintOrder: "stroke" })] })} />} />
      </Tile>
      <Tile badge="room" q="Where is the price on the entry ruler?" sub="Risk → pivot → entry zone (1 ADR) → stretched (2 ADR)" verdict={e.state === "in" ? `In the entry zone, ${e.ext.toFixed(1)} ADR above the pivot` : e.state === "below" ? `Below the pivot by ${(-e.ext).toFixed(1)} ADR` : `${e.ext.toFixed(1)} ADR above the pivot — ${e.state === "near" ? "just over the zone" : "stretched"}`} tone={e.state === "in" ? "up" : "down"} wide>
        <PlotBox deps={[S]} make={(w) => { const lo = Math.min(e.risk, e.c) * 0.985, hi = Math.max(e.stretch * 1.04, e.c * 1.02);
          const L = [{ x: e.risk, t: `RISK ₹${e.risk}`, c: DOWN, up: false }, { x: e.pivot, t: `PIVOT ₹${e.pivot}`, c: INK, up: true }, { x: e.zone[1], t: `ZONE TOP ₹${e.zone[1]}`, c: BLUE, up: false }, { x: e.stretch, t: `STRETCHED ₹${e.stretch}`, c: DOWN, up: true }];
          return Plot.plot({ ...base, width: w, height: 110, marginTop: 30, marginBottom: 30, marginLeft: 20, marginRight: 20, x: { domain: [lo, hi], tickFormat: (v: number) => `₹${v}`, label: null }, y: { axis: null, domain: [0, 1] },
            marks: [Plot.rect([1], { x1: lo, x2: e.pivot, y1: 0.3, y2: 0.7, fill: DOWN, fillOpacity: 0.12 }), Plot.rect([1], { x1: e.zone[0], x2: e.zone[1], y1: 0.2, y2: 0.8, fill: BLUE, fillOpacity: 0.25, stroke: BLUE }),
              Plot.rect([1], { x1: e.zone[1], x2: e.stretch, y1: 0.3, y2: 0.7, fill: GREY, fillOpacity: 0.3 }), Plot.rect([1], { x1: e.stretch, x2: hi, y1: 0.3, y2: 0.7, fill: DOWN, fillOpacity: 0.2 }),
              Plot.ruleX(L, { x: "x", y1: 0.1, y2: 0.9, stroke: "c", strokeWidth: 1.5 }), Plot.text(L.filter((d) => d.up), { x: "x", y: 1, text: "t", fill: "c", fontWeight: 700, fontSize: 11, dy: -8 }), Plot.text(L.filter((d) => !d.up), { x: "x", y: 0, text: "t", fill: "c", fontWeight: 700, fontSize: 11, dy: 10 }),
              Plot.ruleX([e.c], { y1: 0, y2: 1, stroke: INK, strokeWidth: 3 }), Plot.dot([e.c], { x: (v: number) => v, y: 0.5, r: 8, fill: BLUE, stroke: INK, strokeWidth: 1.5 }), Plot.text([e.c], { x: (v: number) => v, y: 0.5, text: () => `NOW ₹${e.c}`, dx: 12, textAnchor: "start", fontWeight: 700, fontSize: 12.5, fill: INK, stroke: PAPER, strokeWidth: 4, paintOrder: "stroke" })] }); }} />
      </Tile>
    </div>
  );
}

function StockPlan({ S, e, r }: { S: Series; e: EdgeStock; r: Row }) {
  const P = r.plan; const lv = ([[P?.entry, "BUY", BLUE], [P?.stop, "EXIT", DOWN], [P?.target, "TARGET", UP]] as [number | null | undefined, string, string][]).filter(([v]) => v != null) as [number, string, string][];
  const plan = (w: number) => { const { B, marks } = ohlcMarks(S, 0), n = B.length; const lo = Math.min(...B.map((b) => b.l), ...lv.map((x) => x[0])), hi = Math.max(...B.map((b) => b.h), ...lv.map((x) => x[0]));
    const wrap = document.createElement("div");
    wrap.append(Plot.plot({ ...base, width: w, height: 240, marginLeft: 56, marginRight: 120, marginBottom: 20, x: { domain: [-1, n], ticks: B.filter((_, j) => j % 20 === 0).map((b) => b.i), tickFormat: (i: number) => md(B[i]?.d ?? ""), tickSize: 3, label: null }, y: { grid: true, tickSize: 0, label: null, domain: [lo * 0.98, hi * 1.02], tickFormat: (v: number) => `₹${v}` },
      marks: [Plot.rectY([1], { x1: -1, x2: n, y1: e.zone[0], y2: e.zone[1], fill: BLUE, fillOpacity: 0.1 }), ...marks, Plot.ruleY([e.pivot], { stroke: INK, strokeDasharray: "1.5 3", strokeWidth: 1.6 }),
        ...lv.flatMap(([v, l, c]) => [Plot.ruleY([v], { stroke: c, strokeWidth: 1.4 }), Plot.text([1], { x: n, y: v, text: () => `${l} ₹${v}`, dx: 6, textAnchor: "start", fill: c, fontWeight: 700, fontSize: 11 })]),
        Plot.tip(B, Plot.pointerX({ x: "i", y: "c", ...tip, title: (b: { d: string; o: number; h: number; l: number; c: number }) => `${md(b.d)}\nO ${b.o}  H ${b.h}\nL ${b.l}  C ${b.c}` }))] }));
    wrap.append(volPlot(S, 0, w, 120, e.eDate)); return wrap; };
  return <div className="ed-grid"><Tile wide q="Where is the plan?" sub={`Daily OHLC bars, ${S.d.length} sessions, with the plan levels${P?.pattern ? ` (${P.pattern})` : ""}`} verdict={lv.length ? `Buy ₹${P?.entry} · exit ₹${P?.stop} · target ₹${P?.target ?? "—"}${P?.rr != null ? ` · R:R ${P.rr.toFixed(1)}` : ""}` : "No plan levels for this stock; zones come from the pivot"}><PlotBox deps={[S]} make={plan} /></Tile></div>;
}

/* =============================== THEME =============================== */
export function EdgeThemeDrawer({ kind, name, t, edge, rowsBy, members, meta, parents, onStock, onClose, legacy, rowRank, rowWin }: { rowRank?: number; rowWin?: RowWin; parents: { ind?: string; sector?: string }; kind: "theme" | "industry"; name: string; t: EdgeTheme | undefined; edge: EdgeData; rowsBy: Map<string, Row>; members: string[]; meta: ReactNode; onStock: (s: string) => void; onClose: () => void; legacy: ReactNode }) {
  const RD = useReadings();
  const LD = useLeaders();
  const [moreOpen, setMoreOpen] = useState(false);
  if (!t) return <><Head title={name} sub={meta} onClose={onClose} /><div className="ed-empty">No edge signals for this group.</div><div className="ed-legacy">{legacy}</div></>;
  const R = edge.rules, D = edge.rankDates, uni = Object.keys(kind === "industry" ? edge.industries : edge.themes).length, par = kind === "industry" ? "sector" : "industry";
  const why = [`derived rank up ≥ ${R.climbPlaces} places in ${R.climbWindow} sessions`, `≥ ${R.broadPct}% of members above the 50-day average, not falling`, `members: strong-close surges > weak, at least ${R.minAccum}`, `money-weighted 20-day return above its ${par}'s`, `≥ 1 member: leader, ≥ ${R.tradeablePasses}/5 stock signals, ₹${R.minAdtvCr} Cr+/day`];
  const b0 = t.breadth[t.breadth.length - 1] ?? 0;
  const viz = [<Bullet v={t.climb} lo={-40} hi={100} okLo={R.climbPlaces} okHi={100} label={`≥${R.climbPlaces}`} />, <Bullet v={b0} lo={0} hi={100} okLo={R.broadPct} okHi={100} label={`≥${R.broadPct}%`} />, <Units a={t.nA} d={t.nD} />,
    (() => { const a = t.t20 ?? 0, b = t.ind20 ?? 0, lo = Math.min(a, b, 0) - 1, hi = Math.max(a, b, 0) + 1, X = (x: number) => 6 + ((x - lo) / (hi - lo)) * 188; return <svg viewBox="0 0 200 26" height="26" className="ed-bullet"><line x1={X(0)} x2={X(0)} y1="2" y2="24" stroke={GREY} /><line x1={X(b)} x2={X(a)} y1="13" y2="13" stroke={a > b ? UP : DOWN} strokeWidth="3" /><circle cx={X(b)} cy="13" r="4" fill={Tv.onSolid} stroke={INK} /><circle cx={X(a)} cy="13" r="5" fill={BLUE} stroke={INK} /></svg>; })(),
    <svg viewBox="0 0 200 26" height="26" className="ed-bullet">{t.top.map(([, p], i) => <g key={i} transform={`translate(${4 + i * 66},4)`}>{[0, 1, 2, 3, 4].map((k) => <rect key={k} x={k * 11} y="4" width="9" height="9" fill={k < p ? UP : "none"} stroke={INK} />)}</g>)}</svg>];
  const RK = t.rank.map((r, i) => ({ i, d: D[i]!, r })), BR = t.breadth.map((b, i) => ({ i, d: D[i]!, b })).filter((x) => x.b != null) as { i: number; d: string; b: number }[];
  const si = Math.max(0, D.indexOf(t.since)), n = D.length, climbing = t.checks[0]![1];
  const SU = members.flatMap((s) => (rowsBy.get(s)?.reactorHist ?? []).map(([d, , dir]) => ({ s, i: D.indexOf(d), dir }))).filter((x) => x.i >= 0);
  const xt = { domain: [-0.5, n - 0.5], ticks: Array.from({ length: Math.ceil(n / 10) }, (_, j) => j * 10), tickFormat: (i: number) => md(D[i] ?? ""), tickSize: 3, label: null };
  const hero = (w: number) => { const wrap = document.createElement("div");
    wrap.append(Plot.plot({ ...base, width: w, height: 200, marginLeft: 44, marginRight: 140, marginBottom: 6, x: { ...xt, axis: null }, y: { reverse: true, grid: true, tickSize: 0, label: "rank ↑ better", domain: [1, uni] },
      marks: [Plot.rectY([1], { x1: si, x2: n - 1, y1: 1, y2: uni, fill: BLUE, fillOpacity: climbing ? 0.09 : 0.03 }), Plot.ruleX([si], { stroke: BLUE, strokeDasharray: "4 3" }),
        Plot.text([1], { x: si, y: 1, text: () => (climbing ? `MONEY ROTATING IN SINCE ${t.sinceTxt.toUpperCase()}` : `RANK LOW ${t.sinceTxt.toUpperCase()} · CLIMB TOO SMALL`), dx: 4, dy: 9, textAnchor: "start", fill: BLUE, fontWeight: 700, fontSize: 11 }),
        Plot.ruleY([Math.round(uni / 4)], { stroke: GREY, strokeDasharray: "2 3" }), Plot.text([1], { x: 0, y: Math.round(uni / 4), text: () => "top 25%", dy: -5, textAnchor: "start", fill: GREY, fontSize: 11 }),
        Plot.lineY(RK, { x: "i", y: "r", stroke: INK, strokeWidth: 2, curve: "step-after" }), Plot.dot([RK[n - 1]], { x: "i", y: "r", r: 5, fill: BLUE, stroke: INK }),
        Plot.text([RK[n - 1]], { x: "i", y: "r", text: (d: { r: number }) => `#${d.r} (${t.climb >= 0 ? "+" : ""}${t.climb} in 20d)`, dx: 9, textAnchor: "start", fontWeight: 700, fontSize: 12, fill: BLUE }),
        Plot.tip(RK, Plot.pointerX({ x: "i", y: "r", ...tip, title: (d: { d: string; r: number }) => `${md(d.d)} rank #${d.r} of ${uni}` }))] }));
    wrap.append(Plot.plot({ ...base, width: w, height: 110, marginTop: 8, marginLeft: 44, marginRight: 140, x: { ...xt, ticks: xt.ticks.filter((i) => i > 0) }, y: { domain: [0, 100], ticks: [0, 50, 100], grid: true, tickSize: 0, label: null, tickFormat: (v: number) => `${v}%` },
      marks: [Plot.rectY([1], { x1: 0, x2: n - 1, y1: R.broadPct, y2: 100, fill: UP, fillOpacity: 0.08 }), Plot.areaY(BR, { x: "i", y: "b", fill: INK, fillOpacity: 0.08, curve: "step-after" }), Plot.lineY(BR, { x: "i", y: "b", stroke: INK, strokeWidth: 1.6, curve: "step-after" }),
        Plot.ruleX(SU, { x: "i", y1: 0, y2: 14, stroke: (s: { dir: string }) => (s.dir === "A" ? UP : DOWN), strokeWidth: 2.5 }),
        Plot.text(BR.slice(-1), { x: "i", y: "b", text: (d: { b: number }) => `${d.b}% > 50-day`, dx: 9, textAnchor: "start", fontWeight: 700, fontSize: 11 }),
        Plot.tip(SU, Plot.pointerX({ x: "i", y: 7, ...tip, title: (s: { s: string; i: number; dir: string }) => `${s.s} surge ${md(D[s.i]!)}\n${s.dir === "A" ? "strong" : "weak"} close` }))] }));
    return wrap; };
  return (
    <div className="ed-root sc-card tcv-root">
      {/* CARDS v2 (8 Nov 2026): the designed theme face; every v1 panel below keeps its place in "Everything else on this group" */}
      <ThemeCardV2 kind={kind} name={name} t={t} edge={edge} rowsBy={rowsBy} members={members} meta={meta} rowRank={rowRank} rowWin={rowWin} onStock={onStock} onClose={onClose} />
      <details className="tcv-more" data-el="TC-MORE" onToggle={(ev) => setMoreOpen((ev.currentTarget as HTMLDetailsElement).open)}>
      <summary title="The v1 panels, unchanged: phase note, trend-template line, the five group checks, tailwind, 7 KPIs, rank and breadth chart, top 3, members and details, the previous panel">Everything else on this group ▸</summary>
      {moreOpen && <>
      <p className="sc-old">{`Share above the 50-day average ${Math.round(b0)}% · strong-close surges ${t.nA}, weak ${t.nD} · ${oldEdgeScoreLine(t.passes, t.checks.length)}`}</p>
      <PhaseNote p={(kind === "industry" ? edge.phase?.industries : edge.phase?.themes)?.[name]} />
      <GroupTTLine g={(kind === "industry" ? LD?.industries : LD?.themes)?.[name]} name={name} />
      <Strip checks={t.checks} viz={viz} why={why} />
      {(() => { const g = RD?.groups[kind][name]; return g ? <div className="rd-row-h" style={{ margin: "4px 0" }}><b>Theme tailwind</b><TailwindBar g={g} w={90} /><span className="rd-sent">{g.why}</span></div> : null; })()}
      {(() => { const MS = members.map((s) => edge.stocks[s]).filter((x): x is EdgeStock => !!x); const MR = members.map((s) => rowsBy.get(s)).filter((x): x is Row => !!x);
        const chM = med(MS.map((x) => x.ind.chop)), vsM = twAvg(MS.map((x, i) => [x.ind.vscore, MR[i]?.adtvCr ?? null])), r20 = twAvg(MR.map((x) => [x.ret["1M"], x.adtvCr]));
        const tiS = MS.length ? Math.round((100 * MS.filter((x) => (x.ind.ti ?? 0) >= R.tiStrong).length) / MS.length) : null;
        const sgS = MR.length ? Math.round((100 * MR.filter((x) => x.reactorSurge).length) / MR.length) : null, sgTop = [...MR].filter((x) => x.reactor != null).sort((a, b) => (b.reactor ?? 0) - (a.reactor ?? 0))[0];
        return <div className="ed-kpis">
          <Kpi label="RANK" value={`#${t.rank[t.rank.length - 1]}`} delta={`${t.climb >= 0 ? "▲" : "▼"} ${Math.abs(t.climb)} in 20d`} good={t.climb > 0 ? true : t.climb < 0 ? false : null} spark={t.rank.map((x) => -x)} />
          <Kpi label="1M · MONEY-WEIGHTED" value={pct(r20)} delta={t.ind20 != null ? `${par} ${pct(t.ind20)}` : undefined} good={r20 == null ? null : r20 >= 0} />
          <Kpi label="BREADTH > 50D" value={`${b0}%`} delta={`${(b0 - (t.breadth[t.breadth.length - 11] ?? b0)) >= 0 ? "+" : ""}${b0 - (t.breadth[t.breadth.length - 11] ?? b0)} in 10d`} good={b0 >= R.broadPct} spark={t.breadth} />
          <Kpi label="SURGING NOW" value={sgS != null ? `${sgS}%` : "—"} delta={`${sgTop ? `busiest ${sgTop.s} ${sgTop.reactor!.toFixed(1)} · ` : ""}${t.nA}▲ ${t.nD}▼ surges`} good={t.nA > t.nD ? true : t.nD > t.nA ? false : null} />
          <Kpi label="STRONG TREND (TI)" value={tiS != null ? `${tiS}%` : "—"} delta={`share with TI ≥ ${R.tiStrong}`} good={tiS != null ? tiS >= 50 : null} />
          <Kpi label="CHOP (MEDIAN)" value={chM != null ? chM.toFixed(0) : "—"} delta={chM != null && chM < 50 ? "trending" : "choppy"} good={chM != null ? chM < 50 : null} />
          <Kpi label="VOL. SCORE (WTD.)" value={vsM != null ? vsM.toFixed(1) : "—"} good={null} />
        </div>; })()}
      <div className="ed-main">
        <div className="ed-hero"><h3>Is money rotating in? {kind === "industry" ? "Industry" : "Theme"} rank (derived, of {uni}) and breadth, {n} sessions</h3><PlotBox make={hero} deps={[name]} />
          <div className="ed-legend">rank = the leaders' 63-session return (top 3 / 20% of members) vs every {kind} (derived from bhavcopy) · ticks at the bottom = member reactor surges (green strong close, red weak)</div></div>
        <div className="ed-side"><h3>Top 3 to act on</h3>{t.top.length ? t.top.map(([s, p, v]) => { const r = rowsBy.get(s); const sq = (r?.seq ?? []).slice(-20); const cum: number[] = []; let acc = 100; for (const x of sq) { acc *= 1 + (x ?? 0) / 100; cum.push(acc); }
          const lo = Math.min(...cum), hi = Math.max(...cum); const pts = cum.map((y, i) => `${(i * 90) / Math.max(1, cum.length - 1)},${(2 + 22 * (1 - (y - lo) / (hi - lo || 1))).toFixed(1)}`).join(" ");
          return <div key={s} className="ed-top" role="button" tabIndex={0} onClick={() => onStock(s)} onKeyDown={(ev) => { if (ev.key === "Enter") onStock(s); }}><b>{s}</b><F2Spark values={cum} w={90} h={26} hero={false} title={`${s}: last 20 sessions`} /><VerdictStamp v={v} small />
            <small>₹{r?.px ?? "—"} · RS {Math.round(r?.rs63Pctile ?? 0)} · <span className="ed-pd">{[0, 1, 2, 3, 4].map((k) => <i key={k} className={k < p ? "on" : ""} />)}</span> {p}/5</small></div>; }) : <div className="ed-empty">No members with data.</div>}</div>
      </div>
      <ThemeDetails kind={kind} name={name} parents={parents} members={members} rowsBy={rowsBy} edge={edge} onStock={onStock} />
      <div className="ed-legacy">{legacy}</div>
      </>}
      </details>
    </div>
  );
}

function ThemeDetails({ kind, name, parents, members, rowsBy, edge, onStock }: { kind: "theme" | "industry"; name: string; parents: { ind?: string; sector?: string }; members: string[]; rowsBy: Map<string, Row>; edge: EdgeData; onStock: (s: string) => void }) {
  const M = members.map((s) => rowsBy.get(s)).filter((r): r is Row => !!r);
  const L = M.map((r) => ({ s: r.s, v: r.ret["1M"] ?? 0 })).sort((a, b) => b.v - a.v);
  const mean = L.reduce((a, x) => a + x.v, 0) / Math.max(1, L.length);
  // Big groups (industries): show the 15 best and 15 worst; the middle is one "others" step in the waterfall.
  const big = L.length > 30, LS = big ? [...L.slice(0, 15), ...L.slice(-15)] : L;
  const steps = big ? [...L.slice(0, 15), { s: `${L.length - 30} others`, v: L.slice(15, -15).reduce((a, x) => a + x.v, 0) }, ...L.slice(-15)] : L;
  let acc = 0; const WF = steps.map((x) => { const c = x.v / L.length; const o = { s: x.s, x1: acc, x2: acc + c, v: c, total: false }; acc += c; return o; }); WF.push({ s: "Group (mean)", x1: 0, x2: mean, v: mean, total: true });
  const HM = M.filter((r) => LS.some((x) => x.s === r.s)).flatMap((r) => r.seq.slice(-20).map((v, i) => ({ s: r.s, i, v })));
  const SC = M.map((r) => ({ s: r.s, rs: r.rs63Pctile, ti: edge.stocks[r.s]?.ind.ti, t: r.adtvCr ?? 0 })).filter((p) => p.rs != null && p.ti != null) as { s: string; rs: number; ti: number; t: number }[];
  const [sortK, setSortK] = useState<string>("ti"); const [asc, setAsc] = useState(false);
  const cols: [string, string, (r: Row) => number | null][] = [["ti", "TI", (r) => edge.stocks[r.s]?.ind.ti ?? null], ["chop", "ChopScore", (r) => edge.stocks[r.s]?.ind.chop ?? null], ["adr20", "ADR20", (r) => edge.stocks[r.s]?.ind.adr20 ?? null], ["adrmax", "ADRMAX", (r) => edge.stocks[r.s]?.ind.adrmax ?? null], ["rvol20", "RVOL", (r) => edge.stocks[r.s]?.ind.rvol20 ?? null], ["dcr", "DCR", (r) => edge.stocks[r.s]?.ind.dcr ?? null], ["vscore", "Vol. Score", (r) => edge.stocks[r.s]?.ind.vscore ?? null], ["passes", "Signals", (r) => edge.stocks[r.s]?.passes ?? null]];
  const get = cols.find((c) => c[0] === sortK)![2]; const T = [...M].sort((a, b) => ((get(a) ?? -1e9) - (get(b) ?? -1e9)) * (asc ? 1 : -1));
  const h = Math.max(150, 18 * LS.length + 30);
  const D = edge.idxDates, own = (kind === "industry" ? edge.idx.industries[name] : edge.idx.themes[name]) ?? [];
  const ctx: { name: string; v: (number | null)[]; hi?: boolean; dash?: boolean }[] = [{ name: "market", v: edge.idx.market, dash: true }];
  if (parents.sector && edge.idx.sectors[parents.sector]) ctx.push({ name: "sector", v: edge.idx.sectors[parents.sector]! });
  if (kind === "theme" && parents.ind && edge.idx.industries[parents.ind]) ctx.push({ name: "industry", v: edge.idx.industries[parents.ind]! });
  ctx.push({ name: kind, v: own, hi: true });
  const lastv = (a: (number | null)[]) => { for (let i = a.length - 1; i >= 0; i--) if (a[i] != null) return a[i]!; return 0; };
  const SF = M.flatMap((r) => (edge.stocks[r.s]?.sf ?? []).map(([d, sc, dir, f]) => ({ d, sc, dir, f, lab: `${r.s} ${md(d)}` }))).sort((a, b) => (a.d < b.d ? 1 : -1)).slice(0, 12);
  return (
    <div className="ed-grid">
      <Tile q={`Is the ${kind} beating its parents?`} sub="Money-weighted member return since the window start (25% cap per stock), 120 sessions, rebased %; market = Nifty 500" verdict={ctx.slice(0, -1).map((c) => `${lastv(own) - lastv(c.v) >= 0 ? "+" : ""}${(lastv(own) - lastv(c.v)).toFixed(1)} pts vs ${c.name}`).join(" · ")} tone={ctx.slice(0, -1).every((c) => lastv(own) >= lastv(c.v)) ? "up" : "down"}>
        <Lines D={D} series={ctx} />
      </Tile>
      <Tile q="Did member surges follow through?" sub="Move 5 sessions after each member's reactor surge (▲ strong close, ▼ weak), latest 12" verdict={SF.length ? `${SF.filter((s) => (s.f ?? 0) > 0).length} of ${SF.filter((s) => s.f != null).length} higher 5 sessions later` : "No member surges in 40 sessions"}>
        {SF.length ? <PlotBox deps={[name]} make={(w) => surgeTile(w, SF.map((s) => ({ ...s, lab: s.lab + (s.dir === "A" ? " ▲" : " ▼") })))} /> : <div className="ed-empty">No member surges in the last 40 sessions.</div>}
      </Tile>
      <Tile q="Who leads and who lags?" sub={big ? `1-month return: 15 best and 15 worst of ${L.length}` : "1-month return by member"} verdict={`${L.filter((x) => x.v > 0).length} up, ${L.filter((x) => x.v <= 0).length} down`}>
        <PlotBox deps={[members.join()]} make={(w) => Plot.plot({ ...base, width: w, height: h, marginLeft: 92, marginRight: 50, x: { grid: true, label: null, tickFormat: (v: number) => `${v}%`, inset: 26 }, y: { label: null, domain: LS.map((x) => x.s), tickSize: 0 },
          marks: [Plot.ruleX([0], { stroke: INK }), Plot.ruleY(LS, { y: "s", x1: 0, x2: "v", stroke: (x: { v: number }) => (x.v >= 0 ? UP : DOWN), strokeWidth: 2 }), Plot.dot(LS, { y: "s", x: "v", r: 4.5, fill: (x: { v: number }) => (x.v >= 0 ? UP : DOWN), tip: tip, title: (x: { s: string; v: number }) => `${x.s} 1M ${pct(x.v)}` }),
            Plot.text(LS.filter((x) => x.v >= 0), { y: "s", x: "v", text: (x: { v: number }) => pct(x.v, 0), dx: 8, textAnchor: "start", fontSize: 11, fill: UP, fontWeight: 700 }), Plot.text(LS.filter((x) => x.v < 0), { y: "s", x: "v", text: (x: { v: number }) => pct(x.v, 0), dx: -8, textAnchor: "end", fontSize: 11, fill: DOWN, fontWeight: 700 })] })} />
      </Tile>
      <Tile q="Where does the theme's move come from?" sub="1-month return, each member's equal-weight share (waterfall)" verdict={`Mean ${pct(mean)}; biggest share ${L[0]?.s ?? "—"}`}>
        <PlotBox deps={[members.join()]} make={(w) => Plot.plot({ ...base, width: w, height: h + 18, marginLeft: 92, marginRight: 56, x: { grid: true, label: null, tickFormat: (v: number) => `${v}%` }, y: { label: null, domain: WF.map((x) => x.s), tickSize: 0 },
          marks: [Plot.ruleX([0], { stroke: INK }), Plot.barX(WF, { y: "s", x1: "x1", x2: "x2", insetTop: 3, insetBottom: 3, fill: (x: { total: boolean; v: number }) => (x.total ? BLUE : x.v >= 0 ? UP : DOWN), fillOpacity: (x: { total: boolean }) => (x.total ? 1 : 0.55), tip: tip, title: (x: { s: string; v: number }) => `${x.s}: ${x.v.toFixed(1)} pts` }),
            Plot.text(WF, { y: "s", x: (x: { x1: number; x2: number }) => Math.max(x.x1, x.x2), text: (x: { v: number; total: boolean }) => `${x.v > 0 ? "+" : ""}${x.v.toFixed(1)}${x.total ? "%" : ""}`, dx: 6, textAnchor: "start", fontSize: 11 })] })} />
      </Tile>
      <Tile q="Who is moving day by day?" sub="Daily move, last 20 sessions (green up, red down; ▲ ▼ mark moves of 1.5% or more)" verdict="Rows sorted by 1-month return">
        <PlotBox deps={[members.join()]} make={(w) => Plot.plot({ ...base, width: w, height: h, marginLeft: 92, marginRight: 10, x: { axis: null }, y: { label: null, tickSize: 0, domain: LS.map((x) => x.s) }, color: { type: "diverging", domain: [-6, 6], range: [DOWN, PAPER, UP] },
          marks: [Plot.cell(HM, { x: "i", y: "s", fill: (x: { v: number | null }) => x.v, inset: 1, tip: tip, title: (x: { s: string; v: number | null }) => `${x.s}: ${pct(x.v)}` }), Plot.text(HM.filter((x: { v: number | null }) => x.v != null && Math.abs(x.v) >= 1.5), { x: "i", y: "s", text: (x: { v: number }) => (x.v > 0 ? "▲" : "▼"), fontSize: 8, fill: INK, pointerEvents: "none" })] })} />
      </Tile>
      <Tile q="Which members are strong and trending?" sub="RS percentile (→) vs Trend Intensity (↑); bubble = ₹ traded a day" verdict={`${SC.filter((p) => p.rs >= 50 && p.ti > 1).length} in the strong + trending corner`}>
        <PlotBox deps={[members.join()]} make={(w) => Plot.plot({ ...base, width: w, height: 190, marginLeft: 36, marginRight: 20, r: { range: [3, 16] }, x: { domain: [0, 100], grid: true, label: null }, y: { grid: true, label: null },
          marks: [Plot.rect([1], { x1: 50, x2: 100, y1: 1, y2: Math.max(1.1, ...SC.map((p) => p.ti)) + 0.05, fill: UP, fillOpacity: 0.07 }), Plot.ruleY([1], { stroke: GREY }),
            Plot.dot(SC, { x: "rs", y: "ti", r: "t", fill: (p: { rs: number; ti: number }) => (p.rs >= 50 && p.ti > 1 ? BLUE : GREY), fillOpacity: 0.8, stroke: INK, strokeWidth: 0.6, tip: tip, title: (p: { s: string; rs: number; ti: number; t: number }) => `${p.s}\nRS ${Math.round(p.rs)} · TI ${p.ti.toFixed(2)}\n₹${p.t} Cr/day` }),
            Plot.text(pickLabels([...SC].sort((a, b) => b.rs * b.ti - a.rs * a.ti), 5, (Math.max(...SC.map((p) => p.ti)) - Math.min(...SC.map((p) => p.ti))) || 0.2), { x: "rs", y: "ti", text: "s", dy: -13, fontSize: 11, fontWeight: 700, fill: INK, stroke: PAPER, strokeWidth: 3, paintOrder: "stroke" })] })} />
      </Tile>
      <Tile q="How do its stocks trade? (select a header to sort)" sub="Indicators from raw bhavcopy; Signals = stock edge signals passed" wide>
        <table className="ed-table ed-sortable"><thead><tr><th scope="col">Stock</th>{cols.map(([k, l]) => <th scope="col" key={k} aria-sort={sortK === k ? (asc ? "ascending" : "descending") : undefined}><button type="button" className="ed-sort-button" onClick={() => { if (sortK === k) setAsc(!asc); else { setSortK(k); setAsc(false); } }} aria-label={`Sort by ${l}`}>{l}{sortK === k ? (asc ? " ▲" : " ▼") : ""}</button></th>)}<th scope="col">Verdict</th></tr></thead>
          <tbody>{T.map((r) => <tr key={r.s} onClick={() => onStock(r.s)}><td><button type="button" className="ed-member-button" onClick={(ev) => { ev.stopPropagation(); onStock(r.s); }} aria-label={`Open ${r.s}`}><b>{r.s}</b></button></td>{cols.map(([k, , g]) => { const v = g(r); return <td key={k}>{v == null ? "—" : k === "ti" || k === "dcr" ? v.toFixed(2) : k === "rvol20" ? `${v.toFixed(2)}×` : k === "adr20" || k === "adrmax" ? `${v.toFixed(1)}%` : k === "passes" ? `${v}/5` : v.toFixed(1)}</td>; })}<td><VerdictStamp v={edge.stocks[r.s]?.verdict[0]} small /></td></tr>)}</tbody></table>
      </Tile>
    </div>
  );
}
import { CandidateContext } from "@/components/CandidateContext";
import { StructureLayers } from "@/components/StructureLayers";
import { isCleanLook } from "@/views/clean/WeeklyBase";
/* clean look: the weekly pane still opens without an edge_series file (StructureLayers then reads the NSE daily bars) */
const NO_SERIES = { d: [] as string[], c: [] as number[] };
