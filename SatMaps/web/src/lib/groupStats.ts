/* Group aggregates (MEDIAN_REPLACEMENT_PLAN.md, approved 2026-10-11), same rule as web/tools/group_weights.py and build_edge.py:
   turnover-weighted average (weight = average daily traded value, 25% cap per stock), leaders = top max(3, 20%) liquid members,
   spread = top-quartile minus bottom-quartile return, upPct = share up. Used where the Map filters rows client-side. */
const CAP = 0.25;
export function capped(w: number[]): number[] {
  const tot = w.reduce((a, b) => a + b, 0); if (!tot) return w.map(() => 1 / w.length);
  let x = w.map((v) => v / tot); if (x.length < 4) return x;
  for (let k = 0; k < 20; k++) { const over = x.map((v) => v > CAP + 1e-12); if (!over.some(Boolean)) break;
    const ex = x.reduce((a, v, i) => a + (over[i] ? v - CAP : 0), 0), free = x.reduce((a, v, i) => a + (over[i] ? 0 : v), 0);
    x = x.map((v, i) => (over[i] ? CAP : free ? v + (ex * v) / free : v)); }
  return x;
}
export function twAvg(pairs: [number | null | undefined, number | null | undefined][]): number | null {
  const P = pairs.filter((p): p is [number, number | null | undefined] => p[0] != null && Number.isFinite(p[0]));
  if (!P.length) return null; const w = capped(P.map((p) => p[1] ?? 0)); return P.reduce((a, p, i) => a + p[0] * w[i]!, 0);
}
export function upShare(v: (number | null | undefined)[]) { const a = v.filter((x): x is number => x != null); return a.length ? Math.round((100 * a.filter((x) => x > 0).length) / a.length) : null; }
export function spread(v: (number | null | undefined)[]) {
  const a = v.filter((x): x is number => x != null).sort((x, y) => x - y); if (a.length < 4) return null;
  const q = (p: number) => { const k = (a.length - 1) * p, f = Math.floor(k), c = Math.min(f + 1, a.length - 1); return a[f]! + (a[c]! - a[f]!) * (k - f); };
  return q(0.75) - q(0.25);
}
export const SURGE_PLAIN = "Share of the group's stocks surging today (reactor 5+: volume and range far above normal), and the busiest stock by name.";
export const TW_PLAIN = "Money-weighted: each stock counts in proportion to its daily traded value, capped at 25% so one stock cannot be the group.";
