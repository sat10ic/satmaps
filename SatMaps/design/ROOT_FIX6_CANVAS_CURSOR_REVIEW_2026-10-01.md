# Independent fix6 canvas handoff and expanded gate review

Attribution-ID: attr-satmaps-root-fix6-canvas-cursor-review-20261001-001

Certain: the corrected cursor captures route-time canvas text that the first audit dropped. This is bounded capture and observed-font evidence, not full Night acceptance.

## Immutable evidence

Artifact: `market_map_preview_visual_v1_ticket_stop_ref_fix6_20261001.html`, SHA256 `99C7FF8048E155749BB1CD6F63DC964A9740161ABD2D51477D33B1BA9B8EB582`.
Red first report: `views/audit/visual_v1_fix6_canvas_audit_20261001/night-edition/report.json`.
Corrected-cursor raw report: `views/audit/visual_v1_fix6_canvas_cursor2_20261001/night-edition/report.json`.
Neither report nor artifact is overwritten. Root used no competing browser or builder.

## Confirmed failure and root recomputation

Native-open Details exposes the actual warning “Disarmed: Close Range 46% < 55% (Dump Wick)” at both widths. RGB(239,68,68) on the observed RGB(29,29,29) background independently computes 4.479674913023214:1, below the required 4.5. Root directly viewed the mobile correlated screenshot `visual_v1_fix6_canvas_audit_20261001/night-edition/390x844/contrast-context/01-span.png`; its hit target and report geometry agree.

The source-only correction replaces the inline warning color with a presentation class and Signal semantic Day/Night tokens. Predicted Night #FF4058 on the observed old background computes 4.917819757914594:1; this is not yet an observed fix7 foreground or acceptance. Day background remains unverified. RGB(244,241,234) was a hypothetical comparison, explicitly corrected in communication; no Day observation is claimed.

## Capture and aggregation review

The first audit selected the recorder length after route painting, losing all per-state draw records. The per-page cursor repair now captures actual transition calls. Root executed the three harness fixtures using the required artifact and wave positional arguments: compositing, original draw-call delegation, and capture-to-state handoff all pass.

Root independently processed every raw call rather than trusting the lossy grouped contracts. Across desktop/mobile Breadth, Flow, RRG, Map and stock drawer, 21,968 dimensioned draw calls have no effective vertical font below 11px. The derivation is declared font size × hypot(transform.c, transform.d) × CSS height / backing height. Observed minima: Breadth/Map/stock 11px; Flow 12px; RRG 11.027227722772277px desktop and 11.033742331288343px mobile. This does not establish background contrast, horizontal maxWidth behavior, or complete renderer coverage.

Radar has twelve recorded calls whose canvas CSS dimensions are 0×0 at draw time, apparently before attachment. Their actual post-attachment geometry and same-canvas identity must be correlated; zero dimensions are not a pass or a fabricated scale. No records were dropped in the sampled raw audit. Matrix, Track and Health have no recorded text-call delta; this is not proof that all their canvas or SVG content is validated.

The summarized contract key initially omitted CSS geometry and canvas identity as well as alignment/baseline/maxWidth. It could merge paints with different effective scales or backgrounds. Assigned correction: preserve distinct identity, CSS dimensions, alignment/maxWidth, transforms/styles and geometry/extents or bounded ranges, with a fixture that rejects such accidental merges. Raw evidence remains available.

## Bounded source tests and remaining work

Root ran drawer graphics tests: 15/15 pass, including 5.695ADR saturated reference retaining actual value plus “beyond scale.” Source uses separate structural refusal and non-executable sizing capacity. Protected levels.js SHA remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

Luna remains sole source/test/build writer, producing a fresh named fix7 artifact. Actual fix7 gate paint, Day background, improved contract grouping, SVG/canvas paint-family contrast and full visual-guide parity still require verification. Graph and engine validation remain open; no graph node DONE or automation pause.

Root model identifier remains unexposed after host inspection: exact-model-unavailable, identity_basis unknown, Codex desktop.

