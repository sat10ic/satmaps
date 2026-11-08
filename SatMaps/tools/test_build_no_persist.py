"""Regression coverage for staging builds that must not write source state."""

from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_theme_matrix as builder


class NoPersistFocusLogTests(unittest.TestCase):
    def test_dry_run_preserves_existing_log_and_matches_persisted_header(self) -> None:
        existing = [
            {"date": "2026-09-30", "sym": "OLD", "r10": 0.5, "triggered": True},
            {"date": "2026-10-01", "sym": "A", "r10": None, "triggered": None},
        ]
        zone = {"names": [{"sym": "A", "cohort": "RS leader", "status": "armed",
                            "pivot": 10, "stop": 9, "target": 12}], "cap": 3}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dry_path, real_path = root / "dry" / "focus.jsonl", root / "real" / "focus.jsonl"
            for path in (dry_path, real_path):
                path.parent.mkdir()
                path.write_text("".join(json.dumps(row) + "\n" for row in existing), encoding="utf-8")
            before = dry_path.read_bytes()
            dry = builder.append_focus_zone_log(json.loads(json.dumps(zone)), dt.date(2026, 10, 1),
                                                dry_path, persist=False)
            real = builder.append_focus_zone_log(json.loads(json.dumps(zone)), dt.date(2026, 10, 1),
                                                 real_path)
            self.assertEqual({k: v for k, v in dry.items() if k != "writeSuppressed"}, real)
            self.assertTrue(dry["writeSuppressed"])
            self.assertEqual(dry_path.read_bytes(), before)
            self.assertFalse(dry_path.with_suffix(".jsonl.tmp").exists())
            self.assertTrue(real_path.read_bytes() != before)

    def test_dry_run_does_not_create_parent_directory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "missing" / "focus.jsonl"
            zone = {"names": [], "cap": 3}
            result = builder.append_focus_zone_log(zone, dt.date(2026, 10, 1), path, persist=False)
            self.assertTrue(result["writeSuppressed"])
            self.assertFalse(path.parent.exists())


class NoPersistIdentityTests(unittest.TestCase):
    def test_staging_identity_table_is_explicitly_not_written(self) -> None:
        block = {"counts": {"sourceRows": 3}}
        identity = {"order": ["ABC"]}
        with mock.patch.object(builder, "persist_ipo_identity") as write_table:
            result = builder.persist_ipo_identity_for_build(
                identity, block, dt.date(2026, 10, 1), origin_of={}, series_of={},
                mapped={"ABC"}, dates=[], persist=False)
        self.assertIsNone(result)
        self.assertEqual(block["identityTableWrite"], {
            "status": "not_written", "reason": "--no-persist staging build"
        })
        write_table.assert_not_called()

    def test_default_identity_table_persistence_delegates_unchanged(self) -> None:
        block = {}
        expected = {"path": "design/data/ipo_identity.parquet", "rows": 1}
        with mock.patch.object(builder, "persist_ipo_identity", return_value=expected) as write_table:
            result = builder.persist_ipo_identity_for_build(
                {"order": ["ABC"]}, block, dt.date(2026, 10, 1), origin_of={},
                series_of={}, mapped={"ABC"}, dates=[])
        self.assertIs(result, expected)
        self.assertNotIn("identityTableWrite", block)
        write_table.assert_called_once()

    def test_identity_ingest_dry_run_does_not_create_missing_state(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "identity.csv"
            source.write_text("Symbol,Company Name,Listed On,Issue Price,Listing Day Close\n"
                              "ABC,Example Ltd,21-09-2026,100,120\n", encoding="utf-8")
            state = root / "missing" / "state.json"
            loaded = builder.load_ipo_identity(dt.date(2026, 10, 1), path=source,
                                               state_path=state, persist=False)
            self.assertIsNotNone(loaded)
            self.assertFalse(state.parent.exists())

    def test_identity_ingest_dry_run_reads_state_but_does_not_write_it(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "identity.csv"
            source.write_text("Symbol,Company Name,Listed On,Issue Price,Listing Day Close\n"
                              "ABC,Example Ltd,21-09-2026,100,120\n", encoding="utf-8")
            state = root / "state.json"
            initial = {"schemaVersion": 1, "files": {}, "shaFirstSeen": {}}
            state.write_text(json.dumps(initial), encoding="utf-8")
            before = state.read_bytes()
            loaded = builder.load_ipo_identity(dt.date(2026, 10, 1), path=source,
                                               state_path=state, persist=False)
            self.assertIsNotNone(loaded)
            self.assertEqual(state.read_bytes(), before)

    def test_default_identity_ingest_still_persists_state(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "identity.csv"
            source.write_text("Symbol,Company Name,Listed On,Issue Price,Listing Day Close\n"
                              "ABC,Example Ltd,21-09-2026,100,120\n", encoding="utf-8")
            state = root / "state.json"
            loaded = builder.load_ipo_identity(dt.date(2026, 10, 1), path=source, state_path=state)
            self.assertIsNotNone(loaded)
            self.assertTrue(state.exists())

    def test_no_persist_rejects_history_rebuild_before_dispatch(self) -> None:
        with mock.patch.object(builder, "rebuild_history") as rebuild:
            with self.assertRaises(SystemExit) as raised:
                builder.main(["--no-persist", "--rebuild-history"])
            self.assertEqual(raised.exception.code, 2)
            rebuild.assert_not_called()


if __name__ == "__main__":
    unittest.main()
