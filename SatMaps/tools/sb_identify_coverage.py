"""Coverage report for the two identification routes on the cards.

  Route A — new listing / IPO:  row.ipo, ipoOrigin, ipoIdentityState, listed, issuePrice,
            listingDayClose, firstSeenAt, ipoBase, plus DATA.ipoRadar lanes.
  Route B — recent results:     row.epEvent (feed join) and row.epCatalyst (the
            richer record the UI already reads for a badge).

Usage: py -3.12 tools/sb_identify_coverage.py
"""
import json
import pathlib
from collections import Counter

ART = pathlib.Path("market_map_preview_signal.html")
ANCHOR = "const DATA = window.DATA = "
src = ART.read_text(encoding="utf-8")
i = src.index(ANCHOR) + len(ANCHOR)
d = 0
instr = False
esc = False
j = i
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
cols = D["rows"]["cols"]
data = D["rows"]["data"]
xi = {c: n for n, c in enumerate(cols)}
g = lambda r, k: r[xi[k]] if k in xi else None

print("=" * 88)
print("ROUTE A — NEW LISTING / IPO")
print("=" * 88)
print(f"  row.ipo == True                 : {sum(1 for r in data if g(r,'ipo') is True)}")
print(f"  ipoOrigin values                : {dict(Counter(str(g(r,'ipoOrigin')) for r in data))}")
print(f"  ipoIdentityState values         : {dict(Counter(str(g(r,'ipoIdentityState')) for r in data))}")
print(f"  rows with a real listed date    : {sum(1 for r in data if str(g(r,'listed') or '').strip())}")
print(f"  rows with issuePrice            : {sum(1 for r in data if g(r,'issuePrice') is not None)}")
print(f"  rows with listingDayClose       : {sum(1 for r in data if g(r,'listingDayClose') is not None)}")
print(f"  rows with firstSeenAt           : {sum(1 for r in data if g(r,'firstSeenAt') is not None)}")
print(f"  rows with an ipoBase            : {sum(1 for r in data if g(r,'ipoBase') is not None)}")

ir = D.get("ipoRadar") or {}
if ir:
    lanes = ir.get("lanes") or {}
    print(f"\n  DATA.ipoRadar.windowSessions    : {ir.get('windowSessions')}")
    print(f"  DATA.ipoRadar.readyEnabled      : {ir.get('readyEnabled')}")
    print(f"  DATA.ipoRadar.fresh count       : {len(ir.get('fresh') or [])}")
    for lane, rows_ in (lanes.items() if isinstance(lanes, dict) else []):
        print(f"  lane {lane:<12} rows={len(rows_) if hasattr(rows_,'__len__') else rows_}")
    fresh = ir.get("fresh") or []
    if fresh:
        print(f"\n  fresh-listing sample (symbol, listed, ageSessions, stage, blockingReason):")
        for f in fresh[:10]:
            print(f"    {f.get('symbol'):<12} listed={str(f.get('listed')):<12} "
                  f"age={str(f.get('ageSessions')):<4} stage={str(f.get('stage')):<22} "
                  f"blocked={f.get('blockingReason')}")

print("\n" + "=" * 88)
print("ROUTE B — RECENT RESULTS")
print("=" * 88)
evs = [g(r, "epEvent") for r in data if isinstance(g(r, "epEvent"), dict) and g(r, "epEvent")]
cats = [g(r, "epCatalyst") for r in data if isinstance(g(r, "epCatalyst"), dict) and g(r, "epCatalyst")]
print(f"  rows with an epEvent            : {len(evs)}")
print(f"  rows with an epCatalyst         : {len(cats)}")
print(f"  epEvent.type values             : {dict(Counter(str(e.get('type')) for e in evs).most_common(10))}")
print(f"  epEvent.quality values          : {dict(Counter(str(e.get('quality')) for e in evs).most_common(8))}")
print(f"  epEvent.filingSession range     : "
      f"{min((str(e.get('filingSession')) for e in evs if e.get('filingSession')), default=None)} .. "
      f"{max((str(e.get('filingSession')) for e in evs if e.get('filingSession')), default=None)}")
print(f"  epCatalyst.type values          : {dict(Counter(str(c.get('type')) for c in cats))}")
print(f"  epCatalyst.period values        : {dict(Counter(str(c.get('period')) for c in cats))}")

# how recent, relative to the payload session?
sess = str(D.get("session"))
recent = [e for e in evs if str(e.get("filingSession") or "") == sess]
print(f"\n  epEvents filed ON the payload session ({sess}): {len(recent)}")
for e in recent[:12]:
    print(f"    {str(e.get('symbol') or e.get('s')):<12} type={str(e.get('type')):<18} "
          f"quality={str(e.get('quality')):<8} epsYoy={e.get('epsYoy')} revYoy={e.get('revYoy')}")

print("\n=== what the CARD actually renders for each route ===")
print("  IPO     : chip className gains 'ipo', and the ticker gets a trailing '*' (app.js:1757, :1853/:1895)")
print("  RESULTS : chip className gains 'has-catalyst' (a SETUP/catalyst umbrella, not results-specific)")
print("            a 'RESULTS +ND DRIFT' label exists only on the badge/drawer path (app.js:6940-6949)")
print("  NEITHER the IPO identity fields nor epEvent are shown as a card stamp today.")
