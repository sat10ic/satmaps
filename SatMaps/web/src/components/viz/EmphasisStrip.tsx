/* Emphasis strip (3.3): a grey field of context marks, a named emphasis set in ink (ready = blue), at most `labelCap` direct labels (rule L).
   Scale transforms are printed in the caption. M3: hovering a row magnifies its crowded core with a fisheye (3x, radius 60 px).
   Marks are SVG; the same data is also available as a text list by the caller (table twin). */
import { useState } from "react";
import { LfChart } from "@/components/lieflat/core";
import { rnd } from "@/components/lieflat/core";
import { fisheye, placeLabels, signedLog } from "./vizCore";

export interface EmPt { key: string; x: number; row: string; emph?: boolean; ready?: boolean; ring?: boolean; label?: string; priority?: number; title: string; onOpen?: () => void; onHover?: (on: boolean) => void }
export interface EmRow { key: string; label: string }
export interface EmTick { v: number; text: string }

export function EmphasisStrip({ rows, pts, domain, transform = "linear", ticks, caption, labelCap = 8, rowH = 34, labelW = 92, ariaLabel, rule, id }: {
  rows: EmRow[]; pts: EmPt[]; domain: [number, number]; transform?: "linear" | "signedLog"; ticks: EmTick[]; caption: string; labelCap?: number; rowH?: number; labelW?: number; ariaLabel: string;
  rule?: { x: number; label: string }; id?: string;
}) {
  const [lens, setLens] = useState<{ row: string; cx: number } | null>(null);
  const tf = (v: number) => (transform === "signedLog" ? signedLog(v, 10) : v);
  const [lo, hi] = [tf(domain[0]), tf(domain[1])];
  const axisH = 44, top = 22, H = top + rows.length * rowH + axisH;
  return (
    <div className="viz-es" data-viz-es={id} data-viz-chart="" aria-label={ariaLabel}>
      <div className="viz-es-caption">{caption}</div>
      <LfChart replay={false}>
        {(w) => {
          const plotL = labelW, plotR = w - 18, span = plotR - plotL;
          const X = (v: number) => plotL + ((tf(v) - lo) / (hi - lo || 1)) * span;
          const rowY = (i: number) => top + i * rowH + rowH / 2;
          const rowIdx = new Map(rows.map((r, i) => [r.key, i]));
          /* per-row x positions, with the hovered row's core magnified (M3) */
          const posOf = (p: EmPt) => {
            let x = X(p.x);
            if (lens && lens.row === p.row && !p.emph) x = fisheye(x, lens.cx, 3, 60);
            return x;
          };
          const labelIn = pts.filter((p) => p.emph && p.label).map((p) => ({ key: p.key, x: posOf(p), y: rowY(rowIdx.get(p.row) ?? 0) - 9, priority: p.priority ?? 0 }));
          const placed = new Map(placeLabels(labelIn, { cap: labelCap, gap: 11, maxNudge: 24 }).map((l) => [l.key, l]));
          return (
            <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={ariaLabel} onMouseLeave={() => setLens(null)}>
              {ticks.map((t) => (
                <g key={t.v}>
                  <line x1={X(t.v)} x2={X(t.v)} y1={top} y2={top + rows.length * rowH} stroke="var(--hair)" strokeWidth="1" />
                  <text x={X(t.v)} y={H - 14} textAnchor="middle" fontSize="11" fill="var(--text-muted)">{t.text}</text>
                </g>
              ))}
              {rule && <g><line x1={X(rule.x)} x2={X(rule.x)} y1={top - 6} y2={top + rows.length * rowH} stroke="var(--text)" strokeWidth="1.5" /><text x={X(rule.x) + 4} y={top - 8} fontSize="11" fill="var(--text)">{rule.label}</text></g>}
              {rows.map((r, i) => (
                <g key={r.key}>
                  <text x={labelW - 8} y={rowY(i) + 4} textAnchor="end" fontSize="11" fill="var(--text-muted)">{r.label}</text>
                  <rect x={plotL} y={top + i * rowH} width={span} height={rowH} fill="transparent" onMouseMove={(e) => { const b = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect(); setLens({ row: r.key, cx: e.clientX - b.left }); }} />
                </g>
              ))}
              {pts.filter((p) => !p.emph).map((p) => {
                const i = rowIdx.get(p.row) ?? 0, cx = posOf(p), cy = rowY(i) + (rnd(i + 1, p.key.length) - 0.5) * 8;
                return (
                  <circle key={p.key} data-viz-mark={p.key} data-hc-title={p.label ?? p.key} data-hc-lines={p.title} aria-label={p.title} cx={cx} cy={cy} r={3} fill="var(--grey-3)" opacity={lens && lens.row !== p.row ? 0.3 : 1}
                    onMouseEnter={() => p.onHover?.(true)} onMouseLeave={() => p.onHover?.(false)} onClick={p.onOpen} style={{ cursor: p.onOpen ? "pointer" : undefined }}>
                    
                  </circle>
                );
              })}
              {pts.filter((p) => p.emph).map((p) => {
                const i = rowIdx.get(p.row) ?? 0, cx = posOf(p), cy = rowY(i);
                return (
                  <circle key={p.key} data-viz-mark={p.key} data-hc-title={p.label ?? p.key} data-hc-lines={p.title} aria-label={p.title} cx={cx} cy={cy} r={5} fill="var(--text)" stroke={p.ready || p.ring ? "var(--text)" : "none"} strokeWidth={2}
                    onMouseEnter={() => p.onHover?.(true)} onMouseLeave={() => p.onHover?.(false)} onClick={p.onOpen} style={{ cursor: p.onOpen ? "pointer" : undefined }}>
                    
                  </circle>
                );
              })}
              {labelIn.map((l) => {
                const pl = placed.get(l.key);
                if (!pl) return null;
                const p = pts.find((q) => q.key === l.key)!;
                return (
                  <g key={"l" + l.key}>
                    {pl.leader && <line x1={l.x} y1={l.y + 9} x2={pl.x} y2={pl.y} stroke="var(--text)" strokeWidth="1" />}
                    <text data-viz-label={l.key} x={pl.x + 8} y={pl.y + 4} fontSize="11" fontWeight={700} fill="var(--text)">{p.ready ? "◆ " : ""}{p.label}</text>
                  </g>
                );
              })}
            </svg>
          );
        }}
      </LfChart>
      {emphOfCount(pts) > 0 && <div className="viz-es-note">{Math.min(labelCap, emphOfCount(pts))} of {emphOfCount(pts)} emphasised names labelled; the rest are on hover.</div>}
    </div>
  );
}

function emphOfCount(pts: EmPt[]): number { return pts.filter((p) => p.emph).length; }
