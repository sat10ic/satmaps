#!/usr/bin/env python3
"""scratch probe 2: rows with plan levels; setups/stage shapes."""
import sys

sys.path.insert(0, "tools")
from _s64_probe_payload import payload  # noqa: E402

data = payload(sys.argv[1] if len(sys.argv) > 1 else "market_map_2026-10-01.html")
cols = data["rows"]["cols"]
rows = [dict(zip(cols, r)) for r in data["rows"]["data"]]
usable = [r for r in rows if isinstance(r.get("planPivot"), (int, float))
          and isinstance(r.get("planStop"), (int, float)) and r.get("planStop") < r.get("planPivot")
          and isinstance(r.get("atrp20"), (int, float)) and isinstance(r.get("px"), (int, float))]
print("rows with valid plan levels:", len(usable))
for r in usable[:10]:
    print(r["s"], "px", r["px"], "pivot", r["planPivot"], "stop", r["planStop"],
          "atrp20", r["atrp20"], "adr20", r.get("adr20"), "stage", r.get("stage"),
          "setups", r.get("setups"), "planFamily", r.get("planFamily"), "fz", r.get("fz"),
          "withheld?", r.get("planTarget"))
# check whether setups is a string or list
import json as _json
s = [r.get("setups") for r in usable[:5]]
print("setups sample:", _json.dumps(s))
print("stage sample:", [r.get("stage") for r in usable[:5]])
