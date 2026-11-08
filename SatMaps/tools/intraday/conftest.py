"""Shared fixtures for the intraday tests."""
import pytest

from intraday import bars as B


@pytest.fixture
def no_fno(monkeypatch):
    """Empty F&O set: no name is treated as closing-auction."""
    monkeypatch.setattr(B.auction, "_FNO", frozenset())
