/* One hover bus per screen (3.6 M2 cluster and linked brushing). The hovered element publishes {groupId, members};
   every chart on the same screen reads it through useHoverGroup() and dims non-members. Clearing waits 120 ms to stop flicker. */
import { createContext, useCallback, useContext, useEffect, useMemo, useSyncExternalStore, type ReactNode } from "react";
import { VIZ_MS } from "./vizCore";

export interface HoverGroup { groupId: string | null; members: readonly string[] }
const EMPTY: HoverGroup = { groupId: null, members: [] };

export function createHoverBus() {
  let cur: HoverGroup = EMPTY;
  let clearTimer: ReturnType<typeof setTimeout> | null = null;
  const subs = new Set<() => void>();
  const notify = () => subs.forEach((f) => f());
  return {
    get: (): HoverGroup => cur,
    set(next: HoverGroup): void {
      if (clearTimer) { clearTimeout(clearTimer); clearTimer = null; }
      cur = next; notify();
    },
    clearAfter(ms: number): void {
      if (clearTimer) clearTimeout(clearTimer);
      clearTimer = setTimeout(() => { clearTimer = null; cur = EMPTY; notify(); }, ms);
    },
    subscribe(f: () => void): () => void { subs.add(f); return () => { subs.delete(f); }; },
  };
}
export type HoverBus = ReturnType<typeof createHoverBus>;

const Ctx = createContext<HoverBus | null>(null);

export function HoverGroupProvider({ children }: { children: ReactNode }) {
  const bus = useMemo(() => createHoverBus(), []);
  return <Ctx.Provider value={bus}>{children}</Ctx.Provider>;
}

/* Read the group under the pointer. Outside a provider it is always empty, so a chart still renders alone. */
export function useHoverGroup(): HoverGroup {
  const bus = useContext(Ctx);
  const noop = useCallback(() => () => undefined, []);
  return useSyncExternalStore(bus ? bus.subscribe : noop, () => (bus ? bus.get() : EMPTY), () => EMPTY);
}

/* Publisher: publish(groupId, members) sets the group at once; publish(null) clears after 120 ms unless another publish arrives first. */
export function useHoverPublisher(): (groupId: string | null, members?: readonly string[]) => void {
  const bus = useContext(Ctx);
  return useCallback((groupId, members = []) => {
    if (!bus) return;
    if (groupId == null) { bus.clearAfter(VIZ_MS.card); return; }
    bus.set({ groupId, members });
  }, [bus]);
}
