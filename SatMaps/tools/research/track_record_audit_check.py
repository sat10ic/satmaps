#!/usr/bin/env python3
"""Independent check of the Track Record audit (16 Nov 2026; build-graph nodes TR_CALL_AUDIT, TR_WEAKNESS_DIAGNOSTICS, TR_REVIEW).

Auditor's own code. It does NOT import web/tools/build_track_record.py: prices are read with plain loops from the raw NSE daily files in
$BHAV (one session per date printed inside the file; a second file carrying the same date is checked byte-for-byte and dropped), the
corporate-action rule is applied here (a day beyond 25% against the file's own previous close: that day's return is dropped and the
chain carried across it), and the lane's fill/exit rule and the studies' uniform rule are re-implemented here from their written
definitions (web/tools/snipe_ledger.resolve_trade docstring and code; the builder's docstring). The only shared library used is the
liquid-list definition (web/tools/panel_fixed + liquid_age), for the "average liquid stock" and "liquid age"; an approximation of
that list from turnover alone is computed here too, so the benchmark does not rest on one implementation.

What it checks (the audit brief, items 1-6): provenance of every saved call (sha256, git first-commit time, GitHub push time when
the caller passes --push-log), the counts, a seeded re-score of 60 calls plus a full-table comparison, the headline weaknesses, the
mark-to-market split, and the leak mapping. Writes design/data/track_record_audit_check.json and prints a summary.

Usage: BHAV=<dir> python tools/research/track_record_audit_check.py [--push-log <tsv of GitHub push events>]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

SAT = Path(__file__).resolve().parents[2]
REPO = SAT.parent
DATA = SAT / "design" / "data"
OUT = DATA / "track_record_audit_check.json"
COST = 0.40
TICK = 0.05
SEED = 20261116
MUHURAT = "2026-11-08"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def jl(p):
    with open(p, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def fin(x):
    return x is not None and isinstance(x, (int, float, np.floating)) and np.isfinite(x)


# ------------------------------------------------------------------ raw price store
def load_store(bhav):
    by_date, dups = {}, []
    for p in sorted(glob.glob(os.path.join(bhav, "sec_bhavdata_full_*.csv"))):
        with open(p, encoding="utf-8", errors="ignore") as fh:
            rd = csv.reader(fh)
            hdr = [h.strip().upper() for h in next(rd)]
            ix = {h: i for i, h in enumerate(hdr)}
            day, date = {}, None
            for r in rd:
                if len(r) < len(hdr):
                    continue
                if date is None:
                    date = r[ix["DATE1"]].strip()
                if r[ix["SERIES"]].strip() not in ("EQ", "BE"):
                    continue
                s = r[ix["SYMBOL"]].strip()
                if s.endswith("-RE") or s.endswith("-RE1"):
                    continue
                try:
                    pv, o, h, lo, c = (float(r[ix[k]]) for k in ("PREV_CLOSE", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE"))
                except ValueError:
                    continue
                if c <= 0 or pv <= 0:
                    continue
                try:
                    to = float(r[ix["TURNOVER_LACS"]])
                except ValueError:
                    to = float("nan")
                day[s] = (pv, o, h, lo, c, to)
        if date is None:
            continue
        iso = dt.datetime.strptime(date, "%d-%b-%Y").date().isoformat()
        name_date = Path(p).stem[-8:]
        name_iso = f"{name_date[4:]}-{name_date[2:4]}-{name_date[:2]}"
        if iso in by_date:
            first = by_date[iso][0]
            dups.append(dict(date_inside=iso, kept=Path(first).name, dropped=Path(p).name, file_name_date=name_iso,
                             byte_identical=sha(first) == sha(p)))
            continue
        if name_iso != iso:
            dups.append(dict(date_inside=iso, kept=Path(p).name, dropped=None, file_name_date=name_iso, byte_identical=None))
        by_date[iso] = (p, day)
    dates = sorted(by_date)
    syms = sorted({s for d in dates for s in by_date[d][1]})
    col = {s: j for j, s in enumerate(syms)}
    T, N = len(dates), len(syms)
    PV, O, H, L, C, TO = (np.full((T, N), np.nan) for _ in range(6))
    for t, d in enumerate(dates):
        for s, v in by_date[d][1].items():
            j = col[s]
            PV[t, j], O[t, j], H[t, j], L[t, j], C[t, j], TO[t, j] = v
    st = dict(dates=dates, pos={d: i for i, d in enumerate(dates)}, syms=syms, col=col, PV=PV, O=O, H=H, L=L, C=C, TO=TO, dups=dups)
    st["CA"] = np.abs(C / PV - 1) > 0.25
    st["last"] = T - 1
    return st


def nd_pct(S, j, t0):
    if t0 < 19:
        return None
    v = []
    for t in range(t0 - 19, t0 + 1):
        h, lo = S["H"][t, j], S["L"][t, j]
        if np.isfinite(h) and np.isfinite(lo) and lo > 0:
            v.append((h / lo - 1) * 100)
    return sum(v) / len(v) if len(v) >= 15 else None


def ret_k(S, j, t0, k):
    """move over k sessions to t0 from the daily returns, corporate-action days carried flat (own chain)"""
    if t0 - k < 0 or not np.isfinite(S["C"][t0, j]) or not np.isfinite(S["C"][t0 - k, j]):
        return None
    g = 1.0
    for t in range(t0 - k + 1, t0 + 1):
        c, pv = S["C"][t, j], S["PV"][t, j]
        if np.isfinite(c) and not S["CA"][t, j]:
            g *= c / pv
    return (g - 1) * 100


# ------------------------------------------------------------------ calls
def load_calls():
    idx = {r["session"]: r for r in jl(DATA / "decisions" / "lanes_index.jsonl")}
    calls = []
    for p in sorted(glob.glob(str(DATA / "lane_ledgers" / "*.jsonl"))):
        for r in jl(p):
            if r.get("type") != "entry":
                continue
            ix = idx.get(r["session"], {})
            calls.append(dict(id=r["entry_id"], src="S1", lane=r["lane"], sym=r["symbol"], session=r["session"], data_date=ix.get("source_session"),
                              rule=r["entry_rule"], e=r.get("trigger"), s=r.get("stop"), exit=r["exit_rule"], hz=r.get("horizon"),
                              tier=r.get("liquidity_tier"), ok=bool(r.get("resolvable", True)), size=r.get("size_mult"), frozen_at=r.get("frozen_at"),
                              source_file=r.get("source_file"), file=os.path.relpath(p, SAT)))
    rows = jl(DATA / "decisions" / "2026-11-08.jsonl")
    for r in rows:
        if r.get("lifecycle_state") != "ARMED":
            continue
        pl = r.get("plan") or {}
        e, s = pl.get("entry"), pl.get("stop")
        ok = isinstance(e, (int, float)) and isinstance(s, (int, float)) and s < e
        calls.append(dict(id=r["row_id"], src="S2", lane=r.get("lane"), sym=r["subject"], session=None, data_date=r.get("observed_session"),
                          rule="BS_EXPIRY", e=e, s=s, exit="STOP_OR_EXPIRY_CLOSE", hz=(r.get("horizon") or {}).get("sessions"), tier=None, ok=ok,
                          expiry=r.get("expiry"), trig=(r.get("trigger") or {}).get("type"), sizing=(r.get("sizing") or {}).get("label"),
                          risk_rs=(r.get("sizing") or {}).get("risk_rs"), stale=r.get("stale"), file="design/data/decisions/2026-11-08.jsonl"))
    return calls, len(rows)


# ------------------------------------------------------------------ the studies' uniform rule (own port of the written rule)
def uniform(S, c, j, i1, end_abs, nd_rs, last=None):
    last = S["last"] if last is None else last
    O, H, L, C = S["O"][:, j], S["H"][:, j], S["L"][:, j], S["C"][:, j]
    e, s = float(c["e"]), float(c["s"])
    u = dict(status=None, fill=None, fill_date=None, exit=None, exit_date=None, result_pct=None, result_r=None, marked=False,
             both=None, nw=None, hold=None, xs=None)
    if i1 is None or i1 > last:
        u["status"] = "WAITING"
        return u
    hi = min(end_abs, last)
    ca = None
    for k in range(i1, hi + 1):
        if S["CA"][k, j]:
            ca = k
            break
    if ca == i1:
        u.update(status="VOID", exit="ca")
        return u
    if ca is not None:
        hi = ca - 1
    fk = None
    if c["rule"] == "E2":
        if not np.isfinite(O[i1]):
            u["status"] = "VOID"
            return u
        fk, fill = i1, float(O[i1])
    elif c["rule"] == "E1":
        if not np.isfinite(H[i1]):
            u["status"] = "VOID"
            return u
        if H[i1] >= e:
            fk, fill = i1, max(e, float(O[i1]))
        else:
            u["status"] = "NOT_FILLED"
            return u
    else:
        for k in range(i1, hi + 1):
            if c.get("trig") == "LIMIT_AT_PIVOT":      # the plan says "limit order at that price": a trade-through limit (lanes' E3 rule)
                if np.isfinite(L[k]) and np.isfinite(O[k]) and H[k] != L[k] and (O[k] < e or L[k] <= e - TICK + 1e-9):
                    fk, fill = k, min(e, float(O[k]))
                    break
            elif np.isfinite(H[k]) and H[k] >= e:
                fk, fill = k, max(e, float(O[k]))
                break
        if fk is None:
            u["status"] = "VOID" if ca is not None else ("NOT_FILLED" if end_abs <= last else "WAITING")
            return u
    u.update(fill=fill, fill_date=S["dates"][fk])
    if fill <= s:
        u.update(status="CLOSED", exit="stop at the open", exit_date=S["dates"][fk], result_pct=-COST)
        return u
    risk = fill - s
    t1 = fill + risk
    x5 = c["exit"] == "X5"
    end = min(end_abs, hi)
    act, half, legs, closed = s, None, [], False
    for k in range(fk, end + 1):
        if half is not None and k > half:
            act = max(act, fill)
            if np.isfinite(L[k - 1]) and L[k - 1] > act:
                act = float(L[k - 1])
        if np.isfinite(L[k]) and L[k] <= act:
            px = act if (k == fk or not np.isfinite(O[k])) else min(act, float(O[k]))
            legs.append((1.0 if half is None else 0.5, px))
            u.update(exit="stop" if half is None else ("trail" if act > fill else "stop after +1R"), exit_date=S["dates"][k])
            closed = True
            break
        if x5 and half is None and np.isfinite(H[k]) and H[k] >= t1:
            half = k
            legs.append((0.5, t1))
        if k == end_abs:
            legs.append((1.0 if half is None else 0.5, float(C[k])))
            u.update(exit="horizon close", exit_date=S["dates"][k])
            closed = True
            break
    if not closed and ca is not None:
        u.update(status="VOID", exit="ca", exit_date=S["dates"][ca])
        return u
    if not closed:
        legs.append((1.0 if half is None else 0.5, float(C[end])))
        u["marked"] = True
        u["exit_date"] = S["dates"][end]
    g = sum(w * (px - fill) / fill for w, px in legs) * 100
    u["result_pct"] = g - COST
    u["result_r"] = u["result_pct"] / 100 * fill / risk
    u["status"] = "CLOSED" if closed else "OPEN"
    if x5:
        for k in range(fk, end + 1):
            a = np.isfinite(L[k]) and L[k] <= s
            b = np.isfinite(H[k]) and H[k] >= t1
            if a or b:
                u["both"] = bool(a and b)
                break
    ft_end = min(fk + 9, last if ca is None else ca - 1)
    if nd_rs and nd_rs > 0:
        for k in range(fk, ft_end + 1):
            if np.isfinite(L[k]) and L[k] <= s:
                u["nw"] = True
                break
            if np.isfinite(H[k]) and H[k] >= fill + nd_rs:
                u["nw"] = False
                break
    if end_abs <= last and ca is None and nd_rs and nd_rs > 0:
        hv = None
        for k in range(fk, end_abs + 1):
            if np.isfinite(L[k]) and L[k] <= s:
                px = s if (k == fk or not np.isfinite(O[k])) else min(s, float(O[k]))
                hv = (px - fill) / fill * 100 - COST
                break
        if hv is None:
            hv = (float(C[end_abs]) - fill) / fill * 100 - COST
        u["hold"] = hv
        u["xs"] = u["result_pct"] if closed else None
    return u


# ------------------------------------------------------------------ the lane's own rule (own port of resolve_trade E1/E2 + X5)
def tier_cost(t):
    if t == "10to50cr":
        return 0.0020, 0.0025
    if t == "lt10cr":
        return 0.0035, 0.0040
    return 0.0010, 0.0015


def lane_rule(c, o, h, l, cl):
    """bars from the call's own session; None while undecided, ('void', why), or dict(exit, day, netR)"""
    e, s = float(c["e"]), float(c["s"])
    cb, cs = tier_cost(c["tier"])
    n = len(cl)

    def one(kind, day, px, ent, rk):
        return dict(exit=kind, day=day, netR=round((px - ent) / rk - (cb * ent + cs * px) / rk, 4))

    if c["rule"] == "E1":
        if n < 1:
            return None
        if not np.isfinite(h[0]):
            return ("void", "no day-1 high")
        if h[0] < e:
            return ("void", "not filled")
        e = max(e, float(o[0]) if np.isfinite(o[0]) else e)
        risk = e - s
        if risk <= 0:
            return ("void", "no risk")
    else:
        if n < 1:
            return None
        if not np.isfinite(o[0]):
            return ("void", "no open")
        orisk = e - s
        if o[0] <= s:
            return one("stop", 1, float(o[0]), float(o[0]), orisk)
        e = float(o[0])
        risk = max(e - s, orisk)
    prev, act, t1d, legs = e, s, None, []
    tgt = e + risk
    mb = min(n, 10)
    for k in range(1, mb + 1):
        hh, ll, cc = h[k - 1], l[k - 1], cl[k - 1]
        f = [x for x in (ll, cc) if np.isfinite(x)]
        lo_x = min(f) if f else None
        f = [x for x in (hh, cc) if np.isfinite(x)]
        hi_x = max(f) if f else None
        if (lo_x is not None and lo_x / prev <= 0.55) or (hi_x is not None and hi_x / prev >= 1.80):
            return ("void", "price break")
        if t1d is not None and k > t1d:
            act = max(act, e)
            if k >= 2 and np.isfinite(l[k - 2]) and l[k - 2] > act:
                act = float(l[k - 2])
        if lo_x is not None and lo_x <= act:
            px = min(act, float(o[k - 1])) if np.isfinite(o[k - 1]) else (act if np.isfinite(ll) else min(act, cc))
            if t1d is None:
                return one("stop", k, px, e, risk)
            legs.append(("trail" if act > e else "stop", k, px))
            break
        if not (np.isfinite(cc) and np.isfinite(ll) and np.isfinite(hh)):
            return ("void", "missing bar")
        if t1d is None and hi_x is not None and hi_x >= tgt:
            t1d = k
            legs.append(("1r", k, tgt))
        if k == mb:
            if t1d is None:
                return one(f"day{k}", k, float(cc), e, risk)
            legs.append((f"day{k}", k, float(cc)))
            break
        if np.isfinite(cc):
            prev = float(cc)
    else:
        return None
    g = sum(0.5 * (px - e) / risk for _, _, px in legs)
    cost = cb * e / risk + sum(cs * px * 0.5 / risk for _, _, px in legs)
    return dict(exit="+".join(x[0] for x in legs), day=max(x[1] for x in legs), netR=round(g - cost, 4))


def stated_state(S, c, j, i1):
    if i1 is None or i1 > S["last"]:
        return dict(state="OPEN")
    win = 10
    bars = S["last"] - i1 + 1
    sl = slice(i1, min(S["last"], i1 + win - 1) + 1)
    r = lane_rule(c, S["O"][sl, j], S["H"][sl, j], S["L"][sl, j], S["C"][sl, j])
    if r is None:
        return dict(state="OPEN")
    if isinstance(r, tuple):
        return dict(state="NOT_FILLED" if r[1] == "not filled" else "VOID", why=r[1])
    if bars < win:
        prem = r["exit"].endswith(f"day{bars}")
        return dict(state="OPEN", premature=prem, final_early=not prem, partial=r)
    return dict(state="CLOSED", netR=r["netR"], exit=r["exit"], day=r["day"])


# ------------------------------------------------------------------ evaluation
def evaluate(S, calls, U):
    out = []
    dates, pos = S["dates"], S["pos"]
    muh = pos.get(MUHURAT, -1)
    r20avg = {}
    for c in calls:
        r = dict(c)
        out.append(r)
        if not c["ok"]:
            r["status"] = "NO_PLAN"
            continue
        j = S["col"].get(c["sym"])
        if j is None:
            r["status"] = "VOID"
            continue
        if c["src"] == "S1":
            dd = c["data_date"] or max(d for d in dates if d < c["session"])
            fs = c["session"]
        else:
            dd = c["data_date"]
            nx = [d for d in dates if d > dd]
            fs = nx[0] if nx else None
        r["dd"], r["fs"] = dd, fs
        t0, i1 = pos.get(dd), pos.get(fs) if fs else None
        r["t0"], r["i1"], r["j"] = t0, i1, j
        if c["src"] == "S1":
            end_abs = i1 + int(c["hz"]) - 1
        else:
            if c["expiry"] > dates[-1]:
                end_abs = 10 ** 9
            else:
                end_abs = max(i for i, d in enumerate(dates) if d <= c["expiry"])
        r["end_abs"] = end_abs
        nd = nd_pct(S, j, t0)
        c0 = S["C"][t0, j]
        nd_rs = nd / 100 * c0 if nd is not None and np.isfinite(c0) else None
        r["nd"], r["nd_rs"] = nd, nd_rs
        r["ret20"] = ret_k(S, j, t0, 20)
        if t0 not in r20avg:
            v = [ret_k(S, jj, t0, 20) for jj in np.flatnonzero(U[t0])]
            v = [x for x in v if x is not None]
            r20avg[t0] = sum(v) / len(v) if v else None
        r["ret20_vs_avg"] = r["ret20"] - r20avg[t0] if r["ret20"] is not None and r20avg[t0] is not None else None
        between = [k for k in range(t0 + 1, i1)] if i1 is not None else []
        r["reached_before"] = bool(c["src"] == "S1" and between and np.isfinite(S["H"][between[-1], j]) and S["H"][between[-1], j] >= c["e"])
        r["window_has_muhurat"] = bool(i1 is not None and i1 <= muh <= min(end_abs, S["last"]))
        u = uniform(S, c, j, i1, end_abs, nd_rs)
        r["u"] = u
        r["status"] = u["status"]
        if u["fill"] is not None:
            r["gap_nd"] = (u["fill"] - c["e"]) / nd_rs if nd_rs else None
        if c["src"] == "S1":
            r["stated"] = stated_state(S, c, j, i1)
    return out


def bench(S, U, t0, i1, k):
    e = i1 + k - 1
    v = []
    for j in np.flatnonzero(U[t0]):
        o, cl = S["O"][i1, j], S["C"][e, j]
        if not (np.isfinite(o) and np.isfinite(cl)):
            continue
        if S["CA"][i1:e + 1, j].any():
            continue
        v.append((cl / o - 1) * 100 - COST)
    return sum(v) / len(v) if v else None


def selection(S, U, rows):
    cache = {}
    for r in rows:
        i1 = r.get("i1")
        if r.get("u") is None or i1 is None or i1 > S["last"]:
            continue
        j, t0 = r["j"], r["t0"]
        k = min(5, S["last"] - i1 + 1)
        o, cl = S["O"][i1, j], S["C"][i1 + k - 1, j]
        if not (np.isfinite(o) and np.isfinite(cl)) or S["CA"][i1:i1 + k, j].any():
            continue
        key = (t0, i1, k)
        if key not in cache:
            cache[key] = bench(S, U, t0, i1, k)
        if cache[key] is None:
            continue
        r["xs_avg"] = (cl / o - 1) * 100 - COST - cache[key]


def boot(vals, groups, seed=SEED, B=2000):
    by = {}
    for v, g in zip(vals, groups):
        by.setdefault(g, []).append(v)
    keys = sorted(by)
    sums = np.array([sum(by[k]) for k in keys])
    cnts = np.array([len(by[k]) for k in keys])
    rng = random.Random(seed)
    G = len(keys)
    d = []
    for _ in range(B):
        ss = cc = 0.0
        for _ in range(G):
            q = rng.randrange(G)
            ss += sums[q]
            cc += cnts[q]
        d.append(ss / cc)
    d.sort()
    return dict(n=len(vals), stocks=G, mean=round(float(np.mean(vals)), 4), lo90=round(d[int(0.05 * B)], 4), hi90=round(d[int(0.95 * B) - 1], 4))


# ------------------------------------------------------------------ provenance
def git(*a):
    return subprocess.run(["git", "-C", str(REPO)] + list(a), capture_output=True, text=True).stdout.strip()


def first_commit(path):
    out = git("log", "--follow", "--format=%H %ci", "--", str(Path(path).relative_to(REPO)))
    lines = [x for x in out.splitlines() if x.strip()]
    if not lines:
        return None
    # --follow can attach an unrelated similar file's history; keep only commits where this exact path exists
    rp = str(Path(path).relative_to(REPO))
    ok = [x for x in lines if git("cat-file", "-t", f"{x.split()[0]}:{rp}") == "blob"]
    return ok[-1] if ok else None


def provenance(calls, push_log):
    pushes = {}
    if push_log and os.path.exists(push_log):
        for line in open(push_log, encoding="utf-8"):
            f = line.rstrip("\n").split("\t")
            if len(f) >= 4:
                pushes.setdefault(f[3], f[0])
    idx = jl(DATA / "decisions" / "lanes_index.jsonl")
    out = dict(index=[], ledger_files=[], groups={})
    for r in idx:
        p = DATA / "decisions" / r["file"]
        fc = first_commit(p)
        out["index"].append(dict(session=r["session"], file=r["file"], index_sha256=r["sha256"], file_sha256=sha(p), match=sha(p) == r["sha256"],
                                 written_at=r["written_at"], replay=r["replay"], rows=r["rows"], first_commit=fc))
    ifc = first_commit(DATA / "decisions" / "lanes_index.jsonl")
    out["index_file_first_commit"] = ifc
    for p in sorted(glob.glob(str(DATA / "lane_ledgers" / "*.jsonl"))):
        out["ledger_files"].append(dict(file=os.path.relpath(p, SAT), first_commit=first_commit(Path(p)),
                                        identical_to_HEAD=git("diff", "--quiet", "HEAD", "--", str(Path(p).relative_to(REPO))) == ""))
    s2fc = first_commit(DATA / "decisions" / "2026-11-08.jsonl")
    out["s2_first_commit"] = s2fc
    commits = {x["first_commit"].split()[0] for x in out["ledger_files"] if x["first_commit"]} | {s2fc.split()[0]}
    out["push_times_utc"] = {h[:7]: pushes.get(h[:7]) for h in commits}

    def open_of(session):
        return dt.datetime.fromisoformat(session + "T09:15:00+05:30")

    def ctime(fc):
        return dt.datetime.strptime(fc.split(" ", 1)[1], "%Y-%m-%d %H:%M:%S %z")

    # each ledger row -> did a commit holding it exist before its session's open?
    fcs = {x["file"]: x["first_commit"] for x in out["ledger_files"]}
    g = {}
    for c in calls:
        if not c["ok"]:
            continue
        if c["src"] == "S1":
            fc = fcs[c["file"]]
            when, sess = ctime(fc), c["session"]
            push = pushes.get(fc.split()[0][:7])
            pt = dt.datetime.fromisoformat(push.replace("Z", "+00:00")) if push else None
            proven = when < open_of(sess) and (pt is None or pt < open_of(sess))
            stamp_ok = dt.datetime.fromisoformat(c["frozen_at"]) < open_of(sess)
            key = ("S1", sess, "proven by git" if proven else ("frozen per the file's own stamp" if stamp_ok else "stamp after open"))
        else:
            when = ctime(s2fc)
            push = pushes.get(s2fc.split()[0][:7])
            pt = dt.datetime.fromisoformat(push.replace("Z", "+00:00")) if push else None
            proven = when < open_of("2026-11-09") and (pt is None or pt < open_of("2026-11-09"))
            key = ("S2", "2026-11-09", "proven by git" if proven else "not proven")
        g[key] = g.get(key, 0) + 1
    out["groups"] = [dict(source=k[0], session=k[1], group=k[2], calls=v) for k, v in sorted(g.items())]
    # replay field: on the index and in the frozen decisions files; rows carry none
    rows_with_replay = 0
    for p in glob.glob(str(DATA / "lane_ledgers" / "*.jsonl")):
        rows_with_replay += sum(1 for r in jl(p) if r.get("type") == "entry" and "replay" in r)
    out["rows_with_replay_key"] = rows_with_replay
    fz = {}
    for f in ("decisions_2026-11-02.json", "decisions_2026-11-05.json", "decisions_2026-11-09.json"):
        d = json.loads((DATA / "decisions" / f).read_text(encoding="utf-8"))
        fz[f] = dict(session=d.get("session"), source_session=d.get("source_session"), generated_at=d.get("generated_at"), timing=d.get("timing"),
                     replay=d.get("replay"), rows=len(d.get("rows") or []))
    out["frozen_files"] = fz
    # do the ledger entries equal the rows of the frozen decisions file they name (entry/stop/rules per symbol and lane)?
    checked = mism = 0
    for f in fz:
        d = json.loads((DATA / "decisions" / f).read_text(encoding="utf-8"))
        keyed = {}
        for x in d["rows"]:
            keyed.setdefault((x["symbol"], x["lane"] if ":" not in str(x.get("ledger_key") or "") else x["ledger_key"]), []).append(x)
        bysym = {}
        for x in d["rows"]:
            bysym.setdefault(x["symbol"], []).append(x)
        for c in calls:
            if c["src"] != "S1" or c.get("source_file") != f:
                continue
            checked += 1
            cand = bysym.get(c["sym"], [])
            hit = any(x.get("entry") == c["e"] and x.get("stop") == c["s"] and x.get("exit_rule", c["exit"]) == c["exit"] for x in cand)
            mism += not hit
    out["ledger_rows_checked_against_frozen_file"] = checked
    out["ledger_rows_without_identical_frozen_row"] = mism
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--push-log", default=None)
    a = ap.parse_args()
    S = load_store(os.environ["BHAV"])
    calls, s2rows = load_calls()
    prov = provenance(calls, a.push_log)

    # liquid list: the shared definition, plus an own turnover-only approximation
    sys.path.insert(0, str(SAT / "web" / "tools"))
    import panel_fixed
    import liquid_age
    P = panel_fixed.load_panel()
    assert [str(d) for d in P.dates] == S["dates"], "session lists differ"
    Ulib = liquid_age.liquid_list(P)
    AGE = liquid_age.liquid_age(Ulib)
    pcol = {s: j for j, s in enumerate(P.syms)}
    perm = np.array([pcol.get(s, -1) for s in S["syms"]])
    U = np.zeros(S["C"].shape, bool)
    AG = np.zeros(S["C"].shape, int)
    ok = perm >= 0
    U[:, ok] = Ulib[:, perm[ok]]
    AG[:, ok] = AGE[:, perm[ok]]
    Uown = np.zeros(S["C"].shape, bool)
    with np.errstate(all="ignore"):
        for t in range(62, len(S["dates"])):
            med = np.nanmedian(S["TO"][t - 19:t + 1], axis=0)
            cnt = np.isfinite(S["C"][t - 19:t + 1]).sum(axis=0)
            Uown[t] = (med >= 500) & (cnt >= 15) & np.isfinite(S["C"][t]) & np.isfinite(S["C"][t - 62]) & (S["C"][t] >= 20)

    rows = evaluate(S, calls, U)
    selection(S, U, rows)
    sc = [r for r in rows if r.get("u")]
    for r in sc:
        r["age"] = int(AG[r["t0"], r["j"]])
    s1 = [r for r in rows if r["src"] == "S1"]
    s2 = [r for r in rows if r["src"] == "S2"]

    # ---------------- counts (item 2)
    ss = {}
    for r in s1:
        ss.setdefault((r["session"], r["sym"]), []).append(r["lane"])
    rep = [v for v in ss.values() if len(v) > 1]
    s1_9 = {}
    for r in s1:
        if r["session"] == "2026-11-09":
            s1_9.setdefault(r["sym"], set()).add(round(float(r["e"]), 2))
    s2syms = {r["sym"] for r in s2}
    both = set(s1_9) & s2syms
    diff_rows = [r for r in s2 if r["ok"] and r["sym"] in s1_9 and round(float(r["e"]), 2) not in s1_9[r["sym"]]]
    st = {}
    for r in s1:
        if not r["ok"]:
            continue
        k = (r.get("stated") or {}).get("state") or ("VOID" if r["status"] == "VOID" else "?")
        st[k] = st.get(k, 0) + 1
    early = sum(1 for r in s1 if (r.get("stated") or {}).get("final_early"))
    prem = sum(1 for r in s1 if (r.get("stated") or {}).get("premature"))
    counts = dict(real_saved_calls=sum(1 for r in rows if r["ok"]), s1_with_plan=sum(1 for r in s1 if r["ok"]), s2_with_plan=sum(1 for r in s2 if r["ok"]),
                  s1_rows=len(s1), s2_file_rows=s2rows, stock_sessions=len(ss), stock_sessions_in_2plus_lanes=len(rep),
                  max_lanes=max(len(v) for v in rep), stocks_in_both_9nov_plans=len(both), s2_rows_with_different_entry=len(diff_rows),
                  s2_stocks_with_different_entry=len({r["sym"] for r in diff_rows}), no_plan_rows=sum(1 for r in s1 if not r["ok"]),
                  stated_by_13nov=st, stopped_or_trailed_but_open=early, resolver_time_exit_on_short_window=prem)

    # ---------------- comparison with the builder's per-call table (all calls) and a seeded sample of 60
    A = json.loads((DATA / "track_record_audit.json").read_text(encoding="utf-8"))
    cols = A["calls_cols"]
    bt = {x[0]: dict(zip(cols, x)) for x in A["calls"]}

    def same(a, b, tol=2e-3):
        if a is None or b is None:
            return a is None and b is None
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return abs(a - b) <= tol
        return a == b

    def cmp(r):
        b = bt[r["id"]]
        u = r.get("u") or {}
        st_ = (r.get("stated") or {})
        mine = dict(status=r["status"], fill=u.get("fill"), fill_date=u.get("fill_date"), exit_date=u.get("exit_date"),
                    result_pct=u.get("result_pct"), result_r=u.get("result_r"), stated_state=st_.get("state") if r["src"] == "S1" and r["ok"] and r.get("u") else None,
                    stated_netR=st_.get("netR") if st_.get("state") == "CLOSED" else None)
        theirs = dict(status=b["status"], fill=b["fill"], fill_date=b["fill_date"], exit_date=b["exit_date"], result_pct=b["result_pct"],
                      result_r=b["result_r"], stated_state=b["stated_state"], stated_netR=b["stated_netR"])
        bad = [k for k in mine if not same(mine[k], theirs[k])]
        return mine, theirs, bad

    full_bad = {}
    for r in rows:
        _, _, bad = cmp(r)
        for k in bad:
            full_bad.setdefault(k, []).append(r["id"])
    rnd = random.Random(SEED)
    p1 = sorted([r for r in s1 if r.get("u")], key=lambda r: r["id"])
    p2 = sorted([r for r in s2 if r.get("u")], key=lambda r: r["id"])
    sample = rnd.sample(p1, 30) + rnd.sample(p2, 30)
    samp = []
    look_ok = 0
    for r in sample:
        mine, theirs, bad = cmp(r)
        # no look-ahead: decide the fill again on a store cut at the fill day (or the call's first session)
        u = r["u"]
        cut = S["pos"][u["fill_date"]] if u.get("fill_date") else min(S["last"], r["i1"] if r["src"] == "S1" else S["last"])
        u2 = uniform(S, r, r["j"], r["i1"], r["end_abs"], r["nd_rs"], last=cut)
        la = (u2.get("fill") == u.get("fill") and u2.get("fill_date") == u.get("fill_date")) or (u["status"] in ("WAITING",) and u2["status"] == "WAITING") \
            or (u["status"] == "NOT_FILLED" and u2["status"] in ("NOT_FILLED", "WAITING"))
        look_ok += bool(la)
        samp.append(dict(id=r["id"], src=r["src"], mine={k: (round(v, 4) if isinstance(v, float) else v) for k, v in mine.items()},
                         builder=theirs, mismatches=bad, fill_same_on_cut_store=bool(la)))
    # corporate actions inside a call's window
    ca_calls = []
    for r in sc:
        i1 = r["i1"]
        if i1 is None or i1 > S["last"]:
            continue
        hi = min(r["end_abs"], S["last"])
        kk = [k for k in range(i1, hi + 1) if S["CA"][k, r["j"]]]
        if kk:
            ca_calls.append(dict(id=r["id"], ca_day=S["dates"][kk[0]], status=r["status"], fill_date=r["u"].get("fill_date"), builder_status=bt[r["id"]]["status"]))

    # ---------------- headline weaknesses (item 4)
    H = {}
    nov9 = [r for r in sc if r["src"] == "S1" and r["session"] == "2026-11-09"]
    H["a_reached_entry_on_muhurat"] = dict(k=sum(r["reached_before"] for r in nov9), n=len(nov9),
                                           pct=round(100 * sum(r["reached_before"] for r in nov9) / len(nov9), 2))
    gaps = [r for r in sc if r["u"].get("fill") is not None and r.get("gap_nd") is not None]
    H["b_gap_nd"] = boot([r["gap_nd"] for r in gaps], [r["sym"] for r in gaps])
    H["b_gap_one_nd_or_more"] = dict(k=sum(r["gap_nd"] >= 1 for r in gaps), n=len(gaps), pct=round(100 * sum(r["gap_nd"] >= 1 for r in gaps) / len(gaps), 2))
    late = [r for r in sc if r.get("ret20_vs_avg") is not None]
    H["b_prior20_vs_avg"] = boot([r["ret20_vs_avg"] for r in late], [r["sym"] for r in late])
    sel = [r for r in sc if r.get("xs_avg") is not None]
    H["c_selection_vs_avg"] = boot([r["xs_avg"] for r in sel], [r["sym"] for r in sel])
    H["c_beat_avg_pct"] = round(100 * sum(r["xs_avg"] > 0 for r in sel) / len(sel), 2)
    # with the own turnover-only liquid list as the benchmark
    for r in sc:
        r.pop("xs_avg", None)
    selection(S, Uown, rows)
    sel2 = [r for r in sc if r.get("xs_avg") is not None]
    H["c_selection_vs_avg_own_list"] = boot([r["xs_avg"] for r in sel2], [r["sym"] for r in sel2])
    H["c_beat_avg_pct_own_list"] = round(100 * sum(r["xs_avg"] > 0 for r in sel2) / len(sel2), 2)
    filled = [r for r in sc if r["u"].get("fill") is not None and fin(r["u"].get("result_r"))]
    nw_ = [r for r in filled if r["age"] < 20]
    sw_ = [r for r in filled if r["age"] >= 20]
    H["newly_liquid_result_r"] = boot([r["u"]["result_r"] for r in nw_], [r["sym"] for r in nw_])
    H["seasoned_result_r"] = boot([r["u"]["result_r"] for r in sw_], [r["sym"] for r in sw_])
    bib = [r for r in sc if r["u"].get("both") is not None]
    H["both_in_bar"] = dict(k=sum(r["u"]["both"] for r in bib), n=len(bib), pct=round(100 * sum(r["u"]["both"] for r in bib) / len(bib), 2))
    nwk = [r for r in sc if r["u"].get("nw") is not None]
    H["never_worked"] = dict(k=sum(r["u"]["nw"] for r in nwk), n=len(nwk), pct=round(100 * sum(r["u"]["nw"] for r in nwk) / len(nwk), 2))
    ex = [r for r in sc if r["src"] == "S1" and fin(r["u"].get("xs")) and fin(r["u"].get("hold"))]
    H["hold_minus_stated"] = boot([r["u"]["hold"] - r["u"]["xs"] for r in ex], [r["sym"] for r in ex])
    H["call_sessions"] = sorted({r["session"] for r in s1} | {"2026-11-09 (Muhurat plans)"})

    # ---------------- mark-to-market (item 5)
    mtm = dict(closed_under_lane_rule=st.get("CLOSED", 0),
               uniform_status=dict(sorted({k: sum(1 for r in rows if r["status"] == k) for k in {r["status"] for r in rows}}.items())),
               uniform_marked_open=sum(1 for r in sc if r["u"].get("marked")),
               result_r_rows_marked=sum(1 for r in filled if r["u"].get("marked")), result_r_rows=len(filled))

    # ---------------- leaks (item 6)
    leaks = dict(s1_size_zero=sum(1 for r in s1 if not r.get("size")), s1=len(s1),
                 s2_sized=sum(1 for r in s2 if r["ok"] and r.get("sizing") not in (None, "NONE")),
                 s2_sizing_labels={k: sum(1 for r in s2 if r["ok"] and r.get("sizing") == k) for k in sorted({str(r.get("sizing")) for r in s2})},
                 s2_trigger_types={k: sum(1 for r in s2 if r.get("trig") == k) for k in sorted({str(r.get("trig")) for r in s2})})
    res = dict(_meta=dict(built_by="tools/research/track_record_audit_check.py", independent_of="web/tools/build_track_record.py",
                          price_sessions=len(S["dates"]), first=S["dates"][0], last=S["dates"][-1], seed=SEED),
               price_store=dict(files_not_matching_their_name=S["dups"],
                                sessions_after_6_nov=[d for d in S["dates"] if d >= "2026-11-06"],
                                panel_sessions_equal_store=True, duplicate_dates_in_panel=len(P.dates) - len(set(map(str, P.dates)))),
               provenance=prov, counts=counts, full_table_mismatches={k: dict(n=len(v), ids=v[:10]) for k, v in full_bad.items()},
               sample_60=samp, sample_60_mismatching=[x["id"] for x in samp if x["mismatches"]], sample_60_fill_same_on_cut_store=look_ok,
               corporate_actions_in_window=ca_calls, headline=H, mark_to_market=mtm, leaks=leaks)
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    print(json.dumps(dict(price_store=res["price_store"], groups=prov["groups"], counts=counts, full_table_mismatches={k: v["n"] for k, v in res["full_table_mismatches"].items()},
                          sample_60_mismatching=res["sample_60_mismatching"], look_ahead_ok=look_ok, ca=len(ca_calls), headline=H, mtm=mtm, leaks=leaks),
                     indent=1, default=str))


if __name__ == "__main__":
    main()
