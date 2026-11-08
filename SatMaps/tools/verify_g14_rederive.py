"""G14: independent second-route re-derivation of the builder's multi-window returns.

Samples 25 long-history (symbol, window) pairs from the live payload and re-derives
each return by chaining the raw exchange files' CLOSE/PREV_CLOSE per session — a
code path with nothing in common with the builder's changes-list compounding.
Corporate-action safe: bhavcopy's own PREV_CLOSE links adjusted closes.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BHAV = REPO / "data" / "bhavcopy"
sys.path.insert(0, str(REPO))

import pandas as pd

html = (REPO / "SatMaps" / "market_map_2026-09-17.html").read_text(encoding="utf-8")
i = html.find("const DATA = window.DATA = ")
start = i + len("const DATA = window.DATA = ")
depth = 0; j = start; instr = False; esc = False
while j < len(html):
    c = html[j]
    if instr:
        if esc: esc = False
        elif c == "\\": esc = True
        elif c == '"': instr = False
    else:
        if c == '"': instr = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: break
    j += 1
data = json.loads(html[start:j+1])

cols = data["rows"]["cols"]; idx = {c: k for k, c in enumerate(cols)}
sessions = data["sessionDates"]
windows = {"c5": 5, "c21": 21, "c63": 63}

rows = [dict(zip(cols, r)) for r in data["rows"]["data"]
        if r[idx["c5"]] is not None and (r[idx["hist"]] or 0) >= 130]
sample_rows = rows[-25:]
samples = [(r["s"], r[f], n) for r in sample_rows for f, n in windows.items()][:25]

_cache = {}
def session_row(sym, session):
    key = (session, sym)
    if key in _cache:
        return _cache[key]
    y, m, d = session.split("-")
    hit = None
    for p in (BHAV / f"sec_bhavdata_full_{d}{m}{y}.csv", BHAV / f"cm{d}{m}{y}bhav.csv"):
        if not p.exists():
            continue
        try:
            df = pd.read_csv(p, encoding="utf-8-sig")
            df.columns = [c.strip() for c in df.columns]
            df["SYMBOL"] = df["SYMBOL"].astype(str).str.strip().str.upper()
            hit_df = df.loc[df["SYMBOL"] == sym.upper(), ["CLOSE_PRICE", "PREV_CLOSE"]]
            if len(hit_df):
                hit = (float(hit_df["CLOSE_PRICE"].iloc[0]), float(hit_df["PREV_CLOSE"].iloc[0]))
            break
        except Exception:
            continue
    _cache[key] = hit
    return hit

checked = passed = 0
worst = 0.0
failures = []
unresolvable = 0
for sym, payload_val, n in samples:
    chain = sessions[-n:]
    factor = 1.0
    ok = True
    for b_sess in chain:
        rb = session_row(sym, b_sess)
        if not rb or rb[0] <= 0 or rb[1] <= 0:
            ok = False
            break
        # per-session return from the exchange's own adjusted prior close
        factor *= rb[0] / rb[1]
    if not ok:
        unresolvable += 1
        continue
    rederived = round((factor - 1.0) * 100, 2)
    checked += 1
    diff = abs(rederived - payload_val)
    worst = max(worst, diff)
    # 0.05pp tolerance: unrounded chain vs payload's 2dp rounding over 63 steps
    if diff > 0.05:
        failures.append(f"{sym} w{n}: rederived {rederived} vs payload {payload_val}")
    else:
        passed += 1

print(json.dumps({
    "samples_total": len(samples), "resolvable": checked, "passed": passed,
    "unresolvable": unresolvable, "worst_diff_pp": round(worst, 3),
    "failures": failures[:8],
}, indent=1))
sys.exit(0 if checked >= 20 and not failures else 1)
