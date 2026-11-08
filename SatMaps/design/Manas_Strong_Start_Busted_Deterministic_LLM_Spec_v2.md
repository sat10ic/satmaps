# Deterministic LLM Specification — Manas Arora Strong Start & Busted Setups

**Version:** 1.0  
**Purpose:** Convert the Strong Start and Busted / shakeout entry concepts into a machine-readable, testable rule framework that an LLM or trading agent can understand without being allowed to invent signals.

> Core design principle: **the market data engine decides facts; the LLM explains facts.**
>
> The LLM may interpret *why* a deterministic rule passed or failed, but it must not override a failed rule, invent missing values, or convert a subjective-looking chart into a valid trade.

---

# 1. Scope

This document focuses primarily on two entry families:

1. **Strong Start**
   - Continuation / momentum entry.
   - Usually used after an already-qualified daily setup.
   - Attempts to enter near the beginning of a new swing rather than at an obvious late breakout.

2. **Busted**
   - Failed-breakdown / shakeout / seller-trap reversal.
   - Usually uses an important prior low on a smaller timeframe.
   - Price undercuts the level, fails to continue lower, and reverses quickly.

The purpose is **not** to reproduce every discretionary nuance of Manas Arora's trading.

The purpose is to define a system that can be:

- coded,
- backtested,
- logged,
- falsified,
- audited,
- and presented to an LLM without allowing the LLM to change the rules.

---

# 2. Source-vs-Implementation Convention

Every rule in this document belongs to one of three classes.

| Label | Meaning |
|---|---|
| `SOURCE` | Explicitly stated or repeatedly demonstrated in the source material. |
| `DERIVED` | Logical formalization of a source concept. |
| `CONFIG` | A numeric implementation choice required to make the rule deterministic. It must be backtested and may be changed through configuration. |

This distinction is critical.

For example:

- "wait a few minutes before deciding whether the opening is truly strong" = `SOURCE`
- "wait exactly 3 minutes" = `CONFIG`
- "the opening should hold rather than instantly lose the gap" = `SOURCE`
- "opening drawdown <= 0.75%" = `CONFIG`

Do **not** silently convert discretionary language into fake precision.

---

# 3. System Architecture

```text
                    ┌──────────────────────────┐
                    │  RAW MARKET DATA         │
                    │ OHLCV + index + sector   │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │ FEATURE ENGINE           │
                    │ deterministic maths      │
                    │ MA, gap, range, RVOL,    │
                    │ swing lows, undercuts... │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │ RULE ENGINE              │
                    │ PASS / FAIL / WATCH      │
                    │ no language model here   │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │ STATE MACHINE            │
                    │ candidate → armed →      │
                    │ triggered → invalidated  │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │ LLM                      │
                    │ explain, summarize,      │
                    │ rank evidence quality,   │
                    │ never override rules     │
                    └──────────────────────────┘
```

The LLM should **never** receive only a chart image and be asked:

> "Is this a Strong Start?"

Instead it should receive deterministic facts such as:

```json
{
  "daily_setup_valid": true,
  "trend_20dma_rising": true,
  "recent_correction_present": true,
  "tightness_pass": true,
  "volume_contraction_pass": true,
  "gap_pct": 1.25,
  "first_3m_low_vs_open_pct": -0.08,
  "first_3m_close_vs_open_pct": 0.72,
  "opening_rvol": 2.4
}
```

The LLM can then explain:

> "This qualifies as Strong Start because the pre-existing daily setup is valid, the stock opened above the previous close, held the opening price, and showed early demand."

It may not say:

> "The chart looks strong enough even though the gap rule failed."

---

# 4. Required Market Data

## 4.1 Daily data

Minimum:

```text
date
open
high
low
close
volume
adjusted_price_fields_if_needed
```

Derived:

```text
SMA10
SMA20
SMA30
SMA50
SMA150
SMA200
ATR14
20-day average volume
50-day average volume
20-day average traded value
52-week high
52-week low
```

## 4.2 Intraday data

For Strong Start:

- 1-minute bars preferred for the first 5–15 minutes.
- 3-minute or 5-minute aggregation may also be used.
- Daily OHLC should remain the authoritative source for the official previous close.

For Busted:

- 15-minute bars are the default source-aligned frame.
- 5-minute bars may be available for diagnostics but should not silently replace the configured execution frame.

Fields:

```text
timestamp
open
high
low
close
volume
```

## 4.3 Context data

Optional but recommended:

```text
benchmark index OHLCV
midcap/smallcap benchmark
sector/index OHLCV
market breadth
earnings/event calendar
corporate action calendar
```

---

# 5. Global Philosophy Rules

These rules apply to both setups.

## G1 — Setup first, trigger second

A trigger does not create a setup.

```text
GOOD DAILY SETUP + VALID TRIGGER = TRADE CANDIDATE
BAD DAILY SETUP  + VALID TRIGGER = NO TRADE
```

A morning gap or intraday reversal on a random stock is not sufficient.

---

## G2 — Price action outranks narrative

The system must not use:

- news headlines,
- social-media sentiment,
- analyst targets,
- macro opinions,

to force a setup into validity.

These can be separate context fields, but not substitutes for the actual setup.

---

## G3 — Early in the swing is preferred

The methodology tries to avoid buying after the easy part of a swing has already occurred.

Therefore compute:

```text
recent_3d_return
recent_5d_return
recent_10d_return
distance_from_10dma
distance_from_20dma
```

If a stock has already moved sharply without sufficient rest, classify it as `EXTENDED`.

Exact cutoffs are configuration values and must be validated empirically.

---

## G4 — Stop is not negotiable after entry

If the stop is hit:

```text
EXIT
```

Not:

```text
ASK_LLM_IF_STOCK_MAY_RECOVER
```

Gap below stop:

```text
EXIT_AT_FIRST_EXECUTABLE_MARKET_PRICE
```

unless a separately coded execution-risk policy says otherwise.

---

# 6. Daily Setup Qualification Layer

Strong Start and Busted are **entry mechanisms**.

They should operate on a pre-qualified stock.

A useful common daily setup gate is:

```text
TREND
  +
PRIOR FORCE / LEADERSHIP
  +
CORRECTION OR REST
  +
RECLAIM / STABILISATION
  +
TIGHTNESS
  +
ACCEPTABLE EXTENSION
```

---

# 7. Deterministic Daily Setup Features

## 7.1 Uptrend

### Source concept

A rising 20-day moving average is repeatedly used as a simple visual representation of an uptrend.

### Deterministic implementation

```python
trend_20dma_rising =
    SMA20[t] > SMA20[t - slope_lookback]
```

Suggested configuration:

```yaml
slope_lookback: 5
```

Stricter optional version:

```python
trend_pass =
    close[t] > SMA20[t]
    and SMA20[t] > SMA20[t-5]
```

Optional Stage-2 style confirmation:

```python
stage2_support =
    close > SMA30
    and SMA10 > SMA30
    and slope(SMA10) > 0
    and slope(SMA30) >= 0
```

Do not make the Stage-2 rule mandatory unless the strategy version explicitly requires it.

---

## 7.2 Prior force

The setup should have demonstrated an ability to move.

Possible deterministic measurements:

```python
return_1m = close / close_21d_ago - 1
return_3m = close / close_63d_ago - 1
return_6m = close / close_126d_ago - 1
```

Configurable gate:

```yaml
prior_force:
  enabled: true
  any_of:
    return_1m_min: 0.15
    return_3m_min: 0.25
    return_6m_min: 0.40
```

These are **implementation values**, not universal source laws.

---

## 7.3 Recent correction or reset

The stock should not simply be chased after several expansion bars.

Useful features:

```python
recent_peak = max(high over last N days)
drawdown_from_recent_peak = close / recent_peak - 1
touched_or_broke_20dma = min(low over correction window) <= SMA20 * tolerance
days_since_recent_peak
```

Example configurable definition:

```yaml
correction:
  lookback_days: 30
  min_drawdown_pct: 0.04
  max_drawdown_pct: 0.25
  allow_time_correction: true
```

A "time correction" may be a sideways rest without a deep price decline.

---

## 7.4 Tightness

The source concept is clear: recent bars should become visibly narrower and activity should calm down.

Useful deterministic features:

```python
bar_range_pct = (high - low) / close
nr_ratio = current_range / median_range_20d
atr_contraction = ATR5 / ATR20
inside_day = high <= prev_high and low >= prev_low
```

Candidate implementation:

```python
tightness_pass =
    median(range_pct last 3 days)
    <= tightness_factor * median(range_pct prior 20 days)
```

Example configuration:

```yaml
tightness_factor: 0.60
```

Alternative:

```python
tightness_pass =
    ATR5 / ATR20 <= 0.70
```

Do not require a specific candle colour.

---

## 7.5 Volume contraction during tightness

Source concept:

Tight price action with abnormally high activity can be contradictory. Quiet consolidation should usually show lower volume.

Example:

```python
volume_contraction_ratio =
    mean(volume last 3 days) / mean(volume prior 20 days)
```

Config:

```yaml
max_tight_volume_ratio: 0.80
```

---

# 8. Setup Family A — Strong Start

# 8.1 Concept

Strong Start is a continuation entry.

The stock is already qualified on the daily chart.

The next session begins with immediate evidence that buyers are in control.

The goal is to enter **before an obvious textbook breakout**, preserving:

- lower entry price,
- tighter stop,
- better reward/risk,
- and participation near day one of the move.

---

# 8.2 Strong Start State Machine

```text
[DAILY_INVALID]
      │
      │ daily setup passes
      ▼
[SS_CANDIDATE]
      │
      │ next session opens
      ▼
[SS_OBSERVING_OPEN]
      │
      ├── opening fails / gap lost ─────────> [SS_REJECTED]
      │
      └── opening holds + demand confirms
                         ▼
                  [SS_TRIGGERED]
                         │
                  entry generated
                         ▼
                   [SS_ACTIVE]
                         │
            ┌────────────┴────────────┐
            │                         │
          stop hit                survives
            │                         │
            ▼                         ▼
       [SS_STOPPED]             position logic
```

---

# 8.3 Strong Start — Precondition

Required before the market opens:

```python
SS_DAILY_ARMED =
    daily_setup_valid
    and trend_pass
    and tightness_pass
    and not extended
```

Recommended supporting evidence:

```text
recent correction/reset
reclaim of 20DMA
relative strength
prior volume expansion during constructive advances
sector leadership
large-base breakout context
```

These supporting fields may improve ranking but should not necessarily be mandatory in version 1.

---

# 8.4 Strong Start — Opening Gap

Source logic:

The next session opens above the previous official close.

```python
gap_pct = open_today / previous_official_close - 1
```

Basic deterministic gate:

```python
gap_pct > min_gap_pct
```

Suggested initial configuration:

```yaml
strong_start:
  min_gap_pct: 0.001
  max_gap_pct: 0.10
```

Interpretation:

```text
<= 0%       = not a bullish gap
tiny > 0%   = technically a gap
very large  = may be too extended to preserve good risk/reward
```

The 10% upper limit is best treated as a configurable ceiling, not a universal law.

---

# 8.5 Strong Start — Opening Hold

This is one of the most important parts.

A strong opening that immediately collapses is not the desired behaviour.

Source examples frequently show:

```text
OPEN ≈ LOW
```

or at least:

```text
price does not meaningfully lose the opening level.
```

Deterministic feature:

```python
opening_drawdown_pct =
    min(low during observation_window) / session_open - 1
```

Example config:

```yaml
observation_minutes: 3
max_opening_drawdown_pct: -0.005
```

Meaning:

During the first 3 minutes, price may not trade more than 0.5% below the session open.

Stricter mode:

```yaml
max_opening_drawdown_pct: -0.0025
```

Literal open=low mode:

```python
abs(session_open - low_so_far) / session_open <= tick_tolerance
```

---

# 8.6 Strong Start — Early Positive Progress

The opening should not merely avoid falling.

There should be positive evidence that buyers are taking price upward.

Example:

```python
early_return =
    close_at_observation_end / session_open - 1
```

Config:

```yaml
min_early_return_pct: 0.001
```

Alternative trigger:

```python
high_first_window > session_open
and close_first_window >= session_open
```

---

# 8.7 Strong Start — Early Volume Confirmation

Source material frequently refers to strong early volume / relative-volume behaviour.

A deterministic implementation should use time-normalized relative volume.

Do **not** compare first-5-minute volume directly to a full-day average.

Example:

```python
expected_volume_by_time =
    median(cumulative_volume_at_same_minute over previous 20 sessions)

opening_rvol =
    cumulative_volume_today / expected_volume_by_time
```

Config:

```yaml
min_opening_rvol: 1.5
```

Possible ranking:

```text
RVOL < 1.0    weak
1.0–1.5       normal
1.5–2.0       good
>2.0          strong
```

These buckets are implementation defaults.

---

# 8.8 Strong Start — Deterministic Trigger

Recommended version 1:

```python
SS_TRIGGER =
    SS_DAILY_ARMED
    and gap_pct >= min_gap_pct
    and gap_pct <= max_gap_pct
    and opening_drawdown_pct >= -max_allowed_drawdown
    and close_after_observation >= session_open
    and opening_rvol >= min_opening_rvol
```

Then:

```python
entry_price = market_price_after_observation
```

or a more mechanically reproducible version:

```python
entry_price = high_of_observation_window + tick_size
```

The second is easier to backtest.

---

# 8.9 Strong Start — Recommended Entry Modes

## Mode A — Market-after-confirmation

Closest to the discretionary description.

```text
09:15 open
↓
observe 3–4 minutes
↓
gap holds
↓
open does not meaningfully break
↓
volume strong
↓
BUY at current market price
```

Advantages:

- closer to source behaviour,
- early.

Disadvantages:

- harder to reproduce exactly in backtests,
- slippage-sensitive.

## Mode B — Opening-window breakout

More deterministic.

```python
entry_trigger =
    high(first_N_minutes) + tick
```

Advantages:

- reproducible,
- cleaner backtest.

Disadvantages:

- slightly later,
- not identical to discretionary execution.

---

# 8.10 Strong Start — Stop

Source-aligned possibilities:

1. session low,
2. approximately 1–2% below entry,
3. whichever rule the strategy version uses consistently.

Recommended deterministic stop:

```python
structural_stop = low_of_observation_window - tick
max_risk_stop = entry_price * (1 - max_stop_pct)
stop = max(structural_stop, max_risk_stop)
```

Example:

```yaml
max_stop_pct: 0.02
```

If the structural stop requires more than the configured maximum risk:

```text
NO TRADE
```

Do not widen the stop after entry because the LLM "likes the chart."

---

# 8.11 Strong Start — Failure Conditions

Reject before entry if any occurs:

```text
daily setup invalidates
gap exceeds configured maximum
price loses opening materially
opening RVOL weak if volume confirmation is mandatory
price becomes extended before trigger
required stop becomes too wide
liquidity/slippage rule fails
event-risk rule fails
```

Post-entry:

```text
stop hit → exit
```

---

# 8.12 Strong Start — Compact Rule

```text
QUALIFIED DAILY SETUP
        +
GAP UP
        +
OPEN HOLDS
        +
EARLY DEMAND
        +
EARLY VOLUME
        +
TIGHT STOP POSSIBLE
        =
STRONG START
```

ASCII:

```text
Previous close ────────────────┐
                               │ gap
Today's open      ─────────────┘●─────┐
                                  ╲   │
                                   ╲  │ shallow/no dip
                                    ●─┘
                                     ╲
                                      ╲  demand expands
                                       ●──────►
```

Bad version:

```text
Previous close ────────────────┐
                               │ gap
Today's open      ─────────────┘●
                                 ╲
                                  ╲
                                   ╲
                                    ●  ← loses opening immediately
```

---

# 9. Setup Family B — Busted

# 9.1 Concept

"Busted" is a failed breakdown.

An obvious prior low contains sell stops.

Price trades through that low.

If selling pressure is genuinely strong, price should continue lower.

If it **fails** to continue lower and instead reverses quickly, then:

```text
breakdown failed
+
stops were triggered
+
sellers failed to gain control
=
possible seller trap / shakeout
```

This is the logic behind Busted.

---

# 9.2 Busted State Machine

```text
[DAILY_SETUP_VALID]
        │
        │ identify important low
        ▼
[REFERENCE_LOW_ARMED]
        │
        │ price trades below low
        ▼
[UNDERCUT]
        │
        ├── continues lower ─────────────> [FAILED]
        │
        └── refuses to follow through
                       │
                       ▼
                [REVERSAL_WINDOW]
                       │
             strong U-turn in time?
                │             │
               yes            no
                │             │
                ▼             ▼
          [BUSTED_TRIGGER]  [EXPIRED]
                │
                ▼
             [ACTIVE]
```

---

# 9.3 Busted — Daily Preconditions

Busted is **not**:

> "buy anything making a new intraday low."

The daily stock must already be worth owning.

Recommended:

```python
BUSTED_DAILY_ARMED =
    daily_setup_valid
    and liquidity_pass
    and not structurally_broken
```

Typical constructive contexts:

- pullback inside an uptrend,
- stock coming out of / near a major base,
- leader under temporary pressure,
- multi-day pullback after strength,
- relative strength despite market weakness,
- stock being tracked for a continuation setup.

---

# 9.4 Reference Low

A deterministic Busted setup requires a defined level.

Possible hierarchy:

```text
1. current pullback swing low
2. previous daily low
3. obvious short-term support low
4. prior intraday swing low
```

Recommended deterministic default:

```python
reference_low =
    lowest_low_of_previous_K_15m_bars
```

or, for a daily pullback:

```python
reference_low =
    prior_day_low
```

Best practice:

Store:

```json
{
  "reference_type": "prior_day_low",
  "reference_price": 213.40
}
```

Do not let the LLM choose a different low after seeing the result.

---

# 9.5 Undercut

The level must actually be broken.

```python
undercut_pct =
    intraday_low / reference_low - 1
```

Condition:

```python
undercut_pct < 0
```

Configurable minimum penetration to filter single-tick noise:

```yaml
min_undercut_pct: 0.001
```

Example:

```text
reference low = 100
new low       = 99.80
undercut      = -0.20%
```

---

# 9.6 What Should Happen if Breakdown Is Real?

Expected bearish behaviour:

```text
break low
→ stops fire
→ new sellers join
→ price continues lower
```

Busted requires the opposite:

```text
break low
→ stops fire
→ price does NOT continue lower
→ price rapidly reclaims
```

This failed follow-through is the core information.

---

# 9.7 Reversal Window

Source description:

After the important low is breached, the trader wants a strong U-turn in the next **2–3 bars**, roughly **30–45 minutes** on a 15-minute chart.

Sooner is better.

If the reversal takes too long, quality deteriorates.

Therefore:

```yaml
busted:
  timeframe_minutes: 15
  reversal_bars_max: 3
```

Equivalent:

```text
maximum confirmation window = 45 minutes
preferred = <= 30 minutes
```

---

# 9.8 Deterministic "Strong U-Turn"

This phrase must be formalized.

Recommended Version 1:

After undercut:

```python
reclaim_reference =
    close <=? NO
```

Correct:

```python
reclaim_reference =
    close_of_confirmation_bar > reference_low
```

Require additionally one or more:

```python
confirmation_close_position =
    (close - low) / max(high - low, epsilon)

strong_close =
    confirmation_close_position >= 0.70
```

and:

```python
reversal_range_pct =
    (confirmation_close - post_undercut_low) / post_undercut_low
```

Configurable threshold:

```yaml
min_reversal_from_low_pct: 0.0075
```

Alternative structural confirmation:

```python
break_reversal_bar_high = price > reversal_bar_high
```

Recommended Busted trigger:

```python
BUSTED_CONFIRM =
    undercut_occurred
    and bars_since_undercut <= 3
    and close > reference_low
    and close_location_value >= 0.70
```

Optional stronger confirmation:

```python
and price > prior_15m_bar_high
```

---

# 9.9 Busted — Entry

Three deterministic modes.

## Mode A — Reclaim entry

```python
entry = first trade above reference_low after undercut
```

Earliest but noisy.

## Mode B — Reversal-bar close

```python
entry = close of first 15m bar that:
        closes back above reference_low
        and has strong close location
```

Balanced.

## Mode C — Reversal-bar high break

```python
entry = reversal_bar_high + tick
```

Most conservative/reproducible.

**Recommended for backtesting:** Mode C.

---

# 9.10 Busted — Stop

Natural structural stop:

```python
stop = post_undercut_low - tick
```

Risk check:

```python
stop_distance_pct =
    (entry - stop) / entry
```

If:

```python
stop_distance_pct > configured_max_stop_pct
```

then:

```text
NO TRADE
```

Example config:

```yaml
max_stop_pct: 0.025
```

---

# 9.11 Busted — Failure Conditions

Before entry:

```text
price undercuts and keeps falling
no reclaim within 3 x 15m bars
weak bounce only
reversal occurs but stop becomes too wide
daily setup itself breaks structurally
market liquidity fails
```

After entry:

```text
post-undercut low is broken → exit
```

---

# 9.12 Busted — Compact Rule

```text
GOOD DAILY STOCK
      +
IMPORTANT LOW
      +
UNDERCUT
      +
EXPECTED SELLING FAILS
      +
FAST RECLAIM / U-TURN
      +
TIGHT STRUCTURAL STOP
      =
BUSTED
```

ASCII:

```text
important low ──────────────────────┐
                                    │
price              ╲                │
                    ╲               │
                     ●───────────────┘
                      ╲
                       ●  ← undercut / stops triggered
                       │
                       │ sellers should take control here
                       │ but fail
                       ╰────●
                             ╲
                              ●─────► reclaim = BUSTED
```

Invalid:

```text
important low ──────────────────────
                    ╲
                     ●
                      ╲
                       ●
                        ╲
                         ●
                          ╲
                           ●──────► genuine breakdown
```

---

# 10. Strong Start vs Busted

| Dimension | Strong Start | Busted |
|---|---|---|
| Family | continuation | reversal / failed breakdown |
| Primary frame | daily + opening minutes | daily + 15m |
| Core clue | demand present immediately | selling fails after stop-run |
| Trigger location | near beginning of new upside move | below/around important low |
| Confirmation | gap holds + opening strength | undercut + quick reclaim |
| Main opponent trapped | late sellers / absent sellers | breakdown sellers + stopped longs |
| Typical stop | opening/day low or tight % | undercut low |
| Time sensitivity | first few minutes | next 2–3 x 15m bars |
| Best use | qualified tight continuation | quality stock pulling back / shakeout |
| Common error | buying gap after stock already extended | buying every falling stock |

---

# 11. Recommended Deterministic Classifier

The rule engine should output one of:

```text
NO_SETUP
DAILY_CANDIDATE
STRONG_START_ARMED
STRONG_START_TRIGGERED
STRONG_START_REJECTED
BUSTED_ARMED
BUSTED_UNDERCUT
BUSTED_TRIGGERED
BUSTED_EXPIRED
INVALIDATED
```

Never output fuzzy states like:

```text
"maybe strong start"
"looks busted-ish"
"probably valid"
```

If desired, confidence may refer to **data quality**, not whether the system feels optimistic.

Example:

```json
{
  "state": "BUSTED_TRIGGERED",
  "data_quality": 0.98
}
```

---

# 12. Rule Engine Pseudocode

## 12.1 Strong Start

```python
def detect_strong_start(daily, intraday, cfg):

    if not daily_setup_valid(daily, cfg):
        return "NO_SETUP"

    if is_extended(daily, cfg):
        return "STRONG_START_REJECTED"

    prev_close = daily.prev_official_close
    session_open = intraday.session_open

    gap_pct = session_open / prev_close - 1

    if gap_pct < cfg.ss.min_gap_pct:
        return "STRONG_START_REJECTED"

    if gap_pct > cfg.ss.max_gap_pct:
        return "STRONG_START_REJECTED"

    window = intraday.first_minutes(cfg.ss.observation_minutes)

    opening_drawdown = window.low.min() / session_open - 1

    if opening_drawdown < -cfg.ss.max_opening_drawdown_pct:
        return "STRONG_START_REJECTED"

    if window.close.iloc[-1] < session_open:
        return "STRONG_START_REJECTED"

    rvol = opening_relative_volume(intraday, cfg)

    if cfg.ss.require_rvol and rvol < cfg.ss.min_opening_rvol:
        return "STRONG_START_REJECTED"

    entry = window.high.max() + cfg.tick_size
    stop = window.low.min() - cfg.tick_size

    risk_pct = (entry - stop) / entry

    if risk_pct > cfg.ss.max_stop_pct:
        return "STRONG_START_REJECTED"

    return {
        "state": "STRONG_START_TRIGGERED",
        "entry": entry,
        "stop": stop,
        "gap_pct": gap_pct,
        "opening_rvol": rvol,
        "risk_pct": risk_pct
    }
```

---

## 12.2 Busted

```python
def detect_busted(daily, bars15, cfg):

    if not daily_setup_valid(daily, cfg):
        return "NO_SETUP"

    ref = determine_reference_low(daily, bars15, cfg)

    undercut_bar = first_bar(
        bars15.low < ref * (1 - cfg.busted.min_undercut_pct)
    )

    if undercut_bar is None:
        return "BUSTED_ARMED"

    post = bars15.next_bars(
        undercut_bar,
        cfg.busted.reversal_bars_max
    )

    for bar in post:

        close_location = (
            (bar.close - bar.low) /
            max(bar.high - bar.low, 1e-9)
        )

        reclaimed = bar.close > ref

        strong_close = (
            close_location >=
            cfg.busted.min_close_location
        )

        if reclaimed and strong_close:

            entry = bar.high + cfg.tick_size
            stop = min(
                x.low
                for x in bars15.between(undercut_bar, bar)
            ) - cfg.tick_size

            risk_pct = (entry - stop) / entry

            if risk_pct <= cfg.busted.max_stop_pct:
                return {
                    "state": "BUSTED_TRIGGERED",
                    "entry": entry,
                    "stop": stop,
                    "reference_low": ref,
                    "bars_to_reversal":
                        bar.index - undercut_bar.index,
                    "risk_pct": risk_pct
                }

    return "BUSTED_EXPIRED"
```

---

# 13. Suggested Configuration File

```yaml
engine:
  tick_size: 0.05
  official_close_source: NSE_EOD

daily_setup:
  ma_type: SMA
  trend_ma: 20
  slope_lookback_days: 5

  tightness:
    recent_days: 3
    comparison_days: 20
    max_range_ratio: 0.60

  volume_contraction:
    enabled: true
    recent_days: 3
    comparison_days: 20
    max_ratio: 0.80

  extension:
    enabled: true
    max_3d_return: 0.15
    max_5d_return: 0.22
    max_distance_from_20dma: 0.12

strong_start:
  enabled: true
  observation_minutes: 3

  min_gap_pct: 0.001
  max_gap_pct: 0.10

  max_opening_drawdown_pct: 0.005
  require_close_above_open: true

  require_rvol: true
  min_opening_rvol: 1.50

  entry_mode: OPENING_WINDOW_HIGH_BREAK
  max_stop_pct: 0.02

busted:
  enabled: true
  timeframe_minutes: 15

  reference_mode: PRIOR_DAY_OR_PULLBACK_LOW
  min_undercut_pct: 0.001

  reversal_bars_max: 3
  min_close_location: 0.70
  require_close_above_reference: true

  entry_mode: REVERSAL_BAR_HIGH_BREAK
  max_stop_pct: 0.025
```

**Important:** Values in this YAML are starting parameters for a deterministic implementation, **not claims that these exact numbers are universal rules**.

---

# 14. LLM Contract

The LLM is allowed to do:

```text
✓ explain why a rule passed
✓ explain why a rule failed
✓ compare two valid candidates
✓ identify missing data
✓ summarize setup context
✓ describe conflicts between evidence
✓ identify which threshold caused rejection
✓ generate a human-readable trade card
```

The LLM is forbidden to do:

```text
✗ change a threshold
✗ ignore a failed condition
✗ invent OHLCV values
✗ infer a valid setup from chart aesthetics alone
✗ move the stop because "the stock looks strong"
✗ create a new reference low after seeing the reversal
✗ call a delayed reversal "Busted" after the expiry window
✗ call an extended gap a Strong Start when max-gap failed
✗ upgrade NO_SETUP to a trade
```

---

# 15. LLM Input Schema

```json
{
  "symbol": "ABC",
  "timestamp": "2026-09-20T09:18:00+05:30",

  "daily": {
    "close": 100.0,
    "sma20": 96.5,
    "sma20_slope_5d": 1.8,
    "recent_correction_pct": -8.4,
    "tightness_ratio": 0.48,
    "volume_contraction_ratio": 0.63,
    "return_3d": 0.02,
    "return_5d": 0.03,
    "distance_from_20dma": 0.036,
    "daily_setup_valid": true
  },

  "strong_start": {
    "gap_pct": 0.018,
    "opening_drawdown_pct": -0.001,
    "opening_return_pct": 0.006,
    "opening_rvol": 2.3,
    "rule_state": "STRONG_START_TRIGGERED",
    "entry": 102.55,
    "stop": 101.40
  },

  "busted": null
}
```

---

# 16. LLM Output Schema

The LLM should be constrained to something like:

```json
{
  "setup": "STRONG_START",
  "rule_state": "TRIGGERED",
  "action": "ENTER",
  "entry": 102.55,
  "stop": 101.40,

  "explanation": [
    "Daily setup passed before the session.",
    "Stock opened 1.8% above the previous official close.",
    "The opening was retained during the observation window.",
    "Opening relative volume was 2.3x.",
    "The calculated stop remained inside the maximum risk threshold."
  ],

  "failed_rules": [],
  "missing_data": [],
  "llm_override": false
}
```

If deterministic state is rejected:

```json
{
  "setup": "STRONG_START",
  "rule_state": "REJECTED",
  "action": "NO_TRADE",
  "failed_rules": [
    "opening_drawdown_exceeded"
  ],
  "llm_override": false
}
```

The model may not return `"ENTER"` when the rule engine returns `"REJECTED"`.

---

# 17. Rule Priority

When rules conflict:

```text
1. DATA VALIDITY
2. LIQUIDITY / EXECUTION SAFETY
3. DAILY SETUP VALIDITY
4. EXTENSION FILTER
5. ENTRY-SETUP RULES
6. STOP/RISK FEASIBILITY
7. CONTEXT / RANKING
8. LLM EXPLANATION
```

An attractive explanation at level 8 can never override levels 1–6.

---

# 18. Hard Rules vs Ranking Features

Not every desirable feature should become a hard gate.

## Hard gate examples

```text
daily setup valid
not grossly extended
valid reference low for Busted
undercut actually occurred
Busted reversal happened within configured window
Strong Start gap not beyond maximum
stop distance <= risk maximum
```

## Ranking features

```text
relative strength
sector leadership
number of constructive high-volume bars in base
52-week-high proximity
large prior move / "fast mover"
quality of weekly structure
base depth
base age
number of prior shakeouts
opening RVOL
```

This avoids overfitting the setup into a 20-condition monster.

---

# 19. Candidate Scoring — Optional

The system can rank candidates **after** hard rules pass.

Example only:

```python
score = (
    20 * normalize(relative_strength)
  + 15 * normalize(prior_force)
  + 15 * normalize(tightness_quality)
  + 10 * normalize(volume_contraction_quality)
  + 10 * normalize(sector_strength)
  + 15 * normalize(entry_quality)
  + 15 * normalize(risk_efficiency)
)
```

But:

```text
score NEVER converts FAIL → PASS.
```

A 95/100 stock that violates the trigger is still:

```text
NO TRADE
```

---

# 20. Anti-Hallucination Rules for the LLM

System prompt fragment:

```text
You are not permitted to infer missing market values.

Treat rule_engine_state as authoritative.

You may only recommend ENTER when rule_engine_state is a triggered state.

You may not reinterpret a failed threshold.

If a required field is absent, output DATA_INCOMPLETE.

Do not use chart aesthetics as a substitute for numerical inputs.

Separate:
1. observed facts,
2. deterministic rule results,
3. contextual interpretation.

Never merge these categories.
```

---

# 21. Example — Strong Start Pass

Input:

```text
daily setup valid              YES
20DMA rising                    YES
recent correction              YES
tightness                       YES
volume contracted               YES
3-day extension                 2.5%
gap                             +1.4%
first 3m low vs open            -0.1%
first 3m close vs open          +0.6%
opening RVOL                    2.1x
entry-to-stop distance          1.1%
```

Output:

```text
STRONG_START_TRIGGERED
```

Reason:

```text
good setup
+ positive gap
+ gap held
+ immediate progress
+ participation
+ tight risk
```

---

# 22. Example — Strong Start Fail

Input:

```text
daily setup valid              YES
gap                             +3.0%
first 3m low vs open            -2.2%
first 3m close vs open          -1.5%
opening RVOL                    2.7x
```

Despite large volume:

```text
STRONG_START_REJECTED
```

Why:

The opening did not hold.

High volume accompanied by immediate price failure is not the intended behaviour.

---

# 23. Example — Busted Pass

```text
daily setup valid              YES
reference low                  500
15m bar low                    496
undercut                       -0.8%
next bar closes               503
close location                 82%
bars since undercut            1
reversal bar high             504
post-undercut low             496
entry                          504.05
stop                           495.95
risk                           1.61%
```

Output:

```text
BUSTED_TRIGGERED
```

Interpretation:

```text
The obvious low broke.
Selling should have accelerated.
It did not.
Price reclaimed the level within one 15-minute bar.
The reversal closed strongly.
The risk remained compact.
```

---

# 24. Example — Busted Fail

```text
reference low                  500
price breaks                   499
then                           496
then                           493
then                           491
45 minutes later              492
```

Output:

```text
BUSTED_EXPIRED
```

Do not call it a seller trap.

The breakdown produced follow-through.

---

# 25. Event Logging

Every evaluation should be logged.

Example:

```json
{
  "symbol": "ABC",
  "strategy": "BUSTED",
  "candidate_id": "ABC_2026-09-20",
  "reference_low": 500.0,
  "undercut_time": "10:45",
  "undercut_pct": -0.008,
  "reclaim_time": "11:00",
  "bars_to_reclaim": 1,
  "close_location": 0.82,
  "entry": 504.05,
  "stop": 495.95,
  "risk_pct": 0.0161,
  "result_state": "TRIGGERED",
  "config_version": "1.0"
}
```

This is essential for later validation.

---

# 26. Backtest / Validation Plan

Do not judge the rule by a handful of famous winners.

For each strategy separately measure:

```text
number of candidates
number triggered
number rejected
win rate
average win
average loss
median win
median loss
expectancy
MAE
MFE
stop-out rate
same-day stop-out rate
1R/2R/5R/10R frequency
time to +1R
time to -1R
slippage
gap-risk loss
market-regime split
market-cap split
liquidity split
sector split
```

Most important:

```python
expectancy =
    P(win) * AvgWin
    -
    P(loss) * AvgLoss
```

A 40% win rate can be excellent if the payoff distribution is strongly asymmetric.

---

# 27. Threshold Optimization Rules

Do **not** tune every threshold on the full dataset.

Recommended:

```text
TRAIN PERIOD
    ↓
choose broad sensible parameter ranges
    ↓
VALIDATION PERIOD
    ↓
freeze parameters
    ↓
OUT-OF-SAMPLE TEST
    ↓
WALK-FORWARD
```

Avoid:

```text
try 500 parameter combinations
pick the one with highest CAGR
declare edge
```

That is likely overfitting.

---

# 28. Parameter Sensitivity Test

A real setup should not collapse if a parameter moves slightly.

Example Strong Start:

```text
observation window:
2 min
3 min
4 min
5 min
```

If only exactly `3 minutes` works, question the robustness.

Example Busted:

```text
reversal window:
2 bars
3 bars
4 bars
```

If the edge vanishes outside one exact value, inspect for curve fitting.

---

# 29. Strategy Separation

Do not merge Strong Start and Busted into one score.

They express opposite microstructure ideas.

```text
STRONG START
"buyers showed up immediately"

BUSTED
"sellers were given their chance and failed"
```

They can share a candidate universe, but should remain separate event detectors.

---

# 30. Recommended Production Flow

```text
EOD
│
├─ scan universe
├─ calculate daily features
├─ reject illiquid names
├─ reject structurally poor names
├─ find qualified daily setups
└─ produce tomorrow watchlist
          │
          ▼
NEXT SESSION
│
├─ Strong Start watcher
│    ├─ gap?
│    ├─ hold?
│    ├─ RVOL?
│    └─ risk compact?
│
└─ Busted watcher
     ├─ important low hit?
     ├─ undercut?
     ├─ failure to follow through?
     ├─ reclaim within 2–3 bars?
     └─ risk compact?
          │
          ▼
RULE ENGINE OUTPUT
          │
          ▼
LLM EXPLANATION / UI CARD
          │
          ▼
HUMAN OR EXECUTION ENGINE
```

---

# 31. Minimal Version for an LLM System Prompt

```text
There are two primary entry systems.

1. STRONG START
Use only on a pre-qualified daily continuation setup:
- rising/uptrending structure,
- recent correction or rest,
- recent tight price action,
- preferably reduced volume during tightness,
- not already extended.

At the next session:
- price must open above the previous official close,
- the gap must not be excessively large,
- wait for the configured opening observation window,
- price must hold near/above its opening price,
- early price behaviour must show demand,
- early relative volume should confirm if enabled,
- the required stop must remain inside the configured risk limit.

Only the deterministic rule engine may mark STRONG_START_TRIGGERED.

2. BUSTED
Use only on a pre-qualified daily stock.
- define an important reference low before the event,
- price must undercut that low,
- the expected selling follow-through must fail,
- price must reclaim strongly within the configured reversal window,
- on a 15-minute implementation this is normally within 2–3 bars,
- sooner reversals are higher quality,
- the stop belongs below the post-undercut low,
- reject if required stop exceeds risk limits.

Only the deterministic rule engine may mark BUSTED_TRIGGERED.

Never override deterministic states.
Never invent missing data.
Never change thresholds.
Never convert a failed setup into a trade because a chart looks attractive.
```

---

# 32. Key Failure Modes to Guard Against

## Strong Start

```text
- confusing any gap-up with Strong Start
- ignoring that the stock already ran 20–40%
- using LTP instead of official previous close
- interpreting high opening volume as bullish despite price failure
- entering before the observation rule is satisfied
- widening the stop after entry
```

## Busted

```text
- buying every undercut
- choosing the reference low retrospectively
- accepting a slow reversal hours later
- ignoring genuine downside follow-through
- applying a 15m reversal trick to a poor daily stock
- calling a dead-cat bounce a valid Busted without reclaim criteria
```

---

# 33. What Should Remain Discretionary Until Tested

Do not pretend the following are objectively solved if they are not:

```text
- exact definition of "good daily setup"
- exact amount of prior force required
- exact tightness threshold
- exact maximum acceptable Strong Start gap
- exact opening hold tolerance
- exact minimum opening RVOL
- exact best reference low hierarchy for Busted
- exact undercut depth
- exact definition of a "strong" U-turn
- exact stop percentage
- exact market-regime sizing multiplier
- exact sector-strength weighting
```

These belong in configuration and should be resolved through evidence.

---

# 34. Recommended First Implementation

For a first working version, keep it deliberately simple.

```text
DAILY CANDIDATE
- close > rising SMA20
- at least one recent correction/rest
- last 3 bars materially tighter than recent history
- not extended over last 3–5 days
- adequate traded value

STRONG START
- open > previous official close
- gap <= configured max
- first 3 min do not materially lose open
- close after 3 min >= open
- opening RVOL >= configured threshold
- stop below first-3-min low <= 2%

BUSTED
- daily candidate valid
- predefined low
- 15m bar undercuts it
- within next 2–3 15m bars price closes back above it
- reversal bar closes in upper portion of its range
- entry above reversal-bar high
- stop below undercut low <= configured max
```

Build this first.

Do not add ten more indicators until this version is tested.

---

# 35. Final Mental Model

```text
Strong Start:
    "Demand reveals itself immediately."

Busted:
    "Supply gets its chance and fails."
```

Everything else is implementation detail.

The deterministic program should answer:

```text
WHAT HAPPENED?
```

The LLM may answer:

```text
WHY DOES THAT MATTER?
```

The LLM should never decide:

```text
WHAT HAPPENED?
```

when the answer can be calculated directly from price and volume.

---

# 36. Source Basis

This specification was built from the supplied Manas Arora course/interview material, especially discussions covering:

- Strong Start as an early continuation entry after a qualified daily setup.
- Rising 20DMA / uptrend, correction, narrow-range action and volume contraction.
- Waiting several minutes after the open rather than blindly buying at 09:15.
- Gap-up behaviour where the opening price holds and the stock begins moving upward.
- Use of very tight structural or percentage stops.
- Busted / shakeout logic where an important low is undercut, expected selling fails, and the stock reverses.
- 15-minute monitoring for Busted entries.
- Preference for a strong U-turn within roughly the next 2–3 bars / 30–45 minutes, with faster reversal preferred.
- The principle that intraday entry tactics must only be used on a stock that is already attractive on the daily chart.

The exact configurable numeric thresholds proposed in this document should be treated as **research hypotheses**, not immutable rules.


---

# 37. Optional Intraday Context & Execution Layer — Umang Framework

> **PROVENANCE WARNING**
>
> The rules in this section come from the supplied **Umang / StocksGeeks intraday interview material**, not from Manas Arora.
>
> They may be used as:
>
> - market-environment filters,
> - liquidity filters,
> - execution-quality filters,
> - intraday trade-management rules,
> - or as a separate intraday strategy family.
>
> They must **not** be silently relabeled as Manas Strong Start or Busted rules.

The source framework is environment-first:

```text
MARKET ENVIRONMENT
        ↓
TRADEABLE STOCK?
        ↓
INTRADAY STRUCTURE
        ↓
ENTRY
        ↓
RISK / TRADE MANAGEMENT
```

This contrasts slightly with the Manas-focused architecture:

```text
QUALIFIED DAILY STOCK
        ↓
ENTRY SETUP
Strong Start / Busted
        ↓
RISK
```

The two can coexist if provenance and strategy state are kept separate.

---

# 38. Intraday Universe Qualification

## 38.1 Liquidity

Source rule:

On a 1-minute chart, Umang wants approximately:

```text
volume value >= 0.5 CR
```

for normal-size intraday participation.

Below this, he reduces size.

Deterministic feature:

```python
minute_traded_value =
    close_1m * volume_1m
```

If data vendor directly provides traded value, use the vendor value.

Config:

```yaml
umang_intraday:
  min_1m_traded_value_cr: 0.50
```

Classification:

```python
if traded_value_cr >= 0.50:
    liquidity_state = "NORMAL_SIZE_ALLOWED"
else:
    liquidity_state = "REDUCED_SIZE_ONLY"
```

Do not interpret this threshold as a universal market-liquidity law.

It is a source-stated personal operating rule.

---

# 39. ADR / Movement Capacity

Umang explicitly avoids slow stocks with ADR around 2–2.5% and prefers roughly:

```text
ADR > 3%
```

The deeper idea is not the exact number.

It is:

```text
DOES THIS STOCK HAVE ENOUGH INTRADAY MOVEMENT CAPACITY
TO PAY FOR EXECUTION RISK?
```

Deterministic:

```python
adr20_pct =
    mean((high - low) / previous_close over last 20 sessions)
```

Example:

```yaml
min_adr20_pct: 0.03
```

Then:

```python
movement_capacity_pass =
    adr20_pct >= min_adr20_pct
```

---

# 40. "Thrust Power"

Umang uses "thrust power" to describe whether the stock has demonstrated the ability to produce large directional candles.

This should not be implemented as an LLM visual impression.

Possible deterministic features:

```python
max_daily_range_252d
max_daily_gain_252d
count_days_gain_gt_7pct
count_days_gain_gt_10pct
count_days_range_gt_10pct
```

Source example:

Repeated 7–14% expansion candles indicate high thrust power.

A simple implementation:

```python
thrust_power_score =
    (
        0.50 * percentile_rank(max_daily_gain_252d)
      + 0.25 * percentile_rank(count_days_gain_gt_7pct)
      + 0.25 * percentile_rank(max_daily_range_252d)
    )
```

Or keep it simpler:

```python
thrust_power_pass =
    max_daily_gain_252d >= configured_threshold
```

Suggested initial config:

```yaml
min_historical_expansion_day_pct: 0.10
```

This is a `CONFIG` formalization.

The source idea is stronger than the exact threshold.

---

# 41. Intraday Time Windows

Umang divides the trading day into three operational windows.

```text
OPENING:
09:15–10:15
highest priority

MID-MARKET:
~10:30–13:00/13:30
lower priority

END-OF-DAY:
13:30–15:30
rarely traded by him
```

Machine representation:

```yaml
session_windows:
  opening:
    start: "09:15"
    end: "10:15"

  mid_market:
    start: "10:30"
    end: "13:30"

  end_of_day:
    start: "13:30"
    end: "15:30"
```

Strategy implications:

```text
Strong Start:
naturally belongs in OPENING

Busted:
may occur any time,
but source implementation should record session window

Umang Spot Burst:
mostly OPENING,
selectively MID-MARKET
```

---

# 42. 4.5R Market Breadth Filter

Umang's environment filter:

```text
4.5R =
(% stocks up >= 4.5%)
/
(% stocks down >= 4.5%)
* 100
```

Define:

```python
pct_up_4_5 =
    count(return_today >= 0.045) / universe_size * 100

pct_down_4_5 =
    count(return_today <= -0.045) / universe_size * 100

four_point_five_R =
    pct_up_4_5 / pct_down_4_5 * 100
```

Zero-denominator handling:

```python
if pct_down_4_5 == 0:
    four_point_five_R = +inf
```

Source operating levels:

```text
< 400:
avoid / weak environment

400+:
tradeable

~800–900:
good environment for more mid-market participation
```

Config:

```yaml
breadth_4_5R:
  avoid_below: 400
  strong_above: 800
```

Important:

The supplied material states this rule, but does not provide a statistical validation dataset.

Therefore classify it as:

```text
SOURCE RULE
+
UNVALIDATED EDGE
```

not:

```text
PROVEN MARKET LAW
```

---

# 43. VWAP Respect Environment Filter

Umang also uses the behaviour of multiple active stocks around VWAP as a real-time market-quality signal.

Constructive environment:

```text
stocks test VWAP
→ hold/reclaim cleanly
→ continue higher
```

Weak environment:

```text
multiple candidates repeatedly lose VWAP
within the opening period
```

Possible deterministic breadth feature:

```python
vwap_hold_rate =
    stocks_that_tested_and_reclaimed_vwap /
    stocks_that_tested_vwap
```

Example classification:

```yaml
vwap_environment:
  min_sample_size: 10
  weak_hold_rate: 0.30
  strong_hold_rate: 0.60
```

These thresholds are implementation hypotheses.

The core source principle is:

```text
if many active stocks cannot hold VWAP,
intraday long conditions are poor.
```

---

# 44. Umang Intraday Setup Family — Spot Burst

This is a **separate strategy family**.

Do not merge it with Strong Start.

## Concept

Required sequence:

```text
FIRST LEG UP
      ↓
TIGHT BASE
      ↓
BASE REMAINS ABOVE VWAP
      ↓
BREAKOUT
```

Umang specifically says:

```text
no first up-leg
=
not a valid Spot setup
```

and:

```text
down-base below VWAP
=
avoid
```

---

# 45. Spot Burst State Machine

```text
[NO_SETUP]
    │
    │ first directional leg up
    ▼
[FIRST_LEG_CONFIRMED]
    │
    │ tight consolidation
    ▼
[BASE_FORMING]
    │
    ├── base below VWAP ─────> [REJECTED]
    │
    ├── long/choppy base ────> [LOW_QUALITY]
    │
    └── tight above-VWAP base
                 ▼
           [SPOT_ARMED]
                 │
                 ├── opening anticipation mode
                 │
                 └── mid-market volume-confirmation mode
                              ▼
                         [TRIGGERED]
```

---

# 46. Spot Burst — First Leg

Define:

```python
leg_start = local_intraday_low
leg_end   = subsequent_local_high

leg_pct =
    leg_end / leg_start - 1
```

The source does not provide one universal minimum percentage.

Therefore:

```yaml
spot:
  min_first_leg_pct: CONFIG
```

Possible initial test range:

```text
1.5%
2.0%
2.5%
3.0%
```

Use parameter sensitivity analysis rather than choosing the best backtest value blindly.

---

# 47. Spot Burst — Base Location

Primary high-quality form:

```python
base_low > VWAP
```

or more tolerant:

```python
fraction_of_base_bars_above_vwap >= threshold
```

Example:

```yaml
min_base_bars_above_vwap_ratio: 0.80
```

Ranking:

```text
A:
base remains above VWAP

B:
brief undercut below VWAP, then fast reclaim with volume

C:
base remains below VWAP
REJECT
```

---

# 48. Spot Burst — Base Tightness

Possible deterministic measures:

```python
base_range_pct =
    (max(base_high) - min(base_low)) / base_midprice

base_atr_ratio =
    base_range / intraday_ATR_reference

base_duration_bars
```

Reject very long / choppy bases in mid-market.

Example:

```yaml
spot:
  max_base_bars_opening: 20
  max_base_bars_midmarket: 12
  max_base_range_pct: 0.02
```

These are implementation parameters, not source-stated exact rules.

---

# 49. Opening vs Mid-Market Entry Logic

Umang distinguishes these explicitly.

## Opening

Anticipation is allowed.

Meaning:

```text
good structure
+
tight base
+
controlled risk
=
entry may occur before obvious breakout
```

## Mid-market

Anticipation quality drops.

Require volume confirmation.

Deterministic mid-market trigger:

```python
volume_confirmation =
    breakout_bar_volume >
    median(volume of previous N intraday bars) * multiplier
```

Example:

```yaml
midmarket_breakout_volume_multiplier: 1.5
```

Then:

```python
SPOT_MIDMARKET_TRIGGER =
    spot_armed
    and breakout_above_base
    and volume_confirmation
```

---

# 50. Umang Entry Order Policy

Source:

```text
LIMIT ORDERS ONLY
```

Reason:

Avoid slippage.

Also:

```text
split entry into tranches when liquidity is thin
```

Possible deterministic execution policy:

```yaml
orders:
  preferred_type: LIMIT
  max_slippage_bps: 20
  tranches:
    enabled: true
    max_tranches: 3
```

If limit order is not filled:

```text
MISSED_TRADE
```

not:

```text
CHASE_AT_ANY_PRICE
```

This is operationally important.

---

# 51. Intraday Stops

Umang's source preference:

```text
~1–1.5% tight stop
```

and structure-based references such as:

```text
volume candle low
last swing low
```

Deterministic:

```python
structural_stop =
    min(volume_confirmation_bar_low, last_swing_low)

max_allowed_stop =
    entry * (1 - max_stop_pct)

stop =
    max(structural_stop, max_allowed_stop)
```

Example:

```yaml
max_stop_pct: 0.015
```

If the structure needs more room than the maximum:

```text
NO TRADE
```

---

# 52. Daily Risk Budget

Source:

```text
~1–1.5% maximum daily risk
```

Implementation:

```python
daily_risk_used =
    realized_losses_today
    +
    open_risk_of_current_positions
```

Block new trades if:

```python
daily_risk_used >= daily_risk_budget
```

Config:

```yaml
daily_risk_budget_pct: 0.015
```

Important:

This is **daily account risk**, not per-trade stop percentage.

Do not confuse:

```text
trade stop width
```

with:

```text
account capital at risk.
```

---

# 53. Position Size / Exposure

Source:

For liquid stocks:

```text
~25–30% position allocation
```

and typically:

```text
max ~3 open positions
```

with occasional fourth only when risk has reduced.

Deterministic risk-based sizing is preferable:

```python
risk_per_share =
    entry - stop

allowed_account_risk =
    account_equity * risk_fraction

shares =
    floor(allowed_account_risk / risk_per_share)
```

Then apply allocation cap:

```python
max_position_value =
    account_equity * max_position_allocation
```

Final:

```python
position_value =
    min(risk_based_position_value,
        max_position_value)
```

Config example:

```yaml
max_position_allocation: 0.30
max_open_positions: 3
```

---

# 54. Consecutive Stop-Out Rule

Source:

After approximately:

```text
2 consecutive stop-outs
```

Umang often stops trading.

Machine implementation:

```python
if consecutive_stopouts >= 2:
    new_trade_permission = False
```

Optional configurable exception:

```yaml
max_consecutive_stopouts: 2
```

One source example mentions 3 stop-outs despite the rule.

This should be recorded as a **rule violation**, not used to silently redefine the rule.

---

# 55. Sector Alignment

Source:

Strong sector alignment can justify prioritising multiple names from the same theme.

Deterministic sector features:

```python
sector_return_1d
sector_return_5d
sector_breadth
sector_relative_strength
count_sector_members_gt_4_5pct
```

Possible rank:

```python
sector_score =
    zscore(sector_return_1d)
    +
    zscore(sector_breadth)
    +
    zscore(sector_relative_strength)
```

Use this for candidate ranking.

Do **not** let sector strength override:

```text
failed stop rule
failed liquidity rule
failed daily setup
failed trigger
```

---

# 56. Intraday Trailing / Exit Framework

Source choices:

```text
50 EMA:
default ideal trail

VWAP:
more room

10 / 20 EMA:
tighter trail in weak conditions
```

This is naturally expressed as a regime-dependent trailing policy.

Example:

```python
if breadth_state == "WEAK":
    trail = EMA10_or_EMA20
elif breadth_state == "NORMAL":
    trail = EMA50
elif breadth_state == "STRONG":
    trail = VWAP_or_EMA50
```

This is a derived systematization of the source.

---

# 57. Parabolic Exit

Source:

On a parabolic move:

```text
~18–19% gain
→ book rather than chase final move into 20% UC
```

Machine implementation:

```python
if intraday_return >= parabolic_exit_pct:
    exit_action = "BOOK"
```

Example:

```yaml
parabolic_exit_pct: 0.18
```

This should be applied only where the exchange price-limit context makes the 20% ceiling relevant.

---

# 58. Upper-Circuit Candidate Handling

Source logic:

For names behaving like potential UC candidates:

```text
trail with 50 EMA
```

because they may pause and restart.

This can be a separate trade-management state:

```text
NORMAL_INTRADAY
PARABOLIC
UC_CANDIDATE
```

Do not allow the LLM to assign `UC_CANDIDATE` purely from enthusiasm.

Define it quantitatively.

Possible inputs:

```text
intraday return
distance to circuit
volume expansion
repeated tight bases
sector strength
```

---

# 59. How Umang's Framework Can Interact With Strong Start

Strong Start and Umang opening logic overlap in **execution philosophy** but are not identical.

Useful combination:

```text
MANAS DAILY STRONG-START CANDIDATE
        +
UMANG LIQUIDITY PASS
        +
ADR / THRUST PASS
        +
OPENING WINDOW
        +
VWAP HOLDS
        +
GOOD 4.5R ENVIRONMENT
        =
HIGHER-QUALITY INTRADAY STRONG-START CANDIDATE
```

Recommended implementation:

```python
strong_start_core = manas_rule_engine()

umang_context = {
    "liquidity_pass": ...,
    "adr_pass": ...,
    "thrust_pass": ...,
    "breadth_state": ...,
    "vwap_environment": ...
}
```

Then:

```text
Strong Start trigger remains determined by Strong Start rules.

Umang fields modify:
- ranking
- size
- trade permission
- trail aggressiveness

They do NOT rewrite the Strong Start definition.
```

---

# 60. How Umang's Framework Can Interact With Busted

Potentially useful context:

```text
Busted candidate
+
liquid fast-moving stock
+
strong sector
+
VWAP reclaim
=
better contextual quality
```

But avoid circular logic.

A valid Busted remains:

```text
predefined low
→ undercut
→ failed downside follow-through
→ quick reclaim
```

VWAP may be an additional confirmation, not a replacement.

Example:

```python
busted_triggered = manas_busted_rule()

busted_quality_score += (
    w1 * vwap_reclaim
  + w2 * sector_strength
  + w3 * thrust_power
)
```

Never:

```python
if vwap_reclaim:
    busted_triggered = True
```

---

# 61. Combined Strategy Provenance Schema

Every rule result should include its source.

Example:

```json
{
  "strategy": "STRONG_START",

  "core_rule": {
    "source": "MANAS",
    "state": "TRIGGERED"
  },

  "context": {
    "umang_liquidity_pass": true,
    "umang_adr_pass": true,
    "umang_thrust_pass": true,
    "umang_4_5R": 720,
    "umang_vwap_environment": "HEALTHY"
  },

  "final_trade_permission": true
}
```

This avoids strategy contamination.

---

# 62. Combined Trade Permission Matrix

| Manas Trigger | Umang Environment | Suggested System Action |
|---|---|---|
| PASS | GOOD | trade normally |
| PASS | NEUTRAL | trade / reduced rank |
| PASS | BAD | configurable: skip or reduce size |
| FAIL | GOOD | **NO TRADE** |
| FAIL | BAD | **NO TRADE** |

Critical rule:

```text
CONTEXT CAN DOWNGRADE A VALID TRADE.

CONTEXT CANNOT UPGRADE AN INVALID CORE TRIGGER.
```

---

# 63. Suggested Combined Configuration

```yaml
strategy_provenance:
  preserve_source_labels: true

manas:
  strong_start:
    enabled: true
  busted:
    enabled: true

umang_context:
  enabled: true

  liquidity:
    min_1m_traded_value_cr: 0.50

  adr:
    min_adr20_pct: 0.03

  thrust:
    enabled: true
    min_historical_expansion_day_pct: 0.10

  breadth_4_5R:
    enabled: true
    avoid_below: 400
    strong_above: 800

  vwap_environment:
    enabled: true

  daily_risk:
    max_account_risk_pct: 0.015

  position:
    max_allocation_pct: 0.30
    max_open_positions: 3

  stopouts:
    max_consecutive: 2

  execution:
    preferred_order_type: LIMIT
    max_tranches: 3
```

---

# 64. LLM Rules for Multi-Source Strategy Material

The LLM must preserve source identity.

Allowed:

```text
"Strong Start passed under the Manas rule set.
Umang's intraday context is also supportive because liquidity,
ADR and breadth filters passed."
```

Not allowed:

```text
"Manas requires 4.5R > 400."
```

That would be false attribution.

Likewise:

```text
"Umang's Spot Burst is a Busted setup."
```

is incorrect.

They are separate structures.

---

# 65. Additional LLM Input Fields

```json
{
  "market_context": {
    "four_point_five_R": 720,
    "breadth_state": "TRADEABLE",

    "vwap_hold_rate": 0.68,
    "vwap_environment": "HEALTHY"
  },

  "stock_intraday_profile": {
    "adr20_pct": 0.041,
    "liquidity_1m_cr": 1.2,
    "thrust_power_score": 0.84,
    "sector_state": "LEADING"
  }
}
```

LLM output may say:

```text
"Core Strong Start is valid.
Intraday environment is supportive.
Liquidity is adequate.
No contextual downgrade applies."
```

---

# 66. Additional Audit Fields

Every trade log should store:

```text
core_strategy_source
core_strategy_version

context_source
context_version

4.5R at trigger
VWAP environment
ADR
1m traded value
thrust power
sector rank

time window
opening / mid-market / EOD

position allocation
account risk
consecutive losses before trade

order type
fill status
slippage
```

This allows later analysis such as:

```text
Does 4.5R > 400 actually improve Strong Start expectancy?

Does VWAP alignment improve Busted outcomes?

Does thrust power predict MFE?

Does restricting to ADR > 3% improve returns after slippage?

Are limit-order missed trades more costly than saved slippage?
```

Those questions should be answered from data rather than assumed.

---

# 67. Critical Validation Questions

The Umang framework contains several plausible but unverified rules.

These are excellent candidates for falsification:

```text
1. Does 4.5R < 400 genuinely reduce long-side expectancy?

2. Is 0.5 CR 1-minute traded value the right liquidity threshold,
   or merely a personal comfort rule?

3. Does ADR > 3% improve net expectancy after higher volatility
   and slippage are included?

4. Does "thrust power" add predictive information once ADR,
   market cap and relative volume are already known?

5. Does an above-VWAP Spot base outperform a VWAP reclaim base?

6. Does waiting for volume confirmation mid-market improve
   expectancy enough to offset later entries?

7. Do 10/20 EMA trails in weak breadth outperform a universal
   50 EMA trail?

8. Does stopping after two consecutive losses improve
   distribution of daily returns, or simply cut off later recovery trades?
```

Do not encode these as eternal truths before testing.

---

# 68. Combined Production Architecture

```text
                         EOD / PRE-MARKET
                               │
                               ▼
                    ┌──────────────────────┐
                    │ DAILY UNIVERSE       │
                    │ Manas-style quality  │
                    │ + ADR + liquidity    │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ WATCHLIST            │
                    │ Strong Start armed   │
                    │ Busted candidates    │
                    │ Spot candidates      │
                    └──────────┬───────────┘
                               │
                         LIVE SESSION
                               │
          ┌────────────────────┼─────────────────────┐
          │                    │                     │
          ▼                    ▼                     ▼
  STRONG START             BUSTED               SPOT BURST
  Manas core               Manas core            Umang core
          │                    │                     │
          └────────────┬───────┴──────────┬──────────┘
                       │                  │
                       ▼                  ▼
              UMANG CONTEXT FILTERS   RISK ENGINE
              4.5R / VWAP / ADR       daily loss cap
              thrust / liquidity      exposure / stops
                       │                  │
                       └────────┬─────────┘
                                ▼
                        TRADE PERMISSION
                                │
                                ▼
                             EXECUTION
                                │
                                ▼
                          LLM EXPLANATION
```

Important separation:

```text
RULE ENGINE
decides validity

RISK ENGINE
decides permission / size

LLM
explains both
```

---

# 69. Updated Minimal Mental Model

```text
MANAS STRONG START:
"Demand reveals itself immediately."

MANAS BUSTED:
"Supply gets its chance and fails."

UMANG SPOT BURST:
"Momentum appears, pauses constructively above VWAP,
then expands again."

UMANG ENVIRONMENT FILTER:
"Do not treat every intraday setup equally;
first ask whether the market is rewarding momentum."
```

This gives the system four separate concepts instead of blending everything into one vague "price-action score."

---

# 70. Source Basis — Umang Intraday Material

The supplied Umang / StocksGeeks report explicitly documents:

- 1-minute liquidity around 0.5 CR as a working threshold.
- Preference for ADR above roughly 3%.
- "Thrust power" as demonstrated ability to make large candles.
- Opening, mid-market, and end-of-day operating windows.
- The 4.5R breadth ratio and the personal avoid-below-400 rule.
- Opening VWAP pullback / reclaim structures.
- A first-leg-up requirement for Spot Burst.
- Preference for tight bases above VWAP.
- Rejection of persistent down-bases below VWAP.
- Opening anticipation entries versus mid-market volume confirmation.
- Limit-order execution and tranche-based entries.
- Tight 1–1.5% stop preference.
- Approximately 1–1.5% maximum daily account risk.
- Approximately 25–30% allocation in liquid stocks.
- Roughly three simultaneous positions.
- Stopping after approximately two consecutive stop-outs.
- Sector alignment.
- 50 EMA / VWAP / 10–20 EMA trailing choices.
- Booking parabolic moves around 18–19% rather than chasing the final move into a 20% upper circuit.

The report also explicitly notes that these are mostly stated personal rules and anecdotes rather than statistically demonstrated edges.

Therefore this specification should preserve the distinction:

```text
SOURCE-STATED RULE
≠
EMPIRICALLY VALIDATED EDGE
```
