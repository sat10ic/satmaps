from pathlib import Path

from tools.lab_display_payload import build_lab_display_payload


ROOT = Path(__file__).resolve().parents[1]


def test_lab_payload_uses_current_queue_and_honest_no_run_states():
    data = build_lab_display_payload(ROOT)
    assert len(data["queue"]["rows"]) == 85
    assert sum(data["queue"]["typeCounts"].values()) == 85
    assert len(data["queue"]["typeCounts"]) == 8
    assert data["queue"]["blockedCount"] == 24
    assert [row["row"] for row in data["unrunStudies"]] == [83, 84]
    assert all(row["status"] == "queued" for row in data["unrunStudies"])
    assert len(data["ledger"]["entries"]) == 2
    labels = {row["row"]: row["evidenceLabel"] for row in data["queue"]["rows"]}
    assert labels[1] == "PROVISIONAL KEEP"
    assert labels[29] == "INSUFFICIENT"
    assert data["setupAgeStudy"]["status"] == "insufficient-no-tested-buckets"
    assert data["setupAgeStudy"]["testedBuckets"] == 0


def test_s43_hypothesis_registration_preserves_source_and_unknown_definitions():
    rows = build_lab_display_payload(ROOT)["queue"]["rows"]
    hypothesis = next(row for row in rows if row["row"] == 85)
    assert hypothesis["type"] == "study"
    assert hypothesis["status"] == "definition_needed"
    assert hypothesis["idea"] == "Study an 8-week price pivot in momentum stocks"
    assert "Definition needed / Not tested" in hypothesis["evidenceLabel"]
    assert "@1ChartMaster" in hypothesis["annex"]
    assert hypothesis["hypothesis"] == "Does an 8-week price pivot help describe moves in momentum stocks? This is a question, not a result."
    assert "The 8-week pivot in momentum names is an under appreciated edge. Study it." in hypothesis["annex"]
    assert all(term in hypothesis["test"].lower() for term in
               ("before testing", "what counts as a pivot", "how far back to look", "which momentum stocks qualify", "when to check the price", "how much listing history is needed", "what outcome and time period to measure"))
    assert "Keep IPO listings separate from other stocks" in hypothesis["depends"]
    assert "no detector, result, signal, or telegram alert exists" in hypothesis["test"].lower()
    assert "signal" not in hypothesis
    assert "result" not in hypothesis


def test_self_check_remains_three_named_cells_and_provisional():
    data = build_lab_display_payload(ROOT)["selfCheck"]
    assert data["status"] == "provisional-self-check"
    assert len(data["cells"]) == 3
    assert all(cell["harnessMatches"] for cell in data["cells"])
    assert sum(cell["n"] for cell in data["cells"]) != data["pooledTrades"]


def test_v4_keep_parser_stops_before_reject_section():
    v4 = build_lab_display_payload(ROOT)["edgeV4"]
    assert v4["sha256"] == "BE97B2E6C3CFCA5214F9059DB95B16D0481EA9EA47D90A892F6C23A3951CF88B"
    assert v4["parsedKeepRows"] == 74
    assert len(v4["keepCells"]) == 74
    assert v4["sectionConsistent"] and not v4["duplicateKeys"]
    assert v4["familyRegimeStyleGroups"] == 20
    assert all(row["n"] >= 250 and row["ciLo"] > 0 for row in v4["keepCells"])
    assert v4["reported"] == {
        "validationTrades": 2971234, "totalCells": 630,
        "keep": 74, "reject": 458, "insufficient": 98,
    }
    assert v4["filenameVersion"] == "V4" and v4["internalTitle"] == "V2"


def test_v4_parser_does_not_ingest_top_reject_rows(tmp_path):
    from tools.lab_display_payload import _parse_v4

    report = tmp_path / "mini.md"
    report.write_text(
        "# Edge Table V2\n### KEEP — section\n"
        "| f | r | s | p | n | mean | ci | hit | verdict |\n"
        "| A | BULL | E1 | P1 | 250 | +0.2 | [+0.1, +0.3] | 51% | **KEEP** |\n"
        "### Top 25 REJECT Cells\n"
        "| X | BEAR | E2 | P2 | 999 | -0.1 | [-0.2, +0.1] | 49% | **REJECT** |\n"
        "### Supplemental Summary\n"
        "| A | BULL | E1 | P1 | 250 | +0.2 | [+0.1, +0.3] | 51% | **KEEP** |\n",
        encoding="utf-8",
    )
    assert len(_parse_v4(report)["keepCells"]) == 1
    report.write_text(report.read_text(encoding="utf-8").replace(
        "### Top 25 REJECT Cells", "### BoundaryRemoved"), encoding="utf-8")
    assert len(_parse_v4(report)["keepCells"]) == 2


def test_v4_parser_marks_duplicate_and_bad_ci_rows_as_inconsistent(tmp_path):
    from tools.lab_display_payload import _parse_v4

    report = tmp_path / "duplicates.md"
    row = "| A | BULL | E1 | P1 | 250 | +0.2 | [+0.1, +0.3] | 51% | **KEEP** |\n"
    bad = "| B | BULL | E1 | P1 | 250 | +0.2 | unknown | 51% | **KEEP** |\n"
    report.write_text("# Edge Table V2\n### KEEP\n" + row + row + bad + "### Top 25 REJECT\n", encoding="utf-8")
    parsed = _parse_v4(report)
    assert len(parsed["keepCells"]) == 2
    assert parsed["duplicateKeys"] == ["A/BULL/E1/P1"]
    assert not parsed["sectionConsistent"]


def test_missing_lab_sources_are_named_empty_states(tmp_path):
    data = build_lab_display_payload(tmp_path)
    assert data["queue"]["rows"] == []
    assert data["selfCheck"] is None
    assert data["edgeV4"] is None
    assert data["setupAgeStudy"]["status"] == "no-result-file"
