# SatMaps V1 platform scope: PC/laptop only

Attribution-ID: attr-satmaps-root-pc-only-scope-20261001-001

Owner correction, 2026-10-01: "can you skip and delete any mobile related developments? i had said it is only for pc/laptop".

This instruction supersedes all mobile/tablet-specific development and acceptance requirements in previous specs, handoffs, previews, build-graph criteria and decisions, including DEC-043's mobile Flow key. Do not resume these tasks from old packets or automation prompts.

## Required handling

- Stop and remove mobile-only additions and pending developments. No phone/tablet-specific layout, numbered Flow mobile key, touch-only feature, mobile screenshot run or mobile test gate is required.
- Preserve shared desktop source, analytics, accessibility, Cards hierarchy, Flow renderer, and responsive behavior that also supports ordinary laptop windows. Do not strip shared CSS or keyboard accessibility simply because an old mobile test exercised it.
- Desktop and laptop viewport checks remain required. Test supported desktop layout, resizing, chart readability and interactions; do not equate a resized laptop window with a new mobile product requirement.
- Remove mobile-only queue requirements honestly as owner-superseded/not applicable, not DONE/verified. Keep numerical/data/engine gates unchanged.
- Preserve append-only ledgers and immutable before/after audit evidence. Past mobile receipts remain historical evidence, not active work or acceptance requirements. Product changes and executable mobile-only verification should be removed; do not erase provenance.
- Same Luna remains sole product writer. Root orchestrates and independently reviews desktop evidence. Update automation and current guide so the correction survives resumption.

The previous mobile work was a scope-control failure. Constraint-capture and deprecation skills govern this correction: persist the owner scope and remove only identified mobile-specific consumers without breaking shared desktop behavior.

Root exact model identifier unexposed after host inspection: exact-model-unavailable; identity_basis unknown; host Codex desktop.
