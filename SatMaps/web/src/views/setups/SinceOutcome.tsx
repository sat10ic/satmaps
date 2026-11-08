/* SU4 "After the trigger" NEW view. Input = setups.json since.all (every resolved trade, not just the 14 in since.rows).
   Top: an outcome strip, one dot per trade at its last R (stopped trades pink-tint at -1R). Below: the median path with a 10-90 band over the sessions.
   CLASSIC = the step lines (passed in by SetupsScreen). */
import type { ReactNode } from "react";
import { placeLabels, ViewSwap, ViewToggle, useViewMode } from "@/components/viz";

export interface SinceRow { s: string; now: number; stopped: boolean; path?: number[] }

export function SinceOutcome({ rows, total, classic, classicNote }: { rows: SinceRow[]; total: number; classic: ReactNode; classicNote: string }) {
  const [mode, setMode] = useViewMode("SU4");
  /* U4: the step-line caption belongs to the classic view only; the NEW view writes its own caption */
  return (
    <div className="viz-su4">
      <div className="rd-viz-bar"><ViewToggle id="SU4" mode={mode} onMode={setMode} label="After-trigger view" /></div>
      <ViewSwap mode={mode} views={{ new: <OutcomeStrip rows={rows} total={total} />, classic: <><p className="su-lnote">{classicNote}</p>{classic}</> }} />
    </div>
  );
}

/* percentile of a sorted array (linear interpolation) */
function pct(sorted: number[], p: number): number {
  if (sorted.length === 1) return sorted[0]!;
  const i = (sorted.length - 1) * p, lo = Math.floor(i), hi = Math.ceil(i);
  return sorted[lo]! + (sorted[hi]! - sorted[lo]!) * (i - lo);
}

/* per session k: median and 10-90 band of the trades that reached session k (path[k] exists) */
export function pathBands(rows: SinceRow[]): { k: number; p10: number; p50: number; p90: number; n: number }[] {
  const longest = Math.max(0, ...rows.map((r) => r.path?.length ?? 0));
  const out: { k: number; p10: number; p50: number; p90: number; n: number }[] = [];
  for (let k = 0; k < longest; k += 1) {
    const v = rows.map((r) => r.path?.[k]).filter((x): x is number => typeof x === "number").sort((a, b) => a - b);
    if (v.length) out.push({ k, p10: pct(v, 0.1), p50: pct(v, 0.5), p90: pct(v, 0.9), n: v.length });
  }
  return out;
}

export function OutcomeStrip({ rows, total }: { rows: SinceRow[]; total: number }) {
  if (!rows.length) return <p className="ste-line">No resolved trade is in the data yet.</p>;
  const lo = Math.min(-1, ...rows.map((r) => r.now)), hi = Math.max(1, ...rows.map((r) => r.now));
  const pos = (v: number) => ((v - lo) / (hi - lo || 1)) * 100;
  const best = [...rows].sort((a, b) => b.now - a.now).slice(0, 3), worst = [...rows].sort((a, b) => a.now - b.now).slice(0, 3);
  const named = new Set([...best, ...worst].map((r) => r.s));
  const sorted = [...rows].map((r) => r.now).sort((a, b) => a - b);
  const medianR = pct(sorted, 0.5);
  const stopped = rows.filter((r) => r.stopped).length;
  const bands = pathBands(rows);
  const W = 640, H = 120, pad = 10, PL = 34; /* PL: left gutter for the R tick labels */
  const maxK = Math.max(1, bands.length - 1);
  const yLo = Math.min(-1.2, ...bands.map((b) => b.p10)), yHi = Math.max(1, ...bands.map((b) => b.p90));
  const X = (k: number) => PL + (k / maxK) * (W - PL - pad);
  const Y = (v: number) => H - pad - ((v - yLo) / (yHi - yLo || 1)) * (H - 2 * pad);
  const rTicks: number[] = [];
  for (let t = Math.ceil(yLo); t <= Math.floor(yHi); t += 1) rTicks.push(t);
  const fmtR = (t: number) => (t > 0 ? `+${t}R` : t < 0 ? `-${Math.abs(t)}R` : "0R");
  const band = bands.length ? [...bands.map((b) => `${X(b.k)},${Y(b.p90)}`), ...[...bands].reverse().map((b) => `${X(b.k)},${Y(b.p10)}`)].join(" ") : "";
  const med = bands.map((b) => `${X(b.k)},${Y(b.p50)}`).join(" ");
  return (
    <div className="viz-os" data-viz-chart="" aria-label={`Outcome strip: ${rows.length} of ${total} resolved trades`}>
      <div className="viz-os-cap">{rows.length === total ? `All ${total}` : `${rows.length} of ${total}`} resolved trades. Each dot is one trade's R at its last close; pink-tint = stopped at −1R ({stopped} stopped). Median R: {medianR >= 0 ? "+" : "−"}{Math.abs(medianR).toFixed(2)}R.</div>
      <div className="viz-os-track">
        <i className="viz-os-zero" style={{ left: `${pos(0)}%` }} />
        {rows.map((r, i) => (
          <span key={r.s + i} data-viz-mark={r.s} className={"viz-os-dot" + (r.stopped ? " is-stop" : "")} style={{ left: `${pos(r.now)}%`, top: 8 + (i % 5) * 6 }} data-hc-title={r.s} data-hc-lines={`${r.now >= 0 ? "+" : "−"}${Math.abs(r.now).toFixed(2)}R at its last close${r.stopped ? " · stopped at −1R" : ""}`} />
        ))}
        {/* U4: named trades that sit on the same spot (within 3% of the track) merge into one label "NAME +n", then rule L places them */}
        {(() => {
          const groups: { x: number; names: string[]; pri: number }[] = [];
          for (const r of rows) {
            if (!named.has(r.s)) continue;
            const x = pos(r.now);
            const g = groups.find((q) => Math.abs(q.x - x) < 3);
            if (g) g.names.push(r.s); else groups.push({ x, names: [r.s], pri: Math.abs(r.now) });
          }
          const out = placeLabels(groups.map((g, i) => ({ key: String(i), x: g.x, y: 40, priority: g.pri + 1 })), { cap: 6, gap: 12, maxNudge: 24, w: 5 });
          return out.map((p) => {
            const g = groups[Number(p.key)]!;
            const text = g.names.length > 1 ? `${g.names[0]} +${g.names.length - 1}` : g.names[0]!;
            return (
              <b key={"l" + p.key} className="viz-os-lbl" style={{ left: `${p.x}%`, top: p.y, bottom: "auto", transform: p.x < 6 ? "none" : p.x > 94 ? "translateX(-100%)" : "translateX(-50%)" }}>{text}</b>
            );
          });
        })()}
      </div>
      <div className="viz-os-axis"><span>{lo.toFixed(0)}R</span><span>0</span><span>+{hi.toFixed(0)}R</span></div>
      {bands.length > 1 && (
        <svg className="viz-os-path" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={`Median path with a 10 to 90 percent band over ${maxK} sessions`}>
          {rTicks.map((t) => (
            <g key={t}>
              <line x1={PL} x2={W - pad} y1={Y(t)} y2={Y(t)} stroke={t === 0 ? "var(--hair-strong)" : "var(--hair)"} strokeWidth="1" />
              <text x={PL - 4} y={Y(t) + 1.5} textAnchor="end" fontSize="4.5" fill="var(--text-muted)">{fmtR(t)}</text>
            </g>
          ))}
          <polygon points={band} fill="var(--sunken)" />
          <polyline points={med} fill="none" stroke="var(--text)" strokeWidth="2" />
          <text x={W - pad} y={H - 2} textAnchor="end" fontSize="4.5" fill="var(--text-muted)">session {maxK} · median ink · band = 10–90%</text>
        </svg>
      )}
    </div>
  );
}
