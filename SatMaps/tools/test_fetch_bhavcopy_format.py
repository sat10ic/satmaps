"""Format guard for fetch_bhavcopy: xlsx -> house CSV, CSV pass-through, HTML rejected.

Synthetic in-memory bytes only. No network: urlopen is mocked in the fetch-level test.
Run from SatMaps/:  pytest tools/test_fetch_bhavcopy_format.py -q -p no:cacheprovider
"""
import datetime as dt
import io
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_bhavcopy as fb  # noqa: E402

CSV_HEADER = "SYMBOL, SERIES, DATE1, CLOSE_PRICE, DELIV_PER"
CSV_BYTES = (CSV_HEADER + "\n"
             "20MICRONS, EQ, 05-Aug-2022, 108.10, 35.37\n").encode("utf-8")


def _xlsx_bytes(frame: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    frame.to_excel(buf, index=False)
    return buf.getvalue()


def test_xlsx_bytes_are_converted_to_house_csv():
    frame = pd.DataFrame({
        " SYMBOL ": [" 20MICRONS "],
        "SERIES": ["EQ"],
        "DATE1": ["05-Aug-2022"],
        "CLOSE_PRICE": ["108.10"],
        "DELIV_PER": ["35.37"],
    })
    data = _xlsx_bytes(frame)
    assert data[:2] == b"PK"  # precondition: really an xlsx

    out, note = fb.normalize_bhav(data)

    assert note == "converted xlsx -> csv"
    assert out == (
        "SYMBOL, SERIES, DATE1, CLOSE_PRICE, DELIV_PER\n"
        "20MICRONS, EQ, 05-Aug-2022, 108.10, 35.37\n"
    ).encode("utf-8")
    assert fb.is_bhav_csv(out)


def test_csv_bytes_pass_through_unchanged():
    out, note = fb.normalize_bhav(CSV_BYTES)

    assert out == CSV_BYTES
    assert note == ""


def test_html_bytes_are_rejected():
    html = b"<html><head><title>403 Forbidden</title></head><body>Access Denied</body></html>"

    out, note = fb.normalize_bhav(html)

    assert out is None
    assert note  # carries a reason for the status record


def test_corrupt_xlsx_is_rejected_not_raised():
    out, note = fb.normalize_bhav(b"PK\x03\x04 not really a zip")

    assert out is None
    assert note.startswith("xlsx unreadable")


def test_fetch_writes_nothing_for_html_body(tmp_path, monkeypatch):
    bhav = tmp_path / "bhav"
    monkeypatch.setattr(fb, "BHAV", str(bhav))
    monkeypatch.setattr(fb, "LOG", str(tmp_path / "fetch_log.jsonl"))

    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return b"<html>maintenance</html>"

    monkeypatch.setattr(fb.urllib.request, "urlopen",
                        lambda req, timeout=None: _Resp())

    rec = fb.fetch(dt.date(2022, 8, 8), base_url="http://test.invalid/", retries=1)

    assert rec["status"] == "bad_content"
    assert not (bhav / fb.target_name(dt.date(2022, 8, 8))).exists()
    assert not bhav.exists() or os.listdir(bhav) == []
