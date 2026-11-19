/* A trader's daily chart, shared by the step pictures: candles, volume under them, moving averages over them.
   Teal candle: closed at or above its open. Amber: closed below. Wick: the day's high and low. */
import { C } from "./kit";

export interface Bars { d: string[]; o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; source: string }
/** simple moving average; null until n values exist */
export const sma = (a: number[], n: number): (number | null)[] => { let s = 0; return a.map((v, i) => { s += v; if (i >= n) s -= a[i - n]!; return i >= n - 1 ? s / n : null; }); };
export const MAS = [{ n: 10, stroke: C.ink, w: 1.1, dash: undefined as string | undefined }, { n: 20, stroke: C.ink2, w: 1.4, dash: "5 3" }, { n: 50, stroke: C.grey, w: 2.4, dash: undefined }] as const;
export const upDay = (b: Bars, i: number) => b.c[i]! >= b.o[i]!;

/** candles for bars[k0..], drawn at x(i - k0) on the price scale y; bw = body width in px */
export function Candles({ b, k0, x, y, bw, thin }: { b: Bars; k0: number; x: (i: number) => number; y: (v: number) => number; bw: number; thin?: boolean }) {
  return <g data-pc="candles">{b.c.slice(k0).map((_, j) => { const i = k0 + j, up = upDay(b, i), col = up ? C.teal : C.amber, top = y(Math.max(b.o[i]!, b.c[i]!)), bot = y(Math.min(b.o[i]!, b.c[i]!));
    return <g key={i} data-pc="candle" data-d={b.d[i]} data-up={up ? 1 : 0}><line x1={x(j)} x2={x(j)} y1={y(b.h[i]!)} y2={y(b.l[i]!)} stroke={col} strokeWidth={thin ? 1 : 1.25} vectorEffect={thin ? "non-scaling-stroke" : undefined} /><rect x={x(j) - bw / 2} y={top} width={bw} height={Math.max(1, bot - top)} fill={col} /></g>; })}</g>;
}
/** volume bars under the candles, on their own scale from 0 to the tallest shown, with the 50-day average as a line */
export function Volume({ b, k0, x, bw, top, height }: { b: Bars; k0: number; x: (i: number) => number; bw: number; top: number; height: number }) {
  const vs = b.v.slice(k0), mx = Math.max(1, ...vs), yv = (v: number) => top + height - (v / mx) * height, avg = sma(b.v, 50).slice(k0);
  return <g data-pc="volume">{vs.map((v, j) => <rect key={j} x={x(j) - bw / 2} y={yv(v)} width={bw} height={Math.max(0.5, top + height - yv(v))} fill={upDay(b, k0 + j) ? C.teal : C.amber} fillOpacity={0.55} />)}
    <path d={avg.map((v, j) => (v == null ? "" : `${avg[j - 1] == null ? "M" : "L"}${x(j).toFixed(1)},${yv(Math.min(mx, v)).toFixed(1)}`)).join("")} fill="none" stroke={C.ink3} strokeWidth={1} vectorEffect="non-scaling-stroke" /></g>;
}
/** moving-average lines over the candles */
export function Averages({ b, k0, x, y }: { b: Bars; k0: number; x: (i: number) => number; y: (v: number) => number }) {
  return <g data-pc="averages">{MAS.map((m) => { const a = sma(b.c, m.n).slice(k0); if (!a.some((v) => v != null)) return null;
    return <path key={m.n} data-ma={m.n} d={a.map((v, j) => (v == null ? "" : `${a[j - 1] == null ? "M" : "L"}${x(j).toFixed(1)},${y(v).toFixed(1)}`)).join("")} fill="none" stroke={m.stroke} strokeWidth={m.w} strokeDasharray={m.dash} vectorEffect="non-scaling-stroke" />; })}</g>;
}
/** today's volume against its own 50-day average (the 50 days before today); null without enough days */
export const volumeTimes = (b: Bars): number | null => { const n = b.v.length; if (n < 21) return null; const prev = b.v.slice(Math.max(0, n - 51), n - 1), m = prev.reduce((s, v) => s + v, 0) / prev.length; return m > 0 ? b.v[n - 1]! / m : null; };
