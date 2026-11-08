"""Phase B driver: the full funnel on DISCOVERY only (the sealed window is never read).

  python tools/testlab/run_pa_dials.py funnel [--sets 2000] [--limit N] [--workers 1]
  python tools/testlab/run_pa_dials.py analyse          (selection hash first, then design/PA_DIALS_STUDY_2026-11.md)

Order of work, all re-checked at run time:
  1. require_prereg(); sha256(versions.jsonl) must equal protocol.versions_manifest.sha256 (refuse otherwise); regime/chop states must load (strict).
  2. every version is run on the whole discovery universe (ETFs out); versions with < MIN_SIGNALS_A universe-A signals are dropped from grading (counted).
  3. stage 1-3 on universe A; stage 4 (matched random twins, `--sets` sets) only for stage-3 passers and for the named versions; stage 5 on universe B.
  4. rows stream to design/data/pa_dials/phaseb/results.jsonl (resumable); universe-A / B daily P&L per kept version to phaseb/pnl_*.npz.
  5. `analyse` judges each setup as a whole (equal-weight average of the universe-A daily P&L of ALL its kept versions), hashes the candidate and working-setup
     lists into selection.json BEFORE the report is written.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np

from . import engine as EN
from . import funnel as FN
from . import runner as RN
from .consts import DISC_END, DISC_START, MIN_SIGNALS_A, SEED, TWIN_SETS
from .variants import ALL_KEYS

OUT = EN.OUT_DIR / "phaseb"
RESULTS = OUT / "results.jsonl"
SELECTION = OUT / "selection.json"
REPORT = EN.ROOT / "design" / "PA_DIALS_STUDY_2026-11.md"
KEEP_STATS = ("n", "mean", "total", "sharpe")


class VersionsHashError(RuntimeError):
    pass


def verify_versions_hash(path=None, prereg_path=EN.PREREG_PATH):
    """Refuse to run unless sha256(versions.jsonl) equals the hash registered in the prereg."""
    path = Path(path or EN.OUT_DIR / "versions.jsonl")
    rec = EN.load_prereg(prereg_path)
    want = rec["protocol"]["versions_manifest"]["sha256"]
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != want:
        raise VersionsHashError(f"versions.jsonl sha256 {got[:12]}... != registered {want[:12]}...: refusing to run")
    return got


def load_versions(path=None):
    path = Path(path or EN.OUT_DIR / "versions.jsonl")
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def compact(row, rec):
    """The fields Phase B keeps per version (the full row carries voids / census / AB blocks that are not needed downstream)."""
    keep = dict(id=row["id"], set=rec["set"], name=rec.get("name"), n_signals=row["n_signals"], n_signals_A=row["n_signals_A"], win=row["win"],
                exit_stop=row["exit_stop"], exit_target=row["exit_target"])
    for U in ("A", "B"):
        for era in ("all", "e1", "e2"):
            for k in KEEP_STATS:
                keep[f"{U}_{era}_{k}"] = row[f"{U}_{era}_{k}"]
    keep.update({k: v for k, v in row.items() if k.startswith("d_")})
    return keep


def _order(rows):
    """Phase 1 = named + common + as-traded, phase 2 = spread; inside a phase grouped by (chart, swing strength) so the structure caches can be dropped."""
    rank = {"named": 0, "common": 1, "as_traded": 2, "spread": 3}

    def key(r):
        kk = r.get("k") if r.get("k") is not None else 3
        return (0 if r["set"] != "spread" else 1, r["tf"], kk, rank[r["set"]], r["setup"], r["id"])
    return sorted(rows, key=key)


def process_versions(R, todo, n_sets, out, meta, progress_every=250, log=print, tag=""):
    """Run `todo` (version records) through the funnel on the Run `R`, streaming compact rows to out/results.jsonl and the universe-A / B daily P&L of the
    kept versions to out/pnl_*.npz. Used by run_funnel (real data) and by the tests (synthetic data)."""
    try:
        import psutil
    except ImportError:
        psutil = None
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    results = out / (f"results_{tag}.jsonl" if tag else "results.jsonl")
    split_rel = R.split_d - R.lo_d
    meta = dict(meta, split_rel=int(split_rel), days=int(R.hi_d - R.lo_d + 1), stocks=int(R.cols.size), n_sets=n_sets,
                started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if not tag:
        (out / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    state = dict(cur=None, ids=[], a=[], b=[])

    def flush_group():
        if state["ids"]:
            n_prev = len(list(out.glob("pnl_*.npz")))
            np.savez(out / f"pnl_{tag + '_' if tag else ''}{n_prev:05d}.npz", ids=np.array(state["ids"]), A=np.vstack(state["a"]).astype(np.float32), B=np.vstack(state["b"]).astype(np.float32))
        state["ids"], state["a"], state["b"] = [], [], []

    fh = open(results, "a", encoding="utf-8")
    t1, n_run, n_twin, errs = time.time(), 0, 0, 0
    for rec in todo:
        v = {k: rec.get(k) for k in ALL_KEYS}
        kk = v["k"] if v["k"] is not None else 3
        group = (0 if rec["set"] != "spread" else 1, v["tf"], kk)
        if group != state["cur"]:
            flush_group()
            if state["cur"] is not None:
                R.ctx.drop_k(state["cur"][1], state["cur"][2])
            state["cur"] = group
        try:
            row, d = RN.run_version(R, v, keep_trades=True)
            c = compact(row, rec)
            c["kept"] = bool(row["n_signals_A"] >= MIN_SIGNALS_A)
            c["twin_p"] = None
            if c["kept"]:
                g = FN.grade(c)
                if g["s3"] or rec["set"] == "named":
                    tw = FN.twin_test(d["TR"], R.charts[v["tf"]], R.ab, d["trades"], v, n_sets=n_sets, seed=SEED, maps=R.maps)
                    c.update(twin_p=tw.get("p"), twin_real_total=tw.get("real_total"), twin_mean_total=tw.get("twin_mean"), twin_sd_total=tw.get("twin_sd"),
                             twin_excess_total=tw.get("excess_total"), twin_excess_per_trade=tw.get("excess_per_trade"), twin_n=tw.get("n"), twin_sets=n_sets)
                    n_twin += 1
                state["ids"].append(c["id"]); state["a"].append(d["pnl_A"]); state["b"].append(d["pnl_B"])
        except Exception as exc:  # noqa: BLE001 - one bad version must not stop 43k
            errs += 1
            c = dict(id=rec["id"], set=rec["set"], name=rec.get("name"), kept=False, error=f"{type(exc).__name__}: {exc}")
            c.update({f"d_{k}": v.get(k) for k in ALL_KEYS})
        fh.write(json.dumps(c, separators=(",", ":"), default=float) + "\n")
        n_run += 1
        if n_run % progress_every == 0:
            fh.flush()
            el = time.time() - t1
            log(f"  {n_run}/{len(todo)} versions, {n_twin} twin tests, {errs} errors, {el / 60:.1f} min, eta {(len(todo) - n_run) * el / n_run / 60:.0f} min, "
                f"rss {psutil.Process().memory_info().rss / 1e9:.2f} GB" if psutil else "rss n/a")
    flush_group()
    fh.close()
    return dict(versions_run=n_run, twin_tests=n_twin, errors=errs, minutes=round((time.time() - t1) / 60, 1))


def run_funnel(n_sets=TWIN_SETS, limit=None, workers=1, progress_every=250, reverse=False):
    try:
        import psutil
    except ImportError:
        psutil = None
    sha = EN.require_prereg()
    vsha = verify_versions_hash()
    if workers != 1:
        print(f"  workers={workers} requested; the driver is single-process (RAM bound), running with 1", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ram_str = f"free RAM {psutil.virtual_memory().available / 1e9:.1f} GB; " if psutil else ""
    print(f"  {ram_str}prereg {sha[:12]} versions {vsha[:12]}", flush=True)
    t0 = time.time()
    raw = EN.load_daily(DISC_END)
    Dd = EN.derive_daily(raw)
    del raw
    from .cli import _discovery_cols
    cols = _discovery_cols(Dd)
    reg, chop = EN.load_regime_states(Dd["dates"], DISC_END, strict=True)
    R = RN.Run(Dd, cols, reg, chop, keep_dd=False)
    del Dd
    versions = load_versions()
    done = set()
    for rf in OUT.glob("results*.jsonl"):
        done |= {json.loads(line)["id"] for line in open(rf, encoding="utf-8")}
    todo = [v for v in _order(versions) if v["id"] not in done]
    if reverse:      # a second process works from the END of the same order into its own files; the union is deduplicated by id
        todo = todo[::-1]
    if limit:
        todo = todo[:limit]
    print(f"  stocks {R.cols.size} (A {int(R.ab.sum())}, B {int((~R.ab).sum())}); versions {len(versions)}; to run {len(todo)}; load {time.time() - t0:.0f}s", flush=True)
    res = process_versions(R, todo, n_sets, OUT, dict(prereg_sha256=sha, versions_sha256=vsha), progress_every, log=lambda m: print(m, flush=True), tag="rev" if reverse else "")
    return dict(res, prereg_sha256=sha, versions_sha256=vsha)


# ---------------------------------------------------------------------------------------------- analysis
def load_results(out=None):
    rows = []
    for rf in sorted((Path(out) if out else OUT).glob("results*.jsonl")):
        rows += [json.loads(line) for line in open(rf, encoding="utf-8")]
    last = {}
    for r in rows:                      # a resumed run may repeat an id: keep the last
        last[r["id"]] = r
    return list(last.values())


def load_pnl(folder=None):
    out = {}
    for f in sorted((Path(folder) if folder else OUT).glob("pnl_*.npz")):
        z = np.load(f)
        ids, A, B = z["ids"], z["A"], z["B"]               # read each array ONCE (NpzFile re-reads on every indexing)
        for i, k in enumerate(ids):
            out[str(k)] = (A[i].copy(), B[i].copy())
    return out


def analyse(write_report=True, out=None, report_path=None):
    from . import report as RP
    folder = Path(out) if out else OUT
    rows = load_results(folder)
    meta = json.loads((folder / "run_meta.json").read_text())
    kept = [r for r in rows if r.get("kept")]
    pnl = load_pnl(folder)
    n_e1 = meta["split_rel"]
    sets = {name: [r["id"] for r in kept if r["set"] == name] for name in ("spread", "common", "as_traded", "named")}
    funnel_all = FN.funnel_counts(kept, sets)
    by_setup = {}
    for r in kept:
        by_setup.setdefault(r["d_setup"], []).append(r)
    setup_counts = {s: FN.funnel_counts(rs)["all"] for s, rs in sorted(by_setup.items())}
    judged = {s: FN.judge_setup([pnl[r["id"]][0] for r in rs if r["id"] in pnl], n_e1) for s, rs in sorted(by_setup.items())}
    judged_common = {s: FN.judge_setup([pnl[r["id"]][0] for r in rs if r["set"] == "common" and r["id"] in pnl], n_e1) for s, rs in sorted(by_setup.items())}
    cands = sorted([r for r in kept if FN.grade(r)["cand"]], key=lambda r: -(r.get("A_all_sharpe") or 0))
    working = sorted(s for s, j in judged.items() if j.get("works"))
    selection = dict(prereg_sha256=meta["prereg_sha256"], versions_sha256=meta["versions_sha256"], candidates=[r["id"] for r in cands], candidates_sha256=FN.hash_ids([r["id"] for r in cands]),
                     working_setups=working, working_setups_sha256=FN.hash_ids(working), setups_judged=judged, n_kept=len(kept), n_total=len(rows))
    (folder / "selection.json").write_text(json.dumps(selection, indent=1, default=float), encoding="utf-8")        # hashed BEFORE the report is written
    if not write_report:
        return selection
    dials = ["confirm", "entry", "stop_ref", "stop_mode", "stop_buf", "target", "exit_choch", "time_exit", "partial", "trail", "min_stop_pct", "tf", "trigger", "k", "tol", "touches",
             "shape", "age", "window", "flip_mode", "pb_depth", "sweep_depth", "reclaim_bars", "fvg_min", "prior_move", "bo_candle", "bo_volz", "confirm_window"]
    filters = ["f_trend", "f_chop", "f_run", "f_fresh", "f_results", "f_pbdepth", "f_gap", "f_tier", "f_regime", "f_pocket", "f_bofail"]
    shares = {d: FN.stage_shares(kept, d) for d in dials + filters}
    pairs = {
        "hard vs close stop (mean net R, A)": FN.paired_effect(kept, "stop_mode", "hard", "close"),
        "daily vs weekly setup chart": FN.paired_effect(kept, "tf", "D", "W", ignore=("trigger", "confirm", "f_trend")),
        "confirmation none vs rejection": FN.paired_effect(kept, "confirm", "none", "rejection"),
        "confirmation none vs engulfing": FN.paired_effect(kept, "confirm", "none", "engulfing"),
        "next open vs limit entry": FN.paired_effect(kept, "entry", "next_open", "limit"),
        "hold vs exit on opposite CHoCH": FN.paired_effect(kept, "exit_choch", "hold", "exit"),
        "min_stop_pct 0 vs 1.5": FN.paired_effect(kept, "min_stop_pct", "0", "1.5"),
        "min_stop_pct 0 vs 2.5": FN.paired_effect(kept, "min_stop_pct", "0", "2.5"),
        "results days trade vs skip": FN.paired_effect(kept, "f_results", "trade", "skip"),
        "regime off vs not_flush": FN.paired_effect(kept, "f_regime", "off", "not_flush"),
        "pocket off vs sma50": FN.paired_effect(kept, "f_pocket", "off", "sma50"),
        "trend filter off vs setup": FN.paired_effect(kept, "f_trend", "off", "setup"),
    }
    corr = FN.win_profit_corr(kept)
    named = [r for r in rows if r["set"] == "named"]
    text = RP.phase_b_report(meta, selection, funnel_all, setup_counts, judged, judged_common, shares, pairs, corr, cands, named, len(rows), len(kept))
    rp = Path(report_path) if report_path else REPORT
    rp.write_text(text, encoding="utf-8")
    return dict(selection={k: v for k, v in selection.items() if k != "setups_judged"}, report=str(rp))
