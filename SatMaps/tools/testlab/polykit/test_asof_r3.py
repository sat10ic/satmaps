"""Round-3 synthetic tests: as-of classification of teacher setups and the window helper. No market data is read."""
from __future__ import annotations

import numpy as np

from tools.testlab.polykit import asof_teachers


def test_classification_marks_wrappers_not_asof_and_native_as_of():
    rows = asof_teachers.classify_setups()
    assert rows, "the teacher registry must not be empty"
    for r in rows:
        if r["kind"] in ("TagWrap", "ArchWrap"):
            assert r["asof"] is False and "nightly" in r["reason"]
        if r["kind"] == "native":
            assert isinstance(r["asof"], bool)
    ids = {r["setup_id"] for r in rows}
    assert "CHHIRAG_AVWAP_POCKET_TAG" in ids
    assert any(r["setup_id"] == "LAUNCH_PAD" and r["asof"] for r in rows)


def test_window_subset_keeps_the_last_n_in_window_sessions():
    T = 20
    ctx = dict(dates=[f"d{i}" for i in range(T)], in_window=np.array([False] * 5 + [True] * 15))
    sub = asof_teachers.window_subset(ctx, 4)
    assert list(np.flatnonzero(sub["in_window"])) == [16, 17, 18, 19]
    assert ctx["in_window"].sum() == 15            # the original context is not mutated
