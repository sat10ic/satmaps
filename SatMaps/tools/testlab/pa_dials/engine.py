"""PA-DIALS data layer: loading, corporate-action adjustment, charts (daily / weekly), market series, sealed-window guard, prereg.

Hard rules (enforced in code, tested): no outcome is computed unless design/data/pa_dials/prereg.json exists and its sha256 verifies; no
bar after DISC_END is read unless the logged unlock is on (named step + environment variable + matching prereg sha + sealed manifest
intact + not opened before). Writes only under design/data/pa_dials/. No network, no git. Never writes the word PROVEN.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from .consts import *  # noqa: F401,F403
from .consts import ATR_N, ADJ_THRESH, DISC_END, DISC_START, HOLD_END, HOLD_START, LARGE_CR, LOAD_FROM, MID_CR, MIN_CLOSE, TURN_MIN_LAKH, UNLOCK_ENV, UNLOCK_VALUE

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "web" / "tools"))

OUT_DIR = ROOT / "design" / "data" / "pa_dials"
PREREG_PATH = OUT_DIR / "prereg.json"
MARKER_PATH = OUT_DIR / "holdout_opened.json"
MANIFEST_PATH = OUT_DIR / "sealed_manifest.json"
UNLOCK_LOG = OUT_DIR / "unlock_log.jsonl"
CACHE_DIR = OUT_DIR / "_cache"
FEED = ROOT / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl"


# ================================================================================ pre-registration and guards
class PreregError(RuntimeError):
    pass


class HoldoutGuardError(RuntimeError):
    pass


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def get_protocol():
    from .rulebook import protocol
    return protocol()


def protocol_sha256(protocol=None) -> str:
    return hashlib.sha256(canon(get_protocol() if protocol is None else protocol)).hexdigest()


V3_CHANGELOG = ("v3 (2026-10-31): (1) cost double count removed - snipe_ledger.tier_costs is the TOTAL cost, v2 added a 0.24% statutory charge on top; "
                "(2) new dial min_stop_pct {0, 1.5, 2.5}% because the random-entry check showed mean cost R dominated by stops under ~2% of price; "
                "(3) behaviour-test gaps are reported as EXCESS over a random-walk null re-simulated per stock-chart (pass rule: excess CI > 0); "
                "(4) pocket_on now uses the OFFICIAL Nifty 50 / Nifty Midcap 150 index history (design/data/feeds/index_history.jsonl, 2023-11-01 onward; rows dated after the discovery end are skipped from their text and never parsed); the equal-weight panel proxy (briefly relabelled pocket_on_proxy earlier in v3) survives only as a tested FALLBACK for dates where an official indicator lacks warm-up (SMA50 ~45 sessions, EMA50 ~50, SMA200 ~180 after 2023-11-01); (5) the null runs 40 re-simulations per stock-chart (not 200, CPU/RAM) and is appendable by batch. DISCLOSURE: before v3 the following discovery-window numbers existed (all under v2): a 50-version x "
                "100-stock smoke run, the 20,000 random-entry engine check (+ cheat), and the raw behaviour tests; no full funnel (Phase B) outcome existed.")


V4_CHANGELOG = (V3_CHANGELOG + " || v4 (2026-11-01), after the Opus review PA_DIALS_PHASE_A_REVIEW_2026-11.md: B1 Phase B funnel driver added (re-checks sha256(versions.jsonl) against the "
                "prereg at run time, strict regime load); B2 ETFs / index funds removed from the universe and the twin pool (NSE ETF list + name rule + 120-session median range < 0.4% "
                "as of t); M1 twins use the SETUP chart ATR (weekly for weekly setups); M2 twin fill window 1 (IndexError at the censor boundary); M3 look-ahead property test "
                "strengthened with a mutation probe; M4 the BO100 ADR twin stop is now spec 6.9 item 2 (new stop_ref value wick_cap: confirmation low - 0.1 ATR, at most 1.5 ATR below "
                "entry) so versions.jsonl was regenerated; M5 ma_reclaim_after_failed_bo_at needs the close back above the MA AND the failed pivot; minors: m1/m11/m12 disclosed, m2 "
                "stops on locked bars roll to the next unlocked bar, m3 MIN_CLOSE on the raw close, m4 results-feed rows after the discovery end are never parsed or counted, m5 the "
                "behaviour null is a sign-flip null (same |return| path), controls get their own death rule, 'away' is scored from t+1, m6 prior_move respects low-before-high, m7 the "
                "EMA trail is live only after the partial and the missing BO100 arms are listed as unmapped, m8 citation fixed, m9 named versions always get a real twin run, m10 abort "
                "on a failed regime load. No Phase B outcome exists; the only discovery numbers seen so far are the disclosed smoke run, the 20k random-entry engine check and the raw "
                "behaviour tests.")


V5_CHANGELOG = (V4_CHANGELOG + " || v5 (2026-11-01), after re-verifying the v4 re-freeze 83ce98d line by line against the review: (a) twin_test compared the real total over ALL trades with twin totals "
                "over only the trades that had a twin pool - both now cover the same trades; (b) the BO100 ADR twin had lost its day-4 partial in the re-freeze, which broke the spec 6.9 / G22 "
                "head-to-head (everything identical except the stop): restored; (c) EGE plan section M rules added as dial values: stop_floor {0, 1.25, 1.5, 1.8} ADR (structural stops are "
                "never tighter), trail values ema21 and swing_low (confirmed swing low as of the previous bar; no prior-bar-low ratchet, no day-2 choke), time_exit 15 (10-20 session holds); "
                "versions.jsonl regenerated. DISCLOSURE: Phase B was run once to completion under v4 (prereg e4492a2a, 43,226 versions, 63 min) and its funnel counts were seen before this "
                "re-registration; those results are archived (phaseb_v4a_e4492a2a) and are superseded, not discarded: the v5 run is a re-run of the same funnel on the corrected / extended "
                "dial space, NOT an outcome-blind first look.")


def write_prereg(path=PREREG_PATH, why="", supersede=False, changelog="") -> str:
    """Write the frozen protocol. Computes no outcome and loads no data. Refuses to overwrite a different registration unless supersede=True, in which
    case the old file is kept next to it as prereg_<schema version>_<sha8>.json and the new record carries `changelog` and the old hash."""
    path = Path(path)
    proto = get_protocol()
    rec = dict(schema="satmaps-pa-dials-prereg-5" if supersede else "satmaps-pa-dials-prereg-2", protocol=proto, protocol_sha256=protocol_sha256(proto),
               registered_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               why=why or "v2: supersedes the unregistered v1 draft (original brief); the owner's 5-prompt addendum adds ten setups, ATR units, the engine rules, "
                          "behaviour tests, twin stage, eras, sealed final window and the BO100_CONFIRM named version. No outcome existed when v1 was replaced.",
               note="Written before any Phase B outcome was computed. The runner re-verifies protocol_sha256 and protocol == the rulebook PROTOCOL in the code.")
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("protocol_sha256") == rec["protocol_sha256"]:
            return old["protocol_sha256"]
        if not supersede:
            raise PreregError("a different prereg already exists; refusing to overwrite a registration")
        keep = path.with_name(f"prereg_{old.get('schema', 'old').split('-')[-1]}_{old['protocol_sha256'][:8]}.json")
        keep.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        rec.update(supersedes_sha256=old["protocol_sha256"], changelog=changelog or V5_CHANGELOG)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return rec["protocol_sha256"]


def load_prereg(path=PREREG_PATH, expected_sha=None) -> dict:
    path = Path(path)
    if not path.exists():
        raise PreregError(f"{path} is missing: outcomes may not be computed before the pre-registration is written")
    rec = json.loads(path.read_text(encoding="utf-8"))
    h = protocol_sha256(rec.get("protocol"))
    if h != rec.get("protocol_sha256"):
        raise PreregError("prereg protocol_sha256 does not match its own protocol")
    if h != protocol_sha256():
        raise PreregError("the protocol in the code differs from the registered one (a constant drifted after registration)")
    if expected_sha is not None and expected_sha != h:
        raise PreregError("supplied prereg sha256 does not match the registration")
    return rec


def require_prereg(path=PREREG_PATH, expected_sha=None):
    return load_prereg(path, expected_sha=expected_sha)["protocol_sha256"]


def sealed_manifest_ok(manifest_path=MANIFEST_PATH, bhav_dir=None):
    """True iff every sealed-window file listed in the manifest still has its recorded sha256 (checked before any unlock)."""
    manifest_path = Path(manifest_path)
    if not manifest_path.exists():
        return False
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    for f in m["files"]:
        p = Path(f["path"])
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
            return False
    return True


def guard_range(upto, open_holdout=False, prereg_sha=None, prereg_path=PREREG_PATH, marker_path=MARKER_PATH, manifest_path=MANIFEST_PATH,
                unlock_log=UNLOCK_LOG, check_manifest=True, env=None):
    """Block every read of the sealed window (any date after DISC_END) unless ALL hold: open_holdout, the env var names the unlock step, a
    matching prereg sha256, an intact sealed manifest, the window not opened before. A successful check is logged."""
    if upto <= DISC_END:
        return
    env = os.environ if env is None else env
    if not open_holdout:
        raise HoldoutGuardError(f"data through {upto} requested; the sealed window starts {HOLD_START} and needs the logged unlock")
    if env.get(UNLOCK_ENV) != UNLOCK_VALUE:
        raise HoldoutGuardError(f"environment variable {UNLOCK_ENV} is not set to the named unlock step")
    if prereg_sha is None:
        raise HoldoutGuardError("the unlock also requires the prereg sha256")
    try:
        load_prereg(prereg_path, expected_sha=prereg_sha)
    except PreregError as exc:
        raise HoldoutGuardError(f"unlock refused: {exc}") from exc
    if check_manifest and not sealed_manifest_ok(manifest_path):
        raise HoldoutGuardError("sealed manifest missing or a sealed file changed")
    if Path(marker_path).exists():
        raise HoldoutGuardError("the sealed window was already opened once (holdout_opened.json exists)")
    if upto > HOLD_END:
        raise HoldoutGuardError(f"requested {upto} is beyond the sealed window end {HOLD_END}")
    Path(unlock_log).parent.mkdir(parents=True, exist_ok=True)
    with open(unlock_log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), upto=upto, prereg_sha256=prereg_sha)) + "\n")


def mark_holdout_opened(sha, marker_path=MARKER_PATH):
    Path(marker_path).write_text(json.dumps(dict(opened_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), prereg_sha256=sha)), encoding="utf-8")


def write_sealed_manifest(path=MANIFEST_PATH):
    """Hash (sha256) every bhavcopy file whose session lies in the sealed window. Reads bytes only to hash them; no value is parsed."""
    import bhav_store as BS
    ss = BS.sessions(upto=HOLD_END, since=HOLD_START)
    files = [dict(date=d, path=str(p), bytes=Path(p).stat().st_size, sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest()) for d, p in ss]
    rec = dict(window=[HOLD_START, HOLD_END], sessions=len(files), created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), files=files,
               manifest_sha256=hashlib.sha256(canon([(f["date"], f["sha256"]) for f in files])).hexdigest())
    Path(path).write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return dict(sessions=len(files), manifest_sha256=rec["manifest_sha256"])


# ================================================================================ data
def back_adjust(O, H, L, C, PREV):
    """Scale every bar BEFORE a corporate-action day by PREV[t]/C[t-1] (only where that ratio departs from 1 by more than ADJ_THRESH)."""
    T, N = C.shape
    f = np.ones((T, N), dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = PREV[1:].astype(np.float64) / C[:-1].astype(np.float64)
    ca = np.isfinite(ratio) & (np.abs(ratio - 1.0) > ADJ_THRESH)
    f[1:] = np.where(ca, ratio, 1.0)
    rev = np.cumprod(f[::-1], axis=0)[::-1]
    adj = np.ones_like(f)
    adj[:-1] = rev[1:]
    return tuple((X.astype(np.float64) * adj).astype(np.float32) for X in (O, H, L, C)) + (int(ca.sum()),)


def load_daily(upto, since=LOAD_FROM, open_holdout=False, prereg_sha=None, cache=True, progress=False, guard=True):
    """Raw EQ daily arrays (T,N) float32 for sessions in [since, upto]. Guarded: upto > DISC_END needs the logged unlock (guard=False only when the caller has
    ALREADY passed guard_range itself, as the Phase C driver does). A load that reaches into the sealed window is never cached on disk."""
    if guard:
        guard_range(upto, open_holdout, prereg_sha)
    elif upto > DISC_END and not open_holdout:
        raise HoldoutGuardError("guard=False is only allowed together with an explicit open_holdout after guard_range")
    if upto > DISC_END:
        cache = False
    cpath = CACHE_DIR / f"daily_{since}_{upto}.npz"
    if cache and cpath.exists():
        z = np.load(cpath, allow_pickle=False)
        return dict(dates=[str(x) for x in z["dates"]], syms=np.array([str(x) for x in z["syms"]], dtype=object),
                    **{k: z[k] for k in ("O", "H", "L", "C", "PREV", "TURN")})
    import bhav_store as BS
    ss = BS.sessions(upto=upto, since=since)
    dates = [d for d, _ in ss]
    per = []
    t0 = time.time()
    for i, (d, p) in enumerate(ss):
        best = {}
        for r in BS.rows(p):
            if r["ser"] != "EQ" or r["c"] is None or r["h"] is None or r["l"] is None or r["o"] is None:
                continue
            best[r["sym"]] = (r["o"], r["h"], r["l"], r["c"], r["prev"] if r["prev"] is not None else np.nan, r["turn"] if r["turn"] is not None else np.nan)
        syms = list(best)
        per.append((syms, np.array([best[s] for s in syms], dtype=np.float32).reshape(-1, 6)))
        if progress and (i + 1) % 100 == 0:
            print(f"  bhav {i + 1}/{len(ss)} {time.time() - t0:.0f}s", flush=True)
    symset = sorted({s for syms, _ in per for s in syms})
    sx = {s: j for j, s in enumerate(symset)}
    T, N = len(dates), len(symset)
    D = {k: np.full((T, N), np.nan, dtype=np.float32) for k in ("O", "H", "L", "C", "PREV", "TURN")}
    for t, (syms, a) in enumerate(per):
        j = np.fromiter((sx[s] for s in syms), dtype=np.int64, count=len(syms))
        for q, k in enumerate(("O", "H", "L", "C", "PREV", "TURN")):
            D[k][t, j] = a[:, q]
    if cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(cpath, dates=np.array(dates), syms=np.array(symset), **D)
    return dict(dates=dates, syms=np.array(symset, dtype=object), **D)


def roll(X, n, fn, minp):
    import pandas as pd
    return getattr(pd.DataFrame(X).rolling(n, min_periods=minp), fn)().to_numpy(dtype=np.float32)


def wilder_atr_prior(H, L, C, n=ATR_N):
    """Wilder ATR(n) using ONLY PRIOR bars: value at row t is the Wilder average through row t-1 (NaN until n true ranges exist).
    Seed = simple mean of the first n true ranges; a missing bar leaves the average unchanged."""
    T, N = C.shape
    H, L, C = H.astype(np.float64), L.astype(np.float64), C.astype(np.float64)
    tr = np.full((T, N), np.nan)
    tr[0] = H[0] - L[0]
    with np.errstate(invalid="ignore"):
        tr[1:] = np.maximum(H[1:] - L[1:], np.maximum(np.abs(H[1:] - C[:-1]), np.abs(L[1:] - C[:-1])))
    out = np.full((T, N), np.nan)
    cnt, acc, prev = np.zeros(N), np.zeros(N), np.full(N, np.nan)
    for t in range(T):
        if t:
            out[t] = prev
        x = tr[t]
        fin = np.isfinite(x)
        seeded = cnt >= n
        prev = np.where(fin & seeded, (prev * (n - 1) + x) / n, prev)
        grow = fin & ~seeded
        acc = np.where(grow, acc + x, acc)
        cnt = np.where(grow, cnt + 1, cnt)
        prev = np.where(grow & (cnt >= n), acc / n, prev)
    return out.astype(np.float32)


def load_results_flags(dates, syms, cap=DISC_END):
    """(T,N) int8: 1 = results filed on that session or the session before (reaction day), 2 = unknown (symbol absent from the feed, or a
    calendar month whose filing count is < 40% of the median of the same calendar month in other years), 0 = clean."""
    T, N = len(dates), len(syms)
    flag = np.zeros((T, N), dtype=np.int8)
    if not FEED.exists():
        return np.full((T, N), 2, dtype=np.int8)
    sx = {s: j for j, s in enumerate(syms)}
    dix = np.array(dates)
    per_month, seen_syms, rows = {}, set(), []
    import re
    fpat = re.compile(r'"filing_day"\s*:\s*"(\d{4}-\d{2}-\d{2})')
    for line in open(FEED, encoding="utf-8"):
        fm = fpat.search(line)
        if fm and fm.group(1) > cap:              # beyond the allowed window (DISC_END unless the sealed window is unlocked): skipped from the raw text, never parsed or counted
            continue
        r = json.loads(line)
        d, s = r.get("filing_day"), r.get("symbol")
        if not d or not s:
            continue
        per_month[d[:7]] = per_month.get(d[:7], 0) + 1
        seen_syms.add(s)
        rows.append((s, d))
    med = {}
    for m in {k[5:] for k in per_month}:
        vals = [v for k, v in per_month.items() if k[5:] == m]
        med[m] = float(np.median(vals))
    bad_month = {k for k, v in per_month.items() if len(med) and v < 0.4 * med[k[5:]]}
    for s, d in rows:
        j = sx.get(s)
        if j is None:
            continue
        t = int(np.searchsorted(dix, d, side="left"))
        for q in (t, t + 1):
            if q < T:
                flag[q, j] = 1
    months = np.array([d[:7] for d in dates])
    unk_rows = np.isin(months, list(bad_month))
    unk_cols = np.array([s not in seen_syms for s in syms])
    unk = unk_rows[:, None] | unk_cols[None, :]
    flag = np.where((flag == 0) & unk, 2, flag).astype(np.int8)
    return flag


ETF_RANGE_WIN, ETF_RANGE_MIN, ETF_MIN_RANGE = 120, 60, 0.004      # median daily (H-L)/C below 0.4% (as of t, 120 sessions) = fund-like, same threshold as web/tools/regime.py
ETF_NAME_RE = r"(BEES|ETF|IETF)$|^(LIQUID|CASH)|GILT"            # name rule on top of the NSE ETF list (BEES = Nippon ETFs; LIQUID*/GILT*/CASH* funds)


def etf_flags(syms, etf_set=None):
    """Bool per symbol: in NSE_ETF_list.csv (regime.etf_symbols) OR matching the ETF / liquid-fund name rule (*BEES, *ETF*, LIQUID*). Excluded from the universe and the twin pool."""
    import re
    if etf_set is None:
        try:
            import regime as RGM
            etf_set = RGM.etf_symbols() or set()
        except Exception:  # noqa: BLE001 - the name rule still applies
            etf_set = set()
    pat = re.compile(ETF_NAME_RE)
    def _is_etf(s):
        su = str(s).upper()
        if su in etf_set:
            return True
        if su == "JETFREIGHT":
            return False
        if "BEES" in su or "LIQUID" in su or "IETF" in su:
            return True
        if "ETF" in su:
            return True
        return bool(pat.search(su))
    return np.array([_is_etf(s) for s in syms], dtype=bool)


INDEX_FEED = ROOT / "design" / "data" / "feeds" / "index_history.jsonl"
POCKET_INDICES = ("NIFTY 50", "NIFTY MIDCAP 150")
POCKET_KINDS = ("sma50", "ema21", "ema21_ema50r", "sma200r")


def pocket_kinds_valid(lvl):
    """The four pocket_on tests on one level series, as of t: {kind: (flag, valid)}; `valid` = every indicator the test needs is computable."""
    import pandas as pd
    lvl = np.asarray(lvl, dtype=np.float64)
    s = pd.Series(lvl)
    sma50 = s.rolling(50, min_periods=45).mean().to_numpy()
    ema21 = s.ewm(span=21, adjust=False, min_periods=21).mean().to_numpy()
    ema50 = s.ewm(span=50, adjust=False, min_periods=50).mean().to_numpy()
    sma200 = s.rolling(200, min_periods=180).mean().to_numpy()
    sh = lambda x, n: np.r_[np.full(n, np.nan), x[:-n]]
    fin = np.isfinite
    with np.errstate(invalid="ignore"):
        return dict(sma50=(lvl > sma50, fin(lvl) & fin(sma50)), ema21=(lvl > ema21, fin(lvl) & fin(ema21)),
                    ema21_ema50r=((lvl > ema21) & (ema50 > sh(ema50, 5)), fin(lvl) & fin(ema21) & fin(ema50) & fin(sh(ema50, 5))),
                    sma200r=((lvl > sma200) & (sma200 > sh(sma200, 20)), fin(lvl) & fin(sma200) & fin(sh(sma200, 20))))


def read_index_closes(dates, feed=None, indices=POCKET_INDICES, cap=DISC_END):
    """{index name: close array over `dates`} from the official index history (design/data/feeds/index_history.jsonl). SEALED-WINDOW SAFE: a raw
    line whose date is after DISC_END is skipped from its text alone - it is never parsed, so no sealed value is ever read - and asking for dates after
    DISC_END raises HoldoutGuardError. Returns None when the file is absent."""
    import re
    feed = Path(INDEX_FEED if feed is None else feed)
    if not feed.exists():
        return None
    if dates and dates[-1] > cap:
        raise HoldoutGuardError(f"index history requested through {dates[-1]}; the sealed window starts {HOLD_START}")
    pos = {d: i for i, d in enumerate(dates)}
    pat = re.compile(r'"date"\s*:\s*"(\d{4}-\d{2}-\d{2})"')
    out = {n: np.full(len(dates), np.nan) for n in indices}
    with open(feed, encoding="utf-8") as fh:
        for line in fh:
            m = pat.search(line)
            if not m or m.group(1) > cap or m.group(1) not in pos:
                continue
            r = json.loads(line)
            if r.get("index") in out and r.get("close") is not None:
                out[r["index"]][pos[m.group(1)]] = float(r["close"])
    return out


def official_pocket_series(dates, feed=None, cap=DISC_END):
    """OFFICIAL pocket_on: Nifty 50 AND Nifty Midcap 150 close > SMA50 (default) / > EMA21 / > EMA21 with EMA50 rising / > rising SMA200, as of t, from the
    index history feed. Returns {kind: (flag, valid)} over `dates`, or None when the feed is absent. `valid` is False where an indicator is not yet
    computable (the feed starts 2023-11-01, so SMA50 needs ~45 sessions and SMA200 ~180); derive_daily fills exactly those dates from the equal-weight
    PROXY (fallback) and records how many dates came from each source."""
    closes = read_index_closes(dates, feed, cap=cap)
    if closes is None:
        return None
    pk = {n: pocket_kinds_valid(c) for n, c in closes.items()}
    a, b = (pk[n] for n in POCKET_INDICES)
    return {k: (a[k][0] & b[k][0], a[k][1] & b[k][1]) for k in POCKET_KINDS}


def derive_daily(D, results=True, sealed_ok=False):
    """Back-adjust and derive liquidity / breadth / pocket proxies on the FULL daily panel (before any stock sampling)."""
    cap = HOLD_END if sealed_ok else DISC_END
    if D["dates"] and D["dates"][-1] > cap:
        raise HoldoutGuardError(f"derive_daily got data through {D['dates'][-1]} but only {cap} is allowed here")
    O, H, L, C, nadj = back_adjust(D["O"], D["H"], D["L"], D["C"], D["PREV"])
    turn = D["TURN"]
    tmed = roll(turn, 20, "median", 15)
    etf = etf_flags(D["syms"])
    with np.errstate(invalid="ignore", divide="ignore"):
        rng_pct = (H.astype(np.float64) - L.astype(np.float64)) / C.astype(np.float64)
    med_rng = roll(rng_pct.astype(np.float32), ETF_RANGE_WIN, "median", ETF_RANGE_MIN)          # as-of t, no look-ahead
    not_fund = ~etf[None, :] & ~(med_rng < ETF_MIN_RANGE)
    liquid = (tmed >= TURN_MIN_LAKH) & (D["C"] >= MIN_CLOSE) & not_fund                         # MIN_CLOSE on the RAW close (m3), ETFs / index funds out (B2)
    sma50 = roll(C, 50, "mean", 45)
    with np.errstate(invalid="ignore"):
        ok = liquid & np.isfinite(sma50) & np.isfinite(C)
        above = ok & (C > sma50)
        locked = (H == L)
    breadth = np.where(ok.sum(1) > 0, 100.0 * above.sum(1) / np.maximum(ok.sum(1), 1), np.nan).astype(np.float64)
    # pocket_on (QUANT_EDGE_UPGRADE_SPEC 6.9 item 4): Nifty50 AND NiftyMidcap150 above their SMA50 (default) / EMA21 / EMA21 with EMA50 rising / rising SMA200.
    # The official index history is used where its indicators are computable; an equal-weight index of the large tier (>= Rs 50 Cr) for Nifty50 and of the
    # mid tier (Rs 10-50 Cr) for NiftyMidcap150, built from the panel, is the FALLBACK for dates before the official indicators have their warm-up.
    ret = np.full(C.shape, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        ret[1:] = np.clip(C[1:].astype(np.float64) / C[:-1].astype(np.float64) - 1.0, -0.2, 0.2)
    mid = liquid & (tmed / 100.0 < LARGE_CR) & (tmed / 100.0 >= MID_CR)

    import pandas as pd
    import warnings

    def ewi_level(mask):
        with np.errstate(invalid="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = np.nanmean(np.where(mask, ret, np.nan), axis=1)
        return np.cumprod(1.0 + np.where(np.isfinite(r), r, 0.0))

    big = liquid & (tmed / 100.0 >= LARGE_CR)
    pk_l, pk_m = pocket_kinds_valid(ewi_level(big)), pocket_kinds_valid(ewi_level(mid))
    proxy = {k: np.asarray(pk_l[k][0] & pk_m[k][0], dtype=bool) for k in POCKET_KINDS}              # FALLBACK only
    official = official_pocket_series(D["dates"], cap=cap)
    pocket, source = {}, {}
    for k in POCKET_KINDS:
        if official is None:
            pocket[k], source[k] = proxy[k], dict(official=0, proxy=len(D["dates"]))
        else:
            flag, valid = official[k]
            pocket[k] = np.where(valid, flag, proxy[k]).astype(bool)
            source[k] = dict(official=int(valid.sum()), proxy=int((~valid).sum()))
    # recent_bo_failure_rate (C3): share of universe 20-day-high breakouts that closed back below their pivot within 3 sessions, over the breakouts of the
    # last W sessions that are already resolved (breakout session <= t-3). As of the session; lab default window 10, dial {5, 10, 20}.
    Cf = C.astype(np.float64)
    hh20 = pd.DataFrame(H.astype(np.float64)).rolling(20, min_periods=20).max().to_numpy()
    piv = np.vstack([np.full((1, C.shape[1]), np.nan), hh20[:-1]])
    with np.errstate(invalid="ignore"):
        brk = liquid & (Cf > piv)
        fail = np.zeros_like(brk)
        for j in (1, 2, 3):
            fail[:-j] |= brk[:-j] & (Cf[j:] < piv[:-j])
    nb, nf = brk.sum(1).astype(float), (brk & fail).sum(1).astype(float)
    bofail = {}
    for w in (5, 10, 20):
        cb, cf = pd.Series(nb).rolling(w, min_periods=1).sum().to_numpy(), pd.Series(nf).rolling(w, min_periods=1).sum().to_numpy()
        cb, cf = np.r_[np.full(3, np.nan), cb[:-3]], np.r_[np.full(3, np.nan), cf[:-3]]          # only breakouts old enough to be resolved
        with np.errstate(invalid="ignore", divide="ignore"):
            bofail[w] = np.where(cb > 0, cf / cb, np.nan)
    out = dict(dates=D["dates"], syms=D["syms"], O=O, H=H, L=L, C=C, turn_med=tmed, liquid=liquid, locked=locked, breadth=breadth,
               pocket=pocket, pocket_source=source, bofail=bofail, turn=turn, nadj=nadj)
    out["results"] = load_results_flags(D["dates"], D["syms"], cap=cap) if results else np.zeros(C.shape, dtype=np.int8)
    return out


def load_regime_states(dates, upto, strict=False):
    """SatMaps regime state and market ER15 chop state per daily date (UNKNOWN / MIXED where the engine cannot judge)."""
    try:
        import regime as RGM
        frames = RGM.load_frames(upto=upto, sessions=800, refresh=False)
        p = RGM.panel(frames, upto=upto, etf=RGM.etf_symbols(), max_rows=None)
        rows = {r["date"]: r["state"] for r in RGM.series_from_panel(p)}
        core = RGM._core(p)
        idx = np.where(np.isnan(core["idx"]), 0.0, core["idx"])
        lvl = np.cumprod(1.0 + idx)
        chop = {p.dates[t]: (RGM.chop_state(RGM.market_er15(core["idx"], lvl, t)) or "MIXED") for t in range(len(p.dates))}
        return (np.array([rows.get(d, "UNKNOWN") for d in dates], dtype=object), np.array([chop.get(d, "MIXED") for d in dates], dtype=object))
    except Exception as exc:  # noqa: BLE001 - reported, never silently defaulted
        if strict:
            raise RuntimeError(f"regime states unavailable ({type(exc).__name__}: {exc}); refusing to run chop / regime filtered versions on UNKNOWN") from exc
        print(f"  regime states unavailable ({type(exc).__name__}: {exc}); regime/chop filters will treat every day as unknown", flush=True)
        return np.array(["UNKNOWN"] * len(dates), dtype=object), np.array(["CHOP"] * len(dates), dtype=object)


def universe_ab(symbols, seed=None):
    from .consts import AB_SEED
    seed = AB_SEED if seed is None else seed
    return np.array([hashlib.sha256(f"{seed}|{s}".encode()).digest()[0] % 2 == 0 for s in symbols], dtype=bool)


# ================================================================================ charts
class Bars:
    """One chart (timeframe). A timeframe is just another bar series: nothing below looks at the clock."""

    def __init__(self, tf, dates, O, H, L, C, liquid, turn_med, locked, breadth, regime, chop, results, pocket, syms, day_end, nvalid=None, turn=None, bofail=None):
        self.tf, self.dates, self.syms = tf, list(dates), np.asarray(syms, dtype=object)
        f32 = lambda x: np.ascontiguousarray(x, dtype=np.float32)
        self.O, self.H, self.L, self.C = f32(O), f32(H), f32(L), f32(C)
        self.T, self.N = self.C.shape
        self.liquid = np.ascontiguousarray(liquid, dtype=bool)
        self.turn_med = f32(turn_med)
        self.locked = np.ascontiguousarray(locked, dtype=bool)
        self.breadth = np.asarray(breadth, dtype=np.float64)
        self.regime, self.chop = np.asarray(regime, dtype=object), np.asarray(chop, dtype=object)
        self.results = np.ascontiguousarray(results, dtype=np.int8)
        self.pocket = {k: np.asarray(x, dtype=bool) for k, x in pocket.items()} if isinstance(pocket, dict) else {k: np.asarray(pocket, dtype=bool) for k in ("sma50", "ema21", "ema21_ema50r", "sma200r")}
        self.bofail = bofail if bofail is not None else {w: np.full(self.T, np.nan) for w in (5, 10, 20)}
        self.day_end = np.asarray(day_end, dtype=np.int64)
        self.nvalid = self.T if nvalid is None else int(nvalid)
        cr = self.turn_med / 100.0
        self.tier = np.where(cr >= LARGE_CR, 0, np.where(cr >= MID_CR, 1, 2)).astype(np.int8)
        self.atr = wilder_atr_prior(self.H, self.L, self.C)
        import pandas as pd
        for span in (10, 20, 21, 50):
            setattr(self, f"ema{span}", pd.DataFrame(self.C).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy(dtype=np.float32))
        # volume z-score of the bar's turnover vs the prior 60 daily (12 weekly) bars of the same stock
        if turn is None:
            self.volz = np.full((self.T, self.N), np.nan, dtype=np.float32)
        else:
            tn = pd.DataFrame(np.asarray(turn, dtype=np.float64))
            wn = 60 if tf == "D" else 12
            mu, sd = tn.rolling(wn, min_periods=wn).mean().to_numpy(), tn.rolling(wn, min_periods=wn).std().to_numpy()
            mu, sd = (np.vstack([np.full((1, self.N), np.nan), x[:-1]]) for x in (mu, sd))
            with np.errstate(invalid="ignore", divide="ignore"):
                self.volz = ((np.asarray(turn, dtype=np.float64) - mu) / sd).astype(np.float32)

    def window_idx(self, lo_date, hi_date):
        lo = next((i for i, d in enumerate(self.dates) if d >= lo_date), self.T)
        hi = max((i for i, d in enumerate(self.dates) if d <= hi_date), default=-1)
        return lo, hi


def build_charts(Dd, cols, regime_d, chop_d, nvalid_date, tfs=("D", "W")):
    """dict tf -> Bars for stock columns `cols`, plus the maps between charts. nvalid_date: last date usable (DISC_END in discovery)."""
    import pandas as pd
    sub = lambda X: X[:, cols]
    O, H, L, C = (sub(Dd[k]) for k in ("O", "H", "L", "C"))
    dates = Dd["dates"]
    tmed, liquid, locked, results = sub(Dd["turn_med"]), sub(Dd["liquid"]), sub(Dd["locked"]), sub(Dd["results"])
    syms = Dd["syms"][cols]
    T = len(dates)
    charts = {}
    nv_d = sum(1 for d in dates if d <= nvalid_date)
    turn_d = sub(Dd["turn"]) if "turn" in Dd else None
    charts["D"] = Bars("D", dates, O, H, L, C, liquid, tmed, locked, Dd["breadth"], regime_d, chop_d, results, Dd["pocket"], syms, np.arange(T), nv_d,
                       turn=turn_d, bofail=Dd.get("bofail"))
    maps = {}
    if "W" in tfs:
        iso = pd.to_datetime(pd.Series(dates)).dt.isocalendar()
        wid = (iso["year"].astype(int) * 100 + iso["week"].astype(int)).to_numpy()
        grp = np.concatenate([[0], np.cumsum(wid[1:] != wid[:-1])])
        g = lambda X: pd.DataFrame(X).groupby(grp)
        Ow, Hw, Lw, Cw = g(O).first().to_numpy(), g(H).max().to_numpy(), g(L).min().to_numpy(), g(C).last().to_numpy()
        ser = pd.Series(np.arange(T)).groupby(grp)
        last_i, first_i = ser.last().to_numpy(), ser.first().to_numpy()
        lk = locked[first_i] | (Hw == Lw)
        res_w = pd.DataFrame(results).groupby(grp).max().to_numpy()
        wdates = [dates[i] for i in last_i]
        nv_w = sum(1 for d in wdates if d <= nvalid_date)
        turn_w = pd.DataFrame(turn_d).groupby(grp).sum().to_numpy() if turn_d is not None else None
        pk_w = {k: x[last_i] for k, x in Dd["pocket"].items()} if isinstance(Dd["pocket"], dict) else Dd["pocket"][last_i]
        bf_w = {w: x[last_i] for w, x in Dd["bofail"].items()} if Dd.get("bofail") is not None else None
        charts["W"] = Bars("W", wdates, Ow, Hw, Lw, Cw, liquid[last_i], tmed[last_i], lk, Dd["breadth"][last_i], regime_d[last_i], chop_d[last_i],
                           res_w, pk_w, syms, last_i, nv_w, turn=turn_w, bofail=bf_w)
        maps["w_day_end"] = last_i
        maps["w_complete"] = np.searchsorted(last_i, np.arange(T), side="right") - 1
    return charts, maps
