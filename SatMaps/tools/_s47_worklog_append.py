#!/usr/bin/env python3
"""Append ONE S-47 work-log row to design/MODEL_WORK_LOG.jsonl (run once)."""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s47-sizing-input-safety-20261004-hermes-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-04): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-47 G1 sizing input truth and named refusal safety (DEC-069 / root audit A11): regression-first actual-source tests + safety repair + valid-input parity + staging build + cold desktop review",
        "deliverable": ("S-47 safety repair delivered over the actual sources (DEC-069: safety admission repair ONLY, no new trading default). "
            "(1) REGRESSION-FIRST REPRODUCTION: tools/s47_a11_reproduction.cjs runs root audit A11's entered-zero scenario against the PRE-FIX snapshot (ui/js/app.js.bak_s14e_20260929_155518: `Number(e.target.value) || 150000`) -> 0 becomes 150000/2/25, DEFECT REPRODUCED; against the current source -> null/null/null + named 'Position sizing withheld' messages. It also reproduces the shared-caller defect found in this lane's trace: the chart-workspace calculator passed its parsed-null into computeLevels whose old pick() fell back to STATE capital (pre-edit before/levels.js: entered 0 -> shares=375); repaired levels.js -> shares=0 + named refusal. 2/2 scenarios as expected. "
            "(2) REPAIRS (3 files): ui/js/levels.js pick() now treats an EXPLICIT caller key as authoritative (hasOwnProperty; explicit invalid -> refuses instead of falling back; absent key still reads row/STATE); ui/js/card.js portfolioHeat bare-row branch no longer restores 2%/25% defaults (pass-through-or-null -> named refusal); ui/js/app.js updateS4Heat no longer prints NaN% (withholds with the bucket wording). Valid-input arithmetic untouched (1.5 multiplier + signed denominator + entry/stop/ranking unchanged; build_theme_matrix.py byte-identical). "
            "(3) TESTS: tools/test_s47_sizing_input_truth.cjs extended to the full input x path matrix -> 17 passed / 0 failed (settings handlers incl. Display & Risk save; startup/localStorage persisted path; computeLevels missing/blank/zero/negative/nonfinite/out-of-domain on ALL three inputs; explicit-vs-absent caller-key contract; chart-workspace calculator path incl. valid parity; portfolio-heat bare-row path; S4 heat line; named refusal bucket; labels/status; source sweep). tools/test_levels.cjs 97/97 (only expectation updated: A04 E3 copy fix; root's 2026-10-02 baseline 96/0 otherwise intact). Collateral: cr_spark 4 checks, s46 copy 20/20, s51 43 refs, s52 51/51 - all exit 0. "
            "(4) STAGING BUILD (--no-history --no-persist, unique name): views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html 41,627,563 B sha256 216e516d99e67f261b0c944747d3c3c9d357947fa41dbbc8f11a1423a35466ca; frozen input sha a59ef1a612abd664... verified first; embedded-fix grep verified; canonical market_map_2026-10-01.html byte-identical (61eee998...); no history/design writes in the build window. "
            "(5) COLD DESKTOP REVIEW at 1600x1000: tools/s47_cold_review.cjs -> 12 checks PASS / 0 console / 0 page errors; 10 true-viewport screenshots (settings dialog, card/Stock Story, setups list, drawer, chart-workspace calculator - each valid AND refusal state) in views/audit/s47/. Refusals verified in DOM: settings 'Position sizing withheld. Correct the named settings...', setups '229 withheld because a Settings input is invalid' + Ready 0, drawer 'NO SIZE TAKEN - Risk % must be between 0.1 and 10 - position size withheld', card 'no plan - Capital is missing or not greater than 0 - position size withheld', calculator 'Capital is missing or not greater than 0 - position size withheld' (input shows 0). Valid states size normally (drawer 35 shares at 150000/2/25 for 360ONE; card 15 shares; calculator 35 shares). "
            "(6) RECEIPT design/RECEIPT_S47_SIZING_INPUT_SAFETY_2026-10-04.md (Attribution-ID match) incl. owner-gate questions (zero semantics; first-run absent-storage policy; pre-existing lv.refused tab typo reported, not changed). NO promotion, no graph edit, no spec_loop --record, no DONE claim."),
        "role": "subagent build lane (S-47 execution; orchestrator owns graph/recording)",
        "scope": ("ui/js/levels.js + ui/js/card.js + ui/js/app.js (safety repair only) + tools/test_s47_sizing_input_truth.cjs + tools/test_levels.cjs (stale copy expectations) + tools/s47_a11_reproduction.cjs + tools/s47_cold_review.cjs + views/audit/s47/ evidence + views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html + design/RECEIPT_S47_SIZING_INPUT_SAFETY_2026-10-04.md + one worklog row. Orchestrator 2026-10-04 copy-remediation edits (shell.html/app.js/levels.js/copy.js/screener.js/breadth_command.js/live_facet.js) re-read fresh, preserved byte-identical where not mine, recorded as external. No graph edit, no spec_loop --record, no promotion, no canonical writes."),
        "files": ["ui/js/levels.js", "ui/js/card.js", "ui/js/app.js", "tools/test_s47_sizing_input_truth.cjs", "tools/test_levels.cjs", "tools/s47_a11_reproduction.cjs", "tools/s47_cold_review.cjs", "views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html", "design/RECEIPT_S47_SIZING_INPUT_SAFETY_2026-10-04.md", "design/MODEL_WORK_LOG.jsonl"],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": ("node tools/test_s47_sizing_input_truth.cjs -> 17 passed / 0 failed exit 0 (views/audit/s47/s47_source_test_console_20261004.txt); node tools/test_levels.cjs -> 97 passed / 0 failed exit 0 (s47_levels_test_console_20261004.txt); node tools/s47_a11_reproduction.cjs -> 2/2 scenarios (defect reproduces pre-fix, refused post-fix) exit 0 (s47_a11_reproduction_console.txt); node tools/s47_cold_review.cjs <staging> -> 12 checks PASS / 0 console / 0 page errors exit 0 (s47_cold_review_console_20261004.txt + report json + 10 true-viewport PNGs); collateral cr_spark/s46-copy/s51/s52 suites all exit 0. Conservation: preflight/postflight hash files - shell.html/copy.js/screener.js/breadth_command.js/live_facet.js/build_theme_matrix.py/canonical all byte-identical; only the documented files changed; mtime scan shows no history/design writes during the build."),
        "notes_limitations": ("OWNER GATE (adjudicate, not decided here): (1) zero semantics - entered 0 on capital/risk/exposure is REFUSED with named messages and kept visible; confirm refusal vs an admitted explicit-zero state. (2) absent localStorage (first run) keeps the explicit initial configuration 150000/2/25 with no refusal (DEC-069 'no new financial default'); confirm or direct otherwise. (3) pre-existing lv.refused typo in the radar tabs (refused rows can sit in Ready/Almost with the refusal printed on the card; 'Not tradeable' excludes refused rows) - reported only, NOT changed (would move rows for valid inputs too). Limitations: the S4 screen early-returns by design so its calculator UI is unreachable - its retained source path (updateS4Heat) was repaired and unit-tested instead; settings-refused plans still print '-Rs0 . 0 shares' on the consequence line / '0 shares' in the S3 plan box (cosmetic; named refusal present; no positive size); vision reads of the calculator screenshot misquoted the refusal sentence - DOM re-probe authoritative (repo convention). The staging artifact embeds the 2026-10-04 orchestrator copy edits as desired. Root must independently re-verify valid-input conservation + invalid-input refusal before recording; this row claims no DONE."),
        "completion_report": "design/RECEIPT_S47_SIZING_INPUT_SAFETY_2026-10-04.md",
        "completion_report_section": "n/a (new receipt; sections 1-11)",
        "date": "2026-10-04",
        "node": "S-47",
        "summary": "S-47 sizing input truth and named refusal safety: A11 entered-zero defect reproduced on pre-fix sources and refused on current sources; shared-caller fallback defect (workspace calculator) found and repaired (levels.js explicit-key-wins pick); portfolioHeat 2%/25% substitution removed; S4 heat NaN% fixed; full input x path matrix tests 17/17 + levels 97/97 + collateral suites green; staging build (41,627,563 B, sha 216e516d...) with canonical untouched; cold desktop review at 1600x1000: 12 checks / 0 errors / 10 screenshots across settings dialog, card, setups list, drawer and calculator in valid + refusal states; owner-gate questions (zero semantics, first-run policy) reported; no promotion.",
        "artifacts": [
            "ui/js/levels.js (sha256 " + sha(REPO / "ui/js/levels.js") + ")",
            "ui/js/card.js (sha256 " + sha(REPO / "ui/js/card.js") + ")",
            "ui/js/app.js (sha256 " + sha(REPO / "ui/js/app.js") + ")",
            "tools/test_s47_sizing_input_truth.cjs (sha256 " + sha(REPO / "tools/test_s47_sizing_input_truth.cjs") + "; 17/17 PASS)",
            "tools/test_levels.cjs (sha256 " + sha(REPO / "tools/test_levels.cjs") + "; 97/97 PASS)",
            "tools/s47_a11_reproduction.cjs (sha256 " + sha(REPO / "tools/s47_a11_reproduction.cjs") + ")",
            "tools/s47_cold_review.cjs (sha256 " + sha(REPO / "tools/s47_cold_review.cjs") + ")",
            "views/staging/market_map_s47_sizing_safety_20261004_hermes_sub01.html (sha256 216e516d99e67f261b0c944747d3c3c9d357947fa41dbbc8f11a1423a35466ca; 41,627,563 B)",
            "design/RECEIPT_S47_SIZING_INPUT_SAFETY_2026-10-04.md (sha256 " + sha(REPO / "design/RECEIPT_S47_SIZING_INPUT_SAFETY_2026-10-04.md") + ")",
            "views/audit/s47/ consoles + report json + 10 true-viewport screenshots + preflight/postflight hashes",
        ],
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    p = REPO / "design" / "MODEL_WORK_LOG.jsonl"
    raw = p.read_text(encoding="utf-8")
    if raw and not raw.endswith("\n"):
        raw += "\n"
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("appended row id:", row["id"])
    last = p.read_text(encoding="utf-8").strip().splitlines()[-1]
    r2 = json.loads(last)
    print("last row parses OK | id:", r2["id"], "| node:", r2["node"],
          "| total lines:", len(p.read_text(encoding="utf-8").splitlines()))


if __name__ == "__main__":
    main()
