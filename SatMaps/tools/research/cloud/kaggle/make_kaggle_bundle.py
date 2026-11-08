"""Build the Kaggle input bundle for the R3 chop study (public data + research code only).

Usage:  python make_kaggle_bundle.py [--out <folder>]
Default output folder: the session scratchpad kaggle_bundle folder (see OUT_DEFAULT).

Writes <out>/satmaps_r3_inputs.zip with a top-level koreanguy/ folder that mirrors the laptop layout,
plus requirements.txt at the zip root, and <out>/BUNDLE_MANIFEST.md.

Included: every INPUT data file in the R3 manifest except the feature panel parquet files (rebuilt on
Kaggle by run_cloud.py), tools/research/alpha/ (no __pycache__), the import-closure code files,
and run_cloud.py itself.

Excluded (personal or derived-personal, by the owner's rule): see EXCLUDED_DATA below plus any panel
parquet. A deny-name guard refuses to write the zip if any data file name matches DENY_SUBSTRINGS.
Code files named snipe_ledger.py and positions.py are in the import closure and are copied as code
(not data); they contain no personal records.
Reads no environment variables and no credential files.
"""
import ast
import importlib.util
import os
import sys
import zipfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
SAT = os.path.join(REPO, "SatMaps")
CLOUD_KAGGLE = os.path.join(SAT, "tools", "research", "cloud", "kaggle")
STAGE_SCRIPT = os.path.join(SAT, "tools", "research", "cloud", "stage_cloud_repo.py")
ALPHA_TREE = os.path.join(SAT, "tools", "research", "alpha")
OUT_DEFAULT = (r"C:\Users\satta\AppData\Local\Temp\claude\4bfd3e1fe2a70c2d"
               r"\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\kaggle_bundle")
ZIP_NAME = "satmaps_r3_inputs.zip"

DENY_SUBSTRINGS = ("ledger", "position", "holding", "decision", "account", "broker", "dhan", "token",
                   "auth", "cookie", "secret", ".env", "track_record", "lanes_", "candidate_archive",
                   "pe_forward_candidates")

EXCLUDED_DATA = {
    "SatMaps/design/data/pe_forward_candidates.json":
        "deny rule (pe_forward_candidates). Read in append_forward (studies_chop.py:2365) inside try/except, "
        "falls back to an empty document; the cloud copy is then written by the run (cloud only).",
}

# Data files whose name trips a deny substring but which are public and allowed by the owner.
# shareholding.jsonl = public NSE quarterly shareholding-pattern data; "holding" is a false positive here.
ALLOW_DENY_HIT = {
    "SatMaps/design/data/feeds/shareholding.jsonl":
        "public NSE shareholding-pattern data; name contains 'holding' but it is not personal (owner-confirmed).",
}

# Public study output that the golden script reads (r3fix_2022_verify.py _draft_stats, DRAFT path).
EXTRA_DATA = {
    "SatMaps/design/data/diagnostics/chop_edge_studies_2026-11-04.json":
        "public study output read by r3fix_2022_verify.py (DRAFT: 'draft' block, informational). Without it the golden script crashes.",
}

# Code files that the deny rule would otherwise catch; they are code, copied on purpose.
CODE_DENY_EXEMPT = {"SatMaps/web/tools/snipe_ledger.py", "SatMaps/web/tools/positions.py"}

GOLDEN_SCRIPT = "SatMaps/tools/research/alpha/r3fix_2022_verify.py"


def load_manifest_lists():
    """Read DATA_FILES and CODE_FILES from the manifest-generated staging script (not executed, parsed only)."""
    with open(STAGE_SCRIPT, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("DATA_FILES", "CODE_FILES"):
                found[node.targets[0].id] = [ast.literal_eval(e) for e in node.value.elts]
    return found["DATA_FILES"], found["CODE_FILES"]


def load_requirements_text():
    spec = importlib.util.spec_from_file_location("run_cloud_consts", os.path.join(CLOUD_KAGGLE, "run_cloud.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # run_cloud.py has only stdlib top-level code and a main guard
    return mod.REQUIREMENTS


def is_panel_parquet(rel):
    return rel.startswith("SatMaps/design/data/alpha_cache/panel/panel-") and rel.endswith(".parquet")


def alpha_files():
    out = []
    for dp, dn, fn in os.walk(ALPHA_TREE):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            out.append(os.path.relpath(os.path.join(dp, f), REPO).replace(os.sep, "/"))
    return out


def main(argv=None):
    out_dir = OUT_DEFAULT
    if argv and len(argv) == 2 and argv[0] == "--out":
        out_dir = os.path.abspath(argv[1])
    os.makedirs(out_dir, exist_ok=True)

    data_all, code_all = load_manifest_lists()
    cloud_run = "SatMaps/tools/research/cloud/kaggle/run_cloud.py"

    data, excluded = [], []
    for rel in data_all:
        if is_panel_parquet(rel):
            excluded.append((rel, "feature panel parquet: rebuilt on Kaggle by run_cloud.py (panel.build_panel)"))
        elif rel in EXCLUDED_DATA:
            excluded.append((rel, EXCLUDED_DATA[rel]))
        else:
            data.append(rel)
    for rel in EXTRA_DATA:
        data.append(rel)

    code = sorted(set(code_all) | set(alpha_files()) | {cloud_run})
    entries = sorted(set(data) | set(code))

    # deny-name guard: data files must not match unless explicitly allowed; exempt code files listed explicitly
    refused = []
    for rel in entries:
        name = os.path.basename(rel).lower()
        hit = [s for s in DENY_SUBSTRINGS if s in name]
        if hit and not (rel in code and rel in CODE_DENY_EXEMPT) and rel not in ALLOW_DENY_HIT:
            refused.append((rel, hit))
    if refused:
        print("REFUSED (deny-listed names in the bundle list):")
        for rel, hit in refused:
            print(f"  {rel}  matches {hit}")
        return 2

    missing = [rel for rel in entries if not os.path.isfile(os.path.join(REPO, *rel.split("/")))]
    if missing:
        print("MISSING sources (nothing written):")
        for rel in missing:
            print(f"  {rel}")
        return 3

    zip_path = os.path.join(out_dir, ZIP_NAME)
    requirements = load_requirements_text()
    rows = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in entries:
            src = os.path.join(REPO, *rel.split("/"))
            arc = "koreanguy/" + rel
            zf.write(src, arc)
            rows.append((rel, os.path.getsize(src)))
        zf.writestr("requirements.txt", requirements)

    total = sum(size for _, size in rows)
    lines = ["# Kaggle bundle manifest (R3 chop study)", "",
             f"Zip: `{zip_path}`", f"Files: {len(rows)} + requirements.txt", f"Total: {total / 1e6:.2f} MB (uncompressed)", "",
             "## Files", "", "| path (under koreanguy/) | MB |", "|---|---:|"]
    lines += [f"| {rel} | {size / 1e6:.3f} |" for rel, size in rows]
    lines += ["", "## Excluded", "", "| path | reason |", "|---|---|"]
    lines += [f"| {rel} | {why} |" for rel, why in excluded]
    lines += ["", "Code files exempt from the deny-name rule (code, not data): "
              + ", ".join(sorted(CODE_DENY_EXEMPT)), ""]
    lines += ["Data files allowed despite a deny substring (public, owner-confirmed):", ""]
    lines += [f"- {rel}: {why}" for rel, why in sorted(ALLOW_DENY_HIT.items())]
    lines += [""]
    with open(os.path.join(out_dir, "BUNDLE_MANIFEST.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))

    for rel, size in rows:
        print(f"{size / 1e6:9.3f} MB  {rel}")
    print(f"{'-' * 40}")
    print(f"TOTAL {len(rows)} files (+requirements.txt), {total / 1e6:.2f} MB uncompressed")
    zsize = os.path.getsize(zip_path)
    print(f"zip {zip_path}: {zsize / 1e6:.2f} MB")
    print(f"excluded {len(excluded)} entries: " + "; ".join(rel for rel, _ in excluded))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
