/* LAB hub deep links: the hub sets an intent, the target screen opens the matching collapsed section on mount.
   The intent lives for 2 seconds and is not cleared on read, so React's double render in development cannot lose it. */
let intent: { k: string; t: number } | null = null;
export const setLabIntent = (k: string | null) => { intent = k ? { k, t: Date.now() } : null; };
export const takeLabIntent = (k: string): boolean => !!intent && intent.k === k && Date.now() - intent.t < 2000;
