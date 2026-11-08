# PE review fixes resume

Attribution-ID: attr-satmaps-terra-pe-review-resume-20261101-001

Model identity: gpt-6.1-terra; host: Codex desktop subagent; identity basis: host_verified (parent dispatch configuration). Parent owns the shared work ledger and review gate.

The paused work already implemented the seven review items across `web/tools/pe_survival.py`, the sizing call sites in `web/tools/snipes.py` and `web/tools/build_setups.py`, and `web/tools/teachers/`. This resume independently tested those changes and edited `web/tools/pe_survival.py`, `web/tools/teachers/dispatcher.py`, `web/tools/test_pe_survival.py`, and `web/tools/test_teachers_review_fixes.py`. The requested rebuild wrote `web/public/data/teachers.json`, `web/public/data/decisions.json`, and `design/data/decisions/2026-10-30.jsonl`.

Resume changes: use the manual positions loader without broker credentials; refuse historical sizing without an as-of position book and refuse unavailable or invalid positions files; include unknown results dates in same-theme risk; normalize pending symbols before replacement; clip injected OHLC and delivery frames at the requested session; grade fourth-or-later breakout bases rather than veto them; exclude missing rule checks from passed evidence.

Sizing examples: exhausted RC on the review's example changes 127 to 0 shares. With RC 30,000 and 2,500 existing same-theme stop-risk, the 10% cap leaves 500 headroom instead of 3,000. A 3,000 cap with 1,500 same-date and 500 unknown-date existing risk leaves 1,000 rather than 1,500. These are the authorized review corrections; ULTRA_HIGH remains 2% risk, 12% heat, 8 positions.

Verification: Python 3.14 executable specified in the handoff; `pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_terra_resume` on `test_teachers.py`, `test_teachers_r2.py`, `test_teachers_r3.py`, `test_teachers_review_fixes.py`, `test_decisions.py`, `test_pe_survival.py`, `test_w3_snipes.py`, `test_build_setups_ipo.py`, and `test_refresh_w2.py`: 289 passed, two warnings about missing 2025 and unverified 2027 NSE holiday calendars, 120.60 seconds. Some final theme edits occurred during that run; rerun of `test_pe_survival.py` and `test_teachers_review_fixes.py` with basetemp `_pyt_terra_resume2`: 55 passed in 51.84 seconds.

`python web/tools/teachers/dispatcher.py --session 2026-10-30`: CHOPPY / FAILED_RALLY, 1,458 stocks, 145 fired rows. Teacher counts before → after: MANAS 2 → 2; SAKATA_DALTON 108 → 113; CHHIRAG 12 → 14; UMANG 16 → 16. `python web/tools/decisions.py --session 2026-10-30`: OK, 560 rows, 389 subjects, 10 actionable, 267 suitable, 10 sized.

Limitations: the current manual positions file has no historical snapshot of quantities or stops; historical sizing refuses instead of reconstructing it. The current file's completeness and freshness are owner inputs. No full nightly, live broker access, UI verification, or independent parent review was performed. The previously running nightly ended BUILD_DEGRADED and is not represented as green. Parent must review and record the shared ledger before marking the node done.
