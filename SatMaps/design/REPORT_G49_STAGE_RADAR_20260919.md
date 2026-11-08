# G49 Execution Report — Stage-Aware Radar

Attribution-ID: attr-satmaps-g49-stage-radar-20260919-001

Date: 2026-09-19 IST
Executor: GLM-5.3-Flash via ZCode
Wave: G49 (deps G48 — DONE this session)

## Summary

The radar can now be grouped by setup lifecycle stage. A "Group by stage"
toggle in a new radar view bar switches the existing four family columns
(Earnings / IPO / Pullback / Squeeze) to stage columns — Breakouts Today /
Running Breakouts / Forming Bases / Played Out — reusing the identical column
grammar (no new layout pattern). Toggling back restores the family lanes.

## Behaviour

- Grouping uses `primaryStage(r)`: the current base's stage wins; a symbol
  with no current base but a live older breakout keeps breaking/running. A
  name forming a new base while an older breakout runs sits in Forming with a
  "PRIOR …" chip on its card (both shown, per G48).
- Column badges show full group sizes; cards per column follow the existing
  top-8 / show-all grammar, rank-scored as in family mode.
- Played column is hidden by default (not deleted); its badge keeps the full
  count and a "Show played" checkbox (visible only in stage mode) reveals it.
- Shortlist names without any base context are excluded from stage columns and
  disclosed in a note: "N names without base context (young/unmapped)".
- Forming cards show "+x.x% · y.y ADR to pivot" (G48 chips); breaking cards
  show day-of-breakout rVol in the chip and the G7 DELIV± badge; played-out
  criterion from G48 Settings migrates names between columns live.

## Verification

`node tools/verify_g49_stage_radar.cjs` (Playwright, exit 0), on the rebuilt
2026-09-18 map:

- In-page tallies over the exact shortlist chain renderRadar uses (setups +
  ladder<2 + !wideBase + fresh/price/safe-exec/carried filters) match the four
  column badges exactly: breaking 0, running 0, forming 15, played 0, plus 2
  no-base names — over a 17-name shortlist.
- Card counts respect the top-8 cap; played column hidden by default, revealed
  by the toggle with cards == badge count; column titles switch and restore;
  zero page errors.
- G48 lifecycle verify re-run after the change: exit 0 (no regression).

## Limitations / not done

- Played badge count covers the filtered shortlist only; the whole-map played
  count (1,294) is not shown anywhere in the radar — by design, the radar
  speaks for its own shortlist.
- The view bar reuses `.st-field` grammar; owner may later want it folded into
  the parked E10 controls-popover decision.
- Stage tags on cards in stage mode are the column's stage (BREAKING/RUNNING/
  FORMING/PLAYED badge), not the setup family — family tags remain in family
  mode.
