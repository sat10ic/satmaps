/* PORT of lieflat catalogue F17 "Candlestick".
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "Six weeks of the token, candle by candle", block `// ════ F17 · candlestick ════`.
   Encoding kept from the template: NO red / green - a HOLLOW body (paper fill, ink ring) = closed up, a SOLID ink body = closed down; the wick is one hairline (stroke .7, mid grey)
   over the full high-low reach; a faint price grid of five hairlines with price labels at the left; the highest high and the lowest low are labelled with a halo; a floor of day ticks
   (every fifth taller) with spaced labels; bars fade in with a 30 ms stagger. OHLC are all real records, each body carries a <title>.
   Like the gallery (imperative DOM, el()/txt() helpers) this is built as a plain DOM builder, so the drawers' existing imperative panes (volume, constructive strip, footprint) can stack under it on
   the same x scale: x(i) = marginLeft + (i + 1) / (n + 1) * plotWidth, i.e. the Plot domain [-1, n] they already use.
   Adaptations: square corners (brutalist radius), optional moving-average lines (lightness ladder, direct labels), flat bands and rules for the plan levels (labelled at the right edge),
   up / down marks under the low (shape carries the direction, not hue), a crosshair + OHLC readout on hover (pointer on empty space replays nothing). Palette = brutalist tokens, Electric Blue = the one hero band. */
import { useEffect, useRef } from "react";
import "./lf.css";

export interface CandleBar { d: string; o: number; h: number; l: number; c: number }
export interface F17Rule { y: number; label: string; style: "solid" | "dash" | "dot" | "none"; col?: string; dy?: number; weight?: number }
export interface F17Opts {
  bars: CandleBar[]; width: number; height: number; ml?: number; mr?: number; mt?: number; mb?: number; yDomain?: [number, number];
  xTicks?: { i: number; t: string }[]; fmt?: (v: number) => string;
  lines?: { key: string; label: string; values: (number | null)[]; dash?: boolean; col?: string }[];
  bands?: { y0: number; y1: number; fill: string; stroke?: string; dash?: string; x0?: number }[];
  rules?: F17Rule[]; marks?: { i: number; kind: "up" | "down"; title: string }[]; tag?: { i: number; text: string }; headline?: string;
  extremes?: boolean; tip?: (i: number) => string[]; dayTicks?: boolean;
}
const NS = "http://www.w3.org/2000/svg";
type A = Record<string, string | number | undefined>;
const el = (p: Element, t: string, a: A = {}) => { const n = document.createElementNS(NS, t); for (const k in a) if (a[k] !== undefined) n.setAttribute(k, String(a[k])); p.appendChild(n); return n; };
const txt = (p: Element, a: A, s: string) => { const n = el(p, "text", a); n.textContent = s; return n; };
const tipEl = (n: Element, s: string) => { const t = document.createElementNS(NS, "title"); t.textContent = s; n.appendChild(t); };

export function candlestickEl(o: F17Opts): HTMLDivElement {
  const { bars, width, height, ml = 52, mr = 150, mt = 14, mb = 22, fmt = (v: number) => `₹${Math.round(v)}` } = o;
  const host = document.createElement("div"); host.className = "lf-chart is-in"; host.style.width = `${width}px`;
  const svg = el(host, "svg", { width, height, viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": `Candlestick chart, ${bars.length} sessions: hollow body closed up, solid body closed down` }) as SVGSVGElement;
  const n = bars.length; if (!n) return host;
  const iw = width - ml - mr, base = height - mb;
  const lo0 = o.yDomain?.[0] ?? Math.min(...bars.map((b) => b.l)), hi0 = o.yDomain?.[1] ?? Math.max(...bars.map((b) => b.h));
  const Y = (v: number) => base - ((v - lo0) / (hi0 - lo0 || 1)) * (base - mt), X = (i: number) => ml + ((i + 1) / (n + 1)) * iw;
  const cw = (iw / (n + 1)) * 0.62;
  // price grid, template style: five faint hairlines with labels
  /* the highest high and the lowest low are labelled on their own bars (below): an axis label that would print the very same text is left out, so no price shows twice */
  const exLab = new Set(o.extremes !== false && n > 6 ? [fmt(Math.max(...bars.map((b) => b.h))), fmt(Math.min(...bars.map((b) => b.l)))] : []);
  for (let g = 0; g <= 4; g++) { const v = lo0 + (g / 4) * (hi0 - lo0); el(svg, "line", { x1: ml - 4, x2: ml + iw + 4, y1: Y(v), y2: Y(v), stroke: "var(--hair)", "stroke-width": 0.8, class: "lf-fade" }); if (!exLab.has(fmt(v))) txt(svg, { x: ml - 8, y: Y(v) + 4, "font-size": 11, fill: "var(--text-muted)", "text-anchor": "end", class: "lf-fade" }, fmt(v)); }
  (o.bands ?? []).forEach((b) => { const x0 = b.x0 != null ? X(b.x0) : ml, y0 = Y(Math.max(b.y0, b.y1)), y1 = Y(Math.min(b.y0, b.y1)); el(svg, "rect", { x: x0, y: y0, width: ml + iw - x0, height: Math.max(1, y1 - y0), fill: b.fill, stroke: b.stroke ?? "none", "stroke-width": b.stroke ? 1 : 0, "stroke-dasharray": b.dash, class: "lf-fade" }); });
  const labs: { y0: number; y: number; text: string; col: string; bold: boolean }[] = [];
  (o.lines ?? []).forEach((ln) => {
    let d = "", pen = false; ln.values.forEach((v, i) => { if (v == null || i >= n) { pen = false; return; } d += `${pen ? " L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; });
    if (d) el(svg, "path", { d, fill: "none", stroke: ln.col ?? "var(--grey-5)", "stroke-width": 1.2, "stroke-dasharray": ln.dash ? "4 3" : undefined, class: "lf-fade" });
    let j = ln.values.length - 1; while (j > 0 && ln.values[j] == null) j--; const lv = ln.values[j]; if (lv != null && j < n && ln.label) labs.push({ y0: Y(lv) + 4, y: Y(lv) + 4, text: ln.label, col: ln.col && ln.col !== "var(--text-2)" ? ln.col : "var(--text-muted)", bold: false });
  });
  (o.rules ?? []).forEach((r) => {
    if (r.style !== "none") el(svg, "line", { x1: ml, x2: ml + iw, y1: Y(r.y), y2: Y(r.y), stroke: r.col ?? "var(--text)", "stroke-width": r.weight ?? 1.3, "stroke-dasharray": r.style === "dash" ? "5 3" : r.style === "dot" ? "1.5 3" : undefined, class: "lf-fade" });
    labs.push({ y0: Y(r.y) + 4 + (r.dy ?? 0), y: Y(r.y) + 4 + (r.dy ?? 0), text: r.label, col: r.col ?? "var(--text)", bold: true });
  });
  /* right-edge labels are de-collided: sorted by height and pushed apart to at least 14 px, with a hairline leader back to the level when a label had to move */
  { const GAP = 14, top = mt + 4, bot = height - mb; labs.sort((a, b) => a.y - b.y);
    labs.forEach((l, i) => { if (i === 0) l.y = Math.max(top, l.y); else l.y = Math.max(l.y, labs[i - 1]!.y + GAP); });
    for (let i = labs.length - 1; i >= 0; i--) { const lim = i === labs.length - 1 ? bot : labs[i + 1]!.y - GAP; if (labs[i]!.y > lim) labs[i]!.y = lim; }
    labs.forEach((l) => { if (Math.abs(l.y - l.y0) > 3) el(svg, "line", { x1: ml + iw, x2: ml + iw + 4, y1: l.y0 - 4, y2: l.y - 4, stroke: l.col, "stroke-width": 0.8, class: "lf-fade" });
      txt(svg, { x: ml + iw + 6, y: l.y, "font-size": 11, "font-weight": l.bold ? 700 : 500, fill: l.col, class: "lf-fade" }, l.text); }); }
  let hiI = 0, loI = 0; bars.forEach((b, i) => { if (b.h > bars[hiI]!.h) hiI = i; if (b.l < bars[loI]!.l) loI = i; });
  bars.forEach((b, i) => {
    const cx = X(i), up = b.c >= b.o, yT = Y(Math.max(b.o, b.c)), yB = Y(Math.min(b.o, b.c)), dly = `${Math.min(1.2, i * 0.012)}s`;
    el(svg, "line", { x1: cx, x2: cx, y1: Y(b.h), y2: Y(b.l), stroke: "var(--grey-5)", "stroke-width": 0.9, class: "lf-fade", style: `animation-delay:${dly}` });
    const body = el(svg, "rect", { x: cx - cw / 2, y: yT, width: cw, height: Math.max(2, yB - yT), ...(up ? { fill: "var(--card)", stroke: "var(--text)", "stroke-width": 1.1 } : { fill: "var(--text)" }), class: "lf-fade", style: `animation-delay:${dly}` });
    tipEl(body, `${b.d}  open ${fmt(b.o)} · high ${fmt(b.h)} · low ${fmt(b.l)} · close ${fmt(b.c)} · ${up ? "closed up (hollow)" : "closed down (solid)"}`);
  });
  if (o.extremes !== false && n > 6) {
    txt(svg, { x: X(hiI), y: Y(bars[hiI]!.h) - 7, "font-size": 11, "font-weight": 800, fill: "var(--text)", "text-anchor": "middle", class: "lf-fade lf-halo" }, fmt(bars[hiI]!.h));
    txt(svg, { x: X(loI), y: Y(bars[loI]!.l) + 14, "font-size": 11, "font-weight": 800, fill: "var(--grey-5)", "text-anchor": "middle", class: "lf-fade lf-halo" }, fmt(bars[loI]!.l));
  }
  (o.marks ?? []).forEach((m) => { const b = bars[m.i]; if (!b) return; const x = X(m.i), y = Y(b.l) + 12;
    const t = el(svg, "path", { d: m.kind === "up" ? `M${x - 4.5},${y + 4} L${x + 4.5},${y + 4} L${x},${y - 4} Z` : `M${x - 4.5},${y - 4} L${x + 4.5},${y - 4} L${x},${y + 4} Z`, fill: m.kind === "up" ? "var(--text)" : "var(--card)", stroke: "var(--text)", "stroke-width": 1, class: "lf-pop" }); tipEl(t, m.title); });
  if (o.tag && bars[o.tag.i]) txt(svg, { x: X(o.tag.i), y: Y(bars[o.tag.i]!.h) - (o.tag.i === hiI ? 22 : 12), "font-size": 11, "font-weight": 800, fill: "var(--text)", "text-anchor": "middle", class: "lf-fade lf-halo" }, o.tag.text);
  if (o.headline) txt(svg, { x: ml + iw, y: 10, "font-size": 12, "font-weight": 800, fill: "var(--text)", "text-anchor": "end", class: "lf-fade lf-halo" }, o.headline);
  // floor of day ticks + labels (template)
  el(svg, "line", { x1: ml - 4, x2: ml + iw + 4, y1: base + 4, y2: base + 4, stroke: "var(--hair)", "stroke-width": 0.9 });
  if (o.dayTicks !== false && n <= 130) for (let i = 0; i < n; i++) el(svg, "line", { x1: X(i), x2: X(i), y1: base + 4, y2: base + 4 - (i % 5 === 0 ? 5 : 2.5), stroke: "var(--grey-3)", "stroke-width": 0.6, class: "lf-fade" });
  (o.xTicks ?? []).forEach((t) => txt(svg, { x: X(t.i), y: height - 5, "font-size": 11, "font-weight": 600, fill: "var(--text-muted)", "text-anchor": "middle", class: "lf-fade" }, t.t));
  // hover: crosshair + OHLC readout, every bar is a real record
  const cross = el(svg, "line", { y1: mt, y2: base, stroke: "var(--text)", "stroke-width": 1, visibility: "hidden", "pointer-events": "none" });
  const ro = el(svg, "g", { class: "lf-readout", visibility: "hidden", "pointer-events": "none" }); const rr = el(ro, "rect", { height: 20 }); const rt: Element[] = [];
  const hit = el(svg, "rect", { x: ml, y: mt, width: iw, height: base - mt, fill: "transparent", style: "cursor:crosshair", "data-lf-hit": "1" });
  hit.addEventListener("mousemove", (e) => {
    const r = svg.getBoundingClientRect(); const i = Math.max(0, Math.min(n - 1, Math.round(((e.clientX - r.left - ml) / iw) * (n + 1) - 1))), b = bars[i]!;
    const L = [b.d, `O ${fmt(b.o)}  H ${fmt(b.h)}`, `L ${fmt(b.l)}  C ${fmt(b.c)}`, ...(o.tip?.(i) ?? [])];
    rt.forEach((t) => t.remove()); rt.length = 0; L.forEach((s, k) => rt.push(txt(ro, { x: 7, y: 16 + k * 14 }, s)));
    const bw = Math.max(...L.map((s) => s.length)) * 6.8 + 14, bh = L.length * 14 + 8, x = X(i); const bx = x + 10 + bw > width ? x - bw - 10 : x + 10;
    rr.setAttribute("width", String(bw)); rr.setAttribute("height", String(bh)); ro.setAttribute("transform", `translate(${bx},${mt + 4})`);
    cross.setAttribute("x1", String(x)); cross.setAttribute("x2", String(x)); cross.setAttribute("visibility", "visible"); ro.setAttribute("visibility", "visible");
  });
  hit.addEventListener("mouseleave", () => { cross.setAttribute("visibility", "hidden"); ro.setAttribute("visibility", "hidden"); });
  return host;
}

/* React wrapper: mounts the DOM builder; rebuilds when the options change. */
export function F17Candlestick(o: F17Opts) {
  const ref = useRef<HTMLDivElement>(null); const key = JSON.stringify([o.bars.length, o.bars[o.bars.length - 1]?.d, o.width, o.height, o.rules, o.bands, o.marks, o.tag, o.headline, o.lines?.length]);
  useEffect(() => { const h = ref.current; if (!h) return; const c = candlestickEl(o); h.replaceChildren(c); return () => c.remove(); }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  return <div ref={ref} />;
}
