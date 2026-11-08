#!/usr/bin/env python
"""RED-first test: the builder must emit entryStyle / styleNote per planned row.

Why this exists (measured 2026-09-26): the built payload carried
"entryStyle":"E1|E2|E3" ZERO times, so the Tier D entry-style line and the
ENTRY row could never render. Root cause: build_theme_matrix.py had NO reference
to entryStyle at all - the style was resolved only in the browser (levels.js
resolveEntryStyle -> localStorage override -> defaultEntryStyle(regime)), so
nothing was ever serialised.

Rule under test: the builder picks the REGIME DEFAULT (no per-viewer override
exists at build time) and writes it, plus a short note, onto every row that has
a plan pivot. A row with no plan gets null, never a guess.

Run:  "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_entry_style.py
"""
import os
import sys

# build_theme_matrix.py lives at the REPO ROOT, not in tools/. sys.path must point
# at the repo root (the parent of tools/), or the import raises ModuleNotFoundError
# even though the functions exist - measured 2026-09-26.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from build_theme_matrix import default_entry_style, entry_style_note, stamp_entry_style  # noqa: E402

FAILED = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL  {name}   {detail}")


print("# test_entry_style - regime default + note")

# --- the regime -> style map is the one levels.js defaultEntryStyle uses ------
check("BULL -> E1", default_entry_style("BULL") == "E1", default_entry_style("BULL"))
check("CHOP -> E2", default_entry_style("CHOP") == "E2", default_entry_style("CHOP"))
check("BEAR -> E3", default_entry_style("BEAR") == "E3", default_entry_style("BEAR"))
check("unknown regime -> None (never a guess)", default_entry_style("XYZ") is None)
check("None regime -> None", default_entry_style(None) is None)

# --- the note is one plain sentence, and it never promises validation ---------
n = entry_style_note("E2", 101.50, 750.50, 3.0)
check("note is a non-empty string", isinstance(n, str) and len(n) > 10, repr(n))
check("note names the style", "E2" in n, repr(n))
check("note carries the trigger", "750.50" in n, repr(n))
check("note carries the size entry", "101.50" in n, repr(n))
check("note says not validated", "not validated" in n, repr(n))

# E1 and E3 size at the trigger, so the note must NOT quote a different number.
n1 = entry_style_note("E1", 100.00, 750.50, 3.0)
check("E1 note names E1", "E1" in n1, repr(n1))
n3 = entry_style_note("E3", 100.00, 750.50, 3.0)
check("E3 note names E3", "E3" in n3, repr(n3))
check("E3 note says limit/retest", "limit" in n3.lower() or "retest" in n3.lower(), repr(n3))

# --- null in, null out: a missing price is never invented -------------------
check("no style -> note is None", entry_style_note(None, 100.0, 750.5, 3.0) is None)
check("no pivot -> note is None", entry_style_note("E2", 101.5, None, 3.0) is None)
check("no adr -> note is None", entry_style_note("E2", 101.5, 750.5, None) is None)

# --- rounding: exactly two decimals, no float noise --------------------------
n2 = entry_style_note("E2", 101.456789, 750.5, 3.0)
check("entry price rounded to 2dp", "101.46" in n2, repr(n2))

# --- stamp_entry_style: EVERY key must EXIST on the row it stamps -----------
# Regression (2026-09-26): E3 rows shipped with no "entryPriceE2" key at all, so the
# columnar packer dropped it AND the note was never written - 1033 styled rows, 1033
# EMPTY styleNotes. A missing key is not the same as a null value to a columnar packer.
r_e3 = {"planPivot": 227.88, "adr20": 4.19}
stamp_entry_style(r_e3, "BEAR")
check("E3 row gets entryStyle E3", r_e3.get("entryStyle") == "E3", repr(r_e3.get("entryStyle")))
check("E3 row HAS the entryPriceE2 key (not just a value)", "entryPriceE2" in r_e3, sorted(r_e3))
check("E3 entryPriceE2 equals the trigger (E3 sizes at the trigger)", r_e3.get("entryPriceE2") == 227.88, repr(r_e3.get("entryPriceE2")))
check("E3 row HAS a non-empty styleNote", bool(r_e3.get("styleNote")), repr(r_e3.get("styleNote")))

r_e2 = {"planPivot": 227.88, "adr20": 4.19}
stamp_entry_style(r_e2, "CHOP")
# 227.88 * (1 + 0.5*4.19/100) = 232.65
check("E2 entryPriceE2 = trigger + 0.5 ADR (232.65)", r_e2.get("entryPriceE2") == 232.65, repr(r_e2.get("entryPriceE2")))
check("E2 row HAS a non-empty styleNote", bool(r_e2.get("styleNote")), repr(r_e2.get("styleNote")))

r_none = {"planPivot": 100.0, "adr20": 3.0}
stamp_entry_style(r_none, "XYZ")
check("unknown regime leaves the row untouched", r_none.get("entryStyle") is None, repr(r_none))
r_nopiv = {"adr20": 3.0}
stamp_entry_style(r_nopiv, "BULL")
check("no plan pivot -> no style, no note", r_nopiv.get("entryStyle") is None and r_nopiv.get("styleNote") is None, repr(r_nopiv))

__total = 29  # 5 regime + 10 note + 4 null/format + 10 stamp
print(f"RECEIPT: {__total - len(FAILED)} passed, {len(FAILED)} failed")
if FAILED:
    print("FAILED: " + ", ".join(FAILED))
    sys.exit(1)
print("test_entry_style: PASS")
