"""Summarize the frozen presence study; no parameter selection or live trading changes."""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
HORIZONS = (1, 3, 5, 10)
SEED = 20261028
COHORT_FIELDS = {
    "pre_results_presence": "pre_results_primary",
    "pre_results_all": "known_results_baseline",
    "pre_results_other": "pre_results_complement",
    "general_presence_top20": "general_top20",
    "volume_top20": "volume_top20",
    "liquid_universe": "universe_baseline",
    "post_results_presence": "post_results_participation",
    "post_results_all": "post_results_baseline",
}


def truth(x):
    return str(x).lower() == "true"


def number(x):
    if x in (None, "", "None"):
        return None
    y = float(x)
    return y if math.isfinite(y) else None


def percentile(values, p):
    if not values:
        return None
    z = sorted(values)
    at = (len(z) - 1) * p
    lo, hi = math.floor(at), math.ceil(at)
    return z[lo] + (z[hi] - z[lo]) * (at - lo)


def block_ci(values, seed=SEED, block=5, resamples=2000):
    """Sample contiguous market-date blocks, retaining no-event dates as None."""
    if sum(v is not None for v in values) < 2:
        return None
    rng = random.Random(seed)
    n = len(values)
    draws = []
    starts = max(1, n - block + 1)
    for _ in range(resamples):
        sample = []
        while len(sample) < n:
            start = rng.randrange(starts)
            sample.extend(values[start:min(start + block, n)])
        observed = [x for x in sample[:n] if x is not None]
        if observed:
            draws.append(statistics.fmean(observed))
    return {"low": percentile(draws, .025), "high": percentile(draws, .975),
            "valid_resamples": len(draws), "resamples": resamples, "seed": seed,
            "block_market_dates": block, "observed_dates": sum(v is not None for v in values)}


def summarize(rows, friction=.30):
    """Tuple: signal date, symbol, gross return, turnover Cr, MFE5, MAE5, gap, k."""
    if not rows:
        return {"trades": 0, "dates": 0}
    gross = [r[2] for r in rows]
    net = [x - friction for x in gross]
    dates = defaultdict(list)
    for r in rows:
        dates[r[0]].append(r[2] - friction)
    daily = {d: statistics.fmean(v) for d, v in sorted(dates.items())}
    mfes = [r[4] for r in rows if r[4] is not None]
    maes = [r[5] for r in rows if r[5] is not None]
    gaps = [r[6] for r in rows if r[6] is not None]
    wins = sum(x > 0 for x in net)
    gains = sum(max(x, 0) for x in net)
    losses = -sum(min(x, 0) for x in net)
    return {
        "trades": len(rows), "dates": len(daily), "first_signal": min(daily), "last_signal": max(daily),
        "mean_gross_pct": statistics.fmean(gross), "mean_net_pct": statistics.fmean(net),
        "median_net_pct": statistics.median(net), "win_pct": 100 * wins / len(net),
        "p05_net_pct": percentile(net, .05), "worst_net_pct": min(net),
        "profit_factor": gains / losses if losses else None,
        "date_equal_mean_net_pct": statistics.fmean(daily.values()),
        "mean_mfe5_pct": statistics.fmean(mfes) if mfes else None,
        "mean_mae5_pct": statistics.fmean(maes) if maes else None,
        "reached_plus5_within5_pct": 100 * sum(x >= 5 for x in mfes) / len(mfes) if mfes else None,
        "mean_signal_close_to_entry_gap_pct": statistics.fmean(gaps) if gaps else None,
        "cost_sensitivity_mean_net_pct": {str(c): statistics.fmean(gross) - c for c in (0, .30, 1.0)},
        "daily_mean_net_pct": daily,
    }


def compare(selected, baseline, calendar):
    a = summarize(selected).get("daily_mean_net_pct", {})
    b = summarize(baseline).get("daily_mean_net_pct", {})
    common = sorted(set(a) & set(b))
    differences = {d: a[d] - b[d] for d in common}
    return {
        "common_dates": len(common),
        "selected_mean_net_on_common_dates_pct": statistics.fmean(a[d] for d in common) if common else None,
        "baseline_mean_net_on_common_dates_pct": statistics.fmean(b[d] for d in common) if common else None,
        "mean_excess_pp": statistics.fmean(differences.values()) if common else None,
        "excess_95ci_pp": block_ci([differences.get(d) for d in calendar]),
        "positive_excess_dates_pct": 100 * sum(x > 0 for x in differences.values()) / len(common) if common else None,
        "daily_excess_pp": differences,
    }


def main():
    quality = json.loads((HERE / "quality_summary.json").read_text(encoding="utf-8"))
    rows = defaultdict(list)
    counts = defaultdict(Counter)
    missing = defaultdict(Counter)
    all_dates = set()
    sample_rows = []
    joined = 0
    mature = {int(h): v["last_signal_date"] for h, v in quality["period"]["mature_end_by_horizon"].items() if v}
    with (HERE / "signal_rows.csv").open(newline="", encoding="utf-8") as sf, \
            (HERE / "outcomes.csv").open(newline="", encoding="utf-8") as of:
        for signal, outcome in itertools.zip_longest(csv.DictReader(sf), csv.DictReader(of)):
            assert signal is not None and outcome is not None, "Signal/outcome row counts differ"
            key = signal["signal_date"], signal["symbol"]
            assert key == (outcome["signal_date"], outcome["symbol"]), "Signal/outcome ordering differs"
            date, symbol = key
            all_dates.add(date)
            joined += 1
            flags = json.loads(signal["flags_json"])
            assert int(signal["k"]) == sum(v is True for v in flags.values())
            expected = signal["series"] == "EQ" and truth(signal["known_next_results"])
            passes = int(signal["k"]) >= 3 and int(signal["core_count"]) >= 1
            assert truth(signal["pre_results_primary"]) == (expected and passes)
            assert truth(signal["pre_results_complement"]) == (expected and not passes)
            evidence = json.loads(signal["evidence_json"])
            for field in ("board_published_ist", "result_published_ist"):
                if evidence.get(field):
                    assert evidence[field][:10] <= date, "Future event evidence leaked into a signal"
            cohorts = [name for name, field in COHORT_FIELDS.items() if truth(signal[field])]
            if truth(signal["post_results_baseline"]) and not truth(signal["post_results_participation"]):
                cohorts.append("post_results_other")
            turnover_cr = number(signal["liq_median_turnover_lacs"]) / 100
            extras = tuple(number(outcome.get(k)) for k in ("mfe5_pct", "mae5_pct", "gap_close_to_open_pct"))
            for name in cohorts:
                counts[name]["all_signals"] += 1
                for h in HORIZONS:
                    if date > mature[h]:
                        counts[name][f"immature_h{h}"] += 1
                        continue
                    counts[name][f"mature_signals_h{h}"] += 1
                    value = number(outcome.get(f"gross_return_h{h}_pct"))
                    if value is None:
                        missing[(name, h)][outcome.get(f"h{h}_path_status") or outcome["entry_status"]] += 1
                        if outcome["entry_status"] == "filled":
                            counts[name][f"filled_missing_exit_h{h}"] += 1
                    else:
                        rows[(name, h)].append((date, symbol, value, turnover_cr, *extras, int(signal["k"])))
            if truth(signal["pre_results_primary"]) and number(outcome.get("gross_return_h5_pct")) is not None:
                sample_rows.append({"signal_date": date, "symbol": symbol, "k": int(signal["k"]),
                                    "turnover_cr": turnover_cr, "gross5_pct": number(outcome["gross_return_h5_pct"]),
                                    "entry_date": outcome["entry_date"], "evidence": evidence})

    calendar = sorted(all_dates)
    summary = {"joined_rows": joined, "asOf": quality["period"]["signal_end"],
               "cost_roundtrip_pp": .30, "seed": SEED, "cohorts": {}, "comparisons": {},
               "limitations": ["Retrospective, not a sealed holdout", "Returns are overlapping signal observations, not portfolio CAGR",
                               "Cost values are assumptions; execution and capacity are not guaranteed",
                               "Post-results history excludes providers without trusted publication timestamps"]}
    for name in sorted(counts):
        horizons = {}
        for h in HORIZONS:
            subset = rows[(name, h)]
            s = summarize(subset)
            dates_h = [d for d in calendar if d <= mature[h]]
            daily = s.get("daily_mean_net_pct", {})
            s["date_equal_mean_95ci_pct"] = block_ci([daily.get(d) for d in dates_h])
            s["missing_mature_outcomes"] = dict(missing[(name, h)])
            absent = counts[name][f"filled_missing_exit_h{h}"]
            s["filled_missing_exit_count"] = absent
            if subset:
                s["mean_net_if_missing_filled_exits_lose_100pct"] = (
                    sum(r[2] - .30 for r in subset) + absent * (-100 - .30)) / (len(subset) + absent)
            s["monthly"] = {month: summarize([r for r in subset if r[0].startswith(month)])
                            for month in ("2026-07", "2026-08", "2026-09", "2026-10")}
            if h == 5:
                s["exception_count_buckets_descriptive"] = {
                    str(k): summarize([r for r in subset if r[7] == k])
                    for k in sorted({r[7] for r in subset})}
                s["capacity_bands"] = {
                    label: summarize([r for r in subset if lo <= r[3] < hi])
                    for label, lo, hi in (("1_to_5cr", 1, 5), ("5_to_20cr", 5, 20),
                                          ("20_to_50cr", 20, 50), ("50cr_plus", 50, math.inf))}
                last = {}
                kept = []
                idx = {d: i for i, d in enumerate(calendar)}
                for r in sorted(subset, key=lambda r: (r[0], r[1])):
                    if r[1] not in last or idx[r[0]] - last[r[1]] >= 5:
                        kept.append(r)
                        last[r[1]] = idx[r[0]]
                s["five_session_symbol_cooldown"] = summarize(kept)
            horizons[str(h)] = s
        summary["cohorts"][name] = {"signal_counts": dict(counts[name]), "horizons": horizons}
    contrasts = (
        ("primary_vs_other_results", "pre_results_presence", "pre_results_other"),
        ("primary_vs_all_results", "pre_results_presence", "pre_results_all"),
        ("general_vs_volume", "general_presence_top20", "volume_top20"),
        ("general_vs_universe", "general_presence_top20", "liquid_universe"),
        ("post_vs_other_results", "post_results_presence", "post_results_other"),
        ("post_vs_all_results", "post_results_presence", "post_results_all"),
    )
    for label, selected, baseline in contrasts:
        summary["comparisons"][label] = compare(rows[(selected, 5)], rows[(baseline, 5)],
                                                 [d for d in calendar if d <= mature[5]])
    for name in ("signal_rows.csv", "outcomes.csv", "quality_summary.json", "PREREG.md"):
        summary.setdefault("source_sha256", {})[name] = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    (HERE / "SUMMARY.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (HERE / "MONTHLY.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(("cohort", "month", "trades", "signal_dates", "mean_net_pct", "median_net_pct", "win_pct", "date_equal_mean_net_pct"))
        for name, co in summary["cohorts"].items():
            for month, s in co["horizons"]["5"]["monthly"].items():
                writer.writerow((name, month, s["trades"], s["dates"], s.get("mean_net_pct"),
                                 s.get("median_net_pct"), s.get("win_pct"), s.get("date_equal_mean_net_pct")))
    chosen = sorted(sample_rows, key=lambda x: x["gross5_pct"])
    (HERE / "PRIMARY_EXAMPLES.json").write_text(json.dumps(chosen[:6] + chosen[-6:], indent=2) + "\n", encoding="utf-8")
    for name, co in summary["cohorts"].items():
        s = co["horizons"]["5"]
        print(name, json.dumps({k: s.get(k) for k in ("trades", "dates", "mean_net_pct", "median_net_pct", "win_pct", "filled_missing_exit_count")}))
    print("comparisons", json.dumps({k: {x: v.get(x) for x in ("common_dates", "mean_excess_pp", "excess_95ci_pp")}
                                     for k, v in summary["comparisons"].items()}))


if __name__ == "__main__":
    main()
