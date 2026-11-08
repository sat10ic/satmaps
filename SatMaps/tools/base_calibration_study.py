"""G33 Phase-1: Base-quality calibration study across the full historical corpus.

Grades every base in bases_clean.csv against real NSE price data:
- Forward return at +3d, +5d, +21d from base_end
- Stop-out: any low < base_low within 5 sessions of base_end
- MAE: worst low relative to base_low within 21 sessions
- Sliced by: depth band, duration band, industry, year decade

All gradable = base_end >= 2010-06-10 (our bhavcopy coverage start).
Output: SatMaps/base_calibration_results.json + summary printed.
"""
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2] if "SatMaps" in str(Path(__file__).resolve()) else Path(__file__).resolve().parents[2]
AUD = Path(r"C:\Users\satta\Downloads\Tradetm\bananapatterns-audit")
BHAV = REPO / "data" / "bhavcopy"
OUT = REPO / "SatMaps" / "base_calibration_results.json"

# ---- 1. load token->real symbol resolution ----
token_to_sym = {}
for r in csv.DictReader(open(AUD / "fresh" / "identity_join.csv", encoding="utf-8")):
    token_to_sym[r["token"]] = r["sym"].upper()

# pub_universe sym bridge (some bases use pub_universe sym not token)
u = json.load(open(AUD / "fresh" / "pub_universe.json", encoding="utf-8"))["stocks"]
ij_by_token = {r["token"]: r["sym"].upper() for r in csv.DictReader(open(AUD / "fresh" / "identity_join.csv", encoding="utf-8"))}
pub_sym_to_sym = {}
for s in u:
    tok = s.get("isin", "")
    if tok.startswith("t_") and tok in ij_by_token:
        pub_sym_to_sym[s.get("sym", "")] = ij_by_token[tok]

# ---- 2. load bases ----
bases = list(csv.DictReader(open(AUD / "fresh" / "extracts" / "bases_clean.csv", encoding="utf-8")))
print(f"loaded {len(bases)} bases")

# ---- 3. load all bhavcopy prices via DuckDB ----
import duckdb
con = duckdb.connect()
# read all bhavcopy CSVs, normalize columns, build one price table
files = sorted(BHAV.glob("*.csv"))
print(f"loading {len(files)} bhavcopy files...")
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
n_prices = con.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
n_sessions = con.execute("SELECT COUNT(*) FROM session_idx").fetchone()[0]
print(f"price table: {n_prices:,} rows | {n_sessions} sessions")

# token resolution: map each base's public_sym or token to a real symbol
unresolved = 0
for b in bases:
    tok = b.get("token", "")
    psym = b.get("public_sym", "")
    if tok in token_to_sym:
        b["real_sym"] = token_to_sym[tok]
    elif psym in pub_sym_to_sym:
        b["real_sym"] = pub_sym_to_sym[psym]
    elif psym:
        b["real_sym"] = psym.upper()
    else:
        b["real_sym"] = ""
        unresolved += 1

print(f"resolved: {sum(1 for b in bases if b.get('real_sym'))} / {len(bases)}")

# ---- 4. grade each base ----
# For each base: find base_end session index, then look forward
graded = 0
unresolvable = 0
results = []

for b in bases:
    sym = b.get("real_sym", "")
    if not sym:
        unresolvable += 1
        continue
    base_end = b.get("base_end", "")
    pivot = float(b["pivot"]) if b.get("pivot") else None
    base_low = float(b["base_low"]) if b.get("base_low") else None
    depth = float(b["depth_pct"]) if b.get("depth_pct") else None
    weeks = float(b["weeks"]) if b.get("weeks") else None
    industry = b.get("subgroup") or b.get("industry") or "?"
    year = base_end[:4]
    floor = b.get("passFloor", "")

    if not pivot or not base_low or pivot <= 0 or base_low <= 0 or pivot <= base_low:
        unresolvable += 1
        continue

    # find session index for base_end
    row = con.execute(
        "SELECT idx FROM session_idx WHERE session = (SELECT MIN(session) FROM sessions WHERE session >= ?)",
        [base_end]
    ).fetchone()
    if not row:
        unresolvable += 1
        continue
    start_idx = row[0]

    # get forward prices for this symbol from start_idx to start_idx+21
    fwd = con.execute("""
        SELECT si.idx, p.close, p.low, p.high
        FROM prices p
        JOIN session_idx si ON p.session = si.session
        WHERE p.symbol = ?
          AND si.idx >= ?
          AND si.idx <= ? + 21
        ORDER BY si.idx
    """, [sym, start_idx, start_idx + 21]).fetchall()

    if len(fwd) < 3:
        unresolvable += 1
        continue

    # forward returns from pivot
    def ret_at(offset):
        for idx, close, low, high in fwd:
            if idx - start_idx == offset:
                return round(100.0 * (close / pivot - 1.0), 2)
        return None

    r3 = ret_at(3)
    r5 = ret_at(5)
    r21 = ret_at(21)

    # stop-out: any low < base_low within first 5 sessions
    stopped = any(low is not None and low < base_low for _, _, low, _ in fwd[:5])

    # MAE: worst low relative to base_low within 21 sessions
    lows_21 = [low for _, _, low, _ in fwd[:21] if low is not None]
    mae = round(100.0 * (min(lows_21) / base_low - 1.0), 2) if lows_21 else None

    if r3 is None:
        unresolvable += 1
        continue

    # depth band
    if depth is None:
        depth_band = "?"
    elif depth < 10:
        depth_band = "shallow (<10%)"
    elif depth < 20:
        depth_band = "medium (10-20%)"
    else:
        depth_band = "deep (>20%)"

    # duration band
    if weeks is None:
        dur_band = "?"
    elif weeks < 4:
        dur_band = "short (<4w)"
    elif weeks < 12:
        dur_band = "medium (4-12w)"
    else:
        dur_band = "long (>12w)"

    results.append({
        "sym": sym, "year": int(year) if year.isdigit() else 0,
        "pivot": pivot, "base_low": base_low, "depth": depth, "weeks": weeks,
        "industry": industry, "floor": floor == "True",
        "r3": r3, "r5": r5, "r21": r21,
        "stopped": stopped, "mae": mae,
        "depth_band": depth_band, "dur_band": dur_band,
    })
    graded += 1

print(f"graded: {graded} | unresolvable: {unresolvable}")

# ---- 5. aggregate ----
def agg(subset, label):
    if not subset:
        return
    n = len(subset)
    wins3 = sum(1 for r in subset if r["r3"] is not None and r["r3"] > 0)
    wins5 = sum(1 for r in subset if r["r5"] is not None and r["r5"] > 0)
    wins21 = sum(1 for r in subset if r["r21"] is not None and r["r21"] > 0)
    stops = sum(1 for r in subset if r["stopped"])
    med3 = sorted([r["r3"] for r in subset if r["r3"] is not None])
    med3 = med3[len(med3)//2] if med3 else 0
    print(f"  {label:30} n={n:5,}  +3d win={wins3/n*100:5.1f}%  +5d win={wins5/n*100:5.1f}%  "
          f"+21d win={wins21/n*100:5.1f}%  stop={stops/n*100:5.1f}%  med3d={med3:+.2f}%")

print("\n=== BASE CALIBRATION TABLE (all gradable bases, entry at pivot) ===")
agg(results, "ALL")

for band in ("shallow (<10%)", "medium (10-20%)", "deep (>20%)"):
    agg([r for r in results if r["depth_band"] == band], f"depth: {band}")

for band in ("short (<4w)", "medium (4-12w)", "long (>12w)"):
    agg([r for r in results if r["dur_band"] == band], f"duration: {band}")

for decade in ("2010", "2015", "2020"):
    agg([r for r in results if str(r["year"]).startswith(decade[:3])], f"year ~{decade}0-9")

# floor vs non-floor
agg([r for r in results if r["floor"]], "passFloor=True")
agg([r for r in results if not r["floor"]], "passFloor=False")

# top industries
ind_counts = defaultdict(list)
for r in results:
    ind_counts[r["industry"]].append(r)
top_inds = sorted(ind_counts.items(), key=lambda x: -len(x[1]))[:10]
print("\n=== TOP 10 INDUSTRIES BY BASE COUNT ===")
for ind, subs in top_inds:
    agg(subs, f"  {ind[:28]}")

# save
json.dump({"total_graded": graded, "unresolvable": unresolvable,
           "results_sample": results[:100]}, open(OUT, "w"))
print(f"\nsaved: {OUT}")
