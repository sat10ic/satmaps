"""CONDITIONAL PAYOFF MODEL study (design/agent_briefs/conditional_payoff_model_study.md): the "polymorphic engine", ranker only.

EXPLORATORY. For every liquid stock-day: P(target before stop), P(stop first), P(timeout) given everything known at the close, from one
gradient-boosted multiclass model; then rank each test day's candidates by expected net R and measure the realised net R of the top-K on
months the model never saw (purged walk-forward by month). Writes ONLY design/data/payoff_model/{prereg,results}.json and the report.
No registry, snipe, presence or production file is touched. No network. No git.

Labels reuse the presence-pullback study's vectorised fill/exit code (imported, not edited): entry C1 = next open (t+1), stop entry - 1.0 ADR,
target +1.5 ADR (T15, primary; timeout close of fill-day+3) or +2.0 ADR (T20, secondary; timeout close of fill-day+5); same-bar stop+target -> STOP;
gap open through the stop exits at the open; costs = snipe_ledger.tier_costs.

Hard rules: the runner refuses to compute anything unless design/data/payoff_model/prereg.json exists, its sha256 verifies and its protocol equals
PROTOCOL in this file (so a constant, feature or rule cannot drift after registration).
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study_candidates as SC  # noqa: E402  (NOT modified)
import study_presence_pullback as PP  # noqa: E402  (NOT modified): simulate, gather_windows, presence_flags, distribution_class, two_way

OUT_DIR = ROOT / "design" / "data" / "payoff_model"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
REPORT_PATH = ROOT / "design" / "PAYOFF_MODEL_STUDY_2026-10-31.md"
FEEDS = ROOT / "design" / "data" / "feeds"
SNAP_DIR = ROOT / "history" / "snapshots"
FNO_PATH = ROOT / "fno_symbols.json"

SEED = 20261031
BOOT = 2000
CLASSES = ("TARGET", "STOP", "TIMEOUT")
LABELS = {"T15": dict(exit="T15", target_r=1.5, primary=True), "T20": dict(exit="T20", target_r=2.0, primary=False)}
PURGE = 7
MIN_TRAIN_MONTHS = 4
INNER_VAL_SESSIONS = 40
KS = (5, 10)
EV_THRESHOLD = 0.10
CLOSE_HHMM = "15:30:00"

# ---------------------------------------------------------------- features: name -> (group, plain-English description)
_F = {}


def _reg(group, items):
    for k, d in items:
        _F[k] = (group, d)


_reg("price_footprint", [
    ("dvz", "delivery-value z vs own last 60 sessions"), ("tz", "ticket-size z (value per trade) vs own last 60 sessions"),
    ("svz", "speculative (non-delivery) value z"), ("ls", "close vs day VWAP, in ADR units"), ("dcr", "where the close sits in the day range (1 = on the high)"),
    ("ret_adr", "day return in ADR units"), ("volz", "volume z vs own last 60 sessions"), ("cls_acc", "footprint class ACCUMULATION today"),
    ("cls_hdu", "footprint class HEAVY_DELIVERY_UP today"), ("cls_dist", "footprint class DISTRIBUTION today"), ("pp", "pocket pivot today"),
    ("nr7", "narrowest range in 7 sessions"), ("inside", "inside day"), ("coil3", "3-day range in ADR units (tightness)"),
    ("adr_pct", "average daily range, percent of price"), ("ret5_adr", "5-session return in ADR units"),
    ("dist_h20_adr", "distance below the 20-day high, ADR units"), ("dist_sma50_adr", "close vs 50-day average, ADR units"),
    ("dist_ema21_adr", "close vs 21-day EMA, ADR units"), ("gap_adr", "today's open gap vs prior close, ADR units"),
    ("log_turn_med", "log 20-session median traded value"), ("log_close", "log price")])
_reg("presence", [("pres_cnt", "count of the 10 Presence exception flags"), ("pf_dvz", "flag: delivery z >= 2"), ("pf_tz", "flag: ticket z >= 1.5"),
                  ("pf_ls", "flag: close >= 0.5 ADR over VWAP"), ("pf_dcr", "flag: closed in top 15% of range"), ("pf_volz", "flag: volume z >= 2"),
                  ("pf_pp", "flag: pocket pivot"), ("pf_retadr", "flag: return >= 1.5 ADR"), ("pf_rs21", "flag: 21-day relative strength >= 90"),
                  ("pf_nr7inside", "flag: NR7 or inside day"), ("pf_coil3", "flag: 3-day coil <= 1.1 ADR")])
_reg("stock_quant", [
    ("rsi2", "2-period RSI"), ("consec_down", "consecutive down closes (cap 10)"), ("rs21", "21-day return percentile among liquid names"),
    ("rs63", "63-day return percentile"), ("ddr20_excess", "outperformance of the market on its down days (last 20)"),
    ("wick_noise", "median share of range that is wick (20 bars)"), ("clenow_r2", "Clenow smooth-momentum score (63 sessions)"),
    ("fip63", "frog-in-the-pan score (negative = smooth uptrend)"), ("max20_adr", "largest 1-day gain in 20 sessions, ADR units"),
    ("ivol20", "idiosyncratic volatility vs market (20 sessions)"), ("sas10_lite", "silent-accumulation gates met of 4 (vdu gate omitted)"),
    ("stock_er15", "Kaufman efficiency ratio, 15 sessions (1 = straight trend)"), ("step_asym", "average up-day move / down-day move (20 sessions)"),
    ("ibor", "day-to-day range overlap, 20-session mean (1 = choppy)"), ("float_vel", "5-session traded value / 35%-of-market-cap float proxy")])
_reg("persistence", [("acc5", "ACCUMULATION days in last 5 sessions"), ("acc10", "ACCUMULATION days in last 10"),
                     ("hdu5", "HEAVY_DELIVERY_UP days in last 5"), ("hdu10", "HEAVY_DELIVERY_UP days in last 10")])
_reg("regime", [("reg_flush", "market regime FLUSH"), ("reg_strike", "market regime STRIKE"), ("reg_recovery", "market regime RECOVERY"),
                ("reg_unknown", "market regime unknown"), ("days_since_flush", "sessions since the last FLUSH state"),
                ("mkt_er15", "market efficiency ratio, 15 sessions"), ("chop_code", "market chop state (0 CHOP, 1 MIXED, 2 TRENDING)"),
                ("mkt_ret1", "market median return today"), ("mkt_ret5", "market median return, 5-session sum"),
                ("idx_below200", "equal-weight index below its 200-day average")])
_reg("breadth", [("breadth50", "percent of liquid names above their 50-day average"), ("breadth50_slope10", "10-session change of that breadth"),
                 ("ad_ratio", "(advancers - decliners) / (advancers + decliners), liquid names"), ("ad_z", "advancers - decliners, z vs prior 60 sessions")])
_reg("liquidity", [("tier_code", "liquidity tier (0 >= Rs50 Cr, 1 Rs10-50 Cr, 2 < Rs10 Cr)"), ("fno_flag", "in the current F&O list"),
                   ("auction_close", "F&O stock on/after 2026-08-03: CLOSE is a closing-auction price, not the 15:00-15:30 VWAP")])
for _lv, _nm in (("th", "industry theme"), ("sth", "sub-industry theme")):
    _reg("theme" if _lv == "th" else "sub_theme", [
        (f"{_lv}_breadth", f"percent of {_nm} members above their 20-day EMA"), (f"{_lv}_rs21", f"median 21-day RS of {_nm} members"),
        (f"{_lv}_thrust", f"5-session change in {_nm} breadth"), (f"{_lv}_ft", f"{_nm}: share of its last 5 known breakouts that held 3 sessions later"),
        (f"{_lv}_leader", f"stock is a top-2 RS name inside its {_nm}"), (f"{_lv}_rank_pct", f"stock's RS rank inside its {_nm} (1 = best)")])
_reg("cat_results", [("res_today", "results reaction day is today (filing known by the close)"), ("res_last5", "results reaction in the prior 5 sessions"),
                     ("res_due13", "board meeting for results due in the next 1-3 sessions (from 2025-12-31 only)")])
_reg("cat_order", [("order5", "order-win announcement in the last 5 sessions (feed starts 2026-09-12)")])
_reg("cat_deals", [("deal_mf20", "net bulk/block buy by mutual funds, Rs Cr, prior 20 sessions (lagged one session)"),
                   ("deal_fpi20", "net bulk/block buy by FPIs, Rs Cr, prior 20 sessions"), ("deal_ins20", "net bulk/block buy by insurers, Rs Cr, prior 20 sessions")])
_reg("cat_insider", [("ins_prom_buy20", "promoter-category open-market buys filed in last 20 sessions, Rs Cr"),
                     ("ins_any_buy20", "all insider open-market buys filed in last 20 sessions, Rs Cr")])
_reg("cat_fo", [("fo_oichg_z", "futures OI change z vs prior 20 sessions (feed from 2026-08-05)"), ("fo_basis_pct", "futures basis vs spot, percent (feed from 2026-08-05)")])
FEATURES = list(_F)
GROUP_OF = {k: v[0] for k, v in _F.items()}
DESC = {k: v[1] for k, v in _F.items()}
CATALYST_GROUPS = ("cat_results", "cat_order", "cat_deals", "cat_insider", "cat_fo")
BREADTH_GROUPS = ("breadth", "theme", "sub_theme")
AUCTION_SWITCH = "2026-08-03"
# features whose definition rests on CLOSE vs the day VWAP (LS) or on classes that use LS: NaN where auction_close == 1 (never mixed across definitions)
LS_DERIVED = ("ls", "pf_ls", "pres_cnt", "cls_acc", "cls_hdu", "cls_dist", "acc5", "acc10", "hdu5", "hdu10", "sas10_lite")
LOGIT_FEATURES = ["dvz", "tz", "ls", "dcr", "ret_adr", "volz", "rs21", "rsi2", "coil3", "adr_pct"]

LGB_PARAMS = dict(objective="multiclass", num_class=3, learning_rate=0.05, num_leaves=15, max_depth=4, min_data_in_leaf=200, lambda_l2=10.0,
                  feature_fraction=0.7, bagging_fraction=0.8, bagging_freq=1, seed=SEED, verbose=-1, deterministic=True, force_row_wise=True)
NUM_TREES_MAX = 300
EARLY_STOP = 30

PROTOCOL = {
    "study": "payoff_model",
    "question": "does one conditional model (P target / stop / timeout from everything known at the close) rank next-open candidates better than simple rules on months it never saw?",
    "labels": {
        "entry": "C1 = next open (t+1), void if t+1 is zero-range; PP.simulate (study_presence_pullback) unchanged",
        "stop": "entry - 1.0 ADR_rs (1R); same-bar stop+target -> STOP; gap open <= stop exits at the open (STOP)",
        "T15": "primary: target entry + 1.5 ADR_rs, timeout close of fill-day+3 (interpretation of 'day 3': fill-day+3, as in the pullback study)",
        "T20": "secondary: target entry + 2.0 ADR_rs, timeout close of fill-day+5; reported, never the verdict",
        "outcome": "TARGET if exit kind is target or gap-target, STOP if stop or gap-stop, TIMEOUT otherwise; net R after snipe_ledger.tier_costs",
        "rows": "liquid pool of the pullback study (205,610 stock-days, SC liq filter, finite ADR/VWAP, not circuit-locked); void rows (status != scored: corporate action in the next 8 sessions, NaN window) are dropped from train and test",
    },
    "features": {"names": FEATURES, "groups": GROUP_OF, "logit_features": LOGIT_FEATURES,
                 "rule": "every feature at row t uses data published on or before the close of session t; feed gaps are NaN, never filled",
                 "feed_rules": {
                     "session_mapping": "an item with timestamp ts belongs to the first session whose 15:30 close is >= ts (after-close items go to the next session); date-only items are treated as published after the close of that date",
                     "deals": "bulk+block deals dated d are published after the close of d, so feature at t sums sessions t-20..t-1; net = BUY - SELL value_cr by buyer class MF / FPI / INSURANCE; NaN before 2026-01-01 and when < 16 of the 20 sessions have any deal row in the feed",
                     "insider": "ACQ + 'Market Purchase', revision rows dropped, de-duplicated on (symbol, person, trade dates, qty, value, direction); value in Rs Cr; window = filing sessions t-19..t; promoter feature = person_category contains 'Promoter'; NaN before 2026-01-01 and when < 16 of the 20 sessions have any filing row",
                     "order_win": "announcement category == 'Bagging/Receiving of orders/contracts'; any in sessions t-4..t; NaN unless all 5 sessions are dates present in the ANNOUNCEMENT feed (feed holds 2026-09-12 onwards)",
                     "results": "res_today = SC reaction-day flag at t; res_last5 = any in t-5..t-1; res_due13 from board-meeting intimations stamped <= 15:30 of t with the meeting 1..3 sessions ahead; NaN before 2025-12-31 (feed coverage)",
                     "fo": "F&O flag from fno_symbols.json (current list, static); fo_oichg_z = oi_chg_pct z vs prior 20 feed sessions (>= 15); fo_basis_pct = basis_pct; NaN outside 2026-08-05..2026-10-30 and for non-F&O names",
                 },
                 "theme_definitions": "factor_ic_2026-10-26_v2: members = liquid names of the same industry / sub_industry (latest history/snapshots parquet, static taxonomy); >= 3 members; breadth = % above EMA20, RS21 = median rs21, thrust = breadth - breadth 5 sessions ago, FT = share of last 5 member first-day 20d-breakouts (known at d+3) whose close 3 sessions later held the level (>= 3 events within 60 sessions), leader = RS rank <= 2, rank_pct = 1 - (rank-1)/(n-1)",
                 "breadth": "computed from the same liquid universe (SMA50), not read from regime.py",
                 "sas10_lite": "footprint.sas10_gates G1-G3 with the same SAS_* constants; G4 = pocket pivots in 20 >= 2 only (the pullback-VDU ratio is not vectorised)"},
    "model": {"family": "LightGBM multiclass (classes TARGET, STOP, TIMEOUT)", "params": {k: v for k, v in LGB_PARAMS.items() if k != "seed"}, "seed": SEED,
              "max_trees": NUM_TREES_MAX, "early_stopping_rounds": EARLY_STOP,
              "fit": "inner split: last 40 train sessions = validation (purged by PURGE sessions from the inner-train rows); early stopping on validation multi_logloss; then REFIT on the full purged train set with best_iteration (min 20)",
              "missing": "LightGBM native NaN handling; no imputation, no monotone constraints"},
    "baselines": {"a_logit": "multinomial logistic on the 10 LOGIT_FEATURES, train-only median imputation + standardisation, C=1.0",
                  "b_count": "rank by the Presence exception count alone (ties random); probabilities from a multinomial logistic on count",
                  "c_washout": "WASHOUT_RSI2 membership (study_candidates family_hits definition); top-K members chosen at random; fewer than K members -> fewer trades",
                  "d_random": "K random candidates per day (seeded); class prior from train for log-loss",
                  "for_logloss": "also the train class prior"},
    "walk_forward": {"unit": "calendar month of the signal day", "min_train_months": MIN_TRAIN_MONTHS, "purge_sessions": PURGE,
                     "purge_note": "brief says 5; widened to 7 so no training label window (t+6 for T20) can reach the first test session",
                     "test_months": "every complete month (all sessions resolved) after the first 4 calendar months in the data; never shuffled; normalisers fit on train only"},
    "decision": {"expected_net_R": "EV = P(T)*mean_netR[TARGET|train] + P(S)*mean_netR[STOP|train] + P(TO)*mean_netR[TIMEOUT|train] (class means of NET R incl. costs/gaps; the nominal brief formula P(T)*target_R - P(S) + P(TO)*E[timeout R] is reported as a descriptive variant)",
                 "top_k": list(KS), "threshold_variant": f"all candidates with EV > {EV_THRESHOLD}", "ranking": "per test session, descending EV; realised = PP.simulate net R of the chosen rows"},
    "uncertainty": {"absolute": f"PP.two_way: wider of date-clustered and stock-clustered bootstrap CI95 ({BOOT} resamples, seed {SEED})",
                    "difference_vs_baseline": f"date-clustered bootstrap of (mean_model - mean_baseline) over test sessions ({BOOT} resamples)"},
    "verdict": {
        "CONDITIONAL EDGE (exploratory)": "for BOTH K=5 and K=10 on the primary label T15: absolute CI-low > 0 AND difference CI-low > 0 vs EACH baseline (a,b,c,d) AND >= 60% of test months (with a trade) positive",
        "BEATS BASELINES, NOT PROFITABLE": "not the above, but for both K the difference CI-low > 0 vs each baseline",
        "NO CONDITIONAL EDGE SEEN": "otherwise",
        "forbidden_word": "PROVEN"},
    "data_integrity": {
        "finding": "from 2026-08-03 F&O stocks' CLOSE_PRICE == LAST_PRICE in ~99% of rows (1-3% on 2026-07-20..07-31; cash-only 5.5-7.3% throughout): NSE moved F&O closes to a closing auction. Checked on bhavcopy EQ rows, 210 F&O names; first affected session 2026-08-03 (fno 0.99 vs 0.014 on 2026-07-31)",
        "switch_date": AUCTION_SWITCH,
        "auction_close_feature": "fno_flag AND session >= switch_date",
        "ls_derived_set_to_nan": list(LS_DERIVED),
        "ls_normalisation": "no LS z-score exists in this feature set (dvz/tz/svz use delivery qty x VWAP and value per trade, not the close); the absolute LS thresholds only appear in the NaN-ed features",
        "baseline_b_count": "for auction rows the exception count drops the LS flag (9 flags) so the baseline can still rank them; the exclusion variant is the clean comparison",
        "baseline_a_logit": "ls is one of its 10 inputs: train-only median imputation applies to auction rows (a baseline-only convenience)",
        "sensitivity": "the whole walk-forward is repeated with auction_close rows excluded from train and test (T15 only); the final verdict is the WEAKER of the two runs (EDGE > BEATS > NO)",
    },
    "descriptive_only": ["T20 label", "threshold variant", "nominal-EV variant", "calibration", "permutation importance and pair interactions", "per-month table", "coverage"],
    "constants": dict(SEED=SEED, BOOT=BOOT, PURGE=PURGE, K_BARS=PP.K, WINDOW=SC.WINDOW, UPTO=SC.UPTO, WARMUP=SC.WARMUP, TURN_MIN_LAKH=SC.TURN_MIN_LAKH,
                      MIN_CLOSE=SC.MIN_CLOSE, COST_BUY=PP.LEDGER.COST_BUY, COST_SELL=PP.LEDGER.COST_SELL, INNER_VAL_SESSIONS=INNER_VAL_SESSIONS,
                      BM_COVER_FROM=SC.BM_COVER_FROM, AUCTION_SWITCH=AUCTION_SWITCH),
}


# ====================================================================== pre-registration
class PreregError(RuntimeError):
    pass


def protocol_sha256(protocol=None) -> str:
    return hashlib.sha256(PP.canon(PROTOCOL if protocol is None else protocol)).hexdigest()


def write_prereg(path=PREREG_PATH) -> str:
    path = Path(path)
    rec = dict(schema="satmaps-payoff-model-prereg-1", protocol=PROTOCOL, protocol_sha256=protocol_sha256(),
               registered_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               note="Written before any label or model was computed. The runner re-verifies protocol_sha256 and protocol == PROTOCOL in the code.")
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("protocol_sha256") == rec["protocol_sha256"]:
            return old["protocol_sha256"]
        raise PreregError("a different prereg already exists; refusing to overwrite a registration")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return rec["protocol_sha256"]


def load_prereg(path=PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise PreregError(f"{path} is missing: nothing may be computed before the pre-registration is written")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if protocol_sha256(rec.get("protocol")) != rec.get("protocol_sha256"):
        raise PreregError("prereg protocol_sha256 does not match its own protocol (edited after registration)")
    if PP.canon(rec["protocol"]) != PP.canon(PROTOCOL):
        raise PreregError("prereg protocol differs from PROTOCOL in the code (a constant, feature or rule drifted after registration)")
    rec["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rec


# ====================================================================== vectorised helpers (rows <= t only)
def wsum(x, w):
    """trailing window sum over rows t-w+1..t (x finite; zeros for missing)."""
    cs = np.cumsum(x, axis=0)
    out = cs.copy()
    out[w:] -= cs[:-w]
    return out


def shift_nan(a, k):
    out = np.full(a.shape, np.nan)
    if k > 0:
        out[k:] = a[:-k]
    else:
        out[:k] = a[-k:]
    return out


def both_gate(a, b):
    """footprint.sas10_gates 'both': False wins, then None. a,b in {1.0, 0.0, nan}."""
    return np.where((a == 0) | (b == 0), 0.0, np.where(np.isnan(a) | np.isnan(b), np.nan, 1.0))


def present_mask(D):
    o, h, l, c = D["o"], D["h"], D["l"], D["c"]
    with np.errstate(all="ignore"):
        return np.isfinite(c) & np.isfinite(h) & np.isfinite(l) & (c > 0) & (l > 0) & (h >= l)


def adjusted_chain(ret, present):
    fac = 1.0 + np.nan_to_num(ret, nan=0.0) / 100.0
    a = 100.0 * np.cumprod(fac, axis=0)
    return np.where(present, a, np.nan)


def market_median_ret(F):
    with np.errstate(all="ignore"):
        m = np.where(F["liq"], F["ret"], np.nan)
        return np.nanmedian(m, axis=1)


def clenow_r2(a, window=63, min_valid=50):
    T = a.shape[0]
    with np.errstate(all="ignore"):
        y = np.log(a)
        valid = np.isfinite(y)
        off = np.nanmean(np.where(valid, y, np.nan), axis=0)
        off = np.where(np.isfinite(off), off, 0.0)
        y0 = np.where(valid, y - off[None, :], 0.0)
        x = np.arange(T, dtype=float)[:, None] * valid
        n = wsum(valid.astype(float), window)
        Sx, Sy = wsum(x, window), wsum(y0, window)
        Sxx, Syy, Sxy = wsum(x * x, window), wsum(y0 * y0, window), wsum(x * y0, window)
        cov = Sxy - Sx * Sy / n
        vx = Sxx - Sx * Sx / n
        vy = Syy - Sy * Sy / n
        slope = cov / vx
        r2 = np.where(vy <= 1e-12, 0.0, np.clip(cov * cov / (vx * vy), 0.0, 1.0))
        out = slope * 252.0 * 100.0 * r2
        out[~(n >= min_valid) | ~(vx > 1e-9)] = np.nan
    return out


def fip_score(ret, present, window=63, min_valid=50):
    with np.errstate(all="ignore"):
        valid = present & np.isfinite(ret)
        r = np.where(valid, ret, 0.0)
        n = wsum(valid.astype(float), window)
        pos = wsum((valid & (ret > 0)).astype(float), window)
        neg = wsum((valid & (ret < 0)).astype(float), window)
        lr = wsum(np.where(valid, np.log1p(r / 100.0), 0.0), window)
        sgn = np.sign(np.expm1(lr))
        out = sgn * (neg - pos) / n
        out[~(n >= min_valid)] = np.nan
    return out


def max20_adr_ivol20(ret, present, mkt, adr, window=20, min_valid=16):
    with np.errstate(all="ignore"):
        valid = present & np.isfinite(ret)
        mx = SC.rmax(np.where(valid, ret, np.nan), window, min_valid)
        mxa = mx / adr
        pair = valid & np.isfinite(mkt)[:, None]
        s = np.where(pair, ret, 0.0)
        m = np.where(pair, np.broadcast_to(mkt[:, None], ret.shape), 0.0)
        n = wsum(pair.astype(float), window)
        Sx, Sy = wsum(m, window), wsum(s, window)
        Sxx, Syy, Sxy = wsum(m * m, window), wsum(s * s, window), wsum(m * s, window)
        vx = Sxx - Sx * Sx / n
        vy = Syy - Sy * Sy / n
        cxy = Sxy - Sx * Sy / n
        sse = np.where(vx > 1e-12, vy - cxy * cxy / vx, vy)
        iv = np.sqrt(np.maximum(sse, 0.0) / (n - 1.0))
        iv[~(n >= min_valid)] = np.nan
    return mxa, iv


def step_asymmetry_arr(ret, present, adr, window=20):
    with np.errstate(all="ignore"):
        valid = present & np.isfinite(ret)
        up = valid & (ret > 0)
        dn = valid & (ret < 0)
        nu, nd = wsum(up.astype(float), window), wsum(dn.astype(float), window)
        su = wsum(np.where(up, ret, 0.0), window)
        sd = wsum(np.where(dn, -ret, 0.0), window)
        out = (su / nu) / (sd / nd)
        out[~((nu > 0) & (nd > 0) & np.isfinite(adr))] = np.nan
    return out


def ibor_arr(D, ret, present, window=20, min_valid=16):
    h, l = D["h"], D["l"]
    with np.errstate(all="ignore"):
        h1, l1 = shift_nan(h, 1), shift_nan(l, 1)
        p1 = shift_nan(present.astype(float), 1) > 0
        union = np.maximum(h, h1) - np.minimum(l, l1)
        ov = np.maximum(0.0, np.minimum(h, h1) - np.maximum(l, l1)) / union
        ok = present & p1 & np.isfinite(ret) & (union > 0)
        return SC.rmean(np.where(ok, ov, np.nan), window, min_valid)


def wick_noise_arr(D, present, window=20, min_valid=16):
    o, h, l, c = D["o"], D["h"], D["l"], D["c"]
    with np.errstate(all="ignore"):
        rg = h - l
        ok = present & np.isfinite(o) & (rg > 0)
        x = np.where(ok, (rg - np.abs(c - o)) / rg, np.nan)
        return SC.rmed(x, window, min_valid)


def stock_er15_arr(a, n=15):
    with np.errstate(all="ignore"):
        net = np.abs(a - shift_nan(a, n))
        d = np.abs(a - shift_nan(a, 1))
        tot = SC._df(d).rolling(n, min_periods=n).sum().to_numpy()
        out = net / tot
        out[~(tot > 1e-12)] = np.nan
    return out


def ddr20_arr(ret, present, dcr, mkt, thr=-0.5, n=20, lookback=250, min_days=5):
    """features.ddr20 vectorised: mean (stock ret - market ret) over the most recent n sessions (searched back `lookback`) with market ret < thr."""
    T, N = ret.shape
    out = np.full((T, N), np.nan)
    down = np.isfinite(mkt) & (mkt < thr)
    tt = np.arange(T)
    with np.errstate(all="ignore"):
        ex = ret - mkt[:, None]
    ok_all = present & np.isfinite(ret) & np.isfinite(dcr) & down[:, None]
    for j in range(N):
        pos = np.flatnonzero(ok_all[:, j])
        if len(pos) < min_days:
            continue
        cs = np.concatenate([[0.0], np.cumsum(ex[pos, j])])
        hi = np.searchsorted(pos, tt, side="right")
        lo = np.maximum(hi - n, np.searchsorted(pos, tt - lookback + 1, side="left"))
        k = hi - lo
        val = (cs[hi] - cs[lo]) / np.maximum(k, 1)
        out[:, j] = np.where(k >= min_days, val, np.nan)
    return out


def consec_down_arr(c, cap=10):
    T, N = c.shape
    out = np.zeros((T, N))
    for t in range(1, T):
        with np.errstate(all="ignore"):
            dn = np.isfinite(c[t]) & np.isfinite(c[t - 1]) & (c[t] < c[t - 1])
        out[t] = np.where(dn, np.minimum(out[t - 1] + 1, cap), 0.0)
    return out


def sas10_lite_arr(F, D, dist, svz):
    c, h, l = D["c"], D["h"], D["l"]
    adr = F["adr"]
    with np.errstate(all="ignore"):
        tzm = SC.rmean(F["tz"], 10, 8)
        box = (SC.rmax(h, 10, 10) - SC.rmin(l, 10, 10)) / c * 100.0 / adr
        g1 = both_gate(np.where(np.isnan(tzm), np.nan, (tzm >= 0.50).astype(float)), np.where(np.isnan(box), np.nan, (box <= 2.2).astype(float)))
        sp = SC.rmean(F["dvz"] - svz, 10, 8)
        have = np.isfinite(F["ret"]) & np.isfinite(F["dcr"]) & np.isfinite(F["ls"]) & np.isfinite(F["dvz"]) & np.isfinite(F["tz"])
        anydis = SC.rmax(dist.astype(float), 10, 1) > 0
        nvalid = wsum(have.astype(float), 10)
        nodis = np.where(anydis, 0.0, np.where(nvalid >= 8, 1.0, np.nan))
        g2 = both_gate(np.where(np.isnan(sp), np.nan, (sp >= 0.60).astype(float)), nodis)
        lsn = wsum((np.isfinite(F["ls"]) & (F["ls"] > 0.05)).astype(float), 10)
        lsv = wsum(np.isfinite(F["ls"]).astype(float), 10)
        lsok = np.where(lsn >= 6, 1.0, np.where(lsv >= 8, 0.0, np.nan))
        dm = SC.rmean(F["dcr"], 10, 8)
        g3 = both_gate(lsok, np.where(np.isnan(dm), np.nan, (dm >= 0.55).astype(float)))
        g4 = (wsum(F["pp"].astype(float), 20) >= 2).astype(float)
        cnt = sum(np.where(g == 1.0, 1.0, 0.0) for g in (g1, g2, g3, g4))
        return cnt


def theme_arrays(lab, U, c, rs21, ema20, prev20h, min_members=3):
    """factor_ic theme_feats for one taxonomy level. lab (N,) object (None = unmapped). U (T,N) bool liquid. Returns dict of (T,N) float32."""
    T, N = c.shape
    out = {k: np.full((T, N), np.nan, dtype=np.float32) for k in ("breadth", "rs21", "thrust", "ft", "leader", "rank_pct")}
    with np.errstate(all="ignore"):
        above = (c > ema20)
        bo = (c > prev20h) & U
        bo_first = bo & ~np.vstack([np.zeros((1, N), dtype=bool), bo[:-1]])
        c3 = shift_nan(c, -3)
        held3 = np.isfinite(c3) & (c3 > prev20h)
        valid3 = np.isfinite(c3)
    names = [x for x in dict.fromkeys(lab.tolist()) if x is not None]
    for th in names:
        cols = np.flatnonzero(lab == th)
        u = U[:, cols]
        n = u.sum(1)
        if n.max() < min_members:
            continue
        ok = n >= min_members
        with np.errstate(all="ignore"):
            rs = np.where(u, rs21[:, cols], np.nan)
            med = np.nanmedian(rs, axis=1)
            br = np.where(u, above[:, cols].astype(float), np.nan)
            brp = np.nanmean(br, axis=1) * 100.0
        thrust = brp - shift_nan(brp[:, None], 5)[:, 0]
        di, ci = np.nonzero(bo_first[:, cols] & valid3[:, cols])
        ft = np.full(T, np.nan)
        if len(di) >= 3:
            known = di + 3
            o = np.argsort(known, kind="stable")
            known = known[o]
            held = held3[di, cols[ci]][o].astype(float)
            csu = np.concatenate([[0.0], np.cumsum(held)])
            cnt = np.searchsorted(known, np.arange(T), side="right")
            nuse = np.minimum(5, cnt)
            sm = csu[cnt] - csu[cnt - nuse]
            oldest = np.where(nuse > 0, known[np.clip(cnt - nuse, 0, len(known) - 1)], -10 ** 9)
            good = (nuse >= 3) & (oldest >= np.arange(T) - 60)
            ft = np.where(good, sm / np.maximum(nuse, 1) * 100.0, np.nan)
        with np.errstate(all="ignore"):
            rk = np.full(rs.shape, np.nan)
            order = np.argsort(np.where(np.isfinite(rs), -rs, np.inf), axis=1, kind="stable")
            ranks = np.empty_like(order)
            np.put_along_axis(ranks, order, np.arange(1, rs.shape[1] + 1)[None, :].repeat(rs.shape[0], 0), axis=1)
            rk = np.where(np.isfinite(rs), ranks.astype(float), np.nan)
            nn = np.maximum(n, 1)
            leader = np.where(ok[:, None] & np.isfinite(rk), (rk <= 2).astype(float), np.nan)
            rkp = np.where(ok[:, None] & np.isfinite(rk), 1.0 - (rk - 1.0) / np.maximum(nn[:, None] - 1, 1), np.nan)
        for nm, val in (("breadth", brp), ("rs21", med), ("thrust", thrust), ("ft", ft)):
            v = np.where(ok, val, np.nan)
            out[nm][:, cols] = v[:, None].astype(np.float32)
        out["leader"][:, cols] = leader.astype(np.float32)
        out["rank_pct"][:, cols] = rkp.astype(np.float32)
    return out


# ====================================================================== the feature builder (pure: D, F, X in -> named (T,N) arrays out)
def iter_features(D, F, X):
    """Applies the auction-close NaN mask to LS_DERIVED features (X['auction_switch'] None = no mask)."""
    aff = auction_mask(D, X)
    for name, arr in _iter_features(D, F, X):
        if aff is not None and name in LS_DERIVED:
            arr = np.where(aff, np.nan, np.asarray(arr, dtype=float))
        yield name, arr


def auction_mask(D, X):
    sw = X.get("auction_switch")
    if sw is None:
        return None
    after = np.array([d >= sw for d in D["dates"]])
    return after[:, None] & np.asarray(X["fno"], dtype=bool)[None, :]


def _iter_features(D, F, X):
    """Yield (name, (T,N) float array) for every name in FEATURES, in FEATURES order. Every value at row t uses rows <= t of D/F and the
    row-t entries of X (which the loaders build point-in-time). X keys: regime (T,), chop (T,), er15 (T,), idx_below200 (T,), industry (N,), sub_industry (N,),
    fno (N,) bool, shares_cr (N,), cat (dict of the catalyst arrays, NaN where uncovered)."""
    T, N = D["c"].shape
    c, o, h, l = D["c"], D["o"], D["h"], D["l"]
    adr = F["adr"]
    present = present_mask(D)
    cnt, flags = PP.presence_flags(D, F)
    dist = PP.distribution_class(D, F)
    with np.errstate(all="ignore"):
        lnsv = np.log(np.where((D["v"] - D["dq"] > 0) & (D["avg"] > 0), (D["v"] - D["dq"]) * D["avg"], np.nan))
    svz = SC.zprior(lnsv)
    mkt = market_median_ret(F)
    a = adjusted_chain(F["ret"], present)
    bc = lambda v: np.broadcast_to(np.asarray(v, dtype=float)[:, None], (T, N))
    tier = SC.tier_index(F["turn_med_y"]).astype(float)
    with np.errstate(all="ignore"):
        c5 = shift_nan(c, 5)
        yield "dvz", F["dvz"]
        yield "tz", F["tz"]
        yield "svz", svz
        yield "ls", F["ls"]
        yield "dcr", F["dcr"]
        yield "ret_adr", F["ret_adr"]
        yield "volz", F["volz"]
        yield "cls_acc", F["cls_acc"].astype(float)
        yield "cls_hdu", F["cls_hdu"].astype(float)
        yield "cls_dist", dist.astype(float)
        yield "pp", F["pp"].astype(float)
        yield "nr7", F["nr7"].astype(float)
        yield "inside", F["inside"].astype(float)
        yield "coil3", F["coil3"]
        yield "adr_pct", adr
        yield "ret5_adr", (c / c5 - 1.0) * 100.0 / adr
        yield "dist_h20_adr", (c - F["H20"]) / c * 100.0 / adr
        yield "dist_sma50_adr", (c / F["sma50"] - 1.0) * 100.0 / adr
        yield "dist_ema21_adr", (c / F["ema21"] - 1.0) * 100.0 / adr
        yield "gap_adr", F["gap_pct"] / adr
        yield "log_turn_med", np.log(np.where(F["turn_med_y"] > 0, F["turn_med_y"], np.nan))
        yield "log_close", np.log(np.where(c > 0, c, np.nan))
    yield "pres_cnt", cnt.astype(float)
    for nm, fl in zip(("pf_dvz", "pf_tz", "pf_ls", "pf_dcr", "pf_volz", "pf_pp", "pf_retadr", "pf_rs21", "pf_nr7inside", "pf_coil3"), flags):
        yield nm, fl.astype(float)
    yield "rsi2", F["rsi2"]
    yield "consec_down", consec_down_arr(c)
    yield "rs21", F["rs21"]
    yield "rs63", F["rs63"]
    yield "ddr20_excess", ddr20_arr(F["ret"], present, F["dcr"], mkt)
    yield "wick_noise", wick_noise_arr(D, present)
    yield "clenow_r2", clenow_r2(a)
    yield "fip63", fip_score(F["ret"], present)
    mxa, iv = max20_adr_ivol20(F["ret"], present, mkt, adr)
    yield "max20_adr", mxa
    yield "ivol20", iv
    yield "sas10_lite", sas10_lite_arr(F, D, dist, svz)
    yield "stock_er15", stock_er15_arr(a)
    yield "step_asym", step_asymmetry_arr(F["ret"], present, adr)
    yield "ibor", ibor_arr(D, F["ret"], present)
    with np.errstate(all="ignore"):
        tv = D["turn"]
        tok = np.isfinite(tv) & (tv >= 0)
        s5 = wsum(np.where(tok, tv, 0.0), 5)
        all5 = wsum(tok.astype(float), 5) >= 5
        sh = np.asarray(X["shares_cr"], dtype=float)[None, :]
        fv = (s5 / 100.0) / (0.35 * sh * c)
        yield "float_vel", np.where(all5 & np.isfinite(fv) & (sh > 0), fv, np.nan)
    for nm, arr in (("acc", F["cls_acc"]), ("hdu", F["cls_hdu"])):
        yield f"{nm}5", wsum(arr.astype(float), 5)
        yield f"{nm}10", wsum(arr.astype(float), 10)
    reg = np.asarray(X["regime"], dtype=object)
    yield "reg_flush", bc(reg == "FLUSH")
    yield "reg_strike", bc(reg == "STRIKE")
    yield "reg_recovery", bc(reg == "RECOVERY")
    yield "reg_unknown", bc(reg == "UNKNOWN")
    dsf = np.full(T, np.nan)
    seen = False
    for t in range(T):
        if reg[t] == "FLUSH":
            seen, dsf[t] = True, 0.0
        elif seen:
            dsf[t] = dsf[t - 1] + 1.0
    yield "days_since_flush", bc(dsf)
    yield "mkt_er15", bc(X["er15"])
    yield "chop_code", bc(np.array([{"CHOP": 0.0, "MIXED": 1.0, "TRENDING": 2.0}.get(x, np.nan) for x in X["chop"]]))
    yield "mkt_ret1", bc(mkt)
    yield "mkt_ret5", bc(np.nan_to_num(wsum(np.nan_to_num(mkt)[:, None], 5)[:, 0], nan=np.nan))
    yield "idx_below200", bc(np.asarray(X["idx_below200"], dtype=float))
    liq = F["liq"]
    with np.errstate(all="ignore"):
        okb = liq & np.isfinite(F["sma50"]) & np.isfinite(c)
        nb = okb.sum(1)
        b50 = np.where(nb > 0, 100.0 * ((c > F["sma50"]) & okb).sum(1) / np.maximum(nb, 1), np.nan)
        adv = (liq & (F["ret"] > 0)).sum(1).astype(float)
        dec = (liq & (F["ret"] < 0)).sum(1).astype(float)
        adr_ratio = (adv - dec) / np.maximum(adv + dec, 1.0)
        adz = SC.zprior((adv - dec)[:, None])[:, 0]
    yield "breadth50", bc(b50)
    yield "breadth50_slope10", bc(b50 - shift_nan(b50[:, None], 10)[:, 0])
    yield "ad_ratio", bc(adr_ratio)
    yield "ad_z", bc(adz)
    yield "tier_code", tier
    yield "fno_flag", np.broadcast_to(np.asarray(X["fno"], dtype=float)[None, :], (T, N))
    am = auction_mask(D, X)
    yield "auction_close", np.zeros((T, N)) if am is None else am.astype(float)
    ema20 = SC.ema_cols(c, 20)
    for lv, key in (("th", "industry"), ("sth", "sub_industry")):
        ta = theme_arrays(np.asarray(X[key], dtype=object), liq, c, F["rs21"], ema20, F["prev20h"])
        for nm in ("breadth", "rs21", "thrust", "ft", "leader", "rank_pct"):
            yield f"{lv}_{nm}", ta[nm]
        del ta
    cat = X["cat"]
    for nm in ("res_today", "res_last5", "res_due13", "order5", "deal_mf20", "deal_fpi20", "deal_ins20", "ins_prom_buy20", "ins_any_buy20", "fo_oichg_z", "fo_basis_pct"):
        yield nm, cat[nm]


def washout_mask(D, F):
    """study_candidates.family_hits WASHOUT_RSI2 definition."""
    with np.errstate(all="ignore"):
        trend = F["up50"] | (F["rs63"] >= 70)
        wash = (F["rsi2"] < 10) | F["consec3"]
        near21 = np.abs(D["c"] / F["ema21"] - 1.0) * 100.0 <= F["adr"]
        return trend & wash & near21


# ====================================================================== loaders for the catalyst feeds (point-in-time session mapping)
def eff_session(dates, ts):
    """Index of the first session whose close (15:30) is >= ts. ts 'YYYY-MM-DD[THH:MM:SS]' (date only = published after that day's close)."""
    d = ts[:10]
    hhmm = ts[11:19] if len(ts) >= 19 else "23:59:59"
    k = bisect.bisect_left(dates, d)
    if k < len(dates) and dates[k] == d:
        return k if hhmm <= CLOSE_HHMM else k + 1
    return k


def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def _cover_window(covered, w, need):
    """(T,) bool: at least `need` of the trailing w sessions are covered."""
    return wsum(covered.astype(float)[:, None], w)[:, 0] >= need


def load_deals(dates, syms, path=None):
    """deal_{mf,fpi,ins}20: net BUY-SELL value_cr by buyer class over sessions t-20..t-1. NaN when < 16 of those 20 sessions have any deal row."""
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    cls_ix = {"MF": 0, "FPI": 1, "INSURANCE": 2}
    net = np.zeros((3, T, N))
    covered = np.zeros(T, dtype=bool)
    for r in _jsonl(path or FEEDS / "deals.jsonl"):
        d = r.get("date")
        if not d:
            continue
        k = bisect.bisect_left(dates, d)
        if k >= T or dates[k] != d:
            continue
        covered[k] = True
        ci, j = cls_ix.get(r.get("client_class")), sx.get(str(r.get("symbol")))
        if ci is None or j is None or r.get("value_cr") is None:
            continue
        net[ci, k, j] += float(r["value_cr"]) * (1.0 if r.get("side") == "BUY" else -1.0 if r.get("side") == "SELL" else 0.0)
    ok = shift_nan(_cover_window(covered, 20, 16).astype(float)[:, None], 1)[:, 0] > 0           # window t-20..t-1
    out = {}
    for nm, ci in (("deal_mf20", 0), ("deal_fpi20", 1), ("deal_ins20", 2)):
        s = shift_nan(wsum(net[ci], 20), 1)
        out[nm] = np.where(ok[:, None], s, np.nan)
    return out


def load_insider(dates, syms, path=None):
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    prom = np.zeros((T, N))
    anyb = np.zeros((T, N))
    covered = np.zeros(T, dtype=bool)
    seen = set()
    for r in _jsonl(path or FEEDS / "insider.jsonl"):
        fd = r.get("filed_date")
        if not fd:
            continue
        k0 = bisect.bisect_left(dates, fd)
        if k0 < T and dates[k0] == fd:
            covered[k0] = True
        if r.get("revision") or r.get("acq_disp") != "ACQ" or r.get("mode") != "Market Purchase":
            continue
        key = (r.get("symbol"), r.get("person_name"), r.get("trade_from"), r.get("trade_to"), r.get("quantity"), r.get("value"), r.get("acq_disp"))
        if key in seen:
            continue
        seen.add(key)
        j = sx.get(str(r.get("symbol")))
        if j is None or r.get("value") is None:
            continue
        ts = fd
        fa = r.get("filed_at") or ""
        try:
            import datetime as _dt
            for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M"):
                try:
                    ts = _dt.datetime.strptime(fa, fmt).strftime("%Y-%m-%dT%H:%M:%S")
                    break
                except ValueError:
                    continue
        except Exception:                                                                   # noqa: BLE001
            ts = fd
        e = eff_session(dates, ts)
        if e >= T:
            continue
        v = float(r["value"]) / 1e7
        anyb[e, j] += v
        if "promoter" in str(r.get("person_category") or "").lower():
            prom[e, j] += v
    ok = _cover_window(covered, 20, 16)
    return {"ins_prom_buy20": np.where(ok[:, None], wsum(prom, 20), np.nan), "ins_any_buy20": np.where(ok[:, None], wsum(anyb, 20), np.nan)}


def load_orders(dates, syms, path=None):
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    ev = np.zeros((T, N))
    covered = np.zeros(T, dtype=bool)
    for r in _jsonl(path or FEEDS / "announcements.jsonl"):
        if r.get("kind") != "ANNOUNCEMENT":
            continue
        d = r.get("date")
        if d:
            k0 = bisect.bisect_left(dates, d)
            if k0 < T and dates[k0] == d:
                covered[k0] = True
        if r.get("category") != "Bagging/Receiving of orders/contracts" or not r.get("ts"):
            continue
        j = sx.get(str(r.get("symbol")))
        e = eff_session(dates, r["ts"])
        if j is not None and e < T:
            ev[e, j] += 1.0
    ok = _cover_window(covered, 5, 5)
    return {"order5": np.where(ok[:, None], (wsum(ev, 5) > 0).astype(float), np.nan)}


def board_meeting_ahead(dates, syms, cal, path=None):
    """int8 (T,N): sessions to the results board meeting (1..3) known by 15:30 of t, 0 = none; -1 = not covered (before BM_COVER_FROM)."""
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    cix = {d: i for i, d in enumerate(cal)}
    rows = {}
    for d in _jsonl(path or FEEDS / "announcements.jsonl"):
        if d.get("kind") != "BOARD_MEETING" or not d.get("is_results") or not d.get("meeting_date") or not d.get("ts"):
            continue
        rows.setdefault(d["symbol"], []).append((d["ts"], d["meeting_date"]))
    bm = np.zeros((T, N), dtype=np.int8)
    cut = [f"{dates[t]}T{CLOSE_HHMM}" for t in range(T)]
    start = bisect.bisect_left(dates, SC.BM_COVER_FROM)
    for s, lst in rows.items():
        j = sx.get(str(s))
        if j is None:
            continue
        lst.sort()
        tss = [x[0] for x in lst]
        for t in range(start, T):
            k = bisect.bisect_right(tss, cut[t]) - 1
            if k < 0:
                continue
            m = cix.get(lst[k][1])
            if m is not None and 1 <= m - t <= 3:
                bm[t, j] = m - t
    bm[:start] = -1
    return bm


def load_fo(dates, syms, fno, path=None):
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    oi = np.full((T, N), np.nan)
    bs = np.full((T, N), np.nan)
    for r in _jsonl(path or FEEDS / "fo_oi.jsonl"):
        k = bisect.bisect_left(dates, r.get("date") or "9999")
        j = sx.get(str(r.get("symbol")))
        if j is None or k >= T or dates[k] != r["date"]:
            continue
        if r.get("oi_chg_pct") is not None:
            oi[k, j] = float(r["oi_chg_pct"])
        if r.get("basis_pct") is not None:
            bs[k, j] = float(r["basis_pct"])
    return {"fo_oichg_z": SC.zprior(oi, lb=20, minp=15), "fo_basis_pct": bs}


def load_taxonomy(syms):
    import pandas as pd
    f = sorted(SNAP_DIR.glob("*.parquet"))[-1]
    snap = pd.read_parquet(f, columns=["symbol", "industry", "sub_industry"]).drop_duplicates("symbol").set_index("symbol")
    out = {}
    for col in ("industry", "sub_industry"):
        s = snap[col].reindex([str(x) for x in syms]).astype(object)
        s[(s == "(unmapped)") | s.isna()] = None
        out[col] = s.to_numpy()
    return out, f.name


def load_regime_full(upto, dates, syms):
    """study_candidates.load_regime plus the numeric market ER15 (same regime.py calls)."""
    import regime as RGM
    frames = RGM.load_frames(upto=upto, sessions=800, refresh=False)
    p = RGM.panel(frames, upto=upto, etf=RGM.etf_symbols(), max_rows=None)
    rows = {r["date"]: r["state"] for r in RGM.series_from_panel(p)}
    core = RGM._core(p)
    idx = np.where(np.isnan(core["idx"]), 0.0, core["idx"])
    lvl = np.cumprod(1.0 + idx)
    n = len(p.dates)
    below = np.zeros(n, dtype=bool)
    for t in range(199, n):
        below[t] = lvl[t] < lvl[t - 199:t + 1].mean()
    er, chop = {}, {}
    for t in range(n):
        e = RGM.market_er15(core["idx"], lvl, t)
        er[p.dates[t]] = np.nan if e is None else float(e)
        chop[p.dates[t]] = RGM.chop_state(e) or "MIXED"
    pd_ix = {d: i for i, d in enumerate(p.dates)}
    reg = np.array([rows.get(d, "UNKNOWN") for d in dates], dtype=object)
    chp = np.array([chop.get(d, "MIXED") if d in er else "MIXED" for d in dates], dtype=object)
    erv = np.array([er.get(d, np.nan) for d in dates])
    bl = np.array([bool(below[pd_ix[d]]) if d in pd_ix else False for d in dates])
    nt = {str(s): bool(x) for s, x in zip(p.syms, p.notetf)}
    notetf = np.array([nt.get(str(s), False) for s in syms], dtype=bool)
    return reg, chp, erv, bl, notetf


# ====================================================================== labels, folds, selection
def outcome_codes(ekind):
    """0 TARGET (target / gap target), 1 STOP (stop / gap stop), 2 TIMEOUT; -1 unscored."""
    out = np.full(ekind.shape, -1, dtype=np.int8)
    out[(ekind == 3) | (ekind == 4)] = 0
    out[(ekind == 1) | (ekind == 2)] = 1
    out[ekind == 0] = 2
    return out


def make_folds(dates, w0, t_hi, min_train_months=MIN_TRAIN_MONTHS, purge=PURGE):
    """Purged walk-forward by month. dates: all session strings; signal sessions w0..T-1; resolved (labelled) sessions w0..t_hi.
    A month is a test month when it is not among the first `min_train_months` months and none of its sessions lies beyond t_hi.
    train rows: t <= s0 - 1 - purge (their label windows end before the first test session)."""
    months = []
    for t in range(w0, len(dates)):
        m = dates[t][:7]
        if not months or months[-1] != m:
            months.append(m)
    folds = []
    for k, m in enumerate(months):
        idx = [t for t in range(w0, len(dates)) if dates[t][:7] == m]
        if k < min_train_months or idx[-1] > t_hi:
            continue
        folds.append(dict(month=m, s0=idx[0], s1=idx[-1], train_t_max=idx[0] - 1 - purge, months_before=k))
    return folds


def topk_mask(ev, date_idx, K, rng):
    """True for the K highest-ev rows within each date (ev -inf rows never chosen); ties broken by a seeded random key."""
    n = len(ev)
    key = rng.random(n)
    o = np.lexsort((key, -np.where(np.isfinite(ev), ev, -np.inf), date_idx))
    d = date_idx[o]
    start = np.concatenate([[True], d[1:] != d[:-1]])
    first = np.maximum.accumulate(np.where(start, np.arange(n), 0))
    rank = np.arange(n) - first
    sel = np.zeros(n, dtype=bool)
    sel[o[(rank < K) & np.isfinite(ev[o])]] = True
    return sel


def expected_net_r(P, class_means):
    return P @ np.asarray(class_means, dtype=float)


def class_mean_netr(y, netr):
    return np.array([float(np.mean(netr[y == k])) if (y == k).any() else 0.0 for k in range(3)])


def logloss(P, y):
    p = np.clip(P[np.arange(len(y)), y], 1e-12, 1.0)
    return float(-np.mean(np.log(p)))


# ====================================================================== models
def _lgb():
    import lightgbm as lgb
    return lgb


def n_threads():
    return int(os.environ.get("PAYOFF_THREADS", "1"))


def fit_lgb(Xtr, ytr, ttr, seed=SEED):
    lgb = _lgb()
    params = dict(LGB_PARAMS, num_threads=n_threads(), seed=seed)
    ts = np.unique(ttr)
    val_lo = ts[max(0, len(ts) - INNER_VAL_SESSIONS)]
    va = ttr >= val_lo
    tr = ttr <= val_lo - 1 - PURGE
    if tr.sum() < 1000 or va.sum() < 500:
        best = 100
    else:
        m = lgb.train(params, lgb.Dataset(Xtr[tr], ytr[tr]), num_boost_round=NUM_TREES_MAX, valid_sets=[lgb.Dataset(Xtr[va], ytr[va])],
                      callbacks=[lgb.early_stopping(EARLY_STOP, verbose=False)])
        best = int(m.best_iteration or NUM_TREES_MAX)
    best = max(20, min(NUM_TREES_MAX, best))
    return lgb.train(params, lgb.Dataset(Xtr, ytr), num_boost_round=best), best


class SmallLogit:
    """multinomial logistic with train-only median imputation and standardisation."""

    def __init__(self, C=1.0):
        self.C = C

    def fit(self, X, y):
        from sklearn.linear_model import LogisticRegression
        X = np.asarray(X, dtype=float)
        with np.errstate(all="ignore"):
            self.med = np.nanmedian(X, axis=0)
        self.med = np.where(np.isfinite(self.med), self.med, 0.0)
        Xi = np.where(np.isfinite(X), X, self.med)
        self.mu, self.sd = Xi.mean(0), Xi.std(0)
        self.sd = np.where(self.sd > 1e-9, self.sd, 1.0)
        self.m = LogisticRegression(C=self.C, max_iter=300).fit((Xi - self.mu) / self.sd, y)
        self.classes_ = self.m.classes_
        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        Xi = np.where(np.isfinite(X), X, self.med)
        p = self.m.predict_proba((Xi - self.mu) / self.sd)
        out = np.full((len(X), 3), 1e-9)
        out[:, self.classes_] = p
        return out / out.sum(1, keepdims=True)


# ====================================================================== statistics
def _f(x, nd=4):
    return SC._f(x, nd)


def abs_stats(netr, t, j, seed):
    if len(netr) < 5:
        return dict(n=int(len(netr)), mean=_f(float(np.mean(netr))) if len(netr) else None, ci95=None)
    r = PP.two_way(netr, t, j, seed)
    mean, lo, hi, p, _ = r
    return dict(n=int(len(netr)), sessions=int(len(np.unique(t))), mean=_f(mean), ci95=[_f(lo), _f(hi)] if lo is not None else None, p=_f(p), win_pct=_f(float((netr > 0).mean() * 100), 1),
                p05=_f(np.percentile(netr, 5), 3), p95=_f(np.percentile(netr, 95), 3))


def day_sums(netr, t, all_days):
    ix = np.searchsorted(all_days, t)
    return np.bincount(ix, weights=netr, minlength=len(all_days)), np.bincount(ix, minlength=len(all_days)).astype(float)


def diff_ci(sa, na, sb, nb, seed, B=BOOT):
    """date-clustered bootstrap of mean_a - mean_b over the test sessions."""
    nd = len(sa)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, nd, size=(B, nd))
    with np.errstate(all="ignore"):
        ma = sa[pick].sum(1) / na[pick].sum(1)
        mb = sb[pick].sum(1) / nb[pick].sum(1)
    d = ma - mb
    d = d[np.isfinite(d)]
    pt = (sa.sum() / na.sum()) - (sb.sum() / nb.sum()) if na.sum() > 0 and nb.sum() > 0 else np.nan
    if len(d) < 100:
        return dict(diff=_f(pt), ci95=None)
    lo, hi = np.percentile(d, [2.5, 97.5])
    return dict(diff=_f(pt), ci95=[_f(lo), _f(hi)])


# ====================================================================== the run
def build_dataset(upto, window, progress=True, cache=None, features_only=False):
    """load -> features -> pool -> labels. Returns the dataset dict (all float32 / small ints)."""
    T0 = time.time()
    timings = {}

    def lap(name, t0):
        timings[name] = round(time.time() - t0, 1)
        if progress:
            print(f"[{name}] {timings[name]}s", flush=True)

    key = [upto, window, SC.WARMUP, protocol_sha256()]
    if cache and Path(cache).exists():
        z = np.load(cache, allow_pickle=True)
        if json.loads(str(z["__key__"])) == key:
            ds = {k: z[k] for k in z.files if k not in ("__key__",)}
            ds["dates"] = list(ds["dates"])
            ds["feature_names"] = list(ds["feature_names"])
            ds["meta"] = json.loads(str(ds["meta"]))
            if progress:
                print("dataset loaded from cache", flush=True)
            return ds
    t0 = time.time()
    D = SC.load_bars(upto, window + SC.WARMUP, progress)
    dates = D["dates"]
    T, N = D["c"].shape
    syms = D["syms"]
    regime, chop, er15, below200, notetf = load_regime_full(upto, dates, syms)
    D["notetf"] = notetf
    lap("load", t0)
    t0 = time.time()
    ext = dict(regime=regime, chop=chop, idx_below200=below200, react=np.zeros((T, N), dtype=bool), bm_ahead=np.zeros((T, N), dtype=np.int8),
               listing_ord=np.full(N, np.nan), listing_idx=None, date_ord=[__import__("datetime").date.fromisoformat(d).toordinal() for d in dates])
    F = SC.compute_features(D, ext)
    cnt, flags = PP.presence_flags(D, F)
    dist = PP.distribution_class(D, F)
    fwd8 = PP.forward_bad(D)
    wash = washout_mask(D, F)
    lap("features_base", t0)
    t0 = time.time()
    react, _bm_old, cal_meta = SC.load_calendars(dates, syms)
    cal, _ = SC._session_lookup(dates, SC.future_sessions(dates[-1]))
    bm = board_meeting_ahead(dates, syms, cal)
    cat = {}
    z = np.zeros((T, N))
    cat["res_today"] = react.astype(float)
    cat["res_last5"] = (SC.rmax(shift_nan(react.astype(float), 1), 5, 1) > 0).astype(float)
    cat["res_due13"] = np.where(bm < 0, np.nan, ((bm >= 1) & (bm <= 3)).astype(float))
    cat.update(load_orders(dates, syms))
    cat.update(load_deals(dates, syms))
    cat.update(load_insider(dates, syms))
    fno = json.loads(FNO_PATH.read_text(encoding="utf-8"))
    fno_set = {str(s).strip().upper() for s in fno}
    fno_flag = np.array([str(s).upper() in fno_set for s in syms])
    fo = load_fo(dates, syms, fno_flag)
    for k, v in fo.items():
        cat[k] = np.where(fno_flag[None, :], v, np.nan)
    tax, tax_file = load_taxonomy(syms)
    try:
        import weights
        sh = weights.shares()
        shares = np.array([sh.get(str(s), np.nan) for s in syms], dtype=float)
    except Exception:                                                                       # noqa: BLE001
        shares = np.full(N, np.nan)
    X = dict(auction_switch=AUCTION_SWITCH, regime=regime, chop=chop, er15=er15, idx_below200=below200, industry=tax["industry"], sub_industry=tax["sub_industry"], fno=fno_flag, shares_cr=shares, cat=cat)
    lap("feeds", t0)

    w0 = T - window
    t_hi = T - 1 - PP.K
    win_rows = np.arange(T) >= w0
    tier_ix = SC.tier_index(F["turn_med_y"])
    adr_rs_full = D["c"] * F["adr"] / 100.0
    base = (F["liq"] & np.isfinite(F["adr"]) & np.isfinite(D["avg"]) & (D["avg"] > 0) & ~F["locked"] & win_rows[:, None])
    pool_mask = base.copy()
    pool_mask[t_hi + 1:] = False
    pt, pj = np.nonzero(pool_mask)
    n_pool = len(pt)
    t0 = time.time()
    Xmat = np.full((n_pool, len(FEATURES)), np.nan, dtype=np.float32)
    got = set()
    fi = {k: i for i, k in enumerate(FEATURES)}
    for name, arr in iter_features(D, F, X):
        Xmat[:, fi[name]] = np.asarray(arr)[pt, pj].astype(np.float32)
        got.add(name)
        del arr
    assert got == set(FEATURES), set(FEATURES) ^ got
    lap("features_all", t0)
    if features_only:                                             # feature dry-run: no label or outcome is computed
        return dict(X=Xmat, feature_names=list(FEATURES), t=pt, j=pj, dates=list(dates), auction=auction_mask(D, X)[pt, pj], meta=dict(w0=int(w0), t_hi=int(t_hi)))
    t0 = time.time()
    W = PP.gather_windows(D, pt, pj)
    S = dict(c=D["c"][pt, pj], avg=D["avg"][pt, pj], low=D["l"][pt, pj], adr=adr_rs_full[pt, pj])
    pool_void = fwd8[pt, pj]
    tiers_pool = tier_ix[pt, pj]
    cb = np.array([PP.LEDGER.tier_costs(x)[0] for x in SC.TIERS])[tiers_pool]
    cs = np.array([PP.LEDGER.tier_costs(x)[1] for x in SC.TIERS])[tiers_pool]
    lab = {}
    for name, spec in LABELS.items():
        r = PP.simulate(W, S, "C1", spec["exit"], cb=cb, cs=cs)
        ok = (r["status"] == 1) & ~pool_void
        y = outcome_codes(r["ekind"])
        ok &= (y >= 0)
        lab[name] = dict(y=np.where(ok, y, -1).astype(np.int8), netR=np.where(ok, r["netR"], np.nan).astype(np.float32))
    lap("labels", t0)
    aff_full = auction_mask(D, X)
    auction_pool = aff_full[pt, pj]
    flags_ls = flags[2][pt, pj]
    cnt_b = cnt[pt, pj].astype(np.int16) - (auction_pool & flags_ls).astype(np.int16)
    ds = dict(auction=auction_pool, cnt_b=cnt_b, X=Xmat, feature_names=np.array(FEATURES, dtype=object), t=pt.astype(np.int32), j=pj.astype(np.int32), tier=tiers_pool.astype(np.int8),
              wash=wash[pt, pj], cnt=cnt[pt, pj].astype(np.int16), dates=np.array(dates, dtype=object))
    for name, d in lab.items():
        ds[f"y_{name}"] = d["y"]
        ds[f"r_{name}"] = d["netR"]
    meta = dict(w0=int(w0), t_hi=int(t_hi), T=int(T), N=int(N), n_pool=int(n_pool), syms=[str(s) for s in syms], taxonomy_file=tax_file,
                regime_share={s: int(((regime == s) & win_rows).sum()) for s in list(SC.STATES) + ["UNKNOWN"]},
                shares_available=int(np.isfinite(shares).sum()), calendars=cal_meta, timings=timings,
                pool_void_fwd_corporate_action=int(pool_void.sum()), universe_median_per_session=int(np.median(base[win_rows].sum(1))))
    ds["meta"] = np.array(json.dumps(meta, default=SC._json_default))
    if cache:
        np.savez(cache, __key__=np.array(json.dumps(key)), **ds)
    ds["meta"] = meta
    ds["dates"] = list(dates)
    ds["feature_names"] = list(FEATURES)
    return ds


def coverage_table(ds):
    dates, t, X = ds["dates"], ds["t"], ds["X"]
    mon = np.array([dates[i][:7] for i in t])
    months = sorted(set(mon))
    ok = ds["y_T15"] >= 0
    out = {}
    for k, name in enumerate(ds["feature_names"]):
        col = np.isfinite(X[:, k])
        out[name] = {m: _f(float(col[(mon == m) & ok].mean()), 3) if ((mon == m) & ok).any() else None for m in months}
    return months, out


def walk_forward(ds, label, folds, seed, importance=False, progress=True, exclude_auction=False):
    X, t, j, tier = ds["X"], ds["t"], ds["j"], ds["tier"]
    y_all, r_all = ds[f"y_{label}"], ds[f"r_{label}"]
    names = ds["feature_names"]
    lg_ix = [names.index(k) for k in LOGIT_FEATURES]
    cnt_ix = names.index("pres_cnt")
    ok_all = (y_all >= 0) & ~(ds["auction"] if exclude_auction else np.zeros(len(y_all), dtype=bool))
    keep = {k: [] for k in ("row", "fold", "Pm", "Pl", "Pc", "Pw", "Pp")}
    cm_fold = []
    imp = []
    best_iters = []
    rng_imp = np.random.default_rng(seed + 5)
    groups = {}
    for i, nm in enumerate(names):
        groups.setdefault(GROUP_OF[nm], []).append(i)
    for fi_, fd in enumerate(folds):
        tr = ok_all & (t <= fd["train_t_max"])
        te = ok_all & (t >= fd["s0"]) & (t <= fd["s1"])
        ytr, yte = y_all[tr].astype(int), y_all[te].astype(int)
        Xtr, Xte = X[tr], X[te]
        t0 = time.time()
        model, best = fit_lgb(Xtr, ytr, t[tr], seed)
        best_iters.append(best)
        Pm = model.predict(Xte)
        lg = SmallLogit().fit(Xtr[:, lg_ix], ytr)
        Pl = lg.predict_proba(Xte[:, lg_ix])
        lc = SmallLogit().fit(Xtr[:, [cnt_ix]], ytr)
        Pc = lc.predict_proba(Xte[:, [cnt_ix]])
        wcol = ds["wash"][tr].astype(float)[:, None]
        lw = SmallLogit().fit(wcol, ytr)
        Pw = lw.predict_proba(ds["wash"][te].astype(float)[:, None])
        prior = np.bincount(ytr, minlength=3) / len(ytr)
        Pp = np.tile(prior, (int(te.sum()), 1))
        cm = class_mean_netr(ytr, r_all[tr].astype(float))
        cm_fold.append(cm.tolist())
        rows = np.flatnonzero(te)
        for k, v in (("row", rows), ("fold", np.full(len(rows), fi_)), ("Pm", Pm), ("Pl", Pl), ("Pc", Pc), ("Pw", Pw), ("Pp", Pp)):
            keep[k].append(v)
        if importance:
            base_ll = logloss(Pm, yte)
            perm = rng_imp.permutation(len(Xte))
            single = {}
            for i, nm in enumerate(names):
                Xp = Xte.copy()
                Xp[:, i] = Xte[perm, i]
                single[nm] = logloss(model.predict(Xp), yte) - base_ll
            gimp = {}
            for g, ixs in groups.items():
                Xp = Xte.copy()
                Xp[:, ixs] = Xte[perm][:, ixs]
                gimp[g] = logloss(model.predict(Xp), yte) - base_ll
            top = sorted(single, key=lambda k: -single[k])[:12]
            pair = {}
            for a in range(len(top)):
                for b in range(a + 1, len(top)):
                    ia, ib = names.index(top[a]), names.index(top[b])
                    Xp = Xte.copy()
                    Xp[:, [ia, ib]] = Xte[perm][:, [ia, ib]]
                    pair[f"{top[a]} x {top[b]}"] = (logloss(model.predict(Xp), yte) - base_ll) - single[top[a]] - single[top[b]]
            imp.append(dict(fold=fd["month"], single=single, group=gimp, pair=pair, base_ll=base_ll))
        if progress:
            print(f"  [{label}] fold {fd['month']}: train {int(tr.sum())} test {int(te.sum())} trees {best} ll={logloss(Pm, yte):.4f} ({time.time() - t0:.0f}s)", flush=True)
    cat = {k: np.concatenate(v) for k, v in keep.items()}
    return dict(pred=cat, class_means=cm_fold, best_iters=best_iters, importance=imp)


def evaluate(ds, label, wf, folds, seed):
    t, j = ds["t"], ds["j"]
    y_all, r_all = ds[f"y_{label}"], ds[f"r_{label}"]
    pr = wf["pred"]
    rows = pr["row"]
    fold_ix = pr["fold"]
    tt, jj = t[rows], j[rows]
    y = y_all[rows].astype(int)
    r = r_all[rows].astype(float)
    cm = np.array(wf["class_means"])[fold_ix]                                  # (n,3) per-row fold class means
    tgt = LABELS[label]["target_r"]
    ev = {"model": (pr["Pm"] * cm).sum(1), "logit": (pr["Pl"] * cm).sum(1)}
    ev["model_nominal"] = pr["Pm"][:, 0] * tgt - pr["Pm"][:, 1] + pr["Pm"][:, 2] * cm[:, 2]
    rng = np.random.default_rng(seed + 11)
    names = ds["feature_names"]
    cnt = ds["cnt_b"][rows].astype(float)
    wash = ds["wash"][rows]
    months = np.array([ds["dates"][i][:7] for i in tt])
    all_days = np.unique(tt)
    res = dict(label=label, n_test_rows=int(len(rows)), test_sessions=int(len(all_days)), pool_mean_netR=_f(float(r.mean())),
               class_share_test=[_f(float((y == k).mean())) for k in range(3)], strategies={}, per_month={}, diff={}, logloss={}, folds=[])
    strat = {}
    for K in KS:
        strat[f"model_K{K}"] = topk_mask(ev["model"], tt, K, np.random.default_rng(seed + 100 + K))
        strat[f"model_nominal_K{K}"] = topk_mask(ev["model_nominal"], tt, K, np.random.default_rng(seed + 150 + K))
        strat[f"a_logit_K{K}"] = topk_mask(ev["logit"], tt, K, np.random.default_rng(seed + 200 + K))
        strat[f"b_count_K{K}"] = topk_mask(cnt, tt, K, np.random.default_rng(seed + 300 + K))
        strat[f"c_washout_K{K}"] = topk_mask(np.where(wash, 0.0, -np.inf), tt, K, np.random.default_rng(seed + 400 + K))
        strat[f"d_random_K{K}"] = topk_mask(np.zeros(len(tt)), tt, K, np.random.default_rng(seed + 500 + K))
    strat["model_thr"] = ev["model"] > EV_THRESHOLD
    strat["a_logit_thr"] = ev["logit"] > EV_THRESHOLD
    day_cache = {}
    for nm, m in strat.items():
        x = r[m]
        res["strategies"][nm] = abs_stats(x, tt[m], jj[m], seed + (hash(nm) % 1000))
        day_cache[nm] = day_sums(x, tt[m], all_days)
        pm = {}
        for mo in sorted(set(months)):
            sel = m & (months == mo)
            pm[mo] = dict(n=int(sel.sum()), mean=_f(float(r[sel].mean())) if sel.any() else None)
        res["per_month"][nm] = pm
        valid = [v["mean"] for v in pm.values() if v["mean"] is not None]
        res["strategies"][nm]["months_positive"] = f"{sum(1 for v in valid if v > 0)}/{len(valid)}"
        res["strategies"][nm]["months_positive_share"] = _f(sum(1 for v in valid if v > 0) / len(valid)) if valid else None
    for K in KS:
        for b in ("a_logit", "b_count", "c_washout", "d_random"):
            sa, na = day_cache[f"model_K{K}"]
            sb, nb = day_cache[f"{b}_K{K}"]
            res["diff"][f"model_K{K}_minus_{b}"] = diff_ci(sa, na, sb, nb, seed + 700 + K)
    # reference: pool mean per month
    res["pool_per_month"] = {mo: _f(float(r[months == mo].mean())) for mo in sorted(set(months))}
    # log loss (pooled and per fold)
    for nm, P in (("model", pr["Pm"]), ("a_logit", pr["Pl"]), ("b_count", pr["Pc"]), ("c_washout", pr["Pw"]), ("d_prior", pr["Pp"])):
        res["logloss"][nm] = dict(pooled=_f(logloss(P, y), 5), per_fold=[_f(logloss(P[fold_ix == k], y[fold_ix == k]), 5) for k in range(len(folds))])
    # calibration of P(TARGET)
    p = pr["Pm"][:, 0]
    qs = np.quantile(p, np.linspace(0, 1, 11))
    bins = np.clip(np.searchsorted(qs, p, side="right") - 1, 0, 9)
    cal = []
    for b in range(10):
        s = bins == b
        cal.append(dict(decile=b + 1, n=int(s.sum()), mean_pred_target=_f(float(p[s].mean())), realised_target=_f(float((y[s] == 0).mean())),
                        realised_stop=_f(float((y[s] == 1).mean())), realised_timeout=_f(float((y[s] == 2).mean())),
                        mean_pred_ev=_f(float(ev["model"][s].mean())), realised_netR=_f(float(r[s].mean()))))
    res["calibration"] = cal
    res["calibration_max_abs_gap"] = _f(max(abs(c_["mean_pred_target"] - c_["realised_target"]) for c_ in cal))
    # spread of predicted EV (does the model separate at all)
    res["ev_model_quantiles"] = [_f(float(x)) for x in np.quantile(ev["model"], [0.01, 0.25, 0.5, 0.75, 0.99])]
    res["ev_corr_with_realised"] = _f(float(np.corrcoef(ev["model"], r)[0, 1]))
    res["folds"] = [dict(month=f["month"], class_means_netR=[_f(x) for x in wf["class_means"][i]], trees=wf["best_iters"][i], n_test=int((fold_ix == i).sum())) for i, f in enumerate(folds)]
    return res


def summarize_importance(wf, names):
    imp = wf["importance"]
    if not imp:
        return None
    single = {nm: float(np.mean([f["single"][nm] for f in imp])) for nm in names}
    folds_pos = {nm: int(sum(1 for f in imp if f["single"][nm] > 0)) for nm in names}
    group = {g: float(np.mean([f["group"][g] for f in imp])) for g in imp[0]["group"]}
    pair = {k: float(np.mean([f["pair"][k] for f in imp if k in f["pair"]])) for k in {k for f in imp for k in f["pair"]}}
    top = sorted(single, key=lambda k: -single[k])
    return dict(
        single_top=[dict(feature=k, group=GROUP_OF[k], desc=DESC[k], dlogloss=_f(single[k] * 1e4, 2), folds_positive=f"{folds_pos[k]}/{len(imp)}") for k in top[:20]],
        group=[dict(group=g, dlogloss=_f(v * 1e4, 2)) for g, v in sorted(group.items(), key=lambda kv: -kv[1])],
        catalyst_features=[dict(feature=k, dlogloss=_f(single[k] * 1e4, 2), folds_positive=f"{folds_pos[k]}/{len(imp)}") for k in names if GROUP_OF[k] in CATALYST_GROUPS],
        breadth_features=[dict(feature=k, dlogloss=_f(single[k] * 1e4, 2), folds_positive=f"{folds_pos[k]}/{len(imp)}") for k in names if GROUP_OF[k] in BREADTH_GROUPS],
        pairs_top=[dict(pair=k, interaction_dlogloss=_f(v * 1e4, 2)) for k, v in sorted(pair.items(), key=lambda kv: -kv[1])[:10]],
        unit="mean over test folds of (log-loss after permuting - base log-loss) x 1e4; positive = the model needs it", note="descriptive only, not new rules")


def verdict_from(res):
    s, d = res["strategies"], res["diff"]
    ok_abs, ok_diff, ok_months = True, True, True
    for K in KS:
        st = s[f"model_K{K}"]
        lo = (st.get("ci95") or [None])[0]
        ok_abs &= lo is not None and lo > 0
        ok_months &= (st.get("months_positive_share") or 0) >= 0.60
        for b in ("a_logit", "b_count", "c_washout", "d_random"):
            dd = d[f"model_K{K}_minus_{b}"].get("ci95")
            ok_diff &= bool(dd) and dd[0] is not None and dd[0] > 0
    if ok_abs and ok_diff and ok_months:
        return "CONDITIONAL EDGE (exploratory)"
    if ok_diff:
        return "BEATS BASELINES, NOT PROFITABLE"
    return "NO CONDITIONAL EDGE SEEN"


# ====================================================================== script-drift guard and runs.log (audit M3, 2026-11-01)
RUNS_LOG = OUT_DIR / "runs.log"                          # append-only; one start and one end line per run


def script_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def require_script_hash(rec: dict) -> None:
    """Refuse to run if this script changed after the pre-registration was written (a prereg with no script hash also refuses)."""
    if rec.get("script_sha256_at_write") != script_sha():
        raise RuntimeError(f"{Path(__file__).name} changed after the pre-registration was written (script hash differs or is not recorded)")


def _append_jsonl(path: Path, rec: dict) -> None:
    """Append-only writer. Never truncates or rewrites existing lines."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def log_run_start(path: Path, rec: dict, prereg_path: Path, **extra) -> None:
    _append_jsonl(path, dict(event="run_start", timestamp=_now(), prereg=Path(prereg_path).name,
                             protocol_sha256=rec["protocol_sha256"], script_sha256=script_sha(), **extra))


def log_run_end(path: Path, rec: dict, results_path: Path, runtime_sec: float) -> None:
    rp = Path(results_path)
    _append_jsonl(path, dict(event="run_end", timestamp=_now(), protocol_sha256=rec["protocol_sha256"],
                             results_file=rp.name, results_sha256=hashlib.sha256(rp.read_bytes()).hexdigest(),
                             runtime_sec=round(float(runtime_sec), 1)))


def drift_disclosure() -> str:
    """One report line: does this script still match the script hash the pre-registration recorded?"""
    mt = dt.datetime.fromtimestamp(Path(__file__).stat().st_mtime).astimezone().isoformat(timespec="minutes")
    try:
        at_write = json.loads(PREREG_PATH.read_text(encoding="utf-8")).get("script_sha256_at_write")
    except (OSError, ValueError):
        at_write = None
    now = script_sha()
    if at_write is None:
        return f"Script drift after pre-registration: Unverified (the pre-registration records no script hash; script sha256 `{now[:12]}`, file mtime {mt})."
    if at_write == now:
        return f"Script drift after pre-registration: none (script sha256 `{now[:12]}` matches the pre-registration)."
    return (f"Script drift after pre-registration: YES (script sha256 `{now[:12]}` differs from `{at_write[:12]}` recorded at write; "
            f"file mtime {mt}; disclosed here, not re-verified by a rerun).")


def run(upto=SC.UPTO, window=SC.WINDOW, out_path=RESULTS_PATH, prereg_path=PREREG_PATH, cache=None, progress=True, importance=True):
    prereg = load_prereg(prereg_path)                           # FIRST: no prereg -> nothing is loaded or computed
    require_script_hash(prereg)                 # audit M3: refuse if the script changed after registration
    log_run_start(RUNS_LOG, prereg, prereg_path, upto=upto, window=window)
    t_start = time.time()
    ds = build_dataset(upto, window, progress, cache)
    dates, meta = ds["dates"], ds["meta"]
    folds = make_folds(dates, meta["w0"], meta["t_hi"])
    months, cov = coverage_table(ds)
    results = dict(meta=dict(study="payoff_model", asof=upto, status="EXPLORATORY; nothing here is a registry input; the word PROVEN is not used",
                             prereg_protocol_sha256=prereg["protocol_sha256"], prereg_file_sha256=prereg["file_sha256"], seed=SEED,
                             signal_sessions=[dates[meta["w0"]], dates[-1]], resolved_signal_sessions=[dates[meta["w0"]], dates[meta["t_hi"]]],
                             n_pool_rows=meta["n_pool"], n_features=len(FEATURES), folds=[f["month"] for f in folds], build=meta),
                   coverage=dict(months=months, share_non_missing=cov), labels={})
    for label in LABELS:
        wf = walk_forward(ds, label, folds, SEED, importance=(importance and LABELS[label]["primary"]), progress=progress)
        ev = evaluate(ds, label, wf, folds, SEED)
        if LABELS[label]["primary"]:
            ev["verdict"] = verdict_from(ev)
            ev["importance"] = summarize_importance(wf, ds["feature_names"])
        results["labels"][label] = ev
    wf2 = walk_forward(ds, "T15", folds, SEED, importance=False, progress=progress, exclude_auction=True)
    ev2 = evaluate(ds, "T15", wf2, folds, SEED)
    ev2["verdict"] = verdict_from(ev2)
    results["sensitivity_excl_auction_T15"] = ev2
    order = ["NO CONDITIONAL EDGE SEEN", "BEATS BASELINES, NOT PROFITABLE", "CONDITIONAL EDGE (exploratory)"]
    results["verdict_all_rows"] = results["labels"]["T15"]["verdict"]
    results["verdict"] = min((results["labels"]["T15"]["verdict"], ev2["verdict"]), key=order.index)
    aff = ds["auction"]
    ok15 = ds["y_T15"] >= 0
    tt = ds["t"]
    results["auction_rows"] = dict(switch_date=AUCTION_SWITCH, pool_rows_affected=int(aff.sum()), pool_rows_total=int(len(aff)), share=_f(float(aff.mean()), 4),
                                   scored_rows_affected=int((aff & ok15).sum()),
                                   test_rows_affected=int((aff & ok15 & (tt >= folds[0]["s0"])).sum()), test_rows_total=int((ok15 & (tt >= folds[0]["s0"])).sum()))
    results["runtime_sec"] = round(time.time() - t_start, 1)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(results, indent=1, default=SC._json_default), encoding="utf-8")
    log_run_end(RUNS_LOG, prereg, out_path, results["runtime_sec"])
    return results


def _r(x, nd=3):
    return "n/a" if x is None else f"{x:+.{nd}f}"


def _ci(c):
    return "n/a" if not c or c[0] is None else f"[{c[0]:+.3f}, {c[1]:+.3f}]"


def build_tables(res):
    """Markdown tables from results.json (the narrative is written by hand around them)."""
    L = res["labels"]["T15"]
    out = {}
    folds = L["folds"]
    rows = ["| month | test rows | pool mean | model K5 (n) | model K10 (n) | logit K10 | count K10 | washout K10 | random K10 |", "|---|---|---|---|---|---|---|---|---|"]
    pm = L["per_month"]
    for f in folds:
        m = f["month"]
        g = lambda k: pm[k][m]
        cell = lambda k: f"{_r(g(k)['mean'], 2)} ({g(k)['n']})"
        rows.append(f"| {m} | {f['n_test']} | {_r(L['pool_per_month'][m], 2)} | {cell('model_K5')} | {cell('model_K10')} | {_r(g('a_logit_K10')['mean'], 2)} | "
                    f"{_r(g('b_count_K10')['mean'], 2)} | {_r(g('c_washout_K10')['mean'], 2)} | {_r(g('d_random_K10')['mean'], 2)} |")
    out["monthly"] = "\n".join(rows)
    rows = ["| strategy | n | mean net R [CI95 wider-of-two] | win % | months + | model minus it [CI95] |", "|---|---|---|---|---|---|"]
    for K in KS:
        for nm, lab in ((f"model_K{K}", "MODEL"), (f"a_logit_K{K}", "a logit"), (f"b_count_K{K}", "b count"), (f"c_washout_K{K}", "c washout"), (f"d_random_K{K}", "d random")):
            st = L["strategies"][nm]
            d = L["diff"].get(f"model_K{K}_minus_{nm.split('_K')[0]}")
            rows.append(f"| {lab} K{K} | {st['n']} | {_r(st['mean'])} {_ci(st.get('ci95'))} | {st.get('win_pct')} | {st.get('months_positive')} | "
                        f"{'' if d is None else _r(d['diff']) + ' ' + _ci(d.get('ci95'))} |")
    for nm, lab in (("model_thr", f"MODEL EV > {EV_THRESHOLD}"), ("a_logit_thr", f"logit EV > {EV_THRESHOLD}"), ("model_nominal_K5", "MODEL nominal-EV K5"), ("model_nominal_K10", "MODEL nominal-EV K10")):
        st = L["strategies"][nm]
        rows.append(f"| {lab} | {st['n']} | {_r(st['mean'])} {_ci(st.get('ci95'))} | {st.get('win_pct')} | {st.get('months_positive')} | |")
    out["strategies"] = "\n".join(rows)
    S = res.get("sensitivity_excl_auction_T15")
    if S:
        rows = ["| excluding auction-close rows | n | mean net R [CI95] | months + | model minus a / b / c / d (CI-low) |", "|---|---|---|---|---|"]
        for K in KS:
            st = S["strategies"][f"model_K{K}"]
            lows = " / ".join(_r(((S["diff"][f"model_K{K}_minus_{b}"].get("ci95") or [None])[0]), 3) for b in ("a_logit", "b_count", "c_washout", "d_random"))
            rows.append(f"| MODEL K{K} | {st['n']} | {_r(st['mean'])} {_ci(st.get('ci95'))} | {st.get('months_positive')} | {lows} |")
            for b, lab in (("a_logit", "a logit"), ("b_count", "b count"), ("c_washout", "c washout"), ("d_random", "d random")):
                sb = S["strategies"][f"{b}_K{K}"]
                rows.append(f"| {lab} K{K} | {sb['n']} | {_r(sb['mean'])} {_ci(sb.get('ci95'))} | {sb.get('months_positive')} | |")
        out["excl"] = "\n".join(rows)
    rows = ["| decile of P(T) | n | mean predicted P(T) | realised P(T) | realised stop | realised timeout | mean predicted EV | realised net R |", "|---|---|---|---|---|---|---|---|"]
    for c_ in L["calibration"]:
        rows.append(f"| {c_['decile']} | {c_['n']} | {c_['mean_pred_target']:.3f} | {c_['realised_target']:.3f} | {c_['realised_stop']:.3f} | {c_['realised_timeout']:.3f} | "
                    f"{_r(c_['mean_pred_ev'])} | {_r(c_['realised_netR'])} |")
    out["calibration"] = "\n".join(rows)
    rows = ["| model | pooled log-loss | per fold |", "|---|---|---|"]
    for k, v in L["logloss"].items():
        rows.append(f"| {k} | {v['pooled']:.5f} | {', '.join(f'{x:.4f}' for x in v['per_fold'])} |")
    out["logloss"] = "\n".join(rows)
    imp = L.get("importance")
    if imp:
        rows = ["| rank | feature | group | what it is | dlogloss x1e4 | folds + |", "|---|---|---|---|---|---|"]
        for i, e in enumerate(imp["single_top"][:12], 1):
            rows.append(f"| {i} | {e['feature']} | {e['group']} | {e['desc']} | {e['dlogloss']} | {e['folds_positive']} |")
        out["importance"] = "\n".join(rows)
        out["groups"] = "\n".join(["| group | dlogloss x1e4 (whole group permuted) |", "|---|---|"] + [f"| {e['group']} | {e['dlogloss']} |" for e in imp["group"]])
        out["catalyst"] = "\n".join(["| catalyst feature | dlogloss x1e4 | folds + |", "|---|---|---|"] + [f"| {e['feature']} | {e['dlogloss']} | {e['folds_positive']} |" for e in imp["catalyst_features"]])
        out["breadth"] = "\n".join(["| breadth / theme feature | dlogloss x1e4 | folds + |", "|---|---|---|"] + [f"| {e['feature']} | {e['dlogloss']} | {e['folds_positive']} |" for e in imp["breadth_features"]])
        out["pairs"] = "\n".join(["| pair | interaction dlogloss x1e4 |", "|---|---|"] + [f"| {e['pair']} | {e['interaction_dlogloss']} |" for e in imp["pairs_top"][:6]])
    cov = res["coverage"]
    months = cov["months"]
    rows = ["| feature group | " + " | ".join(m[2:] for m in months) + " |", "|---|" + "---|" * len(months)]
    by_group = {}
    for nm, d in cov["share_non_missing"].items():
        by_group.setdefault(GROUP_OF[nm], []).append(nm)
    for g, names in by_group.items():
        if g in CATALYST_GROUPS or g in ("theme", "sub_theme"):
            continue
        cells = []
        for m in months:
            v = [cov["share_non_missing"][n][m] for n in names if cov["share_non_missing"][n][m] is not None]
            cells.append(f"{min(v):.2f}" if min(v) == max(v) else f"{min(v):.2f}-{max(v):.2f}")
        rows.append(f"| {g} | " + " | ".join(cells) + " |")
    for g in ("theme", "sub_theme") + CATALYST_GROUPS:
        for n in by_group.get(g, []):
            if g in ("theme", "sub_theme") and not n.endswith(("breadth", "ft", "leader")):
                continue
            rows.append(f"| {n} | " + " | ".join(f"{cov['share_non_missing'][n][m]:.2f}" for m in months) + " |")
    out["coverage"] = "\n".join(rows)
    return out


def tables_main(path=RESULTS_PATH):
    res = json.loads(Path(path).read_text(encoding="utf-8"))
    for k, v in build_tables(res).items():
        print(f"\n### {k}\n{v}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-prereg", action="store_true", help="write prereg.json (no data loaded) and exit")
    ap.add_argument("--cache", default=None, help="scratch npz cache of the assembled dataset")
    ap.add_argument("--no-importance", action="store_true")
    ap.add_argument("--tables", action="store_true", help="print the report tables from results.json")
    a = ap.parse_args(argv)
    if a.tables:
        tables_main()
        return 0
    if a.write_prereg:
        print(protocol_sha256())
        print(write_prereg())
        return 0
    res = run(cache=a.cache, importance=not a.no_importance)
    print(res["verdict"], res["runtime_sec"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
