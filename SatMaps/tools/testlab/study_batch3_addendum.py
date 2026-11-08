"""POST-PREREGISTRATION ADDENDUM to Batch 3 - F09 only, locked-year exploratory, NOT for selection.

Why this exists: the pre-registered F09 rule parses the results date from the words 'held on <day> <month> <year>' in the subject. Only 85
of 8,819 results-subject rows contain that phrase, so the pre-registered F09 section has 27 admissible signals (design/BATCH3_STUDY_2026-11.md).
The feed's own BOARD_MEETING meeting_date field is populated on every results row and agrees with the subject date in 81 of the 85 parsed rows.
This addendum tests the same F09 cells with the meeting_date field as the results date. It is a post-prereg addition: it does not change the
pre-registered verdict, it runs on the locked year only, and it is labelled as such in design/BATCH3_STUDY_2026-11.md.

Admission rule is unchanged: the earliest intimation timestamp for a (stock, results date) must be at or before the entry open (session d-4, 09:15).
Requires the Batch 3 pre-registration to verify (study_batch3.py hash unchanged).
"""
from __future__ import annotations

import bisect
import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import study_batch2 as B2  # noqa: E402
import study_batch3 as S3  # noqa: E402

ADD_JSON = S3.OUT_DIR / "addendum_f09_meeting_date.json"
ADD_MARK = "## POST-PREREG ADDENDUM"
ARMS = ["F09M_BASE", "F09M_VOL1"]


def meeting_date_events(dates: list[str], syms, path: Path | None = None) -> tuple[list[dict], dict]:
    sx = {str(s): k for k, s in enumerate(syms)}
    p = Path(path) if path else S3.ANN_PATH
    cov = dict(board_meeting_rows=0, results_subject_rows=0, meeting_date_present=0, meeting_date_not_session=0,
               meeting_date_not_in_locked_panel=0, symbol_not_in_panel=0, dedupe_dropped=0, admissible=0, too_late=0,
               subject_date_present=0, subject_and_meeting_date_agree=0)
    first: dict = {}
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("kind") != "BOARD_MEETING" or not r.get("ts"):
                continue
            cov["board_meeting_rows"] += 1
            subj = str(r.get("subject") or "")
            if not S3._RESULT_RE.search(subj):
                continue
            cov["results_subject_rows"] += 1
            md = str(r.get("meeting_date") or "")[:10]
            if not md:
                continue
            cov["meeting_date_present"] += 1
            sd = S3.parse_meeting_date(subj)
            if sd is not None:
                cov["subject_date_present"] += 1
                cov["subject_and_meeting_date_agree"] += int(sd == md)
            k = bisect.bisect_left(dates, md)
            if k >= len(dates) or md < dates[0]:
                cov["meeting_date_not_in_locked_panel"] += 1
                continue
            if dates[k] != md:
                cov["meeting_date_not_session"] += 1
                continue
            j = sx.get(str(r.get("symbol")))
            if j is None:
                cov["symbol_not_in_panel"] += 1
                continue
            if k - S3.F09_LEAD - 1 < 0:
                continue
            key = (j, k)
            if key in first:
                cov["dedupe_dropped"] += 1
                if r["ts"] < first[key]["ts"]:
                    first[key]["ts"] = r["ts"]
                continue
            first[key] = dict(ts=r["ts"], j=j, k=k, symbol=str(r.get("symbol")))
    events = []
    for (j, k), e in sorted(first.items(), key=lambda x: (x[0][1], x[0][0])):
        e_open = k - S3.F09_LEAD
        if B2.entry_session(dates, e["ts"]) > e_open:
            cov["too_late"] += 1
            continue
        cov["admissible"] += 1
        events.append(dict(j=j, t=e_open - 1, k=k, ts=e["ts"], symbol=e["symbol"], results_date=dates[k]))
    return events, cov


def cells_addendum() -> list[dict]:
    out = []
    for arm in ARMS:
        for x in S3.F09_EXITS:
            for s in ("SC", "NAT"):
                out.append(dict(cell_id=f"{arm}|E2|{x}|{s}", section="addendum_locked_exploratory", family="F09M", arm=arm, entry="E2", exit=x, stop=s,
                                kind="trade"))
    return out


def run_addendum(progress: bool = True) -> dict:
    prereg = S3.require_prereg(S3.PREREG_PATH)
    t0 = time.time()

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    S3._log_run(dict(event="addendum_start", at=dt.datetime.now().astimezone().isoformat(timespec="seconds"), prereg_sha256=prereg["protocol_sha256"]))
    n = B2._count_sessions(S3.WARM_FROM, S3.LOCK_END)
    D = S3._prefilter_and_context(n, S3.LOCK_END, None)
    dates = D["dates"]
    ctx = B2.build_context(D, None)
    T = ctx["T"]
    S3.to_f32_features(ctx)
    log(f"locked-year panel {len(dates)} sessions {dates[0]}..{dates[-1]}")
    events, cov = meeting_date_events(dates, ctx["syms"])
    pool = ctx["F"]["pool"]
    kept = [e for e in events if 0 <= e["t"] < T - 1 - S3.MAX_K and pool[e["t"], e["j"]]]
    cov["admissible_in_pool_with_forward_bars"] = len(kept)
    t = np.array([e["t"] for e in kept], dtype=int)
    j = np.array([e["j"] for e in kept], dtype=int)
    l3 = S3.SC.rmin(ctx["D"]["l"], 3, 3)
    vz = ctx["F"]["volz"][t, j] if len(t) else np.array([])
    vmask = np.isfinite(vz) & (vz >= S3.F09_VOL_Z) if len(t) else np.zeros(0, dtype=bool)
    arm_events = {
        "F09M_BASE": dict(t=t, j=j, struct_low=l3[t, j] if len(t) else np.array([]), native_floor=np.full(len(t), np.nan)),
        "F09M_VOL1": dict(t=t[vmask], j=j[vmask], struct_low=l3[t[vmask], j[vmask]] if len(t) else np.array([]),
                          native_floor=np.full(int(vmask.sum()), np.nan)),
    }
    counts = {a: int(len(e["t"])) for a, e in arm_events.items()}
    log(f"addendum F09 (meeting_date) admissible signals: {counts}")
    cells = cells_addendum()
    results = S3.run_arms3(ctx, arm_events, cells, log, seed_base=1200)
    B2.finalize_section(results, cells)
    best = B2.best_cells(results, cells)
    out = dict(section="addendum_locked_exploratory", label="POST-PREREG ADDENDUM, locked-year exploratory, NOT for selection; results date = BOARD_MEETING meeting_date",
               prereg_sha256=prereg["protocol_sha256"], panel=[dates[0], dates[-1]], coverage=cov, signal_counts=counts, cells=results, best=best,
               verdict_counts=S3._verdict_counts(results), runtime_s=B2._f(time.time() - t0, 1))
    ADD_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=S3._json_default) + "\n", encoding="utf-8")
    S3._log_run(dict(event="addendum_complete", at=dt.datetime.now().astimezone().isoformat(timespec="seconds"), prereg_sha256=prereg["protocol_sha256"],
                     addendum_sha256=hashlib.sha256(ADD_JSON.read_bytes()).hexdigest()))
    return out


def addendum_section(add: dict) -> str:
    L = [ADD_MARK + " (F09 with BOARD_MEETING meeting_date; locked-year exploratory, NOT for selection)", "",
         "Added after the pre-registered F09 section returned 27 admissible signals. Same cells, same costs, same controls, same admission rule. "
         "The results date is the feed's `meeting_date` field instead of the subject phrase. Its own BH-FDR family (8 cells).", "",
         f"Coverage: `{json.dumps(add['coverage'])}`", "", f"Signal counts: `{json.dumps(add['signal_counts'])}`", "",
         "| cell | n sig | n fill | sess | net R [CI] | net ADR [CI] | lift R [CI] | lift ADR [CI] | stop-out | q_abs | q_lift | halves | verdict |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for cid, r in add["cells"].items():
        if r.get("mean_net_R") is None:
            L.append(f"| `{cid.replace('|', ' ~ ')}` | {r.get('n_signals')} | {r.get('n_filled')} | {r.get('sessions')} | - | - | - | - | - | - | - | - | {r.get('verdict')} ({r.get('power')}) |")
            continue
        lr = "n/a" if r.get("lift_R") is None else f"{r['lift_R']:+.3f} [{r['lift_R_ci95'][0]:+.3f}, {r['lift_R_ci95'][1]:+.3f}]"
        la = "n/a" if r.get("lift_ADR") is None else f"{r['lift_ADR']:+.3f} [{r['lift_ADR_ci95'][0]:+.3f}, {r['lift_ADR_ci95'][1]:+.3f}]"
        nr = f"{r['mean_net_R']:+.3f} [{r['net_R_ci95'][0]:+.3f}, {r['net_R_ci95'][1]:+.3f}]" if r.get("net_R_ci95") else f"{r['mean_net_R']:+.3f}"
        na = f"{r['mean_net_ADR']:+.3f}"
        L.append(f"| `{r['cell_id'].replace('|', ' ~ ')}` | {r['n_signals']} | {r['n_filled']} | {r['sessions']} | {nr} | {na} | {lr} | {la} | "
                 f"{r['stop_out_rate']} | {r['q_abs']} | {r['q_lift']} | {r['mean_by_half']} | {r['verdict']} ({r['power']}) |")
    L.append("")
    return "\n".join(L) + "\n"


def write_addendum_into_report(add: dict) -> None:
    text = S3.REPORT_PATH.read_text(encoding="utf-8")
    if ADD_MARK in text:
        raise RuntimeError("addendum section already present in the report; not appended twice")
    S3.REPORT_PATH.write_text(text.rstrip("\n") + "\n\n" + addendum_section(add), encoding="utf-8")


def main(argv=None) -> int:
    add = run_addendum()
    write_addendum_into_report(add)
    print(f"wrote {ADD_JSON} and appended the addendum to {S3.REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
