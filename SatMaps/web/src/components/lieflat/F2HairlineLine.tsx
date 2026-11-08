/* PORT of lieflat catalogue F2 "Hairline Line".
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "Thirty days of sign-ups", block `// ════ B2 · hairline line ════`.
   Encoding kept from the template: a calendar floor (one short hairline per day, ink .6, drawn whether or not anything happened), a 1 px ink hairline path that draws itself in
   (pathLength = 1 dash trick), the two highest points enlarged (r 4.2) and labelled with a halo, three spaced-caps date labels under the floor, one dot per day r 2.1.
   The catalogue limits F2 to ~30 days. Where the host needs a longer series (index history, 40-point ledger curve) the per-day dot field and the floor are dropped when n > 90 and
   only RECORD-BACKED marks are drawn as dots (event days, the latest day) - the line stays a hairline. A hit area (nearest-day crosshair + readout, click pins it) covers the whole plot,
   as the interaction rule requires for > 50 marks. Multiple series: the hero is ink, context series step down the lightness ladder and are labelled directly at the right edge
   (no legend). One shared y scale (no dual axis): callers rebase to 100 when two series have different units. */
import { useState } from "react";
import { INK, MUTED, FAINT, HERO, LADDER, MON3, clamp, LfChart, Readout } from "./core";

export interface F2Series { key: string; label: string; values: (number | null)[]; hero?: boolean; dash?: boolean; raw?: (number | null)[]; rawFmt?: (v: number) => string }
export interface F2Event { i: number; shape: "up" | "down" | "dot"; title: string }
export interface F2Props {
  dates: string[]; series: F2Series[]; height?: number; events?: F2Event[]; band?: { i0: number; i1: number; label?: string }; dots?: "all" | "events" | "none";
  fmt?: (v: number) => string; yTicks?: number; peaks?: number; zero?: number; label?: string; xLabels?: Record<number, string>; hollowAt?: (i: number) => boolean; domain?: [number, number];
}
const monLabel = (d: string) => (d.slice(5, 7) === "01" ? d.slice(0, 4) : MON3[Number(d.slice(5, 7)) - 1]!);

export function F2HairlineLine({ dates, series, height = 220, events = [], band, dots = "events", fmt = (v) => String(Math.round(v)), yTicks = 3, peaks = 2, zero, label, xLabels, hollowAt, domain }: F2Props) {
  const [pin, setPin] = useState<number | null>(null); const [hov, setHov] = useState<number | null>(null);
  const n = dates.length;
  return (
    <LfChart label={label}>
      {(w) => {
        const L = 46, R = 128, T = 14, B = 26, base = height - B, W = w - L - R, floor = n <= 90;
        const all = series.flatMap((s) => s.values).filter((v): v is number => v != null);
        let lo = domain ? domain[0] : Math.min(...all, zero ?? Infinity), hi = domain ? domain[1] : Math.max(...all, zero ?? -Infinity); const pad = domain ? 0 : (hi - lo || 1) * 0.06; lo -= pad; hi += pad;
        const X = (i: number) => L + (n <= 1 ? 0 : (i / (n - 1)) * W), Y = (v: number) => base - ((v - lo) / (hi - lo || 1)) * (base - T - (floor ? 8 : 0)) - (floor ? 8 : 0);
        const hero = series.find((s) => s.hero) ?? series[0]!;
        // top peaks of the hero, kept apart so labels never collide
        const top: number[] = []; const hv = hero.values;
        if (peaks > 0) for (const i of [...hv.keys()].filter((i) => hv[i] != null).sort((a, b) => hv[b]! - hv[a]!)) { if (top.every((t) => Math.abs(t - i) >= Math.max(5, n / 8))) top.push(i); if (top.length === peaks) break; }
        const path = (vs: (number | null)[]) => { let d = "", pen = false; vs.forEach((v, i) => { if (v == null) { pen = false; return; } d += `${pen ? " L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; }); return d; };
        const ends = series.map((s) => { let j = s.values.length - 1; while (j > 0 && s.values[j] == null) j--; return { s, j, y: Y(s.values[j] ?? 0), v: s.values[j] }; }).sort((a, b) => a.y - b.y);
        for (let k = 1; k < ends.length; k++) if (ends[k]!.y - ends[k - 1]!.y < 14) ends[k]!.y = ends[k - 1]!.y + 14;
        const ticks = Array.from({ length: yTicks }, (_, k) => lo + ((k + 0.5) / yTicks) * (hi - lo));
        // x labels: month changes thinned to >= 56 px
        const xl: [number, string][] = []; let lastX = -1e9;
        if (xLabels) Object.entries(xLabels).forEach(([i, t]) => xl.push([Number(i), t]));
        else dates.forEach((d, i) => { if (i === 0 || d.slice(5, 7) !== dates[i - 1]!.slice(5, 7)) { if (X(i) - lastX >= 56) { xl.push([i, monLabel(d)]); lastX = X(i); } } });
        const idxAt = (px: number) => clamp(Math.round(((px - L) / (W || 1)) * (n - 1)), 0, n - 1);
        const cur = pin ?? hov;
        return (
          <svg width={w} height={height} viewBox={`0 0 ${w} ${height}`} role="img" aria-label={label ?? `Hairline line, ${n} sessions`}>
            {band && <g className="lf-fade"><rect x={X(band.i0)} y={T} width={Math.max(2, X(band.i1) - X(band.i0))} height={base - T} fill="var(--sunken)" />{band.label && <text x={X(band.i0) > L + W - 110 ? X(band.i0) - 4 : X(band.i0) + 3} y={T + 11} fontSize={11} fill={MUTED} textAnchor={X(band.i0) > L + W - 110 ? "end" : "start"}>{band.label}</text>}</g>}
            {ticks.map((t) => <g key={t} className="lf-fade"><line x1={L - 4} x2={L} y1={Y(t)} y2={Y(t)} stroke={FAINT} /><text x={L - 7} y={Y(t) + 4} fontSize={11} fill={MUTED} textAnchor="end">{fmt(t)}</text></g>)}
            {zero != null && <line x1={L} x2={L + W} y1={Y(zero)} y2={Y(zero)} stroke={FAINT} strokeDasharray="3 3" className="lf-fade" />}
            {floor && Array.from({ length: n }, (_, d) => <line key={d} x1={X(d)} x2={X(d)} y1={base} y2={base - 7} stroke="var(--grey-3)" strokeWidth={0.7} className="lf-fade" style={{ animationDelay: `${d * 0.008}s` }} />)}
            <line x1={L - 4} x2={L + W + 4} y1={base} y2={base} stroke="var(--hair)" strokeWidth={0.9} className="lf-fade" />
            {[...series].sort((a, b) => (a.hero ? 1 : 0) - (b.hero ? 1 : 0)).map((s, si) => (
              <path key={s.key} d={path(s.values)} fill="none" stroke={s.hero ? INK : LADDER[Math.min(5, 2 + si)]} strokeWidth={s.hero ? 1.5 : 1.1} strokeDasharray={s.dash ? "4 3" : undefined} pathLength={s.dash ? undefined : 1} className={s.dash ? "lf-fade" : "lf-draw"} style={{ animationDuration: "1.2s" }} />
            ))}
            {dots === "all" && hero.values.map((v, i) => v == null ? null : <circle key={i} cx={X(i)} cy={Y(v)} r={top.includes(i) ? 4.2 : 2.1} fill={hollowAt?.(i) ? PAPERFILL : i === n - 1 && !hollowAt ? HERO : INK} stroke={INK} strokeWidth={hollowAt?.(i) ? 1 : 0} className="lf-pop" style={{ animationDelay: `${0.2 + i * 0.03}s` }} />)}
            {top.map((i) => <text key={i} x={X(i)} y={Y(hv[i]!) - 10} fontSize={11} fontWeight={800} fill={INK} textAnchor="middle" className="lf-fade lf-halo" style={{ animationDelay: "1s" }}>{fmt(hv[i]!)}</text>)}
            {events.map((e, k) => { const v = hv[e.i]; if (v == null) return null; const x = X(e.i), y = Y(v);
              return e.shape === "dot" ? <circle key={k} cx={x} cy={y + 7} r={3.2} fill={HERO} className="lf-pop"><title>{e.title}</title></circle>
                : <path key={k} d={e.shape === "up" ? `M${x - 4},${y + 12} L${x + 4},${y + 12} L${x},${y + 5} Z` : `M${x - 3.5},${y - 11} L${x + 3.5},${y - 11} L${x},${y - 5} Z`} fill={e.shape === "up" ? HERO : INK} className="lf-pop"><title>{e.title}</title></path>; })}
            {ends.map(({ s, j, y, v }) => v == null ? null : (
              <g key={s.key} className="lf-fade" style={{ animationDelay: "1s" }}>
                <circle cx={X(j)} cy={Y(v)} r={s.hero ? 3.4 : 2.4} fill={s.hero ? HERO : LADDER[2]} />
                <text x={X(j) + 8} y={y + 4} fontSize={11} fontWeight={s.hero ? 800 : 600} fill={s.hero ? INK : MUTED}>{s.label} {fmt(v)}</text>
              </g>))}
            {xl.map(([i, t]) => <text key={i} x={X(i)} y={height - 8} fontSize={11} fontWeight={600} fill={MUTED} textAnchor="middle" letterSpacing=".06em" className="lf-fade">{t}</text>)}
            {cur != null && (() => { const x = X(cur), lines = [dates[cur]!, ...series.map((s) => `${s.label} ${s.values[cur] == null ? "–" : s.raw?.[cur] != null ? `${(s.rawFmt ?? ((v: number) => String(Math.round(v))))(s.raw[cur]!)} (${fmt(s.values[cur]!)})` : fmt(s.values[cur]!)}`), ...events.filter((e) => e.i === cur).map((e) => e.title)];
              return <g><line x1={x} x2={x} y1={T} y2={base} stroke={INK} strokeWidth={1} />{series.map((s) => s.values[cur] == null ? null : <circle key={s.key} cx={x} cy={Y(s.values[cur]!)} r={3.4} fill={PAPERFILL} stroke={INK} strokeWidth={1.2} />)}<Readout x={x} y={T + 30} lines={lines} w={w} h={height} /></g>; })()}
            <rect x={L} y={T} width={W} height={base - T + 6} fill="transparent" data-lf-hit="1" style={{ cursor: "crosshair" }} onMouseMove={(e) => { const r = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect(); setHov(idxAt(e.clientX - r.left)); }} onMouseLeave={() => setHov(null)} onClick={(e) => { e.stopPropagation(); const r = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect(); const i = idxAt(e.clientX - r.left); setPin(pin === i ? null : i); }} />
          </svg>
        );
      }}
    </LfChart>
  );
}
const PAPERFILL = "var(--card)";

/* F2 mini: the same hairline + end dot, no axes, for rows and tiles (a trend, not a reading). `zero` draws the dashed reference. */
export function F2Spark({ values, w = 96, h = 24, hero = true, zero, title }: { values: (number | null)[]; w?: number; h?: number; hero?: boolean; zero?: number; title?: string }) {
  const xs = values.map((v, i) => [i, v] as const).filter((p): p is readonly [number, number] => p[1] != null);
  if (xs.length < 2) return <span style={{ color: MUTED }}>–</span>;
  const lo = Math.min(...xs.map((p) => p[1]), zero ?? Infinity), hi = Math.max(...xs.map((p) => p[1]), zero ?? -Infinity);
  const X = (i: number) => 2 + (i / (values.length - 1)) * (w - 8), Y = (v: number) => h - 3 - ((v - lo) / (hi - lo || 1)) * (h - 7);
  const last = xs[xs.length - 1]!;
  return (
    <LfChart fixedWidth={w} replay={false} style={{ width: w, display: "inline-block", verticalAlign: "middle" }}>
      {() => (
        <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={title ?? "trend"}>
          {zero != null && <line x1={0} x2={w} y1={Y(zero)} y2={Y(zero)} stroke={FAINT} strokeDasharray="3 3" />}
          <path d={xs.map(([i, v], k) => `${k ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join(" ")} fill="none" stroke={INK} strokeWidth={1.2} pathLength={1} className="lf-draw" />
          <circle cx={X(last[0])} cy={Y(last[1])} r={2.8} fill={hero ? HERO : INK} className="lf-pop" style={{ animationDelay: "1s" }} />
          {title && <title>{title}</title>}
        </svg>
      )}
    </LfChart>
  );
}
