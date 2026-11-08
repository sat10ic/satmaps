# Brief round 4: heat-table colour fix (small)

File: `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\smc_poly\deck\SMC_POLY_DECK.html`. Edit only this file.

Problem: on the "Sector and chop" and "Regime and chop" slides, every heat cell gets the same background (`rgb(245,220,224)`). The tables show no gradient, so the owner cannot see where results are better or worse.

Fix:
1. Use a diverging scale centred at 0 R. Negative cells go from white to `#D7263D`; positive cells go from white to `#1F3BFF`. Intensity = min(|mean_net_r| / 0.5, 1). Keep the text readable: use white text when intensity > 0.6.
2. Cells with N < 30: grey `#E6E6E6` background with a diagonal hatch (CSS repeating-linear-gradient), and the text "N<30" under the value.
3. Add a small legend (−0.5R … 0 … +0.5R) on both slides.
4. Do not change any number, any other slide, or the data source (`deck_data.js`). No hand-typed numbers.

Report in max 5 lines: what changed, line ranges.
