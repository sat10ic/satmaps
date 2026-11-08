# -*- coding: utf-8 -*-
"""F3 fixtures — absurd targets are nulled, a normal target is kept.

TATAINVEST: target 11,847 vs pivot 750.5 is 15.8× the pivot → null.
ROLEXRINGS: target 1,349.9 vs pivot 181 is 7.5× → null.
A normal case: target 1.3× the pivot with rr 2.1 → kept.
A corporate-action session inside the lookback nulls even a modest target.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_theme_matrix as b  # noqa: E402

CHECKS = 0
FAILURES = []


def check(name, ok, detail=""):
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  |  {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def test_multiples():
    tgt, why, hits = b.guard_absurd_target(11847, 750.5, 700, 682.25, None)
    check("TATAINVEST 11847 / 750.5 (15.8×) is null", tgt is None and "multiple" in hits, f"tgt={tgt} hits={hits} why={why}")
    tgt, why, hits = b.guard_absurd_target(1349.9, 181, 160, 172.5, None)
    check("ROLEXRINGS 1349.9 / 181 (7.5×) is null", tgt is None and "multiple" in hits, f"tgt={tgt} hits={hits}")
    # pivot 100, target 130 (1.3×), stop 85.714 → risk 14.286, rr = 30/14.286 = 2.10
    tgt, why, hits = b.guard_absurd_target(130, 100, 85.714, 99, None)
    check("normal 1.3× pivot at 2.1R is kept", tgt == 130 and not hits and why is None, f"tgt={tgt} hits={hits} why={why}")


def test_rr_only():
    # target 190 vs pivot 100 is 1.9× (under 2.5) but rr = (190-100)/(100-90) = 9 > 8
    tgt, why, hits = b.guard_absurd_target(190, 100, 90, 95, None)
    check("rr 9 with a 1.9× target is null for rr, not the multiple",
          tgt is None and hits == {"rr"}, f"hits={hits} why={why}")


def test_corporate_action():
    # 10 sessions. Session index 5: open 40, PREV_CLOSE 100 (ratio 0.40), prior close 102.
    # Prior-close gap |100-102|/102 = 1.96% is NOT > 5%, so this one must NOT flag.
    # Session index 6: open 40, PREV_CLOSE 100, prior close 80 → |100-80|/80 = 25% > 5% AND ratio 0.40.
    n = 10
    opens = [100.0] * n
    prevs = [100.0] * n
    closes = [100.0] * n
    dates = [dt.date(2026, 9, 1) + dt.timedelta(days=i) for i in range(n)]
    opens[5] = 40.0
    prevs[5] = 100.0
    closes[4] = 102.0
    quiet = b.corporate_action_suspect(opens, prevs, closes, dates, lookback=252)
    check("open/prev 0.40 without a >5% PREV_CLOSE gap is not a suspect", quiet is None, str(quiet))
    opens[6] = 40.0
    prevs[6] = 100.0
    closes[5] = 80.0
    found = b.corporate_action_suspect(opens, prevs, closes, dates, lookback=252)
    check("open/prev 0.40 AND PREV_CLOSE 25% off the prior close is a suspect",
          found is not None and found["date"] == "2026-09-07" and abs(found["ratio"] - 0.4) < 1e-9, str(found))
    tgt, why, hits = b.guard_absurd_target(130, 100, 90, 99, found)
    check("a suspect inside the lookback nulls a normal-sized target",
          tgt is None and "ca" in hits and why and "2026-09-07" in why, f"why={why} hits={hits}")


if __name__ == "__main__":
    test_multiples()
    test_rr_only()
    test_corporate_action()
    print("")
    if FAILURES:
        print(f"RECEIPT: {CHECKS - len(FAILURES)} passed, {len(FAILURES)} failed")
        sys.exit(1)
    print(f"RECEIPT: {CHECKS} passed, 0 failed")
