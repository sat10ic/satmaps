# Source-data quality receipt

This audit supports the retrospective study in REPORT.md. Canonical source is the local NSE full bhavcopy store, not the alternative Chartforge parquet files.

| Month | Raw files profiled | Distinct DATE1 sessions | First | Last | Raw EQ rows before file-date deduplication |
|---|---:|---:|---|---|---:|
| Jun | 22 | 21 | 2026-06-01 | 2026-06-30 | 53442 |
| Jul | 23 | 23 | 2026-07-01 | 2026-07-31 | 54960 |
| Aug | 21 | 21 | 2026-08-03 | 2026-08-31 | 53301 |
| Sep | 22 | 21 | 2026-09-01 | 2026-09-30 | 58348 |
| Oct | 20 | 17 | 2026-10-01 | 2026-10-27 | 53742 |

Duplicate dates exist under different filenames. The study uses bhav_store.sessions to key by internal DATE1 and choose one source per session; the independent verifier confirms unique stock-date rows. The June warm-up profile and the July–October study window are distinct.

Historical BOARD_MEETING announcements exist for July, August, September and October. Meeting date and announcement timestamp are separate fields. The dedicated EARNINGS_TIMING_AUDIT.md documents suspicious cases; source dates are not inferred from subsequent price moves or result outcomes. Merged earnings records contain future/live-price fields; the study does not consume those fields.

The final study quality_summary.json is authoritative for historical eligibility, feed exclusions, entry status and per-horizon maturity. DATA_AUDIT.json retains the broader raw inventory, including public board rows and hashes. SOURCE_VERSIONS.json captures the canonical formula sources. Raw inputs and all calculation outputs remain available locally.

Limits: no separate audited corporate-action ledger, no historical intraday VWAP paths, current ETF reference classifications, and retrospective announcement-version reconstruction. Report conclusions are limited accordingly.
