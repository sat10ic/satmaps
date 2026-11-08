/* Concept 2 adapter (FLOW coil map): the flow cohort from setups.json. Uses the true tightness rmvTrue, the tightState word and the primeCoil flag,
   exactly as the setups file writes them (flowCohort.rmv is the 20-day average range and is never used here). */
import { useMemo } from "react";
import { useJsonOnce } from "@/components/viz/dataOnce";
import { tightBand, isTightest, DEFINITIONS } from "./plain";
import { isNum } from "./conceptLayout";

export const EDGE_RS = DEFINITIONS.strong; /* an edge case: tight or ultra-tight AND RS percentile at or above this */
export type CoilState = "ULTRA" | "TIGHT" | "NEAR" | "LOOSE";

export interface CoilIn {
  s: string; ind?: string | null; theme?: string | null; rmvTrue?: number | null; tightState?: string | null; primeCoil?: boolean | null;
  rsPct?: number | null; rvol20?: number | null; distToPivotPct?: number | null; tier?: string | null;
}
export interface SetupsIn { session?: string; flowCohort?: CoilIn[]; flowCohortAsOf?: string | null }

export interface CoilRow {
  s: string; ind: string; theme: string | null; tight: CoilState | null; rmvTrue: number | null; prime: boolean;
  rs: number | null; rvol: number | null; toPivot: number | null; tier: string | null;
}
export interface CoilInd {
  name: string; arr: CoilRow[]; n: number; coiling: number; tight: number; prime: number; edge: CoilRow[];
  medRs: number | null; med: number | null; share: number;
}
export interface CoilModel {
  asOf: string | null; rows: CoilRow[]; inds: CoilInd[]; edges: CoilRow[];
  /* tightness cut points between states, taken from the data (midpoint between one state's max and the next state's min) */
  bnd: [number, number, number] | null;
  counts: { total: number; coiling: number; tight: number; prime: number; edges: number };
  missing: string[];
}

const STATES: CoilState[] = ["ULTRA", "TIGHT", "NEAR", "LOOSE"];
const asState = (v: string | null | undefined): CoilState | null => (STATES as string[]).includes(v ?? "") ? (v as CoilState) : null;

export const isEdge = (c: Pick<CoilRow, "tight" | "rs">): boolean => (c.tight === "TIGHT" || c.tight === "ULTRA") && isNum(c.rs) && c.rs >= EDGE_RS;

function median(a: number[]): number | null {
  if (!a.length) return null;
  const s = [...a].sort((x, y) => x - y), m = s.length >> 1;
  return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2;
}

export function buildCoil(setups: SetupsIn): CoilModel {
  const rows: CoilRow[] = (setups.flowCohort ?? []).map((c) => ({
    s: c.s, ind: c.ind ?? "No industry", theme: c.theme ?? null, tight: tightBand(c.rmvTrue), rmvTrue: isNum(c.rmvTrue) ? c.rmvTrue : null,
    prime: isTightest(c.rmvTrue, c.rsPct), rs: isNum(c.rsPct) ? c.rsPct : null, rvol: isNum(c.rvol20) ? c.rvol20 : null,
    toPivot: isNum(c.distToPivotPct) ? c.distToPivotPct : null, tier: c.tier ?? null,
  }));
  const by = new Map<string, CoilRow[]>();
  for (const r of rows) by.set(r.ind, [...(by.get(r.ind) ?? []), r]);
  const inds: CoilInd[] = [...by].map(([name, arr]) => {
    const coiling = arr.filter((a) => a.tight === "ULTRA" || a.tight === "TIGHT" || a.tight === "NEAR").length;
    return {
      name, arr, n: arr.length, coiling,
      tight: arr.filter((a) => a.tight === "ULTRA" || a.tight === "TIGHT").length,
      prime: arr.filter((a) => a.prime).length, edge: arr.filter(isEdge),
      medRs: median(arr.flatMap((a) => (a.rs == null ? [] : [a.rs]))), med: median(arr.flatMap((a) => (a.rmvTrue == null ? [] : [a.rmvTrue]))),
      share: arr.length ? coiling / arr.length : 0,
    };
  });
  const bandRange = (st: CoilState) => {
    const v = rows.filter((r) => r.tight === st && r.rmvTrue != null).map((r) => r.rmvTrue as number);
    return v.length ? { lo: Math.min(...v), hi: Math.max(...v) } : null;
  };
  const bands = STATES.map(bandRange);
  const bnd: [number, number, number] = [DEFINITIONS.ultra, DEFINITIONS.tight, DEFINITIONS.coiled];
  const edges = rows.filter(isEdge).sort((a, b) => (a.rmvTrue ?? 0) - (b.rmvTrue ?? 0));
  const missing: string[] = [];
  const noTight = rows.filter((r) => r.rmvTrue == null).length;
  if (noTight) missing.push(`tightness (rmvTrue) missing for ${noTight} names`);
  missing.push("tightness for names outside the flow cohort: not in setups.json (block shade uses the cohort, not the whole industry)");
  return {
    asOf: setups.flowCohortAsOf ?? null, rows, inds, edges, bnd,
    counts: {
      total: rows.length,
      coiling: rows.filter((r) => r.tight === "ULTRA" || r.tight === "TIGHT" || r.tight === "NEAR").length,
      tight: rows.filter((r) => r.tight === "ULTRA" || r.tight === "TIGHT").length,
      prime: rows.filter((r) => r.prime).length, edges: edges.length,
    },
    missing,
  };
}

/* the one sentence FLOW prints as its hero: the same counts the coil map shows. The list is every name in setups.json flowCohort
   (strength percentile runs from about 0 to 100), so it is "names on the list", not "strong names". */
export function coilSentence(m: CoilModel | null): string {
  if (!m) return "Flow list: loading.";
  return `Of ${m.counts.total} names on the list, ${m.counts.coiling} are coiling and ${m.counts.edges} are both tight and strong.`;
}

export function useCoil(): { model: CoilModel | null; err: string | null } {
  const { data, err } = useJsonOnce<SetupsIn>("/data/setups.json");
  const model = useMemo(() => (data ? buildCoil(data) : null), [data]);
  return { model, err };
}
