/* Structural-edge readings for a stock, shared by the COMMAND snipe table and the stock drawer.
   Sources: public/data/rs_quality.json (web/tools/rs_quality.py: is the leader's strength earned on buying days, or borrowed / spent?)
   and public/data/jlaw_edges.json (web/tools/jlaw_edges.py: how many support floors meet under the pullback, weekly-chart support).
   Both are PROVISIONAL and untested: a reading, never a gate. When a snipe/archetype payload already carries `rsQuality` / `confluence` (snipes.py wave 3) that field wins; the files fill in until then.
   Every loader answers null when the file is missing (the dev server answers a missing file with index.html and status 200, so each response is parsed as JSON before it is believed). */
import { useEffect, useState } from "react";
import type { SnipeEdgeFields } from "@/lib/snipes";
import { loadData } from "@/lib/freshData";

export interface RsQ { state: string | null; rs63?: number | null; rsFp?: number | null; rsFpEarned?: number | null; rsCons?: number | null; stretchPct?: number | null; why?: string | null }
export interface Confl { available?: boolean; count?: number | null; present?: string[]; text?: string | null; reason?: string | null }
export interface JRow { s: string; source?: string; confluence?: Confl | null; weekly?: { available?: boolean; present?: boolean; text?: string | null } | null }

async function json<T>(url: string): Promise<T | null> { try { const r = await fetch(url); if (!r.ok) return null; return (await r.json()) as T; } catch { return null; } }
let rsCache: Promise<Map<string, RsQ> | null> | null = null, jlCache: Promise<Map<string, JRow> | null> | null = null;
export function loadRsQuality() { rsCache ??= loadData<{ stocks?: Record<string, RsQ> }>("rs_quality.json").then((j) => (j?.stocks ? new Map(Object.entries(j.stocks)) : null)); return rsCache; }
export function loadJlaw() { jlCache ??= json<{ rows?: JRow[] }>("/data/jlaw_edges.json").then((j) => { if (!Array.isArray(j?.rows)) return null; const m = new Map<string, JRow>(); for (const r of j!.rows!) { const had = m.get(r.s); if (!had || (r.source === "snipes" && had.source !== "snipes")) m.set(r.s, r); } return m; }); return jlCache; }
function useLoaded<T>(load: () => Promise<T | null>): T | null { const [d, setD] = useState<T | null>(null); useEffect(() => { let live = true; void load().then((x) => live && setD(x)); return () => { live = false; }; }, [load]); return d; }
export const useRsQuality = () => useLoaded(loadRsQuality);
export const useJlaw = () => useLoaded(loadJlaw);

export const RSQ_WORD: Record<string, { word: string; warn?: boolean; tip: string }> = {
  FRESH_EARNED: { word: "Fresh-earned", tip: "Strong against all stocks, and most of that excess was earned on buying days, not stretched." },
  SPENT: { word: "Spent", warn: true, tip: "Strong, but already stretched far above its own average: much of the move is behind it." },
  BORROWED: { word: "Borrowed", warn: true, tip: "Strong, but the excess came on days without big-buyer footprint (borrowed from the market, not earned)." },
  LAGGARD: { word: "Laggard", tip: "Weak against all stocks over 3 months." },
};
/* the RS quality of one name: the payload's own field first, the file otherwise */
export function rsQualityOf(c: SnipeEdgeFields | undefined, file: RsQ | undefined): { state: string | null; word: string; warn: boolean; tip: string; rsFp: number | null } | null {
  const own = c?.rsQuality; let state: string | null = null, rsFp: number | null = file?.rsFp ?? null, why: string | null = file?.why ?? null;
  if (typeof own === "string") state = own; else if (own) { state = own.class ?? own.state ?? null; rsFp = own.rsFp ?? rsFp; why = own.why ?? why; }
  state ??= file?.state ?? null;
  if (!state) return null;
  const m = RSQ_WORD[state]; const word = m?.word ?? state.toLowerCase().replace(/_/g, "-").replace(/^./, (x) => x.toUpperCase());
  return { state, word, warn: !!m?.warn, tip: `${m?.tip ?? ""}${why ? ` ${why}.` : ""}${rsFp != null ? ` Share of the excess earned on buying days: ${Math.round(rsFp * 100)}%.` : ""} Provisional, untested: a reading, not a gate.`.trim(), rsFp };
}
/* the floors under the pullback: the payload's own confluence first, the file otherwise */
export function floorsOf(c: SnipeEdgeFields | undefined, row: JRow | undefined): { n: number | null; text: string; label: string } {
  const cf: Confl | null = c?.confluence ?? row?.confluence ?? null;
  const n = cf && (cf.available ?? true) && typeof cf.count === "number" ? cf.count : null;
  const text = cf?.text ?? cf?.reason ?? "";
  return { n, text: [text, row?.weekly?.text].filter(Boolean).join(" · "), label: n == null ? "" : n === 0 ? "No support" : `${n} ${n === 1 ? "support" : "supports"}` };
}

/* ---------------------------------------------------------------- theme state (public/data/theme_tells.json, web/tools/theme_tells.py: every threshold UNTESTED, only follow-through has evidence) */
export interface TTheme { lens?: string; name: string; tag?: string; exitMode?: string; exitRule?: string; exitWhy?: string; memberSyms?: string[]; silentSurge?: { flag?: boolean }; preRotation?: boolean; exitPressure?: { state?: string; on?: number; of?: number } }
let ttCache: Promise<Map<string, TTheme> | null> | null = null;
export function loadThemeTells() { ttCache ??= json<{ themes?: Record<string, TTheme> }>("/data/theme_tells.json").then((j) => (j?.themes ? new Map(Object.entries(j.themes)) : null)); return ttCache; }
export const useThemeTellsMap = () => useLoaded(loadThemeTells);
/* the state of the stock's theme in plain words, and what it means for the exit. The payload's own exitPlan (archetypes.py wave 3) wins when it carries the words. */
export function themeStateOf(m: Map<string, TTheme> | null, theme: string | undefined | null, sym: string, own?: { exitWhy?: string | null; themeState?: string | null; mode?: string | null } | null): { word: string; exit: string; tone: "warn" | "good" | "none"; tip: string; name: string } | null {
  const t = (theme && m?.get(`sub:${theme}`)) || [...(m?.values() ?? [])].find((x) => x.lens === "sub" && x.memberSyms?.includes(sym)) || null;
  if (!t && !own?.themeState) return null;
  const st = String(own?.themeState ?? t?.exitPressure?.state ?? "").toUpperCase(), tag = String(t?.tag ?? "").toUpperCase(), mode = String(own?.mode ?? t?.exitMode ?? "").toUpperCase();
  let word = "Neutral", exit = "normal exit rules", tone: "warn" | "good" | "none" = "none";
  if (st === "ROLLING_OVER") { word = "Rolling over"; exit = "take +1R fast"; tone = "warn"; }
  else if (t?.silentSurge?.flag) { word = "Bought quietly"; exit = "let it work"; tone = "good"; }
  else if (t?.preRotation) { word = "Warming up early"; exit = "normal exit rules"; tone = "good"; }
  else if (tag === "TRENDING") { word = "Trending"; exit = mode === "TIGHTEN" ? "tighten the stop, don't add" : "let it run"; tone = "good"; }
  else if (st === "EASING") { word = "Cooling"; exit = "tighten the stop, don't add"; tone = "warn"; }
  else if (tag === "FADE_PRONE") { word = "Fade-prone"; exit = "take +1R fast, buy pullbacks not highs"; tone = "warn"; }
  else if (tag === "INSUFFICIENT") { word = "Too few breakouts to judge"; exit = "normal exit rules"; }
  const name = t?.name ?? theme ?? "";
  return { word, exit, tone, name, tip: `${name ? name + ": " : ""}${own?.exitWhy ?? t?.exitWhy ?? t?.exitRule ?? "no exit note"}. Untested: a reading about the theme, never a gate.` };
}
