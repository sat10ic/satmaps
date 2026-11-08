# -*- coding: utf-8 -*-
"""Tests for the W4a feeds. Run from SatMaps/:  python -m pytest tools/feeds/test_feeds.py -q
No network: parsers run on payloads captured live on 2026-10-26 (tools/feeds/fixtures/)."""
from __future__ import annotations

import datetime as dt
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.feeds import (announcements, check_feeds, deals, earnings_restore, feed_registry, feedlib, fo_ban,  # noqa: E402
                         fo_oi, index_events, index_history, india_vix, insider, ipo_identity, nse_http,
                         participant_oi, sast, shareholding)
from tools.feeds.nse_http import FeedFetchError, NseClient  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures"


def fx_text(name):
    return (FX / name).read_text(encoding="utf-8")


def fx_json(name):
    return json.loads(fx_text(name))


# ----------------------------------------------------------------------------- fake http
class FakeResp:
    def __init__(self, status=200, content=b"", url="http://x"):
        self.status_code, self.content, self.url = status, content, url


class FakeSession:
    def __init__(self, responses):
        self.headers = {}
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(url)
        if url == "https://www.nseindia.com/":
            return FakeResp(200, b"<html></html>", url)
        r = self.responses.pop(0)
        return FakeResp(r[0], r[1], url) if isinstance(r, tuple) else r


class Clock:
    def __init__(self):
        self.t, self.sleeps = 0.0, []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def mk_client(responses, **kw):
    clk = Clock()
    c = NseClient(cache_dir=None, session=FakeSession(responses), sleep=clk.sleep, clock=clk.now, **kw)
    return c, clk


# ============================================================================= nse_http
def test_retry_on_transient_status_then_success():
    c, clk = mk_client([(503, b""), (429, b""), (200, b'{"a": 1}')])
    assert c.get_json("https://www.nseindia.com/api/x") == {"a": 1}
    assert c.request_count == 3
    assert clk.sleeps and max(clk.sleeps) >= 2.0          # backoff happened


def test_403_triggers_rewarm_and_gives_up_after_retries():
    c, _ = mk_client([(403, b"")] * 6, retries=2)
    with pytest.raises(FeedFetchError) as e:
        c.get_bytes("https://www.nseindia.com/api/x")
    assert "gave up" in str(e.value)
    assert c.s.calls.count("https://www.nseindia.com/") >= 2  # warm-up repeated after 403


def test_404_is_not_retried_and_carries_status():
    c, _ = mk_client([(404, b"nope"), (200, b"{}")])
    with pytest.raises(FeedFetchError) as e:
        c.get_bytes("https://nsearchives.nseindia.com/content/fo/x.zip")
    assert e.value.status == 404 and c.request_count == 1


def test_html_bot_wall_is_not_json():
    c, _ = mk_client([(200, b"<HTML><TITLE>Access Denied</TITLE>")])
    with pytest.raises(FeedFetchError) as e:
        c.get_json("https://www.nseindia.com/api/x")
    assert "non-JSON" in str(e.value)


def test_throttle_is_at_most_one_request_per_second():
    c, clk = mk_client([(200, b"{}")] * 4)
    for _ in range(4):
        c.get_json("https://www.nseindia.com/api/x")
    assert c.request_count == 4
    assert clk.t >= 3.0                                   # warm-up + 4 requests spaced >= 1.0 s


def test_cache_avoids_second_request(tmp_path):
    clk = Clock()
    c = NseClient(cache_dir=tmp_path, session=FakeSession([(200, b'{"a": 1}')]), sleep=clk.sleep, clock=clk.now)
    assert c.get_json("https://www.nseindia.com/api/x", {"p": 1}, cache=True) == {"a": 1}
    assert c.get_json("https://www.nseindia.com/api/x", {"p": 1}, cache=True) == {"a": 1}
    assert c.request_count == 1


# ============================================================================= feedlib / fail-closed
def test_parse_date_formats():
    D = dt.date
    assert feedlib.parse_date("23-OCT-2026") == D(2026, 10, 23)
    assert feedlib.parse_date("26-Oct-2026 13:49:33") == D(2026, 10, 26)
    assert feedlib.parse_date("2026-10-26") == D(2026, 10, 26)
    assert feedlib.parse_date("2026-10-26T08:00:00Z") == D(2026, 10, 26)
    assert feedlib.parse_date("12-10-2026") == D(2026, 10, 12)
    assert feedlib.parse_date("-") is None and feedlib.parse_date("garbage") is None and feedlib.parse_date(None) is None
    assert feedlib.to_int("10,45,000") == 1045000 and feedlib.to_float("-") is None and feedlib.to_float("1,367.80") == 1367.8


def test_empty_rows_is_failed_and_writes_no_data_file(tmp_path):
    m = feedlib.finish_feed("deals", out_dir=tmp_path, rows=[], asof="2026-10-23", status=feedlib.OK)
    assert m["status"] == feedlib.FAILED and "zero rows" in m["reason"]
    assert not (tmp_path / "deals.jsonl").exists()
    assert json.loads((tmp_path / "deals.meta.json").read_text())["status"] == "FAILED"


def test_failed_run_keeps_previous_good_data(tmp_path):
    ok = feedlib.finish_feed("deals", out_dir=tmp_path, rows=[{"a": 1}], asof="2026-10-23", status=feedlib.OK)
    assert ok["status"] == "OK" and (tmp_path / "deals.jsonl").read_text().strip() == '{"a":1}'
    bad = feedlib.finish_feed("deals", out_dir=tmp_path, rows=[], status=feedlib.FAILED, reason="HTTP 503")
    assert bad["status"] == "FAILED" and bad["previous_data_retained"] is True and bad["previous_asof"] == "2026-10-23"
    assert (tmp_path / "deals.jsonl").read_text().strip() == '{"a":1}'          # untouched
    reg = feed_registry.load(tmp_path)["feeds"]["deals"]
    assert reg["status"] == "FAILED" and reg["asof"] == "2026-10-23" and reg["last_success"]


def test_no_asof_is_failed(tmp_path):
    m = feedlib.finish_feed("deals", out_dir=tmp_path, rows=[{"a": 1}], asof=None, status=feedlib.OK)
    assert m["status"] == feedlib.FAILED and not (tmp_path / "deals.jsonl").exists()


def test_meta_block_has_required_fields(tmp_path):
    m = feedlib.finish_feed("deals", out_dir=tmp_path, rows=[{"a": 1}], asof="2026-10-23", source_urls=["http://u"],
                            since="2026-01-01", until="2026-10-26")
    for k in ("asof", "fetched_at", "source_urls", "row_count", "status"):
        assert k in m
    assert m["row_count"] == 1 and m["source_urls"] == ["http://u"]


def test_dry_run_writes_nothing(tmp_path):
    m = feedlib.finish_feed("deals", out_dir=tmp_path, rows=[{"a": 1}], asof="2026-10-23", dry_run=True)
    assert m["dry_run"] and not list(tmp_path.iterdir())


# ============================================================================= deals
@pytest.fixture(scope="module")
def clf():
    return deals.ClientClassifier.load()


def test_bulk_csv_parse_indian_numbers_and_remarks():
    rows = deals.parse_deals_csv(fx_text("deals_bulk_sample.csv"), "BULK")
    assert len(rows) == 3
    r = rows[0]
    assert r["date"] == "2026-10-23" and r["symbol"] == "BONFIG" and r["side"] == "BUY"
    assert r["quantity"] == 1045000 and r["price"] == 581.35 and r["exchange"] == "NSE" and r["kind"] == "BULK"
    assert r["remarks"] is None and r["value_cr"] == round(1045000 * 581.35 / 1e7, 4)


def test_block_csv_missing_remarks_cell_and_thousands_price():
    rows = deals.parse_deals_csv(fx_text("deals_block_sample.csv"), "BLOCK")
    assert len(rows) == 6 and rows[-2]["quantity"] == 14572000 and rows[-2]["price"] == 142.73


def test_unexpected_csv_header_fails_closed():
    with pytest.raises(FeedFetchError):
        deals.parse_deals_csv('"Foo","Bar"\n"1","2"\n', "BULK")


@pytest.mark.parametrize("name,expected", [
    ("360 ONE MUTUAL FUND", "MF"),
    ("HDFC MUTUAL FUND - HDFC FLEXI CAP FUND", "MF"),
    ("ICICI PRUDENTIAL ASSET MANAGEMENT COMPANY LIMITED", "MF"),
    ("AXIS MAX LIFE INSURANCE LIMITED", "INSURANCE"),
    ("Life Insurance Corporation of India", "INSURANCE"),
    ("CITIGROUP GLOBAL MARKETS SINGAPORE PTE LIMITED", "FPI"),
    ("SMALLCAP WORLD FUND INC", "FPI"),
    ("NOVA GLOBAL OPPORTUNITIES FUND PCC - TOUCHSTONE", "FPI"),
    ("KOTAK MAHINDRA BANK LIMITED", "BANK"),
    ("HJS SECURITIES PRIVATE LIMITED", "BROKER_PROP"),
    ("ARIHANT CAPITAL MARKETS LIMITED", "BROKER_PROP"),
    ("IRAGE BROKING SERVICES LLP", "BROKER_PROP"),
    ("CATAMARAN VENTURES LLP", "CORPORATE"),
    ("NIHAR NANDAN NILEKANI", "INDIVIDUAL"),
    ("RATHOD MANOJ CHHAGANLAL HUF", "INDIVIDUAL"),
    ("PABRAI WAGONS ETF", "UNKNOWN"),
    ("", "UNKNOWN"),
])
def test_client_classification(clf, name, expected):
    assert clf.classify(name) == expected


def test_client_map_is_valid_and_overrides_win():
    spec = json.loads((Path(deals.CLIENT_MAP_PATH)).read_text(encoding="utf-8"))
    assert set(spec["classes"]) == {"MF", "INSURANCE", "FPI", "BANK", "BROKER_PROP", "CORPORATE", "INDIVIDUAL", "UNKNOWN"}
    c = deals.ClientClassifier({**spec, "overrides": {"nihar  nandan nilekani": "FPI"}})
    assert c.classify("NIHAR NANDAN NILEKANI") == "FPI"            # override matches the normalised name
    with pytest.raises(ValueError):
        deals.ClientClassifier({"classes": ["MF"], "rules": [{"regex": "x", "class": "NOPE"}]})


def test_round_trip_flag_and_enrich(clf):
    rows = deals.enrich(deals.parse_deals_csv(fx_text("deals_bulk_sample.csv"), "BULK"), clf)
    hjs = [r for r in rows if r["symbol"] == "COMFINTE"]
    assert len(hjs) == 2 and all(r["round_trip"] for r in hjs) and all(r["client_class"] == "BROKER_PROP" for r in hjs)
    bon = [r for r in rows if r["symbol"] == "BONFIG"][0]
    assert bon["round_trip"] is False and bon["client_class"] == "CORPORATE"


def test_deals_dedupe():
    rows = deals.parse_deals_csv(fx_text("deals_bulk_sample.csv"), "BULK")
    assert len(deals.dedupe(rows + rows)) == len(rows)


class FakeDealsClient:
    def __init__(self, fail_kind=None, snapshot=None, bulk=None, block=None):
        self.fail_kind, self.urls_used = fail_kind, []
        self.snapshot = snapshot
        self.bulk, self.block = bulk or fx_text("deals_bulk_sample.csv"), block or fx_text("deals_block_sample.csv")

    def get_bytes(self, url, params=None, **kw):
        self.urls_used.append(url)
        if params["optionType"] == self.fail_kind:
            raise FeedFetchError("HTTP 503", url=url, status=503)
        return (self.bulk if params["optionType"] == "bulk_deals" else self.block).encode()

    def get_json(self, url, params=None, **kw):
        if self.snapshot is None:
            raise FeedFetchError("snapshot down", url=url)
        return self.snapshot


def test_deals_run_ok_with_crosscheck(tmp_path, clf):
    snap = {"as_on_date": "23-Oct-2026", "BULK_DEALS_DATA": [{}], "BLOCK_DEALS_DATA": []}
    m = deals.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), client=FakeDealsClient(snapshot=snap), clf=clf, out_dir=tmp_path)
    assert m["status"] == "OK" and m["asof"] == "2026-10-23" and m["row_count"] == 9
    assert m["crosscheck"]["csv_bulk_rows_same_day"] == 1
    rows = feedlib.read_jsonl(tmp_path / "deals.jsonl")
    assert {r["client_class"] for r in rows} >= {"MF", "INSURANCE", "FPI", "BANK", "BROKER_PROP", "CORPORATE", "INDIVIDUAL"}


def test_deals_crosscheck_mismatch_is_partial(tmp_path, clf):
    snap = {"as_on_date": "23-Oct-2026", "BULK_DEALS_DATA": [{}, {}, {}], "BLOCK_DEALS_DATA": []}
    m = deals.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), client=FakeDealsClient(snapshot=snap), clf=clf, out_dir=tmp_path)
    assert m["status"] == "PARTIAL" and "mismatch" in m["reason"]


def test_deals_one_kind_down_is_partial_and_all_down_is_failed(tmp_path, clf):
    m = deals.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), client=FakeDealsClient(fail_kind="block_deals"), clf=clf, out_dir=tmp_path)
    assert m["status"] == "PARTIAL" and "BLOCK" in m["reason"]
    d2 = tmp_path / "b"
    c = FakeDealsClient()
    c.get_bytes = lambda url, params=None, **kw: (_ for _ in ()).throw(FeedFetchError("HTTP 503", url=url, status=503))
    m2 = deals.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), client=c, clf=clf, out_dir=d2)
    assert m2["status"] == "FAILED" and not (d2 / "deals.jsonl").exists()


def test_deals_html_instead_of_csv_fails_closed(tmp_path, clf):
    c = FakeDealsClient(bulk="<HTML>Access Denied</HTML>", block="<HTML>Access Denied</HTML>")
    m = deals.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), client=c, clf=clf, out_dir=tmp_path)
    assert m["status"] == "FAILED" and not (tmp_path / "deals.jsonl").exists()


# ============================================================================= announcements
def test_parse_announcements_fixture():
    rows = announcements.parse_announcements(fx_json("announcements_sample.json"))
    assert len(rows) == 4
    r0 = rows[0]
    assert r0["kind"] == "ANNOUNCEMENT" and r0["symbol"] and r0["date"] and r0["ts"] and r0["seq_id"]
    assert "ORDER" in announcements.tag_text("Receipt of order worth Rs 100 crore from XYZ")
    assert "RESULTS" in announcements.tag_text("Outcome of Board Meeting", "financial results for the period ended")


def test_board_meeting_rows_merge_and_flag_results():
    rows = announcements.parse_board_meetings(fx_json("board_meetings_sample.json"))
    by = {(r["symbol"], r["meeting_date"]): r for r in rows}
    k = by[("KALYANKJIL", "2026-11-10")]
    assert len(rows) == 3                                   # the two KALYANKJIL purpose rows merged
    assert k["is_results"] is True and k["purpose"] == "Financial Results"
    assert k["subject"].startswith("To consider and approve the financial results")
    assert k["date"] == "2026-10-22" and k["category"] == "Board Meeting"
    fr = [r for r in rows if r["symbol"] == "ASMS"][0]
    assert fr["is_results"] is False and "FUNDRAISE" in fr["tags"]


def test_upcoming_results_ordering_and_merge_retention():
    rows = announcements.parse_board_meetings(fx_json("board_meetings_sample.json"))
    nxt = announcements.upcoming_results(rows, dt.date(2026, 10, 26), 5)
    assert [r["meeting_date"] for r in nxt] == sorted(r["meeting_date"] for r in nxt) and all(r["is_results"] for r in nxt)
    old = {"kind": "BOARD_MEETING", "symbol": "OLD", "meeting_date": "2024-01-01", "date": "2024-01-01", "ts": None}
    old_ann = {"kind": "ANNOUNCEMENT", "symbol": "OLD", "date": "2026-01-01", "ts": "x", "seq_id": "1", "subject": "s"}
    merged = announcements.merge_rows([old, old_ann], rows, dt.date(2026, 10, 26))
    assert all(r["symbol"] != "OLD" for r in merged)       # beyond retention (announcements 90d, meetings 400d)


class FakeAnnClient:
    urls_used = []

    def __init__(self, ann, bm, fail=False):
        self.ann, self.bm, self.fail = ann, bm, fail

    def get_json(self, url, params=None, **kw):
        if self.fail:
            raise FeedFetchError("HTTP 503", url=url, status=503)
        return self.ann if "announcements" in url else self.bm


def test_announcements_run_ok_and_fail_closed(tmp_path):
    c = FakeAnnClient(fx_json("announcements_sample.json"), fx_json("board_meetings_sample.json"))
    today = feedlib.today_ist()
    m = announcements.run(today - dt.timedelta(days=1), today, client=c, out_dir=tmp_path)
    assert m["status"] in ("OK", "PARTIAL") and m["row_count"] > 0 and m["asof"]
    d2 = tmp_path / "x"
    m2 = announcements.run(today - dt.timedelta(days=1), today, client=FakeAnnClient([], [], fail=True), out_dir=d2)
    assert m2["status"] == "FAILED" and not (d2 / "announcements.jsonl").exists()
    d3 = tmp_path / "y"
    m3 = announcements.run(today - dt.timedelta(days=1), today, client=FakeAnnClient([], []), out_dir=d3)
    assert m3["status"] == "FAILED"                          # an empty announcements answer is a failure, not an empty success


# ============================================================================= insider
FILING = {"symbol": "GRANULES", "companyName": "GRANULES INDIA LIMITED", "broadcastDateTime": "23-Oct-2026 21:18:34",
          "regulation": "Regulation 7 (2)", "appId": "4058", "typeOfSubmission": "Original", "xmlFileName": "u"}


def test_xbrl_parse_sample_filing():
    rows = insider.parse_xbrl((FX / "pit_sample.xml").read_bytes(), filing=FILING)
    assert len(rows) == 8
    r = rows[0]
    assert r["symbol"] == "GRANULES" and r["person_category"] == "Promoter Group" and r["is_promoter"] is True
    assert r["acq_disp"] == "ACQ" and r["quantity"] == 24880342.0 and r["value"] == 3638750018.0
    assert r["mode"] == "Preferential Offer" and r["security_type"] == "Warrant"
    assert r["trade_from"] == "2026-02-23" and r["filed_date"] == "2026-10-23" and r["source"] == "xbrl"
    assert r["holding_after_pct"] == 0.0912


def test_xbrl_garbage_fails_closed():
    with pytest.raises(FeedFetchError):
        insider.parse_xbrl(b"<html>not xbrl", filing=FILING)


def test_legacy_row_parse_and_acq_disp():
    legacy = {"acqMode": "Market Purchase", "acqName": "RIDDHIMA DOSHI", "acqfromDt": "15-Dec-2025", "acqtoDt": "15-Dec-2025",
              "afterAcqSharesNo": "78092", "afterAcqSharesPer": "0.87", "anex": "7(2)", "befAcqSharesNo": "77342",
              "befAcqSharesPer": "0.86", "company": "Madhav Marbles and Granites Limited", "date": "31-Jan-2026 22:47",
              "exchange": "NSE", "intimDt": "15-Dec-2025", "personCategory": "Director", "secAcq": "750",
              "secType": "Equity Shares", "secVal": "30000", "symbol": "MADHAV", "tdpTransactionType": "Buy",
              "xbrl": "https://nsearchives.nseindia.com/corporate/xbrl/IT_x.xml"}
    r = insider.parse_legacy([legacy])[0]
    assert (r["symbol"], r["acq_disp"], r["quantity"], r["value"], r["mode"]) == ("MADHAV", "ACQ", 750.0, 30000.0, "Market Purchase")
    assert r["filed_date"] == "2026-01-31" and r["is_promoter"] is False and r["source"] == "legacy"
    assert [insider.acq_disp_of(x) for x in ("Sell", "Pledge", "Revoke", "Invoke", "??", None)] == ["DISP", "PLEDGE", "REVOKE", "INVOKE", "OTHER", "OTHER"]


def test_revision_supersedes_previous_filing():
    filings = [{"appId": "1", "typeOfSubmission": "Original"}, {"appId": "2", "typeOfSubmission": "Revision", "prevAppId": "1"}]
    kept = insider.apply_revisions(filings, {"1": [{"x": 1}], "2": [{"x": 2}]})
    assert list(kept) == ["2"]


class FakeInsiderClient:
    urls_used = []

    def __init__(self, filings, xml, fail_xml=False):
        self.filings, self.xml, self.fail_xml = filings, xml, fail_xml

    def get_json(self, url, params=None, **kw):
        return {"data": self.filings}

    def get_bytes(self, url, params=None, **kw):
        if self.fail_xml:
            raise FeedFetchError("HTTP 503", url=url, status=503)
        return self.xml


def test_insider_run_xbrl_path_and_partial_on_xml_failure(tmp_path):
    xml = (FX / "pit_sample.xml").read_bytes()
    m = insider.run(dt.date(2026, 10, 20), dt.date(2026, 10, 26), client=FakeInsiderClient([FILING], xml), out_dir=tmp_path, progress=False)
    assert m["status"] == "OK" and m["row_count"] == 8 and m["asof"] == "2026-10-23" and m["promoter_rows"] == 8
    d2 = tmp_path / "f"
    m2 = insider.run(dt.date(2026, 10, 20), dt.date(2026, 10, 26), client=FakeInsiderClient([FILING], xml, fail_xml=True), out_dir=d2, progress=False)
    assert m2["status"] == "FAILED" and not (d2 / "insider.jsonl").exists()      # nothing parsed, nothing written


# ============================================================================= fo_oi
def test_fo_parse_aggregates_all_expiries_and_basis():
    rows = fo_oi.parse_fo_csv(fx_text("fo_sample.csv"))
    syms = {r["symbol"] for r in rows}
    assert syms == {"RELIANCE", "TCS"}                      # options (STO) and index futures (IDF) excluded
    r = [x for x in rows if x["symbol"] == "RELIANCE"][0]
    assert r["date"] == "2026-10-23" and r["lot_size"] == 500
    assert r["fut_oi"] == 58451000 + 95762000 + 8895500
    assert r["near_expiry"] == "2026-10-27" and r["dte_near"] == 4
    assert r["fut_close"] == 1187.0 and r["spot_close"] == 1190.0 and r["basis"] == -3.0
    assert r["basis_pct"] == round(-3.0 / 1190.0 * 100, 4)
    assert r["oi_chg_reported"] == -32494000 + 28518500 + 443000
    assert set(r["oi_by_expiry"]) == {"2026-10-27", "2026-11-23", "2026-12-29"}


def test_fo_oi_change_between_sessions():
    a = {"date": "2026-10-22", "symbol": "X", "fut_oi": 100}
    b = {"date": "2026-10-23", "symbol": "X", "fut_oi": 120}
    c = {"date": "2026-10-23", "symbol": "NEW", "fut_oi": 5}
    flat = fo_oi.add_oi_change({"2026-10-22": [a], "2026-10-23": [b, c]})
    by = {(r["date"], r["symbol"]): r for r in flat}
    assert by[("2026-10-22", "X")]["oi_chg"] is None
    assert by[("2026-10-23", "X")]["oi_chg"] == 20 and by[("2026-10-23", "X")]["oi_chg_pct"] == 20.0
    assert by[("2026-10-23", "NEW")]["oi_chg"] is None


def _zip_for(day: dt.date) -> bytes:
    text = fx_text("fo_sample.csv").replace("2026-10-23", day.isoformat())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"BhavCopy_NSE_FO_0_0_0_{day.strftime('%Y%m%d')}_F_0000.csv", text)
    return buf.getvalue()


class FakeFoClient:
    def __init__(self, available):
        self.available, self.urls_used, self.n = available, [], 0

    def get_bytes(self, url, params=None, **kw):
        self.n += 1
        self.urls_used.append(url)
        m = re.search(r"_(\d{8})_F_", url)
        day = dt.datetime.strptime(m[1], "%Y%m%d").date()
        if day not in self.available:
            raise FeedFetchError("HTTP 404", url=url, status=404)
        return _zip_for(day)


def test_fo_run_skips_holidays_computes_oi_chg_and_caches(tmp_path):
    avail = {dt.date(2026, 10, 23), dt.date(2026, 10, 22), dt.date(2026, 10, 21)}      # 26 = unpublished, 24/25 weekend
    c = FakeFoClient(avail)
    m = fo_oi.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), sessions=2, client=c, out_dir=tmp_path)
    assert m["asof"] == "2026-10-23" and m["sessions"] == 2 and "2026-10-26" in m["weekdays_without_file"]
    rows = feedlib.read_jsonl(tmp_path / "fo_oi.jsonl")
    assert {r["date"] for r in rows} == {"2026-10-22", "2026-10-23"}
    assert all(r["oi_chg"] == 0 for r in rows)                   # same OI each fake day, and the oldest kept row has a lead day
    n_first = c.n
    fo_oi.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), sessions=2, client=c, out_dir=tmp_path)
    assert c.n - n_first <= 1                                    # only the unpublished 26th is retried; the rest is cached


def test_fo_run_no_sessions_fails_closed(tmp_path):
    m = fo_oi.run(dt.date(2026, 1, 1), dt.date(2026, 10, 26), sessions=2, client=FakeFoClient(set()), out_dir=tmp_path)
    assert m["status"] == "FAILED" and not (tmp_path / "fo_oi.jsonl").exists()


def test_fo_bad_zip_is_error_not_empty_success(tmp_path):
    class Bad(FakeFoClient):
        def get_bytes(self, url, params=None, **kw):
            return b"not a zip"
    m = fo_oi.run(dt.date(2026, 10, 20), dt.date(2026, 10, 23), sessions=1, client=Bad(set()), out_dir=tmp_path)
    assert m["status"] == "FAILED"


# ============================================================================= ipo_identity
def test_ipo_csv_line_matches_live_file_format():
    live = Path(__file__).resolve().parents[2] / "design" / "data" / "ipo_in_year_2026-09-23.csv"
    if not live.exists():
        pytest.skip("live identity file not present")
    parsed = ipo_identity.split_live(live.read_text(encoding="utf-8-sig"))
    checked = 0
    for x in fx_json("ipo_year_sample.json"):
        s = x["SYMBOL"].strip()
        if s in parsed:
            import csv as _csv
            new = next(_csv.reader([ipo_identity.to_csv_line(x)]))
            assert new[:7] == parsed[s][1][:7], s
            checked += 1
    assert checked >= 3


def test_ipo_csv_line_exact_cells():
    x = {"COMPANYNAME": "R.K. Fashion Accessories Limited", "SYMBOL": "RKFAL", "LISTED_ON": "12-10-2026", "ISSUE_PRICE": "82",
         "LISTED_DAY_CLOSE": 76, "LISTED_DAY_GAIN": -6, "LISTED_DAY_GAIN_PER": -7.32, "LTP": 72.2, "GAIN_LOSS": "-9.8",
         "GAIN_LOSS_PER": -11.95}
    assert ipo_identity.to_csv_line(x) == 'R.K. Fashion Accessories Limited,RKFAL,12-10-2026,"82.00","76.00","-6.00", -7.32%,"72.20","-9.80", -11.95%'
    x2 = dict(x, LISTED_DAY_CLOSE=0, LTP=1675)
    assert '"-"' in ipo_identity.to_csv_line(x2) and '"1,675.00"' in ipo_identity.to_csv_line(x2)


def _big_year_list(n=120):
    base = fx_json("ipo_year_sample.json")
    out = []
    for i in range(n):
        r = dict(base[i % len(base)])
        r["SYMBOL"] = f"SYM{i}"
        r["COMPANYNAME"] = f"Company {i} Limited"
        out.append(r)
    return out


def test_ipo_year_list_validation_fails_closed():
    with pytest.raises(FeedFetchError):
        ipo_identity.parse_year_list({"error": "Invalid function: getIPOTracker"})
    with pytest.raises(FeedFetchError):
        ipo_identity.parse_year_list({"data": []})
    with pytest.raises(FeedFetchError):
        ipo_identity.parse_year_list({"data": fx_json("ipo_year_sample.json")})        # 12 rows < MIN_ROWS
    assert len(ipo_identity.parse_year_list({"data": _big_year_list()})) == 120


class FakeIpoClient:
    def __init__(self, payload):
        self.payload, self.urls_used = payload, []

    def get_json(self, url, params=None, **kw):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


def test_ipo_run_writes_candidate_not_live_file(tmp_path):
    live = tmp_path / "live.csv"
    live_text = ipo_identity.HDR + "\n" + ipo_identity.to_csv_line(_big_year_list()[0]) + "\nOld Co Limited,OLDCO,01-01-2026,\"10.00\",\"11.00\",\"1.00\", 10.00%,\"12.00\",\"2.00\", 20.00%"
    live.write_text(live_text, encoding="utf-8")
    m = ipo_identity.run(client=FakeIpoClient({"data": _big_year_list()}), out_dir=tmp_path / "o", live_path=live)
    assert m["status"] == "OK" and m["nse_rows"] == 120 and m["retained_old_only"] == ["OLDCO"]
    cand = (tmp_path / "o" / "ipo_in_year_candidate.csv").read_text(encoding="utf-8").split("\n")
    assert cand[0] == ipo_identity.HDR and len(cand) == 1 + 120 + 1
    assert live.read_text(encoding="utf-8") == live_text                 # live file untouched


def test_ipo_run_failure_writes_no_candidate(tmp_path):
    m = ipo_identity.run(client=FakeIpoClient(FeedFetchError("HTTP 503")), out_dir=tmp_path)
    assert m["status"] == "FAILED" and not (tmp_path / "ipo_in_year_candidate.csv").exists()
    m2 = ipo_identity.run(client=FakeIpoClient({"data": fx_json("ipo_year_sample.json")}), out_dir=tmp_path)
    assert m2["status"] == "FAILED"                                      # too-short list refused


# ============================================================================= earnings_restore
def _escaped_page_text():
    recs = fx_json("ep_records.json")
    body = ",".join(json.dumps(r, separators=(",", ":")) for r in recs)
    # the page stores the payload inside JS string literals: every quote is escaped
    return 'self.__next_f.push([1,' + json.dumps(body) + '])'


OLD_REGEX = re.compile(r'\{[^{}]{0,3000}?"eps_yoy"[^{}]{0,3000}?\}')


def test_old_extractor_cannot_read_current_page_records():
    """Documents cause #2 of the stale feed: nested dropTime defeats ingest_ep_earnings.RECORD_RX."""
    text = _escaped_page_text().replace('\\"', '"')
    published_hits = [m for m in OLD_REGEX.findall(text) if '"isUpcoming":false' in m]
    assert published_hits == []
    assert len(earnings_restore.extract_records(_escaped_page_text())) == 3


def test_extract_records_nested_objects_and_unicode_escape():
    recs = earnings_restore.extract_records(_escaped_page_text())
    aug = [r for r in recs if r["symbol"] == "AUGMONT"][0]
    assert aug["dropTime"] == {"minutes": 1184, "session": "After", "isEstimate": False}
    assert aug["nse_l2_name"] == "Metals & Mining"


def test_build_rows_window_dedupe_slim_and_sort():
    text = _escaped_page_text()
    rows, stats = earnings_restore.build_rows([text, text], dt.date(2026, 9, 21), dt.date(2026, 10, 26))
    assert [r["symbol"] for r in rows] == ["AUGMONT", "LUMINO"]         # sorted by (filing_day, symbol); upcoming dropped
    assert stats["upcoming_in_snapshot"] == 1 and stats["published_in_window"] == 2
    lum = rows[1]
    assert lum["quality"] == "Ok" and lum["timing"] == "After" and lum["filing_day"] == "2026-09-21"
    assert lum["eps_yoy"] == 33 and lum["revenue_yoy"] == 19 and lum["pat_yoy"] == 34
    assert lum["ed_low_broken"] is True and lum["target_raises_7d"] == 0 and lum["isUpcoming"] is False   # False / 0 are facts
    assert "verdict" not in lum and "eps_estimate" not in lum and "index_membership" not in lum          # empties omitted
    rows_up, _ = earnings_restore.build_rows([text], dt.date(2026, 9, 21), dt.date(2026, 10, 31), include_upcoming=True)
    assert [r["symbol"] for r in rows_up] == ["AUGMONT", "LUMINO", "LINCOLN"]


def test_dedupe_keeps_max_event_ts():
    a = {"symbol": "X", "quarter_label": "Q12027", "filing_day": "2026-10-01", "event_ts": 1}
    b = {"symbol": "X", "quarter_label": "Q12027", "filing_day": "2026-10-01", "event_ts": 5}
    assert earnings_restore.dedupe_rows([a, b]) == [b]


def test_earnings_blocked_without_snapshot_writes_no_data_and_gives_owner_steps(tmp_path):
    m = earnings_restore.run(dt.date(2026, 9, 21), dt.date(2026, 10, 26), snap_dir=tmp_path / "none", out_dir=tmp_path)
    assert m["status"] == "BLOCKED" and m["row_count"] == 0 and len(m["owner_steps"]) == 4
    assert not (tmp_path / "ep_earnings_new.jsonl").exists()
    reg = feed_registry.load(tmp_path)["feeds"]["earnings"]
    assert reg["status"] == "BLOCKED"


def test_earnings_ok_from_snapshot_and_original_untouched(tmp_path):
    snap_dir = tmp_path / "_snapshots"
    snap_dir.mkdir()
    (snap_dir / "ep_page_test.txt").write_text(_escaped_page_text(), encoding="utf-8")
    m = earnings_restore.run(dt.date(2026, 9, 21), dt.date(2026, 10, 26), snap_dir=snap_dir, out_dir=tmp_path)
    assert m["status"] == "OK" and m["row_count"] == 2 and m["asof"] == "2026-09-21"
    assert m["snapshots"][0]["sha256"] and m["published_in_window"] == 2
    lines = (tmp_path / "ep_earnings_new.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[0])["symbol"] == "AUGMONT"


def test_earnings_snapshot_with_nothing_in_window_is_failed(tmp_path):
    snap_dir = tmp_path / "_snapshots"
    snap_dir.mkdir()
    (snap_dir / "ep_page_test.txt").write_text(_escaped_page_text(), encoding="utf-8")
    m = earnings_restore.run(dt.date(2026, 10, 1), dt.date(2026, 10, 26), snap_dir=snap_dir, out_dir=tmp_path)
    assert m["status"] == "FAILED" and not (tmp_path / "ep_earnings_new.jsonl").exists()


def test_earnings_record_keys_are_superset_of_existing_file_keys():
    """Compatibility: every key of an existing published ep_earnings.jsonl row that the page still carries is kept."""
    old = Path(__file__).resolve().parents[2] / "design" / "data" / "ep_earnings.jsonl"
    if not old.exists():
        pytest.skip("existing ep_earnings.jsonl not present")
    old_keys = set()
    for line in old.read_text(encoding="utf-8").splitlines()[:300]:
        old_keys |= set(json.loads(line))
    rows, _ = earnings_restore.build_rows([_escaped_page_text()], dt.date(2026, 9, 21), dt.date(2026, 10, 26))
    new_keys = set().union(*[set(r) for r in rows])
    core = {"symbol", "company_name", "quality", "filing_day", "event_ts", "timing", "quarter_label", "period_end",
            "revenue_yoy", "revenue_qoq", "eps_yoy", "eps_qoq", "post_earnings_pct", "cap_type", "isUpcoming", "revenue",
            "net_income", "eps"}
    assert core <= old_keys and core <= new_keys


# ============================================================================= registry / check_feeds
def _reg(tmp_path, **entries):
    reg = {"feeds": entries, "generated_at": "x"}
    feedlib.write_json_atomic(tmp_path / "feed_registry.json", reg)
    return reg


def _entry(asof, status="OK", mx=4, reason=None):
    return {"status": status, "asof": asof, "max_lag_days": mx, "row_count": 10, "last_success": "t", "reason": reason}


def test_evaluate_fresh_stale_failed_blocked_missing():
    today = dt.date(2026, 10, 26)
    reg = {"feeds": {
        "deals": _entry("2026-10-23"),                                  # 3 days <= 4: fresh
        "fo_oi": _entry("2026-10-20"),                                  # 6 days > 4: stale
        "insider": _entry("2026-10-24", status="FAILED", reason="HTTP 503"),
        "earnings": _entry(None, status="BLOCKED", reason="manual export"),
        "announcements": _entry("2026-10-26", status="PARTIAL"),
    }}
    probs = {p["feed"]: p for p in feed_registry.evaluate(reg, today)}
    assert "deals" not in probs and "announcements" not in probs
    assert probs["fo_oi"]["problem"] == "STALE" and "6 days" in probs["fo_oi"]["detail"]
    assert probs["insider"]["problem"] == "FAILED" and probs["earnings"]["problem"] == "BLOCKED"
    assert probs["ipo_identity"]["problem"] == "MISSING"                # registered feed with no entry


def test_check_feeds_exit_codes_and_names_stale(tmp_path, capsys):
    assert check_feeds.main(["--registry-dir", str(tmp_path / "nope")]) == 2
    fresh = {n: _entry("2026-10-26") for n in feed_registry.FEED_SPECS}
    _reg(tmp_path, **fresh)
    assert check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26"]) == 0
    stale = dict(fresh, fo_oi=_entry("2026-10-01"), deals=_entry("2026-10-26", status="FAILED", reason="boom"))
    _reg(tmp_path, **stale)
    rc = check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26"])
    out = capsys.readouterr().out
    assert rc == 1 and "NOT FRESH: " in out and "fo_oi" in out and "deals" in out
    rc2 = check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26", "--feeds", "insider"])
    assert rc2 == 0                                                      # only the named feed is judged


def test_registry_rebuild_from_meta_files(tmp_path):
    feedlib.finish_feed("deals", out_dir=tmp_path, rows=[{"a": 1}], asof="2026-10-23")
    (tmp_path / "feed_registry.json").unlink()
    reg = feed_registry.rebuild(tmp_path)
    assert reg["feeds"]["deals"]["status"] == "OK" and reg["feeds"]["deals"]["asof"] == "2026-10-23"
    assert reg["feeds"]["fo_oi"]["status"] == "NEVER_RUN"
    assert {p["feed"] for p in feed_registry.evaluate(reg, dt.date(2026, 10, 24))} >= {"fo_oi", "earnings"}


def test_insider_merge_is_incremental_and_revision_aware(tmp_path):
    xml = (FX / "pit_sample.xml").read_bytes()
    m1 = insider.run(dt.date(2026, 10, 20), dt.date(2026, 10, 26), client=FakeInsiderClient([FILING], xml), out_dir=tmp_path, progress=False)
    assert m1["row_count"] == 8
    other = dict(FILING, symbol="OTHER", appId="9", broadcastDateTime="22-Oct-2026 10:00:00")
    other_xml = xml.replace(b"GRANULES", b"OTHER")
    m2 = insider.run(dt.date(2026, 10, 22), dt.date(2026, 10, 22), client=FakeInsiderClient([other], other_xml), out_dir=tmp_path, progress=False)
    assert m2["row_count"] == 16                                          # the earlier GRANULES rows stayed
    rev = dict(FILING, appId="10", typeOfSubmission="Revision", prevAppId="4058")
    m3 = insider.run(dt.date(2026, 10, 23), dt.date(2026, 10, 23), client=FakeInsiderClient([rev], xml), out_dir=tmp_path, progress=False)
    rows = feedlib.read_jsonl(tmp_path / "insider.jsonl")
    assert {r["app_id"] for r in rows if r["symbol"] == "GRANULES"} == {"10"}   # original 4058 superseded, revision kept
    assert m3["row_count"] == 16


# ============================================================================= results_nse (follow-up)
from tools.feeds import promote_ipo_identity, results_nse  # noqa: E402

HOL = {"2026": {"2026-10-20", "2026-10-02"}}


@pytest.mark.parametrize("ts,expected", [
    ("2026-10-23T08:59:59", "Pre"), ("2026-10-23T09:15:00", "During"), ("2026-10-23T15:30:00", "During"),
    ("2026-10-23T15:30:01", "After"), ("2026-10-23T21:40:00", "After"),
    ("2026-10-24T12:00:00", "Holiday"), ("2026-10-25T12:00:00", "Holiday"), ("2026-10-20T11:00:00", "Holiday"),
])
def test_timing_rule(ts, expected):
    assert results_nse.timing_of(ts, {k: set(v) for k, v in HOL.items()}) == expected


def test_period_end_and_quarter_label():
    D = dt.date
    cases = {"financial results for the period ended September 30, 2026.": (D(2026, 9, 30), "Q22027"),
             "Quarter and Half Year ended September 30, 2026, pursuant": (D(2026, 9, 30), "Q22027"),
             "for the quarter ended June 30, 2026": (D(2026, 6, 30), "Q12027"),
             "results for the quarter ended on 30th September 2026": (D(2026, 9, 30), "Q22027"),
             "quarter ended 30.09.2026": (D(2026, 9, 30), "Q22027"),
             "year ended March 31, 2026": (D(2026, 3, 31), "Q42026"),
             "period ended December 31, 2026": (D(2026, 12, 31), "Q32027"),
             "period ended August 31, 2026": (D(2026, 8, 31), None), "no date here": (None, None)}
    for s, (pe, ql) in cases.items():
        got = results_nse.parse_period_end(s)
        assert got == pe and results_nse.quarter_label(got) == ql, s


def _ann(symbol, ts, subject, category="Outcome of Board Meeting", seq="1"):
    return {"kind": "ANNOUNCEMENT", "symbol": symbol, "company": symbol.title() + " Ltd", "date": ts[:10], "ts": ts,
            "category": category, "subject": subject, "attachment": f"https://x/{symbol}.pdf", "seq_id": seq}


def test_results_filing_detection():
    ok = _ann("AAA", "2026-10-23T16:45:57", "AAA has submitted to the Exchange, the financial results for the period ended September 30, 2026.")
    assert results_nse.is_results_filing(ok)
    assert not results_nse.is_results_filing(_ann("AAA", "2026-10-23T16:45:57", "financial results", category="Copy of Newspaper Publication"))
    assert not results_nse.is_results_filing(_ann("AAA", "2026-10-23T16:45:57", "AAA informs about dividend declared"))
    assert not results_nse.is_results_filing(_ann("AAA", "2026-10-23T16:45:57", "financial results", category="Clarification - Financial Results"))


def test_derive_events_shape_earliest_wins_and_timing():
    hol = {k: set(v) for k, v in HOL.items()}
    s = "has submitted the financial results for the period ended September 30, 2026."
    rows = [_ann("AAA", "2026-10-23T19:00:00", s, seq="2"), _ann("AAA", "2026-10-23T16:00:00", s, seq="1"),   # the earlier filing wins
            _ann("BBB", "2026-10-24T11:00:00", s, seq="3"), _ann("CCC", "2026-10-23T10:00:00", "results for the quarter ended June 30, 2026", seq="4")]
    ev = {e["symbol"]: e for e in results_nse.derive_events(rows, hol)}
    a = ev["AAA"]
    assert a["nse_seq_id"] == "1" and a["timing"] == "After" and a["filing_day"] == "2026-10-23" and a["quarter_label"] == "Q22027"
    assert "quality" in a and a["quality"] is None and a["source"] == "nse_announcements" and a["isUpcoming"] is False
    assert a["period_end"] == "2026-09-30" and a["exchange"] == "NSE" and a["event_ts"] == results_nse.event_ts_ms("2026-10-23T16:00:00")
    assert ev["BBB"]["timing"] == "Holiday" and ev["CCC"]["timing"] == "During" and ev["CCC"]["quarter_label"] == "Q12027"


def test_merge_keeps_ep_quality_dedupes_and_supersedes_projection():
    ep = [{"symbol": "AAA", "quarter_label": "Q22027", "filing_day": "2026-10-23", "quality": "Great", "timing": "After", "event_ts": 5},
          {"symbol": "BBB", "quarter_label": "Q22027", "filing_day": "2026-10-20", "quality": "Weak", "event_ts": 6},
          {"symbol": "DDD", "filing_day": "2026-10-21", "isUpcoming": True, "timing": "During", "event_ts": 0}]
    nse = [{"symbol": "AAA", "quarter_label": "Q22027", "filing_day": "2026-10-23", "quality": None, "source": "nse_announcements", "isUpcoming": False},
           {"symbol": "BBB", "quarter_label": "Q22027", "filing_day": "2026-10-22", "quality": None, "source": "nse_announcements", "isUpcoming": False},   # 2 days, same quarter: duplicate
           {"symbol": "CCC", "quarter_label": "Q22027", "filing_day": "2026-10-22", "quality": None, "source": "nse_announcements", "isUpcoming": False},
           {"symbol": "DDD", "quarter_label": "Q22027", "filing_day": "2026-10-22", "quality": None, "source": "nse_announcements", "isUpcoming": False}]
    merged, st = results_nse.merge(ep, nse)
    by = {r["symbol"]: r for r in merged}
    assert by["AAA"]["quality"] == "Great" and by["AAA"]["source"] == "earningspulse"
    assert by["BBB"]["quality"] == "Weak" and len([r for r in merged if r["symbol"] == "BBB"]) == 1
    assert by["CCC"]["source"] == "nse_announcements"
    assert by["DDD"]["source"] == "nse_announcements" and not by["DDD"].get("isUpcoming")       # projection replaced
    assert st == {"nse_added": 2, "nse_duplicates_skipped": 2, "projections_superseded": 1}
    assert [r["filing_day"] for r in merged] == sorted(r["filing_day"] for r in merged)


def _results_env(tmp_path, ann_rows, ep_rows):
    d = tmp_path / "feeds"
    d.mkdir(exist_ok=True)
    feedlib.write_jsonl_atomic(d / "announcements.jsonl", ann_rows)
    feedlib.write_json_atomic(d / "announcements.meta.json", {"asof": "2026-10-26"})
    base = tmp_path / "ep_earnings.jsonl"
    feedlib.write_jsonl_atomic(base, ep_rows)
    hol = tmp_path / "hol.json"
    hol.write_text(json.dumps({"2026": sorted(HOL["2026"])}), encoding="utf-8")
    return d, base, hol


def test_results_run_end_to_end_and_incremental(tmp_path):
    s = "has submitted the financial results for the period ended September 30, 2026."
    ep = [{"symbol": "AAA", "quarter_label": "Q22027", "filing_day": "2026-10-23", "quality": "Great", "timing": "After", "event_ts": 5},
          {"symbol": "OLD", "quarter_label": "Q12027", "filing_day": "2026-09-11", "quality": "Weak", "timing": "After", "event_ts": 4}]
    d, base, hol = _results_env(tmp_path, [_ann("AAA", "2026-10-23T16:00:00", s), _ann("NEW", "2026-10-26T10:00:00", s, seq="9")], ep)
    before = base.read_bytes()
    kw = dict(ann_path=d / "announcements.jsonl", ann_meta_path=d / "announcements.meta.json", ep_base=base,
              ep_new=tmp_path / "none.jsonl", holidays=hol, out_dir=d, today=dt.date(2026, 10, 26))
    m = results_nse.run(**kw)
    assert m["status"] == "OK" and m["asof"] == "2026-10-26" and m["row_count"] == 3
    assert m["quality_asof"] == "2026-10-23" and m["latest_filing_day"] == "2026-10-26" and m["nse_added"] == 1 and m["nse_duplicates_skipped"] == 1
    assert base.read_bytes() == before                                   # the original EP file is never touched
    rows = {r["symbol"]: r for r in feedlib.read_jsonl(d / "ep_earnings_merged.jsonl")}
    assert rows["AAA"]["quality"] == "Great" and rows["NEW"]["quality"] is None and rows["NEW"]["timing"] == "During"
    # announcements no longer hold NEW (90-day retention): the previous NSE-derived row must survive the next run
    feedlib.write_jsonl_atomic(d / "announcements.jsonl", [_ann("AAA", "2026-10-23T16:00:00", s)])
    m2 = results_nse.run(**kw)
    assert {r["symbol"] for r in feedlib.read_jsonl(d / "ep_earnings_merged.jsonl")} == {"AAA", "OLD", "NEW"} and m2["kept_from_previous_run"] == 1


def test_results_run_fails_closed_without_announcements(tmp_path):
    d = tmp_path / "feeds"
    m = results_nse.run(ann_path=d / "announcements.jsonl", ann_meta_path=d / "announcements.meta.json", ep_base=tmp_path / "x.jsonl",
                        ep_new=tmp_path / "y.jsonl", holidays=tmp_path / "h.json", out_dir=d)
    assert m["status"] == "FAILED" and not (d / "ep_earnings_merged.jsonl").exists()


def test_results_real_announcement_shapes_roundtrip():
    """Real captured announcement rows (fixture) go through derive_events without error."""
    rows = announcements.parse_announcements(fx_json("announcements_sample.json"))
    for e in results_nse.derive_events(rows, {}):
        assert e["symbol"] and e["filing_day"] and e["timing"] == "Unknown"


# ============================================================================= build_ep reader
def test_build_ep_news_days_reads_merged_file(tmp_path, monkeypatch):
    web_tools = Path(__file__).resolve().parents[2] / "web" / "tools"
    if not (web_tools / "build_ep.py").exists():
        pytest.skip("build_ep.py not present")
    monkeypatch.syspath_prepend(str(web_tools))
    import build_ep
    cf = tmp_path / "cf" / "data" / "extra-ep"
    cf.mkdir(parents=True)
    (cf / "events.json").write_text(json.dumps({"events": [{"symbol": "AAA", "filedDate": "2026-10-01", "kind": "results", "filedTime": "16:00"}]}), encoding="utf-8")
    (cf / "earnings_pulse_cycle.json").write_text(json.dumps([{"symbol": "AAA", "filing_day": "2026-10-02", "quality": "Great", "timing": "After"}]), encoding="utf-8")
    web = tmp_path / "sat" / "web"
    feeds = tmp_path / "sat" / "design" / "data" / "feeds"
    feeds.mkdir(parents=True)
    web.mkdir(parents=True)
    merged = [{"symbol": "AAA", "filing_day": "2026-10-02", "quality": "Weak", "timing": "After"},          # chartforge keeps precedence
              {"symbol": "NEW", "filing_day": "2026-10-26", "quality": None, "timing": "During", "source": "nse_announcements"},
              {"symbol": "EXC", "filing_day": "2026-10-23", "quality": "Excellent", "timing": "After"},
              {"symbol": "UPC", "filing_day": "2026-10-29", "isUpcoming": True}]
    feedlib.write_jsonl_atomic(feeds / "ep_earnings_merged.jsonl", merged)
    monkeypatch.setattr(build_ep, "CF", str(tmp_path / "cf"))
    monkeypatch.setattr(build_ep, "WEB", str(web))
    N = build_ep.news_days()
    assert N["AAA"]["2026-10-01"][0] == "Results" and N["AAA"]["2026-10-02"] == ("Results (strong)", "Great", "After")
    assert N["NEW"]["2026-10-26"] == ("Results", None, "During")
    assert N["EXC"]["2026-10-23"] == ("Results (strong)", "Excellent", "After")
    assert "UPC" not in N


def test_build_ep_news_days_without_merged_file_is_unchanged(tmp_path, monkeypatch):
    web_tools = Path(__file__).resolve().parents[2] / "web" / "tools"
    if not (web_tools / "build_ep.py").exists():
        pytest.skip("build_ep.py not present")
    monkeypatch.syspath_prepend(str(web_tools))
    import build_ep
    cf = tmp_path / "cf" / "data" / "extra-ep"
    cf.mkdir(parents=True)
    (cf / "events.json").write_text(json.dumps({"events": [{"symbol": "AAA", "filedDate": "2026-10-01", "kind": "news"}]}), encoding="utf-8")
    (cf / "earnings_pulse_cycle.json").write_text("[]", encoding="utf-8")
    (tmp_path / "web").mkdir()
    monkeypatch.setattr(build_ep, "CF", str(tmp_path / "cf"))
    monkeypatch.setattr(build_ep, "WEB", str(tmp_path / "web"))
    assert build_ep.news_days() == {"AAA": {"2026-10-01": ("News", None, None)}}


# ============================================================================= promote_ipo_identity
def _csv(rows):
    return "\n".join([ipo_identity.HDR] + rows)


ROW_A = 'A Ltd,AAA,01-10-2026,"10.00","11.00","1.00", 10.00%,"12.00","2.00", 20.00%'
ROW_B = 'B Ltd,BBB,05-10-2026,"20.00","21.00","1.00", 5.00%,"22.00","2.00", 10.00%'
ROW_C = 'C Ltd,CCC,23-10-2026,"30.00","31.00","1.00", 3.00%,"32.00","2.00", 6.00%'


def test_promote_validation_reasons():
    today = dt.date(2026, 10, 26)
    live = _csv([ROW_A, ROW_B])
    assert promote_ipo_identity.validate(_csv([ROW_A, ROW_B, ROW_C]), live, today) == []
    assert any("header" in w for w in promote_ipo_identity.validate("Wrong,Header\n" + ROW_A, live, today))
    assert any("missing" in w for w in promote_ipo_identity.validate(_csv([ROW_A, ROW_C]), live, today))
    assert any("fewer rows" in w for w in promote_ipo_identity.validate(_csv([ROW_A]), live, today))
    assert any("duplicate" in w for w in promote_ipo_identity.validate(_csv([ROW_A, ROW_B, ROW_A]), live, today))
    assert any("future" in w for w in promote_ipo_identity.validate(_csv([ROW_A, ROW_B, ROW_C.replace("23-10-2026", "30-12-2026")]), live, today))
    assert any("columns" in w for w in promote_ipo_identity.validate(_csv([ROW_A, ROW_B, "C Ltd,CCC,23-10-2026"]), live, today))
    older = _csv([ROW_A, ROW_B.replace("05-10-2026", "04-10-2026"), ROW_C.replace("23-10-2026", "02-10-2026")])
    assert any("older" in w for w in promote_ipo_identity.validate(older, _csv([ROW_A, ROW_B.replace("05-10-2026", "20-10-2026")]), today))


def _promo_env(tmp_path, cand_rows, live_rows, status="OK"):
    out = tmp_path / "feeds"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ipo_in_year_candidate.csv").write_text(_csv(cand_rows), encoding="utf-8")
    feedlib.write_json_atomic(out / "ipo_identity.meta.json", {"status": status, "asof": "2026-10-26", "validation": {"max_listing_date": "2026-10-23"}})
    live = tmp_path / "live.csv"
    live.write_text(_csv(live_rows), encoding="utf-8")
    return out, live


def test_promote_backs_up_then_replaces_and_is_idempotent(tmp_path):
    out, live = _promo_env(tmp_path, [ROW_A, ROW_B, ROW_C], [ROW_A, ROW_B])
    old = live.read_bytes()
    r = promote_ipo_identity.promote(out_dir=out, live_path=live, today=dt.date(2026, 10, 26))
    assert r["result"] == "promoted" and live.read_text(encoding="utf-8").count("\n") == 3
    assert Path(str(live) + ".bak_20261026").read_bytes() == old                       # backup of the previous file
    assert json.loads((out / "ipo_identity_promoted.json").read_text())["asof"] == "2026-10-26"
    assert promote_ipo_identity.promote(out_dir=out, live_path=live, today=dt.date(2026, 10, 26))["result"] == "already identical"


def test_promote_refuses_bad_candidate_and_failed_feed(tmp_path):
    out, live = _promo_env(tmp_path, [ROW_A, ROW_C], [ROW_A, ROW_B])
    old = live.read_bytes()
    r = promote_ipo_identity.promote(out_dir=out, live_path=live, today=dt.date(2026, 10, 26))
    assert r["result"] == "REFUSED" and live.read_bytes() == old and not Path(str(live) + ".bak_20261026").exists()
    out2, live2 = _promo_env(tmp_path / "b", [ROW_A, ROW_B, ROW_C], [ROW_A, ROW_B], status="FAILED")
    assert promote_ipo_identity.promote(out_dir=out2, live_path=live2)["result"] == "nothing to promote"


# ============================================================================= stamps (freshness sources)
def test_stamps_points_at_feeds_and_warns_on_old_quality_labels(tmp_path, monkeypatch):
    web_tools = Path(__file__).resolve().parents[2] / "web" / "tools"
    if not (web_tools / "stamps.py").exists():
        pytest.skip("stamps.py not present")
    monkeypatch.syspath_prepend(str(web_tools))
    import stamps
    feeds = tmp_path / "feeds"
    feeds.mkdir()
    feedlib.write_json_atomic(feeds / "feed_registry.json", {"feeds": {
        "announcements": {"asof": "2026-10-23"}, "deals": {"asof": "2026-10-23"}, "results_nse": {"asof": "2026-10-23"}}})
    feedlib.write_json_atomic(feeds / "results_nse.meta.json", {"quality_asof": "2026-09-11"})
    feedlib.write_json_atomic(feeds / "ipo_identity_promoted.json", {"promoted": True, "asof": "2026-10-23"})
    monkeypatch.setattr(stamps, "FEEDS", str(feeds))
    data = tmp_path / "data"
    data.mkdir()
    src = stamps.source_dates(str(data))
    assert src["events"]["as_of"] == "2026-10-23" and src["deals"]["as_of"] == "2026-10-23"
    assert src["earnings"]["as_of"] == "2026-10-23" and src["earnings"]["quality_as_of"] == "2026-09-11"
    assert src["ipoList"]["as_of"] == "2026-10-23"
    fr = stamps.write_freshness(str(data), dt.date(2026, 10, 23), "t")
    e = fr["sources"]["earnings"]
    assert e["status"] == "ok" and e["warning"] == "quality labels: manual export needed" and "manual export needed" in e["label"]
    assert fr["sources"]["deals"]["status"] == "ok" and fr["sources"]["events"]["status"] == "ok"
    feedlib.write_json_atomic(feeds / "results_nse.meta.json", {"quality_asof": "2026-10-22"})          # fresh labels: no warning
    e2 = stamps.write_freshness(str(data), dt.date(2026, 10, 23), "t")["sources"]["earnings"]
    assert "warning" not in e2 and e2["label"] == "Earnings pulse"
    feedlib.write_json_atomic(feeds / "feed_registry.json", {"feeds": {"results_nse": {"asof": "2026-10-01"}}})   # a stale DATE is an error
    assert stamps.write_freshness(str(data), dt.date(2026, 10, 23), "t")["sources"]["earnings"]["status"] == "stale"


def test_manual_earnings_feed_is_a_warning_not_an_error(tmp_path, capsys):
    reg = {"feeds": {n: _entry("2026-10-26") for n in feed_registry.FEED_SPECS}}
    reg["feeds"]["earnings"] = _entry(None, status="BLOCKED", reason="manual export")
    probs = {p["feed"]: p for p in feed_registry.evaluate(reg, dt.date(2026, 10, 26))}
    assert probs["earnings"]["severity"] == "warning" and "quality labels: manual export needed" in probs["earnings"]["detail"]
    _reg(tmp_path, **reg["feeds"])
    assert check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26"]) == 0
    out = capsys.readouterr().out
    assert "WARNING" in out and "earnings" in out and "NOT FRESH" not in out
    assert check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26", "--strict"]) == 1
    reg["feeds"]["deals"] = _entry("2026-10-01")
    _reg(tmp_path, **reg["feeds"])
    assert check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26"]) == 1
    assert "NOT FRESH: deals" in capsys.readouterr().out


# ============================================================================= results history backfill (wave 2c item 3)
def test_period_end_month_year_only_is_the_month_end():
    D = dt.date
    assert results_nse.parse_period_end("consider financial statements for the period ended June 2022") == D(2022, 6, 30)
    assert results_nse.parse_period_end("results for the quarter ended December 2022") == D(2022, 12, 31)
    assert results_nse.quarter_label(results_nse.parse_period_end("period ended March 2023")) == "Q42023"
    assert results_nse.parse_period_end("results for the quarter ended September 30, 2026") == D(2026, 9, 30)    # the day form still wins
    assert results_nse.parse_period_end("period ended soon 2022") is None


def test_holidays_from_sessions_fills_only_covered_years_and_spares_known_gaps():
    days, d = [], dt.date(2021, 1, 1)
    while d <= dt.date(2022, 12, 31):
        if d.weekday() < 5 and d.isoformat() not in {"2022-01-26", "2022-08-08", "2022-08-15"}:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    hol = results_nse.holidays_from_sessions(days + ["2023-01-02"], {"2026": {"2026-01-26"}})
    assert "2022-01-26" in hol["2022"] and "2022-08-15" in hol["2022"]
    assert "2022-08-08" not in hol["2022"]                       # a bhav-store gap is not an NSE holiday
    assert "2023" not in hol                                      # 2023 is not spanned by the sessions: timing stays Unknown
    assert hol["2026"] == {"2026-01-26"}
    assert results_nse.timing_of("2022-01-26T16:00:00", hol) == "Holiday" and results_nse.timing_of("2022-03-02T16:00:00", hol) == "After"
    assert results_nse.timing_of("2023-03-02T16:00:00", hol) == "Unknown"


def _bm(sym, meeting, subject="has informed the Exchange about Board Meeting to be held on 30-Aug-2022 to consider financial statements for the period ended June 2022",
        results=True):
    return {"kind": "BOARD_MEETING", "symbol": sym, "meeting_date": meeting, "subject": subject, "is_results": results, "ts": meeting + "T10:00:00"}


def test_backfill_events_need_an_outcome_filing_and_take_its_timing():
    hol = {"2022": {"2022-08-15"}}
    held = "has informed the Exchange about Board Meeting held on 30-Aug-2022 to consider financial statements for the period ended June 2022"
    anns = [_ann("AAA", "2022-08-30T18:30:00", held, seq="1"),
            _ann("AAA", "2022-08-31T09:00:00", held, seq="2"),                       # a later copy: the earliest wins
            _ann("BBB", "2022-08-30T11:00:00", "BBB informs Board Meeting held on 30-Aug-2022 to consider Other business matters", seq="3"),
            _ann("DDD", "2022-09-20T12:00:00", "DDD outcome held on 30-Aug-2022 to consider financial statements", seq="4"),   # 21 days later: not it
            _ann("EEE", "2022-08-12T20:00:00", "EEE has submitted the financial results for the period ended June 30, 2022", seq="5")]
    bms = [_bm("AAA", "2022-08-30"), _bm("BBB", "2022-08-30"), _bm("CCC", "2022-08-30"), _bm("DDD", "2022-08-30"),
           _bm("FFF", "2022-08-30", results=False)]
    ev, st = results_nse.derive_backfill_events(bms, anns, hol)
    by = {e["symbol"]: e for e in ev}
    assert set(by) == {"AAA", "BBB", "EEE"}                                           # CCC / DDD have no filing in the window, FFF is no results meeting
    a = by["AAA"]
    assert a["nse_seq_id"] == "1" and a["timing"] == "After" and a["filing_day"] == "2022-08-30" and a["basis"] == "board_meeting+outcome"
    assert a["period_end"] == "2022-06-30" and a["quarter_label"] == "Q12023" and a["source"] == "nse_announcements" and a["quality"] is None
    assert by["EEE"]["basis"] == "outcome_text" and by["EEE"]["timing"] == "After"
    assert st == {"results_meetings": 4, "confirmed": 2, "unconfirmed": 2, "events": 3}


class FakeBackfillClient:
    """Serves one month of announcements + board meetings; counts requests; can go empty (a block) from a month on."""
    request_count = 0

    def __init__(self, empty_from=None):
        self.calls, self.empty_from = [], empty_from

    def get_json(self, url, params=None, **kw):
        self.calls.append((url, params["from_date"]))
        self.request_count += 1
        month = params["from_date"][3:]                                             # MM-YYYY
        if self.empty_from and (month[3:], month[:2]) >= self.empty_from:
            return []
        if url == announcements.ANN_URL:
            return [{"an_dt": f"30-{month[:2]}-{month[3:]} 18:30:00".replace(f"-{month[:2]}-", "-Aug-"), "desc": "Outcome of Board Meeting", "symbol": "AAA",
                     "sm_name": "Aaa Ltd", "seq_id": month, "attchmntText": "Aaa has informed the Exchange about Board Meeting held on 30-Aug-2022 to consider financial statements for the period ended June 2022"}]
        return [{"bm_symbol": "AAA", "bm_date": "30-Aug-2022", "bm_purpose": "Financial results", "bm_desc": "to consider financial statements for the period ended June 2022",
                 "bm_timestamp": "10-Aug-2022 10:00:00", "sm_name": "Aaa Ltd"}]


def test_backfill_is_resumable_idempotent_and_stops_on_an_empty_month(tmp_path):
    kw = dict(out_dir=tmp_path, sessions=None, holidays=tmp_path / "none.json", today=dt.date(2026, 10, 26))
    c1 = FakeBackfillClient(empty_from=("2022", "10"))                              # October 2022 onward answers [] (a bot wall)
    r1 = results_nse.backfill(dt.date(2022, 8, 1), dt.date(2022, 11, 30), client=c1, **kw)
    assert r1["months_done"] == 2 and r1["stopped"].startswith("2022-10") and "empty payload" in r1["stopped"]
    assert len(c1.calls) == 2 * (len(results_nse.BACKFILL_SUBJECTS) + 1) + 1       # Aug + Sep (every subject + board meetings) + the empty first October call
    prog = feedlib.read_json(tmp_path / "results_backfill.meta.json")
    assert set(prog["months"]) == {"2022-08", "2022-09"} and prog["stopped"]
    first = (tmp_path / "results_backfill.jsonl").read_bytes()
    c2 = FakeBackfillClient()                                                      # resume: done months are not refetched
    r2 = results_nse.backfill(dt.date(2022, 8, 1), dt.date(2022, 11, 30), client=c2, **kw)
    assert r2["stopped"] is None and r2["months_done"] == 4 and {m for _u, m in c2.calls} == {"01-10-2022", "01-11-2022"}
    assert feedlib.read_json(tmp_path / "results_backfill.meta.json")["version"] == results_nse.BACKFILL_VERSION
    r3 = results_nse.backfill(dt.date(2022, 8, 1), dt.date(2022, 11, 30), client=FakeBackfillClient(), **kw)      # nothing left: nothing fetched
    assert r3["months_fetched_now"] == 0 and r3["rows"] == r2["rows"]
    assert r2["rows_per_year"] == {"2022": r2["rows"]} and r2["rows"] >= 1
    after = (tmp_path / "results_backfill.jsonl").read_bytes()
    assert len(after.splitlines()) == len(first.splitlines()) == r2["rows"]         # one (symbol, period) row however many months repeat it
    dry = results_nse.backfill(dt.date(2022, 8, 1), dt.date(2022, 8, 31), client=FakeBackfillClient(), force=True, dry_run=True, **kw)
    assert dry["months_fetched_now"] == 1 and (tmp_path / "results_backfill.jsonl").read_bytes() == after      # --dry-run writes nothing


def test_run_folds_the_backfill_rows_into_the_merged_file(tmp_path):
    s = "has submitted the financial results for the period ended September 30, 2026."
    d, base, hol = _results_env(tmp_path, [_ann("NEW", "2026-10-26T10:00:00", s, seq="9")], [])
    old = {"symbol": "OLDCO", "company_name": "Oldco", "quality": None, "source": "nse_announcements", "filing_day": "2022-08-30", "event_ts": 1,
           "timing": "After", "quarter_label": "Q12023", "period_end": "2022-06-30", "isUpcoming": False, "nse_filed_at": "2022-08-30T18:30:00"}
    feedlib.write_jsonl_atomic(d / "results_backfill.jsonl", [old])
    m = results_nse.run(ann_path=d / "announcements.jsonl", ann_meta_path=d / "announcements.meta.json", ep_base=base,
                        ep_new=tmp_path / "none.jsonl", holidays=hol, out_dir=d, today=dt.date(2026, 10, 26))
    assert m["backfill_rows"] == 1
    assert {r["symbol"] for r in feedlib.read_jsonl(d / "ep_earnings_merged.jsonl")} == {"OLDCO", "NEW"}


def test_dedicated_results_categories_count_and_confirm_a_meeting():
    s = "Laxmi Dental Limited has submitted to the Exchange, the financial results for the period ended December 31, 2024."
    a = _ann("LAXMI", "2025-02-13T16:10:00", s, category="Financial Result Updates")
    assert results_nse.is_results_filing(a)
    assert not results_nse.is_results_filing(_ann("LAXMI", "2025-02-13T16:10:00", "Integrated Filing- Financial for the quarter", category="Integrated Filing- Financial"))
    bare = _ann("ZZZ", "2025-02-14T10:00:00", "ZZZ has informed the Exchange about Integrated Filing- Financial", category="Integrated Filing- Financial")
    ev, st = results_nse.derive_backfill_events([_bm("ZZZ", "2025-02-14", subject="to consider financial results for the period ended December 2024")], [a, bare], {"2025": set()})
    assert {e["symbol"] for e in ev} == {"LAXMI", "ZZZ"} and st["confirmed"] == 1
    assert {e["symbol"]: e["timing"] for e in ev} == {"LAXMI": "After", "ZZZ": "During"}


# ============================================================================= EGE W1: short selling, SAST, shareholding, pledge
from tools.feeds import pledge, sast, shareholding  # noqa: E402


def test_short_csv_parse_schema_and_fail_closed():
    rows = deals.parse_short_csv(fx_text("deals_short_sample.csv"))
    assert len(rows) == 12
    r = rows[0]
    assert r["date"] == "2026-10-01" and r["symbol"] == "360ONE" and r["quantity"] == 55 and r["kind"] == "SHORT"
    assert r["side"] == "SHORT" and r["client"] is None and r["price"] is None and r["value_cr"] is None and r["exchange"] == "NSE"
    assert set(r) == {"date", "symbol", "security_name", "client", "client_class", "side", "quantity", "price", "value_cr",
                      "exchange", "kind", "remarks", "round_trip"}
    with pytest.raises(FeedFetchError):
        deals.parse_short_csv('"Foo","Bar"\n"1","2"\n')
    assert deals.parse_short_csv('"Date ","Symbol ","Security Name ","Quantity "\n"01-OCT-2026","X","X LTD","-"\n') == []   # unreadable qty: dropped, not 0


def test_short_json_form_matches_csv_schema():
    j = deals.parse_short_json(fx_json("deals_short_sample.json"))
    assert len(j) == 5 and j[0]["symbol"] == "ABB" and j[0]["quantity"] == 3 and j[0]["date"] == "2026-10-26"
    assert set(j[0]) == set(deals.parse_short_csv(fx_text("deals_short_sample.csv"))[0])


class FakeShortClient:
    def __init__(self, csv_text=None, json_rows=None, fail=False):
        self.csv_text = fx_text("deals_short_sample.csv") if csv_text is None else csv_text
        self.json_rows, self.fail, self.urls_used = json_rows, fail, []

    def get_bytes(self, url, params=None, **kw):
        if self.fail:
            raise FeedFetchError("HTTP 503", url=url, status=503)
        assert params["optionType"] == "short_selling" and params["csv"] == "true"
        return self.csv_text.encode()

    def get_json(self, url, params=None, **kw):
        return {"data": self.json_rows or []}


def test_deals_short_run_ok_goes_to_own_file_and_leaves_deals_jsonl_alone(tmp_path):
    (tmp_path / "deals.jsonl").write_text('{"keep":1}\n')
    js = [{"SS_DATE": "01-OCT-2026", "SS_SYMBOL": r["symbol"], "SS_NAME": "x", "SS_QTY": r["quantity"]}
          for r in deals.parse_short_csv(fx_text("deals_short_sample.csv"))]
    m = deals.run_short(dt.date(2026, 10, 1), dt.date(2026, 10, 5), client=FakeShortClient(json_rows=js), out_dir=tmp_path)
    assert m["status"] == "OK" and m["row_count"] == 12 and m["asof"] == "2026-10-01" and m["feed"] == "deals_short"
    assert (tmp_path / "deals.jsonl").read_text() == '{"keep":1}\n'                       # untouched
    assert all(r["kind"] == "SHORT" for r in feedlib.read_jsonl(tmp_path / "deals_short.jsonl"))
    assert m["crosscheck"]["json_rows_not_matching_csv"] == 0


def test_deals_short_crosscheck_disagreement_is_partial_and_failure_is_failed(tmp_path):
    js = [{"SS_DATE": "01-OCT-2026", "SS_SYMBOL": "360ONE", "SS_NAME": "x", "SS_QTY": 999}]
    m = deals.run_short(dt.date(2026, 10, 1), dt.date(2026, 10, 5), client=FakeShortClient(json_rows=js), out_dir=tmp_path)
    assert m["status"] == "PARTIAL" and "disagree" in m["reason"]
    m2 = deals.run_short(dt.date(2026, 10, 1), dt.date(2026, 10, 5), client=FakeShortClient(fail=True), out_dir=tmp_path / "b")
    assert m2["status"] == "FAILED" and not (tmp_path / "b" / "deals_short.jsonl").exists()
    m3 = deals.run_short(dt.date(2026, 10, 1), dt.date(2026, 10, 5), client=FakeShortClient(csv_text="<html>denied</html>"), out_dir=tmp_path / "c")
    assert m3["status"] == "FAILED"


# ---- SAST
def test_sast_parse_direction_percentages_and_derived_before():
    rows = {r["application_no"]: r for r in sast.parse_sast(fx_json("sast_sample.json"))}
    assert len(rows) == 4
    a = rows["158896"]                                   # SALSTEEL: new 13.57 % holder
    assert a["symbol"] == "SALSTEEL" and a["direction"] == "ACQ" and a["regulation"] == "Reg29(1)" and a["is_promoter"] is False
    assert a["pct_after"] == 13.57 and a["pct_before"] == 0.0 and a["pct_before_derived"] is True
    assert a["txn_to"] == "2025-10-30" and a["filed_date"] == "2025-11-03" and a["lag_days"] == 4
    s = rows["158902"]                                   # NECLIFE: seller exits 44.35 % -> 0
    assert s["direction"] == "SALE" and s["pct_sold"] == 44.35 and s["pct_after"] == 0.0 and s["pct_before"] == 44.35 and s["pct_acquired"] is None
    bad = rows["159034"]                                 # filer figures do not add up: before would be -14.97 %
    assert bad["pct_inconsistent"] is True and bad["pct_before"] is None and bad["pct_before_derived"] is False
    assert any(r["direction"] == "BOTH" for r in rows.values())


def test_sast_drops_rows_without_key_fields_and_dedupes_on_application_no():
    p = fx_json("sast_sample.json")
    p["data"].append(dict(p["data"][0], symbol=None))
    p["data"].append(dict(p["data"][0], timestamp=None, sysTime=None))
    rows = sast.parse_sast(p)
    assert len(rows) == 4
    later = dict(rows[0], filed_at="2099-01-01T00:00:00")
    out = sast.dedupe(rows + [later])
    assert len(out) == 4 and out[-1]["filed_at"] == "2099-01-01T00:00:00"


class FakeSastClient:
    """The window 2026-10-01..2026-10-25 is one chunk (31 days) and also the whole-window cross-check call."""

    def __init__(self, payload, whole_extra=0):
        self.payload, self.whole_extra, self.urls_used, self.calls = payload, whole_extra, [], 0

    def get_json(self, url, params=None, **kw):
        self.calls += 1
        if self.calls == 1:
            return self.payload                                # the month chunk
        extra = [dict(self.payload["data"][0], application_no="x%d" % i) for i in range(self.whole_extra)]
        return {"data": self.payload["data"] + extra}          # the whole-window cross-check


def test_sast_run_ok_and_crosscheck_mismatch_is_partial(tmp_path):
    p = fx_json("sast_sample.json")
    m = sast.run(dt.date(2026, 10, 1), dt.date(2026, 10, 25), client=FakeSastClient(p), out_dir=tmp_path)
    assert m["status"] == "OK" and m["row_count"] == 4 and m["asof"] == "2026-10-28"
    assert m["crosscheck"]["whole_window_distinct_filings"] == m["crosscheck"]["chunked_distinct_filings"] == 4
    assert m["pct_inconsistent_rows"] == 1
    m2 = sast.run(dt.date(2026, 10, 1), dt.date(2026, 10, 25), client=FakeSastClient(p, whole_extra=3), out_dir=tmp_path / "b")
    assert m2["status"] == "PARTIAL" and "whole-window" in m2["reason"]


# ---- shareholding
def test_shp_xbrl_parse_real_filing_with_pledge():
    r = shareholding.parse_shp_xbrl((FX / "shareholding_shp_sample.xml").read_bytes())      # VPRPL, quarter ended 2026-09-30
    assert r["promoter_pct"] == 39.03 and r["public_pct"] == 60.97 and r["mf_pct"] == 4.08 and r["dii_pct"] == 4.08
    assert r["insurance_pct"] == 0.0 and r["fpi_pct"] == 0.0 and r["other_dii_pct"] == 0.0
    assert r["total_shares"] == 124644000 and r["promoter_pledged_shares"] == 36625000 and r["promoter_pledge_pct"] == 75.29
    # the pledge % is of the promoter-owned shares: recompute from raw counts (second route)
    assert round(36625000 / (124644000 * 0.3903) * 100, 1) == 75.3


def _drop_fact(xml_text, tag, ctx_regex):
    rx = r'<in-bse-shp:%s contextRef="(?:%s)"[^>]*>[^<]*</in-bse-shp:%s>' % (tag, ctx_regex, tag)
    out, n = re.subn(rx, "", xml_text)
    assert n >= 1, "fixture did not contain the fact to drop"
    return out


def test_shp_xbrl_absent_category_is_zero_and_listed_but_missing_pattern_stays_null():
    raw = (FX / "shareholding_shp_sample.xml").read_text(encoding="utf-8")
    tag = "ShareholdingAsAPercentageOfTotalNumberOfShares"
    r = shareholding.parse_shp_xbrl(_drop_fact(raw, tag, "InsuranceCompanies_ContextI|MutualFundsOrUTI_ContextI|Institutions\\w+_ContextI").encode())
    assert r["promoter_pct"] == 39.03 and r["mf_pct"] == 0.0 and r["insurance_pct"] == 0.0 and r["fpi_pct"] == 0.0
    assert {"mf_pct", "insurance_pct", "fpi_pct", "dii_pct"} <= set(r["absent_as_zero"])
    r2 = shareholding.parse_shp_xbrl(_drop_fact(raw, tag, "PublicShareholding_ContextI").encode())
    assert r2["public_pct"] is None and r2["absent_as_zero"] == []                    # no pattern -> nothing is invented
    r3 = shareholding.parse_shp_xbrl(raw.replace(">true<", ">false<").encode())
    assert r3["promoter_pledge_pct"] == 0.0 and r3["promoter_pledged_shares"] == 0


def test_shareholding_quarter_helpers_and_master_parse():
    assert shareholding.quarter_ends(dt.date(2026, 9, 30), 4) == [dt.date(2026, 9, 30), dt.date(2026, 6, 30), dt.date(2026, 3, 31), dt.date(2025, 12, 31)]
    assert shareholding.quarter_end_on_or_before(dt.date(2026, 10, 31)) == dt.date(2026, 9, 30)
    rows = fx_json("shareholding_master_sample.json")
    sep = shareholding.parse_master(rows, dt.date(2026, 9, 30))
    assert len(sep) == 1 and sep[0]["symbol"] == "RELIANCE" and sep[0]["filed_date"] == "2026-10-21" and sep[0]["lag_days"] == 21
    assert sep[0]["master_promoter_pct"] == 50.44 and sep[0]["xbrl_url"].endswith("_WEB.xml")
    assert shareholding.parse_master(rows, dt.date(2026, 6, 30))[0]["filed_date"] == "2026-07-16"
    assert shareholding.parse_master(rows, dt.date(2026, 3, 31)) == []                  # not in the sample
    revised = rows[0:1] + [dict(rows[0], systemDate="01-NOV-2026 10:00:00", submissionDate="01-NOV-2026", pr_and_prgrp="49.00")]
    got = shareholding.parse_master(revised, dt.date(2026, 9, 30))
    assert len(got) == 1 and got[0]["master_promoter_pct"] == 49.0                      # the latest submission wins


def test_shareholding_qoq_deltas_only_against_the_adjacent_quarter():
    def mk(q, **k):
        return dict({"symbol": "A", "quarter_end": q, "promoter_pct": 50.0, "fpi_pct": 10.0, "mf_pct": 5.0, "insurance_pct": 2.0,
                     "other_dii_pct": 1.0, "public_pct": 50.0, "promoter_pledge_pct": 0.0}, **k)
    rows = shareholding.add_deltas([mk("2026-03-31"), mk("2026-06-30", fpi_pct=9.0, mf_pct=5.5, promoter_pledge_pct=3.0), mk("2026-12-31")])
    assert rows[0]["d_fpi_pp"] is None and rows[0]["d_inst_pp"] is None                  # first quarter: no previous
    assert rows[1]["d_fpi_pp"] == -1.0 and rows[1]["d_mf_pp"] == 0.5 and rows[1]["d_inst_pp"] == -0.5 and rows[1]["d_pledge_pp"] == 3.0
    assert rows[2]["d_fpi_pp"] is None                                                   # 2026-09-30 missing: not compared with June


class FakeShareholdingClient:
    def __init__(self, rows, xml, fail_xbrl=False):
        self.rows, self.xml, self.fail_xbrl = rows, xml, fail_xbrl
        self.request_count, self.xbrl_calls, self.urls_used = 0, 0, []

    def get_json(self, url, params=None, **kw):
        self.request_count += 1
        if "from_date" in params:
            return [r for r in self.rows if r["date"] != "30-SEP-2026"]
        return [r for r in self.rows if r["date"] == "30-SEP-2026"]

    def get_bytes(self, url, params=None, **kw):
        self.request_count += 1
        self.xbrl_calls += 1
        if self.fail_xbrl:
            raise FeedFetchError("HTTP 503", url=url, status=503)
        return self.xml


def test_shareholding_run_resumable_universe_filtered_and_partial_when_xbrl_missing(tmp_path):
    rows = fx_json("shareholding_master_sample.json")
    other = dict(rows[0], symbol="NOTINUNIVERSE")
    xml = (FX / "shareholding_shp_sample.xml").read_bytes()
    store = tmp_path / "store.jsonl"
    c = FakeShareholdingClient(rows + [other], xml)
    m = shareholding.run(client=c, universe=["RELIANCE"], out_dir=tmp_path, store_path=store, today=dt.date(2026, 10, 31))
    out = feedlib.read_jsonl(tmp_path / "shareholding.jsonl")
    assert m["status"] == "OK" and m["row_count"] == len(out) == 2 and {r["symbol"] for r in out} == {"RELIANCE"}
    assert c.xbrl_calls == 2 and m["asof"] == "2026-10-21"
    assert m["quarters"]["2026-09-30"]["filings_in_master"] == 2 and m["quarters"]["2026-09-30"]["filings_in_universe"] == 1
    assert out[1]["quarter_end"] == "2026-09-30" and out[1]["promoter_pct"] == 39.03 and out[1]["source"] == "xbrl"
    c2 = FakeShareholdingClient(rows + [other], xml)
    shareholding.run(client=c2, universe=["RELIANCE"], out_dir=tmp_path, store_path=store, today=dt.date(2026, 10, 31))
    assert c2.xbrl_calls == 0                                                            # resumed from the store, nothing refetched
    m3 = shareholding.run(client=FakeShareholdingClient(rows, xml, fail_xbrl=True), universe=["RELIANCE"], out_dir=tmp_path / "b",
                          store_path=tmp_path / "b" / "s.jsonl", today=dt.date(2026, 10, 31))
    assert m3["status"] == "PARTIAL" and "master_only" in m3["reason"]
    assert {r["source"] for r in feedlib.read_jsonl(tmp_path / "b" / "shareholding.jsonl")} == {"master_only"}
    assert shareholding.run(client=c2, universe=[], out_dir=tmp_path / "c", store_path=tmp_path / "c" / "s.jsonl")["status"] == "FAILED"


# ---- pledge
def test_pledge_empty_csv_is_no_rows_and_feed_fails_closed(tmp_path):
    assert pledge.parse_pledge_csv(fx_text("pledge_empty.csv")) == []

    class C:
        urls_used = []

        def get_json(self, url, params=None, **kw):
            return fx_json("pledge_summary_empty.json")

        def get_bytes(self, url, params=None, **kw):
            return fx_text("pledge_empty.csv").encode()
    m = pledge.run(client=C(), out_dir=tmp_path)
    assert m["status"] == "FAILED" and "zero pledged-data rows" in m["reason"] and m["summary_banner"]["NUMBER_OF_COMPANY"] == "0"
    assert not (tmp_path / "pledge.jsonl").exists()


def test_pledge_parser_reads_a_row_when_nse_ever_serves_one():
    # Unverified: no real data row has ever been served. The header is the real one; the data line is SYNTHETIC (shape check only).
    line = '"SYNTH LTD","1000","500","50.00","500","100","20.00","10.00","5.5","Yes","90","1000","9.00","1.2","31-OCT-2026"\n'
    rows = pledge.parse_pledge_csv(fx_text("pledge_empty.csv") + line)
    assert len(rows) == 1 and rows[0]["company"] == "SYNTH LTD" and rows[0]["encumbered_pct_of_promoter"] == 20.0
    assert rows[0]["depository_pledge_pct_of_demat"] == 9.0 and rows[0]["broadcast_date"] == "2026-10-31"
    with pytest.raises(FeedFetchError):
        pledge.parse_pledge_csv('"A","B"\n"1","2"\n')


# ---- registry
def test_w1_feeds_are_registered_optional_and_never_fail_the_gate(tmp_path):
    for n in ("deals_short", "shareholding", "pledge", "sast"):
        assert n in feed_registry.FEED_SPECS and feed_registry.FEED_SPECS[n]["optional"] is True
    reg = {"feeds": {n: _entry("2026-10-26") for n in feed_registry.FEED_SPECS}}
    reg["feeds"]["pledge"] = _entry(None, status="FAILED", reason="NSE serves zero rows")
    reg["feeds"]["sast"] = _entry("2026-09-01")                                          # stale
    probs = {p["feed"]: p for p in feed_registry.evaluate(reg, dt.date(2026, 10, 26))}
    assert probs["pledge"]["severity"] == "warning" and probs["sast"]["severity"] == "warning"
    assert "optional EGE feed" in probs["pledge"]["detail"]
    _reg(tmp_path, **reg["feeds"])
    assert check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26"]) == 0
    assert check_feeds.main(["--registry-dir", str(tmp_path), "--today", "2026-10-26", "--strict"]) == 1


def test_finish_feed_writes_registry_entry_for_new_feed(tmp_path):
    feedlib.finish_feed("sast", out_dir=tmp_path, rows=[{"a": 1}], asof="2026-10-29")
    e = feed_registry.load(tmp_path)["feeds"]["sast"]
    assert e["status"] == "OK" and e["max_lag_days"] == 5 and e["data_file"] == "design/data/feeds/sast.jsonl"


def test_results_backfill_window_reaches_the_live_announcements_window():
    # Dec-2025..Jun-2026 had no results rows because BACKFILL_LAST stopped at 2025-11-30 (announcements keep only 90 days).
    assert results_nse.BACKFILL_LAST >= dt.date(2026, 6, 30)


# ---- point-in-time stamps (EGE W1 amendment)
PIT_FIELDS = {"period_end", "published_at", "first_seen_at", "source_url", "content_hash"}


def test_to_ist_iso_formats_and_date_only_is_end_of_day():
    assert feedlib.to_ist_iso("31-OCT-2026 11:13:25") == "2026-10-31T11:13:25+05:30"
    assert feedlib.to_ist_iso("29-Oct-2026 12:36") == "2026-10-29T12:36:00+05:30"
    assert feedlib.to_ist_iso("2026-10-29T12:36:00") == "2026-10-29T12:36:00+05:30"
    assert feedlib.to_ist_iso("31-OCT-2026") == "2026-10-31T23:59:59+05:30"          # no time of day: end of the IST day, never earlier
    assert feedlib.to_ist_iso(None) is None and feedlib.to_ist_iso("-") is None and feedlib.to_ist_iso("31-OCT-2026 25:00") is None


def test_stamp_pit_hash_is_content_only_and_first_seen_survives_reruns():
    r = {"k": 1, "v": "a"}
    feedlib.stamp_pit([r], key=lambda x: x["k"], now="2026-10-01T00:00:00+05:30", source_url="u")
    assert set(r) >= PIT_FIELDS and r["source_url"] == "u" and r["published_at"] is None and r["first_seen_at"] == "2026-10-01T00:00:00+05:30"
    again = {"k": 1, "v": "a"}
    feedlib.stamp_pit([again], key=lambda x: x["k"], prev_rows=[r], now="2026-11-01T00:00:00+05:30", source_url="other-url")
    assert again["content_hash"] == r["content_hash"] and again["first_seen_at"] == r["first_seen_at"]      # unchanged: first sight kept
    changed = {"k": 1, "v": "b"}
    feedlib.stamp_pit([changed], key=lambda x: x["k"], prev_rows=[r], now="2026-11-01T00:00:00+05:30")
    assert changed["content_hash"] != r["content_hash"] and changed["first_seen_at"] == "2026-11-01T00:00:00+05:30"   # restated: new first sight
    import hashlib
    assert r["content_hash"] == hashlib.sha1(b'{"k":1,"period_end":null,"published_at":null,"v":"a"}').hexdigest()


def test_rows_as_of_excludes_rows_published_or_first_seen_after_ts(tmp_path):
    rows = [
        {"id": "pub_before", "published_at": "2026-10-10T10:00:00+05:30", "first_seen_at": "2026-10-31T00:00:00+05:30"},
        {"id": "pub_after", "published_at": "2026-10-20T10:00:00+05:30", "first_seen_at": "2026-10-20T11:00:00+05:30"},
        {"id": "null_pub_seen_before", "published_at": None, "first_seen_at": "2026-10-12T09:00:00+05:30"},
        {"id": "null_pub_seen_after", "published_at": None, "first_seen_at": "2026-10-25T09:00:00+05:30"},
        {"id": "unstamped"},
    ]
    ids = lambda ts: [r["id"] for r in feedlib.rows_as_of(rows, ts)]
    assert ids("2026-10-15T00:00:00+05:30") == ["pub_before", "null_pub_seen_before"]
    assert ids(dt.datetime(2026, 10, 20, 10, 0, 0)) == ["pub_before", "pub_after", "null_pub_seen_before"]           # naive = IST, boundary inclusive
    assert ids(dt.date(2026, 10, 10)) == ["pub_before"]                                                              # a date = end of that IST day
    assert ids("2026-12-01T00:00:00+05:30") == ["pub_before", "pub_after", "null_pub_seen_before", "null_pub_seen_after"]   # unstamped never appears
    feedlib.write_jsonl_atomic(tmp_path / "myfeed.jsonl", rows)
    assert [r["id"] for r in feedlib.rows_as_of("myfeed", "2026-10-15T00:00:00+05:30", out_dir=tmp_path)] == ["pub_before", "null_pub_seen_before"]


def test_every_w1_feed_row_is_stamped_and_replay_respects_published_at(tmp_path):
    js = [{"SS_DATE": "01-OCT-2026", "SS_SYMBOL": r["symbol"], "SS_NAME": "x", "SS_QTY": r["quantity"]}
          for r in deals.parse_short_csv(fx_text("deals_short_sample.csv"))]
    deals.run_short(dt.date(2026, 10, 1), dt.date(2026, 10, 5), client=FakeShortClient(json_rows=js), out_dir=tmp_path)
    short = feedlib.read_jsonl(tmp_path / "deals_short.jsonl")
    assert all(PIT_FIELDS <= set(r) for r in short) and all(r["published_at"] is None and r["period_end"] == r["date"] for r in short)
    assert all(r["first_seen_at"] and len(r["content_hash"]) == 40 and "optionType=short_selling" in r["source_url"] for r in short)
    first = {r["symbol"]: r["first_seen_at"] for r in short}
    deals.run_short(dt.date(2026, 10, 1), dt.date(2026, 10, 5), client=FakeShortClient(json_rows=js), out_dir=tmp_path)
    assert {r["symbol"]: r["first_seen_at"] for r in feedlib.read_jsonl(tmp_path / "deals_short.jsonl")} == first       # rerun keeps first sight
    assert feedlib.rows_as_of("deals_short", "2020-01-01", out_dir=tmp_path) == []                                       # nothing known in 2020

    sm = sast.run(dt.date(2026, 10, 1), dt.date(2026, 10, 25), client=FakeSastClient(fx_json("sast_sample.json")), out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "sast.jsonl")
    assert sm["status"] == "OK" and all(PIT_FIELDS <= set(r) and r["isin"] is None for r in rows)
    assert {r["application_no"]: r["published_at"] for r in rows}["158902"] == "2025-11-03T17:44:00+05:30"
    assert all(r["period_end"] == r["txn_to"] and "corporate-sast-reg29" in r["source_url"] for r in rows)
    known = {r["application_no"] for r in feedlib.rows_as_of(rows, "2025-11-05T00:00:00+05:30")}
    assert known == {"158896", "158902"}                                                                                  # 159034 (11-10) and 179527 (2026-10) not yet public


def test_shareholding_rows_keep_as_of_and_submission_separate_and_resolve_isin(tmp_path):
    rows = fx_json("shareholding_master_sample.json")
    xml = (FX / "shareholding_shp_sample.xml").read_bytes()
    shareholding.run(client=FakeShareholdingClient(rows, xml), universe=["RELIANCE"], out_dir=tmp_path,
                     store_path=tmp_path / "s.jsonl", today=dt.date(2026, 10, 31))
    out = {r["quarter_end"]: r for r in feedlib.read_jsonl(tmp_path / "shareholding.jsonl")}
    sep = out["2026-09-30"]
    assert PIT_FIELDS <= set(sep)
    assert sep["period_end"] == sep["quarter_end"] == "2026-09-30"                          # as-of date of the pattern
    assert sep["filed_date"] == "2026-10-21" and sep["published_at"].startswith("2026-10-21T") and sep["published_at"].endswith("+05:30")
    assert sep["source_url"].endswith("_WEB.xml") and sep["isin"] == "INE0AE001013"           # master isin is null for this row: XBRL ISIN fills it
    known = {r["quarter_end"] for r in feedlib.rows_as_of("shareholding", "2026-09-30T23:59:00+05:30", out_dir=tmp_path)}
    assert "2026-09-30" not in known                                                          # the quarter had ended but was not public yet
    assert "2026-09-30" in {r["quarter_end"] for r in feedlib.rows_as_of("shareholding", "2026-10-31T00:00:00+05:30", out_dir=tmp_path)}


def test_results_rows_are_stamped_with_filing_time_and_restamp_is_idempotent(tmp_path):
    s = "has submitted the financial results for the period ended September 30, 2026."
    rec = results_nse._record(_ann("NEW", "2026-10-26T10:00:00", s, seq="9"), results_nse.parse_period_end(s), {})
    assert rec["published_at"] == "2026-10-26T10:00:00+05:30" and rec["period_end"] == "2026-09-30" and rec["source_url"]
    feedlib.write_jsonl_atomic(tmp_path / "results_backfill.jsonl", [rec])
    assert results_nse.restamp_backfill(tmp_path) == 1
    a = feedlib.read_jsonl(tmp_path / "results_backfill.jsonl")[0]
    assert PIT_FIELDS <= set(a) and a["first_seen_at"] and len(a["content_hash"]) == 40
    results_nse.restamp_backfill(tmp_path)
    b = feedlib.read_jsonl(tmp_path / "results_backfill.jsonl")[0]
    assert (b["first_seen_at"], b["content_hash"]) == (a["first_seen_at"], a["content_hash"])
    assert feedlib.rows_as_of([b], "2026-10-26T09:59:59+05:30") == [] and feedlib.rows_as_of([b], "2026-10-26T10:00:00+05:30") == [b]


def test_india_vix_nightly_window_starts_seven_days_before_the_last_stored_session(tmp_path):
    feedlib.write_jsonl_atomic(tmp_path / "india_vix.jsonl", [{"date": "2026-10-27"}, {"date": "2026-10-28"}])
    assert india_vix.default_since(tmp_path) == dt.date(2026, 10, 21)
    feedlib.write_jsonl_atomic(tmp_path / "india_vix.jsonl", [{"date": "2023-11-03"}])
    assert india_vix.default_since(tmp_path) == dt.date(2023, 11, 1), "floored at the coverage start"
    assert india_vix.default_since(tmp_path / "empty") == dt.date(2023, 11, 1), "no stored file = full backfill"


def test_india_vix_explicit_since_overrides_the_nightly_default(tmp_path, monkeypatch):
    feedlib.write_jsonl_atomic(tmp_path / "india_vix.jsonl", [{"date": "2026-10-28"}])
    seen = {}
    monkeypatch.setattr(india_vix, "run", lambda since, until, **kw: seen.update(since=since, until=until) or {"status": "OK"})
    monkeypatch.setattr(india_vix.fl, "print_meta", lambda meta: None)
    monkeypatch.setattr(india_vix.fl, "exit_code", lambda meta: 0)
    india_vix.main(["--out-dir", str(tmp_path), "--since", "2026-01-05", "--until", "2026-10-30"])
    assert seen["since"] == dt.date(2026, 1, 5)
    india_vix.main(["--out-dir", str(tmp_path), "--until", "2026-10-30"])
    assert seen["since"] == dt.date(2026, 10, 21)


def test_index_history_nightly_window_starts_seven_days_before_the_last_stored_session(tmp_path):
    feedlib.write_jsonl_atomic(tmp_path / "index_history.jsonl",
                               [{"index": "NIFTY 50", "date": "2026-10-27"}, {"index": "NIFTY 50", "date": "2026-10-28"}])
    assert index_history.default_since(tmp_path) == dt.date(2026, 10, 21)
    feedlib.write_jsonl_atomic(tmp_path / "index_history.jsonl", [{"index": "NIFTY 50", "date": "2023-11-03"}])
    assert index_history.default_since(tmp_path) == dt.date(2023, 11, 1), "floored at the coverage start"
    assert index_history.default_since(tmp_path / "empty") == dt.date(2023, 11, 1), "no stored file = full backfill"


def test_index_history_explicit_since_overrides_the_nightly_default(tmp_path, monkeypatch):
    feedlib.write_jsonl_atomic(tmp_path / "index_history.jsonl", [{"index": "NIFTY 50", "date": "2026-10-28"}])
    seen = {}
    monkeypatch.setattr(index_history, "run", lambda since, until, **kw: seen.update(since=since, until=until) or {"status": "OK"})
    monkeypatch.setattr(index_history.fl, "print_meta", lambda meta: None)
    monkeypatch.setattr(index_history.fl, "exit_code", lambda meta: 0)
    index_history.main(["--out-dir", str(tmp_path), "--since", "2026-01-05", "--until", "2026-10-30"])
    assert seen["since"] == dt.date(2026, 1, 5)
    index_history.main(["--out-dir", str(tmp_path), "--until", "2026-10-30"])
    assert seen["since"] == dt.date(2026, 10, 21)


def test_index_history_incremental_run_keeps_the_earlier_rows(tmp_path):
    feedlib.write_jsonl_atomic(tmp_path / "index_history.jsonl", [{"index": "NIFTY 50", "date": "2023-11-01", "close": 1.0}])
    payload = json.loads((FX / "index_history_nifty50_oct2026.json").read_text(encoding="utf-8"))

    class Client:
        request_count = 0
        def get_json(self, url, params=None, **kw):
            self.request_count += 1
            return payload

    meta = index_history.run(dt.date(2026, 10, 29), dt.date(2026, 10, 30), client=Client(), out_dir=tmp_path,
                             indices=("NIFTY 50",))
    rows = feedlib.read_jsonl(tmp_path / "index_history.jsonl")
    assert {r["date"] for r in rows if r["date"].startswith("2023-")} == {"2023-11-01"}
    assert {"2026-10-29", "2026-10-30"} <= {r["date"] for r in rows}
    assert meta["row_count"] == len(rows) and meta["asof"] == "2026-10-30"


# ============================================================================= incremental merge regressions
def _ih_payload(pairs):
    return {"data": [{"EOD_INDEX_NAME": "NIFTY 50", "EOD_OPEN_INDEX_VAL": c - 1, "EOD_HIGH_INDEX_VAL": c + 1,
                      "EOD_LOW_INDEX_VAL": c - 1, "EOD_CLOSE_INDEX_VAL": c,
                      "EOD_TIMESTAMP": d.strftime("%d-%b-%Y").upper()} for d, c in pairs]}


def test_index_history_merge_keeps_history_and_refreshes_overlaps(tmp_path):
    start = dt.date(2026, 1, 1)
    seed = [{"index": "NIFTY 50", "date": (start + dt.timedelta(days=i)).isoformat(),
             "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0} for i in range(100)]
    feedlib.write_jsonl_atomic(tmp_path / "index_history.jsonl", seed)
    fresh = [(dt.date(2026, 4, 9), 10.0), (dt.date(2026, 4, 10), 20.0),
             (dt.date(2026, 4, 11), 30.0), (dt.date(2026, 4, 12), 40.0), (dt.date(2026, 4, 13), 50.0)]

    class Client:
        request_count = 0
        def get_json(self, url, params=None, **kw):
            self.request_count += 1
            return _ih_payload(fresh)

    meta = index_history.run(dt.date(2026, 4, 9), dt.date(2026, 4, 13), client=Client(), out_dir=tmp_path,
                             indices=("NIFTY 50",))
    rows = feedlib.read_jsonl(tmp_path / "index_history.jsonl")
    by_date = {r["date"]: r for r in rows}
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert by_date["2026-04-09"]["close"] == 10.0 and by_date["2026-04-10"]["close"] == 20.0
    assert by_date["2026-01-01"]["close"] == 1.0 and "2026-04-08" in by_date


def _deals_csv(rows):
    lines = ['"Date ","Symbol ","Security Name ","Client Name ","Buy / Sell ","Quantity Traded ",'
             '"Trade Price / Wght. Avg. Price ","Remarks "']
    lines += [f'"{d.strftime("%d-%b-%Y").upper()}","{s}","X","TEST CLIENT","BUY","10","{p}","-"' for d, s, p in rows]
    return "\n".join(lines) + "\n"


def test_deals_merge_keeps_old_rows_and_takes_fresh_overlaps(tmp_path, clf):
    start = dt.date(2026, 10, 10) - dt.timedelta(days=99)
    seed = [{"date": (start + dt.timedelta(days=i)).isoformat(), "kind": "BULK", "symbol": f"S{i}",
             "client": "TEST CLIENT", "side": "BUY", "quantity": 10,
             "price": 99.5 if (start + dt.timedelta(days=i)).isoformat() in ("2026-10-09", "2026-10-10") else 1.0,
             "security_name": "OLD", "client_class": "STALE"} for i in range(100)]
    feedlib.write_jsonl_atomic(tmp_path / "deals.jsonl", seed)
    by_date = {r["date"]: r["symbol"] for r in seed}
    fresh = [(dt.date(2026, 10, 9), by_date["2026-10-09"]), (dt.date(2026, 10, 10), by_date["2026-10-10"]),
             (dt.date(2026, 10, 11), "NEW11"), (dt.date(2026, 10, 12), "NEW12"), (dt.date(2026, 10, 13), "NEW13")]
    header = '"Date ","Symbol ","Security Name ","Client Name ","Buy / Sell ","Quantity Traded ","Trade Price / Wght. Avg. Price ","Remarks "\n'
    client = FakeDealsClient(bulk=_deals_csv([(d, s, 99.5) for d, s in fresh]), block=header, snapshot=None)
    meta = deals.run(dt.date(2026, 10, 9), dt.date(2026, 10, 13), client=client, clf=clf, out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "deals.jsonl")
    day9 = [r for r in rows if r["date"] == "2026-10-09"]
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert len(day9) == 1 and day9[0]["security_name"] == "X" and day9[0]["client_class"] != "STALE"
    assert {r["date"] for r in rows if r["date"].startswith("2026-07")}


def test_deals_short_merge_keeps_old_rows_and_takes_fresh_overlaps(tmp_path):
    start = dt.date(2026, 10, 10) - dt.timedelta(days=99)
    seed = [{"date": (start + dt.timedelta(days=i)).isoformat(), "symbol": f"S{i}", "quantity": 10}
            for i in range(100)]
    feedlib.write_jsonl_atomic(tmp_path / "deals_short.jsonl", seed)
    by_date = {r["date"]: r["symbol"] for r in seed}
    fresh = [(dt.date(2026, 10, 9), by_date["2026-10-09"], 99), (dt.date(2026, 10, 10), by_date["2026-10-10"], 98),
             (dt.date(2026, 10, 11), "NEW11", 97), (dt.date(2026, 10, 12), "NEW12", 96),
             (dt.date(2026, 10, 13), "NEW13", 95)]
    csv_text = '"Date ","Symbol ","Security Name ","Quantity "\n' + "".join(
        f'"{d.strftime("%d-%b-%Y").upper()}","{s}","X","{q}"\n' for d, s, q in fresh)
    js = [{"SS_DATE": "13-OCT-2026", "SS_SYMBOL": "NEW13", "SS_NAME": "X", "SS_QTY": 95}]
    meta = deals.run_short(dt.date(2026, 10, 9), dt.date(2026, 10, 13),
                           client=FakeShortClient(csv_text=csv_text, json_rows=js), out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "deals_short.jsonl")
    day9 = [r for r in rows if r["date"] == "2026-10-09"]
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert len(day9) == 1 and day9[0]["quantity"] == 99
    assert {r["date"] for r in rows if r["date"].startswith("2026-07")}


def test_fo_ban_merge_replaces_fetched_sessions_and_keeps_the_rest(tmp_path):
    seed = []
    for i in range(100):
        d = dt.date(2026, 10, 8) - dt.timedelta(days=i)
        sym = "SAIL8" if d == dt.date(2026, 10, 8) else "SAIL7" if d == dt.date(2026, 10, 7) else f"S{i}"
        seed.append({"kind": "BAN", "trade_date": d.isoformat(), "symbol": sym, "seq": 1, "as_of": d.isoformat(),
                     "period_end": d.isoformat(), "published_at": None, "source_url": "old",
                     "first_seen_at": "2026-10-01T00:00:00+05:30", "content_hash": "old"})
    feedlib.write_jsonl_atomic(tmp_path / "fo_ban.jsonl", seed)

    class C:
        def get_bytes(self, url, params=None, **kw):
            m = re.search(r"fo_secban_(\d{8})\.csv", url)
            bodies = {"07102026": "07-OCT-2026", "08102026": "08-OCT-2026", "09102026": "09-OCT-2026",
                      "12102026": "12-OCT-2026", "13102026": "13-OCT-2026"}
            if m and m.group(1) in bodies:
                day = bodies[m.group(1)]
                sym = {"07-OCT-2026": "SAIL7", "08-OCT-2026": "SAIL8", "09-OCT-2026": "NEW9",
                       "12-OCT-2026": "NEW12", "13-OCT-2026": "NEW13"}[day]
                return f"Securities in Ban For Trade Date {day}:\n1,{sym}\n".encode()
            raise FeedFetchError("HTTP 404", url=url, status=404)

    meta = fo_ban.run(dt.date(2026, 10, 7), dt.date(2026, 10, 13), client=C(), out_dir=tmp_path, include_latest=False)
    rows = feedlib.read_jsonl(tmp_path / "fo_ban.jsonl")
    by_day = {r["trade_date"]: r for r in rows}
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert by_day["2026-10-07"]["source_url"].endswith("07102026.csv")
    assert by_day["2026-10-09"]["symbol"] == "NEW9" and "2026-10-06" in by_day


def test_fo_oi_merge_keeps_old_sessions_and_takes_fresh_overlaps(tmp_path):
    seed = []
    for i in range(98):
        d = dt.date(2026, 10, 23) - dt.timedelta(days=i)
        syms = ("RELIANCE", "TCS") if d in (dt.date(2026, 10, 22), dt.date(2026, 10, 23)) else (f"S{i}",)
        seed += [{"date": d.isoformat(), "symbol": s, "fut_oi": 1} for s in syms]
    assert len(seed) == 100
    feedlib.write_jsonl_atomic(tmp_path / "fo_oi.jsonl", seed)
    avail = {dt.date(2026, 10, 21), dt.date(2026, 10, 22), dt.date(2026, 10, 23)}
    meta = fo_oi.run(dt.date(2026, 10, 21), dt.date(2026, 10, 23), client=FakeFoClient(avail), out_dir=tmp_path,
                     explicit_window=True)
    rows = feedlib.read_jsonl(tmp_path / "fo_oi.jsonl")
    assert len(rows) == 102 and meta["rows_fetched_this_run"] == 6 and meta["rows_held"] == 102
    assert {"2026-10-21", "2026-10-22", "2026-10-23"} <= {r["date"] for r in rows}
    assert any(r["date"] == "2026-07-20" for r in rows)


def test_index_events_merge_keeps_old_events_and_refreshes_overlaps(tmp_path, monkeypatch):
    seed = [{"event_pdf": f"ev{i}.pdf", "index": None, "member_action": None, "symbol": None,
             "announce_date": "2026-01-01", "published_at": "2026-01-01T23:59:59+05:30", "as_of": "2026-01-01",
             "source_url": "old"} for i in range(100)]
    feedlib.write_jsonl_atomic(tmp_path / "index_events.jsonl", seed)
    events = [{"event_pdf": f"ev{i}.pdf", "announce_date": (dt.date(2026, 10, 1) + dt.timedelta(days=i)).isoformat(),
               "effective_date": (dt.date(2026, 10, 2) + dt.timedelta(days=i)).isoformat(),
               "event_type": "ADD", "family": "GENERAL", "title": f"T{i}", "index_hint": None,
               "source_url": f"https://x/{i}.pdf"} for i in (0, 1, 100, 101, 102)]
    monkeypatch.setattr(index_events, "parse_listing", lambda text, since, until: (events, 5))
    meta = index_events.run(dt.date(2026, 10, 1), dt.date(2026, 10, 5), out_dir=tmp_path, listing_text="x")
    rows = feedlib.read_jsonl(tmp_path / "index_events.jsonl")
    by_pdf = {r["event_pdf"]: r for r in rows}
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert by_pdf["ev0.pdf"]["source_url"] == "https://x/0.pdf"
    assert "ev99.pdf" in by_pdf


def test_participant_oi_merge_keeps_history_and_takes_fresh_overlaps(tmp_path):
    days = []
    d = dt.date(2026, 10, 13)
    while len(days) < 20:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    seed = [{"participant": p, "date": day.isoformat(), "source_url": "old"}
            for day in days for p in ("client", "dii", "fii", "pro", "total")]
    assert len(seed) == 100
    feedlib.write_jsonl_atomic(tmp_path / "participant_oi.jsonl", seed)

    class C:
        def get_bytes(self, url, params=None, **kw):
            m = re.search(r"fao_participant_oi_(\d{8})\.csv", url)
            if not m:
                raise FeedFetchError("HTTP 404", url=url, status=404)
            day = dt.datetime.strptime(m.group(1), "%d%m%Y").date()
            if not (dt.date(2026, 10, 12) <= day <= dt.date(2026, 10, 16)):
                raise FeedFetchError("HTTP 404", url=url, status=404)
            return fx_text("fao_participant_oi_20261030.csv").replace(
                "Oct 30, 2026", day.strftime("%b %d, %Y")).encode()

    meta = participant_oi.run(dt.date(2026, 10, 12), dt.date(2026, 10, 16), client=C(), out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "participant_oi.jsonl")
    day12 = [r for r in rows if r["date"] == "2026-10-12"]
    assert len(rows) == 115 and meta["rows_fetched_this_run"] == 25 and meta["rows_held"] == 115
    assert len(day12) == 5 and all("12102026" in r["source_url"] for r in day12)
    assert any(r["date"] == "2026-10-09" for r in rows)


def test_sast_merge_keeps_history_and_takes_fresh_overlaps(tmp_path):
    seed = [{"application_no": f"app{i}", "filed_at": f"2026-01-01T00:00:{i % 60:02d}",
             "filed_date": "2026-01-01", "direction": "ACQ", "regulation": "Reg29(1)",
             "is_promoter": False, "pct_inconsistent": False, "lag_days": 1} for i in range(100)]
    feedlib.write_jsonl_atomic(tmp_path / "sast.jsonl", seed)
    apps = ["app0", "app1", "app100", "app101", "app102"]
    payload = {"data": [{"application_no": a, "symbol": f"S{a}", "timestamp": "09-Oct-2026 12:00",
                         "acqSaleType": "Acquisition", "acquirerDate": "08-Oct-2026 to 08-Oct-2026",
                         "totAcqShare": "1", "totAftShare": "1"} for a in apps]}

    class C:
        def get_json(self, url, params=None, **kw):
            return payload

    meta = sast.run(dt.date(2026, 10, 1), dt.date(2026, 10, 25), client=C(), out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "sast.jsonl")
    by_app = {r["application_no"]: r for r in rows}
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert by_app["app0"]["filed_date"] == "2026-10-09" and "app99" in by_app


def test_shareholding_merge_keeps_older_quarters_and_takes_fresh_overlaps(tmp_path):
    newest = ["AAA", "BBB", "CCC", "DDD", "EEE"]
    masters = [{"date": "30-SEP-2026", "symbol": s, "name": f"{s} Ltd", "isin": None,
                "submissionDate": "01-OCT-2026", "broadcastDate": "01-OCT-2026 10:00:00",
                "pr_and_prgrp": "50.0", "public_val": "50.0", "xbrl": f"https://x/{s}.xml",
                "systemDate": "01-OCT-2026 10:00:00"} for s in newest]
    seed = [{"symbol": s, "quarter_end": "2026-09-30", "filed_date": "2026-10-01", "source": "old",
             "first_seen_at": "2026-10-01T00:00:00+05:30", "content_hash": "old"} for s in ("AAA", "BBB")]
    seed += [{"symbol": f"OLD{i}", "quarter_end": "2026-06-30", "filed_date": "2026-08-01", "source": "old",
              "first_seen_at": "2026-08-01T00:00:00+05:30", "content_hash": "old"} for i in range(98)]
    assert len(seed) == 100
    feedlib.write_jsonl_atomic(tmp_path / "shareholding.jsonl", seed)
    xml = (FX / "shareholding_shp_sample.xml").read_bytes()
    meta = shareholding.run(client=FakeShareholdingClient(masters, xml), universe=newest, n_quarters=1,
                            out_dir=tmp_path, store_path=tmp_path / "s.jsonl", today=dt.date(2026, 10, 31))
    rows = feedlib.read_jsonl(tmp_path / "shareholding.jsonl")
    by_key = {(r["symbol"], r["quarter_end"]): r for r in rows}
    assert len(rows) == 103 and meta["rows_fetched_this_run"] == 5 and meta["rows_held"] == 103
    assert by_key[("AAA", "2026-09-30")]["source"] == "xbrl"
    assert ("OLD0", "2026-06-30") in by_key
