#!/usr/bin/env python3
"""Proxy-outcome study - the missing calibration evidence for the fixture proxies + RMV.

The desk renders COIL / ACCUM / THRUST as "EXPERIMENTAL fixture proxies" and RMV as
"EXPERIMENTAL", with decision notes saying "V08-V11 own calibration". The V08/V09/V10 evals are
formula + fixture checks; they grade nothing against forward returns. This study closes that gap:
it computes the desk's DECLARED proxy formulas over the cohort's real history and grades forward
returns, so the ledger can promote, reaffirm or downgrade with numbers.

Declared formulas (exact, from the payload's proxy_formulas / metrics builder):
  atrp20  = mean(true range over 20 sessions) / close * 100
  rvol20  = volume / mean(volume over 20 sessions)
  c1      = % close-to-close move of the session
  coil    = 100 * (1 - min(atrp20, 8) / 8)          # tightness proxy over real atrp20
  accum   = 100 * min(rvol20, 3) / 3                # activity proxy over real rvol20
  thrust  = 100 * min(max(c1, 0), 8) / 8            # range-expansion proxy over the real 1-day move
  RMV     = compute_rmv (v1 import, unmodified) on trailing 60-session windows (declared
            approximation of the desk's own window; the function is the same one the desk uses)

Grades: forward close-to-close returns +1 / +3 / +10 sessions from each observation; win rate,
mean, median by declared band; lift vs the same-name baseline (all observations pooled).
Output: design/data/proxy_outcome_study.json - deterministic; no claims beyond the numbers.
"""
import io, json, os, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import re

from build_theme_matrix import load_canonical_data, compute_rmv  # noqa: E402

ATTR = "attr-satmaps-proxy-outcome-20260921-203"
NEEDED = int(os.environ.get("PROXY_STUDY_SESSIONS", "900"))
WARM = 25          # features ready
FWD = 10           # forward horizon max


def load_js_keys(path):
    txt = io.open(path, encoding="utf-8").read()
    i = txt.index("{", txt.index("="))
    end = txt.rindex("}")
    return list(json.loads(txt[i:end + 1])["bars"].keys())


def bands():
    return {
        "coil": [("COIL>=55 tight", lambda v: v >= 55), ("COIL<55", lambda v: v < 55)],
        "accum": [("ACCUM>=45 loud", lambda v: v >= 45), ("ACCUM<45", lambda v: v < 45)],
        "thrust": [("THRUST>=50", lambda v: v >= 50), ("THRUST<50", lambda v: v < 50)],
        "rmv": [("RMV<=10 ultra", lambda v: v <= 10), ("RMV<=15 tight", lambda v: 10 < v <= 15), ("RMV>15", lambda v: v > 15)],
    }


def stats(xs):
    if not xs:
        return None
    n = len(xs)
    win = sum(1 for x in xs if x > 0) / n * 100
    return {"n": n, "win_rate": round(win, 1), "mean": round(statistics.fmean(xs), 2),
            "median": round(statistics.median(xs), 2)}


def main():
    syms = load_js_keys(os.path.join(ROOT, "design/prototype/rts_ohlc.js"))
    dates, by_sym = load_canonical_data(NEEDED)
    print("loaded", len(dates), "sessions,", len(by_sym), "symbols; cohort:", len(syms))

    out = {"attribution_id": ATTR, "generated_by": "tools/proxy_outcome_study.py",
           "cohort": syms, "sessions": len(dates), "window": "RMV on trailing 60-session windows (declared)",
           "horizons": [1, 3, 10], "families": {}}
    pooled = {}

    for sym in syms:
        s = by_sym.get(sym)
        if not s or len(s.get("closes", [])) < WARM + FWD + 2:
            continue
        closes, highs, lows, vols = s["closes"], s["highs"], s["lows"], s["volumes"]
        n = len(closes)
        obs = {"coil": [], "accum": [], "thrust": [], "rmv": []}
        base = {1: [], 3: [], 10: []}
        for i in range(WARM, n - FWD):
            c = closes[i]
            if not c:
                continue
            trs = []
            for j in range(i - 19, i + 1):
                prev = closes[j - 1]
                trs.append(max(highs[j] - lows[j], abs(highs[j] - prev), abs(lows[j] - prev)))
            atrp20 = (sum(trs) / 20) / c * 100
            vbase = [v for v in vols[i - 20:i] if v]
            rvol20 = (vols[i] / (sum(vbase) / len(vbase))) if vbase else None
            c1 = (closes[i] / closes[i - 1] - 1) * 100 if closes[i - 1] else None
            coil = 100 * (1 - min(atrp20, 8) / 8)
            accum = (100 * min(rvol20, 3) / 3) if rvol20 is not None else None
            thrust = (100 * min(max(c1, 0), 8) / 8) if c1 is not None else None
            rmv, _ = compute_rmv(highs[max(0, i - 59):i + 1], lows[max(0, i - 59):i + 1], closes[max(0, i - 59):i + 1])
            fwd = {}
            for h in (1, 3, 10):
                if i + h < n and closes[i + h]:
                    fwd[h] = (closes[i + h] / c - 1) * 100
            rec = {"coil": coil, "accum": accum, "thrust": thrust, "rmv": rmv, "fwd": fwd}
            for h in (1, 3, 10):
                if h in fwd:
                    base[h].append(fwd[h])
            for k in obs:
                if rec[k] is not None:
                    obs[k].append(rec)

        out["families"][sym] = {"observations": len(obs["coil"])}
        for k, rules in bands().items():
            for label, pred in rules:
                for h in (1, 3, 10):
                    xs = [o["fwd"][h] for o in obs[k] if h in o["fwd"] and pred(o[k])]
                    if xs:
                        pooled.setdefault(k, {}).setdefault(label, {}).setdefault(h, []).extend(xs)
        for h in (1, 3, 10):
            pooled.setdefault("baseline", {}).setdefault("all", {}).setdefault(h, []).extend(base[h])

    graded = {}
    for k, rules in pooled.items():
        graded[k] = {}
        for label, hs in rules.items():
            graded[k][label] = {("+%dd" % h): stats(hs[h]) for h in hs}
    out["graded"] = graded

    os.makedirs(os.path.join(ROOT, "design/data"), exist_ok=True)
    with io.open(os.path.join(ROOT, "design/data/proxy_outcome_study.json"), "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    def lift(key, label, h):
        a = graded[key][label].get("+%dd" % h)
        b = graded["baseline"]["all"].get("+%dd" % h)
        if a and b:
            return "lift %+.1fpp" % (a["win_rate"] - b["win_rate"])
        return ""

    print("baseline +3d:", json.dumps(graded["baseline"]["all"]["+3d"]))
    for k in ("coil", "accum", "thrust", "rmv"):
        for label in graded[k]:
            print(k, "|", label, "| +3d:", json.dumps(graded[k][label]["+3d"]), "|", lift(k, label, 3),
                  "| +10d:", json.dumps(graded[k][label]["+10d"]), "|", lift(k, label, 10))
    print("wrote design/data/proxy_outcome_study.json")


if __name__ == "__main__":
    main()
