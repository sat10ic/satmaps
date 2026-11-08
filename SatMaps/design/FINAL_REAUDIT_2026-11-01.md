# SatMaps final re-audit (engine, AI, tool, UX), 2026-11-01

Attribution-ID: `attr-satmaps-final-reaudit-20261101-001` · Auditor: Claude Opus 5.5 (Claude Code subagent, read-only, no delegation, no git, no network). Markers: plain = Certain · `Likely:` · `Unverified:`.

**Answer: Engine PASS · AI FAIL (2 MAJOR) · Tool FAIL (1 MAJOR, a red suite from 2 stale tests) · Usability/UX FAIL (11 MAJOR). No BLOCKER remains.** All three engine blockers (B1 lanes, B2 gap stops, B3 false "Proven") are fixed and verified on disk or by a probe. What is left is honesty plumbing on LAB, two stale tests, and UX finish: overlaps on 3 redesigned charts, mislabels on FLOW, and a motion layer that exists only on FLOW.

Risks:
- The UX evidence is the w18 captures plus code reads; the app was not driven live. Folded panels (MARKET LAB breadth, RD5 treemap, stock card SC5) were not seen in pixels.
- 6 of 7 `*_hover.png` are pixel-identical to their `*_light.png` (probe: PIL `ImageChops.difference`, 0 changed pixels). That means one of two things: the hover effect does not exist on those screens, or the capture fired too early. The code read supports "does not exist" (§2b), but a live hover check is still `Unverified:`.
- No forward-ledger row has yet been written with a cost tier, so the M1 fix is verified in code only.

---

## 1. Area verdicts

| Area | Verdict | Why |
|---|---|---|
| Engine (fills, costs, sizing, lanes, look-ahead) | **PASS** | B1, B2 fixed; M2, M5 fixed; M1 fixed for new rows (history not back-filled: MINOR) |
| AI / model honesty (maturity, proof claims) | **FAIL** | B3, M3, M4 fixed; LAB and decisions disagree on lane maturity (MAJOR A1); WASHOUT's CONTRADICTED basis is a code comment only (MAJOR A2) |
| Tool (nightly, frozen lanes, copilot, suite) | **FAIL** | Nightly OK, 57 frozen rows, copilot exits on a broken stop; but the full suite is red: 2 failed / 1617 passed (`design/data/rb_vision/final_pytest.log`) because the 2 tests are stale (MAJOR T1) |
| Usability / UX | **FAIL** | 0 blockers, 11 majors (§3). 9 of the 22 spec FAIL charts now pass; the rest are partly done, still failing, or not verified |

---

## 2a. Part 1: engine / AI / tool, prior BLOCKER and MAJOR items

| Item | Status | Evidence |
|---|---|---|
| **B1** lanes never write | **FIXED** | `web/tools/refresh_all.py:315-333` writes for `next_session(E)` and treats a non-WRITTEN result as FAILED. `lanes.py:48` `DECISION_LANE_ALIAS` maps EARNINGS_REACTION→EP and LEADER_PULLBACK→F17. Log `refresh_20261030_f.log:392` "lanes written for 2026-11-02 … (57 rows)". On disk: `design/data/decisions/decisions_2026-11-02.json` + `lanes_index.jsonl` + `lanes_ledger.jsonl` |
| **B2** gap-through stop priced at the stop | **FIXED** | Probe `snipe_ledger.resolve_trade(100,95,…, day-2 open 90)` returns price 90.0, netR −2.047 under time3/hold5/X3/X4/X5 and E4/E2. `portfolio_sim.py:261-262` passes `fill_mode`, `op`, `liquidity_tier`; `lanes.py:406-407` passes `op` + tier |
| **B3** "Proven" on REGIME CLOCK | **FIXED** | `feature_registry.json`: 87 UNTESTED + 10 UNPROVEN, 0 PROVEN; `regime_flush_strike` UNPROVEN with a caveat. `featureRegistry.ts:17-29` gate (n≥300, CI-low>0, can_act). The w18 TODAY rail shows no Proven badge |
| **M1** forward ledger at the cheapest cost tier | **FIXED for new rows / history open** | `snipe_ledger.py:108` writes `liquidityTier` at append; `score_record:490` reads it; probe tier lt10cr → costR 0.142 vs 0.047. But all 7,441 existing rows still have no tier (the nightly appended none), so the WASHOUT last-40 −0.58R is costed at the cheapest tier (MINOR m1) |
| **M2** shares > 0 without PILOT / sized STALK | **FIXED** | Scan of all `web/public/data/*.json`: 0 objects with shares > 0 and no PILOT label; 0 ACT/BUY statuses. decisions: 10 sized, all PILOT; setups: 4 sized, all PILOT |
| **M3** no script-hash check | **FIXED** | `require_script_hash`/`runs.log` in `tools/testlab/study_{washout_w5a,payoff_model,router_repl,batch2}.py`; a drift line in WASHOUT, PAYOFF, BATCH2 and ROUTER_BREADTH_REPLICATION reports |
| **M4** locked year has no log | **FIXED** | `design/data/LOCKED_YEAR_LOG.jsonl` (13 lines); plan §9 `SATMAPS_MASTER_REBUILD_PLAN_2026-10-31.md:178` |
| **M5** flush exemption turns a stop into SELL_HALF | **FIXED** | `copilot.py:755-760` gated by `RG.can_act('flush_stop_exemption')` (registry UNTESTED). pytest `test_w6_copilot.py` + `test_core_audit_fixes.py`: 89 passed, including `test_a_stop_hit_is_always_an_exit…` and `test_a_broken_stop_in_a_flush_is_an_exit_while_the_exemption_is_untested` |
| **M6** lane maturity does not trace | **PARTLY** | `lanes.py:67-135` has `source_cell` per lane, v1.1.0, EP/F17 EXPERIMENTAL, WASHOUT CONTRADICTED. LAB still disagrees (A1) |
| **M7** LAB provenance stale or cherry-picked | **PARTLY** | Batch1 row now "24 PROMISING / 15 NO EDGE SEEN, 0 profitable … CI [−0.2568, 0.6338]"; CATALYST_W5 row present; PA dials Phase C text present. But `lab_provenance.json` was generated at 11:21 IST, before the `lanes.py` edit (11:45), and the nightly does not regenerate it (`ledgerOneSource.test.ts:6` admits this) |

**Extra checks**
- **Nightly `refresh_20261030_f.log`: build OK.** `:475` "every screen at 2026-10-30; build OK (written by copy: 6 files, not degraded)"; copilot rewritten (`positions_copilot.json` asof 2026-10-30).
- **Frozen decisions for 2026-11-02:**
  - **Write-once and timestamp: PASS.** The file exists and was opened `"xb"` (`lanes.py:334`), so an existing file is refused; the index sha `f7cde02a…` equals the file sha. `generated_at`/`created_at` is 2026-11-01T12:02:01+05:30 (a real time, before the 09:15 cut-off of 2 Nov).
  - **Rows: PASS.** 57 rows, all STALK, `act_ok` false and `size_mult` 0.0 (0 sized). Lanes: EP 43, WASHOUT 9, F17 5.
- **Copilot, a stop always EXITs: PASS** (tests above).
- **WASHOUT maturity CONTRADICTED with a basis: PARTLY.**
  - Done: `lanes.py:115` and `decisions.json` show 9 WASHOUT rows as CONTRADICTED.
  - Not done: the shown basis says only "maturity CONTRADICTED; source cell …"; the reason (no replication 2023-25, −0.58R last 40) lives in a code comment. LAB shows WASHOUT "Not yet proven" (A1, A2).
- **No PROVEN registry entry that fails `can_act`: PASS** (0 PROVEN).
- **No false proven/supported claim in `web/src` or `web/public/data`: PASS with minors.**
  - Only hits: `rts_pack.json` (frozen 09-18 prototype) carries `families:["proven"]` on 3 rows. `Likely:` not rendered, because `families` is read only from `lab_provenance` (m3).
  - `lib/armed.tsx:7` tooltip "only the leader-pullback engine can say Buy" implies authority for a CONTRADICTED lane (m4).

## 2b. Part 2: UX

### (a) Owner rules

| Rule | Verdict | Evidence |
|---|---|---|
| No screen, panel or chart removed vs w7 | **PASS** (`Likely:` for folded content) | The id counts in w7 and w18 `metrics_light.json` are identical on all 12 screens. Every redesign has a NEW/CLASSIC `ViewToggle` (14 call sites). Old TODAY rail → "Legacy market checks" fold |
| No overlap / wrap regressions | **FAIL** | MP4 value labels overprinted (U2); SU4 labels collide (U4); TODAY toggle glued to titles (U10); COMMAND badge clipped (U8); EP 2 new row wraps (m8) |
| Honesty lines correct | **PARTLY** | RADAR/COMMAND now "watch-only (not yet proven)"; NO_ARCHIVE is told plainly on COMMAND. Wrong: FLOW "hatched … not in the data yet" (U6); LAB maturity (A1); LAB "Producing: yes" (m5) |
| Plain words | **PARTLY** | FLOW "daily range 13.2% (RMV)" mislabels a 0–100 score (U5); "groups.*.up20" on the face; LAB "Assumption:" and file paths |
| Blue only on ACT | **FAIL (one new)** | FLOW replay slider is browser-default blue (`coilLadder.css:43`, no `accent-color`) (U7). The TONIGHT/HOLDINGS step marker is blue as it was in w7 (m13, not a regression) |
| Approved N12 / N18 / N21 applied | **PASS** | N12: the EP rows have no "details" link (w18 ep). N18: WATCH cards show "risk n/a", no shares. N21: `EdgeDrawer.tsx:220` shows shares only when status is ACT |
| Rejected N5 / N6 / N8 / N14 kept | **PASS** | N5: "Surging only"/"Edge engine only" on TODAY. N6: "Older leaders list (v1) · retired: no edge on pooled tests". N8: the MAP colour mode is "Unusual activity" with a Reactor hover (`MapScreen.tsx:28,267`). N14: the 3 IPO stat boxes are present |

### (b) Owner visual lens: the spec's 22 FAIL charts

| Chart | Now | Note |
|---|---|---|
| FL1 coil ladder | **PASS** | Groups as rows, tight band, co-movement; mislabels U5/U6/U7 |
| FL2 closest list | **PASS** | Folded into the ranked side list |
| RD2 seismograph → heat strip | **PASS** | Legend of 5 words; underline runs; "13 Oct" label overlaps a cell (m6) |
| RD3 lifecycle board | **PASS** | Rank heat strip; the end date "10-30" wraps (m6) |
| TD2 emerging cards | **PASS** | k/n bar + 10-cell strip ("3/16" lacks "up", m12) |
| TD3 top themes | **PASS** | Share bar on 0–100 + strip |
| TD4 regime rail | **PASS** | Stat tile + stepper + meter |
| MP2 treemap | **PARTLY** | Breadth underline and one-stock hatch done; label-fit not done ("Chemicals …", "FA…", "L") (m7) |
| MP4 sectors lead | **FAIL** | Small multiples done, but the bars overprint the values (U2) |
| IP1 IPO strip | **PASS** | 5 labelled ink dots, log-axis caption; the table disagrees (U9) |
| SU3 setup edge | **PARTLY** | Win-rate dots + n + CI done; the axis labels sit on the wrong scale (U3) |
| SU4 after trigger | **PARTLY** | All 129 + median band done; labels collide, no y values, old caption (U4) |
| SU7 matrix | **PASS** | Named theme rows × setup columns |
| SU8 / SU9 | **FAIL** (minor) | WESTLIFE crossed by the trigger line; BLUSPRING over a bubble; bubbles clipped at room 6 (m9) |
| CM5 groups card | **FAIL** | No strip; share bar and tick-inline mixed (U8) |
| MK11 sector breadth | **`Likely:` PASS** | `SectorHeatView.tsx` uses HeatStrip; folded in the capture |
| MK6 / MK7 / MK10 | **`Likely:` PASS** | No dual `yAxis:[…]` left in `web/src`; not captured |
| RD5 treemap, SC5 peers scatter | **`Unverified:`** | Not in any capture |

Tally: 9 PASS (FL1, FL2, RD2, RD3, TD2, TD3, TD4, IP1, SU7) · 4 `Likely:` PASS (MK11, MK6, MK7, MK10) · 3 PARTLY (MP2, SU3, SU4) · 4 FAIL (MP4, SU8, SU9, CM5) · 2 `Unverified:` (RD5, SC5).

**Hover motion (spec §3.6, binding)**

| Effect | Status | Evidence |
|---|---|---|
| M1 focus + dim (scale 1.15, ring, others 30 %) | **ABSENT** | No 1.15/ring/dim rule in `components/viz`; only MAP tiles dim (`map.css:20`) |
| M2 group clustering / linked brushing | **FLOW, RADAR only** | `HoverBus.tsx`. TODAY publishes (`TodayScreen.tsx:384,433`) but nothing on TODAY reads it |
| M3 move-aside (fisheye) | **FLOW, IPO** | `CoilLadder.tsx:70`, `EmphasisStrip.tsx` |
| M4 floating hover card | **FLOW only** | `HoverCard` used only in `CoilLadder.tsx`; elsewhere native `title=` tooltips |
| M5 FLIP / crossfade | **PARTLY** | `layout="position"` in CoilLadder + RankedBarList; `ViewSwap` crossfade on every toggle |
| M6 time scrub | **FLOW only** | "replay 20 sessions" (`CoilLadder.tsx:152`); none under the heat strips (spec: "under every heat strip") |
| Captures | — | Hover PNGs differ from the light PNGs only on FLOW (24,176 px changed); TODAY, COMMAND, IPO, MAP, RADAR, SETUPS: 0 px |

---

## 3. Remaining defects, ranked (each fix is one Haiku-executable line)

### BLOCKER
None.

### MAJOR
- **A1 (AI).** LAB maturity contradicts decisions.
  - LAB shows WASHOUT "Not yet proven" against CONTRADICTED in `decisions.json`/lanes, and Leader pullback "Studied, not live" against CONTRADICTED (forward ledger 3,657 rows, −0.07R).
  - Cause, part 1: `tools/build_lab_provenance.py:252` passes feature `washout` (`decisions.LANE_CONFIG_LINK` keys `('WASHOUT','snapback')`) and no ledger.
  - Cause, part 2: the nightly never regenerates the file.
  - **Fix:** at `build_lab_provenance.py:252` pass `{'WASHOUT':'snapback','EARNINGS_REACTION':'ep'}.get(lid, FEATURE_OF.get(lid))` and `ledger=json.load(snipe_ledger_summary.json)`, and call `tools/build_lab_provenance.py` in `refresh_all.py` right after `lanes_step`.
- **A2 (AI).** The WASHOUT CONTRADICTED reason exists only as the comment at `lanes.py:115`; the shown basis has no reason.
  - **Fix:** add `maturity_basis: str = ""` to `LaneConfig`, set it on WASHOUT to "W5a lift did not replicate 2023-25 (PRE +0.024R, CI crosses 0); paper ledger −0.58R last 40", and append `cfg.maturity_basis` in `decisions.lane_maturity:266`.
- **T1 (Tool).** The full suite is red (2 failed / 1617 passed). `web/tools/test_core_audit_fixes.py:194-204` still asserts WASHOUT EXPERIMENTAL.
  - **Fix:** expect `"CONTRADICTED" if lane_id=="WASHOUT" else "EXPERIMENTAL"` at `:196`, and `m == "CONTRADICTED"` for WASHOUT at `:203`.
- **U1 (UX motion).** M1 is absent everywhere, M4 and M6 exist only on FLOW, and TODAY's brushing has no reader.
  - **Fix (a):** in `components/viz/viz.css` add `[data-viz-mark]{transition:transform .16s,opacity .16s} .viz-has-focus [data-viz-mark]:not(:hover){opacity:.3} [data-viz-mark]:hover{transform:scale(1.15);outline:2px solid var(--text)}` and set `viz-has-focus` on the chart root on pointerenter.
  - **Fix (b):** in TodayScreen, read `useHoverGroup()` and dim emerging/top-theme rows whose name ≠ `bus.groupId`.
  - **Fix (c):** render `HoverCard` from `HeatStrip` cell hover.
  - **Fix (d):** add the CoilLadder range scrub under `HeatStrip` (RADAR).
- **U2 (MAP MP4).** Positive bars overprint their value labels (IT 1M "+11.6", Telecom 3M "+7.4", Healthcare 3M "+6.3").
  - **Fix:** in `views/map/SectorLead.tsx`, cap the half-bar width at `(colW − labelW)/2`, or put the value in a fixed right-aligned slot outside the bar track.
- **U3 (SETUPS SU3).** The axis tick labels use a wider width than the dot track: the 26 % dot sits left of the "25 %" label, and "100 %" prints over the mean-R column.
  - **Fix:** in `components/visual/SetupEdgeChart.tsx`, position the tick labels with the same x-scale/width as the dots.
- **U4 (SETUPS SU4).** Outcome-strip labels collide ("CRESEBLM" stack at −1R, "LTTSHRINGARMS"). The median path has no R values. The caption still describes the classic lines ("Each line is one trigger … IGIL +11.7R").
  - **Fix:** in `views/setups/SinceOutcome.tsx`, run `placeLabels` (rule L) on the 6 labels, add 3 R ticks on the band chart's y-axis, and pick the caption by `mode`.
- **U5 (FLOW).** RMV, a 0–100 score (`build_theme_matrix.py:4486`), is printed as "daily range 13.2% (RMV)" and "5.0%" in the tightest list (`CoilLadder.tsx:100-101,119`).
  - **Fix:** print `RMV ${m.rmv.toFixed(1)} (tight ≤ 15)` with no "%", and drop "daily range".
- **U6 (FLOW).** The footnote "strip is hatched because … (groups.*.up20) are not in the data yet" (`CoilLadder.tsx:222`) is false: `today_slice.json` has `up20` on 59 industry and 185 theme groups, and the strips are drawn.
  - **Fix:** render the note only when `up20.size === 0`, in plain words.
- **U7 (FLOW).** The replay slider is browser-default blue, which breaks "blue only on ACT".
  - **Fix:** in `views/flow/coilLadder.css:43` add `accent-color: var(--text);`.
- **U8 (COMMAND CM5).**
  - On the dark header the toggle state reads inverted (CLASSIC white looks selected while NEW is active).
  - The NOT YET PROVEN badge is clipped at the card edge.
  - There is no 10-cell strip, and exit rows keep the tick-inline.
  - **Fix:** copy `viz-views.css:33-36` as `.cm-h .viz-seg…` overrides, give `.cm-h` `flex-wrap:nowrap;overflow:visible` with the badge `margin-right:8px`, and in `GroupsCard.tsx:76` render `ShareBar` + `HeatCells` for every row.
- **U9 (IPO).** The sentence, the box, the strip and the table header all say "5 near a buy point", but the "within 5%" table shows 4 "Near buy point" chips and omits JPL (dist 3.92, v WATCH).
  - **Fix:** build the table rows from the same near-buy set that the strip uses (`v∈{WAIT,EDGE,WATCH} && dist≤5 && !thin`).
- **U10 (TODAY).** The NEW/CLASSIC toggles touch the titles ("8 THEMES|NEW", "TODAY|NEW").
  - **Fix:** `.sm-flag-bar .viz-seg { margin-left: 12px; }`.
- **U11 (SETUPS).** BLUSPRING reads "3 of 4 hard gates pass. This stock is armed" with Room ✗0.0R, labelled ARMED · UNTESTED, and prints "36 sh". The sized cards never say PILOT on the face.
  - **Fix:** print ARMED and shares only when 4/4 gates pass (else "NEAR"), and render "PILOT" beside the share count.

### MINOR
- **m1.** 7,441 snipe-ledger rows have no `liquidityTier`, so the WASHOUT last-40 −0.58R is costed at the cheapest tier. Fix: a one-off backfill of `liquidity_tier_cr(20-session median turnover at rec.session)`, then rescore.
- **m2.** dEP decision rows read HISTORICALLY_STUDIED (registry `dep` UNPROVEN) after the dEP confirmation failed. Fix: add `'dep'` → EXPERIMENTAL with the basis "confirm NOT CONFIRMED" in `decisions.lane_maturity`.
- **m3.** `web/public/data/rts_pack.json` (frozen 2026-09-18, fetched at `App.tsx:52`) has `families:["proven"]` on 3 rows. Fix: drop the field in `tools/build_rts_data.py`.
- **m4.** `lib/armed.tsx:7` "only the leader-pullback engine can say Buy". Fix: "nothing can say Buy until a lane passes the machine gate".
- **m5.** LAB honesty line "Producing: yes" sits next to "Nothing is proven yet"; "Assumption:" text and file paths are on the face; the heading reads "what is proven". Fix: Producing → "not yet proven · 0 of 9 lanes"; move the Assumption text and paths into hover.
- **m6.** RADAR:
  - The red ROLLING OVER chip shows at 2/4 (red is exit-only at ≥ 3/4).
  - The IT "13 Oct" label overlaps a cell.
  - The lifecycle end date "10-30" wraps.
  - Fix: red only at ≥ 3/4; put the label above the strip; make the date `white-space:nowrap`.
- **m7.** MAP: truncated tile labels and headers ("FA…", "L"); NEW/LOST "powering up" words + SUB/IND tags; the dumbbell shows "▼ 41" for a climb. Fix: label only tiles ≥ 60×24 px; use RADAR's state words; use ▲ for a climb.
- **m8.** EP: the K1 words make LTTS and TARIL wrap, and "Did the next day confirm? 0 of 5 did." prints twice. Fix: move the call word into the state chip column; delete the far-right copy.
- **m9.** SU8/SU9: labels crossed or over bubbles, and bubbles clipped at room 6. Fix: rule-L nudge, and clamp the y-domain to max+0.5.
- **m10.** SU3: the header still says "median 15-session result per trigger", and "Shakeout below the 20-day, then bac" is truncated. Fix: "win rate (reached +1R) per setup type"; ellipsis + title.
- **m11.** FLOW: the "On their own" row draws a full "up today" bar with the value "–"; the honesty line says "5 setups" while the answer says 80. Fix: an empty bar when the value is null; count = ladder names.
- **m12.** TODAY: "day 4" twice in the rail tile; "3d idx ▼ −1.21% vs cut −2.46%" on the face; "3/16" without "up". Fix: delete the right "day 4"; move idx into hover; write "3 of 16 up".
- **m13.** The TONIGHT/HOLDINGS current-step marker is blue (as in w7). Fix: `var(--text)` fill.
- **m14.** MARKET prints "Nifty 500 −8%" at the line end against "−7.8%" in the sentence (prior). Fix: one decimal at the line end.

---

## 4. What the owner should know

> **Edge:** nothing is proven. 0 of 9 lanes passed; WASHOUT is contradicted (−0.58R last 40, and that is before the right cost tier); leader pullback is decaying (−0.07R over 3,657 paper rows).
> **Paper-only:** all 57 frozen lane decisions for Mon 2 Nov are STALK at size 0. The 10 sized decision rows and 4 sized cards are PILOT experiment-sleeve paper (2 % × 0.125), not real buys.
> **Fixed and verified:** lanes write once before the session, gap stops cost the open, no screen says "Proven", and a broken stop is always an exit.
> **Clean test from here:** the locked year is spent (13 logged reads), so the only honest proof is forward paper from 28 Oct.
> **Needs you:** (1) confirm PILOT-sleeve sizing stays, or zero it; (2) the flush-stop exemption you designed stays text-only until it is tested.
> **Visuals:** 9 of the 22 failing charts are fixed (FLOW ladder, RADAR, TODAY, IPO); MAP sectors, SETUPS after-trigger and COMMAND groups still overlap or fail; hover motion is real only on FLOW.

## 5. Probes run (own)
- PIL diff of the w18 light vs hover captures; crops in the session scratchpad.
- `resolve_trade` day-2 gap probe; `decisions.lane_maturity` probe; scans of the sized and ACT rows in public data.
- `pytest test_w6_copilot.py test_core_audit_fixes.py`: 89 passed, 2 failed (the same 2 as the full suite log).
