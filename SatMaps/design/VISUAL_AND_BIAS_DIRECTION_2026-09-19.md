# SatMaps — visual direction and bias-resistant workflow

Attribution-ID: attr-satmaps-external-audit-20260919-astra
Attribution-ID: attr-satmaps-visual-research-20260919-terra

## Decision

Build a linked market atlas: an expansive theme landscape, a precise candidate list, and an evidence inspector that stay synchronized. Make animation reveal relationships, preserve context and explain change. Make contradictory evidence as easy to discover as supporting evidence.

This is the lead's proposed art direction, grounded in the owner's request for exceptional visual quality. It is not a completed design, an approved exemplar, or proof of uniqueness across trading products. The next design deliverable belongs to V00A–C: a real-browser prototype using a frozen real session plus clearly labeled test fixtures.

## What the user should experience

- **Explore the market:** one broad visual field with strong typography and legible density. Select a theme; related names highlight across the map, shortlist and price inspector. Other names recede without disappearing. A visible filter trail explains the current cohort.
- **Inspect a candidate:** hover or keyboard focus previews a stable inspector. Click pins it. The expansion carries symbol identity, selected session and evidence into Dossier. The strongest supporting fact, strongest contrary fact, freshness and conditional plan are visible together.
- **Compare:** pin candidates side by side with synchronized date cursors. Compare structure, liquidity, missing evidence and shared theme exposure; do not convert correlated indicators into independent votes.
- **Understand change:** request a session replay; the map reorders with continuity and a fixed date indicator. Motion interpolates layout only, never invents intermediate market observations. A paused state and direct session jump remain available.
- **See uncertainty:** missing fields form visible gaps. Unsupported composites are absent or explicitly experimental. Distributions and sample counts accompany measured outcomes; a glossy score never substitutes for evidence.
- **Finish the night:** record a watch/skip/conditional-plan decision and invalidation reason. A valid empty night receives an intentional no-trade state, not an empty broken dashboard.

The six pillars remain the organizing story. The visual field changes detail with exploration, rather than requiring five disconnected destinations. Quadrant begins as a Board lens; Dossier remains an inspector. The owner can reject this direction when reviewing the prototype.

## Repository research and selection

Terra performed bounded research; the lead opened the primary repositories and made the selection. These are implementation references, not verified Astra/Fable-generated showcases. No supplied post identifies the particular look the owner has in mind.

| Reference | Borrow for SatMaps | Decision |
|---|---|---|
| [D3](https://github.com/d3/d3) | Custom SVG/Canvas graphics, linked selection, brushing and zoom | Preferred building blocks for the distinctive market atlas; use only needed modules |
| [Motion](https://github.com/motiondivision/motion) | JavaScript animation for layout/inspector transitions | Evaluate against native browser animation in the prototype; React migration is not required to investigate it |
| [TradingView Lightweight Charts](https://github.com/tradingview/lightweight-charts) | Precise financial price pane and chart interactions | Preserve/reuse the existing chart integration if suitable; respect the repository's NOTICE/attribution requirements |
| [Perspective](https://github.com/perspective-dev/perspective) | Coordinated analytical views and large-data table interaction | Borrow interaction patterns; do not adopt its broader runtime without a demonstrated need |
| [deck.gl](https://github.com/visgl/deck.gl) | GPU picking and dense interactive layers | Defer unless measured density needs a GPU renderer |
| [AntV G2](https://github.com/antvis/G2) | Declarative chart grammar and animated visual transitions | Prototype reference; avoid duplicating D3 and another full chart grammar by default |
| [Apache ECharts](https://github.com/apache/echarts) | Interactive heatmaps and chart exploration | Practical alternative for standard analytical charts if custom work does not earn its cost |

Library selection does not create art direction by itself. The distinguishing work is composition, typography, spatial continuity, precise interactions and coherent states. Pin/vendor any adopted runtime and package assets to preserve the existing self-contained offline artifact. No packages were installed during this research.

## How it can help with bias

It can expose opportunities for bias and make disciplined choices easier. It cannot guarantee that the user or research process becomes unbiased.

| Failure mode | Product/research control | Observable acceptance |
|---|---|---|
| Confirmation bias | A case against the candidate, missing evidence and invalidation sit beside supporting evidence | Every plan view shows these even when the setup scores highly |
| Hindsight bias | Blind session replay; decision recorded before later outcomes are revealed | Future data unavailable in replay view; reveal/reset events logged |
| Lookahead leakage | Availability-time joins, past-only feature construction, train-only fitted transforms | Adding future records does not change a past decision |
| Repeated tuning against walk-forward results | Frozen protocol, complete variant ledger, separate untouched evaluation or forward observation | Any changed rule starts a new experiment; earlier inspected tests are labeled development data |
| Survivorship/selection bias | Point-in-time universe and explicit omitted-symbol/coverage accounting | Delisted, renamed, halted and missing names cannot silently vanish from denominators |
| Cherry-picking winners | Record rejected hypotheses and passed opportunities as well as selected trades | A complete experiment/decision list remains exportable |
| False confluence | Disclose correlated inputs and compare incremental contribution | Repeated volume-derived evidence cannot be advertised as independent confirmation |
| Execution optimism | Gap, cost, lock, no-fill and outcome-maturity rules | Known edge-case fixtures fail unrealistic fills |

Walk-forward testing itself is a useful chronological evaluation method. The problem is leaking future information or repeatedly selecting strategies against already-seen test results. [TimeSeriesSplit documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) describes chronological splits and gap support; [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) addresses repeated strategy selection. A simple time split alone is not proof that all leakage is eliminated.

## Prototype acceptance proposal

Before freezing the shell, demonstrate theme selection, candidate pinning, evidence comparison, conditional sizing display and session replay in a real browser. Use a real snapshot with its actual missing fields; label synthetic edge-case fixtures. Include no-trade, stale-source, unsafe-candidate and missing-history states, not only the attractive happy path.

Measure task completion and correctness against the vision's beginner/pro timing targets. Check sustained interaction smoothness on the owner's target hardware, with declared dataset/viewport and measured frame and input timings; choose numerical budgets before implementation. Keyboard/focus interactions and reduced-motion mode must preserve every analytical capability. No endless motion, moving click targets, reward animation for higher risk, or visually authoritative unsupported numbers.

Risks: repository capabilities do not prove local performance or visual quality. Exact model attribution of the owner's online examples is unverified. Bias controls require data and workflow implementation; they are specifications here, not shipped protections.
