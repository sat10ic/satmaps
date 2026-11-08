#!/usr/bin/env python3
"""Append ONE S-38 work-log row to design/MODEL_WORK_LOG.jsonl (run once)."""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s38-quant-admitted-20261004-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-04): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-38 admitted-path completion (G6): Quant preset wired to the admitted FYERS source (DEC-085) - master-built dated universe + 15-min candles + result interactions + staging build + cold review",
        "deliverable": ("S-38 remaining acceptance delivered over the admitted FYERS source (DEC-085, SATMAPS_S39_ADMITTED=1 read file-first). "
            "(1) DATED UNIVERSE: public FYERS master https://public.fyers.in/sym_details/NSE_FO.csv (81,280 rows, 653 futures, sha256 3acac877...; col7 2026-10-01) parsed with the S-39 conventions; 219 futures underlyings minus 6 index products (NIFTY/BANKNIFTY/FINNIFTY/MIDCPNIFTY/NIFTYNXT50/NIFTYFPI) = 213 stock underlyings; nearest master-listed expiry >= as_of per underlying -> 213 front-month members, REAL expiry 2026-10-27 (last-Tuesday reality recorded; last-Thursday convention stays recorded-stale). "
            "(2) SESSION: Sunday 2026-10-04 scan -> most recent trading session 2026-10-01 (2026-10-02 provider no_data = exchange holiday; frozen bhavcopy 02102026.csv carries 01-Oct data, sha A59EF1A6...); 213/213 members returned 26 15-min bars (09:15-09:30 IST first bar on every row), 5,538 candles, 0 provider errors, throttled + JSONL resume cache. "
            "(3) RULE: exact SOURCE_RULE tree via the S-39 evaluator (1.5 multiplier + SIGNED denominator preserved; =1/=2 day-ordinal; zero denominator = error). Outcomes: matched 6 / not matched 207 / unavailable 0 / error 0, evaluated 213 of 213; matches ADANIGREEN/BHARTIARTL/ICICIGI/MAXHEALTH/PETRONET/POLYCAB 26OCTFUT. "
            "(4) RESULT INTERACTIONS: ONE population (213 rows) -> compact cards + sortable table + detail; counts line + legend mapping unknown(unavailable)/failed(error); detail uses ACTUAL dated candles (both day-ordinal bars with IST bounds + full OHLCV + all-session 26-bar disclosure) and separates rule match (leg-by-leg) vs shape description vs tested performance (NOT EVALUATED); row opens the existing stock detail via the underlying equity (equity-keyed drawer, labeled handoff); explicit-only shortlist add/remove/dedupe via the shared SATMAPS_WATCH contract with data-source/data-session identity; honest freshness label 'Freshness: unverified' (no SLA). "
            "(5) SOURCE: tools/s38_quant_admitted_scan.py (new; refuses without the gate), ui/js/screener.js (admitted-path wiring; disabled path + PRESETS unchanged), ui/css/app.css (detail/freshness/legend/state styles), build_theme_matrix.py (new optional --screener-result, validated + HTML-safe embed; absent -> byte-identical bundle behavior). "
            "(6) STAGING: views/staging/s38_quant_admitted_20261004_hermes_sub01.html (42,199,496 B, sha 77c79efd...; --no-history --no-persist, frozen input sha verified); embedded payload 1 real script tag, parses. "
            "(7) TESTS: python 40/40 PASS exit 0 (incl. full 213-row payload replay with independent recomputation); DOM cjs 58 checks PASS exit 0; old suites 26/26 + 12 + results suite all PASS; S-39 suite 133/133 PASS. Cold review 0 failures / 0 console errors / 0 page errors / 0 remote requests at 1600x1000 + 1280x800 with labeled-fixture missing-data states and disabled fallback; screenshots viewed. Conservation: screener_eval.js byte-identical; screener.js +282/-24 (documented additions); canonical set byte-identical across the build window except ui/js/levels.js which is the ORCHESTRATOR 21:53 remediation edit (recorded, no rebuild per instruction; artifact embeds pre-remediation shell.html + app.js and post-remediation levels.js + copy.js - recorded). SecretGuard: payload clean; artifact scan only hits the public FYERS redirect URL baked in pre-existing app.js (present in hermes02 too). NO promotion, no spec_loop --record, no graph edit."),
        "role": "subagent build lane (S-38 admitted-path completion)",
        "scope": ("tools/s38_quant_admitted_scan.py + tools/test_s38_quant_admitted.py + tools/s38_quant_admitted_test.cjs + tools/s38_quant_cold_review.cjs + tools/s38_quant_conservation_check.py + ui/js/screener.js + ui/css/app.css + build_theme_matrix.py (--screener-result) + design/data/S38_QUANT_SCAN_2026-10-01.json + views/staging/s38_quant_admitted_20261004_hermes_sub01.html + views/audit/s38/ evidence + design/RECEIPT_S38_QUANT_ADMITTED_2026-10-04.md + one worklog row. No graph edit, no spec_loop --record, no promotion, no gate flip, no canonical writes, no token files. ../.env READ-ONLY; values never printed/logged/written. Orchestrator 21:53 remediation files not touched/reverted."),
        "files": ["tools/s38_quant_admitted_scan.py", "tools/test_s38_quant_admitted.py", "tools/s38_quant_admitted_test.cjs", "tools/s38_quant_cold_review.cjs", "tools/s38_quant_conservation_check.py", "ui/js/screener.js", "ui/css/app.css", "build_theme_matrix.py", "design/data/S38_QUANT_SCAN_2026-10-01.json", "views/staging/s38_quant_admitted_20261004_hermes_sub01.html", "design/RECEIPT_S38_QUANT_ADMITTED_2026-10-04.md", "design/MODEL_WORK_LOG.jsonl"],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": ("python tools/test_s38_quant_admitted.py -> 40/40 PASS exit 0 (views/audit/s38/s38_quant_test_console_20261004.txt); node tools/s38_quant_admitted_test.cjs -> 58 checks PASS exit 0 (s38_quant_dom_test_console_20261004.txt); node tools/screener_surface_test.cjs 26/26 PASS, screener_eval_test.cjs 12 checks PASS, screener_results_test.cjs all PASS; python tools/test_s39_admission.py 133/133 PASS; node tools/s38_quant_cold_review.cjs views/staging/s38_quant_admitted_20261004_hermes_sub01.html -> 0 failures / 0 console errors / 0 page errors / 0 remote requests exit 0 (s38_quant_cold_review_console_20261004.txt + report json; screenshots under views/audit/s38/ viewed). Conservation script OK (payload is the only new block; disabled needles intact). Canonicals: preflight_hashes_quant_before/after/after2 identical except ui/js/levels.js (orchestrator edit 21:53:11, recorded). Payload replay recomputes O1..C2 + plain-arithmetic legs + counts for all 213 rows. SecretGuard: payload clean; artifact scan hits only the public redirect URL in pre-existing app.js."),
        "notes_limitations": ("Freshness class UNVERIFIED until the Monday 2026-10-05 in-session observation (S-39 open item); product renders 'Freshness: unverified', never an SLA. Universe = current master snapshot only (no historical vintage; 2025/2024 inadmissible; weekly contracts/holiday shifts not modelled; last-Thursday convention recorded-stale). One session of rule matches = not efficacy, not tested performance, no parity claim. Index futures excluded by an explicit recorded set. The staging artifact embeds a MIXED remediation state: pre-remediation ui/html/shell.html + ui/js/app.js (module-level reads at 21:47:55, before the orchestrator's 21:53 edits) and post-remediation ui/js/levels.js + ui/js/copy.js (late reads); no rebuild performed per the orchestrator instruction - recorded in receipt section 10. S-38 stays BLOCKED in the graph; recording/promotion is the orchestrator's step. The builder emitted a benign content-date collision warning (01102026 vs 02102026 bhavcopy are byte-identical)."),
        "completion_report": "design/RECEIPT_S38_QUANT_ADMITTED_2026-10-04.md",
        "completion_report_section": "n/a (new receipt; sections 1-13)",
        "date": "2026-10-04",
        "node": "S-38",
        "summary": "S-38 admitted-path completion: Quant preset wired to the admitted FYERS source - 213-member master-built dated universe (real expiry 2026-10-27), session 2026-10-01, 213/213 symbols x 26 15-min bars, exact source tree -> 6 matched / 207 not matched / 0 unavailable / 0 error; result interactions (one population cards/table/detail, actual dated candles, rule vs shape vs NOT-EVALUATED performance, underlying handoff to existing drawer/shortlist with source+session identity, unverified freshness) delivered; staging build + 40/40 + 58-check + 133/133 tests + cold review 0 fails; conservation documented; no promotion.",
        "artifacts": [
            "tools/s38_quant_admitted_scan.py (sha256 d57641df1bbcba3a1b19f99aa2d333a371ee8e76f6739a3415f3890004be1279)",
            "tools/test_s38_quant_admitted.py (sha256 847c42c3e5cb0dd04f4ab04df49a244c46adcf1158b1229d9842d60ec6669f5b; 40/40 PASS)",
            "tools/s38_quant_admitted_test.cjs (sha256 4154ca6b927e95384135b6f68186e6136ab715529ca4e12674435d3c85b84c84; 58 checks PASS)",
            "tools/s38_quant_cold_review.cjs (sha256 8b3c1ff6eea34c460e6c1fa23682a5494d1fabfa7f12fb7810af0269b14d8728)",
            "tools/s38_quant_conservation_check.py (sha256 f19d540724da55bfdaff0aa266d91284eb2a74d8bb6a64a765b51de47c8880ef)",
            "ui/js/screener.js (sha256 9031e84deb54b02f886d60543778077f1fbc838f2234f743dd299d82032f6c03)",
            "ui/css/app.css (sha256 384ea55ba57ed9a035d19a8be3f3c683c5a10d5db74d37338d09caa6905437fb)",
            "build_theme_matrix.py (sha256 e4a3b71e38dec2a95dc9c59bd0b859f3f6880ba277d9ed0e2adce3ba1328ca3a; --screener-result)",
            "design/data/S38_QUANT_SCAN_2026-10-01.json (sha256 911c79fcd2876b8022db0ea75cb62b10e1bc0085ab777bc1aac7b0d18dc289c6)",
            "views/staging/s38_quant_admitted_20261004_hermes_sub01.html (sha256 77c79efdd75a3bd173f3c9f48822cf1eed0124e32699ed3fc81765d608d889ec)",
            "design/RECEIPT_S38_QUANT_ADMITTED_2026-10-04.md (sha256 " + sha(REPO / "design/RECEIPT_S38_QUANT_ADMITTED_2026-10-04.md") + ")",
            "views/audit/s38/ consoles + report json + screenshots (scan/build/test/dom/cold-review/conservation + preflight hashes)",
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
