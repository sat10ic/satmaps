/* Decision record (EGE_A). Source: web/tools/decisions.py -> web/public/data/decisions.json (latest session) and design/data/decisions/<session>.jsonl (history).
   One row per (subject, lane). Field names are the file's own (snake_case) so a row can be read straight from the JSON; keep this in step with ROW_FIELDS in decisions.py.
   THE RULE for every screen: an empty `rows` list means "no opportunities" ONLY when run_status is "OK". A STALE or FAILED record is shown as stale / failed, never as empty. */

export type RunStatus = "OK" | "STALE" | "FAILED" | "BUILD_DEGRADED";
export type SourceStatus = "OK" | "STALE" | "MISSING" | "AHEAD";
export type Lifecycle = "DISCOVERED" | "FORMING" | "ARMED" | "TRIGGERED" | "INVALIDATED" | "EXPIRED";
export type Maturity = "EXPERIMENTAL" | "HISTORICALLY_STUDIED" | "FORWARD_OBSERVED" | "SUPPORTED" | "CONTRADICTED";
export type SizeLabel = "NONE" | "PILOT" | "FULL";

export interface Verdict { value: boolean; reasons: string[] }
/** disclosed = stated by a company, exchange or regulator filing; inferred = derived by us from prices / volume / rules */
export interface EvidenceRef { ref: string; kind: "disclosed" | "inferred"; text: string; source: string }
export interface Trigger { type: string | null; price: number | null; why: string | null }
export interface InvalidationRule { rule: string; hit: boolean | null }
export interface ExitPolicy { text: string | null; mode: string | null; tested: boolean }
export interface Capacity {
  mdvt_cr: number | null; tier: "lt1cr" | "ge1cr" | "ge5cr" | "ge20cr" | null; floor_cr: number | null; meets_floor: boolean | null;
  max_pct_of_mdvt: number | null; max_position_rs: number | null; max_shares: number | null; note: string | null;
}
export interface Sizing {
  profile: string | null; tier: string; label: SizeLabel; shares: number; risk_rs: number; gap_loss_rs: number; binding: string | null; reason: string;
  /** shares per mandate (AGGRESSIVE / BALANCED / HIGH / ULTRA_HIGH); empty when the row is not sized */
  mandates: Record<string, number | null>;
}

export interface DecisionRow {
  row_id: string; session: string; observed_session: string | null; subject_kind: "security" | "theme"; subject: string;
  lane: string; variant: string | null; strategy_version: string; source: string; cell: string | null;
  first_detected: string; cycle: number; attention_rank: number | null; attention_role: "ENTRY_LANE" | "ATTENTION_ONLY";
  lifecycle_state: Lifecycle; lifecycle_prev: Lifecycle | null; lifecycle_changed: boolean; lifecycle_reason: string;
  maturity: Maturity; maturity_basis: string;
  interesting: Verdict; actionable: Verdict; suitable: Verdict;
  evidence: EvidenceRef[]; countercase: string[]; trigger: Trigger | null; invalidation: InvalidationRule[]; exit_policy: ExitPolicy | null;
  horizon: { sessions: number | null; text: string | null }; expiry: string | null;
  plan: { entry: number | null; stop: number | null; target: number | null };
  capacity: Capacity; missing_inputs: string[]; sizing: Sizing;
  stale: boolean; stale_sources: string[]; carried: boolean;
  /** passthrough of the upstream closing-auction flag(s); shape not interpreted here */
  auctionClose: Record<string, unknown> | null;
}

export interface SourceFreshness { status: SourceStatus; asof: string | null; lag: number | null; file: string; rows: number; note: string | null }
export interface DecisionCounts {
  rows: number; byLifecycle: Record<Lifecycle, number>; byLane: Record<string, number>; byLaneLifecycle: Record<string, Record<Lifecycle, number>>;
  byMaturity: Record<Maturity, number>; interesting: number; actionable: number; suitable: number; sized: number; stale: number; carried: number; subjects: number;
  excluded: Record<string, unknown>;
}
export interface Decisions {
  schema: "satmaps-decisions-1"; session: string; generated: string; run_status: RunStatus; run_status_reasons: string[]; error: string | null;
  lastGoodSession: string | null; priorSession: string | null; sources: Record<string, SourceFreshness>;
  profile: { name: string; capital: number; risk_pct: number; heat_pct: number; max_positions: number; experiment: { heat_pct: number; risk_mult: number } | null; source: string } | null;
  regime: string | null; counts: DecisionCounts; rules: { lifecycle: string[]; rank: string; decay_min_n: number; lanes: string[] };
  rows: DecisionRow[]; bySubject: Record<string, string[]>; notes: string[];
  _meta?: { as_of?: string; built_at?: string; run_id?: string };
}

export const LIFECYCLE: readonly Lifecycle[] = ["DISCOVERED", "FORMING", "ARMED", "TRIGGERED", "INVALIDATED", "EXPIRED"];
const RUN: readonly string[] = ["OK", "STALE", "FAILED", "BUILD_DEGRADED"];

/** Minimal structural check of the file (the Python validator is the full contract). Returns null for anything that is not a decision record. */
export function parseDecisions(x: unknown): Decisions | null {
  if (!x || typeof x !== "object") return null;
  const d = x as Partial<Decisions>;
  if (d.schema !== "satmaps-decisions-1" || typeof d.session !== "string" || !RUN.includes(d.run_status as string) || !Array.isArray(d.rows)) return null;
  for (const r of d.rows) if (!r || typeof r.subject !== "string" || !LIFECYCLE.includes(r.lifecycle_state) || typeof r.actionable?.value !== "boolean") return null;
  return d as Decisions;
}

export type DecisionsLoad =
  | { kind: "ok"; doc: Decisions }
  | { kind: "degraded"; doc: Decisions }      // STALE: rows are real but old or incomplete; show the reasons, never "no opportunities"
  | { kind: "failed"; doc: Decisions }        // FAILED: the nightly build produced no record
  | { kind: "unavailable" };                  // the file could not be fetched or parsed

export function classify(doc: Decisions): DecisionsLoad {
  // BUILD_DEGRADED: a step failed but rows of the last build exist. It is degraded, never "not built" and never "no opportunities".
  return doc.run_status === "OK" ? { kind: "ok", doc } : doc.run_status === "STALE" || doc.run_status === "BUILD_DEGRADED" ? { kind: "degraded", doc } : { kind: "failed", doc };
}

let cache: Promise<DecisionsLoad> | null = null;
/** Fetch the latest record once per page load. A network or parse failure is "unavailable", which a screen must also not read as "no opportunities". */
export function loadDecisions(url = "/data/decisions.json"): Promise<DecisionsLoad> {
  cache ??= fetch(url).then((r) => (r.ok ? r.json() : null)).then((j) => { const d = parseDecisions(j); return d ? classify(d) : ({ kind: "unavailable" } as DecisionsLoad); }).catch(() => ({ kind: "unavailable" }) as DecisionsLoad);
  return cache;
}

/** True only when the record is trustworthy AND there is genuinely nothing on the list. */
export const isGenuinelyEmpty = (l: DecisionsLoad): boolean => l.kind === "ok" && l.doc.rows.every((r) => r.attention_rank === null);
export const liveRows = (d: Decisions): DecisionRow[] => d.rows.filter((r) => r.attention_rank !== null).sort((a, b) => (a.attention_rank ?? 0) - (b.attention_rank ?? 0));
export const actionableRows = (d: Decisions): DecisionRow[] => liveRows(d).filter((r) => r.actionable.value);
export const rowsFor = (d: Decisions, subject: string): DecisionRow[] => d.rows.filter((r) => r.subject === subject);
