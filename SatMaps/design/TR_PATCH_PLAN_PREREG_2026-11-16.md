# Track record repairs: registered plan, 16 Nov 2026 (TR_PATCH_VALIDATION, plan only)

Every candidate below is **exploratory until forward paper**. Nothing is run, adopted or wired into a rule, a list or sizing by this file. The numbers that motivate each one come from `design/data/track_record_audit.json` (sha256 `e0d75d3d08861351fd8dca06d0a4c881191dae684211c70fc47f31d7a12a2df1`, built by `web/tools/build_track_record.py` on the NSE daily files to 2026-11-13); the key named after each number is where it lives. Those numbers come from three call days (2, 5 and 9 Nov), mostly on calls still running and marked at the 13 Nov close: they motivate a test, they decide nothing.

## Common terms

- **Frozen baseline.** The lane calls exactly as frozen: `design/data/lane_ledgers/*.jsonl` (lane versions `v1.1.0` for EP, F17_LEADER_N10, WASHOUT; `<setup>@teachers-satmaps-teachers-1` for the teacher lanes), scored by the audit's uniform rule (0.40% round trip, stop first on a tie, gap through the stop sold at the open, X5 exit, horizon as stated) and, beside it, by the lane's own resolver (`snipe_ledger.resolve_trade`, lane_ledger's full-window guard). The baseline does not change while a candidate is under test.
- **Evidence sessions.** Only sessions after 2026-11-13 count. The sessions 2026-11-02 to 2026-11-13 found these weaknesses and are spent: they may be shown, never used to pass a candidate.
- **Paired comparison.** Each candidate is applied to the same frozen calls as the baseline, call by call, so the difference is per call; ranges come from resampling whole stocks and, once 20 or more call sessions exist, whole sessions (the stricter of the two is used).
- **Minimum sample.** No reading before the stated count of closed calls; under 30 the result is "too few to judge" whatever its sign.
- **Registry.** Each candidate gets one entry in `design/data/experiment_ledger.json` (status `EXPERIMENTAL`, this file as its source) when the owner or the auditor opens it; this builder does not write the ledger.
- **Rollback.** A candidate that passes is still only a proposal to the owner. If, after adoption, the next 60 closed calls give a paired difference with a 90% range below zero, it is withdrawn.

## TRP-1 Freeze from the latest session (data)

- **Weakness.** 931 of 1335 frozen 9 Nov calls had already reached their entry on the 8 Nov Muhurat session, which the freeze (written 7 Nov from 6 Nov data) never saw (`families.data.entry_reached_before_session`). 1056 plans written on the Muhurat evening are marked `stale: false` (`reconciliation[decisions 2026-11-08].counted.marked_stale`).
- **Candidate, exactly.** A frozen call whose data date is earlier than the last session before its own session is not frozen; the freeze is re-run on the latest session. A call made on a special session (Muhurat or any session under 2 hours) carries `special_session: true`.
- **Baseline.** Today's freeze (no check).
- **Evidence required.** A guard, not a return claim: a test that fails when any frozen row has a data date before the last session preceding its session, run on every freeze after 2026-11-13; plus, at the next special session, the count of frozen calls whose entry was reached before their session.
- **Pass rule.** Zero such rows on 20 consecutive freezes. No return figure is needed or claimed.

- **Status.** Exploratory until forward paper. Not run.

## TRP-2 Gap cap on buy-stop fills (entry)

- **Weakness.** Fills sat 0.56 normal days above the stated entry on average [0.51 to 0.61; 2990 calls]; 610 of 2990 (20.40%) filled one normal day or more above it (`families.entry.gap_nd`, `filled_after_gap_one_nd`).
- **Candidate, exactly.** For E1 and buy-stop entries: no fill when the session opens more than 0.5 normal days (20-session average daily range at the data date) above the entry. Every other part of the plan is unchanged.
- **Baseline.** The stated fill (at the entry, or at the open if higher).
- **Evidence required.** At least 100 closed baseline-filled calls on at least 20 evidence sessions, with at least 30 of them in the capped group.
- **Pass rule.** Mean net R per call signalled (a skipped call counts 0) under the candidate minus the baseline has a 90% range above zero, and the share that never worked does not rise by more than 2 points.

- **Status.** Exploratory until forward paper. Not run.

## TRP-3 Seasoned-liquid filter (entry, late in the move)

- **Weakness.** Calls on newly liquid stocks (under 20 evenings in the liquid list) gave -0.11 per rupee risked [-0.22 to 0.01; 289 calls on 111 stocks] against 0.08 [0.04 to 0.12; 2689 calls] for seasoned ones (`families.entry.result_newly_vs_seasoned`); most of those calls are still marked, not closed. 989 of 3660 calls were on stocks outside the liquid list (`families.entry.not_in_liquid_list`). The picks had risen 5.07 points more than the average liquid stock over the 20 sessions before the call (`families.entry.prior_move_20_vs_avg`).
- **Candidate, exactly.** Drop a call when the stock's liquid age (`web/tools/liquid_age.py`) on the data date is under 20. Nothing else changes.
- **Baseline.** All frozen calls.
- **Evidence required.** At least 60 closed newly-liquid calls and 200 closed seasoned calls on at least 20 evidence sessions.
- **Pass rule.** Mean net R of the dropped group minus the kept group has a 90% range below zero, with the same sign in at least two of the three market states it covers; otherwise "insufficient" or "not supported".

- **Status.** Exploratory until forward paper. Not run.

## TRP-4 One call per stock per session (selection, over-trading)

- **Weakness.** 2687 frozen calls are 1625 stock-sessions; 653 stocks sat in two or more lanes on one session, up to 7 (`reconciliation[lane ledger repeats]`). The picks did not beat the average liquid stock bought at the same open: -0.24 points [-0.48 to 0.02; 3655 calls]; with a turnover-only liquid list as the benchmark it is -0.13 [-0.39 to 0.10] (auditor's check, `design/data/track_record_audit_check.json`) (`families.selection.vs_average_stock`).
- **Candidate, exactly.** Keep one call per stock per session: the lane with the earliest attention rank; ties by lane name. The kept call's plan is unchanged.
- **Baseline.** All lane calls.
- **Evidence required.** At least 20 evidence sessions.
- **Pass rule.** The kept set's selection excess (pick minus the same-day average liquid stock, open to the 5th close, after cost) is no worse than the full set's by more than 0.1 points, with the call count reduced. This is a count-hygiene change; no return gain is claimed for it.

- **Status.** Exploratory until forward paper. Not run.

## TRP-5 Short horizons hold the whole position (exit)

- **Weakness.** On the 188 calls whose 3- or 5-session horizon has passed, holding to the horizon gave 0.16 points more than the stated X5 exit [-0.02 to 0.36; 137 stocks] (`families.exit.hold_minus_stated`): the half sold at +1R cost money in these short windows. The range crosses zero and only two horizons have matured.
- **Candidate, exactly.** For calls with a stated horizon of 5 sessions or fewer: no half sale at +1R; stop, else the horizon close.
- **Baseline.** X5 as stated.
- **Evidence required.** At least 100 closed calls with horizons of 5 or fewer on at least 20 evidence sessions; the 8-, 10-, 15- and 20-session horizons are judged separately once 100 of each have closed.
- **Pass rule.** Paired difference (candidate minus X5, % of entry after cost) has a 90% range above zero, and the worst 10% of calls are not worse by more than 0.5 points.

- **Status.** Exploratory until forward paper. Not run.

## Not registered (too few cases or not a repair)

- **Stop and target in one bar:** 1.95% of decided calls [616 decided] (`families.fill.both_in_bar`). Kept at stop first; no repair.
- **Never worked:** 18.06% of decided calls, with 1306 undecided (`families.follow_through.never_worked`). Re-read when the 10-session windows have closed.
- **Wide trail:** never fired inside the matured 3- and 5-session horizons (`families.exit.trail_differs_from_hold` = 0); nothing to test until longer horizons close.
- **resolve_trade on a short window:** 1660 calls would be closed early by X5 if a caller passed an incomplete window (`reconciliation[lane_ledgers.json].counted.resolver_time_exit_on_short_window`). This is a code guard for any new caller of `snipe_ledger.resolve_trade`, not a trading change; lane_ledger already guards it.
- **Micro-size:** not testable; every frozen call is attention-only with size 0.
