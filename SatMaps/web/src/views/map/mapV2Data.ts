/* MAP v2 data layer (overhaul v2 grammar pass, brief design/ux_overhaul/briefs/V2_MAP_2026-11.md). Pure functions: payload -> drawable rows.
   No DOM, no fetch; every value on the v2 rail passes through one of these so tests can pin it to its payload field. */
import { mapLeadWord } from "@/lib/plain";

export const MIN_SHARE_N = 5; /* coherence rule 3 */
export const STRIP_N = 20;
const unmapped = (s: string | null | undefined) => !s || s.startsWith("(") || s.includes("unmapped") || s.includes("lookup failed");

/* edge.json idx series are cumulative money-weighted returns (%) since idxDates[0] (web/tools/build_edge.py:421-430).
   A session's return = ratio of consecutive levels; a window's return = ratio of its end and start levels. */
const lvl = (c: number | null | undefined) => (c == null || !Number.isFinite(c) ? null : 1 + c / 100);
export function dailyPct(series: (number | null)[]): (number | null)[] {
  return series.map((c, i) => { const a = lvl(series[i - 1]), b = lvl(c); return i === 0 || a == null || b == null || a === 0 ? null : (b / a - 1) * 100; });
}
export function windowPct(series: (number | null)[], k: number): number | null {
  const L = series.length; if (L <= k) return null; const a = lvl(series[L - 1 - k]), b = lvl(series[L - 1]);
  return a == null || b == null || a === 0 ? null : (b / a - 1) * 100;
}

export interface TailPt { date: string; x: number; y: number }
export interface SectorStrip { sector: string; n: number; small: boolean; cells: (number | null)[]; cum: (number | null)[]; dates: string[]; today: number | null; rel20: number | null; rel5: number | null; word: string; tail: TailPt[] }
/** Window return ending at session `end` (not only the last one): the same ratio as windowPct, moved back in time. */
export function windowPctAt(series: (number | null)[], k: number, end: number): number | null {
  if (end - k < 0 || end >= series.length) return null; const a = lvl(series[end - k]), b = lvl(series[end]);
  return a == null || b == null || a === 0 ? null : (b / a - 1) * 100;
}
export const TAIL_N = 3; /* "short tails" (orchestrator, 9 Nov): 5-session tails tangled twelve sectors into a knot at 1600; three sessions keep the direction readable */
/** Rotation-map tail: (20-session lead, 5-session lead) recomputed at each of the last `t` sessions and today, from the same idx series (real per-session history, no interpolation).
    Points that cannot be computed are left out; fewer than two points = no tail. */
export function leadTail(s: (number | null)[], m: (number | null)[], dates: string[], k = STRIP_N, t = TAIL_N): TailPt[] {
  const L = s.length; if (m.length !== L || dates.length !== L) return [];
  const out: TailPt[] = [];
  for (let j = t; j >= 0; j--) {
    const e = L - 1 - j; const a = windowPctAt(s, k, e), b = windowPctAt(m, k, e), c = windowPctAt(s, 5, e), d = windowPctAt(m, 5, e);
    if (a == null || b == null || c == null || d == null) continue;
    out.push({ date: dates[e]!, x: a - b, y: c - d });
  }
  return out.length >= 2 ? out : [];
}
/** Running lead over the Nifty 500 inside the window: at each session, the sector's return since the window start minus the index's (percentage points). */
export function cumulativeLead(s: (number | null)[], m: (number | null)[], k: number): (number | null)[] {
  const L = s.length; if (L <= k || m.length !== L) return [];
  const s0 = lvl(s[L - 1 - k]), m0 = lvl(m[L - 1 - k]);
  return Array.from({ length: k }, (_, j) => { const i = L - k + j; const a = lvl(s[i]), b = lvl(m[i]); return s0 == null || m0 == null || a == null || b == null ? null : (a / s0 - b / m0) * 100; });
}
/** Sector x last 20 sessions, each cell = the sector's session return minus the Nifty 500's; ranked by 20-session return vs the Nifty 500 (n < 5 last, unranked). */
export function sectorStrips(idx: { market: (number | null)[]; sectors: Record<string, (number | null)[]> } | null | undefined, dates: string[] | null | undefined, counts: Map<string, number>, k = STRIP_N): SectorStrip[] {
  if (!idx?.sectors || !dates?.length) return [];
  const md = dailyPct(idx.market);
  const m20 = windowPct(idx.market, k), m5 = windowPct(idx.market, 5);
  const out: SectorStrip[] = [];
  for (const [sector, s] of Object.entries(idx.sectors)) {
    if (unmapped(sector)) continue;
    const d = dailyPct(s); const L = d.length;
    const cells = d.slice(L - k).map((v, i) => { const m = md[L - k + i]; return v == null || m == null ? null : v - m; });
    const w20 = windowPct(s, k), w5 = windowPct(s, 5);
    const rel20 = w20 == null || m20 == null ? null : w20 - m20, rel5 = w5 == null || m5 == null ? null : w5 - m5;
    const n = counts.get(sector) ?? 0;
    out.push({ sector, n, small: n < MIN_SHARE_N, cells, cum: cumulativeLead(s, idx.market, k), dates: dates.slice(dates.length - k), today: cells[cells.length - 1] ?? null, rel20, rel5, word: n < MIN_SHARE_N ? "n too small" : mapLeadWord(rel20, rel5), tail: leadTail(s, idx.market, dates) });
  }
  return out.sort((a, b) => Number(a.small) - Number(b.small) || (b.rel20 ?? -1e9) - (a.rel20 ?? -1e9));
}

export interface Slope { name: string; from: number; mid: number; now: number; climb: number; recent: number; isNew: boolean; verdict: string | null }
/** Industries ranked by places climbed over 20 sessions (rank 1 = strongest 3-month strength). from = rank 20 sessions ago, mid = 5 sessions ago. */
export function industrySlopes(inds: Record<string, { rank: number[]; verdict?: [string, string] | string[] }> | null | undefined, known: (n: string) => boolean, k = 8): { rows: Slope[]; N: number; climbed10: number } {
  if (!inds) return { rows: [], N: 0, climbed10: 0 };
  const all: Slope[] = [];
  for (const [name, t] of Object.entries(inds)) {
    if (unmapped(name) || !known(name) || !Array.isArray(t.rank) || t.rank.length < 21) continue;
    const r = t.rank, L = r.length; const from = r[L - 21]!, mid = r[L - 6]!, now = r[L - 1]!;
    const climb = from - now, recent = mid - now;
    all.push({ name, from, mid, now, climb, recent, isNew: climb > 0 && recent >= climb * 0.6, verdict: t.verdict?.[0] ?? null });
  }
  const N = Math.max(1, ...all.map((x) => Math.max(x.from, x.mid, x.now)));
  const rows = [...all].sort((a, b) => b.climb - a.climb || a.now - b.now).slice(0, k);
  return { rows, N, climbed10: all.filter((x) => x.climb >= 10).length };
}

export const PHASE_ORDER = ["POWERING UP", "TURNING UP", "COOLING OFF", "FALLING BACK"] as const;
const PH_SCORE: Record<string, number> = { "POWERING UP": 3, "TURNING UP": 2, "COOLING OFF": 1, "FALLING BACK": 0 };
export interface PhaseLike { ph: string | null; phWk: string | null; few?: boolean; rk5: number }
export interface PhaseMove { kind: "sector" | "industry"; name: string; from: string; to: string; up: boolean }
/** Industries by phase a week ago and now (same set: groups with a phase both times), and the week's phase moves (sectors first, then industries by 5-session rank change). */
export function phaseShift(sectors: Record<string, PhaseLike> | null | undefined, industries: Record<string, PhaseLike> | null | undefined): { wk: Record<string, number>; now: Record<string, number>; total: number; moves: PhaseMove[]; ups: number; downs: number } {
  const wk: Record<string, number> = {}, now: Record<string, number> = {};
  for (const p of PHASE_ORDER) { wk[p] = 0; now[p] = 0; }
  let total = 0;
  for (const [n, p] of Object.entries(industries ?? {})) {
    if (unmapped(n) || p.few || !p.ph || !p.phWk || !(p.ph in PH_SCORE) || !(p.phWk in PH_SCORE)) continue;
    wk[p.phWk]! += 1; now[p.ph]! += 1; total += 1;
  }
  const mv = (kind: PhaseMove["kind"], src: Record<string, PhaseLike> | null | undefined) => Object.entries(src ?? {})
    .filter(([n, p]) => !unmapped(n) && !p.few && p.ph && p.phWk && p.ph !== p.phWk && p.ph in PH_SCORE && p.phWk in PH_SCORE)
    .sort((a, b) => Math.abs(b[1].rk5) - Math.abs(a[1].rk5))
    .map(([name, p]): PhaseMove => ({ kind, name, from: p.phWk!, to: p.ph!, up: PH_SCORE[p.ph!]! > PH_SCORE[p.phWk!]! }));
  const moves = [...mv("sector", sectors), ...mv("industry", industries)];
  return { wk, now, total, moves, ups: moves.filter((m) => m.up).length, downs: moves.filter((m) => !m.up).length };
}

/** Status-line counts: EDGE ("likes") and WATCH, never merged. */
export function edgeCounts(inds: Record<string, { verdict: string[] }> | null | undefined): { likes: number | null; watch: number | null } {
  if (!inds) return { likes: null, watch: null };
  const v = Object.values(inds).map((t) => t.verdict?.[0]);
  return { likes: v.filter((x) => x === "EDGE").length, watch: v.filter((x) => x === "WATCH").length };
}

/* Hero sentence (9 Nov redesign, review OD-1 note / item 3). The ranking is mapFlowHero's, unchanged (plain.ts:453-456: return × money traded a day, two up, two down).
   Only the wording of the down side changes: no payload carries a flat or noise threshold for a group's return, so the down groups print their plain numbers instead of "lost",
   and when most of their stocks rose (today_slice rows[].ret, the same count the treemap underline draws) the sentence says so. */
export interface HeroBlock { label: string; ret: number | null; v: number; up?: number | null; n?: number | null }
const pc = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}%`;
export function mapHeroWords(blocks: HeroBlock[], windowWords: string): { text: string; title: string; ups: string[]; downs: string[] } {
  const flow = (b: HeroBlock) => (b.ret ?? 0) * b.v;
  const ups = blocks.filter((b) => b.ret != null && b.ret > 0).sort((a, b) => flow(b) - flow(a)).slice(0, 2);
  const downs = blocks.filter((b) => b.ret != null && b.ret < 0).sort((a, b) => flow(a) - flow(b)).slice(0, 2);
  const names = { ups: ups.map((b) => b.label), downs: downs.map((b) => b.label) };
  if (!ups.length && !downs.length) return { text: "No group has a return for this window yet.", title: "No block has a money-weighted return for this window.", ...names };
  const join = (xs: HeroBlock[]) => xs.map((x) => `${x.label} ${pc(x.ret!)}`).join(" and ");
  const br = (b: HeroBlock) => (b.up != null && b.n ? ` (${b.up} of ${b.n} stocks rose)` : "");
  const title = [...ups, ...downs].map((b) => `${b.label} ${pc(b.ret!)} on ${Math.round(b.v)} Cr a day${br(b)}`).join("; ") + ". Ranked by money moved (return × money traded a day). No payload sets a flat threshold for a group, so falls are printed as numbers, not called losses.";
  const maj = downs.filter((b) => b.up != null && b.n ? b.up * 2 > b.n : false);
  const yet = !downs.length || !maj.length ? "" : maj.length === downs.length ? `, yet most of ${downs.length > 1 ? "their" : "its"} stocks rose` : `; most of ${maj[0]!.label}'s stocks rose`;
  if (ups.length && downs.length) return { text: `Money went to ${join(ups)} ${windowWords}; ${join(downs)}${yet}.`, title, ...names };
  if (ups.length) return { text: `Money went to ${join(ups)} ${windowWords}; no group fell.`, title, ...names };
  return { text: `No group gained ${windowWords}; ${join(downs)}${yet}.`, title, ...names };
}

/* 9 Nov (review FIX-1): a sector band names itself first. On a narrow band the ₹ figure goes, then the return, then the title is cut with an ellipsis; the dropped numbers stay in the band's hover.
   Widths at the 12 px band font: title bold caps ~8.6 px a letter, mono figures ~7.3 px, 8 px gaps, 3 px padding each side. */
export function fitBand(title: string, sub: string | undefined, value: string, w: number): { title: string; sub: string | undefined; value: string | undefined } {
  const T = (t: string) => t.length * 8.6, M = (t: string) => t.length * 7.3 + 8, room = w - 8;
  if (T(title) + (sub ? M(sub) : 0) + M(value) <= room) return { title, sub, value };
  if (T(title) + M(value) <= room) return { title, sub: undefined, value };
  if (T(title) <= room) return { title, sub: undefined, value: undefined };
  const k = Math.max(3, Math.floor((room - 9) / 8.6));
  return { title: `${title.slice(0, k).trimEnd()}…`, sub: undefined, value: undefined };
}

