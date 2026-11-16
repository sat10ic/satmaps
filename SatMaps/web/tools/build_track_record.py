#!/usr/bin/env python3
"""Track Record, data side (16 Nov 2026; build-graph nodes TR_CALL_AUDIT, TR_WEAKNESS_DIAGNOSTICS, TR_REVIEW).

What it reads (read-only):
  design/data/lane_ledgers/*.jsonl        the frozen pre-session lane calls (type "entry"; frozen_at stamps; lanes_index.jsonl sha256)
  design/data/decisions/2026-11-08.jsonl  the ARMED plans written on the 8 Nov Muhurat session for 9 Nov (git 37c0be6, 22:37 IST 8 Nov)
  web/public/data/*.json summaries        the counts each summary file CLAIMS (lane_ledgers, snipe_ledger_summary, paper ledgers, ...)
  the NSE daily files in $BHAV through web/tools/panel_fixed.load_panel, and web/tools/liquid_age.py

What it writes:
  web/public/data/track_record.json       payload for the Track Record screens (recent 60 calls + six chart-ready summary blocks)
  design/data/track_record_audit.json     the full audit: sources, denominator reconciliation, per-call table, weakness numbers

Two scorings per call, never mixed:
  stated   the lane's own resolver, snipe_ledger.resolve_trade (fill rule E1/E2, exit rule X5, liquidity-tier costs), on the bars from the
           call's own session to the last session in the store. None from the resolver = still open.
  uniform  the studies' rule: 0.40% round-trip cost, stop first when a bar reaches both, a gap through the stop fills at the open, the lane's
           exit rule (X5: half at +1R, rest trails the prior day's low once +1R is reached; stop never below entry after +1R), cut at the
           horizon the call states. Plans with no machine exit (the 8 Nov decision rows) use stop, else the close of their stated expiry session.
No look-ahead: a call uses only bars from its own first session on; its inputs (normal day, prior moves, liquid age) use bars up to its
data date. The cut-store test (test_build_track_record.py) rebuilds on a store cut at an earlier date and compares.

Usage: BHAV=<dir> python web/tools/build_track_record.py
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
WEB = H.parent
SAT = WEB.parent
sys.path.insert(0, str(H))

DATA = SAT / "design" / "data"
PUB = WEB / "public" / "data"
OUT_PUB = PUB / "track_record.json"
OUT_AUDIT = DATA / "track_record_audit.json"

COST_PCT = 0.40          # round trip, % of the fill (the studies' cost)
TICK = 0.05
FT_WINDOW = 10           # follow-through window, sessions from the fill bar
HOLD_K = 5               # selection test: open of the call's session to the close of its 5th session
MIN_N = 30               # under this a number is shown with "too few to judge"
BOOT, SEED = 2000, 20261116
RECENT_PER_SESSION = 20   # recent calls: up to 20 per call session, the latest three call sessions, most recent first
RECENT_SESSIONS = 3
SEASONED_AT = 20
MUHURAT = "2026-11-08"
CAPITAL_RS = 150000.0    # the capital the 8 Nov sizing block states
ADR_BANDS = (2.0, 4.0, 7.0)   # lane_ledger.py's control bands (normal day %, 20 sessions)

S2_FILE = "design/data/decisions/2026-11-08.jsonl"
S2_MADE_AT = "2026-11-08T22:37:29+05:30"      # git 37c0be6 added the file (author date); the file has no per-row write time
S2_COMMIT = "37c0be6"
SNAPSHOT_COMMIT = ("cda4ada", "2026-11-08T19:55:12+05:30")   # the lane ledgers are in the snapshot commit, before the 9 Nov open

# Provenance of each saved call (auditor's ruling, 16 Nov 2026; tools/research/track_record_audit_check.py). The cloud repository's
# history starts at the snapshot cda4ada (committed 8 Nov 19:55 IST, pushed to GitHub 8 Nov 14:31 UTC = 20:01 IST by GitHub's own
# activity log). A file first committed then is proven by git to predate only the sessions after it: 9 Nov. The 2 and 5 Nov frozen files
# had already traded when the snapshot was made, so their "frozen before 09:15" rests on the files' own stamps (frozen_at, generated_at,
# timing, sha256 in lanes_index.jsonl, which sits in the same commit and could have been written at any time before it). The Muhurat
# plans (37c0be6, committed 22:37 IST, pushed 17:07 UTC = 22:37 IST) predate the 9 Nov open.
PROVEN = "git shows it was saved before the session"
STAMP_ONLY = "saved before the session per its own file stamp only (git cannot show it)"
PROVENANCE = {("S1", "2026-11-02"): STAMP_ONLY, ("S1", "2026-11-05"): STAMP_ONLY, ("S1", "2026-11-09"): PROVEN, ("S2", "2026-11-09"): PROVEN}
PROVENANCE_EVIDENCE = {
    PROVEN: "first committed before the session's 09:15 IST open (lane calls for 9 Nov: snapshot cda4ada, 8 Nov 19:55 IST, pushed 20:01 IST; "
            "Muhurat plans: 37c0be6, 8 Nov 22:37 IST, pushed 22:37 IST; push times from GitHub's activity log). The snapshot came after the "
            "one-hour Muhurat session of 8 Nov, so git does not order the 9 Nov lane file against that session; its rows use 6 Nov data.",
    STAMP_ONLY: "the session (2 or 5 Nov) had traded before the repository's first commit (8 Nov); the freeze rests on the files' own stamps "
                "(frozen_at, timing pre_session_frozen_before_0915_ist, replay false) and the sha256 in lanes_index.jsonl, which was committed "
                "together with them and so shows only that the files have not changed since 8 Nov"}
CLOSE_TRIGGERS = ("RECLAIM_CLOSE", "SNAPBACK_CLOSE", "EOD_CONFIRM")


# ---------------------------------------------------------------- small helpers
def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def r2(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 2)


def fin(x):
    return x is not None and np.isfinite(x)


def read_jsonl(p):
    out = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def rel(p):
    return str(Path(p).resolve().relative_to(SAT)).replace("\\", "/")


def adr_band(nd):
    if not fin(nd):
        return None
    for k, b in enumerate(ADR_BANDS):
        if nd < b:
            return k
    return len(ADR_BANDS)


# ---------------------------------------------------------------- calls
def load_s1():
    """frozen lane ledger entries (every row, resolvable or not)"""
    idx = {r["session"]: r for r in read_jsonl(DATA / "decisions" / "lanes_index.jsonl")}
    calls = []
    for p in sorted(glob.glob(str(DATA / "lane_ledgers" / "*.jsonl"))):
        for r in read_jsonl(p):
            if r.get("type") != "entry":
                continue
            ix = idx.get(r["session"], {})
            calls.append(dict(
                id=r["entry_id"], source="S1", file=rel(p), builder="web/tools/lane_ledger.py (freeze of web/tools/decisions.py rows)",
                rule_id=f'{r["lane"]}@{r["version"]}', lane=r["lane"], setup=r.get("setup"), teacher=r.get("teacher"), kind=r.get("kind"),
                symbol=r["symbol"], made_at=r.get("frozen_at"), first_session=r["session"], data_date=ix.get("source_session"),
                index_file=ix.get("file"), index_sha256=ix.get("sha256"), replay=ix.get("replay"),
                entry_rule=r.get("entry_rule"), entry=r.get("trigger"), stop=r.get("stop"), exit_rule=r.get("exit_rule"),
                exit_policy=r.get("exit_policy"), horizon=r.get("horizon"), liquidity_tier=r.get("liquidity_tier"),
                size_mult=r.get("size_mult"), sizing=r.get("sizing"), resolvable=bool(r.get("resolvable", True)),
                invalid_reason=r.get("invalid_reason"), router_state=r.get("router_state"), expiry=None, risk_rs=None, shares=None,
                attention_rank=None))
    return calls


def load_s2():
    """ARMED plans written on the 8 Nov (Muhurat) evening for the next session; every row with a usable entry/stop pair"""
    rows = read_jsonl(SAT / S2_FILE)
    calls, armed, bad = [], 0, 0
    for r in rows:
        if r.get("lifecycle_state") != "ARMED":
            continue
        armed += 1
        plan = r.get("plan") or {}
        e, s = plan.get("entry"), plan.get("stop")
        ok = isinstance(e, (int, float)) and isinstance(s, (int, float)) and s < e
        if not ok:
            bad += 1
        sz = r.get("sizing") or {}
        calls.append(dict(
            id=r["row_id"], source="S2", file=S2_FILE, builder="web/tools/decisions.py (daily decision rows)",
            rule_id=r.get("strategy_version") or r.get("lane"), lane=r.get("lane"), setup=r.get("variant"), teacher=r.get("teacher"),
            kind=r.get("subject_kind"), symbol=r["subject"], made_at=S2_MADE_AT, first_session=None, data_date=r.get("observed_session"),
            index_file=None, index_sha256=None, replay=None,
            entry_rule="LIMIT_EXPIRY" if (r.get("trigger") or {}).get("type") == "LIMIT_AT_PIVOT" else "BS_EXPIRY",
            entry=e, stop=s, exit_rule="STOP_OR_EXPIRY_CLOSE",
            exit_policy=((r.get("exit_policy") or {}).get("text")), exit_tested=(r.get("exit_policy") or {}).get("tested"),
            horizon=(r.get("horizon") or {}).get("sessions"), liquidity_tier=None, size_mult=None, sizing=sz.get("label"),
            resolvable=ok, invalid_reason=None if ok else "entry/stop missing or the stop is not under the entry",
            router_state=None, expiry=r.get("expiry"), risk_rs=sz.get("risk_rs"), shares=sz.get("shares"),
            attention_rank=r.get("attention_rank"), trigger_type=(r.get("trigger") or {}).get("type"), stale=r.get("stale")))
    return calls, dict(rows=len(rows), armed=armed, armed_without_plan=bad)


# ---------------------------------------------------------------- panel context
class Ctx:
    pass


def make_ctx(P, AGE, U):
    c = Ctx()
    c.dates = [str(d) for d in P.dates]
    c.pos = {d: i for i, d in enumerate(c.dates)}
    c.col = {s: j for j, s in enumerate(P.syms)}
    c.O, c.H, c.L, c.C = P.O, P.Hh, P.L, P.C
    c.AC = P.AC
    c.CA = P.CA
    with np.errstate(all="ignore"):
        c.rng = (P.AH / P.AL - 1) * 100
    c.AGE, c.U = AGE, U
    c.last = len(c.dates) - 1
    c.bench_cache = {}
    return c


def nd_pct_at(c, j, t):
    """normal day (% of price): mean of the last 20 daily ranges up to t (adjusted high/low)"""
    if t < 19:
        return None
    w = c.rng[t - 19:t + 1, j]
    w = w[np.isfinite(w)]
    return float(w.mean()) if w.size >= 15 else None


def ret_at(c, j, t, k):
    if t - k < 0:
        return None
    a, b = c.AC[t, j], c.AC[t - k, j]
    return float(a / b - 1) * 100 if fin(a) and fin(b) and b > 0 else None


# ---------------------------------------------------------------- uniform scorer (plain loop; the test re-implements it from raw files)
def score_uniform(call, c, j, i1, end_k_abs, nd_rs):
    """Returns dict with fill, exit and path measures. i1: index of the call's first session; end_k_abs: last index the plan allows
    (horizon or expiry); bars after c.last do not exist."""
    O, Hh, L, C = c.O[:, j], c.H[:, j], c.L[:, j], c.C[:, j]
    e, s = float(call["entry"]), float(call["stop"])
    out = dict(status=None, fill=None, fill_date=None, fill_k=None, exit=None, exit_date=None, exit_px=None, result_pct=None, result_r=None,
               marked=False, touch_only=None, both_in_bar=None, never_worked=None, mfe_nd=None, mae_nd=None, ft_bars=None,
               trail_pct=None, hold_pct=None, xs_pct=None, matured=False)
    if i1 is None or i1 > c.last:
        out["status"] = "WAITING"
        return out
    # a corporate action (split, bonus; a day beyond 25% against the previous close) ends raw-price scoring on that day: bars before it
    # count, the trade is void from it on (deciding only from that day, so a store cut earlier gives the same fill)
    hi_k = min(end_k_abs, c.last)
    ca = np.flatnonzero(c.CA[i1:hi_k + 1, j])
    ca_k = i1 + int(ca[0]) if ca.size else None
    if ca_k == i1:
        out.update(status="VOID", exit="corporate action on " + c.dates[ca_k])
        return out
    if ca_k is not None:
        hi_k = ca_k - 1
    rule = call["entry_rule"]
    fk = None
    if rule == "E2":
        if not fin(O[i1]):
            out["status"] = "VOID"; out["exit"] = "no open on the first session"; return out
        fk, fill = i1, float(O[i1])
    elif rule == "E1":
        if not fin(Hh[i1]):
            out["status"] = "VOID"; out["exit"] = "no bar on the first session"; return out
        if Hh[i1] >= e:
            fk, fill = i1, max(e, float(O[i1]))
        else:
            out["status"] = "NOT_FILLED"; return out
    else:  # BS_EXPIRY: buy-stop working from the first session through the expiry session; LIMIT_EXPIRY: buy limit at the entry,
        # filled on a trade-through (open under the entry, or a low a tick under it; never on a locked bar) at the entry or the open if lower
        for k in range(i1, hi_k + 1):
            if rule == "LIMIT_EXPIRY":
                if fin(L[k]) and fin(O[k]) and not (fin(Hh[k]) and Hh[k] == L[k]) and (O[k] < e or L[k] <= e - TICK + 1e-9):
                    fk, fill = k, min(e, float(O[k]))
                    break
            elif fin(Hh[k]) and Hh[k] >= e:
                fk, fill = k, max(e, float(O[k]))
                break
        if fk is None:
            if ca_k is not None:
                out.update(status="VOID", exit="corporate action on " + c.dates[ca_k])
            else:
                out["status"] = "NOT_FILLED" if end_k_abs <= c.last else "WAITING"
            return out
    out.update(fill=fill, fill_k=fk, fill_date=c.dates[fk])
    if rule in ("E1", "BS_EXPIRY"):
        out["touch_only"] = bool(Hh[fk] < e + TICK - 1e-9 and O[fk] < e)
    risk = fill - s
    if fill <= s:   # opened at or under the stop: out at the open
        out.update(status="CLOSED", exit="stop at the open", exit_date=c.dates[fk], exit_px=fill, matured=True)
        out["result_pct"] = -COST_PCT
        out["result_r"] = None
        return out
    end = min(end_k_abs, hi_k)
    x5 = call["exit_rule"] == "X5"
    t1 = fill + risk
    active, half_k, legs = s, None, []
    closed = False
    for k in range(fk, end + 1):
        h, lo, cl, op = Hh[k], L[k], C[k], O[k]
        if half_k is not None and k > half_k:
            active = max(active, fill)
            if fin(L[k - 1]) and L[k - 1] > active:
                active = float(L[k - 1])
        if fin(lo) and lo <= active:          # stop first on a tie
            px = active if k == fk or not fin(op) else min(active, float(op))
            legs.append((1.0 if half_k is None else 0.5, px))
            out.update(exit="stop" if half_k is None else ("trail" if active > fill else "stop after +1R"), exit_date=c.dates[k], exit_px=px)
            closed = True
            break
        if x5 and half_k is None and fin(h) and h >= t1:
            half_k = k
            legs.append((0.5, t1))
        if k == end_k_abs:
            legs.append((1.0 if half_k is None else 0.5, float(cl)))
            out.update(exit="horizon close", exit_date=c.dates[k], exit_px=float(cl))
            closed = True
            break
    if not closed and ca_k is not None:
        out.update(status="VOID", exit="corporate action on " + c.dates[ca_k], exit_date=c.dates[ca_k])
        return out
    if not closed:     # mark the open part at the latest close
        legs.append((1.0 if half_k is None else 0.5, float(C[end])))
        out["marked"] = True
        out["exit_date"] = c.dates[end]
    gross = sum(w * (px - fill) / fill for w, px in legs) * 100
    out["result_pct"] = gross - COST_PCT
    out["result_r"] = out["result_pct"] / 100 * fill / risk
    out["status"] = "CLOSED" if closed else "OPEN"
    out["matured"] = closed
    # both stop and +1R target inside the first bar that reaches either (S1 only; the 8 Nov plans state no target)
    if x5:
        for k in range(fk, end + 1):
            hit_s = fin(L[k]) and L[k] <= s
            hit_t = fin(Hh[k]) and Hh[k] >= t1
            if hit_s or hit_t:
                out["both_in_bar"] = bool(hit_s and hit_t)
                break
    # follow-through, in normal days, within FT_WINDOW sessions from the fill bar (fill bar included)
    ft_end = min(fk + FT_WINDOW - 1, c.last if ca_k is None else ca_k - 1)
    if nd_rs and nd_rs > 0:
        hs, ls = Hh[fk:ft_end + 1], L[fk:ft_end + 1]
        out["mfe_nd"] = float((np.nanmax(hs) - fill) / nd_rs)
        out["mae_nd"] = float((fill - np.nanmin(ls)) / nd_rs)
        out["ft_bars"] = ft_end - fk + 1
        nw = None
        for k in range(fk, ft_end + 1):
            if fin(L[k]) and L[k] <= s:
                nw = True; break
            if fin(Hh[k]) and Hh[k] >= fill + nd_rs:
                nw = False; break
        out["never_worked"] = nw
    # exit comparison on the same call: wide trail and hold to the horizon (both with the initial stop, stop first)
    if end_k_abs <= c.last and ca_k is None and nd_rs and nd_rs > 0:
        out["hold_pct"] = _hold(fill, s, fk, end_k_abs, O, L, C)
        out["trail_pct"] = _trail(fill, s, fk, end_k_abs, O, L, C, nd_rs)
        out["xs_pct"] = out["result_pct"] if closed else None
    return out


def _hold(fill, s, fk, end, O, L, C):
    for k in range(fk, end + 1):
        if fin(L[k]) and L[k] <= s:
            px = s if k == fk or not fin(O[k]) else min(s, float(O[k]))
            return (px - fill) / fill * 100 - COST_PCT
    return (float(C[end]) - fill) / fill * 100 - COST_PCT


def _trail(fill, s, fk, end, O, L, C, nd_rs):
    """wide trail: out at the next open after a close 3 normal days under the highest close since the fill; initial stop first"""
    hc = -np.inf
    for k in range(fk, end + 1):
        if fin(L[k]) and L[k] <= s:
            px = s if k == fk or not fin(O[k]) else min(s, float(O[k]))
            return (px - fill) / fill * 100 - COST_PCT
        if fin(C[k]):
            hc = max(hc, float(C[k]))
            if C[k] <= hc - 3 * nd_rs and k < end:
                px = float(O[k + 1]) if fin(O[k + 1]) else float(C[k])
                return (px - fill) / fill * 100 - COST_PCT
    return (float(C[end]) - fill) / fill * 100 - COST_PCT


def bench_for(c, t0, i1, k):
    """mean of open(i1) -> close(i1+k-1) minus cost over the liquid list of evening t0, overall and by normal-day band"""
    key = (t0, i1, k)
    if key in c.bench_cache:
        return c.bench_cache[key]
    e = i1 + k - 1
    liq = c.U[t0]
    with np.errstate(all="ignore"):
        r = (c.C[e] / c.O[i1] - 1) * 100 - COST_PCT
        nd = np.nanmean(c.rng[t0 - 19:t0 + 1], axis=0)
    ok = liq & np.isfinite(r) & ~np.any(c.CA[i1:e + 1], axis=0)
    out = dict(all=float(np.mean(r[ok])) if ok.any() else None, n=int(ok.sum()), band={})
    for b in range(len(ADR_BANDS) + 1):
        lo = -np.inf if b == 0 else ADR_BANDS[b - 1]
        hi = np.inf if b == len(ADR_BANDS) else ADR_BANDS[b]
        m = ok & (nd >= lo) & (nd < hi)
        out["band"][b] = (float(np.mean(r[m])) if m.any() else None, int(m.sum()))
    c.bench_cache[key] = out
    return out


def stated_outcome(call, c, j, i1):
    """the lane's own resolver on the bars from the call's session to the end of the store (S1 only)"""
    import snipe_ledger as SL
    if i1 is None or i1 > c.last:
        return dict(state="OPEN", bars=0)
    window = 10 if call["exit_rule"] in ("X5", "half_1r_trail") else 5     # lane_ledger.resolve_entry's guard
    bars = c.last - i1 + 1
    sl = slice(i1, min(c.last, i1 + window - 1) + 1)
    res = SL.resolve_trade(float(call["entry"]), float(call["stop"]), c.H[sl, j], c.L[sl, j], c.C[sl, j], rule=call["exit_rule"],
                           fill_mode=call["entry_rule"], op=c.O[sl, j], liquidity_tier=call.get("liquidity_tier"))
    # X5 sets its last bar to min(bars given, 10): on a short window the resolver books a time exit on the last bar it was given
    premature = bool(res and "void" not in res and bars < window and str(res.get("exit", "")).endswith(f"day{bars}"))
    if res is None:
        return dict(state="OPEN", bars=bars)
    if "void" in res:
        return dict(state="NOT_FILLED" if res["void"] == "not filled" else "VOID", reason=res["void"], bars=bars)
    if bars < window:
        return dict(state="OPEN", bars=bars, resolver_premature_exit=premature,
                    final_before_window=not premature,
                    resolver_partial=dict(exit=res["exit"], day=int(res["day"]), netR=res["netR"]))
    return dict(state="CLOSED", exit=res["exit"], day=int(res["day"]), exit_date=c.dates[i1 + int(res["day"]) - 1],
                netR=res["netR"], bars=bars, resolver_premature_exit=False)


# ---------------------------------------------------------------- per-call evaluation
def evaluate(calls, c):
    rows = []
    for call in calls:
        row = dict(call)
        flags = []
        j = c.col.get(call["symbol"])
        if not call["resolvable"]:
            row.update(status="NO_PLAN", flags=["no entry/stop pair"])
            rows.append(row)
            continue
        if j is None:
            row.update(status="VOID", flags=["symbol not in the daily files"])
            rows.append(row)
            continue
        # data date and first session
        if call["source"] == "S1":
            dd = call.get("data_date") or max(d for d in c.dates if d < call["first_session"])
            fs = call["first_session"]
        else:
            dd = call["data_date"]
            nxt = [d for d in c.dates if d > dd]
            fs = nxt[0] if nxt else None
        row["data_date"], row["first_session"] = dd, fs
        t0 = c.pos.get(dd)
        i1 = c.pos.get(fs) if fs else None
        if call["source"] == "S2" and fs is None:
            row.update(status="WAITING", flags=[])
            rows.append(row)
            continue
        if t0 is None:
            row.update(status="VOID", flags=["data date not in the daily files"])
            rows.append(row)
            continue
        between = [d for d in c.dates if dd < d < (fs or "9999")]
        if between:
            flags.append("stale data: " + ", ".join(between) + " traded between the data date and the call's session")
        if dd == MUHURAT:
            flags.append("made on the Muhurat special session")
        # horizon / expiry -> last allowed index
        if call["source"] == "S1":
            end_abs = i1 + int(call["horizon"]) - 1 if i1 is not None else None
        else:
            exp_idx = [i for i, d in enumerate(c.dates) if d <= (call["expiry"] or "")]
            if call["expiry"] and call["expiry"] > c.dates[-1]:
                # expiry after the store: count sessions only by date, the index is beyond the store
                end_abs = c.last + 1 + 10 ** 6
            else:
                end_abs = exp_idx[-1] if exp_idx else None
        if i1 is not None and end_abs is not None and i1 <= MUH_IDX(c) <= min(end_abs, c.last):
            flags.append("window includes the Muhurat session")
        nd = nd_pct_at(c, j, t0)
        close0 = c.C[t0, j]
        nd_rs = nd / 100 * close0 if fin(nd) and fin(close0) else None
        row["nd_pct"] = r2(nd)
        row["provenance_group"] = PROVENANCE.get((call["source"], fs))
        row["close_at_data"] = r4(close0)
        # kept unrounded: thresholds and means are taken on these (rounding first moved 5 calls across "one normal day"); clean() rounds on output
        row["ret5"], row["ret20"] = ret_at(c, j, t0, 5), ret_at(c, j, t0, 20)
        row["ret5_nd"] = row["ret5"] / nd if fin(row["ret5"]) and fin(nd) and nd > 0 else None
        row["ret20_nd"] = row["ret20"] / nd if fin(row["ret20"]) and fin(nd) and nd > 0 else None
        a20 = avg_ret20(c, t0)
        row["ret20_vs_avg"] = row["ret20"] - a20 if fin(row["ret20"]) and fin(a20) else None
        row["liquid_age"] = int(c.AGE[t0, j])
        row["liquid_on_data_date"] = bool(c.U[t0, j])
        if row["liquid_age"] < SEASONED_AT:
            flags.append("newly liquid")
        row["entry_vs_close_nd"] = r2((call["entry"] - close0) / nd_rs) if nd_rs else None
        if call.get("trigger_type") in CLOSE_TRIGGERS:
            flags.append("entry is a stated close price (" + call["trigger_type"] + "); scored as a buy-stop at that price")
        if call["source"] == "S1" and i1 is not None and between and fin(c.H[c.pos[between[-1]], j]) and c.H[c.pos[between[-1]], j] >= call["entry"]:
            flags.append("price reached the entry on " + between[-1] + ", before the call's session")
        # look-ahead fingerprint: the stated entry equals a price printed on the call's own session
        if i1 is not None and i1 <= c.last:
            same = [c.O[i1, j], c.H[i1, j], c.L[i1, j], c.C[i1, j]]
            row["entry_equals_session_price"] = bool(any(fin(x) and abs(x - call["entry"]) < 1e-6 for x in same))
        u = score_uniform(call, c, j, i1, end_abs, nd_rs)
        row["uniform"] = u
        if u["status"] == "NOT_FILLED":
            flags.append("never filled")
        if u.get("both_in_bar"):
            flags.append("stop and target in the same bar")
        if u.get("touch_only"):
            flags.append("filled on a touch, not a trade-through")
        if u.get("fill") and fin(u["fill"]):
            row["gap_pct"] = (u["fill"] / call["entry"] - 1) * 100
            row["gap_nd"] = (u["fill"] - call["entry"]) / nd_rs if nd_rs else None
            if u["fill_date"] == MUHURAT:
                flags.append("filled on the Muhurat session")
        # selection: open of the first session to the close of the HOLD_K-th session (or the latest), pick vs the average liquid stock
        if i1 is not None and i1 <= c.last:
            k = min(HOLD_K, c.last - i1 + 1)
            pk = (c.C[i1 + k - 1, j] / c.O[i1, j] - 1) * 100 - COST_PCT if fin(c.C[i1 + k - 1, j]) and fin(c.O[i1, j]) and not np.any(c.CA[i1:i1 + k, j]) else None
            b = bench_for(c, t0, i1, k)
            band = adr_band(nd)
            bb = b["band"].get(band, (None, 0)) if band is not None else (None, 0)
            row["sel"] = dict(k=k, pick=r4(pk), avg=r4(b["all"]), avg_n=b["n"], band=band, band_avg=r4(bb[0]), band_n=bb[1],
                              xs_avg=r4(pk - b["all"]) if fin(pk) and fin(b["all"]) else None,
                              xs_band=r4(pk - bb[0]) if fin(pk) and bb[0] is not None else None)
        if call["source"] == "S1":
            row["stated"] = stated_outcome(call, c, j, i1)
        row["status"] = u["status"]
        row["flags"] = flags
        rows.append(row)
    return rows


def avg_ret20(c, t0):
    """mean 20-session move of the liquid list on evening t0 (same-day comparison for 'how late')"""
    key = ("r20", t0)
    if key not in c.bench_cache:
        with np.errstate(all="ignore"):
            r = (c.AC[t0] / c.AC[t0 - 20] - 1) * 100
        ok = c.U[t0] & np.isfinite(r)
        c.bench_cache[key] = float(np.mean(r[ok])) if ok.any() else None
    return c.bench_cache[key]


def MUH_IDX(c):
    return c.pos.get(MUHURAT, -1)


# ---------------------------------------------------------------- statistics
def boot_mean(vals, clusters, seed=SEED):
    """mean and 90% range by resampling clusters (stocks) with replacement"""
    v = np.asarray(vals, float)
    if v.size == 0:
        return None
    cl = {}
    for x, g in zip(v, clusters):
        cl.setdefault(g, []).append(x)
    groups = [np.asarray(g) for g in cl.values()]
    sums = np.array([g.sum() for g in groups]); cnts = np.array([g.size for g in groups])
    rng = np.random.default_rng(seed)
    G = len(groups)
    draws = []
    for _ in range(BOOT):
        idx = rng.integers(0, G, G)
        draws.append(sums[idx].sum() / cnts[idx].sum())
    lo, hi = np.percentile(draws, [5, 95])
    return dict(n=int(v.size), clusters=G, mean=r4(v.mean()), median=r4(np.median(v)), lo90=r4(lo), hi90=r4(hi),
                judge="too few to judge" if v.size < MIN_N else "enough to show")


def share(flags_list):
    n = len(flags_list)
    k = sum(1 for x in flags_list if x)
    return dict(n=n, k=k, pct=r2(100.0 * k / n) if n else None, judge="too few to judge" if n < MIN_N else "enough to show")


def boot_share(bools, clusters):
    b = boot_mean([1.0 if x else 0.0 for x in bools], clusters)
    if b is None:
        return None
    for key in ("mean", "median", "lo90", "hi90"):
        b[key] = r2(b[key] * 100) if b[key] is not None else None
    b["unit"] = "% of calls"
    return b


def hist(vals, edges):
    v = [x for x in vals if fin(x)]
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        out.append(dict(lo=a, hi=b, n=sum(1 for x in v if a <= x < b)))
    return out


# ---------------------------------------------------------------- claims vs counts (denominators)
def reconcile(rows, s2meta, c):
    out = []
    s1 = [r for r in rows if r["source"] == "S1"]
    # 1. lane_ledgers.json
    LL = json.loads((PUB / "lane_ledgers.json").read_text(encoding="utf-8"))
    claim = dict(n_frozen=0, n_filled=0, n_resolved=0, n_open=0, n_void=0, n_unresolvable=0, n_not_filled=0)
    for lane in LL["lanes"].values():
        for k in claim:
            claim[k] += int(lane.get(k) or 0)
    res = []
    for p in sorted(glob.glob(str(DATA / "lane_ledgers" / "*.jsonl"))):
        res += [r for r in read_jsonl(p) if r.get("type") == "resolution"]
    res_state = {}
    for r in res:
        res_state[r["state"]] = res_state.get(r["state"], 0) + 1
    stt = lambda r: (r.get("stated") or {})
    st_closed = [r for r in s1 if stt(r).get("state") == "CLOSED"]
    st_notfilled = [r for r in s1 if stt(r).get("state") == "NOT_FILLED"]
    st_open = [r for r in s1 if stt(r).get("state") == "OPEN"]
    st_void = [r for r in s1 if stt(r).get("state") == "VOID" or (r["resolvable"] and not r.get("stated") and r["status"] == "VOID")]
    early = [r for r in st_open if stt(r).get("final_before_window")]
    premature = [r for r in st_open if stt(r).get("resolver_premature_exit")]
    per_lane_backfill = sum(v["entries"] for v in LL["backfill"]["per_lane"].values())
    out.append(dict(
        file="web/public/data/lane_ledgers.json", asof=LL.get("asof"),
        claims=dict(entries=LL["backfill"]["entries"], per_lane_entries_sum=per_lane_backfill, n_frozen=claim["n_frozen"],
                    resolved=claim["n_resolved"], filled=claim["n_filled"], open=claim["n_open"], unresolvable=claim["n_unresolvable"],
                    not_filled=claim["n_not_filled"], void=claim["n_void"]),
        counted=dict(entries=len(s1), no_plan=sum(1 for r in s1 if r["status"] == "NO_PLAN"),
                     resolution_rows=len(res), resolution_states=res_state,
                     stated_rule_closed_by_13nov=len(st_closed), stated_rule_not_filled_by_13nov=len(st_notfilled),
                     stated_rule_open_13nov=len(st_open), stated_rule_void=len(st_void),
                     stopped_but_window_open=len(early), resolver_time_exit_on_short_window=len(premature)),
        mismatches=[m for m in [
            None if claim["n_frozen"] == len(s1) else f'n_frozen {claim["n_frozen"]} vs {len(s1)} entry rows',
            None if per_lane_backfill == LL["backfill"]["entries"] else f'per-lane entries sum {per_lane_backfill} vs total {LL["backfill"]["entries"]}',
            f'the summary is as of {LL.get("asof")} and no resolution row has been added since; by 13 Nov the lane\'s own resolver closes '
            f'{len(st_closed)} calls whose 10-session window is complete and marks {len(st_notfilled)} not filled (fill day passed)',
            f'{len(early)} calls already reached their stop or trail exit but count as open: the ledger books a call only when its whole 10-session window exists',
            f'{len(premature)} calls would be closed by resolve_trade itself if it were called on a short window: X5 ends at the last bar '
            f'it is given, a time exit before the window closes (lane_ledger guards this; any other caller must too)',
            f'n_resolved {claim["n_resolved"]} is the {res_state.get("UNRESOLVABLE", 0)} UNRESOLVABLE rows (no plan): no call has been resolved with a fill or an outcome'
            if claim["n_resolved"] and claim["n_resolved"] == res_state.get("UNRESOLVABLE") and not claim["n_filled"] else None,
            f'{res_state.get("UNRESOLVABLE", 0)} rows are booked UNRESOLVABLE (no entry/stop pair); the summary counts them in n_unresolvable, '
            f'not in n_open; 2026-11-05 rows were booked as of 2026-11-04, before their own session' if res_state.get("UNRESOLVABLE") else None,
        ] if m]))
    # 2. lanes_index vs entries per session
    idx = read_jsonl(DATA / "decisions" / "lanes_index.jsonl")
    per = {}
    for r in s1:
        per[r["first_session"]] = per.get(r["first_session"], 0) + 1
    out.append(dict(file="design/data/decisions/lanes_index.jsonl",
                    claims={r["session"]: r["rows"] for r in idx}, counted=per,
                    mismatches=[f'{r["session"]}: index {r["rows"]} vs {per.get(r["session"], 0)}' for r in idx if r["rows"] != per.get(r["session"], 0)]
                    + ([f'sessions without a frozen file: ' + ", ".join(LL.get("missing_decision_sessions") or [])] if LL.get("missing_decision_sessions") else [])))
    # 3. duplicates: the same stock on the same session in more than one lane
    by_ss = {}
    for r in s1:
        by_ss.setdefault((r["first_session"], r["symbol"]), []).append(r["lane"])
    dup = {k: v for k, v in by_ss.items() if len(v) > 1}
    out.append(dict(file="design/data/lane_ledgers/*.jsonl (repeats)",
                    claims=dict(calls=len(s1)), counted=dict(stock_sessions=len(by_ss), stock_sessions_in_2plus_lanes=len(dup),
                                                              rows_in_repeats=sum(len(v) for v in dup.values()),
                                                              max_lanes_one_stock=max((len(v) for v in dup.values()), default=0)),
                    mismatches=[f'{len(s1)} calls are {len(by_ss)} stock-sessions: {len(dup)} stocks sit in 2 or more lanes on the same session '
                                f'(correlated, not independent)']))
    # 4. the 8 Nov decision rows vs the frozen 9 Nov calls
    s2 = [r for r in rows if r["source"] == "S2"]
    s1_9 = {(r["symbol"]) for r in s1 if r["first_session"] == "2026-11-09"}
    s2_syms = {r["symbol"] for r in s2}
    both = s1_9 & s2_syms
    diff_entry = 0
    s1_9_entry = {}
    for r in s1:
        if r["first_session"] == "2026-11-09":
            s1_9_entry.setdefault(r["symbol"], set()).add(round(float(r["entry"] or 0), 2))
    for r in s2:
        if r["symbol"] in s1_9_entry and r["resolvable"] and round(float(r["entry"]), 2) not in s1_9_entry[r["symbol"]]:
            diff_entry += 1
    out.append(dict(file=S2_FILE, claims=dict(rows=s2meta["rows"], armed=s2meta["armed"]),
                    counted=dict(armed_with_plan=sum(1 for r in s2 if r["resolvable"]), armed_without_plan=s2meta["armed_without_plan"],
                                 stocks=len(s2_syms), stocks_also_frozen_for_9nov=len(both), rows_with_a_different_entry=diff_entry,
                                 marked_stale=sum(1 for r in s2 if r.get("stale"))),
                    mismatches=[f'two plans exist for 9 Nov: the frozen one (8 Nov data unseen) and this one written on the Muhurat evening; '
                                f'{len(both)} stocks are in both, {diff_entry} rows state a different entry',
                                f'every row is marked stale=false although its data is a one-hour special session']))
    # 5. snipe ledger summary
    SS = json.loads((PUB / "snipe_ledger_summary.json").read_text(encoding="utf-8"))
    sl = read_jsonl(DATA / "snipe_ledger.jsonl")
    fresh = [r for r in sl if r.get("fresh")]
    f_scored = [r for r in fresh if r.get("outcome") and not r["outcome"].get("void")]
    f_pend = [r for r in fresh if r.get("outcome") is None]
    f_void = [r for r in fresh if r.get("outcome") and r["outcome"].get("void")]
    all_void = [r for r in sl if r.get("outcome") and r["outcome"].get("void")]
    keyset = {}
    for r in sl:
        k = (r["session"], r["symbol"], r.get("lane") or "LEADER_PULLBACK")
        keyset[k] = keyset.get(k, 0) + 1
    dups = sum(v - 1 for v in keyset.values() if v > 1)
    out.append(dict(file="web/public/data/snipe_ledger_summary.json",
                    claims=dict(records=SS["records"], counted=SS["counted"], pending=SS["pending"], voided=SS["voided"], repeats=SS["repeats"]),
                    counted=dict(records=len(sl), fresh=len(fresh), fresh_scored=len(f_scored), fresh_pending=len(f_pend), fresh_void=len(f_void),
                                 not_fresh=len(sl) - len(fresh), void_all_rows=len(all_void), duplicate_keys=dups,
                                 first_session=min(r["session"] for r in sl), last_session=max(r["session"] for r in sl)),
                    mismatches=[m for m in [
                        None if SS["counted"] == len(f_scored) else f'counted {SS["counted"]} vs {len(f_scored)} fresh scored rows',
                        None if SS["pending"] == len(f_pend) else f'pending {SS["pending"]} vs {len(f_pend)}',
                        None if SS["repeats"] == len(sl) - len(fresh) else f'repeats {SS["repeats"]} vs {len(sl) - len(fresh)} not-fresh rows',
                        f'voided {SS["voided"]} counts fresh rows only; {len(all_void)} void outcomes sit on not-fresh rows' if len(all_void) and SS["voided"] == len(f_void) else None,
                        'rows carry no write time and the CLI has a --backfill replay; the 13 months of rows cannot be shown to predate their outcomes, so they are not counted as saved calls',
                    ] if m]))
    # 6. paper ledgers
    for name in ("paper_ledger", "paper_ledger_asym", "paper_ledger_wave", "paper_ledger_who"):
        d = json.loads((PUB / f"{name}.json").read_text(encoding="utf-8"))
        sm = d.get("summary") or []
        rows_ = d.get("rows") or []
        cl_sig = sum(int(x.get("signals") or 0) for x in sm)
        cl_closed = sum(int(x.get("closed") or 0) for x in sm)
        cl_open = sum(int(x.get("open") or 0) for x in sm)
        st = {}
        for r in rows_:
            st[r.get("status")] = st.get(r.get("status"), 0) + 1
        win = {}
        for r in rows_:
            win[r.get("window", "forward")] = win.get(r.get("window", "forward"), 0) + 1
        mm = []
        if cl_sig != len(rows_):
            mm.append(f"signals {cl_sig} vs {len(rows_)} rows")
        if cl_open != st.get("open", 0):
            mm.append(f"open {cl_open} vs {st.get('open', 0)} rows")
        if win.get("gap"):
            mm.append(f'{win["gap"]} rows are a "gap" window replayed after the outcome (from {d["_meta"].get("gap_from")}); only forward rows are saved calls')
        out.append(dict(file=f"web/public/data/{name}.json", asof=d["_meta"].get("session"),
                        claims=dict(signals=cl_sig, open=cl_open, closed=cl_closed), counted=dict(rows=len(rows_), by_status=st, by_window=win),
                        mismatches=mm + ["no closed trade yet; the store's last session is the ledger's own first or second"]))
    # 7. conviction ledger / score
    CS = json.loads((PUB / "conviction_score.json").read_text(encoding="utf-8"))
    cl = read_jsonl(DATA / "conviction_ledger.jsonl")
    out.append(dict(file="design/data/conviction_ledger.jsonl + web/public/data/conviction_score.json",
                    claims=dict(sessions_logged=CS.get("sessions_logged"), status=CS.get("status")),
                    counted=dict(lines=len(cl), sessions=sorted({x["session"] for x in cl}),
                                 names=sum(len(x.get("focus") or []) + len(x.get("bench") or []) for x in cl)),
                    mismatches=["the 8 Nov list was committed on 10 Nov 20:42 UTC (git 14d3509), after 9 and 11 Nov had traded: written after the outcome, "
                                "so it is not a saved call"]))
    # 8. call_scores.jsonl
    cs = read_jsonl(DATA / "call_scores.jsonl")
    keys = [(r["prev"], r["session"]) for r in cs]
    out.append(dict(file="design/data/call_scores.jsonl",
                    claims=dict(lines=len(cs), triggered_sum=sum(int((r.get("liquid") or {}).get("triggered") or 0) for r in cs),
                                liquid_n_sum=sum(int((r.get("liquid") or {}).get("n") or 0) for r in cs)),
                    counted=dict(lines=len(cs), distinct_days=len(set(keys)), first=min(k[1] for k in keys), last=max(k[1] for k in keys)),
                    mismatches=["only day totals are stored; the market_map_*.html pages they scored are not in this copy, so no single call can be re-scored",
                                "E3 there is a touch fill; the lanes' E3 is a trade-through fill: two rules under one name"]
                    + ([f"{len(keys) - len(set(keys))} repeated day pairs"] if len(keys) != len(set(keys)) else [])))
    # 9. legacy track record (shortlists, not calls)
    TR = json.loads((DATA / "track_record_full.json").read_text(encoding="utf-8"))
    fam_claim = sum(int(v.get("entries") or 0) for v in TR["aggregates"]["by_family"].values())
    fam_count = sum(len(d.get("entries") or []) for d in TR["days"])
    out.append(dict(file="design/data/track_record_full.json", claims=dict(family_entries=fam_claim, days=len(TR["days"]), gaps=len(TR.get("gaps") or []),
                                                                         reconstructed_days=len(TR.get("reconstructed_days") or [])),
                    counted=dict(entries_in_days=fam_count),
                    mismatches=([f"family entries {fam_claim} vs {fam_count} entry rows in days"] if fam_claim != fam_count else [])
                    + ["shortlist rows: close-to-close moves from the list day's close, no stated stop or fill; a watch list measured, not calls"]))
    return out


# ---------------------------------------------------------------- weakness families
def families(rows, c):
    sc = [r for r in rows if r.get("uniform")]
    filled = [r for r in sc if r["uniform"].get("fill") is not None]
    cl = lambda rs: [r["symbol"] for r in rs]
    F = {}
    # (a) data
    def grp(r):
        f = r["flags"]
        if any(x.startswith("made on the Muhurat") for x in f):
            return "Muhurat-session data"
        if any(x.startswith("stale data") for x in f):
            return "stale data (Muhurat session unseen)"
        return "regular data"
    groups = {}
    for r in sc:
        groups.setdefault(grp(r), []).append(r)
    F["data"] = dict(
        question="Were calls made on stale or special-session data, and did those calls do worse?",
        calls_by_data=[dict(group=g, n=len(v), share_pct=r2(100 * len(v) / len(sc)),
                            selection_excess=boot_mean([r["sel"]["xs_avg"] for r in v if fin((r.get("sel") or {}).get("xs_avg"))],
                                                       [r["symbol"] for r in v if fin((r.get("sel") or {}).get("xs_avg"))]),
                            result_r=boot_mean([r["uniform"]["result_r"] for r in v if fin(r["uniform"].get("result_r"))],
                                               [r["symbol"] for r in v if fin(r["uniform"].get("result_r"))]))
                       for g, v in sorted(groups.items())],
        window_includes_muhurat=share(["window includes the Muhurat session" in r["flags"] for r in sc]),
        entry_reached_before_session=share([any(x.startswith("price reached the entry on") for x in r["flags"]) for r in sc if r["source"] == "S1" and r["first_session"] == "2026-11-09"]),
        marked_stale_in_file=sum(1 for r in sc if r.get("stale")))
    # (b) selection
    sel = [r for r in sc if fin((r.get("sel") or {}).get("xs_avg"))]
    seln = [r for r in sc if fin((r.get("sel") or {}).get("xs_band"))]
    per_sess = {}
    for r in sel:
        per_sess.setdefault((r["source"], r["first_session"]), []).append(r)
    F["selection"] = dict(
        question=f"Did the picked stocks beat the average liquid stock bought at the same open and held {HOLD_K} sessions (or to the latest session)?",
        vs_average_stock=boot_mean([r["sel"]["xs_avg"] for r in sel], cl(sel)),
        vs_same_volatility=boot_mean([r["sel"]["xs_band"] for r in seln], cl(seln)),
        beat_average_share=boot_share([r["sel"]["xs_avg"] > 0 for r in sel], cl(sel)),
        by_session=[dict(source=k[0], session=k[1], n=len(v), sessions_held=v[0]["sel"]["k"], pick_mean=r4(np.mean([x["sel"]["pick"] for x in v])),
                         avg_stock=v[0]["sel"]["avg"], excess_mean=r4(np.mean([x["sel"]["xs_avg"] for x in v])))
                    for k, v in sorted(per_sess.items())],
        excess_hist=hist([r["sel"]["xs_avg"] for r in sel], [-100, -10, -5, -2, 0, 2, 5, 10, 1000]),
        unit="percentage points after the 0.40% cost")
    # (c) entry
    e1 = [r for r in sc if r["entry_rule"] in ("E1", "BS_EXPIRY", "LIMIT_EXPIRY") and r["uniform"]["status"] not in ("WAITING", "VOID")]
    gaps = [r for r in filled if fin(r.get("gap_nd"))]
    late = [r for r in sc if fin(r.get("ret20"))]
    F["entry"] = dict(
        question="How far was the realistic fill from the stated entry, how many never filled, and how late in the move did the call come?",
        never_filled=boot_share([r["uniform"]["status"] == "NOT_FILLED" for r in e1], cl(e1)),
        never_filled_by_rule={k: share([r["uniform"]["status"] == "NOT_FILLED" for r in e1 if r["entry_rule"] == k]) for k in ("E1", "BS_EXPIRY", "LIMIT_EXPIRY")},
        gap_nd=boot_mean([r["gap_nd"] for r in gaps], cl(gaps)),
        gap_pct=boot_mean([r["gap_pct"] for r in gaps], cl(gaps)),
        filled_after_gap_half_nd=share([r["gap_nd"] >= 0.5 for r in gaps]),
        filled_after_gap_one_nd=share([r["gap_nd"] >= 1.0 for r in gaps]),
        touch_only_fills=share([bool(r["uniform"].get("touch_only")) for r in filled if r["entry_rule"] in ("E1", "BS_EXPIRY")]),
        gap_nd_hist=hist([r["gap_nd"] for r in gaps], [-100, 0, 0.25, 0.5, 1, 2, 1000]),
        prior_move_5_pct=boot_mean([r["ret5"] for r in sc if fin(r.get("ret5"))], [r["symbol"] for r in sc if fin(r.get("ret5"))]),
        prior_move_20_pct=boot_mean([r["ret20"] for r in late], cl(late)),
        prior_move_20_nd=boot_mean([r["ret20_nd"] for r in late if fin(r.get("ret20_nd"))], [r["symbol"] for r in late if fin(r.get("ret20_nd"))]),
        prior_move_20_vs_avg=boot_mean([r["ret20_vs_avg"] for r in late if fin(r.get("ret20_vs_avg"))],
                                       [r["symbol"] for r in late if fin(r.get("ret20_vs_avg"))]),
        up_20pct_in_20=share([r["ret20"] >= 20 for r in late]),
        prior20_hist=hist([r["ret20"] for r in late], [-1000, -10, 0, 10, 20, 40, 1000]),
        newly_liquid=boot_share([r["liquid_age"] < SEASONED_AT for r in sc], cl(sc)),
        not_in_liquid_list=share([not r["liquid_on_data_date"] for r in sc]),
        liquid_age_hist=hist([r["liquid_age"] for r in sc], [0, 1, 20, 60, 120, 250, 10000]),
        result_newly_vs_seasoned=dict(
            basis="closed calls and calls still running marked at the latest close, together",
            rows_marked=dict(newly=sum(1 for r in filled if r["liquid_age"] < SEASONED_AT and fin(r["uniform"].get("result_r")) and r["uniform"].get("marked")),
                             seasoned=sum(1 for r in filled if r["liquid_age"] >= SEASONED_AT and fin(r["uniform"].get("result_r")) and r["uniform"].get("marked"))),
            newly=boot_mean([r["uniform"]["result_r"] for r in filled if r["liquid_age"] < SEASONED_AT and fin(r["uniform"].get("result_r"))],
                            [r["symbol"] for r in filled if r["liquid_age"] < SEASONED_AT and fin(r["uniform"].get("result_r"))]),
            seasoned=boot_mean([r["uniform"]["result_r"] for r in filled if r["liquid_age"] >= SEASONED_AT and fin(r["uniform"].get("result_r"))],
                               [r["symbol"] for r in filled if r["liquid_age"] >= SEASONED_AT and fin(r["uniform"].get("result_r"))])),
        entry_equals_session_price=share([bool(r.get("entry_equals_session_price")) for r in sc if r["entry_rule"] != "E2"]))
    # the headline measures again, split by how well each call's save time is proven (never pooled in a headline)
    F["by_provenance"] = []
    for g in (PROVEN, STAMP_ONLY):
        gs = [r for r in sc if r.get("provenance_group") == g]
        gg = [r for r in gs if r["uniform"].get("fill") is not None and fin(r.get("gap_nd"))]
        gl = [r for r in gs if fin(r.get("ret20_vs_avg"))]
        gx = [r for r in gs if fin((r.get("sel") or {}).get("xs_avg"))]
        gr = [r for r in gs if r["uniform"].get("fill") is not None and fin(r["uniform"].get("result_r"))]
        F["by_provenance"].append(dict(
            group=g, calls=len(gs), sessions=sorted({f'{r["source"]} {r["first_session"]}' for r in gs}),
            gap_nd=boot_mean([r["gap_nd"] for r in gg], cl(gg)),
            prior_move_20_vs_avg=boot_mean([r["ret20_vs_avg"] for r in gl], cl(gl)),
            vs_average_stock=boot_mean([r["sel"]["xs_avg"] for r in gx], cl(gx)),
            beat_average_share=boot_share([r["sel"]["xs_avg"] > 0 for r in gx], cl(gx)),
            result_r_closed_and_marked=boot_mean([r["uniform"]["result_r"] for r in gr], cl(gr)),
            result_rows_marked=sum(1 for r in gr if r["uniform"].get("marked"))))
    # (d) fill ambiguity
    bib = [r for r in filled if r["uniform"].get("both_in_bar") is not None]
    F["fill"] = dict(
        question="How often did the first decisive bar reach both the stop and the +1R target (order unknown from daily bars; scored stop first)?",
        both_in_bar=boot_share([r["uniform"]["both_in_bar"] for r in bib], cl(bib)),
        decided=len(bib), filled=len([r for r in filled if r["source"] == "S1"]),
        gap_through_stop_at_open=share([r["uniform"].get("exit") == "stop at the open" for r in filled]))
    # (e) follow-through
    ft = [r for r in filled if fin(r["uniform"].get("mfe_nd"))]
    ft10 = [r for r in ft if r["uniform"]["ft_bars"] >= FT_WINDOW]
    nw = [r for r in ft if r["uniform"].get("never_worked") is not None]
    F["follow_through"] = dict(
        question=f"Best gain and worst loss reached, in normal days, within {FT_WINDOW} sessions of the fill; share that fell to the stop before gaining one normal day",
        best_gain_nd=boot_mean([r["uniform"]["mfe_nd"] for r in ft], cl(ft)),
        worst_loss_nd=boot_mean([r["uniform"]["mae_nd"] for r in ft], cl(ft)),
        best_gain_nd_full_window=boot_mean([r["uniform"]["mfe_nd"] for r in ft10], cl(ft10)),
        worst_loss_nd_full_window=boot_mean([r["uniform"]["mae_nd"] for r in ft10], cl(ft10)),
        never_worked=boot_share([r["uniform"]["never_worked"] for r in nw], cl(nw)),
        undecided=len(ft) - len(nw),
        sessions_seen_hist=hist([r["uniform"]["ft_bars"] for r in ft], [1, 2, 4, 6, 8, 10, 11]),
        mfe_hist=hist([r["uniform"]["mfe_nd"] for r in ft], [-100, 0, 0.5, 1, 2, 3, 5, 1000]),
        mae_hist=hist([r["uniform"]["mae_nd"] for r in ft], [-100, 0, 0.5, 1, 2, 3, 5, 1000]))
    # (f) exit
    ex = [r for r in filled if r["source"] == "S1" and fin(r["uniform"].get("xs_pct")) and fin(r["uniform"].get("trail_pct")) and fin(r["uniform"].get("hold_pct"))]
    F["exit"] = dict(
        question="On the same matured calls: the stated exit (X5) against the wide trail (out after a close 3 normal days under the highest close) and against holding to the horizon",
        n=len(ex), judge="too few to judge" if len(ex) < MIN_N else "enough to show",
        stated_pct=boot_mean([r["uniform"]["xs_pct"] for r in ex], cl(ex)),
        wide_trail_pct=boot_mean([r["uniform"]["trail_pct"] for r in ex], cl(ex)),
        hold_pct=boot_mean([r["uniform"]["hold_pct"] for r in ex], cl(ex)),
        trail_minus_stated=boot_mean([r["uniform"]["trail_pct"] - r["uniform"]["xs_pct"] for r in ex], cl(ex)),
        hold_minus_stated=boot_mean([r["uniform"]["hold_pct"] - r["uniform"]["xs_pct"] for r in ex], cl(ex)),
        by_horizon=[dict(horizon=h, n=len([r for r in ex if r["horizon"] == h]),
                         stated=r4(np.mean([r["uniform"]["xs_pct"] for r in ex if r["horizon"] == h])),
                         wide_trail=r4(np.mean([r["uniform"]["trail_pct"] for r in ex if r["horizon"] == h])),
                         hold=r4(np.mean([r["uniform"]["hold_pct"] for r in ex if r["horizon"] == h])))
                    for h in sorted({r["horizon"] for r in ex})],
        exits=_count([r["uniform"]["exit"] for r in ex]),
        trail_differs_from_hold=sum(1 for r in ex if abs(r["uniform"]["trail_pct"] - r["uniform"]["hold_pct"]) > 1e-9),
        horizons_not_matured=sorted({int(r["horizon"]) for r in filled if r["source"] == "S1"} - {int(r["horizon"]) for r in ex}))
    return F


def _count(xs):
    d = {}
    for x in xs:
        d[str(x)] = d.get(str(x), 0) + 1
    return dict(sorted(d.items()))


def leaks(rows, F):
    s1 = [r for r in rows if r["source"] == "S1"]
    s2 = [r for r in rows if r["source"] == "S2" and r["resolvable"]]
    per_sess = _count([r["first_session"] for r in s1])
    risk_pct = [100 * r["risk_rs"] / CAPITAL_RS for r in s2 if fin(r.get("risk_rs")) and r["risk_rs"] > 0]
    return dict(
        late_entries=dict(link=("supported for the tool's calls, not the owner's trades (none recorded)"
                                if ((F["entry"]["prior_move_20_vs_avg"] or {}).get("lo90") or -1) > 0 or
                                ((F["entry"]["gap_nd"] or {}).get("lo90") or -1) > 0 else "not shown"),
                          evidence=dict(prior_move_20_pct=F["entry"]["prior_move_20_pct"], prior_move_20_vs_avg=F["entry"]["prior_move_20_vs_avg"], up_20pct_in_20=F["entry"]["up_20pct_in_20"],
                                        gap_nd=F["entry"]["gap_nd"], newly_liquid=F["entry"]["newly_liquid"])),
        late_exits=dict(link=("not shown: on the matured short-horizon calls the stated exit left a little against holding (an early-exit cost), "
                              "and that range crosses zero" if F["exit"]["n"] >= MIN_N else "too few to judge"),
                        evidence=dict(n=F["exit"]["n"], hold_minus_stated=F["exit"]["hold_minus_stated"], trail_minus_stated=F["exit"]["trail_minus_stated"])),
        micro_size=dict(link="not testable: the frozen calls are attention-only with size 0; the few sized Muhurat plans are small by design (2% x 0.125)",
                        evidence=dict(s1_size_zero=share([not r.get("size_mult") for r in s1]),
                                      s2_risk_pct_of_capital_median=r4(float(np.median(risk_pct))) if risk_pct else None,
                                      s2_with_risk=len(risk_pct), s2_size_none=sum(1 for r in s2 if r.get("sizing") == "NONE"),
                                      s2_risk_under_half_pct=share([x < 0.5 for x in risk_pct]))),
        over_trading=dict(link="not testable as trades (no record of trades taken); the tool's call volume is high",
                          evidence=dict(calls_per_session=per_sess, s2_calls_one_evening=len(s2), s2_stocks=len({r["symbol"] for r in s2}))))


# ---------------------------------------------------------------- outputs
def compact(r):
    u = r.get("uniform") or {}
    st = r.get("stated") or {}
    sel = r.get("sel") or {}
    return [r["id"], r["source"], r["lane"], r["symbol"], r.get("data_date"), r.get("first_session"), r.get("entry_rule"), r4(r.get("entry")),
            r4(r.get("stop")), r.get("horizon"), r.get("status"), r4(u.get("fill")), u.get("fill_date"), u.get("exit"), u.get("exit_date"),
            r4(u.get("result_pct")), r4(u.get("result_r")), bool(u.get("marked")), st.get("state"), st.get("netR"), r4(sel.get("xs_avg")),
            r.get("liquid_age"), r.get("gap_nd"), r.get("ret20"), r4(u.get("mfe_nd")), r4(u.get("mae_nd")), u.get("never_worked"),
            u.get("both_in_bar"), r4(u.get("trail_pct")), r4(u.get("hold_pct")), "|".join(r.get("flags") or [])]


COMPACT_COLS = ["id", "source", "lane", "symbol", "data_date", "first_session", "entry_rule", "entry", "stop", "horizon", "status", "fill",
                "fill_date", "exit", "exit_date", "result_pct", "result_r", "marked_to_latest", "stated_state", "stated_netR", "excess_vs_avg",
                "liquid_age", "gap_nd", "prior20_pct", "mfe_nd", "mae_nd", "never_worked", "both_in_bar", "wide_trail_pct", "hold_pct", "flags"]

ENTRY_WORDS = {"LIMIT_EXPIRY": "buy limit at the entry, working from the next session to the stated expiry; filled when the price trades through it, at the entry or the open if lower",
               "E1": "buy-stop at the entry, working on the call's session only; filled if the high reaches it, at the entry or the open if higher",
               "E2": "buy at the call's session open",
               "BS_EXPIRY": "buy-stop at the entry, working from the next session to the stated expiry; filled at the entry or the open if higher"}
EXIT_WORDS = {"X5": "half at +1R, the rest trails the prior day's low (never under entry after +1R); stop first",
              "STOP_OR_EXPIRY_CLOSE": "the plan's exit is text and untested; scored as stop, else the close of the expiry session"}


def payload(rows, F, L, meta):
    pool = [r for r in rows if r["resolvable"] and r.get("uniform")]
    # recent calls: the latest RECENT_SESSIONS call sessions, most recent first, up to RECENT_PER_SESSION each. A session with frozen lane
    # calls and Muhurat-evening plans (9 Nov) shows half of each, so the list is not made of special-session plans only. Inside a source:
    # the tool's own attention rank where it has one (the plans), else a fixed spread ordered by a hash of the call id (not best or worst).
    def _order(r):
        return (r.get("attention_rank") or 10 ** 6, hashlib.sha256(r["id"].encode("utf-8")).hexdigest())
    sessions = sorted({r["first_session"] for r in pool if r.get("first_session")}, reverse=True)[:RECENT_SESSIONS]
    chosen = []
    for sess in sessions:
        srcs = sorted({r["source"] for r in pool if r["first_session"] == sess})
        per = RECENT_PER_SESSION // len(srcs)
        for src in srcs:
            chosen += sorted([r for r in pool if r["first_session"] == sess and r["source"] == src], key=_order)[:per]
    recent = []
    for r in chosen:
        u = r["uniform"]
        sel = r.get("sel") or {}
        risk = (u["fill"] - r["stop"]) if u.get("fill") else (r["entry"] - r["stop"])
        recent.append(dict(
            id=r["id"], symbol=r["symbol"], lane=r["lane"], setup=r.get("setup"), teacher=r.get("teacher"),
            provenance=dict(source=r["source"], file=r["file"], builder=r["builder"], rule_id=r["rule_id"], data_date=r["data_date"],
                            made_at=r["made_at"], first_session=r["first_session"], group=r.get("provenance_group")),
            plan=dict(entry_rule=ENTRY_WORDS.get(r["entry_rule"]), entry=r4(r["entry"]), stop=r4(r["stop"]),
                      target=r4(r["entry"] + (r["entry"] - r["stop"])) if r["exit_rule"] == "X5" else None,
                      exit=EXIT_WORDS.get(r["exit_rule"]), horizon_sessions=r.get("horizon"), expiry=r.get("expiry")),
            fill=dict(status=u["status"], price=r4(u.get("fill")), date=u.get("fill_date"), gap_pct=r2(r.get("gap_pct")), gap_normal_days=r2(r.get("gap_nd"))),
            status=u["status"],
            result=dict(pct_of_entry=r2(u.get("result_pct")), per_rupee_risked=r2(u.get("result_r")), exit=u.get("exit"), exit_date=u.get("exit_date"),
                        basis="marked at the latest close" if u.get("marked") else ("closed" if u["status"] == "CLOSED" else None),
                        risk_per_share=r2(risk)),
            same_day_average_stock=dict(sessions=sel.get("k"), pick_pct=r2(sel.get("pick")), average_stock_pct=r2(sel.get("avg")),
                                        same_volatility_pct=r2(sel.get("band_avg"))),
            liquid_age=r.get("liquid_age"),
            flags=dict(special_session=any("Muhurat" in x for x in r["flags"]), stale_data=any(x.startswith("stale data") for x in r["flags"]),
                       never_filled=u["status"] == "NOT_FILLED", both_in_bar=bool(u.get("both_in_bar")), newly_liquid=r.get("liquid_age", 99) < SEASONED_AT),
            notes=r["flags"]))
    blocks = dict(
        data=dict(series=[dict(group=g["group"], calls=g["n"], share_pct=g["share_pct"],
                               excess_mean=(g["selection_excess"] or {}).get("mean"), excess_lo90=(g["selection_excess"] or {}).get("lo90"),
                               excess_hi90=(g["selection_excess"] or {}).get("hi90")) for g in F["data"]["calls_by_data"]],
                  window_includes_muhurat=F["data"]["window_includes_muhurat"]),
        selection=dict(by_session=F["selection"]["by_session"], excess_hist=F["selection"]["excess_hist"],
                       vs_average_stock=F["selection"]["vs_average_stock"], vs_same_volatility=F["selection"]["vs_same_volatility"],
                       beat_average_share=F["selection"]["beat_average_share"]),
        entry=dict(gap_nd_hist=F["entry"]["gap_nd_hist"], never_filled=F["entry"]["never_filled"], gap_nd=F["entry"]["gap_nd"],
                   filled_after_gap_one_nd=F["entry"]["filled_after_gap_one_nd"], prior20_hist=F["entry"]["prior20_hist"],
                   liquid_age_hist=F["entry"]["liquid_age_hist"], newly_liquid=F["entry"]["newly_liquid"]),
        fill=dict(both_in_bar=F["fill"]["both_in_bar"], gap_through_stop_at_open=F["fill"]["gap_through_stop_at_open"]),
        follow_through=dict(mfe_hist=F["follow_through"]["mfe_hist"], mae_hist=F["follow_through"]["mae_hist"],
                            best_gain_nd=F["follow_through"]["best_gain_nd"], worst_loss_nd=F["follow_through"]["worst_loss_nd"],
                            never_worked=F["follow_through"]["never_worked"], sessions_seen_hist=F["follow_through"]["sessions_seen_hist"]),
        exit=dict(n=F["exit"]["n"], paired=[dict(rule="stated (X5)", pct=(F["exit"]["stated_pct"] or {}).get("mean")),
                                            dict(rule="wide trail", pct=(F["exit"]["wide_trail_pct"] or {}).get("mean")),
                                            dict(rule="hold to horizon", pct=(F["exit"]["hold_pct"] or {}).get("mean"))],
                  by_horizon=F["exit"]["by_horizon"], judge=F["exit"]["judge"]))
    return dict(_meta=meta, recent_calls=recent, summary=blocks,
                counts=dict(calls_total=len(rows), calls_with_plan=len(pool), by_status=_count([r["status"] for r in rows]),
                            by_source=_count([r["source"] for r in rows]),
                            by_provenance=_count([r.get("provenance_group") for r in rows if r["resolvable"]]),
                            closed_under_lane_rule=sum(1 for r in rows if (r.get("stated") or {}).get("state") == "CLOSED"),
                            marked_at_latest_close=sum(1 for r in rows if (r.get("uniform") or {}).get("marked"))))


def build(P=None, AGE=None, U=None):
    import panel_fixed
    import liquid_age
    if P is None:
        P = panel_fixed.load_panel()
    if U is None:
        U = liquid_age.liquid_list(P)
    if AGE is None:
        AGE = liquid_age.liquid_age(U)
    c = make_ctx(P, AGE, U)
    s1 = load_s1()
    s2, s2meta = load_s2()
    rows = evaluate(s1 + s2, c)
    F = families(rows, c)
    L = leaks(rows, F)
    R = reconcile(rows, s2meta, c)
    files_in_store = len(glob.glob(os.path.join(os.environ.get("BHAV", ""), "*.csv")))
    meta = dict(
        built_by="web/tools/build_track_record.py", price_loader="web/tools/panel_fixed.load_panel", liquid_age="web/tools/liquid_age.py",
        latest_price_session=c.dates[-1], first_price_session=c.dates[0], price_sessions=len(c.dates),
        sessions_after_30_oct=[d for d in c.dates if d >= "2026-10-30"],
        no_session_on=["2026-11-10 (the file named for 10 Nov carries 9 Nov's date inside and is read once, as 9 Nov)"],
        muhurat_session=MUHURAT,
        provenance_groups=PROVENANCE_EVIDENCE,
        recent_calls_rule=(f"the latest {RECENT_SESSIONS} call sessions, most recent first, up to {RECENT_PER_SESSION} calls each; a session with "
                           "both frozen lane calls and Muhurat-evening plans shows half of each; inside a source the tool's attention rank, else a "
                           "fixed spread by a hash of the call id"),
        sources=dict(S1="frozen lane calls: design/data/lane_ledgers/*.jsonl, stamped frozen before each session's 09:15 IST open (frozen_at, sha256 in "
                        "lanes_index.jsonl); first committed in the snapshot cda4ada of 8 Nov 19:55 IST, so git shows the save time for 9 Nov only",
                     S2="ARMED plans in design/data/decisions/2026-11-08.jsonl, written on the Muhurat evening for 9 Nov (git 37c0be6, 8 Nov 22:37 IST)"),
        uniform_rule=("Each call is scored the same way: the entry as the call states it (buy-stop at the entry on the call's session, or the session's "
                      "open), 0.40% taken off every trade for costs, the stop checked first when one day reaches both the stop and the target, a gap "
                      "through the stop sold at the open, the lane's exit (half at +1R, the rest trailed under the prior day's low), and the horizon the "
                      "call states. A call still running is marked at the latest close and says so."),
        stated_rule="the lane's own resolver, web/tools/snipe_ledger.resolve_trade, with its own liquidity-tier costs (S1 only)",
        what_this_is_not=["not a backtest: these are the calls the tool saved for each session, before it (shown by git for 9 Nov; per the files' own stamps for 2 and 5 Nov)",
                          "not a judgement of the tool's calls: there are only three call days (2, 5 and 9 Nov), calls on one day move together, "
                          "so every range understates the uncertainty; a small early sample",
                          "the 2 and 5 Nov calls are frozen per their files' own stamps only; git shows the save time of the 9 Nov calls alone",
                          f"scored to the latest price session, {c.dates[-1]}; most calls are still running and are marked, not closed",
                          "every frozen lane call was attention-only (size 0): no money was at stake"],
        min_n=MIN_N, bootstrap=f"{BOOT} resamples of whole stocks (all calls on one stock move together), seed {SEED}, 90% range",
        normal_day="the stock's average daily range over the 20 sessions up to the data date",
        bhav_files=files_in_store,
        constants=dict(cost_pct=COST_PCT, follow_through_sessions=FT_WINDOW, selection_hold_sessions=HOLD_K, seasoned_at=SEASONED_AT,
                       min_n=MIN_N, wide_trail_normal_days=3, ledger_window_sessions=10, capital_rs=CAPITAL_RS,
                       recent_per_session=RECENT_PER_SESSION, recent_sessions=RECENT_SESSIONS,
                       big_gap_normal_days=[0.5, 1.0], prior_move_big_pct=20))
    pub = payload(rows, F, L, meta)
    audit = dict(_meta=meta, sources=source_table(rows, s2meta), reconciliation=R, families=F, leaks=L,
                 counts=pub["counts"], calls_cols=COMPACT_COLS, calls=[compact(r) for r in rows])
    return pub, audit, rows


def source_table(rows, s2meta):
    s1 = [r for r in rows if r["source"] == "S1"]
    s2 = [r for r in rows if r["source"] == "S2"]
    return [
        dict(source="S1 frozen lane calls", file="design/data/lane_ledgers/*.jsonl", real_saved_call=True, rows=len(s1),
             with_plan=sum(1 for r in s1 if r["resolvable"]), sessions=sorted({r["first_session"] for r in s1}),
             why="dated, entry and stop stated, stamped frozen before the session (frozen_at; replay false in the index and the frozen files); "
                 "git shows the save time only for 9 Nov (snapshot cda4ada, 8 Nov): 2 and 5 Nov rest on the files' own stamps",
             by_provenance=_count([r.get("provenance_group") for r in s1 if r["resolvable"]]),
             by_session_with_plan=_count([r["first_session"] for r in s1 if r["resolvable"]])),
        dict(source="S2 Muhurat-evening plans", file=S2_FILE, real_saved_call=True, rows=len(s2), with_plan=sum(1 for r in s2 if r["resolvable"]),
             sessions=["2026-11-09"], why="dated, entry and stop stated, committed and pushed 8 Nov 22:37 IST, before the 9 Nov open; exit is text and untested; "
                                         "28 are buy limits at a pivot (scored as limits), 4 state a past close as the entry (scored as buy-stops)",
             by_provenance=_count([r.get("provenance_group") for r in s2 if r["resolvable"]])),
        dict(source="decisions 30 Oct, 4 Nov, 6 Nov", file="design/data/decisions/*.jsonl", real_saved_call=False, rows=None,
             why="the rows S1 froze; counting them again would double the calls"),
        dict(source="decisions 3 Nov", file="design/data/decisions/2026-11-03.jsonl", real_saved_call=False, rows=None,
             why="no freeze record and first committed on 8 Nov, after its sessions traded: write time unverifiable"),
        dict(source="snipe ledger", file="design/data/snipe_ledger.jsonl", real_saved_call=False, rows=None,
             why="13 months of rows without a write time; the CLI replays history (--backfill): not shown to predate outcomes"),
        dict(source="paper ledgers (4)", file="web/public/data/paper_ledger*.json", real_saved_call=True, rows=None,
             why="forward rows from 12-13 Nov are saved calls but none has closed; gap-window rows are replays; not scored here"),
        dict(source="conviction ledger 8 Nov", file="design/data/conviction_ledger.jsonl", real_saved_call=False, rows=None,
             why="committed 10 Nov 20:42 UTC, after two of its sessions traded"),
        dict(source="legacy track record", file="design/data/track_record_full.json", real_saved_call=False, rows=None,
             why="shortlists measured close to close; no stop, no fill"),
        dict(source="call scores Sept-Oct", file="design/data/call_scores.jsonl", real_saved_call=False, rows=None,
             why="day totals only; the scored pages are not in this copy"),
        dict(source="teachers / conviction lists / stalk list", file="web/public/data/teachers.json, conviction.json, design/data/stalk_ledger.jsonl", real_saved_call=False, rows=None,
             why="watch lists: the teacher setups reach the record only through S1; the stalk list has names and scores, no entry or stop"),
    ]


def dumps(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=_default)


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, float):
        return None if not math.isfinite(o) else round(o, 4)
    if isinstance(o, np.floating):
        return None if not np.isfinite(o) else round(float(o), 4)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main():
    pub, audit, _ = build()
    OUT_PUB.write_text(dumps(clean(pub)) + "\n", encoding="utf-8")
    OUT_AUDIT.write_text(dumps(clean(audit)) + "\n", encoding="utf-8")
    print(f"wrote {rel(OUT_PUB)} ({OUT_PUB.stat().st_size} bytes) and {rel(OUT_AUDIT)} ({OUT_AUDIT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
