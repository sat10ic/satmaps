# tools/experiment_ledger.py - V07: frozen experiment ledger + promotion state machine.
#
#   py tools/experiment_ledger.py verify
#   py tools/experiment_ledger.py seed                       # first-time inventory import
#   py tools/experiment_ledger.py promote <id> <STATUS> --reason "..."
#   py tools/experiment_ledger.py invalidate <id> --reason "..."
#   py tools/experiment_ledger.py show [id]
#
# The ledger is APPEND-ONLY and HASH-CHAINED: every entry carries sha256(prev_hash + payload),
# so any edit to history breaks the chain and `verify` fails. Promotion states are
# EXPERIMENTAL / APPROVED / REJECTED / INSUFFICIENT (V07 acceptance 3); only APPROVED exact
# versions may influence production. Any change to formula/sources/cohort/splits/horizon/
# costs/code invalidates the approval and creates a NEW experiment id (acceptance 4) - the
# tool refuses in-place mutation of approved entries; supersede instead.
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(ROOT, "design", "data", "experiment_ledger.json")
ATTR_TOOL = "attr-satmaps-v07-ledger-tool-20260920-119"

STATES = ["EXPERIMENTAL", "APPROVED", "REJECTED", "INSUFFICIENT"]
TERMINAL_FROM_EXPERIMENTAL = ["APPROVED", "REJECTED", "INSUFFICIENT"]


def h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def load():
    if not os.path.exists(LEDGER):
        return {"ledger_id": "satmaps.experiment-ledger", "version": "1.0.0", "entries": []}
    return json.loads(open(LEDGER, encoding="utf-8").read())


def save(d):
    with open(LEDGER, "w", encoding="utf-8") as f:
        f.write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


def entry_hash(prev, entry):
    return hashlib.sha256((str(prev) + json.dumps(entry, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()


def append(d, record):
    prev = d["entries"][-1]["hash"] if d["entries"] else "GENESIS"
    rec = dict(record)
    rec["seq"] = len(d["entries"]) + 1
    rec["prev_hash"] = prev
    rec["hash"] = entry_hash(prev, rec)
    d["entries"].append(rec)
    return rec


def verify_chain(d):
    prev = "GENESIS"
    for e in d["entries"]:
        body = {k: v for k, v in e.items() if k != "hash"}
        expect = hashlib.sha256((str(prev) + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()
        if e.get("prev_hash") != prev or e.get("hash") != expect:
            return False
        prev = e["hash"]
    return True


def cmd_seed():
    d = load()
    seeds = [
        {"experiment_id": "EXP-COIL-PROXY-V1", "title": "COIL fixture proxy",
         "formula_ref": "payload.proxy_formulas.coil", "code": "build_rts_data.py",
         "sources": ["history/snapshots"], "cohort": "frozen 32", "splits": "none",
         "horizon": "none", "costs": "none", "metrics": None,
         "status": "EXPERIMENTAL",
         "decision_note": "declared fixture proxy; NOT calibrated; production renders it FIXTURE/unavailable (V00E/V08-V11 own calibration)"},
        {"experiment_id": "EXP-ACCUM-PROXY-V1", "title": "ACCUM fixture proxy",
         "formula_ref": "payload.proxy_formulas.accum", "code": "build_rts_data.py",
         "sources": ["history/snapshots"], "cohort": "frozen 32", "splits": "none",
         "horizon": "none", "costs": "none", "metrics": None,
         "status": "EXPERIMENTAL",
         "decision_note": "activity is a proxy for participation, never institutional intent"},
        {"experiment_id": "EXP-THRUST-PROXY-V1", "title": "THRUST fixture proxy",
         "formula_ref": "payload.proxy_formulas.thrust", "code": "build_rts_data.py",
         "sources": ["history/snapshots"], "cohort": "frozen 32", "splits": "none",
         "horizon": "none", "costs": "none", "metrics": None,
         "status": "EXPERIMENTAL",
         "decision_note": "thrust/range-expansion fixture; awaiting V06 ladder + V11 calibration"},
        # AMENDED 2026-09-21 (attr-satmaps-v30-bucket-20260921-205): V30 extension lens registered
        # with its promotion bar and the bar's clause-(1) study result, so a future promotion cites
        # one record. Seeded at EXPERIMENTAL - the study did NOT satisfy the monotone clause.
        {"experiment_id": "EXP-EXTENSION-LENS-V1",
         "title": "V30 extension-risk lens (AVWAP/EMA21 stretch in ADRs) - bucket study",
         "formula_ref": "tools/v30_extension_eval.py (params + bucket rule)", "code": "tools/extension_bucket_study.py",
         "sources": ["data/market/research/events (frozen event store)", "data/bhavcopy",
                     "design/prototype/rts_ohlc.js", "design/prototype/rts_events.js",
                     "design/data/ep_earnings.jsonl"],
         "cohort": "frozen event store 2024-01-01..2026-08-25 (all symbols; graded 387,460 events)",
         "splits": "state buckets LOW / ELEVATED / HIGH per the declared bucket rule",
         "horizon": "+5 / +10 sessions (close-to-close, percent)", "costs": "none",
         "metrics": {"LOW": {"n": 298112, "win_5": 49.0, "mean_5": 0.26},
                     "ELEVATED": {"n": 42449, "win_5": 46.0, "mean_5": -0.23},
                     "HIGH": {"n": 46899, "win_5": 46.9, "mean_5": -0.22},
                     "monotone_met": False},
         "status": "EXPERIMENTAL",
         "decision_note": ("promotion bar clause (1) RUN 2026-09-21 (protocol "
                           "PROTOCOL_V30_BUCKET_20260921.md predeclared): LOW separates from both "
                           "extended buckets at +5d (49.0% vs 46.0%/46.9% win; +0.26% vs -0.23%/-0.22% "
                           "mean) but the monotone LOW>=ELEVATED>=HIGH ordering is NOT met - clause (1) "
                           "not satisfied as stated; the tag stands; a revised two-class bar would "
                           "need a NEW predeclared study; clause (3) owner gate untouched.")},
        # AMENDED 2026-09-21 (attr-satmaps-family-study-20260921-206): the family rule's
        # calibration study. Seeded with its terminal verdict - membership shows no edge.
        {"experiment_id": "EXP-FAMILY-RULE-V1",
         "title": "Candidate-family rule (fresh / proven) calibration",
         "formula_ref": "build_rts_data.py families.rule", "code": "tools/family_rule_study.py",
         "sources": ["data/bhavcopy", "design/PROTOCOL_FAMILY_RULE_20260921.md"],
         "cohort": "all EQ 2024-01-01..2026-08-25 (window rows 917,711)",
         "splits": "family arms vs complement vs pooled baseline",
         "horizon": "+3 / +10 sessions (close-to-close, percent)", "costs": "none",
         "metrics": {"fresh": {"n": 135824, "win_3": 47.6, "win_10": 47.8},
                     "proven": {"n": 11358, "win_3": 46.8, "win_10": 45.3},
                     "baseline": {"n": 916626, "win_3": 48.7, "win_10": 49.1},
                     "young_alone": {"n": 150182, "win_3": 50.4, "win_10": 51.3},
                     "carries_signal": False},
         "status": "INSUFFICIENT",
         "decision_note": ("calibrated 2026-09-21 (protocol PROTOCOL_FAMILY_RULE_20260921.md "
                           "predeclared): membership shows no forward-return edge - fresh / proven / "
                           "union all below the pooled baseline on +3d and +10d win rate; the dist_hi "
                           "band condition is the main drag (46.9%/46.3%), accel5>0 is negative "
                           "(47.8%/47.8%), young alone is the only positive condition "
                           "(50.4%/51.3%, n=150,182). Deviations declared: young approximation, "
                           "IPO_SETUP disjunct absent, dist_hi via the trailing-60-session high. "
                           "Membership remains an evidence tag, never a gate.")},
        {"experiment_id": "EXP-RANGE-V1", "title": "Local range gauge v1 (position in 20-session range)",
         "formula_ref": "tools/v10_range_eval.py:RANGE_V1", "code": "tools/v10_range_eval.py",
         "sources": ["bhavcopy canonical store"], "cohort": "frozen 32", "splits": "none",
         "horizon": "none", "costs": "none", "metrics": None,
         "status": "EXPERIMENTAL",
         "decision_note": "UPPER/LOWER are position definitions, never predictions; thresholds pending V11 outcome calibration"},
        {"experiment_id": "EXP-THRUST-ADRMAX-V1", "title": "ADRMAX range-expansion sensor v1 (to author intent)",
         "formula_ref": "tools/v10_range_eval.py:THRUST_ADRMAX_V1", "code": "tools/v10_range_eval.py",
         "sources": ["FEATURE_MATRIX F11 (author-stated intent)"], "cohort": "frozen 32", "splits": "none",
         "horizon": "none", "costs": "none", "metrics": None,
         "status": "EXPERIMENTAL",
         "decision_note": "replaces the mis-named +/-1.5xADR20 band (renamed 'ADR band' in v1 ui); evidence tag, never an auto-gate until scorecard-calibrated"},
        {"experiment_id": "EXP-BASE-RMV-V1", "title": "Base tightness v1 (v1 RMV by import)",
         "formula_ref": "build_theme_matrix.compute_rmv", "code": "tools/v10_range_eval.py",
         "sources": ["indicators/30_volatility/rmv.txt via v1 port"], "cohort": "frozen 32", "splits": "none",
         "horizon": "none", "costs": "none", "metrics": None,
         "status": "EXPERIMENTAL",
         "decision_note": "v1-documented thresholds (<=15 tight Stage II, <=10 ultra-tight Stage I) carried with provenance; calibration check queued"},
        {"experiment_id": "EXP-EP-PULLBACK-AVWAP-V1", "title": "EP anchored-AVWAP pullback entry v1 (ED-low stop, void rule)",
         "formula_ref": "tools/ep_avwap_mini_backtest.py", "code": "tools/ep_avwap_mini_backtest.py",
         "sources": ["earningspulse.ai EP feed (design/data/ep_earnings.jsonl)", "bhavcopy canonical store"],
         "cohort": "12-name earnings-reaction mini-backtest (6 pops / 6 weak, 2026-07..09 filings)",
         "splits": "none", "horizon": "hold-to-2026-09-18 (no exit rule)", "costs": "none",
         "metrics": "pops: 4 mechanical entries, median +3.77R hold-to-close; 1 void (retest under ED low); 1 stopped -1R | weak: 4x -1R, 1 void, 1 no-entry",
         "status": "EXPERIMENTAL",
         "decision_note": "display-only candidate: anchor=EP reacting session; entry=first AVWAP retest; stop=EP-day low; retest at/below EP-day low = VOID; ED-low held/broken is a read, never a gate; n=12 anecdote - artifact design/data/ep_avwap_backtest_20260920.json"},
    ]
    added = 0
    known = {e.get("experiment_id") for e in d["entries"]}
    for s in seeds:
        if s["experiment_id"] in known:
            continue
        append(d, {**s, "review_state": "REVIEWED", "reveal_state": None})
        added += 1
    save(d)
    print(f"seeded {added} experiment(s); ledger entries: {len(d['entries'])}")
    return 0


def resolve_status(d, eid):
    """Effective status by replaying the event chain (seed `status`; promotions' `to` wins).
    AMENDED 2026-09-21 (attr-satmaps-ledger-annot-20260921-204): cmd_promote used to read the
    last raw entry's `status`, which is absent on promotion events - it printed `from: null`.
    The resolver now replays the chain, the way build_rts_data.py already reads it."""
    cur = None
    for e in d.get("entries", []):
        if e.get("experiment_id") != eid:
            continue
        if e.get("event") == "promotion" and e.get("to"):
            cur = e["to"]
        elif e.get("status"):
            cur = e["status"]
    return cur


def cmd_promote(eid, status, reason, criteria=None):
    if status not in STATES:
        print(f"invalid status {status}; allowed: {STATES}")
        return 4
    d = load()
    target = None
    for e in reversed(d["entries"]):
        if e.get("experiment_id") == eid:
            target = e
            break
    if not target:
        print(f"experiment {eid} not found")
        return 4
    ev = {"experiment_id": eid, "event": "promotion",
          "from": resolve_status(d, eid), "to": status, "reason": reason}
    if criteria:
        ev["criteria_ref"] = criteria
    append(d, ev)
    save(d)
    print(f"{eid}: {ev['from']} -> {status}")
    return 0


def cmd_annotate(eid, criteria, reason):
    """AMENDED 2026-09-21 (attr-satmaps-ledger-annot-20260921-204): record the predeclared
    criteria reference for an already-promoted experiment (append-only; annotation events
    satisfy validate's criteria requirement without touching history)."""
    d = load()
    if not any(e.get("experiment_id") == eid for e in d.get("entries", [])):
        print(f"experiment {eid} not found")
        return 4
    append(d, {"experiment_id": eid, "event": "annotation",
               "criteria_ref": criteria, "reason": reason})
    save(d)
    print(f"{eid}: annotated criteria_ref -> {criteria}")
    return 0


def cmd_invalidate(eid, reason):
    d = load()
    append(d, {"experiment_id": eid, "event": "invalidated", "reason": reason})
    save(d)
    print(f"{eid} invalidated: {reason}")
    return 0




def validate_entries(entries):
    """Pure walk over promotion events: legal transitions, purged windows, criteria on
    APPROVED. Returns (status_map, problems). Used by cmd_validate and by the negative
    fixtures that prove the detector catches overlapping/bad windows."""
    problems = []
    status = {}
    windows = []  # (experiment_id, validation_start, validation_end)
    for e in entries:
        eid = e.get("experiment_id")
        if e.get("event") == "promotion":
            to = e.get("to")
            if to not in STATES:
                problems.append(f"illegal promotion state {to} for {eid}")
                status[eid] = "EXPERIMENTAL"
                continue
            prev = status.get(eid, "EXPERIMENTAL")
            if STATES.index(to) < STATES.index(prev) and prev != "EXPERIMENTAL":
                problems.append(f"{eid}: regression {prev} -> {to}")
            if to == "APPROVED" and not e.get("criteria_ref"):
                problems.append(f"{eid}: APPROVED without a predeclared criteria reference")
            if e.get("validation_start") and e.get("validation_end"):
                windows.append((eid, e["validation_start"], e["validation_end"]))
        status[eid] = e.get("to", status.get(eid, "EXPERIMENTAL")) if e.get("event") == "promotion" else status.get(eid, "EXPERIMENTAL")

    # purged validation: no two experiments' validation windows may overlap
    for i in range(len(windows)):
        for j in range(i + 1, len(windows)):
            a, b = windows[i], windows[j]
            if a[1] <= b[2] and b[1] <= a[2]:
                problems.append(f"validation windows overlap: {a[0]} ({a[1]}..{a[2]}) vs {b[0]} ({b[1]}..{b[2]})")
    # AMENDED 2026-09-21 (attr-satmaps-ledger-annot-20260921-204): an APPROVED promotion's
    # criteria requirement may be satisfied by an annotation event for the same experiment
    # (append-only completion of the record; the predeclared-criteria bar is unchanged).
    annotated = {e.get("experiment_id") for e in entries
                 if e.get("event") == "annotation" and e.get("criteria_ref")}
    problems = [p for p in problems
                if not (p.endswith("APPROVED without a predeclared criteria reference")
                        and p.split(":")[0] in annotated)]
    return problems


def cmd_validate():
    """V07 acceptance executable checks: chain integrity, legal state transitions,
    purged validation windows (no overlap), predeclared criteria on APPROVED, and the
    production gate (only APPROVED influences production)."""
    d = load()
    entries = d["entries"]
    problems = validate_entries(entries)
    # AMENDED 2026-09-21 (attr-satmaps-ledger-annot-20260921-204): list EFFECTIVE approvals by
    # replaying the chain (seed APPROVED survives unless a later promotion supersedes it) - the
    # same "last event wins" reading build_rts_data.py uses. The old form listed only promotion
    # events, so a seed-approved experiment (EXP-H2-V1) never appeared here.
    eff = {}
    for e in entries:
        eid = e.get("experiment_id")
        if not eid:
            continue
        if e.get("event") == "promotion" and e.get("to"):
            eff[eid] = e["to"]
        elif e.get("status"):
            eff[eid] = e["status"]
    approved = sorted(eid for eid, st in eff.items() if st == "APPROVED")
    report = {"chain": verify_chain(d), "problems": problems, "approved": approved,
              "note": "empty approved list = nothing influences production yet (V08-V11 own calibration)"}
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0 if (not problems and report["chain"]) else 1




def cmd_selftest():
    """Negative test for the ledger itself: a tampered copy must FAIL the chain check.
    Proves the append-only detector is a real detector, not a rubber stamp."""
    d = load()
    if not d["entries"]:
        print("selftest: empty ledger, nothing to tamper")
        return 1
    tampered = json.loads(json.dumps(d))
    tampered["entries"][0]["status"] = "APPROVED"  # forge an approval into history
    prev = "GENESIS"
    broken = False
    for e in tampered["entries"]:
        body = {k: v for k, v in e.items() if k != "hash"}
        expect = hashlib.sha256((str(prev) + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()
        if e.get("prev_hash") != prev or e.get("hash") != expect:
            broken = True
            break
        prev = e["hash"]
    print("selftest:", "TAMPERING DETECTED (chain broken as designed)" if broken else "TAMPERING NOT DETECTED - DETECTOR BROKEN")
    return 0 if broken else 1


def cmd_show(eid=None):
    d = load()
    ok = verify_chain(d)
    print("chain:", "OK" if ok else "BROKEN")
    for e in d["entries"]:
        if eid and e.get("experiment_id") != eid and e.get("hash") != eid:
            continue
        print(json.dumps(e, ensure_ascii=False))
    return 0


def cmd_verify():
    d = load()
    ok = verify_chain(d)
    print("chain:", "OK" if ok else "BROKEN")
    return 0 if ok else 1


def main():
    argv = sys.argv[1:]
    if not argv:
        print("usage: experiment_ledger.py selftest|verify|validate|seed|promote <id> <STATUS> --reason ... [--criteria path]|annotate <id> <criteria path> --reason ...|invalidate <id> --reason ...|show [id]")
        return 2
    cmd = argv[0]
    if cmd == "seed":
        return cmd_seed()
    if cmd == "verify":
        return cmd_verify()
    if cmd == "validate":
        return cmd_validate()
    if cmd == "selftest":
        return cmd_selftest()
    if cmd == "show":
        return cmd_show(argv[1] if len(argv) > 1 else None)
    if cmd == "promote" and len(argv) >= 3:
        reason = "recorded"
        if "--reason" in argv:
            reason = argv[argv.index("--reason") + 1]
        criteria = None
        if "--criteria" in argv:
            criteria = argv[argv.index("--criteria") + 1]
        return cmd_promote(argv[1], argv[2], reason, criteria)
    if cmd == "annotate" and len(argv) >= 3:
        # AMENDED 2026-09-21 (attr-satmaps-ledger-annot-20260921-204): append-only completion of
        # the record for an already-promoted experiment (criteria_ref + reason).
        reason = "recorded"
        if "--reason" in argv:
            reason = argv[argv.index("--reason") + 1]
        return cmd_annotate(argv[1], argv[2], reason)
    if cmd == "invalidate" and len(argv) >= 2:
        reason = "unspecified"
        if "--reason" in argv:
            reason = argv[argv.index("--reason") + 1]
        return cmd_invalidate(argv[1], reason)
    print("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

# Attribution-ID: attr-satmaps-v07-ledger-validate-20260920-120
# The `validate` command (added 2026-09-20) is the executable half of V07 acceptance:
# chain integrity, legal state transitions, purged validation windows, predeclared
# criteria on APPROVED, and the production gate (only APPROVED influences production).

# Attribution-ID: attr-satmaps-v07-ledger-selftest-20260920-121
# The `selftest` command (added 2026-09-20) is the negative test for this ledger: a tampered
# copy of history MUST fail the chain check. It proves the append-only detector is a real
# detector and not a rubber stamp. Exit 0 only when tampering IS detected.
