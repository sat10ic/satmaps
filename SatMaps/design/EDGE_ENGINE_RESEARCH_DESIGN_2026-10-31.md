# SatMaps: from screening to an edge research and trading engine

Attribution-ID: attr-satmaps-edge-research-design-20261031-001

Date: 2026-10-31. Status: researched design proposal, not implemented or a claim of profitable strategies. This document refines the existing [October 31 engineering plan](EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md); it does not replace it with a second implementation queue. No production code, account limits, credentials, orders or schedules were changed.

## 1. The objective

Build a personal Indian-equity research desk that finds changes in demand, information and available supply before a conventional breakout screen does; turns them into conditional trades; and learns which combinations actually pay after costs. Include one-to-two-session bursts as well as longer swings. Keep exploratory ideas visible and permit deliberate experimental risk. Preserve themes, EP/dEP, IPO analysis, stock cards, charts, watchlists, alerts, existing analytics and research history.

Success has two separate tests:

1. **Discovery:** did SatMaps surface the opportunity early enough, with useful evidence, at a manageable alert rate?
2. **Trading:** could its stated entry and exit actually have earned money after friction, including failed setups and gaps?

Finding tomorrow's runners somewhere in a large list passes neither test by itself. A high win rate is not mandatory: a strategy can be attractive through infrequent large gains, provided the entire payoff distribution supports it. The target is conditional positive expectancy and useful asymmetric exposure, not a promise to identify every rally.

### Recommended approach

Three approaches were considered. Adding more detectors to the current scores is cheap but risks counting the same event repeatedly. An LLM-first stock picker can reason about filings but cannot reliably manufacture prices, probabilities or fills. **Recommend a hybrid research desk:** deterministic measurement, several economically distinct trade hypotheses, a tool-using researcher, replay and forward evaluation, and one portfolio allocator.

Keep the existing five-layer architecture—data, signals, strategies, validation, allocation. Add the research investigator across those layers and use one shared decision record for the UI. The first useful release must run from ingestion to visible stock/theme decisions and an archived outcome record.

## 2. What is already present, and what this proposal changes

| Existing capability | Preserve | Change or extend |
|---|---|---|
| Daily features, relative strength, ADR, compression, highest-volume measures, delivery and footprint calculations | Numerical definitions, history and reproducible calculations | Add trajectories, changes relative to each stock's normal, data coverage and competing interpretations |
| `web/tools/presence.py` | Whole-universe participation discovery and provisional evidence labels | Group correlated measures; retain earlier strong activity during a quiet pause; let the research queue examine names outside published top tiers |
| EP/dEP, IPO and event ingestion | Existing calendars, event identities, archetypes and listing history | Separate pre-event speculation, released-information reaction and delayed continuation; repair historical coverage before inference |
| Theme ranking, constituent analysis and charts | Existing theme universe and stock/theme navigation | Measure independent participation breadth, leader-to-peer transmission, concentration and what changed since the prior run |
| Stock and theme cards, watchlists, alerts | Existing product surfaces | Consume the same current decision and its evidence; show research status separately from entry status |
| Advisor preparation/import and validation | Existing provenance and rendering machinery | Remove READY/WATCH-only research coverage; add source, history, chart and peer tools; publish actual reasoned decisions |
| Testlab, registries, ledgers and portfolio simulation | Previous failures, comparison machinery, trade resolution and configuration | Strategy/version-aware outcomes, realistic intraday fills, explicit experiment budgets and a consistent portfolio mandate |

Direct source checks confirm that `presence.py` exists and labels its weights provisional. `advisor_analysis.py` still describes the deterministic selection as authoritative, and `_stock_eligible` admits selected READY/WATCH rows. These facts differ from saying that SatMaps has no discovery code. The gap is converting the existing measurements into a connected research-and-execution process.

The newer engineering plan reports additional Phase 1 research. Its numerical claims were not rerun in this design task and must retain their original evidence links. Its distinction between relative improvement and absolute profitability is essential.

The prior July–October presence study remains a measured baseline. Independently reaggregating its saved signal and outcome CSVs again gives:

| Fixed next-open / fifth-session-close policy | Observations | Mean net return |
|---|---:|---:|
| Pre-results presence | 92 | -2.62% |
| General presence top 20/day | 1,538 | -0.79% |
| Post-results presence | 857 | -1.07% |

These assume 0.30 percentage-point roundtrip friction. They are overlapping signal observations, not portfolio returns. They disprove a profitability claim for that tested implementation in that sample; they do not establish whether a new intraday entry, a better event assessment or an LLM improves results. [Full methodology and independent verification](presence_validation_2026-10-28/REPORT.md).

## 3. Institutional information: what we can observe

Never collapse the following into one label saying “smart money bought this stock.”

| Evidence | Official source and timing | Valid use | Boundary |
|---|---|---|---|
| FII/FPI and DII cash purchases/sales | NSE's daily market-level report, provisional | Market background, divergence and risk context | No complete stock-by-stock allocation; NSE-only and combined-market series must remain distinct |
| FPI sector investment | NSDL/CDSL fortnightly sector reports | Slow sector allocation context for themes | Sector net flow is not the same as change in assets under custody, and neither identifies today's stock purchases |
| Named bulk/block transactions | NSE large-deal reports, disseminated after market hours | Disclosed buyer/seller, size, price, repeated activity, subsequent acceptance | Partial coverage. A disclosed institution can be selling; a large purchase is not proof of informed bullish intent |
| MF portfolio holdings | AMC/AMFI month-end scheme disclosures, published subsequently | Corporate-action-adjusted share additions, new positions and breadth across independent managers | Holdings changes do not reveal exact trade dates or daily net purchases; price appreciation alone is not accumulation |
| Shareholding patterns | Exchange filings with as-of, submission and broadcast dates | FPI/MF/insurance/promoter ownership changes and disclosed named holders | Slow ownership context, not a live money-flow tape |
| Public insider/acquisition/encumbrance filings | Exchange PIT/SAST/pledge disclosures | Open-market acquisition, disposal, dilution or financing context | ESOP allotments, gifts, transfers and pledge releases are not equivalent to discretionary purchases |
| HNI participation | Disclosed named deals/holdings where available | A factual record of identifiable disclosed participants | No complete daily HNI tape established; a large trade alone does not establish someone's wealth, identity or skill |
| Delivery, turnover, trade count and price response | NSE daily security data | Abnormal participation and hypotheses about supply/demand | Delivery is a transaction measure, not named institutional buying; average ticket size is not an identified institution's order size |
| Participant derivatives positioning | NSE participant OI reports plus contract data | Market positioning and stock-level derivatives context where actually available | Category aggregates do not assign each stock's OI to FIIs; every futures contract has both a long and a short |

Source checks: [NSE FII/DII notes](https://www.nseindia.com/reports/fii-dii?os=apprefdapp), [CDSL FPI reports](https://www.cdslindia.com/Publications/ForeignPortInvestor.html), [NSE large deals](https://www.nseindia.com/market-data/large-deals), [AMFI portfolios](https://www.amfiindia.com/online-center/portfolio-disclosure), [NSE shareholding filings](https://www.nseindia.com/companies-listing/corporate-filings-shareholding-pattern), [SEBI's exchange-filing directory](https://www.sebi.gov.in/curation/corporate_filings.html), [NSE derivatives reports](https://www.nseindia.com/all-reports-derivatives).

SEBI's published policy describes trade-wise FPI data released with a six-month lag and masked identities. That is potentially useful research data, not a timely named-buyer feed. [Disclosure policy](https://www.sebi.gov.in/commondata/policy.pdf). Monthly portfolio disclosure within ten calendar days is stated in the 2026 scheme document citing the March 2026 master circular; actual availability still uses the observed publication timestamp. [Official-file source, portfolio disclosure section](https://www.sebi.gov.in/sebi_data/attachdocs/apr-2026/1776938849428.PDF).

### A useful ownership engine

Resolve securities by ISIN with dated symbol mappings, and investors by documented aliases. Keep unresolved identities unresolved. For mutual funds, distinguish schemes from independent AMC decision makers and avoid duplicating share classes/plans. Count quantity changes after corporate actions, not increases in market value. Separate active and index funds; examine whether broad fund inflows explain additions before calling them stock-specific conviction.

Each stock gets two different evidence sections: **disclosed ownership/deals** and **inferred participation**. Slow ownership can strengthen the context for a fresh trigger. It must not be backdated into a historical trade or presented as a purchase made today. Reconcile NSE/BSE disclosures without double-counting the same event.

## 4. The central change: detect sequences

The scanner needs to ask “what changed, what happened next, and what has not happened yet?”

An illustrative sequence—not a tested rule—is unusual participation, limited subsequent downside, contracting pullbacks, sector-relative resilience, then renewed demand through a known level. The alternative explanation is distribution: heavy activity, poor price progress, repeated rejection, then a failed reclaim. The same volume reading can occur in either sequence.

Maintain these separate dimensions rather than one opaque score:

- **Participation anomaly:** unusual turnover, delivery value, ticket-size proxy and persistence, normalized against past observations and comparable liquidity.
- **Price response:** progress per unit activity, closing location, adverse excursion, reclaim speed, failed pushes and residual strength.
- **Supply/structure:** contraction sequence, pullback depth, prior impulse, overhead trading range and known supply events.
- **Catalyst:** freshness, economic materiality, surprise proxy, source reliability and event clock.
- **Tradability:** spread, turnover, likely impact, locked prices, entry distance and exit capacity.
- **Evidence maturity:** experimental, historically studied, forward-observed and supported or contradicted in a specified market context.

Highest-volume tags, pocket pivots and delivery anomalies can describe related activity. They are not automatically independent confirmations. High ADR measures movement potential and risk; an ADR floor of 5% or 6% is a hypothesis to compare, not a universal requirement. Linearity/choppiness helps distinguish continuation from reversal contexts, but a blanket smoothness gate can suppress an early transition.

For intraday activity, compare cumulative volume with prior sessions **at the same time of day**, and compare both level and acceleration. A close above daily VWAP does not establish that buying happened in the final hour. Actual timing needs intraday observations.

Research retrieval must combine several streams: participation, fresh catalysts, event-calendar changes, early structure formation, exceptional resilience, ownership changes, and peers of active leaders. Record every candidate's disposition. A budget for deep analysis can queue a candidate; it must not make the candidate silently disappear. Include a small sampled control stream to measure blind spots and reduce fixation on the largest obvious moves.

## 5. The strategy families, in priority order

Every row below is a proposed Indian implementation, not validated alpha. Entry, invalidation, exit and horizon belong to the strategy; a detector alone is not a strategy.

| Priority / family | Financial mechanism to investigate | Candidate and entry logic | What would undermine it? |
|---|---|---|---|
| **First: earnings reaction and delayed EP** | New operating information changes expectations; the market may incorporate it in stages | Read results quality and prior guidance; observe participation and price acceptance; test opening-range/event-VWAP confirmation separately from a later flag reclaim | Exceptional income explains profit growth; information was already expected; the stock cannot hold the reaction; content adds nothing beyond gap/volume |
| **First: early ignition / one-to-two-session continuation** | A sudden demand change persists beyond the first burst | Time-normalized volume acceleration, stock-specific strength, price holding near the upper range, shallow pauses; entry on a recorded completed-bar trigger | Opening activity exhausts, breadth disappears, spreads expand, or delayed realistic entries erase returns |
| **First: pullback and reaccumulation** | A prior demand impulse survives reduced selling and a controlled retracement | Existing footprint plus flag/pennant/VCP or MA pullback; test reclaim and pullback entries separately | Selling expands, support fails, ownership evidence is stale, or the setup is merely an illiquid quiet chart |
| **Next: theme and economic-link transmission** | Material information first affects a leader, customer or input, then exposed peers | Dated supplier/customer and revenue-exposure links; unpriced readthrough plus emerging participation | Link immaterial/stale, impact economically opposite, or sector beta explains the apparent advantage |
| **Next: ownership change plus a fresh trigger** | Repeated disclosed accumulation coincides with new demand or constrained supply | Adjusted MF quantities, independent manager breadth, classified open-market deals; fresh price/participation confirmation | Corporate actions, passive flows or same-manager duplication explain the signal; no post-publication incremental effect |
| **Research: mechanical supply/demand events** | Index changes, offerings and unlocks alter available supply or required holdings | Official announcement/effective dates; estimated demand relative to tradable turnover; distinguish anticipation, implementation and reversal | Flow already priced, funding estimate wrong, or event creates supply rather than durable demand |
| **Retain and study separately: washout/recovery** | Temporary liquidity demand pushes a strong stock away from its normal level | Preserve existing washout work; compare limit and reclaim entry policies on actual fills | Falling price reflects new adverse information, fills cluster in failures, or positive relative lift still gives negative absolute returns |
| **Later: derivatives-assisted long opportunities** | Position unwinding or concentrated exposure can affect cash demand | F&O OI/basis/skew and credible borrow context combined with cash confirmation | Hedging, calendar roll or arbitrage explains it; OI direction is misread; cash execution does not benefit |

Pre-results trading stays available as a **separate event-speculation hypothesis**, especially for an aggressive research mandate. It cannot borrow the evidence of post-results continuation, and an earnings calendar is not evidence of positive results. Maintain overnight gap-loss scenarios explicitly.

For earnings, extract revenue, operating profit, margins, segment mix, cash conversion when reported, exceptional items, dilution, guidance changes and order materiality. Compare with the information previously available. Without historical analyst expectations, call the result a historical surprise proxy—not a consensus beat. A transcript released later cannot support an earlier entry.

### Traditional price action and SMC

Code flags, pennants, VCPs and MA pullbacks as measurable structures with confirmed pivots, contraction depth, duration, volume behaviour and clear failure conditions. Record when a pivot becomes knowable; do not draw it retrospectively at its original bar and pretend it was available then.

Translate SMC into testable events:

| Chart vocabulary | Operational observation |
|---|---|
| Liquidity sweep | Breach of a previously known high/low followed by a reclaim within a defined time |
| BOS / CHoCH | A confirmed break of a dated swing structure; test incremental value beyond ordinary breakout/reversal definitions |
| Order block | A mechanically defined pre-impulse zone and subsequent retest; no claim about who traded there |
| Fair-value gap | A precise candle non-overlap pattern; test continuation, retracement and failure separately |
| Absorption | Unusual activity with limited adverse movement followed by observable acceptance/reclaim; a proxy unless richer data establishes more |

Sweeps and undercut/reclaim must share a canonical event where they are the same pattern. Do not count a new name as a new source of confirmation. A “gap fill rate” alone does not specify a profitable trade.

Daily OHLC, volume and VWAP do **not** identify the actual volume traded at every price. A synthetic distribution can be an explicitly labelled approximation; it cannot be sold as an observed POC/value-area profile. Even minute-bar profiles are approximations unless actual volume-at-price data is available. Depth snapshots show displayed liquidity, not hidden investor identity or the full history of executions/cancellations.

## 6. Modern quant methods worth borrowing

These are established research families, not claimed secret or unused Indian strategies. This review found no defensible basis to quantify their adoption by Indian professionals.

1. **Residual strength:** estimate a stock's performance after market/sector effects using only prior data. It can distinguish company-specific demand from riding a broad rally. Test its incremental rank value inside a strategy rather than treating global momentum research as proof of an Indian two-day trade. [Blitz, Huij and Martens](https://repub.eur.nl/pub/22252/ResidualMomentum-2011.pdf).
2. **Economic-link information propagation:** join dated company relationships to material news and test which exposed peers respond late. This uses analysis a person cannot reliably repeat across the entire universe every day. [Cohen and Frazzini](https://www.aqr.com/Insights/Research/Journal-Article/Economic-Links-and-Predictable-Returns).
3. **Disclosure-change analysis:** compare a filing/transcript with prior disclosures, extract new facts and counterevidence, and distinguish material change from positive wording. Managerial-tone research motivates the question; it does not validate generic LLM sentiment. [Druz, Wagner and Zeckhauser, primary indexed abstract](https://www.hks.harvard.edu/publications/reading-managerial-tone-how-analysts-and-market-respond-conference-calls).
4. **Flow-pressure continuation versus reversal:** investigate whether ownership/flow shocks create persistent demand or temporary displacement. They are opposite trade hypotheses and must not be blended into one bullish score. [Coval and Stafford, primary indexed abstract](https://www.nber.org/papers/w11357).
5. **Session decomposition:** distinguish overnight, opening, midday and closing behaviour; condition on the information arrival time. ETF research motivates this, but Indian stock-level after-cost results are still needed. [Gao, Han, Li and Zhou](https://profiles.wustl.edu/en/publications/market-intraday-momentum/).
6. **Price-impact and sequence models:** measure activity versus response, change points and persistence. Rich order-flow research explains short-horizon price effects; it is not proof of forecastable multi-day institutional buying. [Cont, Kukanov and Stoikov](https://arxiv.org/abs/1011.6402).
7. **Conditional payoff models:** start with transparent baselines; subsequently compare regularized or tree-based models of target-before-invalidation, timeout and net payoff. Estimate the three outcomes explicitly instead of treating every non-winner as an identical loss. Display calibration and sample support, not an LLM's invented probability.

For index events, use the actual official announcement and effective dates, not a guessed calendar or an unconditional inclusion-buy rule. [Nifty equity methodology](https://www.niftyindices.com/Methodology/Method_NIFTY_Equity_Indices.pdf). Factor/style exposure, corporate actions, liquidity and crowding remain part of the economic explanation.

## 7. Give the AI a real research job

The investigator may search the entire eligible universe, request a dossier, compare peers, inspect dated filings, retrieve historical analogues and obtain a Chartforge chart. It can nominate a new candidate outside legacy READY/WATCH lists. Numeric facts and levels come from calculation tools; the model contributes interpretation and comparative judgment.

Each decision must answer:

1. What changed, and when did it become knowable?
2. Why might that cause demand during this particular holding period?
3. Is the evidence confirmed disclosure, a market observation, or an inference?
4. What competing explanation—distribution, hedging, passive flow, low liquidity—fits?
5. What entry condition would make the hypothesis actionable, and what invalidates it?
6. Why this stock over peers and other candidates? What evidence is missing?

An efficient daily process is a lightweight assembler, one comparative reasoner and a bounded countercase review of proposed calls. Use Luna for extraction/coding where appropriate and a stronger reviewer for financial reasoning. Hermes, OpenClaw or another harness is an implementation choice; it must support these tools and the actual publish path.

A short stock thesis should look like: **reason for attention → evidence for persistence → contrary evidence → trigger/expiry → portfolio fit**. Theme reasoning needs named constituents and breadth, not a generic paragraph about the industry. Save the first thesis and revisions so later explanations cannot rewrite a failed forecast.

The agent may propose new experiments. It must not silently rewrite live strategy thresholds after each outcome. Measure the added value of text interpretation, peer research and model selection against deterministic baselines. Historical LLM analysis can also leak remembered outcomes from training; prospective frozen decisions are the main evidence for LLM value.

## 8. One decision record, several views

Retain the existing dashboard and cards. Add a shared record with: security/theme ID, strategy ID/version, as-of and first-detected time, attention rank, state, evidence references, disclosed-versus-inferred labels, reason for change, countercase, trigger, invalidation, exit policy, expected horizon, expiry, capacity, research maturity, model/version and missing inputs.

Keep three independent questions visible:

- **Interesting?** Research attention can be high while no entry exists.
- **Actionable?** A strategy has supplied an executable conditional plan.
- **Suitable for this portfolio?** Capacity, event exposure and mandate permit the allocation.

Stock-card front: why now; what changed; current state; next trigger; principal failure condition. Details: participation trajectory, ownership/deal chronology, event timeline, chart and AI countercase. A theme card should show fresh breadth, leaders, emerging candidates, concentration and the same research thesis. The full theme drawer must receive that content too.

Use one state vocabulary across focus, EP, IPO, stock cards and theme constituents: DISCOVERED, FORMING, ARMED, TRIGGERED, INVALIDATED, EXPIRED. These are proposed display/decision states, not replacements for source classifications. Keep evidence maturity independent: EXPERIMENTAL, HISTORICALLY_STUDIED, FORWARD_OBSERVED, SUPPORTED, CONTRADICTED. A promising experimental observation must remain visible without pretending to be proven.

Pending, failed and stale runs must never render as “no opportunities.” A replay must produce the same evidence version in the dashboard and detail cards. Alert on material state/evidence changes, not every refresh.

## 9. Portfolio mandates: deliberately different risk appetites

Risk appetite and strength of evidence are separate dimensions. An ultra-high-risk opportunity can have a small allocation because its gap loss is large; “balanced” can still include a small asymmetric experiment. Higher leverage or looser stops do not create positive expectancy.

| Mandate | Intended behaviour | Required portfolio treatment |
|---|---|---|
| Balanced | More diversified exposure, stronger evidence, less binary-event concentration | Explicit small or disabled experiment budget; cluster-aware allocation and restrained overnight exposure |
| High risk | Earlier entries and more volatile opportunities; more event and theme exposure | Larger stated experiment budget; planned additions after confirmation; scenario losses alongside stop risk |
| Ultra high risk | Accept early, uncertain catalysts and concentrated asymmetric opportunities | Explicit opportunity and experiment budgets; aggregate event-gap/correlation scenarios; capacity-aware sizes and a declared loss tolerance |

These are mandate designs, not new live account settings. The existing October 31 plan records specific risk values and owner decisions; this task did not independently verify their authorization or alter them.

Use one allocator. Its inputs include actual capital, positions, entry, invalidation, costs, volatility, liquidity, event exposure and mandate. Missing money-math inputs stay missing; they do not receive a guessed capital balance. Size must satisfy stop-risk, gap-scenario, position, correlated-cluster, total portfolio and exit-capacity budgets. Stops do not guarantee a maximum realized loss.

Make planned loss, stressed gap loss and planned capital explicit. A group of stocks sharing one theme, customer or earnings date is not independent diversification. Combine multiple strategy views of the same stock into one actual exposure, while retaining separate research attribution.

The existing plan says profiles change only size, while also changing allowed strategies, liquidity, entries and exits. Choose the honest contract: **mandates change portfolio eligibility and allocation; strategy versions determine entry/exit logic**. Any different exit creates a separately evaluated strategy-policy version.

Avoid fractional Kelly from an unstable confidence bound as the first allocator. A return confidence interval is not automatically an estimate of the full payoff distribution needed for Kelly. Fixed declared risk budgets plus empirical scenario tests are easier to audit. Evidence-supported scaling can come later. Experimental allocations need their own explicit budget rather than a negative Kelly estimate that accidentally produces negative or zero size.

## 10. Data architecture and Dhan

Store raw evidence with event/measurement time, period end, publication time, first-seen time, revision time, source and content hash. Historical decisions may use only the version available then. Use a reproducible as-of feature store and retain dated universe membership, corporate actions and symbol changes.

Dhan's documentation advertises up to five years of intraday OHLCV for active instruments, with a maximum 90-day range per request. Therefore the lack of multi-month intraday data in the previous local study is a collection gap, not proof that the provider cannot supply it. Verify actual entitlement, instrument coverage, adjustment behaviour and missing intervals before relying on it. Active-instrument coverage also requires an explicit survivorship audit. [Dhan historical API](https://dhanhq.co/docs/v2/historical-data/).

Dhan also documents streaming 20- and 200-level depth. Capture a selected candidate set where permitted; depth is a later research enhancement, not a dependency for the first bar-based burst experiment. No historical depth availability or live account connectivity was established in this task. [Dhan depth API](https://dhanhq.co/docs/v2/full-market-depth/).

Start broad daily coverage, reliable filing ingestion and a representative intraday history together. Use event-panel retrieval with matched controls if full-universe history is initially too expensive, and disclose the sampling rule. Do not backfill only the already famous winners. Reuse Chartforge's adapter and cache where verified; do not create a second credential store or candle normalization implementation.

## 11. Research protocol that permits discovery

Exploration is allowed. Its results are labelled exploratory and move to fresh tests; repeatedly examining a holdout does not leave it a holdout.

1. Register a small number of economically different hypotheses, exact entry/exit policies and primary horizons. For short bursts, measure one- and two-session outcomes explicitly. Keep traditional longer continuation as a different horizon.
2. Reconstruct point-in-time events, universes and ownership. Correct actions consistently; retain delisted/renamed or unavailable instruments in coverage accounting.
3. Compare to volume-only, simple breakout, existing presence and relevant event/sector/liquidity/volatility-matched controls on the same dates. Include absolute net returns; lift versus a losing baseline is insufficient.
4. Use sequential date splits, purge overlapping labels at boundaries and group uncertainty by time/event/stock where appropriate. Fit normalizers and models only on the training window. Track all tried variants and account for multiple testing.
5. Model spread, taxes/fees, impact, latency, gaps, circuits, no-fill and partial-fill cases. Do not fill a limit merely because the bar touched it. If stop and target occur within one unresolvable bar, mark the ambiguity or use a conservative rule.
6. Report discovery recall before the move, precision at a fixed attention budget, lead time, false alerts, fill rate, net expectancy, payoff tails, drawdown, concentration, capacity and calibration. Measure favorable excursion without claiming it was a realizable exit.
7. Run frozen prospective decisions with simulated fills. **Forward paper observations count as forward evidence**; do not require funded trades before the system permits its first funded trade. Effective sample size and precision matter more than one universal count per tiny subgroup.
8. Compare deterministic-only and AI-assisted selection under the same candidate coverage and execution policies. Separate the benefit of broader retrieval from the benefit of reasoning.
9. Permit an explicit experimental portfolio sleeve while evidence accumulates. Keep its status, allocation and results distinct. Record success, failure, expiry and missed candidates; never erase an unsuccessful thesis.

Pool sparse related situations cautiously instead of constructing hundreds of tiny regime × pattern × liquidity × footprint cells. Begin with simple models and a few defensible interactions. Thresholds and release criteria must be specified before a validation run; numeric confidence is unavailable until calibration supports it.

The 26→27 October examples are useful coverage regression cases, not training targets whose inclusion proves success. The July–October negative study stays in the comparison set. Unsuccessful hypotheses should be retired or revised with an explicit mechanism, not rescued by searching exits until one looks positive.

## 12. Delivery sequence and acceptance checks

Use the existing engineering plan as the queue and reconcile these changes into it. Start with a complete usable slice, while history collection runs in parallel. Do not make all SMC detectors or all ownership feeds prerequisites for the first event/burst release.

| Stage | Deliverable | Pass/fail test |
|---|---|---|
| A. Canonical research-to-UI path | Full discovery pool, shared decision schema, strategy/version ledger and working stock/theme publication; keep legacy modules | Every candidate has a disposition; one archived decision reproduces across focus/EP/IPO/cards; failure cannot appear as an empty success |
| B. Parallel source and history work | Earnings coverage audit/backfill; intraday event panels and controls; ownership/deal source adapters with release times | Coverage and gaps measured by date/instrument; future filings cannot affect an earlier replay; identity and adjustment fixtures reconcile |
| C. First three strategy experiments | Earnings reaction, one-to-two-session ignition, and pullback/reaccumulation; retain washout as a separate existing comparison | Frozen policies, fillable simulations, explicit one/two-session results and after-cost baselines; no post-hoc winner promotion |
| D. Investigator and live research views | Filing/peer/chart tools, countercases, recruit-outside-READY capability, theme explanations | Source-backed new nomination reaches the actual UI and archive; model unavailability and contradictory evidence visible |
| E. Mandate-aware portfolio simulation | Balanced/high/ultra policies with shared arithmetic, experiment budgets and correlated exposure | Same source inputs reproduce positions and scenario losses; no double allocation to one stock; any proposed risk-setting changes separately visible |
| F. Expansion based on evidence | Ownership-conditioned entries, economic links, mechanical flows, richer microstructure and ML | Each addition improves a declared criterion versus the simpler version on untouched/forward evidence, or remains experimental |

### Amendments to the existing proposal

- Keep its layers, canonical modules, provenance, ledgers and preservation intent.
- Move the end-to-end decision/UI path and intraday collection forward; a large detector catalogue is not the first milestone.
- Add event economics, information novelty, sequence reasoning and an actual tool-using investigator.
- Replace synthetic volume-at-price presented as fact with honest approximations or suitable data.
- Replace blanket context vetoes with explicit strategy-specific hypotheses unless an execution restriction truly prevents a trade. A weak market, pledge change, QIP price or unlock date is not a universal answer.
- Separate passive, hedged and discretionary flows; never infer a named institution from anonymous volume.
- Resolve the “size-only” mandate contradiction and paper-versus-funded evidence ambiguity.
- Keep experimental risk possible; do not use an unstable sizing formula or sparse-cell requirement to make experimentation impossible.

## Review and completion evidence

Reviewed the existing October 31 engineering plan, prior discovery-priority contract, daily-reasoning assessment, negative payoff study, current presence/advisor source and relevant backlog. A Luna subagent mapped existing components; an independent research/review agent checked strategy evidence and challenged the proposal. Parent independently reaggregated the three reported baseline means from the saved CSVs; all matched SUMMARY.json to rounding precision. Official source pages were checked for flow scope, publication delays and Dhan capabilities. Some older graph results omitted current Python modules, so targeted source reads were used.

No new backtest, broker request, live UI validation or deployment was performed. Harvard and NBER pages denied direct retrieval; the cited claims use their indexed primary abstracts and are limited to research motivation. Neither global literature nor this plan establishes profitable Indian implementations or low adoption in India.

Risks: delayed and partial ownership disclosures; incomplete historical intraday/constituent coverage; repeated model/strategy selection; correlated signals; unfillable small-cap moves; event gaps; LLM outcome memory; and attractive retrospective stories with no executable advantage. The proposed design addresses how to investigate these risks while retaining an experimental lane; it does not remove them.
