# tools/test_pivot_freeze.py - tests for tools/pivot_freeze.py (Wave 1 item 3).
#
#   py tools/test_pivot_freeze.py
#
# Covers: fixture QR2 (QCOIL_GATE_CANDIDATE_2026-09-26.md §8.4), the RACLGEAR
# Aug-Sep 2026 replay (frozen vs the old drifting pivot, using real bhavcopy
# history if loadable), and edge cases (gap above trigger, invalidation,
# timeout, re-flag after reset, missing day).

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pivot_freeze as pf

FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = ""):
    if cond:
        print(f"[pass] {name}")
    else:
        print(f"[FAIL] {name} {detail}")
        FAILURES.append(name)


def _index(dates: list[str]) -> dict[str, int]:
    return {d: i for i, d in enumerate(dates)}


# ---------------------------------------------------------------------------
# Fixture QR2 (QCOIL_GATE_CANDIDATE_2026-09-26.md §8.4, line ~226):
#   "synthetic base high 1,510.10 set on day 0; days 1-10 print highs <= 1,505
#    -> the pivot stays 1,510.10 every day. A close at 1,512 on day 11 -> the
#    base is broken; the pivot does not move to 1,535."
# ---------------------------------------------------------------------------
def test_qr2_fixture():
    dates = [f"2026-01-{d:02d}" for d in range(1, 21)]  # day0..day19 proxy
    dix = _index(dates)
    state = {"version": 1, "episodes": {}}

    # day 0: base published, baseHi 1510.10, baseLo 1200 (arbitrary but < any close)
    state, rows = pf.update(
        state,
        [{"symbol": "QR2", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 1490.0, "base_hi": 1510.10, "base_lo": 1200.0}],
        dates[0], dates_index=dix,
    )
    check("QR2 day0 pivot published 1510.10", rows[0]["pivotFrozen"] == 1510.10)
    check("QR2 day0 status active", rows[0]["status"] == "active")

    # days 1-10: highs <= 1505 (irrelevant - base_hi ignored once active), pivot must hold
    for i in range(1, 11):
        # Even if the caller (a buggy upstream) still resends a "live" base_hi that
        # would have drifted, update() must ignore it for an active episode.
        state, rows = pf.update(
            state,
            [{"symbol": "QR2", "family": "BO_5STAR", "episode_start": dates[0],
              "close": 1495.0, "base_hi": 1505.0, "base_lo": 1200.0}],
            dates[i], dates_index=dix,
        )
        check(f"QR2 day{i} pivot still 1510.10", rows[0]["pivotFrozen"] == 1510.10,
              f"got {rows[0]['pivotFrozen']}")
        check(f"QR2 day{i} status active", rows[0]["status"] == "active")

    # day 11: close 1512 -> breakout; pivot must NOT move to 1535
    state, rows = pf.update(
        state,
        [{"symbol": "QR2", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 1512.0, "base_hi": 1535.0, "base_lo": 1200.0}],
        dates[11], dates_index=dix,
    )
    check("QR2 day11 base broken (entered)", rows[0]["status"] == "entered")
    check("QR2 day11 pivot did not move to 1535", rows[0]["pivotFrozen"] == 1510.10,
          f"got {rows[0]['pivotFrozen']}")
    check("QR2 day11 freezeReason entered", rows[0]["freezeReason"] == "entered")


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------
def test_gap_above_trigger():
    """A gap-open close far above the pivot on the very next session still reads
    as a clean breakout (entered), not some special 'chase' state - the freeze
    module only tracks frozen levels + status, entry-style chase logic is out
    of scope (levels.js / computeLevels)."""
    dates = [f"2026-02-{d:02d}" for d in range(1, 6)]
    dix = _index(dates)
    state = {"version": 1, "episodes": {}}
    state, rows = pf.update(
        state,
        [{"symbol": "GAP1", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[0], dates_index=dix,
    )
    state, rows = pf.update(
        state,
        [{"symbol": "GAP1", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 130.0, "base_hi": 130.0, "base_lo": 90.0}],  # gap far above
        dates[1], dates_index=dix,
    )
    check("gap-above: entered", rows[0]["status"] == "entered")
    check("gap-above: pivot frozen at 110 not 130", rows[0]["pivotFrozen"] == 110.0)


def test_invalidation():
    dates = [f"2026-03-{d:02d}" for d in range(1, 6)]
    dix = _index(dates)
    state = {"version": 1, "episodes": {}}
    state, _ = pf.update(
        state,
        [{"symbol": "INV1", "family": "RS_PB", "episode_start": dates[0],
          "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[0], dates_index=dix,
    )
    state, rows = pf.update(
        state,
        [{"symbol": "INV1", "family": "RS_PB", "episode_start": dates[0],
          "close": 88.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[1], dates_index=dix,
    )
    check("invalidation: status invalidated", rows[0]["status"] == "invalidated")
    check("invalidation: base_low frozen at 90", rows[0]["baseLoFrozen"] == 90.0)
    # a further session after invalidation must not resurrect the episode
    state, rows = pf.update(
        state,
        [{"symbol": "INV1", "family": "RS_PB", "episode_start": dates[0],
          "close": 200.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[2], dates_index=dix,
    )
    check("invalidation: stays invalidated (no resurrection)", rows[0]["status"] == "invalidated")


def test_timeout():
    dates = [f"2026-{(4 + i//28):02d}-{(i % 28) + 1:02d}" for i in range(200)]
    dix = _index(dates)
    state = {"version": 1, "episodes": {}}
    state, _ = pf.update(
        state,
        [{"symbol": "TMO1", "family": "EP_FAM", "episode_start": dates[0],
          "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[0], dates_index=dix, timeout_sessions=150,
    )
    # session 149 (gap=149): still active
    state, rows = pf.update(
        state,
        [{"symbol": "TMO1", "family": "EP_FAM", "episode_start": dates[0],
          "close": 105.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[149], dates_index=dix, timeout_sessions=150,
    )
    check("timeout: still active at 149 sessions", rows[0]["status"] == "active")
    # session 150 (gap=150): timeout
    state, rows = pf.update(
        state,
        [{"symbol": "TMO1", "family": "EP_FAM", "episode_start": dates[0],
          "close": 105.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[150], dates_index=dix, timeout_sessions=150,
    )
    check("timeout: fires at 150 sessions", rows[0]["status"] == "timeout")


def test_reflag_after_reset():
    """A new base (new episode_start) for the same symbol/family after the prior
    one ended is a distinct baseId -> gets its own fresh freeze. This is the
    'documented reset' path (§8.4: 'a new base can begin only after (a) or (b)')."""
    dates = [f"2026-05-{d:02d}" for d in range(1, 11)]
    dix = _index(dates)
    state = {"version": 1, "episodes": {}}
    state, rows = pf.update(
        state,
        [{"symbol": "RST1", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[0], dates_index=dix,
    )
    old_bid = rows[0]["baseId"]
    state, rows = pf.update(
        state,
        [{"symbol": "RST1", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 85.0, "base_hi": 110.0, "base_lo": 90.0}],  # invalidated
        dates[1], dates_index=dix,
    )
    check("reset: first episode invalidated", rows[0]["status"] == "invalidated")
    # a new base forms (new episode_start) later
    state, rows = pf.update(
        state,
        [{"symbol": "RST1", "family": "BO_5STAR", "episode_start": dates[3],
          "close": 95.0, "base_hi": 98.0, "base_lo": 80.0}],
        dates[3], dates_index=dix,
    )
    check("reset: new episode gets a distinct baseId", rows[0]["baseId"] != old_bid)
    check("reset: new episode pivot = its own base_hi", rows[0]["pivotFrozen"] == 98.0)
    check("reset: new episode active", rows[0]["status"] == "active")
    # old episode must be untouched in state
    check("reset: old episode preserved", state["episodes"][old_bid]["status"] == "invalidated")


def test_missing_day():
    """A session with no row for an episode (a missing day - holiday feed gap,
    or the symbol simply absent from that night's roster) must not corrupt or
    silently advance the frozen state. update() is per-row: absence == no call."""
    dates = [f"2026-06-{d:02d}" for d in range(1, 6)]
    dix = _index(dates)
    state = {"version": 1, "episodes": {}}
    state, rows = pf.update(
        state,
        [{"symbol": "MISS1", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
        dates[0], dates_index=dix,
    )
    snapshot = json_copy = __import__("json").dumps(state, sort_keys=True)
    # dates[1] has no row for MISS1 at all (simulate a missing day) - just don't call update.
    state2, rows2 = pf.update(state, [], dates[1], dates_index=dix)
    check("missing day: state unchanged", __import__("json").dumps(state2, sort_keys=True) == snapshot)
    check("missing day: no rows emitted", rows2 == [])
    # dates[2]: episode resumes untouched
    state2, rows = pf.update(
        state2,
        [{"symbol": "MISS1", "family": "BO_5STAR", "episode_start": dates[0],
          "close": 101.0, "base_hi": 999.0, "base_lo": 90.0}],
        dates[2], dates_index=dix,
    )
    check("missing day: pivot still frozen at 110 after the gap", rows[0]["pivotFrozen"] == 110.0)


def test_no_dates_index_skips_timeout_not_crash():
    """Without a dates_index (caller didn't supply a session calendar), timeout
    is honestly skipped (None), never guessed - breakout/invalidation still work
    off close alone."""
    state = {"version": 1, "episodes": {}}
    state, rows = pf.update(
        state, [{"symbol": "NOIDX", "family": "BO_5STAR", "episode_start": "2026-01-01",
                 "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
        "2026-01-01",
    )
    check("no index: sessionsHeld is None", rows[0]["sessionsHeld"] is None)
    check("no index: still active", rows[0]["status"] == "active")


def test_load_save_roundtrip():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "pivot_freeze_state.json"
        state = pf.load_state(p)
        check("load missing file -> empty state", state == {"version": 1, "episodes": {}})
        state, _ = pf.update(
            state, [{"symbol": "RT1", "family": "BO_5STAR", "episode_start": "2026-01-01",
                     "close": 100.0, "base_hi": 110.0, "base_lo": 90.0}],
            "2026-01-01",
        )
        pf.save_state(state, p)
        reloaded = pf.load_state(p)
        check("save/load roundtrip preserves episode", reloaded == state)


# ---------------------------------------------------------------------------
# RACLGEAR Aug-Sep 2026 replay (design/QCOIL_GATE_CANDIDATE_2026-09-26.md §8.2:
# "pivot redrawn almost daily: 1,510.1 -> 1,535.0 -> ... -> 1,927.7").
# Uses real bhavcopy history if loadable (history/panel_16y.parquet); skips
# (not a failure) if the file/symbol is unavailable in this environment.
#
# The "old drifting pivot" column below is NOT build_theme_matrix.py's actual
# nightly output (that would need a full pipeline run) - it is a faithful
# reproduction of the described bug (§8.2/§8.4): re-take the running max high
# since the base's episode_start every session. That is the exact mechanism
# the spec blames for the 1,510.1 -> 1,927.7 drift, and it lets this test show
# the frozen column staying put while the naive column ratchets - the point of
# R2.
# ---------------------------------------------------------------------------
def test_raclgear_replay():
    try:
        import pandas as pd
    except Exception as exc:
        print(f"[skip] RACLGEAR replay: pandas unavailable ({exc})")
        return
    hist_path = Path(__file__).parent.parent / "history" / "panel_16y.parquet"
    if not hist_path.exists():
        print(f"[skip] RACLGEAR replay: {hist_path} not found")
        return
    try:
        df = pd.read_parquet(hist_path, columns=["date", "sym", "h", "l", "c"])
    except Exception as exc:
        print(f"[skip] RACLGEAR replay: could not read parquet ({exc})")
        return
    d = df[df["sym"].astype(str).str.upper() == "RACLGEAR"].copy()
    if d.empty:
        print("[skip] RACLGEAR replay: symbol not present in history")
        return
    d["date_s"] = d["date"].astype(str).str.slice(0, 10)
    d = d.sort_values("date_s")
    d = d[(d["date_s"] >= "2026-07-01") & (d["date_s"] <= "2026-09-25")].reset_index(drop=True)
    if len(d) < 15:
        print("[skip] RACLGEAR replay: insufficient rows in window")
        return

    dates = d["date_s"].tolist()
    dix = _index(dates)

    # episode_start: the session the base high 1,510.10 first prints (matches the
    # spec's fixture number and QCOIL_GATE_CANDIDATE.md §8.2's table).
    ep_start_idx = d.index[(d["h"].round(2) == 1510.10)]
    episode_start = dates[int(ep_start_idx[0])] if len(ep_start_idx) else dates[0]
    base_lo_at_publish = round(float(d["l"].iloc[max(0, int(ep_start_idx[0]) - 20):int(ep_start_idx[0]) + 1].min()), 2) if len(ep_start_idx) else round(float(d["l"].iloc[0]), 2)

    state = {"version": 1, "episodes": {}}
    naive_pivot = None
    table = []
    for i, row in d.iterrows():
        session = row["date_s"]
        if session < episode_start:
            continue
        # naive/buggy recompute: running max high since episode_start (reproduces
        # the described drift; see docstring above)
        naive_pivot = float(d.loc[(d["date_s"] >= episode_start) & (d["date_s"] <= session), "h"].max())
        state, rows = pf.update(
            state,
            [{"symbol": "RACLGEAR", "family": "BO_5STAR", "episode_start": episode_start,
              "close": float(row["c"]), "base_hi": naive_pivot, "base_lo": base_lo_at_publish}],
            session, dates_index=dix,
        )
        r = rows[0]
        table.append((session, round(float(row["c"]), 2), naive_pivot, r["pivotFrozen"], r["status"]))
        # Keep replaying the full window even after the freeze ends (status != active):
        # this is exactly what illustrates the R2 bug - the frozen column must stay put
        # while the naive column (what the pre-fix pipeline effectively did) keeps
        # ratcheting up with the running max high, matching QCOIL_GATE_CANDIDATE's
        # 1,510.1 -> ... -> 1,927.7 narrative (§8.2).

    print("\nRACLGEAR replay (episode_start=%s, base_lo=%.2f):" % (episode_start, base_lo_at_publish))
    print(f"{'date':<12}{'close':>10}{'naive_pivot':>14}{'frozen_pivot':>14}  status")
    for session, close, naive, frozen, status in table:
        print(f"{session:<12}{close:>10.2f}{naive:>14.2f}{frozen:>14.2f}  {status}")

    first_pivot = table[0][3]
    last_naive = table[-1][2]
    last_frozen = table[-1][3]
    check("RACLGEAR: frozen pivot published at 1510.10", abs(first_pivot - 1510.10) < 0.05,
          f"got {first_pivot}")
    check("RACLGEAR: naive pivot drifted upward over the replay", last_naive > first_pivot + 50,
          f"naive only reached {last_naive}")
    check("RACLGEAR: frozen pivot never moved off 1510.10", all(t[3] == first_pivot for t in table))
    ended = [t for t in table if t[4] != "active"]
    check("RACLGEAR: episode ends via breakout (entered) once close > 1510.10",
          bool(ended) and ended[0][4] == "entered",
          f"table tail: {table[-3:]}")


def main():
    test_qr2_fixture()
    test_gap_above_trigger()
    test_invalidation()
    test_timeout()
    test_reflag_after_reset()
    test_missing_day()
    test_no_dates_index_skips_timeout_not_crash()
    test_load_save_roundtrip()
    test_raclgear_replay()

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILED: {FAILURES}")
        sys.exit(1)
    print("all pivot_freeze tests passed")
    sys.exit(0)


if __name__ == "__main__":
    main()
