"""Measure the as-of date of every dated source in the artifact, against the session.

Answers "why are breadth metrics and others outdated" with numbers rather than a guess,
and records the earliest stale source per metric.

Usage: py -3.12 tools/sb_freshness.py [artifact.html]
"""
import json
import pathlib
import sys

ART = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "market_map_preview_signal.html")
ANCHOR = "const DATA = window.DATA = "
src = ART.read_text(encoding="utf-8")
i = src.index(ANCHOR) + len(ANCHOR)
d, instr, esc, j = 0, False, False, i
while j < len(src):
    ch = src[j]
    if instr:
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            instr = False
    else:
        if ch == '"':
            instr = True
        elif ch == "{":
            d += 1
        elif ch == "}":
            d -= 1
            if d == 0:
                j += 1
                break
    j += 1

D = json.loads(src[i:j])
session = D.get("session")
sdates = D.get("sessionDates") or []


def idx(dt):
    try:
        return sdates.index(str(dt))
    except ValueError:
        return None


def age(dt):
    k = idx(dt)
    if k is None or not sdates:
        return None
    return len(sdates) - 1 - k


print("=" * 96)
print(f"BUILD SESSION: {session}   (sessionDates ends at {sdates[-1] if sdates else '?'})")
print("=" * 96)

rows = [
    ("breadth", "DATA.breadth.dates[-1]"),
]
b = D.get("breadth") or {}
bd = b.get("dates") or []
print("\n--- BREADTH ---")
print(f"  DATA.breadth.dates        : {len(bd)} entries, last = {bd[-1] if bd else '?'}   age = {age(bd[-1]) if bd else '?'} sessions")
for k in ("mbiDays", "regime"):
    pass

mbi = D.get("mbiDays") or []
print(f"  DATA.mbiDays              : {len(mbi)} entries, last date = {mbi[-1].get('date') if mbi else '?'}   age = {age(mbi[-1].get('date')) if mbi else '?'} sessions")

reg = D.get("regime") or {}
rs = reg.get("regimeSeries") or reg.get("series") or []
print(f"  DATA.regime keys          : {sorted(reg.keys())[:12]}")
for key in ("asOf", "date", "session", "lastDate"):
    if key in reg:
        print(f"  DATA.regime.{key:<10}      : {reg[key]}   age = {age(reg[key])} sessions")

print("\n--- TRACK RECORD ---")
tr = D.get("trackRecord") or {}
for key in ("session_end", "generated_at", "generatedAt", "recordSessionEnd", "asOf"):
    if key in tr:
        print(f"  trackRecord.{key:<16}: {tr[key]}   age = {age(tr[key])}")

print("\n--- SURVEILLANCE / INTEL ---")
intel = D.get("intel") or {}
meta = intel.get("meta") or {}
if meta:
    print(f"  intel.meta.as_of         : {meta.get('as_of')}   age = {age(meta.get('as_of'))} sessions")
    print(f"  intel.meta.status        : {meta.get('status')}")
else:
    print("  intel.meta               : ABSENT")
print(f"  intel.surveillance rows  : {len(intel.get('surveillance') or {})}")

print("\n--- IPO ---")
ir = D.get("ipoRadar") or {}
print(f"  ipoRadar.session         : {ir.get('session')}")
print(f"  ipoRadar.fresh           : {len(ir.get('fresh') or [])} names, newest listed = "
      f"{max((f.get('listed') or '' for f in (ir.get('fresh') or [])), default='?')}")
ident = D.get("ipoIdentity") or {}
if ident:
    print(f"  ipoIdentity keys         : {sorted(ident.keys())[:10]}")

print("\n--- EVENTS ---")
evs = []
for r in D["rows"]["data"]:
    e = r[D["rows"]["cols"].index("epEvent")] if "epEvent" in D["rows"]["cols"] else None
    if isinstance(e, dict) and e.get("filingSession"):
        evs.append(e["filingSession"])
if evs:
    evs.sort()
    print(f"  epEvent.filingSession    : {len(evs)} events, {evs[0]} .. {evs[-1]}   age of newest = {age(evs[-1])} sessions")

print("\n--- OTHER DATED SERIES ---")
for name in ("replay", "outcomes", "callScore", "breadth", "analogs"):
    v = D.get(name)
    if isinstance(v, dict):
        dts = [str(x) for x in v.values() if isinstance(x, str) and len(x) == 10 and x[4] == "-"]
        if dts:
            print(f"  DATA.{name:<10}: contains date-like strings, max = {max(dts)}")

print("\n" + "=" * 96)
print("SUMMARY — sessions behind the build session")
print("=" * 96)
behind = []
if bd:
    behind.append(("breadth.dates", age(bd[-1])))
if mbi:
    behind.append(("mbiDays", age(mbi[-1].get("date"))))
if meta:
    behind.append(("intel surveillance", age(meta.get("as_of"))))
if tr.get("session_end"):
    behind.append(("trackRecord", age(tr["session_end"])))
if evs:
    behind.append(("earnings feed (epEvent)", age(evs[-1])))
for k, v in behind:
    print(f"  {k:<28} {str(v):>4} sessions behind" if v is not None else f"  {k:<28}   n/a")
