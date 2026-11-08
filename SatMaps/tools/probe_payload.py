"""Quick payload probe: stage distribution + lcPrior facts (G48 verify)."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
html = (HERE / "market_map_2026-09-18.html").read_text(encoding="utf-8")
marker = "const DATA = window.DATA = "
i = html.find(marker)
start = i + len(marker)
depth = 0
j = start
instr = False
esc = False
BS = chr(92)
while j < len(html):
    c = html[j]
    if instr:
        if esc:
            esc = False
        elif c == BS:
            esc = True
        elif c == '"':
            instr = False
    elif c == '"':
        instr = True
    else:
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                break
    j += 1

d = json.loads(html[start:j + 1])
print("session:", d.get("session"), "| schema:", d.get("schemaVersion"))
raw = d["rows"]
if isinstance(raw, dict) and "cols" in raw:
    rows = [dict(zip(raw["cols"], row)) for row in raw["data"]]
else:
    rows = raw
print("rows:", len(rows))
st = Counter((r.get("stage"), r.get("stagePrior")) for r in rows)
for k, v in st.most_common(10):
    print(k, v)
lc_sizes = [len(r["lcPrior"]["post"]) for r in rows if r.get("lcPrior") and r["lcPrior"].get("post")]
print("rows with lcPrior post:", len(lc_sizes), "| max post len:", max(lc_sizes) if lc_sizes else 0)
for want in ("breaking", "running", "played"):
    ex = next((r for r in rows if r.get("stagePrior") == want or r.get("stage") == want), None)
    if ex:
        print(want, "ex:", ex.get("sym"), "| stage:", ex.get("stage"), "| prior:", ex.get("stagePrior"),
              "| brk:", (ex.get("lcPrior") or {}).get("brk"), "| brkVol:", (ex.get("lcPrior") or {}).get("brkVol"))
if "--ace" in sys.argv:
    ace = next((r for r in rows if r.get("s") == "ACE"), None)
    if ace:
        print("ACE:", json.dumps({k: ace.get(k) for k in ("stage", "stagePrior", "baseHi", "baseLo", "lc", "lcPrior")}, default=str)[:500])
    else:
        print("ACE: not on map (not traded / not mapped)")
