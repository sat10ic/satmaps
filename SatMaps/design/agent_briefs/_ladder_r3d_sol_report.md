Implemented R3D. **53 → 83 tests pass**; peak RAM **154.8 MB**.

Exact model ID was unavailable; the single attribution record states that explicitly.

Changed files: [axes](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/r3d_axes.py:30), [integration](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/r3c.py:221), [simulator](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/sim.py:466), [tests](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/tests/test_r3d_axes.py:1), [memory-capped runner](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/tests/run_r3d_checks.py:13).

[Preregistered](/C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/diagnostics/r3c_prereg_2026-11-08.json:58): `SAKATA_LADDER_1R`, `SAKATA_LADDER_2R`, `SAKATA_LADDER_3R`, and `STOP_BUFFER_GARCH`.

Coverage on one 135-row synthetic fixture:

| Axis | Covered |
|---|---:|
| `base_vs_prior_weekly_base` | 10 |
| `base_duration_ratio` | 10 |
| `prior_base_drop_volume_ratio` | 10 |
| `failed_pivot_cuts_in_base` | 10 |
| `warning_day_satmaps6` | 0 |
| `warning_cleared` | 0 |
| `IPO_EP` | 135 |
| `garch_qml_vol` | 84 |
| `garch_qml_dryup` | 35 |
| `garch_stop_buffer_mult` | 84 |

Warning coverage is zero because the single-symbol fixture has zero breadth denominators; separate fixtures verify warning logic. Missing axes carry reasons.

[Verification evidence](/C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/diagnostics/r3d_verification_2026-11-08.json:1), [completion report](/C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/diagnostics/r3d_completion_2026-11-08.md:1), and [one appended log record](/C:/Users/satta/Downloads/koreanguy/SatMaps/design/MODEL_WORK_LOG.jsonl:1058).

Risks: definitions remain **UNPROVEN**; no panel study or real-data coverage audit ran. All process, port, file-access, and git restrictions were respected.