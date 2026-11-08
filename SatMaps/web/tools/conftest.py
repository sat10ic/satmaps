"""Pin the risk profile for the web/tools suite so results do not depend on the owner's config/risk.json `risk_profile`.

Every test runs with SATMAPS_RISK_PROFILE=AGGRESSIVE (the profile the sizing numbers in these tests were written against) unless it carries
@pytest.mark.live_profile. A live_profile test has the env var removed and sees the real selection (config/risk.json or its own tmp config).
"""
import pytest

PROFILE_ENV = 'SATMAPS_RISK_PROFILE'
PINNED_PROFILE = 'AGGRESSIVE'


def pytest_configure(config):
    config.addinivalue_line('markers', 'live_profile: read the real risk profile selection (config/risk.json or a tmp config), not the pinned one')


@pytest.fixture(autouse=True)
def _pin_risk_profile(request, monkeypatch):
    if request.node.get_closest_marker('live_profile'):
        monkeypatch.delenv(PROFILE_ENV, raising=False)
    else:
        monkeypatch.setenv(PROFILE_ENV, PINNED_PROFILE)


@pytest.fixture(autouse=True)
def _pin_survival_sources(tmp_path, monkeypatch):
    """PE_SURVIVAL reads the owner's trade log and results / SAST / shareholding feeds. Point them at absent files so no test depends on live data."""
    import pe_survival
    for name in ('TRADES_JSONL', 'ANN_JSONL', 'SHP_JSONL', 'SAST_JSONL'):
        monkeypatch.setattr(pe_survival, name, str(tmp_path / ('absent_' + name.lower())))


# ---- real-data guard: snapshot at session start, compared by test_zz_real_data_untouched.py (see real_data_guard.py)
import real_data_guard as _RDG  # noqa: E402


def pytest_sessionstart(session):
    _RDG.take_snapshot()
