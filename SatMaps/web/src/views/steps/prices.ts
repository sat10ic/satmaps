/* Closing prices for one stock on the step screens, ending as close to the engine's session as this copy allows.
   Order tried (first that holds data):
   1. bars/<S>.json (NSE daily file, raw closes) when it ends on the session;
   2. data_fresh/footprint/<S>.json (daily close-to-close % moves, cloud copy) when it ends on the session: closes rebuilt backwards
      from the engine's own close for that session (poly_read.json), p[t-1] = p[t] / (1 + ret[t] / 100); nothing else is invented;
   3. lib/bars loadBars (bars/, ipo_series/, ep_series/, rts_ohlc.json) real closes, which may end before the session (the face says so).
   null = no daily prices for the stock here. */
import { loadBars } from "@/lib/bars";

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
