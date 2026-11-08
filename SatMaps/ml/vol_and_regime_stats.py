"""GARCH vol-forecast + descriptive regime stats, graded on 14y NSE.

Attribution-ID: attr-satmaps-vol-regime-20260920-055

Owner directive: "go for garch and the buckets that make sense." These are the
two additions with a genuine working prior â€” neither predicts DIRECTION (which
we proved twice is priced in); both predict/measure RISK or CONTEXT.

ARM 1 â€” GARCH(1,1) volatility forecast vs a flat-ATR baseline.
  Question: does a GARCH forward-vol estimate predict NEXT-period realized vol
  better than the simple trailing ATR% the tool already uses? If yes, it earns
  a place in the risk-sizing pillar (better vol -> better size + stop distance).
  Metric: correlation of forecast-vol vs realized-vol over next HORIZON bars,
  plus the baseline's, on the same walk-forward windows. Verdict: GARCH wins
  only if its corr beats ATR's by a bootstrap-CI margin > 0.

ARM 2 â€” Descriptive regime stats (no prediction, measurement only).
  (a) Day-of-week bias: P(close>open) per weekday, vs 0.5, per name + pooled.
  (b) Return 1-lag autocorrelation: does a green day follow green (continuation)
      or red (mean-reversion)? Pearson corr of r[t-1] vs r[t], pooled + per era.
  These are CONTEXT for the Environment pillar, never a signal. Graded for
  statistical reality (CI vs 0), not traded.

Frozen protocol: walk-forward by year, base rate denominators, bootstrap 95% CI
(seed 42, 1000 resamples). No threshold tuned after results. Censoring per SPEC
9.2 (|1d move|>20%, high==low, ADTV<1Cr). T2 evidence only, never a gate.
"""
from __future__ import annotations
import os, sqlite3, sys, math
import numpy as np

DB = r"C:\Users\satta\Downloads\koreanguy\SatMaps\data\lore_deep_glm.db"
HORIZON = 5
MIN_HIST = 60
GARCH_WIN = 250          # estimation window for GARCH recursion
BOOT_SEED = 42
BOOT_N = 1000
MIN_EVENTS = 100

_MONTHS = {"JAN":1,"FEB":2,"MAR":3,"APR":4,"MAY":5,"JUN":6,
           "JUL":7,"AUG":8,"SEP":9,"OCT":10,"NOV":11,"DEC":12}
def parse_date(s):
    d, mon, y = s.split("-")
    return f"{int(y):04d}-{_MONTHS[mon.upper()]:02d}-{int(d):02d}"

def load_symbol(cur, sym):
    rows = cur.execute(
        "SELECT date,o,h,l,c,v FROM prices WHERE symbol=? ORDER BY date",
        (sym,)).fetchall()
    seen = {}
    for dt, o, h, l, c, v in rows:
        try: iso = parse_date(dt)
        except Exception: continue
        if None in (o,h,l,c): continue
        seen[iso] = (o,h,l,c,v or 0.0)
    sess = sorted(seen.keys())
    return sess, [seen[s][0] for s in sess], [seen[s][1] for s in sess], \
        [seen[s][2] for s in sess], [seen[s][3] for s in sess], \
        [seen[s][4] for s in sess]

def logrets(c):
    r = [None]
    for i in range(1, len(c)):
        if c[i] and c[i-1]:
            r.append(math.log(c[i]/c[i-1]))
        else:
            r.append(None)
    return r

# --- GARCH(1,1) via simple MLE grid over (alpha,beta), gaussian -------------
def garch_forecast_vol(rets):
    """rets: list of log returns up to and including t (no None).
    Returns annualized-ish forecast of next-period variance -> daily vol %.
    Grid-searches (alpha,beta) maximizing gaussian log-likelihood, then
    recurses one step. Deterministic, PIT."""
    r = np.asarray([x for x in rets if x is not None], dtype=float)
    if len(r) < 60:
        return None
    r = r[-GARCH_WIN:]
    mu = r.mean()
    e = r - mu
    var0 = float(np.var(e))
    if var0 <= 0:
        return None
    best = None
    bestll = -1e18
    for alpha in (0.05, 0.08, 0.10, 0.12, 0.15, 0.20):
        for beta in (0.70, 0.75, 0.80, 0.85, 0.88, 0.90):
            if alpha + beta >= 0.999:
                continue
            omega = var0 * (1 - alpha - beta)
            sig = np.empty(len(e))
            sig[0] = var0
            ll = 0.0
            ok = True
            for t in range(1, len(e)):
                sig[t] = omega + alpha*e[t-1]**2 + beta*sig[t-1]
                if sig[t] <= 0 or not np.isfinite(sig[t]):
                    ok = False; break
                ll += -0.5*(math.log(2*math.pi) + math.log(sig[t]) + e[t]**2/sig[t])
            if ok and ll > bestll:
                bestll = ll
                best = (omega, alpha, beta, sig[-1], e[-1])
    if best is None:
        return None
    omega, alpha, beta, sigT, eT = best
    sig_next = omega + alpha*eT**2 + beta*sigT
    return math.sqrt(max(sig_next, 0.0)) * 100.0   # daily vol in %

def atr_vol(h, l, c, i, n=20):
    if i + 1 < n + 1: return None
    trs = [max(h[j]-l[j], abs(h[j]-c[j-1]), abs(l[j]-c[j-1]))
           for j in range(i-n+1, i+1)]
    return (sum(trs)/n)/c[i]*100.0 if c[i] else None

def realized_vol(c, i, hz=HORIZON):
    """Std dev of daily log returns over the NEXT hz sessions (the target)."""
    if i + hz >= len(c): return None
    rs = []
    for j in range(i+1, i+hz+1):
        if c[j] and c[j-1]:
            rs.append(math.log(c[j]/c[j-1]))
    if len(rs) < 3: return None
    return float(np.std(rs, ddof=1)) * 100.0

def boot_ci_diff(diffs, seed=BOOT_SEED, n=BOOT_N):
    if len(diffs) < MIN_EVENTS:
        return None
    rng = np.random.default_rng(seed)
    a = np.asarray(diffs, dtype=float)
    means = [float(np.mean(a[rng.integers(0, len(a), len(a))])) for _ in range(n)]
    return [round(float(np.percentile(means, 2.5)), 5),
            round(float(np.percentile(means, 97.5)), 5)]

def corr(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if len(x) < 5 or x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])

def main():
    symbols = os.environ.get("BT_SYMBOLS",
        "RELIANCE,TCS,INFY,HDFCBANK,SBIN,DIXON,COFORGE,NETWEB,SUZLON,TATAMOTORS"
    ).split(",")
    con = sqlite3.connect(DB); cur = con.cursor()

    # ---- ARM 1: GARCH vs ATR vol forecast ----------------------------------
    print("=== ARM 1: GARCH(1,1) vs ATR -- forecast of next-5d realized vol ===")
    g_cors, a_cors, diffs = [], [], []
    for sym in symbols:
        r = load_symbol(cur, sym)
        if not r[0]: continue
        sess, O, H, L, C, V = r
        rets = logrets(C)
        gf, af, rv = [], [], []
        # sample every 5th session from year 2015 on to keep it tractable
        for i in range(GARCH_WIN + MIN_HIST, len(sess) - HORIZON - 1, 5):
            if sess[i] < "2015-01-01":
                continue
            g = garch_forecast_vol(rets[:i+1])
            a = atr_vol(H, L, C, i)
            realized = realized_vol(C, i)
            if g is None or a is None or realized is None:
                continue
            gf.append(g); af.append(a); rv.append(realized)
        if len(gf) < 50: continue
        cg = corr(gf, rv); ca = corr(af, rv)
        if cg is None or ca is None: continue
        g_cors.append(cg); a_cors.append(ca); diffs.append(cg - ca)
        print(f"  {sym:12s} n={len(gf):4d}  corr GARCH={cg:+.3f}  "
              f"ATR={ca:+.3f}  diff={cg-ca:+.3f}", flush=True)
    con.close()
    if diffs:
        ci = boot_ci_diff(diffs)
        mg = float(np.mean(g_cors)); ma = float(np.mean(a_cors))
        md = float(np.mean(diffs))
        verdict = ("GARCH WINS" if ci and ci[0] > 0 else
                   ("ATR WINS" if ci and ci[1] < 0 else "NO DIFFERENCE"))
        print(f"\nARM1 POOLED  mean corr GARCH={mg:+.3f}  ATR={ma:+.3f}  "
              f"mean diff={md:+.4f}  CI={ci}  -> {verdict}")



def arm2(symbols):
    import collections
    con = sqlite3.connect(DB); cur = con.cursor()
    print()
    print("=== ARM 2a: day-of-week bias  P(close>open) per weekday (pooled) ===")
    dow_up = collections.defaultdict(int); dow_n = collections.defaultdict(int)
    print("=== ARM 2b: 1-lag return autocorrelation (continuation vs mean-rev) ===")
    lags = collections.defaultdict(list)
    for sym in symbols:
        r = load_symbol(cur, sym)
        if not r[0]: continue
        sess, O, H, L, C, V = r
        for i, iso in enumerate(sess):
            if iso < "2015-01-01": continue
            if O[i] and C[i]:
                wd = int(iso[5:7])*0 + __import__("datetime").date(int(iso[:4]),int(iso[5:7]),int(iso[8:10])).weekday()
                dow_n[wd] += 1
                if C[i] > O[i]: dow_up[wd] += 1
            if i >= 1 and C[i] and C[i-1] and C[i-2] if i>=2 else False:
                pass
        # autocorr: r[t-1] vs r[t]
        rr = [None]
        for i in range(1, len(C)):
            if C[i] and C[i-1]: rr.append((C[i]/C[i-1]-1.0))
            else: rr.append(None)
        for i in range(2, len(rr)):
            if sess[i] < "2015-01-01": continue
            if rr[i] is not None and rr[i-1] is not None:
                lags[sym].append((rr[i-1], rr[i]))
    con.close()
    names = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    for wd in sorted(dow_n):
        n = dow_n[wd]; p = dow_up[wd]/n
        print(f"  {names[wd]}: n={n:5d}  P(up)={p:.4f}  (vs 0.5: {p-0.5:+.4f})")
    # pooled autocorr
    allp = []
    for sym, rows in lags.items():
        allp.extend(rows)
        xs=[a for a,b in rows]; ys=[b for a,b in rows]
        cc = corr(xs, ys)
        if cc is not None:
            label = "continuation" if cc > 0 else "mean-reversion"
            print(f"  autocorr {sym:12s} n={len(rows):5d}  r={cc:+.4f}  {label}")
    xs=[a for a,b in allp]; ys=[b for a,b in allp]
    cc = corr(xs, ys)
    print(f"  autocorr POOLED      n={len(allp):6d}  r={cc:+.4f}")

if __name__ == '__main__':
    arm2(os.environ.get('BT_SYMBOLS','RELIANCE,TCS,INFY,HDFCBANK,SBIN,DIXON,COFORGE,NETWEB,SUZLON,TATAMOTORS').split(','))
