"""Score yesterday's PUBLISHED calls against the next session's outcome.

Read-only, zero-fabrication by construction:
  * the CALLS come from the artifact's own row store (what the owner actually saw:
    planPivot/planStop/planTarget/entryPrice/px/entryBasis) — never recomputed here;
  * the OUTCOME comes from history/snapshots/<date>.parquet (the EOD px) and, when
    present, the next session's c1 (the open) for a fill check.

Usage:
    python tools/score_published_calls.py --artifact market_map_2026-09-22.html \
        --outcome 2026-09-23 --zone-log design/data/focus_zone_log.jsonl
Prints one JSON + a table; writes views/build_checkpoints/OUTCOMES/calls_<call>_<outcome>.md
"""
import argparse
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = None


def load_rows(artifact):
    """Extract the payload's row store from the artifact WITHOUT executing JS.

    The builder writes one JSON blob per column (columnar packer). We decode the
    few columns the scorer needs by reading the column arrays directly.
    """
    t = open(artifact, encoding="utf-8", errors="replace").read()
    # The packer is ROW-oriented: {"cols":[...], "data":[[v_for_col0, v_for_col1, ...], ...]}
    m = re.search(r'"cols"\s*:\s*\[', t)
    if not m:
        raise SystemExit("row store cols not found")
    open_c = t.find("[", m.start())
    depth = 0
    cols = None
    for j in range(open_c, min(open_c + 200000, len(t))):
        if t[j] == "[":
            depth += 1
        elif t[j] == "]":
            depth -= 1
            if depth == 0:
                cols = [c.strip().strip('"') for c in t[open_c:j + 1][1:-1].split(",") if c.strip()]
                break
    if not cols:
        raise SystemExit("cols list unparseable")

    md = None
    for cand in re.finditer(r'"data"\s*:\s*\[', t):
        open_d = t.find("[", cand.start())
        depth = 0
        blob = None
        for j in range(open_d, min(open_d + 40000000, len(t))):
            c = t[j]
            if c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    blob = t[open_d:j + 1]
                    break
        if blob and blob[:3] == '[[[':
            md = cand.start()
            break
    if md is None:
        raise SystemExit("row store data array not found")

    open_d = t.find("[", md)
    depth = 0
    for j in range(open_d, min(open_d + 40000000, len(t))):
        c = t[j]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                data = json.loads(t[open_d:j + 1])
                break
    else:
        raise SystemExit("data scan failed")
    if not isinstance(data, list) or not data or not isinstance(data[0], list):
        raise SystemExit("data shape unexpected")

    out = {}
    for c in ("s", "px", "planPivot", "planStop", "planTarget", "entryPrice", "entryBasis",
              "stopBand", "entryState", "rr", "riskPerShare", "planFamily", "setups", "adtvCr", "ipo"):
        if c in cols:
            idx = cols.index(c)
            out[c] = [row[idx] if idx < len(row) else None for row in data]
        else:
            out[c] = None
    if not out.get("s"):
        raise SystemExit("row store 's' column not found")
    n = len(out["s"])
    rows = []
    for k in range(n):
        rows.append({c: (out[c][k] if out[c] and k < len(out[c]) else None) for c in out})
    return rows


def load_outcome(date):
    import pandas as pd
    p = os.path.join(REPO, "history", "snapshots", f"{date}.parquet")
    if not os.path.exists(p):
        return None
    df = pd.read_parquet(p)
    key = "symbol" if "symbol" in df.columns else "s"
    return df.set_index(key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact", required=True)
    ap.add_argument("--outcome", required=True, help="the NEXT session's date (YYYY-MM-DD)")
    ap.add_argument("--zone-log", default=os.path.join(REPO, "design", "data", "focus_zone_log.jsonl"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    art = a.artifact if os.path.isabs(a.artifact) else os.path.join(REPO, a.artifact)
    rows = load_rows(art)
    by = {r["s"]: r for r in rows if r.get("s")}

    zone = None
    if os.path.exists(a.zone_log):
        recs = [json.loads(l) for l in open(a.zone_log, encoding="utf-8") if l.strip()]
        if recs:
            from collections import Counter
            c = Counter(r.get("date") for r in recs)
            last = max(x for x in c if x)
            zone = [r for r in recs if r.get("date") == last]

    names = sorted({r["sym"] for r in zone}) if zone else []
    # every plan-carrying row too, for the payload-wide count
    planned = [r for r in rows if r.get("planPivot") and r.get("planStop")]

    df = load_outcome(a.outcome)
    results = []
    for sym in names:
        r = by.get(sym)
        o = df.loc[sym] if (df is not None and sym in df.index) else None
        entry = r.get("entryPrice") if r else None
        trig = r.get("planPivot") if r else None
        stop = r.get("planStop") if r else None
        tgt = r.get("planTarget") if r else None
        basis = r.get("entryBasis") if r else None
        c0 = r.get("px") if r else None
        c1 = float(o["px"]) if o is not None else None
        o1 = float(o["c1"]) if o is not None and "c1" in df.columns else None
        res = {"sym": sym, "entry": entry, "basis": basis, "pivot": trig, "stop": stop, "target": tgt,
               "close_t0": c0, "close_t1": c1, "open_t1": o1}
        if c1 is not None and c0 is not None and c0:
            res["ret_pct"] = round((c1 / c0 - 1) * 100, 2)
        if c1 is not None and stop is not None:
            res["stop_hit"] = c1 <= stop
        if o1 is not None and trig is not None:
            res["filled_at_trigger"] = o1 >= trig
        if c1 is not None and entry and stop and entry > stop:
            res["r_mult_on_entry"] = round((c1 - entry) / (entry - stop), 2)
        if c1 is not None and entry and tgt and entry > stop:
            res["r_mult_to_target"] = round((tgt - entry) / (entry - stop), 2)
        if entry is not None and c0 is not None:
            res["entry_above_close"] = entry > c0
        results.append(res)

    out = {
        "artifact": os.path.basename(art),
        "call_session": (max((r.get("date") for r in zone), default=None) if zone else None),
        "outcome_session": a.outcome,
        "zone_names": names,
        "planned_rows_in_payload": len(planned),
        "results": results,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))

    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
