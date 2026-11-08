# Independent audit of nodes marked DONE by the other session (2026-11-01)

Attribution-ID: `attr-satmaps-audit-other-session-20261101-001` · Auditor: Claude Opus 5.5 (Claude Code subagent), read-only (no code edited; probes ran in the session scratchpad and wrote nothing into the repo).

**Answer:** none of the four nodes is safe to build on as stated. RB_BATCH1_STUDY is **NOT SUPPORTED**: the stop code contradicts its own prereg and EGE §M rule 3, so every R number is distorted (F04 E3 the worst). RB_PRESENCE_V2 is **PARTLY** done and breaks a test it never ran. EGE_W3 is **PARTLY** done (detectors and the look-ahead test are real, and 4 §C items are missing). RB_DIALS_B gate 0 is **PARTLY**: v4 `83ce98d` was superseded within 40 minutes by v5 to fix two defects, and Phase B had already run once before the claimed freeze. RB_UI_WORKFLOW is **PARTLY**: nothing was removed, but the K1–K7 kit is unused and the done-tests were not met.

Risks: the w7→w8 capture diff is confounded by a data change (w7 shows 30-Oct data, w8 shows 28-Oct) and the capture text is cut at 2,500 characters, so "nothing removed" rests on the panel-id sets plus source greps, not on full text. Without git I cannot see the pre-F0 source. The full Python suite is red (27 failed / 1311 passed, see §6). The audited nodes caused 1 of those failures (test_archetypes); 25 trace to the risk-profile config.

---

## 1. RB_BATCH1_STUDY: per-claim table

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 1.1 | Prereg `a709384…` written before outcomes | **PARTLY / Unverified** | `design/data/batch1_catalogue/prereg.json` written 03:32:13. `results.json` was written 03:34:57. The recorded `script_sha256_at_write` `e065388d…` equals the current script hash (code unchanged since). The file's mtimes cannot show whether an earlier run, before a re-written prereg, computed outcomes. `write_prereg` refuses to overwrite (`study_batch1_catalogue.py:152`), but a deleted file can be written again. | Log every run start (prereg sha + timestamp) to an append-only file. |
| 1.2 | Runner refuses without prereg | **CONFIRMED (protocol only)** | `require_prereg` (`:167-176`) raises when the file is missing, edited or drifts from `protocol()`. It **does not** check `script_sha256_at_write`. The report says "Runner aborts if code or protocol drifts" (`BATCH1…md:94`), which is **false for code**. | Check the script sha, or remove the claim. |
| 1.3 | Trade-through fills | **CONFIRMED** | E3 fills on `o1 < limit` (at the open) or `l1 <= limit - TICK` (`:404-409`). The same-bar stop comes first. | none |
| 1.4 | Costs = `tier_costs` as TOTAL, no double count | **CONFIRMED** | `web/tools/snipe_ledger.py:131-141` returns the total (statutory plus slippage). It is applied once at `:526`. | none |
| 1.5 | Matched random controls | **PARTLY** | K=80 per (date, tier), same ADR stop distance and exit (`:581-648`). The pool is `liq & ~locked & finite adr` (`:1053`), which **does not exclude signal stocks**, although the prereg says "non-signal stocks". | Exclude same-day signal names. |
| 1.6 | Date+stock clustered CIs | **PARTLY** | `two_way_ci` takes the wider of two **one-way** cluster bootstraps (`:567-578`). That is conservative, but it is not the 2-way bootstrap that `prereg.stats.ci` and the report state. | Relabel it, or implement a 2-way (pigeonhole) bootstrap. |
| 1.7 | BH-FDR | **CONFIRMED** | `SC.bh_qvalues` runs over all 21 p_abs and 21 p_lift (`:1255-1256`). | none |
| 1.8 | §M rule 1: feed coverage windows | **CONFIRMED** | `FEED_START=2026-01-01`. The insider meta `coverage_filed_dates` and deals `since` both read 2026-01-01. Halves split on the feed window (`:1050`). | none |
| 1.9 | §M rule 2: theme n≥10, laggards vs **#1 leader** | **PARTLY** | `is_n10 = len(mem) >= 10` counts all group members, not the liquid ones the prereg names (`:715`). The leader arm is "any RS63≥85", **not the #1 leader** that §M rule 2 names. The theme trigger in code is "median 5d ret ≥3%" (`:732`); the prereg says "top tercile". | Use the liquid n, add an argmax(RS63) arm, and use the prereg trigger. |
| 1.10 | §M rule 3: 1.25–1.8 ADR structural stops | **NOT SUPPORTED** | The code uses `max(...)`, a **cap** on width (`:1157-1165`), not a floor. Probe (scratchpad `b1_probe.json`): median stop width is **0.48 ADR** for F04 E2 (92% < 1 ADR), **0.25 ADR** for F04 E3 (98% < 1 ADR), 0.86 ADR for F17 laggards (59% < 1 ADR), and 1.04 ADR for F11 (46% < 1 ADR). The F17 prereg "floored at 0.5 ADR" has **no floor** in code. The F04 prereg says `min(signal low-0.1ADR, entry-1.25ADR)`, which would give a stop ≥1.25 ADR wide; the code does the opposite. | Implement the prereg `min` / floor. Add a stop_floor {1.25, 1.5, 1.8} axis. Re-register as v2 and re-run. |
| 1.11 | §M rule 3b: EMA/swing trail without day-2 choke | **NOT SUPPORTED** | Only the X4, X5 and hold exits exist. X5 still ratchets to the prior-day low from k≥2 (`:502-504`). | Add EMA21 and swing-low trails. |
| 1.12 | §M rule 4: 10–20 session holds | **PARTLY** | hold10 only; `MAX_HOLD=10`. There is no 15 or 20. | Add hold15 and hold20. |
| 1.13 | §M rule 5: in-family ranking | **PARTLY** | F18 is ranked within each family (`:911-974`). The node title asks for the **payoff model** as an in-family ranker; it was not used. Ranks are global within the family, not per date. | Add the payoff-model ranker, or drop it from the title. |
| 1.14 | §M rule 6: no raw adr_pct | **CONFIRMED** | Score = z(RS63)−z(FIP63)+z(DVZ). ADR units are reported. | none |
| 1.15 | F04 E3 −1.27…−1.39R vs −0.10…−0.21 ADR is "adverse selection" | **NOT SUPPORTED: it is a stop-geometry artefact** | The limit sits at close−0.5 ADR, and the stop is `max(signal low−0.1ADR, limit−1.25ADR)`, so the stop lands at or just under the limit. **53.7% of the 869 signals have stop ≥ entry** and are silently dropped as "not filled". Of the 147 fills, the median risk is **0.249 ADR** (5th percentile 0.024 ADR), 57.8% stop out on day 1, and the minimum is −11.9R. R per trade = ADR / (a tiny risk), so it blows up. The fill rate among valid signals is 147/402 ≈ **36.5%**, not 16.9%. | Fix 1.10. Report valid-signal fill rate and stop width per cell. |
| 1.16 | "7 PROMISING led by F12_DEALS F18-Q1 +0.333R" | **NOT SUPPORTED** | The +0.333R is the **F18 ranker Q1 sub-split** (`BATCH1…md:81`, n=**16**, CI [−0.174, +0.856]), not a verdict cell. No cell's verdict rests on it. The table's F12_DEALS_E2_X5 shows net −0.011R. | Never quote ranker sub-splits as cell results. |
| 1.17 | "PROMISING" pre-registered? | **PARTLY: pre-registered here, but the code ≠ the prereg** | The label is in this study's prereg (`prereg.json:92`) but not in the master ladder. The code (`:675`) uses an **unregistered −0.05 slack** (`lift_lo > -0.05`) and a second abs-R path. LIFT ONLY needs the **ADR-lift CI low > 0**, while the prereg says "adr lift > 0". Re-scored by the prereg text, **5 cells change**: F17_LAGGARD_N10_E2_X5 PROMISING→LIFT ONLY, and F11_INSIDER_E2_HOLD10, F12_DEALS_E2_HOLD5, F04_PULLBACK_E2_X4 and F04_PULLBACK_E3_X4 NO EDGE→PROMISING. The counts become 0/5/10/6, not 0/4/7/10. | Make `cell_verdict` the literal prereg text. Flag PROMISING as a study-local label below the master ladder. |
| 1.18 | Leader beat laggard (opposite to the hypothesis) | **PARTLY: direction holds, size overstated** | In ADR units the leader is also better (X5 net ADR −0.009 vs −0.111), and the lift CIs are positive for both. But (a) **both arms lose net R** except leader hold10 at +0.036R, whose CI [−0.175, +0.260] crosses zero. (b) There is no direct leader-vs-laggard test, and the lift CIs overlap (hold10: [+0.117, +0.346] vs [+0.039, +0.340]). (c) The stops differ by arm (leader median 1.45 ADR vs laggard 0.86 ADR), so laggards suffer more noise stop-outs: R is confounded. The report's "decisively beats" (`:45`) is overclaimed. The control is not the #1 leader (1.9). | Run a paired leader−laggard test on the same theme-day at equal ADR stops. |

**Safe to build on? No.** Rule-3 stops are not met, the F04 E3 numbers are an artefact, and the verdict code departs from its own prereg. Re-register as v2 with the prereg stop formula plus a stop-floor axis, hold15/20 and EMA trails; disclose that v1 outcomes were seen.

## 2. EGE_W3: per-claim table

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 2.1 | Tests green | **CONFIRMED** | `test_structure.py` 44 passed (own run). | none |
| 2.2 | No-look-ahead property test exists and is meaningful | **CONFIRMED** | `test_structure.py:768-789` appends **and** scrambles future bars at 44 cuts and asserts it is not vacuous. A mutation probe (one-bar `c[t+1]` leak injected into flag, cup_handle, ema50_break_retest and t3_coil) was **caught for all 4** (scratchpad `mut_struct.py`). | none |
| 2.3 | Auction-close respected | **CONFIRMED in structure.py** | T1, T1b and T3-Kyle return None on auction rows. T2 omits the VWAP leg and says so. The LS history excludes auction rows (`structure.py:866-912, 932-938`). Tests at `:646-686`. | none |
| 2.4 | zone_touch_count ==1 fresh / ≥3 depleted | **CONFIRMED** | `count_zone_touches` is used by order_block, fvg and ema50_break_retest. Test at `:449`. | none |
| 2.5 | §C detectors implemented | **PARTLY** | **Implemented (26):** flag, pennant, cup_handle, inside_cluster, ma50_pullback, three_weeks_tight, gap_go_eod, breakout_confirmed (hammer/engulf/gap-hold/MA-bounce), ma_reclaim_after_failed_bo, bos/choch/choch_down, order_block, fvg, ema50_break_retest, ema50_overhead_ceiling/extension_veto, volume_profile, T1, T1b, T2, T3, T3-Kyle, T4, T5b, T5a, plus flow fund_footprint, promoter_conviction and short_covering. **Missing:** `liquidity_sweep_at` (the upgraded U&R), `fpi_rotation`, `slb_squeeze`, the **MTF 5x ladder / `ltf15m_ema50_body_reclaim`** (named in the node title; `tf_read.py` is unchanged since 10-11). "QES Part 6 factors" is Unverified. | Build the 4 missing pieces, or strike them from the node title. |
| 2.6 | Fire rates on the latest session (>20% = too loose) | **CONFIRMED: none too loose** | `structure.py --no-write`, session 2026-10-30, 1,531 liquid stocks. Highest are ema50_overhead_ceiling **14.9%** and fvg **9.7%**; all others ≤3.4%. **Never fire (0%):** cup_handle, ma50_pullback, ma_reclaim_after_failed_bo, ema50_break_retest, t3_coil_tickets (possibly too strict; Unverified). | Check the 0% detectors over a 60-session window. |
| 2.7 | "Replay chips" | **NOT SUPPORTED** | `web/public/data/structure.json` **does not exist**, so no chips can render. The replay test only runs the 3 names and prints. | Run the nightly step; verify the chips render. |

**Safe to build on?** The detector code and its look-ahead guard are yes. The "DONE" status is no: there is no structure.json, and 4 §C items are missing.

## 3. RB_PRESENCE_V2: per-claim table

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 3.1 | Tests pass | **NOT SUPPORTED** | `test_presence.py` gives 28 passed + 1 skipped (`features.json is not for 2026-10-27`). But **`web/tools/test_archetypes.py::test_ep_gates_gap_h10_liquidity_prerun` FAILS** (`:107`): the DPC 3 floor change `MIN_TURN_CR 20→1` (`archetypes.py:64`) turns the "thin stock" case into `('EP', None)`. The claim ran only test_presence. | Update that test to the new floor/tier (THIN_LIQ), and add a ≥₹1 Cr boundary case. |
| 3.2 | 6 dimensions V/A/G/C/F/P | **CONFIRMED** | `presence.py:593-630`; test at `:397`. | none |
| 3.3 | Sequences QUIET_COIL / POST_WASH_ABSORB / DISTRIB_STREAK | **CONFIRMED** | `presence.py:102-143`. | none |
| 3.4 | T1b NAV_FIX_POST_RMS_SWEEP | **NOT SUPPORTED (mislabelled)** | `presence.py:147-150` fires on `ls >= 0.35` alone. The spec needs **both** (CLOSE−AVG)/ADR ≥0.35 **and** (LAST−CLOSE)/ADR ≥0.15. This is a renamed LS threshold, and it duplicates structure.py's correct T1b. | Read T1b from structure.py; do not re-implement it. |
| 3.5 | T3 KYLE_INVERSE with auction handling | **NOT SUPPORTED** | `presence.py:152-158`: the comment says "auction close does NOT mask this". There is no rising-EMA leg. structure.py's version **does** return None on auction rows. Two contradicting implementations exist. | Use structure.py's. |
| 3.6 | DPC 5 weak-RS reclaim hypothesis | **CONFIRMED** | `presence.py:313-318`; test passes. | none |
| 3.7 | DPC 6 day-1 burst → EP TRIGGER_READY | **CONFIRMED** | `archetypes.py:413-417` (move ≥2 ADR + eod_confirm → EP_BURST) and `:662-665` → TRIGGER_READY. Test passes. | none |
| 3.8 | DPC 3 ₹1 Cr floor + SMALL/THIN_LIQ labels | **CONFIRMED (code)**, broke 3.1 | `archetypes.py:64-65, 572-573, 707`. | see 3.1 |
| 3.9 | Correlated-family cap in the backend rank | **NOT SUPPORTED as specified** | `effective_flags` is computed (`presence.py:313`) but the **score still uses `len(exc)`** (`:308`). The cap is only a sort tiebreaker. What was added is a different thing: max 4 per sub-industry in PRESENT (`:325-346`). The attention.ts flag-family cap is not in the rank. | Use `eff_exc` in the W_EXC term. |
| 3.10 | No LS on post-switch F&O rows; (d) 2-year auction-aware strip rebuild | **NOT SUPPORTED** | The on-disk strips (`web/public/data/footprint/*.json`, 1,542 files, last written 10-29 03:59) are **60 sessions**, not 2 years. **12,505 of 12,505 F&O rows dated ≥2026-08-03 still carry a non-null `ls`.** The UI reads these files (`RowSpark.tsx`, `edge/footprint.tsx`). The engine masks LS in its own score (`presence.py:599`). | Rebuild the strips with auction.py; add a test that no F&O row after the switch has an `ls`. |
| 3.11 | Replay 26→27-Oct hindcast ≥ v1 | **PARTLY** | The fixture test passes: ACUTAAS and HILINFRA are PRESENT, ONESOURCE is in a tier, MAHLOG is negative (`test_presence.py:301-319`). That is the v1 fixture set, so parity holds there. There is **no recall/precision metric vs v1** to show "≥". | Emit v1-vs-v2 recall@budget for 26→27 Oct. |
| 3.12 | Weight-fit hook (node title) | **NOT SUPPORTED** | No hook or weight-fit code in `presence.py`; the weights are constants (`:64`). | Build it, or move it to F7. |

**Safe to build on? No.** There is a red test in the suite, the T1b and T3 tells are wrong, the family cap is not in the score, and the strips are not rebuilt.

## 4. RB_DIALS_B gate 0: per-claim table

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 4.1 | B1 Phase B driver | **CONFIRMED (current tree)** | `funnel.evaluate_6stages`, `phaseb.py`; the versions sha is re-checked (test `:1336`); an end-to-end synthetic test at `:1356`. | none |
| 4.2 | B2 ETF/fund exclusion | **CONFIRMED** | `engine.etf_flags` (`engine.py:308-330`: NSE list + name rule + 120-session median range <0.4%); twin pool test `:1056`. | none |
| 4.3 | M1 weekly ATR on twins | **CONFIRMED** | `funnel.py:193-195` uses `w_complete`; test `:1073`. | none |
| 4.4 | M2 twin IndexError | **CONFIRMED** | tests `:1095`, `:1431`. | none |
| 4.5 | M3 stronger look-ahead test | **CONFIRMED** (not in the claim text) | mutation-probe test `:1302`. | none |
| 4.6 | M4 BO100 ADR twin | **PARTLY** | `wick_cap` exists (`simulate.py:106`, `variants.py:345`). But the v5 changelog (prereg.json, 04:28) says the **83ce98d re-freeze lost the BO100 twin's day-4 partial**, which broke the G22 head-to-head. v5 restored it. | fixed in v5 |
| 4.7 | M5 ma_reclaim close > MA and > pivot | **CONFIRMED** | tests `:1123`, `:1447`. | none |
| 4.8 | m2 locked-bar stop carry | **CONFIRMED** | tests `:1135`, `:1458`. | none |
| 4.9 | Prereg v4 `83ce98d…` is the valid freeze; "funnel queued" | **NOT SUPPORTED** | Phase B **had already run to completion under v4a `e4492a2a`** (run_meta `started_utc 2026-10-31T20:15Z` = 01:45 IST; output `phaseb_v4a_e4492a2a/`). `83ce98d` was registered at 03:48 IST, **after** those outcomes existed. The claim says the funnel is "queued". The v5 changelog discloses this. The v5 re-verification also found the **twin_test compared real totals over all trades with twin totals over pooled trades only**. `83ce98d` was superseded at 04:28 by v5 `935de9c6…`, and a v5 Phase B run is **in progress** (`phaseb/run_meta.json`, started 04:30 IST). | Treat v5 as a disclosed, not outcome-blind, re-run. Never cite 83ce98d. |
| 4.10 | `pytest test_pa_dials.py` | **CONFIRMED** | **74 passed** (own run, current v5 tree; the claim said 71). | none |

**Safe to build on? PARTLY.** Use the v5 tree and prereg `935de9c6`, not the `83ce98d` the claim names. Phase B results are exploratory because outcomes were seen before the re-registration.

## 5. RB_UI_WORKFLOW F0–F2: per-claim table

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 5.1 | No screen, panel, chart or stock card removed or hidden | **CONFIRMED (panel level)** | Between w7 (01:42) and w8 (04:18–04:20, a capture made after the claim): **panel-id sets are identical on all 12 tabs**; the one change is HOLDINGS `T-HON`→`H-HON`, a fix. Load counts are unchanged. The `display:none` hits are all pre-existing `[hidden]` / `:empty` / compact rules or scrollbars; none is new on a panel. LAB still imports Dumbbell, Hairline and PullbackMap (`LabScreen.tsx:14-16`). Minor visible changes: FLOW's "5 clear all 4 hard gates" count was replaced by "16 lit" (different meaning), and the FLOW legend and MARKET "typical: 51" moved into hover titles. | Owner OK for the FLOW hard-gate count, or restore it. |
| 5.2 | X1–X7 wired across banners | **PARTLY** | `formatRegimeWord` is used in 2 files, `formatBreadthPrint` in 3, `formatMaturityWord` in 2. **`formatSessionDate` (X3) is used in 0 files**, although the F2 claim says it was wired. | Wire X3 or correct the claim. |
| 5.3 | K1–K7 chip kit applied (F2: K1/K2 on TONIGHT, COMMAND, EP, IPO, SETUPS, drawer) | **NOT SUPPORTED** | `formatK1Chip…formatK7Risk` have **zero imports outside `finetune.ts` and its test**: dead code. | Wire per plan §14 F2. |
| 5.4 | One regime word everywhere | **NOT SUPPORTED** | w8: TONIGHT and HOLDINGS say "Bounce window"; MARKET, TODAY, MAP and COMMAND say "Favourable"; MARKET, TODAY, SETUPS and LAB also say "STRIKE". The breadth "24 in 100" is consistent. | Route every regime label through X1. |
| 5.5 | Done-tests: w7-style capture incl. drawer, AA contrast, decisions not STALE | **NOT SUPPORTED** | The claim's verification was tsc and vitest only. w8 (made by someone later) has **no drawer capture**. There is no AA contrast artefact. **Every tab's honesty line says "decision record: stale"** (F2 done-test). No "23.5%" or "blue =" captions remain (F0 grep test passes). | Run the drawer capture and AA check; fix the RB_OPS staleness. |
| 5.6 | `tsc --noEmit` 0 errors; vitest | **CONFIRMED** | tsc exit 0. vitest **11 files / 203 passed** at 04:03 (matches the claim). On a re-run at 04:41, **12 files / 209 passed**, because another session added `lab_provenance.test.ts` at 04:22. | none |

**Safe to build on? PARTLY.** No owner-forbidden removals. "DONE" overstates it: the K kit is not wired, the regime word is not unified, and the done-tests were not run.

## 6. Commands run (own runs)

- `pytest web/tools/test_presence.py web/tools/test_structure.py web/tools/test_archetypes.py` → **1 failed, 114 passed, 1 skipped** (failure: `test_archetypes.py::test_ep_gates_gap_h10_liquidity_prerun`).
- Full suite `pytest web/tools tools/feeds/test_feeds.py tools/testlab` (first run with -x stopped at the same failure after 40 passed). Full run (04:04–04:48): **27 failed, 1311 passed, 2 skipped** (43 min). By file: test_ege_w0_profiles 16, test_ege_w0_limits 3, test_w3_snipes 2, test_w6_copilot 2, test_w6_risk_guardrails 1, test_study_washout_w5a 1, test_pa_dials 1, test_archetypes 1. All but 2 trace to `config/risk.json` (last edited 00:05) now being the ULTRA_HIGH profile while the tests expect AGGRESSIVE; they are outside the audited nodes and came before them. *Likely:* those 25 pre-existing failures are a separate profile/test mismatch for the owner to settle. The `test_pa_dials::test_versions_hash…` failure is *Likely* a race: v5 rewrote `versions.jsonl`/`prereg.json` at 04:28 during the suite, and the same test passed in my isolated 74/74 run. **The `test_archetypes` failure is caused by RB_PRESENCE_V2 (3.1).**
- `pytest tools/testlab/test_pa_dials.py` → **74 passed** (184 s).
- `cd web && npx tsc --noEmit` → exit 0. `npx vitest run` → 203/203 (11 files) at 04:03; 209/209 (12 files) at 04:41.
- `python web/tools/structure.py --no-write` → fire rates in 2.6.
- Batch 1 probe: `run_study` monkeypatched to write into the scratchpad (repo `results.json` and the report untouched, mtimes verified). It reproduced verdict counts 0/4/7/10 exactly; stop-width numbers in 1.10 and 1.15.

## 7. Top defects, in priority order

1. **Batch 1 stops**: the code uses `max()` (a ≤ cap), against the prereg's `min()` (≥ floor) and §M rule 3. Every R number is distorted; F04 E3 −1.27R is the artefact.
2. **Batch 1 verdict code ≠ prereg** (unregistered −0.05 slack; ADR-CI rule): 5 of 21 cells are mislabelled.
3. **Presence change broke `test_archetypes.py`**: there is a red test in the suite.
4. **RB_DIALS_B claim hid that Phase B had already run** before the `83ce98d` freeze; `83ce98d` itself was defective (twin_test trade-set mismatch, lost BO100 partial). It is superseded by v5.
5. **Presence T1b/T3 are wrong duplicates**; the family cap is not in the score; the on-disk strips still carry LS on 12,505 post-switch F&O rows.
6. **UI K1–K7 kit is dead code**; the regime word is not unified; the done-tests were not run.
7. **EGE_W3**: no structure.json on disk; 4 §C items are missing (liquidity_sweep, fpi_rotation, slb_squeeze, MTF ladder).
