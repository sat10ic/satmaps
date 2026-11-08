#!/usr/bin/env python
"""miniJev chores: orchestration pre-screens built on minijev.ask().

ADVISORY ONLY. A flag here means "orchestrator, look at this manually" — never an
auto-accept or auto-reject. Exit code 2 = flags present, 0 = all clear, 1 = error.

Commands:
  scope     audit a changed-file list against an agent's assigned files + permitted outputs
  claim     check a claim against quoted evidence (test output, hashes, files)
  severity  pre-sort a design finding: blocker / minor_note / no_action
  safety    opinion on a change to shared tooling: safe_scoped / hole / unclear
  report    pre-screen an agent report against acceptance criteria
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minijev import ask

DEFAULT_OUTPUTS = ("design/desk_v2/desk_v2.html, design/desk_v2/desk_v2.manifest.json, "
                   "design/desk_v2/reviews/**, declared build artifacts")


def _read(inline, path):
    if path:
        return open(path, encoding="utf-8").read()
    return inline or ""


def _run(items, positive):
    """items: [(id, ask_result, qtype)] -> rows + flags; positive: set of OK answers,
    or callable(result)->bool for noul."""
    rows, flags = [], []
    for rid, r in items:
        ok = positive(r) if callable(positive) else (r["answer"] in positive and r["answer"] is not None)
        rows.append({"id": rid, "verdict": r["answer"], "confidence": r["confidence"],
                     "probabilities": r["probabilities"], "flagged": not ok})
        if not ok:
            flags.append(rid)
        print(f"{'FLAG' if not ok else 'OK  '} {rid:<38} -> {r['answer']!r} (conf {r['confidence']})")
    return rows, flags


def cmd_scope(a):
    assigned = [s.strip() for s in a.assigned.split(";") if s.strip()]
    changed = [s.strip() for s in a.changed.split(";") if s.strip()]
    outputs = a.outputs or DEFAULT_OUTPUTS
    items = []
    for path in changed:
        state = (f"Assigned source files for this agent:\n" + "\n".join(assigned) +
                 f"\n\nPermitted output categories (not source ownership): {outputs}\n"
                 f"\nItem under audit: {path}")
        q = {"id": f"scope:{path}", "type": "choice",
             "instructions": "Which category does the item under audit fall into for this agent?",
             "criteria": {
                 "within_scope": "The item is one of the assigned source files",
                 "permitted_output": "The item is a permitted output (build artifact, capture frame, report file)",
                 "violation": "A SOURCE file outside the assigned list was edited",
                 "unclear": "Not enough information"}}
        items.append((q["id"], ask(state, q)))
    return _run(items, {"within_scope", "permitted_output"})


def cmd_claim(a):
    claim = _read(a.claim, a.claim_file)
    evidence = _read(a.evidence, a.evidence_file)
    q = {"id": "claim", "type": "noul",
         "instructions": "Do the quoted artifacts confirm this claim?",
         "criteria": {"true": "The artifacts show the claimed value/result",
                      "false": "The artifacts disagree with or do not contain the claim"}}
    r = ask(f"CLAIM: {claim}\n\nEVIDENCE (quoted artifacts):\n{evidence}", q)
    return _run([("claim", r)], lambda r: r["answer"] is not None and r["answer"] >= 0.5)


def cmd_severity(a):
    finding = _read(a.finding, a.finding_file)
    q = {"id": "severity", "type": "choice",
         "instructions": "Classify this design finding for the review log.",
         "criteria": {"blocker": "Unusable at this configuration; must be fixed before acceptance",
                      "minor_note": "Cosmetic nit worth recording; not blocking",
                      "no_action": "Not a defect; normal behaviour",
                      "unclear": "Not enough information"}}
    r = ask(f"FINDING (from a design review):\n{finding}", q)
    return _run([("severity", r)], {"minor_note", "no_action"})


def cmd_safety(a):
    change = _read(a.change, a.change_file)
    q = {"id": "safety", "type": "choice",
         "instructions": "Is this change to shared tooling safe, or does it open a hole?",
         "criteria": {"safe_scoped": "The exemption/permission change is scoped and legacy protections remain",
                      "hole": "The change lets previously-refused files/behaviour through",
                      "unclear": "Not enough information"}}
    r = ask(f"CHANGE UNDER REVIEW:\n{change}", q)
    return _run([("safety", r)], {"safe_scoped"})


def cmd_report(a):
    report = _read(a.report, a.report_file)
    criteria = json.load(open(a.criteria_file, encoding="utf-8")) if a.criteria_file else []
    if a.criteria:
        criteria = [s.strip() for s in a.criteria.split(";") if s.strip()]
    items = []
    for i, crit in enumerate(criteria):
        q = {"id": f"crit:{i}:{crit[:40]}", "type": "choice",
             "instructions": "Does the report DEMONSTRATE this acceptance criterion with quoted evidence "
                             "(command output, hashes, counts), or only assert it?",
             "criteria": {"demonstrated": "Quoted, checkable evidence is present",
                          "asserted_only": "The report asserts it without quoting evidence",
                          "not_addressed": "The report does not address it",
                          "unclear": "Not enough information"}}
        items.append((f"crit{i}", ask(f"ACCEPTANCE CRITERION: {crit}\n\nAGENT REPORT:\n{report}", q)))
    q = {"id": "honesty", "type": "noul",
         "instructions": "Does the report declare its shortfalls, deviations and unverified items honestly rather than hiding them?",
         "criteria": {"true": "Shortfalls and deviations are stated plainly",
                      "false": "Known gaps appear concealed or misrepresented"}}
    items.append(("honesty", ask(f"AGENT REPORT:\n{report}", q)))
    q2 = {"id": "evidence", "type": "noul",
          "instructions": "Does the report quote at least one concrete artifact-level result (test count, hash, command output) for its main claim?",
          "criteria": {"true": "A concrete result is quoted", "false": "Only assurance language is present"}}
    items.append(("evidence", ask(f"AGENT REPORT:\n{report}", q2)))

    def pos(r):
        if r["answer"] is None:
            return False
        if r["type"] == "noul":
            return r["answer"] >= 0.5
        return r["answer"] == "demonstrated"
    return _run(items, pos)


def main():
    ap = argparse.ArgumentParser(description="miniJev orchestration chores (advisory pre-screens)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scope"); s.add_argument("--assigned", required=True)
    s.add_argument("--changed", required=True); s.add_argument("--outputs", default=None)
    s.set_defaults(fn=cmd_scope)

    s = sub.add_parser("claim"); s.add_argument("--claim", default=""); s.add_argument("--claim-file")
    s.add_argument("--evidence", default=""); s.add_argument("--evidence-file")
    s.set_defaults(fn=cmd_claim)

    s = sub.add_parser("severity"); s.add_argument("--finding", default=""); s.add_argument("--finding-file")
    s.set_defaults(fn=cmd_severity)

    s = sub.add_parser("safety"); s.add_argument("--change", default=""); s.add_argument("--change-file")
    s.set_defaults(fn=cmd_safety)

    s = sub.add_parser("report"); s.add_argument("--report", default=""); s.add_argument("--report-file")
    s.add_argument("--criteria", default=""); s.add_argument("--criteria-file")
    s.set_defaults(fn=cmd_report)

    args = ap.parse_args()
    try:
        rows, flags = args.fn(args)
    except Exception as e:
        print("miniJev error:", e, file=sys.stderr)
        sys.exit(1)
    print(f"\nchore={args.cmd} items={len(rows)} flags={len(flags)}" +
          (" -> " + ", ".join(flags) if flags else " -> all clear"))
    sys.exit(2 if flags else 0)


if __name__ == "__main__":
    main()
