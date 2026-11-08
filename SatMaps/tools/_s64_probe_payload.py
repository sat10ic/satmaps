#!/usr/bin/env python3
"""scratch probe: payload columns + usable focus-zone names for S-64 fixtures."""
import json
import sys

BS = chr(92)


def payload(path):
    text = open(path, encoding="utf-8").read()
    marker = text.find("const DATA = window.DATA = ")
    start = text.find("{", marker if marker >= 0 else text.find("window.DATA = "))
    depth = 0
    instr = False
    esc = False
    end = -1
    for i in range(start, len(text)):
        ch = text[i]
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
                    end = i + 1
                    break
    return json.loads(text[start:end])


data = payload(sys.argv[1] if len(sys.argv) > 1 else "market_map_2026-10-01.html")
print("session", data.get("session"))
cols = data["rows"]["cols"]
print("cols:", cols)
by = {r[cols.index("s")]: dict(zip(cols, r)) for r in data["rows"]["data"]}
fz = (data.get("fzZone") or {}).get("names") or []
print("fz count", len(fz), fz[:12])
n = 0
shown = 0
for s in fz:
    r = by.get(s) or {}
    if (isinstance(r.get("planPivot"), (int, float)) and isinstance(r.get("planStop"), (int, float))
            and isinstance(r.get("atrp20"), (int, float)) and r.get("px")):
        n += 1
        if shown < 8:
            shown += 1
            keep = {k: r.get(k) for k in ("px", "atrp20", "adr20", "planPivot", "planStop",
                                          "planTarget", "setup", "st", "fam", "tag", "ind")
                    if k in r}
            print(s, keep)
print("usable fz names with plans:", n)
