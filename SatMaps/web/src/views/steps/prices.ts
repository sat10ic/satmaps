/* Closing prices for one stock on the step screens, ending as close to the engine's session as this copy allows.
   Order tried (first that holds data):
   1. bars/<S>.json (NSE daily file, raw closes) when it ends on the session;
   2. data_fresh/footprint/<S>.json (daily close-to-close % moves, cloud copy) when it ends on the session: closes rebuilt backwards
      from the engine's own close for that session (poly_read.json), p[t-1] = p[t] / (1 + ret[t] / 100); nothing else is invented;
   3. lib/bars loadBars (bars/, ipo_series/, ep_series/, rts_ohlc.json) real closes, which may end before the session (the face says so).
   null = no daily prices for the stock here. */
import { loadBars } from "@/lib/bars";
import type { Bars } from "./pictures/candles";

export interface Closes { closes: number[]; dates: string[]; source: string; last: string }
type SeriesFile = { d?: string[]; c?: number[] };
const get = async <T,>(u: string): Promise<T | null> => { try { const r = await fetch(u); if (!r.ok || (r.headers.get("content-type") ?? "").includes("text/html")) return null; return (await r.json()) as T; } catch { return null; } };
const cache = new Map<string, Promise<Closes | null>>();

export function rebuildCloses(strip: { d: string; ret: number | null }[], close: number): { d: string; c: number }[] {
  const out: { d: string; c: number }[] = []; let px = close;
  for (let i = strip.length - 1; i >= 0; i--) { out.unshift({ d: strip[i]!.d, c: px }); const r = strip[i]!.ret; if (r == null || !Number.isFinite(r) || r <= -99) break; px = px / (1 + r / 100); }
  return out;
}

export function loadCloses(sym: string, close: number, session: string, n = 120): Promise<Closes | null> {
  const key = `${sym}|${close}|${session}|${n}`; const hit = cache.get(key); if (hit) return hit;
  const p = (async (): Promise<Closes | null> => {
    const s = encodeURIComponent(sym);
    const b = await get<SeriesFile>(`/data/bars/${s}.json`);
    if (b?.d?.length && b.c?.length === b.d.length && b.d[b.d.length - 1] === session) return { closes: b.c.slice(-n), dates: b.d.slice(-n), source: "NSE daily file", last: session };
    const f = await get<{ strip?: { d: string; ret: number | null }[] }>(`/data_fresh/footprint/${s}.json`);
    if (f?.strip?.length && f.strip[f.strip.length - 1]!.d === session && Number.isFinite(close) && close > 0) {
      const r = rebuildCloses(f.strip, close).slice(-n); if (r.length >= 3) return { closes: r.map((x) => x.c), dates: r.map((x) => x.d), source: "rebuilt from daily % moves", last: session };
    }
    const set = await loadBars(sym, 0);
    if (set && set.kind === "ohlc" && set.bars.length >= 2) { const bs = set.bars.slice(-n); return { closes: bs.map((x) => x.c), dates: bs.map((x) => x.t), source: set.src.replace(/\.json$/, "").replace(/\/.*$/, " file"), last: bs[bs.length - 1]!.t }; }
    return null;
  })();
  cache.set(key, p); return p;
}

/* ---- daily candles (20 Nov 2026). Order tried: step_bars.json (tracked: tonight's shortlist stocks, adjusted for bonus and split days),
   data_fresh/candles/<S>.json (this copy: every stock of tonight's read, same builder), bars/<S>.json (raw NSE daily file) when it ends on the session.
   null = no candles for the stock here; the picture then falls back to the closing line and says so. */
type BarsFile = { d?: string[]; n?: number; o: number[]; h: number[]; l: number[]; c: number[]; v: number[] };
let stepBars: Promise<{ _meta?: { session?: string; dates?: string[] }; rows?: Record<string, BarsFile> } | null> | null = null;
const candleCache = new Map<string, Promise<Bars | null>>();
const okBars = (b: BarsFile | null | undefined, d: string[] | undefined, session: string) => !!b && !!d && d.length >= 2 && d.length === b.c.length && b.o.length === d.length && b.h.length === d.length && b.l.length === d.length && b.v.length === d.length && d[d.length - 1] === session;
export function loadCandles(sym: string, session: string): Promise<Bars | null> {
  const key = `${sym}|${session}`, hit = candleCache.get(key); if (hit) return hit;
  const p = (async (): Promise<Bars | null> => {
    stepBars ??= get("/data/step_bars.json"); const sb = await stepBars, r = sb?.rows?.[sym], cal = sb?._meta?.dates;
    if (r) { const d = r.d ?? (cal && r.n ? cal.slice(-r.n) : undefined); if (okBars(r, d, session)) return { d: d!, o: r.o, h: r.h, l: r.l, c: r.c, v: r.v, source: "NSE daily file, adjusted for splits and bonuses" }; }
    const s = encodeURIComponent(sym), f = await get<BarsFile & { session?: string }>(`/data_fresh/candles/${s}.json`);
    if (okBars(f, f?.d, session)) return { d: f!.d!, o: f!.o, h: f!.h, l: f!.l, c: f!.c, v: f!.v, source: "NSE daily file, adjusted for splits and bonuses" };
    const raw = await get<BarsFile>(`/data/bars/${s}.json`);
    if (okBars(raw, raw?.d, session)) return { d: raw!.d!, o: raw!.o, h: raw!.h, l: raw!.l, c: raw!.c, v: raw!.v, source: "NSE daily file, not adjusted for splits" };
    return null;
  })();
  candleCache.set(key, p); return p;
}
