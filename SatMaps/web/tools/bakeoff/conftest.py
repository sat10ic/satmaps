"""Archived bake-off entries: never collected.

`dsclaude/test_event_guard.py` and `grok/test_event_guard.py` share a basename, which makes pytest abort the whole run with
"import file mismatch" unless the directory is ignored. These are archived, frozen entries (the live code is web/tools/);
they are kept in place, not deleted or moved, and skipped by the collector here.
"""

collect_ignore_glob = ["*/test_*.py"]
