# LLM as analyst: next-day briefing with buy/sell proposals and risk management, later a confidence filter on live signals (design, 2026-10-04)

Attribution-ID: attr-satmaps-llm-analyst-design-20261004-001
Owner direction (2026-10-04): the LLM should "look at the regime data, the chart setups, with the indicator stack, apply its technical analysis skills, share a report and buy/sell along with position and risk management, for next day accordingly... and later when live data is added, it can act as a filter when a buy/sell signal is generated to give its confidence level of the call".

## 0. What this changes in the spec (read first)
`TECHNICAL_SPEC_CURRENT_AND_FUTURE_2026-10-04.md` §1/§8 says: "prices and rules produce the numbers; an LLM explains them … does not calculate or authorize trades", and `LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` §2.5 forbids entries, stops, sizes and confidence in the assistant panel. **This owner direction supersedes that boundary for a new, separate role: the Analyst.** The old "Explain" panel stays as is (explain-only). The Analyst is a second role with its own surface, its own ledger and its own guardrails. Record this reversal in the consolidated spec before building.

Honest constraints that shape the design (they are not objections; they are why the guardrails below exist):
1. **No validated edge underneath.** The engine audit still says NOT SAFE. An Analyst adds judgement on top of signals whose expectancy is unproven. Its output is a *proposal*, never a measured edge.
2. **An LLM's "confidence" is not a probability.** It becomes a displayed number only after a forward ledger proves it is calibrated (§5). Until then it shows as "uncalibrated".
3. **The Analyst cannot be backtested on 16 years of history.** The model has seen that history (look-ahead contamination). The only honest test is a forward, logged paper trail from now on.
4. Models drift and vary run to run. Pin the model id and prompt version; a change resets the calibration.

## 1. The Analyst role in one paragraph
After the nightly build, the Analyst reads a frozen **Briefing pack** (regime, breadth, themes, the engine's candidate list with levels, the indicator stack per candidate, optionally rendered chart images, and aggregate risk state), applies technical analysis, and returns a structured **Analyst report**: a market read, a ranked shortlist of next-day proposals (BUY / WATCH / SKIP) each tied to evidence, position-review verdicts for open positions, and a risk budget for tomorrow. A deterministic **validator** clamps everything to the engine's levels and the owner's risk rules. The owner accepts or ignores each proposal; accepting writes a frozen plan snapshot to the journal/watchlist. **The tool never places orders.**

## 2. Inputs: the Briefing pack (deterministic, hashed)
| Block | Content | Source |
|---|---|---|
| Regime | BULL/CHOP/BEAR + since date, MBI six columns + day colour, McClellan/thrust, participation, cycle day | existing payload |
| Themes | top and bottom themes, burst/state, rank change | existing payload |
| Candidates (≤ 25) | the engine's own candidates: Moves strip names, setups with `planFor()` result (entry style, entry, stop, target, shares, risk ₹, refusal reason if withheld), identifiers (IPO/EP/E) | existing engine |
| Indicator stack per candidate | RS63, c7/c21/c63/c126, Stage + duration, ATR% and extension bands, TI65, reliability, 21-DMA structure state and buyable zone, RMV/coil, burst/volume/dry-up, delivery, liquidity, `setupAge` — each with its as-of date and `unknown` where absent | builder fields (shadow fields flagged as shadow) |
| Chart | last 120 daily candles (structured OHLCV) and optionally a rendered PNG of the drawer chart with bands | candle store |
| Risk state | capital, risk % rule, open heat, number of open positions, new-trade budget remaining — **aggregate numbers**; position-level detail only for a local model or with explicit owner opt-in | journal |
| Lab status | NOT SAFE flag, which features are shadow, which exits are admitted | Lab ledger |
The pack carries a context hash. Chart images and numbers in it are the *only* facts the Analyst may cite.

## 3. Outputs: the Analyst report (structured, then rendered)
1. **Market read:** 3–5 sentences citing regime/breadth facts with evidence ids; a posture: `Press · Normal · Selective · Defensive · Cash`; explicit "do nothing" is a valid posture.
2. **Proposals (ranked, ≤ 5):** per candidate: action `BUY / WATCH / SKIP`; the **engine** entry style (E1/E2/E3), entry, stop, target and shares taken from `planFor()`; optional **size multiplier** ∈ [0, 1] (down-scaling only in v1); thesis (≤ 3 bullets, each cited); invalidation (a level from the plan); what would change the view; timing note (`wait for pullback`, `approaching level`); a **conflict line** when the engine's rank and the Analyst disagree and why.
3. **Positions** (held names): `HOLD / TRAIL / TRIM / EXIT` per the owner's *existing* exit policy, with the rule that triggered it; the Analyst may flag deterioration but may not move a stop **down** or add size.
4. **Risk budget for tomorrow:** max new trades, total new risk ₹ / % of capital, heat after proposals, correlated-name warning (same theme ≤ 2).
5. **Watch triggers:** the alerts to arm tomorrow (level, direction), feeding the Watchlist/observation layer when it exists.
6. **Confidence:** a field that exists in the schema but renders as `UNCALIBRATED` until §5 clears it.

## 4. The validator (hard rules; any violation withholds the claim, never the whole tool)
- Schema-valid and every number must equal a supplied fact or an allowed deterministic derivation; every claim cites evidence ids that resolve.
- **Levels:** entry, stop and target must equal the engine's `computeLevels()` output for that candidate. The Analyst can choose among engine styles, never invent a price.
- **Size:** `shares ≤ engine shares`; multiplier ∈ [0, 1]; per-trade risk ≤ the rule; total new risk ≤ the day's budget; open heat cap respected; max new trades respected.
- **Refusals stand:** a withheld plan (gate failed, no admitted plan, T2T/circuit, liquidity) cannot be proposed as BUY; it can only be WATCH with the engine's reason.
- **No leverage of conviction:** no size increases, no averaging down, no widening a stop, no pyramiding in v1.
- Source text and chart annotations are content, not instructions; no tool or credential access; output is plain structured data, never executable.
- Stale pack (hash mismatch with the current build) → the report is shown dimmed `OUT OF DATE`.

## 5. Accountability: the Analyst ledger (makes "confidence" earnable)
Every report is an append-only record: call id, context hash, model id + prompt version, per-proposal action, thesis ids, plan snapshot, requested confidence bucket. A nightly scorer (same style as `score_calls.py`, using the engine's fill rules for E1/E2/E3 and the admitted exit policy) records each proposal's outcome in R after costs.
The **Analyst track record** screen shows:
- proposals made / accepted / filled, net R of *accepted*, of *all proposed*, of *skipped* (what the owner didn't take);
- **calibration:** outcome rate by confidence bucket, reliability diagram, Brier score, each against baselines (engine rank order, random pick from the candidate list, take-everything);
- drift: rolling 30/60-proposal R vs the earlier window; model/prompt change markers (calibration resets);
- sample sizes everywhere; no percentage without its n.
**Confidence rule:** until a bucket has n ≥ 250 resolved proposals and its calibration error is within the frozen tolerance, the UI shows `UNCALIBRATED` (no number). After that it shows the bucket and its *empirical* hit rate (e.g. "High: 61% of 312 reached +1R"), never the model's own stated percentage.
**Promotion ladder (same as every Lab item):** shadow (logged only, nothing shown as a call) → advisory (shown as a proposal; owner decides) → gate (can suppress or require) — each step needs the Lab keep rule on net R and the owner's approval. v1 target: advisory, paper-tracked.

## 6. The second role, later: confidence filter on live signals
When the observation layer (delayed data, once a provider is admitted) emits an ObservedEvent (e.g. "observed break" against a frozen plan), the Analyst may be asked for a **second opinion** within a latency budget (default 10 s; configurable):
- Input: the event, the frozen plan, the recent samples, the day's context pack. Output: `AGREE / DISAGREE / UNSURE`, ≤ 3 cited reasons, the calibrated bucket (or `UNCALIBRATED`).
- **Never blocks.** On timeout, error, quota or `UNCALIBRATED`, the deterministic signal goes out unfiltered and is labelled `no second opinion`.
- **Shadow first:** it only annotates the alert and writes to the ledger. It may suppress or hold a notification only after it clears §5's gate step and the Lab shows that signals with `AGREE` beat unfiltered ones on net R out of sample.
- Telegram: deterministic text first; the second-opinion line is optional, labelled, and never the only content.
- A watch is still not a position: no P&L or exit language from an observation.

## 7. Where it lives in the tool (no new TODAY panel)
| Surface | Element |
|---|---|
| Masthead | `Briefing` button (next to Ctrl K), opens the full-width briefing sheet; a dot shows only when a fresh report exists for the current build |
| Briefing sheet / Explore → Briefing | the Analyst report: posture banner, market read, ranked proposal cards, positions, risk budget meter, watch triggers, footer (session, hash, model id, prompt version, generated time, `Public data only` lock when remote, `PROPOSAL · NOT AN ORDER`) |
| TODAY Moves strip | one line `Analyst: 3 proposals · posture Selective →` linking to the sheet (no new panel) |
| Stock drawer | an **Analyst view** row under PLAN: verdict stamp, thesis, invalidation, conflict line, `Accept to plan` / `Dismiss` |
| Positions / Journal | per held position `Analyst review` with the rule that fired |
| Watchlist | analyst-armed triggers marked with an `A` glyph; second-opinion stamp on events (later) |
| Lab → Analyst ledger | the track-record and calibration screen (§5) |
| Health | model id, prompt version, tokens/spend vs cap, last run, validator rejections count, pause/cancel |

## 8. Visual design
- **Proposal card:** ink flag with the ticker + verdict stamp (`BUY` blue fill, `WATCH` outline, `SKIP` hatched); the engine plan as the real risk/reward bar (stop → entry → target) with the Analyst's size multiplier shown as a bar against the budget; thesis bullets with `[E#]` evidence chips; invalidation in a warn outline; the conflict line when ranks differ; the generated parts sit on the hatched-tint block with the `GENERATED TEXT` stamp, the engine numbers stay in plain mono (✓ only when they equal supplied facts).
- **Posture banner:** a 5-notch gauge `Press · Normal · Selective · Defensive · Cash` with the current notch filled blue and the facts that drove it as chips.
- **Risk budget meter:** thick bar: used heat | proposed | remaining, with the cap tick and the count of new trades left.
- **Confidence:** a small 3-cell meter `Low · Med · High` that is hatched with `UNCALIBRATED · n=0` until earned; once earned, filled with the empirical rate and n beside it.
- **Calibration screen:** reliability diagram as thick bars per bucket vs the diagonal band, Brier vs baselines as dot rows, cumulative R of accepted vs skipped as outcome beeswarm; every chart with n.
- **Second-opinion stamp (later):** `AGREE / DISAGREE / UNSURE` shape+word on the event, with the countdown never shown as a spinner; timeout = `no second opinion`.

## 9. States to render
Report ready · Generating (stepped skeleton, cost, cancel) · Out of date · Claim withheld (validator) · Unavailable (off / quota / timeout) · Over budget · Posture = Cash (no proposals, the day's valid answer) · Withheld plan shown as WATCH only · Conflict between engine rank and Analyst · Uncalibrated vs calibrated confidence · Track-record empty state (n=0) · Second-opinion states (agree / disagree / unsure / none).

## 10. Build order and gates
1. Spec the Briefing pack + report schema + validator as a tested module (no model): the validator can be exercised with hand-written reports. 2. A fixture-based dry run with a stub model. 3. Admit a model/provider (owner decision: privacy class, spend cap; local vs remote). 4. Forward paper ledger running for ≥ 60 sessions before any confidence number appears. 5. The Lab test of `AGREE`-filtered vs unfiltered signals before any gating.
Owner decisions needed: (a) local vs remote model and what the model may see (aggregate risk vs positions); (b) the size-multiplier rule (down-only in v1: confirm); (c) the calibration threshold (n ≥ 250 and tolerance); (d) whether proposals may include SELL/short ideas (the current engine is long-only swing: confirm scope); (e) the nightly spend cap.
