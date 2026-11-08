# Audit ledger — Codex work 2026-11-01 (after pause) → 2026-11-04

Auditor: claude-opus-5-5 (orchestrator) + one Haiku claims pass (`design/agent_briefs/AUDIT_CODEX_FUNCTIONAL_CLAIMS_2026-11-04.md`, spot-checked; 2 of its findings rejected, see end). Data state audited: public app data at session 2026-10-30 (live), bhav store at 2026-11-03.
Axes: **F** functional (tests re-run independently, code read, numbers recomputed where stated) · **V** visual (headless capture 1600×1000 light, all 12 screens, `design/data/rb_vision/audit1104/`) · **I** interlinks (filter / state panel spot-check, `audit1104_links/`). Not checked: dark mode, 1280 px, keyboard, card WHY-click chain (my selector missed; Codex parent claims it verified), full end-to-end nightly.

## Independent test runs (2026-11-04 12:49–12:57)
- Python `web/tools tools/testlab/polykit tools/feeds/test_feeds.py design/test_build_graph.py`: **1,789 passed, 7 failed, 2 skipped** (`design/agent_briefs/_audit1104_pytest.txt`).
- Frontend: `tsc --noEmit` clean; vitest **426/426** (34 files).

## Per-workstream ledger
| Workstream | Axes | Status | Basis |
|---|---|---|---|
| Data refresh to 2026-11-03 (BHAVCOPY_REFRESH) | F | **FAILED — BLOCKER B1** | log `BHAVCOPY_APP_REFRESH_2026-11-04.log` lines 96–150; live files vs `.data_snapshot` compared |
| PE_REVIEW_FIXES | F | **ACCEPTED BY CODEX, REOPEN — B2, H1** | `pe_survival.py:453-466` run live; 5 sizing tests red |
| PE_TESTKIT repairs | F | tests green (polykit in the 1,789) | Haiku 5/5 verified; S4/S5 still blocked per Codex |
| EP_HORIZON_LADDER | F V | **built, not usable — H2** | EP screen default view empty; coverage 2 router-known / 703 unknown |
| IPO_OUTCOME_STUDY | F | **built, not usable per class×state — H3** | 20,373 repeated attempts / 136 symbols; 177 state-known |
| PE_WRAPPERS_ASOF | F | partial, tests green | Haiku 3 verified / 1 unverifiable |
| PE_TEACHER_COVERAGE | F | partial (UM-061 only) | Haiku 3/1 false (count claim) |
| PE_UI r3 + harmonisation | V I | **mostly good; M1–M4, L1, L3 open** | screenshots below |
| Graph reconciliation | F | **partial — M5** | 75 of 79 DONE nodes have no `evidence` |
| Impeccable audit + repairs | V | not re-audited in depth; native style preserved on all 12 screens | audit1104 captures |

## Findings (most severe first)
**B1 BLOCKER — nightly is blocked; app frozen at 30 Oct.** Codex's `refresh_all.py --asof 2026-11-03 --force --market-data-only` (00:26) failed in `today base`: `export_today_slice.cjs:154` `writeFileSync` on `public/data/today_slice.json` → `errno -4094` (Windows lock; a reader held the file). Rollback `refresh_all.py:451` `copytree` then failed on `advisor_analysis.json` `WinError 1224`, leaving `web/.data_snapshot`. The scheduled 10:00 run refused: "previous snapshot exists". Live data verified intact (all restored; the one failed file is byte-identical). Codex report still says "In progress". Fix: atomic tmp+rename-with-retry in the Node exporter; per-file retry in `restore()`; archive the stale snapshot.
**B2 BLOCKER — every card would size 0 on the next successful nightly.** `pe_survival.open_book` (`:459-466`): positions file MISSING → `_open_positions()` returns None → "open positions file unavailable or invalid; sizing refused". Owner has no positions.json ("none on file") — must mean an empty book, not a refusal. It also refuses whenever session ≠ latest bhav date (any re-run of an older session). ULTRA_HIGH would be silently zeroed (owner-rule breach). Codex parent "accepted after independent 289 tests".
**H1 HIGH — 7 red tests.** 5 sizing (`test_core_audit_fixes`, `test_ege_w0_profiles` ×4: `NameError theme_book` in the AST-extracted card_size harness, `KeyError experimentSleeve`, the B2 refusal); `test_lab_provenance` (LAB does not list the TEACHER:* lanes decisions writes); `test_structure` step order (stale test from the orchestrator's own 2026-11-01 wiring — structure runs before w2_wire by design; not Codex's).
**H2 HIGH — EP ladder answers nothing yet.** Default view (Choppy/Gap) "No plotted outcomes"; router-known 2 of 705 observations (Haiku: 1,206/1,209 UNKNOWN). Codex refused recomputed as-of router history after a 194/802-session cache disagreement and kept persisted-only state (history starts 2026-11-01). The router is a pure function of index bars ≤ t: root-cause the disagreement and recompute, rather than leave the ladder empty. The owner's "is 30 days right?" question is still unanswered on screen.
**H3 HIGH — IPO study not usable per class × state.** 20,373 rows are repeated daily attempts over 136 symbols, 177 state-known. Needs one event per base/breakout and the same router-history fix as H2.
**H4 HIGH (visual + lifecycle) — "Expired" on the best IPO names.** IPO screen ranks DHOOTTRANS #1 and SYMBIOTEC #7 near-buy (both EDGE) while their rows read "Expired"; RENTOMOJO decision row EXPIRED. Decisions lifecycle for IPO_WINDOW contradicts the IPO verdict.
**M1 — COMMAND filter overpromises.** `#command?eng=SAKATA_SHAKEOUT_RECLAIM` pill "Showing: Shakeout reclaim (33 stocks)" filters only the dipped panel (1 row, SKYGOLD); wheel and Other-setups ignore it; 32 names not reachable from COMMAND.
**M2 — two regime stories remain.** SETUPS "RECOVERING"; TODAY "LEGACY W3 DIP-BUY: RECOVERY · DAY 4" + "Legacy market checks · Recovering" beside CHOPPY · failed rally.
**M3 — COMMAND presence wheel clipped** at the panel bottom (labels cut: POONAWA…, …PLPHARMA).
**M4 — LAB ladder incomplete/inconsistent.** 9 lanes; TEACHER lanes absent (= H1 LAB test); "Unusual buying / presence: FAILED" with "no ledger".
**M5 — graph evidence.** 75 of 79 DONE nodes carry no `evidence` field; the reconciliation claim covered PE nodes only.
**L1** TONIGHT engine strip: count sits next to the following teacher name ("2 UMANG"). **L2** bhav crosscheck "Usecols … CLOSE_PRICE" on every content-date collision — crosscheck silently skipped. **L3** MARKET right-hand "day 4 after the flush" repeats the hero.

## Verified good
12/12 screens render, 0 console errors; honesty lines correctly say "stale since 30 Oct" / HOLDINGS "Showing 30 Oct; latest trading day 3 Nov"; MARKET single state hierarchy, readable router ticks, plain setup names, shared-scale legend; TONIGHT phase control relabelled (FLUSH DAY / BOUNCE / FAILED RALLY / ROTATION / TREND); engine elements ink/grey; filter pill + state panel link work; IPO screen surfaces ZETWERK/JPL/TONBO in its near-buy top 5 (correction to the 2026-11-04 answer: visible there, but not EDGE, not in decision lanes, not on COMMAND).

## Haiku findings rejected on spot-check
- "10 non-teacher rows sized/actionable" — these are the owner-approved experiment sleeve (PILOT, 2% × 0.125, ₹320–372 risk; plan §0 "keep the sleeve"). Not a violation.
- "dispatcher hard-suppresses out-of-state setups" — that is the polymorphic router by design; `shadow_would_fire` keeps the counts.
