# Phase 2 Catalyst Study: EP / dEP / PEAD Re-Run, DPC 6 Burst Fix & APOLLO Event-Aware Rule

<!-- Attribution-ID: SATMAPS-EGE-W5-STUDY-2026-11 -->

> [!IMPORTANT]
> **EXPLORATORY and UNPROVEN by construction.** Every cell evaluated on the liquid NSE EQ universe
> under strict pre-registered hypotheses (`design/data/catalyst_w5/prereg.json`), 2-way clustered CIs,
> Benjamini-Hochberg FDR (`q <= 0.10`), matched random controls, and conservative transaction costs.
> Never claimed as PROVEN or SUPPORTED.

## Executive Summary

- **Pre-registration SHA256:** `834c35edc3359593b9561d88647f5177589492498a575382ab01a4ceac24cfff` (locked prior to execution).
- **Dataset:** 43,520 merged earnings events in `ep_earnings_merged.jsonl` (including the 4,218 backfilled events covering Dec 2025–Jun 2026).
- **F&O Closing-Auction Regime Break:** On/after `2026-08-03`, `12390` F&O symbol-sessions masked `ls` and LS-derived features to `NaN`.
- **Tested Cells Summary:** 84 total cells declared:
  - **PROFITABLE AFTER COSTS:** 0
  - **LIFT ONLY:** 21
  - **PROMISING:** 16
  - **NO EDGE SEEN:** 47
  - **UNDERPOWERED:** 0

---

## 1. Day-1 Earnings Reactions: Standard Gap EP vs Day-1 Burst EP (DPC 6 / §5.2)

PRESENCE_ENGINE_SPEC §5.2 and DPC 6 mandate evaluating whether Day-1 results bursts (`gap < 2.5%`, `move >= 2.0 ADR`, `DCR >= 0.70`, `volume >= 3.0x`)
produce immediate tradeable edge comparable to standard gap EPs, justifying routing to `EP` (`TRIGGER_READY`) rather than deferring to `dEP` stalking.

| Cell ID | Setup | Entry | Stop | Exit | N | Net R [95% CI] | Win% | Control R | Net Lift R [95% CI] | q_lift | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `ARM1_EP_GAP|E1|1.25adr|X4` | ARM1_EP_GAP | E1 | 1.25adr | X4 | 35 | **-0.360** [-0.61, -0.11] | 37.1% | -0.362 | **+0.002** [-0.24, +0.24] | 0.988 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.25adr|X5` | ARM1_EP_GAP | E1 | 1.25adr | X5 | 35 | **-0.451** [-0.74, -0.16] | 37.1% | -0.398 | **-0.054** [-0.34, +0.24] | 0.816 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.25adr|hold10` | ARM1_EP_GAP | E1 | 1.25adr | hold10 | 35 | **-0.594** [-0.98, -0.21] | 22.9% | -0.494 | **-0.100** [-0.46, +0.25] | 0.717 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.25adr|hold20` | ARM1_EP_GAP | E1 | 1.25adr | hold20 | 35 | **-0.746** [-1.14, -0.35] | 14.3% | -0.450 | **-0.296** [-0.67, +0.08] | 0.208 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.25adr|hold5` | ARM1_EP_GAP | E1 | 1.25adr | hold5 | 35 | **-0.547** [-0.90, -0.20] | 28.6% | -0.432 | **-0.116** [-0.41, +0.18] | 0.570 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.5adr|X4` | ARM1_EP_GAP | E1 | 1.5adr | X4 | 35 | **-0.262** [-0.48, -0.05] | 40.0% | -0.332 | **+0.070** [-0.14, +0.28] | 0.632 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.5adr|X5` | ARM1_EP_GAP | E1 | 1.5adr | X5 | 35 | **-0.252** [-0.56, +0.06] | 45.7% | -0.383 | **+0.131** [-0.15, +0.41] | 0.478 | `PROMISING` |
| `ARM1_EP_GAP|E1|1.5adr|hold10` | ARM1_EP_GAP | E1 | 1.5adr | hold10 | 35 | **-0.419** [-0.81, -0.03] | 31.4% | -0.412 | **-0.006** [-0.37, +0.36] | 0.985 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.5adr|hold20` | ARM1_EP_GAP | E1 | 1.5adr | hold20 | 35 | **-0.545** [-0.99, -0.10] | 20.0% | -0.529 | **-0.016** [-0.44, +0.40] | 0.975 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.5adr|hold5` | ARM1_EP_GAP | E1 | 1.5adr | hold5 | 35 | **-0.394** [-0.71, -0.08] | 34.3% | -0.459 | **+0.065** [-0.19, +0.32] | 0.756 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.8adr|X4` | ARM1_EP_GAP | E1 | 1.8adr | X4 | 35 | **-0.202** [-0.38, -0.02] | 40.0% | -0.321 | **+0.119** [-0.04, +0.28] | 0.217 | `PROMISING` |
| `ARM1_EP_GAP|E1|1.8adr|X5` | ARM1_EP_GAP | E1 | 1.8adr | X5 | 35 | **-0.312** [-0.60, -0.02] | 42.9% | -0.353 | **+0.041** [-0.24, +0.32] | 0.857 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.8adr|hold10` | ARM1_EP_GAP | E1 | 1.8adr | hold10 | 35 | **-0.435** [-0.78, -0.09] | 31.4% | -0.416 | **-0.019** [-0.34, +0.30] | 0.952 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.8adr|hold20` | ARM1_EP_GAP | E1 | 1.8adr | hold20 | 35 | **-0.568** [-0.96, -0.18] | 20.0% | -0.484 | **-0.085** [-0.45, +0.28] | 0.778 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E1|1.8adr|hold5` | ARM1_EP_GAP | E1 | 1.8adr | hold5 | 35 | **-0.334** [-0.61, -0.05] | 34.3% | -0.381 | **+0.046** [-0.21, +0.30] | 0.816 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E2|1.25adr|X4` | ARM1_EP_GAP | E2 | 1.25adr | X4 | 50 | **-0.070** [-0.31, +0.17] | 44.0% | -0.451 | **+0.381** [+0.16, +0.60] | 0.003 | `LIFT ONLY` |
| `ARM1_EP_GAP|E2|1.25adr|X5` | ARM1_EP_GAP | E2 | 1.25adr | X5 | 50 | **-0.143** [-0.40, +0.11] | 50.0% | -0.612 | **+0.469** [+0.23, +0.70] | 0.000 | `LIFT ONLY` |
| `ARM1_EP_GAP|E2|1.25adr|hold10` | ARM1_EP_GAP | E2 | 1.25adr | hold10 | 50 | **-0.343** [-0.67, -0.02] | 32.0% | -0.726 | **+0.383** [+0.05, +0.71] | 0.048 | `PROMISING` |
| `ARM1_EP_GAP|E2|1.25adr|hold20` | ARM1_EP_GAP | E2 | 1.25adr | hold20 | 50 | **-0.443** [-0.85, -0.04] | 22.0% | -0.667 | **+0.224** [-0.21, +0.66] | 0.436 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E2|1.25adr|hold5` | ARM1_EP_GAP | E2 | 1.25adr | hold5 | 50 | **-0.252** [-0.55, +0.05] | 36.0% | -0.537 | **+0.285** [-0.06, +0.63] | 0.179 | `NO EDGE SEEN` |
| `ARM1_EP_GAP|E2|1.5adr|X4` | ARM1_EP_GAP | E2 | 1.5adr | X4 | 50 | **-0.072** [-0.28, +0.13] | 44.0% | -0.530 | **+0.458** [+0.28, +0.64] | 0.000 | `LIFT ONLY` |
| `ARM1_EP_GAP|E2|1.5adr|X5` | ARM1_EP_GAP | E2 | 1.5adr | X5 | 50 | **-0.159** [-0.41, +0.09] | 50.0% | -0.705 | **+0.545** [+0.29, +0.80] | 0.000 | `LIFT ONLY` |
| `ARM1_EP_GAP|E2|1.5adr|hold10` | ARM1_EP_GAP | E2 | 1.5adr | hold10 | 50 | **-0.278** [-0.57, +0.01] | 34.0% | -0.649 | **+0.371** [+0.11, +0.63] | 0.014 | `PROMISING` |
| `ARM1_EP_GAP|E2|1.5adr|hold20` | ARM1_EP_GAP | E2 | 1.5adr | hold20 | 50 | **-0.383** [-0.73, -0.04] | 24.0% | -0.872 | **+0.490** [+0.15, +0.83] | 0.013 | `PROMISING` |
| `ARM1_EP_GAP|E2|1.5adr|hold5` | ARM1_EP_GAP | E2 | 1.5adr | hold5 | 50 | **-0.253** [-0.52, +0.01] | 36.0% | -0.749 | **+0.496** [+0.20, +0.79] | 0.004 | `PROMISING` |
| `ARM1_EP_GAP|E2|1.8adr|X4` | ARM1_EP_GAP | E2 | 1.8adr | X4 | 50 | **-0.073** [-0.26, +0.11] | 44.0% | -0.596 | **+0.522** [+0.34, +0.70] | 0.000 | `LIFT ONLY` |
| `ARM1_EP_GAP|E2|1.8adr|X5` | ARM1_EP_GAP | E2 | 1.8adr | X5 | 50 | **-0.068** [-0.32, +0.18] | 56.0% | -0.684 | **+0.616** [+0.35, +0.89] | 0.000 | `LIFT ONLY` |
| `ARM1_EP_GAP|E2|1.8adr|hold10` | ARM1_EP_GAP | E2 | 1.8adr | hold10 | 50 | **-0.208** [-0.49, +0.07] | 40.0% | -0.693 | **+0.485** [+0.18, +0.79] | 0.006 | `PROMISING` |
| `ARM1_EP_GAP|E2|1.8adr|hold20` | ARM1_EP_GAP | E2 | 1.8adr | hold20 | 50 | **-0.277** [-0.63, +0.07] | 32.0% | -0.746 | **+0.469** [+0.07, +0.87] | 0.046 | `PROMISING` |
| `ARM1_EP_GAP|E2|1.8adr|hold5` | ARM1_EP_GAP | E2 | 1.8adr | hold5 | 50 | **-0.223** [-0.47, +0.02] | 36.0% | -0.611 | **+0.388** [+0.13, +0.64] | 0.008 | `PROMISING` |
| `ARM2_EP_BURST|E1|1.25adr|X4` | ARM2_EP_BURST | E1 | 1.25adr | X4 | 80 | **-0.325** [-0.50, -0.15] | 36.2% | -0.363 | **+0.038** [-0.15, +0.22] | 0.808 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.25adr|X5` | ARM2_EP_BURST | E1 | 1.25adr | X5 | 80 | **-0.526** [-0.71, -0.35] | 37.5% | -0.443 | **-0.084** [-0.28, +0.11] | 0.521 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.25adr|hold10` | ARM2_EP_BURST | E1 | 1.25adr | hold10 | 80 | **-0.570** [-0.82, -0.32] | 23.8% | -0.547 | **-0.022** [-0.30, +0.25] | 0.939 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.25adr|hold20` | ARM2_EP_BURST | E1 | 1.25adr | hold20 | 80 | **-0.593** [-0.92, -0.27] | 13.8% | -0.522 | **-0.072** [-0.44, +0.30] | 0.816 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.25adr|hold5` | ARM2_EP_BURST | E1 | 1.25adr | hold5 | 80 | **-0.498** [-0.74, -0.25] | 23.8% | -0.456 | **-0.042** [-0.30, +0.22] | 0.840 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.5adr|X4` | ARM2_EP_BURST | E1 | 1.5adr | X4 | 80 | **-0.245** [-0.40, -0.09] | 38.8% | -0.333 | **+0.088** [-0.08, +0.26] | 0.436 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.5adr|X5` | ARM2_EP_BURST | E1 | 1.5adr | X5 | 80 | **-0.356** [-0.54, -0.17] | 43.8% | -0.421 | **+0.065** [-0.13, +0.26] | 0.632 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.5adr|hold10` | ARM2_EP_BURST | E1 | 1.5adr | hold10 | 80 | **-0.327** [-0.63, -0.02] | 31.2% | -0.476 | **+0.149** [-0.13, +0.43] | 0.418 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.5adr|hold20` | ARM2_EP_BURST | E1 | 1.5adr | hold20 | 80 | **-0.347** [-0.69, -0.00] | 20.0% | -0.562 | **+0.215** [-0.10, +0.53] | 0.282 | `PROMISING` |
| `ARM2_EP_BURST|E1|1.5adr|hold5` | ARM2_EP_BURST | E1 | 1.5adr | hold5 | 80 | **-0.310** [-0.56, -0.06] | 31.2% | -0.410 | **+0.100** [-0.12, +0.32] | 0.505 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E1|1.8adr|X4` | ARM2_EP_BURST | E1 | 1.8adr | X4 | 80 | **-0.139** [-0.28, -0.00] | 42.5% | -0.331 | **+0.193** [+0.04, +0.34] | 0.028 | `LIFT ONLY` |
| `ARM2_EP_BURST|E1|1.8adr|X5` | ARM2_EP_BURST | E1 | 1.8adr | X5 | 80 | **-0.257** [-0.43, -0.09] | 48.8% | -0.444 | **+0.186** [+0.02, +0.35] | 0.057 | `PROMISING` |
| `ARM2_EP_BURST|E1|1.8adr|hold10` | ARM2_EP_BURST | E1 | 1.8adr | hold10 | 80 | **-0.279** [-0.55, -0.01] | 37.5% | -0.507 | **+0.229** [-0.03, +0.49] | 0.153 | `PROMISING` |
| `ARM2_EP_BURST|E1|1.8adr|hold20` | ARM2_EP_BURST | E1 | 1.8adr | hold20 | 80 | **-0.313** [-0.61, -0.01] | 23.8% | -0.520 | **+0.207** [-0.06, +0.47] | 0.211 | `PROMISING` |
| `ARM2_EP_BURST|E1|1.8adr|hold5` | ARM2_EP_BURST | E1 | 1.8adr | hold5 | 80 | **-0.297** [-0.51, -0.08] | 32.5% | -0.429 | **+0.132** [-0.08, +0.35] | 0.338 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.25adr|X4` | ARM2_EP_BURST | E2 | 1.25adr | X4 | 114 | **-0.119** [-0.31, +0.07] | 39.5% | -0.589 | **+0.470** [+0.24, +0.70] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.25adr|X5` | ARM2_EP_BURST | E2 | 1.25adr | X5 | 114 | **-0.203** [-0.40, -0.00] | 54.4% | -0.735 | **+0.532** [+0.32, +0.75] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.25adr|hold10` | ARM2_EP_BURST | E2 | 1.25adr | hold10 | 114 | **-0.312** [-0.62, -0.01] | 29.8% | -0.736 | **+0.424** [+0.14, +0.71] | 0.009 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.25adr|hold20` | ARM2_EP_BURST | E2 | 1.25adr | hold20 | 114 | **-0.373** [-0.71, -0.04] | 19.3% | -0.767 | **+0.394** [+0.07, +0.72] | 0.038 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.25adr|hold5` | ARM2_EP_BURST | E2 | 1.25adr | hold5 | 114 | **-0.284** [-0.53, -0.04] | 33.3% | -0.758 | **+0.474** [+0.22, +0.73] | 0.001 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.5adr|X4` | ARM2_EP_BURST | E2 | 1.5adr | X4 | 114 | **-0.082** [-0.25, +0.09] | 42.1% | -0.589 | **+0.507** [+0.29, +0.73] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.5adr|X5` | ARM2_EP_BURST | E2 | 1.5adr | X5 | 114 | **-0.157** [-0.35, +0.03] | 55.3% | -0.738 | **+0.582** [+0.38, +0.78] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.5adr|hold10` | ARM2_EP_BURST | E2 | 1.5adr | hold10 | 114 | **-0.243** [-0.51, +0.02] | 34.2% | -0.681 | **+0.439** [+0.15, +0.73] | 0.008 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.5adr|hold20` | ARM2_EP_BURST | E2 | 1.5adr | hold20 | 114 | **-0.222** [-0.52, +0.08] | 27.2% | -0.774 | **+0.552** [+0.28, +0.82] | 0.000 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.5adr|hold5` | ARM2_EP_BURST | E2 | 1.5adr | hold5 | 114 | **-0.235** [-0.45, -0.02] | 36.8% | -0.730 | **+0.495** [+0.27, +0.72] | 0.000 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.8adr|X4` | ARM2_EP_BURST | E2 | 1.8adr | X4 | 114 | **-0.056** [-0.20, +0.09] | 43.0% | -0.607 | **+0.550** [+0.36, +0.74] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.8adr|X5` | ARM2_EP_BURST | E2 | 1.8adr | X5 | 114 | **-0.109** [-0.30, +0.08] | 55.3% | -0.742 | **+0.633** [+0.42, +0.84] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.8adr|hold10` | ARM2_EP_BURST | E2 | 1.8adr | hold10 | 114 | **-0.192** [-0.42, +0.03] | 39.5% | -0.713 | **+0.521** [+0.28, +0.76] | 0.000 | `NO EDGE SEEN` |
| `ARM2_EP_BURST|E2|1.8adr|hold20` | ARM2_EP_BURST | E2 | 1.8adr | hold20 | 114 | **-0.134** [-0.43, +0.16] | 32.5% | -0.741 | **+0.608** [+0.34, +0.88] | 0.000 | `LIFT ONLY` |
| `ARM2_EP_BURST|E2|1.8adr|hold5` | ARM2_EP_BURST | E2 | 1.8adr | hold5 | 114 | **-0.207** [-0.39, -0.03] | 38.6% | -0.767 | **+0.561** [+0.35, +0.77] | 0.000 | `NO EDGE SEEN` |
| `ARM3_DEP|E1|1.25adr|X4` | ARM3_DEP | E1 | 1.25adr | X4 | 178 | **-0.212** [-0.30, -0.12] | 35.4% | -0.297 | **+0.085** [-0.01, +0.18] | 0.162 | `PROMISING` |
| `ARM3_DEP|E1|1.25adr|X5` | ARM3_DEP | E1 | 1.25adr | X5 | 178 | **-0.407** [-0.58, -0.24] | 41.6% | -0.314 | **-0.093** [-0.27, +0.08] | 0.417 | `NO EDGE SEEN` |
| `ARM3_DEP|E1|1.25adr|hold10` | ARM3_DEP | E1 | 1.25adr | hold10 | 178 | **-0.325** [-0.56, -0.09] | 28.6% | -0.343 | **+0.019** [-0.23, +0.27] | 0.939 | `NO EDGE SEEN` |
| `ARM3_DEP|E1|1.25adr|hold20` | ARM3_DEP | E1 | 1.25adr | hold20 | 178 | **-0.086** [-0.48, +0.31] | 25.8% | -0.347 | **+0.261** [-0.13, +0.66] | 0.296 | `NO EDGE SEEN` |
| `ARM3_DEP|E1|1.5adr|X4` | ARM3_DEP | E1 | 1.5adr | X4 | 178 | **-0.112** [-0.18, -0.05] | 37.6% | -0.304 | **+0.192** [+0.11, +0.27] | 0.000 | `LIFT ONLY` |
| `ARM3_DEP|E1|1.5adr|X5` | ARM3_DEP | E1 | 1.5adr | X5 | 178 | **-0.114** [-0.31, +0.09] | 53.4% | -0.363 | **+0.249** [+0.06, +0.44] | 0.024 | `LIFT ONLY` |
| `ARM3_DEP|E1|1.5adr|hold10` | ARM3_DEP | E1 | 1.5adr | hold10 | 178 | **-0.184** [-0.39, +0.02] | 37.1% | -0.347 | **+0.163** [-0.05, +0.38] | 0.217 | `PROMISING` |
| `ARM3_DEP|E1|1.5adr|hold20` | ARM3_DEP | E1 | 1.5adr | hold20 | 178 | **+0.025** [-0.34, +0.39] | 36.5% | -0.456 | **+0.481** [+0.14, +0.83] | 0.015 | `LIFT ONLY` |
| `ARM3_DEP|E1|1.8adr|X4` | ARM3_DEP | E1 | 1.8adr | X4 | 178 | **-0.206** [-0.29, -0.12] | 35.4% | -0.262 | **+0.056** [-0.04, +0.15] | 0.358 | `PROMISING` |
| `ARM3_DEP|E1|1.8adr|X5` | ARM3_DEP | E1 | 1.8adr | X5 | 178 | **-0.334** [-0.52, -0.15] | 45.5% | -0.337 | **+0.003** [-0.17, +0.18] | 0.985 | `NO EDGE SEEN` |
| `ARM3_DEP|E1|1.8adr|hold10` | ARM3_DEP | E1 | 1.8adr | hold10 | 178 | **-0.306** [-0.54, -0.07] | 30.3% | -0.325 | **+0.019** [-0.21, +0.25] | 0.939 | `NO EDGE SEEN` |
| `ARM3_DEP|E1|1.8adr|hold20` | ARM3_DEP | E1 | 1.8adr | hold20 | 178 | **-0.042** [-0.45, +0.36] | 29.2% | -0.373 | **+0.332** [-0.05, +0.71] | 0.155 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.25adr|X4` | ARM3_DEP | E2 | 1.25adr | X4 | 287 | **-0.315** [-0.41, -0.23] | 34.1% | -0.524 | **+0.209** [+0.09, +0.33] | 0.002 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.25adr|X5` | ARM3_DEP | E2 | 1.25adr | X5 | 287 | **-0.418** [-0.57, -0.26] | 43.2% | -0.612 | **+0.194** [+0.04, +0.35] | 0.029 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.25adr|hold10` | ARM3_DEP | E2 | 1.25adr | hold10 | 287 | **-0.416** [-0.66, -0.18] | 25.8% | -0.676 | **+0.260** [+0.02, +0.50] | 0.059 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.25adr|hold20` | ARM3_DEP | E2 | 1.25adr | hold20 | 287 | **-0.189** [-0.57, +0.20] | 21.2% | -0.729 | **+0.539** [+0.17, +0.91] | 0.012 | `LIFT ONLY` |
| `ARM3_DEP|E2|1.5adr|X4` | ARM3_DEP | E2 | 1.5adr | X4 | 287 | **-0.137** [-0.20, -0.08] | 39.0% | -0.684 | **+0.546** [+0.42, +0.67] | 0.000 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.5adr|X5` | ARM3_DEP | E2 | 1.5adr | X5 | 287 | **-0.141** [-0.33, +0.04] | 50.9% | -0.833 | **+0.691** [+0.50, +0.88] | 0.000 | `LIFT ONLY` |
| `ARM3_DEP|E2|1.5adr|hold10` | ARM3_DEP | E2 | 1.5adr | hold10 | 287 | **-0.197** [-0.39, -0.01] | 38.3% | -0.818 | **+0.621** [+0.44, +0.80] | 0.000 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.5adr|hold20` | ARM3_DEP | E2 | 1.5adr | hold20 | 287 | **-0.009** [-0.35, +0.33] | 35.9% | -0.862 | **+0.853** [+0.53, +1.17] | 0.000 | `LIFT ONLY` |
| `ARM3_DEP|E2|1.8adr|X4` | ARM3_DEP | E2 | 1.8adr | X4 | 287 | **-0.310** [-0.40, -0.22] | 34.5% | -0.504 | **+0.194** [+0.07, +0.31] | 0.004 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.8adr|X5` | ARM3_DEP | E2 | 1.8adr | X5 | 287 | **-0.386** [-0.54, -0.23] | 44.2% | -0.620 | **+0.234** [+0.08, +0.38] | 0.007 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.8adr|hold10` | ARM3_DEP | E2 | 1.8adr | hold10 | 287 | **-0.407** [-0.65, -0.17] | 26.8% | -0.662 | **+0.255** [+0.01, +0.50] | 0.076 | `NO EDGE SEEN` |
| `ARM3_DEP|E2|1.8adr|hold20` | ARM3_DEP | E2 | 1.8adr | hold20 | 287 | **-0.182** [-0.57, +0.21] | 22.3% | -0.677 | **+0.496** [+0.13, +0.86] | 0.019 | `LIFT ONLY` |

---

## 2. PEAD Swing Drift Horizons (10 vs 20 Sessions, EGE §M Rule 4)

Comparing 10-session vs 20-session post-reaction drift alongside X5 trailing exits to assess post-earnings drift continuation:

| Catalyst Family | Hold 10 Net R | Hold 20 Net R | X5 Half-1R Trail Net R | Drift Expansion (20 vs 10) | PEAD Verdict |
|---|---|---|---|---|---|
| `ARM1_EP_GAP` | -0.2777R | -0.3825R | -0.1593R | -0.1048R | `DECAYS_AFTER_DAY10` |
| `ARM2_EP_BURST` | -0.2427R | -0.2215R | -0.1568R | +0.0212R | `SUSTAINED_PEAD_DRIFT` |
| `ARM3_DEP` | -0.1970R | -0.0090R | -0.1411R | +0.1880R | `SUSTAINED_PEAD_DRIFT` |

---

## 3. The APOLLO Case: Pre-Results Position Rule (Fable §1.5 / §6 #8)

Fable §1.5 & §6 #8 problem: For positions with `RESULTS_AHEAD <= 2` sessions, a pre-results decline into the event
is frequently an institutional shakeout or beta flush. A rigid stop before the binary event liquidates at the bottom,
while holding 100% through the binary print exposes capital to catastrophic gap risk.

We tested the 3 explicit candidate policies over all pre-results holdings in the backfilled window:

- **Sample Size:** 4368 eligible pre-results events with intimations 1..2 sessions ahead.
- **Policy A (`HOLD_ALL`):** Mean Net R = **+0.0231R**, Win Rate = 39.33%.
- **Policy B (`EXIT_BEFORE_ALL`, Phase D D11):** Mean Net R = **-0.0517R**, Win Rate = 22.6%, Delta vs Hold = **-0.0748R**.
- **Policy C (`SELECTIVE_HOLD_THROUGH` / APOLLO):** Mean Net R = **+0.0086R**, Win Rate = 39.15%, Delta vs Hold = **-0.0145R**, Delta vs Exit = **+0.0603R**.
- **Primary Verdict:** `HOLD_ALL_SUPERIOR`.

### Forensic Decomposition of Pre-Results Drop:

| Decline Forensics Label | N Events | Hold All Net R | Exit Before Net R | Selective APOLLO Net R | Selective Lift vs Hold |
|---|---|---|---|---|---|
| `BETA_FLUSH` | 4092 | +0.0277R | -0.0534R | **-0.0129R** | **-0.0405R** |
| `RETAIL_SHAKEOUT` | 122 | -0.0450R | -0.0122R | **-0.0286R** | **+0.0164R** |
| `DISTRIBUTION` | 54 | +0.0484R | -0.0278R | **-0.0147R** | **-0.0630R** |
| `MIXED` | 100 | -0.0928R | -0.0404R | **+0.9472R** | **+1.0399R** |

---

## 4. In-Family Smooth Momentum Ranker (EGE §M Rules 5 & 6)

Rankers trained and evaluated strictly *within* each catalyst arm separately (never pooled across opposing arms):
Score: `z(vol_surge) + z(dcr) + z(dvz) + z(ret_adr) + z(rs63) - z(fip63)` (Strictly NO raw `adr_pct` as positive ranker).

| Catalyst Arm | Total N | Q1 Top 25% Net R | Q4 Bottom 25% Net R | Q1 vs Q4 Spread | Q1 Lift Over Unranked | Ranker Verdict |
|---|---|---|---|---|---|---|
| `ARM1_EP_GAP` | 50 | **-0.7517R** | -0.2492R | **-0.5025R** | **-0.4739R** | `NO_RANKER_EDGE` |
| `ARM2_EP_BURST` | 114 | **-0.2868R** | -0.2126R | **-0.0742R** | **-0.0442R** | `NO_RANKER_EDGE` |
| `ARM3_DEP` | 287 | **-0.5019R** | -0.4593R | **-0.0426R** | **-0.0956R** | `NO_RANKER_EDGE` |

---

## Methodological Invariants (EGE §M Rules)

1. **Verified Non-NaN Window:** Tested strictly on the merged 43,520-event dataset (`ep_earnings_merged.jsonl`) with verified Dec 2025–Jun 2026 backfill.
2. **F&O Auction Masking:** For F&O symbols on/after `2026-08-03`, all `ls` values were masked to NaN, preserving clean closing prices.
3. **Structural Stops:** Tested 1.25, 1.5, and 1.8 ADR structural stops alongside trailing exits (X4/X5).
4. **PEAD Swing Horizons:** Explicitly evaluated 10-session vs 20-session post-reaction drift.
5. **In-Family Separation:** In-family ranker was fit and evaluated independently within each catalyst family, eliminating cross-setup distortion.

---

**Generated by:** `SatMaps/tools/testlab/study_catalyst_w5.py`  
**Date:** 2026-11-01 04:29:47  
