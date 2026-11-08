/* DESK data layer (UX overhaul v2, step 2). Pure functions: payload -> view rows. No DOM, no fetch.
   Every number on the desk comes through one of these functions, so the tests can pin each one to its payload field. */

export type Mood = "sunny" | "bumpy" | "stormy";

/* Router / effective state -> mood word. EXPANDING = sunny, CHOPPY = bumpy, FLUSH = stormy (mood_calendar rule). */
export const MOOD_OF_STATE: Record<string, Mood> = { EXPANDING: "sunny", CHOPPY: "bumpy", CHOP: "bumpy", FLUSH: "stormy" };
export const STATE_WORD: Record<string, string> = { EXPANDING: "expanding", CHOPPY: "choppy", CHOP: "choppy", FLUSH: "washout", TRENDING: "trending" };
export const PHASE_WORD: Record<string, string> = { FLUSH: "washout", BOUNCE: "bounce", FAILED_RALLY: "failed rally", ROTATION: "rotation", TREND: "trend" };
export const N_PROOF = 20;

/* Mood headline for one tier: "Mood: bumpy for small and mid caps (choppy)". Unknown state -> "not read". */
export function tierHeadline(state: string | null | undefined, tier: "small" | "large"): string {
  const mood = state ? MOOD_OF_STATE[state] : undefined;
  const word = state ? STATE_WORD[state] ?? state.toLowerCase() : "not read";
  if (tier === "small") return `Mood: ${mood ?? "not read"} for small and mid caps (${word})`;
  return `large caps ${mood ?? "not read"} (${word})`;
}

/* ---------- ribbon ---------- */
export interface CalSession { mood?: string | null; router?: string | null; phase?: string | null }
export interface RibbonCell { date: string; mood: Mood | null; router: string | null; phase: string | null; tick: boolean; today?: boolean }

/* The last `count` sessions with a mood before tonight, then tonight as the outlined right edge.
   tick = the router state changed from the previous cell (transition). Tonight's mood comes from decision_strip.tonight_mood. */
export function buildRibbon(
  sessions: Record<string, CalSession>,
  tonight: string,
  count: number,
  today: { mood: Mood | null; router: string | null; phase: string | null },
): RibbonCell[] {
  const dates = Object.keys(sessions).filter((d) => d < tonight && sessions[d]).sort();
  const hist: RibbonCell[] = [];
  for (const d of dates) {
    const s = sessions[d]!;
    const mood = (s.mood as Mood | null) ?? (s.router ? MOOD_OF_STATE[s.router] ?? null : null);
    if (!mood) continue;
    const router = s.router ?? null;
    const prev = hist[hist.length - 1];
    hist.push({ date: d, mood, router, phase: s.phase ?? null, tick: !!prev && prev.router !== null && router !== null && prev.router !== router });
  }
  const tail = hist.slice(-(Math.max(1, count) - 1));
  const last = tail[tail.length - 1];
  const todayCell: RibbonCell = { date: tonight, mood: today.mood, router: today.router, phase: today.phase, tick: !!last && last.router !== null && today.router !== null && last.router !== today.router, today: true };
  return [...tail, todayCell];
}

/* ---------- block 2: lanes by mood ---------- */
export interface ByMood { word?: string; number?: string; n?: number | null; insufficient?: boolean; asof?: string }
export interface DeskLane { id: string; label: string; tonight_count: number; source?: string; by_mood?: Record<string, ByMood> | null; evidence_word?: string; evidence_number?: string }
export interface LaneRow { id: string; label: string; tonight: number; n: number | null; mean: number | null; lo: number | null; hi: number | null; state: "proof" | "grey"; unit: string; hover: string }

const MINUS = /−/g;
export const num = (s: string): number => Number(s.replace(MINUS, "-"));

/* Mean from the number string ("... at D20 +0.62 (n 159, CI +0.16 to +1.11, ...)"). The CI is not a field in this payload, so it is parsed from the text and flagged. */
export function parseMeanCi(text: string | undefined | null): { mean: number | null; lo: number | null; hi: number | null } {
  const t = text ?? "";
  const m = /\bD\d+\s+([+−-]\d+(?:\.\d+)?)/.exec(t);
  const c = /CI\s+([+−-]\d+(?:\.\d+)?)\s+to\s+([+−-]\d+(?:\.\d+)?)/.exec(t);
  return { mean: m ? num(m[1]!) : null, lo: c ? num(c[1]!) : null, hi: c ? num(c[2]!) : null };
}

export function laneRow(lane: DeskLane, mood: Mood): LaneRow | null {
  const bm = lane.by_mood?.[mood];
  if (!bm) return null;
  const n = typeof bm.n === "number" ? bm.n : null;
  const insufficient = bm.insufficient === true || n === null || n < N_PROOF;
  const parsed = parseMeanCi(bm.number);
  return {
    id: lane.id, label: displayLabel(lane.label), tonight: lane.tonight_count, n,
    mean: insufficient ? null : parsed.mean, lo: insufficient ? null : parsed.lo, hi: insufficient ? null : parsed.hi,
    state: insufficient || parsed.mean === null ? "grey" : "proof",
    unit: "ADR lift", hover: `${bm.word ?? ""}: ${bm.number ?? ""}`,
  };
}

/* Snipe ledger by mood (the one per-mood R ledger in the payloads): last 40 sessions of the mood. */
export interface SnipeWindow { n?: number; meanR?: number | null; ci95?: [number, number] | null; insufficient?: boolean; sessions?: number }
export function snipeRow(byMood: Record<string, { last40?: SnipeWindow }> | undefined, mood: Mood): LaneRow | null {
  const w = byMood?.[mood]?.last40;
  if (!w) return null;
  const n = typeof w.n === "number" ? w.n : null;
  const ok = !w.insufficient && n !== null && n >= N_PROOF && typeof w.meanR === "number" && !!w.ci95;
  return {
    id: "LEADER_PULLBACK", label: "Pullback dip-buy (leader, last 40)", tonight: 0, n,
    mean: ok ? w.meanR! : null, lo: ok ? w.ci95![0] : null, hi: ok ? w.ci95![1] : null,
    state: ok ? "proof" : "grey", unit: "R", hover: `${mood}, last 40 sessions, realised R`,
  };
}

/* Bar colour rule (comp rule kept): green only when CI low > 0; rust only when CI high < 0; otherwise ink. */
export function barTone(r: Pick<LaneRow, "lo" | "hi">): "up" | "down" | "ink" {
  if (r.lo !== null && r.lo > 0) return "up";
  if (r.hi !== null && r.hi < 0) return "down";
  return "ink";
}
export const clip1 = (v: number) => Math.max(-1, Math.min(1, v));

/* ---------- block 3: candidates ---------- */
export interface Graded { score_0_100?: number | null; base?: number | null; nature?: number | null; readiness?: number | null; presence?: number | null }
export interface Cand { s: string; score: number; g: Graded; theme: string; bigBuyer: boolean }
export function candidates(stocks: Record<string, { th?: string; graded?: Graded | null }>, bigBuyers: Set<string>): Cand[] {
  const out: Cand[] = [];
  for (const [s, v] of Object.entries(stocks)) {
    const g = v.graded;
    if (!g || typeof g.score_0_100 !== "number") continue;
    out.push({ s, score: g.score_0_100, g, theme: v.th ?? "", bigBuyer: bigBuyers.has(s) });
  }
  return out.sort((a, b) => b.score - a.score);
}

/* ---------- block 4: size ---------- */
export const BASE_PCT = 2.0; /* Assumption: no payload field holds the base size; the desk prints it. */
export interface SizeParts { base: number; mood: number; pilot: number; brake: number; size: number }
export function sizeParts(moodMult: number, maturity: string | null | undefined, brake: { active?: boolean; strikeMultiplier?: number } | null | undefined): SizeParts {
  const mood = Number.isFinite(moodMult) ? moodMult : 1;
  const pilot = maturity === "EXPERIMENTAL" || maturity === "CONTRADICTED" || maturity === "UNPROVEN" ? 0.25 : 1;
  const brk = brake?.active && typeof brake.strikeMultiplier === "number" ? brake.strikeMultiplier : 1;
  return { base: BASE_PCT, mood, pilot, brake: brk, size: BASE_PCT * mood * pilot * brk };
}

export interface BoardRow { s: string; setupType?: string; pivot?: number; stop?: number; rr?: number }
export function orderText(top: BoardRow | undefined, size: number): string {
  if (!top) return "No candidate on the desk board tonight.";
  return `Buy ${top.s} above ${top.pivot ?? "n/a"}, stop ${top.stop ?? "n/a"}, ${size.toFixed(2)}% of capital (${top.setupType ?? "setup"}, ${top.rr ?? "n/a"} R). Analytics, not advice.`;
}

/* ---------- block 5: holdings ---------- */
export function exitLine(lane: DeskLane): string {
  const name = displayLabel(lane.label);
  if (/WASHOUT/i.test(lane.id)) return `${name} · tonight · exit X5, trailing (web/tools/lanes.py:124)`;
  return `${name} · tonight · exit rule: not in any payload`;
}

/* Display names: the payload label reads "Presence / unusual buying"; the desk says it in plain words. */
export function displayLabel(label: string): string {
  return label.replace(/presence \/ unusual buying/i, "Unusual buying").replace(/presence/gi, "unusual buying");
}

