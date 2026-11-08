# Amendment — active requirements docs updated to the shipped light diegetic desk

Attribution-ID: attr-satmaps-amend-light-desk-20260920-143
Date: 2026-09-20 · Executor: GLM (ZCode) · Owner directive: "the build graph/requirements md
that still mention a dark ui, should be updated to the rts one"

## Changed

- `design/SPEC_RTS_GAME_2026-09-19.md` §5 (Aesthetic direction): "Ink / parchment-dark"
  struck and replaced with the shipped **light diegetic desk** (warm ivory paper field,
  near-white cards, ink-navy text; engraved borders and Fraunces serif kept) and the
  enforced token layer `design/prototype/rts_tokens.css` per the V00F style contract.
- `design/FEATURE_MATRIX_2026-09-19.md` PART J (Aesthetic direction): same amendment —
  "Ink, parchment-dark…" replaced by ink-on-warm-ivory with the V00F token citation.

Both carry a dated `[Amended 2026-09-20, owner directive: reflect the shipped design dir]`
marker so the edit is traceable inside the doc.

## Checked and left as-is

- `design/build_graph_v2.json` + `design/BUILD_GRAPH_V2.md`: zero dark-ui references (the
  graph was already reborn under the institutional direction).
- `design/DESIGN_GAME_MECHANICS_2026-09-19.md`: clean.
- Historical records (REPORT_*, HANDOFF_*, AUDIT_*, PROMPT_*, V00A owner-decision record):
  untouched — they document what happened, including the rejected dark dashboard, and are
  not requirements.

## Honesty

Certain: the two amended lines and the clean sweep above (grep-verified). Nothing else in
the active requirements set references a dark UI.
