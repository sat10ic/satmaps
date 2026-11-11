/* DESK dashboard pieces (10 Nov 2026, owner: "a dashboard, not a report"). Shared hover tooltip, the market gauge,
   the confidence ring and the price sparkline. Every mark has a hover/focus readout; nothing here changes a number.
   Motion is CSS only and is switched off under prefers-reduced-motion (dash.css). */
import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode, type PointerEvent as RPE, type FocusEvent as RFE } from "react";
import "./dash.css";

/* ---------- one floating tooltip for the whole desk ---------- */
export type TipLine = [string, string?]; // [value or sentence, label]
interface TipState { x: number; y: number; title: string; lines: TipLine[] }
interface TipApi { show: (e: RPE | RFE, title: string, lines: TipLine[]) => void; hide: () => void }
const TipCtx = createContext<TipApi>({ show: () => undefined, hide: () => undefined });
export const useTip = () => useContext(TipCtx);

export function TipProvider({ children }: { children: ReactNode }) {
  const [t, setT] = useState<TipState | null>(null);
  const show = useCallback((e: RPE | RFE, title: string, lines: TipLine[]) => {
    const pe = e as RPE; let x = pe.clientX, y = pe.clientY;
    if (typeof x !== "number" || (x === 0 && y === 0)) { const r = (e.currentTarget as Element).getBoundingClientRect(); x = r.left + r.width / 2; y = r.top; }
    setT({ x, y, title, lines });
  }, []);
  const hide = useCallback(() => setT(null), []);
  const api = useMemo(() => ({ show, hide }), [show, hide]);
  const left = t ? Math.min(Math.max(8, t.x + 14), (typeof window !== "undefined" ? window.innerWidth : 1600) - 330) : 0;
  const top = t ? Math.max(8, t.y + 16 + 150 > (typeof window !== "undefined" ? window.innerHeight : 1000) ? t.y - 150 : t.y + 16) : 0;
  return (
    <TipCtx.Provider value={api}>
      {children}
      {t && (
        <div className="dk-tip" role="tooltip" style={{ left, top }} data-el="DK-TIP">
          <b>{t.title}</b>
          {t.lines.map(([v, k], i) => <span key={i} className="dk-tip-row">{k ? <><i>{k}</i><em>{v}</em></> : <em className="is-sentence">{v}</em>}</span>)}
        </div>
      )}
    </TipCtx.Provider>
  );
}
/* spread onto any mark: hover and keyboard focus show the same readout */
export function tipProps(api: TipApi, title: string, lines: TipLine[]) {
  return { onPointerMove: (e: RPE) => api.show(e, title, lines), onPointerLeave: api.hide, onFocus: (e: RFE) => api.show(e, title, lines), onBlur: api.hide };
}

/* ---------- breadth strip (11 Nov, owner: no dial): where the market sits on one 0-100 scale ----------
   Three marks on the same scale: the share of liquid stocks above their 20-, 50- and 200-day averages (market_state.json breadth).
   The 50-day mark is the one that names the market (40 or less = falling, 60 or more = rising, between = choppy); the other two
   show which way it is leaning: short-term above long-term = recovering, below = weakening. */
export interface BreadthMark { k: string; v: number | null; main?: boolean }
export function BreadthStrip({ marks, label }: { marks: BreadthMark[]; label: string | null }) {
  const tip = useTip();
  const W = 560, H = 62, L = 6, R = 6, Y = 30, BH = 12;
  const X = (v: number) => L + (Math.max(0, Math.min(100, v)) / 100) * (W - L - R);
  const zones: [number, number, string, string][] = [[0, 40, "is-fall", "falling"], [40, 60, "is-chop", "choppy"], [60, 100, "is-rise", "rising"]];
  const main = marks.find((m) => m.main && m.v != null);
  const drawn = marks.filter((m) => m.v != null).sort((a, b) => a.v! - b.v!);
  /* stagger labels that would collide: alternate two heights when neighbours are closer than 9 points */
  let lastX = -99, up = false;
  const pos = drawn.map((m) => { const x = X(m.v!); up = x - lastX < 52 ? !up : false; lastX = x; return { m, x, y: up ? 9 : 19 }; });
  return (
    <svg className="dk-bstrip" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} preserveAspectRatio="xMidYMid meet" role="img" data-el="D1-GAUGE" data-value={main?.v ?? ""}
      aria-label={main ? `${Math.round(main.v!)} in 100 stocks are above their 50-day average: a ${label ?? "?"} market. ${marks.filter((m) => !m.main && m.v != null).map((m) => `${m.k}: ${Math.round(m.v!)}`).join(", ")}` : "Market breadth not read"}>
      {zones.map(([a, b, cls, name]) => (
        <g key={cls}>
          <rect x={X(a) + 1} y={Y} width={X(b) - X(a) - 2} height={BH} className={`dk-bz ${cls}${label === name ? " is-now" : ""}`} tabIndex={0}
            {...tipProps(tip, `${name} market`, [[a === 0 ? "40 or fewer in 100 above their 50-day average" : a === 40 ? "between 40 and 60 in 100" : "60 or more in 100", "rule"], [main ? `${Math.round(main.v!)} in 100` : "not read", "tonight"]])} />
          <text x={(X(a) + X(b)) / 2} y={Y + BH + 14} textAnchor="middle" className={`dk-bzl${label === name ? " is-now" : ""}`}>{name}</text>
        </g>
      ))}
      {pos.map(({ m, x, y }) => (
        <g key={m.k} className={`dk-bm${m.main ? " is-main" : ""}`} tabIndex={0} {...tipProps(tip, `${Math.round(m.v!)} in 100 stocks above their ${m.k} average`, [[m.main ? "this mark names the market" : m.k === "20-day" ? "short term: where it is leaning now" : "long term: the bigger backdrop"]])}>
          <line x1={x} x2={x} y1={y + 3} y2={Y + BH} />
          <circle cx={x} cy={Y + BH / 2} r={m.main ? 6 : 4} />
          <text x={x} y={y} textAnchor="middle">{m.k} {Math.round(m.v!)}</text>
        </g>
      ))}
      {!main && <text x={W / 2} y={Y - 6} textAnchor="middle" className="dk-bzl">breadth not read tonight</text>}
    </svg>
  );
}

/* ---------- confidence ring: one arc per evidence component, score in the middle ---------- */
export interface RingPart { k: string; points: number; why: string }
export const PART_ORDER = ["setup edge", "strong close", "group", "strong, not chased", "clean risk", "freshness"];
export function ConfidenceRing({ score, parts, size = 92 }: { score: number; parts: RingPart[]; size?: number }) {
  const tip = useTip();
  const r = size / 2 - 8, c = 2 * Math.PI * r; let acc = 0;
  return (
    <svg className="dk-ring" viewBox={`0 0 ${size} ${size}`} width={size} height={size} role="img" aria-label={`confidence ${score} of 100`} data-el="D3-RING" data-score={score}>
      <circle cx={size / 2} cy={size / 2} r={r} className="dk-ring-bg" />
      {PART_ORDER.map((k, i) => {
        const p = parts.find((q) => q.k === k); const w = Math.max(0, p?.points ?? 0); if (!p || w <= 0) return null;
        const start = acc; acc += w;
        return <circle key={k} cx={size / 2} cy={size / 2} r={r} className={`dk-ring-seg s${i}`} tabIndex={0}
          strokeDasharray={`${Math.max(0, (w / 100) * c - 2)} ${c}`} strokeDashoffset={-(start / 100) * c} transform={`rotate(-90 ${size / 2} ${size / 2})`}
          {...tipProps(tip, `${k}: +${p.points}`, [[p.why]])} />;
      })}
      <text x={size / 2} y={size / 2 + 1} textAnchor="middle" dominantBaseline="central" className="dk-ring-n">{score}</text>
    </svg>
  );
}

/* ---------- price sparkline: 60 sessions of closes with the trigger, the buy zone and the stop drawn on the same price axis ---------- */
export interface Spark { d: string; p: number }
/* closes rebuilt backwards from the last price and the footprint file's daily returns (percent): p[t-1] = p[t] / (1 + ret[t] / 100) */
export function closesFromReturns(last: number, strip: { d: string; ret: number | null }[]): Spark[] {
  const out: Spark[] = []; let p = last;
  for (let i = strip.length - 1; i >= 0; i--) { out.unshift({ d: strip[i]!.d, p }); const r = strip[i]!.ret; if (r == null || !Number.isFinite(r) || r <= -99) break; p = p / (1 + r / 100); }
  return out;
}
export function PriceSpark({ pts, trigger, stop, maxBuy, last, sym }: { pts: Spark[] | null; trigger: number; stop: number; maxBuy: number; last: number; sym: string }) {
  const tip = useTip(); const ref = useRef<SVGSVGElement>(null); const [hi, setHi] = useState<number | null>(null);
  const W = 260, H = 70, L = 4, R = 4, T = 6, B = 6;
  const series = pts && pts.length >= 2 ? pts : [{ d: "", p: last }, { d: "", p: last }];
  const lo = Math.min(stop, ...series.map((s) => s.p)) * 0.995, top = Math.max(maxBuy, ...series.map((s) => s.p)) * 1.005;
  const X = (i: number) => L + (i / (series.length - 1)) * (W - L - R), Y = (v: number) => T + (1 - (v - lo) / (top - lo)) * (H - T - B);
  const path = series.map((s, i) => `${i ? "L" : "M"} ${X(i).toFixed(1)} ${Y(s.p).toFixed(1)}`).join(" ");
  const fmt = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });
  const move = (e: RPE<SVGSVGElement>) => {
    const box = ref.current?.getBoundingClientRect(); if (!box || !pts || pts.length < 2) return;
    const i = Math.max(0, Math.min(series.length - 1, Math.round(((e.clientX - box.left) / box.width * W - L) / (W - L - R) * (series.length - 1))));
    setHi(i); const s = series[i]!;
    tip.show(e, `${sym} · ${s.d}`, [[fmt(s.p), "close"], [`${((s.p / trigger - 1) * 100).toFixed(1)}%`, "vs trigger"], [fmt(trigger), "trigger"], [fmt(stop), "stop"]]);
  };
  return (
    <svg ref={ref} className="dk-spark" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} preserveAspectRatio="none" role="img" data-el="D3-SPARK" data-n={pts?.length ?? 0}
      aria-label={`${sym}: ${pts?.length ?? 0} sessions of closes; trigger ${fmt(trigger)}, buy zone up to ${fmt(maxBuy)}, stop ${fmt(stop)}, last ${fmt(last)}`}
      onPointerMove={move} onPointerLeave={() => { setHi(null); tip.hide(); }}>
      <rect x={L} width={W - L - R} y={Y(maxBuy)} height={Math.max(2, Y(trigger) - Y(maxBuy))} className="dk-sp-zone" />
      <line x1={L} x2={W - R} y1={Y(trigger)} y2={Y(trigger)} className="dk-sp-trig" />
      <line x1={L} x2={W - R} y1={Y(stop)} y2={Y(stop)} className="dk-sp-stop" />
      {pts && pts.length >= 2 ? <path d={path} className="dk-sp-line" /> : null}
      {hi != null && <line x1={X(hi)} x2={X(hi)} y1={T} y2={H - B} className="dk-sp-cross" />}
      <circle cx={X(hi ?? series.length - 1)} cy={Y(series[hi ?? series.length - 1]!.p)} r="4" className="dk-sp-dot" />
    </svg>
  );
}
