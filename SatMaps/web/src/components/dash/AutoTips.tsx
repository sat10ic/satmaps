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

    /* SVG marks carry their readout in a child <title>. Its text is moved to data-dk-tip on that <title> (and to aria-label on
       the mark when it has none) so the browser's own box does not show; if React later rewrites the text, the next hover moves it again. */
    const svgTitle = (el: Element): Element | null => { for (const c of Array.from(el.children)) if (c.tagName.toLowerCase() === "title") return c; return null; };
    const textOf = (el: Element): string | null => {
      const st = el instanceof SVGElement ? svgTitle(el) : null;
      if (st) {
        const raw = st.textContent ?? "";
        if (raw.trim()) { st.setAttribute("data-dk-tip", raw); st.textContent = ""; if (!el.getAttribute("aria-label")) el.setAttribute("aria-label", raw); }
        const v = st.getAttribute("data-dk-tip"); if (v && v.trim()) return v;
      }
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
        if (el instanceof SVGElement && el.tagName.toLowerCase() !== "svg" && svgTitle(el)) return el;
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

    /* 3. One watch list on every screen: any symbol button whose name is on tonight's conviction list (conviction.json focus or
          bench) gets a small green mark and, when it has no readout of its own, the watch-list line. Marks only; no rank changes. */
    let watch: Map<string, string> | null = null, timer = 0; const kind = new Map<string, string>();   // "1" watch or next in line, "stalk", "past"
    const markAll = () => {
      if (!watch || watch.size === 0) return;
      document.querySelectorAll<HTMLElement>("main button, main [role='button'] > b, .desk button").forEach((b) => {
        if (b.dataset.watch || b.closest("[data-el='D3-ROW'], .dkw, [data-el='D3-BENCH'], [data-el='S2-WATCH'], [data-el='DE-NAMES'], [data-el='D4-ORDER'], [data-el='DC-EDGE-DETAIL'], [data-el='DC-BENCH'], [data-el='DC-WATCHES'], [data-el='DC-STALK'], [data-el='DC-THEMES'], [data-el='DC-FOLLOW'], [data-el='DC-PAST'], [data-el='DC-TIMING'], [data-el='DESK-STRIP']")) return;
        const t = (b.textContent ?? "").trim(); const line = t.length >= 2 && t.length <= 14 ? watch!.get(t) : undefined;
        if (!line) return;
        b.dataset.watch = kind.get(t) ?? "1";
        if (!b.getAttribute("title") && !b.getAttribute("data-dk-tip")) b.setAttribute("data-dk-tip", `${t}\n${line}`);
      });
    };
    const schedule = () => { window.clearTimeout(timer); timer = window.setTimeout(markAll, 250); };
    /* 12 Nov: the same marks now cover three lists, and the hover carries the desk's verdict for that name on every screen:
       watch list / next in line (square), stalk list (ring), past its buy zone (amber square), plus where it closed since the list. */
    const get = (f: string) => fetch(`/data/${f}`).then((r) => (r.ok && !(r.headers.get("content-type") ?? "").includes("text/html") ? r.json() : null)).catch(() => null);
    type CR = { s: string; score: number; trigger: number; max_buy: number; stop: number };
    Promise.all([get("conviction.json"), get("stalk.json"), get("followup.json")]).then(([cv, sk, fu]: [{ focus?: CR[]; bench?: CR[]; past_zone?: CR[] } | null, { stocks?: { s: string; score: number; trigger: number; below_adr: number; days_on_list: number; theme_state: string | null }[] } | null, { _meta?: { asof?: string }; rows?: { s: string; status: string; move_pct: number }[] } | null]) => {
      const m = new Map<string, string>(); const since = new Map((fu?.rows ?? []).map((r) => [r.s, ` · since the list: ${r.move_pct >= 0 ? "+" : "−"}${Math.abs(r.move_pct).toFixed(1)}%, ${r.status}`]));
      for (const r of sk?.stocks ?? []) { m.set(r.s, `On the stalk list, day ${r.days_on_list} · stalk score ${r.score} of 100 · ${r.below_adr} normal days under its trigger ${r.trigger}${r.theme_state ? ` · theme: ${r.theme_state}` : ""}${since.get(r.s) ?? ""}`); kind.set(r.s, "stalk"); }
      for (const r of cv?.past_zone ?? []) { m.set(r.s, `Closed past its buy zone · confidence ${r.score} of 100 · wait for a pullback into ${r.trigger}–${r.max_buy} · out below ${r.stop}${since.get(r.s) ?? ""}`); kind.set(r.s, "past"); }
      for (const r of [...(cv?.focus ?? []), ...(cv?.bench ?? [])]) { m.set(r.s, `On tonight's watch list · confidence ${r.score} of 100 · buy a strong close in ${r.trigger}–${r.max_buy} · out below ${r.stop}${since.get(r.s) ?? ""}`); kind.set(r.s, "1"); }
      if (m.size === 0) return;
      watch = m; markAll();
    });
    const mo = new MutationObserver(schedule);
    mo.observe(document.body, { childList: true, subtree: true });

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
      mo.disconnect(); window.clearTimeout(timer);
      box.remove();
    };
  }, []);
  return null;
}
