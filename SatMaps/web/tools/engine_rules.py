#!/usr/bin/env python3
"""Entry rules and the STOP10 trade, in ONE place (12 Nov 2026), so the replay (tools/research/asymmetry_engines.py), the frozen
test (tools/research/frozen_oos.py) and the evening paper ledger (web/tools/paper_ledger.py) run the same code. Definitions are in
asymmetry_engines.py's header. FROZEN on 12 Nov 2026: do not edit a rule here without starting a new ledger."""
import numpy as np

def prep(P):
    """per-panel arrays the rules need"""
    with np.errstate(all="ignore"):
        lDQ = np.log(np.where(P.DQ > 0, P.DQ, np.nan)); AVa = P.AV * (P.AC / P.C)
    first = np.array([np.argmax(np.isfinite(P.C[:, j])) if np.isfinite(P.C[:, j]).any() else P.T for j in range(P.N)])
    return {"lDQ": lDQ, "AVa": AVa, "first": first}

def day_signals(P, t, S, B, ctx):
    """S = score_day(P, t), B = score_day(P, t - 1). Uses nothing after the close of session t.
    Returns {set name: [(stock index, initial stop in adjusted price, normal day %), ...]}."""
    N = P.N; AC, AH, AL, AO, V, RET, cir = P.AC, P.AH, P.AL, P.AO, P.V, P.RET, P.cir; lDQ, AVa, first = ctx["lDQ"], ctx["AVa"], ctx["first"]
    out = {k: [] for k in ("IGN", "GATED", "A_CORE", "A_GROUP", "A_FULL", "ENGINE_B", "AVWAP", "AVWAP_TIGHT")}; adr = S["adr"]
    with np.errstate(all="ignore"):
        vx = V[t] / np.nanmedian(V[t - 50:t], axis=0); dz = (lDQ[t] - np.nanmean(lDQ[t - 20:t], axis=0)) / np.nanstd(lDQ[t - 20:t], axis=0)
        zs = np.stack([(lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0) for u in range(t - 9, t + 1)]); acc = ((zs > 1) & (RET[t - 9:t + 1] > 0)).sum(axis=0)
        r5 = AC[t] / AC[t - 5] - 1; mk5 = np.nanmedian(r5[S["liq"]]); th5 = np.full(N, np.nan); thh = np.zeros(N)
        for g in np.unique(P.th[S["liq"]]):
            if g == P.q_id: continue
            m = S["liq"] & (P.th == g)
            if m.sum() >= 4: th5[m] = (np.nanmedian(r5[m]) - mk5) * 100; thh[m] = (RET[t][m] >= 0.05).sum()
        thh_other = thh - (RET[t] >= 0.05)
        fhb = (AC[t - 1] / np.nanmax(AH[t - 120:t], axis=0) - 1) * 100; r20b = (AC[t - 1] / AC[t - 21] - 1) * 100; young = (t - 1 - first) <= 120
        ty = np.where(young, 0, np.where((fhb <= -30) & (B["rs"] < 50), 1, np.where((r20b >= 20) | ((B["rs"] >= 90) & (B["below"] <= 0)), 2, np.where((B["rs"] >= 70) & (B["below"] > 0) & (B["below"] <= 3), 3, np.where((B["rs"] >= 70) & (B["below"] > 3), 4, 5)))))
        mid = (AH[t] + AL[t]) / 2; prior5 = (RET[t - 10:t] >= 0.05).sum(axis=0); ret5b = AC[t - 1] / AC[t - 6] - 1; gshare = (AO[t] / AC[t - 1] - 1) / RET[t]
        ign = S["liq"] & (RET[t] >= 0.05) & (vx >= 2) & (cir[t] >= 0.7)
        gated = ign & (S["state"] != "falling") & (ret5b <= 0.15) & (RET[t] <= 0.10) & (vx <= 8) & ~(dz > 3) & (prior5 < 2)
        a_core = gated & ((ty == 5) | (ty == 3)) & (prior5 == 0) & (RET[t] <= 0.09) & (vx <= 5)
        a_group = a_core & (thh_other >= 2)
        a_full = a_group & (cir[t] >= 0.85) & (cir[t] <= 0.95) & (gshare >= 0.4) & (gshare <= 0.7) & (dz >= 1) & (dz <= 2.5)
        for name, m in (("IGN", ign), ("GATED", gated), ("A_CORE", a_core), ("A_GROUP", a_group), ("A_FULL", a_full)):
            for j in np.where(m)[0]: out[name].append((int(j), float(mid[j]), float(adr[j])))
        eb = S["liq"] & (S["rs"] >= 70) & (S["below"] > 0) & (S["below"] <= 3) & (acc >= 4) & (adr >= 4) & (adr <= 6.5) & (th5 > 0) & (S["state"] != "falling")
        for j in np.where(eb)[0]: out["ENGINE_B"].append((int(j), float(AC[t, j] * (1 - 1.5 * adr[j] / 100)), float(adr[j])))
        hi5 = np.nanmax(AH[t - 5:t], axis=0); trig = S["liq"] & (RET[t] >= 0.04) & (AC[t] > hi5) & (cir[t] >= 0.6) & (vx >= 1.5)
        for j in np.where(trig)[0]:
            w = AH[t - 60:t, j]
            if not np.isfinite(w).any(): continue
            idx = t - 60 + int(np.nanargmax(w)); L = t - idx; hh = AH[idx, j]; lowp = np.nanmin(AL[max(0, idx - 30):idx + 1, j])
            if not (lowp > 0 and hh / lowp - 1 >= 0.30 and 12 <= L <= 45): continue
            if (hh - np.nanmin(AL[idx + 1:t, j])) / hh > 0.25: continue
            vv = V[idx:t, j]; pv = AVa[idx:t, j] * vv
            if not np.isfinite(pv).any(): continue
            avwap = np.nansum(pv) / np.nansum(vv[np.isfinite(pv)]); span5 = (np.nanmax(AH[t - 5:t, j]) / np.nanmin(AL[t - 5:t, j]) - 1) * 100 / adr[j]
            if not np.all(AC[t - 5:t, j] >= avwap) or span5 > 2.0: continue
            cl = float(np.nanmin(AL[t - 5:t, j])); out["AVWAP"].append((int(j), cl, float(adr[j])))
            if span5 <= 1.2: out["AVWAP_TIGHT"].append((int(j), cl, float(adr[j])))
    return out

class Lockout:
    """first qualifying day only: a name cannot re-enter a set within 10 sessions, and a repeat signal restarts the clock"""
    def __init__(self): self.last = {}
    def take(self, name, t, j):
        key = (name, j); ok = not (key in self.last and t - self.last[key] <= 10); self.last[key] = t; return ok

# The three candidates the owner approved for forward paper trading (12 Nov 2026): rule set, entry, exit.
FROZEN = {"A_CORE": {"label": "First push + strong second day", "entry": "STRONG_START"}, "ENGINE_B": {"label": "Quiet buying near the high", "entry": "NEXT_OPEN"}, "AVWAP": {"label": "Tight above average cost", "entry": "NEXT_OPEN"}}
COST_PCT = 0.40      # round trip, the figure in the owner's patch

def entry_for(P, kind, t, j):
    """returns None while the entry session has not happened; ('none',) when the strong start failed; else (e, price, is_close_entry)"""
    if t + 1 > P.T - 1 or not np.isfinite(P.AC[t + 1, j]): return None
    if kind == "NEXT_OPEN": return (t + 1, float(P.AO[t + 1, j]), False)
    if P.AC[t + 1, j] > P.AH[t, j] and P.AL[t + 1, j] >= (P.AH[t, j] + P.AL[t, j]) / 2: return (t + 1, float(P.AC[t + 1, j]), True)
    return ("none",)

def stop10(P, j, e, entry, stop, close_entry):
    """Initial stop, else the close of the 10th session. Returns (return, exit session, reason); reason 'open' while still running."""
    AO, AL, AC = P.AO, P.AL, P.AC; last = e + 9
    for u in range(e + 1 if close_entry else e, min(last, P.T - 1) + 1):
        o, l, c = AO[u, j], AL[u, j], AC[u, j]
        if not np.isfinite(c): continue
        if np.isfinite(o) and o <= stop: return o / entry - 1, u, "gap under stop"
        if l <= stop: return stop / entry - 1, u, "stop"
    if last > P.T - 1:
        u = P.T - 1
        while u > e and not np.isfinite(AC[u, j]): u -= 1
        return AC[u, j] / entry - 1, u, "open"
    return AC[last, j] / entry - 1, last, "10 sessions"

def bench(P, liq, e, x, close_entry):
    """the average liquid stock from the same entry to the same exit"""
    base = P.AC[e] if close_entry else P.AO[e]
    with np.errstate(all="ignore"): r = (P.AC[x] / base - 1)[liq & np.isfinite(base) & np.isfinite(P.AC[x])]
    return float(np.nanmean(r)) if r.size else float("nan")
