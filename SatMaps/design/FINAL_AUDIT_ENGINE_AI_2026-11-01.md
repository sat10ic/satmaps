# Final audit, part 1 of 2: engine, AI, proof integrity (RB_FINAL_AUDIT), 2026-11-01

Attribution-ID: `attr-satmaps-final-audit-engine-20261101-001` · Auditor: Claude Opus 5.5 (Claude Code subagent, no delegation). Read-only: no repo code or data was edited. Probes ran from the session scratchpad. Targeted tests only (the full suite was not run; another agent is fixing web/tools and tools/testlab).

**Answer: FAIL on 3 of 5 areas (B, C, E); D fails on process, not on numbers; A passes.** Three blockers: (1) the lane step writes nothing (it targets the session that already closed, gets REFUSED, and the nightly logs OK); (2) the forward ledger books a gap-through stop on day 2 or later at the stop price instead of the open; (3) the registry still holds one PROVEN entry (`regime_flush_strike`), and the REGIME CLOCK badge shows it as "Proven 2021–26, passed the machine gate", which is false. No study numbers were tampered with: every flagged hash mismatch is a protocol hash being compared with a file hash, and 18 of 18 headline numbers match their results files.

Risks: (1) No git, so script drift after a prereg is dated from mtimes and work-log text, not from diffs. (2) The copilot fix (09:40) and any later edits by the concurrent agent have not been through a nightly yet. (3) Checks that read on-disk state (decisions.json, setups.json, freshness.json) reflect the 09:17–09:36 run `refresh_20261030_e`.

---

## 1. Verdict table

| Area | Verdict | Evidence (file:line or command) |
|---|---|---|
| **A. Data truth** | **PASS** (minors m1, m2, m7) | See A below |
| **B. No look-ahead** | **FAIL** (BLOCKER B1) | See B below |
| **C. Fills, costs, sizing** | **FAIL** (BLOCKER B2; MAJOR M1, M2, M5) | See C below |
| **D. Study integrity** | **FAIL on process / PASS on numbers** (MAJOR M3, M4) | See D below |
| **E. AI / model honesty** | **FAIL** (BLOCKER B3; MAJOR M6, M7) | See E below |
| **F. Overall edge** | UNPROVEN everywhere; nothing REJECTED; no confirmations | See F below |

### A. Data truth: PASS

| Check | Verdict | Evidence |
|---|---|---|
| Auction-close rule applied wherever LS / close features are used | **PASS** | `web/tools/auction.py:47-55` (switch 2026-08-03 + `fno_symbols.json`). It is used by `footprint.py:82,178-185,205`, `presence.py:487,608`, `cluster_radar.py:453-455` (auction members excluded from the LS mean, not counted as 0), `theme_tells.py:357`, `snipes.py:208`, `in_play.py:494`, `structure.py:1110`, `study_batch1_catalogue.py:1264-1268`, `study_batch2/3`, `study_catalyst_w5.py:973-975`, `study_payoff_model.py`, `study_router_repl.py:276-289`. `pytest web/tools/test_auction_close.py` → **21 passed** (includes the on-disk footprint check that failed in round 2). Caveats: m1 (membership is today's list for every date) and m11 (legacy Phase-1 scripts `study_candidates.py:189` and `study_presence_pullback.py` compute LS with no mask). |
| Feeds respect `published_at` (`feedlib.rows_as_of`) | **PASS with caveat** | `tools/feeds/feedlib.py:173-198` is correct. Only `web/tools/flow.py:76-89` calls it, and it stamps rows from `date`/`filed_at` first. Studies use their own point-in-time stamps: insider `filed_at` → `eff_session` (`study_batch1_catalogue.py:319-371`), board intimations by timestamp (`study_batch3.py:439-499`, `study_candidates.py:805-831`), deals used from t+1. Caveat m2: **0 rows** carry `published_at`/`first_seen_at` in deals (26,258), insider (10,450), announcements (34,343), fo_oi, price_bands and corp_actions, so a raw `rows_as_of` call on them returns []. |
| Last night's build | **PASS with caveat** | `design/data/rb_vision/refresh_20261030_e.log:476` `=== done … every screen at 2026-10-30; build OK (written by copy: 6 files, not degraded)`. Caveats: `:386` **Position copilot failed (AttributeError)**. The root-cause fix in `refresh_all.py:375-392` has mtime 09:40, after the run, so it is Unverified until the next nightly. The `lanes` step is logged OK but wrote nothing (B1). |
| Stale or stub files in `web/public/data` | **MINOR (m7)** | Probe `scratchpad/fa/stale_probe.py`: every registered screen is at `2026-10-30`. Stale files: `rts_events/histories/metrics/pack.json` as-of **2026-09-18** but stamped `_meta.status OK` (labelled "frozen prototype" in `stamps.py:129-130`); `advisor.json` 10-16; `barfi_15m.json` and `tf_read.json` 10-09; `jlaw_edges.json` 10-26; `positions_copilot.json` asof 10-23 (the copilot failed, so it was not rewritten); `ipo_casebook.json` as_of null; leftovers `features.json.tmp` and `rs_quality.json.tmp` (05:56/06:00, from failed replaces); `lab_provenance.json` from 07:10 is stale (M7). |

### B. No look-ahead: FAIL

| Check | Verdict | Evidence |
|---|---|---|
| `structure.py` property test is real | **PASS** (minor m4) | `web/tools/test_structure.py:768-791`: 44 cut points; each detector's output at t must be unchanged when the future is **truncated** and when it is **scrambled** (prices ×0.3–3, volume ×0.1–20, new OI/basis/LAST). The test is not vacuous: it asserts that 8 detectors fire (`:791`). Ran: 1 passed. Gap m4: the `adr` callable and the `deals` list come from the full series in both variants, so a detector that read ADR or deals after t would not be caught. |
| Presence / decisions / lanes use as-of data only | **PASS** (presence, decisions) | Presence weights are fixed PROVISIONAL constants (`presence.py:64`). `fit_weights` refuses until 20 live sessions exist (`:722-744`), and `presence_weights.json` does not exist. `decisions.json` session 2026-10-30, `stale: 0`. Lanes: see the next row. |
| Lane decisions frozen write-once, with a real timestamp before the session | **FAIL: BLOCKER B1** | The mechanism is right: `lanes.py:193-197` refuses at or after 09:15 IST, `:322-327` uses an exclusive `open(…,"xb")`, `:329-332` writes a sha index, and `created_at` is the real `now`. But `refresh_all.py:315` calls `lanes.run(E)` with **E = the session that already closed** (2026-10-30, run on 1 Nov 09:33), so `LateWriteError` → `lanes.run` **returns** `status REFUSED` (`lanes.py:457-458`) → `refresh_all.py:321` records `note_step('lanes','OK')`. Probe: `lanes.run('2026-10-30', …)` → REFUSED. On disk: `design/data/decisions/` has no `decisions_*.json`, no `lanes_index.jsonl` and no `lanes_ledger.jsonl`. `freshness.json` says `lanes OK`. Also, `lane_candidates_from_decisions` (`lanes.py:435`) matches only lanes named in `SURVIVING_LANES`; decisions uses `EARNINGS_REACTION`/`LEADER_PULLBACK`, so **4 of 5 lanes can never get a candidate** (probe: 9 candidates, all WASHOUT). |

### C. Fills, costs, sizing: FAIL

| Check | Verdict | Evidence |
|---|---|---|
| One fill rule (trade-through E3, same-bar stop first, gap at the open) | **FAIL: BLOCKER B2** | E3 trade-through: consistent (`snipe_ledger.py:245-263`, WASHOUT `tt`, Batch1 `LIMIT_TT`, Batch2 matched the ledger on 189 events, PA_DIALS). Same bar, stop first: consistent (every `resolve_trade` rule checks the stop before the target). **Gap at the open: not consistent.** `resolve_trade` uses `op` on day 1 only; from day 2 the stop prices at `stop` (`snipe_ledger.py:298-300, 311-313, 322-324, …`). Probe: E2, entry 100, stop 95, day-2 open 90 → `exit stop price 95.0, netR −1.05` (it should be about −2.0R). Studies price this at the open (WASHOUT `study_washout_w5a.py:263-265`; catalyst). `portfolio_sim.py:253` calls `resolve_trade` with **no fill_mode (default close/E4), no opens and no tier**. The lane ledger inherits the defect (`lanes.py:397`). Minor m3: the E3 R unit is actual risk in the ledger (`:264-265`) but planned risk in WASHOUT. |
| `tier_costs` is the total cost (no double count) | **PASS** / tiers not applied: **MAJOR M1** | `snipe_ledger.py:128-141` gives the total per side. PA_DIALS splits it as statutory plus slippage and the sum equals the total (`pa_dials/simulate.py:36-37,215`, changelog v3). No study adds a second statutory charge. **But** 7,441 of 7,441 `design/data/snipe_ledger.jsonl` rows have no `liquidityTier`, so every forward trade is costed at the cheapest tier (0.10/0.15 %). Lanes (`lanes.py:397`) and `portfolio_sim.py:253` pass no tier either. Decision capacity tiers (`ge20cr/ge5cr/ge1cr`, `decisions.py:508-510`) are not cost tiers (`ge50cr/10to50cr/lt10cr`). |
| ULTRA_HIGH 2 % / 12 % / 8, sleeve 4 % at 0.25× | **PASS** | `config/risk.json` `risk_profile: ULTRA_HIGH`. `risk_profile.py:76-80`. Probe `RP.load()` → `ULTRA_HIGH 2.0 12.0 8 {'heat_pct': 4.0, 'risk_mult': 0.25}`, `kelly_cap None`. The sizing text "2 % × 0.125" = 0.25 sleeve × the RECOVERY regime multiplier. |
| No lane or card shows ACT or size > 0 before `registry.can_promote` | **ACT: PASS · size: FAIL (MAJOR M2)** | No `ACT`/`BUY` status in any public JSON (grep of 10 screen files). The lane rule is correct (`lanes.py:289`: `size_mult` > 0 only when ACT is allowed). `decisions.json`: 8 rows are sized, all labelled **PILOT** from the experiment sleeve (`decisions.py:33-34,530-538`). That matches plan §9 decision 2 but contradicts this audit's rule. **Owner call: does the PILOT sleeve count as "size > 0"?** Regardless of that call, `setups.json` `cards.*.size` carries `shares > 0` on **14 cards with no PILOT label** (e.g. PCJEWELLER 421, CGCL 95), and the snipe candidate SKYGOLD has status **STALK** with `plan.size.shares 2`. |
| Copilot never drops a stop exit (APOLLO advisory only) | **PARTLY (MAJOR M5)** | APOLLO is text only and `STOP_BREACH` is never removed (`copilot.py:773-792`). The cooldown and registry facts are now set (`:1056-1058`), and RE_ENTER/ADD_BACK are blocked (`:806-815`). **But** the older *flush exemption* (`:742-758`, `:816`) still turns a broken stop into `TRIM_HALF_RECLAIM_WATCH / SELL_HALF` when the decline reads BETA_FLUSH/RETAIL_SHAKEOUT in a FLUSH regime. It has no registry gate and is UNTESTED (`feature_registry.json` has no entry for it). |
| `strict_cooldown` on | **PASS** | `config/risk.json guardrails.strict_cooldown: true`; read at `guardrails.py:103`. |

### D. Study integrity: FAIL on process, PASS on numbers

**Hash flag raised by the UI agent (WASHOUT, Batch 1, Batch 3): legitimate, not tampering.** Probe `scratchpad/fa/hash_probe.py` (imports each runner and recomputes):

| Study | Report hash = | Recomputed | File sha of prereg (the "different" hash) | Ruling |
|---|---|---|---|---|
| WASHOUT_W5A | `e278ac9a…` = `protocol_sha256` (canonical JSON of the protocol block) | self-hash `e278ac9a…`; code `protocol()` now `e278ac9a…` | `23fb7b77…` | **Legitimate**: different object. **Separate real drift:** script now `6403f237…` ≠ at-write `3c81de2e…`, mtime **06:35**, 6.5 h *after* results (00:00). That edit is the RB_LANES 2.5 ledger-parity change in `simulate` (`:236-239`). Likely: it touches only the `conservative=False` branch, which the study does not use. Unverified (no git, no rerun). |
| BATCH1 v2 | `45c368a1…` = protocol | `45c368a1…`; script `6704c7c9…` = at-write = `runs.log` = `results_v2.meta` | `cf69f567…` | **Legitimate**. |
| BATCH3 | `c511de82…` = protocol | `c511de82…`; script `49adda6d…` = at-write; helpers (batch2 `508a3f21…`, candidates `1c104b64…`) match | `ad89dc11…` | **Legitimate**. The F14 confirm prereg file `4500143d…` = the runner's `EXPECTED_PREREG_FILE_SHA256` (`confirm_f14.py:38`); pinned discovery results `195a3ddf…` = the file now. |

Per study (P = prereg written, R = results written, IST):

| Study | Prereg before outcomes | Script hash / drift check | Labels vs prereg | Locked year | 2 headline numbers vs results |
|---|---|---|---|---|---|
| WASHOUT_W5A | P 10-31 23:45 → R 00:00. **PASS** | **FAIL**: recorded, never checked (`require_prereg` `:182-192` checks the protocol only); drift after results (see above) | **PASS** (NO EDGE SEEN / LIFT ONLY) | P1 window inside it; disclosed as a re-scoring | `tt|X4|ALL` −0.0752 [−0.1785, +0.0438] n 3,486 ✓; PRE lift +0.0235 [−0.0365, +0.0845] ✓ |
| PAYOFF_MODEL | P 21:01 → R 21:10. **PASS** | **FAIL**: no script hash; script mtime 21:03 (after P). The protocol equality check passes | **PASS** (NO CONDITIONAL EDGE SEEN) | Whole window is the locked year (250 sessions to 10-27) | K5 −0.0229 [−0.1127, +0.0667] n 820 ✓; K10 −0.051 [−0.1268, +0.0244] ✓ |
| ROUTER_REPL | P 00:32 → R 01:57. **PASS** | **FAIL**: no script hash; script mtime **01:56:56**, 33 s before results | **PASS** (ABSTENTION ONLY; ARTIFACT OF IMPORTANCE METHOD) | Locked-year window | skill +0.0028 [−0.0108, +0.0166] ✓; E3_X4 − E2_X5 +0.1172 ✓. Plan §9 numbers do not trace (m6) |
| BATCH1 v2 | v2 registered after v1 outcomes; **disclosed** (`outcomes_seen_before_registration: true`) | **PASS** (`:250` + `runs.log`) | **PASS** (24 PROMISING / 15 NO EDGE SEEN, ladder `prereg_v2.verdicts`) | Locked-year window (250 to 10-27) | F04_PULLBACK_E3_HOLD15 +0.1773 n 250 ✓; counts 24/15 ✓ |
| BATCH2 | P 04:37 → R 04:53. **PASS**. A float32 first run was discarded (disclosed, `BATCH2_STUDY:504`) | **FAIL**: recorded, never checked; script 04:51 ≠ at-write (disclosed: diagnostics and report code). No `runs.log` | **PASS**; the "strict" F22 label was added after the first look, disclosed (`:97,503`) | F13/F21 in the locked year, labelled not-for-selection | F10 n 111, +0.109 [−0.229, +0.518] ✓; discovery 157/8, locked 210/210 ✓ |
| BATCH3 (+ F14 confirm) | P 05:20; a crash-check smoke run came first, and the prereg note overstates (`BATCH3_STUDY:523`, disclosed). **PARTLY** | **PASS** (script + helpers + `runs.log`). The confirm runner is not pinned (written 05:41, after its prereg) | **PASS** (NOT CONFIRMED ladder `confirm_prereg.pass_rule`) | F09, case table, F14 confirm (one run) | F14 n 226, +0.0934 [−0.1103, +0.3152], lift +0.2593 q 0.0105 ✓; confirm NOT CONFIRMED, n 74 ✓ |
| CATALYST_W5 v2 (+ dEP confirm) | v2 registered after v1 (disclosed). The confirm prereg (06:50) came before both confirm runs | **PASS** (`:277` + `runs.log`). The dEP confirm computed the locked year twice (the first run aborted in memory, disclosed `CATALYST_W5_STUDY:288`); runner not pinned | **PASS**, but `SUSTAINED_PEAD_DRIFT` (`:1323`) is outside the ladder (m10). The report was hand-corrected after generation (disclosed) | v2 never loads it; the confirm runs once (twice in memory) | ARM3_DEP E1 1.5adr hold20 +0.2699 [+0.0888, +0.451] n 238 ✓; ARM1_EP_GAP best +0.4094 n 34 ✓; confirm 8/8 NOT CONFIRMED ✓ |
| PA_DIALS B + C | v5 prereg 22:58Z → Phase B 23:00Z. **PARTLY**: v4 Phase B outcomes were seen first (disclosed in the changelog) | **PASS** (`versions_sha256` checked at run; the code sha is in `unlock_log`) | **PASS** (funnel SHARPE_MIN 0.5, held = net > 0 and Sharpe ≥ 0.5) | Phase C: one guarded unlock (`engine.py:148-166`, `holdout_opened.json` 00:36Z), plan sha and rehearsal before the open | 41 candidates / 0 working (`phaseb/selection.json`) ✓; held 1/41 on A vs 3.06 by chance (`phasec/summary.json`) ✓ |

**Locked year 2025-11-01..2026-10-27: there is no program-level "opened once" (M4).** It was read by Phase 1, Payoff, Router, Batch1 v1+v2, WASHOUT P1, Catalyst v1, Batch2 locked, Batch3 F09/case table/addendum, the F14 confirm, the dEP confirm (×2 in memory) and PA_DIALS Phase C. No central log exists (`experiment_ledger.json` holds none of these). The three confirmations are single-shot for their own hypotheses, but the year is no longer a clean holdout for the program.

### E. AI / model honesty: FAIL

| Check | Verdict | Evidence |
|---|---|---|
| Payoff model: leakage | **PASS** | Purge 7 sessions (labels reach t+6), inner validation purged (`study_payoff_model.py:151,895-897`), monthly walk-forward, never shuffled. Disclosed: today's theme taxonomy and F&O list. |
| Payoff model: calibration claims | **PASS** | `PAYOFF_MODEL_STUDY:39-49` reports under-prediction, a worst top decile, max gap 0.059, and EV-to-R correlation 0.042. No over-claim. |
| Payoff model: importance | **PASS** | Permutation cost in OOS log-loss (not split counts); labelled "descriptive, not new rules". |
| Router: leakage and importance artefacts | **PASS** | Purge 10, block folds. The placebo AR(1) ranks #1 by split count (865 vs breadth50 658, rank 1 of 95, `results.claim2.P.placebo_augmented`). Permutation and ablation CIs include 0. Verdict "ARTIFACT OF IMPORTANCE METHOD". |
| No screen or report claims PROVEN / SUPPORTED | **FAIL: BLOCKER B3** | `design/data/feature_registry.json`: `regime_flush_strike` **status PROVEN** with no n, CI or last-12m, and its source is a directory. `web/src/components/regime/RegimeClock.tsx:136` renders `<EvidenceBadge id="regime_flush_strike">`. `EvidenceBadge.tsx:10,21` maps PROVEN → face("SUPPORTED") = **"Proven"** (`lib/glossary.ts:55`, hover "passed the machine gate (can_act)"), so the face reads "Proven 2021–26". `can_act` would refuse it (no machine fields). `LabScreen.tsx:298` prints "Proven". Study reports: no affirmative PROVEN/SUPPORTED (grep of the 40 newest design docs: definitions and negations only). Public data: `SUPPORTED` appears only as a zero count. |
| Maturity words match the evidence | **FAIL: MAJOR M6, M7** | `lanes.py:68-131`: all 5 lanes are E2 + X5 + h5, and no studied cell uses that combination. `F17_LEADER_N10` and `EP` are labelled HISTORICALLY_STUDIED, but Batch1 v2 voided the leader lift and the dEP confirmation failed. WASHOUT shows **CONTRADICTED** on LAB (`lab_provenance.lanes`) but **HISTORICALLY_STUDIED** in `decisions.json`. LAB provenance is stale: PA_DIALS "Phase C not run" (it ran 06:06–06:48); WASHOUT lane "−1.0R" (the file now has −0.577); no CATALYST_W5 / dEP row; the Batch1 headline is the best of 39 cells (+0.177R) shown without its CI [−0.257, +0.634]. |

### F. Overall edge verdict (owner rule: pooled ≈0 = UNPROVEN, not REJECTED)

1. **No family is PROVEN, and none passed an out-of-sample confirmation.** F14 (n 74), dEP (7 cells + pool) and the 41 PA_DIALS candidates (1 held vs 3.1 expected by chance) all came back NOT CONFIRMED or within chance.
2. **Pooled results are ≈0 to negative after costs, so they are UNPROVEN, not REJECTED.** WASHOUT −0.075R [−0.18, +0.04]; payoff model top-5 −0.023R; router skill +0.003R. 0 of 234 WASHOUT cells and 0 of 153 Batch-2 discovery trade cells are profitable after costs.
3. **Leads worth forward paper, nothing more.** dEP E1: discovery +0.27R [+0.09, +0.45], failed the locked year. F14 spike-coil: lift +0.26R, q 0.01, net CI includes 0, failed the locked year. A passive E3 limit beat E2 by +0.117R, but it is about −0.016R in absolute terms. Presence: an attention signal (+5% within 5 days: 42.8 % vs 27.9 %), not an entry.
4. **The only route to PROVEN (R4) is the forward ledger, and today it is optimistic and empty.** It books gap stops at the stop price and costs every trade at the flat tier, and the lane ledger has never written a row (B1, B2, M1).
5. **What the tool can honestly do today:** discovery and attention, plus PILOT-sleeve paper or tiny-size trials. No main-budget sizing anywhere.

---

## 2. Defects, ranked (each fix is one Haiku-executable line)

### BLOCKER
- **B1. Lanes never write; the nightly reports OK.** Fix: in `web/tools/refresh_all.py:315`, call `fn(next_session(E), frames=frames, candidates=lanes.lane_candidates_from_decisions(E.isoformat()))` (add a `candidates_session` path so candidates come from decisions.json of E). Treat a returned `status == 'REFUSED'` as `note_step('lanes','FAILED', reason)`. In `lanes.py`, add a map `{'EARNINGS_REACTION':'EP','LEADER_PULLBACK':'F17_LEADER_N10'}` before the `SURVIVING_LANES` membership check (`:435`). Done-test: after the nightly, `design/data/decisions/decisions_<next session>.json` and `lanes_index.jsonl` exist, and an order test asserts that REFUSED → FAILED.
- **B2. Gap-through stops on day 2 or later are priced at the stop, not the open.** Fix: in `snipe_ledger.resolve_trade`, for every rule set `price = min(stop, float(op[k-1]))` when `op` is given and `op[k-1] <= stop`. Pass `op` from `score_record` (already has `op_bars`) and from `lanes.py:397` (already does). In `portfolio_sim.py:253`, pass `op=prices("open_r")`, `fill_mode=s.entry_mode` and `liquidity_tier`. Done-test: the probe E2 100/95 with day-2 open 90 gives `price 90.0`, netR ≈ −2.05.
- **B3. A PROVEN registry entry is rendered as "Proven, passed the machine gate".** Fix: set `regime_flush_strike.status` to `"UNPROVEN"` in `design/data/feature_registry.json` (add `"caveat": "no n/CI; never passed can_act"`), and in `EvidenceBadge.tsx:21` print the SUPPORTED face only when the registry entry has `n>=300 && ciLow>0`. Done-test: grep shows no face "Proven" in a REGIME CLOCK capture; vitest is green.

### MAJOR
- **M1. Forward ledgers cost every trade at the cheapest tier.** Fix: at snipe-ledger append, write `liquidityTier` from the 20-session median turnover (`ge50cr` / `10to50cr` / `lt10cr`, as in `study_jlaw.py:161`), and pass it in `lanes.resolve_lane_ledger` and `portfolio_sim`. Done-test: new ledger rows carry the tier, and a <10 Cr name costs 0.35/0.40 %.
- **M2. Cards show shares > 0 with no PILOT label, and a STALK snipe is sized.** Fix: in `build_setups.py` and `snipes.py`, set `size.label = 'PILOT'` when the maturity is not SUPPORTED, and `shares = 0` when the status is not READY/ARMED. **Owner decision:** keep PILOT sleeve sizing (plan §9 decision 2), or zero all sizes until `can_promote` (this audit brief's rule).
- **M3. No script-hash check in WASHOUT, PAYOFF, ROUTER and BATCH2; all four scripts changed after their prereg.** Fix: copy `require_script_hash` plus the `runs.log` writer from `study_batch1_catalogue.py:236-290` into those four runners (applies to future runs), and add one line to each report: "script drift after prereg: Unverified (mtime …)".
- **M4. The locked year was read ≥10 times and has no central log.** Fix: create `design/data/LOCKED_YEAR_LOG.jsonl` with one line per past read (the list in D), and add one sentence to plan §9: the 2025-11-01..2026-10-27 window is spent; clean OOS = forward paper from 2026-10-28.
- **M5. The copilot flush exemption (UNTESTED) turns a broken stop into SELL_HALF.** Fix: register `flush_stop_exemption` as UNTESTED in `registry.py`. In `copilot.py:742`, apply the exemption only when `RG.can_act('flush_stop_exemption')`; otherwise append STOP_BREACH (EXIT) and keep the exemption as note text. **Owner decision** (it was an owner-designed rule).
- **M6. Lane configs and maturities do not trace to studies.** Fix: in `lanes.py:68-131`, set `F17_LEADER_N10.maturity = "EXPERIMENTAL"` and `EP.maturity = "EXPERIMENTAL"`, add a `source_cell` field per lane (results file + cell id), and bump the version. Use one maturity source for LAB and decisions (`decisions.lane_maturity`).
- **M7. LAB provenance is stale or cherry-picked.** Fix: regenerate `web/public/data/lab_provenance.json` from the files after the next nightly: PA_DIALS Phase C from `phasec/summary.json`; add a CATALYST_W5 + dEP-confirm row; Batch1 display = "24 PROMISING / 15 NO EDGE SEEN, 0 profitable"; WASHOUT lane from the current `snipe_ledger_summary.json`.

### MINOR
- **m1.** Auction membership is today's F&O list for every date (218 replaced 210, +13/−5, no history). Fix: each refresh saves `design/data/feeds/fno_symbols_<asof>.json`, and `auction.fno_symbols()` returns the union of snapshots dated ≥ 2026-08-03.
- **m2.** Feed rows lack `published_at`/`first_seen_at` (deals, insider, announcements, fo_oi, price_bands, corp_actions). Fix: call `feedlib.stamp_pit` (`feedlib.py:145-159`, which writes `first_seen_at`) in each feed's write path.
- **m3.** The E3 R unit is actual risk in the ledger and planned risk in the studies. Fix: `snipe_ledger.py:265` `risk = orig_risk`.
- **m4.** The look-ahead test does not truncate ADR or deals. Fix: in `test_structure.py:784-787`, use `adr_from_bars` of the truncated/scrambled drawing and `deals=[x for x in deals if x['date'] <= dates[t]]`.
- **m5.** The sizing reason says "median traded value 0.00 Cr" when ADTV is unknown (WASHOUT, PULLBACK_REACCUM). Fix: in `decisions.py:536`, pass `None` and skip the floor message; wire `adtv` for those two lanes.
- **m6.** Plan §9 router numbers do not trace (446/334 splits, "breadth_20d", CI [+0.056, +0.146]). Fix: replace them with the results values: 865 vs 658 (breadth50, rank 1 of 95) and the delta +0.1007 [+0.0383, +0.1603].
- **m7.** Stale public files and `.tmp` leftovers (list in A). Fix: delete `features.json.tmp` and `rs_quality.json.tmp`; show an as-of chip on rts_*, advisor, barfi_15m, tf_read and jlaw_edges.
- **m8.** The confirm runners are not hash-pinned; the dEP confirm prereg `written_at` is a date only. Fix: write the runner sha into `runs.log` at confirm start, with an ISO timestamp.
- **m9.** `study_catalyst_w5.py:63` `LOCKED_END = "2026-10-31"` vs `2026-10-27` everywhere else. Fix: align it in the next registered version.
- **m10.** `SUSTAINED_PEAD_DRIFT` is outside the prereg ladder and uses a point estimate only. Fix: relabel it "descriptive" in the report and results.
- **m11.** The legacy Phase-1 scripts (`study_candidates.py:189`, `study_presence_pullback.py`) use LS with no auction mask. Fix: add a header note "superseded; LS unmasked after 2026-08-03".

## 3. Commands and probes (own runs)
- `scratchpad/fa/hash_probe.py` imports the 9 runners, recomputes protocol, script and file hashes, and reads the results hash fields.
- `scratchpad/fa/labels_probe.py` compares the labels used in results with the prereg text.
- `scratchpad/fa/stale_probe.py` reads the as-of stamps of `web/public/data`.
- `pytest web/tools/test_auction_close.py` → 21 passed.
- `pytest web/tools/test_structure.py::test_no_look_ahead…` → 1 passed.
- `pytest web/tools/test_lanes.py web/tools/test_w6_copilot.py web/tools/test_phase_d_ledger.py tools/testlab/test_confirm_f14.py tools/testlab/test_confirm_dep.py` → 103 passed. None of them covers B1 or B2.
- Inline probes: `snipe_ledger.resolve_trade` day-2 gap (B2); `lanes.run('2026-10-30')` → REFUSED, nothing written (B1); `risk_profile.load()` ULTRA_HIGH; cross-checks of decisions.json, setups.json and snipe_ledger.jsonl.
