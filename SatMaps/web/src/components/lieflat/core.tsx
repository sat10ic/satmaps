/* Shared lieflat layer for the React ports.
   Source: ~/.claude/skills/lieflat-charts/mono-tokens.js (INK/PAPER/MUTED/FAINT/GRID, 7-level ladder, rnd, pol, obsReveal, MOTION)
   + SKILL.md 6.5 "custom palette": the palette roles below are the brutalist tokens (theme/tokens.css), HERO = Electric Blue (--signal).
   Everything is a CSS variable, so a light/dark switch needs no re-render. */
import { Fragment, useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type MouseEvent, type ReactNode } from "react";
import "./lf.css";

export const INK = "var(--text)", PAPER = "var(--card)", MUTED = "var(--text-muted)", FAINT = "var(--grey-4)", GRID = "var(--hair)", HERO = "var(--text)";
/* lieflat L[] (7 levels, darkest = most important). In the dark theme the same variables invert, so level 0 is always the most important. */
export const LADDER = ["var(--text)", "var(--text-2)", "var(--grey-5)", "var(--grey-4)", "var(--grey-3)", "var(--grey-2)", "var(--grey-1)"] as const;
export const LAD5 = [LADDER[0], LADDER[1], LADDER[3], LADDER[4], LADDER[5]] as const;
/* deterministic pseudo-random (mono-tokens.js rnd): a refresh must look identical */
export const rnd = (i: number, k: number) => Math.abs(((i * 73856093) ^ (k * 19349663)) % 1000) / 1000;
export const D2R = Math.PI / 180;
export const pol = (cx: number, cy: number, r: number, deg: number): [number, number] => [cx + r * Math.cos(deg * D2R), cy + r * Math.sin(deg * D2R)];
export const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
export const MON3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const dmon = (d: string) => `${Number(d.slice(8, 10))} ${MON3[Number(d.slice(5, 7)) - 1]}`;
/* up / down text: a sign and a glyph always travel with the colour (colour-blind rule) */
export const sgnGlyph = (v: number) => (v > 0 ? "▲" : v < 0 ? "▼" : "■");
export const signed = (v: number | null | undefined, d = 1, suffix = "") => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}${suffix}`);

/* props for a clickable mark: keyboard + pointer, and it opts out of the chart-level click-to-replay */
export const act = (f: () => void) => ({ role: "button", tabIndex: 0, "data-lf-hit": "1", onClick: (e: MouseEvent) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });

/* Card anatomy (SKILL.md section 2): conclusion title, subtitle = legend · time range, chart, small uppercase source line. */
export function ChartCard({ id, title, sub, src, children, flush, className = "" }: { id: string; title: ReactNode; sub?: ReactNode; src?: ReactNode; children: ReactNode; flush?: boolean; className?: string }) {
  return (
    <figure className={"lf-card" + (flush ? " is-flush" : "") + (className ? " " + className : "")} data-lf={id}>
      <h3 className="lf-title">{title}</h3>
      {sub != null && <div className="lf-sub">{sub}</div>}
      {children}
      {src != null && <div className="lf-src">{src}</div>}
    </figure>
  );
}

/* LfChart = obsReveal: measures the width, plays the entrance only once the chart scrolls into view, a click on empty chart replays it
   (marks with data-lf-hit keep their own click). Children get the measured pixel width, so 1 SVG unit = 1 CSS px and text stays at 11px. */
export function LfChart({ children, replay = true, fixedWidth, className = "", style, label }: { children: (w: number) => ReactNode; replay?: boolean; fixedWidth?: number; className?: string; style?: CSSProperties; label?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(fixedWidth ?? 0); const [inView, setIn] = useState(false); const [k, setK] = useState(0);
  useEffect(() => {
    const el = ref.current; if (!el) return;
    const ro = new ResizeObserver(() => { if (fixedWidth == null) setW(Math.round(el.clientWidth)); }); ro.observe(el); if (fixedWidth == null) setW(Math.round(el.clientWidth));
    const io = new IntersectionObserver((es) => { if (es[0]?.isIntersecting) { setIn(true); io.disconnect(); } }, { threshold: 0.12 }); io.observe(el);
    return () => { ro.disconnect(); io.disconnect(); };
  }, [fixedWidth]);
  const again = (e: MouseEvent) => { if (!replay) return; if ((e.target as Element).closest?.("[data-lf-hit]")) return; setK((x) => x + 1); };
  return (
    <div ref={ref} className={"lf-chart" + (inView ? " is-in" : "") + (className ? " " + className : "")} style={style} onClick={again} aria-label={label}>
      {w > 0 && <Fragment key={k}>{children(w)}</Fragment>}
    </div>
  );
}

/* Hover / pin readout: a small ink-framed label drawn inside the SVG. Only for marks backed by a real record. */
export function Readout({ x, y, lines, w, h }: { x: number; y: number; lines: string[]; w: number; h: number }) {
  const bw = Math.max(...lines.map((l) => l.length)) * 6.8 + 14, bh = lines.length * 14 + 8;
  const bx = clamp(x + 10 > w - bw ? x - bw - 10 : x + 10, 0, Math.max(0, w - bw)), by = clamp(y - bh / 2, 0, Math.max(0, h - bh));
  return (
    <g className="lf-readout" pointerEvents="none">
      <rect x={bx} y={by} width={bw} height={bh} />
      {lines.map((l, i) => <text key={i} x={bx + 7} y={by + 16 + i * 14}>{l}</text>)}
    </g>
  );
}
