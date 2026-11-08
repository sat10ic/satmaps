/* W7-C: per-stock footprint for the drawer. Loader, the strip under the volume bars, AVWAP rails, the fresh-vs-spent stretch series and the decline-forensics card.
   DATA: web/public/data/footprint/<SYM>.json, one file per stock, not built yet. If the file is missing the drawer says "footprint not built for this stock":
   nothing is faked. Snipe candidates in setups.json already carry `footprint` (snipes.py), so those stocks work today once that hook runs.
   Expected file = snipes.py footprint dict + two optional blocks:
     { session, latest, dvz, tz, svz, ls, dcr, strip: [{ d, cls, dvz, tz, ls } x 20-60], source,
       avwap?: { event?: Rail, listing?: Rail, baseLow?: Rail },        Rail = { date, px, series: [[date, value], ...] }  (AVG_PRICE x qty anchored VWAP)
       forensics?: { label: BETA_FLUSH | RETAIL_SHAKEOUT | DISTRIBUTION | MIXED, damageAdr, beta, meanDvz, meanTz, distShare, ls, reason } }  (footprint.decline_forensics) */
import { useEffect, useRef, useState } from "react";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { fpDay, type Footprint } from "@/components/visual/FootprintStrip";
import { L3BarcodeLollipop } from "@/components/lieflat/L3BarcodeLollipop";
import type { Series } from "./EdgeDrawer";

export interface Rail { date: string; px: number; series: [string, number][] }
export interface Forensics { label: string; damageAdr?: number | null; beta?: number | null; meanDvz?: number | null; meanTz?: number | null; distShare?: number | null; ls?: number | null; reason?: string | null }
export interface StockFootprint extends Footprint { avwap?: { event?: Rail; listing?: Rail; baseLow?: Rail }; forensics?: Forensics }
export type FpState = { status: "loading" } | { status: "none" } | { status: "ok"; fp: StockFootprint; from: "file" | "snipe" };

const fileCache = new Map<string, Promise<StockFootprint | null>>();
export function useFootprint(sym: string): FpState {
  const { snipes } = useRegimeEngine();
  const [st, setSt] = useState<FpState>({ status: "loading" });
  useEffect(() => {
    let live = true; setSt({ status: "loading" });
    let p = fileCache.get(sym);
    if (!p) { p = fetch(`/data/footprint/${encodeURIComponent(sym)}.json`).then((r) => (r.ok && /json/.test(r.headers.get("content-type") ?? "") ? (r.json() as Promise<StockFootprint>) : null)).catch(() => null); fileCache.set(sym, p); }
    p.then((f) => {
      if (!live) return;
      if (f?.strip?.length) return setSt({ status: "ok", fp: f, from: "file" });
      const c = (snipes?.candidates ?? []).find((x: { s: string; footprint?: StockFootprint }) => x.s === sym);
      if (c?.footprint?.strip?.length) return setSt({ status: "ok", fp: c.footprint, from: "snipe" });
      setSt({ status: "none" });
    });
    return () => { live = false; };
  }, [sym, snipes]);
  return st;
}

/* Footprint legend: three classes (accumulation-ish, neutral, distribution-ish) as in components/visual/FootprintStrip (lieflat L3). */
export const FP_LEGEND: [string, string][] = [["ACC", "buying or absorption signature"], ["NEU", "quiet or churning"], ["DIS", "selling signature"]];
export const FP_SWATCH: Record<string, string> = { ACC: "var(--text-2)", NEU: "var(--grey-4)", DIS: "var(--text)" };

/* Footprint pane under the volume bars: lieflat L3 Barcode Lollipop on the SAME x scale as the price chart above it (x = marginLeft + (i + 1) / (n + 1) * plotWidth).
   Height = delivery-value z, fill = class (3), late strength = the separate thin triangle row. Measures its own width exactly like PlotBox so the columns line up. */
export function FootprintPane({ fp, S, from, mr, h = 70 }: { fp: StockFootprint; S: Series; from: number; mr: number; h?: number }) {
  const ref = useRef<HTMLDivElement>(null); const [w, setW] = useState(0);
  useEffect(() => { const el = ref.current; if (!el) return; const ro = new ResizeObserver(() => setW(el.clientWidth)); ro.observe(el); setW(el.clientWidth); return () => ro.disconnect(); }, []);
  const D = S.d.slice(from), idx = new Map(D.map((d, j) => [d, j]));
  const P = fp.strip.map((x) => ({ x, i: idx.get(x.d) ?? -1 })).filter((p) => p.i >= 0);
  const vs = P.map((p) => p.x.dvz ?? 0);
  return (
    <div ref={ref} className="ed-plot">
      {w > 60 && P.length > 0 && <L3BarcodeLollipop days={P.map((p) => fpDay(p.x))} idx={P.map((p) => p.i + 0.5)} slots={D.length + 1} fixedW={w} marginL={52} marginR={mr} base={0} domain={[Math.min(0, ...vs) - 0.4, Math.max(3, ...vs) + 0.2]} h={h} withLate ariaLabel={`Footprint, ${P.length} sessions`} />}
    </div>
  );
}
export function FootprintNone({ state }: { state: "loading" | "none" }) {
  return <div className="ed-fp-none" title="web/public/data/footprint/<SYM>.json is written by the footprint producer; this stock has no file yet, so nothing is drawn (not even quiet).">{state === "loading" ? "Footprint loading…" : "Footprint not built for this stock"}</div>;
}

/* AVWAP rails for the hero price chart: event, listing and base-low anchors, drawn only when the file carries them. Lightness ladder + dash style tell them apart, labelled at the line end. */
export function avwapLines(fp: StockFootprint | null, S: Series, from: number, n: number): { key: string; label: string; values: (number | null)[]; dash?: boolean; col?: string }[] {
  if (!fp?.avwap) return [];
  const D = S.d.slice(from), idx = new Map(D.map((d, j) => [d, j]));
  const rails: [keyof NonNullable<StockFootprint["avwap"]>, string, string, boolean][] = [["event", "AVWAP event", "var(--text-2)", false], ["listing", "AVWAP listing", "var(--text)", true], ["baseLow", "AVWAP base low", "var(--grey-5)", true]];
  return rails.flatMap(([k, lab, col, dash]) => {
    const r = fp.avwap?.[k]; if (!r?.series?.length) return [];
    const values: (number | null)[] = Array.from({ length: n }, () => null); let last = 0;
    for (const [d, v] of r.series) { const j = idx.get(d); if (j != null && j < n) { values[j] = v; last = v; } }
    if (!values.some((v) => v != null)) return [];
    return [{ key: k, label: `${lab} ₹${Math.round(last)}`, values, dash, col }];
  });
}

/* Fresh vs spent: how far the close sits above its 21-day average in daily ranges, and where that sits in the stock's own history. */
export function stretchSeries(S: Series, adrPct: number): { i: number; d: string; v: number }[] {
  const out: { i: number; d: string; v: number }[] = [];
  S.c.forEach((c, i) => { const m = S.ma21[i]; if (m != null && adrPct > 0) out.push({ i, d: S.d[i]!, v: (c - m) / (m * adrPct / 100) }); });
  return out;
}
export const pctile = (xs: number[], v: number) => (xs.length ? Math.round((100 * xs.filter((x) => x <= v).length) / xs.length) : null);
export const quantile = (xs: number[], q: number) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.floor(q * s.length))]! : 0; };

export const FORENSIC_WORDS: Record<string, string> = {
  BETA_FLUSH: "Market-linked decline: its fall resembles the market's; the cause is not confirmed.",
  RETAIL_SHAKEOUT: "Retail shakeout: small tickets and low delivery sold; big players did not.",
  DISTRIBUTION: "Distribution: big players were selling into the fall.",
  MIXED: "Mixed: no single cause stands out.",
};
