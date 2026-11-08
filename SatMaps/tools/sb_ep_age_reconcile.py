"""Reconcile the two earnings-age fields the chip can see.

The §6.3 "E" glyph ages epEvent.filingSession against DATA.sessionDates.
The payload ALSO carries epEvent.sessionsSince. On this payload they disagree
by roughly 25 sessions, which is exactly the kind of contradiction that must be
understood before any freshness marker is trusted.

Prints, for every row where the E route fires, both ages side by side, plus the
feed's own newest filing date and its age. Whichever way this resolves, the
answer is measured here rather than assumed.

Usage: py tools/sb_ep_age_reconcile.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BLOB = HERE / ".sb_cache" / "payload_extract.json"


def main() -> int:
    data = json.loads(BLOB.read_text(encoding="utf-8"))
    rows = data["rows"]
    cols = rows["cols"]
    recs = rows["data"]
    idx = {c: i for i, c in enumerate(cols)}
    sd = data.get("sessionDates") or []
    n = len(sd)

    def g(r, k):
        j = idx.get(k)
        return r[j] if (j is not None and j < len(r)) else None

    print(f"session window: {sd[0]} .. {sd[-1]}  ({n} sessions)")

    pairs = []
    filed = Counter()
    for r in recs:
        ev = g(r, "epEvent")
        if not isinstance(ev, dict):
            continue
        fs = ev.get("filingSession")
        if not fs:
            continue
        fs = str(fs)
        filed[fs] += 1
        at = sd.index(fs) if fs in sd else -1
        derived = (n - 1 - at) if at >= 0 else None
        stated = ev.get("sessionsSince")
        pairs.append((g(r, "s"), fs, derived, stated))

    print(f"\nrows carrying an epEvent : {len(pairs)}")
    print(f"distinct filingSession   : {len(filed)}")
    print(f"newest filingSession     : {max(filed)}  ({filed[max(filed)]} rows)")
    print("filingSession spread, newest 8:")
    for d in sorted(filed, reverse=True)[:8]:
        at = sd.index(d) if d in sd else -1
        age = (n - 1 - at) if at >= 0 else None
        print(f"   {d}  rows {filed[d]:>4}   age-by-sessionDates {age}")

    print(f"\n== the 11 rows the 'E' route selects, both ages ==")
    print(f"  {'symbol':<14} {'filing':<12} {'age(sessionDates)':>17} {'sessionsSince':>14}")
    fires = 0
    for sym, fs, derived, stated in pairs:
        if derived is not None and derived <= 10:
            fires += 1
            print(f"  {str(sym):<14} {fs:<12} {derived:>17} {str(stated):>14}")

    print(f"\nrows where derived age <= 10 : {fires}")

    # Is sessionsSince simply a fixed offset, or genuinely different semantics?
    deltas = Counter()
    for sym, fs, derived, stated in pairs:
        if isinstance(stated, (int, float)) and derived is not None:
            deltas[int(stated) - derived] += 1
    print(f"\n== (sessionsSince - age_from_filingSession) distribution ==")
    for d, c in deltas.most_common(10):
        print(f"   delta {d:>4} : {c}")

    print("\n== interpretation inputs ==")
    stale_days = (max(filed) and None)
    print(f"  The feed's own newest filing is {max(filed)}.")
    print(f"  If age is computed from filingSession, that filing is "
          f"{n - 1 - (sd.index(max(filed)) if max(filed) in sd else -1)} sessions old.")
    print(f"  sessionsSince for those same rows reports "
          f"{[s for _, f, _, s in pairs if f == max(filed)][:4]} ...")
    print("  A constant offset means sessionsSince is measured from a different")
    print("  origin (likely the feed's own generation date, not the session);")
    print("  a scattered offset means one of the two fields is unreliable.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
