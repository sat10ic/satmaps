# Stock axes: field guide (15 Nov 2026)

File: `web/public/data/stock_axes.json`, built by `web/tools/build_stock_axes.py` (checks: `web/tools/test_build_stock_axes.py`).
It holds the data side of eight build-graph nodes. Screens read it; no screen reads it yet.

Every value in it is **descriptive**: it says what a stock or the market looks like tonight. None of them is a tested edge, and none carries a tier. The rule id behind each word is in `_meta.rules`. Show it on hover.

Layout: `_meta` (session, rules, definitions, sources, layer data dates, counts), `market` (one block for the night), `sizing_profiles` (three profile columns), `rows.<SYMBOL>` (one per liquid stock, cash-like funds removed).

Where to show each field, by screen:
- **COMMAND**: the row and its sizing drawer.
- **SETUPS**: the setup row.
- **MARKET**: the behaviour rows.
- **Stock card**: the overlay opened from any row.
- **LAB**: the evidence tables.
- **READ / DESK**: the market read band.

The beginner wording in the last column contains no verdict words. Fill in the numbers from the row.

## Market block (`market`)

| Field | Plain meaning | Screen | Beginner wording |
|---|---|---|---|
| `state`, `breadth_pct_above_50d_average` | Tonight's market state, from the share of liquid stocks above their 50-day average (60%+ rising, 40% or less falling, otherwise choppy). | READ band, DESK, MARKET header | "Market: choppy. 53% of stocks are above their 50-day average." |
| `current_run.sessions`, `current_run.median_past_run` | How many sessions in a row this state has lasted, and the median length of its past runs. | READ band, DESK strip | "Choppy for 5 sessions. Choppy spells usually last about 4." |
| `current_run.past_runs_that_reached_this_length`, `of_those_went_longer` | Of the past runs that lasted this long, how many lasted longer. | DESK strip (hover), LAB | "11 earlier choppy spells got this far; 8 of them went on longer." |
| `sentence` | All of the above in one plain sentence. | READ band (one line) | print as is |
| `next_session.<from>.to.<to>` (`count`, `p`, `thin`) | After a session in one state, how often the next session was in each state. Counts are given so thin cells show. | LAB table (3×3 heat grid, counts in cells) | "After a choppy day, the next day was choppy 120 times out of 146." |
| `ahead_5_sessions.<from>.to.<to>` | The same, five sessions later. | LAB table (second grid) | "Five days after a choppy day, the market was still choppy 74 times out of 142." |
| `*.thin` | The cell has fewer than 20 cases, so treat it as a rough count. | LAB (grey the cell, dotted border) | "few cases: rough" |
| `run_lengths.<state>` (`median`, `q1`, `q3`, `min`, `max`, `lengths`, `runs`) | How long each state's spells lasted (completed spells only). | LAB (strip plot of `lengths` per state, median tick) | "Rising spells: 14 so far; half lasted 4 sessions or fewer." |
| `scored_from`, `sessions_scored` | The history behind the table (from 11 Mar 2025 here: the first 62 sessions of the store build the history a state needs). | LAB footnote | "Based on 414 sessions since March 2025." |
| `stop_trust.word` | One reading for the night: how often tight stops on liquid stocks were hit within 3 sessions over the last month, compared with earlier months. | MARKET behaviour row ("How reliable stops are today"); rule id on hover | "Stops: about usual this month." |
| `stop_trust.hit_within_3_pct`, `normal.median_of_past_readings_pct`, `normal.q1_pct`, `normal.q3_pct` | The month's hit share and the usual range. | MARKET row (small bar: usual range band, tonight's tick) | "43% of tight stops were hit within 3 days. The usual range is 38–50%." |
| `stop_trust.honest_note` | This measures noise against a tight stop; it is not a tested edge. | MARKET row hover | print as is |
| `groups.themes.<name>` / `groups.industries.<name>` (`members`, `move_20d_median_pct`, `above_50d_pct`, `rank`, `of`, `word`) | Tonight's group table behind each stock's L4. | MARKET groups panel (ranked bars), stock card hover | "Refineries: 9th of 97 groups, members up 9.5% in a month." |

## Per stock (`rows.<SYMBOL>`)

| Field | Plain meaning | Screen | Beginner wording |
|---|---|---|---|
| `theme`, `industry`, `close`, `normal_day_pct` | The stock's group, tonight's close and its normal day range (%). | context only (already on rows) | — |
| `rs_velocity.rs_change_20d` | How far its strength rank moved in 20 sessions, in percentile points. | SETUPS row, COMMAND row (small up/down arrow plus number) | "Strength rank +32 in a month." |
| `rs_velocity.word` | rising (+10 or more), fading (−10 or less), otherwise flat. | SETUPS row, COMMAND row (word chip) | "strength rising" / "strength fading" / "strength flat" |
| `rs_velocity.now`, `then` | The strength rank now and 20 sessions ago (0–100). | stock card hover | "Beats 66 of 100 stocks now; beat 34 a month ago." |
| `stop_trust.word` | How often a tight stop (the engine's LOW3 stop) was hit within 3 sessions by this stock's ordinary noise, relative to other liquid stocks tonight: the lowest, middle and top thirds get the three words, so each word covers about a third of stocks every night whatever the market does. Always show `hit_within_3_pct` beside the word. | stock card plan block, COMMAND drawer (next to the stop) | "Tight stops on this stock: get hit often (56%; a typical stock 44%)" / "coin-flip" / "hold usually" |
| `stop_trust.hit_within_3_pct`, `entries`, `hits`, `liquid_median_pct` | The numbers behind the word. | stock card hover | "Hit 63 of 113 times (56%); a typical stock: 44%." |
| `garch.word` | How calm or wild the stock's day-to-day moves are tonight against its own last year (GARCH). | stock card price pane, SETUPS row | "Moves: squeezed" (compressed) / "normal" / "wide" (expanded) |
| `garch.sigma_pct`, `pctile_own_250`, `median_sigma_own_250` | Expected size of tomorrow's move in % and where that sits in the stock's last 250 sessions. | stock card hover (a 0–100 gauge with tonight's tick) | "Expected daily move 2.1%, higher than 96 of its last 100 days." |
| `garch.status` | ok / too_short (under 250 sessions) / fit_failed / not_computed; no word unless ok. | stock card (grey "not enough history") | "Not enough history yet." |
| `base.label` | UP_BASE: the current weekly base sits at or above the previous one. DOWN_BASE: it sits lower. Empty when there is no current and previous weekly base. | stock card weekly pane (label in the pane corner) | "Up base: this base is higher than the last one." / "Down base: this base is lower than the last one." |
| `base.detail` | For a down base: HIGH_SUPPLY (heavy selling on the drop, 20%+ deep) or REPAIRING. | stock card weekly pane hover | "lower base, still repairing" / "lower base after heavy selling" |
| `base.duration_ratio`, `drop_volume_ratio`, `failed_pivot_cuts` | Base length against the previous base, drop volume against it, and the closes back under the pivot. | stock card hover | "This base is 1.4× as long as the last one." |
| `dvwap120.value` | The average price paid for the shares actually delivered over the last 120 sessions ("big buyers' cost"). | stock card price pane (a dashed horizontal line), COMMAND row chip | "Delivered shares cost about ₹1,275 on average." |
| `dvwap120.close_vs_pct`, `close_vs_normal_days` | How far tonight's close is from that cost, in % and in normal days. | COMMAND row chip, stock card | "5% above big buyers' cost (2.2 normal days)." |
| `dvwap120.flag` | The node's zone: close −5% to +3% of the cost, quiet range (ATR10/ATR50 ≤ 0.70), delivery 65%+ tonight and ticket size growing. Registered UNTESTED. | COMMAND row chip (only when true) | "Near big buyers' cost, quiet, with heavy delivery." |
| `dvwap120.conditions` (`zone`, `atr`, `deliv`, `ticket`), `atr10_atr50`, `delivery_pct_today`, `ticket_x` | Which of the four parts hold. | stock card hover (four ticks) | "In the zone ✓ · quiet ✗ · delivery ✓ · bigger tickets ✓" |
| `backdrop.layers.L0`–`L7` | The eight-layer backdrop: world rates, nerves, fund flows, market, the stock's own group, foreign holding, pattern, IPO class. Each layer's data date is in `_meta.layer_dates`. | SETUPS row, COMMAND row (one line) | — |
| `backdrop.group` (`name`, `kind`, `rank`, `of`) | The stock's own group tonight (theme, or industry when the theme is too small). | SETUPS/COMMAND row, stock card | "Group Refineries: 9th of 97." |
| `backdrop.sentence` | Tonight's readings first, then the older ones with their date. | SETUPS row and COMMAND row (one line, under the name) | print as is |
| `backdrop.missing` | Why a layer is empty. | hover on the sentence | print as is |
| `sizing.entry`, `stop`, `engine_plan_shares` | The engine's plan (poly_read, same session) and its own share count (1% risk, 25% cap). | COMMAND sizing drawer header | "Plan: buy near ₹1,339.70, stop ₹1,324.00." |
| `sizing.profiles.<NAME>` = [shares, position ₹, risk ₹, binding] | What each profile gives on ₹1,50,000, and which cap set it (risk / notional_25pct / volume_5pct). | COMMAND sizing drawer: three columns ULTRA_HIGH · STANDARD_1PCT · SHADOW_0_5PCT | "Your profile: 27 shares (₹36,172), risking ₹424. Capped at a quarter of the account." |
| `sizing.adv_shares_20` | Average daily volume over 20 sessions (for the 5% cap). | drawer hover | "Trades about 2.2 crore shares a day." |

## Sizing profiles (`sizing_profiles`)

| Field | Plain meaning | Screen | Beginner wording |
|---|---|---|---|
| `<NAME>.risk_per_trade_pct`, `heat_pct`, `max_positions` | The spec's numbers for each profile. | COMMAND drawer column headers | "Aggressive: 2% a trade, 12% open in total, up to 8 stocks." |
| `<NAME>.alias_of` | The profile in `config/risk.json` that this name stands for (ULTRA_HIGH, HIGH, BALANCED). | drawer hover | — |
| `<NAME>.single_position_notional_cap_pct`, `adv_cap_pct` | No stock can take more than 25% of the account or more than 5% of a day's volume. | drawer footnote | "No stock gets more than a quarter of the account." |
| `<NAME>.differs_from_config` | Where the spec's numbers differ from `config/risk.json`. For SHADOW_0_5PCT: heat 5 vs 4, positions 10 vs 6. The file follows the spec (5% heat, 10 positions), not `risk.json`'s BALANCED (4%, 6); `spec_vs_config` says so on the payload (decision taken on the owner's behalf, 15 Nov). | drawer hover | — |
| `<NAME>.role` | ULTRA_HIGH is the owner's primary profile; the other two are comparison columns only (SHADOW cannot be selected). | drawer (grey the two comparison columns) | "normal profile" / "cautious profile" |

## Stale layers

`_meta.layer_dates` and `_meta.stale_inputs` name each older input and its date. On 13 Nov these are:
- L0 to 4 Nov;
- L1, L2, L5, L6 and L7 to 8 Nov;
- the group membership to 8 Nov.

Show the date beside any older layer, as the sentence already does. Do not hide the layer.
