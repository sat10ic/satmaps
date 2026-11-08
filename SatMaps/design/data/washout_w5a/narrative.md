## 6. Reading

Markers: plain = Certain (computed in this run), `Likely:`, `Assumption:`, `Unverified:`.

1. **Pipeline check passes.** The signal set is Phase 1's: 5,342 events after cooldown and 5,249 resolved on the Phase 1 window, both identical to `candidate_setups/results.json`. Phase 1's own rules (touch fill, 0.01 limit, ledger X4, 5 sessions, actual-risk R) run through this engine give 1,085 fills (Phase 1: 1,086), fill rate 0.207 (0.2075), mean +0.0179R (+0.0179). So the new numbers differ from Phase 1 because of the rules and the window, not because of a different data path.
2. **Trade-through barely changes the headline; a deeper one does.** One tick through removes 37 of 3,523 touch fills (1.1 %). Those 37 averaged +0.362R; the 3,486 that remain average -0.075R (touch -0.071R). Requiring 0.05 ADR through (`tt05`) drops 11 % of fills and the mean falls to -0.128R [-0.234, -0.011], the only fill rule whose absolute CI sits wholly below zero. 56 % of filled `tt` trades end at the stop (122 of 1,966 stop exits are gap-throughs at the open). The fill-realism fix is real but is not what turned Phase 1's +0.018R into a negative number.
3. **What did: the window.** `tt|X4` on the Phase 1 window alone is +0.012R [-0.127, +0.170] (n 1,030), the same as Phase 1. The two earlier years (2023-11 to 2025-10, n 2,456) are -0.112R [-0.249, +0.035] (the stock-clustered CI alone, [-0.164, -0.058], is wholly negative; the wider date-clustered CI is the one reported). Pooled: -0.075R [-0.178, +0.044], median -1.07R, win rate 42 %, profit factor 0.88, +0.10 %/side cost stress -0.151R.
4. **The lift did not replicate on fresh data.** Versus matched random controls (control mean -0.145R): ALL +0.066R [+0.015, +0.116], q_lift 0.088, ADR-unit lift +0.051 [+0.012, +0.088], both halves positive, which meets the pre-registered LIFT ONLY rule. By window: P1 +0.168R [+0.081, +0.250] (Phase 1 reported +0.164), PRE +0.024R [-0.036, +0.085]. LIFT ONLY cells: 62 of 234 in P1, 50 in ALL, **0 in PRE**. `Likely:` the Phase 1 lift is largely a feature of its own window (the window it was discovered in), not a stable property of washout stocks. `Unverified:` why PRE differs (a different regime mix is one candidate; filled `tt|X4` trades in FLUSH: 807 in PRE, 196 in P1).
5. **Nothing is profitable after costs.** 0 PROFITABLE AFTER COSTS cells of 234 in each of ALL, P1 and PRE. The absolute BH survivors are all significantly negative cells (for example `tt|X4|regime=RECOVERY` -0.329R [-0.481, -0.200], `stretch=mid` -0.183R [-0.285, -0.077]).
6. **Model A filters as axes.** Deep stretch below EMA10 (stretchEma10Adr <= -0.57 ADR) and RS63 >= 80 carry the larger lifts in ALL (+0.139 [+0.051, +0.225] and +0.142 [+0.062, +0.219]) with absolute means +0.093 [-0.088, +0.292] and -0.021 [-0.148, +0.106]. PRE lifts for the same cells are +0.097 [-0.018, +0.206] and +0.093 [-0.003, +0.188]: same sign, intervals touching zero, not confirmed. Chop state, theme_FT tercile (low -0.056, mid -0.078, high -0.118R), auction flag (n 48) and liquidity tier show no usable gradient; 10-50 Cr has an ALL lift (+0.112) that is +0.046 in PRE. FLUSH and STRIKE are the only regimes with a positive mean (+0.124, +0.185R) and their CIs cross zero by a wide margin (few dates).
7. **The EMA50 ceiling could not be tested.** It applies to 27 of 16,771 WASHOUT signals (4 filled trades), because these stocks are in uptrends and almost never sit under a flat or falling EMA50. So X10 equals X4 to the third decimal, and X_EMA50 is in practice "hold up to 10 sessions with the stop" (mean -0.008R [-0.182, +0.180], win rate 29 %). The three highest-mean cells (`tt|X_EMA50|regime=FLUSH` +0.348R [-0.154, +0.911], `stretch=deep` +0.207R [-0.095, +0.554], `regime=STRIKE` +0.206R [-0.250, +0.634]) are that 10-session hold, come from PRE (+0.44, +0.31, +0.38) and not P1 (-0.03, -0.03, -0.02), have q_abs 0.55 to 0.76, and every CI crosses zero. Reading them as an edge would be picking the best of 234 cells. I do not know whether an EMA50 take-profit helps a washout that starts below its EMA50. To find out: run X_EMA50 on a family whose signals sit under the EMA50 (CAPITULATION_BEAR or a below-EMA50 washout variant); that is a separate pre-registration.

## 7. Verdict (pre-registered rule, per cell; window ALL is the headline, P1 and PRE shown)

| Cell | ALL | P1 | PRE |
|---|---|---|---|
| tt (primary) X4, all signals | LIFT ONLY | LIFT ONLY | NO EDGE SEEN |
| tt X10, all signals | LIFT ONLY | LIFT ONLY | NO EDGE SEEN |
| tt X_EMA50, all signals | NO EDGE SEEN | NO EDGE SEEN | NO EDGE SEEN |
| touch X4 / X10 / X_EMA50 | LIFT ONLY | LIFT ONLY / LIFT ONLY / NO EDGE SEEN | NO EDGE SEEN |
| tt05 X4 / X10 | LIFT ONLY | LIFT ONLY | NO EDGE SEEN |
| any cell | none PROFITABLE AFTER COSTS | none | none |

**Net:** WASHOUT is a relative signal (it beats random liquid stocks on the window it was found in), not an absolute one (net R is negative after costs on all signals and on every aggregate cell). The relative edge did not show up in the two earlier years. Nothing PROVEN or SUPPORTED. It stays an experiment-sleeve idea; do not size or promote it on this evidence.

## 8. Limits and assumptions

- `Assumption: the 0.10 % buy + 0.15 % sell base inside snipe_ledger.tier_costs IS the ~0.24-0.25 % delivery round trip, so slippage is the tier increment only (+0.10 %/side at 10-50 Cr, +0.25 %/side below 10 Cr). Adding 0.24 % on top would double count. A +0.10 %/side stress is in the table (-0.151R on the headline cell) — tell me if wrong.`
- `Assumption: a lower-circuit session (zero range, or a close on the 5/10/20 % band) never fills; 25 event fill-sessions were blocked. Queue position, partial fills and order-book depth are not modelled.`
- A gap fill whose open is already through the stop exits at the fill-day low (conservative); 122 gap stops among 3,486 `tt` fills.
- 1R is the planned risk (limit - stop). Phase 1 divided by the realised entry - stop, which is smaller on a gap-down fill and inflates R; that effect is not in the touch row here, so touch (-0.071R) is not comparable to Phase 1's +0.018R except through the window split above.
- Controls are random liquid non-washout stocks, same session and tier, with the event's stop and target distance in ADR units. They answer "is a washout better than a random stock", not "is it better than another dip". Overlapping positions in one stock are allowed (cooldown 5 < hold 10); the stock-clustered bootstrap covers this.
- Theme taxonomy is today's snapshot (no point-in-time membership), the auction flag uses today's F&O list, and the `ceiling` axis has 4 filled trades. `Unverified:` anything that depends on those three.
- Locked year: P1 (2025-10-21 to 2026-10-12) lies inside 2025-11-01 to 2026-10-27. It is the Phase 1 sample re-scored; nothing was newly selected on it, and the verdict does not lean on it (the fresh PRE window is reported separately). Signals dated after 2026-10-12 are censored (a trade needs 10 sessions; Phase 1 resolved to 2026-10-19 with 5), so P1 here is a subset of what Phase 1 used.
- 234 cells per window is a large family; the BH q is the guard, and the best-three table is a selection read with its q.

Risks:
- The PRE (2023-11 to 2025-10) vs P1 contrast is two windows, not independent draws; a regime story cannot be ruled out. Not enough to call the lift dead, enough to refuse to call it stable.
- Date-clustered CIs are wide (530 sessions) while stock-clustered ones are narrower; the report takes the wider, which can understate a real small edge.
- `ema50_overhead_ceiling` is untested, not rejected; do not read the X_EMA50 rows as a verdict on it.
- Self-attack: "the PRE window is simply a harder market" is fair, but the control mean in PRE (-0.139R) is about the same as in P1 (-0.159R), so a harder market does not explain a lift that went from +0.168 to +0.024.
