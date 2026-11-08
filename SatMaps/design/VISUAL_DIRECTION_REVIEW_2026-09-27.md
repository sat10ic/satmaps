# SatMaps visual direction review — 2026-09-27

Status: design recommendation, not an owner-approved completion of any visual wave.

Update: [VISUAL_DIRECTION_REVIEW_2026-09-27_SOL.md](VISUAL_DIRECTION_REVIEW_2026-09-27_SOL.md) is the later, V2-reconciled review. Use its Breadth/chart/motion judgments where the two differ.

Attribution-ID: attr-satmaps-visual-direction-codex-20260927-001

## Decision frame

The owner's latest boundary is recorded in [VISUAL_UPGRADE_PLAN_2026-09-27.md](VISUAL_UPGRADE_PLAN_2026-09-27.md) §11: a complete visual-identity and layout change; **Cards and Flow retained with visual-only changes**; useful Breadth work may stay; light-terminal may be the default. This review applies that boundary to the other screens. It does not authorize changes to ranking, data, levels, position sizing, or trade rules.

## Visual thesis

SatMaps should read as a **market atlas / precision terminal**: a decisive masthead, a dominant data surface per screen, large editorial numbers at decision points, crisp mono detail, and restrained cartographic grid/contour cues. Colour has a stable data meaning; shape and labels carry the same meaning without colour. The first impression comes from composition and data geometry, not a mosaic of equally weighted panels, glass effects, or blinking indicators.

Test a warm-light terminal palette and the existing dark palette side by side before selecting a default. Both use one semantic token system and the locally inlined fonts. A light variant is a genuine alternative, not a CSS inversion of the dark screen. Dark mode is not assumed to be primary.

## Keep / re-compose

| Surface | Boundary | Proposed visual treatment |
|---|---|---|
| Cards / Today | Preserve the existing card renderer, fields, chips, sorting, and click/drawer flow. Move that live surface into the Today hero per §10. | Give the card canvas most of the width, move existing Today facts into a quiet inspector rail, strengthen card rank/return/breadth hierarchy, and use one-shot rank movement and selection highlighting. No replacement card product. |
| Flow | Preserve the existing plot, data encoding, filters, and interactions. | Refine axes, legends, labels, tooltip, selected-name halo, and canvas material. Do not add the §5 brush-link or substitute a new visualization without separate owner authorization. |
| Map | Free to re-compose. The existing treemap is a useful visual primitive. | Full-width map with a compact lens/legend band; selected sector or stock opens a contextual inspector instead of permanently shrinking the map. Labels scale with tile area; drill context stays visible. |
| Breadth | Selective retention. Its existing charts and regime strip are substantial work; the screenshot shows the long MBI table dominates the opening view. | Lead with a compact regime/participation visual summary and retain the detailed MBI table as a clearly accessible evidence layer. Reuse good current charts rather than redrawing for novelty. |
| Setups / new listings | Free to re-compose visually; scanner semantics stay unchanged unless separately reviewed. | Lead with a small watch/focus lane, then the full scanner. Make setup phase, trigger distance, invalidation and freshness visible with aligned small charts and gate marks; explanations expand on demand. Do not make a weak setup appear trade-ready through colour or motion. |
| Record | Free to re-compose, subject to measured-data honesty. | Lead with actual observed outcomes and coverage, then regime/setup small multiples; keep the row ledger available below. No synthetic equity curve or invented confidence graphic. |
| Drawer | Free to re-compose visually; money math remains out of scope. | Price chart is the primary plane; a fixed decision ticket gives entry, stop, target status and risk context. A stale/passed target needs an explicit state, not prettier R:R typography. |

The current-capture evidence used here is in `views/audit/explore/explore_market.png`, `views/audit/step5/breadth_full.png`, `views/audit/step5/setups_ready.png`, `views/audit/step5/setups_new_listings.png`, and `views/audit/explore/explore_record.png`. These are pre-§10 captures; re-check the rebuilt artifact before treating any visual defect as current.

## Rendering and motion

- **CSS/SVG first:** grid and container-responsive layouts, typographic scale, focus/hover states, sliding navigation, FLIP re-rank, compact indicators, and a chip-to-drawer transition with a fallback. Only transform/opacity move; numbers snap to the new state before movement. The [View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/Document/startViewTransition) is progressive enhancement, not a required runtime path.
- **Canvas 2D for dense charts:** retain the established treemap/Flow renderers and shared `viz.js` grammar. Use canvas for thousands of marks and continuous hover; keep labels, legends, and selection affordances in accessible DOM where practical.
- **WebGL only as an opt-in Map/Explore pilot:** a sector landscape can be an additional spatial lens, not a replacement for Cards, Flow, or the precise 2D map. Require measured selection accuracy, frame timing on the owner's machine, no lost-context blank state, a 2D fallback, and reduced-motion behaviour. [MDN's WebGL guidance](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices) documents the extra resource/performance complexity; context loss is a real browser event ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/webglcontextlost_event)).
- **Motion language:** animate causes (window re-rank, drill, focus, selection) rather than ambient noise. An EOD/offline status is static; blinking would imply a live feed. Honour [`prefers-reduced-motion`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/%40media/prefers-reduced-motion); remove non-essential movement entirely in that path.

## What to take from the supplied resources

- [Design resources for developers](https://github.com/bradtraversy/design-resources-for-developers) is a catalog, not a dependency list. Useful references: its design-system, colour, icon, CSS-motion, and chart-example sections. Evaluate a small consistent set of inline SVG icons (for example, [MIT-licensed Tabler SVGs](https://github.com/tabler/tabler-icons)) and a colour-blind-safe diverging scale from [ColorBrewer](https://colorbrewer2.org/). Prototype keyframes, then hand-code the few accepted motions into the existing offline bundle. Do not add GSAP, Three.js, a chart framework, or a CDN simply because listed.
- The [upstream UI/UX Pro Max skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) is most useful as a checklist for hierarchy, accessible chart labels, compact-chip overflow, focus, and cancellable/reduced motion. Its generated palettes, count-up effects, external fonts and generic landing patterns are not SatMaps requirements and can conflict with §1's offline/data-honesty rules. The local skill was exercised with dark-dashboard and light-terminal queries; both outputs were generic and require judgment rather than literal adoption.

## Acceptance before a default aesthetic is chosen

1. Capture real-data Today, Map, Breadth, Setups, Record, and drawer at 1600×1000 and 390×844 in both proposed palettes; compare scan path, clipping, contrast, and whether the card/Flow information is identical.
2. Verify card and Flow behavior parity against the pre-upgrade build, not only screenshot similarity. Verify the Today manifest, offline build, browser audit, and keyboard paths.
3. Check no invented values, no animated numerals, explicit empty/stale states, reduced-motion snap, and interaction frame timing. A striking screen that fails one of these is not accepted.

Open: no light/dark side-by-side has yet been produced; no WebGL performance or interpretability result has been measured; no owner aesthetic approval is claimed.
