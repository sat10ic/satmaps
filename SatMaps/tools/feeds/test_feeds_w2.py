# -*- coding: utf-8 -*-
"""Tests for the EGE W2 feeds: index_history, participant_oi, fiidii_cash, fo_ban, index_events.
Run from SatMaps/:  python -m pytest tools/feeds/test_feeds_w2.py -q
No network: every parser runs on a payload captured live on 2026-10-31 (tools/feeds/fixtures/), every fetch is a fake."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.feeds import feed_registry, feedlib, fiidii_cash, fo_ban, index_events, index_history, participant_oi  # noqa: E402
from tools.feeds.nse_http import FeedFetchError  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures"


def fx(name: str) -> str:
    return (FX / name).read_text(encoding="utf-8")


class FakeResp:
    def __init__(self, status=200, content=b""):
        self.status_code, self.content = status, content


class FakeClient:
    """Stands in for NseClient: `answers` maps a URL substring (or a (url, params) predicate) to a payload or an error."""

    def __init__(self, answers=None, default=None):
        self.answers = answers or {}
        self.default = default
        self.calls = []
        self.request_count = 0
        self.urls_used = []

    def _pick(self, url, params=None):
        for k, v in self.answers.items():
            if k in url or (params and k == params.get("indexType")):
                return v
        if self.default is not None:
            return self.default
        raise FeedFetchError(f"HTTP 404 (not published): {url}", url=url, status=404)

    def get_json(self, url, params=None, **kw):
        self.calls.append((url, dict(params or {})))
        v = self._pick(url, params)
        if isinstance(v, Exception):
            raise v
        return v

    def get_bytes(self, url, params=None, **kw):
        self.calls.append((url, dict(params or {})))
        v = self._pick(url, params)
        if isinstance(v, Exception):
            raise v
        return v if isinstance(v, bytes) else v.encode("utf-8")


# ============================================================================= index_history
def test_index_history_fixture_rows_are_valid_and_named():
    payload = json.loads(fx("index_history_nifty50_oct2026.json"))
    rows, dropped = index_history.parse_index_history(payload, "NIFTY 50")
    assert dropped == 0
    assert len(rows) >= 15
    assert all(r["index"] == "NIFTY 50" and r["served_name"] == "NIFTY 50" for r in rows)
    assert all(r["date"].startswith("2026-10") for r in rows)
    for r in rows:
        assert r["low"] <= r["close"] <= r["high"]
        assert r["as_of"] == r["date"] == r["period_end"]
        assert r["published_at"] is None
        assert r["source_url"].startswith(index_history.URL)


def test_index_history_smallcap_is_served_under_its_own_spelling():
    payload = json.loads(fx("index_history_midcap150_oct2026.json"))
    rows, _ = index_history.parse_index_history(payload, "NIFTY SMALLCAP 250")
    assert rows and all(r["index"] == "NIFTY SMALLCAP 250" for r in rows)


def test_index_history_drops_and_counts_invalid_rows():
    payload = {"data": [
        {"EOD_INDEX_NAME": "NIFTY 50", "EOD_OPEN_INDEX_VAL": 6, "EOD_HIGH_INDEX_VAL": 10, "EOD_LOW_INDEX_VAL": 5,
         "EOD_CLOSE_INDEX_VAL": 7, "EOD_TIMESTAMP": "30-OCT-2026"},
        {"EOD_INDEX_NAME": "NIFTY 50", "EOD_OPEN_INDEX_VAL": 1, "EOD_HIGH_INDEX_VAL": 4, "EOD_LOW_INDEX_VAL": 5,
         "EOD_CLOSE_INDEX_VAL": 7, "EOD_TIMESTAMP": "29-OCT-2026"},          # high < low
        {"EOD_INDEX_NAME": "NIFTY 50", "EOD_OPEN_INDEX_VAL": 9, "EOD_HIGH_INDEX_VAL": 10, "EOD_LOW_INDEX_VAL": 5,
         "EOD_CLOSE_INDEX_VAL": None, "EOD_TIMESTAMP": "28-OCT-2026"},       # no close
    ]}
    rows, dropped = index_history.parse_index_history(payload, "NIFTY 50")
    assert dropped == 2 and [r["date"] for r in rows] == ["2026-10-30"]


def test_index_history_chunks_stay_under_the_365_day_cap_and_cover_the_window(tmp_path):
    client = FakeClient(default=json.loads(fx("index_history_nifty50_oct2026.json")))
    index_history.run(dt.date(2023, 11, 1), dt.date(2026, 10, 31), client=client, out_dir=tmp_path)
    spans = []
    for url, params in client.calls:
        a = dt.datetime.strptime(params["from"], "%d-%m-%Y").date()
        b = dt.datetime.strptime(params["to"], "%d-%m-%Y").date()
        spans.append((params["indexType"], a, b))
    assert {s[0] for s in spans} == set(index_history.INDICES)
    for ix in index_history.INDICES:
        mine = sorted(s for s in spans if s[0] == ix)
        assert mine[0][1] == dt.date(2023, 11, 1) and mine[-1][2] == dt.date(2026, 10, 31)
        assert all((b - a).days + 1 <= 365 for _, a, b in mine)
        assert all(mine[i][2] + dt.timedelta(days=1) == mine[i + 1][1] for i in range(len(mine) - 1))


def test_index_history_requests_csv_form_and_rejects_the_capped_70_row_response(tmp_path):
    client = FakeClient(default=json.loads(fx("index_history_nifty50_oct2026.json")))
    index_history.run(dt.date(2026, 10, 1), dt.date(2026, 10, 31), client=client, out_dir=tmp_path)
    assert all(params.get("csv") == "true" for _, params in client.calls)
    capped = {"data": [{"EOD_INDEX_NAME": "NIFTY 50", "EOD_OPEN_INDEX_VAL": 1, "EOD_HIGH_INDEX_VAL": 2,
                        "EOD_LOW_INDEX_VAL": 1, "EOD_CLOSE_INDEX_VAL": 1.5, "EOD_TIMESTAMP": "01-OCT-2026"}] * 70}
    meta = index_history.run(dt.date(2026, 10, 1), dt.date(2026, 10, 31), client=FakeClient(default=capped),
                             out_dir=tmp_path, indices=("NIFTY 50",))
    assert meta["status"] == feedlib.FAILED and "capped" in meta["reason"]


def test_index_history_run_writes_registry_and_stamps(tmp_path):
    client = FakeClient(default=json.loads(fx("index_history_nifty50_oct2026.json")))
    meta = index_history.run(dt.date(2026, 10, 1), dt.date(2026, 10, 31), client=client, out_dir=tmp_path)
    assert meta["status"] in (feedlib.OK, feedlib.PARTIAL)
    rows = feedlib.read_jsonl(tmp_path / "index_history.jsonl")
    assert rows and all(r.get("first_seen_at") and r.get("content_hash") for r in rows)
    reg = feed_registry.load(tmp_path)
    assert reg["feeds"]["index_history"]["row_count"] == len(rows)


def test_index_history_one_index_down_is_partial(tmp_path):
    ok = json.loads(fx("index_history_nifty50_oct2026.json"))
    client = FakeClient(answers={"NIFTY 500": FeedFetchError("HTTP 503", url="x", status=503)}, default=ok)
    meta = index_history.run(dt.date(2026, 10, 1), dt.date(2026, 10, 31), client=client, out_dir=tmp_path)
    assert meta["status"] == feedlib.PARTIAL and "NIFTY 500" in meta["reason"]


# ============================================================================= participant_oi
def test_participant_csv_parses_all_participants_and_reconciles():
    parsed = participant_oi.parse_participant_csv(fx("fao_participant_oi_20261030.csv"), dt.date(2026, 10, 30))
    assert parsed["title_date"] == dt.date(2026, 10, 30)
    assert [r["participant"] for r in parsed["rows"]] == ["client", "dii", "fii", "pro", "total"]
    assert parsed["sum_mismatches"] == []
    # live 2026-10-30: NSE's own total_short_contracts is one contract below the sum of the four participants
    assert parsed["rounding"] == ["total_short_contracts: parts sum 23115137 vs total 23115136 (+1)"]
    fut = {r["participant"]: r["future_index_long"] for r in parsed["rows"]}
    assert fut == {"client": 246926, "dii": 46993, "fii": 34437, "pro": 32979, "total": 361335}
    assert all(r["as_of"] == "2026-10-30" and r["published_at"] is None for r in parsed["rows"])


def test_participant_csv_header_keys_are_normalised():
    parsed = participant_oi.parse_participant_csv(fx("fao_participant_oi_20261030.csv"), dt.date(2026, 10, 30))
    keys = set(parsed["rows"][0]) - {"participant", "date", "as_of", "period_end", "published_at", "source_url"}
    assert {"future_stock_short", "option_stock_put_short", "total_long_contracts", "total_short_contracts"} <= keys


def test_participant_csv_2023_layout_without_space_in_title_still_parses():
    parsed = participant_oi.parse_participant_csv(fx("fao_participant_oi_20231101.csv"), dt.date(2023, 11, 1))
    assert parsed["title_date"] == dt.date(2023, 11, 1) and parsed["rows"]


def test_participant_csv_that_does_not_add_up_is_reported():
    bad = fx("fao_participant_oi_20261030.csv").replace("246926", "246930", 1)      # 4 contracts off: beyond rounding
    parsed = participant_oi.parse_participant_csv(bad, dt.date(2026, 10, 30))
    assert parsed["sum_mismatches"] and "future_index_long" in parsed["sum_mismatches"][0]


def test_participant_one_contract_rounding_is_not_a_mismatch():
    bad = fx("fao_participant_oi_20261030.csv").replace("246926", "246927", 1)      # 1 contract off: rounding note only
    parsed = participant_oi.parse_participant_csv(bad, dt.date(2026, 10, 30))
    assert not any("future_index_long" in m for m in parsed["sum_mismatches"])


def test_participant_csv_wrong_layout_fails_closed():
    with pytest.raises(FeedFetchError):
        participant_oi.parse_participant_csv("<html>bot wall</html>\n<p>x</p>\n<p>y</p>", dt.date(2026, 10, 30))


def test_participant_run_skips_weekends_and_404_holidays(tmp_path):
    body = fx("fao_participant_oi_20261030.csv").encode("utf-8")
    client = FakeClient(answers={"30102026": body})          # 29-10 is a 404 (holiday); weekends are never requested
    meta = participant_oi.run(dt.date(2026, 10, 29), dt.date(2026, 11, 1), client=client, out_dir=tmp_path)
    requested = [u for u, _ in client.calls]
    assert len(requested) == 2 and all("fao_participant_oi_" in u for u in requested)
    assert meta["status"] == feedlib.OK and meta["row_count"] == 5 and meta["asof"] == "2026-10-30"
    assert meta["no_file_days"] == 1 and meta["weekdays_checked"] == 2


def test_participant_run_no_files_at_all_is_failed(tmp_path):
    client = FakeClient(default=None)                         # everything 404
    meta = participant_oi.run(dt.date(2026, 10, 29), dt.date(2026, 10, 30), client=client, out_dir=tmp_path)
    assert meta["status"] == feedlib.FAILED and meta["row_count"] == 0
    assert not (tmp_path / "participant_oi.jsonl").exists()


def test_participant_default_since_is_incremental_and_floored(tmp_path):
    assert participant_oi.default_since(tmp_path) == participant_oi.DEFAULT_SINCE
    feedlib.write_jsonl_atomic(tmp_path / "participant_oi.jsonl", [{"date": "2026-10-30", "participant": "fii"}])
    assert participant_oi.default_since(tmp_path) == dt.date(2026, 10, 23)
    feedlib.write_jsonl_atomic(tmp_path / "participant_oi.jsonl", [{"date": "2025-11-02", "participant": "fii"}])
    assert participant_oi.default_since(tmp_path) == participant_oi.DEFAULT_SINCE


# ============================================================================= fiidii_cash
def test_fiidii_fixture_maps_categories_and_reconciles():
    rows, problems = fiidii_cash.parse_fiidii(json.loads(fx("fiidii_trade_react.json")))
    assert problems == []
    assert {r["category"] for r in rows} == {"FII", "DII"}
    dii = next(r for r in rows if r["category"] == "DII")
    assert dii["date"] == "2026-10-30" and dii["net_cr"] == -817.51 and dii["buy_cr"] == 16643.55


def test_fiidii_bad_net_is_dropped_and_reported():
    payload = [{"category": "DII", "date": "30-Oct-2026", "buyValue": "10", "sellValue": "4", "netValue": "1"}]
    rows, problems = fiidii_cash.parse_fiidii(payload)
    assert rows == [] and problems and "buy-sell" in problems[0]


def test_fiidii_accumulates_sessions_across_runs_and_is_partial(tmp_path):
    day1 = json.loads(fx("fiidii_trade_react.json"))
    meta1 = fiidii_cash.run(dt.date(2000, 1, 1), dt.date(2026, 10, 31), client=FakeClient(default=day1), out_dir=tmp_path)
    assert meta1["status"] == feedlib.PARTIAL and meta1["row_count"] == 2
    day2 = [dict(r, date="31-Oct-2026") for r in day1]
    meta2 = fiidii_cash.run(dt.date(2000, 1, 1), dt.date(2026, 10, 31), client=FakeClient(default=day2), out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "fiidii_cash.jsonl")
    assert meta2["row_count"] == 4 and sorted({r["date"] for r in rows}) == ["2026-10-30", "2026-10-31"]
    assert meta2["sessions_held"] == 2 and meta2["latest_session"] == "2026-10-31"


def test_fiidii_fetch_failure_keeps_previous_rows(tmp_path):
    day1 = json.loads(fx("fiidii_trade_react.json"))
    fiidii_cash.run(dt.date(2000, 1, 1), dt.date(2026, 10, 31), client=FakeClient(default=day1), out_dir=tmp_path)
    meta = fiidii_cash.run(dt.date(2000, 1, 1), dt.date(2026, 10, 31),
                           client=FakeClient(default=FeedFetchError("HTTP 403", url="x", status=403)), out_dir=tmp_path)
    assert meta["status"] == feedlib.PARTIAL and meta["row_count"] == 2
    assert len(feedlib.read_jsonl(tmp_path / "fiidii_cash.jsonl")) == 2


# ============================================================================= fo_ban
def test_fo_ban_parses_symbols_nil_and_2024_layout():
    a = fo_ban.parse_ban_csv(fx("fo_secban_20261029.csv"))
    assert a["trade_date"] == dt.date(2026, 10, 29) and a["symbols"] == ["KAYNES", "SAIL"] and not a["nil"]
    nil = fo_ban.parse_ban_csv(fx("fo_secban_20251103_nil.csv"))
    assert nil["nil"] and nil["symbols"] == [] and nil["trade_date"] == dt.date(2025, 11, 3)
    old = fo_ban.parse_ban_csv(fx("fo_secban_20240102.csv"))
    assert old["symbols"] == ["BALRAMCHIN", "HINDCOPPER"]


def test_fo_ban_unreadable_header_fails_closed():
    with pytest.raises(FeedFetchError):
        fo_ban.parse_ban_csv("<html>blocked</html>")


def test_fo_ban_run_writes_ban_and_no_ban_rows_and_skips_404(tmp_path):
    answers = {"29102026": fx("fo_secban_20261029.csv").encode(), "03112025": fx("fo_secban_20251103_nil.csv").encode()}
    client = FakeClient(answers=answers, default=None)
    meta = fo_ban.run(dt.date(2026, 10, 29), dt.date(2026, 10, 30), client=client, out_dir=tmp_path, include_latest=False)
    rows = feedlib.read_jsonl(tmp_path / "fo_ban.jsonl")
    assert [r["symbol"] for r in rows] == ["KAYNES", "SAIL"]
    assert meta["no_file_days"] == 1 and meta["status"] == feedlib.OK


def test_fo_ban_nil_day_is_a_marker_row(tmp_path):
    client = FakeClient(answers={"03112025": fx("fo_secban_20251103_nil.csv").encode()})
    meta = fo_ban.run(dt.date(2025, 11, 3), dt.date(2025, 11, 3), client=client, out_dir=tmp_path, include_latest=False)
    rows = feedlib.read_jsonl(tmp_path / "fo_ban.jsonl")
    assert len(rows) == 1 and rows[0]["kind"] == "NO_BAN" and rows[0]["symbol"] is None
    assert meta["row_count"] == 1


def test_fo_ban_header_date_mismatch_is_skipped_not_guessed(tmp_path):
    client = FakeClient(answers={"30102026": fx("fo_secban_20261029.csv").encode()})   # the 29-10 body served for 30-10
    meta = fo_ban.run(dt.date(2026, 10, 30), dt.date(2026, 10, 30), client=client, out_dir=tmp_path, include_latest=False)
    assert meta["status"] == feedlib.FAILED and "header date differs" in meta["reason"]


def test_fo_ban_latest_file_only_counts_as_next_session(tmp_path, monkeypatch):
    latest = b"Securities in Ban For Trade Date 02-NOV-2026:\n1,SAIL\n"
    monkeypatch.setattr(fo_ban.fl, "today_ist", lambda: dt.date(2026, 11, 1))   # the latest file is the NEXT session
    client = FakeClient(answers={fo_ban.LATEST_URL: latest, "29102026": fx("fo_secban_20261029.csv").encode()})
    fo_ban.run(dt.date(2026, 10, 29), dt.date(2026, 10, 29), client=client, out_dir=tmp_path)
    rows = feedlib.read_jsonl(tmp_path / "fo_ban.jsonl")
    dates = {r["trade_date"] for r in rows}
    assert "2026-11-02" in dates and "2026-10-29" in dates


# ============================================================================= index_events
LISTING = fx("niftyindices_press_release_sample.html")


def test_index_events_listing_fixture_titles_dates_and_types():
    events, seen = index_events.parse_listing(LISTING, dt.date(2023, 11, 1), dt.date(2026, 10, 31))
    assert seen == 8
    smesh = next(e for e in events if e["event_pdf"] == "ind_prs29102026.pdf")
    assert smesh["event_type"] == "DROP" and smesh["family"] == "SME"
    assert smesh["announce_date"] == "2026-10-29" and smesh["effective_date"] == "2026-11-05"
    assert smesh["source_url"] == "https://www.niftyindices.com/Press_Release/ind_prs29102026.pdf"
    ipo = next(e for e in events if e["event_pdf"] == "ind_prs29102026_1.pdf")
    assert ipo["event_type"] == "ADD" and ipo["family"] == "IPO" and ipo["index_hint"] == "Nifty IPO"
    tri = next(e for e in events if e["event_pdf"] == "ind_prs28102026.pdf")
    assert tri["effective_date"] == "2026-10-30" and tri["event_type"] == "DROP"


def test_index_events_window_filters_by_announce_date():
    events, _ = index_events.parse_listing(LISTING, dt.date(2026, 10, 29), dt.date(2026, 10, 29))
    assert {e["announce_date"] for e in events} == {"2026-10-29"}


def test_index_events_titles_classify():
    assert index_events.event_type("Replacements in indices w.e.f. October 30, 2026") == "REPLACE"
    assert index_events.event_type("Changes in Nifty Fixed Income indices w.e.f. October 30, 2026") == "CHANGE"
    assert index_events.family("Changes in Nifty Fixed Income indices") == "FIXED_INCOME"
    assert index_events.family("Replacements in indices w.e.f. October 30, 2026") == "GENERAL"
    assert index_events.index_hint("Replacements in indices w.e.f. October 30, 2026") is None


def test_index_events_seed_explodes_members_and_keeps_unseeded_as_null(tmp_path):
    seed = tmp_path / "seed.csv"
    seed.write_text(
        "event_pdf,index,member_action,symbol,company,read_from,note\n"
        "ind_prs28102026.pdf,NIFTY MICROCAP 250,DROP,TRIVENIPT,Triveni Power Transmission Ltd.,"
        "https://www.niftyindices.com/Press_Release/ind_prs28102026.pdf,\n"
        "ind_prs28102026.pdf,NIFTY SMALLCAP 500,DROP,TRIVENIPT,Triveni Power Transmission Ltd.,"
        "https://www.niftyindices.com/Press_Release/ind_prs28102026.pdf,\n"
        "ind_prs99999999.pdf,NIFTY 50,ADD,ABC,Orphan,https://x/y.pdf,\n"
        ",NIFTY 50,ADD,,missing fields,,\n", encoding="utf-8")
    seed_rows, problems = index_events.load_seed(seed)
    assert len(seed_rows) == 3 and len(problems) == 1
    events, _ = index_events.parse_listing(LISTING, dt.date(2023, 11, 1), dt.date(2026, 10, 31))
    rows, orphans = index_events.merge(events, seed_rows)
    tri = [r for r in rows if r["event_pdf"] == "ind_prs28102026.pdf"]
    assert sorted(r["index"] for r in tri) == ["NIFTY MICROCAP 250", "NIFTY SMALLCAP 500"]
    assert all(r["symbol"] == "TRIVENIPT" and r["published_at"].startswith("2026-10-28T23:59:59") for r in tri)
    assert orphans == 1
    unseeded = [r for r in rows if r["symbol"] is None]
    assert unseeded and all(r["published_at"] for r in unseeded)


def test_index_events_listing_bot_wall_and_non_200_fail_closed():
    with pytest.raises(FeedFetchError):
        index_events.fetch_listing(get=lambda: (403, "forbidden"))
    with pytest.raises(FeedFetchError):
        index_events.fetch_listing(get=lambda: (200, "<html>Just a moment...</html>"))
    with pytest.raises(FeedFetchError):
        index_events.fetch_listing(get=lambda: (200, "<html>no items here</html>"))


def test_index_events_run_is_partial_with_seed_and_fails_without_listing(tmp_path, monkeypatch):
    rows_ok = index_events.run(dt.date(2023, 11, 1), dt.date(2026, 10, 31), out_dir=tmp_path, listing_text=LISTING)
    assert rows_ok["status"] == feedlib.PARTIAL and rows_ok["row_count"] == 8
    assert "PDF-only" in rows_ok["reason"]
    def blocked(get=None):
        raise FeedFetchError("HTTP 403", url="x", status=403)

    monkeypatch.setattr(index_events, "fetch_listing", blocked)
    meta = index_events.run(dt.date(2023, 11, 1), dt.date(2026, 10, 31), out_dir=tmp_path / "b")
    assert meta["status"] == feedlib.FAILED


# ============================================================================= registry
W2 = ["index_history", "participant_oi", "fiidii_cash", "fo_ban", "index_events"]


CONSUMED_BY_MARKET_STATE = {"index_history", "fiidii_cash"}


def test_w2_feeds_are_registered_with_lag_and_data_file_and_only_unconsumed_ones_are_optional():
    for name in W2:
        spec = feed_registry.FEED_SPECS[name]
        assert spec.get("optional", False) is (name not in CONSUMED_BY_MARKET_STATE)
        assert spec["max_lag_days"] >= 4
        assert spec["data_file"] == f"{name}.jsonl" and spec["meta_file"] == f"{name}.meta.json"


def test_w2_missing_or_failed_feeds_report_consumed_inputs_as_errors(tmp_path):
    reg = {"feeds": {}}
    problems = feed_registry.evaluate(reg, today=dt.date(2026, 11, 1), required=W2)
    sev = {p["feed"]: p["severity"] for p in problems}
    assert sev["index_history"] == "error" and sev["fiidii_cash"] == "error"
    assert all(sev[name] == "warning" for name in ("participant_oi", "fo_ban", "index_events"))
    assert not any("optional EGE feed" in p["detail"] for p in problems if p["feed"] in CONSUMED_BY_MARKET_STATE)


# ============================================================================= EGE_W2 Safety Feeds
from tools.feeds import price_bands, corp_actions, fno_symbols_feed
from web.tools import surveillance_gate as sg


def test_price_bands_parse_csv_and_circuit_detection():
    sample_csv = """Symbol,Series,Security Name,Band,Lower Price Band,Upper Price Band
RELIANCE,EQ,Reliance Industries Limited,No Band,0,0
TCS,EQ,Tata Consultancy Services,20,3200.00,4800.00
SMALLCO,EQ,Smallcap Ltd,5,95.00,105.00
BADSYM$%^,EQ,Invalid,2,10.00,20.00
"""
    rows, dropped = price_bands.parse_price_bands(sample_csv)
    assert dropped == 1
    assert len(rows) == 3
    sym_map = {r["symbol"]: r for r in rows}
    assert sym_map["RELIANCE"]["band"] is None and sym_map["RELIANCE"]["band_str"] == "No Band"
    assert sym_map["TCS"]["band"] == 20.0 and sym_map["TCS"]["band_str"] == "20%"
    assert sym_map["SMALLCO"]["band"] == 5.0 and sym_map["SMALLCO"]["band_str"] == "5%"

    # Circuit lock checks
    up_lock = price_bands.check_circuit_lock("SMALLCO", high=105.0, low=100.0, close=105.0, prev_close=100.0, band_pct=5.0)
    assert up_lock["locked"] is True and up_lock["direction"] == "UPPER"

    dn_lock = price_bands.check_circuit_lock("SMALLCO", high=98.0, low=95.0, close=95.0, prev_close=100.0, band_pct=5.0)
    assert dn_lock["locked"] is True and dn_lock["direction"] == "LOWER" and dn_lock.get("unsellable") is True

    normal = price_bands.check_circuit_lock("SMALLCO", high=102.0, low=98.0, close=101.0, prev_close=100.0, band_pct=5.0)
    assert normal["locked"] is False


def test_price_bands_run_with_fake_client(tmp_path):
    sample_csv = "Symbol,Series,Band\nINFY,EQ,20\nTITAN,EQ,No Band\n"
    client = FakeClient(default=sample_csv)
    meta = price_bands.run(client=client, out_dir=tmp_path)
    assert meta["status"] == feedlib.OK
    assert meta["row_count"] == 2
    assert (tmp_path / "price_bands.jsonl").exists()
    # audit m2: every written row carries a point-in-time first_seen_at (rows_as_of needs it)
    assert all(r.get("first_seen_at") for r in feedlib.read_jsonl(tmp_path / "price_bands.jsonl"))


def test_corp_actions_parse_and_quarantine():
    sample_json = [
        {"symbol": "SPLITCO", "subject": "Face Value Split From Rs 10 To Rs 2", "exDate": "28-Oct-2026"},
        {"symbol": "BONUSCO", "subject": "Bonus issue 1:1", "exDate": "29-Oct-2026"},
        {"symbol": "DIVCO", "subject": "Interim Dividend Rs 5", "exDate": "30-Oct-2026"},
        {"symbol": "BADSYM#@", "subject": "Dividend", "exDate": "30-Oct-2026"}
    ]
    rows, dropped = corp_actions.parse_corp_actions(sample_json)
    assert dropped == 1
    assert len(rows) == 3
    s_map = {r["symbol"]: r for r in rows}
    assert s_map["SPLITCO"]["action_type"] == "SPLIT"
    assert s_map["SPLITCO"]["factor"] == 0.2
    assert s_map["BONUSCO"]["action_type"] == "BONUS"
    assert s_map["BONUSCO"]["factor"] == 0.5
    assert s_map["DIVCO"]["action_type"] == "DIVIDEND"

    # Quarantine test: on or adjacent to ex-date
    q_yes, reason_yes = corp_actions.is_quarantined_ex_date("SPLITCO", "2026-10-28", rows, window_days=1)
    assert q_yes is True and "SPLIT" in reason_yes
    q_adj, _ = corp_actions.is_quarantined_ex_date("SPLITCO", "2026-10-29", rows, window_days=1)
    assert q_adj is True
    q_no, _ = corp_actions.is_quarantined_ex_date("SPLITCO", "2026-11-15", rows, window_days=1)
    assert q_no is False


def test_corp_actions_run_with_fake_client(tmp_path):
    sample_json = [{"symbol": "INFY", "subject": "Special Dividend", "exDate": "28-Oct-2026"}]
    client = FakeClient(default=sample_json)
    meta = corp_actions.run(client=client, out_dir=tmp_path)
    assert meta["status"] == feedlib.OK
    assert meta["row_count"] == 1
    assert (tmp_path / "corp_actions.jsonl").exists()
    assert all(r.get("first_seen_at") for r in feedlib.read_jsonl(tmp_path / "corp_actions.jsonl"))   # audit m2


def test_fno_symbols_parse_and_run(tmp_path):
    sample_csv = """Market Lots
1,NIFTY,50
2,BANKNIFTY,15
3,RELIANCE,250
4,TCS,175
5,INFY,400
"""
    syms = fno_symbols_feed.parse_fno_symbols(sample_csv)
    assert syms == ["INFY", "RELIANCE", "TCS"]

    out_file = tmp_path / "fno_symbols.json"
    client = FakeClient(default=sample_csv.encode("utf-8"))
    meta = fno_symbols_feed.run(client=client, out_dir=tmp_path, target_json=out_file)
    assert meta["status"] == feedlib.OK
    assert meta["row_count"] == 3
    assert out_file.exists()
    assert json.loads(out_file.read_text(encoding="utf-8")) == ["INFY", "RELIANCE", "TCS"]
    # audit m1: the refresh also keeps its membership as a dated snapshot (auction.fno_symbols() unions these)
    snaps = list(tmp_path.glob("fno_symbols_*.json"))
    assert len(snaps) == 1 and json.loads(snaps[0].read_text(encoding="utf-8")) == ["INFY", "RELIANCE", "TCS"]


def test_surveillance_gate_staleness_and_size_caps():
    # 1. Staleness check
    doc_fresh = {"asof": "2026-10-25"}
    check1 = sg.check_surveillance_staleness(doc_fresh, as_of="2026-10-26", max_age_days=5)
    assert check1["stale"] is False and check1["age_days"] == 1

    doc_old = {"asof": "2026-10-10"}
    check2 = sg.check_surveillance_staleness(doc_old, as_of="2026-10-26", max_age_days=5)
    assert check2["stale"] is True and check2["age_days"] == 16 and "days old" in check2["reason"]

    assert sg.check_surveillance_staleness(None)["stale"] is True

    # 2. Size cap rules
    fno = frozenset(["RELIANCE", "TCS"])
    # GSM or ASM2+ are hard blocked (size 0.0)
    assert sg.surveillance_size_cap("XYZ", hazards=["GSM"], fno_symbols=fno) == 0.0
    assert sg.surveillance_size_cap("XYZ", hazards=["ASM2"], fno_symbols=fno) == 0.0
    assert sg.surveillance_size_cap("XYZ", stage_num=3, fno_symbols=fno) == 0.0

    # ASM1 on cash-only stock receives 0.5x cap
    assert sg.surveillance_size_cap("CASHONLY", hazards=["ASM1"], fno_symbols=fno) == 0.5
    assert sg.surveillance_size_cap("CASHONLY", stage_num=1, fno_symbols=fno) == 0.5

    # ASM1 on F&O stock is 1.0 (derivative margin rule handles it)
    assert sg.surveillance_size_cap("RELIANCE", hazards=["ASM1"], fno_symbols=fno) == 1.0
    assert sg.surveillance_size_cap("RELIANCE", stage_num=1, fno_symbols=fno) == 1.0

    # Clean stock is 1.0
    assert sg.surveillance_size_cap("TCS", hazards=[], fno_symbols=fno) == 1.0


def test_safety_w2_feeds_are_registered():
    safety_feeds = ["price_bands", "corp_actions", "fno_symbols", "surveillance"]
    for name in safety_feeds:
        spec = feed_registry.FEED_SPECS[name]
        assert spec["optional"] is True
        assert spec["max_lag_days"] >= 4
        assert "data_file" in spec and "meta_file" in spec
