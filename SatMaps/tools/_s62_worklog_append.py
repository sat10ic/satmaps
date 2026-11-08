#!/usr/bin/env python3
"""Append ONE S-62 work-log row to design/MODEL_WORK_LOG.jsonl (run once)."""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = "views/staging/s62_ep_graphic_parity_20261005_hermes_sub02.html"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s62-ep-graphic-parity-20261005-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-05): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-62 (G7): EP Lab graphic parity — timeline strips with separate publication/price-response marks, five-row cause checklist, entry-vs-episode separation, research-not-run with no values",
        "deliverable": (
            "S-62 EP Lab graphic parity delivered by EXTENDING the existing EP Lab (S-55 board / S-56 follow-through reads; payload.epBoard reused verbatim — no builder, feed, register or classifier change; preview fixture events/curves never migrated into product data). "
            "(1) TIMELINE STRIPS (preview 23a): every event card is now a strip drawing TWO separate marks from the record's OWN fields — the publication (news) mark from catalyst.filingDay / sourceEventTsMs and the price-response mark from reaction.session; each strip carries the explicit 'SCHEMATIC · NOT PRICE HISTORY' stamp, shape+word state stamps, BEFORE / AFTER NEWS labels, a hatched after-news area with 'NOT YET · no measured response' for candidates, and an aria-label that states the schematic nature; no price curve or column is drawn and a missing time is named, never invented. "
            "(2) FIVE-ROW CAUSE CHECKLIST (preview 23b): Primary filing / Sales / profit quality / One-offs / low base / Earlier price rise / Liquidity / circuit room, each row a Known / Unknown / Needed shape+word stamp recomputed from the record (filing date + timing + quarter -> Known; source EPS/revenue YoY -> Known; absent growth figures -> Unknown; unadmitted inputs -> Needed with a named unlock), with a 'k of 5 known' segment summary and a plain-language state legend. "
            "(3) ENTRY AND EPISODE OUTCOMES SEPARATE (preview 23c): the board detail and the follow-through detail render the two-row outcome block (entry: Not evaluated — no admitted fill evidence; episode: the frozen register's state), plus a post-break sequence with one block per RECORDED transition, hatched entry blocks, and 'no fills or returns are calculated'. "
            "(4) RESEARCH NOT RUN (preview 23d): a new EP research panel renders the S-60 shared data-needed graphic (title 'Research not run', ghost table, PLACEHOLDER · NO VALUES, footer NOT EVALUATED) driven by real flags (frozen transition rules present; frozen outcome protocol / corrected-engine outcomes / verified event rows missing with named unlocks) and four readout slots that carry NO values — no count, rate, percentage or register number. "
            "(5) COUNTS: a computed 4-cell ladder (records / waiting for response / response measured / excluded with reasons) and a board caption; every number recomputed from the rows on screen."
        ),
        "role": "subagent build lane (S-62 EP Lab graphic parity)",
        "scope": (
            "ui/js/lab.js (S-62 EP surfaces: epStamp shape+word stamps, epTimelineStrip, epCauseChecklistModel/Node, epOutcomesNode, epFtSequenceNode, epResearchModel + renderEpResearch, computed ladder, board caption; S-55/S-56 sections extended, nothing removed) + ui/css/lab.css (S-62 EP parity styles; board now 2 columns like the preview) + tools/_s62_css_append.py / tools/_s62_css_append.css + tools/test_s62_ep_graphic_parity.cjs (new model + DOM fixtures) + tools/s62_cold_review.cjs (paired product/reference shots + independent reconciliation) + tools/s62_protection_check.py / tools/s62_protection_compare.py + "
            "views/staging/s62_ep_graphic_parity_20261005_hermes_sub01.html + views/audit/s62/ evidence + design/RECEIPT_S62_EP_LAB_GRAPHIC_PARITY_2026-10-05.md + one worklog row. "
            "No graph edit, no spec_loop --record, no promotion, no canonical writes, no build_theme_matrix.py change. Orchestrator 2026-10-04/05 remediation files re-read fresh and left untouched; needed.js / newsprint_needed.css unchanged (S-60 contract used, not modified)."
        ),
        "files": [
            "ui/js/lab.js", "ui/css/lab.css",
            "tools/test_s62_ep_graphic_parity.cjs", "tools/s62_cold_review.cjs",
            "tools/s62_protection_check.py", "tools/s62_protection_compare.py",
            "tools/_s62_css_append.py", "tools/_s62_css_append.css",
            ARTIFACT,
            "design/RECEIPT_S62_EP_LAB_GRAPHIC_PARITY_2026-10-05.md", "design/MODEL_WORK_LOG.jsonl",
        ],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": (
            "node tools/test_s62_ep_graphic_parity.cjs -> PASS (model + DOM fixtures: two separate marks per record, missing time refused, five-row checklist states recomputed, entry-vs-episode separation, research not run with zero values, count/filter parity, no preview migration, absent-block states); "
            "regressions green: test_s55_ep_event_board.cjs, test_s56_ep_followthrough.cjs, test_s55_ep_event_board.py, test_s56_ep_followthrough.py, test_lab_ipo_cohort.cjs, test_s49_ipo_context.cjs, test_s50_ipo_age_supply.cjs, test_s52_ipo_management.cjs, test_s53_ipo_casebook.cjs (consoles in views/audit/s62/); "
            "node tools/s62_cold_review.cjs <staging> -> checks PASS with true-viewport 1600/1280 shots incl. keyboard focus and paired product/reference events/detail/follow/research captures (s62_cold_review_report.json); "
            "protection before/after + compare OK (must_not_change moved: NONE; canonical market_map_2026-10-01.html byte-identical; history untouched)."
        ),
        "notes_limitations": (
            "Strip positions are schematic by design (the preview's own strips are schematic); every date, state and session count on a strip is a source value, and the strip carries the explicit SCHEMATIC · NOT PRICE HISTORY stamp. No price curve is drawn because the EP register carries no per-event candle window — nothing is fabricated to fill it. "
            "The preview's fictional cases (Case A-F), its illustrative curves and its fixture values are NOT migrated into product data; the 'Never migrate' guard is asserted in the fixture suite and the cold review. "
            "Fixture values are labeled fixtures only; nothing becomes product data; no provider/model admission, no live/calibrated claim, no promotion. "
            "S-62 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step."
        ),
        "completion_report": "design/RECEIPT_S62_EP_LAB_GRAPHIC_PARITY_2026-10-05.md",
        "completion_report_section": "n/a (new receipt; sections 1-6)",
        "date": "2026-10-05",
        "node": "S-62",
        "summary": (
            "S-62 EP Lab graphic parity: text-only event cards replaced by timeline strips (separate publication and price-response marks, shape+word states, SCHEMATIC · NOT PRICE HISTORY stamp), five-row cause checklist preserving Known/Unknown/Needed, entry and episode outcomes kept separate (board detail + follow-through sequence), and a research panel where 'Research not run' renders NO values via the S-60 shared graphic; "
            "independent recomputation fixtures + cold review with paired same-viewport product/reference screenshots; staging build only; canonical untouched; no promotion."
        ),
        "artifacts": [
            "ui/js/lab.js (sha256 " + sha(REPO / "ui/js/lab.js") + ")",
            "ui/css/lab.css (sha256 " + sha(REPO / "ui/css/lab.css") + ")",
            "tools/test_s62_ep_graphic_parity.cjs (sha256 " + sha(REPO / "tools/test_s62_ep_graphic_parity.cjs") + ")",
            "tools/s62_cold_review.cjs (sha256 " + sha(REPO / "tools/s62_cold_review.cjs") + ")",
            "tools/s62_protection_check.py (sha256 " + sha(REPO / "tools/s62_protection_check.py") + ")",
            "tools/s62_protection_compare.py (sha256 " + sha(REPO / "tools/s62_protection_compare.py") + ")",
            "views/staging/s62_ep_graphic_parity_20261005_hermes_sub01.html (sha256 " + sha(REPO / ARTIFACT) + "; " + str((REPO / ARTIFACT).stat().st_size) + " B)",
            "design/RECEIPT_S62_EP_LAB_GRAPHIC_PARITY_2026-10-05.md (sha256 " + sha(REPO / "design/RECEIPT_S62_EP_LAB_GRAPHIC_PARITY_2026-10-05.md") + ")",
            "views/audit/s62/ consoles + reports + protection JSONs + paired screenshots",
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
