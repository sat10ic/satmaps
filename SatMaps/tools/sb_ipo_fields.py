"""How does the payload identify new listings and recent-results names?

Inspects the IPO identity / listing fields and the earnings-feed (epEvent / epCatalyst)
fields for the eight short-history symbols, then reports which fields the CARD renderer
actually consumes.

Usage: py -3.12 tools/sb_ipo_fields.py
"""
import json
import pathlib
import sys

ART = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "market_map_preview_signal.html")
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

CASES = ["HEGAM", "CENTEXT-RE", "HEROMOTORS", "JSIPL", "SSRETAIL", "SONA",
         "AGASTYAEN", "PARIN"]

LISTING_FIELDS = [c for c in cols if c.lower() in (
    "ipo", "ipoorigin", "ipoidentitystate", "firstseenat", "issueprice",
    "listingdayclose", "listed", "hist", "ipobase", "epcatalyst", "epevent")]
print("listing / event fields present as columns:")
for c in LISTING_FIELDS:
    print(f"  {c}")

print("\n" + "=" * 100)
print(f"{'symbol':<13}{'ipo':<6}{'origin':<11}{'identity':<13}{'listed':<12}{'hist':>5}  epEvent.type / filing")
print("=" * 100)
for sym in CASES:
    r = next((x for x in data if str(x[xi["s"]]).upper() == sym), None)
    if r is None:
        print(f"{sym:<13}NOT IN PAYLOAD")
        continue
    g = lambda k: r[xi[k]] if k in xi else None
    ev = g("epEvent") or {}
    etype = ev.get("type") if isinstance(ev, dict) else None
    filing = ev.get("filingSession") if isinstance(ev, dict) else None
    print(f"{sym:<13}{str(g('ipo')):<6}{str(g('ipoOrigin')):<11}{str(g('ipoIdentityState')):<13}"
          f"{str(g('listed')):<12}{str(g('hist')):>5}  {etype} / {filing}")

print("\n=== the same fields for a normal long-listed name, for contrast ===")
for sym in ("COFORGE", "WELCORP"):
    r = next((x for x in data if str(x[xi["s"]]).upper() == sym), None)
    if r:
        g = lambda k: r[xi[k]] if k in xi else None
        print(f"  {sym:<12} ipo={g('ipo')} origin={g('ipoOrigin')} identity={g('ipoIdentityState')} "
              f"listed={g('listed')} hist={g('hist')} epEvent={(g('epEvent') or {}).get('type') if isinstance(g('epEvent'), dict) else None}")

print("\n=== how many rows in the universe are flagged each way ===")
n_ipo = sum(1 for r in data if r[xi["ipo"]] is True)
print(f"  ipo == True                       : {n_ipo}")
origins = {}
for r in data:
    v = r[xi["ipoOrigin"]] if "ipoOrigin" in xi else None
    origins[str(v)] = origins.get(str(v), 0) + 1
print(f"  ipoOrigin distribution            : {origins}")
states = {}
for r in data:
    v = r[xi["ipoIdentityState"]] if "ipoIdentityState" in xi else None
    states[str(v)] = states.get(str(v), 0) + 1
print(f"  ipoIdentityState distribution     : {states}")
with_ev = sum(1 for r in data if isinstance(r[xi["epEvent"]], dict) and r[xi["epEvent"]])
print(f"  rows carrying an epEvent dict     : {with_ev}")
with_cat = sum(1 for r in data if isinstance(r[xi["epCatalyst"]], dict) and r[xi["epCatalyst"]])
print(f"  rows carrying an epCatalyst dict  : {with_cat}")

# very recent listings by age
print("\n=== newest listings by session count (hist), planner-relevant ===")
rows_sorted = sorted((r for r in data if isinstance(r[xi["hist"]], (int, float))),
                     key=lambda r: r[xi["hist"]])
for r in rows_sorted[:20]:
    g = lambda k: r[xi[k]] if k in xi else None
    ev = g("epEvent") or {}
    print(f"  {str(g('s')):<13} hist={int(g('hist')):>4} listed={str(g('listed')):<12} "
          f"ipo={str(g('ipo')):<6} origin={str(g('ipoOrigin')):<10} "
          f"identity={str(g('ipoIdentityState')):<12} setup={g('setups')}")
