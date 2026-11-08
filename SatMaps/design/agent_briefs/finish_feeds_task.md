You are FINISHING a job another coder started; it ran out of quota midway.

The original brief is design/agent_briefs/feeds_wire_brief.md. Read it in full first. Its file-ownership list and hard rules still apply exactly. NEVER read the .env file.

## Steps

1. For each of the brief's 8 items, run `git diff -- <file>` (read-only git only, no commits, no checkout, no stash) on the files that item owns. Decide whether the item is DONE, PARTIAL or NOT STARTED. Write that table to design/agent_briefs/finish_feeds_status.md.
2. Finish every PARTIAL and NOT STARTED item, with a regression test for each.
3. Fix the currently failing test web/tools/test_feed_alert_hygiene.py::test_nightly_w6_hook_is_after_snipes_before_ledger_and_notify_is_independent. Find the root cause; don't weaken the test.
4. Do NOT touch web/tools/test_w3_snipes.py, snipes.py, regime.py, snipe_ledger.py, cluster_radar.py, rs_quality.py, adr.py or edge_stats.py. Another agent is fixing those right now.

## Running tests

Use these exact executables:
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe

Command:
`<pytest> web/tools tools/feeds/test_feeds.py tools/test_dhan_token.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_oc`

The baseline is 652 passed, with 2 failures. One of those failures belongs to the other agent (test_w3_snipes exit dates), so ignore it.

## Final message

At most 300 words:
- the item status table (before and after);
- per fix: file:line and the test name;
- exact pytest counts;
- assumptions.
