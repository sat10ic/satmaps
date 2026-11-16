#!/usr/bin/env python3
"""Trace every number in design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md to a source.

Extracts integers of 3+ digits (commas allowed, Indian grouping too), every decimal,
every percentage and every 'x' lift from the report, and confirms each one appears, to
the printed precision, somewhere in the sources:
  - the result JSON files of the studies, including the later ones of sections 20 to 25 (every numeric leaf, and numbers written
    inside their strings), a fraction may appear printed as a percentage (x100);
  - the three study reports (ASYMMETRY_MAP_2026-11-13.md, EXPLOSION_SIGNS_2026-11-14.md, COMBINED_FACTORS_2026-11-14.md);
  - the studies' dated TASKS.md entries (13 Nov asymmetry map, 14 Nov explosions, 14 Nov combined factors).
Signs are ignored (a printed -0.272 matches a source -0.2719 or 0.2719).
Prints every number it cannot trace; exit 1 if any.

Run from SatMaps/: python tools/research/check_asym_edge_report.py
"""
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "design" / "ASYMMETRIC_EDGE_STUDIES_2026-11-14.md"
JSONS = ["design/data/asym_map.json", "design/data/asym_portfolio.json", "web/public/data/asym_board.json",
         "design/data/paper_ledger_asym.json", "design/data/explosion_signs.json", "web/public/data/explosion_watch.json",
         "design/data/combo_factors.json", "web/public/data/combo_pool.json",
         # the later studies (sections 20 to 24, added 16 Nov 2026)
         "design/data/followup_tests.json", "design/data/ride_the_wave.json", "design/data/chain_fix_comparison.json",
         "design/data/rs_group_strength.json", "design/data/rs_group_audit_extra.json",
         "design/data/paper_ledger_who.json", "design/data/paper_ledger_wave.json",
         # the 16 Nov correction (section 25): the first-entry check of studies 1 and 2, its independent audit, and the correction layer
         "design/data/first_entry_check_s12.json", "design/data/first_entry_check_s12_audit.json", "design/data/tier_corrections.json"]
MDS = ["design/ASYMMETRY_MAP_2026-11-13.md", "design/EXPLOSION_SIGNS_2026-11-14.md", "design/COMBINED_FACTORS_2026-11-14.md"]
TASK_HEADS = ("## 2026-11-14 (cloud) Combined-factor study",
              "## 2026-11-14 (cloud) Upper-circuit precursor study",
              "## 2026-11-13 (cloud) Asymmetry map rounds 2 to 4",
              "## 2026-11-13 (cloud) Asymmetry map: every setup measured")

# Tokens stripped before extraction (not results), each with its reason.
STRIP = [
    (r"^#+ \d+\.", "section number in a heading"),
    (r"^\d+\. ", "numbered-list marker"),
    (r"attr-satmaps-cloud-[a-z-]+-\d{8}-\d{3}", "Attribution-ID lines (first and updates)"),
    (r"\b\d{4}-\d{2}-\d{2}\b", "ISO date"),
    (r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*(?: \d{4})?\b", "written date"),
    (r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}\b", "month and year"),
    (r"\b20\d\dQ[1-4]\b", "calendar quarter label"),
    (r"\b(?:2010|2024|2025|2026)\b", "calendar year (2010 = the local store's first year; 2024-2026 = the window)"),
    (r"`[^`]*`", "file path, key or command in backticks"),
    (r"\d{1,2}:\d{2}", "clock time"),
]

NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)(%|x|R)?(?![\w])")


STRIPPED = {why: 0 for _p, why in STRIP}


def report_numbers(text):
    found = []
    for ln_no, line in enumerate(text.splitlines(), 1):
        work = line
        for pat, why in STRIP:
            STRIPPED[why] += sum(1 for m in re.finditer(pat, work) if re.search(r"\d", m.group(0)))
            work = re.sub(pat, " ", work)
        for m in NUM.finditer(work):
            tok, suf = m.group(1), (m.group(2) or "").replace("R", "")
            plain = tok.replace(",", "")
            is_dec = "." in plain
            if not (is_dec or suf or len(plain) >= 3 or "," in tok):
                continue
            found.append((ln_no, tok + suf, plain))
    return found


def walk(x, acc):
    if isinstance(x, bool) or x is None:
        return
    if isinstance(x, (int, float)):
        acc.append(float(x))
    elif isinstance(x, str):
        for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", x):
            acc.append(float(m.group(0).replace(",", "")))
    elif isinstance(x, dict):
        for k, v in x.items():
            walk(k, acc)
            walk(v, acc)
    elif isinstance(x, list):
        for v in x:
            walk(v, acc)


def task_text():
    lines = (ROOT / "TASKS.md").read_text().splitlines()
    keep, on = [], False
    for ln in lines:
        if ln.startswith("## "):
            on = ln.startswith(TASK_HEADS)
        if on:
            keep.append(ln)
    return "\n".join(keep)


def keyset(values):
    keys = set()
    for v in values:
        for mult in (1.0, 100.0):
            dv = Decimal(repr(abs(v) * mult))
            for d in range(0, 5):
                q = Decimal(1).scaleb(-d)
                keys.add(str(dv.quantize(q, rounding=ROUND_HALF_UP)))
                keys.add(str(dv.quantize(q, rounding=ROUND_HALF_EVEN)))
                keys.add(f"{abs(v) * mult:.{d}f}")
    return keys


def main():
    vals = []
    for p in JSONS:
        walk(json.loads((ROOT / p).read_text()), vals)
    for p in MDS:
        walk((ROOT / p).read_text(), vals)
    walk(task_text(), vals)
    keys = keyset(vals)
    nums = report_numbers(REPORT.read_text())
    untraced = [(ln, tok) for ln, tok, plain in nums if plain not in keys]
    print(f"numbers extracted: {len(nums)}")
    print(f"traced to a source: {len(nums) - len(untraced)}")
    print("stripped before extraction (allow-list, count: reason):")
    for why, c in STRIPPED.items():
        print(f"  {c:4d}  {why}")
    if untraced:
        print(f"UNTRACED: {len(untraced)}")
        for ln, tok in untraced:
            print(f"  line {ln}: {tok}")
        sys.exit(1)
    print("UNTRACED: 0")


if __name__ == "__main__":
    main()
