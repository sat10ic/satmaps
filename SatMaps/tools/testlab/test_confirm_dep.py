"""Refuse-if-exists and hash checks for confirm_dep.py (one test). Temp fixtures only; no market data is loaded (conftest forbids the loaders).

The hash mechanisms are exercised against tmp copies whose hashes are pinned in a tmp fixture prereg. The live study script and the live
results file are NOT compared here: the live tree is allowed to differ from the pins of a run that already happened (audit m9/m10); the
runner itself refuses on the live tree, which is the intended behaviour."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import confirm_dep as C  # noqa: E402


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _fixture_rec(real_rec: dict, code_copy: dict, disc_path: Path) -> dict:
    """The real protocol with its code and discovery pins re-pointed at the tmp copies, and protocol_sha256 recomputed."""
    rec = copy.deepcopy(real_rec)
    for key, p in code_copy.items():
        rec["protocol"]["code"][key] = _sha(p)
    rec["protocol"]["source"]["discovery_results_sha256"] = _sha(disc_path)
    rec["protocol_sha256"] = C._protocol_sha(rec["protocol"])
    return rec


def test_refuses_when_results_exist_and_on_any_hash_mismatch(tmp_path, monkeypatch):
    # 1. an existing confirm_results.json stops the run before the prereg or any data is read
    results = tmp_path / "confirm_results.json"
    results.write_text("{}", encoding="utf-8")

    def forbidden(*a, **k):
        raise AssertionError("no prereg or market-data work may start when the results file exists")

    with monkeypatch.context() as m:
        m.setattr(C, "require_confirm_prereg", forbidden)
        m.setattr(C, "_panel", forbidden)
        with pytest.raises(FileExistsError):
            C.run_confirm(prereg_path=tmp_path / "missing.json", results_path=results, progress=False)
    assert results.read_text(encoding="utf-8") == "{}"

    # 2. with a fixture pre-registration pinned to tmp copies: the untouched copies pass; a changed study copy, an edited
    #    protocol and a file-level sha mismatch each refuse
    real_rec = json.loads(C.CONFIRM_PREREG_PATH.read_text(encoding="utf-8"))
    code_copy = {}
    for key, src in C.CODE_FILES.items():
        dst = tmp_path / Path(src).name
        shutil.copyfile(src, dst)
        code_copy[key] = dst
    disc = tmp_path / "discovery_results.json"
    disc.write_bytes(b'{"fixture": true}\n')
    rec = _fixture_rec(real_rec, code_copy, disc)
    prereg = tmp_path / "confirm_prereg.json"
    prereg.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    C.require_confirm_prereg(prereg, code_copy, expected_file_sha=None, discovery_results_path=disc)
    assert _sha(C.CONFIRM_PREREG_PATH) == C.EXPECTED_PREREG_FILE_SHA256      # the real prereg file is untouched

    code_copy["study_catalyst_w5_sha256"].write_text(code_copy["study_catalyst_w5_sha256"].read_text(encoding="utf-8") + "\n#x\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="code hash differs"):
        C.require_confirm_prereg(prereg, code_copy, expected_file_sha=None, discovery_results_path=disc)

    tampered = copy.deepcopy(rec)
    tampered["protocol"]["cells"][0] = "ARM3_DEP|E1|1.25adr|EMA21_TRAIL"
    prereg.write_text(json.dumps(tampered, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="protocol was edited"):
        C.require_confirm_prereg(prereg, code_copy, expected_file_sha=None, discovery_results_path=disc)

    prereg.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="sha256 differs"):
        C.require_confirm_prereg(prereg, code_copy, expected_file_sha="0" * 64, discovery_results_path=disc)
