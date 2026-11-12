/** Tile row for the clean look (12 Nov 2026): the screen's own headline numbers, first thing on the page.
 *  A block publishes its tile from the values it has already computed (useTile), so a tile can never disagree with its block.
 *  The row is hidden in the classic look by CSS (screen-cards.css). */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
/** label + sub explain the number on hover; the face shows `short` (two words), the value and, for a share, "/unit" (word budget: 180 a face) */
export interface TileSpec { label: string; short?: string; value: string; unit?: string; sub: string; tone?: "teal" | "amber" | "ink" }
const SetCtx = createContext<((k: string, t: TileSpec | null) => void) | null>(null);
const GetCtx = createContext<Record<string, TileSpec>>({});

export function TilesProvider({ children }: { children: ReactNode }) {
  const [tiles, setTiles] = useState<Record<string, TileSpec>>({});
  const set = useCallback((k: string, t: TileSpec | null) => setTiles((p) => { if (JSON.stringify(p[k] ?? null) === JSON.stringify(t)) return p; const n = { ...p }; if (t) n[k] = t; else delete n[k]; return n; }), []);
  return <SetCtx.Provider value={set}><GetCtx.Provider value={tiles}>{children}</GetCtx.Provider></SetCtx.Provider>;
}
/** publish (or withdraw, with null) one tile; a no-op outside a TilesProvider */
export function useTile(key: string, spec: TileSpec | null): void {
  const set = useContext(SetCtx), sig = JSON.stringify(spec);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { set?.(key, spec); }, [set, key, sig]);
}
/** `specs` = tiles handed in by a parent that already holds the values; otherwise the row reads what blocks published */
export function TileRow({ order, el, specs }: { order: string[]; el: string; specs?: Record<string, TileSpec | null> }) {
  const ctx = useContext(GetCtx), tiles = (specs ?? ctx) as Record<string, TileSpec | null | undefined>, list = useMemo(() => order.filter((k) => tiles[k]), [order, tiles]);
  if (!list.length) return null;
  return (
    <div className="sct" data-el={el} data-n={list.length} style={{ ["--sct-n" as string]: list.length }}>
      {list.map((k) => { const t = tiles[k]!; return (
        <div key={k} className={`sct-t is-${t.tone ?? "ink"}`} data-tile={k} data-value={t.value} title={`${t.label}: ${t.value}${t.unit ? ` of ${t.unit}` : ""}. ${t.sub}`}>
          <span className="sct-l" data-share="label">{t.short ?? t.label}</span>
          <b className="sct-v">{t.value}{t.unit && <small>/{t.unit}</small>}</b>
        </div>); })}
    </div>);
}
