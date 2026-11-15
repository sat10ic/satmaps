# Cloud daily payloads — field guide (15 Nov 2026)

Attribution-ID: attr-satmaps-cloud-daily-payloads-20261115-081 · builder `web/tools/build_cloud_daily.py` · tests `web/tools/test_build_cloud_daily.py` · run `BHAV=<folder> python3 web/tools/build_cloud_daily.py`

**What these are.** Six new files in `web/public/data`, built in the cloud from the NSE daily file alone, dated by the newest session in the files (13 Nov 2026 now). They sit **beside** the nightly payloads that cannot be rebuilt here (`design/PAYLOAD_FRESHNESS_2026-11-15.md`); they do not replace them and do not use their names. Each `cloud_*` file has `_meta`: `session`, `built_utc`, `source` ("NSE daily file only"), `definitions` (plain words, per field), `what_this_is_not`, plus `uses_no_data_after`, `store`, `prices`, `liquid`, `funds`, `fund_screen`. No study verdict is restated: only a playbook id and its plain name are copied from `poly_read.json`, and only when it is for the same session (`playbook`, `playbook_name`; their meaning lives in `poly_read.json`). No tier code appears (fix 088). `_meta.special_sessions` names the special sessions (from `design/data/special_sessions.json`) that the volume normals skip.

**Shared rules.** Prices adjusted with `tools/research/chain_fix_rerun.load_panel_chainfix`. Liquid = `stalk_core.score_day` (20-session median turnover ≥ Rs 5 Cr, 15 of 20 prints, prints today and 62 sessions ago: a stock listed under 63 sessions ago is never liquid). Funds removed = `asym_core.universe` (breadth alone keeps funds in, as the engine measures it). Explosive day = `explosion_core` (upper circuit at the 20% / 10% band, or +10%), counted on `explosion_core.universe_mask` (also Rs 20+). A stock's "norm" = median of the 20 NON-special sessions before today: a special session such as the 8 Nov 2026 Muhurat hour counts for prices but is skipped by every volume, delivery, trades, ticket and turnover normal computed here (house rule, `design/data/special_sessions.json` `volume_excluded`). Values taken from the frozen cores (delivery z, combo tape parts, pocket pivot, 5-vs-55 ticket, 50-session volume) still include it; `cloud_buyers._meta.core_windows_keep_special_sessions` says so. Price comparisons use a 1e-9 relative tolerance so a flat-priced instrument is not flipped by a later split's rescaling.

## 13 Nov 2026 in one look
- **Market** choppy, 5 sessions in a row; breadth 53.26% (55.32 the day before; +13.55 points in 5 sessions, +23.26 in 20); 75.19% above the 20-day, 56.24% above the 200-day; 348 up / 632 down; 3 explosive days; 37 new 52-week highs, 4 lows; median move −0.59%; turnover Rs 1,18,520 Cr (all EQ/BE). Buckets 1 / 5 / 20 sessions (ranked on the 20 latest non-special sessions): large −0.18 / +2.26 / +6.72, mid −0.57 / +2.39 / +3.74, small −0.41 / +2.82 / +0.17.
- **Movers** explosive MSTCLTD (+20.0%, 30x volume), KENNAMET, POWERINDIA; 147 stocks at 2x+ volume, 68 up on 2x+ delivery, 101 at 2x+ trades, 153 at 1.5x+ ticket, 9 gap-ups, 11 gap-downs.
- **Groups** strongest 20-session: sectors Healthcare, Consumer Discretionary; industries Entertainment, Automobiles; themes PSU Banks & PSU Lenders, Capital Markets, Railways. Weakest: IT, Energy; EMS & Electronics theme.
- **Buyers** 551 liquid stocks with at least one footprint; 113 with combo_core's tape-presence flag (2 of 3 parts); 75 up on heavy delivery today.
- **Listings** 556 symbols first seen in the last 250 sessions; 99 carry a listing flag (other series first, possible symbol change, open far from the field, field ≠ issue price).
- **Dates** prices 13 Nov · studies 14 Nov · nightly 8 Nov · index feed 8 Nov · filings: results 7 Nov, announcements 8 Nov, deals 8 Nov, insider 7 Nov, shareholding 26 Oct.

## 1. `cloud_market.json`
| Field | Meaning |
|---|---|
| `today.date` | the session described |
| `today.state` | rising (breadth ≥ 60), falling (≤ 40), else choppy — the engine's rule (`score_day`, same as `poly_read.json` market block) |
| `today.breadth_50d_pct` | % of liquid stocks (funds in) closing above their 50-session average |
| `today.run.state / sessions / counted_from` | sessions in a row in today's state, counted from 11 Mar 2025 (first scorable session) |
| `today.previous_runs[]` | the six runs before, oldest first: `{state, sessions}` |
| `today.breadth_change_5_sessions_pts` | breadth today minus 5 sessions ago, points |
| `today.breadth_change_20_sessions_pts` | same, 20 sessions ago |
| `today.thresholds` | 60 / 40 |
| `today.turnover_buckets.{large,mid,small}.stocks` | stocks in the bucket: today's liquid stocks (funds out) by median turnover of the 20 latest non-special sessions, ranks 1–100 / 101–250 / rest. **Turnover buckets, not index membership** |
| `today.turnover_buckets.*.ret_1d_pct / ret_5d_pct / ret_20d_pct` | equal-weight mean move of today's bucket members over 1 / 5 / 20 sessions |
| `today.above_20d_pct` | % of liquid stocks above their 20-session average (15+ closes) |
| `today.above_200d_pct` | % above the 200-session average (150+ closes; null under 100 stocks) |
| `today.advancers / decliners / unchanged` | liquid stocks (funds out) up / down / flat vs NSE's previous close |
| `today.explosive_days` | explosive days among liquid stocks (funds out, Rs 20+) |
| `today.new_52w_highs / new_52w_lows` | intraday high above (low below) all of the prior 250 sessions; prints on 80% needed |
| `today.median_move_pct` | median close-to-close move of liquid stocks (funds out) |
| `today.turnover_all_cr` | total turnover of all EQ/BE prints, Rs Cr |
| `today.turnover_liquid_cr` | same over liquid stocks (funds out) |
| `today.liquid_stocks / universe_stocks` | liquid count / with funds removed |
| `history_fields` | column names of `history` |
| `history.<field>[]` | one value per session, oldest first, 250 sessions (11 Nov 2025 – 13 Nov 2026): `date, state, breadth_50d_pct, above_20d_pct, above_200d_pct, advancers, decliners, unchanged, explosive_days, new_52w_highs, new_52w_lows, hl_window_sessions` (sessions in the high/low window: 250, fewer where the files start later), `median_move_pct, turnover_all_cr, turnover_liquid_cr, liquid_stocks, universe_stocks, large_1d_pct, mid_1d_pct, small_1d_pct` (bucket 1-session moves) |
| `_meta.history_sessions` | rows in history |

Not: the Nifty-based mood (`market_state.json` router reads `feeds/index_history.jsonl`, last 8 Nov).

## 2. `cloud_movers.json`
| Field | Meaning |
|---|---|
| `counts.<list>` | how many stocks qualified for each list (full count) |
| `lists.<list>.rule` | the plain rule of the list |
| `lists.<list>.sorted_by` | field and direction |
| `lists.<list>.count / shown / names[]` | full count, names shown (≤ 40), the names in order |
| lists | `gainers`, `losers` (by %), `gainers_normal_days`, `losers_normal_days` (by normal days), `explosive`, `volume` (2x+), `delivery` (up, 2x+ delivered qty), `trades` (2x+), `ticket` (1.5x+ rupees per trade), `gap_up`, `gap_down` (open 3%+ from previous close), `new_52w_highs`, `new_52w_lows` |
| `stocks.<sym>.close` | today's close (raw) |
| `.ret_pct` | close vs NSE previous close, % |
| `.normal_days` | ret_pct ÷ normal_day_pct |
| `.normal_day_pct` | 20-session mean of (high/low − 1), % (`score_day` adr) |
| `.vol_x` | volume ÷ median of the 20 sessions before |
| `.deliv_qty` | delivered shares today |
| `.deliv_x` | delivered qty ÷ its 20-session norm |
| `.deliv_pct` | delivered ÷ traded quantity today, % |
| `.deliv_pct_norm` | the stock's median delivery % of the 20 sessions before |
| `.trades / .trades_x` | trades today / ÷ norm |
| `.ticket_rs / .ticket_x` | rupees per trade today / ÷ norm |
| `.gap_pct` | open vs previous close, % |
| `.turnover_cr` | today's turnover, Rs Cr |
| `.explosive / .new_52w_high` | in those lists today |
| `.bucket` | large / mid / small turnover bucket today |
| `.playbook / .playbook_name` | playbook id and plain name copied from `poly_read.json` (same session only) |
| `_meta.universe_stocks / poly_read_session / hl_window_sessions` | universe size, the poly_read date found, high/low window |

Not: `today_slice.json` moves (nightly theme matrix, 8 Nov).

## 3. `cloud_groups.json`
| Field | Meaning |
|---|---|
| `levels.<level>.taxonomy_date / taxonomy_file` | the membership date (8 Nov) and file, on every level |
| `_meta.membership` | taxonomy file and date (`today_slice.json` rows, 8 Nov; themes `config/super_themes.json`). `member_history.json` holds the radar's symbols but no group names, so names come from the file the radar itself reads |
| `levels.{sector,industry,sub_industry,theme}.groups / ranked` | groups with a row / with a rank |
| `levels.*.top[] / bottom[]` | 15 strongest / weakest by 20-session return |
| `rows[].name` | group name |
| `rows[].members_total` | members with a print on or before the session |
| `rows[].members_liquid` | members liquid today (funds out); row needs 4+ |
| `rows[].ret_1d_pct / ret_5d_pct / ret_20d_pct / ret_60d_pct` | equal-weight mean move of today's liquid members |
| `rows[].above_50d_pct` | % of them above their 50-session average |
| `rows[].explosive_last_5` | members with an explosive day in the last 5 sessions |
| `rows[].at_20d_high_today` | members whose high today is the 20-session high |
| `rows[].rank` | rank in level by ret_20d_pct, 1 = strongest |
| `rows[].rank_5_sessions_ago / rank_20_sessions_ago` | same rank on that session with that session's liquid members |
| `rows[].rank_change_5 / rank_change_20` | earlier rank − today's: positive = climbed |
| `rows[].liquid_symbols[]` | today's liquid members |

Not: `cluster_radar.json` lens scores / states, `today_slice.json` groups.

## 4. `cloud_buyers.json`
| Field | Meaning |
|---|---|
| `counts.<sign>` | liquid stocks (funds out) with the sign on today |
| sign `heavy_delivery_up_day` | up today, delivery z > 1 (`explosion_core` deliv_z) |
| sign `pocket_pivot` | up on volume above the largest down-day volume of the 10 before (`explosion_core` pocket) |
| sign `rising_ticket` | median ticket of 5 sessions ≥ 1.25x the 55 before (`combo_core.pp_parts`) |
| sign `delivery_cluster_10` | 3+ heavy-delivery up days in 10 sessions (`combo_core.pp_parts`) |
| sign `delivery_share_rising` | delivered share over 20 sessions ≥ 5 points above the 60 before (`combo_core.pp_parts`) |
| sign `tape_presence_2of3` | 2+ of the three combo parts = `combo_core` PP |
| `rows[].sym / close / ret_pct` | stock, close, move |
| `rows[].signs[] / n_signs` | signs on, how many (rows sorted by n_signs, then 20-session count) |
| `rows[].heavy_delivery_up_days_20` | heavy-delivery up days in 20 sessions |
| `rows[].deliv_z` | today's delivery z |
| `rows[].deliv_pct / deliv_pct_norm` | delivery % today / 20-session norm |
| `rows[].ticket_x_5v55` | ticket 5 sessions ÷ 55 before |
| `rows[].vol_x_50d` | volume ÷ 50-session median (`explosion_core` vol_x) |
| `rows[].tape_parts` | combo tape score 0–3 |
| `rows[].playbook / playbook_name` | playbook id and plain name from `poly_read.json` (same session) |
| `_meta.poly_read_session / core_windows_keep_special_sessions` | poly_read date found; which values come from core windows that still include special sessions |

Not: bulk/block deals, insider, shareholding (feeds end 26 Oct – 8 Nov); not `presence.json`.

## 5. `cloud_listings.json`
| Field | Meaning |
|---|---|
| `count`, `_meta.window_sessions / window_from` | rows; 250-session window and its first date |
| `rows[].sym / first_seen / sessions_since` | first EQ/BE print in these files (they start 11 Dec 2024) and sessions since |
| `rows[].first_series_eqbe` | EQ or BE that day |
| `rows[].first_day.prev_close_field` | NSE's previous-close field on day one (issue price for an IPO; an old close for a relisting/symbol change) |
| `rows[].first_day.open / close / high / low / turnover_cr` | day-one raw values |
| `rows[].first_day.close_vs_prev_field_pct` | day-one close vs that field |
| `rows[].close` | today's close |
| `rows[].high_since / high_since_date` | highest high since day one (today's price scale) and the latest session printing it |
| `rows[].pct_from_high` | close vs that high, % |
| `rows[].base_depth_pct / base_sessions` | fall from the high to the lowest low after it; sessions since the high |
| `rows[].vol_x_post_listing` | volume ÷ median since day one (day one, today and special sessions excluded) |
| `rows[].turnover_20d_median_cr` | median turnover of the last 20 sessions (or since day one) |
| `rows[].liquid_today` | liquid by score_day today |
| `rows[].listing_flags[]` | why it may not be a new listing: another series first (SME move / relisting); field equals the last close of a symbol that stopped the session before (symbol change); open 50%+ from the field; field ≠ ipo.json issue price |
| `rows[].ipo_json_issue` | ipo.json (8 Nov) issue price, cross-check only |
| `rows[].playbook / playbook_name / poly_type` | from `poly_read.json` (liquid stocks only) |
| `_meta.poly_read_session` | poly_read date found |

Not: `ipo.json` (nightly IPO table, 8 Nov). SME listings (SM/ST) are absent until they move to EQ/BE.

## 6. `data_dates.json`
| Field | Meaning |
|---|---|
| `prices` | newest session in the daily files |
| `studies` | newest of `findings.json` `_meta.sessions` |
| `nightly` / `nightly_field` | `freshness.json` `expected` — the masthead's date (`web/src/lib/honesty.ts:33` `mastDate` reads `F.expected`) |
| `index_feed` | last date in `feeds/index_history.jsonl` |
| `other_feeds.{india_vix, fiidii_cash, price_bands, fno_symbols, corp_actions}` | last date of each |
| `filings.{ep_earnings_merged, announcements, deals, deals_short, insider, shareholding, sast, fo_oi, fo_ban, participant_oi, results_backfill}` | last date of each (newest record by the field in `_meta.feed_fields`) |
| `files.<payload>` / `files_field.<payload>` | data date of every file/folder in `web/public/data` and the field it was read from |

## Where each could sit (no UI built; the stale payload named is the one the card reads now)
- **MARKET** — `MK2-HEAD`/`MC-HEAD` mood headline and ribbon (`decision_strip.json`, `mood_calendar.json`, 8 Nov): add beside, not over, a "stocks' breadth" line from `cloud_market.today` (state, breadth, run). `MC-RIVER`/`BreadthRiver` and the MK2 adv/dec strip (`monitor.json` hist.adv/dec/a50, 8 Nov) → `cloud_market.history` advancers/decliners/breadth_50d_pct/above_20d_pct. `MC-HOLD` run length (`market_state.json` transitions) → `today.run` + `previous_runs` (the stocks' state, not the Nifty router's). `MC-LARGE`/`MC-TIERS` (`market_state.json` / `monitor.json`) → `today.turnover_buckets` (label as turnover buckets). `MC-SECTORS`/`MC-INDUSTRIES` (`today_slice.json` groups) → `cloud_groups` sector/industry rows.
- **TODAY** — `TC-MARKETC` "whole market" card (`today_slice.json` statRow / `market_state.json`) → `cloud_market.today` advancers/decliners/median_move/new highs. `TC-MOVES`/`TC-SCATTER` (`today_slice.json` moves/rows) → `cloud_movers` lists (gainers/losers by % and normal days, volume, delivery). `TC-GROUPS`/`TC-QUADBAR` (`today_slice.json` groups) → `cloud_groups` rows (ret_1d/5d, rank_change_5). `TC-INFLOW` (`presence.json`) → `cloud_buyers` counts.
- **TONIGHT** — `TN-MARKET` card 1 and `TN-BREADTH` (`market_state.json`, `mood_calendar.json`, `decision_strip.json`) → `cloud_market.today` beside the 8 Nov mood with its own date. `TN-WATCH`/`TN-BUY-ROWS` (`presence.json`, `setups.json`) → `cloud_buyers.rows` (footprints today) and `cloud_movers.lists.explosive`.
- **COMMAND** — `CC-READYC` / presence wheel (`presence.json`, 8 Nov) → `cloud_buyers` rows (signs, n_signs); `CC-IND`/`GroupsCard` (`today_slice.json`) → `cloud_groups` industry top/bottom; `CC-HEAD-SMALL` (`decision_strip.json`) → `cloud_market.today.state`.
- **FLOW** — `FC-GROUPS`/heat (`today_slice.json` groups.industry up20) → `cloud_groups.levels.industry.rows` (above_50d_pct, at_20d_high_today, ret_20d_pct); `FC-HEAD-SMALL` (`decision_strip.json`) → `cloud_market.today`; `FC-CARD` coil list stays on `setups.json` (no cloud copy).
- **MAP** — `PC-HERO` sector map and `PC-ROT`/`PC-SLOPE` rotation (`today_slice.json`, `edge.json` phase, 8 Nov) → `cloud_groups` sector/industry `ret_*`, `rank_change_5/20`; `PC-B50`/`PC-T-A50` (`today_slice.json` above50) → `rows[].above_50d_pct`; `PC-MOVES` → `cloud_movers` lists.
- **RADAR** — `RC-LIST`/`RC-GLIST` group list (`cluster_radar.json` is already rebuilt fresh in the cloud scratch copy, B class) → `cloud_groups` theme/sub_industry rows can sit beside as plain returns; `RC-TELLC` theme tells (`theme_tells.json`, 8 Nov) → `cloud_groups.levels.theme` explosive_last_5 / at_20d_high_today; `RC-MEM` (`member_history.json`) unchanged.
- **IPO** — `IC-WEEKC`/`IC-RESTC`/`IC-YOUNG` (`ipo.json`, 8 Nov) → `cloud_listings.rows` (first_seen, pct_from_high, base_depth_pct, base_sessions, vol_x_post_listing, listing_flags). Show `listing_flags` so a relisting is not read as an IPO.
- **Masthead / every card** — `data_dates.json` gives each card its own date: prices 13 Nov beside nightly 8 Nov (`freshness.json` expected).

## Checks (run 15 Nov, `BHAV=… python3 web/tools/test_build_cloud_daily.py`)
Breadth vs poly_read, states vs studies, explosive list, no look-ahead (3 cuts), plain-loop 10 stocks and breadth, byte-stable rebuild, plus shape/size/caps/words/dates. Results in the TASKS.md entry of the same date.

## Known limits
- `poly_read.json` breadth was 53.35 on `stalk_core.load_panel` before the chain fix; it is now rebuilt on `web/tools/panel_fixed.py` and gives 53.26, equal to `cloud_market` (one stock, CCAVENUE, has missing prints in its 50-session window and is the only one the fix moves). The test reproduces 53.35 exactly on the old prices.
- The fund screen is one label over the whole store (as in the studies); cut at 6 Nov it differs on 2 symbols (HDFCMID150, MAKEINDIA), neither liquid that session.
- Group names are the 8 Nov taxonomy; a stock renamed or reclassified since is grouped as of then.
- No intraday data, no news, no index.
