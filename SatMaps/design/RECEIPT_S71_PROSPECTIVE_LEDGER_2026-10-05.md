# RECEIPT — S-71 Analyst prospective ledger and calibration refusal (2026-10-05)

Attribution-ID: `attr-satmaps-s71-prospective-ledger-20261005-orch01`
Model: `space-bunny-free` · host_tool: Hermes desktop (orchestrator-executed lane; owner directive 2026-10-05: no subagents)
Node: S-71 (G7) · spec: `design/LLM_ANALYST_DESIGN_2026-10-04.md` §§5, 10 · engine lane (no UI, no build)

## 1. What was built

| File | Role |
|---|---|
| `tools/s71_prospective_ledger.py` | append-only ledger, cohorts, calibration refusal engine |
| `tools/test_s71_prospective_ledger.py` | 80 checks |
| `tools/s71_fixtures.json` | labeled fixtures (test/replay only) |

`ui/` untouched, `tools/trade_sim.py` and `tools/s69_analyst_pack.py` read-only and unmodified, no network/subprocess, no model call, no build.

## 2. Cohorts stay distinct (never merged)

| Cohort | Fixture value | Meaning |
|---|---|---|
| proposed_total | 5 | every proposal appended |
| accepted_total | 3 | consented (a proposal, never an order) |
| filled_total | 2 | paper fill under the existing engine's rules |
| resolved_total | 3 | has an outcome |
| censored_total | 2 | outcome unknown, **with a named reason** |
| net_r_all_proposed | 1750.0 | every resolved proposal |
| net_r_accepted | 2150.0 | consented only |
| net_r_skipped_counterfactual | −400.0 | what the owner did **not** take |

Asserted: `resolved + censored == proposed`; `filled ⊆ accepted ⊆ proposed`; the three net-R figures differ (a merge would be caught); every denominator states its `n`.

## 3. Censoring is never zero

A censored proposal carries `net_r_inr: null` + one of five named reasons (`session_not_closed`,
`no_admitted_fill_evidence`, `expiry_before_target`, `missing_candle_window`, `no_authorized_limits`)
and is excluded from every numerator and denominator. A record carrying BOTH a censor reason and an
outcome is **refused** at append. Asserted: no censored row has `net_r_inr == 0`.

## 4. Calibration refuses by name (the node's point)

`calibration()` returns `state: UNCALIBRATED, rate: null, brier: null` plus named refusals in every
of these cases — never a caveat attached to a number:

1. no owner calibration record → *"endpoint, horizon, bucket_mapping, tolerance, min_n must be
   frozen by an owner decision before any percentage exists (C4 is UNRESOLVED, DEC-087)"*
2. n < 250 (the design's threshold) → *"only 3 resolved proposal(s); the design needs n >= 250"*
3. an **incomplete** owner record → names the missing fields
4. an owner record exists but n is still thin → *"a calibration decision exists, but n=3 < 250: the
   bucket has not earned a rate"* (a decision alone never buys a number)
5. Brier without a defined probability **and** event → `state: PARTIAL`, names both requirements

Empty ledger is honest: zero proposed, no invented net R, UNCALIBRATED.

## 5. Append-only integrity

The row id is a **content hash over the immutable fields including the outcome**
(`net_r_inr`, `censor_reason`, `filled`). Asserted:
- re-appending an identical record is a `duplicate`, not a second row (idempotence);
- **editing the outcome changes the id**, so a rewritten P&L cannot pass as the same record.

This last assertion caught a real gap in my first implementation: the outcome fields were outside
the hash core, so an edited outcome would have kept the original identity. Fixed at source.

## 6. Refusals at append (all named, nothing silently dropped)

wrong schema · missing symbol · bad action · bad consent · `is_order`/`is_fill` claimed ·
`arms_alert` · negative or non-integer shares · multiplier outside [0,1] (down-only) ·
invented censor reason · censored row carrying an outcome · non-finite net R.
Each is asserted to (a) reject, (b) name the reason, and (c) write nothing.

## 7. Limitations (recorded, not smoothed)

- **No paper outcome has been computed from real fills yet.** The engine hook accepts outcomes the
  existing engine produces; the fixtures carry labeled values. A real forward record needs real
  sessions, which is the whole point of the ledger — it is empty and says so.
- Calibration scoring paths beyond UNCALIBRATED/PARTIAL are implemented but **unreachable until an
  owner freezes C4** — deliberately so. They are not claimed as tested-in-production.
- The engine integration consumes outcomes as given; wiring `trade_sim.py` to compute them per
  session is the next increment of this node, not a claim made here.
- No confidence bucket mapping exists (C4), so `requested_bucket` is stored but never scored.

## 8. Reversal

Delete `tools/s71_prospective_ledger.py` and its test. Nothing in `ui/` or the builder imports it, so
removal is total. The ledger file format is documented in the module docstring.