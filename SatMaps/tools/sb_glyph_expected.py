"""Mirror the §6.3 chip-glyph logic in Python and count what it selects.

This is a check on the JavaScript in ui/js/app.js chip(): the same predicate,
run against the shipped payload, so the rendered result is known before the
12-minute artifact build. If this disagrees with the DOM counts after the
build, the JS and this mirror have diverged and one of them is wrong.

It also answers a question the build log cannot: the "E" route fires for any
filing <= 10 sessions old. If the earnings feed is stale, that test can still
pass for a filing that is 10 sessions old against a 5-session-old feed, and an
"E" would claim freshness the feed does not have. Counted here explicitly.

Usage: py tools/sb_glyph_expected.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BLOB = HERE / ".sb_cache" / "payload_extract.json"

EP_TOKENS = {"EP", "DAY1_EP", "DELAYED_EP"}


def is_ep(setups) -> bool:
    if not isinstance(setups, list):
        return False
    for f in setups:
        x = str(f or "").upper()
        if x in EP_TOKENS or x.startswith("EP_"):
            return True
    return False


def main() -> int:
    if not BLOB.is_file():
        print(f"FAIL: {BLOB} missing - run tools/sb_payload_extract.py first.")
        return 2
    data = json.loads(BLOB.read_text(encoding="utf-8"))
    rows = data["rows"]
    cols = rows["cols"]
    recs = rows["data"]
    idx = {c: i for i, c in enumerate(cols)}
    sd = data.get("sessionDates") or []
    n_sess = len(sd)
    latest = sd[-1] if sd else None

    def g(r, k):
        j = idx.get(k)
        return r[j] if (j is not None and j < len(r)) else None

    c_ep = c_setup = c_ipo = c_e_recent = c_e_ep = 0
    ep_e = []
    e_only_stale = []
    dist_ep = Counter()
    dist_setup = Counter()

    for r in recs:
        sym = g(r, "s")
        setups = g(r, "setups")
        ep = is_ep(setups)

        # ---- E route, exactly as the JS computes it ----
        ev = g(r, "epEvent")
        e_age = None
        if isinstance(ev, dict) and ev.get("filingSession"):
            fs = str(ev["filingSession"])
            at = sd.index(fs) if fs in sd else -1
            e_age = (n_sess - 1 - at) if at >= 0 else None
        e_recent = e_age is not None and e_age <= 10
        e_for_pair = e_age is not None and ep

        # ---- IPO route ----
        ipo = bool(g(r, "ipo"))
        listed = g(r, "listed")
        ipo_ok = False
        if ipo and listed and sd and str(listed) >= sd[0]:
            i = next((k for k, d in enumerate(sd) if d >= str(listed)), -1)
            age = (n_sess - i) if i >= 0 else None
            ipo_ok = age is not None and age <= 60

        # ---- assemble with the spec's priority + max 2 ----
        order = []
        if ep:
            order.append("ep"); c_ep += 1
            dist_ep[",".join(setups) if isinstance(setups, list) else ""] += 1
        if ipo_ok:
            order.append("ipo"); c_ipo += 1
        if e_recent or e_for_pair:
            order.append("e")
            if e_recent:
                c_e_recent += 1
        if not ep and isinstance(setups, list) and setups:
            order.append("setup"); c_setup += 1
            dist_setup[",".join(setups)] += 1
        picked = order[:2]
        if picked == ["ep", "e"]:
            ep_e.append(sym)
        if "e" in picked and e_recent:
            e_only_stale.append((sym, e_age))

    print(f"rows total : {len(recs)}")
    print(f"last session {latest}, {n_sess} sessions in window\n")
    print("== what the chip logic selects ==")
    print(f"  EP glyph (filled)        : {c_ep}")
    print(f"  IPO glyph                : {c_ipo}")
    print(f"  E glyph, filing <=10 sess: {c_e_recent}")
    print(f"  E glyph, EP-pair clause  : see EP.E below")
    print(f"  square glyph (other setup): {c_setup}")
    print(f"  EP.E pairs rendered      : {len(ep_e)}  {ep_e[:10]}")

    print(f"\n== EP family composition ({len(dist_ep)} distinct setup strings) ==")
    for k, n in dist_ep.most_common(12):
        print(f"  {n:>4}  {k[:60]}")

    print(f"\n== square-glyph composition (top 12 of {len(dist_setup)}) ==")
    for k, n in dist_setup.most_common(12):
        print(f"  {n:>4}  {k[:60]}")

    print("\n== STALENESS CHECK on the E route ==")
    if not e_only_stale:
        print("  no row currently clears the <=10-session E test.")
        print("  -> the 'E' glyph will render 0 times on this payload.")
    else:
        ages = sorted(a for _, a in e_only_stale)
        print(f"  {len(e_only_stale)} rows clear the <=10-session test; "
              f"ages {ages[0]}..{ages[-1]} sessions")
        print("  NOTE these E glyphs assert the filing is recent; confirm the feed's")
        print("  own age before trusting the marker. Sample:")
        for s, a in e_only_stale[:10]:
            print(f"    {s:<14} filing age {a} sessions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
