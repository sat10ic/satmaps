"""PA-DIALS command line. Phase A commands:
  freeze     build + hash the version sets, write the rulebook, the sealed-window manifest and the prereg (computes NO outcome)
  audit      data audit: session counts per window, universe sizes, adjustments (no outcome)
  checks     engine checks on discovery: 20,000 random market entries (must lose a little), synthetic null calibration of the line test
  behaviour  behaviour tests (levels / trend lines / zones / gaps vs random lines; breaks / sweeps / candles vs random moments)
  smoke      small funnel smoke run (50 versions x 100 stocks) with the twin stage
Outcome commands refuse to run unless the prereg verifies. The sealed final window is never read here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

from . import engine as EN
from . import rulebook as RB
from . import variants as V
from .consts import DISC_END, DISC_START, ERA_SPLIT, HOLD_END, HOLD_START, LOAD_FROM, SEED

OUT = EN.OUT_DIR
N_SPREAD, N_ASTRADED = 4000, 200


def build_version_sets():
    from .setups import SETUPS
    rows = []
    shares = {}
    for i, st in enumerate(SETUPS):
        vs, sh, tg = V.spread_set(st, N_SPREAD, SEED + 100 + i)
        shares[st] = dict(achieved=sh, target=tg)
        rows += [dict(set="spread", **v) for v in vs]
    rows += [dict(set="common", **v) for v in V.common_set()]
    rows += [dict(set="as_traded", **v) for v in V.as_traded_set(N_ASTRADED, SEED + 7)]
    for n in V.named_versions():
        rows.append(dict(set="named", name=n["name"], **n["version"]))
    for r in rows:
        r["id"] = V.version_id(r)
    return rows, shares


def freeze(supersede=False):
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    (OUT / "versions_manifest.json").unlink(missing_ok=True)
    rows, shares = build_version_sets()
    p = OUT / "versions.jsonl"
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps({k: v for k, v in r.items() if v is not None}, sort_keys=True, separators=(",", ":")) + "\n")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    cnt = {}
    for r in rows:
        cnt.setdefault(r["set"], {}).setdefault(r["setup"], 0)
        cnt[r["set"]][r["setup"]] += 1
    uniq = len({r["id"] for r in rows})
    dial_shares = {st: {d: v for d, v in sh["achieved"].items()} for st, sh in shares.items()}
    (OUT / "spread_set_shares.json").write_text(json.dumps(shares, indent=1), encoding="utf-8")
    manifest = dict(file="versions.jsonl", sha256=sha, rows=len(rows), unique_ids=uniq, counts=cnt, seed=SEED, note="saved before any run; hashed into the prereg")
    (OUT / "versions_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    total = RB.write_rulebook()
    man = EN.write_sealed_manifest()
    reg = EN.write_prereg(supersede=supersede)
    return dict(versions_rows=len(rows), unique_ids=uniq, versions_sha256=sha, valid_versions_total=total, sealed=man, prereg_sha256=reg, secs=round(time.time() - t0, 1))


def audit():
    EN.require_prereg()
    raw = EN.load_daily(DISC_END)
    Dd = EN.derive_daily(raw)
    dates = Dd["dates"]
    in_w = lambda a, b: [i for i, d in enumerate(dates) if a <= d <= b]
    e1 = in_w(DISC_START, "2024-10-31")
    e2 = in_w(ERA_SPLIT, DISC_END)
    warm = in_w(LOAD_FROM, "2023-10-31")
    liq = Dd["liquid"]
    import bhav_store as BS
    sealed = len(BS.sessions(upto=HOLD_END, since=HOLD_START))
    ab = EN.universe_ab(Dd["syms"])
    ever = liq[e1 + e2].any(axis=0)
    out = dict(windows=dict(warmup=dict(sessions=len(warm), first=dates[warm[0]], last=dates[warm[-1]]), era1=dict(sessions=len(e1), first=dates[e1[0]], last=dates[e1[-1]]),
                            era2=dict(sessions=len(e2), first=dates[e2[0]], last=dates[e2[-1]]), sealed=dict(sessions=sealed, first=HOLD_START, last=HOLD_END, read=False)),
               eq_symbols_loaded=int(len(Dd["syms"])), liquid_ever_in_discovery=int(ever.sum()), universe_A=int((ever & ab).sum()), universe_B=int((ever & ~ab).sum()),
               liquid_per_session_median=dict(era1=float(np.median(liq[e1].sum(1))), era2=float(np.median(liq[e2].sum(1)))),
               pocket_on_source_dates=Dd["pocket_source"], corporate_action_adjustments=int(Dd["nadj"]), results_flag_share=dict(results=float((Dd["results"] == 1).mean()), unknown=float((Dd["results"] == 2).mean())),
               sealed_manifest=json.loads((OUT / "sealed_manifest.json").read_text())["manifest_sha256"] if (OUT / "sealed_manifest.json").exists() else None)
    (OUT / "audit.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def checks():
    from . import checks as CK
    EN.require_prereg()
    R = __import__("pa_dials.runner", fromlist=["x"]).load_run(None)
    res = dict(random_entries=CK.run_random_entries(R, 20000, SEED))
    (OUT / "engine_checks.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    return res


def _discovery_cols(Dd, min_bars=250):
    in_disc = np.array([DISC_START <= d <= DISC_END for d in Dd["dates"]])
    liquid_any = Dd["liquid"][in_disc].any(axis=0)
    nbars = np.isfinite(Dd["C"]).sum(0)
    etf = EN.etf_flags(Dd["syms"])
    return np.array([i for i in range(len(Dd["syms"])) if liquid_any[i] and nbars[i] >= min_bars and not etf[i]], dtype=np.int64)


def _dummy_regime(Dd):
    T = len(Dd["dates"])
    return np.array(["UNKNOWN"] * T, dtype=object), np.array(["MIXED"] * T, dtype=object)


def null_run(replicas=40, chunk=8, limit=None, batch=0, order="forward"):
    """Random-walk null for the line tests: `replicas` re-simulations of EVERY stock-chart, streamed in stock chunks and saved per chunk (resumable)."""
    from . import behaviour as BH
    EN.require_prereg()
    raw = EN.load_daily(DISC_END)
    Dd = EN.derive_daily(raw, results=False)
    del raw
    cols = _discovery_cols(Dd)
    if limit:
        cols = cols[:limit]
    reg, chop = _dummy_regime(Dd)
    cache = EN.CACHE_DIR
    cache.mkdir(parents=True, exist_ok=True)
    t0, done = time.time(), 0
    starts = list(range(0, cols.size, chunk))
    if order == "reverse":
        starts = starts[::-1]
    elif order == "middle":
        starts = starts[len(starts) // 2:] + starts[:len(starts) // 2]
    elif order.startswith("rot"):
        k_ = int(len(starts) * float(order[3:]))
        starts = starts[k_:] + starts[:k_]
    for i in starts:
        f = cache / f"null_R{replicas}_b{batch}_c{chunk}_{i:05d}.npz"
        if f.exists():
            continue
        part = BH.null_counts_chunk(Dd, cols[i:i + chunk], replicas, SEED + 1 + 1000 * batch, reg, chop)
        np.savez(f, **part)
        done += 1
        print(f"  null chunk {i // chunk + 1}/{-(-cols.size // chunk)} {time.time() - t0:.0f}s", flush=True)
    return dict(stocks=int(cols.size), replicas=replicas, chunk=chunk, chunks_computed_now=done, secs=round(time.time() - t0, 1))


def behaviour(replicas=40, chunk=8, allow_partial=False):
    """Observed per-stock touch counts (chunked, low RAM) + EXCESS over the saved random-walk null. Moments are kept from the v2 run (they do not depend on
    the cost or null changes)."""
    from . import behaviour as BH
    from . import runner as RN
    EN.require_prereg()
    raw = EN.load_daily(DISC_END)
    Dd = EN.derive_daily(raw, results=False)
    del raw
    cols = _discovery_cols(Dd)
    reg, chop = _dummy_regime(Dd)
    t0 = time.time()
    obs = None
    for i in range(0, cols.size, 200):
        R = RN.Run(Dd, cols[i:i + 200], reg, chop)
        part = BH.touch_stock_counts(R.ctx)
        obs = part if obs is None else {k: np.concatenate([obs[k], part[k]]) for k in part}
        del R
    ab = EN.universe_ab(Dd["syms"][cols])
    need = -(-cols.size // chunk)
    batches = {}
    for f in sorted(EN.CACHE_DIR.glob(f"null_R{replicas}_b*_c{chunk}_*.npz")):
        batches.setdefault(f.name.split("_b")[1].split("_")[0], {})[int(f.stem.split("_")[-1])] = f
    full = [fs for fs in batches.values() if len(fs) == need]
    out = dict(stocks=int(cols.size), observed_secs=round(time.time() - t0, 1), null_batches_complete=len(full), null_replicates_per_stock=len(full) * replicas)
    use = full
    if not full and allow_partial and batches:
        # matched-subset mode: only the stocks whose null chunks exist (observed counts restricted to the same stocks)
        fs = max(batches.values(), key=len)
        starts = sorted(fs)
        keep = np.concatenate([np.arange(i0, min(i0 + chunk, cols.size)) for i0 in starts])
        obs = {k: v[keep] for k, v in obs.items()}
        ab = ab[keep]
        use = [{i0: fs[i0] for i0 in starts}]
        out.update(null_batches_complete=0, partial_stocks_covered=int(keep.size), partial_share_of_universe=round(keep.size / cols.size, 3),
                   null_replicates_per_stock=replicas)
    if use:
        per_batch = []
        for fs in use:
            parts = [np.load(fs[i0]) for i0 in sorted(fs)]
            per_batch.append({k: np.concatenate([p[k] for p in parts], axis=1) for k in parts[0].files})
        null = {k: np.concatenate([b_[k] for b_ in per_batch], axis=0) for k in per_batch[0]}
        out["excess_over_random_walk_null"] = BH.null_adjust(obs, null, ab)
    else:
        out["excess_over_random_walk_null"] = None
        out["note"] = "null incomplete - run the null command first"
    old = OUT / "behaviour_results_v2_unadjusted.json"
    prev = OUT / "behaviour_results.json"
    if prev.exists() and not old.exists():
        prev.rename(old)
    if old.exists():
        out["moments"] = json.loads(old.read_text())["moments"]
        out["moments_note"] = "computed under prereg v2 on the same discovery data; unaffected by the v3 changes (no cost or null dependence)"
    (OUT / "behaviour_results.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    return out


def smoke(n_versions=50, n_stocks=100):
    try:
        import psutil
    except ImportError:
        psutil = None
    from . import funnel as FN
    from . import runner as RN
    sha = EN.require_prereg()
    proc = psutil.Process() if psutil else None
    peak = proc.memory_info().rss if proc else 0
    R = RN.load_run(n_stocks)
    rows_all = [json.loads(line) for line in open(OUT / "versions.jsonl", encoding="utf-8")]
    rng = np.random.default_rng(SEED + 5)
    named = [r for r in rows_all if r["set"] == "named"]
    others = [r for r in rows_all if r["set"] != "named"]
    pick = named + [others[i] for i in rng.choice(len(others), n_versions - len(named), replace=False)]
    out_rows, t_run = [], time.time()
    for j, rec_v in enumerate(pick):
        v = {k: rec_v.get(k) for k in V.ALL_KEYS}
        tv = time.time()
        row, d = RN.run_version(R, v, keep_trades=True)
        row["set"] = rec_v["set"]
        row["secs_sim"] = round(time.time() - tv, 3)
        row["twin_p"] = None
        if grade_ok(row) or rec_v["set"] == "named":            # the named versions always get a real twin run (review m9)
            tt = time.time()
            tw = FN.twin_test(d["TR"], R.charts[v["tf"]], R.ab, d["trades"], v, n_sets=500, maps=R.maps)
            row["twin_p"] = tw.get("p")
            row["twin_excess_per_trade"] = tw.get("excess_per_trade")
            row["secs_twin"] = round(time.time() - tt, 2)
        out_rows.append(row)
        if proc:
            peak = max(peak, proc.memory_info().rss)
    secs = time.time() - t_run
    counts = FN.funnel_counts(out_rows, {k: [r["id"] for r in out_rows if r["set"] == k] for k in ("spread", "common", "as_traded", "named")})
    rec = dict(prereg_sha256=sha, n_versions=len(out_rows), n_stocks=int(R.cols.size), load_secs=R.timing["load_derive_secs"], run_secs=round(secs, 1), peak_rss_mb=round(peak / 1e6),
               funnel=counts, rows=out_rows)
    (OUT / "smoke_results.json").write_text(json.dumps(rec, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    return {k: v for k, v in rec.items() if k != "rows"}


def grade_ok(row):
    from . import funnel as FN
    g = FN.grade(row)
    return g["s3"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("freeze", "freeze-v3", "freeze-v4", "audit", "checks", "behaviour", "null", "smoke", "funnel", "analyse", "phasec-plan", "phasec-rehearse", "phasec-final", "phasec-analyse"))
    ap.add_argument("--replicas", type=int, default=40)
    ap.add_argument("--batch", type=int, default=0)
    ap.add_argument("--order", default="forward", choices=("forward", "reverse", "middle", "rot0.25", "rot0.75"))
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--allow-partial", action="store_true")
    ap.add_argument("--sets", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--n-versions", type=int, default=50)
    ap.add_argument("--n-stocks", type=int, default=100)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)
    fn = dict(freeze=freeze, audit=audit, checks=checks, behaviour=behaviour)
    if a.cmd == "smoke":
        res = smoke(a.n_versions, a.n_stocks)
    elif a.cmd in ("freeze-v3", "freeze-v4"):
        res = freeze(supersede=True)
    elif a.cmd == "funnel":
        from . import phaseb
        res = phaseb.run_funnel(a.sets, a.limit, a.workers, reverse=(a.order == "reverse"))
    elif a.cmd.startswith("phasec-"):
        from . import phasec
        if a.cmd == "phasec-plan":
            pl = phasec.build_plan()
            res = dict(plan_sha256=pl["plan_sha256"], hashes=pl["hashes"], candidates=len(pl["candidates"]), best_usual=pl["best_usual_per_setup"], named=len(pl["named"]), twin_ids=len(pl["twin_ids"]), all_kept=len(pl["all_kept"]))
        elif a.cmd == "phasec-rehearse":
            res = phasec.rehearse()
        elif a.cmd == "phasec-final":
            res = phasec.final(resume=a.resume)
        else:
            summary, md = phasec.analyse_saved(phasec.OUT, phasec.load_plan())
            phasec.write_study_section(md)
            res = {k: v for k, v in summary.items() if k not in ("setups", "pooled_twins")}
    elif a.cmd == "analyse":
        from . import phaseb
        res = phaseb.analyse()
    elif a.cmd == "null":
        res = null_run(a.replicas, a.chunk, a.limit, a.batch, a.order)
    elif a.cmd == "behaviour":
        res = behaviour(a.replicas, a.chunk, a.allow_partial)
    else:
        res = fn[a.cmd]()
    print(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
