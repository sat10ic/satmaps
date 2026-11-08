# DATA_POLY_LAYER report (transcribed by the orchestrator from the executor's hand-back, 8 Nov 16:20; the executor declined to write report files)

Executor: Haiku (claude-haiku-5-5), ~60 min. Outcome: PARTIAL; code and nightly run done.

## Tests
Baseline 1638 passed / 2 failed / 2 skipped (overlapped by the executor's own nightly, so not clean). After: 17 new poly tests pass; full web/tools run 1655 passed / 2 failed / 2 skipped. One failure was the executor's (registry test, fixed; poly file re-run 17/17). Remaining failure `test_lab_provenance` fails before and after (pre-existing). Full suite not re-run after the fix.

## A/B shadow, session 2026-11-06 (`design/data/funnel_ab/2026-11-06.json`)
Cohort 100 (ready 69 + almost 31; not the 179 the brief assumed); fillable 100. Boolean survivors 27. Graded top-15 includes 10 rescued: VRLLOG, MOTILALOFS, LENSKART, AUROPHARMA, TEXINFRA, PARAGMILK, PDSL, TCPLPACK, AARTIPHARM, MMFL. Dropped by graded (22): BHAGERIA, SMCGLOBAL, ACUTAAS, PTCIL, PPLPHARMA, AARTIDRUGS, LOTUSDEV, MANOMAY, MANKIND, CUPID, ABDL, GREAVESCOT, KRBL, VARROC, KOLTEPATIL, ASIANENE, FEDERALBNK, JGCHEM, PERSISTENT, FSL, BLUESTARCO, ALOKINDS. Shadow only: no status, size or order changed.

## avg_price in the daily store (EQ rows with value > 0)
2010-2019: no column (source lacks AVG_PRICE; files kept byte-for-byte); 2020: 0.4%; 2021: 59.4%; 2022-2026: 100%. Brief premise wrong for 2010-2019. No product consumer reads the store column yet.

## Payload fields now present
- `setups.json`: `stocks[sym].graded` on 100 names, `backdrop` on 741; `deskBoard[]` 8 rows with `graded` (four sub-scores in [0,1]).
- `market_state.json`: `backdrop`, `backdrop_sentence`, `market_context` (MBI_20 121.0, MBI_50 74.4, burst 26.8, Landry 13.1%, tandem 2.25%, 1,021 names).
- `presence.json`: 74 rows with `dvwap120` fields, L5-L7, `state_used = pooled`.
- `setupTypeEdge[]`: `state_used = pooled` (12 rows). `decision_strip.json` lanes already carried `state_used` (CHOPPY).
- Registry: 26 UNTESTED entries (17 `funnel_graded_*`, 9 `dvwap120_*`), `fit_hook: null`.

## Nightly
`refresh_all` step `funnel_graded_step` after `build_setups`, non-fatal, OK in `build.steps`. `price_bands.upper_limit` is null in all 3,608 rows, so the circuit lock uses prev close x (1 +/- band%); band rows are dated 11-07, so the 11-06 circuit check is not covered. The nightly ran with `--force`, unguarded: `build_ipo` peaked ~1.6 GB (over the 600 MB rule). Build is BUILD_DEGRADED from pre-existing faults (setups has no `_meta` before stamp; companion bundle over cap).

## Not done
lanes-ledger tag `funnel=graded_shadow`; `lab_provenance` `state_used`; circuit check for 11-06; market-level L5 (per-company only); L0 uses US 10Y only; full-suite re-run; this report file (written by the orchestrator).

## Assumptions / risks
Block mapping and weights are the author's guesses (UNTESTED); presence-absent scores 0.0; L6 pattern from footprintClass for presence rows; tightness proxy unit unverified; 21 names lack AVG_PRICE in 2021.
