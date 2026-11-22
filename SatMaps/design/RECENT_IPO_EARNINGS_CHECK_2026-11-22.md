# Recent IPO bases and earnings plays: what actually happened (22 Nov 2026)

Owner's question (22 Nov 2026): "run parallel check if recent IPO bases and earnings plays have yielded good returns, in last few weeks, or the Q3 + Nov period". Code `tools/research/recent_ipo_earnings_check.py`; every number below is read from `design/data/recent_ipo_earnings_check.json`. Prices: NSE daily files 2024-12-11 .. 2026-11-20 (481 sessions), adjusted for bonus and split days. This is a description of what happened, case by case; it is not advice to buy or sell, and nothing here is a tested rule.

**Assumption.** "Q3 + Nov" is read as 1 July to 20 November 2026 (calendar third quarter plus October and November to date) and "last few weeks" as 1 October to 20 November 2026 (inside the first). January to June 2026 is shown beside them for comparison. A case belongs to the window of its signal day (the breakout day, or the results reaction day).

**THE RESULTS FEED ENDS 2026-11-07 (last filing 2026-11-07 20:25).** Results filed after it, i.e. most of the second half of the October-November season, are not in Part B. The feed is refreshed only by the local nightly.

**Every November entry has fewer than 20 sessions after it** (the store ends 20 Nov). Those cases show what exists and say "not yet"; runner and fell-first flags for them are "so far".

## The plain answer

### Part A: IPO bases (breakout from a base, entry at the next open)

- Last few weeks: 1 Oct - 20 Nov 2026: **22 cases**; after 5 sessions (20 with data) middle +1.03%, average -0.14% against any stock -0.73% (average excess +0.59%, 11 of 20 beat it); after 10 sessions (13 with data) middle -7.48%, average -5.96% against any stock -2.48% (average excess -3.47%, 4 of 13 beat it); after 20 sessions (9 with data) middle -12.67%, average -12.28% against any stock -2.34% (average excess -9.94%, 0 of 9 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **1** (any stock would give 11.8 in 100); fell first (1 usual daily move down before 1 up) **11** (any stock 50.8 in 100); in plain percent: +15% at some close 1, -5% before +5% 10; 9 of 22 have all 20 sessions.

- Q3 + Nov: 1 Jul - 20 Nov 2026: **57 cases**; after 5 sessions (54 with data) middle +0.20%, average -0.11% against any stock -0.67% (average excess +0.56%, 26 of 54 beat it); after 10 sessions (47 with data) middle +0.17%, average +0.94% against any stock -1.13% (average excess +2.07%, 23 of 47 beat it); after 20 sessions (43 with data) middle -3.13%, average -1.60% against any stock -1.97% (average excess +0.37%, 18 of 43 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **14** (any stock would give 16.3 in 100); fell first (1 usual daily move down before 1 up) **24** (any stock 56.4 in 100); in plain percent: +15% at some close 17, -5% before +5% 26; 43 of 57 have all 20 sessions.

- Jan-Jun 2026 (comparison): **68 cases**; after 5 sessions (68 with data) middle +0.86%, average +1.67% against any stock +0.93% (average excess +0.74%, 33 of 68 beat it); after 10 sessions (68 with data) middle +2.12%, average +3.69% against any stock +1.08% (average excess +2.61%, 39 of 68 beat it); after 20 sessions (68 with data) middle +3.01%, average +5.27% against any stock +2.32% (average excess +2.95%, 38 of 68 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **22** (any stock would give 28.3 in 100); fell first (1 usual daily move down before 1 up) **30** (any stock 45.6 in 100); in plain percent: +15% at some close 22, -5% before +5% 28; 68 of 68 have all 20 sessions.

Simpler readings of the same listings (entry at the next open):

- first close above the listing day's high, Last few weeks: 1 Oct - 20 Nov 2026: **18 cases**; after 5 sessions (17 with data) middle -0.01%, average -0.43% against any stock +0.19% (average excess -0.62%, 8 of 17 beat it); after 10 sessions (13 with data) middle +6.64%, average +1.78% against any stock +0.51% (average excess +1.27%, 8 of 13 beat it); after 20 sessions (7 with data) middle -7.58%, average -10.66% against any stock -2.99% (average excess -7.67%, 2 of 7 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **0** (any stock would give 21.6 in 100); fell first (1 usual daily move down before 1 up) **4** (any stock 46.5 in 100); in plain percent: +15% at some close 8, -5% before +5% 7; 7 of 18 have all 20 sessions.

- first close above the listing day's high, Q3 + Nov: 1 Jul - 20 Nov 2026: **53 cases**; after 5 sessions (52 with data) middle +2.99%, average +4.12% against any stock -0.30% (average excess +4.42%, 32 of 52 beat it); after 10 sessions (48 with data) middle +6.40%, average +5.28% against any stock -0.71% (average excess +5.99%, 30 of 48 beat it); after 20 sessions (42 with data) middle +1.28%, average +4.11% against any stock -2.87% (average excess +6.98%, 26 of 42 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **7** (any stock would give 18.7 in 100); fell first (1 usual daily move down before 1 up) **14** (any stock 55.7 in 100); in plain percent: +15% at some close 29, -5% before +5% 18; 42 of 53 have all 20 sessions.

- first close above the listing day's high, Jan-Jun 2026 (comparison): **29 cases**; after 5 sessions (29 with data) middle -0.60%, average +0.26% against any stock +0.46% (average excess -0.20%, 13 of 29 beat it); after 10 sessions (29 with data) middle +2.72%, average +5.06% against any stock +0.91% (average excess +4.15%, 17 of 29 beat it); after 20 sessions (29 with data) middle +9.90%, average +11.19% against any stock +2.85% (average excess +8.33%, 21 of 29 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **14** (any stock would give 30.8 in 100); fell first (1 usual daily move down before 1 up) **11** (any stock 51.1 in 100); in plain percent: +15% at some close 13, -5% before +5% 12; 29 of 29 have all 20 sessions.

- a new closing high 20+ sessions after listing, Last few weeks: 1 Oct - 20 Nov 2026: **29 cases**; after 5 sessions (25 with data) middle +1.61%, average +0.96% against any stock -1.33% (average excess +2.29%, 15 of 25 beat it); after 10 sessions (20 with data) middle -3.97%, average -4.61% against any stock -3.48% (average excess -1.13%, 9 of 20 beat it); after 20 sessions (16 with data) middle -11.00%, average -9.05% against any stock -2.09% (average excess -6.96%, 2 of 16 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **2** (any stock would give 12.4 in 100); fell first (1 usual daily move down before 1 up) **12** (any stock 55.1 in 100); in plain percent: +15% at some close 3, -5% before +5% 11; 16 of 29 have all 20 sessions.

- a new closing high 20+ sessions after listing, Q3 + Nov: 1 Jul - 20 Nov 2026: **97 cases**; after 5 sessions (92 with data) middle +0.05%, average +0.28% against any stock -0.71% (average excess +0.99%, 44 of 92 beat it); after 10 sessions (87 with data) middle +0.71%, average +0.97% against any stock -1.20% (average excess +2.17%, 47 of 87 beat it); after 20 sessions (83 with data) middle -3.05%, average -1.50% against any stock -1.62% (average excess +0.12%, 36 of 83 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **18** (any stock would give 17.1 in 100); fell first (1 usual daily move down before 1 up) **42** (any stock 57.7 in 100); in plain percent: +15% at some close 19, -5% before +5% 46; 83 of 97 have all 20 sessions.

- a new closing high 20+ sessions after listing, Jan-Jun 2026 (comparison): **124 cases**; after 5 sessions (124 with data) middle +0.54%, average +1.04% against any stock +0.60% (average excess +0.44%, 64 of 124 beat it); after 10 sessions (124 with data) middle +1.81%, average +3.10% against any stock +1.00% (average excess +2.10%, 71 of 124 beat it); after 20 sessions (124 with data) middle +3.25%, average +5.52% against any stock +2.04% (average excess +3.48%, 72 of 124 beat it); runners (3+ usual daily moves up at some close within 20 sessions) **39** (any stock would give 28.0 in 100); fell first (1 usual daily move down before 1 up) **57** (any stock 48.1 in 100); in plain percent: +15% at some close 37, -5% before +5% 55; 124 of 124 have all 20 sessions.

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

**Q3 + Nov: 1 Jul - 20 Nov 2026: 57 breakouts, entry at the next open, best first (20-session result, or the latest there is)**

| Stock | listed | breakout | age | base depth / length | Rs cr a day | market | next gap | id | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| INDOMIM (INDO-MIM Limited) | 2026-07-30 | 2026-09-04 | 26 | 11.3% / 12 | 170.94 | mixed 53.9 | +0.25% | ipo | +4.55% | +19.26% | +38.64% | +41.27% | +38.64% / -2.85% | 8.22 | R / - |
| STLNETWORK | 2025-09-04 | 2026-09-09 | 250 | 51.7% / 236 | 3.29 | mixed 51.5 | +4.70% | store only | +17.69% | +49.63% | +33.34% | +38.18% | +57.11% / +0.29% | 7.08 | R / - |
| MVELECTRO (MV Electrosystems Limited) | 2026-08-06 | 2026-08-27 | 15 | 10.2% / 15 | 61.96 | mixed 55.1 | +0.48% | ipo | +12.42% | +28.55% | +25.22% | +25.99% | +41.18% / +5.56% | 3.39 | R / - |
| RSL (Rajputana Stainless Limited) | 2026-03-19 | 2026-07-30 | 88 | 11.9% / 56 | 2.37 | mixed 57.6 | +0.68% | ipo | +6.90% | +16.64% | +20.63% | +18.29% | +20.63% / -1.36% | 5.88 | R / - |
| GSPCROP (GSP Crop Science Limited) | 2026-03-24 | 2026-07-16 | 75 | 15.9% / 21 | 11.22 | helping 66.3 | +0.91% | ipo | +9.79% | +17.87% | +18.93% | +17.99% | +20.10% / -1.53% | 3.35 | R / - |
| GCSL | 2025-09-04 | 2026-08-26 | 240 | 12.3% / 22 | 31.74 | mixed 55.6 | +0.39% | store only | +5.88% | +11.44% | +17.26% | +18.71% | +19.00% / +0.08% | 3.02 | R / - |
| CORDELIA (Waterways Leisure Tourism Li) | 2026-07-01 | 2026-08-21 | 37 | 13.7% / 22 | 11.17 | mixed 57.5 | -0.05% | ipo | +7.42% | +6.24% | +16.23% | +17.31% | +17.75% / +4.17% | 4.1 | R / - |
| LENSKART (Lenskart Solutions Limited) | 2025-11-10 | 2026-07-22 | 171 | 14.6% / 68 | 269.95 | helping 60.6 | +0.12% | ipo | -0.06% | +2.26% | +14.21% | +12.21% | +14.21% / -0.96% | 4.37 | R / - |
| GKSL (Gujarat Kidney and Super Spe) | 2025-12-30 | 2026-08-17 | 154 | 13.3% / 62 | 2.68 | mixed 58.6 | +0.42% | ipo | +0.36% | +4.04% | +14.21% | +16.77% | +16.01% / +0.22% | 4.07 | R / - |
| SONA (Sonaselection India Limited) | 2026-09-24 | 2026-11-11 | 32 | 13.9% / 32 | 2.02 | mixed 51.1 | -0.59% | ipo | +13.29% | n/a | not yet | +15.09% | +16.02% / +3.55% | n/a | - / - (so far, 7 s) |
| MOLBIO (Molbio Diagnostics Limited) | 2026-08-17 | 2026-09-09 | 17 | 15.0% / 10 | 187.92 | mixed 51.5 | +1.04% | ipo | +1.13% | -1.95% | +13.19% | +18.03% | +21.53% / -4.11% | 1.65 | - / - |
| KSHINTL (KSH International Limited) | 2025-12-23 | 2026-07-16 | 136 | 11.6% / 18 | 21.07 | helping 66.3 | +0.62% | ipo | -4.53% | -8.58% | +10.18% | +9.24% | +10.18% / -9.19% | 2.02 | - / F |
| UTLSOLAR (Fujiyama Power Systems Limit) | 2025-11-20 | 2026-07-09 | 154 | 13.6% / 24 | 6.58 | helping 61.0 | +2.61% | ipo | -2.43% | +0.52% | +7.13% | +5.38% | +7.25% / -2.57% | 1.54 | - / - |
| RAMBHAJO (Advit Jewels Limited) | 2026-07-01 | 2026-08-26 | 40 | 18.8% / 28 | 3.17 | mixed 55.6 | +1.57% | ipo | -5.21% | +7.04% | +6.18% | +7.63% | +17.07% / -8.71% | 0.93 | - / F |
| BLUESTONE | 2025-08-19 | 2026-07-22 | 226 | 45.3% / 191 | 24.44 | helping 60.6 | -0.77% | store only | +0.03% | +11.16% | +5.99% | +3.99% | +16.16% / -2.99% | 0.97 | - / - |
| STEAMHOUSE (Steamhouse India Limited) | 2026-09-17 | 2026-11-12 | 38 | 13.7% / 10 | 29.94 | mixed 55.3 | +0.98% | ipo | +5.79% | n/a | not yet | +7.31% | +5.79% / -2.37% | n/a | - / - (so far, 6 s) |
| AONESTEELS (A-One Steels India Limited) | 2026-10-01 | 2026-11-11 | 27 | 15.5% / 24 | 7.64 | mixed 51.1 | +1.96% | ipo | +5.22% | n/a | not yet | +7.02% | +7.26% / -2.61% | n/a | - / - (so far, 7 s) |
| LENSKART (Lenskart Solutions Limited) | 2025-11-10 | 2026-11-05 | 244 | 11.4% / 32 | 222.91 | mixed 42.1 | -0.34% | ipo | +1.61% | +3.60% | not yet | +2.29% | +3.97% / +0.41% | n/a | - / - (so far, 11 s) |
| OMNI (Omnitech Engineering Limited) | 2026-03-05 | 2026-07-16 | 88 | 13.3% / 11 | 15.19 | helping 66.3 | -0.14% | ipo | +3.82% | +2.75% | +2.90% | +1.96% | +28.54% / -3.00% | 0.49 | R / - |
| GROWW (Billionbrains Garage Venture) | 2025-11-12 | 2026-11-05 | 242 | 18.7% / 127 | 362.04 | mixed 42.1 | -3.97% | ipo | +3.10% | +2.74% | not yet | +1.43% | +5.83% / +0.04% | n/a | - / - (so far, 11 s) |
| AUGMONT (Augmont Enterprises Limited) | 2026-08-31 | 2026-09-28 | 19 | 14.9% / 17 | 90.06 | hurting 36.4 | +5.84% | ipo | +13.72% | +27.21% | +2.59% | +8.98% | +33.90% / +2.59% | 0.44 | R / - |
| MEESHO (Meesho Limited) | 2025-12-10 | 2026-11-11 | 226 | 10.7% / 20 | 233.92 | mixed 51.1 | +0.34% | ipo | +1.83% | n/a | not yet | +3.63% | +4.39% / +0.88% | n/a | - / - (so far, 7 s) |
| CPPLUS | 2025-08-05 | 2026-08-11 | 249 | 14.2% / 18 | 59.95 | helping 63.1 | +0.30% | store only | -12.44% | -11.10% | +0.31% | -0.19% | +2.15% / -13.45% | 0.07 | - / F |
| CORONA (Corona Remedies Limited) | 2025-12-15 | 2026-11-03 | 217 | 10.8% / 34 | 4.78 | hurting 26.5 | +0.00% | ipo | +11.78% | +0.17% | not yet | -4.08% | +11.78% / -1.54% | n/a | R / - (so far, 13 s) |
| SGFIN | 2025-08-05 | 2026-07-21 | 234 | 10.8% / 11 | 23.0 | helping 65.6 | +0.15% | store only | -0.73% | +4.04% | -1.48% | -2.52% | +4.62% / -3.99% | -0.24 | - / - |
| ARMEE (ArMee Infotech Limited) | 2026-09-30 | 2026-11-11 | 28 | 20.6% / 28 | 13.33 | mixed 51.1 | -0.00% | ipo | -1.73% | n/a | not yet | +0.07% | +3.06% / -3.65% | n/a | - / - (so far, 7 s) |
| PNGSREVA (PNGS Reva Diamond Jewellery ) | 2026-03-04 | 2026-08-04 | 102 | 20.4% / 61 | 3.95 | helping 64.6 | +2.20% | ipo | +7.32% | +9.96% | -2.10% | -2.10% | +18.87% / -4.39% | -0.33 | - / - |
| GAUDIUMIVF (Gaudium IVF and Women Health) | 2026-02-27 | 2026-07-13 | 88 | 22.3% / 52 | 1.05 | helping 68.6 | +1.45% | ipo | +12.22% | +12.87% | -2.69% | -3.80% | +19.91% / -2.69% | -1.13 | R / - |
| SHADOWFAX (Shadowfax Technologies Limit) | 2026-01-28 | 2026-07-31 | 124 | 13.3% / 22 | 62.88 | mixed 58.8 | +4.20% | ipo | -4.68% | -0.70% | -3.05% | -4.98% | +4.64% / -5.73% | -0.44 | - / - |
| KISSHT (Onemi Technology Solutions L) | 2026-05-08 | 2026-09-17 | 91 | 15.4% / 39 | 50.95 | hurting 38.7 | -0.54% | ipo | -5.78% | +3.67% | -3.13% | -1.40% | +7.01% / -5.78% | -0.63 | - / F |
| PNGSREVA (PNGS Reva Diamond Jewellery ) | 2026-03-04 | 2026-10-07 | 146 | 21.2% / 38 | 6.26 | hurting 38.5 | +1.97% | ipo | +4.48% | +2.06% | -4.38% | -2.08% | +9.10% / -13.72% | -0.8 | - / - |
| DEEPA (Deepa Jewellers Limited) | 2026-09-08 | 2026-09-25 | 12 | 15.9% / 11 | 64.42 | mixed 45.7 | -0.10% | ipo | -8.44% | +19.23% | -4.39% | +3.53% | +26.61% / -11.28% | -0.65 | R / F |
| HDFIRE (HD Fire Protect Limited) | 2026-10-21 | 2026-11-13 | 17 | 15.1% / 17 | 29.09 | mixed 53.2 | +0.00% | ipo | -6.63% | n/a | not yet | -4.86% | -3.16% / -8.28% | n/a | - / F (so far, 5 s) |
| SEDEMAC (Sedemac Mechatronics Limited) | 2026-03-11 | 2026-09-24 | 133 | 13.7% / 24 | 29.04 | mixed 43.2 | +1.25% | ipo | +2.32% | -3.73% | -7.46% | +1.81% | +5.75% / -9.53% | -1.6 | - / - |
| TECHNOCRAF (Technocraft Ventures Limited) | 2026-08-14 | 2026-11-03 | 54 | 11.3% / 12 | 61.08 | hurting 26.5 | +2.20% | ipo | -3.37% | -7.52% | not yet | -11.77% | +4.29% / -8.49% | n/a | - / F (so far, 13 s) |
| RENTOMOJO (Rentomojo Limited) | 2026-09-17 | 2026-11-12 | 38 | 14.9% / 25 | 47.09 | mixed 55.3 | -0.31% | ipo | -7.69% | n/a | not yet | -6.17% | -1.01% / -10.11% | n/a | - / F (so far, 6 s) |
| STYL (Seshaasai Technologies Limit) | 2025-09-30 | 2026-08-13 | 213 | 48.8% / 212 | 8.84 | helping 60.2 | +0.38% | ipo | -4.18% | -4.51% | -7.87% | -8.12% | -2.52% / -9.39% | -1.46 | - / F |
| MEESHO (Meesho Limited) | 2025-12-10 | 2026-09-22 | 192 | 39.8% / 186 | 359.62 | mixed 47.2 | +1.17% | ipo | -8.14% | -2.67% | -9.77% | -1.54% | -0.96% / -10.77% | -2.38 | - / F |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-07-21 | 103 | 11.1% / 13 | 13.57 | helping 65.6 | +1.36% | ipo | -15.01% | -12.48% | -10.38% | -11.42% | -6.74% / -15.96% | -1.89 | - / F |
| TURTLEMINT (Turtlemint Fintech Solutions) | 2026-06-29 | 2026-08-17 | 35 | 22.5% / 20 | 8.86 | mixed 58.6 | -2.00% | ipo | +0.50% | -2.06% | -10.95% | -8.39% | +4.41% / -10.95% | -1.51 | - / F |
| BLEL (Behari Lal Engineering Limit) | 2026-08-19 | 2026-10-06 | 32 | 15.0% / 31 | 28.96 | hurting 38.5 | +0.00% | ipo | -2.85% | -12.28% | -11.00% | -7.37% | +1.85% / -15.45% | -2.0 | - / F |
| TEMPSENS (Tempsens Instruments (India)) | 2026-08-28 | 2026-10-12 | 29 | 16.1% / 21 | 92.77 | hurting 31.6 | +0.92% | ipo | -10.44% | -17.05% | -11.01% | -10.33% | +0.64% / -18.60% | -1.72 | - / F |
| MOLBIO (Molbio Diagnostics Limited) | 2026-08-17 | 2026-10-01 | 32 | 19.3% / 14 | 209.95 | hurting 32.7 | -0.75% | ipo | -4.21% | +4.83% | -12.50% | -7.38% | +4.83% / -17.49% | -1.34 | - / F |
| ADVANCE (Advance Agrolife Limited) | 2025-10-08 | 2026-10-13 | 249 | 40.4% / 238 | 2.79 | hurting 33.3 | +0.02% | ipo | +7.83% | -6.92% | -12.67% | -12.80% | +10.02% / -16.80% | -2.04 | - / - |
| CMLL (Caliber Mining and Logistics) | 2026-07-24 | 2026-10-13 | 55 | 21.5% / 45 | 17.04 | hurting 33.3 | -2.40% | ipo | -12.89% | -14.90% | -13.39% | -13.52% | -2.82% / -16.09% | -2.56 | - / F |
| HTEL (Hy-Tech Engineers Limited) | 2026-09-01 | 2026-10-07 | 24 | 23.3% / 16 | 13.47 | hurting 38.5 | +3.02% | ipo | +2.57% | -15.12% | -14.12% | -11.82% | +7.36% / -17.36% | -1.9 | - / F |
| LCL (Lohia Corp Limited) | 2026-07-30 | 2026-10-06 | 46 | 12.4% / 27 | 20.83 | hurting 38.5 | +0.41% | ipo | +0.44% | -9.55% | -14.27% | -10.64% | +0.71% / -18.60% | -2.79 | - / F |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-08-18 | 168 | 14.1% / 28 | 54.18 | mixed 58.3 | +0.83% | ipo | -2.60% | -5.55% | -15.77% | -12.83% | +0.17% / -15.77% | -3.65 | - / F |
| MVELECTRO (MV Electrosystems Limited) | 2026-08-06 | 2026-10-06 | 41 | 15.3% / 17 | 165.91 | hurting 38.5 | +0.35% | ipo | -10.94% | -7.48% | -17.16% | -13.53% | +4.41% / -22.20% | -2.01 | - / F |
| NEPHROPLUS (Nephrocare Health Services L) | 2025-12-17 | 2026-09-11 | 181 | 16.6% / 65 | 13.67 | mixed 47.5 | +0.61% | ipo | -2.39% | -12.47% | -19.36% | -16.02% | -2.39% / -19.95% | -5.28 | - / F |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-09-29 | 197 | 15.9% / 28 | 55.16 | hurting 36.2 | +1.11% | ipo | +4.92% | -3.93% | -20.61% | -14.88% | +4.92% / -22.83% | -4.64 | - / - |
| CSM (CSM Technologies Limited) | 2026-07-02 | 2026-09-18 | 55 | 22.3% / 55 | 1.2 | mixed 47.1 | +1.98% | ipo | -8.64% | -16.38% | -21.44% | -17.05% | -3.43% / -22.36% | -3.41 | - / F |
| SKYWAYS (Skyways Air Services Limited) | 2026-09-01 | 2026-09-22 | 14 | 15.3% / 12 | 107.55 | mixed 47.2 | +1.29% | ipo | -12.64% | -13.09% | -24.23% | -16.00% | -0.76% / -24.23% | -3.23 | - / F |
| RHETAN | 2025-09-26 | 2026-08-04 | 208 | 16.3% / 37 | 21.71 | helping 64.6 | +1.64% | store only | -16.33% | -33.61% | -40.77% | -40.77% | +4.58% / -40.80% | -9.1 | - / - |
| AMIRCHAND (Amir Chand Jagdish Kumar (Ex) | 2026-04-02 | 2026-07-17 | 71 | 34.7% / 71 | 15.11 | helping 64.3 | n/a | ipo | n/a | n/a | not yet | n/a | n/a / n/a | n/a | - / - (so far, 0 s) |
| SUNSHINE (Sunshine Pictures Limited) | 2026-08-25 | 2026-11-20 | 60 | 34.5% / 48 | 12.92 | mixed 48.3 | n/a | ipo | n/a | n/a | not yet | n/a | n/a / n/a | n/a | - / - (so far, 0 s) |
| SKYWAYS (Skyways Air Services Limited) | 2026-09-01 | 2026-11-16 | 51 | 29.4% / 35 | 7.79 | mixed 48.5 | -2.21% | ipo | n/a | n/a | not yet | n/a | +1.37% / -9.23% | n/a | - / F (so far, 4 s) |

**Jan-Jun 2026 (comparison): 68 breakouts, entry at the next open, best first (20-session result, or the latest there is)**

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
| GKSL (Gujarat Kidney and Super Spe) | 2025-12-30 | 2026-04-27 | 77 | 11.2% / 47 | 3.48 | helping 79.0 | -0.40% | ipo | +5.83% | +23.71% | +22.53% | +20.84% | +24.66% / -0.26% | 7.06 | R / - |
| SGMART | 2025-09-12 | 2026-02-04 | 97 | 17.3% / 21 | 5.89 | mixed 54.8 | +0.76% | store only | +15.31% | +15.98% | +22.50% | +27.71% | +25.70% / -2.45% | 4.5 | R / - |
| GAUDIUMIVF (Gaudium IVF and Women Health) | 2026-02-27 | 2026-04-10 | 26 | 25.4% / 14 | 5.66 | mixed 57.4 | -2.02% | ipo | +2.93% | +37.51% | +18.82% | +11.33% | +37.51% / +2.93% | 2.13 | R / - |
| AMAGI (Amagi Media Labs Limited) | 2026-01-21 | 2026-06-17 | 97 | 10.7% / 29 | 5.15 | helping 68.6 | +1.21% | ipo | +5.63% | +6.87% | +18.65% | +16.86% | +18.65% / -3.14% | 3.07 | R / - |
| AMANTA | 2025-09-09 | 2026-06-11 | 184 | 35.8% / 183 | 1.39 | mixed 47.6 | +2.24% | store only | -1.97% | +5.75% | +17.91% | +11.20% | +22.72% / -1.97% | 2.5 | R / - |
| EBGNG | 2025-07-30 | 2026-06-18 | 216 | 13.4% / 32 | 17.31 | helping 70.4 | +2.98% | store only | +20.39% | +36.43% | +15.54% | +14.45% | +43.60% / +6.81% | 2.88 | R / - |
| EMMVEE (Emmvee Photovoltaic Power Li) | 2025-11-18 | 2026-05-26 | 126 | 13.2% / 18 | 95.92 | helping 79.5 | +0.19% | ipo | +10.71% | +11.62% | +14.31% | +10.97% | +16.06% / +2.67% | 2.87 | R / - |
| ATHERENERG | 2025-05-06 | 2026-03-20 | 219 | 21.5% / 102 | 105.95 | hurting 22.7 | +1.08% | store only | -4.44% | -2.32% | +13.87% | -0.42% | +15.06% / -5.06% | 3.15 | R / F |
| GAUDIUMIVF (Gaudium IVF and Women Health) | 2026-02-27 | 2026-03-17 | 11 | 11.0% / 10 | 3.69 | hurting 23.1 | +0.29% | ipo | -8.39% | -10.25% | +12.54% | +1.25% | +22.13% / -17.10% | 1.97 | R / - |
| GROWW (Billionbrains Garage Venture) | 2025-11-12 | 2026-04-08 | 98 | 16.9% / 35 | 289.54 | mixed 45.7 | +0.55% | ipo | +11.53% | +19.63% | +12.41% | +0.07% | +21.74% / +2.56% | 3.01 | R / - |
| UTLSOLAR (Fujiyama Power Systems Limit) | 2025-11-20 | 2026-04-15 | 96 | 23.7% / 65 | 4.77 | helping 68.4 | +2.31% | ipo | +6.03% | +22.51% | +11.47% | +8.68% | +24.87% / +4.56% | 2.44 | R / - |
| OMNI (Omnitech Engineering Limited) | 2026-03-05 | 2026-06-30 | 76 | 10.8% / 17 | 16.72 | helping 63.4 | +1.43% | ipo | -7.42% | +1.24% | +9.51% | +9.60% | +13.91% / -9.21% | 1.63 | - / F |
| ARFIN | 2025-07-22 | 2026-04-08 | 174 | 14.5% / 52 | 8.07 | mixed 45.7 | +2.01% | store only | +6.80% | +9.97% | +9.34% | -3.00% | +10.95% / -2.29% | 1.89 | - / - |
| EBGNG | 2025-07-30 | 2026-04-10 | 170 | 37.9% / 136 | 10.68 | mixed 57.4 | -3.32% | store only | +4.33% | -2.48% | +9.19% | +1.70% | +14.75% / -6.30% | 1.55 | - / - |
| NEPHROPLUS (Nephrocare Health Services L) | 2025-12-17 | 2026-05-15 | 98 | 17.4% / 50 | 4.96 | helping 75.6 | +1.56% | ipo | -7.11% | -2.66% | +9.08% | +4.38% | +14.88% / -10.48% | 2.08 | R / F |
| OMNI (Omnitech Engineering Limited) | 2026-03-05 | 2026-05-22 | 51 | 11.1% / 12 | 25.24 | helping 75.0 | +2.25% | ipo | +7.95% | +7.50% | +8.83% | +3.73% | +10.76% / -7.48% | 1.1 | - / - |
| SUDEEPPHRM (Sudeep Pharma Limited) | 2025-11-28 | 2026-06-01 | 121 | 31.5% / 121 | 5.57 | helping 66.1 | +0.19% | ipo | -6.66% | +5.20% | +8.51% | +3.03% | +11.29% / -6.67% | 1.8 | - / F |
| SHREEJISPG | 2025-08-26 | 2026-05-04 | 166 | 22.9% / 74 | 19.54 | helping 80.2 | +1.43% | store only | -2.28% | -0.17% | +7.81% | +7.20% | +8.43% / -4.58% | 1.82 | - / F |
| BELRISE | 2025-05-28 | 2026-04-09 | 214 | 11.5% / 21 | 100.06 | mixed 45.4 | +1.00% | store only | +4.82% | +4.17% | +6.79% | -3.33% | +11.60% / +0.08% | 1.64 | - / - |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-06-19 | 127 | 18.7% / 18 | 58.89 | helping 70.9 | +1.34% | ipo | +6.42% | +3.02% | +6.78% | +6.49% | +14.65% / +1.46% | 1.01 | - / - |
| BLUSPRING | 2025-06-11 | 2026-06-17 | 250 | 52.1% / 225 | 5.1 | helping 68.6 | +2.32% | store only | +1.72% | +7.11% | +5.33% | +3.54% | +10.47% / -5.61% | 0.65 | - / - |
| GCSL | 2025-09-04 | 2026-05-25 | 175 | 27.5% / 123 | 14.92 | helping 79.1 | +0.00% | store only | +3.19% | +3.03% | +5.07% | +1.53% | +9.13% / -0.02% | 0.9 | - / - |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-06-02 | 69 | 16.8% / 16 | 26.04 | helping 67.9 | +0.62% | ipo | -7.86% | +0.72% | +5.04% | +0.72% | +7.03% / -15.22% | 0.65 | - / F |
| FRACTAL (Fractal Analytics Limited) | 2026-02-16 | 2026-04-21 | 41 | 15.4% / 40 | 26.51 | helping 81.3 | +0.01% | ipo | +9.61% | +16.05% | +4.59% | +4.08% | +23.40% / +1.41% | 1.15 | R / - |
| KSHINTL (KSH International Limited) | 2025-12-23 | 2026-02-06 | 30 | 13.7% / 20 | 5.75 | mixed 52.1 | -4.72% | ipo | +0.26% | +1.29% | +4.07% | +11.60% | +5.51% / -1.68% | 0.93 | - / - |
| CPPLUS | 2025-08-05 | 2026-03-02 | 141 | 20.4% / 70 | 24.1 | hurting 38.4 | +0.00% | store only | -5.66% | -7.52% | +3.28% | +7.60% | +4.79% / -9.16% | 0.61 | - / F |
| AEQUS (Aequs Limited) | 2025-12-10 | 2026-05-21 | 107 | 13.0% / 17 | 47.87 | helping 74.2 | +0.68% | ipo | -11.40% | -13.53% | +2.74% | -2.19% | +2.74% / -18.86% | 0.33 | - / F |
| VIDYAWIRES (Vidya Wires Limited) | 2025-12-10 | 2026-02-25 | 52 | 15.6% / 46 | 3.64 | mixed 50.7 | +0.61% | ipo | +2.44% | +9.18% | +2.21% | +12.16% | +9.18% / -1.82% | 0.55 | - / - |
| CMPDI (Central Mine Planning & Desi) | 2026-03-30 | 2026-06-16 | 51 | 10.1% / 13 | 94.07 | helping 67.2 | +0.73% | ipo | -2.76% | +2.04% | +1.61% | -0.84% | +6.57% / -6.39% | 0.29 | - / F |
| WEWORK (WeWork India Management Limi) | 2025-10-10 | 2026-06-30 | 174 | 35.1% / 159 | 12.13 | helping 63.4 | +1.55% | ipo | +5.36% | +1.94% | +1.44% | +1.52% | +6.02% / -3.15% | 0.35 | - / - |
| BELRISE | 2025-05-28 | 2026-02-03 | 171 | 14.7% / 22 | 76.72 | mixed 49.8 | +0.19% | store only | +0.54% | +3.80% | +1.33% | +6.62% | +5.97% / -0.57% | 0.32 | - / - |
| ATLANTAELE (Atlanta Electricals Limited) | 2025-09-29 | 2026-05-14 | 151 | 15.2% / 10 | 32.7 | helping 76.2 | -0.20% | ipo | -9.85% | +8.34% | +1.30% | -0.22% | +18.21% / -13.03% | 0.21 | - / F |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-04-22 | 42 | 33.2% / 41 | 11.29 | helping 81.6 | -0.68% | ipo | +1.49% | +3.11% | +0.51% | +0.06% | +9.49% / -8.89% | 0.06 | - / - |
| RHETAN | 2025-09-26 | 2026-01-02 | 66 | 10.3% / 33 | 2.17 | mixed 51.3 | +1.10% | store only | -2.21% | +1.63% | -0.01% | +3.50% | +4.30% / -4.41% | -0.0 | - / F |
| AYE (Aye Finance Limited) | 2026-02-16 | 2026-06-16 | 79 | 14.7% / 10 | 19.18 | helping 67.2 | +0.43% | ipo | -3.31% | +3.84% | -1.12% | -3.57% | +9.53% / -3.31% | -0.15 | - / - |
| SGMART | 2025-09-12 | 2026-01-02 | 76 | 13.8% / 71 | 7.57 | mixed 51.3 | -0.04% | store only | -7.89% | -12.87% | -1.43% | +2.08% | -1.43% / -17.28% | -0.37 | - / F |
| AMAGI (Amagi Media Labs Limited) | 2026-01-21 | 2026-05-04 | 66 | 24.0% / 53 | 8.41 | helping 80.2 | +0.62% | ipo | -4.59% | -7.47% | -1.61% | -2.22% | +1.91% / -9.03% | -0.31 | - / F |
| EMMVEE (Emmvee Photovoltaic Power Li) | 2025-11-18 | 2026-04-15 | 98 | 28.7% / 87 | 50.64 | helping 68.4 | +2.80% | ipo | +0.30% | +10.21% | -1.86% | -4.66% | +10.21% / -2.72% | -0.3 | - / - |
| ICICIAMC (ICICI Prudential Asset Manag) | 2025-12-19 | 2026-04-09 | 72 | 14.6% / 28 | 127.8 | mixed 45.4 | +0.74% | ipo | +1.95% | +0.56% | -2.21% | -12.33% | +7.17% / -2.21% | -0.5 | - / - |
| SML100CASE | 2025-09-12 | 2026-05-04 | 154 | 16.3% / 149 | 1.99 | helping 80.2 | +2.44% | store only | +0.38% | -4.29% | -2.67% | -3.28% | +0.86% / -4.29% | -0.79 | - / F |
| TENNIND (Tenneco Clean Air India Limi) | 2025-11-19 | 2026-04-20 | 100 | 13.4% / 32 | 31.78 | helping 76.1 | +0.52% | ipo | -5.62% | +7.08% | -3.31% | -4.09% | +8.74% / -7.54% | -0.81 | - / F |
| ENRIN | 2025-06-19 | 2026-05-27 | 230 | 41.1% / 164 | 159.61 | helping 79.1 | +1.30% | store only | -2.99% | -10.55% | -3.38% | -5.62% | +1.50% / -10.55% | -0.77 | - / F |
| RUBICON (Rubicon Research Limited) | 2025-10-16 | 2026-02-04 | 74 | 17.1% / 54 | 10.47 | mixed 54.8 | +0.65% | ipo | +0.22% | +1.98% | -3.52% | +1.69% | +1.98% / -3.52% | -0.8 | - / - |
| CLEANMAX (Clean Max Enviro Energy Solu) | 2026-03-02 | 2026-06-19 | 72 | 20.1% / 25 | 27.29 | helping 70.9 | +2.17% | ipo | -7.11% | -9.84% | -4.54% | -4.83% | +6.71% / -10.37% | -0.75 | - / - |
| EBGNG | 2025-07-30 | 2026-05-04 | 184 | 13.2% / 10 | 13.16 | helping 80.2 | +2.21% | store only | -7.19% | -8.29% | -4.72% | -5.33% | -2.80% / -9.82% | -0.74 | - / F |
| BHARATCOAL (Bharat Coking Coal Limited) | 2026-01-19 | 2026-05-29 | 86 | 25.3% / 85 | 53.62 | helping 72.7 | +0.39% | ipo | +0.53% | -9.47% | -4.89% | -7.46% | +2.53% / -11.69% | -1.07 | - / F |
| UTLSOLAR (Fujiyama Power Systems Limit) | 2025-11-20 | 2026-05-27 | 125 | 15.0% / 20 | 11.43 | helping 79.1 | +4.99% | ipo | +7.34% | -7.31% | -5.76% | -7.99% | +7.34% / -7.31% | -1.04 | - / F |
| POWERICA (Powerica Limited) | 2026-04-02 | 2026-06-19 | 52 | 23.3% / 17 | 16.08 | helping 70.9 | +1.90% | ipo | +4.19% | -8.93% | -5.80% | -6.09% | +9.93% / -9.86% | -0.98 | - / - |
| LGEINDIA (LG Electronics India Limited) | 2025-10-14 | 2026-04-29 | 131 | 19.7% / 131 | 152.09 | helping 78.9 | -0.44% | ipo | -4.77% | -3.33% | -5.93% | -7.45% | -1.66% / -7.99% | -1.39 | - / F |
| ICICIAMC (ICICI Prudential Asset Manag) | 2025-12-19 | 2026-05-29 | 105 | 11.7% / 26 | 76.38 | helping 72.7 | -1.09% | ipo | -7.17% | -7.46% | -6.22% | -8.79% | -1.95% / -8.46% | -2.03 | - / F |
| RHETAN | 2025-09-26 | 2026-05-26 | 160 | 18.0% / 18 | 10.96 | helping 79.5 | -0.20% | store only | +1.71% | +3.11% | -8.13% | -11.47% | +5.15% / -9.16% | -1.58 | - / - |
| JAINREC (Jain Resource Recycling Limi) | 2025-10-01 | 2026-03-24 | 117 | 19.9% / 86 | 55.03 | hurting 19.3 | +0.53% | ipo | +1.19% | -6.81% | -8.33% | -23.28% | +1.46% / -10.53% | -1.81 | - / F |
| PARKHOSPS (Park Medi World Limited) | 2025-12-17 | 2026-06-30 | 128 | 13.1% / 14 | 17.54 | helping 63.4 | +1.90% | ipo | -6.44% | -6.05% | -8.97% | -8.88% | -3.16% / -11.25% | -2.05 | - / F |
| SHRINGARMS | 2025-09-17 | 2026-01-01 | 72 | 16.2% / 41 | 25.39 | mixed 45.4 | +0.21% | store only | -0.49% | +2.20% | -9.34% | -3.77% | +2.20% / -9.34% | -2.23 | - / F |
| GROWW (Billionbrains Garage Venture) | 2025-11-12 | 2026-02-12 | 63 | 24.3% / 59 | 655.31 | mixed 59.5 | +0.24% | ipo | -5.92% | -8.42% | -13.48% | -3.80% | -3.99% / -17.15% | -2.69 | - / F |
| PNGSREVA (PNGS Reva Diamond Jewellery ) | 2026-03-04 | 2026-04-28 | 35 | 19.4% / 35 | 8.35 | helping 77.3 | +2.09% | ipo | -0.24% | -14.26% | -13.68% | -15.37% | +3.60% / -17.22% | -2.08 | - / F |
| WAKEFIT (Wakefit Innovations Limited) | 2025-12-15 | 2026-02-10 | 38 | 13.1% / 37 | 3.16 | helping 65.3 | +1.40% | ipo | +4.64% | -6.74% | -15.42% | -7.11% | +6.10% / -15.48% | -3.93 | - / - |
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
| market state | helping | 14 | +2.26% / -0.68% | +0.31% / -1.40% (13) | 4 | 4 |
| market state | hurting | 14 | -7.20% / -1.31% | -12.59% / -8.06% (12) | 2 | 9 |
| market state | mixed | 29 | +3.17% / +6.23% | +1.56% / +7.26% (18) | 8 | 11 |
| market line 20 sessions | down 3%+ (too few) | 2 | -3.67% / -7.92% | not yet | 1 | 1 |
| market line 20 sessions | flat | 44 | -2.06% / +1.06% | -9.77% / -2.56% (33) | 7 | 20 |
| market line 20 sessions | up 3%+ | 11 | +6.64% / +7.60% | +8.65% / +10.02% (10) | 6 | 3 |
| next-day opening gap | 0 to 3% | 38 | -3.73% / -0.44% | -4.38% / -0.34% (31) | 9 | 16 |
| next-day opening gap | 3%+ (too few) | 4 | +13.26% / +17.10% | -0.23% / +7.59% (4) | 2 | 1 |
| next-day opening gap | gap down | 13 | +3.63% / +4.36% | -3.76% / -0.49% (8) | 3 | 7 |
| next-day opening gap | unknown (too few) | 2 | not yet | not yet | 0 | 0 |
| breakout-day close in range | bottom third (too few) | 4 | -11.10% / -14.08% | -20.23% / -20.48% (2) | 0 | 2 |
| breakout-day close in range | middle (too few) | 9 | -6.00% / -1.47% | -4.67% / -3.21% (8) | 1 | 5 |
| breakout-day close in range | top third | 44 | +1.29% / +4.20% | -3.13% / +2.50% (33) | 13 | 17 |
| volume against usual | 1.5-3x | 15 | -7.48% / -2.68% | -7.87% / -2.50% (11) | 1 | 9 |
| volume against usual | 3x+ | 32 | +1.11% / +4.00% | -4.38% / +1.20% (24) | 8 | 14 |
| volume against usual | under 1.5x | 10 | +2.50% / +1.86% | +5.01% / +1.80% (8) | 5 | 1 |
| money traded a day | Rs 1-5 cr | 10 | +7.04% / +9.00% | +2.04% / +5.64% (8) | 5 | 2 |
| money traded a day | Rs 25 cr+ | 26 | -1.32% / +2.68% | -4.39% / +2.11% (19) | 6 | 13 |
| money traded a day | Rs 5-25 cr | 21 | -3.29% / -2.67% | -6.12% / -4.34% (16) | 3 | 9 |
| close above the prior high | 3-8% | 18 | +0.52% / +4.10% | -3.13% / +1.61% (15) | 5 | 7 |
| close above the prior high | 8%+ (too few) | 2 | +8.50% / +8.75% | +2.04% / +2.76% (2) | 0 | 1 |
| close above the prior high | under 3% | 37 | -2.84% / +0.61% | -5.92% / -0.54% (26) | 9 | 16 |
| close above its 20-session average | 12%+ | 27 | +3.67% / +5.93% | -3.75% / +0.70% (20) | 6 | 11 |
| close above its 20-session average | 5-12% | 28 | -4.12% / -0.62% | -5.25% / -0.47% (22) | 7 | 12 |
| close above its 20-session average | under 5% (too few) | 2 | -2.63% / -6.13% | +14.21% / +12.21% (1) | 1 | 1 |
| sessions since listing | 10-40 | 19 | +4.83% / +5.87% | -4.39% / +4.73% (13) | 5 | 10 |
| sessions since listing | 121-250 | 23 | -0.26% / +0.38% | -3.05% / -0.55% (19) | 5 | 6 |
| sessions since listing | 41-120 | 15 | -2.37% / +1.05% | -3.13% / -3.20% (11) | 4 | 8 |
| base depth | 10-20% | 41 | +0.52% / +1.36% | -1.48% / +1.77% (31) | 12 | 17 |
| base depth | 20-35% | 11 | -2.06% / -0.38% | -10.95% / -8.39% (7) | 1 | 5 |
| base depth | 35%+ (too few) | 5 | -2.67% / +10.47% | -7.87% / +3.94% (5) | 1 | 2 |
| base length (sessions) | 10-20 | 19 | -2.00% / +2.73% | -1.48% / +2.52% (15) | 5 | 11 |
| base length (sessions) | 21-60 | 27 | +0.17% / -0.13% | -4.38% / -2.76% (19) | 6 | 10 |
| base length (sessions) | 61+ | 11 | +2.50% / +5.64% | -2.10% / +3.40% (9) | 3 | 3 |

**IPO base breakouts, all of 2026 (Jan - 20 Nov)** (entry at the next open; a bucket under 10 cases is too few to read)

| Situation | Bucket | Cases | 10 s middle / avg excess | 20 s middle / avg excess (n) | runners | fell first |
|---|---|---|---|---|---|---|
| market state | helping | 56 | +2.26% / +2.14% | +1.44% / +1.40% (55) | 16 | 23 |
| market state | hurting | 20 | -6.87% / -2.10% | -9.66% / -4.61% (18) | 6 | 14 |
| market state | mixed | 49 | +3.17% / +4.97% | +3.14% / +5.86% (38) | 14 | 17 |
| market line 20 sessions | down 3%+ (too few) | 7 | -2.32% / -5.08% | +13.87% / +1.24% (5) | 5 | 5 |
| market line 20 sessions | flat | 63 | +1.00% / +0.96% | -3.33% / -0.55% (52) | 11 | 30 |
| market line 20 sessions | up 3%+ | 55 | +3.07% / +4.79% | +3.75% / +4.43% (54) | 20 | 19 |
| next-day opening gap | 0 to 3% | 92 | +0.72% / +1.14% | +1.33% / +1.41% (85) | 26 | 40 |
| next-day opening gap | 3%+ (too few) | 5 | -0.70% / +12.91% | -3.05% / +4.47% (5) | 2 | 2 |
| next-day opening gap | gap down | 26 | +3.60% / +4.85% | +1.30% / +3.55% (21) | 8 | 12 |
| next-day opening gap | unknown (too few) | 2 | not yet | not yet | 0 | 0 |
| breakout-day close in range | bottom third (too few) | 8 | +3.60% / -0.95% | +0.81% / -1.63% (6) | 3 | 3 |
| breakout-day close in range | middle | 23 | +3.07% / +1.89% | +4.83% / +0.34% (22) | 8 | 11 |
| breakout-day close in range | top third | 94 | +1.78% / +2.79% | +0.51% / +2.64% (83) | 25 | 40 |
| volume against usual | 1.5-3x | 38 | +0.90% / +0.94% | -1.46% / -1.39% (34) | 8 | 20 |
| volume against usual | 3x+ | 66 | +2.02% / +2.92% | +3.93% / +3.02% (58) | 21 | 28 |
| volume against usual | under 1.5x | 21 | +2.26% / +3.26% | +2.59% / +4.67% (19) | 7 | 6 |
| money traded a day | Rs 1-5 cr | 21 | +4.89% / +7.29% | +9.08% / +7.11% (19) | 12 | 6 |
| money traded a day | Rs 25 cr+ | 50 | +0.64% / +1.02% | -3.05% / -1.01% (43) | 11 | 26 |
| money traded a day | Rs 5-25 cr | 54 | +1.94% / +1.68% | +2.90% / +2.55% (49) | 13 | 22 |
| close above the prior high | 3-8% | 39 | +0.90% / +0.67% | -1.74% / +0.26% (36) | 9 | 19 |
| close above the prior high | 8%+ (too few) | 6 | +7.08% / +9.03% | +5.75% / +11.42% (6) | 2 | 2 |
| close above the prior high | under 3% | 80 | +2.06% / +2.69% | +0.51% / +2.01% (69) | 25 | 33 |
| close above its 20-session average | 12%+ | 54 | +3.75% / +4.50% | +0.51% / +3.17% (47) | 17 | 22 |
| close above its 20-session average | 5-12% | 67 | -0.70% / +0.47% | +1.30% / +0.61% (61) | 17 | 30 |
| close above its 20-session average | under 5% (too few) | 4 | +1.94% / +7.35% | +14.21% / +10.05% (3) | 2 | 2 |
| sessions since listing | 10-40 | 25 | +1.29% / +5.03% | +2.59% / +5.60% (19) | 8 | 11 |
| sessions since listing | 121-250 | 49 | +0.35% / +0.26% | +1.33% / -0.56% (45) | 11 | 19 |
| sessions since listing | 41-120 | 51 | +2.48% / +3.48% | -0.01% / +2.88% (47) | 17 | 24 |
| base depth | 10-20% | 86 | +2.12% / +2.70% | +1.47% / +2.64% (76) | 27 | 36 |
| base depth | 20-35% | 28 | +0.95% / +1.40% | -1.74% / +0.16% (24) | 7 | 14 |
| base depth | 35%+ | 11 | -2.48% / +2.25% | +1.44% / +1.08% (11) | 2 | 4 |
| base length (sessions) | 10-20 | 41 | +1.67% / +3.90% | +2.59% / +4.31% (37) | 13 | 19 |
| base length (sessions) | 21-60 | 53 | +2.06% / +1.62% | -2.21% / +0.16% (45) | 15 | 20 |
| base length (sessions) | 61+ | 31 | +0.89% / +1.69% | +3.28% / +1.72% (29) | 8 | 15 |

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
- Listings found: {'ipo': 149, 'store only': 167, 'other': 382}. Left out: seen in another series before (migration): 35; rename (an old symbol stopped the session before at a price within 10%): 87; fund or ETF (asym_core.fund_symbol_mask): 62. NSE's previous-close field on the listing day equals the issue price for 149 of 149 of the IPO-list listings with an issue price. Other (non-IPO) listings after 29 Sep 2025 left out: 382 (all named in the JSON, `_meta.other_listings`); by first session the busiest days were 2026-08-17 (132), 2026-04-20 (99), 2026-08-18 (10). Store-only listings kept: ODIGMA 2024-12-12, BLUECOAST 2024-12-13, GSEC10ABSL 2024-12-13, ALPSINDUS 2024-12-16, COFFEEDAY 2024-12-16, FCONSUMER 2024-12-16, GAYAHWS 2024-12-16, GFSTEELS 2024-12-16, JPASSOCIAT 2024-12-16, MTEDUCARE 2024-12-16, PREMIER 2024-12-16, QUINTEGRA 2024-12-16, RCOM 2024-12-16, SEYAIND 2024-12-16, UNIVAFOODS 2024-12-16, VISASTEEL 2024-12-16, MOBIKWIK 2024-12-18, SAILIFE 2024-12-18, VMM 2024-12-18, IKS 2024-12-19, NIRAJISPAT 2024-12-19, ANUHPHR 2024-12-20, IGIL 2024-12-20, ATLASCYCLE 2024-12-27, CEWATER 2024-12-27, DAMCAPITAL 2024-12-27, MAMATA 2024-12-27, SANATHAN 2024-12-27, TRANSRAILL 2024-12-27, CARRARO 2024-12-30, SENORES 2024-12-30, VENTIVE 2024-12-30, UNIMECH 2024-12-31, ECAPINSURE 2025-01-06, INDOFARM 2025-01-07, SGLTL 2025-01-13, QUADFUTURE 2025-01-14, DDEVPLSTIK 2025-01-15, NAVKARURB 2025-01-17, LAXMIDENTL 2025-01-20, SWANDEF 2025-01-21, STALLION 2025-01-23, ONESOURCE 2025-01-24, DENTA 2025-01-29, ITCHOTELS 2025-01-29, SUPREME 2025-02-03, AGARWALEYE 2025-02-04, MOSCHIP 2025-02-05, NEXT30ADD 2025-02-05, PROTEAN 2025-02-06, MCLOUD 2025-02-07, NIBE 2025-02-07, ORCHASP 2025-02-07, JUBLCPL 2025-02-14, NATCAPSUQ 2025-02-14, AJAXENGG 2025-02-17, HEXT 2025-02-19, BAJAJINDEF 2025-02-21, UNIONGOLD 2025-02-21, QPOWER 2025-02-24, GUJTHEM 2025-02-25, MSCIINDIA 2025-02-27, GROWWN200 2025-02-28, NIFTY100EW 2025-03-04, EQUAL200 2025-03-17, GOLD360 2025-03-17, SELECTIPO 2025-03-17, PRABHA 2025-03-19, AXISVALUE 2025-03-20, BHARATSE 2025-03-24, CURAA 2025-03-24, ISHANCH 2025-03-24, MID150 2025-03-28, WAAREERTL 2025-04-09, CIFL 2025-04-17, TINNARUBR 2025-04-17, PRIMO 2025-04-22, GROWWMOM50 2025-04-24, ATHERENERG 2025-05-06, MON50EQUAL 2025-05-07, MONEXT50 2025-05-14, EQUAL50 2025-05-15, MOINFRA 2025-05-21, BORANA 2025-05-27, AONENIFTY 2025-05-28, BELRISE 2025-05-28, MOMGF 2025-05-28, RAJOOENG 2025-05-29, AEGISVOPAK 2025-06-02, THELEELA 2025-06-02, PROSTARM 2025-06-03, SCODATUBES 2025-06-04, MOPSE 2025-06-05, BLUSPRING 2025-06-11, DIGITIDE 2025-06-11, GROWWLOVOL 2025-06-17, ENRIN 2025-06-19, SUMEETINDS 2025-06-19, WAAREEINDO 2025-06-19, OSWALPUMPS 2025-06-20, ABLBL 2025-06-23, ARISINFRA 2025-06-25, ELLEN 2025-07-01, GLOBECIVIL 2025-07-01, KALPATARU 2025-07-01, RAYMONDREL 2025-07-01, HDBFS 2025-07-02, KALYANI 2025-07-02, PICCADIL 2025-07-02, SAMBHV 2025-07-02, GROWWNET 2025-07-03, IGCL 2025-07-03, MOMIDMTM 2025-07-03, INTERNET 2025-07-08, CRIZAC 2025-07-09, FISCHER 2025-07-10, MOALPHA50 2025-07-10, TRAVELFOOD 2025-07-14, SMARTWORKS 2025-07-17, BELLACASA 2025-07-18, QUALITY 2025-07-18, ANTHEM 2025-07-21, ARFIN 2025-07-22, CHEMBONDCH 2025-07-23, EBGNG 2025-07-30, INDIQUBE 2025-07-30, BRIGHOTEL 2025-07-31, SHANTIGOLD 2025-08-01, CPPLUS 2025-08-05, LAXMIINDIA 2025-08-05, SGFIN 2025-08-05, LOTUSDEV 2025-08-06, MBEL 2025-08-06, HILINFRA 2025-08-12, ALLTIME 2025-08-14, JSWCEMENT 2025-08-14, EASTSILK 2025-08-18, BLUESTONE 2025-08-19, EFCIL 2025-08-20, LTGILTCASE 2025-08-20, REGAAL 2025-08-20, GEMAROMA 2025-08-26, GROWWNXT50 2025-08-26, PATELRMART 2025-08-26, SHREEJISPG 2025-08-26, VIKRAMSOLR 2025-08-26, MEIL 2025-08-28, AHCL 2025-09-03, VIKRAN 2025-09-03, GCSL 2025-09-04, RNBDENIMS 2025-09-04, STLNETWORK 2025-09-04, CPEDU 2025-09-05, AMANTA 2025-09-09, ELM250 2025-09-09, SGMART 2025-09-12, SML100CASE 2025-09-12, DEVX 2025-09-17, SHRINGARMS 2025-09-17, URBANCO 2025-09-17, TIGERLOGS 2025-09-18, EUROPRATIK 2025-09-23, VMSTMT 2025-09-24, IVALUE 2025-09-25, GKENERGY 2025-09-26, RHETAN 2025-09-26, SAATVIKGL 2025-09-26.
- "Store only" listings (before 29 Sep 2025) are not confirmed as IPOs by the NSE list; a demerger or relisting could be among them. Each case carries its `identity`.
- Young stocks: the usual daily move uses fewer than 20 sessions for a listing under 21 sessions old, and the listing day is left out; base and high use adjusted closes from the listing close onward. Stocks under 252 sessions are not in the "any stock" universe (they are the cases, not the yardstick).
- The market line is an equal-weight average of liquid stocks, not the Nifty.
- Nothing is net of costs or slippage; a gap-day open fill can be worse than the printed open. Counts are small; each figure has its count beside it.
