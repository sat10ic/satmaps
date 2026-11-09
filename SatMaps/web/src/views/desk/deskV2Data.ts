/* DESK v2 data layer (redesign pass, 9 Nov 2026). Pure functions: payload -> view rows. No DOM, no fetch.
   Brief: design/ux_overhaul/briefs/V2_DESK_2026-11.md. Reuses lib/deskData (mood words, size parts) and lib/tonightV2 (lift parser, lane names).
   Display only: no ranking, sizing or rule is changed here. "Ready" = setups.json readyAll; report card = stocks[s].graded.score_0_100. */
import { displayLabel, N_PROOF, type DeskLane, type Graded, type Mood, type SizeParts } from "@/lib/deskData";
import { LANE_NAMES, liftOf } from "@/lib/tonightV2";
import { moodVerdictWord } from "@/lib/plain";

export const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
export const isMood = (m: unknown): m is Mood => m === "sunny" || m === "bumpy" || m === "stormy";

/* ---------- block 2: lane x mood small multiples ---------- */
export type Tone = "up" | "down" | "ink";
export interface Cell { mood: Mood; n: number | null; drawn: boolean; mean: number | null; lo: number | null; hi: number | null; verdict: string; tone: Tone; hover: string }
export interface SmRow { id: string; name: string; short: string; unit: "lift" | "R"; cells: Record<Mood, Cell>; tonight: number | null; verdict: string; tone: Tone }

/* Short names for the answer sentence (plain words; the row label is the long name). */
export const SHORT: Record<string, string> = {
  IPO_SHALLOW_NARROW: "new listings", EP_8_12_GAP: "8–12% results jumps", A1_PULLBACK_RECLAIM: "pullback reclaims",
  WASHOUT: "washout dips", PRESENCE: "unusual buying", LEADER_PULLBACK: "leaders bought on a dip",
};
const toneOf = (verdict: string, lo: number | null, hi: number | null): Tone =>
  verdict.startsWith("Works") ? "up" : verdict.startsWith("Not working") || (hi !== null && hi < 0) ? "down" : "ink";

export function laneCell(lane: DeskLane, mood: Mood): Cell {
  const bm = lane.by_mood?.[mood];
  const n = typeof bm?.n === "number" ? bm.n : null;
  const enough = !!bm && bm.insufficient !== true && n !== null && n >= N_PROOF;
  const p = enough ? liftOf(bm!.number) : { mean: null, lo: null, hi: null };
  const drawn = enough && p.mean !== null;
  const verdict = moodVerdictWord(bm?.word ?? null, mood, n ?? 0);
  return {
    mood, n, drawn, mean: drawn ? p.mean : null, lo: drawn ? p.lo : null, hi: drawn ? p.hi : null, verdict,
    tone: drawn ? toneOf(verdict, p.lo, p.hi) : "ink",
    hover: bm ? `${verdict} · ${bm.word ?? ""}: ${bm.number ?? ""} (decision_strip.json lanes[${lane.id}].by_mood.${mood})` : `No study row for ${mood} markets`,
  };
}

/* Snipe ledger (leaders bought on a dip): last40 = the last 40 TRADES in that mood (sessions/from/to name the span). R, not lift.
   No evidence word in this payload: the verdict follows the likely range (wholly below 0 = not working, wholly above = works). */
export interface SnipeWindow { n?: number; meanR?: number | null; ci95?: [number, number] | null; insufficient?: boolean; sessions?: number; from?: string; to?: string }
export function snipeCell(byMood: Record<string, { last40?: SnipeWindow }> | null | undefined, mood: Mood): Cell {
  const w = byMood?.[mood]?.last40;
  const n = typeof w?.n === "number" ? w.n : null;
  const drawn = !!w && !w.insufficient && n !== null && n >= N_PROOF && typeof w.meanR === "number" && !!w.ci95;
  const lo = drawn ? w!.ci95![0] : null, hi = drawn ? w!.ci95![1] : null;
  const where = ` in ${mood} markets`;
  const verdict = !drawn ? `Not enough proof yet${where}` : hi! < 0 ? `Not working${where}` : lo! > 0 ? `Works${where}` : `Being tested${where}`;
  const span = w ? `last ${n ?? "?"} trades in ${mood} markets (${w.sessions ?? "?"} sessions, ${shortDay(w.from)}–${shortDay(w.to)})` : `no ${mood} window`;
  return {
    mood, n, drawn, mean: drawn ? w!.meanR! : null, lo, hi, verdict, tone: drawn ? toneOf(verdict, lo, hi) : "ink",
    hover: `${verdict} · ${span}${drawn ? `, ${sgn(w!.meanR!)}R per trade, likely range ${sgn(lo!)} to ${sgn(hi!)}R` : ""} (snipe_ledger_summary.json byMood.${mood}.last40)`,
  };
}

/* Rows: drawn when tonight's mood has n >= 20; otherwise folded into the thin list (one grey line). Works first, then losing, then the rest. */
export function smRows(
  lanes: (DeskLane & { tonight_count?: number | null })[] | null | undefined,
  snipe: Record<string, { last40?: SnipeWindow }> | null | undefined,
  mood: Mood,
): { drawn: SmRow[]; thin: SmRow[] } {
  const rows: SmRow[] = (lanes ?? []).map((l) => {
    const cells = Object.fromEntries(MOODS.map((m) => [m, laneCell(l, m)])) as Record<Mood, Cell>;
    return { id: l.id, name: LANE_NAMES[l.label] ?? displayLabel(l.label), short: SHORT[l.id] ?? displayLabel(l.label).toLowerCase(), unit: "lift", cells, tonight: typeof l.tonight_count === "number" ? l.tonight_count : null, verdict: cells[mood].verdict, tone: cells[mood].tone };
  });
  if (snipe) {
    const cells = Object.fromEntries(MOODS.map((m) => [m, snipeCell(snipe, m)])) as Record<Mood, Cell>;
    rows.push({ id: "LEADER_PULLBACK", name: "Leaders bought on a dip · last 40 trades", short: SHORT.LEADER_PULLBACK!, unit: "R", cells, tonight: null, verdict: cells[mood].verdict, tone: cells[mood].tone });
  }
  const rank = (r: SmRow) => (r.tone === "up" ? 0 : r.tone === "down" ? 2 : 1);
  return {
    drawn: rows.filter((r) => r.cells[mood].drawn).sort((a, b) => rank(a) - rank(b)),
    thin: rows.filter((r) => !r.cells[mood].drawn).sort((a, b) => (b.tonight ?? -1) - (a.tonight ?? -1)),
  };
}

/* Plain answer: "New listings work; leaders bought on a dip lose; the other 4 are unproven." */
export function worksSentence(drawn: SmRow[], thin: SmRow[]): string {
  const works = drawn.filter((r) => r.tone === "up"), lose = drawn.filter((r) => r.tone === "down");
  const rest = drawn.length + thin.length - works.length - lose.length;
  const list = (rs: SmRow[]) => rs.map((r) => r.short).join(" and ");
  const parts = [works.length ? `${cap(list(works))} work` : "Nothing is proven to work here"];
  if (lose.length) parts.push(`${list(lose)} lose`);
  if (rest > 0) parts.push(works.length || lose.length ? `the other ${rest} ${rest === 1 ? "is" : "are"} unproven` : `${rest} ${rest === 1 ? "is" : "are"} unproven`);
  return `${parts.join("; ")}.`;
}

/* x position (0-100 %) inside a cell; zero sits in the middle for every row. Lift clips at ±2.5 normal days, R at ±1R. */
export const SPAN: Record<SmRow["unit"], number> = { lift: 2.5, R: 1 };
export const cellX = (v: number, unit: SmRow["unit"]): number => 50 + 50 * Math.max(-1, Math.min(1, v / SPAN[unit]));

/* ---------- block 3: ready names ---------- */
export interface Ready { s: string; score: number; g: Graded; theme: string; bigBuyer: boolean; rank: number }
/* Every ready name that carries a report card, sorted by the report card (high first). rank = 1-based place among them. */
export function readyRanked(readyAll: string[] | null | undefined, stocks: Record<string, { th?: string; graded?: Graded | null }> | null | undefined, big: Set<string>): Ready[] {
  const out: Omit<Ready, "rank">[] = [];
  for (const s of readyAll ?? []) {
    const g = stocks?.[s]?.graded;
    if (!g || typeof g.score_0_100 !== "number") continue;
    out.push({ s, score: g.score_0_100, g, theme: stocks?.[s]?.th ?? "", bigBuyer: big.has(s) });
  }
  return out.sort((a, b) => b.score - a.score).map((r, i) => ({ ...r, rank: i + 1 }));
}
/* One decimal, never rounded up (58.8 stays 58.8). */
export const score1 = (v: number): string => (Math.floor(v * 10) / 10).toFixed(1);

export interface Dot { s: string; score: number; x: number; y: number; size: number; ready: boolean; big: boolean }
/* Beeswarm in 2-point bins, two dots side by side per bin. The dot size shrinks so the tallest bin fits the box height;
   nothing draws outside the box. Ready dots stack first (bottom). x = bin centre in %, dx = -1 | +1 half-dot offset, y = px from the bottom. */
export interface Dot { s: string; score: number; x: number; dx: number; y: number; size: number; ready: boolean; big: boolean }
export function swarm(all: { s: string; score: number; big: boolean }[], ready: Set<string>, boxH: number): { dots: Dot[]; maxBin: number } {
  const bins = new Map<number, { s: string; score: number; big: boolean }[]>();
  for (const c of all) { const b = Math.max(0, Math.min(49, Math.floor(c.score / 2))); (bins.get(b) ?? bins.set(b, []).get(b)!).push(c); }
  const maxBin = Math.max(1, ...[...bins.values()].map((v) => v.length));
  const rows = Math.ceil(maxBin / 2);
  const size = Math.max(3, Math.min(7, Math.floor(boxH / rows) - 1));
  const pitch = rows > 1 ? Math.min(size + 1, (boxH - size) / (rows - 1)) : 0;
  const dots: Dot[] = [];
  for (const [b, cs] of bins) {
    cs.sort((a, z) => Number(ready.has(z.s)) - Number(ready.has(a.s)) || z.score - a.score);
    cs.forEach((c, k) => dots.push({ s: c.s, score: c.score, x: b * 2 + 1, dx: k % 2 === 0 ? -1 : 1, y: Math.round(Math.floor(k / 2) * pitch * 10) / 10, size, ready: ready.has(c.s), big: c.big }));
  }
  return { dots, maxBin };
}

/* ---------- block 4: size waterfall ---------- */
export interface Step { key: string; word: string; factor: number; run: number; prev: number; hover: string }
export function sizeSteps(p: SizeParts, maturity: string | null, brakeReason: string | null | undefined, mood: Mood | null): Step[] {
  const frac = (f: number) => (f === 1 ? "×1" : f === 0.5 ? "½" : f === 0.25 ? "¼" : `×${f}`);
  const s1 = p.base, s2 = s1 * p.mood, s3 = s2 * p.pilot, s4 = s3 * p.brake;
  return [
    { key: "base", word: "normal", factor: 1, run: s1, prev: s1, hover: `Normal size ${pct(s1)} per trade. Assumption: no payload field holds the base size (lib/deskData BASE_PCT).` },
    { key: "mood", word: `mood ${frac(p.mood)}`, factor: p.mood, run: s2, prev: s1, hover: `${mood ? `${cap(mood)} market` : "Market mood"}: ${Math.round(p.mood * 100)}% of normal (setups.json snipes.sizeMultiplier).` },
    { key: "pilot", word: p.pilot < 1 ? `being tested ${frac(p.pilot)}` : "proven ×1", factor: p.pilot, run: s3, prev: s2, hover: `Evidence: ${Math.round(p.pilot * 100)}% of normal while the pullback lane is ${maturity ?? "not in payload"} (lab_provenance.json lanes[MANAS:MANAS_MA_PULLBACK].maturity).` },
    { key: "brake", word: `brake ${frac(p.brake)}`, factor: p.brake, run: s4, prev: s3, hover: `Losing-streak brake: ${p.brake === 1 ? "off" : `${Math.round(p.brake * 100)}% of normal`}${brakeReason ? ` (${brakeReason})` : ""} (snipe_ledger_summary.json brake).` },
  ];
}
export const pct = (v: number): string => `${Number(v.toFixed(2)).toString()}%`;

/* ---------- block 1: odds the mood holds ---------- */
export interface Odds { median: number | null; dots: { h: string; p: number | null }[]; any: boolean }
export function oddsView(t: { median_run_sessions?: number | null; p_holds?: Record<string, number | null> | null } | null | undefined): Odds {
  const p = t?.p_holds ?? {};
  const dots = ["5", "10", "20"].map((h) => ({ h, p: typeof p[h] === "number" ? p[h]! : null }));
  const median = typeof t?.median_run_sessions === "number" ? t.median_run_sessions : null;
  return { median, dots, any: median !== null || dots.some((d) => d.p !== null) };
}

/* ---------- block 5: room left ---------- */
export interface Cap { count: number; cap: number }
export interface LimitG { key: string; label: string; pct: number; limit: number; used: number; hit: boolean }
export function roomView(pos: { guardrails?: { trade_caps?: { today?: Partial<Cap>; week?: Partial<Cap> } }; limits?: { pnl?: Record<string, { pct?: number; drawdown_pct?: number; limit_pct?: number; used_fraction?: number; hit?: boolean }> } } | null | undefined) {
  const capOf = (c?: Partial<Cap>): Cap | null => (c && typeof c.cap === "number" ? { count: c.count ?? 0, cap: c.cap } : null);
  const LBL: [string, string][] = [["day", "day"], ["week", "week"], ["month", "month"], ["account", "from peak"]];
  const limits: LimitG[] = [];
  for (const [k, label] of LBL) {
    const r = pos?.limits?.pnl?.[k];
    if (!r || typeof r.limit_pct !== "number") continue;
    limits.push({ key: k, label, pct: (k === "account" ? r.drawdown_pct : r.pct) ?? 0, limit: r.limit_pct, used: Math.max(0, Math.min(1, Math.abs(r.used_fraction ?? 0))), hit: !!r.hit });
  }
  return { today: capOf(pos?.guardrails?.trade_caps?.today), week: capOf(pos?.guardrails?.trade_caps?.week), limits };
}

/* ---------- words ---------- */
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export function shortDay(iso: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso ?? "");
  return m ? `${Number(m[3])} ${MON[Number(m[2]) - 1]}` : "?";
}
export const sgn = (v: number): string => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;
export const cap = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);
export const inr = (v: number | null | undefined): string => (typeof v === "number" ? v.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : "n/a");
/* Setup code -> plain name from setups.json setupTypeEdge[].name; unknown code -> "setup". */
export function setupName(code: string | null | undefined, edge: { setupType?: string; name?: string }[] | null | undefined): string {
  const n = (edge ?? []).find((e) => e.setupType === code)?.name;
  return n ? n.charAt(0).toLowerCase() + n.slice(1) : "setup";
}
