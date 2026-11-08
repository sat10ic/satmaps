# SMC polymorphic deck build notes

Attribution-ID: smc-poly-deck-round3-20261101

Presentation layout: `templates/presentations/presentation.en.html`, Mono 1600 × 900 canvas, scaled slide frame, folio and keyboard navigation. Offline fonts fall back to Arial. Data is loaded exclusively from `deck_data.js`; setup definitions are paraphrased from study spec §3. Charts use SVG/HTML implementations adapted to the requested data; where the requested content is a table or methodological diagram rather than the gallery's data shape, the gallery selection is a visual reference, not a literal port.

| Slide | Gallery reference (file · ID · card title) | DECK fields |
|---|---|---|
| 1 | basics-gallery.html · F5 Tick Rows · Six teams, shipped and counted (summary rows, adapted) | status_counts, min_p_approx, bh_bar_rank1, q_grid_all_one, families.*.pooled_mean_net_r, families.*.mean_paired_delta |
| 2 | basics-gallery.html · F6 Paired Rungs · This year against last, plan by plan (comparison diagram, adapted) | prior_pa_dials and its source |
| 3 | lupi-gallery.html · L13 Hourglass Stream · The funnel, poured (stage widths adapted to separate-run counts) | families.*.dryrun_raw, dryrun_fresh, fill_status.filled, scored_n |
| 4 | basics-gallery.html · F12 Dumbbell Queue · Onboarding, before and after (two dots and connecting line; whiskers added for paired delta) | families.*.pooled_mean_net_r, pooled_mean_baseline_r, mean_paired_delta, paired_delta_ci95 |
| 5 | lupi-gallery.html · L16 Matrix Heat · Which features get used together (cell matrix; explicit values and N) | heat.*.sector_state_x_chop_er15.rows, cols, mean_net_r, n |
| 6 | lupi-gallery.html · L16 Matrix Heat · Which features get used together (cell matrix; explicit values and N) | heat.*.regime_x_chop_er15.rows, cols, mean_net_r, n |
| 7 | basics-gallery.html · F5 Tick Rows · Six teams, shipped and counted (ranked table, adapted) | cells.family, cond, n, mean_r, shrunk_r, ci, p_approx, q_approx, q_grid, status |
| 8 | basics-gallery.html · F1 Rung Bars · Revenue by plan, rung by rung (diverging monthly bars, adapted) | monthly.*.month, n, mean_net_r; window.holdoutStart |
| 9 | basics-gallery.html · F5 Tick Rows · Six teams, shipped and counted (dense conditioned-cell tables, adapted) | exploratory.*.family, cond, n, mean_r; exploratory_note |
| 10 | basics-gallery.html · F5 Tick Rows · Six teams, shipped and counted (findings and quality table, adapted) | gate_findings, delivery_coverage, missing_twins_by_family, void_counts |

L16 is used for slides 5–6 because the brief explicitly requires rectangular heat cells; F10 Dot Heat changes the requested cell geometry, L4 Arc Matrix uses arc marks, and F5 loses the two-dimensional matrix. Tables and the study design diagram are requested explicitly; F5 and F6 are references rather than exact gallery ports. The funnel uses stage-aligned bars because raw/fresh and filled/scored originate in different runs; it is not a single cohort flow.

“Not in data”: no requested field was found missing in the supplied dataset. The exploratory note states that family-pooled exploratory means do not exist; the slide shows conditioned rows. Monthly N is available but is not printed on the monthly bars. Red encodes negative values; grey encodes random twins and low-N heat cells, with labels preserving meaning.

Verification limitations: see the accompanying work-log record. The repository-level mandated work-log path is outside the explicitly permitted deck directory; the local deck work log is used instead.
