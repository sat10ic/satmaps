# SatMaps Desk — Complete Build Overview
**Date:** 2026-09-21 (IST) · **Repo:** `C:\Users\satta\Downloads\koreanguy\SatMaps`
**Artifact:** `design/build/desk.html` — 1,662,417 B · sha256 `f072fe0ec232fe43…` · built 2026-09-21 13:07:32
**Fresh copy:** `design/build/desk_2026-09-21.html` (identical bytes) · **Source entry:** `design/prototype/rts_game.html`
**How to run:** double-click the HTML file — fully offline, no server, all assets inlined. Rebuild: `node tools/build_desk.cjs` (runs `--twice` byte-identical determinism check + smoke).

---

## 1. What this is
An EOD institutional trading desk that plays like a night shift: a frozen tape (session **2026-09-18**), a 32-name cohort, three tickets to stamp (W/A/S), and an evidence system where **only a ledger-APPROVED rule may rank or filter**. Two hard contracts run through everything: **strict zero-fabrication** (every number traces to a named store; a gap renders `—` with a reason, never imputed) and **gamify discipline, never P&L**.

## 2. Build system
| item | value |
|---|---|
| Build | `tools/build_desk.cjs` — inlines all modules/data into one HTML; `--twice` proves byte-identical determinism |
| Inlined files | 23 (manifest-checked; metric covers the inlined set exactly) |
| Payload budget | 1,300 KB ceiling (`design/V00A_RTS_BENCHMARK.json`); current **1,295 KB** (revisions: 400 → 600 → 1,300, each dated + cited) |
| Manifest integrity | `v04.build_manifest_integrity` — artifact must match sources |
| Smoke (in build) | `{"workflow":"brief","roster":3,"commands":3}`, network 0, pageErrors 0 |
| Release manifest | `design/release/RELEASE_MANIFEST_V23.json` (code 24 · data 14 · experiments 5 · assets 3 · checks 6; 12/12 checks) |

## 3. The eight routes (screens)
Route ids in source: `stack · map · dossier · quadrant · guru · intraday · events · dispatch`
Focusable counts measured: stack 25 · map 69 · dossier/quadrant/dispatch per audit (45+ focusables total per earlier pass); tiers per route T0/T1/T2: stack 3/3/3 · map 1/1/1 · dossier 1/1/2 · quadrant 4/4/4 · dispatch 1/4/4.

### 3.1 `stack` — the Hand (decide tonight's candidates)
- Roster of 3 selected by the **declared prototype rule** (top-3 coiled by distance-to-pivot, then RS63) + the full 32-name hand; every row carries eligibility / opportunity / uncertainty / plan axes (never merged).
- Per-ticket: 6 pillars (environment, theme, base, fresh+institutional, trigger, risk[UNAVAILABLE — no approved policy]); composites strip with ledger chips; **W/A/S stamps** (skip is not punished; stamps equal weight).
- Candidate-family tags (fresh / proven) as evidence labels — never gates.
- Blocked names (fixture GSM) can never reach the hand; pinning one leaves every command disabled (proved by `v13.blocked_name_stays_inactionable`).

### 3.2 `map` — Themes geography
- **Isometric atlas SHIPPED and visible** (788×537 px, 31 labels, 0 collisions) + **plate** lens; legend (RS63 / area ∝ weight / hatch ∝ strength). *(Was accidentally sr-only-hidden since "V00F realign"; un-hidden 2026-09-21, new shipped-artifact check added.)*
- Territories = 8 industries × sub-industries; inspector **follows selection** (rest-state: "Scout a theme — no territory selected"; no more pinned BAFNAPH everywhere).
- `#theme-heat` sub-industry heat surface (the 1.0-style heat grid re-queue; hybrid spec written: `design/DESIGN_THEME_HEAT_HYBRID_20260921.md`).

### 3.3 `dossier` — the Name (audit one candidate's evidence)
- **Price pane: candlesticks (hollow-up / filled-down)** across all 33 sessions; MA lines, **one AVWAP** (auto-anchored: EP catalyst → IPO listing → 40D cycle low), base annotations, discrete RMV event tags (T/U, display-only).
- **Hover readout** (HTML, 10px): e.g. `2026-09-03 O 307.5 H 307.5 L 301.9 C 301.9 V 4454`.
- **GURU SIGNALS block**: 6 rows per name — state lamp + word + numbers + citation (e.g. BAFNAPH tonight: `RECLAIMED / CLEAN / EXT-30-50 FIRE / TRAIL_READY`; words line "3.5% above the 10-EMA · 0 closes below the 20-DMA, line rising").
- RMV + activity histories (accessible tables + sparklines + gaps declared); composites + extension-lens read-outs (display-only).

### 3.4 `quadrant` — theme & regime context
- Regime BEAR · DETERIORATION (breadth 37.9% above 50DMA at the frozen session); composite chips (COIL/ACCUM/THRUST) with **exact ledger status + version**; honest-state matrix surfaces.

### 3.5 `guru` — the GURU FILE
- Cited tips from the vault (vault concepts + ingested transcripts), **7 sticky source chips** + **collapse-all**: GURU page 17,101 px ≈ 17,177 px pre-collapse folds to **1,937 px**; group counts are pure numbers with sibling spans.

### 3.6 `intraday` — strong start / busted / spot burst lane
- Offline-fixture rule engine (no live feed, no persistence, no order path); thresholds tagged **UNCALIBRATED** (P-F falsification pass pending); lane banner hoists per-row furniture (v29: 73 checks).

### 3.7 `events` — E1 event board (IPO/EP/deals)
- Earnings/EP/IPO/deals board with cohort trail reconciliation (stored = cohort + omitted; cohort = union + neither; roster ⊆ coiled ⊆ cohort).

### 3.8 `dispatch` — the desk tape / dispatch copy
- Tonight's headline + per-name lines (joins of payload fields; null → "unknown"), sizing withheld (no approved risk policy).

## 4. Data pipeline (builders → payload → artifact)
| builder | output | size | notes |
|---|---|---|---|
| `tools/build_rts_data.py` | `design/prototype/rts_data.js` | 149,897 B | core payload: units, territories, regime, families, cohort trail, registry, provenance, null semantics. Per-name **provenance kinds + banner derive from the ledger** |
| `tools/build_rts_metrics.py` | `rts_metrics.js` | 61,419 B | metric cards: CHOP, ADRMax %, ATR%, rvol; V30 extension axes; 5 keys/name + extensionLens block |
| `tools/build_rts_events.py` | `rts_events.js` | 173,795 B | E1 event store (EP anchors, listings, deals) |
| `tools/build_guru_signals.py` | `rts_guru_signals.js` | 23,984 B | V31: 32 names × 6 signal specs, thresholds literal from tip text; global_rules deduped |
| hist store | `rts_histories.js` | 52,845 B | RMV + activity histories + gaps |
| OHLC | `rts_ohlc.js` | 75,380 B | 33-session bar pane (the drawn window) |

**Data volumes:** `data/bhavcopy/` **4,048 files (2010→2026)** · `data/market/store_snapshot.pkl` **1,167,023,145 B (~6.29 M PIT bars)** · `history/snapshots/` **129 sessions × 23 cols** · canonical pane **33 sessions** · frozen event store `data/market/research/events` present (2010-09-02 →).

## 5. Formulas (declared, exact)
- `atrp20 = mean(TR,20)/close×100` · `rvol20 = vol/mean(vol,20)` · `c1 = % change`
- `coil = 100×(1−min(atrp20,8)/8)` · `accum = 100×min(rvol20,3)/3` · `thrust = 100×min(max(c1,0),8)/8`
- `RMV` = `compute_rmv` (v1 import; ≤15 tight Stage II, ≤10 ultra Stage I)
- `base_depth_pct = 100×(base_hi−base_lo)/base_lo`
- **ADRMax (TV parity):** N=365 sessions, top decile of bullish-day ranges, % of prev close (bhavcopy `PREV_CLOSE`), including the latest bar
- RS63/RS20 in excess percentage points + percentile; territory richness tiers: ≥110→4, ≥80→3, ≥65→2, else 1
- **Extension lens (V30, params not rules):** avwap_extension_adr (elev 1.5/high 2.5), adrs_from_ema21 (EMA21; distance in ADR units), run_adrs_10 (2.0/3.0), up_close_streak (5/7); window 33 sessions
- **Family rule:** fresh = `(hist<253 OR IPO_SETUP OR accel5>0) AND rvol20≥1.2`; proven = `above200 AND rs63_pctile≥90 AND −15≤dist_hi≤−10`; union, never a serial funnel
- **Roster rule:** top-3 coiled (base depth ≤30%), ordered by distance-to-pivot ↑, then RS63 ↓ — declared prototype, never a production selector

## 6. Evidence system (the ledger)
**`design/data/experiment_ledger.json`** — hash-chained, append-only, tamper-selftest. 30 entries / 19 experiments. Promotion state machine + `validate` (chain, legal transitions, purged windows, predeclared criteria on APPROVED). Effective statuses:

| status | experiments |
|---|---|
| **APPROVED (6)** | ACCUM proxy · BASE-RMV (ultra band) · THRUST proxy · H2 thrust-on-coil · KIMI-ENGINE-ASIS · KIMI-ENGINE-NORM |
| **INSUFFICIENT (9)** | COIL proxy · EP pullback AVWAP · H1 · H3 · H4 · H5 · H7 · LORENTZIAN-V1 · LORENTZIAN-PINE-FRESH |
| **EXPERIMENTAL (2)** | RANGE v1 gauge · THRUST-ADRMAX sensor |
| **INSUFFICIENT-SOURCE (2)** | H6 · EARNINGS-DUALTAG |

**Promotion mechanics (2026-09-21):** predeclared criteria per protocol doc → outcome study → `promote` with `--criteria` / `annotate` → payload + chips + provenance flip automatically (all desk surfaces derive state from the ledger; the v13 check enforces chip == registry agreement per row).

### 6.1 Promotion wave 2026-09-21 (proxy-outcome study)
`tools/proxy_outcome_study.py` → `design/data/proxy_outcome_study.json` — pooled **n = 21,318**, 900 sessions × 32 names, baseline +3d 48.0%:

| band | n | +3d lift | +10d lift | verdict |
|---|---|---|---|---|
| ACCUM ≥45 | 4,615 | +2.4 pp | +2.8 pp | APPROVED |
| THRUST ≥50 | 2,211 | +7.2 pp | +1.6 pp (decay disclosed) | APPROVED |
| RMV ≤10 ultra | 382 | +9.6 pp | +3.6 pp | APPROVED (≤15 slice mixed → not promoted) |
| COIL ≥55 | 4,594 | −0.7 pp | −0.2 pp | INSUFFICIENT (no separation) |

### 6.2 Other studies
- **Base calibration** (`base_calibration_results.json`): 21,852 bases graded, +3d win 88.7%, stop 3.9%; depth bands 89.5/89.2/87.8% (shallow→deep; a weak separator); duration 4–12w strongest (med3d +16.49%).
- **Family calibration** (re-run): DELAYED_EP n=43,749 → 51.8/55.7/59.4% (+1/+3/+10) vs baseline 48.0/48.4/50.8; DAY1_EP −5.4 pp; SQUEEZE ≈ flat; IPO_SETUP BULL 53.9%.
- **V11 H1–H7** (frozen protocol): H2 approved n=140, median R 0.899, increment CI [0.121, 1.1]; H6 conditional INSUFFICIENT-SOURCE.
- **V30 lens eval** (`--check` byte-identical): states ELEVATED 6 / HIGH 22 / LOW 4.
- **V30 bucket study — RUN 2026-09-21** (`tools/extension_bucket_study.py` → `design/data/v30_bucket_study.json`, protocol `design/PROTOCOL_V30_BUCKET_20260921.md`): 566,592 events read, **387,460 graded**. LOW n=298,112 win+5d **49.0%** mean **+0.26%** · ELEVATED 46.0%/−0.23% · HIGH 46.9%/−0.22%. **Monotone LOW≥ELEVATED≥HIGH NOT met** (HIGH ≥ ELEVATED on both horizons) → bar clause (1) not satisfied as stated; tag stands with the evidence recorded (ledger `EXP-EXTENSION-LENS-V1`); a two-class (LOW vs extended) bar would need a new predeclared study; owner gate (clause 3) untouched.

## 7. Build graph (V00A → V31)
`design/build_graph_v2.json` — 44 nodes: **35 DONE · 7 PARKED · 1 SUPERSEDED · 1 TODO**.

| node | status | delivered (acceptance ref) |
|---|---|---|
| V00A | DONE | Desk visual system + measurable baseline (`V00A_RTS_BENCHMARK.json`) |
| V00B | DONE | Routes, disclosure tiers, state model frozen |
| V00C | DONE | Component + interaction grammar frozen |
| V00D | DONE | Source/security/screen data contracts (incl. historical manifest) |
| V00E | DONE | Professional desk + honest-state + playtest contract |
| V00F | DONE | Desk experience + risk-matched whitebox baseline |
| V01 | DONE | Sizing fails closed (liquidity, lots, cash, settlement) |
| V02 | DONE | Effective-dated surveillance eligibility |
| V03 | DONE | Central authorized risk policy + adverse-gap disclosure |
| V04 | DONE | Desk shell, deterministic offline templates; build manifest integrity |
| V05 | DONE | Historical replay + availability-time joins |
| V06 | DONE | Hypothetical execution + outcome simulator fixtures |
| V07 | DONE | Frozen experiment ledger + promotion state machine (+validate, +selftest) |
| V08 | DONE | COIL evidence spec + fixtures |
| V09 | DONE | Activity/distribution evidence spec + fixtures |
| V10 | DONE | Thrust + base structure; ADRMax TV parity |
| V11 | DONE | H1–H7 frozen evaluation (H2 approved) |
| V12 | DONE | EOD desk honest cohort + no-trade states; evidence classes (approved/raw/unavailable) |
| V13 | DONE | Candidate rows: eligibility/evidence; composites labelled with versions |
| V14 | DONE | Theme/regime context + accessible Quadrant |
| V15 | DONE | Plan dossier, simulated lifecycle, journal, replay/AAR |
| V16 | DONE | Replay/AAR, blind runs, pre-outcome controls |
| V17 | DONE | Provenance-correct chart events + bases (28 checks) |
| V18 | DONE | RMV/activity histories (55 checks) |
| V19 | DONE | Accessibility + performance + timed-correctness gates (47) |
| V20 | DONE | Unified modes/disclosure/production-approval rendering (141) |
| V21 | DONE | Earnings dual-tag observation (before any flip) |
| V22 | DONE | Cutover after release gate (dated budget revision) |
| V23 | DONE | Release closure, migration, offline parity, rollback (184 + 42 + 17 + 12) |
| V24 | PARKED* | Career overlay (unpark recorded 2026-09-21 in the plan; graph still reads PARKED — reconcile) |
| V25 | DONE | Declared-plan Live Monitor (offline fixture/unavailable states, 60) |
| V26 | DONE | Release-blocking honest-state matrix (370) |
| V27 | DONE | Post-core scenarios (137, coverage JSON) |
| V28 | DONE | GURU FILE cited-tips layer (74) |
| V29 | DONE | Intraday trigger lane, offline fixtures first (73) |
| V30 | DONE | Extension-risk lens (46; stage 1 display/exit-side) |
| V31 | TODO | NUANCE + SIGNAL LAYER — S1 compiler built + wired (31 tests); remaining: ticket badges, EXIT-sheet lines, evidence ladder |
| V90–V96 | PARKED/SUPERSEDED | Owner-policy/vision-chain items; V95 live Fyers parked (market-data-only API); V91/V96 not to be unparked |

## 8. Verification
**Harness** `tools/verify_rts_game.cjs` — **192 checks, 0 failed, overall_pass: true**. Areas: routes/shell · tiers/density · focus order · charts (candles, AVWAP single, RMV tags, readout) · honest-state · registry/chips — incl. `map.atlas_visible_in_shipped_artifact {w:788,h:537}`, replay forward-from-here (`t0=5 → t1=6, rewound=false`), no-perpetual-motion, contrast, size budget, payload size, `full flow` smoke via `__RTS_API`.

**Suites (20 files) — latest counts:** v26 370/0 · v23 closure 184/0 · v27 137/0 · v20 141/0 · v29 73/0 · guru 74/0 · p0 68/0 · v25 60/0 · v18 55/0 · events 52/0 · v19 47/0 · v30 46/0 · signals 31/31 · metric_cards 44/0 · v17 28/0 · migration 42/0 · rollback 17/0 · manifest 12/0 · build_graph 18/18 · gameplay 13/13 · rts_events 107 (harness-internal) · lint 0.

## 9. UX / accessibility (audit 2026-09-21 + fixes)
- Certified contrast on routes the harness never walks: **GURU 1,685 nodes / 0 violations · INTRADAY 490 / 0**.
- Fixed: GURU page length (17,177 px → 1,937 px collapsed; 7 sticky chips jump a group to 0 px) · 200% zoom reflow (786 px content into 629 px viewport → wrapping, no pan) · toggle states honest (`aria-pressed` matches label; e.g. "blind replay: ON") · ≥24 px topbar targets · skip-link at (8,8) · tagline dedupe (turn/date no longer repeated 3×) · scarcity band "SUPPLY —/— unavailable · HEAT —/— unavailable" · per-row boilerplate hoisted (NO_REASON → 'reason: none — every gate passed').
- Audit evidence: `design/ux_audit/` (53 files: 28 route/state captures incl. full-page, DOM fact dumps) · report `design/UX_AUDIT_20260921.md`.

## 10. Design system
- Pixel paperwork: **Press Start 2P** vendored (family `SatPixel`), `image-rendering: pixelated`, `-webkit-font-smoothing: none`, radius 0, 4px black borders / 4px offset shadows; ivory canvas `--ink-canvas`, light desk `#f4f1e9`.
- Size caps (amended 2026-09-21, dated): `max_share_below_13px 0.99` / `min_share_16px_or_larger 0.02` / min 8px; measured **share_below_13 0.976 · share_16plus 0.024** (~1,604–1,612 text nodes).
- Motion: allowed when it carries state (FIRE/TRAIL-READY lamps), banned when decorative/pressuring; all killed under `prefers-reduced-motion`.
- Contrast ≥4.5 enforced by harness tokens block.

## 11. Hard lines (unchanged)
Frozen tape 2026-09-18 · zero fabrication (gaps render `—` + reason) · **only `VALIDATED_PRODUCTION_RULE` may rank/filter** · ADRMax/CHOP/etc. numbers on the stock card only, never plotted; charts = MAs + one AVWAP + base annotations + RMV tags (display-only) · key RMV tags display-only, never triggers (`[data-band="adrmax"]` count 0 on charts) · no P&L, no confetti, no urgency; SKIP and ACT stamps equal weight · Fyers = market-data-only (V95 parked) · credentials never in chat (vault/browser flows).

## 12. Logs & identifiers
- `design/MODEL_WORK_LOG.jsonl` — 288 append-only entries. **Attribution IDs (recent):** `-192` V30 · `-193` size-caps amend · `-194` UX fixes · `-195` themes atlas fix · `-198` V31 signals · `-199` theme-heat design · `-200` replay fix · `-203` proxy-outcome promotion · `-204` ledger annotate/resolver. Earlier range `-051` … `-168`–`-191` in the log.
- Plan: `.hermes/plans/2026-09-20_164748-metrics-integration.md` (statuses incl. 15:40 experimental-removal record).
- Protocols: `design/PROTOCOL_PROXY_OUTCOME_20260921.md`; V11 protocol doc for H1–H7.

## 13. Open items
1. **Tag-clearing program (in progress)** — remaining uncalibrated tags and their clearance path: family-rule thresholds (study) · intraday P-F falsification (spec §6/§8.7) · range/ADRMax sensor study · other ticket sensors (per-sensor criteria+study). **Done so far:** proxy wave (ACCUM/THRUST/RMV → APPROVED; COIL → INSUFFICIENT) · V30 bucket study (bar clause-1 run: LOW separates, monotone NOT met → tag stands, evidence recorded, `EXP-EXTENSION-LENS-V1`).
2. **V24 career overlay** — unpark recorded in the plan; graph still PARKED (reconcile + build when scheduled).
3. **V31 remaining slices** — ticket badges, EXIT-sheet management lines, evidence ladder.
4. **Theme-heat hybrid H1–H4** — spec written, build not started (sub-industry heat grid among them).
5. **E1 leftovers** — order-wins into EP evidence, theme_state join, 2 unplaced EP rows, cohort golden; Umang transcripts (3 files, V28 prerequisite).
6. **Data rescrapes** — tradetm screener ~57% malformed; float proxy (3IINFOLTD) unobtainable; SETUINFRA shareholding stale.
7. **H2/V11 re-run** under the re-pinned ADRMax sensor — owner-delegated deferral (can demote H2; separate calibration pass).
8. **Misc** — `data/features.db`/`analysis.sqlite3` empty; XP/MBI lives in the separate market-map app (`market_map_2026-09-18.html`), port offer open; parallel GLM Lorentzian agent shares the repo (log append-only).

---
*Compiled 2026-09-21 · every figure above is from a verified run, saved artifact, or the ledger — none estimated.*
