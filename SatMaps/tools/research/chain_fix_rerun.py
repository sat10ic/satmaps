#!/usr/bin/env python3
"""Adjusted-chain defect in stalk_core.load_panel: corrected loader and study re-run (audit, 14 Nov 2026). Does NOT edit stalk_core.

THE DEFECT. load_panel builds the adjusted close backwards:  AC[t] = AC[t+1] / (1 + RET[t+1])  (or AC[t+1] across a corporate-action day),
but only when C[t] AND AC[t+1] are both present; otherwise AC[t] = C[t]. When a stock has no print on session t+1 (suspension, a day
outside EQ/BE), AC[t+1] is NaN, so the chain RESTARTS at the raw close on t. Every segment between two gaps is then anchored to its own
last raw close, and the ratio of any price after the gap to any price before it carries (a) the raw jump across the gap instead of
the previous-close chain (a split or dividend inside or right after the gap is not removed) and (b) the cumulative adjustment of every
later file up to the end of the segment (so a ratio across the gap on evening t depends on files after t).

THE FIX (this file only). Chain through the gap from the next session that HAS a print: AC[t] = AC[u] / (1 + RET[u]) with u the next
present session (RET[u] = C[u] / NSE's previous close - 1, and NSE's previous close on u is the last traded close), or AC[u] across a
corporate-action day, exactly the original rule with "t+1" replaced by "the next present session". Ratios between two sessions then
depend only on files between them, so a store cut at t gives the same ratios as the full store. Only AC, AO, AH, AL and lnc change;
rng and cir are same-day ratios and do not.

Usage (studies re-run into a scratch folder; the repo's study files are never written):
  BHAV=<folder> python3 tools/research/chain_fix_rerun.py OUTDIR [asym_map] [explosion_signs] [combo_factors]
"""
import builtins, json, os, pathlib, shutil, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import stalk_core


def fix_chain(P):
    """recompute the adjusted arrays of panel P with the chain carried across missing sessions (in place; originals kept as *_orig)"""
    C, RET, CA = P.C, P.RET, P.CA; T, N = C.shape
    AC = np.full((T, N), np.nan)
    nAC, nRET, nCA = C[-1].copy(), RET[-1].copy(), CA[-1].copy()
    AC[-1] = C[-1]
    with np.errstate(invalid="ignore", divide="ignore"):
        for t in range(T - 2, -1, -1):
            fin = np.isfinite(C[t])
            nxt = np.where(nCA, nAC, nAC / (1 + nRET))
            AC[t] = np.where(fin, np.where(np.isfinite(nxt), nxt, C[t]), np.nan)
            nAC = np.where(fin, AC[t], nAC); nRET = np.where(fin, RET[t], nRET); nCA = np.where(fin, CA[t], nCA)
        F = AC / C
        P.AC_orig, P.AH_orig, P.AL_orig, P.AO_orig = P.AC, P.AH, P.AL, P.AO
        P.AC, P.AO, P.AH, P.AL = AC, P.O * F, P.Hh * F, P.L * F
        P.lnc = np.log(AC)
    P.chain_fixed = True
    return P


def load_panel_chainfix():
    return fix_chain(stalk_core.load_panel())


# ---------------------------------------------------------------- guarded re-run of a study into a scratch mirror of design/data
OUTPUT = {"asym_map": ["asym_map.json"], "explosion_signs": ["explosion_signs.json"], "combo_factors": ["combo_factors.json"]}
PUB_OUTPUT = {"combo_factors": ["combo_pool.json"]}


def _guard(allowed_roots):
    """refuse any write that resolves inside the repo, except the bhav index cache (git-ignored)"""
    repo = str(ROOT.parent.resolve()); ok_files = {str((ROOT / "web" / "tools" / ".bhav_index.json").resolve())}
    def chk(p):
        rp = str(Path(p).resolve())
        if rp.startswith(repo) and rp not in ok_files and not any(rp.startswith(a) for a in allowed_roots): raise PermissionError(f"refused write into repo: {rp}")
    _open, _wt = builtins.open, pathlib.Path.write_text
    def g_open(f, mode="r", *a, **k):
        if any(c in mode for c in "wax+") and not isinstance(f, int): chk(f)
        return _open(f, mode, *a, **k)
    def g_wt(self, *a, **k):
        chk(self); return _wt(self, *a, **k)
    builtins.open = g_open; pathlib.Path.write_text = g_wt


def mirror(src, dst, copy_names):
    dst.mkdir(parents=True, exist_ok=True)
    for e in src.iterdir():
        d = dst / e.name
        if d.exists() or d.is_symlink(): continue
        if e.name in copy_names: shutil.copy2(e, d)
        else: os.symlink(e, d)
    return dst


def rerun(name, out):
    import importlib
    data = mirror(stalk_core.DATA, out / name / "data", OUTPUT[name]); pub = mirror(stalk_core.PUB, out / name / "pub", PUB_OUTPUT.get(name, []))
    for f in OUTPUT[name]: assert not (data / f).is_symlink()
    for f in PUB_OUTPUT.get(name, []): assert not (pub / f).is_symlink()
    m = importlib.import_module(name)
    m.load_panel = load_panel_chainfix; m.DATA = data
    if hasattr(m, "PUB"): m.PUB = pub
    t0 = time.time(); m.main(); print(f"== {name} re-run with the chain fix: {time.time() - t0:.0f}s -> {data / OUTPUT[name][0]}", flush=True)


def main():
    out = Path(sys.argv[1]).resolve(); names = sys.argv[2:] or ["asym_map", "explosion_signs", "combo_factors"]
    assert not str(out).startswith(str(ROOT.parent.resolve())), "OUTDIR must be outside the repo"
    _guard([str(out)])
    for n in names: rerun(n, out)


if __name__ == "__main__":
    main()
