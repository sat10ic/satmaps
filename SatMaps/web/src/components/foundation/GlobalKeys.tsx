/* Global interaction layer (UX v2 section 2.5): the keyboard map, the toast, the L1 hover card and focus mode. Mounted once in App.
   Screen-local keys (n / N on TONIGHT, Esc on a drawer) are handled by the screen; this layer owns g+letter, f, p, j/k, /, [ ], 1-7 and ?. */
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { KEYMAP, ignoreKey, stepGo } from "@/lib/keys";
import { applyFocus, readFocus, toggleFocus } from "@/lib/focusMode";
import { toggleSymbol } from "@/lib/mylist";
import { hooks } from "@/lib/testhooks";

/* --- toast store --- */
let toastMsg: { id: number; text: string } | null = null; let toastId = 0; const toastSubs = new Set<() => void>();
export function toast(text: string) { toastMsg = { id: ++toastId, text }; toastSubs.forEach((f) => f()); }
const useToast = () => useSyncExternalStore((cb) => { toastSubs.add(cb); return () => toastSubs.delete(cb); }, () => toastMsg, () => null);

const rowsIn = () => [...document.querySelectorAll<HTMLElement>('[data-el$=".row"]')].filter((r) => r.offsetParent !== null);

export function GlobalKeys({ onNav }: { onNav: (tab: string) => void }) {
  const [help, setHelp] = useState(false);
  const g = useRef<number | null>(null); const hovered = useRef<HTMLElement | null>(null);
  useEffect(() => { applyFocus(readFocus()); }, []);
  useEffect(() => {
    const over = (e: MouseEvent) => { const t = (e.target as HTMLElement | null)?.closest?.<HTMLElement>("[data-sym]"); if (t) hovered.current = t; };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape" && help) { setHelp(false); return; }
      if (ignoreKey(e)) return;
      const s = stepGo(g.current, e.key, Date.now()); g.current = s.prefixAt;
      if (s.go) { e.preventDefault(); onNav(s.go); return; }
      if (s.consumed) { if (s.prefixAt) toast("g, then a letter: t m d a r c w e i s l h"); return; }
      switch (e.key) {
        case "?": e.preventDefault(); setHelp((v) => !v); return;
        case "f": { e.preventDefault(); const r = toggleFocus(); toast(r.on ? (r.hasPanel ? "Focus on: the rest is dimmed, not hidden" : "Focus on, but this screen has no single current panel") : "Focus off"); return; }
        case "p": {
          const row = (document.activeElement as HTMLElement | null)?.closest?.<HTMLElement>("[data-sym]") ?? hovered.current; const sym = row?.dataset.sym;
          if (!sym) { toast("p pins the row under the cursor: point at a name first"); return; }
          e.preventDefault(); toast(toggleSymbol(sym).toast); return;
        }
        case "j": case "k": {
          const rows = rowsIn(); if (!rows.length) return; e.preventDefault();
          const i = rows.findIndex((r) => r === document.activeElement || r.contains(document.activeElement));
          const n = e.key === "j" ? Math.min(rows.length - 1, i + 1) : Math.max(0, i < 0 ? 0 : i - 1); rows[n]?.focus(); return;
        }
        case "/": { const f = document.querySelector<HTMLInputElement>('input[type="search"], input[data-find]'); if (f) { e.preventDefault(); f.focus(); } else toast("No search box on this screen"); return; }
        case "[": case "]": window.dispatchEvent(new CustomEvent("satmaps:period", { detail: e.key === "[" ? -1 : 1 })); return;
        default: if (/^[1-7]$/.test(e.key)) window.dispatchEvent(new CustomEvent("satmaps:tab", { detail: Number(e.key) }));
      }
    };
    window.addEventListener("keydown", key); window.addEventListener("mouseover", over);
    return () => { window.removeEventListener("keydown", key); window.removeEventListener("mouseover", over); };
  }, [help, onNav]);
  return <><KeyMap open={help} onClose={() => setHelp(false)} /><ToastHost /><HoverLayer /></>;
}

export function KeyMap({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div className="km-scrim" onClick={onClose}>
      <div className="km" {...hooks("G-KEYS")} role="dialog" aria-modal="true" aria-label="Keyboard map" onClick={(e) => e.stopPropagation()}>
        <h2>Keys <button type="button" className="km-x" onClick={onClose} aria-label="Close the key map">Esc</button></h2>
        <dl>{KEYMAP.map(([k, d]) => <div key={k}><dt>{k}</dt><dd>{d}</dd></div>)}</dl>
      </div>
    </div>
  );
}

function ToastHost() {
  const t = useToast(); const [shown, setShown] = useState<string | null>(null);
  useEffect(() => { if (!t) return; setShown(t.text); const id = window.setTimeout(() => setShown(null), 2200); return () => window.clearTimeout(id); }, [t]);
  return shown ? <div className="toast" role="status" aria-live="polite">{shown}</div> : null;
}

/* L1 hover (section 2.5): 150 ms after the pointer rests on, or focus lands on, any element carrying data-hover. The text is an attribute, so it never sits in the face's text. */
function HoverLayer() {
  const [tip, setTip] = useState<{ text: string; x: number; y: number } | null>(null);
  const timer = useRef<number | undefined>(undefined);
  useEffect(() => {
    const show = (el: HTMLElement) => {
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => {
        const text = el.dataset.hover; if (!text) return; const r = el.getBoundingClientRect();
        setTip({ text, x: Math.max(8, Math.min(r.left, window.innerWidth - 480)), y: Math.min(r.bottom + 6, window.innerHeight - 140) });
      }, 150);
    };
    const hide = () => { window.clearTimeout(timer.current); setTip(null); };
    const on = (e: Event) => { const el = (e.target as HTMLElement | null)?.closest?.<HTMLElement>("[data-hover]"); if (el) show(el); };
    const off = (e: Event) => { const el = (e.target as HTMLElement | null)?.closest?.<HTMLElement>("[data-hover]"); if (el) hide(); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") hide(); };
    document.addEventListener("mouseover", on); document.addEventListener("focusin", on); document.addEventListener("mouseout", off); document.addEventListener("focusout", off); window.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mouseover", on); document.removeEventListener("focusin", on); document.removeEventListener("mouseout", off); document.removeEventListener("focusout", off); window.removeEventListener("keydown", esc); window.clearTimeout(timer.current); };
  }, []);
  return tip ? <div className="hv" role="tooltip" style={{ left: tip.x, top: tip.y }}>{tip.text.split("\n").map((l, i) => <div key={i}>{l}</div>)}</div> : null;
}
