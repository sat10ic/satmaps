/* Imported first by main.tsx: applies the remembered theme before any module reads a colour. */
import { initTheme } from "./theme";
initTheme();

/* look (clean | classic), remembered with the desk's own key; ?desk=classic|clean overrides for one load. Applied before first paint. */
export function readLook(): "clean" | "classic" {
  try { const q = new URLSearchParams(window.location.search).get("desk"); if (q === "classic" || q === "clean") return q; return window.localStorage.getItem("satmaps.deskLook") === "classic" ? "classic" : "clean"; } catch { return "clean"; }
}
export function applyLook(v: "clean" | "classic", remember = false): void {
  document.documentElement.dataset.look = v;
  if (remember) { try { window.localStorage.setItem("satmaps.deskLook", v); } catch { /* memory only */ } }
}
applyLook(readLook());
