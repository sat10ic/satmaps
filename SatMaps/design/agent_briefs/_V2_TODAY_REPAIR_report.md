# V2 TODAY repair report (9 Nov 2026)

Executor: claude-opus-5-5 (Claude Code, cloud). Common brief: `_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Review: `_V2_TODAY_REVIEW_2026-11-09.md` (FIX). Route `#today`, port 5225 (started by me, stopped at the end). Checker rounds 91 (intermediate) and 92 (final). Brief section: `design/ux_overhaul/briefs/V2_TODAY_2026-11.md` §"9 Nov repair". Attribution-ID: attr-satmaps-v2-today-repair-20261109-001.

## Three-second read of `v2_r92_1600.png` (written from the picture)
"Almost every theme rose today, in a bumpy market. The breadth bar is about four-fifths green and the scatter is a green cloud in 'broad rise 109'. Shipping and Cables lead: today's bar sits clearly above their own 20 sessions and nearly every stock cell is green. On the right, the rank lines climb to a filled 1-week dot. Industrial Minerals (▲ 98), Waste Management (▲ 77) and Glass (▲ 69, grey because it has under 5 stocks) climbed most. Industrial Minerals' dashed step drops back today. E-Learning's ▲ 5 is grey and carries a rust 'today ▼ 2': it is worse today than three months ago."
Gate: (a) which themes moved, and was the move unusual for them: yes. (b) broad or narrow: yes, with "broad" defined once on the scatter. (c) which themes are climbing: yes. The line now agrees with the number, and the number's window is printed.

## Eight repairs

| # | Repair | Status | Evidence |
|---|---|---|---|
| 1 | Climb label + picture | done | `TodayV2Face.tsx:216-255`. The caption reads "rank by each window's return: 3 mo → 1 wk ● · today ○ / ▲ places 3 mo → 1 wk". The solid line ends at a filled 1-week dot, with today as a hollow dot on a dashed step and a dotted guide at the 3-month rank. The block shares one scale (`todayV2Data.ts:113 climbScale`, best rank on top), on a 150×36 line. The E-Learning row reads grey "▲ 5" plus rust "today ▼ 2" with a rust today dot (`fellBack`, `todayV2Data.ts:80`). Verify: 1-week dot above the 3-month dot for every ▲N > 0, 1-week filled and today hollow, fellBack ⇔ today below start, no green on fellBack rows. `lib/todaySlice.ts` is not edited. |
| 2 | TD.stat.above50 restored | done | On the face: a 100-wide bar with a 50 tick plus "48 in 100 stocks above their 50-day average" (`TodayV2Face.tsx:132 Above50`, `regime.breadthPct`). It also sits in the mood-line hover (`TodayScreen.tsx:188`). Re-checking the other moved rows found two gaps, both fixed: the state pill was missing from the row hover (now "older 1-month label: …"), and the emerging count was missing from the T3 title (now "8 of 23"). |
| 3 | Half-written payload | done | `todayV2Data.ts:61 missingEnrichment`, `TodayScreen.tsx:125-141,222`, `TodayV2Face.tsx:101,252`. I reproduced and proved it by Playwright interception, with no data file edited (`v2_r92_step1_1600.png`). It shows the "Tonight's file is still being written…" line, ranks by median (3.6 3.4 3.2 2.8 2.4 2.4 2.4 2.2, sorted) and prints "Climbing themes are not in tonight's file yet; reload after the nightly finishes." With the mood files missing (`v2_r92_nomood_1600.png`) the line reads "Mood: not read yet · tonight's mood file is missing", so "not read" appears once. |
| 4 | "broad" = one meaning | done | The headline now says "Rising day / Falling day / Mixed day" (`todayV2Data.ts:52`, 60/40 thresholds unchanged). The scatter title defines "broad = half or more of its stocks moved with it" (`TodayV2Face.tsx:280`). |
| 5 | Two rank engines | done (text only) | The drawer now reads "Rank by 3-month return, each day for 3 months" (`edge/ThemeCardV2.tsx:98`). The face reads "rank by each window's return". `v2_r92_group_drawer_1600.png`. The card is not restyled. |
| 6 | Repeated row text | done | Share labels read "6/6" and the caption "stocks up today, one cell per stock" (`TodayV2Face.tsx:198`). "n too small" is said once, in the climb key (`:251`). The scope sentence appears once in the controls row, `TD2-SCOPE` (`TodayScreen.tsx:210`), and 0 times in the h2s. |
| 7 | Scope on scatter | done | The single scope line sits above all three blocks. The scatter hover says "All states pooled (no per-mood data yet)". |
| 8 | Dark theme | done | Mood fills are tokens (`today-v2.css` `--td2-*`, with dark blocks at the end of the file). The shared ribbon is re-fed through `--sr-*` from `.td2-root .sr`. Green and rust follow `--up`/`--down` in dark. Verify (dark): bar contrast 4.81:1, mood strip with 0 of 17 light fills, ribbon cell rgb(57,53,43). `v2_r92_dark_1600.png`, `_390.png`. |
| — | Ribbon today cell | done (in TODAY only) | TODAY passes `tonight_mood.effective_mood` (bumpy) as today's mood (`TodayV2Face.tsx:68,74`), for both the StateRibbon and the T2 strip. Verify: today cell `m-bumpy` = headline. `StateRibbon.tsx` and `state-ribbon.css` are not edited, and no component change is needed. |
| 10 | 390 minor | done | The quadrant counts sit in a line above the plot (`TodayV2Face.tsx:282`). The 10-session caption is kept. |

The emerging minimum (producer 3, display 5) is unchanged.

## Numbers
- Visuals on the face: 36 (r90), now **37** (+ the above-50 mark). None removed.
- Words on the 1600 face (verify, chart labels excluded): **163** (strict 301). r90: 147 / 297. The limit is ≤ 180.
- Page height at 1600: 1000 (one viewport). 390: scrollWidth 390, one long scroll.

## Checks run
- `verify_today.cjs` (extended, now runs on Windows and Linux): **79/79 PASS**. That covers 1600, 390, dark, the step-1 payload and missing mood files.
- `check_screen.cjs today --round 92`, run unmodified through a scratchpad `--require` shim (`/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/today_repair/pw_linux_shim.cjs`): all PASS except **min font 11 px / 6 below 12**. Those 6 are the masthead stage labels (shared chrome), the same as r90.
- `npx tsc --noEmit`: 0 errors in `views/today`. Other executors' folders have errors mid-edit (`views/map/RotationMap.tsx:19`, `views/tonight/TonightV2.tsx:210`); I did not touch them.
- `npx vitest run src/views/today src/theme`: 5 files, **64/64 pass**. That includes new tests for `missingEnrichment`, `fellBack` and `climbScale`. The `dayType` expectation was updated to the new words, with the thresholds asserted unchanged.
- Full `npx vitest run`: **752 pass, 1 fail**, the known baseline `src/views/lab/lab_provenance.test.ts`.

## Files changed
`web/src/views/today/TodayV2Face.tsx`, `todayV2Data.ts`, `TodayScreen.tsx`, `today-v2.css`, `todayV2.test.ts`, `edge/ThemeCardV2.tsx` (one label, line 98), `tools/ux_overhaul/verify_today.cjs`, `design/ux_overhaul/briefs/V2_TODAY_2026-11.md` (appended section).
Captures (new, nothing overwritten): `design/screens/overhaul/today/r91_*`, `v2_r91_*` (intermediate), `r92_*`, `v2_r92_{1600,1600_full,1600_half,390}.png`, `v2_r92_check.json`, `v2_r92_dark_{1600,390}.png`, `v2_r92_step1_1600.png`, `v2_r92_nomood_1600.png`, `v2_r92_group_drawer_1600.png`.

## Shared-file edits
None. `lib/*`, `components/*`, `App.tsx`, `theme/*`, `check_screen.cjs`, `StateRibbon.tsx` and `state-ribbon.css` are untouched. `edge/ThemeCardV2.tsx` sits inside the TODAY folder but is the card that CARDS v2 (local session) is redesigning. I changed one text label at :98, from "Rank over 3 months" to "Rank by 3-month return, each day for 3 months", and the local session should carry that into CARDS v2.

## ASK LOCAL / owner questions
1. **Owner: the climb definition.** "▲ N" is the number of places climbed from 3 months to 1 week (`computeFlow`, `lib/todaySlice.ts:85`). `emergingThemes` admits any climb > 0 even when today's rank is worse than the 3-month rank. On 8 Nov that admits E-Learning (158 → 172 → 153 → 160). Rising inflow already requires today ≤ 3 months. Should ▲ N run from 3 months to today, or should emerging carry the same "today no worse than 3 months" condition? Left as is; the screen now shows the case honestly.
2. **ASK LOCAL: the two-step nightly write.** The shared HonestyLine still says "Data as of 8 Nov close" during step 1, because `freshness.json` is written independently. Please either write freshness after step 2 or put a `_meta.status` such as "PARTIAL" in `today_slice.json` between the steps. TODAY currently detects step 1 from the absent fields only.
3. **ASK LOCAL: mood_calendar** has no sessions for 2026-11-04 to 06, which leaves 3 blank cells in the T2 strip. Please backfill.
4. **ASK LOCAL: small/mid mood history** is not persisted (`decision_strip.tonight_mood.small_mid_basis`: "NOT appended … opt-in --persist-small-mid"). Past ribbon cells therefore stay large-cap while today's cell is small/mid. Persisting it would make the whole ribbon one basis.
5. **Local CARDS v2:** keep the drawer's rank label distinct from the face's per-window rank (see Shared-file edits).
6. The above-50 mark prints `regime.breadthPct` (47.9 → "48 in 100"), which equals `decision_strip.state.pct_above_50d` 47.9 tonight. The review quoted "43" from the v1 capture of an earlier session.

## Not done / unverified
- The real 12-minute two-step nightly cannot run in the cloud. Step 1 is simulated by stripping tw, lead, up20, surgeShare, surgeAccum, surgeDist, seq20tw, reactorTop and surgeN. Unverified: whether the real step 1 matches this exactly.
- The stock drawer opened from a member cell was not opened, because member cells have no click target; this is as in the review.
- Every three-second read here is mine, not the owner's.
