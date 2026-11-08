/* "My list": the names pinned for tomorrow (UX v2 section 2.5: p pins, max 5, toast "4 of 5"). Stored in localStorage key satmaps.mylist, every access wrapped in try/catch
   (private windows and blocked storage must not break the page). State is shared across components with a tiny external store. */
import { useSyncExternalStore } from "react";

export const MYLIST_KEY = "satmaps.mylist";
export const MAX_PINS = 5;

type Store = Pick<Storage, "getItem" | "setItem">;
const def = (): Store | null => { try { return typeof window !== "undefined" ? window.localStorage : null; } catch { return null; } };

export function loadPins(storage: Store | null = def()): string[] {
  try {
    const raw = storage?.getItem(MYLIST_KEY); if (!raw) return [];
    const v: unknown = JSON.parse(raw);
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string").slice(0, MAX_PINS) : [];
  } catch { return []; }
}
export function savePins(pins: string[], storage: Store | null = def()): void {
  try { storage?.setItem(MYLIST_KEY, JSON.stringify(pins.slice(0, MAX_PINS))); } catch { /* storage blocked: the pins live for this page only */ }
}

export interface PinResult { pins: string[]; ok: boolean; toast: string }
/* Pure: toggle one symbol. Pinning a sixth name is refused with a toast, never silently dropped. */
export function togglePin(pins: readonly string[], sym: string): PinResult {
  if (pins.includes(sym)) { const next = pins.filter((p) => p !== sym); return { pins: next, ok: true, toast: `${sym} unpinned · ${next.length} of ${MAX_PINS}` }; }
  if (pins.length >= MAX_PINS) return { pins: [...pins], ok: false, toast: `${MAX_PINS} of ${MAX_PINS} pinned: unpin one first` };
  const next = [...pins, sym];
  return { pins: next, ok: true, toast: `${sym} pinned · ${next.length} of ${MAX_PINS}` };
}

/* --- shared store --- */
let cur: string[] | null = null;
const subs = new Set<() => void>();
const get = (): string[] => (cur ??= loadPins());
export function pinsNow(): string[] { return get(); }
export function setPins(p: string[]) { cur = p.slice(0, MAX_PINS); savePins(cur); subs.forEach((f) => f()); }
export function resetPinsCache() { cur = null; subs.forEach((f) => f()); }
export function toggleSymbol(sym: string): PinResult { const r = togglePin(get(), sym); if (r.ok) setPins(r.pins); return r; }
export function usePins(): string[] { return useSyncExternalStore((cb) => { subs.add(cb); return () => subs.delete(cb); }, get, () => []); }
