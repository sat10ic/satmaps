#!/usr/bin/env python3
"""Append ONE S-64 work-log row to design/MODEL_WORK_LOG.jsonl (run once, after the
build + cold review + receipt). Mirrors the S-63 row shape.
"""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = "views/staging/s64_watchlist_feed_health_20261005_hermes_sub02.html"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s64-watchlist-feed-health-20261005-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-05): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-64 (G7): Watchlist FEED and Health views — bounded shortlist gauge rows with proximity/age sort and pause per name, explicit overflow, masthead FEED cell (monitor status only), Health live-inputs (capabilities/clocks/gaps/rate limits/last good/redacted outbox)",
        "deliverable": (
            "S-64 Watchlist / FEED / Health delivered by REUSING the existing observation store (window.LIVE_SHORTLIST, contract satmaps.live_shortlist.v1) and the S-63 model layer (window.SatMapsObsFacet: readStore / buildView / validObs / slotModel / clockModel / unitDistance / fmtAge) — no new feed, no network, no timers; the S-60 shared graphic (window.SATMapsNeeded) carries the off states. "
            "(1) WATCHLIST (Explore › Watchlist): one gauge row per monitored name (symbol/setup, row gauge on the −3.5…+1.5 ATR scale from the frozen trigger, state stamp, coverage mini-strip, age chip, Pause/Resume per name); sort by proximity or age (fresh → stale → gap → paused → other, then |distance|/age, then symbol); the default cap is 20 and applies to auto names ONLY — the pins+positions-never-truncated rule is enforced by the existing adapter.select_monitored, every overflow is stated with its reason and unlock ('4 auto names sit beyond the 20-name cap and are not monitored: … · needs: a higher monitored cap (config) or a pin' + '22 rows shown — 2 beyond the 20-name default cap: pinned and recorded-position names are never dropped by it.'); missing data stays named ('No frozen plan' / 'No sample yet' / 'Inspect only' / 'distance unit unavailable — no ATR20 or ADR20 on this row; nothing is estimated'), never 0/dash/blank. "
            "(2) FEED CELL (masthead): provider chip + monitor status only ('17 of 22 fresh' / 'monitor off') — never a global freshness claim — and it links to Health (SATMAPS_EXPLORE.go('health')). "
            "(3) HEALTH (Data health › Live inputs): actual provider capabilities (declared values; what is NOT provided carries its unlock), rate limits (poll floor / backoff / cap / exchange-age budget — use is 'not measured', never invented), the last good sample with the three clocks (+20 s / +46 s offsets, age vs the 180 s budget), sampling gaps as expected-slot arithmetic, and the redacted alert outbox — dry-run / blocked / sent are DISTINCT and 'sent' is claimed ONLY with a receipt (sent-without-receipt reads Unconfirmed · 'no receipt recorded — not claimed as sent'); destinations render redacted (••••••••)."
        ),
        "role": "subagent build lane (S-64 Watchlist / FEED / Health views)",
        "scope": (
            "ui/js/feed_health.js (new module: store reader via the S-63 layer, watchlist row/view model, sort/pause/overflow, feed-cell model, health view model, redacted outbox mapper, DOM renderers) + ui/css/feed_health.css (family fh-* / wl-*) + ui/html/shell.html (FEED cell host + watchlist host + datahealthwrap note; orchestrator remediation fixes preserved) + ui/js/explore.js (screen routing: watchlist renders renderWatchlist, health appends renderHealth) + build_theme_matrix.py (embed feed_health.js + append feed_health.css; optional by construction) + tools/live_shortlist/make_s64_fixtures.py + tools/live_shortlist/fixtures/s64_fixture_docs.json (labeled fixture docs built through the REAL adapter/states code incl. the monitored cap rule) + tools/test_s64_feed_health.cjs (71 model+DOM fixtures) + tools/s64_cold_review.cjs (paired product/reference captures) + tools/s64_protection_check.py / tools/s64_protection_compare.py + "
            "views/staging/s64_watchlist_feed_health_20261005_hermes_sub02.html + views/audit/s64/ evidence + design/RECEIPT_S64_WATCHLIST_FEED_HEALTH_2026-10-05.md + one worklog row. "
            "No graph edit, no spec_loop --record, no promotion, no canonical writes. Orchestrator 2026-10-04/05 remediation files re-read fresh and left intact (fix strings guarded); needed.js / newsprint_needed.css unchanged (S-60 contract used, not modified); obs_facet.js / obs_facet.css unchanged (S-63 layer reused, not forked)."
        ),
        "files": [
            "ui/js/feed_health.js", "ui/css/feed_health.css", "ui/html/shell.html", "ui/js/explore.js",
            "build_theme_matrix.py",
            "tools/live_shortlist/make_s64_fixtures.py", "tools/live_shortlist/fixtures/s64_fixture_docs.json",
            "tools/test_s64_feed_health.cjs", "tools/s64_cold_review.cjs",
            "tools/s64_protection_check.py", "tools/s64_protection_compare.py",
            ARTIFACT,
            "design/RECEIPT_S64_WATCHLIST_FEED_HEALTH_2026-10-05.md", "design/MODEL_WORK_LOG.jsonl",
        ],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": (
            "node tools/test_s64_feed_health.cjs -> 71/71 PASS (watchlist model: rows/states/stamps/distances/ages vs the fixture's independent Python recomputation, proximity+age sort orders, pause/resume incl. DOM click, overflow model + held-position protection, null states, unit-less rows, disabled states; feed cell model+DOM incl. the Health link; health model+DOM: capabilities/rate-limits/clocks/gaps/outbox matrix + redaction; copy scan; plan conservation; reduced motion; S-60/S-63 reuse incl. a behavioral call-through proof); the suite caught and the lane fixed one real module bug (health view never set state='active' — buildHealthView) before the delivered build; "
            "node tools/s64_cold_review.cjs <sub02 artifact> -> 34/34 checks PASS; 19 shots; true-viewport 1600/1280 captures (watchlist active/paused/keyboard/lower, health active/outbox/error, feed cell off/active) + paired reference captures of the 24b/24c artboards at the same viewports (s64_cold_review_report.json); "
            "python tools/s64_protection_check.py before|after + compare -> verdict OK (must_not_change moved: NONE; canonical market_map_2026-10-01.html byte-identical 61eee998…; remediation fix-strings present; history store untouched; obs_facet reuse sources unmoved)."
        ),
        "notes_limitations": (
            "The observation store is DISABLED by default (no admitted provider): the Watchlist, FEED cell and Health render their complete off states on the real artifact, and every live-looking capture in views/audit/s64/ is a LABELED staging fixture (store document injected + fixed clock) built through the real store code — nothing becomes product data. "
            "Rate-limit use is not measured (the poller runs outside the page); the 20-name default cap, 60 s poll floor and 180 s exchange-age budget are configurable engineering defaults, not market-data guarantees. The watchlist never claims P&L, fills or exit language — a watch is not a position. "
            "No provider/model admission, no live/calibrated claim, no promotion. S-64 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step."
        ),
        "completion_report": "design/RECEIPT_S64_WATCHLIST_FEED_HEALTH_2026-10-05.md",
        "completion_report_section": "n/a (new receipt; sections 1-6)",
        "date": "2026-10-05",
        "node": "S-64",
        "summary": (
            "S-64 Watchlist FEED and Health views: the bounded shortlist Watchlist (gauge rows, proximity/age sort, pause per name, configurable default 20 with explicit overflow — held positions and pins never silently truncated), the masthead FEED cell (monitor status only, links to Health) and the Health live-inputs view (actual provider capabilities, clocks, gaps, rate limits, last good sample, redacted outbox with dry-run/blocked/sent DISTINCT and 'sent' only with a receipt) render from the EXISTING observation store by reusing the S-63 model layer and the S-60 graphic; "
            "fixtures + cold review with paired same-viewport product/reference captures; staging build only; canonical untouched; no promotion."
        ),
        "artifacts": [
            "ui/js/feed_health.js (sha256 " + sha(REPO / "ui/js/feed_health.js") + ")",
            "ui/css/feed_health.css (sha256 " + sha(REPO / "ui/css/feed_health.css") + ")",
            "ui/js/explore.js (sha256 " + sha(REPO / "ui/js/explore.js") + ")",
            "tools/test_s64_feed_health.cjs (sha256 " + sha(REPO / "tools/test_s64_feed_health.cjs") + ")",
            "tools/s64_cold_review.cjs (sha256 " + sha(REPO / "tools/s64_cold_review.cjs") + ")",
            "tools/live_shortlist/make_s64_fixtures.py (sha256 " + sha(REPO / "tools/live_shortlist/make_s64_fixtures.py") + ")",
            "tools/live_shortlist/fixtures/s64_fixture_docs.json (sha256 " + sha(REPO / "tools/live_shortlist/fixtures/s64_fixture_docs.json") + ")",
            "views/staging/s64_watchlist_feed_health_20261005_hermes_sub02.html (sha256 " + sha(REPO / ARTIFACT) + "; " + str((REPO / ARTIFACT).stat().st_size) + " B)",
            "design/RECEIPT_S64_WATCHLIST_FEED_HEALTH_2026-10-05.md (sha256 " + sha(REPO / "design/RECEIPT_S64_WATCHLIST_FEED_HEALTH_2026-10-05.md") + ")",
            "views/audit/s64/ consoles + reports + protection JSONs + paired screenshots",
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
