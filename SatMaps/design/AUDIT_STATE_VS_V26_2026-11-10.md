# SatMaps — state audit against the v2.6 intent (10 Nov 2026)

Written by the cloud session (Claude Fable 5.2) on the owner's request: check the screenshots, the build graph and the current state against the polymorphic intent, and say why the UI/UX rebuilds keep failing. Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## 1. Verdict

The UI is no longer the main problem. This pass produced real visual grammar on all 12 screens (captures `design/screens/overhaul/<screen>/r100_1600.png`, 10 Nov). The screens still feel like a failure for three reasons that more redesign rounds will not fix:

1. **The engine has almost nothing proven to show.** LAB's own face: 0 of 45 ideas passed the live test, 44 untested, 1 contradicted; forward paper 0 scored, 2,604 waiting, 83 unscorable (`lab/r100`, `lab/v2_r5_1600.png`). Three of the five lanes have 0 cases in every mood (`decision_strip.json lanes[].by_mood`: A1_PULLBACK_RECLAIM, WASHOUT, PRESENCE all n 0). So every screen keeps printing "Not enough proof yet", "no per-mood data yet", "not built yet". That is honest, and it reads as an empty tool.
2. **The polymorphic loop is open.** The spec's point (§1, §6) is a router: the state decides which teacher's setups reach the desk. Today the state is computed and displayed, but it does not route. Tonight (8 Nov payload): effective state CHOPPY; the only lane with evidence in that state is IPO shallow-narrow (n 159) with 0 names tonight; the desk shows 8 names, 7 of them `MA_PULLBACK` (`setups.json deskBoard`), the type whose lane has n 0 in every mood and whose dip-buy ledger loses 0.35 R a trade in this mood over the last 40 trades. The screens can only describe that; they cannot make it an edge.
3. **Acceptance was never independent.** Every v2 screen accepted on 8 Nov failed an independent review on 9 Nov, and every screen a builder self-accepted on 9 Nov that got a second reader failed too (IPO). The failures were not pictures; they were words claiming what the payload does not say, counters that hid the miss (a word counter that skipped numerals; a verifier that counted "no dot" as a dot), and sign-off on 6 Nov data that broke on the 8 Nov Muhurat payload. Rounds were spent polishing faces that were then invalidated: TONIGHT r19, IPO r19, COMMAND r15 before v2 began.

## 2. Coverage against the v2.6 specification

- Item ledger (`design/ux_overhaul/POLYDOC_V26_UI_LEDGER_2026-11-08.md`, 198 rows, 8 Nov): IN 29 (14 of them doc-only, so **15 of 198 visible**), PARTIAL 70, MISSING 91, REJECTED 8. §14 (the wireframe's 81 page elements): 12 IN, 28 PARTIAL, 40 MISSING. `Unverified:` not re-counted after the 9 Nov builds; the v2 pass raises some PARTIAL rows (graded 0–100 on DESK and SETUPS, coach lanes on COMMAND, by-mood cells on LAB, TONIGHT, EP, IPO) but adds no engine item.
- Build graph (`design/build_graph_v2.json`, counted 10 Nov): 173 nodes; DONE 83, IN_PROGRESS 20, TODO 46, BLOCKED 2, PARKED 17, SUPERSEDED 5.
- The spec items that would make the polymorphism visible are still TODO or blocked: `STOCK_STATE_VECTOR_L0_L7`, `PE_FORWARD_PAPER`, `STAT_NEFF_INSUFFICIENT_N`, `STAT_BH_FDR_Q`, `AR_R4_EDGE_BOOK`, `EXIT_SQUAT_RULE`, `PRETRADE_EXANTE_CHECKLIST`, `PE_SPRINTS` (BLOCKED), `PE_TESTKIT` (BLOCKED). `FUNNEL_GRADED`, `PRESENCE_DVWAP120`, `REGIME_TRANSITION_TABLE` are IN_PROGRESS. Spec screens 3 to 5 (pre-09:15 ex-ante gate, live 09:15–09:30 sentinel, Friday rule audit) have no screen: `MONITOR_VIEW`, `LAB_FRIDAY_RULE_TRIAL`, `LAB_OPERATOR_2X2` are TODO.

## 3. Screen by screen (10 Nov captures; my read, three seconds first)

| Screen | Reads in 3 s? | State | Main open item |
|---|---|---|---|
| DESK | Yes: bumpy, new listings work, dip-buys lose, 29 ready, 0.25% size | redesigned 9 Nov, no report written | "29 ready" vs SETUPS "17 ready": one word, two fields |
| TONIGHT | Yes: half size, what works, who stood out, no order | repaired 9 Nov, no report written | block 3 sign grid is dense; coach bars are black bars |
| MARKET | Yes: mood, breadth river, sectors | repaired, Muhurat hatched | "will it hold" is one grey line (payload null) |
| COMMAND | Partly: ranked list reads; coach lanes now on face | redesigned, unverified | page 1010 px (10 over), 6 overflow hits at 390, sign grid dense |
| TODAY | Yes | repaired, passed my gate | climb-count definition (owner question) |
| MAP | Yes: rotation map now answers new vs continuing | redesigned, no report written | treemap still has unnamed tiles |
| FLOW | Yes: lead groups first, 18 names separated on two axes | round 7 done on face, no report | per-row heat strips still read as texture |
| EP | Yes | round 2 passed my gate; independent review not done | list order vs printed % |
| IPO | Yes for the tiles; words wrong | review FIX F1–F9, **not applied** | "7 near a buy point" overstates: 4 of 7 have no live setup |
| SETUPS | Partly | built, review not done | "Who is best tonight?" lists the gate list, not the best cards |
| HOLDINGS | Yes (empty state); populated proven on fixture only | round 3 on face | exit rule reads large-cap mood (owner question) |
| LAB | Yes: nothing proven | round 6 not finished | units on block 2; retired IPO views not mounted |
| RADAR, stock card, theme card | not judged | v2 is on the local PC, not in this repo | — |

Tests: `tsc` 0; vitest 775 of 776 (the one failure is `lab_provenance.test.ts`, whose source file is not in the cloud snapshot). `Unverified:` the per-screen `verify_*.cjs` scripts were not re-run on the 10 Nov tree.

## 4. Why "layman-friendly, full depth, better visuals" keeps failing

- **Scope contradicts the goal.** 12 screens plus the desk, four to five blocks each, is about 55 blocks, under three rules that cannot all hold for a beginner: nothing removed, ≤ 180 words a face, visuals never decrease. Each round satisfies the rules and adds marks; none reduces what a beginner must read to act.
- **The data layer is not coherent, and the UI inherits it.** Found on 9 Nov: two meanings of "ready" (29 vs 17), two of "near a buy point" on one screen, two rank engines for one theme, three producers reading the large-cap mood while the tool trades small and mid caps (teacher gating, exit rule, mood history), nulls on a special session shown as zeros, the young-IPO code blocking where the owner's rule says grade. A screen cannot be plain when the same word means two things.
- **The question on each screen is descriptive, not a decision.** "Where is the market", "who had big buyers", "which groups coil" are all answered. "Do I do anything tomorrow, with what, how much, and why should I trust it" is answered nowhere in one place, because the routing in §1 does not exist yet.
- **Cheap models drew haphazard UI because the briefs asked for a look, not a contract.** Where a block had a named question, a named payload field per mark and a verifier, even the weaker rounds held. `Assumption:` a cheap model is safe for mechanical work under such a contract (verify scripts, label fixes, ledger rows), not for choosing an encoding.

## 5. What I recommend (in order; no more broad redesign rounds)

1. **Close this UI pass, do not extend it.** Finish the open fix list on the tree as it stands (IPO F1–F9; LAB units and retired-IPO mount; COMMAND 10 px and 390 overflow; one word for "ready"; the unwritten reports), one screen at a time, by one reader, each checked against the payload with numerals counted. Then freeze the 12 screens.
2. **Build the one thing a beginner needs: a decision line on the DESK**, composed only from fields that exist: tonight's effective mood; which lanes have evidence in that mood (word, n); how many of tonight's desk names belong to a lane with evidence; size. On 8 Nov it would read, from the payload: bumpy; only new-listing bases have evidence here and none qualifies tonight; 7 of the 8 desk names are pullbacks, unproven in this mood; paper only, 0.25%. That sentence is the polymorphic idea made visible, and it needs one payload field that is missing (lane or coach per desk row: ASK LOCAL).
3. **Move effort to the data side (local machine), in this order:** score the forward paper (`PE_FORWARD_PAPER`: 2,604 entries waiting is the single biggest reason the tool looks empty); make the state route the desk (`AR_R4_EDGE_BOOK`, `FUNNEL_GRADED`); one state basis for small and mid caps across producers, with history; special-session handling; N_eff and FDR q on every cell.
4. **Change the acceptance rule.** No screen is accepted by its builder. Acceptance = a second reader traces eight values and every claim word to payload fields on the newest payload, plus the owner's eye on the capture.
5. **Owner decisions waiting** (all quantified in `design/agent_briefs/_V2_*_REVIEW_2026-11-09.md` and the builder reports): MAP hero ranking rule; MAP 20-session window; TODAY climb-count window; HOLDINGS exit rule reading the large-cap mood; young-IPO block vs "grade, never block"; FLOW group ranking (Oil 5 of 5 above Pharma 28 of 49); EP "being tested" vs the FDR gate; whether the desk should be the gate list or the top report cards.

## 6. Addendum, later on 10 Nov: what changed after this audit

- Section 1 point 1 was incomplete. The repo held a 16-year after-cost edge table (`design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json`, 74 KEEP cells) that no screen read; "nothing proven" was true of forward paper only. It is now routed by regime (`web/tools/build_edge_book.py`) and shown on DESK, SETUPS and LAB.
- Section 1 point 2 is closed on the display side: the DESK watch list and order line are drawn from setup types with an edge in tonight's regime (`web/tools/build_conviction.py`). The producer's own desk board is unchanged (local task).
- Section 3 is superseded: all 12 screens pass their checker and verifier (pass counts in `SatMaps/TASKS.md`, 10 Nov finish-pass entry).
- Measured on the track record (132 sessions): the daily list's rank carried no information and names 5+ days in the top 20 lagged; this is why the list is now five names with a confidence score and a 5-session expiry.
