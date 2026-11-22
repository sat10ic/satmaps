# Situation map: where the runners came from (22 Nov 2026)

Owner, 22 Nov: "find the edge cases from within the randomness". **This is an exploratory map, not a pass/fail test.** It was not registered as one; its cuts were written in `tools/research/situation_map.py` before any number was seen. Every figure describes 2020-04-01 .. 2026-11-17 and is a lead to follow, not a rule. Numbers: `design/data/situation_map.json`. 2,413 leader signals (a stock entering the strongest 5 in 100 over 63 sessions) on 1,322 evenings; everything from the next open.

## The one thing that held in every year and every kind of market

| Situation on the evening | Signals | Rose 30%+ in 60 sessions, per 100: leaders v any stock | Fell 15%+, per 100: leaders v any stock | 20 sessions v average | 60 sessions v average | Middle leader at 60 |
|---|---|---|---|---|---|---|
| all leader signals | 2,413 | 25.8 v 15.8 (1.63x) | 40.5 v 29.6 | +0.09% | +0.22% | -4.11% |
| 2021 | 284 | 34.5 v 19.6 (1.76x) | 37.0 v 26.4 | +0.76% | +1.37% | -5.76% |
| 2022 | 361 | 22.7 v 10.6 (2.14x) | 51.0 v 38.1 | +1.29% | +0.12% | -2.70% |
| 2023 | 412 | 38.3 v 23.6 (1.63x) | 23.3 v 12.2 | +0.38% | +2.66% | -0.94% |
| 2024 | 519 | 22.5 v 15.6 (1.44x) | 50.1 v 37.2 | -0.62% | -1.91% | -6.38% |
| 2025 | 498 | 15.7 v 10.4 (1.51x) | 43.0 v 31.5 | -0.57% | -2.32% | -4.33% |
| 2026 | 339 | 26.5 v 17.3 (1.53x) | 35.1 v 29.3 | -0.06% | +3.40% | -3.69% |

- **A leader was about 1.6 times as likely as any stock to close 30% or more higher within 60 sessions** (25.8 in 100 against 15.8). The lift was between 1.44 and 2.14 in each of the six years. This is the steadiest finding in the whole project outside the slow monthly rule.
- **The same leaders were about 1.4 times as likely to close 15% or more lower** (40.5 against 29.6). They are not better stocks on average (the average result is about level; the middle leader lost 4.11% against the average stock): they are stocks where more happens, in both directions, with a little more of it upward.
- So the question a trader faces is not "which signal" but "how do I hold a basket of these so that the 26 in 100 pay for the 40 in 100". The slow monthly rule is one answer that worked on the replay: many small positions, no exit price, a loser leaves when its rank fades, a winner is never trimmed.

## By kind of market

| Situation on the evening | Signals | Rose 30%+ in 60 sessions, per 100: leaders v any stock | Fell 15%+, per 100: leaders v any stock | 20 sessions v average | 60 sessions v average | Middle leader at 60 |
|---|---|---|---|---|---|---|
| helping | 1,291 | 26.0 v 16.5 (1.57x) | 40.7 v 26.9 | -0.46% | +0.22% | -4.11% |
| hurting | 532 | 27.4 v 17.1 (1.61x) | 36.5 v 30.1 | +0.97% | -0.05% | -2.93% |
| mixed | 590 | 23.9 v 13.1 (1.82x) | 43.7 v 35.3 | +0.48% | +0.46% | -5.06% |
| breadth falling over 5 sessions | 939 | 26.5 v 15.8 (1.68x) | 39.3 v 29.5 | +0.87% | +0.91% | -3.69% |
| breadth flat | 574 | 28.4 v 15.8 (1.8x) | 37.8 v 28.3 | -0.47% | +1.34% | -2.47% |
| breadth rising over 5 sessions | 900 | 23.4 v 15.7 (1.49x) | 43.6 v 31.0 | -0.37% | -1.21% | -5.11% |
| helping | breadth falling over 5 sessions | 341 | 25.5 v 16.5 (1.55x) | 44.3 v 25.5 | -0.04% | +0.21% | -5.58% |
| helping | breadth flat | 383 | 30.5 v 16.5 (1.85x) | 36.8 v 25.4 | -0.46% | +2.02% | -2.36% |
| helping | breadth rising over 5 sessions | 567 | 23.3 v 16.5 (1.41x) | 41.3 v 28.9 | -0.70% | -0.99% | -4.03% |
| hurting | breadth falling over 5 sessions | 311 | 28.6 v 17.0 (1.69x) | 34.1 v 29.1 | +1.53% | +1.10% | -1.83% |
| hurting | breadth rising over 5 sessions | 127 | 26.8 v 16.1 (1.66x) | 45.7 v 34.5 | +0.74% | -0.66% | -7.27% |
| mixed | breadth falling over 5 sessions | 287 | 25.4 v 13.8 (1.85x) | 39.0 v 34.5 | +1.22% | +1.52% | -3.64% |
| mixed | breadth rising over 5 sessions | 206 | 21.8 v 13.7 (1.6x) | 48.5 v 34.1 | -0.15% | -2.17% | -8.30% |

Lead, not rule: **in all three kinds of market the leader signals that came after breadth had risen for five sessions did worst at 60 sessions** (-0.99%, -0.66%, -2.17%), and those taken while breadth was flat or falling did better. That is the opposite of "wait for the market to turn up, then buy the leaders". One reading: after a bounce the strongest-5-in-100 list fills with rebound movers. It deserves a look on the long store before anyone leans on it.

## By washout timing, group and stretch

| Situation on the evening | Signals | Rose 30%+ in 60 sessions, per 100: leaders v any stock | Fell 15%+, per 100: leaders v any stock | 20 sessions v average | 60 sessions v average | Middle leader at 60 |
|---|---|---|---|---|---|---|
| 21 to 60 sessions after a washout | 441 | 22.2 v 15.6 (1.43x) | 37.0 v 27.4 | -0.44% | -1.41% | -5.44% |
| no washout in 60 sessions | 1,498 | 26.9 v 14.9 (1.81x) | 42.3 v 29.5 | -0.19% | +0.85% | -3.45% |
| within 20 sessions of a washout | 474 | 25.7 v 18.6 (1.38x) | 38.4 v 32.6 | +1.46% | -0.25% | -5.08% |
| group leading | 248 | 23.8 v 16.3 (1.46x) | 41.9 v 29.3 | +0.60% | -0.61% | -2.95% |
| group not leading | 2,165 | 26.1 v 15.8 (1.65x) | 40.4 v 29.8 | +0.03% | +0.31% | -4.14% |
| between | 793 | 23.6 v 16.0 (1.47x) | 40.0 v 29.1 | -0.74% | -1.07% | -5.23% |
| near its average (under 1.5) | 534 | 26.2 v 17.0 (1.54x) | 37.3 v 28.4 | +0.36% | +0.92% | -3.87% |
| stretched (3+ usual moves over its 20-day average) | 1,086 | 27.3 v 15.3 (1.78x) | 42.5 v 30.0 | +0.55% | +0.82% | -3.29% |
| helping | between | 392 | 25.3 v 16.5 (1.53x) | 39.3 v 25.6 | -1.24% | +0.14% | -4.88% |
| helping | near its average (under 1.5) | 147 | 22.4 v 16.9 (1.32x) | 34.0 v 25.6 | +0.54% | +2.48% | -1.87% |
| helping | stretched (3+ usual moves over its 20-day average) | 752 | 27.1 v 16.5 (1.65x) | 42.8 v 27.2 | -0.24% | -0.18% | -4.08% |
| hurting | between | 173 | 23.1 v 17.7 (1.31x) | 34.7 v 29.5 | +0.28% | -2.37% | -5.22% |
| hurting | near its average (under 1.5) | 261 | 29.5 v 18.9 (1.56x) | 36.4 v 28.1 | +0.81% | +0.28% | -3.04% |
| mixed | between | 228 | 21.1 v 13.8 (1.53x) | 45.2 v 35.0 | -0.65% | -2.17% | -6.38% |
| mixed | near its average (under 1.5) | 126 | 23.8 v 13.7 (1.74x) | 42.9 v 33.0 | -0.78% | +0.42% | -6.39% |
| mixed | stretched (3+ usual moves over its 20-day average) | 236 | 26.7 v 13.3 (2.01x) | 42.8 v 34.9 | +2.24% | +3.02% | -2.56% |

- Within 20 sessions of a washout the first 20 sessions were good (+1.46%) and the 60 were not (-0.25%): fast money, not staying power, in this window.
- A leading group did not help at 60 sessions here (-0.61% against +0.31%), where edge hunt N saw it help at 20 sessions for ratio highs. The two disagree; group leadership stays an open question.
- The best single cell is a stretched leader in a mixed market (+3.02% at 60 sessions, 26.7 runners in 100 against 13.3 for any stock, 236 signals). With a spread of roughly 25 to 30 points per signal at 60 sessions, a cell of a few hundred signals can differ by 2 to 3 points by chance alone. **No two-way cell here stands clear of that.** That is why the next step is a model that takes all the measures together (edge hunt O), not more tables.

## What this map is good for

It says where to aim, not what to buy: leaders do carry more runners, reliably; no simple cut of market state, washout timing, group or stretch separates the runners from the fallers; if anything does, it is a combination, or information this copy does not have (a catalyst, a named buyer, the intraday tape).
