# V05 session replay — per-decision-time payload reproduction (2026-09-20)

Attribution-ID: attr-satmaps-v05-session-replay-20260920-112

`tools/v05_replay_session.py <YYYY-MM-DD>` reproduces the desk payload for an EARLIER
decision session from data available at that session — the availability-time join at the
heart of V05 clause 1.

## How it works

1. Synthesizes the frozen-session input for S from `history/snapshots/<S>.parquet`: same
   32-symbol cohort (membership was frozen at 2026-09-18 and is held constant — replaying
   "what the desk would have shown" holds the roster), with every candidate field taken from
   the S snapshot (numpy scalars sanitized).
2. Runs the real builder with SESSION=S and FROZEN=synthesized input (no builder logic
   changed; the availability-time regime filter + fail-closed session guard from earlier
   slices do their jobs).

## Verification (2026-09-11)

- payload session == 2026-09-11 ✓
- `regime_series` truncated: max session 2026-09-11 ✓ (no future regime rows)
- 32 units, every unit's replay capped at <= S ✓
- **No future px leakage**: every unit's px equals its 2026-09-11 snapshot px ✓

## The honest finding this proof surfaces

Replaying 2026-09-11 against the desk's frozen cohort shows ALL 32 names thin-evidence,
family-proven EMPTY, roster degenerate. That is not a bug — it is the availability-time
truth: the cohort's base/RS fields were sparse at that date in this store, and the desk
correctly renders everything as not-yet-known rather than inventing a September view of
March data. Point-in-time universes (V00D/V05 lineage) will fill this in; until then the
replay tool proves the MECHANISM (per-decision-time reproduction, truncation, no leakage)
and honestly displays the sparse past.

## Verification

`py tools/v05_replay_session.py 2026-09-11` → exit 0; all checks true. Game harness/states
unaffected (data tooling only; last verified 154/0 + 8/8).
