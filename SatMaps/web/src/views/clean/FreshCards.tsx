/* Fresh, cloud-built cards (15 Nov 2026). Owner: "Why are you still working with 8 Nov data on the UI/tool". The NSE daily file
   gives 13 Nov payloads that no screen read: cloud_market / cloud_movers / cloud_groups / cloud_buyers / cloud_listings.json
   (web/tools/build_cloud_daily.py, field guide design/CLOUD_DAILY_FIELD_GUIDE_2026-11-15.md) and stock_axes.json
   (web/tools/build_stock_axes.py, design/STOCK_AXES_FIELD_GUIDE_2026-11-15.md). Decision taken on the owner's behalf: each sits as
   its own dated card above the older nightly card it relates to; nothing old is removed.
   These are DESCRIPTIONS: no verdict word, no tier. Colour roles: teal = up / rising, amber = down / falling, grey = neutral, ink = a count.
   Every value drawn is the file's own; nothing is recomputed except display rounding and ordering the file already gives.
   A missing or older-shaped file shows "not built yet" and never throws. Verified by tools/ux_overhaul/verify_fresh_clean.cjs. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { loadJson } from "@/lib/fileMeta";
import { Card, Seg } from "@/views/desk/DeskClean";
import { dShort } from "./dates";
import "./fresh.css";

type N = number | null | undefined;
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
const MINUS = "−";
const sg = (v: N, d = 1) => (isNum(v) ? `${v > 0 ? "+" : v < 0 ? MINUS : ""}${Math.abs(v).toFixed(d)}` : "–");
const f1 = (v: N, d = 1) => (isNum(v) ? v.toFixed(d) : "–");
const px2 = (v: N) => (isNum(v) ? v.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : "–");
const inr = (v: N) => (isNum(v) ? Math.round(v).toLocaleString("en-IN") : "–");
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const arr = <T,>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : []);

/** one fetch per file per page load (lib/fileMeta cache); undefined = loading, null = missing or unreadable */
export function useFile<T>(file: string, ok: (j: T) => boolean): T | null | undefined {
  const [v, setV] = useState<T | null | undefined>(undefined);
  useEffect(() => { if (!file) return; let live = true; void loadJson<T>(file).then((j) => { if (!live) return; try { setV(j && ok(j) ? j : null); } catch { setV(null); } }); return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [file]);
  return v;
}
function NotBuilt({ what, loading }: { what: string; loading?: boolean }) {
  return <p className="dc-empty" data-missing={loading ? undefined : "1"} aria-busy={loading ? "true" : undefined}>{loading ? `Loading ${what}…` : `Not built yet (${what}).`}</p>;
}

/* ================= MARKET: the market on <date> (cloud_market.json) ================= */
interface Bucket { stocks?: number; ret_1d_pct?: number; ret_5d_pct?: number; ret_20d_pct?: number }
interface CloudMarket {
  _meta?: { session?: string; what_this_is_not?: string; definitions?: Record<string, string> };
  today?: {
    date?: string; state?: string; breadth_50d_pct?: number; run?: { state?: string; sessions?: number }; breadth_change_5_sessions_pts?: number; breadth_change_20_sessions_pts?: number;
    thresholds?: { rising_at_or_above_pct?: number; falling_at_or_below_pct?: number }; turnover_buckets?: Record<string, Bucket>; above_20d_pct?: number; above_200d_pct?: number | null;
    advancers?: number; decliners?: number; unchanged?: number; explosive_days?: number; new_52w_highs?: number; new_52w_lows?: number; median_move_pct?: number; liquid_stocks?: number;
  };
  history?: Record<string, unknown[]>;
}
export function useCloudMarket() { return useFile<CloudMarket>("cloud_market.json", (j) => !!j.today); }

function BreadthChart({ dates, br, st, lo, hi }: { dates: string[]; br: N[]; st: string[]; lo: number; hi: number }) {
  const [h, setH] = useState<number | null>(null);
  const n = br.length, W = 1000, H = 150, X = (i: number) => (n > 1 ? (i / (n - 1)) * W : W / 2), Y = (v: number) => H - (clamp(v, 0, 100) / 100) * H;
  /* one path per run of the same state, so the colour of the line is the state of that session */
  const segs: { s: string; d: string }[] = [];
  for (let i = 0; i < n; i++) { const v = br[i]; if (!isNum(v)) continue; const s = st[i] ?? "none", prev = segs[segs.length - 1];
    if (prev && prev.s === s) prev.d += ` L${X(i).toFixed(1)},${Y(v).toFixed(1)}`;
    else { const pv = i > 0 ? br[i - 1] : null; segs.push({ s, d: isNum(pv) ? `M${X(i - 1).toFixed(1)},${Y(pv).toFixed(1)} L${X(i).toFixed(1)},${Y(v).toFixed(1)}` : `M${X(i).toFixed(1)},${Y(v).toFixed(1)}` }); } }
  const last = n - 1, lv = br[last], hi_ = h ?? last, hv = br[hi_];
  return (
    <div className="fz-bl" data-el="MC-FRESH-LINE" data-n={n} data-last={isNum(lv) ? lv : ""} data-first-date={dates[0] ?? ""} data-last-date={dates[last] ?? ""}>
      <div className="fz-bl-box" onPointerMove={(e) => { const r = e.currentTarget.getBoundingClientRect(); setH(clamp(Math.round(((e.clientX - r.left) / r.width) * (n - 1)), 0, n - 1)); }} onPointerLeave={() => setH(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" width="100%" height="150" role="img" aria-label={`Share of liquid stocks above their 50-day average, ${n} sessions; today ${f1(lv)}%`}>
          <rect x="0" y={Y(100)} width={W} height={Y(hi) - Y(100)} className="fz-band is-rising" />
          <rect x="0" y={Y(lo)} width={W} height={H - Y(lo)} className="fz-band is-falling" />
          <line x1="0" x2={W} y1={Y(hi)} y2={Y(hi)} className="fz-th" /><line x1="0" x2={W} y1={Y(lo)} y2={Y(lo)} className="fz-th" />
          {segs.map((g, i) => <path key={i} d={g.d} className={`fz-ln is-${g.s}`} vectorEffect="non-scaling-stroke" />)}
          {isNum(hv) && <line x1={X(hi_)} x2={X(hi_)} y1="0" y2={H} className="fz-cur" vectorEffect="non-scaling-stroke" />}
        </svg>
        <span className="fz-bl-y" style={{ top: `${(1 - hi / 100) * 100}%` }}>{hi}</span><span className="fz-bl-y" style={{ top: `${(1 - lo / 100) * 100}%` }}>{lo}</span>
        {isNum(lv) && <b className="fz-bl-dot" style={{ left: "100%", top: `${(1 - lv / 100) * 100}%` }} />}
      </div>
      <p className="fz-read" data-el="MC-FRESH-READ">{isNum(hv) ? <><b>{dShort(dates[hi_])}</b> {f1(hv)}% above · {st[hi_] ?? "not scored"}</> : "no reading"}<span className="fz-k"><i className="is-rising" />rising <i className="is-choppy" />choppy <i className="is-falling" />falling</span></p>
    </div>);
}

export function FreshMarketCard({ el = "MC-FRESH", span = "is-7" }: { el?: string; span?: string }) {
  const M = useCloudMarket();
  const t = M?.today, H = M?.history ?? {};
  const dates = arr<string>(H.date), br = arr<N>(H.breadth_50d_pct), st = arr<string>(H.state), ex = arr<N>(H.explosive_days);
  const lo = t?.thresholds?.falling_at_or_below_pct ?? 40, hi = t?.thresholds?.rising_at_or_above_pct ?? 60;
  const ex60 = ex.slice(-60).filter(isNum), exMin = ex60.length ? Math.min(...ex60) : null, exMax = ex60.length ? Math.max(...ex60) : null;
  const sess = t?.date ?? M?._meta?.session;
  const adv = t?.advancers ?? 0, dec = t?.decliners ?? 0, unc = t?.unchanged ?? 0, tot = adv + dec + unc;
  const B = t?.turnover_buckets ?? {};
  const bk: [string, string][] = [["large", "top 100"], ["mid", "next 150"], ["small", "the rest"]];
  const bmax = Math.max(1, ...bk.flatMap(([k]) => [B[k]?.ret_1d_pct, B[k]?.ret_5d_pct, B[k]?.ret_20d_pct].filter(isNum).map(Math.abs)));
  const defs = M?._meta?.definitions ?? {};
  return (
    <Card el={el} span={span} title={t ? `The market on ${dShort(sess)}: ${t.state ?? "not scored"}, ${t.run?.sessions ?? "?"} sessions in a row` : "The market today"}
      sub={<span title={M?._meta?.what_this_is_not}>Liquid stocks above their 50-day average, last {br.length} sessions · from NSE’s daily file</span>}>
      {M === undefined ? <NotBuilt what="cloud_market.json" loading /> : !M || !t ? <NotBuilt what="cloud_market.json" /> : <>
        <BreadthChart dates={dates} br={br} st={st} lo={lo} hi={hi} />
        <div className="fz-stats" data-el="MC-FRESH-STATS">
          <span className="fz-stat" data-k="breadth" data-v={t.breadth_50d_pct ?? ""} title={defs["today.breadth_50d_pct"]}><b>{f1(t.breadth_50d_pct)}%</b><i>above 50-day</i></span>
          <span className="fz-stat" data-k="chg5" data-v={t.breadth_change_5_sessions_pts ?? ""} title="breadth today minus 5 sessions ago, points"><b className={tone(t.breadth_change_5_sessions_pts)}>{sg(t.breadth_change_5_sessions_pts)}</b><i>pts in 5 sessions</i></span>
          <span className="fz-stat" data-k="chg20" data-v={t.breadth_change_20_sessions_pts ?? ""} title="breadth today minus 20 sessions ago, points"><b className={tone(t.breadth_change_20_sessions_pts)}>{sg(t.breadth_change_20_sessions_pts)}</b><i>pts in 20</i></span>
          <span className="fz-stat" data-k="a20" data-v={t.above_20d_pct ?? ""} title="% of liquid stocks above their 20-session average"><b>{f1(t.above_20d_pct)}%</b><i>above 20-day</i><Mini v={t.above_20d_pct} /></span>
          <span className="fz-stat" data-k="a200" data-v={t.above_200d_pct ?? ""} title="% of liquid stocks above their 200-session average"><b>{isNum(t.above_200d_pct) ? `${f1(t.above_200d_pct)}%` : "–"}</b><i>above 200-day</i><Mini v={t.above_200d_pct} /></span>
        </div>
        <div className="fz-split" data-el="MC-FRESH-ADV" data-adv={adv} data-dec={dec} data-unc={unc} role="img" aria-label={`${adv} up, ${dec} down, ${unc} flat`} title="liquid stocks (funds out) up / down / flat against NSE's previous close">
          <span className="fz-split-t">{tot > 0 && <><i className="is-up" style={{ width: `${(adv / tot) * 100}%` }} /><i className="is-flat" style={{ width: `${(unc / tot) * 100}%` }} /><i className="is-dn" style={{ width: `${(dec / tot) * 100}%` }} /></>}</span>
          <span className="fz-split-l"><b className="is-up">{adv} up</b><b className="is-dn">{dec} down</b></span>
        </div>
        <div className="fz-row2">
          <span className="fz-pair" data-el="MC-FRESH-HL" data-hi={t.new_52w_highs ?? ""} data-lo={t.new_52w_lows ?? ""} title="intraday high above (low below) all of the prior 250 sessions">
            <b>{t.new_52w_highs ?? "–"}</b> new 52-week highs · <b>{t.new_52w_lows ?? "–"}</b> lows</span>
          <span className="fz-exp" data-el="MC-FRESH-EXPL" data-v={t.explosive_days ?? ""} data-min={exMin ?? ""} data-max={exMax ?? ""} title={`explosive days among liquid stocks today; range over the last ${ex60.length} sessions ${exMin}–${exMax}`}>
            <b>{t.explosive_days ?? "–"}</b> explosive days
            <span className="fz-exp-t">{isNum(t.explosive_days) && isNum(exMin) && isNum(exMax) && <em style={{ left: `${exMax > exMin ? ((clamp(t.explosive_days, exMin, exMax) - exMin) / (exMax - exMin)) * 100 : 50}%` }} />}</span>
            <i>{exMin ?? "–"}–{exMax ?? "–"} in 60 sessions</i></span>
        </div>
        <div className="fz-bk" data-el="MC-FRESH-BUCKETS">
          <p className="fz-bk-h">Average move by turnover rank, not index membership · 1 / 5 / 20 sessions</p>
          {bk.map(([k, w]) => { const b = B[k]; return (
            <div key={k} className="fz-bk-r" data-bucket={k} data-r1={b?.ret_1d_pct ?? ""} data-r5={b?.ret_5d_pct ?? ""} data-r20={b?.ret_20d_pct ?? ""} title={`${b?.stocks ?? "?"} stocks ranked ${w} by 20-session median turnover`}>
              <span className="fz-bk-n">{w}</span>
              {[b?.ret_1d_pct, b?.ret_5d_pct, b?.ret_20d_pct].map((v, i) => <span key={i} className="fz-bk-b"><span className="fz-dv"><i className={isNum(v) && v < 0 ? "is-dn" : "is-up"} style={isNum(v) ? dvStyle(v, bmax) : undefined} /></span><b>{sg(v)}%</b></span>)}
            </div>); })}
        </div>
      </>}
    </Card>);
}
const tone = (v: N) => (isNum(v) ? (v > 0 ? "is-up" : v < 0 ? "is-dn" : "") : "");
function Mini({ v }: { v: N }) { return <span className="fz-mini" aria-hidden="true"><i style={{ width: `${isNum(v) ? clamp(v, 0, 100) : 0}%` }} /></span>; }
/** a bar growing from the middle: right for up, left for down */
const dvStyle = (v: number, max: number) => { const w = (Math.min(Math.abs(v), max) / max) * 50; return v >= 0 ? { left: "50%", width: `${w}%` } : { left: `${50 - w}%`, width: `${w}%` }; };

/* ================= stock_axes.json: the market block and per-stock axes ================= */
interface Trans { from_count?: number; to?: Record<string, { count?: number; p?: number; thin?: boolean }> }
interface RunLen { runs?: number; median?: number; q1?: number; q3?: number; min?: number; max?: number; lengths?: number[]; thin?: boolean }
interface AxRow {
  theme?: string; industry?: string; close?: number;
  rs_velocity?: { now?: number | null; then?: number | null; rs_change_20d?: number | null; word?: string | null };
  stop_trust?: { hit_within_3_pct?: number; entries?: number; hits?: number; liquid_median_pct?: number; word?: string };
  garch?: { status?: string; sigma_pct?: number; pctile_own_250?: number; word?: string };
  base?: { label?: string | null; detail?: string | null; reason?: string; duration_ratio?: number };
  dvwap120?: { value?: number; close_vs_pct?: number; close_vs_normal_days?: number; flag?: boolean | null };
  backdrop?: { layers?: Record<string, string | null>; group?: { name?: string; kind?: string; rank?: number; of?: number }; sentence?: string; missing?: unknown };
  sizing?: { entry?: number; stop?: number; adv_shares_20?: number; engine_plan_shares?: number; profiles?: Record<string, [number, number, number, string]> };
}
interface StockAxes {
  _meta?: { session?: string; rules?: Record<string, string>; layer_dates?: Record<string, unknown> };
  market?: {
    session?: string; state?: string; sessions_scored?: number; scored_from?: string; thin_rule?: string;
    next_session?: Record<string, Trans>; ahead_5_sessions?: Record<string, Trans>; run_lengths?: Record<string, RunLen>;
    current_run?: { state?: string; sessions?: number; median_past_run?: number; past_runs_that_reached_this_length?: number; of_those_went_longer?: number }; sentence?: string;
    stop_trust?: { word?: string; hit_within_3_pct?: number; entries?: number; hits?: number; normal?: { median_of_past_readings_pct?: number; q1_pct?: number; q3_pct?: number }; honest_note?: string; rule?: string };
  };
  sizing_profiles?: Record<string, { risk_per_trade_pct?: number; heat_pct?: number; max_positions?: number; role?: string; alias_of?: string; spec_vs_config?: string }>;
  rows?: Record<string, AxRow>;
}
export function useAxes() { return useFile<StockAxes>("stock_axes.json", (j) => !!j && typeof j === "object" && (!!j.rows || !!j.market)); }
const ST3 = ["rising", "choppy", "falling"] as const;

/** REGIME_TRANSITION_TABLE on the strip: "Choppy has held 5 sessions; stayed the same next session 82 of 100 times (120 of 146)."
 *  The diagonal cell of the next-session table for the current state (stock_axes.json market block). */
export function holdSentence(m: StockAxes["market"]): string | null {
  const c = m?.current_run, st = c?.state ?? m?.state; if (!st) return null;
  const T = m?.next_session?.[st], d = T?.to?.[st];
  if (!isNum(d?.p) || !isNum(d?.count) || !isNum(T?.from_count)) return null;
  return `${cap1(st)} has held ${c?.sessions ?? "?"} sessions; stayed the same next session ${Math.round(d!.p! * 100)} of 100 times.`;
}
/** "Choppy spells usually last about 4 sessions; 8 of the 11 that got this far went longer." */
export function runSentence(m: StockAxes["market"]): string | null {
  const c = m?.current_run; if (!c?.state || !isNum(c.median_past_run)) return null;
  return `${cap1(c.state)} spells usually last about ${c.median_past_run} sessions; this one is at ${c.sessions ?? "?"}${isNum(c.past_runs_that_reached_this_length) && isNum(c.of_those_went_longer) ? `, and ${c.of_those_went_longer} of the ${c.past_runs_that_reached_this_length} that got this far went longer` : ""}.`;
}
function RunStrip({ rl, now, state }: { rl: RunLen; now: number | undefined; state: string }) {
  const L = arr<number>(rl.lengths).filter(isNum), max = Math.max(1, rl.max ?? 0, now ?? 0, ...L), X = (v: number) => `${(clamp(v, 0, max) / max) * 100}%`;
  const seen: Record<number, number> = {};
  return (
    <div className="fz-run" data-el="MC-AXES-RUN" data-state={state} data-median={rl.median ?? ""} data-q1={rl.q1 ?? ""} data-q3={rl.q3 ?? ""} data-now={now ?? ""} data-runs={rl.runs ?? L.length}
      role="img" aria-label={`${state} spells: median ${rl.median} sessions, middle half ${rl.q1} to ${rl.q3}; now ${now}`}>
      <span className="fz-run-t">
        {isNum(rl.q1) && isNum(rl.q3) && <i className="fz-run-q" style={{ left: X(rl.q1), width: `${((clamp(rl.q3, 0, max) - clamp(rl.q1, 0, max)) / max) * 100}%` }} title={`middle half of past ${state} spells: ${rl.q1} to ${rl.q3} sessions`} />}
        {L.map((v, i) => { const k = (seen[v] = (seen[v] ?? 0) + 1); return <i key={i} className="fz-run-d" style={{ left: X(v), bottom: `${4 + (k - 1) * 5}px` }} title={`a past ${state} spell of ${v} sessions`} />; })}
        {isNum(rl.median) && <i className="fz-run-m" style={{ left: X(rl.median) }} title={`median ${rl.median} sessions`} />}
        {isNum(now) && <b className="fz-run-now" style={{ left: X(now) }} title={`this spell: ${now} sessions so far`}><span>now {now}</span></b>}
      </span>
      <span className="fz-run-a"><em style={{ left: "0%" }}>0</em><em style={{ left: X(rl.median ?? 0) }}>median {rl.median}</em><em style={{ left: "100%" }}>{max} sessions</em></span>
    </div>);
}
function Grid({ T, label, el }: { T: Record<string, Trans> | undefined; label: string; el: string }) {
  if (!T) return <p className="dc-empty" data-missing="1">{label}: not in the file.</p>;
  return (
    <div className="fz-grid" data-el={el}>
      <p className="fz-grid-h">{label}</p>
      <div className="fz-grid-t" role="table" aria-label={label}>
        <span className="fz-gc is-h" role="columnheader">from ↓ to →</span>{ST3.map((s) => <span key={s} className="fz-gc is-h" role="columnheader">{s}</span>)}
        {ST3.map((f) => <div key={f} role="row" style={{ display: "contents" }}>
          <span className="fz-gc is-h is-r" role="rowheader">{f}<i>{T[f]?.from_count ?? "–"}</i></span>
          {ST3.map((to) => { const c = T[f]?.to?.[to]; const p = isNum(c?.p) ? c!.p : 0; return (
            <span key={to} role="cell" className={`fz-gc is-c${c?.thin ? " is-thin" : ""}`} data-from={f} data-to={to} data-count={c?.count ?? ""} data-p={c?.p ?? ""} data-thin={c?.thin ? 1 : 0}
              style={{ ["--p" as string]: String(p) }} title={`After a ${f} session${el.endsWith("5") ? ", 5 sessions later" : ", the next session"} was ${to} ${c?.count ?? 0} times of ${T[f]?.from_count ?? 0}${c?.thin ? " (few cases: rough)" : ""}`}>
              <b>{c?.count ?? "–"}</b></span>); })}
        </div>)}
      </div>
    </div>);
}
export function MarketAxesCard({ el = "MC-AXES", span = "is-5" }: { el?: string; span?: string }) {
  const A = useAxes(), m = A?.market;
  const state = m?.current_run?.state ?? m?.state ?? "", rl = state ? m?.run_lengths?.[state] : undefined, s = m?.stop_trust, nm = s?.normal;
  const sx = (v: N) => `${isNum(v) ? clamp(v, 0, 100) : 0}%`;
  return (
    <Card el={el} span={span} title={m ? `How long a ${state || "market"} spell usually lasts` : "How long this state usually lasts"}
      sub={m ? <span title={m.sentence}>Completed spells since {dShort(m.scored_from)} ({m.sessions_scored ?? "?"} sessions) · dot = one past spell</span> : undefined}>
      {A === undefined ? <NotBuilt what="stock_axes.json" loading /> : !m ? <NotBuilt what="stock_axes.json market block" /> : <>
        {rl ? <RunStrip rl={rl} now={m.current_run?.sessions} state={state} /> : <p className="dc-empty" data-missing="1">No completed {state} spells in the file.</p>}
        <p className="fz-say" data-el="MC-AXES-SAY">{runSentence(m) ?? "Run lengths not in the file."}</p>
        {holdSentence(m) && <p className="fz-say is-hold" data-el="MC-AXES-HOLD" title={`${m.next_session?.[m.current_run?.state ?? m.state ?? ""]?.to?.[m.current_run?.state ?? m.state ?? ""]?.count ?? "?"} of ${m.next_session?.[m.current_run?.state ?? m.state ?? ""]?.from_count ?? "?"} sessions: the diagonal of the next-session table below for the current state (how often a session in this state was followed by one in the same state, since the scoring began).`}>{holdSentence(m)}</p>}
        <div className="fz-grids"><Grid T={m.next_session} label="Next session" el="MC-AXES-NEXT1" /><Grid T={m.ahead_5_sessions} label="5 sessions later" el="MC-AXES-NEXT5" /></div>
        <p className="fz-sub2" title={m.thin_rule}>Counts of past sessions · darker = more often · dotted = under 20 cases, rough</p>
        {s && <div className="fz-stop" data-el="MC-AXES-STOP" data-hit={s.hit_within_3_pct ?? ""} data-q1={nm?.q1_pct ?? ""} data-q3={nm?.q3_pct ?? ""} data-word={s.word ?? ""} title={`How ordinary day-to-day noise treated a tight stop lately; nothing on this card is tested (the study of tight stops is in LAB). Rule ${s.rule ?? "not named"}; ${s.hits ?? "?"} of ${s.entries ?? "?"} tight stops. Read from stock_axes.json (market block); writing it nightly into market_state.json is a local-machine item.`}>
          <span className="fz-stop-t"><i style={{ left: sx(nm?.q1_pct), width: `${isNum(nm?.q1_pct) && isNum(nm?.q3_pct) ? clamp(nm!.q3_pct!, 0, 100) - clamp(nm!.q1_pct!, 0, 100) : 0}%` }} /><b style={{ left: sx(s.hit_within_3_pct) }} /></span>
          <span className="fz-stop-s">Tight stops were hit {isNum(s.hit_within_3_pct) ? Math.round(s.hit_within_3_pct) : "?"} of 100 times within 3 sessions this month (usually {isNum(nm?.q1_pct) ? Math.round(nm!.q1_pct!) : "?"}–{isNum(nm?.q3_pct) ? Math.round(nm!.q3_pct!) : "?"}): <b className="fz-stop-w" data-el="MC-AXES-STOP-WORD" data-rule={s.rule ?? ""} title={`Rule ${s.rule ?? "not named"} (stock_axes.json market.stop_trust). The nightly market_state.json field is a local-machine item.`}>{s.word ?? "not read"}</b>. Day-to-day noise only, nothing tested.</span>
        </div>}
      </>}
    </Card>);
}

/* ================= TODAY: movers on <date> (cloud_movers.json) ================= */
interface MoverStock { sym?: string; ret_pct?: number; normal_days?: number; vol_x?: number; deliv_x?: number; deliv_pct?: number; deliv_pct_norm?: number; gap_pct?: number; turnover_cr?: number; playbook_name?: string | null; close?: number }
interface CloudMovers { _meta?: { session?: string; what_this_is_not?: string }; counts?: Record<string, number>; lists?: Record<string, { rule?: string; count?: number; names?: string[] }>; stocks?: Record<string, MoverStock> }
type MView = "normal" | "volume" | "delivery" | "gaps";
const MVIEWS: [MView, string][] = [["normal", "Up and down"], ["volume", "Volume"], ["delivery", "Delivery"], ["gaps", "Gaps"]];
export function FreshMoversCard({ el = "TC-FRESH", span = "is-12", onOpen }: { el?: string; span?: string; onOpen?: (s: string) => void }) {
  const M = useFile<CloudMovers>("cloud_movers.json", (j) => !!j.lists && !!j.stocks);
  const [v, setV] = useState<MView>("normal");
  const L = M?.lists ?? {}, S = M?.stocks ?? {}, C = M?.counts ?? {};
  const names = (k: string, n: number) => arr<string>(L[k]?.names).slice(0, n);
  const explosive = names("explosive", 12);
  const rows = useMemo((): { k: string; sym: string; v: number; text: string; side: "up" | "dn" }[] => {
    const mk = (k: string, n: number, f: (s: MoverStock) => number | undefined, t: (s: MoverStock) => string) => names(k, n).flatMap((sym) => { const s = S[sym]; const x = s ? f(s) : undefined; return s && isNum(x) ? [{ k, sym, v: x, text: t(s), side: (x < 0 ? "dn" : "up") as "up" | "dn" }] : []; });
    if (v === "normal") return [...mk("gainers_normal_days", 8, (s) => s.normal_days, (s) => `${sg(s.normal_days)} normal days · ${sg(s.ret_pct)}% today`), ...mk("losers_normal_days", 8, (s) => s.normal_days, (s) => `${sg(s.normal_days)} normal days · ${sg(s.ret_pct)}% today`)];
    if (v === "volume") return mk("volume", 12, (s) => s.vol_x, (s) => `${f1(s.vol_x)}x its usual volume · ${sg(s.ret_pct)}% today`);
    if (v === "delivery") return mk("delivery", 12, (s) => s.deliv_x, (s) => `${f1(s.deliv_x)}x its usual delivery · ${sg(s.ret_pct)}% today`);
    return [...mk("gap_up", 8, (s) => s.gap_pct, (s) => `opened ${sg(s.gap_pct)}% · closed ${sg(s.ret_pct)}% today`), ...mk("gap_down", 8, (s) => s.gap_pct, (s) => `opened ${sg(s.gap_pct)}% · closed ${sg(s.ret_pct)}% today`)];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [M, v]);
  const max = Math.max(1e-9, ...rows.map((r) => Math.abs(r.v))), signed = v === "normal" || v === "gaps";
  const rule = v === "normal" ? `${L.gainers_normal_days?.rule ?? ""} · ${L.losers_normal_days?.rule ?? ""}` : v === "gaps" ? `${L.gap_up?.rule ?? ""} · ${L.gap_down?.rule ?? ""}` : L[v]?.rule ?? "";
  const sess = M?._meta?.session;
  return (
    <Card el={el} span={span} title={M ? `Movers on ${dShort(sess)}: ${C.explosive ?? 0} explosive days, ${C.volume ?? 0} stocks on 2x volume` : "Movers today"}
      sub={M ? <span title={M._meta?.what_this_is_not}>{C.delivery ?? 0} rose on 2x delivery · {C.gap_up ?? 0} gap-ups, {C.gap_down ?? 0} gap-downs · tag = tonight’s playbook</span> : undefined}
      side={M ? <Seg label="Movers list" value={v} set={setV} options={MVIEWS} /> : undefined}>
      {M === undefined ? <NotBuilt what="cloud_movers.json" loading /> : !M ? <NotBuilt what="cloud_movers.json" /> : <>
        {explosive.length > 0 && <p className="fz-chips" data-el="TC-FRESH-EXPL" data-n={C.explosive ?? ""} title={L.explosive?.rule}><span className="fz-chips-l">Explosive</span>{explosive.map((s) => <Sym key={s} s={s} onOpen={onOpen} extra={` ${sg(S[s]?.ret_pct)}% today`} />)}</p>}
        <div className="fz-list" data-el="TC-FRESH-LIST" data-view={v} title={rule}>
          {rows.map((r) => (
            <div key={r.k + r.sym} className={`fz-li is-${r.side}`} data-list={r.k} data-sym={r.sym} data-v={r.v}>
              <span className="fz-li-n"><Sym s={r.sym} onOpen={onOpen} />{S[r.sym]?.playbook_name ? <em className="fz-tag" data-share="label" data-el="FR-PLAYBOOK" title="Tonight's playbook for this stock (poly_read.json, same session)">{S[r.sym]!.playbook_name}</em> : null}</span>
              <span className="fz-li-t">{signed ? <span className="fz-dv"><i className={r.side === "dn" ? "is-dn" : "is-up"} style={dvStyle(r.v, max)} /></span> : <span className="fz-bar"><i style={{ width: `${(Math.abs(r.v) / max) * 100}%` }} /></span>}</span>
              <span className="fz-li-v tc-stack"><b data-share="label">{r.text}</b></span>
            </div>))}
          {rows.length === 0 && <p className="dc-empty">No stock on this list today.</p>}
        </div>
      </>}
    </Card>);
}
function Sym({ s, onOpen, extra }: { s: string; onOpen?: (s: string) => void; extra?: string }) {
  return onOpen ? <button type="button" className="tn-sym fz-sym" data-sym={s} onClick={() => onOpen(s)}>{s}{extra && <span className="fz-x tc-stack">{extra}</span>}</button> : <span className="fz-sym" data-sym={s}><b>{s}</b>{extra && <span className="fz-x tc-stack">{extra}</span>}</span>;
}

/* ================= MAP / RADAR: groups on <date> (cloud_groups.json) ================= */
interface GRow { name?: string; members_liquid?: number; ret_1d_pct?: number; ret_5d_pct?: number; ret_20d_pct?: number; ret_60d_pct?: number; above_50d_pct?: number; rank?: number; rank_change_5?: number | null; rank_change_20?: number | null; at_20d_high_today?: number; explosive_last_5?: number }
interface GLevel { rows?: GRow[]; groups?: number; ranked?: number; taxonomy_date?: string; membership_as_of?: string; as_of?: string }
interface CloudGroups { _meta?: { session?: string; what_this_is_not?: string; membership?: { taxonomy_date?: string } }; levels?: Record<string, GLevel> }
type GLev = "sector" | "industry" | "sub_industry" | "theme";
const GLEVS: [GLev, string][] = [["sector", "Sectors"], ["industry", "Industries"], ["sub_industry", "Sub-industries"], ["theme", "Themes"]];
/** the membership date: on the level (rebuilt payload), else _meta.membership (first build) */
const memDate = (G: CloudGroups | null | undefined, l: GLev) => { const x = G?.levels?.[l]; return x?.taxonomy_date ?? x?.membership_as_of ?? x?.as_of ?? G?._meta?.membership?.taxonomy_date ?? null; };
export function FreshGroupsCard({ el, level: level0 = "sector", span = "is-12" }: { el: string; level?: GLev; span?: string }) {
  const G = useFile<CloudGroups>("cloud_groups.json", (j) => !!j.levels);
  const [lv, setLv] = useState<GLev>(level0), [all, setAll] = useState(false);
  const rows = useMemo(() => arr<GRow>(G?.levels?.[lv]?.rows).filter((r) => isNum(r.rank)).sort((a, b) => a.rank! - b.rank!), [G, lv]);
  const shown = all ? rows : rows.slice(0, 12), max = Math.max(1, ...rows.map((r) => Math.abs(r.ret_20d_pct ?? 0)));
  const smax = Math.max(1, ...shown.flatMap((r) => [r.ret_1d_pct, r.ret_5d_pct, r.ret_20d_pct, r.ret_60d_pct].filter(isNum).map(Math.abs)));
  const top = rows[0], bot = rows[rows.length - 1], word = ({ sector: "sector", industry: "industry", sub_industry: "sub-industry", theme: "theme" } as Record<GLev, string>)[lv];
  return (
    <Card el={el} span={span} title={G && top && bot ? `Groups on ${dShort(G._meta?.session)}: ${top.name} strongest over 20 sessions, ${bot.name} weakest` : "Groups today"}
      sub={G ? <span title={G._meta?.what_this_is_not}>Average move of each {word}’s liquid stocks · group membership as of {dShort(memDate(G, lv))}</span> : undefined}
      side={G ? <Seg label="Group level" value={lv} set={(k) => { setLv(k); setAll(false); }} options={GLEVS} /> : undefined}>
      {G === undefined ? <NotBuilt what="cloud_groups.json" loading /> : !G ? <NotBuilt what="cloud_groups.json" /> : !rows.length ? <NotBuilt what={`cloud_groups.json ${word} rows`} /> : <>
        <div className="fz-gl" data-el={`${el}-ROWS`} data-level={lv} data-n={rows.length}>
          <div className="fz-gr is-h" aria-hidden="true"><span>#</span><span>{cap1(word)}</span><span>20 sessions</span><span className="fz-sm-h">1 · 5 · 20 · 60</span><span>above 50-day</span></div>
          {shown.map((r) => { const rc = r.rank_change_5; return (
            <div key={r.name} className="fz-gr" data-name={r.name} data-rank={r.rank} data-r20={r.ret_20d_pct ?? ""} data-a50={r.above_50d_pct ?? ""} data-rc5={rc ?? ""}
              title={`${r.name}: ${r.members_liquid ?? "?"} liquid stocks · 1 / 5 / 20 / 60 sessions ${sg(r.ret_1d_pct)} / ${sg(r.ret_5d_pct)} / ${sg(r.ret_20d_pct)} / ${sg(r.ret_60d_pct)}% · ${r.at_20d_high_today ?? 0} at a 20-session high today · rank ${isNum(rc) ? (rc > 0 ? `up ${rc}` : rc < 0 ? `down ${-rc}` : "same") : "new"} in 5 sessions`}>
              <span className="fz-gr-k">{r.rank}<em className={isNum(rc) && rc > 0 ? "is-up" : isNum(rc) && rc < 0 ? "is-dn" : ""}>{isNum(rc) ? (rc > 0 ? `▲${rc}` : rc < 0 ? `▼${-rc}` : "=") : "·"}</em></span>
              <span className="fz-gr-n">{r.name}</span>
              <span className="fz-gr-b"><span className="fz-dv"><i className={(r.ret_20d_pct ?? 0) < 0 ? "is-dn" : "is-up"} style={dvStyle(r.ret_20d_pct ?? 0, max)} /></span><b>{sg(r.ret_20d_pct)}%</b></span>
              <span className="fz-sm" aria-hidden="true">{[r.ret_1d_pct, r.ret_5d_pct, r.ret_20d_pct, r.ret_60d_pct].map((x, i) => <span key={i}><i className={isNum(x) && x < 0 ? "is-dn" : "is-up"} style={isNum(x) ? { height: `${Math.max(4, (Math.abs(x) / smax) * 50)}%`, ...(x < 0 ? { top: "50%" } : { bottom: "50%" }) } : undefined} /></span>)}</span>
              <span className="fz-gr-a" data-phone="above 50-day"><Mini v={r.above_50d_pct} /><b>{f1(r.above_50d_pct, 0)}%</b></span>
            </div>); })}
        </div>
        {rows.length > 12 && <p className="dc-legend"><span className="dc-link"><button type="button" onClick={() => setAll(!all)}>{all ? "show the top 12" : `show all ${rows.length}`}</button></span><span>▲▼ = places climbed or lost in 5 sessions</span></p>}
      </>}
    </Card>);
}

/* ================= COMMAND / TONIGHT: buying footprints on <date> (cloud_buyers.json) ================= */
interface BRow { sym?: string; ret_pct?: number; signs?: string[]; n_signs?: number; heavy_delivery_up_days_20?: number; deliv_pct?: number; deliv_pct_norm?: number; playbook?: string | null }
interface CloudBuyers { _meta?: { session?: string; what_this_is_not?: string; definitions?: Record<string, string> }; counts?: Record<string, number>; rows?: BRow[] }
export const SIGNS: [string, string][] = [["heavy_delivery_up_day", "heavy delivery up day"], ["pocket_pivot", "pocket pivot"], ["rising_ticket", "bigger tickets"], ["delivery_cluster_10", "delivery cluster"], ["delivery_share_rising", "delivery share up"], ["tape_presence_2of3", "2 of 3 tape parts"]];
/** the file's what-this-is-not sentence for the face: a trailing "Not <file>.json." (a file name) stays in the hover only */
export const faceNot = (t: string | undefined) => (t ?? "").replace(/\s*Not [a-z_]+\.json\.?\s*$/, "").trim();
export function FreshBuyersCard({ el, span = "is-12", onOpen, n = 12 }: { el: string; span?: string; onOpen?: (s: string) => void; n?: number }) {
  const B = useFile<CloudBuyers>("cloud_buyers.json", (j) => Array.isArray(j.rows));
  const [all, setAll] = useState(false);
  const rows = arr<BRow>(B?.rows), shown = all ? rows.slice(0, 60) : rows.slice(0, n), C = B?.counts ?? {}, D = B?._meta?.definitions ?? {};
  return (
    <Card el={el} span={span} title={B ? `Buying footprints on ${dShort(B._meta?.session)}: ${rows.length} stocks show at least one sign; ${C.tape_presence_2of3 ?? 0} show 2 of 3 tape parts` : "Buying footprints today"}
      sub={B ? <span>Teal square = sign on today · most signs first</span> : undefined}>
      {B === undefined ? <NotBuilt what="cloud_buyers.json" loading /> : !B ? <NotBuilt what="cloud_buyers.json" /> : <>
        <div className="fz-bt" data-el={`${el}-ROWS`} data-n={rows.length}>
          <div className="fz-br is-h">{<span />}{SIGNS.map(([k, w]) => <span key={k} className="fz-bh" data-sign={k} data-count={C[k] ?? ""} title={D[k] ?? w}>{w}<b>{C[k] ?? "–"}</b></span>)}</div>
          {shown.map((r) => { const on = new Set(arr<string>(r.signs)); return (
            <div key={r.sym} className="fz-br" data-sym={r.sym} data-n={r.n_signs ?? on.size} data-signs={[...on].join(",")}
              title={`${r.sym}: ${sg(r.ret_pct)}% today · ${r.heavy_delivery_up_days_20 ?? "?"} heavy-delivery up days in 20 sessions · delivery ${f1(r.deliv_pct)}% today (usually ${f1(r.deliv_pct_norm)}%)`}>
              <span className="fz-br-n"><Sym s={r.sym ?? "?"} onOpen={onOpen} /><i>{r.n_signs ?? on.size}</i></span>
              {SIGNS.map(([k, w]) => <span key={k} className={`fz-cell${on.has(k) ? " is-on" : ""}`} data-sign={k} aria-label={`${w}: ${on.has(k) ? "on" : "off"}`} />)}
            </div>); })}
        </div>
        <p className="fz-not" data-el={`${el}-NOT`} title={B._meta?.what_this_is_not ?? ""}>{faceNot(B._meta?.what_this_is_not)}</p>
        {rows.length > n && <p className="dc-legend"><span className="dc-link"><button type="button" onClick={() => setAll(!all)}>{all ? `show the first ${n}` : `show ${Math.min(60, rows.length)} of ${rows.length}`}</button></span></p>}
      </>}
    </Card>);
}

/* ================= IPO: recent listings on <date> (cloud_listings.json) ================= */
interface LRow { sym?: string; first_seen?: string; sessions_since?: number; pct_from_high?: number; base_depth_pct?: number; base_sessions?: number; vol_x_post_listing?: number | null; listing_flags?: string[]; liquid_today?: boolean; turnover_20d_median_cr?: number }
interface CloudListings { _meta?: { session?: string; what_this_is_not?: string; window_sessions?: number; window_from?: string }; count?: number; rows?: LRow[] }
type LView = "all" | "liquid";
export function FreshListingsCard({ el = "IC-FRESH", span = "is-12", onOpen }: { el?: string; span?: string; onOpen?: (s: string) => void }) {
  const Lf = useFile<CloudListings>("cloud_listings.json", (j) => Array.isArray(j.rows));
  const [v, setV] = useState<LView>("all"), [all, setAll] = useState(false);
  const rows = useMemo(() => arr<LRow>(Lf?.rows).filter((r) => v === "all" || r.liquid_today).slice().sort((a, b) => (a.sessions_since ?? 1e9) - (b.sessions_since ?? 1e9)), [Lf, v]);
  const shown = all ? rows.slice(0, 60) : rows.slice(0, 12), flagged = arr<LRow>(Lf?.rows).filter((r) => arr(r.listing_flags).length).length;
  const dmax = Math.max(10, ...shown.map((r) => Math.abs(r.pct_from_high ?? 0)));
  return (
    <Card el={el} span={span} title={Lf ? `Recent listings on ${dShort(Lf._meta?.session)}: ${Lf.count ?? arr(Lf.rows).length} first seen in the last ${Lf._meta?.window_sessions ?? 250} sessions; ${flagged} flagged` : "Recent listings"}
      sub={Lf ? <span title={Lf._meta?.what_this_is_not}>Newest first · bar = distance below the high since listing · flag = may not be a new listing</span> : undefined}
      side={Lf ? <span className="fz-tog dc-link" role="group" aria-label="Listings shown">{([["all", "all"], ["liquid", "liquid today"]] as [LView, string][]).map(([k, w]) => <button key={k} type="button" aria-pressed={v === k} data-view={k} className={v === k ? "is-on" : ""} onClick={() => { setV(k); setAll(false); }}>{w}</button>)}</span> : undefined}>
      {Lf === undefined ? <NotBuilt what="cloud_listings.json" loading /> : !Lf ? <NotBuilt what="cloud_listings.json" /> : <>
        <ol className="fz-lt" data-el={`${el}-ROWS`} data-view={v} data-n={rows.length}>
          <div className="fz-lr is-h" aria-hidden="true"><span>Stock</span><span>since listing</span><span>below its high</span><span>base</span><span>volume</span></div>
          {shown.map((r) => { const fl = arr<string>(r.listing_flags); return (
            <li key={r.sym} className="fz-lr" data-sym={r.sym} data-since={r.sessions_since ?? ""} data-from-high={r.pct_from_high ?? ""} data-depth={r.base_depth_pct ?? ""} data-base={r.base_sessions ?? ""} data-volx={r.vol_x_post_listing ?? ""} data-flags={fl.length}>
              <span className="fz-lr-n"><Sym s={r.sym ?? "?"} onOpen={onOpen} />{fl.length > 0 && <em className="fz-tag is-flag" data-share="label" data-el="IC-FRESH-FLAG" title={fl.join(" · ")}>first seen in the daily files</em>}</span>
              <span className="fz-lr-c" title={`first seen ${dShort(r.first_seen)}`}>{r.sessions_since ?? "–"} sessions</span>
              <span className="fz-lr-b"><span className="fz-bar is-dn"><i style={{ width: `${isNum(r.pct_from_high) ? (Math.abs(r.pct_from_high) / dmax) * 100 : 0}%` }} /></span><b>{sg(r.pct_from_high)}%</b></span>
              <span className="fz-lr-c" title="fall from the high to the lowest low after it · sessions since the high">{isNum(r.base_depth_pct) ? `${f1(r.base_depth_pct, 0)}% deep` : "–"} · {r.base_sessions ?? "–"}</span>
              <span className="fz-lr-c" title="volume today against its median since listing">{isNum(r.vol_x_post_listing) ? `${f1(r.vol_x_post_listing)}x` : "–"}</span>
            </li>); })}
        </ol>
        {rows.length > 12 && <p className="dc-legend"><span className="dc-link"><button type="button" onClick={() => setAll(!all)}>{all ? "show the newest 12" : `show ${Math.min(60, rows.length)} of ${rows.length}`}</button></span></p>}
      </>}
    </Card>);
}

/* ================= per-stock axes: compact chips (rows, watch cards) and the workbench panel ================= */
const L4WORD = (s: string | null | undefined) => { const m = /\b(leading|middle|lagging)$/.exec(s ?? ""); return m ? m[1]! : null; };
const BASEW: Record<string, string> = { UP_BASE: "up-base", DOWN_BASE: "down-base" };
const GW: Record<string, string> = { compressed: "moves compressed", normal: "moves normal", expanded: "moves expanded" };
export interface AxisChip { axis: string; word: string; text: string; title: string; viz?: ReactNode }
/** the chips for one stock, in a fixed order; a missing part gives no chip. t = the stock's tool readings (tool_signals_daily.json) */
export function axisChips(r: AxRow | undefined, t?: ToolRow, mkt?: ToolMarket): AxisChip[] {
  const tc = toolChips(t, mkt);
  if (!r) return tc;
  const out: AxisChip[] = [], rv = r.rs_velocity, st = r.stop_trust, g = r.garch, b = r.base, dv = r.dvwap120, L4 = L4WORD(r.backdrop?.layers?.L4), grp = r.backdrop?.group;
  if (rv?.word) out.push({ axis: "rs", word: rv.word, text: `strength ${rv.word}`, title: `Strength rank ${f1(rv.now, 0)} of 100 now, ${f1(rv.then, 0)} 20 sessions ago (${sg(rv.rs_change_20d)} points)` });
  if (b?.label && BASEW[b.label]) out.push({ axis: "base", word: b.label, text: BASEW[b.label]!, title: b.label === "UP_BASE" ? "This weekly base is higher than the last one." : `This weekly base is lower than the last one${b.detail ? ` (${b.detail.toLowerCase().replace(/_/g, " ")})` : ""}.` });
  if (g?.status === "ok" && g.word) out.push({ axis: "vol", word: g.word, text: GW[g.word] ?? g.word, title: `Expected daily move ${f1(g.sigma_pct, 2)}%, higher than ${f1(g.pctile_own_250, 0)} of its last 100 days` });
  if (st?.word && isNum(st.hit_within_3_pct)) out.push({ axis: "stop", word: st.word, text: `tight stop ${st.word === "coin-flip" ? "a coin-flip" : st.word}: ${Math.round(st.hit_within_3_pct)} of 100 hit within 3 sessions`, title: `A tight stop was hit ${st.hits ?? "?"} of ${st.entries ?? "?"} times within 3 sessions; a typical liquid stock ${f1(st.liquid_median_pct, 0)} of 100. Day-to-day noise against a tight stop, nothing tested.` });
  if (isNum(dv?.close_vs_pct)) out.push({ axis: "cost", word: String(dv!.close_vs_pct), text: `${f1(Math.abs(dv!.close_vs_pct!))}% ${dv!.close_vs_pct! >= 0 ? "above" : "below"} delivery cost`, title: `Delivered shares of the last 120 sessions cost about ₹${px2(dv!.value)} on average; tonight's close is ${sg(dv!.close_vs_normal_days)} normal days from it` });
  if (L4) out.push({ axis: "group", word: L4, text: `group ${L4}`, title: grp?.name ? `${grp.name}: ${grp.rank ?? "?"} of ${grp.of ?? "?"} groups tonight` : "own group" });
  return [...out, ...tc];
}
/* a row holds at most six chips (16 Nov 2026 decision): visible = strength direction, weekly base, stop word, group state, pace against the
   market, activity surge (only when on); the volatility word and the delivery-cost distance move to the row's hover / expand */
export const ROW_AXES = ["rs", "base", "stop", "group", "mswing", "reactor"] as const;
export function rowChips(cs: AxisChip[]): { shown: AxisChip[]; hidden: AxisChip[] } {
  const shown = ROW_AXES.flatMap((a) => cs.filter((c) => c.axis === a)).slice(0, 6);
  return { shown, hidden: cs.filter((c) => !shown.includes(c)) };
}

/* ================= tool readings (tool_signals_daily.json: Mswing, MBI-EM, Reactor; described, not tested as an edge) ================= */
export interface ToolRow { mswing?: number | null; mswing_line?: number | null; vs_market?: number | null; vs_market_chg20?: number | null; reactor?: number | null; reactor_surge?: boolean | null; reactor_dir?: string | null; reactor_surges_40?: unknown }
export interface ToolMarket {
  session?: string; market_mswing?: number | null; market_mswing_chg20?: number | null; market_mswing_line?: number | null;
  mbi?: { state?: string | null; score?: number | null; warning_day?: boolean | null; universe_n?: number; components?: Record<string, { colour?: string; value?: number | null } | undefined>; not_scored?: Record<string, string> };
  mbi_history?: unknown[];
}
export interface ToolSignals { _meta?: { session?: string; definitions?: Record<string, string>; what_this_is_not?: string; study?: string }; market?: ToolMarket; stocks?: Record<string, ToolRow | undefined> }
export function useToolSignals() { return useFile<ToolSignals>("tool_signals_daily.json", (j) => !!j && typeof j === "object" && (!!j.market || !!j.stocks)); }
export const REACTOR_SURGE = 5;
const DIRW: Record<string, string> = { A: "accumulation", D: "distribution" };
/** pace against the market (Mswing minus market Mswing) and, on a surge day, the activity surge */
export function toolChips(t: ToolRow | undefined, mkt?: ToolMarket): AxisChip[] {
  if (!t) return [];
  const out: AxisChip[] = [], vm = t.vs_market, ch = t.vs_market_chg20;
  if (isNum(vm)) {
    const w = vm > 0 ? "faster" : vm < 0 ? "slower" : "same";
    const arrow = isNum(ch) ? (ch > 0 ? "▲" : ch < 0 ? "▼" : "") : "";
    out.push({ axis: "mswing", word: w, text: `${w === "same" ? "same pace as" : `moves ${w} than`} the market${arrow ? ` ${arrow}` : ""}`,
      title: `Mswing (the 20-session move per session plus the 50-session move per session): this stock ${sg(t.mswing, 2)}, the market ${sg(mkt?.market_mswing, 2)}; gap ${sg(vm, 2)}${isNum(ch) ? `, ${ch > 0 ? "up" : ch < 0 ? "down" : "unchanged"} ${f1(Math.abs(ch), 2)} over 20 sessions (${arrow || "="})` : ""}. A description; nothing tested.`,
      viz: <PaceMini s={t.mswing} m={mkt?.market_mswing} /> });
  }
  if (t.reactor_surge && isNum(t.reactor)) {
    const d = DIRW[t.reactor_dir ?? ""] ?? null;
    out.push({ axis: "reactor", word: t.reactor_dir ?? "surge", text: `activity surge ${f1(t.reactor)}${d ? ` · ${d}` : ""}`,
      title: `Reactor Scale ${f1(t.reactor)} today (a usual day is about 3.2; ${REACTOR_SURGE} or more is a surge): trade size and delivery share against its last 20 regular sessions. ${d ? `${cap1(d)} = closed ${t.reactor_dir === "A" ? "above" : "at or below"} the day's average price; it says how the day closed, not who traded.` : ""} A description; nothing tested.`,
      viz: <ReactorMini v={t.reactor} /> });
  }
  return out;
}
/** two small bars on one signed scale: the stock's Mswing (ink) and the market's (grey) */
function PaceMini({ s, m }: { s: N; m: N }) {
  const max = Math.max(0.5, Math.abs(isNum(s) ? s : 0), Math.abs(isNum(m) ? m : 0));
  return <span className="fz-pace" aria-hidden="true"><i className="is-s" style={isNum(s) ? dvStyle(s, max) : undefined} /><i className="is-m" style={isNum(m) ? dvStyle(m, max) : undefined} /></span>;
}
const RMAX = 15;
function ReactorMini({ v }: { v: N }) {
  return <span className="fz-rmini" aria-hidden="true"><i style={{ width: `${isNum(v) ? (clamp(v, 0, RMAX) / RMAX) * 100 : 0}%` }} /><em style={{ left: `${(REACTOR_SURGE / RMAX) * 100}%` }} /></span>;
}
/** a stock's chips. mode "row" (COMMAND rows, SETUPS cards, watch cards): six fixed slots in ROW_AXES order (an empty slot keeps the
 *  place, so on COMMAND's table each meaning sits in the same column on every row), the rest in the hover and as hidden chips; a stock
 *  outside stock_axes.json says so once, muted. mode "more": only the chips a row hides (for the row's expanded view) */
export function AxisChips({ sym, el = "AX-CHIPS", mode = "row" }: { sym: string; el?: string; mode?: "row" | "more" }) {
  const A = useAxes(), T = useToolSignals(), r = A?.rows?.[sym], t = T?.stocks?.[sym];
  const outside = !!A && !!A.rows && !r;
  if (!r && !t && !outside) return null;
  const { shown, hidden } = rowChips(axisChips(r, t, T?.market));
  if (mode === "more") return hidden.length ? <p className="fz-ax is-more" data-el={el} data-ax-sym={sym}>{hidden.map((c) => <Chip key={c.axis} c={c} />)}</p> : null;
  const sent = r?.backdrop?.sentence ?? "";
  return (
    <p className="fz-ax is-slots" data-el={el} data-ax-sym={sym} data-session={A?._meta?.session ?? ""} data-tool-session={T?._meta?.session ?? ""} data-visible={shown.length} data-outside={outside ? 1 : undefined}
      title={`${sent}${hidden.length ? `${sent ? "\n" : ""}Also: ${hidden.map((c) => c.text).join(" · ")}` : ""}`}>
      {outside && <span className="fz-axc is-out" data-el="AX-OUTSIDE" data-share="label" title={`${sym} is not in stock_axes.json tonight (liquid stocks only: 20-session median turnover ₹5 crore or more, funds removed), so it has no strength, base, stop or group reading.`}>not in tonight’s liquid list</span>}
      {ROW_AXES.map((a) => { if (outside && a !== "mswing" && a !== "reactor") return null; const c = shown.find((x) => x.axis === a); return c ? <Chip key={a} c={c} /> : <span key={a} className="fz-axs" data-axis={a} data-empty="1" aria-hidden="true" />; })}
      {hidden.map((c) => <Chip key={c.axis} c={c} hidden />)}
    </p>);
}
function Chip({ c, hidden }: { c: AxisChip; hidden?: boolean }) {
  return <span className={`fz-axc${c.viz ? " has-viz" : ""}`} data-share="label" data-axis={c.axis} data-word={c.word} title={c.title} hidden={hidden} data-hidden={hidden ? 1 : undefined}>{c.viz}<span className="fz-axt">{c.text}</span></span>;
}
const BIND: Record<string, string> = { risk: "the risk a trade", notional_25pct: "25% of the account", volume_5pct: "5% of a day’s volume" };
/** the three sizing profiles side by side (stock_axes.json rows[].sizing; spec names ULTRA_HIGH, STANDARD_1PCT, SHADOW_0_5PCT): the Stock
 *  workbench panel and COMMAND's stock drawer use this one component */
export function SizingTable({ sym, el }: { sym: string; el: string }) {
  const A = useAxes(), r = A?.rows?.[sym], P = A?.sizing_profiles ?? {};
  const capital = Number((/on Rs ([\d,]+)/.exec(A?._meta?.rules?.SIZING_v1 ?? "")?.[1] ?? "").replace(/,/g, "")) || null;
  const names = Object.keys(r?.sizing?.profiles ?? P);
  if (A === undefined) return <div className="fz-size" data-el={el}><NotBuilt what="stock_axes.json" loading /></div>;
  if (!A || !r) return <div className="fz-size" data-el={el}><p className="dc-empty" data-missing="row">{!A ? "Not built yet (stock_axes.json)." : `${sym} is not in stock_axes.json (liquid stocks only, funds removed), so no size.`}</p></div>;
  return (
        <div className="fz-size" data-el={el} data-sym={sym}>
          <p className="fz-grid-h">Size by profile{capital ? ` on ₹${inr(capital)}` : ""}{isNum(r.sizing?.entry) && isNum(r.sizing?.stop) ? <> · plan entry ₹{px2(r.sizing.entry)}, stop ₹{px2(r.sizing.stop)}</> : " · no plan tonight"}</p>
          {r.sizing?.profiles ? <table className="fz-sz"><thead><tr><th />{names.map((n) => <th key={n} className={P[n]?.role?.startsWith("owner") ? "is-own" : ""} title={`${P[n]?.role ?? ""}${P[n]?.alias_of ? ` · config/risk.json ${P[n]!.alias_of}` : ""}${P[n]?.spec_vs_config ? ` · ${P[n]!.spec_vs_config}` : ""}`}>{n}<i>{isNum(P[n]?.risk_per_trade_pct) ? `${P[n]!.risk_per_trade_pct}% a trade` : ""}</i></th>)}</tr></thead>
            <tbody>
              <tr><th>shares</th>{names.map((n) => <td key={n} data-profile={n} data-k="shares">{inr(r.sizing!.profiles![n]?.[0])}</td>)}</tr>
              <tr><th>rupees</th>{names.map((n) => <td key={n} data-profile={n} data-k="rupees">₹{inr(r.sizing!.profiles![n]?.[1])}</td>)}</tr>
              <tr><th>cap that binds</th>{names.map((n) => <td key={n} data-profile={n} data-k="binding" data-v={r.sizing!.profiles![n]?.[3] ?? ""}>{BIND[r.sizing!.profiles![n]?.[3] ?? ""] ?? r.sizing!.profiles![n]?.[3] ?? "–"}</td>)}</tr>
            </tbody></table> : <p className="dc-empty" data-missing="1">No plan tonight, so no size.</p>}
        </div>
  );
}
/** the stock workbench panel: one strip per axis with the stock's position marked, and the three sizing profiles side by side */
export function AxesPanel({ sym }: { sym: string }) {
  const A = useAxes(), r = A?.rows?.[sym], T = useToolSignals(), t = T?.stocks?.[sym], mk = T?.market;
  const pm = Math.max(0.5, ...[t?.mswing, mk?.market_mswing].filter(isNum).map(Math.abs));
  const strips: { k: string; label: string; v: N; ref?: N; lo: number; hi: number; say: string; refSay?: string }[] = r ? [
    { k: "rs", label: "Strength rank", v: r.rs_velocity?.now, ref: r.rs_velocity?.then, lo: 0, hi: 100, say: r.rs_velocity?.word ? `${r.rs_velocity.word}, ${sg(r.rs_velocity.rs_change_20d, 0)} in 20 sessions` : isNum(r.rs_velocity?.now) ? `${f1(r.rs_velocity!.now, 0)} of 100; no reading 20 sessions ago` : "not read", refSay: "20 sessions ago" },
    { k: "stop", label: "Tight stop hit within 3 sessions", v: r.stop_trust?.hit_within_3_pct, ref: r.stop_trust?.liquid_median_pct, lo: 0, hi: 100, say: r.stop_trust?.word ? `${r.stop_trust.word}: ${r.stop_trust.hits ?? "?"} of ${r.stop_trust.entries ?? "?"} times` : "not read", refSay: "typical liquid stock" },
    { k: "vol", label: "Daily moves against its own year", v: r.garch?.status === "ok" ? r.garch.pctile_own_250 : null, lo: 0, hi: 100, say: r.garch?.status === "ok" ? `${r.garch.word}, expected move ${f1(r.garch.sigma_pct, 2)}%` : "not enough history yet" },
    { k: "cost", label: "Close against delivery cost (120 sessions)", v: r.dvwap120?.close_vs_pct, ref: 0, lo: -20, hi: 20, say: isNum(r.dvwap120?.close_vs_pct) ? `${sg(r.dvwap120!.close_vs_pct)}% from ₹${px2(r.dvwap120!.value)}` : "not read", refSay: "the cost" },
    { k: "group", label: `Own group${r.backdrop?.group?.name ? `: ${r.backdrop.group.name}` : ""}`, v: isNum(r.backdrop?.group?.rank) && isNum(r.backdrop?.group?.of) && r.backdrop!.group!.of! > 1 ? 100 - ((r.backdrop!.group!.rank! - 1) / (r.backdrop!.group!.of! - 1)) * 100 : null, lo: 0, hi: 100, say: r.backdrop?.group?.rank ? `${L4WORD(r.backdrop.layers?.L4) ?? "rank"}, ${r.backdrop.group.rank} of ${r.backdrop.group.of}` : "not ranked" },
    /* tool readings (tool_signals_daily.json, 16 Nov): pace against the market, activity (surge line at 5) */
    { k: "mswing", label: "Pace (Mswing) against the market", v: t?.mswing, ref: mk?.market_mswing, lo: -pm, hi: pm, say: isNum(t?.vs_market) ? `${t!.vs_market! > 0 ? "faster" : t!.vs_market! < 0 ? "slower" : "same pace"}: ${sg(t?.mswing, 2)} vs the market ${sg(mk?.market_mswing, 2)}${isNum(t?.vs_market_chg20) ? `; gap ${t!.vs_market_chg20! > 0 ? "▲" : t!.vs_market_chg20! < 0 ? "▼" : "="} ${f1(Math.abs(t!.vs_market_chg20!), 2)} in 20 sessions` : ""}` : "not in tool_signals_daily.json", refSay: "the market" },
    { k: "reactor", label: "Activity today (Reactor Scale)", v: t?.reactor, ref: REACTOR_SURGE, lo: 0, hi: RMAX, say: isNum(t?.reactor) ? `${f1(t!.reactor)}${t?.reactor_surge ? ` · surge${DIRW[t.reactor_dir ?? ""] ? `, ${DIRW[t.reactor_dir ?? ""]}` : ""}` : ", no surge"} (surge at ${REACTOR_SURGE})` : "no score today", refSay: `surge line at ${REACTOR_SURGE}` },
  ] : [];
  const pos = (s: { v: N; lo: number; hi: number }, v: N) => (isNum(v) ? `${((clamp(v, s.lo, s.hi) - s.lo) / (s.hi - s.lo)) * 100}%` : null);
  return (
    <Card el="ST-AXES" title={r ? `${sym} tonight, described on eight axes` : `${sym}: axes`} sub={r ? <span title={r.backdrop?.sentence}>{r.backdrop?.sentence ?? "Descriptive readings; nothing here is tested"}</span> : undefined}>
      {A === undefined ? <NotBuilt what="stock_axes.json" loading /> : !A ? <NotBuilt what="stock_axes.json" /> : !r ? <p className="dc-empty" data-missing="row">{sym} is not in stock_axes.json (liquid stocks only, funds removed).</p> : <div className="fz-axp" data-sym={sym}>
        <div className="fz-strips">
          {strips.map((s) => { const p = pos(s, s.v), q = pos(s, s.ref); return (
            <div key={s.k} className="fz-strip" data-axis={s.k} data-v={s.v ?? ""} data-ref={s.ref ?? ""}>
              <span className="fz-strip-l">{s.label}</span>
              <span className="fz-strip-t">{q && <i className="fz-strip-r" style={{ left: q }} title={s.refSay} />}{p ? <b style={{ left: p }} /> : null}</span>
              <span className="fz-strip-s">{s.say}</span>
            </div>); })}
          <div className="fz-strip" data-axis="base" data-v={r.base?.label ?? ""}><span className="fz-strip-l">Weekly base</span><span className="fz-strip-w">{r.base?.label ? BASEW[r.base.label] ?? r.base.label : "no current and previous weekly base"}</span><span className="fz-strip-s">{r.base?.label ? (r.base.label === "UP_BASE" ? "higher than the last one" : "lower than the last one") : ""}</span></div>
        </div>
        <SizingTable sym={sym} el="ST-SIZING" />
      </div>}
    </Card>);
}

/** Tonight's read: one short line under the market block (the page's first screen holds a 245-word budget); the full sentence on hover */
export function RunLine(): ReactNode {
  const A = useAxes(), c = A?.market?.current_run, s = runSentence(A?.market);
  if (!s || !isNum(c?.median_past_run)) return null;
  return <p className="fz-runline" data-el="RD-RUNLINE" data-session={A?.market?.session ?? ""} data-median={c!.median_past_run} title={`${s} ${A?.market?.sentence ?? ""}`.trim()}>Usually lasts {c!.median_past_run} sessions.</p>;
}

/* the backdrop sentence (stock_axes.json rows[].backdrop.sentence) has three parts: "Market <state> (<n> sessions)" (the same on every row:
   page-level, said once in the card's sub-line by MarketBackdrop), "its group <name> <word> (<rank> of <of>, <x>% in 20 sessions)" (this
   stock's own 13 Nov reading: the row face) and "Older readings (<date>): ..." (the row's expand). */
export function splitBackdrop(s: string | null | undefined): { market: string | null; group: string | null; older: string | null } {
  if (!s) return { market: null, group: null, older: null };
  const m = /^(.*?)(?:\.?\s*(Older readings \(.*))?$/.exec(s.trim());
  const head = (m?.[1] ?? s).replace(/\.$/, ""), older = m?.[2] ?? null, parts = head.split("; ");
  const g = parts.find((x) => x.startsWith("its group ")) ?? null, mk = parts.find((x) => x.startsWith("Market ")) ?? null;
  return { market: mk, group: g, older };
}
const ORD = (n: number) => { const t = n % 100, u = n % 10; return `${n}${t >= 11 && t <= 13 ? "th" : u === 1 ? "st" : u === 2 ? "nd" : u === 3 ? "rd" : "th"}`; };
/** the row face: "Group Cables - Electricals lagging: 91st of 97, −9.3% in 20 sessions", at most FACE_MAX characters (the name is cut) */
export const FACE_MAX = 90;
export function groupFace(g: string | null): string | null {
  if (!g) return null;
  const m = /^its group (.+) (leading|lagging|middle) \((\d+) of (\d+), ([-+]?[\d.]+)% in 20 sessions\)$/.exec(g);
  if (!m) return g.length > FACE_MAX ? `${g.slice(0, FACE_MAX - 1)}…` : g;
  const v = Number(m[5]), tail = ` ${m[2]}: ${ORD(Number(m[3]))} of ${m[4]}, ${v < 0 ? MINUS : v > 0 ? "+" : ""}${Math.abs(v).toFixed(1)}% in 20 sessions`;
  let name = m[1]!; const room = FACE_MAX - "Group ".length - tail.length;
  if (name.length > room) name = `${name.slice(0, Math.max(8, room - 1)).trimEnd()}…`;
  return `Group ${name}${tail}`;
}
/** the stock's backdrop. line: the row face = its group part only (13 Nov); a click (or the row's expand: full) adds the market and the
 *  older readings. Without line: the whole sentence (stock workbench). */
export function AxisBackdrop({ sym, el = "AX-BACKDROP", line, full }: { sym: string; el?: string; line?: boolean; full?: boolean }) {
  const A = useAxes(), s = A?.rows?.[sym]?.backdrop?.sentence;
  const [open, setOpen] = useState(false);
  if (!s) return null;
  if (!line) return <p className="fz-axb" data-el={el} data-ax-sym={sym}>{s} <span className="fz-axd">{dShort(A?._meta?.session)}</span></p>;
  const o = !!full || !!open, P = splitBackdrop(s), face = groupFace(P.group);
  return <p className={`fz-axb is-line${o ? " is-full" : ""}`} data-el={el} data-ax-sym={sym} data-full={o ? 1 : 0} data-face={face ?? ""} title={s} role="button" tabIndex={0} aria-expanded={o}
    onClick={(e) => { e.stopPropagation(); setOpen(!open); }} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setOpen(!open); } }}>
    {o ? <span className="fz-axb-t">{s}</span> : <><span className="fz-axb-t" data-share="label">{face ?? "No group reading tonight"}</span>{P.older && <span className="fz-axb-more" data-share="label" aria-hidden="true"> · older readings ▸</span>}</>}</p>;
}
/** the market part of every backdrop sentence, said once in a card's sub-line (stock_axes.json market.current_run) */
export function MarketBackdrop({ el = "AX-MARKET" }: { el?: string }) {
  const A = useAxes(), c = A?.market?.current_run, st = c?.state ?? A?.market?.state;
  if (!st) return null;
  return <span data-el={el} data-state={st} data-sessions={c?.sessions ?? ""} title="The market part of each stock's backdrop line (stock_axes.json market.current_run); the same for every row, so it is said once here">backdrop {dShort(A?.market?.session ?? A?._meta?.session)}: market {st}{isNum(c?.sessions) ? ` (${c!.sessions} sessions)` : ""}</span>;
}

/** the page head's sub-line on a page with a fresh section: the newest fact, dated (15 Nov 2026, coordinator gate) */
export function FreshLead({ kind, el, level }: { kind: "market" | "today" | "groups" | "buyers" | "listings"; el: string; level?: GLev }) {
  const M = useFile<CloudMarket>(kind === "market" ? "cloud_market.json" : "", (j) => !!j.today);
  const V = useFile<CloudMovers>(kind === "today" ? "cloud_movers.json" : "", (j) => !!j.counts);
  const G = useFile<CloudGroups>(kind === "groups" ? "cloud_groups.json" : "", (j) => !!j.levels);
  const B = useFile<CloudBuyers>(kind === "buyers" ? "cloud_buyers.json" : "", (j) => Array.isArray(j.rows));
  const L = useFile<CloudListings>(kind === "listings" ? "cloud_listings.json" : "", (j) => Array.isArray(j.rows));
  let text: string | null = null, sess: string | undefined;
  if (kind === "market" && M?.today) { const t = M.today; sess = t.date; text = `${cap1(t.state ?? "not scored")} on ${dShort(t.date)}: ${f1(t.breadth_50d_pct)}% of liquid stocks above their 50-day average, ${t.run?.sessions ?? "?"} sessions in a row`; }
  if (kind === "today" && V?.counts) { const c = V.counts; sess = V._meta?.session; text = `${dShort(sess)}: ${c.explosive ?? 0} explosive days, ${c.volume ?? 0} stocks on 2x volume; ${c.gainers ?? 0} rose, ${c.losers ?? 0} fell`; }
  if (kind === "groups" && G?.levels) { const lv = level ?? "sector", R = arr<GRow>(G.levels[lv]?.rows).filter((r) => isNum(r.rank)).sort((a, b) => a.rank! - b.rank!), w = ({ sector: "sector", industry: "industry", sub_industry: "sub-industry", theme: "theme" } as Record<GLev, string>)[lv]; sess = G._meta?.session;
    if (R.length) text = `${dShort(sess)}: ${R[0]!.name} the strongest ${w} over 20 sessions (${sg(R[0]!.ret_20d_pct)}%), ${R[R.length - 1]!.name} the weakest (${sg(R[R.length - 1]!.ret_20d_pct)}%)`; }
  if (kind === "buyers" && B) { sess = B._meta?.session; text = `${dShort(sess)}: ${arr(B.rows).length} stocks show a buying footprint in the daily file; ${B.counts?.tape_presence_2of3 ?? 0} show 2 of 3 tape parts`; }
  if (kind === "listings" && L) { sess = L._meta?.session; text = `${dShort(sess)}: ${L.count ?? arr(L.rows).length} stocks first seen in the daily files over the last ${L._meta?.window_sessions ?? 250} sessions; ${arr<LRow>(L.rows).filter((r) => (r.sessions_since ?? 99) < 10).length} in the last 10`; }
  return <p className="cl-hero fz-lead" data-el={el} data-session={sess ?? ""}>{text ?? "Latest prices loading…"}</p>;
}

/* ================= MARKET: breadth model (MBI-EM) on <date> (tool_signals_daily.json market.mbi) ================= */
type ZC = "green" | "white" | "red" | "orange";
/** a colour zone; gt = the lower edge itself belongs to the zone below (market.py tests "> edge" there) */
interface Zone { lo: number; hi: number; c: ZC; gt?: boolean }
/* fable: the colour zones are the manual's (web/tools/teachers/market.py, UM-069/071/072/073/075), copied here because the daily file
   carries each reading's colour but not the zone edges; tools/ux_overhaul/verify_fresh_clean.cjs checks that every marker sits in a
   zone of the colour the file gives. Builder follow-up: write the zones into tool_signals_daily.json _meta.
   Labels in plain reading order (16 Nov audit): ratio readings say "for every 100 ... below / down, N are above / up". */
export const MBI_PARTS: { k: string; pre: string; post: string; label: string; unit: "ratio" | "pct"; max: number; zones: Zone[] }[] = [
  { k: "R20", pre: "For every 100 stocks below their 20-day average,", post: "are above it", label: "above their 20-day average, per 100 below it", unit: "ratio", max: 400, zones: [{ lo: 0, hi: 50, c: "red" }, { lo: 50, hi: 75, c: "white" }, { lo: 75, hi: 400, c: "green", gt: true }] },
  { k: "R50", pre: "For every 100 stocks below their 50-day average,", post: "are above it", label: "above their 50-day average, per 100 below it", unit: "ratio", max: 400, zones: [{ lo: 0, hi: 60, c: "red" }, { lo: 60, hi: 85, c: "white" }, { lo: 85, hi: 400, c: "green", gt: true }] },
  { k: "4.5R", pre: "For every 100 stocks down 4.5% or more today,", post: "are up 4.5% or more", label: "up 4.5% or more today, per 100 down 4.5% or more", unit: "ratio", max: 600, zones: [{ lo: 0, hi: 50, c: "red" }, { lo: 50, hi: 200, c: "white" }, { lo: 200, hi: 400, c: "green" }, { lo: 400, hi: 600, c: "orange", gt: true }] },
  { k: "pct_above_10ema", pre: "", post: "of stocks are above their 10-day average", label: "above their 10-day average", unit: "pct", max: 100, zones: [{ lo: 0, hi: 10, c: "orange" }, { lo: 10, hi: 15, c: "green" }, { lo: 15, hi: 100, c: "white" }] },
  { k: "pct_above_20ema", pre: "", post: "of stocks are above their 20-day average", label: "above their 20-day average", unit: "pct", max: 100, zones: [{ lo: 0, hi: 15, c: "orange" }, { lo: 15, hi: 20, c: "green" }, { lo: 20, hi: 100, c: "white" }] },
  { k: "pct_above_50ema", pre: "", post: "of stocks are above their 50-day average", label: "above their 50-day average", unit: "pct", max: 100, zones: [{ lo: 0, hi: 20, c: "orange" }, { lo: 20, hi: 25, c: "green" }, { lo: 25, hi: 100, c: "white" }] },
  { k: "pct_above_200ema", pre: "", post: "of stocks are above their 200-day average", label: "above their 200-day average", unit: "pct", max: 100, zones: [{ lo: 0, hi: 20, c: "orange" }, { lo: 20, hi: 25, c: "green" }, { lo: 25, hi: 100, c: "white" }] },
];
const ZW: Record<ZC, string> = { green: "green zone, counts +1", orange: "orange zone (oversold), counts +1", red: "red zone, counts −1", white: "white zone, counts 0" };
const ZPT: Record<string, string> = { green: "+1", orange: "+1", red: "−1", white: "0" };
/** what each zone means, in plain words (the manual's colour name stays in the hover) */
const ZMEAN: [ZC, string, string][] = [["green", "adds a point", "the manual's green zone: +1"], ["orange", "oversold: also adds a point", "the manual's orange zone (oversold): +1"], ["red", "takes a point away", "the manual's red zone: −1"], ["white", "neutral, no point", "the manual's white zone: 0"]];
const STW: Record<string, string> = { GREEN: "green", NEUTRAL: "neutral", RED: "red" };
/** the zone colour at a value (edges as in market.py: the upper zone owns its lower edge, except a gt zone, which starts just above it) */
export const zoneAt = (zones: Zone[], v: number): ZC | null => { for (let i = zones.length - 1; i >= 0; i--) { const z = zones[i]!; if ((z.gt ? v > z.lo : v >= z.lo) || i === 0) return z.c; } return null; };
type HRow = [string, string | null, number | null, boolean | null];
const hist = (h: unknown): HRow[] => arr<unknown>(h).filter((x): x is unknown[] => Array.isArray(x) && typeof x[0] === "string").map((x) => [x[0] as string, typeof x[1] === "string" ? x[1] : null, isNum(x[2]) ? x[2] : null, typeof x[3] === "boolean" ? x[3] : null]);
export function MbiCard({ el = "MC-MBI", span = "is-7" }: { el?: string; span?: string }) {
  const T = useToolSignals(), CM = useCloudMarket();
  const [h, setH] = useState<number | null>(null);
  const mb = T?.market?.mbi, sess = T?.market?.session ?? T?._meta?.session, st = mb?.state ?? null, w = st ? STW[st] ?? st.toLowerCase() : null;
  const H = hist(T?.market?.mbi_history);
  /* the strip shares the breadth chart's time axis (cloud_market.json history.date): a session sits at the same x on both cards */
  const bd = arr<string>(CM?.history?.date), axis = bd.length > 1 ? bd : H.map((x) => x[0]);
  const ix = new Map(axis.map((d, i) => [d, i])), n = axis.length, W = 1000, X = (i: number) => (n > 1 ? (i / (n - 1)) * W : W / 2), cw = n > 1 ? W / (n - 1) : W;
  const changes = H.reduce((a, x, i) => a + (i > 0 && x[1] !== H[i - 1]![1] ? 1 : 0), 0);
  const hr = h != null ? H[h] : H[H.length - 1];
  const sc = mb?.score;
  /* the study's state-change counts, only when the daily file carries them (_meta.state_changes.study, written by
     build_tool_signals_daily.py from design/data/tool_signals.json), never a UI constant; without them the sentence is left out */
  const md = (T?._meta as { state_changes?: { study?: { evenings?: unknown; mbi_changes?: unknown; breadth_changes?: unknown } } } | undefined)?.state_changes?.study;
  const mc = md && isNum(md.evenings) && isNum(md.mbi_changes) && isNum(md.breadth_changes) ? { evenings: md.evenings, mbi_changes: md.mbi_changes, breadth_changes: md.breadth_changes } : null;
  return (
    <Card el={el} span={span} title={T ? `Breadth model (MBI-EM) on ${dShort(sess)}: ${w ?? "not scored"}${isNum(sc) ? `, score ${sg(sc, 0)}` : ""}` : "Breadth model (MBI-EM)"}
      sub={T ? <span title={`${T._meta?.definitions?.mbi_state ?? ""} ${T._meta?.what_this_is_not ?? ""}`.trim()}>Seven breadth readings of {mb?.universe_n ?? "?"} liquid stocks, each in the manual’s colour zones · a description; nothing here is tested</span> : undefined}>
      {T === undefined ? <NotBuilt what="tool_signals_daily.json" loading /> : !T || !mb ? <NotBuilt what="tool_signals_daily.json market.mbi" /> : <>
        <div className="fz-mbi-h" data-el="MC-MBI-HEAD" data-state={st ?? ""} data-score={sc ?? ""} data-warning={mb.warning_day ? 1 : 0}>
          <b className={`fz-mbi-w is-${(st ?? "none").toLowerCase()}`} data-el="MC-MBI-STATE">{w ? cap1(w) : "Not scored"}</b>
          <span className="fz-mbi-sc" title="Score = green or orange +1, red −1, white 0, over the seven readings; +3 or more = green, −3 or less = red, otherwise neutral (manual UM-079)">
            <span className="fz-mbi-st">{[-7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7].map((k) => <i key={k} className={`${k <= -3 ? "is-red" : k >= 3 ? "is-green" : ""}${isNum(sc) && k === sc ? " is-on" : ""}`} />)}</span>
            <em>score {isNum(sc) ? sg(sc, 0) : "–"} of ±7 · green at +3, red at −3</em></span>
          <span className={`fz-mbi-warn${mb.warning_day ? " is-on" : ""}`} data-el="MC-MBI-WARN" title="Warning day: three or more red readings while the state is not red (manual UM-080)">{mb.warning_day ? "Warning day: 3 or more red readings" : "No warning day"}</span>
        </div>
        <div className="fz-mg-list" data-el="MC-MBI-PARTS">
          {MBI_PARTS.map((p) => { const c = mb.components?.[p.k], v = c?.value, colour = c?.colour ?? null, zat = isNum(v) ? zoneAt(p.zones, v) : null; return (
            <div key={p.k} className="fz-mg" data-k={p.k} data-v={v ?? ""} data-colour={colour ?? ""} data-zone={zat ?? ""} title={`${p.k}: ${isNum(v) ? f1(v, 2) : "not computed"}${colour ? ` · ${ZW[colour as ZC] ?? colour}` : ""} · zones: ${p.zones.map((z) => `${z.c} ${z.lo}–${z.hi}`).join(", ")}`}>
              <span className="fz-mg-l">{p.unit === "pct" ? <><b>{isNum(v) ? `${f1(v, 0)}%` : "–"}</b> <span data-share="label">{p.post}</span></> : <><span data-share="label">{p.pre}</span> <b>{isNum(v) ? f1(v, 0) : "–"}</b> <span data-share="label">{p.post}</span></>}</span>
              <span className="fz-mg-t">{p.zones.map((z) => <i key={z.lo} className={`is-${z.c}`} data-zone-c={z.c} style={{ left: `${(z.lo / p.max) * 100}%`, width: `${((z.hi - z.lo) / p.max) * 100}%` }} />)}
                {isNum(v) && <b className={`is-${colour ?? "white"}`} style={{ left: `${(clamp(v, 0, p.max) / p.max) * 100}%` }} />}</span>
              <span className={`fz-mg-p is-${colour ?? "white"}`}>{colour ? ZPT[colour] ?? "0" : "–"}</span>
            </div>); })}
          <p className="fz-sub2 fz-mg-key" data-el="MC-MBI-KEY">{ZMEAN.map(([c, w, t]) => <span key={c} data-zone-c={c} title={t}><i className={`fz-mg-sw is-${c}`} />{w}</span>)}<span title="Black bar: today's reading">bar = today</span></p>
        </div>
        <div className="fz-bl-box fz-mbi-strip" data-el="MC-MBI-STRIP" data-n={H.length} data-first-date={H[0]?.[0] ?? ""} data-last-date={H[H.length - 1]?.[0] ?? ""} data-changes={changes}
          onPointerMove={(e) => { const r = e.currentTarget.getBoundingClientRect(); const i = clamp(Math.round(((e.clientX - r.left) / r.width) * (n - 1)), 0, n - 1); const k = H.findIndex((x) => ix.get(x[0]) === i); setH(k >= 0 ? k : null); }} onPointerLeave={() => setH(null)}>
          <svg viewBox={`0 0 ${W} 22`} preserveAspectRatio="none" width="100%" height="22" role="img" aria-label={`Breadth model state, ${H.length} sessions; ${changes} changes of state`}>
            {H.map(([d, s2, , wd]) => { const i = ix.get(d); if (i == null) return null; return <g key={d}><rect x={X(i) - cw / 2} width={cw + 0.4} y="6" height="16" className={`fz-mbi-c is-${(s2 ?? "none").toLowerCase()}`} data-d={d} data-s={s2 ?? ""} />{wd && <rect x={X(i) - cw / 2} width={cw + 0.4} y="0" height="4" className="fz-mbi-wd" />}</g>; })}
          </svg>
        </div>
        <p className="fz-read" data-el="MC-MBI-READ">{hr ? <><b>{dShort(hr[0])}</b> {hr[1] ? STW[hr[1]] ?? hr[1] : "not scored"}, score {isNum(hr[2]) ? sg(hr[2], 0) : "–"}{hr[3] ? " · warning day" : ""}</> : "no history"}<span className="fz-k"><i className="is-rising" />green <i className="is-neutral" />neutral <i className="is-falling" />red <i className="is-wd" />warning day</span></p>
        <p className="fz-say" data-el="MC-MBI-SAY" title={`Study: ${T._meta?.study ?? "design/TOOL_SIGNALS_2026-11-16.md"}. ${T._meta?.what_this_is_not ?? ""}`}>Same sessions as the breadth line above it.{mc && <> In the study it changed state {mc.mbi_changes} times over {mc.evenings} evenings, against {mc.breadth_changes} for the simple breadth measure.</>}</p>
      </>}
    </Card>);
}

/* ================= TODAY: activity surges on <date> (tool_signals_daily.json Reactor fields) ================= */
interface PolyRow { sym?: string; playbook?: { name?: string | null } | null }
export function SurgesCard({ el = "TC-SURGE", span = "is-12", onOpen }: { el?: string; span?: string; onOpen?: (s: string) => void }) {
  const T = useToolSignals(), P = useFile<{ rows?: PolyRow[] }>("poly_read.json", (j) => Array.isArray(j.rows));
  const [all, setAll] = useState(false);
  const pb = useMemo(() => new Map(arr<PolyRow>(P?.rows).filter((r) => r.sym).map((r) => [r.sym!, r.playbook?.name ?? null])), [P]);
  const rows = useMemo(() => Object.entries(T?.stocks ?? {}).filter(([, t]) => t?.reactor_surge && isNum(t.reactor)).map(([s, t]) => ({ s, v: t!.reactor as number, d: t!.reactor_dir ?? null })).sort((a, b) => b.v - a.v || (a.s < b.s ? -1 : 1)), [T]);
  const A = rows.filter((r) => r.d === "A"), D = rows.filter((r) => r.d === "D"), O = rows.filter((r) => r.d !== "A" && r.d !== "D");
  const max = Math.max(RMAX, ...rows.map((r) => r.v)), n = all ? 999 : 8;
  const col = (k: string, word: string, list: typeof rows) => (
    <div className="fz-sg" data-el={`${el}-${k}`} data-n={list.length}>
      <p className="fz-grid-h"><b>{list.length}</b> {word}</p>
      {list.slice(0, n).map((r) => (
        <div key={r.s} className={`fz-li fz-sgr is-${k === "A" ? "up" : k === "D" ? "dn" : "flat"}`} data-sym={r.s} data-v={r.v} data-dir={r.d ?? ""}>
          <span className="fz-li-n"><Sym s={r.s} onOpen={onOpen} />{pb.get(r.s) ? <em className="fz-tag" data-share="label" data-el="FR-PLAYBOOK" title="Tonight's playbook for this stock (poly_read.json)">{pb.get(r.s)}</em> : null}</span>
          <span className="fz-li-t"><span className="fz-bar"><i style={{ width: `${(r.v / max) * 100}%` }} /><em style={{ left: `${(REACTOR_SURGE / max) * 100}%` }} /></span></span>
          <span className="fz-li-v"><b>{f1(r.v)}</b></span>
        </div>))}
      {list.length === 0 && <p className="dc-empty">None today.</p>}
    </div>);
  return (
    <Card el={el} span={span} title={T ? `Activity surges on ${dShort(T.market?.session ?? T._meta?.session)}: ${rows.length} stocks, ${A.length} closed above the day’s average price, ${D.length} at or below` : "Activity surges today"}
      sub={T ? <span title={`${T._meta?.definitions?.reactor ?? ""} ${T._meta?.definitions?.reactor_dir ?? ""} ${T._meta?.what_this_is_not ?? ""}`.trim()}>Reactor Scale: trade size and delivery against the stock’s last 20 sessions · bar = score, line = surge at {REACTOR_SURGE} · tag = tonight’s playbook · how the day closed, not who traded</span> : undefined}>
      {T === undefined ? <NotBuilt what="tool_signals_daily.json" loading /> : !T || !T.stocks ? <NotBuilt what="tool_signals_daily.json" /> : <>
        <div className="fz-sgs" data-el={`${el}-ROWS`} data-n={rows.length}>{col("A", "accumulation (closed above the day’s average price)", A)}{col("D", "distribution (closed at or below it)", D)}{O.length > 0 && col("O", "direction not read", O)}</div>
        {Math.max(A.length, D.length, O.length) > 8 && <p className="dc-legend"><span className="dc-link"><button type="button" onClick={() => setAll(!all)}>{all ? "show the top 8 of each" : `show all ${rows.length}`}</button></span></p>}
      </>}
    </Card>);
}
