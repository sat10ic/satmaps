"""Locked-year confirmation of ONE pre-declared F14 discovery winner (Batch 3). Runs once.

Primary cell: F14_A3_SPIKE_COIL|E2|EMA21|SC. Family: the 18 discovery LIFT ONLY cells, pooled per signal event.
Splits (both pre-declared in design/data/batch3/confirm_prereg.json):
  all_rows              every locked-year signal row of the primary arm (study_batch2 feature masks as they are)
  excl_postswitch_fno   also drops signal rows and control draws on F&O stock-days on/after 2026-08-03 (auction close)

study_batch3.py, study_batch2.py and study_candidates.py are imported read-only and never edited.

Refuses to run when: confirm_prereg.json is missing; its sha256 differs from EXPECTED_PREREG_FILE_SHA256; its protocol hash
differs from its recorded protocol_sha256; any code hash differs; or confirm_results.json already exists (it is written once,
exclusively).

Usage:  python tools/testlab/confirm_f14.py --confirm
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import sys
import time
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import study_batch2 as B2  # noqa: E402
import study_batch3 as S3  # noqa: E402

OUT_DIR = S3.OUT_DIR
CONFIRM_PREREG_PATH = OUT_DIR / "confirm_prereg.json"
CONFIRM_RESULTS_PATH = OUT_DIR / "confirm_results.json"
EXPECTED_PREREG_FILE_SHA256 = "4500143dac5f1c5b3b517eaad144fa5dd4370ed036cc04407ac4b79142534ed5"
CODE_FILES = {
    "study_batch3_sha256": HERE / "study_batch3.py",
    "study_batch2_sha256": HERE / "study_batch2.py",
    "study_candidates_sha256": HERE / "study_candidates.py",
    "discovery_results_sha256": OUT_DIR / "results.json",
}
PRIMARY_ID = "F14_A3_SPIKE_COIL|E2|EMA21|SC"
PRIMARY_ARM = "F14_A3_SPIKE_COIL"
WARM_FROM = "2024-10-01"
FAMILY_SEED = S3.SEED + 1
SPLITS = ("all_rows", "excl_postswitch_fno")


def _sha_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _protocol_sha(proto: dict) -> str:
    return hashlib.sha256(json.dumps(proto, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def _seed_for(cell_id: str) -> int:
    """Same seed rule as study_batch3.run_arms3 (seed_base 0)."""
    return S3.SEED + 31 * (zlib.crc32(cell_id.encode("utf-8")) % 1000)


def _discovery_lift_only(results_path: Path) -> list[str]:
    disc = json.loads(Path(results_path).read_text(encoding="utf-8"))
    return [k for k, v in disc["discovery"]["cells"].items() if v.get("verdict") == "LIFT ONLY"]


def require_confirm_prereg(path: Path = CONFIRM_PREREG_PATH, code_files: dict | None = None,
                           expected_file_sha: str | None = EXPECTED_PREREG_FILE_SHA256) -> dict:
    """Every hash check in one place. Raises RuntimeError on any mismatch; never reads locked-year market data."""
    path = Path(path)
    if not path.exists():
        raise RuntimeError(f"no confirmation pre-registration at {path}")
    if expected_file_sha is not None and _sha_file(path) != expected_file_sha:
        raise RuntimeError("confirm_prereg.json sha256 differs from the value declared for this confirmation")
    rec = json.loads(path.read_text(encoding="utf-8"))
    proto = rec["protocol"]
    if _protocol_sha(proto) != rec["protocol_sha256"]:
        raise RuntimeError("confirm_prereg.json protocol was edited after it was written (protocol hash differs)")
    files = CODE_FILES if code_files is None else code_files
    for key, p in files.items():
        if rec["protocol"]["code"].get(key) != _sha_file(Path(p)):
            raise RuntimeError(f"code hash differs: {key} ({p})")
    pr = proto["primary"]
    if pr["cell_id"] != PRIMARY_ID or pr["arm"] != PRIMARY_ARM or pr["exit"] != "EMA21" or pr["stop"] != "SC" or pr["entry"] != "E2":
        raise RuntimeError("primary cell in the pre-registration does not match this runner")
    w = proto["windows"]
    if (w["locked_start"], w["locked_end"], w["warm_from"], w["auction_switch"]) != (S3.LOCK_START, S3.LOCK_END, WARM_FROM, B2.AUCTION_SWITCH):
        raise RuntimeError("windows in the pre-registration do not match the study constants")
    return rec


def _fno_mask_inputs(syms, dates: list[str]):
    fno = {str(s).strip().upper() for s in json.loads(B2.FNO_PATH.read_text(encoding="utf-8"))}
    is_fno = np.array([str(s).upper() in fno for s in syms], dtype=bool)
    post = np.array([d >= B2.AUCTION_SWITCH for d in dates], dtype=bool)
    return post[:, None] & is_fno[None, :]


def _verdict(res: dict) -> str:
    """Fixed rule from the pre-registration: pass = lift CI lower > 0 and mean net R > 0; profitable = pass and net R CI lower > 0."""
    lr, nr, nci = res.get("lift_R_ci95"), res.get("mean_net_R"), res.get("net_R_ci95")
    passed = bool(lr and lr[0] is not None and lr[0] > 0 and nr is not None and nr > 0)
    profitable = bool(passed and nci and nci[0] is not None and nci[0] > 0)
    return "CONFIRMED PROFITABLE" if profitable else ("LIFT CONFIRMED" if passed else "NOT CONFIRMED")


def _half_means(vals: np.ndarray, tt: np.ndarray, half: np.ndarray) -> list:
    h = half[tt]
    out = []
    for hv in (0, 1):
        m = h == hv
        out.append(B2._f(vals[m].mean()) if m.sum() >= 5 else None)
    return out


def _family_pool(ctx_s, blk, ctrl, cfwd, half, family_cells: list[str], T: int) -> dict:
    """Per signal event: equal-weight mean net R over the 18 exits in which it fills; lift uses the same weighting over cells with a control mean."""
    M = len(blk["t"])
    sum_r, cnt_r = np.zeros(M), np.zeros(M)
    sum_l, cnt_l = np.zeros(M), np.zeros(M)
    for cid in family_cells:
        _, entry, exit_name, stop = cid.split("|")
        tr = S3.event_trades3(ctx_s, blk, entry, stop, exit_name)
        sim = tr["sim"]
        f = sim["filled"]
        cR, _ = B2.control_means(ctx_s, blk, ctrl, cfwd, tr, entry, exit_name)
        sum_r[f] += sim["netR"][f]
        cnt_r[f] += 1
        pair = f & np.isfinite(cR)
        sum_l[pair] += sim["netR"][pair] - cR[pair]
        cnt_l[pair] += 1
    t, j = blk["t"], blk["j"]
    out = {}
    for name, sums, cnts in (("net", sum_r, cnt_r), ("lift", sum_l, cnt_l)):
        inc = cnts > 0
        vals = sums[inc] / cnts[inc]
        tt, jj = t[inc], j[inc]
        if len(vals) == 0:
            out[name] = dict(n_events=0)
            continue
        mean, lo, hi, p = B2.two_way_ci(vals, tt, jj, FAMILY_SEED)
        out[name] = dict(n_events=int(inc.sum()), mean=B2._f(mean), ci95=[B2._f(lo), B2._f(hi)] if lo is not None else None,
                         p=p, halves=_half_means(vals, tt, half))
    res = dict(mean_net_R=out["net"].get("mean"), net_R_ci95=out["net"].get("ci95"), n_events_net=out["net"]["n_events"],
               lift_R=out["lift"].get("mean"), lift_R_ci95=out["lift"].get("ci95"), n_events_lift=out["lift"]["n_events"],
               net_halves=out["net"].get("halves"), lift_halves=out["lift"].get("halves"))
    res["verdict"] = _verdict(res)
    return res


def _run_split(split: str, ctx_s, ev_s: dict, family_cells: list[str], fmask: np.ndarray, T: int, log) -> dict:
    t0 = time.time()
    M = len(ev_s["t"])
    if M < 5:
        return dict(split=split, n_signals=M, status="TOO_FEW_SIGNALS", verdict="NOT CONFIRMED")
    blk = B2.build_event_block(ctx_s, ev_s)
    ctrl = B2.draw_controls(ctx_s, blk, PRIMARY_ARM)
    cfwd = B2._gather_ctrl_fwd(ctx_s, ctrl)
    half = B2._half_array(ev_s["t"], T)
    prim = dict(cell_id=PRIMARY_ID, section="confirm", family="F14", arm=PRIMARY_ARM, entry="E2", exit="EMA21", stop="SC", kind="trade")
    primary = S3.eval_cell3(ctx_s, prim, blk, ctrl, cfwd, half, _seed_for(PRIMARY_ID))
    primary["verdict"] = _verdict(primary)
    # residual exposure: filled primary trades whose hold window (entry session through exit session) touches a post-switch F&O stock-day
    tr = S3.event_trades3(ctx_s, blk, "E2", "SC", "EMA21")
    f = tr["sim"]["filled"]
    day = tr["sim"]["day"]
    residual = 0
    for i in np.nonzero(f)[0]:
        lo_s = int(blk["t"][i]) + 1
        hi_s = min(T, lo_s + int(day[i]) + 1)
        if fmask[lo_s:hi_s, int(blk["j"][i])].any():
            residual += 1
    cells = []
    for cid in family_cells:
        arm_, entry, exit_name, stop = cid.split("|")
        cell = dict(cell_id=cid, section="confirm", family="F14", arm=arm_, entry=entry, exit=exit_name, stop=stop, kind="trade")
        row = S3.eval_cell3(ctx_s, cell, blk, ctrl, cfwd, half, _seed_for(cid))
        row["verdict"] = _verdict(row)
        cells.append(row)
    family = _family_pool(ctx_s, blk, ctrl, cfwd, half, family_cells, T)
    log(f"  split {split}: {M} signals, primary n_filled {primary.get('n_filled')}, verdict {primary['verdict']} ({time.time() - t0:.1f}s)")
    return dict(split=split, n_signals=M, primary=primary, family_pooled=family, cells=cells,
                residual_postswitch_fno_hold_trades=dict(filled_primary_trades=int(f.sum()), touching_postswitch_fno=residual),
                halves_signal_sessions=dict(median_signal_session_index=float(np.median(ev_s["t"]))))


def _json_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"not serialisable: {type(o)}")


def _append_runs_log(rec: dict) -> None:
    """Append-only runs.log (audit m8): one start line per confirmation run, with the runner sha256 and an ISO timestamp."""
    path = OUT_DIR / "runs.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")


def run_confirm(prereg_path: Path = CONFIRM_PREREG_PATH, results_path: Path = CONFIRM_RESULTS_PATH, progress: bool = True,
                code_files: dict | None = None, expected_file_sha: str | None = EXPECTED_PREREG_FILE_SHA256) -> dict:
    if Path(results_path).exists():
        raise FileExistsError(f"{results_path} exists; the locked-year confirmation runs once and is never rerun")

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    rec = require_confirm_prereg(prereg_path, code_files, expected_file_sha)
    proto = rec["protocol"]
    _append_runs_log(dict(event="confirm_run_start", attribution_id=proto["attribution_id"], prereg=Path(prereg_path).name,
                          protocol_sha256=rec["protocol_sha256"], runner_sha256=_sha_file(Path(__file__).resolve()),
                          study_sha256=_sha_file(Path(S3.__file__)), timestamp=dt.datetime.now().astimezone().isoformat(timespec="seconds")))
    family_cells = proto["family_cells"]
    if _discovery_lift_only(CODE_FILES["discovery_results_sha256"]) != family_cells:
        raise RuntimeError("discovery LIFT ONLY cells in results.json differ from the pre-registered family list")
    t_start = time.time()
    n = B2._count_sessions(WARM_FROM, S3.LOCK_END)
    D = S3._prefilter_and_context(n, S3.LOCK_END, None)
    dates = D["dates"]
    ctx = B2.build_context(D, None)
    S3.to_f32_features(ctx)
    T = ctx["T"]
    F = ctx["F"]
    w0 = bisect.bisect_left(dates, S3.LOCK_START)
    t_hi = T - 1 - B2.MAX_K
    fmask = _fno_mask_inputs(ctx["syms"], dates)
    m14 = S3.f14_masks(ctx)
    ev_all = S3._arm_event(ctx, m14[PRIMARY_ARM], "F14", w0, t_hi, "l3", None)
    keep = ~fmask[ev_all["t"], ev_all["j"]] if len(ev_all["t"]) else np.zeros(0, dtype=bool)
    ev_excl = {k: (v[keep] if isinstance(v, np.ndarray) else v) for k, v in ev_all.items()}
    F2 = dict(F)
    F2["pool"] = F["pool"] & ~fmask
    ctx_excl = dict(ctx)
    ctx_excl["F"] = F2
    log(f"locked panel {dates[0]}..{dates[-1]} ({T} sessions); signal window {dates[w0]}..{dates[t_hi]}; "
        f"signals {len(ev_all['t'])}, post-switch F&O signals {int((~keep).sum()) if len(keep) else 0}")
    out_splits = {}
    out_splits["all_rows"] = _run_split("all_rows", ctx, ev_all, family_cells, fmask, T, log)
    out_splits["excl_postswitch_fno"] = _run_split("excl_postswitch_fno", ctx_excl, ev_excl, family_cells, fmask, T, log)
    res = dict(
        study="BATCH3_F14_LOCKED_YEAR_CONFIRMATION",
        attribution_id=proto["attribution_id"],
        status="CONFIRMATION - one locked-year run; pre-declared rule; not PROVEN",
        prereg_file_sha256=_sha_file(prereg_path),
        protocol_sha256=rec["protocol_sha256"],
        script_sha256=_sha_file(Path(__file__)),
        code_sha256={k: _sha_file(Path(p)) for k, p in (code_files or CODE_FILES).items()},
        primary_cell_id=PRIMARY_ID,
        family_cell_ids=family_cells,
        panel=[dates[0], dates[-1]],
        signal_window=[dates[w0], dates[t_hi]],
        n_signals_all_rows=int(len(ev_all["t"])),
        n_postswitch_fno_signal_rows_excluded=int((~keep).sum()) if len(keep) else 0,
        splits=out_splits,
        runtime_s=B2._f(time.time() - t_start, 1),
        limits=[
            "Locked year was read before this run by the batch-3 F09 section and the descriptive footprint case table; the F14 spike-coil cells were not run on it before this run.",
            "The primary and family cells are fixed by the pre-registration; no cell is selected on locked-year results.",
            "Exit closes of post-switch F&O holdings are not masked in either split; the residual count is reported per split.",
            "Signals in the last 20 panel sessions have no full forward window and are excluded by design (signal window ends at t_hi).",
        ],
    )
    Path(results_path).parent.mkdir(parents=True, exist_ok=True)
    with open(results_path, "x", encoding="utf-8") as fh:
        fh.write(json.dumps(res, indent=1, sort_keys=True, ensure_ascii=False, default=_json_default) + "\n")
    log(f"wrote {results_path}")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true", help="run the one pre-declared locked-year confirmation")
    a = ap.parse_args(argv)
    if a.confirm:
        run_confirm()
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
