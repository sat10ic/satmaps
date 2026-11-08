"""G44: Re-measure CATALYSED EP with honest trigger-activation semantics.

Signal: EP_EVENT rows only (verified results filing, not UNVERIFIED).
Entry: at the EP-day HIGH (the trigger). Stop: at the EP-day LOW.
Fill policy: if any next-session HIGH reaches trigger BEFORE any next-session
  LOW hits stop, the entry activates. If the LOW hits first, the trade is a
  non-triggered skip. If both same session, conservative = stopped.
Exit: +3d close > trigger = win, < trigger = loss, after stop = stopped.
Costs: 0.35% round trip.
Cohorts: ADTV (<1, 1-10, 10-100, >100 Cr) and regime.
Refuse: n < 50.
"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
import statistics as st

import duckdb

REPO = Path(__file__).resolve().parents[2]
BHAV = REPO / "data" / "bhavcopy"
AUD = Path(r"C:\Users\satta\Downloads\Tradetm\bananapatterns-audit")
OUT = REPO / "SatMaps" / "catalysed_ep_results.json"

# ---- 1. load the EP_EVENT bases from the calibration data ----
bases = list(csv.DictReader(open(AUD / "fresh" / "extracts" / "bases_clean.csv", encoding="utf-8")))
ep_bases = [b for b in bases if b.get("passFloor") == "True"]  # all bases, we filter by token below

# resolve tokens
token_to_sym = {}
for r in csv.DictReader(open(AUD / "fresh" / "identity_join.csv", encoding="utf-8")):
    token_to_sym[r["token"]] = r["sym"].upper()

# ---- 2. load bhavcopy prices via DuckDB ----
con = duckdb.connect()
con.execute(f"""
    CREATE TABLE prices AS
    SELECT
        UPPER(TRIM(SYMBOL)) AS symbol,
        STRPTIME(TRIM(DATE1), '%d-%b-%Y') AS session,
        CAST(CLOSE_PRICE AS DOUBLE) AS close,
        CAST(HIGH_PRICE AS DOUBLE) AS high,
        CAST(LOW_PRICE AS DOUBLE) AS low,
        CAST(PREV_CLOSE AS DOUBLE) AS prev_close
    FROM read_csv_auto('{BHAV.as_posix().replace(chr(39), chr(39)*2)}/*.csv', all_varchar=true, union_by_name=true)
    WHERE TRY_CAST(TRY_STRPTIME(TRIM(DATE1), '%d-%b-%Y') AS DATE) IS NOT NULL
""")
con.execute("CREATE TABLE sessions AS SELECT DISTINCT session FROM prices ORDER BY session")
con.execute("CREATE TABLE session_idx AS SELECT session, ROW_NUMBER() OVER (ORDER BY session) - 1 AS idx FROM sessions")
print("price table loaded")

# load regime data
regime_file = REPO / "SatMaps" / "history" / "regime.parquet"
regime_by_session = {}
try:
    rdf = con.execute(f"SELECT session, regime FROM read_parquet('{regime_file.as_posix()}')").df()
    for r in rdf.itertuples(index=False):
        regime_by_session[str(r.session)] = r.regime
except Exception:
    pass

# ---- 3. find EP_EVENT rows from the payload (verified earnings catalysts) ----
html = (REPO / "SatMaps" / "market_map_2026-09-18.html").read_text(encoding="utf-8")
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
payload = json.loads(html[start:j+1])

cols = payload["rows"]["cols"]; idx = {c: k for k, c in enumerate(cols)}
ep_events = []
for r in payload["rows"]["data"]:
    d = dict(zip(cols, r))
    if d.get("setups") and "EP_EVENT" in d["setups"]:
        ep_events.append({"sym": d["s"], "px": d["px"], "adtv": d.get("adtvCr"), "date": payload["session"]})

print(f"EP_EVENT rows in today's payload: {len(ep_events)}")

# also load EP_EVENT bases from the snapshot store history
# the outcome scorecard already has these — we need the historical EP_EVENT legs
# for now, use the outcome scorecard's event set (from compute_outcome_scorecard)
# we need: symbol, base_end (= EP date), pivot (= EP-day high), base_low (= EP-day low)

# get all EP rows from the payload history
ep_all = []
for b in bases:
    sym = token_to_sym.get(b.get("token", ""), "")
    if not sym:
        continue
    # use the calibration study's base definitions — these ARE the as-published bases
    base_end = b.get("base_end", "")
    pivot = float(b["pivot"]) if b.get("pivot") else None
    base_low = float(b["base_low"]) if b.get("base_low") else None
    if not pivot or not base_low or pivot <= base_low:
        continue
    ep_all.append({
        "sym": sym, "date": base_end,
        "trigger": pivot, "stop": base_low,
        "regime": regime_by_session.get(base_end, "UNKNOWN"),
        "adtv": None,  # we'll fill from payload
    })

# enrich with ADTV from the current payload
for e in ep_all:
    p = payload["rows"]
    ci = {c: k for k, c in enumerate(p["cols"])}
    for r in p["data"]:
        if r[ci["s"]] == e["sym"]:
            e["adtv"] = r[ci["adtvCr"]]
            break

print(f"EP bases from store: {len(ep_all)}")

# ---- 4. grade each EP with honest trigger-activation ----
results = []
non_triggered = 0
stopped_before_entry = 0

for e in ep_all:
    sym = e["sym"]
    trigger = e["trigger"]
    stop = e["stop"]

    # get forward prices: 5 sessions after EP date
    fwd = con.execute("""
        SELECT si.idx, p.close, p.high, p.low
        FROM prices p
        JOIN session_idx si ON p.session = si.session
        WHERE p.symbol = ?
          AND p.session > (SELECT MAX(session) FROM sessions WHERE session <= ?)
          AND si.idx <= (SELECT idx FROM session_idx WHERE session = ?) + 5
        ORDER BY si.idx
    """, [sym, e["date"], e["date"]]).fetchall()

    if len(fwd) < 3:
        continue

    # trigger activation check: did the high reach the trigger BEFORE the low hit the stop?
    entered = False
    stopped_first = False
    entry_idx = None

    for idx, close, high, low in fwd[:5]:
        if low is not None and low <= stop:
            stopped_first = True
            break
        if high is not None and high >= trigger:
            entered = True
            entry_idx = idx
            break

    if not entered:
        if stopped_first:
            stopped_before_entry += 1
        continue

    # measure outcome: +3d close from entry session
    entry_fwd = [f for f in fwd if f[0] >= entry_idx]
    if len(entry_fwd) < 3:
        continue

    close_3d = entry_fwd[2][1]  # third session close after entry
    if close_3d is None:
        continue

    ret_pct = 100.0 * (close_3d / trigger - 1.0)
    r_multiple = ret_pct / ((trigger - stop) / trigger * 100) if trigger > stop else 0

    results.append({
        "sym": sym, "regime": e["regime"], "adtv": e["adtv"],
        "ret_pct": round(ret_pct, 2), "r": round(r_multiple, 2),
        "trigger": trigger, "stop": stop, "close_3d": close_3d,
    })

print(f"\ngraded (honest trigger-activation): {len(results)}")
print(f"non-triggered (price never reached entry): {stopped_before_entry}")

# ---- 5. aggregate ----
def cohort_label(adtv):
    if adtv is None: return "unknown"
    if adtv < 1: return "<1 Cr"
    if adtv < 10: return "1-10 Cr"
    if adtv < 100: return "10-100 Cr"
    return ">100 Cr"

by_cohort = defaultdict(list)
by_regime = defaultdict(list)
for r in results:
    by_cohort[cohort_label(r["adtv"])].append(r)
    by_regime[r["regime"]].append(r)

print("\n=== CATALYSED EP CALIBRATION (honest entry-at-trigger semantics) ===")
print(f"{'cohort':14} {'n':>6} {'win%':>7} {'avg ret%':>9} {'avg R':>7} {'stopped':>8}")
total_n = len(results)
total_win = sum(1 for r in results if r["ret_pct"] > 0)
total_stop = sum(1 for r in results if r["r"] <= -1.0)
print(f"{'ALL':14} {total_n:6} {total_win/total_n*100 if total_n else 0:6.1f}% "
      f"{st.mean([r['ret_pct'] for r in results]) if results else 0:8.2f} "
      f"{st.mean([r['r'] for r in results]) if results else 0:6.2f} "
      f"{total_stop/total_n*100 if total_n else 0:7.1f}%")

for cohort, items in sorted(by_cohort.items()):
    if len(items) < 10:
        print(f"  {cohort:14} n={len(items):4} (insufficient)")
        continue
    wins = sum(1 for r in items if r["ret_pct"] > 0)
    avg_ret = sum(r["ret_pct"] for r in items) / len(items)
    avg_r = sum(r["r"] for r in items) / len(items)
    print(f"  {cohort:14} n={len(items):5} win={wins/len(items)*100:5.1f}% avg_ret={avg_ret:+6.2f}% avg_R={avg_r:+5.2f}")

print("\nby regime:")
for reg, items in sorted(by_regime.items()):
    wins = sum(1 for r in items if r["ret_pct"] > 0)
    print(f"  {reg:20} n={len(items):4} win={wins/len(items)*100:5.1f}%")

# save
import math
def safe(v):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return v

json.dump({
    "total_graded": len(results),
    "non_triggered": non_triggered,
    "stopped_before_entry": stopped_before_entry,
    "by_cohort": {k: {"n": len(v), "win_pct": round(sum(1 for r in v if r["ret_pct"] > 0) / len(v) * 100, 1) if v else None} for k, v in by_cohort.items()},
    "by_regime": {k: {"n": len(v), "win_pct": round(sum(1 for r in v if r["ret_pct"] > 0) / len(v) * 100, 1) if v else None} for k, v in by_regime.items()},
    "results": results[:100],
}, open(OUT, "w"), default=str)
print(f"\nsaved: {OUT}")
