# V1 Focus Zone: fresh-IPO discovery addendum

Date: 2026-09-23  
Scope: the V1 `market_map` and Part K of [DESIGN_UPLIFT_V1_2026-09-23.md](DESIGN_UPLIFT_V1_2026-09-23.md). This is a design specification, not an implemented scanner or an approved trading policy.  
Attribution-ID: attr-satmaps-fresh-ipo-focus-20260923-001

## Decision

Add a **fresh-IPO radar** immediately above Part K's full-plan cards. It discovers every newly listed name first, then separately judges whether its price/volume behavior is worth watching and whether an entry is actually executable. A strong first-week move earns visibility, **not** an automatic buy signal. Keep Part K's regime caps for actionable plan cards, and show at most three compact radar rows independently; never pad the plan-card cap with immature IPOs. Clicking a radar row opens its chart and the evidence/blocked-reason panel. The radar can feed a Part K Young IPO card only after the readiness gates below pass.

This extends K1/K1.2 rather than replacing their older IPO-base family. In particular, the first 3–7 sessions need a path that does not wait for a 12-bar setup detector, 20-day ADTV/RVOL/ADR, 63-day RS, or a 200-day average. K1's existing stop, sizing, and exit rules are **unchanged**; their numeric translations and trade outcomes remain unvalidated and subject to the owner gate. Do not auto-send an order from a radar status.

## Evidence: why the current V1 misses these names

The copied, unchanged [IPO source snapshot](data/ipo_in_year_2026-09-23.csv) has 199 unique symbols listed from 2025-09-29 through 2026-09-21. Its columns match the [NSE IPO tracker](https://www.nseindia.com/ipo-tracker?type=ipo_year), but the file itself contains no origin URL or retrieval timestamp; call it **owner-provided, NSE-format, provenance pending** until confirmed. SHA-256: `BC19109E6F595C266B0350AD1CEF78C679D92492E32F0A272F42D00156E20EE4`.

Against `market_map_2026-09-22.html` (EOD 2026-09-22), 116 of those 199 symbols appear in the map. Of the 116, 105 already have `ipo=true`; 11 have a blank `listed` field and `ipo=false`, including KANOHAR and GLASSWALL. The remaining 83 are absent from that map, which requires universe/series reconciliation rather than an automatic assumption of a bug. The current builder reads older listing masters, labels an IPO only when its listing date is known, and waits for at least 12 closes before its IPO setup detector runs (`build_theme_matrix.py`, `listing_dates`, `is_ipo`, IPO detector). It therefore gives five-bar examples no IPO setup and no 20-day `adtvCr`, `rvol20`, or `adr20`.

| Example, 2026-09-22 close | Source listing date / issue / listing-day close | V1 five-session move | Current finding |
|---|---|---:|---|
| KANOHAR | 2026-09-16 / ₹632 / ₹751.50 | +37.74% | Five candles, `ipo=false`, no setup; observed demand but no proven tight pivot. |
| GLASSWALL | 2026-09-16 / ₹182 / ₹214.85 | +69.94% | Five candles, `ipo=false`, no setup; circuit-ladder hazard in V1, so execution needs separate scrutiny. |

The CSV's `LTP` is a later quote and need not equal the map's EOD close; use the EOD OHLCV source for signals and the CSV for listing identity/context. `Listing Day Close ÷ Issue Price − 1` is a **first-close premium**, not the listing/opening premium. These two winners expose a detection gap, not proof that an entry before their rise was available. Replay their first five sessions with information available at each close; show the first valid signal and whether the next-session trigger could fill without a gap/circuit.

## Data contract and refresh

1. Ingest the dated snapshot into an IPO identity table keyed by exchange + symbol + first listing date; add ISIN when an authoritative feed supplies it. Keep `source_file`, SHA-256, `ingested_at`, `first_seen_at`, `source_as_of`, and `identity_state` (`verified`, `provisional`, `conflict`). Do not silently equate new NSE trading with a first public IPO: distinguish mainboard/SME, transfer, BSE-to-NSE listing, demerger and rename. The current CSV alone cannot resolve every case.
2. Refresh the official listing source after EOD before building the map. Check file age, maximum listing date, duplicate keys, future dates, invalid prices, conflicting listing dates, and source count deltas. New/listed symbols absent from the price universe go to an **unmapped** audit count and a non-tradable discovery row; do not fabricate candles. If the feed is stale or provenance is unverified, show the condition and prohibit `Ready`.
3. Join identity before setup generation and expose `listed`, `listedSessions`, `ipoOrigin`, `ipoIdentityState`, `firstSeenAt`, `issuePrice`, `listingDayClose`. Preserve raw CSV values and use parsed typed values downstream. Name collision or date disagreement goes to `conflict`, not the first matching row.
4. For historical replay, use the first date the IPO identity was actually available to the system. This 2026-09-23 copy must **not** be backfilled into a 2026-09-16 replay as though the tool had it then. If point-in-time feed archives do not exist, label the replay `counterfactual with today's identity file` and leave real-time catch rate unverified.

## Detection funnel and default settings

All dates below are NSE trading sessions from the first actual listing session. The thresholds marked **proposed** are starting settings for a replay sweep, not empirical optima or new risk limits.

| Layer | Gate / calculation | Output |
|---|---|---|
| **Discover** | Any new listing identity with age 0–15 sessions (**proposed**); add even without 20-day metrics. A provisional identity is allowed here with its provenance badge. | Every name searchable; top radar rows selected below. Never show `Ready` from an unverified identity. |
| **Early demand** | Daily EOD candles; first-close premium; close relative to listing-day close; return from first EOD close (do not confuse with issue-price return); positive closes; close-location `(close−low)/(high−low)` when range > 0; observed traded value and volume. | Evidence tags only. Big 3-/5-day gain alone is not a setup. |
| **Formation** | At 3–7 bars, check K1.2 J-curve: shrinking ranges plus an inside bar; also show *near-miss* with exact failed condition. At roughly 7–14 bars, check initial advance followed by a 5–7 bar flag retaining at least half the advance. Later, apply existing IPO-base types. | `J-curve watch`, `IPO-flag watch`, `Base watch`, or `No contraction yet`; do not relabel every rising IPO a flag. |
| **Supply absorption** | Range of each bar `(high−low)/previous close`; 3-bar sequence, inside-bar count, pullback from the first post-list high, higher low, volume/rupee turnover through the pause versus its own earlier bars. No 20-day denominator until 20 valid sessions exist. | Prefer tightening/quiet pullback to uninterrupted wide-range acceleration. A single quiet bar is not a completed base. |
| **Relative demand** | Since-listing return minus same-date Nifty 50 and, if mapped reliably, sector-index return. Use equal windows and mark missing benchmark as unavailable. Do not substitute `rs63Pctile=0` or require it for a five-bar stock. | Rank evidence, not an IPO identity or entry gate. |
| **Pivot and extension** | K1.2's first valid inside-bar/tight-area high and low. Show distance from the pivot as % and as multiple of the median observed daily range (only when ≥3 valid bars). Above a triggered pivot without a new pause, label `Extended`; no chase entry. With no pivot, label `No controlled entry yet` even if RS is outstanding. | A displayed, reproducible watch/trigger line. Never infer a pivot from today's high alone. |
| **Tradeability** | Existing T2T/locked/circuit/stop-band/entry-state gates still apply to `Ready`. For fewer than 20 bars, calculate **observed** rupee value per session from exchange turnover where available, otherwise `close × shares traded` clearly marked as a proxy. Use a three-session median once three sessions exist; compare with K1's existing ₹5 crore ADTV benchmark as a provisional early-life proxy, not as `adtvCr` itself. Inspect circuit band, actual fills/spread when available, and lot size for SME. | Under three bars, no measured liquidity, provisional identity, a locked/circuit-only tape, or an excessive stop distance: `Watch/Unsafe`, never `Ready`. Missing 20-day ADTV alone does not suppress discovery. |

Promotion order: **Discovered → Developing → Watch → Ready**, with independent `Extended`, `Unsafe`, `Identity conflict`, or `Invalidated` reasons. `Ready` requires a verified IPO identity, at least three priced sessions, a valid K1.2 pattern/pivot/stop, observed early liquidity passing the benchmark (or a separately approved capacity rule), and every existing Part K execution/risk gate. A breakout bar that is already beyond the permitted gap/extension limit stays `Extended`, not `Ready`. If a late K1.2 base starts after session 15, it remains eligible for the ordinary Young IPO cohort; the 15-session radar window is not a new 190-session cap.

## Ranking without drowning the Focus Zone

The radar should not use a single opaque “IPO confidence” score trained on recent winners. Rank **Watch** rows first by an actual tight-area/inside-bar pivot and defended low; then by contraction over at least three bars; then by own-stock demand and since-listing relative strength; then by shorter distance to the pivot and sufficient measured turnover. Penalize repeated upper circuits, wide gaps, lower-tail churn, a broken listing-day low/50% line, and large gains without a pause. Expose the evidence and the first blocking reason. KANOHAR and GLASSWALL must appear as discoveries after the identity join, but **neither is guaranteed a Ready label** by hindsight.

UI: a compact `New listings` radar with up to three rows, age chip (`day 5`), five-candle microchart, `since first close`, `vs Nifty`, `turnover observed 3d`, pattern/near-miss pill, and a three-state lamp: **green Ready**, **amber forming/extended**, **red unsafe/conflict**. The lamp must carry text, not colour alone. An animated listing-age progress bar (0–15 sessions) and a brief *new arrival* pulse on the first build are useful; no continuous blinking or moving bars that imply real-time data on an EOD page. `Why here / Why not Ready` expands inline. Full Part K cards retain the BULL/CHOP/BEAR 8/5/3 cap and existing rank; the radar is a separately labelled scouting strip, not an extra actionable plan. If it finds no sound setup, say so rather than substituting the fastest gainer.

## Checks before implementation approval

| Acceptance check | Pass condition |
|---|---|
| Source identity reconciliation | Report total source rows, unique keys, matched map rows, newly mapped rows, conflicts and absent symbols. Resolve or explicitly label all 11 currently false IPO flags; explain the 83 absent symbols by universe/series. |
| Freshness / no look-ahead | A source with a later `first_seen_at` cannot create an earlier historical alert; replay labels counterfactual results. Stale or provisional source produces no `Ready`. |
| Warm-up | Fixtures at 1, 2, 3, 5, 7, 12 and 20 bars show valid missing metrics as `unavailable`, not zero, while keeping discovery visible. |
| Pattern specificity | Synthetic J-curve, flag, ordinary base, run-without-pause, V-recovery and upper-circuit fixtures classify separately; exact failed clauses are displayed. |
| Case replays | KANOHAR and GLASSWALL appear by identity at the first legitimately available EOD build; each day records status, pivot, extension, tradeability and next-day fillability. A post-move label does not count as an early catch. |
| Risk continuity | No changed `computeLevels` money maths, K1.2 stop ceiling, broker alert rule or Part K cap without owner approval; a locked/unsafe name cannot become `Ready`. |

**Evaluation metric:** among *all verified IPOs listed in the test period*, measure discovery coverage by first EOD build, and separately measure `pre-move recall@3` (a Watch/Ready row **before** a predeclared +20% move from the first EOD close), median lead sessions, precision of Watch→valid trigger, and next-session fillability after gap/circuit exclusions. Report denominators, sample size, mainboard vs SME and BULL/CHOP/BEAR separately; compare with the existing V1 and a naive top-5-day-return radar. Do not optimize thresholds on KANOHAR/GLASSWALL and then cite those same two as validation. Use earlier IPO cohorts for tuning and a later untouched cohort for testing. A deterministic coverage goal is 100% of verified, mapped fresh IPOs in Discovery; no return or hit-rate target is justified until the replay exists.

## Open decisions and sources

- Confirm that `In Year.csv` was downloaded from NSE and record its actual download time/source URL. The [NSE tracker page](https://www.nseindia.com/ipo-tracker?type=ipo_year) has matching headings but its dynamic records did not render in a static page fetch, so direct row-level external verification is still open.
- Confirm whether SME IPOs belong in the same radar or a separate view, and what measured liquidity/capacity rule should replace the provisional three-session ₹5 crore comparison for a `Ready` label. No automatic reduction of risk controls is implied.
- The pattern concepts and the 3–7-day J-curve / 5–7-day flag descriptions come from [Chhirag Kedia's IPO-base study](https://traderlion.com/profile/chhirag-kedia/master-ipo-base-trading/) and its page-referenced local digest at `manas_os/design/knowledge/IPO_BASES_KEDIA_DIGEST.md`. The 15-session radar window, three-row UI, early-liquidity proxy and evaluation framework are this addendum's **proposals**, not claims from Kedia.
