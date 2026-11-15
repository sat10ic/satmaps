/* Daily bars for one symbol, from whatever this copy holds (12 Nov 2026).
   Order tried: bars/<S>.json (NSE daily file, web/tools/sync_bhav_followup.py), ipo_series/<S>.json, ep_series/<S>.json (both carry open/high/low/close/volume and the producer's own averages),
   rts_ohlc.json (30 names), then footprint/<S>.json (daily close-to-close returns only).
   kind "ohlc"   = real open/high/low/close from the NSE daily file.
   kind "closes" = bodies drawn from the prior close to the close; the day's high and low are NOT in this copy, so no wicks are drawn
                   and the chart says so. Nothing is invented: each body is the day's close-to-close move. */
export interface Bar { t: string; o: number; h: number; l: number; c: number; v: number | null }
export interface BarSet { kind: "ohlc" | "closes"; bars: Bar[]; avgs: { period: number; vals: (number | null)[]; own: boolean }[]; rs: (number | null)[] | null; src: string }

interface SeriesFile { d: string[]; o: number[]; h: number[]; l: number[]; c: number[]; v?: number[]; ma20?: (number | null)[]; ma21?: (number | null)[]; ma50?: (number | null)[]; rs?: (number | null)[] }
interface RtsFile { bars: Record<string, { t: string; o: number; h: number; l: number; c: number; v: number }[]> }

const getJson = async <T,>(url: string): Promise<T | null> => {
  try { const r = await fetch(url); if (!r.ok) return null; const ct = r.headers.get("content-type") ?? ""; if (ct.includes("text/html")) return null; return (await r.json()) as T; } catch { return null; }
};
let rtsP: Promise<RtsFile | null> | null = null;
const cache = new Map<string, Promise<BarSet | null>>();

/* simple average of the last n closes; null until n closes exist */
export function sma(closes: number[], n: number): (number | null)[] {
  let sum = 0; return closes.map((c, i) => { sum += c; if (i >= n) sum -= closes[i - n]!; return i >= n - 1 ? sum / n : null; });
}
const withAvgs = (bars: Bar[], own: { period: number; vals: (number | null)[] | undefined }[]): BarSet["avgs"] => {
  const closes = bars.map((b) => b.c), out: BarSet["avgs"] = [];
  for (const o of own) if (o.vals && o.vals.some((v) => typeof v === "number")) out.push({ period: o.period, vals: o.vals, own: true });
  for (const n of [20, 50]) if (!out.some((a) => Math.abs(a.period - n) <= 1) && closes.length >= n) out.push({ period: n, vals: sma(closes, n), own: false });
  return out.sort((a, b) => a.period - b.period);
};
const fromSeries = (j: SeriesFile, src: string): BarSet | null => {
  if (!j?.d?.length || !j.o || !j.h || !j.l || !j.c) return null;
  const bars = j.d.map((t, i) => ({ t, o: j.o[i]!, h: j.h[i]!, l: j.l[i]!, c: j.c[i]!, v: j.v?.[i] ?? null })).filter((b) => [b.o, b.h, b.l, b.c].every((x) => typeof x === "number" && Number.isFinite(x)));
  if (bars.length < 2) return null;
  const aligned = bars.length === j.d.length;
  return { kind: "ohlc", bars, avgs: withAvgs(bars, aligned ? [{ period: 20, vals: j.ma20 }, { period: 21, vals: j.ma21 }, { period: 50, vals: j.ma50 }] : []), rs: aligned && j.rs?.some((v) => typeof v === "number") ? j.rs : null, src };
};

export function loadBars(sym: string, last: number): Promise<BarSet | null> {
  const key = `${sym}|${last}`; const hit = cache.get(key); if (hit) return hit;
  const p = (async (): Promise<BarSet | null> => {
    const s = encodeURIComponent(sym);
    for (const dir of ["bars", "ipo_series", "ep_series"]) { const j = await getJson<SeriesFile>(`/data/${dir}/${s}.json`); const set = j ? fromSeries(j, `${dir}/${sym}.json`) : null; if (set) return set; }
    rtsP ??= getJson<RtsFile>("/data/rts_ohlc.json");
    const rb = (await rtsP)?.bars?.[sym];
    if (rb && rb.length >= 2) { const bars = rb.map((b) => ({ ...b })); return { kind: "ohlc", bars, avgs: withAvgs(bars, []), rs: null, src: "rts_ohlc.json" }; }
    /* fable: stays on the nightly footprint, not the fresh copy (lib/freshData): the closes are rebuilt backwards from the caller's nightly last price */
    const f = await getJson<{ strip?: { d: string; ret: number | null }[] }>(`/data/footprint/${s}.json`);
    if (!f?.strip?.length) return null;
    /* closes rebuilt backwards from the last price: p[t-1] = p[t] / (1 + ret[t] / 100) */
    const cl: { t: string; c: number }[] = []; let px = last;
    for (let i = f.strip.length - 1; i >= 0; i--) { cl.unshift({ t: f.strip[i]!.d, c: px }); const r = f.strip[i]!.ret; if (r == null || !Number.isFinite(r) || r <= -99) break; px = px / (1 + r / 100); }
    if (cl.length < 3) return null;
    const bars = cl.slice(1).map((x, i) => { const o = cl[i]!.c; return { t: x.t, o, h: Math.max(o, x.c), l: Math.min(o, x.c), c: x.c, v: null }; });
    return { kind: "closes", bars, avgs: withAvgs(bars, []), rs: null, src: `footprint/${sym}.json` };
  })();
  cache.set(key, p); return p;
}
