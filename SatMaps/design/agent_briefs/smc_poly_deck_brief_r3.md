# Brief round 3: build the SMC polymorphic deck (presentation only)

You are the implementer. Do it yourself, and FINISH: deliver a complete deck. Do not stop over a missing field. Show "not in data" on that slide, note it, and keep going.

## What changed from rounds 1–2
- You do not need Python. The orchestrator has already built and verified all numbers in ONE file: `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\smc_poly\deck\deck_data.js`. It defines `window.DECK = {...}`; the same content is in `deck_data.json` next to it, so read that to learn the structure.
- That file is the ONLY number source, including the PA-dials prior numbers (`DECK.prior_pa_dials`) and the gate findings text (`DECK.gate_findings`).
- The HTML loads it with `<script src="deck_data.js"></script>`. All charts are drawn in-browser by JS from `window.DECK`. **No number may be typed into the HTML by hand.**
- Delete the stub `build_deck.py`; it is not needed.

## Skill (binding)
`C:\Users\satta\.claude\skills\lieflat-charts\` (you have read access):
- Use the presentation template you already chose (`presentation.en.html`); copy its skeleton (navigation, slide layout, typography).
- For each chart, pick an ID from `catalog.md` (Lupi L1–L15 / Basics F1–F13 first). Port that gallery card's SVG/JS skeleton from `templates/`, binding it to `window.DECK`.
- Palette: Mono base, one accent `#1F3BFF` for "setup", grey for "random twin", `#D7263D` only for negative values. Use it on every slide.

## Slides
Each slide has a plain-English answer as its title and one chart.

1. **Answer:** `status_counts`, `min_p_approx` vs `bh_bar_rank1`, `q_grid_all_one`; one line per family from `families` (`pooled_mean_net_r`, `mean_paired_delta`).
2. **Old test vs this test:** `prior_pa_dials` numbers. Diagram: pooled vs conditioned cells + twin + FDR + holdout.
3. **Six setups:** a one-line rule each (from the spec `SatMaps\design\SMC_POLY_STUDY_SPEC_2026-11-01.md` §3, paraphrased) plus a funnel per family: `dryrun_raw` → `dryrun_fresh` → `fill_status.filled` → `scored_n`.
4. **Setup vs random twin:** per family `pooled_mean_net_r`, `pooled_mean_baseline_r`, `mean_paired_delta` with its CI field. Dumbbell or dot+whisker, zero line bold.
5. **Sector × chop heat:** `heat` (small multiples per family; print N in each cell; grey out N < 30).
6. **Regime × chop heat:** same treatment.
7. **Top cells:** `cells` sorted by `shrunk_r` desc, top 15. Columns: family, cond, n, mean_r, CI, `p_approx` (label it "approx. p from 95% CI"), `q_approx`, `q_grid`, status. Highlight the PROMISING rows. Title says that no cell survived FDR.
8. **Monthly stability:** `monthly`, small multiples, bars, holdout window from `window.holdoutStart` shaded.
9. **Exits (exploratory):** `exploratory[rule]` rows (family × chop cells), labelled "exploratory, not corrected". Note `exploratory_note`.
10. **Caveats and what was not tested:** `gate_findings` list, `delivery_coverage`, `missing_twins_by_family`, `void_counts`.

## Output
- `...\smc_poly\deck\SMC_POLY_DECK.html` (with `deck_data.js` beside it). It must open offline in a browser with arrow-key navigation.
- `...\smc_poly\deck\deck_build_notes.md`: per slide, the template + chart ID + gallery file + card title; each DECK field used; any slide shown as "not in data".
- Edit nothing outside `...\smc_poly\deck\`. If apply_patch fails, STOP and report; do not use workarounds.

Final report (max 15 lines): files written, chart IDs per slide, anything shown as "not in data".
