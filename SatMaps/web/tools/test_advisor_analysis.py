import pytest

from advisor_analysis import build_request, build_output, revalidate_request, validate_response


def sources():
    return {
        "setups": {"session": "2026-10-09", "stocks": {
            "READY": {"selection": {"status": "READY", "eligible": True, "quality": {"eligible": True}}},
            "WATCH": {"selection": {"status": "WATCH", "eligible": False, "quality": {"eligible": True}}},
            "REJECT": {"selection": {"status": "REJECTED", "eligible": False, "quality": {"eligible": False}}},
            "SYRMA": {"selection": {"status": "REJECTED", "eligible": False, "quality": {"eligible": False}}},
        }, "shortlist": ["READY"]},
        "readings": {"session": "2026-10-09", "stocks": {"READY": {"rs": 80}}, "groups": {"theme": {}, "industry": {}}},
        "today_slice": {"session": "2026-10-09", "groups": {"theme": [
            {"name": "Theme A", "win": {"1M": {"median": 5.0, "n": 10}}, "members": ["READY"]},
            {"name": "Theme B", "win": {"1M": {"median": 3.0, "n": 8}}, "members": ["WATCH"]},
        ], "industry": []}, "rows": []},
        "ep": {"session": "2026-10-09", "recent": []},
        "ipo": {"session": "2026-10-09", "items": []},
    }


def test_request_includes_only_eligible_cards_and_explicit_review_examples():
    req = build_request(sources(), charts=[])
    stocks = req["request"]["stocks"]
    assert set(stocks) == {"READY", "WATCH", "SYRMA"}
    assert stocks["WATCH"]["selectionStatus"] == "WATCH"
    assert stocks["SYRMA"]["reviewOnly"] is True
    assert req["request"]["themes"]["topByOneMonthReturn"]["basis"] == "available 1M median; not weighted ranking"


def test_stale_source_session_fails_closed():
    d = sources()
    d["readings"]["session"] = "2026-10-08"
    req = build_request(d, charts=[])
    assert req["status"] == "stale"
    assert req["request"] is None


def test_chart_provenance_is_per_entity_and_timeframe_limited(tmp_path):
    d = sources()
    image = tmp_path / "daily.png"
    image.write_bytes(b"chart bytes")
    req = build_request(d, charts=[{"id": "c1", "symbol": "READY", "timeframe": "1D", "path": str(image),
                                   "session": "2026-10-09", "capturedAt": "2026-10-11T10:30:00Z"}])
    rec = req["request"]["stocks"]["READY"]
    assert rec["inputMode"] == "chart-reviewed"
    assert rec["chartTimeframes"] == ["1D"]
    assert req["request"]["stocks"]["WATCH"]["inputMode"] == "metric-only"


def test_manifest_rejects_stale_session_and_missing_image(tmp_path):
    image = tmp_path / "daily.png"
    image.write_bytes(b"chart bytes")
    chart = {"id": "c1", "symbol": "READY", "timeframe": "1D", "path": str(image),
             "session": "2026-10-08", "capturedAt": "2026-10-11T10:30:00Z"}
    with pytest.raises(ValueError, match="current session"):
        build_request(sources(), charts=[chart])
    chart["session"] = "2026-10-09"
    chart["path"] = str(tmp_path / "missing.png")
    with pytest.raises(ValueError, match="does not exist"):
        build_request(sources(), charts=[chart])


def test_manifest_requires_zoned_capture_timestamp(tmp_path):
    image = tmp_path / "daily.png"
    image.write_bytes(b"chart bytes")
    chart = {"id": "c1", "symbol": "READY", "timeframe": "1D", "path": str(image),
             "session": "2026-10-09", "capturedAt": "2026-10-11T10:30:00"}
    with pytest.raises(ValueError, match="timezone"):
        build_request(sources(), charts=[chart])


def test_revalidation_detects_changed_sources_and_replaced_screenshot(tmp_path):
    image = tmp_path / "daily.png"
    image.write_bytes(b"original")
    chart = {"id": "c1", "symbol": "READY", "timeframe": "1D", "path": str(image),
             "session": "2026-10-09", "capturedAt": "2026-10-11T10:30:00Z"}
    req = build_request(sources(), charts=[chart])
    revalidate_request(req, sources())
    image.write_bytes(b"replaced")
    with pytest.raises(ValueError, match="stale"):
        revalidate_request(req, sources())
    image.write_bytes(b"original")
    d = sources()
    d["readings"]["stocks"]["READY"]["rs"] = 81
    with pytest.raises(ValueError, match="stale"):
        revalidate_request(req, d)


def test_response_cannot_claim_unseen_timeframe_or_unknown_evidence():
    req = build_request(sources(), charts=[])
    response = {"inputId": req["inputId"], "stocks": {"READY": {
        "summary": "A summary.", "thesis": "A thesis.", "supportingEvidence": [], "conflicts": [],
        "missingConfirmations": [], "nextChecks": [], "timeframes": {"1D": "An unseen chart."}, "evidenceRefs": ["not-in-request"],
    }}, "themes": {}}
    with pytest.raises(ValueError):
        validate_response(response, req["request"])


def test_timeframe_text_must_cite_matching_chart(tmp_path):
    image = tmp_path / "daily.png"
    image.write_bytes(b"chart bytes")
    req = build_request(sources(), charts=[{"id": "chart:READY:1D", "symbol": "READY", "timeframe": "1D",
                                           "path": str(image), "session": "2026-10-09", "capturedAt": "2026-10-11T10:30:00Z"}])
    response = {"inputId": req["inputId"], "stocks": {"READY": {
        "summary": "A summary.", "thesis": "A thesis.", "supportingEvidence": [], "conflicts": [],
        "missingConfirmations": [], "nextChecks": [], "timeframes": {"1D": "Visible daily move."},
        "evidenceRefs": ["setups:2026-10-09"],
    }}, "themes": {}}
    with pytest.raises(ValueError, match="cite its chart"):
        validate_response(response, req["request"])


def test_import_output_keeps_shared_selection_separate_and_provenance_explicit():
    req = build_request(sources(), charts=[])
    stock = {"summary": "Metric-only summary.", "thesis": "Evidence is limited.", "supportingEvidence": [],
             "conflicts": [], "missingConfirmations": ["Chart review is unavailable."], "nextChecks": [],
             "timeframes": {}, "evidenceRefs": ["setups:2026-10-09"]}
    response = {"inputId": req["inputId"],
                "stocks": {key: dict(stock, evidenceRefs=[req["request"]["stocks"][key]["evidenceRefs"][0]])
                           for key in req["request"]["stocks"]},
                "themes": {key: dict(stock, evidenceRefs=[req["request"]["themes"]["selected"][key]["evidenceRefs"][0]])
                           for key in req["request"]["themes"]["selected"]}}
    out = build_output(response, req["request"], runner="manual", model="unknown", generated_at="2026-10-11T00:00:00Z")
    assert out["stocks"]["READY"]["provenance"]["inputMode"] == "metric-only"
    assert out["stocks"]["READY"]["provenance"]["timeframes"] == []
    assert out["stocks"]["READY"]["provenance"]["evidenceRefs"] == ["setups:2026-10-09"]
    assert "selection" not in out["stocks"]["READY"]
