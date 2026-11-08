/* Focus mode (UX v2 section 2.6, key f): dim, never hide. Everything outside the current step or panel switches text to --ink-dim and charts to 40% saturation (CSS in theme/ux2.css,
   keyed on html[data-focus="1"] and the panel's data-focus-panel attribute). display:none and opacity under 1 on text are banned. Persists per viewer in localStorage satmaps.focus. */
export const FOCUS_KEY = "satmaps.focus";
type Store = Pick<Storage, "getItem" | "setItem">;
const def = (): Store | null => { try { return typeof window !== "undefined" ? window.localStorage : null; } catch { return null; } };

export function readFocus(storage: Store | null = def()): boolean { try { return storage?.getItem(FOCUS_KEY) === "1"; } catch { return false; } }
export function writeFocus(on: boolean, storage: Store | null = def()): void { try { storage?.setItem(FOCUS_KEY, on ? "1" : "0"); } catch { /* ignore */ } }
export function applyFocus(on: boolean, root: HTMLElement | undefined = typeof document !== "undefined" ? document.documentElement : undefined): void {
  if (!root) return; if (on) root.dataset.focus = "1"; else delete root.dataset.focus;
}
/* Toggle and report. A screen without a data-focus-panel has nothing to focus on: the state still flips (it persists) and the caller says so. */
export function toggleFocus(): { on: boolean; hasPanel: boolean } {
  const on = !readFocus(); writeFocus(on); applyFocus(on);
  return { on, hasPanel: typeof document !== "undefined" && !!document.querySelector("[data-focus-panel]") };
}
