"""Refuse-if-exists and hash checks for confirm_f14.py. Temp fixtures only; no market data is loaded (conftest forbids the loaders).

The hash mechanisms are exercised against tmp copies pinned in a tmp fixture prereg. The live study files are NOT compared here: the live
tree is allowed to differ from the pins of a run that already happened (audit m8/m11); the runner refuses on the live tree, as intended."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import confirm_f14 as C  # noqa: E402


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _write_rec(path: Path, proto: dict) -> None:
    rec = dict(protocol_sha256=C._protocol_sha(proto), protocol=proto)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def test_refuses_to_rerun_when_results_exist(tmp_path, monkeypatch):
    """Existing confirm_results.json stops the run before the prereg or any data is touched."""
    results = tmp_path / "confirm_results.json"
    results.write_text("{}", encoding="utf-8")

    def forbidden(*a, **k):
        raise AssertionError("no data or prereg work may start when the results file exists")

    monkeypatch.setattr(C, "require_confirm_prereg", forbidden)
    monkeypatch.setattr(C.S3, "_prefilter_and_context", forbidden)
    with pytest.raises(FileExistsError):
        C.run_confirm(prereg_path=tmp_path / "missing.json", results_path=results, progress=False)
    assert results.read_text(encoding="utf-8") == "{}"


def test_hash_checks_refuse_edited_prereg_and_changed_code(tmp_path):
    """A changed code copy, an edited protocol and a file-level hash mismatch each refuse; the fixture pair (copies pinned in the
    fixture prereg) passes. The live study files and the live prereg file's code pins are not read by this test."""
    real_proto = json.loads(C.CONFIRM_PREREG_PATH.read_text(encoding="utf-8"))["protocol"]
    code_copy = {}
    for key, src in C.CODE_FILES.items():
        dst = tmp_path / Path(src).name
        shutil.copyfile(src, dst)
        code_copy[key] = dst
    proto = copy.deepcopy(real_proto)
    for key, p in code_copy.items():
        proto["code"][key] = _sha(p)
    prereg = tmp_path / "confirm_prereg.json"
    _write_rec(prereg, proto)

    # the untouched fixture pair passes (file-level pin disabled here)
    C.require_confirm_prereg(prereg, code_copy, expected_file_sha=None)

    # a changed code copy is refused
    code_copy["study_batch2_sha256"].write_text(code_copy["study_batch2_sha256"].read_text(encoding="utf-8") + "\n#x\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="code hash differs"):
        C.require_confirm_prereg(prereg, code_copy, expected_file_sha=None)

    # an edited protocol (recorded hash left as before) is refused
    tampered = copy.deepcopy(proto)
    tampered["primary"]["exit"] = "EMA10"
    rec = json.loads(prereg.read_text(encoding="utf-8"))
    rec["protocol"] = tampered
    prereg.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="protocol was edited"):
        C.require_confirm_prereg(prereg, code_copy, expected_file_sha=None)

    # a file-level sha that differs from the declared value is refused before anything else is read
    _write_rec(prereg, proto)
    with pytest.raises(RuntimeError, match="sha256 differs"):
        C.require_confirm_prereg(prereg, code_copy, expected_file_sha="0" * 64)
    assert _sha(C.CONFIRM_PREREG_PATH) == C.EXPECTED_PREREG_FILE_SHA256      # the real prereg file is untouched
