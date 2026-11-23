/* The payloads the step screens and the picture gallery read, fetched once per page load (lib/fileMeta cache). undefined = loading, null = missing. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";
import { paperGroups, usePaper } from "@/views/read/PaperStrip";
import { heldFrom, type Held } from "./status";

type J = any; // eslint-disable-line @typescript-eslint/no-explicit-any
export const FILES = ["poly_read.json", "stock_axes.json", "cloud_market.json", "cloud_groups.json", "cloud_movers.json", "findings.json", "asym_board.json", "positions_copilot.json", "data_dates.json", "outcome_shapes.json", "group_history.json", "cloud_buyers.json", "track_record.json", "paper_portfolio_momentum.json", "slow_rule_audit.json", "slow_rule_after_tax.json"] as const;
export interface StepData { P: J; ax: J; cm: J; cg: J; mv: J; F: J; board: J; dd: J; os: J; gh: J; buyers: J; tr: J; mom: J; audit: J; tax: J; held: Map<string, Held>; paper: ReturnType<typeof paperGroups> | null; paperFinished: number | null }

export function useStepData(): StepData | null {
  const [v, setV] = useState<Record<string, J> | null>(null); const paper = usePaper();
  useEffect(() => { let live = true; void Promise.all(FILES.map((f) => loadJson<J>(f).then((j) => [f, j ?? null] as const).catch(() => [f, null] as const))).then((r) => { if (live) setV(Object.fromEntries(r)); }); return () => { live = false; }; }, []);
  if (!v) return null;
  return { P: v["poly_read.json"], ax: v["stock_axes.json"], cm: v["cloud_market.json"], cg: v["cloud_groups.json"], mv: v["cloud_movers.json"], F: v["findings.json"], board: v["asym_board.json"], dd: v["data_dates.json"], os: v["outcome_shapes.json"], gh: v["group_history.json"], buyers: v["cloud_buyers.json"], tr: v["track_record.json"], mom: v["paper_portfolio_momentum.json"], audit: v["slow_rule_audit.json"], tax: v["slow_rule_after_tax.json"], held: heldFrom(v["positions_copilot.json"]), paper: paper ? paperGroups(paper) : null, paperFinished: paper ? paperFinished(paper) : null };
}
/** every finished paper trade in the four ledgers: the sum of each summary row's own `closed` count (the rings count only what each test's read rule counts) */
export function paperFinished(f: Record<string, J | null>): number | null {
  const rows = ["paper_ledger.json", "paper_ledger_asym.json", "paper_ledger_who.json", "paper_ledger_wave.json"].flatMap((k) => (Array.isArray(f[k]?.summary) ? (f[k].summary as J[]) : []));
  return rows.length ? rows.reduce((a, s) => a + (typeof s?.closed === "number" ? s.closed : 0), 0) : null;
}
