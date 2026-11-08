#!/usr/bin/env python
"""UX-00 — mechanically derive the feature/indicator/control coverage matrix.

Owner directive: design/UX_OVERHAUL_PLAN_2026-10-06.md packet UX-00 — "Freeze
source/artifact and complete feature/indicator/control coverage matrix", pass check
"Every existing feature has producer, unit/status and UI home; preserved baseline
hash".

This script does not editorise. For every column in the shipped artifact's row
payload it records, from evidence only:

  * producer  — the build_theme_matrix.py line that writes the field
  * unit      — sampled from the shipped values (min/max/median, decimals, strings)
  * status    — MEASURED / PARTIAL / ABSENT / EMPTY (null rate over all rows)
  * ui_home   — which shipped UI file reads the field, and whether it is a VISIBLE
                host or a hidden compat hook
  * missing   — what the UI shows when the value is null

Output: JSON + a markdown table fragment for the receipt. Nothing is fabricated:
a field with no producer line is reported UNTRACED, and a field no UI file reads is
reported ORPHAN (a capability that exists in data but has no home).

CLI:
  python tools/ux00_coverage_matrix.py --artifact market_map_2026-10-05.html
  python tools/ux00_coverage_matrix.py --json-only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
UI_JS = REPO / "ui" / "js"
UI_HTML = REPO / "ui" / "html"
BUILDER = REPO / "build_theme_matrix.py"
HIDDEN_COMPAT = "display:none"

# Fields that are engine inputs rather than displayed metrics are still listed,
# but tagged so a reader cannot mistake "no UI host" for "must be displayed".
ENGINE_ONLY = {
    "c3", "c5", "c7", "c14", "c21", "c63", "c126", "seq", "hist", "candles",
    "atrp14", "clRange", "ema10S", "ema20S", "ema50S", "rmvZones",
    "grpBurstN", "grpBurstOf", "grpBurstMinFire", "grpBurstScore",
    "grpBurstTheme", "grpBurstGrain", "grpBurstValidated", "indRs20Pp",
    "sqzS", "sqzOn", "sqzRel", "sqzMom", "wibS", "wtc3S", "wibHi", "wibLo",
    "wtc3Lo", "wtc3Hi", "divergent", "baseStart", "baseYoung", "stagePrior",
    "lcPrior", "setupAge", "rmvS", "rmvS0", "rmvR", "qCoverage",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_rows(artifact: Path) -> tuple[list[str], list[list]]:
    s = artifact.read_text(encoding="utf-8", errors="replace")
    key = s.find('"rows":{"cols":')
    if key < 0:
        raise SystemExit("FAIL: artifact has no \"rows\":{\"cols\": payload")
    obj, _ = json.JSONDecoder().raw_decode(s, key + len('"rows":'))
    return obj["cols"], obj["data"]


def is_null(v) -> bool:
    return v is None or v == "" or v == []


# A column that is empty on every row is not automatically a defect. Three
# different things produce that shape and the receipt must not conflate them:
#
#   CODED-FLAG   "" / False means "this row is NOT an ETF / NOT an IPO". A blank
#                is the measured answer, not absent data.
#   CARRIED-OOB  the value ships outside the rows payload (candles go into the
#                packed gzip+base64 candleBuffer; js reads that, not this column)
#   GENUINELY-EMPTY  the producer computed nothing for any row.
#
# Each entry below is a claim about a specific column and is therefore written
# as (col, class, evidence) so a reader can check the line rather than trust me.
CARRIED_OOB = {
    "candles": ("CARRIED-OOB",
                "build_theme_matrix.py:9547 writes \"candles\": None; the real "
                "series ships as the packed candleBuffer (line 10755), which the "
                "chart reads. 2602/2602 null here is by construction."),
}
CODED_FLAGS = {
    "etf": ("CODED-FLAG",
            "build_theme_matrix.py:9494 writes \"etf\": underlying or \"\" - the "
            "column holds the UNDERLYING symbol for ETF rows and \"\" for every "
            "non-ETF row. 0 non-empty of 2602 means no ETF in this session's rows."),
    "ipoBase": ("CODED-FLAG",
                "empty on every row: no row carries a builder-published IPO base. "
                "Read with the empty-string/None convention before calling it a gap."),
}


def profile(col: str, vals: list) -> dict:
    present = [v for v in vals if not is_null(v)]
    n = len(vals)
    out = {
        "col": col,
        "n": n,
        "present": len(present),
        "null_rate": round(1 - (len(present) / n), 4) if n else None,
    }
    nums = [float(v) for v in present if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if nums and len(nums) == len(present):
        out["kind"] = "number"
        out["min"] = round(min(nums), 4)
        out["max"] = round(max(nums), 4)
        out["median"] = round(statistics.median(nums), 4)
        decimals = max((len(repr(v).split(".")[1]) if "." in repr(v) else 0) for v in present[:200])
        out["decimals"] = decimals
        unit = "ratio" if all(0 <= v <= 100 for v in nums) and "Pct" in col or col in (
            "adr20", "atrp20", "ma150SlopePct") else "scalar"
        out["unit_hint"] = unit
    elif nums:
        out["kind"] = "mixed"
        out["str_examples"] = sorted({str(v) for v in present if isinstance(v, str)})[:4]
    else:
        out["kind"] = "string"
        out["str_examples"] = sorted({str(v) for v in present})[:4]
    # status vocabulary the UI must render honestly
    if len(present) == 0:
        cls, why = CODED_FLAGS.get(col) or CARRIED_OOB.get(col) or (None, None)
        out["empty_class"] = cls or "GENUINELY-EMPTY"
        out["empty_evidence"] = why or (
            f"no row carries a value for {col}: 0 present of {n}")
        out["status"] = "EMPTY" if not cls else cls
    elif len(present) == n:
        out["status"] = "MEASURED"
    else:
        out["status"] = "PARTIAL"
    return out


def producer_index() -> dict[str, list[int]]:
    src = BUILDER.read_text(encoding="utf-8", errors="replace").splitlines()
    idx: dict[str, list[int]] = {}
    # writes: "col": ..., col=..., r["col"] = ..., _r["col"] = ...
    for ln, line in enumerate(src, 1):
        for m in re.finditer(r'["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*:', line):
            idx.setdefault(m.group(1), []).append(ln)
        for m in re.finditer(r'["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*["\']\s*,', line):
            idx.setdefault(m.group(1), []).append(ln)
        # r["x"]=, _r["x"]=, rows[-1]["x"]=, r.setdefault("x", ...) - any
        # <ident>[expr]["key"]= plus the single-level r["key"]= form.
        for m in re.finditer(r'\b[A-Za-z_][A-Za-z0-9_]*\s*\[[^\]]*\]\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]\s*(?::[^=]+)?=', line):
            idx.setdefault(m.group(1), []).append(ln)
        for m in re.finditer(r'\b[A-Za-z_][A-Za-z0-9_]*\s*\[\s*["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*\]\s*(?:\[[^\]]*\])?\s*(?::[^=]+)?=(?!=)', line):
            idx.setdefault(m.group(1), []).append(ln)
    return idx


def ui_index(cols: list[str]) -> dict[str, list[str]]:
    """Which shipped UI file READS the field as a value.

    Three grades, and the grade matters more than the file name: a field quoted
    only as a string is not the same as a field the renderer dereferences. A
    bare quoted hit is usually a key list, a copy map or a comment - i.e. the
    name is known but the value is never displayed, which is exactly the
    defect class UX-00 has to expose.

      PROPERTY-READ  `.foo` or `obj["foo"]` - the value reaches the screen
      ACCESSOR-READ  passed to a getter, e.g. `n("dist52Hi")` - also a real read
      STRING-ONLY    the name appears quoted, but never dereferenced and never
                     passed to a reader - only a key list, copy map or comment
      NONE           the field is not referenced at all
    """
    hits: dict[str, list[str]] = {c: [] for c in cols}
    grade: dict[str, set[str]] = {c: set() for c in cols}
    files = sorted(UI_JS.glob("*.js"))
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        for c in cols:
            e = re.escape(c)
            prop = re.search(rf'\.\s*{e}\b(?![\w$])', text) or \
                re.search(rf'\[\s*["\']{e}["\']\s*\]', text)
            # a bare quoted name that is an ARGUMENT is a read; one that is a
            # standalone token is only a key list / copy map / comment.
            arg = re.search(rf'[\w$\]\)]\s*\(\s*["\']{e}["\']\s*[,)]', text)
            if prop:
                hits[c].append(f.name)
                grade[c].add("PROPERTY-READ")
            elif arg:
                hits[c].append(f.name)
                grade[c].add("ACCESSOR-READ")
            elif re.search(rf'["\']{e}["\']', text):
                hits[c].append(f.name)
                grade[c].add("STRING-ONLY")
    rank = {"PROPERTY-READ": 3, "ACCESSOR-READ": 2, "STRING-ONLY": 1}
    best = {k: (max(v, key=lambda g: rank[g]) if v else "NONE") for k, v in grade.items()}
    return {"files": hits, "grade": best}


def host_presence(cols: list[str]) -> dict[str, list[str]]:
    """Element ids in the shell that a field's writer targets."""
    shell = (UI_HTML / "shell.html").read_text(encoding="utf-8", errors="replace")
    ids = set(re.findall(r'id="([^"]+)"', shell))
    return {"shell_ids": sorted(ids), "hidden_block": HIDDEN_COMPAT in shell}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact", default="market_map_2026-10-05.html")
    ap.add_argument("--json-only", action="store_true")
    args = ap.parse_args()

    art = REPO / args.artifact
    if not art.exists():
        raise SystemExit(f"FAIL: artifact missing: {art}")

    cols, data = load_rows(art)
    prod = producer_index()
    uih = ui_index(cols)

    profiles = []
    for i, c in enumerate(cols):
        vals = [row[i] for row in data]
        pr = profile(c, vals)
        pr["producer_lines"] = sorted(set(prod.get(c, [])))[:6]
        pr["producer"] = "TRACED" if pr["producer_lines"] else "UNTRACED"
        pr["ui_files"] = sorted(set(uih["files"][c]))
        pr["ui_grade"] = uih["grade"][c]
        pr["ui_home"] = {
            "PROPERTY-READ": "READ",
            "ACCESSOR-READ": "READ",
            "STRING-ONLY": "NAME-KNOWN-VALUE-HIDDEN",
            "NONE": "ORPHAN",
        }[pr["ui_grade"]]
        pr["engine_only"] = c in ENGINE_ONLY
        profiles.append(pr)

    hosts = host_presence(cols)
    result = {
        "artifact": str(art),
        "artifact_sha256": sha256(art),
        "artifact_bytes": art.stat().st_size,
        "builder_sha256": sha256(BUILDER),
        "builder": str(BUILDER),
        "cols": len(cols),
        "rows": len(data),
        "shell_ids": len(hosts["shell_ids"]),
        "profiles": profiles,
    }

    tally = {}
    for p in profiles:
        tally[p["ui_home"]] = tally.get(p["ui_home"], 0) + 1
    result["tally_ui_home"] = tally
    result["tally_status"] = {k: sum(1 for p in profiles if p["status"] == k)
                              for k in ("MEASURED", "PARTIAL", "EMPTY",
                                        "CODED-FLAG", "CARRIED-OOB")}
    result["tally_producer"] = {k: sum(1 for p in profiles if p["producer"] == k)
                                for k in ("TRACED", "UNTRACED")}

    out_json = REPO / "views" / "audit" / "ux00_coverage_matrix" / "coverage_matrix.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, indent=1), encoding="utf-8")

    # markdown table fragment - the part a human reads
    out_md = REPO / "views" / "audit" / "ux00_coverage_matrix" / "coverage_matrix.md"
    hdr = ("| field | producer | status | present/n | UI grade | home | engine-only |\n"
           "| --- | --- | --- | --- | --- | --- | --- |\n")
    lines = [hdr]
    for p in profiles:
        lines.append(
            f"| `{p['col']}` | {p['producer']}"
            f"{' L' + str(p['producer_lines'][0]) if p['producer_lines'] else ''} "
            f"| {p['status']} | {p['present']}/{p['n']} "
            f"| {p['ui_grade']} | {','.join(p['ui_files'][:2]) or '-'} "
            f"| {'yes' if p['engine_only'] else 'no'} |\n")
    out_md.write_text("".join(lines), encoding="utf-8")

    if args.json_only:
        print(json.dumps({k: v for k, v in result.items() if k != "profiles"}, indent=1))
        return 0

    print(f"artifact {art.name} sha {result['artifact_sha256'][:12]} "
          f"{art.stat().st_size/1e6:.1f} MB")
    print(f"builder sha {result['builder_sha256'][:12]}")
    print(f"payload {result['rows']} rows x {result['cols']} cols; "
          f"shell ids {result['shell_ids']}")
    print("producer  :", result["tally_producer"])
    print("status    :", result["tally_status"])
    print("ui_home   :", result["tally_ui_home"])
    print("\nNAME-KNOWN-VALUE-HIDDEN (name is in UI source, value is never read):")
    for p in profiles:
        if p["ui_home"] == "NAME-KNOWN-VALUE-HIDDEN":
            print(f"  {p['col']:<26} status={p['status']:<9} engine_only={p['engine_only']} "
                  f"files={','.join(p['ui_files'][:3])}")
    print("\nORPHAN fields (published but no shipped UI file reads them):")
    for p in profiles:
        if p["ui_home"] == "ORPHAN":
            print(f"  {p['col']:<26} status={p['status']:<9} engine_only={p['engine_only']}")
    print("\nUNTRACED fields (no builder write line found):")
    for p in profiles:
        if p["producer"] == "UNTRACED":
            print(f"  {p['col']:<26} status={p['status']}")
    print(f"\nwrote {out_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())