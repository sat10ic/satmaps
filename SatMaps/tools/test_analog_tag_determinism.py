"""Regression for hash-seed-dependent analog setup-tag truncation."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class AnalogTagDeterminismTests(unittest.TestCase):
    def test_selected_tags_are_stable_across_hash_seeds(self):
        code = (
            "import ast; "
            "import json; "
            "tree = ast.parse(open('build_theme_matrix.py', encoding='utf-8').read()); "
            "fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_ordered_matching_setups'); "
            "ns = {}; exec(compile(ast.Module(body=[fn], type_ignores=[]), '<helper>', 'exec'), ns); "
            "_ordered_matching_setups = ns['_ordered_matching_setups']; "
            "live = {'HVC_RECLAIM', 'BASE_ON_BASE', 'MA_PULLBACK'}; "
            "historical = {'HVC_RECLAIM', 'BASE_ON_BASE', 'MA_PULLBACK'}; "
            "legacy = '|'.join(list(live & historical)[:2]); "
            "fixed = '|'.join(_ordered_matching_setups(live, historical)[:2]); "
            "print(json.dumps({'legacy': legacy, 'fixed': fixed}))"
        )
        outputs = []
        for seed in ("1", "2", "3", "4"):
            env = os.environ.copy()
            env["PYTHONHASHSEED"] = seed
            result = subprocess.run(
                [sys.executable, "-c", code],
                cwd=ROOT,
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            outputs.append(json.loads(result.stdout))
        self.assertGreater(len({item["legacy"] for item in outputs}), 1)
        self.assertEqual([item["fixed"] for item in outputs], ["BASE_ON_BASE|HVC_RECLAIM"] * 4)


if __name__ == "__main__":
    unittest.main()
