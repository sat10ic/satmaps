#!/usr/bin/env python
"""tools/build_gates_json.py — config/gates.json v1 from the frozen edge table.

Master spec §4.6 line 179 and Wave 3 step 3:
    "Edge table + stop sweet spots + character + DNA -> config/gates.json v1"
    "config/gates.json is versioned with a SHA stamped in the payload, plus a
     pre-commit hook and a nightly hash check."
    "Auto-downgrade on live drift; never auto-upgrade."
    "Fail-closed. Blocked names are visible in the Lab list, never in the Focus Zone."

THIS BUILDER IS FAIL-CLOSED AND DERIVED, NOT DECLARED:

  * It reads design/data/EDGE_TABLE_V2_CELLS.json - the machine-readable sidecar
    written by tools/build_edge_table_v2.py from the SAME cells it rendered into
    the markdown report. It never parses prose. The completion handoff counted
    "64 KEEP / 468 REJECT / 98 INSUFFICIENT" by parsing the report; the tables
    actually hold 134 KEEP / 30 REJECT / 0 INSUFFICIENT (DEC-018), so all three of
    its numbers were wrong. Deriving from cells makes that class of error
    impossible.
  * A cell is ADMITTED only if verdict == KEEP, which already means
    ciLo_val > 0 AND n_val >= 250 (master spec §4.6 / G1).
  * Anything missing, unparseable, or below threshold is NOT admitted. There is no
    default-allow path in this file. An absent input is a hard error, not an empty
    allow-list that silently reads as "everything is fine".
  * A SHA of the gates payload is stamped INSIDE the payload, so a payload that has
    been edited by hand fails its own hash check.

STOP SWEET SPOTS, CHARACTER AND DNA: master spec Wave 3 step 3 lists them as inputs
to gates.json. None of them has been computed yet (no stop-sweet-spot study, no
character study, no Stock DNA artifact exists in the tree). So this v1 records them
as EXPLICITLY ABSENT with a reason, and the gate that consumes them refuses to run
rather than defaulting to a guess. That is the fail-closed rule applied to itself.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELLS = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS.json")
OUT = os.path.join(ROOT, "config", "gates.json")

# The three studies Wave 3 step 3 requires alongside the edge table. Each is
# checked for existence; a missing one is recorded as absent WITH its consequence.
# A fourth flag matters and was missing at first: a study that EXISTS but reaches no
# conclusion must not be reported the same way as one that does. The stop-geometry
# study shipped a report on its first run and its gate then read "AVAILABLE" - while
# its own verdict says G3 IS INCOMPLETE, because the quantity that decides the
# question (how often each candidate stop is hit) is absent from the trades store.
# So each study is scanned for a CONCLUSIVE marker, and the gate reports
# PRESENT_BUT_INCONCLUSIVE for that case rather than AVAILABLE.
COMPANION_STUDIES = [
    # G3 is now the PATH RE-SIMULATION, not the fixed-exit study. The fixed-exit report
    # never carried a marker because it structurally could not conclude (DEC-024: its
    # "+8.705R winner" had 100% unchanged outcome signs), so pointing at it kept the gate
    # at NOT RUN for good reason. The path sweep CAN conclude and emits G3_COMPLETE.
    ("stop_sweet_spots", "design/REPORT_STOP_PATH_SWEEP_2026-09-26.md",
     "G3 stop geometry. Without it the Focus Zone cannot pick a stop distance, so the "
     "stop stays at the setup's own published level and the gate is reported NOT RUN.",
     "G3_COMPLETE"),   # the study must state this for the gate to call it conclusive
    # V2 is the scored character report: the V1 one used the defective net_r column
    # (DEC-028/DEC-031) and has no completion marker.
    ("character", "design/REPORT_CHARACTER_V2_2026-09-26.md",
     "G5 stock fit by character. Without it no name can be filtered on character, so "
     "character filtering is OFF and stated OFF rather than silently passing.",
     "G5_CHARACTER_COMPLETE"),
    # V3 is the scored artifact: it is the only stock_dna report produced from the
    # corrected R column AND the bar-walk clean flag. Pointing this at the V1 report made
    # a conclusive study read as inconclusive forever, because the marker is written to
    # whichever report actually ran (measured 2026-09-26: JSON conclusive:true while the
    # gate said NOT RUN, with the marker sitting in a file nothing referenced).
    ("stock_dna", "design/REPORT_STOCK_DNA_V3_2026-09-26.md",
     "G5 shrunk Stock DNA. Without it the DNA term is absent from every score, and the "
     "gate says the score is UNAVAILABLE rather than scoring on an incomplete model.",
     "G5_DNA_COMPLETE"),
]


def fail(msg: str) -> int:
    print(f"FAIL-CLOSED: {msg}", file=sys.stderr)
    return 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", default=CELLS)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--dry-run", action="store_true", help="print the payload, write nothing")
    args = ap.parse_args()

    if not os.path.exists(args.cells):
        return fail(
            f"no cell sidecar at {args.cells}. Run tools/build_edge_table_v2.py first. "
            "Refusing to write an empty gates file: an empty allow-list that is read as "
            "'all clear' is the exact failure this gate exists to prevent."
        )
    try:
        with open(args.cells, "r", encoding="utf-8") as f:
            src = json.load(f)
    except Exception as e:
        return fail(f"cell sidecar is unreadable: {e}")

    cells = src.get("cells")
    if not isinstance(cells, list) or not cells:
        return fail("cell sidecar carries no cells; refusing to write gates.json")

    min_ep = int(src.get("min_episodes", 250))
    conf = float(src.get("conf_level", 0.90))
    cells_sha = hashlib.sha256(
        json.dumps(cells, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    # ── the slippage ladder: Pillar C §11.3, an ADMISSION requirement (DEC-043) ──
    # The ladder showed the illiquid bucket goes NEGATIVE once a realistic fill cost is
    # charged, so admitting a cell on pre-slippage statistics alone would admit edges that
    # cost more to fill than they earn. A cell must survive the bucket slippage to be
    # admitted. FAIL-CLOSED: if the ladder is absent, it has NOT run, and its absence
    # cannot be read as "everything passes".
    slip_path = os.path.join(ROOT, "design", "data", "SLIPPAGE_LADDER.json")
    slip = None
    if not os.path.exists(slip_path):
        return fail("the slippage ladder is ABSENT at design/data/SLIPPAGE_LADDER.json. "
                    "Pillar C §11.3 requires it before a cell is admitted; its absence is "
                    "not a pass.")
    with open(slip_path, encoding="utf-8") as f:
        slip = json.load(f)
    if slip.get("r_column") != src.get("r_column"):
        return fail(f"the slippage ladder was run on {slip.get('r_column')!r} but the cells "
                    f"were scored on {src.get('r_column')!r}; a ladder on a different "
                    "outcome column would be testing a different question.")
    # cell key -> survives the 1x ladder
    slip_ok = set()
    slip_tested = set()
    for c in slip.get("per_cell", []):
        k = (c.get("family"), c.get("regime"), c.get("style"), c.get("policy"))
        slip_tested.add(k)
        if c.get("survives_1x"):
            slip_ok.add(k)
    print(f"  slippage ladder (Pillar C §11.3, on {slip.get('r_column')}): "
          f"{len(slip_ok)} of {len(slip_tested)} tested cells survive 1x")

    # ── admit only KEEP cells, and re-verify each one rather than trusting the flag ──
    admitted, rejected_reasons = [], defaultdict(int)
    for c in cells:
        fam, reg, sty, pol = c.get("family"), c.get("regime"), c.get("style"), c.get("policy")
        if not all([fam, reg, sty, pol]):
            rejected_reasons["incomplete key"] += 1
            continue
        n_val, lo = c.get("n_val"), c.get("ciLo_val")
        if c.get("verdict") != "KEEP":
            rejected_reasons[f"verdict={c.get('verdict')}"] += 1
            continue
        if n_val is None or int(n_val) < min_ep:
            rejected_reasons[f"n_val < {min_ep}"] += 1
            continue
        if lo is None or float(lo) <= 0:
            rejected_reasons["ciLo <= 0"] += 1
            continue
        # Pillar C: the edge must survive the fill cost. A cell that dies under the
        # §11.3 bucket slippage is not an edge the desk can trade.
        if (fam, reg, sty, pol) not in slip_ok:
            rejected_reasons["fails the Pillar C slippage ladder"] += 1
            continue
        admitted.append({
            "family": fam, "regime": reg, "style": sty, "policy": pol,
            "n_val": int(n_val),
            "mean_val": round(float(c.get("mean_val") or 0.0), 4),
            "ciLo_val": round(float(lo), 4),
            "ciHi_val": round(float(c.get("ciHi_val") or 0.0), 4),
        })

    # ── the effective policy per (family, regime): the best admitted style+policy ──
    # Ordered by ciLo (the conservative bound), NOT by mean. Master spec G1 is
    # "mean R CI lower bound > 0, not the median" - so the ordering must use the
    # same statistic the admission test used, or the gate would pick a cell on a
    # different rule than the one it was admitted by.
    best = {}
    for a in admitted:
        k = (a["family"], a["regime"])
        cur = best.get(k)
        if cur is None or (a["ciLo_val"], a["mean_val"]) > (cur["ciLo_val"], cur["mean_val"]):
            best[k] = a

    # ── the companion studies: present, inconclusive, or absent ──
    studies = {}
    for name, rel, consequence, marker in COMPANION_STUDIES:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            studies[name] = {
                "artifact": rel, "present": False, "status": "ABSENT",
                "conclusive": False,
                "required_marker": marker,
                "consequence_if_absent": consequence,
            }
            continue
        try:
            body = open(p, "r", encoding="utf-8", errors="replace").read()
        except Exception as e:
            body = ""
        # A study that ran but reached no conclusion says so in its own verdict. The
        # gate reports that, and keeps the consequence in force.
        conclusive = marker in body
        studies[name] = {
            "artifact": rel,
            "present": True,
            "status": "AVAILABLE" if conclusive else "PRESENT_BUT_INCONCLUSIVE",
            "conclusive": conclusive,
            "required_marker": marker,
            "consequence_if_absent": None if conclusive else consequence,
            "why_inconclusive": None if conclusive else
                f"the report does not contain the marker {marker!r}, so this study has not "
                "closed its question. It is present, and the gate it feeds is still NOT RUN.",
        }

    gates = {
        "version": 1,
        "generated": datetime.datetime.now().astimezone().isoformat(),
        "attribution_id": src.get("attribution_id"),
        "policy": {
            "fail_closed": True,
            "auto_upgrade": False,
            "auto_downgrade": True,
            "admission_rule": f"ciLo_val > 0 AND n_val >= {min_ep} on the validation split",
            "ordering_statistic": "ciLo_val",
            "val_start": src.get("val_start"),
            "confidence_level": conf,
            "bootstrap_resamples": src.get("n_bootstrap"),
            "blocked_names_visible_in_lab": True,
        },
        "provenance": {
            "cells_source": "design/data/EDGE_TABLE_V2_CELLS.json",
            "cells_attribution_id": src.get("attribution_id"),
            "cells_sha256": cells_sha,
            "trades_source": src.get("source"),
            "config_counter_n": src.get("config_counter_n"),
            "note": ("Derived from computed cells, never parsed from the markdown report. "
                     "The report's own prose summary was counted wrong once already "
                     "(DEC-018: claimed 64/468/98 against an actual 134/30/0)."),
        },
        "admission_tally": {
            "cells_evaluated": len(cells),
            "admitted": len(admitted),
            "not_admitted": len(cells) - len(admitted),
            "not_admitted_by_reason": dict(sorted(rejected_reasons.items())),
            "source_tally": src.get("tally"),
        },
        "companion_studies": studies,
        "policy_matrix": {
            f"{fam}|{reg}": {
                "style": a["style"], "policy": a["policy"],
                "n_val": a["n_val"], "mean_val": a["mean_val"],
                "ciLo_val": a["ciLo_val"], "ciHi_val": a["ciHi_val"],
            }
            for (fam, reg), a in sorted(best.items())
        },
        "admitted_cells": sorted(
            admitted, key=lambda a: (a["family"], a["regime"], a["style"], a["policy"])
        ),
        # "unavailable" means the gate cannot run - which covers BOTH a study that is
        # absent and one that ran without closing its question. Only a study that
        # emitted its completeness marker can take its gate out of this list.
        "unavailable_gates": [k for k, v in studies.items()
                              if v["status"] != "AVAILABLE"],
        "inconclusive_studies": [k for k, v in studies.items()
                                 if v["status"] == "PRESENT_BUT_INCONCLUSIVE"],
    }

    # ── the SHA lives INSIDE the payload (master spec line 179) ──
    body = json.dumps(gates, sort_keys=True, separators=(",", ":"))
    gates["payload_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()

    txt = json.dumps(gates, indent=1)
    if args.dry_run:
        print(txt)
        return 0

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(txt + "\n")

    t = gates["admission_tally"]
    print(f"wrote {os.path.relpath(args.out, ROOT)}")
    print(f"  version 1 · fail_closed · payload_sha256 {gates['payload_sha256'][:16]}…")
    print(f"  cells evaluated {t['cells_evaluated']} · admitted {t['admitted']} · "
          f"not admitted {t['not_admitted']}")
    print(f"  by reason: {t['not_admitted_by_reason']}")
    print(f"  policy_matrix entries (family x regime): {len(gates['policy_matrix'])}")
    if gates["unavailable_gates"]:
        # distinguish the two reasons, so a reader is never told a present study is absent
        absent = [k for k, v in gates["companion_studies"].items() if v["status"] == "ABSENT"]
        incon = [k for k, v in gates["companion_studies"].items()
                 if v["status"] == "PRESENT_BUT_INCONCLUSIVE"]
        if incon:
            print(f"  NOT RUN (ran, did not conclude): {', '.join(incon)}")
        if absent:
            print(f"  NOT RUN (absent, fail-closed): {', '.join(absent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
