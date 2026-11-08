#!/usr/bin/env python3
"""Append ONE S-63 work-log row to design/MODEL_WORK_LOG.jsonl (run once, after the build)."""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = "views/staging/s63_observation_facet_20261005_hermes_sub03.html"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s63-observation-facet-20261005-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-05): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-63 (G7): observation facet and TODAY stamps — drawer facet under the unchanged PLAN, TODAY watch stamp, per-panel freshness; existing observation store reused (no new feed)",
        "deliverable": (
            "S-63 observation facet delivered by REUSING the existing observation store (window.LIVE_SHORTLIST, contract satmaps.live_shortlist.v1 — the S-30 adapter / S-31 states / S-32 analytics pipeline); no new feed, no network, no timers. "
            "(1) DRAWER FACET under the unchanged PLAN section (#d-obs-facet, mounted by openDrawer from window.SatMapsObsFacet): provider chip (DELAYED · provider · delay / REPLAY / OFF / error), proximity gauge (frozen stop/trigger ticks with ₹ + ATR/ADR labels, last recorded price marker with age, stale = desaturated + hatched, off-scale target named), observed path (sample dots, hatched gap blocks with 'gap · n', first-seen-above hollow ring + 'first seen above, not a witnessed crossing', witnessed crossing solid stamp with exchange time), expected-slot coverage (one cell per poll slot: filled/hatched/dotted + 'N of M valid' + longest gap), state ribbon (Below level · Above on first sample · Observed break · Below invalidation; current/past/never + dashed unavailable), the three clocks (exchange/received/cached + age against the configurable 180 s budget), deterministic event strip (store event ids, hover reason; a recomputed event names its missing id), source/capability/delay details, alerts outbox (dry-run = no sent claim), actions (Observed path · Source details · Pause monitoring disabled with reason). "
            "(2) TODAY STAMP: the existing '+x.x% TO TRIGGER' EOD stamp is replaced ONLY by a valid dated observation ('WATCH · −0.4 ATR · 2m', hatched stale variant) with the EOD figure and its own date kept in the tooltip; otherwise the dated EOD stamp stays — still one stamp. ATR (atrp20) vs ADR (adr20) units are never swapped; a unit-less row names the missing unit. "
            "(3) Per-panel freshness + source/capability/delay class labels on every surface; NO global LIVE label (scanned). Twelve designed states render from labeled fixture documents (disabled/replay/fresh/stale/gap/first-above/break/invalidation/error-rate-limit/missing-identity/closed/dry-run) + the honest waiting state; reduced motion satisfied by construction (no animation; host stamps data-reduced-motion)."
        ),
        "role": "subagent build lane (S-63 observation facet and TODAY stamps)",
        "scope": (
            "ui/js/obs_facet.js (new module: store reader, S-31 display mirror, slot/clock arithmetic, stamp reader, drawer renderer) + ui/css/obs_facet.css (family obsf* + #today .p-watch-stamp) + ui/html/shell.html (facet host under PLAN + obsf-hatch pattern; orchestrator remediation fixes preserved) + ui/js/app.js (guarded openDrawer mount; remediation fixes preserved) + ui/js/today.js (stamp replacement; dated EOD fallback) + build_theme_matrix.py (embed obs_facet.js + append obs_facet.css) + tools/live_shortlist/make_s63_fixtures.py + tools/live_shortlist/fixtures/s63_fixture_docs.json (labeled fixture docs through the real adapter/states/analytics code) + tools/test_s63_observation_facet.cjs (95 model+DOM fixtures) + tools/s63_cold_review.cjs (paired product/reference captures) + tools/s63_protection_check.py / tools/s63_protection_compare.py + "
            "views/staging/s63_observation_facet_20261005_hermes_sub03.html + views/audit/s63/ evidence + design/RECEIPT_S63_OBSERVATION_FACET_2026-10-05.md + one worklog row. "
            "No graph edit, no spec_loop --record, no promotion, no canonical writes. Orchestrator 2026-10-04/05 remediation files re-read fresh and left intact (fix strings guarded); needed.js / newsprint_needed.css unchanged (S-60 contract used, not modified)."
        ),
        "files": [
            "ui/js/obs_facet.js", "ui/css/obs_facet.css", "ui/html/shell.html", "ui/js/app.js", "ui/js/today.js",
            "build_theme_matrix.py",
            "tools/live_shortlist/make_s63_fixtures.py", "tools/live_shortlist/fixtures/s63_fixture_docs.json",
            "tools/test_s63_observation_facet.cjs", "tools/s63_cold_review.cjs",
            "tools/s63_protection_check.py", "tools/s63_protection_compare.py",
            ARTIFACT,
            "design/RECEIPT_S63_OBSERVATION_FACET_2026-10-05.md", "design/MODEL_WORK_LOG.jsonl",
        ],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": (
            "node tools/test_s63_observation_facet.cjs -> 95/95 PASS (twelve designed states from the store fixtures, slot/clock arithmetic vs the fixture's independent Python recomputation, classification parity with states.evaluate(), first-above vs witnessed crossing, plan conservation, stamp replacement rules incl. nulls, copy scan, reduced motion, S-60 usage); "
            "node tools/s63_cold_review.cjs <staging> -> checks PASS with true-viewport 1600/1280 captures (no-store pass on the real clock + labeled fixture passes under a fixed clock) and paired reference captures of the 24a-24c artboards at the same viewports (s63_cold_review_report.json); "
            "python tools/s63_protection_check.py before|after + compare -> verdict OK (must_not_change moved: NONE; canonical market_map_2026-10-01.html byte-identical 61eee998…; remediation fix-strings present; history store untouched)."
        ),
        "notes_limitations": (
            "The observation store is DISABLED by default (no admitted provider): the facet renders the calm disabled state on the real artifact, and every live-looking capture in views/audit/s63/ is a LABELED staging fixture (store document injected + fixed clock) built through the real store code — nothing becomes product data. "
            "The display classification mirrors the S-31 rules for the sampled path; the witnessed-crossing pairing is deliberately STRICTER than the chain rule (a missing poll slot breaks pairing, per the design preview). The store's own events remain the record when the document carries them. "
            "Age/latency budgets (60 s poll floor, 180 s exchange-age budget) are configurable engineering defaults, not market-data guarantees; no provider/model admission, no live/calibrated claim, no promotion. S-63 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step."
        ),
        "completion_report": "design/RECEIPT_S63_OBSERVATION_FACET_2026-10-05.md",
        "completion_report_section": "n/a (new receipt; sections 1-6)",
        "date": "2026-10-05",
        "node": "S-63",
        "summary": (
            "S-63 observation facet and TODAY stamps: the drawer facet (proximity gauge, sampled path with explicit gaps, first-seen-above vs witnessed crossing, expected-slot coverage, state ribbon, three clocks, event strip, outbox dry-run, source/capability/delay details) renders under the unchanged PLAN from the EXISTING observation store; the TODAY EOD stamp is replaced only by a valid dated observation (dated EOD fallback, EOD figure dated in the tooltip); per-panel freshness labels only — no global LIVE; "
            "fixtures + cold review with paired same-viewport product/reference captures; staging build only; canonical untouched; no promotion."
        ),
        "artifacts": [
            "ui/js/obs_facet.js (sha256 " + sha(REPO / "ui/js/obs_facet.js") + ")",
            "ui/css/obs_facet.css (sha256 " + sha(REPO / "ui/css/obs_facet.css") + ")",
            "tools/test_s63_observation_facet.cjs (sha256 " + sha(REPO / "tools/test_s63_observation_facet.cjs") + ")",
            "tools/s63_cold_review.cjs (sha256 " + sha(REPO / "tools/s63_cold_review.cjs") + ")",
            "tools/live_shortlist/make_s63_fixtures.py (sha256 " + sha(REPO / "tools/live_shortlist/make_s63_fixtures.py") + ")",
            "tools/live_shortlist/fixtures/s63_fixture_docs.json (sha256 " + sha(REPO / "tools/live_shortlist/fixtures/s63_fixture_docs.json") + ")",
            "views/staging/s63_observation_facet_20261005_hermes_sub03.html (sha256 " + sha(REPO / ARTIFACT) + "; " + str((REPO / ARTIFACT).stat().st_size) + " B)",
            "design/RECEIPT_S63_OBSERVATION_FACET_2026-10-05.md (sha256 " + sha(REPO / "design/RECEIPT_S63_OBSERVATION_FACET_2026-10-05.md") + ")",
            "views/audit/s63/ consoles + reports + protection JSONs + paired screenshots",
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
