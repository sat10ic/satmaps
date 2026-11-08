"""Compare the Chartink sector/industry export against the Screener hierarchy currently
driving SatMaps' theme layer.

Question being answered: does chartink.csv map better than the screener source?

What actually matters:
  1. COVERAGE  — how many of our payload symbols does each source classify?
  2. GAPS      — does Chartink fill the symbols screener misses (the 22 absent + the
                 "(lookup failed)" telecom-equipment set)?
  3. GRAIN     — the theme layer keys on `sub` (188 sub-industries). Chartink carries
                 sector + industry only, so measure how much coarser it is.
  4. CONFLICTS — where both classify a symbol, do they agree?

Usage: py -3.12 tools/sb_map_compare.py <chartink.csv> [artifact.html]
"""
import csv
import json
import pathlib
import sys
from collections import Counter, defaultdict

CHART = pathlib.Path(sys.argv[1])
ART = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "market_map_preview_signal.html")
SCREENER_IND = pathlib.Path("C:/Users/satta/Downloads/Tradetm/screener_data/screener_industries.json")
ANCHOR = "const DATA = window.DATA = "

# ── load chartink ───────────────────────────────────────────────────────────
chart = {}
with CHART.open(encoding="utf-8-sig", newline="") as fh:
    for row in csv.DictReader(fh):
        sym = (row.get("Symbol") or "").strip().upper()
        if not sym:
            continue
        chart[sym] = {
            "name": (row.get("Stock Name") or "").strip(),
            "sector": (row.get("sector") or "").strip(),
            "industry": (row.get("industry") or "").strip(),
        }
print(f"chartink.csv rows: {len(chart)}")

# ── load payload ────────────────────────────────────────────────────────────
src = ART.read_text(encoding="utf-8")
i = src.index(ANCHOR) + len(ANCHOR)
d, instr, esc, j = 0, False, False, i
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
g = lambda r, k: r[xi[k]] if k in xi else None
traded = [r for r in data if not r[xi["etf"]]]
syms = {str(g(r, "s")).upper(): r for r in traded}
print(f"payload traded rows: {len(traded)}   unique symbols: {len(syms)}")

# ── screener hierarchy ──────────────────────────────────────────────────────
tree = {}
for row in json.loads(SCREENER_IND.read_text(encoding="utf-8")):
    sub = str(row.get("sub_industry") or "").strip()
    if sub:
        tree[sub] = row
print(f"screener hierarchy sub-industries: {len(tree)}")

# ── 1. coverage ─────────────────────────────────────────────────────────────
in_chart = [s for s in syms if s in chart]
print("\n" + "=" * 84)
print("1. COVERAGE of our traded universe")
print("=" * 84)
print(f"  classified by chartink          : {len(in_chart)} / {len(syms)}  ({100*len(in_chart)/len(syms):.1f}%)")
unmapped_now = [s for s, r in syms.items() if str(g(r, "sector")) in ("(unmapped)", "(lookup failed)")]
print(f"  currently unmapped in our build : {len(unmapped_now)}")
filled = [s for s in unmapped_now if s in chart]
print(f"    ... of which chartink covers  : {len(filled)}  -> {sorted(filled)}")

# ── 2. grain ────────────────────────────────────────────────────────────────
print("\n" + "=" * 84)
print("2. GRAIN")
print("=" * 84)
ch_sectors = {v["sector"] for v in chart.values() if v["sector"]}
ch_inds = {v["industry"] for v in chart.values() if v["industry"]}
print(f"  chartink distinct sectors   : {len(ch_sectors)}")
print(f"  chartink distinct industries: {len(ch_inds)}")
print(f"  screener sub-industries     : {len(tree)}")
present_inds = {v["industry"] for s, v in chart.items() if s in syms and v["industry"]}
print(f"  chartink industries covering OUR universe: {len(present_inds)}")

# how many of our symbols would land in each chartink industry bucket
bucket = Counter(chart[s]["industry"] for s in in_chart if chart[s]["industry"])
sizes = sorted(bucket.values(), reverse=True)
print(f"  industry bucket sizes: max {sizes[0]}, median {sizes[len(sizes)//2]}, min {sizes[-1]}")
print(f"  buckets with ONE member: {sum(1 for v in bucket.values() if v == 1)}")
print(f"  largest 8: {bucket.most_common(8)}")

# ── 3. do chartink industries exist in the screener hierarchy? ───────────────
print("\n" + "=" * 84)
print("3. TAXONOMY OVERLAP with the screener hierarchy (what our theme layer can key on)")
print("=" * 84)
tree_norm = {str(k).strip().lower(): k for k in tree}
ch_norm = {k.strip().lower(): k for k in ch_inds}
overlap = [k for k in ch_norm if k in tree_norm]
print(f"  chartink industries whose name matches a screener sub-industry EXACTLY: {len(overlap)} / {len(ch_inds)}")
print("   examples:", overlap[:10])

# ── 4. conflicts on the rows we already have ────────────────────────────────
print("\n" + "=" * 84)
print("4. WHERE BOTH CLASSIFY — agreement check (industry level)")
print("=" * 84)
agree = disagree = 0
samples = []
for s in in_chart:
    ours = str(g(syms[s], "sub") or "").strip()
    theirs = chart[s]["industry"].strip()
    if not ours or ours.startswith("(") or not theirs:
        continue
    if ours.lower() == theirs.lower():
        agree += 1
    else:
        disagree += 1
        if len(samples) < 12:
            samples.append((s, ours, theirs))
print(f"  exact industry-name agreement : {agree}")
print(f"  differ                        : {disagree}")
if samples:
    print("  sample differences (sym | our sub | chartink industry):")
    for s, a, b in samples:
        print(f"    {s:<12} {a[:38]:<38} | {b}")

# ── 5. the specific names that mattered ─────────────────────────────────────
print("\n" + "=" * 84)
print("5. THE NAMES THAT FAILED BEFORE")
print("=" * 84)
WATCH = ["HEROMOTORS", "SONA", "PARIN", "DEEPA", "SHANTIGOLD", "PCJEWELLER",
         "STLTECH", "TEJASNET", "OPTIEMUS", "BIRLACABLE", "TNTELE", "AKSHOPTFBR",
         "RAJMONDR", "RAYMONDR", "NAZARA", "LLOYDSENT", "HBLENGINE", "WELCORP"]
for s in WATCH:
    c = chart.get(s)
    r = syms.get(s)
    ours = f"{g(r,'sector')} / {g(r,'sub')}" if r else "NOT IN PAYLOAD"
    theirs = f"{c['sector']} / {c['industry']}" if c else "not in chartink"
    mark = ""
    if r and str(g(r, "sector")) in ("(unmapped)", "(lookup failed)"):
        mark = "  <-- fills an unmapped row" if c else "  <-- still missing"
    print(f"  {s:<12} ours={ours[:44]:<44} chartink={theirs[:40]}{mark}")
