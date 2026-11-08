# COMPS_DESK_V2 report (round 4, 2026-11-08)

Attribution-ID: attr-satmaps-comps-desk-v2-20261108-002
Model: claude-haiku-5-5

## Files
- Builder: design/ux_overhaul/comps/build_comps.py (run with python -I; writes the three HTML files and build_summary.json)
- Desk: design/ux_overhaul/comps/desk_v2.html (fits 1600x1000; 390 is one scroll)
- Setups (unchanged this round): design/ux_overhaul/comps/setups_state_v2.html
- Matrix (unchanged this round): design/ux_overhaul/comps/lane_matrix_v2.html
- Captures: design/screens/overhaul/comps/desk_v2_1600.png, desk_v2_390.png, setups_state_v2_1600.png, setups_state_v2_390.png, lane_matrix_v2_1600.png, lane_matrix_v2_390.png

## Data per block (payload file:field)
- B1 headline: market_state.json router.state.value (EXPANDING, large caps); decision_strip.json state.small_mid_state and state.effective_state (CHOPPY, small/mid); phase.value, days_since_flush.value.
- B1 ribbon: design/data/market_state_history_asof.jsonl session, router, phase (last 120 rows to 2026-11-03) plus today's live router. Small/mid history NOT recorded: the history rows carry only router, phase, variant_R55 and inputs; no small/mid field. Stated on the face.
- B1 lines: market_state.json backdrop_sentence, transitions.p_holds 5/10/20, transitions.median_run_sessions, absorption.tercile_label, absorption.pc1_share_20d.
- B2 lane rows: decision_strip.json lanes[] evidence_number (parsed: signed value, n, unit), evidence_word, state_used, tonight_count, source. Coach rows: setups.json setupTypeEdge[] meanR15d, meanR15dN, meanR15dCI95 (status MEASURED; Manas best = MA_PULLBACK; Sakata & Dalton = UNDERCUT_RALLY; Umang and Chhirag have no type with n of 20 or more).
- B3 swarm: setups.json stocks{}[s].graded.score_0_100 (100 names); presence.json rows[].tier (PRESENT/IGNITED = filled). Ranked list: graded base/nature/readiness/presence (ticks), stocks[s].th (theme word). Ready count: setups.json totals.ready (27). Chips: today_slice.json groups.theme[] (top 6 by legacyRank1M) filtered to themes with a ready name.
- B4: setups.json snipes.sizeMultiplier (0.5); snipe_ledger_summary.json brake.strikeMultiplier and brake.active (1.0, false); lab_provenance.json lanes MANAS_MA_PULLBACK maturity (EXPERIMENTAL, pilot rung). Result 0.25% = base 2% x 0.5 x 0.25 x 1.0.
- B5: no holdings file (0 open trades). Exit rule: web/tools/lanes.py line 124 (WASHOUT, exit_rule X5). Other desk lanes are not in lanes.py.

## Gate answers (three-second gate, read from captures before text)
- Round 3 (before this round), desk: block 2 failed (grey word table), block 3 failed (dot blob, overlapping labels). Block 1 passed (orchestrator).
- Round 4 (after), desk: block 1 reads as mood with two tiers; block 2 reads as bars with grey for no-proof rows; block 3 reads as a swarm with a ranked list. Judgement from captures, not tested with the owner.
- Setups (unchanged): "Which names are ready, and which coach says so?" partial: Manas holds all names; Umang and Chhirag empty.
- Matrix (unchanged): "Which lanes work in today's mood?" fail: outlined column is bumpy (tonight's evaluation), live router is EXPANDING.

## Counts
- Desk block 2: 4 "Not enough proof yet" rows (Pullback reclaim, Presence, Umang, Chhirag); 3 rows with n of 20 or more and a number (IPO, EP, WASHOUT); 2 coach rows with a number (Manas, Sakata & Dalton).
- Matrix (unchanged): 89 "Not enough proof yet" cells; 101 "not computed yet" cells.

## Could not support (stated, not filled)
- No confidence interval for any desk lane, so no bar can be green or rust. Desk lane values are ADR and percent units, not R; drawn at raw value, clipped at plus or minus 1.
- Sunny and stormy per-mood ledgers do not exist in any payload (dropped from the face).
- Small/mid mood history not recorded (stated under the ribbon).
- alphaRank exists only on the 8 deskBoard rows; the swarm uses the graded score for all 100.
- Exit rules: only WASHOUT is in lanes.py; the other desk lanes say "not in lanes.py".
- snipe_ledger_summary holds the LEADER_PULLBACK lane, not WASHOUT; the day-type column is on the matrix only.
- Setups dimming by mood: no lane-to-mood map in payloads (unchanged).

## Assumptions (on the face or in this report)
- Base 2% is the brief's block-4 figure; the face labels it "ULTRA_HIGH profile". The name ULTRA_HIGH appears in web/tools/risk_profile.py; I did not verify it as the profile in use.
- Evidence factor x0.25 (pilot rule) is an assumption: Manas MA_PULLBACK is EXPERIMENTAL, so the pilot rung is applied.
- Coach bars are pooled across all moods (setupTypeEdge state_used = pooled), not split by mood.
- Parsed values come from evidence strings (regex on the sign and the n); the raw string is in the hover.

## Palette
- Ramps from green #2f7d4f and rust #b3412b toward paper; blue only on Copy order.
- Colour-blind separation: NOT validated. The dataviz validator was not found under ~/.claude/skills; no validate_palette.js. Untested.

## Layout checks
- Desk 1600: scrollHeight 1000, no horizontal overflow. Desk 390: no horizontal overflow, one scroll (2612 px).
- Setups and matrix were not re-run this round.

## Owner decisions this round needs
- Choose small/mid mood as the desk's headline (done this round) or keep the live router.
- Whether to record small/mid mood history so the ribbon can show it.
