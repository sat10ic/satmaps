"""Stage the R3 chop study's INPUT files into a fresh folder for a cloud machine.

Usage:  python stage_cloud_repo.py <dest_folder> [--repo <koreanguy root>]

Copies, preserving relative paths:
  * every INPUT data file (paths are relative to the koreanguy root: SatMaps/... and chartforge/..., EQUITY_L.csv, ...)
  * every INPUT code file in the import closure
  * the whole SatMaps/tools/research/alpha/ tree, without __pycache__
Writes <dest>/requirements.txt. Refuses if any source path matches a secret-like name
(.env, *token*, *secret*, *auth*, *cookie*, *.pem, *.key) and copies nothing in that case.
Refuses a non-empty destination. Generated from the R3 manifest; do not run it on this laptop as part of
the cloud prep without reading it first.
"""
import argparse
import fnmatch
import os
import shutil
import sys

DEFAULT_REPO = r"C:\Users\satta\Downloads\koreanguy"
ALPHA_TREE = "SatMaps/tools/research/alpha"

DATA_FILES = [
    "EQUITY_L.csv",
    "NSE_ETF_list.csv",
    "SME_EQUITY_L.csv",
    "SatMaps/design/data/alpha_cache/chop_variants_prereg_2026-11-04.json",
    "SatMaps/design/data/alpha_cache/panel/panel-2010.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2011.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2012.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2013.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2014.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2015.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2016.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2017.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2018.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2019.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2020.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2021.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2022.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2023.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2024.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2025.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel-2026.parquet",
    "SatMaps/design/data/alpha_cache/panel/panel_meta.json",
    "SatMaps/design/data/breadth_regime_history.jsonl",
    "SatMaps/design/data/diagnostics/r3_2022_before_after_2026-11-07.json",
    "SatMaps/design/data/diagnostics/r3_bug_repro_2026-11-07.json",
    "SatMaps/design/data/diagnostics/r3c_prereg_2026-11-08.json",
    "SatMaps/design/data/feeds/deals.jsonl",
    "SatMaps/design/data/feeds/fiidii_cash.jsonl",
    "SatMaps/design/data/feeds/fno_symbols_2026-11-05.json",
    "SatMaps/design/data/feeds/index_history.jsonl",
    "SatMaps/design/data/feeds/india_vix.jsonl",
    "SatMaps/design/data/feeds/participant_oi.jsonl",
    "SatMaps/design/data/feeds/price_bands.jsonl",
    "SatMaps/design/data/feeds/results_backfill.jsonl",
    "SatMaps/design/data/feeds/shareholding.jsonl",
    "SatMaps/design/data/ipo_identity.parquet",
    "SatMaps/design/data/macro_history/DCOILBRENTEU.csv",
    "SatMaps/design/data/macro_history/DEXINUS.csv",
    "SatMaps/design/data/macro_history/DGS10.csv",
    "SatMaps/design/data/market_state_history_asof.jsonl",
    "SatMaps/design/data/pe_forward_candidates.json",
    "SatMaps/tools/testlab/polykit/factors.py",
    "SatMaps/web/public/data/today_slice.json",
    "chartforge/data/daily/daily-2010.parquet",
    "chartforge/data/daily/daily-2011.parquet",
    "chartforge/data/daily/daily-2012.parquet",
    "chartforge/data/daily/daily-2013.parquet",
    "chartforge/data/daily/daily-2014.parquet",
    "chartforge/data/daily/daily-2015.parquet",
    "chartforge/data/daily/daily-2016.parquet",
    "chartforge/data/daily/daily-2017.parquet",
    "chartforge/data/daily/daily-2018.parquet",
    "chartforge/data/daily/daily-2019.parquet",
    "chartforge/data/daily/daily-2020.parquet",
    "chartforge/data/daily/daily-2021.parquet",
    "chartforge/data/daily/daily-2022.parquet",
    "chartforge/data/daily/daily-2023.parquet",
    "chartforge/data/daily/daily-2024.parquet",
    "chartforge/data/daily/daily-2025.parquet",
    "chartforge/data/daily/daily-2026.parquet",
    "chartforge/data/daily/index-2012.parquet",
    "chartforge/data/daily/index-2013.parquet",
    "chartforge/data/daily/index-2014.parquet",
    "chartforge/data/daily/index-2015.parquet",
    "chartforge/data/daily/index-2016.parquet",
    "chartforge/data/daily/index-2017.parquet",
    "chartforge/data/daily/index-2018.parquet",
    "chartforge/data/daily/index-2019.parquet",
    "chartforge/data/daily/index-2020.parquet",
    "chartforge/data/daily/index-2021.parquet",
    "chartforge/data/daily/index-2022.parquet",
    "chartforge/data/daily/index-2023.parquet",
    "chartforge/data/daily/index-2024.parquet",
    "chartforge/data/daily/index-2025.parquet",
    "chartforge/data/daily/index-2026.parquet"
]

CODE_FILES = [
    "SatMaps/tools/research/alpha/__init__.py",
    "SatMaps/tools/research/alpha/chop_report.py",
    "SatMaps/tools/research/alpha/controls.py",
    "SatMaps/tools/research/alpha/data.py",
    "SatMaps/tools/research/alpha/panel.py",
    "SatMaps/tools/research/alpha/portfolio.py",
    "SatMaps/tools/research/alpha/r3c.py",
    "SatMaps/tools/research/alpha/r3d_axes.py",
    "SatMaps/tools/research/alpha/sim.py",
    "SatMaps/tools/research/alpha/studies_chop.py",
    "SatMaps/tools/research/alpha/tests/conftest.py",
    "SatMaps/tools/research/alpha/tests/run_r3d_checks.py",
    "SatMaps/tools/research/alpha/tests/test_controls.py",
    "SatMaps/tools/research/alpha/tests/test_panel.py",
    "SatMaps/tools/research/alpha/tests/test_portfolio.py",
    "SatMaps/tools/research/alpha/tests/test_r3c_exits.py",
    "SatMaps/tools/research/alpha/tests/test_r3d_axes.py",
    "SatMaps/tools/research/alpha/tests/test_r3fix.py",
    "SatMaps/tools/research/alpha/tests/test_sim.py",
    "SatMaps/tools/testlab/polykit/__init__.py",
    "SatMaps/tools/testlab/polykit/factors.py",
    "SatMaps/web/tools/adr.py",
    "SatMaps/web/tools/archetypes.py",
    "SatMaps/web/tools/atomic_io.py",
    "SatMaps/web/tools/auction.py",
    "SatMaps/web/tools/bhav_store.py",
    "SatMaps/web/tools/cluster_radar.py",
    "SatMaps/web/tools/copilot.py",
    "SatMaps/web/tools/event_guard.py",
    "SatMaps/web/tools/footprint.py",
    "SatMaps/web/tools/footprint_build.py",
    "SatMaps/web/tools/guardrails.py",
    "SatMaps/web/tools/jlaw_edges.py",
    "SatMaps/web/tools/kalman.py",
    "SatMaps/web/tools/market_state.py",
    "SatMaps/web/tools/notify.py",
    "SatMaps/web/tools/pe_survival.py",
    "SatMaps/web/tools/positions.py",
    "SatMaps/web/tools/regime.py",
    "SatMaps/web/tools/registry.py",
    "SatMaps/web/tools/risk_limits.py",
    "SatMaps/web/tools/risk_profile.py",
    "SatMaps/web/tools/rs_quality.py",
    "SatMaps/web/tools/snipe_ledger.py",
    "SatMaps/web/tools/snipes.py",
    "SatMaps/web/tools/stamps.py",
    "SatMaps/web/tools/theme_tells.py",
    "SatMaps/web/tools/w4c_common.py",
    "SatMaps/web/tools/w6_common.py"
]

REQUIREMENTS = """# R3 chop study. Observed versions on the laptop (2026-11-08).
# Interpreter observed: Python 3.12.10 (re-check the Python314 folder before pinning a cloud interpreter).
numpy==2.5.4
pandas==3.0.1
pyarrow==25.0.1
scipy==1.17.1
scikit-learn==1.9.0
pytest==9.0.2
# psutil==7.2.2  (only tools/research/alpha/r3fix_gated_rerun.py, not on the study path)
"""

SECRET_PATTERNS = (".env", "*token*", "*secret*", "*auth*", "*cookie*", "*.pem", "*.key")


def is_secret(rel):
    name = os.path.basename(rel).lower()
    return any(fnmatch.fnmatch(name, pat) for pat in SECRET_PATTERNS)


def alpha_tree_files(repo):
    root = os.path.join(repo, *ALPHA_TREE.split("/"))
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            full = os.path.join(dp, f)
            out.append(os.path.relpath(full, repo).replace(os.sep, "/"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dest")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    a = ap.parse_args(argv)
    repo = os.path.abspath(a.repo)
    dest = os.path.abspath(a.dest)

    wanted = sorted(set(DATA_FILES) | set(CODE_FILES) | set(alpha_tree_files(repo)))
    # 1) secret check and existence check, before any copy
    refused = [w for w in wanted if is_secret(w)]
    if refused:
        print("REFUSED: secret-like names in the list:", *refused, sep="\n  ")
        return 2
    missing = [w for w in wanted if not os.path.isfile(os.path.join(repo, *w.split("/")))]
    if missing:
        print("MISSING sources (nothing copied):", *missing, sep="\n  ")
        return 3
    # 2) destination must be fresh
    if os.path.exists(dest) and os.listdir(dest):
        print("REFUSED: destination exists and is not empty:", dest)
        return 4
    os.makedirs(dest, exist_ok=True)
    total = 0
    for w in wanted:
        src = os.path.join(repo, *w.split("/"))
        dst = os.path.join(dest, *w.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        total += os.path.getsize(dst)
    with open(os.path.join(dest, "requirements.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(REQUIREMENTS)
    print(f"copied {len(wanted)} files, {total / 1e6:.1f} MB, into {dest}")
    print("requirements.txt written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
