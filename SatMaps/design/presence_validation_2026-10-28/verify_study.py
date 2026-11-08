"""Independent checks from raw NSE CSVs; imports no study/production calculation helpers."""
import csv
import datetime as dt
from decimal import Decimal
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IST = ZoneInfo("Asia/Kolkata")


def main():
    quality = json.loads((HERE / "quality_summary.json").read_text(encoding="utf-8"))
    summary = json.loads((HERE / "SUMMARY.json").read_text(encoding="utf-8"))
    paths = {}
    with (HERE / "signal_rows.csv").open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            paths[row["signal_date"]] = row["source_file"]
    dates = sorted(paths)
    idx = {d: i for i, d in enumerate(dates)}
    raw = {}
    for day, path in sorted(paths.items()):
        stocks = {}
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            header = [x.strip().lstrip("\ufeff") for x in next(reader)]
            positions = {name: header.index(name) for name in (
                "SYMBOL", "SERIES", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "PREV_CLOSE")}
            for row in reader:
                symbol = row[positions["SYMBOL"]].strip()
                series = row[positions["SERIES"]].strip()
                if series not in ("EQ", "BE") or (symbol in stocks and series != "EQ"):
                    continue
                try:
                    values = tuple(float(row[positions[k]]) for k in (
                        "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "PREV_CLOSE"))
                except ValueError:
                    continue
                stocks[symbol] = (series, *values)
        raw[day] = stocks

    board = defaultdict(list)
    with (ROOT / "design/data/feeds/announcements.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("kind") != "BOARD_MEETING" or not r.get("is_results") or not r.get("ts"):
                continue
            stamp = dt.datetime.fromisoformat(r["ts"].replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=IST)
            stamp = stamp.astimezone(IST)
            if r.get("meeting_date", "") <= stamp.date().isoformat():
                continue
            board[r["symbol"]].append((stamp, r["meeting_date"]))
    for events in board.values():
        events.sort(key=lambda v: v[0])

    fieldmap = {"pre_results_presence": "pre_results_primary", "pre_results_all": "known_results_baseline",
                "pre_results_other": "pre_results_complement", "general_presence_top20": "general_top20",
                "volume_top20": "volume_top20", "liquid_universe": "universe_baseline",
                "post_results_presence": "post_results_participation", "post_results_all": "post_results_baseline"}
    returns = defaultdict(list)
    monthly = defaultdict(list)
    daily = defaultdict(lambda: defaultdict(list))
    comparisons = 0
    excursion_checks = 0
    max_error = 0.
    example_checks = []
    example_keys = {(r["signal_date"], r["symbol"]) for r in json.loads((HERE / "PRIMARY_EXAMPLES.json").read_text())}
    seen = set()
    calendar_checks = 0
    with (HERE / "signal_rows.csv").open(newline="", encoding="utf-8") as sf, \
            (HERE / "outcomes.csv").open(newline="", encoding="utf-8") as of:
        for signal, outcome in itertools.zip_longest(csv.DictReader(sf), csv.DictReader(of)):
            assert signal and outcome
            key = signal["signal_date"], signal["symbol"]
            assert key not in seen, ("Duplicate stock-date", key)
            seen.add(key)
            assert key == (outcome["signal_date"], outcome["symbol"])
            day, symbol = key
            i = idx[day]
            cutoff = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(23, 59, 59), IST)
            known = [v for v in board.get(symbol, ()) if v[0] <= cutoff]
            next_day = dates[i + 1] if i + 1 < len(dates) else ""
            known_next = bool(known and known[-1][1] == next_day)
            assert known_next == (signal["known_next_results"] == "True"), key
            calendar_checks += 1
            for h in (1, 3, 5, 10):
                cell = outcome.get(f"gross_return_h{h}_pct")
                if not cell:
                    continue
                assert i + h < len(dates)
                entry_day = dates[i + 1]
                entry = raw[entry_day][symbol]
                assert entry[0] == "EQ"
                equity = entry[4] / entry[1]  # first holding day's close / actual next-session open
                for j in range(i + 2, i + h + 1):
                    bar = raw[dates[j]][symbol]
                    equity *= bar[4] / bar[5]  # each following close / exchange PREV_CLOSE
                independently_derived = 100 * (equity - 1)
                difference = abs(independently_derived - float(cell))
                assert difference <= .000002, (key, h, independently_derived, cell)
                max_error = max(max_error, difference)
                comparisons += 1
                if h == 5:
                    path_equity = entry[4] / entry[1]
                    highs, lows = [entry[2] / entry[1]], [entry[3] / entry[1]]
                    for j in range(i + 2, i + 6):
                        bar = raw[dates[j]][symbol]
                        path_equity *= bar[4] / bar[5]
                        highs.append(path_equity * bar[2] / bar[4])
                        lows.append(path_equity * bar[3] / bar[4])
                    assert abs(100 * (max(highs) - 1) - float(outcome["mfe5_pct"])) < .000002
                    assert abs(100 * (min(lows) - 1) - float(outcome["mae5_pct"])) < .000002
                    assert (round(100 * (max(highs) - 1), 6) >= 5.) == (outcome["reached_plus5_within5"] == "True"), (key, max(highs), outcome["mfe5_pct"], outcome["reached_plus5_within5"])
                    excursion_checks += 1
                    net = Decimal(cell) - Decimal("0.30")
                    groups = [name for name, field in fieldmap.items() if signal[field] == "True"]
                    if signal["post_results_baseline"] == "True" and signal["post_results_participation"] != "True":
                        groups.append("post_results_other")
                    for group in groups:
                        returns[group].append(net)
                        monthly[(group, day[:7])].append(net)
                        daily[group][day].append(net)
                    if key in example_keys:
                        example_checks.append({"date": day, "symbol": symbol, "entry_date": entry_day,
                                               "raw_entry_open": entry[1], "exit_date": dates[i + 5],
                                               "raw_exit_close": raw[dates[i + 5]][symbol][4],
                                               "raw_chain_gross5_pct": independently_derived,
                                               "stored_gross5_pct": float(cell)})
    for name, values in returns.items():
        expected = summary["cohorts"][name]["horizons"]["5"]
        assert len(values) == expected["trades"]
        assert abs(float(sum(values) / len(values)) - expected["mean_net_pct"]) < 1e-10
        wins = sum(v > 0 for v in values)
        assert abs(100 * wins / len(values) - expected["win_pct"]) < 1e-10
        for month in ("2026-07", "2026-08", "2026-09", "2026-10"):
            m = monthly[(name, month)]
            ms = expected["monthly"][month]
            assert len(m) == ms["trades"]
            if m:
                assert abs(float(sum(m) / len(m)) - ms["mean_net_pct"]) < 1e-10
    import numpy as np
    contrasts = [("primary_vs_other_results", "pre_results_presence", "pre_results_other"),
                 ("general_vs_volume", "general_presence_top20", "volume_top20"),
                 ("general_vs_universe", "general_presence_top20", "liquid_universe"),
                 ("post_vs_other_results", "post_results_presence", "post_results_other")]
    inference = {}
    calendar5 = [d for d in dates if d <= quality["period"]["mature_end_by_horizon"]["5"]["last_signal_date"]]
    for label, a, b in contrasts:
        common = sorted(set(daily[a]) & set(daily[b]))
        differences = {d: float(sum(daily[a][d]) / len(daily[a][d]) - sum(daily[b][d]) / len(daily[b][d]))
                       for d in common}
        mean = math.fsum(differences.values()) / len(common)
        reported = summary["comparisons"][label]
        assert abs(mean - reported["mean_excess_pp"]) < 1e-10
        arr = np.array([differences.get(d, np.nan) for d in calendar5])
        rng = np.random.default_rng(20261028)
        starts = rng.integers(0, max(1, len(arr) - 4), size=(2000, math.ceil(len(arr) / 5)))
        indices = (starts[:, :, None] + np.arange(5)).reshape(2000, -1)[:, :len(arr)]
        means = np.nanmean(arr[indices], axis=1)
        low, high = np.nanquantile(means, [.025, .975])
        original_ci = reported["excess_95ci_pp"]
        assert (low > 0) == (original_ci["low"] > 0)
        assert (high < 0) == (original_ci["high"] < 0)
        inference[label] = {"mean_excess_pp": mean, "independent_numpy_ci": [float(low), float(high)],
                            "reported_python_random_ci": [original_ci["low"], original_ci["high"]],
                            "qualitative_inference_agrees": True}
    result = {"status": "passed", "unique_signal_rows": len(seen), "signal_sessions": len(dates),
              "raw_NSE_return_comparisons": comparisons, "raw_five_session_excursion_checks": excursion_checks,
              "max_rounding_error_percentage_points": max_error, "independent_calendar_checks": calendar_checks,
              "cohort_mean_win_monthly_checks": len(returns), "raw_trade_examples": example_checks,
              "independent_date_excess_and_bootstrap_checks": inference,
              "method": "No study or production calculation helpers imported; raw NSE open/close/PREV_CLOSE chain, Decimal aggregation, and fresh announcement-asof reconstruction."}
    (HERE / "VERIFICATION.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "raw_trade_examples"}, indent=2))


if __name__ == "__main__":
    main()
