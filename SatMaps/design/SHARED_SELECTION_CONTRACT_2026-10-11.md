# Shared current-stock selection

Owner authorization: adapt selection rules consistently across Focus, EP, IPO, cards and related advice. Owner requested historical volume participation, linearity/low choppiness, current tightness and adequate ADRMAX before reward:risk, and requested Luna as coding executor with parent orchestration/review. The subsequent volume question points to `indicators/40_volume/simple vol.txt` as a source.

## Implementation contract

1. One current, session-bound decision per symbol. Pass: every current-stock consumer uses the same eligibility, status and reasons. EP/IPO event identity, event state and historical records remain distinct from current selection.
2. Source-faithful volume evidence. Pass: Simple Vol average is the inclusive 50-bar SMA; bullish/bearish pocket pivots compare the current up/down bar against the prior ten opposite-direction bars; direction uses previous close; dry volume is at most 20% of SMA; the default raw bullish streak is two bars. Historical participation can qualify a quiet current base. Overlapping tags on one session do not count as independent votes.
3. Explicit coverage. Pass: missing, malformed or mismatched-session required inputs cannot produce READY. A rolling 252-session volume record is labelled as such. HVE/HVO/HVIPO are not inferred from a truncated price store or ambiguous acronym mapping.
4. Quality before execution. Pass: ADRMAX must be known and at least the existing 6% floor. Positive price-path efficiency must be at least 0.314 across up to 60 daily changes, with at least 20 available changes and the actual window disclosed. Historical participation requires a bullish pocket pivot or supported rolling yearly-volume record in the recent 60-session window. Current tightness uses the existing Leaders definition: three closes inside max(1.5%, 0.6 × ADR). Fresh breakout/event thrusts use the preceding base rather than demanding a tight thrust candle. Large R:R cannot rescue failed quality.
5. Preserve trade arithmetic. Pass: entry, stop, target, size, capital and risk calculations match the pre-change snapshot; readiness checks follow quality checks. No forced shortlist filling. Ranking puts quality/context before R:R, with deterministic ties.
6. Verify product integration. Pass: meaningful boundary tests, generated-data parity and main-thread review; actual browser checks where available. No expected-return or backtest claim.

The efficiency threshold reuses the existing Readings straightness upper-band value as an explicit selection policy; its suitability as a stock-selection cutoff is not empirically validated here. The minimum window and participation recency are implementation policy, not claims from the Pine indicator. Candle-body/wick choppiness and Hurst readings remain diagnostics, not substitutes for price-path efficiency or independent duplicate votes.

## Sources and limits

`indicators/40_volume/simple vol.txt` defines pocket pivots, volume colors and streaks; it does not define HVE/HVO/HVIPO/HVY. `ss rvol.txt` separately uses prior-session average volume for its opening dashboard; its denominator must not be blended with Simple Vol. `web/tools/build_leaders.py` supplies the tightness definition. `web/tools/readings.py` supplies the existing efficiency formula and band.

[Deepvue's price/volume dictionary](https://docs.deepvue.com/articles/price-volume) distinguishes highest volume since earnings, over one year, since IPO and ever; this alone does not establish the owner's acronym mapping or supply the full historical data needed to calculate those records.

Implementation and independent acceptance remain pending until a completion report records actual checks.

## Additional owner sources reviewed

The owner supplied [Simple Volume Pro](https://www.tradingview.com/script/pmj5J8Wx-Simple-Volume-Pro-HVE-HVY-HVQ/) and [Highest Volume Markers](https://in.tradingview.com/script/fxlrk2qJ-Highest-Volume-Markers/). Their visible Source code tabs were inspected directly because the web fetch tool could not retrieve the pages.

Simple Volume Pro explicitly names HVE as the lifetime record. Its rolling yearly and quarterly windows are 252 and 63 bars, inclusive of the current bar; equal records count. It displays one highest tier per bar. Its default high-volume direction compares close with open, distinct from the local Simple Vol pocket-pivot default comparing close with previous close. The rolling quarterly record can also supply historical participation; supported tags are merged by event date rather than added as separate votes. Its optional exclusion treats `bar_index == 0` as listing day. SatMaps must never apply that exclusion to the first bar of a truncated store: exclusion requires verified listing provenance.

Highest Volume Markers additionally compares against a cumulative maximum after the first IPO bar, and resets an earnings maximum on the earnings event including that day's volume. Neither source supplies an HVO label. The store's first observed day does not prove listing inception, and a detected EP gap does not prove the earnings timestamp. Lifetime, IPO and earnings labels remain unavailable without their respective coverage and event provenance.

The owner also pointed to local momentum, trend and volatility studies. These were reviewed as reference material, not requests to clone all studies:

- `10_momentum_rs/MARs.txt`: stock distance from its moving average minus benchmark distance from its moving average. This is relative strength, not path linearity.
- `10_momentum_rs/mswing.txt`: summed, daily-normalized 20/50-period returns, with shorter available lookbacks for young IPOs. This is momentum, not path linearity.
- `10_momentum_rs/Burst Power.txt`: distribution and recency of large daily moves. No independent statistical-edge claim follows from a burst count.
- `20_trend/persistency.txt`: signed runs around 10/21/50/200 moving averages, optionally using a pending high/low breach to confirm a decisive flip. It is distinct from SatMaps' Hurst-based Readings persistence.
- `30_volatility/chop.txt`: candle-body percentage divided by high/low range percentage, subtracted from 100, then averaged. Its color bands are below 50, 50–55, 55–60 and 60+. This diagnostic is not a measure of directional close-path efficiency.
- `30_volatility/rmv.txt`: compression relative to prior Wilder ATR(3) and the largest prior three high/low ranges. It uses the candle body when the range is at most 0.75 × prior ATR(5), or when both open and close lie above the midpoint; otherwise it uses the full range. The ratio is scaled by 50 and capped at 100, with a five-bar smoothed reading. The control's tight zone defaults to 15, despite introductory prose mentioning 20. Close-band tightness must not be labelled RMV.

The implementation preserves one shared selection contract; these studies do not create competing verdict systems or duplicate hard-gate votes. No full momentum, MA-persistency or RMV port is required for this bounded consistency change.

## Dhan feasibility follow-up

Owner asked whether external sources or their Dhan API could supply the volume metrics directly. Current [Dhan v2 daily-history documentation](https://dhanhq.co/docs/v2/historical-data/) describes OHLCV history back to instrument inception; the [quote response](https://dhanhq.co/docs/v2/market-quote/) supplies current-day total traded volume. These documented response schemas supply the raw inputs rather than named pocket-pivot or lifetime-record flags. A future authenticated history backfill could support those calculations after verifying inception coverage, listing identity, missing sessions and corporate-action conventions. Earnings-anchored records additionally require reliable earnings timestamps.

No Dhan account access, entitlement, authenticated request, historical completeness or adjustment convention was tested. The owner asked for feasibility, not a new broker integration; no adapter, credentials or network backfill is introduced by this change. Existing price-store volume remains the implementation input.

## Chartforge connection verified

Owner clarified that Dhan access is live in Chartforge. The existing `chartforge/tools/dhan_history.py` supplies credential loading and NSE security-ID mapping; its current candle fetch is intraday only, while daily/weekly charts use the bhavcopy archive. The parent reused those existing facilities for one read-only request to Dhan's daily `/v2/charts/historical` endpoint on 2026-10-11. RELIANCE returned five entries in each OHLCV/timestamp array covering 2026-10-05 through 2026-10-09, with positive volume on all five bars. No credentials were printed or copied into project artifacts.

This supersedes the earlier statement that no authenticated request was tested. It proves daily-endpoint access for this instrument/window, not complete inception coverage, listing provenance, adjustment consistency, or account-wide entitlement. No daily adapter or history backfill was implemented as part of this bounded selection change.

## Owner direction — discovery and experimentation (2026-10-21)

The owner clarified: "We are not looking to build a 'safe' SaaS for everyone else, it's an edge discovery machine...so we need to be open to new tweaks and possibilities."

This is the product priority for future work: expose promising observations, alternative setup plans, experimental rankings and AI challenges to deterministic rules. Lack of statistical validation or failure of the current selection policy must not, by itself, hide an observation from discovery. Evidence and uncertainty should help the owner compare hypotheses and outcomes. Harmonization means consistent definitions and clearly identified policy results across screens; it does not require every setup family or experiment to use identical gates.

The numeric contract above records the existing selection implementation, not an immutable boundary on research. New hypotheses may be explored and displayed before promotion into the default selection policy. Keep observed facts, model interpretation, provisional plans and measured outcomes distinguishable; do not manufacture missing values or describe a heuristic score as measured expectancy.

This clarification authorizes recording the product direction. The present conversation requests assessment of supplied plans; no engine thresholds, execution arithmetic or UI behavior were changed by this entry. Review: [DISCOVERY_DIRECTION_REVIEW_2026-10-21.md](DISCOVERY_DIRECTION_REVIEW_2026-10-21.md).
