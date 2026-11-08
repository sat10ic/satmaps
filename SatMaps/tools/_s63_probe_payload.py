#!/usr/bin/env python3
"""One-off probe: read the canonical payload and print fzZone + row fields."""
import json
import sys

p = open(sys.argv[1] if len(sys.argv) > 1 else "market_map_2026-10-01.html", encoding="utf-8").read()
i = p.find("const DATA = window.DATA = ")
start = p.find("{", i)
depth = 0
instr = False
esc = False
end = -1
BS = chr(92)
for j in range(start, len(p)):
    ch = p[j]
    if instr:
        if esc:
            esc = False
        elif ch == BS:
            esc = True
        elif ch == '"':
            instr = False
    else:
        if ch == '"':
            instr = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = j + 1
                break
d = json.loads(p[start:end])
print("session:", d["session"])
fz = d.get("fzZone", {})
print("fzZone:", {k: (v if not isinstance(v, list) else v[:8]) for k, v in fz.items()})
cols = d["rows"]["cols"]
print("cols:", cols)
# find focus-zone names in rows
names = set(fz.get("names", []))
rows = d["rows"]["data"]
sym_i = cols.index("s") if "s" in cols else 0
for r in rows:
    if r[sym_i] in names:
        print("row sample:", dict(zip(cols, r)))
        break
for key in ("planFamily", "setups", "px", "adr20", "atrp20", "baseHi", "baseLo"):
    print(key, "in cols:", key in cols)
