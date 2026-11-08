/* The three readings (Theme tailwind, Trend quality, Coil) + the selling-into-rallies warning, from data/readings.json
   (web/tools/readings.py). Cards: three 5-segment bars, numbers on hover. Stock panel: one bar per reading against the
   stock's own last-250-session range (normal range shaded). Theme rows / Map tiles: a thin tailwind bar. Price charts untouched. */
import { useEffect, useState } from "react";
import "./readings.css";
import { Tv } from "@/theme/theme";

export type Band = { p25: number; p75: number; lo: number; hi: number; pct: number } | null;
export type StockReading = {
  theme: string | null; industry: string | null;
  tailwind: { seg: number | null; src: string; why: string | null };
  tq: { seg: number | null; persist: number | null; band: Band; why: string | null };
  coil: { seg: number; vts: number | null; vtsBand: Band; ready: boolean; tightN: number | null; why: string };
  kell: { on: boolean; why: string | null };
};
export type GroupReading = { n: number; seg: number | null; persist?: number | null; straight?: number | null; dir60?: number | null; band?: Band; why?: string };
export type Readings = { session: string; verdict: string; groups: { theme: Record<string, GroupReading>; industry: Record<string, GroupReading> }; stocks: Record<string, StockReading> };

let cache: Promise<Readings | null> | null = null;
export function useReadings(): Readings | null {
  const [r, setR] = useState<Readings | null>(null);
  useEffect(() => {
    cache ??= fetch("/data/readings.json").then((x) => (x.ok ? x.json() : null)).catch(() => null);
    let live = true; cache.then((v) => live && setR(v)); return () => { live = false; };
  }, []);
  return r;
}

export const EXPLAIN = {
  tailwind: "Theme tailwind - is this stock's theme moving up in a steady, persistent way? 0 when the theme is flat or falling over 60 sessions; capped at 2 while the market is defensive. Since 2016, breakouts in the most persistent, straightest-moving themes made about +0.8% per trade over 10 sessions after costs, against +0.3 to +0.5% in the weakest third. Moves the confidence score, not the light.",
  tq: "Trend quality - does this stock's own trend keep its direction (persistence), or wander back and forth? Measured over 120 sessions. Among leaders, breakouts in the top third made +0.63% per trade over 10 sessions against -0.12% in the bottom third. Moves the confidence score, not the light.",
  coil: "Coil - how tightly the stock is resting before a move: VCP readiness, tight closes in a row, and the tightness score (5-day spread against the stock's normal daily range, 0 = tightest in 50 sessions).",
  kell: "Selling into rallies - a heavy-volume up close (2x normal volume, close in the top quarter) while the stock is below its trend. Since 2016 this lost about 0.9% per trade over the next 10 sessions. Shown only on the day it fires; it blocks Ready.",
} as const;

export function Segs({ n, label, tip }: { n: number | null | undefined; label: string; tip: string }) {
  return (
    <span className="rd-seg" title={tip} aria-label={`${label} ${n ?? "no reading"} of 5`}>
      <span className="rd-seg-l">{label}</span>
      <span className="rd-seg-b">{[0, 1, 2, 3, 4].map((i) => <i key={i} className={n != null && i < n ? "on" : n == null ? "na" : ""} />)}</span>
    </span>
  );
}

const f = (x: number | null | undefined, d = 2) => (x == null ? "-" : x.toFixed(d));
/** Card row: three 5-segment bars; hover shows the numbers behind each. */
export function ReadingStrip({ r }: { r?: StockReading }) {
  if (!r) return null;
  return (
    <div className="rd-strip">
      <Segs n={r.tailwind.seg} label="Theme" tip={`${EXPLAIN.tailwind}\n\n${r.theme ?? "no theme"}: ${r.tailwind.why ?? "no reading"}`} />
      <Segs n={r.tq.seg} label="Trend" tip={`${EXPLAIN.tq}\n\nPersistence ${f(r.tq.persist)} (0.5 = random) - ${r.tq.why ?? ""}`} />
      <Segs n={r.coil.seg} label="Coil" tip={`${EXPLAIN.coil}\n\n${r.coil.why}`} />
    </div>
  );
}

/** Pass-fail strip entry, rendered only on days the warning fires. */
export function KellWarn({ r }: { r?: StockReading }) {
  if (!r?.kell.on) return null;
  return <div className="rd-warn" title={EXPLAIN.kell}>Selling into rallies - {r.kell.why}</div>;
}

/** Thin tailwind bar for a theme / industry row or Map tile. */
export function TailwindBar({ g, w = 48 }: { g?: GroupReading; w?: number }) {
  if (!g) return null;
  const n = g.seg ?? 0;
  return (
    <span className="rd-tw" style={{ width: w }} title={`${EXPLAIN.tailwind}\n\n${g.why ?? "no reading"}`} aria-label={`tailwind ${g.seg ?? "none"} of 5`}>
      <em style={{ width: `${(n / 5) * 100}%` }} className={g.seg == null ? "na" : n === 0 ? "zero" : ""} />
    </span>
  );
}

/** Stock-panel row: today against the stock's own last 250 sessions (normal range shaded) + one sentence. */
function Bullet({ title, v, band, seg, sentence, feeds, tip, lowGood }: { title: string; v: number | null; band: Band; seg: number | null; sentence: string; feeds: string; tip: string; lowGood?: boolean }) {
  const W = 260, pad = 4;
  const lo = band?.lo ?? 0, hi = band && band.hi > band.lo ? band.hi : lo + 1;
  const x = (t: number) => pad + ((Math.min(Math.max(t, lo), hi) - lo) / (hi - lo)) * (W - 2 * pad);
  return (
    <div className="rd-row" title={tip + "\n" + sentence}>
      <div className="rd-row-h"><b>{title}</b><Segs n={seg} label="" tip={tip} /><span className="rd-feeds">{feeds}</span></div>
      {band && v != null ? (
        <svg width={W} height={16} className="rd-bul" role="img" aria-label={`${title} today vs own history`}>
          <rect x={pad} y={6} width={W - 2 * pad} height={4} fill={Tv.sunken} />
          <rect x={x(band.p25)} y={3} width={Math.max(2, x(band.p75) - x(band.p25))} height={10} fill={Tv.g2} />
          <rect x={x(v) - 1.5} y={1} width={3} height={14} fill={Tv.text} />
          <text x={pad} y={15} className="rd-ax">{lowGood ? "tight" : "low"}</text>
          <text x={W - pad} y={15} textAnchor="end" className="rd-ax">{lowGood ? "loose" : "high"}</text>
        </svg>
      ) : <div className="rd-na">—</div>}
    </div>
  );
}

export function ReadingPanel({ r, g }: { r?: StockReading; g?: GroupReading }) {
  if (!r) return null;
  return (
    <section className="rd-panel" title="Needle = today. Shaded band = this name's own normal range.">
      <h4 className="rd-h">Readings</h4>
      <KellWarn r={r} />
      <Bullet title="Theme tailwind" v={g?.persist ?? null} band={g?.band ?? null} seg={r.tailwind.seg} feeds="confidence"
        sentence={`${r.theme ?? "No theme"}: ${r.tailwind.why ?? "no reading"}.`} tip={EXPLAIN.tailwind} />
      <Bullet title="Trend quality" v={r.tq.persist} band={r.tq.band} seg={r.tq.seg} feeds="confidence"
        sentence={`Persistence ${f(r.tq.persist)} (0.5 = random walk; higher = moves keep going) - ${r.tq.why ?? "no reading"}.`} tip={EXPLAIN.tq} />
      <Bullet title="Coil" v={r.coil.vts} band={r.coil.vtsBand} seg={r.coil.seg} feeds="ready" lowGood
        sentence={`${r.coil.why[0]!.toUpperCase()}${r.coil.why.slice(1)}.`} tip={EXPLAIN.coil} />
    </section>
  );
}
