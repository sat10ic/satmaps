"""Kaggle entry point for the R3 chop study (public market data only).

Run inside a Kaggle CPU notebook after the dataset is attached:
    python /kaggle/input/<dataset>/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --golden
    python /kaggle/input/<dataset>/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --full

Modes (combinable, run in this order):
  --golden        runs tools/research/alpha/r3fix_2022_verify.py (the script that wrote the laptop golden JSON),
                  gating PASS/FAIL on its "after" block for A1d/A5a/A5c; then an INFORMATIONAL
                  studies_chop.run(quick_years=[2022]) line that does not gate. Builds panel 2010-2022 only.
  --full          studies_chop.run() over all years (per-year checkpoints in design/data/diagnostics/r3_year_ckpt)
  --r3c YEAR      Phase B path: studies_chop.py --r3c --year YEAR (subprocess)
Other flags:
  --install       pip install -r requirements.txt when installed versions differ (needs Internet ON)
  --rebuild-panel rebuild panel-YYYY.parquet even if present
  --panel-start / --panel-end   panel years to build (default 2010..2026; warm-up needs the full range)

Steps: (a) optional pip pins check/install, (b) stage koreanguy/ into /kaggle/working,
(c) sys.path as the laptop runs it, (d) build the feature panel if missing, (e) run the modes,
(f) copy diagnostics, checkpoints and reports into /kaggle/working/outputs and zip to /kaggle/working/outputs.zip.

Reads no environment secrets. The only env var read is R3_RESUME (defaulted to "1").
"""
import argparse
import gc
import glob
import importlib.metadata as importlib_metadata
import json
import os
import shutil
import subprocess
import sys
import zipfile

WORK = "/kaggle/working"
ROOT = os.path.join(WORK, "koreanguy")          # mirrors the laptop's koreanguy/ root
ZIP_NAME = "satmaps_r3_inputs.zip"
REQ_NAME = "requirements.txt"
TOL = 0.005

# Laptop golden values, copied from SatMaps/design/data/diagnostics/r3_2022_before_after_2026-11-07.json ("after").
GOLDEN = {
    "A1d": {"n": 10508, "meanR": -0.35127628473543965},
    "A5a": {"n": 98, "meanR": -0.1921581632653061},
    "A5c": {"n": 115, "meanR": -0.25062521739130433},
}

PINS = {
    "numpy": "2.5.4",
    "pandas": "3.0.1",
    "pyarrow": "25.0.1",
    "scipy": "1.17.1",
    "scikit-learn": "1.9.0",
    "pytest": "9.0.2",
}
REQUIREMENTS = (
    "# R3 chop study, laptop versions (2026-11-08)\n"
    + "".join(f"{k}=={v}\n" for k, v in PINS.items())
)


def satmaps_dir():
    return os.path.join(ROOT, "SatMaps")


def alpha_dir():
    return os.path.join(satmaps_dir(), "tools", "research", "alpha")


def diag_dir():
    return os.path.join(satmaps_dir(), "design", "data", "diagnostics")


def panel_dir():
    return os.path.join(satmaps_dir(), "design", "data", "alpha_cache", "panel")


def report_dir():
    return os.path.join(satmaps_dir(), "design", "research")


def stage_inputs():
    """Make /kaggle/working/koreanguy exist, from an attached folder or from the zip."""
    if not os.path.isdir(satmaps_dir()):
        folders = [p for p in glob.glob("/kaggle/input/**/koreanguy", recursive=True)
                   if os.path.isdir(os.path.join(p, "SatMaps"))]
        zips = glob.glob(f"/kaggle/input/**/{ZIP_NAME}", recursive=True)
        if folders:
            print(f"staging folder {folders[0]} -> {ROOT}", flush=True)
            shutil.copytree(folders[0], ROOT, dirs_exist_ok=True)
        elif zips:
            print(f"extracting {zips[0]} -> {WORK}", flush=True)
            with zipfile.ZipFile(zips[0]) as zf:
                zf.extractall(WORK)
        else:
            raise SystemExit("No koreanguy folder or satmaps_r3_inputs.zip found under /kaggle/input. "
                             "Check the dataset is attached to this notebook.")
    req = os.path.join(WORK, REQ_NAME)
    if not os.path.exists(req):
        with open(req, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(REQUIREMENTS)
    if not os.path.isdir(satmaps_dir()):
        raise SystemExit(f"staging failed: {satmaps_dir()} missing")


def check_pins(install):
    """Compare installed versions with the laptop pins. Runs before numpy/pandas are imported."""
    differs = []
    for name, pin in PINS.items():
        try:
            cur = importlib_metadata.version(name)
        except importlib_metadata.PackageNotFoundError:
            cur = "missing"
        ok = cur == pin
        print(f"  {name:13} want {pin:9} have {cur:9} {'ok' if ok else 'DIFFERS'}", flush=True)
        if not ok:
            differs.append(name)
    if differs and install:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", os.path.join(WORK, REQ_NAME)], check=True)
        print("pip install finished", flush=True)
    elif differs:
        print("Pins differ. Re-run with --install (needs Internet ON) if the golden check fails.", flush=True)


def setup_paths():
    """Same path setup as studies_chop.py / data.py on the laptop: SatMaps and SatMaps/web/tools,
    then the alpha folder appended (not required by the laptop import chain, kept for the spec)."""
    sat = satmaps_dir()
    web_tools = os.path.join(sat, "web", "tools")
    if sat not in sys.path:
        sys.path.insert(0, sat)
    if web_tools not in sys.path:
        sys.path.insert(0, web_tools)
    if alpha_dir() not in sys.path:
        sys.path.append(alpha_dir())
    os.chdir(ROOT)


def stage_panel(start, end, rebuild):
    from tools.research.alpha import data as D
    from tools.research.alpha import panel as P

    out_dir = os.path.join(D.CACHE, "panel")
    present = all(os.path.exists(os.path.join(out_dir, f"panel-{y}.parquet")) for y in range(start, end + 1))
    if present and not rebuild:
        print(f"panel present for {start}..{end}; skipping build", flush=True)
        return
    print(f"building panel {start}..{end} into {out_dir}", flush=True)
    feat = P.build_panel(start, end, out_dir=out_dir, progress=True)
    for y, n in feat.groupby("year").size().items():
        print(f"  panel {int(y)}: {int(n):,} rows", flush=True)
    del feat
    gc.collect()


GOLDEN_SCRIPT = "r3fix_2022_verify.py"          # the script that wrote the laptop golden JSON (same CLI: no args)
GOLDEN_OUT = "r3_2022_before_after_2026-11-07.json"
GOLDEN_PANEL_END = 2022                        # build_panel(2010, 2022): warm-up from 2010, stop at the year the script reads


def golden_check(after):
    """Gating comparison. `after` is the 'after' block of the JSON written by r3fix_2022_verify.py."""
    ok = True
    print(f"PRIMARY golden (r3fix_2022_verify.py 'after' block, gating)", flush=True)
    print(f"{'variant':8}{'laptop meanR':>15}{'cloud meanR':>14}{'diff':>11}{'laptop n':>10}{'cloud n':>9}  result")
    for vid, g in GOLDEN.items():
        m = after.get(vid) or {}
        if m.get("meanR") is None:
            print(f"{vid:8} missing from golden output")
            ok = False
            continue
        diff = float(m["meanR"]) - g["meanR"]
        n_cloud = m.get("n")
        passed = abs(diff) <= TOL and n_cloud == g["n"]
        ok = ok and passed
        print(f"{vid:8}{g['meanR']:>15.4f}{float(m['meanR']):>14.4f}{diff:>11.4f}{g['n']:>10,}{str(n_cloud):>9}  "
              f"{'PASS' if passed else 'FAIL'}")
    print("GOLDEN OVERALL:", "PASS" if ok else "FAIL (environment or loader difference; do not trust --full yet)", flush=True)
    return ok


def run_golden_script():
    """Run r3fix_2022_verify.py exactly as on the laptop (no arguments, cwd = koreanguy root)."""
    script = os.path.join(alpha_dir(), GOLDEN_SCRIPT)
    proc = subprocess.run([sys.executable, script], cwd=ROOT)
    if proc.returncode != 0:
        print(f"{GOLDEN_SCRIPT} exited with {proc.returncode}", flush=True)
        return False
    with open(os.path.join(diag_dir(), GOLDEN_OUT), encoding="utf-8") as fh:
        after = json.load(fh)["after"]
    return golden_check(after)


def run_golden_info(SC):
    """INFORMATIONAL ONLY, never gates: studies_chop.run(quick_years=[2022]) variant metrics vs golden."""
    out = SC.run(quick_years=[2022], write_report_flag=False)
    shutil.copyfile(os.path.join(diag_dir(), "chop_edge_studies_2026-11-04.json"),
                    os.path.join(diag_dir(), "cloud_golden_2022_quick.json"))
    by_id = {v["id"]: (v.get("metrics") or {}) for v in out.get("variants", [])}
    print("INFORMATIONAL run(quick_years=[2022]) vs golden (not gating; different code path):", flush=True)
    for vid, g in GOLDEN.items():
        m = by_id.get(vid, {})
        if m.get("meanR") is None:
            print(f"  {vid}: missing", flush=True)
            continue
        print(f"  {vid}: meanR {float(m['meanR']):.4f} vs {g['meanR']:.4f}  n {m.get('n')} vs {g['n']}", flush=True)


def run_full(SC):
    SC.run()
    return True


def run_r3c(year):
    cmd = [sys.executable, os.path.join(alpha_dir(), "studies_chop.py"), "--r3c", "--year", str(year)]
    subprocess.run(cmd, cwd=ROOT, check=True)
    return True


def package_outputs():
    out = os.path.join(WORK, "outputs")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    picked = glob.glob(os.path.join(diag_dir(), "*.json")) + glob.glob(os.path.join(diag_dir(), "*.log"))
    for f in picked:
        shutil.copy2(f, out)
    ckpt = os.path.join(diag_dir(), "r3_year_ckpt")
    if os.path.isdir(ckpt):
        shutil.copytree(ckpt, os.path.join(out, "r3_year_ckpt"), dirs_exist_ok=True)
    for f in glob.glob(os.path.join(report_dir(), "CHOP_EDGE_STUDIES*.md")):
        shutil.copy2(f, out)
    archive = shutil.make_archive(os.path.join(WORK, "outputs"), "zip", root_dir=out)
    print(f"outputs packaged: {len(picked)} json/log files, ckpt folder, reports -> {archive}", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--golden", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--r3c", type=int, metavar="YEAR")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--rebuild-panel", action="store_true")
    ap.add_argument("--panel-start", type=int, default=2010)
    ap.add_argument("--panel-end", type=int, default=2026)
    a = ap.parse_args(argv)
    if not (a.golden or a.full or a.r3c):
        ap.error("choose at least one of --golden, --full, --r3c YEAR")

    os.environ.setdefault("R3_RESUME", "1")
    print("step a: pins", flush=True)
    check_pins(a.install)
    print("step b: stage inputs", flush=True)
    stage_inputs()
    print("step c: sys.path", flush=True)
    setup_paths()

    ok = True
    if a.full or a.r3c:
        print(f"step d: panel {a.panel_start}..{a.panel_end}", flush=True)
        stage_panel(a.panel_start, a.panel_end, a.rebuild_panel)
    elif a.golden:
        print(f"step d: panel {a.panel_start}..{GOLDEN_PANEL_END} (golden needs only panel-2022, warm-up from {a.panel_start})", flush=True)
        stage_panel(a.panel_start, GOLDEN_PANEL_END, a.rebuild_panel)
    if a.golden:
        print("step e: golden = r3fix_2022_verify.py", flush=True)
        ok = run_golden_script() and ok
        from tools.research.alpha import studies_chop as SC
        print("step e: informational run(quick_years=[2022])", flush=True)
        run_golden_info(SC)
    if a.full:
        from tools.research.alpha import studies_chop as SC
        print("step e: full run", flush=True)
        ok = run_full(SC) and ok
    if a.r3c:
        print(f"step e: r3c year {a.r3c}", flush=True)
        ok = run_r3c(a.r3c) and ok
    print("step f: package outputs", flush=True)
    package_outputs()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
