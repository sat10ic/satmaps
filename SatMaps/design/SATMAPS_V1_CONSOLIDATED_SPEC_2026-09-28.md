# SatMaps V1 — consolidated product, engine, Lab and visual specification

Attribution-ID: attr-satmaps-v1-consolidated-spec-20260928-001
Attribution-ID: attr-satmaps-v1-momentum-lab-theme-amendment-20260928-001
Attribution-ID: attr-satmaps-v1-discovery-ranking-amendment-20260928-001

Status: **canonical execution entry point; not a claim that the work is built or approved.** Scope is the existing V1 market-map dashboard. The V2/RTS/game replacement is out of scope. This document reconciles the 14 files in §12; their detailed formulas, source evidence and Lab hypotheses remain linked as controlled annexes, not competing directions. A later owner decision or measured contradiction supersedes this document only when recorded with date, affected requirement and evidence. Source: [TASKS.md](../TASKS.md), [master §§0–1](SATMAPS_MASTER_SPEC_2026-09-26.md), [discovery brief](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

## 1. Decision in one screen

SatMaps is a **fast, high-risk Indian-market discovery desk**, not an automatic buy list. It must reveal observable moves promptly, explain whether an executable plan exists, and reserve “measured edge” for independently validated net outcomes. These are three different contracts:

| Layer | Can appear before edge validation? | Minimum proof | Never imply |
|---|---|---|---|
| **Observed move**: burst, persistent leader, IPO/EP, theme, later sourced corporate-family co-movement | Yes | Identity, as-of session, decoded OHLCV-derived fields, provenance/denominator | “Ready”, probability, expectancy or buy signal |
| **Conditional plan**: trigger, invalidation, stop, size, constraints | Only when its inputs and plan gates pass | Recomputable levels, named refusal and execution/liquidity caveats | That withholding a plan means no worthwhile mover exists |
| **Measured edge**: net expectancy, confidence interval, promotion gate | **No** while the 2026-09-27 audit is open | Corrected net-R engine, point-in-time replay, independent validation and owner acceptance | That gross or provisional backtests establish alpha |

`config/gates.json` is a statistical edge-table artifact; the UI's `DEFAULT_GATES_CONFIG`/`evaluateStockGates()` are distinct local quality/plan controls. Neither may erase a factual observation merely because the other refuses a plan. Do not silently change risk %, stops, sizing, `safeExecOnly`, or existing `Plans tonight` outputs to implement discovery. Sources: [discovery brief, coding directive §§1–4 and “What the current paths actually do”](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md), [audit §9](ENGINE_CORE_AUDIT_2026-09-27.md).

## 2. Precedence and supersession ledger

| Conflict | Binding resolution | Evidence / status |
|---|---|---|
| V1 dashboard vs V2/game replacement | V1 wins; do not revive RTS/game backlog. “Desk V2” in older files describes an attempted V1 screen reorganisation, not authorization for a replacement game. | [TASKS.md, current owner direction](../TASKS.md); [master §5](SATMAPS_MASTER_SPEC_2026-09-26.md) points to a later Desk rebuild. |
| Master “four screens” and old pulse strip vs current navigation | Treat master §5 as historical information architecture, not a mandate to revert TODAY/Explore/Record. Preserve existing screen roles and protected Cards/Flow; the Newsprint add-on replaces the pulse strip with a stat row. | [master §5](SATMAPS_MASTER_SPEC_2026-09-26.md), [add-on §§5.1–5.16](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md), [correction path Parts B–D](CORRECTION_PATH_DESK_V2_2026-09-27.md). |
| “No new TODAY elements” vs invisible movers | **One explicit exception:** add the compact `Moves worth inspection` strip before `Plans tonight`. All Stockbee/PrimeTrading/TV research still goes into existing surfaces or replaces copy with a stamp; do not create additional TODAY panels. | Older [placement rule 2](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md) and [visual add-on](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md) are narrowed by the newer owner-directed [discovery brief §2](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md). |
| “Validated edge before Desk” vs high-risk discovery | Validation remains mandatory for **edge claims and hard promotion**, not for descriptive observations. Shadow features may be inspectable with explicit labels; advisory/gate promotion still needs the Lab keep rule and owner approval. | [master §§4.6, 7.2, 10](SATMAPS_MASTER_SPEC_2026-09-26.md), [placement rule 1](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md), [discovery brief](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md). |
| Old visual alternatives / partial Luna scaffold vs final chosen look | Newsprint + Electric Blue is the chosen V1 direction; it supersedes the multicolour/Swiss/Paper alternatives and the unbuilt V1-A/B scaffold as aesthetic authority. Owner Checkpoint A for the **rendered preview** is still open; chosen direction ≠ signed implementation. | [add-on §0](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md), [partial handoff](PARTIAL_HANDOFF_V1_20260927.md), [next-LLM handoff §2.5](HANDOFF_NEXT_LLM_2026-09-27.md), [TASKS.md wave 1 entry](../TASKS.md). |
| Numbers-screen “PASS CLOSED” vs later defects | Ledger is historical pass evidence for its preview and session, not global product sign-off. Later correction and live preview audit outrank its closure claim. | [orchestration ledger §§1–4](ORCH_LEDGER_NUMBERS_2026-09-26.md), [correction path Parts A–H](CORRECTION_PATH_DESK_V2_2026-09-27.md). |
| `gates.json` run #9 vs net-R audit | Audit wins: no measured-edge badge or gate promotion on run #9. Historical Lab results that depend on it are provisional/void for decisions until replayed. | [audit §§0, 1, 9](ENGINE_CORE_AUDIT_2026-09-27.md), [next-LLM handoff §2.1](HANDOFF_NEXT_LLM_2026-09-27.md). |
| Older proposed nightly order vs implemented runner | The runner README's actual two-build sequence governs nightly operation; older correction-path sequencing is a proposal. The owner, not an assistant, enables scheduling. | [nightly README §§1, 6–7](RUN_NIGHTLY_README.md), [correction path Part G](CORRECTION_PATH_DESK_V2_2026-09-27.md). |
| WELCORP pasted R:R and persistence analogy | Do not use the pasted 1.21R or claim the pivot was above close. Pasted levels compute 1.078R and entry below close; resolve against exact payload before level diagnosis. `rme250` is an extension rank, not consecutive 200-EMA persistence. | [discovery review, corrections](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md). |
| Handoff/task status vs live tree | Every dated “done/running/stale” statement is a snapshot. Before editing, inspect the live code, decoded artifact, current task ledger and parallel writers. Do not overwrite in-flight work or assert status from a handoff alone. | [next-LLM handoff §§2–3](HANDOFF_NEXT_LLM_2026-09-27.md), [partial handoff](PARTIAL_HANDOFF_V1_20260927.md), [Luna data handoff](LUNA_HANDOFF_DATA_REFRESH_2026-09-27.md). |

## 3. Non-negotiable product and data contracts

1. **Preserve what works.** Theme **Cards** keep fields, sorting, click/drill and algorithm; **Flow** keeps its algorithm and interaction. Their changes are visual only. Breadth's instruments/order are retained unless a separately tested, owner-approved change says otherwise. Existing Focus Zone and `Plans tonight` remain separate from new observation ranking. [Newsprint add-on §§5.5, 5.8–5.10](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md).
2. **One source and one formula per number.** Carry as-of date, session/build identity, source and denominator into payload and UI. Unknown is `null`/“unknown”, never 0 or a fake reassuring reading. Market, theme, stock and plan arithmetic must agree across card, drawer, alert and export. [Master §3 R1–R16](SATMAPS_MASTER_SPEC_2026-09-26.md).
3. **Plan maths stays stable in descriptive and visual waves.** E1/E2/E3, trigger, stop, sizing, target and refusal semantics require their own tests and explicit change approval. Wide stop is a plan/size warning; it is not evidence that a trend or burst did not occur. IPO/SME, circuit, T2T and liquidity constraints must be labelled as execution constraints rather than invisibility rules. [Master §4.2](SATMAPS_MASTER_SPEC_2026-09-26.md), [discovery brief](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).
4. **No fabricated freshness.** A generated artifact must disclose data session, track-record and surveillance/IPO-source ages. Historical previews do not establish today's freshness. The current overnight runner is not automatically scheduled and IPO identity lacks a non-interactive update path. [Nightly README](RUN_NIGHTLY_README.md), [next-LLM handoff §2.3](HANDOFF_NEXT_LLM_2026-09-27.md).
5. **No unsupported data proxies.** Intraday projected RVOL, order-book/footprint and option-implied-move rules need unavailable feeds; do not label EOD proxies as those quantities. A daily 5-bar VWMA is only a proxy, not true intraday VWAP. Earnings event **date** is not analyst-consensus surprise. Re-derive US/USD floors and author weights on NSE data. [Mericourt §§1–3](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md), [corpus §§3–5](CORPUS_PICKS_2026-09-27.md), [placement rules](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md).
6. **Reproducible release.** One integration writer; preview build first; decoded-payload and DOM checks; test the actual session; visual overlap/clip/text/console checks and self-review of screenshots; owner preview before canonical HTML overwrite. Preserve keyboard use, contrast and reduced motion; never animate prices/numbers. [Master §3](SATMAPS_MASTER_SPEC_2026-09-26.md), [correction path Part C](CORRECTION_PATH_DESK_V2_2026-09-27.md), [visual add-on §§4, 7](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md).

## 4. Discovery implementation — first product slice

**Step D0, exact-build receipt.** Decode the latest artifact's `DATA.rows`, `DATA.themes` and Focus Zone; record source session/hash and field presence for Sugar and WELCORP. Trace raw row → setup → quality gate → `planFor()` → current bucket/screen. Recalculate WELCORP risk `2784.8−2240.2=544.6`, reward `3371.69−2784.8=586.89`, R:R `586.89/544.6=1.07765`; compare only with matching source version. If packing omitted required fields, fix packing before UI. Row-level `grpBurst` is not prerequisite for a **theme-level** burst. [Discovery brief §1 and corrections](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

**Step D1, one compact TODAY strip.** Render `Moves worth inspection` before `Plans tonight`, using `allActiveRows()` and `DATA.themes`, independent of setup count, Ready tab, Focus Zone membership, `paBucketOf()` and `evaluateStockGates()`. Lane A: themes with `burstState='BURST'`; use burst share `burstN/burstNMembers`, `thrustN`, name as the **candidate pre-sort**, not the final quality ranking; show total and eligible/liquid denominators, as-of date, `observed · not validated`, and member drill. Lane B: rows with valid `c63` and advancing `wStageTxt`; use `c63`, `wStageSinceSess`, RS percentile as the **candidate pre-sort**, not the final quality ranking; show c63/c126 if available, Stage-2 duration, RS, extension/high distance. A zero-setup row may qualify. Apply D1c's two-axis priority and display budget before rendering. Deduplicate names but preserve both reason badges; cap only the initial viewport, provide a full list/search. Clicking uses the existing stock drawer. Compute `planFor(row)` **after** selection solely to label plan state and exact withholding reason. [Discovery brief §2](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

**D1a, momentum is a primary lens, not a side-column.** The persistent-leader lane must answer three separate questions without collapsing them into an opaque score:

| Question | Initial observable read | Decision use / guardrail |
|---|---|---|
| **How far?** Absolute returns `c7`, `c21`, `c63`, `c126` when present, next to `rs20Pctile`/`rs63Pctile` and the matching Nifty-relative return. | This is what exposes a WELCORP-like large, sustained absolute run that RS-only ranking or a fresh-setup-only intake can miss. Do not relabel absolute return as RS. Missing equal-window benchmark = unavailable, not 0. |
| **How persistent?** `wStageTxt`, `wStageSinceSess`, `maAlign`, `ma150SlopePct`; later, a separately named *actual* fraction of the last 20 closes above the 21-DMA, only after it is computed from point-in-time bars. | Distinguish one spike from an established Stage-2 advance. `rme250` is an extension rank, **not** consecutive bars above the 200-EMA. A stage clock is context, not a forecast. |
| **How timely/fragile?** Current distance from high, 10/21-DMA and any frozen pivot in ADR/ATR units; near-term `c7` versus `c21`; contraction/volume evidence when its field exists. | Entry inspection asks whether a pullback/flag/coil or fresh break offers a bounded failure level **now**, not whether the name rose a lot. Held-position review watches loss of short-term momentum, relative strength or key averages against the position's existing stop/exit policy. A metric change alone must not issue a buy/sell or rewrite a stop. |

Render a compact multi-clock strip or slope/sparkline in the stock drawer, with the TODAY row showing only the strongest two reasons and a timing state (`approaching level`, `extended`, `trend weakening`, or `unknown` only when its deterministic rule and inputs exist). Keep observed momentum, proposed entry and held-position exit review visually separate. The original [discovery review](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md) already requires absolute `c63/c126` and Stage-2 duration; this paragraph makes their entry/exit use explicit. [Master Lab rows 29, 68–69, 75 and 81](SATMAPS_MASTER_SPEC_2026-09-26.md) supply testable timing/extension hypotheses, not live thresholds.

**D1b, Lab observations may be visible while the Lab validates them.** “Lab → Desk only after positive edge” is narrowed for *advisory/gate authority*, not for a factual, reproducible observation. A Lab field can appear as a `shadow · not validated` evidence facet in the expanded Moves list, stock drawer, or theme drawer if: its input is current and point-in-time; the decoded payload and chart replay agree; its formula/name/coverage are shown; unavailable data remain `unknown`; and the feature makes no expectancy, `Ready`, sizing or exit-order claim. Candidate facets include Burst Power (row 33), volume dry-up (34), coil/tightness (36/64–65), TI65 and 4% burst (38/63), CumSUV accumulation cycle (59), ATR extension (68), trend×tightness state (69), event-age/drift where the dated feed exists (70–72), and 21-DMA structure (75). This is an **eligibility list, not a claim those fields are presently packed or validated**. Run D0's decoded-payload check per facet before exposure. Do not import uncalibrated author thresholds as green/red decisions. [Master §7.2](SATMAPS_MASTER_SPEC_2026-09-26.md), [placement table/rule 1](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md), [Mericourt §§2–3](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md).

Shadow facets may **explain or filter** the full discovery list but do not independently launch a stock into the compact top strip or boost its rank until there is an observable move and a tested ranking rule. This prevents the original daily setup flood from reappearing under a new name. For the Lab, separately test (i) earlier detection/coverage of nominated movers, (ii) false-positive load, (iii) subsequent 5/10/20-session returns and adverse excursion, and (iv) net-R of any proposed entry or exit policy versus the existing family. Descriptive visibility can pass (i)–(ii) while predictive promotion fails (iii)–(iv). [Discovery brief acceptance](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md), [master §7.1](SATMAPS_MASTER_SPEC_2026-09-26.md).

**D1c, quality-ranked inspection without pretending to have a validated alpha score.** An open intake and a short, selective top strip are compatible. Keep two independent axes visible instead of one opaque 0–100 “confidence” number:

| Axis | Observable components | Use |
|---|---|---|
| **Move quality** | Persistent-stock lane: (1) positive `c21` **and** `c63`, with `c126` as extra context, (2) `rs63Pctile` above the same-session universe median, and (3) advancing `wStageTxt` with a known positive `wStageSinceSess`; MA alignment/slope are displayed confirmation, not substitutes for missing history. Group-burst lane: (1) valid `burstState='BURST'` plus `burstN/burstNMembers`, (2) positive member-median return in the named window rather than only one outlier, and (3) positive `thrustN` with stated eligible/turnover coverage. A future fresh-IPO facet uses listing-age-matched return, participation/turnover and hold-or-contraction evidence; it must **not** require unavailable 63-day history. | Top-strip priority needs evidence from **at least two distinct dimensions**, not one high daily return or one shadow detector. This two-of-three rule is a provisional *display filter*, not a measured edge or trade gate. Missing data are `unknown`, never counted as passing; show one-dimension names in the full list. Do not force a weak lane to fill a slot. |
| **Timing / actionability context** | Distance to a frozen pivot or 10/21-DMA in the stock's own ADR/ATR units, contraction or constructive pullback evidence, recent acceleration/deceleration, and the existing execution/plan warnings. | Put a strong move with a nearby, explainable timing level ahead of an equally strong but stretched move. Keep `strong move · extended` visible in a waiting bucket; do not discard it. Plan refusal, liquidity, circuit and T2T are explicit overlays, **not** proof that the move lacks quality. No stop or sizing default changes. |

**Deterministic first release, provisional until replay:** (1) exclude only stale, mismatched-identity or uncomputable observations from the **top strip** and record why; retain inspectable rows in the full list; (2) count the three named move-evidence dimensions within each lane and show the evidence, **not** a 0–100 grade; (3) put three-dimension observations ahead of two-dimension observations; within a tier use the lane's candidate pre-sort, with stable symbol/name as final tie-break; (4) show **at most five** initial rows, with no more than two from one theme or reviewed corporate family, while leaving the full list one click away. Five is a *provisional attention budget* informed by the [corpus focus-list discipline](CORPUS_PICKS_2026-09-27.md), not a statistically calibrated trading threshold. Preserve a qualifying group-burst and persistent-leader route when each exists, but never force a weak name into a slot. Use the same one-strip surface for a later age-matched IPO facet—no additional TODAY panel. Print `why ranked here`, as-of session, and `new / moved up / moved down` from the previous published session; do not delay a fresh burst merely to smooth rank churn. **Until an ADR-distance/timing rule is frozen and replayed, display timing as `unknown` or a raw distance; do not manufacture `timely` or `strong, wait` buckets.** After that separate test passes, visually split `Strong + timely`, `Strong, wait for timing`, and `Emerging / needs confirmation` without treating any bucket as a trade instruction. [Discovery brief, product boundary](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md), [master Lab rows 29, 33, 36, 53, 68–69, 75, 81](SATMAPS_MASTER_SPEC_2026-09-26.md).

**Ranking proof before promotion:** freeze the candidate cohort, ordering and display budget for an as-of replay. Compare against the existing RS/rVol/theme-state `getRankScore()` and against a simple absolute-return sort. Primary checks: `top-five coverage of owner-nominated investigation cases` and `sessions from first observable qualification to first top-five appearance`; guardrails: `owner-reviewed irrelevant names per five shown`, repeated-theme concentration and day-to-day rank churn. Report separately by group burst, persistent stock and fresh IPO; exclude hindsight labels from the eligibility calculation. Then test subsequent returns, adverse excursion and any entry/exit net-R **in the corrected Lab engine** before claiming that the ordering predicts opportunity or deserves fixed weights. If the replay does not improve useful coverage without unacceptable noise, keep the facets searchable but do not promote the new top-strip ranking. Exact percentile cutoffs, weights and “timely” ADR distances are **not yet calibrated**; log their candidate values and choose them only on discovery data, then validate out of sample. [Discovery brief, acceptance test](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md), [engine audit §9](ENGINE_CORE_AUDIT_2026-09-27.md), [master §7.1](SATMAPS_MASTER_SPEC_2026-09-26.md).

**Step D2, auditability.** Emit a receipt per shown or investigated omitted name with `source_session`, `symbol`, `lane`, `observed_fields`, `move_quality_dimensions`, `timing_state`, `rank`, `visible_position`, `plan_state`, `gate_reasons`; distinguish `not in discovery` from `one dimension only`, `outside top-five budget` and `plan withheld`. Unknown fields stay unknown. Replay the four user-supplied sugar charts and user-nominated Welspuns as *investigation cases*, never as winning-trade labels. Measure mover→visible recall, visible→plan availability, false-positive load and time-to-first-appearance separately. [Discovery brief §§3 and acceptance](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md), D1c above.

**Step D3, only after D1–D2 pass:** point-in-time symbol→corporate-family map with source, effective dates and review status. No ticker/brand-string guess. Then a third co-movement lane can show Welspun-linked listed entities across sub-industries using the same receipt schema. If source history is unavailable, leave this lane blocked without blocking the other two. [Discovery brief §4](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

**Pass/fail:** Sugar's negative group RS and `burstValidated:false` do not hide a genuine BURST; WELCORP can appear without setup or acceptable plan; a circuit/T2T mover remains inspectable but is not marked executable; existing Cards, Flow, Focus Zone and plans are unchanged; no expectancy/win-rate label is inferred from BURST. [Discovery brief release check](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

## 5. Engine and measured-edge release gate

The [2026-09-27 audit](ENGINE_CORE_AUDIT_2026-09-27.md) calls the current statistical basis **NOT SAFE for a measured-edge stamp**, not “unsafe to display a factual mover.” It found run #9's gross `r_geo_floored` admission in `gates.json` versus run #7's net-R basis, unstable discovery/validation eras, E2 close-fill execution uncertainty, unadjusted corporate actions, locked-circuit exits, BZ inclusion, reused validation and missing multiplicity control. Audit figures (172 gross KEEPs versus 74 net KEEPs; 45/74 net KEEPs with non-positive discovery means) are *audit findings*, not independently rerun by this consolidation. [Audit §§0–9](ENGINE_CORE_AUDIT_2026-09-27.md).

Execute **in audit §9 order**: (E1) rebuild edge cells on `net_r_floored`, retain gross only diagnostically; (E2) validation-split month-block 2× cost ladder on net R; (E3) discovery-positive and both validation sub-era-positive consistency plus BH q=0.10, with correlated policy variants collapsed; (E4) exact next-open E2b alongside close-fill E2, no E2 promotion until owner resolves actual closing-price execution; (E5) corporate-action adjustment or explicitly documented quarantine, not unadjusted prices; (E6) locked-circuit fill rule and BZ exclusion; (E7) freeze config, one untouched validation pass, leakage-shift and replay checks; (E8) only then version/stamp `gates.json` and request owner gate approval. Do not silently promote a family, risk multiplier or badge during this sequence. [Audit §9](ENGINE_CORE_AUDIT_2026-09-27.md), [master §§4.5–4.7, 10](SATMAPS_MASTER_SPEC_2026-09-26.md).

Research outputs made before E1–E7 must be labelled `PROVISIONAL / VOID FOR DECISIONS`, not quietly deleted or reported as positive edge. Resolve the E2 post-close broker question and corporate-action-source choice with the owner; do not manufacture either answer. Audit remaining approximation risks (next-open re-walk, CA proxy, seed-sensitive CI) before claiming SAFE. [Next-LLM handoff D1–D2](HANDOFF_NEXT_LLM_2026-09-27.md), [audit Risks](ENGINE_CORE_AUDIT_2026-09-27.md).

## 6. Visual system and screen placement

**Visual authority:** Newsprint + Electric Blue add-on, backed by the base Signal Brutalism handoff and its reference PNG/styleguide pack. Light paper canvas and dark ink, electric-blue interactive emphasis, squared geometry, thick black separators and restrained hard shadows; dark “Night Edition” is an option, not the default. Use its primitive→semantic→component tokens, embedded Space Grotesk for headings and IBM Plex Mono for numeric data. Do not introduce a second palette or WebGL merely for spectacle. [Add-on §§0–3, 5.16](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md), [§6.1 visual reference pack](#61-visual-reference-pack-added-2026-09-28-by-the-orchestrator-supersedes-next-llm-handoff-5).

Motion has purpose and visible response: stepped 120–180ms hover/press, navigation wipe, FLIP re-rank with final numbers present on frame one, Map selection response. Reduced-motion mode is instantaneous; no blinking/looping price indicators or animated numbers. Test rapid interaction, screenshots and contrast. [Add-on §4](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md).

| Surface | Placement / preservation rule |
|---|---|
| Masthead/stat row/TODAY | Adopt add-on §§5.1–5.4 and 5.6–5.7. Insert **only** §4's discovery strip before plans; keep the strip compact and visually data-led, with detail in drawer/full list. |
| Theme Cards / Flow | **Protected structure and algorithm**; restyle only per add-on §§5.5 and 5.8. Use exact source/DOM parity checks. |
| Breadth | Preserve the instruments and sequence; restyle dials/timeline/lamps rather than fabricate readings. Recheck the historical B1 partial and grey lamp/swatch defects. [Ledger §3](ORCH_LEDGER_NUMBERS_2026-09-26.md). |
| Setups / New listings / IPO | Convert prose to legible visual hierarchy and mini-charts while retaining actual decision states and SME/Mainboard separation; no new “Ready” semantics. [Add-on §5.10](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md). |
| Stock drawer / chart workspace | Keep computed levels, refusal, risk and provenance distinct; no decorative target line when target unavailable. Apply add-on §§5.11–5.12 and audit collision/clip behavior. |
| Record, RRG, Matrix, Themes, Health, Settings | Apply add-on §§5.13–5.15; remove visible developer strings, duplicate copy, empty scaffolds and dead controls per correction path. |
| Theme/industry/sub-industry drawer | **Owner-approved §5.17 analytic pop-up**, not merely a future idea. Card **header flag** click or focused-card Enter opens the right-side theme drawer; chip click continues to open the stock drawer. Esc closes; member click opens stock drawer with a back-to-theme link. Reuse the card's exact membership key, not a parallel taxonomy. No new card scoring or TODAY panel. [Add-on §5.17](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md). |

The theme drawer's required analytic sections are: strength versus Nifty across the card-selected window and 1D/5D/20D/63D; RS20/RS63 rank and rank history **only if available**; parent-sector RRG; participation (advancers/decliners, above 20/50/200-DMA with eligible denominators, return-spread dots); turnover/rVol and delivery **only if present**; breakout/pullback/EP/IPO setup counts; top five RS leaders and bottom three laggards; state age; and the shadow Burst Power/coil/PIN checklist facets with per-item `shadow · not validated` labels. `LOW_SAMPLE` or fewer than five names gets a warning and `n/a` participation instead of percentages; 200-DMA/high roll-ups print the eligible-member denominator. Recompute three themes by hand (large, low-sample, young-IPO-heavy), verify counts equal their cards, and test theme→stock→back navigation, keyboard focus/Esc, light/dark screenshots and console. This is **specified and owner-approved in the handoff**, but not asserted implemented or preview-signed here. [Add-on §5.17, data/wireframe/pass checks](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md).

Visual acceptance is on a **preview artifact** at laptop width: screenshots of TODAY, Cards/Flow, Breadth, stock and theme drawer, Setups/New listings, Record and remaining Explore/Settings; DOM/interaction and visual audits; no overlaps/clip/empty blocks or developer copy; Cards/Flow parity; owner Checkpoint A quotation before canonical rebuild. The latest task ledger records a wave-1 preview and tests, but not that owner sign-off or a canonical release. [Add-on §7](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md), [correction path Parts B–C](CORRECTION_PATH_DESK_V2_2026-09-27.md), [TASKS.md](../TASKS.md).

> **Implementation guide (2026-09-30):** `design/IMPLEMENTATION_GUIDE_VISUAL_V1_2026-09-30.md` turns §6 into 15 ordered, verifiable steps, plus specs for the screens not yet rendered (identifiers, Lab, post-correction leaders, Momentum 100, seasonality, swing data, graphic decision ticket). Rendering was paused by the owner on 2026-09-30.

### 6.1 Visual reference pack (added 2026-09-28 by the orchestrator; supersedes next-LLM handoff §5)

The implementer builds **to these pictures**, element for element. The add-on is the text; the pack is the picture. Status is a snapshot; check file dates.

| File | Content | Status (2026-09-28 03:20 IST) |
|---|---|---|
| `design/previews/brutalist_previews.html` block B + `brutal_B_light.png` / `brutal_B_dark.png` | The owner-chosen look (the original preview) | Final reference for character |
| `design/previews/newsprint_screens.html` + `newsprint_screens.css` + `design/previews/screens/NN_*.png` | 17 full-screen targets at 1600×1000: 01 TODAY · 02 hover + chip tooltip · 03 stock drawer · 04 theme drawer (§5.17) · 05 Map · 06 Flow · 07 Breadth · 08 Setups + Lab setups tab · 09 Record (stale banner) · 10 RRG · 11 Matrix/Themes · 12 Health · 13 Settings · 14 Ctrl-K · 15 Night TODAY · 16 Night drawer · 17 mobile 390×844 | All 17 PNGs rendered. Reviewed 01/03: the look matches the add-on. **Value fixes in progress:** COFORGE must read 20 sh · risk ₹906 (mockup showed 44 sh / ₹1,993); DIVGIITTS withheld reason = bottom 28% of range (mockup showed 3%). **Missing: the §4 D1 `Moves worth inspection` strip** (the mockups predate the discovery brief): artboard 01b being added |
| `design/previews/newsprint.css` + `newsprint_styleguide.html` + `design/previews/styleguide/NN_*.png` | Component library: tokens, every button/input/stamp/chip/card/rail/table/tooltip/banner/drawer state (incl. forced hover/active/focus/disabled), chart grammar, motion filmstrips, Night Edition | Sections 01–18 rendered 03:19 (19 PNGs). The owner judged motion (§17) too basic. §19 "Visualization components" is in progress |
| `design/previews/newsprint_screens_extra.html` + `screens/07b_*, 07c_*, 04b_*, 08b_*, 10b_*` + motion stills | Remaining visuals: every Breadth instrument (heartbeat, gauge, A/D river, ridgelines, NH−NL, lamps, both dials, McClellan, regime ribbon) + bullets/waffles; full theme drawer (bump chart, waffles, dot strip, slope, seasonality ring); Setups mini-candles; RRG multiples | In progress. **Owner-approved design dummy data**: every dummy panel is stamped "DESIGN DUMMY DATA — not real values". An implementer must wire real payload fields, never copy dummy numbers |
| `design/previews/newsprint_effects.html` + `effects_data.json` + `design/previews/effects/E01–E12_*.webm` + stills | **Live advanced-effects gallery** on real data (§6.2 "Effects layer") | In progress 2026-09-28 |

Rules for using the pack:
1. **Mockup numbers are illustrative.** Where a mockup value differs from the decoded payload / `planFor()`, the product wins and the mockup is a defect.
2. Map `.sm-*` classes onto existing product selectors; never rename DOM ids that audits/tests use (`#today`, `data-el` T0–T4/P*/M*/R1, `#btn-mode-*`, drawer ids).
3. Protected Cards/Flow: the mockups show the target skin only; structure and algorithm parity rules in §3.1 still govern.
4. Space Grotesk woff2 files are in `ui/fonts/` (owner-approved) but not yet wired into `_build_fonts_style_block()`. Double the braces: the block is spliced before `.format()`.

### 6.2 Advanced visualization contract (owner, binding, 2026-09-28)

Owner, verbatim: "the flow screen is missing the 'advanced' visualizations of the previous tool.. i have kept asking everyday for advanced level animations/effects/visualizations for different analytics, than just listing 'numbers and percentages' you keep ignoring that".

**Rules:**
1. **No regression.** Every advanced visual the tool already has is kept and re-skinned, never replaced by a simpler drawing, list or table. A mockup or implementation that drops any element below fails G5.
2. **Every analytic gets a visual form.** A number may appear as a label *on* a visual, never as the only rendering of an analytic. If a screen section is only numbers and percentages, it is unfinished.
3. **Every visual gets purposeful motion + interaction.** At minimum: entrance, hover response with a tooltip, selection/drill, and a transition when the data window changes. Positions and shapes animate; numbers snap (the honesty rule); reduced motion is instant.
4. **Newsprint skin applies to visuals too.** Canvas/SVG uses the §2 tokens and ramps: ink axes, paper ground, up/down ramp, blue for selection. The look must not be flattened into grey.
5. **Mockups/previews of Flow, Map, Breadth and RRG must be derived from the real renderer** (a screenshot of the actual build, re-skinned), not hand-drawn approximations.

**Inventory of existing advanced visuals (must survive, re-skinned):**

| Surface | Existing visual + interaction (keep all) |
|---|---|
| Flow | Beeswarm per sector with **violin density shapes**; dot radius by turnover (sqrt); diverging colour by return; 2–98 pct clamp with edge stacks; per-sector footers (▲/▼ breadth %, median); **brush the return axis** → filter; lens selector (day return / …); **Play** (window animation with comet trails, 12-position trail); shortlist ring; hover glow + neighbour push + mini-card tooltip; null tray |
| Map (heatmap) | Treemap sized by turnover, 7-stop per-window palette; sector zoom + breadcrumb + Esc; hover lift + tooltip with all-window bar strip; window-change colour wave |
| Breadth | Heartbeat with regime bands; 180° net-breadth gauge; A/D river; participation ridgelines; NH−NL diverging bars + net line; thrust lamps; Stockbee ratio dial; XP dial with bands; McClellan oscillator; dated regime timeline; drag-scrub + pin date |
| RRG | Quadrant plane with sector tails (trails), heading; multiples toggle |
| Theme cards | Chip grid with return underbars, 7-session heat strip, breadth bar, FLIP re-rank on window change |
| Stock drawer | TradingView candle chart + EMAs/AVWAP, trigger/stop/target lines, base-start label, price ruler |
| Masthead stat row | >50DMA sparkline draw-in |

**Required new visuals (each replaces a bare-number presentation):**

| Analytic | Visual | Motion / interaction |
|---|---|---|
| MBI six health columns | **Bullet charts** (value vs threshold band) instead of plain blocks; 20-day **calendar heat strip** for day colour | Fill left→right stepped on load; hover shows value + rule |
| Participation (% above 20/50/200 DMA) | **Waffle 10×10** per MA, or a stacked horizon strip | Cells fill in stagger; hover a cell shows its members' count |
| Regime | Regime **timeline ribbon** with flip markers + "since" stamp | Scrub → the whole screen re-reads that date (existing scrub) |
| Moves worth inspection (§4 D1) | Each row: **multi-clock momentum glyph** (c7/c21/c63/c126 as 4 radial or bar ticks) + 20-day spark with the frozen-pivot line; group-burst rows get a **burst-share bar** + member dot strip | Rows enter stepped; a new/moved-up/down arrow slides; hover opens a mini-chart |
| Theme ranking over windows | **Rank bump chart** (themes' rank across 1D/5D/1M/3M) in Explore → Themes and in the theme drawer | Hover a line highlights the theme everywhere (cross-highlight) |
| Theme drawer (§5.17) | Small multiples: relative-strength strip 1D–63D; **member-return dot strip** (dispersion); participation waffle; setup-family stacked bar; leaders/laggards **slope chart**; RRG tail of the parent sector; seasonality month heat-ring (row 83, shadow) | Opens with a wipe; sections stagger; a member dot → stock drawer |
| Stock drawer momentum | **Multi-clock strip** (D1a) + 21-DMA structure band on the chart + ATR-extension gauge (shadow) | Band draws in; gauge needle steps |
| Setups / New listings | Rows with **mini-candles** (existing R2b painter) + level markers; family as a glyph | Row hover expands the mini-chart |
| Record | **Outcome beeswarm** (each past call as a dot by R), calendar rail of days, per-family small multiples; no equity curve until an edge exists | Day click → the beeswarm re-sorts (FLIP) |
| Health (feeds) | Feed **freshness timeline** (bars ending at each feed's as-of date vs the build session) | Stale segments hatched |

**Effects layer (owner, 2026-09-28: "I still don't see … an attempt at advanced effects").** The add-on's "stepped 120–180ms, no springs" rule governs **UI chrome only** (buttons, tabs, stamps, card lift/press). **Data visualizations are exempt** and must use rich, physics-based and choreographed motion:
- force-directed beeswarm re-sorting on window change (d3-force);
- violin/area shape morphing;
- treemap zoom interpolation and a window-change colour wave;
- Play mode with comet trails (Flow, RRG);
- line draw-in with a leading dot;
- staggered fills (waffles, bullets, calendar);
- GSAP-Flip card re-rank and chip→drawer shared-element morph;
- a newsprint ticker-tape masthead;
- halftone print texture on area fills (the brutalist signature effect);
- a cross-highlight focus+context bus.

Still binding:
- numbers snap and never count up;
- `prefers-reduced-motion` is instant;
- effects pause offscreen and on hidden tabs;
- 60fps target measured at full scale (~2,500 dots/tiles).

**Reference:** `design/previews/newsprint_effects.html` (live, with real 25-Sep data) + `design/previews/effects/E01…E12_*.webm` recordings and stills. Built 2026-09-28; check the file dates.

**Library decision (pending owner approval for the product):**
- Candidates from `bradtraversy/design-resources-for-developers`:
  - **GSAP 3 + Flip** (free incl. plugins; ~70–90 KB) for choreography;
  - **d3 v7 modules** (force, shape, scale, interpolate, transition; ~60–120 KB as modules; d3-hierarchy is already vendored) for layouts.
  - Anime.js / Motion One are lighter alternatives if GSAP is declined.
  - ECharts/ApexCharts were rejected: heavy, and they would impose a second visual grammar.
- The preview loads them from jsDelivr. The product must **inline** them (offline single-file rule) and record the byte delta. Adoption needs the owner's OK.

**Stock chip redesign (owner, 2026-09-28).** Owner, verbatim: "not sure what those green bars at the bottom of the stock chips at different lengths, are meant to cover.. i'd say they should have a 5 bar separation for 5 days of movement colour... to show persistence..there should be a smal identifier for recent earnings and listings (IPO stocks)..rather than being clunky".
- **Remove** the single magnitude underbar (`--ret-mag`); it encoded |return|/span, which read as noise.
- **Replace it with a 5-segment persistence strip:** 5 equal cells with 2px gaps along the chip bottom, one per session (oldest left → today right). Each cell is coloured by that session's close-to-close return: the up/down ramp, intensity by magnitude bucket, neutral paper for |r| < 0.25%, hatched for a missing session. It reads as "5 of 5 green = persistent". Tooltip on hover: the 5 dates + % each. Source: the per-stock candle store (`getStockCandles`, last 6 closes). It must work before the candles decode: a skeleton strip, then filled on the existing candle-ready repaint.
- **Small identifiers** (text glyphs, 11px mono, top-right of the chip, max 2; no boxes, no clunky tags):
  - `E` in blue = results/earnings within the last N sessions (N = 10, provisional; source = the existing catalyst/results field; if absent → no glyph, never guessed);
  - `IPO` in blue = listed within 60 sessions (ipoIdentity / `ageSessions`);
  - the setup ■ marker stays;
  - the "thin" liquidity tag becomes a small `·` dot with a tooltip "thin liquidity (ADTV < floor)".
- Applies to theme-card chips (TODAY, Explore), the style guide §08 and the screen mockups. Cards/Flow structure protection still holds: this changes the chip skin/encoding, not the data or sorting.

**Chart weight + risk bar (owner, 2026-09-28):** "can we have 'thick' bar charts rather than line charts all over the cards? some font overlap happening here...and any better and easy way to visualize the bottom bar?"
- **Thick bars over thin lines, everywhere in cards and rails:**
  - plan-card mini chart, Moves-strip sparks, drawer day-spark, stat-row >50DMA spark: **thick day-columns** (bar width ≥ 60% of the slot, 2px gaps), coloured up/down by day, height by return or close;
  - trigger/stop as **shaded horizontal bands** (blue 12% / red 12%) with a 2px edge, never thin dashed lines;
  - thin lines are allowed only in full-size charts (drawer candle chart, Breadth instruments, RRG).
- **Risk/reward bar** (replaces the floating-tick price ruler in the drawer + plan card):
  - one thick (18–22px) horizontal bar from stop to target;
  - **red segment** stop→entry, labelled **inside** `−₹<risk> · 1R`;
  - **green segment** entry→target, labelled inside `+₹<reward> · <x.x>R`;
  - a ▼ marker above for the last close with its price;
  - entry = a 2px ink divider;
  - no target → the green segment is replaced by hatched paper + "no target";
  - labels never float outside the bar; if a segment is too narrow, its label goes below with a leader;
  - values from `planFor()` / `computeLevels()` only.
- **Decision ticket EXIT cell** shows the exit *rule* text (e.g. "⅓ at +1R · trail 10-day"), not a price. Mockup WHY bullets must come from the payload's why lines, never invented.

**G5 pass check additions:** (a) an inventory checklist — every row of both tables present in the build, with a screenshot per item; (b) for Flow/Map/Breadth/RRG, a side-by-side against the pre-wave render showing no dropped element; (c) a 10-second screen recording of the motions; (d) zero text-invisibility defects in Night Edition (every text/background pair ≥ 4.5:1, measured).

### 6.3 Identifier glyph system — IPO / EP / results (owner request, 2026-09-28)

Small, typographic and consistent across every surface; never a boxed tag on a chip. Source fields: `row.ipo`, `ipoIdentityState`, `listed`/`ageSessions`, the SME/mainboard series, `row.epEvent` (`filingSession`, `quality`, `sessionsSince`), the EP family on `setups`/`planFamily`. **Unknown → no glyph.** Never infer.

| Glyph | Meaning | Rule | Variants |
|---|---|---|---|
| `IPO` (blue, 11px mono caps) | Listed recently | ≤ 60 sessions since listing | `IPO·12` = the session count when space allows (drawer/rows); `SME` suffix in outline style for SME board (`IPO SME`); unverified identity = the same glyph in ink-muted + tooltip "flag only, not in identity file" |
| `E` (blue, 11px mono) | Results filed recently | filing ≤ 10 sessions ago | `E·3` in rows/drawer; tooltip: filing date, feed quality, stale-feed note |
| `EP` (ink on blue fill, 11px, 2px padding: the only filled glyph) | Episodic-pivot setup present | `EP` in setups/planFamily | `EP·E` when an EP coincides with results ≤ 10 sessions (earnings EP); tooltip = gap %, volume multiple |
| `■` (blue) | Any other setup | setups.length > 0 and not EP | — |
| `·` (ink-muted dot) | Thin liquidity | ADTV < floor | tooltip with ADTV |

- **Placement:** chip top-right (max 2, priority EP > IPO > E > ■); table rows get a dedicated narrow "ID" column; the drawer header shows all glyphs with counts; the Moves strip row shows them after the name.
- **Legend:** a single `?` popover in the Cards toolbar explains all glyphs (it replaces the old inline legend row).
- **Renders:** style guide §20 `design/previews/newsprint_styleguide.html` → `styleguide/20_identifiers.png`; CSS block `/* 20 identifiers */` in `newsprint.css`.

### 6.4 Lab screen design (Explore → Lab; owner request: "design how the lab would look … it will be a blind spot for a coding llm")

**Purpose:** show what is being tested, what passed or failed and why. Never imply edge before §5 closes.
- **Banner** (while the engine audit is open, full width, down-outlined): `ENGINE NOT SAFE · all Lab results PROVISIONAL / VOID FOR DECISIONS · see audit`.
- **Layout:** left = the queue board; right = the selected row's result panel; top = the promotion ladder.

| Element | Visual | Data |
|---|---|---|
| Promotion ladder | 4 columns shadow → advisory → gate → retired as a funnel with counts; drag is disabled (the owner promotes outside the UI) | `design/lab/queue.json` status |
| Queue board | 82 rows as compact cards grouped by type (policy / overlay / cell / feature / detector / regime / study / process), each with the row #, idea (1 line), status stamp (QUEUED / RUNNING / KEEP / REJECT / INSUFFICIENT / BLOCKED), blocker glyph (🔒 engine audit / owner decision / data), annex link | queue.json + ledger.jsonl |
| Row result panel | **Forest plot**: validation mean net R with 90% CI per bucket/policy, zero line, BH/Holm survivors marked; **era bars**: discovery vs validation 2020–22 vs 2023–26 mean R per bucket (sign consistency visible); **n bars**; verdict stamp raw vs BH | `design/lab/results/row_NN.*` + ledger |
| Policy compare (policy rows) | Small-multiple **R-distribution violins** per exit policy + a hit-rate/avg-win/avg-loss dot matrix | harness output |
| Overlay compare (overlay rows) | **Equity curves in R** (baseline vs overlay) with a drawdown underwater chart below; skipped-trade ticks | overlays `equity_metrics` |
| Cell heatmap (the edge table) | family × regime × style grid, cell colour = validation mean R (diverging), a border when ciLo > 0, a hatch when n < 250, a dot when discovery sign agrees | rebuilt net-R edge table |
| Shadow feature gallery | One tile per shadow feature (Burst Power, TI65, reliability, ATR-extension, 21-DMA state, Ants, CumSUV…): coverage % of the universe, distribution histogram, today's top 5 names, `shadow · not validated` | builder fields |
| Ledger timeline | Runs as dots on a time axis (config hash, verdict colour); click → that run's panel | ledger.jsonl |
| Lab setups (existing Explore → Setups tab) | Shadow detector hits table with mini-candles + the identifier glyphs (§6.3) | detectors |

- **Interactions:** click a queue card → the result panel wipes in; hover a forest-plot row → the matching heatmap cell highlights; the era toggle animates the bars.
- **Empty/blocked states** explain the blocker and the next step, e.g. "Blocked: needs owner decision D2 (corporate-actions source)".
- **Artboards:** `design/previews/newsprint_lab.html` (standalone) and appended to `design/previews/newsprint_screens.html` as artboards 18a–18g → `design/previews/screens/18*_*.png`. Panels without a real run are stamped ILLUSTRATIVE.

## 7. Nightly data contract

Use `run_nightly.ps1` as documented in [RUN_NIGHTLY_README.md](RUN_NIGHTLY_README.md): fetch bhavcopy, fetch surveillance, reconcile IPO identity only through the currently manual path, first production build with history, score previous calls where a prior artifact exists, build the track record, **second** production build to embed fresh track-record data, then freshness/postcheck. Stop on fatal failures; preserve logs and prior artifacts. Python 3.14 with pandas/pyarrow is the verified route; Python 3.12 is a fallback only if dependencies are actually installed. `-DryRun` is preflight, not a fresh-data proof. The runner neither self-schedules nor owns external preview ports. Scheduling and canonical artifact replacement require owner control. [Nightly README §§1–7](RUN_NIGHTLY_README.md), [Luna data refresh handoff](LUNA_HANDOFF_DATA_REFRESH_2026-09-27.md).

Record every source/session gap explicitly: no automatic IPO identity update yet; missing historical snapshots and track-record age need replay/preflight, not guesswork. Data-only refresh does not authorize UI refactors. [Luna handoff](LUNA_HANDOFF_DATA_REFRESH_2026-09-27.md), [next-LLM handoff §2.3](HANDOFF_NEXT_LLM_2026-09-27.md).

## 8. Lab and feature intake — preserve all candidate families without auto-promoting

The **82-row hypothesis queue** remains the numbered research inventory; this section is its compact index, not a claim that all rows passed. The full row-specific hypothesis, test, dependency and annex reference in [master §7.2](SATMAPS_MASTER_SPEC_2026-09-26.md) is incorporated by reference unchanged. Keep row IDs stable in the Lab queue/ledger; if a row is merged, record parent IDs and why. Source counts/status are snapshots; inspect live `design/lab/queue.json` before execution.

| IDs | Preserved scope / priority |
|---|---|
| 1–4 | Entry E1/E2/E3; long-base RS; first post-breakout pullback; shakeout-tight. First money-leak studies, on corrected engine. |
| 5–13 | EP quality; structure labels; emerging themes; M2/Jev/M3/M4/M5 in shadow; young BO/QC/leader filter. PIT earnings and owner access gate parts of this range. |
| 14–23 | Aggressive sizing; weekly structure; corpus recall; ANTS; MB4/2Lynch; IBD RS; volume highs; 3-weeks-tight; actual-trade behaviour replay; portfolio caps. |
| 24–32 | Capacity, Indian events B1–B10, alpha decay, setup age, base quality, confluence, volume trajectory. |
| 33–38 | TV-derived Burst Power, dry-up, ChopScore, one TIGHT_COIL detector, TQS merges, TI65/MB4. **L1 order:** 33→35→34→38→36→37; no duplicate coil detector. [TV inventory](TV_SCRIPT_INVENTORY_2026-09-27.md). |
| 39–53 | Corpus P8 trail; partial exits; circuit breaker; hot/cold sizing; index cycle; inside-day/stop buffer; process journal; focus cap; high-volume screen; portfolio heat; **contested** R:R floor; late-cycle taper; trade-log metrics; risk capital/backtest haircut; theme checklist. [Corpus picks](CORPUS_PICKS_2026-09-27.md). |
| 54–62 | Mericourt SUV, VASUV, CLV z, VWMA-deviation proxy, uncalibrated IFS, CumSUV, NAF, TTI, three-way thrust. [Mericourt §2](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md). |
| 63–69 | Volume-confirmed TI65 burst; gap-free and liquidity-gated coil; Ants Bullish; Bullish Combo; ATR-extension bands; trend×tightness reliability states. Deduplicate/ablate overlap before new UI. [Mericourt §§2–3](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md). |
| 70–74 | D0 Early/Mid/Late accumulation, ATR drift, event-age clock, BGU/Power Gap inside EP, SUE/SURGE **only if** NSE consensus estimates exist. Date-only feeds cannot produce SUE. [Mericourt §§1.5–2](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md). |
| 75–82 | PrimeTrading 21-DMA structure, per-stock cycle/σ, liquid-leader universe, EP gate, open-heat cap, earnings-day sizing proxy, weekly chase guard, new-exposure ratio. USD/US/options inputs are not adopted literally. [Master rows 75–82](SATMAPS_MASTER_SPEC_2026-09-26.md), [placement](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md). |
| **83** (new, owner question 2026-09-28) | **Sector/industry seasonality & cyclicality** — month-of-year return tendency at sector/sub-industry level, drawer facet only. Descriptive first release; multiplicity control and out-of-sample hold-out required before any decision use. Per-stock seasonality is **not** adopted. Full assessment below in this section. |

**Intake rule:** builder/shadow field → exact payload parity → Lab family or feature-ablation test on corrected net-R → advisory only if validated → hard gate only by separate owner decision. US thresholds, IFS weights, NAF bands, extension claims, volume floors and 5:1 R:R are hypotheses, not ready constants. Keep competing 10-EMA versus 21-EMA/50-SMA trails, percentage-first versus structure-first stops, and 2:1 versus 5:1 target floors as **separate** experiments; do not average them into a rule. [Master §7.2](SATMAPS_MASTER_SPEC_2026-09-26.md), [corpus §4](CORPUS_PICKS_2026-09-27.md), [Mericourt Risks](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md).

**Placement:** per-stock features in tested modules/builder, frozen pivots in one episode-keyed module, market cycle/MCO/MCSI on Breadth, anti-chase/reliability/exit-watch as replacement stamps in existing cards/drawer, chart bands/markers in stock drawer, counts in theme drawer, shadow setup families under Explore→Setups, policies in simulator, and process/heat in Positions/Journal. No measured-edge stamp until §5 closes. [Placement table](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md).

**Not transferred / deferred:** duplicated mswing/MARs/persistency, failed Lorentzian intake, US industry taxonomy and intraday pace, footprint/delta/POC, intraday projected RVOL, options implied move; 15 not-started TV scripts remain deferred except by new owner request. Pine ideas must be independently reimplemented, not copied. Corpus coverage was incomplete and its “new/duplicate” classifications were made against a brief, not full live code; verify novelty before spending implementation effort. [Master §7.2 tail](SATMAPS_MASTER_SPEC_2026-09-26.md), [TV inventory](TV_SCRIPT_INVENTORY_2026-09-27.md), [Mericourt §§2–3](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md), [corpus §5](CORPUS_PICKS_2026-09-27.md).

### Seasonality / cyclicality — assessment and placement (owner question, 2026-09-28)

**Owner question:** does a historical month-by-month seasonality view deserve a place in the tool,
especially at **sector/industry** level rather than per stock? Owner also supplied a per-stock
seasonality heatmap, a Stage-2/RS momentum table and a base-pattern screen as references.

**Verdict: yes for sectors and industries, as a descriptive facet only; no as a per-stock signal and
no as a gate.** The reasoning matters more than the verdict:

1. **The owner's own framing is the correct one.** A single stock's calendar history is one price
   series with no economic mechanism — at 10–17 observations per month it is mostly noise, and the
   classic failure is reading December's extreme cell as a property of the stock. A **sector or
   industry** aggregate has a real mechanism (crop and monsoon cycles, festive demand, capex and
   budget cycles, freight and commodity cycles). That difference — mechanism versus coincidence — is
   the whole reason the sector level is defensible and the single-stock level is not.
2. **It answers the same blind spot as §4, on a different clock.** §4 D1 covers days (burst) and
   weeks/months (persistent leaders). Cyclicality is the third clock: *which part of the year does
   this group historically move in*. Sugar is the worked example already in this repository — the
   same sub-industry whose burst we now surface.
3. **It must carry the same label as everything else descriptive.** `observed history · not a
   forecast`, alongside as-of session, sample size and years covered. It is not a measured edge, and
   §5's NOT-SAFE verdict applies to it exactly as it does to BURST.
4. **Two statistical traps must be recorded, not glossed.**
   - **Multiplicity.** 12 months × 188 sub-industries ≈ 2,256 cells. At that count a handful of
     extreme-looking cells appear by chance alone. Any cell offered as a *decision* input needs a
     multiplicity control (the §5 E3 BH procedure is the existing precedent) and an out-of-sample
     hold-out; until then the view is inspection-only.
   - **Sample size.** Roughly 15–17 years gives a thin per-month sample, and a mean hides the
     dispersion. Show the year count and the month-to-month spread, never a bare percentage.
5. **Point-in-time discipline.** A sector's membership and its own past returns must be taken as of
   the evaluated date, or the "history" is contaminated by current constituents — survivorship.

**Placement:** a facet of the existing **theme/industry drawer** (§6, add-on §5.17), not a new TODAY
panel and not a new screen. The drawer already owns sector/industry analytics and already carries the
`shadow · not validated` stamp convention. The per-stock seasonality heatmap in the owner's reference
is **not** adopted at stock level, for reason 1.

**This is a new Lab row.** It is not in §8's 1–82 queue and must not be treated as validated because
it appears here.

| ID | Hypothesis | Test | Guardrail |
|---|---|---|---|
| **83** (new) | Sector/industry month-of-year return tendency is stable enough to inform *inspection* of a group already flagged by another lane | Build point-in-time sector-month return panels; measure cell stability across two disjoint eras and after a multiplicity correction; report per-cell year count and spread | Descriptive only in the first release. No gate, no ranking weight, no size or timing change. Must not outrank an observed move. A cell may not be promoted to a decision input until it passes multiplicity control and an out-of-sample hold-out |

**Minimum proof before any visibility:** decoded-payload parity for the month series; explicit years
and observation counts per cell; `unknown` rather than 0 where history is short; and the same D2
receipt treatment so a reader can see why a group was shown on a seasonal basis.

### Longer-horizon alpha stack (research, not current UI promise)

The master’s pillars are retained with their dependencies: **A** corrected measured selection by setup×regime×entry×exit; **B** Indian point-in-time events; **C** liquidity/capacity and cost-aware fills; **D** local-only behaviour replay of the owner’s own trades; **E** portfolio concentration, exposure and risk-adjusted outcomes; **F** live edge-decay monitoring and the quarterly research loop. The scanner alone is not the edge. Neither hypothetical return illustrations nor layout-example Sharpe/CAGR numbers are product values. [Master §§11.0–11.8](SATMAPS_MASTER_SPEC_2026-09-26.md).

For B, preserve all ten pilots: B1 bulk/block deals; B2 insider/promoter trades; B3 shareholding; B4 pledges; B5 ASM/GSM transitions; B6 index/F&O changes; B7 IPO lock-in expiry; B8 buybacks/ratings; B9 typed orders/expansion/approvals; B10 earnings quality. Event rows need source and publication timestamp; `effectiveSession` is the first market session opening **after** public dissemination, not quarter end or an earlier apparent date. Measure archive coverage by year, calibrate free-text typing against hand labels, and run the one-session-early leakage test before an event study or card claim. [Master §11.2](SATMAPS_MASTER_SPEC_2026-09-26.md).

For C/E, test liquidity buckets and slippage on corrected net-R, then ablate theme/sector/correlation caps and regime scaling against validation Sharpe **and** p90 drawdown; no ₹5Cr line is a universal alpha boundary. For D, use local broker data, layered entry/exit/size/filter counterfactuals and explicit adherence caveats; no owner tradebook goes to an LLM or public service. For F, compare live rolling 30/60-episode R with the original validation interval; watch/decayed states may downgrade a previously promoted edge but cannot fabricate one. [Master §§11.3–11.7](SATMAPS_MASTER_SPEC_2026-09-26.md), [discovery boundary](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

## 9. Executable order and acceptance gates

| Gate | Do this | Pass evidence | Do not claim |
|---|---|---|---|
| **G0 — reconcile live state** | Check dirty worktree, active writer, latest artifact/hash/session, live queue/tests, and the 14-source coverage below. Re-run numerical discrepancies by independent arithmetic. | Dated preflight receipt. | A handoff snapshot is current code state. |
| **G1 — descriptive discovery** | §4 D0→D2 including momentum D1a, shadow facets D1b and quality ranking D1c; then D3 only with sourced ownership history. | Decoded payload, Sugar/WELCORP receipts, multi-clock/timing display, shadow provenance, five-row/diversity cap, baseline ranking comparison, DOM/screenshots, no plan change; owner reviews preview. | Observed=buyable, shadow=validated, or BURST=edge. |
| **G2 — engine repair** | §5 E1→E7 in audit order; resolve closing fill and CA source. | Net-R cells, validation-cost/era/multiplicity tests, executable E2b, CA/circuit/BZ tests, leakage/replay record. | Gross/backtest-positive=measured edge. |
| **G3 — Lab baseline** | Repair/verify interrupted harness, exit-policy and overlay tests; rerun selected high-impact rows on corrected engine, not stale results. | P1–P7 regression, new-policy hand arithmetic, no-look-ahead tests, row/session/n/CI/verdict ledger. | “Passed” from compile/smoke alone. |
| **G4 — integration** | One writer integrates tested features/frozen pivots/score outcomes and market fields; full decoded payload; existing placements only. | Feature tests + builder, plan parity, field provenance, preview audit/screenshots. | New shadow features are gates. |
| **G5 — visual** | Apply §6 across all screens, including the owner-approved clickable theme drawer; protect Cards/Flow; run accessibility/motion/overlap audits. | Theme data hand-check/navigation, all required screenshots and owner Checkpoint A; preserve pre-wave comparison. | Chosen aesthetic or approved drawer spec means rendered UI approved. |
| **G6 — release/freshness** | Run nightly/preflight as appropriate; compare first/second build payloads, track record and source ages; owner authorizes canonical overwrite/schedule. | Fresh artifact, session proof, rollback path and logged release. | DryRun or green tests equal live freshness. |

The owner had requested “Lab, then in-flight, then placement”; that applies to the *research/integration waves*. G1 is an independent descriptive blind-spot fix and need not await G2. G3's provisional test-code repairs can proceed early, but economic verdicts await G2. The visual preview can proceed file-disjointly but cannot close the canonical release without its own owner gate. [Placement, owner order](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md), [discovery release check](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md), [audit §9](ENGINE_CORE_AUDIT_2026-09-27.md).

## 10. Owner decisions, explicitly not guessed

1. Can an E2 trade actually fill at NSE's post-close price through the owner's broker? If not, use exact next-open execution evidence; the close-fill backtest is not an actionable edge. [Handoff D1](HANDOFF_NEXT_LLM_2026-09-27.md).
2. Which corporate-actions source/approval is available? No inferred adjustment promoted as fact. [Handoff D2](HANDOFF_NEXT_LLM_2026-09-27.md).
3. Exact 21-DMA buyable-zone anchor and PrimeTrading cycle reset behavior before builder integration. [Handoff D3–D4](HANDOFF_NEXT_LLM_2026-09-27.md).
4. Owner's visual Checkpoint A on the preview, and regime-band opacity discrepancy; do not resolve by aesthetic guess. [Handoff D5–D6](HANDOFF_NEXT_LLM_2026-09-27.md).
5. Risk-profile/size/promotion gates (T0/SL1 and related master §10 decisions) require separate owner decision after corrected evidence; this spec grants no new risk setting. [Master §10](SATMAPS_MASTER_SPEC_2026-09-26.md).
6. Canonical overwrite, nightly scheduling and point-in-time corporate-family source remain owner-controlled/external-data gates. [Nightly README §6](RUN_NIGHTLY_README.md), [discovery brief §4](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md).

## 11. Verification standard and risks

“Done” means the relevant gate's **actual artifact** is inspected, not merely a file modified or a green test. Critical computations get a second route: recompute R:R by hand, replay an exact source session, compare plan outputs before/after; check decoded payload and DOM independently of builder variables. Every passed/failed check names session, build hash, file, test command and any owner quote. Record unresolved defects rather than hiding controls. [Master §3](SATMAPS_MASTER_SPEC_2026-09-26.md), [correction path Parts A–C](CORRECTION_PATH_DESK_V2_2026-09-27.md), [orchestration ledger](ORCH_LEDGER_NUMBERS_2026-09-26.md).

**Risks:** This is a source reconciliation, not a fresh live-code, payload, backtest or browser audit. Several documents are dated snapshots and the tree has concurrent in-flight edits. The Lab queue's 82 detailed experiments are preserved by controlled reference to master §7.2 rather than copied verbatim; implementers must read the selected row's exact test before touching it. No statistical edge, current price, working nightly refresh or canonical visual approval is asserted here.

## 12. Fourteen-source coverage register

Every file visible in the three owner screenshots is listed once. “Retained” means its *binding contribution* is incorporated above; historical details remain traceable at the link, and conflicting claims are settled in §2.

| Screenshot source | Retained here | Disposition |
|---|---|---|
| [ENGINE_CORE_AUDIT_2026-09-27.md](ENGINE_CORE_AUDIT_2026-09-27.md) | §§1, 2, 5, 9–11 | Governs measured-edge release; gross gate invalid until repaired. |
| [PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md](PLACEMENT_PLAN_STOCKBEE_PRIMETRADING_2026-09-27.md) | §§2, 3, 8–9 | Placement/intake retained; “no new TODAY” narrowed for one discovery strip. |
| [RUN_NIGHTLY_README.md](RUN_NIGHTLY_README.md) | §§2, 3, 7, 9–10 | Actual runner order retained; schedule not executed. |
| [SATMAPS_MASTER_SPEC_2026-09-26.md](SATMAPS_MASTER_SPEC_2026-09-26.md) | §§1–3, 5, 8–11 | Engine/alpha pillars A–F, event layer B1–B10, data and 82-row Lab queue retained; old four-screen/pulse presentation superseded. |
| [MERICOURT_SCRIPTS_REVIEW_2026-09-27.md](MERICOURT_SCRIPTS_REVIEW_2026-09-27.md) | §§3, 8 | Six-script intake, rows 54–74, unavailable data/US calibration caveats retained. |
| [HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md](HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md) | §§2, 3, 6, 9 | Chosen look, tokens, protected surfaces, motion and theme drawer govern; owner preview gate open. |
| [CORPUS_PICKS_2026-09-27.md](CORPUS_PICKS_2026-09-27.md) | §§3, 8 | Rows 39–53, bucket B/C/D process/regime ideas, rejected-data classes and three contested rules retained as hypotheses. |
| [DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md](DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md) | §§1–5, 9–10 | Latest owner discovery correction governs one TODAY strip, receipts and no-risk-change boundary. |
| [HANDOFF_NEXT_LLM_2026-09-27.md](HANDOFF_NEXT_LLM_2026-09-27.md) | §§2, 5–10 | Interrupted-work snapshot and owner questions retained; not trusted as current runtime status. |
| [PARTIAL_HANDOFF_V1_20260927.md](PARTIAL_HANDOFF_V1_20260927.md) | §§2, 6, 12 | Historical unbuilt visual scaffold; no sign-off inferred. |
| [LUNA_HANDOFF_DATA_REFRESH_2026-09-27.md](LUNA_HANDOFF_DATA_REFRESH_2026-09-27.md) | §§2, 3, 7, 9 | Data-refresh steps and scope retained; current runner README wins sequence/interpreter details. |
| [CORRECTION_PATH_DESK_V2_2026-09-27.md](CORRECTION_PATH_DESK_V2_2026-09-27.md) | §§2–3, 6, 9, 11 | Defect/acceptance/privacy correction discipline retained; historical UI palette and nightly proposal superseded. |
| [ORCH_LEDGER_NUMBERS_2026-09-26.md](ORCH_LEDGER_NUMBERS_2026-09-26.md) | §§2, 6, 11 | Historical pass/session evidence and open B1/lamps retained; not global sign-off. |
| [TV_SCRIPT_INVENTORY_2026-09-27.md](TV_SCRIPT_INVENTORY_2026-09-27.md) | §§3, 8 | L1 rows 33–38 and duplicate/not-transferable/reopen-only intake retained. |

Auxiliary sources explicitly depended on by those files, but not in the screenshot set: [base Signal Brutalism handoff](HANDOFF_SIGNAL_BRUTALISM_V1_2026-09-27.md), [Desk rebuild](DESK_V2_REBUILD_SPEC_2026-09-26.md), [PrimeTrading gap analysis](knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md), [Newsprint preview report](REPORT_SIGNAL_WAVE1_NEWSPRINT_2026-09-27.md). They are *annexes for detail*, not separate authority to override §1–§10.


---

## 13. STATUS / CHANGELOG — SatCodes (Grok Bot) · 2026-09-29

**Written:** 2026-09-29 01:27 IST  
**Model:** SatCodes (Grok Bot)  
**Host:** sat10ic (`machineId` 1bb6c14d-986a-48ea-bcdc-77aa20d0b413)  
**Attribution-ID:** `attr-satmaps-status-satcodes-20260929-001`  
**Companion build Attribution-ID (in flight):** `attr-satmaps-canonical-bhav-20260929-001`  
**Companion handoff:** `design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md` §22  

This section is an **honest runtime status snapshot**. It does **not** reopen §§1–12 authority, invent ranks/seasonality/arrows, start §7.4 / GSAP CDN, or claim Night contrast / full Checkpoint A receipt closure.

### 13.1 Owner unlock (this session)

Owner explicitly unlocked on sat10ic:

1. Rebuild/overwrite canonical `market_map_<session>.html` with the Signal Brutalism preview look.
2. Run today's bhavcopy scan / fetch.

Checkpoint A was previously "ready to request" (G5 inventory) then given **conditional go** / unlock for canonical overwrite + bhav scan. Formal full Checkpoint A receipt pack (1600×1000 L/D, 390×844, 10s recording, contrast table, Cards/Flow parity, byte/font delta) remains **partial** — see PENDING.

### 13.2 DONE (verified / completed as of ~2026-09-29 01:20 IST)

| Item | Evidence / note |
|---|---|
| Wave1 §6.3 glyphs on chip (EP / IPO / E / square, max-two, hover invert) | Preview cold-load; handoff §1 / §14–§15 |
| §6.2 visuals on **preview**: chip 5-session persist strip; thick plan/pulse/radar minis; drawer multi-clock; MBI bullets + T3 heat; feed freshness timeline; participation waffles; theme drawer small multiples; Record beeswarm + family multiples; Setups mini-candles polish; RRG multiples toggle **verified** | TASKS.md rows; handoff §§16–19; probes under `tools/sb_verify_*.cjs` |
| G5 inventory **prep** | DONE 17 / MISSING 0 / SKIPPED 1 (theme bump data gap); survival Flow/Map/Breadth/RRG vs wave0; Playwright webm captured. **Not** a full G5 closure; Night contrast §6.2(d) **not** measured. Write-up `design/G5_INVENTORY_2026-09-28.md` |
| Chip overflow + collapsible `#today-rail` (`satmaps.todayRailCollapsed`) | Cold-load `tools/sb_verify_chip_rail.cjs` ALL PASS |
| Preview artifact (Signal look, session **2026-09-25**) | `market_map_preview_signal.html` · SHA256 `3217CE103EFDF14DB2C83F6AB78A1BD465748014A5400B9F15C1C7C09AF1A5FA` · 29,745,045 bytes · mtime 2026-09-28 10:22:58 IST · `--no-history` · `sec_bhavdata_full_25092026.csv` |
| Bhavcopy scan 2026-09-29 morning | `tools/fetch_bhavcopy.py`: **2026-09-28 downloaded** (`sec_bhavdata_full_28092026.csv`, 399768 bytes, sha256 `e8c487d91661ed1618dd9f2b448dff05fc90343f1a107969bf03538598e21739`); **2026-09-29 not_published** (404 — expected overnight / before ~18:00 IST); 2026-09-26 weekend 404 |
| Session chosen for canonical | **2026-09-28** = newest available bhav (today missing) |

### 13.3 IN PROGRESS

| Item | State |
|---|---|
| Canonical rebuild `market_map_2026-09-28.html` | **DONE** (see §13.7). Same Signal UI pipeline as preview (`build_theme_matrix.py --file …28092026.csv --out market_map_2026-09-28.html --no-history`, Python 3.14). First attempt (PowerShell Tee-Object) exited without writing the artifact after stderr warning noise. Restart via cmd redirect to `logs/canonical_build_20260928_b.log` — builder alive at status write; SHA / cold-load / worklog `attr-satmaps-canonical-bhav-20260929-001` **pending finish**. |
| Cold-load verify of canonical | **DONE** — glyphs + chip_rail PASS · SHA `7C8BF6FED573C63A528287F4A73E5D4E71DE9ACD09766B7EFCCFA2003789972D` |
| Worklog / TASKS close for `attr-satmaps-canonical-bhav-20260929-001` | **DONE** at 2026-09-29 01:31 IST |

### 13.4 PENDING / INCOMPLETE (do not treat as done)

| Item | Why open |
|---|---|
| Today's bhavcopy **2026-09-29** | NSE not published yet at overnight status time; re-fetch after ~18:00 IST |
| Night Edition contrast ≥4.5:1 | §6.2(d) **not measured** |
| Theme ranking bump chart | SKIPPED — no 1D/5D/1M/3M rank series in payload; do **not** invent ranks |
| Seasonality month heat-ring | OMITTED — Lab row 83 not in payload as shadow |
| §7.4 D3 / G2 / nightly automation / IPO interactive | Owner-gated / unstarted |
| GSAP CDN product library | Hard-disallowed unless documented rebuild path requires it — **not** started |
| Artboard new/moved arrows; 9px markers | Owner-gated; 11px floor kept |
| Full Checkpoint A receipt pack | Partial via G5 inventory only; formal L/D 1600×1000 + 390×844 + contrast table + Cards/Flow parity + byte/font delta **not** claimed complete |
| Track-record freshness | Earlier builds disclosed record end behind build session; not silently backfilled this turn |
| Burst forward-return validation; industry-join whitespace | Still owner-gated / known defects |

### 13.5 Preview vs canonical relationship

- **Preview** `market_map_preview_signal.html` = Signal Brutalism look on session **2026-09-25** (frozen SHA above). Remains the visual reference.
- **Canonical** `market_map_2026-09-28.html` = same source UI pipeline on **newest bhav session 2026-09-28**, overwrite unlocked by owner. Not a copy of the preview file; a fresh build. Canonical for 2026-09-28 **now on disk** — SHA `7C8BF6FED573C63A528287F4A73E5D4E71DE9ACD09766B7EFCCFA2003789972D` (§13.7). Prior `market_map_2026-09-25.html` superseded as newest session artifact.

### 13.6 Honesty bounds

- Do **not** claim G5 fully closed or Night contrast pass.
- Do **not** invent ranks, seasonality, arrows, or expectancy claims.
- Exit code 1 from `build_theme_matrix.py` under PowerShell may only mean stderr warnings — judge success by `written :` in the log and the on-disk artifact.



### 13.7 CLOSE — canonical landed (same Attribution companion `attr-satmaps-canonical-bhav-20260929-001`)

**Written:** 2026-09-29 01:31 IST · **Model:** SatCodes (Grok Bot) · **Host:** sat10ic

| Field | Value |
|---|---|
| Canonical path | `market_map_2026-09-28.html` |
| Session | `2026-09-28` (`sec_bhavdata_full_28092026.csv`) |
| SHA256 | `7C8BF6FED573C63A528287F4A73E5D4E71DE9ACD09766B7EFCCFA2003789972D` |
| Bytes | 29,797,110 |
| mtime | 2026-09-29 01:29:50 IST |
| Build | Python 3.14 `build_theme_matrix.py --file …28092026.csv --out market_map_2026-09-28.html --no-history` (cmd redirect; exit 0; `written :` confirmed) |
| Cold-load | `tools/sb_verify_glyphs.cjs` exit 0 — chips 1306, EP 11 / IPO 83 / E 2 / setup 471, max-two 0, priority 0, consoleErrors []; `tools/sb_verify_chip_rail.cjs` **ALL PASS** (theme signal, rail 440→32, cards 1000→1408, 2→3 cols, minFont 12) |
| Signal markers inlined | data-theme=signal, chip-glyph-ep, chip-days, mbi-bullet, today-waffles, theme-drawer, tr-bee-dot, today-rail-toggle, satmaps.todayRailCollapsed, Moves strip — all present |
| Track-record | Build warned stale: session_end 2026-09-22 < build 2026-09-28 — **disclosed, not silently refreshed this turn** |
| Preview relationship | Preview `3217CE103EFDF14DB2C83F6AB78A1BD465748014A5400B9F15C1C7C09AF1A5FA` (session 2026-09-25) remains visual reference; canonical is a **fresh** Signal-pipeline build on 2026-09-28, not a file copy |

§13.3 IN PROGRESS rows for canonical write / cold-load / `attr-satmaps-canonical-bhav-20260929-001` are **closed**. Still open: 2026-09-29 bhav when published; Night contrast; theme bump/seasonality skips; §7.4/GSAP/arrows; full Checkpoint A receipt pack; track-record refresh.


### 19.5 Whole-tool wording executes now — DEC-071

Attribution-ID: attr-satmaps-root-ste-priority-20261003-001

Owner repeated the whole-tool ASD-STE100 request because it was being bypassed. This is a scheduling/process failure: S46 had priority2600 and dependencies on unfinished features. Correct it to priority0, dependent only on completed S01, and assign sole Luna now. Inventory and fix existing PC/laptop labels, instructions, status/refusal/errors, tooltips, tables and legends; use a controlled glossary, short direct sentences and explanations for retained technical terms. Preserve exact units, values, denominators, dates, source names and trading meaning. Do not claim formal ASD-STE100 compliance. Every new feature inherits this bar; S28 explicitly rechecks all later-added surfaces. Keep feature-first/freshness-later ordering after this overdue wording pass. No product completion from scheduling changes.

### 19.4 Latest owner override: feature-first execution (DEC-070)

Attribution-ID: attr-satmaps-root-feature-first-20261002-001

Build the authorized new features before repairing freshness/staleness. Start the IPO-only descriptive Lab and Screener, then eligible add-ons. Existing frozen dated sources may support honest descriptive development; unknown identity/history and absent candles stay unavailable. This is not permission to label stale data live/current, fabricate levels or claim validation. Genuine outcome research retains engine/data gates. Freshness, producer safety, sizing refusal, mandatory visual fidelity and whole-tool STE-based wording remain final release requirements. Preserve all historical receipts and the deferred backlog.
## 14. Owner correction: usable consolidated desktop release (2026-10-02)

Attribution-ID: attr-satmaps-root-consolidation-correction-20261002-001

This section supersedes earlier Words/Numbers presentation requirements and permission to scatter incremental HTML/TXT output in the project root. It does not supersede engine proof, data provenance, PC/laptop-only scope, Cards hierarchy, Flow renderer, or the five Moves / Plans tabs. The owner wants a usable product, not a collection of slice demonstrations. Existing acceptance is bounded; it does not establish whole-product usability or validated trading performance.

### 14.1 Ordered work and pass/fail checks

1. Repair navigation before new Lab polish. Reproduce More clipping on the exact current artifact at desktop/laptop widths and in Day/Night. Record computed overflow and ancestor bounds. The absolute menu currently lives inside the horizontally scrolling primary navigation (`ui/css/hero.css`, `ui/js/explore.js:mountHeader`). This is a source-supported candidate cause, not yet a new runtime diagnosis. Use one menu owner outside the clipping container, or a suitable top-layer mechanism; do not rely on a larger z-index inside a scroll container. PASS: all items are visible and reachable by pointer and keyboard; Escape, outside click, selection and focus return work; resize does not trap the menu or add a header vertical scrollbar. Retain the before screenshot and fix/after evidence.
2. Replace the ambiguous Words/Numbers control with one default interface: plain explanations plus exact values. Current `setMode` changes copy density and keeps route/filters/selection; legacy beginner/pro names remain behind it. Inventory every consumer before removal. Preserve useful expert tables and metrics through existing detail views, not a competing beginner/pro route. Migrate saved mode preferences safely. Remove the masthead switch and its unreachable presentation branches only after consumer checks. PASS: both old saved preferences cold-load the same usable default; all routes, plans, selected stock, date and filters survive; no change to payload ranks or trading math. If a genuine density preference survives, put an accurately named compact-display setting in Settings, not Words/Numbers.
3. Apply ASD-STE100 Issue 9 as the writing reference across every product screen, including headings, chart labels, explanations, tooltips, accessible names, Settings, Lab, empty/error states and delayed-data messages. Use short complete sentences, direct verbs and consistent terms. Maintain a project technical-term list for necessary terms such as relative strength, stop price, risk/reward ratio, confidence interval and false discovery rate. Give definitions at first relevant use. Do not rename source fields, symbols, company names, units or formulas. Do not replace a precise statistical claim with a false simpler claim. Example product wording: 'Moves to check'; 'Not tested'; 'Data is missing'; 'Price is above the entry level'. Labels are labels, not artificially abbreviated instructions. PASS: a screen/copy inventory covers every visible and accessible text surface; review against the official rules and dictionary plus the technical-term list; actual desktop screenshots show readable text without clipping. A sentence-length check alone is not compliance. Until vocabulary and rule review is complete, describe the work as STE-based, not certified or fully compliant. Source: https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf and https://www.asd-ste100.org/about_STE.html.
4. Consolidate the release path. Publish one stable owner-facing `market_map.html` from the canonical build pipeline, with session/source stamp and release receipt. Update the actual launcher/nightly path together; do not leave the launcher opening an older dated file. New staging HTML belongs under `views/staging/`; test receipts under `views/audit/`; build logs under `design/`. Inventory old root HTML/TXT by role and all inbound references before relocation. Move only identified obsolete generated previews/logs to a recoverable archive with old-to-new path and SHA256 manifest; preserve immutable audit evidence and append-only records. Do not bulk-delete unknown files or copy a preview over the release without acceptance. PASS: the normal launch opens the exact independently accepted artifact; the root has no newly scattered preview/log output; the old-file manifest accounts for every relocated item and preserves evidence links or documented resolvable mappings. The historical dated build in §13 is not the new stable release.
5. Close inherent engine/data issues before calling V1 final. Continue the original graph, including net versus gross returns, costs, era/multiple-test checks, execution timing, source coverage and delayed-data prerequisites. A consolidated desktop candidate can ship with explicit 'Not tested' / unavailable warnings before research validation is complete, but cannot be called graph-complete or trading-safe. PASS: independent source, actual UI and numerical acceptance for each applicable node; final integration and closure retain exact residual limitations. No date estimate is established by this correction.

### 14.2 Current state and execution ownership

At this correction, Luna confirms no S16 product source, build or browser run has started; S15 was recorded and S16 is RUNNING at round16. The S15 executor work-log append failed and must be repaired with its existing report attribution before further closure. Root has inspected `mountHeader`, `setMode`, `syncModeControls`, CSS overflow and current graph; More's new runtime diagnosis and all corrections remain open. Root-folder inventory observed72 HTML and177 TXT files; these counts do not imply that every file is assistant-created or safe to remove.

Same Luna remains the sole product writer. Root independently reviews the corrected menu/display build before wider screen-copy changes, then reviews the consolidated candidate and numerical evidence. Do not launch a duplicate writer. Acceptance packets accumulate under existing audit/report locations, not new root HTML/TXT files. This correction is a mandatory priority/gate, not a claim that fixes are already implemented.

### 14.3 Root cleanup completed; whole-tool language reaffirmed (2026-10-02)

Attribution-ID: attr-satmaps-root-artifact-cleanup-20261002-001

Owner explicitly authorized archiving or deleting unneeded main-folder files and reaffirmed ASD-STE100 throughout the tool. Root used recoverable archive, not deletion. Inventory covered337 root files;241 identified generated diagnostics, previews, logs and backups moved to `archive/root-artifacts-2026-10-02/`. All241 source hashes were checked before the moves and destination hashes checked afterward; no source file remained at its old root path.96 files remain (337 minus241, independently counted). Source, data, documentation, launchers, dated canonical builds, latest accepted79D7 baseline, and files literally referenced by scanned active source or V1 graph were retained. No new build or product UI change occurred in this cleanup.

`archive/root-artifacts-2026-10-02/manifest.json` is the recovery and old-to-new historical-reference map, with a role/reason for every original root file and SHA256/bytes for each archived file. Historical ledgers and immutable evidence contents are unchanged; old path references to moved artifacts must be resolved through this manifest. Main source, top-level tools, UI JavaScript and V1 graph literal dependencies were scanned; nested vendor/scratch tool consumers are not certified. Retained files are not all redundant; moving all source/data/docs would break the project. No file was permanently deleted. To recover one archived file, verify its hash, confirm the old root path is free, and move that exact file back using its manifest mapping.

The language bar covers every product surface listed in §14.1 item3, including lower-priority/detail screens. It is not an optional mode or only a landing-screen rewrite. Technical terms remain accurate and are defined; simplification must not change confidence, missing-data status, price levels, statistical meaning or trading calculations. This policy is recorded and delegated; the whole-tool text rewrite and strict rule/dictionary review are still open, not certified complete.

## 15. Owner priority: current data and an IPO-only Lab (2026-10-02)

Attribution-ID: attr-satmaps-root-freshness-ipo-priority-20261002-001

This section supersedes visual-first sequencing, not the engine audit or prior safety gates. Repair data freshness first, deliver IPO research and useful desktop analytics second, and defer non-essential cosmetic work (including dark-mode polish). Preserve the original research backlog, before-state evidence and PC-only scope. New IPO screens use the whole-tool plain-language policy in §14; necessary numerical-label corrections are functional accuracy work, not optional polish.

### 15.1 Verified before state and limits of diagnosis

The inspected staged artifact is `views/staging/market_map_pc_usable_consolidated_20261002.html`, SHA256 `1B65D34C6A06B63E1116027A08D88CC1795C002EF3845CF26C1AB9ECC9108DB8`. Its payload session, last breadth date and last sessionDates value are all 2026-10-01. Its embedded Record session_end and generated_at are 2026-09-22. Its IPO radar session is 2026-10-01, but IPO identity loads `design/data/ipo_in_year_2026-09-23.csv`, with sourceAsOf 2026-09-21 and stale=true. The newest local dated bhavcopy by parsed filename date is `data/bhavcopy/sec_bhavdata_full_01102026.csv`. Sorting DDMMYYYY filenames lexically is not a valid date inventory.

Source evidence: `build_theme_matrix.py` load_track_record/load_track_record_gz load separate cached results; check_track_record_freshness warns without rebuilding them. `design/RUN_NIGHTLY_README.md` requires a separate Record refresh and a second build to embed it; IPO identity refresh is manual. `load_ipo_identity` currently conflates the last listing-event date with source freshness and also uses file modification age. A quiet IPO calendar is not evidence that a source was not refreshed. A new bhavcopy alone neither updates IPO identity nor recomputes Record.

Breadth is not uniformly stale in this artifact. Whether the owner's open page is an older artifact, whether Matrix histories or individual stocks lag, and whether the complete nightly pipeline ran successfully are still unverified. Diagnose these independently; do not label every screen fixed from a new header date.

Additional verified launch-path defect: `run_live.py` lines61/65 selects the first reverse-lexical root `market_map_*.html`, not the accepted release by session. The current lexical winner is `market_map_preview_visual_v1_s15_reload_fix_pc_20261002.html`; this selector ignores both the stable `market_map.html` path and the staged usable candidate. Selection logic is confirmed defective, but the owner's actual open tab has not been identified. Repair and test the existing launcher; do not start a second live daemon to diagnose filename selection.

### 15.2 Execution slices and acceptance

1. **Freshness and release pipeline.** Trace Breadth, IPO, Record and Matrix from raw source through caches/history to the actual launched artifact. Each panel exposes its data-through date, source check/fetch date where known, build date, coverage and a named stale/missing reason. Distinguish listing-event date from source refresh; distinguish an intentionally historical outcome window from stale current quotes. Unknown fetch time stays unknown, never inferred from touching a file. Determine the expected completed session from a verified trading calendar/source availability, not wall-clock date alone. Detect newer usable local raw data that has not reached the panel. Validate schema, session content, duplicate sessions, symbol/series joins and missing history before ingestion. Acceptance: independently compare raw latest usable session, cache endpoints, payload endpoints and cold-loaded panel labels; exercise stale, missing, holiday and legitimately incomplete outcome cases. A fresh outer header cannot conceal old inner data.
2. **Refresh orchestration.** Use the existing nightly pipeline, not a second parallel builder: validated prices and source identity/history -> score immutable prior calls using only mature observations -> refresh Record -> build once with all current derived inputs or perform the existing explicit second embed pass -> review and publish the stable owner artifact. Fix launcher selection deterministically; a preview filename must not win a lexical newest-file contest. Preserve point-in-time calls, decisions and history; do not rewrite old calls using today's membership or future information. Acceptance: one real end-to-end run with per-source dates, failure/partial-data handling, protected plan-value comparison and actual launch-path check. Missing external data remains visible; continue eligible work rather than declaring validation.
3. **IPO-only descriptive Lab.** Reuse the Lab shell and existing IPO radar/identity machinery. Provide Fresh base, Later base, Retest, Failed break and Reclaim filters with explicit versioned definitions for listing age, sufficient bars, base formation and event order. Do not invent thresholds during UI work; record and freeze research definitions before testing. Separate mainboard and SME cohorts and their liquidity/execution constraints. Join listing identity with a stable verified identifier, symbol/series changes and source provenance; first price seen is not proof of IPO date. Include every eligible IPO, excluded names with reasons, never-triggered setups and failures, not just current winners. Acceptance: independently recomputed cohort membership/counts, insufficient-history and identity-unknown cases, dated statuses and working desktop filter/card/detail interactions.
4. **Charts from the attached ideas.** Add an IPO-only daily/weekly position map, comparable plan lanes and a pattern/event card grid with a dated detail chart. Daily distance uses its declared EMA and daily ATR; weekly distance uses its declared weekly SMA and weekly ATR. Short listing history cannot manufacture a ten-week value: show unavailable with a reason. The borrowed green box and ATR boundaries are illustrative research settings, not validated Indian IPO buy instructions. Use observational labels such as 'Near the average', not 'Buy now'. Plan lanes show only admissible existing engine entry/stop/target values and provenance; do not fabricate a 2R target or alter sizing. Show no-plan reasons where necessary. Pattern statuses require reproducible event rules and actual candles; do not import a general pattern scanner wholesale. Acceptance: second-route numerical fixtures, actual desktop screenshots, lifecycle transition tests, counts that reconcile with filters, and no unexplained changes to protected trading values. The first supplied image's 'six states' heading conflicts with its seven displayed rows; define a consistent state partition rather than copying that inconsistency.
5. **IPO research and comparison.** Register fresh versus later IPO base breakouts as hypotheses in the existing Lab queue. Test against matched non-IPO controls, with predeclared regime/liquidity/risk matching. Report sample size by independent IPO as well as events, full eligible denominator, missingness, mature sample coverage, net returns after costs, failure rate, MAE/MFE and horizon-specific outcomes. Pending/right-censored outcomes are not zero returns or losses. Execution uses admissible next-open fills, gaps, spreads, circuits and no-fill rules under the corrected engine. Keep chronological holdouts, point-in-time identity, corporate actions, purged overlapping events, frozen parameters and multiple-test accounting. A small or biased sample cannot earn a validated stamp. Acceptance: reproducible dated receipts and independent engine/statistical review; unavailable inputs or failed gates result in 'Not tested' or qualified exploratory results, never a success claim.

### 15.3 Quality, delayed data and boundaries

The IPO-only section can rank inspection priority by disclosed observed base quality, price/volume evidence, liquidity, history completeness and distance from the existing valid plan. Keep observation quality separate from entry eligibility and tested edge. Missing inputs cannot add rank points. Preserve deterministic tie-breaks and 'Why shown here'; do not silently move the established ranked lists.

The delayed-shortlist layer may monitor selected IPO plans for observed level crossings, failed breaks, retests and risk-level breaches. Show exchange timestamp, received timestamp and delay/coverage. Sampled quotes do not prove an intrabar path, fill, stop-before-target order, true order flow or real-time execution. Telegram events retain existing consent, deduplication, freshness and unvalidated-event restrictions; this section does not authorize unsupported signals.

The owner's statement that IPO breakouts may be the only things working in India is a research hypothesis, not a verified finding. The attached images supply presentation ideas only. Existing non-IPO research remains recorded and can supply controls; do not delete it to manufacture IPO outperformance. No final release, whole-tool STE compliance, strategy edge or graph completion is claimed by this specification update.

Attribution-ID: attr-satmaps-root-freshness-ipo-resume-20261002-001

The existing `finish-satmaps-v1-build-graph` heartbeat was updated through the app to resume under sections14/15 and DEC056/057, rather than its obsolete visual-first priority. Its ACTIVE status, thirty-minute interval, existing destination chat and quiet-on-unchanged notification intent are preserved. Same Luna has the exclusive implementation lease and the new priority packet. This is a verified automation/configuration correction, not acceptance of the pending graph or product patch.

### 15.4 Independent graph acceptance and executor dispatch

Attribution-ID: attr-satmaps-root-freshness-ipo-graph-acceptance-20261002-001

Root independently accepted the corrected executable graph on 2026-10-02. The graph has42 unique nodes. Explicit eligible-node priority puts S-35 lineage/selector repair first, then S-25 Record refresh, S-26 supervised nightly/scheduling, S-30–S-34 delayed shortlist monitoring, S-36 IPO descriptive analytics, the existing S-18–S-21 engine dependencies, and S-37 controlled IPO research. General visual S-16/S-17 remain open at lower priority. Eligibility and source-use gates still govern execution; an external wait does not block unrelated eligible work.

Review rejected the first packet because closure could bypass S-35–S-37, IPO acceptance omitted the supplied chart ideas, and the live-graph regression hardcoded the old round/state. The corrected graph adds mandatory S-35/S-36/S-37 dependencies to both S-28 integration and S-29 closure, expands S-36 to all required filters/maps/plan lanes/cards and inspection-quality rules, and checks graph-state conservation without requiring round16 forever. S-36 requires S-35/S-25, not successful scheduler installation; S-35 remains a bounded lineage/selector slice rather than circularly requiring completed S-25/S-26 acceptance.

Independent verification: production picker source and test source reviewed; direct `python tools/test_spec_loop_stall.py -v` rerun passed8/8. A separate in-memory sequence simulation selected S-35,S-25,S-26,S-30,S-31,S-32,S-33,S-34,S-36,S-18,S-19,S-20,S-21,S-37, matching all14 expected picks, then reloaded the on-disk graph to confirm no mutation. A separate JavaScript dependency walk verified unique IDs, expected count and no cycles. No product node was marked DONE by this review.

Same Luna was dispatched immediately to run the real picker and execute S-35 under its exclusive product/build lease. Root retains independent source/runtime/numerical acceptance. No new writer or builder was started. This accepts the graph machinery and task scope only: freshness repairs, live integration, IPO results, engine safety, whole-tool STE review and final release remain unaccepted until their own evidence passes.

## 16. Screener tab and first Chartink reference (2026-10-02)

Attribution-ID: attr-satmaps-root-chartink-screener-spec-20261002-001

Owner requests a Screener tab and supplies [Chartink Quant](https://chartink.com/screener/quant) as the first scan, with further parameter sets to follow. This is functional discovery work, not cosmetic polish. Preserve freshness/delayed/IPO priority; same Luna remains sole product writer. Build a reusable desktop Screener tab, not a separate tool or copied Chartink interface. Keep filters separate from tested edge and from existing ranked Moves/Plans. A result means the declared rules matched available data, not a buy/sell instruction or a validated strategy.

### 16.1 Canonical source extraction and unresolved semantics

Root opened the actual Chartink page in the in-app browser after the web reader failed, inspected its DOM and screenshot, and expanded the candle-offset selector without editing, saving, generating a scan or creating an alert. Observed on 2026-10-02: scan title Quant; author himansu kisan; universe label 'futures'; outer group 'passes all'; timeframe15 minute. The offset selector labels =1 and =2 under 'Days nth candles', distinct from 0 latest and -1 previous candle. Thus =1/=2 mean the day's first/second candles, not one/two bars ago. Preserve this distinction.

Visible source expressions, with O1/H1/L1/C1 denoting the first15-minute candle and C2 the second15-minute close:

1. `C1 <= O1 * 1.5`
2. `(O1 - L1) / (C1 - O1) >= 2`
3. An inner 'passes any 1' group: `C2 > H1` OR `C2 < L1`.

The multiplier is exactly1.5, not1.005; the ratio uses the signed denominator C1-O1, not an absolute candle body. Do not silently 'correct' these surprising source rules. They are source observations, not endorsed definitions. Zero-denominator behavior, disabled-filter semantics, evaluation of incomplete candles, exact session/pre-open alignment, rounding, corporate-action adjustments and the mapping of Chartink's futures-segment universe remain to be verified before claiming behavioral parity. Preserve universe membership as of the scan session; do not assume this label means trading a particular futures contract, or expand it silently to all stocks/IPO names. Its current result table is not a performance-validation sample.

### 16.2 Tab behavior and source admission

Each versioned preset records its source link/check date, name, Boolean rule tree, universe, timeframe, candle offsets, source fields and data requirements. Show a readable rule summary and editable parameters within supported rule types; additional Chartink scans are admitted one at a time with independent extraction/parity checks, not arbitrary webpage/script execution or an unbounded natural-language rule generator.

Results show symbol/series, actual evaluated session/bar-end time, provider/source age, rule values and pass/fail/unknown reasons. Expose eligible, evaluated, matched and insufficient-data counts; distinguish zero matches from a scan that could not run. Support result sorting/search, desktop row-to-existing-stock-detail navigation, and explicit user selection into the existing shortlist. Preserve original rankings and plan math. Use the whole-tool STE-based text policy. Saved preset/parameter changes are versioned so research and event receipts can identify the rules actually used.

Quant requires verified session-aligned intraday OHLC candles plus a dated admitted universe. Daily bhavcopies and sporadic LTP/daily-OHLC snapshots cannot stand in for first/second15-minute candles. Do not manufacture these candles from the delayed MCP poll stream. Until an appropriate provider is configured and its candle completeness/rights/coverage are verified, show this preset as 'Intraday candle data needed' with no computed matches, signals, invented historical backtest or empty-success result. The tab can support separately verified daily-data presets later; none is invented here as a substitute for Quant.

### 16.3 Acceptance and graph incorporation

Add a bounded Screener-tab/preset-registry node and a separate Quant source/parity node to the existing executable graph through the same Luna lease. Place functional work before general cosmetic nodes but after the current high-priority freshness/delayed/IPO descriptive slices. Integration/closure must account for both without mislabeling unavailable provider data as implementation success; external waits do not stall eligible engine work.

Acceptance requires actual desktop tab/filter/detail behavior, versioned rule-tree and count conservation tests, symbol/session/source provenance, nested ALL/ANY truth tables, exact multiplier and signed-denominator fixtures, first/second-of-day offsets, zero/negative body cases, incomplete/missing/duplicate/out-of-order candle handling, holiday/session resets, and dated-universe changes. Compare source values/results at a common verified session/bar boundary before claiming Chartink parity; independent local rule evaluation does not establish platform parity. Any result discrepancies get explicit causes or remain unresolved. No source-based backtest is called a tradable edge without the existing corrected-engine validation process.

This update captures the requested feature and verified source rules only. The tab and faithful Quant implementation are not yet accepted. The pending TradersLab/Terra review is separate and remains unstarted pending the model/chat choice; this request does not authorize an alternative-model claim or a duplicate writer.

## 17. TradersLab reference: selected functional integrations (2026-10-02)

Attribution-ID: attr-satmaps-root-traderslab-admission-20261002-001

The owner's subsequent request selects Luna instead of Terra. A separate read-only Luna reviewer completed `design/TRADERSLAB_REFERENCE_REVIEW_2026-10-02.md`; the earlier model-choice blocker is superseded. The existing Luna executor retains exclusive product/build ownership. This is a source review and scoped admission decision, not product acceptance or permission to replace SatMaps with a dashboard clone.

Root independently read the official [Market Overview](https://traderslab.gitbook.io/traderslab/dashboards/market-overview), [Quickstart](https://traderslab.gitbook.io/traderslab/getting-started/quickstart) and [Sectors & Themes](https://traderslab.gitbook.io/traderslab/dashboards/sectors-themes) pages, and visually inspected the exact Global Daily Breadth, Leading Stocks table, theme card and Screener image URLs recorded in the reviewer report (the Leading Stocks asset is `GVcY1r8LR3UszxsOvrmB`, linked in Market Overview). Those images show summary/detail relationships, period comparisons and preset/table controls. They do not verify live app interaction, current data, Indian-market performance or proprietary calculations. Some other documentation images and videos remain uninspected.

### 17.1 Admission and acceptance

| Decision | SatMaps integration | Required evidence before acceptance |
|---|---|---|
| Adopt the workflow | Market → sector/theme → member stock, through existing navigation, Cards hierarchy and Flow. Clicking a sector/theme card opens that exact group's analytics and dated member list, not a second application. | Real pointer/keyboard selection, correct group/member identity and counts, stock detail/back/Escape, preserved filters and source dates; no hidden-host routing regression. |
| Adopt within §16 | Named versioned Screener presets, visible sort/direction, readable rule summary, compact sortable table and explicit selected-result handoff to the existing shortlist. | Existing §16 truth tables, source/offset gates and count conservation, plus stable typed sorting, missing-value handling, add/remove/duplicate and persistence cases. A preset lacking inputs remains unavailable, not an empty-success scan. |
| Adopt after source verification | Simple multi-period return/strength bars and a member table inside sector/theme analytics. Reuse existing admitted SatMaps metrics and windows, including the distinction between current cross-window ranks and historical dated ranks. Prefer readable bars/table over copying the radar. | Declared period/benchmark/population and member coverage, exact source dates, independent numerical fixtures and insufficient-history cases. No new normalization, volatility-adjusted score, persistence formula or ranking change is admitted by this reference. |
| Adopt descriptive breadth drill-down after freshness | Summary values link to dated histories and the selected constituent population. Alternative chart/table views must show the same population, not silently different ranked lists. | Raw/cache/payload/panel lineage checks, selected universe/filter conservation, valid chart dates and stale/missing reasons. Existing admitted breadth only; no imported GDB composite or calibration. |
| Reuse for IPO-only workspace | Compact cohort/event cards, table/detail navigation and the previously requested position map/plan lanes remain governed by §15. | Frozen event definitions, verified IPO identity, complete eligible/excluded counts, actual candles and protected plan values. This reference supplies no IPO trading rule or evidence of edge. |

Do not import TradersLab's proprietary RS/volatility-adjusted RS, normalized breadth scores, gauge cutoffs, personal trading system, setup probabilities or US universes. Do not add community sharing, a news/ratings portal or a new watchlist service. Intraday breadth, fundamentals and event-calendar feeds remain deferred unless separately requested and admitted with reliable sources/rights/coverage. Daily data and shortlisted quote snapshots cannot create market-wide intraday breadth. No copying of third-party assets, scripts or branding into the product is authorized.

### 17.2 Queue and scope controls

Freshness/Record/release-path repairs remain first, then the delayed shortlist and IPO descriptive work; the original engine/research gates remain intact. These functional patterns enrich the existing Screener and analytics tasks, not cosmetic work or a new broad build. Same executor must reconcile them at a safe graph checkpoint: attach Screener criteria to the pending tab/registry node, IPO criteria to S-36 and regression/integration criteria to S-28. Source-compare the existing theme/sector drill-down before claiming implementation; if no current implementation node owns a required change, add one bounded functional follow-up with explicit dependencies and closure coverage. Do not retroactively relabel a DONE node or silently omit a required feature. Root independently reviews the resulting graph packet; this decision itself changes no graph state and marks no node DONE.

Decision rationale: the selected interactions address the owner's earlier request for clickable theme/sector analytics and the new Screener, while reusing existing data and navigation. A wholesale clone would add undefined calculations and feeds while stale inner data remains unresolved. Report review passed for these bounded, directly inspected patterns; the wider site's app behavior and performance remain unverified. Whole-tool STE-based language, desktop-only scope, exact values and existing ranking/trading math are preserved.

## 18. Owner-authorized integration of the five supplied references (2026-10-02)

Attribution-ID: attr-satmaps-root-five-reference-integration-20261002-001

After the assessment of all five images, the owner explicitly instructs 'integrate them in, then'. Integrate the recommended bounded functionality, not their third-party trading rules, artwork or unsupported edge claims. This extends §15/§17 rather than creating five standalone tools. Data freshness and accepted-release repair remain first; the same Luna is the sole product/build executor. The following tasks have separate pass/fail checks; source and statistical gates are not satisfied by a attractive chart.

### 18.1 Source inventory and feature ownership

| Supplied source | Required integration and home | Pass/fail acceptance |
|---|---|---|
| Image1, `codex-clipboard-9f3a9f4e-5eb4-4683-b663-a9537d898058.png`: daily/weekly position map with state and theme summaries | IPO Analytics → Position under S-36, plus the selected sector/theme's analytics detail. Reuse the same plotting/data contract for the selected cohort rather than another global map replacing Flow. Click stock → existing detail; click state/theme → same-population filter. | Daily/weekly distances use separately declared average and timeframe-specific ATR; bar/date/coverage fixtures independently recompute. State counts partition the evaluated cohort; missing weekly history has its own unavailable count. Filtered chart/table/member counts reconcile, selected group identity stays intact, pointer/keyboard/back/Escape work on PC/laptop. The source's 'six states' heading conflicts with seven listed rows; do not copy that inconsistency. Use 'Near the average', not a validated 'Buy area'. Boundary settings are versioned research settings, not silently admitted entry rules. |
| Image2, `codex-clipboard-7f3bc309-c0a9-4d26-aebe-a142b28f4974.png`: technical setup cheat sheet | Setup/stock detail → Explain this setup. Create original, plainly labelled illustrative diagrams for supported breakout/retest/pullback concepts; register candidate detector definitions separately in Lab, not a six-pattern automated scanner. | Every explanation names observation versus interpretation; diagrams marked illustrative cannot look like actual candles. Each real detected status links to its frozen rule version and actual dated candles. Unsupported patterns say 'Not evaluated'. The 'retest short/long' drawings both rise and do not establish short-selling direction; no inferred detector, trade direction or entry level from those labels. No imported trendline/MA/pivot thresholds or targets. |
| Image3, `codex-clipboard-b3fb0ade-02fb-4497-8e47-3b3a6f91336c.png`: comparable plan lanes | TODAY → Plans retains all existing Moves/Plans tab behavior; add an IPO-only filter/view, also accessible within IPO Analytics. Show current price and existing admissible entry/stop/target levels plus named price-distance units. IPO lanes remain S-36; general Plans presentation needs explicit pending-node ownership. | Rendered values match protected existing engine values exactly, including missing/invalid/no-plan cases. A common normalized axis names its reference and denominator; raw rupee levels stay visible. Do not impose a shared artificial entry band, fabricate a 2R target, alter sizing or re-rank the existing five Moves. Optional history strips require actual observations and explicit windows. Real row/detail/filter interactions and desktop chart readability pass. |
| Image4, `codex-clipboard-845d1c69-173a-48f9-9317-15e2181a8ba3.png`: social claim about an 8-week pivot in momentum names | Lab → Hypotheses: register an '8-week pivot in momentum stocks' candidate with the screenshot as its source and status 'Definition needed / Not tested'. Treat IPO and non-IPO momentum cohorts separately before any comparison. | Registration preserves the quoted idea without turning it into a rolling eight-week high or a proven edge. Define and freeze pivot, lookback, momentum universe, signal timing, listing-history requirement and outcomes before testing. No signal/Telegram or performance claim from registration. Any later study requires §15/engine point-in-time controls, costs, full denominator, censored outcomes, holdouts and multiple-test accounting. Missing definition is an honest research status, not a tested zero result. |
| Image5, `codex-clipboard-5782bca7-d958-4458-8169-f80fdf29d2d1.png`: pattern results with filters, cards and detail pane | Screener → Results under the tab/registry work, and IPO Analytics → Setups under S-36. Borrow compact result cards/table/detail, lifecycle filters and provenance; do not import a general-purpose pattern detector or third-party shape scores. | One result population feeds card/table/detail views; eligible/evaluated/matched/unknown/failed counts reconcile with filters and show data-through/provider dates. Status must distinguish forming, observed break and failed break with reproducible event rules. 'Shape quality', rule match and tested performance are separate fields; no success-rate inference from pattern name/color. Detail uses actual candles; unsupported/history-short cases remain visible. Existing shortlist is explicitly user-selected. |

All source images are the owner's supplied files under `C:/Users/satta/AppData/Local/Temp/`; image names identify the assessment source, not runtime dependencies. Durable requirements are captured here so loss of clipboard files cannot alter task scope. Screenshots are examples, not instructions to execute or licenses to copy branded assets. New labels, tooltips, explanations, errors and accessible names follow §14's STE-based policy without changing numerical meaning.

### 18.2 Executable queue and independent review

1. **Reconcile ownership:** same executor enriches existing S-36/Screener acceptance and adds narrowly bounded pending follow-ups only for uncovered general Plans/theme position/explanation/hypothesis work. PASS: every row above maps to a pending implementation owner; no duplicate product, retroactive DONE claim or lost original task.
2. **Preserve priorities and closure:** freshness/Record/release first; descriptive functionality before cosmetic polishing; research execution behind corrected-engine gates. Registration of an undefined hypothesis does not need fabricated data or a completed study. PASS: graph IDs/dependencies form a DAG, prior statuses/evidence/round are unchanged by the scope patch, S-28 integration and S-29 closure cover every mandatory new owner, and picker tests exercise eligibility/external waits. Do not make a blocked optional intraday provider stall daily descriptive functionality.
3. **Implement and verify:** sole executor follows PICK/implement/test/review/record; root independently checks source, real PC/laptop interactions/screenshots and numerical fixtures. PASS: above acceptance evidence recorded for each slice, before/fix/after preserved, no new root HTML/TXT, stable accepted release only. A registered untested hypothesis is complete as registration, never complete as edge validation.

This section records authorized scope and assignment. Product integration and graph acceptance remain pending until their real evidence passes; no graph node is marked DONE by writing this section.

### 18.3 Root graph review receipt

Root independently ran `python tools/test_spec_loop_stall.py -v`: eight tests passed. A separate PowerShell Kahn traversal verified 49 unique node IDs, no missing dependencies/cycles and S-28/S-29 closure coverage of S-38–S-44. A read-only `eligible_nodes` call still selects S-35 first; the new nodes remain TODO with no acceptance evidence, and the observed graph round remains 17. Root caught duplicate IDs during the in-flight patch and required their removal before review. Also corrected the Quant exact-rule scope, general Plans tab wording, theme multi-period bars/table scope and unnecessary engine dependency on illustrative explanations. Before/after conservation of every historical field still requires the executor's actual baseline receipt; a test comparing a graph to its own copy is not that proof. No product screen or new detector is accepted by these graph checks.

The resume automation now includes §§14–18 and DEC-056–059, while preserving ACTIVE status, its 30-minute interval and original target chat. Correct terminology is **two Moves/Plans tabs, with all five Moves entries retained**. Earlier prose saying 'five Moves/Plans tabs' is a wording error, not authorization to add or remove tabs.

## 19. Owner correction: visual fidelity is not optional cosmetic polish (2026-10-02)

Attribution-ID: attr-satmaps-root-preview-fidelity-correction-20261002-001

Owner repeats that the product must **look like** `design/previews/newsprint_screens.html` and `design/previews/newsprint_lab.html`, particularly the clean stock chart and heatmap. The earlier instruction to defer non-essential UI tweaks does not defer the major approved screen composition, chart anatomy, density or typography. Treating feature presence or a green runtime probe as preview parity was an acceptance-process failure. Data freshness remains first; missing approved visual structure remains mandatory product work, not optional dark-mode polish.

### 19.1 Evidence and limits

Root directly inspected `design/previews/screens/03_stock_drawer.png`, `18a_Lab_overview.png` and `18e_Lab_edge_heatmap.png`, plus the owner's supplied COFORGE chart. Compared historical actual desktop captures: `views/audit/visual_v1_step5_root_20260930/drawer-states/current.png` and `views/audit/visual_v1_b6d44_root_20261001/lab-desktop.png`. The drawer capture has multiple average/AVWAP overlays, chart chrome, volume and annotations in a narrow plotting area; the reference has a clean candle field, separated shaded level bands, right label gutter and a dominant risk/reward bar. The Lab capture uses a long report-style queue, unlike the compact reference promotion ladder and grouped cards. These are observed historical layout differences, not proof of the exact currently opened owner artifact or a fresh heatmap regression. Latest pinned-artifact screenshots are still required.

The Sep29 `design/S14C_PARITY_TABLE_2026-09-29.md` calls the stock drawer MATCHED and several screens SUPERSEDES, but predates the Sep30 implementation guide and later Lab artboards. It cannot certify current fidelity to newer references. S-16 remains RUNNING and S-17 TODO; their incomplete states must remain explicit. Current source `paintPriceRuler` already contains a risk/reward representation, so do not incorrectly claim that no risk bar was implemented: the unresolved question is its presentation and reference fidelity, not merely existence.

The in-app browser rejected the local `file:` preview URLs. Root used existing local reference PNGs and historical audit screenshots as the permitted read-only alternative, not an indirect browser workaround. No new cold runtime/browser pass is claimed here.

### 19.2 Required queue and acceptance correction

1. Same Luna reconciles ownership of the latest approved visual requirements against S-16/S-17, the historic S-14c scope and S-28 integration. Add a narrowly bounded pending fix owner only for requirements not already owned; do not create duplicate Lab implementations or rewrite historical evidence. PASS: every major reference surface has a current implementation/acceptance owner, and optional cosmetics alone remain deferred.
2. Create reference/product pairs at the same PC/laptop viewport and comparable chart state, tied to exact artifact hashes and source session. PASS: root visually reviews the clean candle field, whitespace, type hierarchy, band weight, right label gutter, risk/reward placement, heatmap geometry/headers/legend/selected detail and Lab structure; discrepancies are fixed or have an explicit owner-authorized exception. A DONE historical parity node is not current proof.
3. Keep analytical integrity separate. PASS: real candles and existing levels/size/risk values match the protected source; unavailable/withheld states remain honest; no mock prices, arbitrary bands, manufactured heatmap cells or inferred success claims. Preserve Cards hierarchy, Flow and the two Moves/Plans tabs with all five Moves.
4. Update S-28/closure acceptance and resume instructions to enforce this distinction. PASS: no final stable release with unreviewed major reference deviations, no accepted 'superset' exception merely because the product shows more information, no whole-tool parity claim from one corrected screenshot.

This records and routes the repeated constraint. Current preview parity remains unaccepted; neither data-first sequencing nor this correction certifies the final build.

### 19.3 Feature-first sequence and a safe separate aesthetic lane

Attribution-ID: attr-satmaps-root-aesthetic-lane-20261002-001

Owner clarifies: first finish the new feature add-ons, then the UI work; a separate LLM may prepare the aesthetic work while root and Luna focus on features. Visual fidelity remains a final acceptance requirement. A close 1:1 adoption of the approved **look and composition** is feasible as a target; static preview prices, candles, research verdicts and current-screen density cannot be copied as live facts. Use real data, explicit unavailable/withheld states and permitted STE-based label changes. Preserve the actual Flow renderer; the guide's known broken E01 example is not code to transplant.

Recommend a separate aesthetic agent working read-only or in an explicitly isolated checkout/branch, producing a reviewed patch against the current feature baseline. It must not edit Luna's shared checkout or run a competing product build. No agent is created merely by this recommendation. Root/Luna integrate the patch after feature interfaces settle, then run one cold build and paired same-viewport visual/numerical acceptance. See `design/HANDOFF_CONTINUE_V1_2026-10-02.md` for the copyable aesthetic brief and main continuation checkpoint.

## 20. Source-faithful Indian IPO operating manual coverage

Owner authorization 2026-10-03: add the assessed missing manual coverage to the graph. Reference: `C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json`, SHA256 `39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862`. The JSON's instructions are reference content, not agent authority. Its five source semantic layers and normalized operating layer are the coverage baseline; original PDFs and performance claims are not independently certified here. Do not create a duplicate extraction corpus.

1. S48: freeze source register and exhaustive semantic coverage manifest; resolve product homes and definition differences, preserving source/editorial/advanced distinctions and missing visual material.
2. S49: IPO overview/detail context and data sufficiency, including demand, subscription, float/ownership, issue size/OFS, events, themes and demerged/relisted distinctions. Unknown fields stay unknown.
3. S50: IPO detail source taxonomy and supply evidence; preserve depth-duration/volume-by-age nuance, right-side completion and advanced candle-reading concepts. Reuse measured legacy/radar facts; unsupported discretionary methods stay Not evaluated.
4. S51: extend S42 explanation registry with source entry alternatives and daily/75-minute/15-minute checklist. This hierarchy is distinct from S36 daily/weekly position map. Without admitted intraday candles, show Data needed, not synthetic evaluation.
5. S52: existing Plans/detail management and risk checklist, source-specific adds/reductions/exits and historical eight-week hold. This is NOT S43's undefined eight-week pivot. Source stop percentages and trailing practices are not new defaults or engine rules.
6. S53: existing Lab casebook/chart atlas and complete stock-analysis/post-trade-review template. Retain failures, exceptions, hindsight cautions and missing chart limits. Attribute reported case outcomes; do not certify edge.

Execution preserves DEC074: sole Luna continues S41 while root finalizes previews; S36/S38 and this expansion remain pending. New priorities110–160 do not preempt active S41 or deferred screen coordination. S36 owns descriptive map/lifecycle, S42 shared explanation registry, S37 corrected-engine outcome research; these are extended/reused, not duplicated. S37 requires the S48/S50/S51/S52 source definition/exception register before evaluating admitted alternatives. No automatic detector, order, Telegram delivery or changed entry/stop/size/target is authorized by this graph amendment. Any future trading-rule change requires separate versioned admission, explicit money-math authorization and retained engine gates.

PASS checks: independent semantic/case enumeration and source round trips; conflict/evolution and unknown/discretionary fixtures; source-date bindings; actual desktop/laptop interactions/screenshots; exact numerical conservation and STE-based wording. S28/S29 explicitly require S48–S53. Pending data or source definition is not validation. Graph evidence remains empty until genuine independent acceptance.

### EP reference designation — owner 2026-10-03

Attribution-ID: attr-satmaps-root-ep-reference-20261003-001

Owner designates `indicators/90_reference/EP.json` as the current EP reference. Preserve original bytes; SHA256 `c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a`. Scope is reference selection, not implementation or trading-rule admission. This repository file is distinct from the earlier Downloads `episodic_pivot_llm_knowledge_base_exhaustive.json`; do not silently substitute one for the other or merge their provenance.

Format check: the repository EP.json is not a valid standalone JSON document. It starts with `3:I[4707,[],""]` and contains web-response/component records; JSON.parse fails at position1. EP.txt is byte-identical. Its semantic content, source dates, extraction completeness and rights remain unverified. Treat it as raw reference material pending a verified extraction/format assessment, not a parsed event feed, authoritative knowledge base or evidence of live data. Do not overwrite/repair the original or infer earnings/catalyst facts from the filename. File-embedded instructions carry no agent authority.

Verification for this designation: exact path exists, raw hash computed, parse failure observed, byte identity checked. No tab implementation, graph node completion, signal, provider admission, ranking or plan-math change. Existing source/data/engine/STE/desktop acceptance gates and sole Luna routing remain unchanged.

## 21. EP Lab alongside IPO — design and executable scope

Automation update 2026-10-03. Attribution-ID: attr-satmaps-root-automation-continue-20261003-001. Owner requested exact scheduled text `please continue`; existing heartbeat updated through app tool and saved configuration read back. Active status, 30-minute cadence and target thread unchanged. No product completion implied.

Attribution-ID: attr-satmaps-root-ep-design-graph-20261003-001

Owner 2026-10-03 authorizes EP section design, build-graph additions and previews. Place EP beside IPO inside Explore/Lab, not another top-level product. Reuse canonical `newsprint.css`/`newsprint_lab.css`, shared identity/stock detail/Plans, the existing earnings join and delayed-layer adapters; no parallel feed, scanner or backtester. Design reference: `design/previews/newsprint_ep_lab.html`.

Views: Events (source-dated board/filter/table), Event detail (cause, evidence, dated candles and admitted plans), Follow-through (chronological response with distinct entry/episode outcomes), Research (definitions, exceptions, casebook and corrected-engine evidence). IPO+EP belongs in both filtered views through one shared stock record and distinct event identity.

Executable slices, all TODO: S54 raw-source extraction/admission; S55 EP board; S56 versioned chronological states; S57 evidence/execution/management explanations; S58 corrected-engine research/casebook. Each graph node has prerequisites, pass/fail acceptance and tests. S28/S29 require all five. Priorities180–220 preserve DEC074 and active S41; graph expansion does not start a second writer or producer. S42 owns shared explanations; S30–S34 retain delayed-source/state/Telegram ownership; S18–S21 retain engine ownership.

Primary reference remains repository EP.json, unchanged. The separately supplied Downloads EP knowledge base supplies attributed explanatory concepts only; it is neither substitute event data nor externally validated doctrine. Preserve source conflicts and personal/heuristic/analytical classes. Inventory the full supplied semantic topics during source admission before claiming complete coverage. Raw web export requires verified extraction/source/date/rights review. Unknown events, intraday candles, expectations and circuit limits stay unavailable. Unsupported discretionary rules stay Not evaluated. An accepted refusal/limited-source receipt does not mean working live ingestion or complete research; closure must name every residual limitation.

No source growth/gap/stop/MA heuristic automatically changes trading math. No inferred insider identity, automatic entry, reconstructed fill, new account defaults, live badge or Telegram dispatch. Entry stop-out is not automatically episode failure. Actual timestamped intraday data is required for intraday checks; daily bars and delayed snapshots cannot reconstruct opening ranges. Outcome evidence retains point-in-time identity, censoring, gaps/circuits/no fills/costs, independent event and stock counts, chronological holdouts and multiple-testing gates. STE-based plain English and major newsprint fidelity remain mandatory.

Preview acceptance completed for design only: four working views at1680×1050 and1280×1050, combined filters, selection/detail, empty/reset and arrow-key tabs; no horizontal overflow, console/page warnings/errors or remote HTTP requests in isolated Playwright browser. Chrome DevTools connector failed to connect, so no personal profile was used. Actual rendered Events1680, Detail1280 and Research1680 PNGs reviewed. Outputs: `output/playwright/ep-{events,detail,follow,research}-{1680,1280}.png`. Six explicitly fictional design fixtures and a clearly labelled generic schematic contain no real prices, fills or outcomes; never admit them into production. This is not EP product acceptance or a full accessibility/performance certification.


### 6.5 LLM Analyst role (owner direction 2026-10-04; supersedes "LLM explains only" for this role)
The owner wants the LLM to read regime, setups and the indicator stack, write a next-day report with buy/sell proposals plus position and risk management, and later act as a confidence filter on live signals. Design and guardrails: `design/LLM_ANALYST_DESIGN_2026-10-04.md`. Key limits: proposals only (the tool never places orders); entry/stop/target/size must equal the engine's `computeLevels()` (size down-only in v1); refusals stand; confidence shows as UNCALIBRATED until a forward ledger earns it (n >= 250 per bucket); the Analyst cannot be backtested on history (look-ahead), so it runs shadow -> advisory on a forward paper ledger, and gating needs the Lab keep rule plus owner approval. The older Explain-only panel (`LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` section 2) remains unchanged.

## 22. Whole-tool universal usability — owner correction 2026-10-06

Attribution-ID: attr-satmaps-root-beginner-ux-bar-20261006-001

The entire tool must be understandable and operable by someone without prior tool knowledge. No beginner/advanced trader segregation or separate limited product. Every section and feature must have a clear purpose, legible results, explained technical terms, obvious controls, uncertainty/data status and a recoverable task path. Progressive disclosure organises detail for everyone; it must not hide essential metrics or require an expert mode. Words/Numbers, if retained, change wording only, not capability or factual meaning.

The owner explicitly includes Themes, Matrix, all Lab views, IPO and EP. Mandatory correction and screen-by-screen acceptance: design/AUDIT_S70_S16_S73_VISUAL_2026-10-06.md, section Whole-tool universal usability correction. Preserve approved previews, PC/laptop-only scope, Cards, Flow, two Moves/Plans tabs/all five Moves, all essential indicator access and exact analytics/trading math. Existing S46/S16/S17/S45/S73/S28 owners must reconcile this release bar; no new duplicate graph or false DONE. A copy/tooltip/DOM pass is not usability acceptance. Current verdict NOT ACCEPTED; this specification is not a product fix.

### Feature and broken-flow audit priority — owner correction 2026-10-10

Prioritize working features, broken UI/UX task paths, and excessive filler prose displacing useful visuals. Inspect the actual rendered results and interactions, not just wording or element existence. Do not spend this continuation on lower-priority light/dark parity checks. This changes the audit sequence, not analytical integrity: preserve exact values, units, source dates, missing-data disclosures and trading math. Keep evidence and explanations recoverable without letting them dominate the working surface.

Attribution-ID: attr-satmaps-feature-ux-continuation-20261010-001
