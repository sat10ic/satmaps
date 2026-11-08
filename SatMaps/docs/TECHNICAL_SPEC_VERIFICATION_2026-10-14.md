# SatMaps technical specification verification receipt

Specification initiated 2026-10-14; client date advanced to 2026-10-15 during the task. Artifact names retain the initiating date. This receipt concerns documentation and source inspection, not a fresh market-data build.

Attribution-ID: attr-satmaps-technical-spec-20261014-001

## Delivered artifacts

- `TECHNICAL_SPECIFICATION_2026-10-14.md`: implementation narrative, formulas, gates, state transitions, screen contracts and limitations.
- `TECHNICAL_SPEC_ALGORITHM_REFERENCE_2026-10-14.md`: source catalog plus exact line-numbered Python algorithm excerpts, including current selection, detectors and retained legacy engines.
- `TECHNICAL_SPEC_SOURCE_REGISTRY_2026-10-14.json`: source SHA256, rule assignment source text, function spans, published JSON hashes, source metadata, sessions and populations.
- `spec_support_2026-10-14.py`: static companion generation and link/data checks. It reads source bytes/AST and JSON; it does not import or execute any producer or provider integration.

## Checks performed

1. Inspected the implementation via CodeGraph and codebase-memory, then used targeted direct reads when an index was insufficient or reported pending sync. Main React routing and producer calls establish the old/new boundary.
2. Static registry generation inspected 75 source files and emitted 4,067 lines of algorithm-reference content in its initial generation. Its generated output reports no broken main-document source links.
3. Current core local JSON sessions are aligned at **2026-10-09**. This is the inspected publication session, not today's verified market freshness. `freshness.json` reports expected 2026-10-09, status OK and build timestamp 2026-10-11. It cannot establish that later sessions were refreshed.
4. Independently counted selection states in `setups.json`: READY 1, WATCH 9, REJECTED 941, UNKNOWN 46, total 997. Structured advisor output is Pending. Example Today windows contain only legacyMedian/median/n/up, with no tw/lead.
5. Ran `python -m pytest web/tools/test_focus_rank.py web/tools/test_advisor_analysis.py -q -p no:cacheprovider` from SatMaps. Result: **28 passed in 0.93s**. After tests passed, pytest emitted an ignored atexit cleanup `PermissionError: [WinError 5] Access is denied` for the existing temporary `pytest-current` path. Assertions passed; this is not reported as a warning-free test run.
6. Independently recalculated efficiency from the last61 closes in each published Edge series, tight-run suffix from its ADR, and ADRMAX from its stored green-range distribution/top-k. These match the selection diagnostics:

| Example | Signed efficiency | Tight closes | ADRMAX | Shared selection |
|---|---:|---:|---:|---|
| PETRONET | 0.06880252100840345 | 2 | 4.41% | REJECTED |
| SYRMA | 0.16107279693486581 | 2 | 8.17% | REJECTED |

The second route validates calculations against separately published series/distributions. It does not independently re-ingest raw NSE files or prove the stored corporate-action adjustments.

## Limits

No product code, live market data, broker state or deterministic thresholds changed. No full refresh/build, Dhan/Fyers request, Pi/model request, order, broad UI/browser test, full historical backtest or empirical profitability validation ran. Current React prototype surfaces retain declared frozen stores. Source/hash/link checks establish documentation fidelity and tested helper behavior, not complete runtime correctness. The earlier detailed-theme export was not completed by Luna: its agent turn failed on usage limits; this specification does not silently mark that earlier request complete.
