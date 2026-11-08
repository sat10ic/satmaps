# SatMaps technical terms — Issue 9 wording reference

Attribution-ID: attr-satmaps-luna-s46-technical-terms-20261003-001

Use these short definitions at the first relevant screen or help label. Keep the
source term, units, period, formula, and warning beside the data. This is a
project glossary; it does not certify ASD-STE100 compliance.

| Term | Plain definition used in SatMaps | Source constraint |
| --- | --- | --- |
| ADTV | Average daily traded value. The map filter uses ₹ crore; the source label gives its session window. | Do not imply that past traded value guarantees liquidity at a future order. |
| ADR | Average daily range. SatMaps' `adr20` is the 20-session average range as a percentage of close. | Keep `%` and the 20-session window. |
| ATR | Average true range. It measures price movement and includes gaps from the prior close. | An ATR measure is not a stop or fill price. `ATRP` is ATR as a percent of price. |
| EMA | Exponential moving average. Recent closing prices have more weight. | Keep the period, such as 10-session EMA. |
| SMA | Simple moving average. It is the arithmetic mean of closing prices over the stated period. | Keep the period and daily/weekly basis. |
| EOD | End of day. The data describes a completed market session; it is not a live quote. | Keep the session date visible. |
| F&O | Futures and options. | Use the full words on first use. |
| IPO | Initial public offering. The listing date is an event date, not proof of source refresh time. | Unknown listing identity or age stays unknown. |
| SME | Small and medium enterprise listing segment. | Keep it separate from mainboard when the source supports the split. |
| RRG | Relative Rotation Graph. It compares sector relative strength and momentum with the named market series. | Name the benchmark and source; do not imply a buy signal. |
| RS | Relative strength. Here it is the return difference from the stated index or universe over the same session window. | State benchmark, window, and whether the value is percentage points. |
| pp | Percentage points. It is the difference between two percentage values. | Do not replace `pp` with `%` when reporting an RS difference. |
| rVol | Relative volume. It is a volume ratio; the nearby label states the comparison window and whether the baseline is a mean or median. | Do not call one high-volume session a trend. |
| RMV | Relative Measured Volatility. The source score describes range tightness or expansion; lower values are tighter. | The score is context, not an entry. Keep the source thresholds. |
| VCP | Volatility contraction pattern. It describes a pattern of contracting price ranges. | A pattern label does not establish a tested outcome. |
| EP | Episodic pivot. A setup label for a price/volume event in the source rules. | Do not expand the label into a recommendation. |
| T2T | Trade-to-trade. The BE-series rule requires delivery and does not permit an intraday exit. | Keep the exchange-series condition. |
| R | One unit of risk: the entry-to-stop distance for the plan. | State the calculation basis; do not imply a guaranteed return. |
| R:R | Reward-to-risk ratio: target distance divided by stop distance. | Keep target and stop as the source values. |
| OHLCV | Open, high, low, close, and volume. | Use the source's actual bar dates and values. |
| EPS | Earnings per share. `YoY` means year over year. | Keep the reported period and source. |

Source terms and constraints: `ui/js/copy.js`, `ui/js/levels.js`,
`ui/js/indicators.js`, `build_theme_matrix.py`, and the active desktop payload
contract. New UI text should use `ui/js/copy.js` as the single tooltip registry
and this file as the shared term reference.
