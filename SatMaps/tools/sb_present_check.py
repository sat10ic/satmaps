"""Are the reference tool's pattern-flagged symbols present in OUR payload, and if so
what did our own pipeline conclude about each?

Checks RAW ROW -> setup membership -> plan family/levels -> gate/level state, for the
names shown in the external pattern-scanner screenshots.

Usage: py -3.12 tools/sb_present_check.py SYM1 SYM2 ...
"""
import json
import pathlib
import sys

SYMS = [s.upper() for s in sys.argv[1:]] or [
    "NAZARA", "LLOYDSENT", "RAYMONDR", "HBLENGINE", "RAMRAT", "TATVA",
    "GHCLTEXTIL", "GESHIP", "RPTECH", "DLF", "ONESOURCE",
]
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
byname = {str(r[xi["s"]]).upper(): r for r in data}
g = lambda r, k: r[xi[k]] if k in xi else None

print(f"payload session {D.get('session')}  rows {len(data)}")
print("=" * 108)
print(f"{'symbol':<12}{'in payload':<11}{'px':>9}{'c':>8}{'c21':>8}{'rvol20':>8}{'adtvCr':>9}"
      f"  {'setups':<28}{'planFamily':<13}{'hazards'}")
print("=" * 108)
missing = []
for sym in SYMS:
    r = byname.get(sym)
    if r is None:
        missing.append(sym)
        print(f"{sym:<12}{'NO':<11}")
        continue
    print(f"{sym:<12}{'yes':<11}{str(g(r,'px')):>9}{str(g(r,'c')):>8}{str(g(r,'c21')):>8}"
          f"{str(g(r,'rvol20')):>8}{str(g(r,'adtvCr')):>9}  "
          f"{str(g(r,'setups'))[:27]:<28}{str(g(r,'planFamily')):<13}{g(r,'hazards')}")

print(f"\nnot in our payload at all ({len(missing)}): {missing}")

print("\n=== detail for the ones we DO have ===")
for sym in SYMS:
    r = byname.get(sym)
    if r is None:
        continue
    print(f"\n{sym}:")
    for k in ("px", "c", "c5", "c21", "c63", "rvol20", "adtvCr", "rs63Pctile", "rs20Pctile",
              "setups", "planFamily", "planPivot", "planStop", "planTarget", "rrShortfall",
              "entryStyle", "confidence", "qScore", "hazards", "series", "isT2T", "circuit",
              "above20", "above50", "above200", "dist52Hi", "stage", "rmv", "tight",
              "grpBurst", "epEvent"):
        if k in xi:
            v = g(r, k)
            if isinstance(v, dict):
                v = {kk: v.get(kk) for kk in list(v)[:6]}
            print(f"    {k:12} = {v}")

# does the payload have a volatility-contraction style detector at all?
print("\n=== do we have a contraction / squeeze detector? (rmv = the tightness field) ===")
has_rmv = [r for r in data if isinstance(g(r, "rmv"), (int, float))]
print(f"  rows with an rmv value      : {len(has_rmv)}")
tight = [r for r in has_rmv if g(r, "tight") is True]
print(f"  rows flagged tight          : {len(tight)}")
vals = sorted(g(r, "rmv") for r in has_rmv)
if vals:
    print(f"  rmv range                   : {vals[0]:.1f} .. {vals[-1]:.1f} (median {vals[len(vals)//2]:.1f})")
print("  setup tags present in the universe that describe a base/contraction:")
from collections import Counter
c = Counter()
for r in data:
    for s in (g(r, "setups") or []):
        c[s] += 1
for k, v in c.most_common(20):
    print(f"    {k:<22} {v}")
