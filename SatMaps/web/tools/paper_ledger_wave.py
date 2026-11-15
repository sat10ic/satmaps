#!/usr/bin/env python3
"""Forward paper ledger for the trade-management candidates of the ride-the-wave study (14 Nov 2026). No real orders. Separate from
paper_ledger.py, paper_ledger_asym.py and paper_ledger_who.py (their rows and rules are untouched). Modelled on paper_ledger_who.py: same
cost, R accounting, fingerprint check and kept-as-written finished rows; the same-day control is the study's (same recipe, same evening,
same-volatility stocks).

The study (design/RIDE_THE_WAVE_2026-11-14.md, design/data/ride_the_wave.json, audited) is EXPLORATORY: 576 cells, 0 survive the many-tests
correction, no recipe is an edge. These lanes exist so that sessions after 13 Nov 2026 can judge the candidates it surfaced. Entries, stops
and exits are wave_core's functions called exactly as tools/research/ride_the_wave.py calls them (nothing re-implemented); the one
forward difference is stated in FORWARD_DIFF.

Rows: waiting (no session after the signal yet) -> order working / waiting for confirmation / entry next open -> expired / not working /
no confirmation / not taken / open (half sold) / exit pending -> closed. Finished rows are kept as first written; they may gain the
same-day control once, when it becomes known (50 sessions after the signal evening).

The pools read only the NSE daily files (sec_bhavdata_full: prices, volume, turnover, delivered quantity, number of trades), so unlike
the who-is-buying lanes they fill from the cloud evening run (web/tools/cloud_sync.py) as soon as new daily files are synced.
Usage: BHAV=<folder> python3 web/tools/paper_ledger_wave.py                     (writes web/public/data + design/data)
       BHAV=<folder> python3 web/tools/paper_ledger_wave.py --out FILE          (same rules, writes FILE only)
       BHAV=<folder> python3 web/tools/paper_ledger_wave.py --dry-run 2026-06-01 FILE   (check only: signals from that date, FILE outside the repo)
"""
# ============================================================================================================== FROZEN 14 Nov 2026
# Lanes, pools, recipes, cost, bounds, the control and the read rule are FROZEN as of 14 Nov 2026 (before any signal of these lanes exists).
# Do not edit this block, or the functions and constants in the fingerprint, without starting a NEW ledger file.
LANES = {
    "C3R_REF": {"pool": "C3R", "recipe": "E1S1X1A0", "role": "reference",
                "words": "C3R pool, the study's reference recipe: buy-stop at the 20-session high + 0.1% (10 sessions), stop at the lowest low of the 5 sessions before the fill, half at +3R, rest trailed"},
    "C3R_TRAIL": {"pool": "C3R", "recipe": "E1S3X4A0", "role": "candidate", "vs": "C3R_REF",
                  "words": "C3R pool: same buy-stop; no price stop for the first 3 sessions, then 2 normal days under the entry; out next open on a close 3 normal days under the highest close, or if not up 3% after 7 sessions"},
    "C3R_TRAIL_NOTIME": {"pool": "C3R", "recipe": "E1S3X3A0", "role": "candidate", "vs": "C3R_REF",
                         "words": "C3R_TRAIL without the time stop (the study: a third of the 20% winners were still under +3% after 10 sessions)"},
    "COMBO_REF": {"pool": "OWNER_COMBO", "recipe": "E1S1X1A0", "role": "reference",
                  "words": "owner's combination (stage 1 or early stage 2 + C3R + delivery footprint), the reference recipe"},
    "COMBO_CONFIRM_TRAIL": {"pool": "OWNER_COMBO", "recipe": "E3S1X3A0", "role": "candidate", "vs": "COMBO_REF",
                            "words": "owner's combination: enter at the next open after a 5%+ up close on 1.5x median volume within 10 sessions; stop at the 5-session low; out next open on a close 3 normal days under the highest close"},
    "VOL_TRAIL": {"pool": "ALL_VOLATILE", "recipe": "E1S3X4A0", "role": "control", "beside": "C3R_TRAIL",
                  "words": "control pool (normal day in the top fifth of the universe that evening) on C3R_TRAIL's recipe: tells whether the recipe or the pool does the work"},
}
POOLS = {"C3R": "combo_core.evening_flags C3R: 3+ days of +10% in the prior 250 sessions, none in the last five (study 3)",
         "OWNER_COMBO": "combo_core.pool_member OWNER_COMBO: (S1 or S2E) and C3R and PP (tape footprint from delivered quantity, number of trades and turnover)",
         "ALL_VOLATILE": "score_day normal day at or above the 80th percentile (np.percentile, linear) of the universe's normal days that evening"}
SIGNALS_AFTER = "2026-11-13"      # a signal counts only if its evening is after the 13 Nov 2026 close
UNIT = ("every first entry of the pool (combo_core.first_entry: in the pool on the evening and in none of the 20 evenings before), ANDed with "
        "explosion_core.universe_mask, on an evening stalk_core.score_day scores; paper is free, so there is no pick limit")
NO_ADD = "no add-on (A0) in any lane: the audit showed add-on cells are not comparable per rupee deployed"
COST_PCT = 0.40
HORIZON_WORDS = "40 sessions from the fill session (the fill bar counts); a trade still open is sold at the close of the 40th"
BOUND = ("buy-stop fill day (E1 lanes): the pessimistic bound (the fill bar's low counts against the stop; a fill bar opening at or under the stop "
         "sells at that open) is the headline; the optimistic bound (wave_core.walk opt=True) is recorded beside it. E3 enters at an open: one bound")
FORWARD_DIFF = ("E3 only: the study refused E3 entries later than session T-40 of its store (so every trade had 40 sessions); forward, an entry on "
                "any printed session is taken (wave_core.entry_e3 last_entry = T) and walked as sessions print. Everything else as the study")
CONTROL_RULE = ("same recipe, same signal evening, on every universe stock of that evening in the row's normal-day band (combo_core.adr_band of "
                "wave_core.adr_all on the signal evening): mean net % of entry and mean net R of that band's filled trades (pessimistic bound), used "
                "only with 3+ trades (the study's same-volatility control); known once 50 sessions have printed after the evening")
READ_AT = 60
READ_RULE = ("Each lane is read once, on its first 60 filled trades in signal-date order (then fill date, then symbol), when all 60 have closed AND no row of the lane with a "
             "signal date on or before the 60th trade's signal date is still pending (waiting, order working, waiting for confirmation, entry next "
             "open), since such a row could still fill and displace one of the 60 (finality guard, added 15 Nov 2026). Unit: net % of entry per trade after the 0.40% cost, pessimistic bound. A candidate lane (C3R_TRAIL, C3R_TRAIL_NOTIME, COMBO_CONFIRM_TRAIL) "
             "is KEPT only if all three hold: (a) its mean net % of entry per trade has a 90% range above zero (asym_core.boot over the series of "
             "signal-evening means: 10-session blocks, 2,000 draws, seed 11); (b) it beats its pool's reference lane (C3R_REF, COMBO_REF): the "
             "per-evening difference of mean net % (candidate minus reference, evenings up to the 60th trade's signal evening where both have trades) "
             "has a 90% range above zero, read only when every reference trade of those evenings has closed and no reference row of those evenings is still pending; (c) its mean net % per trade without "
             "every trade of its five best stocks (largest summed gross % of entry, the study's top-five rule) is above zero. A range that cannot be "
             "formed (fewer than 20 evenings) is not above zero. Otherwise DROPPED. Reference lanes and VOL_TRAIL are reported at the same read but "
             "are not kept or dropped; VOL_TRAIL beside C3R_TRAIL (same recipe) says whether the recipe or the pool does the work. Set 14 Nov 2026, "
             "before any signal of these lanes existed.")
CTRL_AFTER = 50
PENDING = ("waiting", "order working", "waiting for confirmation", "entry next open")     # a row that may still fill
FINGERPRINT = "fecb515537d23480"
FINGERPRINT_HISTORY = [{"fingerprint": "017e9decdd329df0", "from": "2026-11-14", "to": "2026-11-15"},
                       {"fingerprint": None, "from": "2026-11-15", "reason": "finality guard added to the read rule (audit finding): a pending row with an earlier signal could fill later and displace one of the first 60; changed with 0 rows in every lane, before any signal existed (first possible signal: the evening of 16 Nov 2026)"}]
# ==================================================================================================================================
import hashlib, inspect, json, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research"))
import stalk_core
from stalk_core import score_day, PUB, DATA
import chain_fix_rerun as CFR
import asym_core as A
import explosion_core as X
import combo_core as K
import wave_core as W
warnings.simplefilter("ignore", RuntimeWarning)
OUT, KEEP = PUB / "paper_ledger_wave.json", DATA / "paper_ledger_wave.json"
FINISHED = ("closed", "expired", "not working", "no confirmation", "not taken")
STATUSES = ("waiting", "order working", "waiting for confirmation", "entry next open", "expired", "not working", "no confirmation", "not taken",
            "open", "exit pending", "closed")


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- rule functions (in the fingerprint)
class Ctx: pass


def build_ctx(P):
    """whole-panel arrays: explosion_core history, combo_core context WITHOUT feed rows (C3R, STAGE12 and PP read none), normal day, volume ratio"""
    c = Ctx(); ev = X.events(P); c.Xc = X.precompute(P, ev); c.C = K.context(P, c.Xc)
    c.ADR = W.adr_all(P); c.VX = W.volx_all(P)
    return c


def pool_flags(P, c, t, S):
    """(universe, {pool: bool over N}) on evening t, as ride_the_wave.build"""
    U = X.universe_mask(P, t, S); f, _ = K.evening_flags(P, t, S, U, c.C)
    a = S["adr"]; ua = a[U & np.isfinite(a)]
    vol = U & np.isfinite(a) & (a >= np.percentile(ua, 80)) if ua.size else np.zeros(P.N, bool)
    return U, {"C3R": f["C3R"], "OWNER_COMBO": K.pool_member(f, "OWNER_COMBO"), "ALL_VOLATILE": vol}


def recipe_trades(P, c, recipe, t, js):
    """entry and initial stop of recipe on evening t for stocks js, exactly as ride_the_wave.entries (E3: last_entry = T, FORWARD_DIFF)"""
    e_, s_ = recipe[:2], recipe[2:4]; js = np.asarray(js, int); adr_t = c.ADR[t, js]
    if e_ == "E1": e = W.entry_e1(P, t, js, adr_t, s_)
    elif e_ == "E3": e = W.entry_e3(P, t, js, c.ADR, c.VX, last_entry=P.T)
    else: raise ValueError(recipe)
    entry_ok = e["ok"].copy(); ok = e["ok"].copy()
    if e.get("stop") is not None: st = np.asarray(e["stop"], float)
    else:
        st = np.full(js.size, np.nan); ii = np.where(ok)[0]
        if ii.size:
            s, ok_ = W.stop_levels(P, s_, js[ii], e["d"][ii], e["entry"][ii], e["adr"][ii]); st[ii] = s; ok[ii] &= ok_
    return {"js": js, "ok": ok, "entry_ok": entry_ok, "d": np.asarray(e["d"], int), "entry": np.asarray(e["entry"], float), "stop": st,
            "adr": np.asarray(e["adr"], float), "dec": np.asarray(e["dec"], int)}


def walk_trades(P, recipe, js, d, entry, stop, adr, opt=False):
    """wave_core.windows + wave_core.walk, no add-on"""
    Wn = W.windows(P, js, d); free = W.S3_FREE if recipe[2:4] == "S3" else 0
    return Wn, W.walk(Wn, entry, stop, adr, recipe[4:6], add=False, free=free, opt=opt)


def control_bands(P, c, recipe, t, U):
    """{band: (mean net %, mean net R, trades)} of recipe on every universe stock of evening t (bands with 3+ trades); None until known"""
    if t + CTRL_AFTER > P.T - 1: return None
    js = np.where(U)[0]; tr = recipe_trades(P, c, recipe, t, js); ii = np.where(tr["ok"])[0]; out = {}
    if ii.size == 0: return out
    _, wk = walk_trades(P, recipe, js[ii], tr["d"][ii], tr["entry"][ii], tr["stop"][ii], tr["adr"][ii])
    band = K.adr_band(c.ADR[t, js[ii]])
    for b in np.unique(band[band >= 0]):
        m = band == b
        if m.sum() >= 3: out[int(b)] = (float(wk["net_pct"][m].mean()), float(wk["net_R"][m].mean()), int(m.sum()))
    return out


def day_means(rows, key="net_pct"):
    d = {}
    for r in rows: d.setdefault(r["signal_date"], []).append(r[key])
    return {k: float(np.mean(v)) for k, v in sorted(d.items())}


def read_lane(rows, ref_rows=None):
    """the frozen read for one lane (ref_rows: its pool's reference lane, candidates only)"""
    filled = sorted([r for r in rows if r.get("fill_date")], key=lambda r: (r["signal_date"], r["fill_date"], r["sym"]))
    co = filled[:READ_AT]; cl = [r for r in co if r["status"] == "closed"]
    allc = [r for r in rows if r["status"] == "closed"]
    res = {"read_at": READ_AT, "cohort_filled": len(co), "cohort_closed": len(cl), "closed_all": len(allc),
           "mean_net_pct_closed": round(float(np.mean([r["net_pct"] for r in allc])), 4) if allc else None,
           "mean_net_R_closed": round(float(np.mean([r["net_R"] for r in allc])), 4) if allc else None}
    ready = len(cl) == READ_AT
    ref = None
    if ready:
        last = co[-1]["signal_date"]
        res["pending_on_or_before_cutoff"] = sum(r["status"] in PENDING and r["signal_date"] <= last for r in rows)
        ready = res["pending_on_or_before_cutoff"] == 0
    if ready and ref_rows is not None:
        ref = [r for r in ref_rows if r.get("fill_date") and r["signal_date"] <= last]
        res["reference_trades_to_close"] = sum(r["status"] != "closed" for r in ref)
        res["reference_pending_on_or_before_cutoff"] = sum(r["status"] in PENDING and r["signal_date"] <= last for r in ref_rows)
        ready = res["reference_trades_to_close"] == 0 and res["reference_pending_on_or_before_cutoff"] == 0
    res["ready"] = ready
    if not ready: return res
    own = day_means(cl); a = A.boot(list(own.values()))
    per = {}
    for r in cl: per[r["sym"]] = per.get(r["sym"], 0.0) + r["gross_pct"]
    top = sorted(per, key=lambda s: (-per[s], s))[:5]; rest = [r["net_pct"] for r in cl if r["sym"] not in top]
    w5 = float(np.mean(rest)) if rest else None
    res.update({"own_net_pct_per_evening": a, "mean_net_pct_per_trade": round(float(np.mean([r["net_pct"] for r in cl])), 4),
                "top5_stocks": top, "net_pct_per_trade_without_top5": round(w5, 4) if w5 is not None else None})
    if ref_rows is not None:
        rd = day_means(ref); diff = [own[k] - rd[k] for k in own if k in rd]; b = A.boot(diff)
        res["minus_reference_per_evening"] = b
        res["keep"] = bool(a and a["lo"] > 0 and b and b["lo"] > 0 and w5 is not None and w5 > 0)
        res["verdict"] = "KEPT" if res["keep"] else "DROPPED"
    return res


# ---------------------------------------------------------------- fingerprint
RULE_FUNCS = (build_ctx, pool_flags, recipe_trades, walk_trades, control_bands, day_means, read_lane)


def fingerprint():
    parts = (LANES, POOLS, PENDING, SIGNALS_AFTER, UNIT, NO_ADD, COST_PCT, HORIZON_WORDS, BOUND, FORWARD_DIFF, CONTROL_RULE, READ_RULE, READ_AT, CTRL_AFTER,
             dict(W.WORDS), W.HORIZON, W.LB, W.COST, W.VALID, W.TRIG_X, W.CONF_UP, W.CONF_VOL, W.CONF_WIN, W.S2_ADR, W.S3_FREE, W.X3_ADR, W.X4_K, W.X4_MIN,
             K.GAP, K.T_STAGE0, K.ADR_BANDS, K.PP_ACC, K.PP_DS_PP, K.PP_TK, K.MA_N, K.MA_MIN, K.SLOPE_LAG, A.FLOOR_ADR, A.CEIL_ADR, A.COST, X.MIN_PRICE,
             md5(H / "wave_core.py"), md5(H / "asym_core.py"),
             *(inspect.getsource(f) for f in (W.adr_all, W.volx_all, W.fillable_open, W.buystop_fill, W.entry_e1, W._first_u, W._from_u, W.entry_e3,
                                              W.stop_levels, W.windows, W.walk, K.standing_order, K.trig_bs20, K.first_entry, K.evening_flags, K.pool_member,
                                              K.context, K.adr_band, K.stages, K.pp_parts, K.n10_prior, K.char_class, K.resting, A.apply_bounds, A.boot,
                                              A.universe, X.universe_mask, X.events, X.precompute, score_day, stalk_core.load_panel, CFR.fix_chain)),
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- display helpers (not rules: what a row shows)
def r6(x): return None if x is None or not np.isfinite(x) else round(float(x), 6)
def rp(x): return None if x is None or not np.isfinite(x) else round(float(x), 4)


def stop_path(P, Wn, i, entry, stop0, adr, recipe, f, d, upto):
    """per printed session k = 0..upto: [date, stop in force (None while S3 has none), X3/X4 exit line on the close (None for X1)], and the
    close signal of each session ('trail', 'time stop', None). Replays the walk's bar rules for display; the result fields come from walk."""
    x_ = recipe[4:6]; free = W.S3_FREE if recipe[2:4] == "S3" else 0
    L, C = Wn["L"][i], Wn["C"][i]; r = entry - stop0; cur = stop0; trail = False; hc = -np.inf; path, sigs = [], []
    for k in range(upto + 1):
        b = W.LB + k; c = C[b]
        if not np.isfinite(c): continue
        if x_ == "X1" and trail:
            lw = L[b - 5:b]
            if np.isfinite(lw).any(): cur = max(cur, float(np.nanmin(lw)))
        line, sig = None, None
        if x_ in ("X3", "X4"):
            hc = max(hc, c); line = hc * (1 - W.X3_ADR * adr / 100)
            if c < line: sig = "trail"
            if x_ == "X4" and k == W.X4_K and c < entry * (1 + W.X4_MIN): sig = "time stop" if sig is None else "trail and time stop"
        if x_ == "X1" and c >= entry + 2 * r: trail = True
        path.append([P.dates[d + k], rp(cur * f) if k >= free else None, rp(line * f) if line is not None else None]); sigs.append(sig)
    return path, sigs


def exit_words(reason, gap, prev_sig, x_, last_k):
    if reason == 0: return "opened under the stop: sold at the open" if gap else "stop: sold at the stop"
    if reason == 1: return {"trail": "close 3 normal days under the highest close: sold at the next open", "time stop": "not up 3% after 7 sessions: sold at the next open",
                            "trail and time stop": "trail and time stop on the same close: sold at the next open"}.get(prev_sig, "exit rule: sold at the next open")
    return "40 sessions: sold at the close" if last_k == W.HORIZON - 1 else "40 sessions over (later sessions did not print): sold at the last close"


def grade(P, c, lane, t, js, S):
    """rows of one lane for its first entries js on evening t"""
    L_ = LANES[lane]; recipe = L_["recipe"]; e_, x_ = recipe[:2], recipe[4:6]; T = P.T; rows = []
    base = [{"lane": lane, "pool": L_["pool"], "recipe": recipe, "sym": P.syms[j], "signal_date": P.dates[t], "market": S["state"],
             "signal_close": rp(P.C[t, j]), "normal_day_pct": rp(c.ADR[t, j]), "band": int(K.adr_band(np.array([c.ADR[t, j]]))[0])} for j in js]
    if t + 1 > T - 1:
        for b in base: b["status"] = "waiting"
        return base
    tr = recipe_trades(P, c, recipe, t, js)
    if e_ == "E1":
        trig = K.trig_bs20(P.AH, t, js); so = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, js, trig, c.ADR[t, js], look=5) if recipe[2:4] == "S1" else None
    ii = np.where(tr["ok"])[0]; wk = wko = Wn = None
    if ii.size:
        Wn, wk = walk_trades(P, recipe, js[ii], tr["d"][ii], tr["entry"][ii], tr["stop"][ii], tr["adr"][ii])
        if e_ == "E1": _, wko = walk_trades(P, recipe, js[ii], tr["d"][ii], tr["entry"][ii], tr["stop"][ii], tr["adr"][ii], opt=True)
    pos = {int(i): n for n, i in enumerate(ii)}
    for n, (j, row) in enumerate(zip(js, base)):
        if e_ == "E1":
            row["trigger"] = rp(trig[n] * P.C[t, j] / P.AC[t, j]); row["order_valid_to"] = P.dates[t + W.VALID] if t + W.VALID <= T - 1 else None
            if so is not None: row["working_days"] = int(so["working_days"][n])
        else:
            u = int(tr["dec"][n])
            row["confirm_window_to"] = P.dates[t + W.CONF_WIN] if t + W.CONF_WIN <= T - 1 else None
            row["confirm_date"] = P.dates[u] if u >= 0 else None
        if n not in pos:
            if e_ == "E1":
                if not np.isfinite(tr["adr"][n]): row["status"] = "not taken"; row["not_taken_because"] = "no normal day on the signal evening"
                elif t + W.VALID > T - 1: row["status"] = "order working"
                elif so is not None and so["working_days"][n] == 0: row["status"] = "not working"
                else: row["status"] = "expired"
            else:
                u = int(tr["dec"][n])
                if u < 0: row["status"] = "waiting for confirmation" if t + W.CONF_WIN > T - 1 else "no confirmation"
                elif int(tr["d"][n]) > T - 1: row["status"] = "entry next open"
                else:
                    row["status"] = "not taken"
                    row["not_taken_because"] = "entry session missing or locked" if not tr["entry_ok"][n] else "stop over 2.5 normal days from the entry"
            rows.append(row); continue
        i = pos[n]; d = int(tr["d"][n]); f = float(P.C[d, j] / P.AC[d, j]); en, st0, adr = float(tr["entry"][n]), float(tr["stop"][n]), float(tr["adr"][n])
        row.update({"fill_date": P.dates[d], "entry": rp(en * f), "stop": rp(st0 * f), "risk_pct": r6(100 * (en - st0) / en),
                    "stop_active_from": P.dates[d + W.S3_FREE] if recipe[2:4] == "S3" and d + W.S3_FREE <= T - 1 else (P.dates[d] if recipe[2:4] != "S3" else None)})
        done = (not bool(wk["truncated"][i])) or d + W.HORIZON - 1 <= T - 1
        ek = int(wk["exit_k"][i]); upto = ek if done else min(W.HORIZON - 1, T - 1 - d)
        path, sigs = stop_path(P, Wn, i, en, st0, adr, recipe, f, d, upto); row["stop_path"] = path
        if wk["half_k"][i] >= 0: row.update({"half_date": P.dates[d + int(wk["half_k"][i])], "half_price": rp(wk["half_px"][i] * f)})
        sfx = "" if done else "_now"
        row.update({f"net_R{sfx}": r6(wk["net_R"][i]), f"net_pct{sfx}": r6(wk["net_pct"][i]), f"gross_pct{sfx}": r6(wk["gross_pct"][i]), f"cost_R{sfx}": r6(wk["cost_R"][i])})
        if wko is not None: row.update({f"net_R_optimistic{sfx}": r6(wko["net_R"][i]), f"net_pct_optimistic{sfx}": r6(wko["net_pct"][i])})
        if done:
            prev_sig = sigs[-2] if len(sigs) >= 2 else None
            row.update({"status": "closed", "exit_date": P.dates[d + ek], "exit_price": rp(wk["exit_px"][i] * f), "sessions": ek + 1,
                        "exit_reason": exit_words(int(wk["reason"][i]), bool(wk["gap_exit_under_stop"][i]), prev_sig, x_, ek)})
        else:
            row["status"] = "exit pending" if sigs and sigs[-1] else "open"
            if row["status"] == "exit pending": row["exit_signal"] = sigs[-1]
            row["half_sold"] = bool(wk["half_k"][i] >= 0); row["marked_at"] = P.dates[T - 1]
        rows.append(row)
    return rows


def add_control(row, ctrl):
    b = ctrl.get(row["band"]) if row["band"] >= 0 else None
    row.pop("control_known_from", None)
    row["control_same_day"] = {"band": row["band"], "trades": b[2], "net_pct": r6(b[0]), "net_R": r6(b[1])} if b else {"band": row["band"], "trades": 0, "note": "fewer than 3 trades in the band"}
    if b and row.get("net_pct") is not None and row["status"] == "closed":
        row["excess_pct"] = r6(row["net_pct"] - b[0]); row["excess_R"] = r6(row["net_R"] - b[1])


def feed_status(P, U_last):
    t = P.T - 1; n = int(U_last.sum())
    try: setups = json.loads((PUB / "setups.json").read_text(encoding="utf-8")).get("session")
    except Exception: setups = None
    return {"daily_files": {"first": P.dates[0], "last": P.dates[-1], "sessions": P.T},
            "delivery_on_last_session": {"universe_stocks": n, "with_delivered_qty": int(np.isfinite(P.DQ[t][U_last]).sum()), "with_trade_count": int(np.isfinite(P.NT[t][U_last]).sum()),
                                         "note": "DELIV_QTY and NO_OF_TRADES come in the same NSE daily file (sec_bhavdata_full) as the prices: not a separate feed, not stale"},
            "setups.json": {"session": setups, "note": "read by stalk_core.load_panel for theme ids, which only enter score_day's score; no pool, universe, normal day or market state reads it"},
            "not_read": "deals.jsonl, insider.jsonl, shareholding.jsonl, announcements: no lane reads them (combo_core.context gets no feed rows; C3R, STAGE12 and PP read none)"}


def run(cut, side, out_paths, old_path):
    """signals on evenings after session k_after = the last session before cut (side 'left': cut itself is included; 'right': cut is excluded)"""
    if fingerprint() != FINGERPRINT: raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    P = CFR.load_panel_chainfix(); T = P.T; dates = [str(d) for d in P.dates]; P.dates = dates
    k_after = int(np.searchsorted(np.array(dates), cut, side=side)) - 1
    after = dates[k_after] if k_after >= 0 else None
    old = {}
    if old_path is not None and old_path.exists(): old = {(r["lane"], r["sym"], r["signal_date"]): r for r in json.loads(old_path.read_text(encoding="utf-8"))["rows"]}
    rows = []; c = None; S_last = score_day(P, T - 1); U_last = X.universe_mask(P, T - 1, S_last) if S_last else np.zeros(P.N, bool)
    if k_after + 1 <= T - 1:
        c = build_ctx(P); t_lo = max(K.T_STAGE0, k_after + 1 - K.GAP)
        MEM = {p: np.zeros((T, P.N), bool) for p in POOLS}; SS, UU = {}, {}
        for t in range(t_lo, T):
            S = score_day(P, t)
            if S is None: continue
            SS[t] = S; UU[t], fl = pool_flags(P, c, t, S)
            for p in POOLS: MEM[p][t] = fl[p]
        EV = {p: K.first_entry(MEM[p], t_lo) for p in POOLS}
        ctrl = {}
        for t in range(k_after + 1, T):
            if t not in SS: continue
            for lane, L_ in LANES.items():
                js = np.where(EV[L_["pool"]][t])[0]
                if js.size == 0: continue
                fresh = grade(P, c, lane, t, js, SS[t])
                for row in fresh:
                    key = (lane, row["sym"], row["signal_date"])
                    if key in old and old[key]["status"] in FINISHED: row = old[key]
                    if row.get("control_same_day") is None and row["status"] == "closed":
                        ck = (L_["recipe"], t)
                        if ck not in ctrl: ctrl[ck] = control_bands(P, c, L_["recipe"], t, UU[t])
                        if ctrl[ck] is not None: add_control(row, ctrl[ck])
                    if row.get("control_same_day") is None and row["status"] == "closed": row["control_known_from"] = dates[t + CTRL_AFTER] if t + CTRL_AFTER <= T - 1 else f"{CTRL_AFTER} sessions after {dates[t]}"
                    rows.append(row)
    seen = {(r["lane"], r["sym"], r["signal_date"]) for r in rows}
    rows += [r for k, r in old.items() if k not in seen and r["status"] in FINISHED]
    rows.sort(key=lambda r: (r["signal_date"], r["lane"], r["sym"]), reverse=True)
    by = {l: [r for r in rows if r["lane"] == l] for l in LANES}
    summary = []
    for l, L_ in LANES.items():
        rs = by[l]; s = {"lane": l, "pool": L_["pool"], "recipe": L_["recipe"], "role": L_["role"], "rule": L_["words"], "signals": len(rs),
                         **{k.replace(" ", "_"): sum(r["status"] == k for r in rs) for k in STATUSES}}
        s["read"] = read_lane(rs, by[L_["vs"]] if "vs" in L_ else None)
        if "beside" in L_:
            s["read"]["beside"] = L_["beside"]
        summary.append(s)
    out = {"_meta": {"built_by": "web/tools/paper_ledger_wave.py", "session": dates[-1], "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "frozen_on": "2026-11-14", "signals_after": after, "fingerprint": FINGERPRINT, "paper_only": True,
                     "fingerprint_history": [dict(h, fingerprint=h["fingerprint"] or FINGERPRINT) for h in FINGERPRINT_HISTORY],
                     "vol_trail_note": "VOL_TRAIL is a reported control, never kept or dropped: its first 60 trades may fall on fewer than 20 signal evenings (the pool is large), so no 90% range may form; only its per-trade means are shown beside C3R_TRAIL's",
                     "status": "EXPLORATORY candidates: the study (576 cells) found no edge; these lanes let sessions after 13 Nov 2026 judge them",
                     "lanes": LANES, "pools": POOLS, "recipe_words": dict(W.WORDS), "unit": UNIT, "no_add": NO_ADD, "cost_pct": COST_PCT, "horizon": HORIZON_WORDS,
                     "bound": BOUND, "forward_difference_from_study": FORWARD_DIFF, "control": CONTROL_RULE, "read_rule": READ_RULE,
                     "loader": "tools/research/chain_fix_rerun.load_panel_chainfix (stalk_core.load_panel with the adjusted chain carried across missing sessions), as the study",
                     "rules_from": "web/tools/wave_core.py (entry_e1, entry_e3, stop_levels, windows, walk), combo_core (evening_flags, pool_member, first_entry, standing_order, adr_band), explosion_core.universe_mask, stalk_core.score_day: imported, not re-implemented",
                     "wave_core_md5": md5(H / "wave_core.py"), "asym_core_md5": md5(H / "asym_core.py"),
                     "inputs": "only the NSE daily files (sec_bhavdata_full: open, high, low, close, previous close, volume, turnover, delivered quantity, number of trades); unlike the who-is-buying lanes (paper_ledger_who.py) these lanes fill from the cloud evening run",
                     "feeds": feed_status(P, U_last),
                     "comparable_replay": "design/data/ride_the_wave.json (2025-10-15..2026-09-02 signals, pessimistic): C3R E1S1X1A0 166 fills +0.23% / -0.018R per trade; C3R E1S3X4A0 179, +2.19% / +0.180R (-0.09% without top five); C3R E1S3X3A0 in the JSON; OWNER_COMBO E1S1X1A0 94, +1.55% / +0.034R; OWNER_COMBO E3S1X3A0 in the JSON; ALL_VOLATILE E1S3X4A0 in the JSON",
                     "prices": "rupees at the fill session's share count (adjusted price x close / adjusted close on the fill session); R and % are ratio-free",
                     "statuses": "waiting (no session after the signal yet); order working (E1, inside its 10 sessions, not filled); waiting for confirmation (E3, inside its 10 sessions, no confirming close yet); entry next open (E3 confirmed on the last session); expired (E1, 10 sessions, never filled); not working (E1 S1: the stop was too wide on every session); no confirmation (E3, 10 sessions without one); not taken (entry session missing or locked, or stop too wide); open; exit pending (an exit signal on the last close, sold at the next open); closed",
                     "r_fields": "net_R / net_pct = after the 0.40% cost, pessimistic bound; *_optimistic = the optimistic fill-day bound (E1 lanes); *_now = marked at the last close (open rows); control_same_day = the same recipe on same-volatility universe stocks that evening; excess = row minus control",
                     "starts_empty_when": "no daily file after 13 Nov 2026 is in the store: correct, not a fault"},
           "summary": summary, "rows": rows}
    txt = json.dumps(out, indent=1)
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"wave paper ledger {dates[-1]} (signals after {after}): " + "; ".join(f"{s['lane']} sig {s['signals']} waiting {s['waiting']} closed {s['closed']}" for s in summary))
    return out


def main(argv):
    if "--dry-run" in argv:
        i = argv.index("--dry-run"); start, dst = argv[i + 1], Path(argv[i + 2]).resolve()
        if str(dst).startswith(str(ROOT.parent.resolve())): raise SystemExit(f"dry run writes outside the repo only: {dst}")
        return run(start, "left", [dst], None)
    if "--out" in argv: return run(SIGNALS_AFTER, "right", [Path(argv[argv.index("--out") + 1])], KEEP)
    return run(SIGNALS_AFTER, "right", [OUT, KEEP], KEEP)


if __name__ == "__main__":
    main(sys.argv[1:])
