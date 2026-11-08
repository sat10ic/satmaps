"""Keep this synthetic-only suite isolated from production loaders and writes."""
import sys
from pathlib import Path
import pytest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


@pytest.fixture(autouse=True)
def forbid_real_market_data(monkeypatch):
    """A future accidental loader call must fail this suite, never read real bars."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web/tools"))
    import bhav_store
    import regime

    def forbidden(*args, **kwargs):
        raise AssertionError("real market-data loaders are forbidden in testlab unit tests")

    for module, names in ((bhav_store, ("sessions", "rows", "load_wide", "_read_meta")),
                          (regime, ("load_frames", "tail_frames"))):
        for name in names:
            monkeypatch.setattr(module, name, forbidden)


PROFILE_ENV = "SATMAPS_RISK_PROFILE"
PINNED_PROFILE = "AGGRESSIVE"


def pytest_configure(config):
    config.addinivalue_line("markers", "live_profile: read the real risk profile selection (config/risk.json or a tmp config), not the pinned one")


@pytest.fixture(autouse=True)
def _pin_risk_profile(request, monkeypatch):
    """Same pin as web/tools/conftest.py: the suite does not depend on config/risk.json `risk_profile` unless a test opts out."""
    if request.node.get_closest_marker("live_profile"):
        monkeypatch.delenv(PROFILE_ENV, raising=False)
    else:
        monkeypatch.setenv(PROFILE_ENV, PINNED_PROFILE)

