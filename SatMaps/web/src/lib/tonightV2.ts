/* TONIGHT v2 data layer (overhaul v2 grammar pass, 8 Nov 2026). Pure functions: payload -> view rows. No DOM, no fetch.
   Brief: design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md. Reuses lib/deskData for mood, lift parsing and the ribbon. */
import { displayLabel, MOOD_OF_STATE, N_PROOF, parseMeanCi, type DeskLane, type Mood } from "./deskData";
import { moodVerdictWord } from "./plain";

/* ---------- block 1: size meter ---------- */
export const SIZE_STOPS: { mult: number; word: string }[] = [
  { mult: 0, word: "none" }, { mult: 0.25, word: "quarter" }, { mult: 0.5, word: "half" }, { mult: 1, word: "full" },
];
/* Index of tonight's stop on the meter; an off-grid multiplier sits between stops (fractional index). null = not published. */
export function sizeStop(mult: number | null | undefined): number | null {
  if (mult == null || !Number.isFinite(mult)) return null;
  const m = Math.max(0, Math.min(1, mult));
  for (let i = 0; i < SIZE_STOPS.length - 1; i++) {
    const a = SIZE_STOPS[i]!.mult, b = SIZE_STOPS[i + 1]!.mult;
    if (m >= a && m <= b) return i + (m - a) / (b - a);
  }
  return SIZE_STOPS.length - 1;
}

/* ---------- block 1: large vs small caps, 1 month ---------- */
export interface CapBar { key: "large" | "small"; label: string; pct: number }
export function capBars(state: { nifty_1m_pct?: number | null; smallcap_1m_pct?: number | null } | null | undefined): CapBar[] {
  const out: CapBar[] = [];
  if (typeof state?.nifty_1m_pct === "number") out.push({ key: "large", label: "Large caps", pct: state.nifty_1m_pct });
  if (typeof state?.smallcap_1m_pct === "number") out.push({ key: "small", label: "Small caps", pct: state.smallcap_1m_pct });
  return out;
}

/* ---------- block 2: lanes in tonight's mood ---------- */
export interface LedgerLane { n_frozen?: number; n_open?: number; n_resolved?: number; n_unresolvable?: number; n_void?: number; n_not_filled?: number; first_session?: string | null; net_r?: { n?: number; winPct?: number | null } | null }
export type Dot = "won" | "lost" | "open" | "void";
export interface PaperView { dots: Dot[]; total: number; won: number; lost: number; open: number; void: number; since: string | null }
/* decision_strip lane id -> lane_ledgers lane id. The pullback lane names its ledger in its evidence text ("lane F17_LEADER_N10"). */
export const LEDGER_OF: Record<string, string> = { A1_PULLBACK_RECLAIM: "F17_LEADER_N10", WASHOUT: "WASHOUT", EP_8_12_GAP: "EP" };
export function ledgerIdOf(lane: Pick<DeskLane, "id" | "evidence_number">): string | null {
  const m = /\blane ([A-Z0-9_:]+) (?:resolved|has)/.exec(lane.evidence_number ?? "");
  return LEDGER_OF[lane.id] ?? m?.[1] ?? null;
}
/* 20 dots = every paper entry of the lane, shared out by largest remainder (a waffle row, not the last 20 in time:
   the payload carries counts, not the order of entries). won/lost from net_r.winPct over resolved fills. */
export function paperView(l: LedgerLane | null | undefined, dotsN = 20): PaperView | null {
  if (!l || !l.n_frozen) return null;
  const filled = l.net_r?.n ?? 0, wp = l.net_r?.winPct ?? null;
  const won = filled > 0 && wp != null ? Math.round(filled * (wp > 1 ? wp / 100 : wp)) : 0;
  const lost = Math.max(0, filled - won);
  const voided = (l.n_unresolvable ?? 0) + (l.n_void ?? 0);
  const open = Math.max(0, l.n_frozen - won - lost - voided);
  const total = won + lost + open + voided;
  const parts: [Dot, number][] = [["won", won], ["lost", lost], ["open", open], ["void", voided]];
  const raw = parts.map(([k, v]) => ({ k, v, q: (v / total) * dotsN }));
  const base = raw.map((r) => ({ ...r, f: Math.floor(r.q) }));
  let left = dotsN - base.reduce((s, r) => s + r.f, 0);
  for (const r of [...base].sort((a, b) => (b.q - b.f) - (a.q - a.f))) { if (left <= 0) break; if (r.v > 0) { r.f += 1; left -= 1; } }
  const dots: Dot[] = base.flatMap((r) => Array.from({ length: r.f }, () => r.k));
  return { dots, total, won, lost, open, void: voided, since: l.first_session ?? null };
}

export interface LaneV2 {
  id: string; name: string; verdict: string; works: boolean; n: number | null; mean: number | null; lo: number | null; hi: number | null;
  proof: boolean; tonight: number; names: string[]; paper: PaperView | null; hover: string; asof: string | null;
}
/* Mean and likely range from the study text. Two phrasings exist in the payload: "... at D20 +0.62 (n 159, CI +0.16 to +1.11 ...)"
   (deskData.parseMeanCi) and "lift +1.38 (n 56, CI +0.39 to +2.35) - not past the multiple-testing check" (EP, bumpy). */
export function liftOf(text: string | null | undefined): { mean: number | null; lo: number | null; hi: number | null } {
  const p = parseMeanCi(text);
  if (p.mean !== null) return p;
  const m = /\blift\s+([+−-]\d+(?:\.\d+)?)/.exec(text ?? "");
  return { ...p, mean: m ? Number(m[1]!.replace("−", "-")) : null };
}
export const LANE_NAMES: Record<string, string> = {
  "IPO shallow-narrow base": "New listings resting in a tight base", "EP gap 8-12%": "Jumped 8–12% on results day",
  "Pullback reclaim (21/50 MA)": "Strong stocks that pulled back and recovered", "Washout dip": "Washout dip", "Presence / unusual buying": "Unusual buying",
};
export function laneV2(lane: DeskLane & { examples?: string[] }, mood: Mood, ledgers: Record<string, LedgerLane> | null | undefined): LaneV2 {
  const bm = lane.by_mood?.[mood];
  const n = typeof bm?.n === "number" ? bm.n : null;
  const proof = !!bm && bm.insufficient !== true && n !== null && n >= N_PROOF;
  const p = proof ? liftOf(bm!.number) : { mean: null, lo: null, hi: null };
  const verdict = moodVerdictWord(bm?.word ?? lane.evidence_word ?? null, mood, n);
  const lid = ledgerIdOf(lane);
  return {
    id: lane.id, name: LANE_NAMES[lane.label] ?? displayLabel(lane.label), verdict, works: verdict.startsWith("Works"),
    n, mean: p.mean, lo: p.lo, hi: p.hi, proof: proof && p.mean !== null, tonight: lane.tonight_count ?? 0, names: lane.examples ?? [],
    paper: lid ? paperView(ledgers?.[lid]) : null, asof: bm?.asof ?? null,
    hover: `${verdict}. ${bm ? `${bm.word ?? ""}: ${bm.number ?? ""}` : "No study row for this mood."} Names tonight (${lane.tonight_count ?? 0}): ${(lane.examples ?? []).join(", ") || "none"}.`,
  };
}
/* Proof rows first: rows whose verdict says Works on top, then by lift high to low; then the rest by names tonight. */
export function lanesV2(lanes: (DeskLane & { examples?: string[] })[] | null | undefined, mood: Mood, ledgers: Record<string, LedgerLane> | null | undefined): { proof: LaneV2[]; thin: LaneV2[] } {
  const rows = (lanes ?? []).map((l) => laneV2(l, mood, ledgers));
  return {
    proof: rows.filter((r) => r.proof).sort((a, b) => Number(b.works) - Number(a.works) || (b.mean ?? 0) - (a.mean ?? 0)),
    thin: rows.filter((r) => !r.proof).sort((a, b) => b.tonight - a.tonight),
  };
}
export const moodOf = (state: string | null | undefined): Mood | null => (state ? MOOD_OF_STATE[state] ?? null : null);
/* x position (0-100 %) on the lift axis, which runs from -1 to +2.5 normal days (the widest whisker in the payload is +2.35). */
export const LIFT_MIN = -1, LIFT_MAX = 2.5;
export const liftX = (v: number): number => ((Math.max(LIFT_MIN, Math.min(LIFT_MAX, v)) - LIFT_MIN) / (LIFT_MAX - LIFT_MIN)) * 100;

/* ---------- block 4: the open ---------- */
/* Plain action line from decision_strip.sentence.implication ("favour liquid pullback reclaims; skip small-cap breakouts"). */
export function actionLine(implication: string | null | undefined): string {
  const t = (implication ?? "").trim();
  if (!t) return "No market read tonight: no new buys.";
  const s = t.replace(/\bfavour\b/i, "Favour").replace(/^./, (c) => c.toUpperCase());
  return s.endsWith(".") ? s : `${s}.`;
}
