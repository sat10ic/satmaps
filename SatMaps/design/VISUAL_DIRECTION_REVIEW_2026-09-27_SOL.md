# SatMaps V1 — visual-direction review (SOL)

Status: design proposal for owner review, reconciled against `DESIGN_DIRECTION_V2_2026-09-27.md`; not a claim of Sol-model authorship or a completed UI wave.

Attribution-ID: attr-satmaps-visual-direction-solfile-20260927-001

Attribution-ID: attr-satmaps-visual-review-corrective-20260927-001

## The new visual identity

Make V1 a **market atlas / precision terminal**, not a polished version of the existing dark dashboard. A strong masthead, one dominant data canvas per screen, editorial-scale decision numbers, precise mono detail, and restrained grid/cartographic cues give the tool a recognizable identity. Motion should explain a changed state, selection, or drill path; ambient blinking would falsely imply a live feed in an end-of-day offline tool.

Produce two real compositions—warm-light terminal and dark terminal—and compare real-data captures before choosing a default. Light is a first-class candidate, not an inverted dark stylesheet. Use one semantic-token system so status, risk, selection, and price direction retain the same meaning in both.

## Screen boundaries and opportunities

| Surface | Keep | Visual change |
|---|---|---|
| Cards / Today | Existing renderer, data fields, chips, sorting, filtering, and card-to-drawer path. | Move the live Cards canvas into the Today hero; improve hierarchy, width, typography, selection, and one-shot re-rank transitions only. No replacement card concept or new card metric. |
| Flow | Existing plot, encoding, filters, and interactions. | Refine axes, legend, density, tooltip, selected-name highlight, and surrounding canvas. No brush-link or new plot without separate approval. |
| Map | Existing treemap is worth retaining as a primitive, not necessarily its current frame. | Let the map dominate the screen; use a compact lens/legend band and contextual inspector, with tile labels scaling to area. |
| Breadth | Retain its charts, instruments, and order initially. | Re-skin and repair measured text/overlap defects first. Test a compact participation/regime summary only if it does not hide or displace the evidence. |
| Setups / IPO | Keep scanner calculations and readiness meaning. | A small focus lane before the full scanner; aligned mini-price/volume charts, setup-phase markers, trigger distance, invalidation, and freshness. Weak evidence must never look trade-ready. |
| Record | Keep observed data and row-level auditability. | Actual outcomes and coverage first; regime/setup small multiples next; full ledger below. No synthetic equity curve. |
| Drawer | Keep trade math unchanged. | Chart-first layout and a fixed decision ticket; explicitly show stale or passed targets rather than beautifying misleading R:R. |

The Cards/Flow restrictions above override any conflicting language in [§§5–10 of the visual-upgrade plan](VISUAL_UPGRADE_PLAN_2026-09-27.md); §11 records the owner's latest instruction. The existing Breadth screen is a candidate for selective retention, not demolition for novelty.

## Advanced visualization without visual theatre

1. **CSS/SVG first:** composition, small multiples, bands, rank movement, focus states, and drill transitions. Numeric values snap before motion; only transform/opacity animates. Honour [`prefers-reduced-motion`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/%40media/prefers-reduced-motion).
2. **Canvas 2D for dense data:** reuse the current chart and treemap primitives where appropriate. Keep labels and operable selections accessible in DOM.
3. **Optional WebGL only for Map/Explore:** a spatial sector landscape could be an additional lens, never a replacement for Cards, Flow, or the precise 2D map. Pilot only after testing selection accuracy, frame timing, context-loss recovery, 2D fallback, and reduced-motion behavior. [WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices) show why this is an engineering decision, not a default styling choice.

## What to borrow from the supplied resources

The [Traversy design-resources catalog](https://github.com/bradtraversy/design-resources-for-developers) is useful for a disciplined icon set, colour-scale references, animation examples, and chart references—not as a mandate to install libraries. Inline [Tabler SVG icons](https://github.com/tabler/tabler-icons), the V2 document's Heroicons candidate, and a [ColorBrewer](https://colorbrewer2.org/) diverging ramp should be tested against SatMaps data semantics and contrast before standardizing. The [UI/UX Pro Max skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) is useful as a hierarchy, compact-label, responsive, and accessibility checklist. Its generic palettes, count-up effects, remote fonts, and landing-page patterns should not override SatMaps' offline and data-honesty constraints.

## Reconciliation with `DESIGN_DIRECTION_V2_2026-09-27.md`

Attribution-ID: attr-satmaps-v2-reconciliation-20260927-001

**Verdict on V2 at the time of review: agree with its coherent identity and most of the layout; do not approve its full chart/motion list as written.** The Paper/Night terminal, Swiss hierarchy, hairline surfaces, embedded fonts, semantic colour tokens, and Today 8:4 Cards/inspector composition are a stronger, more specific version of this review. The V2 document also makes the Cards/Flow preservation rule explicit. Its statement that coding is paused is a source-status note; this review does not count as authority to resume or discard work. The later owner question below reopens the aesthetic choice; Paper is now a benchmark, not the presumed winner.

| V2 proposal | Judgment and required adjustment |
|---|---|
| Paper default, Night toggle (§2) | **Direction accepted, default not yet proven.** The owner permits light; compare real-data 1600px/mobile screenshots and reading contrast before locking the default. The listed `#64748B` caption on white is 4.76:1, gold `#A16207` on white 4.92:1, and warning `#B45309` on white 5.02:1 by WCAG relative-luminance calculation. The `#E2E8F0` border on white is only 1.23:1, so never make that hairline the sole sign of focus, selection, or a required control boundary. |
| Cards, Flow, Breadth (§1, §5) | **Mostly agree.** Cards keep header → HUD → chip grid → sequence strip and their current behavior. Flow keeps its beeswarm algorithm, layout, lenses, and interactions. Breadth should first retain its instrument set/order and fix the documented small-text/overlap issues; the reported counts (50/26) still need checking against the current artifact. |
| Flow box-plot footer (§4–5) | **Reject in this wave.** A box plot adds a new encoding to the protected Flow surface; it is not a palette or tooltip tweak. Put sector dispersion in a separate Explore/Breadth panel if the underlying distribution is available and validated. |
| Waffle and calendar strip (§4–5) | **Conditional.** A waffle can show participation, but label the exact percentage, denominator, and coverage; 100 squares are rounded representation, not 100-stock evidence. A regime heat strip is useful if every displayed session has a genuine comparable regime state and stale/missing days are visible. |
| Sankey labelled “money rotation” (§4, §7) | **Reject.** Sector turnover shares at t−5 and t are two marginal distributions, not origin→destination money flows. Many incompatible flow matrices fit the same endpoints. Show a paired share bar or slopegraph; do not draw ribbons that assert transfers not in the data. Hand-rolling it instead of importing a library does not solve the data problem. |
| Stop→entry→target waterfall (§4–5) | **Replace with a price ruler.** These are price levels, not additive contributions. Draw them on one linear ₹ axis and explicitly flag `target passed`, `target below entry`, or unavailable/invalid levels. The underlying level/R:R issue must be verified separately; styling cannot repair it. |
| Setup-quality radar (§4–5) | **Defer.** RS, rVol, tightness, liquidity, base quality, and stop room lack a demonstrated common calibrated 0–1 scale. A radar polygon would suggest comparable axes and an aggregate “quality” area. Use six labelled threshold/gate bars until the normalization is documented and validated. |
| Record confidence band (§4–5) | **Defer.** Corrected R, cell admission, sample size, dependence, and block-bootstrap assumptions need a separate methodology check. Show observed coverage/outcomes first; no band merely because the chart catalog contains one. |
| Motion/interaction list (§3) | **Trim to causal motion.** Keep hover/focus, view change, and one-shot FLIP with numerals final at frame one. Defer magnetic buttons, blanket hover tooltips, spark-on-hover, auto-staggered bento tiles, and shimmer skeletons; an offline EOD page should not imitate continuous loading or live activity. Tooltips need keyboard/touch paths. A cross-highlight bus changes interactions on protected surfaces and requires a separate parity review. |
| Native rendering and icon system (§3–4) | **Agree on native CSS/SVG/Canvas and no default vendor.** Pick one icon family by visual/accessibility audit; an across-the-board icon swap is not itself a user outcome. Optional WebGL remains an isolated Map/Explore experiment. |

The specific chart recommendations above are inferences from the V2 document's stated inputs, not an audit of their underlying payloads. Nothing here changes trading calculations or authorizes new setup signals.

## New candidate — Signal Brutalism (owner question, 2026-09-27)

Attribution-ID: attr-satmaps-signal-brutalism-20260927-001

**Recommendation:** explore this as the lead visual candidate against Paper Terminal. It can be markedly more distinctive and energetic without changing a single market calculation. The upstream style catalog's “not finance” label describes a generic playful neubrutalist template; it is not a SatMaps constraint. Our variant is closer to an editorial market-floor instrument: bold, exact, and slightly confrontational rather than cute.

| Element | Direction |
|---|---|
| Composition | Heavy 2–3px grid rules, full-bleed data fields, a few asymmetric oversized panels, crisp hard-offset depth on selected objects, no glass blur. The Today card canvas remains dominant; the inspector is a contrasting vertical block. |
| Typography | Oversized regime/session typography, compact uppercase instrument labels, tabular mono numbers. Every large number still has its unit and time window. |
| Colour | Bone/ink or deep-ink ground with electric cobalt, acid yellow, hot coral, lime, and violet as candidate pigments. Use multiple saturated hues for sector identity and visual rhythm, but lock semantic hues for up/down, warning, selection, and regime across every screen. Shape/text repeat status without hue. Dense numeric tables stay neutral enough to scan. Exact tokens wait for contrast and real-payload tests. |
| Cards and Flow | Preserve their exact information and behaviour. Restyle card rules, rank stamp, return bar, ticker chips, Flow particles/axes/tooltip; do not change the card product or add a Flow chart. |
| Breadth and Map | Keep Breadth instruments, making the view resemble a vivid control wall with repaired text/overlap. Give Map the strongest colour-block composition, but preserve accurate legend, labels, and selection. |
| Motion | Make **event-driven motion obvious**: a short panel-wipe on navigation, a physical-feeling FLIP when cards re-rank, a selected map tile expanding into its inspector, and a vivid one-shot selection trace within an existing selected view. Do not add a new Cards/Flow cross-link bus under a visual-only brief. All values update before movement; none of these runs continuously or delays control. |

Prominent animation is welcome; perpetual activity is not. The EOD file must not show fake loading shimmer or blinking “live” lamps. Selection and hover must work by keyboard/touch, with a complete no-motion variant. The [W3C animation guidance](https://www.w3.org/WAI/WCAG21/Understanding/animation-from-interactions) calls for nonessential interaction motion to be disableable; its [flash guidance](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold) rules out strobing as a visual signature. Existing §1 data/offline gates still apply.

This is a candidate, not an approved new default or permission to resume the paused implementation. Compare the same Today/Map/Flow/Breadth/Setups/Record/drawer payload in Signal Brutalism and Paper Terminal at desktop and mobile size, including reduced motion, before selecting one system. The design-system skill's primitive → semantic → component token separation makes this a theme comparison without remapping market meaning or rewriting Cards/Flow.

## Acceptance bar

Capture real-data Today, Map, Breadth, Setups, Record, and drawer at 1600×1000 and 390×844 in both candidate visual systems. Compare scan path, label legibility, clipping, keyboard paths, and Cards/Flow content and interaction parity with the pre-upgrade build. Run the offline build and rendered audit. No invented value, animated numeral, misleading live status, or unresolved target-state ambiguity passes.

Open: the two palettes have not yet been built side by side; WebGL has not been profiled; the owner has not chosen a visual direction. The screenshots that informed this proposal are pre-§10 captures in `views/audit/` and must be rechecked after the new artifact builds. The concurrent §10 source scaffolding was held before build/audit after the V2 document surfaced; it is not a delivered screen.
