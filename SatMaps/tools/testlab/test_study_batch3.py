"""Unit tests for study_batch3.py (synthetic data and temp files only; conftest forbids the real market-data loaders)."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study_batch2 as B2  # noqa: E402
import study_batch3 as S3  # noqa: E402


def weekdays(start: str, n: int) -> list[str]:
    d = dt.date.fromisoformat(start)
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


# ---------------------------------------------------------------------------- declarations
def test_cells_unique_split_and_no_f15():
    cells = S3.declared_cells3()
    ids = [c["cell_id"] for c in cells]
    assert len(ids) == len(set(ids))
    fams_disc = {c["family"] for c in cells if c["section"] == "discovery"}
    fams_lock = {c["family"] for c in cells if c["section"] == "locked_exploratory"}
    assert fams_disc == {"F14", "F07"}
    assert fams_lock == {"F09"}
    assert "F15" not in {c["family"] for c in cells}
    assert all(c["entry"] == "E2" for c in cells if c["family"] == "F14")
    assert {c["entry"] for c in cells if c["family"] == "F07"} == {"E1", "E2"}
    assert {c["exit"] for c in cells if c["section"] == "locked_exploratory"} == set(S3.F09_EXITS)


def test_windows_keep_locked_year_out_of_discovery():
    assert S3.DISC_END < S3.LOCK_START
    assert S3.DISC_START == "2023-11-01" and S3.DISC_END == "2025-10-31"
    assert S3.LOCK_START == "2025-11-01" and S3.LOCK_END == "2026-10-27"


def test_verdict_labels_are_restricted_and_never_proven():
    res = {}
    cells = [dict(cell_id=f"c{i}", kind="trade", family="F14", arm="a", entry="E2", exit="HOLD1", stop="SC", section="discovery") for i in range(3)]
    res["c0"] = dict(n_filled=100, sessions=60, mean_net_R=0.2, net_R_ci95=[0.05, 0.3], q_abs=0.01, mean_by_half=[0.1, 0.2],
                     lift_R_ci95=[0.01, 0.2], lift_R=0.1, q_lift=0.01, lift_by_half=[0.1, 0.1], lift_ADR_ci95=[0.01, 0.1], p_abs=0.001, p_lift=0.001,
                     mean_net_ADR=0.1, net_ADR_ci95=[0.0, 0.2], power="OK")
    res["c1"] = dict(status="TOO_FEW", p_abs=1.0, p_lift=1.0)
    res["c2"] = dict(status="NO_SIGNALS", n_filled=0, p_abs=1.0, p_lift=1.0)
    B2.finalize_section(res, cells)
    labels = {res[c]["verdict"] for c in ("c0", "c1", "c2")}
    assert labels <= {"PROFITABLE AFTER COSTS", "LIFT ONLY", "NO EDGE SEEN"}
    assert "PROVEN" not in json.dumps(res)


# ---------------------------------------------------------------------------- stops
def test_native_stop_clipped_to_1p25_1p5_adr():
    ref = np.array([100.0, 100.0, 100.0, 100.0])
    adr = np.array([2.0, 2.0, 2.0, 2.0])
    floor = np.array([99.9, 90.0, np.nan, 98.0])            # tight low, wide low, no native reference, in-band low (2.0 ADR away? 98 -> 2 = 1.0 ADR)
    stop = S3.stop_levels3("NAT", ref, np.zeros(4), floor, adr)
    dist = (ref - stop) / adr
    assert dist[0] == pytest.approx(S3.NAT_LO)               # tight native low widened to 1.25 ADR
    assert dist[1] == pytest.approx(S3.NAT_HI)               # far low capped at 1.5 ADR
    assert dist[2] == pytest.approx(S3.NAT_HI)               # no reference: 1.5 ADR cap
    assert dist[3] == pytest.approx(S3.NAT_LO)               # 1.0 ADR away widened to 1.25 ADR
    assert (dist >= S3.NAT_LO - 1e-12).all() and (dist <= S3.NAT_HI + 1e-12).all()


def test_structural_stop_is_batch2_clip_and_never_inside_1p25_adr():
    ref = np.array([100.0, 100.0])
    adr = np.array([2.0, 2.0])
    low = np.array([99.9, 80.0])                              # 0.1 away and 20 away
    st3 = S3.stop_levels3("SC", ref, low, np.full(2, np.nan), adr)
    st2 = B2.stop_levels("SC", ref, low, np.full(2, np.nan), adr)
    assert np.allclose(st3, st2)
    dist = (ref - st3) / adr
    assert (dist >= S3.SC_LO - 1e-12).all() and (dist <= S3.SC_HI + 1e-12).all()


# ---------------------------------------------------------------------------- F09 dates and admission
def test_parse_meeting_date_uses_held_on_phrase_only():
    subj = ("Pursuant to Regulation 29 ... the Meeting of the Board ... will be held on 15th January, 2026 (Thursday), to consider the "
            "Unaudited Financial Results for the quarter ended on 31st December, 2025.")
    assert S3.parse_meeting_date(subj) == "2026-01-15"
    assert S3.parse_meeting_date("Financial results for the quarter ended on 31st December, 2025") is None
    assert S3.parse_meeting_date("will be held on 31st February, 2026") is None


def _ann_file(tmp_path: Path, rows: list[dict]) -> Path:
    p = tmp_path / "announcements.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return p


def _bm(sym: str, ts: str, held: str | None, subject_extra: str = "Financial Results") -> dict:
    subj = f"{subject_extra}" if held is None else f"{subject_extra}: meeting will be held on {held}, to consider results"
    return dict(kind="BOARD_MEETING", symbol=sym, ts=ts, subject=subj)


def test_results_event_admitted_only_when_intimation_precedes_entry_open(tmp_path):
    dates = weekdays("2026-01-01", 40)
    k = dates.index("2026-01-15")                              # results day
    e_open = dates[k - 4]                                      # entry = open of d-4 (2026-01-09)
    rows = [
        _bm("GOOD", f"{dates[k - 5]}T16:00:00", "15th January, 2026"),        # after the close of d-5: entry open of d-4 is later -> admitted
        _bm("LATE", f"{e_open}T10:00:00", "15th January, 2026"),              # after the open of d-4 -> too late
        _bm("DUP", f"{dates[k - 7]}T11:00:00", "15th January, 2026"),        # earliest of two intimations -> admitted
        _bm("DUP", f"{dates[k - 2]}T11:00:00", "15th January, 2026"),        # later duplicate: dropped
        _bm("NODATE", f"{dates[k - 6]}T11:00:00", None),                      # no held-on date: skipped
        _bm("NOTRES", f"{dates[k - 6]}T11:00:00", "15th January, 2026", subject_extra="Fund Raising"),   # not a results meeting
    ]
    p = _ann_file(tmp_path, rows)
    syms = ["GOOD", "LATE", "DUP", "NODATE", "NOTRES"]
    ev, cov = S3.load_results_intimations(dates, syms, path=p)
    names = sorted(e["symbol"] for e in ev)
    assert names == ["DUP", "GOOD"]
    good = [e for e in ev if e["symbol"] == "GOOD"][0]
    assert good["t"] == k - 5                                  # signal = close of d-5, E2 entry = open of d-4
    assert cov["too_late"] == 1 and cov["dedupe_dropped"] == 1 and cov["admissible"] == 2


def test_results_backfill_rule_admits_nothing_when_published_on_filing_day(tmp_path):
    dates = weekdays("2026-01-01", 40)
    k = dates.index("2026-01-15")
    fd = dates[k]
    rows = [dict(filing_day=fd, published_at=f"{fd}T14:00:00+05:30"),                  # filed on the day: never known before entry
            dict(filing_day=fd, published_at=f"{dates[k - 10]}T10:00:00+05:30")]         # a row published 10 sessions earlier (synthetic)
    p = tmp_path / "rb.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out = S3.results_backfill_check(dates, path=p)
    assert out["rows"] == 2 and out["published_eq_filing_day"] == 1 and out["admissible"] == 1


# ---------------------------------------------------------------------------- F14 and F07 event definitions (synthetic)
def _ctx_for_f14(T=12, N=1):
    z = np.zeros((T, N))
    pool = np.ones((T, N), dtype=bool)
    F = dict(pool=pool, dvz=np.full((T, N), np.nan), tz=np.full((T, N), np.nan), ret_adr=np.zeros((T, N)), coil3=np.full((T, N), 9.0),
             nr7=np.zeros((T, N), dtype=bool), inside=np.zeros((T, N), dtype=bool))
    return dict(F=F, D=dict(l=z + 100.0), T=T, N=N)


def test_f14_single_day_and_persistence_arms():
    ctx = _ctx_for_f14()
    F = ctx["F"]
    F["dvz"][:, 0] = 0.0
    F["tz"][:, 0] = 0.0
    for t in (5, 8):                                           # two spike-muted sessions, 3 apart
        F["dvz"][t, 0] = 3.0
        F["tz"][t, 0] = 1.5
    m = S3.f14_masks(ctx)
    assert m["F14_A1_SINGLE"][5, 0] and m["F14_A1_SINGLE"][8, 0]
    assert not m["F14_A2_PERSIST5"][5, 0]                      # the first spike has no companion yet
    assert m["F14_A2_PERSIST5"][8, 0]                          # second spike inside 5 sessions -> persistence
    assert not m["F14_A3_SPIKE_COIL"].any()


def test_f14_needs_finite_delivery_z_and_muted_price():
    ctx = _ctx_for_f14()
    F = ctx["F"]
    F["tz"][:, 0] = 2.0
    F["dvz"][:, 0] = np.nan                                    # no DELIV_QTY: fails closed
    assert not S3.f14_masks(ctx)["F14_A1_SINGLE"].any()
    F["dvz"][:, 0] = 3.0
    F["ret_adr"][4, 0] = 0.8                                   # not muted
    m = S3.f14_masks(ctx)["F14_A1_SINGLE"][:, 0]
    assert m[3] and not m[4]


def test_f07_first_burst_dial():
    T, N = 40, 1
    c = np.full((T, N), 100.0)
    v = np.full((T, N), 1000.0)
    avg = np.full((T, N), 100.0)
    h = c + 0.5
    l = c - 0.5
    o = c.copy()
    c[10, 0] = 105.0
    v[10, 0] = 5000.0
    h[10, 0] = 105.0                                           # close at high
    c[15, 0] = 106.0                                           # second 4%+ burst within 20 sessions (vs 105 prior close: ~1%, need fix)
    c[15, 0] = 105.0 * 1.05
    v[15, 0] = 6000.0
    h[15, 0] = c[15, 0]
    c[30, 0] = 100.0
    c[31, 0] = 105.0 * 1.04 * 1.0
    v[31, 0] = 9000.0
    h[31, 0] = c[31, 0] + 0.1
    D = dict(v=v, c=c, avg=np.minimum(avg, c), l=l, h=h)
    ret = np.full((T, N), np.nan)
    ret[1:] = (c[1:] / c[:-1] - 1.0) * 100.0
    rng = np.where(h > l, h - l, np.nan)
    dcr = (c - l) / rng
    F = dict(pool=np.ones((T, N), dtype=bool), ret=ret, ret_adr=ret / 2.0, dcr_safe=dcr)
    m = S3.f07_masks(dict(D=D, F=F))
    assert m["F07_4PCT"][10, 0] and m["F07_4PCT"][15, 0]
    assert m["F07_4PCT_FIRST"][10, 0] and not m["F07_4PCT_FIRST"][15, 0]
    assert m["F07_CLOSE_HIGH"][10, 0]


# ---------------------------------------------------------------------------- pre-registration discipline
def test_prereg_write_once_and_refusal_on_script_change(tmp_path, monkeypatch):
    path = tmp_path / "prereg.json"
    rec = S3.write_prereg(path)
    assert rec["protocol_sha256"] == S3.protocol_sha()
    with pytest.raises(FileExistsError):
        S3.write_prereg(path)
    assert S3.require_prereg(path)["protocol_sha256"] == rec["protocol_sha256"]
    real = S3._sha_file

    def changed(p):
        return "0" * 64 if Path(p).name == "study_batch3.py" else real(p)

    monkeypatch.setattr(S3, "_sha_file", changed)
    with pytest.raises(RuntimeError, match="script hash"):
        S3.require_prereg(path)


def test_runners_refuse_without_prereg(tmp_path, monkeypatch):
    monkeypatch.setattr(S3, "PREREG_PATH", tmp_path / "missing.json")
    with pytest.raises(RuntimeError, match="no pre-registration"):
        S3.run_discovery3()
    with pytest.raises(RuntimeError, match="no pre-registration"):
        S3.run_locked3()


def test_runs_log_is_append_only(tmp_path, monkeypatch):
    log = tmp_path / "runs.log"
    monkeypatch.setattr(S3, "RUNS_LOG", log)
    S3._log_run(dict(event="start"))
    S3._log_run(dict(event="complete"))
    lines = log.read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["event"] for x in lines] == ["start", "complete"]


def test_protocol_hash_covers_cells_and_dials(monkeypatch):
    base = S3.protocol_sha()
    monkeypatch.setattr(S3, "F14_DVZ", 2.5)
    assert S3.protocol_sha() != base
    monkeypatch.setattr(S3, "F14_DVZ", 2.0)
    assert S3.protocol_sha() == base


def test_discovery_panel_guard_refuses_locked_bars(monkeypatch):
    monkeypatch.setattr(S3, "require_prereg", lambda *a, **k: {"protocol_sha256": "x"})
    monkeypatch.setattr(S3, "_prefilter_and_context", lambda n, upto, cache: dict(dates=["2025-10-30", "2025-11-03"], c=np.ones((2, 1))))
    monkeypatch.setattr(B2, "_count_sessions", lambda a, b: 2)
    with pytest.raises(RuntimeError, match="locked-year"):
        S3.run_discovery3(progress=False)
