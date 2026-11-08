/* NEW | CLASSIC toggle (3.4). Each redesigned chart keeps its old view one click away; NEW is the default. */
import { useCallback, useState, type KeyboardEvent, type ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import { readViewMode, writeViewMode, VIZ_MS, motionMs, type ViewMode } from "./vizCore";

export function useViewMode(id: string): [ViewMode, (m: ViewMode) => void] {
  const [mode, setMode] = useState<ViewMode>(() => readViewMode(id));
  const set = useCallback((m: ViewMode) => { setMode(m); writeViewMode(id, m); }, [id]);
  return [mode, set];
}

export function ViewToggle({ id, mode, onMode, label = "Chart view" }: { id: string; mode: ViewMode; onMode: (m: ViewMode) => void; label?: string }) {
  const opt = (m: ViewMode, text: string) => {
    const on = mode === m;
    const press = () => onMode(m);
    return (
      <span className={"viz-seg-opt" + (on ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={on} data-view={m}
        onClick={press} onKeyDown={(e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); press(); } }}>{text}</span>
    );
  };
  return (
    <span className="viz-seg" role="group" aria-label={`${label} for ${id}`} data-viz-toggle={id}>
      {opt("new", "NEW")}{opt("classic", "CLASSIC")}
    </span>
  );
}

/* Crossfades the two views (240 ms). Reduced motion swaps them instantly; the same information either way. */
export function ViewSwap({ mode, reduced, views }: { mode: ViewMode; reduced?: boolean; views: { new: ReactNode; classic: ReactNode } }) {
  const hook = useReducedMotion();
  const off = reduced ?? hook ?? false;
  return (
    <motion.div key={mode} className="viz-swap" data-view-active={mode}
      initial={off ? false : { opacity: 0 }} animate={{ opacity: 1 }}
      transition={{ duration: motionMs(VIZ_MS.fade, off) / 1000, ease: [0.16, 1, 0.3, 1] }}>
      {mode === "new" ? views.new : views.classic}
    </motion.div>
  );
}
