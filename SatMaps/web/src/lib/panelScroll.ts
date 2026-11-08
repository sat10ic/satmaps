/* Keyboard scrolling for open panels (2026-10-11). Panels are not focused when they open, so PageDown/Space/End went to the page
   behind (which is locked). While a [role=dialog] panel is open, these keys scroll the panel's own scroll box instead. Mouse wheel
   needs nothing here: CSS makes each .sm-drawer its own scroll box with overscroll-behavior: contain (today.css). */
const KEYS: Record<string, (h: number) => number | "top" | "end"> = {
  PageDown: (h) => h * 0.9, PageUp: (h) => -h * 0.9, " ": (h) => h * 0.9, ArrowDown: () => 60, ArrowUp: () => -60, Home: () => "top", End: () => "end",
};
function scroller(d: Element): HTMLElement | null {
  const all = [d, ...Array.from(d.querySelectorAll("*"))] as HTMLElement[];
  return all.find((e) => e.scrollHeight > e.clientHeight + 4 && /(auto|scroll)/.test(getComputedStyle(e).overflowY)) ?? null;
}
let installed = false;
export function installPanelScroll() {
  if (installed) return; installed = true;
  window.addEventListener("keydown", (ev) => {
    const f = KEYS[ev.key]; if (!f || ev.defaultPrevented || ev.altKey || ev.ctrlKey || ev.metaKey) return;
    const t = ev.target as HTMLElement | null;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    const dlg = Array.from(document.querySelectorAll("[role=dialog]")).pop(); if (!dlg) return;
    const sc = scroller(dlg); if (!sc || (t && sc.contains(t) && t !== sc && t.closest("[tabindex],a,button") && ev.key === " ")) return;
    const v = f(sc.clientHeight);
    sc.scrollTo({ top: v === "top" ? 0 : v === "end" ? sc.scrollHeight : sc.scrollTop + v });
    ev.preventDefault();
  });
}