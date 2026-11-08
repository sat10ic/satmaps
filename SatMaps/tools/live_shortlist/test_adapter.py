#!/usr/bin/env python3
"""S-30 adapter tests. Stdlib only. Run: py -3.14 tools/live_shortlist/test_adapter.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import make_staging_fixture

FAILED = []


def check(name, fn):
    try:
        fn()
        print("PASS -", name)
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print("FAIL -", name, "->", repr(e))


def load_fixture(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf-8") as f:
        return json.load(f)


def test_disabled_default():
    cfg = adapter.load_config()
    assert cfg["enabled"] is False, "config default must be enabled=false"
    assert adapter.operational_enabled(cfg) is False
    try:
        adapter.operational_enabled({"enabled": True, "source": {"admissibility": "research_only"}})
    except adapter.SourceDisabled:
        return
    raise AssertionError("enabled=true with research_only must raise SourceDisabled")


def test_enabled_flag_must_be_boolean_true():
    assert adapter.operational_enabled({"enabled": "false", "source": {"admissibility": "licensed"}}) is False
    assert adapter.operational_enabled({"enabled": 1, "source": {"admissibility": "licensed"}}) is False


def test_suitability_verdict():
    s = adapter.source_suitability()
    assert s["research_replay"] is True and s["operational_alerts"] is False
    assert "DEC-064" in s["reason"]


def test_normalize_full_row():
    raw = load_fixture("observation_sample.json")[0]
    obs = adapter.normalize_observation(raw, provider="fixture", received_at="2026-10-02T15:32:00+05:30",
                                        session="2026-10-02")
    assert obs["available"] is True and obs["missing"] == ["volume_unit"]
    assert obs["identity_status"] == "unverified"
    assert obs["ltp"] == 512.3
    assert obs["value_unit"] == "INR"
    assert obs["cum_value"] == 41490000
    assert obs["exchange_ts"] == "2026-10-02T15:29:00+05:30"


def test_normalize_sparse_row_nulls():
    raw = next(r for r in load_fixture("observation_sample.json") if r["symbol"] == "TBZ")
    obs = adapter.normalize_observation(raw, provider="fixture", received_at="now",
                                        session="2026-10-02")
    assert obs["day_high"] is None and obs["cum_volume"] is None and obs["prev_close"] is None
    assert obs["available"] is True and obs["missing"] == []


def test_tz_required_never_guessed():
    raw = load_fixture("observation_sample.json")[0]
    raw = dict(raw, exchange_ts="2026-10-02T15:29:00")  # naive
    obs = adapter.normalize_observation(raw, provider="fixture", received_at="now",
                                        session="2026-10-02")
    assert obs["available"] is False and "exchange_ts" in obs["missing"]
    try:
        adapter.parse_ts("2026-10-02T15:29:00")
    except ValueError:
        return
    raise AssertionError("parse_ts must reject naive timestamps")


def test_units_never_guessed():
    raw = next(r for r in load_fixture("observation_sample.json") if r["symbol"] == "INDORAMA")
    obs = adapter.normalize_observation(raw, provider="fixture", received_at="now",
                                        session="2026-10-02")
    assert obs["cum_value"] is None and "value_unit" in obs["missing"]
    assert obs["volume_unit"] is None


def test_series_rejected():
    try:
        adapter.validate_series("FUT")
    except ValueError:
        return
    raise AssertionError("derivative series must be rejected")


def test_exact_symbol_series_pair_validation():
    raw = load_fixture("observation_sample.json")[0]
    obs = adapter.normalize_observation(raw, provider="fixture", received_at="now",
                                        session="2026-10-02", universe={("KABRAEXTRU", "EQ")})
    assert obs["identity_status"] == "validated"
    try:
        adapter.normalize_observation(raw, provider="fixture", received_at="now",
                                      session="2026-10-02", universe={("KABRAEXTRU", "BE")})
    except ValueError:
        return
    raise AssertionError("symbol with wrong series must be rejected")


def test_symbol_only_universe_is_rejected_as_ambiguous():
    raw = load_fixture("observation_sample.json")[0]
    try:
        adapter.normalize_observation(raw, provider="fixture", received_at="now",
                                      session="2026-10-02", universe={"KABRAEXTRU"})
    except ValueError as exc:
        assert "(symbol, series)" in str(exc)
        return
    raise AssertionError("symbol-only universe must not certify series identity")


def test_redacted_nse_quote_normalizes_naive_timestamp_as_unavailable():
    raw = {
        "updatedAt": "2026-10-03T18:08:26.896751609Z",
        "stock": {
            "type": "CM", "symbol": "WELCORP", "series": "EQ",
            "openPrice": 2708.0, "highPrice": 2731.3, "lowPrice": 2539.2,
            "preClosePrice": 2717.0, "lastTradedPrice": 2580.1,
            "volume": 2309126, "value": 603.157565956,
            "latestTimestamp": "2026-10-01 16:00:28",
        },
    }
    obs = adapter.normalize_nse_quote(raw, provider="nse-mcp-replay",
                                      received_at="2026-10-03T18:09:00Z", session="unknown",
                                      universe={("WELCORP", "EQ")})
    assert obs["identity_status"] == "validated"
    assert obs["ltp"] == 2580.1 and obs["day_open"] == 2708.0
    assert obs["cum_volume"] == 2309126 and obs["volume_unit"] is None
    assert obs["cum_value"] is None and "value_unit" in obs["missing"]
    assert obs["exchange_ts"] is None and "exchange_ts" in obs["missing"]
    assert obs["available"] is False and obs["cache_updated_at"].endswith("Z")


def test_freeze_inspect_only():
    rows = load_fixture("eod_payload_snippet.json")
    frozen = adapter.freeze_shortlist(rows, source_session="2026-10-01")
    kabra, tbz = frozen[0], frozen[1]
    assert kabra["trigger"] == 500.0 and kabra["inspect_only"] is False
    assert tbz["invalidation"] is None and tbz["inspect_only"] is True  # never fabricated


def test_invalid_frozen_levels_are_inspect_only_without_rewrite():
    rows = [
        {"symbol": "ZERO", "series": "EQ", "trigger": 0, "invalidation": -1},
        {"symbol": "NAN", "series": "EQ", "trigger": float("nan"), "invalidation": 1},
        {"symbol": "ORDER", "series": "EQ", "trigger": 10, "invalidation": 10},
        {"symbol": "GOOD", "series": "EQ", "trigger": 10, "invalidation": 9},
    ]
    frozen = adapter.freeze_shortlist(rows, source_session="2026-10-01")
    assert [r["inspect_only"] for r in frozen] == [True, True, True, False]
    assert frozen[0]["trigger"] == 0 and math.isnan(frozen[1]["trigger"])
    assert [r["trigger"] for r in frozen[2:]] == [10, 10]
    assert frozen[0]["inspect_only_reason"]


def test_monitored_never_truncates_pins():
    cfg = {"monitored": {"pins": ["P%02d" % i for i in range(25)],
                         "positions": ["POS1"], "auto": ["A%02d" % i for i in range(30)], "cap": 20}}
    mon = adapter.select_monitored(cfg)
    assert len(mon["pins"]) == 25 and mon["positions"] == ["POS1"]
    assert len(mon["auto"]) == 20
    assert mon["truncated_report"]["auto_kept"] == 20
    assert len(mon["truncated_report"]["truncated"]) == 10
    for invalid in (-1, True, 1.5):
        try:
            adapter.select_monitored({"monitored": {"auto": ["A", "B", "C"], "cap": invalid}})
        except ValueError:
            pass
        else:
            raise AssertionError("invalid cap silently sliced monitored names: %r" % (invalid,))


def test_backoff_floor():
    assert adapter.poll_delay(0) == 60
    assert adapter.poll_delay(1) == 120
    assert adapter.poll_delay(10) == 900
    assert adapter.poll_delay(0, floor_seconds=10) == 60  # floor is a hard minimum
    assert adapter.poll_delay(0, floor_seconds=60, cap_seconds=30) == 60
    assert adapter.poll_delay(2, floor_seconds=60, cap_seconds=30) == 60
    assert adapter.poll_delay(10**100, floor_seconds=60, cap_seconds=900) == 900
    for bad in (True, -1, 1.5, "4"):
        try:
            adapter.poll_delay(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid attempt accepted: %r" % (bad,))
    try:
        adapter.poll_delay(0, cap_seconds=-1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative cap accepted")


def test_provenance_redaction():
    rec = {"provider": "x", "token": "SECRET", "api_key": "SECRET",
           "url": "https://example.com/quote?key=SECRET", "endpoint": "/quote",
           "nested": [{"client_secret": "NESTED-CANARY",
                       "url": "https://user:PASSCANARY@example.com/quote?token=URLCANARY"}],
           "userinfo": "https://user:PASSCANARY@example.com/quote",
           "upper_url": "HTTPS://FAKE_USER:FAKE_PASSWORD@example.invalid/path?token=FAKE_CANARY_ONLY"}
    out = adapter.redact_provenance(rec)
    assert "token" not in out and "api_key" not in out
    assert out["url"] == "https://example.com/quote?<redacted>"
    assert out["endpoint"] == "/quote"
    encoded = json.dumps(out)
    for canary in ("NESTED-CANARY", "PASSCANARY", "URLCANARY", "FAKE_USER",
                   "FAKE_PASSWORD", "FAKE_CANARY_ONLY"):
        assert canary not in encoded
    assert out["nested"][0]["url"] == "https://example.com/quote?<redacted>"
    assert out["userinfo"] == "https://example.com/quote"
    assert out["upper_url"] == "https://example.invalid/path?<redacted>"


def test_malformed_url_is_removed_without_leaking_userinfo():
    record = {"nested": {"endpoint": "https://FAKE_USER:FAKE_PASS@[broken/path"}}
    out = adapter.redact_provenance(record)
    encoded = json.dumps(out)
    assert "FAKE_USER" not in encoded and "FAKE_PASS" not in encoded
    assert out["nested"]["endpoint"] == "<redacted-url>"


def test_build_document_redacts_source_and_observation_tree():
    row = {"symbol": "X", "series": "EQ", "trigger": 10.0, "invalidation": 9.0}
    observation = {"symbol": "X", "series": "EQ", "ltp": 10.0,
                   "provider_token": "OBS-CANARY",
                   "provenance": {"nested_secret": "NESTED-CANARY"},
                   "request": "https://u:PASSWORDCANARY@host/path?key=QUERYCANARY"}
    doc = adapter.build_document(
        {"source": {"provider": "https://u:PASSWORDCANARY@host/feed?token=PROVIDERCANARY",
                    "session": "2026-10-02", "provenance": {"api-key": "SOURCE-CANARY"}},
         "poll": {"floor_seconds": 60, "cap_seconds": 30}},
        [observation], [row], generated_at="2026-10-02T15:00:00+05:30")
    encoded = json.dumps(doc)
    for canary in ("PASSWORDCANARY", "QUERYCANARY", "PROVIDERCANARY",
                   "NESTED-CANARY", "OBS-CANARY", "SOURCE-CANARY"):
        assert canary not in encoded
    assert doc["poll"]["cap_seconds"] == 60


def test_isolation_no_coupling():
    hits = []
    for root in ("ui", "tools"):
        for dirpath, _dirs, files in os.walk(os.path.join(REPO, root)):
            norm = dirpath.replace("/", os.sep)
            if norm.endswith(os.path.join("tools", "live_shortlist")):
                continue
            for f in files:
                if not f.endswith((".js", ".py")):
                    continue
                p = os.path.join(dirpath, f)
                try:
                    txt = open(p, encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                if "live_shortlist" in txt:
                    hits.append(p)
    assert not hits, "coupling found: %s" % hits


def test_replay_document_keeps_frozen_eod_session_separate_from_observation_session():
    cfg = adapter.load_config()
    cfg["source"] = {"provider": "fixture-replay", "transport": "replay",
                     "session": make_staging_fixture.OBSERVATION_SESSION,
                     "admissibility": "research_only"}
    eod_rows = [{"symbol": "X", "series": "EQ", "trigger": 12, "invalidation": 10}]
    doc = make_staging_fixture.build_replay_document(cfg, [], eod_rows)
    assert doc["source"]["session"] == "2026-10-02"
    assert doc["frozen"][0]["source_session"] == "2026-10-01"


if __name__ == "__main__":
    import adapter  # noqa: E402

    tests = [
        ("disabled by default (DEC-064)", test_disabled_default),
        ("operational flag requires boolean true", test_enabled_flag_must_be_boolean_true),
        ("suitability verdict research-only", test_suitability_verdict),
        ("normalize full row", test_normalize_full_row),
        ("normalize sparse row keeps nulls", test_normalize_sparse_row_nulls),
        ("timezone required, never guessed", test_tz_required_never_guessed),
        ("units never guessed", test_units_never_guessed),
        ("series restricted to EQ/BE/BZ", test_series_rejected),
        ("exact symbol/series pair validated", test_exact_symbol_series_pair_validation),
        ("symbol-only universe rejected", test_symbol_only_universe_is_rejected_as_ambiguous),
        ("NSE receipt normalization preserves unknowns", test_redacted_nse_quote_normalizes_naive_timestamp_as_unavailable),
        ("freeze: missing levels => inspect_only", test_freeze_inspect_only),
        ("freeze: invalid levels remain inspect-only", test_invalid_frozen_levels_are_inspect_only_without_rewrite),
        ("pins/positions never truncated", test_monitored_never_truncates_pins),
        ("poll backoff floor 60s", test_backoff_floor),
        ("provenance redaction", test_provenance_redaction),
        ("malformed URL redaction", test_malformed_url_is_removed_without_leaking_userinfo),
        ("document redacts source and observation trees", test_build_document_redacts_source_and_observation_tree),
        ("replay keeps frozen and observed sessions distinct", test_replay_document_keeps_frozen_eod_session_separate_from_observation_session),
        ("isolation (no coupling)", test_isolation_no_coupling),
    ]
    for name, fn in tests:
        check(name, fn)
    total = len(tests)
    print("%d/%d PASS" % (total - len(FAILED), total))
    sys.exit(1 if FAILED else 0)
