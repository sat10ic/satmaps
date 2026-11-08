# Presence and catalyst priority audit

As of 2026-10-27; planned session 2026-10-28. Feature universe: 1536. Events-ahead rows: 241; full 3-session event join: 241; tomorrow events: 79; tomorrow with ≥1 exception flag: 53 (no top-N truncation). Current universe 1,536 vs §9.1 historical replay 1,533; retained current artifact as-is.

Flags per PRESENCE_ENGINE_SPEC §9.1, ten checks; ties use same rank tier. Metrics are feature JSON plus same-session footprint JSON. Events include exact meeting date and cached announcement intimation timestamp when matched.

Source check: `web/tools/features.py:532` (`stock_features`) defines the exported feature fields; generated `features.json` carries session, declared universe, and per-stock metrics. `web/tools/in_play.py:165` (`board_meetings`) creates the calendar event map and `:409` (`build`) adds `eventsAhead` after the canonical liquid-universe join. This audit joins all 1,536 actual feature rows to same-session footprint and all 241 `eventsAhead` rows; no top-N cap.

## User-requested names

| Symbol | Flags / 10 | Core4 count / keys | RS63 | Median turnover (Cr) | Meeting date / sessions ahead | Intimation known at | Official attachment | Flags met |
|---|---:|---|---:|---:|---|---|---|---|
| EMKAY | 6 | 4 / dvz_ge_2, tz_ge_1_5, volumeZ_ge_2, pocketPivot | 89.8 | 1.32 | 2026-10-28 / 1 | 2026-10-22T19:45:00 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_2399_WebXMLFile_20261022_195027863.xml | dvz_ge_2, tz_ge_1_5, dcr_ge_0_85, volumeZ_ge_2, pocketPivot, rs21_ge_90 |
| ONESOURCE | 6 | 4 / dvz_ge_2, tz_ge_1_5, volumeZ_ge_2, pocketPivot | 57.2 | None | — / — | date-only: — | — | dvz_ge_2, tz_ge_1_5, dcr_ge_0_85, volumeZ_ge_2, pocketPivot, returnAdr_ge_1_5 |
| APLAPOLLO | 7 | 4 / dvz_ge_2, tz_ge_1_5, volumeZ_ge_2, pocketPivot | 89.3 | None | — / — | date-only: — | — | dvz_ge_2, tz_ge_1_5, ls_ge_0_5, dcr_ge_0_85, volumeZ_ge_2, pocketPivot, returnAdr_ge_1_5 |
| TATACONSUM | 7 | 4 / dvz_ge_2, tz_ge_1_5, volumeZ_ge_2, pocketPivot | 47.0 | None | — / — | date-only: — | — | dvz_ge_2, tz_ge_1_5, ls_ge_0_5, dcr_ge_0_85, volumeZ_ge_2, pocketPivot, returnAdr_ge_1_5 |
| MAHABANK | 6 | 3 / dvz_ge_2, volumeZ_ge_2, pocketPivot | 66.6 | None | — / — | date-only: — | — | dvz_ge_2, ls_ge_0_5, dcr_ge_0_85, volumeZ_ge_2, pocketPivot, returnAdr_ge_1_5 |
| SONACOMS | 5 | 4 / dvz_ge_2, tz_ge_1_5, volumeZ_ge_2, pocketPivot | 88.6 | None | — / — | date-only: — | — | dvz_ge_2, tz_ge_1_5, volumeZ_ge_2, pocketPivot, returnAdr_ge_1_5 |
| TVSHLTD | 5 | 3 / dvz_ge_2, volumeZ_ge_2, pocketPivot | 15.5 | 6.62 | 2026-10-28 / 1 | 2026-10-16T20:22:23 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_6193_WebXMLFile_20261016_202652232.xml | dvz_ge_2, ls_ge_0_5, volumeZ_ge_2, pocketPivot, returnAdr_ge_1_5 |
| FORCEMOT | 4 | 1 / pocketPivot | 68.7 | 95.45 | 2026-10-28 / 1 | 2026-10-21T21:28:27 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_204_WebXMLFile_20261021_213352047.xml | ls_ge_0_5, dcr_ge_0_85, pocketPivot, returnAdr_ge_1_5 |
| ACMESOLAR | 3 | 1 / pocketPivot | 86.6 | 40.77 | 2026-10-28 / 1 | 2026-10-21T18:51:37 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_24030_WebXMLFile_20261021_190342902.xml | ls_ge_0_5, pocketPivot, returnAdr_ge_1_5 |
| GOKULAGRO | 3 | 1 / pocketPivot | 65.7 | 4.47 | 2026-10-28 / 1 | 2026-10-22T14:39:42 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_13560_WebXMLFile_20261022_144908326.xml | dcr_ge_0_85, pocketPivot, returnAdr_ge_1_5 |
| ZOTA | 3 | 1 / pocketPivot | 67.3 | 6.77 | 2026-10-28 / 1 | 2026-10-22T19:03:39 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_15030_WebXMLFile_20261022_190935673.xml | ls_ge_0_5, dcr_ge_0_85, pocketPivot |
| DRREDDY | 1 | 0 / — | 85.8 | None | — / — | date-only: — | — | rs21_ge_90 |
| GICRE | 1 | 0 / — | 45.3 | 20.59 | 2026-10-30 / 3 | 2026-10-23T22:03:12 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_15548_WebXMLFile_20261023_220310271.xml | nr7_or_inside |
| HINDUNILVR | 3 | 1 / volumeZ_ge_2 | 30.1 | 243.86 | 2026-10-28 / 1 | 2026-10-07T15:55:50 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_1232_WebXMLFile_20261007_160544817.xml | ls_ge_0_5, dcr_ge_0_85, volumeZ_ge_2 |
| UNITDSPR | 3 | 3 / dvz_ge_2, volumeZ_ge_2, pocketPivot | 35.1 | 113.93 | 2026-10-28 / 1 | 2026-10-12T17:37:17 | https://nsearchives.nseindia.com/corporate/xbrl/PRIOR_INTIMATION_1989_WebXMLFile_20261012_175508505.xml | dvz_ge_2, volumeZ_ge_2, pocketPivot |

Exception flags are an audit of unusual features, not a verified buying-presence or entry signal. The Core4 column is descriptive only (dvz, tz, volumeZ, pocketPivot); no added threshold/ranker. TVSHLTD RS63 is 15.5, weaker than HINDUNILVR (30.1) and UNITDSPR (35.1); its case rests on footprint/event attention, not RS leadership.

## Results tomorrow + exception flags (full intersection)

| Symbol | Flags | Rank tier | Meeting | Sessions ahead | Med turnover Cr | Intimation timestamp |
|---|---:|---:|---|---:|---:|---|
| EMKAY | 6 | 3 | 2026-10-28 | 1 | 1.32 | 2026-10-22T19:45:00 |
| TVSHLTD | 5 | 4 | 2026-10-28 | 1 | 6.62 | 2026-10-16T20:22:23 |
| FORCEMOT | 4 | 5 | 2026-10-28 | 1 | 95.45 | 2026-10-21T21:28:27 |
| ACMESOLAR | 3 | 6 | 2026-10-28 | 1 | 40.77 | 2026-10-21T18:51:37 |
| GOKULAGRO | 3 | 6 | 2026-10-28 | 1 | 4.47 | 2026-10-22T14:39:42 |
| HINDUNILVR | 3 | 6 | 2026-10-28 | 1 | 243.86 | 2026-10-07T15:55:50 |
| UNITDSPR | 3 | 6 | 2026-10-28 | 1 | 113.93 | 2026-10-12T17:37:17 |
| ZOTA | 3 | 6 | 2026-10-28 | 1 | 6.77 | 2026-10-22T19:03:39 |
| AARTIPHARM | 2 | 7 | 2026-10-28 | 1 | 51.24 | 2026-10-09T16:36:10 |
| CONTROLPR | 2 | 7 | 2026-10-28 | 1 | 1.05 | 2026-10-21T18:54:27 |
| GATEWAY | 2 | 7 | 2026-10-28 | 1 | 3.94 | 2026-10-21T17:11:09 |
| GMRAIRPORT | 2 | 7 | 2026-10-28 | 1 | 116.54 | 2026-10-25T19:39:08 |
| JSWENERGY | 2 | 7 | 2026-10-28 | 1 | 80.13 | 2026-10-22T12:46:09 |
| KOTYARK | 2 | 7 | 2026-10-28 | 1 | 1.01 | 2026-10-24T18:01:54 |
| MANAKCOAT | 2 | 7 | 2026-10-28 | 1 | 2.69 | date-only: 2026-10-17 |
| PVRINOX | 2 | 7 | 2026-10-28 | 1 | 78.36 | 2026-10-21T17:24:17 |
| ZENSARTECH | 2 | 7 | 2026-10-28 | 1 | 78.39 | 2026-10-07T16:13:02 |
| 20MICRONS | 1 | 8 | 2026-10-28 | 1 | 1.52 | 2026-10-22T14:48:43 |
| ADANIPORTS | 1 | 8 | 2026-10-28 | 1 | 385.17 | 2026-10-05T20:41:26 |
| ADROITIND | 1 | 8 | 2026-10-28 | 1 | 10.76 | 2026-10-21T16:36:02 |
| AEROFLEX | 1 | 8 | 2026-10-28 | 1 | 87.12 | 2026-10-19T18:56:54 |
| APCOTEXIND | 1 | 8 | 2026-10-28 | 1 | 3.74 | 2026-10-21T15:14:18 |
| ARVIND | 1 | 8 | 2026-10-28 | 1 | 22.21 | 2026-10-19T16:27:48 |
| BAJAJELEC | 1 | 8 | 2026-10-28 | 1 | 3.43 | 2026-10-07T14:58:34 |
| BSOFT | 1 | 8 | 2026-10-28 | 1 | 46.89 | 2026-10-20T16:58:46 |
| CARTRADE | 1 | 8 | 2026-10-28 | 1 | 84.12 | 2026-10-22T18:10:13 |
| CHOLAFIN | 1 | 8 | 2026-10-28 | 1 | 255.86 | 2026-10-08T22:13:57 |
| CNL | 1 | 8 | 2026-10-28 | 1 | 1.28 | 2026-10-24T08:08:56 |
| CUB | 1 | 8 | 2026-10-28 | 1 | 37.27 | 2026-10-09T16:43:13 |
| GOODLUCK | 1 | 8 | 2026-10-28 | 1 | 24.71 | 2026-10-22T16:58:11 |
| HEXT | 1 | 8 | 2026-10-28 | 1 | 16.16 | 2026-10-19T17:31:53 |
| IIFLCAPS | 1 | 8 | 2026-10-28 | 1 | 14.93 | 2026-10-23T16:33:05 |
| INFOBEAN | 1 | 8 | 2026-10-28 | 1 | 3.53 | 2026-10-15T16:27:06 |
| KISSHT | 1 | 8 | 2026-10-28 | 1 | 30.18 | 2026-10-24T14:05:35 |
| KPITTECH | 1 | 8 | 2026-10-28 | 1 | 83.78 | 2026-10-15T16:43:38 |
| KSCL | 1 | 8 | 2026-10-28 | 1 | 9.05 | 2026-10-17T12:21:27 |
| KSL | 1 | 8 | 2026-10-28 | 1 | 6.77 | 2026-10-21T15:19:01 |
| KTKBANK | 1 | 8 | 2026-10-28 | 1 | 51.57 | 2026-10-16T19:24:31 |
| NAUKRI | 1 | 8 | 2026-10-28 | 1 | 166.5 | 2026-10-17T11:02:18 |
| PNBHOUSING | 1 | 8 | 2026-10-28 | 1 | 79.64 | 2026-10-16T18:04:07 |
| PNCINFRA | 1 | 8 | 2026-10-28 | 1 | 12.93 | 2026-10-17T17:54:59 |
| RAYMONDLSL | 1 | 8 | 2026-10-28 | 1 | 12.56 | 2026-10-21T15:49:27 |
| RRKABEL | 1 | 8 | 2026-10-28 | 1 | 77.27 | 2026-10-23T10:25:52 |
| SASKEN | 1 | 8 | 2026-10-28 | 1 | 5.67 | 2026-10-21T18:10:07 |
| SHILCTECH | 1 | 8 | 2026-10-28 | 1 | 5.26 | 2026-10-21T17:30:34 |
| SUDEEPPHRM | 1 | 8 | 2026-10-28 | 1 | 22.15 | 2026-10-21T11:35:07 |
| SUNDRMFAST | 1 | 8 | 2026-10-28 | 1 | 8.85 | 2026-10-21T19:54:00 |
| TVSMOTOR | 1 | 8 | 2026-10-28 | 1 | 247.04 | 2026-10-16T19:15:07 |
| UNITEDPOLY | 1 | 8 | 2026-10-28 | 1 | 2.16 | 2026-10-24T14:45:48 |
| VAIBHAVGBL | 1 | 8 | 2026-10-28 | 1 | 4.69 | 2026-10-14T13:07:34 |
| VAML | 1 | 8 | 2026-10-28 | 1 | 245.84 | 2026-10-22T16:35:43 |
| VSTIND | 1 | 8 | 2026-10-28 | 1 | 1.86 | 2026-10-19T12:33:20 |
| YASHO | 1 | 8 | 2026-10-28 | 1 | 12.28 | 2026-10-21T10:50:24 |

## Limits

- Current `features.json` declares 1,536 (actual stock rows 1,536); §9.1 historical comparison says 1,533. This audit does not force-match or omit the three-name difference. The 1,536 rows sort by dense flag-count tier, with ties retained.
- Feature universe rule is the published source rule: 20-day median turnover ≥ ₹1 Cr, not ETF/fund-like, bar on session; it is not full exchange universe.
- `features.json` does not store median turnover; event rows provide it only for symbols in `in_play.eventsAhead`. Requested-focus names without matching event row show missing medTurnCr rather than inferred liquidity.
- Intimation exact timestamps are matched only to cached `BOARD_MEETING` announcements with matching symbol and meeting date and results purpose; unmatched cases retain date-only in_play.intimated.
- No refresh, network/API calls, or production writes. All values provisional / untested per source artifacts.
