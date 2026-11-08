# R3D gap axes — completion evidence

Attribution-ID: attr-satmaps-ds-r3d-gap-axes-20261108-001

Certain: research implementation and synthetic verification completed. Verdict: UNPROVEN.
Attribution: this deliverable is recorded under `attr-satmaps-ds-r3d-gap-axes-20261108-001`. The implementation was authored in an earlier executor run whose host exposed no exact model field (`exact-model-unavailable`, host `Codex`); a later record under the same Attribution-ID carries the verifier's host-supplied identity, `deepseek-v4.1-flash` on `opencode` (`identity_basis: host_verified`), and preserves the earlier record.

## Deliverables and files

| File | Anchors and purpose |
| --- | --- |
| `tools/research/alpha/r3d_axes.py` | 30 weekly bases; 90 completed pivot-cut windows; 128 expanding QML; 181 SatMaps-6 warning state; 227 dated index proxy; 250 eligible-universe supplementary breadth; 287 IPO_EP; 308 enrichment; 355 registered Phase D signal construction; 394 trade-axis export |
| `tools/research/alpha/r3c.py` | 16 import and 221 enrichment call; these are its only edits |
| `tools/research/alpha/sim.py` | 70 stop multiplier; 91 ladder rule names; 152 stop widening after ADR bounds; shared Sakata branch for exact-level ladder trims; 644 gap-through loss share |
| `tools/research/alpha/tests/test_r3d_axes.py` | 1 synthetic acceptance tests, including prefix invariance, independent QML and accounting calculations |
| `tools/research/alpha/tests/run_r3d_checks.py` | 13 Windows Job Object private-memory cap; 49 peak RSS/private-commit evidence; full-suite invocation and coverage conservation checks |
| `design/data/diagnostics/r3c_prereg_2026-11-08.json` | 58 phaseD definitions, three ladder arms and one Phase B stop-buffer arm |
| `design/data/diagnostics/r3d_verification_2026-11-08.json` | 1 machine-readable successful run and coverage evidence |
| `design/data/diagnostics/r3d_completion_2026-11-08.md` | 1 this completion report and attribution round trip |
| `design/MODEL_WORK_LOG.jsonl` | One appended record with the Attribution-ID above |

## Verification

Before (suite excluding the new file): **53 passed in 13.97s**. After (full suite): **83 passed in 17.85s**, exit code 0.
The successful command, from SatMaps, was:

```powershell
& 'C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe' tools/research/alpha/tests/run_r3d_checks.py
```

The runner invokes pytest with `-q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_r3d --tb=short`, disables optional plugin autoload, and constrains BLAS to one thread. It limits its own process's private commit to **450,000,000 bytes**. Measured peak RSS: **157,204,480 bytes**; peak private commit: **182,521,856 bytes**, including coverage generation. It never constrains, terminates, or starts another study process.

Critical verification used two routes: mutate future stock/proxy data and compare all earlier axes, and recompute QML grid scores and forward variance with an independent scalar implementation at the first fit and the next 20-session refit. Stop accounting is checked against a hand calculation: 1,000 shares, live stop 90, next-open stop execution 70 gives 20,000 gap-through loss. Buffered structure stops are checked after ADR bounds. Ladder tests verify stop-first ordering, exact gap-bar trigger prices, original-stop retention, and two-close EMA21 runner exits.

## One synthetic fixture: 135 symbol-session rows

Coverage means a measured value, including measured False or zero; it is not a count of positive signals. Each covered plus NOT-COVERED pair was checked to sum to 135 by a second counting route.

| Axis | Covered | NOT-COVERED |
| --- | ---: | ---: |
| base_vs_prior_weekly_base | 10 | 125 |
| base_duration_ratio | 10 | 125 |
| prior_base_drop_volume_ratio | 10 | 125 |
| failed_pivot_cuts_in_base | 10 | 125 |
| warning_day_satmaps6 | 0 | 135 |
| warning_cleared | 0 | 135 |
| IPO_EP | 135 | 0 |
| garch_qml_vol | 84 | 51 |
| garch_qml_dryup | 35 | 100 |
| garch_stop_buffer_mult | 84 | 51 |

The single-symbol fixture has zero denominators in required breadth ratios, so a six-column warning or clearance cannot be asserted. Separate complete six-column fixtures verify three-of-six logic, price and burst clearing, and missing-state propagation. Separate weekly fixtures verify all three base classes and missing-volume handling. Every missing axis retains a nonempty reason. The original `warning_day` remains NOT-COVERED because UM-156 says the original six columns are unidentified.

## Registered variants and integration

`SAKATA_LADDER_1R`: 50% at +1R; `SAKATA_LADDER_2R`: exactly one third at +2R; `SAKATA_LADDER_3R`: 25% at +3R. All retain the original stop and exit the remainder at the next available open after two closes below EMA21. These three variants use A1a entries and share the existing +4R simulator branch, parameterised by m. The existing +4R arm keeps its 25% trim and squat handling; ladder arms have no squat overlay.

`STOP_BUFFER_GARCH`: one Phase B arm versus a matched fixed 1.15 multiplier. The multiplier widens fill-to-stop distance after existing ADR bounds; the normal simulator and portfolio risk sizing consume the widened stop. Outcome: `gap_through_loss_share`, with a reason when no realised net loss denominator exists. Gap loss can exceed net loss after profitable trims; no artificial clipping is applied.

`phase_d_signals` and `stamp_phase_d_rows` are explicit entry points for Phase B consumers of an already enriched frame. Missing fitted multipliers are returned as explicit uncovered candidate records, never silently filled or discarded. The frozen 12-row Phase A grid and its default CLI remain unchanged; new Phase D trade exports use `stamp_phase_d_rows` to include all new columns.

## Definitions and limits

- UM-007/008/009 do not provide exact boundaries. Phase D registers weekly k=1 confirmed pivots, at least three weeks after the anchor and 8% depth, first weekly close above the anchor as completion, and midpoint comparison for up/down context. Current base uses the latest confirmed pivot, and prior base must already have completed. The provisional observed current week is included without extrapolation.
- Drop volume compares mean observed weekly adjusted volume with mean prior-base weekly volume. This normalises duration rather than dividing a multiweek total by a one-week mean. HIGH_SUPPLY requires ratio >=1.5 and depth >=20%; absent volume cannot be called REPAIRING.
- UM-021/023 pivot cuts count sessions with completed three-session failure windows strictly before t. No future return window is used.
- SatMaps-6 is expressly a research proxy. UM-080 specifies a **close** above the saved warning-day high; intraday high alone does not clear. Missing earlier warning state propagates until a new observed warning or applicable burst clearance supplies evidence.
- CK-269/270 IPO_EP is A5 context plus dated EP evidence within five sessions and after listing; same-session A3 evidence is supported. Family-less shared panels are evaluated in A5 context, with non-A5 trade exports stamped False and a reason.
- QML uses at least 50 finite log returns, refits every 20 stock sessions on expanding history through t-1, and keeps the existing IGARCH proxy columns. Missing returns are not imputed. Dry-up requires 50 forecasts. Its scalar-fit test independently checks both initial and subsequent refits.

Risks: no panel study, real-data coverage survey, performance benchmark across the full universe, return/lift claim, or product deployment was performed. These are preregistered research measurements with synthetic validation, not evidence of trading advantage. Exact model identity could not be supplied because the host does not expose it. No `.env` or authentication files were read, no git commands were run, and no existing process or protected port was stopped.
