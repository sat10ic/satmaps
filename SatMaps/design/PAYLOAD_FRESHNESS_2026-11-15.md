# Payload freshness — 15 Nov 2026

Attribution-ID: attr-satmaps-cloud-payload-freshness-20261115-075 · machine copy: `design/data/payload_freshness.json`

**Answer.** Of 69 payloads in `web/public/data`, 12 are already rebuilt in the cloud every evening (A), 7 can now be rebuilt here from the daily price files (B, parity-checked, fresh copies for 13 Nov waiting in the scratch folder), 6 need a feed only the local nightly refreshes (C), 37 need the local store (D), 7 are static or frozen. The masthead says 8 Nov because mood, movers, plans and MARKET all come from C/D payloads.

## How each date was found
Dates come from inside each file (field in the table). Screens: the clean face of each of the 13 screens (its `*Clean.tsx`, same-folder imports, and their direct `lib/`/`components/` imports). Builders and inputs: the file reads and imports of each builder, followed through `cluster_radar`, `w4c_common`, `regime`, `weights`.

## What was built (Part 2)
One runner, `web/tools/cloud_build.py`, runs the **unedited** nightly builders with three stand-ins for files this snapshot lacks, and refuses to write into `web/public/data`:
1. **ETF list** (`NSE_ETF_list.csv` is outside the snapshot): `design/data/etf_symbols_derived.csv`, 350 fund units = the 336 symbols of the 8 Nov bhavcopy that the 8 Nov `today_slice.json` leaves out, plus 14 SBI/ABSL/Beta units that traded under those names until 29 Oct. With 336 only, excess returns were off by 0.1 point on every stock; with these 350 the 8 Nov files rebuild exactly. A fund-named symbol first seen after 8 Nov is added at run time (13 Nov: POWERIETF).
2. **Share counts** (`weights.shares()` reads a Tradetm CSV and the chartforge parquet): `design/data/shares_derived.json`, 8 Nov `marketCapCr` ÷ 8 Nov close, 1,421 names.
3. **Wide price store**: a private one under `$BHAV/_wide`, so `tools/.bhav_wide` is not touched.

`cloud_build_cluster_radar.py` does the same for the radar (its CLI has no output path). `cloud_build_fresh.py` runs all seven, stamps the nightly's `_meta` shape and names stale parts in `_meta.inputs_stale`. Run for 13 Nov: 2 min.

| Payload | 8 Nov parity (leaf by leaf, exact) | Fresh 13 Nov copy |
|---|---|---|
| member_history | 100% | yes |
| rs_quality | 100% | yes |
| kalman | 100% | yes; results re-inits read `results_backfill.jsonl`, last 3 Jul (stale on the local machine too) |
| footprint/ | 100% (1,523 files) | yes; results-event AVWAP rail reads filings to 7 Nov |
| features | 99.98% (cap within 0.1 Cr, float velocity within 0.0002) | yes |
| cluster_radar | 99.85% (lenses, clusters, history 100%; track history seeded from the 8 Nov file) | yes: 85 sub-industries, 48 industries, 11 themes ranked (8 Nov ranked none) |
| alerts | 99.99% (`updated` only) | yes |

Tests: `web/tools/test_cloud_build.py` (7 tests; the three parity tests need BHAV): 7/7 pass. Fresh copies: `/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/fresh_payloads/`. Not swapped in: that waits for the audit.

**Tried, not shipped:** `in_play.json` rebuilds 8 Nov at 99.8%, but its event tags read deals, insider, F&O and announcements; on 13 Nov they would be blank for 9–13 Nov, so it stays C. No screen reads it directly.

## Why the rest stays stale
- **Mood and breadth (masthead strip, MARKET, TONIGHT card 1): C.** `market_state.py` routes on the Nifty 500 close and low from `feeds/index_history.jsonl` (last 8 Nov); the daily stock file holds no index. VIX and FII cash feeds also end 8 Nov. `mood_calendar` and `decision_strip` follow it. Breadth alone would put a 13 Nov date over an 8 Nov mood: not done.
- **Movers, groups, plans (TODAY, MAP, MARKET, FLOW, SETUPS, IPO, EP): D.** `today_slice.json` comes from the monorepo theme matrix; `edge`, `leaders`, `monitor`, `ep`, `ipo`, `setups` read the chartforge parquet; `pyarrow` and the store are absent.
- **Big buyers, structure, theme tells: C.** They need deals, insider, F&O OI and shareholding feeds (last 6–8 Nov).
- **Decisions, teachers, ledgers, conviction: D** through `setups.json` and the local ledgers.

## Honest dating (Part 3, proposal; nothing built in `web/src`)
Each card reads its own payload's date: `_meta.as_of` where stamped, else `session` / `meta.session` / `_meta.session` / `asof` (the table's field). Mixed payloads add `_meta.inputs_stale: [{id, as_of, part}]` (as the fresh copies do) and the card prints the older date beside that part. Proposed `web/public/data/data_dates.json`, written by the nightly and by `cloud_sync.py`:
`{prices: <newest bhav session>, nightly: freshness.expected, index: index_history last, filings: {results, announcements, deals, insider, fo_oi}, studies: max(findings._meta.sessions), files: {<payload>: as_of}}`. Masthead: "prices 13 Nov · nightly 8 Nov · filings 7 Nov · studies 14 Nov".

## The 13 screens after Part 2 (fresh = A/B, stale = C/D)
- **DESK**: stalk, follow-up, paper ledgers, asym, explosion, combo, findings, candles fresh; breadth strip (`market_state`), teachers, conviction, edge book stale.
- **TONIGHT**: findings and the Kalman read fresh; mood, lanes, decisions, watch list stale.
- **HOLDINGS**: candles, footprint, Kalman fresh; positions copilot (owner-local), plans stale.
- **COMMAND**: candles, footprint, Kalman, findings fresh; presence list, decisions, coaches stale.
- **RADAR**: group ranking, alerts, constellation fresh (the biggest gain); theme tells, presence, archetypes stale.
- **LAB**: findings fresh; lane ledgers, snipe summary, edge book stale.
- **TODAY**: nothing fresh; all three payloads are C/D.
- **MARKET**: candles and Kalman fresh; mood, breadth, monitor stale.
- **MAP**: Kalman only; groups and moves (`today_slice`, `edge`, `monitor`) stale.
- **IPO**, **EP**: findings, candles, footprint, Kalman fresh; the IPO/EP tables stale.
- **FLOW**: candles, footprint, findings fresh; setups list stale.
- **SETUPS**: feature and RS chips fresh, but beside an 8 Nov setups list; per-card dates are needed before the swap, or a 13 Nov chip sits on an 8 Nov plan.

## Lines for `cloud_sync.py` (done by the audit, 15 Nov: step 13, output `web/public/data_fresh/`, git-ignored; text below is the builder's proposal)
Docstring: `12. cloud_build_fresh.py   member_history, rs_quality, features, kalman, footprint/, cluster_radar + alerts from the daily files (unedited builders; derived ETF list and share counts)`. Steps: after `"build_combo_pool.py"`, run `[sys.executable, os.path.join(H, "cloud_build_fresh.py"), "--out-dir", <scratch>/fresh_payloads]`; after the audit, copy those outputs over `web/public/data`.

## Not verified
Screens were not rendered on the fresh copies (they are not swapped in). The 14 extra ETF names are inferred from the parity result, not from NSE's list. `cluster_radar` emergent-track ids on 13 Nov start from the 8 Nov file, so 9–12 Nov tracks are rebuilt, not carried.

## Audit (15 Nov 2026, Attribution-ID: attr-satmaps-cloud-payload-freshness-audit-20261115-080)
Independent re-run with the auditor's own leaf differ (paths normalised over symbols and dates; every differing leaf listed by class).

**8 Nov parity, auditor vs builder** (rebuilt by `cloud_build_fresh.py --session 2026-11-08` into a scratch folder): member_history, rs_quality, kalman, footprint/ (1,523 files): every data leaf equal (only `_meta`/`_cloud`/`generated` differ) = builder's 100%. features: 13 `floatVelocity` (max 0.0002) + 1 `marketCapCr` (0.1 Cr) = builder's 99.98%. cluster_radar 99.84% = builder's 99.85%: lenses, micro/emergent clusters, `history`, `rrg` equal; the only data diff is `emergentTrackHistory` 23 Jul–14 Aug (track ids born on different days, because the seed snapshot the run asks for, 22 Jul, is older than the 8 Nov file's first history day: fresh ids until those tracks die out) plus `meta.dataQuality.etfsInList` 351 vs 350 (the run-time fund name POWERIETF). alerts: only `updated`. footprint `_index.staleRemoved` 9 vs 0: the checked-in folder still holds 9 stale symbol files and `BBOX.json.tmp`. **Screen effect:** none of these leaves is read by a screen (`web/src` reads no `emergentTrackHistory`, `etfsInList`, `marketCapCr` or `floatVelocity`); a swap would drop the 9 stale footprint files, which is correct.

**Out of sample: 27 Oct 2026 snapshot** (`design/missed_signals_2026-10-28/before/public_data/`, the only other dated copy of these payloads in the repo; rebuilt with `--session 2026-10-27`):
- rs_quality: all 1,536 names; `rs63`, `rs21`, `rs5`, `rs63L10`, `rsFpExcess`, `stretchPct`, `betaUp` equal for every name (the universe and the market median, i.e. the derived ETF list, hold on a session it was not tuned on). Only `rsFp`/`rsFpEarned`/`rsFpDays` and 10 states differ: the RS_fp definition gained HEAVY_DELIVERY_UP days after 27 Oct (the two `meta.definition` texts say so). Strong.
- features caps: 1,401 names with a cap in both: all within 0.3 Cr (max 0.07%, the 0.1-Cr rounding of the 8 Nov cap), so the derived counts equal the local ones across sessions. 37 names (not liquid on 8 Nov) print UNAVAILABLE instead of a cap: honest, not wrong. Strong for the counts; it cannot test the local source itself (see the split finding).
- cluster_radar with the 27 Oct `today_slice` as taxonomy: universe 2,662 symbols both; every group's members and leaders equal (87/48/11 groups); every metric equal except `lateStrength` (closing-auction fix RB_AUCTION_FIX after 27 Oct) and acc/dist breadth in one group, so scores/ranks move only through that code change. Strong for the ETF list and weights.
- features `ivol20`/`ddr20Excess` differ on 27 Oct by up to 0.03/0.014 on every name while matching exactly on 8 Nov over the same October days; the cloud's W3 index is end-date independent (Sep–27 Oct identical when built to 27 Oct or to 8 Nov), so the local 27 Oct run used a different index or code (features.py gained `auctionClose`/`stretchEma10Adr` after it). Not attributable to the stand-ins; unproven either way.
- Not testable out of sample: kalman, footprint (no older dated copy). member_history: the fresh 13 Nov file's rows for 16 Oct–8 Nov equal the checked-in 8 Nov file's for all 2,598 members (83,136 values; a consistency check, it uses no stand-in).

**Split/bonus finding (fixed in the fresh build).** The daily file's PREV_CLOSE is not adjusted, so a split shows as an open/prev-close ratio that `weights.ca_match` snaps. After the share snapshot the local `weights.shares()` uses (Tradetm caps of **18 Sep 2026**, `weights.MCAP_DATE`), 10 names with a derived count had one: TAALTECH 22 Sep (0.2), BLSE 6 Oct (0.5), BUILDPRO 8 Oct (0.2), MOLDTKPAC 9 Oct (0.5), BANSALWIRE 16 Oct (0.2), JSWDULUX 22 Oct (0.1), CONCORDBIO 4 Nov (0.5), GNRL 5 Nov (0.1), KMEW 6 Nov (0.2), and **PASHUPATI 13 Nov (0.4) — the only one between 8 and 13 Nov** (13 Nov cap would print 561.7 Cr for 1,561.7). The first nine are already wrong in the checked-in 8 Nov `features.json` (e.g. CONCORDBIO 14,067 Cr on 27 Oct, 6,262 on 8 Nov; GNRL 1,151 → 146): a local bug the derived counts reproduce. `cloud_build_fresh.py` now nulls `marketCapCr`/`floatVelocity` (basis UNAVAILABLE, the builder's own no-shares path) for every such name and lists them in `_meta.inputs_stale` (`cloud_build.corporate_actions`, open-ratio rule; a crash without an open gap, e.g. POLICYBZR 24 Sep, is not flagged; reverse splits are not caught). The radar's cap weights for those names stay as locally (wrong by the split ratio). No screen reads cap or float velocity today. Local fix asked in TASKS.md.

**Unedited builders.** `git diff` is empty for every builder and helper they import (member_history, rs_quality, features, kalman, footprint_build, footprint, cluster_radar, bhav_store, regime, weights, w4c_common, adr, snipes, special_sessions, auction). `cloud_build.py` replaces module attributes only: `bhav_store.WIDE_DIR`/`_H` (store location), `regime.ETF_CSV` and `cluster_radar.load_etfs` (the list), `weights.shares` (the counts), `regime.SINCE_DEFAULT` (= first bhav file, 2024-12-11, instead of 2015: no older data here; 8 Nov exact parity says it changes none of these outputs). No formula is replaced.

**Fresh 13 Nov outputs (auditor's rebuild = builder's scratch copies leaf for leaf, apart from the 10 withheld caps).** Schema vs the checked-in files: no key lost or retyped in any file except null-vs-number on data-dependent leaves; additions are `_meta.cloud`, `_meta.inputs_stale[]` (member_history, features, kalman), `_cloud` (rs_quality, footprint `_index`, and now cluster_radar and alerts). The 8 Nov radar ranked no group (Muhurat session), so its groups carry `detectedToday`/`note` and no `rrg`; 13 Nov has `rrg`, `origin`, ranks: the same keys as the 27 Oct radar plus RB_AUCTION_FIX's `lateStrengthN`/`auctionCloseK`; footprint `latestClassCounts` is empty on 8 Nov for the same reason. Dates: member_history/features/kalman `_meta.as_of` 2026-11-13, rs_quality and cluster_radar `meta.session`, alerts `latestSession`, footprint `_index.session`: all 13 Nov. `inputs_stale`: kalman `results_backfill` 2026-07-03 (max `published_at` and `filing_day` both 3 Jul: true), footprint `ep_earnings_merged` 2026-11-07 (true); radar and alerts had none, now `_cloud.inputs_stale` names the seed (8 Nov file, snapshot 28 Jul; 9–13 Nov tracked by the cloud run) and the 8 Nov taxonomy. Recomputed by hand from the daily files for RELIANCE, HDFCBANK, TCS, INFY, TATASTEEL, 20MICRONS, DIXON, IRFC, SUZLON, KAYNES: `ret63`, `adrPct` (edge_v1, both files), `nr4`, `nr7`, `insideDay`, `consecDown`, `rsi2`, `marketCapCr` equal on all ten; `volumeZ` within 0.9% (population vs sample deviation); `rs63` 0.9–1.0 points below the auditor's unadjusted ranking on all ten (the auditor's ranking did not adjust splits, so about 20 split names sit at its bottom: a near-constant offset on all ten).

**Inventory sample (12 rows):** asym_board, findings, poly_read (A: cloud_sync steps), member_history, kalman (B), market_state, structure, presence (C), edge, barfi_15m, event_guard (D), rts_events (frozen): class and date confirmed from the builder's reads and the file; the date of every one of the 69 rows with a single date field matches the file. market_state is C as stated: `PATH_INDEX = feeds/index_history.jsonl` (NIFTY 500 close/low), last row 2026-11-08. One row corrected: paper_ledger_wave reads only the daily file and has been cloud_sync step 8 since 15 Nov.

**`tools/.bhav_wide`** ends 8 Nov (key 2026-07-11). No cloud_sync step reads it: every panel loader (`stalk_core.load_panel`, `chain_fix_rerun.load_panel_chainfix`, `sync_bhav_followup`) reads the CSV rows through `bhav_store.rows`, and `bhav_store.load_wide` appends missing sessions on its next call. The fresh step uses the private store. `design/data/.etf_symbols_runtime.csv` does not exist; the runner writes that file under `$BHAV/_wide`, outside the repo, so nothing to ignore.

**Tests:** `BHAV=... python web/tools/test_cloud_build.py` 9/9 (+2: split detection, cap withholding; the refusal test now also passes the `data_fresh` sibling, which the old prefix check refused); `test_poly_core.py` 52 checks, `test_combo_core.py` 82 checks pass.

## Table
| File | Data date (field) | Clean screens reading it | Builder | Inputs | Class | Note / 8 Nov parity |
|---|---|---|---|---|---|---|
| `asym_board.json` | 2026-11-13 (`_meta.session`) | desk | `web/tools/build_asym_board.py` | bhavcopy + design/data/asym_map.json | A |  |
| `bars/` | 2026-11-13 (`per file asof`) | command, desk, ep, flow, holdings, market, setups | `web/tools/sync_bhav_followup.py` | bhavcopy | A |  |
| `combo_pool.json` | 2026-11-13 (`_meta.session`) | desk | `web/tools/build_combo_pool.py` | bhavcopy + design/data/combo_factors.json | A |  |
| `explosion_watch.json` | 2026-11-13 (`_meta.session`) | desk | `web/tools/build_explosion_watch.py` | bhavcopy + design/data/explosion_signs.json | A |  |
| `findings.json` | 2026-11-14 (`_meta.sessions`) | command, desk, ep, flow, ipo, lab, radar, setups, tonight | `web/tools/build_findings.py` | study files + tonight lists | A |  |
| `followup.json` | 2026-11-13 (`_meta.asof`) | desk | `web/tools/sync_bhav_followup.py` | bhavcopy + 8 Nov desk lists | A | base lists stay 8 Nov (_meta.base_session) |
| `paper_ledger.json` | 2026-11-13 (`_meta.session`) | desk | `web/tools/paper_ledger.py` | bhavcopy | A |  |
| `paper_ledger_asym.json` | 2026-11-13 (`_meta.session`) | desk | `web/tools/paper_ledger_asym.py` | bhavcopy | A |  |
| `paper_ledger_wave.json` | 2026-11-13 (`_meta.session`) | none; read by PaperScreen.tsx, PaperStrip.tsx | `web/tools/paper_ledger_wave.py` | bhavcopy only (prices, volume, turnover, DELIV_QTY, NO_OF_TRADES) | A | cloud_sync.py step 8 since 15 Nov (row corrected by the audit) |
| `paper_ledger_who.json` | 2026-11-13 (`_meta.session`) | none; read by PaperScreen.tsx, PaperStrip.tsx | `web/tools/paper_ledger_who.py` | bhavcopy + feeds insider/shareholding | A | new events only after the local feed refresh |
| `poly_read.json` | 2026-11-13 (`_meta.session`) | none; read by StockOverlay.tsx, ReadBand.tsx | `web/tools/build_poly_read.py` | bhavcopy + study files; F&O list 8 Nov, results feed 7 Nov | A | F&O file and results feed parts stale (dated in _meta) |
| `stalk.json` | 2026-11-13 (`_meta.session`) | desk | `web/tools/build_stalk_live.py (cloud) / build_stalk.py (nightly)` | bhavcopy + design/data stalk inputs | A |  |
| `alerts.json` | 2026-11-08 (`latestSession`) | radar | `web/tools/cluster_radar.py` | same run as cluster_radar.json + previous alerts.json | B | 99.99% (only `updated`) |
| `cluster_radar.json` | 2026-11-08 (`meta.session`) | radar | `web/tools/cluster_radar.py` | bhavcopy, 8 Nov today_slice taxonomy, config/super_themes.json, ETF list, its own previous file (track history) | B | 99.85% (lenses, micro clusters, emergent clusters, history 100%; 0.33% of emergentTrackHistory differs: seeded from the 8 Nov file, not the 6 Nov one; etfsInList 351 vs 350) |
| `features.json` | 2026-11-08 (`session`) | setups | `web/tools/features.py` | bhavcopy, wide store, ETF list, weights.shares (Tradetm CSV + chartforge), float_cohort.json | B | 99.98% (14 leaves off: marketCapCr within 0.1 Cr, floatVelocity within 0.0002, from share counts derived from rounded caps) |
| `footprint/` | 2026-11-08 (`_index.json session`) | command, desk, ep, flow, holdings, setups | `web/tools/footprint_build.py` | bhavcopy via w4c_common + feeds/ep_earnings_merged.jsonl (event AVWAP) | B | 100% (1,092,864 leaves over 1,523 files; the checked-in folder also holds 9 stale files and BBOX.json.tmp) |
| `kalman.json` | 2026-11-08 (`session`) | command, ep, holdings, ipo, map, market, setups, tonight | `web/tools/kalman.py` | bhavcopy via w4c_common + feeds/results_backfill.jsonl (re-init cells) | B | 100% (15,253 leaves) |
| `member_history.json` | 2026-11-08 (`session`) | radar | `web/tools/member_history.py` | bhavcopy (wide store) + 8 Nov today_slice.json symbol list | B | 100% (103,943 leaves; only `_meta` absent: the nightly stamp) |
| `rs_quality.json` | 2026-11-08 (`meta.session`) | setups | `web/tools/rs_quality.py` | bhavcopy via w4c_common/cluster_radar + ETF list | B | 100% (35,037 leaves) |
| `in_play.json` | 2026-11-08 (`meta.session`) | no screen | `web/tools/in_play.py` | bhavcopy + rs_quality + cluster_radar + feeds announcements (8 Nov), deals (8 Nov), insider, fo_oi (6 Nov), earnings | C | 8 Nov parity 99.8%; price tags fresh-able, event tags need the feeds |
| `market_state.json` | 2026-11-08 (`session`) | command, desk, ep, flow, holdings, ipo, lab, map, market, setups, tonight | `web/tools/market_state.py` | wide store, ETF list, today_slice, feeds index_history (8 Nov), india_vix (8 Nov), fiidii_cash (8 Nov), results (7 Nov); market_context via tools/research/alpha (chartforge parquet) | C | router needs the Nifty 500 index close/low: index_history.jsonl, last 8 Nov |
| `mood_calendar.json` | 2026-11-08 (`asof`) | ep, flow, holdings, ipo, map, radar, tonight | `web/tools/mood_calendar.py` | market_state.json + design/data/market_state_history_asof.jsonl | C | follows market_state |
| `presence.json` | 2026-11-08 (`session`) | command, radar, today, tonight | `web/tools/presence.py` | features, in_play, footprint, cluster_radar, rs_quality, structure, top_movers_audit | C | who-is-buying needs deals/insider/fo_oi feeds |
| `structure.json` | 2026-11-08 (`session`) | ep, holdings, ipo, lab, map, market, radar, setups, tonight | `web/tools/structure.py` | bhavcopy + feeds fo_oi (6 Nov), fo_ban (2 Nov), deals (8 Nov), deals_short (6 Nov), insider (7 Nov), shareholding (26 Oct), sast (29 Oct), index_history (8 Nov) | C |  |
| `theme_tells.json` | 2026-11-08 (`session`) | radar, setups | `web/tools/theme_tells.py` | in_play.json, cluster_radar.json, wide store, ETF list | C | follows in_play |
| `advisor.json` | - (`none`) | setups | `web/tools/advisor_pi.py (legacy)` | Gemini key (absent) | D | not connected |
| `advisor_analysis.json` | 2026-11-08 (`session`) | setups | `web/tools/advisor_analysis.py` | request + owner-run model | D |  |
| `advisor_analysis_request.json` | 2026-11-08 (`session`) | no screen | `web/tools/advisor_analysis.py --prepare` | setups, readings, today_slice, ep, ipo | D |  |
| `archetypes.json` | 2026-11-08 (`session`) | radar | `web/tools/archetypes.py` | features, rs_quality, theme_tells, market_state, ipo.json, fno_symbols, exit_versions | D | ipo.json is chartforge-built |
| `barfi_15m.json` | 2026-10-09 (`session`) | setups | `web/tools/barfi_15m.py` | Dhan intraday history (broker login) | D | frozen at 9 Oct |
| `chart_review.json` | - (`none`) | setups | `web/tools/chart_review.py` | setups + chartforge + a model call | D |  |
| `companion/` | 2026-11-03 (`file name`) | no screen | `web/tools/companion.py` | positions, setups, presence, decisions | D | owner-local |
| `conviction.json` | 2026-11-08 (`_meta.session`) | desk, holdings, tonight | `web/tools/build_conviction.py` | edge_book, setups, features, track_record_full.json | D |  |
| `conviction_score.json` | - (`none (1 session logged)`) | lab | `web/tools/score_conviction_ledger.py` | conviction_ledger.jsonl + track_record_full.json | D |  |
| `decision_strip.json` | 2026-11-08 (`session`) | command, ep, flow, holdings, ipo, lab, map, radar, setups, tonight | `web/tools/decision_strip.py` | market_state, lane_ledgers, presence, ep, ipo, evidence_cells, index_history, participant_oi | D |  |
| `decisions.json` | 2026-11-08 (`session`) | command, ep, holdings, ipo, map, market, radar, tonight | `web/tools/decisions.py` | presence, setups, archetypes, in_play, structure, theme_tells, teachers, snipe ledger | D |  |
| `edge.json` | 2026-11-08 (`session`) | holdings, map, setups, tonight | `web/tools/build_edge.py` | chartforge parquet + today_slice | D |  |
| `edge_book.json` | 2026-11-08 (`_meta.session`) | desk, lab, setups, tonight | `web/tools/build_edge_book.py` | setups + snipe_ledger.jsonl | D |  |
| `edge_stats.json` | 2026-11-06 (`asof`) | no screen | `web/tools/edge_stats.py` | snipe ledger records | D |  |
| `ep.json` | 2026-11-08 (`session`) | ep | `web/tools/build_ep.py` | chartforge parquet, today_slice, edge, earnings feeds | D |  |
| `ep_series/` | 2026-11-08 (`series dates`) | command, desk, ep, flow, holdings, setups | `web/tools/build_ep.py` | as ep.json | D |  |
| `event_guard.json` | 2026-11-06 (`session`) | none; read by eventGuard.ts | `web/tools/event_guard.py` | archetypes, in_play, setups, earnings feeds | D |  |
| `flow_panel.json` | 2026-11-08 (`session`) | none; read by FlowPanel.tsx, MarketScreen.tsx | `web/tools/flow_panel_payload.py` | feeds deals, fiidii_cash, participant_oi (6 Nov), tools/research/flow (pyarrow parquet) | D |  |
| `freshness.json` | 2026-11-08 (`expected`) | flow, holdings, market, tonight | `web/tools/refresh_all.py + stamps.py` | the nightly run itself | D | one date for the masthead |
| `ipo.json` | 2026-11-08 (`session`) | ep, holdings, ipo, market, tonight | `web/tools/build_ipo.py` | chartforge parquet, ipo_identity.parquet, today_slice, edge | D |  |
| `ipo_series/` | 2026-11-08 (`series dates`) | command, desk, ep, flow, holdings, ipo, setups | `web/tools/build_ipo.py` | as ipo.json | D |  |
| `jlaw_edges.json` | 2026-10-26 (`session`) | setups | `web/tools/jlaw_edges.py` | setups, archetypes, announcements, earnings | D | frozen at 26 Oct |
| `lab_provenance.json` | 2026-11-08 (`generated`) | ep, holdings, ipo, map | `tools/build_lab_provenance.py` | study prereg/results files, decisions, lane_ledgers, snipe summary | D |  |
| `lane_ledgers.json` | 2026-11-08 (`asof`) | lab, tonight | `web/tools/lane_ledger.py` | frozen decisions + wide store + mood_calendar | D |  |
| `leaders.json` | 2026-11-08 (`session`) | holdings, setups, tonight | `web/tools/build_leaders.py` | edge.json + tt_rules warm cache | D |  |
| `monitor.json` | 2026-11-08 (`session`) | desk, lab, map, market, radar, tonight | `web/tools/build_monitor.py` | chartforge index parquet, today_slice, edge, leaders | D |  |
| `monitor_days/` | 2026-11-08 (`file name`) | none; read by MarketScreen.tsx | `web/tools/build_monitor.py` | as monitor.json | D |  |
| `position_alerts.json` | 2026-11-08 (`latestSession`) | holdings | `web/tools/copilot.py` | as positions_copilot | D | owner-local |
| `positions_copilot.json` | 2026-11-08 (`asof`) | ep, holdings, ipo, lab, radar, setups, tonight | `web/tools/copilot.py` | owner positions.json/trades.jsonl, market_state, cluster_radar, feeds | D | owner-local |
| `readings.json` | 2026-11-08 (`session`) | map, setups | `web/tools/readings.py` | leaders, monitor, today_slice, wide store | D |  |
| `rts_ohlc.json` | 2026-11-08 (`asof`) | command, desk, ep, flow, holdings, setups | `web/tools/build_rts.py` | chartforge parquet | D | charts read bars/ first |
| `setups.json` | 2026-11-08 (`session`) | command, ep, flow, holdings, ipo, lab, map, market, radar, setups, today, tonight | `web/tools/build_setups.py` | today_slice, edge, leaders, ep, ipo, monitor, readings, vendor usic_setups, wide store | D |  |
| `snipe_ledger_summary.json` | 2026-11-08 (`asof`) | command, lab, map, radar, tonight | `web/tools/snipe_ledger.py` | design/data/snipe_ledger.jsonl (appended from setups) + wide store | D |  |
| `teachers.json` | 2026-11-08 (`session`) | command, desk, ep, holdings, ipo, map, market, setups, tonight | `web/tools/teachers/dispatcher.py` | setups, market_state, structure, features, archetypes | D |  |
| `tf_read.json` | 2026-10-09 (`session`) | setups | `web/tools/tf_read.py` | setups, leaders, wide store | D | frozen at 9 Oct |
| `today_slice.json` | 2026-11-08 (`session`) | command, flow, holdings, ipo, map, radar, today, tonight | `web/tools/build_today.py base (build_theme_matrix.py + export_today_slice.cjs)` | monorepo theme matrix (unidesk/chartforge) | D | the root of TODAY/MAP rows, groups and the industry map |
| `top_movers_audit.json` | 2026-11-08 (`meta.session`) | no screen | `web/tools/top_movers_audit.py` | presence, setups, archetypes, in_play + 5 feeds | D |  |
| `exit_versions.json` | - (`none (static)`) | desk, ep, holdings, ipo, market, setups, tonight | `hand-kept reference` | - | static |  |
| `ipo_casebook.json` | - (`none (static)`) | ipo | `web/tools/build_ipo.py (reference cases)` | - | static |  |
| `_replay/` | 2026-10-26 (`file name`) | command, tonight | `presence replay` | - | frozen | 26 Oct replay |
| `rts_events.json` | 2026-09-18 (`asof`) | none; read by RecordView.tsx, SetupsView.tsx | `tools/build_rts_events.py` | - | frozen | frozen 18 Sep prototype |
| `rts_histories.json` | 2026-09-18 (`asof`) | none; read by FlowView.tsx, StockChart.tsx | `tools/build_rts_histories.py` | - | frozen | frozen 18 Sep prototype |
| `rts_metrics.json` | 2026-09-18 (`asof`) | none; read by FlowView.tsx | `tools/build_rts_metrics.py` | - | frozen | frozen 18 Sep prototype |
| `rts_pack.json` | 2026-09-18 (`session`) | none; read by App.tsx | `design/build/desk.html v00a prototype` | - | frozen | frozen 18 Sep prototype |
