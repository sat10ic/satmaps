# Focus selection review and owner requirement

Attribution-ID: attr-satmaps-focus-selection-review-20261011-001

## Owner requirement captured

Owner questioned why stocks with NO EDGE occupy Top Focus. Stock quality and participation must be considered before reward:risk: volume evidence (HVE, HVO, HVIPO, HVY), historical linearity and low choppiness, current tightness, and sufficient ADRMAX. Owner proposed an ADRMAX minimum of 5% or 6% as a question; the threshold is unresolved, not authorized as a change. This review does not change trading rules or numerical outputs.

## Verified implementation

`web/tools/build_setups.py:299-313` constructs a separate Focus input and calls `focus_order`; it does not pass the Edge verdict or advisor execution decision. `web/tools/focus_rank.py:12-26` requires READY, a recognized status, a non-null R:R, stop distance <=1.5 ADR, cushion >=0.5 ADR, and ADRMAX >=6% only when available. Missing ADRMAX passes. It sorts lexicographically by theme segment, relative candle-chop improvement, a binary volume proxy, R:R (capped at 10), then the composite score. A higher earlier sort key dominates all later keys; volume and smoothness are not exclusion gates.

The volume proxy is dry base volume <=0.85 of usual OR a daily range exceeding ADRMAX. It does not encode the owner's four volume event families. The chop proxy is historical average candle body/range choppiness minus its recent 20-session value (`build_edge.py:61-68`); it does not directly measure the linearity of the close-price path. Current coil tightness is not passed as an independent Focus field.

The Edge classifier (`build_edge.py:198-216`) evaluates Leader, Momentum, Accumulation, Entry risk and Catalyst; EDGE requires Leader AND (Momentum OR Accumulation) AND Entry risk. NO EDGE means this checklist failed, not a measured claim of zero statistical expectancy. Focus and Edge also have different entry/leader definitions.

Current exported shortlist (`web/public/data/setups.json`, joined to `edge.json`): CONCORDBIO, BIRLACABLE, SYRMA and LUMAXTECH are NO EDGE; AEGISLOG is WATCH. Their ADRMAX values are 9.8%, 11.9%, 8.17%, 9.21% and 10.31%, respectively, so changing the existing floor between 5% and 6% would not remove these names.

## Recommended direction, not an approved implementation

Define common quality eligibility, then rank eligible candidates, then evaluate execution readiness and realistic reward:risk. Surface the same pass/fail explanations in Top Focus and the drawer. Do not force a fixed count when fewer names qualify. Treat missing load-bearing evidence as unknown. Volume events need date, definition, coverage, price response and follow-through; overlapping event labels must not become independent votes. Quiet current volume may be constructive in a tight base after an earlier participation event.

Separate directional path smoothness from candle body/wick choppiness. Evaluate upward direction and path efficiency alongside current base tightness, keeping their windows explicit. ADRMAX measures the upper-tail historical range, not forecast upside or quality; calibrate the owner's proposed floor using point-in-time comparisons after costs and by setup/regime. Reject unsound stop/target geometry before publishing a plan; R:R cannot substitute for missing stock quality.

## Verification and limitations

Reviewed current source and joined generated payloads using PowerShell; matches the earlier live browser observations. No builders, strategy code, database, thresholds, position sizing, or graph status changed. No backtest or expected-return claim. HVE/HVO acronym mapping still needs the project's source contract; public Deepvue definitions distinguish highest volume ever, since earnings, since IPO and in one year: https://docs.deepvue.com/articles/price-volume. Exact active model identifier is not exposed in system/developer metadata or model environment variables checked in this session; attribution uses unknown identity rather than guessing.
