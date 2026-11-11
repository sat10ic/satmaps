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

/* ---------- market gauge: share of stocks above their 50-day average, three market zones ---------- */
export function MarketGauge({ value, label }: { value: number | null; label: string | null }) {
  const tip = useTip();
  const W = 236, H = 150, cx = W / 2, cy = 104, R = 86;
  const pt = (v: number, r = R): [number, number] => { const a = Math.PI * (1 - v / 100); return [cx + r * Math.cos(a), cy - r * Math.sin(a)]; };
  const arc = (a: number, b: number, r = R) => { const [x1, y1] = pt(a, r), [x2, y2] = pt(b, r); return `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${r} ${r} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`; };
  const zones: [number, number, string, string, string][] = [[0, 40, "is-fall", "falling market", "40 or fewer in 100 above their 50-day average"], [40, 60, "is-chop", "choppy market", "between 40 and 60 in 100"], [60, 100, "is-rise", "rising market", "60 or more in 100"]];
  const ang = value == null ? 0 : -90 + (Math.max(0, Math.min(100, value)) / 100) * 180;
  return (
    <svg className="dk-gauge" viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" data-el="D1-GAUGE" data-value={value ?? ""} aria-label={value == null ? "Market breadth not read" : `${Math.round(value)} in 100 stocks are above their 50-day average: a ${label ?? "?"} market`}>
      {zones.map(([a, b, cls, name, rule]) => (
        <path key={cls} d={arc(a + 0.6, b - 0.6)} className={`dk-gz ${cls}${label && name.startsWith(label) ? " is-now" : ""}`} tabIndex={0} {...tipProps(tip, name, [[rule, "rule"], [value == null ? "not read" : `${Math.round(value)} in 100`, "tonight"]])} />
      ))}
      {[0, 40, 60, 100].map((v) => { const [x, y] = pt(v, R + 13); return <text key={v} x={x} y={y + 4} textAnchor="middle" className="dk-gt">{v}</text>; })}
      {value != null && <g className="dk-needle" style={{ transform: `rotate(${ang}deg)`, transformOrigin: `${cx}px ${cy}px` }}><line x1={cx} y1={cy} x2={cx} y2={cy - R + 16} /><circle cx={cx} cy={cy} r="5" /></g>}
      <text x={cx} y={cy + 32} textAnchor="middle" className="dk-gv">{value == null ? "–" : Math.round(value)}<tspan className="dk-gl" dx="6">in 100 above their 50-day</tspan></text>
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
