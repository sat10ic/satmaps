# BananaPatterns → SatMaps: comparative UX and technical review

Attribution-ID: attr-satmaps-root-banana-comparison-20261007-001

## Verdict

**BananaPatterns is materially clearer in the inspected Breadth, setup-stage and stock-chart workflows. SatMaps has a broader research and evidence architecture, but breadth of capability is not proof of better usability or better results.** Adopt the interaction principles below inside the approved SatMaps newsprint design. Do not clone the competitor, add a second product, replace trading mathematics, or declare a backtest valid because its interface looks polished.

This is an assessment and implementation proposal, not a product patch or graph acceptance. No product code, database, canonical graph, accepted release or engine was changed.

## 1. What was checked, and what was not

Review date: 2026-10-07. Desktop only. Public, signed-out BananaPatterns session.

| Check | Evidence / outcome |
| --- | --- |
| Breadth over time | Actual browser screenshot and DOM: four accessible line-chart cards, universe count, period/universe controls. PASS for inspection, not numerical validation. |
| Breadth across industries | Actual screenshot and DOM after switching view: ranked bars, named ranking measure, period, sort direction and member counts. Some rows blurred for account access; gates left intact. |
| Setups / Screens | Actual screenshot and DOM: stage selection, changes feed and result controls. Opening Filters produced a login dialog. Rule editing behind that gate was NOT tested. |
| Stock detail | Actual Infosys drawer screenshot and DOM: candles, base/pivot annotations, averages, volume and separate detail tabs. Inspectable public example, not detector validation. |
| Backtest | Actual input-screen screenshot and methodology dialog. Run action produced a login dialog. No results, equity curve, trade export or independent replay verified. |
| Other market tools | Market menu observed. Indices DOM inspected; screenshot failed. Rotation navigation did not yield a verified destination. Resources navigation failed. Compare, Strength and authenticated Watchlist not tested. |
| Public technical material | Read exposed script/style URLs and official data/library/terms statements. Requests to inspect public app.js/judge.js through the web tool failed. No public repository surfaced in the focused search. No backend/database source established. |
| SatMaps | Current targeted source inspection; latest S70/S73 receipts; saved product captures and original TODAY preview viewed directly. Not a fresh full-tool browser acceptance run. |

Browser control had intermittent timeouts. Failed actions were not counted as successful checks. The scope is a strong comparison of the principal requested surfaces, **not an exhaustive certification of every BananaPatterns feature**.

### Source register

- [Breadth](https://bananapatterns.com/market/breadth)
- [Screens and stages](https://bananapatterns.com/screens)
- [Stock detail: Infosys](https://bananapatterns.com/stock/infosys)
- [Backtest and its public methodology dialog](https://bananapatterns.com/backtest)
- [Indices](https://bananapatterns.com/indices)
- [Official terms, data attribution and library statement](https://bananapatterns.com/terms)

Banana browser screenshots were viewed in the audit session; no local screenshot archive was exported. They are not presented as durable paired acceptance receipts. Local SatMaps visual evidence inspected:

- `views/audit/s70/orch26/s70_product_drawer_row_1600.png` — actually shows TODAY, not an open drawer; do not use the filename as proof of drawer acceptance.
- `views/audit/s73/s73_lab_overview_1600.png` — global shell and Lab entrance.
- `views/audit/s61/s61_product_overview_1600.png` — IPO section below research-ledger content.
- `views/audit/s61/s61_product_detail_1600.png` — source/method-heavy IPO detail region.
- `design/previews/screens/01_TODAY.png` — original newsprint composition reference, not a current product.

## 2. The important difference: a reading order, not an absence of features

Banana's inspected screens separate orientation, selection and detail. SatMaps often places market diagnostics, research provenance, controls and the working result together. The reader must decide which words matter before doing the task.

The saved Lab capture is decisive: industry strips, Direction, a regime study and a ticker all appear before the Lab working tabs. The saved IPO overview appears beneath ledger rows. In IPO detail, descriptive state, freshness, map definition, calculation history and lifecycle language occupy the same visual level.

This is not solved by replacing a few nouns or enlarging the type. It needs **priority, grouping and task continuity**. A layperson must be able to identify the purpose, read the result, select an item and understand what the tool cannot conclude. No separate beginner/advanced interface.

The original SatMaps preview already has a coherent ink/blue/warm-paper identity. Keep that identity, Cards hierarchy and Flow. Use Banana as a workflow benchmark, not a replacement palette or rounded-card template.

## 3. Surface-by-surface adaptations

| Surface | Observed advantage / SatMaps gap | Recommended SatMaps adaptation |
| --- | --- | --- |
| Breadth | Banana assigns each visible chart one measure and an adjacent value. SatMaps receipt still records coded headers and method-banner noise. | Lead with named participation measures and dated counts. Keep Command/Flow and existing calculations reachable. Method and provenance belong in a labelled disclosure, not the primary reading path. |
| Industry / sector | Banana offers an explicit ranking metric, period and direction. SatMaps cards combine returns, RS, activity and participation without an equally clear ordering story. | Default to one disclosed leadership measure. Let users select the measure and period; show rank, return, participation and evaluated stock count. Drill into members without losing selection. |
| Setups | Banana stages and recent changes precede results. SatMaps family codes and unrelated diagnostics complicate the first decision. | Separate **setup type**, **observed stage** and **plan availability**. A stock can have a forming base and no usable plan. Show a short explanation and a marked chart, not a badge alone. |
| Stock cards | A chart provides structure before detailed measures. SatMaps currently assembles header, context, catalyst, chart, plan, meters and actions in each card. | Primary card: identity, explained setup/stage, chart, one useful distance/status, next action. Reveal full measures and provenance on demand. Keep Reactor and ADR Max accessible and correctly named; do not remove them to reduce clutter. |
| Stock drawer | Banana's visible base/pivot/averages/volume make the current structure legible; detailed measures have tabs. | Preserve the clean approved drawer composition. Plot admitted base boundaries and levels, then offer independent toggles for VCP, IPO/EP, averages, volume and other indicators. Unknown structure stays unknown; never infer an event from a price shape. |
| Screener | Banana connects screen results to stock detail and backtesting. SatMaps has versioned presets and admission gates, but these need a clear operator workflow. | Choose rules → see matching stocks → open the same stock drawer → add to shortlist → test only if eligible. Show the rule in plain English alongside its exact structured definition. |
| IPO / EP Lab | SatMaps has specialist source/evidence concepts not established as equivalent in the inspected competitor. Its presentation is too research-internal. | Lead with a visual cohort/event board and a selected stock. Show missing-input impact once. Put source tables, definitions and version strings in Evidence. Retain event versus price-response separation and unmeasured names. |
| Research / backtest | Banana's input groups explain what the operator controls. SatMaps' queue/ledger emphasis can obscure the experiment itself. | Lead with question, rules, dates, eligible sample and Run/blocked reason. After a valid run: results, equity/drawdown views, trade list and evidence. Keep policy comparison, heatmap and ledger available beneath this task path. |
| Changes / Record | A dated changes feed provides an immediate reason to inspect a name. | Improve the existing Moves and Record surfaces rather than adding another feed. Preserve both Moves/Plans tabs and all five Moves entries. Keep new observations separate from validated outcomes. |
| Navigation / learning | Banana's menu describes the job of each destination; its homepage offers topic tours. | Add a one-line purpose to each SatMaps destination and short contextual demonstrations using the actual tool. Help must explain a selected measure, not dump a manual over the screen. |

### Sector metrics: be exact before being attractive

The owner's proposed 1-month/3-month relative performance, share above the 50-day average, and recent high/low counts are useful candidates. They are **different measures**, not interchangeable scores.

- Define the comparison universe and whether relative performance means percentage-point difference or a relative-return formula.
- Define trading-session windows, eligible stock population and missing-history treatment.
- For participation, display numerator and eligible denominator. A missing average is not a below-average stock.
- Define whether recent high/low counts mean distinct stocks or events. Show the time window.
- Sort daily after the input snapshot is admitted. Display the selected measure, period and data date. Preserve unknowns and tie handling; do not let missing values become zero.
- Keep thin groups identifiable. Do not import a competitor's small-sample cutoff without deciding and documenting SatMaps' own rule.

Changing the visible sort is not authorization to alter the underlying ranking/trading engine. Preserve the existing ranking as an available named sort.

## 4. Backtest: adapt the explanation, scrutinize the assumptions

Banana's visible form groups entry, stop, exit and costs separately from capital, positions and sizing. Its public methodology describes a daily-OHLC portfolio simulation. Running it required login in this review. [Source](https://bananapatterns.com/backtest).

The same dialog discloses current industry/index membership, full-day breakout measures, an entry-day stop-order heuristic, simplified circuit handling and last-price handling of stopped-trading companies. It excludes dividends and taxes. These are source disclosures, not independently reproduced engine findings. [Source](https://bananapatterns.com/backtest).

**Do not copy those assumptions silently.** Current membership can bias historical selection. Full-day information cannot justify an earlier intraday choice without a timing model. Daily OHLC cannot establish the order of entry and stop touches. A last printed price does not prove liquidation was possible.

SatMaps should make the following visible and testable before calling a result validated:

1. Point-in-time universe, membership, identity and rule version.
2. Adjusted/unadjusted price basis and corporate-action handling.
3. Information available at decision time, separate from later event/outcome facts.
4. Fill timing, gap fills, ambiguous-bar policy and price-band/illiquidity refusals.
5. Cash reuse, concurrent positions, exposure and turnover constraints.
6. Costs and exclusions; open, censored and unavailable outcomes kept distinct.
7. Reproducible run identifier, input lineage, rejected trades and an inspectable trade ledger.

This list is a proposed review contract, not a claim these gates are all implemented or that SatMaps' engine is superior. Existing corrected-engine and outcome-research gates remain mandatory. A descriptive IPO/EP result is not a simulated trade.

## 5. Public code and database: what can actually be concluded

Certain: the loaded stock page exposes separate assets named `app.js`, `judge.js`, `klinechart.js`, `klinecharts.min.js`, `guide.js` and `style.css`. It also loads Clarity and Cloudflare analytics scripts. Filename separation is visible; implementation responsibilities and backend topology are not proven by filenames.

The official site identifies KLineChart under Apache 2.0 and attributes its EOD data to NSE/BSE with Accord Fintech value addition. Its terms describe proprietary site code/content/methods and restrict scraping, copying, redistribution and model training. Public visibility is not an open-source/database licence. [Source](https://bananapatterns.com/terms).

Unverified: server source, schema, SQL, detector implementation, historical database completeness, production ingestion schedule, data revisions, algorithm parity and backend security. A focused public repository search found no matching result; that does **not** prove no repository exists. Public script retrieval failed through the web tool. No hidden endpoint, private database, token or authenticated storage was probed; no dataset was downloaded.

For a source-level engine comparison, obtain a licence-authorized repository or documentation/API contract. Until then, the defensible review is of exposed client metadata, public methodology and observable behavior—not a database audit.

### SatMaps technical integration recommendation

Use one shared stock/observation contract across TODAY, Setups, Screener, Lab, Record and drawer. It must keep identity, setup family, observed stage, plan eligibility, timestamps and unknowns separate. The UI formats admitted facts; it does not create missing detector results.

Use one metric catalogue containing label, short meaning, formula, units, source population, time basis and missing-input reason. This prevents the same numerical value being described differently on cards, tables and charts. Existing math remains unchanged unless separately authorized.

Use a shared chart layer registry bound to admitted source evidence. Each base/event/level layer needs identity, interval, calculation version and availability. A toggle controls visibility, not the existence or truth of a signal. Preserve the current renderer first; adopting a new chart library is not necessary to fix hierarchy.

Live observations and LLM output should remain separate facets. Neither replaces the dated analysis snapshot. The assistant explains cited facts on demand; model proposals do not become engine levels or orders. These are proposed implementation boundaries, not deductions about Banana's private architecture.

## 6. Where SatMaps is stronger—and where it is not proven stronger

**Demonstrated local transparency:** the inspected Breadth source explicitly handles eligible denominators, unavailable members and current sector mappings on older dates. The IPO view distinguishes unmeasured names and provisional identity. These are useful capabilities worth retaining, but their current presentation is excessively prominent and technical.

**Broader documented scope:** specialist IPO/EP lifecycle work, event/response separation, controlled research, source sufficiency, corrected-engine gates and bounded LLM proposal contracts. These are architectural strengths. They are not proof of release readiness, profitability, current/live coverage or universal usability.

**Not a current open defect:** the older audit found flat-base/Reactor/VCP family mislabeling. Current `ui/js/card.js` has CARD-04 logic separating VCP, base, activity, IPO and EP tokens. This targeted source correction is present; this review did not rerun its regression or accept a newly rendered card. Do not repeat the old finding as unchanged.

**Still visible in the sampled product:** method prose, coded Moves measures, dense right rails, global context ahead of Lab and source definitions mixed with IPO answers. The latest S70 receipt itself lists remaining tab-level wording issues. Its bounded checks do not establish whole-tool comprehension.

Banana is not perfect either: numerous screen filters are truncated at the inspected laptop viewport; dense stock measure tables remain; some instructions still use trading slang; disabled/gated controls interrupt exploration; pale secondary text needs measured contrast testing. No formal STE compliance or independent novice usability study was established for either tool.

## 7. Recommended order: repair existing workflows, not expand the backlog

Map these recommendations to existing owners after inspecting the current graph/leases. Node references are routing suggestions, not new status assertions or permission for overlapping writers.

| Order | Existing surface / owner route | Mechanical pass condition |
| --- | --- | --- |
| 1 | Shared shell; S16/S46/S28 | On Lab/IPO/EP, purpose, tabs and first result appear together without unrelated market blocks above them. Same capability for all users; 1280/1600 desktop checks. |
| 2 | Cards / drawer / visual parity; S14c/S45/S46 | A user can name the setup, locate the marked structure and explain plan availability. Reactor/ADR Max and required layers remain discoverable. Values and setup identities match admitted inputs. |
| 3 | Breadth / Themes / Matrix; S44 and existing renderer owners | Named metric, date, universe and numerator/denominator; daily selectable sort; selected group drills into matching members; no hidden unknown-as-zero conversions. |
| 4 | Screener / IPO / EP; S38/S39/S36/S55/S61/S62 | One selected stock persists through result → detail → shortlist. Missing inputs have a short impact statement; evidence is recoverable, not removed. |
| 5 | Research / backtest; S17/S22/S37/S58 | Plain experiment form, explicit admission gate, preserved historical evidence, reproducible accepted results only. All timing/fill/cost edge fixtures pass. |
| 6 | Integration; S73/S28 | One artifact-bound reference/product capture set, task interactions and independent visual judgments. Font/token/screenshot-presence tests do not replace composition or usability review. |

Use the existing `UX_OVERHAUL_PLAN_2026-10-06.md`, not a competing UX programme. These recommendations refine its evidence and acceptance tasks. No canonical graph transition was made here.

### Whole-tool language and usability gate

For every surface, test these questions with a new user: What does this page show? What changed? What can I open or change? What does this measure mean? What is unknown or withheld? Can I return without losing my selection?

Prefer direct wording such as “Price is above the 50-day average”, “No approved plan”, and “Listing identity is not verified”. Keep exact dates, units, numerical meaning, warning severity and source references. Explain retained technical terms where used. Do not replace accurate uncertainty with optimistic prose, and do not claim formal ASD-STE100 compliance.

## Risks and limits

Fresh Banana visuals were inspected, but not durably archived or measured for contrast. Several controls require an account; browser timeouts blocked some secondary destinations. Backend code/database and engine correctness remain unverified. SatMaps comparison uses selected current source and saved captures, not one newly bound full-tool build. The report proposes adaptations only; no product implementation, graph DONE, accepted-release promotion or data/math change occurred.
