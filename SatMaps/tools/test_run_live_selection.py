"""Tests for accepted-release-only launcher artifact selection."""

from __future__ import annotations

import hashlib
import contextlib
import importlib.util
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("satmaps_run_live", REPO / "run_live.py")
assert SPEC and SPEC.loader
run_live = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_live)


def artifact(session: str) -> str:
    return f'<!doctype html><script>const DATA = window.DATA = {{"session":"{session}","rows":[]}};</script>'


class RunLiveSelectionTests(unittest.TestCase):
    def write(self, root: Path, name: str, body: str) -> Path:
        path = root / name
        path.write_text(body, encoding="utf-8")
        return path

    def test_stable_accepted_release_wins_over_newer_dated_and_preview_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stable = self.write(root, "market_map.html", artifact("2026-09-28"))
            self.write(root, "market_map_2026-10-02.html", artifact("2026-10-02"))
            self.write(root, "market_map_preview_zzzz.html", artifact("2026-12-31"))
            self.assertEqual(run_live.select_market_map(root), stable)

    def test_only_exact_pinned_legacy_artifact_is_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = artifact("2026-09-28")
            accepted = self.write(root, "market_map_2026-09-28.html", body)
            self.write(root, "market_map_2026-10-01.html", artifact("2026-10-01"))
            with patch.object(run_live, "_LEGACY_RELEASE_NAME", accepted.name), \
                 patch.object(run_live, "_LEGACY_RELEASE_SESSION", date(2026, 9, 28)), \
                 patch.object(run_live, "_LEGACY_RELEASE_SHA256", hashlib.sha256(accepted.read_bytes()).hexdigest()):
                self.assertEqual(run_live.select_market_map(root), accepted)

    def test_tampered_or_wrong_session_legacy_fallback_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = self.write(root, "market_map_2026-09-28.html", artifact("2026-09-30"))
            newer = self.write(root, "market_map_2026-10-01.html", artifact("2026-10-01"))
            with patch.object(run_live, "_LEGACY_RELEASE_NAME", legacy.name), \
                 patch.object(run_live, "_LEGACY_RELEASE_SESSION", date(2026, 9, 28)), \
                 patch.object(run_live, "_LEGACY_RELEASE_SHA256", hashlib.sha256(legacy.read_bytes()).hexdigest()):
                self.assertIsNone(run_live.select_market_map(root))
            legacy.write_text(artifact("2026-09-28") + "tampered", encoding="utf-8")
            with patch.object(run_live, "_LEGACY_RELEASE_NAME", legacy.name), \
                 patch.object(run_live, "_LEGACY_RELEASE_SESSION", date(2026, 9, 28)), \
                 patch.object(run_live, "_LEGACY_RELEASE_SHA256", hashlib.sha256(artifact("2026-09-28").encode()).hexdigest()):
                self.assertIsNone(run_live.select_market_map(root))
            self.assertTrue(newer.exists())  # no silent takeover by unaccepted dated file

    def test_invalid_stable_does_not_fall_through_to_unaccepted_dated_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, "market_map.html", "corrupt stable artifact")
            self.write(root, "market_map_2026-10-01.html", artifact("2026-10-01"))
            self.assertIsNone(run_live.select_market_map(root))

    def test_repository_fallback_matches_existing_independently_accepted_release(self) -> None:
        expected = REPO / run_live._LEGACY_RELEASE_NAME
        self.assertTrue(expected.is_file())
        self.assertEqual(run_live._embedded_session(expected), run_live._LEGACY_RELEASE_SESSION)
        self.assertEqual(hashlib.sha256(expected.read_bytes()).hexdigest(), run_live._LEGACY_RELEASE_SHA256)
        self.assertEqual(run_live.select_market_map(REPO), expected)

    def test_real_staged_candidate_session_is_read_from_embedded_payload(self) -> None:
        staged = REPO / "views" / "staging" / "market_map_pc_usable_consolidated_20261002.html"
        if not staged.is_file():
            self.skipTest("staged candidate is not present in this checkout")
        self.assertEqual(run_live._embedded_session(staged), date(2026, 10, 1))
        self.assertNotEqual(run_live.select_market_map(REPO), staged)

    def test_session_must_be_validated_root_data_not_nested_or_comment_text(self) -> None:
        cases = (
            'const DATA = window.DATA = {"rows":[],"nested":{"session":"2026-10-01"}};',
            'const DATA = window.DATA = {BROKEN}; // "session":"2026-10-01"',
            'const DATA = window.DATA = {"session":"2026-10-01",BROKEN};',
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for index, body in enumerate(cases):
                path = self.write(root, f"bad-{index}.html", body)
                self.assertIsNone(run_live._embedded_session(path))

    def test_session_requires_canonical_iso_date_and_valid_assignment_terminator(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            basic = self.write(root, "basic-date.html", 'const DATA = window.DATA = {"session":"20261001"};')
            trailing = self.write(root, "trailing.html", 'const DATA = window.DATA = {"session":"2026-10-01"} BROKEN;')
            self.assertIsNone(run_live._embedded_session(basic))
            self.assertIsNone(run_live._embedded_session(trailing))

    def test_no_release_exits_without_starting_server_build_or_browser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(run_live, "HERE", Path(tmp)), \
             patch.object(run_live.subprocess, "run") as build, \
             patch.object(run_live.subprocess, "Popen") as server, \
             patch.object(run_live, "is_server_running") as server_check, \
             patch.object(run_live.webbrowser, "open") as browser, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run_live.main(), 2)
            build.assert_not_called()
            server.assert_not_called()
            server_check.assert_not_called()
            browser.assert_not_called()


if __name__ == "__main__":
    unittest.main()
