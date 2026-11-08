"""Propose a sub-industry for every currently-unmapped symbol, from local sources only.

Sources combined, in authority order:
  1. the screener WORKBOOK's own label (the symbol is IN the sheet; the label just failed
     to match a hierarchy key — those are join bugs, not missing data);
  2. screener_all_stocks.json joined by company name (norm_name), the same join the
     builder's market_caps() uses;
  3. chartink.csv sector/industry, used as an INDEPENDENT cross-check only;
  4. our own screener_industries.json hierarchy — the only thing the theme layer can key on.

For each symbol the script either names an EXISTING hierarchy sub-industry or states that
no reasonable existing entry exists. It writes no product data.

Usage: py -3.12 tools/sb_propose_mapping.py <chartink.csv>
"""
import csv
import json
import pathlib
import re
import sys
from collections import Counter

CHART = pathlib.Path(sys.argv[1])
WORKBOOK = pathlib.Path("C:/Users/satta/Downloads/Screener - Industry mapping.xlsx")
SCREENER_ALL = pathlib.Path("C:/Users/satta/Downloads/Tradetm/screener_data/screener_all_stocks.json")
SCREENER_IND = pathlib.Path("C:/Users/satta/Downloads/Tradetm/screener_data/screener_industries.json")
OUT = pathlib.Path("design/data/unmapped_symbol_proposal_2026-09-28.json")
ANCHOR = "const DATA = window.DATA = "

norm = lambda t: " ".join(p for p in re.sub(r"[^a-z0-9]+", " ", str(t).lower()).split()
                          if p and p not in {"ltd", "limited", "company", "co", "corporation", "corp", "india"})

# ── payload: which symbols are actually unmapped ────────────────────────────
src = pathlib.Path("market_map_preview_signal.html").read_text(encoding="utf-8")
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
BAD = ("(unmapped)", "(lookup failed)")
unmapped = [r for r in data if not r[xi["etf"]] and (g(r, "sector") in BAD or g(r, "sub") in BAD)]
syms = [str(g(r, "s")).upper() for r in unmapped]
print(f"unmapped symbols in the current artifact: {len(syms)}")

# ── source 1: workbook ──────────────────────────────────────────────────────
import openpyxl
wb = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)
rows = list(wb["screener_symbols"].iter_rows(values_only=True))
wb_label = {}
for r in rows[1:]:
    raw = r[0]
    if raw is None:
        continue
    label = re.sub(r"\s*Companies$", "", re.sub(r"[^\x00-\x7F]+", "", str(raw)).strip())
    if not label:
        continue
    for v in r[1:]:
        if isinstance(v, str) and v.strip():
            wb_label[v.strip().upper()] = label

# ── source 2: screener_all_stocks by normalised company name ────────────────
allst = json.loads(SCREENER_ALL.read_text(encoding="utf-8"))
by_norm = {}
for row in allst:
    c = row.get("company")
    if c:
        by_norm.setdefault(norm(c), row)

# ── source 3: chartink ──────────────────────────────────────────────────────
chart = {}
with CHART.open(encoding="utf-8-sig", newline="") as fh:
    for row in csv.DictReader(fh):
        s = (row.get("Symbol") or "").strip().upper()
        if s:
            chart[s] = {"name": (row.get("Stock Name") or "").strip(),
                        "sector": (row.get("sector") or "").strip(),
                        "industry": (row.get("industry") or "").strip()}

# ── source 4: our hierarchy ─────────────────────────────────────────────────
tree = {}
for row in json.loads(SCREENER_IND.read_text(encoding="utf-8")):
    sub = str(row.get("sub_industry") or "").strip()
    if sub:
        tree[sub] = {"sector": str(row.get("sector") or "").strip(),
                     "group": str(row.get("industry_group") or "").strip(),
                     "industry": str(row.get("industry") or "").strip(),
                     "n_members": None}
tree_norm = {re.sub(r"\s+", " ", k).strip().lower(): k for k in tree}

# ── assemble a proposal per symbol ──────────────────────────────────────────
proposals = []
for sym in syms:
    r = next(x for x in unmapped if str(g(x, "s")).upper() == sym)
    chartink = chart.get(sym)
    wb_lab = wb_label.get(sym)
    # company name from chartink, else the payload's own listing name is not carried
    comp = chartink["name"] if chartink else sym
    allrow = by_norm.get(norm(comp))

    best = None
    how = None
    # a) workbook label that matches the hierarchy once whitespace is normalised
    if wb_lab:
        key = tree_norm.get(re.sub(r"\s+", " ", wb_lab).strip().lower())
        if key:
            best, how = key, "workbook label matches the hierarchy after whitespace normalisation"
        else:
            # b) workbook label IS the intended industry but the hierarchy lacks the entry
            near = [k for k in tree if norm(k) == norm(wb_lab)]
            if near:
                best, how = near[0], "workbook label matches a hierarchy entry on normalised text"
            else:
                best, how = None, f"workbook says {wb_lab!r}; NO hierarchy entry by that name"
    # c) screener_all_stocks industry for the same company
    if best is None and allrow:
        ind = str(allrow.get("sub_industry") or allrow.get("industry") or "").strip()
        if ind:
            key = tree_norm.get(re.sub(r"\s+", " ", ind).strip().lower())
            best, how = key, (f"screener_all_stocks sub_industry {ind!r}" + (" (matched)" if key else " (NO hierarchy match)"))
    proposals.append({
        "symbol": sym,
        "payload_sector": g(r, "sector"),
        "payload_sub": g(r, "sub"),
        "chartink_name": comp,
        "chartink_sector": chartink["sector"] if chartink else None,
        "chartink_industry": chartink["industry"] if chartink else None,
        "workbook_label": wb_lab,
        "screener_all_sub": (allrow.get("sub_industry") if allrow else None),
        "screener_all_ind": (allrow.get("industry") if allrow else None),
        "proposed_sub_industry": best,
        "proposal_basis": how,
        "exists_in_hierarchy": bool(best),
        "adtvCr": g(r, "adtvCr"),
        "c": g(r, "c"),
        "hist": g(r, "hist"),
        "last_close": g(r, "px"),
    })

# ── report ──────────────────────────────────────────────────────────────────
print("\n" + "=" * 118)
print(f"{'symbol':<12}{'basis':<58}{'proposed sub-industry':<34}{'adtvCr':>8}")
print("=" * 118)
resolved, unresolved = [], []
for p in proposals:
    b = (p["proposal_basis"] or "no local source classifies this symbol")
    print(f"{p['symbol']:<12}{b[:57]:<58}{str(p['proposed_sub_industry'] or '—')[:33]:<34}"
          f"{'' if p['adtvCr'] is None else round(p['adtvCr'],2)!s:>8}")
    (resolved if p["exists_in_hierarchy"] else unresolved).append(p)

print(f"\nresolved to an EXISTING hierarchy sub-industry : {len(resolved)}")
print(f"needs a NEW hierarchy entry or manual decision : {len(unresolved)}")
if unresolved:
    print("\n--- the ones that need a human decision ---")
    for p in unresolved:
        print(f"  {p['symbol']:<12} chartink={str(p['chartink_industry']):<34} "
              f"workbook={str(p['workbook_label']):<28} screener_all={p['screener_all_sub']}")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({
    "generated_from_artifact_session": D.get("session"),
    "unmapped_count": len(syms),
    "resolved_to_existing": len(resolved),
    "needs_new_entry": len(unresolved),
    "note": ("Proposal only. Nothing here is applied to the product. Every proposal cites the "
             "local source that produced it; no industry was invented and no web source was used."),
    "proposals": proposals,
}, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(f"\nproposal -> {OUT}")
