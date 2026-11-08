# UX brief P3 — the stock card must agree with the list that opened it

Owner, 8 Nov 15:00 and again 21:20: "top shortlisted stock and sector cards say 0/5 or 1/5 strength areas while they are in the topmost edge blocks… where is the mislinkage?" Verified in the live app 21:25: SETUPS READY row PTCIL (desk #5, report card 43/100; the 64/100 first quoted was NYKAA, SETUPS #1) opens a card that says "no edge · 2/5 signals — momentum, accumulation, catalyst failing", "Scored by the older rules", "Watch · trigger set · Not yet proven", "WHY IT FIRED EXPERIMENTAL · ATTENTION ONLY". Certain. Same failure for theme cards opened from TODAY/RADAR top rows (verify and fix in the same pass).

## Rule (binding, coherence rule 1 + polymorphic addendum 2 and 3)
1. **The card leads with the engine that ranked it.** Opened from SETUPS → the graded report card (0–100 with the four sub-scores, the same numbers as the row) is the hero; the verdict word is the row's verdict word with its mood ("Ready in a bumpy market", from `plain.ts verdictWord`). Opened from COMMAND / presence → the big-buyers footprint leads. Opened from a theme row → the theme's own rank and share bars lead. The card receives `openedFrom` and the row's numbers; it never recomputes a different headline.
2. **The old 5-signal edge score is a secondary, named by what it is.** It renders once, below the hero, as "Older edge score (momentum, accumulation, catalyst, …): 2 of 5 — being retired" with its five ticks, never as the verdict stamp, never as "no edge" in the headline. Its code path stays (nothing deleted); its stamp components move to LAB › Retired.
3. **No contradiction on one face.** A checker rule `cardAgreesWithRow`: for every desk row, the card's hero number equals the row's score and the card's verdict word equals the row's verdict word; the check runs over all 8 deskBoard rows and the top 6 theme rows at 1600 and 390.
4. **Backdrop sentence** (L0–L7) stays on the card; "Scored by the older rules" disappears where `graded` exists (it exists for the deskBoard); where it does not, the line reads "report card not computed for this name yet" in grey.
5. Mother/child chart block stays as is (owner-approved idea); "NEAR / This stock is near." becomes a sentence with the number: "0.6% below the buy point (₹24,480)".
6. Text budget ≤180 words on the card face; blue only on an ACT button; no stamps.

## Files
Find the card: grep `web\src` for "Scored by the older rules", "signals —", `EdgeDrawer`, `VerdictStamp`, `ARMED_WORD`; the SETUPS row renderer under `web\src\views\setups`; theme drawers under `web\src\views\today` and `views\radar`. Do not edit `web\src\views\desk\**` or `web\src\components\StateRibbon.tsx` (another executor owns them tonight); additions to `plain.ts` are append-only with tests.

## Done-test
`verify_stock_card.cjs` passes `cardAgreesWithRow` for 8/8 desk rows and 6/6 theme rows; captures `design/screens/overhaul/stock_card/r<N>_1600.png` (PTCIL card open from SETUPS; one theme card open from TODAY) and `_390.png`; checker clean; tsc 0; vitest green (bluelaw included); report `design/agent_briefs/_UX_STOCK_CARD_report.md` with before/after captures and the list of every place the old 5-signal score still renders; work-log id `attr-satmaps-ux-stock-card-20261108-001`; done marker `_ladder_ux_stock_card.done`.
