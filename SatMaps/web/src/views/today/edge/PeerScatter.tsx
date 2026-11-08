/* SC5 · Peers scatter (NEW view), stock drawer. Spec: design/VISUAL_REDESIGN_SPEC_2026-11-01.md, SC5, 3.3 (emphasis scatter, label rule L), 3.4 (classic toggle), 3.6 (M1, M2, M4).
   Question: is this stock leading its industry, and is the industry with it? Answer in 3 seconds:
   - RS rank across the x axis (percentile = a rank, 100 = strongest), Trend Intensity up the y axis.
   - The stock is the one ink dot, labelled. Same sub-industry peers are dark grey, the rest of the industry light grey.
   - At most 6 peer labels. Labels that cannot fit are not drawn; their values are in the hover card.
   - Line above the chart: "k of n industry peers above their 50-day average".
   - Hover a legend item ("same sub-industry") and its members draw a 1 px ink hull.
   CLASSIC = the previous Plot scatter, passed in by the caller unchanged. Blue is not used here (blue is ACT only). */
import { useEffect, useRef, useState, type ReactNode, type RefObject } from "react";
import { placeLabels, ViewSwap, ViewToggle, useViewMode, type LabelIn } from "@/components/viz";
import "./PeerScatter.css";

export interface PeerPoint { s: string; rs: number; ti: number; inSub: boolean; above50: boolean | null }

export const PEER_LABEL_CAP = 6;
export const PC_HIT_R = 12; /* 24 px hit target, larger than the 3 px context marks (3.3) */
const ML = 40, MR = 14, MT = 14, MB = 40, H = 236, LABEL_W = 70; /* a 10-character NSE symbol at 11 px mono is about 66 px */
const MONO = "IBM Plex Mono, ui-monospace, monospace";

/* The labelled set (rule: the stock itself, then the same-sub-industry peers strongest on both axes, RS x TI). At most PEER_LABEL_CAP peers. */
export function peerLabelSet(points: PeerPoint[], self: string, cap = PEER_LABEL_CAP): string[] {
  const subs = points.filter((p) => p.inSub && p.s !== self).sort((a, b) => b.rs * b.ti - a.rs * a.ti || (a.s < b.s ? -1 : a.s > b.s ? 1 : 0));
  return [...(points.some((p) => p.s === self) ? [self] : []), ...subs.slice(0, cap).map((p) => p.s)];
}

/* Convex hull (Andrew's monotone chain). Fewer than 3 non-collinear points: no hull. */
export function convexHull(pts: [number, number][]): [number, number][] {
  const P = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const U = P.filter((p, i) => i === 0 || p[0] !== P[i - 1]![0] || p[1] !== P[i - 1]![1]);
  if (U.length < 3) return [];
  const cross = (o: [number, number], a: [number, number], b: [number, number]) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower: [number, number][] = [];
  for (const p of U) { while (lower.length >= 2 && cross(lower[lower.length - 2]!, lower[lower.length - 1]!, p) <= 0) lower.pop(); lower.push(p); }
  const upper: [number, number][] = [];
  for (const p of [...U].reverse()) { while (upper.length >= 2 && cross(upper[upper.length - 2]!, upper[upper.length - 1]!, p) <= 0) upper.pop(); upper.push(p); }
  const hull = [...lower.slice(0, -1), ...upper.slice(0, -1)];
  return hull.length >= 3 ? hull : [];
}

/* measured width of the chart box (ResizeObserver); 0 before the first measure, so the caller falls back to a fixed width */
function useElWidth(ref: RefObject<HTMLDivElement | null>, dep: unknown): number {
  const [w, setW] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setW(el.clientWidth));
    ro.observe(el);
    setW(el.clientWidth);
    return () => ro.disconnect();
  }, [dep]); // eslint-disable-line react-hooks/exhaustive-deps
  return w;
}

export function PeerScatter({ points, self, subName, subN, above, classic }: { points: PeerPoint[]; self: string; subName: string; subN?: number; above: { k: number; n: number }; classic: ReactNode }) {
  const plottedSub = points.filter((p) => p.inSub).length, totalSub = Math.max(subN ?? plottedSub, plottedSub);
  const [mode, setMode] = useViewMode("SC5");
  const ref = useRef<HTMLDivElement>(null);
  const width = useElWidth(ref, mode);
  const [hot, setHot] = useState(false);
  const neu = (
    <div ref={ref} className="pc-new" data-viz-chart="">
      <p className="pc-line">{above.n > 0 ? <><b>{`${above.k} of ${above.n}`}</b>{" industry peers above their 50-day average"}</> : "50-day average not in the data yet"}</p>
      {points.length > 0 ? <PeerPlot points={points} self={self} subName={subName} hot={hot} width={width || 600} /> : <p className="pc-empty">No peer RS and trend data for this industry.</p>}
      <div className="pc-legend" aria-label="Peer key">
        <span><i className="pc-k is-self" />this stock</span>
        <span className="pc-hover" role="button" tabIndex={0} aria-pressed={hot} title={`The ${plottedSub} plotted stocks in ${subName || "this sub-industry"} draw a hull`}
          onMouseEnter={() => setHot(true)} onMouseLeave={() => setHot(false)} onFocus={() => setHot(true)} onBlur={() => setHot(false)}>
          <i className="pc-k is-sub" />same sub-industry ({totalSub > plottedSub ? `${plottedSub} of ${totalSub} plotted` : plottedSub})</span>
        <span><i className="pc-k is-rest" />rest of the industry</span>
      </div>
    </div>
  );
  return (
    <div className="pc-root">
      <div className="pc-bar"><ViewToggle id="SC5" mode={mode} onMode={setMode} label="Peer chart view" /></div>
      <ViewSwap mode={mode} views={{ new: neu, classic }} />
    </div>
  );
}

function PeerPlot({ points, self, subName, hot, width }: { points: PeerPoint[]; self: string; subName: string; hot: boolean; width: number }) {
  const W = Math.max(240, width), iw = W - ML - MR, ih = H - MT - MB;
  const tiLo = Math.min(1, ...points.map((p) => p.ti)) - 0.05, tiHi = Math.max(1.1, ...points.map((p) => p.ti)) + 0.05;
  const X = (rs: number) => ML + (Math.max(0, Math.min(100, rs)) / 100) * iw;
  const Y = (ti: number) => MT + (1 - (ti - tiLo) / (tiHi - tiLo)) * ih;
  const byS = new Map(points.map((p) => [p.s, p] as const));
  const labelKeys = peerLabelSet(points, self);
  /* labels are boxes of one width (LABEL_W): a box sits right of its mark, or left of it when the right side has no room.
     Placement works on box left edges, so two boxes collide exactly when their left edges are closer than LABEL_W. */
  const flipOf = (s: string) => X(byS.get(s)!.rs) + 7 + LABEL_W > W - 2;
  const inputs: LabelIn[] = labelKeys.map((s, i) => { const p = byS.get(s)!; return { key: s, x: flipOf(s) ? X(p.rs) - 7 - LABEL_W : X(p.rs) + 7, y: Y(p.ti), priority: s === self ? 1e6 : -i }; });
  const placed = placeLabels(inputs, { cap: PEER_LABEL_CAP + 1, w: LABEL_W });
  const labelled = new Set(placed.map((l) => l.key));
  const subPts = points.filter((p) => p.inSub);
  const hull = convexHull(subPts.map((p) => [X(p.rs), Y(p.ti)] as [number, number]));
  const hullD = hull.length ? `M${hull.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join(" L")} Z` : "";
  const ticks = [0.8, 1, 1.2, 1.4, 1.6, 1.8, 2].filter((t) => t >= tiLo && t <= tiHi);
  const mark = (p: PeerPoint) => {
    const isSelf = p.s === self, cls = isSelf ? "is-self" : p.inSub ? "is-sub" : "is-ctx", r = isSelf ? 6 : p.inSub ? 3.5 : 3;
    const cx = X(p.rs), cy = Y(p.ti);
    const lines = [`RS rank ${Math.round(p.rs)} · TI ${p.ti.toFixed(2)}`, p.inSub ? `same sub-industry${subName ? `: ${subName}` : ""}` : "rest of the industry",
      p.above50 == null ? "50-day average: not in the data" : p.above50 ? "above its 50-day average" : "below its 50-day average"].join("\n");
    const isLab = labelled.has(p.s);
    return (
      <g key={p.s} className="pc-mk" data-viz-mark={p.s} data-hc-title={p.s} data-hc-lines={lines} tabIndex={isLab ? 0 : undefined}>
        <circle cx={cx} cy={cy} r={PC_HIT_R} className="pc-hit" />
        <circle cx={cx} cy={cy} r={r} className={`pc-dot ${cls}`} />
      </g>
    );
  };
  const ctx = points.filter((p) => !p.inSub && p.s !== self), sub = subPts.filter((p) => p.s !== self), me = byS.get(self);
  return (
    <svg className="pc-svg" width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Industry peers: RS rank against trend intensity, ${points.length} stocks, ${self} highlighted`}>
      <rect x={X(50)} y={MT} width={X(100) - X(50)} height={Y(1) - MT} className="pc-quad" />
      <line x1={ML} x2={ML + iw} y1={Y(1)} y2={Y(1)} className="pc-rule" />
      {ticks.map((t) => <text key={t} x={ML - 6} y={Y(t) + 3} textAnchor="end" className="pc-tick">{t.toFixed(1)}</text>)}
      {[0, 25, 50, 75, 100].map((t) => <text key={t} x={X(t)} y={H - MB + 14} textAnchor="middle" className="pc-tick">{t}</text>)}
      <text x={ML} y={H - 6} className="pc-axis">RS rank, percentile (100 = strongest) →</text>
      <text x={ML - 6} y={MT - 4} textAnchor="end" className="pc-axis">TI ↑</text>
      <path d={hullD} className={"pc-hull" + (hot ? " is-on" : "")} />
      {ctx.map(mark)}
      {sub.map(mark)}
      {me && mark(me)}
      {placed.filter((l) => l.leader).map((l) => { const p = byS.get(l.key)!; return <line key={"L" + l.key} x1={X(p.rs)} y1={Y(p.ti)} x2={flipOf(l.key) ? l.x + LABEL_W + 2 : l.x - 2} y2={l.y} className="pc-lead" />; })}
      {placed.map((l) => {
        const flip = flipOf(l.key);
        return <text key={"T" + l.key} x={flip ? l.x + LABEL_W : l.x} y={l.y + 4} textAnchor={flip ? "end" : "start"} className={"pc-lab" + (l.key === self ? " is-self" : "")}>{l.key}</text>;
      })}
    </svg>
  );
}
