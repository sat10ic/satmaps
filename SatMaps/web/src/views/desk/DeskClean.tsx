/* DESK, clean theme (12 Nov 2026). Owner's reference: light page, soft panels, a row of big-number tiles, one titled chart per
   card with a one-line subtitle, two data colours, direct labels, hover readouts, a segmented filter, vertical scroll.
   Same payloads and the same numbers as the classic desk (one click away in the header switch); nothing is computed differently.
   Colour: teal = has an edge / good, amber = loses / where you are wrong, grey = not enough to judge. Pair validated with the
   dataviz validator on the light and dark surfaces. Blue stays on the one action (Copy order). */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { PART_ORDER, tipProps, TipProvider, useTip } from "./dash";
import { Candles } from "@/components/charts/Candles";
import { BreadthLine, EdgeSlopes, Timing, type MonitorFile } from "./DeskForms";
import { firedAsFollow, FollowUp, StalkEvidence, StalkMap, StalkRows, ThemeMap, type FollowFile, type StalkFile } from "./DeskStalk";
import { PaperLedger, type PaperFile } from "./PaperLedger";
import { EngineChips, Router, useJson, type ExitFile, type TeachersFile } from "./Router";
import { loadBars, type BarSet } from "@/lib/bars";
import { REGIME_WORD, type EdgeBookFile, type EdgeFamily } from "./EdgeBook";
import { num, type ConvictionFile, type ConvRow } from "./Conviction";
import "./desk-clean.css";
import { MoodStrip, PageHead } from "@/views/clean/MoodStrip";
import { buildRibbon, MOOD_OF_STATE, sizeParts, type Mood } from "@/lib/deskData";
import { Finding, useFindings, OlderStudy } from "@/views/clean/Finding";
import { CARD_SRC, DataDate, dShort, SecHead, useDataDates } from "@/views/clean/dates";
import "@/views/clean/kit.css";
import { AxisChips } from "@/views/clean/FreshCards";

/* forward paper for the three leader lanes (web/tools/paper_ledger_asym.py) and tonight's board / explosion watch (14 Nov 2026) */
interface AsymLane { lane: string; rule: string; signals: number; waiting: number; open: number; closed: number; closed_picked: number; mean_r_final_net: number | null; read_at: string }
interface AsymLedger { _meta: { session: string; first_signal: string; read_rule: string; lanes: Record<string, string> }; summary: AsymLane[] }
/* _meta.tiers = the board's tiers after any dated correction; _meta.tier_corrections (16 Nov 2026) keeps the map's own counts and the dates */
interface AsymBoard { _meta: { session: string; rows_total?: number; tiers?: Record<string, number>; tier_corrections?: { applied?: { date: string; from: string; to: string }[]; tiers_in_map?: Record<string, number> } }; edge: unknown[]; lead: { names_in_lead_rows_tonight: number; lead_rows: number; plain: string } }
interface ComboPoolFile { _meta: { session: string }; pools: Record<string, { tier: string; words: string; tonight_count: number }> }
interface WatchFile { _meta: { session: string }; lists: Record<string, { label: string; names_tonight: number; record: string }> }

interface CleanData {
  ms: { session?: string; breadth?: Record<string, { value?: number }>; backdrop_sentence?: string; absorption?: { pc1_share_20d?: number; tercile_label?: string; tercile_cuts_pct?: number[] }; transitions?: { p_holds?: Record<string, number | null> | null; median_run_sessions?: number | null; not_covered?: string } } | null;
  ds: { state?: { effective_state?: string; router?: string; phase?: string }; tonight_mood?: { effective_mood?: string; mood?: string } } | null;
  cal: { tonight_session?: string; sessions?: Record<string, { mood?: string | null; router?: string | null; phase?: string | null }> } | null;
  st: { session?: string; snipes?: { sizeMultiplier?: number } } | null;
  sb: { brake?: { active?: boolean; strikeMultiplier?: number; reason?: string } } | null;
  lp: { lanes?: { id: string; maturity?: string }[] } | null;
  pos: { positions?: unknown[]; guardrails?: { trade_caps?: { today?: { count?: number; cap?: number }; week?: { count?: number; cap?: number } } } } | null;
  eb: EdgeBookFile | null; cv: ConvictionFile | null;
}
const REG = ["BULL", "CHOP", "BEAR"] as const;
const sg = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;
const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** DESK tabs (12 Nov 2026): the page had grown to seven screens tall. Every card sits in exactly one tab; "Everything" is the old long page. */
type DeskTab = "today" | "stalk" | "rules" | "all";
const GROUP: Record<string, DeskTab> = { "DC-WATCHLIST": "today", "DC-SIZE": "today", "DC-DIP": "today", "DC-MARKET": "today", "DC-TIMING": "today", "DC-ROOM": "today",
  "DC-STALK": "stalk", "DC-THEMES": "stalk", "DC-FIRED": "stalk", "DC-FOLLOW": "stalk", "DC-PAPER": "stalk", "DC-PAPER-ASYM": "stalk", "DC-TONIGHT-LISTS": "stalk", "DC-ROUTER": "rules", "DC-EDGE": "rules", "DC-WHY": "rules" };
const TABS: [DeskTab, string][] = [["today", "Tonight’s trades"], ["stalk", "Stalk list & paper trades"], ["rules", "Rules & proof"], ["all", "Everything"]];
function readTab(): DeskTab { try { const q = new URLSearchParams(window.location.search).get("deskTab") ?? window.localStorage.getItem("satmaps.deskTab"); if (q && TABS.some(([k]) => k === q)) return q as DeskTab; } catch { /* storage blocked */ } return "today"; }
/** a clean card; its date chip shows the data date of the payload it reads (src, else views/clean/dates CARD_SRC by element id) */
export function Card({ title, sub, children, el, span, side, src }: { title: ReactNode; sub?: ReactNode; children: ReactNode; el: string; span?: string; side?: ReactNode; src?: string[] }) {
  return <section className={`dc-card${span ? ` ${span}` : ""}`} data-el={el} data-group={GROUP[el] ?? "all"}><header className="dc-card-h"><div><h2>{title}</h2>{sub && <p className="dc-sub">{sub}</p>}</div><DataDate src={src ?? CARD_SRC[el]} />{side}</header>{children}</section>;
}
export function Tile({ label, value, sub, tone, el }: { label: string; value: ReactNode; sub: ReactNode; tone?: "teal" | "amber" | "ink"; el: string }) {
  return <div className={`dc-tile is-${tone ?? "ink"}`} data-el={el}><span className="dc-tile-l">{label}</span><b className="dc-tile-v">{value}</b><span className="dc-tile-s">{sub}</span></div>;
}
export function Seg<T extends string>({ value, set, options, label }: { value: T; set: (v: T) => void; options: [T, ReactNode][]; label: string }) {
  return <div className="dc-seg" role="group" aria-label={label}>{options.map(([k, w]) => <button key={k} type="button" aria-pressed={k === value} className={k === value ? "is-on" : ""} onClick={() => set(k)}>{w}</button>)}</div>;
}

/* ---- what works: one bar per setup type for the chosen market, zero line in the middle, likely range as a whisker ---- */
function EdgeBars({ fams, regime, fam, setFam }: { fams: EdgeFamily[]; regime: string; fam: string | null; setFam: (f: string | null) => void }) {
  const tip = useTip();
  const rows = fams.map((f) => ({ f, c: f.by_regime[regime] })).map(({ f, c }) => ({ f, c, few: !c || c.mean_net_r == null || c.verdict === "INSUFFICIENT" }))
    .sort((a, b) => (a.few ? -9 : a.c!.mean_net_r!) < (b.few ? -9 : b.c!.mean_net_r!) ? 1 : -1);
  const LO = -0.4, HI = 1.1, X = (v: number) => `${((Math.max(LO, Math.min(HI, v)) - LO) / (HI - LO)) * 100}%`, W = (a: number, b: number) => `${((Math.min(HI, Math.max(a, b)) - Math.max(LO, Math.min(a, b))) / (HI - LO)) * 100}%`;
  return (
    <div className="dc-bars" data-el="DC-EDGE-BARS" data-regime={regime} role="list">
      {rows.map(({ f, c, few }) => {
        const tone = few ? "is-few" : c!.verdict === "KEEP" ? "is-teal" : (c!.ci_high ?? 0) < 0 ? "is-amber" : "is-grey";
        const m = few ? 0 : c!.mean_net_r!;
        return (
          <button key={f.family} type="button" role="listitem" className={`dc-bar ${tone}${fam === f.family ? " is-sel" : ""}${fam && fam !== f.family ? " is-dim" : ""}`} data-family={f.family} data-verdict={c?.verdict ?? ""} data-mean={few ? "" : m}
            onClick={() => setFam(fam === f.family ? null : f.family)} aria-pressed={fam === f.family}
            {...tipProps(tip, `${f.name} · ${REGIME_WORD[regime]} market`, c ? [[few ? "not enough trades" : `${sg(m)} R`, "average a trade"], [few ? "n/a" : `${sg(c.ci_low ?? 0)} to ${sg(c.ci_high ?? 0)}`, "likely range"], [`${(c.n ?? 0).toLocaleString("en-IN")}`, "trades since 2020"], [c.verdict === "KEEP" ? "has an edge" : few ? "too few to judge" : "no edge", "verdict"]] : [["no row in the table"]])}>
            <span className="dc-bar-n">{f.name}</span>
            <span className="dc-bar-t">
              <i className="dc-zero" style={{ left: X(0) }} />
              {!few && <i className="dc-fill" style={{ left: X(Math.min(0, m)), width: W(0, m) }} />}
              {!few && <i className="dc-whisk" style={{ left: X(c!.ci_low ?? m), width: W(c!.ci_low ?? m, c!.ci_high ?? m) }} />}
              {!few && <i className="dc-dot" style={{ left: X(m) }} />}
            </span>
            <span className="dc-bar-v">{few ? `only ${(c?.n ?? 0).toLocaleString("en-IN")} trades` : `${sg(m)} R`}</span>
            <span className="dc-bar-c">{(c?.n ?? 0).toLocaleString("en-IN")}</span>
            <span className="dc-bar-c" title={`${f.tonight.at_trigger} at the trigger, ${f.tonight.closed_strong_today} closed strong, ${f.tonight.with_plan} with a plan tonight`}>{f.tonight.at_trigger + f.tonight.closed_strong_today}</span>
          </button>
        );
      })}
      <div className="dc-bar dc-bar-axis" aria-hidden="true"><span /><span className="dc-bar-t"><em style={{ left: X(0) }}>0</em><em style={{ left: X(0.5) }}>+0.5</em><em className="is-r" style={{ left: X(1) }}>+1 R</em><em className="is-l" style={{ left: X(LO) }}>← loses</em></span><span /><span className="dc-bar-c">trades</span><span className="dc-bar-c">tonight</span></div>
    </div>
  );
}

/* ---- the chosen setup type in tonight's market: did it hold in every era, and which names are in it tonight ---- */
function EdgeDetail({ f, regime, onOpen }: { f: EdgeFamily; regime: string; onOpen: (s: string) => void }) {
  const tip = useTip();
  const c = f.by_regime[regime], e = c?.eras && c.eras.val_2023_26 ? c.eras : null;
  const eras: [string, [number, number] | undefined][] = e ? [["2010–19", e.disc_2010_19], ["2020–22", e.val_2020_22], ["2023–26", e.val_2023_26]] : [];
  const mx = Math.max(0.2, ...eras.map(([, v]) => Math.abs(v?.[0] ?? 0)));
  const names = f.tonight.names.filter((n) => n.closed_strong_today || n.state === "at").slice(0, 10);
  return (
    <div className="dc-detail" data-el="DC-EDGE-DETAIL" data-family={f.family}>
      <div className="dc-detail-e">
        <p className="dc-sub">{f.name} in a {REGIME_WORD[regime]} market, by era</p>
        {e ? <div className="dc-eras">{eras.map(([k, v]) => <span key={k} className={`dc-era${(v?.[0] ?? 0) < 0 ? " is-neg" : ""}`} tabIndex={0} {...tipProps(tip, `${f.name}, ${k}`, [[v ? `${sg(v[0])} R` : "n/a", "average a trade"], [v ? `${sg(v[1])} R` : "n/a", "low end"], [k === "2010–19" ? "years never used to pick setups" : "test years"]])}><b>{v ? sg(v[0]) : "n/a"}</b><i style={{ height: `${Math.max(3, (Math.abs(v?.[0] ?? 0) / mx) * 34)}px` }} /><em>{k}</em></span>)}</div> : <p className="dc-none">era split not measured for this cell (see LAB)</p>}
      </div>
      <div className="dc-detail-n">
        <p className="dc-sub">In it tonight: {f.tonight.closed_strong_today} closed strong, {f.tonight.at_trigger} at the trigger, {f.tonight.with_plan} with a plan</p>
        <div className="dc-names">{names.length ? names.map((n) => <button key={n.s} type="button" className={n.closed_strong_today ? "is-on" : ""} onClick={() => onOpen(n.s)} {...tipProps(tip, n.s, [[n.closed_strong_today ? "closed strong above the trigger" : "at the trigger, not through it"], [String(n.pivot ?? "n/a"), "trigger"], [String(n.stop ?? "n/a"), "stop"], [String(n.px ?? "n/a"), "last"]])}>{n.s}</button>) : <span className="dc-none">no name at a trigger</span>}</div>
      </div>
    </div>
  );
}
/* ---- leader dip-buys by sessions since the last washout day: where the old habit loses ---- */
function DipBars({ eb }: { eb: EdgeBookFile }) {
  const tip = useTip(); const bk = eb.dip_buy_by_washout_age?.buckets ?? [];
  const LO = -0.5, HI = 0.5, X = (v: number) => `${((Math.max(LO, Math.min(HI, v)) - LO) / (HI - LO)) * 100}%`, W = (a: number, b: number) => `${((Math.min(HI, Math.max(a, b)) - Math.max(LO, Math.min(a, b))) / (HI - LO)) * 100}%`;
  return (
    <div className="dc-bars" data-el="DC-DIP-BARS">
      {bk.map((k) => { const tone = k.ci90_by_episode[1] < 0 ? "is-amber" : k.ci90_by_episode[0] > 0 ? "is-teal" : "is-grey"; return (
        <div key={k.sessions_since_washout} className={`dc-bar dc-bar-static ${tone}`} tabIndex={0} data-bucket={k.sessions_since_washout} data-mean={k.mean_net_r} {...tipProps(tip, `${k.sessions_since_washout} sessions after a washout`, [[`${sg(k.mean_net_r)} R`, "average a trade"], [`${sg(k.ci90_by_episode[0])} to ${sg(k.ci90_by_episode[1])}`, "likely range"], [k.n.toLocaleString("en-IN"), "paper trades"], [`${k.episodes_positive} of ${k.episodes}`, "episodes that made money"]])}>
          <span className="dc-bar-n">{k.sessions_since_washout} sessions</span>
          <span className="dc-bar-t"><i className="dc-zero" style={{ left: X(0) }} /><i className="dc-fill" style={{ left: X(Math.min(0, k.mean_net_r)), width: W(0, k.mean_net_r) }} /><i className="dc-whisk" style={{ left: X(k.ci90_by_episode[0]), width: W(k.ci90_by_episode[0], k.ci90_by_episode[1]) }} /><i className="dc-dot" style={{ left: X(k.mean_net_r) }} /></span>
          <span className="dc-bar-v">{sg(k.mean_net_r)} R</span><span className="dc-bar-c">{k.n.toLocaleString("en-IN")}</span><span className="dc-bar-c">{k.episodes_positive}/{k.episodes}</span>
        </div>); })}
      <div className="dc-bar dc-bar-axis" aria-hidden="true"><span /><span className="dc-bar-t"><em style={{ left: X(0) }}>0</em><em className="is-r" style={{ left: X(0.4) }}>+0.4 R</em><em className="is-l" style={{ left: X(LO) }}>← loses</em></span><span /><span className="dc-bar-c">trades</span><span className="dc-bar-c">good runs</span></div>
    </div>
  );
}

/* ---- where the market sits: three breadth marks on one scale + the mood of each of the last 120 sessions ---- */
function Market({ d, regime }: { d: CleanData; regime: string | null }) {
  const tip = useTip();
  const b = d.ms?.breadth, marks: [string, number | null, boolean][] = [["20-day", b?.pct_above_20d?.value ?? null, false], ["50-day", d.eb?.regime?.breadth_pct ?? b?.pct_above_50d?.value ?? null, true], ["200-day", b?.pct_above_200d?.value ?? null, false]];
  const zones: [number, number, string][] = [[0, 40, "falling"], [40, 60, "choppy"], [60, 100, "rising"]];
  /* market_state.json absorption.pc1_share_20d is a share: 0.26 = 26% (the cut-offs are already in percent) */
  const rawShare = d.ms?.absorption?.pc1_share_20d, sharePct = typeof rawShare === "number" ? (rawShare <= 1 ? rawShare * 100 : rawShare) : 0;
  return (<>
    <div className="dc-scale" data-el="DC-BREADTH" role="img" aria-label={marks.map(([k, v]) => `${k}: ${v == null ? "not read" : Math.round(v)} in 100`).join(", ")}>
      <div className="dc-scale-m">{marks.filter(([, v]) => v != null).map(([k, v, main]) => <span key={k} className={`dc-mark${main ? " is-main" : ""}`} style={{ left: `${v}%` }} tabIndex={0} {...tipProps(tip, `${Math.round(v!)} in 100 stocks above their ${k} average`, [[main ? "this mark names the market" : k === "20-day" ? "short term: which way it leans now" : "long term: the bigger backdrop"]])}><b>{Math.round(v!)}</b><em>{k}</em></span>)}</div>
      <div className="dc-scale-z">{zones.map(([a, z, name]) => <span key={name} className={`dc-zone is-${name}${regime && REGIME_WORD[regime] === name ? " is-now" : ""}`} style={{ width: `${z - a}%` }} title={`${name} market`} />)}</div>
      <div className="dc-scale-a"><span style={{ left: "0%" }}>0</span><span style={{ left: "40%" }}>40</span><span style={{ left: "60%" }}>60</span><span style={{ left: "100%" }}>100</span></div>
    </div>
    {d.ms?.backdrop_sentence && <div className="dc-chips" data-el="DC-BACKDROP">{d.ms.backdrop_sentence.split(" · ").map((c) => { const [k, ...v] = c.split(": "); return <span key={c} className="dc-chip">{v.length ? <><i>{k}</i>{v.join(": ")}</> : c}</span>; })}</div>}
    <div className="dc-mini" data-el="DC-TOGETHER">
      <span className="dc-mini-l">Stocks moving together</span>
      {typeof d.ms?.absorption?.pc1_share_20d === "number" ? <><span className="dc-mini-t" {...tipProps(tip, "Stocks moving together", [[`${Math.round(sharePct)}% of the last 20 days' moves came from one common push`], [(d.ms.absorption.tercile_cuts_pct ?? []).map((c) => `${c}%`).join(" and "), "low / high cut-offs"], ["high = stock picking matters less, the market carries everything"]])}><i style={{ width: `${Math.min(100, (sharePct / 50) * 100)}%` }} />{(d.ms.absorption.tercile_cuts_pct ?? []).map((c) => <em key={c} style={{ left: `${Math.min(100, (c / 50) * 100)}%` }} />)}</span><b>{d.ms.absorption.tercile_label ?? ""} · {Math.round(sharePct)}%</b></> : <b className="dc-none">not in tonight’s file</b>}
    </div>
    <div className="dc-mini" data-el="DC-ODDS"><span className="dc-mini-l">Odds this mood holds</span>
      {d.ms?.transitions?.p_holds && Object.values(d.ms.transitions.p_holds).some((v) => typeof v === "number") ? <b>{Object.entries(d.ms.transitions.p_holds).filter(([, v]) => typeof v === "number").map(([k, v]) => `${k} sessions ${Math.round((v as number) * 100)}%`).join(" · ")}</b> : <b className="dc-none" title={d.ms?.transitions?.not_covered}>not computed tonight</b>}
    </div>
  </>);
}

/* ---- one watch card: big price line with the trigger and the stop labelled at the right edge ---- */
export function useBars(rows: ConvRow[]): Record<string, BarSet | null> {
  const [m, setM] = useState<Record<string, BarSet | null>>({}); const key = rows.map((r) => r.s).join(",");
  useEffect(() => { let live = true; rows.forEach((r) => { void loadBars(r.s, r.last).then((b) => { if (live) setM((p) => ({ ...p, [r.s]: b })); }); }); return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return m;
}
export function WatchCard({ r, set, sel, dim, onSelect, teachers }: { r: ConvRow; set: BarSet | null | undefined; sel: boolean; dim: boolean; onSelect: () => void; teachers: TeachersFile | null | undefined }) {
  const tip = useTip(); const [hi, setHi] = useState<number | null>(null);
  /* laid out at the card's real width so the 12 px trigger / stop labels render at 12 px in narrow cards */
  const [box, setBox] = useState<SVGSVGElement | null>(null), [bw0, setBw0] = useState(300);
  useEffect(() => { if (!box) return; const f = () => { const x = Math.round(box.getBoundingClientRect().width); if (x > 0) setBw0(x); }; f(); if (typeof ResizeObserver === "undefined") return; const ro = new ResizeObserver(f); ro.observe(box); return () => ro.disconnect(); }, [box]);
  const W = Math.max(160, bw0), H = 132, L = 4, R = 86, T = 10, B = 10;
  const bars = (set?.bars ?? []).slice(-60), n = bars.length;
  const lo = Math.min(r.stop, ...bars.map((x) => x.l)) * 0.99, top = Math.max(r.max_buy, ...bars.map((x) => x.h)) * 1.01;
  const step = n ? (W - L - R) / n : 1, bw = Math.max(1.5, step * 0.62);
  const X = (i: number) => L + (i + 0.5) * step, Y = (v: number) => T + (1 - (v - lo) / (top - lo)) * (H - T - B);
  const yT = Y(r.trigger), yS = Y(r.stop), gap = Math.abs(yT - yS) < 13;
  return (
    <div role="button" tabIndex={0} className={`dc-watch${sel ? " is-sel" : ""}${dim ? " is-dim" : ""}`} data-el="DC-WATCH" data-sym={r.s} data-score={r.score} data-confidence={r.confidence} aria-pressed={sel}
      onClick={onSelect} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(); } }}>
      <div className="dc-watch-h"><div><b className="dc-watch-s">{r.s}</b><span className="dc-sub" data-share="label">{r.theme ?? "group not read"}</span></div><div className="dc-conf"><b>{r.score}</b><span>confidence</span></div></div>
      <svg ref={setBox} className="dc-line" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} role="img" data-n={n} data-kind={set?.kind ?? "none"} aria-label={`${r.s}: ${n} daily ${set?.kind === "ohlc" ? "candles" : "close-to-close bars"}; trigger ${num(r.trigger)}, stop ${num(r.stop)}, last ${num(r.last)}`}
        onPointerMove={(e) => { const box = e.currentTarget.getBoundingClientRect(); if (!n) return; const i = Math.max(0, Math.min(n - 1, Math.floor(((e.clientX - box.left) / box.width * W - L) / step))); setHi(i); const b = bars[i]!; tip.show(e, `${r.s} · ${day(b.t)}`, [...(set?.kind === "ohlc" ? [[num(b.h), "high"], [num(b.l), "low"]] as [string, string][] : []), [num(Number(b.c.toFixed(2))), "close"], [`${((b.c / b.o - 1) * 100).toFixed(1)}%`, set?.kind === "ohlc" ? "open to close" : "day’s move"], [`${((b.c / r.trigger - 1) * 100).toFixed(1)}%`, "vs trigger"]]); }}
        onPointerLeave={() => { setHi(null); tip.hide(); }}>
        <rect x={L} width={W - L - R} y={Y(r.max_buy)} height={Math.max(2, yT - Y(r.max_buy))} className="dc-zone-buy" />
        <line x1={L} x2={W - R} y1={yT} y2={yT} className="dc-trig" /><line x1={L} x2={W - R} y1={yS} y2={yS} className="dc-stop" />
        {bars.map((b, i) => { const up = b.c >= b.o; return <g key={b.t} className={`dc-cdl ${up ? "is-up" : "is-down"}${hi === i ? " is-hi" : ""}`}>
          {b.h > Math.max(b.o, b.c) || b.l < Math.min(b.o, b.c) ? <line x1={X(i)} x2={X(i)} y1={Y(b.h)} y2={Y(b.l)} /> : null}
          <rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(b.o, b.c))} height={Math.max(1, Math.abs(Y(b.o) - Y(b.c)))} /></g>; })}
        <text x={W - R + 6} y={yT + (gap ? -3 : 4)} className="dc-lab">trigger {num(r.trigger)}</text>
        <text x={W - R + 6} y={yS + (gap ? 11 : 4)} className="dc-lab is-stop">stop {num(r.stop)}</text>
      </svg>
      <EngineChips t={teachers} sym={r.s} />
      <AxisChips sym={r.s} el="DC-WATCH-AXES" />
      <p className="dc-watch-f" data-chart-label="1"><span><i>buy in</i><b>{num(r.trigger)}–{num(r.max_buy)}</b></span><span><i>out below</i><b className="is-stop">{num(r.stop)}</b></span>{r.state !== "closed strong" && <em title="Has not closed above its trigger yet: watch for a strong close near 3:15 pm">not yet</em>}{r.last > r.max_buy && <em className="is-late" data-el="DC-LATE" title="Closed past the buy-up-to price: wait for a pullback into the buy zone">past zone</em>}</p>
    </div>
  );
}

export function DeskClean({ d: raw, onNav, onOpen, switchTheme, steps, extra }: { d: unknown; onNav: (t: string) => void; onOpen: (s: string) => void; switchTheme: ReactNode; steps?: { key: string; word: string; run: number; hover: string }[]; extra?: ReactNode }) {
  const d = raw as CleanData;
  const eb = d.eb, cv = d.cv, tonightReg = eb?.regime?.label ?? null;
  const [reg, setReg] = useState<string>(tonightReg ?? "CHOP");
  const [fam, setFam] = useState<string | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  const [capital, setCapital] = useState<number>(() => { try { const v = Number(window.localStorage.getItem("satmaps.capital")); return Number.isFinite(v) && v > 0 ? v : 150000; } catch { return 150000; } });
  const saveCapital = (v: number) => { setCapital(v); try { window.localStorage.setItem("satmaps.capital", String(v)); } catch { /* memory only */ } };
  const [copied, setCopied] = useState(false);
  const fams = useMemo(() => (eb?.families ?? []).filter((f) => f.family !== "AVWAP_PP" || f.tonight.with_plan > 0), [eb]);
  const here = fams.filter((f) => f.tonight_word === "edge here");
  const best = [...here].sort((a, b) => (b.by_regime[tonightReg ?? ""]?.mean_net_r ?? 0) - (a.by_regime[tonightReg ?? ""]?.mean_net_r ?? 0))[0];
  const bestCell = best && tonightReg ? best.by_regime[tonightReg] : undefined;
  const focus = cv?.focus ?? [], bench = cv?.bench ?? [];
  const barsets = useBars(focus); const teachers = useJson<TeachersFile>("teachers.json"), exits = useJson<ExitFile>("exit_versions.json"), mon = useJson<MonitorFile>("monitor.json"), stalk = useJson<StalkFile>("stalk.json"), follow = useJson<FollowFile>("followup.json"); const paper = useJson<PaperFile>("paper_ledger.json"); const pasym = useJson<AsymLedger>("paper_ledger_asym.json"), board = useJson<AsymBoard>("asym_board.json"), watchF = useJson<WatchFile>("explosion_watch.json"), cpool = useJson<ComboPoolFile>("combo_pool.json"), FND = useFindings(); const [stk, setStk] = useState<string | null>(null); const [tab, setTab] = useState<DeskTab>(readTab); const hotThemes = (stalk?.themes ?? []).filter((x) => x.state.startsWith("quiet buying, price")); const past = d.cv?.past_zone ?? [], zc = d.cv?.zone_counts ?? null;
  const cur = focus.find((r) => r.s === sel) ?? focus[0] ?? null;
  /* audit 16 Nov 2026: the tab bar marks the tabs holding a card whose own data is from the newest price session (data_dates.json) */
  const dds = useDataDates();
  const tabOpts: [DeskTab, ReactNode][] = TABS.map(([k, w]) => { const fresh = !!dds?.prices && Object.entries(GROUP).some(([el, g]) => (k === "all" || g === k) && dds.files?.[CARD_SRC[el]?.[0] ?? ""] === dds.prices);
    return [k, fresh ? <>{w}<i className="dc-tab-new" data-el="DC-TAB-FRESH" data-tab={k} title={`Holds cards with data from ${dShort(dds!.prices)}, the newest price session`}> · {dShort(dds!.prices)}</i></> : w]; });
  const maturity = d.lp?.lanes?.find((l) => l.id === "MANAS:MANAS_MA_PULLBACK")?.maturity ?? null;
  const p = sizeParts(Number(d.st?.snipes?.sizeMultiplier ?? NaN), maturity, d.sb?.brake ?? null);
  const sizeOk = !!d.st && typeof d.st.snipes?.sizeMultiplier === "number";
  const riskRs = capital * p.size / 100, perShare = cur ? cur.trigger - cur.stop : 0;
  const shares = cur && perShare > 0 && sizeOk ? Math.floor(riskRs / perShare) : 0, value = cur ? shares * cur.trigger : 0, atRisk = shares * perShare;
  const caps = d.pos?.guardrails?.trade_caps, held = d.pos?.positions?.length ?? null;
  const orderText = cur ? `Buy ${cur.s} only on a strong close between ${cur.trigger} and ${cur.max_buy} (above the trigger, near the day's high, checked near 3:15 pm); stop ${cur.stop}; ${p.size.toFixed(2)}% of capital = ${shares} shares on ₹${capital} (${cur.setup}, confidence ${cur.score}). Analytics, not advice.` : "";
  const copy = async () => { try { await navigator.clipboard?.writeText(orderText); setCopied(true); } catch { setCopied(false); } };
  const regWord = tonightReg ? REGIME_WORD[tonightReg] ?? tonightReg.toLowerCase() : null;
  const session = d.st?.session ?? d.ms?.session;
  /* header strip: the shared kit rule (today = large-cap mood); the small and mid-cap mood is named beside it */
  const router = d.ds?.state?.router ?? null, calTonight = d.cal?.tonight_session ?? session ?? "";
  const ribbon = useMemo(() => (d.cal?.sessions ? buildRibbon(d.cal.sessions, calTonight, 120, { mood: (d.ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase: d.ds?.state?.phase ?? null }) : []), [d, calTonight, router]);
  return (
    <TipProvider>
      <main className="dc" data-desk-clean="1" data-el="DC">
        <header className="fz-top" data-el="DC-TOP"><h1>Tonight’s desk</h1>
          <p className="cl-hero fz-lead" data-el="DC-LEAD" data-session={stalk?._meta?.session ?? ""}>{stalk?._meta?.session ? <>{dShort(stalk._meta.session)}: {stalk.stocks?.length ?? 0} strong stocks still under their trigger; {(stalk.fired ?? []).filter((x) => x.sessions_ago === 0).length} fired on the close <button type="button" className="dc-ghost" onClick={() => { setTab("stalk"); try { window.localStorage.setItem("satmaps.deskTab", "stalk"); } catch { /* storage blocked */ } }}>stalk list and paper trades →</button></> : "Latest prices loading…"}</p>
        </header>
        <section className="fz-sec" data-el="DC-SEC-NIGHTLY"><SecHead kind="nightly" />
        <PageHead side={<>{switchTheme}<MoodStrip el="DC-RIBBON" wrapEl="DC-MOODSTRIP" cells={ribbon} smallToday={(d.ds?.tonight_mood?.effective_mood as string | undefined) ?? null} /></>}>
          <p className="dc-meta" data-el="DC-META">{day(session)} close · {regWord ? `${regWord} market` : "market not read"}{eb?.special_session ? " · one-hour special session" : ""}</p>
        </PageHead>

        <div className="dc-tiles" data-el="DC-TILES">
          <Tile el="DC-T-MARKET" label="Market" value={regWord ? cap1(regWord) : "Not read"} sub={eb?.regime?.breadth_pct != null ? <>{Math.round(eb.regime.breadth_pct)} in 100 stocks above their 50-day average</> : "breadth not read tonight"} />
          <Tile el="DC-T-TYPES" tone="teal" label="Setup types that work now" value={eb ? <>{here.length}<small> of {fams.length}</small></> : "–"} sub={<>{regWord ? `have an edge in a ${regWord} market` : "edge book not built"}<OlderStudy /></>} />
          <Tile el="DC-T-BEST" tone="teal" label="Best type tonight" value={bestCell?.mean_net_r != null ? <>{sg(bestCell.mean_net_r)}<small> R a trade</small></> : "–"} sub={<>{best ? `${best.name}, ${(bestCell?.n ?? 0).toLocaleString("en-IN")} trades since 2020` : "no type has an edge here"}<OlderStudy /></>} />
          <Tile el="DC-T-HIGH" tone="teal" label="Names worth watching" value={cv?.counts ? cv.counts.high : "–"} sub={cv?.counts ? `high confidence, of ${cv.counts.considered} considered` : "watch list not built"} />
          <Tile el="DC-T-TOP" label="Top name" value={focus[0]?.s ?? "None"} sub={focus[0] ? `confidence ${focus[0].score} of 100 tonight` : "nothing at a trigger tonight"} />
          <Tile el="DC-T-RISK" tone="amber" label="Each trade" value={sizeOk ? `${p.size.toFixed(2)}% risk` : "–"} sub={sizeOk ? `₹${num(Math.round(riskRs))} on a ₹${num(capital)} account` : "size not read tonight"} />
        </div>

        <div className="dc-tabs" data-el="DC-TABS"><Seg label="Desk section" value={tab} set={(v) => { setTab(v); try { window.localStorage.setItem("satmaps.deskTab", v); } catch { /* storage blocked */ } }} options={tabOpts} /></div>
        <div className="dc-grid" data-tab={tab}>
          {tab === "stalk" || tab === "all" ? <SecHead kind="fresh" el="DC-SEC-FRESH" /> : null}
          {stalk?.stocks?.length ? <>
          <Card el="DC-STALK" span="is-7" title={`${stalk.stocks.length} strong stocks still under their trigger, worth stalking`}
            sub={<><b data-el="DC-STALK-ASOF">As of the {day(stalk._meta?.session)} close.</b> Of {stalk.counts?.liquid.toLocaleString("en-IN")} liquid stocks, {stalk.counts?.passed_gates} are strong, within three normal days under a trigger and not stretched; these score highest · filled = its theme has quiet buying and has not moved yet{stalk.hindcast ? <> · replayed on {stalk.hindcast._meta.scored_days} sessions, {day(stalk.hindcast._meta.scored_from)} to {day(stalk.hindcast._meta.scored_to)}</> : <> · score not yet replayed on history</>}</>}>
            <Finding id="descriptive_list" share />
            <Finding id="stalk_list" />
            {stalk.stand_aside && <p className="dc-flag" data-el="DC-STALK-ASIDE">Falling market: in the replay, listed names gained nothing extra in falling markets. Watch, do not act.</p>}
            <StalkMap rows={stalk.stocks} sel={stk} onPick={setStk} />
            <StalkRows rows={stalk.stocks} sel={stk} onPick={setStk} onOpen={onOpen} />
            {stalk.hindcast && <StalkEvidence hc={stalk.hindcast} now={stalk.regime?.label ? REGIME_WORD[stalk.regime.label] ?? null : null} />}
            {stalk.early_entry && stalk.early_entry.verdict === "KEEP" && <p className="dc-sub" data-el="DC-STALK-EARLY"><b className="dc-sr-t" /> has a {stalk.early_entry.name.toLowerCase()} plan: that type made {sg(stalk.early_entry.mean_net_r)} R a trade in a {REGIME_WORD[stalk.early_entry.regime]} market over {stalk.early_entry.n.toLocaleString("en-IN")} trades since 2020 · 3-day stop = distance to the last 3 days’ low · <OlderStudy /></p>}
          </Card>
          <Card el="DC-THEMES" span="is-5" title={hotThemes.length ? `${hotThemes.length} ${hotThemes.length === 1 ? "theme has" : "themes have"} quiet buying before the price moved` : "No theme shows quiet buying ahead of price tonight"}
            sub={<>Each dot is a theme of five or more liquid stocks · up = share of members with three or more of five quiet-buying signs · across = the median member’s move over 10 sessions</>}>
            <ThemeMap themes={stalk.themes ?? []} cuts={stalk.theme_cuts} />
            {hotThemes.length > 0 && <ul className="dc-hot" data-el="DC-THEMES-HOT">{hotThemes.map((x) => <li key={x.theme}><b>{x.theme}</b><span>{x.quiet_n} of {x.n} members · group {x.move10_pct! >= 0 ? "+" : "−"}{Math.abs(x.move10_pct!).toFixed(1)}%{x.stalk_names.length ? <> · stalk: {x.stalk_names.map((n) => <button key={n} type="button" onClick={() => onOpen(n)}>{n}</button>)}</> : " · no member on the stalk list"}</span></li>)}</ul>}
            <p className="dc-sub" title={stalk.sign_rule}>{stalk.theme_cuts?.rule}</p>
          </Card>
          </> : null}

          {stalk?.fired && stalk._meta?.session ? (() => { const fr = stalk.fired, today = fr.filter((x) => x.sessions_ago === 0), stW = stalk.regime?.label ? REGIME_WORD[stalk.regime.label] ?? null : null;
            const fb = stW && stalk.hindcast?.fires ? stalk.hindcast.fires[stW] : null, g = fb && typeof fb !== "string" ? fb.listed : null, fa = stalk.hindcast?.fires?.all, ga = fa && typeof fa !== "string" ? fa.listed : null;
            const pc = (x: { mean: number; lo: number; hi: number } | null | undefined) => (x ? `${x.mean >= 0 ? "+" : "−"}${Math.abs(x.mean * 100).toFixed(1)}% (${(x.lo * 100).toFixed(1)} to ${(x.hi * 100).toFixed(1)})` : "not measured");
            return (
          <Card el="DC-FIRED" span="is-12" title={today.length ? `${today.length} stalk ${today.length === 1 ? "name" : "names"} fired on the ${day(stalk._meta.session)} close` : `No stalk name fired on the ${day(stalk._meta.session)} close`}
            sub={<>Fired = a name from the last five stalk lists closing at or above its trigger, near the day’s high · ring = that close, dot = the latest close · tick = the fire day’s low (the stop) · shaded = still buyable</>}>
            <Finding id="stalk_fires" />
            {fr.length ? <FollowUp f={firedAsFollow(fr, stalk._meta.session)} onOpen={onOpen} el="DC-FIRED-ROWS" legendA="close on the fire day" legendB="latest close" /> : <p className="dc-none">Nothing fired in the last three sessions.</p>}
            {g && ga && <p className="dc-sub" data-el="DC-FIRED-EVID">{`Replay, ${stW} markets (${g.fires.toLocaleString("en-IN")} fires): bought at the next open, listed names that fired gained ${pc(g.o)} more than the average stock over 10 sessions; all markets ${pc(ga.o)} over 10 sessions. The next open was ${pc(ga.gap)} above the fire close that session on average, and the fire day’s low was touched in ${Math.round((ga.hit?.mean ?? 0) * 100)} of 100 cases within 10 sessions.`}</p>}
          </Card>); })() : null}

          {follow?.rows?.length && follow._meta ? (() => { const bl = follow.counts?.by_list ?? {}, st = bl["stalk list"], w = bl["watch list"]; const n = follow._meta.sessions_after.length; return (
          <Card el="DC-FOLLOW" span="is-12" title={`${n} ${n === 1 ? "session" : "sessions"} on: ${st ? `${st.triggered} of ${st.n} stalk names closed strong above their trigger` : ""}${st && w ? "; " : ""}${w ? `${w.stopped} of ${w.n} watch names stopped out` : ""}`}
            sub={<>Lists made on the {day(follow._meta.base_session)} close, prices to {day(follow._meta.asof)} from NSE’s daily file · each line runs from the close then to the close now, measured from the name’s own trigger · the lists themselves are not rebuilt here · not enough sessions yet to judge the lists</>}>
            <FollowUp f={follow} onOpen={onOpen} />
          </Card>); })() : null}

          {paper?.rows?.length ? (() => { const f = paper.summary.filter((x) => x.window === "forward"), tot = (k: "waiting" | "open" | "closed") => f.reduce((a, x) => a + x[k], 0); return (
          <Card el="DC-PAPER" span="is-12" title={`Paper trades, no real money: ${tot("waiting")} waiting, ${tot("open")} running, ${tot("closed")} closed`}
            sub={<>Three rules fixed on the {day(paper._meta.frozen_on)} close and graded each evening from NSE’s daily file · bar = move since the paper entry, dashed = stop, square = finished · stop first, else sold at the 10th session close · faded = signalled before the rules were fixed, never counted</>}>
            <Finding id="paper_forward" />
            <PaperLedger p={paper} onOpen={onOpen} />
          </Card>); })() : null}

          {pasym?.summary?.length ? (() => { const S = pasym.summary, tot = (k: "waiting" | "open" | "closed") => S.reduce((a, x) => a + x[k], 0), need = (r: string) => Number((/\d+/.exec(r) ?? ["0"])[0]); return (
          <Card el="DC-PAPER-ASYM" span="is-6" title={`Leader lanes on paper, no real money: ${tot("waiting")} waiting, ${tot("open")} running, ${tot("closed")} closed`}
            sub={<>Every qualifying name since the {day(pasym._meta.first_signal)} close, frozen and graded each evening · bar = closed picked trades of the count a lane needs before it is read · result per ₹1 risked after cost</>}>
            <div className="dc-pa" data-el="DC-PAPER-ASYM-ROWS">
              {S.map((x) => <div key={x.lane} className="dc-pa-r" data-lane={x.lane} data-waiting={x.waiting} data-open={x.open} data-closed={x.closed} data-closed-picked={x.closed_picked} data-need={need(x.read_at)} data-mean={x.mean_r_final_net ?? ""} title={`${x.rule}. ${pasym._meta.read_rule}`}>
                <span className="dc-pa-n">{FND?.findings?.paper_forward?.lanes?.[x.lane] ?? x.rule}</span>
                <span className="dc-pa-t"><i style={{ width: `${Math.min(100, (100 * x.closed_picked) / Math.max(1, need(x.read_at)))}%` }} /></span>
                <b className="dc-pa-v">{x.closed_picked} of {need(x.read_at)}<em data-share="label">{x.mean_r_final_net != null ? `${sg(x.mean_r_final_net)} per ₹1 risked so far` : `${x.waiting} waiting, ${x.open} running, no result yet`}</em></b>
              </div>)}
            </div>
          </Card>); })() : null}

          {board && watchF ? (() => { /* the passing-setup count and the correction date come from asym_board.json (_meta.tiers, _meta.tier_corrections), never constants */
            const nPass = board._meta.tiers?.EDGE ?? null, TC = board._meta.tier_corrections, nBefore = TC?.tiers_in_map?.EDGE ?? null, cd = TC?.applied?.[0]?.date;
            const num = (n: number) => (n === 1 ? "one" : n.toLocaleString("en-IN")), wMoney = Object.values(watchF.lists).filter((l) => l.label === "MAKES MONEY").length;
            const passW = nPass == null ? `${board.edge.length} names under a setup that passes the pre-set rule` : `${nPass === 0 ? "no setup passes" : `${num(nPass)} ${nPass === 1 ? "setup passes" : "setups pass"}`} the pre-set rule${cd && nBefore != null && nBefore !== nPass ? ` after the ${dShort(cd)} correction (${num(nBefore)} did before)` : ""}`;
            return (
          <Card el="DC-TONIGHT-LISTS" span="is-6" title={`Tonight's study lists: ${passW}, so ${board.edge.length === 0 ? "no names are" : `${board.edge.length} names are`} listed; the explosion watch lists ${wMoney ? "names" : "no names"}`}
            sub={<span data-el="DC-TONIGHT-LISTS-SUB" data-pass={nPass ?? ""} data-before={nBefore ?? ""} data-date={cd ?? ""}>The {day(board._meta.session)} close · the asymmetry board and the explosion watch list names only from a setup or list whose replay record passed its pre-set rule{nPass === 0 && !wMoney ? "; tonight none does" : ""}</span>}>
            <Finding id="tonight_lists" />
            <p className="dc-sub" data-el="DC-BOARD-LINE" data-edge={board.edge.length} data-lead={board.lead.names_in_lead_rows_tonight}>Board: {board.edge.length} names under a passing setup; {board.lead.names_in_lead_rows_tonight.toLocaleString("en-IN")} names under {board.lead.lead_rows} setups the board marks: {board.lead.plain.replace(/; /g, ", ")}.</p>
            {cpool?.pools && (() => { const ps = Object.values(cpool.pools), money = ps.filter((x) => x.tier === "MAKES MONEY"), beat = ps.filter((x) => x.tier === "BEATS RANDOM ONLY"), cant = ps.filter((x) => x.tier.startsWith("cannot")); return (
              <p className="dc-sub" data-el="DC-COMBO-POOLS" data-pools={ps.length} data-money={money.length} data-beat={beat.length} data-cannot={cant.length} data-names={ps.reduce((a, x) => a + x.tonight_count, 0)}>
                Factor pools on the {day(cpool._meta.session)} close: {ps.length} pools, {money.length} made money in the replay, so no names are listed; {beat.map((x) => `${x.words} beats a random stock (${x.tonight_count} names tonight, counted)`).join("; ") || "none beats a random stock"}; {cant.length} too small to judge; the rest no advantage shown.</p>); })()}
            <Finding id="combo_tonight" />
            <div className="dc-wl" data-el="DC-WATCH-LISTS">{Object.entries(watchF.lists).map(([k, l]) => <span key={k} className="dc-wl-r" data-list={k} data-names={l.names_tonight} data-label={l.label}><b>{FND?.findings?.list_tiers?.names?.[k] ?? "a list"}</b><em data-share="label">{l.names_tonight} names tonight, none listed · {l.record}</em></span>)}</div>
          </Card>); })() : null}

          {tab === "all" ? <SecHead kind="nightly" el="DC-SEC-NIGHTLY-2" /> : null}
          <Card el="DC-ROUTER" span="is-12" title="Tonight’s market state decides which rules run" sub={<>One square per rule, in four coach lanes · the state switches rules on and off and changes how a trade is managed · flip the state to see the other playbook · coach rules are untested here: they point attention, the edge card below is the evidence</>}>
            <Router t={teachers} x={exits} smallMid={(d.ds?.state?.effective_state as string | undefined) ?? null} />
          </Card>

          <Card el="DC-EDGE" span="is-7" title="What works in this market" sub={<>Average result a trade for each setup type, after costs, every trade since 2020 · line = likely range · R = the risk you took</>}
            side={<Seg label="Market" value={reg} set={setReg} options={REG.map((r) => [r, `${cap1(REGIME_WORD[r]!)}${r === tonightReg ? " · now" : ""}`] as [string, string])} />}>
            <p className="dc-sub" data-el="DC-EDGE-OLDER"><OlderStudy /></p>
            {eb ? <EdgeBars fams={fams} regime={reg} fam={fam} setFam={setFam} /> : <p className="dc-empty" data-missing="1">Edge book not built tonight.</p>}
            {eb && <><h3 className="dc-h3 dc-mt2">How each type changes as the market changes</h3><EdgeSlopes fams={fams} tonight={tonightReg} fam={fam} setFam={setFam} /></>}
            {eb && (fams.find((f) => f.family === fam) ?? best ?? fams[0]) && <EdgeDetail f={(fams.find((f) => f.family === fam) ?? best ?? fams[0])!} regime={reg} onOpen={onOpen} />}
            <p className="dc-legend"><span><i className="is-teal" />has an edge</span><span><i className="is-grey" />no clear edge</span><span><i className="is-amber" />loses</span><span className="dc-link"><button type="button" onClick={() => onNav("lab")}>every cell and era in LAB →</button></span></p>
          </Card>
          <Card el="DC-MARKET" span="is-5" title="Where the market sits" sub="Share of stocks above their 20-, 50- and 200-day averages, on one scale">
            <Market d={d} regime={tonightReg} />
            <h3 className="dc-h3 dc-mt2">Above the 50-day average, last 120 sessions</h3><BreadthLine mon={mon} moods={d.cal?.sessions as Record<string, { mood?: string | null }> | undefined} tonightMood={(d.ds?.tonight_mood?.effective_mood as string | undefined) ?? null} />
            <p className="dc-sub">Line counts a wider list{mon?.universe?.n ? ` of ${mon.universe.n.toLocaleString("en-IN")} stocks` : ""}; the scale above counts liquid names only, so the two readings differ.</p>
          </Card>

          <Card el="DC-TIMING" span="is-7" title={zc ? `${zc.past} of ${zc.in + zc.past} names that closed above their trigger are already past the buy zone` : "Early or late?"}
            sub={<>Across = where the last close sits against each name’s own buy zone · up = confidence · filled = watch list, ring = next in line or already past · click a dot</>}>
            <Timing focus={focus} bench={bench} past={past} sel={cur?.s ?? null} onSelect={setSel} onOpen={onOpen} />
          </Card>

          <Card el="DC-WHY" span="is-5" title={cur ? `Why ${cur.s} scores ${cur.score}` : "Why a name scores what it does"} sub="Points earned of the points on offer, by reason · hover a row for the detail">
            {cur ? <div className="dc-why" data-el="DC-WHY-ROWS">{PART_ORDER.map((k) => { const part = cur.parts.find((q) => q.k === k); const max = k === "setup edge" ? 35 : k === "strong close" ? 20 : k === "group" ? 15 : k === "strong, not chased" ? 15 : k === "clean risk" ? 10 : 5; const pts = part?.points ?? 0; return <WhyRow key={k} k={k} pts={pts} max={max} why={part?.why ?? "not scored"} />; })}</div> : <p className="dc-empty">Nothing selected.</p>}
          </Card>

          <Card el="DC-WATCHLIST" span="is-12" title={focus.length ? `${focus.length === 1 ? "One name" : `${focus.length} names`} to watch` : "Nothing to watch tonight"}
            sub={focus.length ? <>Ranked by confidence, 0–100 · each bar is one day · dark line = trigger, green band = still buyable, dashed = stop · click a card to chart and size it</> : "No name is at a trigger in a setup type that works in this market."}
            side={<button type="button" className="dc-ghost" onClick={() => onNav("setups")}>all setups →</button>}>
            <Finding id="descriptive_list" share />
            <div className="dc-watches" data-el="DC-WATCHES">{focus.map((r) => <WatchCard key={r.s} r={r} set={barsets[r.s]} teachers={teachers} sel={r.s === cur?.s} dim={!!fam && !!r.family && r.family !== fam} onSelect={() => setSel(r.s)} />)}</div>
            {cur && <div className="dc-chart" data-el="DC-CHART-BOX"><h3 className="dc-chart-h">{cur.s}<span className="dc-sub">{cur.setup} · one bar a day</span></h3>
              <Candles key={cur.s} sym={cur.s} last={cur.last} el="DC-CHART" height={300} levels={[{ k: "trigger", price: cur.trigger, tone: "trigger" }, { k: "buy up to", price: cur.max_buy, tone: "zone" }, { k: "stop", price: cur.stop, tone: "stop" }]} /></div>}
            {bench.length > 0 && <p className="dc-bench" data-el="DC-BENCH"><span className="dc-sub">Next in line</span>{bench.map((r) => <button key={r.s} type="button" onClick={() => onOpen(r.s)}>{r.s}<i>{r.score}</i></button>)}</p>}
            {past.length > 0 && <p className="dc-bench is-past" data-el="DC-PAST" title={d.cv?.zone_rule ?? ""}><span className="dc-sub">Already past the buy zone · wait for a pullback</span>{past.map((r) => <button key={r.s} type="button" onClick={() => onOpen(r.s)} title={r.watch}>{r.s}<i>{r.score}</i></button>)}</p>}
          </Card>

          <Card el="DC-SIZE" span="is-7" title={cur ? `How much ${cur.s} to buy` : "How much to buy"} sub={sizeOk ? <>Risk {p.size.toFixed(2)}% of the account a trade · shares = risk ÷ (trigger − stop)</> : "Size not read tonight"}>
            {cur && sizeOk ? (
              <div className="dc-size" data-el="DC-SIZER" data-shares={shares}>
                <label className="dc-acct">My account ₹ <input type="number" min={10000} step={10000} value={capital} onChange={(e) => saveCapital(Math.max(0, Number(e.target.value) || 0))} data-el="DC-CAPITAL" aria-label="Account size in rupees" />
                  <input type="range" min={50000} max={2000000} step={10000} value={Math.min(2000000, Math.max(50000, capital))} onChange={(e) => saveCapital(Number(e.target.value))} aria-label="Account size slider" /></label>
                <div className="dc-size-n"><div><b data-el="DC-SHARES">{shares.toLocaleString("en-IN")}</b><span>shares</span></div><div><b>₹{num(Math.round(value))}</b><span>position, {capital > 0 ? Math.round((value / capital) * 100) : 0}% of account</span></div><div className="is-amber"><b>₹{num(Math.round(atRisk))}</b><span>lost if the stop hits</span></div></div>
                {steps && steps.length > 0 && <div className="dc-steps" data-el="DC-STEPS">{steps.map((st, i) => <span key={st.key} className={i === steps.length - 1 ? "is-now" : ""} title={st.hover}>{i > 0 && <i aria-hidden="true">→</i>}<b>{st.run.toFixed(2).replace(/\.?0+$/, "")}%</b> {st.word}</span>)}</div>}
                <div className="dc-acctbar" role="img" aria-label={`position is ${capital > 0 ? Math.round((value / capital) * 100) : 0}% of the account`}><i style={{ width: `${capital > 0 ? Math.min(100, (value / capital) * 100) : 0}%` }} /><em style={{ width: `${capital > 0 ? Math.min(100, (atRisk / capital) * 100) : 0}%` }} /></div>
                <div className="dc-order" data-act="1" data-el="DC-ORDER"><span data-el="DC-ORDER-TEXT">Only on a strong close near 3:15 pm · the idea expires in 5 sessions · trail the stop under 3-day lows once the gain equals the risk</span><button type="button" className="dc-copy" onClick={copy} data-act-button="1">{copied ? "Copied" : "Copy order"}</button></div>
              </div>
            ) : <p className="dc-empty" data-missing="1">{cur ? "Size not read tonight: the setups file is missing." : "No name selected."}</p>}
          </Card>

          {eb?.dip_buy_by_washout_age && <Card el="DC-DIP" span="is-5" title="When buying dips in leaders has paid" sub="Average result a trade on the paper ledger, by how many sessions had passed since the last washout day · line = likely range across whole washout episodes"><DipBars eb={eb} /></Card>}
          <Card el="DC-ROOM" span="is-12" title="Your room" sub="Entries left under your own caps, and what you hold">
            <div className="dc-room"><div><b>{caps?.today ? `${(caps.today.cap ?? 0) - (caps.today.count ?? 0)} of ${caps.today.cap ?? 0}` : "–"}</b><span>entries left today</span></div><div><b>{caps?.week ? `${(caps.week.cap ?? 0) - (caps.week.count ?? 0)} of ${caps.week.cap ?? 0}` : "–"}</b><span>entries left this week</span></div><div><b>{held == null ? "–" : held}</b><span>{held === 1 ? "position held" : "positions held"}</span></div>
              <div className="dc-room-l"><button type="button" className="dc-ghost" onClick={() => onNav("holdings")}>holdings →</button><button type="button" className="dc-ghost" onClick={() => onNav("market")}>market →</button><button type="button" className="dc-ghost" onClick={() => onNav("tonight")}>tonight’s routine →</button></div></div>
          </Card>
        </div>
        {extra && <section className="dc-more" data-el="DC-MORE"><h2 className="dc-more-h">More on the desk</h2><div className="dc-more-g">{extra}</div></section>}
        <p className="dc-foot">Backtest evidence since 2020, after costs; not a forecast. Analytics, not advice.</p>
      </section>
      </main>
    </TipProvider>
  );
}
function WhyRow({ k, pts, max, why }: { k: string; pts: number; max: number; why: string }) {
  const tip = useTip(); const neg = pts < 0;
  return <div className={`dc-whyr${neg ? " is-neg" : ""}`} tabIndex={0} data-k={k} data-points={pts} {...tipProps(tip, `${cap1(k)}: ${pts >= 0 ? "+" : ""}${pts} of ${max}`, [[why]])}><span>{cap1(k)}</span><span className="dc-whyt"><i style={{ width: `${Math.max(0, Math.min(100, (Math.abs(pts) / max) * 100))}%` }} /></span><b>{pts >= 0 ? "+" : ""}{pts}<small> / {max}</small></b></div>;
}
