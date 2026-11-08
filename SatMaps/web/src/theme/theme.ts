/* Theme access for code that cannot use a CSS variable directly.
   Tv = "var(--token)" strings: valid in SVG attributes, inline styles and Observable Plot (it accepts var()), and they follow a theme switch with no re-render.
   Tc = resolved colours read at access time: for ECharts (it needs real colour values). They are correct for whichever theme is active when a chart is built.
   The theme itself is the data-theme attribute on <html>, remembered in localStorage. */
import { useSyncExternalStore } from "react";

export type ThemeName = "light" | "dark";
const KEY = "satmaps-theme";
const listeners = new Set<() => void>();
let version = 0;

const read = (name: string, fallback = "#888888") => {
  if (typeof document === "undefined") return fallback;
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
};

export function currentTheme(): ThemeName {
  if (typeof document === "undefined") return "light";
  const a = document.documentElement.getAttribute("data-theme");
  if (a === "dark" || a === "light") return a;
  try { return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"; } catch { return "light"; }
}

export function initTheme() {
  try { const s = localStorage.getItem(KEY); if (s === "dark" || s === "light") document.documentElement.setAttribute("data-theme", s); } catch { /* storage blocked: follow the system setting */ }
}
export function setTheme(t: ThemeName) {
  document.documentElement.setAttribute("data-theme", t);
  try { localStorage.setItem(KEY, t); } catch { /* ignore */ }
  version++; listeners.forEach((l) => l());
}
export const toggleTheme = () => setTheme(currentTheme() === "dark" ? "light" : "dark");
/* Changes on every switch. Screens that build chart options key on it so they rebuild with the new palette. */
export function useThemeVersion(): number {
  return useSyncExternalStore((cb) => { listeners.add(cb); return () => listeners.delete(cb); }, () => version, () => 0);
}

export const Tv = {
  page: "var(--page)", card: "var(--card)", sunken: "var(--sunken)", hair: "var(--hair)", hairStrong: "var(--hair-strong)",
  text: "var(--text)", text2: "var(--text-2)", muted: "var(--text-muted)", onSolid: "var(--on-solid)", onSignal: "var(--on-solid)",
  /* BLUE LAW (UX v2 s2.3): data blue is allowed only inside [data-act="1"]; the data palette aliases below resolve to ink. */
  signal: "var(--text)", signalTint: "var(--sunken)", up: "var(--up)", upMark: "var(--up-mark)", upTint: "var(--up-tint)", down: "var(--down)", downTint: "var(--down-tint)",
  amber: "var(--amber)", amberTint: "var(--amber-tint)", sky: "var(--sky)", skyInk: "var(--text)", skyTint: "var(--sunken)", plum: "var(--plum)", cactus: "var(--cactus)", peach: "var(--peach)",
  g1: "var(--grey-1)", g2: "var(--grey-2)", g3: "var(--grey-3)", g4: "var(--grey-4)", g5: "var(--grey-5)",
  ui: '"Space Grotesk", "Public Sans", system-ui, sans-serif', mono: '"IBM Plex Mono", ui-monospace, Consolas, monospace',
} as const;

/* Resolved colours for ECharts. Getters, so they track the active theme. */
export const Tc = {
  get page() { return read("--page"); }, get card() { return read("--card"); }, get sunken() { return read("--sunken"); },
  get hair() { return read("--hair"); }, get hairStrong() { return read("--hair-strong"); },
  get text() { return read("--text"); }, get text2() { return read("--text-2"); }, get muted() { return read("--text-muted"); },
  get onSolid() { return read("--on-solid"); }, get signal() { return read("--text"); },
  get up() { return read("--up-mark"); }, get upInk() { return read("--up"); }, get down() { return read("--down"); },
  get amber() { return read("--amber"); }, get sky() { return read("--sky"); }, get skyInk() { return read("--text"); }, get plum() { return read("--plum"); },
  get skyTint() { return read("--sunken"); }, get upTint() { return read("--up-tint"); }, get downTint() { return read("--down-tint"); }, get amberTint() { return read("--amber-tint"); },
  get g1() { return read("--grey-1"); }, get g2() { return read("--grey-2"); }, get g3() { return read("--grey-3"); }, get g4() { return read("--grey-4"); }, get g5() { return read("--grey-5"); },
  get shadow() { return read("--shadow-overlay"); },
  ui: '"Space Grotesk", "Public Sans", system-ui, sans-serif', mono: '"IBM Plex Mono", ui-monospace, Consolas, monospace',
};

/* One ECharts theme, built from tokens. Registered by EChart before each init. */
export function echartsTheme() {
  return {
    color: [Tc.sky, Tc.text, Tc.up, Tc.down, Tc.g4], backgroundColor: "transparent",
    textStyle: { fontFamily: Tc.mono, color: Tc.text, fontSize: 11 },
    categoryAxis: { axisLine: { lineStyle: { color: Tc.text, width: 1.5 } }, axisTick: { show: false }, axisLabel: { color: Tc.muted }, splitLine: { show: false } },
    valueAxis: { axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: Tc.muted }, splitLine: { lineStyle: { color: Tc.hair } } },
    tooltip: { backgroundColor: Tc.card, borderColor: Tc.text, borderWidth: 2, textStyle: { color: Tc.text, fontFamily: Tc.mono, fontSize: 11 }, extraCssText: `border-radius:0;box-shadow:${Tc.shadow}` },
  };
}
export const TOOLTIP_CSS = "border-radius:0;box-shadow:var(--shadow-overlay)";

/* One Observable Plot style, built from tokens (CSS variables, so it follows the theme). */
export const plotStyle = { background: "transparent", color: "var(--text)", fontFamily: '"IBM Plex Mono", ui-monospace, Consolas, monospace', fontSize: "11px", overflow: "visible" } as const;
