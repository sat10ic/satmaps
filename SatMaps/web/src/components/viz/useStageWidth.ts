/* Measured width of a chart stage (ResizeObserver), with a fallback for the first paint and for server-side rendering.
   A callback ref, so the observer attaches whenever the element appears (a view can show a loading state first). */
import { useEffect, useState } from "react";

export function useStageWidth<T extends HTMLElement>(fallback: number): [(el: T | null) => void, number] {
  const [el, setEl] = useState<T | null>(null);
  const [w, setW] = useState(fallback);
  useEffect(() => {
    if (!el) return undefined;
    const measure = () => { const cw = Math.floor(el.clientWidth); if (cw > 0) setW(cw); };
    measure();
    if (typeof ResizeObserver === "undefined") return undefined;
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [el]);
  return [setEl, w];
}
