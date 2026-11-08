WAVE 2c: J Law fixes, a results-history backfill, and UI polish.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_w2d --ignore=web/tools/bakeoff`.

## Hard rules

- Edit ONLY these files:
  - web/tools/jlaw_edges.py and test_jlaw_edges.py
  - tools/testlab/study_jlaw.py
  - tools/feeds/results_nse.py (plus its tests) and tools/feeds/announcements.py if the backfill needs it
  - web/src/views/today/edge/ArchPanel.tsx, web/src/views/command/OtherSetups.tsx, web/src/lib/archetypes.ts
- Another agent is editing refresh_all.py, focus_rank.py, shared_selection.py and build_setups.py right now. Don't touch them.
- No git. Never read .env.
- Network calls are allowed ONLY to nseindia.com, through the existing tools/feeds/nse_http.py client. Use its polite rate limiting and retries. Never bypass bot checks: if NSE blocks, stop and report.
- Never run the edge study's `--final` or any outcome computation. The owner runs tests last.
- Sanity-check every count and say plainly if one looks implausible.

## Items

1. **study_jlaw.py: real opens.** The UR replay builds bars with open = close because the panel has no opens. That breaks the reclaim rule's "close > open". Load real OPEN_PRICE from the bhavcopy:
   - via web/tools/bhav_store.rows(), whose `o` field is OPEN_PRICE;
   - or via the chartforge parquet store at C:\Users\satta\Downloads\koreanguy\chartforge\data\daily, if it has an open column. Prefer this if it's faster.

   Re-run `--dry-run` only and report the new per-cell event counts.
2. **jlaw_edges.confluence: weekly pivot.** The weekly pivot level must count as a floor. LEMONTREE on 10-26 has weekly pivotHit = true but a stack count of 1. Add a test and regenerate web/public/data/jlaw_edges.json.
3. **Results history backfill, 2021-06 to 2025-11.** The sympathy and burst-on-results cells have almost no data, because the results feed starts at 2025-12.
   - Extend tools/feeds/results_nse.py, or the announcements fetcher, to backfill NSE corporate-announcement / board-meeting "Financial Results" history for that range, in monthly chunks.
   - Write it to the same merged file format. Keep the timing field (After/During/Pre/Holiday/Unknown) using the same rules.
   - Make it resumable and idempotent.
   - Report rows per year.
   - Then re-run the study `--dry-run` and report how many sympathy and burst-on-results events now exist per cell.
4. **UI polish:**
   - (a) In ArchPanel and OtherSetups, every UNTESTED archetype status labelled READY / TRIGGER_READY displays as **"ARMED · UNTESTED"**, styled as an outline, not a filled solid. It must not look like a buy signal. Only the PROVEN leader-pullback ACT may ever look like a buy.
   - (b) Cap the displayed R: any verdict R above 10 shows as "10R+". This may already be done; check.
   - (c) For STALK candidates whose price is already more than 2% above the trigger price, show "price already above the trigger: wait for a new setup" instead of the stale trigger.

   Then run `npx tsc --noEmit -p .` and `npm run check` in SatMaps/web.
5. **Work log.** Append ONE JSON line to design/MODEL_WORK_LOG.jsonl summarising the J Law build, wave 2 backend and this wave, with Attribution-ID attr-satmaps-wave2c-20261026-001. Append only; never rewrite the file.

## Final reply

At most 300 words:
- per item: file:line and test;
- dry-run counts before vs after;
- backfill rows per year;
- tsc/check results;
- anything implausible.
