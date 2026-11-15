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
        <div className="fz-grids"><Grid T={m.next_session} label="Next session" el="MC-AXES-NEXT1" /><Grid T={m.ahead_5_sessions} label="5 sessions later" el="MC-AXES-NEXT5" /></div>
        <p className="fz-sub2" title={m.thin_rule}>Counts of past sessions · stronger shade = more often · grey, dotted = under 20 cases, rough</p>
        {s && <div className="fz-stop" data-el="MC-AXES-STOP" data-hit={s.hit_within_3_pct ?? ""} data-q1={nm?.q1_pct ?? ""} data-q3={nm?.q3_pct ?? ""} data-word={s.word ?? ""} title={`How ordinary day-to-day noise treated a tight stop lately; nothing on this card is tested (the study of tight stops is in LAB). Rule ${s.rule ?? ""}; ${s.hits ?? "?"} of ${s.entries ?? "?"} tight stops.`}>
          <span className="fz-stop-t"><i style={{ left: sx(nm?.q1_pct), width: `${isNum(nm?.q1_pct) && isNum(nm?.q3_pct) ? clamp(nm!.q3_pct!, 0, 100) - clamp(nm!.q1_pct!, 0, 100) : 0}%` }} /><b style={{ left: sx(s.hit_within_3_pct) }} /></span>
          <span className="fz-stop-s">Tight stops were hit {isNum(s.hit_within_3_pct) ? Math.round(s.hit_within_3_pct) : "?"} of 100 times within 3 sessions this month (usually {isNum(nm?.q1_pct) ? Math.round(nm!.q1_pct!) : "?"}–{isNum(nm?.q3_pct) ? Math.round(nm!.q3_pct!) : "?"}): {s.word ?? "not read"}. Day-to-day noise only, nothing tested.</span>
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
export interface AxisChip { axis: string; word: string; text: string; title: string }
/** the chips for one stock, in a fixed order; a missing part gives no chip */
export function axisChips(r: AxRow | undefined): AxisChip[] {
  if (!r) return [];
  const out: AxisChip[] = [], rv = r.rs_velocity, st = r.stop_trust, g = r.garch, b = r.base, dv = r.dvwap120, L4 = L4WORD(r.backdrop?.layers?.L4), grp = r.backdrop?.group;
  if (rv?.word) out.push({ axis: "rs", word: rv.word, text: `strength ${rv.word}`, title: `Strength rank ${f1(rv.now, 0)} of 100 now, ${f1(rv.then, 0)} 20 sessions ago (${sg(rv.rs_change_20d)} points)` });
  if (b?.label && BASEW[b.label]) out.push({ axis: "base", word: b.label, text: BASEW[b.label]!, title: b.label === "UP_BASE" ? "This weekly base is higher than the last one." : `This weekly base is lower than the last one${b.detail ? ` (${b.detail.toLowerCase().replace(/_/g, " ")})` : ""}.` });
  if (g?.status === "ok" && g.word) out.push({ axis: "vol", word: g.word, text: GW[g.word] ?? g.word, title: `Expected daily move ${f1(g.sigma_pct, 2)}%, higher than ${f1(g.pctile_own_250, 0)} of its last 100 days` });
  if (st?.word && isNum(st.hit_within_3_pct)) out.push({ axis: "stop", word: st.word, text: `tight stop ${st.word === "coin-flip" ? "a coin-flip" : st.word}: ${Math.round(st.hit_within_3_pct)} of 100 hit within 3 sessions`, title: `A tight stop was hit ${st.hits ?? "?"} of ${st.entries ?? "?"} times within 3 sessions; a typical liquid stock ${f1(st.liquid_median_pct, 0)} of 100. Day-to-day noise against a tight stop, nothing tested.` });
  if (isNum(dv?.close_vs_pct)) out.push({ axis: "cost", word: String(dv!.close_vs_pct), text: `${f1(Math.abs(dv!.close_vs_pct!))}% ${dv!.close_vs_pct! >= 0 ? "above" : "below"} delivery cost`, title: `Delivered shares of the last 120 sessions cost about ₹${px2(dv!.value)} on average; tonight's close is ${sg(dv!.close_vs_normal_days)} normal days from it` });
  if (L4) out.push({ axis: "group", word: L4, text: `group ${L4}`, title: grp?.name ? `${grp.name}: ${grp.rank ?? "?"} of ${grp.of ?? "?"} groups tonight` : "own group" });
  return out;
}
export function AxisChips({ sym, el = "AX-CHIPS", max }: { sym: string; el?: string; max?: number }) {
  const A = useAxes(), r = A?.rows?.[sym];
  if (!A || !r) return null;
  const cs = axisChips(r), shown = max ? cs.slice(0, max) : cs;
  return (
    <p className="fz-ax" data-el={el} data-ax-sym={sym} data-session={A._meta?.session ?? ""} title={r.backdrop?.sentence ?? ""}>
      {shown.map((c) => <span key={c.axis} className="fz-axc" data-share="label" data-axis={c.axis} data-word={c.word} title={c.title}>{c.text}</span>)}
    </p>);
}
const BIND: Record<string, string> = { risk: "the risk a trade", notional_25pct: "25% of the account", volume_5pct: "5% of a day’s volume" };
/** the stock workbench panel: one strip per axis with the stock's position marked, and the three sizing profiles side by side */
export function AxesPanel({ sym }: { sym: string }) {
  const A = useAxes(), r = A?.rows?.[sym], P = A?.sizing_profiles ?? {};
  const capital = Number((/on Rs ([\d,]+)/.exec(A?._meta?.rules?.SIZING_v1 ?? "")?.[1] ?? "").replace(/,/g, "")) || null;
  const strips: { k: string; label: string; v: N; ref?: N; lo: number; hi: number; say: string; refSay?: string }[] = r ? [
    { k: "rs", label: "Strength rank", v: r.rs_velocity?.now, ref: r.rs_velocity?.then, lo: 0, hi: 100, say: r.rs_velocity?.word ? `${r.rs_velocity.word}, ${sg(r.rs_velocity.rs_change_20d, 0)} in 20 sessions` : isNum(r.rs_velocity?.now) ? `${f1(r.rs_velocity!.now, 0)} of 100; no reading 20 sessions ago` : "not read", refSay: "20 sessions ago" },
    { k: "stop", label: "Tight stop hit within 3 sessions", v: r.stop_trust?.hit_within_3_pct, ref: r.stop_trust?.liquid_median_pct, lo: 0, hi: 100, say: r.stop_trust?.word ? `${r.stop_trust.word}: ${r.stop_trust.hits ?? "?"} of ${r.stop_trust.entries ?? "?"} times` : "not read", refSay: "typical liquid stock" },
    { k: "vol", label: "Daily moves against its own year", v: r.garch?.status === "ok" ? r.garch.pctile_own_250 : null, lo: 0, hi: 100, say: r.garch?.status === "ok" ? `${r.garch.word}, expected move ${f1(r.garch.sigma_pct, 2)}%` : "not enough history yet" },
    { k: "cost", label: "Close against delivery cost (120 sessions)", v: r.dvwap120?.close_vs_pct, ref: 0, lo: -20, hi: 20, say: isNum(r.dvwap120?.close_vs_pct) ? `${sg(r.dvwap120!.close_vs_pct)}% from ₹${px2(r.dvwap120!.value)}` : "not read", refSay: "the cost" },
    { k: "group", label: `Own group${r.backdrop?.group?.name ? `: ${r.backdrop.group.name}` : ""}`, v: isNum(r.backdrop?.group?.rank) && isNum(r.backdrop?.group?.of) && r.backdrop!.group!.of! > 1 ? 100 - ((r.backdrop!.group!.rank! - 1) / (r.backdrop!.group!.of! - 1)) * 100 : null, lo: 0, hi: 100, say: r.backdrop?.group?.rank ? `${L4WORD(r.backdrop.layers?.L4) ?? "rank"}, ${r.backdrop.group.rank} of ${r.backdrop.group.of}` : "not ranked" },
  ] : [];
  const pos = (s: { v: N; lo: number; hi: number }, v: N) => (isNum(v) ? `${((clamp(v, s.lo, s.hi) - s.lo) / (s.hi - s.lo)) * 100}%` : null);
  const names = Object.keys(r?.sizing?.profiles ?? P);
  return (
    <Card el="ST-AXES" title={r ? `${sym} tonight, described on six axes` : `${sym}: axes`} sub={r ? <span title={r.backdrop?.sentence}>{r.backdrop?.sentence ?? "Descriptive readings; nothing here is tested"}</span> : undefined}>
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
        <div className="fz-size" data-el="ST-SIZING">
          <p className="fz-grid-h">Size by profile{capital ? ` on ₹${inr(capital)}` : ""}{isNum(r.sizing?.entry) && isNum(r.sizing?.stop) ? <> · plan entry ₹{px2(r.sizing.entry)}, stop ₹{px2(r.sizing.stop)}</> : " · no plan tonight"}</p>
          {r.sizing?.profiles ? <table className="fz-sz"><thead><tr><th />{names.map((n) => <th key={n} className={P[n]?.role?.startsWith("owner") ? "is-own" : ""} title={`${P[n]?.role ?? ""}${P[n]?.alias_of ? ` · config/risk.json ${P[n]!.alias_of}` : ""}${P[n]?.spec_vs_config ? ` · ${P[n]!.spec_vs_config}` : ""}`}>{n}<i>{isNum(P[n]?.risk_per_trade_pct) ? `${P[n]!.risk_per_trade_pct}% a trade` : ""}</i></th>)}</tr></thead>
            <tbody>
              <tr><th>shares</th>{names.map((n) => <td key={n} data-profile={n} data-k="shares">{inr(r.sizing!.profiles![n]?.[0])}</td>)}</tr>
              <tr><th>rupees</th>{names.map((n) => <td key={n} data-profile={n} data-k="rupees">₹{inr(r.sizing!.profiles![n]?.[1])}</td>)}</tr>
              <tr><th>cap that binds</th>{names.map((n) => <td key={n} data-profile={n} data-k="binding" data-v={r.sizing!.profiles![n]?.[3] ?? ""}>{BIND[r.sizing!.profiles![n]?.[3] ?? ""] ?? r.sizing!.profiles![n]?.[3] ?? "–"}</td>)}</tr>
            </tbody></table> : <p className="dc-empty" data-missing="1">No plan tonight, so no size.</p>}
        </div>
      </div>}
    </Card>);
}

/** Tonight's read: one short line under the market block (the page's first screen holds a 245-word budget); the full sentence on hover */
export function RunLine(): ReactNode {
  const A = useAxes(), c = A?.market?.current_run, s = runSentence(A?.market);
  if (!s || !isNum(c?.median_past_run)) return null;
  return <p className="fz-runline" data-el="RD-RUNLINE" data-session={A?.market?.session ?? ""} data-median={c!.median_past_run} title={`${s} ${A?.market?.sentence ?? ""}`.trim()}>Usually lasts {c!.median_past_run} sessions.</p>;
}

/** the one-sentence backdrop of a stock (stock_axes.json), for an expanded row */
export function AxisBackdrop({ sym, el = "AX-BACKDROP" }: { sym: string; el?: string }) {
  const A = useAxes(), s = A?.rows?.[sym]?.backdrop?.sentence;
  return s ? <p className="fz-axb" data-el={el} data-ax-sym={sym}>{s} <span className="fz-axd">{dShort(A?._meta?.session)}</span></p> : null;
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
