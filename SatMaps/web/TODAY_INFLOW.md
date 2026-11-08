# Today: how "Rising inflow" works

Plain words: money is moving into a group when it keeps climbing the strength list as you look at shorter and shorter periods.

1. Rank every group (theme or industry) by the return of its middle stock over 3 months, 1 month, 1 week and today. Rank 1 is the strongest.
2. A group shows **▲ Rising inflow** when all of these are true:
   - its 1-month rank is better than its 3-month rank, and its 1-week rank is better than its 1-month rank;
   - it climbed at least 15% of the list from 3 months to 1 week (28 places for 185 themes, 9 for 59 industries);
   - today's rank is no worse than its 3-month rank (it is not reversing today);
   - at least half of its stocks rose over the week, and it has 3 or more stocks.
3. The small arrow on every card shows places climbed (▲) or lost (▼) from 3 months to 1 week. Hover it to see all four ranks.
4. "Rising inflow first" sorts those groups to the top, then everything else by places climbed. "Rising inflow only" hides the rest.

Code: `src/lib/todaySlice.ts` `computeFlow()`. The ranks use the standard median, so they can differ slightly from the legacy rank columns.
