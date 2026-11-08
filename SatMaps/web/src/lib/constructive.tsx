/* Constructive vs non-constructive price action (Sattam's rule, 2026-10-11). Builders (build_ipo.py, build_ep.py) write `cp`;
   series without it (Today stock panel) are classified here with the same rule.
   +1 constructive: up day closing in the top half of its range (any volume), or a down day on below-average volume (50-day).
   -1 non-constructive: up day closing in the bottom half on average/above-average volume, or a down day closing in the bottom half on above-average volume.
    0 neutral: everything else. */
import * as PlotNS from "@observablehq/plot";
import { Tv } from "@/theme/theme";
const Plot: any = PlotNS;

export const CP_HELP = "What does this mean? Each bar is one day. Ink = constructive: an up day that closed in the top half of its range, or a quiet down day (volume under its 50-day average) - buyers in control or sellers absent. Pink = non-constructive: an up day that closed weak on normal or heavy volume, or a down day that closed weak on heavy volume - sellers showing up. Grey = neutral.";
type S = { o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; cp?: number[] };
export function cpSeries(s: S): number[] {
  if (s.cp && s.cp.length === s.c.length) return s.cp;
  return s.c.map((c, i) => {
    if (i === 0) return 0; const va = s.v.slice(Math.max(0, i - 50), i), avg = va.reduce((a, b) => a + b, 0) / va.length;
    const rg = s.h[i]! - s.l[i]!, loc = rg > 0 ? (c - s.l[i]!) / rg : 0.5, up = c > s.c[i - 1]!, dn = c < s.c[i - 1]!;
    if ((up && loc >= 0.5) || (dn && s.v[i]! < avg)) return 1;
    if ((up && loc < 0.5 && s.v[i]! >= avg) || (dn && loc < 0.5 && s.v[i]! > avg)) return -1;
    return 0;
  });
}
export function cpCount(cp: number[], n = 20) { const L = cp.slice(-n); return { up: L.filter((x) => x === 1).length, dn: L.filter((x) => x === -1).length, n: L.length }; }
/* Day-strip aligned under the price chart. lieflat L3 diverging grammar: a constructive day stands ABOVE the centre line in Electric Blue, a weak day hangs BELOW it in ink, a neutral day is a thin grey tick on the line,
   so position carries the sign and no pink / blue hue is needed. */
/* (was: Deepvue bar chart) Day-strip aligned under a price chart that uses x = bar index from `from`. */
export function cpPlot(s: S, from: number, w: number, marginLeft: number, marginRight: number) {
  const cp = cpSeries(s).slice(from), k = cpCount(cpSeries(s));
  const D = cp.map((v, i) => ({ i, v }));
  const el = Plot.plot({ width: w, height: 30, marginTop: 4, marginBottom: 4, marginLeft, marginRight, style: { fontFamily: "IBM Plex Mono, ui-monospace, monospace", fontSize: "10px", background: "transparent", overflow: "visible" },
    x: { axis: null, domain: [-1, cp.length] }, y: { axis: null, domain: [0, 1] },
    marks: [Plot.rect(D, { x1: (d: { i: number }) => d.i - 0.45, x2: (d: { i: number }) => d.i + 0.45, y1: (d: { v: number }) => (d.v > 0 ? 0.52 : d.v < 0 ? 0.04 : 0.46), y2: (d: { v: number }) => (d.v > 0 ? 0.96 : d.v < 0 ? 0.48 : 0.54), fill: (d: { v: number }) => (d.v > 0 ? Tv.signal : d.v < 0 ? Tv.text : Tv.g3) }),
      Plot.ruleY([0.5], { stroke: Tv.hairStrong, strokeWidth: 0.8 }),
      Plot.text([0], { x: cp.length, y: 0.5, dx: 6, textAnchor: "start", text: () => `CONSTRUCTIVE ${k.up}/${k.n} · WEAK ${k.dn}/${k.n}`, fontWeight: 700, fill: Tv.text })] });
  const wrap = document.createElement("div"); wrap.className = "cp-strip"; wrap.title = CP_HELP; wrap.append(el); return wrap;
}
export function CpBadge({ up, dn, n, label }: { up: number; dn: number; n: number; label: string }) {
  return <span className="cp-badge" title={CP_HELP}>{label} <b className="cp-u">{up}</b> constructive · <b className="cp-d">{dn}</b> weak <i>of {n} days</i> <u>?</u></span>;
}
