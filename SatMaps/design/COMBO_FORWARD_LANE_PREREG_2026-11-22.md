# COMBO_FORWARD_LANE: the combination model's 20 against the slow-strength 20, on evenings nobody has seen. Registration (22 Nov 2026)

Written on 22 Nov 2026, before the model is frozen and before any forward evening exists. Paper only: nothing is ever placed with a broker. The lane answers one question: on evenings after the freeze, do the model's 20 hold more own-unit runners than the plain list's 20? Edge hunt O2 (`design/EDGE_HUNT_O2_2026-11-22.md`) did not meet its registered bar (ahead in 2 of 4 test years); this lane is the forward test it named.

## The frozen rule

- **Measures**: the 38 measures of edge hunt O / O2 (`tools/research/edge_hunt_o.py`, names in its `NAMES`), computed for an evening by `web/tools/runner_model_core.py` (`measures`), which is a copy of edge_hunt_o.py's feature block and is tested equal to it.
- **Target the model learned**: a runner in the stock's own units: from the next open, a close 6 usual daily moves or more above the entry comes before a close 3 usual daily moves or more below it, within 60 sessions (the entry day's close is the first of the 60). The usual daily move is the stock's mean high-to-low range (%) over the 20 sessions to the evening.
- **The model**: edge hunt O2's settings and seed exactly (HistGradientBoostingClassifier, max_depth 4, learning_rate 0.05, max_iter 300, min_samples_leaf 200, l2_regularization 1.0, random_state 20261122, other settings at scikit-learn's defaults), trained once on every row of O2's own grid (every third evening from session index 318, counted from 0, of the store read from 2020-04-01, the stocks that pass O2's row filter, 60-session outcome complete) in the joined store that ends 2026-11-17, with no year held out. Saved once as `web/tools/models/runner_model_o2_v1.joblib`; its md5, the core's md5 and this file's md5 are fixed in the nightly step, which refuses to run if any differs. The model is never refitted; a new model is a new lane with a new file.
- **The stocks looked at each evening**: patterns_core's universe on that evening (Rs 5 crore a day median over 20 sessions, price Rs 20 or more, 240 of the last 252 sessions traded, not a fund, not a flat-range stock), on the nightly store read through `panel_ca.load_panel()`.
- **The two lists, each evening**:
  - MODEL_20: the 20 stocks of the universe with the highest model score.
  - PLAIN_20 (the control): the 20 stocks of the universe with the highest rank of the rise over the year to a month ago (close 21 sessions ago against close 252 sessions ago).
  - Ties keep the store's column order. A stock may be in both lists; each list keeps its own row.
- **Entry**: a paper entry at the next session's open (the store's open of that session). A stock whose next-session bar is locked (high equals low) or did not trade is recorded "not entered" and is not counted.
- **No re-entry while open**: a stock already open in a list (picked, waiting for its entry, or entered and not finished) is not entered again in that list until its row finishes; on the evening its row finishes it may be picked again. The list keeps the stocks above the skipped ones; it does not reach further down to make up 20, so an evening can add fewer than 20 entries.
- **Outcome**, judged on closes, in the stock's own usual move fixed on the pick evening: "runner" on the first close at or above entry x (1 + 6 x usual / 100); "fell first" on the first close at or below entry x (1 - 3 x usual / 100); "neither" if the 60th session's close comes with neither. **The loss is taken first when a day touches both**: because the levels are judged on closes, one close can reach both only when the usual move is zero, and then it counts as "fell first". A gap through the lower level is "fell first" on that day's close. A day the stock does not trade counts as a session with no close. Prices are compared as ratios of the split-adjusted series, so a later bonus or split cannot move a level.
- **Forward evenings**: every session of the nightly store dated after 22 Nov 2026 (the freeze). The first evening is the first session after the freeze commit; the 20 Nov 2026 session, the store's last when this was written, is before the freeze and is never entered. No past evening is entered as if it were forward. An evening the evening chain missed is scored when it next runs, from the prices up to that evening only.
- **Finality**: every row is kept once written. A finished row (runner, fell first, neither, not entered) is never altered. An evening's picks are written once; later runs do not re-pick it.

## The read, fixed now

**Unit**: runners in 100 entered rows, MODEL_20 minus PLAIN_20, over the counted evenings (each list's runners over its entries on those evenings); the 90% range by bootstrap over evenings (each evening drawn with all its entries; 2,000 draws; seed 20261122), the 5th to 95th percentile.

**How many evenings**, from edge hunt O2's own spread (`design/data/edge_hunt_o2.json`, `pooled.model_minus_strongyear`): the lead was 2.76 runners in 100 with a 90% range of 1.0 to 4.55 over 299 test evenings. That range is a bootstrap over evenings, so its width is about 2 x 1.645 standard errors:

- standard error = (4.55 - 1.0) / (2 x 1.645) = 1.079 runners in 100
- standard deviation across evenings of (model runners minus plain-list runners) = 1.079 x sqrt(299) = 18.66 runners in 100, which is 3.73 runners per 20 (the lead is 0.552 per 20)
- evenings for an 80% chance that the 90% range is clear above zero when the true lead is 2.76: n = ((1.645 + 0.842) x 18.66 / 2.76)^2 = (16.81)^2 = 282.6, so **283 evenings**

**The lane reads once, at 283 counted evenings and not before**: the first 283 forward evenings, read when every row picked on them has finished. "The model's 20 hold more runners" if the 90% range of the difference is clear above zero; "not shown" otherwise. Both lists' runners and early falls in 100 are reported beside it, as are evenings, entries and "not entered" counts.

**One early stop, at 142 evenings** (half of 283, rounded up): when every row of the first 142 evenings has finished, if the model's 20 are behind (difference below zero) with the whole 90% range below zero, the lane stops with "the model's 20 hold fewer runners". No other look decides anything; running counts are shown every evening as counts, never as a verdict.

## Limits, stated now

- The spread behind 283 comes from O2's test evenings (every third session, each list's full 20, picks overlapping night to night). Forward evenings are every session, and after the first evening most of a list's 20 are already open, so each evening adds few new entries; the forward spread per evening can differ from O2's, and the 80% figure is O2-based, not measured on this lane.
- O2's rows required the next bar to be tradable and a 60th close to exist; forward, a pick whose next bar is locked is "not entered", and a stock that stops trading runs to its 60th session as "neither" unless a close decided it earlier.
- 283 sessions is a little over a year, and the last rows finish about 60 sessions after that. One market path; no costs; nothing about how a trader would size or exit.
