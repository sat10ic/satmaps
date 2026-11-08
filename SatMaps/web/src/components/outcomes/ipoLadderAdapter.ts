import type { OutcomeLadderCell, OutcomeLadderData, LadderMode, HorizonValue } from "./OutcomeHorizonLadder";

type IpoHorizon = HorizonValue & { mfe_n: number; target_unknown_base_low_n: number; target_censored_n: number; missing_bar_censored_n: number };
type IpoFill = {
  n_candidates: number;
  n_filled: number;
  unfilled_n: number;
  missing_fill_n: number;
  execution_evidence_missing_n: number;
  scale_break_excluded_n: number;
  horizons: Record<string, IpoHorizon>;
};
export type IpoLadderSource = {
  horizons: string[];
  classes: Array<{ key: string; label: string }>;
  age_buckets: Array<{ key: string; start_inclusive: number; end_exclusive: number; basis: string }>;
  router_states: string[];
  signal_types: string[];
  buy_stop_label?: string;
  fill_definition: string;
  horizon_basis: string;
  target_basis: string;
  market_index_context: string;
  evidence_status: string;
  order_cooldown_sessions: number;
  reference_meta: {
    source_rows: number;
    unique_symbols: number;
    exact_identity_join_rows: number;
    historical_point_in_time: boolean;
    cohort_note: string;
    metadata_note: string;
    router_history?: { persisted_sessions?: number; resolved_sessions_in_sample_window?: number; missing_policy?: string; cache_limitations?: string };
  };
  listing_coverage: {
    n_reference_rows: number;
    statuses: Record<string, number>;
    identity_join_unmatched_n: number;
  };
  limitations: string[];
  cells: Array<{
    class_code: string;
    age_bucket: string;
    router_state: string;
    signal_type: string;
    n_candidates: number;
    buy_stop: IpoFill;
  }>;
};

const ageLabel = (start: number, endExclusive: number) => `${start}–${endExclusive - 1} sessions`;

export function adaptIpoLadder(source: IpoLadderSource): OutcomeLadderData {
  const totalAttempts = source.cells.reduce((n, c) => n + c.n_candidates, 0);
  const status = source.listing_coverage.statuses;
  const hist = source.reference_meta.router_history;
  const coverage = [
    `${source.reference_meta.unique_symbols} retrospective tracker identities; ${status.observed_listing_day ?? 0} with listing-day bars, ${status.missing_listing_day_bar ?? 0} missing that bar, ${status.missing_price_history ?? 0} without price history.`,
    `${source.reference_meta.exact_identity_join_rows} exact joins do not make this a point-in-time or complete IPO universe.`,
    `${totalAttempts.toLocaleString("en-IN")} candidate attempts with cooldown ${source.order_cooldown_sessions}; repeated attempts are correlated, not independent.`,
    hist?.persisted_sessions != null ? `${hist.persisted_sessions} persisted router sessions; missing history stays UNKNOWN_HISTORY.` : "Router history is persisted-only; unknown-history observations remain separate.",
    source.reference_meta.metadata_note,
  ].filter(Boolean).join(" ");
  const coverageSummary = `${source.reference_meta.unique_symbols} retrospective identities · listing-day bars ${status.observed_listing_day ?? 0}, missing ${status.missing_listing_day_bar ?? 0}, no history ${status.missing_price_history ?? 0} · not PIT or complete.`;
  const caveat = [
    source.market_index_context,
    source.target_basis,
    ...source.limitations,
  ].filter(Boolean).join(" ");
  const classes = Object.fromEntries(source.classes.map((c) => [c.key, c.label]));
  const ages = Object.fromEntries(source.age_buckets.map((b) => [b.key, ageLabel(b.start_inclusive, b.end_exclusive)]));
  const fills: LadderMode = {
    n_filled: 0, unfilled_n: 0, missing_fill_n: 0, execution_evidence_missing_n: 0,
    trigger_basis: source.fill_definition,
    horizons: {},
  };
  const cells: OutcomeLadderCell[] = source.cells.map((c) => ({
    cohort: c.age_bucket,
    router_state: c.router_state,
    row: c.class_code,
    shape: c.signal_type,
    n_candidates: c.n_candidates,
    fills: {
      buy_stop: {
        ...fills,
        n_filled: c.buy_stop.n_filled,
        unfilled_n: c.buy_stop.unfilled_n,
        missing_fill_n: c.buy_stop.missing_fill_n,
        execution_evidence_missing_n: c.buy_stop.execution_evidence_missing_n,
        horizons: c.buy_stop.horizons,
      },
    },
  }));
  return {
    horizons: source.horizons,
    cohorts: ages,
    cohort_label: "Listing age · since listing",
    coverage_subject: "IPO candidate attempts in this listing-age band",
    rows: source.classes.map((c) => c.key),
    row_label: "IPO class",
    row_labels: classes,
    shapes: source.signal_types,
    shape_label: "Signal type",
    shape_labels: { base_breakout: "Base setup", initial_high_breakout: "Initial-high setup" },
    router_states: source.router_states,
    fill_definitions: { buy_stop: source.fill_definition },
    fill_labels: { buy_stop: source.buy_stop_label ?? "Buy stop" },
    entry_notes: { buy_stop: "Buy stop: next-session trigger touch at max(open, trigger)." },
    anchor_note: "Signals are evaluated as of the prior close.",
    first_horizon_note: "D3–D40 include the fill session as day 1.",
    evidence_status: source.evidence_status,
    use_note: "Descriptive outcomes for existing IPO class signals and level-touch entries.",
    caveat,
    coverage_summary: coverageSummary,
    coverage_note: coverage,
    cells,
  };
}
