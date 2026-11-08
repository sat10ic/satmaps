/* Shared viz logic (pure, no React). Spec: VISUAL_REDESIGN_SPEC_2026-11-01.md sections 3.1-3.6.
   Everything here is deterministic: a refresh must place the same marks and labels. */

/* ---------- coil state (FL1): true RMV from today_slice.rows[].rmv, never flowCohort.rmv (that is the 20-day ADR) ---------- */
import { DEFINITIONS, tightBand } from "@/lib/plain";
export type CoilState = "ULTRA" | "TIGHT" | "NEAR" | "LOOSE";
export const COIL_LIMITS = { ultra: DEFINITIONS.ultra, tight: DEFINITIONS.tight, near: DEFINITIONS.coiled } as const;
export function coilState(rmv: number): CoilState {
  return tightBand(rmv) ?? "LOOSE";
}
export const COIL_WORD: Record<CoilState, string> = { ULTRA: "ultra tight", TIGHT: "tight", NEAR: "near tight", LOOSE: "loose" };
export const isTightState = (s: CoilState) => s === "ULTRA" || s === "TIGHT";

/* ---------- label placement: rule L (3.3). Cap, nudge <= maxNudge with a leader, else the label drops to the hover card. ---------- */
export interface LabelIn { key: string; x: number; y: number; priority: number }
export interface LabelOut { key: string; x: number; y: number; leader: boolean }
export const LABEL_CAP = 10;
/* two labels collide when their boxes overlap: |dx| < w (the label's width) and |dy| < gap. Only y is nudged. */
export function placeLabels(items: LabelIn[], opts: { cap?: number; gap?: number; maxNudge?: number; w?: number } = {}): LabelOut[] {
  const cap = opts.cap ?? LABEL_CAP, gap = opts.gap ?? 12, maxNudge = opts.maxNudge ?? 24, w = opts.w ?? 56;
  const order = [...items].sort((a, b) => b.priority - a.priority || a.y - b.y || (a.key < b.key ? -1 : 1));
  const placed: LabelOut[] = [];
  for (const it of order) {
    if (placed.length >= cap) break;
    let best: number | null = null;
    for (let k = 0; k <= maxNudge; k += 1) {
      for (const sgn of k === 0 ? [1] : [1, -1]) {
        const y = it.y + sgn * k;
        if (!placed.some((p) => Math.abs(p.x - it.x) < w && Math.abs(p.y - y) < gap)) { best = y; break; }
      }
      if (best !== null) break;
    }
    if (best === null) continue; /* still colliding within the nudge budget: the label drops to the hover card */
    placed.push({ key: it.key, x: it.x, y: best, leader: best !== it.y });
  }
  return placed;
}

/* Cap a candidate list in priority order, de-duplicated by key (the FL1 direct-label order). */
export function capKeys<T extends { key: string }>(items: T[], cap: number): T[] {
  const seen = new Set<string>(), out: T[] = [];
  for (const it of items) { if (out.length >= cap) break; if (seen.has(it.key)) continue; seen.add(it.key); out.push(it); }
  return out;
}

/* ---------- fisheye (M3): x' = c + (x-c)*m / (1 + (m-1)|x-c|/r), identity outside the lens ---------- */
export function fisheye(x: number, c: number, m = 3, r = 60): number {
  const d = x - c;
  if (Math.abs(d) >= r) return x;
  return c + (d * m) / (1 + ((m - 1) * Math.abs(d)) / r);
}

/* Deterministic nudge of ticks closer than minGap (max shift per tick = maxShift). Input order is kept. */
export function nudgeTicks(xs: number[], minGap = 3, maxShift = 3): number[] {
  const idx = xs.map((_, i) => i).sort((a, b) => xs[a]! - xs[b]!);
  const out = [...xs];
  let prev = -Infinity;
  for (const i of idx) {
    const base = xs[i]!;
    const x = Math.max(base, prev + minGap);
    out[i] = Math.min(base + maxShift, x);
    prev = out[i]!;
  }
  return out;
}

/* ---------- breadth (3.2): runs of >= 3 consecutive cells at >= 60% (together up) or <= 40% (together down) ---------- */
export interface Run { from: number; to: number; dir: "up" | "down" }
export function togetherRuns(values: (number | null)[], minRun = 3, hi = 60, lo = 40): Run[] {
  const runs: Run[] = [];
  let start = -1, dir: Run["dir"] | null = null;
  const flush = (end: number) => { if (dir && start >= 0 && end - start + 1 >= minRun) runs.push({ from: start, to: end, dir }); start = -1; dir = null; };
  values.forEach((v, i) => {
    const d: Run["dir"] | null = v == null ? null : v >= hi ? "up" : v <= lo ? "down" : null;
    if (d !== dir) { flush(i - 1); if (d) { start = i; dir = d; } }
  });
  flush(values.length - 1);
  return runs;
}

/* 5-class diverging bucket (3.2): <20 down, 20-40 down-tint, 40-60 sunken, 60-80 up-tint, >=80 up */
export type ShareBucket = 0 | 1 | 2 | 3 | 4;
export function shareBucket(pct: number): ShareBucket { return pct < 20 ? 0 : pct < 40 ? 1 : pct < 60 ? 2 : pct < 80 ? 3 : 4; }
export const SHARE_FILL = ["var(--down)", "var(--down-tint)", "var(--sunken)", "var(--up-tint)", "var(--up)"] as const;
export const SHARE_WORD = ["most fell", "fell", "mixed", "rose", "most rose"] as const;

/* sequential ink ramp (MK11, 5 steps) and rank quintile shade (RD3). rank 1 = darkest. */
export function inkMix(t: number): string { return `color-mix(in srgb, var(--text) ${Math.round(Math.max(0, Math.min(1, t)) * 85)}%, var(--card))`; }
export function rankShade(rank: number | null, n: number): { fill: string; top: boolean } {
  if (rank == null || n <= 0) return { fill: "var(--hair)", top: false };
  const q = Math.min(4, Math.floor(((rank - 1) / n) * 5)); /* 0 = top fifth, darkest */
  return { fill: inkMix(0.85 - q * 0.18), top: rank <= Math.max(1, Math.ceil(n * 0.1)) };
}

/* signed log (IP1 emphasis strip): sign * log1p(|x|/k) */
export function signedLog(v: number, k = 10): number { return Math.sign(v) * Math.log1p(Math.abs(v) / k); }

export const pctOf = (k: number, n: number) => (n > 0 ? Math.round((100 * k) / n) : null);

/* ---------- per-chart view mode (3.4): sm.viz.<ID>, default NEW, every storage access wrapped ---------- */
export type ViewMode = "new" | "classic";
export const vizKey = (id: string) => `sm.viz.${id}`;
export function readViewMode(id: string): ViewMode {
  try {
    const v = globalThis.localStorage?.getItem(vizKey(id));
    return v === "classic" ? "classic" : "new";
  } catch { return "new"; }
}
export function writeViewMode(id: string, m: ViewMode): void {
  try { globalThis.localStorage?.setItem(vizKey(id), m); } catch { /* storage blocked: the choice lasts for this view only */ }
}

/* ---------- motion budget (3.6). reduced = the user's prefers-reduced-motion; every effect becomes an instant change. ---------- */
export const VIZ_MS = { hover: 160, card: 120, layout: 320, fade: 240, morph: 400, tween: 300 } as const;
export function motionMs(ms: number, reduced: boolean): number { return reduced ? 0 : ms; }

/* ---------- series helpers ---------- */
export function sparkPath(vals: number[], w: number, h: number, pad = 2): string {
  if (vals.length < 2) return "";
  const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
  return vals.map((v, i) => {
    const x = pad + (i * (w - 2 * pad)) / (vals.length - 1);
    const y = pad + (1 - (v - lo) / span) * (h - 2 * pad);
    return `${i === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(" ");
}
