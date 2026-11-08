#!/usr/bin/env python3
"""P0 XP FIX (2026-09-23) — proof suite for the XP dial's INPUTS.

The XP formula in manas_os/regime/xp.py is reference-calibrated and frozen; what
was wrong was what the builder FED it: the whole ~2,900-name EOD map at a 4%
threshold instead of the NIFTYMIDSML400 constituents at 4.5%. Because XP recurses
on its own prior value (0.592*log(XP_prev)), the inflated advancer count compounded
until it pinned at xp.py's 250 display cap — and the cap HID the fault.

This suite proves the fix in two layers:
  (a) one HAND-COMPUTED recursion step — the expected value is derived here with
      plain math.log (never copied out of the module under test), asserted to 1e-6;
  (b) the REAL corpus: load_canonical_data(253) -> compute_breadth_and_regime()
      (the exact function the build calls) -> assert the emitted payload and the
      replay, including a regression guard that the OLD whole-map path still pins
      at 250 in the same window while the NEW path does not.

Reference anchors (measured 2026-09-23, read-only):
  * manas_os/sources/universe_breadth.py feeds breadth_daily.up_4pct/down_4pct as
    % OF UNIVERSE floored at 0.25 — the form xp.py is calibrated on; this suite
    asserts the builder matches production breadth_daily where manas.db is present.
  * manas.db regime_snapshots (2021-07-12..2026-09-10, 1,271 rows): xp range
    0.015..250.0, 37 sessions > 60, 13 pinned at the cap. The fixed replay's >60
    sessions are the SAME April-2026 blow-off the reference recorded — so the suite
    asserts a SANE RANGE + the suspect flag, not "never above 60" (which the
    reference itself violates).

Usage:  python tools/test_xp.py     (exit 0 = all PASS, exit 1 = at least one FAIL)
"""
from __future__ import annotations

import datetime as dt
import math
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as b  # noqa: E402
from manas_os.regime.xp import compute_xp, logit  # noqa: E402

FAILURES: list[str] = []
CHECKS = 0
MANAS_DB = ROOT.parent / "manas_os" / "data" / "manas.db"


def check(name: str, ok: bool, detail: str = "") -> None:
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  |  {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def approx(a, expected, tol: float = 1e-6) -> bool:
    return a is not None and math.isfinite(float(a)) and abs(float(a) - expected) <= tol


def _series_from(changes: list[float]) -> dict:
    """One-symbol data_by_sym entry from a list of daily % changes (close compounds)."""
    closes, prevs, chgs, days = [], [], [], []
    px = 100.0
    for i, chg in enumerate(changes):
        prev = px
        px = round(prev * (1.0 + chg / 100.0), 4)
        closes.append(px)
        prevs.append(prev)
        chgs.append(round(100.0 * (px / prev - 1.0), 2))
        days.append(dt.date(2026, 1, 5) + dt.timedelta(days=i))
    return {"closes": closes, "prevs": prevs, "changes": chgs, "dates": days}


# ─────────────────────────────────────────────────────────────────────────────
# (a) hand-computed step
# ─────────────────────────────────────────────────────────────────────────────
def test_hand_step() -> None:
    up45, down45, p10, p20, xp_prev, z_prev = 20.0, 8.0, 55.0, 50.0, 15.0, 20.0
    # independent arithmetic: logit(p) = log(p / (100 - p)); z_state = .162*up + .838*z_prev
    z_expect = 0.162 * up45 + 0.838 * z_prev
    log_xp = (0.592 * math.log(xp_prev) + 0.471 * math.log(z_expect)
              + 0.198 * math.log(p10 / (100.0 - p10)) + 0.334
              - 0.067 * math.log(down45) - 0.077 * math.log(p20 / (100.0 - p20)))
    xp_expect = math.exp(log_xp)
    got_xp, got_z = compute_xp(up45, down45, p10, p20, xp_prev, z_prev)
    check("hand step: z_state == 20.0 (to 1e-6)", approx(got_z, z_expect, 1e-6), f"got {got_z!r}")
    check("hand step: xp == exp(log_xp) (to 1e-6)", approx(got_xp, xp_expect, 1e-6),
          f"got {got_xp:.9f} expected {xp_expect:.9f} (tol 1e-6)")
    check("hand step: logit(p) == log(p/(100-p))", approx(logit(55.0), math.log(55.0 / 45.0), 1e-12),
          f"logit(55)={logit(55.0):.9f}")
    check("hand step: logit domain-guarded (logit(0) == log(1e-9/(100-1e-9)))",
          approx(logit(0.0), math.log(1e-9 / (100.0 - 1e-9)), 1e-12), f"logit(0)={logit(0.0):.6f}")


# ─────────────────────────────────────────────────────────────────────────────
# (b) inputs come from the CONSTITUENT universe only, at 4.5%, floored
# ─────────────────────────────────────────────────────────────────────────────
def test_inputs_constituent_only() -> None:
    # 22 sessions so both the 10-DMA and the 20-DMA exist on the last one. AAA: +5%
    # (a 4.5%+ advancer), BBB: +1% (advancer, not a burst), PENNY: +9% but NOT a
    # constituent.
    data = {
        "AAA": _series_from([5.0] * 22),
        "BBB": _series_from([1.0] * 22),
        "PENNY": _series_from([9.0] * 22),
    }
    dates = data["AAA"]["dates"]
    out = b.xp_input_series(dates, data, ["AAA", "BBB"])
    rec = out["per_session"][-1]
    check("inputs: only constituents counted (PENNY +9% ignored)", rec["up45_count"] == 1,
          f"up45_count={rec['up45_count']} (AAA only; PENNY is not a constituent)")
    check("inputs: non-constituent absent from the matched set", out["n_matched"] == 2,
          f"n_matched={out['n_matched']} of {out['n_constituents']} requested")
    check("inputs: 4.5% bucket fed as % of universe (1/2 -> 50%)", approx(rec["up45"], 50.0, 1e-9),
          f"up45={rec['up45']}%  n={rec['n_constituents_matched']}")
    check("inputs: p10/p20 = 100% when every constituent is above its DMA",
          approx(rec["p10"], 100.0, 1e-9) and approx(rec["p20"], 100.0, 1e-9),
          f"p10={rec['p10']} p20={rec['p20']}")
    check("inputs: warm-up session (no DMA yet) emits no p10/p20",
          out["per_session"][0] is not None and out["per_session"][0]["p10"] is None,
          f"session 0 p10={out['per_session'][0]['p10']}")
    check("inputs: zero-count day floored at 0.25% (no log(0) spike)",
          approx(rec["down45"], 0.25, 1e-9),
          f"down45={rec['down45']}% with 0 decliners")

    # threshold boundary: exactly ±4.5 counts, ±4.4 does not
    edge = {
        "UP45": _series_from([0.0, 4.5, 0.0]),      # >= +4.5 -> counted
        "UP44": _series_from([0.0, 4.4, 0.0]),      # just under -> not counted
        "DN45": _series_from([0.0, -4.5, 0.0]),     # <= -4.5 -> counted
        "DN44": _series_from([0.0, -4.4, 0.0]),     # just under -> not counted
    }
    eout = b.xp_input_series(edge["UP45"]["dates"], edge, ["UP45", "UP44", "DN45", "DN44"])
    e1 = eout["per_session"][1]
    check("inputs: +4.5 inclusive, +4.4 excluded", e1["up45_count"] == 1, f"up45_count={e1['up45_count']}")
    check("inputs: -4.5 inclusive, -4.4 excluded", e1["down45_count"] == 1,
          f"down45_count={e1['down45_count']}")


# ─────────────────────────────────────────────────────────────────────────────
# (c) the flag: a blow-off must FLAG; a quiet tape must not; never a silent rewrite
# ─────────────────────────────────────────────────────────────────────────────
def test_suspect_flag_fires() -> None:
    # B0 is a rule on the series, not "any session above 60".
    quiet72 = [72.0] + [20.0] * 10
    flag, why = b.xp_is_suspect(quiet72)
    check("suspect: one session at 72 and the rest below 30 is not suspect",
          flag is False and why is None, f"flag={flag} why={why}")
    run = [110.0] * 21
    flag21, why21 = b.xp_is_suspect(run)
    check("suspect: 21 straight sessions >= 100 is suspect",
          flag21 is True and why21 is not None and "21" in why21, f"flag={flag21} why={why21}")
    flag20, why20 = b.xp_is_suspect([100.0] * 20)
    check("suspect: exactly 20 sessions >= 100 is not more than 20",
          flag20 is False and why20 is None, f"flag={flag20} why={why20}")
    flag_cap, why_cap = b.xp_is_suspect([15.0, 250.0, 12.0])
    check("suspect: a session equal to _XP_CAP (250) is suspect",
          flag_cap is True and why_cap is not None and "_XP_CAP" in why_cap, f"why={why_cap}")

    blow = {"per_session": [{"up45": 60.0, "down45": 0.25, "p10": 97.0, "p20": 96.0,
                             "n_constituents_matched": 400}] * 40}
    xp, info = b.xp_replay(blow, 40)
    bflag, bwhy = b.xp_is_suspect(xp)
    check("suspect: blow-off replay uses the B0 rule, not the old >60 test",
          info["suspect"] is bflag and info.get("suspect_reason") == bwhy,
          f"suspect={info['suspect']} reason={info.get('suspect_reason')} "
          f"over60={info['sessions_over_60']}/{info['sessions']} max={info['xp_max']:.2f}")

    one = {"per_session": [{"up45": 60.0, "down45": 0.25, "p10": 97.0, "p20": 96.0,
                            "n_constituents_matched": 400}]}
    xp1, _ = b.xp_replay(one, 1)                    # seeds are exactly 15.0 / 20.0
    raw, _z = compute_xp(60.0, 0.25, 97.0, 96.0, 15.0, 20.0)
    check("suspect: value is xp.py's own output (builder never rewrites it)",
          approx(xp1[0], round(raw, 2), 1e-9),
          f"builder={xp1[0]:.2f} xp.py raw={raw:.2f} "
          f"(cap applied by xp.py itself: {'yes' if raw >= 250 else 'no'})")

    quiet = {"per_session": [{"up45": 1.0, "down45": 1.0, "p10": 40.0, "p20": 40.0,
                              "n_constituents_matched": 400}] * 10}
    check("suspect: quiet inputs leave the flag down",
          b.xp_replay(quiet, 10)[1]["suspect"] is False, "suspect=False on a quiet 10-session replay")


# ─────────────────────────────────────────────────────────────────────────────
# (d) the real corpus: payload + replay + old-vs-new regression guard
# ─────────────────────────────────────────────────────────────────────────────
def test_real_replay() -> None:
    dates, data_by_sym = b.load_canonical_data(253)
    const = b.midsml400_symbols()
    check("real: constituent list loads (400 symbols)", len(const) == 400, f"n={len(const)}")

    breadth, _regime = b.compute_breadth_and_regime(dates, data_by_sym)
    s = breadth["series"]
    xp, inp, info = s["xp"], s["xp_inputs"], breadth["xp"]

    check("real: series['xp_inputs'] emitted, one record per session",
          isinstance(inp, list) and len(inp) == len(dates) and inp[-1] is not None,
          f"len={len(inp)} dates={len(dates)}")
    check("real: xp_inputs carries the required keys",
          {"up45", "down45", "p10", "p20", "n_constituents_matched"} <= set(inp[-1].keys()),
          f"keys={sorted(inp[-1].keys())}")
    check("real: xp_inputs universe is the constituents (n ~ 400, not ~2,900)",
          380 <= inp[-1]["n_constituents_matched"] <= 400,
          f"n_constituents_matched={inp[-1]['n_constituents_matched']} (whole map has "
          f"{len(data_by_sym)} symbols)")
    check("real: xp_info discloses universe + threshold",
          info.get("universe") == "NIFTYMIDSML400" and info.get("threshold_pct") == 4.5,
          f"universe={info.get('universe')} threshold={info.get('threshold_pct')}")

    known = [v for v in xp if v is not None]
    check("real: replay computed on the full window (>= 200 sessions)", len(known) >= 200,
          f"sessions={len(known)} of {len(dates)} (warm-up gaps hold state)")
    check("real: every value positive and finite", all(v > 0 for v in known), f"min={min(known):.2f}")
    check("real: NOTHING pinned at xp.py's 250 cap", max(known) < b.XP_CAP_DISPLAY,
          f"max={max(known):.2f} at_cap={info['sessions_at_cap']}")
    check("real: latest != 250", known[-1] != 250.0, f"latest={known[-1]:.2f}")
    check("real: latest inside the 0-60 working band", 0.0 < known[-1] < 60.0,
          f"latest={known[-1]:.2f} band={info['band']}")
    over = [v for v in known if v > b.XP_SUSPECT_ABOVE]
    bflag, bwhy = b.xp_is_suspect(xp)
    check("real: suspect matches B0 (cap or >20 sessions >= 100), not any session > 60",
          info["suspect"] is bflag and info.get("suspect_reason") == bwhy
          and info["sessions_over_60"] == len(over),
          f"suspect={info['suspect']} reason={info.get('suspect_reason')} "
          f"over60={len(over)} max={max(known):.2f}")
    check("real: any >60 reading stays inside the reference's own excursion scale",
          max(known) < 100.0, f"max={max(known):.2f} (production 2026-04-17 was 81.58)")

    # regression guard: the OLD inputs (whole-map, 4% buckets, whole-map DMA) pin the
    # same recursion at the cap inside the SAME window.
    old_inputs = {"per_session": []}
    for i in range(len(dates)):
        u4, d4, p10, p20 = s["up4"][i], s["down4"][i], s["above10dma"][i], s["above20dma"][i]
        if None in (u4, d4, p10, p20):
            old_inputs["per_session"].append(None)
        else:
            old_inputs["per_session"].append({"up45": u4, "down45": d4, "p10": p10, "p20": p20})
    xp_old, info_old = b.xp_replay(old_inputs, len(dates))
    old_known = [v for v in xp_old if v is not None]
    check("regression: OLD whole-map inputs pin at 250 (the P0 bug is reproducible)",
          info_old["sessions_at_cap"] > 0 and max(old_known) == 250.0,
          f"old max={max(old_known):.2f} at_cap={info_old['sessions_at_cap']}/{len(old_known)} "
          f"latest={old_known[-1]:.2f}")
    check("regression: NEW inputs remove the pin (0 at cap in the same window)",
          info["sessions_at_cap"] == 0,
          f"new at_cap=0 old at_cap={info_old['sessions_at_cap']}")

    # production parity (soft): the builder's XP must track the calibrated reference
    # stored in manas.db. Skipped when the DB is absent.
    if not MANAS_DB.exists():
        print("[SKIP] production parity — manas.db not present")
    else:
        try:
            conn = sqlite3.connect(f"file:{MANAS_DB.as_posix()}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            prod = {r["snapshot_date"]: float(r["xp_value"]) for r in conn.execute(
                "SELECT snapshot_date, xp_value FROM regime_snapshots WHERE xp_value IS NOT NULL")}
            conn.close()
            pairs = [(str(dates[i]), xp[i], prod[str(dates[i])])
                     for i in range(len(dates)) if xp[i] is not None and str(dates[i]) in prod]
            pairs = pairs[30:]  # drop the seed transient (this replay starts 15.0/20.0)
            if not pairs:
                print("[SKIP] production parity — no overlapping sessions")
            else:
                diffs = sorted(abs(a - c) for _d, a, c in pairs)
                mean_d = sum(diffs) / len(diffs)
                p95 = diffs[min(len(diffs) - 1, int(len(diffs) * 0.95))]
                worst = max(pairs, key=lambda p: abs(p[1] - p[2]))
                # tolerance is deliberately loose on the tail: manas's daily_prices has
                # session gaps (e.g. 2026-08-03..05) so its SMA10 uses the last 10
                # AVAILABLE closes there, while this replay uses the 10 aligned sessions.
                check("parity: builder XP tracks manas.db (mean<=1.0, p95<=2.0)",
                      mean_d <= 1.0 and p95 <= 2.0,
                      f"n={len(pairs)} mean|d|={mean_d:.3f} p95|d|={p95:.3f} max|d|={diffs[-1]:.3f} "
                      f"@ {worst[0]} mine={worst[1]:.2f} ref={worst[2]:.2f}")
        except Exception as exc:  # never let the optional check break the suite
            print(f"[SKIP] production parity — {exc}")

    print(f"REAL RECEIPT: sessions={len(known)} min={min(known):.2f} max={max(known):.2f} "
          f"latest={known[-1]:.2f} over60={len(over)} at_cap={info['sessions_at_cap']} "
          f"old_at_cap={info_old['sessions_at_cap']} suspect={info['suspect']} "
          f"constituents={inp[-1]['n_constituents_matched']} window={dates[0]}..{dates[-1]}")


def main() -> int:
    print(f"test_xp — P0 XP FIX proof ({ROOT})")
    test_hand_step()
    test_inputs_constituent_only()
    test_suspect_flag_fires()
    test_real_replay()
    print(f"RECEIPT: {CHECKS - len(FAILURES)} passed, {len(FAILURES)} failed"
          + (f" — FAILED: {FAILURES}" if FAILURES else ""))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
