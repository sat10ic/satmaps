# 28-Oct candidate extraction (27-Oct close)

**As of:** 2026-10-27 close; next session: 2026-10-28. Artifacts and bhavcopy are frozen by SHA-256 in `candidate_extraction.json`. This is a source union for parent review, not a new ranking or trade recommendation. It contains 36 names because all explicit parent adds, engine rows, after-close results, event watches, and continuation cases are retained.

## Fresh engine trigger rows

All 12 dEP/U&R `TRIGGER_READY` rows are included. At 27-Oct close, only DRREDDY remains below its engine trigger. The other 11 are at the trigger at the saved close and must not be treated as fresh next-session entries without new confirmation. Values are current close → trigger / stop; signed distance uses the mean high-low range of the previous 20 daily bars.

| Symbol | Close | Trigger / stop | Distance to trigger (ADR20) | Engine status |
|---|---:|---:|---:|---|
| CPPLUS | 3968.20 | 3968.20 / 3752.88 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| DRREDDY | 1310.00 | 1323.75 / 1297.45 | 0.45 | below trigger at 27-Oct close; future level remains untriggered |
| JUBLPHARMA | 959.80 | 959.80 / 893.31 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| KARURVYSYA | 350.60 | 350.60 / 325.45 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| MARSONS | 124.74 | 124.74 / 115.97 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| MEESHO | 223.58 | 223.58 / 207.78 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| PTCIL | 24055.00 | 24055.00 / 23048.81 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| SMSPHARMA | 442.80 | 442.80 / 404.19 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| TARIL | 314.30 | 314.30 / 294.51 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| THELEELA | 593.25 | 593.25 / 560.68 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| WHIRLPOOL | 847.05 | 847.05 / 772.50 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |
| WSTCSTPAPR | 815.90 | 815.90 / 758.93 | 0.00 | at trigger at 27-Oct close; do not treat as a fresh next-session entry |

## Parent focus levels

Nearest prior highs are observed 20/63-session highs strictly above the saved close; these are reference levels, not targets. Above-engine-trigger levels are separately stored; a high above close but below a prospective engine trigger is not treated as supply. For symbols without an engine trigger, nearest-higher-high R is intentionally blank. EMA values use 10/21 span, `adjust=False`, over saved daily closes through 27-Oct.

| Symbol | Close | EMA10 / EMA21 | Nearest higher 20d / 63d high | Current 27-Oct engine row |
|---|---:|---:|---|---|
| DRREDDY | 1310.00 | 1255.72 / 1233.39 | 1319.00 (2026-10-26) / 1319.00 (2026-10-26) | dEP TRIGGER_READY 2d |
| GANDHAR | 314.90 | 298.63 / 291.66 | — / — | — |
| HINDPETRO | 354.00 | 344.06 / 344.79 | 357.40 (2026-09-30) / 354.90 (2026-09-11) | — |
| GICRE | 322.50 | 323.41 / 325.88 | 322.60 (2026-10-13) / 322.60 (2026-10-13) | — |
| LTTS | 4174.20 | 3833.90 / 3643.21 | — / — | — |
| ATHERENERG | 1674.00 | 1503.88 / 1491.22 | — / 1675.00 (2026-09-03) | dEP STALK 2d |

## Catalyst and early-watch groups

- **27-Oct after-close results:** GANDHAR 2026-10-27T18:20:21, LT 2026-10-27T17:13:09, AWL 2026-10-27T16:27:10, GRAVITA 2026-10-27T17:53:29, HOMEFIRST 2026-10-27T17:57:36.
- **28-Oct results/early event watches:** EMKAY, PVRINOX, UNITDSPR, HINDUNILVR, TVSMOTOR. The in-play event calendar records their meeting date where available; treat as event risk/watch, not an entry.
- **Explicit accumulation/early-compression adds:** GICRE, NATCOPHARM, BHARTIHEXA, SPECTRUM, HINDPETRO, CHOICEIN.
- **Continuation cases:** ACUTAAS, BBL, ONESOURCE, ATHERENERG, LTTS. Their results dates and current source signals are in each JSON row.
- **Next-session scheduled results also surfaced from in_play:** ADANIPORTS, ADANIENT, MEESHO, CHOLAFIN, VEDL, TVSMOTOR, plus other events in the JSON.

## Checks and limitations

- Exact 27-Oct bhavcopy row and chartforge close match for 36/36 candidates; 2,304 supporting daily bars are in `supporting_bars.csv`.
- Engine trigger/stop is present for 30 rows. Direct prior-20-range ADR and feature-derived ADR distance agree for all 30 trigger rows; nearest-supply R from point and percentage routes agrees for all 24 rows with a prior high above the engine trigger. Official R matched derived trigger-minus-stop on 13 rows; SMSPHARMA is the one mismatch, while setup plans without an official R remain unscored.
- Nearest prior high above an engine trigger is available for 24 rows; no trigger means no prospective entry and no supply-R is inferred.
- CPPLUS is EQ and has no IPO identity conflict in today_slice; MARSONS is EQ, not BE/BZ T2T, while its IPO flag is true and identity is null. These identity/source details remain visible in JSON.
- ASM/ESM/GSM source is as of 27-Oct. Current circuit status is unavailable: the only local circuits snapshot is dated 2026-10-05 and is labeled stale, not used as a current gate.
- No fetch, pipeline refresh, API call, notification, trade, UI, or production-data write was performed.
