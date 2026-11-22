# Recent IPO bases and earnings plays: what actually happened (22 Nov 2026)

Owner's question (22 Nov 2026): "run parallel check if recent IPO bases and earnings plays have yielded good returns, in last few weeks, or the Q3 + Nov period". Code `tools/research/recent_ipo_earnings_check.py`; every number below is read from `design/data/recent_ipo_earnings_check.json`. Prices: NSE daily files 2024-12-11 .. 2026-11-20 (481 sessions), adjusted for bonus and split days. This is a description of what happened, case by case; it is not advice to buy or sell, and nothing here is a tested rule.

**Assumption.** "Q3 + Nov" is read as 1 July to 20 November 2026 (calendar third quarter plus October and November to date) and "last few weeks" as 1 October to 20 November 2026 (inside the first). January to June 2026 is shown beside them for comparison. A case belongs to the window of its signal day (the breakout day, or the results reaction day).

**THE RESULTS FEED ENDS 2026-11-07 (last filing 2026-11-07 20:25).** Results filed after it, i.e. most of the second half of the October-November season, are not in Part B. The feed is refreshed only by the local nightly.

**Every November entry has fewer than 20 sessions after it** (the store ends 20 Nov). Those cases show what exists and say "not yet"; runner and fell-first flags for them are "so far".

## The plain answer

### Part A: IPO bases (breakout from a base, entry at the next open)

- Last few weeks: 1 Oct - 20 Nov 2026: **40 cases**; after 5 sessions (35 with data) middle +0.00%, average -0.95% against any stock -0.60% (average excess -0.35%, 18 of 35 beat it); after 10 sessions (25 with data) middle -6.92%, average -5.10% against any stock -2.09% (average excess -3.02%, 10 of 25 beat it); after 20 sessions (17 with data) middle -12.50%, average -9.98% against any stock -1.70% (average excess -8.28%, 2 of 17 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **1** (any stock would give 12.9 in 100); fell first (1 usual daily move down before 1 up) **17** (any stock 49.2 in 100); in plain percent: +15% at some close 2, -5% before +5% 17; 17 of 40 have all 20 sessions.

- Q3 + Nov: 1 Jul - 20 Nov 2026: **98 cases**; after 5 sessions (92 with data) middle +0.25%, average +0.26% against any stock -0.52% (average excess +0.79%, 47 of 92 beat it); after 10 sessions (82 with data) middle -1.34%, average +0.26% against any stock -1.01% (average excess +1.26%, 39 of 82 beat it); after 20 sessions (74 with data) middle -3.54%, average -1.61% against any stock -1.70% (average excess +0.09%, 31 of 74 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **20** (any stock would give 16.6 in 100); fell first (1 usual daily move down before 1 up) **41** (any stock 54.6 in 100); in plain percent: +15% at some close 24, -5% before +5% 43; 74 of 98 have all 20 sessions.

- Jan-Jun 2026 (comparison): **103 cases**; after 5 sessions (103 with data) middle +0.54%, average +1.87% against any stock +0.89% (average excess +0.99%, 50 of 103 beat it); after 10 sessions (103 with data) middle +2.20%, average +3.51% against any stock +1.21% (average excess +2.31%, 55 of 103 beat it); after 20 sessions (103 with data) middle +1.61%, average +4.12% against any stock +2.42% (average excess +1.70%, 52 of 103 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **30** (any stock would give 28.7 in 100); fell first (1 usual daily move down before 1 up) **44** (any stock 45.5 in 100); in plain percent: +15% at some close 33, -5% before +5% 43; 103 of 103 have all 20 sessions.

Simpler readings of the same listings (entry at the next open):

- first close above the listing day's high, Last few weeks: 1 Oct - 20 Nov 2026: **23 cases**; after 5 sessions (21 with data) middle +0.19%, average +0.19% against any stock +0.42% (average excess -0.23%, 10 of 21 beat it); after 10 sessions (15 with data) middle +6.60%, average +2.29% against any stock +1.20% (average excess +1.09%, 9 of 15 beat it); after 20 sessions (7 with data) middle -7.58%, average -10.66% against any stock -2.99% (average excess -7.67%, 2 of 7 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **1** (any stock would give 20.3 in 100); fell first (1 usual daily move down before 1 up) **6** (any stock 43.1 in 100); in plain percent: +15% at some close 9, -5% before +5% 8; 7 of 23 have all 20 sessions.

- first close above the listing day's high, Q3 + Nov: 1 Jul - 20 Nov 2026: **78 cases**; after 5 sessions (76 with data) middle +0.34%, average +2.12% against any stock -0.21% (average excess +2.32%, 40 of 76 beat it); after 10 sessions (70 with data) middle +1.90%, average +3.04% against any stock -0.44% (average excess +3.48%, 38 of 70 beat it); after 20 sessions (62 with data) middle +0.37%, average +2.29% against any stock -2.47% (average excess +4.76%, 37 of 62 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **13** (any stock would give 18.4 in 100); fell first (1 usual daily move down before 1 up) **25** (any stock 54.9 in 100); in plain percent: +15% at some close 34, -5% before +5% 31; 62 of 78 have all 20 sessions.

- first close above the listing day's high, Jan-Jun 2026 (comparison): **62 cases**; after 5 sessions (62 with data) middle -0.18%, average +0.60% against any stock +0.41% (average excess +0.19%, 28 of 62 beat it); after 10 sessions (62 with data) middle +0.95%, average +3.63% against any stock +0.69% (average excess +2.94%, 31 of 62 beat it); after 20 sessions (62 with data) middle +2.48%, average +6.77% against any stock +1.88% (average excess +4.89%, 36 of 62 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **22** (any stock would give 27.7 in 100); fell first (1 usual daily move down before 1 up) **28** (any stock 49.9 in 100); in plain percent: +15% at some close 22, -5% before +5% 31; 61 of 62 have all 20 sessions.

- a new closing high 20+ sessions after listing, Last few weeks: 1 Oct - 20 Nov 2026: **49 cases**; after 5 sessions (41 with data) middle +0.69%, average +0.06% against any stock -1.08% (average excess +1.13%, 24 of 41 beat it); after 10 sessions (32 with data) middle -4.26%, average -4.59% against any stock -2.84% (average excess -1.74%, 15 of 32 beat it); after 20 sessions (25 with data) middle -9.14%, average -8.14% against any stock -1.86% (average excess -6.28%, 5 of 25 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **3** (any stock would give 12.8 in 100); fell first (1 usual daily move down before 1 up) **20** (any stock 51.7 in 100); in plain percent: +15% at some close 4, -5% before +5% 18; 25 of 49 have all 20 sessions.

- a new closing high 20+ sessions after listing, Q3 + Nov: 1 Jul - 20 Nov 2026: **172 cases**; after 5 sessions (163 with data) middle +0.08%, average +0.43% against any stock -0.62% (average excess +1.06%, 85 of 163 beat it); after 10 sessions (154 with data) middle +0.17%, average +0.98% against any stock -1.02% (average excess +2.00%, 82 of 154 beat it); after 20 sessions (147 with data) middle -2.38%, average -0.83% against any stock -1.62% (average excess +0.79%, 64 of 147 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **33** (any stock would give 17.1 in 100); fell first (1 usual daily move down before 1 up) **73** (any stock 56.9 in 100); in plain percent: +15% at some close 32, -5% before +5% 74; 147 of 172 have all 20 sessions.

- a new closing high 20+ sessions after listing, Jan-Jun 2026 (comparison): **214 cases**; after 5 sessions (214 with data) middle +0.14%, average +1.48% against any stock +0.35% (average excess +1.13%, 110 of 214 beat it); after 10 sessions (214 with data) middle +0.68%, average +3.21% against any stock +0.70% (average excess +2.50%, 112 of 214 beat it); after 20 sessions (214 with data) middle +0.71%, average +4.07% against any stock +2.03% (average excess +2.03%, 106 of 214 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **65** (any stock would give 27.9 in 100); fell first (1 usual daily move down before 1 up) **92** (any stock 49.7 in 100); in plain percent: +15% at some close 57, -5% before +5% 85; 214 of 214 have all 20 sessions.

### Part B: earnings plays (results reactions, liquid seasoned stocks)

**Gap and hold (gap 5%+, close above the open, top third)**

- From the reaction day's OPEN (needs someone watching the open). Last few weeks: 1 Oct - 20 Nov 2026: **5 cases** **Too few to read.**; after 5 sessions (5 with data) middle +7.48%, average +8.01% against any stock +2.10% (average excess +5.92%, 4 of 5 beat it); after 10 sessions (5 with data) middle +13.72%, average +13.93% against any stock +5.29% (average excess +8.64%, 5 of 5 beat it); after 20 sessions (1 with data) middle +31.00%, average +31.00% against any stock +3.47% (average excess +27.53%, 1 of 1 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **5** (any stock would give 42.2 in 100); fell first (1 usual daily move down before 1 up) **0** (any stock 29.6 in 100); in plain percent: +15% at some close 3, -5% before +5% 0; 1 of 5 have all 20 sessions.
- From the NEXT open (an evening decision). Last few weeks: 1 Oct - 20 Nov 2026: **5 cases** **Too few to read.**; after 5 sessions (5 with data) middle +2.60%, average +4.57% against any stock +2.81% (average excess +1.77%, 1 of 5 beat it); after 10 sessions (5 with data) middle +7.23%, average +8.72% against any stock +4.76% (average excess +3.96%, 5 of 5 beat it); after 20 sessions (1 with data) middle +22.49%, average +22.49% against any stock +4.84% (average excess +17.65%, 1 of 1 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **1** (any stock would give 36.1 in 100); fell first (1 usual daily move down before 1 up) **0** (any stock 31.3 in 100); in plain percent: +15% at some close 1, -5% before +5% 0; 1 of 5 have all 20 sessions.
- How much was in the gap (1 cases with 20 sessions): from the previous close to session 20 they moved +38.31% on average, of which the gap was +5.57% and after the open +32.74%; the part after the open was positive in 1 of 1.

- From the reaction day's OPEN (needs someone watching the open). Q3 + Nov: 1 Jul - 20 Nov 2026: **5 cases** **Too few to read.**; after 5 sessions (5 with data) middle +7.48%, average +8.01% against any stock +2.10% (average excess +5.92%, 4 of 5 beat it); after 10 sessions (5 with data) middle +13.72%, average +13.93% against any stock +5.29% (average excess +8.64%, 5 of 5 beat it); after 20 sessions (1 with data) middle +31.00%, average +31.00% against any stock +3.47% (average excess +27.53%, 1 of 1 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **5** (any stock would give 42.2 in 100); fell first (1 usual daily move down before 1 up) **0** (any stock 29.6 in 100); in plain percent: +15% at some close 3, -5% before +5% 0; 1 of 5 have all 20 sessions.
- From the NEXT open (an evening decision). Q3 + Nov: 1 Jul - 20 Nov 2026: **5 cases** **Too few to read.**; after 5 sessions (5 with data) middle +2.60%, average +4.57% against any stock +2.81% (average excess +1.77%, 1 of 5 beat it); after 10 sessions (5 with data) middle +7.23%, average +8.72% against any stock +4.76% (average excess +3.96%, 5 of 5 beat it); after 20 sessions (1 with data) middle +22.49%, average +22.49% against any stock +4.84% (average excess +17.65%, 1 of 1 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **1** (any stock would give 36.1 in 100); fell first (1 usual daily move down before 1 up) **0** (any stock 31.3 in 100); in plain percent: +15% at some close 1, -5% before +5% 0; 1 of 5 have all 20 sessions.
- How much was in the gap (1 cases with 20 sessions): from the previous close to session 20 they moved +38.31% on average, of which the gap was +5.57% and after the open +32.74%; the part after the open was positive in 1 of 1.

- From the reaction day's OPEN (needs someone watching the open). Jan-Jun 2026 (comparison): **22 cases**; after 5 sessions (22 with data) middle +6.61%, average +7.88% against any stock +0.38% (average excess +7.50%, 21 of 22 beat it); after 10 sessions (22 with data) middle +7.94%, average +10.56% against any stock +0.03% (average excess +10.53%, 20 of 22 beat it); after 20 sessions (22 with data) middle +8.81%, average +13.76% against any stock -0.18% (average excess +13.94%, 18 of 22 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **14** (any stock would give 23.2 in 100); fell first (1 usual daily move down before 1 up) **1** (any stock 49.6 in 100); in plain percent: +15% at some close 11, -5% before +5% 1; 22 of 22 have all 20 sessions.
- From the NEXT open (an evening decision). Jan-Jun 2026 (comparison): **22 cases**; after 5 sessions (22 with data) middle +3.28%, average +3.53% against any stock +0.13% (average excess +3.40%, 15 of 22 beat it); after 10 sessions (22 with data) middle +6.81%, average +6.25% against any stock +0.32% (average excess +5.94%, 17 of 22 beat it); after 20 sessions (22 with data) middle +3.42%, average +8.25% against any stock -0.24% (average excess +8.50%, 14 of 22 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **9** (any stock would give 23.2 in 100); fell first (1 usual daily move down before 1 up) **4** (any stock 51.7 in 100); in plain percent: +15% at some close 9, -5% before +5% 7; 22 of 22 have all 20 sessions.
- How much was in the gap (22 cases with 20 sessions): from the previous close to session 20 they moved +23.70% on average, of which the gap was +8.77% and after the open +14.92%; the part after the open was positive in 17 of 22.

**Any gap up of 5%+**

- From the reaction day's OPEN (needs someone watching the open). Last few weeks: 1 Oct - 20 Nov 2026: **26 cases**; after 5 sessions (26 with data) middle -0.80%, average -0.97% against any stock +1.24% (average excess -2.21%, 9 of 26 beat it); after 10 sessions (26 with data) middle +1.96%, average +0.26% against any stock +2.69% (average excess -2.43%, 7 of 26 beat it); after 20 sessions (7 with data) middle -1.32%, average +1.93% against any stock +0.77% (average excess +1.16%, 3 of 7 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **8** (any stock would give 33.2 in 100); fell first (1 usual daily move down before 1 up) **11** (any stock 37.8 in 100); in plain percent: +15% at some close 3, -5% before +5% 10; 7 of 26 have all 20 sessions.
- From the NEXT open (an evening decision). Last few weeks: 1 Oct - 20 Nov 2026: **26 cases**; after 5 sessions (26 with data) middle +1.42%, average -0.25% against any stock +1.57% (average excess -1.81%, 7 of 26 beat it); after 10 sessions (26 with data) middle +3.10%, average +0.32% against any stock +2.47% (average excess -2.15%, 12 of 26 beat it); after 20 sessions (7 with data) middle +3.40%, average +2.61% against any stock +2.00% (average excess +0.61%, 3 of 7 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **4** (any stock would give 29.3 in 100); fell first (1 usual daily move down before 1 up) **10** (any stock 38.6 in 100); in plain percent: +15% at some close 1, -5% before +5% 9; 7 of 26 have all 20 sessions.
- How much was in the gap (7 cases with 20 sessions): from the previous close to session 20 they moved +10.04% on average, of which the gap was +8.19% and after the open +1.84%; the part after the open was positive in 3 of 7.

- From the reaction day's OPEN (needs someone watching the open). Q3 + Nov: 1 Jul - 20 Nov 2026: **26 cases**; after 5 sessions (26 with data) middle -0.80%, average -0.97% against any stock +1.24% (average excess -2.21%, 9 of 26 beat it); after 10 sessions (26 with data) middle +1.96%, average +0.26% against any stock +2.69% (average excess -2.43%, 7 of 26 beat it); after 20 sessions (7 with data) middle -1.32%, average +1.93% against any stock +0.77% (average excess +1.16%, 3 of 7 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **8** (any stock would give 33.2 in 100); fell first (1 usual daily move down before 1 up) **11** (any stock 37.8 in 100); in plain percent: +15% at some close 3, -5% before +5% 10; 7 of 26 have all 20 sessions.
- From the NEXT open (an evening decision). Q3 + Nov: 1 Jul - 20 Nov 2026: **26 cases**; after 5 sessions (26 with data) middle +1.42%, average -0.25% against any stock +1.57% (average excess -1.81%, 7 of 26 beat it); after 10 sessions (26 with data) middle +3.10%, average +0.32% against any stock +2.47% (average excess -2.15%, 12 of 26 beat it); after 20 sessions (7 with data) middle +3.40%, average +2.61% against any stock +2.00% (average excess +0.61%, 3 of 7 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **4** (any stock would give 29.3 in 100); fell first (1 usual daily move down before 1 up) **10** (any stock 38.6 in 100); in plain percent: +15% at some close 1, -5% before +5% 9; 7 of 26 have all 20 sessions.
- How much was in the gap (7 cases with 20 sessions): from the previous close to session 20 they moved +10.04% on average, of which the gap was +8.19% and after the open +1.84%; the part after the open was positive in 3 of 7.

- From the reaction day's OPEN (needs someone watching the open). Jan-Jun 2026 (comparison): **87 cases**; after 5 sessions (87 with data) middle +1.70%, average +0.95% against any stock +0.30% (average excess +0.66%, 45 of 87 beat it); after 10 sessions (87 with data) middle +2.39%, average +1.66% against any stock +0.56% (average excess +1.10%, 43 of 87 beat it); after 20 sessions (87 with data) middle -1.59%, average +2.67% against any stock +0.69% (average excess +1.98%, 41 of 87 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **29** (any stock would give 25.3 in 100); fell first (1 usual daily move down before 1 up) **39** (any stock 51.6 in 100); in plain percent: +15% at some close 23, -5% before +5% 37; 87 of 87 have all 20 sessions.
- From the NEXT open (an evening decision). Jan-Jun 2026 (comparison): **87 cases**; after 5 sessions (87 with data) middle +0.14%, average +0.22% against any stock +0.38% (average excess -0.16%, 38 of 87 beat it); after 10 sessions (87 with data) middle +1.08%, average +1.40% against any stock +0.76% (average excess +0.64%, 44 of 87 beat it); after 20 sessions (87 with data) middle -1.27%, average +2.02% against any stock +0.83% (average excess +1.19%, 39 of 87 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **24** (any stock would give 26.1 in 100); fell first (1 usual daily move down before 1 up) **41** (any stock 50.2 in 100); in plain percent: +15% at some close 20, -5% before +5% 43; 87 of 87 have all 20 sessions.
- How much was in the gap (87 cases with 20 sessions): from the previous close to session 20 they moved +10.81% on average, of which the gap was +7.96% and after the open +2.85%; the part after the open was positive in 40 of 87.

**Strong close without a gap (gap under 5%, day +5%, top third, volume 2x+)**

- From the reaction day's OPEN (needs someone watching the open). Last few weeks: 1 Oct - 20 Nov 2026: **29 cases**; after 5 sessions (29 with data) middle +7.30%, average +8.18% against any stock +2.02% (average excess +6.17%, 24 of 29 beat it); after 10 sessions (29 with data) middle +8.97%, average +8.58% against any stock +3.12% (average excess +5.45%, 22 of 29 beat it); after 20 sessions (4 with data) middle +11.66%, average +10.17% against any stock +2.08% (average excess +8.09%, 4 of 4 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **17** (any stock would give 30.4 in 100); fell first (1 usual daily move down before 1 up) **1** (any stock 29.0 in 100); in plain percent: +15% at some close 12, -5% before +5% 1; 4 of 29 have all 20 sessions.
- From the NEXT open (an evening decision). Last few weeks: 1 Oct - 20 Nov 2026: **29 cases**; after 5 sessions (29 with data) middle +2.12%, average +2.19% against any stock +1.62% (average excess +0.57%, 12 of 29 beat it); after 10 sessions (29 with data) middle +2.13%, average +1.20% against any stock +1.84% (average excess -0.64%, 15 of 29 beat it); after 20 sessions (3 with data) middle +5.18%, average +3.93% against any stock -0.19% (average excess +4.13%, 3 of 3 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **6** (any stock would give 23.0 in 100); fell first (1 usual daily move down before 1 up) **7** (any stock 34.8 in 100); in plain percent: +15% at some close 2, -5% before +5% 8; 3 of 29 have all 20 sessions.
- How much was in the gap (4 cases with 20 sessions): from the previous close to session 20 they moved +11.71% on average, of which the gap was +1.46% and after the open +10.24%; the part after the open was positive in 4 of 4.

- From the reaction day's OPEN (needs someone watching the open). Q3 + Nov: 1 Jul - 20 Nov 2026: **29 cases**; after 5 sessions (29 with data) middle +7.30%, average +8.18% against any stock +2.02% (average excess +6.17%, 24 of 29 beat it); after 10 sessions (29 with data) middle +8.97%, average +8.58% against any stock +3.12% (average excess +5.45%, 22 of 29 beat it); after 20 sessions (4 with data) middle +11.66%, average +10.17% against any stock +2.08% (average excess +8.09%, 4 of 4 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **17** (any stock would give 30.4 in 100); fell first (1 usual daily move down before 1 up) **1** (any stock 29.0 in 100); in plain percent: +15% at some close 12, -5% before +5% 1; 4 of 29 have all 20 sessions.
- From the NEXT open (an evening decision). Q3 + Nov: 1 Jul - 20 Nov 2026: **29 cases**; after 5 sessions (29 with data) middle +2.12%, average +2.19% against any stock +1.62% (average excess +0.57%, 12 of 29 beat it); after 10 sessions (29 with data) middle +2.13%, average +1.20% against any stock +1.84% (average excess -0.64%, 15 of 29 beat it); after 20 sessions (3 with data) middle +5.18%, average +3.93% against any stock -0.19% (average excess +4.13%, 3 of 3 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **6** (any stock would give 23.0 in 100); fell first (1 usual daily move down before 1 up) **7** (any stock 34.8 in 100); in plain percent: +15% at some close 2, -5% before +5% 8; 3 of 29 have all 20 sessions.
- How much was in the gap (4 cases with 20 sessions): from the previous close to session 20 they moved +11.71% on average, of which the gap was +1.46% and after the open +10.24%; the part after the open was positive in 4 of 4.

- From the reaction day's OPEN (needs someone watching the open). Jan-Jun 2026 (comparison): **63 cases**; after 5 sessions (63 with data) middle +6.47%, average +7.75% against any stock +0.11% (average excess +7.64%, 56 of 63 beat it); after 10 sessions (63 with data) middle +6.45%, average +7.17% against any stock +0.47% (average excess +6.70%, 54 of 63 beat it); after 20 sessions (63 with data) middle +4.70%, average +5.28% against any stock -0.62% (average excess +5.90%, 42 of 63 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **42** (any stock would give 24.8 in 100); fell first (1 usual daily move down before 1 up) **3** (any stock 51.5 in 100); in plain percent: +15% at some close 29, -5% before +5% 4; 63 of 63 have all 20 sessions.
- From the NEXT open (an evening decision). Jan-Jun 2026 (comparison): **63 cases**; after 5 sessions (63 with data) middle -0.97%, average -0.68% against any stock -0.39% (average excess -0.30%, 30 of 63 beat it); after 10 sessions (63 with data) middle -2.62%, average -0.63% against any stock -0.09% (average excess -0.55%, 28 of 63 beat it); after 20 sessions (63 with data) middle -3.05%, average -3.20% against any stock -1.16% (average excess -2.05%, 29 of 63 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **15** (any stock would give 23.0 in 100); fell first (1 usual daily move down before 1 up) **34** (any stock 56.4 in 100); in plain percent: +15% at some close 6, -5% before +5% 30; 63 of 63 have all 20 sessions.
- How much was in the gap (63 cases with 20 sessions): from the previous close to session 20 they moved +6.83% on average, of which the gap was +1.48% and after the open +5.36%; the part after the open was positive in 40 of 63.

**Every results reaction (context)**

- From the reaction day's OPEN (needs someone watching the open). Last few weeks: 1 Oct - 20 Nov 2026: **414 cases**; after 5 sessions (414 with data) middle +0.01%, average +0.06% against any stock +1.72% (average excess -1.65%, 156 of 414 beat it); after 10 sessions (414 with data) middle +0.99%, average +1.26% against any stock +2.94% (average excess -1.68%, 165 of 414 beat it); after 20 sessions (95 with data) middle +2.26%, average +3.07% against any stock +2.89% (average excess +0.18%, 45 of 95 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **123** (any stock would give 30.8 in 100); fell first (1 usual daily move down before 1 up) **199** (any stock 33.3 in 100); in plain percent: +15% at some close 66, -5% before +5% 173; 95 of 414 have all 20 sessions.
- From the NEXT open (an evening decision). Last few weeks: 1 Oct - 20 Nov 2026: **414 cases**; after 5 sessions (413 with data) middle +0.55%, average +0.91% against any stock +1.84% (average excess -0.94%, 162 of 413 beat it); after 10 sessions (413 with data) middle +2.32%, average +1.89% against any stock +2.62% (average excess -0.72%, 190 of 413 beat it); after 20 sessions (69 with data) middle +2.78%, average +3.42% against any stock +2.14% (average excess +1.29%, 36 of 69 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **113** (any stock would give 27.6 in 100); fell first (1 usual daily move down before 1 up) **166** (any stock 32.3 in 100); in plain percent: +15% at some close 48, -5% before +5% 132; 69 of 414 have all 20 sessions.
- How much was in the gap (95 cases with 20 sessions): from the previous close to session 20 they moved +3.16% on average, of which the gap was +0.12% and after the open +3.04%; the part after the open was positive in 54 of 95.

- From the reaction day's OPEN (needs someone watching the open). Q3 + Nov: 1 Jul - 20 Nov 2026: **414 cases**; after 5 sessions (414 with data) middle +0.01%, average +0.06% against any stock +1.72% (average excess -1.65%, 156 of 414 beat it); after 10 sessions (414 with data) middle +0.99%, average +1.26% against any stock +2.94% (average excess -1.68%, 165 of 414 beat it); after 20 sessions (95 with data) middle +2.26%, average +3.07% against any stock +2.89% (average excess +0.18%, 45 of 95 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **123** (any stock would give 30.8 in 100); fell first (1 usual daily move down before 1 up) **199** (any stock 33.3 in 100); in plain percent: +15% at some close 66, -5% before +5% 173; 95 of 414 have all 20 sessions.
- From the NEXT open (an evening decision). Q3 + Nov: 1 Jul - 20 Nov 2026: **414 cases**; after 5 sessions (413 with data) middle +0.55%, average +0.91% against any stock +1.84% (average excess -0.94%, 162 of 413 beat it); after 10 sessions (413 with data) middle +2.32%, average +1.89% against any stock +2.62% (average excess -0.72%, 190 of 413 beat it); after 20 sessions (69 with data) middle +2.78%, average +3.42% against any stock +2.14% (average excess +1.29%, 36 of 69 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **113** (any stock would give 27.6 in 100); fell first (1 usual daily move down before 1 up) **166** (any stock 32.3 in 100); in plain percent: +15% at some close 48, -5% before +5% 132; 69 of 414 have all 20 sessions.
- How much was in the gap (95 cases with 20 sessions): from the previous close to session 20 they moved +3.16% on average, of which the gap was +0.12% and after the open +3.04%; the part after the open was positive in 54 of 95.

- From the reaction day's OPEN (needs someone watching the open). Jan-Jun 2026 (comparison): **1075 cases**; after 5 sessions (1075 with data) middle -1.27%, average -0.70% against any stock +0.29% (average excess -0.99%, 439 of 1075 beat it); after 10 sessions (1075 with data) middle -1.73%, average -0.92% against any stock +0.44% (average excess -1.36%, 424 of 1075 beat it); after 20 sessions (1075 with data) middle -2.77%, average -1.63% against any stock -0.12% (average excess -1.51%, 405 of 1075 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **243** (any stock would give 24.9 in 100); fell first (1 usual daily move down before 1 up) **630** (any stock 51.6 in 100); in plain percent: +15% at some close 145, -5% before +5% 598; 1075 of 1075 have all 20 sessions.
- From the NEXT open (an evening decision). Jan-Jun 2026 (comparison): **1075 cases**; after 5 sessions (1075 with data) middle -0.63%, average -0.54% against any stock +0.26% (average excess -0.79%, 431 of 1075 beat it); after 10 sessions (1075 with data) middle -1.47%, average -0.73% against any stock +0.41% (average excess -1.14%, 426 of 1075 beat it); after 20 sessions (1075 with data) middle -2.16%, average -1.51% against any stock -0.27% (average excess -1.24%, 417 of 1075 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **207** (any stock would give 24.3 in 100); fell first (1 usual daily move down before 1 up) **634** (any stock 51.5 in 100); in plain percent: +15% at some close 119, -5% before +5% 573; 1075 of 1075 have all 20 sessions.
- How much was in the gap (1075 cases with 20 sessions): from the previous close to session 20 they moved -1.38% on average, of which the gap was +0.23% and after the open -1.60%; the part after the open was positive in 398 of 1075.

## Definitions (fixed before any outcome was looked at)

- **Usual daily move**: the average of (high / low - 1) over the 20 sessions up to the signal day. For a young listing, the sessions since listing without the listing day (the count is stored per case as `adr_sessions`).
- **Runner**: some close within 20 sessions at least 3 usual daily moves above the entry (plain: +15%). **Fell first**: a close 1 usual daily move below the entry came before any close 1 usual daily move above it (plain: -5% before +5%).
- **Against any stock**: every seasoned liquid stock (patterns_core universe: Rs 5 crore a day, Rs 20+, 240 of 252 sessions of history, funds screened out) bought at the same session's open (or close), the same days; "excess" = the case minus their average.
- **Market state** on the signal evening (the tool's rule): share of liquid stocks above their 50-session average, 60%+ helping, 40% or less hurting, else mixed. **Market line**: the average liquid stock's 20-session move, up 3%+ / down 3%+ / flat (there is no index series in the daily file; this equal-weight line stands in for it).
- **Listing**: first session with an EQ/BE price in the store, not the store's first session, not a rename (an old symbol stopped the session before at a price within 10%), not a stock seen in another series (SME) before. Identity: on NSE's IPO list (listings from 29 Sep 2025) = IPO; listed before 29 Sep 2025 = "store only" (the list does not reach back); after it and not on the list = other listing (left out of the tables).
- **IPO base breakout**: 10 to 250 sessions after listing; the closing high since listing was set at least 10 sessions earlier; the stock closed at least 10% under it at some point since; the day closes above it. Money floor Rs 1 crore a day (median of the last 20 sessions or since listing; the IPO tab's floor). Entry: the next open. The breakout day's close is shown separately and is NOT buyable by an evening decision.
- **First close above the listing day's high**: once per stock, 1 to 250 sessions after listing. **New closing high after 20 sessions**: 20 to 250 sessions after listing, a stock counts again after 20 sessions.
- **Results reaction day**: edge hunt B's events (one per stock and quarter, earliest filing; `web/tools/results_reaction_core.py`): the first session whose open comes after the filing. Filings during market hours are left out (that day already reacted), as is the 8 Nov special session. Stocks in the liquid universe the evening before.
- **Plays**: gap 5%+ (G5); gap and hold (GH): gap 5%+, close above the open and in the top third of the day's range; strong close without a gap (SC): gap under 5%, day up 5%+ on the previous close, top third, volume 2x the 50-session median. Gap buckets 5-10% and 10%+; SC split gap under 2% and 2-5%.

## Part A cases: every IPO base breakout

**Q3 + Nov: 1 Jul - 20 Nov 2026: 98 breakouts, entry at the next open, best first (20-session result, or the latest there is)**

| Stock | listed | breakout | age | base depth / length | Rs cr a day | market | next gap | id | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| KENNAMET | 2026-04-20 | 2026-08-07 | 76 | 12.3% / 33 | 2.87 | helping 66.3 | +0.00% | other | +6.15% | +22.20% | +41.65% | +41.29% | +41.65% / -0.24% | 12.47 | R / - |
| INDOMIM (INDO-MIM Limited) | 2026-07-30 | 2026-09-04 | 26 | 11.3% / 12 | 170.94 | mixed 53.9 | +0.25% | ipo | +4.55% | +19.26% | +38.64% | +41.27% | +38.64% / -2.85% | 8.22 | R / - |
| STLNETWORK | 2025-09-04 | 2026-09-09 | 250 | 51.7% / 236 | 3.29 | mixed 51.5 | +4.70% | store only | +17.69% | +49.63% | +33.34% | +38.18% | +57.11% / +0.29% | 7.08 | R / - |
| MVELECTRO (MV Electrosystems Limited) | 2026-08-06 | 2026-08-27 | 15 | 10.2% / 15 | 61.96 | mixed 55.1 | +0.48% | ipo | +12.42% | +28.55% | +25.22% | +25.99% | +41.18% / +5.56% | 3.39 | R / - |
| RSL (Rajputana Stainless Limited) | 2026-03-19 | 2026-07-30 | 88 | 11.9% / 56 | 2.37 | mixed 57.6 | +0.68% | ipo | +6.90% | +16.64% | +20.63% | +18.29% | +20.63% / -1.36% | 5.88 | R / - |
| GSPCROP (GSP Crop Science Limited) | 2026-03-24 | 2026-07-16 | 75 | 15.9% / 21 | 11.22 | helping 66.3 | +0.91% | ipo | +9.79% | +17.87% | +18.93% | +17.99% | +20.10% / -1.53% | 3.35 | R / - |
| GCSL | 2025-09-04 | 2026-08-26 | 240 | 12.3% / 22 | 31.74 | mixed 55.6 | +0.39% | store only | +5.88% | +11.44% | +17.26% | +18.71% | +19.00% / +0.08% | 3.02 | R / - |
| PAUSHAKLTD | 2025-12-01 | 2026-07-30 | 162 | 42.8% / 151 | 1.3 | mixed 57.6 | +4.12% | other | +9.80% | +18.33% | +17.18% | +14.83% | +24.99% / -0.04% | 3.16 | R / - |
| CORDELIA (Waterways Leisure Tourism Li) | 2026-07-01 | 2026-08-21 | 37 | 13.7% / 22 | 11.17 | mixed 57.5 | -0.05% | ipo | +7.42% | +6.24% | +16.23% | +17.31% | +17.75% / +4.17% | 4.1 | R / - |
| FEDDERSHOL | 2026-04-20 | 2026-09-17 | 104 | 23.2% / 41 | 5.08 | hurting 38.7 | +0.98% | other | +22.56% | +20.51% | +14.43% | +16.16% | +27.31% / +0.19% | 4.69 | R / - |
| LENSKART (Lenskart Solutions Limited) | 2025-11-10 | 2026-07-22 | 171 | 14.6% / 68 | 269.95 | helping 60.6 | +0.12% | ipo | -0.06% | +2.26% | +14.21% | +12.21% | +14.21% / -0.96% | 4.37 | R / - |
| GKSL (Gujarat Kidney and Super Spe) | 2025-12-30 | 2026-08-17 | 154 | 13.3% / 62 | 2.68 | mixed 58.6 | +0.42% | ipo | +0.36% | +4.04% | +14.21% | +16.77% | +16.01% / +0.22% | 4.07 | R / - |
| SONA (Sonaselection India Limited) | 2026-09-24 | 2026-11-11 | 32 | 13.9% / 32 | 2.02 | mixed 51.1 | -0.59% | ipo | +13.29% | n/a | not yet | +15.09% | +16.02% / +3.55% | n/a | - / - (so far, 7 s) |
| MOLBIO (Molbio Diagnostics Limited) | 2026-08-17 | 2026-09-09 | 17 | 15.0% / 10 | 187.92 | mixed 51.5 | +1.04% | ipo | +1.13% | -1.95% | +13.19% | +18.03% | +21.53% / -4.11% | 1.65 | - / - |
| ALGOQUANT | 2026-01-06 | 2026-10-22 | 194 | 10.5% / 18 | 9.04 | hurting 18.7 | +1.45% | other | +1.15% | +7.33% | +11.33% | +6.49% | +15.18% / -2.58% | 2.18 | - / - |
| KSHINTL (KSH International Limited) | 2025-12-23 | 2026-07-16 | 136 | 11.6% / 18 | 21.07 | helping 66.3 | +0.62% | ipo | -4.53% | -8.58% | +10.18% | +9.24% | +10.18% / -9.19% | 2.02 | - / F |
| BUILDPRO | 2026-01-09 | 2026-07-09 | 119 | 17.6% / 54 | 3.68 | helping 61.0 | +0.97% | other | +2.57% | +2.72% | +10.17% | +8.41% | +11.20% / -1.61% | 1.88 | - / - |
| 3BBLACKBIO | 2026-04-20 | 2026-08-28 | 91 | 20.6% / 90 | 1.27 | mixed 55.6 | +1.17% | other | +0.14% | -2.62% | +8.69% | +11.29% | +8.69% / -11.47% | 1.85 | - / F |
| SHUKRAPHAR | 2026-08-14 | 2026-10-29 | 51 | 13.8% / 16 | 48.67 | hurting 23.3 | +1.04% | other | +5.35% | +8.39% | not yet | +2.67% | +8.45% / -1.28% | n/a | - / - (so far, 15 s) |
| GYFTR | 2026-07-10 | 2026-11-05 | 81 | 16.2% / 40 | 2.46 | mixed 42.1 | -1.87% | other | +6.11% | +7.94% | not yet | +6.63% | +10.01% / +1.28% | n/a | - / - (so far, 11 s) |
| UTLSOLAR (Fujiyama Power Systems Limit) | 2025-11-20 | 2026-07-09 | 154 | 13.6% / 24 | 6.58 | helping 61.0 | +2.61% | ipo | -2.43% | +0.52% | +7.13% | +5.38% | +7.25% / -2.57% | 1.54 | - / - |
| RAMBHAJO (Advit Jewels Limited) | 2026-07-01 | 2026-08-26 | 40 | 18.8% / 28 | 3.17 | mixed 55.6 | +1.57% | ipo | -5.21% | +7.04% | +6.18% | +7.63% | +17.07% / -8.71% | 0.93 | - / F |
| NOVARTIND | 2026-04-20 | 2026-09-08 | 98 | 16.6% / 35 | 2.53 | mixed 52.8 | +2.84% | other | +6.50% | +8.20% | +6.08% | +11.68% | +29.59% / +2.42% | 1.26 | R / - |
| BLUESTONE | 2025-08-19 | 2026-07-22 | 226 | 45.3% / 191 | 24.44 | helping 60.6 | -0.77% | store only | +0.03% | +11.16% | +5.99% | +3.99% | +16.16% / -2.99% | 0.97 | - / - |
| STEAMHOUSE (Steamhouse India Limited) | 2026-09-17 | 2026-11-12 | 38 | 13.7% / 10 | 29.94 | mixed 55.3 | +0.98% | ipo | +5.79% | n/a | not yet | +7.31% | +5.79% / -2.37% | n/a | - / - (so far, 6 s) |
| AONESTEELS (A-One Steels India Limited) | 2026-10-01 | 2026-11-11 | 27 | 15.5% / 24 | 7.64 | mixed 51.1 | +1.96% | ipo | +5.22% | n/a | not yet | +7.02% | +7.26% / -2.61% | n/a | - / - (so far, 7 s) |
| KWIL | 2026-02-16 | 2026-08-17 | 122 | 18.9% / 43 | 21.57 | mixed 58.6 | +0.36% | other | +24.92% | +16.57% | +4.88% | +7.44% | +24.92% / -3.13% | 1.06 | R / - |
| MODIS | 2025-11-14 | 2026-11-05 | 240 | 10.5% / 15 | 2.11 | mixed 42.1 | +1.35% | other | -0.72% | +4.68% | not yet | +3.37% | +5.25% / -2.05% | n/a | - / - (so far, 11 s) |
| KPL | 2026-04-20 | 2026-11-09 | 140 | 13.8% / 34 | 9.28 | mixed 44.8 | +1.13% | other | +3.75% | n/a | not yet | +3.76% | +9.92% / -1.98% | n/a | - / - (so far, 8 s) |
| LENSKART (Lenskart Solutions Limited) | 2025-11-10 | 2026-11-05 | 244 | 11.4% / 32 | 222.91 | mixed 42.1 | -0.34% | ipo | +1.61% | +3.60% | not yet | +2.29% | +3.97% / +0.41% | n/a | - / - (so far, 11 s) |
| MODIS | 2025-11-14 | 2026-10-12 | 223 | 16.6% / 38 | 1.0 | hurting 31.6 | +1.86% | other | -7.58% | -9.24% | +3.56% | +4.24% | +3.56% / -11.94% | 0.84 | - / F |
| FERMENTA | 2026-04-20 | 2026-07-30 | 70 | 12.7% / 10 | 9.22 | mixed 57.6 | +1.03% | other | +17.52% | -2.16% | +3.41% | +1.06% | +19.23% / -4.29% | 0.47 | - / - |
| OMNI (Omnitech Engineering Limited) | 2026-03-05 | 2026-07-16 | 88 | 13.3% / 11 | 15.19 | helping 66.3 | -0.14% | ipo | +3.82% | +2.75% | +2.90% | +1.96% | +28.54% / -3.00% | 0.49 | R / - |
| GROWW (Billionbrains Garage Venture) | 2025-11-12 | 2026-11-05 | 242 | 18.7% / 127 | 362.04 | mixed 42.1 | -3.97% | ipo | +3.10% | +2.74% | not yet | +1.43% | +5.83% / +0.04% | n/a | - / - (so far, 11 s) |
| AUGMONT (Augmont Enterprises Limited) | 2026-08-31 | 2026-09-28 | 19 | 14.9% / 17 | 90.06 | hurting 36.4 | +5.84% | ipo | +13.72% | +27.21% | +2.59% | +8.98% | +33.90% / +2.59% | 0.44 | R / - |
| GNRL | 2026-04-20 | 2026-11-05 | 137 | 23.7% / 57 | 3.48 | mixed 42.1 | -9.75% | other | +8.36% | +2.00% | not yet | +0.69% | +12.53% / -1.73% | n/a | - / - (so far, 11 s) |
| MEESHO (Meesho Limited) | 2025-12-10 | 2026-11-11 | 226 | 10.7% / 20 | 233.92 | mixed 51.1 | +0.34% | ipo | +1.83% | n/a | not yet | +3.63% | +4.39% / +0.88% | n/a | - / - (so far, 7 s) |
| ALGOQUANT | 2026-01-06 | 2026-09-17 | 171 | 28.3% / 170 | 8.18 | hurting 38.7 | +1.01% | other | +3.57% | -4.70% | +1.67% | +3.40% | +3.57% / -7.34% | 0.42 | - / F |
| MODIS | 2025-11-14 | 2026-07-22 | 167 | 17.3% / 55 | 1.1 | helping 60.6 | -0.06% | other | -2.29% | +0.71% | +0.59% | -1.41% | +1.93% / -4.73% | 0.16 | - / F |
| CPPLUS | 2025-08-05 | 2026-08-11 | 249 | 14.2% / 18 | 59.95 | helping 63.1 | +0.30% | store only | -12.44% | -11.10% | +0.31% | -0.19% | +2.15% / -13.45% | 0.07 | - / F |
| CORONA (Corona Remedies Limited) | 2025-12-15 | 2026-11-03 | 217 | 10.8% / 34 | 4.78 | hurting 26.5 | +0.00% | ipo | +11.78% | +0.17% | not yet | -4.08% | +11.78% / -1.54% | n/a | R / - (so far, 13 s) |
| MOMSBELIEF | 2026-09-08 | 2026-10-16 | 26 | 18.3% / 12 | 5.22 | hurting 32.5 | -0.88% | other | -10.71% | -9.06% | -0.40% | -0.05% | +4.53% / -13.92% | -0.05 | - / F |
| SGFIN | 2025-08-05 | 2026-07-21 | 234 | 10.8% / 11 | 23.0 | helping 65.6 | +0.15% | store only | -0.73% | +4.04% | -1.48% | -2.52% | +4.62% / -3.99% | -0.24 | - / - |
| ARMEE (ArMee Infotech Limited) | 2026-09-30 | 2026-11-11 | 28 | 20.6% / 28 | 13.33 | mixed 51.1 | -0.00% | ipo | -1.73% | n/a | not yet | +0.07% | +3.06% / -3.65% | n/a | - / - (so far, 7 s) |
| TIMEX | 2026-04-20 | 2026-09-18 | 105 | 10.9% / 13 | 20.47 | mixed 47.1 | +0.00% | other | +2.50% | +2.86% | -1.83% | +2.56% | +2.86% / -3.91% | -0.34 | - / - |
| PNGSREVA (PNGS Reva Diamond Jewellery ) | 2026-03-04 | 2026-08-04 | 102 | 20.4% / 61 | 3.95 | helping 64.6 | +2.20% | ipo | +7.32% | +9.96% | -2.10% | -2.10% | +18.87% / -4.39% | -0.33 | - / - |
| TIMEX | 2026-04-20 | 2026-11-11 | 141 | 19.1% / 26 | 28.55 | mixed 51.1 | +0.82% | other | -2.30% | n/a | not yet | -0.50% | -0.94% / -8.97% | n/a | - / F (so far, 7 s) |
| GAUDIUMIVF (Gaudium IVF and Women Health) | 2026-02-27 | 2026-07-13 | 88 | 22.3% / 52 | 1.05 | helping 68.6 | +1.45% | ipo | +12.22% | +12.87% | -2.69% | -3.80% | +19.91% / -2.69% | -1.13 | R / - |
| SHADOWFAX (Shadowfax Technologies Limit) | 2026-01-28 | 2026-07-31 | 124 | 13.3% / 22 | 62.88 | mixed 58.8 | +4.20% | ipo | -4.68% | -0.70% | -3.05% | -4.98% | +4.64% / -5.73% | -0.44 | - / - |
| KISSHT (Onemi Technology Solutions L) | 2026-05-08 | 2026-09-17 | 91 | 15.4% / 39 | 50.95 | hurting 38.7 | -0.54% | ipo | -5.78% | +3.67% | -3.13% | -1.40% | +7.01% / -5.78% | -0.63 | - / F |
| CANHLIFE | 2025-10-17 | 2026-07-21 | 184 | 12.9% / 129 | 10.72 | helping 65.6 | +0.00% | other | -8.37% | -3.85% | -3.45% | -4.49% | -1.10% / -8.37% | -0.96 | - / F |
| NOVARTIND | 2026-04-20 | 2026-07-13 | 57 | 16.8% / 30 | 1.87 | helping 68.6 | +0.19% | other | -0.01% | -2.22% | -3.63% | -4.74% | +2.03% / -7.85% | -0.77 | - / F |
| RIR | 2026-07-16 | 2026-09-07 | 37 | 10.9% / 18 | 2.31 | mixed 51.8 | -0.41% | other | -10.28% | +0.21% | -3.84% | -0.97% | +4.06% / -10.28% | -0.69 | - / F |
| KPL | 2026-04-20 | 2026-09-08 | 98 | 10.0% / 13 | 12.11 | mixed 52.8 | +0.48% | other | -8.78% | +1.24% | -3.96% | +1.64% | +4.51% / -8.78% | -0.75 | - / F |
| PNGSREVA (PNGS Reva Diamond Jewellery ) | 2026-03-04 | 2026-10-07 | 146 | 21.2% / 38 | 6.26 | hurting 38.5 | +1.97% | ipo | +4.48% | +2.06% | -4.38% | -2.08% | +9.10% / -13.72% | -0.8 | - / - |
| DEEPA (Deepa Jewellers Limited) | 2026-09-08 | 2026-09-25 | 12 | 15.9% / 11 | 64.42 | mixed 45.7 | -0.10% | ipo | -8.44% | +19.23% | -4.39% | +3.53% | +26.61% / -11.28% | -0.65 | R / F |
| FREDUN | 2026-08-17 | 2026-10-08 | 36 | 18.9% / 24 | 8.96 | hurting 28.4 | +1.90% | other | -6.32% | -12.33% | -5.65% | -4.95% | -0.54% / -12.51% | -0.9 | - / F |
| ULTRAMAR | 2026-04-20 | 2026-08-31 | 92 | 15.7% / 79 | 2.05 | mixed 54.8 | +0.49% | other | -3.51% | -6.47% | -5.96% | -3.28% | -0.82% / -7.30% | -1.21 | - / F |
| IBULLSLTD | 2025-11-10 | 2026-10-07 | 224 | 21.2% / 58 | 47.12 | hurting 38.5 | +5.88% | other | +9.42% | -3.23% | -6.42% | -4.12% | +10.55% / -12.33% | -1.28 | - / - |
| HDFIRE (HD Fire Protect Limited) | 2026-10-21 | 2026-11-13 | 17 | 15.1% / 17 | 29.09 | mixed 53.2 | +0.00% | ipo | -6.63% | n/a | not yet | -4.86% | -3.16% / -8.28% | n/a | - / F (so far, 5 s) |
| MARKOLINES | 2025-10-14 | 2026-07-02 | 174 | 27.3% / 174 | 6.46 | helping 68.6 | +1.46% | other | -13.43% | -9.49% | -6.94% | -5.40% | -1.89% / -13.98% | -2.31 | - / F |
| MOMSBELIEF | 2026-09-08 | 2026-11-12 | 44 | 14.7% / 18 | 6.8 | mixed 55.3 | -0.28% | other | -7.12% | n/a | not yet | -5.60% | -0.40% / -9.45% | n/a | - / - (so far, 6 s) |
| SEDEMAC (Sedemac Mechatronics Limited) | 2026-03-11 | 2026-09-24 | 133 | 13.7% / 24 | 29.04 | mixed 43.2 | +1.25% | ipo | +2.32% | -3.73% | -7.46% | +1.81% | +5.75% / -9.53% | -1.6 | - / - |
| TECHNOCRAF (Technocraft Ventures Limited) | 2026-08-14 | 2026-11-03 | 54 | 11.3% / 12 | 61.08 | hurting 26.5 | +2.20% | ipo | -3.37% | -7.52% | not yet | -11.77% | +4.29% / -8.49% | n/a | - / F (so far, 13 s) |
| RENTOMOJO (Rentomojo Limited) | 2026-09-17 | 2026-11-12 | 38 | 14.9% / 25 | 47.09 | mixed 55.3 | -0.31% | ipo | -7.69% | n/a | not yet | -6.17% | -1.01% / -10.11% | n/a | - / F (so far, 6 s) |
| STYL (Seshaasai Technologies Limit) | 2025-09-30 | 2026-08-13 | 213 | 48.8% / 212 | 8.84 | helping 60.2 | +0.38% | ipo | -4.18% | -4.51% | -7.87% | -8.12% | -2.52% / -9.39% | -1.46 | - / F |
| DECNGOLD | 2026-04-20 | 2026-08-17 | 82 | 19.7% / 39 | 27.58 | mixed 58.6 | +1.30% | other | +1.88% | -8.10% | -8.32% | -5.76% | +1.88% / -12.03% | -1.53 | - / F |
| NITTAGELA | 2026-04-20 | 2026-07-08 | 54 | 27.3% / 23 | 1.86 | mixed 54.7 | +0.23% | other | +1.70% | -0.73% | -9.50% | -13.23% | +9.81% / -11.48% | -1.56 | - / - |
| GRAUWEIL | 2026-04-20 | 2026-09-18 | 105 | 20.8% / 56 | 2.83 | mixed 47.1 | -0.76% | other | +2.40% | -2.83% | -9.66% | -5.27% | +2.40% / -9.66% | -1.85 | - / F |
| MEESHO (Meesho Limited) | 2025-12-10 | 2026-09-22 | 192 | 39.8% / 186 | 359.62 | mixed 47.2 | +1.17% | ipo | -8.14% | -2.67% | -9.77% | -1.54% | -0.96% / -10.77% | -2.38 | - / F |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-07-21 | 103 | 11.1% / 13 | 13.57 | helping 65.6 | +1.36% | ipo | -15.01% | -12.48% | -10.38% | -11.42% | -6.74% / -15.96% | -1.89 | - / F |
| TURTLEMINT (Turtlemint Fintech Solutions) | 2026-06-29 | 2026-08-17 | 35 | 22.5% / 20 | 8.86 | mixed 58.6 | -2.00% | ipo | +0.50% | -2.06% | -10.95% | -8.39% | +4.41% / -10.95% | -1.51 | - / F |
| BLEL (Behari Lal Engineering Limit) | 2026-08-19 | 2026-10-06 | 32 | 15.0% / 31 | 28.96 | hurting 38.5 | +0.00% | ipo | -2.85% | -12.28% | -11.00% | -7.37% | +1.85% / -15.45% | -2.0 | - / F |
| TEMPSENS (Tempsens Instruments (India)) | 2026-08-28 | 2026-10-12 | 29 | 16.1% / 21 | 92.77 | hurting 31.6 | +0.92% | ipo | -10.44% | -17.05% | -11.01% | -10.33% | +0.64% / -18.60% | -1.72 | - / F |
| MOLBIO (Molbio Diagnostics Limited) | 2026-08-17 | 2026-10-01 | 32 | 19.3% / 14 | 209.95 | hurting 32.7 | -0.75% | ipo | -4.21% | +4.83% | -12.50% | -7.38% | +4.83% / -17.49% | -1.34 | - / F |
| VOGL | 2026-06-15 | 2026-07-01 | 11 | 13.2% / 11 | 192.02 | helping 65.1 | +3.80% | other | -9.04% | -8.62% | -12.65% | -13.01% | +11.06% / -18.36% | -1.58 | - / - |
| ADVANCE (Advance Agrolife Limited) | 2025-10-08 | 2026-10-13 | 249 | 40.4% / 238 | 2.79 | hurting 33.3 | +0.02% | ipo | +7.83% | -6.92% | -12.67% | -12.80% | +10.02% / -16.80% | -2.04 | - / - |
| CMLL (Caliber Mining and Logistics) | 2026-07-24 | 2026-10-13 | 55 | 21.5% / 45 | 17.04 | hurting 33.3 | -2.40% | ipo | -12.89% | -14.90% | -13.39% | -13.52% | -2.82% / -16.09% | -2.56 | - / F |
| 3BBLACKBIO | 2026-04-20 | 2026-09-28 | 111 | 15.3% / 18 | 2.07 | hurting 36.4 | -0.61% | other | +0.00% | -3.52% | -13.47% | -7.08% | +8.59% / -16.27% | -2.43 | - / - |
| JAYKAY | 2025-12-03 | 2026-10-05 | 205 | 31.9% / 89 | 12.55 | hurting 34.0 | +3.77% | other | +0.00% | -6.65% | -13.89% | -9.25% | +14.38% / -15.31% | -1.87 | - / - |
| HTEL (Hy-Tech Engineers Limited) | 2026-09-01 | 2026-10-07 | 24 | 23.3% / 16 | 13.47 | hurting 38.5 | +3.02% | ipo | +2.57% | -15.12% | -14.12% | -11.82% | +7.36% / -17.36% | -1.9 | - / F |
| LCL (Lohia Corp Limited) | 2026-07-30 | 2026-10-06 | 46 | 12.4% / 27 | 20.83 | hurting 38.5 | +0.41% | ipo | +0.44% | -9.55% | -14.27% | -10.64% | +0.71% / -18.60% | -2.79 | - / F |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-08-18 | 168 | 14.1% / 28 | 54.18 | mixed 58.3 | +0.83% | ipo | -2.60% | -5.55% | -15.77% | -12.83% | +0.17% / -15.77% | -3.65 | - / F |
| ONIXSOLAR | 2026-08-17 | 2026-09-03 | 13 | 26.4% / 13 | 8.23 | mixed 53.7 | +4.69% | other | +14.28% | -11.09% | -16.77% | -12.81% | +14.28% / -23.76% | -5.74 | R / - |
| MVELECTRO (MV Electrosystems Limited) | 2026-08-06 | 2026-10-06 | 41 | 15.3% / 17 | 165.91 | hurting 38.5 | +0.35% | ipo | -10.94% | -7.48% | -17.16% | -13.53% | +4.41% / -22.20% | -2.01 | - / F |
| NEPHROPLUS (Nephrocare Health Services L) | 2025-12-17 | 2026-09-11 | 181 | 16.6% / 65 | 13.67 | mixed 47.5 | +0.61% | ipo | -2.39% | -12.47% | -19.36% | -16.02% | -2.39% / -19.95% | -5.28 | - / F |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-09-29 | 197 | 15.9% / 28 | 55.16 | hurting 36.2 | +1.11% | ipo | +4.92% | -3.93% | -20.61% | -14.88% | +4.92% / -22.83% | -4.64 | - / - |
| CSM (CSM Technologies Limited) | 2026-07-02 | 2026-09-18 | 55 | 22.3% / 55 | 1.2 | mixed 47.1 | +1.98% | ipo | -8.64% | -16.38% | -21.44% | -17.05% | -3.43% / -22.36% | -3.41 | - / F |
| FERMENTA | 2026-04-20 | 2026-10-06 | 116 | 19.7% / 40 | 5.19 | hurting 38.5 | -0.07% | other | -8.44% | -18.28% | -22.71% | -19.08% | -0.66% / -26.62% | -3.8 | - / F |
| SKYWAYS (Skyways Air Services Limited) | 2026-09-01 | 2026-09-22 | 14 | 15.3% / 12 | 107.55 | mixed 47.2 | +1.29% | ipo | -12.64% | -13.09% | -24.23% | -16.00% | -0.76% / -24.23% | -3.23 | - / F |
| PAUSHAKLTD | 2025-12-01 | 2026-10-16 | 216 | 19.3% / 29 | 2.29 | hurting 32.5 | -6.32% | other | -21.39% | -21.68% | -24.93% | -24.57% | -12.23% / -24.93% | -4.27 | - / F |
| RHETAN | 2025-09-26 | 2026-08-04 | 208 | 16.3% / 37 | 21.71 | helping 64.6 | +1.64% | store only | -16.33% | -33.61% | -40.77% | -40.77% | +4.58% / -40.80% | -9.1 | - / - |
| AMIRCHAND (Amir Chand Jagdish Kumar (Ex) | 2026-04-02 | 2026-07-17 | 71 | 34.7% / 71 | 15.11 | helping 64.3 | n/a | ipo | n/a | n/a | not yet | n/a | n/a / n/a | n/a | - / - (so far, 0 s) |
| BPLPHARMA | 2026-08-17 | 2026-11-16 | 62 | 21.4% / 33 | 1.23 | mixed 48.5 | +1.10% | other | n/a | n/a | not yet | n/a | +9.03% / -1.34% | n/a | - / - (so far, 4 s) |
| FREDUN | 2026-08-17 | 2026-11-17 | 63 | 12.0% / 26 | 7.57 | mixed 50.4 | +1.72% | other | n/a | n/a | not yet | n/a | +6.82% / +2.34% | n/a | - / - (so far, 3 s) |
| KMCSHIL | 2026-08-17 | 2026-11-17 | 63 | 21.7% / 28 | 4.12 | mixed 50.4 | +2.82% | other | n/a | n/a | not yet | n/a | +1.89% / -1.29% | n/a | - / - (so far, 3 s) |
| SUNSHINE (Sunshine Pictures Limited) | 2026-08-25 | 2026-11-20 | 60 | 34.5% / 48 | 12.92 | mixed 48.3 | n/a | ipo | n/a | n/a | not yet | n/a | n/a / n/a | n/a | - / - (so far, 0 s) |
| SKYWAYS (Skyways Air Services Limited) | 2026-09-01 | 2026-11-16 | 51 | 29.4% / 35 | 7.79 | mixed 48.5 | -2.21% | ipo | n/a | n/a | not yet | n/a | +1.37% / -9.23% | n/a | - / F (so far, 4 s) |

**Jan-Jun 2026 (comparison): 103 breakouts, entry at the next open, best first (20-session result, or the latest there is)**

| Stock | listed | breakout | age | base depth / length | Rs cr a day | market | next gap | id | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VIDYAWIRES (Vidya Wires Limited) | 2025-12-10 | 2026-04-09 | 79 | 10.3% / 17 | 8.96 | mixed 45.4 | +0.55% | ipo | +12.27% | +33.38% | +52.02% | +41.90% | +52.02% / +1.53% | 8.83 | R / - |
| CLEANMAX (Clean Max Enviro Energy Solu) | 2026-03-02 | 2026-04-15 | 27 | 14.6% / 20 | 17.4 | helping 68.4 | +1.71% | ipo | +12.89% | +16.70% | +46.12% | +43.32% | +46.12% / +3.85% | 8.27 | R / - |
| CORONA (Corona Remedies Limited) | 2025-12-15 | 2026-04-20 | 82 | 10.0% / 17 | 3.9 | helping 76.1 | -19.20% | ipo | +22.88% | +28.31% | +29.84% | +29.06% | +32.64% / +17.51% | 7.42 | R / - |
| SHADOWFAX (Shadowfax Technologies Limit) | 2026-01-28 | 2026-04-10 | 48 | 13.8% / 36 | 8.48 | mixed 57.4 | -3.28% | ipo | +14.16% | +22.08% | +27.90% | +20.41% | +34.44% / +8.09% | 6.24 | R / - |
| SGFIN | 2025-08-05 | 2026-03-27 | 158 | 24.2% / 53 | 3.68 | hurting 18.9 | -1.80% | store only | +1.34% | +4.01% | +26.98% | +9.21% | +26.98% / -6.92% | 5.33 | R / F |
| ATLANTAELE (Atlanta Electricals Limited) | 2025-09-29 | 2026-03-12 | 111 | 32.7% / 85 | 7.93 | hurting 30.0 | +0.34% | ipo | +2.10% | +17.97% | +26.37% | +19.43% | +26.37% / -6.69% | 4.95 | R / F |
| KSHINTL (KSH International Limited) | 2025-12-23 | 2026-05-21 | 98 | 14.6% / 16 | 24.95 | helping 74.2 | +1.10% | ipo | +13.05% | +16.80% | +26.31% | +21.38% | +26.31% / -0.94% | 3.65 | R / - |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-04-16 | 83 | 27.0% / 78 | 12.53 | helping 75.1 | +0.47% | ipo | +14.67% | +16.68% | +25.80% | +24.03% | +28.69% / +6.26% | 4.84 | R / - |
| INA | 2026-03-09 | 2026-04-09 | 20 | 18.9% / 11 | 5.59 | mixed 45.4 | +1.77% | other | +31.24% | +32.75% | +25.59% | +15.47% | +43.71% / +9.36% | 3.64 | R / - |
| GKSL (Gujarat Kidney and Super Spe) | 2025-12-30 | 2026-04-27 | 77 | 11.2% / 47 | 3.48 | helping 79.0 | -0.40% | ipo | +5.83% | +23.71% | +22.53% | +20.84% | +24.66% / -0.26% | 7.06 | R / - |
| SGMART | 2025-09-12 | 2026-02-04 | 97 | 17.3% / 21 | 5.89 | mixed 54.8 | +0.76% | store only | +15.31% | +15.98% | +22.50% | +27.71% | +25.70% / -2.45% | 4.5 | R / - |
| IBULLSLTD | 2025-11-10 | 2026-06-01 | 135 | 20.6% / 18 | 16.27 | helping 66.1 | +4.98% | other | +0.60% | +2.59% | +19.97% | +14.49% | +19.97% / +0.00% | 3.32 | R / - |
| GAUDIUMIVF (Gaudium IVF and Women Health) | 2026-02-27 | 2026-04-10 | 26 | 25.4% / 14 | 5.66 | mixed 57.4 | -2.02% | ipo | +2.93% | +37.51% | +18.82% | +11.33% | +37.51% / +2.93% | 2.13 | R / - |
| AMAGI (Amagi Media Labs Limited) | 2026-01-21 | 2026-06-17 | 97 | 10.7% / 29 | 5.15 | helping 68.6 | +1.21% | ipo | +5.63% | +6.87% | +18.65% | +16.86% | +18.65% / -3.14% | 3.07 | R / - |
| AMANTA | 2025-09-09 | 2026-06-11 | 184 | 35.8% / 183 | 1.39 | mixed 47.6 | +2.24% | store only | -1.97% | +5.75% | +17.91% | +11.20% | +22.72% / -1.97% | 2.5 | R / - |
| FEDDERSHOL | 2026-04-20 | 2026-06-18 | 41 | 11.1% / 40 | 2.48 | helping 70.4 | -1.21% | other | +11.01% | +9.39% | +17.53% | +16.44% | +19.07% / +3.80% | 3.41 | R / - |
| BUILDPRO | 2026-01-09 | 2026-02-03 | 15 | 19.6% / 15 | 4.08 | mixed 49.8 | +0.00% | other | +6.28% | +6.06% | +16.40% | +21.69% | +30.30% / +1.46% | 2.17 | R / - |
| EBGNG | 2025-07-30 | 2026-06-18 | 216 | 13.4% / 32 | 17.31 | helping 70.4 | +2.98% | store only | +20.39% | +36.43% | +15.54% | +14.45% | +43.60% / +6.81% | 2.88 | R / - |
| EMMVEE (Emmvee Photovoltaic Power Li) | 2025-11-18 | 2026-05-26 | 126 | 13.2% / 18 | 95.92 | helping 79.5 | +0.19% | ipo | +10.71% | +11.62% | +14.31% | +10.97% | +16.06% / +2.67% | 2.87 | R / - |
| ATHERENERG | 2025-05-06 | 2026-03-20 | 219 | 21.5% / 102 | 105.95 | hurting 22.7 | +1.08% | store only | -4.44% | -2.32% | +13.87% | -0.42% | +15.06% / -5.06% | 3.15 | R / F |
| SILVERBND | 2025-12-12 | 2026-01-13 | 21 | 12.1% / 11 | 1.2 | hurting 34.2 | +4.49% | other | +16.93% | +38.57% | +12.67% | +9.89% | +38.57% / +0.59% | 2.11 | R / - |
| GAUDIUMIVF (Gaudium IVF and Women Health) | 2026-02-27 | 2026-03-17 | 11 | 11.0% / 10 | 3.69 | hurting 23.1 | +0.29% | ipo | -8.39% | -10.25% | +12.54% | +1.25% | +22.13% / -17.10% | 1.97 | R / - |
| GROWW (Billionbrains Garage Venture) | 2025-11-12 | 2026-04-08 | 98 | 16.9% / 35 | 289.54 | mixed 45.7 | +0.55% | ipo | +11.53% | +19.63% | +12.41% | +0.07% | +21.74% / +2.56% | 3.01 | R / - |
| UTLSOLAR (Fujiyama Power Systems Limit) | 2025-11-20 | 2026-04-15 | 96 | 23.7% / 65 | 4.77 | helping 68.4 | +2.31% | ipo | +6.03% | +22.51% | +11.47% | +8.68% | +24.87% / +4.56% | 2.44 | R / - |
| MARSONS | 2026-03-13 | 2026-04-06 | 13 | 11.2% / 13 | 9.9 | hurting 25.1 | -0.24% | other | +7.86% | +15.19% | +10.64% | -5.80% | +20.43% / -2.61% | 1.39 | - / - |
| KWIL | 2026-02-16 | 2026-06-03 | 70 | 14.3% / 19 | 27.48 | helping 66.1 | +0.49% | other | +7.38% | +20.98% | +10.51% | +4.65% | +21.41% / +5.89% | 2.28 | R / - |
| ADVAIT | 2026-01-20 | 2026-04-06 | 49 | 15.9% / 34 | 4.83 | hurting 25.1 | +0.33% | other | +4.84% | +8.80% | +9.74% | -6.70% | +17.16% / -1.45% | 1.57 | - / - |
| OMNI (Omnitech Engineering Limited) | 2026-03-05 | 2026-06-30 | 76 | 10.8% / 17 | 16.72 | helping 63.4 | +1.43% | ipo | -7.42% | +1.24% | +9.51% | +9.60% | +13.91% / -9.21% | 1.63 | - / F |
| ARFIN | 2025-07-22 | 2026-04-08 | 174 | 14.5% / 52 | 8.07 | mixed 45.7 | +2.01% | store only | +6.80% | +9.97% | +9.34% | -3.00% | +10.95% / -2.29% | 1.89 | - / - |
| EBGNG | 2025-07-30 | 2026-04-10 | 170 | 37.9% / 136 | 10.68 | mixed 57.4 | -3.32% | store only | +4.33% | -2.48% | +9.19% | +1.70% | +14.75% / -6.30% | 1.55 | - / - |
| NEPHROPLUS (Nephrocare Health Services L) | 2025-12-17 | 2026-05-15 | 98 | 17.4% / 50 | 4.96 | helping 75.6 | +1.56% | ipo | -7.11% | -2.66% | +9.08% | +4.38% | +14.88% / -10.48% | 2.08 | R / F |
| OMNI (Omnitech Engineering Limited) | 2026-03-05 | 2026-05-22 | 51 | 11.1% / 12 | 25.24 | helping 75.0 | +2.25% | ipo | +7.95% | +7.50% | +8.83% | +3.73% | +10.76% / -7.48% | 1.1 | - / - |
| SUDEEPPHRM (Sudeep Pharma Limited) | 2025-11-28 | 2026-06-01 | 121 | 31.5% / 121 | 5.57 | helping 66.1 | +0.19% | ipo | -6.66% | +5.20% | +8.51% | +3.03% | +11.29% / -6.67% | 1.8 | - / F |
| CEINSYS | 2026-02-19 | 2026-03-25 | 23 | 14.9% / 23 | 5.57 | hurting 23.3 | -1.51% | other | -1.83% | +8.76% | +8.39% | -5.61% | +21.70% / -11.66% | 1.22 | R / F |
| SHREEJISPG | 2025-08-26 | 2026-05-04 | 166 | 22.9% / 74 | 19.54 | helping 80.2 | +1.43% | store only | -2.28% | -0.17% | +7.81% | +7.20% | +8.43% / -4.58% | 1.82 | - / F |
| BELRISE | 2025-05-28 | 2026-04-09 | 214 | 11.5% / 21 | 100.06 | mixed 45.4 | +1.00% | store only | +4.82% | +4.17% | +6.79% | -3.33% | +11.60% / +0.08% | 1.64 | - / - |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-06-19 | 127 | 18.7% / 18 | 58.89 | helping 70.9 | +1.34% | ipo | +6.42% | +3.02% | +6.78% | +6.49% | +14.65% / +1.46% | 1.01 | - / - |
| BLUSPRING | 2025-06-11 | 2026-06-17 | 250 | 52.1% / 225 | 5.1 | helping 68.6 | +2.32% | store only | +1.72% | +7.11% | +5.33% | +3.54% | +10.47% / -5.61% | 0.65 | - / - |
| GCSL | 2025-09-04 | 2026-05-25 | 175 | 27.5% / 123 | 14.92 | helping 79.1 | +0.00% | store only | +3.19% | +3.03% | +5.07% | +1.53% | +9.13% / -0.02% | 0.9 | - / - |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-06-02 | 69 | 16.8% / 16 | 26.04 | helping 67.9 | +0.62% | ipo | -7.86% | +0.72% | +5.04% | +0.72% | +7.03% / -15.22% | 0.65 | - / F |
| FRACTAL (Fractal Analytics Limited) | 2026-02-16 | 2026-04-21 | 41 | 15.4% / 40 | 26.51 | helping 81.3 | +0.01% | ipo | +9.61% | +16.05% | +4.59% | +4.08% | +23.40% / +1.41% | 1.15 | R / - |
| DECNGOLD | 2026-04-20 | 2026-06-15 | 38 | 13.4% / 13 | 31.95 | helping 68.1 | -0.01% | other | +18.13% | +2.92% | +4.31% | +1.97% | +18.13% / -5.16% | 0.51 | - / - |
| KSHINTL (KSH International Limited) | 2025-12-23 | 2026-02-06 | 30 | 13.7% / 20 | 5.75 | mixed 52.1 | -4.72% | ipo | +0.26% | +1.29% | +4.07% | +11.60% | +5.51% / -1.68% | 0.93 | - / - |
| DEFENCE | 2026-02-19 | 2026-04-15 | 34 | 14.6% / 24 | 1.34 | helping 68.4 | +3.28% | other | +0.84% | +1.82% | +3.89% | +1.10% | +6.33% / -1.86% | 0.77 | - / - |
| SIKA | 2026-04-20 | 2026-06-22 | 43 | 23.8% / 30 | 1.52 | helping 73.2 | -0.50% | other | -3.83% | +2.69% | +3.63% | +3.59% | +8.16% / -9.69% | 0.76 | - / F |
| CPPLUS | 2025-08-05 | 2026-03-02 | 141 | 20.4% / 70 | 24.1 | hurting 38.4 | +0.00% | store only | -5.66% | -7.52% | +3.28% | +7.60% | +4.79% / -9.16% | 0.61 | - / F |
| IBULLSLTD | 2025-11-10 | 2026-05-04 | 116 | 57.5% / 111 | 18.13 | helping 80.2 | +3.64% | other | -7.29% | -17.96% | +3.07% | +2.46% | +3.07% / -22.59% | 0.38 | - / F |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-05-21 | 107 | 13.0% / 17 | 47.87 | helping 74.2 | +0.68% | ipo | -11.40% | -13.53% | +2.74% | -2.19% | +2.74% / -18.86% | 0.33 | - / F |
| KWIL | 2026-02-16 | 2026-05-05 | 50 | 23.6% / 50 | 20.93 | helping 79.7 | -0.17% | other | -5.91% | -10.44% | +2.69% | +3.15% | +2.69% / -14.17% | 0.53 | - / F |
| VIDYAWIRES (Vidya Wires Limited) | 2025-12-10 | 2026-02-25 | 52 | 15.6% / 46 | 3.64 | mixed 50.7 | +0.61% | ipo | +2.44% | +9.18% | +2.21% | +12.16% | +9.18% / -1.82% | 0.55 | - / - |
| SKFINDUS | 2025-12-05 | 2026-06-22 | 131 | 24.5% / 92 | 4.75 | helping 73.2 | +0.24% | other | +4.70% | +3.51% | +1.92% | +1.88% | +5.21% / -4.86% | 0.43 | - / - |
| CMPDI (Central Mine Planning & Desi) | 2026-03-30 | 2026-06-16 | 51 | 10.1% / 13 | 94.07 | helping 67.2 | +0.73% | ipo | -2.76% | +2.04% | +1.61% | -0.84% | +6.57% / -6.39% | 0.29 | - / F |
| WEWORK (WeWork India Management Limi) | 2025-10-10 | 2026-06-30 | 174 | 35.1% / 159 | 12.13 | helping 63.4 | +1.55% | ipo | +5.36% | +1.94% | +1.44% | +1.52% | +6.02% / -3.15% | 0.35 | - / - |
| BELRISE | 2025-05-28 | 2026-02-03 | 171 | 14.7% / 22 | 76.72 | mixed 49.8 | +0.19% | store only | +0.54% | +3.80% | +1.33% | +6.62% | +5.97% / -0.57% | 0.32 | - / - |
| ATLANTAELE (Atlanta Electricals Limited) | 2025-09-29 | 2026-05-14 | 151 | 15.2% / 10 | 32.7 | helping 76.2 | -0.20% | ipo | -9.85% | +8.34% | +1.30% | -0.22% | +18.21% / -13.03% | 0.21 | - / F |
| BUILDPRO | 2026-01-09 | 2026-04-06 | 55 | 11.8% / 24 | 3.57 | hurting 25.1 | +0.29% | other | +1.42% | +9.78% | +0.89% | -15.55% | +9.78% / -1.31% | 0.13 | - / - |
| SHILCTECH | 2025-11-24 | 2026-04-08 | 90 | 13.9% / 37 | 12.02 | mixed 45.7 | +0.00% | other | +11.36% | +23.80% | +0.64% | -11.70% | +23.89% / -2.67% | 0.13 | R / - |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-04-22 | 42 | 33.2% / 41 | 11.29 | helping 81.6 | -0.68% | ipo | +1.49% | +3.11% | +0.51% | +0.06% | +9.49% / -8.89% | 0.06 | - / - |
| RHETAN | 2025-09-26 | 2026-01-02 | 66 | 10.3% / 33 | 2.17 | mixed 51.3 | +1.10% | store only | -2.21% | +1.63% | -0.01% | +3.50% | +4.30% / -4.41% | -0.0 | - / F |
| PIRAMALFIN | 2025-11-07 | 2026-01-02 | 39 | 13.1% / 29 | 35.68 | mixed 51.3 | +0.58% | other | +8.46% | +6.70% | -0.10% | +3.41% | +10.37% / -0.10% | -0.02 | - / - |
| GROWWPOWER | 2025-08-07 | 2026-02-06 | 123 | 15.4% / 67 | 1.96 | mixed 52.1 | +0.49% | store only | -1.36% | +1.17% | -0.49% | +7.04% | +3.11% / -1.94% | -0.1 | - / - |
| KIRLFER | 2026-04-20 | 2026-06-18 | 41 | 10.1% / 30 | 2.59 | helping 70.4 | +0.00% | other | +3.37% | -2.01% | -0.59% | -1.68% | +5.14% / -4.63% | -0.14 | - / - |
| SKFINDUS | 2025-12-05 | 2026-01-30 | 37 | 11.3% / 35 | 3.59 | hurting 31.8 | -0.38% | other | -3.20% | -4.84% | -0.60% | -3.40% | +4.73% / -6.36% | -0.17 | - / - |
| ASHIKA | 2026-04-20 | 2026-06-18 | 41 | 12.7% / 36 | 5.13 | helping 70.4 | +0.00% | other | -4.35% | -1.71% | -0.95% | -2.04% | +0.20% / -7.23% | -0.23 | - / F |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-06-16 | 79 | 14.7% / 10 | 19.18 | helping 67.2 | +0.43% | ipo | -3.31% | +3.84% | -1.12% | -3.57% | +9.53% / -3.31% | -0.15 | - / - |
| SGMART | 2025-09-12 | 2026-01-02 | 76 | 13.8% / 71 | 7.57 | mixed 51.3 | -0.04% | store only | -7.89% | -12.87% | -1.43% | +2.08% | -1.43% / -17.28% | -0.37 | - / F |
| AMAGI (Amagi Media Labs Limited) | 2026-01-21 | 2026-05-04 | 66 | 24.0% / 53 | 8.41 | helping 80.2 | +0.62% | ipo | -4.59% | -7.47% | -1.61% | -2.22% | +1.91% / -9.03% | -0.31 | - / F |
| PIRAMALFIN | 2025-11-07 | 2026-04-28 | 114 | 13.2% / 66 | 53.14 | helping 77.3 | +0.56% | other | -4.24% | -5.00% | -1.69% | -3.38% | -0.12% / -6.49% | -0.37 | - / F |
| EMMVEE (Emmvee Photovoltaic Power Li) | 2025-11-18 | 2026-04-15 | 98 | 28.7% / 87 | 50.64 | helping 68.4 | +2.80% | ipo | +0.30% | +10.21% | -1.86% | -4.66% | +10.21% / -2.72% | -0.3 | - / - |
| NIMBSPROJ | 2026-04-06 | 2026-05-11 | 23 | 15.6% / 21 | 4.66 | helping 83.1 | +3.76% | other | +1.70% | +2.44% | -1.87% | -1.19% | +5.53% / -4.48% | -0.22 | - / - |
| SMALL250 | 2025-11-13 | 2026-05-04 | 113 | 15.5% / 111 | 1.44 | helping 80.2 | +2.49% | other | -0.29% | -4.73% | -1.91% | -2.52% | +0.87% / -4.73% | -0.53 | - / F |
| ICICIAMC (ICICI Prudential Asset Manag) | 2025-12-19 | 2026-04-09 | 72 | 14.6% / 28 | 127.8 | mixed 45.4 | +0.74% | ipo | +1.95% | +0.56% | -2.21% | -12.33% | +7.17% / -2.21% | -0.5 | - / - |
| ADVAIT | 2026-01-20 | 2026-06-04 | 89 | 10.9% / 26 | 10.71 | helping 65.9 | +1.11% | other | -0.70% | +8.67% | -2.31% | -6.89% | +9.40% / -4.11% | -0.38 | - / - |
| SML100CASE | 2025-09-12 | 2026-05-04 | 154 | 16.3% / 149 | 1.99 | helping 80.2 | +2.44% | store only | +0.38% | -4.29% | -2.67% | -3.28% | +0.86% / -4.29% | -0.79 | - / F |
| SEIL | 2026-04-20 | 2026-06-22 | 43 | 17.3% / 29 | 7.31 | helping 73.2 | -0.22% | other | -0.54% | +4.83% | -2.84% | -2.88% | +7.74% / -6.15% | -0.58 | - / F |
| TENNIND (Tenneco Clean Air India Limi) | 2025-11-19 | 2026-04-20 | 100 | 13.4% / 32 | 31.78 | helping 76.1 | +0.52% | ipo | -5.62% | +7.08% | -3.31% | -4.09% | +8.74% / -7.54% | -0.81 | - / F |
| ENRIN | 2025-06-19 | 2026-05-27 | 230 | 41.1% / 164 | 159.61 | helping 79.1 | +1.30% | store only | -2.99% | -10.55% | -3.38% | -5.62% | +1.50% / -10.55% | -0.77 | - / F |
| RUBICON (Rubicon Research Limited) | 2025-10-16 | 2026-02-04 | 74 | 17.1% / 54 | 10.47 | mixed 54.8 | +0.65% | ipo | +0.22% | +1.98% | -3.52% | +1.69% | +1.98% / -3.52% | -0.8 | - / - |
| TATACAP | 2025-10-13 | 2026-06-19 | 167 | 16.7% / 85 | 75.49 | helping 70.9 | +0.20% | other | +0.42% | -4.73% | -3.96% | -4.25% | +0.42% / -5.80% | -1.22 | - / F |
| CLEANMAX (Clean Max Enviro Energy Solu) | 2026-03-02 | 2026-06-19 | 72 | 20.1% / 25 | 27.29 | helping 70.9 | +2.17% | ipo | -7.11% | -9.84% | -4.54% | -4.83% | +6.71% / -10.37% | -0.75 | - / - |
| EBGNG | 2025-07-30 | 2026-05-04 | 184 | 13.2% / 10 | 13.16 | helping 80.2 | +2.21% | store only | -7.19% | -8.29% | -4.72% | -5.33% | -2.80% / -9.82% | -0.74 | - / F |
| BHARATCOAL (Bharat Coking Coal Limited) | 2026-01-19 | 2026-05-29 | 86 | 25.3% / 85 | 53.62 | helping 72.7 | +0.39% | ipo | +0.53% | -9.47% | -4.89% | -7.46% | +2.53% / -11.69% | -1.07 | - / F |
| UTLSOLAR (Fujiyama Power Systems Limit) | 2025-11-20 | 2026-05-27 | 125 | 15.0% / 20 | 11.43 | helping 79.1 | +4.99% | ipo | +7.34% | -7.31% | -5.76% | -7.99% | +7.34% / -7.31% | -1.04 | - / F |
| KOVAI | 2026-04-20 | 2026-06-23 | 44 | 10.4% / 39 | 2.44 | helping 67.6 | -1.68% | other | -0.83% | -2.16% | -5.76% | -5.71% | -0.20% / -5.76% | -1.93 | - / F |
| POWERICA (Powerica Limited) | 2026-04-02 | 2026-06-19 | 52 | 23.3% / 17 | 16.08 | helping 70.9 | +1.90% | ipo | +4.19% | -8.93% | -5.80% | -6.09% | +9.93% / -9.86% | -0.98 | - / - |
| LGEINDIA (LG Electronics India Limited) | 2025-10-14 | 2026-04-29 | 131 | 19.7% / 131 | 152.09 | helping 78.9 | -0.44% | ipo | -4.77% | -3.33% | -5.93% | -7.45% | -1.66% / -7.99% | -1.39 | - / F |
| ICICIAMC (ICICI Prudential Asset Manag) | 2025-12-19 | 2026-05-29 | 105 | 11.7% / 26 | 76.38 | helping 72.7 | -1.09% | ipo | -7.17% | -7.46% | -6.22% | -8.79% | -1.95% / -8.46% | -2.03 | - / F |
| SHILCTECH | 2025-11-24 | 2026-02-03 | 48 | 30.1% / 48 | 11.55 | mixed 49.8 | +0.00% | other | +3.71% | -1.66% | -6.52% | -1.23% | +3.71% / -6.52% | -0.9 | - / - |
| RHETAN | 2025-09-26 | 2026-05-26 | 160 | 18.0% / 18 | 10.96 | helping 79.5 | -0.20% | store only | +1.71% | +3.11% | -8.13% | -11.47% | +5.15% / -9.16% | -1.58 | - / - |
| JAINREC (Jain Resource Recycling Limi) | 2025-10-01 | 2026-03-24 | 117 | 19.9% / 86 | 55.03 | hurting 19.3 | +0.53% | ipo | +1.19% | -6.81% | -8.33% | -23.28% | +1.46% / -10.53% | -1.81 | - / F |
| JAYKAY | 2025-12-03 | 2026-05-26 | 115 | 40.4% / 115 | 2.15 | helping 79.5 | -1.24% | other | -8.35% | -12.32% | -8.88% | -12.22% | +7.94% / -15.41% | -1.33 | - / - |
| PARKHOSPS (Park Medi World Limited) | 2025-12-17 | 2026-06-30 | 128 | 13.1% / 14 | 17.54 | helping 63.4 | +1.90% | ipo | -6.44% | -6.05% | -8.97% | -8.88% | -3.16% / -11.25% | -2.05 | - / F |
| SHRINGARMS | 2025-09-17 | 2026-01-01 | 72 | 16.2% / 41 | 25.39 | mixed 45.4 | +0.21% | store only | -0.49% | +2.20% | -9.34% | -3.77% | +2.20% / -9.34% | -2.23 | - / F |
| MOGOLD | 2025-07-31 | 2026-03-02 | 144 | 10.6% / 22 | 1.7 | hurting 38.4 | -2.00% | store only | -2.48% | -5.29% | -9.56% | -5.24% | -0.62% / -18.11% | -3.4 | - / F |
| GOLDBND | 2025-12-12 | 2026-03-02 | 53 | 10.5% / 22 | 1.12 | hurting 38.4 | -0.44% | other | -4.26% | -7.51% | -10.71% | -6.39% | -2.52% / -20.46% | -3.4 | - / F |
| KENNAMET | 2026-04-20 | 2026-06-22 | 43 | 12.3% / 30 | 2.11 | helping 73.2 | +0.65% | other | -3.12% | -10.08% | -11.67% | -11.71% | -0.77% / -12.34% | -2.75 | - / F |
| GROWW (Billionbrains Garage Venture) | 2025-11-12 | 2026-02-12 | 63 | 24.3% / 59 | 655.31 | mixed 59.5 | +0.24% | ipo | -5.92% | -8.42% | -13.48% | -3.80% | -3.99% / -17.15% | -2.69 | - / F |
| PNGSREVA (PNGS Reva Diamond Jewellery ) | 2026-03-04 | 2026-04-28 | 35 | 19.4% / 35 | 8.35 | helping 77.3 | +2.09% | ipo | -0.24% | -14.26% | -13.68% | -15.37% | +3.60% / -17.22% | -2.08 | - / F |
| WAKEFIT (Wakefit Innovations Limited) | 2025-12-15 | 2026-02-10 | 38 | 13.1% / 37 | 3.16 | helping 65.3 | +1.40% | ipo | +4.64% | -6.74% | -15.42% | -7.11% | +6.10% / -15.48% | -3.93 | - / - |
| MODIS | 2025-11-14 | 2026-04-30 | 111 | 25.9% / 110 | 1.33 | helping 76.7 | +1.91% | other | -8.42% | -9.92% | -16.55% | -16.69% | +0.17% / -16.72% | -2.55 | - / F |
| TRUALT (TruAlt Bioenergy Limited) | 2025-10-03 | 2026-06-09 | 165 | 39.8% / 165 | 24.61 | mixed 60.0 | +1.27% | ipo | -8.18% | -13.29% | -17.81% | -20.12% | -5.28% / -17.81% | -3.47 | - / F |
| SHRINGARMS | 2025-09-17 | 2026-02-17 | 103 | 11.3% / 21 | 20.65 | mixed 56.1 | +0.86% | store only | -4.46% | -17.62% | -21.29% | -13.73% | +1.93% / -27.45% | -5.27 | - / F |
| JAINREC (Jain Resource Recycling Limi) | 2025-10-01 | 2026-05-04 | 141 | 11.8% / 20 | 42.75 | helping 80.2 | +0.49% | ipo | +18.86% | -1.53% | -22.31% | -22.92% | +21.43% / -22.31% | -5.86 | R / - |

R = runner, F = fell first (both in usual daily moves). "so far" = fewer than 20 sessions after entry.

## Part B cases: every gap and hold

**Q3 + Nov: 1 Jul - 20 Nov 2026: 5 gap-and-hold reactions, entry at the reaction day's OPEN, best first**

| Stock | reaction day | filed | gap | day | vol x | Rs cr a day | market | gap+after to s20 | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IGIL (International Gemological In) | 2026-10-22 | 2026-10-21 16:17 | +5.57% | +10.00% | 17.55 | 14.2 | hurting 20.3 | +38.31% | +17.54% | +18.58% | +31.00% | +27.53% | +32.92% / +4.19% | 10.29 | R / - |
| PPLPHARMA (Piramal Pharma Limited) | 2026-10-28 | 2026-10-27 21:02 | +7.74% | +17.15% | 41.04 | 43.39 | hurting 20.4 | n/a | +9.15% | +15.07% | not yet | +10.36% | +15.07% / +7.79% | n/a | R / - (so far, 18 s) |
| RKFORGE (Ramkrishna Forgings Limited) | 2026-11-02 | 2026-10-30 16:23 | +6.66% | +7.61% | 12.13 | 37.75 | hurting 19.9 | n/a | +0.56% | +13.72% | not yet | +6.37% | +14.76% / +0.21% | n/a | R / - (so far, 15 s) |
| SYNGENE (Syngene International Limite) | 2026-10-28 | 2026-10-27 19:35 | +5.41% | +12.19% | 76.08 | 17.88 | hurting 20.4 | n/a | +5.34% | +13.19% | not yet | +8.48% | +17.02% / +3.26% | n/a | R / - (so far, 18 s) |
| RELIANCE (Reliance Industries Limited) | 2026-11-02 | 2026-10-30 19:40 | +5.43% | +11.60% | 7.12 | 1735.98 | hurting 19.9 | n/a | +7.48% | +9.09% | not yet | +1.74% | +12.17% / +5.85% | n/a | R / - (so far, 15 s) |

**Jan-Jun 2026 (comparison): 22 gap-and-hold reactions, entry at the reaction day's OPEN, best first**

| Stock | reaction day | filed | gap | day | vol x | Rs cr a day | market | gap+after to s20 | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCL (Fineotex Chem) | 2026-05-18 | 2026-05-15 20:40 | +6.09% | +19.97% | 36.68 | 11.6 | helping 75.6 | +63.13% | +23.16% | +51.50% | +53.76% | +49.06% | +61.32% / +13.08% | 11.46 | R / - |
| BAJAJCON (Bajaj Consumer Care Limited) | 2026-01-22 | 2026-01-21 16:15 | +9.11% | +19.98% | 45.62 | 12.71 | hurting 20.4 | +60.29% | +19.57% | +45.74% | +46.90% | +42.17% | +55.88% / +9.96% | 13.8 | R / - |
| BALAMINES (Balaji Amines Limited) | 2026-05-14 | 2026-05-13 19:30 | +10.58% | +19.99% | 15.96 | 17.98 | helping 75.9 | +51.82% | +22.55% | +21.72% | +37.30% | +38.44% | +49.87% / +8.52% | 7.88 | R / - |
| DATAPATTNS (Data Patterns (India) Limite) | 2026-02-06 | 2026-02-05 16:53 | +6.99% | +7.93% | 9.95 | 137.05 | mixed 52.4 | +38.35% | +3.09% | +7.93% | +29.30% | +33.90% | +29.30% / +0.88% | 5.11 | R / - |
| RAIN (Rain Industries Limited) | 2026-05-11 | 2026-05-08 20:20 | +7.63% | +13.90% | 27.5 | 35.85 | helping 87.7 | +33.92% | +1.41% | +0.98% | +24.42% | +27.84% | +29.50% / -1.39% | 5.94 | R / - |
| GVT&D (GE Vernova T&D India Limited) | 2026-01-29 | 2026-01-28 17:44 | +5.20% | +8.71% | 4.21 | 183.48 | hurting 28.2 | +30.80% | +14.40% | +19.65% | +24.34% | +20.57% | +24.34% / +3.33% | 5.41 | R / - |
| POWERINDIA (Hitachi Energy) | 2026-02-06 | 2026-02-05 17:00 | +8.86% | +13.92% | 7.44 | 348.97 | mixed 52.4 | +34.69% | +8.62% | +9.33% | +23.73% | +28.33% | +23.73% / +4.65% | 5.09 | R / - |
| UNIVCABLES (Universal Cables Limited) | 2026-05-25 | 2026-05-23 23:00 | +8.69% | +15.20% | 26.36 | 18.16 | helping 75.0 | +33.28% | -0.57% | +5.30% | +22.63% | +17.53% | +22.63% / -0.57% | 3.12 | R / - |
| IDEAFORGE (Ideaforge Technology Limited) | 2026-05-04 | 2026-04-30 20:22 | +16.55% | +19.99% | 18.87 | 34.96 | helping 76.7 | +32.24% | +14.67% | +15.31% | +13.46% | +13.32% | +20.48% / +2.96% | 2.22 | R / - |
| COFORGE (Coforge Limited) | 2026-05-06 | 2026-05-05 16:58 | +7.91% | +9.55% | 8.83 | 297.95 | helping 79.7 | +21.57% | +4.69% | +11.96% | +12.66% | +13.12% | +20.48% / +1.06% | 3.61 | R / - |
| SHRIPISTON (SPR Auto Technologies Limite) | 2026-02-03 | 2026-02-02 18:06 | +5.03% | +6.18% | 2.87 | 20.81 | hurting 34.1 | +14.98% | +8.63% | +7.94% | +9.47% | +13.65% | +13.76% / +1.09% | 2.14 | R / - |
| VIJAYA (Vijaya Diagnostic Centre Lim) | 2026-05-08 | 2026-05-07 19:19 | +5.04% | +5.86% | 13.35 | 14.5 | helping 89.2 | +13.60% | +0.07% | -0.76% | +8.15% | +10.22% | +8.15% / -3.83% | 2.36 | - / - |
| HARIOMPIPE (Hariom Pipe Industries Limit) | 2026-05-25 | 2026-05-22 18:21 | +13.84% | +19.99% | 12.13 | 6.43 | helping 75.0 | +22.43% | +2.59% | +3.41% | +7.55% | +2.45% | +9.45% / -3.09% | 1.35 | - / - |
| SUPRIYA (Supriya Lifescience Limited) | 2026-05-29 | 2026-05-27 18:32 | +9.92% | +20.00% | 34.74 | 11.25 | helping 79.1 | +14.98% | +7.30% | +5.60% | +4.60% | +2.36% | +18.62% / +1.54% | 1.24 | R / - |
| GLAND (Gland Pharma Limited) | 2026-05-18 | 2026-05-15 16:20 | +13.58% | +15.43% | 76.17 | 22.68 | helping 75.6 | +18.46% | +9.99% | +8.03% | +4.29% | -0.41% | +9.99% / +1.63% | 1.24 | - / - |
| SANSERA (Sansera Engineering Limited) | 2026-05-21 | 2026-05-21 06:00 | +13.43% | +14.81% | 15.05 | 39.65 | helping 73.4 | +16.11% | +4.32% | +3.75% | +2.37% | -2.35% | +5.01% / -0.49% | 0.57 | - / - |
| PTCIL (PTC Industries) | 2026-06-01 | 2026-05-30 20:29 | +5.76% | +14.19% | 19.05 | 18.74 | helping 72.7 | +6.19% | +8.17% | +8.63% | +0.40% | -2.17% | +13.17% / +0.40% | 0.13 | R / - |
| TRANSRAILL (Transrail Lighting Limited) | 2026-02-03 | 2026-02-02 19:24 | +8.71% | +9.36% | 2.9 | 29.97 | hurting 34.1 | +8.14% | +4.75% | +4.56% | -0.52% | +3.66% | +9.35% / -0.52% | -0.13 | - / - |
| SBIN (State Bank of India) | 2026-02-09 | 2026-02-07 13:30 | +5.03% | +7.46% | 5.07 | 1022.44 | mixed 52.1 | +3.01% | +7.02% | +8.58% | -1.92% | +5.61% | +9.63% / -1.92% | -0.95 | R / - |
| KALYANKJIL (Kalyan Jewellers) | 2026-02-09 | 2026-02-06 15:59 | +6.51% | +15.02% | 29.85 | 249.25 | mixed 52.1 | +2.30% | +3.22% | -0.94% | -3.95% | +3.58% | +7.99% / -3.95% | -0.82 | - / - |
| SCI (Shipping Corporation Of Indi) | 2026-02-09 | 2026-02-06 20:07 | +12.26% | +19.59% | 32.58 | 38.42 | mixed 52.1 | +4.89% | +6.20% | +2.39% | -6.57% | +0.96% | +9.89% / -6.57% | -1.68 | - / - |
| JKPAPER (JK Paper Limited) | 2026-05-19 | 2026-05-18 20:11 | +6.31% | +6.60% | 12.77 | 8.73 | helping 69.9 | -3.85% | -0.48% | -8.35% | -9.56% | -15.05% | +0.27% / -12.31% | -2.46 | - / F |

**Q3 + Nov: 1 Jul - 20 Nov 2026: 29 strong closes without a gap, entry at the NEXT open, best first**

| Stock | reaction day | filed | gap | day | vol x | Rs cr a day | market | gap+after to s20 | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XPROINDIA (Xpro India Limited) | 2026-11-04 | 2026-11-03 16:44 | -1.64% | +10.71% | 5.0 | 7.32 | hurting 26.5 | n/a | -0.22% | +13.80% | not yet | +14.18% | +15.16% / -0.88% | n/a | R / - (so far, 12 s) |
| UNITDSPR (United Spirits Limited) | 2026-10-29 | 2026-10-28 17:46 | +0.07% | +5.06% | 3.81 | 121.63 | hurting 20.9 | n/a | +8.01% | +10.36% | not yet | +4.63% | +13.58% / +3.30% | n/a | R / - (so far, 16 s) |
| ENGINERSIN (Engineers India Limited) | 2026-11-02 | 2026-10-30 15:47 | +3.28% | +15.01% | 11.0 | 84.3 | hurting 19.9 | n/a | +2.83% | +8.88% | not yet | +4.79% | +9.18% / +0.92% | n/a | - / - (so far, 14 s) |
| TATACONSUM (TATA CONSUMER PRODUCTS LIMIT) | 2026-10-27 | 2026-10-26 16:39 | +3.47% | +6.78% | 7.32 | 133.4 | hurting 15.5 | n/a | +7.63% | +8.72% | not yet | +4.01% | +15.94% / +0.33% | n/a | R / - (so far, 18 s) |
| SONACOMS (Sona BLW Precision Forgings ) | 2026-10-27 | 2026-10-26 17:06 | +3.38% | +8.95% | 10.36 | 162.32 | hurting 15.5 | n/a | +5.38% | +8.19% | not yet | +3.48% | +8.42% / +2.29% | n/a | - / - (so far, 18 s) |
| LINDEINDIA (Linde India Limited) | 2026-11-04 | 2026-11-03 16:52 | -2.54% | +9.27% | 13.72 | 7.43 | hurting 26.5 | n/a | +5.85% | +6.51% | not yet | +6.89% | +7.23% / -2.13% | n/a | - / - (so far, 12 s) |
| PGEL (PG Electroplast Limited) | 2026-10-28 | 2026-10-27 19:25 | +1.89% | +7.16% | 14.1 | 50.44 | hurting 20.4 | n/a | +0.52% | +5.71% | not yet | +0.01% | +10.24% / -0.74% | n/a | - / - (so far, 17 s) |
| HCLTECH (HCL Technologies Limited) | 2026-10-13 | 2026-10-12 16:58 | +1.83% | +8.42% | 9.64 | 341.42 | hurting 31.6 | +15.04% | +7.89% | +6.10% | +5.68% | +5.55% | +9.24% / +0.53% | 2.07 | R / - |
| WIPRO (Wipro Limited) | 2026-10-16 | 2026-10-15 15:47 | -2.21% | +5.95% | 7.9 | 229.82 | hurting 30.1 | +11.81% | +2.83% | +6.74% | +5.18% | +5.54% | +8.15% / -1.01% | 2.42 | R / - |
| AFFLE (Affle 3i Limited) | 2026-11-02 | 2026-10-30 18:20 | +0.60% | +12.27% | 31.68 | 16.77 | hurting 19.9 | n/a | +5.12% | +4.83% | not yet | +0.74% | +8.12% / +4.83% | n/a | - / - (so far, 14 s) |
| DRREDDY (Dr. Reddy's Laboratories Lim) | 2026-10-26 | 2026-10-23 17:29 | +2.48% | +6.62% | 6.05 | 206.32 | hurting 14.6 | +13.07% | +2.52% | +4.66% | not yet | -1.58% | +7.02% / +0.08% | n/a | R / - (so far, 19 s) |
| DIXON (Dixon Technologies (India) L) | 2026-11-02 | 2026-10-30 16:07 | +0.73% | +11.99% | 5.64 | 308.08 | hurting 19.9 | n/a | +2.12% | +4.44% | not yet | +0.35% | +6.30% / -0.58% | n/a | - / - (so far, 14 s) |
| KRBL (KRBL Limited) | 2026-11-03 | 2026-11-02 16:03 | +3.61% | +10.59% | 30.64 | 12.54 | hurting 23.3 | n/a | +2.30% | +4.28% | not yet | +0.03% | +9.10% / +2.30% | n/a | - / - (so far, 13 s) |
| ZENSARTECH (Zensar Technologies Limited) | 2026-10-29 | 2026-10-28 22:14 | +1.21% | +8.11% | 8.79 | 77.09 | hurting 20.9 | n/a | +5.35% | +4.24% | not yet | -1.48% | +6.55% / -3.99% | n/a | - / - (so far, 16 s) |
| NH (Narayana Hrudayalaya Ltd.) | 2026-11-02 | 2026-10-30 18:49 | +1.79% | +6.63% | 4.15 | 21.43 | hurting 19.9 | n/a | +3.48% | +2.13% | not yet | -1.96% | +4.74% / -0.85% | n/a | - / - (so far, 14 s) |
| SAILIFE (Sai Life Sciences Limited) | 2026-11-06 | 2026-11-05 22:57 | +3.80% | +11.95% | 30.17 | 60.53 | mixed 42.1 | n/a | +8.17% | +0.99% | not yet | +0.62% | +8.17% / -2.19% | n/a | - / - (so far, 10 s) |
| TECHM (Tech Mahindra Limited) | 2026-10-16 | 2026-10-15 16:57 | +3.76% | +8.48% | 10.34 | 383.59 | hurting 30.1 | +6.91% | +1.99% | +1.53% | +0.93% | +1.29% | +4.24% / +0.23% | 0.36 | - / - |
| ADVENZYMES (Advanced Enzyme Technologies) | 2026-11-02 | 2026-10-31 12:46 | +2.83% | +6.79% | 4.95 | 5.12 | hurting 19.9 | n/a | +1.94% | +0.74% | not yet | -3.35% | +6.26% / -1.63% | n/a | - / - (so far, 14 s) |
| MEDANTA (Global Health Limited) | 2026-11-04 | 2026-11-03 16:06 | +3.71% | +5.75% | 11.6 | 18.31 | hurting 26.5 | n/a | -0.28% | +0.25% | not yet | +0.63% | +3.29% / -3.17% | n/a | - / - (so far, 12 s) |
| BSE (BSE Limited) | 2026-11-05 | 2026-11-04 18:01 | +1.76% | +5.23% | 2.5 | 1092.19 | hurting 34.6 | n/a | +3.72% | -0.11% | not yet | -1.42% | +4.48% / -0.35% | n/a | - / - (so far, 11 s) |
| BSOFT (BIRLASOFT LIMITED) | 2026-10-29 | 2026-10-28 17:15 | +2.35% | +11.89% | 58.74 | 46.89 | hurting 20.9 | n/a | -1.58% | -2.32% | not yet | -8.04% | +1.09% / -10.95% | n/a | - / F (so far, 16 s) |
| NORTHARC (Northern Arc Capital Limited) | 2026-11-04 | 2026-11-03 17:17 | +3.49% | +6.27% | 2.62 | 15.0 | hurting 26.5 | n/a | -0.23% | -2.39% | not yet | -2.01% | +1.07% / -3.73% | n/a | - / - (so far, 12 s) |
| BALKRISIND (Balkrishna Industries Limite) | 2026-11-05 | 2026-11-04 18:59 | +2.24% | +7.05% | 6.04 | 30.35 | hurting 34.6 | n/a | -4.30% | -3.03% | not yet | -4.34% | +0.42% / -5.36% | n/a | - / F (so far, 11 s) |
| DALMIASUG (Dalmia Bharat Sugar and Indu) | 2026-11-04 | 2026-11-03 18:54 | +0.33% | +16.55% | 24.39 | 12.49 | hurting 26.5 | n/a | -0.78% | -4.71% | not yet | -4.33% | +1.57% / -6.95% | n/a | - / F (so far, 12 s) |
| SANDUMA (Sandur Manganese & Iron Ores) | 2026-11-04 | 2026-11-03 17:59 | +4.26% | +10.19% | 25.03 | 7.08 | hurting 26.5 | n/a | -1.19% | -5.18% | not yet | -4.80% | +1.25% / -8.01% | n/a | - / F (so far, 12 s) |
| EMUDHRA (eMudhra Limited) | 2026-11-05 | 2026-11-04 19:34 | +3.66% | +7.13% | 2.28 | 16.33 | hurting 34.6 | n/a | -5.88% | -7.50% | not yet | -8.81% | -1.65% / -8.05% | n/a | - / F (so far, 11 s) |
| WABAG (VA Tech Wabag Limited) | 2026-11-06 | 2026-11-05 16:25 | +3.20% | +6.57% | 3.89 | 62.87 | mixed 42.1 | n/a | +1.00% | -7.62% | not yet | -7.99% | +3.08% / -7.62% | n/a | - / F (so far, 10 s) |
| PRICOLLTD (Pricol Limited) | 2026-11-05 | 2026-11-04 15:32 | +4.65% | +7.58% | 5.55 | 21.41 | hurting 34.6 | n/a | +1.55% | -12.48% | not yet | -13.79% | +3.50% / -15.04% | n/a | - / - (so far, 11 s) |
| SHRINGARMS (Shringar House of Mangalsutr) | 2026-11-05 | 2026-11-04 18:54 | +1.96% | +7.12% | 6.51 | 29.82 | hurting 34.6 | n/a | -2.21% | -23.07% | not yet | -24.38% | -0.03% / -25.91% | n/a | - / F (so far, 11 s) |

## By situation (leads, not rules)

**IPO base breakouts, Q3 + Nov** (entry at the next open; a bucket under 10 cases is too few to read)

| Situation | Bucket | Cases | 10 s middle / avg excess | 20 s middle / avg excess (n) | runners | fell first |
|---|---|---|---|---|---|---|
| market state | helping | 21 | +0.61% / -0.44% | -0.58% / +0.13% (20) | 5 | 8 |
| market state | hurting | 26 | -6.79% / -1.62% | -11.01% / -5.89% (23) | 3 | 15 |
| market state | mixed | 51 | +1.62% / +4.29% | -3.05% / +4.51% (31) | 12 | 18 |
| market line 20 sessions | down 3%+ (too few) | 5 | +0.17% / -3.27% | +2.84% / +0.77% (2) | 1 | 2 |
| market line 20 sessions | flat | 76 | -2.16% / +1.03% | -5.17% / -1.40% (56) | 13 | 33 |
| market line 20 sessions | up 3%+ | 17 | +1.62% / +3.56% | +6.65% / +5.22% (16) | 6 | 6 |
| next-day opening gap | 0 to 3% | 64 | -2.19% / +0.49% | -2.40% / +1.26% (50) | 13 | 27 |
| next-day opening gap | 3%+ (too few) | 9 | -3.23% / +7.03% | -6.42% / +0.67% (9) | 4 | 1 |
| next-day opening gap | gap down | 23 | +2.00% / +0.72% | -4.39% / -4.16% (15) | 3 | 13 |
| next-day opening gap | unknown (too few) | 2 | not yet | not yet | 0 | 0 |
| breakout-day close in range | bottom third (too few) | 5 | -7.47% / -11.70% | -3.45% / -15.15% (3) | 0 | 3 |
| breakout-day close in range | middle | 22 | -1.45% / -0.74% | -1.48% / -2.48% (19) | 3 | 12 |
| breakout-day close in range | top third | 71 | -0.26% / +2.85% | -3.79% / +1.91% (52) | 17 | 26 |
| volume against usual | 1.5-3x | 24 | -8.10% / -3.92% | -7.87% / -3.83% (17) | 2 | 13 |
| volume against usual | 3x+ | 63 | +0.19% / +2.72% | -3.54% / +1.06% (48) | 13 | 27 |
| volume against usual | under 1.5x | 11 | +2.75% / +2.00% | +7.13% / +2.32% (9) | 5 | 1 |
| money traded a day | Rs 1-5 cr | 29 | +1.35% / +4.25% | -0.76% / +3.47% (22) | 8 | 10 |
| money traded a day | Rs 25 cr+ | 31 | -2.31% / +1.79% | -6.94% / +0.78% (22) | 6 | 15 |
| money traded a day | Rs 5-25 cr | 38 | -4.18% / -1.77% | -3.71% / -2.89% (30) | 6 | 16 |
| close above the prior high | 3-8% | 34 | +0.52% / +3.17% | -3.38% / +2.05% (26) | 8 | 11 |
| close above the prior high | 8%+ (too few) | 5 | +7.04% / +4.25% | -1.25% / +1.13% (4) | 0 | 3 |
| close above the prior high | under 3% | 59 | -3.48% / -0.20% | -4.17% / -1.16% (44) | 12 | 27 |
| close above its 20-session average | 12%+ | 54 | +0.61% / +3.11% | -3.63% / +0.07% (41) | 11 | 22 |
| close above its 20-session average | 5-12% | 42 | -3.62% / -0.58% | -3.71% / -0.26% (32) | 8 | 18 |
| close above its 20-session average | under 5% (too few) | 2 | -2.63% / -6.13% | +14.21% / +12.21% (1) | 1 | 1 |
| sessions since listing | 10-40 | 24 | -2.00% / +2.65% | -5.02% / +1.65% (18) | 6 | 13 |
| sessions since listing | 121-250 | 38 | -0.70% / +0.17% | -2.26% / -0.78% (30) | 7 | 13 |
| sessions since listing | 41-120 | 36 | -0.73% / +1.72% | -3.38% / +0.02% (26) | 7 | 15 |
| base depth | 10-20% | 69 | +0.21% / +0.71% | -2.44% / +0.97% (52) | 15 | 30 |
| base depth | 20-35% | 23 | -2.83% / -0.41% | -8.22% / -4.87% (16) | 3 | 9 |
| base depth | 35%+ (too few) | 6 | +4.25% / +11.42% | -0.94% / +5.76% (6) | 2 | 2 |
| base length (sessions) | 10-20 | 31 | -1.95% / +1.14% | -2.83% / +0.65% (24) | 6 | 14 |
| base length (sessions) | 21-60 | 49 | -0.26% / +0.70% | -4.00% / -1.37% (34) | 10 | 19 |
| base length (sessions) | 61+ | 18 | -2.67% / +2.72% | -2.78% / +2.35% (16) | 4 | 8 |

**IPO base breakouts, all of 2026 (Jan - 20 Nov)** (entry at the next open; a bucket under 10 cases is too few to read)

| Situation | Bucket | Cases | 10 s middle / avg excess | 20 s middle / avg excess (n) | runners | fell first |
|---|---|---|---|---|---|---|
| market state | helping | 84 | +1.82% / +1.11% | +0.51% / +0.92% (83) | 20 | 38 |
| market state | hurting | 40 | -4.77% / -0.98% | -4.38% / -4.34% (37) | 9 | 23 |
| market state | mixed | 77 | +2.47% / +4.65% | +0.64% / +4.67% (57) | 21 | 24 |
| market line 20 sessions | down 3%+ | 12 | -1.07% / -3.61% | +11.33% / -0.14% (9) | 6 | 7 |
| market line 20 sessions | flat | 109 | +1.21% / +1.76% | -2.10% / -0.24% (89) | 22 | 45 |
| market line 20 sessions | up 3%+ | 80 | +1.94% / +2.78% | +1.61% / +2.59% (79) | 22 | 33 |
| next-day opening gap | 0 to 3% | 136 | +0.94% / +1.45% | +0.15% / +1.34% (122) | 34 | 57 |
| next-day opening gap | 3%+ | 15 | -0.70% / +5.80% | -1.87% / +1.65% (15) | 6 | 3 |
| next-day opening gap | gap down | 48 | +2.71% / +1.62% | -0.50% / -0.15% (40) | 10 | 25 |
| next-day opening gap | unknown (too few) | 2 | not yet | not yet | 0 | 0 |
| breakout-day close in range | bottom third | 11 | -1.77% / -1.72% | -0.59% / -2.06% (9) | 3 | 5 |
| breakout-day close in range | middle | 47 | +1.17% / +1.56% | +3.49% / +0.23% (44) | 13 | 21 |
| breakout-day close in range | top third | 143 | +1.46% / +2.22% | -0.76% / +1.53% (124) | 34 | 59 |
| volume against usual | 1.5-3x | 55 | -0.48% / +1.55% | -1.46% / -1.55% (48) | 12 | 25 |
| volume against usual | 3x+ | 117 | +0.98% / +1.76% | +0.74% / +1.57% (102) | 29 | 51 |
| volume against usual | under 1.5x | 29 | +1.82% / +2.73% | +2.21% / +3.57% (27) | 9 | 9 |
| money traded a day | Rs 1-5 cr | 59 | +1.73% / +3.32% | +0.74% / +2.67% (52) | 18 | 21 |
| money traded a day | Rs 25 cr+ | 60 | +0.56% / +1.01% | -3.05% / -1.25% (51) | 12 | 30 |
| money traded a day | Rs 5-25 cr | 82 | +1.27% / +1.35% | +1.04% / +1.44% (74) | 20 | 34 |
| close above the prior high | 3-8% | 64 | +1.94% / +1.79% | -1.85% / +0.37% (56) | 15 | 26 |
| close above the prior high | 8%+ | 10 | +6.96% / +5.96% | +5.04% / +7.72% (9) | 2 | 4 |
| close above the prior high | under 3% | 127 | +0.44% / +1.52% | +0.15% / +0.82% (112) | 33 | 55 |
| close above its 20-session average | 12%+ | 95 | +2.06% / +3.09% | -0.76% / +1.92% (82) | 25 | 40 |
| close above its 20-session average | 5-12% | 100 | +0.86% / +0.65% | +0.10% / +0.00% (90) | 23 | 42 |
| close above its 20-session average | under 5% (too few) | 6 | -1.55% / +3.02% | -0.01% / +4.85% (5) | 2 | 3 |
| sessions since listing | 10-40 | 40 | +2.13% / +4.48% | +1.24% / +3.30% (34) | 13 | 15 |
| sessions since listing | 121-250 | 69 | +0.35% / +0.13% | +1.30% / -0.40% (61) | 14 | 28 |
| sessions since listing | 41-120 | 92 | +1.63% / +2.13% | -1.27% / +1.15% (82) | 23 | 42 |
| base depth | 10-20% | 141 | +1.98% / +2.37% | -0.06% / +1.41% (124) | 37 | 59 |
| base depth | 20-35% | 46 | -1.86% / +0.41% | -1.86% / -0.26% (39) | 10 | 21 |
| base depth | 35%+ | 14 | -2.58% / +1.08% | +2.25% / +1.21% (14) | 3 | 5 |
| base length (sessions) | 10-20 | 60 | +2.67% / +4.11% | +2.74% / +3.77% (53) | 19 | 22 |
| base length (sessions) | 21-60 | 95 | +1.90% / +1.32% | -1.28% / -0.59% (80) | 22 | 38 |
| base length (sessions) | 61+ | 46 | -2.67% / +0.01% | -0.96% / +0.66% (44) | 9 | 25 |

**Gap-up 5%+ reactions, all of 2026 (Jan - 8 Nov feed end)** (entry at the next open; a bucket under 10 cases is too few to read)

| Situation | Bucket | Cases | 10 s middle / avg excess | 20 s middle / avg excess (n) | runners | fell first |
|---|---|---|---|---|---|---|
| market state | helping | 57 | +1.03% / +0.63% | -0.84% / +0.99% (57) | 13 | 27 |
| market state | hurting | 47 | +3.57% / -1.26% | -1.34% / +0.23% (28) | 11 | 20 |
| market state | mixed (too few) | 9 | -0.66% / +2.61% | -6.03% / +5.00% (9) | 4 | 4 |
| market line 20 sessions | down 3%+ | 43 | +4.27% / -0.75% | +0.49% / +1.24% (24) | 10 | 16 |
| market line 20 sessions | flat | 31 | +2.22% / +2.19% | -0.84% / +3.26% (31) | 11 | 13 |
| market line 20 sessions | up 3%+ | 39 | -1.30% / -0.92% | -1.47% / -0.59% (39) | 7 | 22 |
| opening gap | 10%+ | 18 | +1.65% / +0.40% | -0.99% / +0.95% (16) | 6 | 7 |
| opening gap | 5-10% | 95 | +1.56% / -0.08% | -1.34% / +1.19% (78) | 22 | 44 |
| reaction-day close in range | bottom third | 44 | +0.64% / -1.94% | -1.44% / -1.62% (38) | 6 | 23 |
| reaction-day close in range | middle | 39 | -2.24% / -1.42% | -4.39% / -1.50% (31) | 11 | 21 |
| reaction-day close in range | top third | 30 | +6.34% / +4.69% | +4.19% / +8.64% (25) | 11 | 7 |
| volume against usual | 2-4x (too few) | 8 | +2.91% / -0.21% | -6.68% / -0.75% (6) | 1 | 4 |
| volume against usual | 4x+ | 104 | +1.86% / +0.09% | -1.15% / +1.40% (87) | 27 | 47 |
| volume against usual | under 2x (too few) | 1 | -4.23% / -7.80% | -3.92% / -9.40% (1) | 0 | 0 |
| money traded a day | Rs 100 cr+ | 14 | +5.54% / +2.63% | +10.94% / +6.75% (11) | 7 | 5 |
| money traded a day | Rs 25-100 cr | 31 | +0.80% / -0.64% | -4.40% / +0.79% (26) | 6 | 14 |
| money traded a day | Rs 5-25 cr | 68 | +1.86% / -0.25% | -0.99% / +0.23% (57) | 15 | 32 |
| above its 50-session average before | 0-10% above | 31 | -5.23% / -2.93% | -6.37% / -2.09% (28) | 6 | 18 |
| above its 50-session average before | 10%+ above | 37 | +2.16% / +2.06% | +2.24% / +3.33% (36) | 10 | 15 |
| above its 50-session average before | below it | 45 | +3.57% / +0.33% | -1.34% / +1.54% (30) | 12 | 18 |
| under its 3-month high before | 15%+ under | 30 | +3.44% / +0.46% | -2.58% / +1.24% (21) | 10 | 13 |
| under its 3-month high before | 5-15% under | 46 | +0.70% / -0.71% | -3.96% / +2.20% (38) | 12 | 22 |
| under its 3-month high before | within 5% | 37 | +1.03% / +0.51% | +1.43% / -0.05% (35) | 6 | 16 |

**Every results reaction, Q3 + Nov** (entry at the next open; a bucket under 10 cases is too few to read)

| Situation | Bucket | Cases | 10 s middle / avg excess | 20 s middle / avg excess (n) | runners | fell first |
|---|---|---|---|---|---|---|
| market state | hurting | 360 | +2.43% / -0.86% | +2.78% / +1.29% (69) | 108 | 143 |
| market state | mixed | 54 | +0.43% / +0.18% | not yet | 5 | 23 |
| market line 20 sessions | down 3%+ | 321 | +3.07% / -0.95% | +2.63% / -0.51% (30) | 92 | 111 |
| market line 20 sessions | flat | 93 | -1.62% / +0.07% | +4.49% / +2.66% (39) | 21 | 55 |
| opening gap | 0-5% | 198 | +2.30% / -0.73% | +5.17% / +3.26% (34) | 53 | 79 |
| opening gap | 10%+ (too few) | 3 | -1.27% / -2.19% | -5.41% / -6.72% (1) | 1 | 2 |
| opening gap | 5-10% | 24 | +3.10% / -2.49% | +3.40% / +0.11% (7) | 3 | 9 |
| opening gap | gap down | 189 | +2.28% / -0.47% | +0.22% / -0.60% (27) | 56 | 76 |
| reaction-day close in range | bottom third | 180 | +2.43% / -0.43% | +4.49% / +1.80% (37) | 47 | 70 |
| reaction-day close in range | middle | 111 | +1.43% / -1.21% | +2.04% / +0.10% (17) | 34 | 47 |
| reaction-day close in range | top third | 123 | +2.22% / -0.72% | +0.93% / +1.35% (15) | 32 | 49 |
| volume against usual | 2-4x | 139 | +2.36% / -0.71% | +4.49% / +0.19% (15) | 41 | 55 |
| volume against usual | 4x+ | 174 | +1.29% / -1.40% | +2.00% / +1.22% (42) | 43 | 75 |
| volume against usual | under 2x | 101 | +3.74% / +0.40% | +6.42% / +2.88% (12) | 29 | 36 |
| money traded a day | Rs 100 cr+ | 81 | +4.42% / +1.55% | +10.04% / +8.00% (22) | 39 | 28 |
| money traded a day | Rs 25-100 cr | 114 | +2.88% / -0.28% | -0.71% / -1.85% (24) | 36 | 48 |
| money traded a day | Rs 5-25 cr | 219 | +1.02% / -1.80% | -1.52% / -1.87% (23) | 38 | 90 |
| above its 50-session average before | 0-10% above | 111 | +1.20% / -1.55% | +3.95% / +2.54% (24) | 24 | 49 |
| above its 50-session average before | 10%+ above | 20 | +1.79% / -2.89% | -5.40% / -2.60% (7) | 1 | 9 |
| above its 50-session average before | below it | 283 | +2.83% / -0.25% | +3.71% / +1.21% (38) | 88 | 108 |
| under its 3-month high before | 15%+ under | 188 | +3.29% / -0.40% | +1.31% / -1.20% (20) | 54 | 66 |
| under its 3-month high before | 5-15% under | 161 | +1.64% / -1.19% | +5.39% / +2.23% (25) | 46 | 73 |
| under its 3-month high before | within 5% | 65 | +1.24% / -0.51% | +2.00% / +2.37% (24) | 13 | 27 |

## Limits and what is not verified

- Results feed ends 2026-11-07 20:25: later filings are missing. Results counted inside the windows: not in the liquid universe the evening before 2812; excluded: during 1642; kept 1489; not an NSE filing with a time (earningspulse row) 1951; excluded: special session 84.
- Listings found: {'ipo': 149, 'store only': 191, 'other': 411}. Left out: seen in another series before (migration): 35; rename (an old symbol stopped the session before at a price within 10%): 102. NSE's previous-close field on the listing day equals the issue price for 149 of 149 of the IPO-list listings with an issue price. Other (non-IPO) listings after 29 Sep 2025 left out: FINKURVE 2025-10-01, SYSTMTXC 2025-10-06, GROWWRLTY 2025-10-09, ELIQUID 2025-10-10, TATACAP 2025-10-13, MARKOLINES 2025-10-14, MONEYBOXX 2025-10-15, FLEXIADD 2025-10-16, MOENERGY 2025-10-16, MONIFTY100 2025-10-16, CANHLIFE 2025-10-17, MOMENTUM30 2025-10-17, NIFTYCASE 2025-10-20, GROWWSC250 2025-10-30, PIRAMALFIN 2025-11-07, CHOICEGOLD 2025-11-10, IBULLSLTD 2025-11-10, TMCV 2025-11-12, ADVENTHTL 2025-11-13, ENERGY 2025-11-13, SMALL250 2025-11-13, MODIS 2025-11-14, GROWWMC150 2025-11-17, CHEMICAL 2025-11-19, MOIPO 2025-11-20, SHILCTECH 2025-11-24, AONETMMQ50 2025-11-27, ENIFTY 2025-11-27, ESENSEX 2025-11-27, KSR 2025-11-27, MOSERVICE 2025-11-27, INDO-RE2 2025-12-01, MSCIADD 2025-12-01, PAUSHAKLTD 2025-12-01, JAYKAY 2025-12-03, GROWWCAPM 2025-12-04, MOMNC 2025-12-04, SKFINDUS 2025-12-05, MODINATUR 2025-12-11, GOLDBND 2025-12-12, SILVERBND 2025-12-12, MIDCAPADD 2025-12-18, SMALLADD 2025-12-18, VIVIMEDLAB 2025-12-18, DIVIDEND 2025-12-19, RUDRA 2025-12-19, TOP20 2025-12-19, GROWWMETAL 2025-12-23, NEUEON 2025-12-23, TWCGOLDETF 2026-01-02, ALGOQUANT 2026-01-06, BUILDPRO 2026-01-09, NEXT50ADD 2026-01-09, NEXT50ETF 2026-01-14, GROWWCHEM 2026-01-16, HALDER 2026-01-19, ADVAIT 2026-01-20, CLCIND 2026-01-30, GROWWPSE 2026-02-11, HEALTHCARE 2026-02-16, KWIL 2026-02-16, DCMSIL 2026-02-17, DSFCL 2026-02-17, INFRA 2026-02-18, CEINSYS 2026-02-19, DEFENCE 2026-02-19, ABSLMSCIN 2026-02-20, BONLON 2026-02-20, AARNAV 2026-02-25, TCC 2026-02-25, AONESILVER 2026-03-02, ABSL10BANK 2026-03-04, GROWWHOSPI 2026-03-05, BHANDA-RE2 2026-03-06, HILTON-RE2 2026-03-06, SBIMIDMOM 2026-03-06, INA 2026-03-09, AEPL 2026-03-12, BANK10ADD 2026-03-12, MARSONS 2026-03-13, SINGERIND 2026-03-19, BCPL 2026-03-27, GROWWPSUBK 2026-03-27, HSBCGOLD 2026-03-27, VALUE 2026-03-27, RMC 2026-04-01, AHLWEST 2026-04-06, NIMBSPROJ 2026-04-06, SBINMID150 2026-04-06, MOBANK10 2026-04-10, SAHLIBHFI 2026-04-10, 3BBLACKBIO 2026-04-20, ABANSENT 2026-04-20, ABMKNO 2026-04-20, ACSTECH 2026-04-20, AKCAPIT 2026-04-20, AMBALALSA 2026-04-20, ARIHANT 2026-04-20, ASHIKA 2026-04-20, ASTAR 2026-04-20, AVAILFC 2026-04-20, BAJAJST 2026-04-20, BATLIBOI 2026-04-20, BEEKAY 2026-04-20, BENGALASM 2026-04-20, BI 2026-04-20, BIMETAL 2026-04-20, BIRLAPREC 2026-04-20, BLACKROSE 2026-04-20, BLIL 2026-04-20, BNAGROCHEM 2026-04-20, BNALTD 2026-04-20, BTTL 2026-04-20, COCKERILL 2026-04-20, COMFINTE 2026-04-20, DAICHI 2026-04-20, DECNGOLD 2026-04-20, DISAQ 2026-04-20, DRAGARWQ 2026-04-20, ELANTAS 2026-04-20, ELCIDIN 2026-04-20, ELITECON 2026-04-20, ELPROINTL 2026-04-20, EMPOWER 2026-04-20, FEDDERSHOL 2026-04-20, FERMENTA 2026-04-20, FRONTSP 2026-04-20, GNRL 2026-04-20, GOODYEAR 2026-04-20, GRANDOAK 2026-04-20, GRAUWEIL 2026-04-20, GRAVISSHO 2026-04-20, HALDYNGL 2026-04-20, HAWKINCOOK 2026-04-20, HBESD 2026-04-20, INDPRUD 2026-04-20, INVPRECQ 2026-04-20, IWP 2026-04-20, KAMAHOLD 2026-04-20, KANCHI 2026-04-20, KENNAMET 2026-04-20, KIRANVYPAR 2026-04-20, KIRLFER 2026-04-20, KLBRENG-B 2026-04-20, KOTIC 2026-04-20, KOVAI 2026-04-20, KPL 2026-04-20, LAHOTIOV 2026-04-20, MADHAVIPL 2026-04-20, MAFATIND 2026-04-20, MAJESAUT 2026-04-20, MCCHRLS-B 2026-04-20, MENNPIS 2026-04-20, MERCANTILE 2026-04-20, METROGLOBL 2026-04-20, MMWL 2026-04-20, NATIONSTD 2026-04-20, NILE 2026-04-20, NIRLON 2026-04-20, NITTAGELA 2026-04-20, NOVARTIND 2026-04-20, PIONRINV 2026-04-20, PML 2026-04-20, PRADPME 2026-04-20, PRAVEG 2026-04-20, PREMCO 2026-04-20, QUINT 2026-04-20, RAJPALAYAM 2026-04-20, RRIL 2026-04-20, RSDFIN 2026-04-20, SCANSTL 2026-04-20, SEIL 2026-04-20, SHARDUL 2026-04-20, SHBAJRG 2026-04-20, SHINDL 2026-04-20, SHRIKRISH 2026-04-20, SICAGEN 2026-04-20, SIKA 2026-04-20, SURYALA 2026-04-20, TAALTECH 2026-04-20, TAMBOLIIN 2026-04-20, THACKER 2026-04-20, TIMEX 2026-04-20, TRANSPEK 2026-04-20, ULTRAMAR 2026-04-20, VELJAN 2026-04-20, WELSPLSOL 2026-04-20, WIMPLAST 2026-04-20, WPIL 2026-04-20, ZSARACOM 2026-04-20, SAPPL 2026-04-21, SONAL 2026-04-21, TECHNVISN 2026-04-21, THAKDEV 2026-04-21, ZFSTEERING 2026-04-21, NEAGI 2026-04-22, SAYAJIHOTL 2026-04-22, GRADIENTE 2026-05-08, FMCGADD 2026-05-22, ENEXT50 2026-05-25, SBISMLETF 2026-05-25, SBIVALETF 2026-05-25, PVTBKGROWW 2026-05-26, ESSEN-RE3 2026-05-29, MSCI360 2026-05-29, MERCURYEV 2026-06-02, VAML 2026-06-15, VEDPOWER 2026-06-15, VISL 2026-06-15, VOGL 2026-06-15, SMALLGROWW 2026-06-18, SMALLIETF 2026-06-24, VOEPL 2026-07-01, AGL 2026-07-03, GYFTR 2026-07-10, RIR 2026-07-16, BANK10BETF 2026-07-21, LIQUIDBETA 2026-07-21, MOMMIDCAP 2026-07-22, PVTBANK 2026-07-22, CPL 2026-07-23, CEMNTGROWW 2026-07-28, EMETAL 2026-07-28, HDFCNIMEG 2026-07-31, HYBRIDETF 2026-07-31, DSKULKARNI 2026-08-03, EBANK10 2026-08-05, ELMDIV 2026-08-05, INSUREIETF 2026-08-05, MOMETAL 2026-08-06, MOOILGAS 2026-08-06, MIDBANKADD 2026-08-07, LEAPIND 2026-08-14, SHUKRAPHAR 2026-08-14, ACGL 2026-08-17, ADVIKCA 2026-08-17, ALFREDHE 2026-08-17, ALUFLUOR 2026-08-17, AMAL 2026-08-17, AMARJOTHI 2026-08-17, ANDREWYU 2026-08-17, ANSALBU 2026-08-17, ARCL 2026-08-17, ARYAMAN 2026-08-17, ASIANTNE 2026-08-17, ASSAMENT 2026-08-17, AUSTENG 2026-08-17, AVANCE 2026-08-17, AXTEL 2026-08-17, AZADIND 2026-08-17, BENARAS 2026-08-17, BLUECLOUDS 2026-08-17, BPLPHARMA 2026-08-17, BRAHMINFRA 2026-08-17, BRIGHTBR 2026-08-17, CFEL 2026-08-17, CGVAK 2026-08-17, CHEMCRUX 2026-08-17, COMPEAU 2026-08-17, CRAVATEX 2026-08-17, CRSL 2026-08-17, DEEP 2026-08-17, DHABRIYA 2026-08-17, DHATRE 2026-08-17, EASTWEST 2026-08-17, EBIX 2026-08-17, ECORECO 2026-08-17, EKI 2026-08-17, EMPIND 2026-08-17, ENKEIWHEL 2026-08-17, FREDUN 2026-08-17, GKB 2026-08-17, HAMPTON 2026-08-17, HAZOOR 2026-08-17, HBPOR 2026-08-17, HINDADH 2026-08-17, HINDALUMI 2026-08-17, HRYNSHP 2026-08-17, INDOKEM 2026-08-17, IPRINGLTD 2026-08-17, ISTLTD 2026-08-17, ITL 2026-08-17, JENBURPH 2026-08-17, JYOTIRES 2026-08-17, KAMANWALA 2026-08-17, KANCOTEA 2026-08-17, KJMCFIN 2026-08-17, KMCSHIL 2026-08-17, KSE 2026-08-17, LADDERUP 2026-08-17, LANCER 2026-08-17, LEENEE 2026-08-17, LKPSEC 2026-08-17, LOTUSCHO 2026-08-17, MAKERSL 2026-08-17, MANBRO 2026-08-17, MEDICAPQ 2026-08-17, MIIL 2026-08-17, MINALIND 2026-08-17, MKEXIM 2026-08-17, MLKFOOD 2026-08-17, MOHITE 2026-08-17, MSL 2026-08-17, MUKESHB 2026-08-17, NTCIND 2026-08-17, ODYCORP 2026-08-17, ONEGLOBAL 2026-08-17, ONIXSOLAR 2026-08-17, OPTIFIN 2026-08-17, ORIRAIL 2026-08-17, PACIFICI 2026-08-17, PANCHMAHQ 2026-08-17, PANORAMA 2026-08-17, PARNAXLAB 2026-08-17, PBMPOLY 2026-08-17, PERMAGN 2026-08-17, PHOENXINTL 2026-08-17, POEL 2026-08-17, POLYSPIN 2026-08-17, PRISMX 2026-08-17, RRECL 2026-08-17, RTSPOWR 2026-08-17, SAB 2026-08-17, SAICAPI 2026-08-17, SAYAJIIND 2026-08-17, SEKURITIND 2026-08-17, SGLRES 2026-08-17, SGRL 2026-08-17, SHERVANI 2026-08-17, SHILGRAVQ 2026-08-17, SHIVAAGRO 2026-08-17, SHIVACEM 2026-08-17, SHRADDHA 2026-08-17, SHRJAGP 2026-08-17, SIEL 2026-08-17, SIMPLXREA 2026-08-17, SPELS 2026-08-17, SUMEDHA 2026-08-17, SUNLOC 2026-08-17, SUNRAKSHAK 2026-08-17, SUNSHIEL 2026-08-17, SUPTANERY 2026-08-17, SVGLOBAL 2026-08-17, SWARNSAR 2026-08-17, SWISSMLTRY 2026-08-17, TANAA 2026-08-17, TERAI 2026-08-17, TGVSL 2026-08-17, TOYAMSL 2026-08-17, TRANSCOR 2026-08-17, TRITONV 2026-08-17, TUTIALKA 2026-08-17, UDAYJEW 2026-08-17, VADILENT 2026-08-17, VASUPRADA 2026-08-17, VEDAVAAG 2026-08-17, VGCL 2026-08-17, VIJSOLX 2026-08-17, VIRAT 2026-08-17, VIRTUALG 2026-08-17, VISHAL 2026-08-17, VIVOBIOT 2026-08-17, VOITHPAPR 2026-08-17, VTMLTD 2026-08-17, WARDINMOBI 2026-08-17, WATERBASE 2026-08-17, ADDIND 2026-08-18, LAKSHMIMIL 2026-08-18, MPDL 2026-08-18, MYSORPETRO 2026-08-18, NICCOPAR 2026-08-18, SRIKPRIND 2026-08-18, STLSTRINF 2026-08-18, UPHOT 2026-08-18, WHBRADY 2026-08-18, YOGI 2026-08-18, SAMBANDAM 2026-08-19, APOORVA 2026-08-20, GSEC10ADD 2026-08-20, LARGEMID50 2026-08-20, NIFTYJBLK 2026-08-20, IVZBANKNF 2026-08-21, IVZSENSEX 2026-08-21, SILVER001 2026-08-25, NIF500BETA 2026-08-28, ENERGYAXIS 2026-09-02, MOMSBELIEF 2026-09-08, SECLEDBETA 2026-09-18, GSPLTRANS 2026-09-30, INSURADD 2026-10-07, AGOL 2026-10-12, BELDING 2026-10-12, TRIVENIPT 2026-10-12, NXT100CASE 2026-10-14, FARBEES 2026-10-16, HFTSEINDIA 2026-10-16, IIRM 2026-10-22, BIRLATOTAL 2026-10-27, KHAZANCHI 2026-10-27, SUDARSHAN 2026-10-27, PHARMAIETF 2026-10-28, BONDADA 2026-10-29, SBIDEFETF 2026-10-29, BANKCASE 2026-11-04, ENNATURE 2026-11-04, IGLSPIRITS 2026-11-04, MELSTAR 2026-11-04, BRIGHTOUTD 2026-11-06, POWERIETF 2026-11-11, VEEFIN 2026-11-11, IVZSILVER 2026-11-19.
- "Store only" listings (before 29 Sep 2025) are not confirmed as IPOs by the NSE list; a demerger or relisting could be among them. Each case carries its `identity`.
- Young stocks: the usual daily move uses fewer than 20 sessions for a listing under 21 sessions old, and the listing day is left out; base and high use adjusted closes from the listing close onward. Stocks under 252 sessions are not in the "any stock" universe (they are the cases, not the yardstick).
- The market line is an equal-weight average of liquid stocks, not the Nifty.
- Nothing is net of costs or slippage; a gap-day open fill can be worse than the printed open. Counts are small; each figure has its count beside it.
