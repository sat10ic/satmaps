/* Dashboard layer for every screen (11 Nov 2026, owner: "a dashboard, not a report").
   1. One styled tooltip for the whole app: any element with a native title="" gets the same readout the DESK uses, on hover
      and on keyboard focus. The native title is moved to data-dk-tip on first hover so the browser's own grey box never shows.
      Text is inserted with textContent only. Lines split on newlines and " · "; the first piece is the heading.
   2. Motion switch: entrance and grow animations (dash-skin.css) run only under :root[data-motion="on"]; automated browsers and
      prefers-reduced-motion get the finished state at once, so checks and captures never read a half-drawn chart.
   Display only: it adds no number and changes none. */
import { useEffect } from "react";
import "./dash-skin.css";

const SKIP = "input, textarea, select, option, [data-el='DK-TIP'], .dk-tip, [data-no-tip]";

export function AutoTips() {
  useEffect(() => {
    const root = document.documentElement;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches === true;
    root.dataset.motion = navigator.webdriver || reduce ? "off" : "on";

    const box = document.createElement("div");
    box.className = "dk-tip dk-autotip"; box.setAttribute("role", "tooltip"); box.dataset.el = "DK-AUTOTIP"; box.hidden = true;
    document.body.appendChild(box);
    let cur: Element | null = null;

    const textOf = (el: Element): string | null => {
      const t = el.getAttribute("title");
      if (t && t.trim()) { el.setAttribute("data-dk-tip", t); el.removeAttribute("title"); if (!el.getAttribute("aria-description")) el.setAttribute("aria-description", t); }
      const v = el.getAttribute("data-dk-tip");
      return v && v.trim() ? v : null;
    };
    const find = (n: EventTarget | null): Element | null => {
      let el = n instanceof Element ? n : null;
      while (el && el !== document.body) {
        if (el.matches(SKIP)) return null;
        if (el.hasAttribute("title") || el.hasAttribute("data-dk-tip")) return el;
        el = el.parentElement;
      }
      return null;
    };
    const fill = (text: string) => {
      box.textContent = "";
      const lines = text.split(/\n+/).flatMap((l) => l.split(" · ")).map((s) => s.trim()).filter(Boolean).slice(0, 14);
      lines.forEach((l, i) => {
        const row = document.createElement(i === 0 && lines.length > 1 ? "b" : "span");
        if (i > 0 || lines.length === 1) row.className = "dk-tip-row";
        const em = document.createElement("em"); em.className = "is-sentence"; em.textContent = l;
        if (row.tagName === "B") row.textContent = l; else row.appendChild(em);
        box.appendChild(row);
      });
    };
    const place = (x: number, y: number) => {
      const w = box.offsetWidth || 260, h = box.offsetHeight || 80;
      box.style.left = `${Math.max(8, Math.min(x + 14, window.innerWidth - w - 8))}px`;
      box.style.top = `${Math.max(8, y + 18 + h > window.innerHeight ? y - h - 10 : y + 18)}px`;
    };
    const show = (el: Element, x: number, y: number) => {
      const t = textOf(el); if (!t) return;
      if (cur !== el) { cur = el; fill(t); box.hidden = false; }
      place(x, y);
    };
    const hide = () => { cur = null; box.hidden = true; };

    const over = (e: PointerEvent) => { const el = find(e.target); if (el) show(el, e.clientX, e.clientY); else if (cur) hide(); };
    const focusIn = (e: FocusEvent) => { const el = find(e.target); if (el) { const r = el.getBoundingClientRect(); show(el, r.left + r.width / 2, r.bottom); } };
    document.addEventListener("pointermove", over, { passive: true });
    document.addEventListener("pointerleave", hide, true);
    document.addEventListener("focusin", focusIn);
    document.addEventListener("focusout", hide);
    document.addEventListener("scroll", hide, { passive: true, capture: true });
    document.addEventListener("keydown", hide);
    return () => {
      document.removeEventListener("pointermove", over); document.removeEventListener("pointerleave", hide, true);
      document.removeEventListener("focusin", focusIn); document.removeEventListener("focusout", hide);
      document.removeEventListener("scroll", hide, true); document.removeEventListener("keydown", hide);
      box.remove();
    };
  }, []);
  return null;
}
