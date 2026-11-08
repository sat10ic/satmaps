# tools/test_float_cohort.py - acceptance for tools/scrape_screener_float.py (Phase 2d)
# Self-running (no pytest). Run with the orderflow venv python:
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_float_cohort.py
# Checks:
#   1. cohort list resolves to the 32 frozen names (single source: tools/build_rts_histories.py)
#   2. raw HTML exists for every symbol the build claims to have parsed
#   3. >= 24/32 parsed with promoter_pct inside [0, 100]
#   4. float_pct == round(100 - promoter_pct, 2)  (+/- 0.01)
#   5. parsing the SAVED html twice yields byte-identical JSON (no network touched)
#   6. every null field carries a reason string (symbol-level null_reasons, or the
#      top-level unavailable[] entry when the page never parsed)
#   7. emitted design/data/float_cohort.json matches a fresh parse (artifact is not stale)
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

P = F = 0


def ok(cond, msg):
    global P, F
    print((" [PASS] " if cond else " [FAIL] ") + msg)
    P += bool(cond)
    F += (not cond)


try:
    import scrape_screener_float as sf
except Exception as exc:  # RED before the module exists
    print(" [FAIL] import scrape_screener_float: %r" % (exc,))
    print("\nFLOAT COHORT: 0 PASSED, 1 FAILED")
    sys.exit(1)

RAW_DIR = ROOT / "design" / "data" / "raw" / "screener_company"
OUT = ROOT / "design" / "data" / "float_cohort.json"
NULLABLE = ["nse_code", "bse_code", "promoter_pct", "public_pct", "fii_pct", "dii_pct",
            "shareholders", "float_pct", "shares_out_cr", "turnover_float_x"]

# --- 1. cohort ---
cohort = sf.load_cohort()
ok(len(cohort) == 32, "cohort list resolves to 32 symbols (got %d)" % len(cohort))
ok("BAFNAPH" in cohort and "IL&FSENGG" in cohort, "cohort spot-check (BAFNAPH, IL&FSENGG present)")

# --- 5. determinism of the parse over saved HTML ---
doc_a = sf.parse_all(RAW_DIR, cohort)
doc_b = sf.parse_all(RAW_DIR, cohort)
ja = json.dumps(doc_a, sort_keys=True)
jb = json.dumps(doc_b, sort_keys=True)
ok(ja == jb, "re-parsing saved HTML twice yields identical JSON (%d vs %d bytes)" % (len(ja), len(jb)))

syms = doc_a.get("symbols", {})
unavail = doc_a.get("unavailable", [])
parsed = {s: v for s, v in syms.items() if v.get("promoter_pct") is not None}
have = [s for s in cohort if (RAW_DIR / ("%s.html" % s)).exists()]

print(" raw html present: %d/32   parsed rows: %d   unavailable: %d" % (len(have), len(parsed), len(unavail)))

# --- 2. every parsed symbol has its raw page on disk ---
missing_raw = [s for s in parsed if s not in have]
ok(not missing_raw, "every parsed symbol has raw HTML on disk (missing: %s)" % (missing_raw or "none"))

# --- 3. coverage + promoter range ---
ok(len(parsed) >= 24, "coverage: %d/32 parsed with promoter_pct (need >= 24)" % len(parsed))
bad_range = {s: v["promoter_pct"] for s, v in parsed.items() if not (0 <= v["promoter_pct"] <= 100)}
ok(not bad_range, "promoter_pct inside [0,100] for all parsed (violations: %s)" % (bad_range or "none"))

# --- 4. float_pct proxy identity ---
bad_float = {s: (v.get("promoter_pct"), v.get("float_pct")) for s, v in parsed.items()
             if v.get("float_pct") is None or abs(v["float_pct"] - round(100 - v["promoter_pct"], 2)) > 0.01}
ok(not bad_float, "float_pct == round(100 - promoter_pct, 2) +/-0.01 (violations: %s)" % (bad_float or "none"))

# --- extra: the shareholding percentages are sane ---
bad_pct = {s: v for s, v in parsed.items()
           for k in ("public_pct", "fii_pct", "dii_pct")
           if v.get(k) is not None and not (0 <= v[k] <= 100)}
ok(not bad_pct, "public_pct/fii_pct/dii_pct are percentages when present (violations: %s)" % (list(bad_pct) or "none"))

# --- 6. nulls carry reasons ---
null_problems = []
for s, v in syms.items():
    reasons = v.get("null_reasons") or {}
    for k in NULLABLE:
        if v.get(k) is None and not (isinstance(reasons.get(k), str) and reasons[k].strip()):
            null_problems.append("%s.%s" % (s, k))
ok(not null_problems, "every null field carries a reason string (%d violations: %s)"
   % (len(null_problems), null_problems[:6] or "none"))

unavail_problems = [u for u in unavail if not (u.get("symbol") and isinstance(u.get("reason"), str) and u["reason"].strip())]
ok(not unavail_problems, "every unavailable symbol carries symbol + reason")

# no symbol is both parsed and listed unavailable, and every cohort name appears once
dupes = sorted(set(syms) & set(u["symbol"] for u in unavail))
ok(not dupes, "no symbol is both parsed and unavailable (%s)" % (dupes or "none"))
ok(sorted(list(syms) + [u["symbol"] for u in unavail]) == sorted(cohort),
   "every cohort symbol is accounted for exactly once (%d+%d)" % (len(syms), len(unavail)))

# provenance / ledger honesty
bad_status = [s for s, v in syms.items() if v.get("status") != "snapshot \u00b7 UNCALIBRATED"]
ok(not bad_status, "every parsed row carries status 'snapshot \u00b7 UNCALIBRATED' (%s)" % (bad_status[:4] or "none"))
bad_url = [s for s, v in syms.items() if not str(v.get("source_url", "")).startswith("https://www.screener.in/company/")]
ok(not bad_url, "every parsed row carries its screener source_url")

# --- 7. artifact on disk is not stale ---
if OUT.exists():
    disk = json.loads(OUT.read_text(encoding="utf-8"))
    same = json.dumps(disk.get("symbols"), sort_keys=True) == json.dumps(syms, sort_keys=True) and \
           json.dumps(disk.get("unavailable"), sort_keys=True) == json.dumps(unavail, sort_keys=True)
    ok(same, "design/data/float_cohort.json matches a fresh parse of the saved HTML")
else:
    ok(False, "design/data/float_cohort.json exists")

print("\nFLOAT COHORT: %d PASSED, %d FAILED" % (P, F))
sys.exit(1 if F else 0)
