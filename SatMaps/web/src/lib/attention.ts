/* Attention grammar (design/UI_ATTENTION_REVAMP_2026-10-28.md section B, amended by design/UI_FINAL_VISION_AUDIT_2026-10-28.md section 2).
   attLevel: how loud a row may be = how many of the ten exception flags sit at their own extreme today. Brightness means "unusual", never "buy".
   say: words-vs-normal copy for ONE metric, only when that metric is an exception. Banned in default copy: percentiles, bare z values, metric codes (raw z lives in the hover).
   z ladder (UAR B.3), used until the nightly ratio fields (dvx, tx) exist: 1-2 "above its usual", 2-3 "well above", >= 3 "rare for this stock". */

export type AttLevel = 0 | 1 | 2 | 3;

/* 3: 6 or more flags (FLASH-3) · 2: 4-5 (FLASH-2) · 1: 1-3 (CONTEXT, ink only) · 0: none.
   Assumption: stackCount (independent confirmations) is accepted so the call site is final, but the level rule in the wave-1 brief is flag-count only, so it does not move the level yet;
   the audit's "weighted by the Presence weights" waits for presence_weights.json (needs 20 live sessions) — tell me if wrong. */
export function attLevel(flags: number | readonly string[], stackCount = 0): AttLevel {
  void stackCount;
  const raw = typeof flags === "number" ? (Number.isFinite(flags) ? Math.floor(flags) : 0) : effectiveFlags(flags);
  return raw >= 6 ? 3 : raw >= 4 ? 2 : raw >= 1 ? 1 : 0;
}

/* Correlated flags: dvz (delivery), volumeZ (volume) and retAdr (the move) are one "volume / delivery / move" family, so together they count at most 2 (audit amendment 2: a big move days
   lights all three at once and must not triple-count). Every other flag counts 1. Pass the exceptions array to get this; a bare number is taken as already independent. */
export const FLAG_FAMILY: readonly string[] = ["dvz", "volumeZ", "retAdr"];
export function effectiveFlags(exceptions: readonly string[]): number {
  const u = new Set(exceptions), fam = FLAG_FAMILY.filter((k) => u.has(k)).length;
  return u.size - fam + Math.min(2, fam);
}

/* Level 3 is scarce by construction: of rows given in rank order (best first), only the first `max` at level 3 stay there, the rest render as level 2. */
export function capLevel3(levels: readonly AttLevel[], max = 5): AttLevel[] {
  let n = 0; return levels.map((l) => (l === 3 ? (++n <= max ? 3 : 2) : l));
}

/* UX v2 section 2.4 stale override: stale data must not shout, so every FLASH (level 3 or 2) drops to CONTEXT (level 1). Level 0 stays 0. */
export function staleOverride(levels: readonly AttLevel[], stale: boolean): AttLevel[] {
  return levels.map((l) => (stale && l >= 2 ? 1 : l) as AttLevel);
}

/* The ten flags in the PES section 9.1 order. Same order as presence.json params.exceptionLabels. */
export const EXC_ORDER = ["dvz", "tz", "ls", "dcr", "volumeZ", "pocketPivot", "retAdr", "rs21", "compression", "coil"] as const;
export type Metric = (typeof EXC_ORDER)[number];

/* z ladder word, or null when the reading is not an exception (z under 1). */
export function zWord(z: number | null | undefined): string | null {
  if (z == null || !Number.isFinite(z) || z < 1) return null;
  return z >= 3 ? "rare for this stock" : z >= 2 ? "well above" : "above its usual";
}

const R = (v: number, d = 1) => v.toFixed(d).replace(/\.0$/, "");

/* say(metric, value): the words for one metric, or null when it is not an exception.
   dvz / tz / volumeZ: z-scores against the stock's own history (ladder). ls: late lift in ADR. dcr: close position 0-1. pocketPivot / compression: booleans (1 / true).
   retAdr: the move in ADR. rs21: 0-100 rank against the market (not own-normal). coil: 3-day span in ADR. */
export function say(metric: Metric, value: number | boolean | null | undefined): string | null {
  if (value == null || value === false || value === 0) return null; /* null / undefined / false / numeric 0 = no exception */
  const v = typeof value === "boolean" ? 1 : value;
  if (!Number.isFinite(v) || v === 0) return null;
  switch (metric) {
    case "dvz": { const w = zWord(v); return w ? (w === "above its usual" ? "delivery above its usual" : w === "well above" ? "delivery well above its usual" : "delivery rare for this stock") : null; }
    case "tz": return v >= 1.5 ? (v >= 3 ? "ticket size rare for this stock" : v >= 2 ? "ticket size well above its usual" : "ticket size above its usual") : null;
    case "ls": return v >= 0.5 ? "bought into the close" : null;
    case "dcr": return v >= 0.85 ? `closed at ${Math.round(v * 100)}% of its range` : null;
    case "volumeZ": { const w = zWord(v); return w ? (w === "above its usual" ? "volume above its usual" : w === "well above" ? "volume well above its usual" : "volume rare for this stock") : null; }
    case "pocketPivot": return "up-volume beat every down day in 2 weeks";
    case "retAdr": return v >= 1.5 ? `moved ${R(v)}× a normal day` : null;
    case "rs21": return v >= 90 ? `beating ${Math.min(10, Math.floor(v / 10))} in 10 stocks this month` : null;
    case "compression": return "tightest day in 7";
    case "coil": return v <= 1.1 ? `3 days inside ${R(v)} normal days` : null;
    default: return null;
  }
}
