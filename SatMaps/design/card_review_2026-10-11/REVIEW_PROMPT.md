# SatMaps stock, theme, and AI advisor design review

You are reviewing an existing desktop market-analysis product as a senior product designer, data-visualization specialist, and quantitative-methods reviewer. Generate concrete improvements to its stock cards, theme cards, and AI advisor sections. This is a product-design review, not a request for current trading advice.

## Materials and their limits

Review the attached screenshots before proposing changes. They are actual SatMaps screens captured on 11 October 2026, showing the 9 October 2026 market snapshot. They are viewport captures, not complete pages. Some chart content and lower card rows extend beyond the viewport.

- `01_petronet_stock_overview.jpg`: rejected stock; shared selection, pending AI section, legacy Edge verdict, timeframe strip, diagnostic panels, readings, and base observations.
- `02_petronet_stock_analytics.jpg`: comparative return, momentum, delivery, and portions of the volume/ADR/close-strength charts.
- `03_syrma_stock_overview.jpg`: rejected stock with strong relative strength but failed path/tightness quality. Captured before the new primary AI placeholder was added.
- `04_syrma_plan_advisor_pending.jpg`: expanded older panel inside the stock drawer, with a pending AI section and a different plan geometry. This nested duplication is part of the review problem.
- `05_industrial_products_theme.jpg` and `06_gas_theme.jpg`: theme card hierarchy, participation measures, member chips, rule observation, and pending AI analysis.
- `07_avadhsugar_ready_stock.jpg`: a shared READY candidate with a different legacy WAIT verdict. READY means qualified under the shared setup rules; it does not mean an entry has triggered.
- Optional `chartforge/` images: PETRONET and AVADHSUGAR on 1W, 1D, 1H, and 15M. Use the manifest's provider and coverage notes. PETRONET's weekly image is partly obscured by the timeframe menu. Daily and intraday closes differ; do not silently merge them. No SYRMA chart images are supplied.
- `OWNER_ADVISOR_EXAMPLE.txt`: owner-provided PETRONET analysis demonstrating the desired depth and structure. It is an undated example, not validated current output. Its confidence and setup-quality scores are analytical judgments, not calibrated win probabilities. Do not reuse its levels as current facts.

The AI sections in these captures are **pending**, not completed model analyses. Review both their present placement and the intended completed state. Distinguish visible evidence, supplied context, your inference, and your proposed additions.

## Product goal and constraints

The user should quickly understand: why this stock or theme deserves attention; whether the stock qualifies; what confirms or invalidates the setup; which evidence is current; and what the AI adds beyond deterministic metrics.

The intended AI workflow is an LLM through a harness such as Pi, Hermes, or OpenClaw reviewing SatMaps metrics plus explicitly attached Chartforge charts. It should analyze top and emerging themes and qualified READY/WATCH stocks. Every response should identify entity, data session, generated time, model/runner, evidence references, and actual chart/timeframe coverage. AI interpretation must remain distinct from the shared engine decision and must not silently promote a rejected stock.

Preserve the existing desktop newsprint character: cream surfaces, ink borders, strong blue accents, compact analytical density. Improve readability, hierarchy, chart choice, and interaction. Do not merely add gradients, more gauges, more scores, or a generic chatbot.

Shared selection evaluates historical participation volume, positive linearity/low choppiness, base tightness, and ADRMAX before execution context and R:R. Current policy uses ADRMAX >= 6%, positive signed 60-change path efficiency >= 0.314, at least three tight closes, and supported recent participation events. These are current policy thresholds, **not proven optimal or predictive thresholds**. R:R comes from a named plan geometry; different target/stop models must not be mixed.

Volume evidence currently includes Simple Volume bullish pocket pivots, quarterly/yearly highest-volume events with sufficient history, and explicit coverage limitations. HVE/HVIPO and earnings-relative records need verified lifetime/listing/earnings provenance; unknown is not zero. Historical participation can coexist with quiet current volume. A volume record alone does not establish buying pressure or a trade edge.

Known data gap: the current theme export lacks the weighted-return, leader-return, and up-share fields expected by several UI widgets. Median returns, breadth counts, volume ratios, and some surge measures exist. Blank widgets and the zero-emerging result must not be treated as evidence that no opportunity exists. Median/equal-weight return must not be labelled money-weighted; rank improvement must not be labelled observed capital inflow. Distinguish a data-contract repair from a visual redesign.

## Review questions

1. What are the most consequential usability or analytical failures visible in each screenshot? Cite the filename and exact region. Address conflicting READY/WAIT/NO EDGE/Base READY labels, tiny text, repeated panels, plan differences, blank measures, member overflow, and hidden advisor content where evidenced.
2. Propose a stock-card hierarchy that answers the user's key questions within five seconds. Show what belongs in the compact card, main drawer, and expanded detail. Include quality gates, trend/path/tightness, historical volume, liquidity, plan identity, and current entry confirmation without collapsing them into one opaque score.
3. Propose a theme-card hierarchy for established strength and emerging activity. Include breadth with denominators, persistence, relative performance, concentration, qualifying-member counts, volume participation, and period/data coverage. Explain how one strong member should differ visually from broad leadership.
4. Design the AI advisor's compact and expanded states. Include thesis, support, conflicts, missing confirmations, next checks, timeframe analysis, uncertainty, provenance, and disagreement with the engine. Show loading, pending, failed, stale, metric-only, and chart-reviewed states. Explain confidence semantics without fabricating probabilities.
5. Recommend analytical improvements separately from display improvements. Define each proposed metric, required inputs, lookback, normalization, missing-data behavior, and validation needed. Identify correlated/redundant metrics, leakage risks, regime dependence, and misleading precision. Do not assert profitability from screenshots.
6. Suggest useful charts and interactions: annotated price/volume events; a compact participation timeline; path/tightness history; comparable RS plots; theme breadth/concentration plots; and links from AI claims to evidence. Choose the few that improve decisions and explain which existing widgets to remove or demote.

## Required output

- A prioritized table of the ten most useful changes: evidence, problem, proposed change, expected user benefit, data dependency, and effort.
- Annotated text wireframes for one stock card/drawer and one theme card, including completed AI advisor content structure. Use illustrative placeholder text clearly labelled as such; do not invent market facts.
- Two coherent visual directions within the existing design language, then recommend one with reasons.
- A sample structured AI response schema for stocks and themes, with provenance and explicit unsupported/missing evidence.
- A phased implementation backlog separating quick UI fixes, source-data repairs, metric validation, and advisor integration; include acceptance checks for each phase.

Be specific and critical. Do not assume hidden functionality or recommend adding information already clearly shown. State what additional evidence you would need. Prefer fewer, better explanations over more decorative components.
