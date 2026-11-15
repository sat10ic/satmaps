# Build graph reconcile (15 Nov 2026)

**Decisions applied 15 Nov 2026** (Attribution-ID: attr-satmaps-cloud-build-graph-reconcile-20261115-082). The applier re-checked every OVERTAKEN node's evidence against the cited files and wrote the decisions into `design/build_graph_v2.json`. All 18 OVERTAKEN nodes are now SUPERSEDED; each carries `superseded_by`, `reason` and `salvage`. The three ALREADY_DONE nodes passed an independent acceptance pass and are DONE, each with an `accepted` record. 17 new nodes were added. LOCAL_ONLY nodes carry `runs_on: "local"` and `local_step` (section 4); CLOUD_DOABLE nodes carry `lane` and `size` (section 3). Every dependency edit is recorded in `deps_note` on the node that owns the edge. Changes against the proposals below: `design/data/build_graph_reconcile.json` `_meta.decisions_applied`. Line numbers cited in this file are those of commit 287046b; entries added to `TASKS.md` later move them down.

| Status | Before | After |
|---|---|---|
| TODO | 46 | 37 |
| IN_PROGRESS | 20 | 18 |
| BLOCKED | 2 | 2 |
| **Open (sum)** | **68** | **57** |
| DONE | 83 | 93 |
| SUPERSEDED | 5 | 23 |
| PARKED | 17 | 17 |
| Nodes | 173 | 190 |

Read-only audit of every open node in `design/build_graph_v2.json`, checked against the repo rather than against status words. Nothing in the graph, TASKS.md, the code or the payloads was changed. The full record for each node is in `design/data/build_graph_reconcile.json`: every acceptance statement graded MET / PARTLY / NOT MET with file:line or payload evidence, remaining work, files, conflicts and dependency notes.

## 1. Outcome

- **68 open nodes.** The graph holds TODO 46, IN_PROGRESS 20 and BLOCKED 2.
- **Classes:** CLOUD_DOABLE 26 · LOCAL_ONLY 21 · OVERTAKEN 18 · ALREADY_DONE 3 · NEEDS_OWNER 0.
- **Why "no progress in the tool for days":** the local nightly has not run since **8 Nov**. Every payload it writes is still dated 2026-11-08: setups, teachers, presence, market_state, lane_ledgers, decisions and freshness. Only the cloud evening run reaches **13 Nov**: poly_read, findings, the four paper ledgers, stalk, explosion_watch, combo_pool, asym_board and followup. Every node gated on "N live sessions" is therefore frozen. The presence archive holds 6 sessions (`design/data/presence_archive/`) against the 20 that PRESENCE_WEIGHT_FIT needs.
- **The graph still carries the dropped V2/game line.** Ten nodes (V15, V25, V29, V31 and six "Desk v2" nodes) come from the RTS/apprenticeship direction. The owner dropped that direction on 21 Sep: `TASKS.md:756`, "V2 replacement, RTS/game mechanics, and their pending prototype/reconciliation execution are dropped from the active plan in favor of V1 refinement". Four more nodes (RB_UI_SCREENS, UX_P2_POLISH, PE_UI, UX_OVERHAUL_2026_11) describe screens that the clean-look rebuild of 12–13 Nov replaced. That rebuild covered thirteen of thirteen screens (`TASKS.md:282`), and the clean look is the default (`web/src/theme/init.ts:7`).
- **Two fixes sit in source but were never verified:**
  - The IPO "dry volume" colour is now `var(--text)` (`web/src/views/ipo/ipo.css:64`).
  - The group table's sort headers and member names are buttons with `aria-sort` (`web/src/views/today/edge/EdgeDrawer.tsx:604-605`).
  - In both cases only the measurement or browser walk is missing.
- **One LAB test fails, and only because a file is missing from this copy.** In `lab_provenance.test.ts`, 8 tests pass and 1 fails. The failure is PA_DIALS: its source, `design/data/pa_dials/phaseb/selection.json`, is not carried here. The other study re-reads pass.
- **The work of the last week has no graph node.** None of these appear in the graph:
  - the five audited studies;
  - the 14 frozen forward-paper lanes;
  - the polymorphic read;
  - the findings on screens;
  - the five-page navigation;
  - the payload-freshness rebuild.

  Fourteen new nodes are proposed in section 6.

## 2. Summary of all 68 nodes

Sizes are only given for CLOUD_DOABLE and LOCAL_ONLY nodes (S = up to half a day of one agent, M = about a day, L = several days).

| Node | Graph | Class | Size | What the owner would see when done |
|---|---|---|---|---|
| V15 | IN_PROGRESS | OVERTAKEN | - | nothing visible |
| V25 | IN_PROGRESS | OVERTAKEN | - | nothing visible |
| V29 | IN_PROGRESS | OVERTAKEN | - | nothing visible |
| V31 | TODO | OVERTAKEN | - | nothing visible |
| THEME_HEAT_SEMANTICS | TODO | OVERTAKEN | - | nothing visible |
| PRACTICE_PIT | TODO | OVERTAKEN | - | nothing visible |
| HUMAN_USABILITY | TODO | OVERTAKEN | - | nothing visible |
| MONITOR_VIEW | TODO | OVERTAKEN | - | nothing visible |
| REVIEW_JOURNAL_LIBRARY | TODO | OVERTAKEN | - | nothing visible |
| PRACTICE_VIEW | TODO | OVERTAKEN | - | nothing visible |
| PRESENCE_WEIGHT_FIT | TODO | LOCAL_ONLY | S | COMMAND/presence panel would show a fit date and decaying cells would stop lighting |
| DISCOVERY_REASONER | TODO | LOCAL_ONLY | M | nothing visible until evaluated |
| EGE_W2 | IN_PROGRESS | LOCAL_ONLY | M | fewer false circuit/breakout/stop events on screens after corporate actions; nothing else visible |
| EGE_W9 | TODO | LOCAL_ONLY | L | intraday ORB/VWAP/2-at-2 reads on stock cards (later) |
| EGE_F | TODO | LOCAL_ONLY | L | nothing visible |
| RB_UI_SCREENS | IN_PROGRESS | OVERTAKEN | - | nothing more |
| RB_UI_LAB_EVIDENCE | TODO | CLOUD_DOABLE | S | LAB gets one 'many tests' table: each study cell with its q-value against 0.10 |
| RB_OPS | TODO | LOCAL_ONLY | S | nothing visible unless a run fails (then an honest STALE line) |
| RB_FINAL_AUDIT | TODO | CLOUD_DOABLE | L | a dated audit report covering engine, AI, nightly and UX with screenshots |
| PE_TESTKIT | BLOCKED | LOCAL_ONLY | M | nothing visible |
| PE_VLM | TODO | LOCAL_ONLY | M | a nightly chart-audit note per candidate (later) |
| PE_UI | IN_PROGRESS | OVERTAKEN | - | nothing more |
| PE_SPRINTS | BLOCKED | OVERTAKEN | - | nothing visible |
| PE_WRAPPERS_ASOF | IN_PROGRESS | LOCAL_ONLY | S | nothing visible |
| PE_TEACHER_COVERAGE | IN_PROGRESS | CLOUD_DOABLE | L | more teacher rules graded on SETUPS rows (after the next local nightly) |
| EP_HORIZON_LADDER | IN_PROGRESS | ALREADY_DONE | - | already on EP |
| IPO_OUTCOME_STUDY | IN_PROGRESS | ALREADY_DONE | - | already on IPO |
| PE_FORWARD_PAPER | TODO | OVERTAKEN | - | already recording; the Proof page will show it |
| TR_CALL_AUDIT | TODO | CLOUD_DOABLE | M | LAB/Record would say exactly what 'hit rate' means and how many calls stand behind it |
| TR_REVIEW | TODO | CLOUD_DOABLE | M | a recent-calls review page under PROOF with denominators and filters |
| TR_WEAKNESS_DIAGNOSTICS | TODO | CLOUD_DOABLE | M | a LAB card: where the calls lose (entry, fill, follow-through, exit) with counts |
| TR_PATCH_VALIDATION | TODO | CLOUD_DOABLE | S | nothing visible until a patch is judged |
| UI_IPO_CONTRAST | IN_PROGRESS | CLOUD_DOABLE | S | IPO volume words readable on highlighted rows |
| UI_GROUP_KEYBOARD | IN_PROGRESS | CLOUD_DOABLE | S | group tables in the stock/theme drawer usable by keyboard |
| UI_OHLC_KEYBOARD | TODO | CLOUD_DOABLE | S | arrow keys step a day readout on every candle chart |
| UI_PE_DISCLOSURES | IN_PROGRESS | CLOUD_DOABLE | S | teacher, exit and sizing explanations open by keyboard/touch |
| UI_STARTUP_PROFILE | TODO | CLOUD_DOABLE | S | first screen may open faster (only if measured benefit) |
| IMPECCABLE_RECHECK | TODO | CLOUD_DOABLE | M | a scored accessibility/visual recheck of the five pages |
| YOUNG_IPO_BLINDSPOTS | TODO | LOCAL_ONLY | M | IPOs in their first 20 sessions appear on IPO/SETUPS with an attention-only tag |
| AR_R3B_ABLATION | TODO | LOCAL_ONLY | M | nothing visible |
| AR_R4_EDGE_BOOK | TODO | OVERTAKEN | - | nothing more |
| UX_P0_IPO_LANE | TODO | ALREADY_DONE | - | already on IPO and LAB |
| UX_P1_FLOW_PANEL | IN_PROGRESS | LOCAL_ONLY | S | 20 sessions of foreign/domestic bars and fund-category cash beside the large/small spread |
| UX_P2_POLISH | TODO | OVERTAKEN | - | nothing more |
| PRESENCE_DVWAP120 | IN_PROGRESS | CLOUD_DOABLE | M | a 'near big buyers' cost' chip on COMMAND rows with its measured lift |
| REGIME_TRANSITION_TABLE | IN_PROGRESS | CLOUD_DOABLE | S | DESK/READ says 'this market state usually lasts N sessions' and LAB shows the table |
| GARCH_VOL_AXIS | TODO | CLOUD_DOABLE | M | a 'volatility squeezed / normal / wide' word per stock and a stop-buffer note |
| FUNNEL_GRADED | IN_PROGRESS | LOCAL_ONLY | S | LAB shows whether the graded ranking beats the old yes/no checks |
| CLOUD_BACKTEST_REPO | IN_PROGRESS | OVERTAKEN | - | nothing visible |
| UX_OVERHAUL_2026_11 | IN_PROGRESS | OVERTAKEN | - | nothing more |
| STOCK_STATE_VECTOR_L0_L7 | TODO | CLOUD_DOABLE | S | every COMMAND row says the stock's world-to-pattern sentence; SETUPS already does |
| SETUP_TLR | TODO | LOCAL_ONLY | S | a TLR row in TONIGHT's lane table |
| SETUP_FPP_CPP | TODO | LOCAL_ONLY | S | SETUPS rows say 'first pocket pivot' or 'continuation pivot' |
| EXIT_SQUAT_RULE | TODO | LOCAL_ONLY | S | HOLDINGS card says 'cut half' when Day-1 closes weak below entry |
| SETUP_RS_VELOCITY | TODO | CLOUD_DOABLE | S | a 'strength rising / fading' word on SETUPS and COMMAND rows |
| STAT_NEFF_INSUFFICIENT_N | TODO | CLOUD_DOABLE | M | every study cell and lane on LAB says 'too few to judge' when its effective sample is under 30 |
| STAT_BH_FDR_Q | TODO | CLOUD_DOABLE | S | a q pill against 0.10 on each LAB study cell |
| LAB_FRIDAY_RULE_TRIAL | TODO | CLOUD_DOABLE | M | a weekly LAB card: what the rules blocked and what happened to those names |
| LAB_OPERATOR_2X2 | TODO | LOCAL_ONLY | S | a LAB 2x2 (process kept/broken x win/loss) with a size-rule sentence |
| SIZING_PROFILE_NAMES | TODO | CLOUD_DOABLE | S | COMMAND sizing drawer shows the three profiles side by side |
| PRETRADE_EXANTE_CHECKLIST | TODO | CLOUD_DOABLE | M | a five-line pre-open form on each plan, or an explicit 'not filled' sentence |
| STAT_STREAK_REVERSAL | TODO | LOCAL_ONLY | M | a LAB row on what follows long foreign/domestic selling streaks |
| STOP_TRUST_BAND | TODO | CLOUD_DOABLE | M | MARKET says whether stops are holding this month, with its rule id on hover |
| CARD_UP_DOWN_BASE_LABEL | TODO | CLOUD_DOABLE | S | stock card weekly pane says 'up base' or 'down base' |
| LOCAL_LLM_RUNTIME | TODO | LOCAL_ONLY | S | nothing until used |
| REG30_EXTRACT_PAYLOAD | TODO | LOCAL_ONLY | S | order-win size on EP/announcement rows |
| RISK_DAY_LOCK_GUARD | TODO | LOCAL_ONLY | S | HOLDINGS says 'day locked at -2R' / 'off-list lock after 12:00' |
| SPECIAL_SESSION_HANDLING | IN_PROGRESS | CLOUD_DOABLE | S | MARKET/TODAY mark the Muhurat bar and say volume normals skip it |

## 3. Cloud lanes (recommendation)

The lanes are ordered so that **what the owner sees first comes first**. Lanes do not share files except where a "wait" note says so. Every lane waits for two pieces of in-progress work to land, and must not edit their files in the meantime:

- **The five-page navigation agent** owns `web/src/App.tsx`, `lib/routes.ts`, `components/nav/MastNav.tsx`, `nav-clean.css` and `web/src/views/read/*`.
- **The paper-ledger guard** owns `web/tools/paper_ledger_wave.py`, its test and its payload.

**Lane 1: rows say more (SETUPS / COMMAND).** Files: `web/src/views/command/CommandClean.tsx`, `web/src/views/setups/SetupsClean.tsx`, `web/tools/features.py`, `web/tools/risk_profile.py`.
1. **STOCK_STATE_VECTOR_L0_L7 (S):** the payload already carries the vector on both sources. COMMAND rows also need the backdrop sentence, and L4 must use the stock's own theme instead of the one market-wide value now printed for all 1,118 stocks.
2. **SETUP_RS_VELOCITY (S):** add `rs_change_20d` and a rising/fading word.
3. **SIZING_PROFILE_NAMES (S):** profile aliases, the 25% notional cap in `size()`, and a three-column drawer.
4. **PRESENCE_DVWAP120 (M):** a lift check on the cloud store, then a chip on COMMAND rows.

Total about 2 agent-days.

**Lane 2: the market block (cloud-built).** Files: `web/tools/build_poly_read.py`, `web/tools/poly_core.py`, new `web/tools/stop_trust.py` and `web/tools/garch_vol_axis.py`, `web/src/views/market/MarketClean.tsx`.
1. **REGIME_TRANSITION_TABLE (S):** "this state usually lasts N sessions", computed from poly_read's runs.
2. **STOP_TRUST_BAND (M):** defined from study 1's LOW3 stop-out rate against its own normal.
3. **CARD_UP_DOWN_BASE_LABEL (S):** the payload part only; the card label waits for `read/StockScreen.tsx` to land.
4. **GARCH_VOL_AXIS (M):** an as-of refit with a no-look-ahead test, reported as an axis only.

Total about 2.5 agent-days. The read-band and LAB lines for item 1 wait for the navigation agent and for Lane 3.

**Lane 3: LAB evidence and stats stamps.** Files: `web/tools/build_findings.py`, `web/public/data/findings.json`, `web/src/views/clean/Finding.tsx`, `web/src/views/lab/LabClean.tsx`, `lab_provenance.test.ts`.
1. **STAT_BH_FDR_Q (S):** the study files' own BH q-values, shown as a pill on LAB.
2. **RB_UI_LAB_EVIDENCE (S):** an FDR table card, plus an honest skip of the PA_DIALS re-read.
3. **STAT_NEFF_INSUFFICIENT_N (M):** for findings and poly_read now; the paper ledgers after the guard lands.
4. **LAB_FRIDAY_RULE_TRIAL (M):** blocked-signal log from the cloud stalk lists. Its one-line `cloud_sync.py` step is added by Lane 6.

Total about 2.5 agent-days.

**Lane 4: accessibility and startup.** Files: `web/src/components/pe/*`, `web/src/components/charts/Candles.tsx`, and the verifier scripts in `tools/ux_overhaul/`.
1. **UI_IPO_CONTRAST (S):** measure only.
2. **UI_GROUP_KEYBOARD (S):** browser walk only.
3. **UI_PE_DISCLOSURES (S).**
4. **UI_OHLC_KEYBOARD (S).**
5. **UI_STARTUP_PROFILE (S):** after the navigation lands, because it touches `App.tsx`.
6. **IMPECCABLE_RECHECK (M):** last; recheck the five pages.

Total about 2.5 agent-days.

**Lane 5: track record.** Files: new `tools/research/track_record_audit.py` and `track_record_diag.py`, a new Proof sub-page file, and a design report.
1. **TR_CALL_AUDIT (M):** write definitions, then re-score 30 sampled calls from `design/data/track_record_full.json` against the scratchpad daily files.
2. **TR_WEAKNESS_DIAGNOSTICS (M).**
3. **TR_REVIEW (M):** on its own Proof sub-page, after the navigation lands.
4. **TR_PATCH_VALIDATION (S):** reuses the frozen-lane machinery.

Total about 3.5 agent-days.

**Lane 6: ops.** Files: `web/tools/cloud_sync.py`, `web/public/data/special_sessions.json`.
1. **SPECIAL_SESSION_HANDLING (S):** ship the calendar and point MARKET's marks at it. First check `web/tools/cloud_build_fresh.py`, which another agent added during this audit.
2. Add the steps the other lanes need to `cloud_sync.py`, one owner of that file.

Total half a day.

**Lane 7: teacher rules (long tail).** Files: `web/tools/teachers/*.py`, `design/research/teachers/RULE_IMPLEMENTATION_MAP.md`.
1. **PE_TEACHER_COVERAGE (L):** code with fixtures only.
2. The code halves of **SETUP_TLR** and **SETUP_FPP_CPP** (S each). They run after the next local nightly.

**Then:** **RB_FINAL_AUDIT (L)** once lanes 1–5 close. Its nightly leg is local.

**Five most owner-visible pieces of cloud work per unit of effort:**
1. STOCK_STATE_VECTOR_L0_L7: COMMAND rows gain the world-to-pattern sentence.
2. REGIME_TRANSITION_TABLE: "choppy, usually lasts N sessions" in the read band and on DESK.
3. SETUP_RS_VELOCITY: a rising/fading strength word on every row.
4. STAT_BH_FDR_Q with STAT_NEFF_INSUFFICIENT_N: q and "too few to judge" pills on every LAB cell.
5. STOP_TRUST_BAND: MARKET says whether stops are holding, replacing "not computed".

One caveat: the work the owner will notice most is **not in the graph at all**. It is the five-page navigation and Tonight's read, both in progress (section 6).

## 4. Local checklist (one ordered list)

Commands are run from `SatMaps/` on the owner's machine after pulling this branch.

1. **Run the nightly once, then every evening:** `python web/tools/refresh_all.py --asof 2026-11-13`, or the usual `run_nightly.ps1`. This refreshes the 8 Nov payloads and the feeds (deals, insider, shareholding, FII/DII, price bands, corporate actions, F&O). It also:
   - restarts the session count for PRESENCE_WEIGHT_FIT, DISCOVERY_REASONER and FUNNEL_GRADED;
   - fills the who-is-buying paper lanes, which stay empty until the insider and shareholding feeds pass 13 Nov.
2. **RB_OPS:** check that the run log shows no FAILED/STALE steps. Add the 2027 NSE holiday list to `web/tools/nse_holidays.json` when NSE publishes it in December.
   - 2a. **RESULTS_GROWTH_DOCS (added 15 Nov; the cloud fetch is refused):** `python web/tools/fetch_results_docs.py pilot <folder outside git>`, then `all <same folder>` (paced, resumable). Raw files stay out of git.
3. **LOCAL_2010_RERUN (owner decision 3; waits for LOAD_PANEL_CHAIN_FIX in the cloud first):** `python tools/research/run_local_2010.py --store <bhav folder from 2010> --fund-list <NSE_ETF_list.csv> --board-meetings <board_meetings.jsonl> --deals <deals_all.jsonl> --insider <insider_all.jsonl> --shareholding <shareholding_all.jsonl> --intraday <fill-day bars folder> --out <empty folder>` (`TASKS.md:99`). Add the R3c 2022 golden-table check to it, which absorbs CLOUD_BACKTEST_REPO's residual. Add the teacher × router sprint, which absorbs PE_SPRINTS' residual (code to be written here first).
4. **EGE_W2:** the feed refresh happens in step 1. The price-band circuit check and corporate-action suppression: code to be written here first, then they run with the nightly.
5. **YOUNG_IPO_BLINDSPOTS:** `python web/tools/build_ipo.py` with rule IPO_YOUNG_V1 (code to be written here first), then compare ZETWERK, JPL, TONBO and RENTOMOJO before and after.
6. **SETUP_TLR, SETUP_FPP_CPP, PE_TEACHER_COVERAGE:** the next nightly rebuilds `teachers.json` (code to be written here first).
7. **FUNNEL_GRADED:** after about 20 nightly sessions, read graded against boolean lane scoring (the LAB card can be written here first).
8. **PRESENCE_WEIGHT_FIT → DISCOVERY_REASONER:** after 20 archived presence sessions (now 6).
9. **PE_TESTKIT, PE_WRAPPERS_ASOF:** the full S4/S5 inputs and an independent archive check on the local store.
10. **UX_P1_FLOW_PANEL, STAT_STREAK_REVERSAL:** the FII/DII backfill to 2010 and the AMFI category feed (AR_FLOW_BACKFILL).
11. **AR_R3B_ABLATION:** the R3 panels (`design/data/alpha_cache`).
12. **EXIT_SQUAT_RULE, RISK_DAY_LOCK_GUARD, LAB_OPERATOR_2X2:** these need the owner's own positions, intraday P&L and trade journal (code against fixtures here first).
13. **REG30_EXTRACT_PAYLOAD:** the announcements archive and the reg30 sqlite.
14. **EGE_W9:** the owner runs `Dhan Login.cmd`; `tools/dhan_token.py` must report OK before any minute backfill.
15. **PE_VLM, LOCAL_LLM_RUNTIME:** an owner-logged-in model path and an Ollama/LM Studio health check, with owner approval first.
16. **EGE_F:** last. It needs the forward evidence and the ownership history.

## 5. Proposed status changes (applied 15 Nov 2026; see the header)

**ALREADY_DONE → DONE, pending one independent acceptance pass (screenshot plus three raw-bar checks):**
- **EP_HORIZON_LADDER:** `ep.json study.ladder` exists, and EP draws the ladder per gap bucket and shape with a one-state/all-states toggle (`epV2Data.ts:70`, `EpClean.tsx:101,190-193`).
- **IPO_OUTCOME_STUDY:** `ipo.json study.ladder` exists and is shown in the "After a breakout" drawer (`IpoScreen.tsx:141,196`), which the clean face keeps (`IpoClean.tsx:9`).
- **UX_P0_IPO_LANE:** the IPO lanes are frozen (`lane_ledgers.json`: CHHIRAG_IPO_ARCH 10 rows, CHHIRAG_IPO_SETUP_TAG 19) and listed on LAB; IPO rows show the base class. The verdict word replaces the evidence word under the later owner rule "evidence words in LAB only".

**OVERTAKEN → SUPERSEDED, with the reason text to store:**

| Node | Reason to store |
|---|---|
| V15, V25, THEME_HEAT_SEMANTICS, PRACTICE_PIT, PRACTICE_VIEW, HUMAN_USABILITY, MONITOR_VIEW, REVIEW_JOURNAL_LIBRARY | "Owner 2026-09-21 dropped the V2/RTS/apprenticeship line (TASKS.md:756); the product is the React app. Residual kept: append-only plan records live in the forward paper ledgers; the fixed colour-scale rule applies to MAP/RADAR; a timed owner walk moves to NAV_FIVE_PAGES." |
| V29 | "Merged into EGE_W9 (same Strong Start/Busted rules on Dhan minute bars)." |
| V31 | "Replaced by PE_TEACHERS + PE_TEACHER_COVERAGE (cited rule ledgers, 755 rules); its first-slice nuances become rule ids there." |
| RB_UI_SCREENS, UX_P2_POLISH, PE_UI | "Classic screens replaced by the clean-look rebuild of 12–13 Nov (TASKS.md:282); a11y residue in UI_* nodes." |
| UX_OVERHAUL_2026_11 | "Delivered by the clean-look rebuild; the next IA step is NAV_FIVE_PAGES (decision 2); the datapoint-inventory rule moves into its acceptance." |
| PE_SPRINTS | "Answered by the audited studies (matched controls, BH q, support rule by state; 0 of 576 cells q<=0.10, RIDE_THE_WAVE point 7); teacher×router sprints move to LOCAL_2010_RERUN." |
| PE_FORWARD_PAPER | "Replaced by the 14 frozen forward lanes (FWD_PAPER_LANES); LAB table = FWD_PAPER_PROOF_PAGE." |
| AR_R4_EDGE_BOOK | "Replaced by poly_read playbooks (entry/stop/size/evidence by state) + edge_book.json + frozen lanes with read rules." |
| CLOUD_BACKTEST_REPO | "This private snapshot runs the studies in the cloud; long history goes to the local 2010 runner (decision 3, ASYMMETRIC_EDGE_STUDIES_2026-11-14.md:588)." |

**Dependency edits that follow:**
- Drop V25 from RISK_DAY_LOCK_GUARD.
- Drop V15 from PRETRADE_EXANTE_CHECKLIST.
- Drop PE_FORWARD_PAPER from STAT_BH_FDR_Q.
- Drop FUNNEL_GRADED from STOCK_STATE_VECTOR_L0_L7.
- Drop RB_UI_SCREENS from RB_FINAL_AUDIT.
- Drop PE_UI, EP_HORIZON_LADDER and IPO_OUTCOME_STUDY from IMPECCABLE_RECHECK.
- Drop PE_SPRINTS from the dependents of PE_FORWARD_PAPER.

All of these dependencies are nominal for the remaining work. The JSON file marks each one.

## 6. Nodes missing from the graph (added 15 Nov 2026, plus CLOUD_NATIVE_DAILY_PAYLOADS, PER_CARD_DATA_DATES and LOAD_PANEL_CHAIN_FIX)

| Id | Status now | Deps | Acceptance (short) | Evidence |
|---|---|---|---|---|
| STUDY_ASYM_MAP | DONE | – | asym_map.json + report §1–9, audit | git 047078e, 955756e; TASKS.md:212-264 |
| STUDY_EXPLOSION_SIGNS | DONE | – | EXPLOSION_SIGNS report, explosion_watch nightly, two-pass audit | git 87fd803 |
| STUDY_COMBINED_FACTORS | DONE | – | 43 pools tiered, combo_pool nightly, audit | git dfe3f6e |
| STUDY_FOLLOWUP_A1_A3 | DONE | COMBINED | prereg + report + audit | git 69b3d4d |
| STUDY_RIDE_THE_WAVE | DONE | COMBINED | 576 cells, audit 795 PASS / 0 FAIL | git 73cc178 |
| FWD_PAPER_LANES | IN_PROGRESS | three studies | frozen with fingerprint + read rule; nightly scoring; rows never change; read by rule | paper_ledger*.json to 13 Nov |
| FWD_PAPER_PROOF_PAGE | IN_PROGRESS | FWD_PAPER_LANES, NAV_FIVE_PAGES | all 14 lanes, counts equal the ledgers (verifier), 1600 light/dark | web/src/views/read/PaperScreen.tsx |
| POLY_READ_ENGINE | DONE | ASYM, COMBINED | poly_read.json nightly, tests, audit | git 9f40358 |
| POLY_READ_SCREEN | IN_PROGRESS | POLY_READ_ENGINE, NAV_FIVE_PAGES | file-faithful (verify_read_clean.cjs), state + playbook above the fold | web/src/views/read/ReadScreen.tsx |
| FINDINGS_ON_SCREENS | DONE | the studies | findings.json, 800/800 numbers re-read | git e209736 |
| NAV_FIVE_PAGES | IN_PROGRESS | FINDINGS_ON_SCREENS | five pages hold all 13 screens, no datapoint lost, deep links, timed owner walk | App.tsx / routes.ts / MastNav.tsx modified; decision 2 |
| PAYLOAD_FRESHNESS_CLOUD | IN_PROGRESS | – | unedited builders into scratch only, parity vs 8 Nov written before promotion, dated freshness line per screen | cloud_build*.py untracked; PAYLOAD_FRESHNESS_2026-11-15.md appeared during this audit (other agent; not reviewed here) |
| RESULTS_GROWTH_DOCS | BLOCKED | – | paced fetch, growth fields per filing, joined to the results bin | fetch_results_docs.py; TASKS.md:109 site refuses |
| LOCAL_2010_RERUN | TODO | four studies | run_local_2010.py outputs under --out; diff vs 476-session results | TASKS.md:99 |

## 7. What could not be determined

- Whether `build_ipo.py` and `presence.py` can run in the cloud on the scratchpad daily files. They are not in `cloud_build.py`'s list, and they were not tried here.
- Whether `footprint_build.py` refreshes in an auction-aware way (RB_OPS (c)).
- How `paper_ledger_wave.json`'s working-tree fingerprint (`fecb515537d23480`) relates to the frozen `017e9decdd329df0`. This is the guard agent's in-progress change; it is not a finding.
- The graph's own test file: `pytest` is not installed here, so `test_build_graph.py` was not run.
