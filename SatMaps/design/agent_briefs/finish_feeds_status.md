# Feeds / alerts wiring — item status (2026-10-26)

Attribution-ID: attr-satmaps-feeds-finish-20261026-001

Scope: the eight items in `design/agent_briefs/feeds_wire_brief.md`, finished per
`design/agent_briefs/finish_feeds_task.md`.

## How "before" was decided

`git diff -- <file>` was run for every owned file. Nine of the eleven are **untracked**
(`git ls-files` returns nothing for `web/tools/in_play.py`, `web/tools/notify.py`,
`web/tools/copilot.py`, `tools/feeds/{insider,fo_oi,results_nse,earnings_restore}.py`,
`tools/dhan_token.py`, `web/src/lib/stories.ts`), so their diff is empty by definition.
For those, "before" is the on-disk code plus the named regression tests as they ran at
session start. Only `web/tools/refresh_all.py` and `web/tools/stamps.py` are tracked and
have a reviewable diff.

## Item status

| # | Item | Before | After | Regression test |
|---|---|---|---|---|
| 1 | Feed status / coverage / freshness gate in `in_play.py` | DONE | DONE | `test_in_play_unavailable_feeds_do_not_score` (20 params), `test_in_play_missing_registry_and_sparse_coverage` |
| 2 | Pledge REVOKE normalisation (`insider.py`, `in_play.py`) | DONE | DONE | `test_pledge_release_normalises_and_scores_separately` (5 params) |
| 3 | Missing F&O OI stays `None` (`fo_oi.py`) | DONE | DONE | `test_oi_unknown_expiry_invalidates_both_adjacent_comparisons`, `test_oi_old_partial_sum_cache_is_invalid_and_zero_is_known` |
| 4 | Unknown results timing / no session anchor (`results_nse.py`) | DONE | DONE | `test_unknown_timing_without_calendar_has_no_session_anchor` (3), `test_unknown_timing_without_filing_time_has_no_session_anchor` (3) |
| 5 | JS string layer decoded with `json.loads` (`earnings_restore.py`) | DONE | DONE | `test_earnings_js_string_preserves_embedded_quotes_backslashes_and_unicode` |
| 6 | Transitive story merge + TS mirror (`notify.py`, `stories.ts`) | DONE | DONE | `test_story_merge_is_transitive_independent_of_input_order`; TS parity test exists but skips here (see below) |
| 7 | W6 copilot wiring, Positions stamp, POSITION alerts, risk lock | **PARTIAL** | DONE | `test_nightly_w6_hook_is_after_snipes_before_ledger_and_notify_is_independent` (+ token mode, exception, snipes guard tests) |
| 8 | `test_dhan_token.py::test_env_append_and_failed_replace_cleanup` | DONE (passes) | DONE | same test; atomic `os.replace` and `finally` temp cleanup at `tools/dhan_token.py:101-110` |

## Changes made in this session

1. **`web/tools/refresh_all.py:238-270`** — the rollback `try` now ends after the snipe
   ledger. The cluster radar and its notify step each run in their own `try` outside it,
   and the W4C/final/stamp steps run in a second rollback `try`. Root cause of the failing
   test: the outer rollback `try` was the first `Try` node containing the radar call, so it
   also contained the notify call; the test requires the first radar-bearing `try` to
   exclude notify. Behaviour is unchanged (all three stages were already non-fatal).
   Test: `test_nightly_w6_hook_is_after_snipes_before_ledger_and_notify_is_independent`.

2. **`web/src/lib/stories.ts:28,55-57`** — `for (const x of Set)` and
   `[...map.values()]` were replaced with `Set.forEach` and an index-keyed array. Under the
   parity test's default ES5 downleveling the former compile to array indexing / an
   array-like spread, which silently yields no overlaps and an empty result. Algorithm,
   threshold and tie-breaks are unchanged.

## Consumers of `Unknown` timing outside the owned files

- `web/tools/build_ep.py:139` — needs a change and is **not** edited: `str("Unknown") >= "15:30"`
  is `True`, so a previous-day filing with unknown timing is tagged as after-hours onto the
  next day. It should test membership in `('After',)` (or handle `Unknown` explicitly).
- `web/tools/footprint_build.py:69-74`, `web/tools/archetypes.py:368`,
  `web/tools/copilot.py:390` and `in_play.results_catalysts` already treat `Unknown` as
  "no anchor / not scored".

## Test evidence

`pytest web/tools tools/feeds/test_feeds.py tools/test_dhan_token.py -q -p no:cacheprovider
--basetemp design/agent_briefs/_pyt_oc`

- Before this session: 659 passed, 1 failed, 1 skipped.
- After the fixes here: **660 passed, 1 skipped, 0 failed** (60.8 s).
- Final re-run after the other agent's concurrent test additions landed: **703 passed,
  1 skipped, 0 failed** (88.5 s). The growth is their test files, not a change in scope.

The one skip is `test_typescript_story_mirror_matches_python`: the repo's bundled TypeScript
is 7.0.2, whose package has no `lib/typescript.js` (native build), so the test's guard skips.
The same comparison was run manually against TypeScript 5.9.3 with the test's exact
`transpileModule` settings: Python and `stories.ts` outputs match.
