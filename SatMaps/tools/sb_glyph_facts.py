"""Answer the exact questions the §6.3 glyph implementation depends on.

Proves, from the built payload, that:
  1. rows are dicts, not positional lists (the extractor's orientation guess
     is unreliable when record 0 is a list-like object).
  2. the EP family is detectable: planFamily == "EP" or a setups entry
     beginning "EP_".
  3. a row can be both EP and a fresh results event (the "EP·E" case) — and
     how many such rows exist.
  4. thin liquidity is detectable from adtvCr, and the spec's floor is
     identified from the code rather than assumed.
  5. hazards entries are strings (drives the '·' tooltip wording).

Usage: py tools/sb_glyph_facts.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BLOB = HERE / ".sb_cache" / "payload_extract.json"


def main() -> int:
    if not BLOB.is_file():
        print(f"FAIL: {BLOB} missing - run tools/sb_payload_extract.py first.")
        return 2
    data = json.loads(BLOB.read_text(encoding="utf-8"))
    rows = data["rows"]
    cols = rows["cols"]
    recs = rows["data"]
    print(f"records={len(recs)}  cols={len(cols)}")
    print(f"type(recs[0]) = {type(recs[0]).__name__}")

    # 1. orientation, settled by inspection not by guessing.
    if isinstance(recs[0], dict):
        def get(r, k):
            return r.get(k)
        print("ORIENTATION: dict-per-record (confirmed)")
    else:
        idx = {c: i for i, c in enumerate(cols)}
        first = recs[0]
        print(f"recs[0] is a list of len {len(first)}; cols len {len(cols)}")
        if len(first) != len(cols):
            print("FAIL: list length != cols length; cannot align safely.")
            return 1

        def get(r, k):
            j = idx.get(k)
            return r[j] if j is not None and j < len(r) else None
        print("ORIENTATION: positional list aligned to cols")

    has = lambda r, k: get(r, k) not in (None, "", [], {})

    # 2. EP family detection.
    ep_by_family = [r for r in recs if get(r, "planFamily") == "EP"]
    ep_by_setup = [r for r in recs
                   if isinstance(get(r, "setups"), list)
                   and any(str(s).startswith("EP_") for s in get(r, "setups"))]
    ep_ids = {get(r, "s") for r in ep_by_family} | {get(r, "s") for r in ep_by_setup}
    print(f"\n== EP family ==")
    print(f"  planFamily == 'EP'          : {len(ep_by_family)}")
    print(f"  any setups startswith 'EP_' : {len(ep_by_setup)}")
    print(f"  union (rows that get EP)    : {len(ep_ids)}")
    fam = Counter(str(get(r, "planFamily")) for r in recs if has(r, "planFamily"))
    print(f"  planFamily vocabulary       : {dict(fam)}")

    # 3. EP coinciding with a fresh results event -> the "EP·E" case.
    def ev_sessions_since(r):
        ev = get(r, "epEvent")
        if isinstance(ev, dict):
            v = ev.get("sessionsSince")
            return v if isinstance(v, (int, float)) else None
        return None

    overlap = [get(r, "s") for r in recs
               if get(r, "s") in ep_ids and (ev_sessions_since(r) or 99) <= 10]
    print(f"\n== EP coincide with results <=10 sessions (EP.E case) ==")
    print(f"  rows: {len(overlap)}  {overlap[:12]}")
    ss = Counter(ev_sessions_since(r) for r in recs if ev_sessions_since(r) is not None)
    print(f"  epEvent.sessionsSince distribution (top 12): {ss.most_common(12)}")

    # 4. thin liquidity.
    adtv = [get(r, "adtvCr") for r in recs if isinstance(get(r, "adtvCr"), (int, float))]
    adtv_sorted = sorted(adtv)
    print(f"\n== adtvCr (Rs Cr/day) ==")
    print(f"  non-null rows : {len(adtv)}")
    if adtv_sorted:
        def q(p):
            return adtv_sorted[min(len(adtv_sorted) - 1, int(p * len(adtv_sorted)))]
        print(f"  min {adtv_sorted[0]:.3f}  p1 {q(.01):.3f}  p5 {q(.05):.3f} "
              f"  median {q(.5):.3f}  p95 {q(.95):.3f}  max {adtv_sorted[-1]:.3f}")
        for floor in (1, 2, 3, 5, 10):
            n = sum(1 for a in adtv if a < floor)
            print(f"  rows below {floor:>2} Cr : {n:>5}  ({100.0*n/len(adtv):.1f}%)")
    print(f"  rows with adtvCr null (cannot judge -> no '·'): "
          f"{sum(1 for r in recs if not isinstance(get(r,'adtvCr'), (int, float)))}")

    # 5. hazards shape, and whether a LOW_LIQUIDITY hazard already marks thin rows.
    hz_types = Counter()
    for r in recs:
        h = get(r, "hazards")
        if isinstance(h, list):
            for x in h:
                hz_types[type(x).__name__] += 1
    print(f"\n== hazards element types: {dict(hz_types)} ==")
    lowliq = sum(1 for r in recs if isinstance(get(r, "hazards"), list)
                 and any("LIQ" in str(x) for x in get(r, "hazards")))
    print(f"  rows carrying a *LIQ* hazard: {lowliq}")

    # cross-check: is there an existing thin tag field the UI already uses?
    print("\n== existing 'thin' signalling already in payload ==")
    for k in ("thin", "wideBase", "volCaveat"):
        n = sum(1 for r in recs if get(r, k) is True)
        print(f"  {k} == True : {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
