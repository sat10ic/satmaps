# Phase D harness build record

Implementation is present. Acceptance is partial: Windows denied execution of
both owner-specified interpreter executables, so the synthetic suite has not run.
No real bhavcopy data was read or tested. No git commands were used.

## Deliverables and checks

1. Portfolio simulator: source-reviewed risk, heat, concurrency, cash, liquidity,
   daily-entry limits, mark accounting, deterministic ranking and restricted brake.
   Pass condition: synthetic portfolio tests execute successfully. **Unverified.**
2. Conditional grid: source-reviewed parent shrinkage, purged expanding folds,
   sealed four-month holdout, clustered inference, paired baseline, CVaR and BH
   in development, fold training, aggregate OOS and final confirmation families.
   Pass condition: synthetic statistical/holdout tests execute. **Unverified.**
3. Preregistration/proposals: exact source bytes and complete manifest are hashed;
   missing, tampered or changed preregistrations refuse grids. Proposals preserve
   exact cells and never write the live registry. Pass condition: synthetic
   tamper/proposal tests execute. **Unverified.**
4. Safety/scope: six Python files created under tools/testlab; market-data loader
   calls are forbidden by the suite's autouse fixture. This report and the local
   work ledger are also new files under tools/testlab. Production prerequisites
   were read only. The production preregistration directory remains absent.

## Public API

- `portfolio_sim.py`: `RBar`, `Signal`, `EntryContext`, `Limits` (including
  `from_config`), `simulate`, `performance`.
- `grid.py`: `PassBars`, `GridConfig`, `cell_keys`, `holdout_start`,
  `walk_forward_splits`, `bh_qvalues`, `shrink_means`, `bootstrap_ci`,
  `registration_record`, `run_grid`.
- `prereg.py`: `build_record`, `write_registration`, `require_registration`.
- `promote.py`: `propose_updates`, `write_proposal`.
- `test_testlab.py`: 21 synthetic pytest tests, no production run entry point.
- `conftest.py`: isolated imports and an autouse real-data loader prohibition.

## Use contract

Import modules through `tools.testlab`. Nothing loads prices or starts a run on
import. Construct a GridConfig with a frozen data window, explicit ordered cells,
and module-level axis functions. Call `registration_record(axes, config)`, then
`write_registration(record, experiment_id, directory=...)` **before** calling
`run_grid(rows, axes, config, prereg_path=...)`. Omit `directory` only in an
explicit future authorized experiment: its default is
`design/data/experiment_prereg/`, created by that explicit call only.

Use only supplied synthetic rows during development. The current default call
reads only date metadata for holdout rows. Set `final=True` only when the owner
has authorized the final confirmation battery. Output N/CI/q describe development
data; OOS/holdout evidence is reported separately. A final result may be passed
to `propose_updates`, then `write_proposal` with a new `*.PROPOSAL.json` path.

## Assumptions and deliberate choices

- Long-only, integer-share, unlevered book; supplied stop is fixed. Only the
  ledger's existing `time3`/`hold5` rules are supported. The ledger's stop-first,
  gap and corporate-action semantics remain authoritative. A void trade aborts
  the simulator rather than disappearing from its results.
- Risk and heat are percentages of fixed starting capital, not compounded marked
  equity. Default R is Rs 1,500. Limits permit stricter caps but cannot exceed
  owner capital/risk/heat/position/liquidity ceilings. The explicitly requested
  default of two new entries overrides config/risk.json's daily guardrail of 3.
- Lower rank wins, then symbol. Exact duplicate signal/date pairs are rejected.
  Entries occur at the close after existing positions resolve; same-symbol
  overlapping positions are skipped. The default brake is identity; supplied
  brake multipliers must be in [0,1] and receive entry-time fields plus closed
  history, never future bars.
- ADTV is supplied point-in-time rupee traded value. The liquidity cap sizes to
  10% of it. Cash sizing reserves ledger-estimated round-trip cost; marks and
  settlement reuse `snipe_ledger._exit`, and exits reuse `resolve_trade`.
- Paths contain successive observed sessions after entry. A complete calendar
  can be supplied; otherwise the union of supplied entry/path dates sets the
  simulation horizon. Missing interim marks carry forward. Incomplete paths
  remain open. Exposure is end-of-session marked gross/time exposure; drawdown
  is end-of-session liquidation-equivalent equity, including estimated costs.
- Equity R, drawdown R and window R use the initial risk unit, preserving
  portfolio sizing effects. Worst-20 returns None before 20 trades; zero P&L
  breaks a losing streak. Same-date exits follow entry/rank/symbol ordering.
- Grid rows are completed trade-level net R, with unique trade_id or symbol/date
  identity, resolution dates and optional paired net baseline R. Caller owns
  point-in-time feature provenance and cost-correct outcomes. Trades resolving
  beyond a fold boundary are purged; rows crossing the holdout cutoff are not
  used for development. Boundary dates are exclusive except the window end.
- The fixed holdout is four calendar months ending at the inclusive frozen
  window_end (month-end clamping), superseding section 10's older three months.
  Both halves use the development date midpoint; each must be positive.
- Axis hierarchy follows cell order. Pure module-level functions without
  closures/defaults are supported. Referenced globals must be immutable JSON
  constants and are bound into preregistration; mutable globals/imported runtime
  modules are refused. Source files for all axes and harness/resolver/hash
  implementation are included in the code hash. The data-window manifest is
  hashed; this is not a hash of all market-data bytes or an authorship signature.
- EB between-cell variance uses nonnegative method of moments on sibling
  means, subtracting mean sampling variance. Siblings share parent AND next
  axis. Singleton groups fully pool; single-date child noise uses parent
  individual variance divided by child N. Cluster-normal sampling variance is
  used elsewhere. Only positive shrunken estimates can be selected.
- CI is the existing ledger date-cluster bootstrap: 95%, minimum five trades
  and three dates, rounded to 0.001 R. P-values use one-sided date-cluster normal
  approximations, combining mean-R and paired-baseline tests conservatively by
  their maximum. Dates are assumed independent clusters; serial/HAC/block
  dependence is not modeled. BH assumes independence or positive dependence;
  arbitrary overlapping-hypothesis dependence is not guaranteed.
- ACT requires at least 100 development trades. Defaults are thin N=30, 60 train
  dates, 20 test dates, 2,000 bootstrap draws, seed 0 and FDR=10%. OOS/holdout each
  require at least thin N and additional positive CI/paired/FDR/tail evidence.
  Fold training selects from prior data only. Empty/unselected cells retain p=1
  in correction families. The returned attempted-test count includes each
  declared cell slot in every family, even empty ones; it is distinct from
  unique cells tried.
- CVaR is the mean of the worst ceil(5% * N) net outcomes. No numeric owner CVaR
  bar was provided; callers must preregister one. The default None blocks PROVEN.
  Missing paired baselines also block PROVEN. The synthetic grid tests use a
  declared -2 R floor; that is a fixture, not a recommended trading threshold.
- Registrations and proposals use exclusive creation. Experiment IDs use letters,
  digits, underscore or hyphen. Relative explicit source paths resolve from the
  caller's working directory. PROPOSAL JSON paths are caller-selected; the live
  registry filename and aliases are refused.

## Section 16 boundaries

All requested generic machinery is implemented in source, but runtime behavior
is unverified. Concrete section 16.1 classifiers/feature extraction and individual
T01-T44 runners are not implemented or executed. Section 10 feature IC/Newey-West,
ablation and special 2025-10-period studies are not implemented by this trade-R
harness. Callers supply point-in-time conditioning values.

Preregistration stays standalone, reusing only the production experiment ledger's
pure `h` helper: its load/save API targets a live file and has no isolated-path
parameter. Writing the live ledger would violate this task's ownership rule.
The live registry is feature-wide with no conditional-cell schema; proposals
therefore retain exact cells for future reviewed integration, without granting
global ACT or mutating production. No concrete axis or real hypothesis is marked
PROVEN by this build. No automatic live registry/ledger integration is included.

## Verification evidence

Requested command, with bytecode generation disabled in the launching environment:

```powershell
C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe tools/testlab -q -p no:cacheprovider --basetemp C:\Users\satta\AppData\Local\Temp\claude\C--Users-satta-Downloads-koreanguy\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\pyt_codex
```

Windows result on the final launch:

```text
Program 'pytest.exe' failed to run: Access is denied
CategoryInfo : ResourceUnavailable: (:) [], ApplicationFailedException
FullyQualifiedErrorId : NativeCommandFailed
```

21 test functions declared; 0 executed, 0 passed, 0 failed. These zero counts
describe a blocked launch, not a green suite. Syntax/import/runtime checks could
not execute. The separately requested Python executable also returned Access is
denied. No alternate interpreter or sandbox bypass was used.

Independent PowerShell arithmetic checks (not substitutes for Python unit tests):
equity [150000,153000,151500,148500,150000] has Rs 4500 / 2.941176470588% / 3 R
drawdown by both peak-scan and direct peak-minus-trough routes; a 20-share
100-to-110 trade with 10 risk/share nets Rs 194.70 by both rupee costs and
0.9735 R conversion. Independent source review found and prompted fixes for
holdout multiplicity, shrinkage eligibility, future-brake access, duplicate trades
and axis-global preregistration binding. These remain unverified by execution.

A launch diagnostic using Start-Process created an empty `python-version.txt`
in the prescribed scratchpad (outside tools/testlab). This was a scope mistake;
Remove-Item and apply_patch cleanup both returned Access is denied. It contains
zero bytes and no data. All implementation/report/ledger files are under
tools/testlab. No production ledger, registry, root TASKS.md or root work log was
modified, honoring the current task's stricter ownership constraint.

BH reference: https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html

## Attribution

Attribution-ID: attr-satmaps-phase-d-codex-20261026-001
Attribution-ID: attr-satmaps-phase-d-prereg-sol-20261026-002

The root host exposes generic GPT-6 identity but no exact model ID in its prompt,
model tools or inspected MODEL/CODEX environment fields; it is logged unknown.
The child executor was explicitly launched as gpt-6.1-sol by the host tool.
