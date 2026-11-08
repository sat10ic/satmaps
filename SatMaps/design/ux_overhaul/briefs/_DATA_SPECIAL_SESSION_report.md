# DATA_SPECIAL_SESSION_MUHURAT report (2026-11-08)

## Done
- Calendar `design/data/special_sessions.json` (no hard-coded dates elsewhere). Two entries:
  - 2024-01-20, SPECIAL_SESSION, minutes null. Confirmed by the store: a bhavcopy row exists on a Saturday (store scan: the only weekend or holiday-list trading dates are 2024-01-20 and 2024-05-18).
  - 2026-11-08, MUHURAT, 60 minutes. Confirmed by the owner's statement in chat. No bhav row in the store yet.
- Not listed, and why: 2016-2025 Muhurat sessions (not confirmable in the repo: no store row on a holiday-list date, no NSE circular in the repo); 2024-03-02 disaster-recovery session (no store row); 2024-05-18 Saturday row (purpose not confirmable).
- `web/tools/special_sessions.py`: `load()` (validated), `for_date()`, `volume_excluded()`, `stamp_freshness()`.
- `freshness.json` carries `special_session` = {date 2026-11-08, kind MUHURAT, minutes 60, volume_excluded true, line "Data as of 8 Nov Muhurat session (60 min): prices counted, volume not compared"}. Written by `stamp_freshness()`, which the nightly funnel step calls.
- Registry: `special_session_volume_excluded` (UNTESTED, source named).
- Tests: `web/tools/test_special_sessions.py`, 5 pass.

## Volume-exclusion wiring (second pass, 2026-11-08)
- Shared mask: `special_sessions.volume_excluded(dates)` takes a date or an iterable and returns bool or list[bool] (single-date form unchanged).
- Per-bar helper: `footprint.is_special_bar(d)` and `footprint.masked_zscore(series, special, i)`. The masked z is the z computed as if special bars were absent (window = prior non-special entries). Special bars get no z.
- WIRED (special bars skipped in the volume window, price windows keep the row):
  - `tools/research/alpha/panel.py`: `_special_mask` (line ~31), `_vol_roll` (line ~39); v50 and vdu5 (~line 139-141), upv/dnv (~143-144), delivery dm/ds (~152-153), turnover20MedCr (ffill, so tiers hold; ~line 198). Close/ADR/range/gap windows untouched.
  - `web/tools/footprint.py`: dvz, svz, tz via masked_zscore (~line 163 area); dvwap120_at volume sums and mean_dq (masked); `doc_z20` (~line 852-870, delivery and ticket z masked).
  - `web/tools/features.py:308-316` `effort_result`: 60-session ln(volume) z via masked_zscore.
## Second pass: builder windows (2026-11-08, same shared helpers in special_sessions.py)
Helpers: `special_flags(dates)` (calendar, cached per process), `tail_list` / `tail_mean` (last n NON-special values before an index), `slice_mean`, `index_mean`, `keep_list`, `roll_stat` (compressed rolling, shift=1 for prior sessions, special rows NaN). Windows are "as if absent", so they extend back to n normal sessions and never shrink.
- WIRED now (file:line in the pre-patch numbering of this pass):
  - `build_ep.py:140` vavg (50 prior, roll_stat shift=1); `build_ep.py:147` turn20 (roll_stat median shift=1).
  - `build_ipo.py:357-359` `sp_ipo` from bars['d']; `:415` initial-high rvol base (tail_list 50); `:499` rvol base (tail_list 50 with the bar's own dates); `_recent_dry_up` (`:325-351`): base median, dry-up mean and supply count skip special bars; caller at `:396` and the classify call at `:524` now pass the dates.
  - `build_leaders.py:118` vx (tail_list 20 before i-3).
  - `market_state.py:822` turnover 20-session median (roll_stat, ffill so a special today keeps the prior normal median); `_dl` maps the record indices to session dates (Assumption: `md.day` maps session to index, as used at `market_state.py:801`).
  - `build_monitor.py:72` liquidity window (TL and cnt over normal rows only, ffill on special rows). Price rolls at `:75-79` untouched.
  - `cluster_radar.py`: `_nonspecial_lo` extends the window to the last Z_LOOKBACK_G normal sessions; `_zhist_masked` used for tsz (`:436`), dvz (`:443`), tz (`:451`). Today special gives None. `tshare` (`:435`) is not a z and is left as is (Unverified whether it should be None on a special today).
  - `structure.py`: `SHist._special` and `volz` (`:333-341`) use `masked_zscore`. `_own_z` (`:371`) has no callers; OI and basis z (`:1058`, `:1091`) and the LS z (`:967`) are not volume and stay as they are.
  - Teachers, all via `teachers/base.py` `vtail`, `vslice`, `vindex`, `vol_ratio(..., special=)` and `_special_of(s)`:
    - `chhirag.py`: `vr` at 131 and 297; `pb_vol` 168; `imp_vol` 169; `vdu` 207.
    - `manas.py`: `vol_ok` 43; `vr` 45, 186, 219; `vindex` 111; `settled` 218.
    - `sakata_dalton.py`: `vr` 42, 145, 345; `vols` 142; `avg20` 207; `mid` 214; flush 340; `VOL_MIN` 394.
    - `shared.py:41` vr; `umang.py:45` rv; `grade.py:93` dry-up and `:103` vr.
- STILL UNMASKED, with a reason:
  - `teachers/rule_map.py:81-82`: documentation strings only.
  - `features.py:15`: doc line only.
  - `build_edge.py:299`: close-based, not a volume window.
  - `build_leaders.py:112-115` single-bar comparisons (`v[i] > v[i-1]`, `vx` numerator `v[i]/v[i-1]`): one-day ratios, not normals. Left as is; a special bar can still fire the "4%" burst rule on its own move.
  - `structure.py:967`, `1058`, `1091`: LS, OI and basis, not volume.
## Third pass: last two windows (2026-11-08)
- WIRED: `teachers/chhirag.py` `pocket_volume(c, v, look, special=)` (the last `look` NON-special sessions before today; special today gives False); both callers (`chhirag.py` detect, lines 70 and 104) pass `special=_special_of(s)`. Test: `web/tools/test_chhirag_pocket_special.py` (control: unmasked fails, masked equals the series without the bar).
- WIRED: `footprint.py` `vdu_chhirag_at` via `_normal_back` (prior 50 normal sessions for the median), tight-window volume mean skips special bars (returns None if none left), supply count skips special bars, special today gives None. `build_ipo.py` `_VduBars` now takes `dates` and exposes `_special()`; the classify call at `build_ipo.py` (`vdu_chhirag_at(_VduBars(..., dates=bars.get('d')), k)`) passes them. Price fields (ATR, close-in-range) keep the day. Test: `web/tools/test_build_ipo_vdu_special.py` (control: unmasked supplyBars10 >= 1 and fired False; masked volume fields equal the base series).
- Run: the two files bounded, 2 passed, peak RAM 99.6 MiB. Other test files that import footprint or build_ipo were not rerun this pass.
- Left Unverified (per coordinator): `cluster_radar` tshare on a special today; the `market_state` `md.day` to session mapping.
- Coverage of the earlier survey: the grep is not exhaustive. Any other `rolling(` on volume that was not in this list is Unverified.
- Tests: `web/tools/test_special_volume_mask.py` (5 tests): array form; masked z after a Muhurat row equals the base series z; plain z when no special bar; `_vol_roll` 50/20-session means after a Muhurat row equal base, special row NaN, turnover ffill equals prior normal, close 20-bar mean includes the day. All 5 pass.
- Affected files run bounded: `test_special_volume_mask.py` + `test_special_sessions.py` + `test_poly_layer.py` = 27 passed, peak RAM 99.7 MiB (guard 440 MiB).
- Full `web/tools` suite (bounded, one run): 1 failed, 1669 passed, 2 skipped in 1113 s; peak RAM 109.5 MiB. The one failure is `web/tools/test_lab_provenance.py::test_lab_lane_maturity_equals_decisions_json_for_every_lane` ("THEME_ROTATION: no decisions rows to compare against"), a data-dependent assertion that does not touch the volume windows. Earlier runs also showed it, so it is Likely pre-existing; not verified against a clean tree.

## Not done
- Second-pass tests: `web/tools/test_special_volume_builders.py`, 8 tests, one per family (teachers, build_ep, build_ipo, build_leaders, market_state, cluster_radar, structure, build_monitor). Teachers, build_ipo, cluster_radar and structure run the real functions. build_ep, build_leaders, market_state and build_monitor are helper-form tests: their windows sit inside large module-level or data-loading functions that are not importable as units here. Affected files run bounded: 28 files, 702 passed, 1 skipped, 868.6 s, peak RAM 100.1 MiB. Full suite not run this pass, per the coordinator.
- Assumption: `market_state` `md.day` maps session to index (used at `market_state.py:801`); the `_dl` mapping at the turnover window is not exercised by a test.
- The HonestyLine text and the hatched phase tick are UI work (web/src, out of scope for this executor).
- The 2016-2025 Muhurat dates and 2024-03-02: omitted (not confirmable).
- The 8 Nov bhavcopy row does not exist in the store yet. Until the unwired builders are masked, that row would still distort the rest of those windows. This is the main residual risk.
- The 2024-01-20 session length is unknown (minutes null).
