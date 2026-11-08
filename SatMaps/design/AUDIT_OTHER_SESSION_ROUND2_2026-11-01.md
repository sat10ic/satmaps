# Independent audit, round 2: the other session's four node groups (2026-11-01)

Attribution-ID: `attr-satmaps-audit-other-session-r2-20261101-001` · Auditor: Claude Opus 5.5 (Claude Code subagent). Read-only: no code was edited. Probes ran from the session scratchpad and wrote nothing into the repo (the W5 re-run was redirected to the scratchpad; repo `results.json` and the report are untouched).

**Answer:** none of the four groups is safe to build on as-is. **EGE_W5 is NOT SUPPORTED**: every "LIFT ONLY" verdict rests on a stop-geometry artefact (events get a full 1.25–1.8 ADR stop, matched controls get a median 0.38–0.44 ADR stop), the script changed after the prereg with no script-hash check, and the APOLLO arm is not a valid test. **RB_LANES + EGE_W7 are PARTLY done**: trade-through E3 parity is real, but `lanes.py` is called by nothing, its "frozen" file is overwritable with a hard-coded 08:45 timestamp, there is no forward ledger, the copilot cooldown/registry gate is inert in production, and the sim's gap limit can never fire. **EGE_W2 + RB_OPS are PARTLY done, with one silent no-op**: the three new feeds (`fno_symbols_feed.py`, `price_bands.py`, `corp_actions.py`) have no `__main__` entry, so the nightly runs them, they do nothing, and they exit 0 (`fno_symbols.json` is still dated 16-Sep). Lanes are not in `refresh_all.py`. The charmap crash is fixed only by the env var. **RB_UI_SCREENS F3–F8 is mostly NOT DONE** (the K3–K7 kit is still unused), and **RB_UI_LAB_EVIDENCE is PARTLY done**: the second-reader test now fails (Batch 1 files renamed), and lane rows, feed chips and the detector block are hand-typed.

Risks: (1) The other session left no MODEL_WORK_LOG entries for these nodes, so I audited the files, not the claims. "Claimed" below means what the files, reports and test names say. (2) Without git I cannot see pre-change source. "Nothing removed" for screens rests on the w8 panel-id capture (round 1) plus a source read of the two screens changed after w8 (RADAR, LAB). (3) The full Python suite ran while the 30-Oct refresh was writing `web/public/data` and the concurrent Haiku agents were editing risk_profile / structure / presence / archetypes. Failures in those files are marked in-flight elsewhere.

---

## 1. EGE_W5: catalyst study (`tools/testlab/study_catalyst_w5.py`, `design/data/catalyst_w5/`, `design/CATALYST_W5_STUDY_2026-11.md`)

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 1.1 | Prereg written before outcomes | **PARTLY / Unverified** | `prereg.json` was written 04:01:42 and `results.json` 04:29:47. Nothing records whether an earlier run computed outcomes; there is no runs log. | Add an append-only `runs.log` (prereg sha, script sha, start time) as in batch1 v2. |
| 1.2 | Script-hash check | **NOT SUPPORTED** | `require_prereg` (`study_catalyst_w5.py:210-219`) checks only the protocol hash. The recorded `script_sha256_at_write` is `685c2712…`, but the current script is `272e39d0…` (mtime 04:22, **after** the prereg). The 04:29 results were produced by post-prereg code. My re-run reproduces them exactly (84/84 cells, summary identical), so the results match the current code, not the code that was registered. | Check the script sha or log it per run. Re-register as v2 (see 1.5). |
| 1.3 | Trade-through fills | **PARTLY (n/a for most entries)** | There are no limit (E3) entries: E2 is the next open and E1 is a buy-stop at `tick_up(high)` that fills on a **touch** (`h1 >= entry_ref`, `:299`). The same-bar stop comes first. A gap through the stop fills at the open (`:338-339`), which is correct. | Optional: buy-stop fill at `high >= stop + 1 tick`. |
| 1.4 | `tier_costs` as the total cost | **CONFIRMED** | `tier_cost_arrays` uses `LEDGER.tier_costs` (statutory plus slippage, `snipe_ledger.py:131-141`), applied once per side (`:419, :444`). | none |
| 1.5 | §M rule 3: 1.25–1.8 ADR structural stops | **NOT SUPPORTED** | The code uses `np.maximum(entry − X·ADR, L·0.9985)` (`:790-796`, ranker `:1198`). That is a cap on width, the same defect as Batch 1, and the prereg text for ARM1/2 says `min(…)`. Probe (`scratchpad/probes/w5_stop_probe.json`): **events** in ARM1/ARM2 get ≈X ADR (the day-1 low is far away). **Controls get a median 0.38–0.44 ADR stop (E2), 85–88% under 1 ADR, with 44–50% stopped on day 1**, against 3–26% for events. **ARM3_DEP 1.25 and 1.8 are the same cell**: the event median is 0.82 ADR in both, 65.5% under 1 ADR, so the stop axis collapses. The ranker stop is under 1 ADR 42% of the time. | Use `np.minimum` (a floor on width) everywhere; set the control stop at the event's ADR width; re-register as v2 and re-run. |
| 1.6 | 21 "LIFT ONLY" cells | **NOT SUPPORTED: artefact** | The R-lift is mostly control R being inflated by tight stops: E2 control means run −0.45 to −0.87R, against E2 event means of −0.01 to −0.44R. LIFT ONLY concentrates where the gap is widest: 17 of 42 E2 cells (control stop ~0.4 ADR) against 4 of 42 E1 cells (control stop ~0.93 ADR). Where the denominator does not depend on stop width (ADR units), lift shrinks or flips: e.g. `ARM2_EP_BURST|E2|1.25adr|hold10` has R-lift +0.42 [0.14, 0.71] but ADR-lift −0.10. **Absolute net R is negative in 83 of 84 cells**; the one positive cell, ARM3_DEP E1 1.5 hold20 at +0.026R, has a CI of [−0.34, +0.39]. | Re-run with ADR-matched control stops. Report ADR-lift with a CI. |
| 1.7 | Matched random controls | **PARTLY** | K=80 per event, same date and tier (`:850-889`). The comment says "not in signal", but `cand_j` **does not exclude signal names**. An empty fill appends `0.0` R (`:856, :888`), which biases the control toward 0. The stop width is not matched (1.5). | Exclude same-day signal names; skip empty draws; match the stop in ADR. |
| 1.8 | Clustered CIs | **CONFIRMED (approximate)** | Cameron–Gelbach–Miller V_d+V_s−V_i from three bootstraps, then a normal interval (`:464-517`). This is a legitimate two-way estimator; the p-values come from the CI-implied SE. | Label it "CGM two-way, normal approximation". |
| 1.9 | BH-FDR | **PARTLY** | BH runs over cells with n≥30 only (`:942`); all 84 qualify here, so no harm this run. APOLLO, the ranker and PEAD are outside the family. | Run BH over every declared cell, including APOLLO. |
| 1.10 | Verdict labels per the prereg wording | **CONFIRMED (literal)** | `verdict_for` (`:541-568`) matches the prereg text. Cells with a positive R-lift CI but negative ADR-lift and n≥100 fall to NO EDGE SEEN, as worded. | none (but 1.6 voids the inputs) |
| 1.11 | §M rule 1: coverage windows on the 4,218-event backfill | **PARTLY** | It uses `ep_earnings_merged.jsonl` via `SC.load_calendars`. My count shows events every month from Oct-25 to Oct-26 within the window (e.g. Dec-25 33, Jan-26 645, May-26 1,906). It never reads `feed_registry.json`. Board meetings start 2025-12-31 (`BM_COVER_FROM`), so APOLLO implicitly starts 31-Dec. | Read coverage from the registry; state the windows in the report. |
| 1.12 | §M rule 3b: EMA/swing trails | **NOT SUPPORTED** | Only hold5/10/20, X4 and X5 exist. X5 still ratchets to the prior-day low from day 2 (`:384-388`). | Add EMA21 and swing-low trails. |
| 1.13 | §M rule 4: 10–20 session holds | **CONFIRMED** | hold10 and hold20 are in every arm; the PEAD table compares them. | none |
| 1.14 | §M rule 5: in-family ranking | **PARTLY** | The score is z-scored within each arm (`:1163-1242`), but it is a fixed composite evaluated in-sample on the full window: no split, no CI, n_q1 = 13 for ARM1. It uses the defective stop (1.5). | Use a time split and a CI, and label it exploratory. |
| 1.15 | DPC 6 (burst → EP TRIGGER_READY) | **CONFIRMED (round 1, 3.7)** | `archetypes.py` is now being edited by another agent. | in-flight elsewhere |
| 1.16 | **APOLLO rule: what and registered?** | **What:** the FABLE_REVIEW §6 #8 two-way pre-results rule. With RESULTS_AHEAD ≤ 2 sessions, HOLD_THROUGH at reduced size if the decline is BETA_FLUSH/RETAIL_SHAKEOUT and the footprint is not DISTRIBUTION, else EXIT_BEFORE, then RE_ENTER on a day-1 reaction above AVWAP. **Registered: PARTLY.** It is only ARM5 inside the W5 prereg (policies listed, **no metric, CI or verdict rule**). It is **not** in `registry.py` or `feature_registry.json` (0 hits). | See 1.17–1.18. | Add a registry entry (UNTESTED) and a prereg'd verdict rule. |
| 1.17 | APOLLO tested | **NOT SUPPORTED** | (a) The sample is every liquid stock-session with results in 1–2 sessions, not positions in a decline: 4,092 of 4,368 are labelled BETA_FLUSH because the label is `idio_adr > −1` (`:1034`), which includes gainers. (b) Hold-through stops fill **at the stop even on a results gap-down** (`:1062-1065`), which is optimistic. (c) The re-entry uses `c>prev & c>o`, not AVWAP (`:1084`), and **adds R from two trades with different risk units** (`:1095`). That is how MIXED shows +0.947R. (d) There are no CIs, halves or FDR, and the verdict word "HOLD_ALL_SUPERIOR" is not in the ladder. Even so, its own result says the selective rule is **worse** than hold-all (−0.0145R). | Re-design the arm (remaining work, W5 item 6). |
| 1.18 | APOLLO wired into copilot | **PARTLY / unsafe** | `copilot.decide` (`:769-802`) now **removes STOP_BREACH exits** and returns HOLD_THROUGH for flush labels with results ≤2 sessions away. But (a) the "reduced size" is not implemented: `qty_action` is None for HOLD_THROUGH (`:878`); (b) there is no AVWAP re-entry; (c) **there are no tests** (0 hits for HOLD_THROUGH / EXIT_BEFORE / UNSELLABLE / TIME_STOP in any test file); (d) it is wired against the study's own verdict. | Gate it behind the registry (display-only) until the arm is re-run; implement SELL_HALF and add tests. |

**Safe to build on? No.** The stop/control geometry voids every lift verdict, the code drifted after the prereg, and APOLLO is neither validly tested nor safely wired.

## 2. RB_LANES + EGE_W7 (`web/tools/lanes.py`, `snipe_ledger.py`, `copilot.py`, `guardrails.py`, `tools/testlab/portfolio_sim.py`)

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 2.1 | Frozen pre-session decisions keyed (session, symbol, lane, version) | **PARTLY** | The key format is right (`lanes.py:format_ledger_key`). But the file is **overwritten on every call**: there is no exists-check or hash, `created_at` is hard-coded `"{session}T08:45:00+05:30"`, and nothing enforces "before 09:15". **No caller outside `test_lanes.py`**; `design/data/decisions/` holds no `decisions_*.json`. | Make it write-once with a real timestamp; wire it into the nightly. |
| 2.2 | Forward paper ledger resolves next sessions; auto-demotion | **NOT SUPPORTED** | There is no ledger file or resolver. `check_auto_demotion` only reads a `trade_history` the caller passes in, and no caller exists. | Build `lanes_ledger.jsonl` + a resolver via `snipe_ledger.resolve_trade`. |
| 2.3 | No lane lights ACT or size > 0 before the registry gate | **CONFIRMED (fail-closed, by accident)** | `can_act_for_lane` calls `RG.can_act(feature_id)`, which needs PROVEN plus machine checks. None of the five feature ids (`f17_leader_n10`, `f11_insider`, `f12_deals`, `washout`, `ep`) is in the registry, so it is always False. Lane rows carry no size. In `decisions.py`, CONTRADICTED gets size 0 and stale inputs are never actionable (`:700-718`). | Register the ids as UNTESTED so the gate is explicit. |
| 2.4 | Lane configs follow §M | **NOT SUPPORTED** | All five lanes use E2 + X5 + horizon 5 (`lanes.py:52-110`), against §M rules 3/4 (10–20 sessions, ≥1.25 ADR stops, no day-2 choke). F17_LEADER_N10 and EP are labelled HISTORICALLY_STUDIED on studies that round 1 (Batch 1) and this audit (W5) found invalid. | Re-version after the re-runs. |
| 2.5 | snipe_ledger E3 trade-through parity | **CONFIRMED** | The fill needs `o1 < entry or l1 <= entry − 0.05`, and an H==L locked day never fills (`snipe_ledger.py:245-262`); the test passes the touch/through/gap/locked cases. Minor: a gap open **below the stop** returns `void 'no risk distance'` instead of booking a loss. | Book it as a stop at the open. |
| 2.6 | Copilot (a) day-3 time stop in `decide()` | **CONFIRMED (untested)** | `copilot.py:757-765` (LP_TIME_STOP_DAY=3, 0.5R). No test. | Add a test. |
| 2.7 | Copilot (b) two-way pre-results rule | **PARTLY** | See 1.18. | — |
| 2.8 | Copilot (c) lower-circuit lock → UNSELLABLE | **CONFIRMED (untested)** | `:767, :794-795, :831-832` use the H==L heuristic, not the new price-band feed. No test. | Add a test; use price_bands when consumed. |
| 2.9 | Copilot (d) ADD_BACK / RE_ENTER bypass closed | **NOT SUPPORTED in production** | `decide()` checks `f.get('cooldown_active')` and `f.get('can_act') is False` (`:809-814`), but **`analyze()` never puts either key in `facts`** (`:1057-1068`), so RE_ENTER/ADD_BACK still fires. `guardrails.strict_cooldown` defaults to False and is absent from `config/risk.json`, so the reclaim still lifts the cooldown. | Populate both facts; set strict_cooldown (owner OK). |
| 2.10 | Sim: ULTRA_HIGH 2% / 12% / 8, sleeve 4% at 0.25× | **CONFIRMED** | Probe: `Limits.from_config(profile='ULTRA_HIGH')` → risk 2.0, heat 12.0, max 8, 4 entries/day, sleeve 4.0% at 0.25×, ADTV cap 2%, MDVT ≥ ₹1 Cr. The main heat is carved as 12−4 = 8% (`portfolio_sim.py:241`). | none |
| 2.11 | Sim: cash binding | **CONFIRMED** | `cash_shares` from live cash (`:270-279`); the probe shows `binding='cash'` on the 3rd position. The `cash_limit` duplicate key is redundant. There is no test of the label. | Add a test. |
| 2.12 | Sim: correlated-cluster caps, one exposure per symbol | **PARTLY** | Theme/event caps of 2 and `already_open` exist (`:250-255`) but are hard-coded, not per profile. **No tests.** | Add tests; read the caps from the profile. |
| 2.13 | Sim: overnight event-gap limit | **NOT SUPPORTED (vacuous)** | The check `shares·entry·15% > capital·15%` reduces to notional > capital, which cannot happen under cash binding. Probe: 3 event positions at 99.7% notional passed. It uses a fixed 15%, not the profile's 8/12/20%, and no aggregate. Gap fills resolve at the stop, not the open (no open column). | Aggregate the gap scenario vs the profile `gap_scenario_pct`. |
| 2.14 | Loss-lock report per profile | **PARTLY** | `profile_loss_report` gives drawdown and bindings only; there are **no loss locks applied or reported**, no gap-loss, and no entries/week cap. | Apply `loss_locks` and report the hits. |
| 2.15 | Kelly off | **CONFIRMED** | `kelly_cap` must be None (`:83-84`). | none |

**Safe to build on?** `snipe_ledger` E3 parity and the sim's ULTRA/cash sizing: **yes**. `lanes.py`, the copilot gates and the W7 risk controls: **no**.

## 3. EGE_W2 + RB_OPS (`tools/feeds/*`, `web/tools/nse_holidays.json`, `stamps.py`, `refresh_all.py`)

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 3.1 | Nightly fno_symbols refresh | **NOT SUPPORTED: silent no-op** | `fno_symbols_feed.py` has **no `if __name__ == "__main__"`** (0 hits). `refresh_all` runs it **twice** (`fno_symbols_step` plus the W4A list): each run exits 0 in 1 s and does nothing. `fno_symbols.json` is still **2026-09-16 00:38**, and the 05:28 check_feeds says `fno_symbols: MISSING (feed never ran)`. | Add a CLI entry; remove the duplicate run; assert the file mtime moves. |
| 3.2 | Price-band feed replacing the H==L heuristic | **NOT SUPPORTED** | `price_bands.py` has the same missing `__main__` (it ran 2 s, exit 0, no output). **No consumer**: `study_candidates.py:210`, `snipe_ledger.py:250` and `copilot.py:767/1056` still use H==L. | Add the CLI; consume it in the lock logic. |
| 3.3 | Corp-action ex-date feed | **NOT SUPPORTED** | `corp_actions.py` has no `__main__` and no consumer. | Same. |
| 3.4 | Surveillance age check < 5 days + ASM-1 0.5× cap | **PARTLY** | `check_surveillance_age` only **logs** a WARNING (`refresh_all.py:152-165`); the result is discarded, not shown in freshness or the UI, and not enforced in replays. `surveillance_gate.surveillance_size_cap` (0.5× ASM-1 non-F&O) **has no consumer**. | Surface the stale state; apply the cap in `size_decision`. |
| 3.5 | Other W2 feeds (AMC, NSDL FPI, SLB, MWPL, IPO subscription, earnings-content parser) | **NOT SUPPORTED** | No files in `tools/feeds/`. The earlier W2 part 1 (Haiku, 00:30) built index_history, participant_oi, fiidii_cash, fo_ban and index_events. | Build them or strike them from the node title. |
| 3.6 | Coverage + lag per feed in `feed_registry.json` | **PARTLY** | `asof`, `row_count` and `max_lag_days` are recorded. Coverage start is only in free-text notes. The 4 new feeds have no entries. | Add `coverage_start`. |
| 3.7 | 2027 holidays + fail-safe | **PARTLY** | The fail-safe warning path exists (`stamps.py:8-15`) and is tested. But the 2027 list is "projected", **not NSE**, and holds **3 weekend dates** (2027-08-15 Sun, 10-02 Sat, 12-25 Sat). Its presence also **disables the warning for 2027**. | Mark it `2027_projected` (warn), replace it when NSE publishes. |
| 3.8 | Order features → … → structure → presence → decisions → lanes → ledger | **NOT SUPPORTED** | The actual order is W2-wire (features → archetypes → theme_tells → event_guard → **presence**) → **structure** → readings → build_setups → top-movers → copilot → **snipe ledger** → **decisions** (`refresh_all.py:398-418`). **Lanes are absent**, the ledger runs **before** decisions, and structure runs after presence (presence cannot use structure's T1b/T3; see round 1, 3.4/3.5). | Add a lanes step after decisions, then the lane ledger; add an order test. |
| 3.9 | A failed step shows STALE/FAILED, never "no opportunities" | **PARTLY** | A whole-run failure triggers rollback + `write_failure` (OK). A failed decisions step calls `_write_degraded_decisions` (`:167-181`), which writes `run_status:'BUILD_DEGRADED'`, but **the UI parser accepts only OK/STALE/FAILED** (`web/src/lib/decisions.ts:5,59,65`), so it renders "decision record: not built", not "degraded". It also **relabels the old rows with today's session** (`doc.update({'session': E…})`). Non-fatal structure/presence failures keep the previous file, and decisions.py flags stale sources (Likely; not exercised). | Add BUILD_DEGRADED to the TS parser; clear the rows or keep the old session. |
| 3.10 | `'charmap'` crash fixed | **NOT SUPPORTED in code** | The crash was the parent `log()` → `print()` on cp1252 stdout of a `�` from `errors='replace'` decoding (`refresh_20261030.log:335`). `refresh_all.py` has **no `sys.stdout.reconfigure`** and sets no `PYTHONIOENCODING` for children; only `notify.py:622` reconfigures. It works now **only because of the env var**. | `sys.stdout.reconfigure(encoding='utf-8', errors='replace')` in main, plus the child env. |
| 3.11 | Auction-aware footprint refresh | **Unverified** | `footprint_build.py` runs in W4C; 30-Oct run 1 crashed there (traceback at `refresh_20261030.log:198`). | Check refresh b's outcome (§6). |

**Safe to build on? No** for the feeds (silent no-ops) and the ordering. The stamps fail-safe code and the rollback path are yes.

## 4. RB_UI_SCREENS + RB_UI_LAB_EVIDENCE (`web/src/*`, `web/public/data/lab_provenance.json`)

| # | Claim | Verdict | Evidence | Fix needed |
|---|---|---|---|---|
| 4.1 | Nothing removed or hidden vs w7 | **CONFIRMED (Likely)** | Round 1: w7 vs w8 panel-ids are identical on 12 tabs. After w8 (04:18–04:20) only RADAR (04:39–04:44) and the lab test changed. RadarScreen still renders ThemeTells, Seismograph, Lifecycle, Treemap and Detail, plus the new RRG section. LAB still has ledger dumbbells, brake, pullback map, registry and doors. | none |
| 4.2 | F3 K3/K4 (structure.json flow/shape) on FLOW, COMMAND, MAP, RADAR, TODAY, HOLDINGS, drawer, LAB | **NOT DONE** | `formatK3Flow` and `formatK4Shape` (`lib/finetune.ts:253,343`) are **imported nowhere**. `structure.json` now exists (05:11, 638 stocks, `fireRates`, `tooLoose=[]`), but the only UI mention is LAB's **hard-coded** "awaiting structure.json from EGE_W3" (`LabScreen.tsx:246`). | Wire K3/K4; LAB reads fireRates/tooLoose. |
| 4.3 | F4 DPC 6 surfaces ("Results-day burst") | **NOT DONE** | 0 hits for "Results-day burst". The EP day-1 label map (`lib/archetypes.ts:147`) has no `EP_BURST` key, so a burst EP shows "reaction day". | Add the EP_BURST word on EP, COMMAND and SETUPS. |
| 4.4 | F5 K6 study stamps (MARKET, FLOW, TODAY F17, EP F11/F12, SETUPS) | **NOT DONE** | `formatK6Study` is unused; stamps appear only in the LAB studies table. | Wire them after the studies are re-run. |
| 4.5 | F6 K5 lane ledgers (LAB ladder, SETUPS, COMMAND/EP/IPO headers, TONIGHT frozen stamp) | **NOT DONE** (LAB ladder hand-typed) | `formatK5LaneLedger` is unused, and no lane ledger exists (2.2). | Blocked on RB_LANES. |
| 4.6 | F7 Presence v2 (6-segment bar, sequences, auction hover); weight line | **PARTLY** | The weight line reads `presence_weights.json` fitDate (`CommandScreen.tsx:119`). There is no 6-segment bar and no QUIET_COIL / POST_WASH / DISTRIB_STREAK anywhere in `web/src`. | Build the bar from the presence dims. |
| 4.7 | F8 RADAR RRG | **PARTLY / misleading** | `RadarRRG.tsx` shell. The builder emits no `rrg[]` (0 hits in `cluster_radar.py`). The calm line is **hard-coded "has 0"** while `cluster_radar.json` holds **60** sessions of history. | Compute the count, or say "builder field not built"; add the rrg builder. |
| 4.8 | LAB numbers trace to saved files | **PARTLY** | Second-reader probe (`scratchpad/probes/prov_probe.py`): WASHOUT, PAYOFF and ROUTER metrics match their files. **BATCH1 `results.json` + `prereg.json` no longer exist** (renamed `_v1` at 04:59 by the Batch 1 rework), so the row shows superseded v1 counts. **PA_DIALS** prereg sha `ab726a…` and protocol `83ce98d…` are superseded (the current embedded hash is `935de9c6…`). **9 lane rows have no source file at all** (e.g. EARNINGS_REACTION "paper n 80, −0.07 [−0.15, 0.01]"; WASHOUT "−1.0 [−1.06, −0.94]"). Feed chips "OK (30-Oct)" and the answer line are **literals**, not read from `feed_registry.json` or the ledger. There is no CATALYST_W5 row. | Regenerate provenance from the files; lanes show "no ledger yet". |
| 4.9 | Second-reader test | **FAILS** | `vitest run`: **1 failed / 208 passed** (`lab_provenance.test.ts` BATCH1: file missing). The test does not check prereg hashes, PA_DIALS or lane rows. | Point it at v2 files; check hashes and every key_path. |
| 4.10 | `npx tsc --noEmit` | **CONFIRMED** | exit 0. | none |

**Safe to build on?** The tab structure and the F0–F2 base are yes. F3–F8 are **not built**, and the LAB evidence is not yet traceable.

---

## 5. Full suite: `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/intraday`

Own run 05:27–06:08 (concurrent with refresh b and other agents): **7 failed, 1,478 passed, 2 skipped** (40 min). Note: the scratchpad output file also holds a second summary block (6 failed / 1,423 passed / 27 min). *Likely* this is interleaved console output; the 7/1,478 block is the complete one.

| Failing test | Cause | Node |
|---|---|---|
| `test_w3_snipes.py::test_exit_dates_use_the_session_calendar_then_holidays_then_weekdays` (`:709`, `TypeError` on note None) | The 2027 holiday list now exists, so `session_after('2026-12-31', 3)` no longer returns an "inexact" note. | **RB_OPS** (2027 holidays). Fix the test or mark 2027 as projected (RB_OPS 5). |
| `test_w6_positions.py::test_calendar_skips_holidays_and_weekends_and_trusts_known_sessions` (`:314`) | Same: it expects `('2027-01-01', False)` (inexact); it now gets True. | **RB_OPS** |
| `test_study_washout_w5a.py::test_ledger_mode_matches_snipe_ledger_limit_connors` (`:186`) | The harness runs `fill="touch"`, but `snipe_ledger` limit/E3 is now trade-through, so parity breaks (77 cases). | **RB_LANES** (2.5): update the test to the trade-through fill. |
| `test_auction_close.py::test_on_disk_footprint_strips_carry_no_ls_on_any_fno_row_after_the_switch` | 60 post-switch F&O rows still carry LS (e.g. MPHASIS 2026-08-03). Round 1 counted 12,505. Footprint files were rewritten at 05:15, and refresh b's footprint step failed (§6). | **RB_OPS** (c) auction-aware footprint refresh; partly a race with the running refresh. |
| `test_ege_w0_profiles.py::test_size_ultra` (`:179`) | `risk_profile.size` now relabels binding `'capital'`→`'cash'` (`risk_profile.py:198-199`, the cash-binding change); the test expects `'capital'`. | **In-flight elsewhere** (Haiku risk_profile pinning), but triggered by the **EGE_W7** cash label. |
| `test_ege_w0_profiles.py::test_aggressive_sizing_is_identical_to_the_old_inline_arithmetic` (`:247`) | Same label change. | **In-flight elsewhere** / EGE_W7 |
| `test_structure.py::test_registry_holds_every_w3_detector_as_untested_and_can_act_refuses_them` (`:832`) | The on-disk registry lacks the W3 detectors: run `python web/tools/registry.py --sync-w3`. | **In-flight elsewhere** (structure agent; EGE_W3) |

Node-specific files on their own (`test_lanes`, `test_w6_copilot`, `test_w6_risk_guardrails`, `test_refresh_w2`, `test_feeds_w2`, `test_study_catalyst_w5`, `test_testlab`, `test_ege_w0_limits`): **182 passed**. Green, but they do not exercise the defects above: lanes are unwired; there are no tests for copilot HOLD_THROUGH / UNSELLABLE / TIME_STOP / cooldown facts; no W7 cap tests; and the feed tests call `run()` directly, so the missing `__main__` is invisible.

## 6. Nightly refresh 2026-10-30 (`refresh_20261030_b.log`)

**State at 06:09 IST: still running** (started 05:27:08; now in the `structure` step). I did not run it.

- No charmap crash so far. Assumption: it was launched with `PYTHONIOENCODING=utf-8`; the code is still unfixed (3.10).
- The new feeds `fno_symbols`, `price_bands` and `corp_actions` each "exit 0" in 1–2 s and do nothing (3.1–3.3). check_feeds reports them as `MISSING (feed never ran)`.
- **footprint files, rs quality and features FAILED** with `PermissionError [WinError 5]` on `os.replace(tmp, …)` into `web/public/data` (log lines 188–237). The same three failed in run 1 at 01:43. *Likely* cause: a Windows file lock from a reader holding the files open (the 4173 preview server, or **my concurrent pytest run**, which reads `footprint/*.json` and `features.json`). I cannot tell them apart; treat my run as a possible contributor. All three are non-fatal, so **presence ran and stamped `as_of 2026-10-30` on top of the previous `features.json`/footprint files**: a fresh stamp over stale inputs (RB_OPS, 3.9).
- To settle: read the log end for `=== done` or `FAILED`/`ROLLED BACK`, and check that `decisions.json` `run_status` is STALE (it should be, because features is behind).

## 7. Commands run (own runs)

- `python scratchpad/probes/w5_stop_probe.py`: re-ran `study_catalyst_w5.run()` with RESULTS/REPORT paths redirected to the scratchpad and `simulate_trades` wrapped. The summary is identical to the repo's, 0 differing cells. Stop widths are in 1.5.
- `python scratchpad/probes/sim_probe.py`: ULTRA_HIGH limits, a 3-event gap-limit probe, and `profile_loss_report` keys.
- `python scratchpad/probes/prov_probe.py`: second-reader check of `lab_provenance.json` against the source files and prereg hashes.
- `sha256sum tools/testlab/study_catalyst_w5.py` → `272e39d0…` (prereg recorded `685c2712…`).
- `cd web && npx tsc --noEmit` → exit 0; `npx vitest run` → 12 files, **1 failed / 208 passed** (BATCH1 provenance).
- Full Python suite `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/intraday -p no:cacheprovider --basetemp design/agent_briefs/_pyt_audit3` → 7 failed / 1,478 passed / 2 skipped (§5). Node-specific subset (basetemp `_pyt_audit3b`) → 182 passed.

## 8. Remaining work per node (Haiku-executable; each item has a done-test)

### EGE_W5
1. `study_catalyst_w5.py:790-796` and `:1198`: replace `np.maximum(entry − X*adr, structural)` with `np.minimum(...)` for every arm/stop (ARM3 1.5: `np.minimum(entry − 1.5*adr, min(l, day1_low))`). Done: a probe shows every event stop width ≥ X ADR (min ≥ X − 0.01).
2. Controls (`:850-889`): set the control stop = `c_entry_ref − w_ev * c_adr`, where `w_ev` = the event's stop width in ADR. Exclude names in that date's signal set from `cand_j`. Skip a draw with no fill instead of appending 0.0. Done: the control median stop width equals the event's within 0.05 ADR.
3. Add exit rules `EMA21_TRAIL` and `SWING_LOW_TRAIL` (stop = max(stop, EMA21 or the lowest low of the last 3 bars) from day 3; no day-2 choke) in `simulate_trades` and the arms. Done: a new unit test on a synthetic path.
4. `require_prereg`: write `design/data/catalyst_w5/runs.log` (one line per run: prereg sha, script sha, start ts) and refuse if the script sha differs from the prereg unless `--allow-code-drift` is given (which is logged). Done: a test that tampers the script sha → RuntimeError.
5. Rename the current files to `prereg_v1.json`, `results_v1.json`, `report_v1_superseded.md`. Write `prereg_v2.json` (version field, the 1–3 changes, "v1 outcomes seen" disclosure). Run `--run`. Regenerate the report. Done: `results_v2.json` with stop widths per cell plus ADR-lift CIs.
6. APOLLO arm: sample only positions with ≥1 ADR idio decline over 3 sessions into results. The hold-through stop fills at `min(open, stop)` on the bar. Re-entry needs `close > AVWAP(day-1)`. Report each policy as R of the original risk unit (no summing). Add a CGM CI, halves and BH; register the verdict rule in the prereg. Done: an apollo section with CIs per policy and label.
7. BH over all declared cells, APOLLO policies included. Done: q-values present for every cell.
8. Copilot: until 6 is done, make HOLD_THROUGH display-only (keep STOP_BREACH in `ex`, add a note), or implement `action='SELL_HALF'` for HOLD_THROUGH. Add a registry entry `pre_results_two_way` status UNTESTED. Done: tests in `test_w6_copilot.py` for HOLD_THROUGH, EXIT_BEFORE, UNSELLABLE and TIME_STOP.
9. Append a MODEL_WORK_LOG line; mark EGE_W5 IN_PROGRESS (not DONE) in `build_graph_v2.json`.

### RB_LANES
1. `lanes.write_frozen_pre_session_decisions`: refuse if the file exists (raise FileExistsError); set `created_at` = real IST now; refuse when now ≥ 09:15 IST on `session` unless `replay=True` (which is logged in the doc); store the file sha256 in an append-only `design/data/decisions/lanes_index.jsonl`. Done: tests for overwrite refusal and the late-write refusal.
2. New `lanes_ledger.jsonl` + `resolve_lane_ledger(session)` using `snipe_ledger.resolve_trade(fill_mode=lane.entry_mode, rule=lane.exit_rule)`, keyed `session|symbol|lane|version`; feed `check_auto_demotion` from it. Done: a fixture test resolving 2 sessions forward.
3. `refresh_all.py`: add `lanes_step(E)` after `decisions_step` (candidates = decisions.json rows grouped by lane), then the lane-ledger resolve. Done: an order test in `test_refresh_w2.py`.
4. `registry.py`: add UNTESTED entries for `f17_leader_n10`, `f11_insider`, `f12_deals`, `washout` and `ep`. Done: `can_act_for_lane` stays False and the reason says UNTESTED.
5. `copilot.analyze` facts: add `cooldown_active` (from `guardrails.cooldowns(...).active`, matching the symbol and active) and `can_act` (`registry.can_act` for the position's setup feature). Done: a test that a reclaim during cooldown gives HOLD, not RE_ENTER.
6. `config/risk.json guardrails.strict_cooldown: true`: **owner decision**; ask first.
7. Update `tools/testlab/test_study_washout_w5a.py::test_ledger_mode_matches_snipe_ledger_limit_connors` to compare the trade-through harness mode with the ledger (it now fails 77 cases on touch vs trade-through).
8. `snipe_ledger` E3: when `o1 <= stop`, return a stop exit at `o1` instead of a void. Done: a unit test.
9. Lane configs: after the W5/Batch1 v2 re-runs, set exit/horizon to the tested version (hold10/20 or the trail) and bump the version. Done: lane versions cite a results file.

### EGE_W7
1. Gap limit: compute the aggregate gap loss = Σ over open positions with `event_date` within the next session(s) of `shares*entry*profile.gap_scenario_pct/100`; skip the entry if that sum plus the new position exceeds `capital*profile.gap_scenario_pct/100`. Done: a 3-event probe skips the 3rd under ULTRA.
2. Loss locks: apply `profile.loss_locks` (day/week/month/peak) in `simulate` (block new entries while locked) and count hits per profile in `profile_loss_report`. Done: a test with a −5% day under ULTRA → lock hit 1.
3. Enforce `entries_per_week`; read the cluster caps from the profile (default 2). Done: tests.
4. Tests for `already_open`, `theme_cluster_cap`, `event_cluster_cap`, `binding=='cash'` and `profile_loss_report` keys.
5. Remove the redundant `cash_limit` cap key.
6. Settle the binding label: `risk_profile.size` returns `'cash'` where `test_ege_w0_profiles.py:179,247` expect `'capital'`. Pick one word (the acceptance says `'cash'`) and update the tests. Coordinate with the in-flight risk_profile agent.

### EGE_W2
1. Add `def main(argv=None)` + `if __name__ == "__main__": sys.exit(main())` to `fno_symbols_feed.py`, `price_bands.py` and `corp_actions.py`, calling `run()` and returning 0 / 2 (FAILED) as fo_ban.py does. Done: running each script updates its `.meta.json`; `fno_symbols.json` mtime is today; the registry has the 4 entries.
2. Consume `price_bands.jsonl` in the lock logic (`study_candidates.py:210`, `snipe_ledger.py:250`, `copilot.py:767/1056`), falling back to H==L when missing. Done: a fixture test with a 5%-band upper lock.
3. Consume `corp_actions.jsonl` in the quarantine (split/bonus ex-date → void the window). Done: a fixture test.
4. Apply `surveillance_gate.surveillance_size_cap` in `decisions.size_decision` / snipes sizing. Done: a test that an ASM-1 non-F&O name gets 0.5× shares.
5. Add `coverage_start` to the registry entries.
6. Remaining feeds (AMC portfolios, NSDL FPI, SLB, MWPL, IPO subscription, earnings content): build them or remove them from the EGE_W2 title (**owner/orchestrator decision**).

### RB_OPS
1. `refresh_all.main()`: first line `sys.stdout.reconfigure(encoding='utf-8', errors='replace')`; in `run()` pass `env={..., 'PYTHONIOENCODING': 'utf-8'}`. Done: a test that monkeypatches stdout to a cp1252 TextIOWrapper and calls `log('�')` without error.
2. Remove the duplicate fno_symbols run (keep one).
3. Add the lanes step (RB_LANES 3); the order is decisions → lanes → lane ledger.
4. `web/src/lib/decisions.ts`: add `"BUILD_DEGRADED"` to RunStatus/RUN and classify it as `degraded`. `_write_degraded_decisions`: keep the old `session` and set `expected_session=E`, or set `rows=[]`. Done: vitest + pytest.
5. `nse_holidays.json`: rename the key to `"2027_projected"` (so `is_trading_day` warns) and remove the weekend dates; replace it with the NSE circular in December. Done: the existing test is updated.
6. Write the surveillance staleness into `freshness.json` so the honesty line shows it.
7. Update `test_w3_snipes.py:709` and `test_w6_positions.py:314` for the 2027 decision (projected = still flagged inexact).
8. A non-fatal step that fails (features, footprint) must mark downstream stamps (presence, decisions) STALE, not fresh. Add a retry with backoff to `w4c_common.write_json` for the `PermissionError` on `os.replace`. Done: a test where features fails → the presence `_meta` carries `inputs_stale`.

### RB_UI_SCREENS
1. F3: read `structure.json` (a new loader in `lib/`) and render `formatK3Flow`/`formatK4Shape` on FLOW (shape column), COMMAND rows, MAP hover, RADAR (short-covering tag), TODAY hover, HOLDINGS and the drawer. LAB detectors read `fireRates`/`tooLoose`. Done: a capture shows the chips with PIT dates; no "awaiting structure.json" text.
2. F4: `lib/archetypes.ts:147` adds `EP_BURST: "Results-day burst"`; the same word on COMMAND and SETUPS. Done: ATHERENERG 26-Oct and ACUTAAS 27-Oct replays.
3. F5/F6: wait for the re-run studies and the lane ledger, then wire K6/K5.
4. F7: a 6-segment presence bar from `presence.json` dims + sequence word.
5. F8: add an `rrg[]` builder in `cluster_radar.py`; the calm line computes the session count from `history.dates`.

### RB_UI_LAB_EVIDENCE
1. Regenerate `lab_provenance.json` from the files: Batch 1 → `results_v2.json`/`prereg_v2.json`; PA_DIALS → the current prereg hash; add a CATALYST_W5 row only after the v2 re-run. Lanes: `paper_n`/`mean_r` only from a ledger file with `source_file`+`key_path`, else `null` with the note "no lane ledger yet".
2. LAB: feeds strip from `feed_registry.json`; detectors from `structure.json`; the answer line computed from the provenance/ledger.
3. Extend `lab_provenance.test.ts`: every study's `prereg_sha256` equals the file's embedded hash, every metric has a key_path that resolves, every lane with a number has a source. Done: vitest green.

## 9. Top defects, in priority order

1. **W5 control stop geometry**: controls run at a median ~0.4 ADR vs ~1.5 ADR for events, so every "LIFT ONLY" is an artefact; absolute net R is negative in 83 of 84 cells.
2. **Three nightly feeds are silent no-ops** (no `__main__`); `fno_symbols.json` is still 16-Sep, which auction.py depends on.
3. **APOLLO is wired into the live copilot** (it drops STOP_BREACH exits) with no size cut, no tests and no valid evidence.
4. **The copilot cooldown/registry gate is inert** (the facts never carry `cooldown_active`/`can_act`).
5. **`lanes.py` is unwired, overwritable and has no ledger**; refresh order has no lanes and runs the ledger before decisions.
6. **BUILD_DEGRADED is not understood by the UI**; the degraded writer relabels old rows as today's.
7. **Charmap fix is env-only.**
8. **LAB provenance is stale**: Batch1 files missing (vitest red), PA_DIALS hash superseded, lane numbers unsourced.
9. **W7 gap limit is vacuous; no loss-lock report.**
10. **The 2027 holiday list is a projection with weekend dates, and it disables the stale warning.**
