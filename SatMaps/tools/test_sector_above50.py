#!/usr/bin/env python3
"""Part B builder additions (P3-30 B1 · P3-33 B4 · P3-35 B6) — proof suite.

B4 is the load-bearing one: `DATA.breadth.sectorAbove50` gets a DUAL-ROUTE check.

  Route 1 — the builder's own function (`build_theme_matrix.sector_above50_payload`)
            over the REAL panel `history/panel_16y.parquet`, joined to the CURRENT
            session's sector mapping read out of the shipped artifact's rows
            (`sector` field — the same resolver that writes `sectorThemes`).
  Route 2 — an independent re-implementation: pyarrow -> plain python dicts ->
            an explicit counting loop over the same panel + same mapping. Every
            cell (pct) and every n must match route 1 EXACTLY.

  Synthetic fixture (a tmp panel parquet with hand-computed expectations):
    * 2 of 3 counted names above -> 66.67; a name with sma50 null is not counted
    * a date with no counted rows -> null (never 0.0)
    * "(lookup failed)" / "(unmapped)" / ETF symbols never enter the join
    * a mapped sector absent from the panel -> all null + n null
    * n = the denominator of the sector's latest non-null cell

B1/B6 wiring (direct calls + source-level):
  * `xp.bands` mirrors manas_os.regime.snapshot's XP_BAND_* constants (snapshot.py:33-35)
  * the dial label dropped `own-map replay`
  * the B6 skip line `skipped: no index closes` sits with the divergence comment

Usage:  python tools/test_sector_above50.py     (exit 0 = all PASS, exit 1 = FAIL)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

import build_theme_matrix as b  # noqa: E402

FAILURES: list[str] = []
CHECKS = 0
PREFIX = "const DATA = window.DATA = "
PANEL = ROOT / "history" / "panel_16y.parquet"


def check(name: str, ok: bool, detail: str = "") -> None:
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  |  {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def load_artifact_payload() -> dict | None:
    arts = sorted(ROOT.glob("market_map_*.html"))
    if not arts:
        return None
    with arts[-1].open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith(PREFIX):
                return json.loads(line[len(PREFIX):].rstrip().rstrip(";"))
    return None


def artifact_sector_of(data: dict) -> dict[str, str]:
    """The map's own `sector` column (the sectorThemes resolver), ETFs/unmapped/
    (lookup failed) excluded — exactly the set sector_above50_payload joins to."""
    cols = data["rows"]["cols"]
    i_s, i_sec, i_etf = cols.index("s"), cols.index("sector"), cols.index("etf")
    out: dict[str, str] = {}
    for r in data["rows"]["data"]:
        if r[i_etf] or r[i_sec] in ("(unmapped)", "(lookup failed)"):
            continue
        out[r[i_s]] = r[i_sec]
    return out


# ─────────────────────────────────────────────────────────────────────────────
# B4 route 2 — independent arithmetic (pyarrow -> python loop)
# ─────────────────────────────────────────────────────────────────────────────
def _missing(v) -> bool:
    """A panel cell that counts as no-data: arrow null (None) OR a float NaN —
    the panel stores sma50's gaps as NaN, not null."""
    return v is None or (isinstance(v, float) and math.isnan(v))


def route2_sector_above50(win: list[str], sector_of: dict[str, str],
                          panel_path: Path) -> dict:
    # panel `date` is arrow date32: filter with date objects, normalise back to iso
    days = [dt.date.fromisoformat(d) for d in win]
    tbl = pq.read_table(panel_path, columns=["date", "sym", "c", "sma50"],
                        filters=[("date", "in", days)])
    d = tbl.to_pydict()
    counts: dict[tuple[str, str], list[int]] = {}
    states: dict[str, dict[str, list[str]]] = {}
    seen_dates: set[str] = set()
    row_counts: dict[tuple[str, str], int] = {}
    pair_counts: dict[tuple[str, str, str], int] = {}
    for i in range(len(d["date"])):
        day = str(d["date"][i])[:10]
        seen_dates.add(day)
        sec = sector_of.get(d["sym"][i])
        if sec is None or sec in ("(unmapped)", "(lookup failed)"):
            continue
        sym = d["sym"][i]
        state = states.setdefault(sec, {}).setdefault(sym, ["."] * len(win))
        j = win.index(day)
        row_counts[(sec, day)] = row_counts.get((sec, day), 0) + 1
        c, s50 = d["c"][i], d["sma50"][i]
        if _missing(c) or _missing(s50):
            continue
        pair_counts[(sec, day, sym)] = pair_counts.get((sec, day, sym), 0) + 1
        cell = counts.setdefault((sec, day), [0, 0])
        cell[1] += 1
        if c > s50:
            cell[0] += 1
            state[j] = "1"
        else:
            state[j] = "0"
    sectors: dict[str, list] = {}
    n_out: dict[str, int | None] = {}
    denoms: dict[str, list[int | None]] = {}
    above: dict[str, list[int | None]] = {}
    member_out: dict[str, dict[str, str]] = {}
    cohorts: dict[str, list[str]] = {}
    detail_status: dict[str, list[str]] = {}
    secs = sorted({s for s in sector_of.values()
                   if s not in ("(unmapped)", "(lookup failed)")})
    for sec in secs:
        vals, ns, ups, statuses, last_n = [], [], [], [], None
        for day in win:
            hit = counts.get((sec, day))
            if hit:
                vals.append(round(100.0 * hit[0] / hit[1], 2))
                ns.append(hit[1])
                ups.append(hit[0])
                last_n = hit[1]
                statuses.append("duplicate_panel_rows" if any(
                    s == sec and d0 == day and n > 1
                    for (s, d0, _sym), n in pair_counts.items()) else "available")
            else:
                vals.append(None)
                ns.append(None)
                ups.append(None)
                statuses.append("no_eligible_measures" if row_counts.get((sec, day)) else "no_panel_rows")
        for (pair_sec, day, sym), n_rows in pair_counts.items():
            if pair_sec == sec and n_rows > 1:
                member_out_state = states.get(sec, {}).get(sym)
                if member_out_state is not None:
                    member_out_state[win.index(day)] = "."
        sectors[sec] = vals
        n_out[sec] = last_n
        denoms[sec], above[sec] = ns, ups
        cohorts[sec] = sorted(sym for sym, mapped in sector_of.items() if mapped == sec)
        member_out[sec] = {sym: "".join(states.get(sec, {}).get(sym, ["."] * len(win)))
                           for sym in cohorts[sec]}
        detail_status[sec] = statuses
    return {"dates": list(win), "sectors": sectors, "n": n_out,
            "counts": denoms, "aboveCounts": above, "members": member_out,
            "cohorts": cohorts, "detailStatus": detail_status,
            "panelObservedDates": sorted(seen_dates), "mappingAsOf": win[-1] if win else None,
            "panelObservedThrough": max(seen_dates) if seen_dates else None,
            "panelObservedMeaning": "Any symbol rows in the requested window before current-sector filtering.",
            "panelSource": "history/panel_16y.parquet"}


# ─────────────────────────────────────────────────────────────────────────────
# synthetic fixture — hand-computed expectations
# ─────────────────────────────────────────────────────────────────────────────
def test_synthetic() -> None:
    days = ["2026-01-05", "2026-01-06", "2026-01-07"]
    rows = [
        # day 1 — Alpha: A1 above, A2 below, A3 sma50 null (not counted), A4 above -> 2/3
        ("2026-01-05", "A1", 110.0, 100.0), ("2026-01-05", "A2", 90.0, 100.0),
        ("2026-01-05", "A3", 50.0, None), ("2026-01-05", "A4", 105.0, 100.0),
        # day 1 — Beta: B1 above, B2 below -> 1/2
        ("2026-01-05", "B1", 200.0, 100.0), ("2026-01-05", "B2", 99.0, 100.0),
        # day 1 — excluded lanes: (lookup failed) and an ETF not in the mapping
        ("2026-01-05", "S_BAD", 1000.0, 1.0), ("2026-01-05", "E1", 1000.0, 1.0),
        # day 2 — Alpha repeats -> 2/3; Beta silent -> null
        ("2026-01-06", "A1", 105.0, 100.0), ("2026-01-06", "A2", 95.0, 100.0),
        ("2026-01-06", "A3", 50.0, None), ("2026-01-06", "A4", 108.0, 100.0),
        ("2026-01-06", "S_BAD", 1000.0, 1.0),
        # day 3 — Alpha has a mapped row but no usable average; Beta back -> 1/2
        ("2026-01-07", "A3", 50.0, None),
        ("2026-01-07", "B1", 210.0, 100.0), ("2026-01-07", "B2", 98.0, 100.0),
        ("2026-01-07", "S_BAD", 1000.0, 1.0),
    ]
    fixture_sector_of = {"A1": "Alpha", "A2": "Alpha", "A3": "Alpha", "A4": "Alpha",
                         "B1": "Beta", "B2": "Beta",
                         "S_BAD": "(lookup failed)", "G1": "Gamma"}
    fdf = pd.DataFrame(rows, columns=["date", "sym", "c", "sma50"])
    fdf["date"] = pd.to_datetime(fdf["date"]).dt.date  # date32 — the real panel's dtype
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "panel_fixture.parquet"
        fdf.to_parquet(p, index=False)
        dtype_note = str(pq.read_schema(p).field("date").type)
        got = b.sector_above50_payload(days, fixture_sector_of, sessions=3, panel_path=p)
    check("fixture: written with the panel's own date dtype (date32)",
          dtype_note == "date32[day]", dtype_note)

    check("fixture: payload is a dict", isinstance(got, dict))
    if not isinstance(got, dict):
        return
    check("fixture: dates == the last 3 sessions", got["dates"] == days, f"{got['dates']}")
    check("fixture: sectors keyed in name order (client sorts by latest)",
          list(got["sectors"]) == ["Alpha", "Beta", "Gamma"], f"{list(got['sectors'])}")
    check("fixture: Alpha hand-computed [66.67, 66.67, null]",
          got["sectors"]["Alpha"] == [66.67, 66.67, None], f"{got['sectors']['Alpha']}")
    check("fixture: Beta hand-computed [50.0, null, 50.0]",
          got["sectors"]["Beta"] == [50.0, None, 50.0], f"{got['sectors']['Beta']}")
    check("fixture: mapped-but-absent sector -> all null",
          got["sectors"]["Gamma"] == [None, None, None], f"{got['sectors']['Gamma']}")
    check("fixture: n = denominator of the latest non-null cell",
          got["n"] == {"Alpha": 3, "Beta": 2, "Gamma": None}, f"{got['n']}")
    check("fixture: dated denominators are distinct from latest n",
          got.get("counts") == {"Alpha": [3, 3, None], "Beta": [2, None, 2],
                                 "Gamma": [None, None, None]}, str(got.get("counts")))
    check("fixture: dated numerators reproduce each percentage",
          got.get("aboveCounts") == {"Alpha": [2, 2, None], "Beta": [1, None, 1],
                                     "Gamma": [None, None, None]}, str(got.get("aboveCounts")))
    check("fixture: member state distinguishes above / below / not counted",
          got.get("members", {}).get("Alpha") == {"A1": "11.", "A2": "00.",
                                                   "A3": "...", "A4": "11."},
          str(got.get("members", {}).get("Alpha")))
    check("fixture: mapped row with missing average differs from absent panel rows",
          got.get("detailStatus", {}).get("Alpha") == ["available", "available", "no_eligible_measures"]
          and got.get("members", {}).get("Alpha", {}).get("A3") == "..."
          and got.get("detailStatus", {}).get("Gamma") == ["no_panel_rows"] * 3,
          str({"Alpha": got.get("detailStatus", {}).get("Alpha"),
               "Gamma": got.get("detailStatus", {}).get("Gamma")}))
    check("fixture: detail metadata identifies current mapping and observed panel dates",
          got.get("mappingAsOf") == days[-1] and got.get("panelObservedDates") == days
          and got.get("panelObservedThrough") == days[-1]
          and got.get("panelObservedMeaning") == "Any symbol rows in the requested window before current-sector filtering.",
          str({k: got.get(k) for k in ("mappingAsOf", "panelObservedDates", "panelObservedThrough", "panelObservedMeaning")}))
    check("fixture: (lookup failed) / (unmapped) / ETF never enter the join",
          "(lookup failed)" not in got["sectors"] and "(unmapped)" not in got["sectors"]
          and "Exchange Traded Funds" not in got["sectors"]
          # if S_BAD (close 1000 > sma50 1) had been counted, day 1 would read 3/4 = 75.0
          and got["sectors"]["Alpha"][0] == 66.67 and got["n"]["Alpha"] == 3,
          "S_BAD would have made Alpha day 1 = 75.0 (3 of 4) if counted")
    # route-2 agreement on the fixture too (same date32 dtype)
    with tempfile.TemporaryDirectory() as td2:
        p2 = Path(td2) / "panel_fixture.parquet"
        fdf.to_parquet(p2, index=False)
        alt = route2_sector_above50(days, fixture_sector_of, p2)
    check("fixture: dual route (builder fn == independent loop)",
          alt == got, f"route2 {alt}")

    # fallback path: a text-dated panel (string `date` column) must yield the same payload
    with tempfile.TemporaryDirectory() as td3:
        p3 = Path(td3) / "panel_fixture_str.parquet"
        pd.DataFrame(rows, columns=["date", "sym", "c", "sma50"]).to_parquet(p3, index=False)
        got_str = b.sector_above50_payload(days, fixture_sector_of, sessions=3, panel_path=p3)
    check("fixture: text-dated panel takes the fallback and matches",
          got_str == got, f"{got_str}")

    duplicate_rows = rows + [("2026-01-05", "A1", 110.0, 100.0)]
    with tempfile.TemporaryDirectory() as td4:
        duplicate_path = Path(td4) / "panel_duplicate.parquet"
        pd.DataFrame(duplicate_rows, columns=["date", "sym", "c", "sma50"]).assign(
            date=lambda frame: pd.to_datetime(frame["date"]).dt.date
        ).to_parquet(duplicate_path, index=False)
        duplicate = b.sector_above50_payload(days, fixture_sector_of, sessions=3, panel_path=duplicate_path)
        duplicate_route2 = route2_sector_above50(days, fixture_sector_of, duplicate_path)
    check("fixture: duplicate panel row keeps legacy aggregate but refuses member attribution",
          duplicate["counts"]["Alpha"][0] == 4 and duplicate["aboveCounts"]["Alpha"][0] == 3
          and duplicate["sectors"]["Alpha"][0] == 75.0
          and duplicate["detailStatus"]["Alpha"][0] == "duplicate_panel_rows"
          and duplicate["members"]["Alpha"]["A1"] == ".1."
          and duplicate_route2 == duplicate,
          str({"count": duplicate["counts"]["Alpha"][0],
               "above": duplicate["aboveCounts"]["Alpha"][0],
               "state": duplicate["members"]["Alpha"]["A1"]}))


# ─────────────────────────────────────────────────────────────────────────────
# real data — dual route over the shipped artifact + the real panel
# ─────────────────────────────────────────────────────────────────────────────
def test_real_dual_route() -> None:
    data = load_artifact_payload()
    if data is None:
        print("[SKIP] real dual route — no market_map_*.html artifact found")
        return
    if not PANEL.exists():
        print("[SKIP] real dual route — history/panel_16y.parquet not present")
        return
    sector_of = artifact_sector_of(data)
    win = data["breadth"]["dates"][-60:]
    check("real: 60-session window ends on the artifact's last session",
          len(win) == 60 and win[-1] == data["breadth"]["dates"][-1], f"{win[0]}..{win[-1]}")
    check("real: mapping read from the artifact's own rows",
          len(sector_of) > 2000 and len(set(sector_of.values())) == 12,
          f"{len(sector_of)} symbols / {len(set(sector_of.values()))} sectors")

    r1 = b.sector_above50_payload(win, sector_of)
    r2 = route2_sector_above50(win, sector_of, PANEL)
    check("real: route 1 returned a payload", isinstance(r1, dict))
    if not isinstance(r1, dict):
        return
    check("real: routes agree on dates", r1["dates"] == r2["dates"])
    check("real: routes agree on sector keys", list(r1["sectors"]) == list(r2["sectors"]),
          f"{list(r1['sectors'])}")

    n_cells = n_bad = 0
    for sec in r1["sectors"]:
        for i, (a, c) in enumerate(zip(r1["sectors"][sec], r2["sectors"][sec])):
            n_cells += 1
            if a != c:
                n_bad += 1
                if n_bad <= 5:
                    print(f"      cell mismatch {sec}[{i}] ({r1['dates'][i]}): {a} vs {c}")
    check("real: every cell exact across routes", n_bad == 0, f"{n_cells} cells, {n_bad} mismatches")
    check("real: n exact across routes", r1["n"] == r2["n"], f"{r1['n']}")

    # the last session (2026-09-22) has no panel rows yet -> null column, never 0
    last_col = [r1["sectors"][s][-1] for s in r1["sectors"]]
    check("real: latest session column is null (panel has no 2026-09-22 yet)",
          all(v is None for v in last_col), f"last col {last_col}")
    non_null = sum(1 for s in r1["sectors"] for v in r1["sectors"][s] if v is not None)
    check("real: the window carries real cells", non_null > 500, f"{non_null} non-null cells")

    # spot check by hand on ONE sector/date, straight from the raw frame
    df = pd.read_parquet(PANEL, columns=["date", "sym", "c", "sma50"],
                         filters=[("date", "in", [dt.date.fromisoformat(win[10])])])
    df = df.assign(date=df["date"].astype(str).str.slice(0, 10))
    df = df[df["date"] == win[10]]
    df = df[df["sym"].isin(sector_of)]
    df = df[df["sma50"].notna() & df["c"].notna()]
    df = df.assign(sec=df["sym"].map(sector_of))
    sec0 = sorted(r1["sectors"])[0]
    sub = df[df["sec"] == sec0]
    hand = round(100.0 * int((sub["c"] > sub["sma50"]).sum()) / len(sub), 2) if len(sub) else None
    check(f"real: hand recount {sec0} @ {win[10]} == payload",
          r1["sectors"][sec0][10] == hand,
          f"payload {r1['sectors'][sec0][10]} vs hand {hand} (n={len(sub)})")

    # payload-size delta of the addition, measured
    size = len(json.dumps({"sectorAbove50": r1}, separators=(",", ":")))
    check("real: detail payload remains bounded", size < 300_000, f"{size} chars (~{size/1024:.1f} KB)")


# ─────────────────────────────────────────────────────────────────────────────
# B1 / B6 wiring
# ─────────────────────────────────────────────────────────────────────────────
def test_b1_b6_wiring() -> None:
    from manas_os.regime.snapshot import (  # noqa: PLC0415
        XP_BAND_LOW_MAX, XP_BAND_BUILDING_MAX, XP_BAND_STRONG_MAX,
    )
    edges = b.xp_band_edges()
    check("B1: xp_band_edges mirrors snapshot.py:33-35 (LOW/BUILDING/STRONG)",
          isinstance(edges, dict)
          and list(edges) == ["LOW", "BUILDING", "STRONG", "EXTREME"]
          and edges["LOW"] == float(XP_BAND_LOW_MAX) == 15.0
          and edges["BUILDING"] == float(XP_BAND_BUILDING_MAX) == 40.0
          and edges["STRONG"] == float(XP_BAND_STRONG_MAX) == 100.0
          and edges["EXTREME"] is None,
          f"{edges}")

    src = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
    check("B1 wiring: xp_replay info carries bands",
          '"bands": xp_band_edges(),' in src)
    check("B1 wiring: default xp_info carries bands",
          '"bands": xp_band_edges()}' in src)
    check("B1 wiring: label dropped `own-map replay`",
          '"xp": "XP (MidSmallcap 400)",' in src and "XP dial (own-map replay)" not in src)
    check("B4 wiring: breadth_out carries sectorAbove50",
          'breadth_out["sectorAbove50"] =' in src
          and "sector_above50_payload(breadth_out[\"dates\"], sector_of)" in src)
    check("B4 wiring: the call site passes the current session mapping",
          "compute_breadth_and_regime(dates, data_by_sym, sector_of)" in src)
    check("B6 wiring: the skip line sits with the divergence comment",
          "skipped: no index closes" in src and '"divergence"' in src)


# ─────────────────────────────────────────────────────────────────────────────
# end-to-end wiring: compute_breadth_and_regime attaches the real-window payload
# (no build — a synthetic data_by_sym, the artifact's real dates + real mapping)
# ─────────────────────────────────────────────────────────────────────────────
def test_compute_wiring() -> None:
    data = load_artifact_payload()
    if data is None or not PANEL.exists():
        print("[SKIP] compute wiring — artifact/panel missing")
        return
    dates = [dt.date.fromisoformat(d) for d in data["breadth"]["dates"]]
    sector_of = artifact_sector_of(data)
    # every synthetic symbol trades on every session: the breadth frame's
    # `universe` column turns an all-empty session into pd.NA, which is a
    # fixture artifact, not a production state
    data_by_sym = {
        f"SYN{i}": {"dates": dates, "closes": [100.0 + i] * len(dates),
                    "changes": [0.0] * len(dates), "turnovers": [1.0] * len(dates)}
        for i in range(3)
    }
    breadth, _regime = b.compute_breadth_and_regime(dates, data_by_sym, sector_of)
    sa = breadth.get("sectorAbove50")
    check("compute: sectorAbove50 attached by compute_breadth_and_regime",
          isinstance(sa, dict), f"type {type(sa).__name__}")
    if isinstance(sa, dict):
        check("compute: window == DATA.breadth.dates[-60:]",
              sa["dates"] == breadth["dates"][-60:], f"{sa['dates'][0]}..{sa['dates'][-1]}")
        check("compute: payload == direct call (route 1)",
              sa == b.sector_above50_payload(breadth["dates"][-60:], sector_of))
    check("compute: bands present on the breadth xp info",
          isinstance(breadth.get("xp", {}).get("bands"), dict),
          f"{breadth.get('xp', {}).get('bands')}")
    check("compute: labels.xp == 'XP (MidSmallcap 400)'",
          breadth.get("labels", {}).get("xp") == "XP (MidSmallcap 400)",
          f"{breadth.get('labels', {}).get('xp')}")


def main() -> int:
    print(f"test_sector_above50 — Part B builder additions ({ROOT})")
    test_synthetic()
    test_real_dual_route()
    test_b1_b6_wiring()
    test_compute_wiring()
    print(f"RECEIPT: {CHECKS - len(FAILURES)} passed, {len(FAILURES)} failed"
          + (f" — FAILED: {FAILURES}" if FAILURES else ""))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
