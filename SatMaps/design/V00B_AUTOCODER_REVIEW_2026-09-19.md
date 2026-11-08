# V00B - coordinating-agent review and independent verification

Attribution-ID: attr-satmaps-v00b-review-20260919-070
Reviewed: 2026-09-19T20:25+05:30 (Asia/Calcutta)
Reviewer: AutoCoder (coordinating agent), runtime model `zai/tdpsk_deepseek-v4-flash-202605`
Executed by: ZCode, delegated in this session; executor record `attr-satmaps-v00b-closure-20260919-069`

## Scope of this review

ZCode reported V00B complete against all four acceptance clauses. This document is the
coordinating agent's independent check of that claim: the harnesses were re-run by the
reviewer, the log record and the Attribution-ID round trip were re-verified, and the
standing constraints were re-checked against the shipped files. ZCode's self-report is
quoted as a self-report and is not treated as verification of itself.

## Independent verification (reviewer's own runs)

| Command (cwd `SatMaps/`) | Result | Exit |
|---|---|---|
| `py tools/build_rts_data.py` x3 | identical SHA256 `B7346C41...AC883C` on all runs; deterministic | 0 |
| `node tools/verify_rts_game.cjs` x3 | `checks: 107, failed: 0`, `overall_pass: true` each time | 0 |
| `node tools/verify_rts_states.cjs` | `8/8 PASS`, `page errors: 0`, `pass: true` | 0 |

Baseline reproduced before ZCode's change: `checks: 83, failed: 0`, both harnesses green,
and the pre-change `rts_data.js` hash was `409BC685...04958BB`.

### New checks the reviewer read back from the harness output

All twenty-four added checks were printed and inspected, not merely counted. Representative
payloads: `tier.t0_t1_t2_slots_present_per_route` (`stack` 3/3/3, `map` 1/1/1, `dossier`
1/1/1, `quadrant` 4/4/4, `dispatch` 1/4/4); `tier.no_granular_field_at_t0` (36 raw payload
keys exist, none at T0); `density.same_policy_and_counts_in_both` (action `watch`, roster 3,
verdict `watch` in both densities); `density.same_route_semantics_in_both` (5 routes both);
`link.hash_direct_link_survives_a_reload` (`#map?unit=SANSERA` survives reload with the pin
intact); `link.unknown_target_renders_the_empty_state` (names the symbol, leaks no other
unit); `focus.returns_to_the_invoking_control`; `focus.radial_returns_to_its_invoker`;
`family.union_declared_with_its_rule` (fresh 7, proven 3, overlap 0, union 10 of 32);
`family.overlap_disclosed_not_hidden` (the zero overlap is disclosed with its reason);
`family.membership_never_overrides_eligibility`;
`pillar.risk_unavailable_and_no_quantity_anywhere` (`qty: 0`, `sized: 0`);
`route.empty_loading_error_unavailable_no_trade_states` (all five states asserted).

## Clause-by-clause

| Clause | Satisfied by | Reviewer's read |
|---|---|---|
| 1 five routes, stable containers, T0/T1/T2 slots, Quadrant a full fifth screen | `route.five_routes_render_with_stable_containers`, `tier.*` (5 checks), `design/V00B_ROUTES_DISCLOSURE_FREEZE.md` sections 1-2 | Met. Tiers are implemented in all five routes, not described only. |
| 2 density shares evidence, policy, route semantics | `density.*` (5 checks), freeze section 3 | Met. Identical fact keys, action, verdict, roster and candidate counts; only T0 form and default-open tier differ. |
| 3 focus order, drawer/page, focus return, direct link, and the five states per route | `focus.*` (4), `link.*` (2), `route.empty_loading_error_unavailable_no_trade_states`, freeze section 4 | Met at the specification level required by the clause. The `loading` assertion uses the pre-`data-ready` flag rather than a simulated spinner - disclosed, and honest, since the prototype has no asynchronous load. |
| 4 six pillars plus the two candidate families as a union with disclosed overlap | `pillar.six_remain_the_organizing_model`, `family.*` (5), freeze section 6 | Met. Families are computed once in the builder and never override eligibility. |

## Findings

1. **Work-log schema drift (minor, not corrected in place).** ZCode's record uses the key
   `id` where the preceding 141 records use `attribution_id`. A reader that expects the
   established key will miss the record's identity. `MODEL_WORK_LOG.jsonl` is append-only,
   so this is recorded here rather than edited in place.
2. **Work-log timestamp is wrong (minor).** The record's `completed_at` reads
   `2026-09-19T23:45:00+05:30`; the work actually completed at approximately 20:20
   Asia/Calcutta, as evidenced by the harness artefact timestamps and this session's clock.
3. **Stray repo-root artefact (benign).** `koreanguy/test-results/.last-run.json` was
   created at 20:20:21 by the Playwright run, outside `SatMaps/`. It contains
   `{"status":"failed","failedTests":[]}` - Playwright bookkeeping, contradicted by the
   harnesses' own exit codes. It was left in place rather than deleted, because deleting
   outside the delegated scope was not authorised for this node.
4. **Flaky pre-existing frame check, not reproduced here.** ZCode reports
   `anim.native_tween_within_frame_budget` failing intermittently and supplies a stub-based
   A/B in place of a true before/after, which is impossible because `design/prototype/` is
   untracked in git. The reviewer ran the full harness three times and the check passed each
   time, so the flakiness is neither confirmed nor refuted - it is an open, disclosed risk.
5. **Accepted deviations.** `rts_data.js` is no longer byte-identical to the previous hash:
   the builder now emits the candidate families (+2,274 bytes, deterministic, additive only).
   `--region-min-pct` was deleted (no consumer; its only encoding is degenerate on this
   cohort) and `--node-min-r` now moves real geometry. Both were disclosed by the executor
   and are within the authorised scope.
6. **Constraints re-checked on the shipped files.** No external URL in any prototype file;
   no raw hex in `rts_app.css`; `ui/vendor/` unchanged (still d3-hierarchy 3.1.2 and the
   pre-existing Lightweight Charts only); `design/archive/v00a_astra_light_2026-09-19/`
   untouched; pillar 6 still renders UNAVAILABLE with no quantity anywhere; 51 `FIXTURE`
   tags remain in the prototype.

## Decision

V00B acceptance clauses 1-4 are satisfied and independently verified. The two work-log
defects in findings 1-2 are process hygiene, not deliverable defects, and are recorded
rather than repaired in place. The coordinating agent marks V00B DONE and advances the
queue.