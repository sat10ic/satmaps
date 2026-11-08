# DeepSeek brief UX-P0 (data truth + bugs, no new layout), 2026-11-05

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_uxp0`.
Read first: `design/UX_DIRECTOR_AUDIT_2026-11-05.md` (S2, S3, S5, S6), `web/tools/lane_ledger.py`, the lane decision producer that writes `design/data/decisions/decisions_<session>.json` (find it via grep "satmaps-lanes-decisions-1"), and `web/tools/refresh_all.py` (lane steps).

## Fix
1. **Unresolvable lane rows.** EP has 74 of 141 frozen decisions, and WASHOUT 9 of 19, with state UNRESOLVABLE and reason "entry/stop missing or the stop is not under the entry".
   - Find the root cause in the decision producer: missing trigger/stop fields, or a stop computed above the entry.
   - Fix it so every frozen row has entry > stop > 0, or the row is excluded with a stated reason before freezing.
   - Add tests on real-shaped fixtures.
   - Do NOT rewrite frozen rows. Append one correction note per affected lane, as the ledger's own correction convention allows.
2. **Decision days lost to failed nightlies.** 3 and 4 Nov have no decisions file. Make the lane freeze step run and commit its frozen file even if a later, unrelated nightly step fails. Keep the rollback for `web/public/data` only, and keep `design/data/decisions` append-only. Add a test, and make `lane_ledgers.json` list missing decision sessions.
3. **"15 setups off (need EXPANDING)" while the state is EXPANDING.** Find where the off-count/need label is computed (grep "setups off", "need EXPANDING"), fix the state comparison, and add a test.
4. **IPO "Expired" on top-ranked names (graph H4).** Find why near-buy-point IPOs show Expired, fix it, and add a test.
5. **LAB rung FAILED with paper N = 0.** The rung text must say where the failure came from: "FAILED · history study" vs "FAILED · live". Source field only, no layout change.

## Rules
- Product code allowed only in the files these fixes need, plus tests.
- No layout or visual redesign. No screen, panel or element removal.
- No git. Never read `.env`. Don't stop processes on ports 8181/4173/5197/5198.
- You may run single producer scripts for session 2026-11-04 to verify. Do not run the full nightly.
- Run the affected test files and report their counts.
- Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-uxp0-20261105-001`.
- Final message: root cause per item with file:line, tests, and before/after counts (unresolvable rows in a fresh dry-run freeze for 2026-11-04, off-count label).
