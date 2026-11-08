# Comps brief — state-driven desk v2 (three static comps on real data)

Owner delegated the decisions 8 Nov 20:10 ("you decide"): desk + drill-downs (nothing removed), palette stays / grammar changes, comps before build. Direction: `design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md` (read §2 and §2.3 first).

## Output
Three standalone HTML files, data embedded (no fetch, no server), opened in any browser, built by a Python script so they can be rebuilt nightly:
- `design/ux_overhaul/comps/desk_v2.html` — the desk at 1600×1000 (one viewport) and 390 (one scroll)
- `design/ux_overhaul/comps/setups_state_v2.html` — SETUPS with the state band and in-state filtering
- `design/ux_overhaul/comps/lane_matrix_v2.html` — the lane × state matrix alone, full width
- `design/ux_overhaul/comps/build_comps.py` — reads the payloads, writes the three files
- captures `design/screens/overhaul/comps/<name>_1600.png`, `<name>_390.png`

## Visual grammar (binding — this is the point of the comps)
Keep: paper `#f4f1ea`-class background and ink text as in `web/src/theme/tokens.css` (read it; reuse its variable values), Electric Blue only on the one ACT element, mono (the app's mono stack) for numbers, flat surfaces, 1-px ink rules, the SatMaps wordmark block.
Drop: solid black section bars, chip rows, number tables as the primary view, stamps/pills, uppercase mono labels on headings, NEW/CLASSIC toggles.
Add: continuous encodings (ribbon, heat matrix, dot strip, small multiples), hierarchy by size and weight (headline 26 px, block titles 15 px, body 13 px, labels 11 px mono), one hero per block, generous white space between blocks (24 px), no boxes around blocks (a rule above each block title).
Models: FT / Economist graphics desk; Tufte sparklines. Forbidden: gradients, rounded "cards", drop shadows, purple/teal, icons, illustrations, three-column feature grids, emoji.
Palette for data: ink for neutral, one green `#2f7d4f`-class for "working / up", one rust `#b3412b`-class for "not working / down", grey `#9a9a92` for "not enough proof", Electric Blue for ACT only. Five-step ramps built from the green and the rust by lightness, validated for colour-blind separation (run `node <dataviz skill>/scripts/validate_palette.js` if available; else state untested).

## Data (all in `web/public/data/` unless noted)
- `market_state.json`: `backdrop` L0–L7 (word per layer), `backdrop_sentence`, `transitions` (p_holds 5/10/20, median_run_sessions), `absorption` (tercile_label, pc1_share_20d), `phase`, `router`, `days_since_flush`, `calendar`.
- `design/data/market_state_history_asof.jsonl`: one row per session since 2011, fields `session`, `router` (EXPANDING / CHOPPY / …), `phase` (FLUSH / BOUNCE / FAILED_RALLY / ROTATION / TREND), `days_since_flush`. Last row 2026-11-03; `market_state.json` is 2026-11-06: draw the history, then the current state as the final cell and print "history to 3 Nov · today from the live state" under the ribbon. Never fabricate the missing sessions.
- `design/data/pca_absorption_history.jsonl`: `session`, `pc1_share`, `mean_pairwise_20d`.
- `decision_strip.json`: `state` (router, phase, effective_state, small_mid_state, large_caps…), `sentence` (header / numbers / implication), `lanes[]` (id, label, tonight_count, examples, state_used, evidence_word, evidence_number, action, source).
- `lab_provenance.json`: `lanes[]` (id, name, maturity, maturityBasis, paper_n, mean_r, ci95). Teacher lanes are prefixed `MANAS:`, `UMANG:`, `SAKATA_DALTON:`, `CHHIRAG:`.
- `snipe_ledger_summary.json`: `byState` (STRIKE / RECOVERY / NORMAL / FLUSH / ALL) each with `all` and `last40` (n, meanR, winPct, ci95) — this is a **day-type** vocabulary, not the mood vocabulary; it feeds the dip-buy row only, labelled "by day type".
- `setups.json`: `deskBoard[]` (s, setupType, tier, alphaRank, gates[] with id/label/value/status/pctOfThreshold, status, px, pivot, stop, rr, light), `stocks{}` (741; 100 carry `graded`).
- `today_slice.json`: themes and members (for the mother/child ribbon).
- `presence.json`: footprint names (for the filled dots).
- Holdings: no file exists; the desk shows "0 open trades" and the exit rule of each lane that is on tonight (from the brief's table below), no invented positions.

## Vocabulary (binding)
Mood: EXPANDING → "sunny", CHOPPY → "bumpy", FLUSH → "stormy" (print "Mood: bumpy (choppy)" once, then the plain word). Verdict words from `web/src/lib/plain.ts verdictWord(evidence_word, state_used)` — port the mapping into the Python builder verbatim (read the function). Evidence words (PROMISING/UNTESTED/CONTRADICTED/EXPERIMENTAL) never on the face; they live in the hover title. n < 20 → "Not enough proof yet" in grey, whatever the maturity says.

## Wireframe 1 — desk_v2 (1600×1000)
```
SatMaps ▌ desk    tonight · market · today · map · radar · command · flow · ep · ipo · setups · holdings · lab      6 Nov · EOD
────────────────────────────────────────────────────────────────────────────────────────────────────────────────
1  Where is the market?                                                      Mood: bumpy (choppy) · day 9 since the washout
   ┌ ribbon, 120 sessions, one row 36 px: cell colour = mood (sunny green-tint / bumpy grey / stormy rust-tint),
   │ phase as a thin top stripe (flush = solid rust, bounce = dotted, failed rally = hatched, rotation = plain, trend = solid green)
   │ transition ticks below; today = right edge, outlined                                                          ┐
   └──────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
   World: yields falling · Nerves: high · Foreign funds buying · Market: recovering · Financial Services leading   (backdrop sentence, 13 px)
   bumpy days usually last 4 sessions · 1 in 2 chance it still holds in 5 · stocks moving together: mid   (transitions + absorption, in words)
────────────────────────────────────────────────────────────────────────────────────────────────────────────────
2  What works in a bumpy market?                              3  Who qualifies tonight?
   matrix: rows = 5 desk lanes + 4 coach rows (Manas, Umang,     dot strip 0–100 (alphaRank) of all deskBoard + graded names;
   Sakata & Dalton, Chhirag), cols = sunny / bumpy / stormy;     top 8 named above their dot; under each name four ticks
   cell = shade by verdict (green working, rust not, grey no      (gates passed/near/failed); big-buyer names = filled dots;
   proof), cell size = n; tonight's column (bumpy) outlined;     mother/child: a thin theme ribbon above (top 6 themes of
   right edge: tonight's count per lane ("3 tonight")             today), each top stock's dot linked to its theme by a hairline
   hover: evidence number + source                                hover: price, trigger, stop, R
────────────────────────────────────────────────────────────────────────────────────────────────────────────────
4  How much?                                          5  What do I hold?
   size dial: four segments left→right base 2% ·      "0 open trades" in 26 px · under it one line per lane that is on
   mood ×0.5 · evidence ×0.25 (pilot) · brake ×1 →     tonight with its exit rule in words (e.g. "Washout: first close
   "0.25% of capital per trade tonight" (the one       above the 5-day average, or day 5")
   blue element: [Copy order] on the top candidate)
────────────────────────────────────────────────────────────────────────────────────────────────────────────────
footer: analytics, not advice · data behind this screen ▸
```
At 390: blocks stack 1→5, ribbon shows last 40 sessions, matrix becomes one column (bumpy) with the other two in a hover, dot strip wraps names below.

## Wireframe 2 — setups_state_v2
```
SatMaps ▌ setups                                                                                    6 Nov · EOD
ribbon 120 sessions, 20 px (same as desk, no words)   Mood: bumpy (choppy) · showing what works in bumpy markets · all states ▸
Which candidates are ready tonight?                                      8 ready · in a bumpy market, pullback reclaims first
coach lanes as four columns (Manas · Umang · Sakata & Dalton · Chhirag), each with its in-state verdict word as the header line
and its candidates as rows: name · 0–100 bar · four sub-ticks · "trigger 24,480 · stop 23,455 · 1.6R" in mono · one dot for big buyers
rows sorted by score; a row outside the current state's lanes is dimmed with "not for bumpy markets" (never hidden)
```
## Wireframe 3 — lane_matrix_v2
The matrix of wireframe 1 block 2 at full width with every lane expanded (45 rows grouped under the five desk lanes and four coaches), columns sunny / bumpy / stormy / all days, plus a right column "by day type" from `snipe_ledger_summary byState` for the dip-buy row only. Cell words on hover: evidence word, n, mean R, CI, source file. Legend line at top in words.

## Three-second gate (write the answers in the report before reading any text on the captures)
desk: "Where is the market, and is anything working here?" · setups: "Which names are ready, and which coach says so?" · matrix: "Which lanes work in today's mood?"

## Report
`design/agent_briefs/_COMPS_DESK_V2_report.md`: data used per block (file:field), gate answers, counts of "Not enough proof yet" cells, anything the data could not support (say so; never fill with invented numbers), capture paths, palette validation result. Work-log line id `attr-satmaps-comps-desk-v2-20261108-001`, model `claude-haiku-5-5`. Done marker `design/agent_briefs/_ladder_comps_desk_v2.done` last.
