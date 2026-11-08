"""Guard (runs last in web/tools): the suite must not write the real web/public/data or the feed / decision / archive state under design/data.

conftest.py takes the snapshot at session start (see real_data_guard.py); this test lists what changed since. Every writer a test calls must
point at tmp_path (summarize(..., write=False), tmp out paths, monkeypatched SUMMARY_PATH / DATA).
"""
import real_data_guard as G


def test_real_data_is_unchanged_by_the_suite():
    changed = G.changed_since_snapshot()
    assert not changed, f"tests wrote real data (point the writer at tmp_path): {changed[:20]}"
