/* The declutter lists (owner decision 2026-11-01): ONE ranked list for RADAR (all lanes, 15 rows or fewer) and ONE plan list for PLANS (grouped by lane, each row an if/then line).
   Both read decisions.json only (decision-record rows keyed lane:subject); the presence row, when there is one, adds the exception bar and the attention level. Pure: tests feed fixtures.
   Face words come from the glossary; codes live in `hover` (an attribute), never in face text. */
import { attLevel, capLevel3, staleOverride, type AttLevel } from "./attention";
import { callWord, face, hover as gHover, isAct } from "./glossary";
import type { DecisionRow, DecisionsLoad } from "./decisions";
import { excCells, px2, type Presence, type PresRow } from "./presence";
import { callFor, callKindOf, reasonOf, riskOf } from "./tonight";
import type { CallKind } from "@/components/foundation/DecisionRow";

export interface LaneChip { id: string; label: string; lanes: readonly string[] }
export const LANE_CHIPS: readonly LaneChip[] = [
  { id: "all", label: "All", lanes: [] },
  { id: "unusual", label: "Unusual buying", lanes: ["PRESENCE"] },
  { id: "dip", label: "Strong dip", lanes: ["LEADER_PULLBACK"] },
  { id: "results", label: "Results", lanes: ["EARNINGS_REACTION"] },
  { id: "ipo", label: "IPO", lanes: ["IPO_WINDOW"] },
  { id: "setup", label: "Setup forming", lanes: ["SETUP", "PULLBACK_REACCUM", "IN_PLAY", "WASHOUT"] },
];
const LIST_LANES = new Set(LANE_CHIPS.flatMap((c) => c.lanes));
export const laneChipOf = (lane: string): LaneChip | undefined => LANE_CHIPS.find((c) => c.lanes.includes(lane));
/* TEACHER:* lanes are the teacher setups (decisions.json source "teachers"): always labelled EXPERIMENTAL · attention only, never a plan. */
export const laneFace = (lane: string): string => (lane.startsWith("TEACHER") ? "Teacher setup · EXPERIMENTAL · attention only" : (laneChipOf(lane)?.label ?? "Setup forming"));

/* a live idea: ranked by the record, not expired, not broken. THEME_ROTATION rows are groups, not names: they stay out of a list of names. */
export const isLive = (r: DecisionRow): boolean => r.attention_rank !== null && r.subject_kind === "security" && LIST_LANES.has(r.lane) && r.lifecycle_state !== "EXPIRED" && r.lifecycle_state !== "INVALIDATED";

export interface ListRow {
  key: string; sym: string; lane: string; name: string; reason: string; call: string; callKind: CallKind; risk: string; att: AttLevel; act: boolean; mt: string; hover: string;
  cells: boolean[] | null; n: number; trigger: number | null; stop: number | null; decideBy: string | null;
}
const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
export function decideBy(expiry: string | null | undefined): string | null {
  if (!expiry || !/^\d{4}-\d{2}-\d{2}$/.test(expiry)) return null; return `decide by ${DOW[new Date(`${expiry}T00:00:00Z`).getUTCDay()]}`;
}
const wrongIf = (stop: number | null) => (stop != null ? `wrong if < ₹${px2(stop)}` : "no wrong-if level");
const stopFar = (r: DecisionRow): boolean => { const e = r.plan.entry ?? r.trigger?.price ?? null, s = r.plan.stop; return e != null && s != null && e > 0 && (e - s) / e > 0.08; };

function hoverOf(r: DecisionRow, pr?: PresRow): string {
  const ev = r.evidence.slice(0, 3).map((e) => `${e.kind === "disclosed" ? "■ disclosed" : "◇ inferred"}: ${e.text}`);
  return [`${r.subject}: ${laneFace(r.lane)} · ${r.lifecycle_reason}`, pr?.plain ?? "", ...ev, r.countercase[0] ? `Against: ${r.countercase[0]}` : "", `Code names: lane ${r.lane}, lifecycle ${r.lifecycle_state}, ${gHover(r.maturity)}`].filter(Boolean).join("\n");
}

export function dr2row(r: DecisionRow, P: Presence | null, level: AttLevel): ListRow {
  const pr = r.lane === "PRESENCE" ? P?.rows.find((x) => x.s === r.subject) : undefined;
  const act = isAct({ actionable: r.actionable.value, maturity: r.maturity, lifecycle: r.lifecycle_state, stale: r.stale });
  const c = pr ? callFor(pr, r) : { word: callWord(r.lifecycle_state, act), act, mt: r.maturity as string };
  const trig = r.trigger?.price ?? r.plan.entry ?? null, stop = r.plan.stop;
  return {
    key: r.row_id, sym: r.subject, lane: r.lane, name: r.subject, reason: pr ? reasonOf(pr) : trig != null ? `${laneFace(r.lane)} · trigger ₹${px2(trig)}` : laneFace(r.lane), call: c.word, callKind: callKindOf(c.word),
    risk: pr ? riskOf(pr) : r.capacity.meets_floor === false ? face("THIN") : stopFar(r) ? face("FAR") : "", att: pr ? level : 0, act: c.act, mt: r.maturity, hover: hoverOf(r, pr),
    cells: pr ? excCells(pr).map((x) => x.on) : null, n: pr?.exceptionCount ?? 0, trigger: trig, stop, decideBy: decideBy(r.expiry),
  };
}

/* the "All" list takes the best of every lane in turn, so unusual buying is never pushed off the page by a lane with many triggered rows */
function roundRobin(rows: DecisionRow[], max: number): DecisionRow[] {
  const lanes = LANE_CHIPS.filter((c) => c.lanes.length).map((c) => rows.filter((r) => c.lanes.includes(r.lane))), out: DecisionRow[] = [];
  for (let i = 0; out.length < max && lanes.some((l) => i < l.length); i++) for (const l of lanes) if (i < l.length && out.length < max) out.push(l[i]!);
  return out;
}
export interface RankedList { rows: ListRow[]; total: number; chips: { chip: LaneChip; n: number }[]; stale: boolean; nAct: number }
/* ONE ranked list, 15 rows or fewer. `chip` filters by lane; the chip counts are over every live row. A stale or degraded record demotes every FLASH to CONTEXT. */
export function rankedList(l: DecisionsLoad | null, P: Presence | null, chip = "all", max = 15): RankedList {
  const empty: RankedList = { rows: [], total: 0, chips: LANE_CHIPS.map((c) => ({ chip: c, n: 0 })), stale: false, nAct: 0 };
  if (!l || l.kind === "unavailable") return empty;
  const live = l.doc.rows.filter(isLive).sort((a, b) => (a.attention_rank ?? 0) - (b.attention_rank ?? 0));
  const stale = l.kind !== "ok";
  /* attention: Presence rows keep their flag-count level (level 3 capped at 5), everything stale drops to CONTEXT */
  const pres = [...(P?.rows ?? [])].sort((a, b) => (a.rank ?? Infinity) - (b.rank ?? Infinity));
  const lv = staleOverride(capLevel3(pres.map((r) => attLevel(r.exceptions ?? [], r.stackCount ?? 0)), 5), stale);
  const level = new Map(pres.map((r, i) => [r.s, lv[i]!] as const));
  const cur = LANE_CHIPS.find((c) => c.id === chip) ?? LANE_CHIPS[0]!;
  const pick = cur.lanes.length ? live.filter((r) => cur.lanes.includes(r.lane)) : roundRobin(live, max);
  const rows = pick.slice(0, max).map((r) => dr2row(r, P, level.get(r.subject) ?? 0));
  return { rows, total: live.length, chips: LANE_CHIPS.map((c) => ({ chip: c, n: c.lanes.length ? live.filter((r) => c.lanes.includes(r.lane)).length : live.length })), stale, nAct: live.filter((r) => isAct({ actionable: r.actionable.value, maturity: r.maturity, lifecycle: r.lifecycle_state, stale: r.stale })).length };
}
export function radarAnswer(rl: RankedList, loaded: boolean): string {
  if (!loaded) return "Loading the ranked list.";
  if (rl.total === 0) return "Quiet: nothing live on the list tonight.";
  return `${rl.total} live names across ${rl.chips.filter((c) => c.chip.id !== "all" && c.n > 0).length} lanes. ${rl.nAct === 0 ? "None is a buy yet." : `${rl.nAct} ${rl.nAct === 1 ? "is" : "are"} ready to buy.`}`;
}

/* ---------------------------------------------------------------- PLANS */
export const PLAN_GROUPS: readonly { id: string; label: string; lanes: readonly string[] }[] = [
  { id: "dip", label: "Strong dip", lanes: ["LEADER_PULLBACK"] }, { id: "results", label: "Results", lanes: ["EARNINGS_REACTION"] },
  { id: "ipo", label: "IPO", lanes: ["IPO_WINDOW"] }, { id: "setup", label: "Setup forming", lanes: ["SETUP", "PULLBACK_REACCUM"] },
];
export interface PlanGroup { id: string; label: string; mt: string; rows: ListRow[] }
/* One list grouped by lane; each row carries the if/then line (trigger, wrong-if, decide-by). 15 rows or fewer in all, the lanes share the room evenly, rows without a trigger or a wrong-if level are not plans. */
export function planGroups(l: DecisionsLoad | null, max = 15): PlanGroup[] {
  if (!l || l.kind === "unavailable") return [];
  const cand = (lanes: readonly string[]) => l.doc.rows.filter((r) => isLive(r) && lanes.includes(r.lane) && (r.lifecycle_state === "ARMED" || r.lifecycle_state === "TRIGGERED" || r.lifecycle_state === "FORMING") && (r.trigger?.price ?? r.plan.entry) != null && r.plan.stop != null)
    .sort((a, b) => (a.attention_rank ?? 0) - (b.attention_rank ?? 0));
  const per = PLAN_GROUPS.map((g) => ({ g, rows: cand(g.lanes) })).filter((x) => x.rows.length);
  const take = new Map<string, number>(per.map((x) => [x.g.id, 0])); let left = max;
  for (let pass = 0; left > 0 && pass < max; pass++) { let moved = false; for (const x of per) { if (left > 0 && take.get(x.g.id)! < x.rows.length) { take.set(x.g.id, take.get(x.g.id)! + 1); left--; moved = true; } } if (!moved) break; }
  return per.map(({ g, rows }) => ({ id: g.id, label: g.label, mt: rows[0]!.maturity, rows: rows.slice(0, take.get(g.id)!).map((r) => dr2row(r, null, 0)) }));
}
export const ifThen = (r: ListRow): string => `If above ₹${px2(r.trigger)}`;
export { wrongIf };
export function plansAnswer(score: { n?: number; stopped?: number; avgR?: number; since?: string } | null | undefined, groups: PlanGroup[], loaded: boolean): string {
  if (!loaded) return "Loading the plans.";
  const n = groups.reduce((a, g) => a + g.rows.length, 0);
  const sc = score && typeof score.n === "number" && typeof score.avgR === "number" ? `Setups are ${score.avgR > 0 ? "paying" : "not paying"}: ${score.n} picks${score.since ? ` since ${score.since.slice(8, 10).replace(/^0/, "")} ${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(score.since.slice(5, 7)) - 1]}` : ""}, ${score.stopped ?? 0} stopped, average ${score.avgR < 0 ? "−" : ""}${Math.abs(score.avgR).toFixed(2)}× the risk.` : "";
  return n === 0 ? `No plan has both a trigger and a wrong-if level tonight. ${sc}`.trim() : `${n} plans, each with a trigger and a wrong-if level. ${sc}`.trim();
}
