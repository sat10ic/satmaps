# SatMaps V1 visual work — partial handoff (2026-09-27)

Status: paused at the owner's request after `DESIGN_DIRECTION_V2_2026-09-27.md` superseded the active aesthetic direction. Preserve current files and wait for reconciliation before further implementation.

The partial source edits establish masthead/navigation and Today hero scaffolding, move the existing period/sort/search controls without changing their behavior, and add a reduced-motion guard to the existing card FLIP path. The Cards renderer/data and Flow surface were not intentionally rewritten. `ui/css/hero.css` was created; `build_theme_matrix.py` already contained its inliner before this contribution and was not edited by this executor.

Files changed by this contribution:

- `ui/html/shell.html`
- `ui/js/explore.js`
- `ui/js/app.js`
- `ui/css/hero.css`

Verification: no build, audit, browser smoke, screenshots, paint probe, or desk gate was run. No built artifact exists. The source files were already dirty before this contribution; their complete diffs include unrelated work and must not be treated as this executor's diff.

Next owner action: reconcile `DESIGN_DIRECTION_V2_2026-09-27.md` with the paused V1 scope before resuming. Do not infer approval from this partial scaffold.

## Attribution

Attribution-ID: attr-satmaps-v1-partial-gpt6luna-20260927-001
