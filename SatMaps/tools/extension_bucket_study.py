# tools/extension_bucket_study.py - V30 promotion-bar item (1): the bucket study.
# Attribution-ID: attr-satmaps-v30-bucket-20260921-205
#
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/extension_bucket_study.py
#
# Predeclared criteria: design/PROTOCOL_V30_BUCKET_20260921.md (fixed before this run).
# Data (all frozen stores):
#   data/market/research/events        snapshot_json: close / ema21 / adr_pct at the event date
#   data/bhavcopy                      symbol series (closes/highs/lows/volumes) + outcomes
#   design/data/ep_earnings.jsonl      EP filing days -> reacting sessions -> AVWAP anchors
# Logic ports tools/v30_extension_eval.py exactly (same params, same bucket rule); the AVWAP
# axis uses the EP anchor only (declared deviation in the protocol). Deterministic; no imputation.
import io, json, os, statistics, sys
from bisect import bisect_right
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
KOREANGUY = ROOT.parent  # data/ stores live at the repo root, not under SatMaps
OUT = ROOT / "design" / "data" / "v30_bucket_study.json"
ATTR = "attr-satmaps-v30-bucket-20260921-205"
EVENTS_GLOB = str(KOREANGUY / "data/market/research/events" / "date=*" / "events.parquet")
BHAV_GLOB = str(KOREANGUY / "data/bhavcopy" / "sec_bhavdata_full_*.csv")

PARAMS = {"adr_from_anchor_elevated": 1.5, "adr_from_anchor_high": 2.5,
          "run10_adr_elevated": 2.0, "run10_adr_high": 3.0,
          "up_close_streak_elevated": 5, "up_close_streak_high": 7,
          "ema_period": 21, "run_sessions": 10, "window_sessions": 33}
FLOOR = 30
DATE_MIN, DATE_MAX = "2024-01-01", "2026-08-25"


def ema_series(closes, period):
    """Port of tools/v30_extension_eval.py (seeded at the first close)."""
    k = 2.0 / (period + 1.0)
    out, e = [], None
    for c in closes:
        e = c if e is None else c * k + e * (1.0 - k)
        out.append(e)
    return out


def state_of(avwap_ext, adrs_ema, run10, streak):
    if all(v is None for v in (avwap_ext, adrs_ema, run10, streak)):
        return None
    highs = [(avwap_ext, PARAMS["adr_from_anchor_high"]), (adrs_ema, PARAMS["adr_from_anchor_high"]),
             (run10, PARAMS["run10_adr_high"]), (streak, PARAMS["up_close_streak_high"])]
    elevs = [(avwap_ext, PARAMS["adr_from_anchor_elevated"]), (adrs_ema, PARAMS["adr_from_anchor_elevated"]),
             (run10, PARAMS["run10_adr_elevated"]), (streak, PARAMS["up_close_streak_elevated"])]
    if any(v is not None and v >= t for v, t in highs):
        return "HIGH"
    if any(v is not None and v >= t for v, t in elevs):
        return "ELEVATED"
    return "LOW"


def main():
    con = duckdb.connect()
    print("reading events 2024-01-01..2026-08-25 ...")
    ev = con.sql(f"""
        select symbol, "date" as dt,
          try_cast(json_extract_string(snapshot_json, '$.close') as double) as c,
          try_cast(json_extract_string(snapshot_json, '$.ema21') as double) as e21,
          try_cast(json_extract_string(snapshot_json, '$.adr_pct') as double) as adr
        from '{EVENTS_GLOB}'
        where try_cast("date" as date) between DATE '{DATE_MIN}' and DATE '{DATE_MAX}'
    """).df()
    print("events rows:", len(ev))

    print("reading bhavcopy EQ >= 2022-06-01 ...")
    bh = con.sql(f"""
        select symbol as sym, strptime(trim(date1), '%d-%b-%Y')::DATE as dt,
               try_cast(close_price as double) as c, try_cast(high_price as double) as h,
               try_cast(low_price as double) as l, try_cast(ttl_trd_qnty as double) as v
        from read_csv('{BHAV_GLOB}', header=true, normalize_names=true, union_by_name=true, files_to_sniff=-1)
        where trim(series)='EQ' and strptime(trim(date1), '%d-%b-%Y')::DATE >= DATE '2022-06-01'
    """).df()
    print("bhavcopy rows:", len(bh))

    series = {}
    for sym, g in bh.sort_values("dt").groupby("sym"):
        g = g.dropna(subset=["c"])
        series[sym] = {"t": [d.isoformat() for d in g["dt"]], "c": g["c"].tolist(),
                       "h": g["h"].tolist(), "l": g["l"].tolist(), "v": g["v"].tolist()}

    # EP anchors: per symbol, sorted reacting-session indices (After -> first session after
    # filing_day; Before -> filing_day itself; a session absent from bhavcopy skips forward).
    anchors = {}
    with io.open(ROOT / "design" / "data" / "ep_earnings.jsonl", encoding="utf-8") as f:
        for line in f:
            try:
                e = json.loads(line)
            except Exception:
                continue
            sym, fd, timing = e.get("symbol"), e.get("filing_day"), e.get("timing")
            if not sym or not fd or sym not in series:
                continue
            ts = series[sym]["t"]
            i = bisect_right(ts, fd) if timing == "After" else bisect_right(ts, fd) - 1
            if 0 <= i < len(ts):
                anchors.setdefault(sym, set()).add(i)
    anchors = {s: sorted(v) for s, v in anchors.items()}

    vwap_cache = {}

    def avwap_ext(sym, idx, adr):
        alist = anchors.get(sym)
        if not alist or not adr:
            return None
        j = bisect_right(alist, idx) - 1
        if j < 0:
            return None
        a = alist[j]
        key = (sym, a)
        if key not in vwap_cache:
            s = series[sym]
            ph, pv = [0.0], [0.0]
            for i in range(a, len(s["c"])):
                h3 = (s["h"][i] + s["l"][i] + s["c"][i]) / 3.0
                vv = s["v"][i] or 0.0
                ph.append(ph[-1] + h3 * vv)
                pv.append(pv[-1] + vv)
            vwap_cache[key] = (ph, pv, a)
        ph, pv, a = vwap_cache[key]
        num = ph[idx - a + 1] - ph[0]
        den = pv[idx - a + 1] - pv[0]
        if den <= 0:
            return None
        return (series[sym]["c"][idx] / (num / den) - 1.0) * 100.0 / adr

    buckets = {}
    dropped = {"no_symbol_series": 0, "no_index": 0, "no_forward_5": 0, "no_forward_10": 0}
    na_avwap = 0
    rows = 0
    for sym, dt, c, e21, adr in ev[["symbol", "dt", "c", "e21", "adr"]].itertuples(index=False, name=None):
        rows += 1
        s = series.get(sym)
        if not s:
            dropped["no_symbol_series"] += 1
            continue
        dts = s["t"]
        # event dates come back as datetime.date; series 't' is isoformat strings
        d = dt.isoformat() if hasattr(dt, "isoformat") else str(dt)[:10]
        # bisect-free index via dict
        if not hasattr(main, "_idx"):
            main._idx = {}
        idx = main._idx.setdefault(sym, {t_: i for i, t_ in enumerate(dts)}).get(d)
        if idx is None or idx < 35:
            dropped["no_index"] += 1
            continue
        closes = s["c"]
        e21v = ema_series(closes[max(0, idx - 32):idx + 1], PARAMS["ema_period"])[-1]
        adrs_ema = ((closes[idx] / e21v - 1.0) * 100.0 / adr) if (adr and adr > 0 and e21v) else None
        run10 = ((closes[idx] / closes[idx - 10] - 1.0) * 100.0 / adr) if (adr and adr > 0) else None
        streak = 0
        for i in range(idx, 0, -1):
            if closes[i] > closes[i - 1]:
                streak += 1
            else:
                break
        av = avwap_ext(sym, idx, adr if (adr and adr > 0) else None)
        if av is None:
            na_avwap += 1
        st = state_of(av, adrs_ema, run10, streak)
        key = st or "WITHHELD"
        b = buckets.setdefault(key, {5: [], 10: []})
        if idx + 5 < len(closes) and closes[idx] > 0:
            b[5].append((closes[idx + 5] / closes[idx] - 1.0) * 100.0)
        else:
            dropped["no_forward_5"] += 1
        if idx + 10 < len(closes) and closes[idx] > 0:
            b[10].append((closes[idx + 10] / closes[idx] - 1.0) * 100.0)
        else:
            dropped["no_forward_10"] += 1

    def stats(xs):
        if not xs:
            return None
        n = len(xs)
        return {"n": n, "win_rate": round(sum(1 for x in xs if x > 0) / n * 100.0, 1),
                "mean": round(statistics.fmean(xs), 2), "median": round(statistics.median(xs), 2)}

    out = {"attribution_id": ATTR, "generated_by": "tools/extension_bucket_study.py",
           "protocol": "design/PROTOCOL_V30_BUCKET_20260921.md",
           "population": {"events_rows": rows, "dropped": dropped,
                          "avwap_axis_null_events": na_avwap},
           "floor": FLOOR, "buckets": {}}
    for k in ("LOW", "ELEVATED", "HIGH", "WITHHELD"):
        b = buckets.get(k)
        if not b:
            continue
        out["buckets"][k] = {"+5d": stats(b[5]), "+10d": stats(b[10])}

    def mono(h):
        vals = []
        for k in ("LOW", "ELEVATED", "HIGH"):
            s = (out["buckets"].get(k) or {}).get(h)
            if not s or s["n"] < FLOOR:
                return None
            vals.append(s)
        return (vals[0]["win_rate"] >= vals[1]["win_rate"] >= vals[2]["win_rate"],
                vals[0]["mean"] >= vals[1]["mean"] >= vals[2]["mean"])

    out["monotone"] = {"+5d": mono("+5d"), "+10d": mono("+10d"),
                       "rule": "bar clause (1): win rate AND mean degrade LOW >= ELEVATED >= HIGH at n>=30/bucket"}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("=" * 78)
    for k in ("LOW", "ELEVATED", "HIGH", "WITHHELD"):
        if k in out["buckets"]:
            print(k, "| +5d:", json.dumps(out["buckets"][k]["+5d"]), "| +10d:", json.dumps(out["buckets"][k]["+10d"]))
    print("monotone +5d:", out["monotone"]["+5d"], "| +10d:", out["monotone"]["+10d"])
    print("dropped:", dropped, "| avwap-null events:", na_avwap)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
