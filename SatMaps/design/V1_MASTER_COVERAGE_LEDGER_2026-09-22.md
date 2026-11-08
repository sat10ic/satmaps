> **Status (2026-09-26): HISTORICAL.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# V1_MASTER coverage ledger — every point mapped, homed, closable

Date: 2026-09-22 02:52 IST · Owner directive: *"ensure each and every point on the V1_Master md is covered and closed."*
Companion plan: `.hermes/plans/2026-09-22_023654-v1-redesign-partA-realignment.md` (phases A: P0–P8, tail, A.1, Part B T-series, close-out).
Status key: **CLOSED** = implemented + verified on the artifact · **SCHEDULED** = has a home + acceptance in the plan · **NEW** = added by this audit (was missing from the plan).

---

## §1 What's fixed since September (credit) — verify, then CLOSE

| Item | Status | Evidence to re-check |
|---|---|---|
| Stop-in-ADR unit error | CLOSED | `app.js` `((pivot-stop)/pivot*100)/adrVal`; re-verified 2026-09-22 (CENTUM 4.1465→4.1 ADR) |
| 200DMA fail-closed | CLOSED | `build_theme_matrix.py` `above_50dma is True and above_200dma is True` |
| Text < 11px 94.8%→0.8% | CLOSED | Checkpoint H re-asserts ≥11px at 0 |
| Contrast 61.6%→2.1% | SCHEDULED | Checkpoint H targets **0** failures (current 2.1% closes there) |
| Shortlist ranked 16/15, 3 NEW | CLOSED | verified live |
| Base-rate claim measured (n=413) | CLOSED | measured earlier; keep in P8 copy |
| Capital settings unified | CLOSED | 150000 / 2% |
| Card consequence/why/geometry/meters/lights | CLOSED | R2a+R2b verified on `f37ba114287a59b5` |
| Window label restored | CLOSED | keep through P3 |

## §2 Trade plans

| Item | Home | Acceptance |
|---|---|---|
| §2.1 per-family stats | T6 input | calibration baseline table |
| **T1** wideBase on published levels | P2a | one computation after base-store override; REFEX gate==plan levels |
| **T2** wide stops sized-down + flagged | P2b | `wide stop · smaller size` flag; shares shrink; refuse only >25%/<1sh/viability |
| **T3** plan ignores current price | P2b | entry states at/extended/chase/wait; re-plan from px; never hidden |
| **T4** tautological ✓ | P2b | ✓ only when `stopBand==='normal'`; Checkpoint B count 0 otherwise |
| **T5** target = pivot+2.5×risk | P2a+P2b | structural target emitted; `rr` computed honestly; R:R real |
| **T6** whole-base stops | P2a | per-setup stops per §2.4 rulebook (all 10 family rows) |
| **T7** UNVERIFIED uses thrust-day H-L | P2a | stop = signal-day low, capped 2.5 ADR; volume-confirm entry |
| **T8** chart duplicates ungated formula | P2b | chart calls `computeLevels()`; same gates; Checkpoint B cross-surface match |
| **T9** ADR-arithmetic management text | P2b | breakeven +1R; trail 10 EMA / higher lows; no "upper ADR band" text |
| **T10** evidence tags publish plans | P2a | only true non-trigger tags stay evidence-only; O8 grants EP_AHEAD/AVWAP_PP their own plans |
| §2.3 REFEX case | P2 fixture + P3 | REFEX fixture (126 sh, 2.2 ADR stop) + pattern named on card |
| §2.4 rulebook (10 rows) | P2a | emitted per-family pivot/stop/target match table |
| §2.5 dynamic entry/stop bands + risk profile | P2b | bands implemented exactly; `STATE.riskProfile`; help text line (10 losses ≈ −18%/−26%) |
| **§2.6 calibration run** | **NEW — T6** | report: per-family buckets by distance-past-pivot, forward R at +5/+10/+20 net of costs, wait threshold where expectancy turns negative, IPO age splits; then **P2d** applies measured bands with a before/after table |
| §2.7 O1–O10 revisions | P2b | wide-base grade-not-remove; position-relative ADTV (₹0.25Cr floor, dimmed); T2T off + chip; circuit grade; gates continuation-only; distHi continuation-only; IPO depth 28% (35% ≤30 sess); EP_AHEAD/AVWAP_PP own plans; DELIV− flag not gate; all-ranked top-8 density |
| §2.7 kept hard rules | P2a/P2b | GSM2+ exclusion (verify exists), >25% refuse, <1 sh/viability, SME 1-lot flag |

## §3 Other correctness

| Item | Home | Acceptance |
|---|---|---|
| C1 WS retries forever | Tail | capped retries → "live offline" |
| C2 suppression undercounts | L4 | corrected total incl. wide-base (after O1 flip: removals become grades — recount what suppression means; show funnel per §7.4) |
| C3 band-3 sizing re-derives shares | P2b | uses `computeLevels().shares` |
| C4 confidence awards missing factors | P2a | renormalised; `qScore @n/8` emitted |
| C5 ASM/GSM never merged | P2a+P3 | merged per-symbol stage + card chip |
| C6 .thin-tag contrast | CLOSED | `#fbbf24` + hatch shipped |
| C7 seven `.bak_*` | P1 | deleted |
| C8 marquee | CLOSED | static strips shipped |

## §4 Chart and indicators

| Item | Home | Acceptance |
|---|---|---|
| §4.1 verdicts (candles/vol/AVWAP/base box/tight zones/strip/squeeze/Donchian correct) | keep | no action; regression-guarded by checkpoints |
| EMA 10/20 inaccurate + dossier mismatch | §4.2#1 → Tail | EMA10/20/50 series shipped from Python (full-history); one number everywhere |
| Hover readout comment mismatch | P2b | comment matches behavior (or ChopScore implemented) |
| `calculateAdrBand` dead | P2b | deleted |
| Missing close → 0 | P2b | `null` never 0 |
| **§4.2 #3 nearest-session fallback ±2** | **NEW — Tail** | AVWAP/base-start anchors use ±2-session fallback and say so when used |
| **§4.2 #4 suppression notes for missing layers** | **NEW — Tail** | `needs 20 bars` / `anchor unavailable` shown, not silent |
| §4.2 #7 canvas sharpness | P1 checkpoint | `canvasCrispness()` all-pass decides |
| §4.3 layer defaults + 8 visual bullets | Tail checklist | on/off defaults; toggle glyphs; volume-off collapse; tight-zone hatch; Donchian grey dash; strip/squeeze labels; right-axis tag stacking; base-start label lane |

## §5 The stock card

| Item | Home | Acceptance |
|---|---|---|
| §5.1 all 10 problems | P3 | sign one-convention; meter bands; `?` gone/tooltipped; ≤2 badges; "risk" once; phrasing copy; named blanks; lights 12px; ADR MAX removed; pattern name leads |
| §5.2 adapt/adopt/keep/skip | P3 | fixed-width cells; mono rank; dashed trigger+stop on mini-candles; 4-band stop words; Words/Numbers; `Q @n/8`; **freshness badge**; named reasons; hover lift; keeps (annotations, analogs, management, Z-meter); skips (4 objective chips, AI chips) |
| §5.3 merged card layout | P3 | implemented verbatim incl. extended/chase/wait variants |
| §5.4 card rules | P3 + Checkpoint C | all five rules asserted |

## §6 Beginner mode

| Item | Home | Acceptance |
|---|---|---|
| §6.1 ten slop instances | P8 | each named instance deleted (bannedAudit 0) |
| §6.2 replacement | P8 + P4 + P6 | regime word + ribbon + 3-line brief + card rows; Story always charts; Watchlist days+flags; Words/Numbers labels |

## §7 Design direction

| Item | Home | Acceptance |
|---|---|---|
| §7.1 rules 1–6 | P1/P3/P8 | units+window+n; no unwritten sentences; one grammar two voices; motion follows change; one 30px hero; ✓ only when tested |
| §7.2 tokens | P1 | guide §1.2 block; **NEW — fonts vendored (inlined woff2; fallback stack documented if unavailable)**; icons manifest → P8; contrast re-check after |
| §7.3 L1–L15 | Tail | all 15, cheapest-first; no looping blinks; L15 live-only ≤1/s |
| §7.4 per-screen tweaks | Tail checklist | header 120px+⚙View; tape; tiles (grouped+sparkline); themes (medallions/slope/concentration); map chips (.num/▲▼/rail/1 badge/sparkline/ADTV hover); matrix (sticky/right-aligned/shape token); **scatter row SUPERSEDED by P5 Flow** (logged); RRG fixes; radar lanes+counts+funnel; drawer tiers; settings Policy/Gates/Services + what-each-removes; suppression proportional bar |

## §8 Harvest

| Item | Home | Acceptance |
|---|---|---|
| ADTV in sizing cap | P2b (O2) | position ≤3% ADTV (5% aggressive) |
| Regime as risk governor | P2b | ±0.5 ADR bands |
| Overextension veto (distHi, z) | P2b (O6 scope) | continuation families only |
| Anti-chase + wide-stop guards | P2b | entry states + stop bands |
| **Float % as scarcity axis** | **NEW — Tail** | data check first: if float% is not in the store, document unavailability in one line and close as unavailable; never gate on it |
| **Duplicate tightness/delivery signals reconciled** | **NEW — Tail** | one signal per concept (RMV vs tight flags; delivery flags) |
| **Net reactor pressure** | **NEW — Tail** | one line on card meta or fold into pattern context |
| **EP ticket fields (ep_earnings.jsonl)** | **NEW — Tail** | read the file; surface the fields it actually has (or document empty) |
| **Copy-paste order block** | **NEW — Tail** | an order text block on the card/drawer, format-only, no backend |
| "N of M detectors" as fact | P2a+P3 | `qCoverage @n/8` + detector count line |
| **Designed no-trade state** | **NEW — P8/Tail** | empty states designed (no setups tonight; withheld; refused) |
| COIL/ACCUM composites, weekly base-depth tiers | OUT (documented) | measure-first; explicitly deferred in §10 of the plan |

## §9 Build order — the plan's spine (P0 toolkit → … → §8 harvest) ✓ SCHEDULED
## Risks — plan §10 ✓ carried

---

## Audit gaps found and closed by this ledger
1. **§2.6 calibration** had no work item → now **T6 (+ P2d)**.
2. **§4.2 #3/#4** (anchor fallback, suppression notes) → Tail items.
3. **§7.2 fonts** (inline woff2) → P1 step.
4. **§8 five picks** (float%, duplicate signals, reactor pressure, EP tickets, order block) + **no-trade state** → Tail/P8 items.
5. **§5.2 freshness badge** → P3 (was implicit).
6. Master §7.4 scatter row **superseded** by the guide's Breadth Flow — logged, not silently dropped.

**Rule going forward:** the reconcile pass (plan §6) re-diffs this ledger against the master after every 2–3 phase tasks; an item moves to CLOSED only with an artifact-verified evidence line here.

---

## Progress log (artifact-verified closures)

- **P0** — `tools/visual_audit.cjs` + `00_baseline`: my third run 0 mismatches vs the agent's; baseline 42 contrast / 9px / 4 banned strings / 7 emoji. (build `f37ba114287a59b5` era)
- **P1** — bundle registration + `motion.js` + tokens + `.bak` cleanup; Checkpoint A PASS (d3.treemap live, tokens resolve, spring 38/38). Build `adc260459f31fc6e`.
- **P2a** — builder plan engine (planFamily/Pivot/Stop/Target/patternName/listedSessions), T1 wideBase from published levels, C4 qScore/qCoverage, C5 survStage; probe 52/52; REFEX live 297.00/278.65 (wb false). Build `f151785b85bbba40`.
- **P2b** — `computeLevels` rewrite + all surfaces + `tools/test_levels.cjs` 60/0 + HUD leave-branch fix; Checkpoint B PASS (cross-surface agreement; one strip band-word defect found+fixed). Build `75645872760dc485`.
- **P3** — `renderStockCard` one component (Pro+Beginner), removals done (`?`, ADR MAX, RISK, FORMING/PRIOR, `2.5R` labels), named reasons; Checkpoint C PASS after a 3-defect fix round (head wrap, dot contrast, no-clamp reasons); card-scope contrast 0. Build `cb420f89bb3c76e6`.
- **P4** — heatmap (d3 treemap, exact palette/labels/hover/zoom/wave); harness 110/0; Checkpoint D PASS (fps 59.9 during zoom; vision clean). **Owner gate D pending (sub-pixel tiles a/b/c)**. Build `42d65a5887c0643b`.
- **T1** — track-record engine over 130 snapshots: 147/147 fixtures, 0 published-day mismatches, full file `fd94d2d6…` (22.8 MB).
- **T2** — `trackRecordGz` packaged + embedded: 186/186, 0 mismatches, in-page decode 64+48 ms; honest floor 2.86 MB (budget OPEN, precision kept). Build `16c00e64a4ef8fdc`.
- **T3** — Track-record tab (130 days, tier chips, open cells never zero-filled, basis chips, decode-once 64 ms). Harness 52/0 + probe 36/0. Build `9ce823d3c4f3d8cf`.
- **T4** — freshness check wired (22/22; warn-only, exact refresh commands).
- **TAIL-1** — C1 retry cap → `live offline`; ±2-session anchor fallback with honest off-notes; "needs 20 bars / anchor unavailable" layer notes; `--motion-settle` assertions retired. Receipts 35/0, 50/0, 101/0. Build `pre-tail1` era → current.
- **TAIL-2** — TAIL-1 re-verified on an independent route (c1 35/0, anchor-note 50/0, v19_gates 47/0, layer_smoke 101/0, stagepill + rankstrip PASSED) and the layer-note chip gated on the built artifact: §4.2 #4 **CLOSED** — `cw-layer-note` rendered at 10px (below the ≥11px floor) → fixed to 11px in `ui/js/chart_tv.js:357`; chip measured 214×17 inside the canvas at 1440×900 and 1258×622, contrast 12.68:1 from PNG pixels, both note cases (`needs 20 bars of history (has 13)`, `anchor unavailable for this symbol`) + the clear path pass. Build `73ac1cd628e2378c` (`BUILD EXIT: 0` 07:48:28). Evidence: `design/archive/market_map_check_20260921/layernote_gate_notes_20260922.md` + `gate_note11_*.png`.
- **TAIL-2 (RTS)** — pre-existing red in `tools/verify_rts_game.cjs` `v00d` (stale pin 3077/3045 vs the store's 3078/3046, second route `history/snapshots/2026-09-21.parquet` = 3078 rows) re-pinned → suite **192/0**. Evidence: `v00d_pin_notes_20260922.md`.
- **A7 (TV batch)** — rme250 warm-store loader: check PASS, stage suite 84/84, artifact diff clean (0 → 2,025/2,593 non-null).
- **Gate D** — **APPROVED (owner, option a, 2026-09-22)**: the heatmap now counts sub-pixel tiles and their turnover share and states it in the footer (`… · N tiles too small to draw (x.xx% of turnover)`), rendered only when the count is non-zero (fixtures stay byte-clean). Implemented in `ui/js/heatmap.js` (stats at create + footer at `buildLegend`); visible on the next build.
- **P5** — Breadth Flow (replaces scatter; 12 real columns, sums invariant, springs/Play/drill/hover/brush/lens/shortlist): harness 167/0; **Checkpoint E PASS** (fps 59.9, drill 100%, hover complete) after a 3-defect fix round (mode-restore heatmap mount, sub-pixel criterion unified via `drawableRect`, pseudo-bucket exclusion + corner disclosure). **Gate E APPROVED (owner, 2026-09-22).** Build `f276efd34b29f728`.
- **tvval(b)** — stage-batch provenance saved (`indicators/20_trend/STAGE_BATCH_20260922.md`).
- **P6** — Breadth Command screen (regime bands, 7 canvases, 4 lamps, scrub/pin); **Checkpoint F PASS** (lamps honest: 0/4 lit on 2026-09-21). Build `a340eb987c4d0407`. Log `attr-satmaps-redesign-P6-20260922-034`; duplicate-dispatch race halted with zero repo writes (`p6_race_note_20260922.md`).
- **P7** — morph + §7.2 micro-physics; my gate on the shipped artifact found the morph reading a stale target rect (26.30 px) — fixed with `MORPH_RELOCK_MS` relock. Gate 50/2: mini-chart fps 20.0 FAIL + max frame 66.7 ms FAIL. Build `952eff09d131a3a2` (relock included). Evidence `p7_verify_notes_20260922.md`; log `attr-satmaps-p7-verify-20260922-036`.
- **P9 (Checkpoint G close)** — backdrop-blur suppression during a morph's flight (`mp-fly`); measured 60 fps / max 33 ms in flight (was 20.0 fps / 66.7 ms). Artifact `a5412358ce3d54ed` (14,414,965 B, exit 0 12:50); gate **51/1** (run 2); the last red is the workspace's own open-render spike — present with the morph fully OFF (50–67 ms) — carried as a named residual, not Phase 7's. Harnesses 86/0 + 54/0. Evidence `p9_verify_notes_20260922.md` + `p9_morph_{mid,end}_1440x900.png`; log `attr-satmaps-p9-blurfix-20260922-038`. **Checkpoint G PASS for Phase 7.** Next queue step: **Phase 8** (slop deletions / icons manifest / designed no-trade states).
- **DATA-16Y** — stores on disk and independently accepted (read-only): `breadth_16y.parquet` (3,952 sessions, sha `37199544088207ff`), `regime_16y.parquet` (sha `992d9f14df218d9f`), `panel_16y.parquet` (1.34 GB); 130-session overlap vs `regime.parquet`: 0 mismatches except 4 `vol_ratio` cells at a 2-dp rounding boundary. Evidence `p7_verify_notes_20260922.md`; log `attr-satmaps-16y-verify-20260922-037`. Open: L1 panel verifier run, L3 calibration join.

## 2026-09-23 — Gate K owner verdict + re-run (attr-satmaps-redesign-K-20260923-002)
Owner (quoted): "Keep the 53 width refusals. Do not change the room bands in levels.js. stopRoomAdr measures how
far the stop sits beyond ordinary daily movement; the 25% ceiling measures whether the stop is too wide to accept.
A stop can truthfully be "roomy" on the first axis and refused on the second." … "The measured 53 are not evidence
for changing the risk policy." … "leave the checkpoint open until its invalid assertion is replaced and rerun."
Action: tools/k_gate.cjs — the invalid "roomy/OK ⇏ refuse" assertion REPLACED by the owner's four checks; re-run on
market_map_2026-09-22.html (6f86893abb00278c): 22/22 PASS — room word = its ADR value 935/935 (0 mismatches);
every width refusal shows the >25% reason 53/53; liquidity/cost refusals reasoned 156/156 (split width 53 ·
illiquid 23 · cost 80 · noSize 0 · unclassified 0); no refused plan reads READY/TRADEABLE 156/156. Evidence rows
kept (53 width refusals, lowest 2.86 ADR; roomy|refuse 123, tight|refuse 6, OK|refuse 17).
Residuals acknowledged as unfinished dependencies (NOT passed, no placeholders invented): the grade chip (hook only,
grading not built), cleanliness "—" (no chopscore in the payload), 40-bar expanded chart (120-bar = P1-16).
Fresh-IPO answers (owner, 2026-09-23): (1) source confirmed https://www.nseindia.com/ipo-tracker?type=ipo_year —
record as source_url; download time still unrecorded. (2) SME placement + (3) the ₹5cr rule: recommendations sent.

## 2026-09-23 — fresh-IPO owner calls (attr-satmaps-redesign-IR-20260923-003)
Owner (quoted, condensed): (1) "Same fresh-IPO radar, separate Mainboard and SME lanes. Default to Mainboard; keep
SME one click away, with its own ranking and an unmistakable label. Do not mix them in one top-three list." SME
stays Watch (not Ready) until actual lot size, trading mode and execution checks are known (NSE Emerge market lots /
call auctions). (2) "Replace the flat ₹5cr early-life test with position-relative capacity, provisionally" — use
exchange-reported daily turnover (not close x volume); after three completed post-listing sessions
safeTurnover = min(median(last three non-listing sessions), latest session), listing day excluded; apply the
existing participation cap, then the existing risk/exposure/cost-floor checks; SME → shares floored to whole market
lots; no affordable full lot → Watch; ₹5cr must not veto a small viable plan nor certify a large one.
GUARD: "This is a proposed rule, not approval to change computeLevels or the current 1%/2% settings." Validate on
point-in-time IPO replays including next-session fills and circuits before enabling Ready. Risks carried: EOD
turnover = past trading, not available liquidity at the trigger; SME lot/auction gap. Folded into plan 3 P3-08
items 3/5/9; IPO_CAPACITY_RULE to be implemented as a flagged provisional layer that RUNS the existing checks.

## 2026-09-23 — Part K (FZ) + C7/C1–C6 landed and verified (attr-satmaps-redesign-FZ-20260923-004)
Artifact d11b9fb940b8284e (18,248,161 B, EXIT 0, 02:45:37, freshness 0). Carries: P0–P8 + A.1 + M1–M6 + XP + the
Unidesk row + Part K (cohorts/status ladder/Focus card/zone log) + C7 (annotations; the RMV strip deleted, ui/ grep
0) + chart C1–C6 + the builder C7.1 series (rmvR ints + ema10S/20S/50S floats — orchestrator patch).
Receipts (all re-run by the orchestrator): fz_probe 19/0 on the artifact (incl. the builder-zone==UI-zone stamp
row; epEvent 1383/1383 comparable exact); c7_capture 12/12 verdicts true (ENGINERSIN 4 callouts, DMCC 4; overlap
audits 0; HUD "RMV 63 (raw) · 37 (5-bar avg)"); visual_audit H_stamp: contrast 0/248, min font 11, overflow/
overlap 0, console/page errors 0, fps 59.9, banned clean; test_levels 67/0; test_chart_annot PASS.
Fixes inside this step: the epEvent shifted-bar bug (538/2573 rows skipped-session names; sym_dates mapping) + the
filing-pick rule (most recent filing whose reaction session <= tonight; the 3-60 window gates the COHORT only) +
the builder zone-status drift (_highs/_lows/_closes never populated in the Python pass -> Breakout/VCP/Coiling/
Pullback could never fire) + the zone log same-session REPLACE rule (last build wins; log now
INDSWFTLAB/BLUESTONE/WELSPUNLIV for 2026-09-22).
OPEN (owner): Gate FZ (quoted approval) + C7's two owner checks (the TSLA-reference side-by-side; the 10-chart
agreement test before annotations ship default-on).


## 2026-09-23 — P3-08 IR slice 1: the fresh-IPO identity layer landed and verified (attr-satmaps-redesign-IR-20260923-005)
Builder-side slice only (no ui/**). Artifact rebuilt: market_map_2026-09-22.html 18,379,764 B, sha256
0fbc013d2de2c29f0d6fe1172db797bffddd3f6834a1a374a74c6fe61353a6cb, EXIT 0 (log design/archive/
market_map_check_20260921/rebuild_ir.log); the FZ-approved build d11b9fb940b8284e is kept as
market_map_2026-09-22.pre-ir.html. Carries: the identity ingest of design/data/ipo_in_year_2026-09-23.csv
(SHA BC19109E…20EE4, 199 rows, provenance nseindia IPO tracker, owner-attested) keyed by exchange+symbol+
listing-date with source_file/source_url/sha256/ingested_at/first_seen_at/source_as_of/identity_state; the
refresh checks (fileAgeDays 0, maxListingDate 2026-09-21, dupKeys 0, futureDates 0, invalidPrices 1,
countDelta via design/data/ipo_identity_ingest_state.json); the join before setup generation exposing
listed / listedSessions / ipoOrigin / ipoIdentityState / firstSeenAt / issuePrice / listingDayClose; 83
unmapped symbols as audit count + non-tradable discovery rows (no fabricated candles); no backfill into
historical replays (ipoIdentity.replayPolicy). Register: design/archive/market_map_check_20260921/
ir_identity_reconcile_20260923.md (+ .json) — **199 source rows / 199 unique keys / 116 matched / 11 newly
mapped / 0 conflicts / 83 absent (sme-series 74, not-traded-on-session 8, UNRESOLVED 1)**; the 11 false
ipo flags are ALL master-absent rows (EQUITY_L newest 2026-09-15, SME_EQUITY_L 2026-09-11) whose listing
date both masters cannot supply; every one of the 105 already-flagged rows agrees with the source to the
day; 0 false positives.
Receipts re-run by the orchestrator in the 03:0x heartbeat: sha256 + size by hand; a SECOND, INDEPENDENT
route (CSV symbols × data/bhavcopy/sec_bhavdata_full_22092026.csv) reproducing 116 matched / 83 absent and
the 74+9 split; the reconcile script re-run (exit 0, deterministic); fz_probe 19/0 on the joined artifact
(views/build_checkpoints/FZ_verify_postir_0340) and on the pre-join FZ build (FZ_verify_0305); test_levels
67/0; find ui -newer artifact = 0.
OPEN: IR slice 2 (the funnel / status ladder item 3 + ranking item 4 + the two-lane `New listings` radar
strip item 5 + the IR captures + IPO_CAPACITY_RULE) — nothing of it exists in the payload yet and Ready stays
DISABLED for fresh IPOs until the capacity rule is validated on point-in-time IPO replays. Owner gate FZ
(quoted approval) and C7's two owner checks still open. UNRESOLVED: LEAP (provisional, non-tradable, no
mechanism claimed); why 8 names stopped trading; CSV row-level external verification.


## 2026-09-23 — P3-08 IR slice 2: the fresh-IPO funnel + ranking (builder) and the two-lane `New listings` strip (UI), verified (attr-satmaps-redesign-IR2V-20260923-008 / …-IR2FIX-20260923-009)
Contract frozen first (design/archive/market_map_check_20260921/ir2_contract_20260923.md, payload.ipoRadar), then two
parallel writers on disjoint files. Artifact rebuilt: market_map_2026-09-22.html 18,542,840 B, sha256
962aaad1f7c6cfdbe4eae5522804bd9a880a59cc974f7c763884cdaeb4f590c3, EXIT 0 (rebuild_ir2.log); ui newer than the artifact 0.
Carries: the funnel (Discover -> Early demand -> Formation -> Supply absorption -> Relative demand -> Pivot/extension ->
Tradeability) with per-rung pass/fail + clause + values, a separate flagged PROVISIONAL IPO_CAPACITY_RULE layer
(exchange-reported turnover, listing day excluded, safeTurnover = min(median of the last three non-listing sessions,
latest), participation cap then the existing checks, SME lots floored), lane-separate ranking with evidence + first
blocking reason, and the `New listings` strip ABOVE the Part K cards in both hosts with two lanes (Mainboard 23
default / SME 0 one click away), day chips, 5-candle microcharts, since-first-close, turnover observed 3d, pattern +
near-miss pills, text lamps, age bars, inline why-here/why-not-Ready and a click -> chart + evidence panel.
Receipts re-run by the orchestrator: test_ipo_radar 280/0; test_levels 67/0; fz_probe 19/0 on the new artifact; my own
payload-contract script 0 FAIL (no green lamp, no Ready, readyEnabled false, lanes <=3 rows, 30 fresh rows carrying
the full key set, KANOHAR + GLASSWALL by identity); real-payload browser gate at 1440x900 + 1258x622 (0 clipped labels,
0 collisions, 0 console errors, strip above #fz-zone, evidence panel 314 px). Ready stays DISABLED for fresh IPOs.
FIXED in this window (…-IR2FIX-009): ui/js/chart_tv.js drawLevelTags() crashed with 'Cannot read properties of
undefined (reading tagY)' when the off-pane filter emptied the level-tag stack (fresh IPOs AND DMCC); guard added
('if (!items.length) { ctx.restore(); return; }'), proven 10 errors -> 0 on the same 6-open sequence; a rebuild was
launched at the end of the window (rebuild_ir2fix.log).
OPEN: vsNiftyPct null on all 30 rows (no NIFTY 50 series loaded; builder benchmark is an equal-weight universe median
exposed as vsUniversePct) — item 5's `vs Nifty` column prints 'unavailable' everywhere; tools/ipo_radar_ui_probe.cjs is
fixture-pinned and needs a --real mode; P3-08 item 6 (warm-up + pattern fixtures, KANOHAR/GLASSWALL case replays with
next-day fillability, post-rebuild IR captures) not done; items 7/8 not started.

## 2026-09-23 — owner review: FZ contradictions + C7 open + the IPO strip redesign (attr-satmaps-redesign-FZREV-20260923-005)
Owner (quoted, condensed) on FZ_verify_postir2fix_0525: "All three closes are already above their copied buy trigger.
BLUESTONE and WELSPUNLIV also closed above their own skip-above prices, yet appear under Tomorrow. Every
earnings-day high warning alert sits below its stop, so it cannot warn before that stop. The cards require CHOP or
better while displaying BEAR and CHOP exit defaults. The Beginner capture shows no Focus Zone candidates for the
same session that Pro shows three; that difference needs an explicit rule or correction." K1.2: "keep the numeric
translations provisional, not confirm them as trading policy from this gate." C7: "I found no TSLA reference or ten
hand-labelled 120-bar charts in the supplied files; the current HTML contains at most 40 bars per symbol. The
specified >=80% agreement test therefore cannot be run or claimed. Until it is, follow the written fallback: only
tight and breakout default-on." IPO radar: "an honest diagnostic readout, but not the visual bird's-eye view I
envisioned ... the same verdict appears three times per row ... I'd make the default view a visual scouting strip"
(header Mainboard 23 | SME 0 · Ready checks pending; per row day N/15 + a large candle chart ~1/3 of the row with a
pivot line + contraction marks + ONE reason on the surface + View chart; the trace in an expandable panel; motion
only on state change; "No fresh IPO ready to watch tonight" + a quieter Newly listed strip; green/Ready unavailable
until the capacity rule + pattern checks are approved).
Actions: 4 FZ contradictions + the C7 default-on fallback + the K1.2 provisional rule folded into the RUNNING Part A
lane (steer, 2026-09-23); the IPO strip redesign written as plan 3 P3-70 (+ P3-71 the agreement-test assets, P3-72
the IR fix queue behind Part A). No FZ gate is signed; C7 stays OPEN.

## 2026-09-23 — Part A + IR identity landed; Gates S + FZ SELF-SIGNED (DEC-002) (attr-satmaps-redesign-PA-20260923-006)
Part A (deleg_d825f7f4 task 1): Gate S package 33/33 PASS — buckets 423 ready · 5 almost · 128 hidden; 0 dimmed;
0 dupes (556/556); A4 sentences 423/423 exact; ladder worst 0.000px (428 dots); heat 3.689506666666668 = hand sum;
A11 chips from DATA.outcomes.families/regimes (BEAR 16.1%, n=1960); A12 +106 new / −0 dropped; A13 map ≤1px.
FZ decision board: lamp WATCH · BEAR 3/3; un-crossed re-arm levels (417/950/224) + 'extended — wait for a pullback';
warnings dropped → 20-EMA in (stop, close) (364.48/846.77/203.50); live-regime WATCH + EXIT labels; beginner zone
fixed (renderS1 allRows ReferenceError → allActiveRows) = INDSWFTLAB/BLUESTONE/WELSPUNLIV; C7 default-on
[tight, breakout] one constant; drawer context restored + 'target already passed; R:R unavailable' identical on
drawer/card/copied plan; FZ chart 718×160 = 4.49:1 candles (was 1208×69), expanded mini 64px → line.
IR identity (task 2): design/data/ipo_identity.parquet 199×29 (verified 198 · provisional 1 LEAP · conflict 0);
reconciliation: the 11 false flags RESOLVED (stale masters named per row), the 83 = 74 SME-series + 8 not-traded + 1
UNRESOLVED (LEAP); ipoOrigin mainboard 116 / sme 74 / null 9; observedTurnover3 hand-checked (KANOHAR 460.95cr,
GLASSWALL 2167.56cr, STEAMHOUSE 231.96cr, LCCPROJECT 93.15cr, RENTOMOJO 181.20cr); guard proved: computeLevels
untouched, readyDisabled true, fresh rows Ready = 0. Probe 15/15.
GATE SIGNATURES (self-signed per DEC-002, owner reviews later): Gate S = PASS with caveats (Words capture shows the
Beginner Tonight hand-off; the Safe-Execution label hit lands next build; A12's 106-vs-229 stated). Gate FZ = PASS
with caveats (K1.2 stays provisional; the zone-first composition noted). C7 = OPEN (the agreement test needs the
owner's labels; P3-71 will ship the 10×120-bar sheets).

## 2026-09-23 — artifact 8991dfedf77fb3b7: Gate S 33/33 + FZ 19/19 re-verified on the real build (attr-…-007)
The 07:36 build carries Part A + the FZ decision board + the IR identity/capacity fields + the chart fix + C7
default-on. Orchestrator re-runs on the artifact: pa_probe 33/33 (buckets 423/5/128 · 0 dimmed · 0 dupes · ladder
0.000px · heat exact) · fz_probe 19/19 (the two probe expectations UPDATED to the decision-board contract: ENTRY =
the un-crossed form — buy-stop at the pivot or `re-arms above ₹X` with X > close — and the copied alerts must equal
the rendered ALERTS row with NO buy level ≤ the close; both now enforce the owner's rule) · test_levels 67/0 ·
test_chart_annot PASS · visual_audit clean. The coverage audit's P0-6 (test_chart_annot red) was a mid-edit race,
disproved by the orchestrator's own run. P0-1/P0-2/P0-5 are the running TGT lane (P3-61/84/85).

## 2026-09-23 — orchestrator self-audit finds + fixes (attr-…-008, per the standing order)
My own pass over the artifact (8991dfedf77fb3b7) found what the view-limited audits missed:
(1) FOUR 10px text runs (min font regression): .nl-newmark (the IR "NEW" badge) on every view + .bc-window,
.bc-lamp-k, .bc-pin-icon in the breadth view (P6-era, never audited because visual_audit saw only 2 selectors on
the default view) -> all bumped to 11px.
(2) A 📌 EMOJI in the breadth pin button (breadth_command.js:998) — the P8 emoji audit missed it (its list + its
view). Replaced with an inline SVG: NEW ui/icons/pin.svg + a manifest entry ("pin", ariaLabel Pin) + the button now
renders iconSvg("pin") with a text fallback.
Both land in the next rebuild; the confirming receipts are min_font_px 11 + banned_emoji 0 on the fresh artifact.
Method lesson: the visual audit's coverage must include EVERY view (a per-view sweep), not the default selectors —
queued as an audit-coverage task.

## 2026-09-23 — TGT lane landed: the ladder + both audit P0s fixed (attr-…-009)
Orchestrator re-runs: test_levels 85/0 (was 67; +18 acceptance fixtures) · tgt_probe 45/0 · syntax + py_compile clean.
P3-84: passed targets judged against px — 0 of the 30 passed-target rows print a positive R:R (was 11); the label
`target already passed; R:R unavailable` on the row, card, drawer and copied plan. P3-85: published buy levels at or
below the close 207 -> 0 payload-wide (720 trigger / 90 re-arm / 121 crossed-state sentences). P3-61: the ladder
live in the builder (18/18 fixtures; the degenerate measured-move skipped by construction; minRR 1.5/2.0 asserted
equal in levels.js and build_theme_matrix.py); projected distribution: share near-1.00 28.5% -> 0.6%, all-plan
median 1.00 -> 1.59, every family n>=5 clears 1.3; rrShortfall 355 (a flag, never a gate); the round magnets cannot
invent a level. P3-62: D1-D4 fixed (435 bare blanks -> 0), the typography caps + the §3.3 audit + the parity answers
logged (Q1/Q2/Q3/Q5/Q6 yes, Q4 no). P3-63: flow day-return lens + radius 3px + violin 14% + median tick + the
one-time arrivals; the flow-default-view sub-item SKIPPED (documented — it fights the owner's zone-first radar
default). Plus the M5 signed-distance survivors fixed (drawer/beginner/workspace) and the header now reads
`556 names · 556 rows · 423 ready · 5 almost · 128 hidden`.

## 2026-09-23 — IR-UI strip + the C7 kit landed; the heatmap seam; DEC-012 (attr-…-010)
IR-UI (deleg_ab257cdf t1): the P3-70 scouting strip replaces the diagnostic readout — header `NEW LISTINGS ·
Mainboard 23 | SME Watch-only 0 · Ready checks pending`; headline `No fresh IPO ready to watch tonight.` + the
quieter NEWLY LISTED sub-label; per row `day N/15 · +x% · [candle chart 34% of the row] · FORMING` with ONE reason
line (ranges contracting ✓ · inside bar missing ○ · pivot ₹X) and `View chart →`; the full trace/turnover/capacity/
identity in the expansion; the coverage note ONCE; 0 green lamps; motion only on a state change. SME = one click
away, Watch-only. Provenance line = `NSE-format snapshot (owner-supplied) — download time not recorded`. Probe
115/0. NOTE: tools/ipo_radar_ui_probe.cjs (the old readout's probe) is SUPERSEDED (annotated; its reds are by
design).
C7 kit (t2): 10 sheets × 120 bars from history/panel_16y.parquet + C7_labels_template.csv (1200 rows) + the README
(>=80% ±1 bar, <=1 unmatched per chart, else tight+breakout only). CANDLE_WINDOW_BARS = 120 in the builder; the
MEASURED payload delta +9.70 MiB (candleBuffer +3.19 MiB + the n_c-windowed columns +6.50 MiB) → ~28.9 MB artifact.
heatmap_test's 4 reds (the P3-63 arrival added a grey first pass to the recorded ops) fixed via a documented test
seam (win.SatMapsHeatmapNoArrival) — 110/0; the arrival stays covered by tgt_probe's P3-63 checks.

## 2026-09-23 10:40 — GATE V SELF-SIGNED: artifact 1bb49d469d04704d (attr-…-012)
Build 1bb49d469d04704d (28,464,647 B, EXIT 0, 10:36:51, freshness 0). Carries the landing/chrome/first-paint/
choreography/amplitudes pass + the I1 pulse strip + the final min-font/contrast sweep (25 CSS rules at 10px + 5 at
9/8/7px -> 11px in ONE pass; 0 JS offenders).
Orchestrator re-runs: v_probe 42 rows / 0 FAIL (Gate V table; 6 INFO) · ir_ui_probe 109/0 · fz_probe 19/0 ·
tgt_probe --direct exit 0 · pa_probe exit 0 + S 33/33 anchored to the sha · H audit contrast 0 · min font 11 ·
overflow/overlap/console/emoji 0 · fps 59.9. Gate V = SELF-SIGNED (DEC-002) with the INFO caveats: the tape STAYS
(DEC-005; parity proven, the swap is the owner's), the Setups chrome >140 is the tape's own 115.6px, the first
radar row stays at ~2394px (the owner's zone-first composition, not reordered).
Pulse strip: 36px sticky on all 7 Pro views + the landing; 6 items; six parity rows vs the tape; navigation 6/6;
memoised cost 0.02ms.

## 2026-09-23 11:30 — Part B (breadth screen) landed + verified; the Part B rebuild window launched (attr-…-015)
Two lane writers ran in parallel on disjoint files and their claims were re-verified by the orchestrator (not trusted as self-reports).
- **Builder lane** (`build_theme_matrix.py`, record attr-…-013): `xp_band_edges()` :3126 emits `DATA.breadth.xp.bands = {LOW:15,BUILDING:40,STRONG:100,EXTREME:null}` (imported from `manas_os/regime/snapshot.py:33-35`, the plan's cited path); `sector_above50_payload()` :3159 emits `DATA.breadth.sectorAbove50 = {dates: last 60, sectors:{name:[pct|null x60]}, n:{name:int}}` from `history/panel_16y.parquet` (c vs sma50) joined to the row `sector` field (:7124) — 2,550 syms / 12 sectors, dual-route check 720 cells 0 mismatches, payload delta +5.5 KB; `labels.xp` :3414 now `XP (MidSmallcap 400)`; B6 SKIPPED — `skipped: no index closes` :3451 (NIFTYMIDSML400 closes cover only 230/253 sessions). New `tools/test_sector_above50.py` → `RECEIPT: 34 passed, 0 failed` (orchestrator re-run).
- **UI lane** (`ui/js/breadth_command.js`, record attr-…-014): B2 `mcclellanRana()` :308 + `tools/test_breadth_math.cjs` (`RECEIPT: PASS · 33/0 · osc@100 hand=75.791161821565 == module, delta 0`); B3 the regime clock (60 segments from `regimeSeries`, 600 ms once, reduced-motion static); B1 the dial reads `xp.bands` from the payload (hard-coded `[15,40,100]` gone), hover `up45/down45/p10/p20`, `check inputs` when `xp.suspect`; B5 the 2x3 `.bc-grid` + captions; append-only `.bc-*` CSS block `ui/css/app.css:3041-3082`. Orchestrator re-runs: `node --check` OK, `breadth_command_test` 92/0 PASS, `breadth_flow_test` 169/0.
- **Rebuild window launched 11:30** (`rebuild_partb.log`, `-u`; backup `market_map_2026-09-22.pre-partb.html` = sha `1bb49d469d04704d`). notify is unsupported in this session — **the next run must tail the log for `BUILD EXIT: 0`**, sha the artifact, then run Gate BR (P3-36: the BR package + probes) before the owner sees it.
- **Track record:** the trio and the shipped artifact both read 397/113/221/209 — identical, so this window introduces no drift. Q7 (pin 109 vs re-pin 221) stays an OPEN owner decision; the frozen fixture stays red until it is called.


## 2026-09-23 15:35 — GATE BR RUN: the Part B owner package is built, every item green (attr-…-017)
`tools/br_gate_run.cjs` (new playwright driver) drove `tools/br_gate_probe.js` against the shipped artifact
`e463524a` (28,517,256 B) at 1440x900, 1258x622 and 1600x1000, with the view PROVED active (`#breadthwrap` block ·
`#map` none · `mode-pro`) — the first attempt left the app in beginner s2, where every Pro view is suppressed
(render() :4719/:4725), so the probe would have measured a hidden instance below the fold.
Results (all PASS, exit 0): clock 60/60 segments 0 mismatches · participation 720 cells / 20 sampled 0 mismatches
(nulls hatched) · scrub 18 keys × 10 indices = 180 cells 0 mismatches · overlap 0 pairs · contrast 0/91 (min 6.28) ·
geometry 8 cells 0 under 360×240; XP dial bottom 807 (1440×900) / 863 (1258×622) / 846 (1600×1000 — the B5
first-screen requirement MET) · xpDial suspect=true, chip `check inputs`, `data-band-source=payload`.
Suites re-run: `test_xp.py` 30/0 (latest 8.55 ≠ the 250 cap, at_cap 0) · `test_breadth_math.cjs` 33/0 (osc@100 Δ=0) ·
`test_breadth_sector.cjs` 42/0 · `test_sector_above50.py` 34/0 (venv python `.venv-orderflow`).
Package: `design/archive/market_map_check_20260921/partb_br_gate_package_20260923.md` +
`views/build_checkpoints/BR/{BR_gate_1440x900.png, BR_gate_1258x622.png, BR_gate_1600x1000.png,
BR_first_paint_1440x900.webm, BR_gate_results.json}`.
LOGGING GAP CLOSED: the 13:11–13:19 window (`ui/css/app.css` contrast fix, `rebuild_brcontrast.log`, the BR_partb
audit, the three `BR_breadth_*.png`) left no work-log record; this window verified those artifacts (app.css 13:11:29
< artifact 13:17:47; the artifact sha == the sha BR_partb audited) and records them here. This window edited no
source file — it added the gate driver, the captures and the package only.
Owner notes carried unchanged: the XP dial's `check inputs` is B0.4 by design (the centre label is
`ui/js/breadth_command.js:1255`, overlap audit 0) · B6 skipped `no index closes` · `sectorAbove50`'s last column is
null for all 12 sectors · Q7 stays OPEN.
NEXT: Stage 4 — P3-40 (C1 the R-ladder rail), one writer per file, disjoint files only.
