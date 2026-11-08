# S43 explicit-definition requirement addendum

Attribution-ID: attr-satmaps-s43-explicit-definitions-20261003-001

Root review found row 85's shorter wording did not name all six required definitions. The S43 renewal build had not started; its clearance was paused before producer launch.

Row 85 now says:

> Before testing, define: what counts as a pivot; how far back to look; which momentum stocks qualify; when to check the price; how much listing history is needed; and what outcome and time period to measure. No detector, result, signal, or Telegram alert exists.

The six definition prompts are individually asserted in both the Python payload fixture and Lab renderer fixture. IPO and other stocks remain separate. The exact source quote remains in the existing source disclosure. No research definition, threshold, detector, signal, outcome, or result was supplied.

Verification: `tools/test_lab_display_payload.py` 7/7 PASS with Python 3.14; `node tools/test_lab_render.cjs` PASS; `node tools/test_setup_explanations.cjs` 5 fixtures PASS; `node tools/test_theme_analytics.cjs` PASS; affected JavaScript syntax checks PASS. The first Python attempt failed only because its new negative-claim assertion phrased list grammar as repeated “no”; that assertion was corrected to check the exact displayed sentence, and the full test then passed.

No build was run. The new source remains frozen pending root preflight/renewal clearance.

## Current source SHA-256

- `design/lab/queue.json`: `4A6FFBB2725FE06A29BFDAFB4CD13EDF7DAD7C8670607741AA4B94BB61635EF9`
- `tools/test_lab_display_payload.py`: `BFE7E9A3385E624EEAF7466346EFD5DD09A064BF6E8CACFD6FA7AA6DB6DD573B`
- `tools/test_lab_render.cjs`: `E129F1923350E4E80FEC6F71C79A89404FD7F4F7D8CED0F08389109CE21117E1`
