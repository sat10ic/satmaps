REVISION of your theme exit-pressure work in web/tools/theme_tells.py. The same hard rules as design/agent_briefs/grok_theme_exit_task.md apply: edit only theme_tells.py and test_theme_tells.py, no git, no .env, no network, and don't run refresh_all.

Your result failed review:

1. **Too broad.** ROLLING_OVER fired on 51 of 98 themes on 2026-10-23. That day was a market-wide flush (regime FLUSH, breadth 15%). A signal that half the market trips at once is measuring market beta, not theme-specific exhaustion.
2. **It fired on the winner too early.** Sugar went ROLLING_OVER/FAST on 2026-10-09. Sugar then ran from 10-13 to 10-22, when Cluster Radar called EXIT_WATCH. Firing on 10-09 would have pushed the owner out of the winning trade.

## Fix

**Make every exit signal theme-specific, relative to the market:**

- **Breadth decay.** Compare the theme's drop in the share of members above EMA20 (from its 10-session peak) with the same drop for the whole liquid universe over the same window. The signal fires only when the theme's drop exceeds the market's drop by 20 points or more.
- **RRG.** RRG is already relative to the benchmark. Keep it, but require the theme to have been LEADING or IMPROVING within the last 15 sessions. A theme that was never hot cannot "roll over"; give it NONE, or leave it to FADE_PRONE.
- **Leader failure.** Count it only when the leader underperforms the market median over the last 3 sessions by 1 ADR or more.
- **Follow-through drop.** Compare against the theme's own 60-day rate, not a flat 35%.

**Add an eligibility rule:** exit pressure applies only to themes that were HOT in the last 20 sessions. HOT means any of:
- a breadthThrust;
- preRotation;
- silentSurge;
- RRG LEADING;
- Cluster Radar ACTIVE/EMERGING, if web/public/data/cluster_radar.json has a history you can read with past data only.

Everything else gets NONE.

**In a FLUSH regime state** (read regime via web/tools/regime.py), relative signals still count, but add the note "market-wide flush: exits judged vs market".

## Acceptance (report each honestly)

1. On 2026-10-23, ROLLING_OVER covers 15 or fewer themes, and each one was HOT within the last 20 sessions.
2. Sugar is NOT ROLLING_OVER at any point from 10-09 to 10-15, and IS EASING or ROLLING_OVER at some point from 10-16 to 10-22. Report the exact dates.
3. Dairy: report its dates too. The EDGE_ENGINE_DESIGN §13 case says dairy peaked on 09-15; replay from 09-01 if possible.
4. Tests: synthetic tests for the market-relative rule (theme breadth falls with the market → no signal; theme falls faster than the market → signal) and for the eligibility rule. The no-lookahead test must still pass.

Mark constants `# PROVISIONAL - untested`.

## Final reply

At most 250 words:
- the file:line of each change;
- exact pytest counts;
- the acceptance results;
- the list of ROLLING_OVER themes on 2026-10-23.
