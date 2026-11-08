/* Fit by construction: show only the rows that fit inside a card whose height is fixed by the one-screen grid (COMMAND must never scroll or clip a half row). `off` (a reader-chosen "show all") skips the fitting.
   Rows keep their priority order; the ones below the card's bottom edge get the `hidden` attribute (css: [hidden] { display: none }). Returns how many rows are shown (at least `min`). */
import { useLayoutEffect, useRef, useState, type RefObject } from "react";

export function useFitRows<C extends HTMLElement, L extends HTMLElement>(total: number, rowClass: string, min: number, deps: unknown[], reserve = 34, off = false): { cardRef: RefObject<C | null>; listRef: RefObject<L | null>; shown: number } {
  const cardRef = useRef<C>(null), listRef = useRef<L>(null); const [shown, setShown] = useState(total);
  useLayoutEffect(() => {
    const card = cardRef.current, list = listRef.current; if (!card || !list) return;
    const fit = () => {
      const kids = [...list.children].filter((k) => k.classList.contains(rowClass)) as HTMLElement[]; kids.forEach((k) => { k.hidden = false; });
      if (off) { setShown((p) => (p === kids.length ? p : kids.length)); return; } /* expanded by the reader: every row is shown, the list scrolls inside its card */
      const limit = card.getBoundingClientRect().bottom - reserve /* room for the footer line + card padding */; let n = 0, over = false;
      for (const k of kids) { if (over || (n >= min && k.getBoundingClientRect().bottom > limit)) { over = true; k.hidden = true; } else n++; }
      setShown((p) => (p === n ? p : n));
    };
    fit(); const ro = new ResizeObserver(fit); ro.observe(card); return () => ro.disconnect();
  }, [total, rowClass, min, reserve, off, ...deps]); // eslint-disable-line react-hooks/exhaustive-deps
  return { cardRef, listRef, shown };
}
