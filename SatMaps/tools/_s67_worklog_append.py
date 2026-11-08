#!/usr/bin/env python3
"""Append ONE S-67 work-log row to design/MODEL_WORK_LOG.jsonl (run once, after the
build + cold review + receipt). Mirrors the S-64 row shape.
"""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = "views/staging/s67_inline_explain_20261005_hermes_sub02.html"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s67-inline-explain-20261005-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-05): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-67 (G7): Inline Explain UI — the on-demand assistant disclosure in the stock drawer (four ordered rows, hatched generated styling, evidence resolution, all refusal states) over the S-65 evidence contract + validator and the S-66 privacy/spend gate semantics",
        "deliverable": (
            "S-67 inline Explain disclosure delivered as an on-demand block inside the stock drawer's WHY section (NOT a chat sidebar): four ORDERED rows — Recorded facts (exact supplied values with source + session), Source says (attributed quotes, rendered as text only), Assistant summary (GENERATED text on a hatched paper-tint block with a dotted ink-muted left rule and a GENERATED TEXT stamp — never blue, never boxed like a fact, never actionable), Missing evidence (named gaps as S-60 data-needed chips with reasons) — plus a footer carrying the actual session, pack hash, actual model id and the GENERATED clock (labeled UTC, kept separate from every data clock), and the states idle / generating (skeleton of the four rows, cancellable, labeled progress) / ready / out of date (dimmed + stamped; the earlier text is NEVER shown again) / withheld (only the validator's count line; the withheld claim is never echoed) / unavailable with named reasons (off / quota / timeout / offline / spend-cap-unset / cancelled / hash-drift) / over budget (paused, spend vs cap + tokens, disabled action). "
            "Evidence chips (plain-word handles; the internal F#/S#/M# handle lives in the tooltip and the View evidence details) hover-highlight their resolved row and click-scroll to it. "
            "The UI renders explain documents produced by the REAL S-65 validator + S-66 gate (tools/s67_explain_service.py) — it validates nothing itself, so the validator is reused end-to-end and never forked: a fabricated number is withheld by the S-65 validator and never reaches the DOM (only '1 claim withheld: stated number did not match the data'). "
            "With no service the click resolves to the S-66 recorded-default refusal (mode off, reason 'off', the gate's own detail string) and there is NO dummy summary; simulated responses render only in visibly LABELED test/replay mode."
        ),
        "role": "subagent build lane (S-67 Inline Explain UI)",
        "scope": (
            "ui/js/explain.js (new module window.SATMapsAssistant: doc-driven state machine + DOM renderers for every state; no network, no timers, no innerHTML, untrusted text as text only) + ui/css/explain.css (family exp-* on the Newsprint/Signal tokens; hatch + stamp styling) + ui/html/shell.html (Explain button in the WHY title bar + optional-assistant note + panel host; orchestrator remediation fixes preserved) + ui/js/app.js (openDrawer resets the disclosure per symbol via window.SATMapsAssistant.render; remediation fixes preserved) + build_theme_matrix.py (embed explain.js + append explain.css; optional by construction) + tools/s67_explain_service.py (builds labeled explain documents through the REAL s65 validator + s66 gate over a staging artifact's row) + tools/s67_explain_docs.json (labeled fixtures; regenerates identically) + tools/test_s67_explain_service.py (49 checks incl. the fabricated-number end-to-end proof) + tools/test_s67_explain_ui.cjs (83 model+DOM checks) + tools/s67_cold_review.cjs (paired product/reference captures incl. keyboard + hover) + tools/s67_protection_check.py / tools/s67_protection_compare.py + "
            "views/staging/s67_inline_explain_20261005_hermes_sub02.html + views/audit/s67/ evidence + design/RECEIPT_S67_INLINE_EXPLAIN_UI_2026-10-05.md + one worklog row. "
            "No graph edit, no spec_loop --record, no promotion, no canonical writes, no provider/model admission, no paid calls. Orchestrator 2026-10-04/05 remediation files re-read fresh and left intact (fix strings guarded); needed.js / newsprint_needed.css / obs_facet.js / feed_health.js unchanged (S-60/S-63/S-64 contracts reused, not modified)."
        ),
        "files": [
            "ui/js/explain.js", "ui/css/explain.css", "ui/html/shell.html", "ui/js/app.js",
            "build_theme_matrix.py",
            "tools/s67_explain_service.py", "tools/test_s67_explain_service.py",
            "tools/s67_explain_docs.json",
            "tools/test_s67_explain_ui.cjs", "tools/s67_cold_review.cjs",
            "tools/s67_protection_check.py", "tools/s67_protection_compare.py",
            ARTIFACT,
            "design/RECEIPT_S67_INLINE_EXPLAIN_UI_2026-10-05.md", "design/MODEL_WORK_LOG.jsonl",
        ],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": (
            "python tools/test_s67_explain_service.py -> 49 passed, 0 failed (the service runs the REAL S-65 validator + S-66 gate: fabricated number withheld with the exact design message, withheld TEXT never leaves the validator, hash-drift/out-of-date/off/quota/timeout/offline/over-budget/spend-cap-unset/cancelled all carry the gate's own reason + detail; JS reason map covers every doc reason; no network/subprocess/dynamic code; fixtures regenerate identically); "
            "node tools/test_s67_explain_ui.cjs -> 83/83 PASS (four ordered rows, hatched generated block + stamp non-action, ticks only on fact-equal numbers, chip hover-highlight + click-scroll for fact and source rows, footer clocks, every state's designed words, product-OFF no-dummy-summary, fabricated token absent from the DOM, stale text never current, copy scan over every scenario incl. no internal handles/schema tokens/raw codes, reset per symbol); "
            "node tools/s67_cold_review.cjs <sub02 artifact> -> 30/30 checks PASS on the delivered artifact; 16 shots incl. true-viewport 1600/1280 captures, keyboard (Enter on the focused button) and hover/click evidence resolution + paired reference captures of the 25a artboard at the same viewports; no console/page errors, no remote requests; readability floor >= 9.5px; panel does not overflow; "
            "python tools/s67_protection_check.py before|after + compare -> verdict OK (must_not_change moved: NONE; canonical market_map_2026-10-01.html byte-identical 61eee998…; remediation fix-strings present; history store untouched; S-60/S-63/S-64 reuse sources unmoved)."
        ),
        "notes_limitations": (
            "No provider or model is admitted anywhere: the product path renders the S-66 recorded-default OFF refusal on the real artifact, and every explain document in views/audit/s67/ is a LABELED TEST/REPLAY fixture (built through the real validator/gate) — nothing becomes product data. "
            "The out-of-date state follows the S-65 contract (out_of_date returns all layers empty): the block dims and is stamped, the hash change is shown, and the earlier text is NOT reused — the strongest form of 'stale response not current' (the design's dimmed old text is a weaker reading; noted as a deliberate contract-over-preview choice with its reversal path in the receipt). "
            "The evidence chips show plain-word handles ('fact 3'); the internal F#/S#/M# handles appear only in tooltips and the View evidence details (copy standard). No 'Public data only' badge in stub mode — that badge is a remote-mode claim and no remote call exists. "
            "The content scan behind the validator is a bounded pattern proxy, not NLP; passing validation proves schema/hash/citation/numeric coherence against supplied facts only. S-67 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step."
        ),
        "completion_report": "design/RECEIPT_S67_INLINE_EXPLAIN_UI_2026-10-05.md",
        "completion_report_section": "n/a (new receipt; sections 1-7)",
        "date": "2026-10-05",
        "node": "S-67",
        "summary": (
            "S-67 inline Explain disclosure: the on-demand assistant block in the stock drawer's WHY section renders the S-65 evidence contract as four ordered rows (facts / source / generated / missing) with hatched non-action generated styling, evidence hover/click resolution, separate generated clocks, and every required state (idle / generating+cancel / ready / out-of-date / withheld / off-quota-timeout-offline / over-budget) honest under the S-66 gate semantics; simulated responses only in labeled test/replay mode, the product OFF path shows the gate's recorded-default refusal with no dummy summary; the S-65 validator is reused end-to-end (a fabricated number is withheld and never reaches the DOM); "
            "fixtures + DOM suite + cold review with paired same-viewport product/reference captures (incl. keyboard and hover); staging build only; canonical untouched; no promotion."
        ),
        "artifacts": [
            "ui/js/explain.js (sha256 " + sha(REPO / "ui/js/explain.js") + ")",
            "ui/css/explain.css (sha256 " + sha(REPO / "ui/css/explain.css") + ")",
            "ui/html/shell.html (sha256 " + sha(REPO / "ui/html/shell.html") + ")",
            "ui/js/app.js (sha256 " + sha(REPO / "ui/js/app.js") + ")",
            "tools/s67_explain_service.py (sha256 " + sha(REPO / "tools/s67_explain_service.py") + ")",
            "tools/s67_explain_docs.json (sha256 " + sha(REPO / "tools/s67_explain_docs.json") + ")",
            "tools/test_s67_explain_service.py (sha256 " + sha(REPO / "tools/test_s67_explain_service.py") + ")",
            "tools/test_s67_explain_ui.cjs (sha256 " + sha(REPO / "tools/test_s67_explain_ui.cjs") + ")",
            "tools/s67_cold_review.cjs (sha256 " + sha(REPO / "tools/s67_cold_review.cjs") + ")",
            "views/staging/s67_inline_explain_20261005_hermes_sub02.html (sha256 " + sha(REPO / ARTIFACT) + "; " + str((REPO / ARTIFACT).stat().st_size) + " B)",
            "design/RECEIPT_S67_INLINE_EXPLAIN_UI_2026-10-05.md (sha256 " + sha(REPO / "design/RECEIPT_S67_INLINE_EXPLAIN_UI_2026-10-05.md") + ")",
            "views/audit/s67/ consoles + reports + protection JSONs + paired screenshots",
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
