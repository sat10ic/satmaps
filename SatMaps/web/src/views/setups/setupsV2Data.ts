/* SETUPS v2 data layer (overhaul v2 grammar pass, 9 Nov 2026). Pure functions: payload -> view rows. No DOM, no fetch.
   Brief: design/ux_overhaul/briefs/V2_SETUPS_2026-11.md. Every number on the v2 face passes through one of these functions,
   so the tests can pin each one to its payload field. Display only: no rule, rank or number definition changes here. */
import { COACHES, coachOf, moodVerdictWord, subWord, SUB_LABEL, isWeakSub, teacherName, TEACHER_TYPE, type CoachId, type SubKind } from "@/lib/plain";
import { N_PROOF, type Mood } from "@/lib/deskData";
import { liftOf } from "@/lib/tonightV2";

/* ---------- block 1: funnel ---------- */
export interface FunnelStep { key: string; label: string; n: number | null; share: number; hover: string }
export function funnelSteps(src: { names: number; cohorts: number | null | undefined; atTrigger: number; ready: number | null | undefined; desk: number; almost?: number; nearMiss?: number | null }): FunnelStep[] {
  const total = src.names || 1;
  const mk = (key: string, label: string, n: number | null | undefined, hover: string): FunnelStep => ({ key, label, n: n ?? null, share: n == null ? 0 : Math.max(0, Math.min(1, n / total)), hover });
  return [
    mk("names", "names", src.names, "Every name in today's setups universe (setups.json totals.names)."),
    mk("liquid", "liquid and sane", src.cohorts, "Liquid (at least ₹5 Cr traded a day) with a stop inside the wide band (gateBottleneck.cohorts). Assumption: tell me if wrong."),
    mk("trigger", "at the trigger", src.atTrigger, `Price is within half a normal day of its buy level and the setup is armed (totals.ready). Still untested.${src.almost != null ? ` ${src.almost} more are almost there (totals.almost).` : ""}`),
    mk("ready", "ready", src.ready, `Passes the four hard gates (cap, tight base, volume, room); the path gate is a soft margin (gateBottleneck.tiers.STRICT_READY).${src.nearMiss != null ? ` With one gate near: ${src.nearMiss}.` : ""}`),
    mk("desk", "on the desk", src.desk, "The names in block 2, ranked by the report card (deskBoard)."),
  ];
}

/* ---------- block 2: report-card swarm ---------- */
/* Dot strip: every graded stock binned by 2 points of score; desk names inked. Returns bins with stacked dots. */
export interface SwarmDot { s: string; score: number; desk: boolean }
export function swarm(stocks: Record<string, { graded?: { score_0_100?: number | null } | null }>, desk: Set<string>, binW = 2): { bins: Map<number, SwarmDot[]>; n: number; maxStack: number } {
  const bins = new Map<number, SwarmDot[]>();
  let n = 0;
  for (const [s, x] of Object.entries(stocks)) {
    const v = x.graded?.score_0_100;
    if (v == null || !Number.isFinite(v)) continue;
    n += 1;
    const b = Math.min(100 - binW, Math.floor(Math.max(0, Math.min(100, v)) / binW) * binW);
    const arr = bins.get(b) ?? [];
    arr.push({ s, score: v, desk: desk.has(s) });
    bins.set(b, arr);
  }
  for (const arr of bins.values()) arr.sort((a, b) => Number(a.desk) - Number(b.desk) || a.score - b.score);
  return { bins, n, maxStack: Math.max(0, ...[...bins.values()].map((a) => a.length)) };
}

/* Weakest measured sub-score as a short bar label ("big buyers: not tracked", "base: weak"); null when nothing is weak.
   Same weakest-first logic as EngineBoard.weakReasonOf; the face word for an untracked stock is "not tracked" (the stock is not on the big-buyer list at all). */
export interface GradedLike { base: number | null; nature: number | null; readiness: number | null; presence: number | null; presence_state?: string }
export const SUB_FACE: Record<SubKind, string> = { base: "base", nature: "mover", readiness: "ready", presence: "big buyers" };
export function subFaceWord(kind: SubKind, v: number | null | undefined, presenceState?: string): string {
  const w = subWord(kind, v, presenceState);
  return w === "not on the presence list" ? "not tracked" : w;
}
export function weakFace(g: GradedLike | null | undefined): string | null {
  if (!g) return null;
  const rows: [SubKind, number | null | undefined][] = [["base", g.base], ["nature", g.nature], ["readiness", g.readiness], ["presence", g.presence]];
  const measured = rows.filter((r): r is [SubKind, number] => r[1] != null && Number.isFinite(r[1]));
  const weakest = [...measured].sort((a, b) => a[1] - b[1])[0];
  if (!weakest) return null;
  const word = subWord(weakest[0], weakest[1], g.presence_state);
  return isWeakSub(word) ? `${SUB_LABEL[weakest[0]]}: ${subFaceWord(weakest[0], weakest[1], g.presence_state)}` : null;
}

/* Price ruler: wrong-below (stop), price, buy (child entry), base top (mother), first sell. Positions 0-100 on the row's own scale. */
export interface Ruler { min: number; max: number; x: (v: number) => number; marks: { k: "stop" | "px" | "buy" | "mother" | "sell"; v: number }[] }
export function ruler(p: { stop: number | null; px: number | null; buy: number | null; mother: number | null; sell: number | null }): Ruler | null {
  const marks = ([["stop", p.stop], ["px", p.px], ["buy", p.buy], ["mother", p.mother], ["sell", p.sell]] as const)
    .filter((m): m is readonly ["stop" | "px" | "buy" | "mother" | "sell", number] => m[1] != null && Number.isFinite(m[1]) && m[1] > 0)
    .map(([k, v]) => ({ k, v }));
  if (marks.length < 2 || p.buy == null || p.stop == null) return null;
  const lo = Math.min(...marks.map((m) => m.v)), hi = Math.max(...marks.map((m) => m.v));
  const pad = (hi - lo) * 0.04 || hi * 0.01;
  const min = lo - pad, max = hi + pad;
  return { min, max, x: (v) => ((v - min) / (max - min)) * 100, marks };
}

/* Short face form of the payload's style words; the full text stays in the hover. Display only. */
export function actionFace(styleWords: string | null | undefined): string {
  const t = (styleWords ?? "").toLowerCase();
  if (!t) return "No buy style published tonight";
  const valid = /valid (\d+) sessions?/.exec(t)?.[1];
  if (/trigger/.test(t) && /limit order/.test(t)) return `Buy only at the trigger, limit order${valid ? `, ${valid} sessions` : ""}`;
  return styleWords!.length > 60 ? `${styleWords!.slice(0, 57)}…` : styleWords!;
}

/* ---------- block 3: coaches in this mood ---------- */
/* Assumption (brief §2): coach <-> decision_strip lane. The lane name is in the row hover so the mapping is visible. */
export const COACH_LANE: Record<CoachId, string> = { MANAS: "A1_PULLBACK_RECLAIM", UMANG: "EP_8_12_GAP", SAKATA: "WASHOUT", CHHIRAG: "IPO_SHALLOW_NARROW" };
export interface ByMoodCell { word?: string; number?: string; n?: number | null; insufficient?: boolean; asof?: string }
export interface LaneLike { id: string; label: string; evidence_word?: string; by_mood?: Record<string, ByMoodCell> | null }
export interface MoodBar { mood: Mood; n: number | null; mean: number | null; lo: number | null; hi: number | null; proof: boolean; word: string }
export interface FiredBar { id: string; name: string; fired: number }
export interface CoachRow {
  id: CoachId; name: string; edge: string; laneId: string; laneLabel: string | null; verdict: string; works: boolean;
  cur: MoodBar | null; moods: MoodBar[]; proof: boolean; onDesk: string[]; fired: FiredBar[]; firedTotal: number; checks: number; asof: string | null; hover: string;
}
const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
function moodBar(lane: LaneLike | undefined, mood: Mood): MoodBar | null {
  const bm = lane?.by_mood?.[mood];
  if (!lane || !bm) return null;
  const n = typeof bm.n === "number" ? bm.n : null;
  const proof = bm.insufficient !== true && n != null && n >= N_PROOF;
  const p = proof ? liftOf(bm.number) : { mean: null, lo: null, hi: null };
  return { mood, n, mean: p.mean, lo: p.lo, hi: p.hi, proof: proof && p.mean != null, word: moodVerdictWord(bm.word ?? lane.evidence_word ?? null, mood, n) };
}
export function coachRows(
  lanes: LaneLike[] | null | undefined, mood: Mood | null, desk: { s: string; setupType: string | null }[],
  teach: { setups?: { setup_id: string; teacher: string }[]; diagnostics?: Record<string, { fired?: number }> } | null | undefined,
  typeName: (k: string) => string,
): CoachRow[] {
  const byId = new Map((lanes ?? []).map((l) => [l.id, l]));
  return COACHES.map((c) => {
    const lane = byId.get(COACH_LANE[c.id]);
    const cur = mood ? moodBar(lane, mood) : null;
    const moods = MOODS.map((m) => moodBar(lane, m)).filter((x): x is MoodBar => !!x);
    const verdict = cur?.word ?? (mood ? moodVerdictWord(null, mood, 0) : "Not enough proof yet");
    const rows = (teach?.setups ?? []).filter((t) => t.teacher === c.teacher);
    const fired = rows.map((t) => ({ id: t.setup_id, name: TEACHER_TYPE[t.setup_id] ? typeName(TEACHER_TYPE[t.setup_id]!) : teacherName(t.setup_id), fired: teach?.diagnostics?.[t.setup_id]?.fired ?? 0 }))
      .sort((a, b) => b.fired - a.fired);
    const onDesk = desk.filter((d) => coachOf(d.setupType) === c.id).map((d) => d.s);
    const bm = lane?.by_mood?.[mood ?? ""];
    return {
      id: c.id, name: c.name, edge: c.edge, laneId: COACH_LANE[c.id], laneLabel: lane?.label ?? null, verdict, works: verdict.startsWith("Works"),
      cur, moods, proof: !!cur?.proof, onDesk, fired, firedTotal: fired.reduce((s, f) => s + f.fired, 0), checks: rows.length, asof: bm?.asof ?? null,
      hover: `${c.name}: ${c.edge}. Mood figure from the study lane "${lane?.label ?? COACH_LANE[c.id]}" (decision_strip.json lanes[${COACH_LANE[c.id]}].by_mood.${mood ?? "?"}): ${bm ? `${bm.word ?? ""}: ${bm.number ?? ""}` : "no row"}. Mapping coach to lane is an assumption.`,
    };
  }).sort((a, b) => Number(b.proof) - Number(a.proof) || Number(b.works) - Number(a.works) || (b.cur?.mean ?? -9) - (a.cur?.mean ?? -9) || b.onDesk.length - a.onDesk.length || b.firedTotal - a.firedTotal);
}

/* ---------- block 4: past triggers and the paper ledger ---------- */
export interface TrigDot { s: string; r: number; stopped: boolean; kind: "stop" | "win" | "flat"; col: number; stack: number }
export const TRIG_MIN = -1.25, TRIG_MAX = 4, TRIG_BIN = 0.25;
/* Beeswarm by 0.25 R columns; values beyond +4 R sit in the last column (counted in `over`). */
export function triggerDots(rows: { s: string; now: number; stopped: boolean }[]): { dots: TrigDot[]; cols: number; maxStack: number; over: number; median: number | null; up1: number; stopped: number } {
  const cols = Math.round((TRIG_MAX - TRIG_MIN) / TRIG_BIN);
  const counts = new Array<number>(cols).fill(0);
  const sorted = [...rows].sort((a, b) => a.now - b.now);
  let over = 0;
  const dots = sorted.map((r) => {
    if (r.now > TRIG_MAX) over += 1;
    const col = Math.max(0, Math.min(cols - 1, Math.floor((Math.max(TRIG_MIN, Math.min(TRIG_MAX - 1e-9, r.now)) - TRIG_MIN) / TRIG_BIN)));
    const stack = counts[col]!; counts[col] = stack + 1;
    const kind: TrigDot["kind"] = r.stopped ? "stop" : r.now >= 1 ? "win" : "flat";
    return { s: r.s, r: r.now, stopped: r.stopped, kind, col, stack };
  });
  const v = sorted.map((r) => r.now);
  const median = v.length ? (v.length % 2 ? v[(v.length - 1) / 2]! : (v[v.length / 2 - 1]! + v[v.length / 2]!) / 2) : null;
  return { dots, cols, maxStack: Math.max(0, ...counts), over, median, up1: rows.filter((r) => !r.stopped && r.now >= 1).length, stopped: rows.filter((r) => r.stopped).length };
}
export const trigX = (r: number): number => ((Math.max(TRIG_MIN, Math.min(TRIG_MAX, r)) - TRIG_MIN) / (TRIG_MAX - TRIG_MIN)) * 100;

export interface LedgerCell { n?: number; sessions?: number; meanR?: number | null; ci95?: [number, number] | null; winPct?: number | null; from?: string; to?: string; insufficient?: boolean }
export interface LedgerView { scope: "mood" | "all"; n: number; sessions: number | null; mean: number | null; lo: number | null; hi: number | null; win: number | null; from: string | null; to: string | null; proof: boolean; label: string }
/* In this mood: byMood[mood].last40 (falls back to last20); all states: byLane.LEADER_PULLBACK.all (falls back to byState.ALL). */
export function ledgerView(ls: { byMood?: Record<string, { last20?: LedgerCell; last40?: LedgerCell; all?: LedgerCell }>; byLane?: Record<string, { all?: LedgerCell }>; byState?: Record<string, LedgerCell & { all?: LedgerCell }> } | null | undefined, mood: Mood | null, scope: "mood" | "all"): LedgerView | null {
  if (!ls) return null;
  let c: LedgerCell | undefined; let label: string;
  if (scope === "mood") {
    const m = mood ? ls.byMood?.[mood] : undefined;
    c = m?.last40 ?? m?.last20;
    label = c ? `in this state · last ${c.sessions ?? "?"} sessions (${c.n ?? 0} trades)` : "in this state · no trades yet";
  } else {
    c = ls.byLane?.LEADER_PULLBACK?.all ?? ls.byState?.ALL?.all ?? (ls.byState?.ALL as LedgerCell | undefined);
    label = c ? `all states · ${c.sessions ?? "?"} sessions (${c.n ?? 0} trades)` : "all states · no trades yet";
  }
  if (!c) return null;
  const n = c.n ?? 0;
  return { scope, n, sessions: c.sessions ?? null, mean: c.meanR ?? null, lo: c.ci95?.[0] ?? null, hi: c.ci95?.[1] ?? null, win: c.winPct ?? null, from: c.from ?? null, to: c.to ?? null, proof: n >= N_PROOF && c.insufficient !== true && c.meanR != null, label };
}
/* x on the ledger axis, -1 to +1 R */
export const ledX = (v: number): number => ((Math.max(-1, Math.min(1, v)) + 1) / 2) * 100;

/* One explainer line, three terms (coherence rule 6). */
export const SETUPS_V2_EXPLAIN = "ready = at its trigger · report card = 0–100 score · coach = one of four specialists";
