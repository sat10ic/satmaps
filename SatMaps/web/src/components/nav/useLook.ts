/* The app look (clean | classic) as the shell reads it: <html data-look>, set by theme/init.ts before first paint.
   Read here without importing theme/init (it runs at import). Re-renders the caller whenever data-look changes. */
import { useSyncExternalStore } from "react";

export type Look = "clean" | "classic";
const read = (): Look => (typeof document !== "undefined" && document.documentElement.dataset.look === "clean" ? "clean" : "classic");
function subscribe(cb: () => void): () => void {
  if (typeof MutationObserver === "undefined" || typeof document === "undefined") return () => {};
  const mo = new MutationObserver(cb); mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-look"] });
  return () => mo.disconnect();
}
export const useLook = (): Look => useSyncExternalStore(subscribe, read, () => "classic");

/* Switch the look for the whole app: remembered under the desk's key (satmaps.deskLook), any ?desk= override dropped from the
   address so the choice holds, then one reload so every screen renders its own branch for the new look.
   fable: a reload, not an in-place swap; screens pick their branch at render time and App owns their remount. */
export function switchLook(v: Look): void {
  if (read() === v) return;
  let kept = true;
  try { window.localStorage.setItem("satmaps.deskLook", v); } catch { kept = false; }
  document.documentElement.dataset.look = v;
  try {
    const u = new URL(window.location.href);
    if (kept) u.searchParams.delete("desk"); else u.searchParams.set("desk", v);   // storage blocked: the address carries the choice
    window.history.replaceState(window.history.state, "", u.toString());
  } catch { /* keep the address */ }
  window.location.reload();
}
