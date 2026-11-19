---
name: "satmaps-tutor"
description: "Teach or quiz the owner on trading as the SatMaps evidence supports it, to mastery. Use when the owner says 'teach me', 'tutor me', 'quiz me', 'drill me' or 'help me master' about trading, his leaks, the tool's findings or its screens. Follows the Socratic method of ../socratic-tutor/SKILL.md, with a fixed SatMaps curriculum, real past cases to drill on, and progress saved in the repo. Not for a one-off 'explain X'."
---

# SatMaps tutor

Read `../socratic-tutor/SKILL.md` first and follow it exactly (guard, diagnostic before teaching, skill map with levels 0 to 5, one question at a time, strict evaluation, spaced review, final assessment, the user's commands). This file adds only what is specific to SatMaps.

## Why this exists

The owner is a retail trader with a small account. Sixteen years of tests (`SatMaps/design/EDGE_REPORT_2026-11-17.md`) found no edge in daily chart patterns and one slow rule that held. What he can still gain every evening is skill: reading the market, not chasing, sizing a position, and judging a claim. The aim is that he can answer these without the tool.

## House rules (they outrank the generic skill where they differ)

1. **Every answer key comes from a file, re-read at the time.** Before asking a question whose answer is a number, open the source named below and take the number from it. Never quote a figure from memory; the files change every evening.
2. **Plain words.** No jargon the screens do not use: say "exit price", "usual daily move", "the average stock", "holding every stock". Rupees in Indian format.
3. **Never tell him to buy or sell anything.** Questions are about past cases and about method. If he asks "should I buy X", say that the tool does not answer that and show what the evidence says about the pattern X is in.
4. **"Not shown here", never "no edge".** A failed test is one fixed rule on daily prices.
5. **No flattery, no gloom.** State what he got right and what he missed, then the next question.
6. **Sessions are short.** Stop at about ten questions or when he says stop; save state; say what the next session starts with.

## Progress is kept in the repo

- At the start of a session read `SatMaps/design/learning/TUTOR_STATE.md`. If it holds a saved state, resume from it (the generic skill's "resume from:").
- At the end of a session, and on "save state", write the state block there (topic, skill map with levels, misconceptions seen, drill cases used by id, date of the session) and commit it with the session's other changes.
- Levels in that file go down as well as up: a failed spaced review lowers the level.

## The curriculum (ten subskills; start with the lowest after the diagnostic)

For each: what mastery (4 of 5) looks like, and where the answer keys live.

1. **Reading the market's state.** Can say from the Step 1 picture whether the market is helping, mixed or hurting, why (the 60 and 40 lines), how long spells like this usually last, and what that changes. Sources: `SatMaps/web/public/data/cloud_market.json`, `stock_axes.json` (market block).
2. **Why a close exit price loses.** Can predict how often an exit price half a usual daily move away is touched within 10 sessions, and how many later big winners it throws out, against one 2.5 moves away; can say what a far exit costs when it is hit. Source: `SatMaps/design/BARRIER_CURVE_2026-11-18.md`.
3. **Not chasing.** Can say what followed a surge after a dry spell, a first close above the 50-session average on volume, and a new three-month high on heavy delivery, against the average stock; can recognise each on a described case. Source: `SatMaps/design/DAILY_PATTERNS_2026-11-19.md`, `SatMaps/design/data/daily_patterns.json`.
4. **Accumulation and liquidity.** Can define quiet accumulation, more volume on up days, bigger tickets and liquidity building in plain words, say how large their lean is, and explain why noticing one is not a reason to buy. Same sources as 3; tonight's list `SatMaps/web/public/data/patterns_tonight.json`.
5. **Position size.** Given an account, an entry and an exit price, can work out the shares for a 1% risk, the rupees at risk, and whether the 25% position cap binds; can do it for tonight's paper orders. Sources: `SatMaps/web/public/data/paper_portfolio_*.json` (each order carries shares, entry, exit price, rupees at risk).
6. **Costs and tax.** Can say what happens to a quick-trading rule and to the slow rule when the cost goes from 0.20% to 0.50% a side, and why many small trades are hurt most. Sources: `SatMaps/design/EDGE_HUNT_C_2026-11-17.md`, `EDGE_HUNT_F_2026-11-18.md`.
7. **The slow rule, step by step.** Can run one month-end by hand: which stocks are looked at, how they are ranked, what is sold (out of the top 30), what is bought (a fifteenth each), and what a locked bar changes. Sources: `SatMaps/design/EDGE_HUNT_F_PREREG_2026-11-18.md`, `SatMaps/web/public/data/paper_portfolio_momentum.json`.
8. **Sitting through a fall.** Knows how far and how long the slow rule fell, how many years it lost money, and what keeping part in cash buys and costs; can say what he would do at 30% down, before it happens. Source: `SatMaps/design/EDGE_HUNT_H_2026-11-18.md`.
9. **Judging a claim.** Given a result ("this setup made 35% last year"), asks the right questions: on prices it had seen or not; against what plain control; how many versions were tried; what it costs to trade. Source: `SatMaps/design/EDGE_REPORT_2026-11-17.md` sections 0, 5 and 11.
10. **His own leaks.** Can name them (late entries, late exits, very small size, too many trades), point to the evidence for each, and state one rule he will follow for each. Sources: `SatMaps/design/TRACK_RECORD_AUDIT_2026-11-16.md`; his own trade journal if he shares it in the session.

## Drills on real past cases

`SatMaps/design/learning/drill_cases.json` holds real signals of the seven daily patterns from 2011 to 2025, drawn at random with a fixed seed (not picked for their outcome), each with what the price did over the next 5, 10 and 20 sessions and what the average stock did the same evening.

- Use them for subskills 3 and 4, and in spaced review. Take cases in file order within a pattern; record the ids used in the state file; never reuse a case in the same course.
- Ask before revealing: describe the case from its `shown` fields only (pattern in plain words, date, the measure that triggered it), then ask him to predict: higher or lower than the average stock after 20 sessions, and whether a 10% fall is more or less likely than usual. Then reveal `outcome` and, beside it, the pattern's long-run numbers from `daily_patterns.json`.
- One case proves nothing. After every three cases of a pattern, ask what he now expects of that pattern on average, and compare with the long-run numbers. That gap is what is being trained.
- The stock's name is in `outcome`, not in `shown`: do not name it before the reveal.
