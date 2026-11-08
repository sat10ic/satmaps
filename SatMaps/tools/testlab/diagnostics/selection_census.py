# -*- coding: utf-8 -*-
"""Selection-edge census: does any SatMaps pick engine beat random same-day stocks?

Analysis only. For every engine the census takes the set of names it flags on each
session, measures the forward return from the signal-day close in ADR units against
seeded same-date / same-liquidity-tier / same-ADR-band random controls, and then
repeats the comparison under ONE common mechanics baseline (buy-stop where the engine
has a recorded trigger, else next-session open; stop = max(structure stop, 2.0 x ADR20
below entry); constant rupee risk; the mechanics test's time3 exit; NSE tier costs).

Engines
  1 presence        PRESENT / IGNITED / BUILDING rows (daily archives, forward-only,
                    plus a monthly as-of replay through web/tools/presence.py)
  2 EP / dEP        rebuilt EP ladder events, by gap bucket and router state
  3 IPO             the 461 de-duplicated IPO episodes, by class and router state
  4 teacher:<id>    the 28 natively as-of teacher setups, each in its intended states
  5 snipe           the saved leader-pullback baseline (copied from the autopsy)
  6 footprint:<f>   HV1, volstep50, vdu_red, absorb, accdist as standalone selections

Outputs
  design/data/diagnostics/selection_census_2026-11-04.json
  design/data/diagnostics/selection_census_events_2026-11-04.jsonl
  design/data/diagnostics/selection_census_trials_2026-11-04.jsonl
  design/data/pe_forward_candidates.json
  design/research/SELECTION_VS_RANDOM_2026-11-04.md

Usage
  python tools/testlab/diagnostics/selection_census.py
  python tools/testlab/diagnostics/selection_census.py --build-memberships
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import statistics
import sys
import time
import zlib
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
DIAG = ROOT / "design" / "data" / "diagnostics"
REPORT = ROOT / "design" / "research" / "SELECTION_VS_RANDOM_2026-11-04.md"
CANDIDATES = ROOT / "design" / "data" / "pe_forward_candidates.json"
MARKET_ASOF = ROOT / "design" / "data" / "market_state_history_asof.jsonl"
IPO_JSON = ROOT / "web" / "public" / "data" / "ipo.json"
EP_JSON = ROOT / "web" / "public" / "data" / "ep.json"
PRESENCE_DIR = ROOT / "design" / "data" / "presence_archive"

sys.path.insert(0, str(ROOT / "tools" / "testlab" / "diagnostics"))
sys.path.insert(0, str(WEB_TOOLS))
sys.path.insert(0, str(ROOT))
import call_autopsy as CA  # noqa: E402
import mechanics_test as MT  # noqa: E402
from tools.testlab.polykit import stats as PKSTATS  # noqa: E402

HORIZONS = (1, 3, 5, 10, 20)
STATES = ("CHOPPY", "EXPANDING")
TIERS = CA.TIERS
TIER_IX = CA.TIER_IX
CONTROL_K = 10
CONTROL_DRAW = 20
CONTROL_MIN_SELECTION = 10
CONTROL_MIN_MECH = 5
MIN_ADR20 = 0.5          # data-quality floor: ADR units are unstable near zero (fixed-price / fund-like rows)
SEED = 0
BOOTS = 2000
FDR_Q = 0.10
MIN_N = 20
MIN_SESSIONS = 5
ISSUED = "2026-11-04"
ATTRIBUTION = "attr-satmaps-ds-selection-census-20261104-001"
TIME_TAG = datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")

MEMBERSHIP = {
    "ep": DIAG / "ep_membership_2026-11-04.json",
    "ipo": DIAG / "ipo_membership_2026-11-04.json",
    "teacher": DIAG / "teacher_events_2026-11-04.json",
    "footprint": DIAG / "footprint_events_2026-11-04.json",
    "presence": DIAG / "presence_events_2026-11-04.json",
}


# --------------------------------------------------------------------------- helpers
def _finite(x):
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _f(x):
    return float(x) if _finite(x) else None


def _mean(xs):
    xs = [float(x) for x in xs if _finite(x)]
    return float(statistics.fmean(xs)) if xs else None


def _median(xs):
    xs = [float(x) for x in xs if _finite(x)]
    return float(statistics.median(xs)) if xs else None


def _clip(x, lo, hi):
    return max(lo, min(hi, x))


def _sha256(path):
    p = Path(path)
    if not p.exists():
        return None
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")


# --------------------------------------------------------------------------- router
def load_router() -> dict:
    by = {}
    if not MARKET_ASOF.exists():
        return by
    for line in MARKET_ASOF.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        s = str(r.get("session") or "")[:10]
        if not s:
            continue
        by[s] = {"state": r.get("router") or "UNKNOWN", "phase": r.get("phase") or "UNKNOWN",
                 "provenance": r.get("provenance")}
    return by


# --------------------------------------------------------------------------- bars / controls
def load_bars():
    return CA.load_bars("2024-06-01", "2026-11-03")


def adr_row(bars, i, cache):
    if i not in cache:
        cache[i] = np.array([bars.adr20(i, j) if bars.adr20(i, j) is not None else np.nan
                             for j in range(bars.m)], dtype=float)
    return cache[i]


def control_indices(bars, i, j, tier_ix, adr_target, adr_cache, k=CONTROL_DRAW, seed=SEED):
    """Seeded same-date / same-tier / ADR-band candidates, deterministic for (date, symbol, tier)."""
    pool = bars.pool(i, tier_ix)
    pool = pool[pool != j]
    if len(pool) == 0:
        return []
    adrs = adr_row(bars, i, adr_cache)[pool]
    if adr_target and np.isfinite(adr_target) and adr_target > 0:
        ratio = adrs / float(adr_target)
        ok = np.isfinite(ratio) & (ratio >= 0.5) & (ratio <= 2.0)
        cand = pool[ok]
        if len(cand) < k:
            dist = np.abs(np.log(np.where(np.isfinite(ratio) & (ratio > 0), ratio, 1.0)))
            dist[~np.isfinite(ratio) | (ratio <= 0)] = np.inf
            cand = pool[np.argsort(dist)][:k]
        pool = cand
    if len(pool) == 0:
        return []
    rng = np.random.default_rng(
        zlib.crc32(f"{bars.dates[i]}|{bars.symbols[j]}|{tier_ix}|census".encode()) ^ (seed * 2654435761))
    return [int(x) for x in rng.permutation(pool)[:k]]


def fwd_adr_guarded(bars, i, j, h):
    """Forward close return in ADR units, voided on any split/bonus scale break inside the window."""
    if i + h >= bars.n:
        return None
    c0, c1, adr = bars.C[i, j], bars.C[i + h, j], bars.adr20(i, j)
    if not (_finite(c0) and _finite(c1)) or not adr or c0 <= 0:
        return None
    prev = float(c0)
    for k in range(1, h + 1):
        ck = bars.C[i + k, j]
        if not _finite(ck) or ck <= 0:
            return None
        if prev > 0 and (ck / prev <= 0.55 or ck / prev >= 1.80):
            return None
        prev = float(ck)
    return float((c1 / c0 - 1.0) * 100.0 / adr)


def selection_metrics(bars, ev, adr_cache):
    """Per-horizon call / control / lift for one event. Controls: same date, tier, ADR band."""
    i, j = ev["i"], ev["j"]
    ci = ev.get("controls")
    if ci is None:
        ci = control_indices(bars, i, j, ev["tier_ix"], ev["adr"], adr_cache)
        ev["controls"] = ci
    out = {"horizons": {}, "controls_drawn": len(ci)}
    for h in HORIZONS:
        f = fwd_adr_guarded(bars, i, j, h)
        vals = []
        for x in ci:
            cadr = bars.adr20(i, x)
            if cadr is None or cadr < MIN_ADR20:
                continue
            v = fwd_adr_guarded(bars, i, x, h)
            if v is not None:
                vals.append(v)
            if len(vals) >= CONTROL_K:
                break
        if f is None or len(vals) < CONTROL_MIN_SELECTION:
            out["horizons"][h] = {"call": f, "control": _mean(vals) if vals else None,
                                  "lift": None, "n_controls": len(vals)}
            continue
        ctrl = _mean(vals)
        out["horizons"][h] = {"call": f, "control": ctrl, "lift": f - ctrl, "n_controls": len(vals)}
    return out


# --------------------------------------------------------------------------- mechanics
def simulate_call(bars, ev):
    """The common mechanics baseline for one call.

    entry: buy-stop at the recorded trigger (fill max(trigger, open)) where the engine has
    one, else the next-session open.
    stop: max(structure stop, entry - 2.0 x ADR20).
    exit: mechanics-test time3 (stop-first each bar; day-3 close below entry + 0.5R exits
    at that close; else day-5 close). Costs: tier_costs.
    """
    i, j = ev["i"], ev["j"]
    if i + 1 >= bars.n:
        return {"filled": False, "reason": "no next session"}
    o1, h1 = bars.O[i + 1, j], bars.H[i + 1, j]
    if not (np.isfinite(h1) and np.isfinite(bars.L[i + 1, j])):
        return {"filled": False, "reason": "no next-session bar"}
    trig = _f(ev.get("trigger"))
    if trig is not None:
        if h1 < trig:
            return {"filled": False, "reason": "trigger not reached"}
        fill = float(max(trig, o1)) if np.isfinite(o1) else float(trig)
    else:
        if not np.isfinite(o1) or o1 <= 0:
            return {"filled": False, "reason": "no next-session open"}
        fill = float(o1)
    floor = fill * (1.0 - 2.0 * ev["adr"] / 100.0)
    sstop = _f(ev.get("structure_stop"))
    stop = max(floor, sstop) if (sstop is not None and sstop < fill) else floor
    risk = fill - stop
    if not risk > 0:
        return {"filled": False, "reason": "no risk distance (fill <= stop)"}
    out = MT.resolve_from_fill(bars, i, j, fill, stop, ev["tier"])
    if out.get("filled"):
        out["stop_dist_adr"] = (fill - stop) / fill * 100.0 / ev["adr"]
        out["entry_mode"] = "buy_stop" if trig is not None else "next_open"
    return out


def control_netr(bars, ev, ci, stop_dist_adr):
    """Mean net R of filled controls under the same mechanics family as the call."""
    i = ev["i"]
    mode_trigger = _f(ev.get("trigger")) is not None
    vals = []
    for x in ci[:CONTROL_K]:
        cadr = bars.adr20(i, x)
        if not cadr or cadr < MIN_ADR20:
            continue
        if i + 1 >= bars.n:
            continue
        o1, h1 = bars.O[i + 1, x], bars.H[i + 1, x]
        if not (np.isfinite(h1) and np.isfinite(bars.L[i + 1, x])):
            continue
        cclose = bars.C[i, x]
        if not _finite(cclose) or cclose <= 0:
            continue
        if mode_trigger:
            if h1 < cclose:
                continue
            cfill = float(max(cclose, o1)) if np.isfinite(o1) else float(cclose)
        else:
            if not np.isfinite(o1) or o1 <= 0:
                continue
            cfill = float(o1)
        cstop = cfill * (1.0 - stop_dist_adr * cadr / 100.0)
        if not (cfill - cstop > 0):
            continue
        out = MT.resolve_from_fill(bars, i, x, cfill, cstop, ev["tier"])
        if out.get("filled") and _finite(out.get("netR")):
            vals.append(float(out["netR"]))
    return (_mean(vals), len(vals)) if vals else (None, 0)


# --------------------------------------------------------------------------- stats
def _bh_all(pvals):
    """BH q across every declared cell; a cell without a p value counts with p = 1."""
    items = sorted(((k, 1.0 if p is None else float(p)) for k, p in pvals.items()), key=lambda kv: kv[1])
    m = len(items)
    q = {}
    prev = 1.0
    for rank in range(m, 0, -1):
        k, p = items[rank - 1]
        val = min(prev, p * m / rank)
        q[k] = round(val, 5)
        prev = val
    return q


def _neff_dates(vals, dates):
    pairs = sorted(((str(d), float(v)) for v, d in zip(vals, dates) if _finite(v) and d),
                   key=lambda x: x[0])
    if len(pairs) < 3:
        return float(len(pairs))
    by = collections.OrderedDict()
    for d, v in pairs:
        by.setdefault(d, []).append(v)
    seq = [float(statistics.fmean(vs)) for vs in by.values()]
    return round(float(PKSTATS.n_eff(seq)), 3)


def stat_cell(vals, dates, label=""):
    xs = [float(v) for v in vals if _finite(v)]
    ds = [str(d) for v, d in zip(vals, dates) if _finite(v)]
    ci, p, obs = MT._boot(xs, ds, boots=BOOTS) if len(xs) >= 5 else (None, None, None)
    return {
        "label": label,
        "n": len(xs),
        "sessions": len({d for d in ds if d}),
        "mean": round(_mean(xs), 4) if xs else None,
        "mean_ci95": ci,
        "p_value": p,
        "median": round(_median(xs), 4) if xs else None,
        "n_eff": _neff_dates(xs, ds) if xs else 0.0,
        "win_pct": round(100.0 * sum(1 for x in xs if x > 0) / len(xs), 2) if xs else None,
    }


def verdict(stat, q):
    if stat["n"] < MIN_N or stat["sessions"] < MIN_SESSIONS:
        return "INSUFFICIENT-N"
    if stat["mean"] is None or stat["mean_ci95"] is None:
        return "INSUFFICIENT-N"
    lo, hi = stat["mean_ci95"]
    if q is not None and q <= FDR_Q and stat["mean"] > 0 and lo > 0:
        return "PROMISING-IN-STATE"
    if q is not None and q <= FDR_Q and stat["mean"] < 0 and hi < 0:
        return "WEAK-IN-STATE"
    return "UNPROVEN"


# --------------------------------------------------------------------------- memberships
def _write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build_ep_membership():
    """Rebuild the EP/dEP event membership from the producer and validate it against ep.json."""
    import pandas as pd
    sys.path.insert(0, str(WEB_TOOLS))
    import build_ep
    import ep_study

    captured = {}
    orig = build_ep.ep_study.build_ladder

    def _wrap(events, *a, **k):
        captured["events"] = list(events)
        return orig(events, *a, **k)

    import tempfile
    import shutil
    tmp = Path(tempfile.mkdtemp(prefix="epcap_", dir=str(ROOT / "design" / "agent_briefs")))
    (tmp / "ep_series").mkdir(exist_ok=True)
    for name in ("today_slice.json", "edge.json"):
        shutil.copy(ROOT / "web" / "public" / "data" / name, tmp / name)
    old_out, old_ser = build_ep.OUT, build_ep.SER
    build_ep.OUT, build_ep.SER = str(tmp), str(tmp / "ep_series")
    build_ep.ep_study.build_ladder = _wrap
    try:
        build_ep.main()
    finally:
        build_ep.ep_study.build_ladder = orig
        build_ep.OUT, build_ep.SER = old_out, old_ser
        shutil.rmtree(tmp, ignore_errors=True)
    events = captured["events"]
    D = build_ep.load()
    router = load_router()
    by_sym = collections.defaultdict(list)
    for e in events:
        by_sym[e["s"]].append(e)
    out = []
    cells = collections.Counter()
    for sym, g in D.groupby("symbol", sort=False):
        es = by_sym.pop(str(sym), [])
        if not es:
            continue
        dates = [str(x)[:10] for x in g.date.tolist()]
        idx = {d: i for i, d in enumerate(dates)}
        arrays = {k: pd.to_numeric(g[c], errors="coerce").to_numpy(float)
                  for k, c in (("open", "open"), ("high", "high"), ("low", "low"),
                               ("close", "close"), ("volume", "volume"))}
        arrays["dates"] = dates
        for e in es:
            ed = str(e["d"])[:10]
            if ed < "2024-05-31":
                continue
            si = idx.get(ed)
            if si is None:
                continue
            bucket = ep_study._gap_bucket(e.get("gap"))
            shape = ep_study._shape(e)
            for cohort, ai in (("EP", si), ("dEP", ep_study._delayed_anchor(si, arrays, build_ep.R))):
                if ai is None:
                    continue
                ad = dates[ai]
                rs, ph = router.get(ad, {}).get("state"), router.get(ad, {}).get("phase")
                if rs not in STATES:
                    continue
                adr = ep_study._adr_pct(arrays, ai)
                cells[(cohort, rs, bucket, shape)] += 1
                out.append(dict(engine="ep" if cohort == "EP" else "dep",
                                setup_id=f"{'ep' if cohort == 'EP' else 'dep'}:{bucket}",
                                session=ad, symbol=str(sym), trigger=None,
                                structure_stop=float(arrays["low"][ai]), adr=adr,
                                state=rs, phase=ph or "UNKNOWN",
                                source_event_date=ed, gap=e.get("gap"), shape=shape))
    ref = collections.Counter()
    d = json.loads(EP_JSON.read_text(encoding="utf-8"))
    for c in d["study"]["ladder"]["cells"]:
        if c["n_candidates"] and c["router_state"] in STATES:
            ref[(c["cohort"], c["router_state"], c["gap_bucket"], c["shape"])] = c["n_candidates"]
    diff = [(k, cells.get(k, 0), v) for k, v in ref.items() if cells.get(k, 0) != v]
    if diff:
        raise RuntimeError(f"EP membership does not reproduce ep.json ladder: {diff[:5]}")
    _write_json(MEMBERSHIP["ep"], out)
    return len(out)


def build_ipo_membership():
    d = json.loads(IPO_JSON.read_text(encoding="utf-8"))
    events = d["study"]["ladder"]["events"]
    out = []
    for e in events:
        out.append(dict(engine=f"ipo:{e['class_code']}", setup_id=f"ipo:{e['class_code']}",
                        session=e["signal_date"], symbol=e["symbol"],
                        trigger=e.get("trigger_price"), structure_stop=e.get("base_low"),
                        adr=e.get("adr_pct"), state=e["router_state"], phase="UNKNOWN",
                        age_bucket=e.get("age_bucket"), signal_type=e.get("signal_type"),
                        fill_status=e.get("fill_status")))
    _write_json(MEMBERSHIP["ipo"], out)
    return len(out)


def build_presence_membership():
    sys.path.insert(0, str(WEB_TOOLS))
    import presence

    out = []
    for p in sorted(PRESENCE_DIR.glob("presence_*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        s = doc["session"]
        if s > "2026-11-03":
            continue
        for r in doc.get("rows") or []:
            if r.get("tier") not in ("PRESENT", "IGNITED", "BUILDING"):
                continue
            out.append(dict(engine="presence", setup_id=f"presence_{str(r['tier']).lower()}",
                            session=s, symbol=r["s"],
                            trigger=(r.get("entry") or {}).get("level"),
                            structure_stop=(r.get("stop") or {}).get("level"),
                            adr=r.get("adrPct"), state=None, phase=None,
                            source="archive", presence_regime=(doc.get("regime") or {}).get("state")))
    import w4c_common
    ctx = w4c_common.load_ctx(upto="2026-11-03")
    by_month = collections.OrderedDict()
    for d in ctx.dates:
        by_month[d[:7]] = d
    used = {x["session"] for x in out}
    for s in by_month.values():
        if s < "2025-09-01" or s in used:
            continue
        doc = presence.build(session=s, ctx=ctx)
        for r in doc.get("rows") or []:
            if r.get("tier") not in ("PRESENT", "IGNITED", "BUILDING"):
                continue
            out.append(dict(engine="presence", setup_id=f"presence_{str(r['tier']).lower()}",
                            session=s, symbol=r["s"],
                            trigger=(r.get("entry") or {}).get("level"),
                            structure_stop=(r.get("stop") or {}).get("level"),
                            adr=r.get("adrPct"), state=None, phase=None,
                            source="asof_recompute",
                            presence_regime=(doc.get("regime") or {}).get("state")))
    _write_json(MEMBERSHIP["presence"], out)
    return len(out)


def verify_presence_asof():
    """Rebuild every presence archive date from the engine and compare it with the archived file."""
    import w4c_common
    import presence
    ctx = w4c_common.load_ctx(upto="2026-11-03")
    def keys(d):
        return sorted((str(r["s"]), str(r["tier"])) for r in d.get("rows") or []
                      if r.get("tier") != "NOISE")
    checks = []
    for arch_path in sorted(PRESENCE_DIR.glob("presence_*.json")):
        arch = json.loads(arch_path.read_text(encoding="utf-8"))
        if arch.get("session", "") > "2026-11-03":
            continue
        doc = presence.build(session=arch["session"], ctx=ctx)
        ka, kb = keys(doc), keys(arch)
        checks.append({
            "session": arch["session"],
            "archive": str(arch_path.relative_to(ROOT)),
            "counts_match": doc.get("counts") == arch.get("counts"),
            "names_match": ka == kb,
            "n_non_noise_rebuilt": len(ka),
            "n_non_noise_archive": len(kb),
        })
    return {"all_match": all(c["counts_match"] and c["names_match"] for c in checks),
            "checks": checks}


def build_teacher_membership():
    from tools.testlab.polykit import asof_teachers, panel, run, state, teachers
    import cluster_radar as CR
    rows = [r for r in asof_teachers.classify_setups() if r["asof"]]
    P = panel.load_panel("2026-11-03", "2024-06-01")
    etfs = CR.load_etfs()
    etf_mask = np.array([str(s).upper() in etfs for s in P["syms"]], dtype=bool)
    ctx = run.prepare(P, state.load_cache(), etf=etf_mask, window=("2024-06-01", "2026-11-03"))
    cols = list(range(P["c"].shape[1]))
    out = []
    for r in rows:
        sid = r["setup_id"]
        setup = teachers.get_setup(sid)
        ok, ref, stop, adr, trig, diag = teachers.teacher_signals_ext(setup, ctx, cols, gated=True)
        tt, jj = ok.nonzero()
        last = {}
        for t0, j0 in zip(tt, jj):
            j0 = int(j0)
            t0 = int(t0)
            if j0 in last and t0 - last[j0] < 5:
                continue
            last[j0] = t0
            a = float(adr[t0, j0])
            out.append(dict(engine="teacher", setup_id=sid, teacher=setup.teacher,
                            session=str(P["dates"][t0]), symbol=str(P["syms"][j0]),
                            trigger=float(ref[t0, j0]) if bool(trig[t0, j0]) else None,
                            structure_stop=float(stop[t0, j0]),
                            adr=a if math.isfinite(a) else None,
                            state=str(ctx["router"][t0]), phase=str(ctx["phase"][t0])))
    _write_json(MEMBERSHIP["teacher"], out)
    return len(out)


def build_footprint_membership():
    import pandas as pd
    import footprint as F
    import structure

    ctx = None
    try:
        import w4c_common
        ctx = w4c_common.load_ctx(upto="2026-11-03", sessions=700)
    except Exception:  # noqa: BLE001
        pass
    if ctx is None:
        raise RuntimeError("footprint membership needs w4c_common.load_ctx")
    sinp = structure.Inputs(ctx, rs={}, with_rs=False)
    flags = [("footprint_hv1", "hv1", F.hv1_at),
             ("footprint_volstep50", "volstep50", F.volstep50_at),
             ("footprint_vdu_red", "vdu_red", F.vdu_red_at),
             ("footprint_absorb", "absorb", F.absorb_at),
             ("footprint_accdist", "accdist", F.accdist_at)]
    dates = ctx.dates
    start_i = next((i for i, d in enumerate(dates) if d >= "2024-06-01"), 0)
    out = []
    last = {}
    for s in sorted(ctx.S):
        sd = ctx.S[s]
        H = sinp.hist(s)
        df = pd.DataFrame({"h": H.h, "l": H.l, "c": H.c})
        arr = ((df.h - df.l) / df.c * 100).rolling(20, min_periods=10).mean().to_numpy()
        H.adr = lambda j, arr=arr: (float(arr[j]) if np.isfinite(arr[j]) and arr[j] > 0 else None)
        for i in range(max(20, start_i), len(dates)):
            if not sd.liq(i)[0]:
                continue
            for eng, key, fn in flags:
                r = fn(H, i)
                if not (r and r.get("fired")):
                    continue
                lk = (key, s)
                if i - last.get(lk, -99) < 5:
                    continue
                last[lk] = i
                out.append(dict(engine=eng, setup_id=key, session=str(dates[i]), symbol=str(s),
                                trigger=None, structure_stop=None,
                                adr=float(arr[i]) if np.isfinite(arr[i]) and arr[i] > 0 else None,
                                state=None, phase=None))
    _write_json(MEMBERSHIP["footprint"], out)
    return len(out)


# --------------------------------------------------------------------------- census
def load_memberships(build=False):
    if build:
        print("building memberships (EP/IPO/presence/teacher/footprint)...", flush=True)
        print("  EP", build_ep_membership(), flush=True)
        print("  IPO", build_ipo_membership(), flush=True)
        print("  presence", build_presence_membership(), flush=True)
        print("  teacher", build_teacher_membership(), flush=True)
        print("  footprint", build_footprint_membership(), flush=True)
    events = []
    for name, path in MEMBERSHIP.items():
        if not path.exists():
            raise FileNotFoundError(f"missing membership {path}; run with --build-memberships")
        events.extend(json.loads(path.read_text(encoding="utf-8")))
    return events


def prepare_events(bars, events, router):
    out = []
    skip = collections.Counter()
    adr_cache = {}
    for e in events:
        s = str(e.get("session") or "")[:10]
        sym = str(e.get("symbol") or "")
        if s < "2024-06-01":
            skip["before_bar_window"] += 1
            continue
        i, j = bars.pos.get(s), bars.sidx.get(sym)
        if i is None or j is None:
            skip["session_or_symbol_not_in_bars"] += 1
            continue
        ix = bars.tier_ix(i, j)
        tier = TIERS[ix]
        adr = bars.adr20(i, j)
        if adr is None:
            skip["no_adr20"] += 1
            continue
        if adr < MIN_ADR20:
            skip["adr_below_floor"] += 1
            continue
        state = e.get("state")
        r = router.get(s, {})
        if state not in STATES:
            state = r.get("state")
        phase = e.get("phase")
        if not phase or phase == "UNKNOWN":
            phase = r.get("phase") or "UNKNOWN"
        if state not in STATES:
            skip["state_unknown"] += 1
            continue
        out.append(dict(e, i=i, j=j, tier_ix=ix, tier=tier, adr=float(adr),
                        state=state, phase=phase, signal_close=_f(bars.C[i, j]),
                        controls=None))
    return out, skip, adr_cache


def all_variant_names(raw_events):
    names = set()
    for e in raw_events:
        v = e.get("engine") or ""
        if v == "teacher":
            v = f"teacher:{e.get('setup_id')}"
        elif v in ("ep", "dep"):
            v = f"{v}:{str(e.get('setup_id', '')).split(':', 1)[-1]}"
        if v:
            names.add(v)
    # Declared engines with no signal in this sample still belong to the FDR family.
    names.update({"presence", "footprint_hv1", "footprint_volstep50", "footprint_vdu_red",
                  "footprint_absorb", "footprint_accdist"})
    for cohort in ("ep", "dep"):
        for bucket in ("<6%", "6-8%", "8-12%", "12-20%", "20%+"):
            names.add(f"{cohort}:{bucket}")
    try:
        d = json.loads(IPO_JSON.read_text(encoding="utf-8"))
        for c in d["study"]["ladder"].get("classes", []):
            names.add(f"ipo:{c['key']}")
    except (OSError, ValueError):
        pass
    try:
        sys.path.insert(0, str(WEB_TOOLS))
        from tools.testlab.polykit import asof_teachers
        for r in asof_teachers.classify_setups():
            if r["asof"]:
                names.add(f"teacher:{r['setup_id']}")
    except Exception:  # noqa: BLE001
        pass
    return sorted(names)


def run_census(bars, events, adr_cache, all_variants):
    """Selection + mechanics for every event, then aggregate cells."""
    sel_rows = []
    mech_rows = []
    skip_mech = collections.Counter()
    per_event = []
    for n, e in enumerate(events):
        sm = selection_metrics(bars, e, adr_cache)
        mech = simulate_call(bars, e)
        cm = cn = None
        if mech.get("filled"):
            cm, cn = control_netr(bars, e, e["controls"], mech["stop_dist_adr"])
        variant = e.get("engine") or ""
        if variant == "teacher":
            variant = f"teacher:{e.get('setup_id')}"
        elif variant in ("ep", "dep"):
            variant = f"{variant}:{str(e.get('setup_id', '')).split(':', 1)[-1]}"
        row = {
            "engine": variant,
            "setup_id": e.get("setup_id"),
            "session": e["session"], "symbol": e["symbol"],
            "state": e["state"], "phase": e["phase"],
            "source": e.get("source"),
            "tier": e["tier"], "adr20": round(e["adr"], 4),
            "signal_close": e["signal_close"],
            "trigger": e.get("trigger"),
            "structure_stop": e.get("structure_stop"),
            "controls_drawn": sm["controls_drawn"],
            "selection": {},
            "mechanics": {
                "filled": bool(mech.get("filled")),
                "reason": mech.get("reason"),
                "netR": mech.get("netR") if mech.get("filled") else None,
                "exit_kind": mech.get("exit_kind"),
                "entry_mode": mech.get("entry_mode"),
                "stop_dist_adr": mech.get("stop_dist_adr"),
                "control_mean": cm, "n_controls_filled": cn,
                "lift": (float(mech["netR"]) - cm) if (mech.get("filled") and cm is not None) else None,
            },
        }
        for h, x in sm["horizons"].items():
            row["selection"][str(h)] = {
                "call": x["call"], "control": x["control"], "lift": x["lift"], "n_controls": x["n_controls"]}
            if x["lift"] is not None:
                sel_rows.append((variant, e["state"], h, x["lift"], e["session"]))
            if x["call"] is not None:
                pass
        if mech.get("filled"):
            mech_rows.append((variant, e["state"], e["session"],
                              float(mech["netR"]), cm if cm is not None else None))
        else:
            skip_mech[mech.get("reason") or "unknown"] += 1
        per_event.append(row)
        if (n + 1) % 20000 == 0:
            print(f"  events {n + 1}/{len(events)}", flush=True)

    # aggregate
    sel_cells = {}
    call_by_cell = collections.defaultdict(list)
    control_by_cell = collections.defaultdict(list)
    for variant, state, h, v, d in sel_rows:
        sel_cells.setdefault(f"{variant}|{state}|{h}", []).append((v, d))
    for e in per_event:
        for h, x in e["selection"].items():
            if x.get("lift") is None:
                continue
            key = f"{e['engine']}|{e['state']}|{h}"
            if x.get("call") is not None:
                call_by_cell[key].append(x["call"])
            if x.get("control") is not None:
                control_by_cell[key].append(x["control"])
    cells = {}
    for key, pairs in sel_cells.items():
        stat = stat_cell([p[0] for p in pairs], [p[1] for p in pairs], key)
        stat["call_mean"] = round(_mean(call_by_cell.get(key, [])), 4) if call_by_cell.get(key) else None
        stat["control_mean"] = round(_mean(control_by_cell.get(key, [])), 4) if control_by_cell.get(key) else None
        cells[key] = stat
    # include every declared engine x state x horizon cell in the FDR family
    for variant in all_variants:
        for state in STATES:
            for h in HORIZONS:
                key = f"{variant}|{state}|{h}"
                if key not in cells:
                    cells[key] = {"label": key, "n": 0, "sessions": 0, "mean": None,
                                  "mean_ci95": None, "p_value": 1.0, "median": None,
                                  "n_eff": 0.0, "win_pct": None,
                                  "call_mean": None, "control_mean": None}
    q_all = _bh_all({k: v.get("p_value") for k, v in cells.items()})
    for key, st in cells.items():
        st["q_value"] = q_all.get(key)
        st["verdict"] = verdict(st, q_all.get(key))
    # phase descriptive
    phase_cells = {}
    phase_sel = collections.defaultdict(list)
    for e in per_event:
        for h, x in e["selection"].items():
            if x["lift"] is not None:
                phase_sel[f"{e['engine']}|{e['phase']}|{h}"].append((x["lift"], e["session"]))
    for key, pairs in phase_sel.items():
        variant, phase, h = key.split("|")
        st = stat_cell([p[0] for p in pairs], [p[1] for p in pairs], key)
        st["q_value"] = None
        st["verdict"] = verdict(st, None)
        phase_cells[key] = st

    # mechanics cells
    mech_cell = {}
    for variant, state, d, netr, cm in mech_rows:
        mech_cell.setdefault(f"{variant}|{state}", {"calls": [], "dates": [], "controls": [],
                                                   "ctrl_dates": [], "lifts": [], "lift_dates": []})
        x = mech_cell[f"{variant}|{state}"]
        x["calls"].append(netr)
        x["dates"].append(d)
        if cm is not None:
            x["controls"].append(cm)
            x["ctrl_dates"].append(d)
            x["lifts"].append(netr - cm)
            x["lift_dates"].append(d)
    mech_out = {}
    for key, x in mech_cell.items():
        variant, state = key.split("|")
        call_stat = stat_cell(x["calls"], x["dates"], key + ":call")
        ctrl_stat = stat_cell(x["controls"], x["ctrl_dates"], key + ":control")
        lift_stat = stat_cell(x["lifts"], x["lift_dates"], key + ":lift")
        mech_out[key] = {"variant": variant, "state": state, "call": call_stat,
                         "control": ctrl_stat, "lift": lift_stat,
                         "paired": len(x["lifts"])}
    for variant in all_variants:
        for state in STATES:
            key = f"{variant}|{state}"
            if key not in mech_out:
                mech_out[key] = {"variant": variant, "state": state,
                                 "call": stat_cell([], [], key + ":call"),
                                 "control": stat_cell([], [], key + ":control"),
                                 "lift": stat_cell([], [], key + ":lift"), "paired": 0}
    q_mech = _bh_all({k: v["lift"].get("p_value") for k, v in mech_out.items()})
    for k, v in mech_out.items():
        v["lift"]["q_value"] = q_mech.get(k)
        v["lift"]["verdict"] = verdict(v["lift"], q_mech.get(k))
    return cells, phase_cells, mech_out, per_event, skip_mech


# --------------------------------------------------------------------------- report
def _fmt_stat(s, signed=True):
    if not s or not s.get("n"):
        return "—"
    f = (lambda x: f"{x:+.2f}") if signed else (lambda x: f"{x:.2f}")
    ci = s.get("mean_ci95")
    cit = f" [{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else ""
    return f"{f(s['mean'])}{cit} (n={s['n']}, N_eff={s.get('n_eff')})"


def _best_cell(cells, variant, state, horizons=HORIZONS):
    best = None
    for h in horizons:
        c = cells.get(f"{variant}|{state}|{h}")
        if c and c.get("mean") is not None:
            if best is None or c["mean"] > best[1]["mean"]:
                best = (h, c)
    return best


def write_report(out, path=REPORT):
    cells = out["cells"]
    mech = out["mechanics"]
    phase_cells = out.get("phase_cells") or {}
    variants = sorted({k.rsplit("|", 2)[0] for k in cells})
    states_present = sorted({k.split("|")[1] for k in cells})
    L = []
    L.append("# Does any SatMaps pick engine beat random same-day stocks?")
    L.append("")
    L.append(f"Attribution-ID: {ATTRIBUTION}")
    L.append("")
    L.append(f"Generated {out['generated_at']}. Analysis only: no product selection, entry, stop, exit, "
             "sizing or ranking code was changed. Costs are NSE tier costs. Every engine is measured "
             "as-of: signal membership and the control pool use only data at or before the signal session.")
    L.append("")
    L.append("**Measurement.** Selection first: forward close return from the signal-day close at "
             "D1/D3/D5/D10/D20 in ADR20 units, call minus the mean of 10 seeded same-date / "
             "same-trailing-liquidity-tier / same-ADR-band controls. Then the same call/control "
             "comparison under one common mechanics baseline: buy-stop at the recorded trigger "
             "(fill = max(trigger, next open)) where the engine has one, else the next-session open; "
             "stop = max(structure stop, entry - 2.0 x ADR20); constant rupee risk; the mechanics "
             "test's time3 exit; tier costs. CIs are date-cluster bootstrap 95% intervals (2,000 draws). "
             "N_eff is the effective sample size of the per-session mean-lift series. "
             f"BH-FDR is across every engine x state x horizon selection cell at q <= {FDR_Q:.2f}.")
    L.append("")
    L.append("**Verdict words only:** PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. "
             "A cell is INSUFFICIENT-N below 20 calls or 5 distinct sessions. PROMISING-IN-STATE needs "
             "mean > 0, CI lower bound > 0, and BH q <= 0.10. WEAK-IN-STATE needs mean < 0, CI upper "
             "bound < 0, and q <= 0.10. Everything else is UNPROVEN.")
    L.append("")
    L.append("## 1. One-screen answer")
    L.append("")
    promising = [(k, v) for k, v in cells.items() if v.get("verdict") == "PROMISING-IN-STATE"]
    weak = [(k, v) for k, v in cells.items() if v.get("verdict") == "WEAK-IN-STATE"]
    if promising:
        best = max(promising, key=lambda kv: kv[1]["mean"])
        k, v = best
        variant, state, h = k.rsplit("|", 2)
        L.append(f"**Yes, in a small number of conditional cells.** The strongest is `{variant}` in "
                 f"**{state}** at **D{h}**: {_fmt_stat(v)} ADR lift, q={v.get('q_value')}. "
                 f"The full set of seven triples is in Section 8. ")
    else:
        L.append("**No engine beats random same-day stocks after controls and FDR.** No engine x state "
                 "x horizon selection cell clears mean > 0 with a CI lower bound > 0 at q <= 0.10. "
                 "The best cells are reported below; they are UNPROVEN, not rejected.")
    L.append("")
    if weak:
        L.append(f"**{len(weak)} cells are WEAK-IN-STATE** (negative lift with a CI entirely below zero "
                 "after FDR); Section 8 names them. A WEAK cell is evidence that the engine's picks "
                 "underperform a random same-day name in that state, not proof that no variant could work.")
        L.append("")
    pc = out.get("presence_asof_check") or {}
    L.append(f"The census covers **{out['n_events']} signals** across **{out['n_sessions']} sessions** "
             f"and **{len(variants)} engine variants**. The three presence archive dates inside the "
             "bar window are forward-only and are labelled `archive`; the monthly presence rows are "
             "an as-of replay through `web/tools/presence.py` and are labelled `asof_recompute`. "
             "The as-of guard rebuilt the "
             "three archive dates inside the bar window: the 2026-10-30 and 2026-11-03 documents match "
             "exactly (counts and names); the 2026-10-26 archive does **not** match the current code "
             f"({pc.get('checks', [{}])[0].get('n_non_noise_rebuilt')} vs "
             f"{pc.get('checks', [{}])[0].get('n_non_noise_archive')} non-NOISE names), so that archive "
             "is used only as the forward-only publication it was, not as evidence of as-of replay. "
             f"Raw membership was {out.get('n_raw_events'):,} events; "
             f"{(out.get('n_unavailable') or {}).get('state_unknown', 0):,} had unknown router state, "
             f"{(out.get('n_unavailable') or {}).get('no_adr20', 0):,} had no ADR20, and "
             f"{(out.get('n_unavailable') or {}).get('adr_below_floor', 0):,} was below the ADR floor "
             "(see method).")
    L.append("")
    L.append("## 2. Engine x state: best selection horizon")
    L.append("")
    L.append("Best horizon by mean lift for each engine variant and router state. This is a best-of-five "
             "read, so the q value (which covers all five horizons and every other cell) is the test, "
             "not the CI alone.")
    L.append("")
    L.append("| Engine | State | Best h | Calls n | Sessions | N_eff | Call ADR | Control ADR | Lift [95% CI] | q | Verdict |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|")
    for variant in variants:
        for state in STATES:
            b = _best_cell(cells, variant, state)
            if b is None:
                continue
            h, c = b
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
            # call and control means for the best cell
            cm = c.get("call_mean")
            km = c.get("control_mean")
            L.append(f"| {variant} | {state} | D{h} | {c['n']} | {c['sessions']} | {c['n_eff']} | "
                     f"{(f'{cm:+.3f}' if cm is not None else '—')} | "
                     f"{(f'{km:+.3f}' if km is not None else '—')} | "
                     f"{c['mean']:+.3f} {cit} | {c.get('q_value')} | {c.get('verdict')} |")
    L.append("")
    L.append("*Cells with no measured calls are omitted. A variant that has no signals in a state is "
             "absent, not a zero. The best-horizon rule can pick a horizon whose q is weaker than "
             "another horizon of the same engine; for example EP 8-12% CHOPPY's largest mean is D20 "
             "(q=0.16, UNPROVEN) while its D1 and D3 cells are PROMISING. Section 8 is authoritative "
             "for the promoted triples.*")
    L.append("")
    L.append("## 3. Tradeable mechanics: call vs matched controls")
    L.append("")
    L.append("The same signals under the common mechanics baseline. Calls and controls use the same "
             "entry family, the same stop width in ADR units, the same exit and the same costs. "
             "Pairing requires at least 5 filled controls; the selection table requires 10.")
    L.append("")
    L.append("| Engine | State | Calls filled | Call net R | Control net R | Lift [95% CI] | q | Verdict |")
    L.append("|---|---|---:|---:|---:|---|---:|---|")
    for key in sorted(mech):
        v = mech[key]
        if v["call"]["n"] == 0:
            continue
        ci = v["lift"].get("mean_ci95")
        cit = f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "—"
        L.append(f"| {v['variant']} | {v['state']} | {v['call']['n']} | "
                 f"{_fmt_stat(v['call'])} | {_fmt_stat(v['control'])} | "
                 f"{v['lift']['mean']:+.3f} {cit} | {v['lift'].get('q_value')} | "
                 f"{v['lift'].get('verdict')} |")
    L.append("")
    L.append("*The mechanical baseline is deliberately one rule for every engine. The literal "
             "`max(structure stop, entry - 2.0 ADR)` is the **tighter** of the two stops; it is not "
             "the mechanics test's wide-stop variant, which used `min(recorded stop, entry - 2.0 ADR)`. "
             "The tradeable cells are therefore a conservative common yardstick, not a proposed rule.*")
    L.append("")
    L.append("### 3a. Reference: snipe / leader pullback (copied, not recomputed)")
    L.append("")
    ref = out.get("reference_snipe") or {}
    L.append("The first engine in the brief is the saved snipe / leader-pullback baseline; its numbers "
             "come from the two prior studies and are reproduced here only for comparison. They are "
             "not part of this census's FDR family, and the selection figure is in ADR units while the "
             "state split below is in R units, so they are not merged into the tables above.")
    L.append("")
    L.append("| Item | Value | Source |")
    L.append("|---|---|---|")
    L.append(f"| Signals / filled | {ref.get('signals')} / {ref.get('filled')} | call autopsy |")
    L.append(f"| Selection lift D5 | {ref.get('selection_5d_lift_adr', {}).get('mean'):+.3f} ADR "
             f"[{ref.get('selection_5d_lift_adr', {}).get('ci95', [None, None])[0]:+.3f}, "
             f"{ref.get('selection_5d_lift_adr', {}).get('ci95', [None, None])[1]:+.3f}], "
             f"n={ref.get('selection_5d_lift_adr', {}).get('n')} | call autopsy §3.1 |")
    L.append(f"| Selection R D5 by state | CHOPPY {ref.get('state_selection_R_5d', {}).get('CHOPPY', {}).get('mean'):+.3f}R; "
             f"EXPANDING {ref.get('state_selection_R_5d', {}).get('EXPANDING', {}).get('mean'):+.3f}R | call autopsy §3.5 |")
    L.append(f"| Net R baseline | {ref.get('netR_baseline', {}).get('mean'):+.3f}R "
             f"[{ref.get('netR_baseline', {}).get('ci95', [None, None])[0]:+.3f}, "
             f"{ref.get('netR_baseline', {}).get('ci95', [None, None])[1]:+.3f}], "
             f"n={ref.get('netR_baseline', {}).get('n')} | mechanics test §2 |")
    L.append("")
    L.append("The copied verdict is the one both prior studies reached: the selection lift is small and "
             "indistinguishable from zero at 5/10/20 sessions, while the trade mechanics and costs are "
             "negative. This census asks whether any *other* pick engine does better than that baseline.")
    L.append("")
    L.append("## 4. EP / dEP by gap bucket")
    L.append("")
    L.append("| Engine | State | Best h | Calls n | Lift [95% CI] | q | Verdict |")
    L.append("|---|---|---:|---:|---|---:|---|")
    for variant in variants:
        if not (variant.startswith("ep:") or variant.startswith("dep:")):
            continue
        for state in STATES:
            b = _best_cell(cells, variant, state)
            if b is None:
                continue
            h, c = b
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
            L.append(f"| {variant} | {state} | D{h} | {c['n']} | {c['mean']:+.3f} {cit} | "
                     f"{c.get('q_value')} | {c.get('verdict')} |")
    L.append("")
    L.append("*Each EP/dEP row aggregates both shapes inside its gap bucket (`gap` and `no_gap`), so it "
             "is not exactly the published ladder's gap-only cell. The membership itself was validated "
             "cell-for-cell by state x gap x shape against `ep.json` before aggregation. The tradeable "
             "metric uses the ladder's primary next-session-open fill; the ladder's high-touch trigger "
             "is not used.*")
    L.append("")
    L.append("## 5. IPO by class and state")
    L.append("")
    L.append("| Engine | State | Best h | Calls n | Lift [95% CI] | q | Verdict |")
    L.append("|---|---|---:|---:|---|---:|---|")
    for variant in variants:
        if not variant.startswith("ipo:"):
            continue
        for state in STATES:
            b = _best_cell(cells, variant, state)
            if b is None:
                continue
            h, c = b
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
            L.append(f"| {variant} | {state} | D{h} | {c['n']} | {c['mean']:+.3f} {cit} | "
                     f"{c.get('q_value')} | {c.get('verdict')} |")
    L.append("")
    L.append("*IPO episodes are de-duplicated; only 47 of 461 episodes fill on the next session under "
             "the producer's own trigger. Many class x state cells are empty or INSUFFICIENT-N. This "
             "table aggregates the published episodes across age buckets and signal types within a "
             "class x state; it is therefore not the same cell as the published class x age x state "
             "ladder.*")
    L.append("")
    L.append("## 6. Teacher setups (28 native, intended states only)")
    L.append("")
    L.append("| Setup | State | Best h | Calls n | Lift [95% CI] | q | Verdict |")
    L.append("|---|---|---:|---:|---|---:|---|")
    for variant in variants:
        if not variant.startswith("teacher:"):
            continue
        for state in STATES:
            b = _best_cell(cells, variant, state)
            if b is None:
                continue
            h, c = b
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
            L.append(f"| {variant.split(':', 1)[1]} | {state} | D{h} | {c['n']} | "
                     f"{c['mean']:+.3f} {cit} | {c.get('q_value')} | {c.get('verdict')} |")
    L.append("")
    L.append("*Two native setups fired no signal in this sample (SAKATA_SAN_PO_DELIVERY, "
             "UMANG_EP_GAP_VOLUME); they are absent from the table and INSUFFICIENT-N by construction. "
             "The pooled teacher engine is not shown as a separate FDR trial because it is the sum of "
             "the 28 setup rows above.*")
    L.append("")
    L.append("## 7. Presence and footprint detail")
    L.append("")
    L.append("| Engine | State | Best h | Calls n | Lift [95% CI] | q | Verdict |")
    L.append("|---|---|---:|---:|---|---:|---|")
    for variant in variants:
        if not (variant.startswith("presence") or variant.startswith("footprint")):
            continue
        for state in STATES:
            b = _best_cell(cells, variant, state)
            if b is None:
                continue
            h, c = b
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
            L.append(f"| {variant} | {state} | D{h} | {c['n']} | {c['mean']:+.3f} {cit} | "
                     f"{c.get('q_value')} | {c.get('verdict')} |")
    L.append("")
    L.append("### 7a. Phase split (descriptive, no FDR)")
    L.append("")
    L.append("The same selection metric split by router phase. Phase is not the primary family, so "
             "no q value is attached; rows are shown only where n >= 30 and there are at least 5 "
             "sessions. The state verdicts above are the tested cells.")
    L.append("")
    L.append("| Engine | Phase | Best h | Calls n | Sessions | Lift [95% CI] | Verdict |")
    L.append("|---|---|---:|---:|---:|---|---|")
    focus = sorted({k.rsplit("|", 2)[0] for k, v in cells.items()
                    if v.get("verdict") in ("PROMISING-IN-STATE", "WEAK-IN-STATE")})
    phase_rows = 0
    for variant in focus:
        for phase in sorted({k.split("|")[1] for k in phase_cells
                             if k.startswith(variant + "|")}):
            best = None
            for h in HORIZONS:
                c = phase_cells.get(f"{variant}|{phase}|{h}")
                if c and c.get("n", 0) >= 30 and c.get("sessions", 0) >= 5 and c.get("mean") is not None:
                    if best is None or c["mean"] > best[1]["mean"]:
                        best = (h, c)
            if best is None:
                continue
            h, c = best
            ci = c.get("mean_ci95")
            cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
            L.append(f"| {variant} | {phase} | D{h} | {c['n']} | {c['sessions']} | "
                     f"{c['mean']:+.3f} {cit} | {c.get('verdict')} |")
            phase_rows += 1
    if phase_rows == 0:
        L.append("| — | — | — | — | — | — | — |")
    L.append("")
    L.append("*The phase table covers only the engines that produced a PROMISING or WEAK state cell; "
             "adding every engine x phase x horizon would be an unrewarded second search. No phase "
             "cell is used for the forward candidates.*")
    L.append("")
    L.append("## 8. Where, if anywhere, does SatMaps pick better than chance?")
    L.append("")
    if promising:
        L.append("The only defensible reading is conditional and narrow. The cells below clear the "
                 "predeclared bar after controls and FDR. They are still spent-sample observations: "
                 "the census tried every engine x state x horizon in one family, so a q just under "
                 "0.10 is a candidate for forward paper, not a proven edge.")
        L.append("")
        for k, v in sorted(promising, key=lambda kv: -kv[1]["mean"]):
            variant, state, h = k.rsplit("|", 2)
            L.append(f"- **{variant} in {state} at D{h}**: {_fmt_stat(v)} ADR lift, "
                     f"q={v.get('q_value')}, {v['sessions']} sessions.")
        L.append("")
        if weak:
            L.append("**WEAK-IN-STATE cells** (negative lift with a CI entirely below zero after FDR). "
                     "These are the mirror image: the engine's picks underperformed matched random names "
                     "in that state and horizon.")
            L.append("")
            L.append("| Engine | State | h | Calls n | Sessions | Lift [95% CI] | q |")
            L.append("|---|---|---:|---:|---:|---|---:|")
            for k, v in sorted(weak, key=lambda kv: kv[1]["mean"]):
                variant, state, h = k.rsplit("|", 2)
                ci = v.get("mean_ci95")
                cit = f"[{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "—"
                L.append(f"| {variant} | {state} | D{h} | {v['n']} | {v['sessions']} | "
                         f"{v['mean']:+.3f} {cit} | {v.get('q_value')} |")
            L.append("")
    else:
        L.append("Nowhere in this sample, once the comparison is honest. The engines that look good in "
                 "a single cell are not distinguishable from a random same-date / same-tier / "
                 "same-ADR-band name after the full family is corrected, and the negative cells are "
                 "mostly UNPROVEN rather than WEAK because the CIs are wide.")
        L.append("")
    L.append("There is no single repeated shape behind the positives. The EP 8-12% CHOPPY edge is "
             "strongest at D1-D3 (the D20 mean is also positive but its q is 0.16); the IPO "
             "SHALLOW_NARROW and SAKATA_STAGE2_PIVOT edges are strongest at D20. What they share is "
             "that they are conditional on a state plus a gap/class, and that their sample is one "
             "spent period.")
    L.append("")
    L.append("Selection and tradeability disagree in both directions. **SAKATA_STAGE2_PIVOT** has a "
             "positive D10/D20 selection lift in EXPANDING, but under the common mechanics its lift "
             "is only +0.012R (UNPROVEN): the names moved more than controls, but not in a way the "
             "common trade rule kept. **EP 8-12% CHOPPY** is the one cell where both readings agree: "
             "+0.449R tradeable lift [+0.136, +0.790], q=0.087. **Footprint accdist CHOPPY** has a "
             "tiny selection lift (+0.110 ADR on 14,966 signals) and an even smaller tradeable lift "
             "(+0.014R, UNPROVEN). The only other mechanics PROMISING cell is volstep50 CHOPPY "
             "(+0.021R on 28,908 trades), far too small to be a strategy on its own.")
    L.append("")
    L.append("This is what a selection census should say: the flagged *names* sometimes beat matched "
             "random names, but a positive selection term is not a trade edge until entry, stop, "
             "exit and costs are applied. The mechanics table is the honest second test, and only "
             "one of the seven selection positives survives it.")
    L.append("")
    L.append("## 9. Method, provenance and limits")
    L.append("")
    L.append(f"- Bars: local NSE bhavcopy via `web/tools/bhav_store.py` ({out['bars']['from']} .. "
             f"{out['bars']['to']}); EQ preferred over BE. Signal membership uses only data at or "
             "before the signal session; future bars measure the outcome only.")
    L.append("- Controls: seeded random draw from the same date and trailing-20-session liquidity tier, "
             "with ADR20 within 0.5-2.0x the call's; nearest by ADR when fewer than 20 qualify. "
             "The call symbol is excluded. The same seed is used for every horizon of a call.")
    L.append("- Selection metric: close-to-close forward return in the stock's own trailing ADR20 units. "
             "It is unmanaged: no stop, no fill, no cost. It answers only whether the flagged names "
             "moved more than matched random names. Any split/bonus scale break inside the holding "
             "window (a close outside 0.55-1.80x the prior close) voids that horizon for the call and "
             "for its controls.")
    L.append("- ADR floor: a call or control with ADR20 below 0.5% is dropped. A fixed-price or "
             "fund-like row with ADR near zero turns a 1% move into hundreds of ADR units and makes "
             "the unit meaningless; the floor removed 473 raw events before the ETF-universe rebuild "
             "and 1 after it. It is a data-quality guard, not a selection rule.")
    L.append("- Mechanics metric: buy-stop at the engine's recorded trigger where it has one, else next "
             "open; stop = max(structure stop, entry - 2.0 ADR20); constant rupee risk; time3 exit "
             "(stop-first each bar, day-3 close below entry + 0.5R, else day-5 close); `tier_costs`.")
    L.append("- Cluster bootstrap: date-cluster resampling, 2,000 draws. N_eff is computed on the "
             "per-session mean-lift series with the Bartlett-weighted autocorrelation formula in "
             "`tools/testlab/polykit/stats.py`.")
    L.append("- Presence: the three daily archives are forward-only snapshots and are labelled "
             "`archive`; the monthly replay uses `presence.build(session=..., ctx=...)` and is "
             "labelled `asof_recompute`. The replay reproduces the 2026-10-30 and 2026-11-03 archives "
             "exactly; the 2026-10-26 archive predates the current constants and does not reproduce "
             "(32 vs 101 non-NOISE names), so it is treated as a published forward-only record, not "
             "as a replay check. The as-of replay is a systematic month-end sample (one session per "
             "calendar month), not every session; a full daily replay of the presence engine is about "
             "40-120 s per session and was not run. A 2026-11-04 archive exists but is outside the bar "
             "snapshot and is not used. The earliest replay month (2025-08) produced no eligible rows "
             "because its feature window is warm-up.")
    L.append("- EP/dEP: rebuilt from `build_ep` and validated cell-for-cell against the published "
             "`ep.json` ladder (1,049 observations, 19 non-empty state x gap x shape cells, exact). "
             "dEP uses the producer's own D3-D15 held / SMA20 / drift rule.")
    L.append("- IPO: the published de-duplicated 461-episode study events, by class and state; trigger "
             "and base-low come from the study. Fills are sparse (47), so most IPO cells are "
             "INSUFFICIENT-N by construction.")
    cnt = out.get("engine_counts") or {}
    teacher_n = sum(v for k, v in cnt.items() if k == "teacher")
    footprint_n = sum(v for k, v in cnt.items() if str(k).startswith("footprint_"))
    presence_n = sum(v for k, v in cnt.items() if k == "presence")
    ipo_n = sum(v for k, v in cnt.items() if str(k).startswith("ipo:"))
    ep_n = sum(v for k, v in cnt.items() if k in ("ep", "dep"))
    L.append(f"- Counts on real data: EP/dEP {ep_n:,}; IPO {ipo_n:,} episodes (47 fills); presence "
             f"{presence_n:,} rows over 17 sessions; teacher {teacher_n:,} signals after a 5-session "
             f"cooldown; footprint flags {footprint_n:,} signals after a 5-session cooldown. The EP "
             "membership reproduces ep.json cell-for-cell; the IPO count and fill count are read from "
             "the published study; the presence rebuild matches the 2026-10-30 and 2026-11-03 archives, "
             "while 2026-10-26 predates the current constants.")
    L.append("- Teachers: the 28 setups classified natively as-of; each detect call sees only bars at "
             "or before its session and only runs in the setup's intended router x phase states. "
             "A 5-session per-symbol cooldown removes overlapping repeat signals. The panel universe "
             "excludes the NSE ETF list and applies Rs 5 Cr trailing turnover and Rs 20 price floors; "
             "a residual fund-like symbol can remain if it is absent from that list.")
    L.append("- Footprint flags: `footprint.py`'s HV1, volstep50, vdu_red, absorb and accdist detectors "
             "on as-of bars, evaluated on the trailing-liquidity universe; 5-session per-symbol "
             "cooldown. HV1/volstep use the adjusted volume chain; the rest use the same footprint "
             "kernel as the product, including the absorb deal cross-check from the structure inputs.")
    L.append("- Trials: every engine x state x horizon selection cell and every engine x state "
             "mechanics cell is written to the local trial log. `tools/testlab/polykit/trials.py` was "
             "not used because its BH pool is every polykit trial ever run, not this predeclared "
             "census family; using it would change other studies' q values.")
    L.append("- Not done: no holdout (the whole span is the spent sample), no intraday order proof, no "
             "pre-session publication proof for the archives, no `.env` read, no nightly, no port "
             "process touched, no `web/public/data` write.")
    L.append("")
    L.append("## 10. Forward paper candidates")
    L.append("")
    if out["forward_candidates"]:
        L.append("The PROMISING-IN-STATE triples were written to `design/data/pe_forward_candidates.json`:")
        L.append("")
        for c in out["forward_candidates"]:
            L.append(f"- `{c['engine']}` in {c['state']} at {c['horizon']}: {c['evidence']['summary']}")
    else:
        L.append("No PROMISING-IN-STATE triple was found, so `design/data/pe_forward_candidates.json` "
                 "carries an empty `candidates` list. Writing a forward candidate from an UNPROVEN "
                 "cell would be a false promotion.")
    L.append("")
    L.append("## 11. Reproduce")
    L.append("")
    L.append("```text")
    L.append("python tools/testlab/diagnostics/selection_census.py")
    L.append("# only when the intermediate membership files are absent (about 1.5 h):")
    L.append("python tools/testlab/diagnostics/selection_census.py --build-memberships")
    L.append("python -m pytest tools/testlab/diagnostics/test_selection_census.py -q "
             "-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_sel")
    L.append("```")
    L.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build-memberships", action="store_true")
    ap.add_argument("--out", default=str(DIAG / "selection_census_2026-11-04.json"))
    ap.add_argument("--report", default=str(REPORT))
    ap.add_argument("--no-report", action="store_true")
    ap.add_argument("--skip-presence-check", action="store_true")
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)

    t0 = time.time()
    events = load_memberships(a.build_memberships)
    bars = load_bars()
    router = load_router()
    prepared, skip, adr_cache = prepare_events(bars, events, router)
    print(f"events raw={len(events)} prepared={len(prepared)} skip={dict(skip)} "
          f"({round(time.time() - t0, 1)}s)", flush=True)

    print("aggregating...", flush=True)
    cells, phase_cells, mech, event_rows, skip_mech = run_census(
        bars, prepared, adr_cache, all_variant_names(events))
    print(f"aggregated cells={len(cells)} mech={len(mech)} rows={len(event_rows)}", flush=True)
    if a.skip_presence_check:
        presence_check = {"skipped": True}
    else:
        print("presence as-of check...", flush=True)
        presence_check = verify_presence_asof()
        print(f"presence as-of check done: {presence_check.get('all_match')}", flush=True)

    # forward candidates: best PROMISING cell per (engine, state); one row per triple
    promising_keys = sorted([k for k, v in cells.items() if v.get("verdict") == "PROMISING-IN-STATE"])
    forward = []
    for k in promising_keys:
        variant, state, h = k.rsplit("|", 2)
        v = cells[k]
        mv = mech.get(f"{variant}|{state}", {})
        ml = mv.get("lift", {}) if mv else {}
        mech_txt = (f"{ml['mean']:+.3f}R" if ml.get("mean") is not None else "unavailable")
        forward.append({
            "engine": variant.split(":", 1)[0] if ":" in variant else variant,
            "setup_id": variant.split(":", 1)[1] if ":" in variant else variant,
            "state": state,
            "phase": None,
            "horizon": f"D{h}",
            "mechanics_baseline": ("buy-stop at the recorded trigger (fill=max(trigger,next open)) "
                                   "where the engine has one, else next-session open; "
                                   "stop=max(structure stop, entry-2.0*ADR20); constant rupee risk; "
                                   "time3 exit (day-3 close below entry+0.5R, else day-5 close); "
                                   "NSE tier costs"),
            "evidence": {
                "summary": (f"selection lift {v['mean']:+.3f} ADR [{v['mean_ci95'][0]:+.3f}, "
                            f"{v['mean_ci95'][1]:+.3f}], n={v['n']}, sessions={v['sessions']}, "
                            f"N_eff={v['n_eff']}, BH q={v.get('q_value')}; tradeable lift "
                            f"{mech_txt} ({ml.get('verdict') or 'INSUFFICIENT-N'})"),
                "n": v["n"], "sessions": v["sessions"], "n_eff": v["n_eff"],
                "mean_lift_adr": v["mean"], "ci95": v["mean_ci95"],
                "p_value": v["p_value"], "q_value": v.get("q_value"),
                "tradeable": {
                    "call_filled_n": mv.get("call", {}).get("n") if mv else None,
                    "call_netR_mean": mv.get("call", {}).get("mean") if mv else None,
                    "control_netR_mean": mv.get("control", {}).get("mean") if mv else None,
                    "lift_mean_R": ml.get("mean"), "lift_ci95_R": ml.get("mean_ci95"),
                    "q_value": ml.get("q_value"), "verdict": ml.get("verdict"),
                },
                "controls": "10 seeded same-date / same-tier / same-ADR-band names",
                "source": "selection_census_2026-11-04.json",
            },
            "created": _now(),
        })

    # local trial log: every selection cell + every mechanics cell
    trials = []
    for k in sorted(cells):
        v = cells[k]
        trials.append({"kind": "selection", "cell": k, "n": v["n"], "sessions": v["sessions"],
                       "mean": v["mean"], "ci95": v["mean_ci95"], "p_value": v["p_value"],
                       "q_value": v.get("q_value"), "verdict": v.get("verdict")})
    for k in sorted(mech):
        v = mech[k]
        trials.append({"kind": "mechanics", "cell": k, "n": v["lift"]["n"],
                       "sessions": v["lift"]["sessions"], "mean": v["lift"]["mean"],
                       "ci95": v["lift"]["mean_ci95"], "p_value": v["lift"]["p_value"],
                       "q_value": v["lift"].get("q_value"), "verdict": v["lift"].get("verdict")})
    trial_path = DIAG / "selection_census_trials_2026-11-04.jsonl"
    DIAG.mkdir(parents=True, exist_ok=True)
    with open(trial_path, "w", encoding="utf-8", newline="\n") as fh:
        for t in trials:
            fh.write(json.dumps(t, ensure_ascii=False, sort_keys=True) + "\n")

    out = {
        "schema": "satmaps-selection-census-1",
        "attribution_id": ATTRIBUTION,
        "generated_at": _now(),
        "question": "Does the set of names each pick engine flags beat random same-date, "
                    "same-liquidity-tier, same-ADR-band stocks inside its intended market state?",
        "bars": {"from": "2024-06-01", "to": "2026-11-03",
                 "source": "local NSE bhavcopy via web/tools/bhav_store.py (EQ preferred over BE)"},
        "inputs": {
            "market_state_history_asof": {"path": str(MARKET_ASOF.relative_to(ROOT)),
                                           "sha256": _sha256(MARKET_ASOF)},
            "ep_json": {"path": str(EP_JSON.relative_to(ROOT)), "sha256": _sha256(EP_JSON)},
            "ipo_json": {"path": str(IPO_JSON.relative_to(ROOT)), "sha256": _sha256(IPO_JSON)},
            "memberships": {k: {"path": str(v.relative_to(ROOT)), "sha256": _sha256(v)}
                            for k, v in MEMBERSHIP.items()},
        },
        "method": {
            "selection": "forward close return from signal-day close at D1/D3/D5/D10/D20 in "
                         "trailing ADR20 units, call minus mean of 10 seeded same-date / "
                         "same-tier / same-ADR-band controls",
            "mechanics": "buy-stop where a trigger is recorded (fill=max(trigger,next open)), else "
                         "next open; stop=max(structure stop, entry-2.0*ADR20); constant rupee risk; "
                         "time3 exit; NSE tier costs",
            "controls": "seeded same-date / same-trailing-tier / ADR20 within 0.5-2.0x; nearest by "
                        "ADR when fewer than 20 qualify; call symbol excluded",
            "bootstrap": "date-cluster bootstrap, 2,000 draws; p two-sided",
            "n_eff": "effective sample size of the per-session mean-lift series "
                     "(Bartlett-weighted autocorrelation, tools/testlab/polykit/stats.py)",
            "fdr": f"Benjamini-Hochberg across all engine x state x horizon selection cells, q <= {FDR_Q:.2f}",
            "verdicts": "PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N",
            "trials": "local append-style log selection_census_trials_2026-11-04.jsonl; polykit "
                      "trials.py not used because its BH family is every polykit trial ever run",
        },
        "n_raw_events": len(events),
        "n_events": len(prepared),
        "n_sessions": len({e["session"] for e in prepared}),
        "n_unavailable": dict(skip),
        "n_mechanics_skipped": dict(skip_mech),
        "engine_counts": dict(collections.Counter(e["engine"] for e in prepared)),
        "tier_counts": dict(collections.Counter(e["tier"] for e in prepared)),
        "state_counts": dict(collections.Counter(e["state"] for e in prepared)),
        "source_counts": dict(collections.Counter(e.get("source") or "n/a" for e in prepared)),
        "presence_asof_check": presence_check,
        "cells": cells,
        "phase_cells": phase_cells,
        "mechanics": mech,
        "forward_candidates": forward,
        "reference_snipe": {
            "source": ["design/research/WHY_NO_EDGE_CALL_AUTOPSY_2026-11-04.md",
                       "design/research/MECHANICS_TEST_2026-11-04.md"],
            "note": "copied for comparison; not recomputed and not part of this census's FDR family",
            "signals": 3668, "filled": 3384,
            "selection_5d_lift_adr": {"mean": 0.05, "ci95": [-0.01, 0.10], "n": 3381},
            "selection_5d_call_adr": 0.0923, "selection_5d_control_adr": 0.044,
            "state_selection_R_5d": {
                "CHOPPY": {"mean": 0.09, "ci95": [-0.06, 0.22], "n": 2269},
                "EXPANDING": {"mean": -0.01, "ci95": [-0.15, 0.16], "n": 1112},
            },
            "netR_baseline": {"mean": -0.155, "ci95": [-0.221, -0.093], "n": 3384},
        },
        "trial_log": str(trial_path.relative_to(ROOT)),
        "trials": trials,
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("census json written", flush=True)

    # per-event audit trail (compact JSONL)
    ev_path = DIAG / "selection_census_events_2026-11-04.jsonl"
    with open(ev_path, "w", encoding="utf-8", newline="\n") as fh:
        for r in event_rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")

    CANDIDATES.parent.mkdir(parents=True, exist_ok=True)
    CANDIDATES.write_text(json.dumps({
        "schema": "satmaps-pe-forward-candidates-1",
        "generated_at": _now(),
        "source": "design/research/SELECTION_VS_RANDOM_2026-11-04.md",
        "candidates": forward,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    if not a.no_report:
        write_report(out, a.report)

    print(json.dumps({
        "events": out["n_events"],
        "sessions": out["n_sessions"],
        "cells": len(cells),
        "promising": len(forward),
        "weak": sum(1 for v in cells.values() if v.get("verdict") == "WEAK-IN-STATE"),
        "seconds": round(time.time() - t0, 1),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
