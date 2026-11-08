# SatMaps V1 — refinement, not replacement

Attribution-ID: attr-satmaps-v1-finetuning-lead-20260921

## Decision and scope

Owner decision, 2026-09-21: keep the original V1 market-map dashboard and drop the V2/game direction. Retain useful analytics and interactions from the four design documents without building a second app. Preserve historical artifacts; their execution queues are not authority to continue game work.

Target: `market_map_2026-09-21.html`, with Beginner/Pro modes and the existing Tonight, Map, Stock Story and Watchlist workflow. IMPORTANT correction: the owner-supplied `archive/v1_check_20260921/` screenshots depict V2/game, NOT V1. They are excluded from V1 findings. Review and documentation only; no runtime, metric, sizing, data or graph changes in this task.

Recommendation: refine this V1 into a polished **EOD market research dashboard**. Keep its map and simple workflow. It can unify regime, leadership, thematic research, IPO/EP discovery, setup triage and watchlist review. It cannot honestly claim live monitoring, reliable automatic pattern recognition, validated trade probabilities or portfolio execution from an EOD export.

## Review checks and evidence

1. Identify the current product — pass: owner correction identifies the original market-map V1; V2/game captures excluded.
2. Inspect V1 surfaces — fresh Terra browser captures and runtime checks, with lead visual inspection. Owner-supplied V2 frames do not count as V1 coverage.
3. Audit runtime and metric semantics — detailed tested/untested scope in `review_20260921/V1_AUDIT_TERRA.md`; a successful render is not an analytics certification.
4. Inventory all four documents — keep/adapt/defer/drop coverage in `review_20260921/IDEA_INVENTORY_TERRA.md`; dated proposals are not assumed to be unimplemented or correct.
5. Produce a V1-only refinement plan — this document. Proposed treatments are design judgments, not measured usability improvements.

### What the screenshots establish

Lead also inspected fresh V1 Matrix, Radar and Stock Story captures. ADR, rVol, RS, breadth, liquidity, setup cards and an OHLC chart already exist: the priority is consistent semantics, legibility and linkage, not adding duplicate indicators. Radar cards currently expose many badges and plan numbers at once; Stock Story's chart is compressed beside several explanatory boxes. Matrix is valuable for exact comparisons, but needs an obvious sort direction and a stronger leader-first summary.

The fresh V1 landing screenshots establish an existing Beginner/Pro switch, Tonight narrative, market participation, sector leadership, unusual-activity/base summaries, candidate cards, Map/Stock Story/Watchlist navigation and an offline-EOD label. These are useful foundations; the detailed runtime audit establishes the deeper view coverage.

V1 already has a restrained dark appearance, unlike the discarded pixel-game design. Its landing screen is text/card-heavy: multiple summaries repeat similar information, candidate cards lack visual price context, and large gaps dilute the hierarchy. At narrow width, the top navigation is crowded and clipped while the summary/cards become a long vertical feed. Preserve the dark foundation; improve information density, typography, responsive navigation and linked chart graphics rather than reskinning everything.

### Trust issues that outrank decoration

- **Conflicting dates:** fresh V1 screenshots show headline 2026-08-21 but session 2026-09-21. All date-bearing labels must come from one selected-session contract.
- **Institutional wording:** the narrative says institutional volume participation and the leadership card says Institutional Rotation. Price/volume/delivery proxies alone do not establish investor identity. Use elevated participation unless supported by explicit source evidence.
- **Stale surveillance data:** the V1 banner declares surveillance as of 2026-09-05 and no GSM. Keep this visible and distinguish unavailable coverage from a clean surveillance status.
- **Setup claims and money math:** verify IPO identity, event evidence, missing histories and account defaults in the runtime audit before making cards more persuasive. No capital, risk %, stop or liquidity participation cap is approved by this proposal.
- **Universe consistency:** market, mapped stocks, ETFs and filtered candidate populations differ. Every percentage/rank/count needs an eligible universe and denominator; a filtered view must not silently rewrite the global regime.

## What to pick from the four documents

| Document | Bring into V1 | Adapt or verify first | Leave out of the active plan |
|---|---|---|---|
| FEATURE_MATRIX_2026-09-19.md | Expose useful existing fields: RMV, activity history, RS horizons, base stage/depth, ADR, liquidity, extension, gap/hold and catalyst evidence. Reconcile duplicates and Python/JS formula parity. | Proposed score weights, stage penalties, conjunctive bonuses, Chop, ATRMax, trend intensity and pattern thresholds require explicit formulas and out-of-sample evaluation. Activity is not proof of institutional buying. | Automatic weight/risk changes; piling every indicator into a score; claims of predictive superiority without evidence. |
| DESIGN_EVENT_BOARD_IPO_EP_20260920.md | Adapt IPO/EP event lanes into V1 Map filters and Stock Story evidence: event-day anchors, listing clocks, source dates, unavailable reasons, changes since the prior session and raw deal evidence. | A V2 event renderer is not already a V1 feature. Reuse data contracts only after full-universe coverage, original listing identity, short-history handling and PIT checks. | Treating every recent exchange listing as a fresh IPO; treating bulk/block trades as accumulation; treating the small EP retest study as a strategy. |
| DESK_V2_EXECUTION_MAP.md | Shared selection, source strip, reusable presentation adapters, denominator discipline, analytics reducers, browser checks and human task tests. | Apply boundaries incrementally inside V1 modules, with one source of metric truth. Use acceptance gates without inheriting V2 build order. | Separate desk_v2 shell/cutover, replacement-app queue, game/practice delivery and rewrite-first dependency chain. |
| VISION_V2_2026-09-19.md | Environment → theme → setup → activity → trigger evidence → risk context; glance/evidence/raw disclosure; beginner explanations and pro density from one model. | Make the sequence a research guide, not a mandatory funnel that hides reversals, quiet coils, IPOs or exceptions. Keep candidate families separate. | New five-screen replacement, automatic deletion of current views, unvalidated combined confidence, game framing. |

The detailed Terra inventory is the coverage ledger for individual proposals. This table is the product decision, not a claim that all suggested metrics are missing today.

## Proposed V1 experience

Keep the four existing Beginner destinations: Tonight, Map, Stock Story, Watchlist. Pro mode exposes denser lenses/tables over the same data. Put Themes, Setup research and Events inside Map as lenses or subviews; put educational evidence inside Stock Story; expand Watchlist with notes rather than creating another top-level journal app. Do not port V2's eight-tab navigation, game vocabulary or fixture screens.

### Tonight: the market in one screen

Keep Tonight's market story, but shorten it to an evidence-backed summary and place the actionable research hierarchy above the fold. Consolidate repeated participation/activity cards and make the path into Map obvious. Keep data warnings visible, with details expandable.

Suggested desktop composition:

```text
SATMAPS   EOD · selected session   Search symbol/theme   Data health
Tonight               Map               Stock Story       Watchlist
Regime + trend | breadth + history | leadership | data coverage
Flat sector/theme heatmap                         Selected theme
                                                 members + sparkline
Watch candidates · why here · near/above pivot · activity · liquidity
Changes since previous session                   My watchlist
```

Use actual breadth histories rather than a large categorical DANGER block alone. Show the numerator, denominator, exclusions and eligible universe. Separate market state from stock setup state. A compact heatmap preview here can reuse the Map renderer; keep the full explorer in Map.

### Map: themes as the visual centrepiece

- Add a **flat, aligned theme-summary grid** alongside the existing stock-map view, not V2's isometric territory. Sector/industry hierarchy is explicit; thematic memberships may overlap and must not be summed as disjoint constituents.
- Give each tile a readable name, selected return/RS value, breadth fraction and small historical sparkline. Keep labels outside tiny blocks when space is insufficient.
- Lenses: price return, relative strength, breadth, activity, setup density. One color meaning at a time, with a persistent legend and unit. Size encoding, if offered, is separately labelled; use equal area by default to avoid hiding small groups.
- Select 1D, 3D, 5 trading sessions, 10 sessions, 20 sessions. A separate calendar-week mode is only useful if explicitly defined; do not present 5D and 1W as two distinct signals by accident.
- Click a tile to open member rows; click a member to open Stock while preserving lens, filter and session. Search, hover, keyboard focus and selection highlight the same object across tile, list and chart.
- A 3D/5D/20D heat strip or compact slope chart is more informative for emerging leadership than several separate screens. Label it descriptive and lagging, not a forecast.
- Keep the existing matrix as a Table view for exact comparisons. Avoid animated reranking while the user is reading.

### Stock Story: chart first, evidence beside it

Give the OHLC/volume chart the main area. Use a compact identity/status row, then a side panel with four groups: structure, strength, activity, event context. Put verbose explanations and raw provenance behind explicit expand controls, without hiding critical limitations.

Overlay only what the user requests: base high/low, pivot, selected moving averages, event-anchored VWAP, earnings/listing markers and measured extension. Every overlay has a legend and its data/anchor basis. A horizontal range graphic can show price relative to base and pivot, but must allow price outside the base and name invalid/missing geometry.

Candidate lists show why included, why not actionable and freshness. Keep a comparison tray for selected names, displaying the same fields and horizons. Use Watch / Note / Dismiss as research actions; an actionable trade plan remains gated by actual policy and explicit user inputs.

### Map setup lens: measured structure × measured activity

Borrow the useful two-dimensional idea as an optional V1 research lens, not an extra mandatory screen. Define orientation and units from scratch rather than copying V2's contradictory axis labels. Prefer real fields as the default: a clearly defined contraction measurement versus rVol/activity. Base depth is not interchangeable with RMV and must not silently be relabelled VCP quality.

Provide two presentations of the SAME population: a compact scatter/2×2 summary and an accessible sortable table. Select a region to filter the table; select a point to open Stock. Label missing/unclassifiable names outside the quadrants, never force them into Dormant. Explain whether high/low is an absolute threshold or a universe percentile.

Use plain region labels (tight + active, tight + quiet, loose + active, loose + quiet). "Extended" requires actual extension evidence; loose + active alone does not prove extension. Experimental composite mode may remain available with formula/version/validation status, never as the default authority.

For reversals, pullbacks, flags and VCP-like formations, show **research candidates**, not certain detected patterns. Evidence rows identify prior trend, pullback depth/duration, contraction sequence, volume dry-up, reclaim level and proximity to pivot. A manual Confirm pattern / Reject label belongs in the journal and can later support detector evaluation.

### Map event lens: import the good idea, not the game screen

Adapt separate IPO and EP lanes with a shared compact card inside Map, linked to Stock Story. Card fields: symbol, event type, source/known-at date, sessions since event, reaction/gap state, base state, anchor and current distance. Add price thumbnail only if the relevant history exists.

Use explicit states: reacting, delayed follow-through, pullback/reset, invalidated, insufficient history. Separate confirmed earnings catalyst from a price-only EP detector. IPO identity, exchange listing date and listing-history availability are different facts. Do not import new arbitrary eligibility thresholds from the documents.

A concise Changes since previous session panel is high value. Only emit changes when both snapshots and their universes are comparable. With an old feed, show "No fresh source data" rather than "No events". Bulk/block deals stay raw dated evidence; buyer identity classifications need an auditable source.

### Watchlist notes and contextual learning

Extend the existing Watchlist with timestamped watch decisions. Keep the user's reason, entry-condition note, invalidation note and follow-up outcome separate from the scanner's suggestion. Do not overwrite prior notes when data changes. Export/import and session provenance matter more than reward mechanics.

Borrow source-backed learning cards as optional Stock Story explanations, not a port of the full Guru File screen. Show a short excerpt and applicability tags, with source and contradictions on expansion. Separate educational material, experimental rule, validated finding and active calculation; a quoted rule is not a live signal.

Do not import the V2 Intraday Lane. A real intraday workflow would require a separately scoped feed, freshness/session semantics and operational checks; it is outside this EOD refinement.

## Metrics: useful hierarchy, not indicator overload

| Layer | Main-view fields | Evidence/drill-down | Required contract |
|---|---|---|---|
| Environment | Regime label, breadth, participation change | Breadth history, new highs/lows, benchmark trend | Named universe, denominator, session and unavailable counts |
| Leadership | Selected-horizon return and RS | RS history, theme breadth, member contribution | Benchmark, return convention, horizon, percentage points versus percentile |
| Structure | Base stage/depth, pivot distance, contraction | RMV, range history, prior leg, pullback geometry | Formula/window, enough observations, adjusted OHLC policy |
| Activity | rVol, traded-value liquidity | Delivery/pressure history, volume spikes, quiet-to-active transition | EOD rVol denominator/window and missing-session handling; no institutional inference |
| Movement budget | ADR and extension | Range utilization, distance in ADR units, gap history | Price-unit consistency, normalization basis, current-bar inclusion rule |
| Event | IPO/EP identity and age | Filing timing, reaction, AVWAP anchor, raw deals | Event time versus known-at time, original listing verification, feed freshness |
| Readiness | Observed/blocked/missing criteria | Individual conditions and evidence | No probability wording; no automatic execution authority |

First expose and reconcile the existing metrics. Only then add missing calculations. Avoid three versions of RS or separate browser/Python definitions. Compute multi-session returns from consistent prices/session windows, not by summing daily percentage changes. Missing data is unavailable with a reason, not zero; short-history IPOs get the metrics they support without fabricated long-term ranks.

No new score-weight recipe is approved here. Use transparent sortable columns and explainable filters before adding a composite. Any later composite needs an explicit target, frozen formula version, sample coverage, point-in-time inputs, held-out evaluation and a comparison against simple baselines. Do not confuse a descriptive percentile, a quality checklist and a probability of profit.

## Modern visual and motion system

Design proposal: evolve V1's existing dark workspace with clear raised panels, readable sans-serif text, tabular numerals for metrics and one consistent icon family. A light theme is optional later, not prerequisite work. Reserve saturated green/red for directional market values, amber for caution and a distinct neutral/blue treatment for selection and provenance. Avoid importing V2 pixel fonts and stacked thick borders. Use spacing, weight and subtle surface contrast to establish hierarchy.

Make charts the graphics: heat tiles, small multiples, breadth bars, range/pivot tracks, activity histograms and event timelines. Decorative 3D terrain, spinning gauges and neon backgrounds consume attention without adding market evidence.

### Traffic lights without false certainty

Never compress everything into one green Buy light. Three independently labelled statuses:

- **Data:** current / stale / unavailable, with source timestamps.
- **Environment:** the declared regime and its evidence, not a trading instruction.
- **Setup checks:** observed / blocked / incomplete, with reasons; an observed checklist is not validated expectancy.

Every color has a text label and icon/shape. An unknown state is grey and named, never amber by default. A safety block remains visible even when details are collapsed.

### Motion contract (proposed, not measured performance)

| Interaction | Treatment | Truth and control |
|---|---|---|
| Hover/focus | Soft border/surface emphasis; no large scaling | Keyboard equivalent, no motion needed to identify focus |
| Tab/drawer transition | Short fade or small slide, roughly 150–250 ms | No delayed access; reduced-motion switches instantly |
| Heatmap lens/session change | Brief color crossfade; stable tile positions | Show selected session throughout; do not imply live ticks |
| Selection across views | One brief outline emphasis | Same selection everywhere; no persistent flashing |
| New item after a genuine refresh | One gentle highlight, then a static New badge | Only when source data actually changed; never replay on every render |
| Historical playback | User-started, labelled Historical replay, pause and step controls | No future information; stop at missing sessions; no autoplay on boot |
| Data/build load | Indeterminate indicator if work is unknown; real done/total if measurable | No fake 0–100% bar or artificial delay; error/empty states terminate loading |
| Breadth/history coverage | Static labelled proportion bar | Numerator and denominator visible; this is not a loading bar |
| Setup criteria | Discrete check list, optionally completed/required bar | Name missing criteria; completion is not win probability |
| Alert | Static warning plus optional single restrained emphasis | No endless blink; acknowledge only where it has meaningful semantics |

Honor system reduced-motion and retain an in-app control. No flashing effects. Automatically moving or updating content requires appropriate pause/stop controls, and color must not be the only information carrier. Sources: [W3C animation guidance](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html), [pause/stop/hide guidance](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html), [use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html). These are accessibility constraints, not evidence that animation improves trading decisions.

## Delivery order and pass/fail gates

| Slice | Deliverable inside V1 | Pass condition |
|---|---|---|
| 1. Trust and scope | Correct dates, proxy wording, population labels, event identity and money-input behavior | Same session/symbol/metric agrees across screens; unknowns remain unknown; no guessed sizing |
| 2. Visual foundation | Typography, panel hierarchy, sticky compact shell, responsive navigation, semantic statuses | All existing workflows reachable by keyboard; no clipped critical text; desktop and narrow captures reviewed |
| 3. Map + Tonight | Linked theme-summary heatmap, lenses, multi-horizon strip, short factual summary | Tile/list/drill counts reconcile; fixed legend/units; selection and filters persist |
| 4. Stock + Setups | Chart-first evidence panel, raw-field quadrant, table fallback, manual pattern review | Axis and membership fixtures pass; missing histories isolated; no proxy promoted to certainty |
| 5. Events + changes | Current source-backed IPO/EP lanes and comparable-session changes | Known-at joins and listing identity checked; old feeds cannot produce fresh-event claims |
| 6. Watchlist + selective polish | Watch notes, export, contextual learning, purposeful motion | Notes survive reload/export; reduced-motion works; no synthetic progress or unsolicited blinking |
| 7. Research promotion | Evaluate proposed new metrics/ranks separately | Formula parity, PIT evaluation and held-out evidence before affecting selection/risk |

Do not wait for all analytics research before improving readability. Do not use visual polish to conceal unresolved data semantics either. Keep money-math changes in a separately authorized slice with before/after worked examples.

Human acceptance is task-based: identify the market state and its source, find a strengthening theme, explain why a name appeared, distinguish a fresh IPO from a relisting, inspect a pullback candidate and save a watch reason. Record completion, wrong interpretations and time; the vision's under-a-minute target is an aspiration until tested. Run these tasks with the owner on the actual build, not only screenshots.

## Boundaries

This is a full product-direction review with a bounded runtime audit, not exhaustive certification of every calculation, source feed, browser, keyboard path or financial outcome. The UI-enhancement skill informed hierarchy, responsiveness, interaction and regression gates; constraint-capture preserved the owner’s V1-only direction and screenshot correction in TASKS. Terra supplied the detailed audit and document inventory; the lead independently inspected V1 screenshots. V2 source checks were used only to reject unsafe transfers, not reported as V1 defects.

Work-log incident: the delegated inventory agent accidentally overwrote the shared ledger. An external lane restored committed records; this lane recovered two known missing tail records. Full uncommitted-history recovery is not established. See `review_20260921/LEDGER_INCIDENT.md`. This is a material process failure, not a runtime finding.

Risks: historical/filtered data can look more representative than it is; elegant visuals can overstate unvalidated proxies; more indicators can double-count the same evidence; EOD movement does not prove an entry opportunity. None of the proposed visual changes or new analytics has been implemented or user-tested in this review. Ledger recovery remains partial.
