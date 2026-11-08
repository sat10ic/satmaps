"""Wave 2d: the stress basket data file is well formed and every symbol was checked against the real bhavcopy."""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASKET = os.path.join(HERE, "stress_basket.json")
BHAV = os.path.join(HERE, "..", "..", "..", "data", "bhavcopy", "sec_bhavdata_full_26102026.csv")


def _doc():
    with open(BASKET, encoding="utf-8") as fh:
        return json.load(fh)


def test_five_buckets_with_plain_english_tests_and_no_invented_symbols():
    doc = _doc()
    assert [b["id"] for b in doc["buckets"]] == list("ABCDE")
    assert [len(b["slots"]) for b in doc["buckets"]] == [5, 4, 4, 3, 2]
    for b in doc["buckets"]:
        assert len(b["tests"].split()) >= 15
        assert b["symbols"] == [s["options"][0]["nseSymbol"] for s in b["slots"]]
        for s in b["slots"]:
            for o in s["options"]:
                assert o["status"] in ("OK", "RENAMED", "MISSING")
                assert (o["status"] == "OK") == (o["docSymbol"] == o["nseSymbol"] and o["series"] is not None)
    all_doc = {o["docSymbol"] for b in doc["buckets"] for s in b["slots"] for o in s["options"]}
    assert {"GEVT&D", "lauruslabs", "AEGISLOG", "OLAELEC"} <= all_doc      # the doc's own spellings are kept
    assert doc["counts"]["slots"] == 18 and doc["counts"]["optionSymbols"] == len(all_doc) == 31
    assert "20" in doc["docCountNote"]                                   # the doc-count mismatch is disclosed


def test_every_listed_nse_symbol_exists_in_the_26_oct_bhavcopy():
    import pytest
    if not os.path.exists(BHAV):
        pytest.skip("bhavcopy not present")
    with open(BHAV, encoding="utf-8", errors="replace") as fh:
        rows = {r[0].strip(): r[1].strip() for i, r in enumerate(csv.reader(fh)) if i and r}
    for b in _doc()["buckets"]:
        for s in b["slots"]:
            for o in s["options"]:
                if o["status"] != "MISSING":
                    assert rows.get(o["nseSymbol"]) == "EQ", o
    assert rows.get("GVT&D") == "EQ" and "GEVT&D" not in rows
