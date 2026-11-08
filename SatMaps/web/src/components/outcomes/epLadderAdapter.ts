import type { OutcomeLadderCell, OutcomeLadderData, LadderMode } from "./OutcomeHorizonLadder";

export type EPLadderSource = Omit<OutcomeLadderData, "rows" | "row_label" | "cells" | "drift_horizon" | "fill_labels"> & {
  gap_buckets: string[];
  event_provenance?: { price_pattern_event_count: number; catalyst_status_counts: Record<string, number>; semantics: string };
  cells: Array<Omit<OutcomeLadderCell, "row" | "fills"> & {
    gap_bucket: string; day2_open: LadderMode; day2_high_touch: LadderMode;
  }>;
};

export function adaptEPLadder(source: EPLadderSource): OutcomeLadderData {
  const provenance = source.event_provenance;
  const eventNote = provenance ? `EP event cohort is based on price patterns: ${provenance.catalyst_status_counts.EP ?? 0} catalyst-confirmed EP, ${provenance.catalyst_status_counts.Thrust ?? 0} Thrust with no catalyst found, ${provenance.catalyst_status_counts.Unknown ?? 0} with unknown catalyst coverage, out of ${provenance.price_pattern_event_count}. These categories remain in the cohort and are not filtered. ${provenance.semantics}` : undefined;
  const coverageSummary = provenance ? `${provenance.price_pattern_event_count} price-pattern events · ${provenance.catalyst_status_counts.EP ?? 0} confirmed EP / ${provenance.catalyst_status_counts.Thrust ?? 0} Thrust / ${provenance.catalyst_status_counts.Unknown ?? 0} source unknown.` : undefined;
  return {
    ...source,
    cohorts: { ...source.cohorts, EP: "EP-shaped event" },
    rows: source.gap_buckets,
    row_label: "Gap bucket",
    drift_horizon: source.horizons.includes("D60") ? "D60" : undefined,
    fill_labels: { day2_open: "Next session open", day2_high_touch: "Next session high touch" },
    entry_notes: {
      day2_open: "Entry: next-session open after the event or formation anchor.",
      day2_high_touch: "Entry: next-session high touch; historical tick increments unavailable, so not tick-exact.",
    },
    anchor_note: "The delayed event cohort starts at its first qualifying formation close.",
    first_horizon_note: "D1 includes the fill session.",
    coverage_summary: coverageSummary,
    coverage_note: eventNote,
    cells: source.cells.map(({ gap_bucket, day2_open, day2_high_touch, ...cell }): OutcomeLadderCell => ({
      ...cell, row: gap_bucket, fills: { day2_open, day2_high_touch },
    })),
  };
}
