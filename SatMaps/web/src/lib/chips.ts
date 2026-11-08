/* Engine-chip kit, round 4: the loaders and row lookups behind K1 (lifecycle + maturity), K2 (evidence glyph), K3 (flow word),
   K4 (exit words), K5 (lane ledger: calm until a ledger file exists), K6 (study stamp) and K7 (F&O ban: calm until served).
   Sources: public/data/decisions.json, public/data/structure.json, public/data/lab_provenance.json. Nothing here invents a number:
   a missing file gives a calm line, never a value. */
import { useEffect, useState } from "react";
import type { DecisionRow, DecisionsLoad } from "./decisions";
import { useDecisions } from "./useDecisions";
import { formatK1Chip, formatK2Evidence, formatK3Flow, formatStudyVerdict, type K1ChipOut, type K3FlowOut, type K6StudyOut } from "./finetune";
import { callWord, type Lifecycle } from "./glossary";

// ---------------------------------------------------------------- loaders (one fetch per page load)
export interface StructStock { fired?: Record<string, unknown>; flow?: Record<string, { fired?: boolean; score?: number; quarter?: string } | undefined> }
export interface StructureDoc { session: string | null; fireRates: Record<string, number>; tooLoose: string[]; stocks: Record<string, StructStock> }

let structCache: Promise<StructureDoc | null> | null = null;
export function loadStructure(): Promise<StructureDoc | null> {
  structCache ??= fetch("/data/structure.json")
    .then((r) => (r.ok ? r.json() : null))
    .then((d): StructureDoc | null => (d && d.stocks ? { session: d.session ?? null, fireRates: d.fireRates ?? {}, tooLoose: d.tooLoose ?? [], stocks: d.stocks } : null))
    .catch(() => null);
  return structCache;
}
/** undefined while loading, null when structure.json is not served (calm state), else the document. */
export function useStructure(): StructureDoc | null | undefined {
  const [s, setS] = useState<StructureDoc | null | undefined>(undefined);
  useEffect(() => { let live = true; void loadStructure().then((x) => live && setS(x)); return () => { live = false; }; }, []);
  return s;
}

export interface ProvStudy { id: string; name: string; verdict_label: string; verdict: string; metrics?: Record<string, unknown>; families?: { family?: string; cell_id?: string; n?: number; mean_net_r?: number | null; net_r_ci95?: [number, number] | null; verdict?: string }[] }
let provCache: Promise<ProvStudy[] | null> | null = null;
export function loadStudies(): Promise<ProvStudy[] | null> {
  provCache ??= fetch("/data/lab_provenance.json").then((r) => (r.ok ? r.json() : null)).then((d) => (d?.studies ?? null)).catch(() => null);
  return provCache;
}
export function useStudies(): ProvStudy[] | null | undefined {
  const [s, setS] = useState<ProvStudy[] | null | undefined>(undefined);
  useEffect(() => { let live = true; void loadStudies().then((x) => live && setS(x)); return () => { live = false; }; }, []);
  return s;
}

// ---------------------------------------------------------------- K1 / K2 (decision record rows)
export function decisionRows(dl: DecisionsLoad | null | undefined): DecisionRow[] {
  return dl && "doc" in dl ? dl.doc.rows : [];
}
export function useDecisionRows(): DecisionRow[] {
  return decisionRows(useDecisions());
}
/** K1 for one subject: lifecycle + maturity words. Prefers the row in `lane` when given. Null when the record has no row for it. */
export function k1For(rows: DecisionRow[], subject: string, lane?: string): { chip: K1ChipOut; row: DecisionRow } | null {
  const mine = rows.filter((r) => r.subject === subject);
  /* A lane-bound reader must never borrow another lane's word: an IPO name whose only row is PRESENCE: EXPIRED was
     printed as "Expired" inside the IPO list (UX-P0 H4, 2026-11-05). No row in the asked lane -> no chip. */
  const row = lane ? mine.find((r) => r.lane === lane) : mine[0];
  if (!row) return null;
  return {
    row,
    chip: formatK1Chip(row.lifecycle_state, row.maturity, {
      lane: row.lane, strategy_version: row.strategy_version, lifecycle_reason: row.lifecycle_reason, first_detected: row.first_detected, cycle: row.cycle,
    }),
  };
}
/** The call word for one subject in one lane, from decisions.json through the glossary: Watch · trigger set, Avoid for now, Triggered, not proven, Ready to buy. Null when the record has no row. */
export function callWordFor(rows: DecisionRow[], subject: string, lane: string): string | null {
  const k = k1For(rows, subject, lane);
  if (!k) return null;
  return callWord((k.row.lifecycle_state ?? "DISCOVERED") as Lifecycle, k.row.actionable?.value === true);
}
/** K2: the first evidence item of a row as a glyph + reason (disclosed ■, inferred ◇). */
export function k2For(row: DecisionRow | null | undefined): { face: string; hover: string } | null {
  const e = row?.evidence?.[0];
  if (!e) return null;
  const out = formatK2Evidence(e.kind, e.text, { ref: e.ref, source: e.source, text: e.text });
  return { face: out.face, hover: out.hover };
}

// ---------------------------------------------------------------- K3 (flow word) and K4 (exit words) from structure.json
export function flowFlags(st: StructureDoc | null | undefined, sym: string): K3FlowOut | null {
  const f = st?.stocks[sym]?.flow;
  if (!st || !f) return null;
  const fund = f.fund_footprint, promo = f.promoter_conviction;
  return formatK3Flow({
    fund_footprint: !!fund?.fired, promoter_conviction: !!promo?.fired,
    short_covering: false, // short_covering is not in structure.json for any stock yet (flowCounts = 0): never claimed
    score: fund?.score ?? promo?.score, basis: "structure.json flow", pit_date: fund?.quarter ?? promo?.quarter,
  });
}
/** K3 face for a row, or null when there is no flow block for the stock (no chip, no invented word). */
export function k3For(st: StructureDoc | null | undefined, sym: string): K3FlowOut | null {
  const out = flowFlags(st, sym);
  return out && !out.calm ? out : null;
}

/* K4 exit words: the detectors that say a held name is turning against the position (plain words, untested). */
const EXIT_WORDS: Record<string, string> = {
  choch_down: "trend turned down",
  ema50_overhead_ceiling: "under the 50-EMA ceiling",
  ema50_extension_veto: "stretched above its normal",
  t5a_short_build: "shorts building",
};
export function exitWordsFor(st: StructureDoc | null | undefined, sym: string): string[] {
  const fired = st?.stocks[sym]?.fired ?? {};
  return Object.keys(EXIT_WORDS).filter((k) => k in fired).map((k) => EXIT_WORDS[k]!);
}

// ---------------------------------------------------------------- K6 (study stamp) from lab_provenance.json
/** The stamp for one Batch 1 family (F04, F11, F12, F17): the study's own label read through formatStudyVerdict. */
export function k6Family(studies: ProvStudy[] | null | undefined, family: string): K6StudyOut | null {
  const row = (studies ?? []).flatMap((s) => s.families ?? []).find((f) => f.family === family);
  if (!row) return null;
  const out = formatStudyVerdict(row.verdict, row.mean_net_r ?? null, row.net_r_ci95 ?? null);
  return { face: out.face, hover: `${family} · ${row.cell_id ?? ""} · n ${row.n ?? "–"} · ${out.hover}` };
}

// ---------------------------------------------------------------- calm states (named once per panel, never per row)
export const K5_CALM = "lane paper ledger: not built yet (no lane ledger file)";
export const K7_CALM = "F&O ban: not served yet (design/data/feeds/fo_ban.jsonl, ops agent)";
export const K3_CALM = "flow and shape reads: structure.json not served yet";

/** True when the stock has a fired disclosed or inferred flow (fund footprint or promoter conviction); null when there is no flow block. */
export function flowFired(st: StructureDoc | null | undefined, sym: string): boolean | null {
  const f = st?.stocks[sym]?.flow;
  if (!st || !f) return null;
  return !!f.fund_footprint?.fired || !!f.promoter_conviction?.fired;
}
/** Plain suffix for a row reason: " · funds added ■" etc. Empty when nothing is fired or the data is absent. */
export function flowSuffix(st: StructureDoc | null | undefined, sym: string): string {
  const k = k3For(st, sym);
  return k && k.face !== "normal flow" ? ` · ${k.face}` : "";
}
/** Hover line for a row: the K3 hover text (basis and public-at date), or empty. */
export function flowHover(st: StructureDoc | null | undefined, sym: string): string {
  const k = k3For(st, sym);
  return k ? `\nFlow: ${k.hover}` : "";
}
/** K4 exit words for a held name as a reason suffix, or empty. */
export function exitSuffix(st: StructureDoc | null | undefined, sym: string): string {
  const w = exitWordsFor(st, sym);
  return w.length ? ` · ${w.join(", ")}` : "";
}

/** K1 for a row title (hover only): " · Watch · trigger set · Studied, not live", or empty. Keeps chips off the row layout. */
export function k1Hover(rows: DecisionRow[], sym: string, lane?: string): string {
  const k = k1For(rows, sym, lane);
  return k ? ` · ${k.chip.face}` : "";
}
